import logging

from langgraph.checkpoint.mongodb import MongoDBSaver
from langgraph.graph import END, StateGraph
from pymongo import MongoClient

from app.agent.nodes.duplication_checker import duplication_check_node
from app.agent.nodes.publisher import publisher_node
from app.agent.nodes.query_rewriter import query_rewriter_node
from app.agent.nodes.research import research_node
from app.agent.nodes.reviewer import reviewer_node
from app.agent.nodes.writer import writer_node
from app.agent.state import BlogState
from app.config import settings

logger = logging.getLogger(__name__)


def route_after_duplication_check(state: BlogState):
    """
    If a high-confidence duplicate is found, go back to writer. Otherwise, continue to human review.
    """
    if state.get("is_duplicate"):
        logger.warning("High-confidence duplicate found. Returning to writer.")
        return "writer"
    else:
        logger.info("No high-confidence duplicate found. Proceeding to human review.")
        return "human_approval"  # Wait for human input


def route_after_review(state: BlogState):
    """
    Routes based on keywords in the reviewer's critique.
    """
    # If critique fails, go back to writer
    critique_text = state.get("critique", "").upper()

    # Simple heuristic: if the critique doesn't explicitly say "APPROVED", assume revision is needed.
    # Or look for "REVISE" or "FAILED".
    # Let's assume the reviewer node puts "APPROVED" if it's good.

    if "APPROVED" in critique_text:
        logger.info("Reviewer verdict: APPROVED")
        return "duplication_check"
    else:
        logger.info("Reviewer verdict: REVISE/FAILED")
        return "writer"


def route_after_human_approval(state: BlogState):
    """
    Routes based on human feedback.
    """
    if state.get("human_approved"):
        return "publisher"
    else:
        return "writer"


def create_blog_agent():
    workflow = StateGraph(BlogState)
    # Re-compiling graph structure

    # Add Nodes
    workflow.add_node("query_rewriter", query_rewriter_node)
    workflow.add_node("research", research_node)
    workflow.add_node("writer", writer_node)
    workflow.add_node("reviewer", reviewer_node)
    workflow.add_node("duplication_check", duplication_check_node)
    workflow.add_node("publisher", publisher_node)

    # Define Edges
    workflow.set_entry_point("query_rewriter")
    workflow.add_edge("query_rewriter", "research")
    workflow.add_edge("research", "writer")
    workflow.add_edge("writer", "reviewer")

    # Conditional logic for AI reviewer
    workflow.add_conditional_edges(
        "reviewer",
        route_after_review,
        {"writer": "writer", "duplication_check": "duplication_check"},
    )

    # We need a way to resume from human approval.
    # Typically, we'd have a node for "human_review" but since it's an interrupt,
    # we might just rely on the next run starting at publisher or writer depending on state update.
    # However, to make the graph explicit about the flow:
    # The user said: "if the human review is reject changes, then go to write with human review comments"
    # "if the human review is approved, then publish"

    # Since we use interrupt_before=["publisher"], the graph stops before publisher.
    # But we need to handle the rejection case.
    # If we stop at END (after duplication check), the UI can update the state with approval/rejection and resume.
    # If approved -> go to publisher.
    # If rejected -> go to writer.

    # Let's add a dummy node or just use the state to decide where to go next when resuming.
    # But LangGraph usually resumes from the node it was interrupted at.
    # If we interrupt before "publisher", we are at the edge leading to publisher.

    # Let's try this:
    # duplication_check -> human_review_node (which is just a pass-through but we interrupt before it?)
    # Or we interrupt before a "decision" node.

    # Let's stick to the user's flow:
    # ... -> Duplication Check -> Human Review -> Publish
    #                               |
    #                               v
    #                             Writer

    # We can add a node "human_review_router" that checks the state.
    workflow.add_node("human_review_router", lambda state: state)  # Pass through

    workflow.add_edge(
        "human_review_router", "publisher"
    )  # Default path if we didn't have conditional

    # Actually, we want conditional edge from human_review_router
    workflow.add_conditional_edges(
        "human_review_router",
        route_after_human_approval,
        {"publisher": "publisher", "writer": "writer"},
    )

    # Redefine duplication check edge to go to human_review_router
    # But we want to stop *before* human_review_router to let human input happen?
    # Or we stop *at* human_review_router?
    # The `interrupt_before` argument in compile() handles this.

    # Let's adjust the duplication check routing:
    workflow.add_conditional_edges(
        "duplication_check",
        route_after_duplication_check,
        {"writer": "writer", "human_approval": "human_review_router"},
    )

    workflow.add_edge("publisher", END)

    # Setup Mongo Checkpointer
    client = MongoClient(settings.MONGO_URI)
    checkpointer = MongoDBSaver(client=client, db_name=settings.MONGO_DB_NAME)

    # We interrupt before "human_review_router" so the user can provide input (approve/reject)
    return workflow.compile(
        interrupt_before=["human_review_router"], checkpointer=checkpointer
    )


if __name__ == "__main__":
    # print the graph in ASCII format
    graph = create_blog_agent()
    print(graph.get_graph().draw_ascii())

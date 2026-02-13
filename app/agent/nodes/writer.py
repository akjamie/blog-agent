import datetime
import logging

from langchain_core.runnables import RunnableConfig

from app.agent.state import BlogState
from app.agent.utils import sync_state_to_db
from app.model_loader import ModelType, model_loader

logger = logging.getLogger(__name__)


def writer_node(state: BlogState, config: RunnableConfig) -> BlogState:
    """
    Generates the blog post draft with Hugo frontmatter.
    """
    logger.info(
        f"--- Generating draft for topic: {state['topic']} (Revision: {state.get('revision_count', 0)}) ---"
    )

    # Use ModelLoader to get the configured model
    llm = model_loader.get_model(ModelType.REASONING)

    context = state.get("existing_context", "")
    critique = state.get("critique", "")
    feedback = state.get("human_feedback", "")

    from app.prompts.loader import prompt_loader

    critique_section = f"Previous Critique: {critique}" if critique else ""
    feedback_section = f"User Feedback: {feedback}" if feedback else ""

    prompt = prompt_loader.get_prompt(
        "writer",
        topic=state["topic"],
        context=context,
        critique_section=critique_section,
        feedback_section=feedback_section,
        date=datetime.date.today().isoformat(),
    )

    response = llm.invoke(prompt)

    new_state = {
        **state,
        "draft": response.content,
        "revision_count": state.get("revision_count", 0) + 1,
        "status": "drafted",
    }

    # Sync to DB
    sync_state_to_db(new_state, config["configurable"]["thread_id"])

    return new_state

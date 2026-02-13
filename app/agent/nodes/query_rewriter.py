import logging

from langchain_core.runnables import RunnableConfig

from app.agent.state import BlogState
from app.agent.utils import sync_state_to_db
from app.model_loader import ModelType, model_loader

logger = logging.getLogger(__name__)


def query_rewriter_node(state: BlogState, config: RunnableConfig) -> BlogState:
    """
    Rewrites the user's topic into an optimized, keyword-rich search query.
    """
    topic = state["topic"]
    logger.info(f"--- Rewriting topic into search query: '{topic}' ---")

    llm = model_loader.get_model(ModelType.REASONING_LIGHT)

    prompt = f"""
    You are an expert search query optimizer. Your task is to rewrite a user's blog topic into a concise, keyword-rich search query that will yield the best results from search engines like Google, Tavily, and Arxiv.

    User Topic: "{topic}"

    Optimized Search Query:
    """

    rewritten_query = llm.invoke(prompt).content

    logger.info(f"Rewritten query: '{rewritten_query}'")

    new_state = {
        **state,
        "rewritten_query": rewritten_query,
        "status": "query_rewritten",
    }

    sync_state_to_db(new_state, config["configurable"]["thread_id"])

    return new_state

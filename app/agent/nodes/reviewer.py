import logging

from langchain_core.runnables import RunnableConfig

from app.agent.state import BlogState
from app.agent.utils import sync_state_to_db
from app.model_loader import ModelType, model_loader

logger = logging.getLogger(__name__)


def reviewer_node(state: BlogState, config: RunnableConfig) -> BlogState:
    """
    Critiques the generated blog post and includes a verdict keyword.
    """
    logger.info("--- Critiquing the draft ---")

    llm = model_loader.get_model(ModelType.CRITIQUE)

    from app.prompts.loader import prompt_loader

    prompt = prompt_loader.get_prompt("reviewer", draft=state["draft"])

    # The response is now just plain text
    response_text = llm.invoke(prompt).content

    new_state = {**state, "critique": response_text, "status": "reviewed"}

    sync_state_to_db(new_state, config["configurable"]["thread_id"])

    return new_state

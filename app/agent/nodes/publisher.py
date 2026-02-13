import logging

from langchain_core.runnables import RunnableConfig

from app.agent.state import BlogState
from app.agent.utils import sync_state_to_db
from app.tools.hugo_tools import run_deploy, save_draft

logger = logging.getLogger("Publisher")


def publisher_node(state: BlogState, config: RunnableConfig) -> BlogState:
    """
    Saves the final post and triggers deployment if approved.
    """
    if not state.get("human_approved", False):
        logger.info("--- Publication skipped: Not approved by human ---")
        return {**state, "status": "failed_unapproved"}

    logger.info("--- Publishing the post ---")

    try:
        file_path = save_draft(state["draft"], state["topic"])
        # Change draft: true to draft: false for actual release
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        releasable_content = content.replace("draft: true", "draft: false")
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(releasable_content)

        success = run_deploy()

        status = "published" if success else "failed_deploy"
    except Exception as e:
        logger.error(f"Error during publication: {e}")
        status = "failed_error"

    new_state = {**state, "status": status}

    # Sync to DB
    sync_state_to_db(new_state, config["configurable"]["thread_id"])

    return new_state

from app.agent.state import BlogState
from app.db_utils import db_handler


def sync_state_to_db(state: BlogState, thread_id: str):
    """
    Syncs the current agent state to the blogs metadata collection.
    """
    data = {
        "topic": state.get("topic"),
        "status": state.get("status"),
        "revision_count": state.get("revision_count", 0),
        # We can optionally store the draft preview here for the list view
        "draft_preview": state.get("draft", "")[:200] if state.get("draft") else "",
    }
    db_handler.upsert_blog(thread_id, data)

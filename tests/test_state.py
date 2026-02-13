from app.agent.state import BlogState


def test_blog_state_creation():
    state: BlogState = {
        "topic": "Test Topic",
        "is_duplicate": False,
        "existing_context": "",
        "draft": "",
        "critique": "",
        "revision_count": 0,
        "human_approved": False,
        "human_feedback": "",
        "status": "starting",
    }
    assert state["topic"] == "Test Topic"
    assert state["revision_count"] == 0
    assert not state["is_duplicate"]


def test_blog_state_fixture(empty_state):
    assert empty_state["topic"] == ""
    assert empty_state["revision_count"] == 0

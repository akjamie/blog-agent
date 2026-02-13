import pytest

from app.agent.state import BlogState


@pytest.fixture
def empty_state() -> BlogState:
    return {
        "topic": "",
        "is_duplicate": False,
        "existing_context": "",
        "draft": "",
        "critique": "",
        "revision_count": 0,
        "human_approved": False,
        "human_feedback": "",
        "status": "",
    }


@pytest.fixture
def populated_state() -> BlogState:
    return {
        "topic": "AI Agents in 2024",
        "is_duplicate": False,
        "existing_context": "Some existing context",
        "draft": "Initial draft content",
        "critique": "",
        "revision_count": 1,
        "human_approved": False,
        "human_feedback": "",
        "status": "drafting",
    }

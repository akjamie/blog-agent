from unittest.mock import MagicMock, mock_open, patch

import pytest

from app.agent.nodes.duplication_checker import duplication_check_node
from app.agent.nodes.query_rewriter import query_rewriter_node
from app.agent.nodes.writer import writer_node


@pytest.fixture
def base_state():
    return {
        "topic": "Test Topic",
        "existing_context": "Some context",
        "draft": "",
        "critique": "",
        "revision_count": 0,
        "human_feedback": "",
        "status": "starting",
    }


@pytest.fixture
def mock_config():
    return {"configurable": {"thread_id": "test_thread"}}


@patch("app.agent.nodes.writer.model_loader")
@patch("app.agent.nodes.writer.sync_state_to_db")
@patch("app.prompts.loader.prompt_loader")
def test_writer_node(
    mock_prompt_loader, mock_sync, mock_model_loader, base_state, mock_config
):
    # Setup
    mock_llm = MagicMock()
    mock_llm.invoke.return_value.content = "Generated Draft Content"
    mock_model_loader.get_model.return_value = mock_llm

    # Mock prompt loader
    mock_prompt_loader.get_prompt.return_value = "Mock Prompt"

    # Execute
    new_state = writer_node(base_state, mock_config)

    # Verify
    assert new_state["draft"] == "Generated Draft Content"
    assert new_state["revision_count"] == 1
    assert new_state["status"] == "drafted"
    mock_llm.invoke.assert_called_once()
    mock_sync.assert_called_once()


@patch("app.agent.nodes.query_rewriter.model_loader")
@patch("app.agent.nodes.query_rewriter.sync_state_to_db")
def test_query_rewriter_node(mock_sync, mock_model_loader, base_state, mock_config):
    # Setup
    mock_llm = MagicMock()
    mock_llm.invoke.return_value.content = "optimized query"
    mock_model_loader.get_model.return_value = mock_llm

    # Execute
    new_state = query_rewriter_node(base_state, mock_config)

    # Verify
    assert new_state["rewritten_query"] == "optimized query"
    assert new_state["status"] == "query_rewritten"
    mock_llm.invoke.assert_called_once()


@patch("app.agent.nodes.duplication_checker.glob.glob")
@patch(
    "app.agent.nodes.duplication_checker.open",
    new_callable=mock_open,
    read_data="Existing content similar to draft",
)
@patch("app.agent.nodes.duplication_checker.sync_state_to_db")
@patch("app.agent.nodes.duplication_checker.settings")
def test_duplication_check_node_duplicate(
    mock_settings, mock_sync, mock_file, mock_glob, base_state, mock_config
):
    # Setup
    mock_settings.BLOG_REPO_PATH = "/tmp/blog"
    mock_glob.return_value = ["/tmp/blog/content/posts/old_post.md"]

    # The draft is identical to the "read_data" of the mock_open, so it should be a duplicate
    base_state["draft"] = "Existing content similar to draft"

    # Execute
    new_state = duplication_check_node(base_state, mock_config)

    # Verify
    assert new_state["is_duplicate"] is True
    assert "DUPLICATE CONTENT DETECTED" in new_state["critique"]
    assert new_state["status"] == "duplication_checked"


@patch("app.agent.nodes.duplication_checker.glob.glob")
@patch(
    "app.agent.nodes.duplication_checker.open",
    new_callable=mock_open,
    read_data="Completely different content",
)
@patch("app.agent.nodes.duplication_checker.sync_state_to_db")
@patch("app.agent.nodes.duplication_checker.settings")
def test_duplication_check_node_unique(
    mock_settings, mock_sync, mock_file, mock_glob, base_state, mock_config
):
    # Setup
    mock_settings.BLOG_REPO_PATH = "/tmp/blog"
    mock_glob.return_value = ["/tmp/blog/content/posts/old_post.md"]

    base_state["draft"] = "Unique new draft content"

    # Execute
    new_state = duplication_check_node(base_state, mock_config)

    # Verify
    assert new_state["is_duplicate"] is False
    assert "critique" not in new_state or "DUPLICATE" not in new_state["critique"]

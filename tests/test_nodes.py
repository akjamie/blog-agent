from unittest.mock import MagicMock, patch

import pytest

from app.agent.nodes.research import research_node


@patch("app.agent.nodes.research.model_loader")
@patch("app.agent.nodes.research.sync_state_to_db")
@patch("app.agent.nodes.research.DuckDuckGoSearchResults")
@patch("app.agent.nodes.research.ArxivAPIWrapper")
@patch("app.agent.nodes.research.TavilySearch")
def test_research_node(
    mock_tavily,
    mock_arxiv,
    mock_ddg,
    mock_sync,
    mock_model_loader,
    empty_state,
    mock_config,
):
    # Setup mock response
    mock_llm = MagicMock()
    mock_llm.invoke.return_value = MagicMock(content="Mocked research output")
    mock_model_loader.get_model.return_value = mock_llm

    # Input state
    empty_state["topic"] = "Java 21 Features"
    empty_state["rewritten_query"] = "Java 21 Features query"

    # Execute node
    new_state = research_node(empty_state, mock_config)

    # Assertions
    assert "Mocked research output" in new_state["existing_context"]
    assert new_state["status"] == "researched"
    mock_llm.invoke.assert_called_once()
    mock_sync.assert_called()


@pytest.fixture
def mock_config():
    return {"configurable": {"thread_id": "test_thread"}}

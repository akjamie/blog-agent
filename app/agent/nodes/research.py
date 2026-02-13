import logging

from langchain_community.tools import DuckDuckGoSearchResults
from langchain_community.utilities import ArxivAPIWrapper
from langchain_core.runnables import RunnableConfig
from langchain_tavily import TavilySearch

from app.agent.state import BlogState
from app.agent.utils import sync_state_to_db
from app.config import settings
from app.model_loader import ModelType, model_loader

logger = logging.getLogger(__name__)


def research_node(state: BlogState, config: RunnableConfig) -> BlogState:
    """
    Uses multiple search tools to gather information based on the rewritten query.
    """
    query = state["rewritten_query"]
    topic = state["topic"]
    logger.info(f"--- Researching query: {query} ---")

    # Initialize search tools
    ddg_search = DuckDuckGoSearchResults(max_results=10)
    arxiv_search = ArxivAPIWrapper(load_max_docs=5)

    # Perform searches
    try:
        ddg_results = ddg_search.invoke(query)
    except Exception as e:
        logger.error(f"DuckDuckGo search failed: {e}")
        ddg_results = "DuckDuckGo search failed."

    try:
        arxiv_results = arxiv_search.run(query)
    except Exception as e:
        logger.error(f"Arxiv search failed: {e}")
        arxiv_results = "Arxiv search failed."

    tavily_results = ""
    if settings.TAVILY_API_KEY:
        try:
            # Correct usage with the new langchain-tavily package
            tavily_search = TavilySearch(
                max_results=10, tavily_api_key=settings.TAVILY_API_KEY
            )
            tavily_results = tavily_search.invoke(query)
        except Exception as e:
            logger.error(f"Tavily search failed: {e}")
            tavily_results = "Tavily search failed."

    # Combine search results
    combined_search_results = (
        f"DuckDuckGo Results:\n{ddg_results}\n\nArxiv Results:\n{arxiv_results}"
    )
    if tavily_results:
        combined_search_results += f"\n\nTavily Results:\n{tavily_results}"

    # Use ModelLoader to get the configured model for summarization
    llm = model_loader.get_model(ModelType.SUMMARY)

    from app.prompts.loader import prompt_loader

    prompt = prompt_loader.get_prompt(
        "research", topic=topic, search_results=combined_search_results
    )

    messages = [
        {
            "role": "system",
            "content": "You are a research assistant tasked with gathering deep technical insights.",
        },
        {"role": "user", "content": prompt},
    ]

    response = llm.invoke(messages)

    new_state = {
        **state,
        "search_results": combined_search_results,
        "existing_context": state.get("existing_context", "")
        + "\n\nResearch Summary:\n"
        + response.content,
        "status": "researched",
    }

    sync_state_to_db(new_state, config["configurable"]["thread_id"])

    return new_state

import asyncio
import logging

from ddgs.exceptions import DDGSException, RatelimitException, TimeoutException

from app.config import Settings
from app.research.state import ResearchState, add_trace
from app.tools.web_search import search_web

logger = logging.getLogger(__name__)


async def run_researcher(state: ResearchState, settings: Settings) -> dict:
    try:
        sources = await asyncio.to_thread(
            search_web,
            state["query"],
            settings.web_search_max_results,
        )
    except DDGSException as error:
        logger.warning("Web search failed after retry: %s", error)
        if isinstance(error, TimeoutException):
            summary = "Web search timed out after retrying; continuing without web results."
        elif isinstance(error, RatelimitException):
            summary = "Web search was rate-limited; continuing without web results."
        else:
            summary = "Web search provider failed after retrying; continuing without web results."
        return {
            "web_sources": [],
            "web_search_error": summary,
            "trace": add_trace(state, "Researcher", "failed", summary),
        }

    return {
        "web_sources": sources,
        "trace": add_trace(
            state,
            "Researcher",
            "complete",
            f"Found {len(sources)} web result(s).",
        ),
    }

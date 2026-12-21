from ddgs import DDGS
from ddgs.exceptions import DDGSException, RatelimitException


SEARCH_TIMEOUT_SECONDS = 15
SEARCH_ATTEMPTS = 2


def search_web(query: str, max_results: int = 5) -> list[dict[str, str]]:
    for attempt in range(1, SEARCH_ATTEMPTS + 1):
        try:
            results = DDGS(timeout=SEARCH_TIMEOUT_SECONDS).text(
                query,
                max_results=max_results,
                backend="auto",
            )
            break
        except DDGSException as error:
            if isinstance(error, RatelimitException) or attempt == SEARCH_ATTEMPTS:
                raise

    return [
        {
            "source": str(result.get("title") or result.get("href") or "Web result"),
            "content": str(result.get("body") or ""),
            "kind": "web",
            "url": str(result.get("href") or ""),
        }
        for result in results
        if result.get("body")
    ]

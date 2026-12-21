from ddgs import DDGS
from ddgs.exceptions import DDGSException, RatelimitException
import httpx


SEARCH_TIMEOUT_SECONDS = 15
SEARCH_ATTEMPTS = 2


def _resolve_url(url: str) -> str:
    if not url:
        return ""
    if url.startswith("/"):
        url = f"https://duckduckgo.com{url}"
    if not url.startswith(("https://", "http://")):
        return url
    try:
        response = httpx.get(url, follow_redirects=True, timeout=5)
        return str(response.url)
    except httpx.HTTPError:
        return url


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
            "url": _resolve_url(str(result.get("href") or "")),
        }
        for result in results
        if result.get("body")
    ]

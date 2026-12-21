from ddgs import DDGS
from ddgs.exceptions import DDGSException, RatelimitException
import httpx
from concurrent.futures import ThreadPoolExecutor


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
        response = httpx.head(url, follow_redirects=True, timeout=2)
        return str(response.url)
    except httpx.HTTPError:
        return url


def _resolve_urls(urls: list[str]) -> list[str]:
    with ThreadPoolExecutor(max_workers=max(1, len(urls))) as executor:
        return list(executor.map(_resolve_url, urls))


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

    raw_results = [
        result
        for result in results
        if result.get("body")
    ]
    resolved_urls = _resolve_urls(
        [str(result.get("href") or "") for result in raw_results]
    )
    return [
        {
            "source": str(result.get("title") or result.get("href") or "Web result"),
            "content": str(result.get("body") or ""),
            "kind": "web",
            "url": resolved_url,
        }
        for result, resolved_url in zip(raw_results, resolved_urls)
    ]

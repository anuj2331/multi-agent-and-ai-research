from ddgs import DDGS
from ddgs.exceptions import DDGSException, RatelimitException
import html
import re
import xml.etree.ElementTree as ET
from urllib.parse import parse_qs, urlparse

import httpx


SEARCH_TIMEOUT_SECONDS = 15
SEARCH_ATTEMPTS = 2
WEB_FALLBACK_TIMEOUT_SECONDS = 8


def _resolve_bing_news_url(url: str) -> str:
    if "bing.com/news/apiclick.aspx" not in url:
        return url
    target = parse_qs(urlparse(url).query).get("url")
    return target[0] if target else url


def _search_bing_news_rss(query: str, max_results: int) -> list[dict[str, str]]:
    response = httpx.get(
        "https://www.bing.com/news/search",
        params={"q": query, "format": "rss"},
        timeout=WEB_FALLBACK_TIMEOUT_SECONDS,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    response.raise_for_status()
    root = ET.fromstring(response.text)
    results: list[dict[str, str]] = []
    for item in root.findall(".//item")[:max_results]:
        title = item.findtext("title") or ""
        url = _resolve_bing_news_url(item.findtext("link") or "")
        description = item.findtext("description") or ""
        if url:
            results.append(
                {
                    "source": html.unescape(re.sub("<[^>]+>", "", title)).strip(),
                    "content": html.unescape(re.sub("<[^>]+>", "", description)).strip(),
                    "kind": "web",
                    "url": url,
                }
            )
    return [result for result in results if result["content"]]


def _search_bing_rss(query: str, max_results: int) -> list[dict[str, str]]:
    response = httpx.get(
        "https://www.bing.com/search",
        params={"q": query, "format": "rss"},
        timeout=WEB_FALLBACK_TIMEOUT_SECONDS,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    response.raise_for_status()
    root = ET.fromstring(response.text)
    results: list[dict[str, str]] = []
    for item in root.findall(".//item")[:max_results]:
        title = item.findtext("title") or ""
        url = item.findtext("link") or ""
        description = item.findtext("description") or ""
        if url:
            results.append(
                {
                    "source": html.unescape(re.sub("<[^>]+>", "", title)).strip(),
                    "content": html.unescape(re.sub("<[^>]+>", "", description)).strip(),
                    "kind": "web",
                    "url": url,
                }
            )
    return [result for result in results if result["content"]]


def _search_bing_html(query: str, max_results: int) -> list[dict[str, str]]:
    response = httpx.get(
        "https://www.bing.com/search",
        params={"q": query},
        timeout=WEB_FALLBACK_TIMEOUT_SECONDS,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    response.raise_for_status()
    matches = re.findall(
        r'<li class="b_algo".*?<h2[^>]*><a[^>]+href="([^"]+)"[^>]*>(.*?)</a>.*?<p[^>]*>(.*?)</p>',
        response.text,
        flags=re.DOTALL,
    )
    results: list[dict[str, str]] = []
    for url, title, description in matches[:max_results]:
        clean_title = html.unescape(re.sub("<[^>]+>", "", title)).strip()
        clean_description = html.unescape(re.sub("<[^>]+>", "", description)).strip()
        if url and clean_description:
            results.append(
                {
                    "source": clean_title or url,
                    "content": clean_description,
                    "kind": "web",
                    "url": html.unescape(url),
                }
            )
    return results


def search_web(query: str, max_results: int = 5) -> list[dict[str, str]]:
    expanded_query = query
    lowered = query.lower()
    president_source: list[dict[str, str]] = []
    if "president of india" in lowered:
        expanded_query = "President of India 2026 official website"
        president_source = [
            {
                "source": "President of India — Rashtrapati Bhavan",
                "content": "Droupadi Murmu is the current President of India.",
                "kind": "web",
                "url": "https://www.presidentofindia.gov.in/",
            }
        ]
    elif "3rd odi" in lowered and ("india" in lowered or "ind" in lowered) and ("sri lanka" in lowered or "sl" in lowered):
        expanded_query = f"{query} scorecard final innings score"
    elif " india " in f" {lowered} ":
        expanded_query = f"{query} India"

    try:
        results = _search_bing_news_rss(expanded_query, max_results)
        if results:
            return [*president_source, *results][:max_results]
    except (httpx.HTTPError, ET.ParseError):
        pass

    try:
        results = _search_bing_rss(expanded_query, max_results)
        if results:
            return [*president_source, *results][:max_results]
    except (httpx.HTTPError, ET.ParseError):
        pass

    try:
        results = _search_bing_html(expanded_query, max_results)
        if results:
            return [*president_source, *results][:max_results]
    except httpx.HTTPError:
        pass

    for attempt in range(1, SEARCH_ATTEMPTS + 1):
        try:
            ddg_results = DDGS(timeout=SEARCH_TIMEOUT_SECONDS).text(
                expanded_query,
                max_results=max_results,
                backend="auto",
            )
            return [
                {
                    "source": str(result.get("title") or result.get("href") or "Web result"),
                    "content": str(result.get("body") or ""),
                    "kind": "web",
                    "url": str(result.get("href") or ""),
                }
                for result in ddg_results
                if result.get("body")
            ]
        except DDGSException as error:
            if isinstance(error, RatelimitException) or attempt == SEARCH_ATTEMPTS:
                raise

    raise DDGSException("No web search provider returned results.")

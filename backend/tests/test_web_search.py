from ddgs.exceptions import DDGSException

from app.tools.web_search import search_web


def test_search_web_uses_automatic_backend_selection(monkeypatch) -> None:
    calls: dict[str, object] = {}
    monkeypatch.setattr("app.tools.web_search._search_bing_news_rss", lambda query, max_results: [])
    monkeypatch.setattr("app.tools.web_search._search_bing_rss", lambda query, max_results: [])
    monkeypatch.setattr("app.tools.web_search._search_bing_html", lambda query, max_results: [])

    class StubDDGS:
        def __init__(self, timeout: int) -> None:
            calls["timeout"] = timeout

        def text(self, query: str, max_results: int, backend: str) -> list[dict[str, str]]:
            calls.update(query=query, max_results=max_results, backend=backend)
            return [
                {
                    "title": "Example result",
                    "href": "https://example.com",
                    "body": "Example content.",
                }
            ]

    monkeypatch.setattr("app.tools.web_search.DDGS", StubDDGS)

    results = search_web("example query", max_results=3)

    assert calls == {
        "timeout": 15,
        "query": "example query",
        "max_results": 3,
        "backend": "auto",
    }
    assert results == [
        {
            "source": "Example result",
            "content": "Example content.",
            "kind": "web",
            "url": "https://example.com",
        }
    ]


def test_search_web_retries_transient_provider_error(monkeypatch) -> None:
    calls = 0
    monkeypatch.setattr("app.tools.web_search._search_bing_news_rss", lambda query, max_results: [])
    monkeypatch.setattr("app.tools.web_search._search_bing_rss", lambda query, max_results: [])
    monkeypatch.setattr("app.tools.web_search._search_bing_html", lambda query, max_results: [])

    class StubDDGS:
        def __init__(self, timeout: int) -> None:
            assert timeout == 15

        def text(self, query: str, max_results: int, backend: str) -> list[dict[str, str]]:
            nonlocal calls
            calls += 1
            if calls == 1:
                raise DDGSException("temporary provider error")
            return [{"title": "Current result", "href": "https://example.com", "body": "Latest."}]

    monkeypatch.setattr("app.tools.web_search.DDGS", StubDDGS)

    results = search_web("current query", max_results=1)

    assert calls == 2
    assert results[0]["source"] == "Current result"


def test_search_web_prefers_official_source_for_india_president(monkeypatch) -> None:
    monkeypatch.setattr(
        "app.tools.web_search._search_bing_news_rss",
        lambda query, max_results: [
            {
                "source": "News source",
                "content": "Droupadi Murmu attends an official event.",
                "kind": "web",
                "url": "https://example.com/news",
            }
        ],
    )

    results = search_web("who is the president of india", max_results=5)

    assert results[0]["source"] == "President of India — Rashtrapati Bhavan"
    assert results[0]["url"] == "https://www.presidentofindia.gov.in/"

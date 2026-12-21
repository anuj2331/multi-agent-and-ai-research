import asyncio

from ddgs.exceptions import TimeoutException
from langchain_core.documents import Document
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda

from app.config import Settings
from app.research.assistant import ResearchAssistant
from app.retrieval.retriever import retrieve_documents


class StubVectorStore:
    async def asimilarity_search(self, query: str, k: int) -> list[Document]:
        return [
            Document(
                page_content="Maple is the lower-cost option.",
                metadata={"source": "Comparison notes"},
            )
        ]


def test_research_assistant_traces_agents_and_uses_thread_history() -> None:
    async def run() -> None:
        model = RunnableLambda(lambda _: AIMessage(content="Maple costs less, based on the notes."))
        assistant = ResearchAssistant(
            model,
            StubVectorStore(),
            Settings(),
        )
        first = await assistant.ainvoke(
            {
                "question": "Which option costs less?",
                "enable_web_search": False,
                "document_sources": [],
                "web_sources": [],
                "sources": [],
                "trace": [],
                "messages": [{"role": "user", "content": "Which option costs less?"}],
            }
        )
        assert [event["agent"] for event in first["trace"]] == [
            "Supervisor",
            "Knowledge",
            "Analyst",
            "Verifier",
        ]
        assert first["sources"][0]["source"] == "Comparison notes"

        second = await assistant.ainvoke(
            {
                "question": "Why?",
                "enable_web_search": False,
                "document_sources": [],
                "web_sources": [],
                "sources": [],
                "trace": [],
                "messages": [
                    *first["messages"],
                    {"role": "user", "content": "Why?"},
                ],
            }
        )
        assert len(second["messages"]) == 4
        assert second["messages"][-2]["content"] == "Why?"
        assert second["messages"][-1]["role"] == "assistant"

    asyncio.run(run())


def test_research_assistant_runs_web_research_only_when_enabled(monkeypatch) -> None:
    calls: list[str] = []

    async def fake_researcher(state, settings):
        calls.append(state["query"])
        return {
            "web_sources": [
                {
                    "source": "Example result",
                    "content": "A web result.",
                    "kind": "web",
                    "url": "https://example.com",
                }
            ],
            "trace": [
                *state.get("trace", []),
                {
                    "agent": "Researcher",
                    "status": "complete",
                    "summary": "Found 1 web result.",
                },
            ],
        }

    monkeypatch.setattr("app.research.assistant.run_researcher", fake_researcher)

    async def run(enable_web_search: bool):
        assistant = ResearchAssistant(
            RunnableLambda(lambda _: AIMessage(content="A supported answer.")),
            StubVectorStore(),
            Settings(),
        )
        return await assistant.ainvoke(
            {
                "question": "What does the web say?",
                "enable_web_search": enable_web_search,
                "document_sources": [],
                "web_sources": [],
                "sources": [],
                "trace": [],
                "messages": [
                    {"role": "user", "content": "What does the web say?"},
                ],
            }
        )

    without_web = asyncio.run(run(False))
    assert calls == []
    assert "Researcher" not in [event["agent"] for event in without_web["trace"]]
    with_web = asyncio.run(run(True))
    assert len(calls) == 1
    assert [event["agent"] for event in with_web["trace"]] == [
        "Supervisor",
        "Knowledge",
        "Researcher",
        "Analyst",
        "Verifier",
    ]


def test_retriever_searches_original_question_and_deduplicates_results() -> None:
    searches: list[str] = []

    class DualQueryVectorStore:
        async def asimilarity_search(self, query: str, k: int) -> list[Document]:
            searches.append(query)
            if len(searches) == 1:
                return [
                    Document(
                        page_content="[Page 3]\nExact PDF value: 91%",
                        metadata={"source": "report.pdf"},
                    )
                ]
            return [
                Document(
                    page_content="[Page 3]\nExact PDF value: 91%",
                    metadata={"source": "report.pdf"},
                ),
                Document(
                    page_content="[Page 4]\nSupporting note",
                    metadata={"source": "report.pdf"},
                ),
            ]

    async def run() -> None:
        sources = await retrieve_documents(
            DualQueryVectorStore(),
            "academic grade percentage",
            fallback_query="What is the exact PDF value?",
            limit=10,
        )
        assert searches == [
            "academic grade percentage",
            "What is the exact PDF value?",
        ]
        assert len(sources) == 2
        assert sources[0]["content"].startswith("[Page 3]")

    asyncio.run(run())


def test_research_assistant_continues_when_web_search_times_out(monkeypatch) -> None:
    def timed_out_search(query: str, max_results: int) -> list[dict[str, str]]:
        raise TimeoutException("search provider timed out")

    monkeypatch.setattr("app.agents.researcher.search_web", timed_out_search)

    async def run():
        assistant = ResearchAssistant(
            RunnableLambda(lambda _: AIMessage(content="A cautious answer without web evidence.")),
            StubVectorStore(),
            Settings(),
        )
        return await assistant.ainvoke(
            {
                "question": "What does the web say?",
                "enable_web_search": True,
                "document_sources": [],
                "web_sources": [],
                "sources": [],
                "trace": [],
                "messages": [
                    {"role": "user", "content": "What does the web say?"},
                ],
            }
        )

    result = asyncio.run(run())
    researcher = next(step for step in result["trace"] if step["agent"] == "Researcher")
    assert result["answer"] == "A cautious answer without web evidence."
    assert result["web_sources"] == []
    assert researcher["status"] == "failed"
    assert "timed out" in researcher["summary"]

import asyncio
from types import SimpleNamespace

from fastapi import Request
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda

from app.api import chat as chat_api
from app.config import Settings
from app.research.general_chat import answer_general_question
from app.schemas.requests import ChatRequest


def test_general_chat_answers_with_web_evidence_and_citations() -> None:
    received_messages = []
    sources = [
        {
            "source": "Rainbow",
            "url": "https://example.com/rainbow",
            "content": "Rainbows form when sunlight is refracted and reflected in water droplets.",
            "kind": "web",
        }
    ]

    def answer(prompt_value):
        received_messages.extend(prompt_value.to_messages())
        return AIMessage(content="A general answer.")

    result = asyncio.run(
        answer_general_question(
            RunnableLambda(answer),
            "Explain how rainbows form.",
            [{"role": "user", "content": "What is light?"}],
            sources,
        )
    )

    assert result == "A general answer."
    assert received_messages[0].type == "system"
    assert "Never invent sources or links" in received_messages[0].content
    assert "https://example.com/rainbow" in received_messages[-1].content
    assert "[Rainbow]" in received_messages[-1].content
    assert "Explain how rainbows form." in received_messages[-1].content


def test_general_chat_returns_and_persists_web_sources(monkeypatch) -> None:
    source = {
        "source": "Example source",
        "url": "https://example.com/result",
        "content": "Relevant web result.",
        "kind": "web",
    }
    persisted: dict[str, object] = {}

    async def get_saved_thread(settings, thread_id):
        return None

    async def search_web(state, settings):
        return {"web_sources": [source], "trace": []}

    async def answer_question(model, question, messages, web_sources):
        assert web_sources == [source]
        return "A sourced answer."

    async def save_thread(settings, thread_id, question, answer, messages):
        persisted["messages"] = messages

    monkeypatch.setattr(chat_api, "get_settings", Settings)
    monkeypatch.setattr(chat_api, "get_saved_thread", get_saved_thread)
    monkeypatch.setattr(chat_api, "run_researcher", search_web)
    monkeypatch.setattr(chat_api, "answer_general_question", answer_question)
    monkeypatch.setattr(chat_api, "save_thread", save_thread)

    request = Request(
        {
            "type": "http",
            "app": SimpleNamespace(state=SimpleNamespace(model=object())),
        }
    )
    result = asyncio.run(
        chat_api.general_chat(
            ChatRequest(question="Search for an example", thread_id="general-thread"),
            request,
        )
    )

    assert result.answer == "A sourced answer."
    assert [item.url for item in result.sources] == ["https://example.com/result"]
    saved_messages = persisted["messages"]
    assert saved_messages[-1]["sources"] == [source]


def test_general_chat_does_not_answer_from_model_knowledge_without_web_sources(
    monkeypatch,
) -> None:
    persisted: dict[str, object] = {}

    async def get_saved_thread(settings, thread_id):
        return None

    async def search_web(state, settings):
        return {
            "web_sources": [],
            "web_search_error": "Web search timed out.",
        }

    async def answer_question(*args):
        raise AssertionError("The model must not answer without current web sources.")

    async def save_thread(settings, thread_id, question, answer, messages):
        persisted["answer"] = answer

    monkeypatch.setattr(chat_api, "get_settings", Settings)
    monkeypatch.setattr(chat_api, "get_saved_thread", get_saved_thread)
    monkeypatch.setattr(chat_api, "run_researcher", search_web)
    monkeypatch.setattr(chat_api, "answer_general_question", answer_question)
    monkeypatch.setattr(chat_api, "save_thread", save_thread)

    request = Request(
        {
            "type": "http",
            "app": SimpleNamespace(state=SimpleNamespace(model=object())),
        }
    )
    result = asyncio.run(
        chat_api.general_chat(
            ChatRequest(question="What is the latest?", thread_id="current-thread"),
            request,
        )
    )

    assert result.sources == []
    assert "Web search timed out." in result.answer
    assert "can't provide a current answer" in result.answer
    assert persisted["answer"] == result.answer


def test_research_chat_loads_and_saves_thread(monkeypatch) -> None:
    settings = Settings()
    persisted: dict[str, object] = {}
    previous_messages = [{"role": "assistant", "content": "Earlier answer."}]

    async def get_saved_thread(received_settings, thread_id):
        assert received_settings is settings
        assert thread_id == "research-thread"
        return {"messages": list(previous_messages)}

    async def run_research(state):
        assert state["messages"] == [
            *previous_messages,
            {"role": "user", "content": "Next question"},
        ]
        return {
            **state,
            "answer": "Research answer.",
            "sources": [],
            "trace": [],
        }

    async def save_thread(received_settings, thread_id, question, answer, messages):
        persisted["settings"] = received_settings
        persisted["thread_id"] = thread_id
        persisted["question"] = question
        persisted["answer"] = answer
        persisted["messages"] = messages

    monkeypatch.setattr(chat_api, "get_settings", lambda: settings)
    monkeypatch.setattr(chat_api, "get_saved_thread", get_saved_thread)
    monkeypatch.setattr(chat_api, "save_thread", save_thread)

    request = Request(
        {
            "type": "http",
            "app": SimpleNamespace(
                state=SimpleNamespace(
                    research_assistant=SimpleNamespace(ainvoke=run_research)
                )
            ),
        }
    )
    result = asyncio.run(
        chat_api.chat(
            ChatRequest(question="Next question", thread_id="research-thread"),
            request,
        )
    )

    assert result.answer == "Research answer."
    assert persisted == {
        "settings": settings,
        "thread_id": "research-thread",
        "question": "Next question",
        "answer": "Research answer.",
        "messages": [
            *previous_messages,
            {"role": "user", "content": "Next question"},
        ],
    }

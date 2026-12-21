import asyncio

from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda

from app.config import Settings
from app.llm import create_chat_model


def test_chat_model_uses_cohere_when_groq_fails(monkeypatch) -> None:
    attempted: list[str] = []

    def create_provider(provider: str, settings: Settings):
        if provider == "groq":
            def unavailable(_: object) -> AIMessage:
                attempted.append("groq")
                raise RuntimeError("provider unavailable")

            return RunnableLambda(unavailable)
        if provider == "cohere":
            def available(_: object) -> AIMessage:
                attempted.append("cohere")
                return AIMessage(content="Cohere fallback response")

            return RunnableLambda(available)
        return None

    monkeypatch.setattr("app.llm._create_provider_model", create_provider)
    model = create_chat_model(
        Settings(
            ai_provider="groq",
            groq_api_key="test-groq-key",
            cohere_api_key="test-cohere-key",
        )
    )

    result = asyncio.run(model.ainvoke("test prompt"))

    assert result.content == "Cohere fallback response"
    assert attempted == ["groq", "cohere"]

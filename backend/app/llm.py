import logging

from langchain_core.language_models import BaseChatModel
from langchain_core.runnables import Runnable

from app.config import Settings

logger = logging.getLogger(__name__)

PROVIDER_ORDER = ("groq", "cohere", "azure")


def _create_provider_model(
    provider: str,
    settings: Settings,
) -> BaseChatModel | None:
    temperature = 0.2

    if provider == "groq" and settings.groq_api_key:
        from langchain_groq import ChatGroq

        return ChatGroq(
            model=settings.groq_model,
            api_key=settings.groq_api_key,
            temperature=temperature,
        )

    if provider == "cohere" and settings.cohere_api_key:
        from langchain_cohere import ChatCohere

        return ChatCohere(
            model=settings.cohere_model,
            cohere_api_key=settings.cohere_api_key,
            temperature=temperature,
        )

    if provider == "azure" and settings.azure_openai_api_key:
        missing = [
            name
            for name, value in (
                ("AZURE_OPENAI_ENDPOINT", settings.azure_openai_endpoint),
                ("AZURE_OPENAI_DEPLOYMENT_NAME", settings.azure_openai_deployment_name),
            )
            if not value
        ]
        if missing:
            raise RuntimeError(f"Missing Azure OpenAI settings: {', '.join(missing)}")

        from langchain_openai import AzureChatOpenAI

        return AzureChatOpenAI(
            azure_deployment=settings.azure_openai_deployment_name,
            azure_endpoint=settings.azure_openai_endpoint,
            api_key=settings.azure_openai_api_key,
            api_version=settings.azure_openai_api_version,
            temperature=temperature,
        )

    return None


def create_chat_model(settings: Settings) -> Runnable:
    primary = settings.ai_provider.lower().strip()
    if primary not in PROVIDER_ORDER:
        raise RuntimeError(
            f"Unsupported AI_PROVIDER '{primary}'. Use {', '.join(PROVIDER_ORDER)}."
        )

    provider_order = (primary, *(provider for provider in PROVIDER_ORDER if provider != primary))
    models: list[BaseChatModel] = []
    model_providers: list[str] = []
    skipped: list[str] = []
    for provider in provider_order:
        try:
            model = _create_provider_model(provider, settings)
        except RuntimeError as error:
            skipped.append(f"{provider}: {error}")
            continue
        if model is not None:
            models.append(model)
            model_providers.append(provider)

    if not models:
        details = f" Provider configuration errors: {'; '.join(skipped)}" if skipped else ""
        raise RuntimeError(
            f"No configured AI provider has a usable API key. Check AI_PROVIDER and provider settings.{details}"
        )

    logger.info("Configured AI providers for failover: %s", ", ".join(model_providers))

    if len(models) == 1:
        return models[0]
    return models[0].with_fallbacks(models[1:])


def get_model_name(settings: Settings) -> str:
    provider = settings.ai_provider.lower().strip()
    names = {
        "groq": settings.groq_model,
        "cohere": settings.cohere_model,
        "azure": settings.azure_openai_deployment_name or "Azure OpenAI",
    }
    return names.get(provider, provider)

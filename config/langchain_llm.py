"""LangChain chat model – Ollama, OpenAI, Anthropic, or Google from settings."""

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_ollama import ChatOllama

from config.settings import Provider, settings


def get_chat_model(temperature: float | None = None, for_tools: bool = False) -> BaseChatModel:
    temp = temperature if temperature is not None else settings.temperature
    provider = settings.default_provider

    if provider == Provider.OLLAMA:
        model = settings.ollama_tool_model if for_tools else settings.ollama_model
        return ChatOllama(
            model=model,
            base_url=settings.ollama_base_url,
            temperature=temp,
        )

    if provider == Provider.ANTHROPIC:
        if settings.anthropic_api_key is None:
            raise ValueError("ANTHROPIC_API_KEY not set.")
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(
            model=settings.anthropic_model,
            api_key=settings.anthropic_api_key.get_secret_value(),
            temperature=temp,
        )

    if provider == Provider.GOOGLE:
        if settings.google_api_key is None:
            raise ValueError("GOOGLE_API_KEY not set.")
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
        except ImportError as e:
            raise ImportError(
                "Install Google support: pip install langchain-google-genai"
            ) from e

        return ChatGoogleGenerativeAI(
            model=settings.google_model,
            google_api_key=settings.google_api_key.get_secret_value(),
            temperature=temp,
        )

    if settings.openai_api_key is None:
        raise ValueError("OPENAI_API_KEY not set. Use DEFAULT_PROVIDER=ollama.")

    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=settings.openai_model,
        api_key=settings.openai_api_key.get_secret_value(),
        temperature=temp,
    )

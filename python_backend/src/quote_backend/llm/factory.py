from ..settings import get_settings
from .base import LLMClient


def get_llm():
    settings = get_settings()

    provider = settings.LLM_PROVIDER.lower()

    if provider == "gemini":
        from .gemini_client import GeminiClient
        return GeminiClient(
            api_key=settings.GEMINI_API_KEY,
            model=settings.GEMINI_MODEL,
            max_retries=settings.LLM_MAX_RETRIES,
            retry_base_delay=settings.LLM_RETRY_BASE_DELAY,
            debug_dir=settings.LLM_DEBUG_DIR,
        )

    elif provider == "openai":
        from .openai_client import OpenAIClient
        return OpenAIClient(
            api_key=settings.OPENAI_API_KEY
        )

    elif provider == "claude":
        from .anthropic_claude import ClaudeClient
        return ClaudeClient(
            api_key=settings.ANTHROPIC_API_KEY,
            model=settings.CLAUDE_MODEL,
            max_retries=settings.LLM_MAX_RETRIES,
            retry_base_delay=settings.LLM_RETRY_BASE_DELAY,
            debug_dir=settings.LLM_DEBUG_DIR,
        )

    elif provider == "fake":
        from .fake_client import FakeLLMClient
        return FakeLLMClient()

    else:
        raise ValueError(f"Unsupported LLM provider: {provider}")


import os
from functools import lru_cache
from dotenv import load_dotenv

load_dotenv()


class Settings:
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "gemini")
    GEMINI_API_KEY: str | None = os.getenv("GEMINI_API_KEY")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    GEMINI_MAX_RETRIES: int = int(os.getenv("GEMINI_MAX_RETRIES", "3"))
    GEMINI_RETRY_BASE_DELAY: float = float(os.getenv("GEMINI_RETRY_BASE_DELAY", "1.0"))
    LLM_DEBUG_DIR: str = os.getenv("LLM_DEBUG_DIR", "debug_llm")

    OPENAI_API_KEY: str | None = os.getenv("OPENAI_API_KEY")

    EXTRACTION_PROMPT_FILE: str = os.getenv(
        "NORMALIZATION_PROMPT_FILE",
        "src/quote_backend/prompts/extraction_prompt.txt"
    )
    NORMALIZATION_PROMPT_FILE: str = os.getenv(
        "NORMALIZATION_PROMPT_FILE",
        "src/quote_backend/prompts/normalization_prompt.txt",
    )
    PRICING_PROMPT_FILE: str = os.getenv(
        "PRICING_PROMPT_FILE",
        "src/quote_backend/prompts/pricing_prompt.txt",
    )

    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"

    PROMPT_FILE: str = os.getenv(
        "PROMPT_FILE",
        "prompts/lakatos_acelszerkezet_master_prompt_json_v2.txt"
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()



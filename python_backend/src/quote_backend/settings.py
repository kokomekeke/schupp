import os
from functools import lru_cache
from dotenv import load_dotenv

load_dotenv()


class Settings:
    GEMINI_API_KEY: str | None = os.getenv("GEMINI_API_KEY")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    OPENAI_API_KEY: str | None = os.getenv("OPENAI_API_KEY")

    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "gemini")

    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"

    PROMPT_FILE: str = os.getenv(
        "PROMPT_FILE",
        "prompts/lakatos_acelszerkezet_master_prompt_json_v2.txt"
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()



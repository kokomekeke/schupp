import os
from functools import lru_cache
from dotenv import load_dotenv

load_dotenv()
print("adawdad test hely: ",os.getcwd())

class Settings:
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "gemini")
    GEMINI_API_KEY: str | None = os.getenv("GEMINI_API_KEY")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    LLM_MAX_RETRIES: int = int(os.getenv("LLM_MAX_RETRIES", "3"))
    LLM_RETRY_BASE_DELAY: float = float(os.getenv("LLM_RETRY_BASE_DELAY", "1.0"))
    LLM_DEBUG_DIR: str = os.getenv("LLM_DEBUG_DIR", "debug_llm")

    ANTHROPIC_API_KEY: str | None = os.getenv("ANTHROPIC_API_KEY")
    CLAUDE_MODEL: str = "claude-sonnet-4-5"
    OPENAI_API_KEY: str | None = os.getenv("OPENAI_API_KEY")

    EXTRACTION_PROMPT_FILE: str = os.getenv(
        "EXTRACTION_PROMPT_FILE",  # ← ez volt a hiba
        "prompts/extraction_prompt.txt"
    )
    NORMALIZATION_PROMPT_FILE: str = os.getenv(
        "NORMALIZATION_PROMPT_FILE",
        "prompts/normalization_prompt.txt",
    )
    PRICING_PROMPT_FILE: str = os.getenv(
        "PRICING_PROMPT_FILE",
        "prompts/pricing_prompt.txt",
    )

    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"

    PROMPT_FILE: str = os.getenv(
        "PROMPT_FILE",
        "prompts/lakatos_acelszerkezet_master_prompt_json_v2.txt"
    )
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_DIR: str = os.getenv("LOG_DIR", "logs")
    LOG_FILENAME: str = os.getenv("LOG_FILENAME", "app.log")

    DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql+psycopg://tndr22_user:tndr22_password@localhost:5432/tndr22_db")

@lru_cache
def get_settings() -> Settings:
    return Settings()



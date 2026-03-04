import json
from typing import Dict, Any

from .base import LLMClient


class GeminiClient(LLMClient):

    def __init__(self, api_key: str, model: str = "gemini-2.5-flash"):
        from google import genai

        self.client = genai.Client(api_key=api_key)
        self.model = model

    @property
    def name(self) -> str:
        return "gemini"

    async def generate_json(self, system: str, user: str) -> Dict[str, Any]:

        prompt = f"""
SYSTEM INSTRUCTIONS:
{system}

USER DATA:
{user}

Return ONLY valid JSON.
"""

        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
        )

        text = response.text.strip()

        # JSON parse
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            raise ValueError(f"Gemini returned invalid JSON:\n{text}")

        
# app/llm/fake_client.py
from typing import Dict, Any
from .base import LLMClient


class FakeLLMClient(LLMClient):
    @property
    def name(self) -> str:
        return "fake"

    async def generate_json(self, system: str, user: str) -> Dict[str, Any]:
        # MVP-hez: visszaadunk egy minimálisan használható választ.
        return {
            "cover_letter_markdown": "Tisztelt Partnerünk!\n\nKöszönjük megkeresését, az alábbiakban küldjük árajánlatunkat.\n",
            "payment_terms": "",
            "delivery_time": "",
            "missing_fields": ["payment_terms", "delivery_time"]
        }


# app/llm/base.py
from abc import ABC, abstractmethod
from typing import Dict, Any


class LLMClient(ABC):

    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @abstractmethod
    async def generate_json(self, system: str, user: str):
        pass


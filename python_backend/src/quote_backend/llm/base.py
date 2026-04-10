# app/llm/base.py
from abc import ABC, abstractmethod
from typing import Dict, Any, List


class LLMClient(ABC):

    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @abstractmethod
    async def generate_json(self, system: str, user: str) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def upload_file(self, file_path: str) -> str:
        pass

    @abstractmethod
    async def generate_json_from_file_id(
        self,
        system: str,
        user: str,
        file_id: str,
        response_schema: Any | None = None,
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def delete_uploaded_file(self, file_id: str) -> None:
        pass


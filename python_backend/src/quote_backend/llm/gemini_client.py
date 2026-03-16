import datetime
import json
from abc import ABC
from typing import Dict, Any, List

from .base import LLMClient


class GeminiClient(LLMClient, ABC):

    def __init__(self, api_key: str, model: str = "gemini-2.5-flash"):
        from google import genai
        from google.genai import types
        self.client = genai.Client(api_key=api_key)
        self.types = types
        self.model = model

    @property
    def name(self) -> str:
        return "gemini"

    async def generate_json(self, system: str, user: str) -> Dict[str, Any]:
        config = self.types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
        )

        response = self.client.models.generate_content(
            model=self.model,
            contents=user,
            config=config,
        )

        if hasattr(response, "parsed") and response.parsed is not None:
            return response.parsed

        if response.text:
            import json
            return json.loads(response.text)

        raise ValueError("Gemini returned empty response.")

    async def generate_json_from_pdfs(
        self,
        system: str,
        user: str,
        pdf_paths: List[str],
        response_schema: Any | None = None,
    ) -> Dict[str, Any]:
        uploaded_files = []
        print("Start: generate_json_from_pdfs")
        start_time = datetime.datetime.now()
        print("Start: generate_json_from_pdfs")
        try:
            for pdf_path in pdf_paths:
                uploaded = self.client.files.upload(file=pdf_path)
                uploaded_files.append(uploaded)

            contents = [user, *uploaded_files]

            config_kwargs = {
                "system_instruction": system,
                "response_mime_type": "application/json",
            }

            if response_schema is not None:
                config_kwargs["response_schema"] = response_schema

            config = self.types.GenerateContentConfig(**config_kwargs)

            response = self.client.models.generate_content(
                model=self.model,
                contents=contents,
                config=config,
            )
            end_time = datetime.datetime.now()
            print(f"time passed for thinking: {end_time - start_time}")
            if hasattr(response, "parsed") and response.parsed is not None:
                return response.parsed

            if response.text:
                print("RAW GEMINI RESPONSE START")
                print(response.text)
                print("RAW GEMINI RESPONSE END")

                import json
                cleaned = response.text.strip()
                cleaned = cleaned.replace("```json", "").replace("```", "").strip()
                try:
                    return json.loads(cleaned)
                except json.JSONDecodeError as e:
                    raise ValueError(
                        f"Gemini returned invalid JSON at line {e.lineno}, column {e.colno}: {e.msg}\n"
                        f"Snippet around error:\n{cleaned[max(0, e.pos - 300):e.pos + 300]}"
                    )

            raise ValueError("Gemini returned empty response.")

        finally:
            for uploaded in uploaded_files:
                try:
                    self.client.files.delete(name=uploaded.name)
                except Exception:
                    pass






        
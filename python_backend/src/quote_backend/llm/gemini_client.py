import datetime
import json
import os
import time
import uuid
from pathlib import Path
from abc import ABC
from typing import Dict, Any, List, Optional

from .base import LLMClient


class GeminiClient(LLMClient, ABC):

    def __init__(self,
                 api_key: str,
                 model: str = "gemini-2.5-flash",
                 max_retries: int = 3,
                 retry_base_delay: float = 1.0,
                 debug_dir: str = "debug_llm"
                 ):
        if not api_key:
            raise ValueError("GEMINI_API_KEY is missing.")

        from google import genai
        from google.genai import types
        self.client = genai.Client(api_key=api_key)
        self.types = types
        self.model = model
        self.max_retries = max_retries
        self.retry_base_delay = retry_base_delay
        self.debug_dir = Path(debug_dir)
        self.debug_dir.mkdir(exist_ok=True)

    @property
    def name(self) -> str:
        return "gemini"

    async def generate_json(self, system: str, user: str) -> Dict[str, Any]:
        config = self.types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            max_output_tokens=65536,
        )

        return self._call_with_retry(
            mode="text_only",
            system=system,
            user=user,
            request_fn=lambda: self.client.models.generate_content(
                model=self.model,
                contents=user,
                config=config,
            ),
        )

    async def generate_json_from_pdfs(
        self,
        system: str,
        user: str,
        pdf_paths: List[str],
        response_schema: Any | None = None,
    ) -> Dict[str, Any]:
        uploaded_files = []

        start_time = datetime.datetime.now()
        print("Start: generate_json_from_pdfs")
        try:
            for pdf_path in pdf_paths:
                uploaded = self.client.files.upload(
                    file=pdf_path,
                    config={"mime_type": "application/pdf"},
                )
                uploaded_files.append(uploaded)

            contents = [
                {"role": "user", "parts": [{"text": user}]},
                *uploaded_files
            ]

            config_kwargs = {
                "system_instruction": system,
                "response_mime_type": "application/json",
            }

            if response_schema is not None:
                config_kwargs["response_schema"] = response_schema

            config = self.types.GenerateContentConfig(**config_kwargs)
            print("End: generate_json_from_pdfs")

            return self._call_with_retry(
                mode="pdf_input",
                system=system,
                user=user,
                request_fn=lambda: self.client.models.generate_content(
                    model=self.model,
                    contents=contents,
                    config=config,
                )
            )

        finally:
            for uploaded in uploaded_files:
                try:
                    self.client.files.delete(name=uploaded.name)
                except Exception:
                    pass

    def _call_with_retry(
            self,
            mode: str,
            system: str,
            user: str,
            request_fn,
    ) -> Dict[str, Any]:
        print(f"[GeminiClient] Starting request. mode={mode}") 
        last_error: Optional[Exception] = None
        request_id = str(uuid.uuid4())

        for attempt in range(1, self.max_retries + 1):
            try:
                print(f"[GeminiClient] request_id={request_id} mode={mode} attempt={attempt}/{self.max_retries}")
                response = request_fn()

                parsed = self._parse_response(response, request_id=request_id, mode=mode)
                self._write_debug_file(
                    request_id=request_id,
                    suffix=f"attempt_{attempt}_success.json",
                    content=json.dumps(parsed, ensure_ascii=False, indent=2),
                )
                return parsed

            except Exception as e:
                last_error = e

                error_text = f"{type(e).__name__}: {str(e)}"
                print(f"[GeminiClient] ERROR request_id={request_id} attempt={attempt}: {error_text}")
                self._write_debug_file(
                    request_id=request_id,
                    suffix=f"attempt_{attempt}_error.txt",
                    content=(
                        f"mode={mode}\n"
                        f"attempt={attempt}\n"
                        f"error_type={type(e).__name__}\n"
                        f"error={str(e)}\n\n"
                        f"SYSTEM:\n{system}\n\n"
                        f"USER:\n{user}\n"
                    ),
                )

                if not self._should_retry(e, attempt):
                    break

                sleep_s = self.retry_base_delay * (2 ** (attempt-1))
                print(f"[GeminiClient] retrying in {sleep_s:.1f}s...")
                time.sleep(sleep_s)

        raise RuntimeError(
            f"Gemini request failed after {self.max_retries} attempts. "
            f"Last error: {type(last_error).__name__}: {last_error}"
        ) from last_error


    def _parse_response(self, response: Any, request_id: str, mode:str) -> Dict[str, Any]:
        if hasattr(response, "parsed") and response.parsed is not None:
            parsed = response.parsed
            if isinstance(parsed, dict):
                return parsed
            if hasattr(parsed, "model_dump"):
                return parsed.model_dump()
            return json.loads(json.dumps(parsed, ensure_ascii=False))

        text = getattr(response, "text", None)
        if not text:
            self._write_debug_file(
                request_id=request_id,
                suffix="empty_response.txt",
                content=repr(response),
            )
            raise ValueError("Gemini returned empty response text.")

        self._write_debug_file(
            request_id=request_id,
            suffix=f"{mode}_raw_response.txt",
            content=text,
        )

        cleaned = self._clean_json_text(text)

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            snippet_start = max(0, e.pos - 400)
            snippet_end = min(len(cleaned), e.pos + 400)
            snippet = cleaned[snippet_start:snippet_end]

            self._write_debug_file(
                request_id=request_id,
                suffix="json_decode_error.txt",
                content=(
                    f"line={e.lineno}\n"
                    f"column={e.colno}\n"
                    f"msg={e.msg}\n\n"
                    f"SNIPPET:\n{snippet}\n"
                ),
            )

            raise ValueError(
                f"Invalid JSON from Gemini at line {e.lineno}, column {e.colno}: {e.msg}"
            )

    def _clean_json_text(self, text:str) -> str:
        cleaned = text.strip()
        cleaned = cleaned.replace("```json", "").replace("```", "").strip()
        return cleaned

    def _should_retry(self, error: Exception, attempt: int) -> bool:
        if attempt >= self.max_retries:
            return False

        msg =str(error).lower()

        transient_markers = [
            "429",
            "rate limit",
            "resource exhausted",
            "503",
            "deadline",
            "timeout",
            "temporarily unavailable",
            "internal error",
            "connection reset",
            "service unavailable",
        ]
        if any(marker in msg for marker in transient_markers):
            return True
        return False


    def _write_debug_file(self, request_id: str, suffix: str, content: str) -> None:
        path = self.debug_dir / f"{request_id}_{suffix}"
        path.write_text(content, encoding="utf-8")




import json
import time
import uuid
from pathlib import Path
from abc import ABC
from typing import Dict, Any, List, Optional

from .base import LLMClient
import anthropic


class ClaudeClient(LLMClient, ABC):
    FILES_BETA = "files-api-2025-04-14"

    def __init__(
        self,
        api_key: str,
        model: str = "claude-sonnet-4-5",
        max_retries: int = 3,
        retry_base_delay: float = 1.0,
        debug_dir: str = "debug_llm",
        max_tokens: int = 18384,
    ):
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY is missing.")


        self.client = anthropic.Anthropic(
            api_key=api_key,
            default_headers={
                "anthropic-beta": self.FILES_BETA,
            },
        )

        self.model = model
        self.max_retries = max_retries
        self.retry_base_delay = retry_base_delay
        self.max_tokens = max_tokens
        self.debug_dir = Path(debug_dir)
        self.debug_dir.mkdir(exist_ok=True)

    @property
    def name(self) -> str:
        return "claude"

    async def generate_json(self, system: str, user: str) -> Dict[str, Any]:
        print("ClaudeClient.generate_json called")
        return self._call_with_retry(
            mode="text_only",
            system=system,
            user=user,
            request_fn=lambda: self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=system,
                messages=[
                    {
                        "role": "user",
                        "content": (
                            f"{user}\n\n"
                            "Return ONLY valid JSON. Do not include markdown fences."
                        ),
                    }
                ],
            ),
        )
    

    async def upload_file(self, file_path: str) -> str:
        uploaded = self.client.beta.files.upload(file=Path(file_path))
        return uploaded.id


    async def generate_json_from_pdfs(
        self,
        system: str,
        user: str,
        pdf_paths: List[str],
        response_schema: Any | None = None,
    ) -> Dict[str, Any]:
        uploaded_files = []

        print("ClaudeClient.generate_json_from_pdfs called")
        try:
            for pdf_path in pdf_paths:
                print(f"Uploading PDF: {pdf_path}")
                uploaded = self.client.beta.files.upload(file=Path(pdf_path))
                print(f"Uploaded OK: {uploaded.id}")

                uploaded_files.append(uploaded)

            user_content: List[Dict[str, Any]] = [
                {
                    "type": "text",
                    "text": user,
                }
            ]

            for uploaded in uploaded_files:
                user_content.append(
                    {
                        "type": "document",
                        "source": {
                            "type": "file",
                            "file_id": uploaded.id,
                        },
                    }
                )

            print("End: generate_json_from_pdfs")

            print("response_schema is None:", response_schema is None)
            print("response_schema type:", type(response_schema))

            if response_schema is None:
                raise ValueError("Claude PDF extraction requires response_schema.")

            strict_schema = self._make_strict_json_schema(response_schema)
            return self._call_with_retry(
                mode="pdf_input_structured",
                system=system,
                user=user,
                request_fn=lambda: self.client.messages.create(
                    model=self.model,
                    max_tokens=self.max_tokens,
                    system=system,
                    tools=[
                        {
                            "name": "return_json",
                            "description": "Return the final structured JSON result.",
                            "input_schema": strict_schema,
                            "strict": True,
                        }
                    ],
                    tool_choice={
                        "type": "tool",
                        "name": "return_json",
                    },
                    messages=[
                        {
                            "role": "user",
                            "content": user_content,
                        }
                    ],
                ),
            )

        finally:
            for uploaded in uploaded_files:
                try:
                    self.client.beta.files.delete(uploaded.id)

                except Exception:
                    pass

    def _call_with_retry(
        self,
        mode: str,
        system: str,
        user: str,
        request_fn,
    ) -> Dict[str, Any]:
        print(f"[ClaudeClient] Starting request. mode={mode}")
        last_error: Optional[Exception] = None
        request_id = str(uuid.uuid4())

        for attempt in range(1, self.max_retries + 1):
            try:
                print(
                    f"[ClaudeClient] request_id={request_id} "
                    f"mode={mode} attempt={attempt}/{self.max_retries}"
                )

                response = request_fn()
                print(f"[ClaudeClient] Received response for request_id={request_id} mode={mode}")
                print(f"Response content: {getattr(response, 'content', None)}")
                print(f"Response raw: {repr(response)}")
                parsed = self._parse_response(
                    response=response,
                    request_id=request_id,
                    mode=mode,
                )

                self._write_debug_file(
                    request_id=request_id,
                    suffix=f"attempt_{attempt}_success.json",
                    content=json.dumps(parsed, ensure_ascii=False, indent=2),
                )
                return parsed

            except Exception as e:
                last_error = e

                error_text = f"{type(e).__name__}: {str(e)}"
                print(
                    f"[ClaudeClient] ERROR request_id={request_id} "
                    f"attempt={attempt}: {error_text}"
                )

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

                sleep_s = self.retry_base_delay * (2 ** (attempt - 1))
                print(f"[ClaudeClient] retrying in {sleep_s:.1f}s...")
                time.sleep(sleep_s)

        raise RuntimeError(
            f"Claude request failed after {self.max_retries} attempts. "
            f"Last error: {type(last_error).__name__}: {last_error}"
        ) from last_error

    def _parse_response(
        self,
        response: Any,
        request_id: str,
        mode: str,
    ) -> Dict[str, Any]:
        print(f"[ClaudeClient] Parsing response for request_id={request_id} mode={mode}")
        content_blocks = getattr(response, "content", None) or []

        for block in content_blocks:
            block_type = getattr(block, "type", None)

            if block_type == "tool_use":
                tool_input = getattr(block, "input", None)

                if isinstance(tool_input, dict):
                    return tool_input

                if hasattr(tool_input, "model_dump"):
                    return tool_input.model_dump()

                return json.loads(json.dumps(tool_input, ensure_ascii=False))

        text_parts: List[str] = []
        for block in content_blocks:
            if getattr(block, "type", None) == "text":
                text_value = getattr(block, "text", None)
                if text_value:
                    text_parts.append(text_value)

        text = "\n".join(text_parts).strip()

        if not text:
            self._write_debug_file(
                request_id=request_id,
                suffix="empty_response.txt",
                content=repr(response),
            )
            raise ValueError("Claude returned empty response text.")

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
                f"Invalid JSON from Claude at line {e.lineno}, "
                f"column {e.colno}: {e.msg}"
            ) from e

    def _clean_json_text(self, text: str) -> str:
        cleaned = text.strip()
        cleaned = cleaned.replace("```json", "").replace("```", "").strip()
        return cleaned

    def _should_retry(self, error: Exception, attempt: int) -> bool:
        if attempt >= self.max_retries:
            return False

        msg = str(error).lower()

        transient_markers = [
            "429",
            "rate limit",
            "overloaded",
            "503",
            "deadline",
            "timeout",
            "temporarily unavailable",
            "internal server error",
            "apierror",
            "connection reset",
            "service unavailable",
        ]
        return any(marker in msg for marker in transient_markers)

    def _write_debug_file(self, request_id: str, suffix: str, content: str) -> None:
        path = self.debug_dir / f"{request_id}_{suffix}"
        path.write_text(content, encoding="utf-8")

    def _make_strict_json_schema(self, schema: Any) -> Any:
        if isinstance(schema, dict):
            schema = dict(schema)

            if schema.get("type") == "object":
                schema.setdefault("additionalProperties", False)

            if "pattern" in schema:
                schema.pop("pattern", None)

            if "properties" in schema and isinstance(schema["properties"], dict):
                schema["properties"] = {
                    key: self._make_strict_json_schema(value)
                    for key, value in schema["properties"].items()
                }

            if "items" in schema:
                schema["items"] = self._make_strict_json_schema(schema["items"])

            if "anyOf" in schema and isinstance(schema["anyOf"], list):
                schema["anyOf"] = [self._make_strict_json_schema(x) for x in schema["anyOf"]]

            if "oneOf" in schema and isinstance(schema["oneOf"], list):
                schema["oneOf"] = [self._make_strict_json_schema(x) for x in schema["oneOf"]]

            if "allOf" in schema and isinstance(schema["allOf"], list):
                schema["allOf"] = [self._make_strict_json_schema(x) for x in schema["allOf"]]

            if "$defs" in schema and isinstance(schema["$defs"], dict):
                schema["$defs"] = {
                    key: self._make_strict_json_schema(value)
                    for key, value in schema["$defs"].items()
                }

            return schema

        elif isinstance(schema, list):
            return [self._make_strict_json_schema(x) for x in schema]

        return schema 





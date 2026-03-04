from openai import OpenAI
import json
from .base import LLMClient


client = OpenAI()

QUOTE_SCHEMA = {
  "name": "quote_response",
  "schema": {
    "type": "object",
    "additionalProperties": False,
    "properties": {
      "cover_letter_markdown": {"type": "string"},
      "payment_terms": {"type": "string"},
      "delivery_time": {"type": "string"},
      "missing_fields": {
        "type": "array",
        "items": {"type": "string"}
      }
    },
    "required": [
      "cover_letter_markdown",
      "payment_terms",
      "delivery_time",
      "missing_fields"
    ]
  }
}


class OpenAIClient(LLMClient):

    @property
    def name(self) -> str:
        return "openai"

    async def generate_json(self, system: str, user: str) -> dict:

        resp = client.responses.create(
            model="gpt-5.2",
            instructions=system,
            input=user,
            text={
                "format": {
                    "type": "json_schema",
                    "json_schema": QUOTE_SCHEMA
                }
            }
        )

        return json.loads(resp.output_text)


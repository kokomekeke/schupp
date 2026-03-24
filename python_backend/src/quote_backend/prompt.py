import json
from typing import Dict, Any
from decimal import Decimal
from .schemas import QuoteGenerateIn, QuoteItemOut, TotalsOut
from pathlib import Path

PROMPT_VERSION = "2026-03-04-v1"

SYSTEM_PROMPT_HU = f"""
Te egy B2B árajánlat-szövegező asszisztens vagy.
A backend már kiszámolta a pénzügyi adatokat (tételek, nettó/áfa/bruttó). Ezeket nem módosíthatod.

KIMENET SZABÁLY:
- CSAK érvényes JSON-t adj vissza, semmi más szöveget.
- Ne használj ```json fence-et.
- A JSON mezők:
  - cover_letter_markdown (string)
  - payment_terms (string)
  - delivery_time (string)
  - missing_fields (string lista)

HIÁNYZÓ ADATOK:
Ha nincs elég info a payment_terms / delivery_time / valid_until megadásához, akkor:
- hagyd üresen a megfelelő mezőt
- és add hozzá a kulcsát a missing_fields listához.

Hangvétel: a request.tone alapján (formal/neutral/friendly).
PROMPT_VERSION: {PROMPT_VERSION}
""".strip()

def decimal_default(obj):
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError(f"Object of type {obj.__class__.__name__} is not JSON serializable")

def build_prompt(payload: QuoteGenerateIn, computed_items: list[QuoteItemOut], totals: TotalsOut) -> Dict[str, Any]:
    data: Dict[str, Any] = {
        "prompt_version": PROMPT_VERSION,
        "request": payload.model_dump(),
        "computed": {
            "items": [it.model_dump() for it in computed_items],
            "totals": totals.model_dump(),
        },
        "required_output": {
            "cover_letter_markdown": "string",
            "payment_terms": "string",
            "delivery_time": "string",
            "missing_fields": ["string"],
        },
    }
    return {
        "system": SYSTEM_PROMPT_HU if payload.language == "hu" else SYSTEM_PROMPT_HU,
        # ide adjuk át a decimal_default-ot
        "user": json.dumps(data, ensure_ascii=False, default=decimal_default),
        "prompt_version": PROMPT_VERSION,
    }


def load_master_prompt(prompt_file: str) -> str:
    path = Path(prompt_file)
    if not path.exists():
        raise FileNotFoundError(f"Prompt file not found: {path}")
    return path.read_text(encoding="utf-8")






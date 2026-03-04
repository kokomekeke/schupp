# app/prompt.py
import json
from typing import Dict, Any
from src.quote_backend.schemas import QuoteGenerateIn, QuoteItemOut, TotalsOut

PROMPT_VERSION = "2026-03-04-v1"

SYSTEM_PROMPT_HU = f"""
Te egy B2B árajánlat-szövegező asszisztens vagy. A feladatod: a megadott adatokból professzionális, magyar nyelvű ajánlati szöveget készíteni.

SZABÁLYOK:
- A kimenet KIZÁRÓLAG JSON lehet, semmi más (nincs markdown fence, nincs magyarázat).
- A számokat, tételeket, összegeket NEM módosíthatod; azokat a backend számolja.
- Ha fontos adat hiányzik (pl. fizetési feltétel, szállítási idő, érvényesség), akkor töltsd a `missing_fields` listát.
- `cover_letter_markdown` legyen tömör, formális hangvételű (a `tone` szerint).
- `payment_terms` és `delivery_time` legyen konkrét, ha nincs adat akkor hagyd üresen és tedd be a `missing_fields`-be.
- `notes` maradjon a bemeneti notes alapján, kiegészítést csak óvatosan tegyél.
PROMPT_VERSION: {PROMPT_VERSION}
""".strip()


def build_prompt(payload: QuoteGenerateIn, computed_items: list[QuoteItemOut], totals: TotalsOut) -> Dict[str, Any]:
    data = {
        "prompt_version": PROMPT_VERSION,
        "request": payload.model_dump(),
        "computed": {
            "items": [it.model_dump() for it in computed_items],
            "totals": totals.model_dump()
        },
        "output_schema_hint": {
            "cover_letter_markdown": "string",
            "payment_terms": "string",
            "delivery_time": "string",
            "missing_fields": ["string"]
        }
    }
    user_content = json.dumps(data, ensure_ascii=False)
    return {
        "system": SYSTEM_PROMPT_HU if payload.language == "hu" else SYSTEM_PROMPT_HU,  # később EN
        "user": user_content,
        "prompt_version": PROMPT_VERSION
    }


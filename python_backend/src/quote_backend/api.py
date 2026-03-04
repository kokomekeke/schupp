# app/api.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.quote_backend.schemas import QuoteGenerateIn, QuoteGenerateOut, QuoteOut, TotalsOut
from src.quote_backend.pricing import compute_lines
from src.quote_backend.prompt import build_prompt, PROMPT_VERSION
# from llm.fake import FakeLLMClient
from .settings import get_settings
from .llm.factory import get_llm
settings = get_settings()

print(settings.GEMINI_MODEL)

llm = get_llm()
print(f"using LLM provider: {llm.name}")
app = FastAPI(title="Quote Generator API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # élesben szűkítsd le
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# llm = FakeLLMClient()


@app.post("/v1/quotes/generate", response_model=QuoteGenerateOut)
async def generate_quote(payload: QuoteGenerateIn):
    computed_items, totals = compute_lines(payload.items, payload.discount_percent)
    totals = TotalsOut(**{**totals.model_dump(), "currency": payload.currency})

    prompt = build_prompt(payload, computed_items, totals)
    llm_result = await llm.generate_json(system=prompt["system"], user=prompt["user"])

    quote = QuoteOut(
        language=payload.language,
        customer=payload.customer,
        items=computed_items,
        totals=totals,
        payment_terms=llm_result.get("payment_terms", "") or "",
        delivery_time=llm_result.get("delivery_time", "") or "",
        valid_until=payload.valid_until,
        notes=payload.notes or ""
    )

    return QuoteGenerateOut(
        quote=quote,
        cover_letter_markdown=llm_result.get("cover_letter_markdown", ""),
        missing_fields=llm_result.get("missing_fields", []) or [],
        prompt_version=PROMPT_VERSION,
        llm_provider=llm.name
    )



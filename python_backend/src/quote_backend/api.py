from fastapi import FastAPI
from .llm.factory import get_llm
from .schemas import QuoteGenerateIn, QuoteGenerateOut, QuoteOut
from .pricing import compute_lines
from .prompt import build_prompt, PROMPT_VERSION

app = FastAPI()
llm = get_llm()

@app.get("/health")
def health():
    return {"ok": True, "llm": llm.name}

@app.post("/v1/quotes/generate", response_model=QuoteGenerateOut)
async def generate_quote(payload: QuoteGenerateIn):
    computed_items, totals = compute_lines(payload.items, payload.discount_percent, payload.currency)

    prompt = build_prompt(payload, computed_items, totals)
    llm_result = await llm.generate_json(system=prompt["system"], user=prompt["user"])
    # llm_result = {
    #     "payment_terms": "30 nap",
    #     "delivery_time": "2 hét",
    #     "cover_letter_markdown": "",
    #     "missing_fields": []
    # }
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
        cover_letter_markdown=llm_result.get("cover_letter_markdown", "") or "",
        missing_fields=llm_result.get("missing_fields", []) or [],
        prompt_version=PROMPT_VERSION,
        llm_provider=llm.name
    )
import os
from typing import List
import tempfile
from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import ValidationError
from .llm.factory import get_llm
from .schemas import QuoteGenerateIn, QuoteGenerateOut, QuoteOut, TenderAnalysisOut
from .pricing import compute_lines
from .prompt import build_prompt, PROMPT_VERSION, load_master_prompt
from .settings import get_settings
MAX_PDFS = 10

PROMPT_VERSION = "lakatos-json-v2"
app = FastAPI()
llm = get_llm()
settings = get_settings()


@app.get("/health")
def health():
    return {"ok": True, "llm": llm.name}


@app.post("/v1/quotes/generate", response_model=QuoteGenerateOut)
async def generate_quote(payload: QuoteGenerateIn):
    computed_items, totals = compute_lines(payload.items, payload.discount_percent, payload.currency)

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
        cover_letter_markdown=llm_result.get("cover_letter_markdown", "") or "",
        missing_fields=llm_result.get("missing_fields", []) or [],
        prompt_version=PROMPT_VERSION,
        llm_provider=llm.name
    )


@app.post("/v1/tender/analyze", response_model=TenderAnalysisOut)
async def analyze_tender(
    pdfs: List[UploadFile] = File(...),
):
    if len(pdfs) < 1:
        raise HTTPException(
            status_code=400,
            detail="At least one PDF file is required."
        )

    if len(pdfs) > MAX_PDFS:
        raise HTTPException(
            status_code=400,
            detail=f"Too many PDF files. Maximum allowed: {MAX_PDFS}"
        )

    temp_paths: List[str] = []

    try:
        # ===========================
        # 1. PDF-ek mentése
        # ===========================
        for pdf in pdfs:
            if not pdf.filename or not pdf.filename.lower().endswith(".pdf"):
                raise HTTPException(status_code=400, detail=f"Invalid PDF file: {pdf.filename}")

            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                content = await pdf.read()
                tmp.write(content)
                temp_paths.append(tmp.name)

        # ===========================
        # 2. Prompt betöltése
        # ===========================
        master_prompt = load_master_prompt(settings.PROMPT_FILE)

        user_message = (
            "Elemezd a csatolt 3 tender PDF-et a master prompt szerint, "
            "és adj vissza egyetlen valid JSON objektumot. "
            "A PDF-ek az elsődleges források. "
            "A pozícióleírásokat a lehető legpontosabban vedd át."
        )

        # ===========================
        # 3. Kritikus LLM rész
        # ===========================

        try:
            raw = await llm.generate_json_from_pdfs(
                system=master_prompt,
                user=user_message,
                pdf_paths=temp_paths,
                response_schema=TenderAnalysisOut,
            )

            result = TenderAnalysisOut.model_validate({
                **raw,
                "prompt_version": PROMPT_VERSION,
                "llm_provider": llm.name,
            })

        except ValueError as e:
            raise HTTPException(
                status_code=500,
                detail=f"LLM returned invalid data: {str(e)}"
            )

        except RuntimeError as e:
            raise HTTPException(
                status_code=502,
                detail=f"LLM backend error: {str(e)}"
            )

        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Unexpected pipeline error: {str(e)}"
            )

        return result

    finally:
        for path in temp_paths:
            try:
                os.remove(path)
            except OSError:
                pass


@app.post("/v1/tender/analyze-local-test", response_model=TenderAnalysisOut)
async def analyze_tender_local():
    master_prompt = load_master_prompt(settings.PROMPT_FILE)

    pdf_paths = [
        "prompts/Leistungsverzeichnis_komplett_1.pdf",
        "prompts/Leistungsverzeichnis_komplett_2.pdf",
        "prompts/Leistungsverzeichnis_komplett_3.pdf",
    ]

    raw = await llm.generate_json_from_pdfs(
        system=master_prompt,
        user="Analyze the attached 3 tender PDFs and return only valid JSON.",
        pdf_paths=pdf_paths,
        response_schema=TenderAnalysisOut,
    )

    return TenderAnalysisOut.model_validate({
        **raw,
        "prompt_version": PROMPT_VERSION,
        "llm_provider": llm.name,
    })



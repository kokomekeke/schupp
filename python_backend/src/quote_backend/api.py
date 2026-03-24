import json
import os
import tempfile
import uuid
from pathlib import Path
from typing import List

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse

from .llm.factory import get_llm
from .prompt_loader import load_prompt
from .schemas import QuoteGenerateIn, QuoteGenerateOut, QuoteOut, TenderAnalysisOut, TenderPipelineResult
from .services.tender_pipeline import TenderPipeline
from .pricing import compute_lines
from .prompt import build_prompt, PROMPT_VERSION, load_master_prompt
from .settings import get_settings

MAX_PDFS = 10

PROMPT_VERSION = "lakatos-json-v2"
app = FastAPI()
llm = get_llm()
settings = get_settings()

RESULT_DIR = Path("generated_results")
RESULT_DIR.mkdir(exist_ok=True)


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
        extraction_prompt = load_prompt(settings.EXTRACTION_PROMPT_FILE)
        normalization_prompt = load_prompt(settings.NORMALIZATION_PROMPT_FILE)
        pricing_prompt = load_prompt(settings.PRICING_PROMPT_FILE)

        pipeline = TenderPipeline(
            llm=llm,
            extraction_prompt=extraction_prompt,
            normalization_prompt=normalization_prompt,
            pricing_prompt=pricing_prompt,
        )

        # ===========================
        # 3. Kritikus LLM rész
        # ===========================
        try:
            result: TenderPipelineResult = await pipeline.run(temp_paths)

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
        job_id = str(uuid.uuid4())

        extracted_path = RESULT_DIR / f"{job_id}_extracted.json"
        normalized_path = RESULT_DIR / f"{job_id}_normalized.json"
        priced_path = RESULT_DIR / f"{job_id}_priced.json"

        extracted_path.write_text(
            json.dumps(result.extracted.model_dump(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        normalized_path.write_text(
            json.dumps(result.normalized.model_dump(), ensure_ascii=False, indent=2),
            encodings="utf-8",
        )
        priced_path.write_text(
            json.dumps(result.priced.model_dump(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        return {
            "job_id": job_id,
            "downloads": {
                "extracted": f"/v1/tender/download/{job_id}_extracted.json",
                "normalized": f"/v1/tender/download/{job_id}_normalized.json",
                "priced": f"/v1/tender/download/{job_id}_priced.json",
            }
        }

    finally:
        for path in temp_paths:
            try:
                os.remove(path)
            except OSError:
                pass


@app.get("/v1/tender/download/{filename}")
async def download_tender_result(filename: str):
    file_path = RESULT_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Result file not found.")

    return FileResponse(
        path=file_path,
        media_type="application/json",
        filename=filename,
    )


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



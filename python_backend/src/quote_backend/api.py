import json
import os
import tempfile
import uuid
from pathlib import Path
from typing import Annotated, List

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse

from .llm.factory import get_llm
from .prompt_loader import load_prompt
from .schemas import QuoteGenerateIn, QuoteGenerateOut, QuoteOut, TenderAnalysisOut, TenderPipelineResult, TenderAnalyzeResponse
from .services.tender_pipeline import TenderPipeline
from .pricing import compute_lines
from .prompt import build_prompt, PROMPT_VERSION, load_master_prompt
from .settings import get_settings
from .services.logging_service import setup_logging, get_logger
import logging
import traceback

MAX_PDFS = 10

PROMPT_VERSION = "lakatos-json-v2"

app = FastAPI(openapi_version="3.0.3")
llm = get_llm()
settings = get_settings()
setup_logging(log_dir=settings.LOG_DIR, log_level=settings.LOG_LEVEL, log_filename=settings.LOG_FILENAME)
logger = get_logger(__name__)

RESULT_DIR = Path("generated_results")
RESULT_DIR.mkdir(exist_ok=True)


@app.get("/health")
def health():
    return {"ok": True, "llm": llm.name, "log_level": settings.LOG_LEVEL}

@app.get("/help/logging")
def logging_help():
    return {
        "available_log_levels": [
            "CRITICAL",
            "ERROR",
            "WARNING",
            "INFO",
            "DEBUG"
        ],
        "current_log_level_env": os.getenv("LOG_LEVEL"),
        "effective_log_level": logging.getLevelName(logging.getLogger().level)
    }

@app.post("/v1/tender/analyze", response_model=TenderAnalyzeResponse)
async def analyze_tender(
    pdfs: Annotated[list[UploadFile], File(...)],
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
        logger.info("Prompts loaded successfully.")
        logger.debug(f"Extraction Prompt: {extraction_prompt[:200]}...")
        logger.debug(f"Normalization Prompt: {normalization_prompt[:200]}...")
        logger.debug(f"Pricing Prompt: {pricing_prompt[:200]}...")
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

        except RuntimeError as e:
            raise HTTPException(
                status_code=502,
                detail=f"LLM backend error: {str(e)}"
            )
        
        except Exception as e:
            logger.exception("Unexpected error during tender analysis:")
            raise HTTPException(
                status_code=500,
                detail=f"Unexpected pipeline error: {str(e)}"
            )

        job_id = str(uuid.uuid4())

        extracted_path = RESULT_DIR / f"{job_id}_extracted.json"
        normalized_path = RESULT_DIR / f"{job_id}_normalized.json"
        priced_path = RESULT_DIR / f"{job_id}_priced.json"

        extracted_path.write_text(
            json.dumps(result.extracted.model_dump(mode="json"), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        normalized_path.write_text(
            json.dumps(result.normalized.model_dump(mode="json"), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        # priced_path.write_text(
        #     json.dumps(result.priced.model_dump(mode="json"), ensure_ascii=False, indent=2),
        #     encoding="utf-8",
        # )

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





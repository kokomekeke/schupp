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
from .schemas import (
    ExtractionResult,
    NormalizationResult,
    TenderPipelineResult,
    TenderAnalyzeResponse,
)
from .services.tender_pipeline import TenderPipeline
from .settings import get_settings
from .services.logging_service import setup_logging, get_logger
from .services.normalization.prompt_builder import build_normalization_prompt
import logging

MAX_PDFS = 10

app = FastAPI(openapi_version="3.0.3")
llm = get_llm()
settings = get_settings()

setup_logging(
    log_dir=settings.LOG_DIR,
    log_level=settings.LOG_LEVEL,
    log_filename=settings.LOG_FILENAME,
)
logger = get_logger(__name__)

RESULT_DIR = Path("generated_results")
RESULT_DIR.mkdir(exist_ok=True)

EXTRACTION_PROMPT = load_prompt(settings.EXTRACTION_PROMPT_FILE)
NORMALIZATION_PROMPT = build_normalization_prompt()
PRICING_PROMPT = load_prompt(settings.PRICING_PROMPT_FILE)


def build_pipeline() -> TenderPipeline:
    logger.debug("Creating TenderPipeline instance.")
    logger.debug(f"Extraction Prompt: {EXTRACTION_PROMPT[:200]}...")
    logger.debug(f"Normalization Prompt: {NORMALIZATION_PROMPT[:200]}...")
    logger.debug(f"Pricing Prompt: {PRICING_PROMPT[:200]}...")

    return TenderPipeline(
        llm=llm,
        extraction_prompt=EXTRACTION_PROMPT,
        normalization_prompt=NORMALIZATION_PROMPT,
        pricing_prompt=PRICING_PROMPT,
    )


def save_json_result(job_id: str, suffix: str, data: dict) -> str:
    path = RESULT_DIR / f"{job_id}_{suffix}.json"
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return f"/v1/tender/download/{job_id}_{suffix}.json"


async def save_uploaded_pdfs(pdfs: List[UploadFile]) -> List[str]:
    temp_paths: List[str] = []

    for pdf in pdfs:
        if not pdf.filename or not pdf.filename.lower().endswith(".pdf"):
            raise HTTPException(status_code=400, detail=f"Invalid PDF file: {pdf.filename}")

        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            content = await pdf.read()
            tmp.write(content)
            temp_paths.append(tmp.name)

    return temp_paths


def cleanup_temp_files(temp_paths: List[str]) -> None:
    for path in temp_paths:
        try:
            os.remove(path)
        except OSError:
            pass


@app.get("/health")
def health():
    return {"ok": True, "llm": llm.name, "log_level": settings.LOG_LEVEL}


@app.get("/help/logging")
def logging_help():
    return {
        "available_log_levels": ["CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"],
        "current_log_level_env": os.getenv("LOG_LEVEL"),
        "effective_log_level": logging.getLevelName(logging.getLogger().level),
    }


@app.post("/v1/tender/analyze", response_model=TenderAnalyzeResponse)
async def analyze_tender(
    pdfs: Annotated[list[UploadFile], File(...)],
):
    if len(pdfs) < 1:
        raise HTTPException(status_code=400, detail="At least one PDF file is required.")

    if len(pdfs) > MAX_PDFS:
        raise HTTPException(status_code=400, detail=f"Too many PDF files. Maximum allowed: {MAX_PDFS}")

    temp_paths: List[str] = []

    try:
        temp_paths = await save_uploaded_pdfs(pdfs)
        pipeline = build_pipeline()

        try:
            result: TenderPipelineResult = await pipeline.run(temp_paths)
        except RuntimeError as e:
            raise HTTPException(status_code=502, detail=f"LLM backend error: {str(e)}")
        except Exception as e:
            logger.exception("Unexpected error during tender analysis:")
            raise HTTPException(status_code=500, detail=f"Unexpected pipeline error: {str(e)}")

        job_id = str(uuid.uuid4())

        extracted_url = save_json_result(job_id, "extracted", result.extracted.model_dump(mode="json"))
        normalized_url = save_json_result(job_id, "normalized", result.normalized.model_dump(mode="json"))
        priced_url = save_json_result(job_id, "priced", result.priced.model_dump(mode="json"))

        return {
            "job_id": job_id,
            "downloads": {
                "extracted": extracted_url,
                "normalized": normalized_url,
                "priced": priced_url,
            }
        }

    finally:
        cleanup_temp_files(temp_paths)


@app.post("/v1/tender/extract")
async def extract_tender(
    pdfs: Annotated[list[UploadFile], File(...)],
):
    if len(pdfs) < 1:
        raise HTTPException(status_code=400, detail="At least one PDF file is required.")

    if len(pdfs) > MAX_PDFS:
        raise HTTPException(status_code=400, detail=f"Too many PDF files. Maximum allowed: {MAX_PDFS}")

    temp_paths: List[str] = []

    try:
        temp_paths = await save_uploaded_pdfs(pdfs)
        pipeline = build_pipeline()
        extracted: ExtractionResult = await pipeline.run_extraction(temp_paths)

        job_id = str(uuid.uuid4())
        extracted_url = save_json_result(job_id, "extracted", extracted.model_dump(mode="json"))

        return {
            "job_id": job_id,
            "downloads": {
                "extracted": extracted_url,
            }
        }

    finally:
        cleanup_temp_files(temp_paths)
        
@app.post("/v1/tender/normalize")
async def normalize_tender(
    extracted_json: dict,
):
    try:
        pipeline = build_pipeline()
        extracted = ExtractionResult.model_validate(extracted_json)
        normalized = await pipeline.run_normalization(extracted)

        job_id = str(uuid.uuid4())
        normalized_url = save_json_result(job_id, "normalized", normalized.model_dump(mode="json"))

        return {
            "job_id": job_id,
            "downloads": {
                "normalized": normalized_url,
            }
        }

    except Exception as e:
        logger.exception("Unexpected error during tender normalization:")
        raise HTTPException(status_code=500, detail=f"Normalization error: {str(e)}")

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
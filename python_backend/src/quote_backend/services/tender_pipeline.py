import json
from pathlib import Path

from ..schemas import (
    ExtractionResult,
    NormalizationResult,
    PricingResult,
    TenderPipelineResult,
)


class TenderPipeline:
    def __init__(self, llm, extraction_prompt: str, normalization_prompt: str, pricing_prompt: str):
        self.llm = llm
        self.extraction_prompt = extraction_prompt
        self.normalization_prompt = normalization_prompt
        self.pricing_prompt = pricing_prompt

    async def run(self, pdf_paths: list[str]) -> TenderPipelineResult:
        extracted_raw = await self.llm.generate_json_from_pdfs(
            system=self.extraction_prompt,
            user="Analyze the attached tender PDFs and extract all LV positions.",
            pdf_paths=pdf_paths,
            response_schema=None,
        )
        extracted = ExtractionResult.model_validate(extracted_raw)

        normalized_raw = await self.llm.generate_json(
            system=self.normalization_prompt,
            user=json.dumps(extracted.model_dump(), ensure_ascii=False),
        )
        normalized = NormalizationResult.model_validate(normalized_raw)

        priced_raw = await self.llm.generate_json(
            system=self.pricing_prompt,
            user=json.dumps(normalized.model_dump(), ensure_ascii=False),
        )
        priced = PricingResult.model_validate(priced_raw)

        return TenderPipelineResult(
            extracted=extracted,
            normalized=normalized,
            priced=priced,
        )



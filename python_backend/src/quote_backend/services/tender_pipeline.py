import json
from pathlib import Path

from ..schemas import (
    ExtractionResult,
    NormalizationResult,
    NormalizedProjectSummary,
    PricingResult,
    PricingTotals,
    TenderAnalysisOut,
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
            response_schema=ExtractionResult.model_json_schema(),
        )

        extracted = ExtractionResult.model_validate(extracted_raw)

        # ideiglenes dummy normalization
        print("Start: Normalization step (dummy)")
        normalized = NormalizationResult(
            project_summary=NormalizedProjectSummary(
                project_name=extracted.project_summary.project_name,
                site_location=extracted.project_summary.site_location,
                project_type=extracted.project_summary.project_type,
            ),
            normalized_positions=[],
            missing_information=[],
            warnings=["Normalization step is temporarily disabled."],
        )

        # ideiglenes dummy pricing
        print("Start: Pricing step (dummy)")
        priced = PricingResult(
            positions=[],
            totals=PricingTotals(),
            warnings=["Pricing step is temporarily disabled."],
        )
        print("End: run")
        return TenderPipelineResult(
            extracted=extracted,
            normalized=normalized,
            priced=priced,
        )
    
    



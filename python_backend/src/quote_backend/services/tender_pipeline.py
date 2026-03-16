import json
from pathlib import Path


class TenderPipeline:
    def __init__(self, llm, extraction_prompt: str, normalization_prompt: str, pricing_prompt: str):
        self.llm = llm
        self.extraction_prompt = extraction_prompt
        self.normalization_prompt = normalization_prompt
        self.pricing_prompt = pricing_prompt

    async def run(self, pdf_paths: list[str]) -> dict:
        extracted = await self.llm.generate_json_from_pdfs(
            system=self.extraction_prompt,
            user="Analyze the attached tender PDFs and extract all LV positions.",
            pdf_paths=pdf_paths,
            response_schema=None,
        )

        normalized = await self.llm.generate_json(
            system=self.normalization_prompt,
            user=json.dumps(extracted, ensure_ascii=False),
        )

        priced = await self.llm.generate_json(
            system=self.pricing_prompt,
            user=json.dumps(normalized, ensure_ascii=False),
        )

        return {
            "extracted": extracted,
            "normalized": normalized,
            "priced": priced,
        }



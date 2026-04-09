import json
from pathlib import Path
from ..services.logging_service import get_logger
from .position_normalization import PositionNormalizer

from ..schemas import (
    ExtractionResult,
    PricingResult,
    PricingTotals,
    TenderPipelineResult,
    SummaryExtractionResult,
    PositionsExtractionResult,
    SectionDetectionResult,
    NormalizationResult,
)

logger = get_logger(__name__)


class TenderPipeline:
    def __init__(self, llm, extraction_prompt: str, normalization_prompt: str, pricing_prompt: str):
        self.llm = llm
        self.extraction_prompt = extraction_prompt
        self.normalization_prompt = normalization_prompt
        self.pricing_prompt = pricing_prompt
        self.normalizer = PositionNormalizer(llm, normalization_prompt)

    def _prefix_sort_key(self, value: str):
        try:
            return (0, int(value))
        except ValueError:
            return (1, value)

    def _write_pipeline_debug_json(self, name: str, data: dict) -> None:
        debug_dir = Path("debug_pipeline")
        debug_dir.mkdir(exist_ok=True)

        from time import strftime
        ts = strftime("%Y%m%d%H%M%S")

        path = debug_dir / f"{ts}_{name}.json"
        path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
        logger.debug(f"[TenderPipeline] Wrote debug file: {path}")

    async def run_extraction(self, pdf_paths: list[str]) -> ExtractionResult:
        file_ids = [await self.llm.upload_file(Path(pdf_path)) for pdf_path in pdf_paths]

        try:
            all_positions = []
            all_missing_information = []
            all_warnings = []

            merged_project_summary = {
                "project_name": "",
                "site_location": "",
                "project_type": "",
                "main_work_items": [],
                "surface_treatment": [],
                "special_requirements": [],
            }

            for file_id in file_ids:
                summary_raw = await self.llm.generate_json_from_file_id(
                    system=self.extraction_prompt,
                    user="Extract ONLY project_summary, missing_information, warnings.",
                    file_id=file_id,
                    step_name="summary",
                    response_schema=SummaryExtractionResult.model_json_schema(),
                )

                summary = summary_raw.get("project_summary", {}) or {}

                if not merged_project_summary["project_name"] and summary.get("project_name"):
                    merged_project_summary["project_name"] = summary.get("project_name", "")

                if not merged_project_summary["site_location"] and summary.get("site_location"):
                    merged_project_summary["site_location"] = summary.get("site_location", "")

                if not merged_project_summary["project_type"] and summary.get("project_type"):
                    merged_project_summary["project_type"] = summary.get("project_type", "")

                merged_project_summary["main_work_items"].extend(summary.get("main_work_items", []))
                merged_project_summary["surface_treatment"].extend(summary.get("surface_treatment", []))
                merged_project_summary["special_requirements"].extend(summary.get("special_requirements", []))

                all_missing_information.extend(summary_raw.get("missing_information", []))
                all_warnings.extend(summary_raw.get("warnings", []))

                detected_sections_raw = await self.llm.generate_json_from_file_id(
                    system=self.extraction_prompt,
                    user=(
                        "Detect all top-level LV section prefixes present in this document. "
                        "Return ONLY the distinct top-level numeric prefixes used by position numbers. "
                        "Examples: if positions are 1.1, 1.2, 2.1, 2.5, 3.1 then return ['1', '2', '3']. "
                        "Do not invent missing sections. "
                        "Return an empty list if no LV numbering is found."
                    ),
                    file_id=file_id,
                    response_schema=SectionDetectionResult.model_json_schema(),
                    step_name="detect_sections",
                )

                section_prefixes = detected_sections_raw.get("section_prefixes", []) or []

                if not section_prefixes:
                    all_warnings.append(f"No LV sections detected in file {file_id}.")

                section_prefixes = [
                    str(p).strip().replace("..", ".")
                    for p in section_prefixes
                    if str(p).strip()
                ]
                section_prefixes = list(dict.fromkeys(section_prefixes))
                section_prefixes = sorted(section_prefixes, key=self._prefix_sort_key)

                logger.debug(f"Detected section prefixes for file {file_id}: {section_prefixes}")

                for prefix in section_prefixes:
                    part = await self.llm.generate_json_from_file_id(
                        system=self.extraction_prompt,
                        user=(
                            f"Extract ONLY LV positions where position number starts with '{prefix}'. "
                            "Return an empty positions list if none exist. "
                            "Do not return explanatory fake positions."
                        ),
                        file_id=file_id,
                        response_schema=PositionsExtractionResult.model_json_schema(),
                        step_name=f"extract_positions_section_{prefix}",
                    )

                    positions = part.get("positions", []) or []

                    for pos in positions:
                        if (
                            pos.get("quantity", 0) == 0
                            and not pos.get("unit", "")
                            and "not present" in pos.get("source_description_verbatim", "").lower()
                        ):
                            continue

                        if "position_no" in pos and isinstance(pos["position_no"], str):
                            pos["position_no"] = pos["position_no"].replace("..", ".")

                        all_positions.append(pos)

            merged_project_summary["main_work_items"] = list(dict.fromkeys(merged_project_summary["main_work_items"]))
            merged_project_summary["surface_treatment"] = list(dict.fromkeys(merged_project_summary["surface_treatment"]))
            merged_project_summary["special_requirements"] = list(dict.fromkeys(merged_project_summary["special_requirements"]))

            all_missing_information = list(dict.fromkeys(all_missing_information))
            all_warnings = list(dict.fromkeys(all_warnings))

            deduped_positions = []
            seen = set()

            for pos in all_positions:
                key = (
                    str(pos.get("position_no", "")).strip(),
                    normalize_text(pos.get("source_description_verbatim", "")),
                )

                if key in seen:
                    logger.debug(f"[DEDUP] Skipping duplicate position: {key}")
                    continue

                seen.add(key)
                deduped_positions.append(pos)

            extracted = ExtractionResult(
                project_summary=merged_project_summary,
                positions=deduped_positions,
                missing_information=all_missing_information,
                warnings=all_warnings,
            )

            self._write_pipeline_debug_json(
                "extracted_merged",
                extracted.model_dump(mode="json"),
            )

            logger.info(
                f"Extraction completed. Total positions: {len(extracted.positions)}, "
                f"Missing info: {len(extracted.missing_information)}, "
                f"Warnings: {len(extracted.warnings)}"
            )

            return extracted

        finally:
            for fid in file_ids:
                try:
                    await self.llm.delete_uploaded_file(fid)
                except Exception:
                    pass

    async def run_normalization(self, extracted: ExtractionResult) -> NormalizationResult:
        logger.debug("Start: Normalization step")
        normalized = await self.normalizer.normalize(extracted)
        self._write_pipeline_debug_json(
            "normalized_result",
            normalized.model_dump(mode="json"),
        )
        logger.debug("End: Normalization step")
        return normalized

    async def run_pricing(self, normalized: NormalizationResult) -> PricingResult:
        logger.debug("Start: Pricing step (dummy)")
        priced = PricingResult(
            positions=[],
            totals=PricingTotals(),
            warnings=["Pricing step is temporarily disabled."],
        )
        logger.debug("End: Pricing step")
        return priced

    async def run(self, pdf_paths: list[str]) -> TenderPipelineResult:
        extracted = await self.run_extraction(pdf_paths)
        normalized = await self.run_normalization(extracted)
        priced = await self.run_pricing(normalized)

        logger.debug("End: run")
        return TenderPipelineResult(
            extracted=extracted,
            normalized=normalized,
            priced=priced,
        )


def normalize_text(text: str) -> str:
    return (
        text.lower()
        .replace(" ", "")
        .replace("-", "")
        .replace(".", "")
    )
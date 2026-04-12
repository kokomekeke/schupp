import json
from decimal import Decimal
from pathlib import Path
from typing import Any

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

from quote_backend.db.session import SessionLocal
from quote_backend.services.pricing import calculate_line_item
from quote_backend.services.quote_persistence import (
    create_quote_project,
    create_quote_run,
    save_line_items,
    finalize_quote_run,
)
from quote_backend.services.category_mapper import derive_rate_category

logger = get_logger(__name__)


class TenderPipeline:
    def __init__(
        self,
        llm,
        extraction_prompt: str,
        normalization_prompt: str,
        pricing_prompt: str,
    ):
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

    def _write_pipeline_debug_json(self, name: str, data: Any) -> None:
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
            merged_project_summary["special_requirements"] = list(
                dict.fromkeys(merged_project_summary["special_requirements"])
            )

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
        logger.debug("Start: Pricing step")

        db = SessionLocal()

        try:
            user_id = None
            company_id = None

            project = create_quote_project(
                db,
                user_id=user_id,
                company_id=company_id,
                name=normalized.project_summary.project_name or "Auto project",
                filename="uploaded.pdf",
            )

            run = create_quote_run(
                db,
                project_id=project.id,
                llm_model="unknown",
                prompt_version="v1",
            )

            priced_positions = []

            for pos in normalized.normalized_positions:
                item = {
                    "position_id": pos.position_no,
                    "description": pos.source_description_verbatim,
                    "category": derive_rate_category(pos),
                    "unit": pos.unit,
                    "quantity": pos.quantity,
                    "work_category": pos.work_category,
                    "material_category": pos.material_category,
                }

                result = calculate_line_item(
                    db,
                    user_id=user_id,
                    company_id=company_id,
                    item=item,
                )

                logger.debug(
                    f"Pricing item position={pos.position_no} "
                    f"rate_category={item['category']} "
                    f"line_total={result.line_totals.line_total_eur}"
                )
                priced_positions.append(result)

            save_line_items(db, run.id, priced_positions)

            material_total = sum(
                (p.line_totals.material_total_eur for p in priced_positions),
                Decimal("0"),
            )
            workshop_total = sum(
                (p.line_totals.workshop_total_eur for p in priced_positions),
                Decimal("0"),
            )
            installation_total = sum(
                (p.line_totals.installation_total_eur for p in priced_positions),
                Decimal("0"),
            )
            other_total = sum(
                (p.line_totals.other_total_eur for p in priced_positions),
                Decimal("0"),
            )

            net_total = (
                material_total
                + workshop_total
                + installation_total
                + other_total
            )

            finalize_quote_run(db, run, net_total)

            vat_percent = Decimal("19")
            vat_eur = net_total * vat_percent / Decimal("100")
            gross_total = net_total + vat_eur

            pricing_warnings = []
            for priced in priced_positions:
                pricing_warnings.extend(priced.risk_flags)

            pricing_warnings = list(dict.fromkeys(pricing_warnings))

            totals = PricingTotals(
                material_total_eur=material_total,
                workshop_total_eur=workshop_total,
                installation_total_eur=installation_total,
                other_total_eur=other_total,
                net_total_eur=net_total,
                vat_percent=vat_percent,
                vat_eur=vat_eur,
                gross_total_eur=gross_total,
            )

            pricing_result = PricingResult(
                positions=priced_positions,
                totals=totals,
                warnings=pricing_warnings,
            )

            self._write_pipeline_debug_json(
                "pricing_result",
                pricing_result.model_dump(mode="json"),
            )

            logger.info(
                f"Pricing completed. Net total: {net_total}, "
                f"warnings: {len(pricing_warnings)}"
            )
            return pricing_result

        finally:
            db.close()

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
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Tuple

from ..llm.base import LLMClient
from ..schemas import (
    ExtractionResult,
    ExtractedPosition,
    NormalizationResult,
    NormalizedPosition,
    NormalizedProjectSummary,
)


@dataclass
class NormalizationContext:
    project_surface_treatments: List[str]
    project_special_requirements: List[str]


class PositionNormalizer:
    UNIT_ALIASES = {
        "stück": "St",
        "stk": "St",
        "st": "St",
        "stk.": "St",
        "kg": "kg",
        "to": "t",
        "t": "t",
        "m": "m",
        "lfm": "m",
        "rm": "m",
        "m2": "m2",
        "m²": "m2",
        "qm": "m2",
        "m3": "m3",
        "m³": "m3",
        "psch": "psch",
        "pauschal": "psch",
        "pausch": "psch",
        "std": "h",
        "h": "h",
        "stunde": "h",
        "stunden": "h",
        "stw": "StWo",
        "stwo": "StWo",
    }

    ALLOWED_WORK_CATEGORIES = {
        "material",
        "workshop",
        "installation",
        "engineering",
        "documentation",
        "logistics",
        "other",
    }

    # A schema-val kompatibilis értékek
    ALLOWED_MATERIAL_CATEGORIES = {
        "standard_steel",
        "s355",
        "stainless_v2a",
        "stainless_v4a",
        "aluminium",
        "other",
    }

    # A schema-val kompatibilis értékek
    ALLOWED_SURFACE_TREATMENTS = {
        "none",
        "painted",
        "powder_coated",
        "galvanized",
        "fire_protection",
        "mixed",
    }

    # A schema-val kompatibilis értékek
    ALLOWED_COMPLEXITY = {"low", "medium", "high"}

    ALLOWED_CONFIDENCE = {"low", "medium", "high"}

    ALLOWED_OPERATIONS = {
        "cutting",
        "drilling",
        "welding",
        "fabrication",
        "galvanizing",
        "coating",
        "transport",
        "lifting",
        "installation",
        "planning",
        "documentation",
    }

    def __init__(self, llm: LLMClient, normalization_prompt: str) -> None:
        self.llm = llm
        self.normalization_prompt = normalization_prompt

    async def normalize(self, extracted: ExtractionResult) -> NormalizationResult:
        context = NormalizationContext(
            project_surface_treatments=extracted.project_summary.surface_treatment or [],
            project_special_requirements=extracted.project_summary.special_requirements or [],
        )

        normalized_positions: List[NormalizedPosition] = []

        for pos in extracted.positions:
            normalized_positions.append(await self._normalize_position(pos, context))

        return NormalizationResult(
            project_summary=NormalizedProjectSummary(
                project_name=extracted.project_summary.project_name,
                site_location=extracted.project_summary.site_location,
                project_type=extracted.project_summary.project_type,
            ),
            normalized_positions=normalized_positions,
            missing_information=extracted.missing_information,
            warnings=extracted.warnings,
        )

    async def _normalize_position(
        self,
        pos: ExtractedPosition,
        context: NormalizationContext,
    ) -> NormalizedPosition:
        assumptions: List[str] = []
        risk_flags: List[str] = []

        clean_position_no = self._normalize_position_no(pos.position_no)
        clean_description = self._normalize_description(pos.source_description_verbatim)
        clean_material_spec = self._normalize_material_spec(pos.material_spec)

        normalized_unit, unit_assumptions, unit_risks = self._normalize_unit(pos.unit)
        assumptions.extend(unit_assumptions)
        risk_flags.extend(unit_risks)

        llm_result = await self._infer_with_llm(
            position_no=clean_position_no,
            description=clean_description,
            quantity=pos.quantity,
            unit=normalized_unit,
            material_spec=clean_material_spec,
            position_special_requirements=pos.special_requirements or [],
            context=context,
        )

        validated = self._validate_llm_result(
            llm_result,
            clean_description,
            clean_material_spec,
        )

        assumptions.extend(validated["assumptions"])
        risk_flags.extend(validated["risk_flags"])

        if not clean_position_no:
            risk_flags.append("Missing position number.")

        if not clean_description:
            risk_flags.append("Missing source description.")

        if normalized_unit == "unknown":
            risk_flags.append("Unrecognized unit.")

        if str(pos.quantity) == "0":
            risk_flags.append("Zero quantity detected; manual review recommended.")

        if normalized_unit == "psch":
            risk_flags.append("Lump-sum item may require manual review.")

        assumptions = self._dedup_list(assumptions)
        risk_flags = self._dedup_list(risk_flags)

        return NormalizedPosition(
            position_no=clean_position_no,
            source_description_verbatim=clean_description,
            quantity=pos.quantity,
            unit=normalized_unit,
            material_spec=clean_material_spec,
            work_category=validated["work_category"],
            material_category=validated["material_category"],
            surface_treatment=validated["surface_treatment"],
            fabrication_complexity=validated["fabrication_complexity"],
            installation_complexity=validated["installation_complexity"],
            requires_engineering=validated["requires_engineering"],
            requires_documentation=validated["requires_documentation"],
            requires_transport=validated["requires_transport"],
            detected_operations=validated["detected_operations"],
            missing_information=validated["missing_information"],
            confidence=validated["confidence"],
            assumptions=assumptions,
            risk_flags=risk_flags,
        )

    async def _infer_with_llm(
        self,
        *,
        position_no: str,
        description: str,
        quantity: Any,
        unit: str,
        material_spec: str,
        position_special_requirements: List[str],
        context: NormalizationContext,
    ) -> Dict[str, Any]:
        user_payload = {
            "position_no": position_no,
            "description": description,
            "quantity": quantity,
            "unit": unit,
            "material_spec": material_spec,
            "position_special_requirements": position_special_requirements,
            "project_surface_treatments": context.project_surface_treatments,
            "project_special_requirements": context.project_special_requirements,
        }

        try:
            result = await self.llm.generate_json(
                system=self.normalization_prompt,
                user=json.dumps(user_payload, ensure_ascii=False, indent=2, default=str),
            )
            if not isinstance(result, dict):
                return self._fallback_llm_result("LLM returned non-dict normalization result.")
            return result
        except Exception as exc:
            return self._fallback_llm_result(f"LLM normalization failed: {exc}")

    def _fallback_llm_result(self, reason: str) -> Dict[str, Any]:
        return {
            "work_category": "other",
            "material_category": "other",
            "surface_treatment": "none",
            "fabrication_complexity": "low",
            "installation_complexity": "low",
            "requires_engineering": False,
            "requires_documentation": False,
            "requires_transport": False,
            "detected_operations": [],
            "missing_information": [],
            "assumptions": [],
            "risk_flags": [reason, "Fallback normalization used."],
            "confidence": "low",
        }

    def _validate_llm_result(
        self,
        result: Dict[str, Any],
        clean_description: str,
        clean_material_spec: str,
    ) -> Dict[str, Any]:
        assumptions = self._safe_string_list(result.get("assumptions"))
        risk_flags = self._safe_string_list(result.get("risk_flags"))

        work_category = result.get("work_category")
        if work_category not in self.ALLOWED_WORK_CATEGORIES:
            work_category = "other"
            risk_flags.append("Invalid work_category from LLM; replaced with 'other'.")

        material_category = result.get("material_category")
        if material_category == "unknown" or material_category not in self.ALLOWED_MATERIAL_CATEGORIES:
            material_category = self._fallback_material_category(clean_description, clean_material_spec)
            risk_flags.append("Invalid material_category from LLM; fallback used.")

        surface_treatment = result.get("surface_treatment")
        if surface_treatment == "unknown" or surface_treatment not in self.ALLOWED_SURFACE_TREATMENTS:
            surface_treatment = self._fallback_surface_treatment(clean_description)
            risk_flags.append("Invalid surface_treatment from LLM; fallback used.")

        fabrication_complexity = result.get("fabrication_complexity")
        if fabrication_complexity == "unknown" or fabrication_complexity not in self.ALLOWED_COMPLEXITY:
            fabrication_complexity = self._fallback_fabrication_complexity(clean_description)
            risk_flags.append("Invalid fabrication_complexity from LLM; fallback used.")

        installation_complexity = result.get("installation_complexity")
        if installation_complexity == "unknown" or installation_complexity not in self.ALLOWED_COMPLEXITY:
            installation_complexity = self._fallback_installation_complexity(clean_description)
            risk_flags.append("Invalid installation_complexity from LLM; fallback used.")

        requires_engineering = bool(result.get("requires_engineering", False))
        requires_documentation = bool(result.get("requires_documentation", False))
        requires_transport = bool(result.get("requires_transport", False))

        detected_operations = self._safe_string_list(result.get("detected_operations"))
        detected_operations = [
            op for op in detected_operations if op in self.ALLOWED_OPERATIONS
        ]
        detected_operations = self._dedup_list(detected_operations)

        missing_information = self._safe_string_list(result.get("missing_information"))

        confidence = result.get("confidence")
        if confidence not in self.ALLOWED_CONFIDENCE:
            confidence = "low"
            risk_flags.append("Invalid confidence from LLM; replaced with 'low'.")

        # Ha fizikai tétel és nincs transport flag, minimális fallback
        if work_category in {"material", "workshop", "installation"} and not requires_transport:
            if any(op in detected_operations for op in ["fabrication", "installation", "transport", "lifting"]):
                requires_transport = True

        return {
            "work_category": work_category,
            "material_category": material_category,
            "surface_treatment": surface_treatment,
            "fabrication_complexity": fabrication_complexity,
            "installation_complexity": installation_complexity,
            "requires_engineering": requires_engineering,
            "requires_documentation": requires_documentation,
            "requires_transport": requires_transport,
            "detected_operations": detected_operations,
            "missing_information": missing_information,
            "confidence": confidence,
            "assumptions": assumptions,
            "risk_flags": risk_flags,
        }

    def _fallback_material_category(self, desc: str, material_spec: str) -> str:
        text = f"{desc} {material_spec}".lower()

        if "s355" in text or "s 355" in text:
            return "s355"
        if "s235" in text or "s 235" in text:
            return "standard_steel"
        if "v4a" in text or "1.4401" in text:
            return "stainless_v4a"
        if "v2a" in text or "edelstahl" in text or "inox" in text:
            return "stainless_v2a"
        if "aluminium" in text or re.search(r"\balu\b", text):
            return "aluminium"

        return "other"

    def _fallback_surface_treatment(self, desc: str) -> str:
        text = desc.lower()

        has_galv = "verzinkt" in text
        has_paint = "lackiert" in text or "gestrichen" in text
        has_powder = "pulverbeschichtet" in text
        has_fire = "brandschutz" in text or "feuerschutz" in text
        has_pickled = "tauchgebeizt" in text or "gebeizt" in text
        has_ground = "geschliffen" in text

        true_count = sum([has_galv, has_paint, has_powder, has_fire, has_pickled, has_ground])

        if true_count > 1:
            return "mixed"
        if has_galv:
            return "galvanized"
        if has_powder:
            return "powder_coated"
        if has_paint:
            return "painted"
        if has_fire:
            return "fire_protection"

        return "none"

    def _fallback_fabrication_complexity(self, desc: str) -> str:
        text = desc.lower()

        high_markers = [
            "geschweißt",
            "verschweißt",
            "schweiß",
            "steifen",
            "anschlussplatte",
            "kopfplatte",
            "stirnplatte",
            "langloch",
            "dehnfuge",
            "eckausbildung",
            "3-teilig",
            "45°",
            "abgeschrägt",
        ]
        medium_markers = [
            "bohrung",
            "gebohrt",
            "laschen",
            "profil",
            "träger",
            "stütze",
            "blech",
        ]

        if any(m in text for m in high_markers):
            return "high"
        if any(m in text for m in medium_markers):
            return "medium"
        return "low"

    def _fallback_installation_complexity(self, desc: str) -> str:
        text = desc.lower()

        high_markers = [
            "rohbau",
            "unterlegt",
            "kran",
            "mobilkran",
            "beengte",
            "dämmung",
            "wieder einzubauen",
            "anarbeiten",
            "bestand",
        ]
        medium_markers = [
            "montieren",
            "einbauen",
            "anschluss",
            "befestigung",
            "hubbühne",
        ]

        if any(m in text for m in high_markers):
            return "high"
        if any(m in text for m in medium_markers):
            return "medium"
        return "low"

    def _normalize_position_no(self, value: str) -> str:
        if not value:
            return ""
        value = value.strip()
        value = value.replace("..", ".")
        value = re.sub(r"\s+", "", value)
        value = re.sub(r"^pos\.?", "", value, flags=re.IGNORECASE)
        return value.strip(".")

    def _normalize_description(self, text: str) -> str:
        if not text:
            return ""
        text = text.replace("\n", " ")
        text = re.sub(r"\s+", " ", text)
        text = text.replace("ff ", "ff")
        return text.strip()

    def _normalize_material_spec(self, value: str) -> str:
        if not value:
            return ""
        value = value.replace("_", " ")
        value = re.sub(r"\s+", " ", value).strip()
        value = value.replace("S 235", "S235").replace("S 355", "S355")
        return value

    def _normalize_unit(self, unit: str) -> Tuple[str, List[str], List[str]]:
        assumptions: List[str] = []
        risks: List[str] = []

        if not unit:
            return "unknown", assumptions, ["Missing unit."]

        raw = unit.strip()
        key = raw.lower()

        if key in self.UNIT_ALIASES:
            normalized = self.UNIT_ALIASES[key]
            if normalized != raw:
                assumptions.append(f"Normalized unit '{raw}' to '{normalized}'.")
            return normalized, assumptions, risks

        return raw, assumptions, [f"Unit '{raw}' was not recognized and was kept as-is."]

    def _safe_string_list(self, value: Any) -> List[str]:
        if not isinstance(value, list):
            return []
        result: List[str] = []
        for item in value:
            if isinstance(item, str) and item.strip():
                result.append(item.strip())
        return result

    def _dedup_list(self, values: List[str]) -> List[str]:
        return list(dict.fromkeys(v.strip() for v in values if v and v.strip()))
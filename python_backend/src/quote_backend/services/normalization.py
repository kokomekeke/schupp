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

    ALLOWED_MATERIAL_CATEGORIES = {
        "standard_steel",
        "s355",
        "stainless_v2a",
        "stainless_v4a",
        "aluminium",
        "composite_panel",
        "other",
    }

    ALLOWED_SURFACE_TREATMENTS = {
        "none",
        "painted",
        "powder_coated",
        "galvanized",
        "fire_protection",
        "plastic_coated",
        "mixed",
    }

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

    ALLOWED_POSITION_TYPES = {
        "base",
        "surcharge",
        "alternative",
        "optional",
        "allowance",
        "other",
    }

    ALLOWED_EXECUTION_SCOPES = {
        "material_only",
        "fabrication_only",
        "installation_only",
        "fabrication_and_installation",
        "engineering_only",
        "documentation_only",
        "logistics_only",
        "mixed",
    }

    ALLOWED_COATING_TYPES = {
        "none",
        "paint",
        "galvanized",
        "powder_coated",
        "plastic_coated",
        "fire_protection",
        "mixed",
        "other",
    }

    ALLOWED_REFERENCE_CONFIDENCE = {"low", "medium", "high"}
    ALLOWED_HEIGHT_CLASS = {"low", "medium", "high"}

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
                main_work_items=extracted.project_summary.main_work_items or [],
                surface_treatment=extracted.project_summary.surface_treatment or [],
                special_requirements=extracted.project_summary.special_requirements or [],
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
            position_type=validated["position_type"],
            execution_scope=validated["execution_scope"],
            fabrication_complexity=validated["fabrication_complexity"],
            installation_complexity=validated["installation_complexity"],
            requires_engineering=validated["requires_engineering"],
            requires_documentation=validated["requires_documentation"],
            requires_transport=validated["requires_transport"],
            depends_on_positions=validated["depends_on_positions"],
            reference_position_no=validated["reference_position_no"],
            base_position_reference_confidence=validated["base_position_reference_confidence"],
            coating_type=validated["coating_type"],
            coating_spec=validated["coating_spec"],
            material_system=validated["material_system"],
            is_prefabricated_product=validated["is_prefabricated_product"],
            engineering_dependency=validated["engineering_dependency"],
            documentation_dependency=validated["documentation_dependency"],
            fire_class=validated["fire_class"],
            corrosion_class=validated["corrosion_class"],
            height_class=validated["height_class"],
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
            "position_type": "base",
            "execution_scope": "mixed",
            "fabrication_complexity": "low",
            "installation_complexity": "low",
            "requires_engineering": False,
            "requires_documentation": False,
            "requires_transport": False,
            "depends_on_positions": [],
            "reference_position_no": "",
            "base_position_reference_confidence": "low",
            "coating_type": "none",
            "coating_spec": "",
            "material_system": "",
            "is_prefabricated_product": False,
            "engineering_dependency": "",
            "documentation_dependency": "",
            "fire_class": "",
            "corrosion_class": "",
            "height_class": "low",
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

        position_type = result.get("position_type", "base")
        if position_type not in self.ALLOWED_POSITION_TYPES:
            position_type = "base"
            risk_flags.append("Invalid position_type from LLM; replaced with 'base'.")

        execution_scope = result.get("execution_scope", "mixed")
        if execution_scope not in self.ALLOWED_EXECUTION_SCOPES:
            execution_scope = "mixed"
            risk_flags.append("Invalid execution_scope from LLM; replaced with 'mixed'.")

        depends_on_positions = [
            self._normalize_position_no(x)
            for x in self._safe_string_list(result.get("depends_on_positions"))
        ]
        depends_on_positions = [x for x in depends_on_positions if x]
        depends_on_positions = self._dedup_list(depends_on_positions)

        reference_position_no = result.get("reference_position_no", "")
        if not isinstance(reference_position_no, str):
            reference_position_no = ""
            risk_flags.append("Invalid reference_position_no from LLM; replaced with empty string.")
        reference_position_no = self._normalize_position_no(reference_position_no)

        base_position_reference_confidence = result.get("base_position_reference_confidence", "low")
        if base_position_reference_confidence not in self.ALLOWED_REFERENCE_CONFIDENCE:
            base_position_reference_confidence = "low"
            risk_flags.append(
                "Invalid base_position_reference_confidence from LLM; replaced with 'low'."
            )

        coating_type = result.get("coating_type", "none")
        if coating_type not in self.ALLOWED_COATING_TYPES:
            coating_type = self._fallback_coating_type(clean_description)
            risk_flags.append("Invalid coating_type from LLM; fallback used.")

        coating_spec = result.get("coating_spec", "")
        if not isinstance(coating_spec, str):
            coating_spec = ""
            risk_flags.append("Invalid coating_spec from LLM; replaced with empty string.")
        coating_spec = coating_spec.strip()

        material_system = result.get("material_system", "")
        if not isinstance(material_system, str):
            material_system = ""
            risk_flags.append("Invalid material_system from LLM; replaced with empty string.")
        material_system = material_system.strip()
        if not material_system:
            material_system = self._fallback_material_system(clean_description, clean_material_spec)

        is_prefabricated_product = bool(result.get("is_prefabricated_product", False))

        engineering_dependency = result.get("engineering_dependency", "")
        if not isinstance(engineering_dependency, str):
            engineering_dependency = ""
            risk_flags.append("Invalid engineering_dependency from LLM; replaced with empty string.")
        engineering_dependency = self._normalize_position_no(engineering_dependency)

        documentation_dependency = result.get("documentation_dependency", "")
        if not isinstance(documentation_dependency, str):
            documentation_dependency = ""
            risk_flags.append("Invalid documentation_dependency from LLM; replaced with empty string.")
        documentation_dependency = self._normalize_position_no(documentation_dependency)

        fire_class = result.get("fire_class", "")
        if not isinstance(fire_class, str):
            fire_class = ""
            risk_flags.append("Invalid fire_class from LLM; replaced with empty string.")
        fire_class = fire_class.strip()

        corrosion_class = result.get("corrosion_class", "")
        if not isinstance(corrosion_class, str):
            corrosion_class = ""
            risk_flags.append("Invalid corrosion_class from LLM; replaced with empty string.")
        corrosion_class = corrosion_class.strip()

        height_class = result.get("height_class", "low")
        if height_class not in self.ALLOWED_HEIGHT_CLASS:
            height_class = self._fallback_height_class(f"{clean_description} {clean_material_spec}")
            risk_flags.append("Invalid height_class from LLM; fallback used.")

        detected_operations = self._safe_string_list(result.get("detected_operations"))
        detected_operations = [op for op in detected_operations if op in self.ALLOWED_OPERATIONS]
        detected_operations = self._dedup_list(detected_operations)

        missing_information = self._safe_string_list(result.get("missing_information"))

        confidence = result.get("confidence")
        if confidence not in self.ALLOWED_CONFIDENCE:
            confidence = "low"
            risk_flags.append("Invalid confidence from LLM; replaced with 'low'.")

        if work_category in {"material", "workshop", "installation"} and not requires_transport:
            if any(op in detected_operations for op in ["fabrication", "installation", "transport", "lifting"]):
                requires_transport = True

        normalized = {
            "work_category": work_category,
            "material_category": material_category,
            "surface_treatment": surface_treatment,
            "position_type": position_type,
            "execution_scope": execution_scope,
            "fabrication_complexity": fabrication_complexity,
            "installation_complexity": installation_complexity,
            "requires_engineering": requires_engineering,
            "requires_documentation": requires_documentation,
            "requires_transport": requires_transport,
            "depends_on_positions": depends_on_positions,
            "reference_position_no": reference_position_no,
            "base_position_reference_confidence": base_position_reference_confidence,
            "coating_type": coating_type,
            "coating_spec": coating_spec,
            "material_system": material_system,
            "is_prefabricated_product": is_prefabricated_product,
            "engineering_dependency": engineering_dependency,
            "documentation_dependency": documentation_dependency,
            "fire_class": fire_class,
            "corrosion_class": corrosion_class,
            "height_class": height_class,
            "detected_operations": detected_operations,
            "missing_information": missing_information,
            "confidence": confidence,
            "assumptions": assumptions,
            "risk_flags": risk_flags,
        }

        normalized = self._apply_post_normalization_rules(
            normalized=normalized,
            clean_description=clean_description,
            clean_material_spec=clean_material_spec,
        )

        return normalized

    def _apply_post_normalization_rules(
        self,
        *,
        normalized: Dict[str, Any],
        clean_description: str,
        clean_material_spec: str,
    ) -> Dict[str, Any]:
        text = f"{clean_description} {clean_material_spec}".lower()
        ops = set(normalized.get("detected_operations", []))
        risk_flags = list(normalized.get("risk_flags", []))
        missing_information = list(normalized.get("missing_information", []))

        if normalized.get("work_category") in {"engineering", "documentation"}:
            normalized["fabrication_complexity"] = "low"
            normalized["installation_complexity"] = "low"
            normalized["requires_transport"] = False

        if normalized.get("work_category") == "logistics":
            normalized["fabrication_complexity"] = "low"
            if normalized.get("installation_complexity") not in {"low", "medium"}:
                normalized["installation_complexity"] = "low"
            normalized["requires_transport"] = False

        fabrication_ops = {"fabrication", "cutting", "drilling", "welding"}
        if ops.intersection(fabrication_ops):
            if normalized.get("work_category") not in {"engineering", "documentation", "logistics"}:
                normalized["work_category"] = "workshop"

        if ops and ops.issubset({"installation", "lifting"}):
            if normalized.get("work_category") not in {"engineering", "documentation", "logistics"}:
                normalized["work_category"] = "installation"

        surcharge_markers = ["zulage", "mehrpreis"]
        is_surcharge = any(marker in text for marker in surcharge_markers)

        if is_surcharge:
            normalized["position_type"] = "surcharge"
            if not ops.intersection({"transport", "lifting", "installation"}):
                normalized["requires_transport"] = False
            if normalized.get("work_category") not in {"engineering", "documentation", "logistics"} and "fabrication" not in ops:
                normalized["requires_engineering"] = False
                normalized["requires_documentation"] = False

        steel_markers = [
            "s235",
            "s355",
            "stahl",
            "träger",
            "stütze",
            "blech",
            "rro",
            "qro",
            "upe",
            "ipe",
            "heb",
            "upn",
            "profil",
        ]
        if normalized.get("material_category") == "other":
            if any(marker in text for marker in steel_markers):
                normalized["material_category"] = self._fallback_material_category(
                    clean_description,
                    clean_material_spec,
                )
                if normalized["material_category"] == "other":
                    normalized["material_category"] = "standard_steel"
                risk_flags.append("Material category normalized conservatively to structural steel.")

        if normalized.get("surface_treatment") == "none":
            if "verzinkt" in text or "feuerverzinkt" in text:
                normalized["surface_treatment"] = "galvanized"

        if normalized.get("work_category") in {"material", "workshop", "installation"}:
            if any(marker in text for marker in steel_markers) or ops.intersection(
                {"fabrication", "cutting", "drilling", "welding", "installation"}
            ):
                normalized["requires_transport"] = True

        if normalized.get("work_category") in {"engineering", "documentation", "logistics"}:
            normalized["material_category"] = "other"
            normalized["surface_treatment"] = "none"
            normalized["coating_type"] = "none"
            normalized["coating_spec"] = ""

        if "gemäß position" in text or "gemäß pos" in text:
            if normalized.get("confidence") == "high":
                normalized["confidence"] = "medium"
            risk_flags.append("Position references another item.")
            if "Details inherited from referenced position" not in normalized.get("assumptions", []):
                normalized.setdefault("assumptions", []).append(
                    "Details inherited from referenced position"
                )

        if "korrosionsschutzanstrich" in text or ("ral 9002" in text and "110" in text):
            normalized["surface_treatment"] = "painted"
            normalized["coating_type"] = "paint"
            if not normalized.get("coating_spec"):
                normalized["coating_spec"] = "Korrosionsschutzanstrich / RAL 9002"

        if "sandwich" in text:
            normalized["material_category"] = "composite_panel"
            if not normalized.get("material_system"):
                normalized["material_system"] = self._fallback_material_system(
                    clean_description,
                    clean_material_spec,
                )
            normalized["is_prefabricated_product"] = True

        if normalized.get("work_category") in {"workshop", "installation"}:
            if "statische berechnung" not in text and not normalized.get("engineering_dependency"):
                if normalized.get("requires_engineering"):
                    normalized["engineering_dependency"] = "external_or_prior_position"

        coating_type = normalized.get("coating_type", "none")
        if coating_type == "paint":
            normalized["surface_treatment"] = "painted"
        elif coating_type == "galvanized":
            normalized["surface_treatment"] = "galvanized"
        elif coating_type == "powder_coated":
            normalized["surface_treatment"] = "powder_coated"
        elif coating_type == "plastic_coated":
            normalized["surface_treatment"] = "plastic_coated"
        elif coating_type == "fire_protection":
            normalized["surface_treatment"] = "fire_protection"

        if any(marker in text for marker in ["grundposition", "vorbeschrieben", "vorbeschriebene"]):
            if normalized.get("base_position_reference_confidence") == "low":
                normalized["base_position_reference_confidence"] = "medium"
            risk_flags.append("Position likely depends on a referenced base item.")

        if normalized.get("height_class", "low") == "low":
            normalized["height_class"] = self._fallback_height_class(f"{clean_description} {clean_material_spec}")

        ref_pos = normalized.get("reference_position_no", "")
        if ref_pos:
            deps = list(normalized.get("depends_on_positions", []))
            if ref_pos not in deps:
                deps.append(ref_pos)
            normalized["depends_on_positions"] = self._dedup_list(deps)

            if normalized.get("base_position_reference_confidence") == "low":
                normalized["base_position_reference_confidence"] = "medium"

        if normalized.get("work_category") == "engineering":
            normalized["execution_scope"] = "engineering_only"
        elif normalized.get("work_category") == "documentation":
            normalized["execution_scope"] = "documentation_only"
        elif normalized.get("work_category") == "logistics":
            normalized["execution_scope"] = "logistics_only"
        elif normalized.get("work_category") == "material":
            normalized["execution_scope"] = "material_only"
        elif normalized.get("work_category") == "workshop":
            if "installation" in ops or "lifting" in ops:
                normalized["execution_scope"] = "fabrication_and_installation"
            else:
                normalized["execution_scope"] = "fabrication_only"
        elif normalized.get("work_category") == "installation":
            normalized["execution_scope"] = "installation_only"

        normalized["risk_flags"] = self._dedup_list(risk_flags)
        normalized["missing_information"] = self._dedup_list(missing_information)
        normalized["assumptions"] = self._dedup_list(normalized.get("assumptions", []))

        return normalized

    def _fallback_material_category(self, desc: str, material_spec: str) -> str:
        text = f"{desc} {material_spec}".lower()

        if "sandwich" in text:
            return "composite_panel"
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

        has_galv = "verzinkt" in text or "feuerverzinkt" in text
        has_paint = (
            "lackiert" in text
            or "gestrichen" in text
            or "anstrich" in text
            or "korrosionsschutzanstrich" in text
        )
        has_powder = "pulverbeschichtet" in text
        has_fire = "brandschutz" in text or "feuerschutz" in text
        has_plastic = "kunststoffbeschichtung" in text
        true_count = sum([has_galv, has_paint, has_powder, has_fire, has_plastic])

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
        if has_plastic:
            return "plastic_coated"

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
            "einbauhöhe",
            "arbeitsbühne",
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

    def _fallback_coating_type(self, desc: str) -> str:
        text = desc.lower()

        if "korrosionsschutzanstrich" in text or "anstrich" in text or "ral " in text:
            return "paint"
        if "verzinkt" in text or "feuerverzinkt" in text:
            return "galvanized"
        if "pulverbeschichtet" in text:
            return "powder_coated"
        if "kunststoffbeschichtung" in text:
            return "plastic_coated"
        if "brandschutz" in text or "feuerschutz" in text:
            return "fire_protection"

        return "none"

    def _fallback_height_class(self, desc: str) -> str:
        text = desc.lower()

        if any(
            marker in text
            for marker in [
                "11 m",
                "10 m",
                "9 m",
                "einbauhöhe",
                "hubbühne",
                "arbeitsbühne",
                "kran",
                "mobilkran",
            ]
        ):
            return "high"

        if any(
            marker in text
            for marker in [
                "4 m",
                "5 m",
                "6 m",
                "7 m",
                "8 m",
                "montieren",
                "einbauen",
            ]
        ):
            return "medium"

        return "low"

    def _fallback_material_system(self, desc: str, material_spec: str) -> str:
        text = f"{desc} {material_spec}".lower()

        if "sandwich" in text and "mineralwolle" in text:
            return "mineral_wool_sandwich_panel"
        if "sandwich" in text and ("polyurethan" in text or "pur" in text):
            return "pur_sandwich_panel"
        if "stahlunterkonstruktion" in text or "rahmenkonstruktion" in text:
            return "structural_steel_substructure"
        if "trapezblech" in text:
            return "trapezoidal_sheeting"

        return ""
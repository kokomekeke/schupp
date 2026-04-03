from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Tuple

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

    def normalize(self, extracted: ExtractionResult) -> NormalizationResult:
        context = NormalizationContext(
            project_surface_treatments=extracted.project_summary.surface_treatment or [],
            project_special_requirements=extracted.project_summary.special_requirements or [],
        )

        normalized_positions: List[NormalizedPosition] = []

        for pos in extracted.positions:
            normalized_positions.append(
                self._normalize_position(pos, context)
            )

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

    def _normalize_position(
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

        material_category, material_assumptions, material_risks = self._detect_material_category(
            clean_description,
            clean_material_spec,
        )
        assumptions.extend(material_assumptions)
        risk_flags.extend(material_risks)

        surface_treatment, surface_assumptions, surface_risks = self._detect_surface_treatment(
            clean_description,
            context.project_surface_treatments,
        )
        assumptions.extend(surface_assumptions)
        risk_flags.extend(surface_risks)

        work_category, work_assumptions, work_risks = self._detect_work_category(clean_description)
        assumptions.extend(work_assumptions)
        risk_flags.extend(work_risks)

        fabrication_complexity = self._detect_fabrication_complexity(clean_description)
        installation_complexity = self._detect_installation_complexity(clean_description)

        requires_engineering = self._detect_requires_engineering(clean_description)
        requires_documentation = self._detect_requires_documentation(clean_description)
        requires_transport = self._detect_requires_transport(clean_description, work_category)

        if not clean_position_no:
            risk_flags.append("Missing position number.")

        if not clean_description:
            risk_flags.append("Missing source description.")

        if not clean_material_spec:
            assumptions.append("Material specification not explicitly provided.")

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
            work_category=work_category,
            material_category=material_category,
            surface_treatment=surface_treatment,
            fabrication_complexity=fabrication_complexity,
            installation_complexity=installation_complexity,
            requires_engineering=requires_engineering,
            requires_documentation=requires_documentation,
            requires_transport=requires_transport,
            assumptions=assumptions,
            risk_flags=risk_flags,
        )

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
        return text.strip()

    def _normalize_material_spec(self, value: str) -> str:
        if not value:
            return ""
        value = value.replace("_", " ")
        value = re.sub(r"\s+", " ", value).strip()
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

    def _detect_material_category(
        self,
        desc: str,
        material_spec: str,
    ) -> Tuple[str, List[str], List[str]]:
        assumptions: List[str] = []
        risks: List[str] = []

        text = f"{desc} {material_spec}".lower()

        if "s355" in text or "s 355" in text:
            return "s355", assumptions, risks

        if "s235" in text or "s 235" in text:
            return "standard_steel", assumptions, risks

        if "v4a" in text:
            return "stainless_v4a", assumptions, risks

        if "v2a" in text or "edelstahl" in text or "inox" in text:
            return "stainless_v2a", assumptions, risks

        if "aluminium" in text or re.search(r"\balu\b", text):
            return "aluminium", assumptions, risks

        if any(word in text for word in ["stahl", "träger", "stütze", "blech", "winkel", "rro", "upe", "ipe", "heb"]):
            assumptions.append("Material category inferred as standard steel from description.")
            return "standard_steel", assumptions, risks

        risks.append("Material category could not be determined.")
        return "other", assumptions, risks

    def _detect_surface_treatment(
        self,
        desc: str,
        project_surface_treatments: List[str],
    ) -> Tuple[str, List[str], List[str]]:
        assumptions: List[str] = []
        risks: List[str] = []

        text = desc.lower()

        if "verzinkt" in text or "galvan" in text:
            return "galvanized", assumptions, risks

        if "pulverbeschichtet" in text:
            return "powder_coated", assumptions, risks

        if "lackiert" in text or "gestrichen" in text:
            return "painted", assumptions, risks

        if "brandschutz" in text or "feuerschutz" in text:
            return "fire_protection", assumptions, risks

        project_text = " ".join(project_surface_treatments).lower()
        if "verzinkt" in project_text:
            assumptions.append("Surface treatment inferred from project summary.")
            return "galvanized", assumptions, risks

        return "none", assumptions, risks

    def _detect_work_category(self, desc: str) -> Tuple[str, List[str], List[str]]:
        assumptions: List[str] = []
        risks: List[str] = []

        text = desc.lower()

        if any(kw in text for kw in [
            "planung", "statik", "nachweis", "dokumentation",
            "protokoll", "bauzeitenplan", "baustelleneinrichtungsplan"
        ]):
            return "other", assumptions, risks

        if any(kw in text for kw in [
            "montage", "gerüst", "hubbühne", "einbauen", "abbauen",
            "befestigung", "anschluss an den rohbau"
        ]):
            return "installation", assumptions, risks

        if any(kw in text for kw in [
            "schweiß", "anschlussplatte", "kopfplatte", "lasche",
            "bohrung", "bohrungen", "dehnfuge", "eckausbildung",
            "verschweißt", "verschliffen"
        ]):
            return "workshop", assumptions, risks

        if any(kw in text for kw in [
            "träger", "stütze", "winkel", "blech", "profil",
            "kragträger", "randträger", "einschiebling"
        ]):
            return "material", assumptions, risks

        risks.append("Work category could not be determined confidently.")
        return "other", assumptions, risks

    def _detect_fabrication_complexity(self, desc: str) -> str:
        text = desc.lower()

        if any(kw in text for kw in [
            "schweiß", "dehnfuge", "anschlussplatte", "kopfplatte",
            "eckausbildung", "detail", "sonder", "langloch"
        ]):
            return "high"

        if any(kw in text for kw in [
            "träger", "stütze", "winkel", "profil", "blech"
        ]):
            return "medium"

        return "low"

    def _detect_installation_complexity(self, desc: str) -> str:
        text = desc.lower()

        if any(kw in text for kw in [
            "rohbau", "kran", "mobilkran", "montagezustand",
            "beengte montagesituation", "traggerüst", "anschluss an den rohbau"
        ]):
            return "high"

        if any(kw in text for kw in [
            "montage", "anschluss", "befestigung", "einbauen"
        ]):
            return "medium"

        return "low"

    def _detect_requires_engineering(self, desc: str) -> bool:
        text = desc.lower()
        return any(kw in text for kw in [
            "statik", "planung", "werkstattplanung",
            "montageplanung", "nachweis", "prüffähig"
        ])

    def _detect_requires_documentation(self, desc: str) -> bool:
        text = desc.lower()
        return any(kw in text for kw in [
            "dokumentation", "protokoll", "freigabe",
            "prüffähig", "dwg", "pdf", "bauzeitenplan",
            "baustelleneinrichtungsplan"
        ])

    def _detect_requires_transport(self, desc: str, work_category: str) -> bool:
        text = desc.lower()

        if any(kw in text for kw in ["transport", "liefer", "mobilkran", "hebewerkzeuge"]):
            return True

        return work_category in {"material", "workshop", "installation"}

    def _dedup_list(self, values: List[str]) -> List[str]:
        return list(dict.fromkeys(v.strip() for v in values if v and v.strip()))
    
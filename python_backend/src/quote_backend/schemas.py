from pydantic import BaseModel, Field, field_validator
from typing import List, Optional
from decimal import Decimal
from datetime import date

# 🔥 CONTRACT ENUM BETÖLTÉS
from .services.normalization.contract_loader import get_enum_values


# =========================
# ENUM CACHE
# =========================

ENUMS = {
    "work_category": set(get_enum_values("work_category")),
    "material_category": set(get_enum_values("material_category")),
    "surface_treatment": set(get_enum_values("surface_treatment")),
    "position_type": set(get_enum_values("position_type")),
    "execution_scope": set(get_enum_values("execution_scope")),
    "coating_type": set(get_enum_values("coating_type")),
    "height_class": set(get_enum_values("height_class")),
    "confidence": set(get_enum_values("confidence")),
}


# =========================
# EXTRACTION
# =========================

class ExtractionProjectSummary(BaseModel):
    project_name: str = ""
    site_location: str = ""
    project_type: str = ""
    main_work_items: List[str] = Field(default_factory=list)
    surface_treatment: List[str] = Field(default_factory=list)
    special_requirements: List[str] = Field(default_factory=list)


class ExtractedPosition(BaseModel):
    position_no: str
    source_description_verbatim: str
    quantity: Decimal
    unit: str
    material_spec: str = ""
    special_requirements: List[str] = Field(default_factory=list)


class ExtractionResult(BaseModel):
    project_summary: ExtractionProjectSummary = Field(default_factory=ExtractionProjectSummary)
    positions: List[ExtractedPosition] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


# =========================
# NORMALIZATION
# =========================

class NormalizedProjectSummary(BaseModel):
    project_name: str = ""
    site_location: str = ""
    project_type: str = ""
    main_work_items: List[str] = Field(default_factory=list)
    surface_treatment: List[str] = Field(default_factory=list)
    special_requirements: List[str] = Field(default_factory=list)


class NormalizedPosition(BaseModel):
    position_no: str
    source_description_verbatim: str
    quantity: Decimal
    unit: str
    material_spec: str = ""

    work_category: str
    material_category: str
    surface_treatment: str

    position_type: str = "base"
    execution_scope: str = "mixed"

    fabrication_complexity: str
    installation_complexity: str

    requires_engineering: bool
    requires_documentation: bool
    requires_transport: bool

    depends_on_positions: List[str] = Field(default_factory=list)
    reference_position_no: str = ""
    base_position_reference_confidence: str = "low"

    coating_type: str = "none"
    coating_spec: str = ""

    material_system: str = ""
    is_prefabricated_product: bool = False

    engineering_dependency: str = ""
    documentation_dependency: str = ""

    fire_class: str = ""
    corrosion_class: str = ""
    height_class: str = "low"

    detected_operations: List[str] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)
    confidence: str = "low"

    assumptions: List[str] = Field(default_factory=list)
    risk_flags: List[str] = Field(default_factory=list)

    # =========================
    # 🔥 ENUM VALIDATION
    # =========================

    @field_validator("work_category")
    def validate_work_category(cls, v):
        return v if v in ENUMS["work_category"] else "other"

    @field_validator("material_category")
    def validate_material_category(cls, v):
        return v if v in ENUMS["material_category"] else "other"

    @field_validator("surface_treatment")
    def validate_surface_treatment(cls, v):
        return v if v in ENUMS["surface_treatment"] else "none"

    @field_validator("position_type")
    def validate_position_type(cls, v):
        return v if v in ENUMS["position_type"] else "base"

    @field_validator("execution_scope")
    def validate_execution_scope(cls, v):
        return v if v in ENUMS["execution_scope"] else "mixed"

    @field_validator("coating_type")
    def validate_coating_type(cls, v):
        return v if v in ENUMS["coating_type"] else "none"

    @field_validator("height_class")
    def validate_height_class(cls, v):
        return v if v in ENUMS["height_class"] else "low"

    @field_validator("confidence")
    def validate_confidence(cls, v):
        return v if v in ENUMS["confidence"] else "low"


class NormalizationResult(BaseModel):
    project_summary: NormalizedProjectSummary = Field(default_factory=NormalizedProjectSummary)
    normalized_positions: List[NormalizedPosition] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


# =========================
# PRICING
# =========================

class UnitCosts(BaseModel):
    material_eur_per_unit: Decimal = Decimal("0")
    workshop_eur_per_unit: Decimal = Decimal("0")
    installation_eur_per_unit: Decimal = Decimal("0")
    other_eur_per_unit: Decimal = Decimal("0")


class LineTotals(BaseModel):
    material_total_eur: Decimal = Decimal("0")
    workshop_total_eur: Decimal = Decimal("0")
    installation_total_eur: Decimal = Decimal("0")
    other_total_eur: Decimal = Decimal("0")
    line_total_eur: Decimal = Decimal("0")


class CalculationBasis(BaseModel):
    estimated_weight_kg: Decimal = Decimal("0")
    estimated_surface_m2: Decimal = Decimal("0")
    estimated_weld_length_m: Decimal = Decimal("0")
    estimated_installation_hours: Decimal = Decimal("0")
    material_price_reference: str = ""
    labour_price_reference: str = ""


class PricedPosition(BaseModel):
    position_no: str
    unit_costs: UnitCosts
    line_totals: LineTotals
    calculation_basis: CalculationBasis
    assumptions: List[str] = Field(default_factory=list)
    risk_flags: List[str] = Field(default_factory=list)


class PricingTotals(BaseModel):
    material_total_eur: Decimal = Decimal("0")
    workshop_total_eur: Decimal = Decimal("0")
    installation_total_eur: Decimal = Decimal("0")
    other_total_eur: Decimal = Decimal("0")
    net_total_eur: Decimal = Decimal("0")
    vat_percent: Decimal = Decimal("19")
    vat_eur: Decimal = Decimal("0")
    gross_total_eur: Decimal = Decimal("0")


class PricingResult(BaseModel):
    positions: List[PricedPosition] = Field(default_factory=list)
    totals: PricingTotals = Field(default_factory=PricingTotals)
    warnings: List[str] = Field(default_factory=list)


# =========================
# PIPELINE
# =========================

class TenderPipelineResult(BaseModel):
    extracted: ExtractionResult
    normalized: NormalizationResult
    priced: PricingResult


# =========================
# API RESPONSE
# =========================

class TenderDownloadLinks(BaseModel):
    extracted: str
    normalized: str
    priced: str


class TenderAnalyzeResponse(BaseModel):
    job_id: str
    downloads: TenderDownloadLinks


# =========================
# EXTRA HELPERS
# =========================

class PositionsExtractionResult(BaseModel):
    positions: List[ExtractedPosition] = Field(default_factory=list)


class SummaryExtractionResult(BaseModel):
    project_summary: ExtractionProjectSummary = Field(default_factory=ExtractionProjectSummary)
    missing_information: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class SectionDetectionResult(BaseModel):
    section_prefixes: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
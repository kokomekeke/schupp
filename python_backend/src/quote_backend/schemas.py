# app/schemas.py
from pydantic import BaseModel, Field
from typing import List, Optional, Literal
from decimal import Decimal
from datetime import date


class PositionUnitCosts(BaseModel):
    material_eur_per_unit: Decimal = Decimal("0")
    workshop_eur_per_unit: Decimal = Decimal("0")
    installation_eur_per_unit: Decimal = Decimal("0")
    other_eur_per_unit: Decimal = Decimal("0")


class PositionLineTotals(BaseModel):
    material_total_eur: Decimal = Decimal("0")
    workshop_total_eur: Decimal = Decimal("0")
    installation_total_eur: Decimal = Decimal("0")
    other_total_eur: Decimal = Decimal("0")
    line_total_eur: Decimal = Decimal("0")


class PositionCalculationBasis(BaseModel):
    estimated_weight_kg: Decimal = Decimal("0")
    estimated_surface_m2: Decimal = Decimal("0")
    estimated_weld_length_m: Decimal = Decimal("0")
    estimated_installation_hours: Decimal = Decimal("0")
    material_price_reference: str = ""
    labour_price_reference: str = ""


class TenderPositionOut(BaseModel):
    position_no: str
    source_description_verbatim: str
    quantity: Decimal
    unit: str
    material_spec: str = ""
    special_requirements: List[str] = Field(default_factory=list)
    unit_costs: PositionUnitCosts
    line_totals: PositionLineTotals
    calculation_basis: PositionCalculationBasis
    assumptions: List[str] = Field(default_factory=list)
    risk_flags: List[str] = Field(default_factory=list)


class TenderTotalsOut(BaseModel):
    material_total_eur: Decimal = Decimal("0")
    workshop_total_eur: Decimal = Decimal("0")
    installation_total_eur: Decimal = Decimal("0")
    other_total_eur: Decimal = Decimal("0")
    net_total_eur: Decimal = Decimal("0")
    vat_percent: Decimal = Decimal("19")
    vat_eur: Decimal = Decimal("0")
    gross_total_eur: Decimal = Decimal("0")


class MaterialWeightSummary(BaseModel):
    standard_steel_kg: Decimal = Decimal("0")
    stainless_steel_kg: Decimal = Decimal("0")
    aluminium_kg: Decimal = Decimal("0")
    other_material_kg: Decimal = Decimal("0")


class SurfaceTreatmentSummary(BaseModel):
    powder_coated_m2: Decimal = Decimal("0")
    painted_m2: Decimal = Decimal("0")
    galvanized_kg: Decimal = Decimal("0")
    fire_protection_m2: Decimal = Decimal("0")


class CalculationDetails(BaseModel):
    material_weight_summary: MaterialWeightSummary
    welding_total_m: Decimal = Decimal("0")
    surface_treatment_summary: SurfaceTreatmentSummary
    installation_time_estimate_hours: Decimal = Decimal("0")
    transport_distance_km: Decimal = Decimal("0")
    average_price_eur_per_kg: Decimal = Decimal("0")


class CompletenessCheck(BaseModel):
    all_lv_positions_processed: bool = False
    all_quantities_copied_correctly: bool = False
    all_units_recognized: bool = False
    all_material_specs_identified: bool = False


class CalculationCheck(BaseModel):
    material_prices_plausible: bool = False
    labour_rates_plausible: bool = False
    surcharges_applied: bool = False
    totals_consistent: bool = False


class PlausibilityCheck(BaseModel):
    average_price_in_expected_range: bool = False
    material_labour_ratio_reasonable: bool = False
    expensive_items_justified: bool = False
    cheap_items_justified: bool = False


class QualityChecks(BaseModel):
    completeness_check: CompletenessCheck
    calculation_check: CalculationCheck
    plausibility_check: PlausibilityCheck


class ProjectSummary(BaseModel):
    project_name: str = ""
    site_location: str = ""
    date: str = ""
    calculated_by: str = "TenderAI Lakatos Modul v1.0"
    project_type: str = ""
    main_work_items: List[str] = Field(default_factory=list)
    surface_treatment: List[str] = Field(default_factory=list)
    special_requirements: List[str] = Field(default_factory=list)


class TenderAnalysisOut(BaseModel):
    project_summary: ProjectSummary
    positions: List[TenderPositionOut]
    totals: TenderTotalsOut
    calculation_details: CalculationDetails
    quality_checks: QualityChecks
    warnings: List[str] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)
    cost_reduction_options: List[str] = Field(default_factory=list)
    recommended_extra_services: List[str] = Field(default_factory=list)
    final_assumptions: List[str] = Field(default_factory=list)
    prompt_version: str
    llm_provider: str

class TenderDownloadLinks(BaseModel):
    extracted: str
    normalized: str
    priced: str

class TenderAnalyzeResponse(BaseModel):
    job_id: str
    downloads: TenderDownloadLinks

class QuoteItemIn(BaseModel):
    sku: Optional[str] = None
    name: str
    description: Optional[str] = ""
    qty: Decimal = Field(gt=0)
    unit: str = "db"
    unit_price_net: Decimal = Field(ge=0)
    vat_percent: int = Field(ge=0, le=27)


class CustomerIn(BaseModel):
    name: str
    company: Optional[str] = ""
    address: Optional[str] = ""
    email: Optional[str] = ""


class QuoteGenerateIn(BaseModel):
    language: Literal["hu", "en"] = "hu"
    currency: str = "HUF"
    customer: CustomerIn
    items: List[QuoteItemIn]
    discount_percent: Decimal = Field(default=Decimal("0"), ge=0, le=100)
    valid_until: Optional[date] = None
    tone: Literal["formal", "neutral", "friendly"] = "formal"
    notes: Optional[str] = ""


class QuoteItemOut(BaseModel):
    sku: Optional[str] = None
    name: str
    description: str
    qty: Decimal
    unit: str
    unit_price_net: Decimal
    vat_percent: int
    line_net: Decimal
    line_vat: Decimal
    line_gross: Decimal


class TotalsOut(BaseModel):
    net: Decimal
    vat: Decimal
    gross: Decimal
    currency: str


class QuoteOut(BaseModel):
    language: str
    customer: CustomerIn
    items: List[QuoteItemOut]
    totals: TotalsOut
    payment_terms: str
    delivery_time: str
    valid_until: Optional[date] = None
    notes: str


class QuoteGenerateOut(BaseModel):
    quote: QuoteOut
    cover_letter_markdown: str
    missing_fields: List[str] = []
    prompt_version: str
    llm_provider: str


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

    work_category: Literal[
        "material",
        "workshop",
        "installation",
        "engineering",
        "documentation",
        "logistics",
        "other",
    ]

    material_category: Literal[
        "standard_steel",
        "s355",
        "stainless_v2a",
        "stainless_v4a",
        "aluminium",
        "composite_panel",
        "other",
    ]

    surface_treatment: Literal[
        "none",
        "painted",
        "powder_coated",
        "galvanized",
        "fire_protection",
        "plastic_coated",
        "mixed",
    ]

    position_type: Literal[
        "base",
        "surcharge",
        "alternative",
        "optional",
        "allowance",
        "other",
    ] = "base"

    execution_scope: Literal[
        "material_only",
        "fabrication_only",
        "installation_only",
        "fabrication_and_installation",
        "engineering_only",
        "documentation_only",
        "logistics_only",
        "mixed",
    ] = "mixed"

    fabrication_complexity: Literal["low", "medium", "high"]
    installation_complexity: Literal["low", "medium", "high"]

    requires_engineering: bool
    requires_documentation: bool
    requires_transport: bool

    # Explicit dependency / relationship handling
    depends_on_positions: List[str] = Field(default_factory=list)
    reference_position_no: str = ""
    base_position_reference_confidence: Literal["low", "medium", "high"] = "low"

    # Better coating handling
    coating_type: Literal[
        "none",
        "paint",
        "galvanized",
        "powder_coated",
        "plastic_coated",
        "fire_protection",
        "mixed",
        "other",
    ] = "none"
    coating_spec: str = ""

    # Better product/system interpretation
    material_system: str = ""
    is_prefabricated_product: bool = False

    # Better inherited-scope handling
    engineering_dependency: str = ""
    documentation_dependency: str = ""

    # Additional structured technical classifiers
    fire_class: str = ""
    corrosion_class: str = ""
    height_class: Literal["low", "medium", "high"] = "low"

    detected_operations: List[str] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)
    confidence: Literal["low", "medium", "high"] = "low"

    assumptions: List[str] = Field(default_factory=list)
    risk_flags: List[str] = Field(default_factory=list)


class NormalizationResult(BaseModel):
    project_summary: NormalizedProjectSummary = Field(default_factory=NormalizedProjectSummary)
    normalized_positions: List[NormalizedPosition] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class UnitCosts(BaseModel):
    material_eur_per_unit: Decimal = Decimal("0")
    workshop_eur_per_unit: Decimal = Decimal("0")
    installation_eur_per_unit: Decimal = Decimal("0")
    other_eur_per_unit: Decimal = Decimal("0")


class CalculationBasis(BaseModel):
    estimated_weight_kg: Decimal = Decimal("0")
    estimated_surface_m2: Decimal = Decimal("0")
    estimated_weld_length_m: Decimal = Decimal("0")
    estimated_installation_hours: Decimal = Decimal("0")
    material_price_reference: str = ""
    labour_price_reference: str = ""


class LineTotals(BaseModel):
    material_total_eur: Decimal = Decimal("0")
    workshop_total_eur: Decimal = Decimal("0")
    installation_total_eur: Decimal = Decimal("0")
    other_total_eur: Decimal = Decimal("0")
    line_total_eur: Decimal = Decimal("0")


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


class TenderPipelineResult(BaseModel):
    extracted: ExtractionResult
    normalized: NormalizationResult
    priced: PricingResult


class PositionsExtractionResult(BaseModel):
    positions: List[ExtractedPosition] = Field(default_factory=list)

class SummaryExtractionResult(BaseModel):
    project_summary: ExtractionProjectSummary = Field(default_factory=ExtractionProjectSummary)
    missing_information: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)

class SectionDetectionResult(BaseModel):
    section_prefixes: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    
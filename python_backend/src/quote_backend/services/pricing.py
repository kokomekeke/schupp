from decimal import Decimal
from typing import Tuple

from sqlalchemy.orm import Session
from sqlalchemy import select

from quote_backend.db.models import (
    MarketRate,
    CompanyRateOverride,
    UserRateOverride,
)

from quote_backend.schemas import (
    PricedPosition,
    UnitCosts,
    LineTotals,
    CalculationBasis,
)


# =========================
# RATE RESOLUTION
# =========================

def resolve_rate(
    db: Session,
    user_id,
    company_id,
    category: str,
    unit: str,
) -> Tuple[Decimal | None, str]:

    market_rate = db.execute(
        select(MarketRate).where(
            MarketRate.category == category,
            MarketRate.unit == unit
        )
    ).scalar_one_or_none()

    if not market_rate:
        return None, "missing"

    # USER override
    if user_id is not None:
        user_override = db.execute(
            select(UserRateOverride).where(
                UserRateOverride.user_id == user_id,
                UserRateOverride.market_rate_id == market_rate.id
            )
        ).scalar_one_or_none()

        if user_override:
            return Decimal(user_override.custom_price), "user"

    # COMPANY override
    if company_id is not None:
        company_override = db.execute(
            select(CompanyRateOverride).where(
                CompanyRateOverride.company_id == company_id,
                CompanyRateOverride.market_rate_id == market_rate.id
            )
        ).scalar_one_or_none()

        if company_override:
            return Decimal(company_override.custom_price), "company"

    return Decimal(market_rate.base_price), "market"


# =========================
# COST SPLIT LOGIC
# =========================

def split_unit_costs(
    work_category: str,
    material_category: str,
    base_rate: Decimal,
) -> UnitCosts:

    zero = Decimal("0")

    if work_category == "material":
        return UnitCosts(
            material_eur_per_unit=base_rate,
            workshop_eur_per_unit=zero,
            installation_eur_per_unit=zero,
            other_eur_per_unit=zero,
        )

    if work_category == "workshop":
        return UnitCosts(
            material_eur_per_unit=zero,
            workshop_eur_per_unit=base_rate,
            installation_eur_per_unit=zero,
            other_eur_per_unit=zero,
        )

    if work_category == "installation":
        return UnitCosts(
            material_eur_per_unit=zero,
            workshop_eur_per_unit=zero,
            installation_eur_per_unit=base_rate,
            other_eur_per_unit=zero,
        )

    if work_category in {"engineering", "documentation", "logistics", "other"}:
        return UnitCosts(
            material_eur_per_unit=zero,
            workshop_eur_per_unit=zero,
            installation_eur_per_unit=zero,
            other_eur_per_unit=base_rate,
        )

    # fallback → material ha acél
    if material_category in {
        "standard_steel",
        "s355",
        "stainless_v2a",
        "stainless_v4a",
        "aluminium",
    }:
        return UnitCosts(
            material_eur_per_unit=base_rate,
            workshop_eur_per_unit=zero,
            installation_eur_per_unit=zero,
            other_eur_per_unit=zero,
        )

    return UnitCosts(
        material_eur_per_unit=zero,
        workshop_eur_per_unit=zero,
        installation_eur_per_unit=zero,
        other_eur_per_unit=base_rate,
    )


# =========================
# MAIN PRICING FUNCTION
# =========================

def calculate_line_item(
    db: Session,
    user_id,
    company_id,
    item: dict,
) -> PricedPosition:

    quantity = Decimal(item["quantity"])

    rate, source = resolve_rate(
        db,
        user_id=user_id,
        company_id=company_id,
        category=item["category"],
        unit=item["unit"],
    )

    # ❗ missing rate → normális output
    if rate is None:
        return PricedPosition(
            position_no=item.get("position_id", ""),
            unit_costs=UnitCosts(),
            line_totals=LineTotals(),
            calculation_basis=CalculationBasis(
                material_price_reference="missing_rate",
                labour_price_reference="missing_rate",
            ),
            assumptions=[],
            risk_flags=[
                f"Missing rate for category={item['category']} unit={item['unit']}"
            ],
        )

    # 🔥 COST SPLIT
    unit_costs = split_unit_costs(
        work_category=item.get("work_category", "other"),
        material_category=item.get("material_category", "other"),
        base_rate=rate,
    )

    # 🔥 LINE TOTALS
    material_total = quantity * unit_costs.material_eur_per_unit
    workshop_total = quantity * unit_costs.workshop_eur_per_unit
    installation_total = quantity * unit_costs.installation_eur_per_unit
    other_total = quantity * unit_costs.other_eur_per_unit

    line_total = (
        material_total
        + workshop_total
        + installation_total
        + other_total
    )

    line_totals = LineTotals(
        material_total_eur=material_total,
        workshop_total_eur=workshop_total,
        installation_total_eur=installation_total,
        other_total_eur=other_total,
        line_total_eur=line_total,
    )

    return PricedPosition(
        position_no=item.get("position_id", ""),
        unit_costs=unit_costs,
        line_totals=line_totals,
        calculation_basis=CalculationBasis(
            material_price_reference=source,
            labour_price_reference=source,
        ),
        assumptions=[],
        risk_flags=[],
    )

    
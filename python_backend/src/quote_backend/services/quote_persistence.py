from uuid import uuid4

from sqlalchemy.orm import Session

from quote_backend.db.models import (
    QuoteProject,
    QuoteRun,
    QuoteLineItem,
)


def create_quote_project(db: Session, user_id, company_id, name, filename):
    project = QuoteProject(
        id=uuid4(),
        user_id=user_id,
        company_id=company_id,
        name=name,
        original_filename=filename,
    )

    db.add(project)
    db.commit()
    db.refresh(project)
    return project


def create_quote_run(db: Session, project_id, llm_model, prompt_version):
    run = QuoteRun(
        id=uuid4(),
        project_id=project_id,
        llm_model=llm_model,
        prompt_version=prompt_version,
        status="running",
    )

    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def _resolve_applied_rate(item):
    if item.unit_costs.material_eur_per_unit:
        return item.unit_costs.material_eur_per_unit
    if item.unit_costs.workshop_eur_per_unit:
        return item.unit_costs.workshop_eur_per_unit
    if item.unit_costs.installation_eur_per_unit:
        return item.unit_costs.installation_eur_per_unit
    if item.unit_costs.other_eur_per_unit:
        return item.unit_costs.other_eur_per_unit
    return 0


def save_line_items(db: Session, quote_run_id, items):
    db_items = []

    for item in items:
        db_item = QuoteLineItem(
            id=uuid4(),
            quote_run_id=quote_run_id,
            position_id=item.position_no,
            description="",
            quantity=0,
            unit="",
            detected_category=item.calculation_basis.material_price_reference or "",
            applied_rate_source=item.calculation_basis.material_price_reference,
            applied_rate=_resolve_applied_rate(item),
            line_total=item.line_totals.line_total_eur,
        )
        db_items.append(db_item)

    db.add_all(db_items)
    db.commit()
    return db_items


def finalize_quote_run(db: Session, run, total_price):
    run.total_price = total_price
    run.status = "completed"

    db.commit()
    db.refresh(run)
    return run
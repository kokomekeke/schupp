from quote_backend.db.session import SessionLocal
from quote_backend.services.pricing import calculate_line_item

def test_basic_pricing():
    db = SessionLocal()

    item = {
        "category": "welding",
        "unit": "hour",
        "quantity": 10
    }

    result = calculate_line_item(
        db,
        user_id=None,
        company_id=None,
        item=item
    )

    assert result["total"] is not None

def run_pricing_pipeline():
    db = SessionLocal()
    items = [
        {"category": "welding", "unit": "hour", "quantity": 5},
        {"category": "painting", "unit": "m2", "quantity": 10}
    ]

    result = run_pricing_pipeline(db, user_id=None, company_id=None, items=items)

    print(result)    
    assert(True)
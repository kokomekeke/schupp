from ..src.quote_backend.services.position_normalization.contract_loader import get_enum_values
from ..src.quote_backend.services.position_normalization.prompt_builder import build_normalization_prompt

def test_contract_has_work_category():
    values = get_enum_values("work_category")
    assert "workshop" in values
    assert "engineering" in values


def test_prompt_contains_contract_values():
    prompt = build_normalization_prompt()
    assert '"workshop"' in prompt
    assert '"composite_panel"' in prompt
    assert '"fabrication_and_installation"' in prompt

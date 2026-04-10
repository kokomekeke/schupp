from __future__ import annotations

from pathlib import Path

from .contract_loader import (
    format_enum_list_for_prompt,
    get_required_output_keys,
)


BASE_PROMPT_PATH = Path(__file__).resolve().parents[4] / "prompts" / "normalization_prompt_base.txt"


def _load_base_prompt() -> str:
    return BASE_PROMPT_PATH.read_text(encoding="utf-8").strip()


def build_normalization_prompt() -> str:
    work_category = format_enum_list_for_prompt("work_category")
    material_category = format_enum_list_for_prompt("material_category")
    surface_treatment = format_enum_list_for_prompt("surface_treatment")
    position_type = format_enum_list_for_prompt("position_type")
    execution_scope = format_enum_list_for_prompt("execution_scope")
    complexity = format_enum_list_for_prompt("fabrication_complexity")
    reference_conf = format_enum_list_for_prompt("base_position_reference_confidence")
    coating_type = format_enum_list_for_prompt("coating_type")
    height_class = format_enum_list_for_prompt("height_class")
    confidence = format_enum_list_for_prompt("confidence")
    operations = format_enum_list_for_prompt("detected_operations")

    required_keys = get_required_output_keys()
    rendered_keys = ",\n  ".join(f'"{k}": ...' for k in required_keys)

    base_prompt = _load_base_prompt()

    generated_sections = f"""
---

ALLOWED ENUM VALUES

work_category:
{work_category}

material_category:
{material_category}

surface_treatment:
{surface_treatment}

position_type:
{position_type}

execution_scope:
{execution_scope}

fabrication_complexity:
{complexity}

installation_complexity:
{complexity}

base_position_reference_confidence:
{reference_conf}

coating_type:
{coating_type}

height_class:
{height_class}

confidence:
{confidence}

detected_operations:
{operations}

---

OUTPUT FORMAT:

Return ONLY valid JSON with exactly these keys:

{{
  {rendered_keys}
}}

---

CRITICAL:

- Return ONLY valid JSON
- No explanations
- No markdown
- No additional text
- No comments
- No trailing commas
""".strip()

    return f"{base_prompt}\n\n{generated_sections}"

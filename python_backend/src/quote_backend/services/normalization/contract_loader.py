from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List

import yaml


CONTRACT_PATH = Path(__file__).with_name("normalization_contract.yaml")


@lru_cache(maxsize=1)
def load_normalization_contract() -> Dict[str, Any]:
    with CONTRACT_PATH.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    if not isinstance(data, dict):
        raise ValueError("Normalization contract must be a YAML mapping.")

    if "fields" not in data or not isinstance(data["fields"], dict):
        raise ValueError("Normalization contract must contain a 'fields' mapping.")

    return data


def get_enum_values(field_name: str) -> List[str]:
    contract = load_normalization_contract()
    fields = contract["fields"]

    field = fields.get(field_name)
    if not isinstance(field, dict):
        raise KeyError(f"Field '{field_name}' not found in normalization contract.")

    values = field.get("values", [])
    if not isinstance(values, list):
        raise ValueError(f"Field '{field_name}' must contain a list of 'values'.")

    return [str(v) for v in values]


def get_required_output_keys() -> List[str]:
    contract = load_normalization_contract()
    keys = contract.get("required_output_keys", [])
    if not isinstance(keys, list):
        raise ValueError("'required_output_keys' must be a list.")
    return [str(k) for k in keys]


def format_enum_list_for_prompt(field_name: str) -> str:
    values = get_enum_values(field_name)
    rendered = ", ".join(f'"{v}"' for v in values)
    return f"[{rendered}]"

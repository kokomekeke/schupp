from quote_backend.schemas import NormalizedPosition


def derive_rate_category(pos: NormalizedPosition) -> str:
    text = (pos.source_description_verbatim or "").lower()
    material_spec = (pos.material_spec or "").lower()
    material_category = (pos.material_category or "").lower()
    surface_treatment = (pos.surface_treatment or "").lower()
    work_category = (pos.work_category or "").lower()

    # 1) Dokumentáció / engineering / logistics
    if work_category == "engineering":
        return "engineering"

    if work_category == "documentation":
        return "documentation"

    if work_category == "logistics":
        return "logistics"

    # 2) Bevonat / felület
    if surface_treatment == "galvanized" or "verzinkt" in text:
        return "galvanizing"

    if surface_treatment in {"painted", "coated"}:
        return "painting"

    if "lack" in text or "beschichtung" in text or "anstrich" in text or "paint" in text:
        return "painting"

    # 3) Tipikus műveletek
    if "schweiß" in text or "verschwei" in text or "weld" in text:
        return "welding"

    if "bohr" in text or "drilling" in text:
        return "drilling"

    if "schnitt" in text or "schneiden" in text or "cutting" in text:
        return "cutting"

    if "montieren" in text or "montage" in text or work_category == "installation":
        return "installation"

    # 4) Anyag alapú kategóriák
    if material_category == "s355" or "s355" in material_spec:
        return "steel_s355"

    if material_category == "standard_steel" or "s235" in material_spec:
        return "material_generic"

    if material_category == "stainless_v2a" or "v2a" in text:
        return "stainless_v2a"

    if material_category == "stainless_v4a" or "v4a" in text or "1.4401" in text:
        return "stainless_v4a"

    if material_category == "aluminium" or "aluminium" in text:
        return "aluminium"

    # 5) Workshop fallback
    if work_category == "workshop":
        return "fabrication"

    if work_category == "material":
        return "material_generic"

    return "material_generic"


PROFILE_COMPLETION_FIELDS = (
    ("full_name", "Full Name"),
    ("preferred_language", "Preferred Language"),
    ("state", "State"),
    ("district", "District"),
    ("block", "Block"),
    ("village", "Village"),
    ("land_ownership", "Land Ownership"),
    ("land_area_acres", "Land Area (Acres)"),
    ("occupation", "Occupation"),
    ("primary_crops", "Primary Crops"),
    ("is_income_tax_payer", "Income Tax Payer Status"),
)


def _is_field_filled(value):
    if value is None:
        return False
    if isinstance(value, bool):
        return True
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, dict)):
        return len(value) > 0
    return True


def calculate_profile_completion(profile):
    total_fields = len(PROFILE_COMPLETION_FIELDS)
    completed_fields = 0
    missing_fields = []

    for field_name, label in PROFILE_COMPLETION_FIELDS:
        value = getattr(profile, field_name)
        if _is_field_filled(value):
            completed_fields += 1
        else:
            missing_fields.append({"field": field_name, "label": label})

    percentage = round((completed_fields / total_fields) * 100) if total_fields else 0

    return {
        "percentage": percentage,
        "completed_fields": completed_fields,
        "total_fields": total_fields,
        "missing_fields": missing_fields,
    }
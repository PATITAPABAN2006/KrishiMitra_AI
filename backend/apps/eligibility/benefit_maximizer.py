from decimal import Decimal, InvalidOperation

from apps.schemes.models import Scheme

from .models import EligibilityAssessment
from .services import evaluate_scheme_eligibility

# Verified benefit catalog metadata — separated strictly by benefit type so
# conditional insurance/subsidies are NEVER falsely added into guaranteed annual cash.
SCHEME_BENEFIT_META = {
    "pm-kisan": {
        "benefit_type": "CASH_ANNUAL",
        "standard_annual_inr": 6000,
        "note": "₹6,000/year in three installments (subject to official portal verification).",
    },
    "odisha-cm-kisan": {
        "benefit_type": "CASH_ANNUAL",
        "standard_annual_inr": 4000,
        "landless_total_inr": 12500,
        "note": (
            "₹4,000/year for small/marginal farmers; eligible landless agricultural households "
            "receive support up to ₹12,500 across approved installments (verify schedule on official portal)."
        ),
    },
    "pmfby": {
        "benefit_type": "INSURANCE_CONDITIONAL",
        "standard_annual_inr": None,
        "note": "Conditional crop-loss insurance coverage (payout depends on insured crop loss, not fixed cash).",
    },
    "go-sugam": {
        "benefit_type": "SUBSIDY_CONDITIONAL",
        "standard_annual_inr": None,
        "note": "Item-specific agricultural subsidy (amount depends on approved asset/scheme guidelines).",
    },
}

_ELIGIBLE = EligibilityAssessment.Outcome.PRELIMINARY_ELIGIBLE
_PENDING_OUTCOMES = {
    EligibilityAssessment.Outcome.INSUFFICIENT_INFORMATION,
    EligibilityAssessment.Outcome.OFFICIAL_VERIFICATION_REQUIRED,
}


def _is_landless_cm_kisan_track(result_data: dict) -> bool:
    for item in result_data.get("matched_criteria") or []:
        if item.get("rule_group") == "landless_agricultural_household":
            return True
    snapshot = result_data.get("input_snapshot") or {}
    ownership = str(snapshot.get("land_ownership") or "").upper()
    if ownership == "LANDLESS":
        return True
    raw_area = snapshot.get("land_area_acres")
    if raw_area not in (None, ""):
        try:
            return Decimal(str(raw_area)) == Decimal("0")
        except (InvalidOperation, ValueError):
            return False
    return False


def _resolve_cash_amount(scheme_slug: str, result_data: dict) -> tuple[int | None, str]:
    meta = SCHEME_BENEFIT_META.get(scheme_slug)
    if not meta or meta["benefit_type"] != "CASH_ANNUAL":
        return None, (meta["note"] if meta else "Verify benefit amount on the official portal.")

    if scheme_slug == "odisha-cm-kisan" and _is_landless_cm_kisan_track(result_data):
        return (
            meta["landless_total_inr"],
            "Landless agricultural household track (up to ₹12,500 across approved installments — verify on official portal).",
        )

    return meta["standard_annual_inr"], meta["note"]


def calculate_benefit_maximization(*, user, farmer_profile=None, answers=None) -> dict:
    """
    Deterministically evaluate ALL published schemes in one pass.
    Reusable by both the REST API and the Sprint 5 Gemini AI Tool Calling layer.
    """
    provided_answers = answers or {}
    schemes = Scheme.objects.filter(
        publication_status=Scheme.PublicationStatus.PUBLISHED
    ).order_by("name")

    total_annual_benefit_inr = 0
    potential_additional_inr = 0
    benefit_breakdown = []
    additional_eligible_supports = []
    missing_questions = []

    for scheme in schemes:
        _, result_data = evaluate_scheme_eligibility(
            scheme=scheme,
            user=user,
            farmer_profile=farmer_profile,
            answers=provided_answers,
            persist=False,
        )

        outcome = result_data["outcome"]
        meta = SCHEME_BENEFIT_META.get(
            scheme.slug,
            {
                "benefit_type": "OTHER_VERIFY",
                "standard_annual_inr": None,
                "note": "Verify benefit details on the official government portal.",
            },
        )
        benefit_type = meta["benefit_type"]
        amount_inr, note = _resolve_cash_amount(scheme.slug, result_data)

        if benefit_type == "CASH_ANNUAL" and amount_inr is not None:
            if outcome == _ELIGIBLE:
                total_annual_benefit_inr += amount_inr
            elif outcome in _PENDING_OUTCOMES:
                potential_additional_inr += amount_inr
        elif outcome == _ELIGIBLE:
            additional_eligible_supports.append(
                {
                    "scheme_slug": scheme.slug,
                    "scheme_name": scheme.name,
                    "benefit_type": benefit_type,
                    "note": note,
                    "official_source_url": scheme.official_source_url,
                }
            )

        for item in result_data.get("missing_information") or []:
            missing_questions.append(
                {
                    "scheme_slug": scheme.slug,
                    "scheme_name": scheme.name,
                    "field_name": item.get("field_name"),
                    "question": item.get("question_prompt") or item.get("title"),
                }
            )

        benefit_breakdown.append(
            {
                "scheme_slug": scheme.slug,
                "scheme_name": scheme.name,
                "scheme_level": scheme.scheme_level,
                "status": outcome,
                "rule_version": result_data.get("rule_version_used", 0),
                "benefit_type": benefit_type,
                "annual_amount_inr": amount_inr if benefit_type == "CASH_ANNUAL" else None,
                "note": note,
                "missing_count": len(result_data.get("missing_information") or []),
                "official_source_url": scheme.official_source_url,
                "last_verified_at": (
                    scheme.last_verified_at.isoformat() if scheme.last_verified_at else None
                ),
            }
        )

    return {
        "total_annual_benefit_inr": total_annual_benefit_inr,
        "potential_additional_inr": potential_additional_inr,
        "eligible_cash_scheme_count": sum(
            1
            for row in benefit_breakdown
            if row["benefit_type"] == "CASH_ANNUAL" and row["status"] == _ELIGIBLE
        ),
        "additional_eligible_supports": additional_eligible_supports,
        "benefit_breakdown": benefit_breakdown,
        "missing_questions": missing_questions,
        "disclaimer": (
            "Preliminary rule-based estimate only. Conditional insurance (PMFBY) and "
            "equipment subsidies (GO-SUGAM) are excluded from guaranteed cash totals. "
            "Always verify final eligibility and amounts on official government portals."
        ),
    }
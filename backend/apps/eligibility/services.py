from collections import defaultdict
from decimal import Decimal, InvalidOperation

from django.db.models import Max

from .models import EligibilityAssessment, SchemeEligibilityRule

PROFILE_CONTEXT_FIELDS = (
    "full_name",
    "preferred_language",
    "state",
    "district",
    "block",
    "village",
    "land_area_acres",
    "land_ownership",
    "occupation",
    "primary_crops",
    "is_income_tax_payer",
)


def _is_missing(value):
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, (list, tuple, dict)):
        return len(value) == 0
    return False


def _to_json_safe(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, list):
        return [_to_json_safe(item) for item in value]
    if isinstance(value, dict):
        return {str(k): _to_json_safe(v) for k, v in value.items()}
    return value


def _coerce_bool(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"true", "yes", "1"}:
            return True
        if normalized in {"false", "no", "0"}:
            return False
    return None


def _coerce_decimal(value):
    if isinstance(value, bool):
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None


def build_applicant_context(farmer_profile=None, answers=None):
    context = {}

    if farmer_profile is not None:
        for field in PROFILE_CONTEXT_FIELDS:
            context[field] = getattr(farmer_profile, field)

    if answers:
        for key, value in answers.items():
            if not _is_missing(value):
                context[key] = value

    return context


def _compare_rule(rule, raw_value):
    op = rule.operator
    expected = rule.expected_value

    if op == SchemeEligibilityRule.Operator.NON_EMPTY:
        return not _is_missing(raw_value)

    if op == SchemeEligibilityRule.Operator.IS_TRUE:
        parsed = _coerce_bool(raw_value)
        return None if parsed is None else (parsed is True)

    if op == SchemeEligibilityRule.Operator.IS_FALSE:
        parsed = _coerce_bool(raw_value)
        return None if parsed is None else (parsed is False)

    if op in {
        SchemeEligibilityRule.Operator.GT,
        SchemeEligibilityRule.Operator.GTE,
        SchemeEligibilityRule.Operator.LT,
        SchemeEligibilityRule.Operator.LTE,
    }:
        left = _coerce_decimal(raw_value)
        right = _coerce_decimal(expected)
        if left is None or right is None:
            return False
        if op == SchemeEligibilityRule.Operator.GT:
            return left > right
        if op == SchemeEligibilityRule.Operator.GTE:
            return left >= right
        if op == SchemeEligibilityRule.Operator.LT:
            return left < right
        return left <= right

    if op in {SchemeEligibilityRule.Operator.EQ, SchemeEligibilityRule.Operator.NEQ}:
        if isinstance(expected, bool):
            parsed = _coerce_bool(raw_value)
            if parsed is None:
                return None
            matched = parsed is expected
        elif isinstance(expected, (int, float, Decimal)) and not isinstance(expected, bool):
            left = _coerce_decimal(raw_value)
            right = _coerce_decimal(expected)
            matched = left is not None and right is not None and left == right
        else:
            matched = str(raw_value).strip().lower() == str(expected).strip().lower()
        return matched if op == SchemeEligibilityRule.Operator.EQ else (not matched)

    if op in {SchemeEligibilityRule.Operator.IN, SchemeEligibilityRule.Operator.NOT_IN}:
        options = expected if isinstance(expected, list) else []
        normalized_options = [str(item).strip().lower() for item in options]
        in_list = str(raw_value).strip().lower() in normalized_options
        return in_list if op == SchemeEligibilityRule.Operator.IN else (not in_list)

    return False


def evaluate_rule(rule, context):
    raw_value = context.get(rule.field_name)
    base_item = {
        "rule_code": rule.rule_code,
        "title": rule.title,
        "field_name": rule.field_name,
        "rule_category": rule.rule_category,
        "rule_group": rule.rule_group,
        "provided_value": _to_json_safe(raw_value),
    }

    if _is_missing(raw_value):
        return "MISSING", {
            **base_item,
            "question_prompt": rule.question_prompt or f"Please provide {rule.title}.",
            "input_type": rule.input_type,
            "message": rule.missing_message or f"Missing required information: {rule.title}.",
        }

    result = _compare_rule(rule, raw_value)
    if result is None:
        return "MISSING", {
            **base_item,
            "question_prompt": rule.question_prompt or f"Please provide {rule.title}.",
            "input_type": rule.input_type,
            "message": rule.missing_message or f"Please clarify: {rule.title}.",
        }

    if result:
        return "PASS", {
            **base_item,
            "message": rule.pass_message or f"Satisfied: {rule.title}.",
        }

    return "FAIL", {
        **base_item,
        "message": rule.fail_message or f"Not met: {rule.title}.",
    }


def _evaluate_rule_bucket(rules, context):
    matched = []
    unmet = []
    missing_mandatory = []
    missing_verification = []

    for rule in rules:
        status, detail = evaluate_rule(rule, context)
        if status == "PASS":
            matched.append(detail)
        elif status == "FAIL":
            unmet.append(detail)
        elif rule.rule_category == SchemeEligibilityRule.RuleCategory.VERIFICATION:
            missing_verification.append(detail)
        else:
            missing_mandatory.append(detail)

    return {
        "matched": matched,
        "unmet": unmet,
        "missing_mandatory": missing_mandatory,
        "missing_verification": missing_verification,
    }


def _determine_bucket_state(bucket):
    if bucket["unmet"]:
        return "FAIL"
    if bucket["missing_mandatory"]:
        return "MISSING_MANDATORY"
    if bucket["missing_verification"]:
        return "MISSING_VERIFICATION"
    return "PASS"


def evaluate_scheme_eligibility(*, scheme, user=None, farmer_profile=None, answers=None, persist=True):
    active_rules = SchemeEligibilityRule.objects.filter(scheme=scheme, is_active=True)
    latest_version = active_rules.aggregate(max_v=Max("rule_version"))["max_v"]

    context = build_applicant_context(farmer_profile=farmer_profile, answers=answers)
    snapshot = {k: _to_json_safe(v) for k, v in context.items()}

    if not latest_version:
        result_data = {
            "outcome": EligibilityAssessment.Outcome.OFFICIAL_VERIFICATION_REQUIRED,
            "scheme_version": scheme.version,
            "rule_version_used": 0,
            "input_snapshot": snapshot,
            "matched_criteria": [],
            "unmet_criteria": [],
            "missing_information": [],
            "verification_required": [
                {
                    "rule_code": "rules_not_configured",
                    "title": "Official Rule Verification",
                    "message": (
                        "Structured eligibility rules are not yet configured for this "
                        "scheme. Please verify details on the official portal."
                    ),
                }
            ],
            "explanation_summary": (
                "Official verification required: structured rules for this scheme "
                "are not configured yet."
            ),
        }
        if persist and user is not None:
            return EligibilityAssessment.objects.create(
                user=user,
                scheme=scheme,
                **result_data,
            ), result_data
        return None, result_data

    versioned_rules = list(
        active_rules.filter(rule_version=latest_version).order_by("display_order", "id")
    )

    shared_rules = [r for r in versioned_rules if not r.rule_group]
    grouped_rules = defaultdict(list)
    for r in versioned_rules:
        if r.rule_group:
            grouped_rules[r.rule_group].append(r)

    shared_bucket = _evaluate_rule_bucket(shared_rules, context)
    shared_state = _determine_bucket_state(shared_bucket)

    matched = list(shared_bucket["matched"])
    unmet = list(shared_bucket["unmet"])
    missing_info = list(shared_bucket["missing_mandatory"])
    verification_req = list(shared_bucket["missing_verification"])

    track_states = {}
    if grouped_rules:
        track_buckets = {
            group_name: _evaluate_rule_bucket(rules, context)
            for group_name, rules in grouped_rules.items()
        }
        track_states = {
            group_name: _determine_bucket_state(bucket)
            for group_name, bucket in track_buckets.items()
        }

        passing_tracks = [g for g, st in track_states.items() if st == "PASS"]
        verifying_tracks = [g for g, st in track_states.items() if st == "MISSING_VERIFICATION"]
        incomplete_tracks = [g for g, st in track_states.items() if st == "MISSING_MANDATORY"]

        if passing_tracks:
            chosen = track_buckets[passing_tracks[0]]
            matched.extend(chosen["matched"])
        elif verifying_tracks:
            chosen = track_buckets[verifying_tracks[0]]
            matched.extend(chosen["matched"])
            verification_req.extend(chosen["missing_verification"])
        elif incomplete_tracks:
            for g in incomplete_tracks:
                matched.extend(track_buckets[g]["matched"])
                missing_info.extend(track_buckets[g]["missing_mandatory"])
                verification_req.extend(track_buckets[g]["missing_verification"])
        else:
            for bucket in track_buckets.values():
                unmet.extend(bucket["unmet"])

    # Determine final deterministic outcome
    tracks_failed = bool(grouped_rules) and all(
        st == "FAIL" for st in track_states.values()
    )
    tracks_incomplete = bool(grouped_rules) and not any(
        st in {"PASS", "MISSING_VERIFICATION"} for st in track_states.values()
    ) and not tracks_failed

    if shared_state == "FAIL" or tracks_failed:
        outcome = EligibilityAssessment.Outcome.PRELIMINARY_INELIGIBLE
        summary = (
            f"Preliminary Ineligible for {scheme.short_name or scheme.name}: "
            f"{len(unmet)} criterion/criteria did not match."
        )
    elif shared_state == "MISSING_MANDATORY" or tracks_incomplete:
        outcome = EligibilityAssessment.Outcome.INSUFFICIENT_INFORMATION
        summary = (
            f"Insufficient Information for {scheme.short_name or scheme.name}: "
            f"please provide {len(missing_info)} missing detail(s)."
        )
    elif shared_state == "MISSING_VERIFICATION" or verification_req:
        outcome = EligibilityAssessment.Outcome.OFFICIAL_VERIFICATION_REQUIRED
        summary = (
            f"Official Verification Required for {scheme.short_name or scheme.name}: "
            f"mandatory criteria passed, but {len(verification_req)} official check(s) require confirmation."
        )
    else:
        outcome = EligibilityAssessment.Outcome.PRELIMINARY_ELIGIBLE
        summary = (
            f"Preliminary Eligible for {scheme.short_name or scheme.name}: "
            f"all {len(matched)} checked criteria matched. This is preliminary guidance, not official approval."
        )

    result_data = {
        "outcome": outcome,
        "scheme_version": scheme.version,
        "rule_version_used": latest_version,
        "input_snapshot": snapshot,
        "matched_criteria": matched,
        "unmet_criteria": unmet,
        "missing_information": missing_info,
        "verification_required": verification_req,
        "explanation_summary": summary,
    }

    assessment = None
    if persist and user is not None:
        assessment = EligibilityAssessment.objects.create(
            user=user,
            scheme=scheme,
            **result_data,
        )

    return assessment, result_data
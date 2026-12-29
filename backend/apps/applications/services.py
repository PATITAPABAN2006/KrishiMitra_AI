import hashlib
import secrets
from datetime import timedelta

from django.db.models import F
from django.utils import timezone

from apps.common.pii_guard import scan_and_redact_pii
from apps.farmers.models import FarmerProfile
from apps.schemes.models import Scheme

from .models import ApplicationDraft, ApplicationTemplate, QuickFillToken

QUICK_FILL_TTL_HOURS = 24

_FORBIDDEN_KEY_FRAGMENTS = (
    "aadhaar",
    "aadhar",
    "bank_account",
    "account_no",
    "account_number",
    "ifsc",
    "otp",
    "password",
    "mpin",
    "cvv",
)

_DISCLAIMER = (
    "Preliminary Ready-to-Apply draft only — NOT an official government submission. "
    "Verify details and submit directly on the official portal or at your nearest CSC / Jan Seva Kendra. "
    "Never enter Aadhaar, bank account numbers, IFSC codes, or OTPs here."
)


class ApplicationPIIBlockedError(Exception):
    def __init__(self, message: str, field_key: str, pii_types: list[str] | None = None):
        super().__init__(message)
        self.message = message
        self.field_key = field_key
        self.pii_types = pii_types or []


class QuickFillInvalidError(Exception):
    """Raised when token does not exist."""


class QuickFillExpiredError(Exception):
    """Raised when token has expired or been revoked."""


def hash_quick_fill_token(raw_token: str) -> str:
    return hashlib.sha256((raw_token or "").encode("utf-8")).hexdigest()


def _scheme_display_name(scheme: Scheme) -> str:
    return getattr(scheme, "title", None) or getattr(scheme, "name", None) or scheme.slug


def _sanitize_answers(raw_answers: dict, language: str = "en") -> dict:
    if not isinstance(raw_answers, dict):
        raise ValueError("answers must be a JSON object.")

    sanitized: dict = {}
    for key, value in raw_answers.items():
        clean_key = str(key).strip()
        lowered_key = clean_key.lower()
        if any(frag in lowered_key for frag in _FORBIDDEN_KEY_FRAGMENTS):
            raise ApplicationPIIBlockedError(
                message=(
                    f"Field '{clean_key}' is blocked for your safety. "
                    "Never store Aadhaar, bank account, IFSC, or OTP inside KrishiMitra AI."
                ),
                field_key=clean_key,
                pii_types=["FORBIDDEN_KEY"],
            )

        if isinstance(value, str):
            trimmed = value.strip()[:500]
            if trimmed:
                pii_check = scan_and_redact_pii(trimmed, language=language)
                if pii_check.detected:
                    raise ApplicationPIIBlockedError(
                        message=pii_check.warning_message,
                        field_key=clean_key,
                        pii_types=list(pii_check.types),
                    )
            sanitized[clean_key] = trimmed
        elif isinstance(value, (bool, int, float)) or value is None:
            sanitized[clean_key] = value
        elif isinstance(value, list):
            clean_items = []
            for item in value[:20]:
                item_str = str(item).strip()[:100]
                if item_str:
                    pii_check = scan_and_redact_pii(item_str, language=language)
                    if pii_check.detected:
                        raise ApplicationPIIBlockedError(
                            message=pii_check.warning_message,
                            field_key=clean_key,
                            pii_types=list(pii_check.types),
                        )
                    clean_items.append(item_str)
            sanitized[clean_key] = clean_items
        else:
            raise ValueError(f"Unsupported value type for '{clean_key}'.")

    return sanitized


def _is_filled(value) -> bool:
    if value is None:
        return False
    if isinstance(value, bool):
        return value is True
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, list):
        return len(value) > 0
    return True


def calculate_completion(template: ApplicationTemplate, answers: dict, checklist_state: dict) -> int:
    total_items = 0
    completed_items = 0

    for step in template.steps.all():
        for field in step.field_schema or []:
            if field.get("required"):
                total_items += 1
                if _is_filled(answers.get(field["key"])):
                    completed_items += 1
        for doc in step.documents_to_carry or []:
            total_items += 1
            if checklist_state.get(doc) is True:
                completed_items += 1

    if total_items == 0:
        return 100
    return int(round((completed_items / total_items) * 100))


def _prefill_from_profile(template: ApplicationTemplate, profile: FarmerProfile | None) -> dict:
    if not profile:
        return {}

    safe_map = {
        "full_name": profile.full_name,
        "state": profile.state,
        "district": profile.district,
        "block": profile.block,
        "village": profile.village,
        "land_area_acres": str(profile.land_area_acres) if profile.land_area_acres is not None else "",
        "land_ownership": profile.land_ownership,
        "occupation": profile.occupation,
        "primary_crops": ", ".join(profile.primary_crops) if isinstance(profile.primary_crops, list) else "",
        "is_income_tax_payer": (
            "No" if profile.is_income_tax_payer is False else ("Yes" if profile.is_income_tax_payer is True else "")
        ),
    }

    prefilled: dict = {}
    for step in template.steps.all():
        for field in step.field_schema or []:
            source_key = field.get("prefill_from")
            if source_key and safe_map.get(source_key):
                prefilled[field["key"]] = safe_map[source_key]
    return prefilled


def create_application_draft(*, user, scheme_slug: str) -> ApplicationDraft:
    scheme = Scheme.objects.get(slug=scheme_slug)
    template = ApplicationTemplate.objects.prefetch_related("steps").get(
        scheme=scheme,
        is_active=True,
    )
    profile = FarmerProfile.objects.filter(user=user).first()
    initial_answers = _prefill_from_profile(template, profile)
    completion = calculate_completion(template, initial_answers, {})

    return ApplicationDraft.objects.create(
        user=user,
        scheme=scheme,
        template=template,
        status=ApplicationDraft.Status.DRAFT,
        current_step=1,
        answers=initial_answers,
        checklist_state={},
        completion_percent=completion,
    )


def update_application_draft(
    *,
    draft: ApplicationDraft,
    answers: dict | None = None,
    checklist_state: dict | None = None,
    current_step: int | None = None,
    disclaimer_acknowledged: bool | None = None,
    status: str | None = None,
) -> ApplicationDraft:
    profile = FarmerProfile.objects.filter(user=draft.user).first()
    lang = getattr(profile, "preferred_language", "en") or "en"

    if answers is not None:
        cleaned = _sanitize_answers(answers, language=lang)
        merged = dict(draft.answers or {})
        merged.update(cleaned)
        draft.answers = merged

    if checklist_state is not None:
        merged_checklist = dict(draft.checklist_state or {})
        for doc_name, checked in checklist_state.items():
            merged_checklist[str(doc_name)[:200]] = bool(checked)
        draft.checklist_state = merged_checklist

    if current_step is not None:
        max_step = max(draft.template.steps.count(), 1)
        draft.current_step = max(1, min(int(current_step), max_step))

    if disclaimer_acknowledged is not None:
        draft.disclaimer_acknowledged = bool(disclaimer_acknowledged)

    draft.completion_percent = calculate_completion(
        draft.template,
        draft.answers,
        draft.checklist_state,
    )

    if status in ApplicationDraft.Status.values:
        draft.status = status
    elif draft.completion_percent == 100 and draft.disclaimer_acknowledged:
        draft.status = ApplicationDraft.Status.READY_FOR_SUBMISSION
    elif draft.status == ApplicationDraft.Status.READY_FOR_SUBMISSION and draft.completion_percent < 100:
        draft.status = ApplicationDraft.Status.DRAFT

    draft.save()
    return draft


def create_quick_fill_token(draft: ApplicationDraft) -> tuple[QuickFillToken, str]:
    now = timezone.now()
    # Revoke any previously active links so only the latest QR stays valid.
    QuickFillToken.objects.filter(draft=draft, revoked_at__isnull=True).update(revoked_at=now)

    raw_token = secrets.token_urlsafe(24)
    token_obj = QuickFillToken.objects.create(
        draft=draft,
        token_hash=hash_quick_fill_token(raw_token),
        expires_at=now + timedelta(hours=QUICK_FILL_TTL_HOURS),
    )
    return token_obj, raw_token


def revoke_quick_fill_tokens(draft: ApplicationDraft) -> int:
    return QuickFillToken.objects.filter(draft=draft, revoked_at__isnull=True).update(
        revoked_at=timezone.now()
    )


def resolve_quick_fill_payload(raw_token: str) -> dict:
    token_hash = hash_quick_fill_token(raw_token)
    token_obj = (
        QuickFillToken.objects.select_related("draft", "draft__scheme", "draft__template")
        .filter(token_hash=token_hash)
        .first()
    )
    if token_obj is None:
        raise QuickFillInvalidError("Quick-Fill link not found.")

    now = timezone.now()
    if token_obj.revoked_at is not None or token_obj.expires_at <= now:
        raise QuickFillExpiredError("This Quick-Fill link has expired or been revoked.")

    QuickFillToken.objects.filter(pk=token_obj.pk).update(
        access_count=F("access_count") + 1,
        last_accessed_at=now,
    )

    draft = token_obj.draft
    template = draft.template
    copy_fields = []
    documents_to_carry = []

    for step in template.steps.all():
        for field in step.field_schema or []:
            value = (draft.answers or {}).get(field["key"], "")
            if _is_filled(value):
                copy_fields.append(
                    {
                        "key": field["key"],
                        "label": field["label"],
                        "value": ", ".join(value) if isinstance(value, list) else str(value),
                        "step": step.step_number,
                    }
                )
        for doc in step.documents_to_carry or []:
            documents_to_carry.append(
                {
                    "name": doc,
                    "ready": bool((draft.checklist_state or {}).get(doc, False)),
                }
            )

    return {
        "scheme_slug": draft.scheme.slug,
        "scheme_name": _scheme_display_name(draft.scheme),
        "template_title": template.title,
        "official_portal_url": template.official_portal_url,
        "status": draft.status,
        "completion_percent": draft.completion_percent,
        "expires_at": token_obj.expires_at.isoformat(),
        "copy_fields": copy_fields,
        "documents_to_carry": documents_to_carry,
        "disclaimer": _DISCLAIMER,
    }
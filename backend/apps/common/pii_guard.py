from dataclasses import dataclass
import re

# Localized user warnings shown whenever sensitive PII is detected.
_WARNINGS = {
    "od": (
        "ଦୟାକରି ଆଧାର ନମ୍ବର, ବ୍ୟାଙ୍କ ଖାତା ନମ୍ବର, IFSC କୋଡ୍ କିମ୍ବା OTP ଏଠାରେ କୁହନ୍ତୁ କିମ୍ବା ଲେଖନ୍ତୁ ନାହିଁ। "
        "ଆପଣଙ୍କ ସୁରକ୍ଷା ପାଇଁ ଏହାକୁ ସ୍ୱୟଂଚାଳିତ ଭାବେ ଲୁଚାଇ ଦିଆଯାଇଛି।"
    ),
    "hi": (
        "कृपया आधार नंबर, बैंक खाता नंबर, IFSC कोड या OTP यहाँ न बोलें या लिखें। "
        "आपकी सुरक्षा के लिए इसे स्वतः हटा दिया गया है।"
    ),
    "en": (
        "Please do not share Aadhaar numbers, bank account numbers, IFSC codes, or OTPs here. "
        "For your safety, it was automatically masked and not saved."
    ),
}

# Patterns carefully tuned to avoid false positives on amounts (4000, 6000, 12500) or years (2026).
_IFSC_PATTERN = re.compile(r"\b[A-Za-z]{4}0[A-Za-z0-9]{6}\b")
_AADHAAR_PATTERN = re.compile(r"(?<!\d)[2-9]\d{3}[\s-]?\d{4}[\s-]?\d{4}(?!\d)")
_CONTEXT_BANK_PATTERN = re.compile(
    r"(?i)(?:bank|account|acc|a/c|ବ୍ୟାଙ୍କ|ଖାତା|बैंक|खाता)[^\d]{0,20}(\d{9,18})(?!\d)"
)
_LONG_BANK_PATTERN = re.compile(r"(?<!\d)\d{13,18}(?!\d)")
_OTP_PATTERN = re.compile(
    r"(?i)(?:(?:\botp\b|one[\s-]?time[\s-]?password|ଓଟିପି|ओटीपी)[^\d]{0,20}(\d{4,8})(?!\d))"
    r"|(?:(?<!\d)(\d{4,8})[^\d]{0,12}(?:\botp\b|ଓଟିପି|ओटीपी))"
)


@dataclass(frozen=True)
class PIICheckResult:
    detected: bool
    types: tuple[str, ...]
    sanitized_text: str
    warning_message: str | None


def scan_and_redact_pii(text: str, language: str = "en") -> PIICheckResult:
    """
    Detect and redact common Indian PII formats (IFSC, Aadhaar, bank account, OTP).
    Note: Regex catches common formats as defense-in-depth, not every possible wording.
    """
    if not text:
        return PIICheckResult(
            detected=False,
            types=(),
            sanitized_text="",
            warning_message=None,
        )

    sanitized = text
    found_types: list[str] = []

    def _record(label: str) -> None:
        if label not in found_types:
            found_types.append(label)

    # 1. IFSC code (e.g., SBIN0001234)
    if _IFSC_PATTERN.search(sanitized):
        sanitized = _IFSC_PATTERN.sub("[REDACTED_IFSC]", sanitized)
        _record("IFSC")

    # 2. Aadhaar-like 12-digit number (starts with 2-9, optional spaces/hyphens)
    if _AADHAAR_PATTERN.search(sanitized):
        sanitized = _AADHAAR_PATTERN.sub("[REDACTED_AADHAAR]", sanitized)
        _record("AADHAAR")

    # 3. Bank account numbers (with bank/account context OR standalone 13-18 digits)
    def _mask_context_bank(match: re.Match) -> str:
        _record("BANK_ACCOUNT")
        return match.group(0).replace(match.group(1), "[REDACTED_BANK_ACCOUNT]")

    sanitized = _CONTEXT_BANK_PATTERN.sub(_mask_context_bank, sanitized)
    if _LONG_BANK_PATTERN.search(sanitized):
        sanitized = _LONG_BANK_PATTERN.sub("[REDACTED_BANK_ACCOUNT]", sanitized)
        _record("BANK_ACCOUNT")

    # 4. OTP digits paired with OTP keywords (English, Odia, Hindi)
    def _mask_otp(match: re.Match) -> str:
        _record("OTP")
        digits = match.group(1) or match.group(2)
        return match.group(0).replace(digits, "[REDACTED_OTP]")

    sanitized = _OTP_PATTERN.sub(_mask_otp, sanitized)

    detected = bool(found_types)
    lang = (language or "en").strip().lower()
    warning = _WARNINGS.get(lang, _WARNINGS["en"]) if detected else None

    return PIICheckResult(
        detected=detected,
        types=tuple(found_types),
        sanitized_text=sanitized,
        warning_message=warning,
    )
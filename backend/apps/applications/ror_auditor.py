import io
import re
from difflib import SequenceMatcher
from decimal import Decimal, InvalidOperation

from apps.common.pii_guard import scan_and_redact_pii
from apps.farmers.models import FarmerProfile
from integrations.vision import VisionProviderError, get_vision_provider

MAX_ROR_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB strict RAM cap
_ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


class RoRValidationError(Exception):
    """Raised when the uploaded image fails validation or safety checks."""


def _detect_image_mime(header: bytes) -> str | None:
    if header.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "image/webp"
    return None


def _normalize_name(name: str) -> str:
    return re.sub(r"\s+", " ", (name or "").strip().lower())


def _parse_decimal(text: str) -> Decimal | None:
    match = re.search(r"\d+(?:\.\d+)?", text or "")
    if not match:
        return None
    try:
        return Decimal(match.group(0))
    except InvalidOperation:
        return None


def audit_ror_image_in_ram(*, user, uploaded_file, expected_name: str = "") -> dict:
    """Validate and audit a RoR/Patta image strictly in memory (zero disk/DB storage)."""
    if uploaded_file is None:
        raise RoRValidationError("Please upload a RoR / Patta image (.jpg, .png, .webp).")

    if uploaded_file.size > MAX_ROR_IMAGE_BYTES:
        raise RoRValidationError("Image must be 5 MB or smaller.")

    filename = (getattr(uploaded_file, "name", "") or "").lower()
    if not any(filename.endswith(ext) for ext in _ALLOWED_EXTENSIONS):
        raise RoRValidationError("Only .jpg, .jpeg, .png, or .webp images are allowed.")

    ram_buffer = io.BytesIO()
    try:
        for chunk in uploaded_file.chunks():
            ram_buffer.write(chunk)
        image_bytes = ram_buffer.getvalue()

        mime_type = _detect_image_mime(image_bytes[:16])
        if not mime_type:
            raise RoRValidationError(
                "Invalid image file signature. Upload a real JPG, PNG, or WebP photo of your RoR / Patta."
            )

        extraction = get_vision_provider().extract_ror_fields(
            image_bytes=image_bytes,
            mime_type=mime_type,
        )
    finally:
        # Explicitly clear RAM buffer before returning.
        ram_buffer.close()

    if extraction.document_looks_like_sensitive_id:
        raise RoRValidationError(
            "Sensitive ID or bank document detected and discarded immediately. "
            "Upload ONLY your land record (RoR / Patta) — never Aadhaar, PAN, or bank passbook."
        )

    # Extra Zero-PII safety pass on extracted strings.
    joined_text = " ".join(
        [extraction.owner_name, extraction.khata_no, extraction.plot_no, extraction.district, extraction.village]
    )
    pii_check = scan_and_redact_pii(joined_text, language="en")
    if pii_check.detected:
        raise RoRValidationError(
            "Potential sensitive personal/financial number detected and discarded. "
            "Upload ONLY a clean RoR / Patta image."
        )

    profile = FarmerProfile.objects.filter(user=user).first()
    reference_name = (expected_name or getattr(profile, "full_name", "") or "").strip()
    audit_alerts: list[dict] = []
    name_similarity = None

    if extraction.owner_name and reference_name:
        ratio = SequenceMatcher(
            None,
            _normalize_name(reference_name),
            _normalize_name(extraction.owner_name),
        ).ratio()
        name_similarity = round(ratio * 100, 1)

        if ratio >= 0.99:
            audit_alerts.append(
                {
                    "severity": "GREEN",
                    "code": "NAME_MATCH",
                    "title": "Owner Name Matches",
                    "message_en": f"RoR name '{extraction.owner_name}' matches '{reference_name}'.",
                    "message_od": f"ପଟ୍ଟା ନାମ '{extraction.owner_name}' ଆପଣଙ୍କ ପ୍ରୋଫାଇଲ୍ ନାମ ସହ ମେଳ ଖାଉଛି।",
                    "message_hi": f"पट्टा नाम '{extraction.owner_name}' आपके प्रोफ़ाइल नाम से मेल खाता है।",
                }
            )
        elif ratio >= 0.60:
            audit_alerts.append(
                {
                    "severity": "AMBER",
                    "code": "NAME_SPELLING_MISMATCH",
                    "title": "Minor Spelling Mismatch Detected",
                    "message_en": (
                        f"RoR shows '{extraction.owner_name}' vs profile '{reference_name}' ({name_similarity}% match). "
                        "Even a small spelling mismatch can delay PM-KISAN / CM-KISAN verification."
                    ),
                    "message_od": (
                        f"ପଟ୍ଟାରେ '{extraction.owner_name}' ଏବଂ ପ୍ରୋଫାଇଲ୍‌ରେ '{reference_name}' ଲେଖାଅଛି ({name_similarity}% ମେଳ)। "
                        "ଏହି ଛୋଟ ବନାନ ପାର୍ଥକ୍ୟ ଯୋଗୁଁ ଯୋଜନା ଯାଞ୍ଚରେ ଅସୁବିଧା ହୋଇପାରେ।"
                    ),
                    "message_hi": (
                        f"पट्टे में '{extraction.owner_name}' और प्रोफ़ाइल में '{reference_name}' लिखा है ({name_similarity}% मिलान)। "
                        "छोटी वर्तनी अंतर से PM-KISAN / CM-KISAN सत्यापन अटक सकता है।"
                    ),
                }
            )
        else:
            audit_alerts.append(
                {
                    "severity": "RED",
                    "code": "NAME_MAJOR_MISMATCH",
                    "title": "Major Name Mismatch",
                    "message_en": (
                        f"RoR shows '{extraction.owner_name}' vs profile '{reference_name}' ({name_similarity}% match). "
                        "Verify this RoR belongs to the applicant before applying."
                    ),
                    "message_od": (
                        f"ପଟ୍ଟାରେ '{extraction.owner_name}' ଏବଂ ପ୍ରୋଫାଇଲ୍‌ରେ '{reference_name}' ଅଛି ({name_similarity}% ମେଳ)। "
                        "ଆବେଦନ ପୂର୍ବରୁ ଯାଞ୍ଚ କରନ୍ତୁ।"
                    ),
                    "message_hi": (
                        f"पट्टे में '{extraction.owner_name}' और प्रोफ़ाइल में '{reference_name}' है ({name_similarity}% मिलान)। "
                        "आवेदन से पहले इसकी पुष्टि करें।"
                    ),
                }
            )

    profile_acres = getattr(profile, "land_area_acres", None)
    ror_acres = _parse_decimal(extraction.area_acres)
    if profile_acres is not None and ror_acres is not None:
        diff = abs(Decimal(str(profile_acres)) - ror_acres)
        if diff > Decimal("0.05"):
            audit_alerts.append(
                {
                    "severity": "AMBER",
                    "code": "AREA_MISMATCH",
                    "title": "Land Area Difference",
                    "message_en": (
                        f"RoR shows {ror_acres} acres vs profile {profile_acres} acres. "
                        "Update your profile or verify total cultivable plots before applying."
                    ),
                    "message_od": (
                        f"ପଟ୍ଟାରେ {ror_acres} ଏକର ଏବଂ ପ୍ରୋଫାଇଲ୍‌ରେ {profile_acres} ଏକର ଅଛି। ଆବେଦନ ପୂର୍ବରୁ ସଠିକ୍ ଜମି ପରିମାଣ ଯାଞ୍ଚ କରନ୍ତୁ।"
                    ),
                    "message_hi": (
                        f"पट्टे में {ror_acres} एकड़ और प्रोफ़ाइल में {profile_acres} एकड़ है। आवेदन से पहले क्षेत्रफल की जांच करें।"
                    ),
                }
            )

    return {
        "stored": False,
        "provider": extraction.provider,
        "model": extraction.model,
        "extracted": {
            "owner_name": extraction.owner_name,
            "khata_no": extraction.khata_no,
            "plot_no": extraction.plot_no,
            "area_acres": extraction.area_acres,
            "district": extraction.district,
            "village": extraction.village,
        },
        "compared_against_name": reference_name,
        "name_similarity_percent": name_similarity,
        "audit_alerts": audit_alerts,
        "privacy_notice": (
            "Zero-Storage Audit: This image was analyzed in temporary memory only and immediately discarded."
        ),
    }
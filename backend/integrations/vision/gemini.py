import json
import logging
import os
import re

from google import genai
from google.genai import types

from .base import RoRExtractionResult, VisionDocumentProvider, VisionProviderError

logger = logging.getLogger(__name__)

_ROR_PROMPT = (
    "You are auditing an Indian agricultural land record (RoR / Patta / Khatiyan) image. "
    "FIRST check if the image is an Aadhaar card, PAN card, bank passbook, debit/credit card, "
    "voter ID, or OTP screenshot. If YES, set document_looks_like_sensitive_id to true and leave "
    "all other fields as empty strings. "
    "Otherwise extract ONLY these non-sensitive land fields as strict JSON with keys: "
    "owner_name, khata_no, plot_no, area_acres, district, village, document_looks_like_sensitive_id. "
    "Convert acreage to decimal acres if listed in hectares (1 ha = 2.471 acres). "
    "Use empty string for any field not clearly visible."
)

_FALLBACK_MODELS = (
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
)


def _parse_json_object(raw_text: str) -> dict:
    cleaned = (raw_text or "").strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if not match:
            raise
        data = json.loads(match.group(0))
    return data if isinstance(data, dict) else {}


class GeminiVisionProvider(VisionDocumentProvider):
    """Resilient Gemini Vision RoR extractor using in-memory bytes via google-genai."""

    provider_name = "gemini"

    def __init__(self) -> None:
        self.api_key = os.getenv("GEMINI_API_KEY", "").strip()
        primary = (
            os.getenv("GEMINI_VISION_MODEL")
            or os.getenv("GEMINI_MODEL")
            or "gemini-3.5-flash"
        ).strip()
        # Preserve order while deduplicating fallback candidates
        self.models = list(dict.fromkeys([primary, *_FALLBACK_MODELS]))

    def extract_ror_fields(self, *, image_bytes: bytes, mime_type: str) -> RoRExtractionResult:
        if not self.api_key:
            raise VisionProviderError(
                "GEMINI_API_KEY is missing in backend/.env. Set VISION_PROVIDER=mock for offline testing."
            )

        client = genai.Client(
            api_key=self.api_key,
            http_options=types.HttpOptions(timeout=20000),
        )
        last_exc: Exception | None = None

        for model_name in self.models:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=[
                        types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                        types.Part.from_text(text=_ROR_PROMPT),
                    ],
                    config=types.GenerateContentConfig(
                        temperature=0.0,
                        max_output_tokens=1024,
                        response_mime_type="application/json",
                    ),
                )
                parsed = _parse_json_object(response.text or "")
                return RoRExtractionResult(
                    owner_name=str(parsed.get("owner_name") or "").strip()[:150],
                    khata_no=str(parsed.get("khata_no") or "").strip()[:80],
                    plot_no=str(parsed.get("plot_no") or "").strip()[:80],
                    area_acres=str(parsed.get("area_acres") or "").strip()[:32],
                    district=str(parsed.get("district") or "").strip()[:100],
                    village=str(parsed.get("village") or "").strip()[:120],
                    document_looks_like_sensitive_id=bool(
                        parsed.get("document_looks_like_sensitive_id", False)
                    ),
                    provider=self.provider_name,
                    model=model_name,
                )
            except Exception as exc:
                last_exc = exc
                logger.warning("Gemini Vision attempt failed on model=%s: %s", model_name, exc)

        raise VisionProviderError(
            "Could not audit this RoR image with Gemini Vision right now. Please try again."
        ) from last_exc
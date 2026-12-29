import json
import os

from google import genai
from google.genai import types

from .base import RoRExtractionResult, VisionDocumentProvider, VisionProviderError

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


class GeminiVisionProvider(VisionDocumentProvider):
    """Gemini Vision RoR extractor using in-memory bytes via google-genai."""

    provider_name = "gemini"

    def __init__(self) -> None:
        self.api_key = os.getenv("GEMINI_API_KEY", "").strip()
        self.model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()

    def extract_ror_fields(self, *, image_bytes: bytes, mime_type: str) -> RoRExtractionResult:
        if not self.api_key:
            raise VisionProviderError(
                "GEMINI_API_KEY is missing in backend/.env. Set VISION_PROVIDER=mock for offline testing."
            )

        try:
            client = genai.Client(api_key=self.api_key)
            response = client.models.generate_content(
                model=self.model,
                contents=[
                    types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                    types.Part.from_text(text=_ROR_PROMPT),
                ],
                config=types.GenerateContentConfig(
                    temperature=0.0,
                    max_output_tokens=300,
                    response_mime_type="application/json",
                ),
            )
            raw_json = (response.text or "").strip()
            parsed = json.loads(raw_json)
        except Exception as exc:
            raise VisionProviderError(
                "Could not audit this RoR image with Gemini Vision. Try a clearer photo."
            ) from exc

        return RoRExtractionResult(
            owner_name=str(parsed.get("owner_name") or "").strip()[:150],
            khata_no=str(parsed.get("khata_no") or "").strip()[:80],
            plot_no=str(parsed.get("plot_no") or "").strip()[:80],
            area_acres=str(parsed.get("area_acres") or "").strip()[:32],
            district=str(parsed.get("district") or "").strip()[:100],
            village=str(parsed.get("village") or "").strip()[:120],
            document_looks_like_sensitive_id=bool(parsed.get("document_looks_like_sensitive_id", False)),
            provider=self.provider_name,
            model=self.model,
        )
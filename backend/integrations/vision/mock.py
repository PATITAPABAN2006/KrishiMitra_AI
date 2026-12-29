from .base import RoRExtractionResult, VisionDocumentProvider


class MockVisionProvider(VisionDocumentProvider):
    """Offline deterministic Vision provider for unit tests."""

    provider_name = "mock"

    def extract_ror_fields(self, *, image_bytes: bytes, mime_type: str) -> RoRExtractionResult:
        marker = image_bytes[:64]
        if b"SENSITIVE_ID" in marker:
            return RoRExtractionResult(
                owner_name="",
                khata_no="",
                plot_no="",
                area_acres="",
                district="",
                village="",
                document_looks_like_sensitive_id=True,
                provider=self.provider_name,
                model="mock-vision-v1",
            )
        if b"EXACT_MATCH" in marker:
            owner_name = "Ramesh Sahoo"
            area_acres = "2.50"
        else:
            owner_name = "Ramesh Sahu"
            area_acres = "2.10"

        return RoRExtractionResult(
            owner_name=owner_name,
            khata_no="142/85",
            plot_no="318",
            area_acres=area_acres,
            district="Jajpur",
            village="Kantia",
            document_looks_like_sensitive_id=False,
            provider=self.provider_name,
            model="mock-vision-v1",
        )
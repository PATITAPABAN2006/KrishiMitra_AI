from abc import ABC, abstractmethod
from dataclasses import dataclass


class VisionProviderError(Exception):
    """Raised when a Vision document extractor fails."""


@dataclass(frozen=True)
class RoRExtractionResult:
    owner_name: str
    khata_no: str
    plot_no: str
    area_acres: str
    district: str
    village: str
    document_looks_like_sensitive_id: bool
    provider: str
    model: str


class VisionDocumentProvider(ABC):
    provider_name: str = "base"

    @abstractmethod
    def extract_ror_fields(self, *, image_bytes: bytes, mime_type: str) -> RoRExtractionResult:
        """Analyze RoR/Patta image strictly in memory and return extracted non-PII fields."""
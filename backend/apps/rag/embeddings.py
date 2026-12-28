import hashlib
import math
import os
import re

from google import genai
from google.genai import types

_WORD_RE = re.compile(r"[\w\u0900-\u097F\u0B00-\u0B7F]+", re.UNICODE)
DEFAULT_EMBED_DIM = 768
EMBEDDING_MODEL = "gemini-embedding-001"


def _l2_normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vector))
    if norm == 0.0:
        return vector
    return [round(v / norm, 6) for v in vector]


def build_mock_embedding(text: str, dim: int = 64) -> list[float]:
    """Deterministic ₹0 offline vector used strictly for unit tests and offline dev."""
    vec = [0.0] * dim
    tokens = [t.lower() for t in _WORD_RE.findall(text or "") if len(t) > 1]
    if not tokens:
        return vec

    features = list(tokens)
    for tok in tokens:
        if len(tok) >= 4:
            for idx in range(len(tok) - 2):
                features.append(tok[idx : idx + 3])

    for feat in features:
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=4).digest()
        bucket = int.from_bytes(digest, "big") % dim
        vec[bucket] += 1.0

    return _l2_normalize(vec)


def generate_embedding(
    text: str, *, task_type: str = "RETRIEVAL_DOCUMENT"
) -> tuple[list[float], str]:
    """
    Generate a normalized vector:
      - EMBEDDING_PROVIDER=gemini (+ GEMINI_API_KEY): 768-dim neural multilingual embedding
        using gemini-embedding-001 (Matryoshka truncated + L2-normalized).
      - EMBEDDING_PROVIDER=mock (default): deterministic 64-dim offline vector.
    """
    cleaned = (text or "").strip()
    if not cleaned:
        return [], "empty"

    provider = os.getenv("EMBEDDING_PROVIDER", "mock").strip().lower()
    api_key = os.getenv("GEMINI_API_KEY", "").strip()

    if provider == "gemini":
        if not api_key:
            raise ValueError(
                "GEMINI_API_KEY is required when EMBEDDING_PROVIDER=gemini. "
                "Add it to backend/.env or switch EMBEDDING_PROVIDER=mock."
            )
        dim = int(os.getenv("EMBEDDING_DIMENSION", str(DEFAULT_EMBED_DIM)))
        client = genai.Client(api_key=api_key)
        response = client.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=cleaned,
            config=types.EmbedContentConfig(
                output_dimensionality=dim,
                task_type=task_type,
            ),
        )
        raw_values = list(response.embeddings[0].values)
        return _l2_normalize(raw_values), EMBEDDING_MODEL

    return build_mock_embedding(cleaned), "mock"
import math
import re
from collections import Counter

from .embeddings import generate_embedding
from .models import KnowledgeChunk

_WORD_RE = re.compile(r"[\w\u0900-\u097F\u0B00-\u0B7F]+", re.UNICODE)

_FLAG_ALIASES = {
    "E_KYC_PENDING": ("e-kyc", "ekyc", "kyc", "ଇ-କେୱାଇସି", "केवाईसी"),
    "LAND_SEEDING_NO": ("land seeding", "land record", "ror", "patta", "ଜମି ସିଡିଂ", "ପଟ୍ଟା", "भूमि", "खसरा"),
    "NPCI_DBT_INACTIVE": ("npci", "dbt", "mapper", "aadhaar seeding", "ଏନପିସିଆଇ", "ଡିବିଟି", "एनपीसीआई", "डीबीटी"),
    "FTO_NOT_GENERATED": (
        "fto", "fund transfer order", "installment stopped", "money stop",
        "ଟଙ୍କା ବନ୍ଦ", "ଟଙ୍କା ମିଳିନି", "ଟଙ୍କା ଅଟକି",
        "पैसा बंद", "पैसा नहीं", "किस्त नहीं", "किस्त रुकी",
    ),
    "NAME_MISMATCH": ("name mismatch", "spelling", "mismatch", "ନାମ ଭୁଲ", "ନାମ ପାର୍ଥକ୍ୟ", "नाम गलत", "नाम मैच"),
}

_TROUBLESHOOTING_INTENT_KEYWORDS = (
    "stop", "stopped", "pending", "rejected", "failed", "blocked", "stuck",
    "not received", "did not receive", "didn't receive", "not generated",
    "inactive", "installment", "payment", "status", "mismatch",
    "ବନ୍ଦ", "ମିଳିନି", "ଅଟକି", "କିସ୍ତି",
    "बंद", "रुक", "अटक", "नहीं मिला", "नहीं आया", "नहीं आई", "किस्त", "गलत", "लंबित",
)


def tokenize(text: str) -> list[str]:
    return [tok.lower() for tok in _WORD_RE.findall(text or "") if len(tok) > 1]


def chunk_text(text: str, max_chars: int = 450, overlap: int = 60) -> list[str]:
    cleaned = " ".join((text or "").split())
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(start + max_chars, len(cleaned))
        if end < len(cleaned):
            space_idx = cleaned.rfind(" ", start, end)
            if space_idx > start + max_chars // 2:
                end = space_idx
        chunks.append(cleaned[start:end].strip())
        if end >= len(cleaned):
            break
        start = max(end - overlap, start + 1)
    return chunks


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def bm25_scores(query: str, documents: list[str], k1: float = 1.5, b: float = 0.75) -> list[float]:
    query_tokens = tokenize(query)
    if not query_tokens or not documents:
        return [0.0] * len(documents)

    tokenized_docs = [tokenize(doc) for doc in documents]
    num_docs = len(tokenized_docs)
    avg_dl = sum(len(doc) for doc in tokenized_docs) / max(num_docs, 1) or 1.0

    doc_freqs: Counter[str] = Counter()
    for tokens in tokenized_docs:
        for unique_tok in set(tokens):
            doc_freqs[unique_tok] += 1

    scores: list[float] = []
    for tokens in tokenized_docs:
        tf_counts = Counter(tokens)
        dl = len(tokens)
        score = 0.0
        for q_tok in query_tokens:
            tf = tf_counts.get(q_tok, 0)
            if tf == 0:
                continue
            df = doc_freqs.get(q_tok, 0)
            idf = math.log((num_docs - df + 0.5) / (df + 0.5) + 1.0)
            denom = tf + k1 * (1.0 - b + b * (dl / avg_dl))
            score += idf * ((tf * (k1 + 1.0)) / denom)
        scores.append(score)
    return scores


def reciprocal_rank_fusion(
    bm25_ranks: list[int],
    dense_ranks: list[int],
    rrf_k: int = 60,
) -> dict[int, float]:
    fused: dict[int, float] = {}
    for rank, doc_idx in enumerate(bm25_ranks, start=1):
        fused[doc_idx] = fused.get(doc_idx, 0.0) + (1.0 / (rrf_k + rank))
    for rank, doc_idx in enumerate(dense_ranks, start=1):
        fused[doc_idx] = fused.get(doc_idx, 0.0) + (1.0 / (rrf_k + rank))
    return fused


def hybrid_search_knowledge(query: str, top_k: int = 4, category: str | None = None) -> list[dict]:
    """Hybrid RAG search (BM25 + Dense Cosine + RRF) over verified KnowledgeChunk records."""
    qs = KnowledgeChunk.objects.filter(is_active=True).select_related("scheme")
    if category:
        qs = qs.filter(category=category)
    chunks = list(qs)
    if not chunks:
        return []

    texts = [
        f"{c.source_title} {c.status_flag} {c.content} {c.reason_od}".strip()
        for c in chunks
    ]
    lexical = bm25_scores(query, texts)
    query_vec, _ = generate_embedding(query, task_type="RETRIEVAL_QUERY")
    dense = [
        cosine_similarity(query_vec, c.embedding)
        if c.embedding and len(c.embedding) == len(query_vec)
        else 0.0
        for c in chunks
    ]

    bm25_order = sorted(
        (i for i in range(len(chunks)) if lexical[i] > 0),
        key=lambda i: lexical[i],
        reverse=True,
    )
    dense_order = sorted(
        (i for i in range(len(chunks)) if dense[i] > 0),
        key=lambda i: dense[i],
        reverse=True,
    )
    fused = reciprocal_rank_fusion(bm25_order, dense_order)

    best_indices = sorted(fused.keys(), key=lambda i: fused[i], reverse=True)[:top_k]
    results = []
    for idx in best_indices:
        chunk = chunks[idx]
        results.append(
            {
                "chunk_key": chunk.chunk_key,
                "category": chunk.category,
                "status_flag": chunk.status_flag,
                "scheme_slug": chunk.scheme.slug if chunk.scheme else None,
                "source_title": chunk.source_title,
                "content": chunk.content,
                "reason_od": chunk.reason_od,
                "where_to_visit": chunk.where_to_visit,
                "documents_to_carry": chunk.documents_to_carry,
                "official_source_url": chunk.official_source_url,
                "last_verified_at": (
                    chunk.last_verified_at.isoformat() if chunk.last_verified_at else None
                ),
                "embedding_model": chunk.embedding_model,
                "rrf_score": round(fused[idx], 5),
                "bm25_score": round(lexical[idx], 4),
                "dense_score": round(dense[idx], 4),
            }
        )
    return results


def detect_troubleshooting_flag(text: str) -> str | None:
    lowered = (text or "").lower()
    for flag, keywords in _FLAG_ALIASES.items():
        if any(kw in lowered for kw in keywords):
            return flag

    # Catch non-adjacent stoppage phrases across Odia, Hindi, and English
    # (e.g., "ମୋ ଟଙ୍କା କାହିଁକି ବନ୍ଦ ହେଲା?", "मेरा पैसा क्यों बंद हो गया?", "why did my money stop?")
    has_money_word = any(
        w in lowered
        for w in ("ଟଙ୍କା", "କିସ୍ତି", "पैसा", "पैसे", "किस्त", "money", "payment", "installment")
    )
    has_stop_word = any(
        w in lowered
        for w in (
            "ବନ୍ଦ", "ମିଳିନି", "ଅଟକି", "ଆସିନି",
            "बंद", "नहीं आया", "नहीं आई", "नहीं मिला", "रुक", "अटक",
            "stop", "stopped", "stuck", "not received", "didn't receive",
        )
    )
    if has_money_word and has_stop_word:
        return "FTO_NOT_GENERATED"
    return None


def decode_troubleshooting_issue(query_or_flag: str) -> dict | None:
    """Return a structured Fix-It Action Card grounded in verified KnowledgeChunk rows."""
    cleaned = (query_or_flag or "").strip()
    if not cleaned:
        return None

    normalized_flag = cleaned.upper().replace(" ", "_").replace("-", "_").replace(":", "")
    chunk = KnowledgeChunk.objects.filter(
        category=KnowledgeChunk.Category.TROUBLESHOOTING,
        status_flag=normalized_flag,
        is_active=True,
    ).first()

    if chunk is None:
        detected_flag = detect_troubleshooting_flag(cleaned)
        if detected_flag:
            chunk = KnowledgeChunk.objects.filter(
                category=KnowledgeChunk.Category.TROUBLESHOOTING,
                status_flag=detected_flag,
                is_active=True,
            ).first()

    if chunk is None:
        lowered = cleaned.lower()
        if not any(kw in lowered for kw in _TROUBLESHOOTING_INTENT_KEYWORDS):
            return None

        hits = hybrid_search_knowledge(
            cleaned,
            top_k=1,
            category=KnowledgeChunk.Category.TROUBLESHOOTING,
        )
        if not hits or (hits[0]["bm25_score"] <= 0 and hits[0]["dense_score"] < 0.60):
            return None
        top = hits[0]
        return {
            "flag": top["status_flag"],
            "title": top["source_title"],
            "reason": top["content"],
            "reason_od": top["reason_od"],
            "where_to_visit": top["where_to_visit"],
            "documents_to_carry": top["documents_to_carry"],
            "official_source_url": top["official_source_url"],
            "last_verified_at": top["last_verified_at"],
        }

    return {
        "flag": chunk.status_flag,
        "title": chunk.source_title,
        "reason": chunk.content,
        "reason_od": chunk.reason_od,
        "where_to_visit": chunk.where_to_visit,
        "documents_to_carry": chunk.documents_to_carry,
        "official_source_url": chunk.official_source_url,
        "last_verified_at": (
            chunk.last_verified_at.isoformat() if chunk.last_verified_at else None
        ),
    }
from django.core.management.base import BaseCommand

from apps.rag.embeddings import generate_embedding
from apps.rag.models import KnowledgeChunk
from apps.rag.services import bm25_scores, cosine_similarity, reciprocal_rank_fusion

# Labeled multilingual benchmark: (query, language, match_fn description, expected_scheme_slug_or_flag)
BENCHMARK_QUERIES = [
    ("How much annual cash benefit does PM-KISAN provide?", "en", "pm-kisan"),
    ("पीएम किसान योजना में साल में कितना पैसा मिलता है?", "hi", "pm-kisan"),
    ("PM-KISAN ଯୋଜନାରେ ବର୍ଷକୁ କେତେ ଟଙ୍କା ମିଳେ?", "od", "pm-kisan"),
    ("Odisha CM-KISAN eligibility for landless agricultural household", "en", "odisha-cm-kisan"),
    ("ओडिशा सीएम किसान योजना भूमिहीन परिवार लाभ", "hi", "odisha-cm-kisan"),
    ("ଓଡ଼ିଶା CM-KISAN ଭୂମିହୀନ ପରିବାର ପାଇଁ ସହାୟତା", "od", "odisha-cm-kisan"),
    ("PMFBY crop insurance coverage for paddy", "en", "pmfby"),
    ("फसल बीमा योजना में कौन पात्र है?", "hi", "pmfby"),
    ("ମୋର ଇ-କେୱାଇସି ବାକି ଅଛି", "od", "E_KYC_PENDING"),
    ("My NPCI DBT mapper is inactive", "en", "NPCI_DBT_INACTIVE"),
    ("जमीन रिकॉर्ड सीडिंग नहीं हुई है", "hi", "LAND_SEEDING_NO"),
    ("Name spelling mismatch between RoR and Aadhaar", "en", "NAME_MISMATCH"),
]


def _is_relevant(chunk: KnowledgeChunk, target: str) -> bool:
    if chunk.status_flag and chunk.status_flag == target:
        return True
    if chunk.scheme and chunk.scheme.slug == target:
        return True
    return False


def _score_rankings(chunks: list[KnowledgeChunk], order: list[int], target: str, k: int = 3):
    top_k = order[:k]
    for rank, idx in enumerate(top_k, start=1):
        if _is_relevant(chunks[idx], target):
            return 1.0, 1.0 / rank, rank
    return 0.0, 0.0, None


class Command(BaseCommand):
    help = "Evaluate BM25-only vs Dense-only vs Hybrid RRF using Recall@3 and MRR."

    def handle(self, *args, **options):
        chunks = list(KnowledgeChunk.objects.filter(is_active=True).select_related("scheme"))
        if not chunks:
            self.stdout.write(self.style.ERROR("No KnowledgeChunk rows found. Run seed_rag_knowledge first."))
            return

        documents = [
            f"{c.source_title} {c.status_flag} {c.content} {c.reason_od}".strip()
            for c in chunks
        ]
        metrics = {
            "bm25": {"hits": 0.0, "rr": 0.0},
            "dense": {"hits": 0.0, "rr": 0.0},
            "hybrid_rrf": {"hits": 0.0, "rr": 0.0},
        }
        embedding_model = chunks[0].embedding_model

        self.stdout.write(
            f"\nEvaluating {len(BENCHMARK_QUERIES)} queries over {len(chunks)} chunks "
            f"(index embedding_model={embedding_model})...\n"
        )
        self.stdout.write(f"{'LANG':<5} {'TARGET':<18} {'BM25':<6} {'DENSE':<6} {'RRF':<6} QUERY")
        self.stdout.write("-" * 92)

        for query, lang, target in BENCHMARK_QUERIES:
            lexical = bm25_scores(query, documents)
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
            rrf_order = sorted(fused.keys(), key=lambda i: fused[i], reverse=True)

            row_ranks = {}
            for name, order in (("bm25", bm25_order), ("dense", dense_order), ("hybrid_rrf", rrf_order)):
                hit, rr, rank = _score_rankings(chunks, order, target, k=3)
                metrics[name]["hits"] += hit
                metrics[name]["rr"] += rr
                row_ranks[name] = f"#{rank}" if rank else "MISS"

            self.stdout.write(
                f"{lang:<5} {target:<18} {row_ranks['bm25']:<6} {row_ranks['dense']:<6} {row_ranks['hybrid_rrf']:<6} {query[:42]}"
            )

        n = len(BENCHMARK_QUERIES)
        self.stdout.write("\n" + "=" * 54)
        self.stdout.write(f"{'RETRIEVER':<16} {'RECALL@3':<14} {'MRR@3':<10}")
        self.stdout.write("-" * 54)
        for name, label in (("bm25", "BM25 Only"), ("dense", "Dense Only"), ("hybrid_rrf", "Hybrid RRF")):
            recall = (metrics[name]["hits"] / n) * 100
            mrr = metrics[name]["rr"] / n
            self.stdout.write(f"{label:<16} {recall:>6.1f}%        {mrr:.3f}")
        self.stdout.write("=" * 54 + "\n")
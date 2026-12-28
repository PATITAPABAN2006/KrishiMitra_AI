from datetime import date

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.rag.embeddings import generate_embedding
from apps.rag.models import KnowledgeChunk
from apps.rag.services import chunk_text
from apps.schemes.models import Scheme, SchemeDocument

TROUBLESHOOTING_CARDS = [
    {
        "status_flag": "E_KYC_PENDING",
        "scheme_slug": "pm-kisan",
        "source_title": "e-KYC Pending / Not Completed",
        "content": (
            "PM-KISAN / CM-KISAN installments are paused when farmer e-KYC is pending on the "
            "official portal. Complete OTP-based e-KYC online or biometric e-KYC at a nearby "
            "Mo Seba Kendra / CSC."
        ),
        "reason_od": (
            "ଆପଣଙ୍କ e-KYC ସମ୍ପୂର୍ଣ୍ଣ ହୋଇନଥିବାରୁ କିସ୍ତି ଅଟକିଛି। ନିକଟସ୍ଥ ମୋ ସେବା କେନ୍ଦ୍ର / CSC "
            "କିମ୍ବା ଅଫିସିଆଲ୍ ପୋର୍ଟାଲରେ e-KYC ସମ୍ପୂର୍ଣ୍ଣ କରନ୍ତୁ।"
        ),
        "where_to_visit": "Mo Seba Kendra / CSC Center or Official Portal (pmkisan.gov.in / cmkisan.odisha.gov.in)",
        "documents_to_carry": [
            "Aadhaar Card (carry physically — never upload here)",
            "Aadhaar-linked Mobile Phone for official portal OTP only",
        ],
        "official_source_url": "https://pmkisan.gov.in",
    },
    {
        "status_flag": "LAND_SEEDING_NO",
        "scheme_slug": "pm-kisan",
        "source_title": "Land Seeding: NO / Land Record Pending",
        "content": (
            "PM-KISAN displays 'Land Seeding: NO' when land ownership records (RoR / Patta) "
            "are not yet verified or linked to your beneficiary profile. Submit your land "
            "record copy for official Tehsil / Block Agriculture verification."
        ),
        "reason_od": (
            "ଆପଣଙ୍କ ଜମି ରେକର୍ଡ (ପଟ୍ଟା / RoR) ପୋର୍ଟାଲରେ ଯାଞ୍ଚ ହୋଇନଥିବାରୁ 'Land Seeding: NO' ଦେଖାଉଛି। "
            "ତହସିଲ ଅଫିସ୍ କିମ୍ବା ବ୍ଲକ୍ କୃଷି ଅଫିସରେ ପଟ୍ଟା କପି ଯାଞ୍ଚ କରାନ୍ତୁ।"
        ),
        "where_to_visit": "Local Tehsil Office / Block Agriculture Office (BAO)",
        "documents_to_carry": [
            "Latest RoR / Patta Land Record Copy",
            "Farmer Registration / Beneficiary Status Printout",
            "Aadhaar Card (carry physically — never upload here)",
        ],
        "official_source_url": "https://pmkisan.gov.in",
    },
    {
        "status_flag": "NPCI_DBT_INACTIVE",
        "scheme_slug": "pm-kisan",
        "source_title": "NPCI DBT Mapper Inactive / Bank Not Seeded",
        "content": (
            "Direct Benefit Transfer (DBT) fails when your bank account is not mapped as active "
            "with NPCI / Aadhaar DBT. Visit your bank branch and request Aadhaar-NPCI DBT "
            "seeding (or check Post Office IPPB DBT option if advised)."
        ),
        "reason_od": (
            "ଆପଣଙ୍କ ବ୍ୟାଙ୍କ ଖାତାରେ NPCI DBT ମ୍ୟାପିଂ ସକ୍ରିୟ ନଥିବାରୁ ଟଙ୍କା ପଠାଯାଇପାରୁନାହିଁ। "
            "ନିଜ ବ୍ୟାଙ୍କ ଶାଖାରେ ଯାଇ NPCI DBT ଲିଙ୍କ୍ ସକ୍ରିୟ କରାନ୍ତୁ।"
        ),
        "where_to_visit": "Your Bank Branch (DBT / Aadhaar Seeding Desk)",
        "documents_to_carry": [
            "Bank Passbook (carry physically — never upload here)",
            "Aadhaar Card (carry physically — never upload here)",
            "NPCI / DBT Seeding Request Form (available at bank)",
        ],
        "official_source_url": "https://pmkisan.gov.in",
    },
    {
        "status_flag": "FTO_NOT_GENERATED",
        "scheme_slug": "pm-kisan",
        "source_title": "FTO Not Generated / Installment Pending",
        "content": (
            "FTO (Fund Transfer Order) stays 'NO' when e-KYC, Land Seeding, or Bank DBT checks "
            "are still pending or undergoing state verification. Check 'Know Your Status' on "
            "the official portal to see which exact prerequisite is marked NO."
        ),
        "reason_od": (
            "e-KYC, ଜମି ସିଡିଂ କିମ୍ବା ବ୍ୟାଙ୍କ DBT ଯାଞ୍ଚ ବାକି ଥିବାରୁ FTO (Fund Transfer Order) "
            "ତୟାରି ହୋଇନାହିଁ। ଅଫିସିଆଲ୍ ପୋର୍ଟାଲରେ ଆପଣଙ୍କ ସ୍ଥିତି ଦେଖି ବାକି କାମ ସାରନ୍ତୁ।"
        ),
        "where_to_visit": "Official Portal ('Know Your Status') / Block Agriculture Office / CSC",
        "documents_to_carry": [
            "Beneficiary Registration Number",
            "Portal Status Screenshot / Printout",
            "Aadhaar Card (carry physically — never upload here)",
        ],
        "official_source_url": "https://pmkisan.gov.in",
    },
    {
        "status_flag": "NAME_MISMATCH",
        "scheme_slug": "odisha-cm-kisan",
        "source_title": "Name Mismatch Between Records & Portal",
        "content": (
            "Spelling differences between your beneficiary profile, bank record, RoR/Patta, "
            "or Aadhaar record can delay approval or installment release. Correct the mismatch "
            "at the official portal, bank branch, or Mo Seba Kendra / CSC before submitting."
        ),
        "reason_od": (
            "ଆପଣଙ୍କ ପୋର୍ଟାଲ୍ ପ୍ରୋଫାଇଲ୍, ପଟ୍ଟା (RoR), ବ୍ୟାଙ୍କ ଖାତା କିମ୍ବା ଆଧାରରେ ନାମ ବନାନ "
            "ଅଲଗା ଥିବାରୁ ଆବେଦନ ଅଟକିପାରେ। ଆବେଦନ ପୂର୍ବରୁ ନାମ ଠିକ୍ କରନ୍ତୁ।"
        ),
        "where_to_visit": "Mo Seba Kendra / CSC / Bank Branch or Tehsil Office (where spelling differs)",
        "documents_to_carry": [
            "RoR / Patta Copy",
            "Bank Passbook (carry physically — never upload here)",
            "Aadhaar Card (carry physically — never upload here)",
        ],
        "official_source_url": "https://cmkisan.odisha.gov.in",
    },
]


class Command(BaseCommand):
    help = "Index PUBLISHED schemes, active documents, and verified troubleshooting cards for Hybrid RAG."

    @transaction.atomic
    def handle(self, *args, **options):
        created = 0
        updated = 0
        verified_today = date.today()
        used_model = "mock"

        schemes = Scheme.objects.filter(
            publication_status=Scheme.PublicationStatus.PUBLISHED
        )

        for scheme in schemes:
            sections = [
                ("description", "Overview", scheme.description),
                ("benefits", "Benefits", scheme.benefits),
                ("eligibility", "Eligibility Criteria", scheme.eligibility_criteria),
                ("documents", "Required Documents", scheme.required_documents),
                ("process", "Application Process", scheme.application_process),
            ]
            for sec_key, sec_label, raw_text in sections:
                for idx, piece in enumerate(chunk_text(raw_text)):
                    chunk_key = f"scheme:{scheme.slug}:{sec_key}:{idx}"
                    content = f"{scheme.name} — {sec_label}: {piece}"
                    vec, model_name = generate_embedding(content, task_type="RETRIEVAL_DOCUMENT")
                    used_model = model_name
                    _, was_created = KnowledgeChunk.objects.update_or_create(
                        chunk_key=chunk_key,
                        defaults={
                            "scheme": scheme,
                            "category": KnowledgeChunk.Category.SCHEME_INFO,
                            "status_flag": "",
                            "source_title": f"{scheme.short_name or scheme.name} ({sec_label})",
                            "language": "en",
                            "content": content,
                            "official_source_url": scheme.official_source_url,
                            "last_verified_at": scheme.last_verified_at or verified_today,
                            "embedding": vec,
                            "embedding_model": model_name,
                            "is_active": True,
                        },
                    )
                    if was_created:
                        created += 1
                    else:
                        updated += 1

            docs = SchemeDocument.objects.filter(scheme=scheme, is_active=True)
            for doc in docs:
                for idx, piece in enumerate(chunk_text(doc.extracted_text)):
                    chunk_key = f"doc:{doc.id}:{idx}"
                    vec, model_name = generate_embedding(
                        f"{doc.title} {piece}", task_type="RETRIEVAL_DOCUMENT"
                    )
                    used_model = model_name
                    _, was_created = KnowledgeChunk.objects.update_or_create(
                        chunk_key=chunk_key,
                        defaults={
                            "scheme": scheme,
                            "category": KnowledgeChunk.Category.SCHEME_INFO,
                            "status_flag": "",
                            "source_title": doc.title,
                            "language": doc.language,
                            "content": piece,
                            "official_source_url": doc.source_url or scheme.official_source_url,
                            "last_verified_at": doc.last_verified_at or scheme.last_verified_at or verified_today,
                            "embedding": vec,
                            "embedding_model": model_name,
                            "is_active": True,
                        },
                    )
                    if was_created:
                        created += 1
                    else:
                        updated += 1

        for card in TROUBLESHOOTING_CARDS:
            scheme = Scheme.objects.filter(slug=card["scheme_slug"]).first()
            chunk_key = f"troubleshoot:{card['status_flag'].lower()}"
            full_text = f"{card['source_title']} {card['status_flag']} {card['content']} {card['reason_od']}"
            vec, model_name = generate_embedding(full_text, task_type="RETRIEVAL_DOCUMENT")
            used_model = model_name
            _, was_created = KnowledgeChunk.objects.update_or_create(
                chunk_key=chunk_key,
                defaults={
                    "scheme": scheme,
                    "category": KnowledgeChunk.Category.TROUBLESHOOTING,
                    "status_flag": card["status_flag"],
                    "source_title": card["source_title"],
                    "language": "en",
                    "content": card["content"],
                    "reason_od": card["reason_od"],
                    "where_to_visit": card["where_to_visit"],
                    "documents_to_carry": card["documents_to_carry"],
                    "official_source_url": card["official_source_url"],
                    "last_verified_at": (
                        scheme.last_verified_at if scheme and scheme.last_verified_at else verified_today
                    ),
                    "embedding": vec,
                    "embedding_model": model_name,
                    "is_active": True,
                },
            )
            if was_created:
                created += 1
            else:
                updated += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"RAG knowledge indexed successfully (created={created}, updated={updated}, embedding_model={used_model})."
            )
        )
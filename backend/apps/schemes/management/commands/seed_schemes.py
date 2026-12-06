from datetime import date

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.schemes.models import Scheme, SchemeDocument

VERIFIED_DATE = date(2026, 12, 6)

INITIAL_SCHEMES = [
    {
        "slug": "pm-kisan",
        "name": "Pradhan Mantri Kisan Samman Nidhi (PM-KISAN)",
        "short_name": "PM-KISAN",
        "scheme_level": Scheme.SchemeLevel.CENTRAL,
        "state": "",
        "department": "Ministry of Agriculture & Farmers Welfare, Government of India",
        "description": (
            "Central Sector scheme providing direct annual income support to "
            "eligible landholding farmer families across India."
        ),
        "benefits": (
            "Rs. 6,000 per year transferred via Direct Benefit Transfer (DBT) "
            "in three equal four-monthly installments of Rs. 2,000 each into "
            "Aadhaar-linked bank accounts."
        ),
        "eligibility_criteria": (
            "Landholding farmer families (husband, wife, and minor children) "
            "owning cultivable agricultural land as per state/UT land records "
            "and fulfilling Indian citizenship criteria. Higher-income exclusion "
            "categories apply (including institutional landholders, constitutional "
            "post holders, serving/retired government officers excluding MTS/Group D, "
            "pensioners receiving Rs. 10,000+/month excluding MTS/Class IV, "
            "income tax payers, and registered professionals such as doctors, "
            "engineers, lawyers, CAs, and architects)."
        ),
        "required_documents": (
            "Aadhaar Card; Land ownership/holding records (Khata/Khasra/Patta/RoR); "
            "Aadhaar-seeded active bank account passbook; Mobile number for OTP & e-KYC."
        ),
        "application_process": (
            "Register online at pmkisan.gov.in under Farmers Corner -> New Farmer "
            "Registration, or apply via local CSC/state agriculture nodal offices. "
            "Complete mandatory e-KYC (OTP or biometric at CSC) to receive installments."
        ),
        "official_source_url": "https://pmkisan.gov.in",
        "effective_date": None,
        "last_verified_at": VERIFIED_DATE,
        "version": 1,
        "publication_status": Scheme.PublicationStatus.PUBLISHED,
        "documents": [
            {
                "title": "PM-KISAN Overview, Benefits & Exclusion Criteria",
                "document_type": SchemeDocument.DocumentType.GUIDELINE,
                "language": SchemeDocument.Language.ENGLISH,
                "source_url": "https://pmkisan.gov.in",
                "extracted_text": (
                    "PM-KISAN provides Rs. 6,000 annually in three Rs. 2,000 DBT "
                    "installments to eligible landholding farmer families. Mandatory "
                    "Aadhaar e-KYC and Aadhaar-seeded bank account are required. "
                    "Income tax payers, institutional landholders, government officers "
                    "(except MTS/Group D), pensioners >= Rs. 10,000/month (except MTS), "
                    "constitutional post holders, and registered professionals are excluded."
                ),
            },
            {
                "title": "PM-KISAN Registration Document Checklist",
                "document_type": SchemeDocument.DocumentType.CHECKLIST,
                "language": SchemeDocument.Language.ENGLISH,
                "source_url": "https://pmkisan.gov.in",
                "extracted_text": (
                    "Required documents: 1. Aadhaar Card; 2. Cultivable land ownership "
                    "record (RoR/Patta/Khata/Khasra); 3. Aadhaar-linked savings bank "
                    "account for DBT; 4. Mobile number for OTP and e-KYC."
                ),
            },
        ],
    },
    {
        "slug": "odisha-cm-kisan",
        "name": "Odisha CM-KISAN Yojana",
        "short_name": "CM-KISAN",
        "scheme_level": Scheme.SchemeLevel.STATE,
        "state": "Odisha",
        "department": "Department of Agriculture & Farmers' Empowerment, Government of Odisha",
        "description": (
            "State-level financial assistance and livelihood support scheme by the "
            "Government of Odisha for small and marginal farmers as well as "
            "landless agricultural households."
        ),
        "benefits": (
            "Small & Marginal Farmers: Rs. 4,000 per year in two equal installments "
            "of Rs. 2,000 (typically around Akshaya Tritiya and Nuakhai). "
            "Landless Agricultural Households (LAH): Rs. 12,500 livelihood support "
            "in installments for allied activities like poultry, dairy, goat-rearing, "
            "mushroom cultivation, or fisheries."
        ),
        "eligibility_criteria": (
            "Must be a permanent resident of Odisha with an Aadhaar-seeded bank "
            "account and completed Aadhaar e-KYC. Small & Marginal Farmers must "
            "own less than 2 hectares of agricultural land. Landless Agricultural "
            "Households must belong to rural landless families dependent on manual "
            "agricultural labour. AgriStack Farmer ID is required for fresh registrations."
        ),
        "required_documents": (
            "Aadhaar Card; AgriStack Farmer ID (for fresh registration); "
            "Aadhaar-seeded bank passbook; Ration Card; Land Records (RoR/Patta) "
            "for small/marginal farmers, or MGNREGA Job Card for landless households."
        ),
        "application_process": (
            "Apply online at cmkisan.odisha.gov.in using Farmer Registration with "
            "your AgriStack Farmer ID, or visit a Mo Seva Kendra / CSC. Helpline: "
            "Krushi Samrudhi Helpline 155333."
        ),
        "official_source_url": "https://cmkisan.odisha.gov.in",
        "effective_date": None,
        "last_verified_at": VERIFIED_DATE,
        "version": 1,
        "publication_status": Scheme.PublicationStatus.PUBLISHED,
        "documents": [
            {
                "title": "Odisha CM-KISAN Benefits & Eligibility Summary",
                "document_type": SchemeDocument.DocumentType.GUIDELINE,
                "language": SchemeDocument.Language.ENGLISH,
                "source_url": "https://cmkisan.odisha.gov.in",
                "extracted_text": (
                    "Odisha CM-KISAN supports permanent residents of Odisha: Small & "
                    "Marginal Farmers (< 2 hectares) receive Rs. 4,000/year in two "
                    "installments of Rs. 2,000; Landless Agricultural Households "
                    "receive Rs. 12,500 livelihood support. Requires Aadhaar e-KYC, "
                    "Aadhaar-seeded DBT bank account, and AgriStack Farmer ID for new applicants."
                ),
            },
            {
                "title": "Odisha CM-KISAN Document Checklist",
                "document_type": SchemeDocument.DocumentType.CHECKLIST,
                "language": SchemeDocument.Language.ENGLISH,
                "source_url": "https://cmkisan.odisha.gov.in",
                "extracted_text": (
                    "Required documents: Aadhaar Card, AgriStack Farmer ID (new applicants), "
                    "Aadhaar-seeded bank account passbook, Ration Card, RoR/Patta (for "
                    "farmers with land), or MGNREGA Job Card (for landless agricultural households)."
                ),
            },
        ],
    },
    {
        "slug": "pmfby",
        "name": "Pradhan Mantri Fasal Bima Yojana (PMFBY)",
        "short_name": "PMFBY",
        "scheme_level": Scheme.SchemeLevel.CENTRAL,
        "state": "",
        "department": "Ministry of Agriculture & Farmers Welfare, Government of India",
        "description": (
            "Flagship crop insurance scheme providing financial protection to farmers "
            "against crop loss or damage caused by unforeseen natural calamities, "
            "pests, or diseases."
        ),
        "benefits": (
            "Comprehensive risk coverage from pre-sowing to post-harvest losses "
            "with subsidized farmer premiums: 2% for Kharif food/oilseed crops, "
            "1.5% for Rabi food/oilseed crops, and 5% for annual commercial or "
            "horticultural crops. Claim payouts go via DBT to the farmer's bank account."
        ),
        "eligibility_criteria": (
            "All farmers growing notified crops in notified areas, including "
            "loanee farmers (with institutional crop loans/KCC, with opt-out option), "
            "non-loanee farmers (voluntary enrollment), and eligible tenant farmers "
            "or sharecroppers holding valid tenancy/crop-sharing documents."
        ),
        "required_documents": (
            "Aadhaar Card; Active bank passbook or cancelled cheque (with IFSC); "
            "Land records (RoR/LPC/Patta) for non-loanee farmers, or valid tenancy/"
            "lease agreement for sharecroppers; Sowing certificate/self-declaration "
            "where applicable; Mobile number linked with Aadhaar."
        ),
        "application_process": (
            "Enroll via Farmer Corner on pmfby.gov.in, or through a participating "
            "bank or Common Service Centre (CSC). Select state, district, season, "
            "and notified crop, upload required documents, pay the farmer premium "
            "share, and save the Application Reference Number."
        ),
        "official_source_url": "https://pmfby.gov.in",
        "effective_date": None,
        "last_verified_at": VERIFIED_DATE,
        "version": 1,
        "publication_status": Scheme.PublicationStatus.PUBLISHED,
        "documents": [
            {
                "title": "PMFBY Crop Insurance Coverage & Premium Rates",
                "document_type": SchemeDocument.DocumentType.GUIDELINE,
                "language": SchemeDocument.Language.ENGLISH,
                "source_url": "https://pmfby.gov.in",
                "extracted_text": (
                    "PMFBY covers notified crops in notified areas against natural "
                    "calamities, pests, and diseases. Maximum farmer premium shares: "
                    "2% Kharif, 1.5% Rabi, 5% commercial/horticultural crops. Available "
                    "to loanee, non-loanee, and eligible tenant/sharecropper farmers."
                ),
            },
            {
                "title": "PMFBY Enrollment Document Checklist",
                "document_type": SchemeDocument.DocumentType.CHECKLIST,
                "language": SchemeDocument.Language.ENGLISH,
                "source_url": "https://pmfby.gov.in",
                "extracted_text": (
                    "Required documents: Aadhaar Card, bank passbook/cancelled cheque, "
                    "RoR/Patta/LPC (or valid lease/tenancy agreement for sharecroppers), "
                    "sowing declaration/certificate if required, and Aadhaar-linked mobile."
                ),
            },
        ],
    },
]


class Command(BaseCommand):
    help = "Seed verified initial government schemes (PM-KISAN, Odisha CM-KISAN, PMFBY)."

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        approver = (
            User.objects.filter(role="ADMIN").order_by("id").first()
            or User.objects.filter(is_superuser=True).order_by("id").first()
        )
        now = timezone.now()

        created_count = 0
        updated_count = 0

        for item in INITIAL_SCHEMES:
            docs_data = item["documents"]
            defaults = {
                key: value
                for key, value in item.items()
                if key not in {"slug", "documents"}
            }
            defaults["approved_by"] = approver
            defaults["approved_at"] = now

            scheme, created = Scheme.objects.update_or_create(
                slug=item["slug"],
                defaults=defaults,
            )
            scheme.full_clean()
            scheme.save()

            if created:
                created_count += 1
            else:
                updated_count += 1

            for doc_data in docs_data:
                doc, _ = SchemeDocument.objects.update_or_create(
                    scheme=scheme,
                    title=doc_data["title"],
                    defaults={
                        "document_type": doc_data["document_type"],
                        "language": doc_data["language"],
                        "source_url": doc_data["source_url"],
                        "extracted_text": doc_data["extracted_text"],
                        "last_verified_at": VERIFIED_DATE,
                        "is_active": True,
                    },
                )
                doc.full_clean()
                doc.save()

        self.stdout.write(
            self.style.SUCCESS(
                f"Schemes seeded successfully (created={created_count}, updated={updated_count})."
            )
        )
from datetime import date

from django.core.management.base import BaseCommand

from apps.applications.models import ApplicationStep, ApplicationTemplate
from apps.schemes.models import Scheme

TEMPLATES = [
    {
        "scheme_slug": "pm-kisan",
        "title": "PM-KISAN Ready-to-Apply Prep Sheet",
        "summary": "Organize your non-PII farmer & land details before visiting pmkisan.gov.in or your nearest CSC.",
        "official_portal_url": "https://pmkisan.gov.in",
        "estimated_minutes": 5,
        "last_verified_at": date(2026, 12, 1),
        "steps": [
            {
                "step_number": 1,
                "title": "Farmer & Location Details",
                "title_od": "ଚାଷୀ ଏବଂ ଠିକଣା ତଥ୍ୟ",
                "title_hi": "किसान और पता विवरण",
                "instruction": "Enter your name exactly as printed on your land record (RoR / ପଟ୍ଟା) and Aadhaar card.",
                "field_schema": [
                    {"key": "full_name", "label": "Full Name (as on RoR)", "type": "text", "required": True, "prefill_from": "full_name"},
                    {"key": "state", "label": "State", "type": "text", "required": True, "prefill_from": "state"},
                    {"key": "district", "label": "District", "type": "text", "required": True, "prefill_from": "district"},
                    {"key": "block", "label": "Block / Sub-District", "type": "text", "required": True, "prefill_from": "block"},
                    {"key": "village", "label": "Village", "type": "text", "required": True, "prefill_from": "village"},
                ],
                "documents_to_carry": [],
            },
            {
                "step_number": 2,
                "title": "Land & Eligibility Self-Check",
                "title_od": "ଜମି ଏବଂ ଯୋଗ୍ୟତା ଯାଞ୍ଚ",
                "title_hi": "भूमि और पात्रता विवरण",
                "instruction": "Provide non-sensitive land summary fields for the CSC operator. Do NOT enter Aadhaar or bank numbers here.",
                "field_schema": [
                    {"key": "land_ownership", "label": "Land Ownership Type", "type": "text", "required": True, "prefill_from": "land_ownership"},
                    {"key": "land_area_acres", "label": "Cultivable Land (Acres)", "type": "text", "required": True, "prefill_from": "land_area_acres"},
                    {"key": "is_income_tax_payer", "label": "Income Tax Payer?", "type": "select", "required": True, "prefill_from": "is_income_tax_payer", "options": ["No", "Yes"]},
                    {"key": "khata_number_note", "label": "Khata / Plot Reference (Optional)", "type": "text", "required": False},
                ],
                "documents_to_carry": [],
            },
            {
                "step_number": 3,
                "title": "Physical Documents Checklist",
                "title_od": "ସାଙ୍ଗରେ ନେବାକୁ ଥିବା କାଗଜପତ୍ର",
                "title_hi": "साथ ले जाने वाले दस्तावेज़",
                "instruction": "Carry these originals physically to the CSC / Block Agriculture Office. Never upload or type sensitive numbers here.",
                "field_schema": [],
                "documents_to_carry": [
                    "Aadhaar Card (carry physically — never enter here)",
                    "Land Record / RoR / Patta Copy",
                    "Bank Passbook with NPCI DBT Active (carry physically)",
                    "Active Mobile Number for e-KYC OTP at portal",
                ],
            },
        ],
    },
    {
        "scheme_slug": "odisha-cm-kisan",
        "title": "Odisha CM-KISAN Ready-to-Apply Prep Sheet",
        "summary": "Prepare your Odisha CM-KISAN details and AgriStack/e-KYC checklist before applying on the official portal.",
        "official_portal_url": "https://cmkisan.odisha.gov.in",
        "estimated_minutes": 5,
        "last_verified_at": date(2026, 12, 1),
        "steps": [
            {
                "step_number": 1,
                "title": "Applicant & Odisha Location",
                "title_od": "ଆବେଦନକାରୀ ଏବଂ ଓଡ଼ିଶା ଠିକଣା",
                "title_hi": "आवेदक और ओडिशा पता",
                "instruction": "Ensure your name matches your land/family record to avoid verification mismatches.",
                "field_schema": [
                    {"key": "full_name", "label": "Full Name", "type": "text", "required": True, "prefill_from": "full_name"},
                    {"key": "state", "label": "State", "type": "text", "required": True, "prefill_from": "state"},
                    {"key": "district", "label": "District", "type": "text", "required": True, "prefill_from": "district"},
                    {"key": "block", "label": "Block", "type": "text", "required": True, "prefill_from": "block"},
                    {"key": "village", "label": "Village / GP", "type": "text", "required": True, "prefill_from": "village"},
                ],
                "documents_to_carry": [],
            },
            {
                "step_number": 2,
                "title": "Farmer Track & Crop Summary",
                "title_od": "ଚାଷୀ ଶ୍ରେଣୀ ଏବଂ ଫସଲ ତଥ୍ୟ",
                "title_hi": "किसान श्रेणी और फसल विवरण",
                "instruction": "Select your category (Small/Marginal Farmer or Landless Agricultural Household).",
                "field_schema": [
                    {"key": "land_ownership", "label": "Category / Ownership", "type": "text", "required": True, "prefill_from": "land_ownership"},
                    {"key": "land_area_acres", "label": "Land Area (Acres, 0 if landless)", "type": "text", "required": True, "prefill_from": "land_area_acres"},
                    {"key": "primary_crops", "label": "Primary Crops", "type": "text", "required": False, "prefill_from": "primary_crops"},
                ],
                "documents_to_carry": [],
            },
            {
                "step_number": 3,
                "title": "Physical Documents Checklist",
                "title_od": "ସାଙ୍ଗରେ ନେବାକୁ ଥିବା କାଗଜପତ୍ର",
                "title_hi": "साथ ले जाने वाले दस्तावेज़",
                "instruction": "Carry these documents physically to Mo Seba Kendra / Block Agriculture Office / official portal.",
                "field_schema": [],
                "documents_to_carry": [
                    "Aadhaar Card (carry physically — never enter here)",
                    "Land Record / RoR (or Landless Household Declaration)",
                    "Bank Passbook (NPCI DBT seeded, carry physically)",
                    "Passport-size Photograph (if applying offline)",
                ],
            },
        ],
    },
    {
        "scheme_slug": "pmfby",
        "title": "PMFBY Crop Insurance Prep Sheet",
        "summary": "Prepare crop, season, and land details before enrolling on pmfby.gov.in, your bank, or CSC.",
        "official_portal_url": "https://pmfby.gov.in",
        "estimated_minutes": 4,
        "last_verified_at": date(2026, 12, 1),
        "steps": [
            {
                "step_number": 1,
                "title": "Farmer & Location",
                "title_od": "ଚାଷୀ ଏବଂ ଠିକଣା",
                "title_hi": "किसान और पता",
                "instruction": "Enter your basic location so the operator can verify whether your crop is notified in your area.",
                "field_schema": [
                    {"key": "full_name", "label": "Full Name", "type": "text", "required": True, "prefill_from": "full_name"},
                    {"key": "state", "label": "State", "type": "text", "required": True, "prefill_from": "state"},
                    {"key": "district", "label": "District", "type": "text", "required": True, "prefill_from": "district"},
                    {"key": "block", "label": "Block", "type": "text", "required": True, "prefill_from": "block"},
                    {"key": "village", "label": "Village", "type": "text", "required": True, "prefill_from": "village"},
                ],
                "documents_to_carry": [],
            },
            {
                "step_number": 2,
                "title": "Insured Crop & Season",
                "title_od": "ଫସଲ ଏବଂ ଋତୁ ତଥ୍ୟ",
                "title_hi": "बीमित फसल और मौसम",
                "instruction": "Confirm notified crop name and season deadline on pmfby.gov.in before paying any premium.",
                "field_schema": [
                    {"key": "season", "label": "Crop Season", "type": "select", "required": True, "options": ["Kharif", "Rabi", "Commercial/Horticultural"]},
                    {"key": "primary_crops", "label": "Crop(s) to Insure", "type": "text", "required": True, "prefill_from": "primary_crops"},
                    {"key": "land_area_acres", "label": "Insured Area (Acres)", "type": "text", "required": True, "prefill_from": "land_area_acres"},
                    {"key": "land_ownership", "label": "Farmer Type", "type": "text", "required": True, "prefill_from": "land_ownership"},
                ],
                "documents_to_carry": [],
            },
            {
                "step_number": 3,
                "title": "Physical Documents Checklist",
                "title_od": "ସାଙ୍ଗରେ ନେବାକୁ ଥିବା କାଗଜପତ୍ର",
                "title_hi": "साथ ले जाने वाले दस्तावेज़",
                "instruction": "Carry these originals physically when enrolling via Bank, CSC, or official portal.",
                "field_schema": [],
                "documents_to_carry": [
                    "Aadhaar Card (carry physically — never enter here)",
                    "Land Record / RoR or Sharecropper/Tenant Agreement",
                    "Sowing Certificate (if required by state)",
                    "Bank Passbook (carry physically)",
                ],
            },
        ],
    },
]


class Command(BaseCommand):
    help = "Seed guided non-PII application templates and ordered steps for verified schemes."

    def handle(self, *args, **options):
        created_t = 0
        updated_t = 0
        step_count = 0

        for item in TEMPLATES:
            scheme = Scheme.objects.filter(slug=item["scheme_slug"]).first()
            if not scheme:
                self.stdout.write(
                    self.style.WARNING(f"Skipped '{item['scheme_slug']}' (scheme not seeded yet).")
                )
                continue

            template, was_created = ApplicationTemplate.objects.update_or_create(
                scheme=scheme,
                defaults={
                    "title": item["title"],
                    "summary": item["summary"],
                    "official_portal_url": item["official_portal_url"],
                    "estimated_minutes": item["estimated_minutes"],
                    "last_verified_at": item["last_verified_at"],
                    "is_active": True,
                },
            )
            if was_created:
                created_t += 1
            else:
                updated_t += 1

            for step_data in item["steps"]:
                ApplicationStep.objects.update_or_create(
                    template=template,
                    step_number=step_data["step_number"],
                    defaults={
                        "title": step_data["title"],
                        "title_od": step_data["title_od"],
                        "title_hi": step_data["title_hi"],
                        "instruction": step_data["instruction"],
                        "field_schema": step_data["field_schema"],
                        "documents_to_carry": step_data["documents_to_carry"],
                    },
                )
                step_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Application templates seeded (created={created_t}, updated={updated_t}, steps={step_count})."
            )
        )
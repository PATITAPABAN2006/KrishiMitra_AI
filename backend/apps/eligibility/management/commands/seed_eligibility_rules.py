from datetime import date

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.eligibility.models import SchemeEligibilityRule
from apps.schemes.models import Scheme

RULE_EFFECTIVE_DATE = date(2026, 12, 6)

RULES_BY_SCHEME_SLUG = {
    "pm-kisan": [
        {
            "rule_code": "pmkisan_indian_citizen",
            "title": "Indian Citizenship",
            "description": "Applicant must be an Indian citizen.",
            "rule_group": "",
            "field_name": "is_indian_citizen",
            "operator": SchemeEligibilityRule.Operator.IS_TRUE,
            "expected_value": True,
            "rule_category": SchemeEligibilityRule.RuleCategory.MANDATORY,
            "input_type": SchemeEligibilityRule.InputType.BOOLEAN,
            "question_prompt": "Are you an Indian citizen?",
            "pass_message": "Applicant confirmed Indian citizenship.",
            "fail_message": "PM-KISAN requires the applicant to be an Indian citizen.",
            "missing_message": "Please confirm whether you are an Indian citizen.",
            "display_order": 1,
        },
        {
            "rule_code": "pmkisan_land_ownership",
            "title": "Cultivable Landholder (Owner)",
            "description": "Farmer family must own cultivable agricultural land as per state records.",
            "rule_group": "",
            "field_name": "land_ownership",
            "operator": SchemeEligibilityRule.Operator.EQ,
            "expected_value": "OWNER",
            "rule_category": SchemeEligibilityRule.RuleCategory.MANDATORY,
            "input_type": SchemeEligibilityRule.InputType.CHOICE,
            "question_prompt": "What is your land ownership status?",
            "pass_message": "Applicant is a landholding owner.",
            "fail_message": "PM-KISAN applies to landholding owner families; tenant/landless cultivators are excluded.",
            "missing_message": "Please specify your land ownership type.",
            "display_order": 2,
        },
        {
            "rule_code": "pmkisan_positive_land",
            "title": "Cultivable Land Area > 0 Acres",
            "description": "Farmer family must hold cultivable agricultural land.",
            "rule_group": "",
            "field_name": "land_area_acres",
            "operator": SchemeEligibilityRule.Operator.GT,
            "expected_value": 0,
            "rule_category": SchemeEligibilityRule.RuleCategory.MANDATORY,
            "input_type": SchemeEligibilityRule.InputType.NUMBER,
            "question_prompt": "How many acres of cultivable land does your family own?",
            "pass_message": "Cultivable land area is greater than 0 acres.",
            "fail_message": "Cultivable land area must be greater than 0 acres for PM-KISAN.",
            "missing_message": "Please provide your cultivable land area in acres.",
            "display_order": 3,
        },
        {
            "rule_code": "pmkisan_not_tax_payer",
            "title": "Not an Income Tax Payer",
            "description": "Income tax payers from the last assessment year are excluded.",
            "rule_group": "",
            "field_name": "is_income_tax_payer",
            "operator": SchemeEligibilityRule.Operator.IS_FALSE,
            "expected_value": False,
            "rule_category": SchemeEligibilityRule.RuleCategory.MANDATORY,
            "input_type": SchemeEligibilityRule.InputType.BOOLEAN,
            "question_prompt": "Did anyone in your farmer family pay income tax in the last assessment year?",
            "pass_message": "No income tax payer exclusion triggered.",
            "fail_message": "Income tax payers are excluded from PM-KISAN.",
            "missing_message": "Please confirm income tax payer status.",
            "display_order": 4,
        },
        {
            "rule_code": "pmkisan_no_exclusion_category",
            "title": "Not in Higher-Income / Office Exclusion Categories",
            "description": (
                "Excludes constitutional post holders, govt officers (except MTS/Group D), "
                "pensioners >= Rs. 10,000/month (except MTS), and registered professionals."
            ),
            "rule_group": "",
            "field_name": "has_excluded_category",
            "operator": SchemeEligibilityRule.Operator.IS_FALSE,
            "expected_value": False,
            "rule_category": SchemeEligibilityRule.RuleCategory.MANDATORY,
            "input_type": SchemeEligibilityRule.InputType.BOOLEAN,
            "question_prompt": (
                "Does anyone in your family hold a govt officer post (excluding Group-D/MTS), "
                "constitutional post, monthly pension >= Rs. 10,000, or work as a registered doctor/engineer/lawyer/CA?"
            ),
            "pass_message": "No official or professional exclusion category applies.",
            "fail_message": "Family falls under PM-KISAN exclusion categories.",
            "missing_message": "Please confirm whether any PM-KISAN exclusion category applies.",
            "display_order": 5,
        },
        {
            "rule_code": "pmkisan_ekyc_land_verification",
            "title": "Aadhaar e-KYC & Land Record Verification",
            "description": "Requires state land record verification and Aadhaar e-KYC.",
            "rule_group": "",
            "field_name": "has_aadhaar_ekyc_and_land_records",
            "operator": SchemeEligibilityRule.Operator.IS_TRUE,
            "expected_value": True,
            "rule_category": SchemeEligibilityRule.RuleCategory.VERIFICATION,
            "input_type": SchemeEligibilityRule.InputType.BOOLEAN,
            "question_prompt": "Do you have Aadhaar e-KYC and state-verified land ownership records (RoR/Patta)?",
            "pass_message": "Aadhaar e-KYC and land records confirmed.",
            "fail_message": "Aadhaar e-KYC and valid land ownership records are required for PM-KISAN.",
            "missing_message": "Official verification of Aadhaar e-KYC and land records is required.",
            "display_order": 6,
        },
    ],
    "odisha-cm-kisan": [
        {
            "rule_code": "cmkisan_odisha_resident",
            "title": "Odisha Resident",
            "description": "Applicant must belong to Odisha.",
            "rule_group": "",
            "field_name": "state",
            "operator": SchemeEligibilityRule.Operator.EQ,
            "expected_value": "Odisha",
            "rule_category": SchemeEligibilityRule.RuleCategory.MANDATORY,
            "input_type": SchemeEligibilityRule.InputType.TEXT,
            "question_prompt": "Which state do you reside in?",
            "pass_message": "Applicant is a resident of Odisha.",
            "fail_message": "Odisha CM-KISAN is only for residents of Odisha.",
            "missing_message": "Please confirm your state of residence.",
            "display_order": 1,
        },
        {
            "rule_code": "cmkisan_smf_owner",
            "title": "Small/Marginal Track: Land Owner",
            "description": "Applies to farmers owning agricultural land.",
            "rule_group": "small_marginal_farmer",
            "field_name": "land_ownership",
            "operator": SchemeEligibilityRule.Operator.EQ,
            "expected_value": "OWNER",
            "rule_category": SchemeEligibilityRule.RuleCategory.MANDATORY,
            "input_type": SchemeEligibilityRule.InputType.CHOICE,
            "question_prompt": "What is your land ownership status?",
            "pass_message": "Matches Small/Marginal Farmer land ownership.",
            "fail_message": "Small/Marginal Farmer track requires land ownership.",
            "missing_message": "Please specify your land ownership type.",
            "display_order": 2,
        },
        {
            "rule_code": "cmkisan_smf_positive_land",
            "title": "Small/Marginal Track: Land > 0 Acres",
            "description": "Small/marginal farmers must hold more than 0 acres.",
            "rule_group": "small_marginal_farmer",
            "field_name": "land_area_acres",
            "operator": SchemeEligibilityRule.Operator.GT,
            "expected_value": 0,
            "rule_category": SchemeEligibilityRule.RuleCategory.MANDATORY,
            "input_type": SchemeEligibilityRule.InputType.NUMBER,
            "question_prompt": "How many acres of agricultural land do you own?",
            "pass_message": "Land area is greater than 0 acres.",
            "fail_message": "Small/Marginal Farmer track requires land area > 0 acres.",
            "missing_message": "Please provide your land area in acres.",
            "display_order": 3,
        },
        {
            "rule_code": "cmkisan_smf_under_2_hectares",
            "title": "Small/Marginal Track: Under 2 Hectares (< 4.94 Acres)",
            "description": "Odisha CM-KISAN Small/Marginal Farmers must own less than 2 hectares (~4.94 acres).",
            "rule_group": "small_marginal_farmer",
            "field_name": "land_area_acres",
            "operator": SchemeEligibilityRule.Operator.LT,
            "expected_value": 4.94,
            "rule_category": SchemeEligibilityRule.RuleCategory.MANDATORY,
            "input_type": SchemeEligibilityRule.InputType.NUMBER,
            "question_prompt": "How many acres of agricultural land do you own?",
            "pass_message": "Landholding is under 2 hectares (< 4.94 acres).",
            "fail_message": "Landholding exceeds the 2-hectare (~4.94 acre) small & marginal farmer limit.",
            "missing_message": "Please provide your land area in acres.",
            "display_order": 4,
        },
        {
            "rule_code": "cmkisan_lah_ownership",
            "title": "Landless Track: Landless Household",
            "description": "Alternative track for landless agricultural households.",
            "rule_group": "landless_agricultural_household",
            "field_name": "land_ownership",
            "operator": SchemeEligibilityRule.Operator.EQ,
            "expected_value": "LANDLESS",
            "rule_category": SchemeEligibilityRule.RuleCategory.MANDATORY,
            "input_type": SchemeEligibilityRule.InputType.CHOICE,
            "question_prompt": "What is your land ownership status?",
            "pass_message": "Matches Landless Agricultural Household status.",
            "fail_message": "Landless track requires LANDLESS status.",
            "missing_message": "Please specify your land ownership type.",
            "display_order": 5,
        },
        {
            "rule_code": "cmkisan_lah_manual_labor",
            "title": "Landless Track: Dependent on Manual Agricultural Labour",
            "description": "Household must depend on manual agricultural labour.",
            "rule_group": "landless_agricultural_household",
            "field_name": "depends_on_manual_agri_labor",
            "operator": SchemeEligibilityRule.Operator.IS_TRUE,
            "expected_value": True,
            "rule_category": SchemeEligibilityRule.RuleCategory.MANDATORY,
            "input_type": SchemeEligibilityRule.InputType.BOOLEAN,
            "question_prompt": "Does your rural household depend primarily on manual agricultural labour?",
            "pass_message": "Confirmed dependence on manual agricultural labour.",
            "fail_message": "Landless CM-KISAN track requires dependence on manual agricultural labour.",
            "missing_message": "Please confirm if your household depends on manual agricultural labour.",
            "display_order": 6,
        },
        {
            "rule_code": "cmkisan_agristack_ekyc",
            "title": "AgriStack Farmer ID & Aadhaar DBT Verification",
            "description": "Fresh registration requires AgriStack Farmer ID, e-KYC, and Aadhaar-seeded DBT bank account.",
            "rule_group": "",
            "field_name": "has_agristack_and_ekyc",
            "operator": SchemeEligibilityRule.Operator.IS_TRUE,
            "expected_value": True,
            "rule_category": SchemeEligibilityRule.RuleCategory.VERIFICATION,
            "input_type": SchemeEligibilityRule.InputType.BOOLEAN,
            "question_prompt": "Do you have an AgriStack Farmer ID, Aadhaar e-KYC, and an Aadhaar-seeded bank account?",
            "pass_message": "AgriStack ID and Aadhaar DBT readiness confirmed.",
            "fail_message": "AgriStack Farmer ID, e-KYC, and Aadhaar-seeded DBT account are required.",
            "missing_message": "Official verification of AgriStack Farmer ID and Aadhaar e-KYC is required.",
            "display_order": 7,
        },
    ],
    "pmfby": [
        {
            "rule_code": "pmfby_cultivator_status",
            "title": "Cultivator Status (Owner / Tenant / Sharecropper)",
            "description": "Covers loanee/non-loanee owner farmers and eligible tenant/sharecropper farmers.",
            "rule_group": "",
            "field_name": "land_ownership",
            "operator": SchemeEligibilityRule.Operator.IN,
            "expected_value": ["OWNER", "TENANT", "SHARECROPPER"],
            "rule_category": SchemeEligibilityRule.RuleCategory.MANDATORY,
            "input_type": SchemeEligibilityRule.InputType.CHOICE,
            "question_prompt": "What is your cultivation / landholding status?",
            "pass_message": "Cultivation status qualifies for PMFBY crop insurance.",
            "fail_message": "PMFBY requires active cultivation as an owner, tenant, or sharecropper.",
            "missing_message": "Please select your cultivation / land ownership status.",
            "display_order": 1,
        },
        {
            "rule_code": "pmfby_positive_land",
            "title": "Cultivated Land Area > 0 Acres",
            "description": "Insured plot area must be greater than 0 acres.",
            "rule_group": "",
            "field_name": "land_area_acres",
            "operator": SchemeEligibilityRule.Operator.GT,
            "expected_value": 0,
            "rule_category": SchemeEligibilityRule.RuleCategory.MANDATORY,
            "input_type": SchemeEligibilityRule.InputType.NUMBER,
            "question_prompt": "How many acres of crop area are you cultivating for insurance?",
            "pass_message": "Cultivated land area is greater than 0 acres.",
            "fail_message": "Cultivated land area must be greater than 0 acres to insure a crop.",
            "missing_message": "Please enter your cultivated land area in acres.",
            "display_order": 2,
        },
        {
            "rule_code": "pmfby_crops_listed",
            "title": "Cultivated Crop(s) Specified",
            "description": "Farmer must specify crops grown for seasonal insurance coverage.",
            "rule_group": "",
            "field_name": "primary_crops",
            "operator": SchemeEligibilityRule.Operator.NON_EMPTY,
            "expected_value": None,
            "rule_category": SchemeEligibilityRule.RuleCategory.MANDATORY,
            "input_type": SchemeEligibilityRule.InputType.LIST,
            "question_prompt": "Which crop(s) are you growing this season?",
            "pass_message": "Cultivated crop(s) provided.",
            "fail_message": "At least one crop must be listed for crop insurance.",
            "missing_message": "Please list the crop(s) you are cultivating.",
            "display_order": 3,
        },
        {
            "rule_code": "pmfby_notified_crop_area",
            "title": "Notified Crop & Notified Area Confirmation",
            "description": "Crop and area must be notified for the current season on pmfby.gov.in (and valid tenancy proof if sharecropper).",
            "rule_group": "",
            "field_name": "is_notified_crop_and_area",
            "operator": SchemeEligibilityRule.Operator.IS_TRUE,
            "expected_value": True,
            "rule_category": SchemeEligibilityRule.RuleCategory.VERIFICATION,
            "input_type": SchemeEligibilityRule.InputType.BOOLEAN,
            "question_prompt": "Have you confirmed on pmfby.gov.in that your crop is notified in your area for this season?",
            "pass_message": "Notified crop and area confirmed.",
            "fail_message": "Only crops notified for your area in the active season are eligible under PMFBY.",
            "missing_message": "Please verify on pmfby.gov.in whether your crop and block are notified this season.",
            "display_order": 4,
        },
    ],
}


class Command(BaseCommand):
    help = "Seed verified v1 eligibility rules for PM-KISAN, Odisha CM-KISAN, and PMFBY."

    @transaction.atomic
    def handle(self, *args, **options):
        created_count = 0
        updated_count = 0

        for slug, rules in RULES_BY_SCHEME_SLUG.items():
            scheme = Scheme.objects.filter(slug=slug).first()
            if scheme is None:
                raise CommandError(
                    f"Scheme '{slug}' not found. Run 'python manage.py seed_schemes' first."
                )

            for rule_data in rules:
                _, created = SchemeEligibilityRule.objects.update_or_create(
                    scheme=scheme,
                    rule_code=rule_data["rule_code"],
                    rule_version=1,
                    defaults={
                        "title": rule_data["title"],
                        "description": rule_data["description"],
                        "rule_group": rule_data["rule_group"],
                        "field_name": rule_data["field_name"],
                        "operator": rule_data["operator"],
                        "expected_value": rule_data["expected_value"],
                        "rule_category": rule_data["rule_category"],
                        "input_type": rule_data["input_type"],
                        "question_prompt": rule_data["question_prompt"],
                        "pass_message": rule_data["pass_message"],
                        "fail_message": rule_data["fail_message"],
                        "missing_message": rule_data["missing_message"],
                        "effective_from": RULE_EFFECTIVE_DATE,
                        "display_order": rule_data["display_order"],
                        "is_active": True,
                    },
                )
                if created:
                    created_count += 1
                else:
                    updated_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Eligibility rules seeded successfully (created={created_count}, updated={updated_count})."
            )
        )
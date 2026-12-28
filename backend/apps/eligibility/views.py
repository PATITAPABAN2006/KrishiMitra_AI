from django.db.models import Max
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsFarmerRole
from apps.farmers.models import FarmerProfile
from apps.schemes.models import Scheme
from .models import EligibilityAssessment, SchemeEligibilityRule
from .serializers import EligibilityAssessmentSerializer, EligibilityCheckSerializer
from .services import _to_json_safe, build_applicant_context, evaluate_scheme_eligibility
from .benefit_maximizer import calculate_benefit_maximization

FIELD_CHOICES = {
    "land_ownership": [choice[0] for choice in FarmerProfile.OWNERSHIP_CHOICES],
}


class SchemeEligibilityQuestionsView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsFarmerRole]

    def get(self, request, slug):
        scheme = get_object_or_404(
            Scheme,
            slug=slug,
            publication_status=Scheme.PublicationStatus.PUBLISHED,
        )
        farmer_profile = FarmerProfile.objects.filter(user=request.user).first()
        profile_context = build_applicant_context(farmer_profile=farmer_profile)

        active_rules = SchemeEligibilityRule.objects.filter(
            scheme=scheme, is_active=True
        )
        latest_version = active_rules.aggregate(max_v=Max("rule_version"))["max_v"]

        questions = []
        seen_fields = set()

        if latest_version:
            rules = active_rules.filter(rule_version=latest_version).order_by(
                "display_order", "id"
            )
            for rule in rules:
                if rule.field_name in seen_fields:
                    continue
                seen_fields.add(rule.field_name)

                current_val = profile_context.get(rule.field_name)
                has_profile_value = rule.field_name in profile_context and current_val not in (
                    None,
                    "",
                    [],
                )

                questions.append(
                    {
                        "field_name": rule.field_name,
                        "title": rule.title,
                        "question_prompt": rule.question_prompt or rule.title,
                        "input_type": rule.input_type,
                        "rule_category": rule.rule_category,
                        "choices": FIELD_CHOICES.get(rule.field_name, []),
                        "current_value": _to_json_safe(current_val)
                        if has_profile_value
                        else None,
                        "from_profile": has_profile_value,
                    }
                )

        return Response(
            {
                "scheme_slug": scheme.slug,
                "scheme_name": scheme.name,
                "rule_version": latest_version or 0,
                "questions": questions,
            }
        )


class EligibilityCheckView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsFarmerRole]

    def post(self, request):
        serializer = EligibilityCheckSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        scheme = get_object_or_404(
            Scheme,
            slug=serializer.validated_data["scheme_slug"],
            publication_status=Scheme.PublicationStatus.PUBLISHED,
        )
        farmer_profile = FarmerProfile.objects.filter(user=request.user).first()
        answers = serializer.validated_data.get("answers", {})

        assessment, _ = evaluate_scheme_eligibility(
            scheme=scheme,
            user=request.user,
            farmer_profile=farmer_profile,
            answers=answers,
            persist=True,
        )

        output_serializer = EligibilityAssessmentSerializer(assessment)
        return Response(output_serializer.data, status=status.HTTP_201_CREATED)


class EligibilityHistoryView(generics.ListAPIView):
    serializer_class = EligibilityAssessmentSerializer
    permission_classes = [permissions.IsAuthenticated, IsFarmerRole]

    def get_queryset(self):
        queryset = EligibilityAssessment.objects.filter(
            user=self.request.user
        ).select_related("scheme")

        scheme_slug = self.request.query_params.get("scheme", "").strip()
        if scheme_slug:
            queryset = queryset.filter(scheme__slug=scheme_slug)

        return queryset

class BenefitMaximizerView(APIView):
    """POST /api/v1/eligibility/maximize/ — Evaluate all published schemes in one pass."""

    permission_classes = [permissions.IsAuthenticated, IsFarmerRole]

    def post(self, request):
        answers = request.data.get("answers", {})
        if not isinstance(answers, dict):
            return Response(
                {"detail": "'answers' must be a JSON object."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        farmer_profile = FarmerProfile.objects.filter(user=request.user).first()
        summary = calculate_benefit_maximization(
            user=request.user,
            farmer_profile=farmer_profile,
            answers=answers,
        )
        return Response(summary, status=status.HTTP_200_OK)
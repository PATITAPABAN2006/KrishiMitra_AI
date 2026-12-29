import os

from django.http import HttpResponse
from .pdf_service import build_ready_to_apply_pdf
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from apps.schemes.models import Scheme
from rest_framework.parsers import FormParser, MultiPartParser
from integrations.vision import VisionProviderError
from .ror_auditor import RoRValidationError, audit_ror_image_in_ram

from .models import ApplicationDraft, ApplicationTemplate
from .serializers import (
    ApplicationDraftSerializer,
    ApplicationTemplateSerializer,
    CreateDraftSerializer,
    UpdateDraftSerializer,
)
from .services import (
    ApplicationPIIBlockedError,
    QuickFillExpiredError,
    QuickFillInvalidError,
    create_application_draft,
    create_quick_fill_token,
    resolve_quick_fill_payload,
    revoke_quick_fill_tokens,
    update_application_draft,
)


class QuickFillThrottle(AnonRateThrottle):
    rate = "30/hour"


class ApplicationTemplateListView(APIView):
    """GET /api/v1/applications/templates/"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        templates = ApplicationTemplate.objects.filter(is_active=True).select_related("scheme").prefetch_related("steps")
        return Response(ApplicationTemplateSerializer(templates, many=True).data)


class ApplicationDraftListCreateView(APIView):
    """GET/POST /api/v1/applications/drafts/"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        drafts = (
            ApplicationDraft.objects.filter(user=request.user)
            .select_related("scheme", "template")
            .prefetch_related("template__steps")
        )
        return Response(ApplicationDraftSerializer(drafts, many=True).data)

    def post(self, request):
        serializer = CreateDraftSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        slug = serializer.validated_data["scheme_slug"]

        if not Scheme.objects.filter(slug=slug).exists():
            return Response({"detail": "Scheme not found."}, status=status.HTTP_404_NOT_FOUND)
        if not ApplicationTemplate.objects.filter(scheme__slug=slug, is_active=True).exists():
            return Response(
                {"detail": "No guided application template is available for this scheme yet."},
                status=status.HTTP_404_NOT_FOUND,
            )

        draft = create_application_draft(user=request.user, scheme_slug=slug)
        return Response(ApplicationDraftSerializer(draft).data, status=status.HTTP_201_CREATED)


class ApplicationDraftDetailView(APIView):
    """GET/PATCH/DELETE /api/v1/applications/drafts/<uuid>/"""

    permission_classes = [IsAuthenticated]

    def _get_draft(self, request, draft_id):
        return get_object_or_404(
            ApplicationDraft.objects.select_related("scheme", "template").prefetch_related("template__steps"),
            id=draft_id,
            user=request.user,
        )

    def get(self, request, draft_id):
        return Response(ApplicationDraftSerializer(self._get_draft(request, draft_id)).data)

    def patch(self, request, draft_id):
        draft = self._get_draft(request, draft_id)
        serializer = UpdateDraftSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            draft = update_application_draft(draft=draft, **serializer.validated_data)
        except ApplicationPIIBlockedError as exc:
            return Response(
                {
                    "detail": exc.message,
                    "field": exc.field_key,
                    "pii_types": exc.pii_types,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(ApplicationDraftSerializer(draft).data)

    def delete(self, request, draft_id):
        draft = self._get_draft(request, draft_id)
        draft.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class QuickFillTokenManageView(APIView):
    """POST/DELETE /api/v1/applications/drafts/<uuid>/quick-fill-token/"""

    permission_classes = [IsAuthenticated]

    def post(self, request, draft_id):
        draft = get_object_or_404(ApplicationDraft, id=draft_id, user=request.user)
        token_obj, raw_token = create_quick_fill_token(draft)
        return Response(
            {
                "token": raw_token,
                "quick_fill_path": f"/quick-fill/{raw_token}",
                "api_path": f"/api/v1/applications/quick-fill/{raw_token}/",
                "expires_at": token_obj.expires_at.isoformat(),
                "zero_pii_notice": (
                    "This 24-hour link contains only non-PII copy-ready fields. "
                    "You can revoke it at any time from your draft."
                ),
            },
            status=status.HTTP_201_CREATED,
        )

    def delete(self, request, draft_id):
        draft = get_object_or_404(ApplicationDraft, id=draft_id, user=request.user)
        revoked = revoke_quick_fill_tokens(draft)
        return Response({"revoked_count": revoked})


class PublicQuickFillView(APIView):
    """GET /api/v1/applications/quick-fill/<raw_token>/ — Read-only 24h CSC Copy Sheet."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [QuickFillThrottle]

    def get(self, request, raw_token):
        try:
            payload = resolve_quick_fill_payload(raw_token)
        except QuickFillInvalidError as exc:
            resp = Response({"detail": str(exc)}, status=status.HTTP_404_NOT_FOUND)
        except QuickFillExpiredError as exc:
            resp = Response({"detail": str(exc)}, status=status.HTTP_410_GONE)
        else:
            resp = Response(payload, status=status.HTTP_200_OK)

        resp["Cache-Control"] = "no-store, private"
        resp["X-Robots-Tag"] = "noindex, nofollow"
        return resp

class ApplicationDraftPdfView(APIView):
    """GET /api/v1/applications/drafts/<uuid>/pdf/ — 1-page Ready-to-Apply PDF + Vector QR."""

    permission_classes = [IsAuthenticated]

    def get(self, request, draft_id):
        draft = get_object_or_404(
            ApplicationDraft.objects.select_related("scheme", "template").prefetch_related("template__steps"),
            id=draft_id,
            user=request.user,
        )
        token_obj, raw_token = create_quick_fill_token(draft)
        frontend_base = os.getenv("FRONTEND_BASE_URL", "http://localhost:5173").rstrip("/")
        quick_fill_url = f"{frontend_base}/quick-fill/{raw_token}"

        pdf_bytes = build_ready_to_apply_pdf(
            draft=draft,
            quick_fill_url=quick_fill_url,
            expires_at_iso=token_obj.expires_at.isoformat(),
        )
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="krishimitra-{draft.scheme.slug}-prep-sheet.pdf"'
        response["Cache-Control"] = "no-store, private"
        response["X-Quick-Fill-Expires-At"] = token_obj.expires_at.isoformat()
        return response

class RoRAuditView(APIView):
    """POST /api/v1/applications/audit-ror/ — Zero-storage in-RAM RoR/Patta spelling auditor."""

    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        image_file = request.FILES.get("document")
        expected_name = str(request.data.get("expected_name", "")).strip()

        try:
            result = audit_ror_image_in_ram(
                user=request.user,
                uploaded_file=image_file,
                expected_name=expected_name,
            )
        except RoRValidationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except VisionProviderError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        resp = Response(result, status=status.HTTP_200_OK)
        resp["Cache-Control"] = "no-store, private"
        return resp
from django.urls import path

from .views import (
    ApplicationDraftDetailView,
    ApplicationDraftListCreateView,
    ApplicationDraftPdfView,
    ApplicationTemplateListView,
    PublicQuickFillView,
    QuickFillTokenManageView,
    RoRAuditView,
)

urlpatterns = [
    path("templates/", ApplicationTemplateListView.as_view(), name="application-templates"),
    path("drafts/", ApplicationDraftListCreateView.as_view(), name="application-drafts"),
    path("drafts/<uuid:draft_id>/", ApplicationDraftDetailView.as_view(), name="application-draft-detail"),
    path(
        "drafts/<uuid:draft_id>/quick-fill-token/",
        QuickFillTokenManageView.as_view(),
        name="application-quick-fill-token",
    ),
    path(
        "quick-fill/<str:raw_token>/",
        PublicQuickFillView.as_view(),
        name="public-quick-fill",
    ),
    path(
        "drafts/<uuid:draft_id>/pdf/",
        ApplicationDraftPdfView.as_view(),
        name="application-draft-pdf",
    ),
    path("audit-ror/", RoRAuditView.as_view(), name="application-audit-ror"),
]
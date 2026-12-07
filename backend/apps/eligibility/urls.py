from django.urls import path

from .views import (
    EligibilityCheckView,
    EligibilityHistoryView,
    SchemeEligibilityQuestionsView,
)

urlpatterns = [
    path(
        "schemes/<slug:slug>/questions/",
        SchemeEligibilityQuestionsView.as_view(),
        name="eligibility-questions",
    ),
    path("check/", EligibilityCheckView.as_view(), name="eligibility-check"),
    path("history/", EligibilityHistoryView.as_view(), name="eligibility-history"),
]
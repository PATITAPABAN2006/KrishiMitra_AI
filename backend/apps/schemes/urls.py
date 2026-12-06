from django.urls import path

from .views import SchemeDetailView, SchemeListView

urlpatterns = [
    path("", SchemeListView.as_view(), name="scheme-list"),
    path("<slug:slug>/", SchemeDetailView.as_view(), name="scheme-detail"),
]
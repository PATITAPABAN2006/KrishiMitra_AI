from django.db.models import Prefetch, Q
from rest_framework import generics, permissions

from .models import Scheme, SchemeDocument
from .serializers import SchemeDetailSerializer, SchemeListSerializer


class SchemeListView(generics.ListAPIView):
    serializer_class = SchemeListSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        queryset = Scheme.objects.filter(
            publication_status=Scheme.PublicationStatus.PUBLISHED
        )

        search = self.request.query_params.get("search", "").strip()
        level = self.request.query_params.get("level", "").strip()
        state = self.request.query_params.get("state", "").strip()

        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(short_name__icontains=search)
                | Q(description__icontains=search)
                | Q(benefits__icontains=search)
                | Q(eligibility_criteria__icontains=search)
                | Q(department__icontains=search)
                | Q(state__icontains=search)
            )
        if level:
            queryset = queryset.filter(scheme_level__iexact=level)
        if state:
            queryset = queryset.filter(state__iexact=state)

        return queryset


class SchemeDetailView(generics.RetrieveAPIView):
    serializer_class = SchemeDetailSerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = "slug"

    def get_queryset(self):
        active_documents = SchemeDocument.objects.filter(is_active=True)
        return Scheme.objects.filter(
            publication_status=Scheme.PublicationStatus.PUBLISHED
        ).prefetch_related(Prefetch("documents", queryset=active_documents))
from rest_framework import serializers

from .models import Scheme, SchemeDocument


class SchemeDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = SchemeDocument
        fields = (
            "id",
            "title",
            "document_type",
            "language",
            "source_url",
            "extracted_text",
            "last_verified_at",
        )


class SchemeListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Scheme
        fields = (
            "id",
            "name",
            "slug",
            "short_name",
            "scheme_level",
            "state",
            "department",
            "description",
            "benefits",
            "official_source_url",
            "last_verified_at",
            "version",
        )


class SchemeDetailSerializer(serializers.ModelSerializer):
    documents = SchemeDocumentSerializer(many=True, read_only=True)

    class Meta:
        model = Scheme
        fields = (
            "id",
            "name",
            "slug",
            "short_name",
            "scheme_level",
            "state",
            "department",
            "description",
            "benefits",
            "eligibility_criteria",
            "required_documents",
            "application_process",
            "official_source_url",
            "effective_date",
            "last_verified_at",
            "version",
            "publication_status",
            "documents",
        )
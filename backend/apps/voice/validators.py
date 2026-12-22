from pathlib import Path

from rest_framework import serializers

MAX_AUDIO_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB

ALLOWED_AUDIO_EXTENSIONS = {".webm", ".wav", ".mp3", ".ogg", ".m4a", ".mp4"}

ALLOWED_AUDIO_CONTENT_TYPES = {
    "audio/webm",
    "video/webm",  # Chrome MediaRecorder sometimes tags audio-only WebM as video/webm
    "audio/wav",
    "audio/x-wav",
    "audio/wave",
    "audio/mpeg",
    "audio/mp3",
    "audio/ogg",
    "audio/mp4",
    "audio/m4a",
    "audio/x-m4a",
}


def validate_audio_upload(uploaded_file) -> None:
    if uploaded_file is None:
        raise serializers.ValidationError("Please upload an audio file.")

    if uploaded_file.size == 0:
        raise serializers.ValidationError("Uploaded audio file is empty.")

    if uploaded_file.size > MAX_AUDIO_SIZE_BYTES:
        raise serializers.ValidationError("Audio file is too large. Maximum allowed size is 10 MB.")

    ext = Path(uploaded_file.name or "").suffix.lower()
    if ext not in ALLOWED_AUDIO_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_AUDIO_EXTENSIONS))
        raise serializers.ValidationError(
            f"Unsupported audio format '{ext or 'unknown'}'. Allowed: {allowed}."
        )

    content_type = (getattr(uploaded_file, "content_type", "") or "").split(";", 1)[0].strip().lower()
    if content_type and content_type not in ALLOWED_AUDIO_CONTENT_TYPES:
        raise serializers.ValidationError(
            f"Unsupported audio content type '{content_type}'."
        )
import logging
import os

from google import genai
from google.genai import types

from .base import LLMProvider, LLMProviderError, LLMResponse

logger = logging.getLogger(__name__)

_FALLBACK_MODELS = (
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
)


class GeminiLLMProvider(LLMProvider):
    """Resilient Google Gemini Flash adapter using the modern google-genai SDK."""

    provider_name = "gemini"

    def __init__(self) -> None:
        self.api_key = os.getenv("GEMINI_API_KEY", "").strip()
        primary = (os.getenv("GEMINI_MODEL") or "gemini-3.5-flash").strip()
        self.models = list(dict.fromkeys([primary, *_FALLBACK_MODELS]))

    def generate_reply(
        self,
        *,
        system_prompt: str,
        history: list[dict[str, str]],
        user_message: str,
        context_block: str,
    ) -> LLMResponse:
        if not self.api_key:
            raise LLMProviderError(
                "GEMINI_API_KEY is missing in backend/.env. "
                "Add a free key or switch LLM_PROVIDER=mock."
            )

        contents: list[types.Content] = []
        for turn in history[-6:]:
            role = "user" if turn["role"] == "USER" else "model"
            contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=turn["content"])],
                )
            )

        grounded_user_prompt = (
            f"{context_block}\n\n"
            f"Farmer question:\n{user_message}"
        )
        contents.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=grounded_user_prompt)],
            )
        )

        client = genai.Client(
            api_key=self.api_key,
            http_options=types.HttpOptions(timeout=20000),
        )
        last_exc: Exception | None = None

        for model_name in self.models:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        temperature=0.3,
                        max_output_tokens=600,
                    ),
                )
                reply_text = (response.text or "").strip()
                if reply_text:
                    return LLMResponse(
                        text=reply_text,
                        provider=self.provider_name,
                        model=model_name,
                    )
                last_exc = LLMProviderError(f"Empty response from {model_name}.")
            except Exception as exc:
                last_exc = exc
                logger.warning("Gemini LLM attempt failed on model=%s: %s", model_name, exc)

        raise LLMProviderError(
            "Could not generate AI response from Gemini. Please try again."
        ) from last_exc
import os

from google import genai
from google.genai import types

from .base import LLMProvider, LLMProviderError, LLMResponse


class GeminiLLMProvider(LLMProvider):
    """Google Gemini Flash adapter using the modern google-genai SDK."""

    provider_name = "gemini"

    def __init__(self) -> None:
        self.api_key = os.getenv("GEMINI_API_KEY", "").strip()
        self.model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()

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

        try:
            client = genai.Client(api_key=self.api_key)
            response = client.models.generate_content(
                model=self.model,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.3,
                    max_output_tokens=300,
                ),
            )
            reply_text = (response.text or "").strip()
        except Exception as exc:
            raise LLMProviderError(
                "Could not generate AI response from Gemini. Please try again."
            ) from exc

        if not reply_text:
            raise LLMProviderError("Gemini returned an empty response.")

        return LLMResponse(text=reply_text, provider=self.provider_name, model=self.model)
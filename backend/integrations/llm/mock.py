from .base import LLMProvider, LLMResponse


class MockLLMProvider(LLMProvider):
    """Deterministic ₹0 offline LLM for automated tests and local dev without API quota."""

    provider_name = "mock"

    def generate_reply(
        self,
        *,
        system_prompt: str,
        history: list[dict[str, str]],
        user_message: str,
        context_block: str,
    ) -> LLMResponse:
        lower = (user_message or "").lower()
        if "lang=od" in system_prompt or any("\u0b00" <= ch <= "\u0b7f" for ch in user_message):
            if "ଟଙ୍କା" in user_message or "fto" in lower or "npci" in lower or "kyc" in lower:
                reply = (
                    "ଆପଣଙ୍କ ପେମେଣ୍ଟ ଯାଞ୍ଚ ବିବରଣୀ ତଳେ ଥିବା Fix-It କାର୍ଡରେ ଦିଆଯାଇଛି। "
                    "ଦୟାକରି ଅଫିସିଆଲ୍ ପୋର୍ଟାଲରେ ସ୍ଥିତି ଯାଞ୍ଚ କରନ୍ତୁ।"
                )
            else:
                reply = (
                    "ନମସ୍କାର! ଆପଣଙ୍କ ପ୍ରଶ୍ନ ପାଇଁ ଯାଞ୍ଚ ହୋଇଥିବା ଯୋଜନା ତଥ୍ୟ ତଳେ ଦିଆଯାଇଛି। "
                    "ଏହା ପ୍ରାଥମିକ ସୂଚନା ମାତ୍ର; ଅଫିସିଆଲ୍ ପୋର୍ଟାଲରେ ନିଶ୍ଚିତ କରନ୍ତୁ।"
                )
        elif "lang=hi" in system_prompt or any("\u0900" <= ch <= "\u097f" for ch in user_message):
            reply = (
                "नमस्कार! आपके प्रश्न के लिए सत्यापित योजना जानकारी नीचे दी गई है। "
                "यह केवल प्रारंभिक मार्गदर्शन है; आधिकारिक पोर्टल पर पुष्टि करें।"
            )
        else:
            reply = (
                "Namaskar! Here is the verified guidance from official scheme records below. "
                "This is preliminary assistance — please confirm final details on the official portal."
            )
        return LLMResponse(text=reply, provider=self.provider_name, model="mock-grounded-v1")
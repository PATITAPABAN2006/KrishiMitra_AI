from abc import ABC, abstractmethod
from dataclasses import dataclass


class LLMProviderError(Exception):
    """Raised when an LLM provider fails or is misconfigured."""


@dataclass(frozen=True)
class LLMResponse:
    text: str
    provider: str
    model: str


class LLMProvider(ABC):
    provider_name: str = "base"

    @abstractmethod
    def generate_reply(
        self,
        *,
        system_prompt: str,
        history: list[dict[str, str]],
        user_message: str,
        context_block: str,
    ) -> LLMResponse:
        """Generate a grounded conversational reply."""
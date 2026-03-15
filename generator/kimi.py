"""
KIMI (Moonshot AI) LLM Client
Model: moonshot-v1-8k
API: OpenAI-compatible (base_url: https://api.moonshot.cn/v1)
"""

from typing import Generator
from openai import OpenAI
from config.settings import MOONSHOT_API_KEY, KIMI_MODEL, KIMI_BASE_URL, KIMI_TEMPERATURE, KIMI_MAX_TOKENS


class KimiClient:
    """
    Wrapper for KIMI / Moonshot AI LLM.
    Uses OpenAI-compatible SDK.
    """

    def __init__(self):
        self.client = OpenAI(
            api_key=MOONSHOT_API_KEY,
            base_url=KIMI_BASE_URL,
        )
        self.model = KIMI_MODEL
        self.temperature = KIMI_TEMPERATURE
        self.max_tokens = KIMI_MAX_TOKENS

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """
        Generate a complete response.

        Args:
            system_prompt: System instruction
            user_prompt: User message with context

        Returns:
            LLM response text
        """
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=self.temperature,
            max_tokens=self.max_tokens,
        )
        return response.choices[0].message.content or ""

    def generate_stream(
        self, system_prompt: str, user_prompt: str
    ) -> Generator[str, None, None]:
        """
        Stream a response token by token.
        Used for real-time UI display in Streamlit.

        Args:
            system_prompt: System instruction
            user_prompt: User message with context

        Yields:
            Text chunks as they arrive
        """
        stream = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            stream=True,
        )
        for chunk in stream:
            delta = chunk.choices[0].delta
            if delta.content:
                yield delta.content

    def count_tokens(self, text: str) -> int:
        """
        Estimate token count for a text.
        Rough estimate: 1 token ≈ 1.5 Chinese chars or 4 English chars.

        Args:
            text: Input text

        Returns:
            Estimated token count
        """
        # Simple heuristic for mixed CN/EN text
        cn_chars = sum(1 for c in text if "\u4e00" <= c <= "\u9fff")
        en_chars = len(text) - cn_chars
        return int(cn_chars / 1.5 + en_chars / 4)

"""
MAPLA AI - World AIs (via OpenRouter)

Three specialised models that NEVER talk directly to the user.
They return raw results to the Brain for synthesis.

- DeepSeek : analysis / understanding
- Qwen     : coding / automation
- Mistral  : explanation / friendly responses
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from openai import OpenAI

from utils.helpers import logger

if TYPE_CHECKING:
    from config import MaplaConfig


# ---------------------------------------------------------------------------
# Shared system prompts for each World AI
# ---------------------------------------------------------------------------
_ANALYSIS_SYSTEM = (
    "You are an expert data analyst. Provide structured, insightful analysis. "
    "Be precise and use bullet points or numbered lists where appropriate. "
    "Return your findings concisely."
)

_CODE_SYSTEM = (
    "You are an expert programmer. Write clean, well-documented code. "
    "Include comments explaining key logic. If the user asks you to debug, "
    "explain the root cause before providing the fix. Return code in fenced "
    "code blocks with the language tag."
)

_EXPLANATION_SYSTEM = (
    "You are a friendly and clear explainer. Break complex topics into simple, "
    "digestible parts. Use analogies and examples. Aim for clarity above all."
)


class WorldAIs:
    """Facade for the three specialised World AI models via OpenRouter."""

    def __init__(self, config: "MaplaConfig") -> None:
        self._cfg = config
        self._client = OpenAI(
            api_key=config.openrouter_api_key,
            base_url=config.openrouter_base_url,
        )
        logger.info(
            "WorldAIs ready  analysis=%s  code=%s  explanation=%s",
            config.world_ai_analysis,
            config.world_ai_code,
            config.world_ai_explanation,
        )

    # ------------------------------------------------------------------
    # Public methods (async-safe wrappers)
    # ------------------------------------------------------------------
    async def ask_analysis(self, prompt: str) -> str:
        """Send *prompt* to the analysis model (DeepSeek)."""
        return await self._call(
            model=self._cfg.world_ai_analysis,
            system=_ANALYSIS_SYSTEM,
            user_msg=prompt,
        )

    async def ask_code(self, prompt: str) -> str:
        """Send *prompt* to the coding model (Qwen)."""
        return await self._call(
            model=self._cfg.world_ai_code,
            system=_CODE_SYSTEM,
            user_msg=prompt,
        )

    async def ask_explanation(self, prompt: str) -> str:
        """Send *prompt* to the explanation model (Mistral)."""
        return await self._call(
            model=self._cfg.world_ai_explanation,
            system=_EXPLANATION_SYSTEM,
            user_msg=prompt,
        )

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------
    async def _call(self, model: str, system: str, user_msg: str) -> str:
        """Make a blocking OpenAI-compatible call off the event loop."""
        logger.debug("WorldAI call  model=%s  prompt_len=%d", model, len(user_msg))
        try:
            resp = await asyncio.to_thread(
                self._client.chat.completions.create,
                model=model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user_msg},
                ],
                temperature=0.7,
                max_tokens=2048,
            )
            content = resp.choices[0].message.content or ""
            logger.debug("WorldAI response len=%d", len(content))
            return content
        except Exception as exc:
            logger.exception("WorldAI error (model=%s)", model)
            return f"[World AI error ({model}): {exc}]"

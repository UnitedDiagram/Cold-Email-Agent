"""
Anthropic SDK wrapper.

Always uses structured output via tool_use with tool_choice="tool"
to get guaranteed JSON from Claude — no brittle regex parsing.
"""

import asyncio
from typing import Any, Optional

import anthropic
import structlog

from app.config import settings

logger = structlog.get_logger()


class LLMClient:
    def __init__(self, api_key: str):
        self._client = anthropic.AsyncAnthropic(api_key=api_key)

    async def structured(
        self,
        prompt: str,
        output_schema: dict,
        model: Optional[str] = None,
        max_tokens: int = 8192,
        system: Optional[str] = None,
        retries: int = 3,
    ) -> dict[str, Any]:
        """
        Send a prompt to Claude and get back a validated JSON dict matching output_schema.
        Uses tool_use to guarantee structured output.
        """
        model = model or settings.CLAUDE_SONNET_MODEL

        messages = [{"role": "user", "content": prompt}]
        kwargs = {
            "model": model,
            "max_tokens": max_tokens,
            "tools": [
                {
                    "name": "submit_output",
                    "description": "Submit the structured analysis output.",
                    "input_schema": output_schema,
                }
            ],
            "tool_choice": {"type": "tool", "name": "submit_output"},
            "messages": messages,
        }
        if system:
            kwargs["system"] = system

        for attempt in range(retries):
            try:
                response = await self._client.messages.create(**kwargs)
                # The tool_use block is always the first content item when tool_choice is forced
                for block in response.content:
                    if block.type == "tool_use" and block.name == "submit_output":
                        return block.input
                raise ValueError("No tool_use block in response")
            except anthropic.RateLimitError:
                wait = 2 ** attempt
                logger.warning("Anthropic rate limited", attempt=attempt, wait=wait)
                await asyncio.sleep(wait)
            except anthropic.APIError as e:
                if attempt == retries - 1:
                    raise
                await asyncio.sleep(2 ** attempt)

        raise RuntimeError("LLM call failed after retries")

    async def complete(
        self,
        prompt: str,
        model: Optional[str] = None,
        max_tokens: int = 4096,
        system: Optional[str] = None,
    ) -> str:
        """Simple text completion — used for narration/prose sections."""
        model = model or settings.CLAUDE_SONNET_MODEL
        kwargs = {
            "model": model,
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system:
            kwargs["system"] = system
        response = await self._client.messages.create(**kwargs)
        return response.content[0].text

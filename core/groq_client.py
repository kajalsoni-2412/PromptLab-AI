"""Secure Groq API access for PromptLab AI."""

import math
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

from dotenv import load_dotenv
from groq import (
    APIConnectionError,
    APIError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    Groq,
    RateLimitError,
)

from core.prompts import DEFAULT_SYSTEM_PROMPT


DEFAULT_MODEL = "openai/gpt-oss-20b"
DEFAULT_TEMPERATURE = 0.7
DEFAULT_TOP_P = 1.0
DEFAULT_MAX_COMPLETION_TOKENS = 1024
MIN_COMPLETION_TOKENS = 1
MAX_COMPLETION_TOKENS = 65_536
MODEL_CONTEXT_WINDOW_TOKENS = 131_072
_ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


@dataclass(frozen=True)
class GenerationSettings:
    """Configurable request parameters for the fixed Groq model."""

    system_instruction: str = DEFAULT_SYSTEM_PROMPT
    temperature: float = DEFAULT_TEMPERATURE
    top_p: float = DEFAULT_TOP_P
    max_completion_tokens: int = DEFAULT_MAX_COMPLETION_TOKENS


class GroqClientError(Exception):
    """A safe, user-facing error from Groq configuration or inference."""


def _validate_generation_settings(settings: GenerationSettings) -> None:
    if not isinstance(settings, GenerationSettings):
        raise GroqClientError("Generation settings are invalid.")
    if not isinstance(settings.system_instruction, str):
        raise GroqClientError("System instructions must be text.")
    if (
        isinstance(settings.temperature, bool)
        or not isinstance(settings.temperature, (int, float))
        or not math.isfinite(settings.temperature)
        or not 0.0 <= settings.temperature <= 2.0
    ):
        raise GroqClientError("Temperature must be between 0.0 and 2.0.")
    if (
        isinstance(settings.top_p, bool)
        or not isinstance(settings.top_p, (int, float))
        or not math.isfinite(settings.top_p)
        or not 0.0 <= settings.top_p <= 1.0
    ):
        raise GroqClientError("Top-P must be between 0.0 and 1.0.")
    if (
        isinstance(settings.max_completion_tokens, bool)
        or not isinstance(settings.max_completion_tokens, int)
        or not MIN_COMPLETION_TOKENS
        <= settings.max_completion_tokens
        <= MAX_COMPLETION_TOKENS
    ):
        raise GroqClientError(
            "Maximum completion tokens must be an integer between "
            f"{MIN_COMPLETION_TOKENS} and {MAX_COMPLETION_TOKENS}."
        )


def _create_client() -> Groq:
    load_dotenv(dotenv_path=_ENV_FILE, override=False)
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key or not api_key.strip():
        raise GroqClientError(
            "Groq API key is not configured. Add GROQ_API_KEY to the local .env file."
        )

    return Groq(api_key=api_key, max_retries=0, timeout=45.0)


def generate_response(
    history: Sequence[Mapping[str, str]],
    settings: GenerationSettings | None = None,
) -> str:
    """Generate a reply from the current conversation history."""
    settings = settings if settings is not None else GenerationSettings()
    _validate_generation_settings(settings)

    messages = []
    if settings.system_instruction.strip():
        messages.append(
            {"role": "system", "content": settings.system_instruction.strip()}
        )
    messages.extend(
        {"role": message["role"], "content": message["content"]}
        for message in history
        if message.get("role") in ("user", "assistant") and message.get("content")
    )

    client = _create_client()
    try:
        completion = client.chat.completions.create(
            model=DEFAULT_MODEL,
            messages=messages,
            temperature=settings.temperature,
            top_p=settings.top_p,
            max_completion_tokens=settings.max_completion_tokens,
            reasoning_effort="low",
        )
    except AuthenticationError:
        raise GroqClientError(
            "Groq could not authenticate this request. Check the API key in .env."
        ) from None
    except RateLimitError:
        raise GroqClientError(
            "Groq rate limit reached. Please wait a little and try again."
        ) from None
    except (APIConnectionError, APITimeoutError):
        raise GroqClientError(
            "Could not reach Groq. Check your connection and try again."
        ) from None
    except APIStatusError as error:
        if error.status_code in (401, 403):
            message = "Groq denied access. Check the API key and configured model access."
        elif error.status_code == 429:
            message = "Groq rate limit reached. Please wait a little and try again."
        elif error.status_code >= 500:
            message = "Groq is temporarily unavailable. Please try again shortly."
        else:
            message = (
                "Groq could not process the request. "
                "Please review the prompt and try again."
            )
        raise GroqClientError(message) from None
    except APIError:
        raise GroqClientError(
            "Groq encountered an API error. Please try again."
        ) from None

    if not completion.choices:
        return ""

    content = completion.choices[0].message.content
    return content.strip() if isinstance(content, str) else ""

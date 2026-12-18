"""
llm.py - The only file that talks to the AI model.

Groq, Gemini and Ollama all accept the same "OpenAI-style" request format,
so one small library (openai) works with all three. Which one is used is
decided by LLM_PROVIDER in config.py.

Free-tier protection: if the main model hits its per-minute limit, we
automatically retry once with the fallback model (which has its own limit).
"""

from openai import (APIConnectionError, AuthenticationError, NotFoundError,
                    OpenAI, RateLimitError)

from src import config


class LLMError(Exception):
    """A friendly error message we can show in the app."""


def _client():
    settings = config.PROVIDERS[config.LLM_PROVIDER]
    key_env = settings["api_key_env"]
    api_key = config.get_secret(key_env) if key_env else "ollama"
    if not api_key:
        raise LLMError(
            f"No API key found. Locally: add {key_env}=your_key_here to the .env file. "
            f"Hosted on Streamlit Cloud: add {key_env} = \"your_key_here\" under "
            f"App settings → Secrets. Then restart the app."
        )
    return OpenAI(base_url=settings["base_url"], api_key=api_key), settings


def _call(client, model, system_prompt, messages, max_tokens):
    extra = {}
    if model.startswith("openai/gpt-oss"):
        # These models "think" before answering. Low effort = faster answers
        # and fewer tokens used from the free-tier allowance.
        extra["reasoning_effort"] = "low"
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "system", "content": system_prompt}] + messages,
        temperature=config.TEMPERATURE,
        max_tokens=max_tokens,
        extra_body=extra or None,
    )
    return response.choices[0].message.content or ""


def chat(system_prompt: str, messages: list[dict], max_tokens: int = config.MAX_ANSWER_TOKENS) -> str:
    """
    Send a conversation to the AI and return its reply as text.
    messages = [{"role": "user" or "assistant", "content": "..."}, ...]
    """
    client, settings = _client()
    models = [settings["model"]] + ([settings["fallback_model"]] if settings.get("fallback_model") else [])

    for i, model in enumerate(models):
        try:
            return _call(client, model, system_prompt, messages, max_tokens)
        except RateLimitError:
            if i < len(models) - 1:
                continue  # try the fallback model
            raise LLMError("The free-tier limit was reached. Please wait about a minute and try again.")
        except AuthenticationError:
            raise LLMError("The API key was rejected. Check the key in your .env file.")
        except NotFoundError:
            raise LLMError(f"The model '{model}' is not available on your account. "
                           "Change the model name in src/config.py.")
        except APIConnectionError:
            raise LLMError("Could not reach the AI service. Check your internet connection.")
    return ""

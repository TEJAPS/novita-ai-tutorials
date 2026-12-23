"""Novita's OpenAI-compatible LLM API client."""
from .config import load_config


def make_client():
    from openai import OpenAI

    key, model = load_config()
    return OpenAI(
        api_key=key,
        base_url="https://api.novita.ai/openai/v1",
        timeout=30,
        max_retries=0,
    ), model

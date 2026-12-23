"""Verify model access using a small Novita LLM request."""
from openai import NotFoundError
from src.llm_client import make_client

client, model = make_client()
print("Model:", model)
try:
    response = client.chat.completions.create(
        model=model, messages=[{"role": "user", "content": "Reply with exactly NOVITA_OK."}],
        max_tokens=128,
    )
except NotFoundError:
    raise SystemExit(
        "Configured model not available. Run: uv run python -m examples.08_list_models "
        "and set NOVITA_MODEL in .env to an accessible tool-capable model."
    ) from None
print(response.choices[0].message.content)

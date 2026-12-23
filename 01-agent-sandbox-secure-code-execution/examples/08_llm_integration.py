"""Verify model access using a small Novita LLM request."""
from src.llm_client import make_client

client, model = make_client()
response = client.chat.completions.create(
    model=model, messages=[{"role": "user", "content": "Reply with exactly NOVITA_OK."}],
    max_tokens=24,
)
print("Model:", model)
print(response.choices[0].message.content)

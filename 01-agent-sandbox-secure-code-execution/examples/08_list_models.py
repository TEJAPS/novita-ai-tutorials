"""List model IDs returned by Novita for this API key without printing credentials."""
from src.llm_client import make_client

client, _ = make_client()
for model in sorted(client.models.list().data, key=lambda item: item.id):
    print(model.id)

"""Create document and query embeddings with the same Azure OpenAI deployment."""
from .generation import azure_base_url, azure_openai_auth

MAX_TOKENS = 128
DIMENSIONS = 1536


def get_tokenizer():
    from tiktoken import get_encoding

    return get_encoding("cl100k_base")


def check_tokens(text, tokenizer):
    """Keep the demo's input limit independent of the provider's maximum."""
    if len(tokenizer.encode_ordinary(text)) > MAX_TOKENS:
        raise ValueError("Input exceeds the embedding token budget; shorten the question or revise the corpus.")


def open_embedding_client(endpoint, api_key=""):
    from openai import OpenAI

    return OpenAI(base_url=azure_base_url(endpoint), api_key=azure_openai_auth(api_key),
                  timeout=30, max_retries=0)


def embed_texts(client, deployment, texts):
    response = client.embeddings.create(model=deployment, input=texts, dimensions=DIMENSIONS)
    items = sorted(response.data, key=lambda item: item.index)
    if ([item.index for item in items] != list(range(len(texts)))
            or any(len(item.embedding) != DIMENSIONS for item in items)):
        raise ValueError("Microsoft Foundry returned incomplete embeddings.")
    return [item.embedding for item in items]

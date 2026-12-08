"""Tampilkan kutipan top-k hasil pencarian untuk satu atau lebih pertanyaan (hanya baca, tidak mengindeks).

Pakai: python scripts/show_retrieval.py "Berapa minimal penempatan awal deposito?" "Siapa presiden Indonesia?"
Tambahkan --chunks untuk menampilkan contoh kutipan hasil pemecahan PDF (tanpa Azure).
"""
import os
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(root / ".env", override=False)

from term_deposit_advisor.embeddings import get_tokenizer  # noqa: E402
from term_deposit_advisor.ingestion import read_handbooks  # noqa: E402


def main(args):
    tokenizer = get_tokenizer()
    documents = read_handbooks(sorted((root / "data" / "bca").glob("*.pdf")), tokenizer)
    if "--chunks" in args:
        print(f"{len(documents)} kutipan dari PDF di data/bca")
        for d in documents[:5]:
            print(f"\n--- {d.metadata['chunk_id']} | {d.metadata['title']}")
            print(d.page_content[:500])
        return
    from azure.identity import AzureCliCredential
    from azure.search.documents import SearchClient
    from term_deposit_advisor.embeddings import open_embedding_client
    from term_deposit_advisor.generation import azure_base_url
    from term_deposit_advisor.vector_store import AzureSearchStore, search_endpoint, term_deposit_index_name

    endpoint, deployment = os.environ["AZURE_OPENAI_ENDPOINT"], os.environ["AZURE_OPENAI_EMBEDDING_DEPLOYMENT"]
    name = term_deposit_index_name(documents, azure_base_url(endpoint), deployment)
    with (AzureCliCredential() as cred, open_embedding_client(endpoint, os.getenv("AZURE_OPENAI_API_KEY", "")) as emb,
          SearchClient(search_endpoint(os.environ["AZURE_SEARCH_ENDPOINT"]), name, cred) as search):
        store = AzureSearchStore(search, emb, deployment)
        print(f"Indeks: {name} ({search.get_document_count()} kutipan)")
        for question in args:
            print(f"\n=== Pertanyaan: {question}")
            for i, (d, score) in enumerate(store.similarity_search_with_score(question, 8), 1):
                print(f"{i}. {d.metadata['chunk_id']} skor={score:.3f} {d.metadata['title']}\n   {d.page_content[:200]!r}")


if __name__ == "__main__":
    main(sys.argv[1:] or ["--chunks"])

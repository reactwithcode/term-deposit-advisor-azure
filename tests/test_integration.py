"""Check the Search and embeddings request boundaries without cloud charges."""
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import httpx
import pytest
from azure.core.exceptions import ResourceNotFoundError
from langchain_core.documents import Document
from openai import RateLimitError

from term_deposit_advisor.embeddings import DIMENSIONS, get_tokenizer
from term_deposit_advisor.ingestion import read_handbooks
from term_deposit_advisor.pipeline import ask
from term_deposit_advisor.vector_store import AzureSearchStore, term_deposit_index_name, index_documents


@pytest.fixture
def setup():
    search = Mock()
    embeddings = Mock()
    indexes = Mock()
    vector = [0.1] * DIMENSIONS
    embeddings.embeddings.create.return_value.data = [SimpleNamespace(index=0, embedding=vector)]
    store = AzureSearchStore(search, embeddings, "embedding-test")
    doc = Document(page_content="Deposito Berjangka dapat dicairkan sebelum jatuh tempo sesuai ketentuan BCA.", metadata={
    "chunk_id": "td/1", "title": "SnK Deposito", "source_url": "SnK Deposito, halaman 2",
    })
    return store, indexes, doc, vector


def test_missing_index_requires_explicit_write_and_existing_index_reuses(setup):
    store, indexes, doc, _ = setup
    tokenizer = get_tokenizer()
    name = term_deposit_index_name([doc], "https://test", store.deployment)
    assert name.startswith("term-deposit-v1-")
    assert name != term_deposit_index_name([doc], "https://test", "different-deployment")
    store.client.get_document_count.side_effect = [ResourceNotFoundError(), 1]
    with pytest.raises(ValueError, match="AZURE_SEARCH_ALLOW_INDEXING"):
        index_documents(store, indexes, name, [doc], tokenizer)
    assert index_documents(store, indexes, name, [doc], tokenizer) == 1
    indexes.create_index.assert_not_called()
    store.client.upload_documents.assert_not_called()
    store.embedding_client.embeddings.create.assert_not_called()


def test_index_and_hybrid_search_preserve_citation(setup, monkeypatch):
    store, indexes, doc, vector = setup
    tokenizer = get_tokenizer()
    monkeypatch.setattr("term_deposit_advisor.vector_store.sleep", Mock())
    store.client.get_document_count.side_effect = [
        ResourceNotFoundError(), ResourceNotFoundError(), 0, 1,
    ]
    store.client.upload_documents.return_value = [SimpleNamespace(succeeded=True)]
    name = term_deposit_index_name([doc], "https://test", store.deployment)
    assert index_documents(store, indexes, name, [doc], tokenizer, allow_indexing=True) == 1
    schema = indexes.create_index.call_args.args[0]
    assert schema.name == name
    assert next(f for f in schema.fields if f.name == "vector").vector_search_dimensions == DIMENSIONS
    passage, = store.client.upload_documents.call_args.args[0]
    assert passage["chunk_id"] == "td/1"
    store.client.search.return_value = [{**passage, "@search.score": .5}]

    question = "Bagaimana ketentuan pencairan Deposito Berjangka?"
    assert ask(question, store, tokenizer)["evidence"] == [doc]
    query = store.client.search.call_args.kwargs
    assert query["search_text"] == question
    assert query["vector_queries"][0].vector == vector
    store.embedding_client.embeddings.create.assert_called_with(
        model="embedding-test", input=[question], dimensions=DIMENSIONS)


def test_pdf_ingestion_preserves_page_metadata():
    pdf = Path(__file__).resolve().parents[1] / "data/bca/SnK-Deposito.pdf"
    documents = read_handbooks([pdf], get_tokenizer())
    assert any("menolak transaksi" in doc.page_content.lower() and "halaman 2" in doc.metadata["source_url"]
           for doc in documents)


def test_partial_index_resumes_and_retries_throttled_batch(setup, monkeypatch):
    store, indexes, doc, vector = setup
    pause = Mock()
    monkeypatch.setattr("term_deposit_advisor.vector_store.sleep", pause)
    other = doc.model_copy(update={"metadata": {**doc.metadata, "chunk_id": "td/2"}})
    store.client.get_document_count.side_effect = [1, 2]
    store.client.search.return_value = [{"id": sha256(b"td/1").hexdigest()}]
    store.client.upload_documents.return_value = [SimpleNamespace(succeeded=True)]
    response = httpx.Response(429, headers={"retry-after": "2"},
                              request=httpx.Request("POST", "https://demo.openai.azure.com"))
    store.embedding_client.embeddings.create.side_effect = [
        RateLimitError("test", response=response, body=None),
        SimpleNamespace(data=[SimpleNamespace(index=0, embedding=vector)]),
    ]

    assert index_documents(store, indexes, "test", [doc, other], get_tokenizer(), allow_indexing=True) == 2
    pause.assert_called_once_with(3)
    indexes.create_index.assert_not_called()
    uploaded, = store.client.upload_documents.call_args.args[0]
    assert uploaded["chunk_id"] == "td/2"

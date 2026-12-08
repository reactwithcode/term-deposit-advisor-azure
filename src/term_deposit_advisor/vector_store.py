"""Build an isolated Azure AI Search index and retrieve term deposit product excerpts."""
import re
from hashlib import sha256
from time import monotonic, sleep

from azure.core.exceptions import ResourceExistsError, ResourceNotFoundError
from azure.search.documents.indexes.models import (
    HnswAlgorithmConfiguration, SearchField, SearchFieldDataType, SearchIndex,
    SearchableField, SimpleField, VectorSearch, VectorSearchProfile,
)
from azure.search.documents.models import VectorizedQuery
from langchain_core.documents import Document
from openai import RateLimitError

from .embeddings import DIMENSIONS, check_tokens, embed_texts


def search_endpoint(value):
    endpoint = value.strip().rstrip("/").lower()
    if not re.fullmatch(r"https://[a-z0-9-]+\.search\.windows\.net", endpoint):
        raise ValueError("Isi AZURE_SEARCH_ENDPOINT dengan URL HTTPS Azure AI Search.")
    return endpoint


def term_deposit_index_name(documents, embedding_endpoint, deployment):
    # A different corpus, deployment, or schema version gets its own index.
    digest = sha256(f"{embedding_endpoint}\n{deployment}\n{DIMENSIONS}\n".encode())
    for document in documents:
        digest.update(document.model_dump_json().encode())
    return "term-deposit-v1-" + digest.hexdigest()[:24]


def create_term_deposit_index(index_client, name):
    fields = [
        SimpleField(name="id", type=SearchFieldDataType.String, key=True),
        SearchableField(name="text", type=SearchFieldDataType.String, analyzer_name="en.microsoft"),
        SearchableField(name="title", type=SearchFieldDataType.String, analyzer_name="en.microsoft"),
        SimpleField(name="source", type=SearchFieldDataType.String),
        SimpleField(name="chunk_id", type=SearchFieldDataType.String),
        SearchField(name="vector", type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
                    searchable=True, hidden=True, vector_search_dimensions=DIMENSIONS,
                    vector_search_profile_name="td-profile"),
    ]
    index = SearchIndex(name=name, fields=fields, vector_search=VectorSearch(
        algorithms=[HnswAlgorithmConfiguration(name="td-hnsw")],
        profiles=[VectorSearchProfile(name="td-profile", algorithm_configuration_name="td-hnsw")],
    ))
    try:
        index_client.create_index(index)
    except ResourceExistsError:
        # Another startup can create the same content-addressed index first.
        pass


class AzureSearchStore:
    def __init__(self, search_client, embedding_client, deployment):
        self.client = search_client
        self.embedding_client = embedding_client
        self.deployment = deployment

    def similarity_search_with_score(self, question, k):
        question = rewrite_query(question)
        vector, = embed_texts(self.embedding_client, self.deployment, [question])
        hits = self.client.search(
            search_text=question, search_fields=["title", "text"], top=k,
            select=["text", "title", "source", "chunk_id"],
            vector_queries=[VectorizedQuery(vector=vector, fields="vector", k_nearest_neighbors=k)],
        )
        return [(Document(page_content=hit["text"], metadata={
            "title": hit["title"], "source_url": hit["source"], "chunk_id": hit["chunk_id"],
        }), hit["@search.score"]) for hit in hits]


# Istilah pengguna -> istilah yang dipakai dokumen BCA. Diganti, bukan ditambah: kata "nominal" cocok dengan
# "Tanggal Jatuh Tempo Nominal" di S&K dan menyingkirkan tabel "Minimal Penempatan Awal" dari hasil teratas.
QUERY_SYNONYMS = {
    r"nominal minimum|minimum nominal|setoran (?:minimum|minimal)|nominal minimal|minimal deposit|minimum deposito": "minimal penempatan awal",
}


def rewrite_query(question):
    """Ganti istilah pengguna dengan istilah dokumen agar pencarian menemukan kutipan yang tepat."""
    for pattern, term in QUERY_SYNONYMS.items():
        question = re.sub(pattern, term, question, flags=re.I)
    return question


def wait_for_index(client, expected_count=None):
    # Index creation and document uploads can take time to reach Search replicas.
    deadline = monotonic() + 30
    while monotonic() < deadline:
        try:
            count = client.get_document_count()
        except ResourceNotFoundError:
            pass
        else:
            if expected_count is None or count == expected_count:
                return count
        sleep(1)
    raise RuntimeError("Indeks belum siap. Tunggu sebentar sebelum menjalankan ulang.")


def embed_batch(store, texts):
    try:
        return embed_texts(store.embedding_client, store.deployment, texts)
    except RateLimitError as error:
        retry_after = error.response.headers.get("retry-after", "")
        delay = int(retry_after) if retry_after.isdecimal() else 60
        if delay > 60:
            raise
        print(f"Azure membatasi embedding. Coba batch ini lagi dalam {delay + 1} detik.", flush=True)
        sleep(delay + 1)
        return embed_texts(store.embedding_client, store.deployment, texts)


def index_documents(store, index_client, index_name, documents, tokenizer, *, allow_indexing=False):
    ids = [doc.metadata["chunk_id"] for doc in documents]
    if not ids or len(ids) != len(set(ids)):
        raise ValueError("The corpus must contain passages with unique IDs.")
    for document in documents:
        check_tokens(document.page_content, tokenizer)

    try:
        count = store.client.get_document_count()
    except ResourceNotFoundError:
        count = None
    if count == len(documents):
        return count
    if count is not None and count > len(documents):
        raise ValueError("The Azure AI Search index has an unexpected document count.")
    if not allow_indexing:
        raise ValueError("Indeks belum siap. Gunakan AZURE_SEARCH_ALLOW_INDEXING=true untuk satu kali pengindeksan.")
    if count is None:
        create_term_deposit_index(index_client, index_name)
        count = wait_for_index(store.client)
        if count == len(documents):
            return len(documents)

    keyed = {sha256(doc.metadata["chunk_id"].encode()).hexdigest(): doc for doc in documents}
    existing = set()
    if count:
        existing = {hit["id"] for hit in store.client.search(search_text="*", select=["id"])}
        if not existing <= keyed.keys():
            raise ValueError("Indeks berisi dokumen yang tidak sesuai dengan korpus produk deposito.")
    pending = [(key, doc) for key, doc in keyed.items() if key not in existing]
    for start in range(0, len(pending), 64):
        batch = pending[start:start + 64]
        vectors = embed_batch(store, [doc.page_content for _, doc in batch])
        uploads = [{
            "id": key,
            "chunk_id": doc.metadata["chunk_id"], "text": doc.page_content,
            "title": doc.metadata["title"], "source": doc.metadata["source_url"], "vector": vector,
        } for (key, doc), vector in zip(batch, vectors)]
        results = store.client.upload_documents(uploads)
        if len(results) != len(uploads) or not all(item.succeeded for item in results):
            raise RuntimeError("Sebagian kutipan gagal diunggah. Pengindeksan dapat diulang dengan ID yang sama.")
        print(f"Kutipan diunggah: {len(existing) + start + len(batch)}/{len(documents)}.", flush=True)

    return wait_for_index(store.client, expected_count=len(documents))

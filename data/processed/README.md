# Processed Data: BCA Term-Deposit Assistant

At startup the app reads the [BCA PDFs](../bca/README.md) and splits them into
passages in memory. The Azure AI Search index stores the passages, page
metadata and Azure OpenAI embeddings. A corpus change produces a new index name.
Filling a new index needs `AZURE_SEARCH_ALLOW_INDEXING=true` and free index
capacity.

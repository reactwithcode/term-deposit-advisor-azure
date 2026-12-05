# Code-Along: BCA Term-Deposit Assistant with Microsoft Foundry

Finish the [Azure services setup](azure_services_setup.md) and note the
endpoints, deployments and roles before creating the project folder. Each stage
points to the complete code so you can retype the files and check the result.

## 1. Create the project structure

```text
term-deposit-advisor-azure/
  .gitignore
  pyproject.toml
  data/bca/
  data/bank_marketing/   (Part 2)
  frontend/
  models/                (Part 2)
  scripts/               (Part 2)
  src/term_deposit_advisor/
  tests/
```

Create [pyproject.toml](../pyproject.toml) and [.gitignore](../.gitignore). Add
[src/term_deposit_advisor/\_\_init\_\_.py](../src/term_deposit_advisor/__init__.py)
and [frontend/\_\_init\_\_.py](../frontend/__init__.py). Put the PDFs from the
[source list](../data/bca/README.md) in `data/bca/`.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[pdf,ml,dev]"
```

## 2. Read PDFs and keep page numbers

Create [schemas.py](../src/term_deposit_advisor/schemas.py), then
[generation.py](../src/term_deposit_advisor/generation.py) (the embedding module
uses its endpoint helper), then
[embeddings.py](../src/term_deposit_advisor/embeddings.py) and
[ingestion.py](../src/term_deposit_advisor/ingestion.py).

Trace `read_documents()` from a PDF page to a `bca/...` passage ID. This runs
locally; the tokenizer may download vocabulary on first use.

```python
from pathlib import Path
from term_deposit_advisor.embeddings import get_tokenizer
from term_deposit_advisor.ingestion import read_documents

pdf = Path("data/bca/RIPLAY-Deposito-Berjangka.pdf")
passages = read_documents([pdf], get_tokenizer())
print(len(passages), passages[0].metadata)
```

## 3. Index and search

Create [vector_store.py](../src/term_deposit_advisor/vector_store.py), then
[retrieval.py](../src/term_deposit_advisor/retrieval.py). In `index_documents()`,
follow this order: validate passage length, check whether the index is complete,
and on the first run embed in batches and upload text, vectors and metadata.
Re-uploads use the same document IDs. In `AzureSearchStore`, find where
`search_text` and `vector_queries` are sent in the same request. Real embeddings
need an Azure OpenAI deployment and use tokens.

## 4. Build answers from passages

Reopen `generation.py` and `schemas.py`, then create
[pipeline.py](../src/term_deposit_advisor/pipeline.py). Follow one question from
`ask()` to `retrieve()`, `make_generator()` and `validate_answer()`. Try questions
that need different evidence, for example early withdrawal and tax. When sources
are shown, compare the answer with the PDF text. Citation validation only checks
the source IDs the model chose.

Copy [test_integration.py](../tests/test_integration.py) and run
`python -m pytest -q tests/test_integration.py`.

## 5. Run the Azure app

Create [frontend/app.py](../frontend/app.py) and
[frontend/deposit_assistant.py](../frontend/deposit_assistant.py), and set up
`.env` with the noted values. Follow the
[run instructions](../README.md#run-the-assistant). The first indexing run needs
write permission and `AZURE_SEARCH_ALLOW_INDEXING=true`; later startups read the
complete index. Add [test_core.py](../tests/test_core.py) and
[test_deposit_assistant.py](../tests/test_deposit_assistant.py) and run
`python -m pytest -q` before testing live.

1. Ask "What happens to the interest if a deposit is withdrawn before maturity?"
   and open the cited PDF page.
2. Ask "What is the difference between Deposito Berjangka and e-Deposito at BCA?"
3. Restart with indexing disabled and check that the terminal shows the same
   Azure AI Search index name.

## 6. Compare local and Azure PDF extraction

If the OCR F0 resource is ready, add
[document_intelligence.py](../src/term_deposit_advisor/document_intelligence.py)
and [test_document_intelligence.py](../tests/test_document_intelligence.py), and
follow the [Document Intelligence F0 exercise](../README.md#separate-ocr-exercise).
Compare a page of `SnK-Deposito.pdf`. The source page number should match even if
line order or spacing differs between the two methods.

## 7. Part 2: predict who will subscribe

The first six stages give a document chat. Part 2 adds an optional CSV upload that ranks customers. It needs no
new Azure service.

1. Read the [data notes](../data/bank_marketing/README.md) and download
   `bank-additional-full.csv` into `data/bank_marketing/`. Open it and find the `duration`
   column. Ask why a "who should we call" tool must not use it.
2. Create [prediction.py](../src/term_deposit_advisor/prediction.py). Follow `validate_customer()`
   first, then `train()`, which splits the data three ways, and last `Predictor.predict()`.
   Check that the factors describe the model and are not causes.
3. Create [scripts/train_model.py](../scripts/train_model.py) and run it. Compare your ROC-AUC with
   the [model card](../reports/model_card.md). A much higher score usually means leaked data.
4. Add `build_dashboard()` to [frontend/app.py](../frontend/app.py) and the optional `context`
   argument to [pipeline.py](../src/term_deposit_advisor/pipeline.py). Trace one customer from an
   uploaded row to the chat prompt. The summary must reach the model but not the search.
5. Update [deposit_assistant.py](../frontend/deposit_assistant.py) to load the model and launch
   on `127.0.0.1` only.
6. Add [test_prediction.py](../tests/test_prediction.py) and a context case in
   [test_core.py](../tests/test_core.py), then run `python -m pytest -q`.

Try these live: a customer with a previous campaign success against one with none, the sample
upload, and a deposit question with and without a customer selected.

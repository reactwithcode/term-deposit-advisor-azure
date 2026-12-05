# Implementation Order: BCA Term-Deposit Assistant

Finish the [Azure services setup](azure_services_setup.md) before writing code.
Work through the files in this order. Stages 1 to 7 build Part 1, the document chat.
Stages 8 to 10 build Part 2, the subscription prediction.

| Stage | Files | What to check |
|---|---|---|
| 1. Project setup | [pyproject.toml](../pyproject.toml) | Python can install the project. `.env` is ignored by Git. |
| 2. Extract documents | [schemas.py](../src/term_deposit_advisor/schemas.py), [generation.py](../src/term_deposit_advisor/generation.py), [embeddings.py](../src/term_deposit_advisor/embeddings.py), [ingestion.py](../src/term_deposit_advisor/ingestion.py) | Endpoint configuration is validated. The tokenizer measures text locally. Every PDF passage has an ID, a title and a page. |
| 3. Index and search | [vector_store.py](../src/term_deposit_advisor/vector_store.py), [retrieval.py](../src/term_deposit_advisor/retrieval.py) | Azure OpenAI creates vectors. Azure AI Search combines text and vectors in one query. |
| 4. Generate answers | [generation.py](../src/term_deposit_advisor/generation.py), [schemas.py](../src/term_deposit_advisor/schemas.py) | The chat deployment follows the JSON Schema. Citation IDs come from retrieved passages. |
| 5. Build the RAG flow | [pipeline.py](../src/term_deposit_advisor/pipeline.py) | A question triggers search before generation. No evidence gives an insufficient-evidence status. |
| 6. Add the interface | [app.py](../frontend/app.py), [deposit_assistant.py](../frontend/deposit_assistant.py) | Gradio shows the answer sources. |
| 7. Try OCR (optional) | [document_intelligence.py](../src/term_deposit_advisor/document_intelligence.py) | Compare `pypdf` with Document Intelligence F0 and check the original page numbers. |
| 8. Train the model | [prediction.py](../src/term_deposit_advisor/prediction.py), [train_model.py](../scripts/train_model.py), [UCI data notes](../data/bank_marketing/README.md) | Call duration is not an input. The threshold comes from validation and the metrics from the test split. `models/metrics.json` shows ROC-AUC near 0.80. |
| 9. Predict and validate | [prediction.py](../src/term_deposit_advisor/prediction.py) | Invalid values are rejected with the field name. Uploads are limited to 1 MB and 500 rows. A stronger profile gets a higher likelihood. |
| 10. Join prediction and chat | [app.py](../frontend/app.py), [pipeline.py](../src/term_deposit_advisor/pipeline.py), [deposit_assistant.py](../frontend/deposit_assistant.py) | The summary reaches the model but not the search. The page runs locally. Without a model the chat still starts. |

## Local checks before sending data to Azure

Run `python -m pip install -e ".[pdf,ml,dev]"`, then from the project folder:

```bash
python -m pytest -q tests/test_integration.py
python -m pytest -q
```

The integration test reads a real BCA PDF and uses mocked Azure clients. It
checks that the PDF yields a passage about "bunga berjalan" (accrued interest)
with a page, and that hybrid search keeps the citation metadata. The Part 2 tests in
[test_prediction.py](../tests/test_prediction.py) train on a small synthetic file, so they
need neither the UCI download nor Azure.

## Azure check with the BCA PDFs

Use the endpoints and deployment names from the Azure setup and follow the
[run instructions](../README.md#run-the-assistant). Enable indexing only for the
first run. In Gradio ask "What happens to the interest if a deposit is withdrawn
before maturity?" and check the answer and its sources against the PDF. Stop
Gradio and start it again with indexing disabled to confirm the index is reused.
See the [QA notes](../reports/qa/STATUS.md) for the full checklist.

For stage 7 follow the [OCR exercise](../README.md#separate-ocr-exercise)
and compare page numbers and text from both methods. It needs no extra index slot.

## Part 2 check

1. Download `bank-additional-full.csv` as described in the
   [data notes](../data/bank_marketing/README.md), then run `python scripts/train_model.py`.
   Check that ROC-AUC is near 0.80 and that `sample_customers.csv` exists.
2. Start the app with the [run instructions](../README.md#run-the-assistant).
3. Upload `sample_customers.csv`. The table should be ordered by likelihood, and clicking a row
   should put that customer in the chat note.
4. With a customer selected, ask a deposit question. The sources must still be BCA pages. Select
   *Clear customer data from chat* and ask again to compare.
5. Check that the terminal prints a `127.0.0.1` address and no public link.

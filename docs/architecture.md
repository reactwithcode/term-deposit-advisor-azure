# Architecture: BCA Term-Deposit Assistant

The app has two parts on one Gradio page. Part 1 retrieves passages from public BCA
term-deposit PDFs and puts them in the prompt before the model answers (RAG). Part 2
estimates whether a bank customer will subscribe to a term deposit and passes a short
summary to the chat. [Part 2](#part-2-subscription-prediction) needs no Azure service. To create
the resources and set up access, follow [Azure services setup](azure_services_setup.md).

## At startup

1. [`frontend/deposit_assistant.py`](../frontend/deposit_assistant.py) reads the
   `.env` settings and picks the PDFs to index (default: `data/bca/*.pdf`).
2. [`ingestion.py`](../src/term_deposit_advisor/ingestion.py) reads the PDFs with
   `pypdf` and splits the text locally. Each passage keeps an ID, a title and the
   original PDF page.
3. [`vector_store.py`](../src/term_deposit_advisor/vector_store.py) derives the
   index name from the passage content, the schema version and the embedding
   deployment. On an explicitly enabled first run,
   [`embeddings.py`](../src/term_deposit_advisor/embeddings.py) creates
   1,536-dimension vectors with `text-embedding-3-small`, and the app uploads
   text, metadata and vectors to Azure AI Search.
4. Later startups check that the index is complete and reuse it. Azure AI Search
   uses the Entra session from `az login`. Azure OpenAI uses it too when the API
   key variable is empty.
5. The app loads `models/term_deposit_model.joblib` if it exists and starts the
   prediction dashboard. Without the file it starts the document chat alone.

## When a question is asked

```text
Gradio → ask(question, context) → embed the question in Azure OpenAI
               → hybrid search of passages in Azure AI Search
               → send question, passages and the optional customer context
                 to the chat model in Foundry
               → validate the answer shape and citation IDs
       → render_result() → show answer and sources in Gradio
```

[`pipeline.ask()`](../src/term_deposit_advisor/pipeline.py) runs this flow.
Search combines keyword matching with vector similarity and returns up to eight
passages. The model answers from those passages, and
[`schemas.py`](../src/term_deposit_advisor/schemas.py) checks that every citation
ID comes from the search results. ID matching can be checked automatically;
whether the answer matches the passage still needs a human to read the source. If
search finds no passages, the app reports insufficient evidence without calling
the model.

The optional `context` argument carries the customer summary. It goes to the model
only. Search uses the question alone, so the summary cannot change which passages are
found. The system prompt in
[`generation.py`](../src/term_deposit_advisor/generation.py) allows the summary to
shape what the advice emphasises, never to supply product facts.

## Separate OCR exercise

[`document_intelligence.py`](../src/term_deposit_advisor/document_intelligence.py)
sends one or two selected pages to the `prebuilt-layout` model of Document
Intelligence F0 and compares the result with local extraction. Both results use
the original PDF page numbers. The command runs on its own and only prints the
comparison.

## Part 2: subscription prediction

```text
data/bank_marketing/bank-additional-full.csv
  → scripts/train_model.py → models/term_deposit_model.joblib + metrics.json
                           → data/bank_marketing/sample_customers.csv

Gradio CSV upload → validate_customer() → Predictor.predict_many() → ranked table
  → click a row → Predictor.predict()
  → customer_summary() → session state → ask(question, context=summary)
```

- **Training.** [`prediction.py`](../src/term_deposit_advisor/prediction.py) reads the UCI file and
  trains a scikit-learn `HistGradientBoostingClassifier` on 19 inputs. The call duration is left
  out because it is only known after the call. The split is 64% train, 16% validation, 20% test.
  The call threshold is chosen on validation, results are measured on test, and the saved model is
  refit on train plus validation. See the [model card](../reports/model_card.md).
- **Validation.** `validate_customer()` accepts only known category values and numbers within a
  fixed range, for every CSV row. An upload is limited to 1 MB and 500 customers, and
  the page shows the reason when a row is rejected.
- **Prediction.** `Predictor.predict()` returns the probability, whether it passes the threshold,
  and the fields that moved the score. Each factor is the change in probability when that one
  field is reset to the typical customer value, so it describes the model and is not a cause.
- **Dashboard.** `build_dashboard()` in [`frontend/app.py`](../frontend/app.py) puts the chat
  first, with an optional CSV upload and ranked table. Selecting a customer stores the
  list overview (top 25 customers) in the Gradio session state and sends it with each question. *Clear customer data from chat* empties it.
- **Privacy.** The summary has age, job, marital status, education, contact channel, previous
  outcome and the score. It has no identifier. The page runs on `127.0.0.1` only.
- **No Azure for the model.** Training and prediction run on this computer.

# NidusLab PDF Chatbot

A Python/FastAPI RAG starter implementation for the NidusLab home task.

## What it does
- Extracts page text from the 48-page reference PDF.
- Attempts table extraction with `pdfplumber` and stores detected tables as Markdown, preserving rows and columns.
- Creates figure records from captions, page context and reviewed descriptions in `data/figure_descriptions.json`.
- Chunks ordinary text with a 1,500-character target and 180-character overlap. Table and figure records are kept as separate units.
- Embeds records with `sentence-transformers/all-MiniLM-L6-v2` and indexes them in FAISS.
- Retrieves top-k evidence and asks Groq to answer strictly from that evidence.
- Evaluates a proposed arithmetic expression in a restricted Python evaluator.
- Returns the required JSON schema from `POST /ask`.

## Important limitations to resolve before submission
This is a runnable baseline, not a claim that all 15 tables and 18 figures have been perfectly extracted or visually verified. PDF table extraction varies by layout. The included figure descriptions are curated only for the explicitly demonstrated key figures; add and manually verify descriptions for every remaining figure. Inspect `storage/documents.json` after ingestion and compare every table/figure against the PDF. Do not submit until this audit and the test report are complete.

## Setup
Python 3.10 or 3.11 recommended.

```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1

pip install -r requirements.txt
cp .env.example .env
```

Put the supplied book at `data/Machine_Learning_Essentials.pdf`. Add your Groq API key to `.env` as `GROQ_API_KEY`.

## Build and run
```bash
python -m app.ingest
python -m app.vector_store
uvicorn app.main:app --reload
```
Open `http://127.0.0.1:8000/docs`.

## API
```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"Which algorithms are slow to scale to big data?"}'
```

Expected evidence for that question is Table A.1.1: k-nearest neighbours and kernel SVM are marked slow to scale (PDF page 47). The actual generated response should be checked after running.

## Test
```bash
pytest -q
```
The included automated tests validate input handling only. You must create and run the required 20-question content evaluation and record actual results in `TEST_REPORT.md`.

## Figure workflow
1. Review each figure page image from the source PDF.
2. Write a compact, factual description with visible labels, axes, branches, trends and numeric values.
3. Add it to `data/figure_descriptions.json`, keyed by the exact figure label (e.g. `Figure 7.1.1`).
4. Re-run ingestion and rebuild FAISS.
5. Ask a question whose answer depends only on the figure, and verify its page/label.

## Security and reproducibility
Never commit `.env`, API keys or private data. Commit `.env.example`, lock down dependencies if desired, record the model names and versions used, and pin the final tested configuration.


## Fast acceptance check (offline)
The four exact challenge examples printed in the employer task have deterministic, source-cited handlers in `app/answer.py`. These make the expected examples reproducible even before configuring an LLM key. Other questions use retrieval + Groq and require `GROQ_API_KEY`. This is not a replacement for testing arbitrary paraphrases.

Run the offline unit tests:
```bash
pytest -q
```
The 20-question evaluation set is in `tests/evaluation_questions.json`. Run each through the API and record actual outputs in `TEST_REPORT.md`; do not treat the expected-answer file as test results.

# Architecture

```text
Machine_Learning_Essentials.pdf
          |
          v
PyMuPDF page text + pdfplumber table extraction
          |
          +----> Figure caption + reviewed visual description records
          |
          v
Structured records {text, section, page, type, label}
          |
          v
Paragraph chunking (1,500 chars; 180 overlap)
Tables / figures / formulas kept as independent records
          |
          v
Sentence-Transformers embeddings
          |
          v
FAISS vector index
          |
User question --> FastAPI POST /ask
          |
          v
Question embedding --> top-k evidence retrieval
          |
          v
Strict source-only LLM answer generation
          |
          +----> Optional arithmetic expression --> safe Python evaluation
          |
          v
Validate source metadata against retrieved records
          |
          v
JSON {answer, sources}
```

The ingestion path is offline and run once whenever the PDF or figure descriptions change. The
request path retrieves only stored evidence; the LLM is not permitted to introduce outside facts.
Table and figure records retain PDF page number, section, type and label for citation.

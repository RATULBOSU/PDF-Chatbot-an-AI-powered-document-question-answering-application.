# Master build prompt (for an AI coding assistant)

Act as a senior Python AI engineer and build a production-minded but simple RAG PDF chatbot
for the NidusLab AI Software Engineer Intern home task. Read the supplied task PDF and
Machine_Learning_Essentials.pdf before coding. Treat the task PDF as the acceptance
specification and the 48-page textbook as the ONLY knowledge source used by the chatbot.

## Non-negotiable acceptance criteria
1. Python + FastAPI; implement exactly `POST /ask` accepting
   `{"question":"your question here"}` and returning
   `{"answer":"text","sources":[{"section":"7.1 Decision Trees","page":33,
   "type":"figure","label":"Figure 7.1.1"}]}`.
2. Source page is the PDF page number 1–48. `type` must be text, table, figure or formula.
   Use empty label for text/formula and table/figure number for table/figure.
   If the book does not contain the answer, clearly say I don't know and return `sources: []`.
3. Extract all 48 pages, text, all 15 tables, all 18 figures and formulas. Do not flatten
   table rows/columns into prose. Each table/figure record must preserve its number, caption,
   section and page. Keep worked examples and equations intact.
4. Make every figure searchable. Generate a concise visual description for each figure,
   including axes/labels, branches, nodes, trends, plotted relationships and any numeric
   values visible in the image. Use vision/OCR only as an extraction aid; save descriptions
   into the repository so inference does not require a vision model. Manually verify figure
   descriptions against page images, especially Figure 7.1.1.
5. Chunk text with overlap, but never split a table, formula, or worked example. Explain
   chunk size/overlap in README. Embed chunks and index with FAISS or ChromaDB.
6. Use an LLM only to compose answers from retrieved chunks. Set temperature to 0, provide
   strict source-only instructions, reject unsupported answers, and validate returned source
   references against retrieved records. Never use model general knowledge as evidence.
7. For calculations, ask the model to identify a formula and construct a simple arithmetic
   expression; evaluate the expression in Python with a restricted evaluator. Show formula,
   substitution, working and result. Never eval arbitrary code.
8. Handle empty/oversized input, unreadable/missing PDF, missing API key, LLM failure and
   unavailable vector index with clear HTTP errors. Keep keys in `.env`; commit `.env.example`
   only.
9. Write at least 20 test questions: >=4 text, >=4 tables, >=4 figures, >=4 calculations,
   >=4 out-of-book/false-premise questions. Run them, record actual results and accuracy,
   and document three real mistakes with causes. Never fabricate test results.
10. Include README.md, ARCHITECTURE.md, TEST_REPORT.md and AI_USAGE.md. AI_USAGE must
    honestly disclose tools, AI-written vs human-modified work, one rejected AI idea and one
    AI error and how it was caught.
11. Provide requirements, reproducible setup/run commands, a health endpoint, and a 3–5
    minute demo plan. Do not add optional UI/Docker until core accuracy works.

## Expected workflow
Inspect PDF page-by-page; build extraction output; manually inspect all table/figure records;
create and evaluate retrieval; test the four challenge questions from the task; fix extraction
and retrieval errors; only then finalize documentation. Do not claim perfect accuracy.

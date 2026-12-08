from fastapi import FastAPI, HTTPException
from app.schemas import AskRequest, AskResponse
from app.vector_store import Retriever
from app.answer import answer_question
from app.config import TOP_K

app = FastAPI(title="NidusLab PDF Chatbot", version="1.0.0",
              description="Source-grounded QA over Machine Learning Essentials.")
retriever = Retriever()

@app.on_event("startup")
def startup():
    try:
        retriever.load()
    except Exception as exc:
        # Keep API alive so health endpoint/docs remain accessible; /ask reports clear error.
        app.state.startup_error = str(exc)

@app.get("/health")
def health():
    return {"status": "ok", "index_loaded": retriever.index is not None}

@app.post("/ask", response_model=AskResponse)
def ask(payload: AskRequest):
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="Question must not be empty.")
    try:
        if retriever.index is None:
            retriever.load()
        hits = retriever.search(question, k=TOP_K)
        result = answer_question(question, hits)
        return result
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Question answering failed: {type(exc).__name__}: {exc}")

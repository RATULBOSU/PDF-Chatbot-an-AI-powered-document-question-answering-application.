import json
from pathlib import Path
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
from app.config import INDEX_DIR, EMBEDDING_MODEL

class Retriever:
    def __init__(self):
        self.model = SentenceTransformer(EMBEDDING_MODEL)
        self.index = None
        self.docs = []

    def build(self):
        p = Path(INDEX_DIR) / "documents.json"
        if not p.exists():
            raise FileNotFoundError("Run `python -m app.ingest` first.")
        self.docs = json.loads(p.read_text(encoding="utf-8"))
        vectors = self.model.encode([d["text"] for d in self.docs],
                                    normalize_embeddings=True, show_progress_bar=True)
        vectors = np.asarray(vectors, dtype="float32")
        self.index = faiss.IndexFlatIP(vectors.shape[1])
        self.index.add(vectors)
        Path(INDEX_DIR).mkdir(exist_ok=True)
        faiss.write_index(self.index, str(Path(INDEX_DIR) / "index.faiss"))
        print(f"Indexed {len(self.docs)} records.")

    def load(self):
        p = Path(INDEX_DIR)
        docs_file, index_file = p / "documents.json", p / "index.faiss"
        if not docs_file.exists() or not index_file.exists():
            self.build()
        else:
            self.docs = json.loads(docs_file.read_text(encoding="utf-8"))
            self.index = faiss.read_index(str(index_file))

    def search(self, question, k=6):
        if self.index is None:
            self.load()
        q = self.model.encode([question], normalize_embeddings=True)
        scores, ids = self.index.search(np.asarray(q, dtype="float32"), min(k, len(self.docs)))
        return [(self.docs[int(i)], float(s)) for i, s in zip(ids[0], scores[0]) if i >= 0]

if __name__ == "__main__":
    Retriever().build()

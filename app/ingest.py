"""Build a searchable corpus from the 48-page NidusLab reference PDF.
Tables are kept as structured Markdown blocks; figures receive searchable caption,
nearby page text and optional human-written descriptions from data/figure_descriptions.json.
"""
import json, re, hashlib
from pathlib import Path
import fitz
import pdfplumber
from app.config import PDF_PATH, INDEX_DIR

FIGURE_RE = re.compile(r'(?m)^\s*(Figure\s+[A-Z]?\d+(?:\.\d+)*\.(?!\d))\s*(.*?)(?=\n|$)', re.I)
TABLE_RE = re.compile(r'(?m)^\s*(Table\s+(?:[A-Z]\.)?\d+(?:\.\d+)*\.(?!\d))\s*(.*?)(?=\n|$)', re.I)
SECTION_RE = re.compile(r'(?m)^\s*((?:\d+\.)+\d*\s+[A-Z][A-Za-z–-]+[^\n]{0,90}|A\.\d+\s+[A-Z][A-Za-z–-]+[^\n]{0,90})\s*$')

def clean(s: str) -> str:
    s = s.replace("\x00", " ")
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()

def table_to_markdown(rows):
    if not rows:
        return ""
    normalized = []
    width = max((len(r) for r in rows if r), default=0)
    for row in rows:
        row = list(row or []) + [""] * (width - len(row or []))
        cells = [clean(str(c or "")).replace("|", "\\|").replace("\n", " ") for c in row]
        if not any(cells):
            continue
        # Merge wrapped continuation lines into the previous row so multi-line
        # labels/cells remain associated with their original column.
        if normalized and not cells[0].strip():
            for j, cell in enumerate(cells):
                if cell.strip():
                    normalized[-1][j] = (normalized[-1][j] + " " + cell).strip()
        else:
            normalized.append(cells)
    if not normalized:
        return ""
    out = ["| " + " | ".join(normalized[0]) + " |",
           "| " + " | ".join(["---"] * width) + " |"]
    out += ["| " + " | ".join(r) + " |" for r in normalized[1:]]
    return "\n".join(out)

def load_table_overrides():
    path = Path("data/table_overrides.json")
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

def load_figure_notes():
    p = Path("data/figure_descriptions.json")
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))

def page_section(text, current):
    matches = list(SECTION_RE.finditer(text))
    if matches:
        return matches[0].group(1).strip()
    return current or "Unclassified section"

def section_from_label(label, fallback):
    prefix = ".".join(label.replace("Figure ", "").replace("Table ", "").split(".")[:2])
    known = {
        "1.2": "1.2 Data, Features and Targets", "1.3": "1.3 Types of Learning",
        "1.5": "1.5 The Machine Learning Workflow", "2.2": "2.2 Probability and Uncertainty",
        "2.3": "2.3 Optimisation", "3.2": "3.2 Fitting by Least Squares",
        "3.3": "3.3 Flexibility, Underfitting and Overfitting",
        "3.4": "3.4 The Bias–Variance Trade-off", "3.5": "3.5 Regularisation",
        "4.1": "4.1 Logistic Regression", "4.4": "4.4 Generative and Discriminative Approaches",
        "5.2": "5.2 Cross-Validation", "5.3": "5.3 Measuring Classification Performance",
        "5.5": "5.5 Diagnosing Problems", "6.1": "6.1 k-Nearest Neighbours",
        "6.2": "6.2 Naïve Bayes", "7.1": "7.1 Decision Trees",
        "7.2": "7.2 Ensemble Methods", "7.3": "7.3 Support Vector Machines",
        "8.1": "8.1 From Neurons to Networks", "8.2": "8.2 Activation Functions",
        "9.1": "9.1 Clustering", "9.3": "9.3 Dimensionality Reduction",
        "A.1": "A.1 Algorithm Selection Guide"
    }
    return known.get(prefix, fallback)

def make_chunks(text, max_chars=1500, overlap=180):
    # Never split table/formula/figure blocks: those are emitted separately.
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks, buf = [], ""
    for p in paras:
        if len(p) > max_chars:
            if buf:
                chunks.append(buf); buf = ""
            start = 0
            while start < len(p):
                chunks.append(p[start:start+max_chars])
                start += max_chars - overlap
            continue
        if buf and len(buf) + len(p) + 2 > max_chars:
            chunks.append(buf)
            tail = buf[-overlap:] if len(buf) > overlap else buf
            buf = tail + "\n\n" + p
        else:
            buf = (buf + "\n\n" + p).strip()
    if buf:
        chunks.append(buf)
    return chunks

def extract(pdf_path=PDF_PATH):
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}. Put the supplied book at this path.")
    notes = load_figure_notes()
    table_overrides = load_table_overrides()
    docs = []
    current_section = "Front matter"
    with fitz.open(pdf_path) as doc:
        page_texts = [clean(page.get_text("text")) for page in doc]
    # pdfplumber is used separately to preserve table row/column structure.
    with pdfplumber.open(pdf_path) as pdf:
        for idx, page in enumerate(pdf.pages):
            page_no = idx + 1
            raw = page_texts[idx]
            current_section = page_section(raw, current_section)
            # Identify a section heading and maintain it for subsequent pages.
            headings = list(SECTION_RE.finditer(raw))
            if headings:
                current_section = headings[0].group(1).strip()

            table_labels = list(TABLE_RE.finditer(raw))
            tables = []
            if table_labels:
                try:
                    words = page.extract_words()
                    cap_words = [w for w in words if w["text"].startswith("Table") and re.search(r"\d", w["text"])]
                    if cap_words:
                        cap_y = cap_words[0]["top"]
                        line_groups = {}
                        for word in words:
                            line_groups.setdefault(round(word["top"], 1), []).append(word)
                        heading_ys = []
                        for y, line_words in line_groups.items():
                            line = " ".join(w["text"] for w in sorted(line_words, key=lambda z: z["x0"]))
                            if y > cap_y + 15 and re.match(r"^(?:\d+\.\d+|A\.\d+)\s+[A-Z]", line):
                                heading_ys.append(y)
                        y1 = min(heading_ys) - 5 if heading_ys else min(page.height - 10, cap_y + 250)
                        crop = page.crop((45, cap_y + 18, page.width - 10, max(cap_y + 25, y1)))
                        settings = {"vertical_strategy": "text", "horizontal_strategy": "text",
                                    "intersection_tolerance": 5, "snap_tolerance": 3, "join_tolerance": 3}
                        tables = [table_to_markdown(t) for t in (crop.extract_tables(table_settings=settings) or [])]
                        tables = [t for t in tables if t and len(t) > 20]
                except Exception:
                    tables = []
            table_labels = list(TABLE_RE.finditer(raw))
            figure_labels = list(FIGURE_RE.finditer(raw))
            # One labelled table record per caption/page. PDF extractors sometimes split
            # a single visual table into fragments; concatenate them rather than inventing
            # extra table identities.
            if table_labels:
                for table_no, label_match in enumerate(table_labels, 1):
                    label = label_match.group(1).rstrip(".")
                    combined = table_overrides.get(label, "\n\n".join(tables) if tables else "")
                    docs.append({
                        "id": hashlib.sha1(f"{page_no}:table:{label}:{combined}".encode()).hexdigest(),
                        "text": f"STRUCTURED TABLE\n{label}\nSection: {current_section}\nPage: {page_no}\n{combined}\n\nPage table text for cross-check:\n{raw[:2500]}",
                        "section": section_from_label(label, current_section), "page": page_no, "type": "table", "label": label
                    })

            for match in figure_labels:
                label = match.group(1).rstrip(".")
                caption = (match.group(1) + " " + match.group(2)).strip()
                # Page text is indexed alongside caption so figure-specific explanation is retrievable.
                description = notes.get(label, "")
                docs.append({
                    "id": hashlib.sha1(f"{page_no}:figure:{label}".encode()).hexdigest(),
                    "text": (f"FIGURE RECORD\n{label}\nCaption: {caption}\n"
                             f"Visual description: {description or 'No reviewed visual description supplied yet.'}\n"
                             f"Nearby page content:\n{raw[:3500]}"),
                    "section": section_from_label(label, current_section), "page": page_no, "type": "figure", "label": label
                })

            # Keep formula-bearing equations and worked examples as atomic records.
            formula_hits = []
            for para in re.split(r"\n\s*\n", raw):
                if re.search(r"(=|\bsigmoid\b|\bBayes|\bnew weights)", para, re.I) and len(para.strip()) >= 18:
                    formula_hits.append(para.strip())
            for formula_no, formula_text in enumerate(dict.fromkeys(formula_hits), 1):
                docs.append({
                    "id": hashlib.sha1(f"{page_no}:formula:{formula_no}:{formula_text}".encode()).hexdigest(),
                    "text": f"FORMULA / WORKED EXAMPLE\nSection: {current_section}\nPage: {page_no}\n{formula_text}",
                    "section": current_section, "page": page_no, "type": "formula", "label": ""
                })

            # Ordinary text chunks. Keep a full-page fallback if extraction is short.
            prose = raw
            for chunk_no, chunk in enumerate(make_chunks(prose)):
                if len(chunk) < 30:
                    continue
                docs.append({
                    "id": hashlib.sha1(f"{page_no}:text:{chunk_no}:{chunk}".encode()).hexdigest(),
                    "text": chunk, "section": current_section, "page": page_no,
                    "type": "text", "label": ""
                })
    if not docs:
        raise RuntimeError("No content extracted from the PDF.")
    Path(INDEX_DIR).mkdir(parents=True, exist_ok=True)
    Path(INDEX_DIR, "documents.json").write_text(json.dumps(docs, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Extracted {len(docs)} searchable records from {len(page_texts)} pages.")
    print("IMPORTANT: inspect storage/documents.json and compare all tables/figures against the PDF.")
    return docs

if __name__ == "__main__":
    extract()

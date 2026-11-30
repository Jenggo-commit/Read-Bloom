from pathlib import Path
import os
from uuid import uuid4
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from pypdf import PdfReader
import json

ROOT = Path(__file__).parent
DATA = Path(os.environ.get("READ_BLOOM_DATA", str(Path(os.environ.get("LOCALAPPDATA", ROOT)) / "Read Bloom")))
UPLOADS = DATA / "uploads"
BOOKS = DATA / "books"
for folder in (UPLOADS, BOOKS): folder.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Bookworm API", version="0.1.0")

class Progress(BaseModel):
    chapter: int = 1
    offset: int = 0

def book_path(book_id: str) -> Path: return BOOKS / f"{book_id}.json"

def load_books():
    return [json.loads(p.read_text(encoding="utf-8")) for p in BOOKS.glob("*.json")]

def save(book): book_path(book["id"]).write_text(json.dumps(book, ensure_ascii=False, indent=2), encoding="utf-8")

@app.get("/api/health")
def health(): return {"status": "ok"}

@app.get("/api/books")
def books(): return load_books()

@app.get("/api/books/{book_id}")
def get_book(book_id: str):
    if not book_path(book_id).exists(): raise HTTPException(404, "Book not found")
    return json.loads(book_path(book_id).read_text(encoding="utf-8"))

@app.post("/api/books/import")
async def import_pdf(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Please choose a PDF file.")
    raw = await file.read()
    if len(raw) > 30 * 1024 * 1024: raise HTTPException(413, "PDF must be smaller than 30 MB.")
    book_id = uuid4().hex[:10]
    source = UPLOADS / f"{book_id}.pdf"; source.write_bytes(raw)
    try:
        reader = PdfReader(str(source))
        pages = []
        for index, page in enumerate(reader.pages):
            text = (page.extract_text() or "").strip()
            paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
            if not paragraphs and text: paragraphs = [line.strip() for line in text.splitlines() if line.strip()]
            pages.append({"number": index + 1, "title": f"Page {index + 1}", "paragraphs": paragraphs or ["This page contains no extractable text. OCR support can be added for scanned PDFs."]})
        title = Path(file.filename).stem.replace("_", " ").replace("-", " ").title()
        book = {"id": book_id, "title": title, "author": "Imported PDF", "status": "ready", "progress": 0, "pages": len(pages), "chapters": pages}
        save(book); return book
    except Exception as exc:
        source.unlink(missing_ok=True)
        raise HTTPException(400, f"Could not read this PDF: {exc}")

@app.put("/api/books/{book_id}/progress")
def update_progress(book_id: str, progress: Progress):
    book = get_book(book_id); book["progress"] = min(100, round((progress.chapter / max(1, book["pages"])) * 100)); book["currentChapter"] = progress.chapter; save(book); return book

@app.delete("/api/books/{book_id}")
def delete_book(book_id: str):
    if not book_path(book_id).exists(): raise HTTPException(404, "Book not found")
    book_path(book_id).unlink(); (UPLOADS / f"{book_id}.pdf").unlink(missing_ok=True); return {"deleted": True}

app.mount("/assets", StaticFiles(directory=ROOT / "assets"), name="assets")
@app.get("/{path:path}")
def frontend(path: str = ""):
    if path == "reader": return FileResponse(ROOT / "assets" / "reader.html")
    return FileResponse(ROOT / "assets" / "index.html")

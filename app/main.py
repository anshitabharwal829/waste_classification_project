"""FastAPI web app for waste classification."""
import csv
import io
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel

from . import db
from .categories import ALL, BY_ID, public
from .classifier import Classifier

STATIC = Path(__file__).resolve().parent.parent / "static"
MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 40_000_000
LOW_CONFIDENCE = 0.5


@asynccontextmanager
async def lifespan(app):
    db.init()
    app.state.classifier = Classifier()
    yield


app = FastAPI(title="Waste Classifier", lifespan=lifespan)


def load_image(data):
    try:
        image = Image.open(io.BytesIO(data))
        if image.width * image.height > MAX_PIXELS:
            raise HTTPException(413, "Image dimensions are too large.")
        image = ImageOps.exif_transpose(image)  # respect phone camera rotation
        if image.mode in ("RGBA", "LA", "P"):
            image = image.convert("RGBA")
            background = Image.new("RGBA", image.size, "white")
            image = Image.alpha_composite(background, image)
        return image.convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(400, "That file is not a readable image.")


def thumbnail(image):
    small = image.copy()
    small.thumbnail((320, 320))
    buffer = io.BytesIO()
    small.save(buffer, "JPEG", quality=82)
    return buffer.getvalue()


def serialise(row):
    return {
        "id": row["id"], "created": row["created"], "filename": row["filename"],
        "category": row["category"], "confidence": row["confidence"],
        "correction": row["correction"],
    }


@app.get("/api/categories")
def categories():
    return [public(c) for c in ALL]


# Plain `def` so FastAPI runs inference in a worker thread, not the event loop.
@app.post("/api/classify")
def classify(file: UploadFile = File(...)):
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Images must be 10 MB or smaller.")
    image = load_image(data)
    ranked = app.state.classifier.predict(image)
    top, confidence = ranked[0]
    scores = [{"category": c, "score": s} for c, s in ranked]
    filename = (file.filename or "image")[:120]
    row_id = db.add(filename, top, confidence, scores, thumbnail(image))
    return {
        "id": row_id, "filename": filename, "category": top, "confidence": confidence,
        "uncertain": confidence < LOW_CONFIDENCE, "scores": scores,
    }


@app.get("/api/history")
def history():
    rows = db.query("SELECT id, created, filename, category, confidence, correction FROM history ORDER BY id DESC")
    return [serialise(r) for r in rows]


@app.get("/api/history/{item_id}/image")
def history_image(item_id: int):
    rows = db.query("SELECT thumb FROM history WHERE id = ?", (item_id,))
    if not rows:
        raise HTTPException(404, "Not found.")
    return Response(rows[0]["thumb"], media_type="image/jpeg")


class Feedback(BaseModel):
    category: str


@app.post("/api/history/{item_id}/feedback")
def feedback(item_id: int, body: Feedback):
    """Record what the item really was (same as the prediction means 'correct')."""
    if body.category not in BY_ID:
        raise HTTPException(422, "Unknown category.")
    _, changed = db.execute("UPDATE history SET correction = ? WHERE id = ?", (body.category, item_id))
    if not changed:
        raise HTTPException(404, "Not found.")
    return {"ok": True}


@app.delete("/api/history/{item_id}")
def delete_item(item_id: int):
    _, changed = db.execute("DELETE FROM history WHERE id = ?", (item_id,))
    if not changed:
        raise HTTPException(404, "Not found.")
    return {"ok": True}


@app.delete("/api/history")
def clear_history():
    _, changed = db.execute("DELETE FROM history")
    return {"deleted": changed}


def csv_safe(value):
    """Stop spreadsheet apps from running a filename as a formula."""
    return "'" + value if value.startswith(("=", "+", "-", "@", "\t", "\r")) else value


@app.get("/api/export.csv")
def export_csv():
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["id", "created_utc", "filename", "predicted", "confidence", "user_label"])
    for r in db.query("SELECT * FROM history ORDER BY id"):
        writer.writerow([r["id"], r["created"], csv_safe(r["filename"]), r["category"],
                         f"{r['confidence']:.4f}", r["correction"] or ""])
    return Response(buffer.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="waste_history.csv"'})


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")

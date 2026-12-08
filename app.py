"""AgriSathi AI - a local, explainable visual crop screening dashboard."""
from __future__ import annotations

import io
import os
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps, UnidentifiedImageError

from database import add_scan, clear_scans, csv_export, get_stats, init_db, list_scans
from demo_engine import DEMO_SCENARIOS, demo_result, scenario_list
from recommendations import care_advice
from translations import TRANSLATIONS

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
UPLOADS = ROOT / "uploads"
UPLOADS.mkdir(exist_ok=True)
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}

@asynccontextmanager
async def lifespan(_: FastAPI):
    UPLOADS.mkdir(exist_ok=True)
    init_db()
    yield


app = FastAPI(title="AgriSathi AI", docs_url=None, redoc_url=None, lifespan=lifespan)
app.mount("/assets", StaticFiles(directory=ASSETS), name="assets")
app.mount("/uploads", StaticFiles(directory=UPLOADS), name="uploads")


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(ASSETS / "index.html")


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "service": "AgriSathi AI", "mode": "offline rule-based visual analysis"}


@app.get("/api/bootstrap")
def bootstrap() -> dict:
    return {
        "translations": TRANSLATIONS,
        "advice": care_advice(),
        "demos": scenario_list(),
        "stats": get_stats(),
    }


def _percent(value: np.ndarray, eligible: np.ndarray) -> float:
    denominator = int(eligible.sum()) or 1
    return round(float((value & eligible).sum()) * 100 / denominator, 1)


def analyze_image(image: Image.Image) -> tuple[dict, Image.Image]:
    """Classify broad visible colour regions, never a disease or crop identity."""
    image = ImageOps.exif_transpose(image).convert("RGB")
    image.thumbnail((1200, 1200))
    pixels = np.asarray(image).astype(np.int16)
    r, g, b = pixels[..., 0], pixels[..., 1], pixels[..., 2]
    brightness = (r + g + b) / 3

    # Very bright / almost colourless background pixels are not treated as foliage.
    eligible = ~((brightness > 238) & (np.maximum.reduce([r, g, b]) - np.minimum.reduce([r, g, b]) < 18))
    dark = brightness < 62
    green = (g > r * 1.12) & (g > b * 1.05) & (g > 55) & ~dark
    yellow = (r > 105) & (g > 90) & (b < g * 0.76) & (np.abs(r - g) < 85) & ~dark
    brown = (r > 65) & (g > 32) & (r > g * 1.18) & (g > b * 1.08) & ~dark
    # Avoid counting a colour in more than one explanatory band.
    yellow &= ~green
    brown &= ~(green | yellow)
    dark &= ~green
    percentages = {"green": _percent(green, eligible), "yellow": _percent(yellow, eligible),
                   "brown": _percent(brown, eligible), "dark": _percent(dark, eligible)}

    symptoms: list[str] = []
    if percentages["yellow"] >= 8:
        symptoms.append("Visible yellowing or pale regions")
    if percentages["brown"] >= 7:
        symptoms.append("Visible brown / dry-looking regions")
    if percentages["dark"] >= 10:
        symptoms.append("Visible dark regions or shadows")
    if not symptoms and percentages["green"] >= 35:
        symptoms.append("Image contains mostly green-looking regions")
    if not symptoms:
        symptoms.append("No strong colour pattern was detected")

    concerning = percentages["yellow"] + percentages["brown"] + percentages["dark"]
    if eligible.sum() < pixels.shape[0] * pixels.shape[1] * 0.08:
        result, confidence = "Unable to identify", "Low"
        observation = "The image has too little visible plant detail for a useful colour estimate."
    elif concerning >= 18:
        result, confidence = "Uncertain result — visible discoloration", "Low"
        observation = "Some colour patterns may indicate stress, aging, damage, shadows, or disease. This visual estimate cannot identify the cause."
    else:
        result, confidence = "Uncertain result — mostly green-looking", "Low"
        observation = "The image appears mostly green by colour. This does not confirm crop health or rule out disease."

    overlay = pixels.copy()
    # Gentle false colours make broad regions inspectable without hiding the original.
    for mask, color in ((green, (45, 190, 95)), (yellow, (248, 190, 35)), (brown, (186, 101, 48)), (dark, (104, 68, 149))):
        overlay[mask] = (overlay[mask] * 0.48 + np.asarray(color) * 0.52).astype(np.int16)
    return {
        "result": result, "confidence": confidence, "observation": observation,
        "warning": "Colour regions are an explainable visual estimate only. They cannot identify crop species or confirm a plant disease.",
        "percentages": percentages, "symptoms": symptoms,
    }, Image.fromarray(overlay.astype(np.uint8), "RGB")


def _save_images(raw: bytes, original_name: str) -> tuple[str, Image.Image]:
    suffix = Path(original_name).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(415, "Please upload a JPG, JPEG, or PNG image.")
    try:
        source = Image.open(io.BytesIO(raw))
        source.verify()
        source = Image.open(io.BytesIO(raw))
        source.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise HTTPException(415, "The uploaded file is not a valid readable image.") from exc
    token = uuid.uuid4().hex
    clean_image = ImageOps.exif_transpose(source).convert("RGB")
    original_file = f"{token}_original.jpg"
    clean_image.save(UPLOADS / original_file, "JPEG", quality=90, optimize=True)
    return original_file, clean_image


@app.post("/api/analyze")
async def analyze(
    image: UploadFile | None = File(default=None),
    crop_name: str = Form(default=""),
    demo_scenario: str = Form(default=""),
) -> dict:
    if demo_scenario:
        if demo_scenario not in DEMO_SCENARIOS:
            raise HTTPException(400, "Unknown demo scenario.")
        result = demo_result(demo_scenario)
        result["id"] = add_scan(result["crop_name"], result["image_name"], result["result"], result["confidence"], True, result)
        return result
    if image is None or not image.filename:
        raise HTTPException(400, "Choose an image or an illustrative demo scenario.")
    raw = await image.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "The image is larger than the 10 MB limit.")
    if not raw:
        raise HTTPException(400, "The uploaded image is empty.")
    original_file, decoded = _save_images(raw, image.filename)
    analysis, overlay = analyze_image(decoded)
    overlay_file = original_file.replace("_original.jpg", "_overlay.jpg")
    overlay.save(UPLOADS / overlay_file, "JPEG", quality=90, optimize=True)
    crop = crop_name.strip()[:80] or "Unknown crop"
    result = {
        **analysis, "crop_name": crop, "image_name": Path(image.filename).name[:180], "is_demo": False,
        "original_url": f"/uploads/{original_file}", "overlay_url": f"/uploads/{overlay_file}",
    }
    result["id"] = add_scan(crop, result["image_name"], result["result"], result["confidence"], False, result)
    return result


@app.get("/api/history")
def history() -> dict:
    return {"scans": list_scans(), "stats": get_stats()}


@app.get("/api/history/export")
def export_history() -> PlainTextResponse:
    return PlainTextResponse(csv_export(), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=agrisathi-scan-history.csv"})


@app.delete("/api/history")
def delete_history() -> dict:
    clear_scans()
    return {"ok": True, "stats": get_stats()}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="127.0.0.1", port=int(os.getenv("PORT", "8000")), reload=False)

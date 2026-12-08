# AgriSathi AI

**Smart Farming. Healthier Crops. Better Tomorrow.**

AgriSathi AI is an offline, local agriculture dashboard for a college tech-fest project. It accepts JPG/JPEG/PNG images of **any crop** and performs explainable colour-region screening with Pillow and NumPy. It does not use an external API, cloud service, trained disease model, or API key.

> Important: This project is a rule-based visual aid, not a plant-disease diagnostic system. It intentionally returns an uncertain result when an image cannot support a reliable conclusion. Confirm disease and treatment choices with a qualified local agricultural expert.

## Features

- Responsive green-themed dashboard, sidebar navigation, live scan statistics, and English/Bengali UI toggle.
- Universal image upload with preview, drag/drop, format checks, and a 10 MB limit.
- Explainable visual analysis of green, yellow, brown, and dark image regions plus a transparent-colour overlay.
- Clearly labelled educational demo scenarios for tomato, potato, and rice. Demo results are never presented as uploaded-image analyses.
- Bilingual, safety-first crop-care advisor with no pesticide dose recommendations.
- SQLite scan history, CSV download, confirmation before clearing history, and printable scan reports.
- Fully local FastAPI backend with the requested endpoints.

## Requirements

- macOS (tested design target: MacBook Air)
- Python 3.11 or later
- Internet is only needed once to install the Python packages. The running app is local/offline.

## Setup and launch

Open Terminal in this project folder and run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt
python3 app.py
```

Then open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.

To stop the server, press `Control + C` in Terminal.

## Quick testing checklist

1. Open the dashboard and verify the language button changes visible UI text.
2. Use **Crop Scanner** and upload any JPG, JPEG, or PNG under 10 MB. Optionally enter a crop name.
3. Confirm that original/overlay images, visible-colour percentages, uncertainty warning, and printable report appear.
4. Try a card in **Illustrative demo mode**. It should say it is a demo and not image analysis.
5. Visit **Scan History**, download the CSV, then test Clear History (a confirmation dialog appears).
6. Verify backend status at [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health).

## Project structure

```text
app.py                 FastAPI app and explainable image analysis
database.py            SQLite history helper
demo_engine.py         Explicitly illustrative teaching scenarios
recommendations.py     Safety-first bilingual care content
translations.py        English/Bengali UI strings
assets/
  index.html           Dashboard markup
  style.css            Responsive local styles
  app.js               Vanilla JavaScript application
  logo.svg             Local project logo
uploads/               Runtime-created processed images (not source code)
agrisathi.db           Runtime-created local SQLite database
```

## API endpoints

- `GET /` — dashboard
- `GET /api/health` — simple service health status
- `GET /api/bootstrap` — dashboard setup data, translations, demos, and stats
- `POST /api/analyze` — multipart image analysis (`image`, optional `crop_name`) or illustrative `demo_scenario`
- `GET /api/history` — latest saved scans
- `GET /api/history/export` — CSV history file
- `DELETE /api/history` — clears saved scan records

## How the image estimate works

The uploaded image is decoded locally. NumPy classifies broad RGB relationships into visible green, yellow, brown, and dark regions, excluding a very bright neutral background when possible. A matching overlay is generated so the estimate can be inspected. Light, shadows, soil, camera colour, old leaves, and non-leaf objects can all affect the result. Therefore the app never claims to identify an unknown crop or diagnose a disease from these rules.

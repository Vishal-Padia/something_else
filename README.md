# DocVerifier - AI-Powered Document Forgery Detection

A multi-agent forensic analysis platform that detects forged, tampered, or counterfeit documents using computer vision, OCR, metadata analysis, and AI.

## Features

- **5 AI Agents** analyze every document: Vision, OCR, Metadata/ELA, Signature, and Verdict
- **Indian Document Validation** - Aadhaar (Verhoeff checksum), PAN, Driving License, Passport MRZ, Voter ID
- **5 Forensic Heatmaps** - Edge detection, ELA, noise patterns, luminance gradients, FFT frequency analysis
- **PDF Support** - Multi-page analysis with per-page verdicts
- **Blockchain Hashing** - SHA-256 fingerprint for document integrity
- **Downloadable Reports** - Professional PDF reports with QR code verification

## Prerequisites

- **Python 3.9+**
- **Node.js 18+** (for Flowise)
- **Tesseract OCR** (for text extraction)

## What The Repo Does

The core analysis flow is:

1. Upload an image or PDF document.
2. Generate a SHA-256 fingerprint for integrity tracking.
3. Run multiple agents:
   - Vision analysis through Flowise
   - OCR and Indian document validation
   - Metadata and Error Level Analysis
   - Signature and seal analysis
4. Combine all agent outputs into a final verdict.
5. Store the analysis so the admin dashboard can show metrics and recent scans.

The original `app.py` is still the Streamlit UI. The new FastAPI app in `main.py` turns the repo into a backend-driven document management dashboard with persistent scan history.

## Setup

### 1. Install Python dependencies

```bash
cd "Hackthon Project"
pip install -r requirements.txt
```

### 2. Install Tesseract OCR

**macOS:**
```bash
brew install tesseract
brew install tesseract-lang   # optional: Hindi + other languages
```

**Ubuntu/Debian:**
```bash
sudo apt install tesseract-ocr tesseract-ocr-hin
```

**Windows:**
Download the installer from [UB Mannheim](https://github.com/UB-Mannheim/tesseract/wiki) and add to PATH.

### 3. Set up Flowise (AI Backend)

Flowise provides the Vision LLM and Verdict agents.

```bash
npx flowise start
```

This starts Flowise at `http://localhost:3000`. Then:

1. Open `http://localhost:3000` in your browser
2. Go to **Chatflows** > **Import**
3. Import the `(Flowise)ExportData.json` file from this project
4. The chatflow IDs in `run_all.py` and `signature_agent.py` should match your imported flows. Update them if different.

### 4. Run the FastAPI app

```bash
uvicorn main:app --reload
```

The dashboard opens at `http://localhost:8000`.

### Optional: run the legacy Streamlit app

```bash
streamlit run app.py
```

The original Streamlit interface opens at `http://localhost:8501`.

## Usage

1. Upload a document (JPG, PNG, WebP, or PDF)
2. Click **Run Forensic Analysis**
3. View the verdict, agent reports, and confidence score
4. Click **Generate Heatmaps** for visual forensic analysis
5. Download the full PDF forensic report

## Project Structure

```
.
├── app.py                  # Legacy Streamlit dashboard
├── main.py                 # FastAPI app entry point
├── database.py             # SQLite persistence for dashboard metrics
├── services.py             # Backend service layer wrapping the agents
├── run_all.py              # Orchestrator - runs all 5 agents
├── blockchain_agent.py     # SHA-256 document hashing
├── ocr_agent.py            # Multi-language OCR + Indian doc validation
├── metadata_agent.py       # EXIF + Error Level Analysis
├── signature_agent.py      # Signature/seal forensics via Flowise
├── Heatmap.py              # 5 forensic heatmap generators
├── pdf_agent.py            # PDF page extraction + per-page analysis
├── report_exporter.py      # PDF report generation with QR codes
├── templates/index.html    # FastAPI-served admin dashboard
├── static/style.css        # Dashboard styles
├── static/app.js           # Dashboard frontend logic
└── (Flowise)ExportData.json # Flowise chatflow configuration
```

## Troubleshooting

| Issue | Fix |
|---|---|
| Flowise not connecting | Run `npx flowise start` and check `http://localhost:3000` |
| Tesseract not found | Install via `brew install tesseract` (macOS) or `apt install tesseract-ocr` (Linux) |
| PDF upload fails | Run `pip install pymupdf` |
| Report export fails | Run `pip install reportlab qrcode` |
| Hindi OCR missing | Install Hindi language pack: `brew install tesseract-lang` or `apt install tesseract-ocr-hin` |

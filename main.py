import json
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

import database
from services import analyze_uploaded_file, compute_dashboard_metrics, normalize_scan_record, serialize_analysis_row


BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

app = FastAPI(title="DocVerifier Admin Dashboard")
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@app.on_event("startup")
def startup() -> None:
    database.init_db()


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/dashboard")
def dashboard() -> dict:
    rows = database.list_analyses(limit=200)
    metrics = compute_dashboard_metrics(rows)
    recent_documents = [serialize_analysis_row(row) for row in rows[:10]]
    return {"metrics": metrics, "recent_documents": recent_documents}


@app.get("/api/analyses")
def analyses(limit: int = 25) -> dict:
    rows = database.list_analyses(limit=limit)
    return {"items": [serialize_analysis_row(row) for row in rows]}


@app.get("/api/analyses/{analysis_id}")
def analysis_detail(analysis_id: int) -> dict:
    row = database.get_analysis(analysis_id)
    if not row:
        raise HTTPException(status_code=404, detail="Analysis not found")

    payload = serialize_analysis_row(row)
    payload["report"] = json.loads(row["report_json"])
    return payload


@app.post("/api/analyze")
async def analyze(file: UploadFile = File(...)) -> dict:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename")

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    try:
        report = analyze_uploaded_file(file.filename, file_bytes)
        record = normalize_scan_record(
            filename=file.filename,
            file_type=file.content_type or "application/octet-stream",
            file_size=len(file_bytes),
            report=report,
        )
        analysis_id = database.insert_analysis(record)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    row = database.get_analysis(analysis_id)
    response = serialize_analysis_row(row)
    response["report"] = report
    return response

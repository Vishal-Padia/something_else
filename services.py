import os
import tempfile
from datetime import datetime, timezone
from typing import Any

FORGED_VERDICTS = {"FORGED", "TAMPERED", "FAKE"}
SUSPICIOUS_VERDICTS = {"SUSPICIOUS", "POSSIBLY_FORGED"}
GENUINE_VERDICTS = {"GENUINE", "AUTHENTIC"}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def normalize_scan_record(filename: str, file_type: str, file_size: int, report: dict[str, Any]) -> dict[str, Any]:
    verdict = report.get("final_verdict", {}) if "final_verdict" in report else {}
    overall_pdf_verdict = report.get("overall_verdict")

    if verdict:
        verdict_text = verdict.get("verdict", "UNKNOWN")
        confidence = verdict.get("confidence_percentage", 0)
        risk_level = verdict.get("risk_level", "UNKNOWN")
    else:
        verdict_text = overall_pdf_verdict or "UNKNOWN"
        confidence = _pdf_confidence(report)
        risk_level = _pdf_risk_level(verdict_text)

    return {
        "document_name": filename,
        "file_type": file_type,
        "file_size_bytes": file_size,
        "document_hash": report.get("document_hash"),
        "verdict": verdict_text,
        "confidence_percentage": confidence,
        "risk_level": risk_level,
        "suspicious": verdict_text not in GENUINE_VERDICTS,
        "page_count": report.get("page_count", 1),
        "created_at": utc_now_iso(),
        "report": report,
    }


def analyze_uploaded_file(filename: str, file_bytes: bytes) -> dict[str, Any]:
    suffix = os.path.splitext(filename)[1].lower() or ".bin"

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name

    try:
        if suffix == ".pdf":
            import blockchain_agent
            import pdf_agent

            report = pdf_agent.analyze_pdf(tmp_path)
            report["document_hash"] = blockchain_agent.generate_document_hash(file_bytes)
            _cleanup_pdf_temp_files(report)
            return report
        import run_all

        return run_all.analyze_document(tmp_path)
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def compute_dashboard_metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    total_documents = len(rows)
    genuine_documents = 0
    suspicious_documents = 0
    forged_documents = 0
    average_confidence = 0.0
    avg_pages = 0.0

    if rows:
        average_confidence = round(
            sum(float(row.get("confidence_percentage", 0) or 0) for row in rows) / total_documents,
            1,
        )
        avg_pages = round(
            sum(int(row.get("page_count", 1) or 1) for row in rows) / total_documents,
            1,
        )

    for row in rows:
        verdict = str(row.get("verdict", "UNKNOWN")).upper()
        if verdict in GENUINE_VERDICTS:
            genuine_documents += 1
        elif verdict in FORGED_VERDICTS:
            forged_documents += 1
        else:
            suspicious_documents += 1

    return {
        "total_documents": total_documents,
        "genuine_documents": genuine_documents,
        "suspicious_documents": suspicious_documents,
        "forged_documents": forged_documents,
        "average_confidence": average_confidence,
        "average_page_count": avg_pages,
    }


def serialize_analysis_row(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"],
        "document_name": row["document_name"],
        "file_type": row["file_type"],
        "file_size_bytes": row["file_size_bytes"],
        "document_hash": row["document_hash"],
        "verdict": row["verdict"],
        "confidence_percentage": row["confidence_percentage"],
        "risk_level": row["risk_level"],
        "suspicious": bool(row["suspicious"]),
        "page_count": row["page_count"],
        "created_at": row["created_at"],
    }


def _pdf_confidence(report: dict[str, Any]) -> float:
    pages = report.get("page_results", [])
    if not pages:
        return 0
    return round(sum(page.get("confidence_percentage", 0) for page in pages) / len(pages), 1)


def _pdf_risk_level(verdict_text: str) -> str:
    verdict = str(verdict_text).upper()
    if verdict in GENUINE_VERDICTS:
        return "LOW"
    if verdict in SUSPICIOUS_VERDICTS:
        return "MEDIUM"
    if verdict in FORGED_VERDICTS:
        return "HIGH"
    return "UNKNOWN"


def _cleanup_pdf_temp_files(report: dict[str, Any]) -> None:
    for path in report.get("temp_image_paths", []):
        if path and os.path.exists(path):
            os.unlink(path)

    for page in report.get("page_results", []):
        if "temp_image_path" in page:
            page["temp_image_path"] = None

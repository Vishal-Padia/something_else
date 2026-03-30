# app.py
# DocVerifier — AI-Powered Document Forensic Analysis Dashboard
# Run with: streamlit run app.py

import streamlit as st
import json
import os
import tempfile
import io
import time
from datetime import datetime
from PIL import Image
import blockchain_agent
from run_all import main as run_full_pipeline

# ════════════════════════════════════════════════════════════
#  PAGE CONFIG
# ════════════════════════════════════════════════════════════

st.set_page_config(
    page_title="DocVerifier - AI Document Forensics",
    page_icon="assets/logo.png" if os.path.exists("assets/logo.png") else "🛡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ════════════════════════════════════════════════════════════
#  SESSION STATE DEFAULTS
# ════════════════════════════════════════════════════════════

for key, default in {
    "is_pdf": False,
    "last_report": None,
    "last_tmp_path": None,
    "pdf_report": None,
    "analysis_history": [],
    "analysis_running": False,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# ════════════════════════════════════════════════════════════
#  DESIGN SYSTEM — CSS
# ════════════════════════════════════════════════════════════

st.markdown("""
<style>
/* ── Reset ────────────────────────────────────────── */
#MainMenu, footer, header {visibility: hidden;}
.block-container {
    padding: 1rem 2rem 2rem 2rem !important;
    max-width: 1400px;
}

/* ── Root Variables ───────────────────────────────── */
:root {
    --navy: #0a0f1e;
    --navy-light: #111936;
    --navy-mid: #1a2444;
    --accent: #6c5ce7;
    --accent-light: #a29bfe;
    --accent-glow: rgba(108, 92, 231, 0.15);
    --green: #00b894;
    --green-bg: rgba(0, 184, 148, 0.08);
    --orange: #fdcb6e;
    --orange-bg: rgba(253, 203, 110, 0.08);
    --red: #ff6b6b;
    --red-bg: rgba(255, 107, 107, 0.08);
    --text-primary: #e2e8f0;
    --text-secondary: #94a3b8;
    --text-muted: #64748b;
    --surface: #111936;
    --surface-border: rgba(255,255,255,0.06);
    --surface-hover: #1a2444;
    --radius: 12px;
    --radius-sm: 8px;
    --shadow: 0 4px 24px rgba(0,0,0,0.3);
}

.stApp {
    background: linear-gradient(145deg, #070b16 0%, #0d1224 50%, #0f1629 100%);
    color: var(--text-primary);
}

/* ── Sidebar ──────────────────────────────────────── */
[data-testid="stSidebar"] {
    background: var(--navy) !important;
    border-right: 1px solid var(--surface-border) !important;
}
[data-testid="stSidebar"] * {
    color: var(--text-secondary) !important;
}
[data-testid="stSidebar"] .stMarkdown h1,
[data-testid="stSidebar"] .stMarkdown h2,
[data-testid="stSidebar"] .stMarkdown h3 {
    color: var(--text-primary) !important;
    font-size: 11px !important;
    font-weight: 700 !important;
    text-transform: uppercase !important;
    letter-spacing: 0.14em !important;
    margin: 20px 0 8px 0 !important;
}
[data-testid="stSidebar"] hr {
    border-color: var(--surface-border) !important;
}
[data-testid="stSidebar"] .stSuccess > div {
    background: rgba(0,184,148,0.1) !important;
    color: var(--green) !important;
    border-color: rgba(0,184,148,0.3) !important;
    border-radius: var(--radius-sm) !important;
}
[data-testid="stSidebar"] .stError > div {
    background: rgba(255,107,107,0.1) !important;
    color: var(--red) !important;
    border-color: rgba(255,107,107,0.3) !important;
    border-radius: var(--radius-sm) !important;
}
[data-testid="stSidebar"] .stWarning > div {
    background: rgba(253,203,110,0.1) !important;
    color: var(--orange) !important;
    border-color: rgba(253,203,110,0.3) !important;
    border-radius: var(--radius-sm) !important;
}

/* ── Glass Card ───────────────────────────────────── */
.glass-card {
    background: linear-gradient(135deg, rgba(17,25,54,0.9) 0%, rgba(26,36,68,0.7) 100%);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1px solid var(--surface-border);
    border-radius: var(--radius);
    padding: 20px 24px;
    margin-bottom: 16px;
    transition: border-color 0.2s;
}
.glass-card:hover {
    border-color: rgba(108,92,231,0.3);
}

/* ── Stat Card ────────────────────────────────────── */
.stat-card {
    background: linear-gradient(135deg, rgba(17,25,54,0.95), rgba(26,36,68,0.8));
    border: 1px solid var(--surface-border);
    border-radius: var(--radius);
    padding: 20px;
    text-align: center;
    position: relative;
    overflow: hidden;
}
.stat-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
    border-radius: var(--radius) var(--radius) 0 0;
}
.stat-card.accent::before { background: var(--accent); }
.stat-card.green::before  { background: var(--green); }
.stat-card.orange::before { background: var(--orange); }
.stat-card.red::before    { background: var(--red); }
.stat-value {
    font-size: 32px;
    font-weight: 800;
    letter-spacing: -0.02em;
    margin: 4px 0;
}
.stat-value.accent { color: var(--accent-light); }
.stat-value.green  { color: var(--green); }
.stat-value.orange { color: var(--orange); }
.stat-value.red    { color: var(--red); }
.stat-label {
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    color: var(--text-muted);
}
.stat-sub {
    font-size: 11px;
    color: var(--text-muted);
    margin-top: 4px;
}

/* ── Hero Header ──────────────────────────────────── */
.hero-header {
    display: flex;
    align-items: center;
    gap: 16px;
    margin-bottom: 8px;
}
.hero-logo {
    width: 48px; height: 48px;
    background: linear-gradient(135deg, var(--accent), #8b5cf6);
    border-radius: 14px;
    display: flex; align-items: center; justify-content: center;
    font-size: 24px;
    box-shadow: 0 4px 20px rgba(108,92,231,0.3);
    flex-shrink: 0;
}
.hero-title {
    font-size: 28px;
    font-weight: 800;
    background: linear-gradient(135deg, #e2e8f0, #a29bfe);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    letter-spacing: -0.03em;
    line-height: 1.1;
}
.hero-subtitle {
    font-size: 13px;
    color: var(--text-muted);
    margin-top: 2px;
}

/* ── Section Headers ──────────────────────────────── */
.section-header {
    font-size: 13px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    color: var(--text-muted);
    margin: 28px 0 14px 0;
    padding-bottom: 8px;
    border-bottom: 1px solid var(--surface-border);
    display: flex;
    align-items: center;
    gap: 8px;
}
.section-header .dot {
    width: 6px; height: 6px;
    border-radius: 50%;
    background: var(--accent);
    display: inline-block;
}

/* ── Agent Card ───────────────────────────────────── */
.agent-card {
    background: linear-gradient(135deg, rgba(17,25,54,0.95), rgba(26,36,68,0.8));
    border: 1px solid var(--surface-border);
    border-radius: var(--radius);
    padding: 18px 20px;
    margin-bottom: 12px;
    display: flex;
    align-items: flex-start;
    gap: 14px;
    transition: all 0.2s;
}
.agent-card:hover {
    border-color: rgba(108,92,231,0.25);
    transform: translateY(-1px);
    box-shadow: 0 6px 20px rgba(0,0,0,0.2);
}
.agent-icon {
    width: 42px; height: 42px;
    border-radius: 10px;
    display: flex; align-items: center; justify-content: center;
    font-size: 20px;
    flex-shrink: 0;
}
.agent-icon.vision    { background: rgba(108,92,231,0.15); }
.agent-icon.ocr       { background: rgba(0,184,148,0.15); }
.agent-icon.metadata  { background: rgba(253,203,110,0.15); }
.agent-icon.signature { background: rgba(255,107,107,0.15); }
.agent-icon.blockchain{ background: rgba(99,179,237,0.15); }
.agent-body { flex: 1; min-width: 0; }
.agent-phase {
    font-size: 10px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: var(--text-muted);
}
.agent-name {
    font-size: 15px;
    font-weight: 700;
    color: var(--text-primary);
    margin: 2px 0;
}
.agent-desc {
    font-size: 12px;
    color: var(--text-secondary);
}

/* ── Badges ───────────────────────────────────────── */
.badge {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 10px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    white-space: nowrap;
}
.badge-pass       { background: var(--green-bg); color: var(--green); border: 1px solid rgba(0,184,148,0.2); }
.badge-suspicious { background: var(--orange-bg); color: var(--orange); border: 1px solid rgba(253,203,110,0.2); }
.badge-forged     { background: var(--red-bg); color: var(--red); border: 1px solid rgba(255,107,107,0.2); }
.badge-info       { background: var(--accent-glow); color: var(--accent-light); border: 1px solid rgba(108,92,231,0.2); }
.badge-hash       { background: rgba(99,179,237,0.1); color: #63b3ed; border: 1px solid rgba(99,179,237,0.2); }

/* ── Verdict Banners ──────────────────────────────── */
.verdict-banner {
    border-radius: var(--radius);
    padding: 24px 28px;
    text-align: center;
    position: relative;
    overflow: hidden;
    margin-bottom: 16px;
}
.verdict-banner::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0; bottom: 0;
    opacity: 0.05;
    background: radial-gradient(ellipse at center, currentColor, transparent 70%);
}
.verdict-genuine {
    background: linear-gradient(135deg, rgba(0,184,148,0.12), rgba(0,184,148,0.04));
    border: 1px solid rgba(0,184,148,0.3);
    color: var(--green);
}
.verdict-suspicious {
    background: linear-gradient(135deg, rgba(253,203,110,0.12), rgba(253,203,110,0.04));
    border: 1px solid rgba(253,203,110,0.3);
    color: var(--orange);
}
.verdict-forged {
    background: linear-gradient(135deg, rgba(255,107,107,0.12), rgba(255,107,107,0.04));
    border: 1px solid rgba(255,107,107,0.3);
    color: var(--red);
}
.verdict-icon { font-size: 36px; margin-bottom: 8px; }
.verdict-text {
    font-size: 24px;
    font-weight: 800;
    letter-spacing: 0.04em;
}
.verdict-conf {
    font-size: 14px;
    margin-top: 6px;
    opacity: 0.8;
}

/* ── Confidence Gauge ─────────────────────────────── */
.gauge-container {
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: 12px;
}
.gauge-ring {
    width: 120px; height: 120px;
    border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    position: relative;
}
.gauge-inner {
    width: 90px; height: 90px;
    border-radius: 50%;
    background: var(--navy);
    display: flex; align-items: center; justify-content: center;
    flex-direction: column;
}
.gauge-value {
    font-size: 28px;
    font-weight: 800;
    letter-spacing: -0.02em;
}
.gauge-label {
    font-size: 9px;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: var(--text-muted);
}

/* ── Hash Box ─────────────────────────────────────── */
.hash-box {
    font-family: 'JetBrains Mono', 'Fira Code', 'Courier New', monospace;
    font-size: 11px;
    background: rgba(0,0,0,0.3);
    padding: 12px 16px;
    border-radius: var(--radius-sm);
    border: 1px solid var(--surface-border);
    word-break: break-all;
    color: #63b3ed;
    letter-spacing: 0.02em;
}

/* ── Progress Steps ───────────────────────────────── */
.scan-steps {
    display: flex;
    align-items: center;
    gap: 0;
    margin: 16px 0;
    padding: 0 8px;
}
.scan-step {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 11px;
    font-weight: 600;
    color: var(--text-muted);
    padding: 8px 14px;
    border-radius: 6px;
    white-space: nowrap;
}
.scan-step.done {
    color: var(--green);
    background: var(--green-bg);
}
.scan-step.active {
    color: var(--accent-light);
    background: var(--accent-glow);
    animation: pulse-step 1.5s ease-in-out infinite;
}
.scan-connector {
    width: 24px;
    height: 2px;
    background: var(--surface-border);
    flex-shrink: 0;
}
.scan-connector.done { background: var(--green); }

@keyframes pulse-step {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.6; }
}

/* ── Upload Area ──────────────────────────────────── */
[data-testid="stFileUploader"] {
    background: rgba(17,25,54,0.6) !important;
    border: 2px dashed rgba(108,92,231,0.3) !important;
    border-radius: var(--radius) !important;
    transition: all 0.3s !important;
}
[data-testid="stFileUploader"]:hover {
    border-color: var(--accent) !important;
    background: rgba(108,92,231,0.05) !important;
}
[data-testid="stFileUploader"] * {
    color: var(--text-secondary) !important;
}

/* ── Buttons ──────────────────────────────────────── */
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, var(--accent), #8b5cf6) !important;
    border: none !important;
    border-radius: var(--radius-sm) !important;
    font-weight: 700 !important;
    letter-spacing: 0.04em !important;
    color: white !important;
    padding: 10px 24px !important;
    box-shadow: 0 4px 16px rgba(108,92,231,0.3) !important;
    transition: all 0.2s !important;
}
.stButton > button[kind="primary"]:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 6px 24px rgba(108,92,231,0.4) !important;
}
.stButton > button {
    border-radius: var(--radius-sm) !important;
    border-color: var(--surface-border) !important;
    color: var(--text-secondary) !important;
    background: var(--surface) !important;
}

/* ── Expanders ────────────────────────────────────── */
[data-testid="stExpander"] {
    border: 1px solid var(--surface-border) !important;
    border-radius: var(--radius) !important;
    background: rgba(17,25,54,0.6) !important;
    margin-bottom: 8px !important;
}
[data-testid="stExpander"] summary {
    font-weight: 600 !important;
    color: var(--text-primary) !important;
    font-size: 13px !important;
}
[data-testid="stExpander"] * {
    color: var(--text-secondary) !important;
}

/* ── Metrics ──────────────────────────────────────── */
[data-testid="stMetric"] {
    background: var(--surface) !important;
    border: 1px solid var(--surface-border) !important;
    border-radius: var(--radius-sm) !important;
    padding: 14px 16px !important;
}
[data-testid="stMetric"] label { color: var(--text-muted) !important; }
[data-testid="stMetric"] [data-testid="stMetricValue"] { color: var(--text-primary) !important; }

/* ── Progress Bar ─────────────────────────────────── */
[data-testid="stProgressBar"] > div > div {
    background: linear-gradient(90deg, var(--accent), #8b5cf6, var(--accent-light)) !important;
    border-radius: 99px !important;
}

/* ── Tabs ─────────────────────────────────────────── */
button[data-baseweb="tab"] {
    font-size: 12px !important;
    font-weight: 600 !important;
    color: var(--text-muted) !important;
}
button[data-baseweb="tab"][aria-selected="true"] {
    color: var(--accent-light) !important;
    border-bottom-color: var(--accent) !important;
}

/* ── Info/Warning/Error Boxes ─────────────────────── */
.stInfo > div    { background: rgba(108,92,231,0.1) !important; border-color: rgba(108,92,231,0.3) !important; color: var(--accent-light) !important; border-radius: var(--radius-sm) !important; }
.stSuccess > div { background: var(--green-bg) !important; border-color: rgba(0,184,148,0.3) !important; color: var(--green) !important; border-radius: var(--radius-sm) !important; }
.stWarning > div { background: var(--orange-bg) !important; border-color: rgba(253,203,110,0.3) !important; color: var(--orange) !important; border-radius: var(--radius-sm) !important; }
.stError > div   { background: var(--red-bg) !important; border-color: rgba(255,107,107,0.3) !important; color: var(--red) !important; border-radius: var(--radius-sm) !important; }

/* ── Document Table ───────────────────────────────── */
.doc-table {
    width: 100%;
    border-collapse: separate;
    border-spacing: 0;
    font-size: 12px;
    border-radius: var(--radius);
    overflow: hidden;
    border: 1px solid var(--surface-border);
}
.doc-table th {
    background: rgba(17,25,54,0.8);
    color: var(--text-muted);
    font-size: 10px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    padding: 12px 16px;
    text-align: left;
    border-bottom: 1px solid var(--surface-border);
}
.doc-table td {
    padding: 12px 16px;
    color: var(--text-secondary);
    border-bottom: 1px solid rgba(255,255,255,0.03);
    background: rgba(17,25,54,0.5);
}
.doc-table tr:last-child td { border-bottom: none; }
.doc-table tr:hover td {
    background: rgba(108,92,231,0.05);
}

/* ── Heatmap Grid ─────────────────────────────────── */
.heatmap-card {
    background: var(--surface);
    border: 1px solid var(--surface-border);
    border-radius: var(--radius);
    padding: 12px;
    text-align: center;
    transition: all 0.2s;
}
.heatmap-card:hover {
    border-color: rgba(108,92,231,0.3);
}
.heatmap-label {
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--text-muted);
    margin-bottom: 8px;
}

/* ── Floating Scan Line Animation ─────────────────── */
@keyframes scanline {
    0% { top: 0; opacity: 0.6; }
    50% { opacity: 1; }
    100% { top: 100%; opacity: 0.6; }
}
.scanning-overlay {
    position: relative;
    overflow: hidden;
}
.scanning-overlay::after {
    content: '';
    position: absolute;
    left: 0; right: 0;
    height: 2px;
    background: linear-gradient(90deg, transparent, var(--accent), transparent);
    animation: scanline 2s ease-in-out infinite;
}

/* ── Audit Timeline ───────────────────────────────── */
.timeline-item {
    display: flex;
    gap: 12px;
    align-items: flex-start;
    margin-bottom: 14px;
    padding-left: 4px;
}
.timeline-dot {
    width: 8px; height: 8px;
    border-radius: 50%;
    margin-top: 5px;
    flex-shrink: 0;
}
.timeline-dot.accent  { background: var(--accent); box-shadow: 0 0 8px rgba(108,92,231,0.4); }
.timeline-dot.green   { background: var(--green); box-shadow: 0 0 8px rgba(0,184,148,0.4); }
.timeline-dot.orange  { background: var(--orange); }
.timeline-dot.red     { background: var(--red); box-shadow: 0 0 8px rgba(255,107,107,0.4); }
.timeline-content {}
.timeline-label {
    font-size: 12px;
    font-weight: 600;
    color: var(--text-primary);
}
.timeline-time {
    font-size: 11px;
    color: var(--text-muted);
    margin-top: 2px;
}

/* ── Misc ─────────────────────────────────────────── */
.divider {
    height: 1px;
    background: var(--surface-border);
    margin: 20px 0;
}
.text-muted { color: var(--text-muted); }
.text-accent { color: var(--accent-light); }
</style>
""", unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════
#  HELPERS
# ════════════════════════════════════════════════════════════

def validate_document(uploaded_file, is_pdf):
    """Validate file size, corruption, and minimum resolution."""
    file_size_kb = len(uploaded_file.getvalue()) / 1024
    if file_size_kb > 15000:
        return False, f"File too large ({file_size_kb/1024:.1f} MB). Max 15 MB."
    if file_size_kb < 10:
        return False, f"File too small ({file_size_kb:.1f} KB). Upload a valid document."
    if not is_pdf:
        try:
            image_bytes = uploaded_file.getvalue()
            img = Image.open(io.BytesIO(image_bytes))
            img.verify()
            img = Image.open(io.BytesIO(image_bytes))
            w, h = img.size
            if w < 300 or h < 300:
                return False, f"Image too low resolution ({w}x{h}px). Minimum 300x300."
        except Exception:
            return False, "File appears corrupted or is not a valid image."
    return True, "Valid"


def get_verdict_class(verdict_text):
    v = str(verdict_text).upper()
    if v in ("GENUINE", "AUTHENTIC"):
        return "genuine"
    if v in ("SUSPICIOUS", "POSSIBLY_FORGED"):
        return "suspicious"
    return "forged"


def get_verdict_icon(verdict_text):
    v = str(verdict_text).upper()
    if v in ("GENUINE", "AUTHENTIC"):
        return "&#10003;"  # checkmark
    if v in ("SUSPICIOUS", "POSSIBLY_FORGED"):
        return "&#9888;"   # warning
    return "&#10007;"      # cross


def get_badge_for_agent(report_dict):
    if not report_dict or "error" in report_dict:
        return '<span class="badge badge-info">N/A</span>'
    if report_dict.get("overall_suspicious"):
        return '<span class="badge badge-forged">Suspicious</span>'
    return '<span class="badge badge-pass">Pass</span>'


def _render_verdict_banner(verdict_text, confidence, risk):
    vc = get_verdict_class(verdict_text)
    icon = get_verdict_icon(verdict_text)
    st.markdown(f"""
    <div class="verdict-banner verdict-{vc}">
        <div class="verdict-icon">{icon}</div>
        <div class="verdict-text">{verdict_text}</div>
        <div class="verdict-conf">{confidence}% Confidence &nbsp;&bull;&nbsp; Risk: {risk}</div>
    </div>
    """, unsafe_allow_html=True)

    # Scan step indicators
    st.markdown(f"""
    <div class="scan-steps" style="justify-content:center;flex-wrap:wrap;">
        <span class="scan-step done">&#10003; Blockchain Hash</span>
        <span class="scan-connector done"></span>
        <span class="scan-step done">&#10003; Vision Scan</span>
        <span class="scan-connector done"></span>
        <span class="scan-step done">&#10003; OCR Validated</span>
        <span class="scan-connector done"></span>
        <span class="scan-step done">&#10003; Metadata Checked</span>
        <span class="scan-connector done"></span>
        <span class="scan-step done">&#10003; Signatures Verified</span>
    </div>
    """, unsafe_allow_html=True)


def _render_confidence_gauge(confidence, risk, verdict_text):
    vc = get_verdict_class(verdict_text)
    color_map = {"genuine": "var(--green)", "suspicious": "var(--orange)", "forged": "var(--red)"}
    color = color_map.get(vc, "var(--accent)")
    # Use conic gradient for gauge
    filled = confidence * 3.6  # degrees
    st.markdown(f"""
    <div class="gauge-container">
        <div class="gauge-ring" style="background: conic-gradient({color} {filled}deg, rgba(255,255,255,0.06) {filled}deg);">
            <div class="gauge-inner">
                <div class="gauge-value" style="color:{color};">{confidence}%</div>
                <div class="gauge-label">Confidence</div>
            </div>
        </div>
        <div style="margin-top:10px;text-align:center;">
            <span class="badge badge-{'pass' if vc=='genuine' else ('suspicious' if vc=='suspicious' else 'forged')}">{risk} Risk</span>
        </div>
    </div>
    """, unsafe_allow_html=True)


def _render_agent_card(icon, icon_class, phase, name, desc, badge_html):
    st.markdown(f"""
    <div class="agent-card">
        <div class="agent-icon {icon_class}">{icon}</div>
        <div class="agent-body">
            <div class="agent-phase">{phase}</div>
            <div class="agent-name">{name}</div>
            <div class="agent-desc">{desc}</div>
        </div>
        {badge_html}
    </div>
    """, unsafe_allow_html=True)


def _render_agent_reports(report):
    """Renders the expandable agent report sections."""

    # ── Blockchain Hash ──
    doc_hash = report.get("document_hash")
    if doc_hash:
        _render_agent_card(
            "&#128274;", "blockchain", "Integrity",
            "Document Hash &mdash; SHA-256",
            "Cryptographic fingerprint for tamper detection",
            '<span class="badge badge-hash">Immutable</span>'
        )
        with st.expander("View Blockchain Hash"):
            st.markdown("This SHA-256 fingerprint uniquely identifies this exact document. If even one pixel changes, the hash will be completely different.")
            st.markdown(f'<div class="hash-box">{doc_hash}</div>', unsafe_allow_html=True)
            st.caption("Use this hash to verify the document hasn't been altered since this analysis.")

    # ── Vision ──
    vision_report = report.get("vision_report", {})
    _render_agent_card(
        "&#128065;", "vision", "Phase 01",
        "Vision Analysis",
        "Font, alignment, artifacts, logo &amp; watermark inspection",
        get_badge_for_agent(vision_report)
    )
    with st.expander("Vision Agent Report"):
        if "error" in vision_report:
            st.error(f"Error: {vision_report['error']}")
        else:
            for key, label in [
                ("font_analysis", "Font Analysis"),
                ("image_artifacts", "Image Artifacts"),
                ("alignment_issues", "Alignment"),
                ("quality_inconsistencies", "Quality"),
                ("logo_and_watermark", "Logo & Watermark"),
            ]:
                if key in vision_report:
                    item = vision_report[key]
                    suspicious = item.get("suspicious", False)
                    icon = "&#128308;" if suspicious else "&#128994;"
                    st.markdown(f"{icon} **{label}:** {item.get('details', item.get('finding', str(item)))}", unsafe_allow_html=True)
            if vision_report.get("overall_suspicious"):
                st.error("Vision: SUSPICIOUS")
            else:
                st.success("Vision: Clean")

    # ── OCR ──
    ocr_report = report.get("ocr_report", {})
    _render_agent_card(
        "&#128196;", "ocr", "Phase 02",
        "OCR &mdash; Multi-Language + Indian Document Validation",
        "Aadhaar, PAN, DL, Passport MRZ, Voter ID checks",
        get_badge_for_agent(ocr_report)
    )
    with st.expander("OCR Agent Report"):
        if "error" in ocr_report:
            st.error(f"Error: {ocr_report['error']}")
        else:
            langs = ocr_report.get("languages_detected", ["English"])
            doc_types = ocr_report.get("document_types_detected", [])
            lang_str = " + ".join(langs) if langs else "English"
            st.info(f"Languages detected: **{lang_str}** | Document type(s): **{', '.join(doc_types) if doc_types else 'Unknown'}**")

            tab_en, tab_hi = st.tabs(["English Text", "Hindi Text"])
            with tab_en:
                eng = ocr_report.get("english_text") or ocr_report.get("extracted_text", "")
                st.text(eng[:2000] if eng else "No English text extracted")
            with tab_hi:
                hin = ocr_report.get("hindi_text", "")
                note = ocr_report.get("hindi_note", "")
                if hin:
                    st.text(hin[:2000])
                elif note:
                    st.warning(note)
                else:
                    st.info("No Hindi text detected")

            st.markdown("---")
            st.markdown("**Document Number Validation**")

            aadhaar_list = ocr_report.get("aadhaar_validation", [])
            if aadhaar_list:
                st.markdown("**Aadhaar / VID:**")
                for a in aadhaar_list:
                    icon = "&#128994;" if a.get("valid_format") else "&#128308;"
                    doc_type = a.get("type", "Aadhaar")
                    st.markdown(f"{icon} `{a.get('number')}` - [{doc_type}] {a.get('reason')}", unsafe_allow_html=True)
                    checksum_ok = a.get("verhoeff_checksum_passed")
                    if checksum_ok is not None:
                        cs_icon = "&#9989;" if checksum_ok else "&#10060;"
                        st.caption(f"  {cs_icon} Verhoeff checksum: {'passed' if checksum_ok else 'FAILED'}")

            pan_list = ocr_report.get("pan_validation", [])
            if pan_list:
                st.markdown("**PAN Card:**")
                for p in pan_list:
                    icon = "&#128994;" if p.get("valid_format") else "&#128308;"
                    st.markdown(f"{icon} `{p.get('number')}` - {p.get('reason')}", unsafe_allow_html=True)
                    cd_ok = p.get("check_digit_valid")
                    if cd_ok is not None:
                        st.caption(f"  Check digit: {'valid' if cd_ok else 'INVALID'} | Entity: {p.get('entity_type', 'N/A')}")

            dl_list = ocr_report.get("dl_validation", [])
            if dl_list:
                st.markdown("**Driving Licence:**")
                for d in dl_list:
                    icon = "&#128994;" if d.get("valid_format") else "&#128308;"
                    st.markdown(f"{icon} `{d.get('number')}` - {d.get('reason')}", unsafe_allow_html=True)
                    st.caption(f"  State: {d.get('state_name', 'N/A')} | RTO: {d.get('rto_code', 'N/A')} | Year: {d.get('year_issued', 'N/A')}")

            passport_list = ocr_report.get("passport_mrz", [])
            if passport_list:
                st.markdown("**Passport MRZ:**")
                for p in passport_list:
                    icon = "&#128994;" if p.get("valid_mrz") else "&#128308;"
                    st.markdown(f"{icon} Passport `{p.get('passport_number', 'N/A')}` - {p.get('reason', '')}", unsafe_allow_html=True)
                    st.caption(f"  Name: {p.get('surname', '')} {p.get('given_name', '')} | DOB: {p.get('date_of_birth', 'N/A')} | Expiry: {p.get('expiry_date', 'N/A')}")

            voter_list = ocr_report.get("voter_id_validation", [])
            if voter_list:
                st.markdown("**Voter ID (EPIC):**")
                for v in voter_list:
                    st.markdown(f"&#128994; `{v.get('number')}` - {v.get('reason')}", unsafe_allow_html=True)

            if not any([aadhaar_list, pan_list, dl_list, passport_list, voter_list]):
                st.info("No Indian document numbers detected in this image.")

            date_issues = ocr_report.get("date_issues", [])
            if date_issues:
                st.markdown("---")
                for issue in date_issues:
                    st.warning(issue)

            tc_issues = ocr_report.get("text_consistency", {}).get("issues", [])
            if tc_issues:
                st.markdown("---")
                for issue in tc_issues:
                    st.warning(issue)

            st.markdown("---")
            if ocr_report.get("suspicious_ocr"):
                st.error("OCR: SUSPICIOUS - very little text extracted")
            elif ocr_report.get("overall_suspicious"):
                st.warning("OCR: Some validation checks failed - review above")
            else:
                st.success("OCR: All checks passed")

    # ── Metadata ──
    meta_report = report.get("metadata_report", {})
    ela = meta_report.get("error_level_analysis", {})
    ela_interp = ela.get("interpretation", "N/A") if ela else "N/A"
    _render_agent_card(
        "&#128300;", "metadata", "Phase 03",
        "Metadata &amp; Error Level Analysis",
        ela_interp,
        get_badge_for_agent(meta_report)
    )
    with st.expander("Metadata Agent Report"):
        if "error" in meta_report:
            st.error(f"Error: {meta_report['error']}")
        else:
            software = meta_report.get("editing_software_detected", [])
            if software:
                st.error("Editing Software Detected!")
                for s in software:
                    st.warning(f"{s.get('software_detected')} found in {s.get('field')}")
            else:
                st.success("No editing software detected")
            if ela:
                icon_str = "&#128308;" if ela.get("suspicious") else "&#128994;"
                st.markdown(f"{icon_str} **ELA:** {ela.get('interpretation', 'N/A')}", unsafe_allow_html=True)
                c1, c2, c3 = st.columns(3)
                c1.metric("Avg Error", ela.get("average_error_level", "N/A"))
                c2.metric("Max Error", ela.get("max_error_level", "N/A"))
                c3.metric("Variance", ela.get("error_variance", "N/A"))
            fp = meta_report.get("file_properties", {})
            if fp:
                st.markdown(f"**File Size:** {fp.get('file_size_readable', 'N/A')}")
                if fp.get("suspicious_size"):
                    st.warning(fp.get("size_note"))
            if meta_report.get("overall_suspicious"):
                st.error("Metadata: SUSPICIOUS")
            else:
                st.success("Metadata: Clean")

    # ── Signature ──
    sig = report.get("signature_report", {})
    _render_agent_card(
        "&#9997;", "signature", "Phase 04",
        "Signature &amp; Seal Detection",
        "Ink analysis, duplication check, digital insertion detection",
        get_badge_for_agent(sig)
    )
    with st.expander("Signature & Seal Agent Report"):
        if "error" in sig:
            st.error(f"Error: {sig['error']}")
        else:
            if sig.get("summary"):
                st.info(sig["summary"])
            sd = sig.get("signature_detection", {})
            if sd:
                present = "Found" if sd.get("signatures_present") else "Not found"
                st.markdown(f"**Signature:** {present} ({sd.get('signatures_found', 0)} detected) | Quality: `{sd.get('signature_quality', 'N/A')}`")
                st.caption(sd.get("reason", ""))
            seal = sig.get("seal_detection", {})
            if seal:
                present = "Found" if seal.get("seal_present") else "Not found"
                st.markdown(f"**Seal/Stamp:** {present} ({seal.get('seals_found', 0)} detected)")
                if seal.get("seal_types"):
                    st.markdown(f"Types: {', '.join(seal['seal_types'])}")
            dup = sig.get("duplication_check", {})
            if dup:
                sig_dup = dup.get("duplicate_signature_suspected", False)
                seal_dup = dup.get("duplicate_seal_suspected", False)
                st.markdown(f"**Copy-Paste Check:** Signature duplicated: {'Yes' if sig_dup else 'No'} | Seal duplicated: {'Yes' if seal_dup else 'No'}")
            ink = sig.get("ink_analysis", {})
            if ink:
                genuine = "Genuine" if ink.get("ink_appears_genuine") else "Suspicious"
                st.markdown(f"**Ink Analysis:** {genuine} | Color: `{ink.get('ink_color_observed', 'N/A')}` | Digitally inserted: {'Suspected' if ink.get('digitally_inserted_suspected') else 'No'}")
            if sig.get("overall_suspicious"):
                st.error("Signature/Seal: SUSPICIOUS")
            else:
                st.success("Signature/Seal: Clean")

    with st.expander("Full Raw JSON Report"):
        st.json(report)


def _render_pdf_results(pdf_report):
    """Renders multi-page PDF analysis results."""
    page_count = pdf_report["page_count"]
    overall = pdf_report["overall_verdict"]
    forged = pdf_report.get("forged_page_numbers", [])
    suspicious = pdf_report.get("suspicious_page_numbers", [])
    genuine = pdf_report.get("genuine_page_numbers", [])

    vc = get_verdict_class(overall)
    st.markdown(f"""
    <div class="verdict-banner verdict-{vc}">
        <div class="verdict-icon">{get_verdict_icon(overall)}</div>
        <div class="verdict-text">PDF: {overall}</div>
        <div class="verdict-conf">{page_count} pages analyzed</div>
    </div>
    """, unsafe_allow_html=True)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Pages", page_count)
    c2.metric("Genuine", len(genuine))
    c3.metric("Suspicious", len(suspicious))
    c4.metric("Forged", len(forged))

    st.markdown('<div class="section-header"><span class="dot"></span> Page-by-Page Summary</div>', unsafe_allow_html=True)
    hdr = st.columns([1, 2, 2, 4])
    hdr[0].markdown("**Page**")
    hdr[1].markdown("**Verdict**")
    hdr[2].markdown("**Confidence**")
    hdr[3].markdown("**Top Finding**")

    for page in pdf_report["page_results"]:
        v = page["verdict"]
        badge_class = "badge-pass" if v in ("GENUINE", "AUTHENTIC") else ("badge-suspicious" if v in ("SUSPICIOUS", "POSSIBLY_FORGED") else "badge-forged")
        cols = st.columns([1, 2, 2, 4])
        cols[0].markdown(f"**{page['page_number']}**")
        cols[1].markdown(f'<span class="badge {badge_class}">{v}</span>', unsafe_allow_html=True)
        cols[2].markdown(f"{page['confidence_percentage']}%")
        cols[3].markdown(page["top_findings"][0] if page["top_findings"] else "-")

    st.markdown('<div class="section-header"><span class="dot"></span> Detailed Page Reports</div>', unsafe_allow_html=True)
    for page in pdf_report["page_results"]:
        v = page["verdict"]
        label = f"Page {page['page_number']} - {v} ({page['confidence_percentage']}%)"
        with st.expander(label):
            if page.get("explanation"):
                st.markdown(page["explanation"])
            if page.get("top_findings"):
                st.markdown("**Top Findings:**")
                for i, f in enumerate(page["top_findings"], 1):
                    st.markdown(f"{i}. {f}")
            _render_agent_reports(page["full_report"])

    # PDF download
    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
    most_sus = pdf_report.get("most_suspicious_page")
    if most_sus:
        try:
            import report_exporter
            heatmaps_for_pdf = None
            suspicious_tmp = most_sus.get("temp_image_path")
            if suspicious_tmp and os.path.exists(suspicious_tmp):
                try:
                    import Heatmap as heatmap_agent
                    with st.spinner("Generating heatmaps for report..."):
                        heatmaps_for_pdf = heatmap_agent.generate_all_heatmaps(suspicious_tmp)
                except Exception:
                    heatmaps_for_pdf = None

            with st.spinner("Building PDF forensic report..."):
                pdf_bytes = report_exporter.generate_report(
                    report=most_sus["full_report"],
                    heatmaps=heatmaps_for_pdf,
                    document_name=f"PDF - Most Suspicious Page {most_sus['page_number']}"
                )

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            st.download_button(
                label=f"Download Forensic Report (Page {most_sus['page_number']})",
                data=pdf_bytes,
                file_name=f"forensic_report_page{most_sus['page_number']}_{timestamp}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
        except ImportError:
            st.warning("report_exporter.py not found.")
        except Exception as e:
            st.error(f"Report generation failed: {str(e)}")


# ════════════════════════════════════════════════════════════
#  SIDEBAR
# ════════════════════════════════════════════════════════════

with st.sidebar:
    st.markdown("""
    <div style="padding:18px 0 6px 0;">
        <div style="display:flex;align-items:center;gap:12px;">
            <div style="background:linear-gradient(135deg,#6c5ce7,#8b5cf6);border-radius:12px;width:38px;height:38px;display:flex;align-items:center;justify-content:center;font-size:18px;box-shadow:0 4px 16px rgba(108,92,231,0.3);">
                &#128737;
            </div>
            <div>
                <div style="font-size:16px;font-weight:800;color:#e2e8f0;letter-spacing:-0.02em;">DocVerifier</div>
                <div style="font-size:9px;color:#6c5ce7;font-weight:700;text-transform:uppercase;letter-spacing:0.14em;">AI Forensic Suite</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    st.markdown("### Analysis Pipeline")
    st.markdown("""
**5 AI Agents** scan your document:

1. **Blockchain** - SHA-256 hash fingerprint
2. **Vision** - Fonts, alignment, artifacts
3. **OCR** - Text + Indian doc validation
4. **Metadata** - EXIF + Error Level Analysis
5. **Signature** - Seals, ink & duplication
""")

    st.markdown("---")

    st.markdown("### Heatmap Legend")
    st.markdown("""
- **Blue** = Low / genuine
- **Yellow** = Moderate anomaly
- **Red** = High anomaly / suspicious
""")

    st.markdown("---")

    st.markdown("### System Status")
    try:
        import requests as _req
        _req.get("http://localhost:3000", timeout=3)
        st.success("Flowise: Online")
    except Exception:
        st.error("Flowise: Offline")
        st.caption("Run `npx flowise start`")

    try:
        import fitz
        st.success("PyMuPDF: Ready")
    except ImportError:
        st.warning("PyMuPDF: Not installed")

    try:
        from reportlab.platypus import SimpleDocTemplate
        st.success("ReportLab: Ready")
    except ImportError:
        st.warning("ReportLab: Not installed")

    st.markdown("---")
    st.markdown(f"""
    <div style="font-size:10px;color:#64748b;padding:4px 0;">
        <div>Version 2.0.0</div>
        <div style="margin-top:2px;">Built for Hackathon 2026</div>
    </div>
    """, unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════
#  HERO HEADER
# ════════════════════════════════════════════════════════════

st.markdown("""
<div class="hero-header">
    <div class="hero-logo">&#128737;</div>
    <div>
        <div class="hero-title">Document Forensic Analysis</div>
        <div class="hero-subtitle">Upload a document to run AI-powered forgery detection across 5 specialized agents</div>
    </div>
</div>
""", unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════
#  DASHBOARD STATS ROW
# ════════════════════════════════════════════════════════════

history = st.session_state.get("analysis_history", [])
total_scans = len(history)
genuine_count = sum(1 for h in history if get_verdict_class(h.get("verdict", "")) == "genuine")
flagged_count = sum(1 for h in history if get_verdict_class(h.get("verdict", "")) != "genuine")

s1, s2, s3, s4 = st.columns(4)
with s1:
    st.markdown(f"""
    <div class="stat-card accent">
        <div class="stat-label">Total Scans</div>
        <div class="stat-value accent">{total_scans}</div>
        <div class="stat-sub">This session</div>
    </div>
    """, unsafe_allow_html=True)
with s2:
    st.markdown(f"""
    <div class="stat-card green">
        <div class="stat-label">Genuine</div>
        <div class="stat-value green">{genuine_count}</div>
        <div class="stat-sub">Documents cleared</div>
    </div>
    """, unsafe_allow_html=True)
with s3:
    st.markdown(f"""
    <div class="stat-card red">
        <div class="stat-label">Flagged</div>
        <div class="stat-value red">{flagged_count}</div>
        <div class="stat-sub">Suspicious / forged</div>
    </div>
    """, unsafe_allow_html=True)
with s4:
    agents_active = 5
    st.markdown(f"""
    <div class="stat-card orange">
        <div class="stat-label">Active Agents</div>
        <div class="stat-value orange">{agents_active}</div>
        <div class="stat-sub">All systems online</div>
    </div>
    """, unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════
#  UPLOAD + ANALYSIS
# ════════════════════════════════════════════════════════════

st.markdown('<div class="section-header"><span class="dot"></span> Document Upload &amp; Analysis</div>', unsafe_allow_html=True)

col_upload, col_results = st.columns([2, 3])

with col_upload:
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    uploaded_file = st.file_uploader(
        "Drag and drop or browse",
        type=["jpg", "jpeg", "png", "webp", "pdf"],
        help="Supports: JPG, PNG, WebP, PDF (max 15 MB)",
    )
    if uploaded_file:
        st.session_state["is_pdf"] = uploaded_file.name.lower().endswith(".pdf")
        file_size = len(uploaded_file.getvalue())
        st.caption(f"**{uploaded_file.name}** | {file_size / 1024:.1f} KB")
        if st.session_state["is_pdf"]:
            st.info("PDF detected - each page will be analyzed separately")
        else:
            st.image(uploaded_file, caption="Document Preview", use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

    if uploaded_file:
        analyze_btn = st.button("Run Forensic Analysis", type="primary", use_container_width=True)
    else:
        analyze_btn = False

with col_results:
    if uploaded_file and analyze_btn:
        tmp_path = None
        try:
            is_pdf = st.session_state["is_pdf"]
            is_valid, val_msg = validate_document(uploaded_file, is_pdf)
            if not is_valid:
                st.error(f"Validation failed: {val_msg}")
                st.stop()

            file_ext = os.path.splitext(uploaded_file.name)[1] or ".jpg"
            with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp:
                tmp.write(uploaded_file.getvalue())
                tmp_path = tmp.name

            # ── PDF PATH ──
            if is_pdf:
                try:
                    import pdf_agent
                except ImportError:
                    st.error("pdf_agent.py not found.")
                    st.stop()

                progress_bar = st.progress(0)
                status_text = st.empty()
                status_text.text("Converting PDF pages to images...")
                progress_bar.progress(10)
                pdf_report = pdf_agent.analyze_pdf(tmp_path)
                progress_bar.progress(100)
                status_text.text("PDF Analysis Complete!")
                st.session_state["pdf_report"] = pdf_report

                if "error" in pdf_report:
                    st.error(f"PDF Error: {pdf_report['error']}")
                    if "pymupdf" in pdf_report["error"].lower() or "fitz" in pdf_report["error"].lower():
                        st.info("Fix: run `pip install pymupdf`")
                else:
                    _render_pdf_results(pdf_report)

            # ── IMAGE PATH ──
            else:
                progress_bar = st.progress(0)
                status_text = st.empty()

                steps = [
                    (10, "Generating blockchain hash..."),
                    (25, "Running Vision Agent..."),
                    (45, "Running OCR Agent..."),
                    (65, "Running Metadata Agent..."),
                    (80, "Running Signature Agent..."),
                    (90, "Computing final verdict..."),
                ]
                for pct, msg in steps:
                    status_text.text(msg)
                    progress_bar.progress(pct)

                report = run_full_pipeline(tmp_path)
                progress_bar.progress(100)
                status_text.text("Analysis Complete!")

                st.session_state["last_tmp_path"] = tmp_path
                st.session_state["last_report"] = report

                if report is None:
                    st.error("No report generated. Check if Flowise is running.")
                elif "error" in report and "final_verdict" not in report:
                    st.error(f"Error: {report['error']}")
                else:
                    verdict = report.get("final_verdict", {})
                    verdict_text = verdict.get("verdict", "UNKNOWN")
                    confidence = verdict.get("confidence_percentage", 0)
                    risk = verdict.get("risk_level", "UNKNOWN")

                    # Add to session history
                    st.session_state["analysis_history"].append({
                        "name": uploaded_file.name,
                        "verdict": verdict_text,
                        "confidence": confidence,
                        "time": datetime.now().strftime("%H:%M:%S"),
                    })

                    _render_verdict_banner(verdict_text, confidence, risk)

                    # Confidence gauge + findings side by side
                    gc, fc = st.columns([1, 2])
                    with gc:
                        _render_confidence_gauge(confidence, risk, verdict_text)
                    with fc:
                        findings = verdict.get("top_3_findings", [])
                        if findings:
                            st.markdown("**Top Findings**")
                            for i, f in enumerate(findings, 1):
                                st.markdown(f"{i}. {f}")
                        if verdict.get("recommendations"):
                            st.markdown("**Recommendations**")
                            for rec in verdict["recommendations"]:
                                st.markdown(f"- {rec}")

                    if verdict.get("detailed_explanation"):
                        with st.expander("Detailed Explanation"):
                            st.markdown(verdict["detailed_explanation"])

                    st.markdown('<div class="section-header"><span class="dot"></span> Agent Reports</div>', unsafe_allow_html=True)
                    _render_agent_reports(report)

                    # Download button
                    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
                    try:
                        import report_exporter
                        heatmaps_for_report = None
                        last_tmp = st.session_state.get("last_tmp_path", "")
                        if last_tmp and os.path.exists(last_tmp):
                            try:
                                import Heatmap as heatmap_agent
                                with st.spinner("Generating heatmaps for report..."):
                                    heatmaps_for_report = heatmap_agent.generate_all_heatmaps(last_tmp)
                            except Exception:
                                heatmaps_for_report = None

                        with st.spinner("Building PDF report..."):
                            pdf_bytes = report_exporter.generate_report(
                                report=report,
                                heatmaps=heatmaps_for_report,
                                document_name=uploaded_file.name,
                            )

                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        st.download_button(
                            label="Download Forensic Report (PDF)",
                            data=pdf_bytes,
                            file_name=f"forensic_report_{timestamp}.pdf",
                            mime="application/pdf",
                            use_container_width=True,
                        )
                    except ImportError:
                        st.warning("report_exporter.py not found. PDF export unavailable.")
                    except Exception as e:
                        st.error(f"Report generation failed: {str(e)}")

        except Exception as e:
            st.error(f"An error occurred: {str(e)}")
            import traceback
            with st.expander("Error Details"):
                st.code(traceback.format_exc())
        finally:
            pass

    elif not uploaded_file:
        # Landing state
        st.markdown("""
        <div class="glass-card" style="text-align:center;padding:48px 24px;">
            <div style="font-size:48px;margin-bottom:14px;opacity:0.6;">&#128196;</div>
            <div style="font-size:16px;font-weight:700;color:var(--text-primary);margin-bottom:6px;">
                Upload a Document to Begin
            </div>
            <div style="font-size:13px;color:var(--text-muted);max-width:340px;margin:0 auto;">
                Our 5 AI agents will analyze your document for signs of forgery, tampering, and digital manipulation.
            </div>
            <div style="display:flex;gap:8px;justify-content:center;margin-top:16px;">
                <span class="badge badge-info">PDF</span>
                <span class="badge badge-info">JPEG</span>
                <span class="badge badge-info">PNG</span>
                <span class="badge badge-info">WebP</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Recent history table
        if history:
            st.markdown('<div class="section-header"><span class="dot"></span> Recent Scans</div>', unsafe_allow_html=True)
            table_rows = ""
            for h in reversed(history[-5:]):
                vc = get_verdict_class(h["verdict"])
                badge = f'<span class="badge badge-{"pass" if vc == "genuine" else ("suspicious" if vc == "suspicious" else "forged")}">{h["verdict"]}</span>'
                table_rows += f"""
                <tr>
                    <td>{h['name']}</td>
                    <td>{badge}</td>
                    <td>{h['confidence']}%</td>
                    <td style="color:var(--text-muted);">{h['time']}</td>
                </tr>"""
            st.markdown(f"""
            <table class="doc-table">
                <thead><tr><th>Document</th><th>Verdict</th><th>Confidence</th><th>Time</th></tr></thead>
                <tbody>{table_rows}</tbody>
            </table>
            """, unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════
#  FORENSIC HEATMAPS
# ════════════════════════════════════════════════════════════

st.markdown('<div class="section-header"><span class="dot"></span> Forensic Heatmap Visualizations</div>', unsafe_allow_html=True)
st.caption("Each heatmap highlights different forgery clues. Red/yellow = suspicious areas.")

if uploaded_file:
    # For PDFs: page selector
    if st.session_state.get("is_pdf") and st.session_state.get("pdf_report"):
        pdf_rpt = st.session_state["pdf_report"]
        page_nums = [p["page_number"] for p in pdf_rpt.get("page_results", [])]
        if page_nums:
            selected_page = st.selectbox(
                "Select page for heatmaps:",
                options=page_nums,
                format_func=lambda n: f"Page {n} - {pdf_rpt['page_results'][n-1]['verdict']}",
            )
            heatmap_source_path = pdf_rpt["page_results"][selected_page - 1].get("temp_image_path")
        else:
            heatmap_source_path = None
    else:
        heatmap_source_path = None

    if st.button("Generate Heatmaps", use_container_width=True):
        try:
            import Heatmap as heatmap_agent
            file_ext = os.path.splitext(uploaded_file.name)[1] or ".jpg"

            if heatmap_source_path and os.path.exists(heatmap_source_path):
                path_to_use = heatmap_source_path
                cleanup_after = False
            else:
                with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp:
                    tmp.write(uploaded_file.getvalue())
                    path_to_use = tmp.name
                cleanup_after = True

            with st.spinner("Generating forensic heatmaps..."):
                heatmaps = heatmap_agent.generate_all_heatmaps(path_to_use)

            heatmap_items = list(heatmaps.items())

            # Row 1: first 3
            st.markdown("**Primary Analysis**")
            r1 = st.columns(3)
            for i in range(min(3, len(heatmap_items))):
                label, data = heatmap_items[i]
                with r1[i]:
                    st.markdown(f'<div class="heatmap-label">{label}</div>', unsafe_allow_html=True)
                    if data["image"]:
                        st.image(data["image"], use_container_width=True)
                    else:
                        st.error("Failed")
                    st.caption(data["description"])

            # Row 2: remaining
            if len(heatmap_items) > 3:
                st.markdown("**Advanced Analysis**")
                _, r2c1, r2c2, _ = st.columns([0.5, 2, 2, 0.5])
                for i in range(3, min(5, len(heatmap_items))):
                    label, data = heatmap_items[i]
                    col = r2c1 if i == 3 else r2c2
                    with col:
                        st.markdown(f'<div class="heatmap-label">{label}</div>', unsafe_allow_html=True)
                        if data["image"]:
                            st.image(data["image"], use_container_width=True)
                        else:
                            st.error("Failed")
                        st.caption(data["description"])

                        if "FFT" in label or "Frequency" in label:
                            if "Score:" in data["description"]:
                                import re
                                score_match = re.search(r'Score:\s*(\d+)/100', data["description"])
                                if score_match:
                                    score = int(score_match.group(1))
                                    if score > 70:
                                        st.error(f"High forgery probability: {score}/100")
                                    elif score > 40:
                                        st.warning(f"Moderate risk: {score}/100")
                                    else:
                                        st.success(f"Low risk: {score}/100")

            if cleanup_after:
                try:
                    os.unlink(path_to_use)
                except Exception:
                    pass

        except ImportError:
            st.error("Heatmap.py not found. Make sure it's in the same folder as app.py.")
        except Exception as e:
            st.error(f"Heatmap error: {str(e)}")
            import traceback
            with st.expander("Error details"):
                st.code(traceback.format_exc())

    with st.expander("How to Read the Heatmaps"):
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.markdown("**Edge Detection**\nSharp edges = cut-paste boundary")
        c2.markdown("**ELA**\nRed areas = re-compressed regions")
        c3.markdown("**Noise Pattern**\nInconsistent grain = spliced content")
        c4.markdown("**Luminance**\nBrightness jumps = editing")
        c5.markdown("**FFT Analysis**\nGrid patterns = resampling artifacts")

else:
    st.info("Upload a document above to enable heatmap analysis")

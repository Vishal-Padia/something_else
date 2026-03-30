const documentsBody = document.getElementById("documents-body");
const uploadForm = document.getElementById("upload-form");
const fileInput = document.getElementById("file-input");
const uploadStatus = document.getElementById("upload-status");
const refreshButton = document.getElementById("refresh-button");

const detailEmpty = document.getElementById("detail-empty");
const detailContent = document.getElementById("detail-content");
const detailTitle = document.getElementById("detail-title");
const detailBadge = document.getElementById("detail-badge");
const detailSummary = document.getElementById("detail-summary");
const findingsList = document.getElementById("findings-list");
const agentSummary = document.getElementById("agent-summary");

function verdictClass(verdict) {
  const normalized = String(verdict || "").toUpperCase();
  if (["GENUINE", "AUTHENTIC"].includes(normalized)) return "verdict-genuine";
  if (["FORGED", "TAMPERED", "FAKE"].includes(normalized)) return "verdict-forged";
  return "verdict-suspicious";
}

function formatDate(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

function setMetrics(metrics) {
  document.getElementById("metric-total").textContent = metrics.total_documents;
  document.getElementById("metric-genuine").textContent = metrics.genuine_documents;
  document.getElementById("metric-suspicious").textContent = metrics.suspicious_documents;
  document.getElementById("metric-forged").textContent = metrics.forged_documents;
  document.getElementById("metric-confidence").textContent = `${metrics.average_confidence}%`;
  document.getElementById("metric-pages").textContent = metrics.average_page_count;
}

function renderDocuments(items) {
  documentsBody.innerHTML = "";
  if (!items.length) {
    documentsBody.innerHTML = `<tr><td colspan="5">No analyses yet.</td></tr>`;
    return;
  }

  for (const item of items) {
    const row = document.createElement("tr");
    row.dataset.analysisId = item.id;
    row.innerHTML = `
      <td>${item.document_name}</td>
      <td><span class="verdict-badge ${verdictClass(item.verdict)}">${item.verdict}</span></td>
      <td>${item.confidence_percentage}%</td>
      <td>${item.page_count}</td>
      <td>${formatDate(item.created_at)}</td>
    `;
    row.addEventListener("click", () => loadAnalysis(item.id));
    documentsBody.appendChild(row);
  }
}

function summarizeReport(report, verdict) {
  if (report.final_verdict?.detailed_explanation) return report.final_verdict.detailed_explanation;
  if (report.most_suspicious_page?.explanation) return report.most_suspicious_page.explanation;
  return `Latest verdict: ${verdict}.`;
}

function findingsFromReport(report) {
  if (report.final_verdict?.top_3_findings) return report.final_verdict.top_3_findings;
  if (report.most_suspicious_page?.top_findings) return report.most_suspicious_page.top_findings;
  return [];
}

function buildAgentItems(report) {
  const items = [];
  if (report.vision_report) {
    items.push(["Vision", report.vision_report.summary || report.vision_report.note || "Processed"]);
  }
  if (report.ocr_report) {
    items.push(["OCR", report.ocr_report.document_types_detected?.join(", ") || "Text analyzed"]);
  }
  if (report.metadata_report) {
    items.push(["Metadata", report.metadata_report.error_level_analysis?.interpretation || "Metadata analyzed"]);
  }
  if (report.signature_report) {
    items.push(["Signature", report.signature_report.summary || "Signature analyzed"]);
  }
  if (report.page_results) {
    items.push(["PDF pages", `${report.page_results.length} page analyses completed`]);
  }
  return items;
}

function renderDetail(item) {
  const report = item.report;
  detailEmpty.classList.add("hidden");
  detailContent.classList.remove("hidden");
  detailTitle.textContent = item.document_name;
  detailBadge.textContent = item.verdict;
  detailBadge.className = `verdict-badge ${verdictClass(item.verdict)}`;
  detailSummary.textContent = summarizeReport(report, item.verdict);

  findingsList.innerHTML = "";
  for (const finding of findingsFromReport(report)) {
    const li = document.createElement("li");
    li.textContent = finding;
    findingsList.appendChild(li);
  }
  if (!findingsList.children.length) {
    findingsList.innerHTML = "<li>No explicit findings returned.</li>";
  }

  agentSummary.innerHTML = "";
  for (const [label, value] of buildAgentItems(report)) {
    const el = document.createElement("div");
    el.className = "agent-item";
    el.innerHTML = `<span>${label}</span><span>${value}</span>`;
    agentSummary.appendChild(el);
  }
}

async function loadDashboard() {
  const response = await fetch("/api/dashboard");
  const data = await response.json();
  setMetrics(data.metrics);
  renderDocuments(data.recent_documents);
}

async function loadAnalysis(id) {
  const response = await fetch(`/api/analyses/${id}`);
  if (!response.ok) return;
  const item = await response.json();
  renderDetail(item);
}

uploadForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!fileInput.files.length) return;

  uploadStatus.textContent = "Running document analysis...";
  const formData = new FormData();
  formData.append("file", fileInput.files[0]);

  const response = await fetch("/api/analyze", {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Upload failed" }));
    uploadStatus.textContent = error.detail || "Analysis failed";
    return;
  }

  const item = await response.json();
  uploadStatus.textContent = "Analysis completed.";
  await loadDashboard();
  renderDetail(item);
  uploadForm.reset();
});

refreshButton.addEventListener("click", loadDashboard);
loadDashboard();

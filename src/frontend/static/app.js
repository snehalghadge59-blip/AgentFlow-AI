/**
 * AgentFlow AI — Frontend Dashboard Controller
 */

let activeTaskId = null;
let pollInterval = null;
let wsConnection = null;

// Initialize on page load
document.addEventListener("DOMContentLoaded", () => {
  initNavigation();
  loadMetrics();
  loadRecentTasks();
  initDropZone();
});

// Navigation Handling
function initNavigation() {
  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".nav-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".view-panel").forEach((p) => p.classList.remove("active"));

      btn.classList.add("active");
      const target = btn.getAttribute("data-tab");
      const targetPanel = document.getElementById(target);
      if (targetPanel) targetPanel.classList.add("active");

      if (target === "dashboard-view") {
        loadMetrics();
        loadRecentTasks();
      } else if (target === "history-view") {
        loadHistoryTasks();
      }
    });
  });
}

function setPrompt(text) {
  document.getElementById("task-prompt").value = text;
}

// 1. Dashboard Metrics
async function loadMetrics() {
  try {
    const res = await fetch("/api/v1/metrics/summary");
    if (!res.ok) return;
    const data = await res.json();

    document.getElementById("kpi-total-tasks").textContent = data.total_tasks;
    document.getElementById("kpi-total-tokens").textContent = (data.total_tokens || 0).toLocaleString();
    document.getElementById("kpi-total-cost").textContent = `$${(data.total_cost_usd || 0).toFixed(4)}`;
    document.getElementById("kpi-avg-latency").textContent = `${((data.avg_latency_ms || 0) / 1000).toFixed(1)}s`;

    const total = data.total_tasks || 0;
    const completed = data.completed_tasks || 0;
    const rate = total > 0 ? Math.round((completed / total) * 100) : 100;
    document.getElementById("kpi-success-rate").textContent = `${rate}%`;
    document.getElementById("kpi-completed-sub").textContent = `${completed} completed / ${data.failed_tasks || 0} failed`;
  } catch (err) {
    console.error("Error loading metrics:", err);
  }
}

// 2. Recent Tasks Table
async function loadRecentTasks() {
  try {
    const res = await fetch("/api/v1/tasks?limit=10");
    if (!res.ok) return;
    const tasks = await res.json();

    const tbody = document.getElementById("tasks-table-body");
    if (!tasks || tasks.length === 0) {
      tbody.innerHTML = `<tr><td colspan="8" class="text-center">No tasks recorded yet.</td></tr>`;
      return;
    }

    tbody.innerHTML = tasks.map((t) => `
      <tr>
        <td><code>${t.id.substring(0, 8)}...</code></td>
        <td>${escapeHtml(t.prompt.length > 50 ? t.prompt.substring(0, 50) + "..." : t.prompt)}</td>
        <td><span class="badge badge-neutral">${t.task_type || "summary"}</span></td>
        <td>${getStatusBadge(t.status)}</td>
        <td>${(t.total_tokens || 0).toLocaleString()}</td>
        <td>$${(t.estimated_cost || 0).toFixed(4)}</td>
        <td>${new Date(t.created_at).toLocaleTimeString()}</td>
        <td><button class="btn btn-sm btn-secondary" onclick="viewTaskDetail('${t.id}')">Inspect</button></td>
      </tr>
    `).join("");
  } catch (err) {
    console.error("Error loading recent tasks:", err);
  }
}

async function loadHistoryTasks() {
  try {
    const res = await fetch("/api/v1/tasks?limit=50");
    if (!res.ok) return;
    const tasks = await res.json();

    const tbody = document.getElementById("history-table-body");
    if (!tasks || tasks.length === 0) {
      tbody.innerHTML = `<tr><td colspan="8" class="text-center">No historical tasks found.</td></tr>`;
      return;
    }

    tbody.innerHTML = tasks.map((t) => `
      <tr>
        <td><code>${t.id}</code></td>
        <td>${escapeHtml(t.prompt)}</td>
        <td>${getStatusBadge(t.status)}</td>
        <td>${(t.total_tokens || 0).toLocaleString()}</td>
        <td>$${(t.estimated_cost || 0).toFixed(4)}</td>
        <td>${((t.execution_time_ms || 0) / 1000).toFixed(2)}s</td>
        <td>${new Date(t.created_at).toLocaleString()}</td>
        <td><button class="btn btn-sm btn-primary" onclick="viewTaskDetail('${t.id}')">View Report</button></td>
      </tr>
    `).join("");
  } catch (err) {
    console.error("Error loading history:", err);
  }
}

function getStatusBadge(status) {
  switch (status) {
    case "COMPLETED":
      return `<span class="badge badge-success">COMPLETED</span>`;
    case "FAILED":
      return `<span class="badge badge-danger">FAILED</span>`;
    case "AWAITING_APPROVAL":
      return `<span class="badge badge-warning">AWAITING APPROVAL</span>`;
    default:
      return `<span class="badge badge-running">${status}</span>`;
  }
}

// 3. New Task Submission
async function handleTaskSubmit(e) {
  e.preventDefault();
  const prompt = document.getElementById("task-prompt").value.trim();
  const risk = document.getElementById("task-risk").value;

  if (!prompt) return;

  const btn = document.getElementById("btn-submit-task");
  btn.disabled = true;
  btn.innerHTML = `<span>Deploying Agent DAG...</span>`;

  resetDagNodes();
  document.getElementById("report-card").classList.add("hidden");
  document.getElementById("approval-card").classList.add("hidden");
  document.getElementById("live-logs-body").innerHTML = `<div class="log-entry">Task submitted. Starting Supervisor decomposition...</div>`;

  try {
    const res = await fetch("/api/v1/tasks", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prompt: prompt, risk_level: risk }),
    });

    if (!res.ok) throw new Error("Failed to start task");
    const data = await res.json();
    activeTaskId = data.task_id;

    document.getElementById("active-task-badge").className = "badge badge-running";
    document.getElementById("active-task-badge").textContent = `Task: ${activeTaskId.substring(0, 8)}...`;

    // Start Live Polling & Tracing
    startTaskPolling(activeTaskId);
  } catch (err) {
    alert(`Error: ${err.message}`);
    btn.disabled = false;
    btn.innerHTML = `<span>Deploy AgentFlow Workflow</span>`;
  }
}

// 4. Live Polling & DAG Visualization
function startTaskPolling(taskId) {
  if (pollInterval) clearInterval(pollInterval);

  pollInterval = setInterval(async () => {
    try {
      const res = await fetch(`/api/v1/tasks/${taskId}`);
      if (!res.ok) return;
      const task = await res.json();

      updateDagFromStatus(task.status, task.agent_logs);
      updateLogs(task.agent_logs);

      if (task.status === "AWAITING_APPROVAL") {
        showApprovalModal(task);
      } else if (task.status === "COMPLETED" || task.status === "FAILED") {
        clearInterval(pollInterval);
        document.getElementById("btn-submit-task").disabled = false;
        document.getElementById("btn-submit-task").innerHTML = `<span>Deploy AgentFlow Workflow</span>`;
        document.getElementById("active-task-badge").className = task.status === "COMPLETED" ? "badge badge-success" : "badge badge-danger";
        document.getElementById("active-task-badge").textContent = `Task ${task.status}`;

        if (task.status === "COMPLETED" && task.result) {
          showFinalReport(task);
        }
      }
    } catch (err) {
      console.error("Poll error:", err);
    }
  }, 1000);
}

function resetDagNodes() {
  const nodes = ["supervisor", "research", "analysis", "rag", "fact_check", "reviewer", "approval", "report"];
  nodes.forEach((n) => {
    const el = document.getElementById(`node-${n}`);
    if (el) {
      el.className = "dag-node";
      el.querySelector(".node-status").textContent = "Pending";
    }
  });
}

function updateDagFromStatus(status, logs) {
  // Highlight active/completed nodes based on status & logs
  const statusMap = {
    SUPERVISING: "supervisor",
    RESEARCHING: "research",
    ANALYZING: "analysis",
    RAG_RETRIEVING: "rag",
    FACT_CHECKING: "fact_check",
    REVIEWING: "reviewer",
    AWAITING_APPROVAL: "approval",
    GENERATING_REPORT: "report",
    COMPLETED: "report",
  };

  const activeNodeKey = statusMap[status];

  // Mark previous completed nodes based on logs
  if (logs && Array.isArray(logs)) {
    logs.forEach((l) => {
      const agent = (l.agent || "").toLowerCase();
      if (agent.includes("supervisor")) markNode("supervisor", "completed", "Completed");
      if (agent.includes("research")) markNode("research", "completed", "Completed");
      if (agent.includes("analysis")) markNode("analysis", "completed", "Completed");
      if (agent.includes("rag")) markNode("rag", "completed", "Completed");
      if (agent.includes("fact")) markNode("fact_check", "completed", "Completed");
      if (agent.includes("reviewer")) markNode("reviewer", "completed", "Completed");
      if (agent.includes("governance") || agent.includes("approval")) markNode("approval", "completed", "Approved");
      if (agent.includes("report")) markNode("report", "completed", "Generated");
    });
  }

  if (activeNodeKey) {
    if (status === "AWAITING_APPROVAL") {
      markNode("approval", "waiting", "Awaiting Decision");
    } else if (status === "COMPLETED") {
      markNode("report", "completed", "Completed");
    } else {
      markNode(activeNodeKey, "active", "Running...");
    }
  }
}

function markNode(id, stateClass, text) {
  const el = document.getElementById(`node-${id}`);
  if (el) {
    el.className = `dag-node ${stateClass}`;
    el.querySelector(".node-status").textContent = text;
  }
}

function updateLogs(logs) {
  const container = document.getElementById("live-logs-body");
  if (!logs || logs.length === 0) return;

  container.innerHTML = logs.map((l) => {
    const time = l.timestamp ? new Date(l.timestamp).toLocaleTimeString() : "";
    return `<div class="log-entry"><code>[${time}]</code> <strong>${l.agent}:</strong> ${escapeHtml(l.action)}</div>`;
  }).join("");
  container.scrollTop = container.scrollHeight;
}

// 5. Human Approval Interaction
function showApprovalModal(task) {
  const card = document.getElementById("approval-card");
  card.classList.remove("hidden");

  document.getElementById("appr-risk").textContent = (task.risk_level || "HIGH").toUpperCase();
  document.getElementById("appr-action").textContent = `Authorize intelligence synthesis for: "${task.prompt.substring(0, 60)}..."`;
  card.scrollIntoView({ behavior: "smooth" });
}

async function submitHumanApproval(approved) {
  if (!activeTaskId) return;

  const feedback = document.getElementById("approval-feedback").value.trim();

  try {
    const res = await fetch(`/api/v1/tasks/${activeTaskId}/approve`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ approved: approved, feedback: feedback }),
    });

    if (!res.ok) throw new Error("Approval submission failed");
    document.getElementById("approval-card").classList.add("hidden");
  } catch (err) {
    alert(`Error: ${err.message}`);
  }
}

// 6. Final Report Rendering
function showFinalReport(task) {
  const card = document.getElementById("report-card");
  card.classList.remove("hidden");

  document.getElementById("report-confidence").textContent = `Confidence: ${Math.round((task.confidence_score || 0.95) * 100)}%`;
  document.getElementById("report-tokens").textContent = `Tokens: ${(task.total_tokens || 0).toLocaleString()}`;
  document.getElementById("report-cost").textContent = `Cost: $${(task.estimated_cost || 0).toFixed(4)}`;

  const bodyEl = document.getElementById("report-content-body");
  if (window.marked) {
    bodyEl.innerHTML = marked.parse(task.result || "No report body returned.");
  } else {
    bodyEl.textContent = task.result || "";
  }
  card.scrollIntoView({ behavior: "smooth" });
}

function viewTaskDetail(taskId) {
  activeTaskId = taskId;
  // Switch to New Task View to see report and pipeline
  document.querySelectorAll(".nav-btn").forEach((b) => b.classList.remove("active"));
  document.querySelectorAll(".view-panel").forEach((p) => p.classList.remove("active"));

  document.querySelector('[data-tab="new-task-view"]').classList.add("active");
  document.getElementById("new-task-view").classList.add("active");

  startTaskPolling(taskId);
}

// 7. RAG Drag & Drop Document Ingestion
function initDropZone() {
  const dropZone = document.getElementById("drop-zone");
  const fileInput = document.getElementById("doc-file-input");

  if (!dropZone || !fileInput) return;

  dropZone.addEventListener("click", () => fileInput.click());
  fileInput.addEventListener("change", () => {
    if (fileInput.files.length > 0) {
      dropZone.querySelector(".drop-text").textContent = `Selected: ${fileInput.files[0].name}`;
    }
  });

  dropZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropZone.style.borderColor = "var(--accent-primary)";
  });

  dropZone.addEventListener("dragleave", () => {
    dropZone.style.borderColor = "var(--border-color)";
  });

  dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropZone.style.borderColor = "var(--border-color)";
    if (e.dataTransfer.files.length > 0) {
      fileInput.files = e.dataTransfer.files;
      dropZone.querySelector(".drop-text").textContent = `Selected: ${fileInput.files[0].name}`;
    }
  });
}

async function handleDocumentUpload(e) {
  e.preventDefault();
  const fileInput = document.getElementById("doc-file-input");
  if (!fileInput.files || fileInput.files.length === 0) return;

  const file = fileInput.files[0];
  const formData = new FormData();
  formData.append("file", file);

  const btn = document.getElementById("btn-upload-doc");
  const statusDiv = document.getElementById("upload-status");
  btn.disabled = true;
  btn.innerHTML = `<span>Ingesting & Embedding...</span>`;
  statusDiv.className = "upload-status badge badge-running";
  statusDiv.textContent = `Processing '${file.name}' into semantic chunks...`;
  statusDiv.classList.remove("hidden");

  try {
    const res = await fetch("/api/v1/documents/upload", {
      method: "POST",
      body: formData,
    });

    if (!res.ok) {
      const errData = await res.json();
      throw new Error(errData.detail || "Upload failed");
    }

    const data = await res.json();
    statusDiv.className = "upload-status badge badge-success";
    statusDiv.textContent = `✓ ${data.message}`;
    fileInput.value = "";
    document.getElementById("drop-zone").querySelector(".drop-text").textContent = "Drag & drop your PDF, TXT, or DOCX document here";
  } catch (err) {
    statusDiv.className = "upload-status badge badge-danger";
    statusDiv.textContent = `✕ ${err.message}`;
  } finally {
    btn.disabled = false;
    btn.innerHTML = `<span>Ingest, Chunk & Index Document</span>`;
  }
}

function escapeHtml(text) {
  if (!text) return "";
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

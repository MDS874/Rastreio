/**
 * tracking.js — BoxTracking — Página pública de rastreamento
 *
 * Para usar o frontend separado do backend,
 * altere API_BASE para a URL do servidor, ex: "http://localhost:8000"
 */
const API_BASE = "";

// ── Utilitários de UI ─────────────────────────────────────────────────────

function setLoading(show) {
  document.getElementById("loadingSection").classList.toggle("d-none", !show);
}

function clearResults() {
  document.getElementById("resultSection").classList.add("d-none");
  document.getElementById("errorSection").classList.add("d-none");
  document.getElementById("eventsCard").classList.add("d-none");
}

function showError(msg) {
  document.getElementById("errorMessage").textContent = msg;
  document.getElementById("errorSection").classList.remove("d-none");
}

function fmtTimestamp(ts) {
  if (!ts) return "";
  return new Date(ts * 1000).toLocaleString("pt-BR", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

// ── Rastreamento ──────────────────────────────────────────────────────────

function trackPackage() {
  const code = document.getElementById("trackingInput").value.trim().toUpperCase();
  if (!code) {
    showError("Por favor, insira o código de rastreio.");
    return;
  }
  fetchTracking(code);
}

async function fetchTracking(code) {
  clearResults();
  setLoading(true);
  try {
    const res = await fetch(`${API_BASE}/api/track/${encodeURIComponent(code)}`);
    const data = await res.json();

    if (!res.ok) {
      showError(data.detail || "Código de rastreio não encontrado.");
      return;
    }
    renderResult(data);
  } catch {
    showError("Não foi possível conectar ao servidor. Tente novamente.");
  } finally {
    setLoading(false);
  }
}

// ── Renderização dos resultados ───────────────────────────────────────────

function renderResult(data) {
  const statusCard = document.getElementById("statusCard");
  const eventsCard = document.getElementById("eventsCard");
  const eventsTimeline = document.getElementById("eventsTimeline");

  if (!data.has_real_code) {
    statusCard.innerHTML = `
      <div class="card-body p-4 status-pending rounded">
        <div class="d-flex align-items-start gap-3">
          <i class="bi bi-hourglass-split fs-2 flex-shrink-0 mt-1"></i>
          <div>
            <h5 class="fw-bold mb-1">Aguardando Postagem</h5>
            <p class="mb-0 small opacity-85">${data.message}</p>
          </div>
        </div>
      </div>`;
    eventsCard.classList.add("d-none");
    document.getElementById("resultSection").classList.remove("d-none");
    return;
  }

  const t = data.tracking;

  if (!t) {
    statusCard.innerHTML = `
      <div class="card-body p-4">
        <div class="alert alert-warning mb-0">
          <i class="bi bi-wifi-off me-2"></i>${data.message || "Não foi possível consultar o rastreio no momento."}
        </div>
      </div>`;
    eventsCard.classList.add("d-none");
    document.getElementById("resultSection").classList.remove("d-none");
    return;
  }

  // ── Status banner (atual) ────────────────────────────────────────────
  const bannerCls = getStatusBannerClass(t.current_status_key);
  const bannerIcon = getStatusIcon(t.current_status_key);

  statusCard.innerHTML = `
    <div class="card-body p-0">
      <div class="${bannerCls} p-4 rounded-top">
        <div class="d-flex align-items-center gap-3">
          <i class="bi ${bannerIcon} fs-2 flex-shrink-0"></i>
          <div>
            <div class="small opacity-75 mb-1">Status atual</div>
            <h5 class="fw-bold mb-0">${t.current_status_label}</h5>
          </div>
        </div>
      </div>
      <div class="p-3 p-md-4">
        ${buildStepper(t.status_steps)}
      </div>
    </div>`;

  // ── Timeline de eventos ──────────────────────────────────────────────
  if (t.tracking_items && t.tracking_items.length > 0) {
    eventsTimeline.innerHTML = buildTimeline(t.tracking_items);
    eventsCard.classList.remove("d-none");
  } else {
    eventsCard.classList.add("d-none");
  }

  document.getElementById("resultSection").classList.remove("d-none");
}

// ── Stepper de status ─────────────────────────────────────────────────────

function buildStepper(steps) {
  const items = steps
    .map((s) => {
      const cls = s.is_current
        ? "step step--current"
        : s.reached
        ? "step step--reached"
        : "step step--pending";
      const icon = s.reached
        ? '<i class="bi bi-check-lg"></i>'
        : '<span class="step-num"></span>';
      return `
        <div class="${cls}">
          <div class="step-dot">${icon}</div>
          <div class="step-label">${s.label}</div>
        </div>`;
    })
    .join("");
  return `<div class="status-stepper">${items}</div>`;
}

// ── Timeline de eventos ───────────────────────────────────────────────────

function buildTimeline(items) {
  return (
    '<div class="timeline">' +
    items
      .map((item, i) => {
        const isLatest = i === 0;
        const isDelivered = (item.message || "").toLowerCase().includes("entregue") ||
                            (item.message || "").toLowerCase().includes("recebido");
        const dotClass = isDelivered ? "delivered" : isLatest ? "latest" : "";
        const dateStr = fmtTimestamp(item.timestamp);
        return `
          <div class="timeline-item">
            <div class="timeline-dot ${dotClass}"></div>
            ${dateStr ? `<div class="timeline-meta">${dateStr}</div>` : ""}
            <div class="timeline-desc">${item.message}</div>
          </div>`;
      })
      .join("") +
    "</div>"
  );
}

// ── Helpers de status ─────────────────────────────────────────────────────

function getStatusBannerClass(key) {
  if (key === "Delivered") return "status-delivered";
  if (key === "Assigned") return "status-shipped";
  if (key === "Pending" || key === "Pending_Receive") return "status-shipped";
  return "status-pending";
}

function getStatusIcon(key) {
  const map = {
    Created: "bi-box-seam",
    Pending_Receive: "bi-building",
    Pending: "bi-building-check",
    Assigned: "bi-truck",
    Delivered: "bi-check-circle-fill",
  };
  return map[key] || "bi-box-seam";
}

// ── Inicialização ─────────────────────────────────────────────────────────

document.addEventListener("DOMContentLoaded", () => {
  const params = new URLSearchParams(window.location.search);
  const code = params.get("code");
  if (code) {
    document.getElementById("trackingInput").value = code.toUpperCase();
    fetchTracking(code.toUpperCase());
  }

  document.getElementById("trackBtn").addEventListener("click", trackPackage);
  document.getElementById("trackingInput").addEventListener("keydown", (e) => {
    if (e.key === "Enter") trackPackage();
  });
});

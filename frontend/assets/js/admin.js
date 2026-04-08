/**
 * admin.js — Painel administrativo
 *
 * Para usar o frontend separado do backend,
 * altere API_BASE para a URL do servidor, ex: "http://localhost:8000"
 */
const API_BASE = "";

let _associateModal = null;
let _currentOrderId = null;

// ── Helpers de autenticação ───────────────────────────────────────────────

function getToken() {
  return localStorage.getItem("rastreio_admin_token");
}

function setToken(token) {
  localStorage.setItem("rastreio_admin_token", token);
}

function clearToken() {
  localStorage.removeItem("rastreio_admin_token");
}

async function authFetch(url, options = {}) {
  const token = getToken();
  const headers = {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  };
  const res = await fetch(`${API_BASE}${url}`, { ...options, headers });
  if (res.status === 401) {
    clearToken();
    showLoginOverlay();
    throw new Error("Sessão expirada.");
  }
  return res;
}

// ── Login / Logout ────────────────────────────────────────────────────────

async function doLogin() {
  const username = document.getElementById("loginUsername").value.trim();
  const password = document.getElementById("loginPassword").value;
  const errEl = document.getElementById("loginError");
  const btn = document.getElementById("loginBtn");

  errEl.classList.add("d-none");

  if (!username || !password) {
    errEl.textContent = "Preencha o usuário e a senha.";
    errEl.classList.remove("d-none");
    return;
  }

  btn.disabled = true;
  btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Entrando...';

  try {
    const res = await fetch(`${API_BASE}/api/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
    const data = await res.json();

    if (!res.ok) {
      errEl.textContent = data.detail || "Credenciais inválidas.";
      errEl.classList.remove("d-none");
      return;
    }

    setToken(data.access_token);
    showDashboard();
    loadOrders();
  } catch {
    errEl.textContent = "Erro de conexão com o servidor.";
    errEl.classList.remove("d-none");
  } finally {
    btn.disabled = false;
    btn.innerHTML = '<i class="bi bi-box-arrow-in-right me-2"></i>Entrar';
  }
}

function doLogout() {
  clearToken();
  showLoginOverlay();
}

function showLoginOverlay() {
  document.getElementById("loginOverlay").classList.remove("d-none");
  document.getElementById("dashboard").classList.add("d-none");
}

function showDashboard() {
  document.getElementById("loginOverlay").classList.add("d-none");
  document.getElementById("dashboard").classList.remove("d-none");
}

// ── Pedidos — listagem ────────────────────────────────────────────────────

async function loadOrders() {
  const tbody = document.getElementById("ordersTableBody");
  tbody.innerHTML = `
    <tr>
      <td colspan="6" class="text-center text-white py-4">
        <div class="spinner-border spinner-border-sm me-2"></div>Carregando...
      </td>
    </tr>`;

  try {
    const res = await authFetch("/api/admin/orders");
    if (!res.ok) throw new Error();
    const orders = await res.json();
    renderOrdersTable(orders);
  } catch {
    tbody.innerHTML = `
      <tr>
        <td colspan="6" class="text-center text-danger py-4">
          <i class="bi bi-exclamation-triangle me-2"></i>Erro ao carregar pedidos.
        </td>
      </tr>`;
  }
}

function renderOrdersTable(orders) {
  const tbody = document.getElementById("ordersTableBody");

  if (!orders.length) {
    tbody.innerHTML = `
      <tr>
        <td colspan="6" class="text-center text-white py-5">
          <i class="bi bi-inbox fs-4 d-block mb-2"></i>Nenhum pedido cadastrado ainda.
        </td>
      </tr>`;
    return;
  }

  tbody.innerHTML = orders
    .map((o) => {
      const hasReal = Boolean(o.real_tracking_code);
      const badge = hasReal
        ? `<span class="badge bg-success ms-1">rastreio ativo</span>`
        : `<span class="badge bg-warning text-dark ms-1">pendente</span>`;
      const realCodeCell = hasReal
        ? `<code class="text-success">${escHtml(o.real_tracking_code)}</code>`
        : `<span class="text-white">—</span>`;
      const date = new Date(o.created_at).toLocaleDateString("pt-BR");
      const trackingUrl = `${window.location.origin}/?code=${o.custom_tracking_code}`;

      return `
        <tr>
          <td class="ps-3 text-truncate" style="max-width:180px;" title="${escHtml(o.amazon_order_id)}">
            ${escHtml(o.amazon_order_id)}
          </td>
          <td>
            <code>${escHtml(o.custom_tracking_code)}</code>${badge}
          </td>
          <td>${realCodeCell}</td>
          <td class="text-white text-truncate" style="max-width:130px;">
            ${o.customer_name ? escHtml(o.customer_name) : "—"}
          </td>
          <td class="text-white">${date}</td>
          <td class="text-center">
            <div class="d-flex gap-1 justify-content-center flex-nowrap">
              <button
                class="btn btn-sm btn-outline-warning"
                onclick="openAssociateModal(${o.id}, '${escHtml(o.amazon_order_id)}', '${escHtml(o.custom_tracking_code)}')"
                title="Associar código real">
                <i class="bi bi-link-45deg"></i>
              </button>
              <button
                class="btn btn-sm btn-outline-info"
                onclick="copyUrl('${trackingUrl}', this)"
                title="Copiar URL de rastreio para o cliente">
                <i class="bi bi-clipboard"></i>
              </button>
              <button
                class="btn btn-sm btn-outline-danger"
                onclick="deleteOrder(${o.id}, '${escHtml(o.amazon_order_id)}')"
                title="Excluir pedido">
                <i class="bi bi-trash"></i>
              </button>
            </div>
          </td>
        </tr>`;
    })
    .join("");
}

// ── Pedidos — criação ─────────────────────────────────────────────────────

async function createOrder() {
  const amazon_order_id = document.getElementById("newAmazonOrderId").value.trim();
  const customer_name = document.getElementById("newCustomerName").value.trim() || null;
  const notes = document.getElementById("newNotes").value.trim() || null;
  const successEl = document.getElementById("createSuccess");
  const errorEl = document.getElementById("createError");

  successEl.classList.add("d-none");
  errorEl.classList.add("d-none");

  if (!amazon_order_id) {
    errorEl.textContent = "Informe o número do pedido Amazon.";
    errorEl.classList.remove("d-none");
    return;
  }

  try {
    const res = await authFetch("/api/admin/orders", {
      method: "POST",
      body: JSON.stringify({ amazon_order_id, customer_name, notes }),
    });
    const data = await res.json();

    if (!res.ok) {
      errorEl.textContent = data.detail || "Erro ao criar pedido.";
      errorEl.classList.remove("d-none");
      return;
    }

    const trackingUrl = `${window.location.origin}/?code=${data.custom_tracking_code}`;
    successEl.innerHTML = `
      <strong>Código gerado:</strong> <code>${escHtml(data.custom_tracking_code)}</code><br/>
      <strong>URL para o cliente:</strong>
      <a href="${trackingUrl}" target="_blank" class="text-success d-block text-truncate">${trackingUrl}</a>`;
    successEl.classList.remove("d-none");

    document.getElementById("newAmazonOrderId").value = "";
    document.getElementById("newCustomerName").value = "";
    document.getElementById("newNotes").value = "";

    loadOrders();
  } catch {
    errorEl.textContent = "Erro de conexão com o servidor.";
    errorEl.classList.remove("d-none");
  }
}

// ── Pedidos — associação ──────────────────────────────────────────────────

function openAssociateModal(orderId, amazonOrderId, customCode) {
  _currentOrderId = orderId;
  document.getElementById("associateOrderInfo").textContent =
    `Pedido: ${amazonOrderId}  ·  Código gerado: ${customCode}`;
  document.getElementById("realTrackingCode").value = "";
  document.getElementById("associateError").classList.add("d-none");
  _associateModal.show();
}

async function saveAssociation() {
  const real_tracking_code = document
    .getElementById("realTrackingCode")
    .value.trim()
    .toUpperCase();
  const errorEl = document.getElementById("associateError");
  errorEl.classList.add("d-none");

  if (!real_tracking_code) {
    errorEl.textContent = "Informe o código de rastreio real.";
    errorEl.classList.remove("d-none");
    return;
  }

  try {
    const res = await authFetch(
      `/api/admin/orders/${_currentOrderId}/associate`,
      { method: "PUT", body: JSON.stringify({ real_tracking_code }) }
    );

    if (!res.ok) {
      const data = await res.json();
      errorEl.textContent = data.detail || "Erro ao associar código.";
      errorEl.classList.remove("d-none");
      return;
    }

    _associateModal.hide();
    loadOrders();
  } catch {
    errorEl.textContent = "Erro de conexão com o servidor.";
    errorEl.classList.remove("d-none");
  }
}

// ── Pedidos — exclusão ────────────────────────────────────────────────────

async function deleteOrder(orderId, amazonOrderId) {
  if (!confirm(`Excluir o pedido "${amazonOrderId}"?\nEsta ação não pode ser desfeita.`)) return;

  try {
    const res = await authFetch(`/api/admin/orders/${orderId}`, { method: "DELETE" });
    if (res.ok || res.status === 204) {
      loadOrders();
    } else {
      alert("Erro ao excluir pedido.");
    }
  } catch {
    alert("Erro de conexão com o servidor.");
  }
}

// ── Utilitários ───────────────────────────────────────────────────────────

async function copyUrl(url, btn) {
  try {
    await navigator.clipboard.writeText(url);
    const orig = btn.innerHTML;
    btn.innerHTML = `<i class="bi bi-check-lg"></i>`;
    btn.classList.replace("btn-outline-info", "btn-info");
    setTimeout(() => {
      btn.innerHTML = orig;
      btn.classList.replace("btn-info", "btn-outline-info");
    }, 1500);
  } catch {
    prompt("Copie a URL abaixo:", url);
  }
}

function escHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

// ── Inicialização ─────────────────────────────────────────────────────────

document.addEventListener("DOMContentLoaded", () => {
  _associateModal = new bootstrap.Modal(document.getElementById("associateModal"));

  // Enter no campo de senha faz login
  document.getElementById("loginPassword").addEventListener("keydown", (e) => {
    if (e.key === "Enter") doLogin();
  });

  // Verifica sessão existente
  if (getToken()) {
    showDashboard();
    loadOrders();
  } else {
    showLoginOverlay();
  }
});

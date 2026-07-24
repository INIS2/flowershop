const statuses = ["주문접수", "재고확인", "구매필요", "제작중", "제작완료", "배송준비", "배송중", "배송완료"];
const boardStatuses = ["주문접수", "제작중", "제작완료", "배송준비", "배송중", "배송완료"];

let selectedOrderId = null;
let ordersCache = [];

const orderForm = document.querySelector("#orderForm");
const kanban = document.querySelector("#kanban");
const detail = document.querySelector("#detail");
const detailEmpty = document.querySelector("#detailEmpty");
const printCardBtn = document.querySelector("#printCardBtn");
const searchInput = document.querySelector("#searchInput");
const productionSearch = document.querySelector("#productionSearch");
const productionBody = document.querySelector("#productionBody");
const pageTitle = document.querySelector("#pageTitle");
const viewButtons = document.querySelectorAll("[data-view-button]");
const views = {
  dashboard: document.querySelector("#dashboardView"),
  production: document.querySelector("#productionView"),
};

function tickClock() {
  const now = new Date();
  document.querySelector("#clock").textContent = now.toLocaleString("ko-KR", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

async function api(path, options = {}) {
  const res = await fetch(path, { headers: { "Content-Type": "application/json" }, ...options });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "요청 실패");
  return data;
}

async function loadOrders() {
  const params = new URLSearchParams();
  if (searchInput.value.trim()) params.set("q", searchInput.value.trim());
  ordersCache = await api(`/api/orders?${params.toString()}`);
  renderMetrics();
  renderKanban();
  renderProductionTable();
}

function renderMetrics() {
  const today = new Date();
  const todayKey = dateKey(today);
  const recentStart = new Date(today);
  recentStart.setDate(today.getDate() - 2);

  const todayCount = ordersCache.filter((order) => dateKey(new Date(order.created_at)) === todayKey).length;
  const recentCount = ordersCache.filter((order) => {
    const created = new Date(order.created_at);
    return created >= startOfDay(recentStart) && created <= endOfDay(today);
  }).length;
  const purchaseCount = ordersCache.filter((order) => order.status === "구매필요").length;

  document.querySelector("#todayCount").textContent = todayCount;
  document.querySelector("#recentCount").textContent = recentCount;
  document.querySelector("#purchaseCount").textContent = purchaseCount;
}

function renderKanban() {
  kanban.innerHTML = boardStatuses.map((status) => {
    const items = ordersCache.filter((order) => laneStatus(order.status) === status);
    return `
      <section class="lane">
        <header><strong>${status}</strong><span>${items.length}건</span></header>
        <div class="lane-body">
          ${items.length ? items.map(renderOrderCard).join("") : `<div class="empty compact">대기 주문 없음</div>`}
        </div>
      </section>
    `;
  }).join("");
}

function renderOrderCard(order) {
  const purchaseBadge = order.status === "구매필요" ? `<b>구매 필요</b>` : "";
  return `
    <button class="mini-card ${order.order_id === selectedOrderId ? "selected" : ""}" data-order-id="${order.order_id}">
      <strong>${order.order_id}${purchaseBadge}</strong>
      <span>${order.product_name}</span>
      <em>${order.recipient_name} · ${order.delivery_time || "시간 미정"}</em>
      <small>${order.delivery_address}</small>
    </button>
  `;
}

function renderProductionTable() {
  const keyword = productionSearch.value.trim().toLowerCase();
  const rows = [...ordersCache]
    .filter((order) => {
      if (!keyword) return true;
      return [order.order_id, order.customer_name, order.recipient_name, order.product_name, order.delivery_address]
        .join(" ")
        .toLowerCase()
        .includes(keyword);
    })
    .sort((a, b) => `${a.delivery_date} ${a.delivery_time || ""}`.localeCompare(`${b.delivery_date} ${b.delivery_time || ""}`));

  productionBody.innerHTML = rows.map((order) => `
    <tr class="order-main-row" data-expand-order="${order.order_id}">
      <td><button class="expand-btn" type="button">▾</button></td>
      <td>${order.delivery_date}<br><strong>${order.delivery_time || "미정"}</strong></td>
      <td><strong>${order.order_id}</strong></td>
      <td><span class="status-pill">${laneStatus(order.status)}${order.status === "구매필요" ? " · 구매" : ""}</span></td>
      <td>${order.customer_name}<br><small>${order.customer_phone || ""}</small></td>
      <td>${order.recipient_name}<br><small>${order.recipient_phone || ""}</small></td>
      <td>${order.product_name}</td>
      <td>${order.item_count || 1}개</td>
      <td>${order.delivery_address}</td>
      <td>${Number(order.items_amount || order.price || 0).toLocaleString("ko-KR")}원</td>
    </tr>
    <tr class="item-row hidden" id="items-${order.order_id}">
      <td></td>
      <td colspan="9"><div class="item-loading">상품 목록을 불러오고 있습니다.</div></td>
    </tr>
  `).join("");
}

function laneStatus(status) {
  if (status === "구매필요" || status === "재고확인") return "주문접수";
  return status;
}

function dateKey(date) {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
}

function startOfDay(date) {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate(), 0, 0, 0);
}

function endOfDay(date) {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate(), 23, 59, 59);
}

async function selectOrder(orderId) {
  selectedOrderId = orderId;
  const order = await api(`/api/orders/${orderId}`);
  detailEmpty.classList.add("hidden");
  detail.classList.remove("hidden");
  printCardBtn.disabled = false;
  renderDetail(order);
  renderKanban();
}

function renderDetail(order) {
  detail.innerHTML = `
    <div class="detail-title">
      <div>
        <p class="eyebrow">${order.order_id}</p>
        <h3>${order.product_name}</h3>
      </div>
      <select id="detailStatus">
        ${statuses.map((status) => `<option ${status === order.status ? "selected" : ""}>${status}</option>`).join("")}
      </select>
    </div>
    <dl class="info-grid">
      <div><dt>주문자</dt><dd>${order.customer_name} ${order.customer_phone || ""}</dd></div>
      <div><dt>받는 분</dt><dd>${order.recipient_name} ${order.recipient_phone || ""}</dd></div>
      <div><dt>배송일시</dt><dd>${order.delivery_date} ${order.delivery_time || ""}</dd></div>
      <div><dt>금액</dt><dd>${Number(order.price || 0).toLocaleString("ko-KR")}원</dd></div>
      <div class="wide"><dt>주소</dt><dd>${order.delivery_address}</dd></div>
      <div class="wide"><dt>문구/메모</dt><dd>${order.message || order.memo || "-"}</dd></div>
    </dl>
    <div class="history">
      <h4>상태 이력</h4>
      ${order.history.map((item) => `<p>${item.changed_at} · ${item.previous_status || "-"} → ${item.new_status}</p>`).join("")}
    </div>
  `;
  document.querySelector("#detailStatus").addEventListener("change", async (event) => {
    await api(`/api/orders/${order.order_id}/status`, {
      method: "POST",
      body: JSON.stringify({ status: event.target.value, changed_by: "shop" }),
    });
    await loadOrders();
    await selectOrder(order.order_id);
  });
}

kanban.addEventListener("click", (event) => {
  const card = event.target.closest("[data-order-id]");
  if (card) selectOrder(card.dataset.orderId);
});

productionBody.addEventListener("click", async (event) => {
  const row = event.target.closest("[data-expand-order]");
  if (!row) return;
  const orderId = row.dataset.expandOrder;
  const itemRow = document.querySelector(`#items-${CSS.escape(orderId)}`);
  const isOpen = !itemRow.classList.contains("hidden");
  itemRow.classList.toggle("hidden", isOpen);
  if (isOpen || itemRow.dataset.loaded === "true") return;

  const order = await api(`/api/orders/${orderId}`);
  itemRow.dataset.loaded = "true";
  itemRow.querySelector("td[colspan]").innerHTML = `
    <div class="item-panel">
      <div class="item-owner">
        <strong>${order.customer_name}</strong>
        <span>${order.customer_phone || "연락처 없음"} · ${order.delivery_address}</span>
      </div>
      <table class="item-table">
        <thead><tr><th>상품구분</th><th>상품명</th><th>단가</th><th>수량</th><th>금액</th><th>메모</th></tr></thead>
        <tbody>
          ${order.items.map((item) => `
            <tr>
              <td>${item.product_code || "-"}</td>
              <td>${item.product_name}</td>
              <td>${Number(item.unit_price || 0).toLocaleString("ko-KR")}원</td>
              <td>${item.quantity}</td>
              <td>${Number(item.sale_amount || 0).toLocaleString("ko-KR")}원</td>
              <td>${item.line_request || "-"}</td>
            </tr>
          `).join("")}
        </tbody>
      </table>
    </div>
  `;
});

viewButtons.forEach((button) => {
  button.addEventListener("click", () => {
    const target = button.dataset.viewButton;
    viewButtons.forEach((item) => item.classList.toggle("active", item === button));
    Object.entries(views).forEach(([name, view]) => view.classList.toggle("active", name === target));
    pageTitle.textContent = button.textContent;
  });
});

orderForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(orderForm).entries());
  const order = await api("/api/orders", { method: "POST", body: JSON.stringify(payload) });
  orderForm.reset();
  orderForm.delivery_date.value = new Date().toISOString().slice(0, 10);
  await loadOrders();
  await selectOrder(order.order_id);
});

printCardBtn.addEventListener("click", () => {
  if (selectedOrderId) window.open(`/card/${selectedOrderId}`, "_blank");
});

document.querySelector("#refreshBtn").addEventListener("click", loadOrders);
searchInput.addEventListener("input", loadOrders);
productionSearch.addEventListener("input", renderProductionTable);

orderForm.delivery_date.value = new Date().toISOString().slice(0, 10);
tickClock();
setInterval(tickClock, 30000);
loadOrders();

/* Almacén — Open Ledger UI with purposeful 60 FPS GPU motion */

const state = {
  view: "inventario",
  config: { theme: "dark", stock_minimo_defecto: 5, db_path: "inventario.db" },
  products: [],
  categories: [],
  invFilter: "all",
  invCategory: "",
  invSearch: "",
  invSort: { key: "id_visible", dir: "asc" },
  selectedSku: null,
  editingSku: null,
  opsType: "venta",
  opsSearch: "",
  opsCategory: "",
  cart: [],
  lastCartSkuAdded: null,
  lastOpsTotal: 0,
  reportData: null,
  repPresetLabel: "30 días",
  repTypeFilter: "all",
  repSearch: "",
};

const CAT_DOT_COLORS = ["#d9822b", "#52b788", "#8c8274", "#b5835a", "#6e8898", "#9c8566"];

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

const fmtCurrency = (v) =>
  "$" + Number(v || 0).toLocaleString("es-MX", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

const fmtQty = (v) => {
  const n = Number(v || 0);
  return Number.isInteger(n)
    ? n.toLocaleString("es-MX")
    : n.toLocaleString("es-MX", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
};

const fmtSku = (id) => (id == null ? "—" : `#${String(id).padStart(4, "0")}`);

const esc = (s) =>
  String(s ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");

function gaugePercent(prod) {
  const target = Math.max(1, Number(prod.minimo_efectivo || 5) * 2);
  if (prod.cantidad <= 0) return 0;
  return Math.max(6, Math.min(100, (prod.cantidad / target) * 100));
}

function updateClock() {
  const now = new Date();
  const dateStr = now.toLocaleDateString("es-MX", { day: "2-digit", month: "short" }).replace(".", "");
  const timeStr = now.toLocaleTimeString("es-MX", { hour: "2-digit", minute: "2-digit", hour12: false });
  const opsClock = $("#ops-clock");
  if (opsClock) opsClock.textContent = `${dateStr} · ${timeStr}`;
}

/* Smooth numeric tween for live totals */
const _tweenTokens = new WeakMap();
function animateCurrency(el, targetVal, fromVal = null, duration = 220) {
  const startVal = fromVal !== null ? fromVal : Number(el.dataset.numVal || 0);
  el.dataset.numVal = String(targetVal);
  if (Math.abs(targetVal - startVal) < 0.01) {
    el.textContent = fmtCurrency(targetVal);
    return;
  }
  const token = (_tweenTokens.get(el) || 0) + 1;
  _tweenTokens.set(el, token);
  const startTime = performance.now();

  const step = (now) => {
    if (_tweenTokens.get(el) !== token) return;
    const t = Math.min(1, (now - startTime) / duration);
    const eased = 1 - Math.pow(1 - t, 3);
    const cur = startVal + (targetVal - startVal) * eased;
    el.textContent = fmtCurrency(cur);
    if (t < 1) requestAnimationFrame(step);
    else el.textContent = fmtCurrency(targetVal);
  };
  requestAnimationFrame(step);
}

/* Sliding indicators (nav pill + segmented controls) */
function syncNavPill() {
  const pill = $("#nav-active-pill");
  const active = $("#sidebar-nav .nav-item.active");
  if (!pill || !active) return;
  pill.style.transform = `translateY(${active.offsetTop}px)`;
  pill.style.height = `${active.offsetHeight}px`;
}

function syncSegmentedIndicator(segEl, instant = false) {
  if (!segEl) return;
  const ind = segEl.querySelector(".seg-indicator");
  const active = segEl.querySelector(".seg-btn.active");
  if (!ind || !active || active.offsetWidth === 0) return;
  if (instant) {
    const prev = ind.style.transition;
    ind.style.transition = "none";
    ind.style.transform = `translateX(${active.offsetLeft}px)`;
    ind.style.width = `${active.offsetWidth}px`;
    void ind.offsetWidth;
    ind.style.transition = prev;
  } else {
    ind.style.transform = `translateX(${active.offsetLeft}px)`;
    ind.style.width = `${active.offsetWidth}px`;
  }
}

function syncAllIndicators(instant = false) {
  syncNavPill();
  $$(".segmented").forEach((seg) => syncSegmentedIndicator(seg, instant));
}

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || "Ocurrió un error al procesar la solicitud");
  }
  return data;
}

function toast(message, kind = "info") {
  const stack = $("#toast-stack");
  const el = document.createElement("div");
  el.className = `toast ${kind}`;
  el.textContent = message;
  stack.appendChild(el);
  setTimeout(() => el.remove(), 3600);
}

/* Theme */
const ICON_SUN = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M2 12h2m16 0h2M4.93 19.07l1.41-1.41m11.32-11.32 1.41-1.41"/></svg>`;
const ICON_MOON = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"/></svg>`;

function applyTheme(theme, persist = false) {
  const mode = theme === "light" ? "light" : "dark";
  state.config.theme = mode;
  document.documentElement.setAttribute("data-theme", mode);
  $("#theme-icon").innerHTML = mode === "dark" ? ICON_SUN : ICON_MOON;
  $("#theme-label").textContent = mode === "dark" ? "Cambiar a tema claro" : "Cambiar a tema oscuro";
  if (persist) {
    api("/api/settings", { method: "PUT", body: JSON.stringify({ theme: mode }) }).catch(() => {});
  }
}

/* Navigation */
function navigate(view) {
  state.view = view;
  $$(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.view === view));
  $$(".view").forEach((v) => v.classList.toggle("active", v.id === `view-${view}`));
  syncNavPill();
  if (view === "operaciones") {
    updateClock();
    renderOpsCatalog();
    renderCart();
  } else if (view === "informes") {
    loadReport();
  }
  requestAnimationFrame(() => syncAllIndicators(true));
}

/* Bootstrap */
async function bootstrap() {
  const data = await api("/api/bootstrap");
  state.config = data.config;
  state.products = data.products;
  state.categories = data.categories;

  applyTheme(state.config.theme, false);
  updateClock();
  $("#cfg-min-stock").value = state.config.stock_minimo_defecto;
  $("#cfg-db-path").textContent = state.config.db_path;

  const activeIds = new Set(state.products.filter((p) => !p.is_deleted).map((p) => p.id_visible));
  state.cart = state.cart.filter((item) => activeIds.has(item.id_visible));

  renderCategories();
  renderInventory();
  renderOpsCatalog();
  renderCart();
  requestAnimationFrame(() => syncAllIndicators(true));

  if (state.view === "informes") {
    loadReport();
  }
  if (state.selectedSku !== null) {
    const prod = state.products.find((p) => p.id_visible === state.selectedSku);
    if (prod) {
      openDrawer(prod.id_visible);
    } else {
      closeDrawer();
    }
  }
}

function renderCategories() {
  const invSel = $("#inv-category-filter");
  const invPrev = invSel.value;
  invSel.innerHTML =
    `<option value="">Todas las categorías</option>` +
    state.categories.map((c) => `<option value="${esc(c)}">${esc(c)}</option>`).join("");
  if (state.categories.includes(invPrev)) invSel.value = invPrev;

  const opsSel = $("#ops-category-filter");
  const opsPrev = opsSel.value;
  opsSel.innerHTML =
    `<option value="">Todas</option>` +
    state.categories.map((c) => `<option value="${esc(c)}">${esc(c)}</option>`).join("");
  if (state.categories.includes(opsPrev)) opsSel.value = opsPrev;

  $("#categories-datalist").innerHTML = state.categories
    .map((c) => `<option value="${esc(c)}"></option>`)
    .join("");

  const active = state.products.filter((p) => !p.is_deleted);
  const counts = {};
  for (const p of active) {
    counts[p.categoria] = (counts[p.categoria] || 0) + 1;
  }
  const catList = $("#sidebar-cat-list");
  const catWrap = $("#sidebar-categories-wrap");
  if (!state.categories.length || active.length === 0) {
    catWrap.classList.add("hidden");
    return;
  }
  catWrap.classList.remove("hidden");
  catList.innerHTML = state.categories
    .filter((c) => (counts[c] || 0) > 0)
    .slice(0, 8)
    .map((c, idx) => {
      const dotColor = CAT_DOT_COLORS[idx % CAT_DOT_COLORS.length];
      const isSelected = state.view === "inventario" && state.invCategory === c;
      return `
      <button class="cat-row ${isSelected ? "active" : ""}" type="button" data-sidebar-cat="${esc(c)}">
        <span class="cat-dot" style="background:${dotColor}"></span>
        <span class="cat-name">${esc(c)}</span>
        <span class="cat-count mono">${counts[c] || 0}</span>
      </button>`;
    })
    .join("");
}

/* View 1: Inventory */
function renderInventory() {
  const active = state.products.filter((p) => !p.is_deleted);
  const totalUnits = active.reduce((acc, p) => acc + p.cantidad, 0);
  const totalValue = active.reduce((acc, p) => acc + p.cantidad * p.precio, 0);
  const totalCost = active.reduce((acc, p) => acc + p.cantidad * p.costo, 0);
  const normalCount = active.filter((p) => p.estado === "normal").length;
  const lowOnlyCount = active.filter((p) => p.estado === "bajo").length;
  const outCount = active.filter((p) => p.estado === "agotado").length;
  const alertTotal = lowOnlyCount + outCount;
  const marginPct = totalValue > 0 ? ((totalValue - totalCost) / totalValue) * 100 : null;

  $("#nav-count-inv").textContent = active.length;
  $("#inv-title-context").textContent = `${active.length} ${active.length === 1 ? "artículo" : "artículos"}`;

  $("#kpi-total-count").textContent = active.length.toLocaleString("es-MX");
  $("#kpi-total-units").textContent = `${fmtQty(totalUnits)} unidades en existencias`;
  $("#kpi-total-value").textContent = fmtCurrency(totalValue);
  $("#kpi-total-cost").textContent =
    marginPct != null
      ? `Costo ${fmtCurrency(totalCost)} · margen ${Math.round(marginPct)}%`
      : `Costo acumulado ${fmtCurrency(totalCost)}`;

  const alertEl = $("#kpi-alerts-count");
  alertEl.textContent = alertTotal.toLocaleString("es-MX");
  alertEl.classList.toggle("accent", alertTotal > 0);
  $("#kpi-alerts-meta").textContent = `${outCount} agotados · defecto ${fmtQty(
    state.config.stock_minimo_defecto
  )} uds`;

  // Interactive Stock Health Bar
  const segNormal = $("#health-seg-normal");
  const segBajo = $("#health-seg-bajo");
  const segAgotado = $("#health-seg-agotado");
  if (active.length === 0) {
    segNormal.style.flexGrow = "0";
    segBajo.style.flexGrow = "0";
    segAgotado.style.flexGrow = "0";
    $("#health-pct-ok").textContent = "Sin artículos activos";
  } else {
    segNormal.style.flexGrow = String(normalCount);
    segBajo.style.flexGrow = String(lowOnlyCount);
    segAgotado.style.flexGrow = String(outCount);
    const pctOk = Math.round((normalCount / active.length) * 100);
    $("#health-pct-ok").textContent = `${pctOk}% en nivel óptimo`;
  }
  $("#health-count-normal").textContent = normalCount;
  $("#health-count-bajo").textContent = lowOnlyCount;
  $("#health-count-agotado").textContent = outCount;

  const q = state.invSearch.trim().toLowerCase();
  let list = state.products.filter((p) => {
    if (state.invFilter === "trash") return p.is_deleted;
    if (p.is_deleted) return false;
    if (state.invFilter === "low") return p.estado === "bajo" || p.estado === "agotado";
    return true;
  });

  if (state.invCategory) {
    list = list.filter((p) => p.categoria === state.invCategory);
  }
  if (q) {
    list = list.filter(
      (p) =>
        String(p.id_visible).includes(q) ||
        p.nombre.toLowerCase().includes(q) ||
        p.categoria.toLowerCase().includes(q)
    );
  }

  const { key, dir } = state.invSort;
  const mult = dir === "asc" ? 1 : -1;
  list.sort((a, b) => {
    const va = a[key] ?? -Infinity;
    const vb = b[key] ?? -Infinity;
    if (typeof va === "string") return va.localeCompare(vb, "es") * mult;
    return (va - vb) * mult;
  });

  $$("#inv-table thead th.sortable").forEach((th) => {
    th.classList.toggle("sorted", th.dataset.sort === key);
  });

  const tbody = $("#inv-tbody");
  const empty = $("#inv-empty");
  if (!list.length) {
    tbody.innerHTML = "";
    empty.classList.remove("hidden");
    return;
  }
  empty.classList.add("hidden");

  const statusLabel = { normal: "Normal", bajo: "Bajo", agotado: "Agotado", eliminado: "Papelera" };

  tbody.innerHTML = list
    .map(
      (p) => `
      <tr data-sku="${p.id_visible}" class="${state.selectedSku === p.id_visible ? "selected" : ""}">
        <td class="sku-cell">${fmtSku(p.id_visible)}</td>
        <td>${esc(p.nombre)}</td>
        <td class="muted">${esc(p.categoria)}</td>
        <td class="num mono">
          <span class="stock-cell-inner">
            <span>${fmtQty(p.cantidad)} ${esc(p.unidad)}</span>
            <span class="stock-gauge" aria-hidden="true"><span class="stock-gauge-fill ${p.estado}" style="width:${gaugePercent(p)}%"></span></span>
          </span>
        </td>
        <td class="num mono">${fmtCurrency(p.precio)}</td>
        <td class="num mono">${fmtCurrency(p.costo)}</td>
        <td class="num mono">${p.margen != null ? `${p.margen >= 0 ? "+" : ""}${Math.round(p.margen)}%` : "—"}</td>
        <td><span class="status-dot ${p.estado}">${statusLabel[p.estado]}</span></td>
      </tr>`
    )
    .join("");
}

/* Kardex Drawer (smooth open & close) */
async function openDrawer(sku) {
  const prod = state.products.find((p) => p.id_visible === sku);
  if (!prod) return;
  state.selectedSku = sku;
  renderInventory();

  $("#drawer-sku").textContent = fmtSku(prod.id_visible);
  $("#drawer-title").textContent = prod.nombre;
  $("#drawer-meta").textContent = `${prod.categoria} · ${prod.unidad}`;
  $("#drawer-stock").textContent = `${fmtQty(prod.cantidad)} ${prod.unidad}`;
  $("#drawer-min").textContent = `${fmtQty(prod.minimo_efectivo)} ${prod.unidad}`;
  $("#drawer-price").textContent = fmtCurrency(prod.precio);
  $("#drawer-margin").textContent =
    prod.margen != null ? `${prod.margen >= 0 ? "+" : ""}${Math.round(prod.margen)}%` : "—";

  $("#drawer-actions-active").classList.toggle("hidden", prod.is_deleted);
  $("#drawer-quick-adjust-section").classList.toggle("hidden", prod.is_deleted);
  $("#drawer-actions-trash").classList.toggle("hidden", !prod.is_deleted);

  $("#drawer-backdrop").classList.add("open");
  $("#drawer-backdrop").setAttribute("aria-hidden", "false");
  $("#kardex-drawer").classList.add("open");
  $("#kardex-drawer").setAttribute("aria-hidden", "false");

  const listEl = $("#drawer-kardex-list");
  listEl.innerHTML = `<div class="muted" style="font-size:12px">Cargando movimientos...</div>`;
  try {
    const { kardex } = await api(`/api/products/${sku}/kardex`);
    if (!kardex.length) {
      listEl.innerHTML = `<div class="muted" style="font-size:12px">Sin movimientos para este producto</div>`;
      return;
    }
    listEl.innerHTML = kardex
      .map((m) => {
        const sign = m.tipo === "venta" ? "-" : m.tipo === "compra" ? "+" : m.cantidad > 0 ? "+" : "";
        const label = m.tipo === "venta" ? "Venta" : m.tipo === "compra" ? "Compra" : "Ajuste";
        return `
        <div class="kardex-row">
          <div class="kardex-top">
            <span class="op-tag ${m.tipo}">${label}</span>
            <span class="mono">${sign}${fmtQty(m.cantidad)} · ${fmtCurrency(m.monto)}</span>
          </div>
          <div class="kardex-top muted">
            <span class="mono">${esc(m.fecha)}</span>
          </div>
          ${m.nota ? `<div class="kardex-note">${esc(m.nota)}</div>` : ""}
        </div>`;
      })
      .join("");
  } catch (err) {
    listEl.innerHTML = `<div class="muted">${esc(err.message)}</div>`;
  }
}

function closeDrawer() {
  state.selectedSku = null;
  $("#drawer-backdrop").classList.remove("open");
  $("#drawer-backdrop").setAttribute("aria-hidden", "true");
  $("#kardex-drawer").classList.remove("open");
  $("#kardex-drawer").setAttribute("aria-hidden", "true");
  renderInventory();
}

/* Modals */
function openProductModal(prod = null) {
  state.editingSku = prod ? prod.id_visible : null;
  $("#modal-title").textContent = prod ? `Editar ${fmtSku(prod.id_visible)}` : "Nuevo producto";
  $("#btn-submit-product").textContent = prod ? "Guardar cambios" : "Guardar producto";
  $("#prod-id").value = prod ? prod.id_visible : "";
  $("#prod-unidad").value = prod ? prod.unidad : "pz";
  $("#prod-nombre").value = prod ? prod.nombre : "";
  $("#prod-categoria").value = prod ? prod.categoria : "General";
  $("#prod-cantidad").value = prod ? prod.cantidad : "";
  $("#prod-stock-min").value = prod ? prod.stock_minimo : 0;
  $("#prod-precio").value = prod ? prod.precio : "";
  $("#prod-costo").value = prod ? prod.costo : "";
  $("#product-form-error").classList.add("hidden");
  $("#product-modal-backdrop").classList.remove("hidden");
  $("#prod-id").focus();
}

function closeProductModal() {
  $("#product-modal-backdrop").classList.add("hidden");
}

function openSettingsModal() {
  $("#cfg-min-stock").value = state.config.stock_minimo_defecto;
  $("#cfg-db-path").textContent = state.config.db_path;
  $("#settings-modal-backdrop").classList.remove("hidden");
}

function closeSettingsModal() {
  $("#settings-modal-backdrop").classList.add("hidden");
}

/* View 2: Ventas y Compras (Open Catalog + Focal Remisión) */
function renderOpsCatalog() {
  const q = state.opsSearch.trim().toLowerCase();
  const inCart = new Set(state.cart.map((c) => c.id_visible));

  const typeLabel =
    state.opsType === "compra" ? "Compra" : state.opsType === "venta" ? "Venta" : "Ajuste";
  $("#ops-price-col-label").textContent =
    state.opsType === "compra" ? "Costo" : state.opsType === "venta" ? "Precio" : "Cambio";
  $("#ops-folio").textContent = `Remisión · ${typeLabel}`;
  $("#ops-title-context").textContent = typeLabel;

  let list = state.products.filter((p) => !p.is_deleted);
  if (state.opsCategory) {
    list = list.filter((p) => p.categoria === state.opsCategory);
  }
  if (q) {
    list = list.filter(
      (p) =>
        String(p.id_visible).includes(q) ||
        p.nombre.toLowerCase().includes(q) ||
        p.categoria.toLowerCase().includes(q)
    );
  }

  const container = $("#ops-catalog-list");
  const empty = $("#ops-catalog-empty");
  if (!list.length) {
    container.innerHTML = "";
    empty.classList.remove("hidden");
    return;
  }
  empty.classList.add("hidden");

  container.innerHTML = list
    .map((p) => {
      const priceVal =
        state.opsType === "compra"
          ? fmtCurrency(p.costo)
          : state.opsType === "venta"
          ? fmtCurrency(p.precio)
          : "± uds";
      const stockClass =
        p.estado === "agotado" ? "ops-stock-out" : p.estado === "bajo" ? "ops-stock-low" : "muted";
      return `
      <button class="ops-product-row ${inCart.has(p.id_visible) ? "in-cart" : ""}" type="button" data-add-sku="${p.id_visible}">
        <span class="ops-product-main">
          <span class="sku-cell">${fmtSku(p.id_visible)}</span>
          <span class="ops-product-name">${esc(p.nombre)}</span>
        </span>
        <span class="num mono ops-stock-wrap ${stockClass}">
          <span>${fmtQty(p.cantidad)}</span>
          <span class="stock-gauge" style="width:28px" aria-hidden="true"><span class="stock-gauge-fill ${p.estado}" style="width:${gaugePercent(p)}%"></span></span>
        </span>
        <span class="num mono">${priceVal}</span>
      </button>`;
    })
    .join("");
}

function addToCart(sku) {
  const prod = state.products.find((p) => p.id_visible === sku && !p.is_deleted);
  if (!prod) return;
  const existing = state.cart.find((c) => c.id_visible === sku);
  if (existing) {
    existing.cantidad = Number(existing.cantidad) + 1;
    if (state.opsType === "ajuste" && existing.cantidad === 0) {
      existing.cantidad = 1;
    }
    state.lastCartSkuAdded = null;
  } else {
    state.cart.push({ id_visible: sku, cantidad: state.opsType === "ajuste" ? -1 : 1 });
    state.lastCartSkuAdded = sku;
  }
  $("#ops-error").classList.add("hidden");
  renderOpsCatalog();
  renderCart();
}

function removeFromCart(sku) {
  state.cart = state.cart.filter((c) => c.id_visible !== sku);
  state.lastCartSkuAdded = null;
  $("#ops-error").classList.add("hidden");
  renderOpsCatalog();
  renderCart();
}

function updateCartQty(sku, qty) {
  const item = state.cart.find((c) => c.id_visible === sku);
  if (!item) return;
  item.cantidad = qty;
  $("#ops-error").classList.add("hidden");
  renderCartSummaryOnly();
}

function cartLineIssue(prod, qty) {
  if (Number.isNaN(qty)) return "Cantidad inválida";
  if (state.opsType === "ajuste") {
    if (qty === 0) return "Debe ser distinto de 0";
    if (prod.cantidad + qty < 0) return `Stock resultaría negativo (${fmtQty(prod.cantidad)} disp.)`;
    return null;
  }
  if (qty <= 0) return "Debe ser mayor que 0";
  if (state.opsType === "venta" && qty > prod.cantidad) {
    return `Disponible: ${fmtQty(prod.cantidad)} ${prod.unidad}`;
  }
  return null;
}

function computeCartTotals() {
  let total = 0;
  let hasError = false;
  for (const item of state.cart) {
    const prod = state.products.find((p) => p.id_visible === item.id_visible);
    if (!prod) continue;
    const qty = Number(item.cantidad);
    if (cartLineIssue(prod, qty)) hasError = true;
    if (state.opsType === "venta") total += Math.max(0, qty) * prod.precio;
    else if (state.opsType === "compra") total += Math.max(0, qty) * prod.costo;
  }
  return { total, hasError };
}

function renderCartSummaryOnly() {
  const { total, hasError } = computeCartTotals();
  const count = state.cart.length;

  const badge = $("#nav-count-cart");
  badge.textContent = count;
  badge.classList.toggle("hidden", count === 0);

  $("#ops-summary-meta").textContent = `${count} ${count === 1 ? "producto" : "productos"}`;

  const totalEl = $("#ops-total-value");
  if (state.opsType === "ajuste") {
    totalEl.textContent = "Sin impacto";
    totalEl.dataset.numVal = "0";
  } else {
    animateCurrency(totalEl, total, state.lastOpsTotal, 220);
  }
  state.lastOpsTotal = state.opsType === "ajuste" ? 0 : total;

  const btn = $("#btn-ops-confirm");
  btn.disabled = count === 0 || hasError;
  if (state.opsType === "venta") {
    btn.textContent = count > 0 ? `Confirmar venta · ${fmtCurrency(total)}` : "Confirmar venta";
  } else if (state.opsType === "compra") {
    btn.textContent = count > 0 ? `Confirmar compra · ${fmtCurrency(total)}` : "Confirmar compra";
  } else {
    btn.textContent = "Confirmar ajuste";
  }

  $$("#ops-cart-list .cart-item").forEach((el) => {
    const sku = Number(el.dataset.sku);
    const item = state.cart.find((c) => c.id_visible === sku);
    const prod = state.products.find((p) => p.id_visible === sku);
    if (!item || !prod) return;
    const qty = Number(item.cantidad);
    const issue = cartLineIssue(prod, qty);
    el.classList.toggle("invalid", Boolean(issue));
    const subEl = el.querySelector(".cart-subtotal");
    if (subEl) {
      if (state.opsType === "venta") subEl.textContent = fmtCurrency(Math.max(0, qty) * prod.precio);
      else if (state.opsType === "compra") subEl.textContent = fmtCurrency(Math.max(0, qty) * prod.costo);
      else subEl.textContent = `→ ${fmtQty(prod.cantidad + (Number.isNaN(qty) ? 0 : qty))} ${prod.unidad}`;
    }
    const warnEl = el.querySelector(".cart-stock-warn");
    if (warnEl) {
      warnEl.textContent = issue || "";
      warnEl.classList.toggle("hidden", !issue);
    }
  });
}

function renderCart() {
  const listEl = $("#ops-cart-list");
  const emptyEl = $("#ops-cart-empty");

  if (!state.cart.length) {
    listEl.innerHTML = "";
    listEl.classList.add("hidden");
    emptyEl.classList.remove("hidden");
    renderCartSummaryOnly();
    return;
  }

  listEl.classList.remove("hidden");
  emptyEl.classList.add("hidden");

  listEl.innerHTML = state.cart
    .map((item) => {
      const prod = state.products.find((p) => p.id_visible === item.id_visible);
      if (!prod) return "";
      const qty = Number(item.cantidad);
      const issue = cartLineIssue(prod, qty);
      const isNew = state.lastCartSkuAdded === prod.id_visible;
      const unitInfo =
        state.opsType === "venta"
          ? fmtCurrency(prod.precio)
          : state.opsType === "compra"
          ? fmtCurrency(prod.costo)
          : `Stock: ${fmtQty(prod.cantidad)}`;
      return `
      <div class="cart-item ${issue ? "invalid" : ""} ${isNew ? "cart-enter" : ""}" data-sku="${prod.id_visible}">
        <div class="cart-item-top">
          <div class="cart-item-title">
            <span class="sku-cell">${fmtSku(prod.id_visible)}</span>
            <span class="cart-item-name">${esc(prod.nombre)}</span>
          </div>
          <button class="icon-btn" type="button" data-remove-sku="${prod.id_visible}" aria-label="Quitar">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"><path d="M6 6l12 12M18 6 6 18"/></svg>
          </button>
        </div>
        <div class="cart-item-bottom">
          <div class="stepper">
            <button class="stepper-btn" type="button" data-step-sku="${prod.id_visible}" data-step="-1">−</button>
            <input class="stepper-input mono" type="number" step="any" data-qty-sku="${prod.id_visible}" value="${Number.isNaN(qty) ? "" : qty}" />
            <button class="stepper-btn" type="button" data-step-sku="${prod.id_visible}" data-step="1">+</button>
            <span class="muted" style="font-size:12px;margin-left:4px">${esc(unitInfo)}</span>
          </div>
          <span class="cart-subtotal mono"></span>
        </div>
        <div class="cart-stock-warn ${issue ? "" : "hidden"}">${esc(issue || "")}</div>
      </div>`;
    })
    .join("");
  state.lastCartSkuAdded = null;

  renderCartSummaryOnly();
}

async function confirmBatchOperation() {
  const errEl = $("#ops-error");
  errEl.classList.add("hidden");
  if (!state.cart.length) return;

  const nota = $("#ops-note").value.trim();
  const payload = {
    tipo: state.opsType,
    nota,
    items: state.cart.map((c) => ({ id_visible: c.id_visible, cantidad: Number(c.cantidad) })),
  };

  try {
    const res = await api("/api/movements/batch", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    const verb =
      state.opsType === "venta"
        ? "Venta registrada"
        : state.opsType === "compra"
        ? "Compra registrada"
        : "Ajuste aplicado";
    toast(`${verb} (${res.count === 1 ? "1 producto" : `${res.count} productos`})`, "success");
    state.cart = [];
    $("#ops-note").value = "";
    await bootstrap();
  } catch (err) {
    errEl.textContent = err.message;
    errEl.classList.remove("hidden");
  }
}

/* View 3: Historial e Informes */
const PRESET_LABELS = { today: "Hoy", "7d": "7 días", "30d": "30 días", month: "Este mes" };

function setReportPreset(preset) {
  const today = new Date();
  const fmt = (d) => d.toISOString().slice(0, 10);
  const start = new Date(today);
  if (preset === "7d") start.setDate(today.getDate() - 6);
  else if (preset === "30d") start.setDate(today.getDate() - 29);
  else if (preset === "month") start.setDate(1);
  $("#rep-start").value = fmt(start);
  $("#rep-end").value = fmt(today);
  state.repPresetLabel = PRESET_LABELS[preset] || "Periodo";
  $("#rep-title-context").textContent = state.repPresetLabel;
  $$("#rep-preset-segment .seg-btn").forEach((b) =>
    b.classList.toggle("active", b.dataset.preset === preset)
  );
  syncSegmentedIndicator($("#rep-preset-segment"));
  loadReport();
}

async function loadReport() {
  const start = $("#rep-start").value;
  const end = $("#rep-end").value;
  if (!start || !end) return;
  try {
    const data = await api(`/api/reports?start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}`);
    state.reportData = data;
    renderReport(data);
  } catch (err) {
    toast(err.message, "error");
  }
}

function renderReportHistoryTable() {
  const data = state.reportData;
  const tbody = $("#rep-tbody");
  const empty = $("#rep-empty");
  if (!data || !data.registros.length) {
    tbody.innerHTML = "";
    empty.classList.remove("hidden");
    return;
  }

  const q = state.repSearch.trim().toLowerCase();
  const rows = data.registros.filter((m) => {
    if (state.repTypeFilter !== "all" && m.tipo !== state.repTypeFilter) return false;
    if (q) {
      return (
        String(m.id_visible || "").includes(q) ||
        m.producto.toLowerCase().includes(q) ||
        (m.fecha || "").toLowerCase().includes(q) ||
        (m.nota || "").toLowerCase().includes(q)
      );
    }
    return true;
  });

  if (!rows.length) {
    tbody.innerHTML = "";
    empty.classList.remove("hidden");
    return;
  }
  empty.classList.add("hidden");

  tbody.innerHTML = rows
    .map((m) => {
      const sign = m.tipo === "venta" ? "-" : m.tipo === "compra" ? "+" : m.cantidad > 0 ? "+" : "";
      const label = m.tipo === "venta" ? "Venta" : m.tipo === "compra" ? "Compra" : "Ajuste";
      return `
      <tr>
        <td class="sku-cell">${fmtSku(m.id_visible)}</td>
        <td>${esc(m.producto)}</td>
        <td class="mono muted">${esc(m.fecha)}</td>
        <td><span class="op-tag ${m.tipo}">${label}</span></td>
        <td class="num mono">${sign}${fmtQty(m.cantidad)}</td>
        <td class="num mono">${fmtCurrency(m.monto)}</td>
        <td class="muted wrap">${esc(m.nota || "—")}</td>
      </tr>`;
    })
    .join("");
}

function renderReport(data) {
  const t = data.totales;
  $("#rep-ventas").textContent = fmtCurrency(t.ventas);
  $("#rep-compras").textContent = fmtCurrency(t.compras);
  $("#chart-headline-ventas").textContent = fmtCurrency(t.ventas);

  const subUtil = $("#chart-headline-utilidad");
  subUtil.textContent = `Utilidad ${t.utilidad_estimada > 0 ? "+" : ""}${fmtCurrency(t.utilidad_estimada)}`;
  subUtil.classList.toggle("neg", t.utilidad_estimada < 0);

  const utilEl = $("#rep-utilidad");
  utilEl.textContent = `${t.utilidad_estimada > 0 ? "+" : ""}${fmtCurrency(t.utilidad_estimada)}`;
  utilEl.className = `mono ${t.utilidad_estimada > 0 ? "positive" : t.utilidad_estimada < 0 ? "negative" : ""}`;

  const balEl = $("#rep-balance");
  balEl.textContent = `${t.balance > 0 ? "+" : ""}${fmtCurrency(t.balance)}`;
  balEl.className = `mono ${t.balance > 0 ? "positive" : t.balance < 0 ? "negative" : ""}`;

  $("#rep-ops").textContent = `${t.operaciones.toLocaleString("es-MX")}${
    t.ajustes ? ` (${t.ajustes} ${t.ajustes === 1 ? "ajuste" : "ajustes"})` : ""
  }`;

  const opsBadge = $("#nav-count-ops");
  opsBadge.textContent = t.operaciones;
  opsBadge.classList.toggle("hidden", t.operaciones === 0);

  renderCashflowSvg(data.serie_diaria);

  const topEl = $("#rep-top-list");
  if (!data.top_productos.length) {
    topEl.innerHTML = `<div class="muted" style="font-size:13px">Sin ventas registradas en este periodo</div>`;
  } else {
    const maxRev = Math.max(...data.top_productos.map((x) => x.ingresos), 1);
    topEl.innerHTML = data.top_productos
      .map(
        (x) => `
        <div class="ranked-item">
          <div class="ranked-row">
            <span><span class="mono muted">${fmtSku(x.id_visible)}</span> ${esc(x.producto)}</span>
            <span class="mono">${fmtCurrency(x.ingresos)}</span>
          </div>
          <div class="bar-track"><div class="bar-fill" style="width:${Math.max(4, (x.ingresos / maxRev) * 100)}%"></div></div>
        </div>`
      )
      .join("");
  }

  const restockEl = $("#rep-restock-list");
  if (!data.reposicion.length) {
    restockEl.innerHTML = `<div class="muted" style="font-size:13px">Todos los productos están por encima de su mínimo</div>`;
  } else {
    restockEl.innerHTML = data.reposicion
      .map((x) => {
        const pct = x.minimo > 0 ? Math.min(100, (x.cantidad / x.minimo) * 100) : 0;
        return `
        <div class="ranked-item">
          <div class="ranked-row">
            <span><span class="mono muted">${fmtSku(x.id_visible)}</span> ${esc(x.producto)}</span>
            <span class="mono muted">${fmtQty(x.cantidad)}/${fmtQty(x.minimo)} ${esc(x.unidad)} · pedir +${fmtQty(x.sugerido)}</span>
          </div>
          <div class="bar-track"><div class="bar-fill warn" style="width:${Math.max(4, pct)}%"></div></div>
        </div>`;
      })
      .join("");
  }

  renderReportHistoryTable();
}

/* Smooth cubic-Bezier mirrored chart with progressive stroke-draw animation */
function smoothCurvePath(pts) {
  if (!pts.length) return "";
  if (pts.length === 1) return `M ${pts[0].x} ${pts[0].y}`;
  let d = `M ${pts[0].x.toFixed(1)} ${pts[0].y.toFixed(1)}`;
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[i];
    const p1 = pts[i + 1];
    const cx = (p0.x + p1.x) / 2;
    d += ` C ${cx.toFixed(1)} ${p0.y.toFixed(1)}, ${cx.toFixed(1)} ${p1.y.toFixed(1)}, ${p1.x.toFixed(1)} ${p1.y.toFixed(1)}`;
  }
  return d;
}

function animateStrokeDraw(pathEl, duration = 420) {
  if (!pathEl || typeof pathEl.getTotalLength !== "function") return;
  const len = pathEl.getTotalLength();
  if (!len) return;
  pathEl.style.strokeDasharray = `${len}`;
  pathEl.style.strokeDashoffset = `${len}`;
  pathEl.style.transition = "none";
  requestAnimationFrame(() => {
    pathEl.style.transition = `stroke-dashoffset ${duration}ms cubic-bezier(0.22, 1, 0.36, 1)`;
    pathEl.style.strokeDashoffset = "0";
  });
}

function renderCashflowSvg(series) {
  const box = $("#cashflow-chart");
  const readout = $("#chart-hover-readout");
  if (!series.length) {
    box.innerHTML = `<span class="muted" style="font-size:13px">Consulta un rango con movimientos para ver el flujo</span>`;
    return;
  }

  const display =
    series.length === 1
      ? [
          { fecha: "", label: "", ventas: 0, compras: 0, pad: true },
          series[0],
          { fecha: "", label: "", ventas: 0, compras: 0, pad: true },
        ]
      : series.length === 2
      ? [
          { fecha: "", label: "", ventas: 0, compras: 0, pad: true },
          series[0],
          series[1],
          { fecha: "", label: "", ventas: 0, compras: 0, pad: true },
        ]
      : series;

  const W = 720;
  const H = 224;
  const padL = 62;
  const padR = 16;
  const padT = 14;
  const padB = 26;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;
  const midY = padT + plotH * 0.54;
  const upH = midY - padT;
  const downH = padT + plotH - midY;

  const maxVentas = Math.max(...series.map((d) => d.ventas), 0);
  const maxCompras = Math.max(...series.map((d) => d.compras), 0);
  const scaleMax = Math.max(maxVentas, maxCompras, 1);

  const fmtTick = (v) => {
    if (v === 0) return "0";
    if (v >= 1000) return `$${(v / 1000).toFixed(v >= 10000 ? 0 : 1)}k`;
    return `$${Math.round(v)}`;
  };

  const gridTicks = [
    { y: padT, lbl: fmtTick(scaleMax) },
    { y: midY - upH * 0.5, lbl: fmtTick(scaleMax * 0.5) },
    { y: midY, lbl: "0", zero: true },
    { y: midY + downH * 0.5, lbl: fmtTick(scaleMax * 0.5) },
    { y: padT + plotH, lbl: fmtTick(scaleMax) },
  ];

  let gridSvg = "";
  for (const t of gridTicks) {
    gridSvg += `<line x1="${padL}" y1="${t.y.toFixed(1)}" x2="${W - padR}" y2="${t.y.toFixed(1)}" stroke="${
      t.zero ? "var(--chart-zero)" : "var(--chart-grid)"
    }" stroke-width="1"/>`;
    gridSvg += `<text x="${padL - 10}" y="${(t.y + 3.5).toFixed(1)}" text-anchor="end" fill="var(--text-muted)" font-size="10" class="mono">${t.lbl}</text>`;
  }

  const n = display.length;
  const xStep = n > 1 ? plotW / (n - 1) : 0;
  const vPts = display.map((d, i) => ({
    x: padL + i * xStep,
    y: midY - (d.ventas / scaleMax) * upH,
    d,
  }));
  const cPts = display.map((d, i) => ({
    x: padL + i * xStep,
    y: midY + (d.compras / scaleMax) * downH,
    d,
  }));

  const vLine = smoothCurvePath(vPts);
  const vArea = `${vLine} L ${vPts[vPts.length - 1].x.toFixed(1)} ${midY.toFixed(1)} L ${vPts[0].x.toFixed(1)} ${midY.toFixed(1)} Z`;

  const cLine = smoothCurvePath(cPts);
  const cArea = `${cLine} L ${cPts[cPts.length - 1].x.toFixed(1)} ${midY.toFixed(1)} L ${cPts[0].x.toFixed(1)} ${midY.toFixed(1)} Z`;

  const labelStep = Math.max(1, Math.ceil(n / 7));
  let labelsSvg = "";
  let hitsSvg = "";
  display.forEach((d, i) => {
    const x = padL + i * xStep;
    if (!d.pad && (i % labelStep === 0 || i === n - 1 || series.length <= 4)) {
      labelsSvg += `<text x="${x.toFixed(1)}" y="${(H - 4).toFixed(1)}" text-anchor="middle" fill="var(--text-muted)" font-size="10" class="mono">${esc(d.label)}</text>`;
    }
    if (!d.pad) {
      const hw = Math.max(24, xStep || 60);
      hitsSvg += `<rect class="chart-hit" data-i="${i}" x="${(x - hw / 2).toFixed(1)}" y="${padT}" width="${hw.toFixed(1)}" height="${plotH}" fill="transparent" style="cursor:crosshair"/>`;
    }
  });

  const defs = `
    <defs>
      <linearGradient id="gradVentas" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="var(--accent)" stop-opacity="0.28"/>
        <stop offset="100%" stop-color="var(--accent)" stop-opacity="0.01"/>
      </linearGradient>
      <linearGradient id="gradCompras" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="var(--chart-secondary)" stop-opacity="0.02"/>
        <stop offset="100%" stop-color="var(--chart-secondary)" stop-opacity="0.22"/>
      </linearGradient>
    </defs>`;

  box.innerHTML = `
    <svg class="chart-svg" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">
      ${defs}
      ${gridSvg}
      <path class="chart-area-fade" d="${vArea}" fill="url(#gradVentas)"/>
      <path id="curve-ventas" d="${vLine}" fill="none" stroke="var(--accent)" stroke-width="2" stroke-linecap="round"/>
      <path class="chart-area-fade" d="${cArea}" fill="url(#gradCompras)"/>
      <path id="curve-compras" d="${cLine}" fill="none" stroke="var(--chart-secondary)" stroke-width="1.6" stroke-linecap="round"/>
      ${labelsSvg}
      <g id="chart-hover-layer" style="pointer-events:none;opacity:0;transition:opacity 120ms">
        <line id="hover-line" x1="0" y1="${padT}" x2="0" y2="${padT + plotH}" stroke="var(--border-strong)" stroke-width="1" stroke-dasharray="3 3"/>
        <circle id="hover-dot-v" r="4" fill="var(--accent)" stroke="var(--card)" stroke-width="2"/>
        <circle id="hover-dot-c" r="3.5" fill="var(--chart-secondary)" stroke="var(--card)" stroke-width="2"/>
      </g>
      ${hitsSvg}
    </svg>`;

  animateStrokeDraw(box.querySelector("#curve-ventas"), 420);
  animateStrokeDraw(box.querySelector("#curve-compras"), 460);

  const hoverLayer = box.querySelector("#chart-hover-layer");
  const hoverLine = box.querySelector("#hover-line");
  const dotV = box.querySelector("#hover-dot-v");
  const dotC = box.querySelector("#hover-dot-c");

  box.querySelectorAll(".chart-hit").forEach((rect) => {
    rect.addEventListener("mouseenter", () => {
      const idx = Number(rect.dataset.i);
      const vp = vPts[idx];
      const cp = cPts[idx];
      hoverLine.setAttribute("x1", vp.x);
      hoverLine.setAttribute("x2", vp.x);
      dotV.setAttribute("cx", vp.x);
      dotV.setAttribute("cy", vp.y);
      dotC.setAttribute("cx", cp.x);
      dotC.setAttribute("cy", cp.y);
      hoverLayer.style.opacity = "1";
      readout.textContent = `${vp.d.fecha} · Ventas ${fmtCurrency(vp.d.ventas)} · Compras ${fmtCurrency(vp.d.compras)}`;
      readout.style.color = "var(--text-primary)";
    });
    rect.addEventListener("mouseleave", () => {
      hoverLayer.style.opacity = "0";
      readout.textContent = "Ventas arriba · Compras abajo";
      readout.style.color = "var(--text-muted)";
    });
  });
}

/* Filter helper used by segmented buttons & Stock Health legend */
function setInventoryFilter(filterMode) {
  state.invFilter = filterMode;
  $$("#inv-filter-segment .seg-btn").forEach((b) =>
    b.classList.toggle("active", b.dataset.filter === filterMode)
  );
  syncSegmentedIndicator($("#inv-filter-segment"));
  renderInventory();
}

/* Events */
function bindEvents() {
  window.addEventListener("resize", () => syncAllIndicators(true));

  $$(".nav-item").forEach((btn) =>
    btn.addEventListener("click", () => navigate(btn.dataset.view))
  );

  $("#sidebar-cat-list").addEventListener("click", (e) => {
    const btn = e.target.closest("button[data-sidebar-cat]");
    if (!btn) return;
    const cat = btn.dataset.sidebarCat;
    state.invCategory = state.invCategory === cat && state.view === "inventario" ? "" : cat;
    $("#inv-category-filter").value = state.invCategory;
    navigate("inventario");
    setInventoryFilter("all");
    renderCategories();
  });

  $("#btn-theme-toggle").addEventListener("click", () =>
    applyTheme(state.config.theme === "dark" ? "light" : "dark", true)
  );

  // Stock Health Bar legend interactive filtering
  $$(".health-legend-btn").forEach((btn) =>
    btn.addEventListener("click", () => setInventoryFilter(btn.dataset.healthFilter))
  );

  // Settings Modal
  $("#btn-open-settings").addEventListener("click", openSettingsModal);
  $("#btn-close-settings").addEventListener("click", closeSettingsModal);
  $("#settings-modal-backdrop").addEventListener("click", (e) => {
    if (e.target.id === "settings-modal-backdrop") closeSettingsModal();
  });

  $("#btn-save-min-stock").addEventListener("click", async () => {
    const val = parseFloat($("#cfg-min-stock").value);
    if (Number.isNaN(val) || val < 0) {
      toast("Escribe una cantidad mínima válida", "error");
      return;
    }
    try {
      await api("/api/settings", {
        method: "PUT",
        body: JSON.stringify({ stock_minimo_defecto: val }),
      });
      toast(`Stock mínimo guardado (${fmtQty(val)} uds)`, "success");
      await bootstrap();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  $("#btn-backup-db").addEventListener("click", async () => {
    try {
      const res = await api("/api/maintenance/backup", { method: "POST" });
      if (!res.cancelled) toast(`Respaldo guardado en ${res.path}`, "success");
    } catch (err) {
      toast(err.message, "error");
    }
  });

  $("#btn-restore-db").addEventListener("click", async () => {
    if (!confirm("Se reemplazará la base de datos actual con el respaldo seleccionado. ¿Continuar?")) return;
    try {
      const res = await api("/api/maintenance/restore", { method: "POST" });
      if (!res.cancelled) {
        toast("Base de datos restaurada correctamente", "success");
        await bootstrap();
      }
    } catch (err) {
      toast(err.message, "error");
    }
  });

  $("#btn-reset-ids").addEventListener("click", async () => {
    if (!confirm("Esta acción solo es posible con el catálogo completamente vacío. ¿Continuar?")) return;
    try {
      await api("/api/maintenance/reset-ids", { method: "POST" });
      toast("Numeración reiniciada", "success");
    } catch (err) {
      toast(err.message, "error");
    }
  });

  // Inventory controls
  $("#inv-search").addEventListener("input", (e) => {
    state.invSearch = e.target.value;
    renderInventory();
  });

  $$("#inv-filter-segment .seg-btn").forEach((btn) =>
    btn.addEventListener("click", () => setInventoryFilter(btn.dataset.filter))
  );

  $("#inv-category-filter").addEventListener("change", (e) => {
    state.invCategory = e.target.value;
    renderCategories();
    renderInventory();
  });

  $$("#inv-table thead th.sortable").forEach((th) =>
    th.addEventListener("click", () => {
      const key = th.dataset.sort;
      if (state.invSort.key === key) {
        state.invSort.dir = state.invSort.dir === "asc" ? "desc" : "asc";
      } else {
        state.invSort = { key, dir: "asc" };
      }
      renderInventory();
    })
  );

  $("#inv-tbody").addEventListener("click", (e) => {
    const tr = e.target.closest("tr[data-sku]");
    if (tr) openDrawer(Number(tr.dataset.sku));
  });

  $("#btn-new-product").addEventListener("click", () => openProductModal(null));
  $("#btn-export-catalog").addEventListener("click", async () => {
    try {
      const res = await api("/api/exports/catalog", { method: "POST" });
      if (!res.cancelled) toast(`Catálogo exportado a ${res.path}`, "success");
    } catch (err) {
      toast(err.message, "error");
    }
  });

  // Drawer
  $("#btn-close-drawer").addEventListener("click", closeDrawer);
  $("#drawer-backdrop").addEventListener("click", closeDrawer);

  $("#btn-drawer-edit").addEventListener("click", () => {
    const prod = state.products.find((p) => p.id_visible === state.selectedSku);
    if (prod) openProductModal(prod);
  });

  $("#btn-drawer-delete").addEventListener("click", async () => {
    const prod = state.products.find((p) => p.id_visible === state.selectedSku);
    if (!prod) return;
    if (!confirm(`¿Mover "${prod.nombre}" (${fmtSku(prod.id_visible)}) a la papelera?`)) return;
    try {
      await api(`/api/products/${prod.id_visible}`, { method: "DELETE" });
      toast(`Producto ${fmtSku(prod.id_visible)} movido a papelera`);
      closeDrawer();
      await bootstrap();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  $("#btn-drawer-restore").addEventListener("click", async () => {
    const sku = state.selectedSku;
    if (!sku) return;
    try {
      await api(`/api/products/${sku}/restore`, { method: "POST" });
      toast(`Producto ${fmtSku(sku)} restaurado`, "success");
      await bootstrap();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  $("#btn-drawer-purge").addEventListener("click", async () => {
    const prod = state.products.find((p) => p.id_visible === state.selectedSku);
    if (!prod) return;
    if (!confirm(`Se eliminará "${prod.nombre}" y su historial definitivamente. ¿Continuar?`)) return;
    try {
      await api(`/api/products/${prod.id_visible}/purge`, { method: "DELETE" });
      toast(`Producto ${fmtSku(prod.id_visible)} eliminado definitivamente`);
      closeDrawer();
      await bootstrap();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  $("#btn-drawer-adj").addEventListener("click", async () => {
    if (!state.selectedSku) return;
    const qty = parseFloat($("#drawer-adj-qty").value);
    const nota = $("#drawer-adj-note").value.trim();
    if (Number.isNaN(qty) || qty === 0) {
      toast("Escribe un ajuste distinto de cero", "error");
      return;
    }
    try {
      await api("/api/movements", {
        method: "POST",
        body: JSON.stringify({ id_visible: state.selectedSku, tipo: "ajuste", cantidad: qty, nota }),
      });
      $("#drawer-adj-qty").value = "";
      $("#drawer-adj-note").value = "";
      toast("Ajuste aplicado", "success");
      await bootstrap();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  // Product Modal
  $("#btn-close-modal").addEventListener("click", closeProductModal);
  $("#btn-cancel-modal").addEventListener("click", closeProductModal);
  $("#product-modal-backdrop").addEventListener("click", (e) => {
    if (e.target.id === "product-modal-backdrop") closeProductModal();
  });
  $("#product-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const errEl = $("#product-form-error");
    errEl.classList.add("hidden");
    const payload = {
      id_visible: parseInt($("#prod-id").value, 10),
      nombre: $("#prod-nombre").value.trim(),
      categoria: $("#prod-categoria").value.trim() || "General",
      cantidad: parseFloat($("#prod-cantidad").value),
      stock_minimo: parseFloat($("#prod-stock-min").value || "0"),
      precio: parseFloat($("#prod-precio").value),
      costo: parseFloat($("#prod-costo").value),
      unidad: $("#prod-unidad").value,
    };
    try {
      if (state.editingSku !== null) {
        await api(`/api/products/${state.editingSku}`, {
          method: "PUT",
          body: JSON.stringify(payload),
        });
        toast(`Producto ${fmtSku(payload.id_visible)} actualizado`, "success");
        if (state.selectedSku === state.editingSku) {
          state.selectedSku = payload.id_visible;
        }
      } else {
        await api("/api/products", { method: "POST", body: JSON.stringify(payload) });
        toast(`Producto ${fmtSku(payload.id_visible)} registrado`, "success");
      }
      closeProductModal();
      await bootstrap();
    } catch (err) {
      errEl.textContent = err.message;
      errEl.classList.remove("hidden");
    }
  });

  // Ventas y Compras (Batch)
  $("#ops-search").addEventListener("input", (e) => {
    state.opsSearch = e.target.value;
    renderOpsCatalog();
  });

  $("#ops-search").addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      const q = e.target.value.trim();
      const exact = state.products.find((p) => !p.is_deleted && String(p.id_visible) === q);
      if (exact) {
        addToCart(exact.id_visible);
        e.target.value = "";
        state.opsSearch = "";
        renderOpsCatalog();
        e.preventDefault();
      }
    }
  });

  $("#ops-category-filter").addEventListener("change", (e) => {
    state.opsCategory = e.target.value;
    renderOpsCatalog();
  });

  $("#ops-catalog-list").addEventListener("click", (e) => {
    const btn = e.target.closest("button[data-add-sku]");
    if (btn) addToCart(Number(btn.dataset.addSku));
  });

  $$("#ops-type-segment .seg-btn").forEach((btn) =>
    btn.addEventListener("click", () => {
      state.opsType = btn.dataset.op;
      $$("#ops-type-segment .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
      syncSegmentedIndicator($("#ops-type-segment"));
      $("#ops-error").classList.add("hidden");
      renderOpsCatalog();
      renderCart();
    })
  );

  $("#btn-ops-clear").addEventListener("click", () => {
    state.cart = [];
    $("#ops-error").classList.add("hidden");
    renderOpsCatalog();
    renderCart();
  });

  $("#ops-cart-list").addEventListener("click", (e) => {
    const rem = e.target.closest("button[data-remove-sku]");
    if (rem) {
      removeFromCart(Number(rem.dataset.removeSku));
      return;
    }
    const step = e.target.closest("button[data-step-sku]");
    if (step) {
      const sku = Number(step.dataset.stepSku);
      const delta = Number(step.dataset.step);
      const item = state.cart.find((c) => c.id_visible === sku);
      if (!item) return;
      let next = Number(item.cantidad) + delta;
      if (state.opsType !== "ajuste" && next <= 0) {
        removeFromCart(sku);
        return;
      }
      if (state.opsType === "ajuste" && next === 0) {
        next = delta > 0 ? 1 : -1;
      }
      item.cantidad = next;
      const input = $(`input[data-qty-sku="${sku}"]`);
      if (input) input.value = next;
      renderCartSummaryOnly();
    }
  });

  $("#ops-cart-list").addEventListener("input", (e) => {
    const inp = e.target.closest("input[data-qty-sku]");
    if (!inp) return;
    const sku = Number(inp.dataset.qtySku);
    const val = parseFloat(inp.value);
    updateCartQty(sku, val);
  });

  $("#btn-ops-confirm").addEventListener("click", confirmBatchOperation);

  // Historial e Informes
  $$("#rep-preset-segment .seg-btn").forEach((btn) =>
    btn.addEventListener("click", () => setReportPreset(btn.dataset.preset))
  );
  $("#btn-query-report").addEventListener("click", () => {
    $("#rep-title-context").textContent = "Rango";
    loadReport();
  });
  $("#btn-export-report").addEventListener("click", async () => {
    try {
      const res = await api("/api/exports/report", {
        method: "POST",
        body: JSON.stringify({ start: $("#rep-start").value, end: $("#rep-end").value }),
      });
      if (!res.cancelled) toast(`Informe exportado a ${res.path}`, "success");
    } catch (err) {
      toast(err.message, "error");
    }
  });

  $$("#rep-type-filter .seg-btn").forEach((btn) =>
    btn.addEventListener("click", () => {
      state.repTypeFilter = btn.dataset.filter;
      $$("#rep-type-filter .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
      syncSegmentedIndicator($("#rep-type-filter"));
      renderReportHistoryTable();
    })
  );

  $("#rep-history-search").addEventListener("input", (e) => {
    state.repSearch = e.target.value;
    renderReportHistoryTable();
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (!$("#product-modal-backdrop").classList.contains("hidden")) closeProductModal();
      else if (!$("#settings-modal-backdrop").classList.contains("hidden")) closeSettingsModal();
      else if ($("#kardex-drawer").classList.contains("open")) closeDrawer();
    }
    if (!e.ctrlKey) return;
    if (e.key.toLowerCase() === "k") {
      e.preventDefault();
      if (state.view === "operaciones") $("#ops-search").focus();
      else if (state.view === "informes") $("#rep-history-search").focus();
      else $("#inv-search").focus();
    } else if (e.key.toLowerCase() === "n") {
      e.preventDefault();
      navigate("inventario");
      openProductModal(null);
    }
  });
}

/* Init */
bindEvents();
setReportPreset("30d");
bootstrap().catch((err) => toast(err.message, "error"));

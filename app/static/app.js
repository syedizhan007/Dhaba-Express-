// Dhaba Express Online: the web page. READY: you do not need to change this file.
// It only talks to YOUR API with fetch(). Read it to see how a frontend uses an API.

const $ = (id) => document.getElementById(id);
let token = null;
let me = null;
let menu = [];
const knownDishes = new Map();
const cart = new Map(); // dish_id -> quantity
const watching = new Set();
const streams = new Map();
let chatRoomId = null;
let chatCursor = 0;
let chatTimer = null;
let chatLoading = false;

// ---------- Talking to the API ----------

async function api(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (token) headers.Authorization = `Bearer ${token}`;
  if (options.json !== undefined) {
    headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(options.json);
  }
  const response = await fetch(path, { ...options, headers });
  const data = response.headers.get("content-type")?.includes("json") ? await response.json() : null;
  if (!response.ok) throw new Error(errorText(response.status, data));
  return data;
}

function errorText(status, data) {
  if (status === 401 && token) { logout(); return "Please log in again"; }
  const detail = data?.detail;
  if (Array.isArray(detail)) {   // 422 from Pydantic: a list of problems
    return detail.map((d) => `${d.loc.slice(1).join(".")}: ${d.msg}`).join(" · ");
  }
  return detail || `Error ${status}`;
}

function say(text, kind = "ok") {
  $("message").textContent = text;
  $("message").className = kind;
  $("message").setAttribute("role", kind === "error" ? "alert" : "status");
}

function checkoutMessage(text, kind = "ok") {
  const message = $("checkout-message");
  message.textContent = text;
  message.className = kind;
  message.setAttribute("role", kind === "error" ? "alert" : "status");
  message.style.color = kind === "error" ? "var(--chilli)" : "var(--ok)";
}

function validateCredentials(username, password) {
  const normalized = username.trim().toLowerCase();
  if (!/^[a-z0-9_]{3,20}$/.test(normalized)) {
    throw new Error("Username must be 3–20 letters, numbers or underscores (no spaces).");
  }
  if (password.length < 8 || password.length > 64) {
    throw new Error("Password must be 8–64 characters.");
  }
  return normalized;
}

function busy(button, active, label) {
  if (!button) return;
  if (active) button.dataset.label = button.textContent;
  button.disabled = active;
  button.textContent = active ? label : button.dataset.label;
}

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value);
  }
  for (const child of children) node.append(child);  // text stays text: no HTML injection
  return node;
}

// ---------- Log in, register, log out ----------

async function login(username, password) {
  const form = new URLSearchParams({ username: validateCredentials(username, password), password });  // OAuth2 wants form data
  const data = await api("/auth/token", { method: "POST", body: form });
  token = data.access_token;
  $("login-form").reset();
  await start();
}

$("login-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const f = event.target;
  const button = f.querySelector('button[type="submit"]');
  busy(button, true, "Logging in…");
  try { await login(f.username.value, f.password.value); say("Welcome back!"); }
  catch (error) { say(error.message, "error"); }
  finally { busy(button, false); }
});

$("register-btn").addEventListener("click", async () => {
  const f = $("login-form");
  const button = $("register-btn");
  busy(button, true, "Registering…");
  try {
    const username = validateCredentials(f.username.value, f.password.value);
    await api("/auth/register", { method: "POST", json: { username, password: f.password.value } });
    await login(f.username.value, f.password.value);
    say("Account created. Welcome!");
  } catch (error) { say(error.message, "error"); }
  finally { busy(button, false); }
});

function logout() {
  closeChat();
  token = null; me = null;
  $("login-form").reset();
  for (const controller of streams.values()) controller.abort();
  streams.clear(); watching.clear();
  cart.clear(); knownDishes.clear(); menu = [];
  staffDishes = [];
  clearStaffDish();
  checkoutMessage("");
  $("order-form").reset();
  drawCart();
  say("");
  show();
}

// ---------- Screens ----------

function show() {
  $("login-box").hidden = !!me;
  $("shop").hidden = !me || me.role !== "customer";
  $("staff").hidden = !me || me.role !== "staff";
  $("who").replaceChildren();
  if (me) {
    $("who").append(el("span", {}, `${me.username} (${me.role})`), el("button", { onclick: logout }, "Log out"));
  }
}

async function start() {
  me = await api("/auth/me");
  show();
  if (me.role === "staff") { await loadReport(); await loadStaffMenu(); }
  else { await loadMenu(); await loadOrders(); }
}

// ---------- Customer: menu, cart, orders ----------

async function loadMenu() {
  $("menu").textContent = "Loading menu…";
  const filters = new FormData($("menu-filters"));
  const params = new URLSearchParams();
  for (const [key, value] of filters) if (value) params.set(key, value);
  menu = await api(`/menu${params.size ? `?${params}` : ""}`);
  for (const dish of menu) knownDishes.set(dish.id, dish);
  $("menu").replaceChildren(...menu.map((dish) => el("div", { class: "dish" },
    el("img", { class: "dish-photo", src: `/menu/${dish.id}/photo`, alt: "",
      onerror: (event) => event.currentTarget.remove() }),
    el("span", { class: "name" }, dish.name),
    el("span", {}, `Rs ${dish.price} `, dish.spicy ? el("span", { class: "tag spicy" }, "spicy") : ""),
    el("button", { class: "small", "aria-label": `Add ${dish.name} to cart`, onclick: () => addToCart(dish.id) }, "Add"),
  )));
  drawCart();
  if (!menu.length) $("menu").textContent = "No dishes match these filters.";
}

$("menu-filters").addEventListener("submit", (event) => {
  event.preventDefault();
  loadMenu().catch((error) => say(error.message, "error"));
});

function addToCart(dishId) {
  if (!cart.has(dishId) && cart.size >= 10) {
    say("A single order can contain up to 10 different dishes.", "error");
    checkoutMessage("Remove a dish before adding another (maximum 10 different dishes).", "error");
    return;
  }
  checkoutMessage("");
  cart.set(dishId, Math.min((cart.get(dishId) || 0) + 1, 20));
  drawCart();
}

function drawCart() {
  let total = 0;
  const rows = [];
  for (const [dishId, quantity] of cart) {
    const dish = knownDishes.get(dishId);
    if (!dish) continue;
    total += dish.price * quantity;
    rows.push(el("li", {},
      el("span", {}, `${quantity} x ${dish.name}`),
      el("span", { class: "row" },
        el("button", { class: "small ghost", "aria-label": `Decrease ${dish.name} quantity`, onclick: () => { if (quantity === 1) cart.delete(dishId); else cart.set(dishId, quantity - 1); drawCart(); } }, "−"),
        el("button", { class: "small ghost", "aria-label": `Remove ${dish.name} from cart`, onclick: () => { cart.delete(dishId); drawCart(); } }, "Remove")),
    ));
  }
  $("cart").replaceChildren(...(rows.length ? rows : [el("li", {}, "Nothing yet. Add dishes from the menu.")]));
  $("cart-total").textContent = total;  // only a preview: the API calculates the real total
  const placeButton = $("place-order-btn");
  if (placeButton.textContent !== "Placing…") placeButton.disabled = cart.size === 0;
  $("checkout-help").textContent = cart.size
    ? "Verify your cart and enter a fictional delivery address."
    : "Add at least one dish to enable checkout.";
}

$("demo-address").addEventListener("click", () => {
  $("order-form").elements.address.value = "House 12, Street 4, Demo Karachi";
  $("order-form").elements.address.focus();
});

$("order-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  const button = $("place-order-btn");
  if (button.disabled) return;
  const items = [...cart].map(([dish_id, quantity]) => ({ dish_id, quantity }));
  const address = form.elements.address.value.trim();
  const note = form.elements.note.value.trim();
  if (!items.length || items.length > 10) {
    checkoutMessage("Add 1–10 different dishes before placing your order.", "error");
    return;
  }
  if (address.length < 10 || address.length > 200) {
    checkoutMessage("Enter a fictional delivery address of 10–200 characters, or use the sample address.", "error");
    form.elements.address.focus();
    return;
  }
  if (note.length > 200) {
    checkoutMessage("Note must be 200 characters or fewer.", "error");
    return;
  }
  checkoutMessage("");
  busy(button, true, "Placing…");
  try {
    const order = await api("/orders", {
      method: "POST",
      json: { items, address, note: note || null },
    });
    cart.clear(); drawCart();
    const placed = `Order ${order.id} placed: Rs ${order.total}. Watch it below.`;
    checkoutMessage(placed); say(placed);
    try {
      await loadOrders();
      watch(order.id);
    } catch {
      checkoutMessage(`Order ${order.id} was placed successfully. Use Refresh below to see its status.`);
    }
  } catch (error) {
    checkoutMessage(error.message, "error");
    say(error.message, "error");
  } finally {
    busy(button, false);
    drawCart();
  }
});

async function loadOrders() {
  $("orders").textContent = "Loading orders…";
  const params = new URLSearchParams({ limit: "20" });
  if ($("order-status").value) params.set("status", $("order-status").value);
  const orders = await api(`/orders?${params}`);
  $("orders").replaceChildren(...orders.map(drawOrder));
  if (!orders.length) $("orders").append(el("li", {}, "No orders to show."));
  orders.filter((o) => !["delivered", "failed", "cancelled"].includes(o.status)).forEach((o) => watch(o.id));
}

function drawOrder(order) {
  const items = order.items.map((i) => `${i.quantity} x ${i.dish_name}`).join(", ");
  const cancel = el("button", { class: "small ghost", "aria-label": `Cancel order ${order.id}`, onclick: () => cancelOrder(order.id) }, "Cancel");
  cancel.hidden = order.status !== "placed";
  return el("li", { id: `order-${order.id}` },
    el("div", { class: "row between" },
      el("b", {}, `Order ${order.id} · Rs ${order.total}`),
      el("span", { class: `status ${order.status}` }, order.status)),
    el("div", {}, items),
    el("div", { class: "hint minutes" }, order.delivery_minutes ? `Delivery in about ${order.delivery_minutes} minutes` : ""),
    cancel,
    el("button", { class: "small ghost", "aria-label": `Open chat for order ${order.id}`,
      onclick: () => openChat(order.id) }, "Chat"),
  );
}

$("refresh-btn").addEventListener("click", () => loadOrders().catch((e) => say(e.message, "error")));
$("order-status").addEventListener("change", () => loadOrders().catch((e) => say(e.message, "error")));

async function cancelOrder(orderId) {
  try { await api(`/orders/${orderId}/cancel`, { method: "POST" }); say(`Order ${orderId} cancelled`); await loadOrders(); }
  catch (error) { say(error.message, "error"); }
}

// ---------- Live status with Server-Sent Events ----------
// The browser's EventSource cannot send our token, so we read the stream with fetch().

async function watch(orderId) {
  if (watching.has(orderId)) return;
  watching.add(orderId);
  const controller = new AbortController();
  streams.set(orderId, controller);
  let terminal = false;
  const watchToken = token;
  try {
    const response = await fetch(`/orders/${orderId}/events`, { headers: { Authorization: `Bearer ${token}` }, signal: controller.signal });
    if (!response.ok) throw new Error(errorText(response.status, await response.json()));
    const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
    let buffer = "";
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += value.replaceAll("\r", "");
      const messages = buffer.split("\n\n");
      buffer = messages.pop();          // the last part may be unfinished
      for (const message of messages) {
        const data = message.split("\n").filter((l) => l.startsWith("data:")).map((l) => l.slice(5).trim()).join("\n");
        if (data) {
          const update = JSON.parse(data);
          showStatus(update);
          terminal = ["delivered", "failed", "cancelled"].includes(update.status);
        }
      }
    }
  } catch (error) {
    if (error.name !== "AbortError") say(`Live status disconnected: ${error.message}. Refresh orders to reconnect.`, "error");
  } finally {
    watching.delete(orderId); streams.delete(orderId);
    if (!terminal && !controller.signal.aborted && token && $(`order-${orderId}`)) {
      setTimeout(() => {
        if (token === watchToken && $(`order-${orderId}`) && !controller.signal.aborted) watch(orderId);
      }, 2000);
    }
  }
}

function showStatus(event) {
  const row = $(`order-${event.order_id}`);
  if (!row) return;
  const badge = row.querySelector(".status");
  badge.textContent = event.status;
  badge.className = `status ${event.status}`;
  row.querySelector("button").hidden = event.status !== "placed";
  if (event.delivery_minutes) row.querySelector(".minutes").textContent = `Delivery in about ${event.delivery_minutes} minutes`;
}

// ---------- Order-room messages ----------

function closeChat() {
  if (chatTimer) clearInterval(chatTimer);
  chatTimer = null;
  chatRoomId = null;
  chatCursor = 0;
  $("chat-room").hidden = true;
  $("chat-messages").replaceChildren();
}

$("chat-close").addEventListener("click", closeChat);

function appendChat(messages) {
  for (const message of messages) {
    $("chat-messages").append(el("li", {},
      el("b", {}, message.sender_role === "staff" ? "Staff" : "Customer"),
      el("div", {}, message.body)));
    chatCursor = Math.max(chatCursor, message.id);
  }
}

async function loadChat() {
  if (!chatRoomId || chatLoading) return;
  const room = chatRoomId;
  chatLoading = true;
  try {
    const messages = await api(`/orders/${room}/chat?after=${chatCursor}`);
    if (room === chatRoomId) appendChat(messages);
  } catch (error) { if (room === chatRoomId) $("chat-message").textContent = error.message; }
  finally { chatLoading = false; }
}

async function openChat(orderId) {
  closeChat();
  $("chat-message").textContent = "Loading messages…";
  try {
    const messages = await api(`/orders/${orderId}/chat`);
    chatRoomId = orderId;
    $("chat-title").textContent = `Order ${orderId} room`;
    $("chat-room").hidden = false;
    $("chat-message").textContent = "Messages are visible to this customer and staff.";
    appendChat(messages);
    chatTimer = setInterval(loadChat, 3000);
    $("chat-form").elements.body.focus();
  } catch (error) { say(error.message, "error"); }
}

$("staff-chat-open").addEventListener("submit", (event) => {
  event.preventDefault();
  openChat(Number(event.target.elements.order_id.value));
});

$("chat-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!chatRoomId) return;
  const input = event.target.elements.body;
  const body = input.value.trim();
  if (!body) return;
  const button = event.target.querySelector('button[type="submit"]');
  busy(button, true, "Sending…");
  try {
    await api(`/orders/${chatRoomId}/chat`, { method: "POST", json: { body } });
    input.value = "";
    $("chat-message").textContent = "Message sent.";
    await loadChat();
  } catch (error) { $("chat-message").textContent = error.message; }
  finally { busy(button, false); }
});

// ---------- Staff: kitchen and report ----------

let staffDishes = [];

function menuNotice(text, error = false) {
  const target = $("staff-menu-message");
  target.textContent = text;
  target.className = error ? "error" : "ok";
  target.setAttribute("role", error ? "alert" : "status");
}

function clearStaffDish() {
  $("staff-menu-form").reset();
  $("staff-menu-form").elements.dish_id.value = "";
  $("staff-menu-save").textContent = "Add dish";
  $("staff-photo-form").hidden = true;
  $("staff-photo-form").reset();
}

$("staff-menu-clear").addEventListener("click", clearStaffDish);
$("staff-menu-refresh").addEventListener("click", () => loadStaffMenu().catch((e) => menuNotice(e.message, true)));

async function loadStaffMenu() {
  $("staff-menu-list").textContent = "Loading dishes…";
  staffDishes = await api("/staff/menu");
  const rows = staffDishes.map((dish) => el("div", { class: "dish" },
    ...(dish.available ? [el("img", { class: "dish-photo", src: `/menu/${dish.id}/photo`, alt: "",
      onerror: (event) => event.currentTarget.remove() })] : []),
    el("b", {}, dish.name),
    el("span", {}, `Rs ${dish.price} · ${dish.spicy ? "spicy" : "mild"} · ${dish.available ? "available" : "sold out"}`),
    el("button", { type: "button", class: "small ghost", "aria-label": `Edit ${dish.name}`,
      onclick: () => {
        const form = $("staff-menu-form").elements;
        form.dish_id.value = dish.id;
        form.name.value = dish.name;
        form.price.value = dish.price;
        form.spicy.checked = dish.spicy;
        form.available.checked = dish.available;
        $("staff-menu-save").textContent = "Save changes";
        $("staff-photo-form").hidden = false;
        form.name.focus();
      } }, "Edit")));
  $("staff-menu-list").replaceChildren(...rows);
  if (!rows.length) $("staff-menu-list").textContent = "No dishes yet.";
}

$("staff-menu-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target.elements;
  const id = form.dish_id.value;
  const payload = { name: form.name.value.trim(), price: Number(form.price.value),
    spicy: form.spicy.checked, available: form.available.checked };
  const button = $("staff-menu-save");
  busy(button, true, "Saving…");
  try {
    await api(id ? `/staff/menu/${id}` : "/staff/menu", {
      method: id ? "PATCH" : "POST", json: payload });
    menuNotice(id ? "Dish updated." : "Dish added.");
    clearStaffDish();
    await loadStaffMenu();
  } catch (error) { menuNotice(error.message, true); }
  finally {
    busy(button, false);
    if (!form.dish_id.value) button.textContent = "Add dish";
  }
});

$("staff-photo-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const dishId = $("staff-menu-form").elements.dish_id.value;
  const file = $("staff-photo").files[0];
  if (!dishId || !file) return;
  if (file.size > 1_000_000) { menuNotice("Photo must be 1 MB or less.", true); return; }
  const button = event.target.querySelector('button[type="submit"]');
  busy(button, true, "Uploading…");
  try {
    const data = new FormData(); data.append("file", file);
    await api(`/staff/menu/${dishId}/photo`, { method: "POST", body: data });
    menuNotice("Photo uploaded.");
    await loadStaffMenu();
  } catch (error) { menuNotice(error.message, true); }
  finally { busy(button, false); }
});

$("cook-btn").addEventListener("click", async () => {
  const button = $("cook-btn");
  busy(button, true, "Starting…");
  try {
    const result = await api("/kitchen/cook", { method: "POST" });
    $("cook-result").textContent = `${result.waiting} ${result.waiting === 1 ? "order" : "orders"} went to the kitchen`;
    await loadReport();
  } catch (error) { say(error.message, "error"); }
  finally { busy(button, false); }
});

$("report-btn").addEventListener("click", () => loadReport().catch((e) => say(e.message, "error")));

async function loadReport() {
  $("report").textContent = "Loading report…";
  const r = await api("/reports/sales");
  const statuses = Object.entries(r.by_status).map(([s, n]) => `${s}: ${n}`).join(", ") || "none";
  $("report").replaceChildren(el("div", { class: "report" },
    el("div", {}, "Orders", el("b", {}, String(r.orders))),
    el("div", {}, "Revenue", el("b", {}, `Rs ${r.revenue}`)),
    el("div", {}, "Best seller", el("b", {}, r.best_seller || "none")),
  ), el("p", { class: "hint" }, `By status: ${statuses}`));
}

// ---------- Start ----------
show();

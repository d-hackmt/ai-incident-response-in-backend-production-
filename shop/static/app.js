// ChaiCart storefront: menu, search, categories, cart (saved in localStorage), checkout.
const $ = (id) => document.getElementById(id);
const FREE_DELIVERY_ABOVE = 299, DELIVERY_FEE = 20;
const cart = JSON.parse(localStorage.getItem("chaicart") || "{}"); // product id -> qty
let menu = [], category = "All";

const esc = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

function toast(text, isError = false) {
  const el = $("toast");
  el.textContent = text;
  el.className = `toast show${isError ? " error" : ""}`;
  clearTimeout(el.timer);
  el.timer = setTimeout(() => (el.className = "toast"), 3000);
}

async function loadMenu() {
  $("products").innerHTML = '<div class="glass skeleton"></div>'.repeat(6);
  try {
    const res = await fetch("/api/products");
    if (!res.ok) throw new Error((await res.json()).detail);
    menu = await res.json();
    renderCategories();
    renderMenu();
    renderCart();
  } catch (err) {
    $("products").innerHTML = `<div class="glass error-box"><h3>😞 ${esc(err.message || "Shop is unavailable")}</h3>
      <button class="add" onclick="loadMenu()">Try again</button></div>`;
  }
}

function renderCategories() {
  const cats = ["All", ...new Set(menu.map((p) => p.category))];
  $("categories").innerHTML = cats
    .map((c) => `<button class="chip ${c === category ? "active" : ""}" onclick="setCategory('${c}')">${c}</button>`)
    .join("");
}

function setCategory(c) {
  category = c;
  renderCategories();
  renderMenu();
}

function control(p) {
  const qty = cart[p.id] || 0;
  return qty
    ? `<div class="stepper"><button onclick="change(${p.id},-1)" aria-label="Remove one">−</button><span>${qty}</span><button onclick="change(${p.id},1)" aria-label="Add one">+</button></div>`
    : `<button class="add" onclick="change(${p.id},1)">Add</button>`;
}

function renderMenu() {
  const q = $("search").value.toLowerCase();
  const items = menu.filter((p) => (category === "All" || p.category === category) && p.name.toLowerCase().includes(q));
  $("products").innerHTML = items.length
    ? items.map((p) => `<article class="glass card"><div class="emoji">${p.emoji}</div><h3>${esc(p.name)}</h3>
        <p>${esc(p.description)}</p><div class="row"><span class="price">₹${p.price}</span>${control(p)}</div></article>`).join("")
    : '<div class="glass empty">No items match your search ☕</div>';
}

function change(id, delta) {
  cart[id] = Math.max(0, (cart[id] || 0) + delta);
  if (!cart[id]) delete cart[id];
  localStorage.setItem("chaicart", JSON.stringify(cart));
  renderMenu();
  renderCart();
}

function renderCart() {
  const lines = Object.entries(cart).map(([id, qty]) => ({ ...menu.find((p) => p.id == id), qty })).filter((l) => l.name);
  const subtotal = lines.reduce((s, l) => s + l.price * l.qty, 0);
  const delivery = subtotal && subtotal <= FREE_DELIVERY_ABOVE ? DELIVERY_FEE : 0;
  $("cart-items").innerHTML = lines.length
    ? lines.map((l) => `<li><span>${l.emoji}</span><span class="name">${esc(l.name)}</span>${control(l)}</li>`).join("")
    : '<li><span class="muted">Your cart is empty.<br />Add some chai! ☕</span></li>';
  $("subtotal").textContent = subtotal;
  $("delivery").textContent = delivery ? `₹${delivery}` : subtotal ? "FREE" : "₹0";
  $("total").textContent = subtotal + delivery;
  $("free-hint").textContent = subtotal && delivery ? `Add ₹${FREE_DELIVERY_ABOVE + 1 - subtotal} more for free delivery` : "";
  $("cart-count").textContent = lines.reduce((s, l) => s + l.qty, 0);
  $("checkout").disabled = !lines.length;
}

async function loadRecent() {
  const orders = await fetch("/api/orders/recent").then((r) => r.json()).catch(() => []);
  $("recent").innerHTML = orders.length
    ? "<h3>🔥 Just ordered nearby</h3>" + orders.map((o) => `<div><span>Order #${o.id} · ${o.items} items</span><span>${o.time}</span></div>`).join("")
    : "";
}

$("checkout").addEventListener("click", async () => {
  $("checkout").disabled = true;
  $("checkout").textContent = "Placing order…";
  try {
    const res = await fetch("/api/checkout", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ items: cart, note: $("note").value }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Something went wrong");
    Object.keys(cart).forEach((k) => delete cart[k]);
    localStorage.removeItem("chaicart");
    $("note").value = "";
    $("modal-text").textContent = `Order #${data.order_id} · ₹${data.total} · arriving in ~${data.eta_minutes} min 🛵`;
    $("modal").hidden = false;
    renderMenu();
    loadRecent();
  } catch (err) {
    toast(`❌ ${err.message}`, true);
  } finally {
    $("checkout").textContent = "Place order";
    renderCart();
  }
});

$("search").addEventListener("input", renderMenu);
$("modal-close").addEventListener("click", () => ($("modal").hidden = true));
$("cart-toggle").addEventListener("click", () => $("cart").classList.add("open"));
$("cart-close").addEventListener("click", () => $("cart").classList.remove("open"));

loadMenu();
loadRecent();
setInterval(loadRecent, 10000);

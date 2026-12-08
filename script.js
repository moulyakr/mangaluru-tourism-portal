var state = { cat: "All", saved: load("tp_saved", []) };
var timer;

function load(k, d) { try { var v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } }
function store(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
function money(n) { return "₹₹₹".slice(0, n); }
function toast(t) {
  var e = document.getElementById("toast");
  e.textContent = t; e.classList.remove("hidden");
  clearTimeout(toast.t);
  toast.t = setTimeout(function () { e.classList.add("hidden"); }, 2600);
}

async function api(url, opts) {
  var r = await fetch(url, opts);
  var d = await r.json();
  if (!r.ok) throw new Error(d.error || "Something went wrong. Try again.");
  return d;
}

var REG = {};
function cardHTML(b) {
  REG[b.id] = b;
  var on = state.saved.indexOf(b.id) > -1;
  return '<article class="card"><div class="row"><span class="tag' + (b.isNew ? " new" : "") + '">' + esc(b.isNew ? "New · " + b.cat : b.cat) + "</span>" +
    '<button class="save" data-save="' + b.id + '" aria-pressed="' + on + '" aria-label="' + (on ? "Remove " + esc(b.name) + " from saved" : "Save " + esc(b.name)) + '">' + (on ? "♥" : "♡") + "</button></div>" +
    "<h3>" + esc(b.name) + '</h3><div class="row"><span>' + esc(b.area) + '</span><span><span class="rating">' + (b.rating ? b.rating.toFixed(1) + " ★" : "Not rated") + "</span> · " + money(b.price) + "</span></div>" +
    "<p>" + esc(b.desc) + '</p><div class="contact"><a href="tel:' + esc(b.phone.replace(/\s/g, "")) + '">Call ' + esc(b.phone) + "</a><button class=\"btn book\" data-book=\"" + b.id + "\">" + (b.cat === "Food" ? "Reserve a table" : "Book now") + "</button></div></article>";
}

async function render() {
  var p = new URLSearchParams({
    q: document.getElementById("q").value.trim(),
    category: state.cat,
    budget: document.getElementById("budget").value,
    sort: document.getElementById("sort").value
  });
  try {
    var items = await api("/api/businesses?" + p.toString());
    document.getElementById("count").textContent = items.length + (items.length === 1 ? " business found" : " businesses found");
    document.getElementById("list").innerHTML = items.length ? items.map(cardHTML).join("") : '<div class="empty">No businesses match. Clear the search or choose another category.</div>';
  } catch (e) {
    document.getElementById("list").innerHTML = '<div class="empty">Could not load businesses. Check that the Flask server and MySQL are running.</div>';
  }
  renderSaved();
}

async function renderSaved() {
  document.getElementById("savedCount").textContent = state.saved.length;
  var box = document.getElementById("savedList");
  if (!state.saved.length) {
    box.innerHTML = '<div class="empty">Nothing saved yet. Tap the heart on any business in Explore to keep it here.</div>';
    return;
  }
  try {
    var items = await api("/api/businesses?ids=" + state.saved.join(","));
    box.innerHTML = items.map(cardHTML).join("");
  } catch (e) {
    box.innerHTML = '<div class="empty">Could not load saved places.</div>';
  }
}

async function loadCategories() {
  try {
    var cats = await api("/api/categories");
    document.getElementById("chips").innerHTML = ["All"].concat(cats.map(function (c) { return c.name; })).map(function (c) {
      return '<button class="chip" data-cat="' + esc(c) + '" aria-pressed="' + (state.cat === c) + '">' + esc(c) + "</button>";
    }).join("");
    document.querySelector("#addForm select[name=cat]").innerHTML = cats.map(function (c) { return "<option>" + esc(c.name) + "</option>"; }).join("");
  } catch (e) {}
}

function show(v) {
  if (!v) v = "cover";
  if (["cover", "explore", "saved", "booking", "add"].indexOf(v) < 0) v = "explore";
  document.querySelectorAll("[data-panel]").forEach(function (p) { p.classList.toggle("hidden", p.id !== v); });
  document.querySelectorAll("nav button").forEach(function (b) {
    if (b.dataset.view === v) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current");
  });
}

document.addEventListener("click", function (e) {
  var t = e.target.closest("button"); if (!t) return;
  if (t.dataset.view) location.hash = t.dataset.view;
  if (t.dataset.cat) {
    state.cat = t.dataset.cat;
    document.querySelectorAll(".chip").forEach(function (c) { c.setAttribute("aria-pressed", c.dataset.cat === state.cat); });
    render();
  }
  if (t.dataset.book) openBook(+t.dataset.book);
  if (t.dataset.save) {
    var id = +t.dataset.save, i = state.saved.indexOf(id);
    if (i > -1) { state.saved.splice(i, 1); toast("Removed from saved"); } else { state.saved.push(id); toast("Saved"); }
    store("tp_saved", state.saved); render();
  }
});

document.getElementById("q").addEventListener("input", function () { clearTimeout(timer); timer = setTimeout(render, 250); });
["budget", "sort"].forEach(function (id) { document.getElementById(id).addEventListener("input", render); });

document.getElementById("addForm").addEventListener("submit", async function (e) {
  e.preventDefault();
  var f = Object.fromEntries(new FormData(e.target).entries());
  try {
    await api("/api/businesses", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(f) });
    e.target.reset(); toast("Business added"); location.hash = "explore"; render();
  } catch (err) { toast(err.message); }
});

window.addEventListener("hashchange", function () { show(location.hash.slice(1)); });
loadCategories().then(render);
show(location.hash.slice(1));

/* ---------- Booking ---------- */
var dlg = document.getElementById("bookDialog");
var bf = document.getElementById("bookForm");
function iso(d) { return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0"); }

function openBook(id) {
  var b = REG[id]; if (!b) return;
  bf.reset();
  bf.business_id.value = id;
  var food = b.cat === "Food";
  document.getElementById("timeRow").classList.toggle("hidden", !food);
  bf.visit_time.required = food;
  bf.visit_time.disabled = !food;
  bf.dataset.food = food ? "1" : "";
  document.getElementById("bookTitle").textContent = (food ? "Reserve a table at " : "Book ") + b.name;
  var t = new Date(), m = new Date(); m.setDate(m.getDate() + 180);
  bf.visit_date.min = iso(t); bf.visit_date.max = iso(m);
  document.getElementById("avail").textContent = "";
  document.getElementById("bookErr").textContent = "";
  document.getElementById("bookStep1").classList.remove("hidden");
  document.getElementById("bookStep2").classList.add("hidden");
  dlg.showModal();
}

async function checkAvail() {
  var out = document.getElementById("avail");
  if (!bf.visit_date.value) { out.textContent = ""; return; }
  try {
    var url = "/api/availability?business_id=" + bf.business_id.value + "&date=" + bf.visit_date.value;
    if (bf.dataset.food) {
      if (!bf.visit_time.value) { out.textContent = "Choose a time to see availability."; return; }
      url += "&time=" + bf.visit_time.value;
    }
    var r = await api(url);
    out.textContent = r.left > 0 ? r.left + " places left on this date." : "Fully booked on this date. Pick another date.";
  } catch (e) { out.textContent = e.message; }
}
bf.visit_date.addEventListener("change", checkAvail);
bf.visit_time.addEventListener("change", checkAvail);
for (var h = 11; h <= 21; h++) ["00", "30"].forEach(function (m) {
  var v = String(h).padStart(2, "0") + ":" + m; bf.visit_time.add(new Option(v, v));
});
document.getElementById("bookCancel").addEventListener("click", function () { dlg.close(); });
document.getElementById("bookDone").addEventListener("click", function () { dlg.close(); });

function summaryHTML(b) {
  return "<strong>" + esc(b.business) + "</strong><span>Date: " + esc(b.visit_date) + (b.visit_time ? " at " + esc(b.visit_time) : "") + "</span><span>Guests: " + esc(b.guests) +
    "</span><span>Name: " + esc(b.name) + "</span><span>Phone: " + esc(b.phone) + "</span><span>Status: " + esc(b.status) + "</span>";
}

bf.addEventListener("submit", async function (e) {
  e.preventDefault();
  var err = document.getElementById("bookErr"); err.textContent = "";
  var data = Object.fromEntries(new FormData(bf).entries());
  try {
    var b = await api("/api/bookings", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });
    document.getElementById("refCode").textContent = b.reference;
    document.getElementById("bookSummary").innerHTML = summaryHTML(b);
    document.getElementById("bookStep1").classList.add("hidden");
    document.getElementById("bookStep2").classList.remove("hidden");
  } catch (ex) { err.textContent = ex.message; checkAvail(); }
});

document.getElementById("lookupForm").addEventListener("submit", async function (e) {
  e.preventDefault();
  var f = e.target, box = document.getElementById("lookupResult");
  box.classList.remove("hidden");
  try {
    var b = await api("/api/bookings/lookup?ref=" + encodeURIComponent(f.ref.value) + "&phone=" + encodeURIComponent(f.phone.value));
    box.innerHTML = summaryHTML(b) + (b.status === "Confirmed" ? '<button class="chip" id="cancelBtn" type="button">Cancel this booking</button>' : "");
    var c = document.getElementById("cancelBtn");
    if (c) c.addEventListener("click", async function () {
      if (!confirm("Cancel booking " + b.reference + "?")) return;
      try {
        await api("/api/bookings/cancel", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ref: f.ref.value, phone: f.phone.value }) });
        toast("Booking cancelled"); f.requestSubmit();
      } catch (ex) { toast(ex.message); }
    });
  } catch (ex) { box.textContent = ex.message; }
});

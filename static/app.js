const $ = (selector) => document.querySelector(selector);
let categories = [];
let byId = {};
let history_ = [];
let stream = null;

// Build elements with textContent only, so file names are never parsed as HTML.
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  const { color, ...rest } = props;
  Object.assign(node, rest);
  if (color) node.style.setProperty("--cat", color);
  node.append(...children.filter((c) => c !== null));
  return node;
}

let toastTimer;
function toast(message) {
  $("#toast").textContent = message;
  $("#toast").classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => $("#toast").classList.remove("show"), 3500);
}

async function api(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(typeof body.detail === "string" ? body.detail : `Request failed (${response.status})`);
  }
  return response.json();
}

const percent = (x) => `${(x * 100).toFixed(1)}%`;
const label = (c) => `${c.icon} ${c.name}`;
const effective = (item) => item.correction || item.category;
const badge = (c) => el("span", { className: "badge", color: c.color }, el("span", { className: "dot" }), `${c.bin} · ${c.group}`);

function barRow(name, share, text, tip) {
  const fill = el("div", { className: "fill" });
  fill.style.width = `${share * 100}%`;
  return el("div", { className: "bar-row", title: tip },
    el("span", {}, name), el("div", { className: "track" }, fill), el("span", { className: "value" }, text));
}

function correctionSelect(current, id, onSaved) {
  const select = el("select", { ariaLabel: "Correct category" },
    ...categories.map((c) => el("option", { value: c.id }, label(c))));
  select.value = current;
  select.onchange = () => saveFeedback(id, select.value, onSaved);
  return select;
}

async function saveFeedback(id, category, onSaved) {
  try {
    await api(`/api/history/${id}/feedback`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ category }),
    });
    toast(`Saved as ${byId[category].name}`);
    onSaved?.();
  } catch (error) {
    toast(error.message);
  }
}

// ---------- Classify ----------

async function classify(file) {
  const url = URL.createObjectURL(file);
  const card = el("article", { className: "card result" },
    el("img", { src: url, alt: file.name }), el("div", {}, el("p", { className: "muted" }, "Analysing…")));
  $("#results").prepend(card);
  try {
    const body = new FormData();
    body.append("file", file);
    render(card, await api("/api/classify", { method: "POST", body }));
  } catch (error) {
    card.lastChild.replaceChildren(el("h3", {}, file.name), el("p", { className: "warn" }, `⚠️ ${error.message}`));
  }
}

function render(card, result) {
  const c = byId[result.category];
  card.style.setProperty("--cat", c.color);
  const top = result.scores.slice(0, 4);
  const parts = [
    el("div", { className: "title" },
      el("span", { className: "icon" }, c.icon), el("h2", {}, c.name), badge(c)),
    el("p", { className: "muted" }, `${percent(result.confidence)} confidence · ${result.filename}`),
    result.uncertain
      ? el("p", { className: "warn" }, "⚠️ Low confidence. Try a closer photo of a single item, or correct the answer below.")
      : null,
    ...top.map((s) => barRow(byId[s.category].name, s.score, percent(s.score), byId[s.category].name)),
    el("ul", {}, ...c.tips.map((t) => el("li", {}, t))),
    el("div", { className: "row" },
      el("button", { className: "btn small", onclick: () => saveFeedback(result.id, result.category) }, "👍 Correct"),
      el("span", { className: "muted" }, "or it is really:"),
      correctionSelect(result.category, result.id)),
  ];
  card.lastChild.replaceChildren(...parts.filter(Boolean)); // replaceChildren would print "null"
}

async function handleFiles(files) {
  const images = [...files].filter((f) => f.type.startsWith("image/"));
  if (!images.length) return toast("No image files found.");
  location.hash = "classify";
  for (const file of images) await classify(file); // one at a time keeps the CPU responsive
}

function stopCamera() {
  stream?.getTracks().forEach((t) => t.stop());
  stream = null;
  $("#video").hidden = $("#camera-shot").hidden = $("#camera-stop").hidden = true;
  $("#camera-start").hidden = false;
}

$("#camera-start").onclick = async () => {
  try {
    stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
    $("#video").srcObject = stream;
    $("#video").hidden = $("#camera-shot").hidden = $("#camera-stop").hidden = false;
    $("#camera-start").hidden = true;
  } catch {
    toast("Camera unavailable or permission denied.");
  }
};
$("#camera-stop").onclick = stopCamera;
$("#camera-shot").onclick = () => {
  const video = $("#video");
  if (!video.videoWidth) return toast("Camera is still starting.");
  const canvas = el("canvas", { width: video.videoWidth, height: video.videoHeight });
  canvas.getContext("2d").drawImage(video, 0, 0);
  canvas.toBlob((blob) => handleFiles([new File([blob], `camera-${Date.now()}.jpg`, { type: "image/jpeg" })]), "image/jpeg", 0.9);
};

$("#files").onchange = (e) => { handleFiles([...e.target.files]); e.target.value = ""; };
for (const type of ["dragover", "drop"]) {
  window.addEventListener(type, (e) => {
    e.preventDefault(); // stop the browser opening a dropped file
    if (type === "drop") handleFiles(e.dataTransfer.files);
    $("#drop").classList.toggle("over", type === "dragover");
  });
}
$("#drop").addEventListener("dragleave", () => $("#drop").classList.remove("over"));
window.addEventListener("paste", (e) => { if (e.clipboardData.files.length) handleFiles(e.clipboardData.files); });

// ---------- History ----------

function renderHistory() {
  const text = $("#history-search").value.toLowerCase();
  const filter = $("#history-filter").value;
  const items = history_.filter((i) =>
    i.filename.toLowerCase().includes(text) && (!filter || effective(i) === filter));
  const cards = items.map((item) => {
    const c = byId[effective(item)];
    const note = !item.correction ? `${percent(item.confidence)} confidence`
      : item.correction === item.category ? "✔ Confirmed by you"
      : `✏️ Corrected (model said ${byId[item.category].name})`;
    return el("article", { className: "card", color: c.color },
      el("img", { src: `/api/history/${item.id}/image`, alt: item.filename, loading: "lazy" }),
      el("h3", {}, label(c)),
      el("p", { className: "muted" }, note),
      el("p", { className: "muted" }, `${item.filename} · ${new Date(item.created).toLocaleString()}`),
      el("div", { className: "row" },
        correctionSelect(effective(item), item.id, loadHistory),
        el("button", { className: "btn small danger", onclick: () => remove(item.id) }, "Delete")));
  });
  $("#history-list").replaceChildren(...(cards.length ? cards : [el("p", { className: "muted" }, "Nothing to show yet.")]));
}

async function loadHistory() {
  history_ = await api("/api/history");
  renderHistory();
  renderInsights();
}

async function remove(id) {
  await api(`/api/history/${id}`, { method: "DELETE" }).catch((e) => toast(e.message));
  loadHistory();
}

$("#clear").onclick = async () => {
  if (!history_.length || !confirm("Delete all history?")) return;
  await api("/api/history", { method: "DELETE" }).catch((e) => toast(e.message));
  loadHistory();
};
$("#history-search").oninput = renderHistory;
$("#history-filter").onchange = renderHistory;

// ---------- Insights ----------

function renderInsights() {
  const total = history_.length;
  const recyclable = history_.filter((i) => byId[effective(i)].group === "Recyclable").length;
  const reviewed = history_.filter((i) => i.correction);
  const agreed = reviewed.filter((i) => i.correction === i.category).length;
  const tile = (name, value, note) => el("div", { className: "card tile" },
    el("span", { className: "muted" }, name), el("strong", {}, value), el("span", { className: "muted" }, note));
  $("#tiles").replaceChildren(
    tile("Items classified", String(total), "all time"),
    tile("Recyclable share", total ? percent(recyclable / total) : "—", `${recyclable} of ${total}`),
    tile("Model agreement", reviewed.length ? percent(agreed / reviewed.length) : "—", `from ${reviewed.length} reviewed`),
  );
  const counts = categories
    .map((c) => ({ c, n: history_.filter((i) => effective(i) === c.id).length }))
    .filter((x) => x.n)
    .sort((a, b) => b.n - a.n);
  const max = counts[0]?.n;
  $("#chart").replaceChildren(...(counts.length
    ? counts.map(({ c, n }) => barRow(label(c), n / max, String(n), `${c.name}: ${n} (${percent(n / total)})`))
    : [el("p", { className: "muted" }, "Classify something to see the breakdown.")]));
}

// ---------- Guide ----------

function renderGuide() {
  const text = $("#guide-search").value.trim().toLowerCase();
  const matches = categories.filter((c) =>
    c.id !== "unknown" && [c.name, c.bin, c.group, ...c.examples].join(" ").toLowerCase().includes(text));
  $("#guide-list").replaceChildren(...(matches.length ? matches.map((c) =>
    el("article", { className: "card", color: c.color },
      el("h3", {}, label(c)), badge(c),
      el("p", { className: "muted" }, c.examples.join(", ")),
      el("ul", {}, ...c.tips.map((t) => el("li", {}, t)))))
    : [el("p", { className: "muted" }, "No match. Try a material, such as glass or metal.")]));
}
$("#guide-search").oninput = renderGuide;

// ---------- Navigation and theme ----------

function route() {
  const views = ["classify", "history", "insights", "guide"];
  const name = views.includes(location.hash.slice(1)) ? location.hash.slice(1) : "classify";
  for (const view of views) $(`#view-${view}`).hidden = view !== name;
  document.querySelectorAll("nav a").forEach((a) => {
    if (a.hash === `#${name}`) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  if (name !== "classify") stopCamera();
  if (name === "history" || name === "insights") loadHistory().catch((e) => toast(e.message));
}

const setTheme = (theme) => { document.documentElement.dataset.theme = theme; };
setTheme(localStorage.getItem("theme") || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));
$("#theme").onclick = () => {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  setTheme(next);
  localStorage.setItem("theme", next);
};

async function start() {
  categories = await api("/api/categories");
  byId = Object.fromEntries(categories.map((c) => [c.id, c]));
  $("#history-filter").replaceChildren(el("option", { value: "" }, "All categories"),
    ...categories.map((c) => el("option", { value: c.id }, label(c))));
  renderGuide();
  window.addEventListener("hashchange", route);
  route();
}
start().catch((e) => toast(e.message));

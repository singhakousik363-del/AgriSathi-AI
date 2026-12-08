/* AgriSathi UI: intentionally dependency-free for offline local use. */
const state = { data: null, lang: localStorage.getItem("agrisathi-lang") || "en", file: null, result: null };
const $ = (selector) => document.querySelector(selector);
const esc = (value) => String(value ?? "").replace(/[&<>'"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;","'":"&#39;",'"':"&quot;"}[c]));

async function api(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) {
    let message = "Something went wrong.";
    try { message = (await response.json()).detail || message; } catch (_) { /* non-JSON error */ }
    throw new Error(message);
  }
  return response.json();
}

function t(key) { return state.data?.translations?.[state.lang]?.[key] || key; }
function resultText(text) {
  if (state.lang !== "bn") return text;
  const map = {
    "Unable to identify": "শনাক্ত করা যায়নি", "Uncertain result — visible discoloration": "অনিশ্চিত ফল — বিবর্ণতা দেখা গেছে",
    "Uncertain result — mostly green-looking": "অনিশ্চিত ফল — বেশিরভাগ অংশ সবুজ দেখাচ্ছে", "Illustrative only": "শুধুই শিক্ষামূলক",
    "Healthy": "সুস্থ (ডেমো)", "Early Blight": "আর্লি ব্লাইট (ডেমো)", "Late Blight": "লেট ব্লাইট (ডেমো)", "Leaf Mold": "লিফ মোল্ড (ডেমো)", "Brown Spot": "ব্রাউন স্পট (ডেমো)", "Leaf Blast": "লিফ ব্লাস্ট (ডেমো)"
  };
  return map[text] || text;
}

function applyLanguage() {
  document.documentElement.lang = state.lang;
  document.querySelectorAll("[data-i18n]").forEach(el => el.textContent = t(el.dataset.i18n));
  document.querySelectorAll("[data-i18n-placeholder]").forEach(el => el.placeholder = t(el.dataset.i18nPlaceholder));
  $("#languageBtn").textContent = state.lang === "en" ? "বাংলা" : "English";
  const current = $(".nav-link.active i")?.dataset.i18n;
  $("#pageTitle").textContent = t(current || "nav_dashboard");
  $("#adviceLead").textContent = state.lang === "bn" ? "ভালো ফসল পরিচর্যার শুরু পর্যবেক্ষণ, পরিষ্কার সরঞ্জাম, সঠিক পানি ও স্বাস্থ্যকর মাটি দিয়ে।" : "Good crop care starts with observation, clean tools, balanced water and healthy soil.";
  renderAdvice(); renderDemos();
  if (state.result) renderResult(state.result);
}

function updateStats(stats) {
  $("#totalStat").textContent = stats.total_scans;
  $("#todayStat").textContent = stats.today_scans;
  $("#demoStat").textContent = stats.demo_scans;
}

function renderAdvice() {
  const advice = state.data.advice[state.lang];
  $("#adviceGrid").innerHTML = advice.map((item, index) => `<article class="advice-card"><span>${["◉", "≈", "♧", "? "][index]}</span><h3>${esc(item.title)}</h3><p>${esc(item.text)}</p></article>`).join("");
}

function renderDemos() {
  $("#demoGrid").innerHTML = state.data.demos.map((demo, index) => `<article class="demo-card"><div class="demo-icon">${["🍅", "🥔", "🌾"][demo.crop === "Tomato" ? 0 : demo.crop === "Potato" ? 1 : 2]}</div><b>${esc(demo.crop)}</b><small>${esc(resultText(demo.label))}</small><button class="secondary demo-run" data-demo="${demo.id}">${t("run_demo")}</button></article>`).join("");
  document.querySelectorAll(".demo-run").forEach(button => button.addEventListener("click", () => runDemo(button.dataset.demo)));
}

function renderResult(result) {
  state.result = result;
  $("#emptyResult").hidden = true;
  const content = $("#resultContent");
  content.hidden = false;
  const badge = $("#resultType"); badge.hidden = false; badge.textContent = result.is_demo ? "ILLUSTRATIVE DEMO" : t("visual").toUpperCase();
  const colors = [["green", "#3caa60"], ["yellow", "#e7b52a"], ["brown", "#a96a42"], ["dark", "#72508e"]];
  const bars = colors.map(([name, color]) => `<div class="color-line"><span>${t(name)}</span><div class="bar"><i style="width:${Math.min(100, result.percentages[name] || 0)}%;background:${color}"></i></div><b>${result.percentages[name] ?? 0}%</b></div>`).join("");
  let visual;
  if (result.original_url) {
    visual = `<div class="images-compare"><figure class="image-card"><figcaption>${t("original")}</figcaption><img src="${result.original_url}" alt="Original upload"></figure><figure class="image-card"><figcaption>${t("overlay")}</figcaption><img src="${result.overlay_url}" alt="Colour analysis overlay"></figure></div>`;
  } else {
    visual = `<div class="images-compare"><div><b>${t("original")}</b><div class="demo-placeholder">${result.crop_name === "Tomato" ? "🍅" : result.crop_name === "Potato" ? "🥔" : "🌾"}</div></div><div><b>${t("overlay")}</b><div class="demo-placeholder">${result.result === "Healthy" ? "🌿" : "◉"}</div></div></div>`;
  }
  content.innerHTML = `<div class="result-summary"><strong>${esc(resultText(result.result))}</strong><span>${esc(result.observation)}</span></div>${visual}<div class="color-bars">${bars}</div><ul class="symptoms">${result.symptoms.map(s => `<li>${esc(s)}</li>`).join("")}</ul><p class="result-warning">${esc(result.warning)}</p><button class="secondary report-button" id="reportBtn">▣ ${t("report")}</button>`;
  $("#reportBtn").addEventListener("click", printReport);
}

function resetUploader() {
  state.file = null; $("#imageInput").value = ""; $("#preview").hidden = true; $("#replaceBtn").hidden = true;
  $("#uploadEmpty").hidden = false; $("#analyzeBtn").disabled = true; $("#formError").textContent = "";
}
function setFile(file) {
  if (!file || !["image/jpeg", "image/png"].includes(file.type) || file.size > 10 * 1024 * 1024) { $("#formError").textContent = t("file_error"); return; }
  state.file = file; $("#formError").textContent = ""; $("#preview").src = URL.createObjectURL(file); $("#preview").hidden = false;
  $("#uploadEmpty").hidden = true; $("#replaceBtn").hidden = false; $("#analyzeBtn").disabled = false;
}
async function runAnalysis() {
  if (!state.file) return;
  $("#analyzeBtn").disabled = true; $("#loading").classList.add("show"); $("#formError").textContent = "";
  const form = new FormData(); form.append("image", state.file); form.append("crop_name", $("#cropName").value);
  try { const result = await api("/api/analyze", { method: "POST", body: form }); renderResult(result); await refreshHistory(); showPage("scanner"); }
  catch (error) { $("#formError").textContent = error.message; }
  finally { $("#analyzeBtn").disabled = !state.file; $("#loading").classList.remove("show"); }
}
async function runDemo(id) {
  const form = new FormData(); form.append("demo_scenario", id);
  try { const result = await api("/api/analyze", { method: "POST", body: form }); renderResult(result); await refreshHistory(); showPage("scanner"); window.scrollTo({top: 0, behavior: "smooth"}); }
  catch (error) { alert(error.message); }
}

async function refreshHistory() {
  const data = await api("/api/history"); updateStats(data.stats); const body = $("#historyBody");
  body.innerHTML = data.scans.map(scan => `<tr><td>${esc(scan.created_at.replace("T", " "))}</td><td>${esc(scan.crop_name)}</td><td>${esc(resultText(scan.result))}</td><td><span class="type-chip ${scan.is_demo ? "demo" : ""}">${scan.is_demo ? "Demo" : t("visual")}</span></td></tr>`).join("");
  $("#emptyHistory").hidden = data.scans.length > 0;
}
function showPage(id) {
  document.querySelectorAll(".page").forEach(page => page.classList.toggle("active-page", page.id === id));
  document.querySelectorAll(".nav-link").forEach(link => link.classList.toggle("active", link.dataset.section === id));
  const nav = document.querySelector(`.nav-link[data-section="${id}"] i`); $("#pageTitle").textContent = nav ? nav.textContent : "AgriSathi AI";
  $("#sidebar").classList.remove("open"); if (id === "history") refreshHistory();
}
function printReport() {
  const r = state.result; if (!r) return;
  const visual = r.original_url ? `<div class="report-images"><div><b>Original image</b><br><img src="${r.original_url}"></div><div><b>Colour overlay</b><br><img src="${r.overlay_url}"></div></div>` : "<p>Illustrative demo scenario (no uploaded image).</p>";
  const rows = Object.entries(r.percentages).map(([key, value]) => `<tr><td>${esc(key[0].toUpperCase()+key.slice(1))} visible region</td><td>${value}%</td></tr>`).join("");
  const popup = window.open("", "_blank"); if (!popup) { alert("Please allow pop-ups to print the report."); return; }
  popup.document.write(`<!doctype html><html><head><title>AgriSathi Scan Report</title><style>body{font-family:Arial;color:#17352a;padding:25px;max-width:850px;margin:auto}.head{display:flex;gap:12px;align-items:center;border-bottom:2px solid #287a46}.head img{width:55px}.head h1{margin:0}.head p{margin:5px 0;color:#55705e}.report-images{display:flex;gap:16px;margin:14px 0}.report-images img{max-width:330px;max-height:260px;object-fit:contain}table{border-collapse:collapse;width:100%;margin:12px 0}td{border:1px solid #ddd;padding:8px}.note{border-left:3px solid #d2a837;padding:10px;background:#fffbed;font-size:12px}@media print{body{padding:0}}</style></head><body><div class="head"><img src="${location.origin}/assets/logo.svg"><div><h1>AgriSathi AI</h1><p>Smart Farming. Healthier Crops. Better Tomorrow.</p></div></div><h2>Visual Crop Screening Report</h2><p><b>Crop:</b> ${esc(r.crop_name)} &nbsp; <b>Image:</b> ${esc(r.image_name)}</p><p><b>Result:</b> ${esc(r.result)}</p><p>${esc(r.observation)}</p>${visual}<table>${rows}</table><h3>Safe next steps</h3><ul><li>Observe changes and inspect both leaf surfaces.</li><li>Water near the soil and avoid prolonged leaf wetness.</li><li>Consult a qualified local agricultural expert if symptoms spread.</li></ul><p class="note">This report is an explainable colour-based visual estimate, not a diagnosis or treatment prescription. Confirm crop diseases locally.</p></body></html>`);
  popup.document.close(); popup.onload = () => popup.print();
}

function bindEvents() {
  $("#languageBtn").addEventListener("click", () => { state.lang = state.lang === "en" ? "bn" : "en"; localStorage.setItem("agrisathi-lang", state.lang); applyLanguage(); });
  $("#menuBtn").addEventListener("click", () => $("#sidebar").classList.toggle("open"));
  document.querySelectorAll(".nav-link,.btn-nav").forEach(link => link.addEventListener("click", e => { e.preventDefault(); showPage(link.dataset.section); }));
  $("#chooseBtn").addEventListener("click", () => $("#imageInput").click()); $("#replaceBtn").addEventListener("click", resetUploader);
  $("#imageInput").addEventListener("change", e => setFile(e.target.files[0])); $("#analyzeBtn").addEventListener("click", runAnalysis);
  const drop = $("#dropZone"); ["dragenter", "dragover"].forEach(event => drop.addEventListener(event, e => { e.preventDefault(); drop.classList.add("dragover"); })); ["dragleave", "drop"].forEach(event => drop.addEventListener(event, e => { e.preventDefault(); drop.classList.remove("dragover"); })); drop.addEventListener("drop", e => setFile(e.dataTransfer.files[0]));
  $("#clearHistory").addEventListener("click", async () => { const ask = state.lang === "bn" ? "সব স্ক্যান ইতিহাস মুছবেন?" : "Clear all saved scan history?"; if (!confirm(ask)) return; await api("/api/history", {method:"DELETE"}); await refreshHistory(); });
}
async function init() { try { state.data = await api("/api/bootstrap"); updateStats(state.data.stats); bindEvents(); applyLanguage(); await refreshHistory(); } catch (error) { document.body.innerHTML = `<main style="padding:40px;font-family:sans-serif"><h1>AgriSathi AI could not start</h1><p>${esc(error.message)}</p><p>Check that the FastAPI server is running.</p></main>`; } }
init();

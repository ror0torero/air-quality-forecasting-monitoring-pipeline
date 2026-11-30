"use strict";

const words = {
  en: {
    skip:"Skip to forecasts", brand:"Beijing Air Quality", language:"Language", replay:"Historical replay",
    title:"PM2.5 forecast", intro:"Explore recent readings and see how a forecast changes when station data arrives late.",
    station:"Monitoring station", scenario:"Replay scenario", fresh:"Recent readings", stale:"Stale readings",
    missing:"Insufficient readings", statusTitle:"Forecast status", loading:"Loading replay…",
    issue:"Replay issue time", latest:"Latest reading", age:"Input age at issue",
    forecast:"Next 24 hours", comparison:"Forecast and baseline comparison", horizon:"Horizon", target:"Target time",
    forecastValue:"Forecast", interval:"Interval", persistence:"Last valid reading", seasonal:"Daily seasonal",
    observations:"Previous 24 hours", readings:"Hourly station readings", showReadings:"Show hourly readings",
    time:"Time (Beijing)", footer:"Educational environmental forecasting demo. All times are Beijing time.",
    baseline_active:"Baseline forecast available.", calibrated_baseline:"Calibrated baseline forecast available.", registered_version:"Registered forecast available.",
    input_stale:"Stale inputs. Showing the latest-reading fallback.",
    model_unavailable:"Model unavailable. Showing the latest-reading fallback.",
    insufficient_recent_data:"Forecast withheld. No valid reading within six hours.",
    offline:"Service unavailable. Showing a saved forecast view.", noCache:"Service unavailable. No saved forecast for this selection.",
    fixture:"Synthetic historical replay fixture. All times are Beijing time.",
    uci:"Source: UCI Beijing Multi-Site Air Quality, CC BY 4.0. The stale and insufficient readings scenarios simulate delayed inputs. All times are Beijing time.",
    illustrative:"Illustrative intervals use fixed demo widths and have no measured coverage.",
    calibration_90:"Intervals target 90% coverage on historical calibration data. Coverage can vary over time and by station.",
    unavailable:"Prediction intervals are unavailable for this view.",
    hour:"h", noReading:"No reading", chartNote:"Gaps indicate missing measurements. Open the table for exact values.",
    empty:"No forecast for this selection.", saved:"Saved",
    ridge:"Ridge regression", hist_gradient_boosting:"Gradient-boosted trees",
  },
  hi: {
    skip:"पूर्वानुमान पर जाएँ", brand:"बीजिंग वायु गुणवत्ता", language:"भाषा", replay:"ऐतिहासिक पुनर्चालन",
    title:"PM2.5 का पूर्वानुमान", intro:"हाल के माप देखें और जानें कि स्टेशन का डेटा देर से आने पर पूर्वानुमान कैसे बदलता है।",
    station:"निगरानी स्टेशन", scenario:"पुनर्चालन की स्थिति", fresh:"हाल के माप", stale:"पुराने माप",
    missing:"अपर्याप्त माप", statusTitle:"पूर्वानुमान की स्थिति", loading:"पुनर्चालन लोड हो रहा है…",
    issue:"पूर्वानुमान जारी होने का समय", latest:"आखिरी माप", age:"जारी करते समय डेटा कितना पुराना था",
    forecast:"अगले 24 घंटे", comparison:"पूर्वानुमान और आधार विधियों की तुलना", horizon:"अवधि", target:"लक्ष्य समय",
    forecastValue:"पूर्वानुमान", interval:"अनुमानित सीमा", persistence:"आखिरी वैध माप", seasonal:"पिछले दिन का समान समय",
    observations:"पिछले 24 घंटे", readings:"स्टेशन के प्रति घंटे के माप", showReadings:"प्रति घंटे के माप दिखाएँ",
    time:"समय (बीजिंग)", footer:"शैक्षणिक पर्यावरण पूर्वानुमान डेमो। सभी समय बीजिंग के हैं।",
    baseline_active:"आधार विधि का पूर्वानुमान उपलब्ध है।", calibrated_baseline:"कैलिब्रेट की गई आधार विधि का पूर्वानुमान उपलब्ध है।", registered_version:"पंजीकृत मॉडल का पूर्वानुमान उपलब्ध है।",
    input_stale:"डेटा पुराना है। आखिरी वैध माप को विकल्प के रूप में दिखाया गया है।",
    model_unavailable:"मॉडल उपलब्ध नहीं है। आखिरी वैध माप को विकल्प के रूप में दिखाया गया है।",
    insufficient_recent_data:"पूर्वानुमान रोका गया। छह घंटे के भीतर कोई वैध माप नहीं मिला।",
    offline:"सेवा उपलब्ध नहीं है। सहेजा गया पूर्वानुमान दिखाया जा रहा है।",
    noCache:"सेवा उपलब्ध नहीं है। इस चयन के लिए कोई पूर्वानुमान सहेजा नहीं गया।",
    fixture:"कृत्रिम डेटा पर चल रहा ऐतिहासिक डेमो। सभी समय बीजिंग के हैं।",
    uci:"स्रोत: UCI Beijing Multi-Site Air Quality, CC BY 4.0। पुराने और अपर्याप्त माप वाले विकल्पों में डेटा की देरी का अनुकरण किया गया है। सभी समय बीजिंग के हैं।",
    illustrative:"डेमो सीमाएँ निश्चित हैं। इनके कवरेज को मापा नहीं गया है।",
    calibration_90:"ऐतिहासिक कैलिब्रेशन डेटा पर 90% कवरेज का लक्ष्य है। कवरेज समय और स्टेशन के साथ बदल सकता है।",
    unavailable:"इस दृश्य के लिए अनुमानित सीमाएँ उपलब्ध नहीं हैं।",
    hour:"घंटे", noReading:"माप नहीं है", chartNote:"खाली हिस्सों में माप मौजूद नहीं हैं। सही मान तालिका में देखें।",
    empty:"इस चयन के लिए पूर्वानुमान उपलब्ध नहीं है।", saved:"सहेजा गया",
    ridge:"रिज प्रतिगमन", hist_gradient_boosting:"ग्रेडिएंट-बूस्टेड ट्री",
  }
};

const $ = (id) => document.getElementById(id);
const prefix = "aq-view-v2:";
let language = "en";
let active = null;
let savedAt = null;
let offline = false;
let generation = 0;
const text = (key) => words[language][key] ?? key;
const date = (value, history = true) => value ? new Intl.DateTimeFormat(language, {
  dateStyle:"medium", timeStyle:"short", timeZone:history ? "Asia/Shanghai" : undefined
}).format(new Date(value)) : "—";
const number = (value) => value == null ? "—" :
  new Intl.NumberFormat(language, {maximumFractionDigits:1}).format(value);
const hours = (value) => value == null ? "—" : number(value) + " " + text("hour");

function readSaved(key) {
  try { return JSON.parse(localStorage.getItem(prefix + key) ?? "null"); } catch { return null; }
}
function save(key, value) {
  try { localStorage.setItem(prefix + key, JSON.stringify(value)); } catch { /* storage can be disabled */ }
}
async function request(path) {
  const response = await fetch(path, {signal:AbortSignal.timeout(4500), cache:"no-store"});
  if (!response.ok) throw new Error("Forecast request unavailable");
  return response.json();
}
function addRow(body, items) {
  const row = body.insertRow();
  items.forEach((value,index) => {
    const cell = document.createElement(index === 0 ? "th" : "td");
    if (index === 0) cell.scope = "row";
    cell.textContent = value;
    row.append(cell);
  });
}
function render() {
  document.documentElement.lang = language;
  document.title = text("brand");
  for (const element of document.querySelectorAll("[data-i]")) element.textContent = text(element.dataset.i);
  $("observation-rows").replaceChildren();
  $("prediction-rows").replaceChildren();
  $("forecast-cards").replaceChildren();
  document.querySelector(".status").dataset.state = offline ? "offline" : active?.status ?? "loading";
  $("state").textContent = offline
    ? (active ? text("offline") + " " + text("saved") + " " + date(savedAt, false) + "." : text("noCache"))
    : (active ? text(active.reason) : text("loading"));
  $("issue").textContent = date(active?.issue_at);
  $("latest").textContent = date(active?.latest_at);
  $("age").textContent = hours(active?.input_age_hours);
  $("interval-note").textContent = active?.forecasts.length ? text(active.interval_basis) : text("empty");
  $("history-note").textContent = active ? text("chartNote") : "";
  $("source").textContent = text(active ? (active.dataset === "synthetic_fixture" ? "fixture" : "uci") : "footer");
  for (const point of active?.forecasts ?? []) {
    const interval = point.lower === null ? "—" : number(point.lower) + " – " + number(point.upper);
    const card = document.createElement("div");
    card.className = "card";
    const label = document.createElement("span");
    label.textContent = hours(point.horizon);
    const value = document.createElement("strong");
    value.textContent = number(point.value);
    const method = document.createElement("p");
    method.textContent = text(point.model);
    card.append(label, value, method);
    $("forecast-cards").append(card);
    addRow($("prediction-rows"), [hours(point.horizon),date(point.target_at),number(point.value),
      interval,number(point.persistence),number(point.seasonal)]);
  }
  for (const point of active?.observations ?? []) {
    addRow($("observation-rows"), [date(point.at),point.pm25 === null ? text("noReading") : number(point.pm25)]);
  }
  draw();
}
function draw() {
  const canvas = $("chart");
  const points = active?.observations ?? [];
  canvas.hidden = points.length === 0;
  if (!points.length) return;
  const width = Math.max(250, Math.round(canvas.clientWidth));
  const height = 205;
  const scale = Math.min(devicePixelRatio || 1, 2);
  canvas.width = width * scale;
  canvas.height = height * scale;
  const context = canvas.getContext("2d");
  context.scale(scale, scale);
  const top = 12, bottom = 175, left = 45, right = width - 14;
  const max = Math.max(20, Math.ceil(Math.max(...points.map(p=>p.pm25 ?? 0))/20)*20);
  context.font = "12px system-ui";
  context.fillStyle = "#405b56";
  context.strokeStyle = "#c9d9d1";
  for (const fraction of [0,.25,.5,.75,1]) {
    const y = bottom - fraction * (bottom-top);
    context.beginPath(); context.moveTo(left,y); context.lineTo(right,y); context.stroke();
    context.fillText(number(max*fraction), 1, y+4);
  }
  context.strokeStyle = "#00685b";
  context.fillStyle = "#00685b";
  context.lineWidth = 2.5;
  let previous = null;
  for (const [index,point] of points.entries()) {
    if (point.pm25 === null) { previous = null; continue; }
    const position = [left + index*(right-left)/Math.max(1, points.length-1), bottom - point.pm25/max*(bottom-top)];
    if (previous && Date.parse(point.at) - previous[2] === 3600000) {
      context.beginPath(); context.moveTo(previous[0],previous[1]); context.lineTo(...position); context.stroke();
    }
    context.beginPath(); context.arc(...position,2.7,0,Math.PI*2); context.fill();
    previous = [...position,Date.parse(point.at)];
  }
  context.fillStyle = "#405b56";
  context.fillText("−24 " + text("hour"), left, 198);
  context.textAlign = "right";
  context.fillText("0 " + text("hour"), right, 198);
}
async function loadView() {
  const id = ++generation;
  const station = $("station").value, scenario = $("scenario").value;
  if (!station) return;
  const key = station + "/" + scenario;
  active = null;
  offline = false;
  render();
  try {
    const view = await request("/api/v1/stations/" + encodeURIComponent(station) + "/forecast?scenario=" + scenario);
    if (view.station !== station || view.scenario !== scenario) throw new Error("Unexpected view");
    if (id !== generation) return;
    active = view;
    savedAt = new Date().toISOString();
    save(key,{view,savedAt});
  } catch {
    if (id !== generation) return;
    const saved = readSaved(key);
    offline = true;
    active = saved?.view ?? null;
    savedAt = saved?.savedAt ?? null;
  }
  render();
}
async function start() {
  const settings = readSaved("settings") ?? {};
  language = settings.language === "hi" ? "hi" : "en";
  $("lang").value = language;
  $("scenario").value = ["fresh","stale","missing"].includes(settings.scenario) ? settings.scenario : "fresh";
  render();
  let stations = readSaved("stations") ?? [];
  try { stations = (await request("/api/v1/stations")).stations; save("stations",stations); } catch { /* use cached list */ }
  for (const station of stations) $("station").add(new Option(station,station));
  if (stations.includes(settings.station)) $("station").value = settings.station;
  $("station").disabled = !stations.length;
  if (stations.length) await loadView();
  else { offline = true; render(); }
}
function saveSettings() {
  save("settings",{language,station:$("station").value,scenario:$("scenario").value});
}
$("lang").addEventListener("change", () => { language = $("lang").value; saveSettings(); render(); });
for (const id of ["station","scenario"]) $(id).addEventListener("change", () => { saveSettings(); void loadView(); });
window.addEventListener("resize", draw);
window.addEventListener("online", loadView);
if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
void start();

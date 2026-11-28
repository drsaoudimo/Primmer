import "@fontsource-variable/dm-sans";
import "@fontsource-variable/noto-sans-arabic";
import "@fontsource/jetbrains-mono/400.css";
import "katex/dist/katex.min.css";
import katex from "katex";
import {
  createIcons,
  FlaskConical,
  Binary,
  Hash,
  Grid3X3,
  Orbit,
  Sparkles,
  ChartNoAxesCombined,
  ArrowUpRight,
  ArrowLeft,
  ArrowRight,
  ChevronDown,
  Check,
  CheckCheck,
  Copy,
  Download,
  Play,
  RotateCw,
  CircleHelp,
  ShieldCheck,
  LockKeyhole,
  Plus,
  X,
  CheckCircle2,
  CircleDot,
  ExternalLink,
  Menu,
  BookOpen,
  Microscope,
  Activity,
  Clock3,
  Languages,
  Network,
  FileCheck2,
  TriangleAlert,
  Send,
  ArrowDown,
  Cpu,
  Terminal,
} from "lucide";
import { strings } from "./i18n";
import {
  criterionPanel,
  liPanel,
  dynamicPanel,
  ecmSearchPanel,
} from "./research-panels";
import "./style.css";

const icons = {
  FlaskConical,
  Binary,
  Hash,
  Grid3X3,
  Orbit,
  Sparkles,
  ChartNoAxesCombined,
  ArrowUpRight,
  ArrowLeft,
  ArrowRight,
  ChevronDown,
  Check,
  CheckCheck,
  Copy,
  Download,
  Play,
  RotateCw,
  CircleHelp,
  ShieldCheck,
  LockKeyhole,
  Plus,
  X,
  CheckCircle2,
  CircleDot,
  ExternalLink,
  Menu,
  BookOpen,
  Microscope,
  Activity,
  Clock3,
  Languages,
  Network,
  FileCheck2,
  TriangleAlert,
  Send,
  ArrowDown,
  Cpu,
  Terminal,
};
const $ = (s) => document.querySelector(s);
const esc = (s) =>
  String(s ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const ico = (name, cls = "") =>
  `<i data-lucide="${name.replace(/([a-z0-9])([A-Z])/g, "$1-$2").toLowerCase()}" class="${cls}"></i>`;
const math = (tex, display = false) =>
  katex.renderToString(tex, {
    throwOnError: false,
    displayMode: display,
    trust: false,
  });
let lang = localStorage.getItem("primmer-lang") === "fr" ? "fr" : "ar";
let page = ["factor", "primes", "matrix", "riemann", "ai", "research"].includes(
  location.hash.slice(1),
)
  ? location.hash.slice(1)
  : "factor";
let state = {
  n: "10403",
  guided: true,
  factor: null,
  primeN: "1000000",
  primeMode: "count",
  exact: true,
  primeResult: null,
  matrix: null,
  spectral: null,
  criterion: null,
  liStudy: null,
  defect: null,
  defectLambda: "625",
  defectGamma: "500",
  defectDelta: "0.25",
  dynamicN: "10403",
  dynamicMap: null,
  ecm: null,
  ecmN: "1000036000099",
  ecmCompare: null,
  benchmark: null,
  sat: null,
  cnf: "[[1, 2], [-1, 3], [-2, -3]]",
  models: [],
  model: "",
  prompt: "",
  aiResult: null,
  verifyN: "10403",
  candidate: "101",
  verification: null,
  connected: null,
  aiConfigured: false,
};
const busy = new Set();
const errors = {};
let controller;
const t = () => strings[lang];
const fmt = (n) =>
  new Intl.NumberFormat(lang === "ar" ? "en-GB" : "fr-FR").format(n);
const btn = (
  label,
  action,
  icon = "ArrowUpRight",
  cls = "primary",
  disabled = false,
) =>
  `<button type="button" class="btn ${cls}" data-action="${action}" ${disabled ? "disabled" : ""}>${esc(label)}${ico(icon)}</button>`;
const badge = (text, cls = "green", icon = "") =>
  `<span class="badge ${cls}">${icon ? ico(icon) : ""}${esc(text)}</span>`;
const err = (key) =>
  errors[key]
    ? `<div class="error" role="alert">${ico("TriangleAlert")}<span>${esc(t().errors[errors[key]] || (errors[key] === "noModels" ? t().noModels : t().error))}</span></div>`
    : "";
const loading = (key) =>
  busy.has(key)
    ? `<div class="loading" role="status"><span class="spinner"></span>${t().working}</div>`
    : "";

function logo() {
  return `<span class="brand-mark">π<span>•</span></span><span class="brand-word">primmer<span class="brand-dot">.</span></span>`;
}
function diagram() {
  let lines = "",
    nodes = "";
  const pts = [];
  for (let i = 0; i < 6; i++)
    for (let j = 0; j < 4; j++)
      pts.push([i * 38 + j * 19 + 26, 140 - i * 13 + j * 22]);
  for (let i = 0; i < pts.length; i++) {
    const [x, y] = pts[i];
    if (i + 4 < pts.length)
      lines += `<path d="M${x} ${y}L${pts[i + 4][0]} ${pts[i + 4][1]}"/>`;
    if (i % 4 < 3)
      lines += `<path d="M${x} ${y}L${pts[i + 1][0]} ${pts[i + 1][1]}"/>`;
    nodes += `<circle cx="${x}" cy="${y}" r="${i === 13 ? 5 : 2.6}" fill="${i === 13 ? "#d8edaf" : "#77a792"}"/>`;
  }
  return `<div class="hero-diagram" aria-hidden="true"><svg viewBox="0 0 380 280"><defs><radialGradient id="glow"><stop stop-color="#b7d98d" stop-opacity=".16"/><stop offset="1" stop-color="#b7d98d" stop-opacity="0"/></radialGradient></defs><circle cx="195" cy="140" r="135" fill="url(#glow)"/><g fill="none" stroke="#85b79c" stroke-opacity=".22"><ellipse cx="182" cy="148" rx="149" ry="69" transform="rotate(-23 182 148)"/><ellipse cx="182" cy="148" rx="141" ry="86" transform="rotate(43 182 148)"/><path d="M30 240L326 59M181 255L181 30" stroke-dasharray="3 6"/>${lines}</g>${nodes}<circle cx="181" cy="149" r="23" stroke="#c2e49c" stroke-opacity=".3" fill="none"/><text x="285" y="49" fill="#a6bea8" font-size="12" font-family="serif" font-style="italic">ℤ¹⁹</text><text x="38" y="78" fill="#a6bea8" font-size="15" font-family="serif" font-style="italic">G = A₁ᵀA₁</text><text x="263" y="245" fill="#c7dfb4" font-size="11" font-family="monospace">rank(A₁) = 6</text></svg></div>`;
}
function shell() {
  const s = t();
  const nav = [
    ["factor", "Binary"],
    ["primes", "Hash"],
    ["matrix", "Grid3X3"],
    ["riemann", "Orbit"],
    ["research", "ChartNoAxesCombined"],
    ["ai", "Sparkles"],
  ];
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
  document.title = `Primmer — ${s[page]}`;
  $("#app").innerHTML =
    `<aside class="sidebar"><a href="#factor" class="brand" aria-label="Primmer">${logo()}</a><div class="brand-sub">${s.lab}</div><div class="nav-label">${s.workspace}</div><nav aria-label="${s.workspace}">${nav.map(([p, i]) => `<a href="#${p}" class="nav-link ${page === p ? "active" : ""}" ${page === p ? 'aria-current="page"' : ""}>${ico(i)}<span>${s[p]}</span>${p === "ai" ? '<span class="nav-ai">AI</span>' : ""}${page === p ? '<span class="active-dot"></span>' : ""}</a>`).join("")}</nav><div class="sidebar-bottom"><div class="local-card">${ico("Cpu")}<div><strong>${s.local}</strong><small>${s.localNote}</small></div><span class="status-dot"></span></div><div class="sidebar-signature"><span>A₁</span><div>HGS–A1<small>${s.version}</small></div>${ico("FlaskConical")}</div></div></aside><div class="mobile-scrim" data-action="menu"></div><div class="main-shell"><header class="topbar"><div class="breadcrumb"><button class="icon-button mobile-menu" data-action="menu" aria-label="Menu">${ico("Menu")}</button><span class="crumb-home">${s.workspace}</span><span class="crumb-slash">/</span><strong>${s[page]}</strong></div><div class="top-actions"><span class="connection"><span class="status-dot ${state.connected === false ? "off" : ""}"></span>${state.connected === false ? s.offline : s.live}</span><span class="top-divider"></span><button class="language-button" data-action="lang">${ico("Languages")}<span>${lang === "ar" ? "Français" : "العربية"}</span></button><span class="avatar" title="Dr Mohamed Saoudi">MS</span></div></header><main id="main-content">${content()}</main><footer><div><span class="footer-symbol">π</span><span>${s.footer}<small>${s.footerSub}</small></span></div><a dir="ltr" href="tel:+213657348908">+213 657 34 89 08 ${ico("ArrowUpRight")}</a></footer></div><div id="toast" role="status"></div>`;
  createIcons({ icons });
  bind();
}
function heading(title, subtitle, eyebrow = t().eyebrow) {
  return `<section class="page-heading"><div class="eyebrow">${ico("FlaskConical")}${esc(eyebrow)}</div><h1>${title}</h1><p>${subtitle}</p></section>`;
}
function content() {
  switch (page) {
    case "factor":
      return factorPage();
    case "primes":
      return primesPage();
    case "matrix":
      return matrixPage();
    case "riemann":
      return riemannPage();
    case "ai":
      return aiPage();
    case "research":
      return researchPage();
  }
}
function factorPage() {
  const s = t();
  return `
<section class="hero"><div class="hero-text"><div class="eyebrow"><span class="tiny-star">✳</span>${s.eyebrow}<span class="hero-version">HGS–A1</span></div><h1>${s.title}</h1><p>${s.subtitle}</p><div class="hero-actions"><button class="btn hero-primary" data-action="focus">${s.start}${ico("Plus")}</button><a class="hero-link" href="#matrix">${s.theory}${ico("ArrowUpRight")}</a></div></div>${diagram()}<span class="hero-index">EXPERIMENT. VERIFY. UNDERSTAND.</span></section>
<section class="stats-strip"><div class="stat"><span class="stat-icon">${ico("Grid3X3")}</span><div><strong dir="ltr">19 <span>×</span> 6</strong><small>${s.stat1}</small></div></div><div class="stat"><span class="stat-icon">${ico("Network")}</span><div><strong>13 <span class="stat-detail">/ 19</span></strong><small>${s.stat2}</small></div></div><div class="stat"><span class="stat-icon">${ico("Activity")}</span><div><strong>661,098</strong><small>${s.stat3}</small></div></div><div class="stat"><span class="stat-icon">${ico("Languages")}</span><div><strong class="lang-stat">العربية <span>/</span> FR</strong><small>${s.stat4}</small></div></div></section>
<div class="workspace-grid"><div class="work-main"><section class="card engine-card"><div class="card-header"><div class="section-title"><span class="section-icon">${ico("Binary")}</span><div><h2>${s.engine}</h2><p>${s.engineSub}</p></div></div>${badge("HYBRID · GMP", "neutral")}</div><form id="factor-form"><div class="field-heading"><label for="number">${s.number}</label><span class="input-meta" id="number-meta">${inputMeta(state.n)}</span></div><div class="number-field"><span>N =</span><input id="number" name="n" inputmode="numeric" dir="ltr" autocomplete="off" value="${esc(state.n)}" aria-describedby="number-hint" maxlength="310" required><span class="field-cursor">${ico("Terminal")}</span></div><small id="number-hint" class="field-hint">${s.numberHint}</small><div class="examples"><span>${s.example}</span>${["731", "10403", "1000036000099"].map((n) => `<button type="button" data-example="${n}" class="example-chip" dir="ltr">${n}${ico("ArrowUpRight")}</button>`).join("")}</div><div class="strategy-row"><div><label for="strategy">${s.methodLabel}</label><select id="strategy"><option value="a1" ${state.guided ? "selected" : ""}>${s.guided}</option><option value="random" ${!state.guided ? "selected" : ""}>${s.standard}</option></select></div><button class="btn primary analyze-button" type="submit" ${busy.has("factor") ? "disabled" : ""}>${busy.has("factor") ? '<span class="spinner"></span>' : ico("Play")}${busy.has("factor") ? s.working : s.analyze}</button></div><div class="budget-line">${ico("Clock3")}<span>${s.budget}</span>${busy.has("factor") ? `<button type="button" class="text-button" data-action="cancel">${s.cancel}</button>` : ""}</div></form>${err("factor")}<div id="factor-output">${factorOutput()}</div></section><div class="scientific-note">${ico("CircleHelp")}<div><strong>${s.scientific}</strong><p>${s.honest}</p></div></div></div><aside class="work-aside">${matrixPeek()}${capacityCard()}</aside></div>
<section class="workflow"><div class="section-kicker">${s.workflow}<span></span>${ico("ShieldCheck")}</div><div class="workflow-grid">${[
    ["01", "w1", "w1b"],
    ["02", "w2", "w2b"],
    ["03", "w3", "w3b"],
  ]
    .map(
      ([n, a, b]) =>
        `<div><span class="workflow-num">${n}</span><h3>${s[a]}</h3><p>${s[b]}</p></div>`,
    )
    .join("")}</div></section>`;
}
function inputMeta(n) {
  try {
    if (!/^\d+$/.test(n)) return "—";
    const num = BigInt(n);
    return `${num.toString(2).length} ${t().bits} · ${n.length} ${t().digits}`;
  } catch {
    return "—";
  }
}
function factorOutput() {
  const s = t(),
    r = state.factor;
  if (!r)
    return `<div class="empty-result"><div class="empty-symbol">${math(String.raw`p\,\times\,q`)}</div><div><h3>${s.ready}</h3><p>${s.readySub}</p></div><span class="empty-grid">${ico("Network")}</span></div>`;
  return `<section class="result-box ${r.complete ? "" : "partial"}" aria-live="polite"><div class="result-top"><span class="result-label">${ico("CheckCircle2")}${r.complete ? s.complete : s.partial}</span><div class="result-tools"><button class="icon-button" data-action="copy" aria-label="${s.copy}" title="${s.copy}">${ico("Copy")}</button><button class="icon-button" data-action="export" aria-label="${s.export}" title="${s.export}">${ico("Download")}</button></div></div><div class="result-equation" dir="ltr">${esc(r.n)} <span>=</span> ${r.factors.map((f) => `<span class="factor-number" title="${f.status === "prime" ? s.prime : s.probable}">${esc(f.value)}${f.status === "probable_prime" ? "<sup>?</sup>" : ""}</span>`).join(" <span>×</span> ")}${r.cofactor !== "1" ? `${r.factors.length ? " <span>×</span> " : ""}<span class="unresolved" title="${s.cofactor}">${esc(r.cofactor)}</span>` : ""}</div>${factorDiagnostics(r)}${r.factors.some((f) => f.status === "probable_prime") ? `<p class="warning-label">? ${s.probable}</p>` : ""}${r.cofactor !== "1" ? `<p class="warning-label">${s.cofactor}: <b dir="ltr">${r.cofactor}</b></p>` : ""}<div class="result-bottom"><span>${ico("ShieldCheck")}${r.verified ? s.verified : "✕"}</span><span class="mono">${fmt(r.steps)} ${s.steps} <b>·</b> ${fmt(r.elapsed_ms)} ms</span></div></section>`;
}
function matrixPeek() {
  const s = t();
  const cells = [
    7, 286, 200, 176, 120, 165, 206, 75, 129, 109, 123, 111, 43, 52, 99, 128,
    111, 110, 98, 135, 112, 78, 118, 64,
  ];
  return `<section class="card matrix-peek"><div class="small-card-heading"><h3>${s.matrixCard}</h3><span>A₁</span></div><div class="mini-matrix" dir="ltr"><span class="matrix-bracket">[</span><div>${cells.map((v) => `<span style="--cell:${0.05 + v / 1400}">${v}</span>`).join("")}</div><span class="matrix-bracket">]</span></div><div class="matrix-dots">· · ·</div><div class="matrix-properties"><span>${ico("Check")}${s.fullRank}</span><span>${ico("Check")}${s.positive}</span></div><div class="matrix-fixed">${ico("LockKeyhole")}${s.fixed}</div><a href="#matrix" class="card-link">${s.explore}${ico("ArrowUpRight")}</a></section>`;
}
function capacityCard() {
  const s = t();
  return `<section class="card capacity-card"><div class="small-card-heading"><h3>${s.large}</h3>${ico("Microscope")}</div><p>${s.largeSub}</p><div class="capacity-scale"><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i></div>${[1, 2, 3].map((i) => `<div class="capacity-row"><strong dir="ltr">${s["size" + i]}</strong><span>${s["size" + i + "b"]}</span></div>`).join("")}</section>`;
}
function primesPage() {
  const s = t();
  return `${heading(s.primeTitle, s.primeSub)}<div class="two-col"><section class="card padded"><div class="tab-control">${["count", "nth"].map((m) => `<button data-prime-mode="${m}" class="${state.primeMode === m ? "selected" : ""}">${s[m]}</button>`).join("")}</div><form id="prime-form"><label for="prime-n">${state.primeMode === "count" ? "x" : "n"}</label><input class="text-input number-input" id="prime-n" inputmode="numeric" dir="ltr" value="${esc(state.primeN)}" maxlength="310" required><fieldset class="radio-group"><label><input name="precision" type="radio" value="exact" ${state.exact ? "checked" : ""}>${s.exact}</label><label><input name="precision" type="radio" value="approx" ${!state.exact ? "checked" : ""}>${s.approximate}</label></fieldset><p class="muted small">${s.exactLimits}</p>${btn(s.calculate, "prime", "ArrowUpRight", "primary full", busy.has("primes"))}</form>${err("primes")}${loading("primes")}${state.primeResult ? `<div class="prime-answer">${badge(state.primeResult.exact ? s.exact : s.approximate, state.primeResult.exact ? "green" : "amber")}<div class="big-number" dir="ltr">${esc(state.primeResult.value)}</div>${!state.primeResult.exact ? `<p class="warning-label">${s.notExact}</p>` : ""}<span class="mono small">${state.primeResult.method} · ${s.computeTime}: ${state.primeResult.elapsed_ms} ms</span>${runtimeLine(state.primeResult)}${state.primeResult.li ? `<p class="mono small" dir="ltr">li(x) ≈ ${esc(state.primeResult.li)}</p>` : ""}</div>` : ""}</section><div class="stack"><section class="card padded"><div class="section-title">${ico("ChartNoAxesCombined")}<h2>${s.distribution}</h2></div><p class="muted small">${s.distributionSub}</p><div class="prime-chart" dir="ltr">${[4, 4, 2, 2, 3, 2, 2, 3, 2, 1].map((v, i) => `<div><span>${v}</span><i style="height:${v * 34}px"></i><small>${(i + 1) * 10}</small></div>`).join("")}</div></section><section class="formula-card">${math(String.raw`\pi(x)=\sum_{p\leq x}1`, true)}<p>${s.countExplanation}</p><hr>${math(String.raw`p_n\approx\operatorname{li}^{-1}(n)`, true)}<p>${s.nthExplanation}</p></section></div></div>`;
}
function tableMatrix(rows) {
  return `<div class="matrix-table-wrap" dir="ltr"><table class="matrix-table"><tbody>${rows.map((row) => `<tr>${row.map((v) => `<td>${esc(v)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
}
function matrixPage() {
  const s = t(),
    m = state.matrix;
  return `${heading(s.matrixTitle, s.matrixSub)}<div class="notice amber-notice">${ico("TriangleAlert")}<div><strong>${s.correction}</strong><p>${s.correctionText}</p></div></div><div class="toolbar">${btn(s.audit, "audit", "ShieldCheck", "primary", busy.has("matrix"))}${m ? badge(`${Object.values(m.checks).filter(Boolean).length} / ${Object.keys(m.checks).length}`, "green", "CheckCheck") : ""}</div>${err("matrix")}${loading("matrix")}${
    m
      ? `<div class="two-col matrix-columns"><section class="card padded"><div class="section-title">${ico("Grid3X3")}<h2>${s.gram}</h2>${badge("6 × 6", "neutral")}</div>${tableMatrix(m.gram)}<div class="key-metric"><span>${s.determinant}</span><strong dir="ltr">${m.determinant}</strong></div><div class="key-metric"><span>${s.condition}</span><strong dir="ltr">${m.condition.toFixed(8)}</strong></div><h3>${s.eigen}</h3><div class="eigen-chart" dir="ltr">${m.eigenvalues.map((v, i) => `<div><span>λ${i + 1}</span><i style="--bar:${Math.max((v / m.eigenvalues[0]) * 100, 1)}%"></i><b>${v.toFixed(6)}</b></div>`).join("")}</div></section><section class="card padded"><div class="section-title">${ico("FileCheck2")}<h2>${s.tests}</h2></div><div class="audit-list">${Object.entries(
          m.checks,
        )
          .map(
            ([k, v]) =>
              `<div>${ico(v ? "CheckCircle2" : "X")}<span>${s.checkNames[k]}</span><code>${v ? "PASS" : "FAIL"}</code></div>`,
          )
          .join(
            "",
          )}</div><div class="formula-small">${math(String.raw`Q_\perp=I_{19}-A_1G^{-1}A_1^{T}`, true)}</div></section></div><details class="card details-card"><summary>${s.original} A₁ <span class="mono">19 × 6</span></summary>${tableMatrix(m.a1)}</details><details class="card details-card"><summary>${s.charpoly}</summary><div class="coefficient-list mono" dir="ltr">${m.charpoly.map((c, i) => `<div><span>λ^${6 - i}</span><strong>${c}</strong></div>`).join("")}</div></details><details class="card details-card"><summary>${s.leading}</summary><div class="coefficient-list mono" dir="ltr">${m.leading_minors.map((v, i) => `<div><span>Δ${i + 1}</span><strong>${v}</strong></div>`).join("")}</div></details>`
      : `<div class="audit-empty card">${ico("ShieldCheck")}<h2>${s.audit}</h2><p>${s.matrixSub}</p>${math(String.raw`G=A_1^{T}A_1\in\mathbb{Z}^{6\times 6}`, true)}</div>`
  }`;
}
function panelContext() {
  return { s: t(), math, ico, btn, badge, err, loading, esc, busy };
}
function runtimeLine(result) {
  const s = t();
  return result?.runtime
    ? `<p class="runtime-line"><span>${result.runtime.cache_hit ? s.cached : s.requestTime}</span><span class="mono">${result.runtime.wall_ms} ms</span></p>`
    : "";
}
function factorDiagnostics(r) {
  const s = t();
  return `<div class="engine-diagnostics"><span class="mono">${esc(r.method)}</span><span>${r.gcd_calls ?? 0} ${s.gcdCalls} · ${r.poly_evaluations ?? 0} ${s.polyEvals}</span><span>${s.phaseLabel}: ${
    Object.entries(r.phase_hits ?? {})
      .filter(([, v]) => v)
      .map(([name, v]) => `${name} ${v}`)
      .join(" · ") || "—"
  }</span>${r.schedule.startsWith("A1") ? `<small>${r.schedule_used ? s.usedSchedule : s.configuredOnly}</small>` : ""}</div>`;
}
function riemannPage() {
  const s = t(),
    r = state.spectral;
  return `${heading(s.riemannTitle, s.riemannSub)}<div class="notice amber-notice">${ico("Orbit")}<div><strong>${s.openProblem}</strong><p>${s.rhText}</p></div></div><section class="card padded spectral-card"><div class="card-header"><div class="section-title"><span class="section-icon">${ico("Orbit")}</span><div><h2>${s.spectral}</h2><p>${s.spectralSub}</p></div></div>${badge("ξ(s)", "neutral")}</div><div class="spectral-formula">${math(String.raw`\mathcal{Z}(A_1)=\sum_{k=1}^{\infty}(\gamma_k^2 I_6+G)^{-1}`, true)}${math(String.raw`\mu_j=\frac{1}{2\sqrt{\lambda_j}}\frac{\xi^{\prime}(\frac12+\sqrt{\lambda_j})}{\xi(\frac12+\sqrt{\lambda_j})}`, true)}</div><div class="conditional-note"><strong>${ico("CircleHelp")}${s.conditional}</strong><p>${s.conditionalText}</p></div>${btn(s.computeSpectral, "spectral", "Play", "primary", busy.has("spectral"))}${err("spectral")}${loading("spectral")}${r ? `<div class="spectral-metrics"><div><small>${s.trace}</small><strong class="mono" dir="ltr">${r.trace}</strong></div><div><small>${s.spectralDet}</small><strong class="mono" dir="ltr">${r.determinant}</strong></div></div><div class="mu-grid">${r.mu.map((v, i) => `<div><small>μ${i + 1}</small><strong class="mono">${v}</strong></div>`).join("")}</div>` : ""}</section>${criterionPanel(panelContext(), state)}${liPanel(panelContext(), state)}${r ? `<section class="card padded zeros-card"><h2>${s.zeros}</h2><p class="muted">${s.zerosSub}</p><div class="zeros-chart" dir="ltr">${r.zeros.map((v, i) => `<div style="--zero-height:${(v / 50) * 140}px"><span>½ + ${v.toFixed(5)}i</span><i></i><small>${i + 1}</small></div>`).join("")}</div></section>` : ""}<section class="sources"><h3>${s.reading}</h3><a href="https://dlmf.nist.gov/25.4" target="_blank" rel="noopener noreferrer">${s.source1}${ico("ExternalLink")}</a><a href="https://www.claymath.org/millennium/riemann-hypothesis/" target="_blank" rel="noopener noreferrer">${s.source2}${ico("ExternalLink")}</a></section>`;
}
function aiPage() {
  const s = t();
  return `${heading(s.aiTitle, s.aiSub)}<div class="two-col ai-columns"><section class="card padded"><div class="section-title"><span class="section-icon purple">${ico("Sparkles")}</span><h2>OpenRouter</h2>${badge("AI", "purple")}</div><div class="notice secure-notice">${ico("LockKeyhole")}<div><strong>${s.secure}</strong><p>${s.secureSub}</p><small>${state.aiConfigured ? s.configured : s.notConfigured}</small></div></div><div class="field-heading"><label for="model">${s.models}</label><button class="text-button" data-action="models" ${busy.has("models") ? "disabled" : ""}>${ico("RotateCw")}${s.refresh}</button></div><select id="model" class="text-input"><option value="">${s.modelPlaceholder}</option>${state.models.map((m) => `<option value="${esc(m.id)}" ${m.id === state.model ? "selected" : ""}>${esc(m.name)}</option>`).join("")}</select>${loading("models")}${err("models")}<label for="prompt">${s.prompt}</label><textarea class="text-input" id="prompt" rows="5" maxlength="4000" placeholder="${s.promptPlaceholder}">${esc(state.prompt)}</textarea><div class="prompt-suggestions">${[1, 2, 3].map((n) => `<button data-suggestion="${n}">${ico("Plus")}${s["prompt" + n]}</button>`).join("")}</div><div class="ai-disclaimer">${ico("ShieldCheck")}<p>${s.aiWarning}</p></div>${btn(s.send, "chat", "Send", "primary full", busy.has("chat") || !state.model)}${err("chat")}${loading("chat")}</section><div class="stack"><section class="card ai-output"><div class="card-header"><div class="section-title">${ico("BookOpen")}<h2>${s.aiResponse}</h2></div></div>${state.aiResult ? `<div class="ai-text">${esc(state.aiResult)}</div>` : `<div class="ai-empty"><div class="ai-orb">${ico("Sparkles")}</div>${math(String.raw`\text{curiosity}\; +\; \text{verification}`, true)}<p>${s.aiSub}</p></div>`}</section>${verificationCard()}</div></div>`;
}
function verificationCard() {
  const s = t(),
    r = state.verification;
  return `<section class="card padded"><div class="section-title">${ico("ShieldCheck")}<h2>${s.verifyTitle}</h2></div><p class="muted small verify-note">${s.verifyNote}</p><div class="verify-fields"><div><label for="verify-n">N</label><input id="verify-n" class="text-input mono" dir="ltr" inputmode="numeric" maxlength="310" value="${esc(state.verifyN)}"></div><div><label for="candidate">${s.candidate}</label><input id="candidate" class="text-input mono" dir="ltr" inputmode="numeric" maxlength="310" value="${esc(state.candidate)}"></div></div>${btn(s.verifyAction, "verify", "CheckCheck", "secondary", busy.has("verify"))}${err("verify")}${r ? `<div class="verify-output">${badge(r.nontrivial ? s.factorValid : s.factorInvalid, r.nontrivial ? "green" : "amber")}<p class="mono small" dir="ltr">gcd(N, d) = ${r.gcd}<br>N mod d = ${r.remainder}${r.divides ? `<br>N = ${r.candidate} × ${r.quotient}` : ""}</p></div>` : ""}</section>`;
}
function researchPage() {
  const s = t(),
    b = state.benchmark,
    e = state.ecm;
  return `${heading(s.researchTitle, s.researchSub)}${dynamicPanel(panelContext(), state)}${ecmSearchPanel(panelContext(), state)}<section class="card padded"><div class="section-title">${ico("ChartNoAxesCombined")}<h2>${s.benchmark}</h2>${badge("REPRODUCIBLE", "neutral")}</div><p class="muted">${s.benchmarkNote}</p><div class="benchmark-toolbar"><select id="bench-bits" class="text-input"><option value="24">24 ${s.bits}</option><option selected value="32">32 ${s.bits}</option><option value="40">40 ${s.bits}</option></select>${btn(s.runBenchmark, "benchmark", "Play", "primary", busy.has("benchmark"))}</div>${err("benchmark")}${loading("benchmark")}${b ? `<div class="table-scroll"><table class="benchmark-table"><thead><tr><th>N</th><th>${s.guidedShort}</th><th>${s.baseline}</th><th>${s.verified}</th></tr></thead><tbody>${b.rows.map((r) => `<tr><td class="mono">${r.n}</td><td>${fmt(r.guided.poly_evaluations)} ${s.polyEvals} · ${r.guided.gcd_calls} GCD · ${r.guided.elapsed_ms} ms ${!r.guided.complete ? "(partial)" : ""}</td><td>${fmt(r.baseline.poly_evaluations)} ${s.polyEvals} · ${r.baseline.gcd_calls} GCD · ${r.baseline.elapsed_ms} ms ${!r.baseline.complete ? "(partial)" : ""}</td><td>${r.guided.verified && r.baseline.verified ? "✓" : "✕"}</td></tr>`).join("")}</tbody></table></div><p class="warning-label">${s.noConclusion}</p>` : ""}</section><div class="two-col research-bottom"><section class="card padded"><div class="section-title">${ico("Network")}<h2>${s.ecm}</h2></div><p class="muted">${s.ecmNote}</p><div class="formula-small">${math(String.raw`E:y^2\equiv x^3+200x+374\pmod{731}`, true)}</div>${btn(s.ecmRun, "ecm", "Play", "secondary", busy.has("ecm"))}${err("ecm")}${loading("ecm")}${e ? `<ol class="ecm-steps" dir="ltr"><li>P = (7, 286); gcd(Δ, 731) = ${e.discriminant_gcd}</li><li>572⁻¹ mod 731 = ${e.inverse}; m = ${e.slope}</li><li>2P = (${e.double.join(", ")})</li><li>gcd(${e.next_denominator}, 731) = <b>${e.factor}</b></li><li><b>731 = ${e.factor} × ${e.cofactor} ✓</b></li></ol><p class="small muted">${s.ecmCorrection}</p>` : ""}</section><section class="card padded"><div class="section-title">${ico("Cpu")}<h2>${s.np}</h2></div><p class="muted">${s.npNote}</p><label for="cnf">${s.satLabel}</label><textarea id="cnf" class="text-input mono" rows="3" dir="ltr">${esc(state.cnf)}</textarea>${btn(s.satRun, "sat", "Play", "secondary", busy.has("sat"))}${err("sat")}${loading("sat")}${state.sat ? `<div class="sat-output">${badge(state.sat.satisfiable ? s.satYes : s.satNo, state.sat.satisfiable ? "green" : "amber")}<pre dir="ltr">${esc(JSON.stringify(state.sat.assignment ?? {}, null, 2))}</pre><small>${state.sat.visited} ${s.nodes}</small></div>` : ""}</section></div>`;
}
async function api(kind, data = {}, signal) {
  const response = await fetch("/api/" + kind, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
    signal,
  });
  let json;
  try {
    json = await response.json();
  } catch {
    throw Error("network");
  }
  if (!json.ok) throw Error(json.error || "network");
  return { ...json.result, runtime: json.runtime };
}
async function run(key, fn) {
  if (busy.has(key)) return;
  errors[key] = "";
  busy.add(key);
  shell();
  try {
    await fn();
  } catch (e) {
    if (e.name !== "AbortError") errors[key] = e.message || "network";
  } finally {
    busy.delete(key);
    shell();
  }
}
function toast(text) {
  const el = $("#toast");
  el.textContent = text;
  el.classList.add("visible");
  setTimeout(() => el.classList.remove("visible"), 2200);
}
function report() {
  return {
    application: "Primmer HGS-A1 1.1",
    author: "Dr Mohamed Saoudi",
    timestamp: new Date().toISOString(),
    result: state.factor,
    limits:
      "Bounded Pollard rho, not SIQS/GNFS. A1 speedup is unproven. Primality above 2^64 is probable (BPSW).",
  };
}
function navigate() {
  const next = location.hash.slice(1);
  if (
    ["factor", "primes", "matrix", "riemann", "ai", "research"].includes(next)
  ) {
    page = next;
    shell();
    window.scrollTo({ top: 0 });
  }
}
function bind() {
  document.querySelectorAll("[data-research-input]").forEach((el) =>
    el.addEventListener("input", (e) => {
      state[e.target.dataset.researchInput] = e.target.value;
      if (e.target.dataset.researchInput === "dynamicN") {
        state.dynamicMap = null;
        $(".dynamic-output")?.remove();
      } else if (e.target.dataset.researchInput === "ecmN") {
        state.ecmCompare = null;
        $(".ecm-search-output")?.remove();
      } else {
        state.defect = null;
        $(".defect-output")?.remove();
      }
    }),
  );
  $("#ecm-search-form")?.addEventListener("submit", (e) => {
    e.preventDefault();
    action("ecm-compare");
  });
  $("#map-form")?.addEventListener("submit", (e) => {
    e.preventDefault();
    action("a1-map");
  });
  $("#defect-form")?.addEventListener("submit", (e) => {
    e.preventDefault();
    action("defect");
  });

  if (busy.has("primes"))
    document
      .querySelectorAll(
        "#prime-form input, #prime-form button, [data-prime-mode]",
      )
      .forEach((el) => (el.disabled = true));
  if (busy.has("sat") && $("#cnf")) $("#cnf").disabled = true;
  if (busy.has("verify"))
    document
      .querySelectorAll("#verify-n, #candidate")
      .forEach((el) => (el.disabled = true));

  $("#factor-form")?.addEventListener("submit", (e) => {
    e.preventDefault();
    factorRun();
  });
  $("#number")?.addEventListener("input", (e) => {
    state.n = e.target.value;
    $("#number-meta").textContent = inputMeta(state.n);
  });
  $("#strategy")?.addEventListener(
    "change",
    (e) => (state.guided = e.target.value === "a1"),
  );
  $("#prime-n")?.addEventListener("input", (e) => {
    state.primeN = e.target.value;
    state.primeResult = null;
    $(".prime-answer")?.remove();
  });
  $("#prime-form")?.addEventListener("submit", (e) => {
    e.preventDefault();
    primeRun();
  });
  document.querySelectorAll('[name="precision"]').forEach((el) =>
    el.addEventListener("change", (e) => {
      state.exact = e.target.value === "exact";
      state.primeResult = null;
      shell();
    }),
  );
  $("#prompt")?.addEventListener(
    "input",
    (e) => (state.prompt = e.target.value),
  );
  $("#model")?.addEventListener("change", (e) => {
    state.model = e.target.value;
    shell();
  });
  $("#verify-n")?.addEventListener("input", (e) => {
    state.verifyN = e.target.value;
    state.verification = null;
    $(".verify-output")?.remove();
  });
  $("#candidate")?.addEventListener("input", (e) => {
    state.candidate = e.target.value;
    state.verification = null;
    $(".verify-output")?.remove();
  });
  $("#cnf")?.addEventListener("input", (e) => {
    state.cnf = e.target.value;
    state.sat = null;
    $(".sat-output")?.remove();
  });
  document.querySelectorAll("[data-example]").forEach((el) =>
    el.addEventListener("click", () => {
      state.n = el.dataset.example;
      state.factor = null;
      errors.factor = "";
      shell();
      $("#number").focus();
    }),
  );
  document.querySelectorAll("[data-prime-mode]").forEach((el) =>
    el.addEventListener("click", () => {
      state.primeMode = el.dataset.primeMode;
      state.primeResult = null;
      if (state.primeMode === "nth") state.primeN = "10000";
      shell();
    }),
  );
  document.querySelectorAll("[data-suggestion]").forEach((el) =>
    el.addEventListener("click", () => {
      state.prompt = t()["prompt" + el.dataset.suggestion];
      shell();
      $("#prompt").focus();
    }),
  );
  document
    .querySelectorAll("[data-action]")
    .forEach((el) =>
      el.addEventListener("click", () => action(el.dataset.action)),
    );
}
function factorRun() {
  controller = new AbortController();
  state.factor = null;
  return run("factor", async () => {
    state.factor = await api(
      "factor",
      { n: state.n, guided: state.guided },
      controller.signal,
    );
  });
}
function primeRun() {
  state.primeResult = null;
  return run("primes", async () => {
    state.primeResult = await api("primes", {
      n: state.primeN,
      mode: state.primeMode,
      exact: state.exact,
    });
  });
}
async function action(a) {
  switch (a) {
    case "lang":
      lang = lang === "ar" ? "fr" : "ar";
      localStorage.setItem("primmer-lang", lang);
      shell();
      break;
    case "menu":
      document.body.classList.toggle("menu-open");
      break;
    case "focus":
      $("#number")?.focus();
      $("#factor-form")?.scrollIntoView({
        behavior: "smooth",
        block: "center",
      });
      break;
    case "cancel":
      controller?.abort();
      break;
    case "copy":
      try {
        await navigator.clipboard.writeText(
          `${state.factor.n} = ${state.factor.factors
            .map((f) => f.value)
            .concat(
              state.factor.cofactor !== "1" ? [state.factor.cofactor] : [],
            )
            .join(" × ")}`,
        );
        toast(t().copied);
      } catch {
        toast(t().error);
      }
      break;
    case "export": {
      const url = URL.createObjectURL(
        new Blob([JSON.stringify(report(), null, 2)], {
          type: "application/json",
        }),
      );
      const link = document.createElement("a");
      link.href = url;
      link.download = "primmer-factorization.json";
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      break;
    }
    case "verify":
      state.verification = null;
      run("verify", async () => {
        state.verification = await api("verify", {
          n: state.verifyN,
          candidate: state.candidate,
        });
      });
      break;
    case "prime":
      primeRun();
      break;
    case "audit":
      run("matrix", async () => {
        state.matrix = await api("matrix");
      });
      break;
    case "spectral":
      run("spectral", async () => {
        state.spectral = await api("spectral");
      });
      break;
    case "criterion":
      run("rh-criterion", async () => {
        state.criterion = await api("rh-criterion");
      });
      break;
    case "li-study":
      run("rh-study", async () => {
        state.liStudy = await api("rh-study");
      });
      break;
    case "defect":
      state.defect = null;
      run("rh-defect", async () => {
        state.defect = await api("rh-defect", {
          lambda: state.defectLambda,
          gamma: state.defectGamma,
          delta: state.defectDelta,
        });
      });
      break;
    case "a1-map":
      state.dynamicMap = null;
      run("a1-map", async () => {
        state.dynamicMap = await api("a1-map", { n: state.dynamicN });
      });
      break;
    case "ecm-compare":
      state.ecmCompare = null;
      run("ecm-compare", async () => {
        state.ecmCompare = await api("ecm-compare", { n: state.ecmN });
      });
      break;
    case "ecm":
      run("ecm", async () => {
        state.ecm = await api("ecm");
      });
      break;
    case "benchmark": {
      const bits = Number($("#bench-bits").value);
      run("benchmark", async () => {
        state.benchmark = await api("benchmark", { bits, samples: 6 });
      });
      break;
    }
    case "sat":
      run("sat", async () => {
        let clauses;
        try {
          clauses = JSON.parse(state.cnf);
        } catch {
          throw Error("invalid_cnf");
        }
        state.sat = await api("sat", { clauses });
      });
      break;
    case "models":
      run("models", async () => {
        let data;
        try {
          data = await (await fetch("/api/models")).json();
        } catch {
          throw Error("network");
        }
        if (!data.ok) throw Error(data.error);
        state.models = data.models;
        state.aiConfigured = data.configured;
        state.model = data.models[0]?.id || "";
        if (!state.model) throw Error("noModels");
      });
      break;
    case "chat":
      state.aiResult = null;
      run("chat", async () => {
        const result = await api("chat", {
          model: state.model,
          prompt: state.prompt,
          lang,
        });
        state.aiResult = result.text;
      });
      break;
  }
}
window.addEventListener("hashchange", () => {
  document.body.classList.remove("menu-open");
  navigate();
});
shell();
fetch("/api/health")
  .then((r) => r.json())
  .then((r) => {
    state.connected = r.ok;
    state.aiConfigured = r.ai_configured;
    shell();
  })
  .catch(() => {
    state.connected = false;
    shell();
  });

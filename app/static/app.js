// Incident console: auto-investigated incidents (from Firestore) + live manual questions.
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const bold = (s) => esc(s).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
const TOOL_LABELS = {
  query_metrics: ["📊", "Checking metrics (Cloud Monitoring)"],
  service_status: ["☁️", "Checking services (Cloud Run + Cloud SQL)"],
  recent_deploys: ["🚀", "Checking recent deploys"],
  service_logs: ["📜", "Reading logs (Cloud Logging)"],
};
const STATUS = { queued: "⏳ queued", investigating: "🤖 investigating…", done: "✅ investigated" };
let busy = false;
let incidents = [];

function ago(epochSeconds) {
  const s = Math.max(0, Math.round(Date.now() / 1000 - epochSeconds));
  return s < 60 ? `${s}s ago` : s < 3600 ? `${Math.floor(s / 60)}m ago` : `${Math.floor(s / 3600)}h ago`;
}

async function refreshIncidents() {
  incidents = await fetch("/api/incidents").then((r) => r.json()).catch(() => incidents);
  const open = incidents.filter((i) => i.state === "open");
  $("status").className = `status ${open.length ? "crit" : "ok"}`;
  $("status-text").textContent = open.length
    ? `Incident · ${open.length} open` : "ChaiCart · All systems normal";
  $("alerts").innerHTML = incidents.length
    ? incidents.map((i, n) => `
      <div class="alert ${i.state === "open" ? "critical" : "resolved"}">
        <div class="top"><b>${esc(i.title)}</b><span class="pill">${i.state === "open" ? "open" : "resolved"}</span></div>
        <p>${esc(i.summary).slice(0, 140)}</p>
        <div class="foot"><span class="muted small">${ago(i.started_at)} · ${STATUS[i.status] || ""}</span>
          <button class="btn primary" data-incident="${n}" ${i.status === "done" ? "" : "disabled"}>View investigation</button></div>
      </div>`).join("")
    : '<div class="calm"><span>✅</span>No incidents.<br />ChaiCart is healthy.</div>';
}

function addStep(html, running = false) {
  const li = document.createElement("li");
  li.className = `step${running ? " running" : ""}`;
  li.innerHTML = html;
  $("timeline").appendChild(li);
  li.scrollIntoView({ behavior: "smooth", block: "nearest" });
  return li;
}

function renderAnswer(text) {
  const html = bold(text).replace(/<strong>Status:<\/strong>\s*(healthy|degraded|down)/i,
    (_, s) => `<strong>Status:</strong> <span class="badge ${s.toLowerCase()}">${s}</span>`);
  $("answer").innerHTML = `<div class="label">Agent conclusion</div><div class="text">${html}</div>
    <div class="feedback">Was this helpful? <button class="btn" data-vote="up">👍</button><button class="btn" data-vote="down">👎</button></div>`;
  $("answer").hidden = false;
}

function startTimeline(label, question) {
  $("empty").hidden = true;
  $("answer").hidden = true;
  $("timeline").innerHTML = "";
  $("elapsed").textContent = "";
  $("asked").hidden = false;
  $("asked").innerHTML = `<span class="muted small">${label}</span><br />${esc(question)}`;
  return { pending: {}, thinking: null };
}

// One event from the agent (live stream or saved in Firestore) -> one UI update.
function renderEvent(ev, ctx) {
  ctx.thinking?.remove();
  ctx.thinking = null;
  if (ev.type === "tool_call") {
    const [icon, label] = TOOL_LABELS[ev.tool] || ["🔧", ev.tool];
    const target = ev.args.service ? ` · <b>${esc(ev.args.service)}</b>` : "";
    const code = ev.args.promql ? `<code>${esc(ev.args.promql)}</code>` : "";
    (ctx.pending[ev.tool] ||= []).push(addStep(`<div class="title">${icon} ${label}${target}</div>${code}`, true));
  } else if (ev.type === "tool_result") {
    const step = ctx.pending[ev.tool]?.shift() || addStep(`<div class="title">🔧 ${esc(ev.tool)}</div>`);
    step.classList.remove("running");
    step.insertAdjacentHTML("beforeend", `<details><summary>View evidence</summary><pre>${esc(ev.output)}</pre></details>`);
  } else if (ev.type === "answer") {
    renderAnswer(ev.text);
  } else if (ev.type === "error") {
    addStep(`<span class="error">❌ ${esc(ev.text)}</span>`);
  } else if (ev.type === "done") {
    $("elapsed").textContent = `completed in ${ev.seconds}s`;
  }
}

async function ask(question) {
  busy = true;
  $("ask-btn").disabled = true;
  const ctx = startTimeline("Question", question);
  ctx.thinking = addStep('<span class="thinking">🤖 Thinking about where to look…</span>', true);
  try {
    const res = await fetch("/api/investigate", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question }),
    });
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop();
      for (const line of lines.filter(Boolean)) {
        const ev = JSON.parse(line);
        renderEvent(ev, ctx);
        if (ev.type === "tool_result") ctx.thinking = addStep('<span class="thinking">🤖 Analysing the evidence…</span>', true);
      }
    }
  } catch (err) {
    addStep(`<span class="error">❌ ${esc(err.message)}</span>`);
  } finally {
    ctx.thinking?.remove();
    busy = false;
    $("ask-btn").disabled = false;
  }
}

function showIncident(i) {
  const ctx = startTimeline("🚨 Auto-investigated alert", `${i.title}: ${i.summary}`);
  (i.steps || []).forEach((ev) => renderEvent(ev, ctx));
}

$("alerts").addEventListener("click", (e) => {
  const btn = e.target.closest("[data-incident]");
  if (btn) showIncident(incidents[btn.dataset.incident]);
});
$("ask").addEventListener("submit", (e) => {
  e.preventDefault();
  if (!busy) ask($("question").value);
});
$("answer").addEventListener("click", async (e) => {
  const vote = e.target.dataset.vote;
  if (!vote) return;
  await fetch(`/api/feedback/${vote}`, { method: "POST" });
  e.target.parentElement.textContent = "Thanks — feedback recorded in Cloud Logging 👍";
});

fetch("/api/links").then((r) => r.json()).then((l) => {
  $("shop-link").href = l.shop;
  $("bifrost-link").href = l.bifrost;
});
refreshIncidents();
setInterval(refreshIncidents, 5000);

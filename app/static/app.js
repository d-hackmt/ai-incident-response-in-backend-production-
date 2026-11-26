// Incident console: poll alerts, stream an investigation step by step, render the answer.
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const bold = (s) => esc(s).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
const TOOL_LABELS = {
  query_metrics: ["📊", "Checking metrics"],
  container_status: ["🐳", "Checking containers"],
  container_logs: ["📜", "Reading logs"],
};
let busy = false;

function ago(iso) {
  const s = Math.max(0, Math.round((Date.now() - new Date(iso)) / 1000));
  return s < 60 ? `${s}s` : `${Math.floor(s / 60)}m ${s % 60}s`;
}

async function refreshAlerts() {
  const alerts = await fetch("/api/alerts").then((r) => r.json()).catch(() => null);
  if (!alerts) return;
  const firing = alerts.filter((a) => a.state === "firing");
  $("status").className = `status ${firing.length ? "crit" : "ok"}`;
  $("status-text").textContent = firing.length
    ? `Incident · ${firing.length} alert${firing.length > 1 ? "s" : ""} firing`
    : "ChaiCart · All systems normal";
  $("alerts").innerHTML = alerts.length
    ? alerts.map((a) => `
      <div class="alert ${esc(a.severity)} ${esc(a.state)}">
        <div class="top"><b>${esc(a.name)}</b><span class="pill">${a.state === "firing" ? esc(a.severity) : "pending"}</span></div>
        <p>${esc(a.summary)}</p>
        <div class="foot"><span class="muted small">${a.state} for ${ago(a.since)}</span>
          <button class="btn primary" ${busy ? "disabled" : ""} data-alert="${esc(a.name)}" data-summary="${esc(a.summary)}">Investigate</button></div>
      </div>`).join("")
    : '<div class="calm"><span>✅</span>No active alerts.<br />ChaiCart is healthy.</div>';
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

async function investigate(question) {
  busy = true;
  $("ask-btn").disabled = true;
  $("empty").hidden = true;
  $("answer").hidden = true;
  $("timeline").innerHTML = "";
  $("asked").hidden = false;
  $("asked").innerHTML = `<span class="muted small">Question</span><br />${esc(question)}`;
  let thinking = addStep('<span class="thinking">🤖 Thinking about where to look…</span>', true);
  const pending = {};
  try {
    const res = await fetch("/api/investigate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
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
        thinking?.remove();
        thinking = null;
        if (ev.type === "tool_call") {
          const [icon, label] = TOOL_LABELS[ev.tool] || ["🔧", ev.tool];
          const detail = ev.args.promql || ev.args.service || "";
          (pending[ev.tool] ||= []).push(addStep(`<div class="title">${icon} ${label}${ev.args.service ? ` of <b>${esc(ev.args.service)}</b>` : ""}</div>
            ${detail && ev.args.promql ? `<code>${esc(detail)}</code>` : ""}`, true));
        } else if (ev.type === "tool_result") {
          const step = pending[ev.tool]?.shift() || addStep(`<div class="title">🔧 ${esc(ev.tool)}</div>`);
          step.classList.remove("running");
          step.insertAdjacentHTML("beforeend", `<details><summary>View evidence</summary><pre>${esc(ev.output)}</pre></details>`);
          thinking = addStep('<span class="thinking">🤖 Analysing the evidence…</span>', true);
        } else if (ev.type === "answer") {
          renderAnswer(ev.text);
        } else if (ev.type === "error") {
          addStep(`<span class="error">❌ ${esc(ev.text)}</span>`);
        } else if (ev.type === "done") {
          $("elapsed").textContent = `completed in ${ev.seconds}s`;
        }
      }
    }
  } catch (err) {
    addStep(`<span class="error">❌ ${esc(err.message)}</span>`);
  } finally {
    thinking?.remove();
    busy = false;
    $("ask-btn").disabled = false;
    refreshAlerts();
  }
}

$("alerts").addEventListener("click", (e) => {
  const btn = e.target.closest("[data-alert]");
  if (btn && !busy) investigate(`Alert "${btn.dataset.alert}" is firing: ${btn.dataset.summary}. Find the root cause.`);
});
$("ask").addEventListener("submit", (e) => {
  e.preventDefault();
  if (!busy) investigate($("question").value);
});
$("answer").addEventListener("click", async (e) => {
  const vote = e.target.dataset.vote;
  if (!vote) return;
  await fetch(`/api/feedback/${vote}`, { method: "POST" });
  e.target.parentElement.textContent = "Thanks — feedback recorded in Grafana 👍";
});

refreshAlerts();
setInterval(refreshAlerts, 5000);

// Minimal UI logic: chaos buttons, ask the agent, render answer, send feedback.
const $ = (sel) => document.querySelector(sel);

async function post(url, body) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || res.statusText);
  return data;
}

// Escape HTML first, then allow **bold** only — never inject raw model output as HTML.
function render(text) {
  const safe = text.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[c]);
  return safe.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
}

document.querySelectorAll(".chaos button").forEach((btn) =>
  btn.addEventListener("click", async () => {
    const { mode } = await post(`/api/chaos/${btn.dataset.mode}`);
    $("#mode").textContent = mode;
  }),
);

document.querySelectorAll(".chip").forEach((chip) =>
  chip.addEventListener("click", () => {
    $("#question").value = chip.textContent;
    $("#ask").requestSubmit();
  }),
);

$("#ask").addEventListener("submit", async (event) => {
  event.preventDefault();
  const send = $("#send");
  send.disabled = true;
  send.textContent = "Investigating…";
  $("#result").hidden = false;
  $("#answer").textContent = "🔎 Checking metrics, logs and deploys…";
  $("#tools").textContent = $("#seconds").textContent = "";
  try {
    const data = await post("/api/investigate", { question: $("#question").value });
    $("#answer").innerHTML = render(data.answer);
    $("#tools").innerHTML = data.tools.map((t) => `<span class="tool">${t}</span>`).join("") || "no tools used";
    $("#seconds").textContent = `${data.seconds}s`;
  } catch (err) {
    $("#answer").innerHTML = `<span class="error">${render(err.message)}</span>`;
  } finally {
    send.disabled = false;
    send.textContent = "Investigate";
  }
});

// Event delegation, so the buttons keep working after we reset the feedback box.
const feedbackHTML = $(".feedback").innerHTML;
$(".feedback").addEventListener("click", async (event) => {
  const vote = event.target.dataset.vote;
  if (!vote) return;
  await post(`/api/feedback/${vote}`);
  $(".feedback").textContent = "Thanks for the feedback!";
});
$("#ask").addEventListener("submit", () => ($(".feedback").innerHTML = feedbackHTML));

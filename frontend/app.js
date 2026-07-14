const form = document.querySelector("#ticket-form");
const ticket = document.querySelector("#ticket");
const count = document.querySelector("#character-count");
const submit = document.querySelector("#submit-button");
const status = document.querySelector("#status");
const empty = document.querySelector("#empty-state");
const result = document.querySelector("#result");
const errorBox = document.querySelector("#error");

function setStatus(text, state) { status.textContent=text; status.className=`status ${state}`; }
function updateCount() { count.textContent=`${ticket.value.length} / 2000`; }
ticket.addEventListener("input", updateCount);
document.querySelectorAll("[data-example]").forEach(button => button.addEventListener("click", () => { ticket.value=button.dataset.example; updateCount(); ticket.focus(); }));

form.addEventListener("submit", async event => {
  event.preventDefault();
  errorBox.classList.add("hidden"); result.classList.add("hidden"); empty.classList.remove("hidden");
  submit.disabled=true; setStatus("Running", "running");
  try {
    const response = await fetch("/api/tickets", { method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({ticket:ticket.value.trim()}) });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "The workflow failed.");
    document.querySelector("#category").textContent=data.category;
    document.querySelector("#urgency").textContent=`${data.urgency} urgency`;
    document.querySelector("#revisions").textContent=`${data.revisions} revisions`;
    document.querySelector("#summary").textContent=data.summary;
    document.querySelector("#final-response").textContent=data.final_response;
    empty.classList.add("hidden"); result.classList.remove("hidden"); setStatus("Complete", "done");
  } catch (error) {
    empty.classList.add("hidden"); errorBox.textContent=error.message; errorBox.classList.remove("hidden"); setStatus("Failed", "failed");
  } finally { submit.disabled=false; }
});


/* JSSP Workbench frontend: upload -> race -> Gantt. Vanilla JS, no build step. */

const $ = (id) => document.getElementById(id);
let lastRace = null;

async function loadInstances() {
  const resp = await fetch("/api/instances");
  const data = await resp.json();
  for (const name of data.instances) {
    const opt = document.createElement("option");
    opt.value = name;
    opt.textContent = name;
    $("instance-name").appendChild(opt);
  }
}

async function race() {
  $("race-btn").disabled = true;
  $("race-btn").textContent = "Racing…";
  const body = {
    instance_name: $("instance-name").value,
    upload_text: $("upload-text").value.trim() || null,
    time_limit_s: parseFloat($("time-limit").value) || 5,
    rules: ["spt", "mwkr"],
    with_cp_sat: $("with-cp-sat").checked,
  };
  try {
    const resp = await fetch("/api/race", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({ detail: resp.statusText }));
      throw new Error(err.detail || "race failed");
    }
    lastRace = await resp.json();
    renderResults();
  } catch (e) {
    alert(`Race failed: ${e.message}`);
  } finally {
    $("race-btn").disabled = false;
    $("race-btn").textContent = "Race solvers";
  }
}

function renderResults() {
  const { instance, results, best_solver } = lastRace;
  $("instance-meta").textContent =
    `${instance.name} — ${instance.num_jobs} jobs × ${instance.num_machines} machines · ` +
    `matrix ${instance.matrix_hash.slice(0, 12)}… · best: ${best_solver}`;
  const tbody = $("results-table").querySelector("tbody");
  tbody.innerHTML = "";
  const select = $("gantt-solver");
  select.innerHTML = "";
  for (const r of results) {
    const tr = document.createElement("tr");
    if (r.solver === best_solver) tr.classList.add("best");
    const gap = r.gap_to_bound_pct == null ? "—" : r.gap_to_bound_pct.toFixed(2);
    const bound = r.best_bound == null ? "—" : r.best_bound;
    tr.innerHTML =
      `<td>${r.solver}</td><td>${r.makespan}</td><td>${r.status}</td>` +
      `<td>${r.wall_time_s.toFixed(3)}</td><td>${bound}</td><td>${gap}</td>` +
      `<td>${r.solver === best_solver ? "🏆" : ""}</td>`;
    tbody.appendChild(tr);
    const opt = document.createElement("option");
    opt.value = r.solver;
    opt.textContent = r.solver;
    select.appendChild(opt);
  }
  $("results").classList.remove("hidden");
  $("gantt").classList.remove("hidden");
}

async function fetchGantt(format) {
  if (!lastRace) return;
  const solverName = $("gantt-solver").value;
  const result = lastRace.results.find((r) => r.solver === solverName);
  $("gantt-status").textContent = format === "gif" ? "animating…" : "rendering…";
  const body = {
    instance_name: lastRace.instance.name === "uploaded" ? null : lastRace.instance.name,
    upload_text: lastRace.instance.name === "uploaded" ? $("upload-text").value.trim() : null,
    schedule: result.schedule,
    format,
    fps: 2,
  };
  const resp = await fetch("/api/gantt", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!resp.ok) {
    $("gantt-status").textContent = "failed";
    return;
  }
  const blob = await resp.blob();
  $("gantt-img").src = URL.createObjectURL(blob);
  $("gantt-status").textContent = format === "gif" ? "animation ready" : "chart ready";
}

$("race-btn").addEventListener("click", race);
$("png-btn").addEventListener("click", () => fetchGantt("png"));
$("gif-btn").addEventListener("click", () => fetchGantt("gif"));

loadInstances();

(function () {
  "use strict";

  var state = {
    divisions: [],
    agents: [],
    runbooks: [],
    selected: null,
    run: null,
    division: "all",
    query: ""
  };

  function el(id) { return document.getElementById(id); }

  function api(path, options) {
    return fetch(path, options || {}).then(function (response) {
      return response.json();
    });
  }

  function node(tag, className, text) {
    var element = document.createElement(tag);
    if (className) { element.className = className; }
    if (text !== undefined && text !== null) { element.textContent = text; }
    return element;
  }

  function renderStats(stats) {
    var container = el("stats");
    container.innerHTML = "";
    [
      ["specialists", stats.agents],
      ["divisions", stats.divisions],
      ["runbooks", stats.runbooks],
      ["phases", stats.playbooks]
    ].forEach(function (pair) {
      var stat = node("div", "stat");
      stat.appendChild(node("b", null, String(pair[1])));
      stat.appendChild(node("span", null, pair[0]));
      container.appendChild(stat);
    });
  }

  function renderDivisions() {
    var container = el("division-chips");
    container.innerHTML = "";
    var all = node("button", "chip" + (state.division === "all" ? " active" : ""), "All");
    all.onclick = function () { state.division = "all"; renderDivisions(); renderAgents(); };
    container.appendChild(all);
    state.divisions.forEach(function (division) {
      var chip = node("button", "chip" + (state.division === division.key ? " active" : ""), division.label);
      chip.onclick = function () { state.division = division.key; renderDivisions(); renderAgents(); };
      container.appendChild(chip);
    });
  }

  function renderAgents() {
    var container = el("agent-list");
    container.innerHTML = "";
    var needle = state.query.toLowerCase();
    var matches = state.agents.filter(function (agent) {
      if (state.division !== "all" && agent.division !== state.division) { return false; }
      if (!needle) { return true; }
      return (agent.name + " " + agent.description + " " + agent.slug + " " + agent.vibe).toLowerCase().indexOf(needle) >= 0;
    });
    if (!matches.length) {
      container.appendChild(node("p", "empty", "No specialist matches that filter."));
      return;
    }
    matches.forEach(function (agent) {
      var card = node("div", "agent");
      card.style.borderLeftColor = agent.color;
      card.appendChild(node("h4", null, (agent.emoji || "") + "  " + agent.name));
      card.appendChild(node("div", "slug", agent.slug + "  -  " + agent.division));
      card.appendChild(node("p", null, agent.description));
      container.appendChild(card);
    });
  }

  function renderRunbooks() {
    var container = el("runbook-list");
    container.innerHTML = "";
    state.runbooks.forEach(function (runbook) {
      var card = node("div", "runbook" + (state.selected === runbook.slug ? " selected" : ""));
      card.appendChild(node("h4", null, runbook.title));
      card.appendChild(node("div", "meta", runbook.mode + "  -  " + runbook.duration + "  -  " + runbook.roster.length + " teams"));
      card.appendChild(node("p", null, runbook.summary));
      card.onclick = function () { selectRunbook(runbook.slug); };
      container.appendChild(card);
    });
  }

  function selectRunbook(slug) {
    state.selected = slug;
    renderRunbooks();
    api("/api/runbooks/" + slug).then(function (payload) {
      el("team-view").classList.remove("hidden");
      el("team-title").textContent = "Crew for " + payload.title;
      renderCrew(payload.team);
      renderPlan(payload.plan);
    });
  }

  function renderCrew(team) {
    var container = el("crew-list");
    container.innerHTML = "";
    team.members.forEach(function (member) {
      var row = node("div", "crew-row");
      row.appendChild(node("div", null, member.name));
      var activation = member.activation.kind;
      if (activation === "phase") { activation = "phase " + member.activation.from_phase + "+"; }
      row.appendChild(node("div", "muted", member.group + "  -  " + activation + "  -  " + member.division));
      container.appendChild(row);
    });
  }

  function renderPlan(plan) {
    var container = el("plan-list");
    container.innerHTML = "";
    plan.forEach(function (entry) {
      var row = node("div", "plan-row");
      row.appendChild(node("div", null, "Phase " + entry.phase + "  -  " + entry.name));
      row.appendChild(node("div", "muted", "Gate: " + entry.gate));
      row.appendChild(node("div", "muted", entry.crew.length ? entry.crew.join(", ") : "no crew"));
      container.appendChild(row);
    });
  }

  function runPipeline() {
    var button = el("run-button");
    button.disabled = true;
    button.textContent = "Running...";
    api("/api/runs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ runbook: state.selected, project: "Agency Runtime Demo" })
    }).then(function (run) {
      state.run = run;
      renderRun(run);
    }).catch(function (error) {
      el("run-title").textContent = "Run failed";
      el("run-status").textContent = String(error);
    }).then(function () {
      button.disabled = false;
      button.textContent = "Run the pipeline";
    });
  }

  function renderRun(run) {
    el("run-view").classList.remove("hidden");
    el("run-title").textContent = "Run " + run.run_id;
    var status = el("run-status");
    status.textContent = run.status;
    status.className = "badge " + run.status;

    var summary = el("run-summary");
    summary.innerHTML = "";
    [
      ["status", run.status],
      ["phases", run.phases.length],
      ["artefacts", run.artifacts.length],
      ["handoffs", run.handoffs.length],
      ["crew", run.team.length]
    ].forEach(function (pair) {
      var stat = node("div", "stat");
      stat.appendChild(node("b", null, String(pair[1])));
      stat.appendChild(node("span", null, pair[0]));
      summary.appendChild(stat);
    });

    var timeline = el("timeline");
    timeline.innerHTML = "";
    run.phases.forEach(function (phase) {
      var box = node("div", "phase");
      var head = node("div", "phase-head");
      head.appendChild(node("strong", null, "Phase " + phase.phase + "  -  " + phase.name));
      var badge = node("span", "badge " + phase.status, phase.status);
      head.appendChild(badge);
      box.appendChild(head);
      box.appendChild(node("div", "objective", phase.objective));
      box.appendChild(node("div", "muted", "Crew: " + (phase.members.join(", ") || "none")));
      phase.gates.forEach(function (gate) {
        var gateLine = node("div", "objective", "Gate " + gate.gate_id + " attempt " + gate.attempt + ": " + gate.status);
        box.appendChild(gateLine);
        var list = node("div", "criteria");
        gate.criteria.forEach(function (criterion) {
          var row = node("div", "criterion");
          row.appendChild(node("b", null, criterion.status.toUpperCase()));
          row.appendChild(node("span", null, criterion.criterion_id + ": " + criterion.detail));
          list.appendChild(row);
        });
        box.appendChild(list);
      });
      timeline.appendChild(box);
    });

    var artifacts = el("artifact-list");
    artifacts.innerHTML = "";
    run.artifact_meta && Object.keys(run.artifact_meta).sort().forEach(function (id) {
      var meta = run.artifact_meta[id];
      var row = node("div", "artifact-row");
      row.appendChild(node("div", null, meta.title || id));
      row.appendChild(node("div", "muted", id + "  -  " + meta.agent_name));
      row.onclick = function () { openArtifact(run.run_id, id); };
      artifacts.appendChild(row);
    });

    var handoffs = el("handoff-list");
    handoffs.innerHTML = "";
    run.handoffs.forEach(function (handoff) {
      var row = node("div", "handoff-row");
      row.appendChild(node("div", null, handoff.from_agent + "  ->  " + handoff.to_agent));
      row.appendChild(node("div", "muted", "phase " + handoff.phase + "  -  " + handoff.task_reference));
      handoffs.appendChild(row);
    });
  }

  function openArtifact(runId, artifactId) {
    api("/api/runs/" + runId + "/artifacts/" + artifactId).then(function (payload) {
      var viewer = el("viewer");
      viewer.innerHTML = "";
      viewer.appendChild(node("pre", null, payload.content));
      viewer.scrollTop = 0;
    });
  }

  function boot() {
    api("/api/catalog").then(renderStats);
    api("/api/divisions").then(function (payload) { state.divisions = payload.divisions; renderDivisions(); });
    api("/api/agents").then(function (payload) { state.agents = payload.agents; renderAgents(); });
    api("/api/runbooks").then(function (payload) { state.runbooks = payload.runbooks; renderRunbooks(); });
    el("agent-search").oninput = function (event) { state.query = event.target.value; renderAgents(); };
    el("run-button").onclick = runPipeline;
    el("viewer-close").onclick = function () {
      var viewer = el("viewer");
      viewer.innerHTML = "";
      viewer.appendChild(node("p", "empty", "Select an artefact to read it."));
    };
  }

  document.addEventListener("DOMContentLoaded", boot);
})();

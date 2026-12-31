(function () {
  "use strict";

  var MODE = document.documentElement.getAttribute("data-mode") || "live";

  var state = {
    divisions: [],
    agents: [],
    runbooks: [],
    selected: null,
    run: null,
    division: "all",
    query: "",
    tab: "crew",
    busy: false
  };

  /* ---------- dom helpers ---------- */

  function el(id) { return document.getElementById(id); }

  function node(tag, className, text) {
    var element = document.createElement(tag);
    if (className) { element.className = className; }
    if (text !== undefined && text !== null) { element.textContent = text; }
    return element;
  }

  function clear(container) {
    while (container.firstChild) { container.removeChild(container.firstChild); }
    return container;
  }

  function skeleton(container, count) {
    clear(container);
    for (var index = 0; index < (count || 3); index += 1) {
      container.appendChild(node("div", "skeleton"));
    }
  }

  /* ---------- toasts ---------- */

  function toast(message, kind) {
    var host = el("toast-host");
    var item = node("div", "toast " + (kind || ""), message);
    host.appendChild(item);
    window.setTimeout(function () {
      if (item.parentNode) { item.parentNode.removeChild(item); }
    }, 5200);
  }

  /* ---------- announcements ---------- */

  function announceRoster(count) {
    var line = el("roster-status");
    if (!line) { return; }
    if (!count) {
      line.textContent = "No specialist matches the current filter";
      line.className = "status-line warn";
      return;
    }
    line.textContent = count + (count === 1 ? " specialist" : " specialists") + " available";
    line.className = "status-line";
  }

  function showAlert(message) {
    var region = el("alert-region");
    if (!region) { return; }
    region.textContent = message;
    region.classList.add("visible");
    window.clearTimeout(Number(region.dataset.timer));
    region.dataset.timer = String(window.setTimeout(function () {
      region.textContent = "";
      region.classList.remove("visible");
    }, 9000));
  }

  function renderRosterError() {
    var container = clear(el("agent-list"));
    var box = node("div", "error-state");
    box.appendChild(node("strong", null, "The roster could not be loaded"));
    box.appendChild(node("p", null, "The catalogue did not answer. The runs already stored are unaffected."));
    var retry = node("button", "ghost small", "Try again");
    retry.setAttribute("type", "button");
    retry.onclick = function () {
      skeleton(el("agent-list"), 4);
      loadAgents();
    };
    box.appendChild(retry);
    container.appendChild(box);
    announceRoster(0);
  }

  function focusViewer() {
    var viewer = el("viewer");
    if (!viewer) { return; }
    try {
      viewer.focus({ preventScroll: true });
    } catch (error) {
      viewer.focus();
    }
  }

  /* ---------- shareable view state ---------- */

  function readUrlState() {
    var hash = window.location.hash || "";
    if (hash.indexOf("#roster") !== 0) { return; }
    var query = hash.slice("#roster".length).replace(/^\?/, "");
    query.split("&").forEach(function (pair) {
      if (!pair) { return; }
      var parts = pair.split("=");
      var key = decodeURIComponent(parts[0] || "");
      var value = decodeURIComponent(parts.slice(1).join("=") || "");
      if (key === "division") { state.division = value || "all"; }
      if (key === "q") { state.query = value || ""; }
    });
  }

  function updateUrlState() {
    var parts = ["division=" + encodeURIComponent(state.division)];
    if (state.query) { parts.push("q=" + encodeURIComponent(state.query)); }
    var next = "#roster?" + parts.join("&");
    if (window.history && window.history.replaceState) {
      window.history.replaceState(null, "", next);
    } else {
      window.location.hash = next;
    }
  }

  function copyCurrentLink() {
    updateUrlState();
    var url = window.location.href;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(url).then(function () {
        toast("Link to this view copied.", "success");
      }).catch(function () {
        toast(url, "error");
      });
    } else {
      toast(url, "error");
    }
  }

  /* ---------- keyboard ---------- */

  function openShortcuts() {
    var dialog = el("shortcuts-dialog");
    if (!dialog) { return; }
    if (typeof dialog.showModal === "function") {
      if (!dialog.open) { dialog.showModal(); }
    } else {
      dialog.setAttribute("open", "open");
    }
  }

  function closeShortcuts() {
    var dialog = el("shortcuts-dialog");
    if (!dialog || !dialog.open) { return; }
    if (typeof dialog.close === "function") { dialog.close(); } else { dialog.removeAttribute("open"); }
  }

  /* ---------- data store ---------- */

  function api(path) {
    return fetch(path, { headers: { "Accept": "application/json" } }).then(function (response) {
      if (!response.ok) { throw new Error("Request failed: " + response.status); }
      return response.json();
    });
  }

  function createStore() {
    if (MODE === "static") {
      var site = null;
      function load() {
        if (!site) { site = fetch("data/site.json").then(function (r) { return r.json(); }); }
        return site;
      }
      return {
        mode: "static",
        stats: function () { return load().then(function (d) { return d.stats; }); },
        divisions: function () { return load().then(function (d) { return d.divisions; }); },
        agents: function (division, query) {
          return load().then(function (d) {
            var agents = d.agents;
            var needle = (query || "").trim().toLowerCase();
            if (needle) {
              agents = agents.filter(function (agent) {
                var haystack = [
                  agent.name,
                  agent.description,
                  agent.vibe,
                  agent.division,
                  (agent.deliverables || []).join(" "),
                  (agent.mission || []).join(" "),
                  (agent.rules || []).join(" ")
                ].join(" ").toLowerCase();
                return haystack.indexOf(needle) !== -1;
              });
            }
            if (division) {
              agents = agents.filter(function (agent) { return agent.division === division; });
            }
            return agents;
          });
        },
        runbooks: function () { return load().then(function (d) { return d.runbooks; }); },
        runbook: function (slug) {
          return load().then(function (d) {
            var found = null;
            d.runbooks.forEach(function (item) { if (item.slug === slug) { found = item; } });
            return found;
          });
        },
        runs: function () { return load().then(function (d) { return d.runs; }); },
        run: function () { return load().then(function (d) { return d.run; }); },
        start: function () {
          return load().then(function (d) {
            return d.run;
          });
        },
        artifact: function (runId, artifactId) {
          return load().then(function (d) {
            return {
              id: artifactId,
              meta: d.run.artifact_meta[artifactId] || {},
              content: d.run.artifacts_content[artifactId] || ""
            };
          });
        }
      };
    }
    return {
      mode: "live",
      stats: function () { return api("/api/catalog"); },
      divisions: function () { return api("/api/divisions").then(function (d) { return d.divisions; }); },
      agents: function (division, query) {
        var url = "/api/agents";
        var parts = [];
        if (division) { parts.push("division=" + encodeURIComponent(division)); }
        if (query) { parts.push("q=" + encodeURIComponent(query)); }
        if (parts.length) { url += "?" + parts.join("&"); }
        return api(url).then(function (d) { return d.agents; });
      },
      runbooks: function () { return api("/api/runbooks").then(function (d) { return d.runbooks; }); },
      runbook: function (slug) { return api("/api/runbooks/" + slug); },
      runs: function () { return api("/api/runs").then(function (d) { return d.runs; }); },
      run: function (id) { return api("/api/runs/" + id); },
      start: function (runbook, project) {
        return fetch("/api/runs", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ runbook: runbook, project: project })
        }).then(function (response) {
          if (!response.ok) { throw new Error("The pipeline could not be started."); }
          return response.json();
        });
      },
      artifact: function (runId, artifactId) {
        return api("/api/runs/" + runId + "/artifacts/" + artifactId);
      }
    };
  }

  var store = createStore();

  /* ---------- rendering ---------- */

  function renderStats(stats) {
    var container = clear(el("stats"));
    var pairs = [
      ["specialists", stats.agents],
      ["divisions", stats.divisions],
      ["scenarios", stats.runbooks],
      ["phases", stats.playbooks]
    ];
    pairs.forEach(function (pair) {
      var stat = node("div", "stat");
      stat.appendChild(node("b", null, String(pair[1])));
      stat.appendChild(node("span", null, pair[0]));
      container.appendChild(stat);
    });
  }

  function loadAgents() {
    return store.agents(state.division === "all" ? null : state.division, state.query)
      .then(function (agents) {
        state.agents = agents;
        renderAgents(agents);
      })
      .catch(function () {
        renderRosterError();
      });
  }

  function renderDivisions() {
    var container = clear(el("division-chips"));
    var all = node("button", "chip" + (state.division === "all" ? " active" : ""), "All");
    all.setAttribute("type", "button");
    all.onclick = function () { state.division = "all"; renderDivisions(); updateUrlState(); loadAgents(); };
    container.appendChild(all);

    state.divisions.forEach(function (division) {
      var chip = node("button", "chip" + (state.division === division.key ? " active" : ""), division.label);
      chip.setAttribute("type", "button");
      var count = node("span", "count", String(division.agent_count));
      chip.appendChild(count);
      chip.onclick = function () { state.division = division.key; renderDivisions(); updateUrlState(); loadAgents(); };
      container.appendChild(chip);
    });
  }

  function renderAgents(agents) {
    var container = el("agent-list");
    clear(container);
    agents = agents || state.agents || [];
    announceRoster(agents.length);
    if (!agents.length) {
      var empty = node("div", "empty-state");
      empty.appendChild(node("strong", null, "No specialist matches"));
      empty.appendChild(node("p", null, "Clear the search or pick another division."));
      container.appendChild(empty);
      return;
    }
    agents.forEach(function (agent) {
      var card = node("div", "agent");
      card.style.borderLeftColor = agent.color;
      card.setAttribute("tabindex", "0");
      var title = node("h4", null, (agent.emoji || "") + "  " + agent.name);
      card.appendChild(title);
      card.appendChild(node("div", "slug", agent.slug + "  -  " + agent.division));
      card.appendChild(node("p", null, agent.description));
      if (agent.vibe) { card.appendChild(node("div", "vibe", agent.vibe)); }
      card.onclick = function () { openAgent(agent); };
      card.onkeydown = function (event) {
        if (event.key === "Enter" || event.key === " ") { event.preventDefault(); openAgent(agent); }
      };
      container.appendChild(card);
    });
  }

  function renderRunbooks() {
    var container = clear(el("runbook-list"));
    state.runbooks.forEach(function (runbook) {
      var card = node("div", "runbook" + (state.selected === runbook.slug ? " selected" : ""));
      card.setAttribute("tabindex", "0");
      card.appendChild(node("h4", null, runbook.title));
      card.appendChild(node("div", "meta", runbook.mode + "  -  " + runbook.duration + "  -  " + runbook.roster.length + " teams"));
      card.appendChild(node("p", null, runbook.summary));
      card.onclick = function () { selectRunbook(runbook.slug); };
      card.onkeydown = function (event) {
        if (event.key === "Enter" || event.key === " ") { event.preventDefault(); selectRunbook(runbook.slug); }
      };
      container.appendChild(card);
    });
  }

  function renderCrew(team) {
    var container = clear(el("crew-list"));
    var current = "";
    team.members.forEach(function (member) {
      if (member.group !== current) {
        current = member.group;
        var label = node("div", "muted", current + " (" + describeActivation(member.activation) + ")");
        label.style.marginTop = "6px";
        container.appendChild(label);
      }
      var row = node("div", "crew-row");
      row.appendChild(node("div", null, member.name));
      row.appendChild(node("div", "muted", member.division + "  -  " + member.slug));
      container.appendChild(row);
    });
  }

  function describeActivation(activation) {
    if (activation.kind === "phase") { return "from phase " + activation.from_phase; }
    if (activation.kind === "on-demand") { return "on demand"; }
    return "always";
  }

  function renderPlan(plan) {
    var container = clear(el("plan-list"));
    plan.forEach(function (entry) {
      var row = node("div", "plan-row");
      row.appendChild(node("div", null, "Phase " + entry.phase + "  -  " + entry.name));
      row.appendChild(node("div", "muted", "Gate: " + entry.gate));
      row.appendChild(node("div", "muted", entry.crew.length ? entry.crew.join(", ") : "no crew"));
      container.appendChild(row);
    });
  }

  function renderRun(run) {
    el("run-view").classList.remove("hidden");
    el("run-title").textContent = run.run_id;
    var status = el("run-status");
    status.textContent = run.status;
    status.className = "badge " + run.status;

    var summary = clear(el("run-summary"));
    var pairs = [
      ["status", run.status],
      ["phases", run.phases.length],
      ["artefacts", run.artifacts.length],
      ["handoffs", run.handoffs.length],
      ["crew", run.team.length]
    ];
    pairs.forEach(function (pair) {
      var stat = node("div", "stat");
      stat.appendChild(node("b", null, String(pair[1])));
      stat.appendChild(node("span", null, pair[0]));
      summary.appendChild(stat);
    });

    var timeline = clear(el("timeline"));
    run.phases.forEach(function (phase) {
      var box = node("div", "phase");
      var head = node("div", "phase-head");
      head.appendChild(node("strong", null, "Phase " + phase.phase + "  -  " + phase.name));
      head.appendChild(node("span", "badge " + phase.status, phase.status));
      box.appendChild(head);
      box.appendChild(node("div", "objective", phase.objective));
      box.appendChild(node("div", "muted", "Crew: " + (phase.members.join(", ") || "none")));

      phase.gates.forEach(function (gate) {
        box.appendChild(node("div", "muted", "Gate " + gate.gate_id + ", attempt " + gate.attempt + ": " + gate.status.toUpperCase()));
        var list = node("div", "criteria");
        gate.criteria.forEach(function (criterion) {
          var row = node("div", "criterion " + criterion.status);
          row.appendChild(node("b", null, criterion.status.toUpperCase()));
          row.appendChild(node("span", null, criterion.criterion_id + ": " + criterion.detail));
          list.appendChild(row);
        });
        box.appendChild(list);
      });
      timeline.appendChild(box);
    });

    var artefacts = clear(el("artifact-list"));
    var ids = Object.keys(run.artifact_meta || {}).sort();
    if (!ids.length) {
      artefacts.appendChild(node("div", "muted", "No artefacts were produced."));
    }
    ids.forEach(function (id) {
      var meta = run.artifact_meta[id];
      var row = node("div", "artifact-row");
      row.appendChild(node("div", null, meta.title || id));
      row.appendChild(node("div", "muted", id + "  -  " + meta.agent_name));
      row.onclick = function () { openArtifact(run.run_id, id); };
      artefacts.appendChild(row);
    });

    var handoffs = clear(el("handoff-list"));
    run.handoffs.forEach(function (handoff, index) {
      var row = node("div", "handoff-row");
      row.appendChild(node("div", null, handoff.from_agent + "  ->  " + handoff.to_agent));
      row.appendChild(node("div", "muted", "phase " + handoff.phase + "  -  " + handoff.task_reference));
      row.onclick = function () { openHandoff(handoff); };
      handoffs.appendChild(row);
    });
  }

  function renderHistory(runs) {
    var container = clear(el("run-history"));
    if (!runs.length) {
      var empty = node("div", "empty-state");
      empty.appendChild(node("strong", null, "No runs yet"));
      empty.appendChild(node("p", null, "Pick a scenario and run the pipeline to produce one."));
      container.appendChild(empty);
      return;
    }
    runs.forEach(function (run) {
      var row = node("div", "run-row");
      row.appendChild(node("div", null, run.project));
      row.appendChild(node("div", "muted", run.run_id));
      row.appendChild(node("div", "muted", run.status + "  -  " + run.phases.length + " phases  -  " + run.artifacts.length + " artefacts"));
      row.onclick = function () {
        store.run(run.run_id).then(function (full) { state.run = full; renderRun(full); }).catch(function () {
          toast("That run is no longer available.", "error");
        });
      };
      container.appendChild(row);
    });
  }

  function openAgent(agent) {
    var viewer = clear(el("viewer"));
    var meta = node("div", "viewer-meta");
    meta.appendChild(node("span", "pill", agent.slug));
    meta.appendChild(node("span", "pill", agent.division));
    meta.appendChild(node("span", "pill", agent.color));
    viewer.appendChild(meta);

    var prose = node("div", "prose");
    prose.appendChild(node("h2", null, agent.name));
    prose.appendChild(node("p", null, agent.description));
    if (agent.vibe) {
      var quote = node("blockquote");
      quote.appendChild(node("p", null, agent.vibe));
      prose.appendChild(quote);
    }
    if (agent.deliverables && agent.deliverables.length) {
      prose.appendChild(node("h4", null, "Deliverables"));
      var list = node("ul");
      agent.deliverables.forEach(function (item) { list.appendChild(node("li", null, item)); });
      prose.appendChild(list);
    }
    viewer.appendChild(prose);
    el("copy-artifact").classList.add("hidden");
    el("download-artifact").classList.add("hidden");
    focusViewer();
  }

  function openArtifact(runId, artifactId) {
    store.artifact(runId, artifactId).then(function (payload) {
      var viewer = clear(el("viewer"));
      var meta = node("div", "viewer-meta");
      meta.appendChild(node("span", "pill", artifactId));
      if (payload.meta && payload.meta.agent_name) { meta.appendChild(node("span", "pill", payload.meta.agent_name)); }
      if (payload.meta && payload.meta.division) { meta.appendChild(node("span", "pill", payload.meta.division)); }
      if (payload.meta && payload.meta.attempt) { meta.appendChild(node("span", "pill", "attempt " + payload.meta.attempt)); }
      viewer.appendChild(meta);

      var prose = node("div", "prose");
      prose.innerHTML = window.AgencyMarkdown.render(payload.content);
      viewer.appendChild(prose);
      viewer.scrollTop = 0;

      el("copy-artifact").classList.remove("hidden");
      el("download-artifact").classList.remove("hidden");
      el("copy-artifact").dataset.artifact = artifactId;
      el("copy-artifact").dataset.run = runId;
      el("download-artifact").dataset.artifact = artifactId;
      el("download-artifact").dataset.run = runId;
      focusViewer();
    }).catch(function (error) {
      showAlert(error.message || "The artefact could not be opened.");
      toast(error.message || "The artefact could not be opened.", "error");
    });
  }

  function openHandoff(handoff) {
    var viewer = clear(el("viewer"));
    var meta = node("div", "viewer-meta");
    meta.appendChild(node("span", "pill", "phase " + handoff.phase));
    meta.appendChild(node("span", "pill", handoff.task_reference));
    meta.appendChild(node("span", "pill", handoff.priority));
    viewer.appendChild(meta);

    var prose = node("div", "prose");
    prose.appendChild(node("h2", null, handoff.from_agent + " to " + handoff.to_agent));
    prose.appendChild(node("p", null, handoff.what_is_needed));

    prose.appendChild(node("h4", null, "Context"));
    var context = node("ul");
    context.appendChild(node("li", null, "Project: " + handoff.project));
    context.appendChild(node("li", null, handoff.current_state));
    if (handoff.relevant_files && handoff.relevant_files.length) {
      context.appendChild(node("li", null, "Upstream artefacts: " + handoff.relevant_files.length));
    }
    prose.appendChild(context);

    prose.appendChild(node("h4", null, "Acceptance criteria"));
    var criteria = node("ul");
    (handoff.acceptance_criteria || []).forEach(function (item) { criteria.appendChild(node("li", null, item)); });
    prose.appendChild(criteria);

    prose.appendChild(node("h4", null, "Quality expectations"));
    var quality = node("ul");
    (handoff.must_pass || []).forEach(function (item) { quality.appendChild(node("li", null, item)); });
    (handoff.evidence_required || []).forEach(function (item) { quality.appendChild(node("li", null, item)); });
    prose.appendChild(quality);

    viewer.appendChild(prose);
    el("copy-artifact").classList.add("hidden");
    el("download-artifact").classList.add("hidden");
    focusViewer();
  }

  /* ---------- run progress ---------- */

  function startRunProgress(button) {
    var host = el("run-progress");
    if (!host) { return; }
    window.clearInterval(Number(host.dataset.timer));
    host.textContent = "";
    var spinner = node("span", "spinner");
    spinner.setAttribute("aria-hidden", "true");
    host.appendChild(spinner);
    host.appendChild(node("span", null, "Running the pipeline"));
    var clock = node("span", "clock", "0.0s");
    host.appendChild(clock);
    host.classList.add("visible");
    var started = Date.now();
    host.dataset.timer = String(window.setInterval(function () {
      clock.textContent = ((Date.now() - started) / 1000).toFixed(1) + "s";
    }, 100));
    el("ops-panel").setAttribute("aria-busy", "true");
    if (button) { button.setAttribute("aria-busy", "true"); }
  }

  function stopRunProgress(button) {
    var host = el("run-progress");
    if (host) {
      window.clearInterval(Number(host.dataset.timer));
      host.textContent = "";
      host.classList.remove("visible");
    }
    el("ops-panel").setAttribute("aria-busy", "false");
    if (button) { button.setAttribute("aria-busy", "false"); }
  }

  /* ---------- actions ---------- */

  function selectRunbook(slug) {
    state.selected = slug;
    renderRunbooks();
    store.runbook(slug).then(function (payload) {
      el("team-view").classList.remove("hidden");
      el("team-title").textContent = "Crew for " + payload.title;
      renderCrew(payload.team);
      renderPlan(payload.plan);
    }).catch(function (error) {
      toast(error.message || "That scenario could not be loaded.", "error");
    });
  }

  function runPipeline() {
    if (!state.selected || state.busy) { return; }
    state.busy = true;
    var button = el("run-button");
    button.disabled = true;
    var label = button.querySelector(".btn-label");
    var original = label.textContent;
    label.textContent = "Running...";
    el("run-status").className = "badge running";

    var project = el("project-name").value.trim() || "Agency Runtime Demonstration";
    startRunProgress(button);

    store.start(state.selected, project).then(function (run) {
      state.run = run;
      renderRun(run);
      toast("Pipeline finished: " + run.status, run.status === "completed" ? "success" : "error");
      if (run.status !== "completed") {
        showAlert("The pipeline finished with the status " + run.status + ". Open the phase log for the gate that stopped it.");
      }
      return store.runs();
    }).then(function (runs) {
      renderHistory(runs);
    }).catch(function (error) {
      showAlert(error.message || "The pipeline could not be completed.");
      toast(error.message || "The pipeline could not be completed.", "error");
    }).then(function () {
      state.busy = false;
      button.disabled = false;
      label.textContent = original;
      stopRunProgress(button);
    });
  }

  function refreshRuns() {
    store.runs().then(renderHistory).catch(function () {
      renderHistory([]);
    });
  }

  function copyArtifact() {
    var button = el("copy-artifact");
    if (button.classList.contains("hidden")) { return; }
    store.artifact(button.dataset.run, button.dataset.artifact).then(function (payload) {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        return navigator.clipboard.writeText(payload.content).then(function () {
          toast("Artefact copied to the clipboard.", "success");
        });
      }
      toast("Copying is not available in this browser.", "error");
    }).catch(function () {
      toast("The artefact could not be copied.", "error");
    });
  }

  function downloadArtifact() {
    var button = el("download-artifact");
    if (button.classList.contains("hidden")) { return; }
    store.artifact(button.dataset.run, button.dataset.artifact).then(function (payload) {
      var blob = new Blob([payload.content], { type: "text/markdown;charset=utf-8" });
      var url = URL.createObjectURL(blob);
      var anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = payload.id + ".md";
      document.body.appendChild(anchor);
      anchor.click();
      document.body.removeChild(anchor);
      URL.revokeObjectURL(url);
      toast("Download started.", "success");
    });
  }

  function showTab(name) {
    state.tab = name;
    var tabs = document.querySelectorAll(".tab");
    for (var index = 0; index < tabs.length; index += 1) {
      var active = tabs[index].dataset.tab === name;
      tabs[index].classList.toggle("active", active);
      tabs[index].setAttribute("aria-selected", active ? "true" : "false");
    }
    el("crew-list").classList.toggle("hidden", name !== "crew");
    el("plan-list").classList.toggle("hidden", name !== "plan");
  }

  /* ---------- boot ---------- */

  function boot() {
    readUrlState();
    skeleton(el("agent-list"), 4);
    skeleton(el("runbook-list"), 2);

    if (MODE === "static") {
      var gallery = el("gallery-link");
      if (gallery) { gallery.hidden = false; }
    }

    store.stats().then(function (stats) {
      renderStats(stats);
    }).catch(function () {
      toast("The catalogue could not be loaded.", "error");
    });

    store.divisions().then(function (divisions) {
      state.divisions = divisions;
      renderDivisions();
    }).catch(function () { });

    loadAgents();

    store.runbooks().then(function (runbooks) {
      state.runbooks = runbooks;
      renderRunbooks();
    }).catch(function () {
      toast("The scenarios could not be loaded.", "error");
    });

    refreshRuns();

    var search = el("agent-search");
    var timer = null;
    search.value = state.query;
    search.oninput = function (event) {
      state.query = event.target.value;
      window.clearTimeout(timer);
      timer = window.setTimeout(function () {
        updateUrlState();
        loadAgents();
      }, 140);
    };

    el("run-button").onclick = runPipeline;
    el("copy-link").onclick = copyCurrentLink;
    el("shortcuts-open").onclick = openShortcuts;
    el("shortcuts-dialog").addEventListener("close", closeShortcuts);
    el("refresh-runs").onclick = refreshRuns;
    el("copy-artifact").onclick = copyArtifact;
    el("download-artifact").onclick = downloadArtifact;
    el("viewer-close").onclick = function () {
      var viewer = clear(el("viewer"));
      var empty = node("div", "empty-state");
      empty.appendChild(node("strong", null, "Nothing open"));
      empty.appendChild(node("p", null, "Pick an artefact, a handoff or a specialist to inspect it here."));
      viewer.appendChild(empty);
      el("copy-artifact").classList.add("hidden");
      el("download-artifact").classList.add("hidden");
    };

    var tabs = document.querySelectorAll(".tab");
    for (var index = 0; index < tabs.length; index += 1) {
      tabs[index].onclick = function (event) { showTab(event.target.dataset.tab); };
    }

    var nav = document.querySelectorAll(".topnav-link");
    for (var navIndex = 0; navIndex < nav.length; navIndex += 1) {
      nav[navIndex].onclick = function (event) {
        var target = el(event.target.dataset.target);
        if (target) { target.scrollIntoView({ behavior: "smooth", block: "start" }); }
      };
    }

    document.addEventListener("keydown", function (event) {
      var node = event.target;
      var typing = node && (node.tagName === "INPUT" || node.tagName === "TEXTAREA" || node.isContentEditable);
      if (event.key === "/" && document.activeElement !== search && !typing) {
        event.preventDefault();
        search.focus();
        return;
      }
      if (event.key === "?" && !typing) {
        event.preventDefault();
        openShortcuts();
        return;
      }
      if (event.key === "Escape") {
        closeShortcuts();
        el("viewer-close").click();
        return;
      }
      if (!typing && (event.key === "c" || event.key === "C")) {
        copyArtifact();
        return;
      }
      if (!typing && (event.key === "d" || event.key === "D")) {
        downloadArtifact();
      }
    });
  }

  document.addEventListener("DOMContentLoaded", boot);
})();

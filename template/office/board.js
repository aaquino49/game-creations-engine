// Board interactions run against the last complete snapshot. Typing never issues requests.
function createTaskBoard(redraw) {
  const el = id => document.getElementById(id);
  const fields = ["boardSearch", "boardFilter", "boardStatus", "boardType", "boardOwner", "boardSort"];
  const views = el("boardViews"), form = el("nameView");
  const chips = [...el("boardFocus").querySelectorAll("button")];
  let focus = "", saved = [], storageKey, snapshot, progressKey;
  const toggle = el("expandFilters"), watch = el("watchTask");
  let watched = new Set(), watchKey;
  toggle.onclick = () => toggle.setAttribute("aria-expanded", toggle.getAttribute("aria-expanded") !== "true");

  function updateWatch() {
    watch.disabled = !watchKey;
    const active = watched.has(drawerTask);
    watch.setAttribute("aria-pressed", active);
    watch.textContent = active ? "★ Watching" : "☆ Watch task";
  }
  function selectProject(project) {
    const key = "office.watch.v1." + project;
    if (watchKey === key) return;
    watchKey = key;
    try { watched = new Set(JSON.parse(localStorage.getItem(key))); }
    catch { watched = new Set(); }
    updateWatch();
  }
  watch.onclick = () => {
    if (!drawerTask || !watchKey) return;
    const next = new Set(watched);
    if (next.has(drawerTask)) next.delete(drawerTask);
    else next.add(drawerTask);
    try { localStorage.setItem(watchKey, JSON.stringify([...next])); }
    catch { return toast("Browser storage unavailable. Watchlist unchanged."); }
    watched = next;
    updateWatch();
    redraw();
  };

  function listViews(name = "") {
    views.replaceChildren(new Option("Saved views", ""), ...saved.map(v => new Option(v.name, v.name)));
    views.value = name;
    el("deleteBoard").hidden = !name;
  }
  function persist(next, name) {
    try {
      localStorage.setItem(storageKey, JSON.stringify(next));
    } catch {
      toast("Browser storage unavailable. Your views were not changed.");
      return false;
    }
    saved = next;
    listViews(name);
    return true;
  }
  function restore(view = {}) {
    for (const id of fields) {
      el(id).value = view[id] || "";
      if (el(id).selectedIndex === -1) el(id).selectedIndex = 0;
    }
    focus = view.focus || "";
    form.hidden = true;
    views.value = view.name || "";
    el("deleteBoard").hidden = !view.name;
    redraw();
  }
  function changed() {
    views.value = "";
    el("deleteBoard").hidden = true;
    redraw();
  }
  for (const id of fields) el(id).addEventListener(id === "boardSearch" ? "input" : "change", changed);
  for (const chip of chips) chip.onclick = () => {
    focus = chip.dataset.focus;
    el("boardStatus").value = "";
    changed();
  };
  el("resetBoard").onclick = () => restore();
  views.onchange = () => restore(saved.find(v => v.name === views.value));
  el("saveBoard").onclick = () => {
    form.hidden = false;
    el("viewName").value = "";
    el("viewName").focus();
  };
  el("cancelView").onclick = () => { form.hidden = true; el("saveBoard").focus(); };
  form.onsubmit = e => {
    e.preventDefault();
    const name = el("viewName").value.trim();
    if (!name || saved.some(v => v.name === name)) return toast("Enter a unique view name.");
    const view = {name, focus};
    for (const id of fields) view[id] = el(id).value;
    if (persist([...saved, view], name)) { form.hidden = true; views.focus(); }
  };
  el("deleteBoard").onclick = () => {
    if (persist(saved.filter(v => v.name !== views.value), "")) views.focus();
  };
  el("downloadReport").onclick = () => {
    if (!snapshot?.markdown) return;
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([snapshot.markdown], {type:"text/markdown;charset=utf-8"}));
    a.download = "project-report-" + new Date().toISOString().slice(0,10) + ".md";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  };

  function options(id, values) {
    const select = el(id), before = select.value;
    const choices = [...new Set(values.filter(Boolean))].sort((a,b) => a.localeCompare(b,undefined,{numeric:true}));
    const key = JSON.stringify(choices);
    if (select.dataset.key === key) return;
    select.dataset.key = key;
    select.replaceChildren(new Option("All", ""), ...choices.map(x => new Option(x,x)));
    if (choices.includes(before)) select.value = before;
  }
  function update(board, project) {
    snapshot = board;
    const key = "office.views.v1." + project;
    if (storageKey !== key) {
      storageKey = key;
      try {
        const data = JSON.parse(localStorage.getItem(key));
        saved = Array.isArray(data) ? data.filter(v => typeof v?.name === "string") : [];
      } catch { saved = []; }
      listViews();
    }
    const {tasks, report} = board;
    options("boardFilter", board.milestones || []);
    options("boardOwner", tasks.map(t => t.owner));
    options("boardType", tasks.map(t => t.type));
    el("downloadReport").disabled = !board.markdown;
    const issues = el("boardIssues");
    const signature = JSON.stringify([report?.milestones,report?.missing,report?.cycle]);
    if (signature === progressKey) return;
    progressKey = signature;
    issues.replaceChildren();
    el("boardProgress").replaceChildren();
    if (!report) {
      issues.textContent = "Report unavailable. Check task IDs and dependency data.";
      return;
    }
    for (const m of report.milestones) {
      if (!m.id) continue;
      const btn = document.createElement("button"), label = document.createElement("strong");
      const meter = document.createElement("progress");
      label.textContent = m.id;
      meter.value = m.done;
      meter.max = m.total || 1;
      meter.setAttribute("aria-label", m.id + " progress");
      btn.dataset.ms = m.id;
      btn.append(label, m.done + "/" + m.total + " done", meter);
      if (m.blocked) {
        const warn = document.createElement("span");
        warn.textContent = m.blocked + " blocked";
        btn.append(warn);
      }
      btn.onclick = () => {
        const select = el("boardFilter");
        select.value = select.value === m.id ? "" : m.id;
        changed();
      };
      el("boardProgress").append(btn);
    }
    function issue(id, message) {
      const button = document.createElement("button");
      button.textContent = message;
      button.onclick = () => openDrawer(id);
      issues.append(button);
    }
    if (report.cycle.length) issue(report.cycle[0], "Dependency loop · " + report.cycle.join(" → "));
    for (const [tid, missing] of Object.entries(report.missing))
      issue(tid, tid + " needs missing " + missing.join(", "));
  }
  function results() {
    const {tasks, report} = snapshot;
    const [query, ms, status, type, owner, sort] = fields.map(id => el(id).value);
    const words = query.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const filters = [ms,status,type,owner,sort].filter(Boolean).length;
    toggle.textContent = filters ? "Filters (" + filters + ")" : "Filters";
    for (const btn of el("boardProgress").children) btn.setAttribute("aria-pressed", btn.dataset.ms === ms);
    for (const chip of chips) chip.setAttribute("aria-pressed", chip.dataset.focus === focus);
    const subset = focus === "waiting" ? Object.keys(report?.waiting || {}) : report?.[focus];
    const ids = Array.isArray(subset) ? new Set(subset) : null;
    const rows = tasks.filter(t => {
      if ((ms && t.milestone !== ms) || (status && t.status !== status) ||
          (type && t.type !== type) || (owner && t.owner !== owner)) return false;
      if (focus === "retry" && !(t.attempts > 1)) return false;
      if (focus === "watch" && !watched.has(t.id)) return false;
      if (ids && !ids.has(t.id)) return false;
      const text = [t.id,t.title,t.owner,t.type,t.milestone,...(t.depends_on || [])].join(" ").toLowerCase();
      return words.every(word => text.includes(word));
    });
    const impact = t => report?.followers[t.id]?.length || 0;
    const compare = (a,b) => a.id.localeCompare(b.id,undefined,{numeric:true});
    rows.sort((a,b) => {
      if (sort === "id") return compare(a,b);
      const diff = sort === "attempts" ? b.attempts-a.attempts : sort === "impact" ? impact(b)-impact(a) : 0;
      return diff || a.priority-b.priority || compare(a,b);
    });
    el("boardCount").textContent = rows.length ? rows.length + " of " + tasks.length + " tasks" :
      focus === "watch" && !watched.size ? "Open a task and choose ☆ Watch task to follow it here." : "No tasks match these filters.";
    return {rows, compact:!!(status || focus || words.length || owner || ms || type || sort), report};
  }
  return {update, results, restore, selectProject, updateWatch, watching:id => watched.has(id)};
}

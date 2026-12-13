// Compute expensive build hashes on explicit review, never on the Office polling loop.
const releasePanel = (() => {
  const get = id => document.getElementById(id);
  const selected = get("reviewBuild"), compare = get("compareBuild");
  const state = get("releaseState"), list = get("releaseChecks"), pair = get("buildPair");
  let version = 0, records = [];
  const add = (parent, tag, value) => {
    const node = document.createElement(tag);
    if (value !== undefined) node.textContent = value;
    parent.append(node);
    return node;
  };
  function compareRecords() {
    pair.replaceChildren();
    for (const id of [selected.value, compare.value]) {
      const b = records.find(record => record.id === id);
      if (!b) continue;
      const card = add(pair,"article");
      add(card,"strong",b.name);
      add(card,"p",b.platform + " · " + (b.bytes/1048576).toFixed(2) + " MB · " + new Date(b.at).toLocaleString());
      add(card,"p","Build " + b.id + " · Git " + (b.revision.slice(0,10) || "unknown"));
      add(card,"code","gce play --build " + b.id);
      if (!b.tests.length) add(card,"p","No recorded playtests");
      for (const t of b.tests) {
        const line = add(card,"p");
        add(line,"strong",t.result).className = "proof " + t.result;
        line.append(t.scenario + " · " + new Date(t.at).toLocaleString() + " · " + t.note);
        if (t.task) add(card,"button",t.task + " · " + t.criterion).onclick = () => openDrawer(t.task,"accept");
      }
    }
  }
  async function refresh(id = "") {
    const token = ++version, previous = compare.value;
    state.className = "";
    state.textContent = "Checking project and build files…";
    list.replaceChildren();
    pair.replaceChildren();
    get("buildPickers").hidden = true;
    try {
      const params = new URLSearchParams(sceneQuery());
      if (id) params.set("build",id);
      const r = await fetch("api/release?" + params, {cache:"no-store"});
      if (!r.ok) throw new Error();
      const data = await r.json();
      if (version !== token) return;
      records = data.builds;
      const option = b => new Option(b.name + " · " + b.id,b.id);
      selected.replaceChildren(...records.map(option));
      selected.value = data.selected || "";
      const others = records.filter(b => b.id !== data.selected);
      compare.replaceChildren(new Option("None",""), ...others.map(option));
      if (others.some(b => b.id === previous)) compare.value = previous;
      get("buildPickers").hidden = !records.length;
      compareRecords();
      for (const item of data.checks) {
        const row = add(list,"article");
        add(row,"span",item.ok ? "✓ Pass" : "Review").className = "proof " + (item.ok ? "pass" : "fail");
        add(row,"strong",item.label);
        add(row,"p",item.detail);
        for (const id of item.tasks) add(row,"button",id).onclick = () => openDrawer(id,
          ["Acceptance evidence","Automated checks"].includes(item.label) ? "accept" : "brief");
      }
      const count = data.checks.filter(item => !item.ok).length;
      state.className = data.ready ? "ready" : "";
      state.textContent = (data.ready ? "All recorded checks passed" : count + " checks need review") +
        " · Checked at " + new Date().toLocaleTimeString();
    } catch {
      if (token !== version) return;
      list.replaceChildren();
      pair.replaceChildren();
      state.textContent = "Review unavailable. Check the board and build history, then try again.";
    }
  }
  selected.onchange = () => refresh(selected.value);
  compare.onchange = compareRecords;
  get("refreshRelease").onclick = () => refresh(selected.value);
  return {refresh};
})();

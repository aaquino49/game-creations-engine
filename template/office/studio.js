// All environments consume the management dashboard's state and task drawer.
const studio = (() => {
  const el = id => document.getElementById(id);
  const picker = el("environment"), selector = el("inspectAgent");
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  let world, adapter, robots, pixels, habitats, loading, selected, state, mapped, visible = false;
  function remember(key, value) {
    try { localStorage.setItem(key, value); } catch {}
  }
  function appearance(light) {
    document.documentElement.dataset.theme = light ? "light" : "dark";
    const button = el("appearance");
    button.textContent = light ? "☾" : "☀";
    button.title = light ? "Use dark colors" : "Use light colors";
    button.setAttribute("aria-label", button.title);
  }
  let light = false;
  try {
    light = localStorage.getItem("studioColors") === "light";
    const saved = localStorage.getItem("studioEnvironment");
    if ([...picker.options].some(o => o.value === saved)) picker.value = saved;
  } catch {}
  appearance(light);
  el("appearance").onclick = () => {
    light = !light;
    appearance(light);
    remember("studioColors", light ? "light" : "dark");
  };
  function classic() { return picker.value === "classic" || !world; }
  function fallback() {
    world?.destroy();
    world = null;
    picker.value = "classic";
    display();
    el("hint").textContent = "The selected environment could not load. Showing Classic office.";
  }
  function updateWorld() {
    if (!visible || !mapped) return;
    const {agents, milestone} = mapped;
    const current = agents.find(a => a.id === selected) ||
      agents.find(a => state.jobs.some(j => j.agent === a.id && j.task)) || agents[0];
    selected = current?.id;
    if (selector.options.length !== agents.length || agents.some((a, i) =>
        selector.options[i].value !== a.id || selector.options[i].text !== a.name)) {
      selector.replaceChildren(...agents.map(a => new Option(a.name, a.id)));
    }
    selector.value = selected || "";
    el("inspector").hidden = !current;
    if (current) {
      el("inspectPortrait").hidden = !portrait(el("inspectPortrait"), agents.indexOf(current));
      const task = state.jobs.find(j => j.agent === selected && j.task);
      el("assignment").textContent = current.task;
      el("agentDetail").textContent = [current.detail, current.role].filter(Boolean).join(" · ");
      el("inspectTask").hidden = !task;
      el("inspectTask").onclick = task ? () => openDrawer(task.task) : null;
    }
    if (classic()) {
      el("hint").textContent = "Select a worker to inspect them. Select their name to open the current task.";
      return;
    }
    world.setMilestone(milestone, milestone?.agentIds?.length || 0);
    world.setAgents(agents.slice(0, 12), selected);
    el("hint").textContent = (agents.length > 12 ? "Showing the first 12 agents. " : "") +
      "Select a desk to inspect an agent or the whiteboard to open the board.";
  }
  function inspect(id) {
    selected = id;
    if (classic()) greetClassic(id);
    updateWorld();
  }
  function portrait(canvas,index) {
    if (!mapped?.agents[index]) return false;
    const art = picker.value === "robots" ? robots : habitats[picker.value];
    if (art) {
      art.drawPortrait(canvas,mapped.agents[index],index);
      canvas.className = "botPortrait";
    } else if (classic() || picker.value === "siege") {
      pixels.drawPortrait(canvas,mapped.agents[index],index,picker.value === "siege");
      canvas.className = "pixelPortrait";
    } else return false;
    return true;
  }
  selector.onchange = () => inspect(selector.value);
  function display() {
    el("floor").hidden = !visible;
    if (visible && !world && !loading) {
      loading = Promise.all([import("./themes/scene.js"), import("./themes/live.js"), import("./themes/robots.js"), import("./themes/pixel-crew.js"), import("./themes/habitats.js")])
        .then(([{WorldScene}, live, botArt, pixelArt, {newOffices}]) => {
          habitats = newOffices;
          adapter = live;
          robots = botArt;
          pixels = pixelArt;
          if (state) mapped = adapter.mapState(state);
          world = new WorldScene(el("world"), {
            reducedMotion: motion.matches, onSelect: inspect, onWhiteboard: () => setView("board"),
            onError: () => queueMicrotask(fallback)
          });
          display();
        }).catch(fallback).finally(() => { loading = null; });
    }
    const original = classic();
    if (state) {
      el("team").querySelectorAll("canvas").forEach((av,i) => {
        if (!portrait(av,i) && av.className && state.agents[i]) {
          av.className = "";
          paintClassicPortrait(av,state.agents[i].id,i);
        }
      });
    }
    el("stage").classList.toggle("themed", !original);
    el("office").hidden = el("overlay").hidden = !original;
    el("world").hidden = original;
    el("inspector").hidden = !mapped?.agents.length;
    if (original && state) el("hint").textContent = state.demo ?
      "Simulated activity. Select a desk or worker to see details." : "Select a worker or lane to inspect its activity.";
    if (world) {
      world.setPaused(original || !visible);
      if (!original && visible) {
        world.setTheme(picker.value === "siege" ? "robots" : picker.value);
        world.setMode(picker.value === "siege");
      }
    }
    updateWorld();
    if (visible) fit();
  }
  picker.onchange = () => { remember("studioEnvironment", picker.value); display(); };
  motion.addEventListener("change", () => world?.setReducedMotion(motion.matches));
  window.addEventListener("resize", () => { if (visible && !classic()) world.refresh(); });
  return {
    classic,
    portrait,
    inspect,
    get selected() { return selected; },
    get pixelArt() { return pixels; },
    show(on) { visible = on; display(); },
    update(st) {
      state = st;
      if (adapter) mapped = adapter.mapState(st);
      const c = st.counts || {};
      for (const [id, key] of Object.entries({Done:"done", Active:"in_progress", Ready:"ready", Backlog:"backlog", Blocked:"blocked"}))
        el("total" + id).textContent = c[key] ?? 0;
      updateWorld();
    }
  };
})();

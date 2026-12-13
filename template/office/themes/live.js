function prettyPosition(id) {
  if (id === 'quarterback') return 'Quarterback';
  if (id === 'qa_lead') return 'QA lead';
  const coder = /^coder_(\d+)$/.exec(id || '');
  if (coder) return `Coder ${coder[1]}`;
  const parts = String(id || '').split('_').filter(Boolean);
  if (!parts.length) return String(id || '');
  return parts.map(part => {
    if (part.toLowerCase() === 'qa') return 'QA';
    if (/^\d+$/.test(part)) return part;
    const low = part.toLowerCase();
    return low.charAt(0).toUpperCase() + low.slice(1);
  }).join(' ');
}

function stepToStatus(step) {
  if (step === 'plan') return 'planning';
  if (step === 'work') return 'coding';
  if (step === 'qa') return 'testing';
  if (step === 'review') return 'reviewing';
  if (step === 'fix') return 'coding';
  return 'coding';
}

function cap(word) {
  const s = String(word || '');
  return s ? s.charAt(0).toUpperCase() + s.slice(1).toLowerCase() : s;
}

function detailFor(job) {
  const step = job.step || '';
  const station = job.station || '';
  if (station === 'plan' && step === 'plan') return 'Planning';
  if (step === 'fix' || station === 'boss') return 'Fixing a stall';
  if (station.startsWith('lane:')) {
    const lane = station.slice('lane:'.length);
    return `${cap(step)} step · lane ${lane}`;
  }
  if (station === 'plan') return cap(step) || 'Planning';
  return cap(step) ? `${cap(step)} step` : '';
}

export function mapState(api) {
  const jobs = Array.isArray(api.jobs) ? api.jobs : [];
  const lanes = Array.isArray(api.lanes) ? api.lanes : [];
  const events = Array.isArray(api.events) ? api.events : [];
  const milestones = Array.isArray(api.milestones) ? api.milestones : [];
  const agentsIn = Array.isArray(api.agents) ? api.agents : [];

  function laneOf(station){
    if(typeof station!=='string') return '';
    const m=/^lane:(.+)$/.exec(station);
    return m?m[1]:'';
  }
  const agents = agentsIn.map(entry => {
    const id = entry.id;
    // Configs without labels report the bare id; show the readable position instead.
    const label = entry.label && entry.label !== id ? entry.label : prettyPosition(id);
    const model = entry.model || '';
    const role = prettyPosition(id) + (model ? ` · ${model}` : '');
    // A planner can also be reviewing a lane. Prefer the assignment that opens in the drawer.
    const job = jobs.find(j => j && j.agent === id && j.task) || jobs.find(j => j && j.agent === id);
    if (job) {
      const status = stepToStatus(job.step);
      const task = job.task ? `${job.task} ${job.title || ''}`.trim() : (job.title || '');
      const detail = detailFor(job);
      const jobTask = job.task || '';
      const jobLane = laneOf(job.station);
      const seen = new Set();
      const logs = events
        .filter(e => {
          if(!e || typeof e.text !== 'string') return false;
          if(e.text.includes(id) || e.text.includes(label)) return true;
          if(jobTask && e.task === jobTask) return true;
          if(jobLane && e.lane === jobLane) return true;
          return false;
        })
        .filter(e => {
          const key=`${e.t} ${e.text}`;
          if(seen.has(key)) return false;
          seen.add(key);
          return true;
        })
        .slice(-20)
        .map(e => `${e.t} ${e.text}`);
      return { id, name: label, role, status, task: task || 'No task assigned', detail, logs };
    }
    const seenIdle = new Set();
    const logs = events
      .filter(e => e && typeof e.text === 'string' && (e.text.includes(id) || e.text.includes(label)))
      .filter(e => {
        const key=`${e.t} ${e.text}`;
        if(seenIdle.has(key)) return false;
        seenIdle.add(key);
        return true;
      })
      .slice(-20)
      .map(e => `${e.t} ${e.text}`);
    if (entry.benched) {
      return { id, name: label, role, status: 'break', task: 'Waiting for work', detail: 'Benched', logs };
    }
    const limit = entry.limit || {};
    if (limit.state === 'limited') {
      return { id, name: label, role, status: 'break', task: 'Waiting for work', detail: `Usage limit until ${limit.until || ''}`.trim(), logs };
    }
    if (limit.state === 'down') {
      return { id, name: label, role, status: 'error', task: 'Waiting for work', detail: 'Provider down', logs };
    }
    if (limit.state === 'gone') {
      return { id, name: label, role, status: 'error', task: 'Waiting for work', detail: 'Model gone', logs };
    }
    if (api.complete) {
      return { id, name: label, role, status: 'completed', task: 'Waiting for work', detail: 'Project complete', logs };
    }
    return { id, name: label, role, status: 'idle', available: true, task: 'Waiting for work', detail: '', logs };
  });

  let milestone = null;
  if (milestones.length) {
    const current = milestones.find(m => (m.done || 0) < (m.total || 0)) || milestones[milestones.length - 1];
    if (current) {
      const done = current.done || 0;
      const total = current.total || 0;
      const blocked = current.blocked || 0;
      const active = current.active || 0;
      const title = current.title ? `${current.id} · ${current.title}` : current.id;
      let description = `${done} of ${total} tasks done`;
      if (blocked > 0) description += `, ${blocked} blocked`;
      let status = 'planned';
      if (done === total) status = 'completed';
      else if (blocked > 0 && active === 0) status = 'blocked';
      else if (active > 0) status = 'in-progress';
      const progress = total > 0 ? Math.round((100 * done) / total) : 0;
      let agentIds;
      const lanesHaveMilestone = lanes.some(l => l && typeof l.milestone !== 'undefined' && l.milestone);
      if (!lanesHaveMilestone) {
        const withJob = new Set(jobs.map(j => j && j.agent).filter(Boolean));
        agentIds = agents.filter(a => withJob.has(a.id)).map(a => a.id);
      } else {
        const taskToMilestone = new Map();
        for (const lane of lanes) {
          if (lane && lane.task) taskToMilestone.set(lane.task, lane.milestone);
        }
        agentIds = jobs.filter(j => j && taskToMilestone.get(j.task) === current.id).map(j => j.agent);
      }
      milestone = { id: current.id, title, description, status, progress, agentIds };
    }
  }

  return { agents, milestone };
}

function taskOf(agent) {
  if (!agent) return null;
  const text = `${agent.task || ''} ${agent.id || ''}`;
  const m = /T-\d+/.exec(String(agent.task || ''));
  return m ? m[0] : null;
}

export function startLive(target, { fetchImpl = fetch, intervalMs = 3000, onSource } = {}) {
  let stopped = false;
  let connected = false;
  let subscribed = null;
  let latestAgents = [];
  let timer = null;

  function apiUrl() {
    try {
      const search = (typeof window !== 'undefined' && window.location && typeof window.location.search === 'string') ? window.location.search : '';
      if (!search) return '/api/state';
      const params = new URLSearchParams(search);
      const scene = params.get('scene');
      if (scene) return `/api/state?scene=${encodeURIComponent(scene)}`;
    } catch {}
    return '/api/state';
  }

  function command({ type, agentId } = {}) {
    const agent = latestAgents.find(a => a.id === agentId);
    const task = taskOf(agent);
    const url = task ? `/?task=${task}` : '/';
    try {
      if (typeof window !== 'undefined' && window.location) {
        window.location.href = url;
      }
    } catch {}
  }

  function doConnect(snapshot, milestone) {
    const connection = {
      snapshot,
      milestone,
      subscribe(fn) {
        subscribed = fn;
        return () => { if (subscribed === fn) subscribed = null; };
      },
      command,
    };
    target.connect(connection);
    connected = true;
  }

  async function poll() {
    if (stopped) return;
    try {
      const res = await fetchImpl(apiUrl());
      if (!res || res.ok === false) throw new Error('bad response');
      const api = await res.json();
      const { agents, milestone } = mapState(api || {});
      latestAgents = agents;
      if (!connected || !subscribed) {
      try {
        doConnect(agents, milestone);
      } catch {
        return;
      }
      try {
        onSource?.(api && api.demo ? 'demo-server' : 'live', api && typeof api.game === 'string' ? api.game : '');
      } catch {}
        return;
      }
      try {
        subscribed({ type: 'snapshot', agents, milestone });
      } catch {}
    } catch {
      if (!connected) return;
      if (subscribed) {
        try {
          subscribed({ type: 'disconnected' });
        } catch {}
      }
      connected = false;
      subscribed = null;
    }
  }

  poll();
  timer = setInterval(poll, intervalMs);
  if (timer && typeof timer.unref === 'function') {
    try { timer.unref(); } catch {}
  }
  return function stop() {
    stopped = true;
    if (timer) clearInterval(timer);
    timer = null;
  };
}

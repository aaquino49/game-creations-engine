export const STATUSES = ['planning', 'coding', 'reviewing', 'testing', 'building', 'waiting', 'idle', 'break', 'completed', 'error', 'blocked', 'disconnected', 'unknown'];
export const ACTIVE = new Set(['planning', 'coding', 'reviewing', 'testing', 'building']);

export function behaviorFor(agent) {
  if (ACTIVE.has(agent.status)) return 'working';
  if (['waiting', 'error', 'blocked', 'disconnected', 'unknown'].includes(agent.status)) return 'attention';
  if (agent.status === 'break' || (agent.available === true && ['idle', 'completed'].includes(agent.status))) return 'defending';
  return 'station';
}

function normalize(raw, previous) {
  if (!raw || typeof raw.id !== 'string' || !raw.id.trim()) throw new TypeError('Each agent needs a nonempty string id.');
  const value = { ...previous, ...raw };
  return {
    id: raw.id,
    name: String(value.name || raw.id),
    role: String(value.role || 'Development agent'),
    milestoneId: typeof value.milestoneId==='string'?value.milestoneId:null,
    status: STATUSES.includes(value.status) ? value.status : 'unknown',
    available: value.available === true,
    task: String(value.task || 'No task assigned'),
    detail: String(value.detail || ''),
    progress: Number.isFinite(value.progress) ? Math.max(0, Math.min(100, value.progress)) : null,
    version: Number.isFinite(value.version) ? value.version : null,
    logs: Array.isArray(value.logs) ? value.logs.slice(-100).map(String) : [],
  };
}

export function normalizeMilestone(raw){
  if(raw===null)return null;
  if(!raw||typeof raw.id!=='string'||!raw.id.trim()||typeof raw.title!=='string'||!raw.title.trim())throw new TypeError('Milestone needs a nonempty id and title.');
  return {id:raw.id,title:raw.title,description:String(raw.description||''),status:['planned','in-progress','blocked','completed'].includes(raw.status)?raw.status:'in-progress',progress:Number.isFinite(raw.progress)?Math.max(0,Math.min(100,raw.progress)):null,agentIds:Array.isArray(raw.agentIds)?[...new Set(raw.agentIds.filter(id=>typeof id==='string'))]:[]};
}
export function milestoneAgents({agents,milestone}){
  return milestone?agents.filter(a=>a.milestoneId===milestone.id||milestone.agentIds.includes(a.id)):[];
}
export function createEngineStore(initial = [], initialMilestone = null) {
  let agents = [], selectedId = null, milestone=normalizeMilestone(initialMilestone);
  const listeners = new Set();
  function emit() { for (const listener of listeners) listener(getState()); }
  function getState() { return { agents: agents.map(a => ({ ...a, logs: [...a.logs] })), selectedId, milestone:milestone?{...milestone,agentIds:[...milestone.agentIds]}:null }; }
  function replaceSnapshot(snapshot, nextMilestone=milestone) {
    if (!Array.isArray(snapshot)) throw new TypeError('Snapshot must be an array of agents.');
    const next = snapshot.map(raw => normalize(raw));
    if (new Set(next.map(a => a.id)).size !== next.length) throw new TypeError('Agent ids must be unique.');
    const normalizedMilestone=normalizeMilestone(nextMilestone);
    agents = next;milestone=normalizedMilestone;
    if (!agents.some(a => a.id === selectedId)) selectedId = agents[0]?.id ?? null;
    emit();
  }
  function updateAgent(raw) {
    const previous = agents.find(a => a.id === raw?.id);
    if (previous?.version !== null && previous?.version !== undefined && Number.isFinite(raw.version) && raw.version <= previous.version) return false;
    const next = normalize(raw, previous);
    agents = previous ? agents.map(a => a.id === next.id ? next : a) : [...agents, next];
    if (!selectedId) selectedId = next.id;
    emit();
    return true;
  }
  function select(id) {
    if (agents.some(a => a.id === id)) { selectedId = id; emit(); }
  }
  function setMilestone(raw){milestone=normalizeMilestone(raw);emit();}
  replaceSnapshot(initial);
  return { getState, replaceSnapshot, updateAgent, select, setMilestone, subscribe(fn) { listeners.add(fn); return () => listeners.delete(fn); } };
}

export const DEMO_AGENTS = [
  { id: 'atlas', name: 'Atlas', role: 'Lead developer', status: 'coding', task: 'Build the inventory system', detail: 'Implementing item slots and drag interactions.', progress: 64, available: false, version: 1, logs: ['Task accepted: Build the inventory system', 'Reading inventory components', 'Editing item-slot interactions'] },
  { id: 'nova', name: 'Nova', role: 'Interface engineer', status: 'reviewing', task: 'Review the crafting interface', detail: 'Checking layout, focus states, and accessibility.', progress: 82, available: false, version: 1, logs: ['Review started', 'Checking keyboard navigation', 'Inspecting crafting panel states'] },
  { id: 'echo', name: 'Echo', role: 'Quality engineer', status: 'testing', task: 'Run the movement test suite', detail: 'Test process is running. Agent remains engaged.', progress: 46, available: false, version: 1, logs: ['Test suite started', 'Movement fixtures loaded', 'Waiting for test process results'] },
  { id: 'flint', name: 'Flint', role: 'Systems engineer', status: 'break', task: 'On a scheduled break', detail: 'Available to return to work when assigned.', progress: null, available: true, version: 1, logs: ['Previous task completed', 'Break started'] },
  { id: 'sage', name: 'Sage', role: 'World designer', status: 'idle', task: 'Ready for the next task', detail: 'Available for a new assignment.', progress: null, available: true, version: 1, logs: ['World layout exported', 'Available for work'] },
  { id: 'byte', name: 'Byte', role: 'Build engineer', status: 'waiting', task: 'Confirm the release target', detail: 'Choose a release target before the build continues.', progress: null, available: false, version: 1, logs: ['Build configuration prepared', 'Input needed: confirm release target'] },
];

export const DEMO_MILESTONE={id:'prototype-03',title:'Milestone 03 · Playable prototype',description:'Bring inventory, crafting, movement, and the release build together into a playable slice.',status:'in-progress',agentIds:['atlas','nova','echo','byte']};

export function readPreference(storage, key, fallback = false) {
  try { const value = storage.getItem(key); return value === null ? fallback : value === 'true'; }
  catch { return fallback; }
}
export function savePreference(storage, key, value) {
  try { storage.setItem(key, String(Boolean(value))); return true; } catch { return false; }
}

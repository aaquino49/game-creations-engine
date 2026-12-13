import test from 'node:test';
import assert from 'node:assert/strict';
import { mapState, startLive } from '../../template/office/themes/live.js';

function workingFixture() {
  const clock = '12:00';
  const until = '12:24';
  const agents = [
    { id: 'quarterback', label: 'Quarterback', model: 'claude-opus-5-5', account: 'anthropic', benched: false },
    { id: 'qa_lead', label: 'QA lead', model: 'gpt-6.1-sol', account: 'openai', benched: false },
    { id: 'coder_1', label: 'Coder 1 (paid)', model: 'meta/muse-spark-1.3-contributor', account: 'meta_api', benched: false },
    { id: 'coder_2', label: 'Coder 2', model: 'gpt-6-luna', account: 'openai', benched: false, limit: { state: 'limited', until } },
    { id: 'coder_3', label: 'Coder 3', model: 'opencode/beam-free', account: 'coder_3', benched: true },
    { id: 'coder_4', label: 'Coder 4', model: 'opencode/longcat-2.5-preview-free', account: 'coder_4', benched: false, limit: { state: 'down', until } },
    { id: 'coder_5', label: 'Coder 5', model: 'opencode/deepseek-v4.1-flash-free', account: 'coder_5', benched: false, limit: { state: 'gone', until } },
  ];
  const lanes = [
    { lane: 'A', state: 'busy', task: 'T-042', title: 'Make the little workers come alive', step: 'work', agent: 'coder_1' },
    { lane: 'B', state: 'busy', task: 'T-043', title: 'Check the office at every screen size', step: 'qa', agent: 'qa_lead' },
    { lane: 'C', state: 'busy', task: 'T-044', title: 'Polish the coffee-break conversations', step: 'review', agent: 'quarterback' },
  ];
  const jobs = [
    { agent: 'coder_1', station: 'lane:A', step: 'work', task: 'T-042', title: 'Make the little workers come alive' },
    { agent: 'qa_lead', station: 'lane:B', step: 'qa', task: 'T-043', title: 'Check the office at every screen size' },
    { agent: 'quarterback', station: 'lane:C', step: 'review', task: 'T-044', title: 'Polish the coffee-break conversations' },
    { agent: 'quarterback', station: 'plan', step: 'plan', task: '', title: 'A cozy lounge and a very good office dog' },
  ];
  const events = [
    { id: 1, t: '11:58', kind: 'start', text: 'START T-042 [lane A] coder_1' },
    { id: 2, t: '11:59', kind: 'other', text: 'coder_1 working on T-042' },
    { id: 3, t: '12:00', kind: 'other', text: 'Quarterback planning the lounge' },
  ];
  const milestones = [
    { id: 'M1', title: 'Open the studio', done: 12, total: 12, active: 0, blocked: 0 },
    { id: 'M2', title: 'Bring the office to life', done: 11, total: 18, active: 4, blocked: 0 },
  ];
  return { agents, lanes, jobs, events, milestones, complete: false, demo: false };
}

test('a planner reviewing a lane shows the task opened by the inspector', () => {
  const api = workingFixture();
  api.jobs.reverse();
  const qb = mapState(api).agents.find(a => a.id === 'quarterback');
  assert.equal(qb.status, 'reviewing');
  assert.match(qb.task, /^T-044 /);
});

test('mapState turns live api state into engine agents and milestone', () => {
  const api = workingFixture();
  const { agents, milestone } = mapState(api);
  assert.equal(agents.length, 7);
  const coder1 = agents.find(a => a.id === 'coder_1');
  assert.equal(coder1.name, 'Coder 1 (paid)');
  assert.equal(coder1.role, 'Coder 1 · meta/muse-spark-1.3-contributor');
  assert.equal(coder1.status, 'coding');
  assert.equal(coder1.task, 'T-042 Make the little workers come alive');
  assert.match(coder1.detail, /lane A/);
  assert.ok(!('progress' in coder1));
  const qb = agents.find(a => a.id === 'quarterback');
  assert.equal(qb.role, 'Quarterback · claude-opus-5-5');
  assert.equal(qb.status, 'reviewing');
  const benched = agents.find(a => a.id === 'coder_3');
  assert.equal(benched.status, 'break');
  assert.equal(benched.detail, 'Benched');
  const limited = agents.find(a => a.id === 'coder_2');
  assert.equal(limited.status, 'break');
  assert.match(limited.detail, /Usage limit until/);
  const down = agents.find(a => a.id === 'coder_4');
  assert.equal(down.status, 'error');
  assert.equal(down.detail, 'Provider down');
  const gone = agents.find(a => a.id === 'coder_5');
  assert.equal(gone.status, 'error');
  assert.equal(gone.detail, 'Model gone');
  assert.ok(coder1.logs.length >= 1);
  assert.match(coder1.logs[0], /^\d\d:\d\d /);
  assert.equal(milestone.id, 'M2');
  assert.equal(milestone.title, 'M2 · Bring the office to life');
  assert.equal(milestone.description, '11 of 18 tasks done');
  assert.equal(milestone.status, 'in-progress');
  assert.equal(milestone.progress, Math.round(100 * 11 / 18));
  assert.deepEqual(new Set(milestone.agentIds), new Set(['coder_1', 'qa_lead', 'quarterback']));
});

test('mapState covers planner jobs, lanes with milestones, completed projects and empty states', () => {
  const plannerOnly = {
    agents: [{ id: 'quarterback', label: 'Quarterback', model: 'm' }],
    jobs: [{ agent: 'quarterback', station: 'plan', step: 'plan', task: '', title: 'Plan the board' }],
    lanes: [{ lane: 'A', state: 'idle' }],
    events: [],
    milestones: [],
  };
  const one = mapState(plannerOnly);
  assert.equal(one.agents[0].status, 'planning');
  assert.equal(one.agents[0].task, 'Plan the board');
  assert.equal(one.agents[0].detail, 'Planning');
  assert.equal(one.milestone, null);

  const withLaneMilestone = {
    agents: [{ id: 'coder_1', label: 'Coder 1' }, { id: 'coder_2', label: 'Coder 2' }],
    jobs: [
      { agent: 'coder_1', station: 'lane:A', step: 'work', task: 'T-1', title: 'One' },
      { agent: 'coder_2', station: 'lane:B', step: 'work', task: 'T-2', title: 'Two' },
    ],
    lanes: [
      { lane: 'A', task: 'T-1', milestone: 'M1' },
      { lane: 'B', task: 'T-2', milestone: 'M2' },
    ],
    events: [],
    milestones: [
      { id: 'M1', title: 'First', done: 1, total: 2, active: 1, blocked: 0 },
      { id: 'M2', title: 'Second', done: 0, total: 2, active: 0, blocked: 1 },
    ],
  };
  const two = mapState(withLaneMilestone);
  assert.equal(two.milestone.id, 'M1');
  assert.deepEqual(two.milestone.agentIds, ['coder_1']);

  const done = mapState({
    agents: [{ id: 'coder_1', label: 'Coder 1' }],
    jobs: [],
    lanes: [],
    events: [],
    milestones: [{ id: 'M9', title: 'Done', done: 5, total: 5, active: 0, blocked: 0 }],
    complete: true,
  });
  assert.equal(done.milestone.status, 'completed');
  assert.equal(done.agents[0].status, 'completed');

  const blockedOnly = mapState({
    agents: [], jobs: [], lanes: [], events: [],
    milestones: [{ id: 'M3', title: 'Stuck', done: 1, total: 5, active: 0, blocked: 2 }],
  });
  assert.equal(blockedOnly.milestone.status, 'blocked');
  assert.equal(blockedOnly.milestone.description, '1 of 5 tasks done, 2 blocked');

  const empty = mapState({});
  assert.deepEqual(empty.agents, []);
  assert.equal(empty.milestone, null);
});

test('mapState includes task and lane matched events in logs', () => {
  const api = {
    agents: [{ id: 'coder_1', label: 'Coder 1' }, { id: 'coder_2', label: 'Coder 2' }],
    jobs: [{ agent: 'coder_1', station: 'lane:A', step: 'work', task: 'T-042', title: 'Build it' }],
    lanes: [{ lane: 'A', task: 'T-042' }],
    events: [
      { id: 1, t: '10:00', kind: 'other', text: 'unrelated chatter' },
      { id: 2, t: '10:01', kind: 'start', task: 'T-042', lane: 'A', text: 'START T-042 [lane A]' },
      { id: 3, t: '10:02', kind: 'other', task: 'T-042', text: 'progress on the task' },
      { id: 4, t: '10:03', kind: 'other', lane: 'A', text: 'lane A activity' },
      { id: 5, t: '10:04', kind: 'other', task: 'T-999', lane: 'B', text: 'other lane work' },
      { id: 6, t: '10:05', kind: 'other', text: 'coder_1 working on T-042' },
    ],
    milestones: [],
  };
  const { agents } = mapState(api);
  const coder1 = agents.find(a => a.id === 'coder_1');
  const texts = coder1.logs.join('\n');
  assert.match(texts, /START T-042/);
  assert.match(texts, /progress on the task/);
  assert.match(texts, /lane A activity/);
  assert.match(texts, /coder_1 working/);
  assert.ok(!texts.includes('other lane work'));
  assert.ok(!texts.includes('unrelated chatter'));
  assert.ok(coder1.logs.length <= 20);
  const ordered = coder1.logs.slice();
  assert.deepEqual(ordered, [...ordered].sort());
  assert.equal(new Set(coder1.logs).size, coder1.logs.length);
  const many = {
    agents: [{ id: 'coder_1', label: 'Coder 1' }],
    jobs: [{ agent: 'coder_1', station: 'lane:A', step: 'work', task: 'T-042', title: 'Build it' }],
    lanes: [],
    events: Array.from({ length: 30 }, (_, i) => ({ id: i, t: `10:${String(i).padStart(2, '0')}`, kind: 'other', task: 'T-042', text: `event ${i}` })),
    milestones: [],
  };
  const capped = mapState(many).agents[0].logs;
  assert.equal(capped.length, 20);
  assert.match(capped[0], /event 10/);
  const coder2 = agents.find(a => a.id === 'coder_2');
  assert.ok(!coder2.logs.join('\n').includes('START T-042'));
});

test('startLive connects, pushes snapshots, handles disconnect and reconnect', async () => {
  const api = workingFixture();
  api.demo = true;
  let calls = 0;
  const fetchImpl = async () => {
    calls++;
    if (calls === 3) throw new Error('offline');
    return { ok: true, json: async () => api };
  };
  const seen = [];
  let subscribed = null;
  let connects = 0;
  let lastConnection = null;
  const target = {
    connect(connection) {
      connects++;
      lastConnection = connection;
      seen.push({ type: 'connect', agents: connection.snapshot.length });
      subscribed = null;
      const cleanup = connection.subscribe(e => seen.push(e));
      assert.equal(typeof cleanup, 'function');
    },
  };
  const sources = [];
  const stop = startLive(target, { fetchImpl, intervalMs: 10, onSource: s => sources.push(s) });
  // Wait for actual reconnects, since a busy test runner may delay interval callbacks.
  const deadline = Date.now() + 2000;
  while (connects < 2 && Date.now() < deadline) await new Promise(r => setTimeout(r, 10));
  stop();
  assert.ok(connects >= 1);
  assert.ok(seen.some(e => e.type === 'snapshot'));
  assert.ok(seen.some(e => e.type === 'disconnected'));
  assert.ok(connects >= 2);
  assert.ok(sources.includes('demo-server'));
  const hrefBefore = (globalThis.window && globalThis.window.location) ? globalThis.window.location.href : null;
  const origWindow = globalThis.window;
  globalThis.window = { location: { href: '' } };
  try {
    lastConnection.command({ type: 'open-task', agentId: 'coder_1' });
    assert.match(globalThis.window.location.href, /T-042/);
    lastConnection.command({ type: 'open-task', agentId: 'coder_3' });
    assert.equal(globalThis.window.location.href, '/');
  } finally {
    if (origWindow === undefined) delete globalThis.window;
    else globalThis.window = origWindow;
    if (hrefBefore !== null && origWindow) { try { origWindow.location.href = hrefBefore; } catch {} }
  }
});

test('startLive leaves the demo roster alone when the first fetch fails', async () => {
  let connected = false;
  const target = { connect() { connected = true; } };
  const stop = startLive(target, { fetchImpl: async () => { throw new Error('down'); }, intervalMs: 10 });
  await new Promise(r => setTimeout(r, 30));
  assert.equal(connected, false);
  stop();
});

test('startLive forwards the demo scene query to /api/state', async () => {
  const saved = globalThis.window, urls = [];
  const fetchImpl = async url => { urls.push(url); return { ok: true, json: async () => ({ agents: [], jobs: [] }) }; };
  const target = { connect() {} };
  try {
    for (const search of ['?view=food&scene=working', '']) {
      globalThis.window = { location: { search } };
      const stop = startLive(target, { fetchImpl, intervalMs: 1000 });
      await new Promise(r => setTimeout(r, 20));
      stop();
    }
  } finally { globalThis.window = saved; }
  assert.deepEqual(urls, ['/api/state?scene=working', '/api/state']);
});

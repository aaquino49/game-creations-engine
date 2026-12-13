import test from 'node:test';
import assert from 'node:assert/strict';
import { OFFICE_THEMES, themeIds } from '../../template/office/themes/themes.js';
import { WorldScene } from '../../template/office/themes/scene.js';

test('theme registry shape is complete for every theme', () => {
  const ids = themeIds();
  assert.deepEqual(ids, ['cartoon', 'robots', 'food', 'grove', 'reef', 'moon']);
  assert.deepEqual(ids, Object.keys(OFFICE_THEMES));
  for (const id of ids) {
    const theme = OFFICE_THEMES[id];
    assert.equal(theme.id, id);
    for (const key of ['label', 'kicker', 'title', 'toggleText', 'ariaName', 'background', 'tagline']) {
      assert.equal(typeof theme[key], 'string', `${id}.${key} should be a string`);
      assert.ok(theme[key].length > 0, `${id}.${key} should not be empty`);
    }
    for (const key of ['drawOffice', 'drawDesk', 'drawPerson', 'drawFront']) {
      assert.equal(typeof theme[key], 'function', `${id}.${key} should be a function`);
    }
  }
  assert.equal(OFFICE_THEMES.cartoon.tagline, 'A LITTLE OFFICE. BIG IDEAS.');
  assert.equal(OFFICE_THEMES.robots.tagline, 'BEEP BOOP. SHIP IT.');
  assert.equal(OFFICE_THEMES.food.tagline, 'FRESHLY BAKED BUILDS.');
});

function makeRecordingCtx() {
  const calls = [];
  const fills = new Set();
  let _fill = '';
  const ctx = {};
  Object.defineProperty(ctx, 'fillStyle', {
    get() { return _fill; },
    set(v) { _fill = String(v); },
  });
  ctx.strokeStyle = '';
  ctx.lineWidth = 1;
  ctx.font = '';
  ctx.textAlign = '';
  ctx._calls = calls;
  ctx._fills = fills;
  for (const m of ['beginPath', 'roundRect', 'ellipse', 'arc', 'fill', 'stroke', 'fillRect', 'fillText', 'moveTo', 'lineTo', 'save', 'restore', 'setTransform', 'clearRect', 'translate', 'scale', 'strokeRect']) {
    ctx[m] = (...args) => {
      calls.push(`${m}:${JSON.stringify(args)}@${_fill}`);
      if (_fill) fills.add(_fill);
    };
  }
  return ctx;
}

function makeScene(ctx) {
  return {
    ctx,
    hitAreas: [],
    time: 1.25,
    selectedId: null,
    hoveredId: null,
    rect(x, y, w, h, color) {
      this.ctx.fillStyle = color;
      this.ctx.fillRect(Math.round(x), Math.round(y), w, h);
    },
    text(value, x, y, color, size = 9, align = 'center') {
      const c = this.ctx;
      c.fillStyle = color;
      c.font = `600 ${size}px monospace`;
      c.textAlign = align;
      c.fillText(value, Math.round(x), Math.round(y));
    },
  };
}

function isRedFill(fill) {
  const f = String(fill || '').toLowerCase();
  if (!f) return false;
  if (f.includes('red')) return true;
  const m = /^#([0-9a-f]{3}|[0-9a-f]{6})$/.exec(f);
  if (m) {
    let r, g, b;
    if (m[1].length === 3) {
      r = parseInt(m[1][0] + m[1][0], 16);
      g = parseInt(m[1][1] + m[1][1], 16);
      b = parseInt(m[1][2] + m[1][2], 16);
    } else {
      r = parseInt(m[1].slice(0, 2), 16);
      g = parseInt(m[1].slice(2, 4), 16);
      b = parseInt(m[1].slice(4, 6), 16);
    }
    return r >= 0xe0 && g <= 0x80 && b <= 0x80;
  }
  return false;
}

test('every theme draws office, desks and people without throwing', () => {
  const behaviors = ['working', 'attention', 'defending', 'station'];
  const statusFor = { working: 'coding', attention: 'waiting', defending: 'break', station: 'idle' };
  const fillsByTheme = {};
  for (const id of themeIds()) {
    const theme = OFFICE_THEMES[id];
    const ctx = makeRecordingCtx();
    const s = makeScene(ctx);
    theme.drawOffice(s);
    theme.drawFront(s);
    for (let a = 0; a < 12; a++) {
      for (const b of behaviors) {
        const agent = { id: `t${a}`, name: `Agent Number ${a}`, status: statusFor[b], available: b === 'defending' ? true : false, task: 'T-1 test' };
        const color = '#aabbcc';
        const before = s.hitAreas.length;
        theme.drawDesk(s, 226, 161, agent, color);
        s.time = 1.25 + a * 0.13 + behaviors.indexOf(b) * 0.7;
        s.selectedId = a === 0 && b === 'working' ? agent.id : null;
        s.hoveredId = a === 1 && b === 'attention' ? agent.id : null;
        theme.drawPerson(s, 226, 208, agent, a, b, color);
        assert.equal(s.hitAreas.length, before + 1, `${id} drawPerson should add exactly one hit area`);
        const hit = s.hitAreas[s.hitAreas.length - 1];
        assert.equal(hit.w, 46, `${id} hit w should match cartoon`);
        assert.equal(hit.h, 57, `${id} hit h should match cartoon`);
      }
    }
    fillsByTheme[id] = new Set(ctx._fills);
    assert.ok(ctx._fills.size > 5, `${id} should use several fill colours`);
  }
  const cartoonFills = fillsByTheme.cartoon;
  for (const other of ['robots', 'food']) {
    const a = [...fillsByTheme[other]];
    const onlyOther = a.filter(c => !cartoonFills.has(c));
    assert.ok(onlyOther.length > 0, `${other} fills should differ from cartoon (not a copy)`);
  }
});

test('habitat crews have 12 distinct portraits, steady reduced motion and animated scenery', () => {
  for (const id of ['grove','reef','moon']) {
    const theme = OFFICE_THEMES[id];
    const seen = new Set();
    for (let i=0; i<12; i++) {
      const ctx = makeRecordingCtx();
      theme.drawPortrait({getContext:()=>ctx}, {id:'agent'+i}, i);
      seen.add(ctx._calls.join('|'));
    }
    assert.equal(seen.size,12);
    function frame(time,reducedMotion) {
      const ctx = makeRecordingCtx(), scene = {...makeScene(ctx),time,reducedMotion};
      theme.drawOffice(scene);
      theme.drawPerson(scene,205,194,{id:'qa_lead',name:'QA',status:'testing'},1,'working');
      return ctx._calls.join('|');
    }
    assert.equal(frame(0,true),frame(1,true));
    assert.notEqual(frame(0,false),frame(1,false));
  }
});

test('food agents 0..7 produce distinct drawings and robots attention uses red', () => {
  const food = OFFICE_THEMES.food;
  const seen = new Set();
  for (let i = 0; i < 8; i++) {
    const ctx = makeRecordingCtx();
    const s = makeScene(ctx);
    const agent = { id: `f${i}`, name: `Food ${i}`, status: 'idle', task: 'T-1 test' };
    food.drawPerson(s, 226, 208, agent, i, 'station', '#7ab86a');
    const sig = ctx._calls.join('|');
    assert.ok(!seen.has(sig), `food agent ${i} should have a distinct drawing sequence`);
    seen.add(sig);
  }
  assert.equal(seen.size, 8);
  const robots = OFFICE_THEMES.robots;
  for (let i = 0; i < 4; i++) {
    const ctx = makeRecordingCtx();
    const s = makeScene(ctx);
    const agent = { id: `r${i}`, name: `Robot ${i}`, status: 'waiting', task: 'T-1 test' };
    robots.drawPerson(s, 226, 208, agent, i, 'attention', '#7ab86a');
    const reds = [...ctx._fills].filter(isRedFill);
    assert.ok(reds.length > 0, `robots attention frame ${i} should contain a red fill (got ${[...ctx._fills].join(',')})`);
  }
});

test('scene.setTheme switches artwork and rejects unknown ids', () => {
  const originals = Object.fromEntries(['document', 'requestAnimationFrame', 'cancelAnimationFrame', 'ResizeObserver'].map(k => [k, globalThis[k]]));
  const frames = new Map(); let next = 0;
  globalThis.document = { hidden: false, addEventListener() {}, removeEventListener() {} };
  globalThis.requestAnimationFrame = fn => { frames.set(++next, fn); return next; };
  globalThis.cancelAnimationFrame = id => frames.delete(id);
  globalThis.ResizeObserver = class { observe() {} disconnect() {} };
  const canvas = { getContext: () => ({}), getBoundingClientRect: () => ({ width: 0, height: 0 }), addEventListener() {}, removeEventListener() {} };
  try {
    const scene = new WorldScene(canvas, {});
    assert.equal(scene.themeId, 'cartoon');
    scene.setTheme('cartoon');
    assert.equal(scene.themeId, 'cartoon');
    scene.setTheme('robots');
    assert.equal(scene.themeId, 'robots');
    scene.setTheme('food');
    assert.equal(scene.themeId, 'food');
    assert.throws(() => scene.setTheme('missing'), TypeError);
    assert.throws(() => scene.setTheme('original'), TypeError);
    assert.throws(() => scene.setTheme('siege'), TypeError);
    scene.destroy();
  } finally {
    for (const [k, v] of Object.entries(originals)) { if (v === undefined) delete globalThis[k]; else globalThis[k] = v; }
  }
});

test('WorldScene renders a frame with each office theme', () => {
  const originals = Object.fromEntries(['document', 'window', 'requestAnimationFrame', 'cancelAnimationFrame', 'ResizeObserver'].map(k => [k, globalThis[k]]));
  const frames = new Map(); let next = 0;
  globalThis.document = { hidden: false, addEventListener() {}, removeEventListener() {} };
  globalThis.window = { devicePixelRatio: 1 };
  globalThis.requestAnimationFrame = fn => { frames.set(++next, fn); return next; };
  globalThis.cancelAnimationFrame = id => frames.delete(id);
  globalThis.ResizeObserver = class { observe() {} disconnect() {} };
  try {
    for (const id of themeIds()) {
      const ctx = makeRecordingCtx();
      const canvas = {
        width: 0, height: 0, style: {},
        getContext: () => ctx,
        getBoundingClientRect: () => ({ width: 900, height: 450, left: 0, top: 0 }),
        addEventListener() {}, removeEventListener() {},
      };
      const scene = new WorldScene(canvas, {});
      scene.setTheme(id);
      assert.equal(scene.themeId, id);
      scene.setAgents(
        Array.from({ length: 6 }, (_, i) => ({ id: `a${i}`, name: `Agent ${i}`, status: ['coding', 'reviewing', 'testing', 'break', 'waiting', 'idle'][i] })),
        'a0',
      );
      scene.draw();
      assert.ok(ctx._calls.length > 20, `${id} should draw several canvas calls`);
      scene.destroy();
    }
  } finally {
    for (const [k, v] of Object.entries(originals)) { if (v === undefined) delete globalThis[k]; else globalThis[k] = v; }
  }
});

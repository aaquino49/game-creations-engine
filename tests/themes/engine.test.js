import test from 'node:test';
import assert from 'node:assert/strict';
import { ACTIVE, DEMO_AGENTS, DEMO_MILESTONE, milestoneAgents, behaviorFor, createEngineStore, readPreference, savePreference } from '../../template/office/themes/engine.js';

test('engaged statuses never become defense, even with a conflicting availability flag',()=>{
  for(const status of ACTIVE)assert.equal(behaviorFor({status,available:true}),'working');
});
test('waiting, failed, and unknown states require attention rather than defense',()=>{
  for(const status of ['waiting','error','blocked','disconnected','unknown'])assert.equal(behaviorFor({status,available:true}),'attention');
});
test('defense requires confirmed availability or an explicit break',()=>{
  assert.equal(behaviorFor({status:'idle',available:false}),'station');
  assert.equal(behaviorFor({status:'completed',available:false}),'station');
  assert.equal(behaviorFor({status:'idle',available:true}),'defending');
  assert.equal(behaviorFor({status:'completed',available:true}),'defending');
  assert.equal(behaviorFor({status:'break',available:false}),'defending');
});
test('assignment interrupts defense and preserves selected agent and logs',()=>{
  const store=createEngineStore(DEMO_AGENTS);store.select('flint');
  store.updateAgent({id:'flint',status:'coding',available:false,version:2});
  const state=store.getState(),agent=state.agents.find(a=>a.id==='flint');
  assert.equal(state.selectedId,'flint');assert.equal(behaviorFor(agent),'working');assert.equal(agent.logs.length,2);
});
test('out-of-order and duplicate updates cannot move an agent back to idle',()=>{
  const store=createEngineStore([{id:'a',status:'coding',version:8}]);let updates=0;store.subscribe(()=>updates++);
  assert.equal(store.updateAgent({id:'a',status:'idle',available:true,version:7}),false);
  assert.equal(store.updateAgent({id:'a',status:'idle',available:true,version:8}),false);
  assert.equal(store.getState().agents[0].status,'coding');assert.equal(updates,0);
});
test('snapshots reconcile removed agents and preserve valid selection',()=>{
  const store=createEngineStore(DEMO_AGENTS);store.select('nova');store.replaceSnapshot(DEMO_AGENTS.slice(0,3));
  assert.equal(store.getState().selectedId,'nova');store.replaceSnapshot([{id:'echo',status:'testing'}]);
  assert.equal(store.getState().selectedId,'echo');store.replaceSnapshot([]);assert.equal(store.getState().selectedId,null);
});
test('invalid snapshots are atomic and unknown status is visible',()=>{
  const store=createEngineStore(DEMO_AGENTS);
  assert.throws(()=>store.replaceSnapshot([{id:'a'},{id:'a'}]),/unique/);
  assert.throws(()=>store.replaceSnapshot([{id:'a'},{name:'Invalid'}]),/id/);
  assert.equal(store.getState().agents.length,6);
  store.updateAgent({id:'new',status:'unrecognized'});assert.equal(store.getState().agents.at(-1).status,'unknown');
});
test('callers cannot mutate stored state through snapshots or log arrays',()=>{
  const store=createEngineStore(DEMO_AGENTS),state=store.getState();state.agents[0].status='idle';state.agents[0].logs.push('Injected');
  assert.equal(store.getState().agents[0].status,'coding');assert.equal(store.getState().agents[0].logs.length,3);
});
test('progress is bounded and log retention is bounded',()=>{
  const store=createEngineStore([{id:'a',progress:200,logs:Array(200).fill('line')}]);
  assert.equal(store.getState().agents[0].progress,100);assert.equal(store.getState().agents[0].logs.length,100);
  store.updateAgent({id:'a',progress:-5});assert.equal(store.getState().agents[0].progress,0);
});
test('toggle persistence tolerates inaccessible storage',()=>{
  const values=new Map(),storage={getItem:k=>values.get(k)??null,setItem:(k,v)=>values.set(k,v)};
  assert.equal(readPreference(storage,'siege'),false);assert.equal(savePreference(storage,'siege',true),true);
  assert.equal(readPreference(storage,'siege'),true);savePreference(storage,'siege',false);assert.equal(readPreference(storage,'siege'),false);
  const blocked={getItem(){throw new Error('blocked');},setItem(){throw new Error('blocked');}};
  assert.equal(readPreference(blocked,'siege'),false);assert.equal(savePreference(blocked,'siege',true),false);
  assert.equal(readPreference(null,'siege'),false);
});

test('milestones retain agent links and task updates without changing selection',()=>{
  const store=createEngineStore(DEMO_AGENTS,DEMO_MILESTONE);store.select('nova');
  assert.equal(milestoneAgents(store.getState()).length,4);
  store.updateAgent({id:'nova',task:'Review the updated interface',version:2});
  assert.equal(milestoneAgents(store.getState()).find(a=>a.id==='nova').task,'Review the updated interface');
  assert.equal(store.getState().selectedId,'nova');assert.equal(store.getState().milestone.id,'prototype-03');
});
test('milestone snapshots are detached and invalid replacements are atomic',()=>{
  const store=createEngineStore(DEMO_AGENTS,DEMO_MILESTONE),before=store.getState();
  const external=store.getState();external.milestone.agentIds.push('flint');external.milestone.title='Changed';
  assert.deepEqual(store.getState(),before);
  assert.throws(()=>store.replaceSnapshot([],{id:'missing-title'}),/title/);
  assert.deepEqual(store.getState(),before);
});
test('engine-reported milestone ids link assignments and omitted progress is not fabricated',()=>{
  const store=createEngineStore([{id:'a',status:'coding',milestoneId:'m1'}]);
  store.setMilestone({id:'m1',title:'Real engine milestone'});
  assert.equal(milestoneAgents(store.getState()).length,1);assert.equal(store.getState().milestone.progress,null);
  store.setMilestone(null);assert.equal(milestoneAgents(store.getState()).length,0);
});

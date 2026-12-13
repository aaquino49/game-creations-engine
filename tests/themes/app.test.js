import test from 'node:test';
import assert from 'node:assert/strict';

test('public engine adapter and toggle preserve work and correctly manage live connections',async t=>{
  const keys=['window','document','ResizeObserver','requestAnimationFrame','cancelAnimationFrame','setTimeout','clearTimeout','setInterval','clearInterval','fetch'];
  const original=Object.fromEntries(keys.map(key=>[key,globalThis[key]]));
  const elements=new Map(),preferences=new Map(),windowListeners=new Map(),frames=new Map();let frameId=0;
  function makeSelect(){
    return {textContent:'',innerHTML:'',hidden:false,checked:false,disabled:false,open:false,value:'cartoon',options:[],dataset:{},listeners:new Map(),attributes:new Map(),classList:{toggle(){}},setAttribute(k,v){this.attributes.set(k,v);},appendChild(opt){this.options.push(opt);},addEventListener(k,fn){this.listeners.set(k,fn);},removeEventListener(){},getContext(){return {};},getBoundingClientRect(){return {width:0,height:0};},scrollIntoView(){},showModal(){this.open=true;},close(){this.open=false;}};
  }
  function element(selector){
    if(!elements.has(selector)){
      if(selector==='#view-select') elements.set(selector,makeSelect());
      else elements.set(selector,{textContent:'',innerHTML:'',hidden:false,checked:false,disabled:false,open:false,dataset:{},listeners:new Map(),attributes:new Map(),classList:{toggle(){}},setAttribute(k,v){this.attributes.set(k,v);},addEventListener(k,fn){this.listeners.set(k,fn);},removeEventListener(){},getContext(){return {};},getBoundingClientRect(){return {width:0,height:0};},scrollIntoView(){},showModal(){this.open=true;},close(){this.open=false;}});
    }
    return elements.get(selector);
  }
  globalThis.window={localStorage:{getItem:k=>preferences.get(k)??null,setItem:(k,v)=>preferences.set(k,v)},matchMedia:()=>({matches:false,addEventListener(){}}),addEventListener:(key,fn)=>windowListeners.set(key,fn),location:{search:'',href:''}};
  globalThis.document={querySelector:element,querySelectorAll:()=>[],body:{classList:{toggle(){}}},hidden:false,addEventListener(){},removeEventListener(){},createElement:tag=>({tag,value:'',textContent:'',label:''})};
  globalThis.ResizeObserver=class{observe(){}disconnect(){}};
  globalThis.requestAnimationFrame=fn=>{frames.set(++frameId,fn);return frameId;};
  globalThis.cancelAnimationFrame=id=>frames.delete(id);
  globalThis.setTimeout=()=>1;globalThis.clearTimeout=()=>{};
  globalThis.setInterval=()=>0;globalThis.clearInterval=()=>{};
  globalThis.fetch=()=>Promise.reject(new Error('no engine'));
  try{
    await import('../../template/office/themes/app.js');
    const api=window.siegeEngine;
    await t.test('toggle defaults off and preserves task state in both directions',()=>{
      assert.equal(api.getSiegeMode(),false);const before=api.getState();
      api.setSiegeMode(true);assert.equal(api.getSiegeMode(),true);assert.equal(preferences.get('outpost.zombieSiege'),'true');assert.deepEqual(api.getState(),before);
      api.setSiegeMode(false);assert.equal(preferences.get('outpost.zombieSiege'),'false');assert.deepEqual(api.getState(),before);
      element('#siege-toggle').listeners.get('change')({target:{checked:true}});assert.equal(api.getSiegeMode(),true);
    });
    await t.test('explicit cartoon return button preserves the milestone and assignments',()=>{
      api.setSiegeMode(true);const before=api.getState();
      assert.equal(element('#view-mode-button').textContent,'← Back to cartoon office');
      element('#view-mode-button').listeners.get('click')();assert.equal(api.getSiegeMode(),false);assert.deepEqual(api.getState(),before);
      assert.equal(element('#world-title').textContent,'The cartoon office');
    });
    await t.test('picker is built from the registry and original navigates to the office',()=>{
      const select=element('#view-select');
      const values=select.options.map(o=>o.value);
      assert.deepEqual(values,['original','cartoon','robots','food','grove','reef','moon','siege']);
      assert.equal(select.options[0].textContent,'Original office');
      assert.equal(select.options[1].textContent,'Cartoon office');
      assert.equal(select.options[2].textContent,'Robot office');
      assert.equal(select.options[3].textContent,'Food office');
      assert.equal(select.options[select.options.length-1].textContent,'Zombie siege');
      const before=api.getState();
      window.location.search='?view=siege&foo=1';
      window.location.href='';
      api.setViewMode('original');
      assert.equal(window.location.href,'/?foo=1');
      assert.equal(preferences.get('outpost.viewMode'),'cartoon');
      assert.deepEqual(api.getState(),before);
      window.location.search='?foo=2';
      window.location.href='';
      element('#view-select').listeners.get('change')({target:{value:'original'}});
      assert.equal(window.location.href,'/?foo=2');
      assert.equal(api.getViewMode(),'cartoon');
      window.location.search='';
      assert.throws(()=>api.setViewMode('missing'),/view mode/);
    });
    await t.test('robots and food views select themes and siege returns to last office theme',()=>{
      api.setViewMode('robots');
      assert.equal(api.getViewMode(),'robots');
      assert.equal(element('#world-title').textContent,'The robot office');
      assert.equal(preferences.get('outpost.viewMode'),'robots');
      api.setViewMode('food');
      assert.equal(api.getViewMode(),'food');
      assert.equal(element('#world-title').textContent,'The food office');
      api.setSiegeMode(true);
      assert.equal(api.getSiegeMode(),true);
      assert.equal(api.getViewMode(),'siege');
      api.setSiegeMode(false);
      assert.equal(api.getSiegeMode(),false);
      assert.equal(api.getViewMode(),'food');
      assert.equal(element('#world-title').textContent,'The food office');
      api.setViewMode('robots');
      api.setSiegeMode(true);
      api.setSiegeMode(false);
      assert.equal(api.getViewMode(),'robots');
      element('#view-select').listeners.get('change')({target:{value:'food'}});
      assert.equal(api.getViewMode(),'food');
      element('#view-select').listeners.get('change')({target:{value:'robots'}});
      assert.equal(api.getViewMode(),'robots');
      api.setViewMode('cartoon');
    });
    await t.test('whiteboard opens and linked assignments select their agent in the inspector',()=>{
      element('#open-whiteboard').listeners.get('click')();assert.equal(element('#whiteboard-dialog').open,true);
      assert.match(element('#milestone-title').textContent,/Playable prototype/);
      element('#milestone-tasks').listeners.get('click')({target:{closest:()=>({dataset:{boardAgent:'nova'}})}});
      assert.equal(api.getState().selectedId,'nova');assert.equal(element('#whiteboard-dialog').open,false);
      assert.match(element('#agent-detail').innerHTML,/Review the crafting interface/);
    });
    let receive,oldReceive,unsubscribed=0;
    const snapshot=[{id:'live',name:'Live agent',status:'testing',available:false,task:'Actual tests',version:10,logs:['Real output']}];
    await t.test('connect replaces demo data and subscribes exactly once',()=>{
      api.connect({snapshot,subscribe(fn){receive=fn;return ()=>unsubscribed++;}});
      assert.equal(element('#source-badge').textContent,'ENGINE CONNECTED');assert.equal(api.getState().agents.length,1);
      assert.match(element('#agent-detail').innerHTML,/Read-only connection/);
      assert.equal(api.getState().milestone,null);assert.equal(element('#whiteboard-title').textContent,'No milestone reported');
    });
    await t.test('milestone updates from the engine populate the shared whiteboard',()=>{
      receive({type:'milestone',milestone:{id:'real-milestone',title:'Ship the actual build',status:'in-progress',agentIds:['live']}});
      assert.equal(element('#whiteboard-title').textContent,'Ship the actual build');assert.match(element('#milestone-tasks').innerHTML,/Actual tests/);
      assert.equal(element('#milestone-progress').textContent,'Progress not reported');
      const before=api.getState();receive({type:'snapshot',agents:[],milestone:{id:'invalid'}});assert.deepEqual(api.getState(),before);
    });
    await t.test('repeated mode changes do not resubscribe or change real data',()=>{
      const before=api.getState();for(let i=0;i<20;i++)api.setSiegeMode(i%2===0);
      assert.deepEqual(api.getState(),before);assert.equal(unsubscribed,0);assert.equal(frames.size,1);
    });
    await t.test('live events reject old versions and malformed replacements',()=>{
      receive({type:'agent',agent:{id:'live',status:'idle',available:true,version:9}});assert.equal(api.getState().agents[0].status,'testing');
      receive({type:'snapshot',agents:[{id:'duplicate'},{id:'duplicate'}]});assert.equal(api.getState().agents[0].id,'live');
      receive({type:'agent',agent:{id:'live',status:'coding',version:11}});assert.equal(api.getState().agents[0].status,'coding');
    });
    await t.test('replacement connection ignores callbacks from a superseded connection',()=>{
      oldReceive=receive;api.connect({snapshot:[{id:'next',status:'waiting'}],subscribe(fn){receive=fn;return ()=>unsubscribed++;}});
      assert.equal(unsubscribed,1);oldReceive({type:'snapshot',agents:[]});assert.equal(api.getState().agents[0].id,'next');
    });
    await t.test('disconnect revokes availability and releases the subscription',()=>{
      receive({type:'disconnected'});assert.equal(unsubscribed,2);assert.equal(api.getState().agents[0].status,'disconnected');assert.equal(api.getState().agents[0].available,false);
      assert.equal(element('#source-badge').textContent,'ENGINE OFFLINE');
      receive({type:'snapshot',agents:[]});assert.equal(api.getState().agents.length,1);
    });
    await t.test('invalid new connection does not replace the current state',()=>{
      const before=api.getState();assert.throws(()=>api.connect({snapshot:[{}],subscribe(){return ()=>{};}}),/id/);assert.deepEqual(api.getState(),before);
      assert.throws(()=>api.setSiegeMode('true'),/boolean/);
    });
    await t.test('empty and error snapshots remain usable',()=>{
      api.connect({snapshot:[],subscribe(fn){receive=fn;return ()=>unsubscribed++;}});assert.match(element('#agent-detail').innerHTML,/No agents connected/);
      receive({type:'agent',agent:{id:'failed',status:'error',task:'Build failed',available:true}});assert.equal(element('#count-attention').textContent,1);assert.equal(element('#count-idle').textContent,0);
    });
  }finally{
    windowListeners.get('pagehide')?.();
    for(const [key,value]of Object.entries(original)){if(value===undefined)delete globalThis[key];else globalThis[key]=value;}
  }
});

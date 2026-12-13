import { ACTIVE, DEMO_AGENTS, DEMO_MILESTONE, behaviorFor, createEngineStore, milestoneAgents, readPreference, savePreference } from './engine.js';
import { WorldScene, agentColor } from './scene.js';
import { CombatAudio } from './audio.js';
import { OFFICE_THEMES, themeIds } from './themes.js';
import { startLive } from './live.js';

const $ = selector => document.querySelector(selector);
const escape = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const store = createEngineStore(DEMO_AGENTS,DEMO_MILESTONE);
const audio = new CombatAudio();
const preferenceKey = 'outpost.zombieSiege';
const viewPreferenceKey='outpost.viewMode';
const motionKey = 'outpost.reducedMotion';
let storage;
try { storage = window.localStorage; } catch { storage = null; }
function currentTheme(){ return OFFICE_THEMES[officeTheme] || OFFICE_THEMES['cartoon']; }
let siege = readPreference(storage, preferenceKey);
let viewMode=siege?'siege':'cartoon',officeTheme='cartoon';
try{
  const saved=storage?.getItem(viewPreferenceKey);
  if(saved==='siege'){viewMode='siege';officeTheme='cartoon';}
  else if(saved&&OFFICE_THEMES[saved]){viewMode=saved;officeTheme=saved;}
  else if(typeof saved==='string'&&saved){
    const legacyOffice=storage?.getItem('outpost.officeView');
    if(legacyOffice&&OFFICE_THEMES[legacyOffice]){viewMode=legacyOffice;officeTheme=legacyOffice;}
    else{viewMode='cartoon';officeTheme='cartoon';}
  }
  if(viewMode!=='siege'){officeTheme=viewMode;}
  else if(!OFFICE_THEMES[officeTheme]){officeTheme='cartoon';}
}catch{}
siege=viewMode==='siege';
const motionQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
let reducedMotion = readPreference(storage, motionKey) || motionQuery.matches;
let filter = 'all', source = 'demo', bridge = null, unsubscribeBridge = null;
let liveDemoServer = false;
let events = [], scene = null, toastTimer, paused = false, commandBusy = false;
const isAttention = a => ['waiting','error','blocked','unknown','disconnected'].includes(a.status);
const isAvailable = a => behaviorFor(a) === 'defending';
const statusText = a => ({ planning:'Planning', coding:'Coding', reviewing:'Reviewing', testing:'Testing', building:'Building', waiting:'Needs input', idle:'Available', break:'On break', completed:'Complete', error:'Error', blocked:'Blocked', disconnected:'Offline', unknown:'Unknown' }[a.status]);
const activityText = a => behaviorFor(a)==='working' ? ({testing:'Running tests',building:'Running build',reviewing:'Reviewing code',planning:'Planning next steps'}[a.status]||'Writing code') : isAvailable(a) ? siege ? 'East yard defense' : a.status==='break'?'Taking a break':'Ready for assignment' : isAttention(a) ? a.status==='waiting'?'Waiting for your input':'Check agent status' : 'At the workstation';
const pill = a => `<span class="status-pill ${behaviorFor(a)==='working'?'working':isAttention(a)?a.status==='error'?'error':'attention':''}"><i></i>${escape(statusText(a))}</span>`;

function toast(message) {
  $('#toast').textContent = message; $('#toast').hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { $('#toast').hidden = true; }, 4200);
}
function addEvent(name, message) {
  events.unshift({ name, message, time: new Date() }); events = events.slice(0, 30); renderEvents();
}
function renderEvents() {
  $('#activity-feed').innerHTML = events.slice(0, 4).map(e => `<div class="activity-row"><span class="event-icon">↳</span><span><strong>${escape(e.name)}</strong> ${escape(e.message)}</span><time>${e.time.toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'})}</time></div>`).join('') || '<div class="empty-state">No recent events.</div>';
}
function render(state = store.getState()) {
  const theme = currentTheme();
  const { agents, selectedId } = state;
  const active = agents.filter(a => ACTIVE.has(a.status)).length;
  const available = agents.filter(isAvailable).length;
  const attention = agents.filter(isAttention).length;
  const online = agents.filter(a=>!['disconnected','unknown'].includes(a.status)).length;
  $('#count-total').innerHTML = `${online} <small>/ ${agents.length}</small>`;
  $('#count-active').textContent = active;
  $('#count-idle').textContent = available;
  $('#count-attention').textContent = attention;
  $('#crew-count').textContent = String(agents.length).padStart(2,'0');
  $('#attention-button').disabled = attention===0;
  $('#attention-button').textContent = attention ? 'View request ↗' : 'All clear ✓';
  $('#source-badge').textContent = source==='demo'?'LOCAL DEMO':source==='live'?(liveDemoServer?'OFFICE DEMO':'ENGINE CONNECTED'):'ENGINE OFFLINE';
  $('#footer-status').textContent = source==='demo'?'Local preview · sample agent data':source==='live'?(liveDemoServer?'Office demo data':'Connected development engine · live agent data'):'Engine disconnected · awaiting reconnection';
  $('#activity-note').textContent = source==='demo'?'Demo events · no engine connected':source==='live'?'Development engine events':'Connection closed';
  $('#load-demo').hidden = source==='live';
  $('#connection-explanation').textContent = source==='live'?'This view is connected to your development engine. Agent actions are sent to the connected engine. Siege combat remains a local visual simulation.':'This standalone preview uses sample agents. Actions marked “demo” change sample data only. Connect a development engine through the documented window.siegeEngine adapter to display real work.';
  const shown = agents.filter(a => filter==='all'||filter==='working'&&ACTIVE.has(a.status)||filter==='available'&&isAvailable(a)||filter==='attention'&&isAttention(a));
  $('#agent-grid').innerHTML = shown.map(a => {
    const i=agents.findIndex(b=>b.id===a.id),color=agentColor(i);
    return `<button class="agent-card ${a.id===selectedId?'selected':''}" data-agent="${escape(a.id)}" aria-pressed="${a.id===selectedId}" aria-label="${escape(a.name)}, ${escape(statusText(a))}, ${escape(activityText(a))}"><span class="agent-avatar" style="--agent-color:${color};--agent-bg:${color}20">${escape(a.name.slice(0,2).toUpperCase())}</span>${pill(a)}<h3>${escape(a.name)}</h3><p>${escape(a.role)}</p><span class="card-activity"><i></i>${escape(activityText(a))}</span></button>`;
  }).join('') || '<div class="empty-state">No agents in this view.</div>';
  renderDetail(agents.find(a=>a.id===selectedId), agents);
  renderWhiteboard(state);
  scene?.setAgents(agents.slice(0,12),selectedId);
  $('#world-canvas').setAttribute('aria-label',`${siege?'2D office under zombie siege':theme.ariaName}: ${active} agents working, ${available} ${siege?'defending':'available'}, ${attention} needing attention. Click an agent or desk to inspect it, or open the milestone whiteboard. Keyboard users can use the roster and whiteboard button below.`);
  if(agents.length>12) $('#scene-caption').textContent='Showing 12 agents · full crew available below';
}
function goOffice(){
  try { storage?.setItem('studioEnvironment','classic'); storage?.setItem('officeView','office'); } catch {}
  try{
    const search = (typeof window!=='undefined'&&window.location&&typeof window.location.search==='string')?window.location.search:'';
    const params = new URLSearchParams(search);
    params.delete('view');
    const qs = params.toString();
    const url = '/' + (qs?`?${qs}`:'');
    if(window.location) window.location.href = url;
  }catch{}
}
function buildViewOptions(){
  const select = $('#view-select');
  if(!select) return;
  select.innerHTML = '';
  const add = (value,label)=>{
    const opt = (typeof document!=='undefined'&&document.createElement)?document.createElement('option'):{value,label,textContent:label};
    opt.value = value; opt.textContent = label;
    if(opt.label!==undefined) opt.label = label;
    select.appendChild?select.appendChild(opt):null;
    return opt;
  };
  add('original','Original office');
  for(const id of themeIds()) add(id, OFFICE_THEMES[id].label);
  add('siege','Zombie siege');
  select.value = viewMode;
}
function chooseView(mode,announce=false){
  if(mode==='original'){ goOffice(); return; }
  if(mode!=='siege'&&!OFFICE_THEMES[mode])throw new TypeError('Unknown view mode.');
  if(mode==='siege'&&!scene)throw new Error('The scene renderer is unavailable.');
  viewMode=mode;siege=mode==='siege';if(!siege)officeTheme=mode;
  savePreference(storage,preferenceKey,siege);
  try{storage?.setItem(viewPreferenceKey,mode);}catch{}
  applyMode(announce);
}
function renderWhiteboard(state){
  const milestone=state.milestone,linked=milestoneAgents(state);
  $('#whiteboard-title').textContent=milestone?.title||'No milestone reported';
  $('#whiteboard-summary').textContent=milestone?`${linked.length} linked assignments · View whiteboard ↗`:'Open whiteboard ↗';
  $('#milestone-title').textContent=milestone?.title||'No milestone reported';
  $('#milestone-description').textContent=milestone?.description||'The connected engine can report its current milestone here.';
  $('#milestone-source').textContent=source==='demo'?'SAMPLE MILESTONE':source==='live'?'ENGINE MILESTONE':'LAST REPORTED MILESTONE · OFFLINE';
  $('#milestone-state').textContent=milestone?({'planned':'Planned','in-progress':'In progress','blocked':'Blocked','completed':'Completed'}[milestone.status]):'Awaiting engine data';
  $('#milestone-progress').textContent=milestone?.progress!==null&&milestone?.progress!==undefined?`${milestone.progress}% reported progress`:'Progress not reported';
  $('#milestone-tasks').innerHTML=linked.map(a=>`<button class="board-task ${a.id===state.selectedId?'selected':''}" data-board-agent="${escape(a.id)}"><span class="board-check ${a.status==='completed'?'done':''}">${a.status==='completed'?'✓':isAttention(a)?'!':'○'}</span><span><strong>${escape(a.task)}</strong><small>${escape(a.name)} · ${escape(statusText(a))}</small></span><span>↗</span></button>`).join('')||'<p class="board-empty">No agent assignments are linked to this milestone yet.</p>';
  scene?.setMilestone(milestone,linked.length);
}
function openWhiteboard(){if(!$('#whiteboard-dialog').open)$('#whiteboard-dialog').showModal();}
function primaryAction(a) {
  if(isAvailable(a)) return {command:'assign',label:'Assign next task'};
  if(a.status==='waiting') return {command:'resolve-input',label:'Respond to request'};
  if(['error','blocked'].includes(a.status))return {command:'retry',label:'Review & retry'};
  if(ACTIVE.has(a.status))return {command:'complete',label:source==='demo'?'Complete sample task':'Open task'};
  return {command:'open-task',label:'Open task'};
}
function renderDetail(a,agents) {
  if(!a){$('#agent-detail').innerHTML='<div class="empty-state">No agents connected. The scene is ready for your team.</div>';return;}
  const i=agents.findIndex(b=>b.id===a.id),color=agentColor(i),action=primaryAction(a);
  const liveCommand=source==='live'&&action.command==='complete'?'open-task':action.command;
  const canCommand=source==='demo'||source==='live'&&typeof bridge?.command==='function';
  $('#agent-detail').innerHTML=`<div class="detail-identity"><span class="agent-avatar" style="--agent-color:${color};--agent-bg:${color}20">${escape(a.name.slice(0,2).toUpperCase())}</span><div><h3>${escape(a.name)}</h3><span class="detail-role">${escape(a.role)}</span></div></div><div class="detail-status">${pill(a)}</div><div class="detail-label">CURRENT TASK</div><h3 class="task-title">${escape(a.task)}</h3><p class="task-detail">${escape(a.detail||activityText(a))}</p>${a.progress!==null?`<div class="progress-heading"><span>${source==='demo'?'Sample progress':'Task progress'}</span><span>${a.progress}%</span></div><div class="progress-track" role="progressbar" aria-label="Task progress" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${a.progress}"><span style="width:${a.progress}%"></span></div>`:''}<hr class="detail-divider"><div class="detail-label">RECENT OUTPUT</div><pre class="mini-log">${escape(a.logs.slice(-3).join('\n')||'No output reported.')}</pre><button class="primary-button" data-command="${liveCommand}" ${!canCommand||commandBusy?'disabled':''}>${escape(action.label)}${source==='demo'?' · demo':''} ↗</button>${source==='demo'?`<button class="secondary-button" data-command="${isAvailable(a)?'resume':'break'}">${isAvailable(a)?'Return to coding':'Send on break'} · demo</button><p class="demo-label">Sample data. These controls simulate development events.</p>`:!canCommand?'<p class="demo-label">Read-only connection. Task commands require an engine command handler.</p>':''}`;
}
function applyMode(announce = false) {
  const theme = currentTheme();
  document.body.classList.toggle('siege-mode',siege);
  $('#siege-toggle').checked=siege;
  const select=$('#view-select');
  if(select) select.value=viewMode;
  $('#mode-description').textContent=siege?`On · Switch off for ${theme.label.toLowerCase()}`:theme.toggleText;
  $('#world-kicker').textContent=siege?'ZOMBIE SIEGE VIEW':theme.kicker;
  $('#world-title').textContent=siege?'The office, under siege':theme.title;
  $('#view-mode-button').textContent=siege?`← Back to ${theme.label.toLowerCase()}`:'Try zombie siege →';
  $('#available-label').textContent=siege?'On perimeter duty':'Available agents';
  $('#idle-note').textContent=siege?'Local defense activity':'Ready to help';
  $('#legend-idle-label').textContent=siege?'Defending':'Available';
  $('#siege-overlay').hidden=!siege;
  $('#scene-location').textContent=siege?'OFFICE 01 / EAST DEFENSE YARD':'OFFICE 01 / DEVELOPMENT FLOOR';
  $('#scene-time').textContent=siege?'DUSK / LOCAL SIMULATION':'LOCAL ENVIRONMENT';
  $('#scene-caption').textContent=siege?'Off-duty crew fights outside · zombies approach from the east.':'Your team, together on the office floor.';
  try{scene?.setTheme(officeTheme);}catch{}
  scene?.setMode(siege);scene?.setPaused(paused);render();
  if(announce)toast(siege?'Zombie Siege enabled. Available agents are on defense.':`Back to the ${theme.label.toLowerCase()}. Tasks and milestone are preserved.`);
}
function handleSceneFailure() {
  scene=null;siege=false;viewMode='cartoon';officeTheme='cartoon';savePreference(storage,preferenceKey,false);
  try{storage?.setItem(viewPreferenceKey,'cartoon');}catch{}
  applyMode();
  $('#siege-toggle').disabled=true;
  $('#scene-caption').textContent='Scene unavailable. Agent roster and task controls remain active.';
  toast('The scene could not load. Development controls are still available.');
}
try {
  scene = new WorldScene($('#world-canvas'), {onSelect:id=>{store.select(id);const a=store.getState().agents.find(a=>a.id===id);$('#selection-status').textContent=a?`Selected ${a.name}. ${a.task}. Details are in the agent inspector.`:'';},onWhiteboard:openWhiteboard,onError:handleSceneFailure,onSound:type=>audio.play(type),onAudioState:active=>audio.setActive(active),reducedMotion});
  if(scene.disposed){scene=null;handleSceneFailure();}
} catch {handleSceneFailure();}

store.subscribe(render);
$('#siege-toggle').addEventListener('change',event=>{
  chooseView(event.target.checked?'siege':officeTheme,true);
});
$('#view-select').addEventListener('change',event=>chooseView(event.target.value,true));
$('#view-mode-button').addEventListener('click',()=>{
  chooseView(siege?officeTheme:'siege',true);
});
$('#open-whiteboard').addEventListener('click',openWhiteboard);
$('#close-whiteboard').addEventListener('click',()=>$('#whiteboard-dialog').close());
$('#milestone-tasks').addEventListener('click',event=>{
  const button=event.target.closest('[data-board-agent]');if(!button)return;
  store.select(button.dataset.boardAgent);$('#whiteboard-dialog').close();
  $('#detail-title').scrollIntoView({behavior:reducedMotion?'instant':'smooth',block:'nearest'});
});
$('#agent-grid').addEventListener('click',event=>{const button=event.target.closest('[data-agent]');if(button)store.select(button.dataset.agent);});
document.querySelectorAll('[data-filter]').forEach(button=>button.addEventListener('click',()=>{
  filter=button.dataset.filter;
  document.querySelectorAll('[data-filter]').forEach(b=>{b.classList.toggle('selected',b===button);b.setAttribute('aria-pressed',String(b===button));});
  render();
}));
$('#attention-button').addEventListener('click',()=>{
  const target=store.getState().agents.find(isAttention);if(target){store.select(target.id);$('#detail-title').scrollIntoView({behavior:reducedMotion?'instant':'smooth',block:'nearest'});}
});
$('#pause-scene').addEventListener('click',()=>{
  paused=!paused;scene?.setPaused(paused);
  $('#pause-scene').setAttribute('aria-pressed',String(paused));
  $('#pause-scene').setAttribute('aria-label',paused?'Resume scene animation':'Pause scene animation');
  $('#pause-scene').title=paused?'Resume scene animation':'Pause scene animation';
  $('#pause-scene').textContent=paused?'▶':'Ⅱ';
});
function syncMotion(){scene?.setReducedMotion(reducedMotion);$('#motion-button').setAttribute('aria-pressed',String(reducedMotion));}
function syncSoundButton(){
  const enabled=audio.enabled;
  $('#sound-toggle').setAttribute('aria-pressed',String(enabled));
  $('#sound-toggle').setAttribute('aria-label',enabled?'Mute sound effects':'Enable sound effects');
  $('#sound-toggle').title=enabled?'Sound on · click to mute':'Sound off · click to enable';
  $('#sound-toggle').innerHTML=`<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11 5 6 9H3v6h3l5 4Z"/>${enabled?'<path d="M15 8a6 6 0 0 1 0 8m3-11a10 10 0 0 1 0 14"/>':'<path d="m16 9 5 6m0-6-5 6"/>'}</svg>`;
}
let soundRequest=0;
$('#sound-toggle').addEventListener('click',async()=>{
  const request=++soundRequest;
  try{
    await audio.setEnabled(!audio.requested);
    if(request!==soundRequest)return;
    syncSoundButton();toast(audio.enabled?'Sound effects enabled.':'Sound effects muted.');
  }catch(error){syncSoundButton();toast(error.message||'Sound could not be enabled.');}
});
$('#motion-button').addEventListener('click',()=>{reducedMotion=!reducedMotion;savePreference(storage,motionKey,reducedMotion);syncMotion();toast(reducedMotion?'Reduced motion enabled. Agent status stays live.':'Scene motion enabled.');});
motionQuery.addEventListener('change',event=>{reducedMotion=event.matches||readPreference(storage,motionKey);syncMotion();});
$('#about-button').addEventListener('click',()=>$('#about-dialog').showModal());
$('#close-about').addEventListener('click',()=>$('#about-dialog').close());
$('#load-demo').addEventListener('click',()=>{disconnectBridge();source='demo';liveDemoServer=false;events=[];store.replaceSnapshot(DEMO_AGENTS,DEMO_MILESTONE);addEvent('Workspace','loaded sample agents.');$('#about-dialog').close();});

async function runCommand(command) {
  const a=store.getState().agents.find(agent=>agent.id===store.getState().selectedId);
  if(!a||commandBusy)return;
  if(source==='demo') {
    const changes = command==='break'?{status:'break',available:true,task:'On a scheduled break',detail:'Ready to return when work is assigned.',progress:null}:
      command==='complete'?{status:'completed',available:true,task:'Sample task completed',detail:'Result is ready. Agent is available for work.',progress:100}:
      {status:'coding',available:false,task:command==='resolve-input'?'Build the confirmed release target':'Build the inventory system',detail:'Implementing the next development task.',progress:8};
    store.updateAgent({...a,...changes,version:(a.version||0)+1,logs:[...a.logs,`Demo: ${command}`]});
    addEvent(a.name,command==='break'?'started a break.':command==='complete'?'completed a sample task.':'returned to development.');
    toast(command==='complete'?'Sample task completed. Agent is now available.':command==='break'?'Agent is on break.': 'Agent returned to coding immediately.');
    return;
  }
  if(source!=='live'||typeof bridge?.command!=='function')return;
  commandBusy=true;render();
  try {await bridge.command({type:command,agentId:a.id});toast('Request sent to the development engine.');}
  catch(error){toast(`Engine request failed: ${error.message||'Please try again.'}`);}
  finally{commandBusy=false;render();}
}
$('#agent-detail').addEventListener('click',event=>{const button=event.target.closest('[data-command]');if(button)runCommand(button.dataset.command);});

let connectionGeneration=0;
function disconnectBridge() {
  connectionGeneration++;
  const cleanup=unsubscribeBridge;unsubscribeBridge=null;bridge=null;
  try{cleanup?.();}catch{toast('The engine connection reported a cleanup error.');}
}
function acceptEvent(event) {
  try {
    if(event?.type==='snapshot')store.replaceSnapshot(event.agents,event.milestone===undefined?store.getState().milestone:event.milestone);
    else if(event?.type==='milestone')store.setMilestone(event.milestone);
    else if(event?.type==='agent'){
      if(store.updateAgent(event.agent))addEvent(event.agent.name||event.agent.id,`reported ${statusText(store.getState().agents.find(a=>a.id===event.agent.id))}.`);
    }else if(event?.type==='disconnected')window.siegeEngine.disconnect();
  }catch(error){toast(`Invalid engine update: ${error.message}`);}
}
window.siegeEngine = Object.freeze({
  connect(connection) {
    if(!connection||!Array.isArray(connection.snapshot)||typeof connection.subscribe!=='function')throw new TypeError('connect requires snapshot (array) and subscribe (function).');
    // Validate the entire replacement before changing the existing connection.
    createEngineStore(connection.snapshot,connection.milestone??null);
    disconnectBridge();
    const generation=connectionGeneration;
    source='live';bridge=connection;events=[];store.replaceSnapshot(connection.snapshot,connection.milestone??null);
    try {
      const cleanup=connection.subscribe(event=>{if(generation===connectionGeneration)acceptEvent(event);});
      if(typeof cleanup!=='function')throw new TypeError('subscribe must return an unsubscribe function.');
      if(generation!==connectionGeneration){cleanup();return;}
      unsubscribeBridge=cleanup;addEvent('Engine','connected. Live agent state is synchronized.');
    }catch(error){window.siegeEngine.disconnect();throw error;}
  },
  disconnect() {
    disconnectBridge();source='disconnected';
    store.replaceSnapshot(store.getState().agents.map(a=>({...a,status:'disconnected',available:false,detail:'Connection lost. Reconnect with a fresh engine snapshot.'})));
    addEvent('Engine','disconnected. Agent availability is unknown.');
  },
  getState:()=>store.getState(),
  setSiegeMode(enabled) {if(typeof enabled!=='boolean')throw new TypeError('enabled must be a boolean.');chooseView(enabled?'siege':officeTheme);},
  getSiegeMode:()=>siege,
  setViewMode:mode=>chooseView(mode),
  getViewMode:()=>viewMode,
});
window.addEventListener('pagehide',()=>{scene?.destroy();audio.destroy();disconnectBridge();});
window.addEventListener('pageshow',event=>{if(event.persisted)location.reload();});
addEvent('Atlas','is implementing item-slot interactions.');
addEvent('Flint','started a scheduled break.');
addEvent('Byte','needs input on the release target.');
buildViewOptions();
(function deepLink(){
  try{
    const search=(typeof window!=='undefined'&&window.location&&typeof window.location.search==='string')?window.location.search:'';
    if(!search) return;
    const params=new URLSearchParams(search);
    if(!params.has('view')) return;
    const v=params.get('view');
    if(v==='original'){ goOffice(); return; }
    if(v==='siege'||OFFICE_THEMES[v]){ chooseView(v); return; }
  }catch{}
})();
function applyBranding(game){
  try{
    const name=(typeof game==='string'&&game.trim())?game.trim():'';
    const label=$('#game-name');
    if(label) label.textContent=name||'Workspace';
    if(typeof document!=='undefined'&&'title' in document){
      document.title=name?`${name} · Office themes`:'Office themes';
    }
  }catch{}
}
syncMotion();syncSoundButton();applyMode();applyBranding('');
try{
  startLive(window.siegeEngine,{onSource:(s,game)=>{liveDemoServer=(s==='demo-server');applyBranding(game);render();}});
}catch{}

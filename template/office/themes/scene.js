import { behaviorFor } from './engine.js';
import { CombatSimulation, FALL_DURATION, corpseOpacity } from './combat.js';
import { OFFICE_THEMES } from './themes.js';
import { moveCrew, poseFor, siegePosition, shortLabel } from './crew.js';
import { drawWorker, drawZombie } from './pixel-crew.js';

const COLORS = ['#aec3e1', '#c6b0d4', '#e0c387', '#c99573', '#a9c88c', '#8abcb0'];
export const agentColor = i => COLORS[i % COLORS.length];
const STATIONS = [[226, 161], [390, 161], [554, 161], [226, 274], [390, 274], [554, 274]];
// Off-duty layout in office modes: 2-column grid inside the lounge (x 615-758,
// y 105-359), then overflow onto the open floor strip below the second desk row.
// Spacing keeps each 46x57 hit box, 54x14 nameplate and speech bubble clear and
// stays inside the 140-762 x 97-365 office floor for up to 12 off-duty agents.
const OFF_DUTY_LOUNGE = [[660, 142], [720, 142], [660, 208], [720, 208], [660, 274], [720, 274], [660, 340], [720, 340]];
const OFF_DUTY_OVERFLOW = [[230, 340], [330, 340], [430, 340], [530, 340]];
export function offDutyPos(i) {
  if (i < OFF_DUTY_LOUNGE.length) return OFF_DUTY_LOUNGE[i];
  const j = i - OFF_DUTY_LOUNGE.length;
  if (j < OFF_DUTY_OVERFLOW.length) return OFF_DUTY_OVERFLOW[j];
  return OFF_DUTY_OVERFLOW[j % OFF_DUTY_OVERFLOW.length];
}

// The office uses screen-space coordinates: horizontal rows, vertical walls,
// and front-facing pixel characters. Both modes share the exact same floor plan.
export class WorldScene {
  constructor(canvas, { onSelect, onWhiteboard, onError, onSound, onAudioState, reducedMotion = false } = {}) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    if (!this.ctx) throw new Error('Canvas is unavailable.');
    this.onSelect = onSelect;
    this.onWhiteboard=onWhiteboard;this.milestone=null;this.milestoneTaskCount=0;this.hoveredId=null;
    this.onError = onError;
    this.onSound=onSound;this.onAudioState=onAudioState;
    this.agents = [];
    this.crew = new Map();
    this.seats = new Map();
    this.themeId = 'cartoon';
    this.theme = OFFICE_THEMES['cartoon'];
    this.siege = false;
    this.paused = false;
    this.reducedMotion = reducedMotion;
    this.time = 0;
    this.lastTime = null;
    this.frame = null;
    this.hitAreas = [];
    this.combat = new CombatSimulation();
    this.combat.clear();
    this.disposed = false;
    this.visibility = () => this.refresh();
    this.click = event => {
      const target=this.targetAt(event);
      if(target?.type==='whiteboard')this.onWhiteboard?.();
      else if(target){
        const person=this.crew.get(target.id);
        if(person&&!this.reducedMotion)person.greetUntil=this.time+1.35;
        this.onSelect?.(target.id);
      }
    };
    this.pointerMove=event=>{
      const target=this.targetAt(event),id=target?.id??null;
      if(canvas.style)canvas.style.cursor=target?'pointer':'default';
      const agent=this.agents.find(a=>a.id===id);
      canvas.title=target?.type==='whiteboard'?'Open milestone whiteboard':agent?`${agent.name} · ${agent.status}. Click to inspect task and output.`:'Click an agent, desk, or the milestone whiteboard.';
      if(id!==this.hoveredId){this.hoveredId=id;this.safeDraw();}
    };
    this.pointerLeave=()=>{if(this.hoveredId){this.hoveredId=null;this.safeDraw();}};
    canvas.addEventListener('click', this.click);
    canvas.addEventListener('mousemove',this.pointerMove);canvas.addEventListener('mouseleave',this.pointerLeave);
    document.addEventListener('visibilitychange', this.visibility);
    this.resizeObserver = new ResizeObserver(() => this.refresh());
    this.resizeObserver.observe(canvas);
    this.refresh();
  }
  targetAt(event){
    if(!this.scale)return null;
    const box=this.canvas.getBoundingClientRect(),x=(event.clientX-box.left-this.offsetX)/this.scale,y=(event.clientY-box.top-this.offsetY)/this.scale;
    return [...this.hitAreas].reverse().find(a=>Math.abs(a.x-x)<a.w/2&&Math.abs(a.y-y)<a.h/2)||null;
  }
  setMilestone(milestone,taskCount=0){this.milestone=milestone;this.milestoneTaskCount=taskCount;this.refresh();}
  stationFor(i) {
    const [x,y]=this.agents.length>6?[205+(i%4)*113,147+Math.floor(i/4)*83]:STATIONS[i%6];
    return {x,y:y+47};
  }
  syncCombat(){if(this.siege)this.combat.syncAgents(this.agents,i=>this.stationFor(i),{instant:this.reducedMotion});}
  setMode(siege) {
    if(this.siege!==siege){
      this.siege=siege;this.time=0;this.crew.clear();
      if(siege){this.combat.reset();this.syncCombat();}else this.combat.clear();
    }
    this.refresh();
  }
  setAgents(agents, selectedId) {
    for (const id of this.crew.keys()) if (!agents.some(a=>a.id===id)) this.crew.delete(id);
    const resting = agents.filter(a=>behaviorFor(a)==='defending');
    for (const id of this.seats.keys()) if (!resting.some(a=>a.id===id)) this.seats.delete(id);
    const occupied = new Set(this.seats.values());
    for (const agent of resting) {
      if (this.seats.has(agent.id)) continue;
      let seat = 0;
      while (occupied.has(seat)) seat++;
      occupied.add(seat);
      this.seats.set(agent.id,seat);
    }
    if (selectedId !== this.selectedId && this.crew.has(selectedId) && !this.reducedMotion)
      this.crew.get(selectedId).greetUntil = this.time + 1.35;
    this.agents = agents;
    this.selectedId = selectedId;
    if(this.hoveredId!=='whiteboard'&&!agents.some(a=>a.id===this.hoveredId))this.hoveredId=null;
    this.syncCombat();
    this.refresh();
  }
  setTheme(id) {
    if (!OFFICE_THEMES[id]) throw new TypeError('Unknown office theme.');
    this.themeId = id; this.theme = OFFICE_THEMES[id]; this.refresh();
  }
  setPaused(paused) { this.paused = paused; this.refresh(); }
  setReducedMotion(value) { this.reducedMotion = value; this.syncCombat();this.refresh(); }
  refresh() {
    if (this.disposed) return;
    this.onAudioState?.(this.siege&&!this.paused&&!this.reducedMotion&&!document.hidden);
    cancelAnimationFrame(this.frame);
    this.frame = null;
    this.lastTime = null;
    this.safeDraw();
    if (!this.paused && !this.reducedMotion && !document.hidden && !this.disposed) this.frame = requestAnimationFrame(now => this.tick(now));
  }
  tick(now) {
    if (this.disposed||this.paused||this.reducedMotion||document.hidden) return;
    if (this.lastTime !== null) {
      const dt=Math.min(now-this.lastTime,50)/1000;
      this.time+=dt;
      if(this.siege){this.combat.step(dt);for(const sound of this.combat.drainEvents())this.onSound?.(sound);}
    }
    this.lastTime = now;
    if (this.safeDraw()) this.frame = requestAnimationFrame(next => this.tick(next));
  }
  safeDraw() {
    try { this.draw(); return true; }
    catch (error) { this.destroy(); this.onError?.(error); return false; }
  }
  destroy() {
    this.disposed = true;
    cancelAnimationFrame(this.frame);
    this.resizeObserver?.disconnect();
    this.canvas.removeEventListener('click', this.click);
    this.canvas.removeEventListener('mousemove',this.pointerMove);this.canvas.removeEventListener('mouseleave',this.pointerLeave);
    document.removeEventListener('visibilitychange', this.visibility);
    this.combat.clear();
    this.onAudioState?.(false);
  }
  rect(x,y,w,h,color) {
    this.ctx.fillStyle=color;
    this.ctx.fillRect(Math.round(x),Math.round(y),w,h);
  }
  outline(x,y,w,h,color,width=1) {
    this.ctx.strokeStyle=color;this.ctx.lineWidth=width;
    this.ctx.strokeRect(Math.round(x)+.5,Math.round(y)+.5,w,h);
  }
  text(value,x,y,color,size=9,align='center') {
    const c=this.ctx;c.fillStyle=color;c.font=`600 ${size}px ui-monospace, monospace`;
    c.textAlign=align;c.fillText(value,Math.round(x),Math.round(y));
  }
  draw() {
    const c=this.ctx,box=this.canvas.getBoundingClientRect();
    if(!box.width||!box.height)return;
    const dpr=Math.min(window.devicePixelRatio||1,2);
    if(this.canvas.width!==Math.round(box.width*dpr)||this.canvas.height!==Math.round(box.height*dpr)){
      this.canvas.width=Math.round(box.width*dpr);this.canvas.height=Math.round(box.height*dpr);
    }
    c.setTransform(dpr,0,0,dpr,0,0);c.clearRect(0,0,box.width,box.height);
    c.imageSmoothingEnabled=!this.siege;
    const worldWidth=this.siege?1100:780,worldHeight=this.siege?470:390;
    this.scale=Math.min(box.width/worldWidth,box.height/worldHeight);
    this.offsetX=box.width/2-(this.siege?550:450)*this.scale;
    this.offsetY=box.height/2-(this.siege?235:237)*this.scale;
    c.translate(this.offsetX,this.offsetY);c.scale(this.scale,this.scale);
    this.rect(-900,-450,2700,1350,this.siege?'#202a27':this.theme.background);
    if(this.siege){this.exterior();this.combatYard();this.office();}else this.theme.drawOffice(this);
    this.hitAreas=[];
    const people=[];
    this.agents.forEach((agent,i)=>{
      const home=this.stationFor(i),x=home.x,y=home.y-47;
      if(this.siege)this.desk(x,y,agent,i);else this.theme.drawDesk(this,x,y,agent,agentColor(i));
      this.hitAreas.push({id:agent.id,x,y:y+12,w:88,h:64});
      const behavior=behaviorFor(agent);
      let ax=x,ay=y+47;
      if(!this.siege && behavior==='defending') [ax,ay]=offDutyPos(this.seats.get(agent.id)??0);
      const defender=this.combat.defenders.get(agent.id);
      const p=this.siege ? siegePosition(this,agent,home,defender)
        : moveCrew(this.crew,agent,{x:ax,y:ay},this.time,this.reducedMotion);
      people.push({agent,i,x:p.x,y:p.y,behavior,defender});
    });
    // The exit path runs along the viewer's side of the front wall.
    if(this.siege)this.frontWall();
    people.sort((a,b)=>a.y-b.y).forEach(p=>{
      if(this.siege)this.person(p.x,p.y,p.agent,p.i,p.behavior,p.defender);
      else this.theme.drawPerson(this,p.x,p.y,p.agent,p.i,p.behavior,agentColor(p.i));
    });
    this.whiteboard();
    if(!this.siege)this.theme.drawFront(this);
    if(this.siege){
      this.renderCombat();
      this.text('OFF-DUTY CREW → EAST COMBAT YARD',450,433,'#c4c49d',8);
    }else{
      const bg=this.theme.background||'#d5e6d8';
      let dark=false;
      const m=/^#([0-9a-f]{6})$/i.exec(bg);
      if(m){
        const r=parseInt(m[1].slice(0,2),16),g=parseInt(m[1].slice(2,4),16),b=parseInt(m[1].slice(4,6),16);
        dark=(0.299*r+0.587*g+0.114*b)<128;
      }
      this.text(this.theme.tagline||'A LITTLE OFFICE. BIG IDEAS.',450,416,dark?'#c8d8e6':'#65866b',8);
    }
  }
  whiteboard(){
    const x=286,y=63,w=300,h=63,c=this.ctx;
    this.rect(x+2,y+4,w,h,'#3a564333');
    if(this.siege){this.rect(x,y,w,h,'#9ba894');this.rect(x+4,y+4,w-8,h-8,'#eff1df');}
    else{c.beginPath();c.roundRect(x,y,w,h,5);c.fillStyle='#f8f8e8';c.fill();c.strokeStyle='#93ad93';c.lineWidth=4;c.stroke();}
    this.text(this.milestone?`CURRENT MILESTONE · ${this.milestone.status.replaceAll('-',' ').toUpperCase()}`:'CURRENT MILESTONE',x+12,y+16,'#57745b',8,'left');
    const title=this.milestone?.title||'Awaiting engine milestone';
    this.text(title.length>42?`${title.slice(0,41)}…`:title,x+12,y+35,'#315d47',10,'left');
    this.text(`${this.milestoneTaskCount} linked assignments  ·  click to open`,x+12,y+50,'#7b8969',8,'left');
    this.rect(x+10,y+h-2,w-20,4,'#a2b49a');this.rect(x+w-42,y+h-5,16,3,'#76986d');this.rect(x+w-64,y+h-5,15,3,'#ba8b69');
    if(this.hoveredId==='whiteboard')this.outline(x-2,y-2,w+4,h+4,'#d9ba67',2);
    this.hitAreas.push({id:'whiteboard',type:'whiteboard',x:x+w/2,y:y+h/2,w:w+4,h:h+4});
  }
  exterior(){
    // Straight paths and a rectangular building keep the office view entirely 2D.
    this.rect(76,59,748,334,'#1b282460');
    this.rect(107,54,686,342,this.siege?'#39443a':'#405646');
    for(let x=110;x<790;x+=17)for(let y=57;y<395;y+=17){
      if((x+y)%3===0)this.rect(x,y,2,2,'#8da17a20');
    }
    this.rect(110,378,680,18,'#626d5b');
    for(let x=111;x<790;x+=34)this.rect(x,378,1,18,'#424f43');
    this.rect(420,396,60,11,'#747d67');
    if(!this.siege){
      [[91,136],[803,136],[91,299],[803,299]].forEach(([x,y])=>this.tree(x,y));
      this.rect(110,390,287,4,'#90a478');this.rect(502,390,288,4,'#90a478');
      return;
    }
    this.rect(113,402,277,2,'#c8b57650');this.rect(510,402,277,2,'#c8b57650');
    this.crate(78,76);
    // Exterior spotlights and red warning lamps are local scene effects.
    this.rect(128,64,13,6,'#efce84');this.rect(759,64,13,6,'#efce84');
    this.rect(117,70,35,6,'#efce8420');this.rect(748,70,35,6,'#efce8420');
  }
  office(){
    this.rect(131,72,642,308,'#111d1a');
    this.rect(139,94,622,273,'#969c86');
    // Orthogonal floor tiles, with a slightly darker corridor to the break room.
    for(let x=141;x<760;x+=28)for(let y=96;y<367;y+=27){
      this.rect(x,y,26,25,((x-141)/28+(y-96)/27)%2?'#a7ad96':'#a2a890');
      this.rect(x,y,26,1,'#bec1a249');
    }
    this.rect(612,97,147,267,'#7c8f7c');
    for(let y=99;y<365;y+=19)this.rect(614,y,143,1,'#627b6950');
    // The upper wall shows windows, shelves, and an office clock.
    this.rect(132,70,640,30,'#647c72');
    this.rect(132,70,640,5,'#a7b9a1');
    this.rect(140,96,622,5,'#455e55');
    this.rect(132,99,9,268,'#71877a');this.rect(762,99,10,268,'#71877a');
    this.window(180,78);
    this.rect(651,76,26,20,'#d4d3ae');this.rect(654,79,20,14,'#354f48');
    this.text('09:41',664,89,'#c1d4ae',7);
    this.rect(704,76,31,19,this.siege?'#6e493b':'#455f51');
    this.text(this.siege?'!':'GC',720,90,this.siege?'#f0bc83':'#d0dcb9',11);
    this.text('BREAK ROOM',686,119,'#d4dfbd',8);
    // Low partition and an open doorway preserve a familiar office floor plan.
    this.rect(610,103,5,78,'#4f695a');this.rect(610,243,5,119,'#4f695a');
    this.rect(615,103,2,78,'#b4c3a2');this.rect(615,243,2,119,'#b4c3a2');
    this.lounge();
    this.plant(156,120);this.plant(746,346);
    this.cabinet(152,239);
    // A central rug and a coat rack add office detail without shifting desks.
    this.rect(335,326,105,29,'#718b7b');this.outline(339,330,97,21,'#b5c6a080');
    this.text('MAKE / BUILD / SHIP',387,344,'#d1dabe',6);
    this.rect(738,148,3,33,'#384d42');this.rect(728,153,23,3,'#425b4b');
    this.rect(728,155,8,15,'#b5b391');this.rect(743,155,7,14,'#8b9e88');
  }
  window(x,y){
    this.rect(x-3,y-2,86,21,'#3c554d');this.rect(x,y,80,15,this.siege?'#304941':'#9cbeb0');
    this.rect(x+3,y+3,34,2,'#d1e3cb50');this.rect(x+39,y,3,15,'#d4d3ad');
    this.rect(x-3,y+16,86,3,'#bfbea0');
    if(this.siege){
      this.rect(x-1,y+2,82,5,'#a18a60');this.rect(x+5,y+10,68,5,'#b69a69');
      for(const px of [x+7,x+67]){this.rect(px,y+3,2,2,'#514b36');this.rect(px,y+11,2,2,'#514b36');}
    }
  }
  lounge(){
    // Couch, coffee table, water cooler, coffee machine, and noticeboard.
    this.rect(648,137,63,8,'#435c53');this.rect(643,144,73,26,'#698b7d');
    this.rect(648,146,29,20,'#91ad97');this.rect(681,146,29,20,'#91ad97');
    this.rect(639,142,8,30,'#48685c');this.rect(713,142,8,30,'#48685c');
    this.rect(647,171,66,3,'#3e584c');
    this.rect(654,190,52,21,'#b4a37b');this.rect(654,211,52,3,'#73694d');
    this.rect(663,195,18,10,'#d5cfaa');this.rect(685,197,8,6,'#506b59');
    this.rect(647,303,71,29,'#ad9c74');this.rect(647,302,71,5,'#d2bd8b');
    this.rect(657,280,27,22,'#3e5348');this.rect(661,284,19,9,'#8eaaa0');
    this.rect(666,296,9,6,'#e2d7ae');this.rect(695,293,10,9,'#e2d7ae');
    this.rect(731,280,15,23,'#8ba6a0');this.rect(729,303,19,29,'#d3d5ba');
    this.rect(733,312,3,3,'#7992b5');this.rect(740,312,3,3,'#bd816b');
    this.rect(647,236,70,42,'#4c6d5e');this.rect(651,240,62,34,'#b39c6c');
    this.rect(657,247,15,18,'#ece2b6');this.rect(680,244,22,12,'#b4c9a7');
    this.rect(688,260,17,9,'#dcbb87');
  }
  desk(x,y,agent,i){
    const working=behaviorFor(agent)==='working';
    this.rect(x-43,y-22,86,65,'#4c675715');
    // Chair and a simple front-facing desk, shared by both modes.
    this.rect(x-12,y+24,24,24,'#4b675c');this.rect(x-15,y+29,30,13,'#6f8b7b');
    this.rect(x-8,y+49,16,3,'#3d584b');
    this.rect(x-43,y-12,86,35,'#8d7954');this.rect(x-43,y-15,86,31,'#c5ad7a');
    this.rect(x-40,y-12,80,2,'#ead2a060');this.rect(x-41,y+16,82,5,'#a78e60');
    this.rect(x-38,y+21,6,7,'#6b624a');this.rect(x+32,y+21,6,7,'#6b624a');
    this.rect(x-23,y-23,46,27,'#344a43');
    this.rect(x-20,y-20,40,20,working?'#94c6ad':'#4b7063');
    this.rect(x-3,y+4,6,5,'#526453');this.rect(x-13,y+8,26,3,'#526453');
    if(working){
      for(let row=0;row<4;row++){
        const width=10+((row+i)%3)*6;
        this.rect(x-16,y-16+row*4,width,1,row%2?'#426d59':'#d5e7ba');
      }
      // Tiny typing pixels animate only while the scene clock advances.
      this.rect(x-16+(Math.floor(this.time*7)%5)*5,y-3,3,1,'#e6f0cc');
    }
    this.rect(x-16,y+12,31,5,'#e0d4b1');
    for(let key=0;key<6;key++)this.rect(x-13+key*5,y+13,2,1,'#8d997d');
    this.rect(x+22,y+12,5,5,'#e0d4b1');
    this.rect(x-34,y-4,8,8,agentColor(i));this.rect(x-32,y-3,5,4,'#dfdac0');
  }
  person(x,y,agent,i,behavior,defender){
    const pose=poseFor(this,agent,behavior);
    const chosen=agent.id===this.selectedId, hover=agent.id===this.hoveredId;
    const color=agentColor(i), working=behavior==='working';
    // People out in the yard stay alert even when their underlying status is "break".
    if(defender){pose.sleep=false;pose.blink=pose.clock%3.5<.12;pose.look=2;}
    drawWorker(this.ctx,x,y,agent,i,pose,{zoom:defender?1.45:1.85,siege:true,
      selected:chosen||hover,alert:behavior==='attention'});
    if(defender&&!defender.path.length&&!pose.greeting&&!pose.cheering){
      if(defender.throwUntil>this.combat.time){
        this.rect(x+8,y-30,4,13,color);this.rect(x+9,y-32,5,4,'#d8b691');
      }else{
        const machine=defender.weapon==='machine';
        this.rect(x+4,y-17,machine?23:16,4,'#35463d');this.rect(x+(machine?24:17),y-18,6,3,'#9ba784');
        if(machine){this.rect(x+11,y-13,8,6,'#4b5540');this.rect(x+16,y-12,2,4,'#c4aa65');}
      }
    }
    this.hitAreas.push({id:agent.id,x,y:y-17,w:46,h:56});
    if(!pose.walking&&!defender){
      const label=behavior==='attention'?'!':working?
        ({testing:'QA',coding:'<>',reviewing:'?',planning:'…'}[agent.status]||'…'):'✓';
      this.rect(x+17,y-45,18,13,behavior==='attention'?'#993f3e':'#253d32');
      this.text(label,x+26,y-35,'#fff1bc',9);
    }
    if(chosen||hover||(!pose.walking&&!defender)){
      this.rect(x-28,y+5,56,13,chosen?'#fff2ae':'#20342fee');
      this.text(shortLabel(agent),x,y+15,chosen?'#273928':'#f2f6dd',8);
    }
  }
  frontWall(){
    this.rect(132,364,272,13,'#647c6b');this.rect(497,364,275,13,'#647c6b');
    this.rect(132,364,272,3,'#b7c1a0');this.rect(497,364,275,3,'#b7c1a0');
    this.rect(405,365,91,12,'#4e6a59');
    this.rect(410,366,81,3,'#b5bd98');
    this.text(this.siege?'EXIT → EAST YARD':'WELCOME IN',450,390,this.siege?'#ead19a':'#d3dfbd',7);
    if(this.siege){
      this.rect(157,366,38,7,'#b5a274');this.rect(696,366,39,7,'#b5a274');
      for(const x of [152,742]){this.rect(x,358,7,5,'#b15f49');this.rect(x-3,356,13,2,'#dd9a67');}
    }
  }
  sandbags(x,y,count){
    for(let row=0;row<2;row++)for(let i=0;i<count;i++){
      const left=x+i*15+(row%2)*4;
      this.rect(left,y-row*8,14,7,'#bca774');this.rect(left+2,y-row*8+1,10,2,'#d3bf8b');
      this.rect(left+2,y-row*8+6,10,1,'#8b7e57');
    }
  }
  plant(x,y){
    this.rect(x-7,y+1,14,10,'#ad9a73');this.rect(x-9,y,18,4,'#d0bb90');
    this.rect(x-2,y-15,4,17,'#4c6d45');this.rect(x-12,y-14,12,7,'#6f915d');
    this.rect(x+1,y-19,10,9,'#8baa6c');this.rect(x-6,y-24,10,12,'#a1b878');
    this.rect(x-10,y-4,9,6,'#88a86b');
  }
  tree(x,y){
    this.rect(x-3,y-10,6,23,'#6d7650');this.rect(x-12,y-32,24,25,'#547650');
    this.rect(x-18,y-24,36,13,'#64875a');this.rect(x-9,y-37,18,9,'#82a06a');
    this.rect(x-16,y+12,32,4,'#1e30264f');
  }
  cabinet(x,y){
    this.rect(x-6,y-27,23,51,'#40594e');this.rect(x-4,y-25,19,46,'#73887a');
    for(let row=0;row<3;row++){this.outline(x-2,y-23+row*14,15,12,'#506b5b');this.rect(x+3,y-19+row*14,5,2,'#c0c5a0');}
  }
  crate(x,y){
    this.rect(x-9,y-11,23,20,'#665e42');this.outline(x-7,y-9,19,16,'#8a7b52');
    this.rect(x,y-9,3,16,'#927e51');
  }
  combatYard(){
    this.rect(793,91,298,296,'#46513e');
    this.outline(795,93,294,292,'#788369');
    for(let y=112;y<388;y+=28)this.rect(796,y,291,1,'#9aa47b16');
    this.rect(793,388,298,29,'#66705a');
    this.rect(793,415,298,2,'#8c9270');
    for(let x=797;x<1090;x+=22)this.rect(x,400,12,2,'#c5b98466');
    for(let y=119;y<363;y+=37)this.sandbags(874,y,2);
    this.text('EAST DEFENSE LINE',843,79,'#d5cf9c',9);
    this.text('← INCOMING',1003,79,'#e3c68a',9);
    this.text(`${this.combat.kills} ZOMBIES DOWN`,964,438,'#dbd6a6',9);
    if(this.combat.time<this.combat.hordeUntil){
      this.rect(915,98,153,17,'#643e2e');this.text('HORDE INCOMING',991,110,'#f0ca86',9);
    }
    // Automated gun posts cover the yard while the crew is working or en route.
    for(const y of [165,322]){
      this.rect(805,y-11,16,23,'#526955');this.rect(812,y-7,26,5,'#a0aa7e');
      this.rect(809,y+11,8,6,'#344c3c');
    }
  }
  renderCombat(){
    const c=this.ctx;
    for(const corpse of this.combat.corpses){
      const opacity=corpseOpacity(corpse.age);
      c.save();c.globalAlpha=opacity;
      this.rect(corpse.x-8,corpse.y-1,19,4,'#78382d');this.rect(corpse.x-3,corpse.y-3,9,7,'#8f3b31');
      c.restore();
      c.save();c.translate(corpse.x,corpse.y);
      c.rotate(Math.min(1,corpse.age/FALL_DURATION)*Math.PI/2);
      const settled=Math.min(1,corpse.age/FALL_DURATION);
      c.globalAlpha=opacity*(1-.65*settled);
      c.scale(1-.35*settled,1-.35*settled);
      this.zombie(0,0,corpse.id,true);c.restore();
    }
    for(const zombie of this.combat.zombies)this.zombie(zombie.x,zombie.y,zombie.id);
    for(const shot of this.combat.projectiles){
      c.beginPath();c.moveTo(shot.x-shot.vx*.017,shot.y-shot.vy*.017);c.lineTo(shot.x,shot.y);
      c.strokeStyle='#f0d68e';c.lineWidth=2;c.stroke();
    }
    for(const flash of this.combat.flashes){
      this.rect(flash.x,flash.y-3,9,6,'#efd28a');this.rect(flash.x+3,flash.y-6,3,12,'#f6e3ad');
    }
    for(const blood of this.combat.blood){
      c.save();c.globalAlpha=Math.min(1,(.38-blood.age)*5);
      for(let i=0;i<6;i++){
        const angle=i*1.05+blood.seed,spread=4+blood.age*35;
        this.rect(blood.x+Math.cos(angle)*spread,blood.y+Math.sin(angle)*spread+blood.age*12,3,3,i%2?'#a94335':'#cf5a42');
      }c.restore();
    }
    for(const grenade of this.combat.grenades){
      const p=grenade.age/grenade.duration,x=grenade.x+(grenade.tx-grenade.x)*p;
      const groundY=grenade.y+(grenade.ty-grenade.y)*p,y=groundY-Math.sin(p*Math.PI)*48;
      this.rect(x-4,groundY,8,2,'#243d2855');
      c.save();c.translate(x,y);c.rotate(p*10);
      this.rect(-4,-4,8,9,'#3f5a35');this.rect(-2,-3,4,6,'#a5b56b');this.rect(0,-7,3,3,'#e3c57c');c.restore();
    }
    for(const blast of this.combat.explosions){
      const p=blast.age/.55,r=8+p*blast.radius;
      c.save();c.globalAlpha=1-p;
      for(let i=0;i<9;i++){
        const angle=i*.7,size=13*(1-p)+3;
        this.rect(blast.x+Math.cos(angle)*r-size/2,blast.y-12+Math.sin(angle)*r-size/2,size,size,i%2?'#d9974a':'#e9cc83');
      }
      this.rect(blast.x-12*(1-p),blast.y-20,24*(1-p),18*(1-p),'#f3e1a7');c.restore();
    }
  }
  zombie(x,y,i,fallen=false){
    drawZombie(this.ctx,x,y,i,this.time,fallen,this.reducedMotion);
  }
}

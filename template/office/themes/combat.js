import { behaviorFor } from './engine.js';

export const CREW_SPEED = 290;
export const MAX_ZOMBIES = 26;
export const MAX_CORPSES = 64;
export const ENGAGE_X = 965;
export const STOP_X = 910;
export const FALL_DURATION = .24;
export const CORPSE_HOLD = 2;
export const CORPSE_FADE = .65;
export const CORPSE_LIFETIME = FALL_DURATION + CORPSE_HOLD + CORPSE_FADE;
const LANES = [151, 210, 269, 328];
export const corpseOpacity = age => age<=FALL_DURATION+CORPSE_HOLD?1:Math.max(0,1-(age-FALL_DURATION-CORPSE_HOLD)/CORPSE_FADE);

function moveToward(object,target,distance){
  const dx=target.x-object.x,dy=target.y-object.y,length=Math.hypot(dx,dy);
  if(length<=distance){object.x=target.x;object.y=target.y;return true;}
  object.x+=dx/length*distance;object.y+=dy/length*distance;return false;
}
function segmentDistance(px,py,ax,ay,bx,by){
  const dx=bx-ax,dy=by-ay,length=dx*dx+dy*dy;
  const t=length?Math.max(0,Math.min(1,((px-ax)*dx+(py-ay)*dy)/length)):0;
  return Math.hypot(px-ax-t*dx,py-ay-t*dy);
}

// Visual combat has no authority over agent tasks or availability.
export class CombatSimulation {
  constructor({random=Math.random}={}){this.random=random;this.reset();}
  reset(){
    this.time=0;this.spawnClock=0;this.serial=0;this.kills=0;
    this.defenders=new Map();this.zombies=[];this.projectiles=[];this.corpses=[];
    this.flashes=[];this.blood=[];this.grenades=[];this.explosions=[];this.events=[];
    this.autoCooldown=.3;this.hordeClock=7+this.random()*7;this.hordeRemaining=0;
    this.hordeSpawnClock=0;this.hordeUntil=0;this.nextGrenadeAt=0;
    for(let i=0;i<6;i++)this.spawnZombie(1045+i*15);
  }
  clear(){
    this.defenders.clear();
    for(const field of ['zombies','projectiles','corpses','flashes','blood','grenades','explosions','events'])this[field]=[];
    this.kills=0;this.hordeRemaining=0;this.hordeUntil=0;
  }
  emit(type){if(this.events.length<64)this.events.push(type);}
  drainEvents(){const events=this.events;this.events=[];return events;}
  spawnZombie(x=1092,extra=false){
    if(this.zombies.length>=(extra?MAX_ZOMBIES:10))return;
    const id=this.serial++;
    this.zombies.push({id,x:x+this.random()*16,y:LANES[id%LANES.length]+this.random()*22-11,speed:47+this.random()*25});
  }
  startHorde(){
    this.hordeRemaining=6+Math.floor(this.random()*5);this.hordeSpawnClock=0;
    this.hordeUntil=this.time+7;this.hordeClock=10+this.random()*9;this.emit('horde');
  }
  syncAgents(agents,stationFor,{instant=false}={}){
    const eligible=new Set(agents.filter(a=>behaviorFor(a)==='defending').map(a=>a.id));
    for(const id of this.defenders.keys())if(!eligible.has(id))this.defenders.delete(id);
    for(const field of ['projectiles','flashes','grenades'])this[field]=this[field].filter(p=>p.actor==='auto'||eligible.has(p.actor));
    agents.forEach((agent,i)=>{
      if(!eligible.has(agent.id))return;
      const existing=this.defenders.get(agent.id);
      if(existing){
        if(instant){existing.x=existing.post.x;existing.y=existing.post.y;existing.path=[];existing.moving=false;}
        return;
      }
      const home=stationFor(i),post={x:831+Math.floor(i/6)*26,y:135+(i%6)*40};
      const aisle=Math.min(home.y+19,350);
      const path=[{x:home.x,y:aisle},{x:450,y:aisle},{x:450,y:350},{x:450,y:403},{x:post.x,y:403},post];
      this.defenders.set(agent.id,{id:agent.id,index:i,x:instant?post.x:home.x,y:instant?post.y:home.y,path:instant?[]:path,post,cooldown:.15+(i%3)*.12,moving:!instant,burstRemaining:0,weapon:'rifle',grenadeCooldown:3+i*.6,throwUntil:0});
    });
  }
  step(dt){
    if(!Number.isFinite(dt)||dt<=0)return;
    let remaining=Math.min(dt,.25);
    while(remaining>0){const slice=Math.min(remaining,1/60);this.advance(slice);remaining-=slice;}
  }
  advance(dt){
    this.time+=dt;this.spawnClock-=dt;this.hordeClock-=dt;this.hordeSpawnClock-=dt;
    if(this.hordeClock<=0)this.startHorde();
    if(this.spawnClock<=0){this.spawnZombie();this.spawnClock=.65;}
    if(this.hordeRemaining>0&&this.hordeSpawnClock<=0){
      this.spawnZombie(1092,true);this.hordeRemaining--;this.hordeSpawnClock=.11;
    }
    for(const z of this.zombies)z.x=Math.max(STOP_X,z.x-z.speed*dt);
    this.flashes=this.flashes.filter(f=>(f.life-=dt)>0);
    this.corpses=this.corpses.filter(c=>(c.age+=dt)<CORPSE_LIFETIME);
    this.blood=this.blood.filter(b=>(b.age+=dt)<.38);
    this.explosions=this.explosions.filter(e=>(e.age+=dt)<.55);
    let ready=0;
    for(const defender of this.defenders.values()){
      defender.cooldown-=dt;defender.grenadeCooldown-=dt;
      if(defender.path.length){
        if(moveToward(defender,defender.path[0],CREW_SPEED*dt))defender.path.shift();
        defender.moving=defender.path.length>0;continue;
      }
      ready++;defender.moving=false;
      defender.x=defender.post.x;defender.y=defender.post.y;
      const target=this.nearest(defender.x,defender.y-17);
      if(!target||defender.cooldown>0)continue;
      const horde=this.time<this.hordeUntil;
      const threats=this.zombies.filter(z=>z.x<=ENGAGE_X);
      if(defender.grenadeCooldown<=0&&this.time>=this.nextGrenadeAt&&threats.length>=2&&(horde||this.random()<.16)){
        this.throwGrenade(defender,target);continue;
      }
      if(defender.burstRemaining<=0){
        defender.weapon=horde||this.random()<.28?'machine':'rifle';
        defender.burstRemaining=defender.weapon==='machine'?6+Math.floor(this.random()*4):1;
      }
      this.fire(defender.id,defender.x+23,defender.y-17,target,defender.weapon);
      defender.burstRemaining--;
      defender.cooldown=defender.burstRemaining>0?.085:.48+this.random()*.2;
    }
    this.autoCooldown-=dt;
    if(!ready&&this.autoCooldown<=0){
      const target=this.nearest(838,240);
      if(target)this.fire('auto',838,target.y<240?158:315,target);
      this.autoCooldown=.8;
    }
    const flying=[];
    for(const grenade of this.grenades){
      grenade.age+=dt;
      if(grenade.age>=grenade.duration)this.explode(grenade.tx,grenade.ty);
      else flying.push(grenade);
    }
    this.grenades=flying;
    const survivors=[];
    for(const p of this.projectiles){
      const oldX=p.x,oldY=p.y;p.x+=p.vx*dt;p.y+=p.vy*dt;p.life-=dt;
      const hit=this.zombies.find(z=>z.x<=ENGAGE_X&&segmentDistance(z.x,z.y-16,oldX,oldY,p.x,p.y)<12);
      if(hit)this.kill(hit);
      else if(p.life>0&&p.x<ENGAGE_X+18&&p.y>50&&p.y<440)survivors.push(p);
    }
    this.projectiles=survivors;
  }
  nearest(x,y){
    let nearest=null,distance=Infinity;
    for(const z of this.zombies){
      if(z.x>ENGAGE_X)continue;
      const d=Math.hypot(z.x-x,z.y-16-y);if(d<distance){nearest=z;distance=d;}}
    return nearest;
  }
  fire(actor,x,y,target,weapon='rifle'){
    const flight=Math.hypot(target.x-x,target.y-16-y)/900;
    const tx=Math.max(STOP_X,target.x-target.speed*flight),ty=target.y-16;
    const distance=Math.hypot(tx-x,ty-y)||1;
    if(this.projectiles.length>=60)return;
    this.projectiles.push({actor,x,y,vx:(tx-x)/distance*900,vy:(ty-y)/distance*900,life:.65});
    this.flashes.push({actor,x,y,life:.06,weapon});this.emit(weapon==='machine'?'machine':'shot');
  }
  throwGrenade(defender,target){
    if(this.grenades.length>=4)return;
    this.grenades.push({actor:defender.id,x:defender.x+12,y:defender.y-22,tx:Math.max(STOP_X,target.x-target.speed*.72),ty:target.y,age:0,duration:.72});
    defender.grenadeCooldown=8+this.random()*6;defender.cooldown=.85;
    defender.burstRemaining=0;defender.throwUntil=this.time+.35;this.nextGrenadeAt=this.time+3;
    this.emit('grenade');
  }
  explode(x,y){
    this.explosions.push({x,y,age:0,radius:67});
    if(this.explosions.length>6)this.explosions.shift();
    for(const z of [...this.zombies])if(z.x<=ENGAGE_X&&Math.hypot(z.x-x,z.y-y)<67)this.kill(z);
    this.emit('explosion');
  }
  kill(zombie){
    if(!this.zombies.some(z=>z.id===zombie.id))return;
    this.zombies=this.zombies.filter(z=>z.id!==zombie.id);
    this.corpses.push({...zombie,age:0});this.blood.push({x:zombie.x,y:zombie.y-16,age:0,seed:zombie.id});
    if(this.corpses.length>MAX_CORPSES)this.corpses.shift();
    if(this.blood.length>64)this.blood.shift();
    this.kills++;this.emit('hit');
  }
}

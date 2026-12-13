import test from 'node:test';
import assert from 'node:assert/strict';
import { CombatSimulation, CREW_SPEED, MAX_ZOMBIES, MAX_CORPSES, STOP_X, ENGAGE_X, FALL_DURATION, CORPSE_HOLD, CORPSE_LIFETIME, corpseOpacity } from '../../template/office/themes/combat.js';

const home=()=>({x:226,y:208});
const run=(sim,seconds)=>{for(let i=0;i<Math.ceil(seconds*60);i++)sim.step(1/60);};
const defender=Object.freeze({id:'flint',status:'break',available:true});

test('off-duty crew runs through the entrance and reaches an exterior firing position promptly',()=>{
  const sim=new CombatSimulation({random:()=>.5});sim.syncAgents([defender],home);
  const actor=sim.defenders.get('flint');assert.ok(actor.path.some(p=>p.x===450&&p.y===403));
  assert.ok(CREW_SPEED>=250);
  run(sim,6);assert.equal(actor.path.length,0);assert.ok(actor.x>790);assert.ok(actor.y<380);
});
test('shots hit zombies, leave falling bodies, and replacement zombies enter from the east',()=>{
  const sim=new CombatSimulation({random:()=>.5});sim.syncAgents([defender],home,{instant:true});
  for(let i=0;i<300&&sim.kills===0;i++)sim.step(1/60);
  assert.ok(sim.kills>0);assert.ok(sim.corpses.length>0);
  const corpse=sim.corpses[0];assert.ok(!sim.zombies.some(z=>z.id===corpse.id));assert.ok(corpse.age<.28);
  const initialSerial=sim.serial;run(sim,3);
  assert.ok(sim.serial>initialSerial);assert.ok(sim.zombies.every(z=>z.x>=STOP_X));
  assert.ok(!sim.corpses.some(c=>c.id===corpse.id));
});
test('assignment immediately cancels defense and outgoing fire without modifying engine data',()=>{
  const sim=new CombatSimulation({random:()=>.5});const agents=Object.freeze([defender]);
  sim.syncAgents(agents,home,{instant:true});
  sim.fire('flint',854,118,{x:945,y:151,speed:60});
  assert.ok(sim.projectiles.some(p=>p.actor==='flint'));
  sim.syncAgents([Object.freeze({...defender,status:'coding',available:false})],home);
  assert.equal(sim.defenders.size,0);assert.ok(sim.projectiles.every(p=>p.actor!=='flint'));
  assert.equal(defender.status,'break');
});
test('continuous combat stays bounded, including with no available agents',()=>{
  const sim=new CombatSimulation({random:()=>.5});
  let mostZombies=0,mostBodies=0,mostShots=0;
  for(let i=0;i<60*90;i++){
    sim.step(1/60);mostZombies=Math.max(mostZombies,sim.zombies.length);
    mostBodies=Math.max(mostBodies,sim.corpses.length);mostShots=Math.max(mostShots,sim.projectiles.length);
  }
  assert.ok(sim.kills>20);assert.ok(mostZombies<=MAX_ZOMBIES);assert.ok(mostBodies<=MAX_CORPSES);assert.ok(mostShots<=60);
  assert.ok(sim.zombies.every(z=>z.x>=STOP_X));
});
test('reduced motion places defenders outside without a travel animation',()=>{
  const sim=new CombatSimulation({random:()=>.5});sim.syncAgents([defender],home);run(sim,.2);
  sim.syncAgents([defender],home,{instant:true});const actor=sim.defenders.get('flint');
  assert.ok(actor.x>790);assert.equal(actor.path.length,0);assert.equal(actor.moving,false);
});
test('selection updates retain simulation state and clearing releases every combat object',()=>{
  const sim=new CombatSimulation({random:()=>.5});sim.syncAgents([defender],home,{instant:true});run(sim,2);
  const actor=sim.defenders.get('flint'),time=sim.time,kills=sim.kills;
  sim.syncAgents([defender],home);assert.equal(sim.defenders.get('flint'),actor);assert.equal(sim.time,time);assert.equal(sim.kills,kills);
  sim.clear();assert.equal(sim.defenders.size,0);
  for(const field of ['zombies','corpses','projectiles','flashes','blood','grenades','explosions','events'])assert.equal(sim[field].length,0);
});

test('shooters wait until zombies have walked well into view before targeting them',()=>{
  const sim=new CombatSimulation({random:()=>.5});sim.syncAgents([defender],home,{instant:true});
  run(sim,.8);assert.ok(sim.zombies.every(z=>z.x>ENGAGE_X));assert.equal(sim.kills,0);assert.equal(sim.projectiles.length,0);
  assert.equal(sim.nearest(831,135),null);run(sim,2);assert.ok(sim.kills>0);
});
test('shooters hold their exact positions during firing, machine-gun bursts, and grenade throws',()=>{
  const sim=new CombatSimulation({random:()=>.5});sim.syncAgents([defender],home,{instant:true});
  const actor=sim.defenders.get('flint');const position={x:actor.x,y:actor.y};
  for(let i=0;i<60*35;i++){sim.step(1/60);assert.equal(actor.x,position.x);assert.equal(actor.y,position.y);assert.equal(actor.moving,false);}
});
test('blood appears on a hit and a landed body stays opaque for two seconds before fading',()=>{
  const sim=new CombatSimulation({random:()=>.5}),z=sim.zombies[0];sim.kill(z);
  assert.equal(sim.blood.length,1);assert.equal(sim.blood[0].seed,z.id);
  assert.equal(corpseOpacity(2),1);assert.equal(corpseOpacity(FALL_DURATION+CORPSE_HOLD),1);
  assert.ok(corpseOpacity(FALL_DURATION+CORPSE_HOLD+.3)<1);assert.equal(corpseOpacity(CORPSE_LIFETIME),0);
  run(sim,2.2);assert.ok(sim.corpses.some(c=>c.id===z.id));assert.ok(!sim.blood.some(b=>b.seed===z.id));
  run(sim,.8);assert.ok(!sim.corpses.some(c=>c.id===z.id));
});
test('random horde surges add enemies and produce both machine-gun and grenade events',()=>{
  const sim=new CombatSimulation({random:()=>.5});sim.syncAgents([defender],home,{instant:true});
  const heard=new Set();let largest=0;
  for(let i=0;i<60*45;i++){
    sim.step(1/60);sim.drainEvents().forEach(type=>heard.add(type));largest=Math.max(largest,sim.zombies.length);
  }
  for(const type of ['horde','machine','grenade','explosion','hit'])assert.ok(heard.has(type),`Missing ${type}`);
  assert.ok(largest>10);assert.ok(largest<=MAX_ZOMBIES);
});
test('grenades arc toward a target and explode across a nearby group',()=>{
  const sim=new CombatSimulation({random:()=>.5});sim.syncAgents([defender],home,{instant:true});
  sim.zombies=[{id:100,x:943,y:151,speed:0},{id:101,x:946,y:174,speed:0},{id:102,x:940,y:188,speed:0},{id:103,x:1050,y:151,speed:0}];
  const actor=sim.defenders.get('flint');actor.cooldown=2;sim.throwGrenade(actor,sim.zombies[0]);
  run(sim,.4);assert.equal(sim.grenades.length,1);assert.ok(sim.grenades[0].age>0);
  run(sim,.4);assert.equal(sim.grenades.length,0);assert.equal(sim.explosions.length,1);assert.equal(sim.kills,3);
  assert.ok(sim.zombies.some(z=>z.id===103));
});

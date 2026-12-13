import test from 'node:test';
import assert from 'node:assert/strict';
import { moveCrew, poseFor, siegePosition } from '../../template/office/themes/crew.js';
import { drawZombie } from '../../template/office/themes/pixel-crew.js';
import { WorldScene } from '../../template/office/themes/scene.js';

test('Siege workers return through the corridor and respect reduced motion',()=>{
  const scene={time:0,crew:new Map()}, agent={id:'coder_2',status:'break'};
  const home={x:210,y:212}, yard={x:820,y:230,path:[]};
  const p=siegePosition(scene,agent,home,yard);
  agent.status='coding';
  let crossed=false;
  for(let i=0;i<100;i++){
    const {x,y}=p;
    scene.time+=.05;
    siegePosition(scene,agent,home);
    assert.ok(Math.hypot(p.x-x,p.y-y)<=14.51);
    if(x>760 && p.x<=760){assert.equal(p.y,403);crossed=true;}
  }
  assert.ok(crossed);
  assert.deepEqual([p.x,p.y],[home.x,home.y]);
  siegePosition(scene,agent,home,yard);
  scene.reducedMotion=true;
  assert.equal(siegePosition(scene,agent,home).x,home.x);
});

test('five zombie designs animate independently and freeze when still or fallen',()=>{
  function sprite(id,time,fallen=false,still=false){
    const calls=[];
    const c={save(){},restore(){},translate(...args){calls.push(args);},scale(){},
      fillRect(...args){calls.push([this.fillStyle,...args]);}};
    drawZombie(c,0,0,id,time,fallen,still);
    return JSON.stringify(calls);
  }
  const ids=[1,2,3,4,5];
  assert.equal(new Set(ids.map(id=>sprite(id,0,false,true))).size,5);
  for(const id of ids){
    assert.notEqual(sprite(id,0),sprite(id,.4));
    assert.equal(sprite(id,0,true),sprite(id,1,true));
    assert.equal(sprite(id,0,false,true),sprite(id,1,false,true));
  }
});

test('polling does not restart travel and both directions use the lounge door',()=>{
  const crew=new Map(), agent={id:'coder_1',status:'coding'};
  const home={x:205,y:194}, seat={x:660,y:274};
  let p=moveCrew(crew,agent,home,0);
  let crossings=0, t=0;
  for(const goal of [seat,home]){
    for(let i=0;i<150;i++){
      const {x,y}=p;
      p=moveCrew(crew,{...agent},{...goal},t+=.04);
      assert.ok(Math.hypot(p.x-x,p.y-y)<=6.01);
      if((p.x>612)!==(x>612)){crossings++;assert.equal(p.y,214);}
    }
    assert.equal(p.x,goal.x);
    assert.equal(p.y,goal.y);
    assert.equal(p.path.length,0);
  }
  assert.equal(crossings,2);
});

test('a changed assignment can reverse a walk and reduced motion snaps to the goal',()=>{
  const crew=new Map(),agent={id:'qa_lead',status:'testing'};
  const home={x:205,y:194},seat={x:660,y:142};
  moveCrew(crew,agent,home,0);
  const p=moveCrew(crew,agent,seat,1);
  assert.ok(p.x>205 && p.x<590);
  const x=p.x;
  moveCrew(crew,agent,home,1.1);
  assert.ok(p.x<x);
  const end=moveCrew(crew,agent,seat,1.2,true);
  assert.equal(end.x,seat.x);
  assert.equal(end.path.length,0);
  const scene={crew,reducedMotion:true,time:1.2};
  assert.deepEqual(poseFor(scene,agent,'working'),poseFor({...scene,time:80},agent,'working'));
});

test('a wave ends and a completion gesture plays once across repeated snapshots',()=>{
  const crew=new Map(), a={id:'coder_2',status:'coding'}, home={x:205,y:194};
  const p=moveCrew(crew,a,home,0);
  p.greetUntil=1.35;
  assert.ok(poseFor({crew,time:.5},a,'working').greeting);
  assert.equal(poseFor({crew,time:2},a,'working').greeting,false);
  a.status='completed';
  moveCrew(crew,a,home,3);
  assert.ok(poseFor({crew,time:3.1},a,'station').cheering);
  moveCrew(crew,a,home,6);
  assert.equal(poseFor({crew,time:6},a,'station').cheering,false);
});

test('resting agents keep seats when coworkers join or leave',()=>{
  const scene={crew:new Map(),seats:new Map(),syncCombat(){},refresh(){}};
  const rest=id=>({id,status:'break'});
  const set=agents=>WorldScene.prototype.setAgents.call(scene,agents,null);
  set([rest('a'),rest('b')]);
  set([rest('c'),rest('a'),rest('b')]);
  assert.equal(scene.seats.get('a'),0);
  assert.equal(scene.seats.get('b'),1);
  set([rest('b'),rest('c'),rest('d')]);
  assert.equal(scene.seats.get('b'),1);
  assert.equal(scene.seats.get('d'),0);
  assert.equal(scene.seats.size,3);
});

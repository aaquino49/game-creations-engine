// Movement lives on the scene clock. Repeated status polls must not restart a walk or gesture.
export function phaseFor(id) {
  let h = 2166136261;
  for (const c of id) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
  return (h >>> 0) / 4294967296;
}

export function shortLabel(agent) {
  const label = agent.name.replace(/\s*\(paid\)$/i,'');
  return label.length > 11 ? label.slice(0,10)+'…' : label;
}

export function moveCrew(crew, agent, target, time, instant = false) {
  let p = crew.get(agent.id);
  if (!p || instant) {
    p = { ...target, goal: target, time, step: 0, path: [], facing: 1, status: agent.status,
      phase: phaseFor(agent.id), greetUntil: 0, cheerUntil: 0 };
    crew.set(agent.id, p);
  }
  const dt = Math.max(0, time - p.time);
  p.time = time;
  if (p.status !== agent.status) {
    if (agent.status === 'completed') p.cheerUntil = time + 1.6;
    p.status = agent.status;
  }
  if (target.x !== p.goal.x || target.y !== p.goal.y) {
    // Walk along the desk row, turn at the central aisle, then pass through the lounge door.
    const route = [];
    const via = (x,y) => route.push({x,y});
    const fromLounge = p.x > 612, toLounge = target.x > 612;
    if (fromLounge !== toLounge) {
      const door = [{x:590,y:214},{x:635,y:214}];
      if (fromLounge) door.reverse();
      via(door[0].x,p.y);
      route.push(...door);
      via(door[1].x,target.y);
    } else if (p.y !== target.y && !toLounge) {
      via(590,p.y);
      via(590,target.y);
    }
    via(target.x,target.y);
    p.goal = target;
    p.path = route;
  }
  let distance = dt * (120 + 30 * p.phase);
  while (distance > 0 && p.path.length) {
    const {x,y} = p.path[0], dx = x-p.x, dy = y-p.y, len = Math.hypot(dx,dy);
    if (Math.abs(dx) > 0.1) p.facing = Math.sign(dx);
    p.step += Math.min(len,distance) * .105;
    if (len <= distance) {
      p.x=x; p.y=y; p.path.shift(); distance-=len;
    } else {
      p.x+=dx*distance/len; p.y+=dy*distance/len; break;
    }
  }
  return p;
}

// Follow the existing yard animation on the way out. When an agent gets an assignment,
// retrace the corridor visually without changing their job or the simulation.
export function siegePosition(scene, agent, home, defender) {
  const {crew,time,reducedMotion}=scene;
  let p=crew.get(agent.id);
  if(!p || reducedMotion) {
    p={...home,time,phase:phaseFor(agent.id),step:0,status:agent.status,path:[],facing:1};
    crew.set(agent.id,p);
  }
  const elapsed=Math.max(0,time-p.time);
  p.time=time;
  if(agent.status!==p.status && agent.status==='completed')p.cheerUntil=time+1.5;
  p.status=agent.status;
  if(defender){
    const dx=defender.x-p.x, dy=defender.y-p.y;
    p.step+=Math.hypot(dx,dy)*.09;
    p.x=defender.x; p.y=defender.y;
    p.path=defender.path.slice();
    p.outside=true;
    p.facing=1;
    return p;
  }
  if(p.outside){
    p.outside=false;
    p.path=[];
    if(p.x>760 || p.y>390) p.path.push({x:p.x,y:403},{x:450,y:403});
    if(p.y>350 || p.path.length) p.path.push({x:450,y:350});
    if(p.path.length || Math.abs(p.x-450)<2) p.path.push({x:450,y:Math.min(home.y+19,350)});
    p.path.push({x:home.x,y:Math.min(home.y+19,350)},home);
  }
  if(!p.path.length) { p.x=home.x;p.y=home.y;return p; }
  let left=elapsed*290;
  while(left>0 && p.path.length){
    const dx=p.path[0].x-p.x,dy=p.path[0].y-p.y,dist=Math.hypot(dx,dy);
    if(dx)p.facing=Math.sign(dx);
    p.step+=Math.min(dist,left)*.09;
    if(dist<=left){
      const point=p.path.shift();
      p.x=point.x;p.y=point.y;left-=dist;
    }else{p.x+=dx*left/dist;p.y+=dy*left/dist;break;}
  }
  return p;
}

export function poseFor(scene,agent,behavior) {
  const p = scene.crew?.get(agent.id);
  const phase = p?.phase ?? phaseFor(agent.id);
  const still = scene.reducedMotion;
  const t = still ? 0 : scene.time, clock = t + phase * 13;
  const walking = !!p?.path.length && !still;
  const step = walking ? Math.sin(p.step) : 0;
  const greeting = !still && !walking && p?.greetUntil > t;
  const cheering = !still && p?.cheerUntil > t;
  const resting = behavior === 'defending' && !walking && !greeting && !cheering;
  const sleep = resting && agent.status === 'break';
  const sip = resting && !sleep && !still ? Math.max(0, Math.sin(clock*1.25)) ** 4 : 0;
  const busy = behavior === 'working' && !walking && !greeting;
  const typing = busy && !still && clock % 3.8 < 2.9 ? Math.sin(clock*(14+phase*7)) : 0;
  const blink = sleep || (!still && clock % (3.1 + phase*1.8) < .13);
  const look = walking ? p.facing*2 : greeting || still ? 0 :
    busy ? Math.round(Math.sin(clock*2.2)*1.6) : Math.round(Math.sin(clock*.93)*2);
  const lift = still ? 0 : cheering ? 5*Math.abs(Math.sin(t*9)) :
    walking ? Math.abs(step)*3 : Math.sin(clock*(sleep?1.8:2.8))*.95;
  return {clock,walking,step,greeting,cheering,resting,sleep,sip,busy,typing,blink,look,lift};
}

import { behaviorFor } from './engine.js';
import { poseFor, shortLabel } from './crew.js';

function round(s,x,y,w,h,fill,r=6,stroke){
  const c=s.ctx;c.beginPath();c.roundRect(x,y,w,h,r);c.fillStyle=fill;c.fill();
  if(stroke){c.strokeStyle=stroke;c.lineWidth=1.5;c.stroke();}
}
function oval(s,x,y,rx,ry,fill){const c=s.ctx;c.beginPath();c.ellipse(x,y,rx,ry,0,0,Math.PI*2);c.fillStyle=fill;c.fill();}
export function drawOffice(s){
  // Tech workshop shares the cartoon floor plan coordinates.
  round(s,100,59,700,334,'#2f3a44',22);
  round(s,110,371,680,28,'#232c34',8);
  round(s,133,83,640,298,'#3d4c5c',12);
  round(s,132,70,640,302,'#4a5d72',10,'#2b3844');
  round(s,140,97,622,268,'#5d7285',5);
  for(let x=142;x<759;x+=31)for(let y=100;y<364;y+=29){
    if(((x-142)/31+(y-100)/29)%2===0)round(s,x,y,29,27,'#566a7e',2);
  }
  round(s,132,70,640,31,'#2e3b47',8);
  s.rect(141,96,621,5,'#1f2830');
  for(const x of [163,646]){
    round(s,x,76,95,18,'#232e38',4,'#5b7186');
    round(s,x+4,79,87,11,'#3f5a72',2);s.rect(x+46,77,3,15,'#8fd0ff');
  }
  round(s,615,105,143,254,'#2c3843',6);
  round(s,610,105,5,77,'#1f2a33',2);round(s,610,244,5,116,'#1f2a33',2);
  // Charging bay: three pods where the lounge sofa was.
  round(s,643,141,77,33,'#1e2830',9,'#5b7186');
  round(s,648,144,30,22,'#2e4a5e',5);round(s,682,144,30,22,'#2e4a5e',5);
  round(s,638,146,10,29,'#3a4f61',5);round(s,713,146,10,29,'#3a4f61',5);
  oval(s,663,155,4,6,'#7df9ff');oval(s,697,155,4,6,Math.floor(s.time*2)%2?'#7df9ff':'#2a4a5e');
  oval(s,680,205,30,13,'#1b253030');round(s,652,189,56,23,'#33414e',9,'#5b7186');
  round(s,662,195,14,9,'#7df9ff',3);oval(s,693,201,5,4,'#8fd0ff');
  round(s,644,303,75,30,'#3a4653',5);round(s,642,301,79,7,'#5b7186',3);
  round(s,655,279,29,23,'#1e2830',5);round(s,660,283,19,10,'#0e2a3a',2);
  round(s,667,296,8,7,'#ffe27a',2);round(s,697,294,9,8,'#7df9ff',2);
  round(s,730,281,16,23,'#8fd0ff',6);round(s,727,301,22,33,'#d7e6f2',5);
  oval(s,733,311,2,2,'#2a7ab8');oval(s,742,311,2,2,'#b83a2a');
  round(s,645,237,73,39,'#1e2830',6);round(s,650,242,63,29,'#2e4a5e',3);
  round(s,657,247,14,16,'#ffe27a',2);round(s,681,245,21,10,'#7df9ff',2);round(s,690,259,17,8,'#5b7186',2);
  round(s,147,214,23,54,'#2c3843',4,'#5b7186');
  for(let i=0;i<3;i++){round(s,150,218+i*15,17,13,'#1e2a33',2);round(s,156,222+i*15,5,2,'#7df9ff',1);}
  // Status lights double as the rug slogan.
  round(s,334,326,108,28,'#1e2830',8);s.text('POWER 98% · SHIP',388,343,'#8fe3ff',7);
}
export function drawDesk(s,x,y,agent,color){
  const active=behaviorFor(agent)==='working';
  oval(s,x,y+22,47,21,'#00000030');
  round(s,x-15,y+23,30,24,'#2b3844',9);round(s,x-11,y+27,22,15,'#3d4f61',6);
  round(s,x-43,y-12,86,37,'#3a4653',8);round(s,x-43,y-16,86,33,'#5b7186',8,'#232e38');
  round(s,x-39,y-13,78,4,'#7d95ab',2);
  round(s,x-24,y-24,48,29,'#1b2530',5);round(s,x-20,y-20,40,20,active?'#0e3a4d':'#274b5e',3);
  if(active){
    const tick=Math.floor(s.time*3+x);
    for(let row=0;row<4;row++)round(s,x-15,y-16+row*4,10+((row+tick)%4)*5,2,row%2?'#5ff2ff':'#b8f1ff',1);
  }
  round(s,x-3,y+4,6,5,'#2e3b47',2);round(s,x-13,y+8,26,3,'#2e3b47',1);
  round(s,x-16,y+12,32,5,'#1c2833',2);round(s,x+22,y+11,6,7,'#1c2833',3);
  round(s,x-35,y-4,9,10,color,3);oval(s,x-30,y-3,3,2,'#ffe27a');
}
const shells = ['#ffb65c','#bb9bff','#53dbca','#ff907f','#90ca63','#77b6ff','#ff95bd','#fbd875'];
const ink = '#122734';
function styleIndex(agent,i){
  const n = /^coder_(\d+)$/.exec(agent.id);
  return agent.id === 'quarterback' ? 0 : agent.id === 'qa_lead' ? 1 : n ? (+n[1]+1)%8 : i%8;
}

// A small enamel shell around a recessed display. All face coordinates follow the head.
function robot(s,x,y,agent,i,behavior,p){
  const v=styleIndex(agent,i), shell=shells[v], alert=behavior==='attention';
  const led=alert?'#ff735c':p.sleep?'#99bada':'#83ffef';
  const bob=p.lift, torso=y-bob;
  const hx=x+p.look*.7, hy=torso-31+(p.sleep?3:0)+(p.typing*.55);
  const joint='#47647b', ceramic='#f1f5f1';
  for(const side of [-1,1]){
    const foot=x+side*7, fy=y-Math.max(0,side*p.step)*5;
    round(s,foot-4,fy-10,8,10,joint,3,ink);
    round(s,foot-5,fy-4,10,7,ink,3);
    round(s,foot-4,fy-4,8,4,shell,2);
    const wave=p.greeting&&side===1;
    const raised=p.cheering||wave;
    const handX=x+side*(raised?22:15)+(wave?Math.sin(p.clock*18)*3:0);
    const handY=torso+(raised?-30:p.busy?-10+side*p.typing*2:-9+side*p.step*4);
    round(s,x+side*13-4,torso-18,8,11,joint,4,ink);
    if(raised)round(s,x+side*19-3,handY,6,torso-12-handY,ceramic,3,ink);
    round(s,handX-4,handY-4,8,8,shell,3,ink);
    round(s,handX-2,handY-3,4,2,'#ffffff99',1);
  }
  round(s,x-11,torso-22,22,17,ceramic,6,ink);
  round(s,x-9,torso-16,18,10,shell,3);
  round(s,x-5,torso-13,10,5,ink,2);
  for(let j=0;j<3;j++)round(s,x-3.5+j*2.6,torso-12,1.8,3,j===2&&p.sleep?joint:led,1);

  // Eight silhouettes: headset, twin fins, aerials, ear caps and folding handles.
  if(v===1||v===5){
    for(const side of [-1,1]){
      round(s,hx+side*11-3,hy-16,6,10,ink,3);
      round(s,hx+side*11-2,hy-15,4,7,shell,2);
    }
  }else if(v===3||v===6){
    round(s,hx-9,hy-16,18,10,ink,4);
    round(s,hx-6,hy-14,12,7,shell,3);
  }else{
    const tip=hx+(v===2?-7:v===4?7:0);
    round(s,tip-1,hy-18,2,9,ink,1);
    oval(s,tip,hy-18,4,4,ink);
    oval(s,tip,hy-18,2.7,2.7,alert?'#ff3b30':v===0?'#ffe07a':led);
  }
  for(const side of [-1,1]){
    round(s,hx+side*17-3,hy-6,6,14,ink,3);
    round(s,hx+side*17-2,hy-5,4,10,shell,2);
  }
  round(s,hx-17,hy-12,34,25,'#94aabe',v%2?11:8,ink);
  round(s,hx-16,hy-11,32,21,shell,v%2?10:7);
  round(s,hx-10,hy-10,17,2,'#ffffffa0',1);
  round(s,hx-14,hy-7,28,17,ink,7);
  round(s,hx-11,hy-6,22,4,'#274456',2);
  for(const side of [-1,1]){
    const ex=hx+side*6+p.look, ey=hy+1;
    if(p.blink) round(s,ex-3,ey,6,2,led,1);
    else if(p.greeting||p.cheering){
      round(s,ex-3,ey-2,6,3,led,1);
      round(s,ex-3,ey,2,2,led,1);round(s,ex+1,ey,2,2,led,1);
    }else{
      round(s,ex-2.3,ey-4,4.6,8,led,2);
      oval(s,ex-.6,ey-2.3,1,1,'#fff');
    }
    round(s,hx+side*10-1.5,hy+5,3,1.5,'#ff9b91',1);
  }
  round(s,hx-2,hy+4,4,1.6,led,1);
  if(v===0||v===4){
    round(s,hx+10,hy+6,9,2,joint,1);
    round(s,hx+8,hy+5,5,4,ceramic,2,ink);
  }
}

export function drawPerson(s,x,y,agent,i,behavior){
  const p=poseFor(s,agent,behavior), chosen=agent.id===s.selectedId, hover=agent.id===s.hoveredId;
  oval(s,x,y+1,21,6,chosen?'#ffe484':hover?'#8ef7fa':'#19263270');
  oval(s,x,y+1,17,4,'#142633ad');
  // Leave headroom between the four rows of charging pods.
  s.ctx.save();
  if(p.resting){s.ctx.translate(x,y);s.ctx.scale(.9,.87);s.ctx.translate(-x,-y);}
  robot(s,x,y,agent,i,behavior,p);
  s.ctx.restore();
  if(p.busy){
    if(agent.status==='reviewing'||agent.status==='testing'){
      const dx=x+17+p.look,dy=y-16-p.lift;
      round(s,dx+3,dy+3,4,8,ink,2);
      oval(s,dx,dy,7,7,ink);oval(s,dx,dy,5,5,'#99e4ff');oval(s,dx-1,dy-2,2,1,'#fff');
    }else{
      round(s,x-14,y-10,28,8,ink,3);
      for(let k=0;k<6;k++)round(s,x-11+k*4,y-8,3,3,Math.floor(p.clock*9)%6===k?'#ffe07a':'#77abc4',1);
    }
  }else if(p.resting&&!p.sleep){
    round(s,x+11,y-16-p.sip*7,9,10,'#ffebbb',3,ink);
    oval(s,x+15.5,y-15-p.sip*7,3,1.5,'#905633');
  }
  if(!p.walking&&!p.greeting&&!p.cheering){
    const symbol=behavior==='attention'?'!':p.sleep?'Z':p.busy?
      ({testing:'✓',reviewing:'?',coding:'<>',building:'#',planning:'…'}[agent.status]||'…'):'';
    if(symbol){
      const by=y-46-p.lift;
      round(s,x+18,by,18,15,behavior==='attention'?'#ff3b30':ink,5,'#dcebf2');
      s.text(symbol,x+27,by+11,behavior==='attention'?'#fff':'#abfff3',10);
    }
  }
  s.hitAreas.push({id:agent.id,x,y:y-18,w:46,h:57});
  if(!p.walking||chosen||hover){
    round(s,x-28,y+6,56,14,chosen?'#ffe27a':ink,5,chosen?'#8a6d1e':'#89a1b2');
    s.text(shortLabel(agent),x,y+16,chosen?'#3a2f00':'#f1f7ff',8);
  }
}

export function drawPortrait(canvas,agent,index){
  canvas.width=96;canvas.height=112;
  const ctx=canvas.getContext('2d');
  ctx.scale(2,2);
  const s={ctx,time:0,reducedMotion:true};
  const behavior=behaviorFor(agent);
  robot(s,24,51,agent,index,behavior,poseFor(s,agent,behavior));
}
export function drawFront(s){
  round(s,132,364,272,13,'#2e3b47',4);round(s,497,364,275,13,'#2e3b47',4);
  s.rect(139,364,265,3,'#5b7186');s.rect(497,364,267,3,'#5b7186');
  round(s,410,369,81,12,'#1e2830',4);s.text('POWER ON',450,392,'#8fe3ff',8);
}

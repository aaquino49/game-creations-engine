import { behaviorFor } from './engine.js';
import { poseFor, shortLabel } from './crew.js';

function round(s,x,y,w,h,fill,r=6,stroke){
  const c=s.ctx;c.beginPath();c.roundRect(x,y,w,h,r);c.fillStyle=fill;c.fill();
  if(stroke){c.strokeStyle=stroke;c.lineWidth=1.5;c.stroke();}
}
function oval(s,x,y,rx,ry,fill){const c=s.ctx;c.beginPath();c.ellipse(x,y,rx,ry,0,0,Math.PI*2);c.fillStyle=fill;c.fill();}
function plant(s,x,y){
  round(s,x-9,y,18,14,'#b85c38',4);round(s,x-11,y-2,22,5,'#e08a5a',2);
  round(s,x-2,y-20,4,22,'#4e8b3d',2);
  oval(s,x-7,y-15,10,5,'#6fbf5a');oval(s,x+7,y-21,10,6,'#8fd47a');oval(s,x-1,y-28,6,10,'#5aa84e');
}
function foodBase(s,x,y,i){
  const v=i%8;
  if(v===0){round(s,x-11,y-36,22,18,'#e8b96a',5,'#a87b3a');round(s,x-11,y-36,22,6,'#f7e3b0',3);} // toast
  else if(v===1){oval(s,x,y-27,12,10,'#f2b8c6');oval(s,x,y-27,6,5,'#fff3e0');oval(s,x-5,y-30,1.5,1.5,'#e25a7a');oval(s,x+2,y-26,1.5,1.5,'#5a9fe2');oval(s,x+5,y-31,1.5,1.5,'#5ac46a');oval(s,x-1,y-24,1.5,1.5,'#f2d35a');} // donut
  else if(v===2){oval(s,x,y-27,11,13,'#7ab86a');oval(s,x,y-27,6,8,'#f2e6a0');oval(s,x,y-29,2.5,3,'#7a4a2a');} // avocado
  else if(v===3){round(s,x-9,y-34,18,16,'#e28a9a',4,'#a85a6a');oval(s,x,y-35,7,4,'#fff3f0');oval(s,x,y-38,2,2,'#e23b3b');} // cupcake
  else if(v===4){round(s,x-11,y-36,22,16,'#2b2b2b',4);round(s,x-11,y-33,22,4,'#f2f2f2',1);round(s,x-11,y-28,22,4,'#e25a7a',1);round(s,x-11,y-24,22,3,'#f2f2f2',1);} // sushi
  else if(v===5){oval(s,x,y-27,11,11,'#e05252');oval(s,x-3,y-32,3,2,'#a0e07a');} // tomato
  else if(v===6){oval(s,x,y-26,7,9,'#3f9e4d');oval(s,x-6,y-24,6,6,'#3f9e4d');oval(s,x+6,y-24,6,6,'#4fbf5f');round(s,x-2,y-20,4,6,'#d7e6c0',2);} // broccoli
  else{oval(s,x,y-27,13,10,'#ffffff',);oval(s,x+1,y-27,5,5,'#f2b93b');} // fried egg
  return v;
}
export function drawOffice(s){
  // Diner test-kitchen shares the cartoon floor plan coordinates.
  round(s,100,59,700,334,'#b85c38',22);
  round(s,110,371,680,28,'#8a4a30',8);
  round(s,133,83,640,298,'#d98a5a',12);
  round(s,132,70,640,302,'#f7e8d5',10,'#b85c38');
  round(s,140,97,622,268,'#fdf3e3',5);
  for(let x=142;x<759;x+=31)for(let y=100;y<364;y+=29){
    if(((x-142)/31+(y-100)/29)%2===0)round(s,x,y,29,27,'#f2c9c9',2);
  }
  round(s,132,70,640,31,'#c93b3b',8);
  for(let ax=141;ax<762;ax+=31)round(s,ax,70,15,31,Math.floor(ax/31)%2?'#ffffff':'#c93b3b',2);
  s.rect(141,96,621,5,'#a87b3a');
  for(const x of [163,646]){
    round(s,x,76,95,18,'#fff8e8',4,'#a87b3a');
    round(s,x+4,79,87,11,'#3a4a3a',2);
    s.text('MENU',x+47,87,'#fff8e8',6);
  }
  round(s,615,105,143,254,'#f2d8a8',6);
  round(s,610,105,5,77,'#a87b3a',2);round(s,610,244,5,116,'#a87b3a',2);
  // Pantry: fridge, toaster, coffee pot where the sofa was.
  round(s,643,141,30,33,'#d7e6f2',5,'#5a7a8a');round(s,648,144,20,12,'#8fb8d8',2);
  round(s,682,144,30,22,'#e8b96a',5,'#a87b3a');round(s,688,148,18,4,'#5a3a1a',1);
  round(s,638,146,10,29,'#c9a86a',5);round(s,713,146,10,29,'#c9a86a',5);
  oval(s,680,205,30,13,'#d8b58a30');round(s,652,189,56,23,'#fff8e8',9,'#a87b3a');
  round(s,662,195,14,9,'#f2c9c9',3);oval(s,693,201,5,4,'#7ab86a');
  round(s,644,303,75,30,'#e8b96a',5);round(s,642,301,79,7,'#f7d8a8',3);
  round(s,655,279,29,23,'#3a4a3a',5);round(s,660,283,19,10,'#7ab86a',2);
  round(s,667,296,8,7,'#fff8e8',2);round(s,697,294,9,8,'#fff8e8',2);
  round(s,730,281,16,23,'#3a4a3a',6);round(s,727,301,22,33,'#fff8e8',5);
  oval(s,733,311,2,2,'#3a4a3a');oval(s,742,311,2,2,'#c93b3b');
  round(s,645,237,73,39,'#fff8e8',6);round(s,650,242,63,29,'#f2d8a8',3);
  round(s,657,247,14,16,'#f7e3b0',2);round(s,681,245,21,10,'#c9e6c9',2);round(s,690,259,17,8,'#f2c9c9',2);
  round(s,147,214,23,54,'#d7e6f2',4,'#5a7a8a');
  for(let i=0;i<3;i++){round(s,150,218+i*15,17,13,'#fff8e8',2);round(s,156,222+i*15,5,2,'#8a4a30',1);}
  round(s,334,326,108,28,'#fff8e8',8);s.text('fresh · tasty · done',388,343,'#8a4a30',7);
  plant(s,158,119);plant(s,744,347);
  for(const [x,y]of [[89,137],[808,137],[89,304],[808,304]]){
    round(s,x-3,y-7,6,22,'#8a5a3a',3);oval(s,x,y-22,21,22,'#e05252');oval(s,x-9,y-17,16,15,'#e06a5a');oval(s,x+6,y-29,15,15,'#e07a6a');
  }
}
export function drawDesk(s,x,y,agent,color){
  const active=behaviorFor(agent)==='working';
  oval(s,x,y+22,47,21,'#a87b3a30');
  round(s,x-15,y+23,30,24,'#8a5a3a',9);round(s,x-11,y+27,22,15,'#c9a86a',6);
  round(s,x-43,y-12,86,37,'#e8b96a',8);round(s,x-43,y-16,86,33,'#fdf3e3',8,'#a87b3a');
  round(s,x-39,y-13,78,4,'#f7d8a8',2);
  // Plate + cutting board + laptop.
  oval(s,x-28,y-2,10,7,'#ffffff',);oval(s,x-28,y-2,6,4,active?'#f2b93b':'#e8b96a');
  round(s,x-8,y-6,16,10,'#d7b078',2);
  round(s,x+8,y-24,30,29,'#5a4a3a',3);round(s,x+11,y-21,24,20,active?'#b8e6c9':'#8fb8a8',2);
  if(active){for(let row=0;row<3;row++)round(s,x+14,y-17+row*4,10+(row%2)*5,1,row%2?'#3a6a4a':'#e8fff0',.5);}
  round(s,x-3,y+4,6,5,'#8a5a3a',2);round(s,x-13,y+8,26,3,'#8a5a3a',1);
  round(s,x-16,y+12,32,5,'#fff8e8',2);round(s,x+22,y+11,6,7,'#fff8e8',3);
  round(s,x-35,y-4,9,10,color,3);oval(s,x-30,y-3,3,2,'#fff8e8');
}
export function drawPerson(s,x,y,agent,i,behavior,color){
  const chosen=agent.id===s.selectedId,hover=agent.id===s.hoveredId;
  const p=poseFor(s,agent,behavior), alert=behavior==='attention';
  const body=y-p.lift, ink='#512c20';
  oval(s,x,y+1,chosen||hover?19:14,5,chosen?'#ffc244':hover?'#a5c88580':'#8a4a3040');
  for(const side of [-1,1]){
    const fy=y-Math.max(0,p.step*side)*5;
    round(s,x+side*5-3,fy-11,6,12,'#f2c9a0',3);
    round(s,x+side*6-5,fy-3,10,5,'#813e2a',2);
    const wave=p.cheering||(p.greeting&&side===1);
    const dx=x+side*(wave?19:14)+(wave?Math.sin(p.clock*18)*3:0);
    const dy=body+(wave?-28:p.busy?-16+p.typing*side*2:-10+p.step*4*side);
    round(s,dx-3,Math.min(body-18,dy),6,Math.abs(body-18-dy)+3,'#f5b985',3);
    oval(s,dx,dy,4,4,'#fff7e3');
  }
  round(s,x-10,body-20,20,15,color,5,'#94502c');
  round(s,x-6,body-16,12,10,'#fff5dc',2);
  round(s,x-4,body-11,8,3,color,1);
  const hx=x+p.look*.65;
  s.ctx.save();
  s.ctx.translate(hx,body-28);s.ctx.scale(1.28,1.24);s.ctx.translate(-hx,28-body);
  foodBase(s,hx,body,i);
  s.ctx.restore();
  for(const side of [-1,1]){
    const ex=hx+side*5+p.look*.6;
    if(p.blink||p.greeting)round(s,ex-2,body-29,4,2,ink,1);
    else{
      oval(s,ex,body-29,2.7,3.4,'#fff4cf');
      oval(s,ex,body-29,1.9,2.6,ink);
      oval(s,ex-.5,body-30, .7,.8,'#fff');
    }
    oval(s,hx+side*9,body-25,2.5,1.5,'#f26862ab');
  }
  if(alert)oval(s,hx,body-24,2,2,ink);
  else{const c=s.ctx;c.beginPath();c.arc(hx,body-26,3,.25,Math.PI-.25);c.strokeStyle=ink;c.lineWidth=1.4;c.stroke();}
  if(p.busy){
    for(let n=0;n<2;n++){
      const h=(p.clock*7+4*n)%9;
      oval(s,hx+Math.sin(h*.6)*2,body-43-h,1.8,2.4,'#ffffffaa');
    }
  }else if(p.resting&&!p.sleep){
    round(s,x+11,body-18-p.sip*7,9,10,'#fffbed',2,'#a87b3a');
  }
  if(!p.walking&&(alert||p.sleep)){
    round(s,x+16,body-43,18,15,'#fff8e8',5,'#c9a8a8');
    s.text(alert?'!':'z',x+25,body-32,alert?'#be3b34':'#805833',10);
  }
  s.hitAreas.push({id:agent.id,x,y:y-15,w:46,h:57});
  if(p.walking&&!chosen&&!hover)return;
  round(s,x-27,y+6,54,14,chosen?'#9a422f':'#fff4df',5,chosen?'#802b21':'#bb8666');
  s.text(shortLabel(agent),x,y+16,chosen?'#fff8dd':'#74341f',8);
}
export function drawFront(s){
  round(s,132,364,272,13,'#c93b3b',4);round(s,497,364,275,13,'#c93b3b',4);
  s.rect(139,364,265,3,'#ffffff');s.rect(497,364,267,3,'#ffffff');
  round(s,410,369,81,12,'#8a2a2a',4);s.text('NOW SERVING',450,392,'#fff8e8',8);
}

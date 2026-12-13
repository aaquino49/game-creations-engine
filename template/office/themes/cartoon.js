import { behaviorFor } from './engine.js';
import { poseFor, shortLabel } from './crew.js';

function round(s,x,y,w,h,fill,r=6,stroke){
  const c=s.ctx;c.beginPath();c.roundRect(x,y,w,h,r);c.fillStyle=fill;c.fill();
  if(stroke){c.strokeStyle=stroke;c.lineWidth=1.5;c.stroke();}
}
function oval(s,x,y,rx,ry,fill){const c=s.ctx;c.beginPath();c.ellipse(x,y,rx,ry,0,0,Math.PI*2);c.fillStyle=fill;c.fill();}
function plant(s,x,y){
  round(s,x-9,y,18,14,'#c89069',4);round(s,x-11,y-2,22,5,'#dfb18b',2);
  round(s,x-2,y-20,4,22,'#648b4d',2);
  oval(s,x-7,y-15,10,5,'#87b86b');oval(s,x+7,y-21,10,6,'#a0c87b');oval(s,x-1,y-28,6,10,'#72a75f');
}
export function drawCartoonOffice(s){
  // Warm, rounded office artwork shares coordinates with the siege floor plan.
  round(s,100,59,700,334,'#b8cda5',22);
  round(s,110,371,680,28,'#c1c6ae',8);
  round(s,133,83,640,298,'#94b3a4',12);
  round(s,132,70,640,302,'#e6d6b3',10,'#90ad9a');
  round(s,140,97,622,268,'#f1e5c7',5);
  for(let x=142;x<759;x+=31)for(let y=100;y<364;y+=29){
    if(((x-142)/31+(y-100)/29)%2===0)round(s,x,y,29,27,'#e9ddbd',2);
  }
  round(s,132,70,640,31,'#9bbfb8',8);
  s.rect(141,96,621,5,'#7fa59b');
  for(const x of [163,646]){
    round(s,x,76,95,18,'#eaf3e8',4,'#749f96');
    round(s,x+4,79,87,11,'#bbdce0',2);s.rect(x+46,77,3,15,'#f8f2d6');
  }
  round(s,615,105,143,254,'#c6d9c0',6);
  round(s,610,105,5,77,'#8cac90',2);round(s,610,244,5,116,'#8cac90',2);
  // Soft sofa and coffee corner, matching the established office arrangement.
  round(s,643,141,77,33,'#759e9d',9,'#5e8585');
  round(s,648,144,30,22,'#a9ccbd',5);round(s,682,144,30,22,'#a9ccbd',5);
  round(s,638,146,10,29,'#7ba5a0',5);round(s,713,146,10,29,'#7ba5a0',5);
  oval(s,680,205,30,13,'#b3bc9c30');round(s,652,189,56,23,'#d9b58a',9,'#b18c68');
  round(s,662,195,14,9,'#fff1d3',3);oval(s,693,201,5,4,'#739a80');
  round(s,644,303,75,30,'#d5b386',5);round(s,642,301,79,7,'#edd3a4',3);
  round(s,655,279,29,23,'#657c72',5);round(s,660,283,19,10,'#b8d8c2',2);
  round(s,667,296,8,7,'#fff4d7',2);round(s,697,294,9,8,'#fff4d7',2);
  round(s,730,281,16,23,'#a7d5dc',6);round(s,727,301,22,33,'#e6ead9',5);
  oval(s,733,311,2,2,'#6ea0c3');oval(s,742,311,2,2,'#cb8b73');
  round(s,645,237,73,39,'#8baa8b',6);round(s,650,242,63,29,'#c7b686',3);
  round(s,657,247,14,16,'#fff0b5',2);round(s,681,245,21,10,'#d1e4c8',2);round(s,690,259,17,8,'#edc5ab',2);
  round(s,147,214,23,54,'#abbca4',4,'#879f8b');
  for(let i=0;i<3;i++){round(s,150,218+i*15,17,13,'#d2d9bb',2);round(s,156,222+i*15,5,2,'#819b84',1);}
  round(s,334,326,108,28,'#b1cbbb',8);s.text('make something lovely',388,343,'#60846c',7);
  plant(s,158,119);plant(s,744,347);
  for(const [x,y]of [[89,137],[808,137],[89,304],[808,304]]){
    round(s,x-3,y-7,6,22,'#9c9971',3);oval(s,x,y-22,21,22,'#92b879');oval(s,x-9,y-17,16,15,'#a8c789');oval(s,x+6,y-29,15,15,'#b3cf94');
  }
}
export function drawCartoonDesk(s,x,y,agent,color){
  const active=behaviorFor(agent)==='working';
  oval(s,x,y+22,47,21,'#9d9f7f20');
  round(s,x-15,y+23,30,24,'#8ea9a1',9);round(s,x-11,y+27,22,15,'#b0c8bc',6);
  round(s,x-43,y-12,86,37,'#b1906d',8);round(s,x-43,y-16,86,33,'#e5c89c',8,'#be9a73');
  round(s,x-39,y-13,78,4,'#f6dfb8',2);
  round(s,x-24,y-24,48,29,'#516e66',5);round(s,x-20,y-20,40,20,active?'#a9d9c5':'#89aea1',3);
  if(active){for(let row=0;row<4;row++)round(s,x-15,y-16+row*4,12+(row%3)*6,1,row%2?'#719c84':'#e3f1c9',.5);}
  round(s,x-3,y+4,6,5,'#719385',2);round(s,x-13,y+8,26,3,'#719385',1);
  round(s,x-16,y+12,32,5,'#fcf3da',2);round(s,x+22,y+11,6,7,'#fcf3da',3);
  round(s,x-35,y-4,9,10,color,3);oval(s,x-30,y-3,3,2,'#fdf0d0');
}
export function drawCartoonPerson(s,x,y,agent,i,behavior,color){
  const chosen=agent.id===s.selectedId,hover=agent.id===s.hoveredId;
  const p=poseFor(s,agent,behavior), alert=behavior==='attention';
  const hair=['#583d39','#a44c32','#374252','#754038','#bc8046','#49545e'][i%6];
  const skin=['#ffcf9e','#bb7250','#f0b882','#8e5238','#ffd7af'][i%5];
  const head=x+p.look*.65, top=y-30-p.lift+(p.sleep?3:0), ink='#343a44';
  oval(s,x,y+1,chosen||hover?19:15,5,chosen?'#ffce62':hover?'#94c988':'#526c5766');
  for(const side of [-1,1]){
    const foot=y-4*Math.max(0,p.step*side);
    round(s,x+side*5-3,foot-12,6,12,'#45536c',3);
    round(s,x+side*6-5,foot-3,10,5,ink,2);
    round(s,x+side*6-4,foot-3,8,2,'#fcf2d5',1);
    const wave=p.cheering||(side===1&&p.greeting);
    const dx=x+side*(wave?18:13)+(wave?Math.sin(p.clock*16)*2:0);
    const dy=y-p.lift+(wave?-29:p.busy?-16+p.typing*2*side:-9+p.step*4*side);
    round(s,dx-4,Math.min(y-20,dy),8,Math.abs(y-20-dy)+4,color,4,'#32474b66');
    oval(s,dx,dy,4,4,skin);
  }
  round(s,x-11,y-23-p.lift,22,18,color,6,'#334e5f99');
  round(s,x-6,y-12-p.lift,12,5,'#ffffff60',2);
  round(s,x-1,y-20-p.lift,2,9,'#fff9df',1);
  if(i%3===1)oval(s,head+10,top-9,7,7,hair);
  round(s,head-14,top-12,28,24,hair,11);
  round(s,head-13,top-9,26,21,skin,10);
  for(const side of [-1,1]){
    const eye=head+side*5+p.look*.6;
    if(p.blink||p.greeting)round(s,eye-2,top+2,4,1.6,ink,1);
    else oval(s,eye,top+2,1.8,2.6,ink);
    oval(s,head+side*9,top+5,2.5,1.3,'#d95c5877');
    if(i%4===0)round(s,head+side*6-5,top-2,10,8,'#ffffff15',3,ink);
  }
  if(i%4===0)round(s,head-2,top+1,4,1.5,ink,1);
  if(alert)oval(s,head,top+7,1.8,2,ink);
  else {const c=s.ctx;c.beginPath();c.arc(head,top+5,3,.25,Math.PI-.25);c.strokeStyle='#783e35';c.lineWidth=1.4;c.stroke();}
  oval(s,head-4,top-8,10,5,hair);oval(s,head+8,top-7,6,5,hair);
  if(i%3===2){
    round(s,head-14,top-14,27,9,color,5,ink);
    round(s,head-6,top-8,24,4,ink,2);
  }
  if(p.resting&&!p.sleep)round(s,x+10,y-17-p.sip*7,10,10,'#fff7df',3,'#886248');
  if((alert||p.sleep)&&!p.walking){
    round(s,x+16,y-43,18,15,'#fff7de',5,'#937858');
    s.text(alert?'!':'z',x+25,y-32,alert?'#bb4020':'#537552',10);
  }
  s.hitAreas.push({id:agent.id,x,y:y-15,w:46,h:57});
  if(p.walking&&!chosen&&!hover)return;
  round(s,x-27,y+6,54,14,chosen?'#395c49':'#f9f8e9',5,chosen?'#3d6550':'#9fae91');
  s.text(shortLabel(agent),x,y+16,chosen?'#fff8dd':'#334835',8);
}
export function drawCartoonFront(s){
  round(s,132,364,272,13,'#9eb8a1',4);round(s,497,364,275,13,'#9eb8a1',4);
  s.rect(139,364,265,3,'#cddbc0');s.rect(497,364,267,3,'#cddbc0');
  round(s,410,369,81,12,'#b4bba0',4);s.text('WELCOME IN',450,392,'#648266',8);
}

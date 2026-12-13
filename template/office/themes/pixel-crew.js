// Shared pixel characters. Coordinates are relative to the soles, on a 24×28 grid.
import { phaseFor, poseFor } from './crew.js';

const styles = [
  // hair, trim, skin, shirt, shadow
  ['#899bb3','#d6efee','#ffce99','#ff835b','#ad4243'],
  ['#2c3049','#596487','#ad694f','#42dbb0','#147d7b'],
  ['#842d54','#e64d65','#ffd39d','#66baff','#3156ad'],
  ['#342642','#79579b','#b47754','#bf92ff','#6c51aa'],
  ['#663831','#ab643e','#edac74','#ffdd65','#c47731'],
  ['#894329','#e47936','#ffcb9a','#ff9340','#b34434'],
  ['#253555','#516784','#d99671','#59dfee','#2179ab'],
  ['#643f56','#a16d68','#ffdbb6','#fd9cbc','#ae4c80'],
];
const ink='#202336', white='#fff4d8';
function styleFor(id,i){
  if(id==='quarterback'||id==='claude')return 0;
  if(id==='qa_lead'||id==='codex')return 1;
  const coder=/^coder_(\d+)$/.exec(id);
  return coder?2+(Number(coder[1])+5)%6:i%styles.length;
}

export function drawWorker(c,x,y,agent,index,p,{zoom=1,siege=false,seated=false,selected=false,alert=false}={}){
  const v=styleFor(agent.id,index), [hair,trim,skin,shirt,shade]=styles[v];
  c.save();
  c.translate(Math.round(x),Math.round(y)); c.scale(zoom,zoom);
  const r=(x,y,w,h,color)=>{c.fillStyle=color;c.fillRect(Math.round(x),Math.round(y),w,h);};
  const box=(x,y,w,h,color)=>{r(x+1,y,w-2,h,color);r(x,y+1,w,h-2,color);};
  const lift=Math.round(p.lift*.65), bottom=seated?5:0;
  if(selected){box(-10,-2,20,4,'#ffe084');r(-6,1,12,1,'#fff9bf');}
  r(-7,-1,14,2,'#121b3066');
  const step=Math.round(p.step*2);
  if(!seated)for(const d of [-1,1]){
    const foot=d*3, fy=-Math.max(0,d*step)-lift;
    r(foot-2,fy-7,4,7,ink);r(foot-1,fy-6,2,4,'#464a68');
    r(foot-2+(d<0?-1:0),fy-2,5,2,ink);r(foot-1,fy-2,3,1,'#adbfcd');
  }
  c.translate(0,bottom-lift);
  const headY=(p.sleep?1:0)+(p.typing>.75?1:0);
  box(-6,-14,12,10,ink);r(-5,-13,10,8,shade);r(-4,-12,8,6,shirt);
  r(-1,-12,2,7,shade);r(-3,-11,5,1,white);r(2,-9,2,2,white);
  if(siege){r(-5,-8,10,2,'#414857');r(-1,-8,2,2,'#ffe18c');r(-5,-12,10,2,'#ffad45');}
  for(const d of [-1,1]){
    const raised=p.cheering||(p.greeting&&d===1);
    const handX=d*(raised?9:6)+(raised?Math.round(Math.sin(p.clock*17)):0);
    const handY=raised?-18:p.busy?-9+Math.round(p.typing*d):p.walking?-9+d*step:-7;
    box(d*6-2,Math.min(-12,handY),4,Math.abs(handY+12)+3,ink);
    r(d*6-1,Math.min(-11,handY),2,Math.abs(handY+11)+2,shirt);
    if(raised)r(d===1?6:-10,-15,4,3,shirt);
    box(handX-2,handY-2,5,5,ink);r(handX-1,handY-1,3,3,skin);
  }
  c.save();
  c.translate(Math.round(p.look*.5),headY);
  // Ponytail, buns, headphones and glasses remain recognizable in both outfits.
  if(v===2||v===7) {box(-11,-24,7,10,ink);box(-10,-23,6,8,hair);r(-9,-22,4,2,trim);}
  if(v===3||v===6)for(const d of [-1,1]){box(6*d-3,-26,6,6,ink);box(6*d-2,-25,4,4,hair);}
  box(-8,-23,16,12,ink);box(-6,-25,12,14,ink);
  box(-7,-22,14,10,skin);r(-5,-12,10,1,skin);
  box(-7,-24,14,6,hair);r(-7,-21,2,6,hair);r(5,-21,2,5,hair);
  r(-5,-23,8,1,trim);r(-6,-22,3,1,trim);
  if(v%2){r(-4,-20,5,2,hair);r(-3,-19,2,2,hair);}else r(2,-20,3,2,hair);
  if(v===4||v===5){box(-7,-25,14,5,shade);r(-6,-24,12,3,shirt);r(-6,-21,15,2,ink);r(0,-21,9,1,shirt);}
  if(v===1||v===2||siege){
    r(-6,-24,12,1,ink);
    for(const d of [-1,1]){box(d*7-2,-20,4,7,ink);r(d*7-1,-19,2,5,siege?'#9ca988':shirt);}
  }
  if(v===0||v===6){
    for(const d of [-1,1]){r(d*3-2,-19,5,5,ink);r(d*3-1,-18,3,3,'#c9f3fa');}
    r(-1,-18,3,1,ink);
  }
  for(const d of [-1,1]){
    const ex=d*3+Math.round(p.look*.45);
    if(p.blink||p.greeting||p.cheering){
      r(ex-1,-16,3,1,ink);
      if(!p.blink){r(ex,-17,1,1,ink);r(ex,-16,1,1,skin);}
    }else{r(ex,-18,2,3,ink);r(ex,-18,1,1,white);}
    r(d*4-1,-14,2,1,'#d87362');
  }
  r(-1,-13,3,1,ink);
  if(alert)r(0,-14,1,2,ink);
  if(p.greeting||p.cheering)r(0,-12,1,1,'#ce4863');
  c.restore();
  if(p.busy){
    if(agent.status==='reviewing'||agent.status==='testing'){
      const dx=7+Math.round(p.look*.5);
      r(dx,-8,2,4,ink);box(dx-3,-13,7,7,ink);box(dx-2,-12,5,5,'#76cdef');r(dx-1,-11,2,1,white);
    } else if(agent.status==='planning'){
      r(4,-12,6,8,ink);r(5,-11,4,6,white);r(6,-10,3,1,shade);r(6,-8,2,1,shade);
    } else {
      r(-6,-7,12,3,ink);
      for(let k=0;k<5;k++)r(-5+k*2,-6,1,1,k===Math.floor(p.clock*8)%5?'#ffda69':'#b4e5ef');
    }
  }else if(p.resting&&!p.sleep&&!siege){
    const my=-11-Math.round(p.sip*4);
    r(5,my,5,5,ink);r(6,my,3,4,white);r(6,my,3,1,'#884933');r(9,my+1,2,2,white);
  }
  c.restore();
}

export function drawPortrait(canvas,agent,index,siege){
  canvas.width=24;canvas.height=28;
  const p=poseFor({reducedMotion:true},agent,'station');
  drawWorker(canvas.getContext('2d'),12,27,agent,index,p,{siege});
}

export function drawClassic(ctx,ch,time,still,selected) {
  const walking=ch.mode==='walk', seated=ch.mode==='couch', asleep=ch.mode==='floor'||(seated&&!ch.targetKey.startsWith('bench:'));
  const t=still?0:time, clock=t+phaseFor(ch.id)*13;
  const greeting=!still&&ch.greetUntil>t, cheering=!still&&ch.cheerUntil>t;
  const step=walking&&!still?Math.sin(clock*15):0;
  const busy=ch.typing&&!walking&&!greeting&&!cheering;
  const p={clock,walking,greeting,cheering,busy,step,sleep:asleep&&!greeting,
    resting:!walking&&!busy&&!greeting&&!cheering,blink:(asleep&&!greeting)||(!still&&clock%3.6<.14),
    lift:still?0:cheering?5*Math.abs(Math.sin(clock*9)):walking?Math.abs(step)*2:Math.sin(clock*2.5),
    look:still||greeting?0:walking?ch.facing*2:Math.sin(clock*1.8)*1.5,
    typing:busy&&!still&&clock%4<3?Math.sin(clock*17):0,sip:still?0:Math.max(0,Math.sin(clock*1.3))**4};
  ctx.save();
  ctx.translate(Math.round(ch.x),Math.round(ch.y));
  if(ch.mode==='floor'){ctx.translate(12,-7);ctx.rotate(-Math.PI/2);}
  drawWorker(ctx,0,0,{id:ch.agent,status:ch.activity},ch.index,p,{seated,selected});
  ctx.restore();
}

// The silhouette and gait stay tied to the same zombie through its whole appearance.
export function drawZombie(c,x,y,id,time,fallen=false,still=false) {
  const kind=id%5, frozen=fallen||still;
  const phase=frozen?0:time*[7,5,9,6,8][kind]+id*1.83;
  const step=Math.sin(phase), bob=frozen?0:Math.round(Math.abs(step)*2);
  const skin=['#9fd868','#7cc79c','#b6cc65','#8fc3ae','#74cc79'][kind];
  const jacket=['#876282','#dc8741','#468a85','#6384ad','#be5862'][kind];
  const outline='#182f31', shade='#467359';
  const r=(a,b,w,h,color)=>{ c.fillStyle=color;c.fillRect(Math.round(a),Math.round(b),w,h); };
  c.save();c.translate(Math.round(x),Math.round(y));
  const scale=[1.6,1.8,1.45,1.65,1.55][kind];c.scale(scale,scale);
  if(!fallen)r(-9,-1,18,2,'#13292177');
  for(const d of [-1,1]){
    const fx=d*3+Math.round(d*step*2),fy=-Math.round(Math.max(0,d*step)*3);
    r(fx-2,fy-7,4,7,outline);r(fx-1,fy-5,2,4,'#48535d');r(fx-4,fy-2,6,2,outline);
  }
  c.translate(0,-bob);
  const reach=frozen?0:Math.round(Math.sin(phase*.5)*2);
  r(-12,-12+reach,10,4,outline);r(-14,-12+reach,5,3,skin);
  r(-6,-13,12,9,outline);r(-5,-12,10,7,jacket);
  r(-4,-8,2,4,shade);r(1,-9,2,5,'#394d49');r(2,-6,3,2,jacket);
  r(1,-11,5,4,outline);r(-7,-10-reach,11,4,outline);
  r(-7,-9-reach,10,2,skin);r(-10,-10-reach,4,3,skin);
  c.translate(-2+(frozen?0:Math.round(Math.sin(phase*.5))),0);
  r(-8,-21,15,10,outline);r(-6,-23,11,13,outline);
  r(-7,-20,13,8,skin);r(-5,-22,10,10,skin);r(5,-18,3,4,shade);
  r(-7,-20,3,1,'#ddf191');r(3,-15,2,2,shade);
  // Messy tufts, a beanie, a sprout, cracked spectacles or a swept-back crest.
  if(kind===0){r(-5,-23,10,3,shade);r(-4,-25,2,4,shade);r(2,-24,3,4,shade);}
  if(kind===1){r(-6,-24,12,4,'#a45133');r(-8,-22,15,3,'#ffc663');r(0,-26,4,3,'#ffdf99');}
  if(kind===2){r(-1,-26,2,5,shade);r(-5,-27,5,3,'#9fe751');r(1,-26,4,2,'#66b449');}
  if(kind===3){r(-8,-19,15,2,outline);r(-4,-22,10,2,'#b8d5cd');}
  if(kind===4){r(-5,-23,12,3,'#4c3654');r(-1,-25,9,3,'#915685');r(4,-22,3,5,'#4c3654');}
  for(const ex of [-5,1]){
    r(ex-2,-19,5,5,outline);r(ex-1,-18,3,3,'#ffe49c');r(ex-1,-17,1,2,'#a3442b');
  }
  const gape=frozen?0:Math.round((1+Math.sin(phase*.55))*.8);
  r(-5,-14,8,2+gape,outline);r(-4,-14,2,1,white);r(1,-14,1,2,white);
  c.restore();
}

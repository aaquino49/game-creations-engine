import { poseFor, shortLabel } from './crew.js';

const cream='#fff6db', ink='#24213b';
const colors=['#ff9458','#7adbc3','#f880ac','#ffcf52','#b59aff','#78bef9','#f46756','#badd77','#f295cc','#78dbef','#ffc4a4','#dfb771'];
function box(c,x,y,w,h,r,fill,stroke) {
  c.beginPath();c.roundRect(x,y,w,h,r);c.fillStyle=fill;c.fill();
  if(stroke){c.strokeStyle=stroke;c.lineWidth=1.6;c.stroke();}
}
function dot(c,x,y,w,h,fill,angle=0) {
  c.beginPath();c.ellipse(x,y,w,h,angle,0,Math.PI*2);c.fillStyle=fill;c.fill();
}
function line(c,x,y,u,v,width,color) {
  c.beginPath();c.moveTo(x,y);c.lineTo(u,v);c.strokeStyle=color;c.lineWidth=width;c.stroke();
}
function time(s) { return s.reducedMotion ? 0 : s.time; }

function mushroom(c,x,y,r,hue) {
  box(c,x-r*.28,y-r,r*.56,r,4,cream);
  box(c,x-r,y-r*1.7,r*2,r,[r,r,4,4],hue,'#6c3a39');
  dot(c,x,y-r*.79,r*.86,r*.18,'#f9cab0');
  dot(c,x-r*.39,y-r*1.29,r*.21,r*.14,cream,-.36);
  dot(c,x+r*.36,y-r*1.13,r*.15,r*.12,cream);
}
function grove(s) {
  const c=s.ctx,t=time(s);
  for(let n=0;n<26;n++) {
    const x=45+n*33;
    box(c,x,32,14+n%4*4,370,6,'#325c48');
    for(const y of [62,364]) dot(c,x,y+15*Math.sin(n*19),42,38,n%2?'#467853':'#386f50');
  }
  box(c,113,95,676,301,42,'#553f34');
  box(c,114,88,674,297,42,'#a26b46');
  for(let i=0;i<13;i++){
    const y=91+i*22;
    box(c,129,y,643,21,6,['#e8bb78','#efc586','#e9b579'][i%3]);
    for(let j=0;j<4;j++) {
      const x=145+(i*83+j*154)%580;
      box(c,x,y,2,21,1,'#ce955d');dot(c,x+8,y+5,1.5,1.5,'#ac7246');
      dot(c,x+34,y+13,17,1.4,'#ce955d66');
    }
  }
  box(c,614,103,143,256,40,'#68854a','#49693e');
  box(c,620,109,131,244,37,'#9ebb69','#d6dc85');
  for(let row=0;row<4;row++) for(const x of [658,719]){
    const y=137+row*66;
    dot(c,x,y,26,16,'#62874e');dot(c,x,y-4,26,15,'#c5dc72',-.22);
    line(c,x-16,y+1,x+16,y-9,1.8,'#91b359');
  }
  for(const x of [115,786]){
    box(c,x-17,49,34,329,17,'#744934');
    box(c,x-11,59,11,292,6,'#975e3a');
    for(let n=0;n<10;n++){
      const y=83+n*32;
      for(const d of [-1,1]) dot(c,x+d*16,y+8*Math.sin(n),20,9,n%2?'#638e45':'#85ac4f',d*.6);
    }
    for(const y of [141,290]) {
      mushroom(c,x-6,y,22,'#eb6049');mushroom(c,x+18,y+7,13,'#f59144');
    }
  }
  for(let n=0;n<23;n++){
    const x=104+n*31;
    for(const base of [66,382]) {
      if(base>350 && x>357 && x<543)continue;
      const y=base+Math.sin(n*14)*7;
      dot(c,x,y,27,19,n%2?'#78a444':'#51834d');
      dot(c,x-7,y-8,12,6,'#a6c855',-.3+n%3*.45);
    }
  }
  for(const y of [70,380])for(const x of [117,205,294,340,578,672,762]){
    for(let j=0;j<5;j++){
      const a=j*2*Math.PI/5;
      dot(c,x+6*Math.sin(a),y+6*Math.cos(a),4,4,'#fff5b5');
    }
    dot(c,x,y,4,4,'#f8a433');
  }
  for(let i=0;i<3;i++)box(c,365+i*6,377+i*9,170-i*12,8,3,'#b57c4b','#704433');
  for(const x of [168,248,625,720]){
    line(c,x,66,x,94,2,'#594632');
    dot(c,x,99,19,19,'#ffd04f55');box(c,x-7,89,14,20,5,'#ffc952','#744934');
    box(c,x-3,93,6,12,3,'#fff5a6');
  }
  for(let i=0;i<26;i++){
    const x=75+(i*157)%740+Math.sin(t+i)*7,y=55+(i*41)%344+Math.cos(t*1.4+i)*10;
    dot(c,x,y,4+Math.sin(t*3+i),5,'#fff58344');dot(c,x,y,1.6,1.6,'#fffca1');
  }
}

function reef(s){
  const c=s.ctx,t=time(s);
  for(let i=0;i<12;i++) {
    const x=70+i*75;
    line(c,x,33,x-110,410,28,'#70f2ff0b');
    for(let j=0;j<3;j++){
      const y=411-(t*14+i*73+j*128)%367;
      dot(c,x+Math.sin(y/30)*6,y,4,4,'#95f9ff4a');
      dot(c,x+Math.sin(y/30)*6-1,y-1,1,1,'#bdf7ff');
    }
  }
  for(let i=0;i<8;i++){
    const x=42+(i*119+t*22)%800,y=71+Math.sin(i*5+t)*12;
    dot(c,x,y,12,6,i%2?'#ffad63':'#76e2d4');
    dot(c,x-12,y,4,7,'#ffd990');dot(c,x+6,y-1,1.6,1.6,ink);
  }
  box(c,102,96,694,303,75,'#092237');
  box(c,107,88,684,298,70,'#3e9da2','#97eee0');
  box(c,120,101,658,271,57,'#185675','#113855');
  for(let i=0;i<10;i++) for(let j=0;j<5;j++){
    const x=156+i*62,y=131+j*52;
    box(c,x-29,y-23,59,49,10,(i+j)%2?'#256881':'#27617d');
    dot(c,x-21,y-15,2,2,'#438aa0');
  }
  box(c,618,103,147,256,46,'#124160','#5dbbb9');
  for(let j=0;j<4;j++)for(const x of [659,722]){
    const y=131+j*66;
    dot(c,x,y,27,26,'#368194');dot(c,x,y,23,22,'#0e314d');
    dot(c,x,y+5,21,15,'#287694');dot(c,x-13,y-11,6,3,'#adf5f2',-.7);
  }
  for(const x of [119,781]){
    for(const y of [144,232,320]){
      dot(c,x,y,26,26,'#ffbf69');dot(c,x,y,21,21,'#133e57');dot(c,x,y,18,18,'#2bb1cb');
      dot(c,x-6,y-7,9,5,'#b1fff3',-.5);
      for(const d of [-1,1])dot(c,x+20*d,y,2,2,ink);
    }
  }
  for(let i=0;i<17;i++){
    const x=90+i*45,y=390+Math.sin(i)*10;
    dot(c,x,y,30,14,'#154159');
    for(let j=-1;j<2;j++)dot(c,x+8*j,y-11,5,14+(i+j)%4*2,i%3?'#38c1ad':'#fb847a',j*.55+Math.sin(t+i)*.14);
    dot(c,x,y+3,13,6,'#4b91a4');
  }
}

function moon(s){
  const c=s.ctx,t=time(s);
  for(let i=0;i<106;i++){
    const x=61+i*83%778,y=43+i*113%388;
    const r=1+.55*Math.sin(t*2+i);
    dot(c,x,y,r,r,'#d9e0ff');
    if(i%10===0)line(c,x-4,y,x+4,y,1,'#c6e2ff');
  }
  dot(c,702,99,53,53,'#8671de');
  dot(c,711,93,44,44,'#bba1ff');
  for(let i=0;i<3;i++)dot(c,701,99+i*4,85,5,i===0?'#ffe3b0':'#ea9d85',-.26);
  dot(c,159,80,25,25,'#ffa56e');dot(c,150,83,17,18,'#db7669');
  box(c,99,119,691,272,32,'#202546','#8e99d3');
  box(c,109,112,672,263,26,'#525e90','#cbdffa');
  for(let i=0;i<8;i++)for(let j=0;j<3;j++){
    const x=125+i*80,y=123+j*82;
    box(c,x,y,77,79,11,'#394673');
    box(c,x+6,y+5,65,67,9,'#404e7d');
    for(const d of [9,66])dot(c,x+d,y+10,2,2,'#6574a4');
  }
  for(const x of [118,777]){
    for(const y of [151,232,313]){
      box(c,x-14,y-36,28,73,8,'#b5bfdd',ink);
      box(c,x-10,y-21,20,42,5,'#252e53');
      for(let j=0;j<5;j++)box(c,x-7,y-16+j*7,14,4,2,j===Math.floor(t*3)%5?'#f99479':'#71e4f4');
    }
    for(const y of [132,310])for(let j=0;j<6;j++)
      box(c,x+(x<450?-43:17),y+j*11,26,9,1,'#4255a8','#8c91eb');
  }
  box(c,611,111,148,253,22,'#282d53','#aa91f9');
  for(const y of [138,204,270,336])for(const x of [659,718]){
    dot(c,x,y,27,14,'#906de0');dot(c,x,y-2,24,13,'#20294b');
    dot(c,x,y-2,17,8,'#594a93');
  }
  for(let x=151;x<760;x+=44)box(c,x,377,31,4,2,'#7be8ee');
}

// All three crews share the scene clock and movement routes. Origin is the feet.
function character(c,kind,i,p,alert) {
  const hue=colors[i%colors.length], t=p.clock, look=p.look*.7;
  const bob=kind==='reef'?Math.sin(t*3)*2:0;
  c.save();c.translate(0,-p.lift+bob);
  if(kind==='reef'){
    for(let j=-2;j<=2;j++){
      const swing=Math.sin(t*4+j)*2+p.step*j;
      line(c,j*5,-13,j*7+swing,-5,6,hue);
      dot(c,j*7+swing,-5,3.4,4,hue);
      dot(c,j*7+swing,-4,1.6,1.5,cream);
    }
    dot(c,look,-24,17,17,ink);dot(c,look,-24,15.6,15.6,hue);
    dot(c,look-6,-34,5,2.4,'#ffffff96',-.36);
    for(let j=0;j<=i%4;j++)dot(c,look+3+j*3,-34+j*2,1.4,1.4,cream);
    box(c,-13,-18,26,6,3,ink);box(c,-11,-17,22,3,1,'#5ee5d8');
  } else {
    if(kind==='moon'){
      const tip=17+Math.sin(t*3)*3;
      line(c,8,-7,tip,-12,6,hue);dot(c,tip,-13,3.5,5,cream);
      box(c,-14,-22,28,15,5,'#919dcc',ink);
    }
    for(const d of [-1,1]){
      const fy=-7-Math.max(0,d*p.step)*5;
      box(c,d*5-4,fy,8,7,3,kind==='moon'?cream:'#714235',ink);
    }
    box(c,-10,-22,20,17,6,kind==='moon'?cream:hue,ink);
    if(kind==='grove'){
      dot(c,0,-24,14,13,'#ffd49e');
      box(c,-16,-30,32,16,8,cream,'#7e4736');
      mushroom(c,look,-18,17+i%3,hue);
      // Bring the face in front of the cap stem.
      box(c,-13,-30,26,15,6,cream);
      if(i%2===0)dot(c,look+5,-47,6,3,'#94d85e',-.65);
      box(c,-11,-16,22,4,2,'#476834');
      dot(c,4,-13,2.3,2.3,'#ffdc54');
    } else {
      dot(c,0,-28,20,20,ink);dot(c,0,-28,18.5,18.5,'#e8edff');
      dot(c,0,-28,16.5,16.5,'#32335d');
      for(const d of [-1,1]){
        dot(c,look+d*9,-35,4,7,hue,d*.42);
        dot(c,look+d*9,-35,2,4,'#ffada5',d*.42);
        box(c,d*19-3,-32,6,12,3,hue,ink);
      }
      dot(c,look,-26,13,11,hue);dot(c,look,-22,9,6,cream);
      for(let j=-1;j<=1;j++)box(c,look+j*3-1,-37,2,5,1,'#30223c66');
      dot(c,-10,-39,5,1.6,'#ffffffac',-.64);
      box(c,-6,-13,12,6,2,ink);box(c,-4,-12,5,3,1,hue);
    }
  }
  const face=kind==='moon'?-27:-24;
  for(const d of [-1,1]){
    const ex=look+d*5;
    if(p.blink||p.cheering||p.greeting)box(c,ex-2,face,4,1.7,1,ink);
    else {
      dot(c,ex,face,2,2.8,ink);dot(c,ex+.5,face-1, .7,.8,cream);
    }
    dot(c,look+d*9,face+3,2.3,1.4,'#ed685b99');
    if(kind==='moon')line(c,look+d*8,face+4,look+d*14,face+5,1,ink);
    if(i%4===0)box(c,ex-4.6,face-4,9,8,3,'#ffffff18',ink);
    const wave=p.cheering||(p.greeting&&d===1);
    const handX=d*(wave?21:p.busy?7:13)+(wave?Math.sin(t*14)*3:0);
    const handY=wave?-27:p.busy?-11+d*p.typing*2:p.walking?-11+d*p.step*4:-9;
    line(c,d*9,-14,handX,handY,5,hue);
    dot(c,handX,handY,4.4,4.4,ink);dot(c,handX,handY,3.2,3.2,kind==='reef'?hue:cream);
  }
  if(alert||p.cheering)dot(c,look,face+5,2,2,ink);
  else {
    const y=face+3;
    line(c,look-2,y,look,y+2,1.4,ink);line(c,look,y+2,look+2,y,1.4,ink);
  }
  if(p.busy){
    box(c,-10,-9,20,5,2,ink);
    for(let j=0;j<5;j++)box(c,-8+j*3.5,-8,2,2,1,j===Math.floor(t*8)%5?hue:cream);
  }else if(p.resting&&!p.sleep){
    const y=-14-p.sip*7;
    box(c,6,y,9,10,3,cream,ink);dot(c,10,y+1,3.6,1.4,'#965e41');
  }
  c.restore();
}

function desk(s,x,y,agent,kind){
  const c=s.ctx,t=time(s), active=['coding','testing','reviewing','planning'].includes(agent.status);
  const grove=kind==='grove', sea=kind==='reef';
  const base=grove?'#885238':sea?'#143b54':'#202444';
  const top=grove?'#ffd389':sea?'#64c6c4':'#c5c9f2';
  const light=grove?'#e5ee86':sea?'#78fff0':'#c593ff';
  box(c,x-42,y+5,84,21,7,'#101a342f');
  box(c,x-41,y,82,21,sea?10:4,base,ink);
  box(c,x-42,y-3,84,14,sea?8:4,top,base);
  if(grove){
    mushroom(c,x-29,y+2,9,'#f16c44');
    dot(c,x+31,y,8,4,'#679345',-.5);
  } else if(sea){
    for(let j=0;j<3;j++)dot(c,x-30+j*6,y+4,2,2,base);
    dot(c,x+30,y-3,6,8,'#afe6ef');dot(c,x+30,y-1,5,5,'#ec827a');
    line(c,x+30,y-10,x+30,y-15,6,'#afe6ef');
  } else {
    line(c,x-30,y,x-30,y-14,2,ink);dot(c,x-30,y-15,3,3,'#ff9595');
    for(let j=0;j<3;j++)box(c,x+21+j*5,y-1,3,5,1,base);
  }
  box(c,x-19,y-18,38,23,5,base,ink);
  box(c,x-16,y-15,32,17,3,active?'#173447':'#394c60');
  if(active)for(let j=0;j<3;j++)box(c,x-13,y-12+j*4,8+(Math.floor(t*3)+j*5)%16,2,1,j===1?cream:light);
  else dot(c,x,y-7,3,3,light);
}

function makeTheme(id,label,background,tagline,drawOffice){
  return {
    id,label,background,tagline,drawOffice,
    kicker:label.toUpperCase()+' VIEW',title:label,ariaName:label+' development office',
    toggleText:'Off · '+label+' — switch on for siege',
    drawDesk(s,x,y,agent){desk(s,x,y,agent,id);},
    drawFront(){}, // The continuous scenery sits behind the crew and their labels.
    drawPortrait(canvas,agent,i){
      canvas.width=96;canvas.height=112;
      const c=canvas.getContext('2d');
      c.translate(48,106);c.scale(2,2);
      character(c,id,i,poseFor({reducedMotion:true},agent,'station'),false);
    },
    drawPerson(s,x,y,agent,i,behavior){
      const c=s.ctx,p=poseFor(s,agent,behavior);
      const selected=s.selectedId===agent.id, hover=s.hoveredId===agent.id;
      const alert=behavior==='attention';
      dot(c,x,y,20,5,selected||hover?'#ffdc69':'#1214264d');
      c.save();c.translate(x,y);character(c,id,i,p,alert);c.restore();
      s.hitAreas.push({id:agent.id,x,y:y-18,w:46,h:57});
      if(!p.walking && (alert||p.sleep||p.busy)){
        const symbol=alert?'!':p.sleep?'z':({testing:'QA',reviewing:'?',planning:'…'})[agent.status]||'<>';
        const badgeY=y-(p.sleep?45:64), badgeX=x+(p.sleep?19:30);
        box(c,badgeX,badgeY,19,14,5,alert?'#ba3c39':ink);
        s.text(symbol,badgeX+9,badgeY+10,cream,9);
      }
      if(!p.walking||hover||selected){
        box(c,x-28,y+4,56,14,5,selected?'#ffde78':ink);
        s.text(shortLabel(agent),x,y+14,selected?ink:cream,8);
      }
    },
  };
}
export const newOffices={
  grove:makeTheme('grove','Mushroom Grove','#244c40','GROW SOMETHING TOGETHER',grove),
  reef:makeTheme('reef','Deep Sea Lab','#0c3451','UNDERWATER RESEARCH DIVISION',reef),
  moon:makeTheme('moon','Moonbase Cats','#14172f','LUNAR DEVELOPMENT UNIT',moon),
};

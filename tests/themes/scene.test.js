import test from 'node:test';
import assert from 'node:assert/strict';
import { WorldScene, offDutyPos } from '../../template/office/themes/scene.js';

test('scene toggles keep one frame loop, pause when hidden, and fully release resources',()=>{
  let next=0;const frames=new Map(),listeners=new Map();let observed=0,disconnected=0,canvasListeners=0;
  const originals=Object.fromEntries(['document','requestAnimationFrame','cancelAnimationFrame','ResizeObserver'].map(key=>[key,globalThis[key]]));
  globalThis.document={hidden:false,addEventListener:(key,fn)=>listeners.set(key,fn),removeEventListener:key=>listeners.delete(key)};
  globalThis.requestAnimationFrame=fn=>{frames.set(++next,fn);return next;};
  globalThis.cancelAnimationFrame=id=>frames.delete(id);
  globalThis.ResizeObserver=class{observe(){observed++;}disconnect(){disconnected++;}};
  const canvas={getContext:()=>({}),getBoundingClientRect:()=>({width:0,height:0}),addEventListener:()=>canvasListeners++,removeEventListener:()=>canvasListeners--};
  try{
    const selections=[];let boards=0;
    const scene=new WorldScene(canvas,{onSelect:id=>selections.push(id),onWhiteboard:()=>boards++});
    assert.equal(frames.size,1);
    for(let i=0;i<30;i++)scene.setMode(i%2===0);
    assert.equal(frames.size,1);assert.equal(observed,1);
    scene.setPaused(true);assert.equal(frames.size,0);scene.setPaused(false);assert.equal(frames.size,1);
    document.hidden=true;listeners.get('visibilitychange')();assert.equal(frames.size,0);
    document.hidden=false;listeners.get('visibilitychange')();assert.equal(frames.size,1);
    scene.setReducedMotion(true);assert.equal(frames.size,0);
    scene.setReducedMotion(false);assert.equal(frames.size,1);
    for(const siege of [false,true]){
      scene.setMode(siege);scene.scale=2;scene.offsetX=30;scene.offsetY=40;
      scene.hitAreas=[{id:'nova',x:100,y:120,w:46,h:56},{id:'whiteboard',type:'whiteboard',x:300,y:80,w:200,h:60}];
      canvas.getBoundingClientRect=()=>({width:0,height:0,left:10,top:20});
      scene.click({clientX:240,clientY:300});scene.click({clientX:640,clientY:220});
    }
    assert.deepEqual(selections,['nova','nova']);assert.equal(boards,2);
    scene.destroy();assert.equal(frames.size,0);assert.equal(disconnected,1);assert.equal(canvasListeners,0);assert.equal(listeners.size,0);
  }finally{for(const [key,value]of Object.entries(originals)){if(value===undefined)delete globalThis[key];else globalThis[key]=value;}}
});

test('off-duty agents never overlap and stay on the office floor (7 and 12 agents)',()=>{
  // Hit box and nameplate rectangles as drawPerson places them around (x, y).
  const hit=([x,y])=>({x:x-23,y:y-15-28.5,w:46,h:57}),plate=([x,y])=>({x:x-27,y:y+8,w:54,h:14});
  const overlap=(a,b)=>a.x<b.x+b.w&&b.x<a.x+a.w&&a.y<b.y+b.h&&b.y<a.y+a.h;
  for(const n of [7,12]){
    const spots=Array.from({length:n},(_,i)=>offDutyPos(i));
    for(const [x,y] of spots)assert.ok(x>=140&&x<=762&&y>=97&&y<=365,`spot ${x},${y} is off the floor`);
    for(const box of [hit,plate])for(let i=0;i<n;i++)for(let j=i+1;j<n;j++)
      assert.ok(!overlap(box(spots[i]),box(spots[j])),`${n} agents: spots ${i} and ${j} overlap`);
  }
});

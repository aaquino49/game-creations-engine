import test from 'node:test';
import assert from 'node:assert/strict';
import { CombatAudio } from '../../template/office/themes/audio.js';

function fakeContext(){
  const parameter=()=>({value:0,setValueAtTime(value){this.value=value;},linearRampToValueAtTime(){},exponentialRampToValueAtTime(){}});
  const node=()=>({connect(){},disconnect(){},start(){},stop(){this.stopped=true;},gain:parameter(),frequency:parameter()});
  return {currentTime:0,sampleRate:1000,state:'suspended',destination:{},resumes:0,closed:false,
    createGain:node,createBuffer:()=>({getChannelData:()=>new Float32Array(600)}),createBufferSource:node,createBiquadFilter:node,createOscillator:node,
    async resume(){this.resumes++;this.state='running';},async close(){this.closed=true;this.state='closed';}};
}
test('sound is muted by default and does not create an audio context without a user request',()=>{
  let creates=0;const audio=new CombatAudio({createContext:()=>{creates++;return fakeContext();}});
  audio.setActive(true);assert.equal(audio.play('shot'),false);assert.equal(creates,0);assert.equal(audio.enabled,false);
});
test('enabling creates one context and muting immediately silences all active effects',async()=>{
  const context=fakeContext();let creates=0;const audio=new CombatAudio({createContext:()=>{creates++;return context;}});
  audio.setActive(true);await audio.setEnabled(true);assert.equal(audio.enabled,true);assert.equal(audio.master.gain.value,.22);
  for(const type of ['shot','machine','grenade','hit','explosion','horde'])assert.equal(audio.play(type),true);
  assert.ok(audio.voices.size>0);await audio.setEnabled(false);assert.equal(audio.master.gain.value,0);assert.equal(audio.voices.size,0);
  assert.equal(audio.play('shot'),false);await audio.setEnabled(true);assert.equal(creates,1);audio.destroy();assert.equal(context.closed,true);
});
test('pausing, hiding, or disabling the scene stops sound while retaining the chosen sound setting',async()=>{
  const audio=new CombatAudio({createContext:fakeContext});audio.setActive(true);await audio.setEnabled(true);audio.play('shot');
  audio.setActive(false);assert.equal(audio.enabled,true);assert.equal(audio.voices.size,0);assert.equal(audio.master.gain.value,0);assert.equal(audio.play('explosion'),false);
  audio.setActive(true);assert.equal(audio.play('shot'),true);audio.destroy();
});
test('a rapid mute while audio resumes cannot turn sound back on',async()=>{
  const context=fakeContext();let finish;
  context.resume=()=>new Promise(resolve=>{finish=()=>{context.state='running';resolve();};});
  const audio=new CombatAudio({createContext:()=>context});audio.setActive(true);
  const enabling=audio.setEnabled(true);await audio.setEnabled(false);finish();await enabling;
  assert.equal(audio.enabled,false);assert.equal(audio.master.gain.value,0);audio.destroy();
});
test('unsupported or blocked audio stays muted and reports failure without creating voices',async()=>{
  const audio=new CombatAudio({createContext(){throw new Error('Unavailable');}});
  await assert.rejects(()=>audio.setEnabled(true),/Unavailable/);assert.equal(audio.enabled,false);assert.equal(audio.requested,false);assert.equal(audio.voices.size,0);
});

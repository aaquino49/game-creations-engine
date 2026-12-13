// Short, locally synthesized effects. No audio files, downloads, or background loops.
export class CombatAudio {
  constructor({createContext=()=>{
    const AudioContext=window.AudioContext||window.webkitAudioContext;
    if(!AudioContext)throw new Error('Sound is not supported by this browser.');
    return new AudioContext();
  }}={}){
    this.createContext=createContext;this.context=null;this.master=null;this.noise=null;
    this.enabled=false;this.active=false;this.requested=false;this.destroyed=false;
    this.voices=new Set();this.lastPlayed=new Map();this.generation=0;
  }
  async setEnabled(value){
    if(this.destroyed)return false;
    this.requested=Boolean(value);const generation=++this.generation;
    if(!value){this.enabled=false;this.silence();return false;}
    try{
      if(!this.context){
        const c=this.context=this.createContext();
        this.master=c.createGain();this.master.gain.value=0;this.master.connect(c.destination);
        this.noise=c.createBuffer(1,Math.ceil(c.sampleRate*.6),c.sampleRate);
        const data=this.noise.getChannelData(0);
        for(let i=0;i<data.length;i++)data[i]=Math.random()*2-1;
      }
      await this.context.resume();
      if(generation!==this.generation||!this.requested||this.destroyed)return false;
      if(this.context.state!=='running')throw new Error('Click the sound button again to allow audio.');
      this.enabled=true;this.updateGain();return true;
    }catch(error){
      if(generation===this.generation){this.enabled=false;this.requested=false;this.silence();throw error;}
      return false;
    }
  }
  setActive(value){this.active=Boolean(value);if(!this.active)this.silence();else this.updateGain();}
  updateGain(){if(this.master)this.master.gain.setValueAtTime(this.enabled && this.active ? .22 : 0,this.context.currentTime);}
  silence(){
    if(this.master)this.master.gain.setValueAtTime(0,this.context.currentTime);
    for(const voice of [...this.voices]){try{voice.source.stop();}catch{}voice.cleanup();}
    this.lastPlayed.clear();
  }
  voice(source,filter,duration,volume){
    const c=this.context;if(this.voices.size>=14)return false;
    const gain=c.createGain(),now=c.currentTime;
    gain.gain.setValueAtTime(.0001,now);gain.gain.linearRampToValueAtTime(volume,now+.004);
    gain.gain.exponentialRampToValueAtTime(.0001,now+duration);
    source.connect(filter||gain);if(filter)filter.connect(gain);gain.connect(this.master);
    const voice={source,cleanup:()=>{
      if(!this.voices.delete(voice))return;
      source.disconnect();filter?.disconnect();gain.disconnect();
    }};
    this.voices.add(voice);source.onended=voice.cleanup;
    source.start(now);source.stop(now+duration+.01);return true;
  }
  noiseEffect(duration,volume,frequency,kind='lowpass'){
    const c=this.context,source=c.createBufferSource(),filter=c.createBiquadFilter();
    source.buffer=this.noise;filter.type=kind;filter.frequency.value=frequency;
    return this.voice(source,filter,duration,volume);
  }
  tone(duration,volume,start,end,type='sine'){
    const c=this.context,source=c.createOscillator();source.type=type;
    source.frequency.setValueAtTime(start,c.currentTime);
    source.frequency.exponentialRampToValueAtTime(end,c.currentTime+duration);
    return this.voice(source,null,duration,volume);
  }
  play(type){
    if(!this.enabled||!this.active||!this.context||this.context.state!=='running'||this.voices.size>=12)return false;
    const now=this.context.currentTime,minGap=type==='hit'?.11:type==='machine'?.065:.04;
    if(now-(this.lastPlayed.get(type)??-Infinity)<minGap)return false;
    this.lastPlayed.set(type,now);
    if(type==='shot'||type==='machine'){
      this.noiseEffect(type==='machine'?.045:.075,type==='machine'?.27:.34,1800,'highpass');
      this.tone(.07,.14,155,60,'triangle');
    }else if(type==='explosion'){
      this.noiseEffect(.5,.65,850);this.tone(.45,.35,80,28);
    }else if(type==='grenade')this.noiseEffect(.14,.16,1500,'bandpass');
    else if(type==='hit')this.noiseEffect(.055,.13,650);
    else if(type==='horde')this.tone(.32,.12,130,65,'triangle');
    else return false;
    return true;
  }
  destroy(){
    this.destroyed=true;this.requested=false;this.enabled=false;this.generation++;
    this.silence();this.master?.disconnect();
    this.context?.close()?.catch(()=>{});
  }
}

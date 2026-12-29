/* SPDX-License-Identifier: AGPL-3.0-or-later. From the Groma website, copyright 2026 github.com/callil. Changed for Erect or Set, December 2026. */
{
/* ---------- sound: the same few notes as "Design your own" (builder.js), for the big wall and Parts ----------
   Loaded after site.js. It reads what the page is doing through site_ and changes nothing there. One mute for everything: this page, and the builder,
   which all follow the event erect-or-set-quiet and the word kept under that name in the browser. Browsers allow no sound before the first click, tap or key, so pointing is silent until then. */
const $=i=>document.getElementById(i),KEY='erect-or-set-quiet',clock=()=>performance.now()
let ac=null,quiet=false;try{quiet=localStorage.getItem(KEY)=='1'}catch{}
const ping=(f,g,len,type='sine')=>{if(quiet||ac?.state!='running')return;const t=ac.currentTime,o=ac.createOscillator(),a=ac.createGain();o.type=type;o.frequency.setValueAtTime(f,t);a.gain.setValueAtTime(g,t);a.gain.exponentialRampToValueAtTime(1e-4,t+len);o.connect(a).connect(ac.destination);o.start(t);o.stop(t+len)}
let ticked=0;const tick=()=>{const t=clock();if(t-ticked<45)return;ticked=t;ping(2400,.018,.025,'triangle')}
const tock=(g=1)=>ping(210+Math.random()*60,.07*g,.07)
const clunk=(g=1)=>{const f=.96+Math.random()*.08;for(const[a,b,c]of[[150,.16,.09],[523*f,.035,.22],[1187*f,.022,.3],[2130*f,.012,.16]])ping(a,b*g,c)}
/* a mouse press or a key is enough for a browser; a finger only counts once it lifts */
const wake=()=>{if(quiet)return;try{ac??=new AudioContext;if(ac.state!='running')ac.resume()}catch{}}
for(const e of['pointerdown','pointerup','keydown'])addEventListener(e,wake,true)

/* ---------- the button ---------- */
const b=document.createElement('button');b.type='button';b.id='sound';b.innerHTML='<svg viewBox="0 0 20 20" width="28" height="28" aria-hidden="true"><path d="M3 7.5h3L10 4v12l-4-3.5H3z"/><path class="w" d="M13 7.5a4 4 0 0 1 0 5M15.3 5a7.5 7.5 0 0 1 0 10"/></svg>'
{const s=b.firstChild;s.prepend(...[...s.children].map(p=>{const q=p.cloneNode();q.classList.add('rim');return q}))}   // a rim of paper around the lines, like the words have
$('tools').insertBefore(b,$('git'))
document.head.append(Object.assign(document.createElement('style'),{textContent:'#sound{line-height:0}#sound svg{display:block;fill:none;stroke:currentColor;stroke-width:1.5;overflow:visible}#sound .rim{stroke:var(--on);stroke-width:4.5;stroke-linejoin:round}#sound[aria-pressed=false] .w{display:none}'}))

const hush=q=>{quiet=q;b.setAttribute('aria-pressed',!q);b.title=b.ariaLabel=q?'Sound is off':'Sound is on'}
hush(quiet);addEventListener(KEY,e=>hush(e.detail))
addEventListener('storage',e=>{if(e.key==KEY)dispatchEvent(new CustomEvent(KEY,{detail:e.newValue=='1'}))})
b.onclick=()=>{const q=!quiet;try{localStorage.setItem(KEY,q?'1':'0')}catch{}dispatchEvent(new CustomEvent(KEY,{detail:q}));if(!q){wake();ac?.resume().then(()=>tock())}}

/* ---------- what is heard ---------- */
/* a drawer or a door knocks when it comes to its stop, and is heard again when it shuts */
const OPENS=/^d:/,LAMP=/^tasklamp/,moving=new Map;let watching=false
const watch=()=>{for(const[o,m]of moving){m.top=Math.max(m.top,o.e);if(!m.knocked&&o.e>.97){m.knocked=true;tock(.8)}
    if((o.key??o.name)!=thing&&o.e<.06){if(m.top>.15)clunk(.35);moving.delete(o)}}
  if(watching=moving.size>0)requestAnimationFrame(watch)}
let thing=null,at=null,hour=0,lamp=0
function heard(){if(!window.S_||!window.site_)return;const t=site_.thing()??null,n=site_.at(),was=at;at=n
  if(t!=thing){thing=t;if(lamp>0)clearTimeout(lamp);if(lamp<0)tock(1.2);lamp=0
    if(t!=null){tick();const o=OPENS.test(t)&&site_.all().flat().find(q=>(q.key??q.name)==t);if(o){moving.set(o,{top:o.e});if(!watching){watching=true;requestAnimationFrame(watch)}}
      if(LAMP.test(t))lamp=setTimeout(()=>{lamp=-1;tock(1.6)},700)}}   // the lamp takes that long to turn the day around
  if(!was)return
  /* a part comes off the wall toward you, and goes back; a picture only ticks */
  if(n[0]==was[0]&&n[1]!=was[1])n[0]=='room'?tick():n[1]>=0?clunk(.8):tock();else if(n[0]!=was[0]&&n[1]>=0)clunk(.8);else if(n[3]!=was[3]&&n[3]!=null&&n[0]!='wall')tick()
  /* the time under your hand: a tick for each hour, as a shelf ticks past the slots */
  const h=Math.floor(n[2]);if(h!=hour){hour=h;if($('top').classList.contains('day')||document.documentElement.classList.contains('timing'))tick()}}
for(const e of['pointermove','pointerup','keyup','scroll'])addEventListener(e,heard,{passive:true})
/* buttons, and the words that choose */
addEventListener('click',e=>{heard();const q=e.target.closest?.('#top button,#when');if(q&&q!=b&&q.type!='submit')tock()})
addEventListener('change',e=>{heard();if(e.target.closest?.('#sift'))tock()})
}

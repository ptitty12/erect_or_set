/* SPDX-License-Identifier: AGPL-3.0-or-later
   The page of the Groma website, https://github.com/callil/groma, copyright 2026 github.com/callil.
   Changed for Erect or Set, December 2026: parts come from data/parts.json, with their fit, cost and changes; our own wall; no gallery, objects, mailing list or visit counts. */
const HASH0=location.hash;
/* a link straight to a part: its own shapes are asked for at once, and a line says so until it is there */
if(HASH0.startsWith('#part/')){document.getElementById('load').hidden=false;PARTS_.then(j=>{const[,s,k]=HASH0.split('/'),p=j.parts.find(p=>p.slug==s);if(p){const z=p.sizes[k]??p.sizes[['one','32','48','24','37','16'].find(k=>p.sizes[k])??Object.keys(p.sizes)[0]];for(const n of new Set(z.bits.map(b=>j.boxes[b[0]]?.[6])))if(j.packs[n])Kit.pack(j.packs[n]).catch(()=>{})}else document.getElementById('load').hidden=true}).catch(()=>{document.getElementById('load').hidden=true})}
{
const $=i=>document.getElementById(i),K=Kit,{lerp,clamp,ease}=K,calm=matchMedia('(prefers-reduced-motion:reduce)').matches,TAU=2*Math.PI
/* Three views share one sun. wall: every layout down one long page, drawn live. parts: the same walls taken to pieces, one of each. room: the renders. */
/* one of each, from data/parts.json: how it is drawn, name, line, kind, and all the rest of it */
const FITS=['','bolt-on','one-post','hook-strip','rail','as-is'];let KINDS=['All'],PARTS=[],fit=0,from=1;const chosen=new Map
/* the size a part is shown in: the one picked for it, the chosen bay, or 32 in */
const keyOf=p=>chosen.get(p.slug)||(!p.lengths&&bay&&Object.keys(p.sizes).find(k=>bayOf(k)==bay))||(['one','32','48','24','37','16'].find(k=>p.sizes[k])??Object.keys(p.sizes)[0]),sizeOf=n=>PARTS[n][4].sizes[keyOf(PARTS[n][4])]
const fits=(p,f)=>!f||p.fit==f||f=='one-post'&&/ one post/.test(p.line)||p.also_fits?.includes(f)||p.fit=='adapter'&&(f=='rail'?p.slug=='rail':f=='hook-strip'?/^(hook-strip|bay-bridge)/.test(p.slug):false)
const shown=i=>{const p=PARTS[i][4];return(!from||(p.kind=='contraption')==(from==2))&&(!kind||PARTS[i][3]==kind)&&fits(p,FITS[fit])&&(!bay||p.lengths||Object.keys(p.sizes).some(k=>!bayOf(k)||bayOf(k)==bay))}
function stock(j){KINDS=['All',...j.groups.map(g=>g[1])];PARTS=j.parts.map(p=>[()=>pieces(p,keyOf(p)),p.name,p.line,1+j.groups.findIndex(g=>g[0]==p.group),p]);ORDER=PARTS.map((_,i)=>i)
  $('from').innerHTML=SETS.map(([,k],i)=>`<label><input type="radio" name="from" value="${i+1}"${i?'':' checked'}><span>${k}</span></label>`).join('');$('from').hidden=!j.parts.some(p=>p.kind=='contraption');if($('from').hidden)from=0;kinds_()}
/* two sets: what holds things, and whole gadgets. The kinds come after them, and only the kinds in the set that is picked: all of them at once would be a wall of words */
function kinds_(){const solo=$('from').hidden,on=KINDS.map((_,i)=>!i||PARTS.some(p=>p[3]==i&&(solo||(p[4].kind=='contraption')==(from==2))));$('kinds').hidden=!solo&&!from;$('kinds').innerHTML=KINDS.map((k,i)=>on[i]?`<label><input type="radio" name="kind" value="${i}"${i==kind?' checked':''}><span>${i||solo?k:'Every kind'}</span></label>`:'').join('')}
/* Horizon Time, by Paragon Day: how long until the sun next sets or rises. Here it rises at 6:24 and sets at 19:18. */
const{RISE,SET}=K,wrap=h=>((h%24)+24)%24,clock=(h,by=1)=>{h=wrap(h);const day=h>=RISE&&h<SET,m=Math.ceil(((day?SET:RISE)-h+24)%24*60/by-.5/by)*by;return`−${Math.floor(m/60)}:${String(m%60).padStart(2,'0')} ${day?'tilset':'tilrise'}`}
const bits=n=>PARTS[n][0](),END=m=>box_(m+'~')?m+'~':m   // a long bar is shown by one end
const V=K.view(...K.ISO),U=[Math.SQRT1_2,-1/Math.sqrt(6),2/Math.sqrt(6)],spot=(u,v)=>{const x=u/U[0];return[x,(v-x*U[1])/U[2]]}   // a place on the wall that lands u right and v up on screen
const stage=$('top'),cv=$('live'),phone=()=>innerWidth<=820
/* On a phone the big wall is a picture that scrolls with the page, so it stays under the finger: shot is a copy of the drawing, lying over the canvas (back) and under the words (stage). At the very top the live drawing shows instead */
const split=phone(),shot=split?document.createElement('canvas'):null;if(split){const back=document.createElement('div');back.id='back';back.append(document.createElement('div'));back.firstChild.append(cv);shot.id='shot';shot.hidden=true;stage.before(back,shot);stage.classList.add('split')}
let ORDER=[],kind=0,sort=0,bay=0,sifting=0;const NIGHT=23.6,FIRST=['day',NIGHT]   /* how the page opens: style and hour. Before: ['ink',21.5], ['room',9.5] */
let S,I=[],Q=[],here=-1,mode='wall',tour=!calm,since=0,hour=FIRST[1],W=0,H=0,cam,go0=null,anim=[],dirty=true,intro=calm?1e9:0,hover=null,ex=0,away=0,stops={wall:[],parts:[]},spin3=[0,0],room=null
const list=()=>mode=='room'?room.items.map(i=>[i.name,i.line]):ORDER.map(i=>[PARTS[i][1],PARTS[i][2]]),count=()=>list().length

/* The walls (and the parts) run down the page. The stage stays put while #run scrolls past, and the camera goes down with it. long: how many px there are to go; ys: how far down each one is */
const run=$('run'),long={wall:0,parts:0,room:0},ys={wall:[0],parts:[0]},rolls=()=>mode!='room'
/* the three views are sections of one page, with a short rest between them. off: where each begins */
const off={wall:0,parts:0,room:0},rest=()=>H*1.1,topOf=m=>run.offsetTop+(m=='wall'?0:HL+off[m]),gone=()=>mode=='wall'?0:clamp(scrollY-topOf(mode),0,long[mode]),section=()=>{const y=scrollY-topOf('parts');return y<-HL*SOON?'wall':y<off.room-rest()/2||!room?'parts':'room'}
const stretch=()=>{const ph=phone();long.room=room?Math.max(0,room.tall(W-(ph?24:40))-(H-(ph?152:204))):0;off.room=off.parts+long.parts+rest();run.style.height=H+HL+(room?off.room+long.room+rest()/2:off.parts+long.parts)+'px'},rollTo=(n,smooth)=>{if(mode=='wall')view('parts',1);const y=ys[mode],a=Math.floor(n),b=Math.min(a+1,y.length-1),v=lerp(y[a],y[b],n-a);scrollTo({top:topOf(mode)+long[mode]*clamp((v-y[0])/Math.max(1,y.at(-1)-y[0])),behavior:smooth&&!calm?'smooth':'instant'})}
/* which one the page is at, as a number with a fraction */
const at_=s=>{const y=ys[mode],L=long[mode];if(!L||!y||y.length<2)return 0;const v=lerp(y[0],y.at(-1),s/L);let i=0;while(i<y.length-2&&y[i+1]<=v)i++;return clamp(i+(y[i+1]>y[i]?(v-y[i])/(y[i+1]-y[i]):0),0,y.length-1)}
let s0=0,sIn=0;const TOP=()=>phone()?90:62
/* a part's name steps aside while it would run into the words along the top or the bottom */
const aside=s=>{const lo=phone()?84:94,hi=H-(phone()?80:104);for(const q of tops){const y=q.y-s,o=y<lo-q.h||y+q.h>hi?0:1;if(o!=q.o){q.o=o;q.e.style.opacity=o}}}
let tops=[];const measure=()=>{tops=[...$('caps').children,...$('tags').children].map(e=>({e,y:parseFloat(e.style.top)||0,h:e.offsetHeight||(e.parentNode.id=='caps'?62:18),o:-1}))}
function rolled(){if(!S)return;if(at_thing)point(null);const m=section();if(m!=mode&&!grab)return view(m);const s=gone(),d=s-s0;s0=s;const g=up(),y=s-g;$('tags').style.transform=$('caps').style.transform=`translate3d(0,${-y}px,0)`;const seen_=clamp(1-(g/HL-LAST*.85)/(LAST*.6));$('caps').style.opacity=g?seen_:1;$('tags').style.opacity=g&&!split?seen_:'';aside(y);if(big!=(big=atTop()?1:0)){hover=null;stage.classList.toggle('big',!!big);words();marks()}if(split){stage.classList.toggle('lift',up()<HL*.93);if(lifted()&&(shot.hidden||!rolled.o))shoot()}if(up()||rolled.o){rolled.o=up();if(!go0)cam=home();paint()}if(!rolls()){if(here>=0&&Math.abs(s-sIn)>70)go(-1,1);room.roll(s);return}
  if(here>=0){if(Math.abs(s-sIn)>70&&!go0)go(-1,1)}else{if(!go0)cam=home();const f=at_(s);if(!big&&(phone()?mode=='wall'&&hover!=Math.round(f):hover!=null)){hover=phone()?Math.round(f):null;words();marks()}}
  since=performance.now();dirty=true;wake()}
let movedAt=-1e4,pace=16,slow=0;addEventListener('scroll',()=>{movedAt=performance.now();rolled()},{passive:true})

/* ---------- the drawing ---------- */
/* the free part of the screen when everything is in view, and when one thing is */
const free=n=>phone()?{t:96,b:96,l:0,r:0}:n<0?{t:108,b:96,l:0,r:0}:{t:96,b:70,l:0,r:0}
/* The whole wall comes first and fills the screen, seen from the front. The page then turns it to the angle of everything below, and goes down to the layouts. HL: how many px that takes; ZH: how high above them its floor is; up(): how many px are left of it */
let HERO=[],TOP_=0,HL=0,ZH=0,big=0,rest_=calm?1:0;const YAW0=Math.sign(K.ISO[0])*.085;   // rest_: from 0 to 1, how far it has settled from straight on into its slight tilt
const up=()=>S&&mode!='room'?Math.max(0,topOf('parts')-scrollY):0,LAST=.14,SOON=split?.08:.5,atTop=()=>up()>HL*SOON,top_=()=>up()>=HL-1,lifted=()=>split&&HL&&up()>0&&!top_()   // SOON: how much of it is left when the parts start to come up from below

/* where the wall is wider than the screen a finger drags it sideways: slid is how far, in mm */
const WIDE=4900,HIGH=2700,K0_=()=>Math.max(W/WIDE,.86*H/HIGH),mid_=vw=>vw>WIDE?0:-WIDE/2+vw/2+90*clamp((3000-vw)/1500);   // the wall in mm, how large it is drawn, and what is in the middle of a narrow screen: the desk
let slid=0,drift=0;const slack=()=>{const vw=W/K0_(),c=mid_(vw);return vw>WIDE?[0,0]:[Math.min(0,-WIDE/2+vw/2-c),Math.max(0,WIDE/2-vw/2-c)]},slide_=x=>{const[a,b]=slack(),y=clamp(x,a,b);if(y!=x)drift=0;slid=y;if(!go0)cam=home();dirty=true}
function heroCam(u){const ph=phone(),K0=K0_(),vw=W/K0,q=.2,c0=[mid_(vw)+slid,-100,0];c0[2]=ZH+(.33*H/K0+100*Math.sin(q))/Math.cos(q)
  /* one move: it tilts from the first scroll, and has slid off the top before the tilt is done */
  const w=1-LAST,t=clamp(u/w),e=ease(t),r=ease(t*1.5),v=-HL*w/build.k/U[2],E=-20+HL*LAST/build.k/U[2]
  return{c:[lerp(c0[0],0,e),-100,E+v*(t-1)+(c0[2]-E+v)*(1-ease((t-.03)/.84))],k:Math.exp(lerp(Math.log(K0),Math.log(build.k),e)),yaw:lerp(YAW0*ease(rest_),K.ISO[0],r),pitch:lerp(q,K.ISO[1],r),deep:lerp(1700,230,e)}}
const HS=1.05,TURN=.76,LIFT_=4350;   // LIFT_: how far the wall's floor is above the parts, in mm. Smaller, and the parts follow it sooner
/* how far down the screen a line along the floor is (z up, y out from the wall) */
const foot=(z,y)=>{const q=cam?.pitch??0;return Math.abs(cam?.yaw??9)<.16?H/2-((z-cam.c[2])*Math.cos(q)+(y-cam.c[1])*Math.sin(q))*cam.k:1e9}
function home(){const g=up();if(split?g&&top_():g>HL*LAST)return heroCam(split?0:1-g/HL);const y=mode=='room'?long.parts:gone()-g;return{c:[0,-100,-20-y/build.k/U[2]],k:build.k}}
/* drawers and the crate: x is how far open, from 0 to 1 */
const pull=(L,x)=>{for(const i of L)if(i.pull)i.p[1]=i.shut-OPEN*x*i.pull}
function build(){I=[];HL=HERO.length?Math.round(split?H:H*HS):0;stops.wall=[[0,-100,0]];ys.wall=[0];const ph=phone(),p=free(-1),h=H-p.t-p.b,k=build.k=ph?.236*Math.min(W/393,1.5):W/(W<1100?4000:5300)
  if(HL){TOP_=h/2/k/U[2]+60;ZH=TOP_+LIFT_;for(const i of HERO)i.p[2]=ZH+i.z0}
  Q=[];lay();for(const q of Q){q.to=q.at;q.sz=q.big;q.on=q.n>=0?1:0}stretch()}
/* the pieces that pass the filter, each in its own cell. Pieces keep where they were (to) and get where they go (at), so a new filter slides them over */
function lay(){ORDER=PARTS.map((_,i)=>i).filter(shown);stops.parts=[];ys.parts=[];build.big=[];const old=new Map(Q.map(q=>[q.id,q])),next=[]
  const dims=i=>{const D=bits(i).map(e=>{const m=END(e.m),off=e.at,d=box_(m);return{...e,m,off,lo:d.lo.map((v,a)=>v+off[a]),hi:d.hi.map((v,a)=>v+off[a])}});return{D,lo:[0,1,2].map(a=>Math.min(...D.map(d=>d.lo[a]))),hi:[0,1,2].map(a=>Math.max(...D.map(d=>d.hi[a])))}},all=build.all=new Map(ORDER.map(i=>[i,dims(i)])),len=i=>{const d=all.get(i);return Math.max(...d.hi.map((v,a)=>v-d.lo[a]))}
  if(sort==1)ORDER.sort((a,b)=>PARTS[a][1].localeCompare(PARTS[b][1]));if(sort==2)ORDER.sort((a,b)=>len(b)-len(a))
  const ph=phone(),p=free(-1),h=H-p.t-p.b,k=build.k,n=ORDER.length,cols=ph?(n<5?2:3):Math.min(W>1300?7:W>1050?6:5,Math.max(4,Math.ceil(Math.sqrt(n*2)))),rows=Math.ceil(n/cols),cw=W/cols,lab=ph?38:30,ch=ph?clamp(h/rows,146,cw*1.25):clamp(h/rows,cw*.86,cw*1.15),ph_=rows*ch,pad=Math.max(0,(h-ph_)/2)
  $('tags').innerHTML=ORDER.map(i=>`<span>${PARTS[i][1]}${PARTS[i][4].original&&from!=2?' <i>New</i>':''}</span>`).join('')
  ORDER.forEach((i,n_)=>{const{D,lo,hi}=all.get(i),c=lo.map((v,a)=>(v+hi[a])/2),ext=[1e9,-1e9,1e9,-1e9]
    for(let q=0;q<8;q++){const r=K.app(V,[0,1,2].map(a=>(q>>a&1?hi:lo)[a]-c[a]));ext[0]=Math.min(ext[0],r[0]);ext[1]=Math.max(ext[1],r[0]);ext[2]=Math.min(ext[2],r[1]);ext[3]=Math.max(ext[3],r[1])}
    const w=ext[1]-ext[0],h_=ext[3]-ext[2],R=Math.hypot(...hi.map((v,a)=>v-c[a])),fit=Math.min(cw*.74/w,(ch-lab)*.78/h_)/k,sc=fit*(D[0].m.endsWith('~')?1:clamp((R/300)**.22,.5,1))
    const row=Math.floor(n_/cols),inRow=row==rows-1?n-cols*(rows-1):cols,u=(n_%cols-(inRow-1)/2)*cw/k,y=pad+(row+.5)*ch,v=(h/2-y+lab/2-off.parts)/k,deep=Math.max((hi[1]-lo[1])/2*sc,8),yy=-(deep+30),[X,Z]=spot(u,v)   // stands off the wall, moved so it still lands in its cell
    const to=[X,yy,Z],back_=K.app(V,to),want=K.app(V,[X,-100,Z]);to[0]+=(want[0]-back_[0])/U[0];to[2]+=(K.app(V,to)[1]-want[1])/U[2]
    stops.parts.push(to);ys.parts.push(y);build.big.push([w*sc,h_*sc])
    D.forEach((d,j)=>{const id=i+'.'+j,o=old.get(id),src=o?.src??I.find(q=>q.m==d.m)??I.find(q=>q.m==D[0].m)??null,g=src?.g,from=o?o.from:src?(g?src.p.map((v,a)=>v+g.o[a]):src.p.slice()):to.slice();next.push({id,m:d.m,col:d.col,clear:d.clear,dark:d.dark,mv:d.mv,off:d.off,part:i,n:n_,R:null,sc:o?o.sc:src?1:sc,hide:true,p:from.slice(),from,to:o?.on?o.to:to,at:to,c,sz:o?.on?o.sz:sc,big:sc,size:1,src,on:o?.on??0,out:Math.max(0,R*sc-deep)*1.5})})
    const e=$('tags').children[n_],r=K.app(V,to.map((v,a)=>v-[0,-100,-20][a])).map(v=>v*k);e.style.left=W/2+r[0]+'px';e.style.top=p0(-1)+r[1]-off.parts+(ch-lab)/2+(ph?7:0)+'px';e.style.width=cw-4+'px'})
  for(const o of Q)if(!next.some(q=>q.id==o.id)&&o.on>0){o.n=-1;o.at=o.to;o.big=o.sz;next.push(o)}
  Q=next;fetch_();long.parts=Math.max(0,ph_+(ph?20:0)-h)}
/* the drawings of what is on the page, fetched when first needed. The places are known before, so nothing jumps when they come */
let asked=false,solo=-1,rest_ok=false;const ready_=()=>mode!='parts'||here<0||Q.every(q=>q.part!=ORDER[here]||q.n<0||S.has(q.m)),load_=on=>{if($('load').hidden==on)$('load').hidden=!on};
const got=new Set,go_=()=>{S.queue(Q.map(q=>q.m));dirty=true;wake()}
function fetch_(){if(!asked){if(mode=='wall'||atTop()&&!location.hash)return;asked=true}   // someone still at the top of the page gets the wall only
  const y=gone(),one=solo>=0?solo:here>=0&&!rest_ok?ORDER[here]??-1:-1,near=(i,n)=>one>=0?i==one:n==here||(ys.parts[n]??0)-y<H*1.8;   // only what is on the screen or a little below it. With a part up close, that part first
  if(one>=0&&!fetch_.r)fetch_.r=setTimeout(()=>{rest_ok=true;fetch_()},3500)
  for(const n of new Set(ORDER.filter(near).flatMap(i=>sizeOf(i).bits.map(b=>BOX[b[0]]?.pack))))if(n!==undefined&&!got.has(n)){got.add(n);Kit.pack(PACK_[n]).then(go_,e=>{got.delete(n);console.error(e);clearTimeout(fetch_.t);fetch_.t=setTimeout(fetch_,4000)})}}
addEventListener('scroll',()=>{if(S&&(!asked||mode=='parts'))fetch_()},{passive:true});setTimeout(()=>PACK_.includes('parts')&&Kit.pack('parts').catch(()=>{}),6000)
/* a new filter, order or width */
function sift(){chosen.clear();if(!S||mode!='parts')return;hold();if(here>=0){here=-1;go0=null;stage.classList.remove('near')}hover=null;lay();stretch();scrollTo({top:topOf('parts'),behavior:'instant'});s0=gone();go0={a:cam,t:performance.now(),d:calm?1:700,n:-1,s:spin3.slice()};for(const q of Q){q.a=q.to;q.as=q.sz;q.ao=q.on}sifting=performance.now();TAKEN.clear();points();words();marks();measure();rolled();wake()}
/* every piece slides from where it is to where lay() has just put it */
const slide=()=>{for(const q of Q){q.a=q.to;q.as=q.sz;q.ao=q.on}sifting=performance.now();wake()}
const p0=n=>{const p=free(n);return p.t+(H-p.t-p.b)/2}
/* the camera that shows stop n, or everything */
function goal(n){let c,k;if(n<0||mode=='room'){({c,k}=home())}else{const p=free(n),[w,h]=build.big[n],side=phone()?0:360;/* room for the list on the right */c=stops.parts[n];k=Math.min((W-side-40)*.8/w,(H-p.t-p.b)*.74/h,(W-side)*.62/w);if(Math.min(w,h)<Math.max(w,h)*.08){k*=4.5;if(h>w)c=[c[0],c[1],c[2]-(h/2-(H-p.t-p.b-20)/2/k)/U[2]]}}
  const dy=(p0(n)-H/2)/k,[sx,sz]=mode=='parts'&&n>=0&&!phone()?spot(180/k,0):[0,0];return{c:[c[0]+sx,c[1],c[2]+dy/U[2]+sz],k}}
const fly=(a,b,t)=>{const e=ease(t),far=Math.hypot(...a.c.map((v,i)=>v-b.c[i]))*Math.min(a.k,b.k)/Math.max(W,1),q=1/(1+Math.min(1.6,far*1.1)*4*e*(1-e));return{c:a.c.map((v,i)=>lerp(v,b.c[i],e)),k:Math.exp(lerp(Math.log(a.k),Math.log(b.k),e))*q}}
function go(n,by){if(!S)return;if(mode=='wall'){if(n<0)return;view('parts',1)}if(by)hold();if(n==here&&!go0)return;const from=here;here=n;hover=null;sIn=gone();if(mode=='parts')fetch_();if(mode=='room')room.pick(n);else go0={a:cam,t:performance.now(),d:calm?1:from<0||n<0?1500:1700,n,s:spin3.slice()}
  words();stage.classList.toggle('near',n>=0);since=performance.now();wake();marks()}
/* change of view */
function view(m,by){if(m==mode||!S||(m=='room'&&!room))return;point(null);shelf_(false);if(by)hold();const was=mode,wide=here;if(was=='room')room.open(false);mode=m;here=-1;hover=null;stage.dataset.view=m;stage.classList.remove('near');
  if(m=='parts')for(const q of Q){const g=q.src?.g;if(q.src)q.from=g?q.src.p.map((v,a)=>v+g.o[a]):q.src.p.slice()}
  if(by)scrollTo({top:topOf(m),behavior:'instant'});{const g=home(),d=(cam.c[2]-g.c[2])*g.k*U[2];if(Math.abs(d)>H)cam={c:[0,-100,g.c[2]+Math.sign(d)*H*.4/g.k/U[2]],k:cam.k}}   // a long way off: come in from just above or below
  go0=split&&!by&&wide<0?null:{a:cam,t:performance.now(),d:calm?1:wide<0?900:1500,n:-1,s:spin3.slice()};if(!go0)cam=home();words();marks();if(m=='room')setTimeout(()=>{if(mode=='room'){room.open(true);room.roll(gone())}},calm?0:300);points();s0=gone();rolled();since=performance.now();wake()}
const VS=V[7]<0?1:-1   // straight toward the eye: closer, but in the same place on the screen
/* the pieces on their way out (x from 0 to 1), and the piece being looked at, turned by hand */
function scatter(){const late=.32/Math.max(1,ORDER.length);for(const q of Q){const x=ease(clamp((ex-late*Math.max(0,q.n))/(1-.32))),s=lerp(q.src?1:.01,q.sz,x),me=mode=='parts'&&q.n==here,go_=me&&q.mv&&play?moved_(q,play.u):null,off=go_?.o??q.off,yaw=me?spin3[0]:0,tip=me?spin3[1]:0,c=Math.cos(yaw),n=Math.sin(yaw),ct=Math.cos(tip),st=Math.sin(tip)
    q.hide=ex<=0;q.sc=s;q.R=yaw||tip?[c,-n,0,n*ct,c*ct,-st,n*st,c*st,ct]:null;const o=q.c.map((v,a)=>(v-off[a]*x)*s),r=q.R?K.app(q.R,o):o,out=Math.sin(Math.PI*x)*-420;if(go_)q.R=q.R?K.mul(q.R,go_.A):go_.A
    q.p=[0,1,2].map(a=>lerp(q.from[a],q.to[a]-r[a],x)+(a==1?out:0)+(me?V[6+a]*VS*q.out*near1:0));const alone=mode=='parts'&&here>=0&&q.n!=here;q.size=clamp(alone?1-near1:1)*q.on}
}
let near1=0,TAKEN=new Set
/* ---------- parts that move. u goes from 0 to 1 through their travel. A piece may have several moves, done in order: a cradle turns level, then goes round with its wheel */
const turn_=([x,y,z],w)=>{const c=Math.cos(w),s=Math.sin(w),t=1-c;return[t*x*x+c,t*x*y-s*z,t*x*z+s*y,t*x*y+s*z,t*y*y+c,t*y*z-s*x,t*x*z-s*y,t*y*z+s*x,t*z*z+c]}
function moved_(q,u0){let A=null,o=q.off;for(const m of q.mv){const u=m.w?clamp((u0-m.w[0])/(m.w[1]-m.w[0])):u0;if(m.s){o=o.map((v,a)=>v+m.s[a]*u);continue}
    if(m.k){const x=u*(m.k.length-1),i=Math.min(m.k.length-2,Math.floor(x)),[w,y,z]=m.k[i].map((v,a)=>lerp(v,m.k[i+1][a],x-i)),R=turn_([1,0,0],w*Math.PI/180);o=K.app(R,o.map((v,a)=>v-m.o[a])).map((v,a)=>v+m.o[a]+(a==1?y:a==2?z:0));A=A?K.mul(R,A):R;continue}   // a path worked out step by step
    const R=turn_(m.a,(m.f+(m.t-m.f)*u)*Math.PI/180);if(m.d){const r=K.app(R,m.d);o=o.map((v,a)=>v+r[a]-m.d[a]);continue}   // goes round but stays upright, like a seat on a big wheel
    o=K.app(R,o.map((v,a)=>v-m.o[a])).map((v,a)=>v+m.o[a]);A=A?K.mul(R,A):R}return{A:A??[1,0,0,0,1,0,0,0,1],o}}
let play=null;const setU=u=>{play.u=u;const i=$('mv');if(i)i.value=u}
function movesOf(p,k){const L=pieces(p,k).flatMap(q=>q.mv??[]);if(!L.length)return null;const T=L.filter(m=>!m.s&&!m.k),loop=T.length==L.length&&T.every(m=>Math.abs(m.t-m.f)%360<.01&&m.t!=m.f),big=Math.max(0,...T.map(m=>Math.abs(m.t-m.f)));const m=T.find(m=>m.f&&m.t!=m.f);return{id:p.slug+'/'+k,loop,u:loop||!m?0:clamp(-m.f/(m.t-m.f)),dur:loop?clamp(big/60,5,24):L.some(m=>m.k)?3.6:clamp(big/70,1.8,9),ph:0,on:false,end:null}}
const phase=u=>{let a=0,b=1;for(let i=0;i<20;i++){const m=(a+b)/2;ease(m)<u?a=m:b=m}return a},face_=()=>{const b=$('mvb');if(b){b.textContent=play?.on?'Pause':calm?'Move it':'Play';b.setAttribute('aria-pressed',!!play?.on)}}
function start(end){play.ph=play.loop?play.u:phase(play.u);play.end=end?play.ph+end:null;play.on=true;face_();dirty=true;wake()}
const tick=dt=>{play.ph+=dt/play.dur;if(play.end!=null&&play.ph>=play.end){play.ph=play.end;play.on=false;face_()}const x=play.ph%2;setU(play.loop?play.ph%1:x<1?ease(x):ease(2-x))}
/* the button and the slider. Someone who asked for less movement gets one step from end to end, and never a start by itself */
function mover(p,k){const id=p.slug+'/'+k;if(play?.id!=id){play=movesOf(p,k);if(play&&!calm){const mine=play,go1=()=>{if(play!=mine||play.touched||here<0)return;ready_()?start(play.loop?1:2):setTimeout(go1,500)};setTimeout(go1,1500)}}if(!play)return[]
  const w=document.createElement('span'),b=button('',()=>{play.touched=1;if(calm){setU(play.u>.5?0:1);dirty=true;wake()}else if(play.on){play.on=false;face_()}else start()}),i=document.createElement('input');w.id='move';b.id='mvb';b.setAttribute('aria-label','Move the part');Object.assign(i,{id:'mv',type:'range',min:0,max:1,step:.005,value:play.u,ariaLabel:'How far it has moved'});i.oninput=()=>{play.touched=1;play.on=false;play.u=+i.value;face_();hold();dirty=true;wake()};w.append(b,i);queueMicrotask(face_);return[w]}

/* ---------- words, and the sun's place in the day ---------- */
function marks(){for(const e of document.querySelectorAll('#points input'))e.checked=+e.value==here;[...$('tags').children].forEach((e,i)=>e.classList.toggle('on',i==hover))}
function words(){const n=here>=0?here:hover,L=list();$('name').textContent=big&&n==null?'Open-source shelving for T-slot posts.':n==null?({parts:'Parts',room:'Gallery'})[mode]:L[n][0];$('line').textContent=big&&n==null?PARTS.some(p=>p[4].original)?'Groma\'s parts changed to fit 1 in aluminum bar, and new ones of our own. Not built or load tested yet.':'Groma\'s parts, changed to fit 1 in aluminum bar. Not built or load tested yet.':n==null?(L.length?'Click one to see it closer.':S?'No part here fits all of that. Try another bay or fit.':''):L[n][1]+(here<0?'':(bits(ORDER[n]).some(e=>END(e.m)!=e.m)?' One end shown.':'')+' Not built or load tested.');const k=mode+here+'/'+(here<0?'':keyOf(PARTS[ORDER[here]][4]));if(acts.k!=k){acts.k=k;acts()}}
/* the hours pass in half hours, or the minutes race by and read as a seconds countdown. By hand it is to the minute */
function sun(h,exact){hour=wrap(h);const m=clock(hour,exact||grab=='sun'?1:30);if(m!=sun.m){sun.m=m;$('time').textContent=m;$('hour').value=hour;$('hour').setAttribute('aria-valuetext',m)}room?.hour(hour);$('hh').setAttribute('transform',`rotate(${hour*30%360} 8 8)`);$('mm').setAttribute('transform',`rotate(${hour*360%360} 8 8)`)}
/* words and buttons sit on the paper, so they turn from black to pale when the paper under them does */
let spots=null,painted=0;const dusk=y=>lifted()?K.look!='xray'&&y>shot.foot-HL+up()+6&&y<up()-6:big&&K.look!='xray'&&intro>1&&y>(foot(ZH,0)+6)&&y<foot(ZH,-3950)-6;   // over the black floor
/* how flat the paper is: the light across it fades out while the wall scrolls away */
const flat_=()=>split?(top_()?0:1):ease(clamp((1-up()/(HL||1)-.25)/.6))
function paint(){{const L=K.tone(hour).slice(0,3),f=K.paperAt(L,1),n=1-ease((K.luma(L)-.25)/.4),c=K.look=='room'?[.87,.85,.81].map((v,i)=>lerp(v,[.2,.22,.29][i],n)):L.map(v=>v*f);stage.style.setProperty('--flat',`rgb(${c.map(v=>Math.round(v*255))})`)}if(!spots){const b=stage.getBoundingClientRect(),s=gone();spots=[...document.querySelectorAll('.ui>*,#caps>p')].map(e=>{const q=e.getBoundingClientRect(),c=e.parentNode.id=='caps';return{e,c,x:(q.left+q.right)/2-b.left,y:(q.top+q.bottom)/2-b.top+(c?s:0),p:null}})}
  painted=performance.now();const s=gone();for(const q of spots){const y=q.y-(q.c?s:0),t=clamp(q.x/W*2-1+(.5-y/H)*.5,-1,1),p=dusk(y)||K.luma(K.tone(hour+t*(1-flat_())*K.SPREAD))<K.FLIPS;if(p!=q.p)q.e.classList.toggle('pale',q.p=p)}}

/* ---------- each frame ---------- */
let drawn=0,pk=-1,last=0,running=false,seen=true,covered=false,nk=-1;const wake=()=>{if(!running&&seen&&!covered&&S){running=true;last=performance.now();requestAnimationFrame(frame)}}
/* the day goes by itself, two minutes long, and waits a little after a touch */
const hold=(ms=9000)=>{tour=false;clearTimeout(hold.t);if(!calm)hold.t=setTimeout(()=>{tour=true;since=performance.now();wake()},ms)}
function frame(T){
  const dt=Math.min(.05,Math.max(0,(T-last)/1000));if(phone()){const on=T-movedAt<200;if(on&&T-last<200){pace+=(T-last-pace)*.08;if(pace>21&&slow<2){slow++;pace=16}}if(S){const c=on?[9,2,1.5][slow]:9;if(c!=S.cap){S.cap=c;dirty=true}}}last=T
  if(intro<3.2){intro+=dt;dirty=true;for(const i of I){const x=clamp((intro-i.t0)/.5);i.grow=1-(1-x)**3;i.y=i.thing||i.g?(1-ease(x))*160:0}if(intro>=3.2){for(const i of I){i.grow=1;i.y=0}for(const i of HERO)i.size=1;since=T}}
  if(intro>2.4&&rest_<1){rest_=Math.min(1,rest_+dt/2.6);if(up()>HL*LAST&&!go0)cam=home();dirty=true}
  if(split&&!shot.hidden){if(!down&&top_()&&T-movedAt>220)live_();else if(lifted()&&T-movedAt>250&&T-shot.t>200&&(Math.abs(hour-shot.h)>.05||intro<3.2||rest_<1))shoot()}
  if(tour&&grab!='sun')sun(hour+dt*.2)
  if(drift&&!grab){slide_(slid+drift*dt);drift*=Math.exp(-dt*3.2);if(Math.abs(drift)<25)drift=0;if(!big)drift=0}
  const e0=ex,a0=away,n0=near1,step=calm?1:dt/1.1;ex=(up()||split&&mode=='parts'&&e0<1&&here<0)&&!Q.some(q=>q.src)?(up()>HL*(split?1-1/HL:.85)?0:1):clamp(ex+(mode=='parts'?step:-step*1.25));away=clamp(away+(mode=='room'?1:-1)*(calm?1:dt/.6));near1=clamp(near1+(mode=='parts'&&here>=0?1:-1)*(calm?1:dt/.7));let moved=ex!=e0||away!=a0||near1!=n0
  if(sifting){const x=calm?1:clamp((T-sifting)/650),e=ease(x);for(const q of Q){q.to=q.a.map((v,j)=>lerp(v,q.at[j],e));q.sz=lerp(q.as,q.big,e);q.on=lerp(q.ao,q.n>=0?1:0,e)}if(x>=1){sifting=0;Q=Q.filter(q=>q.n>=0)}moved=true}
  if(ex>0&&!TAKEN.size){for(const q of Q)if(q.src)TAKEN.add(q.src)}else if(!ex&&TAKEN.size)TAKEN.clear()
  if(go0&&go0.n<0&&(split?up():up()>HL*LAST)){go0=null;spin3=[0,0];cam=home();moved=true}
  if(go0){const x=(T-go0.t)/go0.d,g=goal(go0.n);cam=fly(go0.a,g,clamp(x));const q1=ease(clamp(x/.6));if(go0.n<0)spin3=go0.s.map(v=>v*(1-q1));else if(mode=='parts')spin3=[lerp(go0.s[0],0,q1),lerp(go0.s[1],0,q1)];if(x>=1){const n=go0.n;go0=null;cam=g;}moved=true}
  else if(mode=='parts'&&here>=0&&!grab&&!calm&&ex==1){if(tour||!turned){spin3[0]+=dt*.16;moved=true}}
  if(play&&here<0)play=null;if(play?.on){tick(dt);moved=true}
  anim=anim.filter(a=>{const x=(T-a.t)/a.d;if(x<0)return true;a.f(clamp(x));moved=true;return x<1})
  if(stir(dt,T))moved=true
  if(moved||dirty)scatter();if(Math.abs(hour-nk)>.004){const quiet=phone()&&!moved&&!dirty&&!grab;if(!quiet||T-drawn>60){nk=hour;moved=true}}if(T-painted>140&&Math.abs(hour-pk)>.02){pk=hour;paint()}stage.classList.toggle('laid',(mode=='parts'||lifted())&&ex==1&&here<0&&!go0&&!sifting)
  if(moved||dirty){dirty=false;drawn=T;cam.veil=null;cam.floor=HL&&up()&&!lifted()?ZH:undefined;cam.under=TOP_;cam.flat=flat_();S.first=mode=='parts'?ORDER[here]:-1;S.draw([...(up()&&(split?top_():1-up()/HL<(1-LAST)*(TURN+.06))?HERO:[]),...(ex>0?Q:[]),...glow],cam,hour);if(S.more)dirty=true;load_(!ready_())}else S.warm()
  if(seen&&!covered&&(drift||tour||dirty||play?.on||sifting||go0||anim.length||intro<3.2||grab||dirty||moved))requestAnimationFrame(frame);else running=false}   // out of sight or under the builder it rests
let turned=false
function shoot(){if(!split||!HL||!W)return;const c=heroCam(0);c.floor=ZH;c.under=TOP_;S.draw([...HERO,...glow],c,hour);if(shot.width!=cv.width||shot.height!=cv.height){shot.width=cv.width;shot.height=cv.height}shot.getContext('2d').drawImage(cv,0,0);shot.hidden=false;shot.h=hour;shot.t=performance.now();shot.foot=H/2-((0-c.c[2]+ZH)*Math.cos(c.pitch)+(0-c.c[1])*Math.sin(c.pitch))*c.k;dirty=true}
const live_=()=>{if(split&&!shot.hidden){shot.hidden=true;dirty=true;wake()}}
function size(){const w=stage.clientWidth,h=stage.clientHeight;if(w==W&&h==H)return;W=w;H=h;if(!S)return;anim=[];TAKEN.clear();build();for(const i of I){i.grow=intro>=3.2?1:0}go0=null;cam=goal(here);s0=gone();spots=null;measure();rolled();marks();words();dirty=true;paint();wake()}

/* ---------- hands on it ---------- */
let grab=null,down=null;
/* what is nearest the pointer when everything is in view */
const under=e=>{const b=stage.getBoundingClientRect(),g=home(),X=e.clientX-b.left-W/2,Y=e.clientY-b.top-p0(-1);let m=1e9,n=0;stops[mode].forEach((p,i)=>{const r=K.app(V,p.map((v,a)=>v-g.c[a])),d=Math.hypot(r[0]*g.k-X,(r[1]*g.k-Y)*.8);if(d<m){m=d;n=i}});return n}
stage.addEventListener('pointermove',e=>{if(big&&e.pointerType=='mouse'&&!grab&&S&&intro>=3)return point(e.target==cv?find(e):null,e);if(e.pointerType!='mouse'||big||here>=0||grab||intro<3||!S||mode=='room'||e.target!=cv)return;const n=under(e);if(n!=hover){hover=n;words();marks()}since=performance.now();wake()})
/* drag across the wall, or across the parts, and the sun goes along: about 14 hours from edge to edge */
cv.onpointerdown=e=>{if(!S)return;const held=Math.abs(drift)>200;drift=0;down={x:e.clientX,y:e.clientY,h:hour,id:e.pointerId,s:spin3.slice(),t:mode=='parts'&&here>=0&&!go0,held,pan:e.pointerType!='mouse'&&big&&!!slack()[1],p:slid,v:0,at:e.timeStamp,lx:e.clientX};if(split&&mode=='wall'&&top_()&&intro>3)shoot();if(down.t){hold();grab='turn';turned=true;try{cv.setPointerCapture(e.pointerId)}catch{}wake()}}
const pan=e=>{const dx=e.clientX-down.x;if(!down.day){if(Math.abs(dx)<7||Math.abs(dx)<Math.abs(e.clientY-down.y))return;down.day=1;down.x=e.clientX;grab='pan';live_();hold();point(null);try{cv.setPointerCapture(down.id)}catch{}return}
  const ms=Math.max(1,e.timeStamp-down.at);down.v=lerp(down.v,-(e.clientX-down.lx)/cam.k/ms*1000,Math.min(1,ms/60));down.at=e.timeStamp;down.lx=e.clientX;slide_(down.p-dx/cam.k);wake()}
const day=e=>{const dx=e.clientX-down.x,b=stage.getBoundingClientRect();if(!down.day){if(Math.abs(dx)<7||Math.abs(dx)<Math.abs(e.clientY-down.y))return;down.day=1;down.x=e.clientX;grab='sun';dim=null;hold();point(null);stage.classList.add('day');try{cv.setPointerCapture(down.id)}catch{}return}sun(down.h+dx/W*14);label(clock(hour),'',e.clientX-b.left,e.clientY-b.top-8,e.clientY-b.top+20);wake()},dayOff=()=>{grab=null;stage.classList.remove('day');label();since=performance.now();wake()}
cv.onpointermove=e=>{if(down&&!down.t&&here<0&&mode!='room')return down.pan?pan(e):day(e);if(down?.t){spin3=[down.s[0]+(e.clientX-down.x)*.009,clamp(down.s[1]+(e.clientY-down.y)*.007,-1.1,1.1)];dirty=true;wake()}}
cv.onpointerup=e=>{if(!down)return;const d=down,dx=e.clientX-d.x,dy=e.clientY-d.y;down=null;if(split&&top_())live_();if(d.day){if(d.pan){grab=null;drift=calm||e.timeStamp-d.at>90?0:clamp(d.v,-9000,9000);since=performance.now();return wake()}return dayOff()}if(d.held)return;if(d.t)grab=null;if(Math.hypot(dx,dy)<8){turned=false;lifted()?0:big?tap(e):here<0?go(under(e),1):go(-1,1)}else if(!d.t&&Math.abs(dx)>40&&Math.abs(dx)>Math.abs(dy)&&here>=0)go((here+(dx<0?1:count()-1))%count(),1)};cv.onpointercancel=()=>{if(down?.day&&!down.pan)dayOff();down=null;grab=null}
/* the same choices for a keyboard and a screen reader */
function points(){$('points').innerHTML=`<label><input type="radio" name="stop" value="-1" checked>All of it</label>`+list().map((w,i)=>`<label><input type="radio" name="stop" value="${i}">${w[0]}</label>`).join('')}
$('points').onchange=e=>go(+e.target.value,1);$('home').onclick=()=>scrollTo({top:0,behavior:calm?'instant':'smooth'});
/* the tiny clock turns day into night and night into day */
let leap=0;$('flip').onclick=()=>{if(!S)return;dim=null;hold(6000);const a=hour,b=a+(((a>=RISE+1&&a<SET-.5?NIGHT:11)-a+24)%24),n=++leap,t0=performance.now();(function f(){if(n!=leap||grab)return;const x=calm?1:clamp((performance.now()-t0)/1600);sun(a+(b-a)*ease(x));dirty=true;wake();if(x<1)requestAnimationFrame(f)})()}
$('hour').oninput=e=>{hold();sun(+e.target.value,true);wake()}
/* the words over the parts, and what the wood is made of. Paint colors are Benjamin Moore's, from paint-color-engine (MIT), as near as a screen gets */
const MATS=[['Black ash','Straight grain. For wood shelves, desks and cabinets.','#3b3633'],['Brown ash','Smoked. For wood shelves, desks and cabinets.','#7a6250'],['Hale Navy','HC-154','#434B56'],['Saybrook Sage','HC-114','#B1B7A2'],['Chantilly Lace','OC-65','#F4F6F1']];let mat=0
const painted_=c=>`Painted front. Benjamin Moore ${c}. Screen color is approximate.`
function wood(name,line,hex,quiet){K.wood=[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16)/255);dirty=true;$('mat').textContent=name;if(!quiet){hold();say(name,line);wake()}}
/* the word for the wood opens a list: two woods, a few paints, then every other paint */
const lineFor=m=>/^#(3b3633|7a6250)$/.test(m[2])?m[1]:painted_(m[1])
let PAINT=null;const chips=()=>{const q=$('find').value.trim().toLowerCase(),L=[...MATS,...PAINT.filter(p=>!MATS.some(m=>m[0]==p[0]))].filter(p=>!q||(p[0]+' '+p[1]).toLowerCase().includes(q));$('chips').replaceChildren(...L.map(p=>{const b=document.createElement('button');b.type='button';b.style.setProperty('--c',p[2]);b.innerHTML='<i></i><span></span>';b.lastChild.textContent=p[0]+(/ash$/.test(p[0])?'':' '+p[1]);b.onclick=()=>{wood(p[0],lineFor(p),p[2]);if(phone())shelf_(false)};return b}));if(!L.length)$('chips').textContent='No color by that name here.'}
async function shelf_(on){$('paints').classList.toggle('open',on);$('mat').setAttribute('aria-expanded',on);if(on){if(!phone())$('paints').style.left=clamp($('mat').getBoundingClientRect().left-stage.getBoundingClientRect().left-14,20,W-340)+'px';PAINT??=await fetch('paints.json').then(r=>r.json());chips();if(!phone())$('find').focus({preventScroll:true})}}
$('mat').onclick=()=>shelf_(!$('paints').classList.contains('open'))
$('find').oninput=chips;$('paints').onclick=e=>{if(e.target.id=='done')shelf_(false)};addEventListener('keydown',e=>{if(e.key=='Escape')shelf_(false)});cv.addEventListener('pointerdown',()=>{shelf_(false);$('needs').classList.remove('open')})
$('kinds').addEventListener('click',e=>{if(e.target.name=='kind'&&here>=0&&+e.target.value==kind)go(-1,1)});$('kinds').onchange=e=>{kind=+e.target.value;e.target.closest('label').scrollIntoView({inline:'center',block:'nearest'});sift()}
$('from').onchange=e=>{from=+e.target.value;kind=0;kinds_();sift()}
const SORTS=['By type','By name','By size'];$('sort').onclick=()=>{sort=(sort+1)%3;$('sort').textContent=SORTS[sort];sift()};$('bay').onchange=e=>{bay=+e.target.value;sift()};$('fit').onchange=e=>{fit=+e.target.value;sift()}
wood(...MATS[0],true)
/* ---------- how it's drawn: a word beside the filters in Parts, and the cup of pencils on the big wall ---------- */
const STYLES=[['day','Day and night','Blue at night, in color by day.'],['xray','X-ray','See through, back edges too.'],['ink','Blue night','Line by day, blue by night.'],['color','Color','Everything in its own color.']]   /* it opens in the first; the button and the cup go round the other three */
const next_=()=>style.n%3+1
const say=(a,b)=>{$('name').textContent=a;$('line').textContent=b;clearTimeout(say.t);say.t=setTimeout(words,2600)}
function style(n,quiet){const[k,name,line]=STYLES[n];style.n=n;K.look=k;stage.dataset.look=k;$('draw').setAttribute('aria-label','Drawing style: '+name+'. Change it');$('draw').title='Drawn in: '+name.toLowerCase();dirty=true;if(spots)paint();if(quiet)return;hold();say(name,line);wake()}
$('draw').onclick=()=>style(next_());style(STYLES.findIndex(q=>q[0]==FIRST[0]),true)

/* ---------- things on the whole wall: point at one and it moves, click it and you get its source, or its part ---------- */
let THINGS=[],SYS=[],BOOKS=[],book_=null,glow=[],at_thing=null,dim=null
const LAMPS=/^tasklamp/,turnZ=a=>[Math.cos(a),-Math.sin(a),0,Math.sin(a),Math.cos(a),0,0,0,1],lean=a=>[Math.cos(a),0,Math.sin(a),0,1,0,-Math.sin(a),0,Math.cos(a)]
function hero_(h){THINGS=h.things.map(o=>({...o,e:0,v:0,t:0,a:0,items:HERO.filter(i=>i.o&&i.o==h.things[o.id]).map(i=>({i,x:i.p[0],y:i.p[1]}))}));SYS=h.sys.map(q=>({...q,e:0,v:0,t:0,a:0}));book_=h.book;BOOKS=h.books.map((b,n)=>({...b,n,key:'book#'+n,at:[(b.lo[0]+b.hi[0])/2,(b.lo[1]+b.hi[1])/2,b.lo[2]],e:0,v:0,t:0,a:0,items:[]}))}
/* what is under the pointer: of everything the line of sight goes through, the smallest */
/* it stays on a thing until the pointer is well off it, or well inside another */
function find(e){const q=find_(e,3),was=at_thing;if(was?.n>=0||q?.n>=0)return was?.n>=0&&e.pointerType!='mouse'&&find_(e,9,[was])?was:q;return was&&q!=was&&find_(e,9,[was])&&!(q&&find_(e,-4,[q]))?was:q}
/* plain furnishings, like the stump, the ladder and the boxes, don't answer: only what has a source to open or something to do */
const live=q=>!/^(tv|rug|chair|monitor)#/.test(q.key)
/* a book's own spine, unless something stands in front of it or a door hides it */
function find_(e,near,only){const b=stage.getBoundingClientRect(),x=(e.clientX-b.left-W/2)/cam.k,y=(e.clientY-b.top-H/2)/cam.k,V=K.view(cam.yaw??K.ISO[0],cam.pitch??K.ISO[1]),o=[0,1,2].map(a=>cam.c[a]+V[a]*x+V[3+a]*y-(a==2?ZH:0)),d=[V[6],V[7],V[8]],pad=(phone()&&near>0?9:near)/cam.k;let best=null,least=1e12;const hit=(q,pad)=>{let t0=-1e9,t1=1e9;for(let a=0;a<3;a++){if(Math.abs(d[a])<1e-9){if(o[a]<q.lo[a]-pad||o[a]>q.hi[a]+pad)return 0;continue}const m=(q.lo[a]-pad-o[a])/d[a],n=(q.hi[a]+pad-o[a])/d[a];t0=Math.max(t0,Math.min(m,n));t1=Math.min(t1,Math.max(m,n))}return t0<=t1}
  for(const L of only?[only]:[THINGS.filter(live),SYS])for(const q of L)
    if(hit(q,pad)){const s=(q.hi[0]-q.lo[0])*(q.hi[2]-q.lo[2]);if(s<least){least=s;best=q}}
  if(!only&&near>=0){let b=null,n=1e9;const near_=best?.key?1:8/cam.k;/* the plain books between named ones lean on their neighbor, so the cursor stays put along a row */for(const q of BOOKS)if(hit(q,near_)){const m=Math.abs(o[0]+d[0]*(q.lo[1]-o[1])/d[1]-q.at[0]);if(m<n){n=m;b=q}}if(b&&![...THINGS.filter(live),...SYS].some(q=>(q.key||/^(display|cabinet|drawer)/.test(q.slug??''))&&q.lo[1]<b.lo[1]+20&&hit(q,0)))return b}
  return best}
function point(q,e){if(q===at_thing)return;const was_=at_thing;at_thing=q;if(q?.n>=0&&!q.items.length){const i=q.i_??=book_(q.n);q.items=[{i,x:i.p[0],y:i.p[1]}];i.p[1]-=.6;i.p[2]=ZH+i.z0;i.size=1;HERO.push(i)}tell(q,e);glow=[];K.hot=null;if(q){q.t=since=performance.now();if(!q.key){const V=K.view(cam.yaw??K.ISO[0],cam.pitch??K.ISO[1]),n=V[7]<0?9:-9;glow=q.bits.map(b=>({m:b.m,p:b.p.map((v,a)=>v+V[6+a]*n+(a==2?ZH:0))}));K.hot=new Set(glow)}else if(/^d:/.test(q.key)||q.n>=0)K.hot=new Set(q.items.map(x=>x.i))}{const on=q&&(!q.key||partIn(q)||CUP.test(q.key));clearTimeout(point.t);if(on)cv.dataset.on=1;else point.t=setTimeout(()=>cv.dataset.on='',140)}words();dirty=true;wake()}
/* the part a thing on the wall is: a drawer that slides is named d:slug|size#n */
const partIn=q=>{const m=/^d:([^|]+)\|([^#]+)/.exec(q.key??'');return m?[m[1],m[2]]:q.slug?[q.slug,q.w]:null},partNo=s=>PARTS.findIndex(p=>p[4].slug==s),CUP=/^toolcan/
/* the mark for a link that leaves the page */
const OUT='\u2197',OUT_='<svg viewBox="0 0 12 12" width="9" height="9" aria-label="opens another site"><path d="M2.5 9.5 9.3 2.7M3.8 2.2h6v6"/><path d="M2.5 9.5 9.3 2.7M3.8 2.2h6v6"/></svg>'
/* its name, on the wall right above it, or under it when there is no room. x: as near the pointer as the thing is wide */
function label(name,line,x,top,foot,book){const n=$('beside');let c=[];if(book&&cover){c=[document.createElement('canvas')];cover(c[0],{...book,title:book.name,author:book.maker},phone()?96:H<760?104:124);c[0].setAttribute('role','img');c[0].setAttribute('aria-label',book.name)}n.replaceChildren(...c,...[['b',name],['span',line]].filter(q=>q[1]).map(([t,s])=>{const o=document.createElement(t),out=s.endsWith(OUT);o.textContent=out?s.slice(0,-1):s;if(out)o.insertAdjacentHTML('beforeend',OUT_);return o}));n.hidden=!name;if(!name)return;const w=n.offsetWidth,h=n.offsetHeight,y=top-h-10;n.style.left=clamp(x-w/2,12,W-w-12)+'px';n.style.top=(y>(phone()?56:70)?y:Math.min(foot+10,H-h-110))+'px';n.classList.toggle('pale',K.luma(K.tone(hour+clamp(x/W*2-1+(.5-y/H)*.5,-1,1)*K.SPREAD))<K.FLIPS||dusk(y+h/2))}
function tell(q,e){if(!q)return label();const p=partIn(q),i=q.key?null:q,D=p&&PARTS[partNo(p[0])];if(!D&&!i&&!CUP.test(q.key))return label();const b=stage.getBoundingClientRect(),V=K.view(cam.yaw??K.ISO[0],cam.pitch??K.ISO[1]);let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9;for(let c=0;c<8;c++){const r=K.app(V,[0,1,2].map(a=>(c>>a&1?q.hi:q.lo)[a]+(a==2?ZH:0)-cam.c[a])),x=W/2+r[0]*cam.k,y=H/2+r[1]*cam.k;x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y)}
  if(y1-y0>H*.3)y0=Math.max(y0,e?e.clientY-b.top-14:y0);const x=clamp(e?e.clientX-b.left:(x0+x1)/2,x0,x1);if(CUP.test(q.key))label('Cup of pencils','Draw it in '+['','X-ray','blue lines','color'][next_()],x,y0,y1);else D?label(D[1],D[2],x,y0,y1)
    :label(i.name,i.line,x,y0,y1)}
function reachFor(q,e){if(CUP.test(q.key)){style(next_());q.t=performance.now();return tell(q,e)}const p=partIn(q);if(p)return toPart(partNo(p[0]),p[1]);if(!q.key)return document.getElementById('fits').scrollIntoView();q.t=performance.now();wake()}
/* a finger points with the first tap and opens with the second */
function tap(e){const q=find(e),was=at_thing,finger=e.pointerType!='mouse';if(q&&(!finger||q==was))return reachFor(q,e);if(finger&&(q||was))point(q,e)}
/* how each one moves. e: from 0, at rest, to 1 */
function pose(o,e,T){const wob=Math.exp(-(T-o.t)/380)*Math.sin((T-o.t)/75)*(o==at_thing?1:0),put=(L,x,y,z,R,s)=>{for(const{i,x:X,y:Y}of L){i.p[0]=X+x;i.p[1]=Y+y;i.p[2]=ZH+i.z0+z;i.R=R;i.sc=s}},k=o.key;  if(o.n>=0)put(o.items,0,-52*Math.max(e,.01),0);else if(k[1]==':'){put(o.items,0,-200*Math.min(e,1.02),0)}
  else if(/^(tasklamp|globe)/.test(k))put(o.items,0,0,0,turnZ(.32*e))
  else if(/^(poster|display)/.test(k))put(o.items,0,-34*e,0,lean(.02*wob))
  else put(o.items,0,-70*e,16*e,lean(.13*wob),1+.1*e)}
function stir(dt,T){let on=false;const t=calm?0:1
  for(const o of [...THINGS,...BOOKS.filter(b=>b.items.length)]){const to=big&&o==at_thing?t:0;if(!to&&!o.e&&!o.v)continue;o.v+=((to-o.e)*150-o.v*15)*dt;o.e+=o.v*dt;if(!to&&Math.abs(o.e)<.002&&Math.abs(o.v)<.02&&Math.abs(o.a)<.005)o.e=o.v=o.a=0;else if(to&&T-o.t>1800&&Math.abs(o.e-to)<.002)continue;pose(o,o.e,T);on=true;}
  /* a book back in its row is part of the row again */
  for(const o of BOOKS)if(o.items.length&&!o.e&&!o.v&&o!=at_thing){const{i}=o.items[0];i.p[1]=o.items[0].y;HERO=HERO.filter(h=>h!=i);o.items=[];on=true}
  /* hold still on a lamp and the day goes dark, or the night light */
  const lamp=big&&at_thing&&LAMPS.test(at_thing.key??'')&&T-at_thing.t>700&&t;if(lamp&&!dim)dim={h:hour,x:0,to:hour<RISE?11:hour>=SET?13:21.4};if(dim){dim.x=clamp(dim.x+(lamp?dt:-dt)/1.1);sun(lerp(dim.h,dim.to,ease(dim.x)));if(!dim.x&&!lamp)dim=null;on=true}else if(at_thing&&LAMPS.test(at_thing.key??''))on=true
  return on}
/* where a part was opened from, to go back to: the wall, or the list as it was */
let came=null;
function back_(){if(here<0)return;const c=came;came=null;if(!c)return go(-1,1);chosen.clear();bay=c.bay;kind=c.kind;fit=c.fit;from=c.from;kinds_();for(const e of document.querySelectorAll('#from input'))e.checked=+e.value==from;for(const e of document.querySelectorAll('#fit input'))e.checked=+e.value==fit;for(const e of document.querySelectorAll('#bay input'))e.checked=+e.value==bay;const n=here;go(-1,1);lay();stretch();slide();scrollTo({top:c.y,behavior:calm?'instant':'smooth'})}
$('out').onclick=back_;$('all').onclick=e=>{e.preventDefault();view('parts',1);scrollTo({top:topOf('parts'),behavior:calm?'instant':'smooth'})};addEventListener('keydown',e=>{if(e.key=='Escape'&&here>=0&&!$('paints').classList.contains('open')&&!document.documentElement.classList.contains('b-open'))back_()})
function toPart(n,w){if(n<0||!S)return;solo=n;const c_={y:scrollY,bay,kind,fit,from},p=PARTS[n][4];point(null);kind=fit=bay=0;from=$('from').hidden?0:p.kind=='contraption'?2:1;kinds_();for(const f of['bay','from','fit'])for(const e of document.querySelectorAll('#'+f+' input'))e.checked=+e.value==(f=='from'?from:0)
  view('parts',1);sift();if(p.sizes[w]){chosen.set(p.slug,String(w));lay();stretch();measure();slide()}const at=ORDER.indexOf(n);rollTo(at);s0=gone();solo=-1;go(at,1);came=c_;acts()}
/* another size of the part being looked at */
function resize_(p,key){chosen.set(p.slug,key);hold();lay();stretch();measure();slide();TAKEN.clear();go0={a:cam,t:performance.now(),d:calm?1:700,n:here,s:spin3.slice()};words();wake()}

/* ---------- what is known about the part, and what you can take away of it ---------- */
const button=(t,f)=>{const b=document.createElement('button');b.type='button';b.textContent=t;b.onclick=e=>f(b,e);return b}
function needs(){const box=$('needs'),n=here>=0&&mode=='parts'?ORDER[here]:-1;if(n<0){box.classList.remove('open');box.replaceChildren();return box.hidden=true}
  const p=PARTS[n][4],same=box.dataset.slug==p.slug,top=box.scrollTop;if(!same)box.classList.remove('open');box.dataset.slug=p.slug;box.replaceChildren(...Sheet(p,keyOf(p),k=>resize_(p,k),()=>box.classList.remove('open')));box.hidden=false;box.scrollTop=same?top:0}
const out_=()=>{$('out').lastChild.textContent=came?'Back':'All parts'}
function acts(){if(here<0)came=null;out_();needs();const box=$('act'),h=location.hash;if(!S||here<0){if(h.startsWith('#part/'))history.replaceState(null,'',location.pathname+location.search);return box.replaceChildren()}
  const n=ORDER[here],p=PARTS[n][4],k=keyOf(p);history.replaceState(null,'','#part/'+p.slug+'/'+k)
  box.replaceChildren(...mover(p,k),...(phone()?[button('Details and cost',()=>$('needs').classList.toggle('open'))]:[]),Object.assign(document.createElement('a'),{textContent:'Download STEP',href:'models/'+p.sizes[k].zip,download:p.sizes[k].zip}),button('Copy prompt',b=>copy(prompt_(n),b)))}
const flash=(b,t)=>{const was=b.dataset.t??=b.textContent;b.textContent=t;clearTimeout(b.t);b.t=setTimeout(()=>b.textContent=was,2200)}
async function copy(t,b){hold();try{await navigator.clipboard.writeText(t)}catch{const a=document.createElement('textarea');a.value=t;a.style.cssText='position:fixed;opacity:0';document.body.append(a);a.select();const ok=document.execCommand('copy');a.remove();if(!ok)return flash(b,'Copy failed')}flash(b,'Copied')}
function prompt_(n){const p=PARTS[n][4],k=keyOf(p),s=p.sizes[k]
  return`I'm working with a part from Erect or Set, an open-source set of parts for 1 in, 10 series T-slot aluminum posts. ${p.original?'It is an original design, in a set based on Groma':'It is based on Groma'}. Help me change it, or design a new part that fits the same posts.

Part: ${p.name}, ${sizeName(p,k)}. ${p.line}
Size: ${s.size?s.size.join(' x ')+' in, width x depth x height':'in the file'}.
Material: ${p.material??'in the file'}. How it is made: ${p.process??'in the file'}.
Fit: ${FIT[p.fit]?.[0]??p.fit}. ${FIT[p.fit]?.[1]??''}
Files: ${new URL('models/'+s.zip,location.href)} (STEP, in millimeters). If you can't open links, ask me to attach it.

How the wall works:
- Posts are 1 x 1 in, 10 series T-slot bar with a slot on each side for 1/4-20 T-nuts. They stand 37, 32, 24 or 16 in apart, center to center, 0.7 in off the wall.
- Bolt-on parts have flat end tabs that run back beside the posts. Each tab takes 1/4-20 bolts into the post's side slot. The outside width is the bay less 1.12 in.
- A hook strip is a slotted steel plate on a spacer, bolted to the front of a post. Groma's own hooked parts hang in it, in bays of 32, 24 or 16 in.
- A rail is a level steel strip on a T-slot bar between two posts. Groma's clip-on hooks and small shelves hang on it.
- Floor bars end 14.95 in from the wall. Weight further out than the front feet, 13.95 in, can tip the wall.

Rules:
- Keep whatever touches a post, slot or rail exactly as it is.
- Keep it simple to laser cut and bend, with few parts. Check the shop's limits for this material and thickness.
- Bolts may reach at most 0.33 in into the slot, counted from the post's face.
- The parts are open hardware under CERN-OHL-S v2 (https://github.com/callil/groma, changed at https://github.com/ptitty12/erect_or_set). A changed design that gets passed on has to stay open too.
- Nothing has been built or load tested. Don't state a weight rating.

First ask me what I want to change and which shop or machine I'll use. Then give me a STEP file and a short list of what you changed.`}

new IntersectionObserver(e=>{seen=e[0].isIntersecting;wake()}).observe(stage);new ResizeObserver(size).observe(stage)
{const c=K.tone(FIRST[1],FIRST[0]).slice(0,3).map(v=>Math.round(v*255));document.documentElement.style.setProperty('--wait',`rgb(${c})`);}   /* the page waits in the color it opens in; index.html holds the same color for the first moment */
points();words();sun(hour);W=stage.clientWidth;H=stage.clientHeight;paint()
Promise.all([Wall(cv),PARTS_]).then(async([s,j])=>{for(const p of j.parts)p.lengths=p.slug.startsWith('hook-strip');stock(j);$('mat').hidden=!Object.keys(j.boxes).some(n=>n.startsWith('wood_'));try{const h=await s.hero();HERO=h.items;hero_(h);}catch(e){console.error(e)}S=window.S_=s;big=HERO.length&&scrollY-run.offsetTop<(split?innerHeight:H*HS)*(1-SOON)?1:0;stage.classList.toggle('big',!!big);W=0;if(calm)intro=5;else if(big)intro=1.8;dispatchEvent(new Event('wall-ready'));requestAnimationFrame(()=>requestAnimationFrame(()=>{stage.classList.add('on');setTimeout(()=>document.documentElement.classList.remove('wait'),600)}));size();wake();const r=()=>{const m=/^#part\/([^/]+)(?:\/(.+))?$/.exec(location.hash);if(m)toPart(partNo(m[1]),m[2])};addEventListener('hashchange',r);if(HASH0.startsWith('#part/')){history.replaceState(null,'',HASH0);r();if(here>=0){came=null;out_();intro=5;rest_=1;ex=near1=1;go0=null;cam=goal(here);sifting=0;for(const q of Q)q.src=null;for(const i of HERO)i.size=1;for(const i of I){i.grow=1;i.y=0}dirty=true}else load_(false)}/* a link opened directly: acts() clears part links while loading, and sections move once the page has its height */setTimeout(()=>{const h=HASH0;if(h.startsWith('#part/'));else if(h=='#parts'){view('parts',1);scrollTo({top:topOf('parts'),behavior:'instant'})}else if(/^#[a-z]+$/.test(h)&&h!='#design')document.getElementById(h.slice(1))?.scrollIntoView({behavior:'instant'})},350)}).catch(e=>{console.error(e);stage.classList.add('flat');document.getElementById('load').hidden=true;document.documentElement.classList.remove('wait');style(1,true);sun(9.5);paint()})
window.site_={hour:()=>hour,away(on){covered=on||document.documentElement.classList.contains('b-open');seen=stage.getBoundingClientRect().bottom>0;dirty=true;wake()},go,part:(slug,key)=>toPart(partNo(slug),key),all:()=>[THINGS,SYS,BOOKS],book:()=>at_thing?.items,zh:()=>ZH,top_:()=>topOf('parts'),parts:()=>topOf('parts'),find,point,cam:()=>cam,ready:()=>!!S&&here>=0&&ready_()&&!S.more,thing:()=>at_thing?.key??at_thing?.name,sun(h){hold();sun(h);wake()},view,at:()=>[mode,here,+hour.toFixed(2),hover,+ex.toFixed(2)],calm(){tour=false;clearTimeout(hold.t);intro=5;rest_=1;if(up()&&!go0)cam=home();for(const i of HERO)i.size=1;for(const i of I){i.grow=1;i.y=0}dirty=true;wake()},still:()=>!running}

}

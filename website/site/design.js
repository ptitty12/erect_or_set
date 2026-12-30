/* SPDX-License-Identifier: AGPL-3.0-or-later. Part of Erect or Set, December 2026.
   Design your own: bays side by side on T-slot posts, parts bolted in at any half inch, and what it all comes to.
   Groma's builder snaps parts to slots an inch apart. Ours slide, so this is written anew on the same drawing engine.

   A design is kept in the address, so a link is a saved design: #design/77/32:two-way-shelf@60,rail@40,coat-hook@40~-6;37:...
   (post height / bay width : part @ height in inches ~ place along a rail) */
{
const I=25.4,FRONT=1.7,NATIVE=-1.45,STRIP=-1.888,LOW=2.5,HEIGHTS={77:77.25,53:53.25,25:25.25},FEET=13.95,MAX=6
const START='77/32:two-way-shelf@72,display-shelf@60,rail@44,coat-hook@44~-9,key-shelf@44~2;37:shelf-with-a-rail@60,record-shelf@40,drawer-unit@22;24:pot-shelf@66,two-way-shelf@46'
const CSS=`#d{position:fixed;inset:0;z-index:20;background:var(--paper);display:grid;grid-template:minmax(0,1fr) auto/minmax(0,1fr) 320px;font-size:14px}#d[hidden]{display:none}#d-stage{position:relative;overflow:hidden}#d-live{position:absolute;inset:0;width:100%;height:100%;touch-action:none;cursor:default}#d-live.part{cursor:grab}#d-live.part:active{cursor:grabbing}
#d-top{position:absolute;left:16px;right:16px;top:16px;display:flex;flex-wrap:wrap;gap:8px;pointer-events:none}#d-top>*{pointer-events:auto}#d :is(.b,select){background-color:var(--paper);height:40px;padding:0 16px}#d #d-top select{padding-right:40px;font-size:14px}#d .b:disabled{opacity:.4;cursor:default}
#d-say{position:absolute;left:20px;bottom:14px;margin:0;max-width:60ch;pointer-events:none;background:var(--paper);padding:4px 10px;border-radius:6px}
#d-list{border-left:1.5px solid var(--ink);padding:16px 20px;overflow:auto;grid-row:1/3;grid-column:2}#d-list h2{font-size:15px;margin:0 0 8px}#d-list h2:not(:first-child){margin-top:20px}#d-list dl{display:grid;gap:4px}#d-list dl div{display:flex;justify-content:space-between;gap:12px}#d-list dd{font-variant-numeric:tabular-nums}#d-list .sum{border-top:1.5px solid var(--ink);margin-top:8px;padding-top:8px;font-weight:600}#d-list p{margin:10px 0 0}#d-list .warn{padding-left:12px;border-left:3px solid var(--red)}#d-list a{text-underline-offset:3px}#d-list .row{margin-top:16px}#d-list .b{height:36px}
#d-tray{border-top:1.5px solid var(--ink);grid-column:1}#d-tabs{display:flex;gap:16px;overflow-x:auto;padding:10px 20px 0;scrollbar-width:none}#d-tabs button{flex:none;height:28px;padding:0;border:0;border-radius:0;opacity:.6;font-size:14px}#d-tabs button[aria-pressed=true]{opacity:1;background:linear-gradient(currentColor,currentColor) 0 100%/100% 1px no-repeat}#d-parts{display:flex;gap:10px;overflow-x:auto;padding:10px 20px 14px}#d-parts button{height:auto;flex:none;width:124px;padding:0;border:0;border-radius:0;display:block;white-space:normal;text-align:left;font-size:13px;line-height:1.3}#d-parts canvas{display:block;width:124px;height:84px;background:#cfcfcf;margin-bottom:6px}#d-parts button:hover canvas{outline:1.5px solid var(--ink)}#d-parts small{display:block;font-size:12.5px;opacity:.7}#d-parts p{min-height:124px;max-width:52ch}
#d-more{display:none}@media(max-width:820px){#d{grid-template-columns:minmax(0,1fr)}#d-list{display:none;position:fixed;grid-area:auto;inset:0;z-index:3;background:var(--paper);border:0}#d.list #d-list{display:block}#d-more{display:inline-flex}#d-top{left:12px;right:12px;top:12px;gap:6px}#d #d-top .b{height:36px;padding:0 12px}#d #d-top select{height:36px;padding:0 36px 0 12px}#d-list .shut{display:inline-flex}}@media(min-width:821px){#d-list .shut{display:none}}`
let box,cv,W,data,P,D,sel=null,bayOn=0,tab=null,drag=null,hour=11,said='',undo=[]
const $=i=>document.getElementById('d-'+i),wide=()=>D.bays.reduce((s,b)=>s+b.w,0),tall=()=>HEIGHTS[D.h],phone=()=>innerWidth<=820
const groupOf=p=>p.slug=='rail'?'rail':p.group,button=(t,f,c='b')=>{const b=el('button',c,t);b.type='button';b.onclick=f;return b}
/* the size of a part for a bay: its own width, or one size. Parts that need a wall corner or a desk are not offered. A part for one post goes on the post at either side of the bay */
const keyFor=(p,w)=>Object.keys(p.sizes).find(k=>bayOf(k)==w)
const offered=(p,w)=>p.fit=='one-post'&&!!p.sizes.one||p.fit=='bolt-on'&&p.group!='corners'&&!!keyFor(p,w)||p.slug=='rail'&&!!p.sizes[w]||p.fit=='rail'&&!!p.sizes.one&&(p.sizes.one.rails??[16,24,32,37]).includes(w)
const single=q=>q.p.fit=='one-post',size=(q,b)=>q.p.fit=='rail'||single(q)?q.p.sizes.one:q.p.sizes[q.k??keyFor(q.p,b.w)],hooked=q=>q.p.fit=='rail',onRail=q=>hooked(q)||q.p.slug=='rail'
const reach=s=>{const lo=[1e9,1e9,1e9],hi=[-1e9,-1e9,-1e9];for(const[m,...at]of s.bits){const o=box_(m);for(let a=0;a<3;a++){lo[a]=Math.min(lo[a],(o.lo[a]+at[a])/I);hi[a]=Math.max(hi[a],(o.hi[a]+at[a])/I)}}return{lo,hi}},yOf=q=>onRail(q)?STRIP:single(q)?-FRONT:NATIVE
/* where a part is, in inches: x from the first post, y from the wall, z from the floor */
const boxOf=(q,b)=>{const r=reach(size(q,b)),x=left(b)+b.w/2+(q.x??0),y=yOf(q);return{lo:[r.lo[0]+x,r.lo[1]+y,r.lo[2]+q.z],hi:[r.hi[0]+x,r.hi[1]+y,r.hi[2]+q.z]}},left=b=>{let x=0;for(const c of D.bays){if(c==b)return x;x+=c.w}return x}
/* two parts meet if their boxes do. A hook and its own rail are meant to touch */
const meets=(q,b)=>{const a=boxOf(q,b);return D.bays.some(b2=>b2.parts.some(o=>{if(b2!=b&&!single(o)&&!single(q))return false;if(o==q||hooked(q)&&o.p.slug=='rail'||hooked(o)&&q.p.slug=='rail'&&o.z==q.z)return false;const c=boxOf(o,b2);return[0,1,2].every(i=>a.lo[i]<c.hi[i]-.02&&a.hi[i]>c.lo[i]+.02)}))}
const inside=(q,b)=>{const r=reach(size(q,b)),lim=b.w/2-1;if(single(q))return q.z+r.lo[2]>=LOW-.5&&q.z+r.hi[2]<=tall()+3;return q.z+r.lo[2]>=LOW&&q.z+r.hi[2]<=tall()+3+(q.p.slug=='rail'?-2:0)&&q.z<=tall()+1.75-1.4&&(!hooked(q)||q.x+r.lo[0]>=-lim&&q.x+r.hi[0]<=lim)}
const free=(q,b)=>inside(q,b)&&!meets(q,b)
/* a rail takes what hangs on it along */
const riders=(q,b)=>q.p.slug=='rail'?b.parts.filter(o=>hooked(o)&&o.z==q.z):[]

const write=()=>D.h+'/'+D.bays.map(b=>b.w+':'+b.parts.map(q=>`${q.p.slug}${q.k&&q.k!=String(b.w)?'!'+q.k:''}@${q.z}${q.x?'~'+q.x:''}`).join(',')).join(';')
const read=t=>{const[h,rest='']=t.split('/');const d={h:HEIGHTS[h]?h:'77',bays:[]};for(const s of rest.split(';').slice(0,MAX)){const[w,l='']=s.split(':');if(![37,32,24,16].includes(+w))continue;const b={w:+w,parts:[]};d.bays.push(b);for(const e of l.split(',')){const m=/^([a-z0-9-]+)(?:!([a-z0-9-]+))?@(-?[\d.]+)(?:~(-?[\d.]+))?$/.exec(e),p=m&&P.find(p=>p.slug==m[1]);if(p&&offered(p,b.w)&&b.parts.length<30)b.parts.push({p,z:+m[3],x:p.fit=='rail'?+(m[4]??0):p.fit=='one-post'?Math.sign(+(m[4]??0)||-1)*b.w/2:undefined,k:p.fit=='rail'||p.fit=='one-post'?undefined:p.sizes[m[2]]?m[2]:keyFor(p,b.w)})}}
  if(!d.bays.length)d.bays.push({w:32,parts:[]});return d}
/* only parts that really fit are kept, whatever the link says */
const clean=()=>{let n=0;const all=D.bays.map(b=>b.parts);for(const b of D.bays)b.parts=[];for(const[i,b]of D.bays.entries()){const L=all[i];for(const q of[...L.filter(q=>!hooked(q)),...L.filter(hooked)])if((!hooked(q)||b.parts.some(o=>o.p.slug=='rail'&&o.z==q.z))&&free(q,b))b.parts.push(q);else n++}return n}
const keep=()=>{undo.push(write());if(undo.length>60)undo.shift()},save=()=>history.replaceState(null,'','#design/'+write())
const say=t=>{said=t;$('say').textContent=t}
const hint=()=>sel?`${sel.q.p.name}, ${inches(sel.q.z)} in up. Drag it, use the arrow keys, or remove it.`:phone()?'Tap a bay, then a part below.':'Click a bay, then a part below. Drag parts up and down.'

/* ---------- changes */
function add(p){const b=D.bays[bayOn];if(!offered(p,b.w))return say('That one does not come in this bay\u2019s width.');const q={p,z:0,x:p.fit=='rail'?0:p.fit=='one-post'?-b.w/2:undefined,k:p.fit=='rail'||p.fit=='one-post'?undefined:keyFor(p,b.w)};let at=null
  if(hooked(q)){for(const r of b.parts.filter(o=>o.p.slug=='rail')){q.z=r.z;for(let x=0;x<b.w/2&&!at;x+=.5)for(const s of[-1,1]){q.x=x*s;if(free(q,b)){at=1;break}}if(at)break}
    if(!at)return say(b.parts.some(o=>o.p.slug=='rail')?'No room left on the rail in this bay.':'That hangs on a rail. Add a rail to this bay first.')}
  else{const r=reach(size(q,b)),top=Math.floor(Math.min(tall()-1,tall()+3-r.hi[2])),mid=Math.min(top,tall()>60?58:tall()-6);for(let d=0;d<90&&!at;d++)for(const z of[mid+d,mid-d]){q.z=z;if(free(q,b)){at=1;break}if(single(q)){q.x=-q.x;if(free(q,b)){at=1;break}q.x=-q.x}}if(!at)return say('No room left for that in this bay.')}
  keep();b.parts.push(q);sel={q,b};done()}
function remove(){if(!sel)return;keep();const{q,b}=sel,r=riders(q,b);b.parts=b.parts.filter(o=>o!=q&&!r.includes(o));sel=null;done()}
function bays(w){if(D.bays.length>=MAX)return say('Six bays is as many as this page draws.');keep();D.bays.push({w,parts:[]});bayOn=D.bays.length-1;sel=null;done()}
function dropBay(){if(D.bays.length<2)return say('That is the last bay.');keep();D.bays.splice(bayOn,1);bayOn=Math.min(bayOn,D.bays.length-1);sel=null;done()}
function back(){const t=undo.pop();if(!t)return;D=read(t);clean();sel=null;bayOn=Math.min(bayOn,D.bays.length-1);done(true)}
function step(dz,dx=0){if(!sel)return;const{q,b}=sel;if(single(q)&&dx)dx=Math.sign(dx)*b.w;keep();if(!shift_(q,b,q.z+dz,(q.x??0)+dx))undo.pop();done()}
/* move a part, with what hangs on it, if everything still fits. A hook stays on its rail */
function shift_(q,b,z,x){const R=riders(q,b),was=[q.z,q.x];if(hooked(q)){q.x=Math.round(x*2)/2}else{if(single(q))q.x=(x<0?-1:1)*b.w/2;q.z=Math.round(z*2)/2;for(const o of R)o.z=q.z}
  if(free(q,b)&&R.every(o=>free(o,b)))return was[0]!=q.z||was[1]!=q.x;[q.z,q.x]=was;for(const o of R)o.z=q.z;return false}
const placed=()=>D.bays.flatMap(b=>b.parts.map(q=>size(q,b)));
function done(quiet){save();tray();list();draw();want(placed()).then(draw,()=>say('Some drawings did not load. Check the connection and open this again.'));if(!quiet||!said)say(hint());$('undo').disabled=!undo.length;$('drop').disabled=!sel;$('height').value=D.h}

/* ---------- the drawing. The posts stand where their middles are a bay apart */
let cam,items=[];function draw(){if(!W||box.hidden)return;const w=cv.clientWidth,h=cv.clientHeight,T=wide(),H=Math.max(tall(),53),ph=phone(),k=Math.min((w-(ph?28:80))/(T+6),(h-(ph?130:150))/(H+12))/I
  cam={c:[T*I/2,-100,(H*I)/2+(ph?-10:-40)],k,yaw:.085,pitch:.2,deep:900,look:'day',flat:0,floor:0,under:400};items=[];const it=(m,x,y,z,q,c)=>items.push({m,p:[x*I,y*I,z*I],q,...c});let x=0
  const post=x=>{it('aux:post-'+tall(),x,-1.2,1.75);it('aux:foot-bar',x,-.7,1.25);for(const y of[-2.2,-13.95])it('aux:foot',x,y,0);it('aux:plate',x+.5,-.7,.75)}
  post(0);for(const b of D.bays){for(const q of b.parts){const k=Object.keys(q.p.sizes).find(k=>q.p.sizes[k]==size(q,b));for(const{m,at:[bx,by,bz],col,clear,dark}of pieces(q.p,k))it(m,x+b.w/2+(q.x??0)+bx/I,yOf(q)+by/I,q.z+bz/I,q,{col,clear,dark})}x+=b.w;post(x)}
  it('aux:floor',T/2,0,0);Kit.hot=sel?new Set(items.filter(i=>i.q==sel.q)):null;W.draw(items,cam,hour);Kit.hot=null
  const m=$('mark'),A=spot(left(D.bays[bayOn])+.6,1.75),B=spot(left(D.bays[bayOn])+D.bays[bayOn].w-.6,1.75);m.style.left=A[0]+'px';m.style.width=B[0]-A[0]+'px';m.style.top=(A[1]+B[1])/2+6+'px'}
const V=()=>Kit.view(cam.yaw,cam.pitch),spot=(x,z,y=-FRONT)=>{const r=Kit.app(V(),[x*I-cam.c[0],y*I-cam.c[1],z*I-cam.c[2]]);return[cv.clientWidth/2+r[0]*cam.k,cv.clientHeight/2+r[1]*cam.k]}
/* what is under the pointer: the part whose box the line of sight meets first, and the bay */
function under(e){const r=cv.getBoundingClientRect(),X=(e.clientX-r.left-r.width/2)/cam.k,Y=(e.clientY-r.top-r.height/2)/cam.k,v=V(),o=[0,1,2].map(a=>(cam.c[a]+v[a]*X+v[3+a]*Y)/I),d=[v[6],v[7],v[8]];let best=null,near=1e9,pad=phone()?1.2:.4;for(const b of D.bays)for(const q of b.parts){const c=boxOf(q,b);let t0=-1e9,t1=1e9;for(let a=0;a<3;a++){const m=(c.lo[a]-pad-o[a])/d[a],n=(c.hi[a]+pad-o[a])/d[a];t0=Math.max(t0,Math.min(m,n));t1=Math.min(t1,Math.max(m,n))}const at=t0-(hooked(q)?20:0);if(t0<=t1&&at<near){near=at;best={q,b}}}
  const t=(-FRONT-o[1])/d[1],x=o[0]+d[0]*t;let i=D.bays.findIndex(b=>x>=left(b)&&x<left(b)+b.w);return{hit:best,bay:i,x,z:o[2]+d[2]*t}}
function hands(){cv.onpointerdown=e=>{const u=under(e);if(u.hit){sel=u.hit;bayOn=D.bays.indexOf(sel.b);drag={z:u.z-sel.q.z,x:u.x-(sel.q.x??0),was:write()};cv.setPointerCapture(e.pointerId)}else{sel=null;if(u.bay>=0)bayOn=u.bay}said='';done()}
  cv.onpointermove=e=>{const u=under(e);if(!drag){cv.classList.toggle('part',!!u.hit);return}if(shift_(sel.q,sel.b,u.z-drag.z,u.x-drag.x)){draw();say(hint())}}
  cv.onpointerup=cv.onpointercancel=()=>{if(drag&&drag.was!=write())undo.push(drag.was);if(drag){drag=null;done()}}
  addEventListener('keydown',e=>{if(box.hidden||/SELECT|INPUT/.test(e.target.tagName))return;const k=e.key,m={ArrowUp:[.5,0],ArrowDown:[-.5,0],ArrowLeft:[0,-.5],ArrowRight:[0,.5]}[k];if(k=='Escape')close();else if(k=='Delete'||k=='Backspace')remove();else if((e.ctrlKey||e.metaKey)&&k=='z')back();else if(m&&sel)step(...m);else return;e.preventDefault()})}

/* ---------- the tray, with a small drawing of each part, made once */
const pics=new Map;function pic(p,k){const id=p.slug+k;if(pics.has(id))return pics.get(id);const s=p.sizes[k],r=reach(s),v=Kit.view(...Kit.ISO),c=r.lo.map((l,a)=>(l+r.hi[a])/2*I);let w=0,h=0;for(let n=0;n<8;n++){const q=Kit.app(v,[0,1,2].map(a=>(n>>a&1?r.hi:r.lo)[a]*I-c[a]));w=Math.max(w,Math.abs(q[0]));h=Math.max(h,Math.abs(q[1]))}
  const o=document.createElement('canvas');o.width=124;o.height=84;want([s]).then(()=>{W.draw(pieces(p,k).map(({m,at:[x,y,z],col,clear,dark})=>({m,p:[x-c[0],y-c[1]-2500,z-c[2]],part:0,col,clear,dark})),{c:[0,-2500,0],k:Math.min(52/w,34/h),look:'day',flat:1},11,[124,84]);o.width=cv.width;o.height=cv.height;o.getContext('2d').drawImage(cv,0,0);clearTimeout(pic.t);pic.t=setTimeout(draw)}).catch(()=>{});pics.set(id,o);return o}
function tray(){const b=D.bays[bayOn],L=P.filter(p=>offered(p,b.w)),T=data.groups.filter(g=>L.some(p=>groupOf(p)==g[0]));if(!T.some(g=>g[0]==tab))tab=T[0]?.[0];const id=b.w+tab;if(tray.id==id)return;tray.id=id
  $('tabs').replaceChildren(...T.map(g=>{const t=button(g[1],()=>{tab=g[0];tray();draw()},'');t.setAttribute('aria-pressed',g[0]==tab);return t}))
  $('parts').replaceChildren(...L.filter(p=>groupOf(p)==tab).sort((a,b)=>(b.slug=='rail')-(a.slug=='rail')).map(p=>{const k=p.fit=='rail'||p.fit=='one-post'?'one':p.slug=='rail'?String(b.w):keyFor(p,b.w),c=el('button',null,pic(p,k),p.name,el('small',null,usd(p.sizes[k].cost?.each?.[1])+(p.sizes[k].cost?.missing?'+':'')));c.type='button';c.onclick=()=>add(p);return c}));$('parts').scrollLeft=0}

/* ---------- what it takes, and what it costs. One of a size costs more than ten, so the count sets the price */
function list(){const N=new Map;for(const b of D.bays)for(const q of b.parts){const k=hooked(q)||single(q)?'one':q.k,id=q.p.slug+'/'+k;N.set(id,{p:q.p,k,n:(N.get(id)?.n??0)+1})}
  let sum=0,lo=0,hi=0,miss=0;const open_=c=>c?.missing?'+':'';const far=new Set,rows=[...N].map(([id,{p,k,n}])=>{const s=p.sizes[k],c=s.cost,e=c&&(c.each[n>=10?10:n>=2?2:1]??c.each[1]);if(s.front>FEET)far.add(p.name);if(typeof e=='number'){sum+=e*n;const f=e/c.each[1];lo+=c.low*f*n;hi+=c.high*f*n;if(c.missing)miss++}else miss++;const a=el('a',null,p.name);a.href='#part/'+id;return el('div',null,el('dt',null,`${n} \u00d7 `,a,k=='one'?'':`, ${sizeShort(p,k)}`),el('dd',null,typeof e=='number'?usd(e*n)+open_(c):'\u2013'))})
  const posts=D.bays.length+1,rate=P.flatMap(p=>Object.values(p.sizes)).flatMap(s=>s.cost?.lines??[]).find(l=>l.what=='bar-1010-per-in')?.each??.26,bar=posts*(tall()+14.25)*rate+posts;sum+=bar;lo+=bar*.9;hi+=bar*1.6
  $('list').replaceChildren(...[button('Back to the wall',()=>box.classList.remove('list'),'b shut'),el('h2',null,'What it takes'),el('dl',null,...rows,el('div',null,el('dt',null,`${posts} posts, ${inches(tall())} in, and ${posts} floor bars`),el('dd',null,usd(bar)))),el('dl','sum',el('div',null,el('dt',null,miss?'About, not complete':'About'),el('dd',null,usd(Math.round(sum)).replace('.00','')+(miss?'+':''))),el('div',null,el('dt',null,'Likely range'),el('dd',null,`${usd(Math.round(lo)).replace('.00','')} to ${usd(Math.round(hi)).replace('.00','')}`))),
    miss?el('p',null,`Not complete: ${miss} ${miss==1?'part has':'parts have'} things with no price yet, marked +. The real cost is higher.`):null,el('p',null,'An estimate, before tax and freight. Feet, floor brackets, end caps, wall bumpers and tethers are not counted.'),far.size?el('p','warn',`${[...far].join(', ')}: reaches past the front feet, ${FEET} in from the wall. Weight out there can tip the wall.`):null,el('p','warn','Nothing here has been built or load tested. This page checks that parts don\u2019t run into each other. It does not check strength. Tether the wall to studs.'),
    el('div','row',button('Copy link',async e=>{const b=e.target;try{await navigator.clipboard.writeText(location.href);b.textContent='Copied'}catch{b.textContent='Copy it from the address bar'}setTimeout(()=>b.textContent='Copy link',2000)}))].filter(Boolean))}

/* ---------- opening and closing */
async function open(t){if(!box){document.head.append(el('style',null,CSS));box=el('section');box.id='d';box.setAttribute('role','dialog');box.setAttribute('aria-modal','true');box.setAttribute('aria-label','Design your own');cv=document.createElement('canvas');cv.id='d-live';cv.tabIndex=0;cv.setAttribute('role','img');cv.setAttribute('aria-label','Your wall. Pick a bay and a part, then drag it or use the arrow keys.')
    const pick=(id,label,L,f)=>{const s=el('select',null,...L.map(([v,t])=>new Option(t,v)));s.id='d-'+id;s.ariaLabel=label;s.onchange=()=>f(s.value,s);return s},id=(e,i)=>{e.id='d-'+i;return e},mark=id(el('i'),'mark');mark.style.cssText='position:absolute;height:3px;background:var(--red);pointer-events:none;border-radius:2px'
    box.append(id(el('div',null,cv,mark,id(el('div',null,button('Close',close),pick('add','Add a bay',[['','Add a bay'],[37,'37 in bay'],[32,'32 in bay'],[24,'24 in bay'],[16,'16 in bay']],(v,s)=>{s.value='';if(v)bays(+v)}),button('Remove bay',dropBay),pick('height','Post height',[['77','77 1/4 in posts'],['53','53 1/4 in posts'],['25','25 1/4 in posts']],v=>{keep();D.h=v;sel=null;const n=clean();said='';done();if(n)say(`${n} ${n==1?'part':'parts'} did not fit those posts, and came off.`)}),id(button('Undo',back),'undo'),id(button('Remove part',remove),'drop'),id(button('Parts and cost',()=>box.classList.add('list')),'more')),'top'),id(el('p'),'say')),'stage'),id(el('aside'),'list'),id(el('div',null,id(el('div'),'tabs'),id(el('div'),'parts')),'tray'));document.body.append(box)}
  box.hidden=false;document.body.classList.add('lock');document.documentElement.classList.add('b-open');site_.away(true);say('Loading.')
  if(!W){try{[data,W]=await Promise.all([PARTS_,Wall(cv,{keep:true}),Kit.pack('design')]);P=data.parts}catch(e){console.error(e);return say('This needs WebGL 2, which this browser does not offer.')}hands();new ResizeObserver(()=>draw()).observe(cv)}
  D=read(t||START);const n=clean();sel=null;bayOn=0;undo=[];tray.id=null;said='';done();if(t&&n)say(`${n} ${n==1?'part':'parts'} in that link did not fit, and came off.`)}
function close(){if(!box||box.hidden)return;box.hidden=true;box.classList.remove('list');document.body.classList.remove('lock');document.documentElement.classList.remove('b-open');if(location.hash.startsWith('#design'))history.replaceState(null,'',location.pathname+location.search);site_.away(false)}
const route=()=>{const m=/^#design(?:\/(.*))?$/.exec(location.hash);if(m){if(!box||box.hidden||m[1]&&m[1]!=write())open(decodeURIComponent(m[1]??''))}else close()}
addEventListener('hashchange',route);if(location.hash.startsWith('#design'))addEventListener('wall-ready',route,{once:true})
window.design_={state:()=>write(),count:()=>D.bays.reduce((s,b)=>s+b.parts.length,0),add:s=>add(P.find(p=>p.slug==s)),spot:(i,n)=>{const b=D.bays[i],c=boxOf(b.parts[n],b);return spot((c.lo[0]+c.hi[0])/2,(c.lo[2]+c.hi[2])/2,c.lo[1])}}
}

/* SPDX-License-Identifier: AGPL-3.0-or-later. Part of Erect or Set, December 2026.
   The facts about each part, the costs table, the drawings of how parts fit, and the sizes. Loaded after wall.js and before site.js. */
const PARTS_=fetch('data/parts.json').then(r=>{if(!r.ok)throw Error('parts.json '+r.status);return r.json()}),HW={}
const SOURCE='https://github.com/ptitty12/erect_or_set',GROMA='https://github.com/callil/groma/tree/main/parts/'
const FIT={'bolt-on':['Bolt-on','It bolts into the slots of the posts, at any height.'],'hook-strip':['Hook strip','It hooks into a slotted steel strip bolted to the front of each post.'],'one-post':['One post','It bolts to one post, at any height.'],rail:['Rail','It clips over a level rail between two posts.'],'as-is':['Loose','It needs no fixing to the posts.'],adapter:['Adapter','It bolts to the posts, and other parts hang on it.']}
const el=(t,c,...k)=>{const e=document.createElement(t);if(c)e.className=c;e.append(...k.filter(x=>x!=null&&x!==false));return e},link=(t,href)=>Object.assign(el('a',null,t),{href,target:'_blank',rel:'noopener'})
const usd=v=>typeof v=='number'?'$'+v.toLocaleString('en-US',{minimumFractionDigits:v<100?2:0,maximumFractionDigits:v<100?2:0}):'\u2013',at_n=(v,n)=>typeof v=='number'?v:v?.[n]
const inches=v=>{const w=Math.floor(v+1/32),f=Math.round((v-w)*16);if(f<=0)return String(w);let a=f,b=16;while(a%2==0){a/=2;b/=2}return(w?w+' ':'')+a+'/'+b}
/* ---------- what a part is drawn from. boxes in parts.json give the size of every shape, so pages are laid out before the shapes arrive */
let BOX={},PACK_=[];const box_=m=>BOX[m]
/* the pieces of one size: {m, at, col, clear, dark, mv}. In our own designs all that stands still is joined, so a part with a hundred pegs is one drawing */
const pieces=(p,k)=>{const s=p.sizes[k];if(s.pieces)return s.pieces;const out=[],G=new Map
  for(const[m,x,y,z,c,mv]of s.bits){const col=c||undefined,clear=m.startsWith('glass_'),dark=!!col&&Kit.luma([1,3,5].map(i=>parseInt(col.slice(i,i+2),16)/255))<.2,q={m,at:[x,y,z],col,clear,dark,mv:mv||null}
    if(!p.original||m.startsWith('wood_'))out.push(q);else{const id=(clear?'clear'+col:dark?'dark'+col:'')+(mv?JSON.stringify(mv):'');G.has(id)?G.get(id).push(q):G.set(id,[q])}}
  for(const L of G.values()){if(L.length==1){out.push(L[0]);continue}const n=`j:${p.slug}|${k}|${out.length}`,lo=[1e9,1e9,1e9],hi=[-1e9,-1e9,-1e9],one=L[0].clear||L[0].dark;for(const q of L){const b=BOX[q.m];for(let a=0;a<3;a++){lo[a]=Math.min(lo[a],b.lo[a]+q.at[a]);hi[a]=Math.max(hi[a],b.hi[a]+q.at[a])}}
    BOX[n]={lo,hi};Kit.shapes[n]={lo,hi,one,join:L.map(q=>[q.m,...q.at,q.col])};out.push({...L[0],m:n,at:[0,0,0],col:one?L[0].col:'#ffffff'})}
  return s.pieces=out}
/* fetch the files these sizes need. true once they are all here */
const want=L=>Promise.all([...new Set(L.flatMap(s=>s.bits.map(b=>BOX[b[0]]?.pack)))].filter(n=>n!==undefined).map(n=>Kit.pack(PACK_[n])))
/* the two sets the parts come in, by their kind in parts.json */
const SETS=[['mount','Shelves, hooks and holders'],['contraption','Contraptions']]
/* some sizes are bays, some are how long a strip is */
/* a size is a bay (37), a bay and more (24-two-drawers), only more (two-drawers), or one. bayOf: 0 if it fits any bay */
const bayOf=k=>+(/^\d+/.exec(k)?.[0]??0),sizeShort=(p,k)=>k=='one'?'One size':k.replace(/^(\d+)-?/,(_,n)=>n+' in'+(/^\d+$/.test(k)?'':', ')).replace(/-/g,' ').replace(/^./,c=>c.toUpperCase()),sizeName=(p,k)=>k=='one'?'one size':p.lengths?k+' in long':bayOf(k)?'for a '+sizeShort(p,k).replace(' in',' in bay'):sizeShort(p,k).toLowerCase(),byBay=(a,b)=>bayOf(b)-bayOf(a)||a.length-b.length
const SURE={listed:'Listed price',quoted:'Shop price',estimate:'Estimate'},sure=c=>SURE[c]??(c?c[0].toUpperCase()+c.slice(1):'\u2013')
const lineName=(p,w)=>HW[w]??(/do-not-print/.test(w)?'The other printed copies':/-/.test(w)&&!/ /.test(w)?w.replace(/-(\d+)-in$/,', $1 in').replace(/-/g,' ').replace(/^./,c=>c.toUpperCase()):w)

const loose=x=>x?.pieces_in_file>1?`, ${x.pieces_in_file} loose pieces in the file`:''
const MADE={steel:'steel',al5052:'5052 aluminum',plywood:'plywood',acrylic:'acrylic',rod:'rod',bar:'1 \u00d7 1 in T-slot bar',pine:'pine board'}
const madeOf=m=>{const[k,...r]=m.split('-');return m=='bought'?'bought, shown for its size only':k=='print'?r.join(' ').toUpperCase():k=='rod'?`${r.at(-1)} in ${r.slice(0,-1).join(' ')} rod`:k=='bar'?MADE.bar:k=='pine'?r.join(' ')+' '+MADE.pine:`${r.join(' ')} in ${MADE[k]??k}`},pretty=n=>n.replace(/\.(step|stp)$/i,'').replace(/-/g,' ')
/* the sheet beside a part: size, cost, fit, what changed, hardware, files, notes */
function Sheet(p,k,pick,shut){const s=p.sizes[k],c=s.cost,L=[],head=t=>L.push(el('h3',null,t)),text=(t,cl)=>t&&L.push(el('p',cl,t)),list=(a,cl)=>L.push(el('ul',cl,...a.map(x=>el('li',null,x))))
  const x=el('button','shut','Close');x.type='button';x.onclick=shut;L.push(x)
  const keys=Object.keys(p.sizes).sort(byBay),plain=keys.every(q=>/^\d+$/.test(q));if(keys.length>1)L.push(el('div','pick',...keys.map(q=>{const b=el('button',null,plain?q+(q==keys.at(-1)?p.lengths?' in long':' in bay':''):sizeShort(p,q));b.type='button';b.setAttribute('aria-pressed',q==k);b.onclick=()=>q!=k&&pick(q);return b})))
  if(p.original)L.push(el('p','tag',el('b',null,'New design'),p.tag?'. '+p.tag:''))
  if(p.warning)L.push(el('p','warn',el('b',null,'Take care. '),p.warning))
  head(c?.missing?'Cost of one, not complete':'Cost of one')
  if(c){const row=(a,b)=>el('div',null,el('dt',null,a),el('dd',null,b));L.push(el('dl','money',row('If you order 1',usd(at_n(c.each,1))),row('If you order 2',usd(at_n(c.each,2))),row('If you order 10',usd(at_n(c.each,10))),row('Likely range for 1',usd(at_n(c.low,1))+' to '+usd(at_n(c.high,1))),row('How sure',sure(c.confidence))))
    if(c.lines?.length)L.push(el('details',null,el('summary',null,'What is in it'),el('ul',null,...c.lines.map(l=>el('li',null,`${+(+l.qty).toFixed(2)} \u00d7 ${lineName(p,l.what)}, ${usd(l.each)}`,el('small',null,`${sure(l.confidence)}. ${(l.source??'').replace(/^./,c=>c.toUpperCase())}`))))))}
  else text('Not worked out yet.')
  if(c?.missing)text(`Not complete: ${c.missing} ${c.missing==1?'thing has':'things have'} no price yet, so the real cost is higher.`);if(c?.printed)text(`Prints: ${Math.round(c.printed.grams)} g of filament. ${c.printed.note}`)
  if(p.store)text('Built from hardware-store parts. Nothing goes to a laser shop.')
  const ch=p.cheaper;if(ch){head('Cheaper from the hardware store');for(const u of ch.use){const q=P0.find(x=>x.slug==u),z=q&&(q.sizes[k]?k:Object.keys(q.sizes)[0]);if(!q)continue;const a=el('a',null,q.name);a.href=`#part/${u}/${z}`;L.push(el('p',null,a,`, about ${usd(at_n(q.sizes[z].cost?.each,1))}. ${q.line}`))}text(ch.note)}
  head('How it fits');text(`${FIT[p.fit]?.[0]??p.fit}. ${p.slug=='under-desk-drawer'?'It bolts up into two bars under the desk, not to the posts.':FIT[p.fit]?.[1]??''}`);if(p.also_fits?.length)text('Also: '+p.also_fits.map(f=>(FIT[f]?.[0]??f).toLowerCase()).join(', ')+'.')
  head('Size');const d=[];if(s.size)d.push(s.size.map(inches).join(' \u00d7 ')+' in, wide \u00d7 deep \u00d7 high');if(s.front)d.push('Front edge '+inches(s.front)+' in from the wall');if(s.lb)d.push(s.lb+' lb');if(p.material)d.push(p.material);if(p.process)d.push(p.process.replace(/^./,c=>c.toUpperCase()));list(d)
  if(p.changes?.length){head(p.groma?'Changed from Groma':p.original?'How it is built':'What it is');list(p.changes)}
  if(s.hw.length){head('Hardware');list(s.hw.map(([q,i])=>i=='bar-1010-per-in'?`${q} in of 1 \u00d7 1 in T-slot bar`:`${q} \u00d7 ${HW[i]??i}`))}
  const P_=s.files.filter(f=>f[6]?.print_in);if(P_.length){head('Printed pieces');list(P_.map(([n,q,,m,,,x])=>`${q} \u00d7 ${pretty(n).replace(/ print \d+$/,'')}: ${x.print_in.map(v=>Math.round(v*25.4)).join(' \u00d7 ')} mm${x.grams?`, ${x.grams<1?'under 1':Math.round(x.grams)} g each`:''}${loose(x)}, ${madeOf(m)}`))}
  if(s.files.length){head('Files');L.push(el('ul','files',...s.files.map(([n,q,src,m,,,x])=>{const i=x?.color&&el('i','dot');if(i)i.style.background=x.color;return el('li',null,i,`${q} \u00d7 ${n}${loose(x)}${src=='groma'?', Groma\u2019s own, not changed':p.original&&m?', '+madeOf(m)+(x?.length_in?`, ${inches(x.length_in)} in long`:''):''}`)})))}
  if(p.notes){head('Notes');text(p.notes)}
  if(p.groma)L.push(el('p',null,link('Groma\u2019s original part',GROMA+p.groma)))
  return L}

let P0=[]
PARTS_.then(j=>{P0=j.parts;Object.assign(HW,j.hardware);PACK_=j.packs;for(const n in j.boxes){const b=j.boxes[n];BOX[n]={lo:b.slice(0,3),hi:b.slice(3,6),pack:b[6]}}for(const[m,a,at]of j.crops){const b=BOX[m];if(b)BOX[m+'~']={lo:b.lo.map((v,i)=>i==a?at:v),hi:b.hi,pack:b.pack}}
  for(const p of j.parts)p.lengths=p.slug.startsWith('hook-strip')
  /* ---------- every part and what it costs */
  const box=document.getElementById('table'),rows=j.parts.flatMap(p=>Object.keys(p.sizes).sort(byBay).map(k=>({p,k,s:p.sizes[k],c:p.sizes[k].cost})))
  const COLS=[['Part',r=>r.p.name],['Size',r=>bayOf(r.k)],['Fit',r=>r.p.fit],['1',r=>at_n(r.c?.each,1)??1e9],['2',r=>at_n(r.c?.each,2)??1e9],['10',r=>at_n(r.c?.each,10)??1e9],['Range for 1',r=>r.c?.low??1e9],['How sure',r=>r.c?.confidence??'~']]
  let by=-1,down=1;const draw=()=>{const R=by<0?rows:[...rows].sort((a,b)=>{const x=COLS[by][1](a),y=COLS[by][1](b);return(x<y?-1:x>y?1:0)*down});let g=null
    box.replaceChildren(el('table',null,el('thead',null,el('tr',null,...COLS.map(([t],i)=>{const b=el('button',null,t);b.type='button';b.onclick=()=>{if(by==i)down=-down;else{by=i;down=1}draw()};const h=el('th',i>2&&i<7?'n':null,b);h.scope='col';h.setAttribute('aria-sort',by==i?down>0?'ascending':'descending':'none');return h}))),
      el('tbody',null,...R.flatMap(r=>{const a=el('a',null,r.p.name),nu=r.p.store?el('small',null,' Store-built'):r.p.original?el('small',null,' New'):null;a.href=`#part/${r.p.slug}/${r.k}`;const row=el('tr',null,el('td',null,a,nu),el('td',null,sizeShort(r.p,r.k)+(r.p.lengths?' long':'')),el('td',null,FIT[r.p.fit]?.[0]??r.p.fit),...[1,2,10].map(n=>el('td','n',usd(at_n(r.c?.each,n))+(r.c?.missing?'+':''))),el('td','n',r.c?`${usd(at_n(r.c.low,1))} to ${usd(at_n(r.c.high,1))}`:'\u2013'),el('td',null,r.c?r.c.missing?`Not complete, ${r.c.missing} without a price`:sure(r.c.confidence):'Not worked out'))
        if(by<0&&g!=r.p.kind+r.p.group){const cell=(t,c)=>{const h=el('th',null,t);h.colSpan=8;h.scope='colgroup';return el('tr',c,h)},top=g?.startsWith(r.p.kind)?[]:[cell(SETS.find(q=>q[0]==r.p.kind)[1],'group set')];g=r.p.kind+r.p.group;return[...top,cell((j.groups.find(q=>q[0]==r.p.group)??[0,r.p.group])[1],'group'),row]}return[row]}))))}
  draw();document.getElementById('asof').textContent=j.asof?new Date(j.asof+'T12:00').toLocaleDateString('en-US',{year:'numeric',month:'long',day:'numeric'}):''
  const no=document.getElementById('notneeded');if(j.not_needed?.length)no.append(el('dl',null,...j.not_needed.map(q=>el('div',null,el('dt',null,q.name),el('dd',null,q.why)))));else no.hidden=true
  document.getElementById('count').textContent=`${j.parts.length} parts, ${rows.length} sizes.`}).catch(e=>{console.error(e);document.getElementById('table').textContent='The parts list did not load. Try again in a moment.'})

/* ---------- how parts fit: three small drawings by the same engine, made when they come into view */
{const box=document.getElementById('ways');
const show=async()=>{try{const cv=document.createElement('canvas'),[F,W]=await Promise.all([fetch('data/fits.json').then(r=>r.json()),Wall(cv,{clear:true,keep:true,dpr:Math.min(2,devicePixelRatio||1)})])
  Object.assign(W.D.shapes,F.shapes);for(const fig of box.querySelectorAll('canvas')){const f=F.views[fig.dataset.fit];if(!f)continue;const w=fig.clientWidth,h=fig.clientHeight;W.draw(f.items.map(([m,x,y,z,col])=>({m,p:[x,y,z],col})),{c:f.c,k:Math.min(w/f.w,h/f.h),yaw:f.yaw,pitch:f.pitch,shade:0,look:'day',flat:1},11,[w,h]);fig.width=cv.width;fig.height=cv.height;fig.getContext('2d').drawImage(cv,0,0)}
  cv.getContext('webgl2').getExtension('WEBGL_lose_context')?.loseContext()}catch(e){console.error(e);box.classList.add('plain')}}
/* the big wall is set up first, so the two never fight over the graphics card */
addEventListener('wall-ready',()=>new IntersectionObserver((e,o)=>{if(e.some(x=>x.isIntersecting)){o.disconnect();show()}},{rootMargin:'400px'}).observe(box),{once:true})}

/* ---------- sizes */
{const SIZES=[['Posts apart, desk',[32]],['Posts apart, TV',[37]],['Other bays',[24,16]],['Post',[1]],['Post face to wall',[1.7]],['Floor bars reach',[14.95]],['Bolt-on part, bay less',[1.12]]],$=i=>document.getElementById(i)
const units=cm=>{$('sizes').replaceChildren(...SIZES.flatMap(([k,v])=>[el('dt',null,k),el('dd',null,v.map(x=>cm?+(x*2.54).toFixed(1):x).join(', ')+(cm?' cm':' in'))]));$('in').setAttribute('aria-pressed',!cm);$('cm').setAttribute('aria-pressed',cm)}
units(false);$('in').onclick=()=>units(false);$('cm').onclick=()=>units(true)}

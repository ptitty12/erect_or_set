/* SPDX-License-Identifier: AGPL-3.0-or-later
   The drawing engine of the Groma website, https://github.com/callil/groma, copyright 2026 github.com/callil.
   Changed for Erect or Set, December 2026: our own wall, posts and parts; Groma's uprights, objects and books are gone. */
/* Live line drawing of the wall. Shapes come from shapes.json (mm, z up, wall at y = 0, room toward -y).
   Every shape is filled with a flat tone, then its creases and outline are drawn as thin quads, hidden where something stands in front.
   Nothing is see-through: parts grow out of a line or a point and stay solid. */
{
const P=25.4
const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),lerp=(a,b,t)=>a+(b-a)*t,ease=x=>{x=clamp(x);return x*x*x*(x*(6*x-15)+10)}
const ISO=[Math.PI/4,Math.asin(1/Math.sqrt(3))]
/* rows: screen right, screen down, away from the eye. ISO is the isometric view, 0 and 0 faces the wall */
const view=(yaw,pitch)=>{const c=Math.cos(yaw),s=Math.sin(yaw),q=Math.cos(pitch),p=Math.sin(pitch);return[c,s,0,  s*p,-c*p,-q, -s*q,c*q,-p]}
const mul=(A,B)=>{const o=Array(9);for(let r=0;r<3;r++)for(let c=0;c<3;c++)o[r*3+c]=A[r*3]*B[c]+A[r*3+1]*B[3+c]+A[r*3+2]*B[6+c];return o}
const app=(A,v)=>[0,3,6].map(r=>A[r]*v[0]+A[r+1]*v[1]+A[r+2]*v[2])
const ry=a=>{const c=Math.cos(a),s=Math.sin(a);return[c,0,s,0,1,0,-s,0,c]},FLIP=[-1,0,0,0,-1,0,0,0,1]
const heroFile=fetch('data/hero.json').catch(()=>null);
const raw=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0)).buffer
/* Shapes come in several files: the wall's own first, the rest when something needs them (want). All walls on the page share them.
   A joined shape ({join}) is the pieces of one part that never move, drawn as one: [shape, x, y, z, color] each */
const SHAPES={},PACKS=new Map
const pack=n=>{let p=PACKS.get(n);if(!p)PACKS.set(n,p=fetch(`data/shapes-${n}.json`).then(r=>{if(!r.ok)throw Error(`shapes-${n} ${r.status}`);return r.json()}).then(D=>{Object.assign(SHAPES,D.shapes);for(const[m,a,at]of D.crops??[])SHAPES[m+'~']={...crop(SHAPES[m],a,at),col:SHAPES[m].col}}).catch(e=>{PACKS.delete(n);throw e}));return p}   // crops: long bars and strips, one end
const load=()=>pack('wall').then(()=>({shapes:SHAPES}))
const has=n=>{const o=SHAPES[n];return!!o&&(!o.join||o.join.every(b=>SHAPES[b[0]]))}
const rgb=c=>[1,3,5].map(i=>parseInt(c.slice(i,i+2),16)/255)
function joined(o){const v=[],tri=[],e=[],c=[];let den=0,n=0,R=0;for(const[m,x,y,z,col]of o.join){const u=unpack(SHAPES[m]),at=v.length/3,p=[x,y,z],k=o.one?[1,1,1]:col?rgb(col):colorOf('');for(let i=0;i<u.v.length;i++)v.push(u.v[i]+p[i%3]);for(let i=0;i<u.v.length;i+=3)c.push(...k);for(const i of u.tri)tri.push(i+at);for(let i=0;i<u.e.length;i++){const j=i%14;e.push(j<6?u.e[i]+p[j%3]:u.e[i])}den+=u.den*u.e.length;n+=u.e.length}
  const M=e.length/14,E=new Float32Array(M*14),ord=Array.from({length:M},(_,i)=>i).sort((a,b)=>e[b*14+13]-e[a*14+13]);ord.forEach((i,k)=>{for(let j=0;j<14;j++)E[k*14+j]=e[i*14+j]});for(let i=0;i<v.length;i+=3)R=Math.max(R,Math.hypot(v[i],v[i+1],v[i+2]));return{v:Float32Array.from(v),tri:new Uint32Array(tri),e:E,R,den:n?den/n:.02,c:Uint8Array.from(c,x=>x*255)}}

/* triangles with their normals, and every edge that could ever be a line, with the normals of the faces beside it */
const points=o=>{const q=new Uint16Array(raw(o.p));return Float32Array.from(q,(x,i)=>o.lo[i%3]+x/65535*(o.hi[i%3]-o.lo[i%3]))}
/* the end of a long plate, cut off at `at` along axis a, for the parts grid: whole, a 48 in plate is only a stick there. The cut is capped but gets no line, so it reads as going on */
function crop(o,a,at){const v=points(o),ix=new Uint16Array(raw(o.i)),V=[],I=[],use=new Map,add=(k,p)=>{let j=use.get(k);if(j===undefined){use.set(k,j=V.length/3);V.push(...p)}return j},pt=i=>[v[i*3],v[i*3+1],v[i*3+2]]
  for(let t=0;t<ix.length;t+=3){const T=[ix[t],ix[t+1],ix[t+2]],F=[];T.forEach((i,n)=>{const j=T[(n+1)%3],p=pt(i),q=pt(j),x=p[a]-at,y=q[a]-at;if(x>=0)F.push(add(i,p));if(x>=0!=y>=0){const f=x/(x-y),c=p.map((w,b)=>w+(q[b]-w)*f);c[a]=at;F.push(add(i<j?i+'-'+j:j+'-'+i,c))}});for(let n=2;n<F.length;n++)I.push(F[0],F[n-1],F[n])}
  const b=(a+1)%3,c=(a+2)%3,n=V.length/3;for(const[x,y]of[[0,0],[0,1],[1,1],[1,0]]){const p=[];p[a]=at;p[b]=(x?o.hi:o.lo)[b];p[c]=(y?o.hi:o.lo)[c];V.push(...p)}I.push(n,n+1,n+2,n,n+2,n+3)
  const lo=o.lo.slice();lo[a]=at;return{c:o.c,lo,hi:o.hi,v:Float32Array.from(V),ix:I,l:'',cut:[a,at]}}
function unpack(o){const v=o.v??points(o),ix=o.ix??new Uint16Array(raw(o.i)),l=new Int16Array(raw(o.l)),n=v.length/3
  const E=new Map,N=[],area=[],tri=[];for(let t=0;t<ix.length;t+=3){const a=ix[t]*3,b=ix[t+1]*3,c=ix[t+2]*3,x=v[b]-v[a],y=v[b+1]-v[a+1],z=v[b+2]-v[a+2],X=v[c]-v[a],Y=v[c+1]-v[a+1],Z=v[c+2]-v[a+2];let p=y*Z-z*Y,r=z*X-x*Z,s=x*Y-y*X;const d=Math.hypot(p,r,s);if(d<1e-7)continue
    const f=N.length/3;N.push(p/d,r/d,s/d);area.push(d/2);tri.push(ix[t],ix[t+1],ix[t+2]);for(const[i,j]of[[ix[t],ix[t+1]],[ix[t+1],ix[t+2]],[ix[t+2],ix[t]]]){const k=i<j?i*n+j:j*n+i,e=E.get(k);e?e.push(f):E.set(k,[f])}}
  const e=[];for(const[k,f]of E){const i=Math.floor(k/n)*3,j=(k%n)*3,a=f[0]*3,b=f[1]===undefined?-1:f[1]*3,d=b<0?0:N[a]*N[b]+N[a+1]*N[b+1]+N[a+2]*N[b+2];if(b>=0&&(d>1-1e-6||d<-.9999&&Math.min(area[f[0]],area[f[1]])<.1)||o.cut&&Math.abs(v[i+o.cut[0]]-o.cut[1])+Math.abs(v[j+o.cut[0]]-o.cut[1])<.01)continue
    e.push(v[i],v[i+1],v[i+2],v[j],v[j+1],v[j+2],N[a],N[a+1],N[a+2],...(b<0?[0,0,0]:[N[b],N[b+1],N[b+2]]),b<0||d<o.c?1:0)}
  for(let i=0;i<l.length;i+=6)e.push(l[i]/20,l[i+1]/20,l[i+2]/20,l[i+3]/20,l[i+4]/20,l[i+5]/20,0,0,0,0,0,0,2)
  /* how big the detail an edge belongs to is: edges that touch are one detail (a slot, a screw recess, a whole bottle) */
  const M=e.length/13,up=Int32Array.from({length:M},(_,i)=>i),root=i=>{while(up[i]!=i)i=up[i]=up[up[i]];return i},at=new Map;for(let i=0;i<M;i++)for(const j of[0,3]){const q=i*13+j,k=Math.round(e[q]*20)+','+Math.round(e[q+1]*20)+','+Math.round(e[q+2]*20),w=at.get(k);if(w===undefined)at.set(k,i);else up[root(i)]=root(w)}
  const B=new Map;for(let i=0;i<M;i++){const g=root(i);let b=B.get(g);if(!b)B.set(g,b=[1e9,1e9,1e9,-1e9,-1e9,-1e9]);for(let j=0;j<6;j++){const a=j%3,x=e[i*13+j];if(x<b[a])b[a]=x;if(x>b[a+3])b[a+3]=x}}
  for(const[g,b]of B){const d=[b[3]-b[0],b[4]-b[1],b[5]-b[2]].sort((p,q)=>q-p);B.set(g,Math.sqrt(d[0]*Math.max(d[1],d[0]/8)))}
  const E2=new Float32Array(M*14),big=Float32Array.from({length:M},(_,i)=>B.get(root(i))),order=Array.from({length:M},(_,i)=>i).sort((a,b)=>big[b]-big[a]);order.forEach((i,n)=>{for(let j=0;j<13;j++)E2[n*14+j]=e[i*13+j];E2[n*14+13]=big[i]})   // biggest detail first, so a small drawing can stop early
  let R=0;for(let i=0;i<v.length;i+=3)R=Math.max(R,Math.hypot(v[i],v[i+1],v[i+2]));const X=[0,1,2].map(a=>o.hi[a]-o.lo[a]).sort((p,q)=>q-p),slim=clamp(R*R/(X[0]*Math.max(X[1],1)),1,40);return{v,tri:new Uint16Array(tri),e:E2,R,den:e.reduce((q,_,i)=>i%13||e[i+12]<.5?q:q+Math.hypot(e[i+3]-e[i],e[i+4]-e[i+1],e[i+5]-e[i+2]),0)/(4*R*R)*slim}}

/* The hour of the day as light. At each hour: the colour of what the sun or moon reaches, and of what it doesn't. Dusk comes on from one side, so an hour is three hours: left, middle, right */
const RISE=6.4,SET=19.3,SKY=[[0,38,41,50,24,26,33],[5.2,34,37,46,26,29,37],[6,98,101,114,90,93,106],[6.7,208,199,194,174,171,180],[8,250,246,239,212,212,219],[10,250,250,249,222,223,226],[15,250,250,249,222,223,226],[17.4,251,245,234,208,205,209],[18.8,247,221,193,176,161,169],[19.3,208,171,153,156,139,148],[19.9,106,100,114,98,93,107],[20.8,44,46,57,31,33,42],[24,38,41,50,24,26,33]]
const BLUE=[[0,84,100,136,50,62,92],[5.2,84,98,132,52,62,90],[6,122,128,150,98,102,124]],INKSKY=[...BLUE,...SKY.filter(r=>r[0]>6.1&&r[0]<19.5),[19.9,130,128,150,104,102,124],[20.8,88,102,138,54,64,94],[24,84,100,136,50,62,92]]
const ROOMSKY=[[0,42,46,58,20,22,30],[5.2,42,46,58,20,22,30],[6.4,112,112,120,60,60,66],[7.4,186,178,168,80,76,75],[9,197,191,181,88,84,80],[16,197,191,181,88,84,80],[18.6,204,170,138,78,66,66],[19.6,112,102,104,50,48,54],[20.8,42,46,58,20,22,30],[24,42,46,58,20,22,30]]
const SKIES={day:INKSKY,ink:INKSKY,room:ROOMSKY,color:INKSKY}
const tone=(h,look)=>{const SKY_=SKIES[look??Kit.look]??SKY;h=((h%24)+24)%24;let i=0;while(SKY_[i+1][0]<h)i++;const a=SKY_[i],b=SKY_[i+1],t=(h-a[0])/(b[0]-a[0]);return a.slice(1).map((v,j)=>(v+(b[j+1]-v)*t)/255)}
const sunAt=h=>{h=((h%24)+24)%24;const day=h>=RISE&&h<SET,n=24-SET+RISE,a=day?(h-RISE)/(SET-RISE):((h-SET+24)%24)/n,q=a*Math.PI,v=[(a<.5?.78:.66)*Math.cos(q),-1,.3+.45*Math.sin(q)],l=Math.hypot(...v);return v.map(x=>x/l)}
const SPREAD=.45,luma=c=>c[0]*.3+c[1]*.59+c[2]*.11,FLIPS=.45      // below this the lines turn from black to pale
const TONE=`uniform vec3 uL[3];uniform vec3 uD[3];uniform vec2 uR;uniform mat3 uA;uniform highp sampler2DShadow uZ;uniform float uTx;uniform vec3 uO;out vec4 o;
  float side(){return clamp(gl_FragCoord.x/uR.x*2.-1.+(gl_FragCoord.y/uR.y-.5)*.5,-1.,1.);}
  vec3 at3(vec3 c[3]){float t=side();return t<0.?mix(c[1],c[0],-t):mix(c[1],c[2],t);}
  float seen(vec3 r,float b){vec3 q=uA*(r-uO);q=vec3(q.xy*.5+.5,q.z*.5+.5-b);if(any(lessThan(q.xy,vec2(.001)))||any(greaterThan(q.xy,vec2(.999))))return 1.;${innerWidth<=820?'float s=0.;for(int i=0;i<4;i++)s+=texture(uZ,vec3(q.xy+(vec2(i&1,i>>1)*2.-1.)*.75*uTx,q.z));return s/4.;':'float s=0.;for(int i=-1;i<2;i++)for(int j=-1;j<2;j++)s+=texture(uZ,vec3(q.xy+vec2(i,j)*uTx,q.z));return s/9.;'}}`
/* lit shelves: each is a line of light behind the front lip that shines down and back, onto the wall and whatever stands below it, as far as the desk */
const LAMP=`uniform int uGn;uniform vec3 uGa[10];uniform vec3 uGb[10];uniform float uGm[10];uniform vec3 uGd;uniform vec3 uGu;uniform vec3 uGv;uniform vec2 uGk;
  float lamp(vec3 r,vec3 n,float l){float s=0.;for(int i=0;i<uGn;i++){vec3 a=uGa[i],e=uGb[i]-a,d=a+e*clamp(dot(r-a,e)/dot(e,e),0.,1.)-r;float L=length(d)+1e-3,m=L/uGk.x;d/=L;float f=dot(r-a,uGv)/uGk.x,k=uGm[i];f=k>1.5?abs(f)+10.:k>.5?-f:f;
    s+=(k>1.5?.8:smoothstep(-.05,.6,-dot(d,k>.5?uGu:uGd)))*(dot(n,n)>0.?clamp(dot(n,d)*1.5+.1,0.,1.):1.)/(1.+m*m/210000.)*smoothstep(-2.,10.,f)*(1.-smoothstep(uGk.y-20.,uGk.y+20.,f));}return (1.-exp(-s*2.3))*mix(1.,.3,smoothstep(.2,.85,l));}
  const vec3 WARM=vec3(1.,.93,.8);`
const HEAD='#version 300 es\nprecision highp float;',XF='uniform mat3 uM;uniform vec3 uT;uniform vec2 uS;vec3 at(vec3 p){return uM*p+uT;}'   // to css pixels right, down, away

const M_px=M=>Math.cbrt(Math.abs(M[0]*(M[4]*M[8]-M[5]*M[7])-M[3]*(M[1]*M[8]-M[2]*M[7])+M[6]*(M[1]*M[5]-M[2]*M[4])))
/* the looks, for a scale k (px per mm). w: line; from, to: the size in px between which a small detail fades in;
   rim, gap: the heavier line around shelves and rails, and how far in front of what is behind it (mm) an edge must be to get it; tint: how much a side is darker than a top */
const step_=(k,a,b,lo,hi)=>clamp(a+b*Math.log2(k/.13),lo,hi),LOOKS={
  fine:k=>({w:step_(k,.45,.2,.42,.9)}),
  outline:k=>({w:step_(k,.42,.14,.4,.75),rim:Math.min(step_(k,1.9,.7,1.6,3.6),step_(k,.95,1.75,.8,9)),gap:14}),
  color:k=>({w:step_(k,.45,.2,.42,.9),tint:.13,color:1,ink:1}),
  clay:k=>({w:0,tint:.2,bare:1}),        // no lines: only light and shade
  room:k=>({w:0,bare:1,real:1,color:1}),        // plaster, blasted steel, soft light
  ink:k=>({w:step_(k,.42,.14,.4,.75),rim:Math.min(step_(k,1.9,.7,1.6,3.6),step_(k,.95,1.75,.8,9)),gap:14,ink:1}),   // like outline, but the night is blue and the lines stay dark
  day:k=>({...LOOKS.ink(k),tint:.13,color:1,mix:1}),   // blue at night like ink, and the colors of color come in with the sun
  xray:k=>({w:step_(k,.4,.14,.36,.7),glass:.16})}   // see through: every edge, back ones too
/* how much color there is at an hour, for the look that mixes: none before sunrise, all of it two hours later */
const daylight=h=>{h=((h%24)+24)%24;return ease(clamp((h-6.1)/2.3))*(1-ease(clamp((h-17.8)/2)))}
/* quiet, real colors: what each thing is made of */
const hex=h=>[h>>16,h>>8&255,h&255].map(v=>v/255),INK={steel:0xe3e7ea},colors={},colorOf=(n,dark)=>colors[dark?1:0]??=hex(dark?0x3a3b3e:INK.steel)
const HOT=hex(0xf6b79c),CLAY=[hex(0xdfddd8),hex(0x8d8a86)]   // what the pointer is on; and clay, plain and dark
window.Wall=async function(canvas,opt={}){
  const gl=canvas.getContext('webgl2',{alpha:true,antialias:true,premultipliedAlpha:true,preserveDrawingBuffer:!!opt.keep});if(!gl)throw Error('no webgl2')
  let ready=false;canvas.addEventListener('webglcontextlost',e=>{if(!ready)e.preventDefault()})   // a browser that has just started may drop its first drawings: ask for this one back
  const D=await load();if(gl.isContextLost())await new Promise(ok=>canvas.addEventListener('webglcontextrestored',ok,{once:true}));
  const paint_=it=>{const c=it.col??D.shapes[it.m]?.col;return typeof c=='string'?hex(parseInt(c.slice(1),16)):c}
  /* what a part grows along when it comes and goes: a bar its length, a small thing every way */
  const long_=n=>{const o=D.shapes[n],d=o?[0,1,2].map(a=>o.hi[a]-o.lo[a]):[1,1,1],a=d.indexOf(Math.max(...d)),t=[...d].sort((p,q)=>q-p);return s=>t[0]>1.6*t[1]?[0,1,2].map(i=>i==a?s:1):[s,s,s]}
  const dpr=()=>opt.dpr??Math.min(api.cap,innerWidth<=820?3:2.5,devicePixelRatio||1)
  const prog=(v,f)=>{const p=gl.createProgram();for(const[t,s]of[[gl.VERTEX_SHADER,v],[gl.FRAGMENT_SHADER,f]]){const h=gl.createShader(t);gl.shaderSource(h,HEAD+s);gl.compileShader(h);if(!gl.getShaderParameter(h,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(h));gl.attachShader(p,h)}gl.linkProgram(p);const u={};for(let i=0,n=gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS);i<n;i++){const q=gl.getActiveUniform(p,i).name;u[q]=gl.getUniformLocation(p,q)}return{p,u}}
  const fill=prog(XF+'out vec3 vR;out vec3 vK;layout(location=0)in vec3 p;layout(location=1)in vec3 c;void main(){vec3 q=at(p);vR=q;vK=c;gl_Position=vec4(q.x*uS.x,-q.y*uS.y,q.z*1e-5,1.);}',TONE+LAMP+`in vec3 vR;in vec3 vK;uniform float uGs;uniform float uInk;uniform float uC;uniform float uC0;uniform float uMix;uniform float uUp;uniform float uB;uniform float uN;uniform vec3 uK;uniform vec3 uSun;void main(){
      vec3 n=normalize(cross(dFdx(vR),dFdy(vR)));if(n.z>0.)n=-n;float d=dot(n,uSun),s=smoothstep(.0,.16,d);if(s>0.)s*=seen(vR+n*uB,.0002);float l=dot(at3(uL),vec3(.3,.59,.11)),g=lamp(vR,n,l);vec3 c=mix(mix(at3(uD),at3(uL),s),WARM,g);{float q=uN*(n.y<-.2?0.:n.x>0.?1.:.45);c*=dot(c,vec3(.3,.59,.11))<.45?1.+q*3.:1.-q;}l=max(l,g);vec3 e=c;if(uC>1.5)c=c*uK*vK*mix(uInk>.5?1.2:1.9,1.,smoothstep(.12,.6,l));else if(uC>.5)c*=mix(.5,.36,smoothstep(.12,.6,l))*(uC<.9?vK.x*.62:1.);if(uMix<1.&&uC0>-.5){if(uC0>.5)e*=mix(.5,.36,smoothstep(.12,.6,l))*(uC0<.9?vK.x*.62:1.);c=mix(e,c,uMix);}c*=uUp;o=vec4(mix(c,mix(vec3(1.,.93,.78),vec3(1.),smoothstep(.2,.85,dot(at3(uL),vec3(.3,.59,.11)))),uGs),1.);}`)
  const line=prog(XF+`uniform vec3 uV;uniform vec4 uW;uniform vec3 uF;uniform vec2 uG;uniform float uD_;uniform float uX;out float vA;out vec3 vR;layout(location=0)in vec3 a;layout(location=1)in vec3 b;layout(location=2)in vec3 na;layout(location=3)in vec3 nb;layout(location=4)in float k;layout(location=5)in float f;
    void main(){bool fa=dot(uV,na)<-1e-5,fb=dot(uV,nb)<-1e-5;if(k<1.5&&((uX<.5&&!(fa||fb))||(k<.5&&fa==fb))){gl_Position=vec4(9.,9.,9.,1.);return;}
      bool rim=fa!=fb&&k<1.5;if(uG.x>0.&&!rim){gl_Position=vec4(9.,9.,9.,1.);return;}float w=uG.x>0.?uG.x:rim?uW.x:uW.y;vA=(uG.x>0.?1.:uD_)*(rim?1.:uW.z)*smoothstep(uF.y,uF.z,f*uF.x)*min(1.,w/uW.w);w=max(w,uW.w);if(vA<.02){gl_Position=vec4(9.,9.,9.,1.);return;}
      vec3 p=at(a),q=at(b);vec2 d=q.xy-p.xy;float l=length(d);d=l>1e-4?d/l:vec2(1.,0.);float t=float(gl_VertexID&1),s=float(gl_VertexID>>1)*2.-1.;vec3 r=mix(p,q,t);vR=r;
      r.xy+=(d*(t*2.-1.)*.4+vec2(-d.y,d.x)*s*.5)*w;r.z-=uG.x>0.?-uG.y:rim?clamp(uG.y*6.,.6,3.):clamp(uG.y*4.,.5,1.1);gl_Position=vec4(r.x*uS.x,-r.y*uS.y,r.z*1e-5,1.);}`,TONE+LAMP+`uniform float uInk;uniform float uC;uniform float uC0;uniform float uMix;uniform vec3 uK;in float vA;in vec3 vR;void main(){float l=dot(at3(uL),vec3(.3,.59,.11));l=max(l,lamp(vR,vec3(0.),l));float q=(uC>2.5||uC>.5&&uC<1.5)?1.:0.;if(uC0>-.5)q=mix(uC0>.5?1.:0.,q,uMix);o=vec4(mix(vec3(uInk>.5?.06:l<${FLIPS}?.93:.07),mix(at3(uL)*(uInk>.5?.62:2.6),at3(uL),smoothstep(.15,.6,l)),q)*vA,vA);}`)
  const back=prog('void main(){gl_Position=vec4(float(gl_VertexID&1)*4.-1.,float(gl_VertexID>>1)*4.-1.,.99,1.);}',TONE+LAMP+`uniform vec3 uGn_;uniform vec4 uP;uniform vec2 uQ;uniform float uK;uniform float uPaper;uniform vec4 uF;void main(){vec2 r=vec2(gl_FragCoord.x-uR.x*.5,uR.y*.5-gl_FragCoord.y)/uQ.x;vec3 q_=vec3(r,uP.w-dot(uP.xy,r));float s=seen(q_,.0006);if(uF.w>0.){float z=dot(uF.xy,r)+uF.z;if(z<0.&&z>-uF.w)s=1.;}o=uK>0.?vec4(0.,0.,0.,(1.-s)*uK):vec4(mix(mix(at3(uD),at3(uL),s),WARM,lamp(q_,uGn_,dot(at3(uL),vec3(.3,.59,.11))))*uPaper,1.);}`)   // the wall itself: paper, and the shadows on it
  /* the real room. Depth of what is in view (half size), corners darkened from it, then one shader for wall and things: a wide soft window, light from the room, blasted steel, a dark floor with a sheen, lamps after dark */
  const FULL='void main(){gl_Position=vec4(float(gl_VertexID&1)*4.-1.,float(gl_VertexID>>1)*4.-1.,.99,1.);}'
  let R_;const room=()=>R_??={
    deep:prog('invariant gl_Position;'+XF+'layout(location=0)in vec3 p;void main(){vec3 q=at(p);gl_Position=vec4(q.x*uS.x,-q.y*uS.y,q.z*1e-5,1.);}','void main(){}'),
    ao:prog(FULL,`uniform highp sampler2D uZ;uniform vec2 uR;uniform vec2 uW;uniform vec4 uP;uniform float uk;out vec4 o;
      vec3 P(vec2 g){vec2 r=(g/uR-.5)*vec2(uW.x,-uW.y);float d=texture(uZ,g/uR).r;return vec3(r,min((d*2.-1.)*1e5,uP.w-dot(uP.xy,r)));}
      void main(){vec2 g=gl_FragCoord.xy;vec3 p=P(g),a=P(g+vec2(1,0))-p,b=p-P(g-vec2(1,0)),c=P(g+vec2(0,1))-p,d=p-P(g-vec2(0,1));vec3 n=normalize(cross(abs(a.z)<abs(b.z)?a:b,abs(c.z)<abs(d.z)?c:d));if(n.z>0.)n=-n;
        float R=300.*uk,t=0.,e=fract(52.9829189*fract(dot(floor(mod(g,4.)),vec2(.0671,.00583)*97.)))*6.283,sc=uR.x/uW.x;const int N=${innerWidth<=820?12:20};
        for(int i=0;i<N;i++){float f=(float(i)+.5)/float(N),w=float(i)*2.39996+e;vec2 q=g+vec2(cos(w),sin(w))*f*R*sc;vec3 v=P(q)-p;float l=dot(v,v),h=max(0.,dot(v,n)-1.2*uk-.4)/sqrt(l+1.);t+=h*(1.-smoothstep(R*.6,R*1.5,sqrt(l)))*(1.15-f*.5);}
        o=vec4(clamp(1.-t/float(N)*1.75,0.,1.));}`),
    soft:prog(FULL,`uniform sampler2D uT_;uniform highp sampler2D uZ;out vec4 o;void main(){ivec2 g=ivec2(gl_FragCoord.xy),m=textureSize(uZ,0)-1;float z=texelFetch(uZ,g,0).r,a=0.,w=0.;for(int i=-2;i<2;i++)for(int j=-2;j<2;j++){ivec2 q=clamp(g+ivec2(i,j),ivec2(0),m);float k=abs(texelFetch(uZ,q,0).r-z)<4e-5?1.:.02;a+=texelFetch(uT_,q,0).r*k;w+=k;}o=vec4(a/w);}`)}
  const REAL=`uniform vec3 uL[3];uniform vec3 uD[3];uniform vec2 uR;uniform mat3 uA;uniform highp sampler2DShadow uZ;uniform highp sampler2D uZr;uniform sampler2D uAo;uniform highp sampler2D uDz;uniform bool uWall;uniform vec3 uO;uniform vec3 uSun;uniform vec3 uLx;uniform vec3 uLy;uniform vec4 uPn;uniform mat3 uIW;uniform vec4 uPt[3];uniform float uk;out vec4 o;
    float side(){return clamp(gl_FragCoord.x/uR.x*2.-1.+(gl_FragCoord.y/uR.y-.5)*.5,-1.,1.);}vec3 at3(vec3 c[3]){float t=side();return t<0.?mix(c[1],c[0],-t):mix(c[1],c[2],t);}
    vec3 lin(vec3 c){return c*c*(c*.305+.695);}
    uniform vec2 uSh;vec2 cell(){return mod(floor(gl_FragCoord.xy+uSh),4096.);}   // the grain moves with the drawing, so scrolling doesn't make it crawl
    float h1(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
    /* shadow that is sharp where a thing touches and soft further off. uPn: px to texture across and down, depth per px, how wide the window is */
    float sun(vec3 r,vec3 n){float c=dot(n,uSun);if(c<=.0)return 0.;vec3 q=uA*(r+n*1.6*uk-uO);q=q*.5+.5;if(any(lessThan(q.xy,vec2(.001)))||any(greaterThan(q.xy,vec2(.999))))return 1.;
      vec2 m=-vec2(dot(n,uLx),dot(n,uLy))/max(c,.18)*uPn.z;float w=75.*uk,s=0.,b=0.;const int N=${innerWidth<=820?10:16},M=${innerWidth<=820?16:32};float e=h1(cell())*.9;
      for(int i=0;i<N;i++){float f=sqrt((float(i)+.5)/float(N)),t=float(i)*2.39996+e;vec2 d=vec2(cos(t),sin(t))*f*w;float z=texture(uZr,q.xy+d*uPn.xy).r,g=q.z-dot(m,d)-z-1.5*uk*uPn.z;if(g>0.){s+=g;b++;}}
      if(b<.5)return 1.;float R=clamp(s/b/uPn.z*uPn.w,.8,w);s=0.;for(int i=0;i<M;i++){float f=sqrt((float(i)+.5)/float(M)),t=float(i)*2.39996+e;vec2 d=vec2(cos(t),sin(t))*f*R;s+=texture(uZ,vec3(q.xy+d*uPn.xy,q.z-dot(m,d)-(.8*uk+R*.02)*uPn.z));}return s/float(M);}
    const vec3 WARM=vec3(1.,.66,.36);
    /* the darkened corners were worked out at half size: take them only from points on the same surface, or edges get dark specks */
    float corner(float z){vec2 g=gl_FragCoord.xy/uR*vec2(textureSize(uAo,0))-.5;ivec2 i=ivec2(floor(g)),m=textureSize(uAo,0)-1;vec2 f=fract(g);float a=.0008,w=.001,top=0.;for(int n=0;n<4;n++){ivec2 q=ivec2(n&1,n>>1),t=clamp(i+q,ivec2(0),m);float y=(texelFetch(uDz,t,0).r*2.-1.)*1e5;if(y>9e4)y=uWall?z:1e6;float b=(q.x>0?f.x:1.-f.x)*(q.y>0?f.y:1.-f.y)+.02;b/=1.+pow(abs(y-z)/(12.*uk+1.),4.);float c=texelFetch(uAo,t,0).r;a+=c*b;w+=b;if(b>.015)top=max(top,c);}return uWall?a/w:mix(a/w,max(top,a/w),.7);}
    vec3 shade(vec3 r,vec3 n,vec3 c,float mat){vec3 N=uIW*n,E=uIW*vec3(0.,0.,-1.);float a=corner(r.z),s=sun(r,n),d=max(dot(n,uSun),0.);
      float x=dot(vec2(r.x,r.y)/uR.y*2.,normalize(uSun.xy)),fall=1.+.3*clamp(x,-1.5,1.5);   // nearer the window is brighter
      vec3 L=lin(at3(uL))*1.32*fall,D=lin(at3(uD))*mix(1.,fall,.5);
      float up=.62+.26*N.z-.22*N.y+.1*N.x*sign(uSun.x);a=mix(a,a*a,.45);
      vec3 li=L*s*d*1.12+D*a*up*1.15;
      c=mix(vec3(dot(c,vec3(.3,.59,.11))),c,.84);vec3 g=vec3(0.);for(int i=0;i<3;i++)if(uPt[i].w>0.){vec3 v=uPt[i].xyz-r;float l2=dot(v,v),h=clamp(dot(n,v/sqrt(l2))*.8+.2,0.,1.);g+=WARM*uPt[i].w*h/(1.+l2/(uk*uk*70000.))*mix(.35,1.,a);}
      float q=lamp(r,n,0.);g+=WARM*q*1.05*mix(.45,1.,a)*(1.-smoothstep(.05,.5,dot(at3(uL),vec3(.3,.59,.11))));li+=g;
      if(mat>1.5&&mat<2.5&&N.z>.5){vec3 w=uIW*(r-uOw)/uk;float f=abs(fract(-w.y/457.2+.5)-.5)*457.2*uk*abs((uIW*vec3(0.,1.,0.)).y),i=floor(-w.y/457.2);c*=(.75+.5*h1(vec2(i,3.)))*mix(.25,1.,smoothstep(.35,1.1,f*1.6))*(.94+.12*h1(vec2(floor(w.x/260.),i*9.+floor(w.y/14.))));}vec3 k=lin(c)*li;
      if(mat>.5&&mat<1.5){vec3 F=reflect(-E,N);vec3 W=uIW*uSun;float e=pow(max(dot(F,normalize(W+vec3(0.,-.25,.1))),0.),5.),t=.5+.5*F.z;
        float band=.5+.5*sin(dot(uIW*r,vec3(.0021,0.,.0034))/uk+1.);
        k=lin(c)*(li*.5+(L*(e*1.5*mix(.25,1.,s)+.34*t*band)+D*.7*t)*a*.8+g*.5);}
      if(mat>1.5&&mat<2.5&&N.z>.5){float f=.03+.13*smoothstep(-2200.*uk,0.,(uIW*(r-uOw)).y);k+=mix(D,L,.55)*f*a*mix(.55,1.,s)+g*.12;}
      return k;}
    vec3 film(vec3 c){c*=1.;c=(c*(2.2*c+.1))/(c*(2.*c+.72)+.13);return pow(clamp(c,0.,1.),vec3(1./2.2));}
    vec3 done(vec3 c){c=film(c);return c+(h1(cell())-.5)*.022;}`
  let RF,RB;const rf=()=>RF??=prog('invariant gl_Position;'+XF+'out vec3 vR;out vec3 vK;layout(location=0)in vec3 p;layout(location=1)in vec3 c;void main(){vec3 q=at(p);vR=q;vK=c;gl_Position=vec4(q.x*uS.x,-q.y*uS.y,q.z*1e-5,1.);}','uniform vec3 uOw;'+LAMP.replace(/const vec3 WARM.*/,'')+REAL+'in vec3 vR;in vec3 vK;uniform vec3 uK;uniform float uMat;uniform float uGs;void main(){vec3 n=normalize(cross(dFdx(vR),dFdy(vR)));if(n.z>0.)n=-n;o=vec4(mix(done(shade(vR,n,uK*vK,uMat)),vec3(1.,.93,.8),uGs),1.);}')
  const rb=()=>RB??=prog(FULL,'uniform vec3 uOw;'+LAMP.replace(/const vec3 WARM.*/,'')+REAL+`uniform vec3 uGn_;uniform vec4 uP;uniform vec2 uQ;uniform vec4 uF;void main(){vec2 r=vec2(gl_FragCoord.x-uR.x*.5,uR.y*.5-gl_FragCoord.y)/uQ.x;vec3 q=vec3(r,uP.w-dot(uP.xy,r));if(uF.w>0.&&dot(uF.xy,r)+uF.z<0.){o=vec4(at3(uL),1.);return;}
    vec3 w=uIW*(q-uOw)/uk;float t=h1(floor(w.xz*.5))*.0;o=vec4(done(shade(q,uGn_,vec3(.93,.915,.89)+t,0.)),1.);}`)
  const cmpOff=gl.createSampler();gl.samplerParameteri(cmpOff,gl.TEXTURE_COMPARE_MODE,gl.NONE);for(const p of[gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.samplerParameteri(cmpOff,p,gl.NEAREST);for(const p of[gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.samplerParameteri(cmpOff,p,gl.CLAMP_TO_EDGE)
  let HF;const half=(w,h)=>{if(HF?.w==w&&HF.h==h)return HF;if(HF){for(const q of HF.t)gl.deleteTexture(q);for(const q of HF.f)gl.deleteFramebuffer(q)}const tx=(a,b,c,f)=>{const t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);gl.texImage2D(gl.TEXTURE_2D,0,a,w,h,0,b,c,null);for(const[p,v]of[[gl.TEXTURE_MIN_FILTER,f],[gl.TEXTURE_MAG_FILTER,f],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]])gl.texParameteri(gl.TEXTURE_2D,p,v);return t}
    const z=tx(gl.DEPTH_COMPONENT24,gl.DEPTH_COMPONENT,gl.UNSIGNED_INT,gl.NEAREST),a=tx(gl.R8,gl.RED,gl.UNSIGNED_BYTE,gl.LINEAR),b=tx(gl.R8,gl.RED,gl.UNSIGNED_BYTE,gl.LINEAR),fb=(at,t)=>{const f=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,f);gl.framebufferTexture2D(gl.FRAMEBUFFER,at,gl.TEXTURE_2D,t,0);if(at==gl.DEPTH_ATTACHMENT){gl.drawBuffers([gl.NONE]);gl.readBuffer(gl.NONE)}return f}
    HF={w,h,t:[z,a,b],f:[fb(gl.DEPTH_ATTACHMENT,z),fb(gl.COLOR_ATTACHMENT0,a),fb(gl.COLOR_ATTACHMENT0,b)]};return HF}
  const veil=prog('void main(){gl_Position=vec4(float(gl_VertexID&1)*4.-1.,float(gl_VertexID>>1)*4.-1.,0.,1.);}',TONE+`uniform vec4 uP;void main(){float y=gl_FragCoord.y,a=max(1.-smoothstep(uP.x,uP.y,uR.y-y),1.-smoothstep(uP.w,uP.z,y));if(a<=0.)discard;o=vec4(at3(uL)*a,a);}`)   // paper over the top and the bottom, so the drawing fades out under the buttons
  const cast=prog('uniform mat3 uM;uniform vec3 uT;uniform mat3 uA;layout(location=0)in vec3 p;void main(){gl_Position=vec4(uA*(uM*p+uT),1.);}','void main(){}')
  const SMALL=innerWidth<=820,ZN=opt.map??(SMALL?1280:2048),zt=gl.createTexture(),zf=gl.createFramebuffer();gl.bindTexture(gl.TEXTURE_2D,zt);gl.texImage2D(gl.TEXTURE_2D,0,gl.DEPTH_COMPONENT24,ZN,ZN,0,gl.DEPTH_COMPONENT,gl.UNSIGNED_INT,null)
  for(const[p,v]of[[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE],[gl.TEXTURE_COMPARE_MODE,gl.COMPARE_REF_TO_TEXTURE],[gl.TEXTURE_COMPARE_FUNC,gl.LEQUAL]])gl.texParameteri(gl.TEXTURE_2D,p,v)
  gl.bindFramebuffer(gl.FRAMEBUFFER,zf);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.TEXTURE_2D,zt,0);gl.drawBuffers([gl.NONE]);gl.readBuffer(gl.NONE);gl.bindFramebuffer(gl.FRAMEBUFFER,null)
  const G={};function mesh(n){if(G[n])return G[n];const J=D.shapes[n].join,o=J?joined(D.shapes[n]):unpack(D.shapes[n]),m={big:J?1:0,R:o.R,den:o.den,nt:o.tri.length,ne:o.e.length/14,f:Float32Array.from({length:o.e.length/14},(_,i)=>o.e[i*14+13]),a:gl.createVertexArray(),b:gl.createVertexArray()};const buf=(t,d)=>{gl.bindBuffer(t,gl.createBuffer());gl.bufferData(t,d,gl.STATIC_DRAW)}
    gl.bindVertexArray(m.a);buf(gl.ARRAY_BUFFER,o.v);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,3,gl.FLOAT,false,0,0);if(o.c){buf(gl.ARRAY_BUFFER,o.c);gl.enableVertexAttribArray(1);gl.vertexAttribPointer(1,3,gl.UNSIGNED_BYTE,true,0,0)}buf(gl.ELEMENT_ARRAY_BUFFER,o.tri)
    gl.bindVertexArray(m.b);buf(gl.ARRAY_BUFFER,o.e);[3,3,3,3,1,1].reduce((q,s,i)=>{gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,s,gl.FLOAT,false,56,q);gl.vertexAttribDivisor(i,1);return q+s*4},0);  
    gl.bindVertexArray(null);return G[n]=m}
  const WOOD=/^(hero_w.*|wood_.*)$/,idle=[]

  /* the whole wall, from hero.json: about 3,000 pieces, melted into a few meshes for each bay so it can be drawn in one go. Kinds: s steel, w wood, t things, d dark things, i dark ink on a flat picture, c its colors, u uprights, o their slots */
  async function hero(){const q=await(await heroFile).json(),col=q.cols.map(c=>hex(parseInt(c.slice(1),16))),src=q.shapes.map(o=>{const s=typeof o=='string'?D.shapes[o]:o,u=unpack(s);u.c=s;return u}),bays=q.bays,B=new Map,items=[]
    const bay=x=>{let i=0;while(i<bays.length-1&&x>bays[i][1])i++;return i},bucket=(b,k,t)=>{const n=`hero_${k}${b}${t?'o'+t.id:''}`;let o=B.get(n);if(!o)B.set(n,o={n,b,k,own:t,x:t?t.at[0]:b<0?0:(bays[b][0]+bays[b][1])/2,y:t?t.at[1]:0,z:t?t.at[2]:0,v:[],t:[],e:[],c:[],den:0,ds:0});return o}
    const EDGE=(o,p,a,b,na,nb,k,f)=>o.e.push(p[0]+a[0]-o.x,p[1]+a[1],p[2]+a[2],p[0]+b[0]-o.x,p[1]+b[1],p[2]+b[2],...na,...nb,k,f)
    const add=(o,u,p,c,fine)=>{const top=fine?4.5*Math.min(...[0,1,2].map(a=>u.c.hi[a]-u.c.lo[a])):1e9;const at=o.v.length/3,ax=p[0]-o.x;for(let i=0;i<u.v.length;i+=3){o.v.push(u.v[i]+ax,u.v[i+1]+p[1]-o.y,u.v[i+2]+p[2]-o.z);o.c.push(...c)}for(const i of u.tri)o.t.push(i+at);if(o.k!='i'&&o.k!='c')for(let i=0;i<u.e.length;i+=14)for(let j=0;j<14;j++)o.e.push(j==13?Math.min(top,u.e[i+13]):u.e[i+j]+(j==0||j==3?ax:j==1||j==4?p[1]-o.y:j==2||j==5?p[2]-o.z:0));o.den+=u.den*u.e.length;o.ds+=u.e.length}
    /* the loose things: each has its own meshes, standing on the middle of its foot */
    const T_=q.objs.map((key,id)=>({id,key,lo:[1e9,1e9,1e9],hi:[-1e9,-1e9,-1e9]}));for(const[i,x,y,z,,,t]of q.place)if(t>=0){const o=T_[t],p=[x,y,z];for(let a=0;a<3;a++){o.lo[a]=Math.min(o.lo[a],p[a]+src[i].c.lo[a]);o.hi[a]=Math.max(o.hi[a],p[a]+src[i].c.hi[a])}}
    for(const o of T_){o.at=[(o.lo[0]+o.hi[0])/2,(o.lo[1]+o.hi[1])/2,o.lo[2]];o.bay=bay(o.at[0])}
    for(const[i,x,y,z,c,k,t]of q.place){const u=src[i],mx=x+(u.c.lo[0]+u.c.hi[0])/2;if(t>=0){add(bucket(T_[t].bay,'swtdic'[k%6],T_[t]),u,[x,y,z],col[c],k>5);continue}add(bucket(y+u.c.hi[1]<-420||z+u.c.lo[2]<20?-1:bay(mx),u.c.hi[0]-u.c.lo[0]>1500&&u.c.hi[2]-u.c.lo[2]<30&&z<30&&k%6==2?'r':'swtdic'[k%6]),u,[x,y,z],col[c],k>5)}
    /* a thing made of moving parts is drawn as one piece while it rests, so it costs little */
    const root=new Map;for(const o of T_){const[k,p]=o.key.split('~'),r=p&&T_.find(q=>q.key==k);if(r){const t=root.get(r)??{id:'r'+r.id,of:r.id,at:r.at};root.set(r,t);root.set(o,t)}}
    for(const[i,x,y,z,c,k,t]of q.place)if(t>=0&&root.has(T_[t]))add(bucket(T_[t].bay,'swtdic'[k%6],root.get(T_[t])),src[i],[x,y,z],col[c],k>5)
    /* a box given by three edges and a corner: books, and the plain bars of the uprights */
    const F=[[0,1],[0,-1],[1,1],[1,-1],[2,1],[2,-1]],norm=v=>{const l=Math.hypot(...v)||1;return v.map(x=>x/l)}
    const box=(o,A,p,c,bands,size)=>{const at=o.v.length/3,N=A.map(norm),P_=(i,j,l)=>[0,1,2].map(a=>A[0][a]*i+A[1][a]*j+A[2][a]*l);for(let q=0;q<8;q++){const v=P_(q>>2&1,q>>1&1,q&1);o.v.push(v[0]+p[0]-o.x,v[1]+p[1],v[2]+p[2]);o.c.push(...c)}for(const i of[0,1,3,0,3,2,4,6,7,4,7,5,0,4,5,0,5,1,2,3,7,2,7,6,0,2,6,0,6,4,1,5,7,1,7,3])o.t.push(at+i)
      const L=A.map(v=>Math.hypot(...v)),f=size??Math.min(4.5*Math.min(...L),Math.max(...L)),neg=v=>v.map(x=>-x);for(let a=0;a<3;a++){const b=(a+1)%3,d=(a+2)%3;for(const i of[0,1])for(const j of[0,1]){const s=[0,0,0],e=[0,0,0];s[b]=e[b]=i;s[d]=e[d]=j;e[a]=1;EDGE(o,p,P_(...s),P_(...e),i?N[b]:neg(N[b]),j?N[d]:neg(N[d]),1,f)}}
      if(bands&&f>35){const l=L.indexOf(Math.max(...L)),r=[0,1,2].filter(a=>a!=l),fr=Math.abs(N[r[0]][1])>Math.abs(N[r[1]][1])?r[0]:r[1],w=r[0]+r[1]-fr,side=N[fr][1]<0?1:0,out=N[fr].map(x=>x*(side?.2:-.2));for(const h of bands){const s=[0,0,0],e=[0,0,0];s[l]=e[l]=h;s[fr]=e[fr]=side;e[w]=1;EDGE(o,p.map((v,a)=>v+out[a]),P_(...s),P_(...e),side?N[fr]:neg(N[fr]),[0,0,0],1.9,60)}}}
    const bound=([,,...m])=>{const lo=m.slice(9),hi=m.slice(9);for(let i=0;i<9;i++)m[i]<0?lo[i%3]+=m[i]:hi[i%3]+=m[i];return{lo,hi}},onBook=(n,to)=>{const[c,d,...m]=q.books[n],A=[m.slice(0,3),m.slice(3,6),m.slice(6,9)],p=m.slice(9),mid=[0,1,2].map(a=>p[a]+(A[0][a]+A[1][a]+A[2][a])/2);box(to??bucket(mid[1]<-420?-1:bay(mid[0]),d?'d':'t'),to?A:A,to?[p[0],p[1]-to.y,p[2]-to.z]:p,col[c],[[.12,.86],[.14],[.8,.84],0,[.3,.72]][n*7%5])};q.books.forEach((_,n)=>onBook(n))
    /* one book on its own, to pull out of its row */
    const book=n=>{const{lo,hi}=bound(q.books[n]),t={id:'b'+n,at:[(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]]};B.clear();const o=bucket(bay(t.at[0]),q.books[n][1]?'d':'t',t);onBook(n,o);return seal(o)}
    /* black planks, 18 in wide, laid along the wall (after a floor by John Pawson) */
    {const o=bucket(-1,'f'),[x0,x1,y]=q.floor,W_=457.2;let r=7;const rnd=()=>(r=r*16807%2147483647)/2147483647,up_=[0,0,1],no=[0,0,0];box(o,[[x1-x0,0,0],[0,-y,0],[0,0,18]],[x0,y,-19],[1,1,1])
      for(let b=0,n=0;b>y;b-=W_,n++){const f=Math.max(y,b-W_);if(n)EDGE(o,[0,0,.5],[x0,b,0],[x1,b,0],up_,no,1.9,60);for(let x=x0-rnd()*4200;x<x1;){const e=x+3800+rnd()*2200,a=Math.max(x,x0),c=Math.min(e,x1),t=.9+rnd()*.28,at=o.v.length/3;if(c>a){for(const[X,Y]of[[a,b],[c,b],[c,f],[a,f]]){o.v.push(X-o.x,Y,0);o.c.push(t/1.2,t/1.2,t/1.2)}o.t.push(at,at+1,at+2,at,at+2,at+3);if(c<x1)EDGE(o,[0,0,.5],[c,b,0],[c,f,0],up_,no,1.9,60)}x=e}}}
    const seal=o=>{const M=o.e.length/14,E=new Float32Array(o.e),ord=Array.from({length:M},(_,i)=>i).sort((a,b)=>E[b*14+13]-E[a*14+13]),E2=new Float32Array(M*14);ord.forEach((i,n)=>E2.set(E.subarray(i*14,i*14+14),n*14));let R=0;for(let i=0;i<o.v.length;i+=3)R=Math.max(R,Math.hypot(o.v[i],o.v[i+1],o.v[i+2]))
      const m={R,den:o.ds?o.den/o.ds:.02,nt:o.t.length,ne:M,f:Float32Array.from({length:M},(_,i)=>E2[i*14+13]),a:gl.createVertexArray(),b:gl.createVertexArray(),big:1},buf=(t,d)=>{gl.bindBuffer(t,gl.createBuffer());gl.bufferData(t,d,gl.STATIC_DRAW)}
      gl.bindVertexArray(m.a);buf(gl.ARRAY_BUFFER,new Float32Array(o.v));gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,3,gl.FLOAT,false,0,0);if(o.k!='w'){buf(gl.ARRAY_BUFFER,Uint8Array.from(o.c,x=>x*255));gl.enableVertexAttribArray(1);gl.vertexAttribPointer(1,3,gl.UNSIGNED_BYTE,true,0,0)}buf(gl.ELEMENT_ARRAY_BUFFER,new Uint32Array(o.t))
      gl.bindVertexArray(m.b);if(M){buf(gl.ARRAY_BUFFER,E2);[3,3,3,3,1,1].reduce((q,s,i)=>{gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,s,gl.FLOAT,false,56,q);gl.vertexAttribDivisor(i,1);return q+s*4},0)}gl.bindVertexArray(null);G[o.n]=m
      return{m:o.n,p:[o.x,o.y,0],z0:o.z,o:o.own,pale:/[frix]/.test(o.k)&&o.b<0,k:o.k,bay:o.b,thing:/[tdicrl]/.test(o.k)?1:0,dark:/[dio]/.test(o.k)?1:o.k=='f'?2:0,only:o.k=='c'?'color':0,f:o.k=='u'?[0,0,1]:/[swf]/.test(o.k)?[1,0,0]:[0,1,0]}};for(const o of B.values())items.push(seal(o))
    /* the parts of the system in it, to point at. Their shapes are kept as hs0, hs1 and so on */
    const sys=q.sys.map(([slug,w,bits,name,line])=>{const lo=[1e9,1e9,1e9],hi=[-1e9,-1e9,-1e9],B=bits.map(([i,x,y,z])=>{D.shapes['hs'+i]=src[i].c;const u=src[i].c;for(let a=0;a<3;a++){lo[a]=Math.min(lo[a],u.lo[a]+[x,y,z][a]);hi[a]=Math.max(hi[a],u.hi[a]+[x,y,z][a])}return{m:'hs'+i,p:[x,y,z]}});return{slug,name,line,w,bits:B,at:B[0].p,lo,hi}})
    /* lamps that give light after dark: where the bulb is, from the foot of the lamp, and how strong */
    {const i=items.find(i=>i.o?.key.startsWith('tasklamp'));if(i)i.bulb=[105,-30,330,.9]}
    {const i=items.find(i=>i.k=='s');if(i&&q.lamps)i.glow=q.lamps.map(l=>l.map(v=>v.map((x,a)=>x-i.p[a]-(a==2?i.z0??0:0))))}
    return{items,things:T_,...q,sys,shapes:0,place:0,books:q.books.map(bound),book}}
  gl.vertexAttrib3f(1,1,1,1)
  const api={D,cap:9,mesh,shape:n=>unpack(D.shapes[n]),hero:()=>hero(),
    /* items: {m, p, R, dark, size, sc, g}. cam: {c: the point in the middle, k: css pixels per mm, yaw, pitch}. hour: 0 to 24 */
    draw(items,cam,hour=12,size){const d=LOOKS[cam.look??Kit.look]==LOOKS.room&&!opt.dpr?Math.min(dpr(),SMALL?1.75:2):dpr(),W=size?.[0]??canvas.clientWidth,H=size?.[1]??canvas.clientHeight,w=Math.round(W*d),h=Math.round(H*d);if(!w||!h)return;if(canvas.width!=w||canvas.height!=h){canvas.width=w;canvas.height=h}
      const V=view(cam.yaw??ISO[0],cam.pitch??ISO[1]),k=cam.k,o=app(V,cam.c),lw=cam.lw??clamp(.62+.33*Math.log2(k/.1),.7,1.5),flat=cam.flat??0,T=[-SPREAD,0,SPREAD].map(q=>tone(hour+q*(1-flat),cam.look??Kit.look)),uL=T.flatMap(t=>t.slice(0,3)),uD=T.flatMap(t=>t.slice(3))
      // the light's own view of the piece of wall on screen
      const S=sunAt(hour),l=Math.hypot(S[0],S[1]),X=[-S[1]/l,S[0]/l,0],Vs=app(V,S),Vx=app(V,X),Vy=app(V,[-S[0]*S[2]/l,-S[1]*S[2]/l,l]),zw=r=>(-cam.c[1]*k-V[1]*r[0]-V[4]*r[1])/V[7]
      let bx=[1e9,-1e9],by=[1e9,-1e9];for(const x of[-W/2,W/2])for(const y of[-H/2,H/2]){const r=[x,y,zw([x,y])],p=r[0]*Vx[0]+r[1]*Vx[1]+r[2]*Vx[2],q=r[0]*Vy[0]+r[1]*Vy[1]+r[2]*Vy[2];bx=[Math.min(bx[0],p),Math.max(bx[1],p)];by=[Math.min(by[0],q),Math.max(by[1],q)]}
      const m_=(cam.deep??230)*k,cx=(bx[0]+bx[1])/2,cy=(by[0]+by[1])/2,ex=(bx[1]-bx[0])/2+m_,ey=(by[1]-by[0])/2+m_,ez=Math.max(ex,ey)*3+3000*k
      const A=[Vx[0]/ex,Vy[0]/ey,-Vs[0]/ez,Vx[1]/ex,Vy[1]/ey,-Vs[1]/ez,Vx[2]/ex,Vy[2]/ey,-Vs[2]/ez]
      // the middle of that view is folded into every position, so one matrix is enough
      const inv=[0,1,2].map(i=>cx*Vx[i]+cy*Vy[i]),sh=r=>[r[0]-inv[0],r[1]-inv[1],r[2]-inv[2]]
      const until=performance.now()+10;this.more=false;   /* pieces of the grid that are new get a few milliseconds a frame, so nothing stalls. The part being looked at (first) goes before them */
      const L=[],Z=[],Y0_=(LOOKS[cam.look??Kit.look]??LOOKS.fine)(k);for(const i of items){const s=i.size??1;if(s<=.01||i.hide||!G[i.m]&&(!has(i.m)||i.part!==undefined&&i.part!==this.first&&performance.now()>until&&(this.more=true))||i.only&&!(LOOKS[cam.look??Kit.look]??LOOKS.fine)(k)[i.only])continue;const g=i.g,m=mesh(i.m),sc=i.sc??1;let p=i.p,R=i.R;if(g){if(g.q){R=R?mul(g.q,R):g.q;p=app(g.q,p)}p=[p[0]+g.o[0],p[1]+g.o[1],p[2]+g.o[2]]}if(i.y)p=[p[0],p[1]-i.y,p[2]]
        const t=app(V,p).map((v,j)=>(v-o[j])*k),r=m.R*k*sc,on=Math.abs(t[0])-r<W/2&&Math.abs(t[1])-r<H/2,ts=sh(t),lit=Math.abs(ts[0]*Vx[0]+ts[1]*Vx[1]+ts[2]*Vx[2])-r<ex&&Math.abs(ts[0]*Vy[0]+ts[1]*Vy[1]+ts[2]*Vy[2])-r<ey;if(!on&&!lit||r<2&&!(s<1))continue
        let M=R?mul(V,R):V.slice(),v=[M[6],M[7],M[8]];if(s<1){const f=i.f?i.f.map(q=>q?s:1):long_(i.m)(s);M=M.map((x,j)=>x*f[j%3]);v=v.map((x,j)=>x/f[j])}
        const q=k*sc,e=[m,[M[0]*q,M[3]*q,M[6]*q,M[1]*q,M[4]*q,M[7]*q,M[2]*q,M[5]*q,M[8]*q],t,v,i.dark,ts,i];if(on)L.push(e);if(lit&&!i.pale&&!i.clear)Z.push(e)}if(!Y0_.glass&&!Y0_.real)L.sort((a,b)=>(a[6].clear?1:0)-(b[6].clear?1:0))   // see-through pieces last, over what is behind them
      gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);gl.disable(gl.CULL_FACE);gl.clearDepth(1);gl.depthMask(true)
      gl.bindFramebuffer(gl.FRAMEBUFFER,zf);gl.viewport(0,0,ZN,ZN);gl.clear(gl.DEPTH_BUFFER_BIT);gl.useProgram(cast.p);gl.uniformMatrix3fv(cast.u.uA,false,A);gl.enable(gl.POLYGON_OFFSET_FILL);gl.polygonOffset(1.5,2)
      for(const[m,M,t,v,q,ts]of Z){gl.uniformMatrix3fv(cast.u.uM,false,M);gl.uniform3fv(cast.u.uT,ts);{const b=m.box&&k<.5;gl.bindVertexArray(b?m.box:m.a);gl.drawElements(gl.TRIANGLES,b?36:m.nt,m.big?gl.UNSIGNED_INT:gl.UNSIGNED_SHORT,0)}}gl.disable(gl.POLYGON_OFFSET_FILL);gl.bindFramebuffer(gl.FRAMEBUFFER,null)
      gl.viewport(0,0,w,h);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,zt)
      const Y=(LOOKS[cam.look??Kit.look]??LOOKS.fine)(k),dl=Y.mix?daylight(hour):1,night=1-ease((luma(uL.slice(3,6))-.2)/.45);const lit=[];for(const i of items){const a=i.glow;if(!a||(i.size??1)<.9||i.hide)continue;for(const s of a)lit.push(s.slice(0,2).map(p=>{let q=i.R?app(i.R,p):p;q=[q[0]+i.p[0],q[1]+i.p[1],q[2]+i.p[2]];if(i.g){if(i.g.q)q=app(i.g.q,q);q=q.map((v,j)=>v+i.g.o[j])}return app(V,q).map((v,j)=>(v-o[j])*k)}).concat([s[2]??0]))}lit.length=Math.min(lit.length,10)
      const all=P=>{gl.useProgram(P.p);const u=P.u;if(u.uGn){gl.uniform1i(u.uGn,lit.length);if(lit.length){gl.uniform3fv(u['uGa[0]'],lit.flatMap(q=>q[0]));gl.uniform3fv(u['uGb[0]'],lit.flatMap(q=>q[1]));gl.uniform1fv(u['uGm[0]'],lit.map(q=>q[2]));gl.uniform3fv(u.uGd,app(V,[0,.6,-.8]));gl.uniform3fv(u.uGu,app(V,[0,.6,.8]));gl.uniform3fv(u.uGv,app(V,[0,0,-1]));gl.uniform2f(u.uGk,k,cam.drop??950);if(u.uGn_)gl.uniform3fv(u.uGn_,app(V,[0,-1,0]))}}gl.uniform3fv(u['uL[0]'],uL);if(u.uInk)gl.uniform1f(u.uInk,Y.ink?1:0);if(u.uMix)gl.uniform1f(u.uMix,dl);if(u.uPaper)gl.uniform1f(u.uPaper,paperAt(uL.slice(3,6),flat));if(u['uD[0]'])gl.uniform3fv(u['uD[0]'],uD);gl.uniform2f(u.uR,w,h);if(u.uA){gl.uniformMatrix3fv(u.uA,false,A);gl.uniform1i(u.uZ,0);gl.uniform1f(u.uTx,Math.max(1.1/ZN,2.2*k/Math.max(ex,ey)/2));gl.uniform3fv(u.uO,inv)}}
      if(Y.real&&!opt.clear){const F=half(w>>1,h>>1),R=room(),pl=[V[1]/V[7],V[4]/V[7],0,-cam.c[1]*k/V[7]],put=(P,M,t,m,it)=>{gl.uniformMatrix3fv(P.u.uM,false,M);gl.uniform3fv(P.u.uT,t);const b=m.box&&k<.3&&it.part===undefined;gl.bindVertexArray(b?m.box:m.a);gl.drawElements(gl.TRIANGLES,b?36:m.nt,m.big?gl.UNSIGNED_INT:gl.UNSIGNED_SHORT,0)}
        gl.viewport(0,0,F.w,F.h);gl.bindFramebuffer(gl.FRAMEBUFFER,F.f[0]);gl.clear(gl.DEPTH_BUFFER_BIT);gl.useProgram(R.deep.p);gl.uniform2f(R.deep.u.uS,2/W,2/H);for(const[m,M,t,,,,it]of L)put(R.deep,M,t,m,it)
        gl.disable(gl.DEPTH_TEST);gl.bindVertexArray(null);gl.bindFramebuffer(gl.FRAMEBUFFER,F.f[1]);gl.bindTexture(gl.TEXTURE_2D,F.t[0]);gl.useProgram(R.ao.p);gl.uniform1i(R.ao.u.uZ,0);gl.uniform2f(R.ao.u.uR,F.w,F.h);gl.uniform2f(R.ao.u.uW,W,H);gl.uniform4f(R.ao.u.uP,...pl);gl.uniform1f(R.ao.u.uk,k);gl.drawArrays(gl.TRIANGLES,0,3)
        gl.bindFramebuffer(gl.FRAMEBUFFER,F.f[2]);gl.useProgram(R.soft.p);gl.uniform1i(R.soft.u.uZ,0);gl.uniform1i(R.soft.u.uT_,1);gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,F.t[1]);gl.drawArrays(gl.TRIANGLES,0,3)
        gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,w,h);gl.enable(gl.DEPTH_TEST);gl.bindTexture(gl.TEXTURE_2D,F.t[2]);gl.activeTexture(gl.TEXTURE2);gl.bindTexture(gl.TEXTURE_2D,zt);gl.bindSampler(2,cmpOff);gl.activeTexture(gl.TEXTURE3);gl.bindTexture(gl.TEXTURE_2D,F.t[0]);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,zt)
        const pts=[];for(const i of items)if(i.bulb&&!i.hide&&(i.size??1)>.9&&pts.length<3){const g=i.g?.o??[0,0,0];pts.push([...app(V,[0,1,2].map(a=>i.p[a]+i.bulb[a]+g[a])).map((v,j)=>(v-o[j])*k),night*i.bulb[3]])}while(pts.length<3)pts.push([0,0,0,0])
        const set=P=>{all(P);const u=P.u;gl.uniform1i(u.uZr,2);gl.uniform1i(u.uAo,1);gl.uniform1i(u.uDz,3);gl.uniform1i(u.uWall,P==RB?1:0);gl.uniform3fv(u.uSun,Vs);gl.uniform3fv(u.uLx,Vx);gl.uniform3fv(u.uLy,Vy);gl.uniform4f(u.uPn,.5/ex,.5/ey,.5/ez,.3);gl.uniformMatrix3fv(u.uIW,false,V);gl.uniform4fv(u['uPt[0]'],pts.flat());gl.uniform1f(u.uk,k);gl.uniform2f(u.uSh,Math.round(o[0]*k*d),Math.round(-o[1]*k*d));gl.uniform3fv(u.uOw,[-o[0]*k,-o[1]*k,-o[2]*k])}
        gl.colorMask(false,false,false,false);gl.useProgram(R.deep.p);for(const[m,M,t,,,,it]of L)put(R.deep,M,t,m,it);gl.colorMask(true,true,true,true);gl.depthMask(false)
        const P=rf();set(P);gl.uniform2f(P.u.uS,2/W,2/H);for(const[m,M,t,v,dark,,it]of L){const h_=it.m.startsWith('hero_'),wood=WOOD.test(it.m),mat=h_?({s:1,u:1,f:2,w:3})[it.k]??0:it.pale?2:it.thing?0:wood?3:1,ink=Kit.hot?.has(it)?HOT:wood?(Kit.wood??[.2,.17,.15]):h_?(it.k=='o'?[.12,.12,.13]:it.o?.key?.startsWith('stump')?[.5,.4,.33]:it.k=='f'?[.25,.235,.225]:it.k=='u'||it.k=='s'?[.84,.835,.82]:[.97,.96,.94]):it.pale?[.25,.235,.225]:it.thing?(paint_(it)??colorOf(it.m,dark)):[.8,.81,.82];gl.uniform1f(P.u.uGs,it.k=='l'?night:it.lamp??0);gl.uniform3fv(P.u.uK,it.part===undefined?ink:ink.map(v=>v*(1.08+1.9*night)));gl.uniform1f(P.u.uMat,mat);put(P,M,t,m,it)}
        gl.bindVertexArray(null);const B=rb();set(B);gl.uniform4f(B.u.uP,...pl);gl.uniform2f(B.u.uQ,d,0);{const Y0=-cam.c[1],f=cam.floor;gl.uniform4f(B.u.uF,-V[3]/V[0]/V[5]/k,1/V[5]/k,cam.c[2]-(V[4]-V[3]*V[1]/V[0])*Y0/V[5]-(f??0),f===undefined?0:f-(cam.under??0))}gl.uniform3fv(B.u.uGn_,app(V,[0,-1,0]));gl.drawArrays(gl.TRIANGLES,0,3);gl.depthMask(true)
        gl.bindSampler(2,null);gl.bindVertexArray(null);if(cam.veil){all(veil);gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);gl.disable(gl.DEPTH_TEST);gl.uniform4f(veil.u.uP,...cam.veil.map(v=>v*d));gl.drawArrays(gl.TRIANGLES,0,3);gl.disable(gl.BLEND)}return}
      gl.depthMask(false);all(back);gl.uniform4f(back.u.uP,V[1]/V[7],V[4]/V[7],0,-cam.c[1]*k/V[7]);gl.uniform2f(back.u.uQ,d,0);{const Y0=-cam.c[1],f=cam.floor;gl.uniform4f(back.u.uF,-V[3]/V[0]/V[5]/k,1/V[5]/k,cam.c[2]-(V[4]-V[3]*V[1]/V[0])*Y0/V[5]-(f??0),f===undefined?0:f-(cam.under??0))}   /* under a floor the wall gets no shadow */
      gl.uniform1f(back.u.uK,opt.clear?(cam.shade??.3):0);gl.bindVertexArray(null);gl.drawArrays(gl.TRIANGLES,0,3);gl.depthMask(true)
      for(const[P,q]of[[fill,0],[line,1],...(Y.rim?[[line,2]]:[])]){if(q&&Y.bare)continue;all(P);if(Y.glass)gl.disable(gl.DEPTH_TEST);if(q)gl.uniform1f(P.u.uX,Y.glass?1:0);if(!q)gl.uniform1f(P.u.uN,(Y.tint??0)*dl);if(q)gl.uniform2f(P.u.uG,q==2?Y.rim:0,(q==2?Y.gap:1)*k);gl.uniform2f(P.u.uS,2/W,2/H);if(q){gl.uniform4f(P.u.uW,Y.w,Y.w,1,1/d);gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);gl.depthMask(false)}else{if(Y.glass){gl.enable(gl.BLEND);gl.blendFunc(gl.CONSTANT_ALPHA,gl.ONE_MINUS_CONSTANT_ALPHA)}gl.uniform3fv(P.u.uSun,Vs);gl.uniform1f(P.u.uB,Math.max(1.6*k,2.2*ex/ZN*2))}
        for(const[m,M,t,v,dark,,it]of L){if(q&&it.k=='l'&&night>.2)continue;const grid=it.part!==undefined;let w=Y.w,rim=Y.rim,gap=Y.gap*k;if(grid&&q){const r=m.R*M_px(M);w=clamp(.55*Math.sqrt(r/60),.5,.8);rim=clamp(1.2*Math.sqrt(r/60),1.1,2.6);gap=r*.1}   // a piece on its own is drawn for its own size, so small ones don't fill in
          if(q){gl.uniform2f(P.u.uG,q==2?rim:0,q==2?gap:k);gl.uniform4f(P.u.uW,w,w,1,1/d)}const wood=Kit.wood&&WOOD.test(it.m),ink=Kit.hot?.has(it)&&!q?HOT:wood?Kit.wood:Y.color?(it.m.startsWith('hero_')?(it.k=='o'?[.6,.62,.65]:it.k=='f'?[.15,.14,.135]:[1,1,1]):(paint_(it)??colorOf(it.m,dark))):Y.bare?(dark?CLAY[1]:CLAY[0]):null;if(Y.glass&&!q){const a=ink?.55:grid?.5:Y.glass;gl.blendColor(a,a,a,a)}if(!q&&it.clear&&!Y.glass){gl.enable(gl.BLEND);gl.blendFunc(gl.CONSTANT_ALPHA,gl.ONE_MINUS_CONSTANT_ALPHA);gl.blendColor(.3,.3,.3,.3);gl.depthMask(false)}gl.uniform3fv(P.u.uK,ink??[1,1,1]);gl.uniformMatrix3fv(P.u.uM,false,M);gl.uniform3fv(P.u.uT,t);if(!q){gl.uniform1f(P.u.uGs,it.k=='l'?night:it.lamp??0);gl.uniform1f(P.u.uUp,grid?(Y.bare?1.12:1)+.3*night:1)}gl.uniform1f(P.u.uC0,!Y.mix||wood||ink==HOT?-1:dark?dark>1&&!q?.75:1:0);gl.uniform1f(P.u.uC,ink?2+(luma(ink)<.34?1:0):dark&&!Y.glass?dark>1&&!q?.75:1:0);if(q){const px=M_px(M);const thick=m.den*w/px;gl.uniform1f(P.u.uD_,clamp(.3/thick,dark?0:.3,1)*(dark&&thick>.55?.35:1));gl.uniform3f(P.u.uF,px,3,9);gl.uniform3fv(P.u.uV,v);gl.bindVertexArray(m.b);{let a=0,b=m.ne;const f=(Y.glass?m.box?26:6:SMALL?4.5:3)/px;while(a<b){const c=a+b>>1;m.f[c]>f?a=c+1:b=c}if(a)gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,a)}}else{const b=m.box&&k<.3&&!grid;gl.bindVertexArray(b?m.box:m.a);gl.drawElements(gl.TRIANGLES,b?36:m.nt,m.big?gl.UNSIGNED_INT:gl.UNSIGNED_SHORT,0)}}}
      gl.bindVertexArray(null);if(cam.veil){all(veil);gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);gl.disable(gl.DEPTH_TEST);gl.uniform4f(veil.u.uP,...cam.veil.map(v=>v*d));gl.drawArrays(gl.TRIANGLES,0,3)}gl.disable(gl.BLEND);gl.depthMask(true)},
    warm(){for(let n;n=idle.pop();)if(!G[n]&&has(n)){mesh(n);return true}return false},
    /* what to make ready in quiet moments */
    queue(L){idle.splice(0,1e9,...L)},has}
  ready=true;return api}

/* ---------- putting walls together ---------- */
/* in Parts the paper is flat and a little darker than the parts, so each one stands off it in every look. flat: 0 on the wall, 1 in Parts */
const paperAt=(L,flat)=>1-flat*(luma(L)<FLIPS?.26:.17)
const Kit={shapes:SHAPES,pack,paperAt,daylight,RISE,SET,SPREAD,FLIPS,tone,luma,mul,P,ISO,view,app,ry,ease,lerp,clamp}
window.Kit=Kit;Kit.look='outline'
}

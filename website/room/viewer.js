// The room page's 3D view. Bundle it with three.js 0.170 (MIT) into site/room/room.js. See website/README.md.
import * as T from 'three';import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js';import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
const $=q=>document.querySelector(q),all=q=>[...document.querySelectorAll(q)],I=.0254,V=(x,y,z)=>new T.Vector3(x*I,z*I,-y*I),box=$('#view');
let r;try{r=new T.WebGLRenderer({antialias:true})}catch{$('#load').textContent='This browser could not start its 3D view. The list on this page has every size.'}
if(r){
r.setPixelRatio(Math.min(devicePixelRatio,2));r.shadowMap.enabled=true;r.shadowMap.type=T.PCFSoftShadowMap;r.toneMapping=T.NeutralToneMapping;box.append(r.domElement);
r.domElement.setAttribute('role','img');r.domElement.setAttribute('aria-label','A 3D model of the living room with the shelving wall, desk and hung pieces in place');
r.domElement.addEventListener('webglcontextrestored',()=>{if(!sessionStorage.again){sessionStorage.again=1;location.reload()}});
const s=new T.Scene();s.background=new T.Color('#e9e8e4');const cam=new T.PerspectiveCamera(50,1,.05,80),oc=new OrbitControls(cam,r.domElement);oc.addEventListener('change',()=>draw());
s.add(new T.HemisphereLight('#ffffff','#d8cfc4',3.4));const sun=new T.DirectionalLight('#fff1dc',2.2);sun.position.copy(V(-260,-330,420));sun.target.position.copy(V(120,-120,0));sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);Object.assign(sun.shadow.camera,{left:-6,right:6,top:6,bottom:-6,near:.5,far:30});sun.shadow.bias=-.0004;sun.shadow.normalBias=.02;s.add(sun,sun.target);
const labels=new T.Group(),G={};labels.visible=false;s.add(labels);
function label(a,b,txt,up=0){const l=new T.Line(new T.BufferGeometry().setFromPoints([a,b]),new T.LineBasicMaterial({color:'#121212',depthTest:false}));l.renderOrder=9;const c=document.createElement('canvas'),x=c.getContext('2d'),f='600 40px Inter,Arial,sans-serif';x.font=f;c.width=x.measureText(txt).width+36;c.height=64;x.font=f;x.fillStyle='#fafafa';x.beginPath();x.roundRect(0,0,c.width,64,32);x.fill();x.fillStyle='#121212';x.fillText(txt,18,46);const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;const p=new T.Sprite(new T.SpriteMaterial({map:t,depthTest:false,sizeAttenuation:false}));p.position.copy(a).lerp(b,.5);p.renderOrder=10;for(const o of [l,p]){o.userData.up=up;labels.add(o)}}
// up: 0 on the plan, 1 on the main wall, 2 at the windows
label(V(17.5,-20,30),V(224.5,-20,30),'Main wall 17 ft 3 in');label(V(222,-15,2),V(222,-46,2),'31 in to walk through');label(V(12,-44,30),V(12,-136,30),'92 in for the standing desk');label(V(26.5,-38,30),V(63.9,-38,30),'37 in');
label(V(160,-3,88),V(197,-3,88),'37 in',1);label(V(197,-3,88),V(222,-3,88),'25 in',1);label(V(228,-3,0),V(228,-3,79),'79 in',1);label(V(178.5,-8,0),V(178.5,-8,66.5),'Cradle 66.5 in up',1);
label(V(1,-58,0),V(1,-58,39.5),'Sill 39.5 in',2);label(V(1,-23,45),V(1,-43.7,45),'2/3 of the window',2);label(V(27,-42,0),V(27,-42,27.5),'27.5 in',2);
let base=36,view='all';const fit=()=>{const t=Math.tan(base*Math.PI/360);cam.aspect=box.clientWidth/box.clientHeight;cam.fov=Math.min(100,2*Math.atan(t*Math.max(1,(base>50?1.15:1.35)/cam.aspect))*180/Math.PI);cam.updateProjectionMatrix();const k=Math.tan(cam.fov*Math.PI/360)*Math.min(.075,44/box.clientHeight);for(const o of labels.children)if(o.isSprite)o.scale.set(k*o.material.map.image.width/64,k,1)};
const at={all:[[215,-420,330],[105,-95,25],36,0],plan:[[112,-122.5,560],[112,-122,0],36,0],tv:[[182,-128,62],[182,0,48],62,1],desk:[[104,-104,68],[10,-36,34],62,2]};
function go(n){view=n;const [p,t,f,u]=at[n];base=f;fit();cam.position.copy(V(...p));oc.target.copy(V(...t));const inside=n=='tv'||n=='desk';if(G.ceiling)G.ceiling.visible=inside;labels.children.forEach((o,i)=>o.visible=n=='all'?i<2:o.userData.up==u);oc.update();all('[data-v]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.v==n));draw()}
let due=false;function draw(){if(!due){due=true;requestAnimationFrame(()=>{due=false;r.render(s,cam)})}}
const size=()=>{r.setSize(box.clientWidth,box.clientHeight);fit();draw()};new ResizeObserver(size).observe(box);
Promise.all([new GLTFLoader().loadAsync('living-room.glb'),document.fonts.ready]).then(([g])=>{s.add(g.scene);for(const c of g.scene.children)G[c.name]=c;const E=[];g.scene.traverse(o=>{if(o.isMesh){o.geometry=o.geometry.toNonIndexed();o.geometry.computeVertexNormals();o.castShadow=!o.material.transparent;o.receiveShadow=true;if(!o.material.transparent)E.push(o)}});
for(const o of E)o.add(new T.LineSegments(new T.EdgesGeometry(o.geometry,28),new T.LineBasicMaterial({color:'#3a3733',transparent:true,opacity:.4})));
all('[data-g]').forEach(c=>{const set=()=>{(c.dataset.g=='sizes'?labels:G[c.dataset.g]).visible=c.checked;draw()};c.onchange=set;set()});all('[data-v]').forEach(b=>b.onclick=()=>go(b.dataset.v));
size();go(at[location.hash.slice(1)]?location.hash.slice(1):'all');$('#load').remove();window.ready=true;window.room={cam,labels,G}}).catch(e=>{$('#load').textContent='The model could not be loaded. Reload the page to try again.';console.error(e)});
}

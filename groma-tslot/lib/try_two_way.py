import sys,time; from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent)); import tslot as t
src=Path(sys.argv[1])/'parts'; t0=time.time()
g=t.load(src/'two-way-shelf/two-way-shelf-32-in.step')
for bay in (32,37):
    n=t.strip_hooks(g); print('clean x',t.clean_x(n,.17)); n=t.resize(n,bay-1.12); n=t.add_tabs(n,-5.0,0.5,(-4.25,-.25)); print(bay,t.check_native(n,bay,(-4.25,-.25)),round(time.time()-t0,1))
p,s,b=t.hook_strip(16); print('bolts',b)
ref=t.load(src/'double-upright-16-in/double-16-front.step'); print('groma front vol',t.volume(ref),'ours',t.volume(p))
print('groma metal in our slots (want ~0):',t.volume(ref.intersect(t.box(.34,.628,-.25,0,.25,.75))), 'solid between:',t.volume(ref.intersect(t.box(.35,.62,-.25,0,.8,1.2))))
c=t.post(16,-9,9,t.STRIP_FACE)
for dz in (0,.25,.5,.75):
    m=g.translate((0,0,dz*25.4)); print('dz',dz,'shelf vs plate',round(t.overlap(m,p.translate((16*25.4,0,0))),4),'spacer',round(t.overlap(m,s.translate((16*25.4,0,0))),4),'post',round(t.overlap(m,c),4))
print(round(time.time()-t0,1),'s')

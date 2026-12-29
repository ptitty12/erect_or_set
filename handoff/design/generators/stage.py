import json,random
P='/mnt/user-data/outputs/artifacts/2e1f299c-2ce7-4de0-a927-646c03b5103f/project/'
random.seed(11)
i=lambda v:0 if abs(v)<1e-9 else f"{round(v,3):g} in"
v3=lambda *a:[i(k) for k in a]
WALL="#cbc5b6"; BASE="#d9d4c7"
# world heights of the shelves' tops
t1,t2,t3=46,59,72; l1,l2,l3=8,24,42; D=29
props={}
def fx(**k): return dict(fixed=True,**k)
# ---- the room, from the photo
props["corner_column"]=fx(shapes=[{"box":v3(16.6,17.4,114),"at":v3(8.3,-8.7,57),"color":WALL}],material="plaster")
props["baseboards"]=fx(shapes=[{"box":v3(223,.5,4),"at":v3(128.5,-.25,2),"color":BASE},{"box":v3(.5,250,4),"at":v3(.25,-143,2),"color":BASE},{"box":v3(.5,17.9,4),"at":v3(16.85,-8.95,2),"color":BASE}],material="plaster")
def window(y0,y1,blind):
    w=y1-y0; y=(y0+y1)/2; z0,z1=11,104.3; s=[]
    def p(h0,h1,c,x=.12,ww=None,yy=None,**k): s.append(dict({"box":v3(.08,ww or w,h1-h0),"at":v3(x,yy if yy is not None else y,(h0+h1)/2),"color":c,"ghost":True},**k))
    p(z0,z1,"#eef4f7",finish="glow"); p(z0,56,"#cfd8cf",.2,finish="glow")
    p(z0,46,"#a9c78c",.26,finish="glow")
    r=random.Random(int(-y0))
    for k in range(4): p(40,52+r.random()*9,r.choice(["#b9bcbd","#c9c4bc","#a9adb0"]),.23,w/5.2,y0+w*(k+.6)/4.3,finish="glow")
    for k in range(5): s.append({"ball":v3(.3,9+3*r.random(),8+4*r.random()),"at":v3(.3,y0+w*(k+.5)/5,43+3*r.random()),"color":r.choice(["#8fb56d","#9fc27c","#7fa560"]),"ghost":True,"finish":"glow"})
    for a,b,c,d in ((z0,z1,y0+.7,1.4),(z0,z1,y1-.7,1.4)): s.append({"box":v3(1.2,d,b-a),"at":v3(.6,c,(a+b)/2),"color":"#f2f0ea"})
    for z in (z0+.8,70,z1-.8): s.append({"box":v3(1.2,w,1.6),"at":v3(.6,y,z),"color":"#f2f0ea"})
    n=int((z1-blind)/2.4)
    for k in range(n): s.append({"box":v3(.5,w-3,1.7),"at":v3(1.1,y,z1-2.6-k*2.4),"color":"#fbfaf6"})
    return fx(shapes=s,material="painted wood")
props["window_1"]=window(-131.5,-101.5,92); props["window_2"]=window(-92.5,-61.5,90); props["window_3"]=window(-53.3,-22.7,73)
props["fire_alarm"]=fx(shapes=[{"box":v3(4.3,1.8,5.8),"round":"0.4 in","at":v3(168,-.9,78),"color":"#f5f4ee"},{"cylinder":["2.4 in","0.3 in"],"turn":["90 deg",0,0],"at":v3(168,-1.95,78.6),"color":"#c9c8c0"},{"box":v3(3.2,.5,1),"at":v3(168,-1.95,76),"color":"#e8f1f5","finish":"gloss"}],material="plastic")
bl=[{"cylinder":["6 in","1.4 in"],"at":v3(0,0,-.7),"color":"#a6a8a8","finish":"metal"},{"cylinder":["0.9 in","12 in"],"at":v3(0,0,-7),"color":"#a6a8a8","finish":"metal"},{"cylinder":["9 in","5 in"],"at":v3(0,0,-15),"color":"#a6a8a8","finish":"metal"}]
import math
for k in range(3):
    a=math.radians(15+120*k); bl.append({"box":v3(23,5,.3),"at":v3(15*math.cos(a),15*math.sin(a),-15),"turn":[0,0,f"{15+120*k} deg"],"color":"#8d8f8f"})
props["ceiling_fan"]=fx(shapes=bl,at=v3(122,-78,114),material="aluminum")
# ---- his furniture
SOFA="#b5a78d"
props["sofa_1"]=fx(model="sofa",size=v3(54,37,34),at=v3(134,-141,0),turn=[0,0,"180 deg"],color=SOFA)
props["sofa_2"]=fx(model="sofa",size=v3(76,38,34),at=v3(188,-121,0),turn=[0,0,"-90 deg"],color=SOFA)
props["pillow"]=fx(model="cushion",at=v3(114,-148,26),turn=["70 deg",0,"180 deg"],color="#e6dcc0")
props["blanket"]=fx(shapes=[{"box":v3(26,34,1.2),"round":"0.5 in","at":v3(0,0,0),"color":"#a7a7ab","finish":"fabric"}],at=v3(178,-104,18.6),turn=[0,0,"8 deg"],material="linen")
hp=lambda x,y:[{"tube":[v3(x-1.6,y,0-0+16.2),v3(x,y,0.3),v3(x+1.6,y,16.2)],"d":"0.4 in","color":"#1d1e1f"}]
props["coffee_table"]=fx(shapes=[{"box":v3(50,28,1.5),"at":v3(0,0,17),"color":"#a98d6c"},{"box":v3(31,22,.4),"at":v3(2,0,17.9),"color":"#8b6d4c"},{"box":v3(28.5,19.5,.1),"at":v3(2,0,18.15),"color":"#dfeee4"},{"box":v3(18,.1,.05),"at":v3(2,3,18.22),"color":"#7f9a8c"},{"box":v3(.1,12,.05),"at":v3(-3,0,18.22),"color":"#7f9a8c"},{"box":v3(12,.1,.05),"at":v3(5,-4,18.22),"color":"#7f9a8c"}]+hp(-21,-11)+hp(21,-11)+hp(-21,11)+hp(21,11),at=v3(121,-99,0),turn=[0,0,"-4 deg"],material="wood")
props["rug"]={"model":"rug","at":v3(140,-98,0),"size":v3(92,66,.24),"color":"#8f8577"}
props["money_tree"]=fx(model="fig_plant",size=v3(38,36,80),at=v3(22,-123,0))
props["chairs"]=fx(model="office_chair",copies=[{"at":v3(43,-78,0),"turn":[0,0,"-78 deg"]},{"at":v3(45,-42,0),"turn":[0,0,"168 deg"]}],color="#25272a")
props["golf_bag"]=fx(shapes=[{"cylinder":["10 in","33 in"],"at":v3(0,0,17),"color":"#23262b"},{"box":v3(5,1.4,20),"round":"0.6 in","at":v3(0,-4.7,15),"color":"#d8d9d6"},{"cylinder":["10.4 in","2 in"],"at":v3(0,0,34),"color":"#3a3e45"}]+[{"cylinder":["0.45 in","13 in"],"at":v3(x,y,40),"color":"#b9bdc0","finish":"metal"} for x,y in ((-2.6,1),(0,2.4),(2.6,1),(1.2,-2),(-1.4,-1.8))]+[{"ball":v3(4.2,3.4,2.6),"at":v3(x,y-.8,47),"color":"#17191c"} for x,y in ((-2.6,1),(0,2.4))]+[{"box":v3(2.8,.6,1.8),"round":"0.2 in","at":v3(x,y,46.6),"color":"#9ea3a6","finish":"metal"} for x,y in ((2.6,1),(1.2,-2),(-1.4,-1.8))],at=v3(228,-9,0),material="nylon")
props["pouf"]=fx(shapes=[{"box":v3(24,22,17),"round":"2.5 in","at":v3(0,0,8.5),"color":"#6d3f33"}],at=v3(226,-46,0),turn=[0,0,"-20 deg"],material="leather")
# ---- desk: monitors under the windows
props["monitor_small"]=fx(model="monitor",size=v3(20,7,17),at=v3(10,-87,D),turn=[0,0,"82 deg"])
props["monitor_wide"]=fx(model="monitor",size=v3(34,8,18.5),at=v3(9,-58,D),turn=[0,0,"92 deg"])
props["keyboard"]={"model":"keyboard","at":v3(19.5,-72,D+.02),"turn":[0,0,"90 deg"]}
props["mouse"]={"model":"computer_mouse","at":v3(19.5,-60,D+.02),"turn":[0,0,"90 deg"]}
props["headphones"]={"model":"headphones","at":v3(19.5,-91,D+.02)}
props["mug"]={"model":"mug","at":v3(20,-34,D+.02),"color":"#3e6b57"}
props["lamp"]={"model":"desk_lamp","at":v3(8,-31,D+.02),"color":"#f1f1ec"}
props["notebook"]={"model":"notebook","at":v3(30,-17,D+.02)}
props["pc"]=fx(shapes=[{"box":v3(9,19,18.5),"round":"0.3 in","at":v3(0,0,10),"color":"#1a1c1f"},{"box":v3(.1,16,15),"at":v3(4.56,0,10.5),"color":"#2b3036","finish":"gloss"},{"cylinder":["4.6 in","0.1 in"],"turn":[0,"90 deg",0],"at":v3(4.62,4,13),"color":"#5b8fb0","finish":"glow"},{"cylinder":["4.6 in","0.1 in"],"turn":[0,"90 deg",0],"at":v3(4.62,4,7.6),"color":"#5b8fb0","finish":"glow"}],at=v3(10,-40,0),material="steel")
# the elbow is his workbench
props["printer"]=fx(model="printer_3d",size=.85,at=v3(79.5,-42,D+.12),turn=[0,0,"-90 deg"])
dr=[{"box":v3(12.5,6.2,15),"round":"0.2 in","at":v3(0,0,7.5),"color":"#1d1f22"}]
for r in range(3):
    for k in range(4 if r!=1 else 2): 
        n=4 if r!=1 else 2; ww=11.6/n; dr.append({"box":v3(ww-.35,.3,4.2 if r!=1 else 4.4),"round":"0.08 in","at":v3(-5.8+ww*(k+.5),-3.15,2.7+r*4.8),"color":"#aeb4b8","finish":"frosted"})
props["parts_drawers"]=fx(shapes=dr,at=v3(81,-64,D),turn=[0,0,"-8 deg"],material="plastic")
props["mat"]=fx(shapes=[{"box":v3(21,33,.12),"round":"0.05 in","at":v3(0,0,.06),"color":"#4d6f7c"}],at=v3(77.3,-42.5,D),material="silicone rubber")
props["iron"]=fx(shapes=[{"box":v3(4,3.4,2.6),"round":"0.3 in","at":v3(0,0,1.3),"color":"#2a5f8f"},{"tube":[v3(3.5,1,.6),v3(4.6,.6,3.4),v3(5.4,.3,5.6)],"d":"0.9 in","color":"#3a3d40"},{"tube":[v3(5.2,.35,5.2),v3(6.4,0,8.6)],"d":"0.7 in","color":"#d9a441"}],at=v3(71,-51,D+.12),turn=[0,0,"-60 deg"],material="plastic")
props["pliers"]={"model":"pliers","at":v3(71.5,-62,D+.02),"turn":[0,0,"40 deg"]}
props["screwdriver"]={"model":"screwdriver","at":v3(71.5,-69.6,D+.02),"turn":[0,0,"4 deg"]}
props["bins"]=fx(model="parts_bin",copies=[{"at":v3(75.5,-32+4.8*k,D+.02),"turn":[0,0,"-90 deg"]} for k in (-1,0)][:0] or [{"at":v3(74,-20,D+.02)},{"at":v3(79.5,-20,D+.02)}])
# typewriter, a stand-in for his grey-green portable
body="#9fae9f"; dark="#2c2f31"; keys=[]
for r,(cnt,off) in enumerate(((10,.35),(10,.1),(11,0),(11,-.15))):
    for k in range(cnt): keys.append({"cylinder":["0.55 in","0.16 in"],"at":v3((k-(cnt-1)/2)*.86+off,-5.0+r*.86,2.35+r*.36),"color":dark if r!=1 or k else "#b5432a"})
tw=[{"box":v3(13.4,13,1.9),"round":"0.6 in","at":v3(0,0,1.25),"color":body},{"box":v3(13,6.6,2.9),"round":"0.9 in","at":v3(0,2.9,3.3),"color":body},{"box":v3(11.2,.5,.3),"round":"0.12 in","at":v3(0,-5.75,2.1),"color":dark},
 {"cylinder":["1.6 in","11.6 in"],"turn":[0,"90 deg",0],"at":v3(0,4,5.7),"color":"#1d1f20","material":"rubber"},{"cylinder":["1.4 in","0.8 in"],"turn":[0,"90 deg",0],"at":v3(6.6,4,5.7),"color":dark},{"cylinder":["1.4 in","0.8 in"],"turn":[0,"90 deg",0],"at":v3(-6.6,4,5.7),"color":dark},
 {"tube":[v3(-6.4,3.4,6),v3(-7.3,1.9,6.2),v3(-7.8,.4,6.3)],"d":"0.22 in","color":"#d5d8da","finish":"metal"},{"box":v3(8.5,.02,7),"turn":["14 deg",0,0],"at":v3(0,5.7,9),"color":"#fbf9f2","material":"paper","ghost":True},{"box":v3(3,.42,.02),"turn":["104 deg",0,0],"at":v3(0,5.25,7.7),"color":"#fbf9f2","text":"HI PAT","ink":"#2c2f31","ghost":True},
 {"cylinder":["1.9 in","0.12 in"],"at":v3(-3.2,2.2,4.75),"color":dark},{"cylinder":["1.9 in","0.12 in"],"at":v3(3.2,2.2,4.75),"color":dark}]+keys
TX=45; FX=39.5
props["typewriter"]={"shapes":tw,"mass":"15 lb","material":"steel","at":v3(TX,-15,D+.02)}
# split-flap: six modules in one row, as in the photo
PX=3.252; cz=t1+.1+2.85
props["flap_cases"]=fx(shapes=[{"box":v3(3.2,4.6,5.6),"at":v3((k-2.5)*PX,0,2.85),"color":"#1b1c1e"} for k in range(6)]+[{"box":v3(19.6,4.8,.12),"at":v3(0,0,5.72),"color":"#141516"}],at=v3(FX,-8.6,t1+.02),material="acrylic")
def card(ch):
    s={"box":v3(2.15,3.4,.06),"round":"0.02 in","turn":["90 deg",0,0],"color":"#26282b","ghost":True}
    if ch!=" ": s.update({"text":ch,"ink":"#f6f2e6"})
    return s
A="HELLO "; B="HI PAT"
for k in range(6):
    at=v3(FX+(k-2.5)*PX,-10.94,cz)
    props[f"old_{k+1}"]={"at":at,"shapes":[card(A[k])]}; props[f"new_{k+1}"]={"at":at,"opacity":0,"shapes":[card(B[k])]}
props["flap_seams"]=fx(shapes=[{"box":v3(2.2,.03,.07),"at":v3(FX+(k-2.5)*PX,-11,cz),"color":"#0c0d0e","ghost":True} for k in range(6)])
# ---- shelves
cols=["#7d3b2e","#2f4858","#c9a24b","#5b7f73","#8a8f6a","#b86b4b","#39424e","#a59a86","#6b4a5a","#486a8c"]
BW=11.07
bk=lambda x0,n,z,y:[{"at":v3(x0+BW*(k+.5),y,z+.03),"color":random.choice(cols)} for k in range(n)]
props["books"]=fx(model="book_row",copies=bk(22.9,2,t2,-5.6)+bk(54.9,1,t2,-5.6)+bk(87,2,l1,-6))
props["book_stacks"]=fx(model="book_stack",copies=[{"at":v3(x,y,z+.03)} for x,y,z in ((49.5,-6,t2),(113,-6,l1),(175.5,-6,l2),(204,-6,l1))])
pal=["#2f4858","#b5432a","#e0b04a","#efe6d2","#5b7f73","#1f2a36","#c98b6b","#7d9db5","#8c3b4a","#d8d2c4"]
props["records"]=fx(shapes=[{"box":v3(.35,12.2,11.9+.25*random.random()),"at":v3((k-18.5)*.385,0,6.1),"color":random.choice(pal)} for k in range(38)],material="cardboard",copies=[{"at":v3(126.4,-6.35,l1+.03)}])
props["plants"]=fx(model="desk_plant",copies=[{"at":v3(x,y,z+.03)} for x,y,z in ((71,-6,t1),(189,-6.2,l2),(204,-6.4,l3))])
props["succulents"]=fx(model="succulent",size=1.25,copies=[{"at":v3(25.5,-6,t1+.03)},{"at":v3(124,-6,l2+.03)}])
props["photo"]=fx(model="photo_frame",size=.9,copies=[{"at":v3(80,-6,t1+.03)},{"at":v3(81,-6,t2+.03)},{"at":v3(80,-5,t3+.03)},{"at":v3(205,-6,l2+.03)}])
props["helmet"]=fx(shapes=[{"ball":v3(9.6,10.4,8.2),"at":v3(0,.3,4.1),"color":"#1f2124"},{"ball":v3(8.2,4,3.8),"at":v3(0,-3.6,3.9),"color":"#2f8f62","finish":"gloss"}],at=v3(72.5,-6.2,t2+.03),material="plastic")
props["boxes"]=fx(shapes=[{"box":v3(10.5,8,5),"round":"0.2 in","at":v3(0,0,2.5),"color":"#e9e7e0"},{"box":v3(2.4,.1,.9),"at":v3(0,-4.03,3.2),"color":"#b9bbb8"}],material="cardboard",copies=[{"at":v3(x,-6,t3+.03)} for x in (29.5,41.2,67.5)])
props["vases"]=fx(model="vase",copies=[{"at":v3(50.4,-6,t3+.03),"color":"#5b7f73"},{"at":v3(58,-6,t3+.03),"color":"#b86b4b"}])
props["console"]=fx(shapes=[{"box":v3(15.5,10.5,2.4),"round":"0.3 in","at":v3(0,0,1.2),"color":"#1b1d20"},{"box":v3(2,.05,.12),"at":v3(-5.4,-5.27,1.4),"color":"#dfe9f2","finish":"glow"}],at=v3(97,-6.2,l2+.03),material="plastic")
props["game_pad"]={"fixed":True,"model":"game_controller","at":v3(111,-7,l2+.02)}
props["soundbar"]=fx(shapes=[{"box":v3(20,3.6,2.6),"round":"0.8 in","at":v3(0,0,1.35),"color":"#2a2d30","finish":"fabric"}],at=v3(137.5,-7,l2+.03),material="plastic")
props["basket"]=fx(model="basket",size=v3(13.6,11.2,10.5),copies=[{"at":v3(x,-6.3,l1+.03)} for x in (141.6,158.4,173.4,190.2)],color="#e4dfd2")
props["amp"]={"fixed":True,"shapes":[{"box":v3(15,11,4.6),"round":"0.15 in","at":v3(0,0,2.6),"color":"#2b2e31","finish":"metal"},{"cylinder":["1.7 in","0.8 in"],"turn":["90 deg",0,0],"at":v3(4.8,-5.8,2.7),"color":"#8f9498","finish":"metal"},{"box":v3(5,.1,2),"at":v3(-3.6,-5.5,2.8),"color":"#f3d9a0","finish":"glow"}],"material":"steel","at":v3(160,-6.2,l2+.02)}
props["turntable"]={"fixed":True,"shapes":[{"box":v3(17,11.6,3),"round":"0.3 in","at":v3(0,0,2),"color":"#7d5a43"},{"cylinder":["11.2 in","0.5 in"],"at":v3(-1.8,0,3.8),"color":"#141516","finish":"gloss"},{"cylinder":["3.8 in","0.04 in"],"at":v3(-1.8,0,4.08),"color":"#d9532c"},{"tube":[v3(6.8,4.4,4.6),v3(6.6,-.6,4.5),v3(3.2,-3.6,4.3)],"d":"0.3 in","color":"#d5d8da","finish":"metal"}],"material":"mdf","at":v3(166,-6.2,l3+.02)}
props["speaker"]=fx(model="speaker",size=1.35,copies=[{"at":v3(189,-6.4,l3+.03)},{"at":v3(59.5,-6.4,t1+.03)}])
# planning wall
def sheet(x,z,c="#f6f4ee",w=10.8,h=8.4): return {"box":v3(w,.04,h),"at":v3(x,-.08,z),"color":c,"ghost":True}
pl=[sheet(60.6+11*k,39.6) for k in range(2)]+[sheet(28.6+11*k,39.6) for k in range(2)]
pl+=[sheet(x,z,c,2.9,2.9) for x,z,c in ((57.5,33,"#f1e27a"),(60.9,33,"#f1e27a"),(65.5,32.8,"#b6dd8c"),(70.5,33,"#f1e27a"),(26,33,"#f1e27a"),(29.4,32.8,"#b6dd8c"))]
props["planning_sheets"]=fx(shapes=pl,material="paper")
# TV
tvw,tvh=48.4,27.9
props["tv"]={"shapes":[{"box":v3(tvw,1.6,tvh),"round":"0.25 in","color":"#17191c","finish":"gloss"}],"material":"plastic","on":"tv_mount","at":["tv_mount.off","-1.95 in",0]}
X=tvw/2-.35; Z=tvh/2-.35
hill=lambda pts,c,y:{"prism":[[i(a),i(b)] for a,b in pts],"width":"0.04 in","at":[0,i(y),0],"color":c,"finish":"glow"}
k=.85
sc=lambda pts:[(a*k,b*k) for a,b in pts]
props["picture"]={"on":"tv","at":[0,"-0.83 in",0],"shapes":[{"box":v3(2*X,.03,2*Z),"color":"#f3c79a","finish":"glow"},{"cylinder":["5 in","0.05 in"],"turn":["90 deg",0,0],"at":v3(7,-.05,1.5),"color":"#fff2cf","finish":"glow"},
 hill([(-X,-Z),(X,-Z),(X,-1),(12,3),(3,-3),(-7,4),(-17,-1),(-X,2)],"#8b6f8e",-.07),hill([(-X,-Z),(X,-Z),(X,-6),(14,-3),(2,-7),(-10,-3.5),(-X,-7)],"#4c5878",-.1),hill([(-X,-Z),(X,-Z),(X,-9.5),(8,-8),(-5,-10.8),(-X,-8.6)],"#27374a",-.13)]}
clicks={"flaps":[{"wave":"noise","t":[f"{0.09*k:.2f} s" for k in range(6)],"for":"0.03 s","frequency":"2600 Hz","level":[0.16,0]}],"keys":[{"wave":"noise","t":["0 s","0.17 s","0.33 s","0.52 s","0.66 s"],"for":"0.035 s","frequency":"1500 Hz","level":[0.22,0]}]}
def flips(t0,a,b,label=None):
    o=[]
    for k in range(6):
        t=t0+.09*k; o+=[{"t":f"{t:.2f} s","for":"0.04 s","change":f"{a}_{k+1}","opacity":0},{"t":f"{t:.2f} s","for":"0.04 s","change":f"{b}_{k+1}","opacity":1}]
    o[0]["sound"]="flaps"
    if label: o[0]["button"]=label
    return o
tvs=lambda a,b:[{"t":f"{a} s","for":"0.3 s","change":"picture","opacity":0,"button":"Switch the TV off"},{"t":f"{b} s","for":"0.3 s","change":"picture","opacity":1,"button":"Switch the TV on"}]
fit=["main.column = 16.6 in","main.first = 22 in","main.bay = 32 in","over_desk.row_1 = 46 in","over_desk.row_2 = 59 in","over_desk.row_3 = 72 in","media.row_1 = 8 in","media.row_2 = 24 in","media.row_3 = 42 in","desk.high = 27.5 in","main.screen = 49 in"]
mv=lambda t,dz,label=None:[dict({"t":f"{t} s","for":"0.9 s","change":p,"shift":[0,0,i(dz) if dz else 0] if n==0 else [0,i(dz) if dz else 0,0]},**({"button":label} if n==0 else {})) for n,p in enumerate(["media.high_c"]+[f"media.high_c_{s}_bolts[{k}]" for s in ("left","right") for k in (0,1)])]
tab={"title":"Try it","about":"Your room, from your photo, with the T-slot wall and desk in it","show":"world","format":"4.161","physics":8,"result":"simulated",
 "floor":{"material":"weathered_wood","z":0},
 "place":{"sky":"daylight","walls":{"x":[0,"240 in"],"y":["-300 in",0],"high":"114 in","material":"plaster","color":WALL}},
 "design":{"fixed":True},"sounds":clicks,"props":props,
 "scenes":[
  {"title":"Your room","duration":"5 s","expect":["typewriter on desk.main_top","lamp on desk.window_top"],"inputs":fit,"camera":{"from":["36 deg","11 deg"],"at":v3(102,-32,44),"span":"258 in"},"steps":tvs(.8,3)},
  {"title":"Corner desk","duration":"7 s","expect":["typewriter on desk.main_top"],"inputs":fit,"camera":{"from":["34 deg","17 deg"],"at":v3(48,-34,46),"span":"136 in"},"props":{"chairs":{"copies":[{"at":v3(43,-78,0),"turn":[0,0,"-78 deg"]}]},"sofa_1":None,"pillow":None,"coffee_table":None},
   "steps":[{"t":"0.5 s","for":"0.12 s","push":["typewriter","-0.6 in","-3.3 in","3.2 in"],"force":[0,0,"-1 lbf"],"button":"Type a line","sound":"keys"},{"t":"0.9 s","for":"0.12 s","push":["typewriter","1.6 in","-3.3 in","3.2 in"],"force":[0,0,"-1 lbf"]}]+flips(1.5,"old","new")+flips(4.6,"new","old","Clear the sign")},
  {"title":"Main wall","duration":"4 s","expect":["typewriter on desk.main_top"],"inputs":fit,"camera":{"from":["8 deg","3 deg"],"at":v3(120,-6,48),"span":"226 in"},"props":{"sofa_1":None,"sofa_2":None,"pillow":None,"blanket":None,"coffee_table":None,"chairs":None,"rug":None},"steps":tvs(.8,2.6)},
  {"title":"Move a shelf","duration":"6 s","expect":["typewriter on desk.main_top"],"inputs":fit,"camera":{"from":["38 deg","14 deg"],"at":v3(166,-6,38),"span":"62 in"},"props":{"sofa_1":None,"sofa_2":None,"pillow":None,"blanket":None,"coffee_table":None,"rug":None,"turntable":None,"amp":None},
   "steps":mv(.8,-9,"Loosen four bolts and slide it")+mv(3.4,0,"Slide it back up")}]}
json.dump(tab,open(P+'try_it.tab.txt','w'),indent=0)
print(len(props),sum(len(p.get("copies",[1])) for p in props.values()))

import json
P='/mnt/user-data/outputs/artifacts/2e1f299c-2ce7-4de0-a927-646c03b5103f/project/'
W,M,D='over_desk','media','desk'
def shelf(a,row,c,l,r):
    n=f'{a}.{row}_{c}'
    return [{"add":n,"on":f'{a}.post_{l}',"from":"-y"},
            {"add":n+'_left_bolts',"on":n,"from":"+x","by":"screw","with":"hex_key"},
            {"add":n+'_right_bolts',"on":n,"from":"-x","by":"screw","with":"hex_key"}]
def tops(n,on): return [{"add":n,"on":on,"from":"+z"}]
over=lambda row:[m for i,c in enumerate('ab') for m in shelf(W,row,c,i+1,i+2)]
med=lambda row,cs:[m for c in cs for m in shelf(M,row,c,max(1,'abcd'.index(c)),0)]
FR=['window_near','window_far','elbow_near','elbow_far']
def frame(f):
    f=f'{D}.{f}'
    return [{"add":f+'.right_leg',"on":f+'.left_leg'},{"add":f+'.rail',"on":f+'.left_leg'}]
steps=[
 {"title":"Tape up a line for every post","note":"Stick painter's tape on the wall and draw each post's middle on it with a level.\nThe first is {main.first as length} from the window wall, then every {main.bay as length}.\nEvery line has to be on the middle of a stud. If they're all off by the same amount, slide the whole run along.\nMark {over_desk.foot as length} above the floor on each, level right across.",
  "moves":[{"on":f"{W}.post_1","wall":"+y"}],"do":{"tool":"level","on":"wall"}},
 {"title":"Drill the posts","note":"Lay each post on scrap wood with its smooth face up, clamped down.\nMark the middle of the face at the heights in the drawing, tap a dent with a center punch, then drill 17/64 in straight through.\nThe post under the TV needs {media.post_1.screws} holes, the ones beside it {media.post_2.screws}, and the ones over the desk {over_desk.post_1.screws}.\nWear safety glasses, and file off the burrs.",
  "do":[{"tool":"drill","on":f"{W}.post_1.screw_holes","using":"twist_bit"}]},
 {"title":"Screw up the first post","note":"Stand it on its mark with the smooth face toward you.\nHave someone hold it while you drill 3/16 in through each hole, about 1 3/8 in into the stud. Tape the bit so it can't go deeper.\nDrive the top screw first, check the post is plumb, then drive the rest snug. The post's face is thin, so stop before it dents.\nIf a bit doesn't pull out pale wood, you've missed the stud. Stop and move the post.",
  "moves":[{"add":f"{W}.screws_1","on":f"{W}.post_1","from":"-y","by":"screw","with":"cordless"}]},
 {"title":"Screw up the other posts","note":"Same again for the rest. The two tall ones go over the desk, then the short one under the TV, then three beside it.\nCheck each foot is level with the last, and each gap is {main.bay as length} from middle to middle, top and bottom.\nUse a shelf as a spacer before you tighten.",
  "moves":[x for a,k in ((W,2),(W,3),(M,1),(M,2),(M,3),(M,4)) for x in ({"add":f"{a}.post_{k}","on":f"{W}.post_1" if a==W else f"{W}.post_3","from":"-y"},{"add":f"{a}.screws_{k}","on":f"{a}.post_{k}","from":"-y","by":"screw","with":"cordless"})]},
 {"title":"Slide in the slot nuts","note":"Drop the nuts in from the top of each side slot, before the caps go on.\nEach end of a shelf takes two, and each desk arm takes two. Add two spares to every slot, so you can hang something later without undoing anything.\nHold each nut at its height with a bit of tape.",
  "show":[f"{W}.post_1",f"{W}.post_2"],"do":{"tool":"hand","on":f"{W}.post_1"}},
 {"title":"Bolt in the shelves by the TV","note":"Work with a helper, and wear gloves in case of sharp edges.\nHold a shelf between its posts and start all four 3/8 in bolts by hand, each with a washer and a drop of blue threadlocker. Then level it and tighten them hard with a 5/32 in hex key.\nSide panel shelves go at {media.row_1 as length} and {media.row_3 as length}, and slim ones at {media.row_2 as length}, measured from the floor to the top of the metal.",
  "moves":med('low','abcd')+med('mid','abcd')+med('high','cd')},
 {"title":"Bolt in the shelves over the desk","note":"Do these before the desk goes in, from a stepladder and with a helper.\nSlim ones go at {over_desk.row_1 as length} and {over_desk.row_3 as length}, with side panels at {over_desk.row_2 as length} between.",
  "moves":over('low')+over('mid')+over('high')},
 {"title":"Load test every shelf","note":"Nobody has rated these shelves, so prove yours before anything goes on them.\nKeep clear underneath. Spread 100 lb on each side panel shelf and 60 lb on each slim one, using cartons of water or books weighed on a scale. Leave it overnight.\nUnload it and look. Stop if a nut has slipped, a shelf stays bent, a screw has moved or the wall is marked.\nAfterward, keep to half of that: 50 lb and 30 lb. Never let anyone climb on them.",
  "show":[f"{M}.low_a"],"do":{"tool":"weights","on":f"{M}.low_a"}},
 {"title":"Hang the TV mount","note":"It covers the stud with the short post and the one beside it, with the TV's middle {main.screen as length} from the floor.\nUse the maker's own lag bolts and drill size, into both studs.\nIt has to hold the TV at least 1 1/4 in off the wall, to clear the posts. Hang the TV last, with a second person.",
  "moves":[{"add":"tv_mount","on":f"{M}.post_1","from":"-y"}]},
 {"title":"Put on the caps","note":"Press a cap onto every screw head, and one into the top of each post.\nIf a screw cap is loose, add a dab of removable putty.",
  "moves":[x for a,ks in ((W,(1,2,3)),(M,(1,2,3,4))) for k in ks for x in ({"add":f"{a}.caps_{k}","on":f"{a}.post_{k}","from":"-y"},{"add":f"{a}.top_{k}","on":f"{a}.post_{k}","from":"+z"})]},
 {"title":"Bolt the four desk frames","note":"Slide two nuts into each side slot of the rails first. The legs close off the ends, so they can't go in later.\nLay two legs and a rail on the floor, with the rail between them and level with their tops.\nLay a corner plate over each joint, slide in its nuts, start all four bolts, check it's square, then tighten.\nThe elbow's free end gets a plate on both faces, so turn its legs' smooth sides outward.\nScrew a leveling foot into each leg.",
  "moves":None},
 {"title":"Set the tops on their frames","note":"Do this where the desk will stand, with a helper. A long top weighs about {desk.main_top.mass as mass}, and one on a frame alone can tip, so hold each until its neighbor is on.\nThe frames by the wall go right under the joints, so each carries two tops.\nLay the main wall's top on the arms first, then the other two.\nTurn the feet until all three are level and flush.",
  "moves":None},
 {"title":"Bolt the desk arms to the posts","note":"Bolt an arm to each of the three posts over the desk, with its flat top at {desk.high as length}, level with the frames.\nThe last one is a mirror image, so its top also points into the desk.\nThe arms hold up the back of the desk and stop it tipping or walking, so don't leave them out.",
  "moves":None},
 {"title":"Screw the tops down from below","note":"Bolt the small brackets to the rails. Brackets on both sides of a joint keep the two tops flush.\nDrill 1/8 in up through every bracket and arm hole, only 1 in deep. The tops are {desk.main_top.thick as length} thick, so put tape on the bit.\nDrive a #10 x 1 1/4 in wood screw into each. Nothing should stick out on top.\nThen lean on every edge and push the elbow's end sideways. If anything shifts, tighten it before you load the desk.",
  "moves":None},
 {"title":"Tighten again after a week","note":"Slot nuts settle under load. Go round every bolt with the hex key after a week, then twice a year.\nTo move a shelf: empty it, have someone hold it, loosen its four bolts, slide it, level it, tighten.",
  "show":[f"{W}.mid_a"],"do":{"tool":"hex_key","on":f"{W}.mid_a.left_holes"}},
]
s={x["title"]:x for x in steps}
fr=[]
for i,f in enumerate(FR):
    f=f'{D}.{f}'
    fr+=([{"add":f+'.left_leg',"on":f'{D}.window_near.rail' if i else f"{W}.post_1","from":"-y"}])
    fr+=[{"add":f+'.rail',"on":f+'.left_leg',"from":"+x"},{"add":f+'.right_leg',"on":f+'.rail',"from":"+x"}]
    if fr and f.endswith('elbow_far'):
        for s_ in ('left','right'): fr+=[{"add":f+f'.{s_}_back',"on":f+'.rail',"from":"-y"},{"add":[f+f'.{s_}_back_leg_bolts',f+f'.{s_}_back_rail_bolts'],"on":f+f'.{s_}_back',"from":"-y","by":"screw","with":"hex_key"}]
    for s_ in ('left','right'):
        fr+=[{"add":f+f'.{s_}_plate',"on":f+'.rail',"from":"+y"},{"add":[f+f'.{s_}_plate_leg_bolts',f+f'.{s_}_plate_rail_bolts'],"on":f+f'.{s_}_plate',"from":"+y","by":"screw","with":"hex_key"},{"add":f+f'.{s_}_foot',"on":f+f'.{s_}_leg',"from":"-z","by":"screw","with":"hand"}]
s["Bolt the four desk frames"]["moves"]=fr
s["Set the tops on their frames"]["moves"]=[{"add":f"{D}.main_top","on":f"{D}.window_near.rail","from":"-y"},{"add":f"{D}.window_top","on":f"{D}.window_near.rail","from":"+z"},{"add":f"{D}.elbow_top","on":f"{D}.elbow_near.rail","from":"+z"}]
s["Bolt the desk arms to the posts"]["moves"]=[x for k in (1,2,3) for x in ({"add":f"{D}.arm_{k}","on":f"{W}.post_{k}","from":"-z"},{"add":f"{D}.arm_{k}_bolts","on":f"{D}.arm_{k}","from":"+x" if k<3 else "-x","by":"screw","with":"hex_key"})]
RA=lambda k:'window_near' if k<4 else 'elbow_near' if k<8 else 'window_far' if k<10 else 'elbow_far'
s["Screw the tops down from below"]["moves"]=[x for k in range(1,12) for x in ({"add":f"{D}.tie_{k}","on":f"{D}.{RA(k)}.rail","from":"-z"},{"add":f"{D}.tie_{k}_bolt","on":f"{D}.tie_{k}","from":"+y" if k in (1,4,5,8,9,10,11) else "-y","by":"screw","with":"hex_key"})]
t={"title":"Build it","about":"Buy the parts and put them up","show":"build","format":"4.161",
 "inputs":["1 inch <= main.first <= 60 inch","main.bay = 32 inch","over_desk.deep = 12 inch","media.deep = 12 inch","0 inch <= main.column <= 21 inch"],
 "before":[
  {"title":"Find the studs and check the wall","note":"Run a stud finder along the wall at two heights, and mark every stud with tape. They're usually 16 in apart.\nDrill a 1/8 in test hole into each, where a post will hide it. You want pale wood dust.\nIf it's metal, stop. Many apartments have steel studs, and these screws won't hold in them, so the fixings have to change first.\nBy an outlet or switch, find out where the wires run before you drill. They often follow the stud.\nAsk your landlord first, and whether it's a fire-rated wall.","do":{"tool":"stud_finder","on":"wall"}},
  {"title":"Build one bay first","note":"Order two posts, one shelf of each kind, eight bolts with nuts and the wall screws first. It's about $300 in ones, before tax and shipping.\nPut them up as in the steps below, load test them, and live with them for a week.\nIf you like how it looks and nothing slips, order the rest. You keep everything."}],
 "buy":[
  {"name":"End tapping, 1/4-20","count":"{foot.count}","note":"For the desk legs. Ask for one end of each {window_leg as length} bar tapped, so the feet screw in."},
  {"name":"1/4 in flat washers","count":"{(panel_shelf.count + slim_shelf.count) * 4}","note":"One under each shelf bolt."},
  {"name":"Blue threadlocker","note":"A drop on every shelf bolt, so it can't work loose. Blue still comes undone with a hex key."},
  {"name":"#10 x 1 1/4 in wood screws, pan head","count":"{small_bracket.count + desk_arm.count * 3}","note":"Hold the desk tops down. No longer than 1 1/4 in."},
  {"name":"Spare slot nuts and bolts","count":25,"note":"To hang things later. Same 1/4-20, 10 series, slide-in kind."},
  {"name":"Painter's tape"},
  {"name":"{material} filament, silver","parts":["screw_cap.part","end_cap.part"],"note":"About {parts.mass as mass}, for the caps","inputs":["material = PLA or PETG"]}],
 "tools":["Drill/driver","17/64 in, 3/16 in and 1/8 in drill bits","5/32 in hex key","4 ft level","Stud finder","Tape measure","Center punch and hammer","Metal file","Two clamps","Stepladder","Safety glasses and gloves"],
 "making":[
  {"parts":["panel_shelf.part","slim_shelf.part"],"mark":False,"steps":[
   {"title":"Order the shelves cut","note":"Send the STEP files to an online shop such as SendCutSend. Choose 5052 aluminum, {panel_shelf.sheet as length:2} thick for side panel shelves and {slim_shelf.sheet as length:2} for slim ones.","do":{"tool":"laser_cutter"}},
   {"title":"Have them bent too","note":"Add bending to the same order, four bends each. The shop will say if it needs a corner notch or bend changed.\nAsk for smoothed edges, and leave them bare.","do":{"tool":"press_brake","on":"bends"}}]},
  {"parts":["desk_arm.part"],"mark":False,"steps":[
   {"title":"Order the desk arms cut","note":"Same shop and metal, {desk_arm.sheet as length:3} thick. One of the three is a mirror image.","do":{"tool":"laser_cutter"}},
   {"title":"Have them bent too","note":"One bend each.","do":{"tool":"press_brake","on":"bends"}}]}],
 "steps":steps}
i=[x["title"] for x in steps]
a,b=i.index("Set the tops on their frames"),i.index("Bolt the desk arms to the posts"); steps[a],steps[b]=steps[b],steps[a]
t["buy"][0]["note"]=t["buy"][0]["note"].replace("{window_leg as length}","26 1/2 in")
json.dump(t,open(P+'build_it.tab.txt','w'),indent=1)

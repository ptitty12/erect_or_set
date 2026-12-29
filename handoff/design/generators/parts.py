import os,glob,shutil
P='/mnt/user-data/outputs/artifacts/2e1f299c-2ce7-4de0-a927-646c03b5103f/project/'
def w(n,s): open(P+n+'.txt','w').write(s.strip('\n')+'\n')
AL='#bfc4c8'; SH='#d6d9db'; ZN='#9fa5aa'; WAL='#7d5a43'
A6063='material "6063 aluminum" (density: 0.0975 lb/in3, modulus: 10000000 psi, yield: 25000 psi, ultimate: 30000 psi)'
A5052='material "5052 aluminum" (density: 0.097 lb/in3, modulus: 10200000 psi, yield: 28000 psi, ultimate: 33000 psi)'
def slots(y):  # right, left and back slots of a 1 in bar centred on y
    pts=[(.51,-.128),(.51,.128),(.413,.128),(.413,.292),(.355,.292),(.17,.118),(.17,-.118),(.355,-.292),(.413,-.292),(.413,-.128)]
    f=lambda q:'polygon(['+', '.join(f'[{a:g} inch, {b:g} inch]' for a,b in q)+'])'
    r=[(a,b+y) for a,b in pts]; l=[(-a,b+y) for a,b in pts]; k=[(-b,a+y) for a,b in pts]
    h=[(b,-a+y) for a,b in pts[3:9]]; return f'{f(r)}',f'{f(l)}',f'{f(k)}',f'{f(h)}'
def section(y):
    r,l,k,h=slots(y)
    return f'''  // rough: a plain T-slot shape that matches the maker's weight per inch, not their drawing. Its slots suit 1/4-20 hardware for 10 series
  // why: the smooth face looks into the room, and the slots are on the other three
  sketch section on xy {{
    right_slot = {r}
    left_slot = {l}
    back_slot = {k}
    hollow = {h}
    core = circle(d: 0.2 inch, center: [0, {y:g} inch])
    outline = rect(1 inch, 1 inch, center: [0, {y:g} inch]) - right_slot - left_slot - back_slot - hollow - core
  }}'''
w('post.part',f'''
partdown 3
part "Wall post" {{
  {A6063}
  color "{AL}"
  bought
  designation "1 in T-slot post, 10 series, one smooth face, clear finish, {{length:inch}} in long (80/20 1003 or equal)"

  param length = 78 inch in 12..96 inch "Length"
  // why: many screws share the pull, so no single one holds the shelves up
  param screws: count = 6 in 2..10 "Wall screws"
  param inset = 2 inch in 1..6 inch "End screws from the ends"

{section(-.5)}
  post = extrude(section, length)
  // Straight through the middle and into the stud
  screw_holes = hole(post.front, at: row(from: [0, inset], to: [0, length - inset], count: screws), d: 0.27 inch)
  frame foot = place(origin: [0, 0, 0], z: [0, 0, 1])
  frame seats = axis(screw_holes, at: post.front)
}}''')
w('bar.part',f'''
partdown 3
part "Desk bar" {{
  {A6063}
  color "{AL}"
  bought
  designation "1 in T-slot bar, 10 series, one smooth face, clear finish, {{length:inch}} in long (80/20 1003 or equal)"

  // The same bar as the wall posts, cut short for the desk's legs and rails
  param length = 26.5 inch in 6..60 inch "Length"

{section(0)}
  bar = extrude(section, length)
  frame foot = place(origin: [0, 0, 0], z: [0, 0, 1])
}}''')
SHELF_HEAD=lambda title,ends,why,sheet:f'''
partdown 3
part "{title}" {{
  {A5052}
  color "{SH}"
  made by laser then bend

  // why: leaves a hair of room between two posts 32 in apart
  param width = 30.88 inch in 14..40 inch "Width"
  param depth = 12 inch in 6..16 inch "Depth"
  // why: {why}
  param ends = {ends} inch in 2.5..9 inch "Height of the ends"
  // why: thinner metal bent too far and was weak at the front corners in the load test
  param sheet = {sheet} inch in 0.06..0.13 inch "Metal thickness"
  // why: without these folds the shelf would sag. They do most of the work
  param lip = 1 inch in 0.6..1.5 inch "Front and back folds"
  // Room behind the shelf for cables
  let gap = 0.12 inch
'''
def shelf(name,title,ends,why,ang,extra,trim,holes,sheet):
    w(name,SHELF_HEAD(title,ends,why,sheet)+f"""
  // Four folds in one flat sheet, with small notches where they meet, so a shop can cut and bend it as drawn
  // rough: the inside radius of the bends. The shop may use its own
  let bend = 0.09 inch
  let notch = 0.18 inch
  sketch deck_plan on xy(-sheet) {{ deck = rect(width, depth - gap, center: [0, -(depth + gap) / 2]) }}
  deck = extrude(deck_plan, sheet)
  // why: these corners can be at head height over the desk, so they're rounded
  front = flange(deck.front, lip, angle: -90 deg, radius: bend, flush: true, inset: notch, corner: 0.5 inch)
  back = flange(deck.back, lip, angle: -90 deg, radius: bend, flush: true, inset: notch)
  left_end = flange(deck.left, ends{extra}, angle: {ang} deg, radius: bend, flush: true, inset: notch, wider: notch)
  right_end = flange(deck.right, ends{extra}, angle: {ang} deg, radius: bend, flush: true, inset: notch, wider: notch)
{trim}
  // These line up with the slot in the side of each post, half an inch off the wall
  left_holes = hole(left_end.end, at: [{', '.join(f'[0, -0.5 inch, {h}]' for h in holes)}], d: 0.28 inch, depth: sheet)
  right_holes = hole(right_end.end, at: [{', '.join(f'[0, -0.5 inch, {h}]' for h in holes)}], d: 0.28 inch, depth: sheet)

  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
  frame left_bolts = axis(left_holes, at: left_end.end)
  frame right_bolts = axis(right_holes, at: right_end.end)
}}""")
shelf('panel_shelf.part','Side panel shelf',6,"tall enough to hold a row of books in, and it spreads the bolts apart",90,' + sheet',
"""  // why: some of these front corners sit near eye level, so they're well rounded
  let r = 1.25 inch
  sketch corner_plan on yz { corner = rect(2 * r, 2 * r, center: [-depth, ends]) - circle(r: r, center: [-depth + r, ends - r]) - rect(4 * r, 2 * r, center: [-depth + 2 * r, ends - 2 * r]) - rect(2 * r, 4 * r, center: [-depth + 2 * r, ends]) }
  corners = cut(corner_plan)""",['1 inch','ends - 1 inch'],0.09)
shelf('slim_shelf.part','Slim shelf',3.2,"the ends fold down out of sight, and this is how far apart they can set the bolts",-90,'',
"""  // The ends are only deep at the wall, so from the room you see a thin edge
  let heel = 3.2 inch
  sketch heel_plan on yz { away = path([-heel, -2 * ends], line([-heel, -lip - 0.9 inch]), arc([-heel - 0.9 inch, -lip], radius: 0.9 inch, way: ccw), line([-2 * depth, -lip]), line([-2 * depth, -2 * ends])) }
  heels = cut(heel_plan)
  // why: rounds the front corners of the ends, which can be at head height
  let r = 0.5 inch
  sketch right_nose on yz(width / 2) { corner = rect(2 * r, 2 * r, center: [-depth, -lip]) - circle(r: r, center: [-depth + r, -lip + r]) - rect(2 * r, 4 * r, center: [-depth + 2 * r, -lip]) - rect(4 * r, 2 * r, center: [-depth, -lip + 2 * r]) }
  sketch left_nose on yz(-width / 2) { corner = rect(2 * r, 2 * r, center: [-depth, -lip]) - circle(r: r, center: [-depth + r, -lip + r]) - rect(2 * r, 4 * r, center: [-depth + 2 * r, -lip]) - rect(4 * r, 2 * r, center: [-depth, -lip + 2 * r]) }
  right_soft = cut(right_nose, 0.15 inch, both: true)
  left_soft = cut(left_nose, 0.15 inch, both: true)""",['-0.75 inch','-ends + 0.55 inch'],0.08)
w('desk_arm.part',f"""
partdown 3
part "Desk arm" {{
  {A5052}
  color "{SH}"
  made by laser then bend

  // Bolts to a wall post and carries the back of the desk
  param reach = 10 inch in 6..16 inch "Reach"
  param tall = 4 inch in 2.5..6 inch "Height at the wall"
  // why: 1/8 in metal twisted and bent too far when someone leaned on the back of the desk
  param sheet = 0.187 inch in 0.12..0.25 inch "Metal thickness"
  param shelf = 1.2 inch in 1..3 inch "Width under the desk"
  let gap = 0.12 inch
  let heel = 3.4 inch
  // why: the flat top stops short of the post, which stands in its way
  let start = 1.3 inch
  // why: a deeper nose stops the arm twisting, since the desk sits to one side of it
  param nose = 2.2 inch in 0.8..3 inch "Height at the tip"
  // rough: the inside radius of the bend. The shop may use its own
  let bend = 0.19 inch
  sketch side_plan on yz {{ side = path([-gap, 0], line([-gap, -tall]), line([-heel, -tall]), line([-heel, -nose - 1 inch]), arc([-heel - 1 inch, -nose], radius: 1 inch, way: ccw), line([-reach, -nose]), line([-reach, 0])) }}
  side = extrude(side_plan, sheet)
  top = flange(side.top, shelf, radius: bend, flush: true, width: reach - start, at: [0, -(reach + start) / 2, 0], corner: 0.3 inch)
  bolt_holes = hole(side.end, at: [[0, -0.5 inch, -0.7 inch], [0, -0.5 inch, -tall + 0.6 inch]], d: 0.28 inch, depth: sheet)
  // Wood screws go up through these
  screw_holes = hole(top.end, at: [[shelf - 0.45 inch, -2.5 inch, 0], [shelf - 0.45 inch, -5.5 inch, 0], [shelf - 0.45 inch, -reach + 1 inch, 0]], d: 0.2 inch, depth: sheet)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
  frame bolts = axis(bolt_holes, at: side.end)
}}""")
w('bolt.part',f'''
partdown 3
part "Bolt and slot nut" {{
  material "zinc-plated steel" (density: 7850 kg/m3, modulus: 29000000 psi, yield: 36000 psi, ultimate: 58000 psi)
  color "{ZN}"
  bought
  designation "1/4-20 x {{long:inch}} in flanged button head bolt with slide-in slot nut, 10 series"

  // rough: a typical bolt and nut, not the maker's drawing
  // why: 3/8 in for shelves and 1/2 in for the thicker brackets, so each fills its nut without touching the bottom of the slot
  param long = 0.375 inch in 0.25..0.75 inch "Bolt length"
  // why: thin metal needs a washer under the head, to spread the pressure
  param washer = 0.08 inch in 0.01..0.2 inch "Washer"
  // From the washer's underside to the inside of the slot
  param grip = 0.21 inch in 0.1..0.4 inch "Grip"
  sketch half on xz {{ half = path([0, washer - long], line([0.12 inch, washer - long]), line([0.12 inch, 0]), line([0.31 inch, 0]), line([0.31 inch, washer]), line([0.22 inch, washer]), arc([0.1 inch, washer + 0.13 inch], radius: 0.2 inch, way: ccw), line([0, washer + 0.13 inch])) }}
  bolt = revolve(half, axis: y)
  sketch nut_plan on xz {{ nut = polygon([[-0.25 inch, -grip], [0.25 inch, -grip], [0.25 inch, -grip - 0.05 inch], [0.17 inch, -grip - 0.13 inch], [-0.17 inch, -grip - 0.13 inch], [-0.25 inch, -grip - 0.05 inch]]) }}
  nut = extrude(nut_plan, 0.6 inch, both: true)
  sketch key_plan on xy(washer + 0.13 inch) {{ key = ngon(6, across: 0.156 inch) }}
  key = cut(key_plan, depth: 0.08 inch)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
}}''')
w('wall_screw.part',f'''
partdown 3
part "Wall screw" {{
  material "zinc-plated steel" (density: 7850 kg/m3, modulus: 29000000 psi, yield: 90000 psi, ultimate: 110000 psi)
  color "{ZN}"
  bought
  designation "1/4 in structural wood screw, 2 7/8 in long, wide flat head"
  // why: 1 in of post and 1/2 in of wallboard leave about 1 3/8 in in the stud. Longer ones could reach pipes or wires
  param long = 2.875 inch in 2.5..3.5 inch "Length"
  sketch half on xz {{ half = polygon([[0, -long], [0.1 inch, -long + 0.25 inch], [0.115 inch, 0], [0.28 inch, 0], [0.24 inch, 0.09 inch], [0, 0.09 inch]]) }}
  screw = revolve(half, axis: y)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
}}''')
w('screw_cap.part',f'''
partdown 3
part "Screw cap" {{
  material "PLA"
  color "{AL}"
  made by print
  or made by print, material "PETG"

  // Pushes over a wall screw's head, so the post's face looks clean
  param across = 0.8 inch in 0.6..1 inch "Diameter"
  // rough: measure your screw's head, and leave about 0.01 in for a snug push fit
  param head = 0.57 inch in 0.4..0.75 inch "Screw head"
  let tall = 0.18 inch
  sketch disc on xy {{ disc = circle(d: across) }}
  cap = extrude(disc, tall)
  soft = fillet(edges(cap.top, cap.sides), 0.06 inch)
  pocket = hole(cap.bottom, at: [0, 0], d: head, depth: 0.11 inch)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
}}''')
w('end_cap.part',f'''
partdown 3
part "Post cap" {{
  material "PLA"
  color "{AL}"
  made by print
  or made by print, material "PETG"
  // Covers the sharp cut end of a post
  param tall = 0.12 inch in 0.08..0.3 inch "Thickness"
  sketch plan on xy {{ plan = rect(1 inch, 1 inch, center: [0, -0.5 inch], corner: 0.06 inch) }}
  cap = extrude(plan, tall)
  // why: this peg pushes into the hole in the post's middle
  sketch peg_plan on cap.bottom {{ peg = circle(d: 0.19 inch, center: [0, 0.5 inch]) }}
  peg = extrude(peg_plan, 0.4 inch)
  soft = fillet(edges(cap.top, cap.sides), 0.05 inch)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
}}''')
w('corner_plate.part',f'''
partdown 3
part "Corner plate" {{
  {A6063}
  color "{AL}"
  bought
  designation "10 series flat 90 degree plate, four holes, about 3 x 3 in"
  // rough: a typical plate, not the maker's drawing
  param arm = 3 inch in 2..5 inch "Arm"
  let t = 0.188 inch
  sketch plan on xy {{ plan = polygon([[0, 0], [arm, 0], [arm, -1 inch], [1 inch, -1 inch], [1 inch, -arm], [0, -arm]], corner: 0.08 inch) }}
  plate = extrude(plan, t)
  leg_holes = hole(plate.top, at: [[0.5 inch, -1.45 inch], [0.5 inch, -arm + 0.5 inch]], d: 0.28 inch)
  rail_holes = hole(plate.top, at: [[1.45 inch, -0.5 inch], [arm - 0.5 inch, -0.5 inch]], d: 0.28 inch)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
  frame leg_bolts = axis(leg_holes, at: plate.top)
  frame rail_bolts = axis(rail_holes, at: plate.top, x: [0, 1, 0])
}}''')
w('small_bracket.part',f'''
partdown 3
part "Small bracket" {{
  {A6063}
  color "{AL}"
  bought
  designation "10 series inside corner bracket, two holes, 1 in (80/20 4119 or equal)"
  let t = 0.188 inch
  // why: holds the desk top down on its frame, and ties two tops to one rail
  sketch side on yz(-0.5 inch) {{ side = polygon([[0, 0], [1 inch, 0], [1 inch, -t], [t, -t], [t, -1 inch], [0, -1 inch]]) }}
  bracket = extrude(side, 1 inch)
  bolt_hole = hole(bracket.back.near([0, t, -0.56 inch]), at: [[0, 0.188 inch, -0.5 inch]], d: 0.28 inch)
  screw_hole = hole(bracket.top, at: [[0, 0.6 inch]], d: 0.2 inch)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
  frame bolt = place(origin: [0, t, -0.5 inch], z: [0, 1, 0], x: [0, 0, 1])
}}''')
w('foot.part',f'''
partdown 3
part "Leveling foot" {{
  material "zinc-plated steel" (density: 7850 kg/m3)
  color "#55595d"
  bought
  designation "Leveling foot, 1/4-20 stud, about 1 1/2 in wide"
  param tall = 1 inch in 0.6..2 inch "Height"
  sketch half on xz {{ half = polygon([[0, 0], [0.75 inch, 0], [0.75 inch, 0.2 inch], [0.3 inch, 0.45 inch], [0.3 inch, tall], [0.095 inch, tall], [0.095 inch, tall + 0.7 inch], [0, tall + 0.7 inch]]) }}
  foot = revolve(half, axis: y)
  frame head = place(origin: [0, 0, tall], z: [0, 0, 1])
}}''')
w('desk_top.part',f'''
partdown 3
part "Desk top" {{
  // The wood in the room: finished walnut, sold in these lengths so nothing needs cutting
  material "Engineered walnut butcher block" (density: 38 lb/ft3, modulus: 1000000 psi, yield: 3000 psi, ultimate: 5000 psi)
  color "{WAL}"
  bought
  designation "Finished engineered walnut countertop, {{length:inch}} x {{depth:inch}} x 1 1/2 in"

  param length = 72 inch in 36..96 inch "Length"
  param depth = 25 inch in 20..30 inch "Depth"
  param thick = 1.5 inch in 0.75..2 inch "Thickness"

  sketch plan on xy {{ outline = rect(length, depth, corner: 0.1 inch) }}
  board = extrude(plan, thick)
  frame under = place(origin: [0, 0, 0], z: [0, 0, 1])
}}''')
t=open('/home/claude/kit606_project/tv_mount.part.txt').read()
for a,b in (("  // why: the plate sits between two rails and reaches two studs, so the TV hangs to one side of it","  // why: the TV hangs over a post, so its plate slides over to reach that stud and the next one"),
 ('let lag_mid = off - 6.1 inch','let lag_mid = off - 8 inch')):
    assert a in t,a; t=t.replace(a,b)
w('tv_mount.part',t)

# ---- assemblies
def asm(n,t,body): w(n+'.asm',f'partdown 3\nassembly "{t}" {{\n{body.strip(chr(10))}\n}}')
def put(name,use,x,y,z,frame,o='z: [0, 0, 1]'):
    return f'  use {name} = {use}\n  frame {name}_at = place(origin: [{x}, {y}, {z}], {o})\n  joint {name}_fix = fixed({name}_at, {name}.{frame}, same_way: true)\n'
def bolts(owner,n,sets,part='part("bolt.part"'):
    return ''.join(f'  use {owner}_{s} = {part}, copies: {n})\n  joint {owner}_{s}_fix = fixed({owner}.{s}, {owner}_{s}.seat, same_way: true)\n' for s in sets)
def post(n,x,length,screws):
    o=put(f'post_{n}',f'part("post.part", length: {length}, screws: {screws})',x,0,'foot','foot')
    o+=f'  use screws_{n} = part("wall_screw.part", copies: {screws})\n  joint screws_{n}_fix = fixed(post_{n}.seats, screws_{n}.seat, same_way: true)\n'
    o+=f'  use caps_{n} = part("screw_cap.part", copies: {screws})\n  joint caps_{n}_fix = fixed(post_{n}.seats, caps_{n}.seat, same_way: true)\n'
    o+=put(f'top_{n}','part("end_cap.part")',x,0,f'foot + {length}','seat')
    return o
def sh(name,kind,x,z):
    s=0.09 if kind=='panel' else 0.08
    return put(name,f'part("{kind}_shelf.part", width: bay - 1.12 inch, depth: deep)',x,0,z,'seat')+bolts(name,2,['left_bolts','right_bolts'],f'part("bolt.part", grip: {s+.06+.088:g} inch, washer: 0.05 inch')
SZ='''  // why: every post lands on a stud, and studs are 16 in apart
  param bay = 32 inch in 16..36 inch "Post to post"
  // why: starts just above the baseboard
  param foot = 4.5 inch in 0..12 inch "Posts above the floor"
  param deep = 12 inch in 6..16 inch "Shelf depth"
'''
b=SZ+'''  param tall = 78 inch in 48..96 inch "Post length"
  param row_1 = 46 inch in 40..54 inch "Low row"
  param row_2 = 59 inch in 50..68 inch "Middle row"
  // why: about as high as you can reach over the desk, so keep light things here
  param row_3 = 72 inch in 62..80 inch "Top row"
'''
for i in range(3): b+=post(i+1,f'{i} * bay' if i else '0','tall',6)
for i,c in enumerate('ab'):
    x=f'{i+.5:g} * bay'
    b+=sh(f'low_{c}','slim',x,'row_1')+sh(f'mid_{c}','panel',x,'row_2')+sh(f'high_{c}','slim',x,'row_3')
b+='  frame first = place(origin: [0, 0, 0], z: [0, 0, 1])\n'
asm('desk_wall','Shelves over the desk',b)
b=SZ+'''  // why: ends level with the top of the TV
  param tall = 58.5 inch in 40..96 inch "Post length"
  // why: this one stops under the TV
  param short = 20 inch in 16..26 inch "Post under the TV"
  param row_1 = 8 inch in 6..12 inch "Bottom row"
  // why: records stand on the row below with room to spare
  param row_2 = 24 inch in 22..26 inch "Second row"
  // why: nothing is higher than this, so the fire alarm on this wall stays clear
  param row_3 = 42 inch in 36..46 inch "Third row"
'''
b+=post(1,'bay','short',3)
for i in (2,3,4): b+=post(i,f'{i} * bay','tall',5)
for i,c in enumerate('abcd'):
    x=f'{i+.5:g} * bay'
    b+=sh(f'low_{c}','panel',x,'row_1')+sh(f'mid_{c}','slim',x,'row_2')
b+=sh('high_c','panel','2.5 * bay','row_3')+sh('high_d','panel','3.5 * bay','row_3')
b+='  frame first = place(origin: [0, 0, 0], z: [0, 0, 1])\n'
asm('media_wall','Shelves around the TV',b)
# leg frame, in the plane of X and Z, centred on x=0,y=0
def leg_frame(name,title,two):
    b='''  param high = 27.5 inch in 24..34 inch "Height"
  param span = 21 inch in 14..40 inch "Leg to leg"
  let foot = 1 inch
'''
    RL='z: [1, 0, 0], x: [0, 1, 0]'
    for s,x in (('left','-span / 2'),('right','span / 2')):
        b+=put(f'{s}_foot','part("foot.part")',x,0,'foot','head')
        b+=put(f'{s}_leg','part("bar.part", length: high - foot)',x,0,'foot','foot',f'z: [0, 0, 1], x: [0, {-1 if s=="left" else 1}, 0]' if two else 'z: [0, 0, 1]')
    b+=put('rail','part("bar.part", length: span - 1 inch)','-span / 2 + 0.5 inch',0,'high - 0.5 inch','foot',RL)
    # plates sit on the +Y side. Their z looks along +Y, so x runs toward -X
    b+=put('right_plate','part("corner_plate.part")','span / 2 + 0.5 inch','0.5 inch','high','seat','z: [0, 1, 0], x: [-1, 0, 0]')
    b+=put('left_plate','part("corner_plate.part", mirror: yz)','-span / 2 - 0.5 inch','0.5 inch','high','seat','z: [0, 1, 0], x: [-1, 0, 0]')
    b+=bolts('right_plate',2,['leg_bolts','rail_bolts'],'part("bolt.part", grip: 0.276 inch, washer: 0.01 inch, long: 0.5 inch').replace(', copies',', copies')
    b+=bolts('left_plate',2,['leg_bolts','rail_bolts'],'part("bolt.part", grip: 0.276 inch, washer: 0.01 inch, long: 0.5 inch')
    
    if two:
        b+='  // why: this frame stands alone at the free end, so it has plates on both faces to stop it swaying\n'
        b+=put('right_back','part("corner_plate.part", mirror: yz)','span / 2 + 0.5 inch','-0.5 inch','high','seat','z: [0, -1, 0], x: [1, 0, 0]')
        b+=put('left_back','part("corner_plate.part")','-span / 2 - 0.5 inch','-0.5 inch','high','seat','z: [0, -1, 0], x: [1, 0, 0]')
        for n in ('right_back','left_back'): b+=bolts(n,2,['leg_bolts','rail_bolts'],'part("bolt.part", grip: 0.276 inch, washer: 0.01 inch, long: 0.5 inch')
    b+='  frame seat = place(origin: [0, 0, high], z: [0, 0, 1])\n  frame floor = place(origin: [0, 0, 0], z: [0, 0, 1])\n'
    asm(name,title,b)
leg_frame('leg_frame','Desk leg frame',False)
leg_frame('end_frame','Elbow end frame',True)
b='''  // Three walnut tops make one desk: along the main wall, under the windows, and an elbow into the room
  param high = 27.5 inch in 24..34 inch "Underside height"
  // Just past the corner column
  param start = 17.2 inch in 0.5..40 inch "Start from the window wall"
  // The first post, measured from the window wall, and the spacing between posts
  param first = 22 inch in 1..60 inch "First post"
  param bay = 32 inch in 16..36 inch "Post to post"
  param long = 72 inch in 48..96 inch "Length along each wall"
  param elbow = 48 inch in 36..72 inch "Elbow length"
  param deep = 25 inch in 20..30 inch "Desk depth"
  // why: the posts stand out 1 in from the wall, and cables drop down behind
  let back = 1.2 inch
  let seam = back + deep + 0.05 inch
  let far = start + long
'''
b+=put('main_top','part("desk_top.part", length: long, depth: deep)','start + long / 2','-back - deep / 2','high','under')
b+=put('window_top','part("desk_top.part", length: long, depth: deep)','0.6 inch + deep / 2','-seam - 0.05 inch - long / 2','high','under','z: [0, 0, 1], x: [0, 1, 0]')
b+=put('elbow_top','part("desk_top.part", length: elbow, depth: deep)','far - deep / 2','-seam - 0.05 inch - elbow / 2','high','under','z: [0, 0, 1], x: [0, 1, 0]')
fr=[('window_near','0.6 inch + deep / 2','-seam'),('window_far','0.6 inch + deep / 2','-seam - long + 8 inch'),('elbow_near','far - deep / 2','-seam'),('elbow_far','far - deep / 2','-seam - elbow + 8 inch')]
b+='  // why: the two near frames sit right under the joints, so each carries both tops there\n'
for n,x,y in fr: b+=put(n,f'assembly("{"end" if n=="elbow_far" else "leg"}_frame.asm", high: high)',x,y,0,'floor')
def brk(n,x,y,side):
    o='z: [0, 0, 1], x: [1, 0, 0]' if side>0 else 'z: [0, 0, 1], x: [-1, 0, 0]'
    yy=f'{y} + 0.5 inch' if side>0 else f'{y} - 0.5 inch'
    return put(n,'part("small_bracket.part")',x,yy,'high','seat',o)+bolts(n,1,['bolt'],'part("bolt.part", grip: 0.276 inch, washer: 0.01 inch, long: 0.5 inch').replace(', copies: 1','')
W='0.6 inch + deep / 2'; EL='far - deep / 2'
b+=brk('tie_1',W+' + 6.5 inch','-seam',1)+brk('tie_2',W+' - 6 inch','-seam',-1)+brk('tie_3',W+' + 6 inch','-seam',-1)
b+=brk('tie_4',EL+' - 6 inch','-seam',1)+brk('tie_5',EL+' + 6 inch','-seam',1)+brk('tie_6',EL+' - 6 inch','-seam',-1)+brk('tie_7',EL+' + 6 inch','-seam',-1)
yw='-seam - long + 8 inch'; ye='-seam - elbow + 8 inch'
b+=brk('tie_8',W+' - 6 inch',yw,1)+brk('tie_9',W+' + 6 inch',yw,1)+brk('tie_10',EL+' - 6 inch',ye,1)+brk('tie_11',EL+' + 6 inch',ye,1)
b+='  // The back of the main top rests on arms bolted to the wall posts. That also ties the whole desk to the wall\n'
for n,x,m in (('arm_1','first + 0.505 inch',''),('arm_2','first + bay + 0.505 inch',''),('arm_3','first + 2 * bay - 0.505 inch',', mirror: yz')):
    b+=put(n,f'part("desk_arm.part"{m})',x,0,'high','seat')+bolts(n,2,['bolts'],'part("bolt.part", grip: 0.276 inch, washer: 0.01 inch, long: 0.5 inch')
b+='  frame corner = place(origin: [0, 0, 0], z: [0, 0, 1])\n'
asm('corner_desk','Corner desk',b)
m='''  // The main wall is the back wall, and the windows are on the left. Everything is measured from that corner.
  // why: the column in the corner sticks out about this far along the main wall. Measure yours
  param column = 16.6 inch in 0..36 inch "Corner column"
  // why: slide the whole run until every post sits on the middle of a stud
  param first = 22 inch in 1..60 inch "First post"
  param bay = 32 inch in 16..36 inch "Post to post"
  param screen = 49 inch in 44..60 inch "Middle of the TV"

'''
m+=put('over_desk','assembly("desk_wall.asm", bay: bay)','first',0,0,'first')
m+=put('media','assembly("media_wall.asm", bay: bay)','first + 2 * bay',0,0,'first')
m+=put('desk','assembly("corner_desk.asm", start: column + 0.6 inch, first: first, bay: bay)',0,0,0,'corner')
m+='  // The TV hangs over the short post. Its mount screws to that stud and the one beside it\n'
m+=put('tv_mount','part("tv_mount.part")','first + 3 * bay',0,'screen','middle')
asm('main','Modular wall shelving',m)
keep={f'{x}.part' for x in 'post bar panel_shelf slim_shelf desk_arm bolt wall_screw screw_cap end_cap corner_plate small_bracket foot desk_top tv_mount'.split()}|{f'{x}.asm' for x in 'desk_wall media_wall leg_frame end_frame corner_desk main'.split()}
gone=[]
for f in glob.glob(P+'*.part.txt')+glob.glob(P+'*.asm.txt'):
    n=os.path.basename(f)[:-4]
    if n not in keep: os.remove(f); gone.append(n)
print('gone',gone)

# New parts: rules on top of SPEC.md

These are our own designs, not Groma's: `"groma": null`, `"original": true`. SPEC.md still applies (axes, wall and post sizes, tipping rule, plain wording, no ratings, no "safe").
They must be fun, clearly different from each other, and really work as drawn: moving parts move, printed parts print, things come off again.

## Hardware first
PT's rule: reach for standard hardware before a laser shop, even if it takes more design work. Work down this list and stop at the first that does the job:
1. A bought thing that already does it (hanger, hook, mount, bracket, shelf), fixed to a post or a bar.
2. Store lumber, conduit, dowel and T-slot bar, cut with a saw and drill, on bought brackets.
3. A printed piece where the shape matters.
4. A laser-cut piece, only for what is left. Keep it flat and small, and say in `notes` why nothing above works.
Paint at home, not powder coat. Shared pieces, brackets and boards are in lib/build_store.py. Board materials are pine-1x2 to pine-1x12 with `length_in`. When a custom part has a cheaper store version, add it to hardware-first.json.

## Frame
- Spanning parts use the bolt-on frame: post front face at y = -0.25, side slot centre at y = +0.25, outside width bay - 1.12 in, two bolts an end. Make 32 and 37 in sizes unless the idea only suits one; 24 is welcome.
- Parts on one post: size key "one". Bolt to the front slot (post centred on x = 0, front face at y = 0, part in front at y < 0) or a side slot. Say which in `notes`.
- Rail parts clip over our rail exactly like Groma's (see parts such as key-shelf). fit "rail".
- fit is bolt-on, one-post, rail or as-is. Use check_native for bolted spans, or your own equal check for others.
- Two T-slot bars in a frame join with corner-bracket-10s. Bars: material "bar-1010", give `length_in`.

## Files
- Save every piece in its ASSEMBLED position, all in one frame. A repeated piece adds "at": [[dx,dy,dz], ...] in inches, one for each copy (the first is usually [0,0,0]).
- Optional "color": "#rrggbb" on a file, "shown": false for a spare. A moving piece may add "moves": {"axis": [x,y,z], "about": [x,y,z], "from": deg, "to": deg} or {"slide": [dx,dy,dz]}.
- Bought things (balls, bearings, motors, magnets, cord) go in `hardware` with a clear id and "bought_as": a plain description a person can search for. Do not model them as made files; a simple stand-in may be saved with material "bought".
- Keep each STEP under 1.5 MB and each part under about 12 distinct files. Simplify teeth, threads and patterns.

## Materials
steel-0.075, steel-0.12, steel-0.188, al5052-0.09, al5052-0.125, plywood-0.5, plywood-0.75, acrylic-0.125, acrylic-0.22, rod-steel-0.25, bar-1010, print-petg, print-pla, bought.
Printed files also give "grams" (solid volume x 1.27 g/cm3 x fill, state fill in notes) and "print_in" [x,y,z]. Each must fit a 250 mm cube (Bambu P1S), have a flat side to print on, walls of 1.2 mm or more, and avoid large unsupported overhangs. Split bigger ones with a real joint. Use 0.3 mm clearance for sliding fits, 0.2 for press fits.
Sheet metal: inside bend radius about the sheet thickness, relief at corners, holes at least 2.5 sheets from a bend, flat blank under 36 x 24 in where possible.
If sheet metal is needed at all, prefer 0.090 in 5052, plywood and prints over 3/16 steel: it is cheaper and lighter.

## Hard limits
- Nothing a person climbs, sits, hangs or swings on. Nothing for babies. No mains wiring: low-voltage bought supplies only. No naked flames, except in the candle holder, which PT asked for: metal only near the flame, with its clearances in the warning. Knives and glass must be held well.
- Pets: say the animal's weight you designed around, that it is untested, and what stops tipping.
- Small balls, magnets and pinch points get a `warning`. So does anything loaded past 13.95 in from the wall (post face 1.7 in from the wall).

## Checks, in `check`
valid solids, no overlap with posts, no overlap between pieces, moving parts tested at 3 or more positions through their travel, printed pieces fit the bed. "ok" is true only if all pass. Numbers that matter to the idea (a ball fits its track, a slope is steep enough, gears mesh at the right centre distance) go in too.
`tag`: one short playful line for the site. `line` stays a plain description.
Groups: play, music, plants-pets, kinetic, kitchen, workshop, hideaway, entry, everyday, gear (or an existing group).
`kind`: "mount" if it holds, hangs or carries something, "contraption" if it is a whole gadget, game, toy or display set. The website lists the two apart. Parts with no `kind` are mounts unless contraptions.json names them. Shared helpers for new parts are in lib/kit.py.

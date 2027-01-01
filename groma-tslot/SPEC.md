# Groma parts on 1 in T-slot: shared rules

Source: github.com/callil/groma, commit 722ccd3 (parts version 1.5), CERN-OHL-S v2. Changed parts here stay under that licence.
Nothing here has been built or load tested. Never state a weight rating or call a part safe. Say what was checked, by what.

Standard hardware comes before custom-cut parts: see "Hardware first" in NEW-PARTS.md.

## Our side (design B)
- 1 x 1 in, 10 series, four slots, 1/4-20 hardware (TNUTZ EX-1010). The profile in the repo is approximate.
- Posts 32 in apart over the desk and 37 in apart by the TV. 24 and 16 in bays are allowed for new builds.
- Post front face is 1.7 in from the wall. Floor bars end 14.95 in from the wall. Front feet are centred 13.95 in from the wall. Anything loaded further out than that is a tipping concern and MUST carry a `warning`.
- The desk is separate. The wall leans on bumpers with anti-tip tethers.

## Two ways to fit
1. **bolt-on**: the hooks come off and the end panels carry back beside the posts to the side slots. Outside width = bay - 1.12 in. The post's front face is at y = -0.25, slot centre at y = +0.25. Two bolts an end. Preferred for anything that spans a bay.
2. **hook-strip**: the Groma part is used UNCHANGED on our slotted strip, which bolts to the front of each post (`hook_strip()` in lib/tslot.py; the post's face is at y = +0.188, so the part stands 0.438 in further forward). A double-column strip on posts 32, 24 or 16 in apart matches Groma's bays exactly. It does not fit 37 in bays.
Rail parts (they clip over Groma's level rail) use the **rail** adapter: a horizontal strip on a T-slot bar or on the hook strips. A part that needs neither (a loose accessory) is **as-is**.
If a part cannot sensibly be converted, say why in `notes` and give the adapter route. Do not force it.

## Using the library
lib/tslot.py: load, save, strip_hooks, resize, add_tabs, check_native, hook_strip, post, overlap, bounds. Read it first; lib/try_two_way.py is a worked example. Do not edit it: if you find a bug, report it, and put your own helpers in your own build script, `lib/build_<your-area>.py`. That script must regenerate all your output from the Groma folder given as argv[1]. Record what you changed on each part.
Holes, cutouts, folds and lips must survive the conversion. resize() takes out plain section only. Where cutouts leave none, choose another method (move the cutouts, rebuild the part) and say so.
Tabs must stay flat with the end panel, so the blank still unfolds. Each end tab needs two bolts at least 2 in apart where the panel is tall enough. If not, say so.
Render at least a few of your parts and LOOK at them; numbers alone miss silly shapes.

## Output, one folder and one catalog file for each part
- parts/<slug>/<slug>-<bay>-in.step (more pieces: <slug>-<piece>[-<bay>-in].step). Millimetres, Groma axes.
- catalog/<slug>.json:
{
 "slug": "two-way-shelf", "name": "Two-way shelf", "group": "shelves|storage|desk|screens|lights|rail|bars|corners|adapters",
 "line": "One plain sentence: what it does.",
 "groma": "two-way-shelf" or null (a new part), "fit": "bolt-on|hook-strip|rail|as-is|adapter",
 "also_fits": ["hook-strip"],
 "material": "Mild steel, 3/16 in", "process": "laser cut, 4 bends, zinc plated",
 "changes": ["What changed from Groma's file, in plain words"],
 "warning": null or "text", "notes": null or "text",
 "sizes": {"32": {"files": [{"path": "parts/two-way-shelf/two-way-shelf-32-in.step", "qty": 1, "source": "ours|groma",
    "material": "steel-0.188", "blank_in": [w, h], "bends": 4, "holes_tapped": 0, "countersinks": 0, "weight_lb": 16.8}],
    "size_in": [w, d, h], "front_from_wall_in": 10.3,
    "hardware": [{"id": "bolt-1/4-20x3/8+nut", "qty": 4}], "check": {...the check result, "ok": true}}}
}
Use "one" as the size key when there is only one size. material ids: steel-<thickness>, al5052-<thickness>, wood-ash-0.75, rod-steel-0.625, glass-0.25, bought. blank_in is the flat blank before bending, estimated from the folded sizes. For unchanged Groma files use source "groma" and path "groma/parts/...", copying the file is not needed. Costs are NOT written here: the cost agent adds costs.json.
Hardware ids in use: bolt-1/4-20x3/8+nut (0.09 sheet), bolt-1/4-20x1/2+nut (3/16 and 1/4 plate), bolt-1/4-20x3/4+nut (strip and spacer), corner-bracket-10s, bar-1010-per-in. Add others with a clear id.
Bolt length rule: metal under the head + 0.097 in slot lip + nut, and not over 0.33 in into the slot.

## Working rules
Work only in the files your brief names. No git commands that change anything, no pushing, no installs outside the shared venv. Groma's clone is read only. Keep each command under about 90 s: split big jobs by part, use at most 3 processes. Plain, short wording.

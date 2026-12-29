# Notes from the four shelving builds

Generator: gen/gen.py (model) and gen/tabs.py (Try it, What it costs). Run `python -I gen.py <D|A|B|C> <root>/project all`.
gen/files.py prints the save list for a root. gen/counts-<V>.json and gen/cost-<V>.json hold the part counts and cost lines.

## Gotchas
- A cost row's name plus value must fit 30 characters, or the build rejects the tab. tabs.py asserts it.
- Printed parts need `made by print(walls: 3, infill: 20)`, or Try it warns that it cannot weigh them.
- Loose props must not start inside a fixed prop. The pliers and the parts drawers did, by 4 mm.
- An "expect" of "X on desk.jut_top" fails if X also rests on a prop such as the mat.
- The artifacts' base version moved between the handoff and the first save. Call list_files and use the version it returns.
- The type's cli.mjs listed in the artifact has a different SHA-256 from the local copy the launcher verifies. The local copy is the one the launcher was made for.

## Status
- D: finished, version 1798576357-e5c2, About $2,193.
- A: finished, version 1798576781-98a6, About $752. Boards are 11.3 in deep, not 11.9: at 11.85 two sheets gave only 14 boards.
- The type moved to release 175e-de83 mid-job. New cli.mjs is in kernel-de83/artifact-type, checked against the checksum in the type instructions. The new launcher path is in gen/launcher.txt. The old launcher and cad-9723/artifact-type were left as they were.
- B: finished, version 1798577098-a1ca, About $1,489. The printed seam strips had to be level with the shelf tops (0.75 in), or their washers cut into the shelves.
- The type moved a second time, to release 175e-dff5. Kernel in kernel-dff5/artifact-type, launcher path in gen/launcher.txt. Its guides ask for "format": "4.162" in new tabs. D and A were saved with 4.161 under the earlier releases.
- C: finished, version 1798577674-4a92, About $1,433. Built clean first time. Tray tops now have 0.3 in rounded corners (rect corner: on the deck sketch works with the four flanges).
- Follow-ups from the coordinator, in order: (1) revise B: BOAXEL shelves low (8 and 24 in rows, 8 shelves, 14 in arms), trays over the desk and on the 42 in row (8 trays, 11 in arms); check floor bars reach the deepest shelf; (2) run design.finish once on D and on A with the newest launcher and change nothing if clean; (3) final report.
- B revised and saved as 1798577973-92f1, About $1,425 (1424.50). BOAXEL stand-in corrected to its listed 15.75 in depth (was 15), so its front is 17.5 in from the wall; floor bars lengthened 16 -> 18 in (tips 18.7 in, front feet centred 17.7 in from the wall). Arms: 12 at 11 in, 10 at 14 in. 10 seam strips. Room props now shift per row (YS in tabs.py).
- D and A: design.finish run once each with the dff5 launcher. Both clean, no word about migrating, upgrading or anything out of date, and every project file kept its checksum, so nothing was saved. Their tabs stay at format 4.161.
- gen.py.bak-b1 and tabs.py.bak-b1 are the generator as it was before the B revision (BOAXEL over the desk, 16 in floor bars, square tray top corners).
- All four finished. Final versions: D 1798576357-e5c2, A 1798576781-98a6, B 1798577973-92f1, C 1798577674-4a92.

## B redesign, bought steel shelf plus three folded shelf kinds (saved 1798582247-5207)
- Launcher for release 175e-f1d5: path is in gen/launcher.txt (checksum taken from the type instructions and verified).
- Generator state before this job: gen.py.bak-b2, tabs.py.bak-b2, and backup-b-92f1/project (B as saved at 92f1). gen.py.pre-b5 is the state one step before the display-shelf corner rounding.
- One-off patch scripts kept for the record: patch_b3.py (the redesign), patch_b4.py (cost notes cut to 300 letters), patch_b5.py (display shelf corners). Do not run them again.
- B now: desk bays 32 in (posts 22, 54, 86), media bays 37 in (posts 86, 123, 160, 197) through main param `wide`. Post lengths 77.25 / 53.25 / 25.25 in. Floor bars FB = 14.25 in (set in both gen.py and tabs.py).
- Folded shelves in B reuse the D shelf() writer with slot = OFF + 0.5. pot_shelf = panel shelf plus three holes. display_shelf and steel_shelf are written by parts_B().
- A flange off `back.side(left)` of a leaning flange works, and takes `inset:`; a yz cut trims both side panels at once.
- A card shows at most 300 letters of a row note; model.build warns when one is cut off, design.finish does not.
- D and A saved tabs carry format 4.161; the generator now writes 4.162. Content is otherwise identical (checked by regenerating into a temp folder). C is identical byte for byte.
- Try it for B: things on the old tray rows are moved through BMAP in tabs.py or left out; records and pots are fixed props.

## B cost tab, shop prices (saved 1798583403-8551)
- The three made shelves now carry SendCutSend's online prices for their STEP files (exported to quote/*.step with model.export, only: <part>.part): base 86.27, pot 86.13, display 77.50 each at two pieces, 0.090 in 5052 H32, deburred, four bends, shipping free, before tax. Set in tabs.py (V == 'B'); the old estimate code is in tabs.py.bak-b6. One-off patch: patch_b6.py, do not run again.
- B total is now 1261.14 (1180.98 without the jut). model.build clean after the change. Only costs.tab.txt changed.
- kernel-f1d5 now also holds v3/kernel/piece-4.txt and piece-5.txt, which model.export needed.

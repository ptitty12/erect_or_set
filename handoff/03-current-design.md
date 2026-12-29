# The current design

Pictures are in `pictures/current/`. Distances along the main wall are measured from the window wall, on the left.

## Layout

**Over the desk**
- Three 78 in posts, at 22, 54 and 86 in.
- Two bays of three shelves:

| Height | Shelf |
|---|---|
| 46 in | Slim |
| 59 in | Side panel |
| 72 in | Slim |

**Around the TV**
- One 20 in post under the TV, at 118 in.
- Three 58.5 in posts, at 150, 182 and 214 in. Their tops end level with the top of the TV.
- Four bays:

| Height | Shelf | Bays |
|---|---|---|
| 8 in | Side panel | All four |
| 24 in | Slim | All four |
| 42 in | Side panel | The last two |

- The middle of the TV is 49 in up, over the short post.
- A fire alarm sits at about 166-170 in along and 75-81 in up. Nothing is higher than the posts there, so it stays clear.

**Corner desk**
- Three walnut tops, 25 in deep: 72 in along the main wall, 72 in under the windows and a 48 in elbow into the room. The underside is 27 1/2 in up.
- It stands on four T-slot leg frames, and three arms bolted to the wall posts hold up the back.
- It starts just past the corner column, drawn at 16.6 in wide from the photo.

All post feet are 4 1/2 in above the floor.

## Parts

| Part | Qty | What it is |
|---|---|---|
| Wall post | 7 | 80/20 1003. Smooth face to the room, through-drilled 17/64 in for wall screws |
| Side panel shelf | 8 | 30.88 x 12 in, 0.090 in 5052 aluminum. Ends fold up 6 in, front and back fold down 1 in |
| Slim shelf | 8 | 30.88 x 12 in, 0.080 in 5052 aluminum. Ends fold down, 3.2 in deep only near the wall |
| Desk arm | 3 | 0.187 in 5052 aluminum, 10 in long, 4 in tall at the wall. One is mirrored |
| Leg frame | 4 | Two 26 1/2 in legs, a 20 in rail, corner plates and leveling feet. The elbow's free end has plates on both faces |
| Shelf bolt and nut | 64 | 1/4-20 x 3/8 in with a washer and slide-in nut, four to a shelf |
| Bracket bolt and nut | 57 | 1/4-20 x 1/2 in, no washer, for 3/16 in parts |
| Wall screw | 36 | 1/4 x 2 7/8 in structural. About 1 3/8 in goes into the stud |
| Small bracket | 11 | 80/20 4119. Holds the tops down and ties them together |
| Caps | 43 | Printed: 36 screw caps and 7 post caps |

The model has 271 bodies, weighs about 272 lb and showed no overlapping parts.

**How a shelf attaches:** its folded ends sit against the sides of two posts. Two bolts at each end go through the metal into nuts in the post's side slot. There is no separate bracket. Two neighboring shelves use opposite slots of the post they share.

## Load checks

These are computer estimates of one part at a time. They hold each bolt hole as if the bolt fills it, and they leave out bolts slipping, repeated loads and the wall.

| Test | Load | Margin | Target | Bends |
|---|---|---|---|---|
| Side panel shelf | 50 lb, spread | 3.5x | 3x | 0.09 in |
| Slim shelf | 30 lb, spread | 4.0x | 3x | 0.08 in |
| One desk arm | 150 lb, spread | 2.25x | 2x | 0.05 in |

Earlier tries that missed the target:

| Part | Change | Margin |
|---|---|---|
| Side panel shelf | 0.063 in | 1.6x |
| Slim shelf | 0.063 in | 2.3x |
| Side panel shelf | 0.080 in with 1 1/4 in folds | 2.8x |
| Desk arm | 1/8 in thick | 0.65x |

Trying 0.080 in with 1 1/2 in folds gave 2.7x, so deeper folds don't help.

## Not checked

- Wall screws pulling out, beyond a rough hand estimate.
- Bolts slipping in the slots.
- The leg frames swaying, beyond a rough hand estimate.
- The desk tops as veneered particle board. See below.
- Whether the shop can make every fold as drawn. The corner notches and bend radius are guesses.
- A TV mount's real thickness against the 1 in posts.

## Known problems

1. **Desk tops.** Listed at 74 in long and made of particle board under a hardwood layer. The drawing uses 72 in and solid butcher block (stiffness 1,000,000 psi). Redo the desk's lengths, its 64 in window span, and the #10 x 1 1/4 in screws that hold the tops down.
2. **Friction only.** Only tight bolts stop a shelf from sliding down. A small stop under each end would add a backup.
3. **Studs.** Test-drill first. These screws won't hold in steel studs.
4. **Room sizes.** The column, the wall length, the fire alarm and the furniture all come from one photo.
5. **Stand-ins.** The typewriter, split-flap display, TV and other objects are simple shapes, not Pat's real ones. Nobody has measured them.

## Shop files

| File | Use |
|---|---|
| `side-panel-shelf.step`, `slim-shelf.step` | Folded parts with true bends, ready to upload for a quote |
| `desk-arm.step`, `desk-arm-mirrored.step` | Two of the first, one of the second |
| `printed-caps-bambu.3mf` | All 43 caps laid out for a 256 mm bed |
| `screw-cap.stl`, `post-cap.stl` | The same caps, one of each |
| `whole-room-assembly.step` | The entire design for other CAD programs |

STEP and STL files are in millimeters. Measure a real wall screw's head before printing the screw caps, since they are drawn for a 0.57 in head.

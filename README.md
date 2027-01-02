# Shelving wall and corner desk

A free-standing shelving wall with a corner desk, built from 1 in T-slot aluminum. It is meant to be a reasonably cheap, customizable replacement for the Vitsoe 606.

**Nothing here has been built or load tested.** Have someone qualified check the design before you build or load it.

![The design in the room](design/room.png)

## Where it stands (January 2, 2027)

There is one design, in [`design/`](design/). It costs about **$1,567**, before sales tax and most freight.

**Bought on January 1, 2027, from TNUTZ:** all 64 bars with their threads and counterbores, 36 end fasteners, 12 hidden anchors, 23 gussets, 22 brackets, 210 economy 1/4-20 nuts, a pack of 25 M6 nuts, and 130 flanged 1/4-20 x 1/2 in bolts.

**The bars cannot be changed or returned.** Every bar length, thread and counterbore is fixed now, so later changes have to fit round them.

[`design/order-list.csv`](design/order-list.csv) lists every part as Bought, To buy, Wait (with the reason) or Print. The website's room page shows the same list.

## What it is

| Where | Height | What | Count |
|---|---|---|---|
| Over the desk | 71.5 in | Pot shelf, three 5.5 in holes | 2 |
| Over the desk | 59 in | Open frame that can take a 30.6 x 10.5 in panel, material not chosen | 1 |
| Over the desk | 59 in and below | Filament rail with a pegboard under it | 1 |
| Over the desk | 46 in | Display shelf, 15 degree lean | 2 |
| Round the corner column | 29.5 to 77.5 in | White pegboards on their own three posts | 3 |
| Below the TV | 8 and 24 in | Tri-Boro S1236 steel shelf, 36 x 12 in | 4 |
| Right of the TV | 24 to 84 in | Wall drawing machine, a 48 x 60 in sheet, already owned | 1 |

The desk has a main top, an elbow into the room, and a short return under the first window. All bars are 77, 65, 36, 26, 15, 12 or 6 in, cut square. Two 12 in arms and two 6 in bars are cut shorter at home, for the drawing machine.

## Measured in the room

| What | Size |
|---|---|
| Corner column, along the main wall | 17.15 in |
| Column to hallway | 206.75 in |
| Wood studs | about 16 in apart, the first about 5.75 in from the column, give or take 1 in |
| First window | 31 1/8 in wide, starting 4 in from the corner |
| Fire alarm | 79.5 in up, its right edge 51 in from the hallway, 5 in wide |
| Baseboard | 0.7 in thick, so the posts stand 1 in off the wall |
| TV | Hisense 55A65H, listed at about 25 lb |

**Still to measure:** how far the column comes out (drawn 18.5 in, and it must be 18.75 or less), the height of the baseboard (under 7.5 in), the true width of one steel shelf (36 in or less), a pot against the 5.5 in hole, what goes on the display shelves, and the weight of the drawing machine (about 62 lb is a guess).

## Decisions so far

- The wall stands on the floor. Six small screws into studs, through sliding braces, are the only wall fixings.
- Metal only, apart from the plywood desk tops and the bought pegboard, and the drawing machine's own sheet.
- Shelves are a mix of types, and can be swapped.
- The drawing machine takes the place of the two shelves right of the TV. The guitar hanger, headphone perch, hoop and padded rest are out for now, and still in git at commit `8309ffb`.
- No acrylic over the desk. Its frame stays open until a panel is chosen.

## Before you build it

- **Six braces are meant to stop the wall tipping**, with one #10 x 2 in wood screw into a stud each. Hang no TV until all six hold.
- **The TV mount must be a fixed one.** Keep any TV under 60 lb.
- **Low shelves:** plan on no more than 110 lb each. That is a calculation, not a load test. Nobody should climb on them.
- **Bolt length matters.** A bolt that hits the bottom of the slot feels tight while the plate is loose. Add a washer if a plate moves.
- **Water and plugs.** Use pots with no drain holes, and lift them down to water.
- **A post can fall sideways** until shelves or a rail join it to the next one.
- **The drawing machine** is meant to stand on two short arms, held back by three stubs. Nothing may cover the fire alarm beside it: ask the building before hanging it. Its weights drop 18 in below it, so nothing goes underneath.

## Folders

| Folder | What is in it |
|---|---|
| `design/project/` | The 3D project: parts, assemblies, costs, build steps and load checks |
| `design/order-list.csv` | Everything to buy, and what is bought |
| `design/design.step`, `design/shop-files/` | The whole design, and the two shelves a shop bends, in millimeters |
| `groma-tslot/` | The catalog of shelves, hooks and mounts that fit this kind of bar |
| `website/` | The website: the catalog, and the design in the room |

## When something is bought or arrives

Change its Status in `design/order-list.csv` to Bought or Arrived, then run:

```
python -I design/update.py
```

That updates the website's room page and the 3D project's "What's bought" tab.

## Older designs

The earlier versions (A, B, C and D), the comparison page and the first design pack were removed in January 2027. They are still in git, at commit `f7f4279`.

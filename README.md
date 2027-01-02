# Shelving wall and corner desk

A free-standing shelving wall with a corner desk, built from 1 in T-slot aluminum. It is meant to be a reasonably cheap, customizable replacement for the Vitsoe 606.

**Nothing here has been built or load tested.** Have someone qualified check the design before you order, build or load it.

![Design B in the room](designs/B-stands-on-its-own/room.png)

## Where it stands (December 30, 2026)

Design B is the one going forward. It costs about **$1,713**, before sales tax and most freight.

| Where | Height | What | Count | Each |
|---|---|---|---|---|
| Over the desk | 71.5 in | Pot shelf, three 5.5 in holes | 2 | $86.13 |
| Over the desk | 59 in | Tinted acrylic shelf in a T-slot frame | 1 | $128.80 |
| Over the desk | 59 in and below | Filament rail with a pegboard under it | 1 | $37 |
| Over the desk | 46 in | Display shelf, 15 degree lean | 2 | $77.50 |
| Around the TV | 8 and 24 in | Tri-Boro S1236 steel shelf, 36 x 12 in, bought | 6 | $15.00 |
| Right of the TV | 57 to 77 in | Guitar cradle, headphone perch, mini hoop, padded rest | 1 of each | $113, $6, $46, $24 |

- **Seven posts** fill the main wall. The one behind the TV is 65 in long, and shows a few inches above the screen. The rest are 77 in.
- **Seven bar lengths:** all 53 bars are 77, 65, 36, 26, 15, 12 or 6 in, cut square. Where a bar could run past a joint, it does, so nothing needs an odd length.
- **What to order first:** [`order-list.csv`](designs/B-stands-on-its-own/order-list.csv) splits the skeleton (Now, about $1,193) from the laser-cut parts (Later, about $520).
- **The desk** has a main top, an elbow into the room, and a short return under the first window.
- **Made shelves:** SendCutSend's online prices at two pieces, in 0.090 in 5052 aluminum, deburred and bent, with free shipping. They are not a formal quote.

Every part, bar length and cost is in [`bom.csv`](designs/B-stands-on-its-own/bom.csv), and the CAD is [`design.step`](designs/B-stands-on-its-own/design.step). The website's room page shows it in 3D.

## Measured in the room (January 1, 2027)

| What | Size |
|---|---|
| Corner column, along the main wall | 17.15 in |
| Column to the hallway | About 207 in, not yet taped in one go |
| Studs, from the column | Wood, every 16 in from about 5.75 in |
| Studs the six braces use, from the column | 21.75, 53.75, 149.75, 165.75, and 197.75 in for two |
| Fire alarm | 5 in wide, 79.5 in up, from about 150 in past the column |
| First window | Starts 4 in past the column, 31 1/8 in wide |
| TV | 55 in, under 60 lb |
| Pot holes | 5.5 in, as drawn |

## Decisions so far

- The wall stands on the floor. Six small screws into studs, through sliding braces, are the only wall fixings.
- T-slot aluminum is the system, bought from TNUTZ. Other makers' shelves are fine if they adapt to it, but not if they need their own rails.
- Shelves are a mix of types, never all plywood. Being able to change them is the point.
- Bare aluminum is fine for now. The desk uses cheap plywood because it is a work desk.
- The white standing desk stays. The corner desk and jut are new. The desk also turns the corner at the left, across two thirds of the first window, and the standing desk keeps the space past that.

## Before you build it

- **Six braces are meant to stop the wall tipping.** They slide along rails to reach a stud, with one #10 x 2 in wood screw each. Hang no TV until all six hold. Without them, a pull of 5 to 15 lb at the top moves the frame in the calculations. The studs are wood, 16 in apart, found by their nails to about 1 in. Find each one's middle before drilling.
- **The TV, by calculation:** a 45 lb set uses about 12% of the published test load of its joints. Keep it under 60 lb.
- **Bolt length matters.** A bolt that hits the bottom of the slot feels tight while the plate is loose. Add a washer if a plate moves.
- **Low shelves:** plan on no more than 130 lb each, about a full row of records. Nobody should climb on them. That is a calculation, not a load test.
- **Water and plugs.** Use pots with no drain holes, and lift them down to water.
- **A post can fall sideways** until shelves or a rail join it to the next one.
- **The last post** ends about 1 1/2 in short of the hallway, if the wall is 207 in from the column. Tape that before ordering: under 206 in, the last bay must change. It stands on one foot, and needs both of its braces.
- **The padded rest** is an open stand meant for one unloaded, locked rifle. It is not a safe, and a child can climb the low shelves to reach it. Where children live or visit, use a locked cabinet. Its sizes are guesses until someone measures.
- **The hoop** is for a foam ball. Nobody should hang on it. Its rim is about 69 in up, so a tall person can walk into it.

## Still a guess

- The wall length, about 207 in from the column: added up from stud spacing, not taped.
- How far the corner column comes out from the main wall, drawn 18.5 in, and the baseboard, which must be under 0.7 in thick.
- The bought shelf's true width and bolt hole positions. Measure one before setting the 37 in post spacing.
- The display shelf's sizes.

## Known issues

- **Records are a tight fit** on the 46 in row. Lifting one over the lip leaves about 0.2 in under the shelf above.
- **The TV mount must be a fixed one.** A swing-arm mount would put the TV's weight in front of the feet.
- **The floor bars** stick out about 1.9 in past the low shelves, at toe height.
- **The acrylic shelf rails** run about 1.5 in past their arms, near head height over the desk. The front ends have soft printed tips.
- **The window corner of the desk** takes about 100 lb at its free corner by calculation. Do not sit or lean hard there.

## Folders

| Folder | What is in it |
|---|---|
| `designs/` | Four versions, each with its source files and pictures. B is current |
| `shop-files/` | STEP files for the three made shelves, in millimeters |
| `generator/` | Python that writes the parts, room scene and cost tab, plus part counts and working notes |
| `comparison/` | The page that compared the four versions side by side |
| `handoff/` | The earlier design pack: requests, history, research, load checks and older versions |

| Design | Cost | Idea |
|---|---|---|
| A, bare bones | about $752 | Cheapest: plywood boards on T-slot |
| **B, stands on its own** | about $1,713 | Free-standing, with mixed shelf types |
| C, folded steel mix | about $1,535 | Folded galvanized shelves |
| D, showpiece | about $2,193 | Best looking: folded aluminum |

The comparison page is older than these figures. It shows B at $1,425, an older version, and C at $1,433, which left out some bends. C's own cost file still has the lower figure.

## Using the files

- The `project/` folders are 3D Builds projects. The `.part.txt`, `.asm.txt` and `.tab.txt` files are plain text, and the `.mesh.txt` files are generated.
- To write a design's files again, run this from `generator/`. The folder must already exist. **Do not run it on B**: its files have since been edited past what the generator writes:

```
python -I gen.py C ../designs/C-folded-steel-mix/project all
```

- The handoff's README lists a room photo, a project brief and a Word document that are not in this public copy.

## Credits

The pot shelf and display shelf ideas come from [Groma](https://github.com/callil/groma), an open-source shelving system. The shelves here were drawn from scratch to bolt to T-slot posts, and no Groma files are included.

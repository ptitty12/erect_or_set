# Shelving wall and corner desk

A free-standing shelving wall with a corner desk, built from 1 in T-slot aluminum. It is meant to be a reasonably cheap, customizable replacement for the Vitsoe 606.

**Nothing here has been built or load tested.** Have someone qualified check the design before you order, build or load it.

![Design B in the room](designs/B-stands-on-its-own/room.png)

## Where it stands (December 29, 2026)

Design B is the one going forward. It costs about **$1,261** with the desk jut, or $1,181 without, before sales tax and most freight.

| Where | Height | Shelf | Count | Each |
|---|---|---|---|---|
| Over the desk | 72 in | Pot shelf, three 5.5 in holes | 2 | $86.13 |
| Over the desk | 59 in | Folded shelf with side panels | 2 | $86.27 |
| Over the desk | 46 in | Display shelf, 15 degree lean | 2 | $77.50 |
| Around the TV | 8 and 24 in | Tri-Boro S1236 steel shelf, 36 x 12 in, bought | 6 | $15.00 |

- **Made shelves:** SendCutSend's online prices for the files in `shop-files/`, at two pieces, in 0.090 in 5052 aluminum, deburred and bent, with free shipping. They are not a formal quote.
- **Bought shelves:** about $29 each once the arms and bolts are counted.

| Part of the build | Cost |
|---|---|
| Desk, jut and plywood | $268.43 |
| Posts and floor bars | $210.94 |
| Folded shelves | $175.02 |
| Pot shelves | $174.74 |
| Bought shelves and their arms | $173.36 |
| Display shelves | $157.48 |
| TV crossbar and mount | $76.72 |
| Tethers, pads and caps (estimate) | $24.45 |
| **Total** | **$1,261.14** |

## Next: more uprights

`designs/B-stands-on-its-own/uprights/` adds full-height posts to the right of the TV and legs for a short desk return under the first window. No shelves or desk rails yet. The new pieces are about $159, which adds about $94 to the total above because two of them replace shorter posts. They are not in the `project/` files or that total yet.

## Decisions so far

- The wall stands on its own floor bars. Anti-tip tethers are the only wall fixings.
- T-slot aluminum is the system, bought from TNUTZ. Other makers' shelves are fine if they adapt to it, but not if they need their own rails.
- Shelves are a mix of types, never all plywood. Being able to change them is the point.
- Bare aluminum is fine for now. The desk uses cheap plywood because it is a work desk.
- The white standing desk stays. The corner desk and jut are new. The desk also turns the corner at the left, across two thirds of the first window, and the standing desk keeps the space past that.

## Being worked on, not in these files yet

- A tinted acrylic shelf in a T-slot frame, a filament spool rail and a pegboard panel. These replace the two folded shelves at 59 in.
- One or two drawers under the desk, adapted from the [Groma drawer unit](https://github.com/callil/groma/tree/main/parts/drawer-unit).

## Still a guess

- The wall length, stud positions, TV size and pot size.
- The bought shelf's true width and bolt hole positions. Measure one before setting the 37 in post spacing.
- The display shelf's sizes.

## Known issues

- **Records are a tight fit** on the 46 in row. Lifting one over the lip leaves about 0.2 in under the shelf above.
- **The TV mount must be a fixed one.** A swing-arm mount would put the TV's weight in front of the feet.
- **The floor bars** stick out about 1.1 in past the low shelves, at toe height.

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
| **B, stands on its own** | about $1,261 | Free-standing, with mixed shelf types |
| C, folded steel mix | about $1,535 | Folded galvanized shelves |
| D, showpiece | about $2,193 | Best looking: folded aluminum |

The comparison page is older than these figures. It shows B at $1,425, before its shelves changed, and C at $1,433, which left out some bends. C's own cost file still has the lower figure.

## Using the files

- The `project/` folders are 3D Builds projects. The `.part.txt`, `.asm.txt` and `.tab.txt` files are plain text, and the `.mesh.txt` files are generated.
- To write a design's files again, run this from `generator/`. The folder must already exist:

```
python -I gen.py B ../designs/B-stands-on-its-own/project all
```

- The handoff's README lists a room photo, a project brief and a Word document that are not in this public copy.

## Credits

The pot shelf and display shelf ideas come from [Groma](https://github.com/callil/groma), an open-source shelving system. The shelves here were drawn from scratch to bolt to T-slot posts, and no Groma files are included.

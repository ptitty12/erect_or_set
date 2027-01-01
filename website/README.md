# Erect or Set website

Shows every part in `groma-tslot`: what it does, how it fits, what changed, what it costs, and its STEP files. It also has a small wall builder.

It is a changed copy of the [Groma website](https://github.com/callil/groma/tree/main/website), copyright 2026 github.com/callil, under AGPL v3 (see `LICENSE`).

## Run it

```
python -m http.server 8080 --directory website/site
```

## Refresh the data

After any change to `groma-tslot/catalog`, `parts` or `costs.json`:

```
python -I website/tools/build.py PATH_TO_GROMA_CLONE
```

Python needs `cadquery`. The first run takes about a minute, later ones are quicker. Parts come in two sets, mounts and contraptions: a catalog entry's `kind` decides, or `groma-tslot/contraptions.json` if it has none. It writes `site/data` and `site/models`, and lists anything it had to leave out. Commit both folders: the Docker build uses them as they are.

## The room page

`site/room/` shows the wall and desk in a model of a real living room. `room/viewer.js` is its source. To bundle it again, with `three@0.170` and `esbuild` installed:

```
esbuild room/viewer.js --bundle --minify --format=esm --outfile=site/room/room.js
```

`living-room.glb` is exported from a model of the whole home that is not in this repo. `design.step` and `bom.csv` are copies of the files in `designs/B-stands-on-its-own/`, and `make_bom.py` there writes the page's tables.

## What changed from Groma, December 2026

- New wall (`tools/scene.py`), T-slot posts, and our own plain props (`tools/props.py`).
- Parts, fits, costs and changes come from `groma-tslot`. New: `page.js` (part sheet, costs table, how it fits) and `design.js` (Design your own, written anew).
- Left out: the Groma name and logo, the room renders, the objects, books and records on its wall, the mailing list, the visit counter and the share image.
- `wall.js`: asks for its drawing surface back if the browser drops it while starting.

## Other people's work

Inter, by the Inter Project Authors, under the SIL Open Font License. three.js, by its authors, under the MIT License, on the room page. Notices are in `site/third-party`.

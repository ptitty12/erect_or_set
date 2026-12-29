# Tabs for the four shelving variants: the staged room (Try it) and the cost card.
# Adapted from the handoff's stage.py and costs.py. Run through gen.py:
#   python -I gen.py <D|A|B|C> <root>/project try|costs|all
import json, math, os, random

FB = 14.25                          # B: length of the floor bars, in

HERE = os.path.dirname(os.path.abspath(__file__))
i = lambda v: 0 if abs(v) < 1e-9 else f"{round(v, 3):g} in"
v3 = lambda *a: [i(k) for k in a]
WALL = "#cbc5b6"; BASE = "#d9d4c7"


def fx(**k):
    return dict(fixed=True, **k)


# ---------------------------------------------------------------- Try it
def try_it(V, P):
    random.seed(11)
    t1, t2, t3 = 46, 59, 72
    l1, l2, l3 = 8, 24, 42
    # top face of the desk: underside 27.5 in plus a 1.5 in birch top (D, C) or 3/4 in plywood (A, B)
    D = 29 if V in 'DC' else 28.25
    # how far the middle of a shelf sits further from the wall than in the wall-hung version
    ys = {'D': 0, 'A': -1.4, 'B': -1.85, 'C': 0}[V]
    yr = {'D': 0, 'A': -0.5, 'B': -1.5, 'C': 0}[V]  # records are deeper than the decks, so they sit further back
    # B: folded shelves between the posts over the desk, as in D, and bought steel shelves in front of the posts on the two low rows
    YS = {t1: 0, t2: 0, t3: 0} if V == 'B' else {}
    # B: where each thing on the shelves goes now, as (old x, old row) -> (x, row). What is not listed has no shelf left and is left out
    BMAP = {(49.5, 59): (26.5, 59), (81, 59): (81, 59), (72.5, 59): (72.5, 59),
            (113, 8): (115, 8), (141.6, 8): (147, 8), (158.4, 8): (166.5, 8), (173.4, 8): (180.4, 8), (189, 42): (192.3, 8),
            (98, 24): (97.5, 24), (111, 24): (109.3, 24), (137.5, 24): (123, 24), (124, 24): (137.5, 24), (160, 24): (148.5, 24),
            (175.5, 24): (165, 24), (205, 24): (173, 24), (166, 42): (187.5, 24)}
    SD = 29  # rough: top of the white standing desk, lowered to sitting height
    props = {}
    props["corner_column"] = fx(shapes=[{"box": v3(16.6, 17.4, 114), "at": v3(8.3, -8.7, 57), "color": WALL}], material="plaster")
    props["baseboards"] = fx(shapes=[{"box": v3(223, .5, 4), "at": v3(128.5, -.25, 2), "color": BASE}, {"box": v3(.5, 250, 4), "at": v3(.25, -143, 2), "color": BASE}, {"box": v3(.5, 17.9, 4), "at": v3(16.85, -8.95, 2), "color": BASE}], material="plaster")

    def window(y0, y1, blind):
        w = y1 - y0; y = (y0 + y1) / 2; z0, z1 = 11, 104.3; s = []

        def p(h0, h1, c, x=.12, ww=None, yy=None, **k):
            s.append(dict({"box": v3(.08, ww or w, h1 - h0), "at": v3(x, yy if yy is not None else y, (h0 + h1) / 2), "color": c, "ghost": True}, **k))
        p(z0, z1, "#eef4f7", finish="glow"); p(z0, 56, "#cfd8cf", .2, finish="glow")
        p(z0, 46, "#a9c78c", .26, finish="glow")
        r = random.Random(int(-y0))
        for k in range(4):
            p(40, 52 + r.random() * 9, r.choice(["#b9bcbd", "#c9c4bc", "#a9adb0"]), .23, w / 5.2, y0 + w * (k + .6) / 4.3, finish="glow")
        for k in range(5):
            s.append({"ball": v3(.3, 9 + 3 * r.random(), 8 + 4 * r.random()), "at": v3(.3, y0 + w * (k + .5) / 5, 43 + 3 * r.random()), "color": r.choice(["#8fb56d", "#9fc27c", "#7fa560"]), "ghost": True, "finish": "glow"})
        for a, b, c, d in ((z0, z1, y0 + .7, 1.4), (z0, z1, y1 - .7, 1.4)):
            s.append({"box": v3(1.2, d, b - a), "at": v3(.6, c, (a + b) / 2), "color": "#f2f0ea"})
        for z in (z0 + .8, 70, z1 - .8):
            s.append({"box": v3(1.2, w, 1.6), "at": v3(.6, y, z), "color": "#f2f0ea"})
        n = int((z1 - blind) / 2.4)
        for k in range(n):
            s.append({"box": v3(.5, w - 3, 1.7), "at": v3(1.1, y, z1 - 2.6 - k * 2.4), "color": "#fbfaf6"})
        return fx(shapes=s, material="painted wood")
    props["window_1"] = window(-131.5, -101.5, 92); props["window_2"] = window(-92.5, -61.5, 90); props["window_3"] = window(-53.3, -22.7, 73)
    # the smoke alarm high on the main wall. Nothing in the design may come near it
    props["fire_alarm"] = fx(shapes=[{"box": v3(4.3, 1.8, 5.8), "round": "0.4 in", "at": v3(168, -.9, 78), "color": "#f5f4ee"}, {"cylinder": ["2.4 in", "0.3 in"], "turn": ["90 deg", 0, 0], "at": v3(168, -1.95, 78.6), "color": "#c9c8c0"}, {"box": v3(3.2, .5, 1), "at": v3(168, -1.95, 76), "color": "#e8f1f5", "finish": "gloss"}], material="plastic")
    bl = [{"cylinder": ["6 in", "1.4 in"], "at": v3(0, 0, -.7), "color": "#a6a8a8", "finish": "metal"}, {"cylinder": ["0.9 in", "12 in"], "at": v3(0, 0, -7), "color": "#a6a8a8", "finish": "metal"}, {"cylinder": ["9 in", "5 in"], "at": v3(0, 0, -15), "color": "#a6a8a8", "finish": "metal"}]
    for k in range(3):
        a = math.radians(15 + 120 * k); bl.append({"box": v3(23, 5, .3), "at": v3(15 * math.cos(a), 15 * math.sin(a), -15), "turn": [0, 0, f"{15 + 120 * k} deg"], "color": "#8d8f8f"})
    props["ceiling_fan"] = fx(shapes=bl, at=v3(122, -78, 114), material="aluminum")
    # ---- the furniture that stays
    SOFA = "#b5a78d"
    props["sofa_1"] = fx(model="sofa", size=v3(54, 37, 34), at=v3(134, -141, 0), turn=[0, 0, "180 deg"], color=SOFA)
    props["sofa_2"] = fx(model="sofa", size=v3(76, 38, 34), at=v3(188, -121, 0), turn=[0, 0, "-90 deg"], color=SOFA)
    props["pillow"] = fx(model="cushion", at=v3(114, -148, 26), turn=["70 deg", 0, "180 deg"], color="#e6dcc0")
    props["blanket"] = fx(shapes=[{"box": v3(26, 34, 1.2), "round": "0.5 in", "at": v3(0, 0, 0), "color": "#a7a7ab", "finish": "fabric"}], at=v3(178, -104, 18.6), turn=[0, 0, "8 deg"], material="linen")
    hp = lambda x, y: [{"tube": [v3(x - 1.6, y, 16.2), v3(x, y, 0.3), v3(x + 1.6, y, 16.2)], "d": "0.4 in", "color": "#1d1e1f"}]
    props["coffee_table"] = fx(shapes=[{"box": v3(50, 28, 1.5), "at": v3(0, 0, 17), "color": "#a98d6c"}, {"box": v3(31, 22, .4), "at": v3(2, 0, 17.9), "color": "#8b6d4c"}, {"box": v3(28.5, 19.5, .1), "at": v3(2, 0, 18.15), "color": "#dfeee4"}, {"box": v3(18, .1, .05), "at": v3(2, 3, 18.22), "color": "#7f9a8c"}, {"box": v3(.1, 12, .05), "at": v3(-3, 0, 18.22), "color": "#7f9a8c"}, {"box": v3(12, .1, .05), "at": v3(5, -4, 18.22), "color": "#7f9a8c"}] + hp(-21, -11) + hp(21, -11) + hp(-21, 11) + hp(21, 11), at=v3(121, -99, 0), turn=[0, 0, "-4 deg"], material="wood")
    props["rug"] = {"model": "rug", "at": v3(140, -98, 0), "size": v3(92, 66, .24), "color": "#8f8577"}
    props["money_tree"] = fx(model="fig_plant", size=v3(38, 36, 80), at=v3(22, -123, 0))
    props["chairs"] = fx(model="office_chair", copies=[{"at": v3(44, -70, 0), "turn": [0, 0, "-84 deg"]}, {"at": v3(45, -42, 0), "turn": [0, 0, "168 deg"]}], color="#25272a")
    props["golf_bag"] = fx(shapes=[{"cylinder": ["10 in", "33 in"], "at": v3(0, 0, 17), "color": "#23262b"}, {"box": v3(5, 1.4, 20), "round": "0.6 in", "at": v3(0, -4.7, 15), "color": "#d8d9d6"}, {"cylinder": ["10.4 in", "2 in"], "at": v3(0, 0, 34), "color": "#3a3e45"}] + [{"cylinder": ["0.45 in", "13 in"], "at": v3(x, y, 40), "color": "#b9bdc0", "finish": "metal"} for x, y in ((-2.6, 1), (0, 2.4), (2.6, 1), (1.2, -2), (-1.4, -1.8))] + [{"ball": v3(4.2, 3.4, 2.6), "at": v3(x, y - .8, 47), "color": "#17191c"} for x, y in ((-2.6, 1), (0, 2.4))] + [{"box": v3(2.8, .6, 1.8), "round": "0.2 in", "at": v3(x, y, 46.6), "color": "#9ea3a6", "finish": "metal"} for x, y in ((2.6, 1), (1.2, -2), (-1.4, -1.8))], at=v3(229, -12, 0), material="nylon")
    props["pouf"] = fx(shapes=[{"box": v3(24, 22, 17), "round": "2.5 in", "at": v3(0, 0, 8.5), "color": "#6d3f33"}], at=v3(226, -46, 0), turn=[0, 0, "-20 deg"], material="leather")
    # ---- the white standing desk he keeps, against the window wall and clear of the new desk
    # rough: about 60 x 30 in, from the request. Its place along the wall is a guess
    WH = "#f4f3ee"; LEG = "#e4e3dd"
    sd = [{"box": v3(30, 60, 1), "round": "0.3 in", "at": v3(0, 0, SD - .5), "color": WH}]
    for y in (-22, 22):
        sd += [{"box": v3(3, 2.4, SD - 2), "at": v3(1, y, SD / 2 - .5), "color": LEG}, {"box": v3(26, 2.8, 1), "at": v3(0, y, .5), "color": LEG}, {"box": v3(22, 2.4, 1), "at": v3(0, y, SD - 1.5), "color": LEG}]
    sd.append({"box": v3(2, 44, 3), "at": v3(1, 0, SD - 5), "color": LEG})
    props["standing_desk"] = fx(shapes=sd, at=v3(16, -66, 0), material="steel")
    props["monitor_small"] = fx(model="monitor", size=v3(20, 7, 17), at=v3(10, -87, SD), turn=[0, 0, "82 deg"])
    props["monitor_wide"] = fx(model="monitor", size=v3(34, 8, 18.5), at=v3(9, -58, SD), turn=[0, 0, "92 deg"])
    props["keyboard"] = fx(model="keyboard", at=v3(21, -70, SD + .02), turn=[0, 0, "90 deg"])
    props["mouse"] = fx(model="computer_mouse", at=v3(21, -58, SD + .02), turn=[0, 0, "90 deg"])
    props["headphones"] = fx(model="headphones", at=v3(21, -90, SD + .02))
    props["mug"] = fx(model="mug", at=v3(24, -42, SD + .02), color="#3e6b57")
    props["lamp"] = fx(model="desk_lamp", at=v3(8, -40, SD + .02), color="#f1f1ec")
    props["pc"] = fx(shapes=[{"box": v3(9, 19, 18.5), "round": "0.3 in", "at": v3(0, 0, 10), "color": "#1a1c1f"}, {"box": v3(.1, 16, 15), "at": v3(4.56, 0, 10.5), "color": "#2b3036", "finish": "gloss"}, {"cylinder": ["4.6 in", "0.1 in"], "turn": [0, "90 deg", 0], "at": v3(4.62, 4, 13), "color": "#5b8fb0", "finish": "glow"}, {"cylinder": ["4.6 in", "0.1 in"], "turn": [0, "90 deg", 0], "at": v3(4.62, 4, 7.6), "color": "#5b8fb0", "finish": "glow"}], at=v3(9, -66, 0), material="steel")
    # ---- the new desk: writing along the wall, and the jut is the workbench
    props["notebook"] = {"model": "notebook", "at": v3(30, -17, D + .02)}
    props["printer"] = fx(model="printer_3d", size=.85, at=v3(78.5, -42, D + .12), turn=[0, 0, "-90 deg"])
    dr = [{"box": v3(12.5, 6.2, 15), "round": "0.2 in", "at": v3(0, 0, 7.5), "color": "#1d1f22"}]
    for r in range(3):
        for k in range(4 if r != 1 else 2):
            n = 4 if r != 1 else 2; ww = 11.6 / n; dr.append({"box": v3(ww - .35, .3, 4.2 if r != 1 else 4.4), "round": "0.08 in", "at": v3(-5.8 + ww * (k + .5), -3.15, 2.7 + r * 4.8), "color": "#aeb4b8", "finish": "frosted"})
    props["parts_drawers"] = fx(shapes=dr, at=v3(81, -64, D), turn=[0, 0, "-8 deg"], material="plastic")
    props["mat"] = fx(shapes=[{"box": v3(20, 31, .12), "round": "0.05 in", "at": v3(0, 0, .06), "color": "#4d6f7c"}], at=v3(76.9, -43.5, D), material="silicone rubber")
    props["iron"] = fx(shapes=[{"box": v3(4, 3.4, 2.6), "round": "0.3 in", "at": v3(0, 0, 1.3), "color": "#2a5f8f"}, {"tube": [v3(3.5, 1, .6), v3(4.6, .6, 3.4), v3(5.4, .3, 5.6)], "d": "0.9 in", "color": "#3a3d40"}, {"tube": [v3(5.2, .35, 5.2), v3(6.4, 0, 8.6)], "d": "0.7 in", "color": "#d9a441"}], at=v3(71, -51, D + .12), turn=[0, 0, "-60 deg"], material="plastic")
    props["pliers"] = {"model": "pliers", "at": v3(70.6, -64, D + .02), "turn": [0, 0, "40 deg"]}
    props["screwdriver"] = {"model": "screwdriver", "at": v3(71.5, -69, D + .02), "turn": [0, 0, "4 deg"]}
    props["bins"] = fx(model="parts_bin", copies=[{"at": v3(74, -20, D + .02)}, {"at": v3(79.5, -20, D + .02)}])
    # typewriter, a stand-in for his grey-green portable
    body = "#9fae9f"; dark = "#2c2f31"; keys = []
    for r, (cnt, off) in enumerate(((10, .35), (10, .1), (11, 0), (11, -.15))):
        for k in range(cnt):
            keys.append({"cylinder": ["0.55 in", "0.16 in"], "at": v3((k - (cnt - 1) / 2) * .86 + off, -5.0 + r * .86, 2.35 + r * .36), "color": dark if r != 1 or k else "#b5432a"})
    tw = [{"box": v3(13.4, 13, 1.9), "round": "0.6 in", "at": v3(0, 0, 1.25), "color": body}, {"box": v3(13, 6.6, 2.9), "round": "0.9 in", "at": v3(0, 2.9, 3.3), "color": body}, {"box": v3(11.2, .5, .3), "round": "0.12 in", "at": v3(0, -5.75, 2.1), "color": dark},
          {"cylinder": ["1.6 in", "11.6 in"], "turn": [0, "90 deg", 0], "at": v3(0, 4, 5.7), "color": "#1d1f20", "material": "rubber"}, {"cylinder": ["1.4 in", "0.8 in"], "turn": [0, "90 deg", 0], "at": v3(6.6, 4, 5.7), "color": dark}, {"cylinder": ["1.4 in", "0.8 in"], "turn": [0, "90 deg", 0], "at": v3(-6.6, 4, 5.7), "color": dark},
          {"tube": [v3(-6.4, 3.4, 6), v3(-7.3, 1.9, 6.2), v3(-7.8, .4, 6.3)], "d": "0.22 in", "color": "#d5d8da", "finish": "metal"}, {"box": v3(8.5, .02, 7), "turn": ["14 deg", 0, 0], "at": v3(0, 5.7, 9), "color": "#fbf9f2", "material": "paper", "ghost": True}, {"box": v3(3, .42, .02), "turn": ["104 deg", 0, 0], "at": v3(0, 5.25, 7.7), "color": "#fbf9f2", "text": "HI PAT", "ink": "#2c2f31", "ghost": True},
          {"cylinder": ["1.9 in", "0.12 in"], "at": v3(-3.2, 2.2, 4.75), "color": dark}, {"cylinder": ["1.9 in", "0.12 in"], "at": v3(3.2, 2.2, 4.75), "color": dark}] + keys
    TX = 45; FX = 39.5
    props["typewriter"] = {"shapes": tw, "mass": "15 lb", "material": "steel", "at": v3(TX, -15, D + .02)}
    # split-flap sign: six modules in one row, as in the photo
    FZ = t2 if V == 'B' else t1  # the shelf the flap display stands on
    PX = 3.252; cz = FZ + .1 + 2.85
    props["flap_cases"] = fx(shapes=[{"box": v3(3.2, 4.6, 5.6), "at": v3((k - 2.5) * PX, 0, 2.85), "color": "#1b1c1e"} for k in range(6)] + [{"box": v3(19.6, 4.8, .12), "at": v3(0, 0, 5.72), "color": "#141516"}], at=v3(FX, -8.6 + YS.get(FZ, ys), FZ + .02), material="acrylic")

    def card(ch):
        s = {"box": v3(2.15, 3.4, .06), "round": "0.02 in", "turn": ["90 deg", 0, 0], "color": "#26282b", "ghost": True}
        if ch != " ":
            s.update({"text": ch, "ink": "#f6f2e6"})
        return s
    A = "HELLO "; B = "HI PAT"
    for k in range(6):
        at = v3(FX + (k - 2.5) * PX, -10.94 + YS.get(FZ, ys), cz)
        props[f"old_{k + 1}"] = {"at": at, "shapes": [card(A[k])]}; props[f"new_{k + 1}"] = {"at": at, "opacity": 0, "shapes": [card(B[k])]}
    props["flap_seams"] = fx(shapes=[{"box": v3(2.2, .03, .07), "at": v3(FX + (k - 2.5) * PX, -11 + YS.get(FZ, ys), cz), "color": "#0c0d0e", "ghost": True} for k in range(6)])
    # ---- on the shelves
    cols = ["#7d3b2e", "#2f4858", "#c9a24b", "#5b7f73", "#8a8f6a", "#b86b4b", "#39424e", "#a59a86", "#6b4a5a", "#486a8c"]
    BW = 11.07
    Y = lambda y, z: y + YS.get(z, ys)

    def PL(x, y, z, dz):
        if V == 'B':
            if (x, z) not in BMAP:
                return v3(x, y, -999)   # left out below
            x, z = BMAP[(x, z)]
        return v3(x, Y(y, z), z + dz)
    bk = lambda x0, n, z, y: [{"at": v3(x0 + BW * (k + .5), Y(y, z), z + .03), "color": random.choice(cols)} for k in range(n)]
    props["books"] = fx(model="book_row", copies=bk(22.9, 0 if V == 'B' else 2, t2, -5.6) + bk(54.9, 1, t2, -5.6) + bk(87.6 if V == 'B' else 87, 2, l1, -6))
    props["book_stacks"] = fx(model="book_stack", copies=[{"at": PL(x, y, z, .03)} for x, y, z in ((49.5, -6, t2), (113, -6, l1), (175.5, -6, l2), (204, -6, l1))])
    pal = ["#2f4858", "#b5432a", "#e0b04a", "#efe6d2", "#5b7f73", "#1f2a36", "#c98b6b", "#7d9db5", "#8c3b4a", "#d8d2c4"]
    props["records"] = fx(shapes=[{"box": v3(.35, 12.2, 11.9 + .25 * random.random()), "at": v3((k - 18.5) * .385, 0, 6.1), "color": random.choice(pal)} for k in range(38)], material="cardboard", copies=[{"at": v3(131.2 if V == 'B' else 126.4, -6.35 + yr, l1 + .03)}])
    props["plants"] = fx(model="desk_plant", copies=[{"at": PL(x, y, z, .03)} for x, y, z in ((71, -6, t1), (189, -6.2, l2), (204, -6.4, l3))])
    props["succulents"] = fx(model="succulent", size=1.25, copies=[{"at": PL(25.5, -6, t1, .03)}, {"at": PL(124, -6, l2, .03)}])
    props["photo"] = fx(model="photo_frame", size=.9, copies=[{"at": PL(80, -6, t1, .03)}, {"at": PL(81, -6, t2, .03)}, {"at": PL(80, -5, t3, .03)}, {"at": PL(205, -6, l2, .03)}])
    props["helmet"] = fx(shapes=[{"ball": v3(9.6, 10.4, 8.2), "at": v3(0, .3, 4.1), "color": "#1f2124"}, {"ball": v3(8.2, 4, 3.8), "at": v3(0, -3.6, 3.9), "color": "#2f8f62", "finish": "gloss"}], at=PL(72.5, -6.2, t2, .03), material="plastic")
    props["boxes"] = fx(shapes=[{"box": v3(10.5, 8, 5), "round": "0.2 in", "at": v3(0, 0, 2.5), "color": "#e9e7e0"}, {"box": v3(2.4, .1, .9), "at": v3(0, -4.03, 3.2), "color": "#b9bbb8"}], material="cardboard", copies=[{"at": PL(x, -6, t3, .03)} for x in (29.5, 41.2, 67.5)])
    props["vases"] = fx(model="vase", copies=[{"at": PL(48.6, -6, t3, .03), "color": "#5b7f73"}, {"at": PL(59, -6, t3, .03), "color": "#b86b4b"}])
    props["console"] = fx(shapes=[{"box": v3(15.5, 10.5, 2.4), "round": "0.3 in", "at": v3(0, 0, 1.2), "color": "#1b1d20"}, {"box": v3(2, .05, .12), "at": v3(-5.4, -5.27, 1.4), "color": "#dfe9f2", "finish": "glow"}], at=PL(98, -6.2, l2, .03), material="plastic")
    props["game_pad"] = {"fixed": True, "model": "game_controller", "at": PL(111, -7, l2, .02)}
    props["soundbar"] = fx(shapes=[{"box": v3(20, 3.6, 2.6), "round": "0.8 in", "at": v3(0, 0, 1.35), "color": "#2a2d30", "finish": "fabric"}], at=PL(137.5, -7, l2, .03), material="plastic")
    props["basket"] = fx(model="basket", size=v3(13.6, 11.2, 10.5), copies=[{"at": PL(x, -6.3, l1, .03)} for x in (141.6, 158.4, 173.4, 190.2)], color="#e4dfd2")
    props["amp"] = {"fixed": True, "shapes": [{"box": v3(15, 11, 4.6), "round": "0.15 in", "at": v3(0, 0, 2.6), "color": "#2b2e31", "finish": "metal"}, {"cylinder": ["1.7 in", "0.8 in"], "turn": ["90 deg", 0, 0], "at": v3(4.8, -5.8, 2.7), "color": "#8f9498", "finish": "metal"}, {"box": v3(5, .1, 2), "at": v3(-3.6, -5.5, 2.8), "color": "#f3d9a0", "finish": "glow"}], "material": "steel", "at": PL(160, -6.2, l2, .02)}
    props["turntable"] = {"fixed": True, "shapes": [{"box": v3(17, 11.6, 3), "round": "0.3 in", "at": v3(0, 0, 2), "color": "#7d5a43"}, {"cylinder": ["11.2 in", "0.5 in"], "at": v3(-1.8, 0, 3.8), "color": "#141516", "finish": "gloss"}, {"cylinder": ["3.8 in", "0.04 in"], "at": v3(-1.8, 0, 4.08), "color": "#d9532c"}, {"tube": [v3(6.8, 4.4, 4.6), v3(6.6, -.6, 4.5), v3(3.2, -3.6, 4.3)], "d": "0.3 in", "color": "#d5d8da", "finish": "metal"}], "material": "mdf", "at": PL(166, -6.2, l3, .02)}
    props["speaker"] = fx(model="speaker", size=1.35, copies=[{"at": PL(189, -6.4, l3, .03)}, {"at": PL(59.5, -6.4, t1, .03)}])

    if V == 'B':
        for k in list(props):
            q = props[k]
            if 'copies' in q and k != 'records':
                q['copies'] = [c for c in q['copies'] if c['at'][2] != i(-999)]
                if not q['copies']:
                    del props[k]
            elif isinstance(q.get('at'), list) and q['at'][2] == i(-999):
                del props[k]
        # records and books shown face out on the two display shelves
        ca, sa = math.cos(math.radians(15)), math.sin(math.radians(15))
        fy = -3.95  # rough: the front face of the leaning panel, at the ledge

        def face_out(x, wide, high, thick, c):
            return {"box": v3(wide, thick, high), "turn": ["-15 deg", 0, 0], "at": v3(x, fy + high / 2 * sa - thick / 2 * ca, t1 + .08 + high / 2 * ca + thick / 2 * sa), "color": c}
        props["face_out"] = fx(shapes=[face_out(29.5, 12.3, 12.3, .2, "#b5432a"), face_out(43.5, 12.3, 12.3, .2, "#2f4858"), face_out(62, 12.3, 12.3, .2, "#e0b04a"),
                                       face_out(73.2, 7, 9.6, 1, "#5b7f73"), face_out(80.6, 6.4, 9, .9, "#8c3b4a")], material="cardboard")
        # rough: 6 in nursery pots hanging in the holes of the two pot shelves. One hole is left empty to show it
        pot = [{"cylinder": ["5.3 in", "5.2 in"], "at": v3(0, 0, -2.55), "color": "#b86b4b"}, {"cylinder": ["6.2 in", "0.4 in"], "at": v3(0, 0, .25), "color": "#a85f42"},
               {"ball": v3(8, 8, 6.5), "at": v3(0, 0, 4), "color": "#4f8a5b"}]
        props["pots"] = fx(shapes=pot, material="plastic", copies=[{"at": v3(x, -6.06, t3)} for x in (28.9, 38, 47.1, 60.9, 79.1)])

    # planning wall, on the plaster between the desk and the first shelf row
    def sheet(x, z, c="#f6f4ee", w=10.8, h=8.4):
        return {"box": v3(w, .04, h), "at": v3(x, -.08, z), "color": c, "ghost": True}
    pl = [sheet(60.6 + 11 * k, 39.6) for k in range(2)] + [sheet(28.6 + 11 * k, 39.6) for k in range(2)]
    pl += [sheet(x, z, c, 2.9, 2.9) for x, z, c in ((57.5, 33, "#f1e27a"), (60.9, 33, "#f1e27a"), (65.5, 32.8, "#b6dd8c"), (70.5, 33, "#f1e27a"), (26, 33, "#f1e27a"), (29.4, 32.8, "#b6dd8c"))]
    props["planning_sheets"] = fx(shapes=pl, material="paper")
    # TV
    tvw, tvh = 48.4, 27.9
    props["tv"] = {"shapes": [{"box": v3(tvw, 1.6, tvh), "round": "0.25 in", "color": "#17191c", "finish": "gloss"}], "material": "plastic", "on": "tv_mount", "at": ["tv_mount.off", "-1.95 in", 0]}
    X = tvw / 2 - .35; Z = tvh / 2 - .35
    hill = lambda pts, c, y: {"prism": [[i(a), i(b)] for a, b in pts], "width": "0.04 in", "at": [0, i(y), 0], "color": c, "finish": "glow"}
    props["picture"] = {"on": "tv", "at": [0, "-0.83 in", 0], "shapes": [{"box": v3(2 * X, .03, 2 * Z), "color": "#f3c79a", "finish": "glow"}, {"cylinder": ["5 in", "0.05 in"], "turn": ["90 deg", 0, 0], "at": v3(7, -.05, 1.5), "color": "#fff2cf", "finish": "glow"},
                        hill([(-X, -Z), (X, -Z), (X, -1), (12, 3), (3, -3), (-7, 4), (-17, -1), (-X, 2)], "#8b6f8e", -.07), hill([(-X, -Z), (X, -Z), (X, -6), (14, -3), (2, -7), (-10, -3.5), (-X, -7)], "#4c5878", -.1), hill([(-X, -Z), (X, -Z), (X, -9.5), (8, -8), (-5, -10.8), (-X, -8.6)], "#27374a", -.13)]}
    clicks = {"flaps": [{"wave": "noise", "t": [f"{0.09 * k:.2f} s" for k in range(6)], "for": "0.03 s", "frequency": "2600 Hz", "level": [0.16, 0]}], "keys": [{"wave": "noise", "t": ["0 s", "0.17 s", "0.33 s", "0.52 s", "0.66 s"], "for": "0.035 s", "frequency": "1500 Hz", "level": [0.22, 0]}]}

    def flips(t0, a, b, label=None):
        o = []
        for k in range(6):
            t = t0 + .09 * k; o += [{"t": f"{t:.2f} s", "for": "0.04 s", "change": f"{a}_{k + 1}", "opacity": 0}, {"t": f"{t:.2f} s", "for": "0.04 s", "change": f"{b}_{k + 1}", "opacity": 1}]
        o[0]["sound"] = "flaps"
        if label:
            o[0]["button"] = label
        return o
    tvs = lambda a, b: [{"t": f"{a} s", "for": "0.3 s", "change": "picture", "opacity": 0, "button": "Switch the TV off"}, {"t": f"{b} s", "for": "0.3 s", "change": "picture", "opacity": 1, "button": "Switch the TV on"}]
    fit = ["main.column = 16.6 in", "main.first = 22 in", "main.bay = 32 in", "over_desk.row_1 = 46 in", "over_desk.row_2 = 59 in", "over_desk.row_3 = 72 in", "media.row_1 = 8 in", "media.row_2 = 24 in", "media.row_3 = 42 in", "desk.high = 27.5 in", "main.screen = 49 in"]
    if V == 'B':
        fit = [f for f in fit if not f.startswith("media.row_3")] + ["main.wide = 37 in"]
    mv = lambda t, dz, label=None: [dict({"t": f"{t} s", "for": "0.9 s", "change": p, "shift": [0, 0, i(dz) if dz else 0] if n == 0 else [0, i(dz) if dz else 0, 0]}, **({"button": label} if n == 0 else {})) for n, p in enumerate(["media.high_c"] + [f"media.high_c_{s}_bolts[{k}]" for s in ("left", "right") for k in (0, 1)])]
    about = {'D': "Your room, from your photo, with the showpiece wall and desk in it",
             'A': "Your room, from your photo, with the bare bones wall and desk in it",
             'B': "Your room, from your photo, with the free-standing wall and desk in it",
             'C': "Your room, from your photo, with the folded steel wall and desk in it"}[V]
    EXP = ["typewriter on desk.main_top", "notebook on desk.main_top", "screwdriver on desk.jut_top"]
    scenes = [
        {"title": "Your room", "duration": "5 s", "expect": EXP, "inputs": fit, "camera": {"from": ["36 deg", "11 deg"], "at": v3(102, -32, 44), "span": "258 in"}, "steps": tvs(.8, 3)},
        {"title": "Desk and jut", "duration": "7 s", "expect": EXP, "inputs": fit, "camera": {"from": ["34 deg", "17 deg"], "at": v3(52, -36, 44), "span": "140 in"}, "props": {"chairs": {"copies": [{"at": v3(45, -42, 0), "turn": [0, 0, "168 deg"]}]}, "sofa_1": None, "pillow": None, "coffee_table": None},
         "steps": [{"t": "0.5 s", "for": "0.12 s", "push": ["typewriter", "-0.6 in", "-3.3 in", "3.2 in"], "force": [0, 0, "-1 lbf"], "button": "Type a line", "sound": "keys"}, {"t": "0.9 s", "for": "0.12 s", "push": ["typewriter", "1.6 in", "-3.3 in", "3.2 in"], "force": [0, 0, "-1 lbf"]}] + flips(1.5, "old", "new") + flips(4.6, "new", "old", "Clear the sign")},
        {"title": "Main wall", "duration": "4 s", "expect": EXP, "inputs": fit, "camera": {"from": ["8 deg", "3 deg"], "at": v3(120, -6, 48), "span": "226 in"}, "props": {"sofa_1": None, "sofa_2": None, "pillow": None, "blanket": None, "coffee_table": None, "chairs": None, "rug": None}, "steps": tvs(.8, 2.6)}]
    if V == 'D':
        scenes.append({"title": "Move a shelf", "duration": "6 s", "expect": EXP, "inputs": fit, "camera": {"from": ["38 deg", "14 deg"], "at": v3(166, -6, 38), "span": "62 in"}, "props": {"sofa_1": None, "sofa_2": None, "pillow": None, "blanket": None, "coffee_table": None, "rug": None, "turntable": None, "amp": None},
                       "steps": mv(.8, -9, "Loosen four bolts and slide it") + mv(3.4, 0, "Slide it back up")})
    tab = {"title": "Try it", "about": about, "show": "world", "format": "4.162", "physics": 8, "result": "simulated",
           "floor": {"material": "weathered_wood", "z": 0},
           "place": {"sky": "daylight", "walls": {"x": [0, "240 in"], "y": ["-300 in", 0], "high": "114 in", "material": "plaster", "color": WALL}},
           "design": {"fixed": True}, "sounds": clicks, "props": props, "scenes": scenes}
    json.dump(tab, open(P + 'try_it.tab.txt', 'w', encoding='utf-8', newline='\n'), indent=0)
    print('try it:', len(props), 'props')


# ---------------------------------------------------------------- What it costs
TN = lambda L: 0.26 * L + 0.50      # TNUTZ EX-1010, an inch, plus a cut
E10 = lambda L: 0.45 * L + 3.00     # 80/20 1010
BOLT = 0.31                         # T-nut with a 1/2 in button-head bolt
ANCH = 1.95 + 1.00                  # anchor fastener AF-010 and its counterbore
CB = 2.30 + 2 * BOLT                # 2-hole inside corner bracket CB-010-B and its two bolts
PL4 = 4.20 + 4 * BOLT               # 4-hole flat 90 degree plate JP-010-G and its four bolts
FOOT = 1.75 + 0.75                  # leveling foot LF-010-A and the M6 tap in the bar's end
CAP = 0.35                          # end cap


def costs(V, P):
    det = json.load(open(os.path.join(HERE, f'counts-{V}.json')))['detail']

    def sel(file, tags):
        tags = (tags,) if isinstance(tags, str) else tags
        return [(L, n) for f, t, L, n in det if f == file and (tags is None or t in tags)]
    N = lambda file, tags=None: sum(n for L, n in sel(file, tags))
    BL = lambda file, tags, f: sum(n * f(L) for L, n in sel(file, tags))
    said = lambda file, tags: ', '.join(f"{n} at {L:g} in" for L, n in sorted(sel(file, tags), key=lambda a: -a[0]))
    m = lambda x: f"{x:.2f}"
    let = {}; rows = []; sliders = []; py = {}

    def group(key, base, jut=0.0):
        let[key] = m(base) + (f" + jut * {m(jut)}" if jut else '')
        py[key] = base + jut

    def row(name, key, parts=None, color=None, note=None):
        r = {"name": name, "value": "${" + key + ":0}"}
        if parts: r["parts"] = parts
        if color: r["color"] = color
        if note: r["note"] = note
        assert len(name) + len(f"${py[key]:.0f}") <= 30, (name, py[key])
        rows.append(r)

    def slider(name, key, top, start):
        sliders.append({"name": name, "slider": key, "range": [0, top], "start": start, "step": 1, "shownAs": "count"})

    slider("Desk jut (1 is yes)", "jut", 1, 1)
    foot_note = "Prices seen December 29, 2026, before sales tax and freight. Rows marked estimate are guesses, not quotes."
    if V == 'D':
        bar = lambda L: f"({L} / 1 inch * 0.48 + 3)"
        let["posts"] = f"3 * {bar('over_desk.tall')} + 3 * {bar('media.tall')} + {bar('media.short')}"
        py["posts"] = 3 * (78 * .48 + 3) + 3 * (58.5 * .48 + 3) + (20 * .48 + 3)
        ns, nl = N('panel_shelf'), N('slim_shelf')
        slider("Side panel shelves", "sides", ns, ns); slider("Slim shelves", "slim", nl, nl)
        let["shelves"] = "sides * 81 + slim * 60"; py["shelves"] = ns * 81 + nl * 60
        let["shelf_bolts"] = "(sides + slim) * 4 * 1.03"; py["shelf_bolts"] = N('bolt', 'shelfbolt') * 1.03
        assert N('bolt', 'shelfbolt') == (ns + nl) * 4
        group("tops", 204, 125)
        fr = lambda t: BL('bar', t, E10) + N('corner_plate', t) * 11.34 + N('small_bracket', t) * 5.25 + N('foot', t) * 1.69 + N('desk_arm', t) * 20 + N('bolt', t) * 0.87
        group("frames", fr('desk'), fr('jut'))
        group("rest", 30 + 5 + 4); group("tv", 35)
        row("Metal shelves", "shelves", ["panel_shelf", "slim_shelf"], "blue", f"Bare 5052 aluminum, folded. About $81 each with tapered side panels and $60 slim, at eight or more. The tapered panel is a new shape, so ask for a fresh quote.")
        row("Wall posts", "posts", ["post"], "green", "80/20 1003, smooth front, $0.48 an inch plus $3 a cut. Three at 78 in, three at 58.5 in, one at 20 in.")
        row("Desk tops (part estimate)", "tops", ["desk_top"], "orange", "Birch butcher block, used at the sizes sold: 6 ft at $204, and 4 ft for the jut at about $125, which is an estimate.")
        row("Desk frame (part estimate)", "frames", ["bar", "corner_plate", "small_bracket", "desk_arm", "foot"], "purple", f"80/20 1010 bar at $0.45 an inch plus $3 a cut ({said('bar', ('desk', 'jut'))}), {N('corner_plate')} corner plates 4151 at $11.34, {N('small_bracket')} brackets 4119 at $5.25, {N('foot')} feet 2193 at $1.69, {N('bolt', ('desk', 'jut'))} bolts 3321 at $0.87. The {N('desk_arm')} folded desk arms are an estimate at $20 each.")
        row("Shelf bolts and nuts", "shelf_bolts", None, None, f"Four to a shelf, 80/20 3386 at $1.03 with its slot nut.")
        row("Wall screws (estimate)", "rest", ["wall_screw", "screw_cap"], None, f"{N('wall_screw')} structural screws into studs, about $30. Filament for the printed caps, about $5. Wood screws for the tops, about $4. All three are estimates.")
        row("TV mount", "tv", ["tv_mount"], "gray", "A full-motion wall mount, on its own two studs.")
    else:
        posts = BL('post', None, TN) + BL('short_post', None, TN)
        ptxt = ', '.join(f"{n} at {L:g} in" for L, n in sorted(sel('post', None) + sel('short_post', None), key=lambda a: -a[0]))
        if V == 'A':
            group("posts", posts + N('foot', 'wall') * FOOT)
            arms = BL('bar', 'wall', TN) + N('bar', 'wall') * ANCH + N('corner_bracket', 'wall') * CB
            group("arms", arms)
            group("boards", 2 * 70.55 + 10)
            group("holds", N('seam_bolt') * 0.55 + N('end_cap') * CAP)
            group("ties", N('tie_screw') * 0.50 + 5)
            fr = lambda t: BL('bar', t, TN) + N('corner_plate', t) * PL4 + N('small_bracket', t) * (2.30 + BOLT + 0.10) + N('foot', t) * FOOT + N('corner_bracket', t) * (CB + ANCH)
            group("frames", fr('desk'), fr('jut'))
            group("tv", 35)
            row("Plywood (part estimate)", "boards", ["board", "desk_top"], "orange", "Two 4x8 sheets of 3/4 in sanded plywood at $70.55. One gives both desk tops and four shelf boards, the other gives twelve boards, with the boards 11.3 in deep. About 20 store cuts, the first few free, so about $10, an estimate.")
            row("Shelf arms", "arms", ["bar", "corner_bracket"], "blue", f"{N('bar', 'wall')} arms of TNUTZ EX-1010, 11 in, at $0.26 an inch plus $0.50 a cut. Each has a hidden anchor fastener at $1.95 with a $1 counterbore, and a corner bracket CB-010-B at $2.30 with two bolts and nuts at $0.31.")
            row("Floor posts and feet", "posts", ["post", "short_post", "foot"], "green", f"TNUTZ EX-1010: {ptxt}. Seven leveling feet LF-010-A at $1.75, each with an M6 end tap at $0.75.")
            row("Desk frame", "frames", None, "purple", f"Bar: {said('bar', ('desk', 'jut'))}. {N('corner_plate')} flat plates JP-010-G at $4.20 with four bolts each, {N('small_bracket')} brackets CB-010-B to hold the tops, {N('foot', ('desk', 'jut'))} feet, and three arms off the posts with an anchor and a bracket each.")
            row("Board bolts (estimate)", "holds", ["seam_bolt", "end_cap"], None, f"{N('seam_bolt')} longer bolts with wide washers and slot nuts to hold the boards down, about $0.55 each, an estimate. {N('end_cap')} end caps at $0.35, or print them.")
            row("Wall ties (estimate)", "ties", ["tie_screw", "spacer"], None, f"{N('tie_screw')} small screws into studs at about $0.50, and about $5 of filament for the printed spacers. Both are estimates.")
            row("TV mount", "tv", ["tv_mount"], "gray", "A full-motion wall mount, on its own two studs.")
        if V == 'B':
            foot_note = "Prices seen December 29, 2026, before sales tax. The made shelves are a shop's online prices for these files, not a formal quote. Other freight is not included. Rows marked estimate are guesses."
            nb, npot, nd, ns = N('panel_shelf'), N('pot_shelf'), N('display_shelf'), N('steel_shelf')
            # SendCutSend's online price for each shelf's STEP file on December 29, 2026: 0.090 in 5052 H32,
            # cut, deburred, four bends, at two pieces, shipping free, before tax.
            base, potp, disp = 86.27, 86.13, 77.50
            assert (nb, npot, nd) == (2, 2, 2), "these are two-piece prices"
            assert N('bolt', 'shelfbolt') == 4 * (nb + npot + nd), N('bolt', 'shelfbolt')
            group("base", nb * (base + 4 * BOLT))
            group("pots", npot * (potp + 4 * BOLT))
            group("show", nd * (disp + 4 * BOLT))
            na = N('bar', 'wall') - N('post')
            arms = BL('bar', 'wall', lambda L: TN(L) if L != FB else 0) + na * ANCH + N('corner_bracket', 'wall') * CB
            assert na == N('corner_bracket', 'wall'), (na, N('corner_bracket', 'wall'))
            group("steel", ns * (15 + 4 * BOLT) + arms)
            assert N('corner_plate', 'wall') == 2 * N('post'), N('corner_plate', 'wall')
            group("posts", posts + BL('bar', 'wall', lambda L: TN(L) if L == FB else 0) + N('foot', 'wall') * (1.75 + 0.16) + N('corner_plate', 'wall') * PL4)
            group("tip", N('tether') * 2.50 + 6 + 5 + N('end_cap') * CAP)
            fr = lambda t: BL('bar', t, TN) + N('corner_plate', t) * PL4 + N('small_bracket', t) * (2.30 + BOLT + 0.10) + N('foot', t) * FOOT + N('corner_bracket', t) * CB
            group("frames", fr('desk') + 70.55 + 2, fr('jut'))
            group("tv", 35 + BL('bar', 'tv', TN) + N('corner_bracket', 'tv') * CB)
            shop = "SendCutSend's price for this shelf's file on December 29, 2026, at two pieces, in 0.090 in 5052, cut, deburred and bent four times. Shipping was free."
            row("Base shelves", "base", ["panel_shelf"], "blue", f"{nb} at ${base:.2f} each: {shop} One alone is $124.40 and ten are $75.34 each. Four bolts and nuts at $0.31.")
            row("Pot shelves", "pots", ["pot_shelf"], "green", f"{npot} at ${potp:.2f} each: {shop} Ten are $76.23 each. The 5.5 in hole is a guess for 6 in pots. Four bolts and nuts at $0.31.")
            row("Display shelves", "show", ["display_shelf"], "yellow", f"{nd} at ${disp:.2f} each: {shop} Ten are $65.55 each. Its sizes are guesses. Four bolts and nuts at $0.31.")
            row("Bought shelves and arms", "steel", ["steel_shelf"], "orange", f"{ns} Tri-Boro S1236 steel flange shelves, 36 x 12 in, at $15.00 each, read December 29, 2026, with four bolts at $0.31. {na} arms of TNUTZ EX-1010, 12 in, at $0.26 an inch plus $0.50 a cut, each with a $2.95 hidden anchor and a $2.92 corner bracket. About ${(ns * (15 + 4 * BOLT) + arms) / ns:.0f} a shelf in place. No freight.")
            row("Posts and floor bars", "posts", ["post", "foot"], "purple", f"TNUTZ EX-1010: {ptxt}, and {N('post')} floor bars of {FB:g} in, at $0.26 an inch plus $0.50 a cut. Two flat plates JP-010-G at $4.20 to a post, and {N('foot', 'wall')} leveling feet at $1.75 with a slot nut.")
            row("Desk and plywood", "frames", ["desk_top"], "gray", f"One 4x8 sheet of 3/4 in sanded plywood at $70.55 for both tops, with about $2 of store cuts, an estimate. Bar: {said('bar', ('desk', 'jut'))}. {N('corner_plate', ('desk', 'jut'))} flat plates, {N('corner_bracket', ('desk', 'jut'))} corner brackets, {N('small_bracket')} brackets to hold the tops, {N('foot', ('desk', 'jut'))} feet.")
            row("TV crossbar and mount", "tv", ["tv_mount"], None, f"A $35 mount on a 75 in crossbar bolted across three posts with {N('corner_bracket', 'tv')} corner brackets.")
            row("Tethers, pads (estimate)", "tip", ["tether", "bumper", "end_cap"], "red", f"{N('tether')} anti-tip tethers to studs, about $2.50 each: they are meant to stop the wall tipping if someone pulls or climbs on it. {N('bumper')} padded bumpers, about $6. Filament for printed parts, about $5. All estimates. {N('end_cap')} end caps at $0.35.")
        if V == 'C':
            group("posts", posts + N('foot', 'wall') * FOOT)
            np_, nl, nt = N('panel_shelf'), N('slim_shelf'), N('tray')
            slider("Side panel shelves", "sides", np_, np_); slider("Slim shelves", "slim", nl, nl)
            let["folded"] = "sides * 55 + slim * 42 + (sides + slim) * 4 * 0.31"; py["folded"] = np_ * 55 + nl * 42 + N('bolt', 'shelfbolt') * BOLT
            assert N('bolt', 'shelfbolt') == (np_ + nl) * 4
            group("trays", nt * 38 + nt * 4 * BOLT + BL('bar', 'wall', TN) + N('bar', 'wall') * ANCH + N('corner_bracket', 'wall') * CB)
            inches = sum(L * n for L, n in sel('slot_cover', None)); pieces = math.ceil(inches / 78) + 1
            group("ties", N('tie_screw') * 0.50 + 5 + pieces * 1.40 + N('end_cap') * CAP)
            group("tops", 204, 125)
            fr = lambda t: BL('bar', t, TN) + N('corner_bracket', t) * (CB + ANCH) + N('small_bracket', t) * (2.30 + BOLT + 0.10) + N('leg', t) * 7.50 + N('mending_plate', t) * 1.50
            group("frames", fr('desk'), fr('jut'))
            group("tv", 35)
            row("Folded shelves (estimate)", "folded", ["panel_shelf", "slim_shelf"], "blue", f"0.048 in galvanized steel, folded, bolted straight to the posts. About $55 with tapered side panels and $42 slim. Both are estimates, not quotes. Four bolts and nuts each at $0.31.")
            row("Flush trays (estimate)", "trays", ["tray", "bar", "corner_bracket"], "yellow", f"{nt} folded galvanized trays at about $38, an estimate. They sit on {N('bar', 'wall')} arms of TNUTZ EX-1010, 10.3 in, each with a hidden anchor at $1.95 plus a $1 counterbore and a corner bracket at $2.30.")
            row("Floor posts and feet", "posts", ["post", "short_post", "foot"], "green", f"TNUTZ EX-1010 at $0.26 an inch plus $0.50 a cut: {ptxt}. Seven leveling feet LF-010-A at $1.75, each with an M6 end tap at $0.75.")
            row("Desk tops (part estimate)", "tops", ["desk_top"], "orange", "Birch butcher block, used at the sizes sold: 6 ft at $204, and 4 ft for the jut at about $125, which is an estimate.")
            row("Desk legs and arms", "frames", ["leg", "mending_plate", "small_bracket"], "purple", f"{N('leg')} IKEA ADILS legs at $7.50. Three bar arms off the posts with an anchor and a bracket each. {N('mending_plate')} joining plates across the seam at about $1.50, an estimate.")
            row("Ties and covers (estimate)", "ties", ["tie_screw", "spacer", "slot_cover"], None, f"{N('tie_screw')} small screws into studs at about $0.50 and about $5 of filament for the spacers, both estimates. {pieces} slot cover strips of 78 in at $1.40 cover the {inches:.0f} in of open front slot. {N('end_cap')} end caps at $0.35.")
            row("TV mount", "tv", ["tv_mount"], "gray", "A full-motion wall mount, on its own two studs.")
    keys = [k for k in let if k not in ('total',)]
    let["total"] = ' + '.join(keys)
    total = sum(py[k] for k in keys)
    tab = {"title": "What it costs", "about": "Price this version of the wall and desk, with or without the jut", "show": "model", "format": "4.162",
           "headline": "About ${total:0}", "note": foot_note, "look": [0.5, -1, 0.5], "let": let, "rows": sliders + rows}
    json.dump(tab, open(P + 'costs.tab.txt', 'w', encoding='utf-8', newline='\n'), indent=1)
    json.dump({"total": round(total, 2), "lines": {k: round(py[k], 2) for k in keys}}, open(os.path.join(HERE, f'cost-{V}.json'), 'w'), indent=1)
    print('costs:', round(total, 2), {k: round(py[k], 2) for k in keys})


def run(V, P, WHAT, G=None):
    if WHAT in ('try', 'all'):
        try_it(V, P)
    if WHAT in ('costs', 'all'):
        costs(V, P)

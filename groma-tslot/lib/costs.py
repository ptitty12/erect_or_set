# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Price every part in ../catalog from ../prices.json and write ../costs.json. Standard library only.

Run: python lib/costs.py            prices, problems and the fit in short
     python lib/costs.py --fit      also prints the miss on every known price
     python lib/costs.py --root DIR read catalog/, prices.json and parts/ from DIR, write DIR/costs.json
Odd or missing fields are reported and worked around. They never stop the run.
"""
import json
import math
import os
import re
import sys

QTY = ("1", "2", "10")
DENSITY = {"steel": .2836, "al5052": .097}          # lb/in3
CATS = {"quoted": 2, "listed": 1, "estimate": 0, "guess": -1}


def step_edge_length(path):
    """Length of every edge in a STEP file in millimetres, given back in inches. None if it can't be read."""
    try:
        with open(path, encoding="latin1") as f:
            txt = f.read().replace("\n", "").replace("\r", "")
        ent = dict(re.findall(r"#(\d+)\s*=\s*([A-Z_0-9]+\s*\(.*?\))\s*;", txt))
        ref = lambda s: re.findall(r"#(\d+)", s)
        num = r"\s*[-0-9.Ee+]+\s*"

        def pt(v):
            m = re.search(rf"\(({num},{num},{num})\)", ent[ref(ent[v])[0]])
            return [float(x) for x in m.group(1).split(",")]
        total = 0
        for e in ent.values():
            if not e.startswith("EDGE_CURVE"):
                continue
            r = ref(e)
            d, c = math.dist(pt(r[0]), pt(r[1])), ent.get(r[2], "")
            if c.startswith(("SURFACE_CURVE", "SEAM_CURVE")):
                c = ent.get(ref(c)[0], "")
            if c.startswith("CIRCLE"):
                R = float(c.rstrip(") ").split(",")[-1])
                d = 2 * math.pi * R if r[0] == r[1] else 2 * R * math.asin(min(1, d / 2 / R)) if R else d
            total += d
        return total / 25.4 or None
    except (OSError, KeyError, AttributeError, ValueError, IndexError):
        return None


def at_qty(table, n):
    """Read a {"1":..,"2":..,"10":..} table at any count, straight lines on a log scale, flat past the end."""
    pts = sorted((int(k), v) for k, v in table.items())
    n = max(1, n)
    for (a, x), (b, y) in zip(pts, pts[1:]):
        if a <= n <= b:
            return x + (y - x) * math.log(n / a) / math.log(b / a)
    return pts[-1][1]


def number(v, default=None):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else default


class Pricer:
    def __init__(self, root, prices):
        self.root, self.p, self.problems = root, prices, []
        self.by_file = {k.split("/")[-1]: v for k, v in prices["groma_files"].items()}

    def say(self, where, what):
        self.problems.append(f"{where}: {what}")

    # ---- sheet metal
    def sheet(self, metal, t, w, h, bends, tap, csk, edge, n):
        """Price of one piece when n are made at once, before any finish."""
        area, s = w * h, self.p["sheet"]
        if metal == "al5052":
            at = {q: c["fixed"] + c["vol"] * area * t + c["root"] * area ** .5 + c["bend"] * bends for q, c in s["al5052"]["at"].items()}
            return at_qty(at, n) + (at_qty({"1": 1, "2": .7, "10": .4}, n) * self.holes(tap, csk))
        m = s["steel"]
        c = m["one_piece"]
        setup = c["fixed"] + c["bend_setup"] * (bends > 0) + c["tap_setup"] * (tap > 0) + c["csk_setup"] * (csk > 0)
        rest = c["vol"] * area * t + c["root"] * area ** .5 + (c["edge_t"] * t + c["edge"]) * edge + c["bend"] * bends + c["tap"] * tap + c["csk"] * csk
        f = {"steel": 1, "galv": s["galv_factor"]["value"]}.get(metal, s["other_metal_factor"]["value"])
        return f * (setup / n + rest * at_qty(m["variable_at"], n))

    def holes(self, tap, csk):
        c = self.p["sheet"]["steel"]["one_piece"]
        return c["tap_setup"] * (tap > 0) + c["tap"] * tap + c["csk_setup"] * (csk > 0) + c["csk"] * csk

    def finish(self, process, bare, weight, area, n):
        f = self.p["finish"]
        text = str(process or "").lower()
        if bare in ("steel", "galv", "other") and "zinc" in text and bare != "galv":
            z = f["zinc"]
            return max(z["min_each"], z["per_lb"] * weight), "Zinc plating"
        if "powder" in text:
            w = f["powder"]
            return max(w["min_each"], area * at_qty(w["per_in2_at"], n)), "Powder coat"
        if "spray paint" in text and bare != "galv":
            w = f["spray"]
            return max(w["min_each"], area * w["per_in2"]), "Spray paint"
        return 0, None

    def relative(self, base):
        """The same Groma part, or the nearest width of it, that OSH Cut gave a price for."""
        g = self.by_file.get(base)
        if g and "usd" in g:
            return base, g
        m = re.fullmatch(r"(.+)-(\d+)-in", base)
        if m:
            near = [(abs(int(k[len(m[1]) + 1:-3]) - int(m[2])), k) for k, v in self.by_file.items()
                    if "usd" in v and re.fullmatch(re.escape(m[1]) + r"-\d+-in", k)]
            if near:
                return min(near)[1], self.by_file[min(near)[1]]
        return None, None

    def piece(self, f, where, process):
        """One made file: {"at": fn(n), "source", "confidence", "miss", "finish", "bare"} or None."""
        path, material = str(f.get("path") or ""), str(f.get("material") or "").lower()
        base = re.sub(r"\.(step|stp)$", "", os.path.basename(path), flags=re.I)
        if not path:
            self.say(where, "a file has no path")
        if material == "bought":
            return None
        new = self.newer(f, where, material, base)
        if new is not False:
            return new
        m = re.match(r"(steel|al5052|galv|wood-[a-z]+|rod-[a-z]+|glass|[a-z0-9]+)[a-z-]*?-?(\d*\.?\d+)$", material)
        kind, t = (m[1], float(m[2])) if m else (material or "steel", None)
        if not m:
            self.say(where, f"material '{material}' not understood")
        blank = f.get("blank_in")
        blank = [number(v) for v in blank] if isinstance(blank, (list, tuple)) else []
        weight = number(f.get("weight_lb"))
        if kind.startswith("rod"):
            L = max([v for v in blank if v] or [0])
            if not L:
                self.say(where, "bar length unknown, left out")
                return None
            r = self.p["rod"]
            return dict(at=lambda n: r["per_in"] * r["waste"] * L, source=f"5/8 in bar by length: {r['source']}", confidence="estimate", miss=.2, finish=lambda n: 0)
        if kind.startswith(("wood", "glass")):
            if len(blank) < 2 or not all(blank[:2]):
                self.say(where, "blank size unknown, left out")
                return None
            a = blank[0] * blank[1] / 144
            if kind.startswith("glass"):
                g = self.p["glass"]
                return dict(at=lambda n: g["each"] + g["per_ft2"] * a, source=g["source"], confidence="estimate", miss=.5, finish=lambda n: 0)
            g = self.p["wood"]
            thick = max(1, (t or .75) + .2)
            return dict(at=lambda n: g["work_each"] + g["per_board_foot"] * g["waste"] * a * thick, source=g["source"], confidence="estimate", miss=.4, finish=lambda n: 0)
        metal = kind if kind in ("steel", "al5052", "galv") else "other"
        if metal == "other":
            self.say(where, f"no prices for '{material}', guessed from mild steel")
        t = t or .188
        rho = DENSITY["al5052" if metal == "al5052" else "steel"]
        known = self.by_file.get(base, {}) if f.get("source") == "groma" else {}
        if len(blank) < 2 or not all(blank[:2]):
            if weight:
                side = (weight / rho / t * 1.25) ** .5
                blank = [side, side]
                self.say(where, "blank size missing, worked out from the weight")
            elif known.get("blank_in"):
                blank = known["blank_in"]
            else:
                self.say(where, "no blank size and no weight, left out")
                return None
        w, h = blank[:2]
        if weight is None:
            weight = w * h * t * rho * .85
            self.say(where, "weight missing, worked out from the blank")
        elif weight > w * h * t * rho * 1.08:
            self.say(where, f"weight {weight} lb is more than its blank can hold ({w * h * t * rho:.2f} lb)")
        counts = []
        for k in ("bends", "holes_tapped", "countersinks"):
            v = number(f.get(k))
            if v is None:
                self.say(where, f"{k} missing, taken as 0")
            counts.append(v or 0)
        edge = self.by_file.get(base, {}).get("edge_in") if f.get("source") == "groma" else step_edge_length(os.path.join(self.root, path))
        if edge is None:
            edge = 4 * (w + h) * 1.4
            self.say(where, "STEP file not read, so its cut length is a guess")
        mine = lambda n, tt=t: self.sheet(metal, tt, w, h, *counts, edge, n)
        cover = self.p["sheet"].get("al5052" if metal == "al5052" else "steel")
        tested = min(abs(t - x) for x in cover["thickness_with_prices"]) < .004 and metal in ("steel", "al5052")
        out = dict(finish=lambda n: self.finish(process, metal, weight, w * h, n)[0], finish_name=self.finish(process, metal, weight, w * h, 1)[1], slow=not (counts[1] or counts[2]))
        g = known if "usd" in known else None
        if g and metal == "steel":
            return dict(out, at=lambda n: g["usd"] * mine(n) / mine(1), slow_usd=g.get("slow"), confidence="quoted", miss=.05,
                        source=f"OSH Cut's price for this Groma file, {base}. More than one: scaled")
        name, rel = (None, None) if f.get("source") == "groma" or metal != "steel" or t not in (.188, .1875, .25) else self.relative(base)
        if rel and abs(rel["t"] - t) < .004:
            theirs = self.sheet("steel", rel["t"], *rel["blank_in"], rel["bends"], rel["tap"], rel["csk"], rel["edge_in"], 1)
            k = rel["usd"] / theirs
            k = max(.85, min(1.15, k))              # one file's luck should not carry too far
            return dict(out, at=lambda n: k * mine(n), confidence="estimate", miss=.12, source=f"Model, set against OSH Cut's ${rel['usd']:.2f} for Groma's {name}")
        why = "" if tested else " Weak: no shop price behind this metal and thickness."
        return dict(out, at=mine, confidence="estimate", weak=not tested, miss=.15 if tested else .35,
                    source=("Model from SendCutSend prices." if metal == "al5052" else "Model from OSH Cut and SendCutSend prices.") + why)

    def newer(self, f, where, material, base):
        """Bar, thin rod, plywood, acrylic and prints. False if the material is none of these, None if it can't be priced."""
        blank = f.get("blank_in")
        blank = [number(v) for v in blank] if isinstance(blank, (list, tuple)) else []
        plain = lambda each, g, source, miss=.35: dict(at=lambda n: each, source=source, confidence=g["confidence"], miss=miss, finish=lambda n: 0)
        long = number(f.get("length_in")) or max([v for v in blank if v] or [0])
        if material.startswith("bar-"):
            g = self.p["hardware"][self.p["bar"]["hardware_id"]]
            if not long:
                self.say(where, f"{base}: no length_in, left out")
                return None
            top = (g["high"] * long + g["high_fee"]) / (g["price"] * long + g["fee"]) - 1
            return dict(plain(g["price"] * long + g["fee"], g, f"{long:g} in of 1 x 1 in T-slot bar, one cut. {g['source'][0].upper() + g['source'][1:]}", .1), over=top)
        if material.startswith("rod") and (number(float(material.rsplit("-", 1)[1])) if re.search(r"-\d*\.?\d+$", material) else 9) <= self.p["thin_rod"]["up_to_in"]:
            g = self.p["thin_rod"]
            if not long:
                self.say(where, f"{base}: rod length unknown, left out")
                return None
            return plain(g["per_in"] * g["waste"] * long, g, f"{long:g} in of rod. {g['source']}", .2)
        if material.startswith("pine-"):
            g = self.p["pine"]
            b = g["boards"].get(material[5:])
            if not b or not long:
                self.say(where, f"{base}: no board price for '{material}' or no length_in, left out")
                return None
            each = b["board_usd"] / b["board_ft"] / 12 * g["waste"] * long
            return dict(plain(each, b, f"{long:g} in of {material[5:]} pine. Home Depot, ${b['board_usd']:.2f} for {b['board_ft']} ft" + (", a guess between its neighbors" if b["confidence"] != "listed" else ""), .1), link=b["link"], whole=b["board_usd"], over=.5)
        if material.startswith("print"):
            g, grams = self.p["print"], number(f.get("grams"))
            kind = material.rsplit("-", 1)[-1]
            if kind not in g["per_kg"]:
                self.say(where, f"{base}: no filament price for '{material}', PETG's was used")
            if not grams:
                self.say(where, f"{base}: printed, but no grams, left out")
                return None
            return dict(plain(grams / 1000 * g["per_kg"].get(kind, g["per_kg"]["petg"]) * g["waste"], g, f"{grams:g} g of filament. {g['source']}. {g['note']}", .3), over=g["high_factor"] - 1, grams=grams)
        for name in ("plywood", "acrylic"):
            if material.startswith(name):
                g = self.p[name]
                if len(blank) < 2 or not all(blank[:2]):
                    self.say(where, f"{base}: blank size unknown, left out")
                    return None
                t = material[len(name) + 1:]
                table = {float(k): v for k, v in g["per_ft2"].items()}
                near = min(table, key=lambda k: abs(k - (float(t) if re.fullmatch(r"\d*\.?\d+", t) else .5)))
                if str(near) != t and f"{near:g}" != t:
                    self.say(where, f"{base}: no price for '{material}', the {near:g} in one was used")
                return plain(g["work_each"] + table[near] * g["waste"] * blank[0] * blank[1] / 144, g, g["source"], .4)
        return False

    # ---- bought things
    def item(self, key, size, where):
        key = self.p["aliases"].get(key, key)
        for table in ("hardware", "bought"):
            it = self.p[table].get(key)
            if it:
                price = it["price"]
                if isinstance(price, dict):
                    price = price.get(size) or price.get(min(price, key=lambda k: abs(int(k) - (int(size) if size.isdigit() else 24))))
                return table, price, it
        for it in self.p["patterns"]:                       # small fasteners by kind, for ids with no price of their own
            if re.search(it["match"], key):
                return "hardware", it["price"], it
        self.say(where, f"no price for '{key}'")
        return None, None, None

    def part(self, slug, cat):
        out, sizes = {}, cat.get("sizes")
        if not isinstance(sizes, dict) or not sizes:
            self.say(slug, "no sizes")
            return out
        for size, s in sizes.items():
            size, where = str(size), f"{slug} {size}"
            if not isinstance(s, dict):
                self.say(where, "size is not a table")
                continue
            made, hardware, bought = dict.fromkeys(QTY, 0.0), 0.0, 0.0
            low = high = 0.0
            lines, conf, weak, missing, have, fin, grams = [], [], False, 0, set(), {}, 0
            files = s.get("files")
            if not isinstance(files, list) or not files:
                files = []
                self.say(where, "no files")
            for f in files:
                if not isinstance(f, dict):
                    self.say(where, "a file is not a table")
                    continue
                if any(os.path.basename(str(f.get("path"))).startswith(k) for k in self.p["counted_in_a_set"]):
                    continue                                    # the one piece to print. The set that shows them all is what is counted
                n = number(f.get("qty"))
                if not n:
                    self.say(where, "file count missing, taken as 1")
                    n = 1
                mat = str(f.get("material") or "")
                have.add(mat.split("-")[0])
                r = self.piece(f, where, cat.get("process"))
                if r is None:
                    missing += mat != "bought"
                    continue
                for q in QTY:
                    k = n * int(q)
                    made[q] += n * (r["at"](k) + r["finish"](k))
                one, coat = r["at"](n), r["finish"](n)
                lines.append(dict(what=os.path.basename(str(f.get("path"))).rsplit(".", 1)[0], qty=n, each=round(one, 2), source=r["source"], confidence=r["confidence"], **({"link": r["link"]} if r.get("link") else {})))
                if coat:
                    fin.setdefault(r["finish_name"], []).append(n * coat)
                slow = r.get("slow_usd") or (one * self.p["sheet"]["slow_service_factor"]["value"] if r.get("slow") and "steel" in mat else one)
                low += n * (min(slow, one) * (1 - r["miss"]) + coat * .6)
                high += n * (one * (1 + r.get("over", r["miss"])) + coat * 2)
                grams += n * r.get("grams", 0)
                conf.append(r["confidence"])
                weak |= r.get("weak", False)
            for name, v in fin.items():
                src = self.p["finish"][{"Z": "zinc", "P": "powder", "S": "spray"}[name[0]]]
                lines.append(dict(what=name, qty=1, each=round(sum(v), 2), source=src["source"], confidence=src["confidence"]))
                conf.append(src["confidence"])
            wanted = []
            hw = s.get("hardware")
            if hw is None:
                self.say(where, "no hardware list")
            for x in hw if isinstance(hw, list) else []:
                if isinstance(x, dict) and x.get("id"):
                    q = number(x.get("qty"))
                    if q is None:
                        self.say(where, f"count missing for {x['id']}, taken as 1")
                    wanted.append((str(x["id"]), 1 if q is None else q, None))
                else:
                    self.say(where, f"hardware entry not understood: {x}")
            listed = {self.p["aliases"].get(w[0], w[0]) for w in wanted}
            lit = any(i.startswith("led-bar") for i in listed)
            extra = any(i in self.p["bought"] for i in listed)      # the catalog has its own list of bought things
            for x in self.p["bought_by_groma_part"].get(str(cat.get("groma") or ""), []):
                if x["id"] in listed or x.get("optional") or x.get("first") is False or (x.get("either") == "wall" and cat.get("fit") != "as-is"):
                    continue
                if x["id"].startswith("rod") and "rod" in have:
                    continue
                if x["id"].startswith("led-bar") and lit:
                    continue
                if extra:
                    self.say(where, f"'{x['id']}' is in Groma's list but not in the catalog's, so it is not counted")
                    continue
                q = x["qty"]
                if isinstance(q, dict):
                    q = q.get(size) or min(q.values())
                wanted.append((x["id"], q, x["what"]))
            for key, q, what in wanted:
                table, price, it = self.item(key, size, where)
                if it is None:
                    missing += 1
                    lines.append(dict(what=what or key, qty=q, each=None, source="No price found", confidence="estimate"))
                    continue
                fee = it.get("fee", 0)
                cost = price * q + fee
                if table == "hardware":
                    hardware += cost
                else:
                    bought += cost
                lines.append(dict(what=what or key, qty=q, each=price, source=it["source"], confidence=it["confidence"], **({"link": it["link"]} if it.get("link") else {})))
                if fee:
                    lines.append(dict(what="Saw cut", qty=1, each=fee, source=it["source"], confidence=it["confidence"]))
                slack = .1 if it["confidence"] == "listed" else .35
                low += cost * (1 - slack)
                high += it["high"] * q + it.get("high_fee", fee) if "high" in it else cost * (1 + slack)
                conf.append(it["confidence"])
            each = {q: round(made[q] + hardware + bought, 2) for q in QTY}
            # a cheap guess, such as a few washers, should not set the word for the whole part
            big = [l["confidence"] for l in lines if (l["each"] or 0) * l["qty"] >= .15 * each["1"]] or conf or ["estimate"]
            res = dict(made={q: round(v, 2) for q, v in made.items()}, hardware=round(hardware, 2), bought=round(bought, 2), each=each,
                       low=round(min(low, each["1"]), 2), high=round(max(high, each["1"]), 2),
                       confidence="estimate" if missing else min(big, key=lambda c: CATS.get(c, 0)), lines=lines)
            if weak:
                res["weak"] = True
            if grams:
                res["printed"] = dict(grams=round(grams, 1), note=self.p["print"]["note"])
            if missing:
                res["missing"] = missing
            out[size] = res
        return out

    def fit(self):
        rows = []
        for k in self.p["known_prices"]:
            for q, usd in k["usd"].items():
                p = self.sheet(k["material"], k["t"], *k["blank_in"], k["bends"], k["tap"], k["csk"], k["edge_in"], int(q))
                rows.append((k["shop"], k["name"], f"{k['material']}-{k['t']:g}", q, usd, round(p, 2), p / usd - 1, k["in_fit"]))
        return rows


def main(argv):
    root = os.path.abspath(argv[argv.index("--root") + 1]) if "--root" in argv else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(root, "prices.json"), encoding="utf-8") as f:
        prices = json.load(f)
    P = Pricer(root, prices)
    rows = P.fit()
    groups = {}
    for r in rows:
        groups.setdefault(f"{r[0]} {r[2].split('-')[0]}" + ("" if r[7] else ", not in the fit"), []).append(r)
    if "--fit" in argv:
        for r in rows:
            print(f"{r[0]:12} {r[1][:38]:38} {r[2]:13} x{r[3]:3} real ${r[4]:7.2f}  model ${r[5]:7.2f}  {r[6]:+.0%}")
    fit = {"by_group": {}, "left_out_test_steel": prices["sheet"]["steel"]["typical_miss"]}
    for g, rr in sorted(groups.items()):
        e = [abs(r[6]) for r in rr]
        worst = max(rr, key=lambda r: abs(r[6]))
        fit["by_group"][g] = dict(prices=len(rr), mean_miss=round(sum(e) / len(e), 3), worst_miss=round(worst[6], 3), worst=worst[1])
        print(f"fit, {g}: {len(rr)} prices, mean miss {sum(e) / len(e):.1%}, worst {worst[6]:+.0%} ({worst[1]} x{worst[3]})")
    e = [abs(r[6]) for r in rows]
    fit.update(prices=len(rows), mean_miss=round(sum(e) / len(e), 3))
    parts, folder = {}, os.path.join(root, "catalog")
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if name.startswith("_") or not name.endswith(".json"):
            continue
        slug = name[:-5]
        try:
            with open(os.path.join(folder, name), encoding="utf-8-sig") as f:
                cat = json.load(f)
            if not isinstance(cat, dict):
                raise ValueError("not a table")
            if cat.get("slug") not in (None, slug):
                P.say(slug, f"slug inside says '{cat['slug']}', the file name was used")
            parts[slug] = P.part(slug, cat)
        except Exception as x:                       # one bad file must not stop the rest
            P.say(slug, f"skipped: {type(x).__name__}: {x}")
    out = {"asof": prices["asof"],
           "about": "Estimates in US dollars, before tax and freight. Not quotes. 'each' is one part made, with its bolts and bought items, when you order 1, 2 or 10 of it; low and high are the likely range for one. 'confidence' is the weakest word among lines worth 15 percent or more of the price, for one. "
                    "Unchanged Groma files use the price OSH Cut asked for that file. The rest come from a model of those prices. Prices for 2 and 10 lean on one SendCutSend quote for steel. "
                    "Zinc is a guess and assumes everything is plated in one batch: a plating shop's lot minimum, about $%d, is not included. Hardware uses the cheaper TNUTZ prices; high uses 80/20's." % prices["finish"]["zinc"]["lot_minimum"],
           "fit": fit, "parts": parts, "problems": P.problems}
    with open(os.path.join(root, "costs.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print(f"{len(parts)} parts, {sum(map(len, parts.values()))} sizes priced. {len(P.problems)} problems")
    for x in P.problems:
        print(" -", x)
    if "--list" in argv:
        for slug, ss in parts.items():
            for z, r in ss.items():
                print(f"{slug:28} {z:4} made {r['made']['1']:7.2f} hw {r['hardware']:6.2f} bought {r['bought']:6.2f} | 1: {r['each']['1']:7.2f} 2: {r['each']['2']:7.2f} 10: {r['each']['10']:7.2f} | {r['low']:.0f}-{r['high']:.0f} {r['confidence']}{' WEAK' if r.get('weak') else ''}")


if __name__ == "__main__":
    main(sys.argv[1:])

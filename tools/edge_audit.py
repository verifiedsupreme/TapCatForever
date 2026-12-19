"""(1.9.1) Checks the drawings whose texture ends exactly on the edge of the old 256 square.

Before 1.9.1 every cat drawing was rendered inside that square only, so whatever reached past it was cut flat
there (tools/catcanvas.py). A drawing that still ends on that edge is either drawn to end there (a cape's side
drape, a snake's head at the very edge) or cut by something inside its SVG (a clip path or mask that stops at
the square, as Blackfathom Deeps' fade mask did), which the build's guard (catcanvas.CropError) can't see.

This rebuilds each such drawing's SVG and renders it with a far bigger room round the square, its clip paths
and masks that end on the square's edge widened as far: a drawing that then reaches more than MARGIN canvas
units further than its shipped texture is cut. tools/tests/test_cat_clip.py
lists the drawings this has checked (EDGE_OK); a new one on the edge fails it until this has looked at it.

usage: python3 tools/edge_audit.py [drawing key ...]       (all the drawings on the edge when none is named)
"""
import glob, importlib, os, re, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "sets"))
MARGIN = 2          # canvas units (1 unit of the 256 square: the anti-aliased edge)
ROOM = 256          # units drawn past each side of the square here (catcanvas.PAD is 64)
RX = re.compile(r'"([^"]+)"\]\s*=\s*\{\s*"([^"]+)",\s*(-?\d+),\s*(-?\d+),\s*(\d+),\s*(\d+),')


def shipped():
    files = ["VectorData.lua"] + ["Sets/" + f for f in sorted(os.listdir(os.path.join(ROOT, "Sets"))) if f.endswith(".lua")]
    out = {}
    for f in files:
        for m in RX.finditer(open(os.path.join(ROOT, f), encoding="utf-8").read()):
            k, t, x, y, w, h = m.groups(); out[k] = (int(x), int(y), int(w), int(h))
    return out


def on_edge(vec):
    return sorted(k for k, (x, y, w, h) in vec.items() if x == 0 or y == 0 or x + w == 512 or y + h == 512)


def sources(keys):
    """the SVG of each drawing: {key: svg}; a cosmetic split into a/b/f layers gives its whole drawing"""
    import vector_items as V
    want = set(keys)
    arts = {k.split(":")[1] for k in keys if k.startswith("cos:")}
    out = {}
    for mod in sorted(glob.glob(os.path.join(HERE, "sets", "*.py"))):
        try:
            SET = importlib.import_module(os.path.basename(mod)[:-3]).SET
        except Exception:
            continue
        for p in SET["pieces"]:
            if p["art"] not in arts: continue
            if p.get("svg") and "cos:%s:f" % p["art"] in want: out["cos:%s:f" % p["art"]] = V.svg(p["svg"], cel=p.get("cel", True))
            for name, body in (p.get("layers") or {}).items():
                cel = False
                if isinstance(body, tuple): body, cel = body
                if "cos:%s:%s" % (p["art"], name) in want: out["cos:%s:%s" % (p["art"], name)] = V.svg(body, cel=cel)
    for l in open(os.path.join(HERE, "item_specs", "cosmetics.txt")):
        l = l.strip()
        if not l or l.startswith("#"): continue
        art, kind, sp = [x.strip() for x in l.split("|")]
        if art not in arts: continue
        svg = V.svg(V.render(sp, kind, art)[""])
        for part in "abf":
            if "cos:%s:%s" % (art, part) in want: out["cos:%s:%s" % (art, part)] = svg
    # item icons (tools/build_vector_art.py)
    import json
    groups = json.load(open(os.path.join(HERE, "item_specs", "groups.json")))
    two = set(json.load(open(os.path.join(HERE, "item_specs", "two_handed.json"))))
    KIND = {"head": "head", "back": "back", "chest": "chest", "belt": "belt", "neck": "neck", "ring": "ring", "shield": "shield",
            "held": "held", "shoulder": "shoulder"}
    FAM = {"w_sword": "sword", "w_axe": "axe", "w_mace": "mace", "w_dagger": "dagger", "w_staff": "staff", "w_polearm": "polearm",
           "w_fist": "fist", "w_bow": "bow"}
    for g, ks in groups.items():
        if not want & set(ks): continue
        specs = {}
        for l in open(os.path.join(HERE, "item_specs", g + ".txt")):
            l = l.strip()
            if l and not l.startswith("#"):
                i, sp = l.split(":", 1); specs[int(i)] = sp.strip()
        fam = FAM.get(g) or KIND[g]
        for i, key in enumerate(ks):
            if key not in want: continue
            sp = specs[i]
            first = sp.split()[0]
            if ":" not in first or "=" in first:
                sp = fam + ":" + sp if "=" not in first else fam + ": " + sp
            kind = KIND.get(g) or ("weapon2" if key in two else "weapon1")
            layers = V.render(sp, kind, key)
            if kind == "ring": layers = {"": layers["_down"]}
            out[key] = V.svg(layers[""])
    return out


def widen_clips(svg):
    """the same SVG with every clip path and mask that ends on the square's edge reaching ROOM units further,
    so a drawing cut by one inside its SVG shows how far it really goes"""
    def widen(tag):
        def num(name):
            m = re.search(r'\b%s="(-?[\d.]+)"' % name, tag)
            return (float(m.group(1)), m) if m else (None, None)
        x, _ = num("x"); y, _ = num("y"); w, _ = num("width"); h, _ = num("height")
        if None in (x, y, w, h): return tag
        if x <= 0: w += x + ROOM; x = -ROOM
        if x + w >= 256: w = 256 + ROOM - x
        if y <= 0: h += y + ROOM; y = -ROOM
        if y + h >= 256: h = 256 + ROOM - y
        for name, v in (("x", x), ("y", y), ("width", w), ("height", h)):
            tag = re.sub(r'\b%s="-?[\d.]+"' % name, '%s="%g"' % (name, v), tag, count=1)
        return tag
    def block(m):
        open_tag, body, close = m.group(1), m.group(2), m.group(3)
        if open_tag.startswith("<mask"): open_tag = widen(open_tag)
        body = re.sub(r"<rect\b[^>]*>", lambda r: widen(r.group(0)), body)
        return open_tag + body + close
    return re.sub(r"(<(?:clipPath|mask)\b[^>]*>)(.*?)(</(?:clipPath|mask)>)", block, svg, flags=re.S)


def audit(keys):
    vec = shipped()
    svgs = sources(keys)
    work = tempfile.mkdtemp(prefix="edge_audit_")
    names = {}
    for i, (k, svg) in enumerate(sorted(svgs.items())):
        names[k] = "d%04d" % i
        open(os.path.join(work, names[k] + ".svg"), "w").write(
            widen_clips(svg).replace('viewBox="0 0 256 256"', 'viewBox="%d %d %d %d"' % (-ROOM, -ROOM, 256 + 2 * ROOM, 256 + 2 * ROOM), 1))
    subprocess.check_call(["node", os.path.join(HERE, "render_svg.js"), work, str(2 * (256 + 2 * ROOM))])
    cut, ok, missing = [], [], []
    for k in keys:
        if k not in svgs: missing.append(k); continue
        a = np.asarray(Image.open(os.path.join(work, names[k] + ".png")).convert("RGBA"))[..., 3]
        ys, xs = np.where(a > 8)
        # 2 px a unit, ROOM units of room: to the 512 canvas (2 canvas units a unit)
        tx0, ty0 = (xs.min() / 2 - ROOM) * 2, (ys.min() / 2 - ROOM) * 2
        tx1, ty1 = ((xs.max() + 1) / 2 - ROOM) * 2, ((ys.max() + 1) / 2 - ROOM) * 2
        if k.startswith("cos:") and k.split(":")[2] in "abf" and len(k.split(":")[2]) == 1:
            # a split cosmetic: its layers together
            boxes = [vec[kk] for kk in ("cos:%s:%s" % (k.split(":")[1], p) for p in "abf") if kk in vec]
            x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
            x1, y1 = max(b[0] + b[2] for b in boxes), max(b[1] + b[3] for b in boxes)
        else:
            x, y, w, h = vec[k]; x0, y0, x1, y1 = x, y, x + w, y + h
        past = {"left": x0 - tx0, "top": y0 - ty0, "right": tx1 - x1, "bottom": ty1 - y1}
        side, d = max(past.items(), key=lambda z: z[1])
        (cut if d > MARGIN else ok).append((k, side, d))
    shutil.rmtree(work, ignore_errors=True)
    return ok, cut, missing


def main():
    os.chdir(ROOT)
    keys = sys.argv[1:] or on_edge(shipped())
    ok, cut, missing = audit(keys)
    for k, side, d in ok: print("whole  %-40s (ends within %.0f canvas units of its drawing)" % (k, max(d, 0)))
    for k, side, d in cut: print("CUT    %-40s %.0f canvas units more past the %s" % (k, d, side))
    for k in missing: print("?      %-40s no source found" % k)
    return 1 if cut or missing else 0


if __name__ == "__main__":
    sys.exit(main())

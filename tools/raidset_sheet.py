"""Contact sheet for a raid set (2.0): the whole set worn and animated, frame by frame, on every class's cat
and on small (compact) cats, with animations on and off. For looking at the art before it ships.

usage: python3 tools/raidset_sheet.py tools/sets/<set>.py OUT_DIR [--frames 10] [--seconds 6]
writes OUT_DIR/sheet_<key>.png:
  row 1  the whole set on a 260 px cat, one frame every seconds/frames (the showpiece's lap)
  row 2  each class's cat in its own fur wearing the set (part way into the animation)
  row 3  small cats (64, 90, 120 px, as in the compact window), the same cat with animations off, each piece alone
It builds the set into OUT_DIR/.build_<key> (tools/setlib.py --out), never into the addon.
"""
import argparse, os, sys
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from set_preview import load_set, build_scratch, renderer_for, label

FURS = [("Warrior", "fur_ginger"), ("Paladin", "fur_cream"), ("Hunter", "fur_peach"), ("Rogue", "fur_midnight"), ("Priest", "fur_snow"),
        ("Shaman", "fur_bluesmoke"), ("Mage", "fur_silver"), ("Warlock", "fur_shadow"), ("Druid", "fur_chocolate")]


def fit(im, size):
    return im.resize((size, size), Image.LANCZOS) if im.size[0] != size else im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("set"); ap.add_argument("out")
    ap.add_argument("--frames", type=int, default=10); ap.add_argument("--seconds", type=float, default=6.0)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    SET = load_set(a.set)
    scratch, lua = build_scratch(SET, os.path.join(a.out, ".build_" + SET["key"]))
    r = renderer_for([(SET, scratch, lua)])
    look = {p["slot"]: p["id"] for p in SET["pieces"]}
    fur = SET.get("preview_fur", "fur_ginger")
    T = 200   # tile size on the sheet
    rows = []
    # row 1: the lap
    cat = r.cat(260)
    r.apply(cat, dict(fur=fur, **look))
    row = []
    dt = a.seconds / a.frames
    for i in range(a.frames):
        k = i % 6
        r.paws(cat, left_down=k not in (1, 2), right_down=k not in (4, 5))
        im = r.frame(cat, dt if i else 0.05)
        row.append(label(fit(im, T), "t = %.1f s" % (i * dt)))
    rows.append(row)
    # row 2: every class's fur
    row = []
    for name, f in FURS:
        c = r.cat(200)
        r.apply(c, dict(fur=f, **look))
        for _ in range(9): r.step(c, 0.1)
        row.append(label(fit(r.paint(c), T), name))
    rows.append(row)
    # row 3: small cats, animations off, each piece alone
    row = []
    for size in (64, 90, 120):
        c = r.cat(size)
        r.apply(c, dict(fur=fur, **look))
        for _ in range(9): r.step(c, 0.1)
        im = r.paint(c)
        tile = Image.new("RGB", (T, T), (30, 26, 38))
        tile.paste(im, ((T - im.size[0]) // 2, (T - im.size[1]) // 2))
        row.append(label(tile, "%d px" % size))
    r.lua.execute("TapCatForever:SetAnimEnabled(false)")
    c = r.cat(200); r.apply(c, dict(fur=fur, **look)); r.step(c, 0.1)
    row.append(label(fit(r.paint(c), T), "animations off"))
    r.lua.execute("TapCatForever:SetAnimEnabled(true)")
    for p in SET["pieces"]:
        c = r.cat(200); r.apply(c, {"fur": fur, p["slot"]: p["id"]})
        for _ in range(9): r.step(c, 0.1)
        row.append(label(fit(r.paint(c), T), p["name"][:30], p.get("word")))
    rows.append(row)
    cols = max(len(x) for x in rows)
    sheet = Image.new("RGB", (cols * T, len(rows) * T + 24), (20, 18, 26))
    d = ImageDraw.Draw(sheet)
    d.text((8, 6), "%s (%s): the whole set, every class, small cats" % (SET["name"], SET.get("raidName", SET["key"])), fill=(255, 220, 140))
    for j, row in enumerate(rows):
        for i, im in enumerate(row): sheet.paste(im, (i * T, 24 + j * T))
    path = os.path.join(a.out, "sheet_%s.png" % SET["key"])
    sheet.save(path)
    print("wrote", path)


if __name__ == "__main__":
    main()

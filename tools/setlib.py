"""Shared pipeline for cosmetic sets: one file per set (tools/sets/<set>.py) builds its own
drawings and data without the global art build (tools/build_vector_art.py).

A set file defines SET (see tools/sets/README.md) and ends with `if __name__ == "__main__": main(SET)`.
  python3 tools/sets/<set>.py            writes Art/v/k_<art>_<layer>.tga, Art/<art>.tga (small fallback
                                          for the old pixel cat) and Sets/<Lua>.lua
  python3 tools/sets/<set>.py --out DIR   writes the same into DIR (DIR/v, DIR/<Lua>.lua), for previews
Everything is drawn in the 256-unit cosmetics canvas of tools/vector_items.py (the cat's body
space; head pieces in head space with HEAD), rendered with Chromium (tools/render_svg.js) with room
around the square (tools/catcanvas.py: a drawing may reach past it), cropped and placed on the 512-unit
canvas of CatVector.lua. Main drawings get the cel shading; animation
layers (flipbook frames, glows, masks) don't unless they ask for it.
"""
import argparse, os, shutil, subprocess, sys, tempfile
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import vector_items as V
import catcanvas
from make_art import write_tga

# drawing helpers for set files
from vector_items import P, LN, CI, EL, RC, GEM, GLOW, INK, C, light, darker, mirror, HEAD_TF, RIGHT_HAND, LEFT_HAND, DRAPE_OUT, DRAPE_IN, DRAPE_EDGE, BODY_OUT, qpts, shoulder_one, SH_C
def HEAD(s): return "<g %s>%s</g>" % (HEAD_TF, s)
def RHAND(s): return "<g %s>%s</g>" % (RIGHT_HAND, s)
def BOTH(s): return s + mirror(s, 128)
def K(art, layer="f"): return "cos:%s:%s" % (art, layer)

def pow2(n):
    p = 8
    while p < n: p *= 2
    return p

def lua(v, ind=""):
    """Python data -> Lua table literal"""
    if v is None: return "nil"
    if v is True: return "true"
    if v is False: return "false"
    if isinstance(v, (int,)): return str(v)
    if isinstance(v, float): return ("%.4f" % v).rstrip("0").rstrip(".")
    if isinstance(v, str): return '"%s"' % v.replace("\\", "\\\\").replace('"', '\\"')
    if isinstance(v, (list, tuple)):
        inner = [lua(x, ind + "  ") for x in v]
        one = "{ " + ", ".join(inner) + " }"
        if len(one) < 110 and "\n" not in one: return one
        return "{\n" + "".join(ind + "  " + x + ",\n" for x in inner) + ind + "}"
    if isinstance(v, dict):
        def key(k): return k if k.isidentifier() else "[%s]" % lua(k)
        inner = ["%s = %s" % (key(k), lua(x, ind + "  ")) for k, x in v.items() if x is not None]
        one = "{ " + ", ".join(inner) + " }"
        if len(one) < 110 and "\n" not in one: return one
        return "{\n" + "".join(ind + "  " + x + ",\n" for x in inner) + ind + "}"
    raise TypeError(v)

def emit(png, tex_path):
    """crop to the drawing, pad to powers of two, write a TGA; returns (x, y, w, h, u, v) in the 512 canvas
    (1.9.1: x and y are negative or past 512 for a drawing that reaches outside the 256 square)"""
    return catcanvas.emit(png, tex_path, 1)

def pixel_fallback(png, path):
    """the old pixel cat's 64x64 texture: the drawing's 256 square shrunk"""
    im = catcanvas.square(png, 1).resize((64, 64), Image.LANCZOS)
    write_tga(im, path)

def glow_fallback(col, path, shape="ring"):
    """an effect's base texture (drawn by Cat.lua behind or over the cat): a soft ring of colour, or
    (1.8.0, a piece's "glow_shape": "ground") a wide flat glow low down, on the ground under the paws"""
    import math
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0)); px = im.load()
    for y in range(64):
        for x in range(64):
            if shape == "ground":
                d = math.hypot((x - 31.5) / 28.0, (y - 50.5) / 9.0)
                a = max(0.0, 1 - d) ** 1.2
            else:
                d = math.hypot(x - 31.5, y - 33.5) / 30
                a = max(0.0, 1 - abs(d - 0.72) / 0.28) ** 1.6 * 0.75 + max(0.0, 1 - d) ** 2 * 0.25
            px[x, y] = (int(col[0] * 255), int(col[1] * 255), int(col[2] * 255), int(255 * min(1, a)))
    write_tga(im, path)

def build(SET, out=None, work=None):
    """renders every piece and layer of SET. out=None writes into the addon (Art/v, Art, Sets);
    out=DIR writes DIR/v/*.tga, DIR/<art>.tga and DIR/<Lua>.lua instead. Returns the Lua file path."""
    assert not (SET.get("zone") and SET.get("foreverDungeon")), "a set has a zone (Adventure) or a foreverDungeon, not both"
    assert not (SET.get("realRaid") and (SET.get("zone") or SET.get("foreverDungeon"))), "a realRaid set has no zone or foreverDungeon"
    assert not (SET.get("advRaid") and (SET.get("zone") or SET.get("foreverDungeon") or SET.get("realRaid"))), "an advRaid set has no zone, foreverDungeon or realRaid"
    assert not SET.get("advRaid") or SET.get("raidName"), "an advRaid set names its raid (raidName)"
    # (2.0 review) a raid set's glows (additive pulses) show at smallA of their strength on small cats (under 90 px,
    # CatAnim.lua), so a compact window's cat isn't a blob of glow
    if SET.get("advRaid"):
        for p in SET["pieces"]:
            for L in p.get("anim", []):
                if L.get("kind") == "pulse" and L.get("blend") == "ADD":
                    L.setdefault("smallA", 0.3 if L.get("sprite") == "a_catglow" else 0.45)
    art_dir = os.path.join(out, "v") if out else os.path.join(ROOT, "Art", "v")
    pix_dir = out if out else os.path.join(ROOT, "Art")
    lua_dir = out if out else os.path.join(ROOT, "Sets")
    for d in (art_dir, pix_dir, lua_dir): os.makedirs(d, exist_ok=True)
    work = work or tempfile.mkdtemp(prefix="set_%s_" % SET["key"])
    shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
    jobs = []   # (art, layer name, kind)
    for p in SET["pieces"]:
        art = p["art"]
        if p.get("svg"):
            # (1.9.0) "cel": False draws a piece without the cel shading's white top-left edge, for black
            # pieces that light their own edges (Onyxia's Brood: the white band turned thin black spikes grey)
            open(os.path.join(work, "%s__f.svg" % art), "w").write(V.svg(p["svg"], cel=p.get("cel", True)))
            jobs.append((art, "f", p["kind"]))
        for name, body in (p.get("layers") or {}).items():
            cel = False
            if isinstance(body, tuple): body, cel = body
            open(os.path.join(work, "%s__%s.svg" % (art, name)), "w").write(V.svg(body, cel=cel))
            jobs.append((art, name, "anim"))
    catcanvas.render(work, 1)
    # (1.8.0) a tap or pet effect piece: "sprites", small drawings in a 64-unit box, become the burst
    # sprites Art/v/t_<art>.tga (and t_<art>_2.tga ... for more than one; the item then lists them in arts)
    sprite_work = os.path.join(work, "sprites")
    sprite_jobs = []
    for p in SET["pieces"]:
        for i, body in enumerate(p.get("sprites") or []):
            name = "t_" + p["art"] + ("" if i == 0 else "_%d" % (i + 1))
            os.makedirs(sprite_work, exist_ok=True)
            open(os.path.join(sprite_work, name + ".svg"), "w").write(
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">%s</svg>' % body)
            sprite_jobs.append(name)
    if sprite_jobs:
        subprocess.check_call(["node", os.path.join(HERE, "render_svg.js"), sprite_work, "64"])
        for name in sprite_jobs:
            write_tga(Image.open(os.path.join(sprite_work, name + ".png")).convert("RGBA"), os.path.join(art_dir, name + ".tga"))
    vec = {}
    for art, name, kind in jobs:
        tex = "k_%s_%s" % (art, name)
        r = emit(os.path.join(work, "%s__%s.png" % (art, name)), os.path.join(art_dir, tex + ".tga"))
        if r: vec[K(art, name)] = [tex, r[0], r[1], r[2], r[3], round(r[4], 4), round(r[5], 4), kind]
    pieces = []
    for p in SET["pieces"]:
        art = p["art"]
        if p["slot"] == "effect" and p.get("glow_draw"):
            # (1.9.0) an effect that draws its own base texture (Onyxia's Brood: a still pool of fire, what
            # shows with animations off); glow_draw(path) writes the TGA
            p["glow_draw"](os.path.join(pix_dir, art + ".tga"))
        elif p["slot"] == "effect":
            glow_fallback(p.get("glow", (1, 0.6, 0.2)), os.path.join(pix_dir, art + ".tga"), p.get("glow_shape", "ring"))
        elif p.get("svg"):
            pixel_fallback(os.path.join(work, "%s__f.png" % art), os.path.join(pix_dir, art + ".tga"))
        piece = {k: p.get(k) for k in ("id", "slot", "art", "name", "rarity", "icon", "boss", "word", "fx", "anim")}
        n = len(p.get("sprites") or [])
        if n > 1: piece["arts"] = [art] + ["%s_%d" % (art, i) for i in range(2, n + 1)]
        pieces.append(piece)
    path = os.path.join(lua_dir, SET["lua"] + ".lua")
    with open(path, "w") as f:
        f.write("-- Generated by tools/sets/%s.py (tools/setlib.py). Do not edit by hand: change the set file and run it again.\n" % SET["file"])
        f.write("-- %s\n" % SET.get("about", SET["name"] + " set"))
        f.write("local ADDON, TCF = ...\n")
        body = {"key": SET["key"], "name": SET["name"], "zone": SET.get("zone"), "vec": vec, "pieces": pieces}
        # (1.7.0) a crafted set (a profession's long chase): no zone or bosses, its recipes are in ProfSets.lua
        # (1.7.12) a chest set: no zone, bosses or recipes; chests of its rarity drop its pieces (Core.lua TCF:RollItem)
        # (1.8.0) a Faire set: Sayge's Darkmoon Deck gives its pieces (Faire.lua, FaireContent.lua)
        # (1.8.x) a WoW: Forever dungeon's set: foreverDungeon (a key of TCF.FOREVER_DUNGEONS in
        # RealDungeons.lua) instead of zone; given whole for finishing that dungeon, pieces name its real bosses
        # (1.9.0) a real raid boss's set: realRaid (an Adventure raid tier key, "ony") instead of zone; given
        # whole only for killing that raid's last boss in WoW, never from Adventure (CosmeticSets.lua)
        # (2.0) a raid set: advRaid (the raid's key, "kara"), raidName ("Karazhan"), short (the Item Sets tag) and
        # raidBosses (the raid's bosses, as the Dungeon Journal names them: each piece names one, flavour only)
        # instead of zone; given whole on each cat's first clear of that raid in Adventure (TCF:GrantRaidSet)
        # (2.0) a giveaway set: gift = true; only a TapCat Discord giveaway gives it (Gifts.lua)
        for k in ("prof", "spec", "title", "chest", "faire", "foreverDungeon", "realRaid", "advRaid", "raidName", "short", "raidBosses", "gift"):
            if SET.get(k): body[k] = SET[k]
        f.write("TCF.AddCosmeticSet(%s)\n" % lua(body))
    print("set %s: %d pieces, %d textures -> %s" % (SET["key"], len(pieces), len(vec), path))
    return path

def main(SET):
    ap = argparse.ArgumentParser(description="Build the %s cosmetic set" % SET["name"])
    ap.add_argument("--out", help="write into this folder instead of the addon (for previews)")
    a = ap.parse_args()
    build(SET, a.out)

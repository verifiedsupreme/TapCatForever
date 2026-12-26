"""(2.0) The scenes of the raids past Naxxramas on the Adventure page, in the addon's own cartoon style, drawn with
tools/make_backgrounds.py's primitives (first drawn as samples for the 2.0 plan). A raid's wings share its scene:
each TCF.TIERS row of RaidData.lua names it in its bg field (tools/make_raid_gear.py RAIDS).

usage: python3 tools/make_raid_backgrounds.py <work dir> [preview.png]  -> Art/v/bg_<scene>.tga (512x256)
"""
import os, sys, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
_argv, sys.argv = sys.argv, [sys.argv[0]]
import make_backgrounds as B
from make_backgrounds import *
from make_art import write_tga
from PIL import Image
sys.argv = _argv
W, Hh, FLOOR, INK = B.W, B.Hh, B.FLOOR, B.INK
def tower(x, y, w, h, c, roof, sw=3, win="#ffd65a"):
    s = rect(x, y - h, w, h, c).replace("/>", ' stroke="%s" stroke-width="%d"/>' % (INK, sw))
    s += path("M %d %d L %d %d L %d %d Z" % (x - 6, y - h, x + w / 2, y - h - w * 1.3, x + w + 6, y - h), roof, sw)
    for k in range(3):
        s += rect(x + w / 2 - 5, y - h + 18 + k * 34, 10, 16, win)
    return s
def spire(x, y, w, h, c, sw=3):
    return path("M %d %d L %d %d L %d %d Z" % (x - w / 2, y, x, y - h, x + w / 2, y), c, sw)
NEW = {}
NEW["kara"] = (sky("#241a3a", "#32244e", "#46326a") + moon(410, 52, 24, "#f0e8ff") + particles(61, "#ffffff", 34, 1.3, 0, 110, 0.8)
               + peaks(192, 60, "#2a2238", 62, 5) + tower(220, 192, 70, 120, "#5a5068", "#3a2a5a", 3, "#c8a0ff")
               + tower(170, 192, 40, 70, "#4e465c", "#3a2a5a", 3, "#c8a0ff") + tower(300, 192, 46, 84, "#4e465c", "#3a2a5a", 3, "#c8a0ff")
               + particles(63, "#c8a0ff", 18, 2.2, 40, FLOOR, 0.6) + floor("#3a3446", "#4a4458"))
NEW["bt"] = (sky("#2a5030", "#3a7040", "#5a9a50") + circ(256, 60, 90, "#9aff6a", 0, 0.25) + particles(64, "#c0ff8a", 30, 2.2, 0, 150, 0.8)
             + peaks(192, 80, "#2e4a30", 65, 4) + path("M 150 192 L 160 110 L 200 90 L 256 50 L 312 90 L 352 110 L 362 192 Z", "#6a6a58", 3)
             + "".join(spire(x, 110, 22, 60, "#7a7a64") for x in (175, 337)) + spire(256, 60, 30, 50, "#7a7a64")
             + rect(236, 140, 40, 52, "#9aff5a", 0.8) + circ(256, 160, 34, "#9aff5a", 0, 0.3) + "".join(banner(x, 40, 80, "#3a8a2a", "#d0f070") for x in (60, 452))
             + floor("#3e4a34", "#4e5a42"))
# (review) Sunwell Plateau: the Sunwell itself, a shining well in a white and gold elven court on Quel'Danas, red and
# gold elven spires and Eversong's golden trees, its light rising into a morning sky (no sand: it isn't a desert)
def elfspire(x, y, h, w=30, c="#f4ecd8", roof="#c0302a", trim="#f2c14e", sw=3):
    s = rect(x - w / 2, y - h, w, h, c).replace("/>", ' stroke="%s" stroke-width="%d"/>' % (INK, sw))
    s += path("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (x - w / 2 - 6, y - h, x - w / 2, y - h - w * 0.9, x, y - h - w * 2.2, x + w / 2, y - h - w * 0.9, x + w / 2 + 6, y - h), roof, sw)
    s += rect(x - w / 2, y - h + 4, w, 5, trim) + path("M %d %d q 6 -12 12 0 v 18 h -12 Z" % (x - 6, y - h * 0.62), "#ffe88a", 2)
    return s
NEW["sunwell"] = (sky("#4a8ad8", "#7ab0e8", "#c8e0f4") + sun(410, 54, 22, "#fff4b0") + clouds(66, 3)
                  + "".join(roundtree(x, 192, r, "#f0b030") for x, r in ((30, 28), (482, 30)))
                  + elfspire(96, 192, 92, 34) + elfspire(150, 192, 60, 26) + elfspire(416, 192, 92, 34) + elfspire(362, 192, 60, 26)
                  + rect(240, 0, 32, 160, "#fffbd0", 0.35) + rect(248, 0, 16, 160, "#ffffff", 0.45)
                  + ell(256, 176, 70, 18, "#e8e0d0", 3) + ell(256, 172, 54, 12, "#fff4a0", 2) + circ(256, 160, 34, "#fffbd0", 0, 0.5)
                  + particles(67, "#fff0a0", 30, 2.6, 20, FLOOR, 0.85) + floor("#e8e4dc", "#c8a040"))
NEW["ssc"] = (rect(0, 0, W, Hh, "#0e2a44") + stalactites("#163a5a", 71) + cavewalls("#123250") + "".join(pillar(x, FLOOR, 120, "#2a6a7a", "#3a8a9a") for x in (110, 402))
              + particles(72, "#9fe4ff", 40, 3, 20, FLOOR, 0.6) + path("M 200 192 Q 256 110 312 192 Z", "#1e5a6a", 3) + circ(256, 150, 12, "#c8fbff", 0, 0.8)
              + floor("#163a5a", "#1e4a6a") + path("M -10 210 Q 256 200 522 212 L 522 256 L -10 256 Z", "#2a7ab0", 0, 0.7))
# (review) Gruul's Lair: a firelit cave with the dragon bones of Gruul the Dragonkiller's kills, spikes and chains
def ribcage(x, y, w, h, c="#efe6cc", sw=3):
    s = path("M %d %d Q %d %d %d %d" % (x, y, x + w / 2, y - h * 0.25, x + w, y), "none").replace('fill="none"', 'fill="none" stroke="%s" stroke-width="6"' % c)
    for k in range(6):
        rx = x + 10 + k * (w - 20) / 5.0
        s += path("M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (rx, y - h * 0.18, rx - 18, y - h * 0.7, rx + 4, y - h), "none").replace('fill="none"', 'fill="none" stroke="%s" stroke-width="5" stroke-linecap="round"' % c)
    return s
def dskull(x, y, c="#efe6cc", sw=3):
    s = path("M %d %d L %d %d Q %d %d %d %d L %d %d Q %d %d %d %d Z" % (x, y, x + 60, y - 6, x + 74, y - 20, x + 48, y - 34, x + 6, y - 30, x - 6, y - 16, x, y), c, sw)
    s += circ(x + 40, y - 20, 5, "#3a2418") + path("M %d %d L %d %d L %d %d Z" % (x + 8, y - 30, x - 10, y - 52, x + 22, y - 32), c, sw)
    return s
def torch(x, y):
    return (rect(x - 3, y, 6, 26, "#5a3a22").replace("/>", ' stroke="%s" stroke-width="2"/>' % INK) + circ(x, y - 6, 22, "#ffb04a", 0, 0.25)
            + path("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (x - 7, y, x - 8, y - 14, x, y - 22, x + 8, y - 14, x + 7, y), "#ffd04a", 2))
NEW["gruul"] = (rect(0, 0, W, Hh, "#4a3426") + circ(256, 120, 220, "#6a4a30", 0, 0.55) + stalactites("#5a4030", 73, 10, 50) + cavewalls("#3e2c20")
                + "".join(path("M %d 192 L %d %d L %d 192 Z" % (x - 18, x + 4, 192 - h, x + 18), "#7a5a40", 3) for x, h in ((40, 70), (78, 48), (440, 76), (478, 50)))
                + ribcage(110, 186, 150, 110) + dskull(300, 186) + torch(200, 112) + torch(330, 104)
                + path("M 160 0 Q 170 40 158 80", "none").replace('fill="none"', 'fill="none" stroke="#2a2a2a" stroke-width="4" stroke-dasharray="6 4"')
                + path("M 372 0 Q 362 46 376 92", "none").replace('fill="none"', 'fill="none" stroke="#2a2a2a" stroke-width="4" stroke-dasharray="6 4"')
                + rocks(74, "#6a5040", 7) + particles(75, "#ffc06a", 22, 2.4) + floor("#5a4232", "#6a5040"))
NEW["mag"] = (rect(0, 0, W, Hh, "#1a1a14") + stalactites("#2a2a1e", 76, 12, 60) + cavewalls("#222218") + particles(77, "#9aff4a", 36, 2.8)
              + "".join(rect(x, 120, 22, 72, "#4a4a3a").replace("/>", ' stroke="%s" stroke-width="3"/>' % INK) for x in (90, 400))
              + path("M 0 150 Q 256 120 512 150 L 512 160 Q 256 130 0 160 Z", "#6aff3a", 0, 0.7) + floor("#2a2a1e", "#3a3a2a") + lavapool(226, "#5ad02a", "#c8ff6a"))
NEW["hyjal"] = (sky("#1a2240", "#243058", "#2e3e70") + moon(90, 50, 20) + particles(78, "#ffffff", 30, 1.4, 0, 100, 0.8)
                + path("M 236 192 Q 230 120 250 60 Q 256 40 262 60 Q 282 120 276 192 Z", "#6a4a3a", 3) + circ(256, 60, 70, "#3a7a5a", 3) + circ(210, 80, 40, "#4a8a6a", 3) + circ(302, 80, 40, "#4a8a6a", 3)
                + "".join(pine(x, 192, h, "#2a4a3a") for x, h in ((60, 70), (110, 50), (410, 60), (460, 80))) + particles(79, "#9affc0", 16, 2.4, 40, FLOOR, 0.7) + floor("#2a3a2e", "#3a4a3a"))
# (review) Tempest Keep: The Eye: the naaru keep adrift in the twisting nether, its curved violet spires and glowing
# blue crystals, floating stones, and Kael'thas's balcony window onto the nether
def keepspire(x, y, h, c="#6a5ab0", glow="#7ae0ff", sw=3):
    s = path("M %d %d Q %d %d %d %d Q %d %d %d %d Z" % (x - 16, y, x - 26, y - h * 0.6, x, y - h, x + 26, y - h * 0.6, x + 16, y), c, sw)
    s += ell(x, y - h * 0.55, 6, 12, glow, 2) + circ(x, y - h * 0.55, 14, glow, 0, 0.25)
    return s
def shard(x, y, h, c="#8ae8ff", sw=3):
    return path("M %d %d L %d %d L %d %d L %d %d Z" % (x, y, x - h * 0.22, y - h * 0.55, x, y - h, x + h * 0.22, y - h * 0.55), c, sw) + circ(x, y - h * 0.55, h * 0.5, c, 0, 0.18)
def isle(x, y, w, c="#4a3a6a", sw=3):
    return path("M %d %d L %d %d L %d %d L %d %d Z" % (x - w / 2, y, x + w / 2, y, x + w * 0.15, y + w * 0.45, x - w * 0.2, y + w * 0.35), c, sw) + rect(x - w / 2, y - 4, w, 6, "#6a5a8a")
NEW["eye"] = (sky("#2a1050", "#4a1a6a", "#7a2a7a") + circ(120, 70, 60, "#c040c0", 0, 0.25) + circ(400, 50, 80, "#4060e0", 0, 0.25)
              + particles(80, "#ffffff", 40, 1.4, 0, 150, 0.9) + particles(81, "#ff9aff", 18, 2.2, 0, 150, 0.6)
              + isle(70, 66, 60) + shard(70, 62, 28) + isle(448, 96, 70) + shard(448, 92, 34)
              + path("M 150 192 L 150 120 Q 256 30 362 120 L 362 192 Z", "#5a4aa0", 3) + path("M 186 192 L 186 132 Q 256 66 326 132 L 326 192 Z", "#24164a", 3)
              + circ(256, 124, 26, "#ffd65a", 3) + circ(256, 124, 11, "#fff6c0", 0) + circ(256, 124, 44, "#ffd65a", 0, 0.2)
              + keepspire(150, 192, 150) + keepspire(362, 192, 150) + keepspire(110, 192, 96) + keepspire(402, 192, 96)
              + shard(220, 192, 24) + shard(292, 192, 24)
              + floor("#4a3a7a", "#6a5aa0") + path("M 0 222 L 512 222", "none").replace('fill="none"', 'fill="none" stroke="#8ae8ff" stroke-width="3" opacity="0.6"'))

def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    work = sys.argv[1]
    os.makedirs(work, exist_ok=True)
    for key, body in NEW.items():
        vig = '<rect width="%d" height="%d" fill="url(#vg)"/>' % (W, Hh)
        defs = '<defs><radialGradient id="vg" cx="50%" cy="55%" r="70%"><stop offset=".65" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".35"/></radialGradient></defs>'
        open(os.path.join(work, key + ".svg"), "w").write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d">%s%s%s</svg>' % (W, Hh, defs, body, vig))
    env = dict(os.environ, NODE_PATH=os.environ.get("NODE_PATH", "/opt/node22/lib/node_modules"))
    subprocess.check_call(["node", os.path.join(HERE, "render_svg.js"), work, str(W), str(Hh)], env=env)
    tw, th = 256, 128
    sheet = Image.new("RGBA", (tw * 4, th * 2), (0, 0, 0, 255))
    for i, key in enumerate(NEW):
        im = Image.open(os.path.join(work, key + ".png")).convert("RGBA")
        write_tga(im, os.path.join(REPO, "Art", "v", "bg_" + key + ".tga"))
        sheet.paste(im.resize((tw, th), Image.LANCZOS), ((i % 4) * tw, (i // 4) * th))
    if len(sys.argv) > 2:
        sheet.save(sys.argv[2])


if __name__ == "__main__":
    main()

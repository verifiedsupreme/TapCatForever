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
NEW["bt"] = (sky("#14261a", "#1e3a24", "#2e5a30") + particles(64, "#9aff6a", 30, 2.2, 0, 150, 0.7)
             + peaks(192, 80, "#1a2a1c", 65, 4) + path("M 150 192 L 160 110 L 200 90 L 256 50 L 312 90 L 352 110 L 362 192 Z", "#3a3a32", 3)
             + "".join(spire(x, 110, 22, 60, "#4a4a3e") for x in (175, 337)) + spire(256, 60, 30, 50, "#4a4a3e")
             + rect(236, 140, 40, 52, "#7aff4a", 0.6) + "".join(banner(x, 40, 80, "#3a7a2a", "#c0e060") for x in (60, 452))
             + floor("#2a3424", "#3a4630"))
NEW["sunwell"] = (sky("#7ac4f4", "#9ad4f6", "#c0e4f8") + sun(256, 70, 34, "#fff4b0") + clouds(66, 3)
                  + "".join(pillar(x, FLOOR, 130, "#f0e0c0", "#e0b860") for x in (80, 432))
                  + path("M 170 192 Q 256 120 342 192 Z", "#f6d070", 3) + circ(256, 160, 20, "#fffbd0", 0, 0.9)
                  + particles(67, "#fff0a0", 26, 2.6, 40, FLOOR, 0.8) + floor("#d8c8a8", "#e8d8b8"))

NEW["ssc"] = (rect(0, 0, W, Hh, "#0e2a44") + stalactites("#163a5a", 71) + cavewalls("#123250") + "".join(pillar(x, FLOOR, 120, "#2a6a7a", "#3a8a9a") for x in (110, 402))
              + particles(72, "#9fe4ff", 40, 3, 20, FLOOR, 0.6) + path("M 200 192 Q 256 110 312 192 Z", "#1e5a6a", 3) + circ(256, 150, 12, "#c8fbff", 0, 0.8)
              + floor("#163a5a", "#1e4a6a") + path("M -10 210 Q 256 200 522 212 L 522 256 L -10 256 Z", "#2a7ab0", 0, 0.7))
NEW["gruul"] = (rect(0, 0, W, Hh, "#2a221c") + stalactites("#3a3026", 73, 10, 50) + cavewalls("#342a22") + rocks(74, "#4a3a2e", 9)
                + "".join(path("M %d 192 L %d 120 L %d 192 Z" % (x - 26, x, x + 26), "#5a4a3a", 3) for x in (120, 392)) + particles(75, "#ffb04a", 14, 2.2) + floor("#3a3026", "#4a3e32"))
NEW["mag"] = (rect(0, 0, W, Hh, "#1a1a14") + stalactites("#2a2a1e", 76, 12, 60) + cavewalls("#222218") + particles(77, "#9aff4a", 36, 2.8)
              + "".join(rect(x, 120, 22, 72, "#4a4a3a").replace("/>", ' stroke="%s" stroke-width="3"/>' % INK) for x in (90, 400))
              + path("M 0 150 Q 256 120 512 150 L 512 160 Q 256 130 0 160 Z", "#6aff3a", 0, 0.7) + floor("#2a2a1e", "#3a3a2a") + lavapool(226, "#5ad02a", "#c8ff6a"))
NEW["hyjal"] = (sky("#1a2240", "#243058", "#2e3e70") + moon(90, 50, 20) + particles(78, "#ffffff", 30, 1.4, 0, 100, 0.8)
                + path("M 236 192 Q 230 120 250 60 Q 256 40 262 60 Q 282 120 276 192 Z", "#6a4a3a", 3) + circ(256, 60, 70, "#3a7a5a", 3) + circ(210, 80, 40, "#4a8a6a", 3) + circ(302, 80, 40, "#4a8a6a", 3)
                + "".join(pine(x, 192, h, "#2a4a3a") for x, h in ((60, 70), (110, 50), (410, 60), (460, 80))) + particles(79, "#9affc0", 16, 2.4, 40, FLOOR, 0.7) + floor("#2a3a2e", "#3a4a3a"))
NEW["eye"] = (sky("#1e1440", "#2a1c58", "#3a2670") + particles(80, "#ffffff", 50, 1.4, 0, 150, 0.9)
              + path("M 120 192 L 160 80 L 200 192 Z", "#5a4a8a", 3) + path("M 312 192 L 352 80 L 392 192 Z", "#5a4a8a", 3) + circ(256, 90, 28, "#ffd65a", 3) + circ(256, 90, 12, "#fff6c0", 0)
              + path("M 180 192 Q 256 150 332 192 Z", "#7a6aaa", 3) + floor("#3a2e5a", "#4a3e6a"))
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

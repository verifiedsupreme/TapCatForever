#!/usr/bin/env python3
# Town Hub look: the side-view battle's art (tools/town/battleart.py) as power-of-two TGAs in Art/skin/town.
#   python3 tools/town/make_battle_art.py [scratch dir]
import os, sys, tempfile
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import svglib
from battleart import BT
from make_town_art import write_tga, render, OUT

def main():
    tmp = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="battleart")
    os.makedirs(tmp, exist_ok=True)
    jobs = []
    for name, (w, h, fn) in BT.items():
        sp = os.path.join(tmp, "bt_" + name + ".svg")
        open(sp, "w").write(svglib.svg(w, h, fn()))
        jobs.append({"svg": sp, "png": sp[:-4] + ".png", "w": w, "h": h})
    render(jobs, tmp)
    for name in BT:
        im = Image.open(os.path.join(tmp, "bt_" + name + ".png")).convert("RGBA")
        write_tga(im, os.path.join(OUT, "bt_" + name + ".tga"))
    print("battle art:", len(BT), "->", OUT)

if __name__ == "__main__":
    main()

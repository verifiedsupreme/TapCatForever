"""(2.0) Renders the shoulder drawings (tools/shoulders/specs.txt) that VectorData.lua doesn't have yet, without a full
rebuild of Art/v (tools/build_vector_art.py rebuilds everything and writes the same rows: this only adds the new
ones, the same way). Used for the Burning Crusade raids' shoulders; run it after adding lines to specs.txt.

usage: python3 tools/add_vector_items.py <work dir> [preview.png]
"""
import os, re, sys, shutil
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import vector_items as V
import catcanvas

def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    work = os.path.join(sys.argv[1], "items")
    shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
    vd_path = os.path.join(ROOT, "VectorData.lua")
    vd = open(vd_path).read()
    have = set(re.findall(r'^V\["([^"]+)"\]', vd, re.M))
    new = {}
    for l in open(os.path.join(HERE, "shoulders", "specs.txt")):
        l = l.strip()
        if l and not l.startswith("#"):
            key, sp = [x.strip() for x in l.split(":", 1)]
            if key in have:
                continue
            if not sp.startswith("shoulder:"): sp = "shoulder:" + sp
            new[key] = sp
            open(os.path.join(work, key + ".svg"), "w").write(V.svg(V.render(sp, "shoulder", key)[""]))
    if not new:
        print("nothing new"); return
    catcanvas.render(work, 1)
    rows = []
    for key in sorted(new):
        r = catcanvas.emit(os.path.join(work, key + ".png"), os.path.join(ROOT, "Art", "v", "i_" + key + ".tga"), 1)
        if r:
            x, y, w, h, u, v = r
            rows.append('V["%s"]={"%s",%d,%d,%d,%d,%.4f,%.4f,"%s"}' % (key, "i_" + key, x, y, w, h, u, v, "shoulder"))
    lines = vd.rstrip("\n").split("\n")
    head = [l for l in lines if not l.startswith('V["')]
    body = sorted([l for l in lines if l.startswith('V["')] + rows, key=lambda l: re.match(r'V\["([^"]+)"\]', l).group(1))
    open(vd_path, "w").write("\n".join(head + body) + "\n")
    print("added", len(rows), "drawings:", ", ".join(sorted(new)))
    if len(sys.argv) > 2:
        S = 160
        sheet = Image.new("RGBA", (S * 5, S * ((len(new) + 4) // 5)), (40, 40, 48, 255))
        for i, key in enumerate(sorted(new)):
            im = Image.open(os.path.join(work, key + ".png")).convert("RGBA")
            bb = im.getbbox()
            if bb: im = im.crop(bb)
            im.thumbnail((S - 10, S - 10))
            sheet.alpha_composite(im, ((i % 5) * S + 5, (i // 5) * S + 5))
        sheet.save(sys.argv[2])

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Draws TapCatForever's window (or any of its frames) from the addon itself, outside the game.

The addon is loaded in tools/test_harness.py's Lua 5.1 with the mocked WoW API, with uimock.lua on top: WoW widgets
that keep their layout (anchors, sizes, scales, strata, levels, layers, clipping, scroll frames, status bars,
backdrops, WoW's button templates). A scene script puts a save in place and opens a page; then every visible
texture, text and line is drawn with PIL/numpy at twice the size (K = 2), from Art/*.tga and the game's own icons
and UI textures (fetched once into the cache folder from wago.tools' CASC mirror, or Gethe's wow-ui-textures).
Text uses free stand-in fonts close to the game's: Marcellus with a slight embolden for Friz Quadrata (GameFont*),
PT Sans Narrow Bold for Arial Narrow (NumberFont*).

  from render import Renderer
  R = Renderer("/path/to/TapCatForever")        # a checkout of the addon
  R.lua.execute(scene_lua)                      # put a save in place, open the window on a page
  im, report = R.shot(R.lua.eval("TapCatForever.window"))   # PIL image of the window and a list of problems

The report lists what could not be drawn properly: missing textures, 3D models on screen (never drawn here),
text cut short with "..." and text wider than its box.
"""
import os, re, sys, json, math, functools, urllib.request, urllib.parse, csv, io, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get("TCF_RENDER_CACHE") or os.path.join(HERE, "cache")
K = 2            # output pixels per UI unit
SS = 4           # text is drawn this many times larger and scaled down
UA = {"User-Agent": "tcf-renderer/1.0"}

FONT_SRC = {
    # key: (file, url, stroke at SS*K size per output px, variation)
    "FRIZ": ("Marcellus-Regular.ttf", "https://raw.githubusercontent.com/google/fonts/main/ofl/marcellus/Marcellus-Regular.ttf", 0.25),
    "FRIZD": ("QuattrocentoSans-Regular.ttf", "https://raw.githubusercontent.com/google/fonts/main/ofl/quattrocentosans/QuattrocentoSans-Regular.ttf", 0.25),
    "NUM": ("PTSansNarrow-Bold.ttf", "https://raw.githubusercontent.com/google/fonts/main/ofl/ptsansnarrow/PT_Sans-Narrow-Web-Bold.ttf", 0.0),
    "ARIAL": ("PTSansNarrow-Bold.ttf", "https://raw.githubusercontent.com/google/fonts/main/ofl/ptsansnarrow/PT_Sans-Narrow-Web-Bold.ttf", 0.0),
    "MORPHEUS": ("MedievalSharp.ttf", "https://raw.githubusercontent.com/google/fonts/main/ofl/medievalsharp/MedievalSharp.ttf", 0.0),
    "SKURRI": ("MedievalSharp.ttf", "https://raw.githubusercontent.com/google/fonts/main/ofl/medievalsharp/MedievalSharp.ttf", 0.0),
}
# (Marcellus' figures are titling ones, 0 like O and 1 like I: the digits come from Quattrocento Sans, sized to Friz's)
DIGIT_FONT = {"FRIZ": "FRIZD"}
FONT_SCALE = {"FRIZD": 1.07, "FRIZ": 1.0, "NUM": 1.0, "ARIAL": 1.0, "MORPHEUS": 1.0, "SKURRI": 1.0}


def fetch(url, dest):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    with open(dest, "wb") as f:
        f.write(data)
    return dest


def font_path(key):
    fn, url, _ = FONT_SRC.get(key, FONT_SRC["FRIZ"])
    p = os.path.join(CACHE, "fonts", fn)
    if not os.path.exists(p):
        fetch(url, p)
    return p


@functools.lru_cache(maxsize=None)
def pil_font(key, px):
    return ImageFont.truetype(font_path(key), max(1, int(round(px))))


# ------------------------------------------------------------------------------------------ text markup
COLOR_RE = re.compile(r"\|c([0-9a-fA-F]{8})")


def parse_markup(text):
    """WoW text markup -> list of atoms: ('t', str, color|None), ('tex', path, h, w, xo, yo, tc|None), ('br',)"""
    out, stack, i, buf = [], [], 0, []
    cur = lambda: stack[-1] if stack else None
    def flush():
        if buf:
            out.append(("t", "".join(buf), cur())); buf.clear()
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "\n":
            flush(); out.append(("br",)); i += 1; continue
        if ch == "|" and i + 1 < n:
            c = text[i + 1]
            if c == "|":
                buf.append("|"); i += 2; continue
            if c == "n":
                flush(); out.append(("br",)); i += 2; continue
            if c in "cC":
                m = COLOR_RE.match(text, i)
                if m:
                    flush(); h = m.group(1)
                    stack.append((int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, int(h[6:8], 16) / 255, int(h[0:2], 16) / 255))
                    i = m.end(); continue
            if c == "r":
                flush()
                if stack: stack.pop()
                i += 2; continue
            if c in "TA":
                end = text.find("|t" if c == "T" else "|a", i + 2)
                if end < 0: end = n
                spec = text[i + 2:end].split(":")
                flush()
                def num(k, d=0.0):
                    try: return float(spec[k]) if len(spec) > k and spec[k] != "" else d
                    except ValueError: return d
                h = num(1); w = num(2, -1); xo = num(3); yo = num(4)
                tc = None
                if c == "T" and len(spec) >= 11:
                    tw, th = num(5, 1), num(6, 1)
                    tc = (num(7) / tw, num(8, tw) / tw, num(9) / th, num(10, th) / th)
                out.append(("tex" if c == "T" else "atlas", spec[0], h, w, xo, yo, tc))
                i = end + 2; continue
            if c == "H":
                end = text.find("|h", i + 2)
                i = (end + 2) if end >= 0 else n; continue
            if c == "h":
                i += 2; continue
            if c == "K":
                end = text.find("|k", i + 2); i = (end + 2) if end >= 0 else n; continue
            if c == "4":
                end = text.find(";", i); i = (end + 1) if end >= 0 else n; continue
        buf.append(ch); i += 1
    flush()
    return out


def segments(s, key):
    """a run split where the font changes (digits of the Friz stand-in)"""
    dk = DIGIT_FONT.get(key)
    if not dk: return [(s, key)]
    return [(m.group(0), dk if m.group(0)[0].isdigit() else key) for m in re.finditer(r"[0-9]+|[^0-9]+", s)]


def run_width(s, key, size):
    if not s: return 0.0
    w = 0.0
    for seg, k in segments(s, key):
        f = pil_font(k, size * K * SS * FONT_SCALE.get(k, 1))
        w += f.getlength(seg)
    return w / (K * SS)


@functools.lru_cache(maxsize=200000)
def layout(text, key, size, flags, boxW, wrap, maxLines, spacing, nonSpace):
    """lines of atoms for a text in a box: [(width, [atom, ...]), ...]; an atom is
    ('t', str, color, w) or ('tex'|'atlas', path, h, w, xo, yo, tc)"""
    atoms = parse_markup(text)
    lineH = size
    # words: split text atoms at spaces, keep the spaces as their own atoms
    toks = []
    for a in atoms:
        if a[0] == "t":
            for m in re.finditer(r"[ \t]+|[^ \t]+", a[1]):
                s = m.group(0)
                toks.append(("t", s, a[2], run_width(s, key, size), s[0] in " \t"))
        elif a[0] == "br":
            toks.append(("br",))
        else:
            h = a[2] if a[2] and a[2] > 0 else lineH
            w = a[3] if a[3] is not None and a[3] > 0 else h
            toks.append((a[0], a[1], h, w, a[4], a[5], a[6], False))
    lines, cur, cw = [], [], 0.0
    def tok_w(t): return t[3]
    def push():
        nonlocal cur, cw
        while cur and cur[-1][0] == "t" and cur[-1][4]: cw -= cur[-1][3]; cur.pop()
        lines.append((cw, cur)); cur, cw = [], 0.0
    limit = boxW if (boxW and boxW > 0 and wrap) else None
    for t in toks:
        if t[0] == "br":
            push(); continue
        w = tok_w(t)
        space = t[0] == "t" and t[4]
        if limit is not None and not space and cw + w > limit + 0.01 and cur:
            push()
        if space and not cur and lines:   # no leading spaces on a wrapped line
            continue
        if limit is not None and not space and w > limit + 0.01 and t[0] == "t" and nonSpace:
            # break a long word by characters
            s = t[1]
            while s:
                k = len(s)
                while k > 1 and run_width(s[:k], key, size) + cw > limit: k -= 1
                part = s[:k]; s = s[k:]
                cur.append(("t", part, t[2], run_width(part, key, size), False)); cw += cur[-1][3]
                if s: push()
            continue
        cur.append(t); cw += w
    push()
    if not text:
        lines = []
    # max lines, and a one-line text that may not wrap: cut with "..."
    cut = False
    if maxLines and maxLines > 0 and len(lines) > maxLines:
        lines = lines[:maxLines]; cut = True
    if boxW and boxW > 0 and lines:
        last = len(lines) - 1
        if cut or (not wrap and any(l[0] > boxW + 0.5 for l in lines)):
            for li in range(len(lines)):
                if li == last and cut or lines[li][0] > boxW + 0.5:
                    lines[li] = ellipsize(lines[li], boxW, key, size)
    return lines


def ellipsize(line, boxW, key, size):
    w, atoms = line
    dots = run_width("...", key, size)
    atoms = list(atoms)
    while atoms and w + dots > boxW + 0.5:
        a = atoms[-1]
        if a[0] == "t" and len(a[1]) > 1:
            s = a[1][:-1]
            nw = run_width(s, key, size)
            w -= a[3] - nw
            atoms[-1] = ("t", s, a[2], nw, a[4])
        else:
            w -= a[3] if a[0] == "t" else a[3]
            atoms.pop()
    color = None
    for a in reversed(atoms):
        if a[0] == "t": color = a[2]; break
    atoms.append(("t", "...", color, dots, False))
    return (w + dots, atoms, "cut")


def py_text(text, key, size, flags, boxW, wrap, maxLines, spacing, nonSpace):
    lines = layout(text, key, float(size), flags or "", float(boxW or 0), bool(wrap), int(maxLines or 0), float(spacing or 0), bool(nonSpace))
    if not lines: return 0.0, 0.0, 0
    w = max(l[0] for l in lines)
    h = len(lines) * size + (len(lines) - 1) * (spacing or 0)
    return w, h, len(lines)


# ------------------------------------------------------------------------------------------ assets
ART_PREFIX = "interface\\addons\\tapcatforever\\"


class Assets:
    def __init__(self, repo):
        self.repo = repo
        self.mem = {}
        self.missing = set()
        self.atlas = None
        self._art_index = None

    def art_index(self):
        if self._art_index is None:
            idx = {}
            for root, _, files in os.walk(os.path.join(self.repo, "Art")):
                for f in files:
                    full = os.path.join(root, f)
                    rel = os.path.relpath(full, self.repo).replace(os.sep, "\\").lower()
                    idx[os.path.splitext(rel)[0]] = full
            self._art_index = idx
        return self._art_index

    def game_file(self, path):
        """a WoW file (Interface\\..., no extension) -> local PNG path, fetched once"""
        rel = path.replace("/", "\\").strip("\\")
        low = rel.lower()
        if low.startswith("fileid:"):
            fid = low.split(":", 1)[1]
            dest = os.path.join(CACHE, "ui", "fileid", fid + ".png")
            if not os.path.exists(dest):
                self.casc(fid, dest)
            return dest
        dest = os.path.join(CACHE, "ui", *low.split("\\")) + ".png"
        if os.path.exists(dest): return dest
        if os.path.exists(dest + ".missing"): return None
        parts = rel.split("\\")
        if parts[0].lower() == "interface": parts = parts[1:]
        urls = []
        if parts[0].lower() == "icons":
            parts[0] = "ICONS"
            urls.append("https://wow.zamimg.com/images/wow/icons/large/%s.jpg" % parts[-1].lower())
        # Gethe's classic textures first (the look of the game's classic UI), then the game's own files
        gethe = ["https://raw.githubusercontent.com/Gethe/wow-ui-textures/%s/%s.PNG" % (branch, "/".join(urllib.parse.quote(p) for p in parts))
                 for branch in ("classic", "live")]
        for url in gethe + urls:
            try:
                tmp = dest + ".tmp"
                fetch(url, tmp)
                Image.open(tmp).convert("RGBA").save(dest); os.remove(tmp)
                return dest
            except Exception:
                pass
        try:
            q = "https://wago.tools/api/files?search=" + urllib.parse.quote(low.replace("\\", "/") + ".blp")
            req = urllib.request.Request(q, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                found = json.loads(r.read().decode())
            want = low.replace("\\", "/") + ".blp"
            fid = None
            if isinstance(found, dict):
                for k, v in found.items():
                    if v.lower() == want: fid = k
            if fid:
                self.casc(fid, dest)
                return dest
        except Exception as e:
            print("fetch failed", path, e, file=sys.stderr)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        open(dest + ".missing", "w").close()
        return None

    def casc(self, fid, dest):
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        req = urllib.request.Request("https://wago.tools/api/casc/%s?download" % fid, headers=UA)
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
        im = Image.open(io.BytesIO(data))
        im.convert("RGBA").save(dest)
        time.sleep(0.05)

    def load(self, path):
        """RGBA float array (premultiplied later) of a texture path, or None"""
        if path in self.mem: return self.mem[path]
        low = path.replace("/", "\\").lower()
        f = None
        if low.startswith(ART_PREFIX):
            key = low[len(ART_PREFIX):]
            key = os.path.splitext(key)[0] if key.endswith((".tga", ".blp", ".png")) else key
            f = self.art_index().get(key)
        else:
            low2 = os.path.splitext(low)[0] if low.endswith((".blp", ".tga", ".png")) else low
            try:
                f = self.game_file(low2 if not low2.startswith("fileid:") else low2)
            except Exception as e:
                print("asset error", path, e, file=sys.stderr); f = None
        if not f:
            self.missing.add(path); self.mem[path] = None; return None
        im = Image.open(f).convert("RGBA")
        arr = np.asarray(im).astype(np.float32) / 255.0
        self.mem[path] = arr
        return arr

    def load_atlas(self, lua):
        """the game's atlases (wago.tools' UiTextureAtlas tables) for Texture:SetAtlas"""
        d = os.path.join(CACHE, "atlas")
        os.makedirs(d, exist_ok=True)
        mem, atl = os.path.join(d, "member.csv"), os.path.join(d, "atlas.csv")
        try:
            if not os.path.exists(mem): fetch("https://wago.tools/db2/UiTextureAtlasMember/csv", mem)
            if not os.path.exists(atl): fetch("https://wago.tools/db2/UiTextureAtlas/csv", atl)
        except Exception as e:
            print("no atlas tables:", e, file=sys.stderr); return
        atlases = {}
        with open(atl, newline="") as f:
            for r in csv.DictReader(f):
                atlases[r["ID"]] = (r["FileDataID"], int(r["AtlasWidth"]), int(r["AtlasHeight"]))
        t = lua.eval("_ui.atlas")
        with open(mem, newline="") as f:
            for r in csv.DictReader(f):
                a = atlases.get(r["UiTextureAtlasID"])
                if not a: continue
                fid, W, H = a
                L, R, T, B = (int(r[k]) for k in ("CommittedLeft", "CommittedRight", "CommittedTop", "CommittedBottom"))
                t[r["CommittedName"].lower()] = lua.table_from(["fileid:" + fid, int(r["Width"]), int(r["Height"]), L / W, R / W, T / H, B / H])


# ------------------------------------------------------------------------------------------ the renderer
class Renderer:
    def __init__(self, repo, screen=(1920, 1080)):
        self.repo = os.path.abspath(repo)
        sys.path.insert(0, os.path.join(self.repo, "tools"))
        import importlib.util
        spec = importlib.util.spec_from_file_location("tcf_harness_" + str(abs(hash(self.repo))), os.path.join(self.repo, "tools", "test_harness.py"))
        H = importlib.util.module_from_spec(spec); spec.loader.exec_module(H)
        self.H = H
        lua = H.L.LuaRuntime(unpack_returned_tuples=True)
        self.lua = lua
        lua.execute(H.MOCK)
        # the addon's version, as the game reads it from the TOC
        ver = "?"
        for l in open(os.path.join(self.repo, "TapCatForever.toc"), encoding="utf-8"):
            if l.lower().startswith("## version:"): ver = l.split(":", 1)[1].strip()
        lua.execute('C_AddOns = C_AddOns or {}; C_AddOns.GetAddOnMetadata = function(a, f) if f == "Version" then return %r end; return nil end; GetAddOnMetadata = nil' % ver)
        lua.globals()["_UI_SCREEN_W"], lua.globals()["_UI_SCREEN_H"] = screen
        lua.globals()["_py_text"] = py_text
        lua.execute(open(os.path.join(HERE, "uimock.lua"), encoding="utf-8").read())
        self.assets = Assets(self.repo)
        # the game says which files exist: the addon falls back to another icon where one is missing
        def file_exists(path):
            ok = self.assets.load(str(path)) is not None
            self.assets.missing.discard(str(path))
            return ok
        lua.globals()["_py_file_exists"] = file_exists
        lua.execute("function GetFileIDFromPath(p) if _py_file_exists(p) then return 12345 end return nil end")
        self.assets.load_atlas(lua)
        ns = lua.eval("{}")
        toc = open(os.path.join(self.repo, "TapCatForever.toc"), encoding="utf-8").read().splitlines()
        files = [l.strip() for l in toc if l.strip().endswith(".lua")]
        mk = lua.execute("return function(src, name) return assert(loadstring(src, name)) end")
        env = lua.execute("return function(f) setfenv(f, setmetatable({ os = false, io = false, require = false, loadfile = false, dofile = false }, { __index = _G, __newindex = _G })) end")
        for fn in files:
            src = open(os.path.join(self.repo, fn.replace("\\", "/")), encoding="utf-8").read()
            chunk = mk(src, "@" + fn); env(chunk); chunk("TapCatForever", ns)
        lua.execute('TapCatForever.RealTestModeOn = TapCatForever.TestModeOn')
        lua.execute('TapCatForever.MASTERWORK_CHANCE = 0')
        lua.execute('TapCatForever.noticeTap = function(m, how) end')
        self.TCF = lua.eval("TapCatForever")

    def login(self):
        self.lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')

    # -------------------------------------------------------------------------------------- painting
    def shot(self, root, margin=8, box=None, bg=(0.0, 0.0, 0.0)):
        """draw root and everything under it; box = (l, b, r, t) in screen units, else root's rect + margin"""
        lua = self.lua
        if isinstance(root, (list, tuple)):
            first = root[0]
            root = lua.table_from(list(root))
        else:
            first = root
        if box is None:
            l, b, r, t = lua.eval("_ui.rect")(first)
            box = (l - margin, b - margin, r + margin, t + margin)
        self.box = box
        W = int(round((box[2] - box[0]) * K)); Hh = int(round((box[3] - box[1]) * K))
        canvas = np.zeros((Hh, W, 3), np.float32); canvas[:] = bg
        self.canvas = canvas
        self.report = []
        items = lua.eval("_ui.export")(root)
        for i in range(1, len(items) + 1):
            e = items[i]
            try:
                self.draw(e)
            except Exception as ex:
                import traceback; traceback.print_exc()
                self.report.append("draw error %s: %s" % (e.kind, ex))
        for p in sorted(self.assets.missing):
            self.report.append("missing texture " + p)
        img = Image.fromarray((np.clip(canvas, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")
        return img, self.report

    def px(self, l, b, r, t):
        bl, bb, br, bt = self.box
        return (int(round((l - bl) * K)), int(round((bt - t) * K)), int(round((r - bl) * K)), int(round((bt - b) * K)))

    def clip_px(self, clip):
        if clip is None: return None
        c = [clip[i] for i in (1, 2, 3, 4)]
        return self.px(*c)

    def composite(self, img, X, Y, clip=None, add=False, mod=False):
        """img: float RGBA (straight alpha) placed with its top left at X, Y (output px)"""
        Hh, W = self.canvas.shape[:2]
        h, w = img.shape[:2]
        x0, y0, x1, y1 = X, Y, X + w, Y + h
        if clip is not None:
            x0, y0, x1, y1 = max(x0, clip[0]), max(y0, clip[1]), min(x1, clip[2]), min(y1, clip[3])
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, Hh)
        if x1 <= x0 or y1 <= y0: return
        src = img[y0 - Y:y1 - Y, x0 - X:x1 - X]
        a = src[..., 3:4]
        dst = self.canvas[y0:y1, x0:x1]
        if add: dst += src[..., :3] * a
        elif mod: dst[:] = dst * (1 - a + src[..., :3] * a)
        else: dst[:] = dst * (1 - a) + src[..., :3] * a

    def sample(self, arr, tc, w, h, wrapH=None, wrapV=None):
        """the texture between its tex coords (UL, LL, UR, LR), resized to w x h px, straight alpha"""
        H0, W0 = arr.shape[:2]
        if tc is None: tc = (0, 0, 0, 1, 1, 0, 1, 1)
        ulx, uly, llx, lly, urx, ury, lrx, lry = tc
        axis = abs(ulx - llx) < 1e-6 and abs(urx - lrx) < 1e-6 and abs(uly - ury) < 1e-6 and abs(lly - lry) < 1e-6
        rep = (wrapH or "").upper() == "REPEAT" or (wrapV or "").upper() == "REPEAT"
        pre = arr.copy(); pre[..., :3] *= pre[..., 3:4]
        if axis and not rep:
            l, r, t, b = ulx, urx, uly, lly
            flipx, flipy = l > r, t > b
            l, r = min(l, r), max(l, r); t, b = min(t, b), max(t, b)
            l, r, t, b = max(0, l), min(1, r), max(0, t), min(1, b)
            box = (l * W0, t * H0, r * W0, b * H0)
            if box[2] - box[0] < 1e-3 or box[3] - box[1] < 1e-3:
                return np.zeros((h, w, 4), np.float32)
            chans = []
            for c in range(4):
                im = Image.fromarray(pre[..., c], "F")
                chans.append(np.asarray(im.resize((w, h), Image.BICUBIC if (w > (box[2] - box[0]) * 1.01) else Image.LANCZOS, box=box)))
            out = np.stack(chans, -1)
            if flipx: out = out[:, ::-1]
            if flipy: out = out[::-1]
        else:
            # general: each output pixel's texture coordinate, bilinear (wraps when REPEAT)
            u = (np.arange(w) + 0.5) / w; v = (np.arange(h) + 0.5) / h
            U, V = np.meshgrid(u, v)
            tx = (1 - U) * (1 - V) * ulx + (1 - U) * V * llx + U * (1 - V) * urx + U * V * lrx
            ty = (1 - U) * (1 - V) * uly + (1 - U) * V * lly + U * (1 - V) * ury + U * V * lry
            if (wrapH or "").upper() == "REPEAT": tx = np.mod(tx, 1)
            if (wrapV or "").upper() == "REPEAT": ty = np.mod(ty, 1)
            fx = np.clip(tx, 0, 1) * W0 - 0.5; fy = np.clip(ty, 0, 1) * H0 - 0.5
            x0 = np.floor(fx).astype(int); y0 = np.floor(fy).astype(int)
            ax = (fx - x0)[..., None]; ay = (fy - y0)[..., None]
            wrapx = (wrapH or "").upper() == "REPEAT"; wrapy = (wrapV or "").upper() == "REPEAT"
            def ix(x, n, wr): return np.mod(x, n) if wr else np.clip(x, 0, n - 1)
            X0, X1 = ix(x0, W0, wrapx), ix(x0 + 1, W0, wrapx); Y0, Y1 = ix(y0, H0, wrapy), ix(y0 + 1, H0, wrapy)
            out = (pre[Y0, X0] * (1 - ax) + pre[Y0, X1] * ax) * (1 - ay) + (pre[Y1, X0] * (1 - ax) + pre[Y1, X1] * ax) * ay
        al = out[..., 3:4]
        out[..., :3] = np.where(al > 1e-6, out[..., :3] / np.maximum(al, 1e-6), 0)
        return out.astype(np.float32)

    def tex_image(self, o, w, h, report_name=None):
        """the picture of a texture region at w x h px (straight alpha, vertex colour and alpha applied later)"""
        if o.color is not None:
            c = [o.color[i] for i in (1, 2, 3, 4)]
            img = np.zeros((h, w, 4), np.float32); img[:] = c
            return img
        if o.grad is not None:
            orient = o.grad[1]
            c1 = np.array([o.grad[2][i] for i in (1, 2, 3, 4)], np.float32); c2 = np.array([o.grad[3][i] for i in (1, 2, 3, 4)], np.float32)
            if str(orient).upper() == "HORIZONTAL":
                tt = ((np.arange(w) + 0.5) / w)[None, :, None]
            else:
                tt = (1 - (np.arange(h) + 0.5) / h)[:, None, None]
            img = c1 * (1 - tt) + c2 * tt
            img = np.broadcast_to(img, (h, w, 4)).copy()
            if o.path is None: return img
        if o.path is None:
            return None
        arr = self.assets.load(o.path)
        if arr is None:
            return None
        tc = None
        if o.tc is not None:
            tc = tuple(o.tc[i] for i in range(1, 9))
        img = self.sample(arr, tc, w, h, o.wrapH, o.wrapV)
        if o.grad is not None:
            g = self.tex_image_grad(o, w, h)
            img[..., :3] *= g[..., :3]; img[..., 3] *= g[..., 3]
        return img

    def tex_image_grad(self, o, w, h):
        c1 = np.array([o.grad[2][i] for i in (1, 2, 3, 4)], np.float32); c2 = np.array([o.grad[3][i] for i in (1, 2, 3, 4)], np.float32)
        if str(o.grad[1]).upper() == "HORIZONTAL": tt = ((np.arange(w) + 0.5) / w)[None, :, None]
        else: tt = (1 - (np.arange(h) + 0.5) / h)[:, None, None]
        return np.broadcast_to(c1 * (1 - tt) + c2 * tt, (h, w, 4))

    def draw(self, e):
        kind = e.kind
        if kind == "FontString": return self.draw_text(e)
        if kind == "FrameArt": return self.draw_frame_art(e)
        if kind == "Line": return self.draw_line(e)
        o = e.o
        X0, Y0, X1, Y1 = self.px(e.l, e.b, e.r, e.t)
        w, h = X1 - X0, Y1 - Y0
        if w <= 0 or h <= 0: return
        alpha = float(e.alpha) * float(o.vc[4] if o.vc[4] is not None else 1)
        if alpha <= 0.003: return
        if e.frac is not None:
            # a status bar's fill: the left part of the bar (its texture cut, not squeezed)
            frac = float(e.frac)
            if frac <= 0: return
            if e.vertical:
                hh = max(1, int(round(h * frac)))
                img = self.tex_image(o, w, h)
                if img is None: return
                img = img[h - hh:]; Y0 = Y1 - hh
            else:
                ww = max(1, int(round(w * frac)))
                img = self.tex_image(o, w, h)
                if img is None: return
                img = img[:, :ww] if not e.reverse else img[:, w - ww:]
                if e.reverse: X0 = X1 - ww
        else:
            img = self.tex_image(o, w, h)
            if img is None:
                if o.path is not None or o.missingAtlas:
                    self.report.append("texture not drawn: %s %s" % (o.path, o.missingAtlas or ""))
                return
        img = img.copy()
        vc = o.vc
        img[..., :3] *= np.array([vc[1], vc[2], vc[3]], np.float32)
        if o.desat:
            g = img[..., :3] @ np.array([0.30, 0.59, 0.11], np.float32)
            d = float(o.desat)
            img[..., :3] = img[..., :3] * (1 - d) + g[..., None] * d
        img[..., 3] *= alpha
        if o.rot:
            pil = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), "RGBA")
            pil = pil.rotate(math.degrees(o.rot), resample=Image.BICUBIC)
            img = np.asarray(pil).astype(np.float32) / 255
        if o.masks:
            for i in range(1, len(o.masks) + 1):
                m = o.masks[i]
                ml, mb, mr, mt = self.lua.eval("_ui.rect")(m) or (None,) * 4
                if ml is None: continue
                MX0, MY0, MX1, MY1 = self.px(ml, mb, mr, mt)
                marr = self.assets.load(m.path) if m.path else None
                if marr is None or MX1 <= MX0 or MY1 <= MY0: continue
                ma = self.sample(marr, None, MX1 - MX0, MY1 - MY0)[..., 3]
                full = np.zeros(img.shape[:2], np.float32)
                ys0, xs0 = max(0, MY0 - Y0), max(0, MX0 - X0)
                ys1, xs1 = min(img.shape[0], MY1 - Y0), min(img.shape[1], MX1 - X0)
                if ys1 > ys0 and xs1 > xs0:
                    full[ys0:ys1, xs0:xs1] = ma[ys0 - (MY0 - Y0):ys1 - (MY0 - Y0), xs0 - (MX0 - X0):xs1 - (MX0 - X0)]
                img[..., 3] *= full
        blend = (o.blend or "BLEND").upper()
        self.composite(img, X0, Y0, self.clip_px(e.clip), add=blend == "ADD", mod=blend == "MOD")

    def draw_line(self, e):
        x1, y1, x2, y2, th = (e.line[i] for i in range(1, 6))
        bl, bb, br, bt = self.box
        P = lambda x, y: ((x - bl) * K * SS, (bt - y) * K * SS)
        o = e.o
        pts = [P(x1, y1), P(x2, y2)]
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        pad = th * K * SS + 4
        ox, oy = int(min(xs) - pad), int(min(ys) - pad)
        W, H = int(max(xs) + pad) - ox, int(max(ys) + pad) - oy
        if W <= 0 or H <= 0: return
        im = Image.new("L", (W, H), 0)
        ImageDraw.Draw(im).line([(p[0] - ox, p[1] - oy) for p in pts], fill=255, width=max(1, int(round(th * K * SS))))
        im = im.resize((max(1, W // SS), max(1, H // SS)), Image.LANCZOS)
        a = np.asarray(im).astype(np.float32) / 255
        c = o.color if o.color is not None else None
        col = [c[1], c[2], c[3], c[4]] if c is not None else [1, 1, 1, 1]
        vc = o.vc
        img = np.zeros(a.shape + (4,), np.float32)
        img[..., 0], img[..., 1], img[..., 2] = col[0] * vc[1], col[1] * vc[2], col[2] * vc[3]
        img[..., 3] = a * col[3] * float(e.alpha) * float(vc[4] or 1)
        self.composite(img, ox // SS, oy // SS, self.clip_px(e.clip), add=(o.blend or "").upper() == "ADD")

    # ---------------------------------------------------------------------------------------- frame art
    def draw_frame_art(self, e):
        f = e.o
        if f.isModel:
            self.report.append("3D model on screen (not drawn): display %s" % (f.display,))
            return
        X0, Y0, X1, Y1 = self.px(e.l, e.b, e.r, e.t)
        clip = self.clip_px(e.clip)
        a = float(e.alpha)
        scale = float(self.lua.eval("_ui.effScale")(f)) * K
        if e.edge:
            # the backdrop's edge (BORDER layer), drawn apart from its centre
            self.draw_backdrop(f, X0, Y0, X1, Y1, scale, a, clip, part="edge")
            return
        if f.backdrop is not None:
            self.draw_backdrop(f, X0, Y0, X1, Y1, scale, a, clip, part="bg")
        if f.panelButton:
            state = "Disabled" if f.disabled else ("Down" if f.pushed else "Up")
            arr = self.assets.load("Interface\\Buttons\\UI-Panel-Button-" + state)
            if arr is None: return
            cap = max(1, int(round(12 * scale)))
            h = Y1 - Y0; w = X1 - X0
            cap = min(cap, w // 2)
            parts = [(X0, cap, (0, 0, 0, 0.6875, 0.09375, 0, 0.09375, 0.6875)),
                     (X0 + cap, w - 2 * cap, (0.09375, 0, 0.09375, 0.6875, 0.53125, 0, 0.53125, 0.6875)),
                     (X1 - cap, cap, (0.53125, 0, 0.53125, 0.6875, 0.625, 0, 0.625, 0.6875))]
            for x, ww, tc in parts:
                if ww <= 0: continue
                img = self.sample(arr, tc, ww, h)
                img[..., 3] *= a
                self.composite(img, x, Y0, clip)
            if f.hlLocked:
                # LockHighlight: the template's highlight, stretched over the button, added
                hl = self.assets.load("Interface\\Buttons\\UI-Panel-Button-Highlight")
                if hl is not None:
                    img = self.sample(hl, (0, 0, 0, 0.6875, 0.625, 0, 0.625, 0.6875), w, h)
                    img[..., 3] *= a
                    self.composite(img, X0, Y0, clip, add=True)
        if f.inputBox:
            arr = self.assets.load("Interface\\Common\\Common-Input-Border")
            if arr is None: return
            cap = max(1, int(round(8 * scale)))
            h = int(round(20 * scale)); cy = (Y0 + Y1) // 2; y = cy - h // 2
            x0, x1 = X0 - int(round(5 * scale)), X1
            parts = [(x0, cap, (0, 0, 0, 0.625, 0.0625, 0, 0.0625, 0.625)),
                     (x0 + cap, x1 - x0 - 2 * cap, (0.0625, 0, 0.0625, 0.625, 0.9375, 0, 0.9375, 0.625)),
                     (x1 - cap, cap, (0.9375, 0, 0.9375, 0.625, 1, 0, 1, 0.625))]
            for x, ww, tc in parts:
                if ww <= 0: continue
                img = self.sample(arr, tc, ww, h); img[..., 3] *= a
                self.composite(img, x, y, clip)

    def draw_backdrop(self, f, X0, Y0, X1, Y1, scale, a, clip, part="both"):
        bd = f.backdrop
        w, h = X1 - X0, Y1 - Y0
        bgc = f.bdColor or [None, 1, 1, 1, 1]
        brc = f.bdBorder or [None, 1, 1, 1, 1]
        bgc = [bgc[i] for i in (1, 2, 3, 4)]; brc = [brc[i] for i in (1, 2, 3, 4)]
        ins = bd.insets
        il = it = ir = ib = 0
        if ins is not None:
            il, ir, it, ib = (float(ins[k] or 0) * scale for k in ("left", "right", "top", "bottom"))
        if bd.bgFile and part != "edge":
            arr = self.assets.load(bd.bgFile)
            bx0, by0, bx1, by1 = int(round(X0 + il)), int(round(Y0 + it)), int(round(X1 - ir)), int(round(Y1 - ib))
            if arr is not None and bx1 > bx0 and by1 > by0:
                bw, bh = bx1 - bx0, by1 - by0
                if bd.tile:
                    ts = float(bd.tileSize or 16) * scale
                    tile = self.sample(arr, None, max(1, int(round(ts))), max(1, int(round(ts))))
                    ny, nx = int(math.ceil(bh / tile.shape[0])), int(math.ceil(bw / tile.shape[1]))
                    img = np.tile(tile, (ny, nx, 1))[:bh, :bw].copy()
                else:
                    img = self.sample(arr, None, bw, bh)
                img[..., :3] *= np.array(bgc[:3], np.float32); img[..., 3] *= bgc[3] * a
                self.composite(img, bx0, by0, clip)
        if bd.edgeFile and part != "bg":
            arr = self.assets.load(bd.edgeFile)
            if arr is None: return
            es = max(1, int(round(float(bd.edgeSize or 16) * scale)))
            es = min(es, w // 2, h // 2)
            if es <= 0: return
            col = np.array(brc[:3], np.float32)
            def piece(i, ww, hh):
                l, r = i / 8.0, (i + 1) / 8.0
                return self.sample(arr, (l, 0, l, 1, r, 0, r, 1), ww, hh)
            def put(img, x, y):
                img = img.copy(); img[..., :3] *= col; img[..., 3] *= brc[3] * a
                self.composite(img, x, y, clip)
            # corners
            put(piece(4, es, es), X0, Y0); put(piece(5, es, es), X1 - es, Y0)
            put(piece(6, es, es), X0, Y1 - es); put(piece(7, es, es), X1 - es, Y1 - es)
            # left / right edges: tiled down
            L = h - 2 * es
            if L > 0:
                for i, x in ((0, X0), (1, X1 - es)):
                    t1 = piece(i, es, es)
                    n = int(math.ceil(L / es))
                    img = np.tile(t1, (n, 1, 1))[:L]
                    put(img, x, Y0 + es)
            # top / bottom edges: the segment turned a quarter (tex coords rotated), tiled across
            L = w - 2 * es
            if L > 0:
                for i, y in ((2, Y0), (3, Y1 - es)):
                    l, r = i / 8.0, (i + 1) / 8.0
                    # WoW's backdrop: top edge texcoords UL=(l,1) LL=(r,1) UR=(l,0) LR=(r,0)
                    t1 = self.sample(arr, (l, 1, r, 1, l, 0, r, 0), es, es)
                    n = int(math.ceil(L / es))
                    img = np.tile(t1, (1, n, 1))[:, :L]
                    put(img, X0 + es, y)

    # ---------------------------------------------------------------------------------------- text
    def draw_text(self, e):
        o = e.o
        text = o.text
        if not text: return
        f = o.font
        key, size, flags = f.key, float(f.size), f.flags or ""
        l, b, r, t = e.l, e.b, e.r, e.t
        boxW = (r - l) / float(self.lua.eval("_ui.effScale")(o))
        k = float(self.lua.eval("_ui.effScale")(o))
        lines = layout(text, key, size, flags, float(boxW), o.wrap is not False, int(o.maxLines or 0), float(o.spacing or 0), bool(o.nonSpaceWrap))
        if not lines: return
        spacing = float(o.spacing or 0)
        boxH = (t - b) / k
        # lines that don't fit a box of fixed height are dropped, the last one kept cut with "..."
        fitN = max(1, int((boxH + spacing + 0.5) // (size + spacing))) if boxH > 0 else len(lines)
        if len(lines) > fitN:
            self.report.append("text cut to its box: %r" % self.plain(text)[:80])
            lines = lines[:fitN]
            lines[-1] = ellipsize(lines[-1], boxW, key, size)
        for ln in lines:
            if len(ln) > 2 and ln[2] == "cut":
                self.report.append("text cut with ...: %r (box %.0f)" % (self.plain(text)[:80], boxW))
                break
        textH = len(lines) * size + (len(lines) - 1) * spacing
        jv = (o.jv or "MIDDLE").upper(); jh = (o.jh or "CENTER").upper()
        if jv == "TOP": y0 = t
        elif jv == "BOTTOM": y0 = b + textH * k
        else: y0 = (t + b) / 2 + textH * k / 2
        maxw = max(ln[0] for ln in lines)
        if maxw > boxW + 1.0 and o.w is not None:
            self.report.append("text wider than its box: %r (%.0f > %.0f)" % (self.plain(text)[:80], maxw, boxW))
        base = [o.color[i] for i in (1, 2, 3, 4)]
        A = float(e.alpha) * float(base[3] if base[3] is not None else 1)
        if A <= 0.003: return
        outline = "OUTLINE" in flags.upper()
        thick = "THICK" in flags.upper()
        shadow = bool(o.shadow) and not outline
        S = K * SS * k
        px_size = size * S * FONT_SCALE.get(key, 1)
        font = pil_font(key, px_size)
        asc, desc = font.getmetrics()
        stroke_bold = FONT_SRC.get(key, FONT_SRC["FRIZ"])[2]
        sb = int(round(stroke_bold * SS * k)) if stroke_bold else 0
        ow = int(round((1.6 if thick else 1.0) * K * SS * k * 0.85)) if outline else 0
        pad = int(4 * S)
        bl, bb, br, bt = self.box
        # the whole text block as one supersampled image
        W = int(math.ceil(maxw * S)) + 2 * pad
        H = int(math.ceil(textH * S)) + 2 * pad
        ox = (l - bl) * K * SS; oy = (bt - y0) * K * SS   # block top-left in supersampled output px
        if jh == "LEFT": bx = ox
        elif jh == "RIGHT": bx = (r - bl) * K * SS - maxw * S
        else: bx = ((l + r) / 2 - bl) * K * SS - maxw * S / 2
        # place at whole supersampled pixels, then whole output pixels for the downscale
        bx -= pad; by = oy - pad
        bxo, byo = int(math.floor(bx / SS)), int(math.floor(by / SS))
        dx, dy = bx - bxo * SS, by - byo * SS
        W += SS; H += SS
        W += (-W) % SS; H += (-H) % SS
        rgb = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(rgb)
        shadow_layer = Image.new("L", (W, H), 0) if shadow else None
        sd = ImageDraw.Draw(shadow_layer) if shadow else None
        icons = []
        for li, ln in enumerate(lines):
            lw, atoms = ln[0], ln[1]
            if jh == "LEFT": lx = 0
            elif jh == "RIGHT": lx = (maxw - lw) * S
            else: lx = (maxw - lw) * S / 2
            x = dx + pad + lx
            line_top = dy + pad + li * (size + spacing) * S
            baseline = line_top + (size * S - (asc + desc)) / 2 + asc
            for a in atoms:
                if a[0] == "t":
                    s = a[1]
                    col = a[2] if a[2] is not None else base
                    c = tuple(int(round(max(0, min(1, float(col[i]))) * 255)) for i in range(3))
                    if s.strip():
                        sx = x
                        for seg, sk in segments(s, key):
                            fnt = pil_font(sk, size * S * FONT_SCALE.get(sk, 1))
                            if outline:
                                dr.text((sx, baseline), seg, font=fnt, fill=c + (255,), anchor="ls", stroke_width=ow + sb, stroke_fill=(0, 0, 0, 255))
                                if sb: dr.text((sx, baseline), seg, font=fnt, fill=c + (255,), anchor="ls", stroke_width=sb, stroke_fill=c + (255,))
                            else:
                                if shadow:
                                    sd.text((sx + 1 * S, baseline + 1 * S), seg, font=fnt, fill=255, anchor="ls", stroke_width=sb, stroke_fill=255)
                                dr.text((sx, baseline), seg, font=fnt, fill=c + (255,), anchor="ls", stroke_width=sb, stroke_fill=c + (255,))
                            sx += fnt.getlength(seg)
                    x += a[3] * S
                else:
                    _, path, ih, iw, xo, yo, tc = a[:7]
                    icons.append((path, x, line_top + (size * S - ih * S) / 2 - yo * S, iw * S, ih * S, xo * S, tc, a[0]))
                    x += iw * S
        out = rgb.resize((W // SS, H // SS), Image.LANCZOS)
        img = np.asarray(out).astype(np.float32) / 255
        clip = self.clip_px(e.clip)
        if shadow:
            sh = np.asarray(shadow_layer.resize((W // SS, H // SS), Image.LANCZOS)).astype(np.float32) / 255
            simg = np.zeros(sh.shape + (4,), np.float32); simg[..., 3] = sh * A * 0.9
            self.composite(simg, bxo, byo, clip)
        img = img.copy(); img[..., 3] *= A
        self.composite(img, bxo, byo, clip)
        # inline textures (|T...|t)
        for path, x, y, iw, ih, xo, tc, kind in icons:
            ww, hh = max(1, int(round(iw / SS))), max(1, int(round(ih / SS)))
            if kind == "atlas":
                a = self.lua.eval("_ui.atlas")[path.lower()]
                if a is None: self.report.append("missing inline atlas " + path); continue
                arr = self.assets.load(a[1]); tcx = (a[4], a[6], a[4], a[7], a[5], a[6], a[5], a[7])
            else:
                arr = self.assets.load(path)
                tcx = None if tc is None else (tc[0], tc[2], tc[0], tc[3], tc[1], tc[2], tc[1], tc[3])
            if arr is None: continue
            im = self.sample(arr, tcx, ww, hh)
            im[..., 3] *= A
            self.composite(im, bxo + int(round((x + xo) / SS)), byo + int(round(y / SS)), clip)

    @staticmethod
    def plain(t):
        return re.sub(r"\|T.-\|t", "", re.sub(r"\|c[0-9a-fA-F]{8}|\|r", "", t))

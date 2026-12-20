#!/usr/bin/env python3
"""Pictures of 1.9.1 for the patch notes and the CurseForge page (patch-notes/media/1.9.1_*.png, 1200x675, the size
and frame of the 1.9.0 pictures, tools/make_mine_showcase.py).

They are made from screens of the addon itself: the addon loaded in the test harness's Lua 5.1 with the mocked WoW
API, every frame, texture and text recorded and drawn at twice the size from Art/*.tga and WoW's icons (the window
renderer used for the 1.9.1 reviews, with Lato Bold standing in for the game's font). The renders go in one folder,
named as below; this script crops them and lays them out with a title, the way the 1.9.0 pictures are laid out.

  window screens (1872x1272): wb, abilities, prof_fishing, quests, weeklypicker, titlepicker, faire_table,
                              faire_album, reveal13 (1472x1002, the reveal on its own)
  mine screens (1872x1272):   surface_full, gilly_sell_full, gilly_diggers_full, goal_copper_full,
                              cave_deadmines_full, cave_uldaman_full, cave_brd_full, cave_core_full

  1.9.1_mine_gilly.png      Gilly's stall on the grass, her Sell page and Your diggers
  1.9.1_mine_goal.png       the mine screen: the goal card always on, Show me, the tools and the bar below
  1.9.1_mine_caves.png      the cave behind four layers: the Flooded Deadmines, Uldaman, Blackrock Depths, the Molten Core
  1.9.1_night_fair.png      Sayge's Table, a deal of 13 turned over, the Album with deck levels
  1.9.1_weekly_titles.png   the weekly picker's three tiers, a quest on tier 2, the title picker
  1.9.1_fishing.png         the dock with Pip and auto fishing
  1.9.1_ability_ranks.png   the Abilities page with ranks
  1.9.1_welcome_back.png    the Welcome back card

usage: python3 tools/make_191_pictures.py <renders dir> <font dir with Cinzel.ttf and Lato-Bold.ttf> [name ...]"""
import os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RENDERS = sys.argv[1] if len(sys.argv) > 1 else "renders"
FONTS = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "fonts")
ONLY = sys.argv[3:]
OUT = os.path.join(ROOT, "patch-notes", "media")
W, H = 1200, 675
GOLD = (210, 165, 90)
TITLE = (255, 214, 140)
SUB = (245, 232, 210)
HEAD = (255, 222, 150)
BODY = (238, 228, 212)

# crops, in the renders' own pixels (the window is drawn at twice its size)
PANE = (706, 232, 1824, 1214)          # the window's right pane (a tab's page)
FIELD = (66, 240, 1346, 1040)          # the mine's playfield
MINE = (50, 232, 1822, 1212)           # the whole mine screen under the tabs: playfield, side panel, bar below
GOALCARD = (1384, 246, 1802, 668)      # the mine's goal card


def font(size, title=False):
    if title:
        f = ImageFont.truetype(os.path.join(FONTS, "Cinzel.ttf"), size)
        try: f.set_variation_by_name("Bold")
        except Exception: pass
        return f
    return ImageFont.truetype(os.path.join(FONTS, "Lato-Bold.ttf"), size)


def shot(name, box=None):
    im = Image.open(os.path.join(RENDERS, name + ".png")).convert("RGBA")
    return im.crop(box) if box else im


def sub_box(box, x0, y0, x1, y1):
    """a box inside another, in the first box's own pixels"""
    return (box[0] + x0, box[1] + y0, box[0] + x1, box[1] + y1)


def gradient(top, bottom):
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / (H - 1)
        d.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)))
    return im.convert("RGBA")


def glow(im, box, color, blur=120, strength=0.3):
    g = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse(box, fill=color + (int(255 * strength),))
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(blur)))


def text(d, xy, s, size, fill, title=False, maxw=None, anchor="mm"):
    f = font(size, title)
    while maxw and size > 12 and d.textlength(s, font=f) > maxw:
        size -= 1; f = font(size, title)
    off = 3 if size >= 30 else 2
    for dx, dy in ((off, off), (0, off), (off, 0)):
        d.text((xy[0] + dx, xy[1] + dy), s, font=f, fill=(10, 6, 4), anchor=anchor)
    d.text(xy, s, font=f, fill=fill, anchor=anchor)


def wrap(d, s, f, width):
    lines, cur = [], ""
    for w in s.split(" "):
        t = (cur + " " + w).strip()
        if cur and d.textlength(t, font=f) > width: lines.append(cur); cur = w
        else: cur = t
    if cur: lines.append(cur)
    return lines


def rounded(im, r):
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, im.width - 1, im.height - 1], r, fill=255)
    out = im.copy(); out.putalpha(m)
    return out


def fit(pic, w=None, h=None):
    """pic scaled to a width or a height (its shape kept)"""
    if w: h = round(pic.height * w / pic.width)
    else: w = round(pic.width * h / pic.height)
    return pic.resize((w, h), Image.LANCZOS)


def panel(base, pic, xy, label=None, sub=None):
    """pic (already sized) at xy with rounded corners, a soft shadow, a gold edge and a caption plate at its bottom left"""
    x, y = xy
    w, h = pic.size
    sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x + 4, y + 6, x + w + 4, y + h + 6], 14, fill=(0, 0, 0, 160))
    base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    base.alpha_composite(rounded(pic, 14), (x, y))
    d = ImageDraw.Draw(base)
    d.rounded_rectangle([x, y, x + w - 1, y + h - 1], 14, outline=GOLD, width=3)
    if not label: return
    ph = 52 if sub else 34
    pw = min(w - 24, int(max(d.textlength(label, font=font(19)), d.textlength(sub or "", font=font(14)))) + 36)
    px0, py0 = x + 12, y + h - ph - 12
    pl = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(pl).rounded_rectangle([px0, py0, px0 + pw, py0 + ph], 10, fill=(12, 8, 6, 215))
    base.alpha_composite(pl)
    d = ImageDraw.Draw(base)
    cx = px0 + pw // 2
    if sub:
        text(d, (cx, py0 + 17), label, 19, HEAD, maxw=pw - 20)
        text(d, (cx, py0 + 38), sub, 14, BODY, maxw=pw - 20)
    else:
        text(d, (cx, py0 + ph // 2), label, 19, HEAD, maxw=pw - 20)


def caption(base, xy, w, label):
    """a caption centred under a panel at xy, w wide"""
    text(ImageDraw.Draw(base), (xy[0] + w // 2, xy[1]), label, 19, HEAD, maxw=w)


def notes(base, x, y, w, items, gap=22):
    """a column of short notes: a gold heading and a line or two under it"""
    d = ImageDraw.Draw(base)
    fh, fb = font(23), font(17)
    for head, body in items:
        text(d, (x, y), head, 23, HEAD, anchor="la")
        y += 32
        for line in wrap(d, body, fb, w):
            text(d, (x, y), line, 17, BODY, anchor="la")
            y += 24
        y += gap
    return y


def frame(im):
    ImageDraw.Draw(im).rounded_rectangle([2, 2, W - 3, H - 3], 20, outline=GOLD, width=4)


def header(im, title, sub):
    d = ImageDraw.Draw(im)
    text(d, (W // 2, 46), title, 46, TITLE, title=True, maxw=W - 80)
    text(d, (W // 2, 94), sub, 22, SUB, maxw=W - 80)


def save(im, name):
    frame(im)
    p = os.path.join(OUT, name + ".png")
    im.convert("RGB").save(p, optimize=True)
    print("wrote", p)


# ------------------------------------------------------------------ the pictures
def mine_gilly():
    im = gradient((34, 26, 18), (10, 7, 5))
    glow(im, (200, 120, 1000, 420), (120, 180, 255), strength=0.18)
    header(im, "Meet Gilly, the Claim Trader", "Her stall stands on the grass by the mine mouth, with your diggers' cart beside it")
    # the grass: the town, the lift tower, Gilly's stall (a purse over her head), the cat, the diggers' cart
    strip = fit(shot("surface_full", sub_box(FIELD, 0, 70, 1280, 336)), w=1120)
    panel(im, strip, (40, 122))
    y = 122 + strip.height + 16
    h = 655 - 30 - y
    sell = fit(shot("gilly_sell_full", sub_box(FIELD, 0, 0, 1280, 770)), h=h)
    dig = fit(shot("gilly_diggers_full", sub_box(FIELD, 0, 0, 1280, 770)), h=h)
    gap = (W - 80 - sell.width - dig.width) // 3
    x1, x2 = 40 + gap, 40 + 2 * gap + sell.width
    panel(im, sell, (x1, y)); caption(im, (x1, y + h + 18), sell.width, "Sell your goods, with a Keep for what you still need")
    panel(im, dig, (x2, y)); caption(im, (x2, y + h + 18), dig.width, "Hire up to 8 diggers for Trade Gold")
    save(im, "1.9.1_mine_gilly")


def mine_goal():
    im = gradient((30, 22, 14), (9, 6, 5))
    glow(im, (250, 250, 950, 700), (255, 160, 60), strength=0.22)
    header(im, "A goal card, always on", "Your next build or pick, step by step down to the ore, and where each good is found")
    pic = fit(shot("goal_copper_full", MINE), h=533)
    panel(im, pic, ((W - pic.width) // 2, 122))
    save(im, "1.9.1_mine_goal")


def mine_caves():
    im = gradient((26, 20, 16), (8, 6, 5))
    glow(im, (150, 300, 1050, 700), (255, 120, 40), strength=0.22)
    header(im, "A cave behind every layer", "Every layer has its own cave behind its walls, and it moves as your cat walks")
    w, h = 552, 252
    caves = [("cave_deadmines_full", "The Flooded Deadmines"), ("cave_uldaman_full", "Uldaman"),
             ("cave_brd_full", "Blackrock Depths"), ("cave_core_full", "The Molten Core")]
    for i, (name, label) in enumerate(caves):
        pic = shot(name, sub_box(FIELD, 0, 100, 1280, 100 + round(1280 * h / w)))
        pic = pic.resize((w, h), Image.LANCZOS)
        x = 40 + (i % 2) * (w + 16)
        y = 126 + (i // 2) * (h + 16)
        panel(im, pic, (x, y), label)
    save(im, "1.9.1_mine_caves")


def night_fair():
    im = gradient((40, 22, 64), (12, 8, 24))
    glow(im, (100, 120, 700, 600), (255, 150, 220), strength=0.2)
    header(im, "A cozy night at the Darkmoon Faire", "Sayge's Table, one big Deal button, and decks that keep levelling up")
    table = fit(shot("faire_table", sub_box(PANE, 0, 88, 1118, 982)), h=533 - 30)
    panel(im, table, (40, 122)); caption(im, (40, 122 + table.height + 18), table.width, "Sayge's Table: Deal, the free Reading, a Deck Box")
    x = 40 + table.width + 20
    w = W - 40 - x
    rv = fit(shot("reveal13"), w=w)
    panel(im, rv, (x, 122)); caption(im, (x, 122 + rv.height + 18), w, "Your cards turned over in the tent")
    y = 122 + rv.height + 44
    h = 655 - 30 - y
    # the Collector header and two whole deck rows (a row cut through the middle looks broken), centred in the column
    album = fit(shot("faire_album", sub_box(PANE, 0, 96, 1118, 446)), h=h)
    ax = x + (w - album.width) // 2
    panel(im, album, (ax, y)); caption(im, (x, y + album.height + 18), w, "Deck levels: Raise to 11")
    save(im, "1.9.1_night_fair")


def weekly_titles():
    im = gradient((26, 24, 46), (9, 8, 18))
    glow(im, (80, 160, 700, 640), (255, 200, 90), strength=0.16)
    header(im, "Weekly quests with three tiers", "Up to 70,000 TapCoins and 100 Prize Tickets a week, and the title you pick")
    w = 640
    picker = fit(shot("weeklypicker", sub_box(PANE, 26, 88, 1090, 742)), w=w)
    panel(im, picker, (40, 122)); caption(im, (40, 122 + picker.height + 18), w, "Pick a quest: three goals, each one paid")
    y = 122 + picker.height + 44
    row = fit(shot("quests", sub_box(PANE, 50, 608, 1070, 726)), w=w)
    panel(im, row, (40, y)); caption(im, (40, y + row.height + 18), w, "Your quest says which tier you are on")
    x = 40 + w + 20
    tp = fit(shot("titlepicker", (418, 178, 1458, 1138)), w=W - 40 - x)
    if tp.height > 533 - 30: tp = fit(tp, h=533 - 30)
    panel(im, tp, (x, 122)); caption(im, (x, 122 + tp.height + 18), tp.width, "Choose your cat's title")
    save(im, "1.9.1_weekly_titles")


def fishing():
    im = gradient((20, 44, 66), (8, 16, 26))
    glow(im, (60, 160, 760, 640), (120, 210, 255), strength=0.18)
    header(im, "Auto fishing and Pip", "Your cat fishes by itself, Pip fishes beside it, and fishing by hand pays far more")
    pic = fit(shot("prof_fishing", PANE), h=533)
    panel(im, pic, (40, 122))
    x = 40 + pic.width + 36
    notes(im, x, 140, W - 50 - x, [
        ("A catch every minute", "Auto fishing is on from the start, on any tab and while you are away."),
        ("Pip, your Fishing Buddy", "He fishes on his own line, up to a fish every 30 seconds."),
        ("Cast and Reel in", "Reel in as the bobber splashes. A quick reel is a Perfect, and a big one now and then pays 5 times."),
        ("Riggle's Fishing Contest", "Once a day: 20 Speckled Tastyfish by hand, or 40 on Sundays, for TapCoins and Prize Tickets."),
    ])
    save(im, "1.9.1_fishing")


def ability_ranks():
    im = gradient((36, 20, 22), (10, 6, 8))
    glow(im, (60, 160, 760, 640), (255, 120, 60), strength=0.2)
    header(im, "Train your abilities", "New ranks as your cat levels up, like at a class trainer")
    pic = fit(shot("abilities", PANE), h=533)
    panel(im, pic, (40, 122))
    x = 40 + pic.width + 36
    notes(im, x, 140, W - 50 - x, [
        ("Rank by rank", "Each rank hits harder, heals more or lasts longer. Train it for TapCoins once your cat reaches its level."),
        ("Train all", "Learns and trains everything your TapCoins allow, cheapest first. It asks first."),
        ("In Adventure", "Your cat always fights with the highest rank you trained."),
        ("Trained to the Whiskers", "A new class achievement for every ability at its highest rank."),
    ])
    save(im, "1.9.1_ability_ranks")


def welcome_back():
    im = gradient((30, 28, 40), (9, 9, 14))
    glow(im, (200, 140, 800, 640), (255, 210, 90), strength=0.16)
    header(im, "Welcome back", "Everything your cats did while you were away, on one card")
    pic = fit(shot("wb", (516, 66, 1360, 1210)), h=533)
    panel(im, pic, (60, 122))
    x = 60 + pic.width + 40
    notes(im, x, 140, W - 50 - x, [
        ("One card", "Trade Gold and goods, what your cat and Pip caught, your diggers' haul, expeditions, presents, Prize Tickets and chests."),
        ("A button for each", "Open, Claim or Bag takes you straight there. Anything waiting to be claimed stays on the card."),
        ("A quieter chat", "Notices show as a short line under the window and fade. Chat only answers the slash commands you type, plus one line when a new version is out."),
        ("Want the old way?", "Turn on Notices in chat in Settings, and type /tcf log to see the last notices again."),
    ])
    save(im, "1.9.1_welcome_back")


PICTURES = {
    "mine_gilly": mine_gilly, "mine_goal": mine_goal, "mine_caves": mine_caves, "night_fair": night_fair,
    "weekly_titles": weekly_titles, "fishing": fishing, "ability_ranks": ability_ranks, "welcome_back": welcome_back,
}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, fn in PICTURES.items():
        if not ONLY or name in ONLY: fn()

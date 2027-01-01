# Town Hub look: the homestead's sprites (buildings, spots, props) and the scene background.
# Each entry: name -> (w, h, body) in the sprite's own units; its feet are at the bottom middle.
from svglib import *

SPR = {}
def sprite(name, w, h):
    def deco(fn):
        SPR[name] = (w, h, fn)
        return fn
    return deco

# ---------------------------------------------------------------- the cat's house (3 sizes)
@sprite("house1", 150, 120)
def house1():
    # a traveller's tent with a lantern and a bedroll
    o = [shadow(75, 114, 64, 8)]
    d = "M12 112 L75 22 L138 112 Z"
    o.append(P(d, lin([(0, "#e0a24a"), (1, "#9a5a22")], 0, 0, 1, 0)))
    o.append(P("M75 22 L60 112 M75 22 L92 112", stroke="#7a4216", sw=1.6))
    o.append(P("M75 50 L58 112 H92 Z", lin([(0, "#3a2414"), (1, "#1a0f08")])))
    o.append(P(d))
    o.append(P("M75 22 V10", stroke=INK, sw=3) + flag(75, 2, 18, "#b0222a"))
    o.append(lantern(122, 86))
    o.append(P("M128 112 L122 92", stroke=INK, sw=2.2))
    return "".join(o)

@sprite("house2", 190, 170)
def house2():
    o = [shadow(95, 164, 86, 9)]
    o.append(chimney(128, 34, 16, 40))
    o.append(stone_wall(20, 130, 150, 34, "#8e8a92", 3))
    o.append(plaster_wall(26, 78, 138, 54))
    o.append(gable_roof(95, 18, 150, 64, "#b3402c"))
    o.append(window(40, 94, 20, 26) + window(130, 94, 20, 26))
    o.append(door(82, 118, 26, 46))
    o.append(window(86, 44, 18, 20))
    o.append(R(74, 162, 42, 5, "#7d7a80", rx=2, sw=2))
    o.append(hanging_sign(148, 112, 24, 18, paw(160, 122, 3.2)))
    o.append(P("M170 100 H146", stroke=INK, sw=3))
    return "".join(o)

@sprite("house3", 250, 230)
def house3():
    # a manor: stone ground floor, timbered upper floor, a tower with a gold spire
    o = [shadow(125, 224, 118, 10)]
    o.append(chimney(64, 60, 16, 44))
    # tower at the right
    o.append(stone_wall(168, 64, 58, 160, "#9a95a0", 12))
    o.append(P("M160 66 L197 6 L234 66 Z", lin([(0, "#4d6aa6"), (1, "#22345f")], 0, 0, 1, 0)))
    o.append(P("M197 6 V-6", stroke=INK, sw=3) + C(197, -8, 4, "#f3c34a", sw=1.6))
    o.append(P("M170 60 Q197 52 224 60", stroke="#f3c34a", sw=2.4))
    o.append(window(187, 84, 20, 30) + window(187, 134, 20, 30))
    # main hall
    o.append(stone_wall(18, 160, 156, 64, "#8e8a92", 5))
    o.append(plaster_wall(24, 96, 144, 66, "#f1dfb6"))
    o.append(hip_roof(24, 50, 144, 48, "#b3402c", 12, 0.5))
    o.append(window(36, 110, 20, 28) + window(136, 110, 20, 28) + window(86, 108, 20, 30))
    o.append(window(34, 176, 20, 28, arch=True) + window(138, 176, 20, 28))
    o.append(door(80, 166, 32, 58))
    o.append(R(66, 220, 60, 6, "#7d7a80", rx=2, sw=2))
    o.append(flag(120, 30, 22, "#b0222a"))
    o.append(lantern(70, 180) + lantern(122, 180))
    o.append(P("M196 168 l6 0", stroke="none"))
    return "".join(o)

# ---------------------------------------------------------------- Armory (Gear)
@sprite("armory", 210, 170)
def armory():
    o = [shadow(105, 164, 96, 9)]
    o.append(chimney(40, 30, 20, 46, "#6e5a52"))
    o.append(stone_wall(14, 76, 124, 88, "#85808c", 7))
    o.append(hip_roof(14, 40, 124, 38, "#4a4f63", 10, 0.55))
    # open forge shed at the right
    o.append(R(138, 92, 60, 72, lin([(0, "#2a1a10"), (1, "#120a06")]), sw=3))
    o.append(glow(168, 140, 44, "#ff8a2a", 0.9))
    o.append(P("M150 160 Q168 118 186 160 Z", lin([(0, "#ffd55a"), (1, "#ff5a1a")]), sw=2))
    o.append(P("M132 92 L168 66 L204 92 Z", lin([(0, "#7a5230"), (1, "#4a2e18")]), sw=3))
    o.append(R(137, 92, 6, 72, "#5a3418", sw=2) + R(193, 92, 6, 72, "#5a3418", sw=2))
    o.append(door(60, 112, 30, 52, "#5e361a"))
    o.append(window(26, 96, 18, 24) + window(106, 96, 18, 24))
    o.append(hanging_sign(22, 134, 30, 22, icon_anvil(37, 146, 0.9)))
    # anvil and a weapon rack out front
    o.append(icon_anvil(112, 156, 1.2))
    o.append(P("M100 166 V150 M124 166 V150", stroke="none"))
    return "".join(o)

# ---------------------------------------------------------------- Workshop (crafting)
@sprite("workshop", 180, 140)
def workshop():
    o = [shadow(90, 134, 84, 8)]
    o.append(plank_wall(18, 60, 144, 74, "#9a6434"))
    o.append(gable_roof(90, 14, 140, 48, "#7a5a3a"))
    o.append(R(58, 84, 64, 50, lin([(0, "#2c1a0e"), (1, "#140b05")]), sw=2.6))
    o.append(glow(90, 112, 30, "#ffb04a", 0.6))
    o.append(R(64, 108, 52, 8, "#a0703a", sw=2) + R(68, 116, 4, 18, "#6b4121", sw=1.6) + R(108, 116, 4, 18, "#6b4121", sw=1.6))
    o.append(window(28, 76, 18, 22, arch=False) + window(134, 76, 18, 22, arch=False))
    # crates and a saw horse
    o.append(R(148, 110, 22, 22, "#b07a3e", sw=2.2) + P("M148 110 L170 132 M170 110 L148 132", stroke="#6b4121", sw=1.5))
    o.append(R(8, 116, 18, 16, "#b07a3e", sw=2.2))
    o.append(hanging_sign(76, 60, 28, 18, P("M84 64 l12 10 M96 64 l-12 10", stroke="#d8dde6", sw=2.4)))
    return "".join(o)

# ---------------------------------------------------------------- gathering sites (one per family)
@sprite("site_mining", 170, 130)
def site_mining():
    o = [shadow(85, 124, 80, 8)]
    o.append(P("M6 124 Q20 40 85 30 Q150 40 164 124 Z", lin([(0, "#8a7f78"), (1, "#4e4642")])))
    o.append(P("M40 60 Q60 50 70 62 M110 52 Q128 48 138 64", stroke="#a99d95", sw=2, extra='opacity=".7"'))
    o.append(P("M52 124 V72 Q85 50 118 72 V124 Z", lin([(0, "#1a120c"), (1, "#050302")])))
    o.append(R(48, 66, 10, 58, "#7a4a22", sw=2.4) + R(112, 66, 10, 58, "#7a4a22", sw=2.4) + R(44, 60, 82, 11, "#8a5628", sw=2.4))
    o.append(lantern(62, 82) + glow(85, 110, 24, "#ffb04a", 0.35))
    o.append(P("M30 124 L140 124", stroke="#5a3a1a", sw=3) + P("M40 120 h90", stroke="#8a8a90", sw=2))
    o.append(R(120, 100, 30, 18, "#6b4121", rx=3, sw=2.2) + C(127, 120, 4, "#444", sw=1.6) + C(143, 120, 4, "#444", sw=1.6))
    o.append(C(128, 98, 5, "#e0a050", sw=1.5) + C(138, 97, 5, "#c0c8d8", sw=1.5))
    return "".join(o)

@sprite("site_cloth", 170, 130)
def site_cloth():
    o = [shadow(85, 124, 80, 8)]
    for (x, c) in ((10, "#6a4a8a"), (84, "#3a5a8a")):
        d = "M%g 124 L%g 52 L%g 124 Z" % (x, x + 38, x + 76)
        o.append(P(d, lin([(0, shade(c, 0.25)), (1, shade(c, -0.3))], 0, 0, 1, 0)))
        o.append(P("M%g 80 L%g 124 H%g Z" % (x + 38, x + 26, x + 50), "#1a1010"))
        o.append(P("M%g 52 V40" % (x + 38), stroke=INK, sw=2.4))
    o.append(R(62, 100, 44, 24, "#b07a3e", sw=2.2))
    o.append(R(66, 92, 36, 10, "#e8d8b0", rx=4, sw=2) + R(70, 84, 28, 9, "#b8a0d8", rx=4, sw=2))
    o.append(P("M8 60 Q85 40 162 60", stroke="#7a4a22", sw=2) + P("M40 52 l0 10 M70 46 l0 10 M100 46 l0 10 M130 52 l0 10", stroke="#c84a4a", sw=3))
    return "".join(o)

@sprite("site_skinning", 170, 130)
def site_skinning():
    o = [shadow(85, 124, 80, 8)]
    o.append(plank_wall(30, 64, 110, 60, "#8a5a30"))
    o.append(gable_roof(85, 24, 110, 42, "#5a6a3a"))
    o.append(door(72, 88, 26, 36, "#5e361a"))
    o.append(window(40, 80, 16, 20) + window(114, 80, 16, 20))
    # antlers over the door
    o.append(P("M74 70 q-8 -10 -4 -18 M74 70 q-2 -8 4 -12 M96 70 q8 -10 4 -18 M96 70 q2 -8 -4 -12", stroke="#f0e2c0", sw=3))
    o.append(P("M74 70 q-8 -10 -4 -18 M96 70 q8 -10 4 -18", stroke=INK, sw=0.8))
    # pelt frame
    o.append(R(140, 80, 26, 40, "none", stroke="#6b4121", sw=3) + E(153, 100, 9, 14, "#c89a62", sw=2))
    return "".join(o)

@sprite("spot_mining", 50, 40)
def spot_mining():
    o = [shadow(25, 37, 22, 4)]
    o.append(P("M4 38 L10 16 L24 6 L40 14 L47 38 Z", lin([(0, "#9a918c"), (1, "#5a524e")])))
    o.append(P("M16 26 l5 -4 4 5 -4 4z M30 18 l5 -3 3 5 -5 3z M28 30 l4 -2 2 4 -4 2z", "#ffcf5a", sw=1.4))
    return "".join(o)

@sprite("spot_cloth", 50, 40)
def spot_cloth():
    o = [shadow(25, 37, 22, 4)]
    o.append(R(6, 18, 38, 20, "#a0703a", sw=2.2) + P("M6 24 H44", stroke="#6b4121", sw=1.4))
    o.append(R(10, 8, 30, 12, "#d8c8f0", rx=5, sw=2) + R(14, 2, 22, 9, "#f0e0b8", rx=4, sw=2))
    return "".join(o)

@sprite("spot_skinning", 50, 40)
def spot_skinning():
    o = [shadow(25, 37, 22, 4)]
    o.append(P("M6 38 V6 M44 38 V6 M4 8 H46", stroke="#6b4121", sw=3))
    o.append(P("M14 10 q-4 10 0 22 q11 6 22 0 q4 -12 0 -22 z", "#b07a48", sw=2))
    return "".join(o)

@sprite("helper", 30, 36)
def helper():
    # a little worker cat in a hard hat, seen from the front
    o = [shadow(15, 34, 11, 2.5)]
    o.append(E(15, 26, 9, 9, "#e89a3a", sw=2.2))
    o.append(C(15, 14, 9, "#f0a848", sw=2.2))
    o.append(P("M8 9 L7 1 L12 6 Z M22 9 L23 1 L18 6 Z", "#f0a848", sw=1.8))
    o.append(P("M6 11 Q15 1 24 11 Z", "#ffd23a", sw=1.8))
    o.append(C(12, 15, 1.4, INK, stroke=None) + C(18, 15, 1.4, INK, stroke=None))
    o.append(P("M24 24 L29 14", stroke="#6b4121", sw=2.4) + P("M25 12 L31 16", stroke="#9aa0ac", sw=3))
    return "".join(o)

@sprite("forsale", 36, 40)
def forsale():
    o = [P("M18 40 V14", stroke=INK, sw=3), R(2, 4, 32, 16, "#d8b070", rx=2, sw=2.2),
         P("M8 12 h20", stroke="#7a4a22", sw=2), P("M12 16 h12", stroke="#7a4a22", sw=1.6)]
    return "".join(o)

# ---------------------------------------------------------------- garden, pond, kitchen, first aid
def _plot(crop):
    o = [P("M4 30 L12 8 H76 L84 30 Z", lin([(0, "#6a4222"), (1, "#3e2410")]))]
    for k in range(3):
        y = 13 + k * 6
        o.append(P("M%g %g H%g" % (12 - k * 2.5, y, 76 + k * 2.5), stroke="#2a180a", sw=1.4))
    o.append(R(2, 30, 84, 6, "#8a5a30", rx=2, sw=2))
    if crop == "sprout":
        for k in range(8):
            x = 14 + k * 8.5
            o.append(P("M%g 24 q-3 -6 -6 -6 M%g 24 q3 -7 7 -6" % (x, x), stroke="#5aaa3a", sw=2.2))
    elif crop == "ripe":
        for k in range(8):
            x = 14 + k * 8.5
            o.append(P("M%g 26 V10" % x, stroke="#3e8a2a", sw=2))
            o.append(P("M%g 18 q-5 -2 -6 -7 M%g 16 q5 -2 6 -7" % (x, x), stroke="#4ea83a", sw=2.2))
            o.append(C(x, 9, 3.2, ["#ff6a8a", "#ffd24a", "#b88aff"][k % 3], sw=1.4))
    return "".join(o)

@sprite("plot_empty", 88, 38)
def plot_empty(): return _plot(None)
@sprite("plot_sprout", 88, 38)
def plot_sprout(): return _plot("sprout")
@sprite("plot_ripe", 88, 38)
def plot_ripe(): return _plot("ripe")

@sprite("dock", 130, 70)
def dock():
    o = []
    for x in (18, 52, 86):
        o.append(R(x, 36, 7, 32, "#5a3418", sw=2))
    o.append(P("M4 30 L110 30 L122 44 L16 44 Z", lin([(0, "#b07a3e"), (1, "#7a4a22")])))
    for x in range(20, 116, 12):
        o.append(P("M%g 31 L%g 43" % (x, x + 2), stroke="#5a3418", sw=1.4))
    o.append(R(92, 14, 18, 16, "#8a5a30", sw=2) + P("M94 20 h14", stroke="#5a3418", sw=1.2))
    return "".join(o)

@sprite("fisher", 48, 50)
def fisher():
    # Pip, the fishing buddy, with a rod
    o = [E(18, 38, 10, 9, "#8a9aa8", sw=2.2), C(18, 25, 10, "#9aabb8", sw=2.2)]
    o.append(P("M10 19 L9 10 L15 16 Z M26 19 L27 10 L21 16 Z", "#9aabb8", sw=1.8))
    o.append(C(14, 25, 1.5, INK, stroke=None) + C(22, 25, 1.5, INK, stroke=None))
    o.append(P("M8 16 Q18 6 28 16", stroke="#c8402a", sw=3))
    o.append(P("M26 36 L46 4", stroke="#6b4121", sw=2.2) + P("M46 4 Q48 24 44 46", stroke="#ddd", sw=0.9))
    return "".join(o)

@sprite("kitchen", 140, 110)
def kitchen():
    o = [shadow(70, 104, 64, 7)]
    o.append(R(18, 44, 8, 60, "#6b4121", sw=2.2) + R(114, 44, 8, 60, "#6b4121", sw=2.2))
    o.append(P("M6 50 L70 16 L134 50 Z", lin([(0, "#c05a2a"), (1, "#7a2e14")]), sw=3))
    o.append(P("M20 50 h100", stroke=INK, sw=3))
    o.append(glow(70, 90, 30, "#ff8a2a", 0.8))
    o.append(P("M52 102 l6 -10 6 8 6 -12 6 10 6 -6 4 10 z", "#ffb03a", sw=1.6))
    o.append(P("M46 74 Q70 104 94 74 Z", lin([(0, "#4a4a52"), (1, "#1e1e24")])) + P("M42 74 h56", stroke=INK, sw=3.2))
    o.append(R(104, 80, 22, 24, "#a0703a", sw=2) + R(14, 86, 24, 18, "#b07a3e", sw=2))
    return "".join(o)

@sprite("aidtent", 120, 96)
def aidtent():
    o = [shadow(60, 90, 56, 6)]
    o.append(P("M6 90 L60 18 L114 90 Z", lin([(0, "#f4ead2"), (1, "#c8b690")], 0, 0, 1, 0)))
    o.append(P("M60 40 L46 90 H74 Z", "#3a2414"))
    o.append(R(50, 50, 20, 6, "#c8202a", stroke=None) + R(57, 43, 6, 20, "#c8202a", stroke=None))
    o.append(P("M60 18 V8", stroke=INK, sw=2.6))
    return "".join(o)

# ---------------------------------------------------------------- Casino tavern
@sprite("tavern", 260, 210)
def tavern():
    o = [shadow(130, 204, 122, 10)]
    o.append(chimney(200, 30, 18, 50, "#6e4a3a"))
    o.append(stone_wall(18, 150, 224, 54, "#7e7480", 4))
    o.append(plank_wall(24, 86, 212, 66, "#7a3a2a", vertical=False))
    o.append(hip_roof(24, 40, 212, 48, "#2d3b5e", 12, 0.6))
    # marquee sign with bulbs
    o.append(R(60, 58, 140, 34, lin([(0, "#3a0f14"), (1, "#1a0508")]), rx=6, sw=3))
    o.append(R(64, 62, 132, 26, "none", rx=4, stroke="#f3c34a", sw=2))
    for k in range(12):
        x = 66 + k * 11.5
        o.append(glow(x, 58, 6, "#ffe08a", 0.9) + C(x, 58, 2.2, "#fff4c0", stroke=None))
        o.append(glow(x, 92, 6, "#ffe08a", 0.9) + C(x, 92, 2.2, "#fff4c0", stroke=None))
    o.append(icon_cards(92, 75, 1.0) + icon_coin(168, 75, 8))
    o.append(window(36, 104, 22, 30, arch=False) + window(202, 104, 22, 30, arch=False))
    o.append(window(34, 162, 26, 30) + window(200, 162, 26, 30))
    # swinging doors with warm light behind
    o.append(R(104, 146, 52, 58, lin([(0, "#ffcf6a"), (1, "#ff8a2a")]), sw=3))
    o.append(glow(130, 176, 40, "#ffb04a", 0.6))
    o.append(R(108, 160, 21, 28, "#8a4a22", rx=2, sw=2.2) + R(131, 160, 21, 28, "#8a4a22", rx=2, sw=2.2))
    o.append(lantern(96, 150) + lantern(164, 150))
    o.append(flag(30, 18, 24, "#1f7a3a"))
    return "".join(o)

# ---------------------------------------------------------------- Market (Shop), quest board, gate
@sprite("market", 160, 120)
def market():
    o = [shadow(80, 114, 74, 7)]
    o.append(R(20, 40, 7, 74, "#6b4121", sw=2.2) + R(133, 40, 7, 74, "#6b4121", sw=2.2))
    o.append(R(14, 76, 132, 38, lin([(0, "#b07a3e"), (1, "#6b4121")]), sw=3))
    o.append(P("M20 84 h120", stroke="#5a3418", sw=1.4))
    for k in range(6):
        x = 8 + k * 24
        c = "#b8202a" if k % 2 == 0 else "#f4ead2"
        o.append(P("M%g 30 H%g L%g 52 Q%g 58 %g 52 Z" % (x, x + 24, x + 24, x + 12, x), c, sw=2.4))
    o.append(R(6, 22, 148, 10, "#7a2e14", rx=2, sw=2.6))
    # goods: potions, chest, bolts of cloth
    o.append(R(30, 64, 12, 14, "#4a8ad8", rx=3, sw=1.8) + R(46, 62, 12, 16, "#d84a6a", rx=3, sw=1.8) + R(62, 66, 10, 12, "#5ad87a", rx=3, sw=1.8))
    o.append(R(86, 60, 34, 18, lin([(0, "#c88a3a"), (1, "#7a4a1a")]), rx=3, sw=2.2) + R(86, 66, 34, 3, "#f3c34a", stroke=None) + R(100, 64, 6, 7, "#f3c34a", sw=1.2))
    o.append(icon_coin(132, 68, 6))
    return "".join(o)

@sprite("questboard", 84, 90)
def questboard():
    o = [shadow(42, 86, 36, 5)]
    o.append(R(12, 30, 6, 56, "#6b4121", sw=2.2) + R(66, 30, 6, 56, "#6b4121", sw=2.2))
    o.append(R(6, 20, 72, 46, lin([(0, "#a0703a"), (1, "#6b4121")]), rx=2, sw=3))
    o.append(P("M2 20 L42 4 L82 20 Z", "#7a3a2a", sw=2.6))
    for (x, y, r) in ((14, 26, -6), (36, 24, 4), (56, 28, -3), (22, 44, 5), (46, 44, -5)):
        o.append(R(x, y, 16, 18, "#f4e6c0", rx=1, sw=1.5, extra='transform="rotate(%g %g %g)"' % (r, x + 8, y + 9)))
        o.append(P("M%g %g h10 M%g %g h8" % (x + 3, y + 7, x + 3, y + 11), stroke="#8a7050", sw=1.1))
    return "".join(o)

@sprite("gate", 200, 170)
def gate():
    o = [shadow(100, 164, 94, 8)]
    for x in (14, 142):
        o.append(stone_wall(x, 40, 44, 124, "#8e8a94", 10))
        o.append(P("M%g 40 L%g 14 L%g 40 Z" % (x - 4, x + 22, x + 48), lin([(0, "#4d6aa6"), (1, "#22345f")], 0, 0, 1, 0)))
        o.append(window(x + 14, 66, 16, 24))
    o.append(stone_wall(56, 50, 88, 34, "#8e8a94", 3))
    o.append(P("M56 164 V110 Q100 70 144 110 V164 Z", lin([(0, "#f4c87a", 0.9), (1, "#b06a2a", 0.4)])))
    o.append(P("M56 164 V110 Q100 70 144 110 V164", stroke=INK, sw=3.2))
    o.append(R(54, 44, 92, 10, "#6b6670", sw=2.6))
    for x in range(58, 146, 12):
        o.append(R(x, 36, 8, 10, "#8e8a94", sw=2))
    # banners
    o.append(P("M76 84 h14 v30 l-7 -6 -7 6 z", "#b0222a", sw=2) + P("M110 84 h14 v30 l-7 -6 -7 6 z", "#b0222a", sw=2))
    o.append(paw(83, 96, 2.6) + paw(117, 96, 2.6))
    o.append(flag(36, 0, 16, "#b0222a", False) + flag(164, 0, 16, "#b0222a", False))
    return "".join(o)

@sprite("dummies", 100, 80)
def dummies():
    o = [shadow(50, 76, 46, 5)]
    for (x, c) in ((24, "#c8a060"), (72, "#b89050")):
        o.append(P("M%g 76 V20" % x, stroke="#6b4121", sw=4))
        o.append(P("M%g 34 h28" % (x - 14), stroke="#6b4121", sw=4))
        o.append(E(x, 44, 11, 16, c, sw=2.4) + C(x, 20, 8, c, sw=2.2))
        o.append(C(x, 44, 6, "none", stroke="#b8202a", sw=2) + C(x, 44, 2, "#b8202a", stroke=None))
    return "".join(o)

@sprite("caravan", 130, 90)
def caravan():
    o = [shadow(65, 86, 60, 5)]
    o.append(P("M14 64 V34 Q65 0 116 34 V64 Z", lin([(0, "#f4ead2"), (1, "#c8b690")]), sw=3))
    o.append(P("M40 14 V64 M65 8 V64 M90 14 V64", stroke="#b8a070", sw=1.5))
    o.append(R(8, 60, 114, 12, "#8a5a30", sw=2.6))
    for x in (32, 98):
        o.append(C(x, 76, 11, "#7a4a22", sw=2.6) + C(x, 76, 3, "#3a2414", stroke=None) + P("M%g 66 V86 M%g 76 H%g" % (x, x - 10, x + 10), stroke="#5a3418", sw=1.4))
    o.append(P("M122 66 L130 80", stroke="#6b4121", sw=3))
    return "".join(o)

def _monument(metal):
    c = {"bronze": ("#e0a060", "#8a4a1a"), "silver": ("#eef2f8", "#7a8494"), "gold": ("#ffe58a", "#c07a10")}[metal]
    o = [shadow(45, 124, 40, 6)]
    o.append(R(14, 96, 62, 28, lin([(0, "#a8a2ac"), (1, "#5e5862")]), rx=2, sw=3))
    o.append(R(22, 84, 46, 14, lin([(0, "#b8b2bc"), (1, "#6e6872")]), rx=2, sw=2.6))
    # a sitting cat statue
    o.append(E(45, 66, 18, 20, lin([(0, c[0]), (1, c[1])], 0, 0, 1, 1), sw=2.8))
    o.append(C(45, 40, 14, lin([(0, c[0]), (1, c[1])], 0, 0, 1, 1), sw=2.8))
    o.append(P("M34 32 L32 18 L42 28 Z M56 32 L58 18 L48 28 Z", c[0], sw=2.2))
    o.append(P("M62 76 Q76 60 66 48", stroke=c[1], sw=5) + P("M62 76 Q76 60 66 48", stroke=INK, sw=1.4))
    o.append(C(40, 40, 1.6, INK, stroke=None) + C(50, 40, 1.6, INK, stroke=None))
    o.append(P("M30 58 Q36 52 40 60", stroke="#fff", sw=2, extra='opacity=".6"'))
    return "".join(o)

@sprite("statue_bronze", 90, 128)
def statue_bronze(): return _monument("bronze")
@sprite("statue_silver", 90, 128)
def statue_silver(): return _monument("silver")
@sprite("statue_gold", 90, 128)
def statue_gold(): return _monument("gold")

@sprite("wardrobe", 150, 140)
def wardrobe():
    o = [shadow(75, 134, 70, 7)]
    o.append(plaster_wall(18, 64, 114, 70, "#e8d0e8", "#5a2e4a"))
    o.append(gable_roof(75, 20, 114, 46, "#6a3a8a"))
    o.append(R(40, 84, 70, 50, lin([(0, "#ffe0a0"), (1, "#e0903a")]), rx=2, sw=3))
    o.append(glow(75, 108, 34, "#ffc45a", 0.5))
    # a mannequin in a cape in the shop window
    o.append(R(73, 94, 4, 36, "#6b4121", stroke=None) + P("M62 96 L88 96 L94 126 L56 126 Z", "#b0222a", sw=2))
    o.append(C(75, 92, 6, "#e8c8a0", sw=1.8))
    o.append(P("M40 84 H110", stroke=INK, sw=3) + R(36, 80, 78, 8, "#5a2e4a", sw=2.2))
    o.append(hanging_sign(112, 70, 24, 18, P("M118 76 q6 -4 12 0 l-2 8 h-8 z", "#f3c34a", sw=1)))
    return "".join(o)

@sprite("library", 110, 180)
def library():
    o = [shadow(55, 174, 50, 7)]
    o.append(stone_wall(20, 54, 70, 120, "#9a95a0", 10))
    o.append(P("M12 56 L55 4 L98 56 Z", lin([(0, "#3d7a5a"), (1, "#1a4a32")], 0, 0, 1, 0)))
    o.append(C(55, 80, 12, lin([(0, "#bfe8ff"), (1, "#4a8ad8")]), sw=2.6) + P("M55 68 V92 M43 80 H67", stroke="#2a4a7a", sw=1.6))
    o.append(window(34, 104, 14, 22) + window(62, 104, 14, 22))
    o.append(door(42, 136, 26, 38, "#5e361a"))
    o.append(hanging_sign(64, 136, 26, 18, R(70, 140, 14, 10, "#c8202a", rx=1, sw=1.2) + P("M77 140 V150", stroke="#f3c34a", sw=1)))
    return "".join(o)

@sprite("trophyhall", 150, 130)
def trophyhall():
    o = [shadow(75, 124, 70, 7)]
    o.append(R(14, 112, 122, 12, "#a8a2ac", sw=2.6))
    for x in (22, 50, 90, 118):
        o.append(R(x, 56, 10, 56, lin([(0, "#f0ece4"), (1, "#a8a29a")], 0, 0, 1, 0), sw=2.4))
    o.append(R(14, 46, 122, 12, "#cfc8c0", sw=2.6))
    o.append(P("M8 48 L75 12 L142 48 Z", lin([(0, "#e8e0d4"), (1, "#a8a098")]), sw=3))
    o.append(glow(75, 86, 26, "#ffcf6a", 0.7))
    o.append(P("M64 74 h22 q0 16 -11 18 q-11 -2 -11 -18 z", lin([(0, "#ffe58a"), (1, "#c07a10")]), sw=2) + R(70, 94, 10, 10, "#c07a10", sw=1.8))
    o.append(P("M75 26 l3 6 6 1 -4.5 4 1 6 -5.5 -3 -5.5 3 1 -6 -4.5 -4 6 -1z", "#f3c34a", sw=1.2))
    return "".join(o)

@sprite("faire", 150, 130)
def faire():
    o = [shadow(75, 124, 70, 7)]
    for k in range(8):
        x0 = 10 + k * 16.25
        c = "#5a2a8a" if k % 2 == 0 else "#1a1a3a"
        o.append(P("M75 14 L%g 124 L%g 124 Z" % (x0, x0 + 16.25), c, stroke=None))
    o.append(P("M75 14 L10 124 H140 Z", "none"))
    o.append(P("M60 124 Q75 80 90 124 Z", "#150a1a"))
    o.append(P("M75 14 V2", stroke=INK, sw=2.6) + C(75, 2, 4, "#f3c34a", sw=1.4))
    o.append(P("M10 124 Q40 112 75 118 Q110 112 140 124", stroke="#f3c34a", sw=2))
    return "".join(o)

@sprite("mineshaft", 80, 90)
def mineshaft():
    o = [shadow(40, 86, 36, 5)]
    o.append(P("M8 86 L20 20 H60 L72 86", stroke="#6b4121", sw=5))
    o.append(P("M14 52 H66 M18 30 H62", stroke="#6b4121", sw=4))
    o.append(C(40, 18, 10, "none", stroke="#8a8a90", sw=3) + P("M40 18 V70", stroke="#9a9a9a", sw=1.4))
    o.append(R(32, 66, 16, 12, "#5a3a1a", sw=2))
    return "".join(o)

# ---------------------------------------------------------------- props
@sprite("tree_a", 90, 110)
def tree_a(): return tree(45, 106, 1.15)
@sprite("tree_b", 70, 110)
def tree_b(): return pine(35, 106, 1.2)
@sprite("bush", 56, 34)
def bush():
    return (shadow(28, 30, 24, 4) + C(18, 20, 11, rad([(0, "#6aae4a"), (1, "#2f6a2a")], 0.4, 0.3, 0.7), sw=2.4) +
            C(36, 18, 13, rad([(0, "#72b850"), (1, "#306a2a")], 0.4, 0.3, 0.7), sw=2.4) + C(14, 16, 2.4, "#ff7a9a", sw=1) + C(40, 12, 2.4, "#ffd24a", sw=1))
@sprite("lamp", 24, 64)
def lamp():
    return (shadow(12, 62, 8, 2) + P("M12 62 V14", stroke=INK, sw=3.4) + P("M12 62 V14", stroke="#3a3a44", sw=1.6) +
            glow(12, 10, 18, "#ffcf6a", 0.9) + R(6, 2, 12, 14, "#ffe08a", rx=2, sw=2) + P("M4 2 h16", stroke=INK, sw=3))
@sprite("fence", 90, 26)
def fence():
    o = [P("M2 10 H88 M2 18 H88", stroke="#7a4a22", sw=3.4)]
    for x in (6, 30, 54, 78):
        o.append(P("M%g 26 V4 l3 -3 3 3 V26 Z" % x, "#a06a34", sw=1.8))
    return "".join(o)
@sprite("flowers", 44, 22)
def flowers():
    o = []
    for k, (x, c) in enumerate(((6, "#ff6a8a"), (14, "#ffd24a"), (22, "#b88aff"), (30, "#ff8a4a"), (38, "#ffffff"))):
        o.append(P("M%g 22 V%g" % (x, 10 + (k % 2) * 3), stroke="#3e8a2a", sw=1.8) + C(x, 9 + (k % 2) * 3, 3.2, c, sw=1.2))
    return "".join(o)
@sprite("barrels", 50, 40)
def barrels():
    return (shadow(25, 38, 22, 3) + R(4, 12, 20, 26, lin([(0, "#b07a3e"), (1, "#6b4121")], 0, 0, 1, 0), rx=5, sw=2.2) +
            P("M4 18 h20 M4 32 h20", stroke="#3a2a1a", sw=1.6) + R(26, 18, 20, 20, "#a0703a", sw=2.2) + P("M26 18 l20 20 M46 18 l-20 20", stroke="#6b4121", sw=1.3))
@sprite("well", 64, 72)
def well():
    return (shadow(32, 68, 28, 4) + stone_wall(10, 44, 44, 24, "#8e8a94", 2) + P("M14 44 V16 M50 44 V16", stroke="#6b4121", sw=3.4) +
            P("M6 18 L32 4 L58 18 Z", "#8a3a2a", sw=2.4) + P("M32 18 V34", stroke="#bbb", sw=1.2) + R(27, 32, 10, 8, "#7a4a22", sw=1.6))
@sprite("banner", 30, 80)
def banner():
    return (shadow(10, 78, 7, 2) + P("M8 78 V6", stroke=INK, sw=3.2) + C(8, 4, 3, "#f3c34a", sw=1.4) +
            P("M9 10 H28 V52 L18.5 44 L9 52 Z", lin([(0, "#c8323a"), (1, "#7a141a")]), sw=2.2) + paw(18.5, 26, 3.6))
@sprite("rocks", 50, 28)
def rocks():
    return (shadow(25, 26, 22, 3) + P("M4 26 L10 12 L22 8 L28 26 Z", lin([(0, "#a8a2a0"), (1, "#5e5856")])) +
            P("M24 26 L30 14 L42 14 L46 26 Z", lin([(0, "#9a9490"), (1, "#5a5452")])))
@sprite("campfire", 44, 40)
def campfire():
    return (glow(22, 26, 24, "#ff9a3a", 0.8) + P("M8 36 L36 28 M8 28 L36 36", stroke="#6b4121", sw=4) +
            P("M14 30 q0 -14 8 -22 q2 10 6 12 q4 -4 2 -10 q8 10 0 20 z", lin([(0, "#ffe07a"), (1, "#ff5a1a")]), sw=1.8))
@sprite("cloud1", 220, 80)
def cloud1():
    d = "M20 66 Q6 66 8 52 Q10 38 30 40 Q34 18 62 20 Q80 2 108 14 Q132 4 150 24 Q180 18 188 40 Q212 42 210 58 Q208 70 190 68 Z"
    return P(d, lin([(0, "#fff6e8"), (0.7, "#f6d8b8"), (1, "#e8b08a")]), stroke=None) + P(d, stroke="#c88a70", sw=1.6, extra='opacity=".5"')
@sprite("cloud2", 160, 60)
def cloud2():
    d = "M14 50 Q2 48 6 36 Q10 26 26 28 Q30 10 56 14 Q74 0 98 12 Q118 8 128 24 Q154 24 152 40 Q150 52 134 50 Z"
    return P(d, lin([(0, "#fff2e4"), (0.7, "#f2ccb0"), (1, "#e0a888")]), stroke=None) + P(d, stroke="#c88a70", sw=1.6, extra='opacity=".5"')

# ---------------------------------------------------------------- the scene background (1100 x 720)
BG_W, BG_H = 1100, 720
PLAZA = (550, 560)    # the cat's plaza
def background():
    o = []
    # golden-hour sky
    o.append(R(0, 0, BG_W, 300, lin([(0, "#23305e"), (0.35, "#4a5aa0"), (0.7, "#e69a72"), (1, "#ffd08a")]), stroke=None))
    o.append(C(820, 236, 120, rad([(0, "#fff2c0", 0.95), (0.25, "#ffd88a", 0.6), (1, "#ffb060", 0)]), stroke=None))
    o.append(C(820, 236, 30, "#fff6d8", stroke=None))
    # far mountains (blue-violet) with snow
    far = "M0 250 L70 190 L120 214 L200 150 L270 204 L330 176 L420 226 L500 160 L560 120 L640 180 L720 150 L800 206 L880 168 L960 212 L1040 160 L1100 196 V300 H0 Z"
    o.append(P(far, lin([(0, "#7a78b0"), (1, "#5a5a8e")]), stroke=None))
    o.append(P("M180 166 L200 150 L222 168 L210 164 L200 172 Z M540 134 L560 120 L582 138 L568 134 L556 142 Z M1024 172 L1040 160 L1058 176 L1046 172 Z", "#f4f0ff", stroke=None, extra='opacity=".85"'))
    near = "M0 280 L90 236 L160 262 L250 222 L340 258 L420 240 L520 272 L600 250 L700 276 L780 246 L880 270 L980 238 L1100 262 V320 H0 Z"
    o.append(P(near, lin([(0, "#56608a"), (1, "#3e4a6a")]), stroke=None))
    # the forest line
    import random
    rnd = random.Random(7)
    trees = []
    x = -10
    while x < BG_W + 20:
        h = rnd.uniform(26, 44); w = h * 0.5
        y = 300 + rnd.uniform(-6, 6)
        trees.append('M%g %g L%g %g L%g %g Z' % (x - w, y, x, y - h, x + w, y))
        x += rnd.uniform(12, 22)
    o.append(P(" ".join(trees), "#2a4a3a", stroke=None))
    # the meadow
    o.append(P("M0 296 Q550 270 1100 296 V720 H0 Z", lin([(0, "#6fa84a"), (0.4, "#5e9a3e"), (1, "#4a7e30")]), stroke=None))
    # warm light pool in the middle, darker edges
    o.append(E(550, 480, 560, 280, rad([(0, "#ffe9a0", 0.35), (1, "#ffe9a0", 0)]), stroke=None))
    # soft darker patches so the meadow is not flat
    for (px, py, rx, ry) in [(150, 420, 150, 40), (900, 380, 170, 36), (330, 700, 220, 40), (760, 690, 200, 34), (1040, 560, 90, 60), (80, 600, 110, 50)]:
        o.append(E(px, py, rx, ry, rad([(0, "#3f7a2a", 0.35), (1, "#3f7a2a", 0)]), stroke=None))
    dots = []
    for _ in range(140):
        gx, gy = rnd.uniform(0, BG_W), rnd.uniform(320, 720)
        col = rnd.choice(["#ffe27a", "#ffffff", "#ff9ab0", "#c6a2ff"])
        dots.append(C(gx, gy, 1.2 + (gy - 300) / 260.0, col, stroke=None))
    o.append(G("".join(dots), extra='opacity=".8"'))
    # grass tufts
    tufts = []
    for _ in range(420):
        gx, gy = rnd.uniform(0, BG_W), rnd.uniform(310, 720)
        s = 0.6 + (gy - 300) / 420.0
        tufts.append("M%g %g l%g %g M%g %g l%g %g" % (gx, gy, -2 * s, -5 * s, gx + 2 * s, gy, 1.5 * s, -6 * s))
    o.append(P(" ".join(tufts), stroke="#3e7a2a", sw=1.3, extra='opacity=".55"'))
    light = []
    for _ in range(260):
        gx, gy = rnd.uniform(0, BG_W), rnd.uniform(310, 720)
        light.append("M%g %g l-1.5 -4" % (gx, gy))
    o.append(P(" ".join(light), stroke="#9ad06a", sw=1.2, extra='opacity=".6"'))
    # the river from the right hills down into the pond
    river = "M1100 330 Q1010 340 1000 380 Q990 430 1040 470 L1100 470 Z"
    o.append(P("M1100 318 Q1000 322 984 378 Q972 432 1010 486 L1040 486 Q1004 432 1016 384 Q1030 344 1100 342 Z", lin([(0, "#4a9ad8"), (1, "#2a6aa8")]), sw=2.6))
    # the pond
    o.append(E(930, 630, 190, 80, lin([(0, "#2a5a7a"), (1, "#1a3a5a")]), sw=3.4))
    o.append(E(930, 622, 178, 68, lin([(0, "#5ab0e0"), (0.6, "#3a88c0"), (1, "#2a6aa0")]), stroke=None))
    o.append(P("M800 610 q20 -4 40 0 M880 640 q24 -5 48 0 M960 606 q20 -4 40 0 M1000 650 q18 -4 36 0", stroke="#bfe8ff", sw=2, extra='opacity=".7"'))
    o.append(E(880, 600, 40, 8, "#ffffff", stroke=None, extra='opacity=".18"'))
    # reeds
    reeds = []
    for k in range(14):
        rx = 760 + k * 9 + rnd.uniform(-2, 2)
        reeds.append("M%g %g q2 -14 -2 -24" % (rx, 640 + rnd.uniform(-8, 10)))
    o.append(P(" ".join(reeds), stroke="#3a6a2a", sw=2.4))
    # dirt paths: the road up to the gate, the cross road, little paths to each place
    road = "M500 720 Q520 620 536 560 Q544 430 540 300 L560 300 Q560 430 566 560 Q582 620 606 720 Z"
    o.append(P(road, lin([(0, "#e0b878"), (1, "#c09058")]), stroke=None))
    o.append(P("M0 470 Q200 430 380 470 Q470 492 550 500 Q640 492 760 470 Q900 440 1100 470", stroke="#c89a60", sw=26, extra='opacity=".95"'))
    o.append(P("M0 470 Q200 430 380 470 Q470 492 550 500 Q640 492 760 470 Q900 440 1100 470", stroke="#e0b878", sw=20))
    o.append(P("M540 430 Q400 400 270 394 M560 430 Q700 400 860 380 M330 500 Q300 560 330 610 M770 500 Q800 560 860 580", stroke="#d8ae70", sw=12, extra='opacity=".9"'))
    pebbles = []
    for _ in range(120):
        t = rnd.uniform(0, 1)
        px = 546 + rnd.uniform(-10, 10) + (t - 0.5) * 20
        py = 300 + t * 420
        pebbles.append("M%g %g h2" % (px, py))
    o.append(P(" ".join(pebbles), stroke="#a07848", sw=2, extra='opacity=".6"'))
    # the plaza: a round cobbled circle where the cat stands
    px, py = PLAZA
    o.append(E(px, py, 150, 52, lin([(0, "#b8ac9a"), (1, "#8a7e6e")]), sw=3.4))
    o.append(E(px, py - 3, 136, 44, lin([(0, "#cfc3b0"), (1, "#a0927e")]), stroke="#7a6e5e", sw=1.6))
    cob = []
    for ring in range(1, 4):
        rx, ry = 136 * ring / 4.0, 44 * ring / 4.0
        cob.append("M%g %g A%g %g 0 1 0 %g %g A%g %g 0 1 0 %g %g" % (px - rx, py - 3, rx, ry, px + rx, py - 3, rx, ry, px - rx, py - 3))
    o.append(P(" ".join(cob), stroke="#8a7e6c", sw=1.2, extra='opacity=".7"'))
    o.append(E(px, py - 3, 64, 20, "#f3c34a", stroke="#a0720e", sw=2, extra='opacity=".9"'))
    o.append(E(px, py - 3, 52, 15, lin([(0, "#ffe9a0"), (1, "#e0a83a")]), stroke=None))
    # vignette
    o.append(R(0, 0, BG_W, BG_H, rad([(0, "#000", 0), (0.7, "#000", 0), (1, "#000", 0.45)], 0.5, 0.55, 0.75), stroke=None))
    return svg(BG_W, BG_H, "".join(o))

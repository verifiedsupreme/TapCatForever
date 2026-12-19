# 1.9.1 nothing the cat wears is cut off, anywhere it is shown.
#
# The art: every cat drawing is SVG in a 256-unit square and used to be rendered inside that square only,
# so anything past it (a wizard hat's tip, a party hat's pompom, long axe blades, crown flames) shipped cut
# flat. Every art tool renders through tools/catcanvas.py now, with room around the square, and the build
# stops on a drawing that reaches the edge of that room; the drawings that were cut reach past the square.
#
# The places that show a cat: each one keeps room for what the look draws (Cat:DrawnBox, CatVector.lua) and
# says how much it has (Cat:SetRoom). For every piece, the box must hold everything the cat really draws as
# it animates, paws resting and tapping (measured with tools/catrender.py's recorder); and in every view
# (the HUD with its text above or below, the party cats, the window's stage, the try-on box, Dyes,
# Adventure, the Casino's slots, blackjack and death roll, the fishing dock, the mine, the welcome box, a
# friend's profile and the dungeon reward box), at the size that view draws the cat, the box must fit the
# room: up to text and buttons for the drawings, up to a hard edge for glows too.
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))

SLOTS = ("head", "shoulder", "back", "chest", "main", "off", "effect", "skin", "acc", "race", "pattern", "neck", "belt")


def check_art():
    """every place that turns cat drawings into textures renders them with room around the 256 square
    (tools/catcanvas.py), and the drawings that reach past it are whole"""
    import re
    src = {f: open(os.path.join(ROOT, "tools", f), encoding="utf-8").read()
           for f in ("build_vector_art.py", "setlib.py", "make_custom_legendaries.py", "make_faces.py", "make_renown_art.py")}
    for f, text in src.items():
        assert "catcanvas.render(" in text and "catcanvas.emit(" in text, "cat clip: %s renders cat drawings without catcanvas" % f
        # a direct Chromium render of a 256 square would cut them again
        assert not re.search(r'render_svg\.js"\),\s*\w+,\s*"(256|512)"', text), "cat clip: %s renders the bare 256 square" % f
    import catcanvas
    assert catcanvas.PAD >= 64, "cat clip: catcanvas.PAD shrank to %d" % catcanvas.PAD
    # the build stops on a drawing that reaches the padded edge
    from PIL import Image
    edge = Image.new("RGBA", (catcanvas.SIDE, catcanvas.SIDE), (0, 0, 0, 0)); edge.putpixel((0, 40), (255, 255, 255, 255))
    try:
        catcanvas.crop(edge, 1); raise AssertionError("cat clip: catcanvas.crop let a drawing at the padded edge through")
    except catcanvas.CropError: pass
    # drawings that were cut flat before 1.9.1 reach past the square now (canvas units: the 512 canvas)
    files = ["VectorData.lua"] + ["Sets/" + f for f in sorted(os.listdir(os.path.join(ROOT, "Sets"))) if f.endswith(".lua")]
    vec = {}
    rx = re.compile(r'"([^"]+)"\]\s*=\s*\{\s*"([^"]+)",\s*(-?\d+),\s*(-?\d+),\s*(\d+),\s*(\d+),')
    for f in files:
        for m in rx.finditer(open(os.path.join(ROOT, f), encoding="utf-8").read()):
            k, t, x, y, w, h = m.groups(); vec[k] = (int(x), int(y), int(w), int(h))
    past = {  # drawing: (side, at least this far past it)
        "cos:head_wizard:f": ("top", 12), "cos:head_partyhat:f": ("top", 20), "cos:head_headdress:f": ("top", 20),
        "achievement_profession_chefhat": ("top", 10), "inv_axe_24": ("right", 28), "inv_staff_31": ("top", 10),
        "inv_shield_27": ("bottom", 12), "cos:wpn_scythe:f": ("right", 8), "cat:face_pet10": ("top", 2),
        "cos:mc_crown:fl1": ("top", 60), "cos:shapers_hammer:fl1": ("right", 60), "cos:kroldok_helm:sb2": ("top", 10),
        "cos:fx_bfd_drift:tent1": ("left", 10), "cos:fx_bfd_drift:tent3": ("right", 30),
    }
    for k, (side, d) in past.items():
        assert k in vec, "cat clip: no drawing " + k
        x, y, w, h = vec[k]
        got = {"top": -y, "left": -x, "right": x + w - 512, "bottom": y + h - 512}[side]
        assert got >= d, "cat clip: %s ends %d units past the %s of the square, was cut there before 1.9.1 (want %d)" % (k, got, side, d)
    return len(vec)


TRUTH = r'''
local AX = { TOPLEFT = 0, TOP = .5, TOPRIGHT = 1, LEFT = 0, CENTER = .5, RIGHT = 1, BOTTOMLEFT = 0, BOTTOM = .5, BOTTOMRIGHT = 1 }
local AY = { TOPLEFT = 0, TOP = 0, TOPRIGHT = 0, LEFT = .5, CENTER = .5, RIGHT = .5, BOTTOMLEFT = 1, BOTTOM = 1, BOTTOMRIGHT = 1 }
local function vis(t)
  if not t.shown then return false end
  local f = t.parent
  while f do if f.shown == false then return false end; f = f.parent end
  return true
end
-- what a cat really draws now, on the 512 canvas (the cat is 512 px): drawings (Art\v\ c_, i_, k_ textures)
-- in solid, and those plus the effect's base texture (Art\<name>, not Art\v) in glow
function _rec.truth(cat, solid, glow)
  local size = cat.size
  for _, t in ipairs(_rec.texOf(cat.frame)) do
    local p = t.path
    if p and not t.isMask and not t.aFleeting and vis(t) and ((t.alpha or 1) * (t.va or 1)) > 0.03 and t.pt and t.w and t.w > 1 and t.h and t.h > 1 then
      local drawing = p:find("\\v\\[cik]_") ~= nil
      local base = p:find("\\Art\\[^\\]+$") ~= nil and not p:find("\\Art\\cat_") and not p:find("\\Art\\face_")
        and not p:find("\\Art\\paw_")
      if drawing or base then
        local pt, rp = t.pt[1], t.pt[3]
        local rx, ry = AX[rp] * size + t.pt[4], AY[rp] * size - t.pt[5]
        local x0, y0 = rx - AX[pt] * t.w, ry - AY[pt] * t.h
        for _, b in ipairs(drawing and { solid, glow } or { glow }) do
          b[1] = math.min(b[1], x0); b[2] = math.min(b[2], y0)
          b[3] = math.max(b[3], x0 + t.w); b[4] = math.max(b[4], y0 + t.h)
          if drawing then b[5] = p end
        end
      end
    end
  end
end
'''


def check_envelope():
    """Cat:DrawnBox holds everything each piece really draws as it animates, paws resting and tapping"""
    from catrender import CatRender
    r = CatRender()
    lua = r.lua
    lua.execute(TRUTH)
    T = r.TCF
    truth = lua.eval("_rec.truth")
    cat = r.cat(512)
    items = sorted((k, it) for k, it in T.ITEMS.items() if it.slot in SLOTS)
    # real gear drawings: weapons in either paw (mirrored in the left), shields and held items
    gear = []
    for k, e in T.VEC.items():
        if ":" in k: continue
        kind = e[8]
        if kind == "weapon": gear += [("main", k), ("off", k)]
        elif kind in ("shield", "held"): gear.append(("off", k))
    bad, n = [], 0
    def measure(look, secs):
        r.apply(cat, look)
        solid = lua.table_from([1e9, 1e9, -1e9, -1e9, ""]); glow = lua.table_from([1e9, 1e9, -1e9, -1e9])
        steps = max(1, int(secs * 10))
        for down in (False, True):
            r.paws(cat, down, down)
            for _ in range(steps):
                r.step(cat, 0.1)
                truth(cat, solid, glow)
        return solid, glow
    def compare(name, solid, glow):
        for want, got, what in ((solid, cat.DrawnBox(cat, False), "drawing"), (glow, cat.DrawnBox(cat, True), "glow")):
            if want[1] > 1e8: continue
            x0, y0, x1, y1 = got
            if want[1] < x0 - 1 or want[2] < y0 - 1 or want[3] > x1 + 1 or want[4] > y1 + 1:
                bad.append("%s: its %s reaches %.0f %.0f %.0f %.0f, past Cat:DrawnBox %.0f %.0f %.0f %.0f (%s)"
                           % (name, what, want[1], want[2], want[3], want[4], x0, y0, x1, y1, want[5] if what == "drawing" else ""))
    for k, it in items:
        animated = T.AnimOf(it) is not None or it.slot == "effect"
        solid, glow = measure({it.slot: k}, 3.0 if animated else 0.1)
        compare(k, solid, glow); n += 1
    for slot, key in gear:
        g = lua.table_from({"id": "gear:1", "gear": True, "icon": key, "slot": "MAINHAND" if slot == "main" else "OFFHAND",
                            "name": key, "rarity": 3, "c1": lua.table_from([1, 1, 1])})
        solid, glow = measure({slot: g}, 0.1)
        compare("gear %s in the %s hand" % (key, slot), solid, glow); n += 1
    assert not bad, "cat clip: Cat:DrawnBox misses what the cat draws:\n  " + "\n  ".join(bad[:20])
    return n


VIEWS = r'''
local T = TapCatForever
local db = T.db
db.ui.testMode = true
local cats = {}
local make = T.CreateCat
T.CreateCat = function(...) local c = make(...); cats[#cats + 1] = c; return c end
local fails = {}
local function ck(c, m) if not c and #fails < 25 then fails[#fails + 1] = m end end
-- every place that shows a cat
db.ui.textAbove, db.ui.textGap, db.ui.catOnly, db.ui.showLevel = true, nil, false, true
T.hud:ApplySettings()
T:PartyTestInject(4)
T:ToggleWindow()
local win = T.window
for i = 1, 12 do pcall(win.SelectTab, win, i) end
T:ToggleDyeVat()
T:ShowWelcome()
T:ShowPartyProfile({ name = "Friend", class = "MAGE", level = 30, look = T:GetAppearance(), eq = {} })
local tier
for _, t in pairs(T.TIERS or {}) do if t.name and t.key then tier = t; break end end
if tier then T:ShowDungeonReward(tier, nil, {}, {}) end
pcall(T.OpenMine, T)
-- the try-on box shows when the window's character column is folded away
local left = win.parts.left
left:Hide()
win:MirrorPreview({ fur = T.ITEMS.fur_snow })
left:Show()
_viewCats = {}
for _, c in ipairs(cats) do
  if c.onLook or c.room then _viewCats[#_viewCats + 1] = c end
end
if T.welcome and T.welcome.cat then _viewCats[#_viewCats + 1] = T.welcome.cat end
table.insert(_viewCats, 1, T.cat)
local seen = {}
for _, c in ipairs(_viewCats) do
  if c ~= T.cat and not (c.room and c.room.name == "Mine") then c:ApplyAppearance({ fur = T.ITEMS.fur_ginger }) end
  local nm = c.room and c.room.name or (c.onLook and "?" or "-")
  seen[#seen + 1] = nm .. "@" .. c.size
end
return table.concat(seen, ", ")
'''

CHECK = r'''
local T = TapCatForever
local CANVAS = 512
-- signed reach past each side of the cat's frame, in screen px (negative: inside the frame)
local function reach(c, glow)
  local x0, y0, x1, y1 = c:DrawnBox(glow)
  local k = c.size / CANVAS
  return -y0 * k, -x0 * k, (x1 - CANVAS) * k, (y1 - CANVAS) * k
end
-- (the same as Cat:Reach, worked out again here from the box)
local SIDES = { "top", "left", "right", "bottom" }
local function fits(c, name, glowOnly)
  local room = c.room
  if not room then return "no room set" end
  local out = {}
  for _, which in ipairs({ { room.solid, false }, { room.clip, true } }) do
    local r, glow = which[1], which[2]
    if r then
      local d = { reach(c, glow) }
      for i, s in ipairs(SIDES) do
        if r[s] and d[i] > r[s] + 1 then
          out[#out + 1] = string.format("%s %s reaches %.1f px past the %s, room %.1f", glow and "glow" or "drawing", room.name, d[i], s, r[s])
        end
      end
    end
  end
  return #out > 0 and table.concat(out, "; ") or nil
end
_fits = fits
'''


HUD_FEET = r'''
local T = TapCatForever
local ui, hud, cat = T.db.ui, T.hud, T.cat
local height, infoY
local setH, setP = hud.SetHeight, hud.info.SetPoint
hud.SetHeight = function(s, h) height = h; return setH(s, h) end
hud.info.SetPoint = function(s, p, rel, rp, x, y) infoY = y; return setP(s, p, rel, rp, x, y) end
local bare = { fur = T.ITEMS.fur_ginger }
local tall = { fur = T.ITEMS.fur_ginger, head = T.ITEMS.set_mc_crown or T.ITEMS.head_wizard }
local out = "ok"
for _, anchor in ipairs({ "BOTTOM", "TOPLEFT", "CENTER" }) do
  for _, above in ipairs({ true, false }) do
    ui.point = { anchor, anchor, 10, 200 }; ui.textAbove = above; ui.textGap = 4; ui.catOnly = false
    cat:ApplyAppearance(bare); hud:ApplySettings()
    local function feet()
      local p = ui.point
      local fb = p[1]:find("BOTTOM") and 0 or p[1]:find("TOP") and -height or -height / 2
      return p[4] + fb + (above and 0 or height - 120)
    end
    local f0, h0 = feet(), height
    local look = above and tall or { fur = T.ITEMS.fur_ginger, main = T.ITEMS.set_lotus_weapon }
    cat:ApplyAppearance(look)
    local oT, _, _, oB = cat:Overflow(false, true)
    local head = math.ceil(above and oT or oB)
    if head < 1 then out = "the test look reaches no further than the cat's square (" .. anchor .. ")" end
    if height ~= h0 + head then out = string.format("HUD frame %s after a %d px reach, was %s", tostring(height), head, tostring(h0)) end
    if math.abs(infoY) ~= 4 + head then out = "HUD text at " .. tostring(infoY) .. ", want " .. (4 + head) end
    if math.abs(feet() - f0) > 1e-6 then out = anchor .. ": the cat's feet moved for a tall look (" .. (above and "text above" or "text below") .. ")" end
    cat:ApplyAppearance(bare)
    if height ~= h0 or math.abs(feet() - f0) > 1e-6 then out = anchor .. ": back to the bare look, the HUD did not come back" end
  end
end
hud.SetHeight, hud.info.SetPoint = setH, setP
ui.point = { "BOTTOM", "BOTTOM", 0, 160 }; ui.textAbove = true
hud:ApplySettings()
-- the companion walks beside your cat's drawing, past a wide cape too
T.db.coins = 2000000
T:BuyCompanion("orange"); T:SetCompanion("orange"); T:BuyCompanionWalk()
local wide, best = nil, -1e9   -- the cape or shoulders reaching furthest past both sides of the cat
for _, it in pairs(T.ITEMS) do
  if it.slot == "back" or it.slot == "shoulder" then
    cat:ApplyAppearance({ fur = T.ITEMS.fur_ginger, [it.slot] = it })
    local _, l, r = cat:Reach(false, true)
    if math.min(l, r) > best then wide, best = it, math.min(l, r) end
  end
end
for _, back in ipairs({ false, true }) do
  local look = { fur = T.ITEMS.fur_ginger }
  if back then look[wide.slot] = wide end
  cat:ApplyAppearance(look)
  T:CompanionRefresh()
  local w = T.CompanionWalkerFrame and T.CompanionWalkerFrame()
  if not (w and w:IsShown()) then out = "no companion walking"; break end
  w.placed = false
  _update(1.1)
  local _, rL, rR = cat:Reach(false, true)
  local reach = w.right and rR or rL
  if back and reach < 3 then out = wide.id .. " reaches only " .. reach .. " px past the HUD cat" end
  if w.edge < math.ceil(reach) - 1 then out = string.format("the companion walks %d px from your cat's frame, over a drawing reaching %.1f px", w.edge, reach) end
end
cat:ApplyAppearance(T:GetAppearance())
return out
'''


def check_views(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    listing = lua.execute(VIEWS)
    lua.execute(CHECK)
    T = lua.eval("TapCatForever")
    cats = lua.eval("_viewCats")
    fits = lua.eval("_fits")
    names = set()
    looks = []
    base = T.ITEMS["fur_ginger"]
    for k, it in sorted(T.ITEMS.items()):
        if it.slot in SLOTS: looks.append((k, {it.slot: it}))
    for k, e in sorted(T.VEC.items()):
        if ":" in k: continue
        if e[8] in ("weapon", "shield", "held"):
            for slot in (("main", "off") if e[8] == "weapon" else ("off",)):
                g = lua.table_from({"id": "gear:1", "gear": True, "icon": k, "slot": "MAINHAND" if slot == "main" else "OFFHAND",
                                    "name": k, "rarity": 3, "c1": lua.table_from([1, 1, 1])})
                looks.append(("gear %s (%s)" % (k, slot), {slot: g}))
    # the worst of every slot at once: for each side, the piece of each slot that reaches furthest past it,
    # all worn together
    probe = lua.eval("TapCatForever.CreateCat(UIParent, 512, { preview = true })")
    worst = {}
    for name, look in looks:
        l = dict(look); l.setdefault("fur", base)
        probe.ApplyAppearance(probe, lua.table_from(l))
        for glow in (False, True):
            reach = probe.Reach(probe, glow)
            for i, side in enumerate(("top", "left", "right", "bottom")):
                for slot, it in look.items():
                    key = (side, glow, slot)
                    if key not in worst or reach[i] > worst[key][0]: worst[key] = (reach[i], it)
    for side in ("top", "left", "right", "bottom"):
        for glow in (False, True):
            l = {slot: v[1] for (sd, g, slot), v in worst.items() if sd == side and g == glow}
            looks.append(("every slot's furthest %s piece%s" % (side, " (with glows)" if glow else ""), l))
    bad = []
    runs = [(i, None) for i in range(1, len(cats) + 1)]
    # the HUD with its text below the cat too, and its party cats on the left
    runs.append((1, {"textAbove": False, "partySide": "left"}))
    ui = lua.eval("TapCatForever.db.ui")
    for i, settings in runs:
        c = cats[i]
        if settings:
            for k, v in settings.items(): ui[k] = v
            lua.eval("TapCatForever.hud").ApplySettings(lua.eval("TapCatForever.hud"))
        c.ApplyAppearance(c, lua.table_from({"fur": base}))   # lays the view out once, so it says which it is
        room = c.room
        vname = room.name if room else "?"
        names.add(vname)
        for name, look in looks:
            l = dict(look)
            if "fur" not in l and "skin" not in l: l["fur"] = base
            if vname == "Mine":
                for s in ("head", "main", "off"): l.pop(s, None)
            if vname == "Fishing dock":
                if not (l.get("main") and not l["main"].gear and l["main"].art == "wpn_fishpole"): l["main"] = T.ITEMS["wpn_fishpole"]
                l.pop("off", None)
            if vname == "Fishing buddy":
                continue
            c.ApplyAppearance(c, lua.table_from(l))
            why = fits(c, name)
            if why: bad.append("%s on a %d px cat: %s" % (name, c.size, why))
        if vname == "Fishing buddy":
            for lv in (1, 2, 4):
                l = {"fur": T.ITEMS["fur_snow"], "main": T.ITEMS["wpn_fishpole_a" if lv >= 4 else "wpn_fishpole"] or T.ITEMS["wpn_fishpole"]}
                if lv >= 2: l["head"] = T.ITEMS["craft_fishing_hat"]
                c.ApplyAppearance(c, lua.table_from(l))
                why = fits(c, "buddy %d" % lv)
                if why: bad.append("fishing buddy level %d: %s" % (lv, why))
    assert not bad, "cat clip: looks cut off or covered in their views (%d):\n  " % len(bad) + "\n  ".join(bad[:25])
    # the HUD makes room for a tall hat without moving the cat: its feet stay where they were
    r = lua.execute(HUD_FEET)
    assert r == "ok", "cat clip: " + str(r)
    return listing, len(looks)


def check(seed, load_addon):
    n_tex = check_art()
    listing, n_looks = check_views(seed, load_addon)
    n_env = check_envelope()
    print("cat clip section (%d drawings rendered with room round the square; Cat:DrawnBox holds what %d pieces draw as they animate; "
          "%d looks fit every view: %s): all checks passed" % (n_tex, n_env, n_looks, listing))

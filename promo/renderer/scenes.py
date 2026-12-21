#!/usr/bin/env python3
"""The promo renders: a believable mid-to-late game save (sim.py's 100 days of a casual player on a Warrior cat,
then a cat of level 57 with gear, cosmetics, a guild and the other professions filled in) and the screens.

usage: scenes.py [<repo> <save.lua> <out dir> [shot ...]]   (defaults: this checkout, saves/warrior_100d.lua, ../renders, every shot)
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from render import Renderer

ENRICH = r'''
local T = TapCatForever
local db = T.db
local cls = _SIM_CLASS or "WARRIOR"
T:SetClass(cls)
local cd = T:CD()
-- a cat of level 57, three quarters of the way to 58
cd.level = 57
cd.xp = math.floor(T.XPForLevel(57) * 0.72)
db.coins = 412650
db.taps = 1873402
db.coinsEarned = 3912840
db.purrHintSeen = true
db.chestGlow = nil
db.stats.pets = math.max(db.stats.pets or 0, 2140)
db.stats.chests = math.max(db.stats.chests or 0, 311)
db.daily = db.daily or {}
db.daily.streak, db.daily.best = 23, 41
db.profGuides = { family = true, herbalism = true, firstaid = true, fishing = true, cooking = true }
-- gear from the chests of a level 57 cat, the best of it worn
for i = 1, 60 do db.coins = db.coins + 100000; T:OpenChest("heroic") end
for i = 1, 40 do db.coins = db.coins + 100000; T:OpenChest("strong") end
db.coins = 412650
if T.EquipBestGear then T:EquipBestGear(cls) end
-- two trinkets (they have no stats, so EquipBestGear leaves the slots empty): two a level 57 Warrior
-- picks up in the dungeons of its level
do
  local bag, eq = T:Bag(cls), T:GearEquipped(cls)
  local want = { TRINKET1 = "Vigilance Charm", TRINKET2 = "Second Wind" }
  for id, it in pairs(T.GEAR) do
    for slot, name in pairs(want) do
      if it.name == name and it.slot == "TRINKET" and not eq[slot] then bag[id] = math.max(bag[id] or 0, 1); T:EquipGear(id, slot, cls) end
    end
  end
end
-- a few months of cosmetics (every fourth one of the chest and set looks), the Thane's set worn
local mine = T:Owned(cls)
local k = 0
for _, it in ipairs(T.ITEM_LIST) do
  if (it.source == "loot" or it.source == "set" or it.source == "purr" or it.source == "craft") then
    k = k + 1
    if k % 4 == 0 then mine[it.id] = 1 end
  end
end
for _, id in ipairs({ "set_thanes_crown", "set_thanes_shoulders", "set_thanes_chest", "set_thanes_cape", "set_thanes_hammer" }) do
  local it = T.ITEMS[id]
  if it then mine[id] = 1; T:Equip(it, cls) end
end
-- the guild: Blacksmithing 262, an Armorsmith, Artisan of the Thorium Brotherhood, orders on the board
local craft = T:CraftProf()
local s = T:ProfState()
s.skill[craft] = 262
if T.ChooseSpec then T:ChooseSpec("armorsmith") end
if T.AddGuildRep then T:AddGuildRep(craft, 9840 - (T:GuildRep(craft) or 0)) end
local dep = T.DepthState and T:DepthState()
if dep then
  dep.filled = 87
  -- Guild Marks earned with the reputation, most of them spent at the Quartermaster
  if T.GuildMarks then T:GuildMarks(craft); dep.marks[craft] = 2135; dep.marksEver[craft] = math.max(dep.marksEver[craft] or 0, 9840) end
end
-- rare finds: the simulation never spends them, a player turns most of them in (work orders, the
-- Quartermaster, a legendary set), so the guild page shows a few dozen
s.mats.blackdiamond, s.mats.starruby, s.mats.bloodmountain = 86, 41, 9
-- the board: orders posted over the last day (they last 24 hours). A board without a Black Diamond
-- order (its icon, INV_Misc_Gem_06, isn't in the game: the addon shows its fallback icon there)
if T.WorkOrders then
  local list
  for seed = 1, 200 do
    dep.orders[craft] = {}; dep.orderAt = dep.orderAt or {}; dep.orderAt[craft] = 0
    math.randomseed(seed)
    list = T:WorkOrders(craft)
    -- and one whose order lines fit beside their buttons: a line is 380 wide whatever the buttons,
    -- so a long one runs under the Craft button (also in the game)
    local ok, seen = true, {}
    for _, o in ipairs(list) do
      if o.key == "blackdiamond" or seen[o.key] then ok = false end
      seen[o.key] = true
      local line = T:OrderText(o) .. string.format("  (%s/%s)", T.Commas(o.n), T.Commas(o.n))
      local w = _py_text(line, "FRIZ", 10, "", 0, true, 0, 0, false)
      if w > ((T.OrderCanCraft and T:OrderCanCraft(o)) and 325 or 375) then ok = false end
    end
    if ok then break end
  end
  local left = { 5 * 3600 + 12 * 60, 9 * 3600 + 41 * 60, 14 * 3600 + 7 * 60, 19 * 3600 + 33 * 60, 23 * 3600 + 18 * 60, 23 * 3600 + 52 * 60 }
  for i, o in ipairs(list) do o.expires = time() + (left[i] or 23 * 3600) end
end
s.mats.thorium = math.max(s.mats.thorium or 0, 4800)
s.mats.arcane = math.max(s.mats.arcane or 0, 31)
s.mats.enchthorium = 6
-- the Gilded Tycoon Cat (the Hall of Renown's 10,000 Renown milestone) under the Thane's set, and the
-- Merchant Baron title (5,000 Renown)
if T.ITEMS.skin_tycoon and mine.skin_tycoon then T:Equip(T.ITEMS.skin_tycoon, cls) end
if T.SetTitle then T:SetTitle("Merchant Baron") end
-- no companion out: a companion is a real 3D model (in the corner of the cat's picture), which the
-- renderer can't draw
if T.SetCompanion then T:SetCompanion(nil, cls) end
-- the Hall of Renown: the simulated player put every Renown point into Prosperity; a person also
-- takes a few of the cheap ranks of the other perks and a rank or two of the Crest, and saves the rest
-- toward the Golden Paws
if T.BuyHallLegacy then
  for _, k in ipairs({ "veins", "luckypaw", "swift", "veins", "luckypaw", "veins", "swift", "veins", "luckypaw", "veins" }) do T:BuyHallLegacy(k) end
end
if T.BuyHallCrest then T:BuyHallCrest(); T:BuyHallCrest() end
-- the Monument: this player poured about a fifth of its Trade Gold (the simulation a twelfth), so the
-- statue is gold (tier 15); the Trade Gold in hand stays as it was
local g0 = s.gold
s.gold = g0 + 16.5e18
if T.MonumentPour then T:MonumentPour("all") end
s.gold = g0
'''


class Promo:
    def __init__(self, repo, save):
        self.R = Renderer(repo)
        lua = self.R.lua
        lua.execute(open(save, encoding="utf-8").read())
        lua.execute(r'''
          _clock = _SIM_CLOCK
          time = function() return math.floor(_SIM_T0 + _clock) end
          GetServerTime = time
          date = function(f, t) return os.date(f, t or time()) end
          UnitClass = function() local c = _SIM_CLASS or "WARRIOR"; return c:sub(1, 1) .. c:sub(2):lower(), c end
          UnitLevel = function() return 60 end
          UnitRace = function() return "Human", "Human", 1 end
          _charName = "Whiskerforge"
        ''')
        # the save's character
        lua.execute(r'''
          local chars = rawget(TapCatForeverDB, "chars")
          if type(chars) == "table" then
            local name = next(chars)
            if name then _charName = name:match("^([^%-]+)") or _charName end
          end
        ''')
        lua.execute("math.randomseed(20261221)")
        self.R.login()
        lua.execute("math.randomseed(1221)")
        lua.execute(ENRICH)
        for _ in range(5): lua.execute("_update(0.2)")

    def window(self, tab=None):
        lua = self.R.lua
        lua.execute("local T = TapCatForever; if not (T.window and T.window:IsShown()) then T:ToggleWindow() end")
        if tab:
            lua.execute("local w = TapCatForever.window; w:SelectTab(w.%s)" % tab)
        for _ in range(6): lua.execute("_update(0.2)")

    def lua(self, code):
        return self.R.lua.execute(code)

    def tick(self, n=6):
        for _ in range(n): self.R.lua.execute("_update(0.2)")

    def save(self, name, out, extra=(), root=None):
        # eyes open: no blink (or a pet's happy face) caught in the picture
        self.lua("""
          local c = TapCatForever.window and TapCatForever.window.preview
          if c then c.blinkAt = GetTime() + 30; c.faceOverride = nil end
          _update(0.05)""")
        win = self.R.lua.eval(root or "TapCatForever.window")
        roots = [win] + [self.R.lua.eval(e) for e in extra]
        im, rep = self.R.shot(roots if extra else win)
        p = os.path.join(out, name + ".png")
        im.save(p)
        print(p, im.size)
        for r in rep: print("   ", r)
        return im, rep


SHOTS = {}
def shot(fn): SHOTS[fn.__name__] = fn; return fn

@shot
def prof(P, out):
    P.window("TAB_PROFESSIONS")
    P.lua('local w = TapCatForever.window; w.profSel = TapCatForever:MainProf(); w.profView = "main"; w.spotScroll = 0; w:Refresh()')
    P.tick()
    return P.save("1_professions", out)

@shot
def guild(P, out):
    P.window("TAB_PROFESSIONS")
    P.lua('local w = TapCatForever.window; w.profSel = TapCatForever:MainProf(); w.profView = "guild"; w:Refresh()')
    P.tick()
    return P.save("2_guild", out)

@shot
def renown(P, out):
    P.window("TAB_PROFESSIONS")
    P.lua('local w = TapCatForever.window; w.profSel = TapCatForever:MainProf(); w.profView = "renown"; w:Refresh()')
    P.tick()
    return P.save("3_renown", out)

@shot
def hall(P, out):
    P.window("TAB_PROFESSIONS")
    P.lua('local w = TapCatForever.window; w.profSel = TapCatForever:MainProf(); w.profView = "renown"; w:Refresh(); TapCatForever:ToggleHall()')
    P.tick()
    return P.save("3_hall", out, root="TapCatForeverHall")

@shot
def monument(P, out):
    P.window("TAB_PROFESSIONS")
    P.lua('local w = TapCatForever.window; w.profSel = TapCatForever:MainProf(); w.profView = "renown"; w:Refresh()')
    P.tick()
    # (opened over the Renown view: over the Veins the page's last hint line peeks out under the
    # panel's bottom edge, as it does in the game)
    P.lua('local w = TapCatForever.window; local f = w.profMonument; if f and not f:IsShown() then f:Show() end; w:Refresh()')
    P.tick()
    return P.save("4_monument", out)

@shot
def prof_compact(P, out):
    P.window("TAB_PROFESSIONS")
    P.lua('local w = TapCatForever.window; w:SetCompact(true); w.profSel = TapCatForever:MainProf(); w.profView = "main"; w.spotScroll = 0; w:Refresh()')
    P.tick()
    return P.save("1_professions_compact", out)

@shot
def prof_fishing(P, out):
    P.window("TAB_PROFESSIONS")
    P.lua('local w = TapCatForever.window; w.profSel = "fishing"; w.profView = "main"; w:Refresh()')
    P.tick(12)
    return P.save("1_professions_fishing", out)

@shot
def guild_compact(P, out):
    P.window("TAB_PROFESSIONS")
    P.lua('local w = TapCatForever.window; w:SetCompact(true); w.profSel = TapCatForever:MainProf(); w.profView = "guild"; w:Refresh()')
    P.tick()
    return P.save("2_guild_compact", out)

@shot
def monument_compact(P, out):
    P.window("TAB_PROFESSIONS")
    P.lua('local w = TapCatForever.window; w:SetCompact(true); w.profSel = TapCatForever:MainProf(); w.profView = "renown"; w:Refresh()')
    P.tick()
    # (opened over the Renown view: over the Veins the page's last hint line peeks out under the
    # panel's bottom edge, as it does in the game)
    P.lua('local w = TapCatForever.window; local f = w.profMonument; if f and not f:IsShown() then f:Show() end; w:Refresh()')
    P.tick()
    return P.save("4_monument_compact", out)


if __name__ == "__main__":
    a = sys.argv[1:]
    repo = a[0] if len(a) > 0 else os.path.normpath(os.path.join(HERE, "..", ".."))
    save = a[1] if len(a) > 1 else os.path.join(HERE, "saves", "warrior_100d.lua")
    out = a[2] if len(a) > 2 else os.path.normpath(os.path.join(HERE, "..", "renders"))
    want = a[3:] or list(SHOTS)
    os.makedirs(out, exist_ok=True)
    for name in want:
        P = Promo(repo, save)
        SHOTS[name](P, out)

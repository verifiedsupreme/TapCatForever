# 2.0: the Raids view of the Adventure tab (UI_Raids.lua; UI.lua's switch row: Fight, Raids, Abilities, Expeditions).
# Checked here:
#   - the data: 12 expansions (Classic and The Burning Crusade open, Wrath "Comes in 2.1", the rest "Comes later");
#     Classic's 6 Adventure raids (not Zul'Gurub) and the Burning Crusade's 8 (45 bosses, Karazhan and Black Temple
#     in two wings each, Tier 4 to 6.5 and their item levels); the short names
#   - a fresh level 60 cat: every raid "Opens after" the zone before it, The Burning Crusade "Opens after Naxxramas"
#   - a cat in The Eye with three bosses down: rows done / here / locked, "Your cat is here. Next: Kael'thas",
#     "Opens after The Eye", the next raid to open, Raids cleared 4/8 and 6/6, bars, the weekly loot left
#   - weekly rolls: a boss's roll counts down the loot left; a roll that gives a piece names it (the real kill path,
#     TCF:RaidWeeklyRoll, records it in cd.raidWeek.got); the next roll's chance after misses; the reset line
#   - a raid: Karazhan lists one wing at a time (the wing of the next boss, then the other), 7 pieces of loot a
#     boss in short lists, smart loot first and pieces the cat has ticked; a locked raid can't be fought
#   - Fight here and a boss row send the cat there and show the fight; /tcf raids and TCF:OpenRaids("bt")
#   - the raid sets: every Burning Crusade raid's page shows its set (pieces, count, earned after the cat's first
#     clear), a Classic raid none
#   - layout: the Raids button second on the row, its page under it; every row, button and list inside the 560 x 475
#     page for every raid; every text inside its box (estimated widths); compact shows the same page
#   - player text: no exclamation marks, no em dashes; an old save (no cd.raidWeek.got) works
import os, sys, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
_spec = importlib.util.spec_from_file_location("test_winpane", os.path.join(HERE, "test_winpane.py"))
_pane = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_pane)
# frames also remember SetEnabled, and font strings their width (the mock forgets both)
RECORDER = _pane.RECORDER + r'''
  local _sample = _realCreateFrame("Frame")
  local _cfs = _sample.CreateFontString
  local _recCreate = CreateFrame
  CreateFrame = function(...)
    local f = _recCreate(...)
    f.SetEnabled = function(s, v) s._en = v and true or false end
    f.Enable = function(s) s._en = true end
    f.Disable = function(s) s._en = false end
    f.IsEnabled = function(s) return s._en ~= false end
    f.CreateFontString = function(s, ...)
      local fs = _cfs(s, ...)
      fs.SetWidth = function(x, w) x._w = w end
      return fs
    end
    return f
  end
'''
from test_abil_adventure import est_width

LUA = r'''
local T = TapCatForever
local U = T.UI
local bad = {}
local function ck(c, m) if not c then bad[#bad + 1] = m end end
local function plain(t) return type(t) == "string" and not t:find("!", 1, true) and not t:find("\226\128\148", 1, true) end
_texts = {}   -- { text, box width, small font } for the width check in Python
local function fit(t, w, small) _texts[#_texts + 1] = { tostring(t or ""), w, small and true or false } end
T.Print = function() end
T:SetClass("PALADIN")
local cd = T:CD(); cd.level = 60
local function idx(k) for i, t in ipairs(T.TIERS) do if t.key == k then return i end end end
local function progress(upto, n, stage)
  local adv = T:CD().adv
  local u = idx(upto)
  adv.cleared = {}
  for ti = 1, u - 1 do for s = 2, #T.TIERS[ti].bosses * 2, 2 do adv.cleared[ti * 100 + s] = true end end
  for b = 1, n do adv.cleared[u * 100 + b * 2] = true end
  adv.best = n > 0 and (u * 100 + n * 2) or ((u - 1) * 100 + #T.TIERS[u - 1].bosses * 2)
  adv.tier, adv.stage = u, stage or (n * 2 + 1)
  adv.active = false
  T.advRun = nil
end

---------------------------------------------------------------- the data
ck(#T.RAID_EXPANSIONS == 12, "12 expansions")
local classic, tbc = U.RaidsOf("classic"), U.RaidsOf("tbc")
local keys = {}
for _, r in ipairs(classic) do keys[#keys + 1] = r.key end
ck(table.concat(keys, ",") == "mc,ony,aq20,bwl,aq40,naxx", "Classic's Adventure raids: " .. table.concat(keys, ","))
keys = {}
local nb = 0
for _, r in ipairs(tbc) do keys[#keys + 1] = r.key; nb = nb + #r.bosses end
ck(table.concat(keys, ",") == "kara,gruul,mag,ssc,tk,hyjal,bt,swp", "the Burning Crusade's raids: " .. table.concat(keys, ","))
ck(nb == 45, "45 bosses: " .. nb)
ck(#tbc[1].bosses == 12 and #tbc[1].wings == 2 and tbc[1].wings[1] == "Lower Halls" and tbc[1].wings[2] == "Upper Tower", "Karazhan: 12 bosses in two wings")
ck(#tbc[7].bosses == 9 and tbc[7].wings[2] == "Summit", "Black Temple: 9 bosses, the Summit")
ck(tbc[1].tierLabel == "Tier 4" and tbc[1].ilvl == 100 and tbc[8].tierLabel == "Tier 6.5" and tbc[8].ilvl == 124 and tbc[8].diff == 88, "tiers and item levels")
ck(U.RaidsOf("wotlk")[1] == nil, "no Wrath raids yet")
ck(U.RaidBossShort("Kael'thas Sunstrider") == "Kael'thas" and U.RaidBossShort("High Astromancer Solarian") == "Solarian"
  and U.RaidBossShort("Hydross the Unstable") == "Hydross" and U.RaidBossShort("Shade of Aran") == "Shade of Aran"
  and U.RaidBossShort("Grand Widow Faerlina") == "Faerlina" and U.RaidBossShort("The Illidari Council") == "Illidari Council", "short boss names")
ck(U.RaidWeekLeftText(2 * 86400 + 7 * 3600 + 50) == "2 days 7 hours" and U.RaidWeekLeftText(86400) == "1 day"
  and U.RaidWeekLeftText(5 * 3600 + 60) == "5 hours 1 minute" and U.RaidWeekLeftText(40 * 60) == "40 minutes"
  and U.RaidWeekLeftText(10) == "less than a minute", "the week's time left in words")
local left = U.RaidWeekLeft()
ck(left > 0 and left <= 7 * 86400, "the week ends within a week: " .. left)

---------------------------------------------------------------- a fresh level 60 cat
progress("strat", 2)
local o = U.RaidsOverview("PALADIN", "classic")
ck(o.title == "Raids: Classic" and o.exp == "classic", "the Classic overview")
for _, row in ipairs(o.rows) do ck(row.kind == "lock", "locked: " .. row.name) end
ck(o.rows[1].status == "Opens after Stratholme" and o.rows[2].status == "Opens after Molten Core" and o.rows[6].status == "Opens after Temple of Ahn'Qiraj",
  "each raid opens after the zone before it: " .. o.rows[1].status .. " / " .. o.rows[6].status)
ck(o.sub:find("Next to open: Molten Core, after Stratholme.", 1, true), "the next raid to open: " .. o.sub)
ck(o.expansions[1].line == "Opens after Stratholme" and o.expansions[2].line == "Opens after Naxxramas" and o.expansions[2].enabled,
  "the expansion lines: " .. o.expansions[1].line .. " / " .. o.expansions[2].line)
ck(o.expansions[3].line == "Comes in 2.1" and not o.expansions[3].enabled and o.expansions[12].line == "Comes later", "later expansions say when")
ck(o.foot:find("^Weekly loot: every boss's first kill each week rolls for a piece of gear. New week in ") and o.foot:sub(-1) == ".", "the reset line: " .. o.foot)

---------------------------------------------------------------- a cat in The Eye
progress("tk", 3)
local TK = idx("tk")
local rw = T:RaidWeek()
rw.rolled, rw.got, rw.misses = {}, {}, 0
o = U.RaidsOverview("PALADIN", "tbc")
ck(o.title == "Raids: The Burning Crusade", "the Burning Crusade overview")
local byKey = {}
for _, row in ipairs(o.rows) do byKey[row.key] = row end
ck(byKey.kara.kind == "done" and byKey.kara.status == "Cleared. Weekly loot: 12 of 12 left" and byKey.kara.bar == 12, "Karazhan cleared: " .. byKey.kara.status)
ck(byKey.tk.kind == "here" and byKey.tk.status == "Your cat is here. Next: Kael'thas" and byKey.tk.bar == 3 and byKey.tk.name == "The Eye", "The Eye: " .. byKey.tk.status)
ck(byKey.hyjal.kind == "lock" and byKey.hyjal.status == "Opens after The Eye", "Hyjal: " .. byKey.hyjal.status)
ck(byKey.bt.status == "Opens after Mount Hyjal" and byKey.swp.status == "Opens after Black Temple", "Black Temple and Sunwell: " .. byKey.bt.status)
ck(byKey.kara.meta == "Tier 4, item level 100" and byKey.kara.barLabel == "12 / 12 bosses" and byKey.mag.barLabel == "1 / 1 boss" and byKey.tk.barLabel == "3 / 4 bosses",
  "the meta line and the bar: " .. byKey.kara.meta .. " / " .. byKey.mag.barLabel)
local oc = U.RaidsOverview("PALADIN", "classic")
ck(oc.rows[2].meta == "Tier 2, enemies level 67" and oc.rows[3].meta == "Tier 2.5, item level 72", "Classic's meta lines: " .. oc.rows[2].meta .. " / " .. oc.rows[3].meta)
-- Onyxia has no gear: no weekly loot to promise, and her kill isn't counted as a roll
ck(oc.rows[2].key == "ony" and oc.rows[2].status == "Cleared. No weekly loot for your cat here", "Onyxia: " .. oc.rows[2].status)
local ok_ = T:RaidWeeklyRoll(T.TierByKey and select(2, T.TierByKey("ony")) or 0, { boss = 1, name = "Onyxia" })
ck(not ok_ and not T:RaidWeeklyRolled(select(2, T.TierByKey("ony")), 1), "Onyxia's kill isn't marked rolled")
local od = U.RaidDetail("PALADIN", "ony")
ck(od.week == "No weekly loot here: nothing for your cat" and od.rows[1].mark == "empty", "Onyxia's page: " .. tostring(od.week))
ck(o.sub == string.format("Your cat: item level %d. Next to open: Battle for Mount Hyjal, after The Eye.", T:CombatStats().ilvl), "the sub line: " .. o.sub)
ck(o.expansions[1].line == "Raids cleared 6/6" and o.expansions[2].line == "Raids cleared 4/8" and o.expansions[2].picked, "raids cleared")
-- weekly loot: a roll counts down
local K1 = idx("kara1")
rw.rolled[K1 * 100 + 2] = true
o = U.RaidsOverview("PALADIN", "tbc")
ck(o.rows[1].status == "Cleared. Weekly loot: 11 of 12 left", "a roll counts down: " .. o.rows[1].status)
-- a partly done raid the cat isn't in
progress("kara2", 5)
local adv = T:CD().adv
adv.tier, adv.stage = K1, 1
o = U.RaidsOverview("PALADIN", "tbc")
ck(o.rows[1].kind == "here" and o.rows[1].status == "Your cat is here. Next: Malchezaar", "back in Karazhan, the last boss not beaten: " .. o.rows[1].status)
progress("tk", 3)
rw = T:RaidWeek()

---------------------------------------------------------------- the real kill path records the piece
rw.misses = 5   -- 100%
local m = { boss = 1, name = "Al'ar", final = false }
local before = T:RaidWeeklyRoll(TK, m)
ck(before and rw.got[TK * 100 + 2] == before.id and rw.rolled[TK * 100 + 2], "a weekly roll's piece is kept for the view")
-- (a piece made for another class leaves the misses in a row as they were: Raids.lua)
ck(rw.misses == ((T:GearSuits(before, "PALADIN") and 0) or 5), "the misses after the roll: " .. rw.misses)
rw.misses = 0
local d = U.RaidDetail("PALADIN", "tk")
ck(d.rows[1].mark == "rolled" and d.rows[1].status == "Rolled this week: " .. before.name and d.rows[1].color == "epic", "the rolled boss names its piece: " .. d.rows[1].status)
ck(d.rows[2].mark == "ready" and d.rows[2].status == "Beaten. Loot roll ready this week", "a beaten boss with its roll waiting")
ck(d.rows[4].mark == "next" and d.rows[4].status == "Your cat is on its way", "the next boss")
ck(d.week == "This week: 3 of 4 bosses still have a loot roll" and d.bar == 1 and d.barMax == 4, "the week line: " .. d.week)
ck(d.luck == "Each roll is 25%, and 15% more after each roll with no piece.", "the luck line with no misses: " .. d.luck)
rw.misses = 2
d = U.RaidDetail("PALADIN", "tk")
ck(d.luck == "Next roll: 55%, up from 25% after 2 rolls with no piece.", "the luck line after misses: " .. d.luck)
ck(d.first == "First kill of Kael'thas: a piece of gear and a Raider's Hoard.", "the first-kill line: " .. d.first)
ck(d.sub == string.format("Tier 5, item level 108, 4 bosses, enemies level 83. Your cat: item level %d.", T:CombatStats().ilvl), "the sub line: " .. d.sub)
ck(d.fightable and d.goTier == TK and d.goStage == 7, "Fight here goes to Kael'thas's stage")
ck(d.iconCount == 7 and #d.rows[4].icons > 0 and #d.rows[4].icons <= 7, "short lists show up to 7 pieces")
for _, row in ipairs(d.rows) do
  for _, e in ipairs(row.icons) do
    ck(T:GearUsable(e.item, "PALADIN"), "a piece the class can use: " .. e.item.name)
    ck(e.owned == (T:GearOwned(e.item.id, "PALADIN") and true or false), "ticked only when owned: " .. e.item.name)
  end
end
-- (the raid sets are merged: every Burning Crusade raid has one, CosmeticSets.lua)
ck(d.set and d.set.name == "Sun King's Phoenix" and d.set.total == 5 and not d.set.earned, "The Eye's set: " .. tostring(d.set and d.set.name))
-- a token piece shows as the class's set piece
local tokFound = false
for _, row in ipairs(U.RaidDetail("PALADIN", "kara").rows) do for _, e in ipairs(row.icons) do if e.token then tokFound = e.item.setPiece ~= nil end end end
ck(tokFound, "a tier token shows as the class's set piece")
-- a cleared raid's first line
d = U.RaidDetail("PALADIN", "ssc")
ck(d.first == "Cleared. Raider's Hoards come after 8 to 10 hours of raid fighting.", "cleared: " .. d.first)
d = U.RaidDetail("PALADIN", "mc")
ck(d.first == "Cleared. Raider's Hoards come after 3 to 4 hours of raid fighting.", "a Classic raid's Hoard clock: " .. d.first)
-- Karazhan: one wing at a time
d = U.RaidDetail("PALADIN", "kara")
ck(d.wingTabs and #d.wingTabs == 2 and d.wingTabs[1].total == 6 and d.wingTabs[1].beaten == 6 and #d.shown == 6 and d.wing == 1, "Karazhan's wings, the first shown")
local d2 = U.RaidDetail("PALADIN", "kara", 2)
ck(d2.wing == 2 and d2.shown[1].boss.name == "Shade of Aran" and #d2.shown == 6, "the Upper Tower")
d = U.RaidDetail("PALADIN", "bt")
ck(not d.wingTabs and #d.shown == 9 and d.iconCount == 5 and not d.fightable and d.rows[1].mark == "lock" and d.rows[6].wingStart, "Black Temple: locked, both wings in one list")
ck(d.week == "Opens after Mount Hyjal" and d.luck:find("^Its gear is item level 116"), "a locked raid's lines: " .. d.week .. " / " .. d.luck)
ck(d.fightTip == "Opens after Mount Hyjal.", "its Fight here tip")
local function allText(x)
  local out = {}
  for k, v in pairs(x) do if type(v) == "string" then out[#out + 1] = v end end
  return out
end
for _, e in ipairs(T.RAID_EXPANSIONS) do
  for _, r in ipairs(U.RaidsOf(e.key)) do
    for w = 1, 2 do
      local dd = U.RaidDetail("PALADIN", r.key, w)
      for _, t in ipairs(allText(dd)) do ck(plain(t), "plain: " .. t) end
      for _, row in ipairs(dd.rows) do ck(plain(row.status), "plain: " .. row.status) end
      ck(#dd.shown <= U.RAID_ROWS_MAX, r.key .. ": at most 9 rows shown: " .. #dd.shown)
    end
  end
end

---------------------------------------------------------------- the page
T:CreateWindow()
local win = T.window
win:Show()
local P = win.parts
ck(win.TAB_RAIDS == 13 and win.tabNames[13] == "Raids" and win.foldedTabs[13] == win.TAB_ADVENTURE, "tab 13, folded into Adventure")
ck(win.adventureViews[2] == win.TAB_RAIDS and win.viewButtons[win.TAB_RAIDS]:GetText() == "Raids", "Raids second on the switch row")
local rp = _pt(win.viewButtons[win.TAB_RAIDS], "TOPLEFT")
local w4 = (532 - 3 * 6) / 4
ck(rp and math.abs(rp[4] - (w4 + 6)) < 1e-6 and math.abs(win.viewButtons[win.TAB_RAIDS]._w - w4) < 1e-6, "four even buttons")
win.viewButtons[win.TAB_RAIDS].scripts.OnClick(win.viewButtons[win.TAB_RAIDS])
ck(win.tab == win.TAB_ADVENTURE and win.subTab == win.TAB_RAIDS and P.pages[13]:IsShown() and win.viewBar:IsShown(), "the Raids view under the row")
local pp = _pt(P.pages[13], "TOPLEFT")
ck(pp and pp[5] == -win.viewTop, "its page under the row")
local page = U.raidsPage
local V = page.raids
win:Refresh()
ck(V.exp == "tbc" and V.overview:IsShown() and not V.detail:IsShown(), "it opens on the cat's expansion")
local H, W = 494 - win.viewTop, 560
local ov = V.overview
for i, b in ipairs(ov.expButtons) do
  local p = _pt(b, "TOP")
  ck(p and -p[5] + b._h <= 396 - 4, "expansion button " .. i .. " inside its column")
  fit(b.name:GetText(), 122, true); fit(b.line:GetText(), 122, true)
end
for i, r in ipairs(ov.rows) do
  local p = _pt(r, "TOPLEFT")
  ck(p and p[4] + r._w <= W - 4 and -p[5] + r._h <= H - 24, "raid row " .. i .. " inside the page, above the reset line")
  if r.info then
    fit(r.status:GetText(), r.status._w or 184, true)
    fit(r.meta:GetText(), 392 - 90 - 10 - 100, true)
    fit(r.barText:GetText(), 100 - 4, true)
    fit(r.info.name, r.name._w, false)
  end
end
fit(ov.sub:GetText(), 528, true); fit(ov.foot:GetText(), 540, true); fit(ov.title:GetText(), 528, false)
-- a raid row opens the raid
ov.rows[5].scripts.OnClick(ov.rows[5])
ck(V.raid == "tk" and V.detail:IsShown() and not ov:IsShown(), "a row opens its raid")
local dt = V.detail
ck(dt.title:GetText() == "Tempest Keep: The Eye" and dt.fight:IsEnabled(), "The Eye's page")
-- every raid's page fits
for _, e in ipairs(T.RAID_EXPANSIONS) do
  for _, r in ipairs(U.RaidsOf(e.key)) do
    for w = 1, 2 do
      V.raid, V.wing = r.key, w
      V.refresh(true)
      local lp = _pt(dt.list, "TOP")
      local scene = _pt(dt.scene, "TOP")
      ck(scene and -scene[5] + dt.scene._h + 2 + dt.list._h <= H, r.key .. ": the list inside the page: " .. tostring(-scene[5] + dt.scene._h + 2 + dt.list._h))
      for i, row in ipairs(dt.rows) do
        if row:IsShown() then
          local p = _pt(row, "TOPLEFT")
          ck(p and -p[5] + row._h <= dt.list._h - 4, r.key .. ": boss row " .. i .. " inside the list")
          fit(row.name:GetText(), row.name._w, false); fit(row.status:GetText(), row.status._w, true)
          local shown = 0
          for _, f in ipairs(row.icons) do if f:IsShown() then shown = shown + 1 end end
          ck(shown == #row.row.icons, r.key .. ": its loot pieces show")
        end
      end
      for _, b in ipairs(dt.wingBtns) do if b:IsShown() then fit(b:GetText(), 170 - 10, false) end end
      fit(dt.sub:GetText(), 528, true); fit(dt.title:GetText(), 544 - 230, false)
      fit(dt.scene.week:GetText(), dt.setBox:IsShown() and 316 or 516, false)
      fit(dt.scene.luck:GetText(), dt.scene.luck._w or 516, true); fit(dt.scene.first:GetText(), dt.scene.first._w or 516, true)
    end
  end
end
-- Karazhan's wing buttons
V.raid, V.wing = "kara", nil
V.refresh(true)
ck(dt.wingBtns[1]:IsShown() and dt.wingBtns[2]:IsShown() and not dt.wingBtns[3]:IsShown() and dt.wingBtns[1]:GetText() == "Lower Halls  6/6", "Karazhan's wing buttons: " .. tostring(dt.wingBtns[1]:GetText()))
dt.wingBtns[2].scripts.OnClick(dt.wingBtns[2])
ck(V.wing == 2 and dt.rows[1].name:GetText() == "Shade of Aran", "the Upper Tower button")
-- back
dt.back.scripts.OnClick(dt.back)
ck(V.raid == nil and ov:IsShown(), "Back to raids")
-- the Classic button
ov.expButtons[1].scripts.OnClick(ov.expButtons[1])
ck(V.exp == "classic" and ov.title:GetText() == "Raids: Classic" and ov.rows[6]:IsShown() and not ov.rows[7]:IsShown(), "Classic's six raids")
ck(ov.expButtons[3].exp == nil and not ov.expButtons[3]:IsEnabled(), "Wrath can't be picked yet")

---------------------------------------------------------------- Fight here and a boss row
V.raid, V.wing = "tk", nil
V.refresh(true)
dt.fight.scripts.OnClick(dt.fight)
adv = T:CD().adv
ck(adv.tier == TK and adv.stage == 7 and adv.active and win.subTab == nil and P.pages[win.TAB_ADVENTURE]:IsShown(), "Fight here: Kael'thas's stage, fighting, the fight shown")
win:SelectTab(win.TAB_RAIDS)
V.raid = "kara"; V.wing = 2
V.refresh(true)
local r3 = dt.rows[3]
r3.scripts.OnClick(r3)
ck(adv.tier == idx("kara2") and adv.stage == 6, "a boss row: Netherspite's stage (" .. tostring(adv.tier) .. ", " .. tostring(adv.stage) .. ")")
win:SelectTab(win.TAB_RAIDS)
V.raid = "bt"; V.wing = nil
V.refresh(true)
ck(not dt.fight:IsEnabled(), "a locked raid can't be fought")
ck(not T:RaidsGoFight(idx("bt1"), 1) and adv.tier == idx("kara2"), "nor sent to")

---------------------------------------------------------------- tooltips
local function tip(b)
  local lines = {}
  local add = GameTooltip.AddLine
  GameTooltip.AddLine = function(_, t) lines[#lines + 1] = t end
  b.scripts.OnEnter(b)
  GameTooltip.AddLine = add
  return lines
end
local tl = tip(win.viewButtons[win.TAB_RAIDS])
ck(tl[1] == "Raids" and tl[3] and tl[3]:find("^This week: %d+ boss") and plain(table.concat(tl, " ")), "the Raids button's tooltip: " .. table.concat(tl, " / "))
V.raid = "tk"; V.wing = nil; V.refresh(true)
tl = tip(dt.rows[4])
ck(tl[1] == "Kael'thas Sunstrider" and table.concat(tl, " "):find("a piece of gear and a Raider's Hoard", 1, true)
  and table.concat(tl, " "):find("Click to send your cat to fight here.", 1, true), "a boss row's tooltip: " .. table.concat(tl, " / "))
tl = tip(dt.rows[2])
ck(table.concat(tl, " "):find("First kill: done.", 1, true), "a beaten boss's first-kill line: " .. table.concat(tl, " / "))
local ic = dt.rows[4].icons[1]
if ic:IsShown() then
  tl = tip(ic)
  ck(table.concat(tl, " "):find("weekly loot roll can give it", 1, true) or table.concat(tl, " "):find("Your cat has this", 1, true), "a loot piece's tooltip")
end
V.raid = "bt"; V.refresh(true)
tl = tip(dt.rows[1])
ck(table.concat(tl, " "):find("a 20% chance of a Raider's Hoard, or else 5 Prize Tickets", 1, true) and not table.concat(tl, " "):find("Click", 1, true),
  "a locked boss: its first-kill line, no click: " .. table.concat(tl, " / "))
for _, x in ipairs({ dt.fight, dt.back, ov.rows[1], ov.expButtons[1], ov.expButtons[3] }) do
  local l = tip(x)
  ck(#l >= 1 and plain(table.concat(l, " ")), "a tooltip: " .. table.concat(l, " / "))
end

---------------------------------------------------------------- the raid set hook
-- every Burning Crusade raid shows its set (the raid sets, CosmeticSets.lua TCF:RaidSetFor)
for _, r in ipairs(U.RaidsOf("tbc")) do
  local dd = U.RaidDetail("PALADIN", r.key)
  ck(dd.set and dd.set.def.advRaid == r.key and dd.set.total >= 5, "a set for " .. r.key)
end
d = U.RaidDetail("PALADIN", "tk")
ck(d.set and d.set.name == "Sun King's Phoenix" and d.set.total == 5, "the set from TCF:RaidSetFor")
V.raid = "tk"; V.refresh(true)
ck(dt.setBox:IsShown() and dt.setBox.cells[5]:IsShown() and not dt.setBox.cells[6]:IsShown() and dt.setBox.name:GetText():find("Sun King's Phoenix", 1, true), "the set box")
fit(dt.setBox.name:GetText(), 144, true)
fit(dt.scene.luck:GetText(), 310, true); fit(dt.scene.first:GetText(), 310, true)
-- the cat's first clear of the raid gives it the set: the box counts the pieces and says this cat has earned it
T:GrantRaidSet("tk", { quiet = true })
if T.dungeonRewardWin then T.dungeonRewardWin:Hide() end
d = U.RaidDetail("PALADIN", "tk")
ck(d.set.have == 5 and d.set.earned, "after the grant: 5 of 5, earned")
V.refresh(true)
ck(dt.setBox.name:GetText():find("5/5", 1, true), "the box counts them: " .. dt.setBox.name:GetText())
local stl = tip(dt.setBox)
ck(table.concat(stl, " "):find("This cat has earned it.", 1, true), "the set box tooltip: " .. table.concat(stl, " / "))
V.raid = "naxx"; V.refresh(true)
ck(not dt.setBox:IsShown(), "no box for a raid without one (Naxxramas)")

---------------------------------------------------------------- ways in, compact
win:SelectTab(win.TAB_GEAR)
SlashCmdList.TAPCATFOREVER("raids")
ck(win.tab == win.TAB_ADVENTURE and win.subTab == win.TAB_RAIDS, "/tcf raids (" .. tostring(win.tab) .. ", " .. tostring(win.subTab) .. ")")
win:SelectTab(win.TAB_GEAR)
T:OpenRaids("bt")
ck(win.subTab == win.TAB_RAIDS and V.raid == "bt" and V.exp == "tbc" and dt:IsShown() and dt.title:GetText() == "Black Temple", "TCF:OpenRaids(\"bt\")")
ck(T.SLASH_HELP:find("raids | abilities | expeditions", 1, true), "the help line names it")
win:SetCompact(true)
win:SelectTab(win.TAB_RAIDS)
if win.RefreshMenuButton then win:RefreshMenuButton() end
ck(P.pages[13]:IsShown() and win.compactMenuButton.text:GetText() == "Adventure: Raids", "compact: the menu says Adventure: Raids (" .. tostring(win.compactMenuButton.text:GetText()) .. ")")
win:SetCompact(false)
-- a class switch starts on its own expansion
T:SetClass("MAGE"); T:CD().level = 60
win:Refresh()
ck(V.exp == "classic" and V.raid == nil, "another class starts on Classic: " .. tostring(V.exp))
T:SetClass("PALADIN")
-- an old save: no got table
T:CD().raidWeek = { week = T:RaidWeek().week, rolled = { [TK * 100 + 2] = true }, misses = 1 }
d = U.RaidDetail("PALADIN", "tk")
ck(d.rows[1].status == "Rolled this week: no piece" and type(T:CD().raidWeek.got) == "table", "an old weekly save")
if #bad > 0 then return table.concat(bad, " || ") end
'''


def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    lua.execute(RECORDER)
    r = lua.execute(LUA)
    if r:
        raise AssertionError("raids view: " + r)
    texts = lua.eval("_texts")
    over = []
    for i in range(1, len(texts) + 1):
        t, w, small = texts[i][1], texts[i][2], texts[i][3]
        est = est_width(t) * (0.8 if small else 1.0)
        if w and est > w:
            over.append("%r (about %.0f in %s)" % (t, est, w))
    assert not over, "raids view: text wider than its box: " + " || ".join(sorted(set(over))[:12])
    print("raids view section (12 expansions, 14 raids, a fresh cat, a cat in The Eye, weekly rolls and the piece named, "
          "Karazhan's wings, a locked raid, Fight here and boss rows, tooltips, the set hook, every raid's page fits, %d texts fit, "
          "/tcf raids, compact, a class switch, an old save): all checks passed" % len(texts))

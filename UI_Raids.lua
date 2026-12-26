-- TapCatForever: the Raids view (2.0), a view of the Adventure tab next to the fight (the switch row: Fight,
-- Raids, Abilities, Expeditions; UI.lua numbers it win.TAB_RAIDS, tab 13). TCF:OpenRaids() and /tcf raids open it.
--
--  * The overview: the expansions down the left (Classic and The Burning Crusade open, the later ones say when
--    they come), and the raids of the one picked, in order. Each raid row: its background, tier, item level (a
--    guide only: a tier opens when the tier before it is cleared, Raids.lua), boss count, what the cat has done
--    there (bosses beaten as a bar), "Your cat is here. Next: <boss>", "Opens after <raid>", and how many of its
--    bosses still have this week's loot roll. The line at the bottom says when the week starts over.
--  * A raid (click its row): the bosses of every wing in order, each with what it did this week (its weekly
--    roll and the piece it gave), a few pieces of its loot for this cat's class (smart loot, tokens shown as the
--    class's set piece; ones the cat has are ticked), this week's rolls and the chance of the next one, the
--    first-kill rule, and the raid's cosmetic set (TCF:RaidSetFor, from the raid sets; the box stays hidden
--    while there is none). Fight here sends the cat to the raid's next boss; a boss row sends it to that boss.
--
-- What the view shows comes from TCF.UI.RaidsOverview and TCF.UI.RaidDetail (plain tables, for the tests).
-- The compact window scales this same 560 x 475 page, so it all fits the full layout.
local ADDON, TCF = ...
local floor, min, max = math.floor, math.min, math.max

-- the expansions, in order: drop is the version an expansion's raids come in ("Comes in 2.1"); none: later
TCF.RAID_EXPANSIONS = {
  { key = "classic", name = "Classic" },
  { key = "tbc", name = "The Burning Crusade", ladder = "The Burning Crusade" },
  { key = "wotlk", name = "Wrath of the Lich King", drop = "2.1" },
  { key = "cata", name = "Cataclysm" },
  { key = "mop", name = "Mists of Pandaria" },
  { key = "wod", name = "Warlords of Draenor" },
  { key = "legion", name = "Legion" },
  { key = "bfa", name = "Battle for Azeroth" },
  { key = "sl", name = "Shadowlands" },
  { key = "df", name = "Dragonflight" },
  { key = "tww", name = "The War Within" },
  { key = "midnight", name = "Midnight" },
}
-- Classic's raids by their tier key: the tier players know them by (both Ahn'Qiraj raids came with Tier 2.5)
local CLASSIC_TIER = { mc = "Tier 1", ony = "Tier 2", bwl = "Tier 2", aq20 = "Tier 2.5", aq40 = "Tier 2.5", naxx = "Tier 3" }
-- a shorter name for a row and a "Next:" line, where the full one runs long
local SHORT = { tk = "The Eye", hyjal = "Battle for Mount Hyjal" }
-- the name an "Opens after" line uses, where even the short one runs long
local GATE = { hyjal = "Mount Hyjal" }

-- a boss's short name for a "Next:" line: "Kael'thas", "Solarian", "Hydross" (names of 14 letters or fewer stay)
local TITLES = { High = true, Lady = true, Lord = true, Prince = true, Princess = true, King = true, Mother = true, Rage = true,
                 ["Fathom-Lord"] = true, Emperor = true, Warlord = true, Battleguard = true, General = true, Baron = true,
                 Grand = true, Instructor = true }
function TCF.UI.RaidBossShort(name)
  name = tostring(name or "")
  if #name <= 14 then return name end
  local before = name:match("^(.-) the ")
  if before and before ~= "" then return before end
  if name:match("^The ") then return name:sub(5) end
  local words = {}
  for w in name:gmatch("%S+") do words[#words + 1] = w end
  if #words < 2 then return name end
  if words[2] == "of" then return words[1] end
  if TITLES[words[1]] then return words[#words] end
  return words[1]
end

local function commas(n) return TCF.Commas(floor(tonumber(n) or 0)) end
local function plural(n, one, many) return n == 1 and one or many end

-- "2 days 7 hours", "5 hours 12 minutes", "40 minutes"
function TCF.UI.RaidWeekLeftText(s)
  s = max(0, floor(tonumber(s) or 0))
  local d, h, m = floor(s / 86400), floor(s % 86400 / 3600), floor(s % 3600 / 60)
  if d > 0 then
    return h > 0 and string.format("%d %s %d %s", d, plural(d, "day", "days"), h, plural(h, "hour", "hours"))
      or string.format("%d %s", d, plural(d, "day", "days"))
  end
  if h > 0 then return string.format("%d %s %d %s", h, plural(h, "hour", "hours"), m, plural(m, "minute", "minutes")) end
  return m > 0 and string.format("%d %s", m, plural(m, "minute", "minutes")) or "less than a minute"
end

-- seconds until the realm week (TCF.QuestWeekKey) starts over
function TCF.UI.RaidWeekLeft()
  local wk = TCF.QuestWeekKey and TCF.QuestWeekKey() or 0
  local now = TCF.ProfNow and TCF.ProfNow() or time()
  return max(0, wk + (TCF.QUEST_WEEK or 7 * 86400) - now)
end

---------------------------------------------------------------- the raids
-- every raid of an expansion: { key, name, short, zones = { tier, ... }, bosses = { { tier, bi, name, wing } },
-- tierLabel, ilvl, diff, step, bg, wings = { wing names } } (made once: the data never changes in a session)
local raidCache = {}
local function tierIndex()
  local idx = {}
  for ti, t in ipairs(TCF.TIERS or {}) do idx[t.key] = ti end
  return idx
end
local function medianEpicLevel(ti)
  local ils = {}
  for _, list in pairs(TCF.BOSS_LOOT and TCF.BOSS_LOOT[ti] or {}) do
    for _, it in ipairs(list) do if it.q == 4 and it.ilvl then ils[#ils + 1] = it.ilvl end end
  end
  table.sort(ils)
  return ils[math.ceil(#ils / 2)]
end
local function addBosses(r)
  r.bosses = {}
  for w, ti in ipairs(r.zones) do
    local t = TCF.TIERS[ti]
    for bi, b in ipairs(t.bosses) do
      r.bosses[#r.bosses + 1] = { tier = ti, bi = bi, name = b[1], wing = w }
    end
  end
end
function TCF.UI.RaidsOf(expKey)
  if raidCache[expKey] then return raidCache[expKey] end
  local out = {}
  if expKey == "classic" then
    for ti, t in ipairs(TCF.TIERS or {}) do
      if t.raid and not t.step and not t.advHidden then
        local r = { key = t.key, name = t.name, zones = { ti }, tierLabel = CLASSIC_TIER[t.key], ilvl = medianEpicLevel(ti),
                    diff = t.diff, bg = t.bg or ("bg_" .. t.key), wings = { t.name } }
        addBosses(r)
        out[#out + 1] = r
      end
    end
  else
    local exp
    for _, e in ipairs(TCF.RAID_EXPANSIONS) do if e.key == expKey then exp = e end end
    local idx = tierIndex()
    for _, L in ipairs(exp and exp.ladder and TCF.RAID_LADDER or {}) do
      if L.exp == exp.ladder then
        for _, rk in ipairs(L.raids) do
          local R = TCF.RAIDS[rk]
          local r = { key = rk, name = R.name, short = SHORT[rk], zones = {}, tierLabel = L.name, ilvl = L.ilvl, diff = L.diff, step = L.step, wings = {} }
          for _, zk in ipairs(R.zones) do
            local ti = idx[zk]
            if ti then
              r.zones[#r.zones + 1] = ti
              local t = TCF.TIERS[ti]
              r.bg = r.bg or t.bg
              -- a wing's own name: what follows "Karazhan: " in the zone's name
              r.wings[#r.wings + 1] = (#R.zones > 1 and t.name:match("^.-:%s*(.+)$")) or t.name
            end
          end
          addBosses(r)
          out[#out + 1] = r
        end
      end
    end
  end
  raidCache[expKey] = out
  return out
end

-- the raid (from the lists above) a tier number belongs to, and its expansion key
function TCF.UI.RaidOfTier(ti)
  for _, e in ipairs(TCF.RAID_EXPANSIONS) do
    for _, r in ipairs(TCF.UI.RaidsOf(e.key)) do
      for _, z in ipairs(r.zones) do if z == ti then return r, e.key end end
    end
  end
end

-- the name a gate names: the raid a zone is in ("Tempest Keep: The Eye"), else the zone's own name
local function gateName(ti)
  local r = TCF.UI.RaidOfTier(ti)
  if r then return GATE[r.key] or r.short or r.name end
  local t = TCF.TIERS[ti]
  return t and t.name or "?"
end

---------------------------------------------------------------- a boss's state
-- has this cat beaten the boss (its first kill is taken, or the cat got past it)?
local function beaten(adv, ti, bi)
  local code = TCF.AdvStageCode(ti, bi * 2)
  return (adv.cleared and adv.cleared[code]) and true or (tonumber(adv.best) or 0) >= code
end
-- does the boss still have something for the class (the weekly roll skips a boss with nothing left)? A quick
-- check: the first eligible piece, or a token piece the class doesn't have, ends it.
local function hasLoot(self, ti, bi, class)
  for _, it in ipairs(TCF.BOSS_LOOT and TCF.BOSS_LOOT[ti] and TCF.BOSS_LOOT[ti][bi] or {}) do
    if self:RaidLootEligible(it, class) then return true end
  end
  for _, tid in ipairs(TCF.RAID_BOSS_TOKENS and TCF.RAID_BOSS_TOKENS[ti] and TCF.RAID_BOSS_TOKENS[ti][bi] or {}) do
    local tok = TCF.RAID_TOKENS[tid]
    local groups = tok and TCF.RAID_TOKEN_GROUPS[tok[3]]
    if groups and ("," .. groups .. ","):find("," .. class .. ",", 1, true) then
      local bySlot = TCF.RAID_TOKEN_PIECES[tok[5]] and TCF.RAID_TOKEN_PIECES[tok[5]][tok[2]]
      for _, id in ipairs(bySlot and bySlot[tok[3]] and bySlot[tok[3]][class] or {}) do
        local it = TCF.GEAR[id]
        if it and not self:GearOwned(id, class) and self:GearUsable(it, class) then return true end
      end
    end
  end
  return false
end

-- one boss: { name, tier, bi, wing, beaten, rolled, got (item), loot (anything left for the class), here, next }
local function bossState(self, b, adv, rw, class)
  local code = TCF.AdvStageCode(b.tier, b.bi * 2)
  local s = { name = b.name, tier = b.tier, bi = b.bi, wing = b.wing }
  s.beaten = beaten(adv, b.tier, b.bi)
  s.rolled = rw.rolled[code] and true or false
  s.got = rw.got and rw.got[code] and TCF.GEAR[rw.got[code]] or nil
  s.loot = hasLoot(self, b.tier, b.bi, class)
  s.here = adv.tier == b.tier and floor((tonumber(adv.stage) or 1) / 2 + 0.5) == b.bi
  return s
end

-- a raid's state for this cat: the raid record's fields and { open, done, here, beaten, total, left (weekly
-- rolls left: bosses not rolled this week with loot for the class), lootTotal (bosses with a weekly roll for the
-- class this week: rolled, or with loot left; Onyxia has no gear, so none), next (the first boss not beaten), gate
-- (the name of what opens it), bosses = { boss states } }
local function raidState(self, r, class)
  local cd = self:CD(class)
  local adv = cd.adv
  local rw = self:RaidWeek(class)
  local s = { raid = r, key = r.key, name = r.name, short = r.short or r.name, total = #r.bosses, beaten = 0, left = 0, lootTotal = 0, bosses = {} }
  for _, b in ipairs(r.bosses) do
    local bs = bossState(self, b, adv, rw, class)
    s.bosses[#s.bosses + 1] = bs
    if bs.beaten then s.beaten = s.beaten + 1 elseif not s.next then s.next = bs end
    if not bs.rolled and bs.loot then s.left = s.left + 1 end
    if bs.rolled or bs.loot then s.lootTotal = s.lootTotal + 1 end
  end
  s.done = s.beaten == s.total and s.total > 0
  local first = r.zones[1]
  s.open = first ~= nil and self:AdvCanGoTo(first, 1) and true or false
  if not s.open then
    local prev = first and TCF.AdvPrevTier(first)
    s.gate = prev and gateName(prev) or nil
  end
  for _, z in ipairs(r.zones) do if adv.tier == z then s.here = true end end
  -- the next boss is the one the cat stands at in this raid
  if s.here and s.next then s.next.next = true end
  return s
end
TCF.UI.RaidState = function(r, class) return raidState(TCF, r, class or TCF.db.class) end

-- the row's status line and its look: text, kind ("done", "here", "open", "lock")
local function rowStatus(s)
  if not s.open then return "Opens after " .. (s.gate or "the raid before it"), "lock" end
  local weekly = s.lootTotal > 0 and string.format("Weekly loot: %d of %d left", s.left, s.lootTotal) or "No weekly loot here"
  if s.done then return "Cleared. " .. weekly, s.here and "here" or "done" end
  local nextName = s.next and TCF.UI.RaidBossShort(s.next.name) or ""
  if s.here then return "Your cat is here. Next: " .. nextName, "here" end
  if s.beaten == 0 then return "Open. First boss: " .. nextName, "open" end
  if s.lootTotal == 0 then return string.format("Next: %s", nextName), "open" end
  return string.format("Next: %s. Weekly loot: %d left", nextName, s.left), "open"
end

-- The overview of an expansion for a class: { exp, title, sub, foot, expansions = { { key, name, line,
-- enabled, picked } }, rows = { { state, name, meta, status, kind, bar, barMax, barLabel, bg } } }
function TCF.UI.RaidsOverview(class, expKey)
  local self = TCF
  class = class or self.db.class
  local cs = self:CombatStats(class)
  local o = { expansions = {}, rows = {} }
  expKey = expKey or "classic"
  local pickedExp
  for _, e in ipairs(TCF.RAID_EXPANSIONS) do
    local raids = TCF.UI.RaidsOf(e.key)
    local x = { key = e.key, name = e.name, picked = e.key == expKey }
    if #raids > 0 then
      local done, anyOpen, firstGate = 0, false, nil
      for _, r in ipairs(raids) do
        local s = raidState(self, r, class)
        if s.done then done = done + 1 end
        if s.open then anyOpen = true elseif not firstGate then firstGate = s.gate end
      end
      x.enabled = true
      x.line = anyOpen and string.format("Raids cleared %d/%d", done, #raids) or ("Opens after " .. (firstGate or "?"))
      x.open = anyOpen
    else
      x.enabled = false
      x.line = e.drop and ("Comes in " .. e.drop) or "Comes later"
    end
    if x.picked then pickedExp = e end
    o.expansions[#o.expansions + 1] = x
  end
  pickedExp = pickedExp or TCF.RAID_EXPANSIONS[1]
  o.exp = pickedExp.key
  o.title = "Raids: " .. pickedExp.name
  local nextLock
  for _, r in ipairs(TCF.UI.RaidsOf(pickedExp.key)) do
    local s = raidState(self, r, class)
    local status, kind = rowStatus(s)
    -- the tier and item level at the top right; the boss count on the bar ("3 / 4 bosses")
    local meta = (r.tierLabel and (r.tierLabel .. ", ") or "") .. (r.ilvl and ("item level " .. r.ilvl) or ("enemies level " .. (r.diff or 60)))
    o.rows[#o.rows + 1] = { state = s, key = r.key, name = s.short, meta = meta, status = status, kind = kind,
                            barLabel = string.format("%d / %d %s", s.beaten, s.total, plural(s.total, "boss", "bosses")),
                            bar = s.beaten, barMax = max(1, s.total), bg = r.bg }
    if not s.open and not nextLock then nextLock = s end
  end
  local you = string.format("Your cat: item level %d.", cs.ilvl or 0)
  if nextLock then
    o.sub = string.format("%s Next to open: %s, after %s.", you, nextLock.short, nextLock.gate or "the raid before it")
  else
    o.sub = you .. " Every raid here is open."
  end
  o.foot = "Weekly loot: every boss's first kill each week rolls for a piece of gear. New week in "
    .. TCF.UI.RaidWeekLeftText(TCF.UI.RaidWeekLeft()) .. "."
  return o
end

-- the Raids button's tooltip line: weekly rolls left in the raids the cat can enter (nil: none open)
function TCF.UI.RaidsTipLine()
  local self = TCF
  if not (self.db and self.RaidWeek) then return nil end
  local left, open = 0, false
  for _, e in ipairs(TCF.RAID_EXPANSIONS) do
    for _, r in ipairs(TCF.UI.RaidsOf(e.key)) do
      local s = raidState(self, r, self.db.class)
      if s.open then open = true; left = left + s.left end
    end
  end
  if not open then return nil end
  return left > 0 and string.format("This week: %s %s still %s a loot roll.", commas(left), plural(left, "boss", "bosses"), plural(left, "has", "have"))
    or "This week's loot rolls are all used. More next week."
end

-- the pieces a boss row shows for the class, up to n: what its weekly roll can give (smart loot, tokens as the
-- class's set piece), then pieces the cat already has (ticked); { { item, owned, tokenName } }
local function bossIcons(self, ti, bi, class, n)
  local out, seen = {}, {}
  local loot = self:RaidBossLoot(ti, bi, class)
  table.sort(loot, function(a, b)
    if a[2] ~= b[2] then return a[2] > b[2] end
    if (a[1].ilvl or 0) ~= (b[1].ilvl or 0) then return (a[1].ilvl or 0) > (b[1].ilvl or 0) end
    return a[1].id < b[1].id
  end)
  for _, e in ipairs(loot) do
    if #out >= n then break end
    seen[e[1].id] = true
    local tok = e[3] and TCF.RAID_TOKENS[e[3]]
    out[#out + 1] = { item = e[1], owned = false, token = tok and tok[1] }
  end
  if #out < n then
    for _, it in ipairs(TCF.BOSS_LOOT and TCF.BOSS_LOOT[ti] and TCF.BOSS_LOOT[ti][bi] or {}) do
      if #out >= n then break end
      if not seen[it.id] and (it.q or 0) >= 3 and self:GearUsable(it, class) and self:GearOwned(it.id, class) then
        seen[it.id] = true
        out[#out + 1] = { item = it, owned = true }
      end
    end
  end
  return out
end

-- A raid for a class: { state, title, sub, week, bar, barMax, luck, first, fightable, fightTip, set,
-- rows = { { boss state, mark ("rolled", "ready", "empty", "next", "new", "lock"), status, color, icons, wingStart } },
-- wingTabs = { { wing, name, beaten, total } } for a raid of more than 9 bosses in wings (Karazhan): the view
-- lists one wing at a time (wing: the one picked, else the wing of the next boss), shown = the rows listed }
TCF.UI.RAID_ROWS_MAX = 9
function TCF.UI.RaidDetail(class, key, wing)
  local self = TCF
  class = class or self.db.class
  local r
  for _, e in ipairs(TCF.RAID_EXPANSIONS) do
    for _, x in ipairs(TCF.UI.RaidsOf(e.key)) do if x.key == key then r = x end end
  end
  if not r then return nil end
  local s = raidState(self, r, class)
  local cs = self:CombatStats(class)
  local d = { state = s, key = key, title = r.name, rows = {} }
  local wingText = #r.wings > 1 and string.format(" in %d wings", #r.wings) or ""
  d.sub = string.format("%s%s, %d %s%s, enemies level %d. Your cat: item level %d.",
    r.tierLabel and (r.tierLabel .. ", ") or "", r.ilvl and ("item level " .. r.ilvl) or "Classic raid",
    s.total, plural(s.total, "boss", "bosses"), wingText, r.diff or 60, cs.ilvl or 0)
  local rolled = 0
  for _, b in ipairs(s.bosses) do if b.rolled then rolled = rolled + 1 end end
  d.bar, d.barMax = rolled, max(1, s.total)
  local rw = self:RaidWeek(class)
  local chance = self:RaidWeeklyChance(class)
  local pct = TCF.AdvPct(chance)
  local base = TCF.AdvPct(TCF.RAID.WEEKLY_BASE)
  local last = s.bosses[#s.bosses]
  if not s.open then
    d.week = "Opens after " .. (s.gate or "the raid before it")
    d.luck = r.ilvl and string.format("Its gear is item level %d (your cat: %d).", r.ilvl, cs.ilvl or 0)
      or string.format("Clear %s to open it.", s.gate or "the raid before it")
  else
    d.week = s.lootTotal == 0 and "No weekly loot here: nothing for your cat"
      or s.left > 0 and string.format("This week: %d of %d %s still %s a loot roll", s.left, s.lootTotal, plural(s.lootTotal, "boss", "bosses"), plural(s.left, "has", "have"))
      or "This week: every loot roll here is used"
    if rw.misses > 0 then
      d.luck = string.format("Next roll: %s, up from %s after %s with no piece.", pct, base,
        rw.misses == 1 and "a roll" or (rw.misses .. " rolls"))
    else
      d.luck = string.format("Each roll is %s, and %s more after each roll with no piece.", base, TCF.AdvPct(TCF.RAID.WEEKLY_STEP))
    end
  end
  if last and not last.beaten then
    d.first = string.format("First kill of %s: a piece of gear and a Raider's Hoard.", TCF.UI.RaidBossShort(last.name))
  else
    local lo, ramp = TCF.RaidHoardClock(TCF.TIERS[r.zones[#r.zones]])
    d.first = string.format("Cleared. Raider's Hoards come after %d to %d hours of raid fighting.", floor(lo / 3600 + 0.5), floor((lo + ramp) / 3600 + 0.5))
  end
  -- where Fight here goes: the next boss's stage in its wing, or a cleared raid's first stage
  local tgtTier, tgtStage
  if s.next then tgtTier, tgtStage = s.next.tier, s.next.bi * 2 - 1 else tgtTier, tgtStage = r.zones[1], 1 end
  if tgtTier and not self:AdvCanGoTo(tgtTier, tgtStage) then tgtTier, tgtStage = nil, nil end
  d.goTier, d.goStage = tgtTier, tgtStage
  d.fightable = tgtTier ~= nil
  if not s.open then d.fightTip = "Opens after " .. (s.gate or "the raid before it") .. "."
  elseif s.here and self:CD(class).adv.active then d.fightTip = "Your cat is fighting here. This shows the fight."
  elseif s.next then d.fightTip = string.format("Your cat goes to %s and starts fighting.", s.next.name)
  else d.fightTip = "Your cat goes back to the start of the raid and starts fighting." end
  -- the raid's cosmetic set (the raid sets: CosmeticSets.lua TCF:RaidSetFor), when there is one
  local def = self.RaidSetFor and self:RaidSetFor(key)
  if def and def.items then
    local have, total = 0, #def.items
    for _, it in ipairs(def.items) do if self.db.owned[it.id] then have = have + 1 end end
    local rs = self:CD(class).raidSets
    d.set = { def = def, name = def.name, have = have, total = total, items = def.items,
              earned = type(rs) == "table" and rs[def.advRaid or key] ~= nil }
  end
  if #r.wings > 1 and s.total > TCF.UI.RAID_ROWS_MAX then
    d.wingTabs = {}
    for w, name in ipairs(r.wings) do d.wingTabs[w] = { wing = w, name = name, beaten = 0, total = 0 } end
    for _, b in ipairs(s.bosses) do
      local t = d.wingTabs[b.wing]
      t.total = t.total + 1
      if b.beaten then t.beaten = t.beaten + 1 end
    end
    d.wing = (wing and d.wingTabs[wing] and wing) or (s.next and s.next.wing) or 1
  end
  local shownCount = 0
  for _, b in ipairs(s.bosses) do if not d.wing or b.wing == d.wing then shownCount = shownCount + 1 end end
  -- a short list has room for more of each boss's loot
  d.iconCount = shownCount <= 6 and 7 or 5
  d.shown = {}
  local prevWing
  for _, b in ipairs(s.bosses) do
    local row = { boss = b, wingStart = prevWing ~= nil and b.wing ~= prevWing, wing = r.wings[b.wing] }
    prevWing = b.wing
    if not s.open then
      row.mark, row.status, row.color = "lock", "Not open yet", "grey"
    elseif b.rolled then
      row.mark = "rolled"
      if b.got then row.status, row.color = "Rolled this week: " .. b.got.name, "epic"
      else row.status, row.color = "Rolled this week: no piece", "grey" end
    elseif b.beaten and not b.loot then
      row.mark, row.status, row.color = "empty", "Beaten. Nothing left here for your cat", "grey"
    elseif b.beaten then
      row.mark, row.status, row.color = "ready", "Beaten. Loot roll ready this week", "gold"
    elseif b.next then
      row.mark, row.status, row.color = "next", "Your cat is on its way", "white"
    else
      row.mark, row.status, row.color = "new", "Not beaten yet", "grey"
    end
    row.icons = bossIcons(self, b.tier, b.bi, class, d.iconCount)
    -- a boss row sends the cat to that boss (or its trash before it, the first time)
    if self:AdvCanGoTo(b.tier, b.bi * 2) then row.goStage = b.bi * 2
    elseif self:AdvCanGoTo(b.tier, b.bi * 2 - 1) then row.goStage = b.bi * 2 - 1 end
    d.rows[#d.rows + 1] = row
    if not d.wing or b.wing == d.wing then d.shown[#d.shown + 1] = row end
  end
  return d
end

-- sends the cat to a stage and shows the fight (Fight here, a boss row)
function TCF:RaidsGoFight(tier, stage)
  if not (tier and stage) or not self:AdvCanGoTo(tier, stage) then return false end
  local adv = self:CD().adv
  if adv.farm and self.AdvStopFarm then self:AdvStopFarm() end
  local ok = self:AdvGoTo(tier, stage)
  if not ok then return false end
  if not adv.active and not (self.IsOnExpedition and self:IsOnExpedition(self.db.class)) then self:AdvStart() end
  self:MarkDirty()
  if self.window then self.window:SelectTab(self.window.TAB_ADVENTURE) end
  return true
end

-- every way in opens the window on the Raids view (as TCF:OpenAbilities)
function TCF:OpenRaids(key)
  if not self.window and self.CreateWindow then self:CreateWindow() end
  local win = self.window
  if not win then return end
  if not win:IsShown() then win:Show() end
  win.menuOpen = nil
  if win.compactChar then win.compactChar = nil end
  if key and TCF.UI.raidsPage then TCF.UI.raidsPage.raids.ShowRaid(key) end
  win:SelectTab(win.TAB_RAIDS or 13)
  return win
end

---------------------------------------------------------------- the page
local COLORS = { grey = { 0.6, 0.6, 0.6 }, epic = { 0.75, 0.45, 1 }, gold = { 1, 0.82, 0 }, white = { 1, 1, 1 }, green = { 0.4, 1, 0.4 } }
local MARK_TEX = {
  rolled = "Interface\\RaidFrame\\ReadyCheck-Ready", empty = "Interface\\RaidFrame\\ReadyCheck-Ready",
  new = "Interface\\TargetingFrame\\UI-RaidTargetingIcon_8", lock = "Interface\\TargetingFrame\\UI-RaidTargetingIcon_8",
  next = "Interface\\TargetingFrame\\UI-RaidTargetingIcon_8",
}

TCF.UI.Builders.raids = function(page, win)
  local U = TCF.UI
  local Text, Button, Panel, Tip = U.Text, U.Button, U.Panel, U.Tip
  local ART = TCF.ART_PATH .. "v\\"
  local view = { exp = nil, raid = nil, lastT = -1 }
  page.raids = view
  U.raidsPage = page   -- (tests)

  local function bar(parent, w, h)
    local s = CreateFrame("StatusBar", nil, parent); s:SetSize(w, h)
    s:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar")
    local bg = s:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(s); bg:SetColorTexture(0, 0, 0, 0.6)
    return s
  end
  local function setBar(s, v, mx, r, g, b)
    s:SetMinMaxValues(0, mx); s:SetValue(v); s:SetStatusBarColor(r, g, b)
  end

  ------------------------------------------------ the overview
  local ov = CreateFrame("Frame", nil, page); ov:SetAllPoints(page)
  view.overview = ov
  ov.title = Text(ov, "GameFontNormalLarge", nil, "LEFT"); ov.title:SetPoint("TOPLEFT", 16, -6)
  ov.sub = Text(ov, "GameFontHighlightSmall", nil, "LEFT"); ov.sub:SetPoint("TOPLEFT", 16, -26); ov.sub:SetWidth(528)
  if ov.sub.SetWordWrap then ov.sub:SetWordWrap(false) end
  local col = Panel(ov, 150, 396, 0.9); col:SetPoint("TOPLEFT", 8, -44)
  ov.expButtons = {}
  for i = 1, #TCF.RAID_EXPANSIONS do
    local b = Button(col, "", 134, 29, nil)
    b:SetPoint("TOP", 0, -10 - (i - 1) * 31.3)
    b.name = Text(b, "GameFontNormalSmall", nil, "LEFT"); b.name:SetPoint("TOPLEFT", 8, -4); b.name:SetWidth(122)
    if b.name.SetWordWrap then b.name:SetWordWrap(false) end
    b.line = Text(b, "GameFontHighlightSmall", nil, "LEFT"); b.line:SetPoint("BOTTOMLEFT", 8, 4); b.line:SetWidth(122)
    if b.line.SetWordWrap then b.line:SetWordWrap(false) end
    -- the expansion shown: a gold glow over the button and a marker at its right edge
    b.sel = b:CreateTexture(nil, "OVERLAY")
    b.sel:SetTexture("Interface\\Buttons\\CheckButtonHilight"); b.sel:SetBlendMode("ADD")
    b.sel:SetPoint("TOPLEFT", 2, -2); b.sel:SetPoint("BOTTOMRIGHT", -2, 2)
    b.sel:SetAlpha(0.45)   -- (a softer glow keeps its gold name readable)
    b.sel:Hide()
    b.mark = b:CreateTexture(nil, "OVERLAY")
    b.mark:SetTexture("Interface\\ChatFrame\\ChatFrameExpandArrow")
    b.mark:SetSize(12, 12); b.mark:SetPoint("RIGHT", -4, 0)
    b.mark:Hide()
    b:SetScript("OnClick", function(s)
      if not s.exp then return end
      view.exp = s.exp; view.raid, view.wing = nil, nil
      TCF:PlaySound("click"); view.refresh(true)
    end)
    Tip(b, function(tt, s)
      local x = s.info
      if not x then return end
      tt:AddLine(x.name, 1, 0.82, 0)
      if x.enabled then
        tt:AddLine(x.line .. ".", 1, 1, 1, true)
        tt:AddLine("Click to see its raids.", 0.5, 0.8, 1)
      else
        tt:AddLine(x.line .. ". Its raids aren't in Adventure yet.", 1, 1, 1, true)
      end
    end)
    ov.expButtons[i] = b
  end
  ov.rows = {}
  for i = 1, 8 do
    local p = CreateFrame("Button", nil, ov, U.BT)
    p:SetSize(392, 48); p:SetPoint("TOPLEFT", 162, -44 - (i - 1) * 49.5)
    if p.SetBackdrop then p:SetBackdrop(U.BACKDROP_PANEL) end
    p:SetHighlightTexture("Interface\\Buttons\\UI-Listbox-Highlight2", "ADD")
    local hl = p.GetHighlightTexture and p:GetHighlightTexture()
    if hl and hl.SetAlpha then hl:SetAlpha(0.25) end
    p.thumb = p:CreateTexture(nil, "ARTWORK"); p.thumb:SetSize(76, 38); p.thumb:SetPoint("LEFT", 6, 0)
    p.name = Text(p, "GameFontNormal", nil, "LEFT"); p.name:SetPoint("TOPLEFT", 90, -7)
    if p.name.SetWordWrap then p.name:SetWordWrap(false) end
    p.meta = Text(p, "GameFontHighlightSmall", nil, "RIGHT"); p.meta:SetPoint("TOPRIGHT", -10, -8)
    -- the status line runs up to the bar; the bosses beaten are written on the bar
    p.status = Text(p, "GameFontHighlightSmall", nil, "LEFT"); p.status:SetPoint("BOTTOMLEFT", 90, 7); p.status:SetWidth(184)
    if p.status.SetWordWrap then p.status:SetWordWrap(false) end
    p.bar = bar(p, 100, 12); p.bar:SetPoint("BOTTOMRIGHT", -10, 7)
    p.barText = Text(p.bar, "GameFontHighlightSmall", nil, "CENTER"); p.barText:SetPoint("CENTER", 0, 0)
    p:SetScript("OnClick", function(s)
      if not s.info then return end
      view.raid, view.wing = s.info.key, nil
      TCF:PlaySound("click"); view.refresh(true)
    end)
    Tip(p, function(tt, s)
      local x = s.info
      if not x then return end
      local st = x.state
      tt:AddLine(st.name, 1, 0.82, 0)
      tt:AddLine(x.meta, 1, 1, 1)
      tt:AddLine(string.format("Bosses beaten: %d of %d.", st.beaten, st.total), 1, 1, 1)
      if st.open and st.lootTotal == 0 then tt:AddLine("No weekly loot here: nothing for your cat.", 0.7, 0.7, 0.7, true)
      elseif st.open then tt:AddLine(string.format("Weekly loot: %d of %d bosses still have this week's roll.", st.left, st.lootTotal), 0.4, 1, 0.4, true)
      else tt:AddLine(x.status .. ".", 0.7, 0.7, 0.7, true) end
      if #st.raid.wings > 1 then tt:AddLine("Wings: " .. table.concat(st.raid.wings, ", ") .. ".", 0.8, 0.8, 0.8, true) end
      tt:AddLine("Click to see its bosses and loot.", 0.5, 0.8, 1)
    end)
    p:Hide()
    ov.rows[i] = p
  end
  ov.foot = Text(ov, "GameFontHighlightSmall", nil, "LEFT"); ov.foot:SetPoint("BOTTOMLEFT", 12, 6); ov.foot:SetWidth(540)
  ov.foot:SetTextColor(0.85, 0.85, 0.85)
  if ov.foot.SetWordWrap then ov.foot:SetWordWrap(false) end

  ------------------------------------------------ a raid
  local dt = CreateFrame("Frame", nil, page); dt:SetAllPoints(page); dt:Hide()
  view.detail = dt
  dt.title = Text(dt, "GameFontNormalLarge", nil, "LEFT"); dt.title:SetPoint("TOPLEFT", 16, -6)
  dt.sub = Text(dt, "GameFontHighlightSmall", nil, "LEFT"); dt.sub:SetPoint("TOPLEFT", 16, -30); dt.sub:SetWidth(528)
  if dt.sub.SetWordWrap then dt.sub:SetWordWrap(false) end
  dt.back = Button(dt, "Back to raids", 110, 22, function() view.raid = nil; TCF:PlaySound("click"); view.refresh(true) end)
  dt.back:SetPoint("TOPRIGHT", -12, -4)
  dt.fight = Button(dt, "Fight here", 96, 22, function()
    local d = view.detailData
    if d and d.goTier then TCF:RaidsGoFight(d.goTier, d.goStage); TCF:PlaySound("click") end
  end)
  dt.fight:SetPoint("RIGHT", dt.back, "LEFT", -6, 0)
  Tip(dt.fight, function(tt)
    local d = view.detailData
    tt:AddLine("Fight here", 1, 0.82, 0)
    if d then tt:AddLine(d.fightTip, 1, 1, 1, true) end
  end)
  Tip(dt.back, function(tt) tt:AddLine("Back to raids", 1, 0.82, 0); tt:AddLine("Every raid of this expansion.", 1, 1, 1, true) end)
  -- the raid's picture with this week's loot over it
  local scene = Panel(dt, 544, 92, 1); scene:SetPoint("TOP", 0, -46)
  dt.scene = scene
  scene.bg = scene:CreateTexture(nil, "BACKGROUND", nil, 2); scene.bg:SetPoint("TOPLEFT", 4, -4); scene.bg:SetPoint("BOTTOMRIGHT", -4, 4)
  scene.bg:SetTexCoord(0, 1, 0.3125, 0.6875)
  scene.shade = scene:CreateTexture(nil, "BORDER"); scene.shade:SetPoint("TOPLEFT", 4, -4); scene.shade:SetPoint("BOTTOMRIGHT", -4, 4)
  scene.shade:SetColorTexture(0, 0, 0, 0.58)
  scene.week = Text(scene, "GameFontNormal", nil, "LEFT"); scene.week:SetPoint("TOPLEFT", 14, -12)
  if scene.week.SetWordWrap then scene.week:SetWordWrap(false) end
  scene.bar = bar(scene, 250, 12); scene.bar:SetPoint("TOPLEFT", 14, -33)
  scene.barText = Text(scene, "GameFontHighlightSmall", nil, "LEFT"); scene.barText:SetPoint("LEFT", scene.bar, "RIGHT", 6, 0)
  scene.luck = Text(scene, "GameFontHighlightSmall", nil, "LEFT"); scene.luck:SetPoint("TOPLEFT", 14, -53); scene.luck:SetWidth(516)
  if scene.luck.SetWordWrap then scene.luck:SetWordWrap(false) end
  scene.first = Text(scene, "GameFontDisableSmall", nil, "LEFT"); scene.first:SetPoint("TOPLEFT", 14, -70); scene.first:SetWidth(516)
  if scene.first.SetWordWrap then scene.first:SetWordWrap(false) end
  scene.first:SetTextColor(0.8, 0.8, 0.8)
  -- the raid's cosmetic set (when the raid has one): its pieces, how many this cat has, Try on
  local setBox = CreateFrame("Frame", nil, scene, U.BT)
  setBox:SetSize(206, 68); setBox:SetPoint("TOPRIGHT", -10, -12)
  if setBox.SetBackdrop then setBox:SetBackdrop(U.BACKDROP_PANEL); setBox:SetBackdropColor(0.06, 0.05, 0.09, 0.85); setBox:SetBackdropBorderColor(1, 0.82, 0, 0.8) end
  setBox.name = Text(setBox, "GameFontNormalSmall", nil, "LEFT"); setBox.name:SetPoint("TOPLEFT", 8, -8); setBox.name:SetWidth(144)
  if setBox.name.SetWordWrap then setBox.name:SetWordWrap(false) end
  setBox.try = Button(setBox, "Try on", 46, 18, function()
    local d = view.detailData
    if d and d.set and TCF.CompendiumPreviewSet then TCF:CompendiumPreviewSet(d.set.def) end
  end)
  setBox.try:SetPoint("TOPRIGHT", -5, -5)
  Tip(setBox.try, function(tt)
    local d = view.detailData
    tt:AddLine("Try on", 1, 0.82, 0)
    tt:AddLine(d and d.set and string.format("The whole %s set on your cat, moving as it does. Click again to take it off.", d.set.name) or "", 1, 1, 1, true)
  end)
  setBox.cells = {}
  for k = 1, 6 do
    local c = U.ItemCell(setBox, 31)
    c:SetPoint("BOTTOMLEFT", 6 + (k - 1) * 32, 5)
    c:SetScript("OnEnter", function(s)
      if not s.item then return end
      GameTooltip:SetOwner(s, "ANCHOR_RIGHT"); TCF:ItemTooltip(GameTooltip, s.item)
      if U.PreviewHint then U.PreviewHint(GameTooltip, TCF.window, s.item) end
      GameTooltip:Show()
    end)
    c:SetScript("OnLeave", function() GameTooltip:Hide() end)
    c:SetScript("OnClick", function(s) if s.item then TCF:CompendiumPreview(s.item) end end)
    c:Hide()
    setBox.cells[k] = c
  end
  setBox:EnableMouse(true)
  Tip(setBox, function(tt)
    local d = view.detailData
    if not (d and d.set) then return end
    tt:AddLine(d.set.name, 1, 0.82, 0)
    tt:AddLine(string.format("Clear %s in Adventure: each cat gets the whole set on its first clear. Cosmetic only.", d.title), 1, 1, 1, true)
    tt:AddLine(string.format("You have %d of %d pieces.", d.set.have, d.set.total), 0.4, 1, 0.4)
    if d.set.earned then tt:AddLine("This cat has earned it.", 0.4, 1, 0.4)
    else tt:AddLine("This cat earns it with its first clear.", 0.8, 0.8, 0.8) end
  end)
  setBox:Hide()
  dt.setBox = setBox
  -- the bosses, every wing in order
  local list = Panel(dt, 544, 330, 0.85); list:SetPoint("TOP", scene, "BOTTOM", 0, -2)
  dt.list = list
  -- a big raid's wings (Karazhan): one button each over the list
  dt.wingBtns = {}
  for w = 1, 3 do
    local b = Button(list, "", 170, 20, function(s)
      if not s.wing then return end
      view.wing = s.wing; TCF:PlaySound("click"); view.refresh(true)
    end)
    b:SetPoint("TOPLEFT", 12 + (w - 1) * 176, -8)
    Tip(b, function(tt, s)
      local x = s.info
      if not x then return end
      tt:AddLine(x.name, 1, 0.82, 0)
      tt:AddLine(string.format("Bosses beaten: %d of %d. Click to see this wing's bosses.", x.beaten, x.total), 1, 1, 1, true)
    end)
    b:Hide()
    dt.wingBtns[w] = b
  end
  dt.rows = {}
  local MAXB = 9
  for i = 1, MAXB do
    local r = CreateFrame("Button", nil, list)
    r:SetSize(524, 30)
    r.zebra = r:CreateTexture(nil, "BACKGROUND"); r.zebra:SetAllPoints(); r.zebra:SetColorTexture(1, 1, 1, 0.04)
    r.wingLine = r:CreateTexture(nil, "BORDER"); r.wingLine:SetHeight(1); r.wingLine:SetPoint("TOPLEFT", 0, 1); r.wingLine:SetPoint("TOPRIGHT", 0, 1)
    r.wingLine:SetColorTexture(1, 0.82, 0, 0.5)
    r:SetHighlightTexture("Interface\\Buttons\\UI-Listbox-Highlight2", "ADD")
    local hl = r.GetHighlightTexture and r:GetHighlightTexture()
    if hl and hl.SetAlpha then hl:SetAlpha(0.2) end
    r.mark = r:CreateTexture(nil, "ARTWORK"); r.mark:SetSize(16, 16); r.mark:SetPoint("LEFT", 6, 0)
    r.name = Text(r, "GameFontNormal", nil, "LEFT"); r.name:SetPoint("TOPLEFT", 30, -2); r.name:SetWidth(330)
    if r.name.SetWordWrap then r.name:SetWordWrap(false) end
    r.status = Text(r, "GameFontHighlightSmall", nil, "LEFT"); r.status:SetPoint("BOTTOMLEFT", 30, 2); r.status:SetWidth(330)
    if r.status.SetWordWrap then r.status:SetWordWrap(false) end
    r.wing = Text(r, "GameFontDisableSmall", nil, "RIGHT"); r.wing:SetPoint("TOPRIGHT", r, "TOPLEFT", 360, -3)
    r.icons = {}
    for k = 1, 7 do
      local f = CreateFrame("Button", nil, r)
      f:SetSize(24, 24); f:SetPoint("RIGHT", -2 - (5 - k) * 27, 0)
      f.rim = f:CreateTexture(nil, "BACKGROUND"); f.rim:SetAllPoints()
      f.inner = f:CreateTexture(nil, "BORDER"); f.inner:SetPoint("TOPLEFT", 1, -1); f.inner:SetPoint("BOTTOMRIGHT", -1, 1)
      f.inner:SetColorTexture(0.03, 0.03, 0.05, 1)
      f.icon = f:CreateTexture(nil, "ARTWORK"); f.icon:SetPoint("TOPLEFT", 1, -1); f.icon:SetPoint("BOTTOMRIGHT", -1, 1)
      f.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
      f.check = f:CreateTexture(nil, "OVERLAY"); f.check:SetSize(14, 14); f.check:SetPoint("BOTTOMRIGHT", 3, -3)
      f.check:SetTexture("Interface\\Buttons\\UI-CheckBox-Check")
      f:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
      f:SetScript("OnEnter", function(s)
        local e = s.entry
        if not e then return end
        GameTooltip:SetOwner(s, "ANCHOR_RIGHT")
        TCF:GearTooltip(GameTooltip, e.item)
        if e.token then GameTooltip:AddLine(string.format("From %s: it becomes this piece for your cat's class.", e.token), 0.6, 0.8, 1, true) end
        if e.owned then GameTooltip:AddLine("Your cat has this.", 0.4, 1, 0.4)
        else GameTooltip:AddLine("This boss's weekly loot roll can give it.", 1, 0.82, 0, true) end
        if U.PreviewHint then U.PreviewHint(GameTooltip, TCF.window, e.item) end
        GameTooltip:Show()
      end)
      f:SetScript("OnLeave", function() GameTooltip:Hide() end)
      f:SetScript("OnClick", function(s) if s.entry and U.PreviewClick then U.PreviewClick(TCF.window, s.entry.item) end end)
      f:Hide()
      r.icons[k] = f
    end
    r:SetScript("OnClick", function(s)
      local d, row = view.detailData, s.row
      if d and row and row.goStage then TCF:RaidsGoFight(row.boss.tier, row.goStage); TCF:PlaySound("click") end
    end)
    Tip(r, function(tt, s)
      local row = s.row
      if not row then return end
      local b = row.boss
      tt:AddLine(b.name, 1, 0.82, 0)
      if row.wing then tt:AddLine(row.wing, 0.8, 0.8, 0.8) end
      local c = COLORS[row.color] or COLORS.white
      tt:AddLine(row.status .. ".", c[1], c[2], c[3], true)
      if b.beaten then tt:AddLine("First kill: done.", 0.7, 0.7, 0.7)
      else
        local d = view.detailData
        local lastBoss = d and d.rows[#d.rows] and d.rows[#d.rows].boss
        if lastBoss == b then tt:AddLine("First kill: a piece of gear and a Raider's Hoard.", 1, 1, 1, true)
        else tt:AddLine("First kill: a 20% chance of a Raider's Hoard, or else 5 Prize Tickets.", 1, 1, 1, true) end
      end
      if not b.rolled and b.loot and row.mark ~= "lock" then
        tt:AddLine(string.format("The first kill this week rolls %s for a piece of gear.", TCF.AdvPct(TCF:RaidWeeklyChance())), 0.4, 1, 0.4, true)
      end
      if row.goStage then tt:AddLine("Click to send your cat to fight here.", 0.5, 0.8, 1) end
    end)
    r:Hide()
    dt.rows[i] = r
  end

  ------------------------------------------------ refresh
  local function showOverview(o)
    ov.title:SetText(o.title)
    ov.sub:SetText(o.sub)
    ov.foot:SetText(o.foot)
    for i, b in ipairs(ov.expButtons) do
      local x = o.expansions[i]
      b.info, b.exp = x, x and x.enabled and x.key or nil
      if x then
        b:Show()
        b:SetText("")
        b.name:SetText(x.name); b.line:SetText(x.line)
        b:SetEnabled(x.enabled)
        if x.picked then b:LockHighlight() else b:UnlockHighlight() end
        b.sel:SetShown(x.picked and true or false); b.mark:SetShown(x.picked and true or false)
        -- the expansion shown in gold, the other open ones in white, the ones still to come in grey
        if not x.enabled then b.name:SetTextColor(0.5, 0.5, 0.5); b.line:SetTextColor(0.5, 0.5, 0.5)
        elseif x.picked then b.name:SetTextColor(1, 0.82, 0); b.line:SetTextColor(1, 1, 1)
        else b.name:SetTextColor(0.9, 0.9, 0.9); b.line:SetTextColor(0.75, 0.75, 0.75) end
      else
        b:Hide()
      end
    end
    for i, p in ipairs(ov.rows) do
      local x = o.rows[i]
      p.info = x
      if x then
        p:Show()
        p.thumb:SetTexture(ART .. (x.bg or "bg_elwynn"))
        p.thumb:SetTexCoord(0, 1, 0.125, 0.875)
        local lock = x.kind == "lock"
        p.thumb:SetDesaturated(lock); if lock then p.thumb:SetVertexColor(0.55, 0.55, 0.55) else p.thumb:SetVertexColor(1, 1, 1) end
        p.name:SetText(x.name); p.meta:SetText(x.meta); p.status:SetText(x.status)
        p.name:SetWidth(392 - 90 - 14 - (tonumber(p.meta.GetStringWidth and p.meta:GetStringWidth()) or #x.meta * 4.6) - 8)
        if p.SetBackdropColor then
          p:SetBackdropColor(0.06, 0.05, 0.09, x.kind == "here" and 0.95 or 0.75)
          if x.kind == "here" then p:SetBackdropBorderColor(1, 0.82, 0, 1) else p:SetBackdropBorderColor(0.45, 0.40, 0.55, 1) end
        end
        if x.kind == "done" then p.status:SetTextColor(0.4, 1, 0.4); p.name:SetTextColor(1, 0.82, 0)
        elseif x.kind == "lock" then p.status:SetTextColor(0.6, 0.6, 0.6); p.name:SetTextColor(0.6, 0.6, 0.6)
        else p.status:SetTextColor(1, 1, 1); p.name:SetTextColor(1, 0.82, 0) end
        if lock then setBar(p.bar, x.bar, x.barMax, 0.4, 0.4, 0.4)
        elseif x.kind == "done" then setBar(p.bar, x.bar, x.barMax, 0.2, 0.75, 0.25)
        else setBar(p.bar, x.bar, x.barMax, 1, 0.75, 0.1) end
        p.barText:SetText(x.barLabel)
      else
        p:Hide()
      end
    end
  end

  local function showDetail(d)
    dt.title:SetText(d.title); dt.sub:SetText(d.sub)
    dt.fight:SetEnabled(d.fightable)
    local r = d.state.raid
    scene.bg:SetTexture(ART .. (r.bg or "bg_elwynn"))
    scene.week:SetText(d.week)
    scene.luck:SetText(d.luck or "")
    scene.first:SetText(d.first or "")
    local open = d.state.open
    scene.bar:SetShown(open); scene.barText:SetShown(open)
    -- a locked raid has no rolls bar: its two lines move up into the bar's place
    scene.luck:ClearAllPoints(); scene.luck:SetPoint("TOPLEFT", 14, open and -53 or -36)
    scene.first:ClearAllPoints(); scene.first:SetPoint("TOPLEFT", 14, open and -70 or -53)
    if open then setBar(scene.bar, d.bar, d.barMax, 1, 0.75, 0.1); scene.barText:SetText(string.format("%d / %d rolled", d.bar, d.state.total)) end
    -- the set box takes the scene's right side: the lines beside it end before it
    local w = d.set and 310 or 516
    scene.luck:SetWidth(w); scene.first:SetWidth(w)
    scene.bar:SetWidth(d.set and 200 or 250)
    if d.set then
      setBox:Show()
      setBox.name:SetText(string.format("%s  |cffcccccc%d/%d|r", d.set.name, d.set.have, d.set.total))
      for k, c in ipairs(setBox.cells) do
        local it = d.set.items[k]
        -- every piece in full colour (the count says how many the cat has), the ones it has ticked
        if it then c:SetItem(it, true, TCF.db.owned[it.id] ~= nil) else c:Hide() end
      end
    else
      setBox:Hide()
    end
    -- the wing buttons (a big raid), then the rows: 44 apart for up to 6 bosses (with 7 pieces of loot each),
    -- else 34; the list is as tall as its rows
    local tabs = d.wingTabs
    for w, b in ipairs(dt.wingBtns) do
      local x = tabs and tabs[w]
      b.info, b.wing = x, x and x.wing
      if x then
        b:Show(); b:SetText(string.format("%s  %d/%d", x.name, x.beaten, x.total))
        if x.wing == d.wing then b:LockHighlight() else b:UnlockHighlight() end
      else
        b:Hide()
      end
    end
    local top = tabs and 34 or 8
    local n = #d.shown
    local step = n <= 6 and 44 or 34
    local isz = n <= 6 and 30 or 24
    list:SetHeight(min(330, top + n * step + 8))
    for i, row in ipairs(dt.rows) do
      local x = d.shown[i]
      row.row = x
      if x then
        row:Show()
        row:SetHeight(step - 1)
        row:ClearAllPoints(); row:SetPoint("TOPLEFT", list, "TOPLEFT", 10, -top - (i - 1) * step)
        row.zebra:SetShown(i % 2 == 0)
        row.wingLine:SetShown((not tabs and x.wingStart) and true or false)
        row.wing:SetText((not tabs and (x.wingStart or (i == 1 and #r.wings > 1))) and x.wing or "")
        row.name:ClearAllPoints(); row.name:SetPoint("TOPLEFT", 30, n <= 6 and -6 or -2)
        row.status:ClearAllPoints(); row.status:SetPoint("BOTTOMLEFT", 30, n <= 6 and 6 or 2)
        local textW = 524 - 30 - 8 - #x.icons * (isz + 3)
        row.name:SetWidth(textW); row.status:SetWidth(textW)
        row.name:SetText(x.boss.name)
        row.status:SetText(x.status)
        local c = COLORS[x.color] or COLORS.white
        row.status:SetTextColor(c[1], c[2], c[3])
        if x.mark == "lock" then row.name:SetTextColor(0.6, 0.6, 0.6) else row.name:SetTextColor(1, 0.82, 0) end
        if x.mark == "ready" then row.mark:SetTexture(TCF.Icon("INV_Box_02")); row.mark:SetTexCoord(0.07, 0.93, 0.07, 0.93)
        else row.mark:SetTexture(MARK_TEX[x.mark]); row.mark:SetTexCoord(0, 1, 0, 1) end
        row.mark:SetDesaturated(x.mark == "empty" or x.mark == "lock")
        row.mark:SetAlpha((x.mark == "lock" or x.mark == "new") and 0.6 or 1)
        for k, f in ipairs(row.icons) do
          local e = x.icons[k]
          f.entry = e
          if e then
            f:Show(); f:SetSize(isz, isz)
            f:ClearAllPoints(); f:SetPoint("RIGHT", row, "RIGHT", -2 - (#x.icons - k) * (isz + 3), 0)
            local qc = TCF.RARITY[e.item.q] and TCF.RARITY[e.item.q].color or { 0.6, 0.6, 0.6 }
            f.rim:SetColorTexture(qc[1], qc[2], qc[3], e.owned and 0.5 or 1)
            f.icon:SetTexture(TCF.Icon(e.item.icon))
            f.icon:SetDesaturated(e.owned); f.icon:SetAlpha(e.owned and 0.55 or 1)
            f.check:SetShown(e.owned)
          else
            f:Hide()
          end
        end
      else
        row:Hide()
      end
    end
  end

  -- light: a refresh from the window's timer (at most every 2 seconds); else a full one
  function view.refresh(full)
    local class = TCF.db.class
    if not view.exp then
      -- open on the expansion the cat fights in (The Burning Crusade once it is past Naxxramas)
      local here = TCF:CD(class).adv.tier
      local _, ek = TCF.UI.RaidOfTier(here)
      view.exp = ek or ((TCF.RaidStepOpen and TCF:RaidStepOpen(class) >= 1) and "tbc" or "classic")
    end
    if view.raid then
      local d = TCF.UI.RaidDetail(class, view.raid, view.wing)
      if not d then view.raid = nil else
        view.detailData = d
        ov:Hide(); dt:Show()
        showDetail(d)
        return
      end
    end
    view.detailData = nil
    dt:Hide(); ov:Show()
    view.overviewData = TCF.UI.RaidsOverview(class, view.exp)
    showOverview(view.overviewData)
  end
  function view.ShowRaid(key) view.raid, view.wing = key, nil; local r, ek = nil, nil
    for _, e in ipairs(TCF.RAID_EXPANSIONS) do for _, x in ipairs(TCF.UI.RaidsOf(e.key)) do if x.key == key then r, ek = x, e.key end end end
    if ek then view.exp = ek end
  end
  -- a class switch starts on its own expansion again
  return function(light)
    local now = GetTime and GetTime() or 0
    local class = TCF.db.class
    if view.class ~= class then
      if view.class then view.exp, view.raid = nil, nil end
      view.class, light = class, false
    end
    if light and now - view.lastT < 2 then return end
    view.lastT = now
    view.refresh(not light)
  end
end

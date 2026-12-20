-- TapCatForever: the mine's goals (1.9.1, the mine redesign M5; notes/1.9.1/mine_redesign.md). Frame-free: what the goal
-- card, All goals and the goods' tooltips say. UI_MineGoals.lua draws them.
--   First steps   six checks for a new mine, about 15 minutes: dig through the grass, dig 5 Copper Ore, open the kobold
--                 burrow's chest, place a candle, go up and meet Gilly, build the Clay Furnace. When all six are done the
--                 account gets 1,000 TapCoins, once (db.mineFirstPaid, outside the mine's own save like the layers'
--                 TapCoins, so a mine started over never pays them again). A mine from before 1.9.1 that has its Clay
--                 Furnace is past them already: it never sees them and gets nothing.
--   the goal      MN.GoalSteps: First steps, then the next build or pick (MN.NextGoal) as short steps down to the ore, each
--                 with where its good is found, then the Trade Gold and where to finish it
--   the road      MN.GoalRoad: every goal in order, done, now or ahead (All goals)
--   goods         MN.GoodProfs (the professions whose recipes use a good), MN.GoodWhereShort (a short "where")
local ADDON, TCF = ...
local MN = TCF.MINE
local floor, min, max = math.floor, math.min, math.max

local function db(T) return T and T.db end
local function svOf(T)
  local d = db(T)
  return d and type(d.mine) == "table" and d.mine or nil
end
local function bagOf(T) return T:ProfState().mats end

---------------------------------------------------------------- First steps
MN.FIRST_COINS = 1000
MN.FIRST = {
  { key = "dig",     text = "Dig through the grass",          hint = "Click the grass under your cat." },
  { key = "copper",  text = "Dig Copper Ore", need = 5,        hint = "Shiny orange blocks under the grass." },
  { key = "chest",   text = "Open the burrow's chest",        hint = "A kobold burrow, a little further down." },
  { key = "candle",  text = "Place a candle",                 hint = "Right-click near your cat. It stays lit." },
  { key = "gilly",   text = "Go up and meet Gilly",           hint = "Press Go up. She buys your goods." },
  { key = "furnace", text = "Build the Clay Furnace",         hint = nil },   -- (its goods, MN.FirstCheck)
}
MN.FIRST_BY_KEY = {}
for i, c in ipairs(MN.FIRST) do c.i = i; MN.FIRST_BY_KEY[c.key] = c end

-- (M5 review) whether the kobold burrow's chest cell was dug (and so opened): the chest is once per world, so a mine
-- that opened it before First steps began (a 1.9.0 save, or First steps started again) counts it. Reads the one
-- chunk string from the save, and only again when that string changes.
local chestStr, chestYes = false, false
function MN.BurrowChestDug(sv)
  if type(sv) ~= "table" or type(sv.dug) ~= "table" then return false end
  local lm = MN.LANDMARK_BY_KEY and MN.LANDMARK_BY_KEY.burrow
  if not (lm and lm.chest and MN.DecodeChunk) then return false end
  local r, c = lm.r + lm.chest[1], lm.c + lm.chest[2]
  local CH = MN.CHUNK
  local cx, cy = floor(c / CH), floor(r / CH)
  local s = sv.dug[MN.ChunkKey(cx, cy)]
  if type(s) ~= "string" then return false end
  if s ~= chestStr then
    local bits = MN.DecodeChunk(s, {}, {})
    chestStr, chestYes = s, bits[(r - cy * CH) * CH + (c - cx * CH)] == true
  end
  return chestYes
end

-- the mine's First steps (sv.first: dig, copper (a count), chest, candle, gilly, done; old: a mine past them before 1.9.1)
function MN.FirstState(sv)
  if type(sv) ~= "table" then return nil end
  local f = sv.first
  if type(f) ~= "table" then
    f = {}
    if MN.CampLevel(sv, "smelter") >= 1 then f.done, f.old = true, true end
    -- (M5 review) a mine from before 1.9.1 may have opened the burrow's chest already: it never comes back
    if (tonumber(type(sv.stats) == "table" and sv.stats.chests) or 0) > 0 or MN.BurrowChestDug(sv) then f.chest = true end
    sv.first = f
  end
  if not f.done and not f.chest and MN.BurrowChestDug(sv) then f.chest = true end
  return f
end
function MN.FirstActive(sv)
  local f = MN.FirstState(sv)
  return f ~= nil and not f.done
end
-- check i: done, have, need (the Clay Furnace counts its goods handed in or in this cat's Bag, out of all it takes)
function MN.FirstCheck(T, sv, i)
  local c = MN.FIRST[i]
  local f = MN.FirstState(sv)
  if not (c and f) then return false, 0, 1 end
  local k = c.key
  if k == "copper" then
    local n = min(c.need, floor(tonumber(f.copper) or 0))
    return n >= c.need, n, c.need
  elseif k == "furnace" then
    local lv = MN.CAMP_BY_KEY.smelter.levels[1]
    local need, have = 0, 0
    local mats = bagOf(T)
    for mat, n in pairs(lv.cost) do
      need = need + n
      have = have + min(n, MN.Paid(sv, lv.pkey, mat) + floor(tonumber(mats[mat]) or 0))
    end
    if MN.CampLevel(sv, "smelter") >= 1 then return true, need, need end
    return false, have, need
  elseif k == "dig" then
    local yes = f.dig == true or (tonumber(type(sv.stats) == "table" and sv.stats.blocks) or 0) > 0
    return yes, yes and 1 or 0, 1
  end
  local yes = f[k] == true
  return yes, yes and 1 or 0, 1
end
function MN.FirstDone(T, sv)
  local n = 0
  for i = 1, #MN.FIRST do if MN.FirstCheck(T, sv, i) then n = n + 1 end end
  return n
end
-- the Clay Furnace's goods in a line: "40 Clay and 60 Rough Stone"
function MN.FirstFurnaceLine()
  local lv = MN.CAMP_BY_KEY.smelter.levels[1]
  local rows = {}
  local n = MN.CostRows(lv.cost, rows)
  local parts = {}
  for i = 1, n do parts[i] = TCF.Commas(rows[i][2]) .. " " .. MN.MatName(rows[i][1], rows[i][2]) end
  return MN.JoinAnd(parts, n)
end

-- something a First step counts happened (key: a check's key; n: Copper Ore dug)
function TCF:MineFirstNote(key, n)
  local sv = svOf(self)
  local f = MN.FirstState(sv)
  if not f or f.done then return 0 end
  if key == "copper" then
    f.copper = min(MN.FIRST_BY_KEY.copper.need, floor(tonumber(f.copper) or 0) + floor(tonumber(n) or 1))
  elseif MN.FIRST_BY_KEY[key] then
    f[key] = true
  end
  return self:MineFirstUpdate()
end
-- all six done: First steps end, and the account's 1,000 TapCoins come once. -> TapCoins paid now
function TCF:MineFirstUpdate()
  local sv = svOf(self)
  local f = MN.FirstState(sv)
  if not f or f.done then return 0 end
  for i = 1, #MN.FIRST do if not MN.FirstCheck(self, sv, i) then return 0 end end
  f.done = true
  local d = db(self)
  local paid = 0
  if type(d) == "table" and not d.mineFirstPaid then
    d.mineFirstPaid = true
    if self.AddCoins then self:AddCoins(MN.FIRST_COINS, true) end
    paid = MN.FIRST_COINS
  end
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  if self.Print then
    self:Print(paid > 0 and string.format("First steps done: +%s TapCoins. Your goal card shows what comes next.", TCF.Commas(paid))
      or "First steps done. Your goal card shows what comes next.", true)
  end
  local m = self.miner
  if m and m.sv == sv and m.Emit then m:Emit("firstdone", m.r, m.c, paid) end
  if self.MarkDirty then self:MarkDirty() end
  return paid
end

-- the miner's events count toward First steps
do
  local Miner = MN.Miner
  local emit0 = Miner.Emit
  function Miner:Emit(kind, r, c, a, b, x)
    emit0(self, kind, r, c, a, b, x)
    if kind == "break" then
      local f = MN.FirstState(self.sv)
      if f and not f.done and not f.dig then TCF.MineFirstNote(self.T or TCF, "dig") end
    elseif kind == "drop" then
      if a == "mn_copper" then TCF.MineFirstNote(self.T or TCF, "copper", b) end
    elseif kind == "chest" then
      if a == "burrow" then TCF.MineFirstNote(self.T or TCF, "chest") end
    elseif kind == "place" then
      if a == "candle" or a == "lantern" then TCF.MineFirstNote(self.T or TCF, "candle") end
    end
  end
  local goUp0 = Miner.GoUp
  function Miner:GoUp()
    local ok = goUp0(self)
    if ok then TCF.MineFirstNote(self.T or TCF, "gilly") end
    return ok
  end
  -- a build finished by a hand-in (the Clay Furnace) can end them
  local handIn0 = TCF.MineHandIn
  function TCF:MineHandIn(pkey)
    local handed, done, why = handIn0(self, pkey)
    if done then self:MineFirstUpdate() end
    return handed, done, why
  end
end

---------------------------------------------------------------- the save
do
  local defaults0 = MN.SaveDefaults
  function MN.SaveDefaults(seed)
    local t = defaults0(seed)
    t.first = {}
    return t
  end
  local repair0 = MN.SaveRepair
  function MN.SaveRepair(sv)
    local t = repair0(sv)
    if type(t) == "table" then
      local f = t.first
      if f ~= nil and type(f) ~= "table" then t.first = nil; f = nil end
      if f then
        for k, x in pairs(f) do
          if k == "copper" then
            local n = tonumber(x)
            f.copper = (n and n == n and n > 0) and min(MN.FIRST_BY_KEY.copper.need, floor(n)) or nil
          elseif type(k) ~= "string" or x ~= true then f[k] = nil end
        end
      end
      MN.FirstState(t)
    end
    return t
  end
end

---------------------------------------------------------------- where a good is found, short
-- a good's name in a step's line: plural, and dug ore without its "(dug)" (the line says dug)
local function plain(key, n) return (MN.MatName(key, n):gsub(" %(dug%)", "")) end
MN.GoalName = plain
local ROWS = {}
local WS = {}
local WHERE_SHORT = {}
-- "In the Copper Seams, also the Topsoil", "In the Topsoil", "At the Clay Furnace, from Copper Bars and Tin Bars", "In Deep 3"
-- (made once a good: the goal card asks for it on each refresh)
function MN.GoodWhereShort(key)
  local w = WHERE_SHORT[key]
  if not w then w = MN.GoodWhereShortNow(key); WHERE_SHORT[key] = w end
  return w
end
function MN.GoodWhereShortNow(key)
  local r = MN.RefineFor(key)
  if r then
    local at = MN.LevelName(r.station, r.lvl)
    if at == "" then at = "your camp" end
    local n = MN.CostRows(r.ins, ROWS)
    local parts = {}
    for i = 1, n do parts[i] = plain(ROWS[i][1], 2) end
    return "At " .. at .. ", from " .. MN.JoinAnd(parts, n)
  end
  local t = MN.GOOD_SCORE[key]
  if t then
    local best, bL = 0, nil
    for L, x in pairs(t) do if x > best or (x == best and bL and L < bL) then best, bL = x, L end end
    local k = 0
    for L = 1, #MN.LAYERS do
      if L ~= bL and t[L] and t[L] >= best * MN.WHERE_SHARE then k = k + 1; WS[k] = MN.WhereName(L) end
    end
    for i = k + 1, #WS do WS[i] = nil end
    if k == 0 then return "In " .. MN.WhereName(bL) end
    if k == 1 then return string.format("In %s, also %s", MN.WhereName(bL), WS[1]) end
    return string.format("In %s, also %s and more", MN.WhereName(bL), WS[1])
  end
  local L = MN.GoodLayer and MN.GoodLayer(key)
  if L then return "In " .. MN.WhereName(L) end
  local m = TCF.MAT_BY_KEY and TCF.MAT_BY_KEY[key]
  if m and m.prof ~= "mine" then return "From your professions" end
  return ""
end
-- the layer a dug good is mostly found in (the deepest of the named ones it comes from first: the shallowest best)
function MN.GoodBestLayer(key)
  local t = MN.GOOD_SCORE[key]
  if t then
    local best, bL = 0, nil
    for L, x in pairs(t) do if x > best or (x == best and bL and L < bL) then best, bL = x, L end end
    return bL
  end
  return MN.GoodLayer and MN.GoodLayer(key) or nil
end
-- every layer a dug good is found in, shallowest first (a reused list): the ones Show me may point to
local LAYS = {}
function MN.GoodLayers(key)
  local n = 0
  local t = MN.GOOD_SCORE[key]
  if t then
    local best = 0
    for _, x in pairs(t) do if x > best then best = x end end
    for L = 1, #MN.LAYERS do
      if t[L] and t[L] >= best * MN.WHERE_SHARE then n = n + 1; LAYS[n] = L end
    end
  else
    local L = MN.GoodLayer and MN.GoodLayer(key)
    if L then n = 1; LAYS[1] = L end
  end
  for i = n + 1, #LAYS do LAYS[i] = nil end
  return LAYS, n
end

---------------------------------------------------------------- the professions that use a good
local PROFS
local function buildProfs()
  PROFS = {}
  local function add(key, name)
    if not (key and name) then return end
    if not (rawget(MN.MAT, key) or MN.DeepOf(key)) then return end
    local t = PROFS[key]
    if not t then t = {}; PROFS[key] = t end
    for _, x in ipairs(t) do if x == name then return end end
    t[#t + 1] = name
  end
  local function profName(k)
    local p = TCF.PROF_BY_KEY and TCF.PROF_BY_KEY[k]
    return p and p.name
  end
  for pk, list in pairs(TCF.RECIPES or {}) do
    for _, r in ipairs(list) do
      if type(r.mats) == "table" then
        local name = profName(r.prof or pk)
        for k in pairs(r.mats) do add(k, name) end
      end
    end
  end
  for _, d in ipairs(TCF.DYES or {}) do
    if type(d.mats) == "table" then for k in pairs(d.mats) do add(k, profName("herbalism")) end end
  end
  for _, r in ipairs(TCF.COOK_RECIPES or {}) do
    if type(r[4]) == "table" then for _, k in ipairs(r[4]) do add(k, profName("cooking")) end end
  end
  for _, b in ipairs(TCF.BANDAGES or {}) do add(b[4], profName("firstaid")) end
  for _, t in pairs(PROFS) do table.sort(t) end
end
-- "Blacksmithing and Herbalism": every profession whose recipes use it (nil: none does)
function MN.GoodProfs(key)
  if not PROFS then buildProfs() end
  local t = PROFS[key]
  if not t or #t == 0 then return nil end
  return MN.JoinAnd(t)
end
function MN.GoodProfsForget() PROFS = nil end

---------------------------------------------------------------- the goal as steps
-- a step: kind ("first", "dig", "make", "gold", "camp", "gilly", "build"), key (a good or a First step's key), text,
-- have, need, done, where (a short line), inter (a good that makes another good of the goal: All goals lists it, the card
-- leaves it out)
local STEPS, NS = {}, 0
local function step(kind, key, text, have, need, where, done)
  NS = NS + 1
  local s = STEPS[NS]
  if not s then s = {}; STEPS[NS] = s end
  s.kind, s.key, s.text, s.where = kind, key, text, where or ""
  s.have, s.need = have, need
  if done == nil then done = need ~= nil and have ~= nil and have >= need end
  s.done = done
  s.inter = nil
  s.short = nil   -- (a good's step) its line without the verb, for a row with little room (UI_MineGoals.lua)
  return s
end
local NEEDS, KEYS = {}, {}
local DEEPK = {}
local KORD = { ore = 1, bar = 2, stone = 3 }
local function deepOrd(a, b)
  local ka, ta = MN.DeepOf(a)
  local kb, tb = MN.DeepOf(b)
  if ka ~= kb then return ka < kb end
  return (KORD[ta] or 9) < (KORD[tb] or 9)
end
local VERB = { smelter = "Smelt", kiln = "Fire", mason = "Make" }
-- the goal the card shows: title, sub (a short line), kind ("first", "pick", "build", nil when everything is done), pkey;
-- then the steps (a reused list) and how many
function MN.GoalSteps(T, sv)
  NS = 0
  if type(sv) ~= "table" then return nil, "", nil, nil, STEPS, 0 end
  if MN.FirstActive(sv) then
    local done = MN.FirstDone(T, sv)
    for i, c in ipairs(MN.FIRST) do
      local ok, have, need = MN.FirstCheck(T, sv, i)
      local hint = c.hint
      if c.key == "furnace" then hint = MN.FirstFurnaceLine() end
      local s = step("first", c.key, c.text, have, need, hint, ok)
      if need <= 1 then s.have, s.need = nil, nil end
    end
    local d = db(T)
    local paid = type(d) == "table" and d.mineFirstPaid
    return string.format("First steps (%d of %d)", done, #MN.FIRST),
      paid and "About 15 minutes." or string.format("Then %s TapCoins, once.", TCF.Commas(MN.FIRST_COINS)),
      "first", nil, STEPS, NS
  end
  local name, _, kind, _, pkey = MN.NextGoal(sv)
  if not name then return nil, "", nil, nil, STEPS, 0 end
  local def, why = MN.Project(sv, pkey)
  local sub
  if kind == "pick" then
    local p = MN.Pick(def.pick)
    sub = string.format("Power %s, for %s", MN.PowerShort(p.power), MN.WhereName(p.home))
  else
    sub = def.b.levels[def.lvl].about or ""
  end
  local mats = bagOf(T)
  local cost = MN.ProjectCost(sv, def)
  for k in pairs(NEEDS) do NEEDS[k] = nil end
  for k, n in pairs(MN.ProjectNeeds(sv, mats, pkey)) do NEEDS[k] = n end
  -- the goods in order: the Bag's order (MN.MATS), then a Deep's by Deep, ore, bar, stone
  local nk = 0
  for _, mt in ipairs(MN.MATS) do
    if cost[mt.key] or NEEDS[mt.key] then nk = nk + 1; KEYS[nk] = mt.key end
  end
  local nd = 0
  for k in pairs(cost) do if MN.DeepOf(k) then nd = nd + 1; DEEPK[nd] = k end end
  for k in pairs(NEEDS) do
    if MN.DeepOf(k) and not cost[k] then nd = nd + 1; DEEPK[nd] = k end
  end
  for i = nd + 1, #DEEPK do DEEPK[i] = nil end
  table.sort(DEEPK, deepOrd)
  for i = 1, nd do nk = nk + 1; KEYS[nk] = DEEPK[i] end
  for i = nk + 1, #KEYS do KEYS[i] = nil end
  -- the dug goods first (everything that makes the rest), then what is smelted, fired or cut, the last-made last
  for pass = 1, 2 do
    for i = 1, nk do
      local key = KEYS[i]
      local made = MN.RefineFor(key)
      if (pass == 1) == (made == nil) then
        local paid = cost[key] and MN.Paid(sv, pkey, key) or 0
        local left = NEEDS[key] or 0
        local bag = floor(tonumber(mats[key]) or 0)
        local need = paid + left
        if cost[key] and need < cost[key] then need = cost[key] end
        local have = min(need, paid + bag)
        local s
        if made then
          s = step("make", key, string.format("%s %s", VERB[made.station] or "Make", plain(key, need)), have, need, MN.GoodWhereShort(key))
        else
          s = step("dig", key, "Dig " .. plain(key, need), have, need, MN.GoodWhereShort(key))
        end
        s.inter = cost[key] == nil and made ~= nil or nil
        s.short = plain(key, need)
      end
    end
  end
  -- a camp building it waits for (the goals' order builds it first, so this is rare)
  if why and why ~= "done" then
    step("camp", nil, (why:gsub("^Made at (.+)%.$", "Build %1")), 0, 1, "At your camp", false)
  end
  -- its Trade Gold, paid when the last goods are in
  local gold = T.MineProjectGold and T:MineProjectGold(sv, def) or 0
  if gold > 0 then
    local has = floor(tonumber(T:ProfState().gold) or 0)
    step("gold", nil, "Trade Gold", min(has, gold), gold, "From your professions and Gilly's sales")
  end
  if kind == "pick" then
    step("gilly", nil, "Have it made at Gilly's", nil, nil, "Up top, by the mine mouth", false)
  else
    step("build", nil, "Build it", nil, nil, "From this card or the camp, anywhere", false)
  end
  return name, sub, kind, pkey, STEPS, NS
end
-- "1.8", "65", "12,331" (UI_Mine's UM.PowerText, here for the frame-free side)
function MN.PowerShort(p)
  p = tonumber(p) or 0
  if p >= 1000 then return TCF.Commas(floor(p + 0.5)) end
  return (string.format("%.2f", p):gsub("0+$", ""):gsub("%.$", ""))
end
-- the goods the goal still needs, down to the ore (key -> n, a reused table: For my goal on the Make list). First steps:
-- the Clay Furnace's
local GN = {}
function MN.GoalNeeds(T, sv)
  for k in pairs(GN) do GN[k] = nil end
  if type(sv) ~= "table" then return GN end
  local pkey
  if MN.FirstActive(sv) then pkey = MN.CAMP_BY_KEY.smelter.levels[1].pkey
  else local _; _, _, _, _, pkey = MN.NextGoal(sv) end
  local def, why = pkey and MN.Project(sv, pkey)
  if not def or why == "done" then return GN end
  for k, n in pairs(MN.ProjectNeeds(sv, bagOf(T), pkey)) do GN[k] = n end
  return GN, def
end

---------------------------------------------------------------- the road: every goal in order (All goals)
-- { name, kind, pkey, state ("done", "now", "ahead"), note } rows, reused
local ROAD, NR = {}, 0
local function road(name, kind, pkey, state, note)
  NR = NR + 1
  local e = ROAD[NR]
  if not e then e = {}; ROAD[NR] = e end
  e.name, e.kind, e.pkey, e.state, e.note = name, kind, pkey, state, note or ""
  e.about, e.town, e.doneNote = nil, nil, nil
  return e
end
MN.ROAD_DEEP = 3   -- the Deep picks All goals lists past the named goals
-- (final review) the build on the road that finishes a town stage's buildings (the last of them in MN.GOALS' order): its
-- row says the stage it makes and the bonus. pkey -> stage index, worked out once
local TOWN_AT
local function townAt(pkey)
  if not TOWN_AT then
    TOWN_AT = {}
    for i, t in ipairs(MN.TOWN or {}) do
      local last
      for _, g in ipairs(MN.GOALS) do
        if g[1] == "build" then
          for _, b in ipairs(t.builds or {}) do if b[1] == g[2] and b[2] == g[3] then last = g end end
        end
      end
      if last then TOWN_AT[MN.CAMP_BY_KEY[last[2]].levels[last[3]].pkey] = i end
    end
  end
  return TOWN_AT[pkey]
end
-- what town stage i needs past its buildings, into out ("3 Cart Stops", "12 decor", "Deep 5"; short: "3 stops") -> n
function MN.TownExtras(i, out, short)
  local t = MN.TOWN and MN.TOWN[i]
  local n = 0
  if t and t.stops then n = n + 1; out[n] = string.format(short and "%d stops" or "%d Cart Stops", t.stops) end
  if t and t.decor then n = n + 1; out[n] = string.format("%d decor", t.decor) end
  if t and t.deep then n = n + 1; out[n] = string.format("Deep %d", t.deep) end
  for k = n + 1, #out do out[k] = nil end
  return n
end
-- the town stage's note for its road row (272 px at 9 pt): "Your camp becomes a Hamlet: +1% Trade Gold." "With 6 decor, a
-- Claim Town: +2% Trade Gold." (what the stage needs past its buildings first); grown: "Done. A Hamlet: +1% Trade Gold."
local EXTRA = {}
function MN.TownRoadNote(i, grown)
  local t = MN.TOWN and MN.TOWN[i]
  if not t then return nil end
  if grown then return string.format("Done. %s: +%d%% Trade Gold.", (t.a:gsub("^a", "A")), t.bonus) end
  local n = MN.TownExtras(i, EXTRA, true)
  if n == 0 then return string.format("Your camp becomes %s: +%d%% Trade Gold.", t.a, t.bonus) end
  return string.format("With %s, %s: +%d%% Trade Gold.", MN.JoinAnd(EXTRA, n), t.a, t.bonus)
end
-- the stage a road row's build makes (or nil): for the row's note and its tooltip
function MN.TownOfRoad(pkey) return pkey and townAt(pkey) or nil end
function MN.GoalRoad(T, sv)
  NR = 0
  if type(sv) ~= "table" then return ROAD, 0 end
  local f = MN.FirstState(sv)
  local now = false
  if f and not f.old then
    local st = f.done and "done" or "now"
    if st == "now" then now = true end
    road("First steps", "first", nil, st, f.done and "Done." or string.format("%d of %d done. %s TapCoins at the end.", MN.FirstDone(T, sv), #MN.FIRST, TCF.Commas(MN.FIRST_COINS)))
  end
  local _, cur = MN.PickOf(sv)
  for _, g in ipairs(MN.GOALS) do
    local name, pkey, done, note, kind
    if g[1] == "pick" then
      local p = MN.PICKS[g[2]]
      name, pkey, kind = p.name, p.pkey, "pick"
      done = cur >= g[2]
      note = string.format("Power %s, made for %s.", MN.PowerShort(p.power), MN.WhereName(p.home))
    else
      local b = MN.CAMP_BY_KEY[g[2]]
      local lv = b.levels[g[3]]
      name, pkey, kind = lv.name, lv.pkey, "build"
      done = MN.CampLevel(sv, g[2]) >= g[3]
      note = lv.about or ""
    end
    local st = done and "done" or (now and "ahead" or "now")
    if st == "now" then now = true end
    local e = road(name, kind, pkey, st, note)
    -- (final review) the build that makes a town stage says so: its bonus for every cat's professions. Once built, the row
    -- keeps the stage's note until the camp has grown into it (6 decor still to make, say), then says it is done
    local ti = MN.TownOfRoad(pkey)
    if ti then
      e.about, e.town = note, ti
      e.note = MN.TownRoadNote(ti, false)
      e.doneNote = MN.TownRoadNote(ti, MN.TownStage(sv) >= ti)
    end
  end
  -- the Deep picks: the next few
  local k = 0
  for i = max(MN.NAMED_PICKS + 1, cur + 1), MN.PICK_MAX or (MN.NAMED_PICKS + 1000) do
    local p = MN.Pick(i)
    if not p or k >= MN.ROAD_DEEP then break end
    k = k + 1
    local st = now and "ahead" or "now"
    if st == "now" then now = true end
    road(p.name, "pick", p.pkey, st, string.format("Power %s, made for %s.", MN.PowerShort(p.power), MN.WhereName(p.home)))
  end
  for i = NR + 1, #ROAD do ROAD[i] = nil end
  return ROAD, NR
end

---------------------------------------------------------------- test mode boosts (TestTools.lua)
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  R("Mine", "minefirstagain", "Mine: First steps again, with their TapCoins", function(self)
    local sv = self:MineState()
    sv.first = {}
    self.db.mineFirstPaid = nil
    TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  end)
  R("Mine", "minefirstdone", "Mine: finish First steps", function(self)
    local sv = self:MineState()
    local f = MN.FirstState(sv)
    if f.done then return false end
    f.dig, f.copper, f.chest, f.candle, f.gilly = true, MN.FIRST_BY_KEY.copper.need, true, true, true
    if MN.CampLevel(sv, "smelter") < 1 then sv.camp.smelter = 1 end
    return self:MineFirstUpdate() >= 0
  end)
end

-- TapCatForever: Cart Stops and the camp that grows into a town (1.9.0, the endless mine, build steps 8 and 10;
-- notes/1.9.0/mine_v2_proposal.md sections 3.5 and 3.6). Frame-free, like Mine.lua: UI_MineTown.lua draws what this file
-- decides.
--   Cart Stops: once the Deep Anvil stands, the cat places them in its tunnels like a lamp (right-click near it; MN.PLACE's
--   "stop"), up to MN.STOP_MAX (12), each for 60 Cut Stone and 30 Thorium Bars from the placing cat's Bag, on a floor (or
--   over a ladder) so the cat can stand there. Right-click one to pick it up: everything it cost comes back. "Go to
--   camp" becomes a short list: the camp, the face and every stop, each a free ride along the tunnels of 2 seconds at
--   most (Miner:Travel, as Go to camp always was). The save keeps the stops in the order they were placed (sv.stops,
--   cell keys), and each stop's cell holds an "s" in sv.items.
--   The town (proposal 3.5): the camp you build grows the place on the surface, west of the mine mouth, through five
--   stages (MN.TOWN): Camp, Hamlet, Claim Town, Boomtown, Deep City. Nothing to pay or wait for. A stage once reached
--   stays (sv.town), so picking up a Cart Stop never takes a street away.
--   The town bonus (1.9.1, M6; 1.9.0 said the camp gives no power): every cat's Trade Gold from its professions
--   grows with the town, Hamlet +1%, Claim Town +2%, Boomtown +3%, Deep City +5% (MN.TOWN's bonus), in TCF:EarnGold
--   (Professions.lua) like the Monument. The mine's own sales at Gilly's are left out (MineTrade.lua), so the bonus
--   never feeds itself; the pick, the swings and the goods are as they were.
--
--   MN.StopsOpen(sv)  MN.StopCount(sv)  MN.StopAt(sv, i) -> r, c  MN.StopIndex(sv, r, c)  MN.StopHeld(m, i)
--   Miner:Ride("camp" | "face" | i) -> ok[, "floor"]
--   MN.TOWN  MN.TownStage(sv)  MN.TownMet(sv, i)  MN.TownMissing(sv, i, out) -> n  MN.TownCheck(T, sv, m)  MN.DecorCount(sv)
--   TCF:MineTownBonus() -> percent    TCF:MineTownMult()    MN.TownBonusLine(sv) (a Hamlet or later)
-- There is no timer, energy, hazard or creature here.
local ADDON, TCF = ...
local MN = TCF.MINE
local floor, min, max = math.floor, math.min, math.max
local Miner = MN.Miner
local KEY_ROW = 2097152
local KEY_COL = 1048576

---------------------------------------------------------------- Cart Stops (proposal 3.6)
MN.STOP = MN.PLACE_BY_KEY.stop
-- they open with the Deep Anvil
function MN.StopsOpen(sv) return type(sv) == "table" and MN.CampLevel(sv, "anvil") >= 1 end
local function list(sv)
  local t = sv.stops
  if type(t) ~= "table" then t = {}; sv.stops = t end
  return t
end
function MN.StopCount(sv) return #list(sv) end
-- the cell of a cell key (any row the keys hold, the sky rows too)
function MN.CellRC(k)
  local r = floor(k / KEY_ROW)
  return r, k - r * KEY_ROW - KEY_COL
end
-- stop i: its row and column (nil when there is none)
function MN.StopAt(sv, i)
  local k = list(sv)[i]
  if not k then return nil end
  return MN.CellRC(k)
end
function MN.StopIndex(sv, r, c)
  local k = MN.CellKey(r, c)
  for i, x in ipairs(list(sv)) do if x == k then return i end end
  return nil
end
-- (Mine.lua's Place and PickUp, after the cell got or lost its "s")
function MN.StopAdd(m, r, c)
  local t = list(m.sv)
  t[#t + 1] = MN.CellKey(r, c)
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  MN.TownCheck(m.T, m.sv, m)
end
function MN.StopRemove(m, r, c)
  local t = list(m.sv)
  local k = MN.CellKey(r, c)
  for i = #t, 1, -1 do if t[i] == k then table.remove(t, i) end end
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
end
-- what a Cart Stop costs, as a line: "60 Cut Stone and 30 Thorium Bars"
function MN.StopCostText()
  local c = MN.STOP.cost
  return string.format("%s %s and %s %s", TCF.Commas(c.mn_cutstone), MN.MatName("mn_cutstone", c.mn_cutstone),
    TCF.Commas(c.mn_bar_thorium), MN.MatName("mn_bar_thorium", c.mn_bar_thorium))
end

-- a ride: "up" (Go up, to Gilly's stall), "camp" (Go to camp), "face" (Back to the face) or stop i. Free and (1.9.1) instant
-- (1.9.0: along its tunnels in 2 seconds at most); leaving from where it dug notes the face (Miner:NoteFace: not from a
-- stop), so Back to the face comes back there however many stops it visits on the way.
function Miner:Ride(dest)
  if dest == "up" then return self:GoUp() end
  if dest == "camp" then return self:GoCamp() end
  if dest == "face" then return self:BackToFace() end
  local r, c = MN.StopAt(self.sv, tonumber(dest) or 0)
  if not r or not self:Passable(r, c) then return false end
  if self.r == r and self.c == c then return self:Travel(r, c) end
  -- (v2, step 8 review) a stop whose floor was dug out (or whose ladder below was picked up) would drop the cat: no ride
  -- there until a ladder under it holds it again
  if not self:Supported(r, c) then return false, "floor" end
  self:NoteFace()
  return self:Travel(r, c)
end
-- stop i stands on something (a floor, or a ladder below it)
function MN.StopHeld(m, i)
  local r, c = MN.StopAt(m.sv, i)
  return r ~= nil and m:Supported(r, c)
end
-- after the cell (r, c) was dug or its ladder picked up: a stop right above it that lost its floor says so
function MN.StopFloorCheck(m, r, c)
  if r - 1 < 0 or m.claim:Item(r - 1, c) ~= "s" or m:Supported(r - 1, c) then return false end
  m:Emit("stopfloor", r - 1, c, MN.StopIndex(m.sv, r - 1, c) or 0)
  return true
end

---------------------------------------------------------------- the town (proposal 3.5) and its bonus (1.9.1, M6)
-- builds: { building, level } the camp must have; decor: pieces the camp has made (MN.DecorCount); stops: Cart Stops placed;
-- deep: the Deep the account has reached. Each stage also needs the one before it. adds: what appears and where, for the
-- chat line ("Your camp has grown into a Boomtown: ..."). bonus: the town bonus, percent more Trade Gold for every cat's
-- professions (TCF:EarnGold), the same scale as the Monument's 1% a tier.
MN.TOWN = {
  { key = "camp", name = "Camp", a = "a camp", bonus = 0, adds = "the tent and the campfire" },
  { key = "hamlet", name = "Hamlet", a = "a Hamlet", bonus = 1, builds = { { "smelter", 1 }, { "kiln", 1 }, { "mason", 1 }, { "home", 2 } },
    adds = "a well, a second cabin and a cart track, west of the mine mouth" },
  { key = "town", name = "Claim Town", a = "a Claim Town", bonus = 2, builds = { { "home", 3 }, { "smelter", 3 } }, decor = 6,
    adds = "a market stall, a lamp-lit street and a chapel, along the track" },
  { key = "boom", name = "Boomtown", a = "a Boomtown", bonus = 3, builds = { { "anvil", 1 } }, stops = 3, decor = 12,
    adds = "a lift tower over the mine mouth, and a saloon down the street" },
  { key = "city", name = "Deep City", a = "a Deep City", bonus = 5, deep = 5, decor = 20, adds = "stone halls at the end of the street, a big forge glow and banners" },
}
MN.TOWN_BY_KEY = {}
for i, t in ipairs(MN.TOWN) do t.i = i; MN.TOWN_BY_KEY[t.key] = t end

-- every decor piece the camp has made (set out or not), the Claim Journal's stands and Wonders too
function MN.DecorCount(sv)
  local n = 0
  if type(sv.decor) == "table" then for _, k in pairs(sv.decor) do n = n + (tonumber(k) or 0) end end
  return n
end
-- the stage the camp has reached (1 Camp ... 5 Deep City)
function MN.TownStage(sv)
  local st = tonumber(type(sv) == "table" and sv.town) or 1
  return max(1, min(#MN.TOWN, floor(st)))
end
-- (1.9.1, M6) the town bonus: percent more Trade Gold for every cat's professions. Called by every TCF:EarnGold, so it
-- only reads (the account's db.mine as it is, no repair): a broken or missing stage is a plain camp.
function TCF:MineTownBonus()
  local sv = self.db and self.db.mine
  local st = type(sv) == "table" and tonumber(sv.town)
  if not st or st ~= st or st < 2 then return 0 end
  local t = MN.TOWN[min(#MN.TOWN, floor(st))]
  return t and t.bonus or 0
end
function TCF:MineTownMult() return 1 + self:MineTownBonus() / 100 end
-- the bonus in a line, for a Hamlet or later: "Your Hamlet gives every cat's professions +1% Trade Gold. Next, Claim Town:
-- +2%." (a plain camp has no bonus yet: UM.TownBonusTip and Gilly's town section word it themselves)
function MN.TownBonusLine(sv)
  local st = MN.TownStage(sv)
  local t, nx = MN.TOWN[st], MN.TOWN[st + 1]
  local head = string.format("Your %s gives every cat's professions +%d%% Trade Gold.", t.name, t.bonus)
  if not nx then return head end
  return string.format("%s Next, %s: +%d%%.", head, nx.name, nx.bonus)
end
-- stage i's own needs are met (not the stages before it)
function MN.TownMet(sv, i)
  local t = MN.TOWN[i]
  if not t then return false end
  for _, b in ipairs(t.builds or {}) do if MN.CampLevel(sv, b[1]) < b[2] then return false end end
  if t.decor and MN.DecorCount(sv) < t.decor then return false end
  if t.stops and MN.StopCount(sv) < t.stops then return false end
  if t.deep and MN.ReachedMax(sv) < MN.NAMED + t.deep then return false end
  return true
end
-- what stage i still needs, into out as short lines ("the Stone Lodge", "4 more decor", "2 more Cart Stops", "Deep 5")
function MN.TownMissing(sv, i, out)
  local t = MN.TOWN[i]
  local n = 0
  if not t then return 0 end
  for _, b in ipairs(t.builds or {}) do
    if MN.CampLevel(sv, b[1]) < b[2] then
      n = n + 1
      out[n] = "the " .. MN.CAMP_BY_KEY[b[1]].levels[b[2]].name
    end
  end
  if t.stops then
    local left = t.stops - MN.StopCount(sv)
    if left > 0 then n = n + 1; out[n] = string.format("%d more Cart %s", left, left == 1 and "Stop" or "Stops") end
  end
  if t.decor then
    local left = t.decor - MN.DecorCount(sv)
    if left > 0 then n = n + 1; out[n] = string.format("%d more decor", left) end
  end
  if t.deep and MN.ReachedMax(sv) < MN.NAMED + t.deep then n = n + 1; out[n] = string.format("reaching Deep %d", t.deep) end
  for k = n + 1, #out do out[k] = nil end
  return n
end
-- the camp's town line (the Build tab's one line, so kept short): "Next, Claim Town (+2%): the Stone Lodge, Dwarven Forge
-- and 4 more decor." Only the first building keeps its "the". (final review) the next stage's bonus is in it, and the
-- card's line above it says the stage the camp is now and what it gives every cat's professions (MN.TownSubLine)
local MISS = {}
function MN.TownLine(sv)
  local st = MN.TownStage(sv)
  local nx = MN.TOWN[st + 1]
  if not nx then return "Your camp has grown as far as it goes." end
  local n = MN.TownMissing(sv, st + 1, MISS)
  for i = 2, n do
    if MISS[i]:sub(1, 4) == "the " then MISS[i] = MISS[i]:sub(5) end
  end
  if n == 0 then return string.format("Next, %s (+%d%%): it grows with your next build, decor or stop.", nx.name, nx.bonus) end
  local need = n == 1 and MISS[1] or (table.concat(MISS, ", ", 1, n - 1) .. " and " .. MISS[n])
  return string.format("Next, %s (+%d%%): %s.", nx.name, nx.bonus, need)
end
-- (final review) the Camp board's line over it: what the town gives every cat's professions, where the player builds
function MN.TownSubLine(sv)
  local st = MN.TownStage(sv)
  if st <= 1 then return "A camp for now. As it grows, every cat's professions earn more Trade Gold." end
  local t = MN.TOWN[st]
  return string.format("Your %s gives every cat's professions +%d%% Trade Gold.", t.name, t.bonus)
end
-- (1.9.1, M6) the next stage with its bonus and what it needs, for What the mine gives and How it works: "Next, Claim Town,
-- +2%: the Stone Lodge, Dwarven Forge and 6 more decor." (nil once it has grown as far as it goes; plain: no bonus in it)
function MN.TownNextLine(sv, plain)
  local st = MN.TownStage(sv)
  local nx = MN.TOWN[st + 1]
  if not nx then return nil end
  local n = MN.TownMissing(sv, st + 1, MISS)
  for i = 2, n do
    if MISS[i]:sub(1, 4) == "the " then MISS[i] = MISS[i]:sub(5) end
  end
  local head = plain and ("Next, " .. nx.name) or string.format("Next, %s, +%d%%", nx.name, nx.bonus)
  if n == 0 then return head .. ": it grows with your next build, decor or stop." end
  local need = n == 1 and MISS[1] or (table.concat(MISS, ", ", 1, n - 1) .. " and " .. MISS[n])
  return string.format("%s: %s.", head, need)
end
-- raises the camp's stage as far as its builds, decor, stops and depth allow (each stage needs the one before), and tells
-- the player once per stage; -> the stage it grew to, or nil
function MN.TownCheck(T, sv, m)
  if type(sv) ~= "table" then return nil end
  local st = MN.TownStage(sv)
  local to = st
  while to < #MN.TOWN and MN.TownMet(sv, to + 1) do to = to + 1 end
  if to == st then return nil end
  sv.town = to
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  local t = MN.TOWN[to]
  if MN.JournalLog and type(sv.journal) == "table" then MN.JournalLog(sv, string.format("The camp grew into %s.", t.a)) end
  if T and T.Print then
    T:Print(string.format("Your camp has grown into %s: %s. Every cat's professions now earn %d%% more Trade Gold.", t.a, t.adds, t.bonus or 0), true)
  end
  if m and m.Emit then m:Emit("town", m.r, m.c, to) end
  return to
end

-- the hooks: a build, a pick or a decor piece made (MineCamp.lua's finish), a layer reached, a block dug that finished a
-- Claim Journal set or a Wonder (they give decor), a Cart Stop placed (MN.StopAdd)
-- (the town's line goes in the Claim Log before the project's own, so the log's newest line is what was made)
local done0 = MN.OnProjectDone
function MN.OnProjectDone(T, sv, def)
  MN.TownCheck(T, sv, T and T.miner)
  if done0 then done0(T, sv, def) end
end
local reach0 = Miner.Reach
function Miner:Reach(L)
  reach0(self, L)
  MN.TownCheck(self.T, self.sv, self)
end
local break0 = Miner.Break
function Miner:Break(r, c, id)
  local rev = TCF.mineCampRev
  break0(self, r, c, id)
  if TCF.mineCampRev ~= rev then MN.TownCheck(self.T, self.sv, self) end
  MN.StopFloorCheck(self, r, c)
end
local pickUp0 = Miner.PickUp
function Miner:PickUp(r, c)
  local ok = pickUp0(self, r, c)
  if ok then MN.StopFloorCheck(self, r, c) end
  return ok
end

---------------------------------------------------------------- the save (MineSave.lua calls these)
function MN.StopsDefaults(sv)
  sv.stops, sv.town = {}, 1
end
-- each stop is a whole cell key whose cell holds an "s", once, in the order placed, at most MN.STOP_MAX; a cell holding an
-- "s" the list lost joins it (or, past the most, goes); the stage is a whole number from 1 to 5, at least what the camp
-- has already met (silently: an older save starts where it is)
function MN.StopsRepair(sv)
  local items = type(sv.items) == "table" and sv.items or {}
  local old = type(sv.stops) == "table" and sv.stops or {}
  local t, seen = {}, {}
  -- (v2, step 8 review) a key whose cell is outside the mine (the sky rows, past the keys' range) is no stop at all
  for k, code in pairs(items) do
    if code == "s" and (type(k) ~= "number" or k ~= floor(k) or not MN.Inside(MN.KeyCell(k))) then items[k] = nil end
  end
  for i = 1, table.maxn(old) do
    local k = old[i]
    if type(k) == "number" and k == floor(k) and items[k] == "s" and not seen[k] and #t < MN.STOP_MAX then
      t[#t + 1] = k
      seen[k] = true
    end
  end
  local lost = {}
  for k, code in pairs(items) do if code == "s" and not seen[k] then lost[#lost + 1] = k end end
  table.sort(lost)
  for _, k in ipairs(lost) do
    if #t < MN.STOP_MAX then t[#t + 1] = k; seen[k] = true else items[k] = nil end
  end
  sv.stops = t
  local st = tonumber(sv.town)
  if not st or st ~= st then st = 1 end
  st = max(1, min(#MN.TOWN, floor(st)))
  while st < #MN.TOWN and MN.TownMet(sv, st + 1) do st = st + 1 end
  sv.town = st
end
-- (v2, step 8 review) with the claim at hand (a new Miner, once a load): a stop whose cell is not an open tunnel (a broken or
-- edited save) goes, with nothing paid back for it
function MN.StopsCheckCells(m)
  local sv = m.sv
  local t = list(sv)
  local gone = false
  for i = #t, 1, -1 do
    local r, c = MN.CellRC(t[i])
    if m.claim:Cell(r, c) ~= 0 then
      if type(sv.items) == "table" then sv.items[t[i]] = nil end
      table.remove(t, i)
      gone = true
    end
  end
  if gone then TCF.mineCampRev = (TCF.mineCampRev or 0) + 1 end
  return gone
end
local newMiner0 = MN.NewMiner
function MN.NewMiner(T, claim)
  local m = newMiner0(T, claim)
  MN.StopsCheckCells(m)
  return m
end
-- (a camp reset) the town starts again from a plain camp
local campDefaults0 = MN.CampDefaults
function MN.CampDefaults(sv)
  campDefaults0(sv)
  sv.town = 1
end

---------------------------------------------------------------- test mode boosts (TestTools.lua)
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  local function bag(self) return self:ProfState().mats end
  R("Mine", "minestops", "Mine: Cart Stops (build the Deep Anvil, and the goods for 12)", function(self)
    local sv = self:MineState()
    sv.camp.anvil = max(1, sv.camp.anvil or 0)
    local mats = bag(self)
    for k, n in pairs(MN.STOP.cost) do mats[k] = (mats[k] or 0) + n * MN.STOP_MAX end
    self:Miner():Select("stop")
    TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  end)
  R("Mine", "minestophere", "Mine: a Cart Stop where your cat stands (free)", function(self)
    local m = self:Miner()
    local sv = m.sv
    if m.r < 0 or MN.StopCount(sv) >= MN.STOP_MAX or m.claim:Item(m.r, m.c) or m.claim:Ladder(m.r, m.c) then return false end
    m.claim:SetItem(m.r, m.c, "s")
    MN.StopAdd(m, m.r, m.c)
    m:Emit("place", m.r, m.c, "stop")
  end)
  R("Mine", "minestopsreset", "Mine: pick up every Cart Stop (their goods back to this cat)", function(self)
    local m = self:Miner()
    local sv = m.sv
    local mats = bag(self)
    for i = MN.StopCount(sv), 1, -1 do
      local r, c = MN.StopAt(sv, i)
      m.claim:SetItem(r, c, nil)
      for k, n in pairs(MN.STOP.cost) do mats[k] = (mats[k] or 0) + n end
    end
    sv.stops = {}
    TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  end)
  R("Mine", "minetownnext", "Mine: the camp's next town stage (and its town bonus)", function(self)
    local sv = self:MineState()
    if MN.TownStage(sv) >= #MN.TOWN then return false end
    sv.town = MN.TownStage(sv) + 1
    TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  end)
  R("Mine", "minetownall", "Mine: the camp as Deep City (+5% Trade Gold)", function(self)
    self:MineState().town = #MN.TOWN
    TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  end)
  R("Mine", "minetownreset", "Mine: the camp back to a plain camp (it grows again with the next build)", function(self)
    self:MineState().town = 1
    TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  end)
end

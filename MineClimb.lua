-- TapCatForever: ladders made by the cat's own crafting profession (1.9.1, the mine redesign M7; notes/1.9.1/mine_redesign.md).
-- Frame-free, like Mine.lua: UI_Mine.lua and UI_MinePanel.lua draw them, UI_MineGilly.lua has her trade and Make 25.
--   1.9.0 had ladders free and unlimited ("why does it list ladders there, and then say they're free?"). Now each cat makes
--   its own from the first material its profession gathers (TCF.FAMILIES, Professions.lua):
--     Tailoring (Mage, Priest, Warlock)              the Rope Ladder, from Linen Cloth
--     Leatherworking (Rogue, Druid, Hunter, Shaman)  the Rawhide Ladder, from Light Leather
--     Blacksmithing (Warrior, Paladin)               the Copper-Rung Ladder, from Copper Ore: the profession's own ("copper"),
--                                                    not the mine's dug Copper Ore (mn_copper)
--   1 material makes 5 (MN.LADDER_PER_MAT). Every cat starts with 50 (MN.LADDER_START). A ladder hung (right-click, or a
--   cell climbed while digging up) takes one from the cat in the mine; picking one up gives it back to that cat. When a cat
--   runs out it makes 25 from 5 of its material by itself (fewer if it has less) and the screen says so. With no material
--   either, Gilly trades 5 ladders for 20 Dirt. Go up needs no path (Miner:GoUp), so a cat out of ladders is never stuck.
--   The world's ladders are one bit a cell (MineSave.lua), so a ladder is drawn as the ladder of the cat in the mine.
--   Save: sv.ladders[class] = the cat's ladders (nil: it starts with 50). A save from before (1.9.0) gives every cat it has
--   played 50 plus one for each ladder already hung (MN.LadderStockRepair), so nothing in the mine costs anyone a ladder.
--
--   MN.LadderKind(T[, class]) -> the kind row     TCF:MineLadders([class]) -> n     TCF:MineLadderAdd(n[, class])
--   TCF:MineLadderMakeable() -> ladders, material   TCF:MineLadderMake(nMat) -> made, used
--   TCF:MineLadderEnsure(need) -> ok, made, used    TCF:MineLadderTrade() -> ok[, why]
--   Miner:TakeLadders(need, r, c) -> ok (makes them first when out; emits "laddermade" and "noladders")
--   Miner:ClimbOpen() -> handled (the open cell above with no ladder: hangs them and climbs in; Miner:Act calls it)
local ADDON, TCF = ...
local MN = TCF.MINE
local floor, min, max = math.floor, math.min, math.max
local Miner = MN.Miner

MN.LADDER_START = 50
MN.LADDER_PER_MAT = 5       -- 1 material makes 5
MN.LADDER_AUTO_MAT = 5      -- when out: 5 material, 25 ladders
MN.LADDER_TRADE_N, MN.LADDER_TRADE_DIRT = 5, 20
MN.LADDER_MAX = 1e9

-- by profession family; cell: its place in ladders.tga (tools/mine_ladder_art.py). The material is the family's first spot's.
MN.LADDER_KINDS = {
  cloth    = { key = "rope",    name = "Rope Ladder",        plural = "Rope Ladders",        cell = 0 },
  skinning = { key = "rawhide", name = "Rawhide Ladder",     plural = "Rawhide Ladders",     cell = 1 },
  mining   = { key = "copper",  name = "Copper-Rung Ladder", plural = "Copper-Rung Ladders", cell = 2 },
}
for fam, k in pairs(MN.LADDER_KINDS) do
  local f = TCF.FAMILIES and TCF.FAMILIES[fam]
  local op = f and f.ops[1]
  k.fam = fam
  k.mat, k.matName, k.icon = op and op[2] or "copper", op and op[3] or "Copper Ore", op and op[4] or "INV_Ore_Copper_01"
  k.craft = f and f.craftName or "Blacksmithing"
  -- "Out of ladders and cloth"; Blacksmithing's says "Copper Ore": a Warrior's Bag holds the mine's dug ore too, so "and
  -- ore" would read as wrong
  k.noun = fam == "mining" and k.matName or (f and f.matNoun) or "ore"
end

function MN.LadderKind(T, class)
  local fam = T and T.MainProf and T:MainProf(class) or "mining"
  return MN.LADDER_KINDS[fam] or MN.LADDER_KINDS.mining
end

---------------------------------------------------------------- the save
local function cleanStock(t)
  for k, n in pairs(t) do
    n = tonumber(n)
    if type(k) ~= "string" or not n or n ~= n then t[k] = nil
    else t[k] = max(0, min(MN.LADDER_MAX, floor(n))) end
  end
end
-- the ladders hung in a mine's save: every ladder bit in its chunks
local cd, cl = {}, {}
function MN.LadderCountHung(sv)
  local n = 0
  for _, s in pairs(type(sv.dug) == "table" and sv.dug or {}) do
    if type(s) == "string" and (s:find("|", 1, true) or s:find("!", 1, true)) then
      MN.DecodeChunk(s, cd, cl)
      for _, on in pairs(cl) do if on then n = n + 1 end end
    end
  end
  return n
end
-- a save with no stock table is from before 1.9.1 (or broken): every cat this account has played (it has a trade) gets 50
-- plus one for each ladder already hung; any other cat starts with 50 when it first comes to the mine
function MN.LadderStockRepair(sv)
  if type(sv) ~= "table" then return end
  if type(sv.ladders) == "table" then cleanStock(sv.ladders); return end
  local hung = MN.LadderCountHung(sv)
  local t = {}
  sv.ladders = t
  if hung <= 0 then return end
  local db = TCF.db
  if type(db) ~= "table" then return end
  -- (every class has a cat in classData from the first login: the cats played are the ones with a trade, and the one
  -- logged in now)
  local n = MN.LADDER_START + hung
  if type(db.classData) == "table" and TCF.TradeClasses then
    for _, cls in ipairs(TCF.TradeClasses(TCF)) do t[cls] = n end
  end
  if type(db.class) == "string" then t[db.class] = n end
end
local defaults0 = MN.SaveDefaults
function MN.SaveDefaults(seed)
  local t = defaults0(seed)
  t.ladders = {}
  return t
end
local repair0 = MN.SaveRepair
function MN.SaveRepair(sv)
  local out = repair0(sv)
  MN.LadderStockRepair(out)
  return out
end

---------------------------------------------------------------- a cat's ladders
local function who(T, class) return class or T.tradeClass or (T.db and T.db.class) or "WARRIOR" end
function TCF:MineLadders(class)
  local sv = self:MineState()
  if type(sv.ladders) ~= "table" then sv.ladders = {} end
  class = who(self, class)
  local n = sv.ladders[class]
  if n == nil then n = MN.LADDER_START; sv.ladders[class] = n end
  return n
end
function TCF:MineLadderAdd(d, class)
  local n = self:MineLadders(class)
  n = max(0, min(MN.LADDER_MAX, n + floor(d)))
  self:MineState().ladders[who(self, class)] = n
  if self.MarkDirty then self:MarkDirty() end
  return n
end
-- what this cat's Bag could make now: ladders, and the material they take
function TCF:MineLadderMakeable()
  local k = MN.LadderKind(self)
  local have = floor(tonumber(self:ProfState().mats[k.mat]) or 0)
  return have * MN.LADDER_PER_MAT, have
end
-- makes ladders from up to nMat of the cat's material -> made, used
function TCF:MineLadderMake(nMat)
  local k = MN.LadderKind(self)
  local mats = self:ProfState().mats
  local have = floor(tonumber(mats[k.mat]) or 0)
  local used = max(0, min(have, floor(nMat or MN.LADDER_AUTO_MAT)))
  if used <= 0 then return 0, 0 end
  mats[k.mat] = have - used
  local made = used * MN.LADDER_PER_MAT
  self:MineLadderAdd(made)
  local sv = self:MineState()
  sv.stats.ladMade = (tonumber(sv.stats.ladMade) or 0) + made
  return made, used
end
-- at least need ladders on hand: when there are fewer, the cat makes 25 from 5 material by itself first -> ok, made, used
function TCF:MineLadderEnsure(need)
  need = need or 1
  local made, used = 0, 0
  if self:MineLadders() < need then
    made, used = self:MineLadderMake(MN.LADDER_AUTO_MAT)
    -- (a need of 2 with 1 on hand and 1 material: the 5 it makes are enough)
  end
  return self:MineLadders() >= need, made, used
end
-- Gilly's trade: 20 Dirt for 5 ladders -> ok[, "dirt"]
function TCF:MineLadderTrade()
  local mats = self:ProfState().mats
  if (tonumber(mats.mn_dirt) or 0) < MN.LADDER_TRADE_DIRT then return false, "dirt" end
  mats.mn_dirt = mats.mn_dirt - MN.LADDER_TRADE_DIRT
  self:MineLadderAdd(MN.LADDER_TRADE_N)
  return true
end

---------------------------------------------------------------- the miner
-- takes need ladders for cells being hung (r, c: where the screen says what happened)
function Miner:TakeLadders(need, r, c)
  if need <= 0 then return true end
  local T = self.T
  local ok, made, used = T:MineLadderEnsure(need)
  if made > 0 then self:Emit("laddermade", r, c, made, used) end
  if not ok then self:Emit("noladders", r, c) return false end
  T:MineLadderAdd(-need)
  return true
end
-- digging up: a ladder in the cell the cat stands in and in the one it climbs into (each that has none yet)
function Miner:HangClimb(r, c)
  local cl = self.claim
  local need = (cl:Ladder(self.r, self.c) and 0 or 1) + (cl:Ladder(r, c) and 0 or 1)
  if not self:TakeLadders(need, r, c) then return false end
  cl:SetLadder(self.r, self.c, true)
  cl:SetLadder(r, c, true)
  return true
end

-- the open cell straight above the cat with no ladder up into it (a climb stopped there when the ladders ran out, or the
-- block was dug with a click): it hangs ladders and climbs in, as digging up does. -> true when it took it on (climbing, or
-- out of ladders again: "noladders"); false when it isn't that cell (a path or a ladder already goes up)
function Miner:ClimbOpen()
  local r, c = self.r - 1, self.c
  local cl = self.claim
  if not self:Passable(r, c) or cl:Ladder(r, c) or cl:Ladder(self.r, self.c) then return false end
  if self:HangClimb(r, c) then self:Walk1(r, c) end
  return true
end

---------------------------------------------------------------- test mode boosts (TestTools.lua)
if TCF.RegisterTestBoost then
  TCF.RegisterTestBoost("Mine", "mineladders100", "Mine: +100 ladders for this cat", function(self)
    self:MineLadderAdd(100)
  end)
  TCF.RegisterTestBoost("Mine", "mineladders0", "Mine: this cat has no ladders and none of its ladder material", function(self)
    self:MineLadderAdd(-self:MineLadders())
    local k = MN.LadderKind(self)
    self:ProfState().mats[k.mat] = 0
  end)
end

---------------------------------------------------------------- the material's tooltips say what it makes for the mine
local uses0 = TCF.MatUses
if uses0 then
  TCF.MatUses = function(self, key, ...)
    local out = uses0(self, key, ...)
    for _, k in pairs(MN.LADDER_KINDS) do
      if k.mat == key then table.insert(out, 1, k.plural .. " for the mine") end
    end
    return out
  end
end

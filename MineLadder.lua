-- TapCatForever: the Fargodeep Claim's Pick Ladder (1.9.0, the endless mine, build step 6; notes/1.9.0/mine_v2_proposal.md
-- section 3, approved_v2.md). Frame-free, like Mine.lua and MineCamp.lua: UI_MineLadder.lua draws what this file decides.
--   Layer Mastery   20 ranks in every layer (the named ones and every Deep), each +0.75% pick power in that layer (+15%
--                   at rank 20). Rank n takes 150 x 1.12 ^ (n - 1) blocks dug in that layer, at most 500 (MN.MASTERY_CAP,
--                   the developer's waits choice): rank 1 150, rank 11 466, ranks 12 to 20 500 each; 7,598 in all.
--                   Ranks 5, 10, 15 and 20 turn the layer's band on the Map bronze, silver, gold and glowing. Counted in db.mine.mastery[layer] (blocks dug there; a filled cell never counts).
--   Depth markers   every 10 new rows (the account's deepest row passing 10, 20, 30 ...): "Row 480: deepest yet.", a
--                   sign on the wall where the cat first got there (db.mine.marks[48] = its column) and on the Map. The
--                   Leaderboard's depth is the deepest row already (MineTrade.lua's TCF:MineLeaderStats).
--   Forge Stars     the Deep Anvil (a camp building, MineData.lua's MN.CAMP, built with Magma Halls goods) reforges every
--                   retired pick three times: star j of pick i takes j times about 10 minutes' worth of that pick's home
--                   stone and its home layer's bars (MN.StarBase: the blocks a later pick digs there in 10 minutes, times
--                   what a block drops), so about 10, 20 and 30 minutes back up there. A project like the camp's builds
--                   ("s:i:j", handed in in parts by any cat). Each star
--                   is +1% pick power everywhere, up to +20% (20 stars); after that every 3 stars unlock a pick finish
--                   (Ember Edge at 23 stars, Frost Edge at 26 ... then the list comes round again with a numeral), a look
--                   drawn on the pick. db.mine.stars[i] = stars of pick i; db.mine.finish = the finish worn (0: none).
--   Ore sight       the Assay Office's three levels (MN.CAMP, Magma Halls and Molten Core goods): ore glints 1, 2, then 3
--                   cells past the lamp's light (UI_Mine.lua draws it; the rules are the light radius plus the rank).
-- There is no timer, energy, hazard or daily cap here: everything is paid with what is dug, once.
--   MN.LayerMastery(sv, L) -> rank, blocks, into the next rank, that rank's blocks    MN.MasteryMult(sv, L)
--   MN.StarTotal(sv)  MN.StarMult(sv)  MN.StarDef(i, j)  MN.NextStar(sv, from)  MN.Finish(n)  MN.FinishesUnlocked(total)
--   MN.SightRank(sv)  MN.NextMarker(sv)  Miner:Deeper(old, new) (Mine.lua's Arrive calls it)
local ADDON, TCF = ...
local MN = TCF.MINE
local floor, min, max, ceil = math.floor, math.min, math.max, math.ceil

---------------------------------------------------------------- Layer Mastery (proposal 3.1)
MN.MASTERY_RANKS, MN.MASTERY_BASE, MN.MASTERY_GROW, MN.MASTERY_POWER = 20, 150, 1.12, 0.0075
-- (the developer's waits choice, "Smooth it out", notes/1.9.0/mine.md) no rank takes more than MN.MASTERY_CAP blocks: the
-- top ranks took up to 1,293, and late in a stretch, where the bot digs the hard layer under its pick's home at about 8
-- to 10 blocks a minute, one rank was the only thing left to finish for 66 to 82 minutes. With 500 the longest wait
-- after the Shadowforge Pick is 52 to 62 minutes on bot seeds 1 to 6 (tools/mine_sim.py, the typical player, 150 hours,
-- the bot staying 10 minutes in a layer); 400 and 450 left the home layer Mastered sooner, and its stone was then dug
-- with nothing to finish (450: up to 81 minutes). Ranks alone cannot close the gap: notes/1.9.0/mine.md
MN.MASTERY_CAP = 500
-- the blocks rank n takes, and the blocks in all for rank n (made once; MN.MasteryBuild makes them again)
MN.MASTERY_NEED, MN.MASTERY_AT = {}, {}
local RANK_AT = {}   -- blocks in all -> the rank reached right there (a rank-up is one lookup a block)
function MN.MasteryBuild()
  local all = 0
  for k in pairs(RANK_AT) do RANK_AT[k] = nil end
  for n = 1, MN.MASTERY_RANKS do
    local need = floor(min(MN.MASTERY_CAP, MN.MASTERY_BASE * MN.MASTERY_GROW ^ (n - 1)) + 0.5)
    all = all + need
    MN.MASTERY_NEED[n], MN.MASTERY_AT[n] = need, all
    RANK_AT[all] = n
  end
end
MN.MasteryBuild()
-- the Map band's medal by rank: 0 none, 1 bronze (5), 2 silver (10), 3 gold (15), 4 glowing (20)
MN.MASTERY_MEDAL_AT = { 5, 10, 15, 20 }
MN.MASTERY_MEDAL_NAMES = { "bronze", "silver", "gold", "glowing" }
function MN.MasteryMedal(rank)
  local k = 0
  for i, at in ipairs(MN.MASTERY_MEDAL_AT) do if rank >= at then k = i end end
  return k
end
-- the blocks dug in layer L that count toward its Mastery
function MN.MasteryBlocks(sv, L)
  local t = type(sv) == "table" and sv.mastery
  return type(t) == "table" and tonumber(t[L]) or 0
end
-- the rank a count of blocks gives
function MN.MasteryRankOf(blocks)
  local AT = MN.MASTERY_AT
  if blocks < AT[1] then return 0 end
  if blocks >= AT[MN.MASTERY_RANKS] then return MN.MASTERY_RANKS end
  local r = 0
  for n = 1, MN.MASTERY_RANKS do if blocks >= AT[n] then r = n else break end end
  return r
end
-- layer L's Mastery: rank, blocks, blocks into the next rank, the blocks that rank takes (0 at rank 20)
function MN.LayerMastery(sv, L)
  local blocks = MN.MasteryBlocks(sv, L)
  local rank = MN.MasteryRankOf(blocks)
  if rank >= MN.MASTERY_RANKS then return rank, blocks, 0, 0 end
  local from = rank > 0 and MN.MASTERY_AT[rank] or 0
  return rank, blocks, blocks - from, MN.MASTERY_NEED[rank + 1]
end
-- the power layer L's Mastery gives (x the pick's power there)
function MN.MasteryMult(sv, L)
  local blocks = MN.MasteryBlocks(sv, L)
  if blocks < MN.MASTERY_AT[1] then return 1 end
  return 1 + MN.MASTERY_POWER * MN.MasteryRankOf(blocks)
end
-- "Crystal Hollows", "Obsidian Deeps II", "Blackrock Depths": the name a layer's Mastery goes by
function MN.MasteryName(L)
  local lay = MN.Layer(L)
  if not lay then return "" end
  return lay.deep and lay.name or (lay.short or lay.name)
end
-- one more block dug in layer L (Mine.lua's Break). -> the rank reached by it (nil: none)
function MN.AddMastery(sv, L)
  if type(L) ~= "number" or L < 1 then return nil end
  local t = sv.mastery
  if type(t) ~= "table" then t = {}; sv.mastery = t end
  local n = (tonumber(t[L]) or 0) + 1
  t[L] = n
  return RANK_AT[n]
end

---------------------------------------------------------------- Forge Stars and the Deep Anvil (proposal 3.1, 3.3)
MN.STARS_PER_PICK, MN.STAR_POWER, MN.STAR_CAP, MN.STAR_FINISH_EVERY = 3, 0.01, 20, 3
-- What a star costs (proposal 3.1: about 10, 20 and 30 minutes of digging in the old pick's home layer). Star 1 is the
-- goods the blocks dug there in MN.STAR_MINUTES drop: the pick that reforges it (the next pick, and at least the
-- Shadowforge Pick, MN.STAR_BY_PICK: the Deep Anvil opens after it) digs a block in 0.39 s a swing plus 0.28 s (the
-- proposal's timing, fitted to the bot), with no Whetstone, Mastery or stars (those only make it quicker). A block
-- drops MN.STAR_STONE_PER (the Copper Seams' Rough Stone is rarer, MN.STAR_STONE_AT) of the home stone and
-- MN.STAR_ORE_PER of the ore that makes the home bars (one ore a bar), as measured in every home layer and the first
-- Deeps (test_mine_ladder.py measures them again). Star j takes j times star 1.
MN.STAR_MINUTES, MN.STAR_BY_PICK, MN.STAR_SWING_S, MN.STAR_BLOCK_S = 10, 6, 0.39, 0.28
MN.STAR_STONE_PER, MN.STAR_ORE_PER, MN.STAR_STONE_AT = 0.85, 0.09, { [2] = 0.25 }
-- the bars of each named layer a retired pick's stars take (the home layer's: a Deep's own bars below the Molten Core).
-- Blackrock Depths has no bars of its own: its Dark Iron Ore (dug) is what the Shadowforge Pick was made from.
MN.STAR_BAR_OF = { [1] = "mn_bar_copper", [2] = "mn_bar_copper", [3] = "mn_bar_tin", [4] = "mn_bar_iron", [5] = "mn_bar_mithril",
  [6] = "mn_bar_thorium", [7] = "mn_darkiron", [8] = "mn_bar_sulfuron", [9] = "mn_bar_elementium" }
function MN.StarBarOf(L)
  if L > MN.NAMED then return MN.DeepMatKey(L - MN.NAMED, "bar") end
  return MN.STAR_BAR_OF[L] or "mn_bar_copper"
end
-- the pick that reforges pick i's stars (the next one, at least the Shadowforge Pick)
function MN.StarPicker(i) return max(i + 1, MN.STAR_BY_PICK) end
-- the swings a block of pick i's home layer takes (its middle row, one block in ten ore) with the pick that reforges it
function MN.StarSwings(i)
  local p = MN.Pick(i)
  if not p then return 1 end
  local lay = MN.Layer(p.home)
  local H = MN.LayerH(p.home, floor((lay.top + lay.bottom) / 2))
  local power = MN.Power(MN.StarPicker(i), 0)
  return 0.9 * MN.Hits(H, power) + 0.1 * MN.Hits(MN.N.ORE_H * H, power)
end
local function tidy(n)
  if n < 100 then return max(5, floor(n / 5 + 0.5) * 5) end
  return floor(n / 10 + 0.5) * 10
end
-- star 1 of pick i: its stone, its bars, and the blocks of its home layer they are worth
function MN.StarBase(i)
  local p = MN.Pick(i)
  if not p then return nil end
  local blocks = MN.STAR_MINUTES * 60 / (MN.STAR_SWING_S * MN.StarSwings(i) + MN.STAR_BLOCK_S)
  return tidy(blocks * (MN.STAR_STONE_AT[p.home] or MN.STAR_STONE_PER)), tidy(blocks * MN.STAR_ORE_PER), blocks
end
-- star j (1 to 3) of pick i: the project (made when first asked for, kept like the Deep picks' projects)
local starCache, starN = {}, 0
function MN.StarDef(i, j)
  i, j = tonumber(i), tonumber(j)
  if not i or not j or i ~= floor(i) or j ~= floor(j) or j < 1 or j > MN.STARS_PER_PICK then return nil end
  local p = MN.Pick(i)
  if not p then return nil end
  local key = i * 4 + j
  local def = starCache[key]
  if def and def.pickName == p.name then return def end
  if starN >= 512 then starCache, starN = {}, 0 end
  local L = p.home
  local stone, bars = MN.StarBase(i)
  def = { pkey = "s:" .. i .. ":" .. j, kind = "star", pick = i, star = j, pickName = p.name,
    name = string.format("Forge Star %d of the %s", j, p.name),
    cost = { [p.stone] = stone * j, [MN.StarBarOf(L)] = bars * j } }
  starCache[key] = def
  starN = starN + 1
  return def
end
-- the stars pick i has
function MN.Stars(sv, i)
  local t = type(sv) == "table" and sv.stars
  return type(t) == "table" and min(MN.STARS_PER_PICK, max(0, floor(tonumber(t[i]) or 0))) or 0
end
-- the stars in all (kept until the camp changes: TCF.mineCampRev counts every star made)
local totSv, totRev, totN = nil, nil, 0
function MN.StarTotal(sv)
  local rev = TCF.mineCampRev or 0
  if sv == totSv and rev == totRev then return totN end
  local n = 0
  local t = type(sv) == "table" and sv.stars
  if type(t) == "table" then
    for _, k in pairs(t) do n = n + min(MN.STARS_PER_PICK, max(0, floor(tonumber(k) or 0))) end
  end
  totSv, totRev, totN = sv, rev, n
  return n
end
-- the power the stars give (x the pick's power, everywhere)
function MN.StarMult(sv) return 1 + MN.STAR_POWER * min(MN.STAR_CAP, MN.StarTotal(sv)) end
-- the next retired pick with a star still to reforge, from pick `from` on (round to the first): index, its next star
function MN.NextStar(sv, from)
  local _, cur = MN.PickOf(sv)
  if cur <= 1 then return nil end
  from = max(1, min(cur - 1, floor(tonumber(from) or 1)))
  for k = 0, cur - 2 do
    local i = (from - 1 + k) % (cur - 1) + 1
    local s = MN.Stars(sv, i)
    if s < MN.STARS_PER_PICK then return i, s + 1 end
  end
  return nil
end
-- the stars still to reforge on the picks retired so far
function MN.StarsLeft(sv)
  local _, cur = MN.PickOf(sv)
  local n = 0
  for i = 1, cur - 1 do n = n + MN.STARS_PER_PICK - MN.Stars(sv, i) end
  return n
end
-- MineCamp.lua's MN.Project asks this for a star: why (nil when it can be worked on, "done", or a sentence)
function MN.StarWhy(sv, def)
  if MN.Stars(sv, def.pick) >= def.star then return "done" end
  local _, cur = MN.PickOf(sv)
  if cur <= def.pick then return "Reforged once you make a better pick than the " .. def.pickName .. "." end
  if MN.CampLevel(sv, "anvil") < 1 then
    if not MN.CampOpen(sv, "anvil") then return "Reforged at the Deep Anvil, which your camp can build later on." end
    return "Reforged at the Deep Anvil. Build it first (the Build tab)."
  end
  if MN.Stars(sv, def.pick) < def.star - 1 then return "Star " .. (def.star - 1) .. " first." end
  return nil
end
-- MineCamp.lua's finish(): the star is made. -> the text for the chat line
function MN.StarMade(T, sv, def)
  if type(sv.stars) ~= "table" then sv.stars = {} end
  local before = MN.FinishesUnlocked(MN.StarTotal(sv))
  sv.stars[def.pick] = max(MN.Stars(sv, def.pick), def.star)
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  local total = MN.StarTotal(sv)
  local say = string.format("The Deep Anvil reforged the %s: Forge Star %d of %d. Forge Stars: %d, pick power +%d%%%s.", def.pickName,
    def.star, MN.STARS_PER_PICK, total, min(MN.STAR_CAP, total), total >= MN.STAR_CAP and " (full)" or "")
  local after = MN.FinishesUnlocked(total)
  if after > before then
    say = say .. string.format(" A new pick finish: %s. Choose it on the Pick Ladder.", MN.Finish(after).name)
    -- the first finish is put on at once
    if sv.finish == nil or sv.finish == 0 then sv.finish = after end
  end
  return say
end

---------------------------------------------------------------- pick finishes (proposal 3.1: drawn on the pick)
-- edge: the colour along the pick head's edge; mark: a pattern on the head ("runes" or "stars"); head: the head's own
-- colour (nil: the pick's); cycle: the edge goes round the colours. From the second time round a finish takes a numeral
-- and glows brighter.
MN.FINISHES = {
  { key = "ember", name = "Ember Edge", edge = { 1, 0.45, 0.1 } },
  { key = "frost", name = "Frost Edge", edge = { 0.55, 0.85, 1 } },
  { key = "runed", name = "Runed", edge = { 0.35, 0.55, 1 }, mark = "runes", markCol = { 0.45, 0.75, 1 } },
  { key = "gilded", name = "Gilded", edge = { 1, 0.85, 0.4 }, head = { 1, 0.8, 0.35 } },
  { key = "starlit", name = "Starlit", edge = { 0.8, 0.82, 1 }, mark = "stars", markCol = { 1, 1, 0.85 } },
  { key = "verdant", name = "Verdant", edge = { 0.45, 1, 0.45 }, mark = "runes", markCol = { 0.55, 1, 0.5 } },
  { key = "shadow", name = "Shadowsteel", edge = { 0.6, 0.3, 1 }, head = { 0.42, 0.36, 0.55 } },
  { key = "storm", name = "Stormforged", edge = { 0.5, 0.7, 1 }, mark = "stars", markCol = { 0.6, 0.85, 1 } },
  { key = "blood", name = "Bloodforged", edge = { 1, 0.2, 0.25 }, mark = "runes", markCol = { 1, 0.35, 0.3 } },
  { key = "prism", name = "Prismatic", edge = { 1, 1, 1 }, cycle = true },
}
local finishCache = {}
-- finish n (1, 2, ...): the list, then round again with a numeral ("Ember Edge II")
function MN.Finish(n)
  n = floor(tonumber(n) or 0)
  if n < 1 then return nil end
  local f = finishCache[n]
  if f then return f end
  local base = MN.FINISHES[(n - 1) % #MN.FINISHES + 1]
  local round = floor((n - 1) / #MN.FINISHES) + 1
  f = { n = n, key = base.key, name = base.name .. MN.Numeral(round), edge = base.edge, mark = base.mark, markCol = base.markCol,
    head = base.head, cycle = base.cycle, round = round, glow = min(1, 0.55 + 0.15 * (round - 1)) }
  if n <= 256 then finishCache[n] = f end
  return f
end
-- how many finishes a star count unlocks (one at 23 stars, then every 3)
function MN.FinishesUnlocked(total)
  return max(0, floor(((tonumber(total) or 0) - MN.STAR_CAP) / MN.STAR_FINISH_EVERY))
end
-- the stars the next finish comes at
function MN.NextFinishAt(total) return MN.STAR_CAP + MN.STAR_FINISH_EVERY * (MN.FinishesUnlocked(total) + 1) end
-- the finish the pick wears (nil: none). (v2, step 7) sv.finish is a star finish's number, or "j:<page>": the finish a
-- Claim Journal page's third full set gives (MineJournal.lua)
function MN.WornFinish(sv)
  local f = type(sv) == "table" and sv.finish
  if type(f) == "string" then
    return MN.JournalFinishOk and MN.JournalFinishOk(sv, f) and MN.JournalFinishDef(f) or nil
  end
  local n = floor(tonumber(f) or 0)
  if n < 1 or n > MN.FinishesUnlocked(MN.StarTotal(sv)) then return nil end
  return MN.Finish(n)
end
-- the finishes the account can wear: the star finishes' count, and the Journal's (fills list with their keys)
local JF = {}
function MN.FinishesAll(sv)
  local stars = MN.FinishesUnlocked(MN.StarTotal(sv))
  local nj = MN.JournalFinishes and MN.JournalFinishes(sv, JF) or 0
  return stars, nj, JF
end
-- wears the next unlocked finish (the star finishes, then the Journal's, after the last: none) -> the finish (nil: none)
function TCF:MineNextFinish()
  local sv = self:MineState()
  local have, nj, list = MN.FinishesAll(sv)
  if have + nj < 1 then return nil end
  -- where the worn one is in the whole list (0: none)
  local at = 0
  local f = sv.finish
  if type(f) == "string" then
    for k = 1, nj do if list[k] == f then at = have + k end end
  else
    at = min(have, max(0, floor(tonumber(f) or 0)))
  end
  local n = at + 1
  if n > have + nj then n = 0 end
  if n == 0 then sv.finish = 0 elseif n <= have then sv.finish = n else sv.finish = list[n - have] end
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  if self.MarkDirty then self:MarkDirty() end
  return MN.WornFinish(sv)
end

---------------------------------------------------------------- ore sight (the Assay Office)
function MN.SightRank(sv) return MN.CampLevel(sv, "assay") end

---------------------------------------------------------------- depth markers (proposal 3.1)
MN.MARK_ROWS = 10     -- a marker every 10 rows
MN.MARK_JUMP = 64     -- a jump deeper than this many markers at once (a test boost) leaves signs only on the last ones
MN.MARK_FILL = 1024   -- a save from before the markers gets this many at most, the deepest (MN.LadderRepair)
-- the next marker under the account's deepest row: its row, and the rows to go
function MN.NextMarker(sv)
  local deep = type(sv) == "table" and type(sv.stats) == "table" and tonumber(sv.stats.deepest) or -1
  local row = (floor(max(0, deep) / MN.MARK_ROWS) + 1) * MN.MARK_ROWS
  return row, row - max(0, deep)
end
-- the column of row r's marker sign (nil: none)
function MN.MarkerAt(sv, r)
  if r < MN.MARK_ROWS or r % MN.MARK_ROWS ~= 0 then return nil end
  local t = type(sv) == "table" and sv.marks
  return type(t) == "table" and tonumber(t[r / MN.MARK_ROWS]) or nil
end

---------------------------------------------------------------- the miner (Mine.lua calls these)
local Miner = MN.Miner
-- the account's deepest row went from old to new: a marker for every 10 rows passed (the deepest one is told)
function Miner:Deeper(old, new)
  local sv = self.sv
  local a = floor(max(0, old) / MN.MARK_ROWS) + 1
  local b = floor(new / MN.MARK_ROWS)
  if b < a or b < 1 then return end
  a = max(a, b - MN.MARK_JUMP + 1)
  local t = sv.marks
  if type(t) ~= "table" then t = {}; sv.marks = t end
  for n = a, b do if t[n] == nil then t[n] = self.c end end
  self:Emit("marker", b * MN.MARK_ROWS, self.c, b * MN.MARK_ROWS)
end
-- a block dug in layer L (not a filled cell): its Mastery, and a new rank told
function Miner:Mastered(L, r, c)
  local rank = MN.AddMastery(self.sv, L)
  if not rank then return end
  self:Emit("mastery", r, c, L, rank)
  local T = self.T
  if T.Print then
    local medal = MN.MASTERY_MEDAL_AT[MN.MasteryMedal(rank)] == rank and MN.MASTERY_MEDAL_NAMES[MN.MasteryMedal(rank)]
    T:Print(string.format("%s Mastery %d: pick power +%s%% there.%s", MN.MasteryName(L), rank,
      (string.format("%.2f", MN.MASTERY_POWER * 100 * rank):gsub("0+$", ""):gsub("%.$", "")),
      medal and (" Its band on the Map turns " .. medal .. ".") or ""), medal and true or nil)
  end
end
-- the light's reach for ore sight: the lamp's radius plus the Assay Office's rank
function Miner:SightRadius() return self:LightRadius() + MN.SightRank(self.sv) end

---------------------------------------------------------------- the save (MineSave.lua calls these)
function MN.LadderDefaults(sv)
  sv.mastery, sv.stars, sv.marks = {}, {}, {}
end
local function cleanCounts(t, keyOk, hi)
  for k, v in pairs(t) do
    v = tonumber(v)
    if type(k) ~= "number" or k ~= floor(k) or not keyOk(k) or not v or v ~= v or v <= 0 then t[k] = nil
    else t[k] = min(hi, floor(v)) end
  end
end
function MN.LadderRepair(sv)
  local m = type(sv.mastery) == "table" and sv.mastery or {}
  sv.mastery = m
  cleanCounts(m, function(L) return L >= 1 and L <= MN.NAMED + MN.DEEP_LAST end, 1e12)
  local s = type(sv.stars) == "table" and sv.stars or {}
  sv.stars = s
  cleanCounts(s, function(i) return i >= 1 and i <= MN.PICK_MAX end, MN.STARS_PER_PICK)
  local legacy = sv.marks == nil
  local mk = type(sv.marks) == "table" and sv.marks or {}
  sv.marks = mk
  local nMax = floor(MN.KEY_ROW_MAX / MN.MARK_ROWS)
  for n, c in pairs(mk) do
    c = tonumber(c)
    if type(n) ~= "number" or n ~= floor(n) or n < 1 or n > nMax or not c or c ~= c or c ~= floor(c)
      or c < MN.KEY_COL_MIN or c > MN.KEY_COL_MAX then mk[n] = nil else mk[n] = c end
  end
  -- (step 6 review) a save from before the markers: the rows it already reached get theirs once, in the cat's column
  -- (where it first got there is not known), the deepest MN.MARK_FILL of them
  if legacy then
    local deep = type(sv.stats) == "table" and tonumber(sv.stats.deepest) or -1
    local b = min(nMax, floor(max(0, deep) / MN.MARK_ROWS))
    local c = type(sv.pos) == "table" and tonumber(sv.pos[2]) or 0
    if c ~= c then c = 0 end
    c = max(MN.KEY_COL_MIN, min(MN.KEY_COL_MAX, floor(c)))
    for n = max(1, b - MN.MARK_FILL + 1), b do mk[n] = c end
  end
  -- (v2, step 7) a Claim Journal finish ("j:<page>") is checked by MN.JournalRepair, which runs after this
  local f = tonumber(sv.finish)
  if type(sv.finish) == "string" and sv.finish:find("^j:") then
  elseif not f or f ~= f or f < 1 then sv.finish = nil else sv.finish = floor(min(f, 1e6)) end
  totSv = nil
end

---------------------------------------------------------------- test mode boosts (TestTools.lua)
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  local function bump() TCF.mineCampRev = (TCF.mineCampRev or 0) + 1 end
  local function layerHere(self)
    local m = self:Miner()
    return m.r >= 0 and m.claim:LayerAt(m.r, m.c) or 1, m
  end
  R("Mine", "minemastery5", "Mine: +5 Mastery ranks in this layer", function(self)
    local L = layerHere(self)
    local sv = self:MineState()
    local rank = MN.MasteryRankOf(MN.MasteryBlocks(sv, L))
    if rank >= MN.MASTERY_RANKS then return false end
    sv.mastery[L] = MN.MASTERY_AT[min(MN.MASTERY_RANKS, rank + 5)]
    bump()
  end)
  R("Mine", "minemasteryall", "Mine: Mastery 20 in every layer reached", function(self)
    local sv = self:MineState()
    for L = 1, MN.ReachedMax(sv) do if sv.reached[L] then sv.mastery[L] = MN.MASTERY_AT[MN.MASTERY_RANKS] end end
    bump()
  end)
  R("Mine", "minemasteryreset", "Mine: reset Layer Mastery", function(self)
    self:MineState().mastery = {}
    bump()
  end)
  R("Mine", "mineanvil", "Mine: build the Deep Anvil and the Assay Office", function(self)
    local sv = self:MineState()
    sv.camp.anvil, sv.camp.assay = 1, 3
    bump()
  end)
  R("Mine", "minestarsall", "Mine: every Forge Star of your old picks", function(self)
    local sv = self:MineState()
    local _, cur = MN.PickOf(sv)
    if cur <= 1 then return false end
    for i = 1, cur - 1 do sv.stars[i] = MN.STARS_PER_PICK end
    bump()
  end)
  -- (stars on picks not made yet count too: a quick way to see the finishes)
  R("Mine", "minestars50", "Mine: 51 Forge Stars (the first ten pick finishes)", function(self)
    local sv = self:MineState()
    for i = 1, 17 do sv.stars[i] = MN.STARS_PER_PICK end
    bump()
  end)
  R("Mine", "minefinishnext", "Mine: wear the next pick finish", function(self)
    if not self:MineNextFinish() and MN.FinishesUnlocked(MN.StarTotal(self:MineState())) < 1 then return false end
  end)
  R("Mine", "minestarsreset", "Mine: reset the Forge Stars and pick finishes", function(self)
    local sv = self:MineState()
    sv.stars, sv.finish = {}, nil
    for pkey in pairs(sv.paid) do if pkey:sub(1, 2) == "s:" then sv.paid[pkey] = nil end end
    bump()
  end)
  R("Mine", "mineassayreset", "Mine: take down the Deep Anvil and the Assay Office", function(self)
    local sv = self:MineState()
    sv.camp.anvil, sv.camp.assay = 0, 0
    bump()
  end)
  R("Mine", "minemarkreset", "Mine: reset the depth markers (deepest back to the cat's row)", function(self)
    local sv = self:MineState()
    local m = self:Miner()
    sv.marks = {}
    sv.stats.deepest = m.r
    bump()
  end)
end

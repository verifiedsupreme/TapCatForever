-- TapCatForever: Gilly, the Claim Trader (1.9.1, the mine redesign M3; notes/1.9.1/mine_redesign.md). Frame-free: what her
-- card says and does. UI_MineGilly.lua draws her stall, her card, the trip up and the one-time card that says she is new.
--   Her stall stands just east of the mine mouth (MN.GILLY_COL) from the first minute; Go up (Miner:GoUp, Mine.lua) brings
--   the cat to MN.GILLY_STAND in front of it, at once.
--   Sell: every mine good, priced as before (MineTrade.lua). A row's Keep is the player's own (TCF:MineKeep) or, until they
--     set one, what the next pick and each upgrade's next rank still need, down to the ore for their bars, and 20 Dirt to
--     fill holes (TCF:MineKeepNeeds). Sell all leftovers never sells those: it keeps what the whole game asks for.
--   Picks and upgrades: the next pick's cost down to the ore (MN.ProjectNeeds), where each good is found (MN.GoodWhere), and
--     Smelt and make (TCF:MineSmeltAndMake, MineCamp.lua).
--   What the mine gives: MN.GivesLines.
--   The one-time card: an account that dug before 1.9.1 hears once that picks and selling moved to Gilly (MN.GillyMovedDue).
local ADDON, TCF = ...
local MN = TCF.MINE
local floor, min, max = math.floor, math.min, math.max

local function sv0(T)
  local sv = T.db and T.db.mine
  return type(sv) == "table" and sv or nil
end

---------------------------------------------------------------- where a good comes from
-- a layer in a short line: "the Copper Seams", "Uldaman", "Deep 3"
MN.WHERE_NAME = { topsoil = "the Topsoil", copper = "the Copper Seams", deadmines = "the Deadmines",
                  silverstream = "the Silver Stream", uldaman = "Uldaman", cauldron = "the Cauldron", brd = "Blackrock Depths",
                  magma = "the Magma Halls", moltencore = "the Molten Core" }
function MN.WhereName(L)
  local lay = MN.Layer(L)
  if not lay then return "" end
  if lay.deep then return "Deep " .. TCF.Commas(lay.deep) end
  return MN.WHERE_NAME[lay.key] or lay.short or lay.name
end
-- "1 Copper Ore (dug) and 1 Tin Ore (dug) make 2 Bronze Bars" (made once a recipe)
local ROWS = {}
function MN.RefineHow(r)
  if r.howLong then return r.howLong end
  local n = MN.CostRows(r.ins, ROWS)
  local parts = {}
  local coal
  for i = 1, n do
    local row = ROWS[i]
    local t = TCF.Commas(row[2]) .. " " .. MN.MatName(row[1], row[2])
    if row[1] == "mn_coal" then coal = t else parts[#parts + 1] = t end
  end
  if coal then parts[#parts + 1] = coal end
  local one = n == 1 and ROWS[1][2] == 1
  r.howLong = MN.JoinAnd(parts) .. (one and " makes " or " make ") .. r.n .. " " .. MN.MatName(r.out, r.n)
  return r.howLong
end
-- where a good is found or made, one short line:
--   "Dug in the Copper Seams and the Deadmines, most in the Deadmines", "Dug in the Topsoil",
--   "Made at the Clay Furnace: 1 Copper Ore (dug) and 1 Tin Ore (dug) make 2 Bronze Bars", "Dug in Deep 3"
MN.WHERE_SHARE = 0.25   -- a layer is named when it gives at least this share of the best layer's
local WL = {}
function MN.GoodWhere(key)
  local r = MN.RefineFor(key)
  if r then
    local at = MN.LevelName(r.station, r.lvl)
    if at == "" then at = "the camp" end
    return "Made at " .. at .. ": " .. MN.RefineHow(r)
  end
  local t = MN.GOOD_SCORE[key]
  if t then
    local best, bL = 0, nil
    for L, x in pairs(t) do if x > best then best, bL = x, L end end
    local n = 0
    for L = 1, #MN.LAYERS do
      if t[L] and t[L] >= best * MN.WHERE_SHARE then n = n + 1; WL[n] = MN.WhereName(L) end
    end
    for i = n + 1, #WL do WL[i] = nil end
    if n <= 1 then return "Dug in " .. MN.WhereName(bL) end
    -- the most first, then the others: "Dug mostly in the Copper Seams, also in the Topsoil and the Deadmines"
    local k = 0
    for i = 1, n do
      if WL[i] ~= MN.WhereName(bL) then k = k + 1; WL[k] = WL[i] end
    end
    for i = k + 1, n do WL[i] = nil end
    if k > 2 then return string.format("Dug mostly in %s, also in %s and deeper", MN.WhereName(bL), WL[1]) end
    return string.format("Dug mostly in %s, also in %s", MN.WhereName(bL), MN.JoinAnd(WL, k))
  end
  local L = MN.GoodLayer and MN.GoodLayer(key)
  if L then return "Dug in " .. MN.WhereName(L) end
  local m = TCF.MAT_BY_KEY and TCF.MAT_BY_KEY[key]
  if m and m.prof ~= "mine" then return "From your professions" end
  return ""
end

---------------------------------------------------------------- the Keep amounts Gilly starts from
-- what the next pick and each upgrade line's next rank still need, with the goods that make what is short (key -> n, a
-- reused table), and what each is kept for (key -> the project's name). 20 Dirt to fill holes (MN.KEEP_DEFAULT) on top.
local KEEP, KEEPWHY = {}, {}
local function addNeeds(T, sv, mats, pkey, name)
  local def, why = MN.Project(sv, pkey)
  if not def or why == "done" then return end
  for k, n in pairs(MN.ProjectNeeds(sv, mats, pkey)) do
    if MN.MAT[k] or MN.DeepOf(k) then
      KEEP[k] = (KEEP[k] or 0) + n
      if not KEEPWHY[k] then KEEPWHY[k] = name end
    end
  end
end
function TCF:MineKeepNeeds()
  for k in pairs(KEEP) do KEEP[k] = nil end
  for k in pairs(KEEPWHY) do KEEPWHY[k] = nil end
  local sv = sv0(self)
  if sv then
    local mats = self:ProfState().mats
    local _, cur = MN.PickOf(sv)
    local np = MN.Pick(cur + 1)
    if np then addNeeds(self, sv, mats, np.pkey, np.name) end
    for _, u in ipairs(MN.UPGRADES) do
      local rank = MN.RankOf(sv, u.key)
      if rank < u.ranks then addNeeds(self, sv, mats, u.pkeys[rank + 1], u.name) end
    end
    -- (1.9.1 review) and the goal card's goal (a camp building, or the Clay Furnace for First steps), so a row's Sell never
    -- sells what the goal card is counting; a Keep the player sets still wins
    local gkey, gname
    if MN.FirstActive and MN.FirstActive(sv) then
      local lv = MN.CAMP_BY_KEY.smelter.levels[1]
      gkey, gname = lv.pkey, lv.name
    elseif MN.NextGoal then
      local name, _, _, _, pkey = MN.NextGoal(sv)
      gkey, gname = pkey, name
    end
    if gkey and not (np and gkey == np.pkey) then addNeeds(self, sv, mats, gkey, gname) end
  end
  for k, n in pairs(MN.KEEP_DEFAULT) do
    if (KEEP[k] or 0) < n then KEEP[k] = n; KEEPWHY[k] = "holes" end
  end
  return KEEP, KEEPWHY
end
-- a good's Keep on Gilly's card: n, what it is kept for (a pick or upgrade's name, "holes" for Dirt, nil), and whether the
-- player set it. keep, why: TCF:MineKeepNeeds's tables (worked out once for a whole list)
function TCF:MineKeepNow(key, keep, why)
  local own = self:MineKeep(key)
  if own then return own, nil, true end
  if not keep then keep, why = self:MineKeepNeeds() end
  return floor(keep[key] or 0), why and why[key], false
end
-- how many Sell on a row sells now: all but its Keep
function TCF:MineSellCount(key, keep, why)
  local n = self:MineKeepNow(key, keep, why)
  local have = floor(tonumber(self:ProfState().mats[key]) or 0)
  return max(0, have - n)
end
-- sells a row on Gilly's card: everything but its Keep. -> gold, sold
function TCF:MineGillySell(key)
  local keep = self:MineKeepNow(key)
  return self:MineSellGood(key, keep)
end
-- (the purse over her stall) the cat carries something Sell all leftovers would sell
function TCF:MineGillyBuys()
  if not sv0(self) then return false end
  local n = self:MineLeftoverPreview()
  return n > 0
end

---------------------------------------------------------------- what the mine gives (her third page)
-- { title, text } lines, worked out when the page opens
local GIVES = {}
local function line(i, title, text)
  local g = GIVES[i] or {}
  GIVES[i] = g
  g[1], g[2] = title, text
end
function MN.GivesLines(T, sv)
  local p, cur = MN.PickOf(sv)
  local np = MN.Pick(cur + 1)
  local n = 0
  n = n + 1
  -- (final review) the powers as every other screen writes them (commas past 1,000), the pick's own: the side panel's has
  -- the Whetstone, the Forge Stars and the layer's Mastery on top
  line(n, "Better picks", np and string.format("Each pick breaks rock in fewer swings. Yours is the %s, power %s on its own. Next: the %s, power %s, made from what you dig.",
    p.name, MN.PowerShort(p.power), np.name, MN.PowerShort(np.power)) or string.format("Yours is the %s.", p.name))
  -- (1.9.1, M6) the town bonus: every cat's professions earn more Trade Gold as the camp grows (MineStops.lua)
  local st = MN.TownStage(sv)
  local t = MN.TOWN[st]
  local nextLine = MN.TownNextLine(sv, st <= 1)
  local town
  if st <= 1 then
    town = string.format("As your camp grows into a town, every cat's professions earn more Trade Gold: Hamlet +%d%%, Claim Town +%d%%, Boomtown +%d%%, Deep City +%d%%. %s",
      MN.TOWN[2].bonus, MN.TOWN[3].bonus, MN.TOWN[4].bonus, MN.TOWN[5].bonus, nextLine or "")
  else
    town = string.format("Your %s gives every cat's professions %d%% more Trade Gold (not your sales to Gilly). %s", t.name, t.bonus,
      nextLine or "It has grown as far as it goes.")
  end
  n = n + 1; line(n, st <= 1 and "Town bonus" or string.format("Town bonus: +%d%% Trade Gold", t.bonus), town)
  -- the ties with the professions, each where the player meets it (each section keeps to two lines)
  local swing
  if T.MainProf and T:MainProf() == "mining" then
    local cl = TCF.CLASS_BY_KEY and TCF.CLASS_BY_KEY[T.db and T.db.class]
    swing = string.format("Your %s swings 10%% faster here.", cl and cl.name or "cat")
  else swing = "Warriors and Paladins swing 10% faster here." end
  n = n + 1; line(n, "Your professions", "Recipes with mine goods wear a pick badge in your crafting lists and the cooking pot. Rock Salt counts as Mild Spices. " .. swing)
  n = n + 1; line(n, "Quests and orders", "Daily quests, the weekly Claim Foreman, Commissions' Building materials and guild work orders ask for mine goods. Selling all leftovers keeps what they ask for.")
  n = n + 1; line(n, "Trade Gold", "Gilly pays more for deeper goods, and her prices grow with your professions' income. Trade Gold builds your camp, makes upgrades and hires diggers.")
  -- TapCoins: the next layer's, or the ones waiting for a pick
  local wL, wCoins, wPick = T:MineLayerCoinsWaiting()
  local coins
  if wL then
    coins = string.format("The first time your account reaches a layer. %s TapCoins for %s wait for the %s.", TCF.Commas(wCoins), MN.WhereName(wL), wPick.name)
  else
    local L = MN.ReachedMax(sv) + 1
    local due = MN.Layer(L) and TCF.MineLayerCoinsDue(T, L) or 0
    coins = due > 0 and string.format("The first time your account reaches a layer. Next: %s (row %s), %s TapCoins.", MN.WhereName(L),
      TCF.Commas(MN.Layer(L).top), TCF.Commas(due)) or "The first time your account reaches a layer."
  end
  n = n + 1; line(n, "TapCoins", coins)
  n = n + 1; line(n, "For looks", "Decor, pick finishes, the Claim Journal's curios and the town's new buildings.")
  for i = n + 1, #GIVES do GIVES[i] = nil end
  return GIVES, n
end

---------------------------------------------------------------- the one-time card: picks and selling moved to Gilly
-- a mine made in 1.9.1 starts with it seen; one from before that has dug (a block, or a pick made) sees it once
local defaults0 = MN.SaveDefaults
function MN.SaveDefaults(seed)
  local t = defaults0(seed)
  if type(t.tips) ~= "table" then t.tips = {} end
  t.tips.gilly = true
  return t
end
function MN.GillyMovedDue(sv)
  if type(sv) ~= "table" then return false end
  if type(sv.tips) == "table" and sv.tips.gilly then return false end
  local st = type(sv.stats) == "table" and sv.stats or {}
  local up = type(sv.up) == "table" and sv.up or {}
  return (tonumber(st.blocks) or 0) > 0 or (tonumber(up.pick) or 1) > 1
end
function MN.GillyMovedSeen(sv)
  if type(sv) ~= "table" then return end
  if type(sv.tips) ~= "table" then sv.tips = {} end
  sv.tips.gilly = true
end

---------------------------------------------------------------- test mode boosts (TestTools.lua)
if TCF.RegisterTestBoost then
  TCF.RegisterTestBoost("Mine", "minegillymovedagain", "Mine: the card that says picks and selling moved to Gilly, again next time the mine opens", function(self)
    local sv = self:MineState()
    if type(sv.tips) == "table" then sv.tips.gilly = nil end
    return true
  end)
end

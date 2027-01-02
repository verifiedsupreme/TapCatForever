-- TapCatForever: the mine's hired diggers (1.9.1, the mine redesign M4; notes/1.9.1/mine_redesign.md). Frame-free: what they
-- do and cost. Gilly's card (UI_MineDiggers.lua) has their page.
--   Gilly hires out diggers for Trade Gold once the camp has its Clay Furnace. They belong to the whole account, like the
--   mine, and work its old faces in a layer the account has reached (the deepest their Deeper rank allows, or one the
--   player picks), at a share of the pick's power (MN.DIG.SHARE of the pick with its Whetstone): soft old rock goes
--   quickly, the pick's own home slowly. Each digger swings, then carries what it dug up to their cart by Gilly's stall
--   (MN.DIG.CARRY seconds a trip), so the crew digs a few blocks a minute however soft the rock.
--   They work while you play, while you play another cat and while you are away (up to 24 hours, like the profession
--   spots), one cartload a day: their cart holds MN.DIG.CART_HOURS of their work, and in each day (24 hours from the
--   start of their last day) they dig at most that much, however often the haul is taken. Take the haul empties it into
--   the Bag of the cat you play. What they dig is the layer's mix (its rock, ore, seams and gems, MN.DigYield), the same goods the cat
--   digs there, so it sells at Gilly's under the same prices.
--   Upgrades, all for Trade Gold sized in seconds of the paying cat's income (TCF:MineIncomeNow): Hire (up to MN.DIG.MAX
--   diggers), Faster (they swing and carry faster), Bigger cart (it holds more hours of work) and Deeper (one layer deeper
--   each rank, on into the Deeps).
--   A running tally (blocks dug, goods hauled) and, on login, one chat line for the time you were away.
--
--   MN.DigState(sv)  MN.DigOpen(sv)  MN.DigMaxLayer(sv)  MN.DigLayer(sv)  MN.DigYield(L)  MN.DigBlockSecs(sv, L)  MN.DigRate(sv)
--   MN.DigCartSecs(sv)  MN.DigAdvance(sv, now) -> blocks, goods   MN.DigUpgradeSecs(kind, rank)
--   TCF:MineDigCost(kind) -> gold, secs, why    TCF:MineDigBuy(kind) -> ok, why    TCF:MineDigTake() -> goods, kinds
--   TCF:MineDigSetLayer(L)    TCF:MineDiggersUpdate() -> blocks, goods
local ADDON, TCF = ...
local MN = TCF.MINE
local floor, min, max, ceil = math.floor, math.min, math.max, math.ceil

-- The numbers (tools/mine_sim.py measures what they do to the pace; notes/1.9.1/mine_redesign.md, M4):
--   MAX diggers; SHARE of the pick's power each; SWING seconds a swing and CARRY seconds a trip to the cart and back, both
--   divided by the Faster rank's SPEED; the cart holds CART_HOURS of the crew's work by the Bigger cart rank, and they dig
--   one cartload a DAY (seconds) at most; they start able to dig down to BASE_LAYER (the Copper Seams), one layer deeper a
--   Deeper rank; AWAY_MAX: the most time counted at once (like the profession spots' 24 hours).
--   (M4 review) The day's cartload is what holds their pace: with only the cart, a player who took the haul every few hours
--   had them dig around the clock (the Magmaforged Pick 35% sooner), and a 6-hour cart still had the 30-minutes-a-day player's
--   Magmaforged Pick 30% sooner, so the cart holds at most 4 hours. CARRY 90 and Faster to 1.5 keep a minute of their haul
--   at about 0.24 x income at the most, so with the cat's own worst minute (8.14 x) it stays under by-hand gathering (8.4 x).
--   (1.9.1, M8, the balance pass) A player who buys Deeper as soon as a layer is reached (as a player does: it is cheap and
--   on the page) has the crew digging the next pick's own goods, and with a 1 to 4 hour cart and Faster to 1.5 the 40-minutes-
--   a-day player's Magmaforged Pick came 62% sooner (the M4 bot bought upgrades only at a hand-in, so it measured 15%). The
--   cart holds 30 minutes to 2 hours now and Faster tops out at 1.3: for 40 minutes a day 23% sooner at the Magmaforged Pick
--   and 26 to 31% in the Deeps (6 seeds), for 30 minutes a day 26% and 30 to 36%. (M8 review) A cart of 30 minutes, 1, 1.25
--   and 1.5 hours measured 18% and 21 to 25%, 21% and 23 to 27% (notes, M8: Needs your OK).
MN.DIG = {
  MAX = 8, SHARE = 0.25, SWING = 2.5, CARRY = 90,
  SPEED = { 1, 1.1, 1.2, 1.3 },
  CART_HOURS = { 0.5, 1, 1.5, 2 },
  DAY = 24 * 3600,
  BASE_LAYER = 2,
  AWAY_MAX = 24 * 3600,
  -- the Trade Gold of each upgrade, in seconds of income: the n-th digger, Faster rank r, Bigger cart rank r, Deeper rank r.
  -- (M4 review) Sized against a real day (a cat's spots earn about 86,400 s of income a day): the first digger 15 minutes,
  -- the eighth about a day and a third, the last Faster a day, everything about six days of income, so they are a climb.
  HIRE_SECS = 900, HIRE_GROW = 2,
  SPEED_SECS = { 7200, 28800, 86400 },
  CART_SECS = { 3600, 21600, 64800 },
  DEEP_SECS = 900, DEEP_GROW = 1.5, DEEP_SECS_MAX = 43200,
}
local D = MN.DIG
MN.DIG_KINDS = { "hire", "speed", "cart", "deep" }

---------------------------------------------------------------- the save: sv.dig, made when first needed
-- n: diggers hired; speed, cart, deep: the upgrade ranks; layer: the layer the player chose (nil: the deepest allowed);
-- last: the clock time they were last counted to (TCF.ProfNow); load: seconds of work in the cart; haul: goods in the cart
-- (key -> n); frac: parts of a good on the way (key -> fraction); blocks, goods: the running tally; taken: goods taken;
-- dayT, dayW: when their day began (nil: not yet) and the seconds of work in it (one cartload a day)
local function num(v, d) v = tonumber(v); if not v or v ~= v or v == math.huge or v == -math.huge then return d end return v end
function MN.DigRepair(sv)
  if type(sv) ~= "table" then return end
  local d = sv.dig
  if d == nil then return end
  if type(d) ~= "table" then sv.dig = nil; return end
  d.n = max(0, min(D.MAX, floor(num(d.n, 0))))
  d.speed = max(0, min(#D.SPEED - 1, floor(num(d.speed, 0))))
  d.cart = max(0, min(#D.CART_HOURS - 1, floor(num(d.cart, 0))))
  d.deep = max(0, min(MN.NAMED + MN.DEEP_MAX, floor(num(d.deep, 0))))
  local L = num(d.layer, nil)
  d.layer = (L and MN.Layer(floor(L))) and floor(L) or nil
  local last = num(d.last, nil)
  d.last = last and last > 0 and last or nil
  d.load = max(0, num(d.load, 0))
  local dayT = num(d.dayT, nil)
  d.dayT = dayT and dayT > 0 and dayT or nil
  d.dayW = max(0, num(d.dayW, 0))
  for _, k in ipairs({ "haul", "frac" }) do
    local t = type(d[k]) == "table" and d[k] or {}
    d[k] = t
    for key, v in pairs(t) do
      v = num(v, nil)
      if type(key) ~= "string" or not v or v < 0 then t[key] = nil
      elseif k == "haul" then t[key] = floor(v) end
    end
  end
  d.blocks, d.goods, d.taken = max(0, num(d.blocks, 0)), max(0, floor(num(d.goods, 0))), max(0, floor(num(d.taken, 0)))
end
function MN.DigState(sv)
  if type(sv.dig) ~= "table" then
    sv.dig = { n = 0, speed = 0, cart = 0, deep = 0, load = 0, haul = {}, frac = {}, blocks = 0, goods = 0, taken = 0 }
  end
  return sv.dig
end
local repair0 = MN.SaveRepair
function MN.SaveRepair(sv)
  local t = repair0(sv)
  MN.DigRepair(t)
  if type(t) == "table" and type(t.stats) == "table" and t.stats.goldPaid ~= nil then
    t.stats.goldPaid = max(0, num(t.stats.goldPaid, 0))
  end
  return t
end

---------------------------------------------------------------- where they dig, and how fast
-- Gilly has diggers for hire once the camp has its Clay Furnace (or the account has hired one)
function MN.DigOpen(sv)
  if type(sv) ~= "table" then return false end
  if type(sv.dig) == "table" and (tonumber(sv.dig.n) or 0) > 0 then return true end
  return MN.CampLevel(sv, "smelter") >= 1
end
-- the deepest layer they may work: their Deeper rank's, but never past the deepest the account has reached
function MN.DigMaxLayer(sv)
  local d = type(sv.dig) == "table" and sv.dig or nil
  local deep = d and d.deep or 0
  return max(1, min(MN.ReachedMax(sv), D.BASE_LAYER + deep))
end
-- the layer they work now: the one the player chose (while it is allowed), else the deepest allowed
function MN.DigLayer(sv)
  local top = MN.DigMaxLayer(sv)
  local d = type(sv.dig) == "table" and sv.dig or nil
  local L = d and d.layer
  if L and L >= 1 and L <= top then return L end
  return top
end

-- what one block of layer L gives on average, the way the generator mixes it (its rock by weight, its ore veins with the
-- doubles and the stone they carry, its seams, its gems), and how hard it is: a list of { good, per block } and the
-- layer's middle hardness for rock and for ore. Made once a layer (the Deeps in a small cache of their own).
local YIELD, yieldDeep, yieldDeepN = {}, {}, 0
local function addGood(list, idx, key, n)
  if not key or n <= 0 then return end
  local i = idx[key]
  if i then list[i][2] = list[i][2] + n
  else list[#list + 1] = { key, n }; idx[key] = #list end
end
local function buildYield(L)
  local lay = MN.Layer(L)
  if not lay then return nil end
  local list, idx = {}, {}
  local mid = (lay.top + lay.bottom) / 2
  local rockH, oreH, rockShare = 0, MN.N.ORE_H * MN.LayerH(L, mid), 1
  -- ore veins: 1 ore, 30 to 50% a second (MN.ORE_DOUBLE, MN.ORE_DOUBLE_RICH: 0.4 on average), 25% the layer's stone
  local oreShare = 0
  for _, o in ipairs(lay.ores or {}) do
    local d = MN.BLOCKS[MN.B[o[1]]]
    if d then
      addGood(list, idx, MN.DropKey(d, L), o[2] * (1 + (MN.ORE_DOUBLE + MN.ORE_DOUBLE_RICH) / 2))
      addGood(list, idx, lay.stone, o[2] * MN.ORE_STONE)
      oreShare = oreShare + o[2]
    end
  end
  -- seams: 1 and half the time 2
  local seamShare = 0
  for _, sm in ipairs(lay.seams or {}) do
    local d = MN.BLOCKS[MN.B[sm[1]]]
    if d then
      local x = d.extra and d.extra[2] or 0
      addGood(list, idx, MN.DropKey(d, L), sm[2] * (1 + x))
      seamShare = seamShare + sm[2]
    end
  end
  -- gems, by weight
  local gw = 0
  for _, g in ipairs(lay.gems or {}) do gw = gw + g[2] end
  if gw > 0 and (lay.gemRate or 0) > 0 then
    for _, g in ipairs(lay.gems) do
      local d = MN.BLOCKS[MN.B[g[1]]]
      if d then addGood(list, idx, MN.DropKey(d, L), lay.gemRate * g[2] / gw) end
    end
  end
  rockShare = max(0, 1 - oreShare - seamShare - (gw > 0 and lay.gemRate or 0))
  -- rock, by weight: its drop, a second good (roots' fibre), an extra by chance (sandstone's Rough Stone, gravel's flint)
  local rw = 0
  for _, rk in ipairs(lay.rock) do rw = rw + rk[2] end
  for _, rk in ipairs(lay.rock) do
    local id = MN.B[rk[1]]
    local d = MN.BLOCKS[id]
    if d then
      local w = rockShare * rk[2] / rw
      addGood(list, idx, MN.DropKey(d, L), w * ((d.drop and d.drop[2]) or 1))
      if d.drop2 then addGood(list, idx, d.drop2[1], w * (d.drop2[2] or 1)) end
      if d.extra then addGood(list, idx, d.extra[1], w * d.extra[2]) end
      rockH = rockH + (rk[2] / rw) * MN.BlockH(id, mid, L)
    end
  end
  local per = 0
  for _, g in ipairs(list) do per = per + g[2] end
  return { list = list, idx = idx, rockH = rockH, oreH = oreH, oreShare = oreShare + seamShare + (gw > 0 and lay.gemRate or 0), per = per, L = L }
end
function MN.DigYield(L)
  L = floor(tonumber(L) or 1)
  local y = YIELD[L]
  if y then return y end
  if L <= MN.NAMED then
    y = buildYield(L)
    YIELD[L] = y
    return y
  end
  y = yieldDeep[L]
  if y then return y end
  if yieldDeepN >= 64 then yieldDeep, yieldDeepN = {}, 0 end
  y = buildYield(L)
  yieldDeep[L] = y
  yieldDeepN = yieldDeepN + 1
  return y
end
-- a digger's power: MN.DIG.SHARE of the account's pick with its Whetstone
function MN.DigPower(sv)
  local up = type(sv.up) == "table" and sv.up or {}
  return D.SHARE * MN.Power(up.pick or 1, up.whet or 0)
end
-- the seconds one digger takes for a block of layer L, on average (its swings, then the trip to the cart)
function MN.DigBlockSecs(sv, L)
  local y = MN.DigYield(L)
  if not y then return math.huge end
  local p = MN.DigPower(sv)
  local hits = (1 - y.oreShare) * MN.Hits(y.rockH, p) + y.oreShare * MN.Hits(y.oreH, p)
  local d = type(sv.dig) == "table" and sv.dig or nil
  local speed = D.SPEED[(d and d.speed or 0) + 1] or 1
  return (D.CARRY + hits * D.SWING) / speed
end
-- blocks a second the whole crew digs (in layer L, their layer by default)
function MN.DigRate(sv, L)
  local d = type(sv.dig) == "table" and sv.dig or nil
  if not d or d.n <= 0 then return 0 end
  return d.n / MN.DigBlockSecs(sv, L or MN.DigLayer(sv))
end
-- the seconds of work their cart holds
function MN.DigCartSecs(sv)
  local d = type(sv.dig) == "table" and sv.dig or nil
  return 3600 * (D.CART_HOURS[(d and d.cart or 0) + 1] or 1)
end

---------------------------------------------------------------- the work: counted from the last time to now
-- -> blocks dug and goods hauled in this stretch. A clock that went back counts nothing until it passes the time already
-- counted (like the profession spots, 1.7.13); at most MN.DIG.AWAY_MAX at once; nothing once the cart is full or once they
-- have dug the day's cartload. Their day starts when they first work after the last one ended (MN.DIG.DAY later).
function MN.DigAdvance(sv, now)
  if type(sv) ~= "table" or type(sv.dig) ~= "table" then return 0, 0 end
  local d = sv.dig
  now = tonumber(now) or TCF.ProfNow()
  if not d.last then d.last = now; return 0, 0 end
  if now <= d.last then return 0, 0 end
  local dt = min(D.AWAY_MAX, now - d.last)
  d.last = now
  if d.n <= 0 then return 0, 0 end
  local cap = MN.DigCartSecs(sv)
  local work, t = 0, now - dt
  while t < now do
    if not d.dayT or t >= d.dayT + D.DAY or t < d.dayT then d.dayT, d.dayW = t, 0 end
    local tEnd = min(now, d.dayT + D.DAY)
    local w = min(tEnd - t, cap - d.load - work, cap - d.dayW)
    if w > 0 then work = work + w; d.dayW = d.dayW + w end
    t = tEnd
  end
  if work <= 0 then return 0, 0 end
  d.load = min(cap, d.load + work)
  local L = MN.DigLayer(sv)
  local y = MN.DigYield(L)
  local blocks = work * MN.DigRate(sv, L)
  local goods = 0
  if y and blocks > 0 then
    for _, g in ipairs(y.list) do
      local key = g[1]
      local x = (d.frac[key] or 0) + g[2] * blocks
      local w = floor(x + 1e-9)
      if w > 0 then d.haul[key] = (d.haul[key] or 0) + w; goods = goods + w end
      x = x - w
      d.frac[key] = x > 1e-9 and x or nil
    end
    -- (final review) the parts of another layer's goods go once the crew digs elsewhere: the save keeps only this layer's
    for k in pairs(d.frac) do if not y.idx[k] then d.frac[k] = nil end end
  end
  d.blocks = d.blocks + blocks
  d.goods = d.goods + goods
  return blocks, goods
end
-- counts their work up to now (the cat you play's clock). -> blocks, goods
function TCF:MineDiggersUpdate(now)
  local sv = self.db and self.db.mine
  if type(sv) ~= "table" or type(sv.dig) ~= "table" then return 0, 0 end
  sv = self:MineState()
  return MN.DigAdvance(sv, now or TCF.ProfNow())
end
-- the cart is full: they stopped
function MN.DigCartFull(sv)
  local d = type(sv.dig) == "table" and sv.dig or nil
  return d ~= nil and d.n > 0 and d.load >= MN.DigCartSecs(sv) - 1e-6
end
-- their day (one cartload a day): the seconds of work left in it and the seconds until the next one begins (0 when a new
-- day begins as soon as they work again)
function MN.DigDayLeft(sv, now)
  local d = type(sv.dig) == "table" and sv.dig or nil
  local cap = MN.DigCartSecs(sv)
  if not d or not d.dayT then return cap, 0 end
  now = tonumber(now) or TCF.ProfNow()
  if now >= d.dayT + D.DAY or now < d.dayT then return cap, 0 end
  return max(0, cap - (d.dayW or 0)), d.dayT + D.DAY - now
end
-- the goods in the cart (a count) and how many kinds
function MN.DigHaulCount(sv)
  local d = type(sv.dig) == "table" and sv.dig or nil
  local n, kinds = 0, 0
  if d then for _, v in pairs(d.haul) do if v > 0 then n = n + v; kinds = kinds + 1 end end end
  return n, kinds
end

---------------------------------------------------------------- the upgrades and their Trade Gold
-- the rank an upgrade kind has now, and its last
function MN.DigRank(sv, kind)
  local d = type(sv.dig) == "table" and sv.dig or nil
  if kind == "hire" then return d and d.n or 0, D.MAX end
  if kind == "speed" then return d and d.speed or 0, #D.SPEED - 1 end
  if kind == "cart" then return d and d.cart or 0, #D.CART_HOURS - 1 end
  if kind == "deep" then return d and d.deep or 0, MN.NAMED + MN.DEEP_MAX end
  return 0, 0
end
-- the seconds of income rank r of an upgrade takes (the r-th digger, ...)
function MN.DigUpgradeSecs(kind, r)
  if kind == "hire" then return D.HIRE_SECS * D.HIRE_GROW ^ (r - 1) end
  if kind == "speed" then return D.SPEED_SECS[r] end
  if kind == "cart" then return D.CART_SECS[r] end
  if kind == "deep" then return min(D.DEEP_SECS_MAX, floor(D.DEEP_SECS * D.DEEP_GROW ^ (r - 1) / 10 + 0.5) * 10) end
  return nil
end
-- what the next rank of an upgrade costs this cat: gold, seconds, why (nil when it can be bought: "max", "deep" when the
-- account has not reached the next layer yet, "closed" before the Clay Furnace)
function TCF:MineDigCost(kind, sv)
  sv = sv or self:MineState()
  if not MN.DigOpen(sv) then return 0, 0, "closed" end
  local rank, last = MN.DigRank(sv, kind)
  if rank >= last then return 0, 0, "max" end
  local secs = MN.DigUpgradeSecs(kind, rank + 1)
  if not secs then return 0, 0, "max" end
  local g = secs * self:MineIncomeNow()
  if g < 1e15 then g = ceil(g) end
  if kind == "deep" and D.BASE_LAYER + rank + 1 > MN.ReachedMax(sv) then return g, secs, "deep" end
  return g, secs, nil
end
-- buys the next rank (the work so far is counted first, at the old rate). -> ok, why ("gold" when this cat is short)
function TCF:MineDigBuy(kind)
  local sv = self:MineState()
  local g, _, why = self:MineDigCost(kind, sv)
  if why then return false, why end
  MN.DigAdvance(sv, TCF.ProfNow())
  if not self:SpendGold(g) then return false, "gold" end
  local d = MN.DigState(sv)
  if not d.last then d.last = TCF.ProfNow() end
  if kind == "hire" then d.n = d.n + 1
  elseif kind == "speed" then d.speed = d.speed + 1
  elseif kind == "cart" then d.cart = d.cart + 1
  elseif kind == "deep" then d.deep = d.deep + 1 end
  sv.stats.goldPaid = (tonumber(sv.stats.goldPaid) or 0) + g
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  if self.MarkDirty then self:MarkDirty() end
  return true, nil
end
-- the layer they work (any layer they are allowed; nil: the deepest allowed, again)
function TCF:MineDigSetLayer(L)
  local sv = self:MineState()
  MN.DigAdvance(sv, TCF.ProfNow())
  local d = MN.DigState(sv)
  L = tonumber(L)
  if L and (L < 1 or L > MN.DigMaxLayer(sv) or L ~= floor(L)) then return false end
  -- the deepest allowed is the default, so it follows a new Deeper rank
  if L and L == MN.DigMaxLayer(sv) then L = nil end
  d.layer = L
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  return true
end
-- Take the haul: everything in the cart into this cat's Bag; the cart is empty and they dig on. -> goods, kinds
function TCF:MineDigTake()
  local sv = self:MineState()
  if type(sv.dig) ~= "table" then return 0, 0 end
  MN.DigAdvance(sv, TCF.ProfNow())
  local d = sv.dig
  local mats = self:ProfState().mats
  local n, kinds = 0, 0
  for key, v in pairs(d.haul) do
    if v > 0 then
      if MN.MAT[key] or MN.DeepOf(key) then mats[key] = (mats[key] or 0) + v end
      n, kinds = n + v, kinds + 1
    end
    d.haul[key] = nil
  end
  d.load = 0
  d.taken = d.taken + n
  -- (Bag.lua's stack limit: what is past it sells, as for any good that comes in)
  if self.MatBagTrim then self:MatBagTrim() end
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  if self.MarkDirty then self:MarkDirty() end
  return n, kinds
end

---------------------------------------------------------------- while you were away: the welcome back card
-- (1.9.1 merge) At login their work goes on the welcome back card (WelcomeBack.lua's TCF:AwayAdd, the "minediggers" row),
-- shown the first time the window opens: "Your diggers brought up 820 Rough Stone, 410 Copper Ore and 136 other goods.
-- They dug 1,234 blocks in the Copper Seams, and their cart is full." Their goods are in their cart, not
-- in a cat's mats, so no part needs a key. With the window open it is one notice instead, MN.DigAwayText:
-- "While you were away your diggers dug 1,234 blocks in the Silver Stream and hauled 1,520 goods to their cart."
-- the cart's state in one sentence, or nil: full, or the day's cartload dug
function MN.DigCartLine(sv)
  if MN.DigCartFull(sv) then return "Their cart is full: take the haul at Gilly's and they dig on." end
  local left, rest = MN.DigDayLeft(sv)
  if left <= 0 and rest > 0 then return string.format("That is today's cartload: they dig again in about %s.", MN.DurText(rest)) end
  return nil
end
function MN.DigAwayText(sv, blocks, goods)
  local where = MN.WhereName and MN.WhereName(MN.DigLayer(sv)) or ""
  local t = string.format("While you were away your diggers dug %s %s in %s and hauled %s goods to their cart at Gilly's stall.",
    TCF.Commas(floor(blocks + 0.5)), floor(blocks + 0.5) == 1 and "block" or "blocks", where, TCF.Commas(goods))
  local cart = MN.DigCartLine(sv)
  if cart then t = t .. " " .. cart end
  return t
end
-- puts their work since `before` (a copy of the cart's haul) on the welcome back card; false while the window is open
TCF.DIG_AWAY_PARTS = 3   -- goods named on the card at most (with more kinds: one fewer, and "N other goods")
function TCF:MineDigAwayAdd(sv, before, blocks, goods)
  if not self.AwayAdd then return false end
  local d = sv.dig
  local got = {}
  for k, v in pairs(d.haul) do
    local n = floor((tonumber(v) or 0) - (before[k] or 0) + 0.5)
    if n > 0 then got[#got + 1] = { k = k, n = n } end
  end
  table.sort(got, function(a, b) if a.n ~= b.n then return a.n > b.n end return a.k < b.k end)
  local parts, rest = {}, 0
  local named = #got > TCF.DIG_AWAY_PARTS and TCF.DIG_AWAY_PARTS - 1 or #got
  for i, g in ipairs(got) do
    -- (1.9.1 review) "brought up" says they were dug, so dug ore goes without its "(dug)" here, as on the goal card
    if i <= named then parts[#parts + 1] = { n = g.n, one = (MN.MatName(g.k, 1):gsub(" %(dug%)", "")), many = (MN.MatName(g.k, 2):gsub(" %(dug%)", "")) }
    else rest = rest + g.n end
  end
  if rest > 0 then parts[#parts + 1] = { n = rest, one = "other good", many = "other goods" } end
  if #parts == 0 then parts[1] = { n = goods or 0, one = "good", many = "goods" } end
  if not self:AwayAdd("minediggers", { title = "Your diggers", icon = "Trade_Mining", open = "mine",
      lead = "Your diggers brought up " }, parts) then return false end
  -- the blocks add up over the stretch; the layer and the cart say how things stand now
  local r = self.db.away and self.db.away.rows and self.db.away.rows.minediggers
  if r then
    r.digBlocks = (tonumber(r.digBlocks) or 0) + (blocks or 0)
    local nb = floor(r.digBlocks + 0.5)
    -- (short, so the row keeps to three lines: "They dug 711 blocks in the Topsoil, and their cart is full.")
    local t = string.format("They dug %s %s in %s", TCF.Commas(nb), nb == 1 and "block" or "blocks", MN.WhereName(MN.DigLayer(sv)))
    local left, rest = MN.DigDayLeft(sv)
    if MN.DigCartFull(sv) then t = t .. ", and their cart is full."
    elseif left <= 0 and rest > 0 then t = t .. string.format(" and now rest for about %s.", MN.DurText(rest))
    else t = t .. "." end
    r.lines = { t }
  end
  return true
end
-- (1.9.1 review) a long stretch while you play (the window closed 2 hours or more): WelcomeBack.lua's snapshot keeps
-- their tally when the window closes (MineDigAwaySnap), and when it opens their work since goes on the card the same way
-- ((1.9.4) the card no longer shows for a stretch in play, only after a login, so this snapshot is unused for now)
function TCF:MineDigAwaySnap()
  local sv = self.db and self.db.mine
  if type(sv) ~= "table" or type(sv.dig) ~= "table" then return nil end
  self:MineDiggersUpdate()
  local d = sv.dig
  local haul = {}
  for k, v in pairs(type(d.haul) == "table" and d.haul or {}) do haul[k] = tonumber(v) or 0 end
  return { blocks = tonumber(d.blocks) or 0, goods = tonumber(d.goods) or 0, haul = haul }
end
function TCF:MineDigAwaySince(was)
  local sv = self.db and self.db.mine
  if type(was) ~= "table" or type(sv) ~= "table" or type(sv.dig) ~= "table" then return false end
  self:MineDiggersUpdate()
  sv = self:MineState()
  local d = sv.dig
  local blocks = (tonumber(d.blocks) or 0) - (tonumber(was.blocks) or 0)
  local goods = floor((tonumber(d.goods) or 0) - (tonumber(was.goods) or 0) + 0.5)
  if blocks < 1 then return false end
  return self:MineDigAwayAdd(sv, type(was.haul) == "table" and was.haul or {}, blocks, goods)
end
TCF.DIG_TICK_EVERY = 5
local tick0 = TCF.ProfessionsTick
if tick0 then
  function TCF:ProfessionsTick(login, dt)
    tick0(self, login, dt)
    local sv = self.db and self.db.mine
    if type(sv) ~= "table" or type(sv.dig) ~= "table" then return end
    if login then
      local d = sv.dig
      local now = TCF.ProfNow()
      local away = d.last and (now - d.last) or 0
      local before = {}
      if type(d.haul) == "table" then for k, v in pairs(d.haul) do before[k] = tonumber(v) or 0 end end
      local ok, blocks, goods = pcall(self.MineDiggersUpdate, self, now)
      if ok and away > 60 and (blocks or 0) >= 1 then
        -- (1.9.1 merge) on the welcome back card; a notice only when the window is already open
        local sv2 = self:MineState()
        local okAdd, added = pcall(self.MineDigAwayAdd, self, sv2, before, blocks, goods)
        if not (okAdd and added) and self.Print then self:Print(MN.DigAwayText(sv2, blocks, goods), true) end
      end
      self.digTickT = 0
      return
    end
    self.digTickT = (self.digTickT or 0) + (dt or 0.25)
    if self.digTickT >= TCF.DIG_TICK_EVERY then
      self.digTickT = 0
      pcall(self.MineDiggersUpdate, self)
    end
  end
end

---------------------------------------------------------------- test mode boosts (TestTools.lua)
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  R("Mine", "minediggersall", "Mine: every digger and digger upgrade", function(self)
    local sv = self:MineState()
    MN.DigAdvance(sv, TCF.ProfNow())
    local d = MN.DigState(sv)
    d.n, d.speed, d.cart = D.MAX, #D.SPEED - 1, #D.CART_HOURS - 1
    d.deep = max(d.deep, MN.ReachedMax(sv) - D.BASE_LAYER)
    if not d.last then d.last = TCF.ProfNow() end
    TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  end)
  R("Mine", "minediggerstime", "Mine: the diggers work 8 hours (as if you were away)", function(self)
    local sv = self:MineState()
    local d = MN.DigState(sv)
    if d.n <= 0 then return false end
    MN.DigAdvance(sv, TCF.ProfNow())
    d.last = d.last - 8 * 3600
    local blocks, goods = MN.DigAdvance(sv, TCF.ProfNow())
    if self.Print then self:Print(MN.DigAwayText(sv, blocks, goods), true) end
  end)
  R("Mine", "minediggersreset", "Mine: no diggers (none hired, an empty cart, no tally)", function(self)
    self:MineState().dig = nil
    TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  end)
end
-- "New day": their day's cartload starts again (the work so far is counted first)
if TCF.RegisterTestDayReset then
  TCF.RegisterTestDayReset("minediggers", function(self)
    local sv = self.db and self.db.mine
    if type(sv) ~= "table" or type(sv.dig) ~= "table" then return end
    sv = self:MineState()
    MN.DigAdvance(sv, TCF.ProfNow())
    sv.dig.dayT, sv.dig.dayW = nil, 0
    TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  end)
end

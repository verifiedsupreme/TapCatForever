-- TapCatForever: Rush Hour at the Lion's Pride (1.8.0), the Cooking mini-game, and its incremental
-- layer, Kitchen Stars. Frame-free rules on the shared kit (ProfGames.lua); the numbers and the
-- regulars are KitchenData.lua, the drawing is UI_Kitchen.lua (the shift) and UI_KitchenHub.lua
-- (upgrades, the Regulars book, the apron).
--
-- Play: run Goldshire's busiest kitchen for a 75 second shift. Tickets slide onto the rail, you drop
-- the right ingredients from the larder shelf into a pot, plate the dish while the pot glows gold
-- (the middle of the glow is a Perfect plate) and click the ticket that ordered it. VIPs pay double
-- and wait half as long; kitchen fires need a few quick clicks. Only the order sequence is luck.
-- Who plays: every cat once Cooking is open (a side profession); a cat without Cooking gets one
-- free practice shift from the game's screen.
--
-- Rewards (the 1.8.0 balance rules):
--   * Trade Gold tips: a Fresh shift (3 stored, 1 back every 8 h) pays up to 300 seconds (330 at 10
--     Toques, 360 at 40) of the cat's STEADY income (GatherIncome / FoodBuff("mining"): no dish or
--     potion inflates it, snapshotted at the start and min()'d at payout) times score / par, through
--     ONE EarnGold (Renown once). Practice shifts pay 10%. Every kitchen tip, crew tips included,
--     stays inside 1,500 seconds a realm day per cat.
--   * Cooking skill: a skill-up roll per served dish in Fresh shifts and the first 5 practice shifts
--     of the day (no ingredients used, nothing counted as cooked by hand).
--   * Chef's Specials: a Perfect plate of a combat or XP dish in a Fresh shift is a Chef's Special 1
--     time in 15 (1 in 10 at 15 Toques), 3 a day per cat: a free dish (sp_<dish>, worth 0 gold) with
--     the dish's normal Well Fed. Economy dishes never become Specials.
--   * Medals (Bronze 1, Silver 2, Gold 3 points, 15 a day per cat) raise the kitchen rank 1 to 10.
--   * TapCoins (per account): 5 for the first Gold Fresh shift of the realm day, 50 at rank 5, 200 at
--     rank 10, 100 for the first Toque. Guild reputation: 50 on a cat's first Gold of the day, out of
--     the mini-games' shared daily cap (TCF:PGRep). A Gold in Dragonbreath Hour (rank 9): one rare
--     find (1 a day per cat, 3 per account).
--   * The garden: each Fresh shift gives the gardener 2 minutes (3 a day per cat).
--   * Kitchen Stars (the layer's currency) only buy kitchen upgrades; they never turn into anything
--     else. Hang Up the Apron (rank 6) resets a run for Toques = floor(6 x log2(lifetime / 1e6)).
--   * The Night Crew works while you're away (kit idle helper, one clock: ProfAdvance), at most
--     a share of a plain shift and never more than your best shifts, 24 h at most; 15 s of tips a
--     crew shift, 180 a day, inside the daily cap. It never pays anything else.
-- Save data: per cat in the trade table, s.kitchen (TCF:PGState("kitchen")); per account in
-- TCF.db.kitchen (cosmetic flags; the kit's own counters and once flags). Selling the business never
-- touches it (the cooking module's reset clears only cook.up and cook.cp).
--
-- API (TCF.KITCHEN, called K; TCF:Kitchen* methods act on the cat you play)
--   TCF:KitchenState() -> st          TCF:KitchenOpen() -> bool (Cooking is open)
--   TCF:KitchenRank() -> n, row        TCF:KitchenNextRank() -> row, points needed
--   TCF:KitchenMult() -> M             TCF:KitchenSV() -> Stars of a plain Good shift now
--   TCF:KitchenMenu() -> list          { key, r, tier, w, sig } the dishes tickets can ask for
--   TCF:KitchenUp(key) -> level        TCF:KitchenUpCost(key) -> cost or nil   TCF:KitchenBuy(key) -> ok, why
--   TCF:KitchenSigCost(rkey) -> cost or nil    TCF:KitchenBuySig(rkey) -> ok, why
--   TCF:KitchenNewShift(opts) -> shift opts.hard (Dragonbreath Hour), opts.seed
--   TCF:KitchenBegin(shift) -> fresh   the first click: uses a Fresh charge when there is one
--   TCF:KitchenFinish(shift) -> res    pays the shift; res.lines are the rewards in plain words
--   K.Abandon(self, shift)             the view closed mid-shift: it is finished as it stands
--   TCF:KitchenCollect() -> stars, shifts, gold   the Night Crew's takings
--   TCF:KitchenToquesGain() -> n       TCF:KitchenApron() -> gain or false, why
--   TCF:KitchenEatSpecial(dishKey) -> ok
--   shift methods (frame-free): Step(dt), AddIng(key), RemoveIng(pot, slot), ClickPot(pot),
--     ClickFire(pot), ClickTicket(i), ClickPass(i), ClickGrill(), Shelf(), Result(), Left()
local ADDON, TCF = ...
local floor, min, max, abs, log = math.floor, math.min, math.max, math.abs, math.log
local K = TCF.KITCHEN
local PG = TCF.PG
local KEY = K.KEY
local HUGE = 1e300

local function num(v, d) v = tonumber(v); if not v or v ~= v or v == math.huge or v == -math.huge then return d end return v end
-- every Kitchen Stars write: no NaN, nothing negative, nothing past HUGE (the 1.7.13 EarnGold guards)
local function fin(v) v = num(v, 0); if v < 0 then return 0 end if v > HUGE then return HUGE end return v end
K.fin = fin

---------------------------------------------------------------- saved state
local function defaults()
  return { stars = 0, runStars = 0, lifeStars = 0, up = {}, sig = {}, pts = 0, toques = 0, aprons = 0,
           regs = {}, gifts = {}, wall = {}, hints = {}, shifts = 0, served = 0, perfects = 0,
           medals = { gold = 0, silver = 0, bronze = 0 }, bestScore = 0, bestCombo = 0 }
end
K.Defaults = defaults
local function cleanCounts(t, keep)
  for k, v in pairs(t) do
    local n = num(v)
    if not keep(k) or not n or n < 0 then t[k] = nil else t[k] = floor(n) end
  end
end
local function repair(st)
  for _, k in ipairs({ "stars", "runStars", "lifeStars", "pts", "toques", "aprons", "shifts", "served", "perfects",
                       "bestScore", "bestCombo", "lastApron", "crewFrac" }) do
    st[k] = fin(st[k])
  end
  st.runStars = min(st.runStars, st.lifeStars > 0 and st.lifeStars or st.runStars)
  st.toques = floor(st.toques)
  for _, k in ipairs({ "up", "sig", "regs", "gifts", "wall", "hints", "medals" }) do
    if type(st[k]) ~= "table" then st[k] = {} end
  end
  cleanCounts(st.up, function(k) return K.UPGRADE_BY_KEY[k] ~= nil end)
  for k, v in pairs(st.up) do st.up[k] = min(v, K.UPGRADE_BY_KEY[k].max) end
  cleanCounts(st.sig, function(k) return TCF.COOK_BY_KEY and TCF.COOK_BY_KEY[k] ~= nil end)
  for k, v in pairs(st.sig) do st.sig[k] = min(v, K.SIG_MAX) end
  cleanCounts(st.regs, function(k) return K.REGULAR_BY_KEY[k] ~= nil end)
  cleanCounts(st.medals, function(k) return k == "gold" or k == "silver" or k == "bronze" end)
  for _, t in ipairs({ st.gifts, st.wall, st.hints }) do
    for k, v in pairs(t) do if type(k) ~= "string" or not v then t[k] = nil else t[k] = true end end
  end
  st.saveFresh = st.saveFresh and true or nil
  st.hard = st.hard and true or nil
  st.freeTry = st.freeTry and true or nil
end
K.Repair = repair
local function accountRepair(a)
  if type(a.cos) ~= "table" then a.cos = {} end
  for k, v in pairs(a.cos) do if not K.COSMETICS[k] or not v then a.cos[k] = nil else a.cos[k] = true end end
  a.helped = a.helped and true or nil
end

function TCF:KitchenState() return self:PGState(KEY) end
function TCF:KitchenOpen() return self.ProfUnlocked and self:ProfUnlocked("cooking") and true or false end

---------------------------------------------------------------- ranks, multipliers, the menu
function K.RankOf(pts)
  local r = 1
  for i, row in ipairs(K.RANKS) do if num(pts, 0) >= row.pts then r = i end end
  return r
end
function TCF:KitchenRank(st)
  st = st or self:KitchenState()
  local r = K.RankOf(st.pts)
  return r, K.RANKS[r]
end
function TCF:KitchenNextRank(st)
  st = st or self:KitchenState()
  local r = K.RankOf(st.pts)
  local nxt = K.RANKS[r + 1]
  if not nxt then return nil, 0 end
  return nxt, max(0, nxt.pts - st.pts)
end
function TCF:KitchenUp(key, st) st = st or self:KitchenState(); return st.up[key] or 0 end

function K.Mult(st)
  local up = st.up
  return 1.12 ^ (up.knives or 0) * 1.25 ^ (up.tipjar or 0) * (1 + 0.02 * (up.gilded or 0)) * (1 + 0.10 * (st.toques or 0))
end
function TCF:KitchenMult(st) return K.Mult(st or self:KitchenState()) end
function K.Pots(st) return 1 + min(2, st.up.burner or 0) end
function K.TipCap(st)
  local t = st.toques or 0
  return t >= 40 and 360 or t >= 10 and 330 or K.TIP_CAP
end
function K.SpecialOdds(st) return (st.toques or 0) >= 15 and 10 or K.SPECIAL_ODDS end
function K.Toques(life)
  life = num(life, 0)
  if life < K.TOQUE_DIV then return 0 end
  return max(0, floor(K.TOQUE_K * log(life / K.TOQUE_DIV) / log(2) + 1e-9))
end
function K.KnownCount(self)
  local c = self.CookState and self:CookState()
  local n = 0
  for _, r in ipairs(TCF.COOK_RECIPES or {}) do if c and c.known[r[1]] then n = n + 1 end end
  return n
end

-- the dishes tickets can ask for: every recipe this cat knows (plus the two house dishes), tier 4
-- from the Dinner Rush (9 known) and Pinchy's Luxury Feast only at the Feast Service (all 13)
function K.MenuFor(self, st, free)
  local c = (not free) and self.CookState and self:CookState() or nil
  local known = K.KnownCount(self)
  if free then known = 0 end
  local out, have = {}, {}
  local function add(r)
    if not r or have[r[1]] then return end
    local tier = K.Tier(r)
    if tier >= 5 and known < K.FEAST then return end
    if tier == 4 and known < K.DINNER then return end
    have[r[1]] = true
    local sig = (st and st.sig[r[1]]) or 0
    out[#out + 1] = { key = r[1], r = r, tier = tier, sig = sig, w = sig >= 5 and 1.25 or 1 }
  end
  for _, k in ipairs(K.HOUSE) do add(TCF.COOK_BY_KEY[k]) end
  if c then for _, r in ipairs(TCF.COOK_RECIPES) do if c.known[r[1]] then add(r) end end end
  return out
end
function TCF:KitchenMenu(st) return K.MenuFor(self, st or self:KitchenState()) end
function K.MenuTier(n)
  if n >= K.FEAST then return 3, "Feast Service" elseif n >= K.DINNER then return 2, "Dinner Rush" elseif n >= K.LUNCH then return 1, "Lunch Rush" end
  return 0, "Breakfast"
end
-- why a dish isn't on this cat's menu (nil when it is)
function K.MenuWhy(self, rkey, st)
  local r = TCF.COOK_BY_KEY[rkey]
  if not r then return "Unknown dish." end
  for _, m in ipairs(K.MenuFor(self, st or self:KitchenState())) do if m.key == rkey then return nil end end
  local c = self.CookState and self:CookState()
  if not (c and c.known[rkey]) then return "It joins your menu once your cat learns the recipe in Cooking." end
  local n, tier = K.KnownCount(self), K.Tier(r)
  if tier >= 5 then
    return string.format("%s joins the menu at the Feast Service, once your cat knows all %d recipes (it knows %d).", r[2], K.FEAST, n)
  end
  return string.format("Tier 4 dishes like %s join the menu at the Dinner Rush, once your cat knows %d recipes (it knows %d).", r[2], K.DINNER, n)
end
-- the menu tiers, for tooltips
function K.MenuTiersText()
  local h = {}
  for _, k in ipairs(K.HOUSE) do local r = TCF.COOK_BY_KEY[k]; if r then h[#h + 1] = r[2] end end
  return {
    string.format("Tickets ask for the dishes your cat knows, and the house dishes (%s) are always on.", table.concat(h, " and ")),
    string.format("Breakfast: under %d recipes known.", K.LUNCH),
    string.format("Lunch Rush: %d recipes known. More kinds of customers come in.", K.LUNCH),
    string.format("Dinner Rush: %d recipes known. Tier 4 dishes join the menu, and par is 10%% higher.", K.DINNER),
    string.format("Feast Service: all %d recipes known. Pinchy's Luxury Feast joins the menu.", K.FEAST),
  }
end

-- SV: the Kitchen Stars of a plain Good shift now (no VIP, combo, grill or Signature)
function K.SV(self, st)
  local menu = K.MenuFor(self, st)
  local sum = 0
  for _, m in ipairs(menu) do sum = sum + m.tier end
  local tAvg = #menu > 0 and sum / #menu or 1
  return K.DISHES[K.Pots(st)] * 5 * tAvg * K.Mult(st)
end
function TCF:KitchenSV(st) return K.SV(self, st or self:KitchenState()) end
function K.Par(rank, hard, dinner)
  return K.PAR_BASE * (1 + K.PAR_RANK * (max(1, rank) - 1)) * (hard and K.HARD_PAR or 1) * (dinner and K.DINNER_PAR or 1)
end

---------------------------------------------------------------- upgrades and Signature Dishes
function K.UpCost(u, lvl) return u.base * u.growth ^ lvl end
-- cost of the next level, or nil (maxed); second value: why it can't be bought yet
function TCF:KitchenUpCost(key, st)
  st = st or self:KitchenState()
  local u = K.UPGRADE_BY_KEY[key]
  if not u then return nil, "Unknown upgrade." end
  local lvl = st.up[key] or 0
  if lvl >= u.max then return nil, "Maxed." end
  local need = u.rankAt and u.rankAt[lvl + 1] or u.rank
  local cost = K.UpCost(u, lvl)
  if K.RankOf(st.pts) < need then return cost, string.format("Needs kitchen rank %d (%s).", need, K.RANKS[need].name) end
  return cost
end
function TCF:KitchenBuy(key)
  if K.active and K.active.cls == K.Cls(self) and K.active.begun and not K.active.done then return false, "Finish your shift first." end
  local st = self:KitchenState()
  local cost, why = self:KitchenUpCost(key, st)
  if not cost then return false, why end
  if why then return false, why end
  if st.stars < cost then return false, "Not enough Kitchen Stars." end
  st.stars = fin(st.stars - cost)
  st.up[key] = (st.up[key] or 0) + 1
  if self.PGCheckMilestones then self:PGCheckMilestones(KEY) end
  if self.MarkDirty then self:MarkDirty() end
  return true
end
function TCF:KitchenSigCost(rkey, st)
  st = st or self:KitchenState()
  local r = TCF.COOK_BY_KEY[rkey]
  if not r then return nil, "Unknown dish." end
  local lvl = st.sig[rkey] or 0
  if lvl >= K.SIG_MAX then return nil, "Signature 20, the most." end
  local cost = K.SIG_BASE * K.Tier(r) * K.SIG_GROWTH ^ lvl
  if K.RankOf(st.pts) < K.SIG_RANK then return cost, "Signature Dishes open at kitchen rank 3 (Prep Cook)." end
  local off = K.MenuWhy(self, rkey, st)
  if off then return cost, off end
  return cost
end
function TCF:KitchenBuySig(rkey)
  local st = self:KitchenState()
  local cost, why = self:KitchenSigCost(rkey, st)
  if not cost then return false, why end
  if why then return false, why end
  if st.stars < cost then return false, "Not enough Kitchen Stars." end
  st.stars = fin(st.stars - cost)
  st.sig[rkey] = (st.sig[rkey] or 0) + 1
  if st.sig[rkey] >= K.SIG_MAX then st.wall[rkey] = true end
  if self.PGCheckMilestones then self:PGCheckMilestones(KEY) end
  if self.MarkDirty then self:MarkDirty() end
  return true
end
function K.WallCount(st) local n = 0; for _ in pairs(st.wall) do n = n + 1 end return n end
function K.BookCount(st) local n = 0; for _ in pairs(st.gifts) do n = n + 1 end return n end

---------------------------------------------------------------- the shift (frame-free)
local Shift = {}
Shift.__index = Shift
K.ShiftMeta = Shift
function K.Cls(self) return self.tradeClass or (self.db and self.db.class) end

-- the ingredients every cooking recipe can use (the decoys come from these)
local ALL_ING
local function allIngredients()
  if ALL_ING then return ALL_ING end
  local seen, out = {}, {}
  for _, r in ipairs(TCF.COOK_RECIPES or {}) do
    for _, k in ipairs(r[4]) do if not seen[k] and TCF.MAT_BY_KEY[k] then seen[k] = true; out[#out + 1] = k end end
  end
  table.sort(out)
  ALL_ING = out
  return out
end
K.AllIngredients = allIngredients

-- cfg: everything a shift needs, frozen when it starts (so a shift never reads saved data)
function K.NewShift(cfg)
  local sh = setmetatable({ cfg = cfg, t = 0, dur = cfg.dur or K.SHIFT_SECS, rng = PG.NewRNG(cfg.seed or 1),
    tickets = {}, pots = {}, pass = {}, paw = nil, grill = nil, shelf = {}, ev = {},
    score = 0, stars = 0, combo = 0, bestCombo = 0, served = 0, perfects = 0, walkouts = 0, wrong = 0,
    burnt = 0, fires = 0, firesOut = 0, nextId = 0, sel = 1, regs = {}, dishes = {}, specials = {}, flambe = false }, Shift)
  for i = 1, cfg.pots do sh.pots[i] = { ing = {}, phase = "empty", t = 0 } end
  for i = 1, K.SHELF do sh.shelf[i] = false end
  sh.nextAt = 0.4
  return sh
end

function Shift:Push(kind, a) a = a or {}; a.kind = kind; self.ev[#self.ev + 1] = a; return a end
function Shift:Left() return max(0, self.dur - self.t) end
function Shift:Done() return self.done and true or false end

local function recipeOf(list)
  if #list == 0 then return nil end
  local sorted = {}
  for i, k in ipairs(list) do sorted[i] = k end
  table.sort(sorted)
  local sig = table.concat(sorted, "+")
  for _, r in ipairs(TCF.COOK_RECIPES) do
    if table.concat(r[4], "+") == sig then return r end
  end
end
K.RecipeOf = recipeOf

-- the ingredients the open tickets still need: a set, its size and the order they came in
local function openNeeds(sh)
  local need, order = {}, {}
  for _, t in ipairs(sh.tickets) do
    for j, k in ipairs(t.parts) do
      if not t.done[j] then
        local r = TCF.COOK_BY_KEY[k]
        for _, ing in ipairs(r and r[4] or {}) do if not need[ing] then need[ing] = true; order[#order + 1] = ing end end
      end
    end
  end
  return need, #order, order
end

-- a new ticket from the order sequence (the only luck in a shift). Every open ticket's ingredients
-- always fit on the larder shelf: a dish that would need more slots than the shelf has left is
-- swapped for one that fits, and when nothing fits the ticket waits until a slot frees up.
function Shift:NewTicket()
  local cfg, rng = self.cfg, self.rng
  local menu = cfg.menu
  if #menu == 0 then return nil end
  local need, used = openNeeds(self)
  -- the shelf slots these dishes would add to what the rail already needs
  local function fits(a, b)
    local seen, add = {}, 0
    for _, key in ipairs({ a, b }) do
      local r = TCF.COOK_BY_KEY[key]
      for _, ing in ipairs(r and r[4] or {}) do
        if not need[ing] and not seen[ing] then seen[ing] = true; add = add + 1 end
      end
    end
    return used + add <= K.SHELF
  end
  local function fitting(first)
    local out = {}
    for _, m in ipairs(menu) do if fits(first or m.key, first and m.key or nil) then out[#out + 1] = m end end
    return out
  end
  -- a regular? (their favourite most of the time, when it's on the menu)
  local reg
  if #cfg.regulars > 0 and rng:Chance(cfg.regShare) then reg = rng:Pick(cfg.regulars) end
  local pick
  if reg and rng:Chance(K.REG_FAV) then
    for _, m in ipairs(menu) do if m.key == reg.fav and fits(m.key) then pick = m end end
  end
  pick = pick or rng:Weighted(menu)
  if not fits(pick.key) then
    local ok = fitting()
    if #ok == 0 then return nil end
    pick = rng:Weighted(ok)
  end
  self.nextId = self.nextId + 1
  local t = { id = self.nextId, done = {}, age = 0 }
  t.parts = { pick.key }
  t.tier = pick.tier
  if cfg.two and not reg and rng:Chance(K.TWO_SHARE) and #menu > 1 then
    local second = rng:Weighted(menu)
    if not fits(pick.key, second.key) then
      local ok = fitting(pick.key)
      second = #ok > 0 and rng:Weighted(ok) or nil
    end
    if second then
      t.parts[2] = second.key
      t.tier = max(t.tier, second.tier)
      t.two = true
    end
  end
  t.vip = rng:Chance(cfg.vipChance)
  t.grilled = cfg.grill and not t.two and rng:Chance(K.GRILL_SHARE) or false
  t.reg = reg and reg.key or nil
  t.face = reg and reg.face or rng:Int(1, cfg.faces)
  t.who = reg and reg.name or rng:Pick(K.WALKINS)
  local pat = (K.PATIENCE - K.PATIENCE_TIER * (t.tier - 1)) * cfg.patience
  if t.two then pat = pat * K.TWO_PATIENCE end
  if t.vip then pat = pat * 0.5 end
  t.pat, t.patMax = pat, pat
  return t
end

-- the larder shelf: what the open tickets need, plus the decoys (fewer with the Labelled Larder)
-- (what the rail needs always comes first: decoys only take the slots left over)
function Shift:RebuildShelf(newDecoys)
  local need, _, order = openNeeds(self)
  local nd = max(0, K.DECOYS - min(2, self.cfg.larder >= 2 and (self.cfg.larder >= 3 and 2 or 1) or 0))
  nd = max(0, min(nd, K.SHELF - #order))
  if newDecoys or not self.decoys then
    self.decoys = {}
    local pool = {}
    for _, k in ipairs(allIngredients()) do if not need[k] then pool[#pool + 1] = k end end
    for _ = 1, nd do
      if #pool == 0 then break end
      local i = self.rng:Int(1, #pool)
      self.decoys[#self.decoys + 1] = table.remove(pool, i)
    end
  end
  local want = {}
  for _, k in ipairs(order) do want[k] = "need" end
  for i, k in ipairs(self.decoys) do if i <= nd and not want[k] then want[k] = "decoy" end end
  if self.cfg.larder >= 3 then
    -- sorted by ticket: left to right in the order the tickets came
    for i = 1, K.SHELF do self.shelf[i] = false end
    for i, k in ipairs(order) do if i <= K.SHELF then self.shelf[i] = { key = k } end end
    return
  end
  -- keep what still belongs where it is, take away the rest, put new things in the free slots
  local placed = {}
  for i = 1, K.SHELF do
    local s = self.shelf[i]
    if s and want[s.key] and not placed[s.key] then placed[s.key] = true; s.decoy = want[s.key] == "decoy"
    else self.shelf[i] = false end
  end
  local list = {}
  for _, k in ipairs(order) do list[#list + 1] = k end
  for _, k in ipairs(self.decoys) do list[#list + 1] = k end
  for _, k in ipairs(list) do
    if want[k] and not placed[k] then
      local free = {}
      for i = 1, K.SHELF do if not self.shelf[i] then free[#free + 1] = i end end
      if #free == 0 then break end
      local i = free[self.rng:Int(1, #free)]
      self.shelf[i] = { key = k, decoy = want[k] == "decoy" }
      placed[k] = true
    end
  end
end
function Shift:Shelf() return self.shelf end

function Shift:Spawn()
  if #self.tickets >= K.TICKETS then return false end
  local t = self:NewTicket()
  if not t then return false end
  self.tickets[#self.tickets + 1] = t
  self:RebuildShelf(true)
  self:Push("ticket", { ticket = t })
  return true
end

local function potRecipe(sh, p)
  local r = recipeOf(p.ing)
  if not r then return nil end
  for _, m in ipairs(sh.cfg.menu) do if m.key == r[1] then return r end end
  -- a real recipe off this shift's menu still cooks (no ticket will want it)
  return r
end
-- the pot's contents changed: a dish it can cook starts the ring from nothing
local function potChanged(sh, p)
  sh.potVer = (sh.potVer or 0) + 1
  p.r = potRecipe(sh, p)
  if #p.ing == 0 then p.phase = "empty"
  elseif p.r then p.phase = "cook"
  else p.phase = "fill" end
  p.t = 0
  if p.r then
    p.cookT = K.COOK_BASE + K.COOK_PER * #p.ing
    p.glowT = sh.cfg.glow
  end
end

function Shift:Step(dt)
  if self.done then return end
  dt = max(0, num(dt, 0))
  if not self.begun then return end
  self.t = self.t + dt
  local cfg = self.cfg
  -- tickets
  if self.t >= self.nextAt then
    if self:Spawn() then self.nextAt = self.t + cfg.interval * (0.75 + 0.5 * self.rng:Next())
    else self.nextAt = self.t + 0.5 end
  end
  for i = #self.tickets, 1, -1 do
    local t = self.tickets[i]
    t.age = t.age + dt
    t.pat = t.pat - dt
    if t.pat <= 0 then
      table.remove(self.tickets, i)
      self.walkouts = self.walkouts + 1
      self.combo = 0
      self:Push("walkout", { ticket = t, slot = i })
      self:RebuildShelf(false)
    end
  end
  -- pots
  for i, p in ipairs(self.pots) do
    if p.fire then
      p.fire.t = p.fire.t + dt
      if p.fire.t >= K.FIRE_SCORCH and #p.ing > 0 then
        p.ing = {}; potChanged(self, p)
        self:Push("scorch", { pot = i })
      end
    elseif p.phase == "cook" then
      p.t = p.t + dt
      if p.t >= p.cookT then p.phase = "glow"; p.t = p.t - p.cookT; self:Push("glow", { pot = i }) end
    elseif p.phase == "glow" then
      p.t = p.t + dt
      if p.t >= p.glowT then
        p.phase = "smoke"; p.t = 0; p.ing = {}; p.r = nil
        self.potVer = (self.potVer or 0) + 1
        self.burnt = self.burnt + 1
        self.combo = 0
        self:Push("burn", { pot = i })
        if self.rng:Chance(min(1, K.FIRE_FROM_BURN * cfg.fireMult)) then self:StartFire(i) end
      end
    elseif p.phase == "smoke" then
      p.t = p.t + dt
      if p.t >= K.SMOKE then potChanged(self, p) end
    end
  end
  -- the grill
  local g = self.grill
  if g then
    g.t = g.t + dt
    if g.t >= K.GRILL_SWEEP then
      self.grill = nil
      self.combo = 0
      self.burnt = self.burnt + 1
      self:Push("charred", { dish = g.dish })
    end
  end
  -- kitchen fires (rank 2 up)
  if cfg.fireRate > 0 and self.t > 8 and self.rng:Next() < dt * cfg.fireRate then
    local free = {}
    for i, p in ipairs(self.pots) do if not p.fire then free[#free + 1] = i end end
    if #free > 0 then self:StartFire(free[self.rng:Int(1, #free)]) end
  end
  if self.t >= self.dur then
    self.t = self.dur
    self.done = true
    self:Push("end")
  end
end

function Shift:StartFire(i)
  local p = self.pots[i]
  if not p or p.fire then return end
  p.fire = { t = 0, clicks = 0, need = self.cfg.fireClicks }
  self.potVer = (self.potVer or 0) + 1
  self.fires = self.fires + 1
  self:Push("fire", { pot = i })
end

function Shift:Begin()
  if self.begun then return end
  self.begun = true
  self:Push("begin")
end

local function live(sh) return sh.begun and not sh.done end

-- a pot that can take another ingredient: the selected one, else the first that can
local function canTake(p) return not p.fire and p.phase ~= "smoke" and #p.ing < 3 end
-- a pot already cooking (or glowing) keeps its dish unless the new ingredient makes another real
-- recipe of it (Spiced Wolf Meat and a boar steak become Westfall Stew)
local function busy(p, key)
  if not p.r then return false end
  local list = { key }
  for _, k in ipairs(p.ing) do list[#list + 1] = k end
  return not recipeOf(list)
end
K.PotBusy = busy
-- the pot the next `key` goes into (the shelf's hover ring shows it), or nil and why: "busy" when the
-- only pots with room are cooking a dish this ingredient would spoil (it never ruins a dish: take an
-- ingredient out of the pot to change it), "full" when no pot has room
function Shift:TargetPot(key)
  local p, idx = self.pots[self.sel], self.sel
  if not (p and canTake(p)) or busy(p, key) then
    -- an empty pot first, then one being filled
    p = nil
    for i, q in ipairs(self.pots) do if canTake(q) and #q.ing == 0 then p, idx = q, i; break end end
    if not p then for i, q in ipairs(self.pots) do if canTake(q) and not busy(q, key) then p, idx = q, i; break end end end
    if not p then
      for _, q in ipairs(self.pots) do if canTake(q) then return nil, "busy" end end
      return nil, "full"
    end
  end
  return idx, p
end
-- TargetPot for the shelf's hover ring and hint, worked out again only when the key, the picked pot or
-- a pot changed (so nothing is built while the cursor rests on a crate)
function Shift:HoverTarget(key)
  local c = self.hoverCache
  if not c then c = {}; self.hoverCache = c end
  local ver = self.potVer or 0
  if c.key ~= key or c.sel ~= self.sel or c.ver ~= ver then
    c.key, c.sel, c.ver = key, self.sel, ver
    c.idx, c.why = self:TargetPot(key)
  end
  return c.idx, c.why
end
function Shift:AddIng(key)
  if not live(self) or not TCF.MAT_BY_KEY[key] then return false end
  local idx, p = self:TargetPot(key)
  if not idx then self:Push("full", { busy = p == "busy", pots = #self.pots }); return false end
  self.sel = idx
  p.ing[#p.ing + 1] = key
  potChanged(self, p)
  self:Push("add", { pot = idx, key = key })
  return true, idx
end
function Shift:ClickShelf(i)
  local s = self.shelf[i]
  if not s then return false end
  return self:AddIng(s.key)
end
function Shift:RemoveIng(pi, slot)
  if not live(self) then return false end
  local p = self.pots[pi]
  if not p or p.fire or p.phase == "smoke" or not p.ing[slot] then return false end
  local key = table.remove(p.ing, slot)
  potChanged(self, p)
  self.sel = pi
  self:Push("remove", { pot = pi, key = key })
  return true
end

local function toPaw(sh, dish)
  if sh.paw then
    table.insert(sh.pass, 1, sh.paw)
    if #sh.pass > K.PASS then
      local lost = table.remove(sh.pass)
      sh:Push("drop", { dish = lost })
    end
  end
  sh.paw = dish
end

function Shift:ClickPot(i)
  if not live(self) then return false end
  local p = self.pots[i]
  if not p then return false end
  if p.fire then return self:ClickFire(i) end
  self.sel = i
  if p.phase ~= "glow" then self:Push("select", { pot = i }); return false end
  local mid = p.glowT / 2
  local perfect = abs(p.t - mid) <= self.cfg.perfectW / 2
  local r = p.r
  local dish = { key = r[1], tier = K.Tier(r), perfect = perfect, grilled = false }
  p.ing = {}; potChanged(self, p)
  toPaw(self, dish)
  self:Push("plate", { pot = i, dish = dish, perfect = perfect })
  return true, dish
end

function Shift:ClickFire(i)
  if not live(self) then return false end
  local p = self.pots[i]
  local f = p and p.fire
  if not f then return false end
  f.clicks = f.clicks + 1
  if f.clicks >= f.need then
    p.fire = nil
    self.potVer = (self.potVer or 0) + 1
    self.firesOut = self.firesOut + 1
    self.score = self.score + K.FIRE_PTS
    if self.cfg.flambe then self.flambe = true end
    self:Push("fireout", { pot = i, flambe = self.cfg.flambe })
  else
    self:Push("firehit", { pot = i, left = f.need - f.clicks })
  end
  return true
end

function Shift:ClickPass(i)
  if not live(self) then return false end
  local d = self.pass[i]
  if not d then return false end
  self.pass[i] = self.paw
  if not self.pass[i] then table.remove(self.pass, i) end
  self.paw = d
  self:Push("swap", { dish = d })
  return true
end

function Shift:ClickGrill()
  if not (live(self) and self.cfg.grill) then return false end
  local g = self.grill
  if g then
    local p = g.t / K.GRILL_SWEEP
    local good = p >= K.GRILL_LO and p <= K.GRILL_HI
    g.dish.grilled = true
    if not good then g.dish.perfect = false end
    self.grill = nil
    toPaw(self, g.dish)
    self:Push(good and "flip" or "scorched", { dish = g.dish })
    return true
  end
  local d = self.paw
  if not d or d.grilled then return false end
  self.paw = nil
  self.grill = { dish = d, t = 0 }
  self:Push("ongrill", { dish = d })
  return true
end

function Shift:ClickTicket(i)
  if not live(self) then return false end
  local t, d = self.tickets[i], self.paw
  if not (t and d) then return false end
  local part
  for j, k in ipairs(t.parts) do if not t.done[j] and k == d.key then part = j; break end end
  local cfg = self.cfg
  if not part or (t.grilled and not d.grilled) then
    self.paw = nil
    self.wrong = self.wrong + 1
    self.combo = 0
    t.frown = 1
    self:Push("wrong", { ticket = t, slot = i, dish = d, grill = part ~= nil })
    return false
  end
  self.paw = nil
  t.done[part] = true
  -- score: the dish's tier, patience left, Perfect, VIP, combo
  local patF = 0.6 + 0.4 * max(0, min(1, t.pat / t.patMax))
  local pts = K.DISH_PTS * K.TierPts(d.tier) * (d.perfect and K.PERFECT_PTS or 1) * (t.vip and K.VIP_PTS or 1) * patF
    * (1 + K.COMBO_PTS * min(self.combo, K.COMBO_PTS_CAP)) * (cfg.hard and K.HARD_PTS or 1)
  -- Kitchen Stars: 5 x tier x Q x V x combo x Gx x Sig x M (x a regular's favourite, x Flambe)
  local m = cfg.menuBy[d.key]
  local gx = 1
  if t.two then gx = 2.5 elseif t.grilled then gx = cfg.grillMult end
  local regMult = 1
  local reg = t.reg and K.REGULAR_BY_KEY[t.reg]
  local fav = reg and reg.fav == d.key
  if fav then regMult = cfg.regMult end
  local fl = self.flambe and 3 or 1
  self.flambe = false
  local stars = 5 * d.tier * (d.perfect and 1.5 or 1) * (t.vip and cfg.vipStars or 1)
    * (1 + 0.03 * min(self.combo, cfg.comboCap)) * gx * 1.05 ^ (m and m.sig or 0) * cfg.M * regMult * fl
  self.combo = self.combo + 1
  self.bestCombo = max(self.bestCombo, self.combo)
  self.score = self.score + pts
  self.stars = fin(self.stars + stars)
  self.served = self.served + 1
  if d.perfect then self.perfects = self.perfects + 1 end
  self.dishes[#self.dishes + 1] = d.key
  if d.perfect then self.specials[#self.specials + 1] = d.key end
  if fav then self.regs[t.reg] = (self.regs[t.reg] or 0) + ((d.perfect and cfg.corner >= 3) and 2 or 1) end
  local whole = true
  for j = 1, #t.parts do if not t.done[j] then whole = false end end
  self:Push("serve", { ticket = t, slot = i, dish = d, pts = pts, stars = stars, perfect = d.perfect, fav = fav, whole = whole, flambe = fl > 1 })
  if whole then
    table.remove(self.tickets, i)
    self:RebuildShelf(false)
  end
  return true
end

function Shift:Result()
  local ratio = self.cfg.par > 0 and self.score / self.cfg.par or 0
  return { score = self.score, par = self.cfg.par, ratio = ratio, stars = self.stars, served = self.served,
           perfects = self.perfects, walkouts = self.walkouts, wrong = self.wrong, burnt = self.burnt,
           fires = self.fires, firesOut = self.firesOut, bestCombo = self.bestCombo, secs = self.t }
end

---------------------------------------------------------------- a shift for the cat you play
-- steady income: every spot's income with no dish, potion or patrol-hide buff in it (pre-Renown). The
-- Workshop's x2 for a minute after hiding from a patrol is taken out family by family
function K.Steady(self)
  if not self.GatherIncome then return 0 end
  local inc = num(self:GatherIncome(), 0)
  if TCF.FAMILY_KEYS and self.WorkshopSpeedMult then
    for _, f in ipairs(TCF.FAMILY_KEYS) do
      local sp = num(self:WorkshopSpeedMult(f, 1), 1)
      if sp > 1 then inc = inc - num(self:GatherIncome(f), 0) * (1 - 1 / sp) end
    end
  end
  local fb = self.FoodBuff and num(self:FoodBuff("mining"), 1) or 1
  if fb > 0 then inc = inc / fb end
  return max(0, inc)
end
-- what the kit pays tips from: the steady income, never more than it was when the shift started
function K.PayIncome(self)
  local inc = K.Steady(self)
  if K.paySnap then inc = min(inc, K.paySnap) end
  return inc
end

function K.Config(self, st, opts)
  opts = opts or {}
  local free = opts.free
  local up = free and {} or st.up
  local rank = free and 1 or K.RankOf(st.pts)
  local pots = free and 1 or K.Pots(st)
  local menu = K.MenuFor(self, st, free)
  local menuBy = {}
  for _, m in ipairs(menu) do menuBy[m.key] = m end
  local known = free and 0 or K.KnownCount(self)
  local hard = (not free) and opts.hard and rank >= K.HARD_RANK or false
  local regs = {}
  if not free then for _, r in ipairs(K.REGULARS) do regs[#regs + 1] = r end end
  local blanket = up.blanket or 0
  local cfg = {
    seed = opts.seed, free = free, rank = rank, pots = pots, menu = menu, menuBy = menuBy, hard = hard,
    glow = K.GLOW + K.GLOW_PER * (up.pot or 0),
    perfectW = K.PERFECT * (1 + K.PERFECT_PER * (up.pot or 0)),
    patience = (hard and K.HARD_PATIENCE or 1) / max(0.36, 1 - 0.08 * (up.benches or 0)),
    vipChance = K.VIP_CHANCE + K.VIP_PER * (up.chalk or 0), vipStars = 2 + 0.1 * (up.chalk or 0),
    comboCap = 10 + 2 * (up.bell or 0),
    grill = rank >= 5 and (up.grill or 0) >= 1, grillMult = 3 + 0.5 * max(0, (up.grill or 0) - 1),
    two = rank >= 7 and (up.twodish or 0) >= 1,
    regulars = regs, regShare = K.REG_SHARE + K.REG_PER * (up.corner or 0), regMult = 1 + 0.03 * (up.corner or 0), corner = up.corner or 0,
    larder = up.larder or 0,
    fireClicks = max(3, 5 - blanket), flambe = blanket >= 3,
    fireRate = rank >= 2 and (hard and K.HARD_FIRES or 1) / K.FIRE_EVERY or 0, fireMult = hard and K.HARD_FIRES or 1,
    faces = known >= K.LUNCH and K.FACES or K.FACES_EARLY,
    par = K.Par(rank, hard, known >= K.DINNER),
    M = free and 1 or K.Mult(st),
  }
  -- orders come a little faster with every rank
  cfg.interval = K.SHIFT_SECS / (K.DISHES[pots] + 1) * (1 - 0.015 * (rank - 1))
  return cfg
end

function TCF:KitchenNewShift(opts)
  opts = opts or {}
  local st = self:KitchenState()
  local open = self:KitchenOpen()
  if not open then
    if st.freeTry then return nil, "Your free practice shift is used. Rush Hour opens with Cooking." end
    opts.free = true
  end
  local seed = opts.seed or PG.Hash(K.Cls(self) or "", PG.Day(), st.shifts, PG.Now(), math.random(1, 1e6))
  opts.seed = seed
  local sh = K.NewShift(K.Config(self, st, opts))
  sh.cls = K.Cls(self)
  sh.free = opts.free and true or false
  sh:RebuildShelf(true)
  return sh
end

-- the first click of a shift: the clock starts and a Fresh charge is used (unless saved)
function TCF:KitchenBegin(sh)
  if not sh or sh.begun then return sh and sh.fresh end
  -- a shift is made for one cat (its upgrades, rank and menu): another cat never starts it
  if sh.cls and sh.cls ~= K.Cls(self) then return nil, "That shift was made for another cat." end
  K.active = sh
  sh.base = K.Steady(self)
  local st = self:KitchenState()
  if sh.free or not self:KitchenOpen() or st.saveFresh then sh.fresh = false
  else sh.fresh = self:PGStartRound(KEY) and true or false end
  sh:Begin()
  return sh.fresh
end

local function line(t, text, col) t[#t + 1] = { text = text, color = col } end
local GOLD, GREEN, GREY, PURPLE, BLUE, ORANGE = { 1, 0.82, 0.2 }, { 0.4, 1, 0.4 }, { 0.75, 0.75, 0.75 }, { 0.75, 0.5, 1 }, { 0.5, 0.75, 1 }, { 1, 0.6, 0.25 }
K.COLORS = { GOLD = GOLD, GREEN = GREEN, GREY = GREY, PURPLE = PURPLE, BLUE = BLUE, ORANGE = ORANGE }
local function big(n) return TCF.BigInt and TCF.BigInt(floor(n or 0)) or tostring(floor(n or 0)) end
K.Big = big

-- every Kitchen Stars income goes through here
function K.AddStars(st, n)
  n = fin(n)
  st.stars = fin(st.stars + n)
  st.runStars = fin(st.runStars + n)
  st.lifeStars = fin(st.lifeStars + n)
  return n
end

-- the garden gets 2 minutes of the gardener's work, offline style (only the gardener acts)
function K.GardenTick(self)
  if not (self.ProfUnlocked and self:ProfUnlocked("herbalism")) then return false end
  if self:PGTake(KEY, "garden", 1, K.GARDEN_DAY, "day") < 1 then return false end
  for _, m in ipairs(TCF.PROF_MODULES or {}) do
    if m.key == "herbalism" and m.advance then pcall(m.advance, self, K.GARDEN_SECS, true); return true end
  end
  return false
end

-- the cat's highest owned spot of its main family (the rare find's tier)
local function bestSpot(self)
  local s = self:ProfState()
  local fam = self:MainProf()
  local best = 1
  for i, op in ipairs(s.ops and s.ops[fam] or {}) do if (op.n or 0) > 0 then best = i end end
  return best
end

function TCF:KitchenFinish(sh)
  if not sh or sh.paid then return sh and sh.res end
  -- always paid to the cat that started it, whichever cat is played now
  if sh.cls and sh.cls ~= K.Cls(self) and self.WithTradeClass then return self:WithTradeClass(sh.cls, TCF.KitchenFinish, sh) end
  sh.paid = true
  if K.active == sh then K.active = nil end
  sh.done = true
  local r = sh:Result()
  local medal = PG.Grade(KEY, r.ratio)
  local res = { shift = r, medal = medal, lines = {}, gold = 0, stars = 0, fresh = sh.fresh, free = sh.free, hard = sh.cfg.hard }
  sh.res = res
  local L = res.lines
  local st = self:KitchenState()
  if sh.free then
    st.freeTry = true
    line(L, "A free practice shift. Nothing is paid for it.", GREY)
    line(L, "Rush Hour opens for good with Cooking, the profession your cat learns as its business grows.", GREY)
    return res
  end
  if not self:KitchenOpen() or not sh.begun then return res end
  local db = self.db
  db.stats = db.stats or {}
  -- the Trade Quest counts a shift that ran its full time or at least a minute (not a dish served and left)
  if r.secs >= min(sh.dur - 0.5, K.QUEST_SECS) then
    db.stats.kitchenShifts = (tonumber(db.stats.kitchenShifts) or 0) + 1
  end
  db.stats.kitchenDishes = (tonumber(db.stats.kitchenDishes) or 0) + r.served
  st.shifts = st.shifts + 1
  st.served = st.served + r.served
  st.perfects = st.perfects + r.perfects
  st.bestScore = max(st.bestScore, floor(r.score))
  st.bestCombo = max(st.bestCombo, r.bestCombo)
  -- Kitchen Stars
  res.stars = K.AddStars(st, r.stars)
  if res.stars > 0 then line(L, string.format("+%s Kitchen Stars", big(res.stars)), GOLD) end
  self:PGRecordRun(KEY, r.stars, r.secs)
  -- medal points (15 a day per cat)
  if medal.pts > 0 then
    st.medals[medal.key] = (st.medals[medal.key] or 0) + 1
    local before = K.RankOf(st.pts)
    local got = self:PGTake(KEY, "medal", medal.pts, K.MEDAL_DAY, "day")
    st.pts = st.pts + got
    if got > 0 then line(L, string.format("%s medal: +%d rank point%s", medal.name, got, got == 1 and "" or "s"), medal.color)
    else line(L, string.format("%s medal. Rank points are full for today (%d a day).", medal.name, K.MEDAL_DAY), GREY) end
    local after = K.RankOf(st.pts)
    if after > before then res.rankUp = after; line(L, string.format("Kitchen rank %d: %s", after, K.RANKS[after].name), GOLD) end
  end
  -- Trade Gold tips: CAP x score / par of the steady income (10% for practice), one EarnGold
  local secs = K.TipCap(st) * min(1, max(0, r.ratio))
  if not sh.fresh then secs = secs * K.PRACTICE_SHARE end
  if secs > 0 then
    K.paySnap = sh.base or K.Steady(self)
    local ok, gold, paid = pcall(self.PGPay, self, KEY, secs)
    K.paySnap = nil
    if ok and gold and gold > 0 then
      res.gold, res.paidSecs = gold, paid
      line(L, string.format("+%s Trade Gold in tips%s", TCF.GoldStr and TCF.GoldStr(gold) or big(gold), sh.fresh and "" or " (practice: 10%)"), GOLD)
    elseif ok and paid and paid > 0 then
      line(L, "No tips yet: tips are paid in seconds of your cat's income, and it has none so far.", GREY)
    elseif ok then
      line(L, "No more tips today: the kitchen pays at most 25 minutes of your income a day.", GREY)
    end
  end
  -- Cooking skill: a roll per served dish (Fresh, and the first 5 practice shifts a day that served one)
  local teach = sh.fresh
  if not sh.fresh then teach = #sh.dishes > 0 and self:PGAddCount(KEY, "practice", 1, "day") <= K.SKILL_PRACTICE end
  if teach and self.ProfSkillUp then
    local before = self:ProfSkill("cooking")
    for _, k in ipairs(sh.dishes) do
      local rr = TCF.COOK_BY_KEY[k]
      if rr then self:ProfSkillUp("cooking", rr.teach or rr[5]) end
    end
    local gain = self:ProfSkill("cooking") - before
    if gain > 0 then line(L, string.format("+%d Cooking skill", gain), BLUE) end
  end
  -- Chef's Specials (Fresh only, combat and XP dishes, 3 a day)
  if sh.fresh then
    local odds = K.SpecialOdds(st)
    for _, k in ipairs(sh.specials) do
      local rr = TCF.COOK_BY_KEY[k]
      if rr and K.SPECIAL_KINDS[rr[6]] and math.random(odds) == 1 then
        if K.GiveSpecial(self, k) then line(L, "A Chef's Special: " .. rr[2], PURPLE) else break end
      end
    end
  end
  -- Gold medal extras
  if medal.key == "gold" then
    if sh.fresh then
      local coins = self:PGCoins(KEY, K.COINS_GOLD)
      if coins > 0 then res.coins = coins; line(L, string.format("+%d TapCoins (the first Gold of the day)", coins), ORANGE) end
    end
    -- once a day, out of the mini-games' shared daily reputation cap (TCF:PGRep)
    if self:PGUsed(KEY, "rep", "day") < 1 and self.AddGuildRep and self.CraftProf then
      local got = self:PGRep(K.REP_GOLD)
      if got > 0 then
        self:PGAddCount(KEY, "rep", 1, "day")
        local craft = self:CraftProf()
        self:AddGuildRep(craft, got)
        local gname = TCF.GUILDS and TCF.GUILDS[craft] and TCF.GUILDS[craft].name
        line(L, string.format("+%d %s reputation", got, gname or "guild"), BLUE)
      end
    end
    if sh.cfg.hard then
      local find = self:PGRareGive(KEY, bestSpot(self))
      if find then res.find = find; line(L, "Rare find: " .. find.name, PURPLE) end
    end
  end
  -- the garden (Fresh shifts, 3 a day)
  if sh.fresh and K.GardenTick(self) then line(L, "Your peelings fed the garden: 2 minutes of growth", GREEN) end
  -- the regulars
  for key, n in pairs(sh.regs) do
    local reg = K.REGULAR_BY_KEY[key]
    if reg then
      local before = st.regs[key] or 0
      st.regs[key] = before + n
      if before < K.REG_GOAL and st.regs[key] >= K.REG_GOAL and not st.gifts[key] then
        st.gifts[key] = true
        local txt = K.Gift(self, reg)
        line(L, string.format("%s left a gift: %s", reg.name, txt), PURPLE)
      end
    end
  end
  for _, l in ipairs(K.MilestoneLines(self)) do L[#L + 1] = l end
  if self.MarkDirty then self:MarkDirty() end
  return res
end

-- the view closed mid-shift: it is finished as it stands (a Fresh charge already used still pays)
function K.Abandon(self, sh)
  if not sh or sh.paid then return end
  if not sh.begun then if K.active == sh then K.active = nil end return end
  sh.done = true
  return self:KitchenFinish(sh)
end

-- a /reload, logout or disconnect mid-shift: the shift is finished as it stands, so a Fresh charge it
-- used still pays (PLAYER_LOGOUT comes before the saved data is written; the view's OnHide may not)
function K.OnLogout(self)
  local sh = K.active
  if sh and sh.begun and not sh.paid then pcall(K.Abandon, self, sh) end
end
do
  local f = CreateFrame and CreateFrame("Frame")
  if f and f.SetScript then
    pcall(f.RegisterEvent, f, "PLAYER_LOGOUT")   -- (pcall: the test mock doesn't list this event)
    f:SetScript("OnEvent", function() K.OnLogout(TCF) end)
  end
end

---------------------------------------------------------------- Chef's Specials (sp_<dish>)
-- kept in the Bag's Fish & Food tab, but never sold (Bag.lua: noSell) and never trimmed by the bag
for _, r in ipairs(TCF.COOK_RECIPES or {}) do
  if K.SPECIAL_KINDS[r[6]] then
    TCF.AddMat("sp_" .. r[1], "Chef's Special: " .. r[2], r[3], 0, "cooking")
    local m = TCF.MAT_BY_KEY["sp_" .. r[1]]
    m.noSell = true
    m.use = "eating, from the Regulars tab of Rush Hour"
  end
end
function K.GiveSpecial(self, dishKey)
  local r = TCF.COOK_BY_KEY[dishKey]
  if not (r and K.SPECIAL_KINDS[r[6]]) then return false end
  if self:PGTake(KEY, "special", 1, K.SPECIAL_DAY, "day") < 1 then return false end
  local s = self:ProfState()
  local k = "sp_" .. dishKey
  s.mats[k] = (s.mats[k] or 0) + 1
  return true
end
function K.Specials(self)
  local s = self:ProfState()
  local out = {}
  for _, r in ipairs(TCF.COOK_RECIPES or {}) do
    local n = s.mats["sp_" .. r[1]] or 0
    if n > 0 then out[#out + 1] = { key = r[1], r = r, n = n } end
  end
  return out
end
-- eat a Chef's Special: the dish's own Well Fed (one buff at a time, like EatDish)
function TCF:KitchenEatSpecial(dishKey)
  local r = TCF.COOK_BY_KEY[dishKey]
  local s = self:ProfState()
  local k = "sp_" .. tostring(dishKey)
  if not r or (s.mats[k] or 0) < 1 then return false end
  local c = self:CookState()
  s.mats[k] = s.mats[k] - 1
  c.buff = { key = dishKey, kind = r[6], value = r[7], ["until"] = time() + r[8] * 60 }
  if self.Print then self:Print(string.format("Chef's Special: +%d%% %s for %d minutes.", r[7] * 100, TCF.BUFF_TEXT[r[6]], r[8]), true) end
  if self.PlaySound then self:PlaySound("click") end
  if self.MarkDirty then self:MarkDirty() end
  return true
end

---------------------------------------------------------------- regulars' gifts
-- what K.Gift would give now: short (the card) and long (the tooltip). It changes nothing.
function K.GiftPreview(self, reg)
  local kind = reg.gift
  if kind == "cos" then
    local a = self:PGAccount(KEY)
    if not (a.cos and a.cos.kitchen_spice) then return "the Pinch of Spice tap effect", "the Pinch of Spice tap effect, once for the account" end
    kind = "special"
  end
  if kind == "hint" then
    local st, c = self:KitchenState(), self:CookState()
    for _, r in ipairs(TCF.COOK_RECIPES) do
      if not c.known[r[1]] and not st.hints[r[1]] then return "a recipe hint", "a recipe hint: the ingredients of a dish your cat doesn't know yet" end
    end
  end
  local fav = TCF.COOK_BY_KEY[reg.fav]
  return "a Chef's Special", string.format("a Chef's Special, %s (or Kitchen Stars when today's %d Chef's Specials are made)",
    fav and fav[2] or "their favourite", K.SPECIAL_DAY)
end
function K.Gift(self, reg)
  local st = self:KitchenState()
  if reg.gift == "cos" then
    if K.GrantCos(self, "kitchen_spice") then return "the Pinch of Spice tap effect" end
    reg = { gift = "special", fav = reg.fav }
  end
  if reg.gift == "hint" then
    local c = self:CookState()
    for _, r in ipairs(TCF.COOK_RECIPES) do
      if not c.known[r[1]] and not st.hints[r[1]] then
        st.hints[r[1]] = true
        local parts = {}
        for _, ing in ipairs(r[4]) do parts[#parts + 1] = TCF.MAT_BY_KEY[ing] and TCF.MAT_BY_KEY[ing].name or ing end
        return string.format("a recipe hint, %s is %s", r[2], table.concat(parts, " + "))
      end
    end
  end
  -- a Chef's Special of their favourite (inside the 3 a day), else a purse of Kitchen Stars
  local fav = TCF.COOK_BY_KEY[reg.fav]
  if fav and K.GiveSpecial(self, reg.fav) then return "a Chef's Special, " .. fav[2] end
  local n = K.AddStars(st, K.SV(self, st))
  return string.format("%s Kitchen Stars", big(n))
end

---------------------------------------------------------------- cosmetics, titles, the Monument
-- once per account (db.kitchen.cos), into the collection of the cat that earned it (db.owned is
-- that cat's collection: TCF.VIRTUAL), never through GrantItem (no duplicate salvage)
function K.GrantCos(self, id)
  local it = TCF.ITEMS and TCF.ITEMS[id]
  if not it then return false end
  local a = self:PGAccount(KEY)
  if a.cos[id] then return false end
  a.cos[id] = true
  local owned = self.Owned and self:Owned() or (self.db and self.db.owned)
  if owned and not owned[id] then owned[id] = 1 end
  if self.NoteItemSource then pcall(self.NoteItemSource, self, id, "Rush Hour") end
  if self.Print and not self.tradeQuiet then
    self:Print(string.format("Rush Hour at the Lion's Pride: %s. Wear it from the Appearance tab.", TCF.ItemLink and TCF.ItemLink(it) or it.name), true)
  end
  if self.ShowLootReveal and not self.tradeQuiet then pcall(self.ShowLootReveal, self, it, true, 0, "Rush Hour") end
  if self.MarkDirty then self:MarkDirty() end
  return true
end
local function coinsOnce(self, flag, n)
  if n and n > 0 and self:PGOnce(KEY, "coins_" .. flag, "account") and self.AddCoins then
    self:AddCoins(n)
    K.msCoins = (K.msCoins or 0) + n   -- (K.MilestoneLines says so on the card)
    return n
  end
  return 0
end
K.CoinsOnce = coinsOnce
local function title(self, t) if self.EarnTitle then self:EarnTitle(t) end end
-- a Monument plaque: 1,800 s of this cat's steady income straight into the Monument (not through
-- EarnGold: no Renown, no Monument bonus), the first cat on the account at each plaque only
function K.Plaque(self, n)
  local flag = "plaque" .. n
  if self:PGHasOnce(KEY, flag, "account") then return 0 end
  if not (self.MonumentPour and self.ProfState) then return 0 end
  local amount = K.Steady(self) * K.PLAQUE_SECS
  if amount <= 0 then return 0 end
  local s = self:ProfState()
  local gold, quiet = s.gold, self.tradeQuiet
  -- poured as a gift: the cat's own Trade Gold is put back exactly as it was
  s.gold = gold + amount
  self.tradeQuiet = true
  local ok, done = pcall(self.MonumentPour, self, amount)
  -- what the Monument really took (it can take less when only the last tiers are left)
  local poured = (ok and done == true) and math.max(0, (gold + amount) - (tonumber(s.gold) or 0)) or 0
  self.tradeQuiet = quiet
  s.gold = gold
  -- the account's plaque is used up only by a pour that worked (a finished Monument keeps it)
  if poured <= 0 then return 0 end
  self:PGOnce(KEY, flag, "account")
  if self.Print and not quiet then
    self:Print(string.format("A Rush Hour plaque on your Monument: %s Trade Gold of building.", TCF.GoldStr and TCF.GoldStr(poured) or big(poured)), true)
  end
  return poured
end

local MILESTONES = {}
-- text: what the milestone gives (lists); note: what the result card and chat say when it is reached
-- (the TapCoins get a line of their own, only when this account really gets them)
local function addMS(key, name, test, reward, text, note)
  MILESTONES[#MILESTONES + 1] = { key = key, name = name, test = test, reward = reward, text = text, note = note }
end
for i = 2, #K.RANKS do
  local row = K.RANKS[i]
  local opens = "Opens " .. (row.opens or "more of the kitchen") .. "."
  addMS("rank" .. i, row.name, function(self, st) return K.RankOf(st.pts) >= i end, function(self, st)
    if row.coins then coinsOnce(self, "rank" .. i, row.coins) end
    if row.cos then K.GrantCos(self, row.cos) end
    if row.title then title(self, row.title) end
  end, opens .. (row.coins and string.format(" %d TapCoins once for the account.", row.coins) or ""), row.name .. " " .. opens:sub(1, 1):lower() .. opens:sub(2))
end
addMS("toque1", "First Toque", function(self, st) return st.toques >= 1 end, function(self) coinsOnce(self, "toque1", 100) end,
  "Your first Toque: 100 TapCoins once for the account.", "Your first Toque.")
addMS("toque25", "25 Toques", function(self, st) return st.toques >= 25 end, function(self) title(self, "the Toque"); K.Plaque(self, 25) end,
  "The title the Toque and the first Monument plaque.", "25 Toques: the title the Toque.")
addMS("toque60", "60 Toques", function(self, st) return st.toques >= 60 end, function(self) K.Plaque(self, 60) end,
  "The second Monument plaque and the gilded lion statue.", "60 Toques: the gilded lion statue.")
addMS("toque100", "100 Toques", function(self, st) return st.toques >= 100 end, function(self) title(self, "Head Chef of the Lion's Pride"); K.Plaque(self, 100) end,
  "The title Head Chef of the Lion's Pride and the third Monument plaque.", "100 Toques: the title Head Chef of the Lion's Pride.")
addMS("grand", "Grand Gourmet", function(self, st)
  return st.toques >= 150 and K.BookCount(st) >= #K.REGULARS and K.WallCount(st) >= #TCF.COOK_RECIPES
end, function(self) title(self, "Grand Gourmet") end, "150 Toques, a full Regulars book and every plate on the Signature Wall.", "The title Grand Gourmet.")
addMS("ladle", "Golden Ladle", function(self, st) return st.lifeStars >= 1e9 end, function(self) K.GrantCos(self, "kitchen_ladle") end,
  "A billion Kitchen Stars: the Golden Ladle, once for the account.", "A billion Kitchen Stars ever.")

-- checks the milestones and returns what to tell the player: { text, color } lines
function K.MilestoneLines(self)
  local out = {}
  if not self.PGCheckMilestones then return out end
  K.msCoins = 0
  local ok, hit = pcall(self.PGCheckMilestones, self, KEY)
  local coins = K.msCoins or 0
  K.msCoins = nil
  for _, m in ipairs(ok and hit or {}) do
    local text = m.note or m.text
    if text then out[#out + 1] = { text = text, color = GOLD } end
  end
  if coins > 0 then out[#out + 1] = { text = string.format("+%d TapCoins, a one-time reward for the account", coins), color = ORANGE } end
  return out
end

function K.DecorOn(st, d)
  return st.lifeStars >= d.life or (d.toques and st.toques >= d.toques) or false
end

---------------------------------------------------------------- the Night Crew (the kit's idle helper)
function K.CrewEvery(lvl) return K.CREW_EVERY * K.CREW_SPEED ^ (max(1, lvl) - 1) end
function K.CrewQ(lvl) return K.CREW_Q + K.CREW_Q_PER * (max(1, lvl) - 1) end
-- Kitchen Stars a crew shift: crewQ x SV, never more than crewQ x your best shifts (the kit's ref)
function K.CrewShiftStars(self, st, ref)
  local lvl = st.up.crew or 0
  if lvl < 1 then return 0 end
  ref = ref or self:PGRef(KEY)
  return K.CrewQ(lvl) * min(K.SV(self, st), num(ref, 0))
end
function K.CellarSecs(st) return min(86400, K.CELLAR_BASE + K.CELLAR_PER * (st.up.cellar or 0)) end
local function crewRate(self, st, ref)
  local lvl = st.up.crew or 0
  if lvl < 1 then return 0 end
  -- the crew pauses while you run a shift yourself
  if K.active and K.active.begun and not K.active.done and K.active.cls == K.Cls(self) then return 0 end
  return K.CrewShiftStars(self, st, ref) / K.CrewEvery(lvl)
end
function TCF:KitchenCollect()
  local st = self:KitchenState()
  local per = K.CrewShiftStars(self, st)
  local whole, extra = self:PGIdleCollect(KEY)
  local shifts = (st.crewFrac or 0) + num(extra and extra.shifts, 0)
  local n = floor(shifts + 1e-9)
  st.crewFrac = max(0, shifts - n)
  local gold = 0
  if n > 0 and self:KitchenOpen() then
    -- 15 s of tips a crew shift, 180 a day, inside the kitchen's 1,500 a day (checked at payout)
    local secs = self:PGTake(KEY, "crewsec", n * K.CREW_TIP, K.CREW_TIP_DAY, "day")
    if secs > 0 then
      K.paySnap = nil
      local ok, g = pcall(self.PGPay, self, KEY, secs)
      if ok then gold = g or 0 end
    end
  end
  if (whole > 0 or n > 0) and self.PGCheckMilestones then self:PGCheckMilestones(KEY) end
  return whole, n, gold, per
end

---------------------------------------------------------------- Hang Up the Apron (Toques)
function TCF:KitchenToquesGain(st)
  st = st or self:KitchenState()
  return max(0, K.Toques(st.lifeStars) - st.toques)
end
function TCF:KitchenApronCan(st)
  st = st or self:KitchenState()
  if K.RankOf(st.pts) < K.APRON_RANK then return false, "Hang Up the Apron opens at kitchen rank 6 (Saucier)." end
  if st.runStars < K.APRON_RUN then return false, string.format("This run needs 1 million Kitchen Stars first (%s so far).", big(st.runStars)) end
  if self:KitchenToquesGain(st) < 1 then return false, "Earn more Kitchen Stars for your next Toque first." end
  local wait = num(st.lastApron, 0) + K.APRON_WAIT - PG.Now()
  if st.lastApron and st.lastApron > 0 and wait > 0 then return false, "You can hang up the apron again in " .. PG.Clock(wait) .. "." end
  if K.active and K.active.cls == K.Cls(self) and K.active.begun and not K.active.done then return false, "Finish your shift first." end
  return true
end
function TCF:KitchenApron()
  local st = self:KitchenState()
  local ok, why = self:KitchenApronCan(st)
  if not ok then return false, why end
  local gain = self:KitchenToquesGain(st)
  local T = st.toques + gain
  local keep = {}
  if T >= 1 then keep.larder, keep.burner = st.up.larder, st.up.burner end
  if T >= 3 then keep.crew, keep.cellar = floor((st.up.crew or 0) / 2), floor((st.up.cellar or 0) / 2) end
  st.up = {}
  for k, v in pairs(keep) do if v and v > 0 then st.up[k] = v end end
  st.sig = {}
  st.toques = T
  st.stars = T >= 6 and min(1e6, 1000 * T) or 0
  st.runStars = 0
  st.aprons = st.aprons + 1
  st.lastApron = PG.Now()
  -- the kit's run bookkeeping: the best shifts start over, every cap and charge is kept
  st.pg.best = {}
  st.pg.runs = (st.pg.runs or 0) + 1
  local lines = K.MilestoneLines(self)
  if self.MarkDirty then self:MarkDirty() end
  return gain, lines
end

---------------------------------------------------------------- test boosts
local function eachKnown(self) local c = self:CookState(); for _, r in ipairs(TCF.COOK_RECIPES) do c.known[r[1]] = true end end
K.BOOSTS = {
  { key = "kitchen_stars", label = "+1M Kitchen Stars", all = true, fn = function(self) K.AddStars(self:KitchenState(), 1e6) end },
  { key = "kitchen_stars_big", label = "+1T Kitchen Stars", fn = function(self) K.AddStars(self:KitchenState(), 1e12) end },
  { key = "kitchen_rank", label = "Kitchen rank 10", all = true, fn = function(self)
      local st = self:KitchenState(); st.pts = max(st.pts, K.RANKS[#K.RANKS].pts); self:PGCheckMilestones(KEY)
    end },
  { key = "kitchen_maxup", label = "Max every kitchen upgrade", all = true, fn = function(self)
      local st = self:KitchenState()
      for _, u in ipairs(K.UPGRADES) do st.up[u.key] = u.key == "gilded" and max(st.up.gilded or 0, 10) or u.max end
      self:PGCheckMilestones(KEY)
    end },
  { key = "kitchen_recipes", label = "Know every recipe", all = true, fn = function(self) eachKnown(self) end },
  { key = "kitchen_sig", label = "Every Signature to 20", fn = function(self)
      local st = self:KitchenState()
      for _, r in ipairs(TCF.COOK_RECIPES) do st.sig[r[1]] = K.SIG_MAX; st.wall[r[1]] = true end
      self:PGCheckMilestones(KEY)
    end },
  { key = "kitchen_toques", label = "+25 Toques", fn = function(self)
      local st = self:KitchenState(); st.toques = st.toques + 25
      -- lifetime Stars to match, so the next Toque is still ahead
      local need = K.TOQUE_DIV * 2 ^ (st.toques / K.TOQUE_K)
      st.lifeStars = max(st.lifeStars, need)
      self:PGCheckMilestones(KEY)
    end },
  { key = "kitchen_regulars", label = "Every regular one dish from a gift", fn = function(self)
      local st = self:KitchenState()
      for _, r in ipairs(K.REGULARS) do if not st.gifts[r.key] then st.regs[r.key] = max(st.regs[r.key] or 0, K.REG_GOAL - 1) end end
    end },
  { key = "kitchen_apron", label = "Hang up the apron again now", all = true, fn = function(self) self:KitchenState().lastApron = nil end },
  { key = "kitchen_free", label = "Give back the free practice shift", all = true, fn = function(self) self:KitchenState().freeTry = nil end },
  { key = "kitchen_specials", label = "+3 Chef's Specials", fn = function(self)
      local s = self:ProfState()
      for _, k in ipairs({ "d_raptor", "d_chili", "d_mightfish" }) do s.mats["sp_" .. k] = (s.mats["sp_" .. k] or 0) + 1 end
    end },
}
-- New day (test tools): nothing of the kitchen's own outlives the kit's day counters, which the kit
-- resets; the crew's leftover share of a shift starts over too
function K.TestDayReset(self)
  for _, cl in ipairs(TCF.TradeClasses and self.db and TCF.TradeClasses(self) or {}) do
    pcall(self.WithTradeClass, self, cl, function(me)
      local s = me:ProfState()
      local st = type(s.kitchen) == "table" and s.kitchen
      if st and type(st.pg) == "table" then st.pg.day, st.pg.d = nil, {} end
    end)
  end
  local a = self.db and self.db.kitchen
  if type(a) == "table" and type(a.pg) == "table" then a.pg.day, a.pg.d = nil, {} end
end

---------------------------------------------------------------- the kit registration
K.def = PG.Register({
  key = KEY, name = "Rush Hour", field = "kitchen", account = "kitchen",
  open = function(self) return self:KitchenOpen() end,
  family = function(self) return K.PayIncome(self) end,
  defaults = defaults, repair = repair,
  accountDefaults = function() return { cos = {} } end, accountRepair = accountRepair,
  charges = { max = K.FRESH_MAX, every = K.FRESH_EVERY },
  grades = K.MEDALS,
  -- every kitchen tip (Fresh, practice, crew) inside 1,500 seconds a day per cat
  pay = { full = K.DAY_CAP, hard = K.DAY_CAP, taper = 0 },
  coins = { day = K.COINS_GOLD },
  rare = { day = 1, account = 3 },
  idle = {
    best = 3, unit = "Kitchen Stars",
    bank = function(self, st) return K.CellarSecs(st) end,
    rate = crewRate,
    -- crew shifts worked, for their tips (paid when you collect)
    produce = function(self, st, added, cart)
      local per = K.CrewShiftStars(self, st)
      if per > 0 then cart.extra.shifts = num(cart.extra.shifts, 0) + added / per end
    end,
    collect = function(self, st, whole, extra) K.AddStars(st, whole) end,
  },
  milestones = MILESTONES,
  boosts = K.BOOSTS,
  -- two cats of one class merged (an old save): the higher of everything, nothing summed
  merge = function(a, b)
    for _, k in ipairs({ "lifeStars", "pts", "toques", "aprons", "shifts", "served", "perfects", "bestScore", "bestCombo", "lastApron" }) do
      b[k] = max(num(b[k], 0), num(a[k], 0))
    end
    for _, t in ipairs({ "up", "sig", "regs" }) do
      if type(a[t]) == "table" then
        b[t] = type(b[t]) == "table" and b[t] or {}
        for k, v in pairs(a[t]) do if num(v) then b[t][k] = max(num(b[t][k], 0), num(v, 0)) end end
      end
    end
    for _, t in ipairs({ "gifts", "wall", "hints" }) do
      if type(a[t]) == "table" then
        b[t] = type(b[t]) == "table" and b[t] or {}
        for k, v in pairs(a[t]) do if v then b[t][k] = true end end
      end
    end
  end,
})

---------------------------------------------------------------- cosmetics
local function addItem(it)
  if not TCF.ITEMS or TCF.ITEMS[it.id] then return TCF.ITEMS and TCF.ITEMS[it.id] end
  it.price = TCF.RARITY[it.rarity].price
  TCF.ITEMS[it.id] = it
  TCF.ITEM_LIST[#TCF.ITEM_LIST + 1] = it
  return it
end
addItem({ id = "kitchen_apron", slot = "chest", art = "kitchen_apron", name = "Lion's Pride Apron", rarity = 3, c1 = { 1, 1, 1 }, c2 = { 1, 1, 1 },
  icon = "INV_Chest_Cloth_04", source = "kitchen" })
addItem({ id = "kitchen_skillet", slot = "off", art = "kitchen_skillet", name = "Flaming Skillet", rarity = 4, c1 = { 1, 1, 1 }, c2 = { 1, 1, 1 },
  icon = "INV_Misc_Food_59", source = "kitchen" })
addItem({ id = "kitchen_ladle", slot = "main", art = "kitchen_ladle", name = "Golden Ladle", rarity = 4, c1 = { 1, 1, 1 }, c2 = { 1, 1, 1 },
  icon = "INV_Misc_Food_33", source = "kitchen" })
addItem({ id = "kitchen_spice", slot = "tap", art = "kitchen_spice", name = "Pinch of Spice", rarity = 3, c1 = { 1, 0.75, 0.35 },
  icon = "INV_Misc_Food_Wheat_02", source = "kitchen" })
TCF.ITEM_SOURCE_LINES = TCF.ITEM_SOURCE_LINES or {}
TCF.ITEM_SOURCE_LINES.kitchen = function(self, it)
  local c = K.COSMETICS[it.id]
  return { c and c.how or "Earned in Rush Hour at the Lion's Pride (Cooking)." }
end

---------------------------------------------------------------- Trade Quests
if TCF.QUEST_COUNTERS then
  TCF.QUEST_COUNTERS.kitchenShifts = function(db) return tonumber(db.stats and db.stats.kitchenShifts) or 0 end
end
if TCF.QUEST_COUNTER_OPEN then
  -- offered when one of the account's cats has Cooking open
  TCF.QUEST_COUNTER_OPEN.kitchenShifts = function(self)
    if not (self.db and TCF.TradeClasses and self.WithTradeClass) then return false end
    for _, cl in ipairs(TCF.TradeClasses(self)) do
      local ok, yes = pcall(self.WithTradeClass, self, cl, function(me) return me:ProfUnlocked("cooking") end)
      if ok and yes then return true end
    end
    return false
  end
end
if TCF.QUEST_TEMPLATES and TCF.QUEST_TEMPLATES.daily then
  local have = false
  for _, t in ipairs(TCF.QUEST_TEMPLATES.daily) do if t[3] == "kitchenShifts" then have = true end end
  if not have then
    table.insert(TCF.QUEST_TEMPLATES.daily, { "Lunch at the Lion's Pride", "Work %s Rush Hour shift(s) in the kitchen, a minute or more each.", "kitchenShifts", { 2, 4 }, { 25, 45 }, "INV_Misc_Food_15" })
  end
end

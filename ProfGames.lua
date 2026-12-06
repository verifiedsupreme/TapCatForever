-- TapCatForever: the profession mini-games' shared rules kit (1.8.0). Frame-free, so the lupa
-- harness can drive every rule without a single frame. UI_ProfGames.lua is the drawing half.
-- Used by Deepdelve, Pattern Stitch, The Rare Hunt, Cross-Pollination and Rush Hour.
--
-- Guardrails the kit enforces for every game (the 1.8.0 plan):
--   * Trade Gold is paid in seconds of the cat's own pre-Renown income, through EarnGold ONCE
--     (Renown, the Hall of Renown and the Monument apply there and nowhere else).
--   * Daily caps per cat (gold seconds, rare finds) and per account (TapCoins, chests, anything an
--     alt could farm). Days and weeks run on the realm clock (TCF.ProfNow); a clock that goes back
--     never refills a cap.
--   * The idle helper works at a share of the cat's BEST runs, through ProfAdvance (24 h offline
--     cap, every cat caught up by ProfCatchUp), into a cart that holds at most 24 h of output.
--     It never pays rare finds or TapCoins, and Trade Gold only into a game's idle pool with its
--     own small daily cap (PG.inIdle makes every other call refuse).
--   * The kit's PROF_MODULES entry has no `reset`: selling the business never touches a game.
--   * Prestige keeps every daily and weekly counter and the charges: a reset never refills a cap.
--
-- API (TCF.PG is the namespace; TCF:PG* methods act on the cat you play, or TCF.tradeClass's cat
-- inside TCF:WithTradeClass, like every profession call)
--   Games
--     TCF.PG.Register(def) -> def          def fields (all optional except key):
--       key        unique id, also the boost key prefix ("dd", "ps", "hunt", "grove", "kitchen")
--       name       shown name ("Deepdelve")
--       field      per-cat table in the trade state, s[field] (default key)
--       account    account table, TCF.db[account] (default field)
--       prof       profession that must be open (TCF:ProfUnlocked); nil: open to every cat
--       open       function(self) -> bool, replaces the prof check
--       family     whose income pays: nil = all the cat's spots (GatherIncome()), "own" = the
--                  cat's main family, or a family key ("cloth"); or function(self) -> income/s
--       defaults   function() -> a fresh per-cat table (the kit adds .pg itself)
--       repair     function(st) fixes bad types in an old or broken per-cat table
--       accountDefaults / accountRepair   the same for the account table
--       charges    { max = 4 or fn(self, st), every = secs or fn(self, st), start = n,
--                    overflow = false }; nil: no Fresh charges (every round counts as Fresh, as in
--                  Deepdelve). overflow = true: the clock keeps running while every charge is
--                  ready, and each charge that would come past the most is counted in st.pg.ch.over
--                  for the game to use (Cross-Pollination's hive spends only those)
--       grades     list best first, { key, name, min (score 0-1), secs, mult, color = {r,g,b} }
--                  (default TCF.PG.GRADES: S, A, B, C)
--       pay        { full = 7200, taper = 0.25, hard = 10800, floor = 1e4, payouts = n,
--                    practice = 0, pools = { name = { full, taper, hard, floor, payouts, idle } } }
--                  daily gold seconds per cat: full rate up to `full`, then `taper` up to
--                  `hard`, nothing after; payouts = Fresh payouts a day at most. A game (or a
--                  pool) that names no `full` gets the defaults 7,200 / 25% / 10,800 (PG.PAY_DEFAULT);
--                  only `uncapped = true` turns the daily cap off. Each named pool has its own
--                  day counter and caps (a pack hunt, a Bolt); a pool with idle = true is the only
--                  gold idle code may pay (with that pool's own cap, never uncapped)
--       coins      { day = 40 } TapCoins a day per account from this game; every game together
--                  also stays inside one shared cap of PG.COINS_DAY (40) a day per account
--       rare       { day = 2, account = n, pity = 12 or fn(self, st) } rare finds a day per cat
--                  and (optional) per account, pity tries
--       chests     { big = 2, pouches = 5 } chests a week per account
--       idle       { best = 3, strict = false, minSecs = 90, share = fn(self, st) -> fraction,
--                    rate = fn(self, st, ref) -> units/s (replaces ref * share),
--                    ceiling = fn(self, st, ref) -> most units/s, offline = 1 or fn(self, st)
--                    (rate multiplier away), bank = 86400 or fn(self, st) -> secs (the cart holds this many
--                    seconds of output, 24 h at most),
--                    produce = fn(self, st, added, cart) side goods into cart.extra,
--                    collect = fn(self, st, whole, extra) puts the cart into the game,
--                    unit = "Glimmer" }
--       prestige   { div, exp = 0.5, min = 1, life = fn(st), held = fn(st),
--                    can = fn(self, st) -> ok, why, apply = fn(self, st, gain) }
--       milestones list of { key, name, test = fn(self, st) -> bool,
--                    reward = fn(self, st, firstOnAccount) } (one-time per cat; the account flag
--                    tells the reward whether account-wide one-time gifts are still due)
--       merge      fn(src, dst) merges two cats' per-cat tables (old split saves)
--       boosts     list of { key, label, fn, all } test boosts of the game itself
--     TCF.PG.Get(key) -> def           TCF.PG.ORDER: every def in register order
--     TCF:PGState(key, class) -> st     the per-cat table, made and repaired lazily (st.pg: the kit's)
--     TCF:PGAccount(key) -> a           the account table (a.pg: the kit's)
--     TCF:PGOpen(key) -> bool
--   Clock
--     TCF.PG.Now()  TCF.PG.Day(t)  TCF.PG.Week(t) (weeks start on Tuesday, 00:00 realm UTC)
--     TCF.PG.DayResetIn(t)  TCF.PG.WeekResetIn(t)  TCF.PG.Clock(secs) -> "2 h 05 min"
--   Counters (daily or weekly, per cat or per account)
--     TCF:PGUsed(key, name, period, per) -> n            period "day" | "week", per "cat" | "account"
--                                    | "shared" (one account table for every game, TCF.db.pgkit)
--                                    | "catshared" (one table per cat for every game; key unused)
--     TCF:PGAddCount(key, name, n, period, per) -> new total
--     TCF:PGTake(key, name, want, cap, period, per) -> granted (adds it; never past cap)
--     TCF:PGRep(want) -> granted   guild reputation, PG.REP_DAY a day per cat shared by the games that pay
--                                  through it (Pattern Stitch, Cross-Pollination, Rush Hour; Rare Hunt
--                                  keeps its own larger limits, HuntData.lua)
--     TCF:PGRepLeft() -> reputation still payable today
--     TCF:PGOnce(key, flag, per) -> true the first time only (marks it)
--     TCF:PGHasOnce(key, flag, per) -> bool
--   Fresh charges
--     TCF:PGCharges(key) -> n, max, nextIn     TCF:PGUseCharge(key) -> bool
--     TCF:PGAddCharges(key, n)                  TCF:PGRefill(key)
--     TCF.PG.ChargeEvery(self, key) -> seconds a charge takes to come back now
--   Rounds and grades
--     TCF.PG.Grade(key, score) -> grade row     TCF.PG.GradeByKey(key, gradeKey)
--     TCF:PGStartRound(key) -> fresh (uses a charge when the game has them)
--     TCF:PGFinishRound(key, score, fresh, opts) -> { grade, gold, secs, fresh }
--     TCF.PG.NewRound(phases) round state machine (see below)
--   Trade Gold in seconds of income
--     TCF:PGIncome(key) -> pre-Renown income/s of the game's family
--     TCF.PG.CapSeconds(used, add, pay) -> paid seconds (pure)
--     TCF:PGPayable(key, secs, pool) -> seconds that would be paid now
--     TCF:PGPay(key, secs, opts) -> gold, paidSecs  opts.uncapped (outside the daily cap, as
--                                    cache gold), opts.payout (counts a Fresh payout),
--                                    opts.pool (a named pool of pay.pools; nil: the main one)
--     TCF:PGPayLeft(key, pool) -> full-rate seconds left today, all seconds left today
--   Rare finds (daily cap per cat and per account, pity)
--     TCF:PGRareRoll(key, spot, chance, opts) -> find or nil (pity counts misses; opts.noPity:
--                                    this roll neither counts nor cashes in pity)
--     TCF:PGRareGive(key, spotOrKey, opts) -> find or nil (the cat's own family's find of that
--                                    tier; respects the caps and resets pity; opts.uncapped: a
--                                    find on top of the caps, as a cache's, pity untouched)
--     TCF:PGRareLeft(key) -> finds left today     TCF:PGPity(key) -> misses, pity target
--   TapCoins and chests (per account)
--     TCF:PGCoins(key, n) -> granted           TCF:PGCoinsLeft(key)
--     TCF:PGChestDrop(key, chestKey, source) -> "chest" | "pouch" | nil (weekly caps; a capped
--                                    big chest becomes a pouch, a capped pouch gives nothing);
--                                    a pouch paid as Prize Tickets adds tickets, jarCoins (what
--                                    AddTickets gave: TapCoins once the Ticket Jar is full)
--   Best runs and the idle helper
--     TCF:PGRecordRun(key, value, secs) -> entered, ref
--     TCF:PGRef(key) -> the average of the N best runs (strict: missing runs count as 0)
--     TCF:PGIdleRate(key) -> units a second      TCF:PGIdleCart(key) -> cart {amt, extra, full}
--     TCF:PGIdleCap(key) -> most the cart holds  TCF:PGIdleCollect(key) -> whole, extra
--   Prestige and milestones
--     TCF.PG.PrestigeTotal(life, div, exp)       TCF:PGPrestigeGain(key)
--     TCF:PGPrestige(key) -> gain or false, why  TCF:PGCheckMilestones(key) -> list reached now
--   Helpers
--     TCF.PG.NewRNG(seed) -> rng {Next, Int, Range, Chance, Pick, Weighted}  (never touches
--                                    math.random; the same seed always gives the same stream)
--     TCF.PG.Hash(...) -> 1..2147483646          TCF.PG.NewStepper(step, maxSteps)
--     TCF:PGSound(kind, perSecond)               throttled TCF:PlaySound
--   Round state machine: local r = TCF.PG.NewRound({ { key = "ready" }, { key = "play", secs = 45 },
--     { key = "result" } }); r:Go("play"); r:Step(dt) -> changed phase key or nil; r.phase, r.t,
--     r:Left(), r:Pause(on). A phase with secs moves on by itself when its time is up.
local ADDON, TCF = ...

local floor, min, max, huge = math.floor, math.min, math.max, math.huge
local sqrt = math.sqrt

local PG = TCF.PG or {}
TCF.PG = PG
PG.GAMES = PG.GAMES or {}
PG.ORDER = PG.ORDER or {}

local function num(v, d) v = tonumber(v); if not v or v ~= v or v == huge or v == -huge then return d end return v end
local function tbl(t, k) if type(t[k]) ~= "table" then t[k] = {} end return t[k] end

---------------------------------------------------------------- the clock
function PG.Now()
  if TCF.ProfNow then return TCF.ProfNow() end
  return time()
end
-- realm days and weeks: numbers, so a later day is always bigger. 1970-01-06 (day 5) was a Tuesday,
-- WoW's weekly reset day.
function PG.Day(t) return floor((t or PG.Now()) / 86400) end
function PG.Week(t) return floor((PG.Day(t) - 5) / 7) end
function PG.DayResetIn(t) t = t or PG.Now(); return 86400 - t % 86400 end
function PG.WeekResetIn(t)
  t = t or PG.Now()
  local d = PG.Day(t)
  return (7 - (d - 5) % 7) * 86400 - t % 86400
end
-- "45 s", "12 min", "2 h 05 min", "3 days"
function PG.Clock(s)
  s = max(0, floor(num(s, 0)))
  if s < 60 then return s .. " s" end
  if s < 3600 then return floor(s / 60) .. " min" end
  if s < 172800 then return string.format("%d h %02d min", floor(s / 3600), floor(s % 3600 / 60)) end
  return floor(s / 86400) .. " days"
end

---------------------------------------------------------------- registry
PG.GRADES = {
  { key = "S", name = "S", min = 0.90, secs = 400, mult = 2,    color = { 1, 0.82, 0.2 } },
  { key = "A", name = "A", min = 0.75, secs = 220, mult = 1.5,  color = { 0.74, 0.44, 1 } },
  { key = "B", name = "B", min = 0.55, secs = 120, mult = 1.25, color = { 0.3, 0.65, 1 } },
  { key = "C", name = "C", min = 0,    secs = 60,  mult = 1,    color = { 0.55, 0.9, 0.55 } },
}
PG.POUCH_TICKETS = 3   -- (the Darkmoon Faire) a pouch's worth of Prize Tickets

-- the daily cap of a game or a pool that names none (pay = { uncapped = true } turns it off)
PG.PAY_DEFAULT = { full = 7200, taper = 0.25, hard = 10800 }
local function normPay(p)
  if type(p) ~= "table" then p = {} end
  if not p.uncapped and not num(p.full) then
    p.full, p.taper, p.hard = PG.PAY_DEFAULT.full, p.taper or PG.PAY_DEFAULT.taper, p.hard or PG.PAY_DEFAULT.hard
  end
  return p
end
PG.NormPay = normPay

function PG.Register(def)
  assert(type(def) == "table" and type(def.key) == "string", "PG.Register needs a key")
  def.name = def.name or def.key
  def.pay = normPay(def.pay)
  if type(def.pay.pools) == "table" then
    for k, pl in pairs(def.pay.pools) do def.pay.pools[k] = normPay(pl) end
  end
  def.field = def.field or def.key
  def.account = def.account or def.field
  def.grades = def.grades or PG.GRADES
  if not PG.GAMES[def.key] then PG.ORDER[#PG.ORDER + 1] = def end
  for i, d in ipairs(PG.ORDER) do if d.key == def.key then PG.ORDER[i] = def end end
  PG.GAMES[def.key] = def
  if PG.RegisterBoosts then PG.RegisterBoosts() end
  return def
end
function PG.Get(key) return PG.GAMES[key] end
local function game(key)
  local g = PG.GAMES[key]
  if not g then error("unknown mini-game " .. tostring(key), 3) end
  return g
end

---------------------------------------------------------------- saved state
-- the kit's own bookkeeping, per cat (st.pg) and per account (a.pg)
local function repairPG(p, cat)
  if p.day ~= nil and type(p.day) ~= "number" then p.day = nil end   -- old string keys: start over
  if p.wk ~= nil and type(p.wk) ~= "number" then p.wk = nil end
  tbl(p, "d"); tbl(p, "w"); tbl(p, "once")
  for k, v in pairs(p.d) do if type(v) ~= "number" then p.d[k] = nil end end
  for k, v in pairs(p.w) do if type(v) ~= "number" then p.w[k] = nil end end
  if cat then
    local ch = tbl(p, "ch")
    ch.n, ch.t = num(ch.n), num(ch.t)   -- (numbers or nil: a numeric string would fail every compare)
    local best = tbl(p, "best")
    for i = #best, 1, -1 do
      local v = num(best[i])
      if not v or v < 0 then table.remove(best, i) else best[i] = v end
    end
    local cart = tbl(p, "idle")
    cart.amt = max(0, num(cart.amt, 0))
    if type(cart.extra) ~= "table" then cart.extra = {} end
    for k, v in pairs(cart.extra) do if not num(v) then cart.extra[k] = nil end end
    p.pity = max(0, num(p.pity, 0))
    p.runs = max(0, num(p.runs, 0))
    tbl(p, "ms")
  end
  return p
end

local scratch = {}
function TCF:PGState(key, class)
  local g = game(key)
  local s = self.ProfState and self:ProfState(class)
  if not s then scratch[key] = scratch[key] or { pg = repairPG({}, true) }; return scratch[key] end
  local st = s[g.field]
  if type(st) ~= "table" then
    st = g.defaults and g.defaults() or {}
    s[g.field] = st
  end
  if g.repair then pcall(g.repair, st) end
  if type(st.pg) ~= "table" then st.pg = {} end
  repairPG(st.pg, true)
  return st
end

function TCF:PGAccount(key)
  local g = game(key)
  local db = self.db
  if type(db) ~= "table" then scratch["a_" .. key] = scratch["a_" .. key] or { pg = repairPG({}) }; return scratch["a_" .. key] end
  local a = db[g.account]
  if type(a) ~= "table" then
    a = g.accountDefaults and g.accountDefaults() or {}
    db[g.account] = a
  end
  if g.accountRepair then pcall(g.accountRepair, a) end
  if type(a.pg) ~= "table" then a.pg = {} end
  repairPG(a.pg)
  return a
end

function TCF:PGOpen(key)
  local g = game(key)
  if g.open then return g.open(self) and true or false end
  if g.prof then return self.ProfUnlocked and self:ProfUnlocked(g.prof) and true or false end
  return true
end

---------------------------------------------------------------- counters
-- per = "shared": the kit's own account table, shared by every game (TCF.db.pgkit.pg): the TapCoin
-- cap all the mini-games share
PG.COINS_DAY = 40
local function sharedPG(self)
  local db = self.db
  if type(db) ~= "table" then scratch._kit = scratch._kit or repairPG({}); return scratch._kit end
  if type(db.pgkit) ~= "table" then db.pgkit = {} end
  local k = db.pgkit
  if type(k.pg) ~= "table" then k.pg = {} end
  return repairPG(k.pg)
end
PG.SharedPG = sharedPG
-- per = "catshared": one counter per cat for every mini-game together (ProfState().pgShared), e.g.
-- the guild reputation they pay through TCF:PGRep (PG.REP_DAY a day per cat, whichever of those games pays it)
PG.REP_DAY = 250
local sharedScratch
local function catSharedPG(self)
  local s = self.ProfState and self:ProfState()
  if type(s) ~= "table" then sharedScratch = sharedScratch or repairPG({}); return sharedScratch end
  if type(s.pgShared) ~= "table" then s.pgShared = {} end
  return repairPG(s.pgShared)
end
PG.CatSharedPG = catSharedPG
local function bucket(self, key, period, per)
  local p
  if per == "shared" then p = sharedPG(self)
  elseif per == "catshared" then p = catSharedPG(self)
  elseif per == "account" then p = self:PGAccount(key).pg
  else p = self:PGState(key).pg end
  local now = (period == "week") and PG.Week() or PG.Day()
  local f, c = (period == "week") and "wk" or "day", (period == "week") and "w" or "d"
  -- a later day starts over; an earlier one (a clock moved back) keeps what was used
  if type(p[f]) ~= "number" or now > p[f] then p[f] = now; p[c] = {} end
  return p[c]
end
function TCF:PGUsed(key, name, period, per) return bucket(self, key, period, per)[name] or 0 end
function TCF:PGAddCount(key, name, n, period, per)
  local b = bucket(self, key, period, per)
  b[name] = (b[name] or 0) + max(0, num(n, 0))
  return b[name]
end
function TCF:PGTake(key, name, want, cap, period, per)
  local b = bucket(self, key, period, per)
  want = max(0, num(want, 0))
  local got = min(want, max(0, num(cap, huge) - (b[name] or 0)))
  if got > 0 then b[name] = (b[name] or 0) + got end
  return got
end
local function onceTbl(self, key, per)
  if per == "account" then return self:PGAccount(key).pg.once end
  return self:PGState(key).pg.once
end
-- guild reputation from a mini-game: the cat's shared daily cap (PG.REP_DAY) for the games that pay through it
function TCF:PGRep(want) return self:PGTake(nil, "rep", want, PG.REP_DAY, "day", "catshared") end
function TCF:PGRepLeft() return max(0, PG.REP_DAY - self:PGUsed(nil, "rep", "day", "catshared")) end
function TCF:PGHasOnce(key, flag, per) return onceTbl(self, key, per)[flag] and true or false end
function TCF:PGOnce(key, flag, per)
  local t = onceTbl(self, key, per)
  if t[flag] then return false end
  t[flag] = true
  return true
end

---------------------------------------------------------------- Fresh charges
local function chargeMax(self, g, st)
  local m = g.charges.max
  if type(m) == "function" then m = m(self, st) end
  return max(1, floor(num(m, 1)))
end
-- brings the charges up to now; returns ch, max
local function chargeEvery(self, g, st)
  local e = g.charges.every
  if type(e) == "function" then e = e(self, st) end
  return max(1, num(e, 3600))
end
PG.ChargeEvery = function(self, key) local g = game(key); return g.charges and chargeEvery(self, g, self:PGState(key)) or 0 end
-- (overflow) charges past the most are counted for at most a day away (TCF.PROF_OFFLINE_CAP), as
-- every idle helper is: a week away is the same as a day
local function overCap(every) return max(1, floor((TCF.PROF_OFFLINE_CAP or 86400) / every)) end
local function chargesNow(self, g, st)
  local ch, mx = st.pg.ch, chargeMax(self, g, st)
  local now, every = PG.Now(), chargeEvery(self, g, st)
  local over = g.charges.overflow
  if ch.n == nil then ch.n = min(mx, num(g.charges.start, mx)) end
  if ch.t == nil then ch.t = now end
  if ch.over ~= nil and not num(ch.over) then ch.over = nil end
  if ch.n >= mx then
    if over and now > ch.t then
      -- (overflow) the clock keeps running: a charge past the most is counted for the game
      local k = floor((now - ch.t) / every)
      if k > 0 then ch.over = min(overCap(every), num(ch.over, 0) + k); ch.t = ch.t + k * every end
    elseif now > ch.t then ch.t = now end   -- full: the timer waits (and never moves back)
  elseif now > ch.t then
    local k = floor((now - ch.t) / every)
    if k > 0 then
      if over and ch.n + k > mx then ch.over = min(overCap(every), num(ch.over, 0) + (ch.n + k - mx)) end
      ch.n = min(mx, ch.n + k)
      ch.t = (ch.n >= mx and not over) and now or (ch.t + k * every)
    end
  end
  return ch, mx, every, now
end
function TCF:PGCharges(key)
  local g = game(key)
  if not g.charges then return 0, 0, 0 end
  local ch, mx, every, now = chargesNow(self, g, self:PGState(key))
  local nextIn = (ch.n >= mx) and 0 or max(0, every - (now - ch.t))
  return ch.n, mx, nextIn
end
function TCF:PGUseCharge(key)
  local g = game(key)
  if not g.charges then return true end
  local ch, mx, _, now = chargesNow(self, g, self:PGState(key))
  if ch.n < 1 then return false end
  if ch.n >= mx and not g.charges.overflow then ch.t = now end   -- the regen clock starts when the first one is used
  ch.n = ch.n - 1
  return true
end
function TCF:PGAddCharges(key, n)
  local g = game(key)
  if not g.charges then return 0 end
  local ch = chargesNow(self, g, self:PGState(key))
  ch.n = ch.n + max(0, floor(num(n, 0)))
  return ch.n
end
function TCF:PGRefill(key)
  local g = game(key)
  if not g.charges then return 0 end
  local ch, mx, _, now = chargesNow(self, g, self:PGState(key))
  ch.n, ch.t = max(ch.n, mx), now
  return ch.n
end

---------------------------------------------------------------- grades and rounds
function PG.Grade(key, score)
  local g = game(key)
  score = num(score, 0)
  for _, row in ipairs(g.grades) do if score >= (row.min or 0) then return row end end
  return g.grades[#g.grades]
end
function PG.GradeByKey(key, gk)
  for _, row in ipairs(game(key).grades) do if row.key == gk then return row end end
end

-- true: a Fresh round (a charge was used, or the game has no charges); false: practice
function TCF:PGStartRound(key)
  return self:PGUseCharge(key)
end

-- pays a finished round: a Fresh round pays its grade's seconds (Fresh payouts are capped a day),
-- a practice round pay.practice of them (0 by default)
function TCF:PGFinishRound(key, score, fresh, opts)
  local g = game(key)
  local grade = type(score) == "table" and score or PG.Grade(key, score)
  local secs = num(grade.secs, 0) * ((opts and opts.secsMult) or 1)
  local gold, paid = 0, 0
  if fresh then
    gold, paid = self:PGPay(key, secs, { payout = true })
  elseif g.pay and (g.pay.practice or 0) > 0 then
    gold, paid = self:PGPay(key, secs * g.pay.practice)
  end
  return { grade = grade, gold = gold, secs = paid, fresh = fresh and true or false }
end

-- a small state machine for a round's phases (frame-free)
local Round = {}
Round.__index = Round
function PG.NewRound(phases)
  local r = setmetatable({ phases = phases or {}, idx = {}, t = 0, paused = false }, Round)
  for i, p in ipairs(r.phases) do r.idx[p.key] = i end
  r.phase = r.phases[1] and r.phases[1].key
  return r
end
function Round:Go(key) if self.idx[key] then self.phase = key; self.t = 0; return key end end
function Round:Pause(on) self.paused = on and true or false end
function Round:Current() return self.phases[self.idx[self.phase] or 0] end
function Round:Left()
  local p = self:Current()
  return (p and p.secs) and max(0, p.secs - self.t) or nil
end
function Round:Step(dt)
  if self.paused then return nil end
  self.t = self.t + max(0, num(dt, 0))
  local p = self:Current()
  if p and p.secs and self.t >= p.secs then
    local nxt = p.next or (self.phases[(self.idx[self.phase] or 0) + 1] or {}).key
    if nxt then return self:Go(nxt) end
  end
  return nil
end

---------------------------------------------------------------- Trade Gold in seconds of income
function TCF:PGIncome(key)
  local g = game(key)
  local f = g.family
  local inc
  if type(f) == "function" then inc = f(self)
  elseif not self.GatherIncome then inc = 0
  elseif f == "own" then inc = self:GatherIncome(self:MainProf())
  else inc = self:GatherIncome(f) end   -- nil: every spot the cat owns (pre-Renown)
  return max(0, num(inc, 0))
end

-- paid seconds for `add` more earned seconds when `used` were earned today already
function PG.CapSeconds(used, add, pay)
  used, add = max(0, num(used, 0)), max(0, num(add, 0))
  if type(pay) == "table" and pay.uncapped then return add end
  if type(pay) ~= "table" or not num(pay.full) then pay = PG.PAY_DEFAULT end
  local full = num(pay.full)
  local hard, taper = max(full, num(pay.hard, full)), num(pay.taper, 0)
  local a, b = used, used + add
  local paid = max(0, min(b, full) - min(a, full))
  paid = paid + taper * max(0, min(b, hard) - max(a, full))
  return paid
end

-- the pay table of a game (pool nil) or of one of its named pools, and its day counter names
local function payCfg(g, pool)
  if type(g.pay) ~= "table" then g.pay = normPay(g.pay) end
  if pool == nil then return g.pay, "sec", "payouts" end
  local pl = type(g.pay.pools) == "table" and g.pay.pools[pool]
  if type(pl) ~= "table" then return nil end
  return pl, "sec_" .. tostring(pool), "payouts_" .. tostring(pool)
end
function TCF:PGPayable(key, secs, pool)
  local pay, cnt = payCfg(game(key), pool)
  if not pay then return 0 end
  return PG.CapSeconds(self:PGUsed(key, cnt, "day"), secs, pay)
end
function TCF:PGPayLeft(key, pool)
  local pay, cnt = payCfg(game(key), pool)
  if not pay then return 0, 0 end
  if pay.uncapped then return huge, huge end
  local used = self:PGUsed(key, cnt, "day")
  local fullAt = num(pay.full, PG.PAY_DEFAULT.full)
  local full = max(0, fullAt - used)
  return full, max(0, max(fullAt, num(pay.hard, fullAt)) - used)
end

-- pays secs seconds of the cat's own income, ONE EarnGold call (Renown applies there, once)
function TCF:PGPay(key, secs, opts)
  local g = game(key)
  opts = opts or {}
  secs = num(secs, 0)
  if secs <= 0 or not self.EarnGold then return 0, 0 end
  local pay, cnt, pays = payCfg(g, opts.pool)
  if not pay then return 0, 0 end
  -- the helper pays only into an idle pool, with that pool's own cap
  if (PG.inIdle or opts.idle) and (opts.uncapped or pay.uncapped or not pay.idle or opts.pool == nil) then return 0, 0 end
  if not self:PGOpen(key) then return 0, 0 end
  local paid
  if opts.uncapped then
    paid = secs
  else
    if opts.payout and pay.payouts then
      if self:PGTake(key, pays, 1, pay.payouts, "day") < 1 then return 0, 0 end
    end
    paid = PG.CapSeconds(self:PGUsed(key, cnt, "day"), secs, pay)
    self:PGAddCount(key, cnt, secs, "day")
  end
  if paid <= 0 then return 0, 0 end
  local amount = self:PGIncome(key) * paid
  if pay.floor then amount = max(pay.floor, amount) end
  if amount <= 0 then return 0, paid end
  local gold = self:EarnGold(amount)
  self:PGAddCount(key, "gold", gold or 0, "day")
  return gold or 0, paid
end

---------------------------------------------------------------- rare finds
local function rareCfg(g) return g.rare or {} end
local function pityTarget(self, g, st)
  local p = rareCfg(g).pity
  if type(p) == "function" then p = p(self, st) end
  return num(p, 0)
end
function TCF:PGRareLeft(key)
  local cfg = rareCfg(game(key))
  local left = max(0, num(cfg.day, 2) - self:PGUsed(key, "rare", "day"))
  -- (an alt must not farm the account's share: the per-account cap, when the game has one)
  if cfg.account then left = min(left, max(0, num(cfg.account, 0) - self:PGUsed(key, "rare", "day", "account"))) end
  return left
end
function TCF:PGPity(key)
  local g = game(key)
  local st = self:PGState(key)
  return st.pg.pity, pityTarget(self, g, st)
end

-- the find of tier `spot` (2, 4 or 7) for the cat's own family, or a find key traded for the
-- cat's own family's find of the same tier
local function findFor(self, spotOrKey, fam, rng)
  fam = fam or (self.MainProf and self:MainProf()) or "mining"
  local spot = spotOrKey
  if type(spotOrKey) == "string" then
    local r = TCF.RARE_FIND_BY_KEY and TCF.RARE_FIND_BY_KEY[spotOrKey]
    if not r then return nil end
    spot = r.spot
    for _, x in ipairs(TCF.RARE_FINDS[fam] or {}) do if x.spot == spot then return x end end
    return r
  end
  local list = TCF.RareFindsAt and TCF.RareFindsAt(fam, num(spot, 0)) or {}
  if #list == 0 then return nil end
  local total = 0
  for _, r in ipairs(list) do total = total + (r.w or 1) end
  local x = (rng and rng:Next() or math.random()) * total
  for _, r in ipairs(list) do
    x = x - (r.w or 1)
    if x <= 0 then return r end
  end
  return list[#list]
end
PG.FindFor = findFor

function TCF:PGRareGive(key, spotOrKey, opts)
  local g = game(key)
  opts = opts or {}
  if PG.inIdle or opts.idle then return nil end   -- the helper never finds anything rare
  if not opts.uncapped and self:PGRareLeft(key) < 1 then return nil end
  local r = findFor(self, spotOrKey, opts.fam, opts.rng)
  if not r then return nil end
  if opts.uncapped then
    self:PGAddCount(key, "rareExtra", 1, "day")   -- (a cache's own find: on top of the caps)
  else
    self:PGAddCount(key, "rare", 1, "day")
    if rareCfg(g).account then self:PGAddCount(key, "rare", 1, "day", "account") end
    self:PGState(key).pg.pity = 0
  end
  local s = self:ProfState()
  s.mats[r.key] = (s.mats[r.key] or 0) + 1
  if self.WorkshopState then
    local ws = self:WorkshopState()
    ws.found = (ws.found or 0) + 1
  end
  self.lastRareFind = { key = r.key, at = GetTime and GetTime() or 0 }
  if not self.tradeQuiet then
    if self.Print then self:Print(string.format("Rare find in %s: |cffa335ee%s|r. It goes into your profession's best recipes and work orders.", g.name, r.name), true) end
    if self.PlaySound then self:PlaySound("rare") end
  end
  return r
end

-- one roll at a rare find: chance, or a sure find once pity misses have built up
function TCF:PGRareRoll(key, spot, chance, opts)
  local g = game(key)
  opts = opts or {}
  if PG.inIdle or opts.idle or self:PGRareLeft(key) < 1 then return nil end
  local st = self:PGState(key)
  local target = pityTarget(self, g, st)
  local roll = opts.rng and opts.rng:Next() or math.random()
  -- opts.noPity: a plain roll that neither counts toward pity nor cashes it in (a game whose pity
  -- counts only its best grades)
  local pity = not opts.noPity
  if roll < num(chance, 0) or (pity and target > 0 and st.pg.pity + 1 >= target) then
    local r = self:PGRareGive(key, spot, { fam = opts.fam, rng = opts.rng })   -- a roll is always inside the caps
    if r then return r end
  end
  if pity then st.pg.pity = st.pg.pity + 1 end
  return nil
end

---------------------------------------------------------------- TapCoins and chests (per account)
-- every mini-game shares one TapCoin cap a day per account (PG.COINS_DAY); a game's own coins.day
-- can only be lower
function TCF:PGCoinsShared() return max(0, num(PG.COINS_DAY, 40) - self:PGUsed(nil, "coins", "day", "shared")) end
function TCF:PGCoinsLeft(key)
  local cap = num((game(key).coins or {}).day, 0)
  return max(0, min(cap - self:PGUsed(key, "coins", "day", "account"), self:PGCoinsShared()))
end
function TCF:PGCoins(key, n)
  local g = game(key)
  if PG.inIdle or not self.AddCoins then return 0 end
  local want = min(floor(num(n, 0)), self:PGCoinsShared())
  if want <= 0 then return 0 end
  local got = floor(self:PGTake(key, "coins", want, num((g.coins or {}).day, 0), "day", "account"))
  if got > 0 then
    self:PGAddCount(nil, "coins", got, "day", "shared")
    self:AddCoins(got)
  end
  return got
end

-- -> "pouch", and with the Darkmoon Faire in, the Prize Tickets that went into the Ticket Jar and the
-- TapCoins paid instead of those a full Jar had no room for (AddTickets)
local function givePouch(self, g, source)
  if self:PGTake(g.key, "pouches", 1, num((g.chests or {}).pouches, 0), "week", "account") < 1 then return nil end
  if self.AddTickets then
    local tickets, coins = self:AddTickets(PG.POUCH_TICKETS, source or g.key, true)
    return "pouch", floor(num(tickets, 0)), floor(num(coins, 0))
  elseif self.AwardChest then self:AwardChest("pouch", source or g.name) end
  return "pouch"
end
function TCF:PGChestDrop(key, chestKey, source)
  local g = game(key)
  if PG.inIdle then return nil end
  if chestKey == "pouch" then return givePouch(self, g, source) end
  if self:PGTake(key, "big", 1, num((g.chests or {}).big, 0), "week", "account") >= 1 then
    if self.AwardChest then self:AwardChest(chestKey, source or g.name) end
    return "chest"
  end
  return givePouch(self, g, source)
end

---------------------------------------------------------------- best runs and the idle helper
local function idleCfg(g) return g.idle or {} end
function TCF:PGRef(key)
  local g = game(key)
  local best, cfg = self:PGState(key).pg.best, idleCfg(g)
  if #best == 0 then return 0 end
  local sum = 0
  for _, v in ipairs(best) do sum = sum + v end
  return sum / (cfg.strict and max(#best, cfg.best or 3) or #best)
end
function TCF:PGRecordRun(key, value, secs)
  local g = game(key)
  local cfg = idleCfg(g)
  value = num(value, 0)
  if PG.inIdle or value <= 0 or (cfg.minSecs and num(secs, 0) < cfg.minSecs) then return false, self:PGRef(key) end
  local best = self:PGState(key).pg.best
  local n = cfg.best or 3
  local entered = #best < n or value > best[#best]
  if entered then
    best[#best + 1] = value
    table.sort(best, function(a, b) return a > b end)
    while #best > n do best[#best] = nil end
  end
  return entered, self:PGRef(key)
end
function TCF:PGIdleRate(key)
  local g = game(key)
  local cfg = g.idle
  if not cfg then return 0 end
  local ref = self:PGRef(key)
  if ref <= 0 then return 0 end
  local st = self:PGState(key)
  local rate
  if cfg.rate then rate = cfg.rate(self, st, ref)
  else rate = ref * num(cfg.share and cfg.share(self, st) or 0, 0) end
  rate = max(0, num(rate, 0))
  if cfg.ceiling then rate = min(rate, max(0, num(cfg.ceiling(self, st, ref), 0))) end
  return rate
end
-- seconds of output the cart holds: idle.bank, a number or fn(self, st) (an upgrade), 24 h at most
local function bankSecs(self, g, st)
  local b = idleCfg(g).bank
  if type(b) == "function" then
    local ok, v = pcall(b, self, st)
    b = ok and v or nil
  end
  return min(86400, max(0, num(b, 86400)))
end
PG.BankSecs = bankSecs
-- a cart from a merge of two cats holds at most this cat's cap (cut once, when the cap is known)
local function clampMerged(self, g, st)
  local cart = st.pg.idle
  if not cart.merged then return end
  local cap = self:PGIdleRate(g.key) * bankSecs(self, g, st)
  if cap > 0 then cart.amt = min(cart.amt, cap); cart.merged = nil end
end
function TCF:PGIdleCap(key)
  local g = game(key)
  return self:PGIdleRate(key) * bankSecs(self, g, self:PGState(key))
end
function TCF:PGIdleCart(key)
  local st = self:PGState(key)
  clampMerged(self, game(key), st)
  local cart = st.pg.idle
  cart.full = cart.amt > 0 and cart.amt >= self:PGIdleCap(key) - 1e-9
  return cart
end
-- dt seconds of the helper for the current cat (ProfAdvance and ProfCatchUp give dt, already
-- capped at 24 h and counted on the realm clock)
local function idleAdvance(self, g, dt, offline)
  if not g.idle or dt <= 0 then return end
  -- a cat that never played this game has no best run and no cart: nothing to do (and no save bloat)
  local s = self.ProfState and self:ProfState()
  if not s or type(s[g.field]) ~= "table" or not self:PGOpen(g.key) then return end
  local rate = self:PGIdleRate(g.key)
  if rate <= 0 or dt <= 0 then return end
  local st = self:PGState(g.key)
  clampMerged(self, g, st)
  local cart = st.pg.idle
  local cap = rate * bankSecs(self, g, st)
  if cart.amt >= cap then return end   -- the cart is full: the helper waits for you
  local off = 1
  if offline then
    off = g.idle.offline
    if type(off) == "function" then off = off(self, st) end
    off = max(0, num(off, 1))
  end
  local add = min(rate * dt * off, cap - cart.amt)
  if add <= 0 then return end
  cart.amt = cart.amt + add
  cart.life = num(cart.life, 0) + add
  if g.idle.produce then g.idle.produce(self, st, add, cart) end
end
function TCF:PGIdleCollect(key)
  local g = game(key)
  local st = self:PGState(key)
  clampMerged(self, g, st)
  local cart = st.pg.idle
  local whole = floor(cart.amt)
  local extra = cart.extra
  cart.amt, cart.extra = cart.amt - whole, {}
  if g.idle and g.idle.collect and (whole > 0 or next(extra)) then g.idle.collect(self, st, whole, extra) end
  return whole, extra
end

-- dt seconds of one game's helper alone (test boosts): the same rules as the module's advance
function TCF:PGIdleAdvance(key, dt, offline)
  local g = game(key)
  local was = PG.inIdle
  PG.inIdle = true
  local ok, err = pcall(idleAdvance, self, g, max(0, num(dt, 0)), offline)
  PG.inIdle = was
  return ok, err
end

-- one PROF_MODULES entry for every game. key "mining": ProfUnlocked is true for every cat (a family),
-- so it always runs; each game checks its own PGOpen. No `reset` field: PrestigeTrade calls every
-- module's reset, and selling the business must never touch a mini-game.
PG.MODULE = PG.MODULE or { key = "mining" }
PG.MODULE.advance = function(self, dt, offline)
  dt = max(0, num(dt, 0))
  PG.inIdle = true
  for _, g in ipairs(PG.ORDER) do
    if g.idle then
      local ok, err = pcall(idleAdvance, self, g, dt, offline)
      if not ok and self.Print and not PG.warned then PG.warned = true; self:Print("Mini-game helper error: " .. tostring(err), true) end
    end
  end
  PG.inIdle = false
end
do
  TCF.PROF_MODULES = TCF.PROF_MODULES or {}
  local have = false
  for _, m in ipairs(TCF.PROF_MODULES) do if m == PG.MODULE then have = true end end
  if not have then table.insert(TCF.PROF_MODULES, PG.MODULE) end
end

---------------------------------------------------------------- prestige and milestones
function PG.PrestigeTotal(life, div, exp)
  life, div = max(0, num(life, 0)), max(1e-9, num(div, 1))
  return floor((life / div) ^ num(exp, 0.5) + 1e-9)
end
function TCF:PGPrestigeGain(key)
  local g = game(key)
  local p = g.prestige
  if not p then return 0 end
  local st = self:PGState(key)
  local total = PG.PrestigeTotal(p.life and p.life(st) or 0, p.div or 1, p.exp or 0.5)
  return max(0, total - num(p.held and p.held(st) or 0, 0))
end
function TCF:PGPrestige(key)
  local g = game(key)
  local p = g.prestige
  if not p or PG.inIdle then return false, "none" end
  local st = self:PGState(key)
  local gain = self:PGPrestigeGain(key)
  if gain < (p.min or 1) then return false, "gain" end
  if p.can then
    local ok, why = p.can(self, st)
    if not ok then return false, why or "locked" end
  end
  if p.apply then p.apply(self, st, gain) end
  -- the run's best rounds start over (the helper waits for a new one); charges, every daily and
  -- weekly counter and the helper's cart are kept, so a reset never refills a cap
  st.pg.best = {}
  st.pg.runs = st.pg.runs + 1
  return gain
end

function TCF:PGCheckMilestones(key)
  local g = game(key)
  local out = {}
  if not g.milestones or PG.inIdle then return out end
  local st = self:PGState(key)
  local acct = self:PGAccount(key).pg.once
  for _, m in ipairs(g.milestones) do
    if not st.pg.ms[m.key] then
      local ok, hit = pcall(m.test, self, st)
      if ok and hit then
        st.pg.ms[m.key] = true
        local first = not acct["ms_" .. m.key]
        acct["ms_" .. m.key] = true
        if m.reward then pcall(m.reward, self, st, first) end
        out[#out + 1] = m
      end
    end
  end
  return out
end

---------------------------------------------------------------- deterministic helpers
-- Park-Miller "minimal standard" generator: exact in doubles, no bit library needed
local RNG = {}
RNG.__index = RNG
local M31 = 2147483647
function PG.Hash(...)
  local h = 5381
  for i = 1, select("#", ...) do
    local v = select(i, ...)
    local s = tostring(v)
    for k = 1, #s do h = (h * 33 + s:byte(k)) % M31 end
    h = (h * 31 + 17) % M31
  end
  if h == 0 then h = 1 end
  return h
end
function PG.NewRNG(seed)
  local s = floor(num(seed, 1)) % M31
  if s <= 0 then s = s + M31 - 1 end
  return setmetatable({ s = s }, RNG)
end
function RNG:Next()
  self.s = (self.s * 16807) % M31
  return (self.s - 1) / (M31 - 1)
end
function RNG:Int(a, b) if not b then a, b = 1, a end return a + floor(self:Next() * (b - a + 1)) end
function RNG:Range(a, b) return a + (b - a) * self:Next() end
function RNG:Chance(p) return self:Next() < p end
function RNG:Pick(list) if #list == 0 then return nil end return list[self:Int(1, #list)] end
-- list of rows with a weight field (default "w")
function RNG:Weighted(list, field)
  field = field or "w"
  local total = 0
  for _, r in ipairs(list) do total = total + max(0, num(r[field], 0)) end
  if total <= 0 then return list[1] end
  local x = self:Next() * total
  for _, r in ipairs(list) do
    x = x - max(0, num(r[field], 0))
    if x < 0 then return r end
  end
  return list[#list]
end

-- a fixed-step logic clock: Advance(elapsed, fn) runs fn(step) as often as the time allows, at most
-- maxSteps times a frame (a long hitch drops the rest instead of catching up in a spiral)
function PG.NewStepper(step, maxSteps)
  local o = { step = step or 0.05, max = maxSteps or 4, acc = 0 }
  function o:Advance(elapsed, fn)
    self.acc = self.acc + max(0, num(elapsed, 0))
    local n = 0
    while self.acc >= self.step and n < self.max do
      self.acc = self.acc - self.step
      n = n + 1
      fn(self.step)
    end
    if n >= self.max and self.acc >= self.step then self.acc = 0 end
    return n
  end
  return o
end

-- sound with a rate limit per kind (held digging must not machine-gun the click sound)
PG.soundLog = PG.soundLog or {}
function TCF:PGSound(kind, perSecond)
  local t = GetTime and GetTime() or 0
  local log = PG.soundLog[kind]
  if not log then log = {}; PG.soundLog[kind] = log end
  for i = #log, 1, -1 do if t - log[i] >= 1 then table.remove(log, i) end end
  if #log >= (perSecond or 9) then return false end
  log[#log + 1] = t
  if self.PlaySound then self:PlaySound(kind) end
  return true
end

---------------------------------------------------------------- merging two cats' trades (old saves)
-- Professions.lua mergeTrade calls every TCF.TRADE_MERGERS entry (src, dst)
TCF.TRADE_MERGERS = TCF.TRADE_MERGERS or {}
local function mergeCounters(pa, pb, f, c)
  local ta, tb = tonumber(pa[f]), tonumber(pb[f])
  if not ta or type(pa[c]) ~= "table" then return end
  if not tb or ta > tb or type(pb[c]) ~= "table" then
    pb[f], pb[c] = ta, {}
    for k, v in pairs(pa[c]) do if tonumber(v) then pb[c][k] = tonumber(v) end end
  elseif ta == tb then
    for k, v in pairs(pa[c]) do
      local n = tonumber(v)
      if n then pb[c][k] = max(tonumber(pb[c][k]) or 0, n) end
    end
  end
end
local function mergeGames(src, dst)
  for _, g in ipairs(PG.ORDER) do
    local a, b = src[g.field], dst[g.field]
    if type(a) == "table" then
      if type(b) ~= "table" then dst[g.field] = a
      else
        if g.merge then pcall(g.merge, a, b) end
        local pa, pb = type(a.pg) == "table" and a.pg, type(b.pg) == "table" and b.pg
        if pa and pb then
          -- the best runs of both, the carts added, every one-time flag either had
          local best = {}
          for _, v in ipairs(type(pa.best) == "table" and pa.best or {}) do best[#best + 1] = v end
          for _, v in ipairs(type(pb.best) == "table" and pb.best or {}) do best[#best + 1] = v end
          table.sort(best, function(x, y) return (tonumber(x) or 0) > (tonumber(y) or 0) end)
          local n = (g.idle and g.idle.best) or 3
          while #best > n do best[#best] = nil end
          pb.best = best
          if type(pa.idle) == "table" and type(pb.idle) == "table" then
            -- summed, then cut to 24 h of the merged cat's output the first time its cap is known
            pb.idle.amt = (tonumber(pb.idle.amt) or 0) + (tonumber(pa.idle.amt) or 0)
            pb.idle.merged = true
          end
          -- a merge never refills a cap: the higher count of the same day or week, the newer
          -- period's counts, and the fewer Fresh charges
          mergeCounters(pa, pb, "day", "d")
          mergeCounters(pa, pb, "wk", "w")
          if type(pa.ch) == "table" then
            local na, nb = tonumber(pa.ch.n), type(pb.ch) == "table" and tonumber(pb.ch.n) or nil
            if na and (nb == nil or na < nb) then pb.ch = { n = na, t = tonumber(pa.ch.t) } end
          end
          pb.runs = max(tonumber(pa.runs) or 0, tonumber(pb.runs) or 0)
          for _, t in ipairs({ "once", "ms" }) do
            if type(pa[t]) == "table" then
              pb[t] = type(pb[t]) == "table" and pb[t] or {}
              for k, v in pairs(pa[t]) do if v then pb[t][k] = v end end
            end
          end
        elseif pa then b.pg = pa end
      end
    end
  end
end
do
  local have = false
  for _, f in ipairs(TCF.TRADE_MERGERS) do if f == PG.MergeGames then have = true end end
  PG.MergeGames = PG.MergeGames or mergeGames
  if not have then table.insert(TCF.TRADE_MERGERS, PG.MergeGames) end
end

---------------------------------------------------------------- test boosts and day resets
-- Generic boosts for every game (TestTools.lua). Idempotent: Register calls it, and
-- UI_ProfGames.lua calls it once more after TestTools.lua has loaded.
local function eachCat(self, fn)
  local list = TCF.TradeClasses and TCF.TradeClasses(self) or {}
  if #list == 0 then fn(nil) return end
  for _, cl in ipairs(list) do fn(cl) end
end
local function resetPeriod(self, field, data)
  for _, g in ipairs(PG.ORDER) do
    eachCat(self, function(cl)
      local s = self.ProfState and self:ProfState(cl)
      local st = s and s[g.field]
      if type(st) == "table" and type(st.pg) == "table" then st.pg[field] = nil; st.pg[data] = {} end
    end)
    local a = self.db and self.db[g.account]
    if type(a) == "table" and type(a.pg) == "table" then a.pg[field] = nil; a.pg[data] = {} end
  end
  local k = sharedPG(self)
  k[field] = nil; k[data] = {}
  eachCat(self, function(cl)
    local s = self.ProfState and self:ProfState(cl)
    local sh = type(s) == "table" and s.pgShared
    if type(sh) == "table" then sh[field] = nil; sh[data] = {} end
  end)
end
function PG.ResetDaily(self) resetPeriod(self, "day", "d") end
function PG.ResetWeekly(self) resetPeriod(self, "wk", "w") end

function PG.RegisterBoosts()
  local R = TCF.RegisterTestBoost
  if not R then return false end
  R("Mini-games", "pg_charges", "Refill every Fresh charge", function(self)
    local n = 0
    for _, g in ipairs(PG.ORDER) do if g.charges then self:PGRefill(g.key); n = n + 1 end end
    return n > 0
  end, { all = true })
  R("Mini-games", "pg_daily", "Mini-games: new day", function(self) PG.ResetDaily(self) end, { all = true })
  R("Mini-games", "pg_weekly", "Mini-games: new week", function(self) PG.ResetWeekly(self) end, { all = true })
  R("Mini-games", "pg_carts", "Fill every helper cart", function(self)
    local n = 0
    for _, g in ipairs(PG.ORDER) do
      if g.idle then
        local cart = self:PGState(g.key).pg.idle
        local cap = self:PGIdleCap(g.key)
        if cap > 0 then cart.amt = max(cart.amt, cap); n = n + 1 end
      end
    end
    return n > 0
  end, { all = true })
  if TCF.UI and TCF.UI.PGKitPreview then
    R("Mini-games", "pg_preview", "Mini-game kit preview", function(self) return TCF.UI.PGKitPreview() end)
  end
  for _, g in ipairs(PG.ORDER) do
    local group = g.name
    if g.charges then
      R(group, g.key .. "_charges", "Refill Fresh charges", function(self) self:PGRefill(g.key) end, { all = true })
    end
    R(group, g.key .. "_daily", "Reset daily limits", function(self)
      local st, a = self:PGState(g.key), self:PGAccount(g.key)
      st.pg.day, st.pg.d, a.pg.day, a.pg.d = nil, {}, nil, {}
      local k = sharedPG(self)
      k.day, k.d = nil, {}
      local sh = catSharedPG(self)
      sh.day, sh.d = nil, {}
    end, { all = true })
    if g.idle then
      R(group, g.key .. "_cart", "Fill the helper cart", function(self)
        local cap = self:PGIdleCap(g.key)
        if cap <= 0 then return false end
        local cart = self:PGState(g.key).pg.idle
        cart.amt = max(cart.amt, cap)
      end, { all = true })
    end
    for _, b in ipairs(g.boosts or {}) do R(group, b.key, b.label, b.fn, b.all and { all = true } or nil) end
  end
  if TCF.RegisterTestDayReset then TCF.RegisterTestDayReset("profgames", function(self) PG.ResetDaily(self) end) end
  if TCF.RegisterTestWeekReset then TCF.RegisterTestWeekReset("profgames", function(self) PG.ResetWeekly(self) end) end
  return true
end
PG.RegisterBoosts()

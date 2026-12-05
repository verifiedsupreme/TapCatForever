-- TapCatForever: The Rare Hunt (1.8.0), the Skinning mini-game, and its incremental layer, the
-- Hunting Camp. Frame-free rules on the shared kit (ProfGames.lua). The data is HuntData.lua, the
-- field (trail, stalk, skin) HuntField.lua, the drawing UI_Hunt.lua and UI_HuntCamp.lua.
--
-- Play: follow a rare beast's trail (click the freshest print), creep up on it while it grazes (the
-- cursor leads the cat; hold still when it looks up, hide in bushes) and pounce, then hold the mouse
-- and trace the cut line on its pelt. Grades Ragged, Rough, Clean, Pristine and Perfect.
-- Who hunts: Rogue, Druid, Hunter and Shaman cats (the skinning family), once the cat owns its second
-- hunting ground (Fresh Tracks, the first camp tier). Every other cat gets one free practice hunt from
-- the game's screen.
--
-- Rewards (balance rules of the 1.8.0 plan):
--   * A hunt uses a lead (1 every 3 hours, 3 stored, 4 with Lead Sense, 5 at Lodge Mastery 10, plus one
--     for each rare find skinned by hand) and one of 5 hunts a day per cat.
--   * Trade Gold: 40 / 80 / 120 / 180 / 240 seconds (Ragged to Perfect, x2 Albino, 480 at most) of the
--     cat's own pre-Renown skinning income through ONE EarnGold, 1,200 seconds a day per cat.
--   * Leather of the beast's ground: ceil(7.5 x ToolRolls x grade share x (1 + 10% Field Dressing) x
--     (2 Albino)), its tier no better than one ground past the best the cat owns now (a beast reached
--     before a sale still opens, but its leather follows the new run). Rare finds: 15% on Pristine, 40% on Perfect, 2 a day per cat and 3 per account.
--   * Hide and Hunt Lodge reputation: 60 a hunt (120 Perfect), 600 a day per cat.
--   * A Perfect banks a Perfect Pelt (3 at most): +10% Masterwork on the next Leatherworking gear craft.
--   * Trophies: each beast's first Perfect on the account gives its wearable trophy and 50 TapCoins, its
--     first Perfect Albino the pale one and 100. All 9: the title the Huntmaster and 500 TapCoins; all
--     9 pale ones: the Pale Stalker.
--   * Spoor (the camp's own currency, a closed loop: nothing turns it into anything outside the Hunt):
--     Cold Trails (the Track phase alone, no limit) pay 10 x trail grade x Keen Nose x Streak x M, hunts
--     60 x grade x 1.3^(ground - 1) x Keen Nose x M (x2 Albino, x3 Elder). M = 1.5^Trail Lore x
--     1.15^trophies (Taxidermist) x (1 + 5% a Star).
--   * Camp Scouts (the idle helper): 30 Spoor an hour each x 2^Bloodhounds x M, never more than a fifth
--     of your best Cold Trail pace (the average of your 3 best, at most a clean pace of 1,440 an hour),
--     into the Camp Cache (4 hours, 8 with the Larder), banked when you open the Hunt. Half of it counts
--     toward Stars.
--   * The Pack (250,000 Spoor and Lodge Mastery 3): a lead that would be lost to full storage is hunted
--     at Rough, 2 a day, from its own pools (80 gold seconds each, 160 a day; 30 reputation, 60 a day).
--   * Seasons: close one for Stars = floor((Spoor this Season / 100,000)^0.4). Lodge Mastery L needs
--     3 x L^2 Stars and a rank with the Hide and Hunt Lodge. Mastery TapCoins 20 x L once per account.
-- Save data: per cat in the trade table, s.hunt (TCF:PGState("hunt")); per account in TCF.db.hunt.
--
-- API (TCF.HUNT namespace, TCF:Hunt* methods on the cat you play)
--   TCF:HuntState() -> st                 TCF:HuntOpen() -> bool (a skinning cat)
--   TCF:HuntReady() -> ok, why             a skinning cat that has owned two hunting grounds
--   TCF:HuntTier() -> n, row               the camp tier now (1-6)
--   TCF:HuntMult() -> M                    TCF:HuntKeenNose() -> KN
--   TCF:HuntUpgradeCost(key) -> cost|nil   TCF:HuntBuy(key) -> ok, why
--   TCF:HuntLeads() -> n, max, nextIn      TCF:HuntsLeft() -> hunts left today
--   TCF:HuntBeastOpen(b) -> ok, why        TCF:HuntReach() -> highest hunting ground reached
--   TCF:HuntStart(beastKey, opts) -> hunt or nil, why   opts: elder, practice, reach (the screen's scale-up, 1-2.2)
--   HUNT.Step(hunt, dt)  HUNT.Left(hunt)   (the clock; phases move on by themselves)
--   TCF:HuntFinish(hunt) -> res            res.lines: the rewards in plain words
--   TCF:HuntAbandon(hunt)                  (the screen closed: an unfinished hunt is lost)
--   TCF:HuntTrailStart() -> ct   TCF:HuntTrailFinish(ct) -> res      (Cold Trails)
--   TCF:HuntCollect() -> n                 the Camp Cache into Spoor
--   TCF:HuntCloseSeason() -> gain or false, why
--   TCF:HuntMastery() -> L                 TCF:HuntTrophies() -> n, set
--   TCF:HuntPatron(key) -> owned           TCF:HuntBuyPatron(key) -> ok, why
local ADDON, TCF = ...
local floor, min, max, ceil, sqrt = math.floor, math.min, math.max, math.ceil, math.sqrt
local HUNT = TCF.HUNT
local PG = TCF.PG
local KEY = HUNT.KEY

local function num(v, d) v = tonumber(v); if not v or v ~= v or v == math.huge or v == -math.huge then return d end return v end

---------------------------------------------------------------- state
local function defaults()
  return { spoor = 0, season = 0, life = 0, stars = 0, mastery = 0, elderStars = 0, seasons = 0, up = {},
           streakN = 0, streakT = 0, hunts = 0, perfects = 0, trails = 0, packHunts = 0, pelts = 0, reach = 0,
           journal = {}, patron = {}, repOwed = 0 }
end
local NUMS = { "spoor", "season", "life", "stars", "mastery", "elderStars", "seasons", "streakN", "streakT", "hunts",
               "perfects", "trails", "packHunts", "pelts", "reach", "repOwed" }
-- leads never stored above this (Lead Sense and Lodge Mastery 10 on top of the 3)
local LEADS_TOP = function() return HUNT.LEAD_MAX + 2 end
local function repair(st)
  for _, k in ipairs(NUMS) do st[k] = max(0, num(st[k], 0)) end
  st.spoor, st.season, st.life = min(HUNT.HUGE, st.spoor), min(HUNT.HUGE, st.season), min(HUNT.HUGE, st.life)
  st.mastery = min(HUNT.MASTERY_MAX, floor(st.mastery))
  st.pelts = min(HUNT.PELT_MAX, floor(st.pelts))
  st.reach = min(#HUNT.BEASTS, floor(st.reach))
  for _, t in ipairs({ "up", "journal", "patron" }) do if type(st[t]) ~= "table" then st[t] = {} end end
  for k, v in pairs(st.up) do
    local u = HUNT.UPGRADE_BY_KEY[k]
    if not u then st.up[k] = nil else st.up[k] = min(u.max, max(0, floor(num(v, 0)))) end
  end
  for k, v in pairs(st.journal) do
    if not HUNT.BEAST_BY_KEY[k] or type(v) ~= "table" then st.journal[k] = nil
    else
      for _, f in ipairs({ "best", "elder", "hunts", "perfects", "albinos" }) do
        if v[f] ~= nil then v[f] = max(0, floor(num(v[f], 0))) end
      end
    end
  end
  for k, v in pairs(st.patron) do if not HUNT.PATRON_BY_KEY[k] then st.patron[k] = nil else st.patron[k] = v and true or nil end end
  if st.leads ~= nil then st.leads = min(LEADS_TOP(), max(0, floor(num(st.leads, 0)))) end
  if st.packNew ~= nil then
    local n = floor(num(st.packNew, 0))
    st.packNew = n > 0 and min(n, 999) or nil
  end
  st.leadT = num(st.leadT)   -- (a number, or nil: a numeric string would fail every compare)
  st.firstHunt = st.firstHunt and true or nil
  st.freeTry = st.freeTry and true or nil
end
local function accountDefaults() return { trophies = {} } end
local function accountRepair(a)
  if type(a.trophies) ~= "table" then a.trophies = {} end
  -- the best Lodge Mastery of any cat on the account (the Monument's Huntmaster frieze)
  if a.mastery ~= nil then
    local m = min(HUNT.MASTERY_MAX, max(0, floor(num(a.mastery, 0))))
    a.mastery = m > 0 and m or nil
  end
  for k, v in pairs(a.trophies) do
    local base = tostring(k):gsub("_w$", "")
    if not HUNT.BEAST_BY_KEY[base] then a.trophies[k] = nil else a.trophies[k] = v and true or nil end
  end
end

function TCF:HuntState() return self:PGState(KEY) end
function TCF:HuntAccount() return self:PGAccount(KEY) end
function TCF:HuntOpen()
  return self.db and self.MainProf and self:MainProf() == "skinning" or false
end
-- Fresh Tracks: real hunts and Cold Trails start once a skinning cat owns its second hunting ground
-- (reached once, it stays reached after a sale). Until then the screen shows the way there.
HUNT.READY_GROUND = 2
function TCF:HuntReady()
  if not self:HuntOpen() then return false, "Only Rogue, Druid, Hunter and Shaman cats hunt." end
  if self:HuntReach() >= HUNT.READY_GROUND then return true end
  local f = TCF.FAMILIES.skinning.ops[HUNT.READY_GROUND]
  local name = f and (f[1]:gsub(" %b()", "")) or "a second hunting ground"
  return false, string.format("Your cat finds its first leads once it owns two hunting grounds. Buy the %s on the Professions page.", name)
end

---------------------------------------------------------------- multipliers
function HUNT.KN(st) return 1.25 ^ (st.up.nose or 0) end
function TCF:HuntKeenNose() return HUNT.KN(self:HuntState()) end
function TCF:HuntTrophies()
  local a = self:HuntAccount()
  local n = 0
  for _, v in pairs(a.trophies) do if v then n = n + 1 end end
  return n, a.trophies
end
function HUNT.Mult(self, st)
  local m = 1.5 ^ (st.up.lore or 0)
  if (st.up.taxi or 0) > 0 then m = m * HUNT.TAXI_MULT ^ min(18, (self:HuntTrophies())) end
  return m * (1 + HUNT.STAR_BONUS * st.stars)
end
function TCF:HuntMult() return HUNT.Mult(self, self:HuntState()) end

-- every Spoor add goes through here: NaN and negative amounts are refused, totals clamp at HUGE.
-- share: how much of it counts toward this Season's Stars (scouts and the pack: half)
function HUNT.AddSpoor(st, n, share)
  n = tonumber(n)
  if not n or n ~= n or n <= 0 then return 0 end
  n = min(n, HUNT.HUGE)
  st.spoor = min(HUNT.HUGE, st.spoor + n)
  st.season = min(HUNT.HUGE, st.season + n * (share or 1))
  st.life = min(HUNT.HUGE, st.life + n)
  return n
end

---------------------------------------------------------------- the camp's tiers
HUNT.TIER_TEST = {
  function(self, st) return (self:HuntReady()) and true or false end,
  function(self, st) return st.firstHunt and true or false end,
  function(self, st) return st.season >= 1e4 or st.stars >= 1 end,
  function(self, st) return st.perfects >= 1 and st.season >= 2.5e5 end,
  function(self, st) return st.season >= 5e6 and st.mastery >= 3 end,
  function(self, st) return st.mastery >= 10 end,
}
function HUNT.Tier(self, st)
  -- tiers build on each other (the Pack and Elder Trails stand on their own)
  local t = 1
  for i = 2, 4 do if HUNT.TIER_TEST[i](self, st) then t = i else break end end
  if t >= 4 and HUNT.TIER_TEST[5](self, st) then t = 5 end
  if t >= 5 and HUNT.TIER_TEST[6](self, st) then t = 6 end
  return t
end
function TCF:HuntTier()
  local t = HUNT.Tier(self, self:HuntState())
  return t, HUNT.TIERS[t]
end
function HUNT.TierOpen(self, st, n)
  if n <= 1 then return HUNT.TIER_TEST[1](self, st) end
  if n == 6 then return st.mastery >= 10 end
  if n == 5 then return HUNT.TIER_TEST[5](self, st) and HUNT.Tier(self, st) >= 4 end
  return HUNT.Tier(self, st) >= n
end

---------------------------------------------------------------- upgrades
function TCF:HuntUpgradeCost(key)
  local u = HUNT.UPGRADE_BY_KEY[key]
  if not u then return nil end
  local lvl = self:HuntState().up[key] or 0
  if lvl >= u.max then return nil end
  return floor(u.base * u.growth ^ lvl + 0.5)
end
function TCF:HuntUpgradeOpen(key)
  local u = HUNT.UPGRADE_BY_KEY[key]
  if not u then return false, "unknown" end
  local st = self:HuntState()
  if not HUNT.TierOpen(self, st, u.tier) then return false, "Opens at " .. HUNT.TIERS[u.tier].name .. "." end
  if u.mastery and st.mastery < u.mastery then return false, "Needs Lodge Mastery " .. u.mastery .. "." end
  return true
end
function TCF:HuntBuy(key)
  if not self:HuntOpen() then return false, "Only Rogue, Druid, Hunter and Shaman cats hunt." end
  local u = HUNT.UPGRADE_BY_KEY[key]
  if not u then return false, "unknown" end
  local ok, why = self:HuntUpgradeOpen(key)
  if not ok then return false, why end
  local cost = self:HuntUpgradeCost(key)
  if not cost then return false, "Already at the top level." end
  local st = self:HuntState()
  if st.spoor < cost then return false, string.format("You need %s Spoor.", TCF.BigInt and TCF.BigInt(cost) or cost) end
  st.spoor = st.spoor - cost
  st.up[key] = (st.up[key] or 0) + 1
  if self.MarkDirty then self:MarkDirty() end
  return true
end

---------------------------------------------------------------- leads and the Pack
function HUNT.LeadMax(st)
  return HUNT.LEAD_MAX + min(1, st.up.sense or 0) + (st.mastery >= 10 and 1 or 0)
end
-- brings the leads up to now. A lead that would be lost to full storage is the Pack's to hunt.
-- Leads stored above the max (Lead Sense reset by a Season close) stay until they are spent; no new
-- one comes until the cat is under the max again.
local function leadsNow(self, st)
  local now, mx = PG.Now(), HUNT.LeadMax(st)
  if st.leads == nil then st.leads = mx end
  if st.leadT == nil then st.leadT = now end
  if st.leads > LEADS_TOP() then st.leads = LEADS_TOP() end
  local overflow = 0
  if now > st.leadT then
    local k = floor((now - st.leadT) / HUNT.LEAD_EVERY)
    if k > 0 then
      local add = min(k, max(0, mx - st.leads))
      st.leads = st.leads + add
      overflow = min(8, k - add)   -- (24 hours at most, like every helper)
      if k > 8 then st.leadT = now - (now - st.leadT) % HUNT.LEAD_EVERY else st.leadT = st.leadT + k * HUNT.LEAD_EVERY end
    end
  end
  return mx, now, overflow
end
function TCF:HuntLeads()
  local st = self:HuntState()
  local mx, now, overflow = leadsNow(self, st)
  if overflow > 0 then HUNT.Pack(self, st, overflow) end
  local nextIn = HUNT.LEAD_EVERY - max(0, now - st.leadT)
  return st.leads, mx, max(0, nextIn)
end
function TCF:HuntAddLead(n)
  local st = self:HuntState()
  local mx = leadsNow(self, st)
  st.leads = max(st.leads, min(mx, st.leads + max(0, floor(num(n, 1)))))
  return st.leads
end
function TCF:HuntsLeft() return max(0, HUNT.HUNTS_DAY - self:PGUsed(KEY, "hunts", "day")) end

-- the best hunting ground the cat owns right now (0 for none)
local function ownedTop(s)
  local ops = type(s.ops) == "table" and type(s.ops.skinning) == "table" and s.ops.skinning
  if not ops then return 0 end
  for i = #HUNT.BEASTS, 1, -1 do
    if type(ops[i]) == "table" and (tonumber(ops[i].n) or 0) > 0 then return i end
  end
  return 0
end
HUNT.OwnedTop = ownedTop
-- the highest ground a skinning cat has owned, kept in the trade table itself (s.huntReach), so a cat
-- that never opened the game still remembers it after a sale (the professions tick writes it)
local function noteReach(s)
  local r = min(#HUNT.BEASTS, max(0, floor(num(s.huntReach, 0))))
  r = max(r, ownedTop(s))
  if r > 0 then s.huntReach = r else s.huntReach = nil end
  return r
end
HUNT.NoteReach = noteReach
-- the highest hunting ground this cat has owned (it stays reached after selling the business)
function TCF:HuntReach()
  local st = self:HuntState()
  local r = noteReach(self:ProfState())
  if r > st.reach then st.reach = r end
  return st.reach
end
function TCF:HuntBeastOpen(b)
  if type(b) == "string" then b = HUNT.BEAST_BY_KEY[b] end
  if not b then return false, "unknown" end
  if b.ground == 1 then return true end
  if self:HuntReach() < b.ground then
    local f = TCF.FAMILIES.skinning.ops[b.ground]
    local name = f and (f[1]:gsub(" %b()", "")) or "a better hunting ground"
    return false, string.format("Buy %s%s on the Professions page to find this beast's tracks.", f and "the " or "", name)
  end
  if self.SpotUnlocked then
    -- a ground reached stays open after the business is sold: no spot ladder, only the lasting
    -- Renown gates of the later spots
    local ok, why = self:SpotUnlocked("skinning", b.ground, true)
    if not ok then return false, why or "That hunting ground isn't open yet." end
  end
  return true
end
local function bestBeast(self)
  local best = HUNT.BEASTS[1]
  for _, b in ipairs(HUNT.BEASTS) do if self:HuntBeastOpen(b) then best = b end end
  return best
end
HUNT.BestBeast = bestBeast

-- pending reputation of a cat you aren't playing waits until you play it (rank-up lines wait too)
local function giveRep(self, st, n)
  if n <= 0 then return end
  if self.tradeQuiet or not self.AddGuildRep then st.repOwed = st.repOwed + n; return end
  self:AddGuildRep("leatherworking", n)
end

local function leatherFor(self, b, gradeShare, st, albino)
  local rolls = self.ToolRolls and self:ToolRolls("skinning") or 1
  return ceil(HUNT.LEATHER_BASE * rolls * gradeShare * (1 + 0.1 * (st.up.dressing or 0)) * (albino and 2 or 1))
end
-- the leather is the beast's ground's, but never more than one ground past the best the cat owns now:
-- right after a sale a hunt of a beast reached before pays the new run's leather, not the old run's
local function leatherGround(self, b)
  return max(1, min(b.ground, ownedTop(self:ProfState()) + 1))
end
HUNT.LeatherGround = leatherGround
local function giveLeather(self, b, n)
  local op = TCF.FAMILIES.skinning.ops[leatherGround(self, b)]
  if not op or n <= 0 then return nil end
  local s = self:ProfState()
  s.mats[op[2]] = (s.mats[op[2]] or 0) + n
  return op[3]
end

-- the Pack hunts n leads that storage couldn't hold (2 a day; a catch-up counts on the day it runs)
function HUNT.Pack(self, st, n)
  if (st.up.pack or 0) < 1 or not self:HuntOpen() then return 0 end
  n = self:PGTake(KEY, "pack", n, HUNT.PACK_DAY, "day")
  if n <= 0 then return 0 end
  local prev = PG.inIdle
  PG.inIdle = true   -- the kit then refuses rare finds, TapCoins and every gold pool but the pack's
  local ok, err = pcall(function()
    local b = bestBeast(self)
    local g = HUNT.GRADE_BY_KEY.rough
    for _ = 1, n do
      self:PGPay(KEY, HUNT.PACK_SECS, { pool = "pack", idle = true })
      giveLeather(self, b, leatherFor(self, b, g.leather, st, false))
      HUNT.AddSpoor(st, HUNT.HUNT_BASE * g.mult * HUNT.GROUND_MULT ^ (b.ground - 1) * HUNT.Mult(self, st), 0.5)
      giveRep(self, st, self:PGTake(KEY, "packrep", HUNT.PACK_REP, HUNT.PACK_REP_DAY, "day"))
      st.packHunts = st.packHunts + 1
      st.packNew = (st.packNew or 0) + 1
    end
  end)
  PG.inIdle = prev
  if not ok then error(err, 0) end
  return n
end

---------------------------------------------------------------- hunts
function HUNT.AlbinoChance(st) return HUNT.ALBINO + HUNT.ALBINO_LURE * (st.up.lure or 0) end
function HUNT.Tolerance(st)
  local extra = min(HUNT.TOLERANCE_CAP, 0.05 * (st.up.knife or 0) + 0.02 * st.mastery)
  return 1 + extra
end
function HUNT.ClockFor(st) return HUNT.CLOCK + 5 * (st.up.second or 0) end

function TCF:HuntCanStart(beastKey, opts)
  opts = opts or {}
  local b = HUNT.BEAST_BY_KEY[beastKey or ""]
  if not b then return false, "Choose a beast." end
  if HUNT.active and not HUNT.active.done then return false, "Finish this hunt first." end
  local st = self:HuntState()
  if opts.practice then
    if self:HuntOpen() then return false, "Your cat hunts for real." end
    if st.freeTry then return false, "Your free practice hunt is used. The Rare Hunt is the Skinning game of Rogue, Druid, Hunter and Shaman cats." end
    return true
  end
  local ready, rwhy = self:HuntReady()
  if not ready then return false, rwhy end
  local ok, why = self:HuntBeastOpen(b)
  if not ok then return false, why end
  if opts.elder and st.mastery < 10 then return false, "Elder Trails open at Lodge Mastery 10." end
  if self:HuntsLeft() < 1 then return false, "You've hunted 5 times today. Cold Trails have no limit." end
  if (self:HuntLeads()) < 1 then return false, "No fresh lead. A new one comes every 3 hours." end
  return true
end

function TCF:HuntStart(beastKey, opts)
  opts = opts or {}
  local ok, why = self:HuntCanStart(beastKey, opts)
  if not ok then return nil, why end
  local b = HUNT.BEAST_BY_KEY[beastKey]
  local st = self:HuntState()
  local seed = PG.Hash(PG.Now(), beastKey, st.hunts, st.trails, self.db and self.db.class or "", HUNT.seq or 0)
  HUNT.seq = (HUNT.seq or 0) + 1
  local rng = PG.NewRNG(seed)
  local h = { beast = b, seed = seed, elder = opts.elder and true or false, practice = opts.practice and true or false,
              class = self.db and self.db.class, phase = "track", t = 0, total = HUNT.ClockFor(st) }
  if h.practice then
    st.freeTry = true
    h.total = HUNT.CLOCK
  else
    st.leads = st.leads - 1
    self:PGAddCount(KEY, "hunts", 1, "day")
    h.albino = opts.albino or HUNT.forceAlbino or rng:Next() < HUNT.AlbinoChance(st)
    HUNT.forceAlbino = nil
  end
  h.trail = HUNT.NewTrail(b, { seed = seed + 1, elder = h.elder, instinct = st.mastery >= 5 })
  h.stalkOpts = { seed = seed + 2, elder = h.elder, paws = st.up.paws or 0, wind = (st.up.wind or 0) > 0, snare = (st.up.snare or 0) > 0 }
  -- (opts.reach: the screen's own scale, so a smaller screen asks for the same hand on the screen,
  -- not twice the precision in field units; 1 to 2.2)
  local reach = max(1, min(2.2, num(opts.reach, 1)))
  h.reach = reach
  h.skinOpts = { seed = seed + 3, elder = h.elder, tol = HUNT.Tolerance(st) * reach, grab = reach }
  HUNT.active = h
  return h
end

function HUNT.Left(h) return max(0, h.total - h.t - (h.trail and h.trail.penalty or 0)) end
-- the hunt's clock and phases: returns the new phase when it changed
function HUNT.Step(h, dt)
  if not h or h.done or h.phase == "over" then return nil end
  dt = max(0, num(dt, 0))
  h.t = h.t + dt
  local from = h.phase
  if h.phase == "track" then
    h.trail:Step(dt)
    if h.trail:Done() then
      if h.cold then h.phase, h.outcome = "over", "trail"
      else h.phase = "stalk"; h.stalk = HUNT.NewStalk(h.beast, h.stalkOpts) end
    end
  elseif h.phase == "stalk" then
    h.stalk:Step(dt)
    local r = h.stalk.result
    if r == "pounce" then h.phase = "skin"; h.skin = HUNT.NewSkin(h.beast, h.skinOpts)
    elseif r == "fled" then h.phase, h.outcome = "over", "fled"
    elseif r == "snared" then h.phase, h.outcome = "over", "snared" end
  elseif h.phase == "skin" then
    if h.skin:Done() then h.phase, h.outcome = "over", "skinned" end
  end
  if h.phase ~= "over" and HUNT.Left(h) <= 0 then
    if h.phase == "skin" then h.outcome = "skinned" else h.outcome = "time" end
    h.phase = "over"
  end
  if h.phase ~= from then return h.phase end
  return nil
end

-- the hunt's score (0-1) and grade row
function HUNT.Score(h)
  local tr = h.trail and (h.trail:Grade() - 0.5) or 0
  local sk = h.stalk and h.stalk:Score() or 0
  local cut = h.skin and h.skin:Score() or 0
  return HUNT.W_TRACK * tr + HUNT.W_STALK * sk + HUNT.W_SKIN * cut, tr, sk, cut
end
function HUNT.GradeOf(score)
  for _, g in ipairs(HUNT.GRADES) do if score >= g.min then return g end end
  return HUNT.GRADES[#HUNT.GRADES]
end

local function journal(st, b)
  local j = st.journal[b.key]
  if type(j) ~= "table" then j = { hunts = 0 }; st.journal[b.key] = j end
  return j
end

local function gold(n) return TCF.GoldStr and TCF.GoldStr(n) or tostring(floor(n)) end
local function big(n) return TCF.BigInt and TCF.BigInt(floor(n)) or tostring(floor(n)) end

function TCF:HuntAbandon(h)
  if not h or h.done then return end
  h.done, h.abandoned = true, true
  if HUNT.active == h then HUNT.active = nil end
end

-- a hunt is paid to the cat that started it, also when you switched cats while it ran (inside
-- WithTradeClass, so that cat's own caps, leather and reputation are used, quietly)
local function onStarter(self, h, fn)
  local cl = h.class
  local cur = self.tradeClass or (self.db and self.db.class)
  if cl and cur and cl ~= cur and self.WithTradeClass and self.db and type(self.db.classData) == "table"
     and type(self.db.classData[cl]) == "table" then
    return (self:WithTradeClass(cl, fn, h))
  end
  return fn(self, h)
end

local huntFinish
function TCF:HuntFinish(h)
  if not h then return nil end
  if h.done then return h.res end
  return onStarter(self, h, huntFinish)
end
huntFinish = function(self, h)
  h.done = true
  if HUNT.active == h then HUNT.active = nil end
  local st = self:HuntState()
  local b = h.beast
  local res = { beast = b, albino = h.albino, elder = h.elder, practice = h.practice, outcome = h.outcome or "time", lines = {} }
  h.res = res
  local L = res.lines
  local score, tr, sk, cut = HUNT.Score(h)
  res.score, res.track, res.stalk, res.cut = score, tr, sk, cut
  local ok = (h.outcome == "skinned" or h.outcome == "snared")
  -- (a pelt you never started to cut, the view closed or the clock ran out: Ragged, whatever the trail)
  local uncut = h.outcome == "skinned" and not (h.skin and h.skin.progress > 0)
  if h.outcome == "snared" or uncut then res.grade = HUNT.GRADE_BY_KEY.ragged
  elseif ok then res.grade = HUNT.GradeOf(score) end
  if uncut then res.uncut = true end
  if h.practice then
    if ok then L[#L + 1] = "A practice hunt: nothing is paid for it." end
    return res
  end
  local j = journal(st, b)
  j.hunts = (j.hunts or 0) + 1
  if not ok then
    -- the beast got away: the trail still taught you something
    if h.trail and h.trail:Done() then
      res.spoor = HUNT.AddSpoor(st, HUNT.TRAIL_BASE * h.trail:Grade() * HUNT.KN(st) * HUNT.Mult(self, st))
      L[#L + 1] = string.format("%s Spoor from the trail.", big(res.spoor))
    end
    st.hunts = st.hunts + 1
    return res
  end
  local g = res.grade
  local gi = HUNT.GRADE_INDEX[g.key]
  if res.uncut then L[#L + 1] = "You never started the cut, so the pelt is Ragged." end
  -- Spoor (the camp)
  local sp = HUNT.HUNT_BASE * g.mult * HUNT.GROUND_MULT ^ (b.ground - 1) * HUNT.KN(st) * HUNT.Mult(self, st)
  if h.albino then sp = sp * 2 end
  if h.elder then sp = sp * HUNT.ELDER_MULT end
  res.spoor = HUNT.AddSpoor(st, sp)
  L[#L + 1] = string.format("%s Spoor.", big(res.spoor))
  -- Trade Gold: seconds of the cat's own skinning income, Renown once (inside EarnGold)
  local secs = min(g.secs * (h.albino and 2 or 1), HUNT.GOLD_HUNT_MAX)
  res.gold, res.secs = self:PGPay(KEY, secs)
  if res.gold > 0 then L[#L + 1] = string.format("%s Trade Gold (%d seconds of your skinning income).", gold(res.gold), floor(res.secs + 0.5))
  elseif secs > 0 then L[#L + 1] = "No Trade Gold: today's 1,200 seconds from hunts are paid." end
  -- leather of the beast's own ground
  res.leather = leatherFor(self, b, g.leather, st, h.albino)
  res.leatherName = giveLeather(self, b, res.leather)
  if res.leatherName then L[#L + 1] = string.format("%d %s.", res.leather, res.leatherName) end
  -- a rare find (Pristine 15%, Perfect 40%; 2 a day per cat, 3 per account; never better for an Albino)
  local chance = HUNT.RARE[g.key]
  if chance then
    res.rare = self:PGRareRoll(KEY, b.ground, chance)
    if res.rare then L[#L + 1] = string.format("Rare find: |cffa335ee%s|r.", res.rare.name) end
  end
  -- Hide and Hunt Lodge reputation
  local rep = self:PGTake(KEY, "rep", HUNT.REP * (g.key == "perfect" and 2 or 1), HUNT.REP_DAY, "day")
  if rep > 0 then giveRep(self, st, rep); res.rep = rep; L[#L + 1] = string.format("%d Hide and Hunt Lodge reputation.", rep) end
  -- a Perfect: a Perfect Pelt and the beast's trophy
  if g.key == "perfect" then
    st.perfects = st.perfects + 1
    if st.pelts < HUNT.PELT_MAX then st.pelts = st.pelts + 1; L[#L + 1] = "A Perfect Pelt: +10% Masterwork on your next Leatherworking gear craft." end
    res.trophies = HUNT.GiveTrophy(self, b, h.albino)
    for _, t in ipairs(res.trophies or {}) do L[#L + 1] = string.format("Trophy: |cffa335ee%s|r.", t.name) end
  end
  -- the Hunter's Journal
  if h.elder then j.elder = (j.elder and j.elder > 0) and min(j.elder, gi) or gi
  else j.best = (j.best and j.best > 0) and min(j.best, gi) or gi end
  if g.key == "perfect" then j.perfects = (j.perfects or 0) + 1 end
  if h.albino then j.albinos = (j.albinos or 0) + 1 end
  st.hunts = st.hunts + 1
  st.firstHunt = true
  if self.db then
    self.db.stats = self.db.stats or {}
    self.db.stats.rareHunts = (tonumber(self.db.stats.rareHunts) or 0) + 1
  end
  res.newMastery = HUNT.CheckMastery(self, st)
  res.milestones = self:PGCheckMilestones(KEY)
  if self.MarkDirty then self:MarkDirty() end
  return res
end

---------------------------------------------------------------- Cold Trails
HUNT.STREAK_GAP = 60
function TCF:HuntTrailStart()
  local ready, rwhy = self:HuntReady()
  if not ready then return nil, rwhy end
  if HUNT.active and not HUNT.active.done then return nil, "Finish this hunt first." end
  local st = self:HuntState()
  local now = PG.Now()
  if now - st.streakT > HUNT.STREAK_GAP then st.streakN = 0 end
  st.streakT = now
  -- a trail of any beast you have reached
  local open = {}
  for _, b in ipairs(HUNT.BEASTS) do if self:HuntBeastOpen(b) then open[#open + 1] = b end end
  local seed = PG.Hash(now, "trail", st.trails, HUNT.seq or 0)
  HUNT.seq = (HUNT.seq or 0) + 1
  local rng = PG.NewRNG(seed)
  local b = open[rng:Int(1, max(1, #open))] or HUNT.BEASTS[1]
  local ct = { cold = true, beast = b, seed = seed, t = 0, total = HUNT.TRAIL_CLOCK, phase = "track", class = self.db and self.db.class }
  ct.trail = HUNT.NewTrail(b, { seed = seed + 1, instinct = st.mastery >= 5 })
  HUNT.active = ct
  return ct
end
function HUNT.StreakMult(st)
  if (st.up.streak or 0) < 1 then return 1 end
  return 1 + 0.05 * min(10, st.streakN)
end
-- a Cold Trail's clock (the trail itself moves on in HUNT.Step)
local trailFinish
function TCF:HuntTrailFinish(ct)
  if not ct then return nil end
  if ct.done then return ct.res end
  return onStarter(self, ct, trailFinish)
end
trailFinish = function(self, ct)
  ct.done = true
  if HUNT.active == ct then HUNT.active = nil end
  local st = self:HuntState()
  local tr = ct.trail
  local res = { cold = true, lines = {} }
  ct.res = res
  local lost = not tr:Done() or (tr.t + tr.penalty) > ct.total
  st.trails = st.trails + 1
  if lost then
    res.lost, res.spoor = true, 0
    st.streakN = 0
    res.lines[1] = "The trail went cold. No Spoor this time."
    return res
  end
  -- the Trail Streak's minute counts from the end of this trail, not its start
  st.streakT = PG.Now()
  local g = tr:Grade()
  res.trackGrade, res.word = g, HUNT.TrailWord(g)
  res.streak = HUNT.StreakMult(st)
  res.spoor = HUNT.AddSpoor(st, HUNT.TRAIL_BASE * g * HUNT.KN(st) * res.streak * HUNT.Mult(self, st))
  res.lines[#res.lines + 1] = string.format("%s Spoor.", big(res.spoor))
  if g >= 1.0 then st.streakN = st.streakN + 1 else st.streakN = 0 end
  res.streakN, res.streakOn = st.streakN, (st.up.streak or 0) > 0
  if self.db then
    self.db.stats = self.db.stats or {}
    self.db.stats.coldTrails = (tonumber(self.db.stats.coldTrails) or 0) + 1
  end
  -- the scouts' reference: this trail's pace in Spoor an hour, before every multiplier
  local secs = max(8, tr.t + tr.penalty)
  self:PGRecordRun(KEY, HUNT.TRAIL_BASE * g * 3600 / secs, secs)
  self:PGCheckMilestones(KEY)
  if self.MarkDirty then self:MarkDirty() end
  return res
end

---------------------------------------------------------------- the Camp Cache (scouts)
function HUNT.ScoutRate(self, st)
  return (st.up.scouts or 0) * HUNT.SCOUT_RATE * 2 ^ (st.up.hounds or 0) * HUNT.Mult(self, st) / 3600
end
function HUNT.ScoutCeiling(self, st, ref)
  return HUNT.SCOUT_SHARE * min(num(ref, 0), HUNT.CLEAN_PACE) * HUNT.KN(st) * HUNT.Mult(self, st) / 3600
end
function TCF:HuntCollect()
  if not self:HuntOpen() then return 0 end
  local n = self:PGIdleCollect(KEY)
  return n
end

---------------------------------------------------------------- Seasons and Lodge Mastery
function HUNT.MasteryFor(self, st)
  local L = min(HUNT.MASTERY_MAX, floor(sqrt(st.stars / 3) + 1e-9))
  local rank = self.GuildRank and self:GuildRank("leatherworking") or 1
  for _, g in ipairs(HUNT.MASTERY_RANK) do
    if L >= g[1] and rank < g[2] then L = g[1] - 1; break end
  end
  return max(st.mastery, L)
end
function TCF:HuntMastery() return self:HuntState().mastery end
-- the account's best Lodge Mastery (for the Monument's frieze; a cat's own Mastery never drops)
function HUNT.NoteMastery(self, L)
  local a = self:HuntAccount()
  if L and L > (a.mastery or 0) then a.mastery = min(HUNT.MASTERY_MAX, floor(L)) end
end
local function title(self, t) if self.EarnTitle then self:EarnTitle(t) end end
local function coinsOnce(self, flag, n)
  if n and n > 0 and self:PGOnce(KEY, "coins_" .. flag, "account") and self.AddCoins then
    self:AddCoins(n)
    return n
  end
  return 0
end
local function giveItem(self, id)
  local it = TCF.ITEMS and TCF.ITEMS[id]
  if it and self.Owned and not self:Owned()[id] and self.GrantItem then self:GrantItem(it, "The Rare Hunt"); return it end
end
-- new Mastery levels: TapCoins 20 x L the first time on the account, the tabard at 15, the title at 20
function HUNT.CheckMastery(self, st)
  local was = st.mastery
  local now = HUNT.MasteryFor(self, st)
  if now <= was then return nil end
  st.mastery = now
  HUNT.NoteMastery(self, now)
  local coins = 0
  for L = was + 1, now do
    coins = coins + coinsOnce(self, "mastery" .. L, 20 * L)
    if L == 15 then giveItem(self, HUNT.TABARD.id) end
    if L == 20 then title(self, "Master of the Hunt") end
  end
  if not self.tradeQuiet and self.Print then
    self:Print(string.format("Lodge Mastery %d. Your cut line is wider%s.", now,
      coins > 0 and string.format(", and the Lodge pays you %d TapCoins", coins) or ""), true)
  end
  return now
end

function TCF:HuntCloseSeason()
  if not self:HuntOpen() then return false, "closed" end
  self:PGIdleCollect(KEY)   -- the Camp Cache is banked first
  local gain, why = self:PGPrestige(KEY)
  if not gain then return false, why end
  return gain
end
function HUNT.SeasonGain(self) return self:PGPrestigeGain(KEY) end

local function applySeason(self, st, gain)
  st.stars = st.stars + gain
  if st.mastery >= HUNT.MASTERY_MAX then st.elderStars = st.elderStars + gain end
  st.seasons = st.seasons + 1
  st.spoor, st.season, st.streakN = 0, 0, 0
  HUNT.CheckMastery(self, st)   -- (the new Stars count: a close that reaches Mastery 2 keeps already)
  local keep = st.mastery >= 2
  local up = {}
  for k, v in pairs(st.up) do
    local u = HUNT.UPGRADE_BY_KEY[k]
    if keep and u and u.keep and v > 0 then up[k] = v end
  end
  st.up = up
  st.pg.idle.amt, st.pg.idle.extra = 0, {}
  -- a mastery that just reached 20 starts Elder Stars from the next Season
end

---------------------------------------------------------------- trophies (once per account)
function HUNT.TrophyItem(b, albino)
  return TCF.ITEMS and TCF.ITEMS[b.trophy.id .. (albino and "_w" or "")]
end
function HUNT.GiveTrophy(self, b, albino)
  local a = self:HuntAccount()
  local out = {}
  local function one(pale)
    local k = b.key .. (pale and "_w" or "")
    if a.trophies[k] then return end
    a.trophies[k] = true
    local it = HUNT.TrophyItem(b, pale)
    if it then
      if self.Owned and not self:Owned()[it.id] and self.GrantItem then self:GrantItem(it, "The Rare Hunt") end
      out[#out + 1] = it
    end
    coinsOnce(self, "trophy_" .. k, pale and 100 or 50)
  end
  one(false)   -- an Albino Perfect is a Perfect too
  if albino then one(true) end
  local n, w = 0, 0
  for _, x in ipairs(HUNT.BEASTS) do
    if a.trophies[x.key] then n = n + 1 end
    if a.trophies[x.key .. "_w"] then w = w + 1 end
  end
  if n >= #HUNT.BEASTS and self:PGOnce(KEY, "huntmaster", "account") then
    title(self, "the Huntmaster"); coinsOnce(self, "huntmaster", 500)
  end
  if w >= #HUNT.BEASTS and self:PGOnce(KEY, "palestalker", "account") then title(self, "the Pale Stalker") end
  return out
end

---------------------------------------------------------------- Lodge Patronage (Renown points, looks only)
function TCF:HuntPatron(key) return self:HuntState().patron[key] and true or false end
function TCF:HuntBuyPatron(key)
  local p = HUNT.PATRON_BY_KEY[key]
  if not p then return false, "unknown" end
  if not self:HuntOpen() then return false, "Only Rogue, Druid, Hunter and Shaman cats hunt." end
  local st = self:HuntState()
  if st.patron[key] then return false, "You already have it." end
  local rp = self.RenownPoints and self:RenownPoints() or 0
  if rp < p.cost then return false, string.format("You need %s Renown points.", big(p.cost)) end
  self:AddRenownPoints(-p.cost)
  st.patron[key] = true
  HUNT.PatronItems(self, st)
  if self.MarkDirty then self:MarkDirty() end
  return true
end
-- the Lodge banner stands behind the cat too: a back effect for this cat (once, never a duplicate)
HUNT.BANNER_FX = { id = "fx_hunt_lodge_banner", art = "fx_hunt_banner", name = "Hide and Hunt Lodge Banners", icon = "INV_Banner_01" }
function HUNT.PatronItems(self, st)
  if not (st and st.patron and st.patron.banner) then return end
  giveItem(self, HUNT.BANNER_FX.id)
end

---------------------------------------------------------------- milestones (announcements, once per cat)
local MILESTONES = {}
for i = 2, #HUNT.TIERS do
  local t = HUNT.TIERS[i]
  MILESTONES[#MILESTONES + 1] = { key = "tier_" .. t.key, name = t.name, text = t.text,
    test = function(self, st) return HUNT.TierOpen(self, st, i) end,
    reward = function(self, st)
      if self.Print and not self.tradeQuiet then self:Print(string.format("The Hunting Camp: |cffffd100%s|r is open. %s", t.name, t.text), true) end
    end }
end

---------------------------------------------------------------- test boosts
HUNT.BOOSTS = {
  { key = "hunt_spoor", label = "Give 1,000,000 Spoor", all = true, fn = function(self)
      if not self:HuntOpen() then return false end
      HUNT.AddSpoor(self:HuntState(), 1e6)
    end },
  { key = "hunt_leads", label = "Fill the leads and today's hunts", all = true, fn = function(self)
      if not self:HuntOpen() then return false end
      local st = self:HuntState()
      st.leads = HUNT.LeadMax(st)
      local p = st.pg
      if p.d then p.d.hunts = 0 end
    end },
  { key = "hunt_unlock", label = "Open every camp tier and hunting ground", all = true, fn = function(self)
      if not self:HuntOpen() then return false end
      local st = self:HuntState()
      st.firstHunt, st.perfects = true, max(1, st.perfects)
      HUNT.AddSpoor(st, max(0, 5e6 - st.season))
      st.reach = #HUNT.BEASTS
      -- the later grounds' Renown gates too (remembered like a gate passed for real)
      local s = self:ProfState()
      s.spotsOpen = type(s.spotsOpen) == "table" and s.spotsOpen or {}
      for i in pairs(TCF.SPOT_UNLOCKS or {}) do s.spotsOpen[i] = true end
      st.stars = max(st.stars, 300)
      st.mastery = max(st.mastery, 10)
      HUNT.NoteMastery(self, st.mastery)
      self:PGCheckMilestones(KEY)
    end },
  { key = "hunt_maxup", label = "Max every camp upgrade", all = true, fn = function(self)
      if not self:HuntOpen() then return false end
      local st = self:HuntState()
      for _, u in ipairs(HUNT.UPGRADES) do st.up[u.key] = u.max end
    end },
  { key = "hunt_stars", label = "Give 100 Stars", all = true, fn = function(self)
      if not self:HuntOpen() then return false end
      local st = self:HuntState()
      st.stars = st.stars + 100
      HUNT.CheckMastery(self, st)
    end },
  { key = "hunt_trophies", label = "Every trophy on the wall", all = true, fn = function(self)
      local a = self:HuntAccount()
      for _, b in ipairs(HUNT.BEASTS) do a.trophies[b.key] = true; a.trophies[b.key .. "_w"] = true end
    end },
  { key = "hunt_albino", label = "The next hunt is an Albino", fn = function(self) HUNT.forceAlbino = true end },
  { key = "hunt_pelts", label = "Fill the Perfect Pelts", all = true, fn = function(self)
      if not self:HuntOpen() then return false end
      self:HuntState().pelts = HUNT.PELT_MAX
    end },
  { key = "hunt_free", label = "Give back the free practice hunt", all = true, fn = function(self)
      self:HuntState().freeTry = nil
    end },
}

---------------------------------------------------------------- the kit's registration
HUNT.def = PG.Register({
  key = KEY, name = "The Rare Hunt", field = "hunt", account = "hunt",
  open = function(self) return self:HuntOpen() end,
  -- the cat's own skinning income (pre-Renown), 20 a second at least
  family = function(self) return max(self.GatherIncome and self:GatherIncome("skinning") or 0, 20) end,
  defaults = defaults, repair = repair, accountDefaults = accountDefaults, accountRepair = accountRepair,
  grades = HUNT.GRADES,
  -- active hunts: 1,200 seconds a day per cat; the Pack its own pool, 160 a day
  pay = { full = HUNT.GOLD_DAY, hard = HUNT.GOLD_DAY, taper = 0,
          pools = { pack = { full = HUNT.PACK_GOLD_DAY, hard = HUNT.PACK_GOLD_DAY, taper = 0, idle = true } } },
  rare = { day = HUNT.RARE_DAY, account = HUNT.RARE_ACCOUNT, pity = 0 },
  idle = {
    best = 3, minSecs = 8, unit = "Spoor",
    rate = function(self, st, ref) return HUNT.ScoutRate(self, st) end,
    ceiling = function(self, st, ref) return HUNT.ScoutCeiling(self, st, ref) end,
    bank = function(self, st) return (HUNT.CACHE_HOURS + (st.up.larder or 0)) * 3600 end,
    collect = function(self, st, whole) HUNT.AddSpoor(st, whole, 0.5) end,
  },
  prestige = {
    div = HUNT.SEASON_DIV, exp = HUNT.SEASON_EXP, min = 1,
    life = function(st) return st.season or 0 end, held = function(st) return 0 end,
    can = function(self, st) if HUNT.active and not HUNT.active.done then return false, "Finish this hunt first." end return true end,
    apply = function(self, st, gain) applySeason(self, st, gain) end,
  },
  milestones = MILESTONES,
  boosts = HUNT.BOOSTS,
  -- two cats of one class merged (an old save): the higher of every field, nothing summed; leads no
  -- more than storage holds
  merge = function(a, b)
    for _, k in ipairs(NUMS) do b[k] = max(num(b[k], 0), num(a[k], 0)) end
    for _, t in ipairs({ "up" }) do
      if type(a[t]) == "table" then
        b[t] = type(b[t]) == "table" and b[t] or {}
        for k, v in pairs(a[t]) do if num(v) then b[t][k] = max(num(b[t][k], 0), num(v, 0)) end end
      end
    end
    -- (after the upgrades and Mastery: the merged cat's own store size)
    if num(a.leads) then
      local up = type(b.up) == "table" and b.up or {}
      local mx = HUNT.LeadMax({ up = { sense = max(0, num(up.sense, 0)) }, mastery = num(b.mastery, 0) })
      b.leads = min(mx, max(num(b.leads, 0), num(a.leads, 0)))
    end
    if type(a.journal) == "table" then
      b.journal = type(b.journal) == "table" and b.journal or {}
      for k, v in pairs(a.journal) do
        if type(v) == "table" then
          local w = type(b.journal[k]) == "table" and b.journal[k] or {}
          for _, f in ipairs({ "hunts", "perfects", "albinos" }) do w[f] = max(num(w[f], 0), num(v[f], 0)) end
          for _, f in ipairs({ "best", "elder" }) do
            local x, y = num(v[f]), num(w[f])
            if x and x > 0 then w[f] = (y and y > 0) and min(x, y) or x end
          end
          b.journal[k] = w
        end
      end
    end
    if type(a.patron) == "table" then
      b.patron = type(b.patron) == "table" and b.patron or {}
      for k, v in pairs(a.patron) do if v then b.patron[k] = true end end
    end
    b.firstHunt = (a.firstHunt or b.firstHunt) and true or nil
    b.freeTry = (a.freeTry or b.freeTry) and true or nil
  end,
})

-- the leads and the Pack keep time for every skinning cat, also the ones you aren't playing
-- (ProfAdvance and ProfCatchUp). key "skinning": ProfUnlocked is true for every cat, so the
-- module checks the cat's family itself. No `reset`: selling the business never touches the Hunt.
HUNT.MODULE = HUNT.MODULE or { key = "skinning" }
-- (guarded like the kit's own module: a bad save value here must never stop the professions tick)
local function moduleAdvance(self, dt, offline)
  if not self:HuntOpen() then return end
  local s = self:ProfState()
  -- the grounds owned are remembered in the trade table even before the game was ever opened, so a
  -- sale never forgets them
  noteReach(s)
  if type(s.hunt) ~= "table" then return end   -- never played: nothing to keep (and no save bloat)
  self:HuntReach()
  self:HuntLeads()
  local st = self:HuntState()
  if st.mastery > 0 then HUNT.NoteMastery(self, st.mastery) end   -- (saves from before the frieze)
  -- a Lodge rank reached through work orders can open the Mastery your Stars already earned
  if not self.tradeQuiet and st.mastery < HUNT.MASTERY_MAX then HUNT.CheckMastery(self, st) end
  if st.repOwed > 0 and not self.tradeQuiet and self.AddGuildRep then
    local n = st.repOwed
    st.repOwed = 0
    self:AddGuildRep("leatherworking", n)
  end
end
HUNT.MODULE.advance = function(self, dt, offline)
  local prev = PG.inIdle
  local ok, err = pcall(moduleAdvance, self, dt, offline)
  if not ok then
    PG.inIdle = prev
    if self.Print and not HUNT.warned then HUNT.warned = true; self:Print("Rare Hunt helper error: " .. tostring(err), true) end
  end
end
do
  local have = false
  for _, m in ipairs(TCF.PROF_MODULES or {}) do if m == HUNT.MODULE then have = true end end
  TCF.PROF_MODULES = TCF.PROF_MODULES or {}
  if not have then table.insert(TCF.PROF_MODULES, HUNT.MODULE) end
end

---------------------------------------------------------------- a rare find skinned by hand brings a lead
TCF.RARE_FIND_HOOKS = TCF.RARE_FIND_HOOKS or {}
TCF.RARE_FIND_HOOKS[#TCF.RARE_FIND_HOOKS + 1] = function(self, r)
  if r and r.fam == "skinning" and self:HuntOpen() then
    local st = self:HuntState()
    local before = (self:HuntLeads())
    self:HuntAddLead(1)
    if st.leads > before and self.Print and not self.tradeQuiet then
      self:Print("Fresh tracks beside that hide. A new lead for The Rare Hunt.", true)
    end
  end
end

---------------------------------------------------------------- Perfect Pelts for Masterwork
TCF.MASTERWORK_CAP = TCF.MASTERWORK_CAP or 0.50
TCF.MASTERWORK_BONUS = TCF.MASTERWORK_BONUS or {}
TCF.MASTERWORK_USED = TCF.MASTERWORK_USED or {}
local function leatherGear(r) return type(r) == "table" and r.prof == "leatherworking" and r.gear and not r.starter end
TCF.MASTERWORK_BONUS[#TCF.MASTERWORK_BONUS + 1] = function(self, r)
  if not leatherGear(r) or not self.db or not self:HuntOpen() then return 0 end
  return self:HuntState().pelts > 0 and HUNT.PELT_BONUS or 0
end
TCF.MASTERWORK_USED[#TCF.MASTERWORK_USED + 1] = function(self, r)
  if not leatherGear(r) or not self.db or not self:HuntOpen() then return end
  local st = self:HuntState()
  if st.pelts > 0 then
    st.pelts = st.pelts - 1
    if not self.tradeQuiet and self.Print then
      self:Print(string.format("A Perfect Pelt went into that craft (%d left).", st.pelts), true)
    end
  end
end

---------------------------------------------------------------- cosmetics: the trophies and the tabard
local function addItem(it)
  if not TCF.ITEMS or TCF.ITEMS[it.id] then return TCF.ITEMS and TCF.ITEMS[it.id] end
  it.price = TCF.RARITY[it.rarity].price
  TCF.ITEMS[it.id] = it
  TCF.ITEM_LIST[#TCF.ITEM_LIST + 1] = it
  return it
end
for _, b in ipairs(HUNT.BEASTS) do
  local t = b.trophy
  addItem({ id = t.id, slot = t.slot, art = t.art, name = t.name, rarity = 4, c1 = { 1, 1, 1 }, c2 = { 1, 1, 1 },
    icon = t.icon, source = "rarehunt", huntHow = string.format("A Perfect hunt of %s in The Rare Hunt (Skinning), once per account.", b.name) })
  addItem({ id = t.id .. "_w", slot = t.slot, art = t.art .. "_w", name = t.name .. " (Albino)", rarity = 5, c1 = { 1, 1, 1 }, c2 = { 1, 1, 1 },
    icon = t.icon, source = "rarehunt", huntHow = string.format("A Perfect hunt of an Albino %s in The Rare Hunt (Skinning), once per account.", b.name) })
end
addItem({ id = HUNT.TABARD.id, slot = HUNT.TABARD.slot, art = HUNT.TABARD.art, name = HUNT.TABARD.name, rarity = 4, c1 = { 1, 1, 1 }, c2 = { 1, 1, 1 },
  icon = HUNT.TABARD.icon, source = "rarehunt", huntHow = "Reach Lodge Mastery 15 in The Rare Hunt (Skinning) with this cat." })
addItem({ id = HUNT.BANNER_FX.id, slot = "effect", art = HUNT.BANNER_FX.art, name = HUNT.BANNER_FX.name, rarity = 4, c1 = { 1, 1, 1 },
  icon = HUNT.BANNER_FX.icon, source = "rarehunt", fxLayer = "back", fxAnim = "none",
  huntHow = "Two Lodge banners stand behind your cat. Buy the Hide and Hunt Lodge Banner with Lodge Patronage on The Rare Hunt's Season tab (Renown points)." })
TCF.ITEM_SOURCE_LINES = TCF.ITEM_SOURCE_LINES or {}
TCF.ITEM_SOURCE_LINES.rarehunt = function(self, it) return { it.huntHow or "Earned in The Rare Hunt (Skinning)." } end

---------------------------------------------------------------- the Huntmaster frieze on the Tycoon's Monument (looks only)
-- Lodge Mastery 10 and 20 (the best of any cat on the account) and the title the Huntmaster. Reads
-- db.hunt as it is: an account that never hunted gets no save table from the Monument.
HUNT.FRIEZES = {
  { key = "m10", icon = "Ability_Hunter_BeastTracking", name = "The Lodge Frieze",
    text = "Cats on the trail, carved round the plinth by the Hide and Hunt Lodge. For Lodge Mastery 10 in The Rare Hunt.",
    test = function(a) return (tonumber(a.mastery) or 0) >= 10 end },
  { key = "m20", icon = "Ability_Hunter_BeastTaming", name = "The Huntmaster's Frieze",
    text = "Gold-leafed beasts of Azeroth, from Humar the Pridelord to Princess Huhuran. For Lodge Mastery 20 in The Rare Hunt.",
    test = function(a) return (tonumber(a.mastery) or 0) >= 20 end },
  { key = "trophies", icon = "INV_Misc_Head_Tiger_01", name = "The Trophy Frieze",
    text = "All nine trophies of The Rare Hunt, carved in stone. For the title the Huntmaster.",
    test = function(a)
      if type(a.trophies) ~= "table" then return false end
      for _, b in ipairs(HUNT.BEASTS) do if not a.trophies[b.key] then return false end end
      return true
    end },
}
function HUNT.Friezes(self)
  local a = self.db and self.db.hunt
  local out = {}
  if type(a) ~= "table" then return out end
  for _, f in ipairs(HUNT.FRIEZES) do if f.test(a) then out[#out + 1] = f end end
  return out
end
TCF.MONUMENT_FRIEZES = TCF.MONUMENT_FRIEZES or {}
do
  local have = false
  for _, fn in ipairs(TCF.MONUMENT_FRIEZES) do if fn == HUNT.Friezes then have = true end end
  if not have then table.insert(TCF.MONUMENT_FRIEZES, HUNT.Friezes) end
end

---------------------------------------------------------------- Trade Quests
if TCF.QUEST_COUNTERS then
  TCF.QUEST_COUNTERS.rareHunts = function(db) return tonumber(db.stats and db.stats.rareHunts) or 0 end
  TCF.QUEST_COUNTERS.coldTrails = function(db) return tonumber(db.stats and db.stats.coldTrails) or 0 end
end
if TCF.QUEST_COUNTER_OPEN then
  -- offered when one of the account's cats is a skinning cat (a Rogue, Druid, Hunter or Shaman)
  local function anySkinner(self)
    if not (self.db and TCF.TradeClasses and self.WithTradeClass) then return false end
    for _, cl in ipairs(TCF.TradeClasses(self)) do
      local ok, yes = pcall(self.WithTradeClass, self, cl, function(me) return me:HuntOpen() end)
      if ok and yes then return true end
    end
    return false
  end
  TCF.QUEST_COUNTER_OPEN.rareHunts = anySkinner
  TCF.QUEST_COUNTER_OPEN.coldTrails = anySkinner
end
if TCF.QUEST_TEMPLATES and TCF.QUEST_TEMPLATES.daily then
  local have = {}
  for _, t in ipairs(TCF.QUEST_TEMPLATES.daily) do have[t[3]] = true end
  if not have.rareHunts then
    table.insert(TCF.QUEST_TEMPLATES.daily, { "Fresh Tracks", "Skin %s beast(s) in The Rare Hunt.", "rareHunts", { 1, 2 }, { 30, 50 }, "Ability_Hunter_BeastTracking" })
  end
  if not have.coldTrails then
    table.insert(TCF.QUEST_TEMPLATES.daily, { "Nose to the Ground", "Follow %s Cold Trail(s) in The Rare Hunt.", "coldTrails", { 5, 10 }, { 25, 45 }, "Ability_Hunter_Pathfinding" })
  end
end

---------------------------------------------------------------- New day (test tools)
-- the Hunt's daily counters are the kit's (pg_daily); this also clears every cat's pending pack note
function HUNT.TestDayReset(self)
  for _, cl in ipairs(TCF.TradeClasses and self.db and TCF.TradeClasses(self) or {}) do
    pcall(self.WithTradeClass, self, cl, function(me)
      local s = me:ProfState()
      if type(s.hunt) == "table" and type(s.hunt.pg) == "table" then s.hunt.pg.day, s.hunt.pg.d = nil, {} end
    end)
  end
  local a = self.db and self.db.hunt
  if type(a) == "table" and type(a.pg) == "table" then a.pg.day, a.pg.d = nil, {} end
end
if TCF.RegisterTestDayReset then TCF.RegisterTestDayReset("hunt", HUNT.TestDayReset) end

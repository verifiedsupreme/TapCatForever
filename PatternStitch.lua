-- TapCatForever: Pattern Stitch (1.8.0), the Tailoring mini-game, and its incremental layer, the
-- Tailor's Workroom. Frame-free rules on the shared kit (ProfGames.lua); the patterns and the seam
-- are PatternStitchData.lua, the drawing is UI_PatternStitch.lua and UI_PatternStitchHub.lua.
--
-- Play: hold the needle and guide it along a chalk line on a bolt of cloth. Green stitches are on
-- the line, gold ones a little off, red ones far off. Pins prick, glints pay. Grade C, B, A or S.
-- Who plays: Mage, Priest and Warlock cats (the cloth family). Every other cat gets one free
-- practice round from the game's screen.
--
-- Rewards (balance rules of the 1.8.0 plan):
--   * Fresh rounds (4 stored, 1 back every 3 h, 5 with the Pattern Drawer): Trade Gold of 60 / 120 /
--     220 / 400 seconds of the cat's own pre-Renown cloth income (C / B / A / S) through ONE EarnGold,
--     at most 12 Fresh payouts a day; Silken Thread reputation 10-50 (TCF:PGRep: the mini-games'
--     shared 250 a day per cat); TapCoins 2-5 (40 a day per account, one cap shared by every
--     mini-game); an S gives a Spool of Gold Thread (+15% Masterwork on the next Tailoring gear craft,
--     hold 3, or 5 with the Gilded Bobbin); an A or S rolls
--     the cloth family's rare find at 10 times the normal chance (2 a day per cat, sure after 12 S
--     seams without one, 10 at 50 Thimbles; A grades roll but never count toward that).
--   * Every round sewn by hand (Fresh or practice): Stitches (the layer's currency), pattern stars and
--     records, Tailoring skill-up rolls (1 to 3 by grade at the tier's teach level, at most PS.SKILL_DAY
--     points a realm day per cat, so endless practice rounds never replace crafting), and a Finishing
--     Seam on an A or S at your best cloth tier once you own a Bolt Rack (hold 2, earn 2 a day). A
--     Monogram pays 5 times a round of your best cloth tier (Stitches only).
--   * Bolts: Stitches plus a Finishing Seam make a Bolt; the Silken Thread buys 2 a day for (300 + 100 x
--     Bolt Rack) seconds of cloth income. Kittens never make Finishing Seams, so Bolt gold needs play.
--   * Apprentice Kittens sew Stitches at 0.4 x M x the best cloth tier's multiplier each a second, never
--     more than 8 x your reference round an hour (the average of your 5 best rounds this Season; fewer
--     than 5 count as 0). Away they work at 50% (+10% a Night Lamp level), 24 h at most. They never pay
--     gold, coins, reputation, finds, skill or stars; the Spool Winder (Gilded Bobbin 3) winds 1 spool
--     a realm day on a day they sewed.
--   * Seasons: close one for Thimbles = floor(sqrt(lifetime Stitches / 1e6)) minus those held (3 at
--     least). +10% Stitches a Thimble. Closing never refills a cap, pays no TapCoins, and gives 1 spool
--     a realm week.
-- Save data: per cat in the trade table, s.ps (TCF:PGState("ps")); per account in TCF.db.ps (the kit's).
--
-- API (TCF.PS namespace, TCF:PS* methods on the cat you play)
--   TCF:PSState() -> st                   TCF:PSOpen() -> bool (a cloth cat)
--   TCF:PSTier() -> n, row                 the Workroom tier this Season (1-5), TCF.PS.WORKROOM[n]
--   TCF:PSMult() -> M                      Stitches multiplier (Sharper Needle, Thimbles, Nimble, Ledger)
--   TCF:PSUpgrade(key) -> level            TCF:PSUpgradeCost(key) -> cost or nil   TCF:PSBuy(key) -> ok, why
--   TCF:PSPatternOpen(p) -> ok, why        TCF:PSPayTier(p) -> tier used for pay
--   TCF:PSNewRound(key, opts) -> round     opts: mirror, mono; round.seam is a PS.NewSeam
--   TCF:PSBegin(round) -> fresh            the needle is picked up: uses a Fresh charge when there is one
--   TCF:PSFinish(round) -> res             pays the round; res.lines are the rewards in plain words
--   TCF:PSCollect() -> n                   the kittens' basket into Stitches
--   TCF:PSBoltCost() -> stitches           TCF:PSMakeBolt() -> ok, why   TCF:PSSellBolt() -> ok, why|gold
--   TCF:PSCloseSeason() -> gain or false, why
--   TCF:PSStars(key) -> n   TCF:PSBookStars() -> n   TCF:PSEye(tier) -> bool
local ADDON, TCF = ...
local floor, min, max, sqrt = math.floor, math.min, math.max, math.sqrt
local PS = TCF.PS
local PG = TCF.PG
local KEY = "ps"
PS.KEY = KEY

local function num(v, d) v = tonumber(v); if not v or v ~= v or v == math.huge or v == -math.huge then return d end return v end

---------------------------------------------------------------- numbers
PS.FRESH_MAX, PS.FRESH_EVERY = 4, 3 * 3600
PS.REP = { S = 50, A = 35, B = 20, C = 10 }
PS.REP_DAY = 250   -- (the kit's PG.REP_DAY: Pattern Stitch pays through TCF:PGRep, shared with the other games)
PS.COINS = { S = 5, A = 4, B = 3, C = 2 }
PS.STARS = { S = 3, A = 2, B = 1, C = 0 }
PS.SPOOL_BONUS, PS.SPOOL_HOLD = 0.15, 3
PS.EYE_BONUS = 0.02
PS.RARE_MULT = 10
PS.SEAM_HOLD, PS.SEAM_DAY = 2, 2
PS.RACK_HOLD = 2
PS.MONO_EVERY, PS.MONO_MULT, PS.FRESH_MULT = 5, 5, 3
PS.STREAK_STEP, PS.PAW_CAP = 0.01, 0.25     -- Seam Streak: +1% a green stitch in a row, +25% cap a level
PS.WALL_CHAIN = 7                          -- the Seven-Glint Chain (Runecloth seams have 7 glints)
PS.KITTEN_RATE, PS.KITTEN_CEIL = 0.4, 8      -- Stitches a second each; at most 8 x refRound an hour
PS.SEASON_DIV, PS.SEASON_MIN = 1e6, 3
TCF.MASTERWORK_CAP = TCF.MASTERWORK_CAP or 0.50
-- the rare find a pattern's cloth tier can give (the cloth spot that first gives it, Workshop.lua)
PS.RARE_SPOT = { 2, 2, 3, 4, 5, 7 }
-- the Tailoring difficulty a pattern teaches at (TCF.SetTeachLevels on the tiers in skill order:
-- at least the tier's own skill, at most 30 below the next tier's), and the skill points Fresh and
-- practice rounds can teach a day per cat (practice is endless, so the cap keeps crafting the way to level)
PS.SKILL_DAY = 5
PS.TEACH = {}
do
  local order = {}
  for i, t in ipairs(PS.TIERS) do order[#order + 1] = { i = i, skill = t.skill } end
  table.sort(order, function(a, b) return a.skill < b.skill end)
  if TCF.SetTeachLevels then
    TCF.SetTeachLevels(order, function(e) return e.skill end, function(e, v) PS.TEACH[e.i] = v end)
  else
    for _, e in ipairs(order) do PS.TEACH[e.i] = max(1, e.skill) end
  end
end

function PS.TierMult(t) return 1.8 ^ (max(1, t) - 1) end

-- Workroom tiers, re-earned every Season (Stitches this Season and gates in the real profession)
PS.WORKROOM = {
  { key = "table",  name = "Cutting Table",   season = 0 },
  { key = "stall",  name = "Tailor's Stall",  season = 3000, coins = 50 },
  { key = "room",   name = "Workroom",        season = 1e6,  skill = 150, coins = 150 },
  { key = "atelier", name = "Atelier",        season = 2e8,  skill = 225, rep = 3000, rank = "Expert", coins = 300 },
  { key = "royal",  name = "Royal Workroom",  season = 1e10, skill = 300, rep = 7500, rank = "Artisan", renownEver = 500, coins = 600 },
}

-- the upgrades: cost = base x growth ^ level (Stitches); tier = the Workroom tier that sells it
PS.UPGRADES = {
  { key = "needle", name = "Sharper Needle", icon = "INV_Weapon_ShortBlade_05", tier = 1, max = 50, base = 25, growth = 1.75,
    text = "Each level: x1.10 Stitches, compounding." },
  { key = "wax", name = "Waxed Thread", icon = "INV_Fabric_Linen_02", tier = 1, max = 5, base = 150, growth = 3,
    text = "Each level: gold stitches pay 0.1 more (0.5 up to 1.0) and the green band is 1 wider." },
  { key = "lens", name = "Glint Lens", icon = "INV_Misc_Spyglass_02", tier = 1, max = 10, base = 400, growth = 2.6,
    text = "Each level: +5 Stitches a glint. Level 3 starts Glint Chains: glints back to back pay x1.5, x2, then x3." },
  { key = "paw", name = "Steady Paw", icon = "Ability_Druid_CatForm", tier = 1, max = 8, base = 1500, growth = 2.4,
    text = "Starts the Seam Streak: +1% Stitches for every green stitch in a row (a pin or a red stitch breaks it). Each level raises its cap by 25%, up to x3 at level 8 on the longest patterns." },
  { key = "ledger", name = "Tailor's Ledger", icon = "INV_Misc_Book_09", tier = 1, max = 1, base = 20000, growth = 1,
    text = "+1% Stitches for every star in your Pattern Book (54 stars, +54%)." },
  { key = "kitten", name = "Apprentice Kittens", icon = "INV_Box_PetCarrier_01", tier = 2, max = 60, base = 1000, growth = 1.22,
    text = "Each kitten sews 0.4 Stitches a second (times your multipliers and your best cloth). Kittens never sew more than 8 of your reference rounds an hour." },
  { key = "lamp", name = "Night Lamp", icon = "INV_Misc_Lantern_01", tier = 2, max = 5, base = 50000, growth = 5,
    text = "Kittens work at 50% while you're away. Each level adds 10% (100% at level 5). Away time still counts 24 hours at most." },
  { key = "rack", name = "Bolt Rack", icon = "INV_Fabric_Wool_03", tier = 3, max = 6, base = 200000, growth = 6,
    text = "Opens Bolts: Stitches and a Finishing Seam make a Bolt, and the Silken Thread buys 2 a day for (300 + 100 a level) seconds of your cloth income." },
  { key = "hoop", name = "Embroidery Hoop", icon = "INV_Misc_Ribbon_01", tier = 3, max = 1, base = 1e6, growth = 1,
    text = "After every 5th S grade, a 20 second Monogram round over your class crest pays 5 times the Stitches of a round on your best cloth." },
  { key = "bobbin", name = "Gilded Bobbin", icon = "INV_Misc_Gear_01", tier = 4, max = 3, base = 5e6, growth = 12,
    text = "Levels 1 and 2: hold 4, then 5 Spools of Gold Thread. Level 3: the Spool Winder, your kittens wind 1 spool a day." },
  { key = "drawer", name = "Pattern Drawer", icon = "INV_Misc_Note_05", tier = 4, max = 1, base = 2e8, growth = 1,
    text = "Store 5 Fresh rounds instead of 4. Still 1 back every 3 hours and 12 Fresh payouts a day." },
  { key = "twin", name = "Twin Needle", icon = "INV_Weapon_ShortBlade_14", tier = 5, max = 3, base = 5e8, growth = 8,
    text = "Mirrored patterns: a second needle copies yours on the other half of the cloth for x2 Stitches, on a tighter line. Each extra level widens it by 1." },
}
PS.UPGRADE_BY_KEY = {}
for i, u in ipairs(PS.UPGRADES) do u.index = i; PS.UPGRADE_BY_KEY[u.key] = u end

-- Thimble milestones: permanent, kept by every Season close
PS.THIMBLE_KEEPS = {
  { n = 3,   text = "The Tailor's Stall is open from the start of every Season.", short = "Tailor's Stall open from the start" },
  { n = 10,  text = "Waxed Thread starts maxed and the Tailor's Ledger is kept.", short = "Waxed Thread maxed, Ledger kept" },
  { n = 25,  text = "Your first 10 Apprentice Kittens are kept. Title: the Needleworker.", short = "10 kittens kept, the Needleworker" },
  { n = 50,  text = "Bolt Rack and Night Lamp levels are kept, your Shears get the Silver Thimble look, and a rare find is sure after 10 S seams instead of 12.", short = "Rack and Lamp kept, Silver Thimble, surer finds" },
  { n = 100, text = "Your first 10 Sharper Needle levels are kept and the Workroom is open from the start (Tailoring 150 still needed). Title: the Couturier.", short = "10 Needle levels and the Workroom, the Couturier" },
  { n = 250, text = "Title: Royal Tailor, and Bobbin, a white companion cat.", short = "Royal Tailor, and Bobbin the white cat" },
}

-- the Workroom wall: small goals that only hang a decoration
PS.WALL = {
  { key = "glint7",   name = "Seven-Glint Chain", icon = "Spell_Holy_MagicalSentry", short = "7 glints in a row",
    text = "Sew through 7 glints in a row. Only Runecloth and specialization patterns have that many." },
  { key = "perfect",  name = "Perfect Seam",    icon = "INV_Fabric_Silk_02",       short = "An S with only green stitches",
    text = "Get an S without a single gold or red stitch." },
  { key = "mono10",   name = "Monogram Master", icon = "INV_Misc_Ribbon_01",       short = "10 Monograms in one Season",
    text = "Sew 10 Monograms in one Season." },
  { key = "speed",    name = "Speed Tailor",    icon = "INV_Misc_PocketWatch_01",  short = "Two Season closes within a day",
    text = "Close a Season within a day of closing the one before." },
}

---------------------------------------------------------------- state
local function defaults()
  return { stitches = 0, season = 0, life = 0, thimbles = 0, up = {}, stars = {}, best = {}, spools = 0, seams = 0,
    bolts = 0, sCount = 0, mono = 0, monoSeason = 0, lastRef = 0, seasons = 0, tierBest = 1, wall = {}, rounds = 0,
    sel = "linenvest" }
end
local function cleanMap(t, keep)
  for k, v in pairs(t) do
    if not keep[k] or not num(v) then t[k] = nil else t[k] = max(0, num(v, 0)) end
  end
end
local function repair(st)
  for _, k in ipairs({ "stitches", "season", "life", "thimbles", "spools", "seams", "bolts", "sCount", "mono", "monoSeason",
                       "lastRef", "seasons", "rounds", "monoTotal", "sGrades", "seamsSewn" }) do
    st[k] = max(0, num(st[k], 0))
  end
  st.thimbles = floor(st.thimbles)
  st.tierBest = max(1, min(#PS.WORKROOM, floor(num(st.tierBest, 1))))
  for _, k in ipairs({ "up", "stars", "best", "wall" }) do if type(st[k]) ~= "table" then st[k] = {} end end
  cleanMap(st.up, PS.UPGRADE_BY_KEY)
  for k, v in pairs(st.up) do local u = PS.UPGRADE_BY_KEY[k]; st.up[k] = min(u.max, floor(v)) end
  cleanMap(st.stars, PS.PATTERN_BY_KEY)
  for k, v in pairs(st.stars) do st.stars[k] = min(3, floor(v)) end
  cleanMap(st.best, PS.PATTERN_BY_KEY)
  for k, v in pairs(st.best) do st.best[k] = min(1, v) end
  local wallKeys = {}
  for _, w in ipairs(PS.WALL) do wallKeys[w.key] = true end
  for k, v in pairs(st.wall) do if not v or not wallKeys[k] then st.wall[k] = nil else st.wall[k] = true end end
  local selP = PS.PATTERN_BY_KEY[st.sel or ""]
  if not selP or selP.monogram then st.sel = "linenvest" end
  if st.closeAt ~= nil and not num(st.closeAt) then st.closeAt = nil end
  if st.windDay ~= nil and not num(st.windDay) then st.windDay = nil end
  st.mirror = st.mirror and true or nil
  st.saveFresh = st.saveFresh and true or nil
  st.silverOff = st.silverOff and true or nil
end
PS.Defaults, PS.Repair = defaults, repair

---------------------------------------------------------------- small helpers
function TCF:PSState() return self:PGState(KEY) end
function TCF:PSOpen() return self:MainProf() == "cloth" end
function TCF:PSUpgrade(key, st) st = st or self:PSState(); return st.up[key] or 0 end
local function skill(self) return self.ProfSkill and self:ProfSkill("tailoring") or 1 end
local function rep(self) return self.GuildRep and self:GuildRep("tailoring") or 0 end
local function renownEver(self) local s = self:ProfState(); return max(num(s.renownEver, 0), num(s.renown, 0)) end
local function perk(self, k) return self.RenownPerk and self:RenownPerk(k) or 0 end

function TCF:PSStars(key, st) st = st or self:PSState(); return st.stars[key] or 0 end
function PS.BookStars(st)
  local n = 0
  for _, p in ipairs(PS.PATTERNS) do n = n + (st.stars[p.key] or 0) end
  return n
end
function TCF:PSBookStars() return PS.BookStars(self:PSState()) end
-- Tailor's Eye: every pattern of a tier at 3 stars
function PS.Eye(st, tier)
  local any = false
  for _, p in ipairs(PS.PATTERNS) do
    if p.tier == tier then any = true; if (st.stars[p.key] or 0) < 3 then return false end end
  end
  return any
end
function TCF:PSEye(tier) return PS.Eye(self:PSState(), tier) end

-- the Workroom tier this Season, from Stitches this Season and the real profession's gates
function PS.TierOf(self, st)
  st = st or self:PSState()
  local t = 1
  local W = PS.WORKROOM
  if st.season >= W[2].season or st.thimbles >= 3 then t = 2 else return t end
  if (st.season >= W[3].season or st.thimbles >= 100) and skill(self) >= W[3].skill then t = 3 else return t end
  if st.season >= W[4].season and skill(self) >= W[4].skill and rep(self) >= W[4].rep then t = 4 else return t end
  if st.season >= W[5].season and skill(self) >= W[5].skill and rep(self) >= W[5].rep and renownEver(self) >= W[5].renownEver then t = 5 end
  return t
end
function TCF:PSTier() local t = PS.TierOf(self); return t, PS.WORKROOM[t] end

-- M: every Stitches multiplier (none of them reads Renown, Trade Gold or income)
function PS.MultOf(self, st)
  st = st or self:PSState()
  local m = 1.1 ^ (st.up.needle or 0) * (1 + 0.10 * st.thimbles) * (1 + 0.10 * perk(self, "nimble"))
  if (st.up.ledger or 0) > 0 then m = m * (1 + 0.01 * PS.BookStars(st)) end
  return m
end
function TCF:PSMult() return PS.MultOf(self) end

-- patterns open with Tailoring skill; specialization patterns pay at the Runecloth tier until the Atelier
function TCF:PSPatternOpen(p)
  if type(p) == "string" then p = PS.PATTERN_BY_KEY[p] end
  if not p then return false, "Unknown pattern." end
  if p.monogram then return true end
  local need = PS.TIERS[p.tier].skill
  if skill(self) < need then return false, string.format("Opens at Tailoring %d.", need) end
  return true
end
function TCF:PSPayTier(p, st)
  if type(p) == "string" then p = PS.PATTERN_BY_KEY[p] end
  if not p then return 1 end
  if p.tier == 6 and PS.TierOf(self, st) < 4 then return 5 end
  return p.tier
end
-- the best tier this cat has open (by the tier its patterns pay at)
function TCF:PSBestTier(st)
  local best = 1
  for _, p in ipairs(PS.PATTERNS) do
    if self:PSPatternOpen(p) then best = max(best, self:PSPayTier(p, st)) end
  end
  return best
end

function TCF:PSSpoolCap(st) st = st or self:PSState(); return PS.SPOOL_HOLD + min(2, st.up.bobbin or 0) end
function TCF:PSGoldWeight(st) st = st or self:PSState(); return 0.5 + 0.1 * (st.up.wax or 0) end

---------------------------------------------------------------- upgrades
function TCF:PSUpgradeCost(key, st)
  st = st or self:PSState()
  local u = PS.UPGRADE_BY_KEY[key]
  if not u then return nil end
  local lv = st.up[key] or 0
  if lv >= u.max then return nil end
  return floor(u.base * u.growth ^ lv + 0.5)
end
function TCF:PSBuy(key)
  local u = PS.UPGRADE_BY_KEY[key]
  if not u then return false, "Unknown upgrade." end
  if not self:PSOpen() then return false, "Pattern Stitch is the Tailoring game of Mage, Priest and Warlock cats." end
  local st = self:PSState()
  local cost = self:PSUpgradeCost(key, st)
  if not cost then return false, u.name .. " is at its top level." end
  if PS.TierOf(self, st) < u.tier then return false, string.format("%s opens with the %s.", u.name, PS.WORKROOM[u.tier].name) end
  if st.stitches < cost then return false, string.format("You need %s Stitches.", TCF.BigInt(cost)) end
  st.stitches = st.stitches - cost
  st.up[key] = (st.up[key] or 0) + 1
  if key == "kitten" and st.up.kitten == 1 then st.kitSince = PG.Now() end
  self:PGCheckMilestones(KEY)
  if self.MarkDirty then self:MarkDirty() end
  return true
end

---------------------------------------------------------------- the kit registration
local function ref(self) return self:PGRef(KEY) end
local function kittenRate(self, st)
  local n = st.up.kitten or 0
  if n <= 0 or PS.TierOf(self, st) < 2 then return 0 end
  return PS.KITTEN_RATE * n * PS.MultOf(self, st) * PS.TierMult(self:PSBestTier(st))
end
PS.KittenRate = kittenRate

local MILESTONES = {}
PS.MILESTONES = MILESTONES

-- test tools (TestTools.lua; the kit registers them, with its own ps_charges, ps_daily and ps_cart)
local function addStitches(st, n) st.stitches, st.season, st.life = st.stitches + n, st.season + n, st.life + n end
PS.BOOSTS = {
  { key = "ps_stitches", label = "+ Stitches (20 reference rounds, at least 100,000)", all = true, fn = function(self)
      if not self:PSOpen() then return false end
      addStitches(self:PSState(), max(1e5, 20 * self:PGRef(KEY)))
    end },
  { key = "ps_tier", label = "Stitches for the next Workroom tier", all = true, fn = function(self)
      if not self:PSOpen() then return false end
      local st = self:PSState()
      local nxt = PS.WORKROOM[PS.TierOf(self, st) + 1]
      if not nxt then return false end
      addStitches(st, max(0, nxt.season - st.season))
      local t = PS.TierOf(self, st)
      if t > st.tierBest then st.tierBest = t end
      self:PGCheckMilestones(KEY)
    end },
  { key = "ps_gates", label = "Tailoring 300, Artisan and 500 Renown (every Workroom gate)", all = true, fn = function(self)
      if not self:PSOpen() then return false end
      local s = self:ProfState()
      s.skill.tailoring = 300
      if self.AddGuildRep and self:GuildRep("tailoring") < 7500 then self:AddGuildRep("tailoring", 7500 - self:GuildRep("tailoring")) end
      s.renownEver = max(num(s.renownEver, 0), 500)
    end },
  { key = "ps_thimbles", label = "+25 Thimbles", all = true, fn = function(self)
      if not self:PSOpen() then return false end
      local st = self:PSState()
      st.thimbles = st.thimbles + 25
      st.life = max(st.life, PS.SEASON_DIV * st.thimbles ^ 2)
      self:PGCheckMilestones(KEY)
    end },
  { key = "ps_stars", label = "Three stars on every pattern", all = true, fn = function(self)
      if not self:PSOpen() then return false end
      local st = self:PSState()
      for _, p in ipairs(PS.PATTERNS) do st.stars[p.key] = 3; st.best[p.key] = max(st.best[p.key] or 0, 0.95) end
      self:PGCheckMilestones(KEY)
    end },
  { key = "ps_spools", label = "Fill the spool box and the Finishing Seams", all = true, fn = function(self)
      if not self:PSOpen() then return false end
      local st = self:PSState()
      st.spools, st.seams = self:PSSpoolCap(st), PS.SEAM_HOLD
    end },
  { key = "ps_mono", label = "A Monogram round ready", all = true, fn = function(self)
      if not self:PSOpen() then return false end
      local st = self:PSState(); st.mono = min(3, (st.mono or 0) + 1)
    end },
  { key = "ps_free", label = "Give back the free practice round", all = true, fn = function(self)
      local st = self:PSState(); st.freeTry = nil
    end },
}

PS.def = PG.Register({
  key = KEY, name = "Pattern Stitch", field = "ps", account = "ps",
  open = function(self) return self:PSOpen() end,
  family = "cloth",
  defaults = defaults, repair = repair,
  charges = { max = function(self, st) return PS.FRESH_MAX + min(1, st.up and st.up.drawer or 0) end, every = PS.FRESH_EVERY },
  -- Fresh rounds: 12 payouts a day of at most 400 s (4,800 s); Bolts their own pool, 2 a day of 900 s at most
  pay = { full = 12 * 400, hard = 12 * 400, taper = 0, floor = 1e4, payouts = 12,
          pools = { bolt = { full = 1800, hard = 1800, taper = 0, floor = 1e4, payouts = 2 } } },
  coins = { day = 40 },
  -- rare finds: 2 a day per cat and 4 a day per account (three cloth classes cannot farm it); pity
  -- counts S seams only (PSFinish rolls A grades with noPity)
  rare = { day = 2, account = 4, pity = function(self, st) return (st.thimbles or 0) >= 50 and 10 or 12 end },
  idle = {
    best = 5, strict = true, unit = "Stitches", bank = 86400,
    rate = function(self, st, r) return kittenRate(self, st) end,
    ceiling = function(self, st, r) return PS.KITTEN_CEIL * r / 3600 end,
    offline = function(self, st) return min(1, 0.5 + 0.1 * (st.up.lamp or 0)) end,
    -- the Spool Winder: 1 spool a realm day on a day the kittens sewed, never one per day missed
    produce = function(self, st, added, cart)
      if (st.up.bobbin or 0) >= 3 and added >= 1 then
        local today = PG.Day()
        if not st.windDay or st.windDay < today then
          st.windDay = today
          if st.spools < self:PSSpoolCap(st) then st.spools = st.spools + 1; cart.extra.spool = (cart.extra.spool or 0) + 1 end
        end
      end
    end,
    collect = function(self, st, whole, extra)
      st.stitches, st.season, st.life = st.stitches + whole, st.season + whole, st.life + whole
    end,
  },
  prestige = {
    div = PS.SEASON_DIV, exp = 0.5, min = PS.SEASON_MIN,
    life = function(st) return st.life or 0 end, held = function(st) return st.thimbles or 0 end,
    can = function(self, st) if PS.active then return false, "Finish your seam first." end return true end,
    apply = function(self, st, gain) PS.ApplySeasonClose(self, st, gain) end,
  },
  milestones = MILESTONES,
  boosts = PS.BOOSTS,
  -- two cats of one class merged (an old save): the higher of everything, nothing summed, and the
  -- base cat keeps its own Stitches
  merge = function(a, b)
    for _, k in ipairs({ "thimbles", "life", "lastRef", "spools", "seams", "bolts", "seasons", "tierBest", "monoTotal", "sGrades", "rounds" }) do
      b[k] = max(num(b[k], 0), num(a[k], 0))
    end
    for _, t in ipairs({ "stars", "best", "up" }) do
      if type(a[t]) == "table" then
        b[t] = type(b[t]) == "table" and b[t] or {}
        for k, v in pairs(a[t]) do if num(v) then b[t][k] = max(num(b[t][k], 0), num(v, 0)) end end
      end
    end
    if type(a.wall) == "table" then
      b.wall = type(b.wall) == "table" and b.wall or {}
      for k, v in pairs(a.wall) do if v then b.wall[k] = true end end
    end
    if num(a.windDay) then b.windDay = max(num(b.windDay, 0), num(a.windDay, 0)) end
    b.silver = (a.silver or b.silver) and true or nil
  end,
})

---------------------------------------------------------------- milestones (once per cat; account gifts once per account)
local function coinsOnce(self, flag, n)
  if n and n > 0 and self:PGOnce(KEY, "coins_" .. flag, "account") and self.AddCoins then
    self:AddCoins(n)
    return n
  end
  return 0
end
local function giveItem(self, id)
  local it = TCF.ITEMS and TCF.ITEMS[id]
  if it and self.Owned and not self:Owned()[id] and self.GrantItem then self:GrantItem(it, "Pattern Stitch") end
end
local function title(self, t) if self.EarnTitle then self:EarnTitle(t) end end
local function addMS(key, name, test, reward, text)
  MILESTONES[#MILESTONES + 1] = { key = key, name = name, test = test, reward = reward, text = text }
end
local W = PS.WORKROOM
addMS("tier2", "Tailor's Stall", function(self, st) return st.tierBest >= 2 end,
  function(self, st) coinsOnce(self, "tier2", W[2].coins) end, "Apprentice Kittens and the Night Lamp. 50 TapCoins once per account.")
addMS("tier3", "Workroom", function(self, st) return st.tierBest >= 3 end,
  function(self, st) giveItem(self, "tap_ps_chalk"); coinsOnce(self, "tier3", W[3].coins) end,
  "The Bolt Rack and the Embroidery Hoop. The Chalk Dust tap effect, and 150 TapCoins once per account.")
addMS("tier4", "Atelier", function(self, st) return st.tierBest >= 4 end,
  function(self, st) giveItem(self, "acc_ps_tape"); coinsOnce(self, "tier4", W[4].coins) end,
  "The Gilded Bobbin, the Pattern Drawer and full Stitches from specialization patterns. The Tailor's Measuring Tape, and 300 TapCoins once per account.")
addMS("tier5", "Royal Workroom", function(self, st) return st.tierBest >= 5 end,
  function(self, st) giveItem(self, "head_ps_cap"); coinsOnce(self, "tier5", W[5].coins) end,
  "The Twin Needle. The Royal Pincushion Cap, and 600 TapCoins once per account.")
addMS("th25", "25 Thimbles", function(self, st) return st.thimbles >= 25 end,
  function(self, st) title(self, "the Needleworker"); coinsOnce(self, "th25", 250) end)
addMS("th50", "50 Thimbles", function(self, st) return st.thimbles >= 50 end,
  function(self, st)
    st.silver = true
    if self.HallToolRefresh then pcall(self.HallToolRefresh, self) end
    if self.Print and not self.tradeQuiet then self:Print("Silver Thimble: your Shears shine silver on the spots page. Turn it off or on in Pattern Stitch's Season tab.", true) end
  end, "The Silver Thimble look for your Shears and needle, and a sure rare find after 10 S seams.")
addMS("th100", "100 Thimbles", function(self, st) return st.thimbles >= 100 end,
  function(self, st) title(self, "the Couturier"); coinsOnce(self, "th100", 250) end)
addMS("th250", "250 Thimbles", function(self, st) return st.thimbles >= 250 end,
  function(self, st) title(self, "Royal Tailor"); coinsOnce(self, "th250", 250); PS.GiveBobbin(self) end)
addMS("book", "Pattern Book", function(self, st) return PS.BookStars(st) >= 3 * #PS.PATTERNS end,
  function(self, st) title(self, "Seamstress of Stormwind") end, "Every pattern at 3 stars: the title Seamstress of Stormwind.")
for _, w in ipairs(PS.WALL) do
  addMS("wall_" .. w.key, w.name, function(self, st) return st.wall[w.key] and true or false end, nil, w.text)
end

---------------------------------------------------------------- Season close (prestige)
function PS.ApplySeasonClose(self, st, gain)
  local now = PG.Now()
  st.lastRef = self:PGRef(KEY)
  if st.closeAt and now - st.closeAt <= 86400 and now >= st.closeAt then st.wall.speed = true end
  st.closeAt = now
  st.thimbles = st.thimbles + gain
  st.seasons = st.seasons + 1
  st.stitches, st.season, st.monoSeason = 0, 0, 0
  local old = st.up
  local up = {}
  local T = st.thimbles
  if T >= 10 then up.wax = PS.UPGRADE_BY_KEY.wax.max; if (old.ledger or 0) > 0 then up.ledger = 1 end end
  if T >= 25 then up.kitten = min(old.kitten or 0, 10) end
  if T >= 50 then up.rack, up.lamp = old.rack, old.lamp end
  if T >= 100 then up.needle = min(old.needle or 0, 10) end
  st.up = up
  -- once a realm week, closing a Season winds a spool (never past the hold cap)
  if st.spools < self:PSSpoolCap(st) and self:PGTake(KEY, "closeSpool", 1, 1, "week") >= 1 then
    st.spools = st.spools + 1
    PS.lastCloseSpool = true
  else PS.lastCloseSpool = false end
end

function TCF:PSCloseSeason()
  if not self:PSOpen() then return false, "closed" end
  self:PSCollect()
  local gain, why = self:PGPrestige(KEY)
  if not gain then return false, why end
  self:PGCheckMilestones(KEY)
  if self.MarkDirty then self:MarkDirty() end
  return gain
end
function TCF:PSSeasonGain() return self:PGPrestigeGain(KEY) end

---------------------------------------------------------------- the kittens' basket
function TCF:PSCollect()
  if not self:PSOpen() then return 0 end
  local whole, extra = self:PGIdleCollect(KEY)
  return whole, extra
end

---------------------------------------------------------------- Bolts
function TCF:PSBoltCost(st)
  st = st or self:PSState()
  return max(1000, floor(40 * max(ref(self), 0.25 * (st.lastRef or 0)) + 0.5))
end
function TCF:PSMakeBolt()
  local st = self:PSState()
  if (st.up.rack or 0) < 1 then return false, "Buy a Bolt Rack first (Workroom)." end
  if st.bolts >= PS.RACK_HOLD then return false, "The rack holds 2 Bolts. Sell one first." end
  if st.seams < 1 then return false, "A Bolt needs a Finishing Seam: sew an A or S on your best cloth." end
  local cost = self:PSBoltCost(st)
  if st.stitches < cost then return false, string.format("You need %s Stitches.", TCF.BigInt(cost)) end
  st.stitches = st.stitches - cost
  st.seams = st.seams - 1
  st.bolts = st.bolts + 1
  if self.MarkDirty then self:MarkDirty() end
  return true
end
function TCF:PSBoltSecs(st) st = st or self:PSState(); return 300 + 100 * (st.up.rack or 0) end
function TCF:PSSellBolt()
  local st = self:PSState()
  if st.bolts < 1 then return false, "No Bolts on the rack." end
  if not self:PSOpen() then return false, "Pattern Stitch is the Tailoring game of Mage, Priest and Warlock cats." end
  if self:PGUsed(KEY, "payouts_bolt", "day") >= 2 then return false, "The Silken Thread buys 2 Bolts a day. Come back after the daily reset." end
  local gold, secs = self:PGPay(KEY, self:PSBoltSecs(st), { pool = "bolt", payout = true })
  if (secs or 0) <= 0 then return false, "The Silken Thread buys 2 Bolts a day. Come back after the daily reset." end
  st.bolts = st.bolts - 1
  if self.MarkDirty then self:MarkDirty() end
  return true, gold, secs
end

---------------------------------------------------------------- Tailoring skill from Fresh rounds
-- 1 to 3 rolls by grade at the pattern tier's teach level, never more than PS.SKILL_DAY points a
-- realm day per cat; returns the points gained
function PS.SkillRolls(self, p, grade)
  if not (self.ProfSkillUp and self.ProfUnlocked and self:ProfUnlocked("tailoring")) then return 0 end
  local rolls = (grade.key == "S" and 3) or (grade.key == "A" and 2) or 1
  local ups = 0
  for _ = 1, rolls do
    if self:PGUsed(KEY, "skill", "day") >= PS.SKILL_DAY then break end
    if self:ProfSkillUp("tailoring", PS.TEACH[p.tier] or 1) then
      ups = ups + 1
      self:PGAddCount(KEY, "skill", 1, "day")
    end
  end
  return ups
end
function TCF:PSSkillLeft() return max(0, PS.SKILL_DAY - self:PGUsed(KEY, "skill", "day")) end

---------------------------------------------------------------- a round
-- round = { key, pattern, seam, mono, mirror, free, cls, fresh (set by PSBegin), begun }
-- A round belongs to the cat that made it (round.cls): PSBegin and PSFinish run on that cat even
-- when the player has switched to another one meanwhile, so nothing is checked on one cat and paid
-- to another.
local function curClass(self) return self.tradeClass or (self.db and self.db.class) end
local function onRoundCat(self, round, fn)
  local cls = round and round.cls
  if cls and cls ~= curClass(self) and self.WithTradeClass then return self:WithTradeClass(cls, fn, round) end
  return fn(self, round)
end
function TCF:PSNewRound(key, opts)
  opts = opts or {}
  local p = PS.PATTERN_BY_KEY[key]
  if not p then return nil, "Unknown pattern." end
  local open = self:PSOpen()
  local st = self:PSState()
  local free = false
  if not open then
    if st.freeTry then return nil, "Your free practice round is used. Pattern Stitch is the Tailoring game of Mage, Priest and Warlock cats." end
    free = true
    if p.tier ~= 1 then p = PS.PATTERNS[1]; key = p.key end
  else
    if opts.mono then
      if (st.mono or 0) < 1 then return nil, "No Monogram is ready." end
      p = PS.MonogramFor(curClass(self))
      key = p.key
    else
      local ok, why = self:PSPatternOpen(p)
      if not ok then return nil, why end
    end
  end
  local mirror = open and opts.mirror and not opts.mono and (st.up.twin or 0) >= 1 and PS.TierOf(self, st) >= 5 or false
  local tier = PS.TIERS[p.tier]
  local green = tier.green + (open and (st.up.wax or 0) or 0)
  if mirror then green = green - 2 + ((st.up.twin or 1) - 1) end
  local lens = open and (st.up.lens or 0) or 0
  local seam = PS.NewSeam(key, { mirror = mirror, green = green, lens = lens, chains = lens >= 3 })
  return { key = key, pattern = p, seam = seam, mono = p.monogram and true or false, mirror = mirror, free = free, cls = curClass(self) }
end

-- the needle is picked up the first time: a Fresh charge is used now (unless the player keeps them)
local function beginRound(self, round)
  round.begun = true
  PS.active = round
  local st = self:PSState()
  -- a Monogram is used when its needle is picked up
  if round.mono then st.mono = max(0, (st.mono or 0) - 1) end
  if round.free or round.mono or not self:PSOpen() then round.fresh = false; return false end
  if st.saveFresh then round.fresh = false; return false end
  round.fresh = self:PGStartRound(KEY) and true or false
  return round.fresh
end
function TCF:PSBegin(round)
  if not round or round.begun then return round and round.fresh end
  return onRoundCat(self, round, beginRound)
end

local function line(t, text, col) t[#t + 1] = { text = text, color = col } end
local GOLDC, GREEN, GREY, PURPLE, BLUE = { 1, 0.82, 0.2 }, { 0.4, 1, 0.4 }, { 0.75, 0.75, 0.75 }, { 0.75, 0.5, 1 }, { 0.5, 0.75, 1 }

local function finishRound(self, round)
  round.done = true
  if PS.active == round then PS.active = nil end
  local r = round.seam:Result()
  local grade = PG.Grade(KEY, r.score)
  local res = { seam = r, grade = grade, lines = {}, stitches = 0, gold = 0, key = round.key, fresh = round.fresh, mono = round.mono, free = round.free }
  round.res = res
  local L = res.lines
  local st = self:PSState()
  if round.free then
    st.freeTry = true
    line(L, "A free practice round. Nothing is paid for it.", GREY)
    line(L, "Pattern Stitch is the Tailoring game of Mage, Priest and Warlock cats.", GREY)
    return res
  end
  if not self:PSOpen() then return res end
  local p = round.pattern
  -- Stitches
  local paw = st.up.paw or 0
  -- the Seam Streak: +1% for every green stitch in a row, capped at +25% a Steady Paw level (the
  -- longest patterns have about 200 stitches, so level 8's x3 needs a long seam sewn clean)
  local streak = paw >= 1 and (1 + min(PS.PAW_CAP * paw, PS.STREAK_STEP * r.streakBest)) or 1
  local base = r.G + r.Y * self:PSGoldWeight(st) + r.glintVal
  -- a Monogram pays at the cat's best cloth tier: 5 times a round of the finest cloth it sews
  local payTier = round.mono and self:PSBestTier(st) or self:PSPayTier(p, st)
  res.payTier = payTier
  local refVal = base * streak * (grade.mult or 1) * PS.TierMult(payTier) * PS.MultOf(self, st) * (r.mirror and 2 or 1)
  local total = refVal * (round.mono and PS.MONO_MULT or 1) * (round.fresh and PS.FRESH_MULT or 1)
  total = floor(total + 0.5)
  st.stitches, st.season, st.life = st.stitches + total, st.season + total, st.life + total
  res.stitches, res.streak = total, streak
  line(L, string.format("+%s Stitches", TCF.BigInt(total)), GOLDC)
  st.rounds = st.rounds + 1
  if self.db and type(self.db.stats) == "table" then self.db.stats.seamsSewn = (tonumber(self.db.stats.seamsSewn) or 0) + 1 end
  if round.mono then
    st.monoSeason, st.monoTotal = st.monoSeason + 1, (st.monoTotal or 0) + 1
    if st.monoSeason >= 10 then st.wall.mono10 = true end
    line(L, string.format("Monogram: 5 times the Stitches of a %s round.", PS.TIERS[payTier] and PS.TIERS[payTier].name or "Linen"), PURPLE)
  else
    self:PGRecordRun(KEY, refVal)
    -- stars and records
    local stars = PS.STARS[grade.key] or 0
    local before = st.stars[p.key] or 0
    if stars > before then
      st.stars[p.key] = stars
      res.newStars = stars
      line(L, string.format("New record: %d %s on %s", stars, stars == 1 and "star" or "stars", p.name), GOLDC)
      if stars == 3 and PS.Eye(st, p.tier) then
        line(L, string.format("Tailor's Eye for %s: +2%% Masterwork with this cloth or finer", PS.TIERS[p.tier].name), PURPLE)
      end
    end
    if r.score > (st.best[p.key] or 0) then st.best[p.key] = r.score end
    -- wall goals
    if r.chainBest >= PS.WALL_CHAIN then st.wall.glint7 = true end
    if grade.key == "S" and r.Y == 0 and r.R == 0 then st.wall.perfect = true end
    -- a Finishing Seam: an A or S at your best cloth tier, once you own a Bolt Rack
    if (grade.key == "A" or grade.key == "S") and (st.up.rack or 0) >= 1 and self:PSPayTier(p, st) >= self:PSBestTier(st) and st.seams < PS.SEAM_HOLD then
      if self:PGTake(KEY, "seams", 1, PS.SEAM_DAY, "day") >= 1 then
        st.seams = st.seams + 1
        line(L, "+1 Finishing Seam (for a Bolt)", GREEN)
      end
    end
    -- the Monogram: every 5th S, with the Embroidery Hoop
    if grade.key == "S" then
      st.sGrades = (st.sGrades or 0) + 1
      if (st.up.hoop or 0) >= 1 then
        st.sCount = st.sCount + 1
        if st.sCount >= PS.MONO_EVERY then
          st.sCount = st.sCount - PS.MONO_EVERY
          st.mono = min(3, st.mono + 1)
          res.monoReady = true
          line(L, "A Monogram round is ready.", PURPLE)
        end
      end
    end
  end
  -- Fresh rewards
  if round.fresh then
    -- the rarest rewards first, so the result card never loses them
    if (grade.key == "A" or grade.key == "S") and not round.mono then
      -- pity counts S seams only: an A rolls at the same chance but never counts toward a sure find
      local chance = (TCF.RARE_FIND_CHANCE or 0.004) * PS.RARE_MULT
      local find = self:PGRareRoll(KEY, PS.RARE_SPOT[p.tier] or 2, chance, { noPity = grade.key ~= "S" })
      if find then res.find = find; line(L, "Rare find: " .. find.name, PURPLE) end
    end
    local paid = self:PGFinishRound(KEY, grade, true)
    res.gold, res.secs = paid.gold or 0, paid.secs or 0
    if res.gold > 0 then line(L, string.format("Fresh round: %s Trade Gold (%d seconds of cloth income)", TCF.GoldStr(res.gold), floor(res.secs + 0.5)), GOLDC)
    else line(L, "Fresh round: the 12 Fresh payouts for today are done.", GREY) end
    -- the mini-games' shared daily reputation cap (with Cross-Pollination and Rush Hour)
    local got = self:PGRep(PS.REP[grade.key] or 0)
    if got > 0 and self.AddGuildRep then self:AddGuildRep("tailoring", got); line(L, string.format("+%d Silken Thread reputation", got), BLUE) end
    local coins = self:PGCoins(KEY, PS.COINS[grade.key] or 0)
    if coins > 0 then res.coins = coins; line(L, string.format("+%d TapCoins", coins), GOLDC) end
    if grade.key == "S" and not round.mono then
      if st.spools < self:PSSpoolCap(st) then
        st.spools = st.spools + 1
        res.spool = true
        line(L, "+1 Spool of Gold Thread (+15% Masterwork on your next Tailoring craft)", GOLDC)
      else line(L, "Your spool box is full.", GREY) end
    end
  elseif not round.mono then
    line(L, "Practice round: Stitches, stars and skill only.", GREY)
  end
  -- Tailoring skill-up rolls (Fresh and practice rounds, PS.SKILL_DAY points a day per cat)
  if not round.mono then
    local ups = PS.SkillRolls(self, p, grade)
    if ups > 0 then line(L, string.format("Tailoring skill +%d (now %d)", ups, skill(self)), BLUE) end
  end
  -- Workroom tier and milestones
  local t = PS.TierOf(self, st)
  if t > st.tierBest then st.tierBest = t end
  res.milestones = self:PGCheckMilestones(KEY)
  if self.MarkDirty then self:MarkDirty() end
  return res
end
function TCF:PSFinish(round)
  if not round or round.done then return round and round.res end
  return onRoundCat(self, round, finishRound)
end

-- the round the window shows: forget it when the window closes
function PS.Abandon(self, round)
  if round and round.begun and not round.done then return self:PSFinish(round) end
  if PS.active == round then PS.active = nil end
end

---------------------------------------------------------------- Masterwork: Gold Thread and Tailor's Eye
TCF.MASTERWORK_BONUS = TCF.MASTERWORK_BONUS or {}
TCF.MASTERWORK_USED = TCF.MASTERWORK_USED or {}
local function tailoringGear(r) return type(r) == "table" and r.prof == "tailoring" and r.gear and not r.starter end
-- the cloth tier of a recipe: its finest cloth (CraftData.lua TCF.CRAFT_MAT_TIER)
function PS.RecipeTier(r)
  local t = 0
  for m in pairs(r.mats or {}) do t = max(t, (TCF.CRAFT_MAT_TIER or {})[m] or 0) end
  return t
end
function PS.EyeBonus(self, r)
  if not tailoringGear(r) or not self.db then return 0 end
  local st = self:PSState()
  local rt = PS.RecipeTier(r)
  local n = 0
  for t = 1, min(6, rt) do if PS.Eye(st, t) then n = n + 1 end end
  return PS.EYE_BONUS * n
end
TCF.MASTERWORK_BONUS[#TCF.MASTERWORK_BONUS + 1] = function(self, r)
  if not tailoringGear(r) or not self.db then return 0 end
  local st = self:PSState()
  return PS.EyeBonus(self, r) + ((st.spools or 0) > 0 and PS.SPOOL_BONUS or 0)
end
TCF.MASTERWORK_USED[#TCF.MASTERWORK_USED + 1] = function(self, r)
  if not tailoringGear(r) or not self.db then return end
  local st = self:PSState()
  if (st.spools or 0) > 0 then
    st.spools = st.spools - 1
    if not self.tradeQuiet and self.Print then
      self:Print(string.format("A Spool of Gold Thread went into that craft (%d left).", st.spools), true)
    end
  end
end

---------------------------------------------------------------- the Nimble Needle (Renown shop)
-- side = true: a mini-game perk, so the Hall of Renown's Legacy perks don't wait for it
if TCF.RENOWN_PERKS and not TCF.RENOWN_PERK_BY_KEY.nimble then
  -- can: only a cloth cat (Mage, Priest, Warlock) can buy it (ProfDepth.lua TCF:BuyRenownPerk)
  local p = { key = "nimble", name = "Nimble Needle", icon = "INV_Weapon_ShortBlade_05", costs = { 150, 450, 1350 }, side = true,
    text = "Pattern Stitch (Tailoring cats): +10% Stitches per rank. It only helps the mini-game.",
    can = function(self) return self.PSOpen and self:PSOpen() and true or false end,
    cantWhy = "The Nimble Needle is for Mage, Priest and Warlock cats, who play Pattern Stitch.", cantShort = "cloth cats" }
  TCF.RENOWN_PERKS[#TCF.RENOWN_PERKS + 1] = p
  TCF.RENOWN_PERK_BY_KEY.nimble = p
end

---------------------------------------------------------------- the Silver Thimble look (50 Thimbles)
-- the cloth cat's hand tool on the spots page turns silver and its name gets "Silver", like the Hall
-- of Renown's Gilded Tool (which wins when it is on). A look only, switched on the Season tab.
function PS.SilverOwned(self)
  if not (self.db and self.PSOpen and self:PSOpen()) then return false end
  return self:PSState().silver and true or false
end
function PS.SilverOn(self) return PS.SilverOwned(self) and not self:PSState().silverOff end
function TCF:PSSetSilver(on)
  if not PS.SilverOwned(self) then return false end
  self:PSState().silverOff = (not on) or nil
  if self.HallToolRefresh then self:HallToolRefresh() end
  if self.MarkDirty then self:MarkDirty() end
  return true
end
local function gildedOn(self) return self.HallToolOn and self:HallToolOn() and true or false end
do
  local baseLook = TCF.HallToolLook
  function TCF:HallToolLook(tex, locked)
    if not tex then return end
    if baseLook then baseLook(self, tex, locked)
    else
      if locked ~= nil then tex.hallLocked = locked and true or nil end
      if tex.SetDesaturated then tex:SetDesaturated(tex.hallLocked and true or false) end
      if tex.SetVertexColor then tex:SetVertexColor(1, 1, 1) end
    end
    if not tex.hallLocked and not gildedOn(self) and PS.SilverOn(self) then
      if tex.SetDesaturated then tex:SetDesaturated(true) end
      if tex.SetVertexColor then tex:SetVertexColor(0.86, 0.93, 1) end
    end
  end
  local baseName = TCF.ToolName
  if baseName then
    function TCF:ToolName(prof, lvl)
      local n = baseName(self, prof, lvl)
      if self.db and not gildedOn(self) and PS.SilverOn(self) then n = "Silver " .. n end
      return n
    end
  end
end

---------------------------------------------------------------- cosmetics and the companion
local function addItem(it)
  if not TCF.ITEMS or TCF.ITEMS[it.id] then return TCF.ITEMS and TCF.ITEMS[it.id] end
  it.price = TCF.RARITY[it.rarity].price
  TCF.ITEMS[it.id] = it
  TCF.ITEM_LIST[#TCF.ITEM_LIST + 1] = it
  return it
end
addItem({ id = "tap_ps_chalk", slot = "tap", art = "ps_chalk", name = "Chalk Dust", rarity = 3, c1 = { 1, 1, 1 },
  icon = "INV_Misc_Dust_01", source = "patternstitch", psHow = "Reach the Workroom in Pattern Stitch (Tailoring) with this cat." })
addItem({ id = "acc_ps_tape", slot = "acc", art = "ps_tape", name = "Tailor's Measuring Tape", rarity = 4, c1 = { 1, 1, 1 }, c2 = { 1, 1, 1 },
  icon = "INV_Misc_Rope_01", source = "patternstitch", psHow = "Reach the Atelier in Pattern Stitch (Tailoring) with this cat." })
addItem({ id = "head_ps_cap", slot = "head", art = "ps_pincushion", name = "Royal Pincushion Cap", rarity = 4, c1 = { 1, 1, 1 }, c2 = { 1, 1, 1 },
  icon = "INV_Helmet_31", source = "patternstitch", psHow = "Reach the Royal Workroom in Pattern Stitch (Tailoring) with this cat." })
TCF.ITEM_SOURCE_LINES = TCF.ITEM_SOURCE_LINES or {}
TCF.ITEM_SOURCE_LINES.patternstitch = function(self, it) return { it.psHow or "Earned in Pattern Stitch (Tailoring)." } end

-- Bobbin: a white companion cat (display 143523, the white druid cat), earned at 250 Thimbles (a cat model in WoW: Forever's own data)
PS.BOBBIN = "bobbin"
if TCF.COMPANIONS and TCF.COMPANION_BY_KEY and not TCF.COMPANION_BY_KEY.bobbin then
  local c = { key = "bobbin", name = "Bobbin", display = 143523, price = 0, rarity = 5, index = #TCF.COMPANIONS + 1,
    desc = "A white cat who chases loose thread around the Royal Workroom.",
    earnText = "Earned at 250 Thimbles in Pattern Stitch (Tailoring).", earnInfo = "|cffffd100250 Thimbles|r", earnBtn = "Pattern Stitch", thimbles = 250 }
  TCF.COMPANIONS[#TCF.COMPANIONS + 1] = c
  TCF.COMPANION_BY_KEY[c.key] = c
end
function PS.GiveBobbin(self)
  if not (self.CompanionState and TCF.COMPANION_BY_KEY and TCF.COMPANION_BY_KEY.bobbin) then return false end
  local s = self:CompanionState()
  if s.owned.bobbin then return false end
  s.owned.bobbin = time and time() or true
  if self.Print then self:Print("New companion: |cffffd100Bobbin|r, a white cat from the Royal Workroom. Every one of your cats can choose it.", true) end
  if self.CompanionNotify then pcall(self.CompanionNotify, self) end
  return true
end

---------------------------------------------------------------- Trade Quests
if TCF.QUEST_COUNTERS then
  TCF.QUEST_COUNTERS.seamsSewn = function(db) return tonumber(db.stats and db.stats.seamsSewn) or 0 end
end
if TCF.QUEST_COUNTER_OPEN then
  -- offered when one of the account's cats is a cloth cat (a Mage, Priest or Warlock)
  TCF.QUEST_COUNTER_OPEN.seamsSewn = function(self)
    if not (self.db and TCF.TradeClasses and self.WithTradeClass) then return false end
    for _, cl in ipairs(TCF.TradeClasses(self)) do
      local ok, yes = pcall(self.WithTradeClass, self, cl, function(me) return me:PSOpen() end)
      if ok and yes then return true end
    end
    return false
  end
end
if TCF.QUEST_TEMPLATES and TCF.QUEST_TEMPLATES.daily then
  local have = false
  for _, t in ipairs(TCF.QUEST_TEMPLATES.daily) do if t[3] == "seamsSewn" then have = true end end
  if not have then
    table.insert(TCF.QUEST_TEMPLATES.daily, { "Seamstress's Errand", "Sew %s Pattern Stitch seam(s).", "seamsSewn", { 3, 6 }, { 25, 45 }, "Trade_Tailoring" })
  end
end


-- New day (test tools): the Spool Winder may wind again. Registered from UI_PatternStitch.lua
-- (TestTools.lua loads after this file).
function PS.TestDayReset(self)
  for _, cl in ipairs(TCF.TradeClasses and self.db and TCF.TradeClasses(self) or {}) do
    pcall(self.WithTradeClass, self, cl, function(me)
      local s = me:ProfState()
      if type(s.ps) == "table" then s.ps.windDay = nil end
    end)
  end
end

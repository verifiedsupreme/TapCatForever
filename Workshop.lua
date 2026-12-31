-- TapCatForever: Workshop (1.7.0). Reasons to work your gathering spots by hand, and helpers with a
-- name. For the three main professions (mining, skinning, cloth):
--   * Rare finds: a click by hand (never a helper) can find a rare material, better ones at later
--     spots: Black Diamond / Star Ruby / Blood of the Mountain, Warbear Leather / Black Dragonscale /
--     Pristine Hide of the Beast, Essence of Undeath / Demonic Rune / Righteous Orb. They go into the
--     long-chase profession sets (ProfSets.lua) and the guild's work orders (ProfDepth.lua).
--   * Glints: while the spots page is open, a spot sometimes sparkles for a moment. A click by hand
--     on it in time pays 5 times as much and adds to a combo; the combo makes rare finds likelier
--     and (1.9.2) clicks by hand a bit faster. Missing a glint ends the combo.
--   * Spot events, every few minutes while the page is open: a stash to grab (click the spot fast),
--     a rich spot (clicks by hand there pay 3 times as much for 30 seconds) or a patrol to hide from
--     (no clicks for a few seconds: helpers work twice as fast for a minute).
--   * Named helpers: every foreman, trapper or scavenger has a name and a trait, and brings more
--     goods (ore, leather, cloth) as it works, up to level 20. Gold stays the same, so the pace of
--     the later professions doesn't change.
-- Glints and events only happen for the cat you play, on its own family, while you look at the page.
local ADDON, TCF = ...
local floor, min, max, random = math.floor, math.min, math.max, math.random

---------------------------------------------------------------- rare finds
-- spot = the first spot (1-9) that can give it; w = weight among the finds a spot can give
TCF.RARE_FINDS = {
  mining = {
    { key = "blackdiamond",  name = "Black Diamond",              icon = "INV_Misc_Gem_06",          spot = 2, w = 60 },
    { key = "starruby",      name = "Star Ruby",                  icon = "INV_Misc_Gem_Ruby_02",     spot = 4, w = 30 },
    { key = "bloodmountain", name = "Blood of the Mountain",      icon = "INV_Misc_Gem_Bloodstone_01", spot = 7, w = 10 },
  },
  skinning = {
    { key = "warbear",       name = "Warbear Leather",            icon = "INV_Misc_LeatherScrap_06", spot = 2, w = 60 },
    { key = "blackscale",    name = "Black Dragonscale",          icon = "INV_Misc_MonsterScales_10", spot = 4, w = 30 },
    { key = "pristinehide",  name = "Pristine Hide of the Beast", icon = "INV_Misc_Pelt_Bear_Ruin_02", spot = 7, w = 10 },
  },
  cloth = {
    { key = "essundeath",    name = "Essence of Undeath",         icon = "INV_Misc_Dust_02",         spot = 2, w = 60 },
    { key = "demonicrune",   name = "Demonic Rune",               icon = "INV_Misc_Rune_04",         spot = 4, w = 30 },
    { key = "righteousorb",  name = "Righteous Orb",              icon = "INV_Misc_Gem_Pearl_04",    spot = 7, w = 10 },
  },
}
TCF.RARE_FIND_CHANCE = 1 / 250     -- per click by hand on a spot that can give one
TCF.RARE_FIND_BY_KEY = {}
for fam, list in pairs(TCF.RARE_FINDS) do
  for _, r in ipairs(list) do
    r.fam = fam
    TCF.RARE_FIND_BY_KEY[r.key] = r
    TCF.AddMat(r.key, r.name, r.icon, 0, fam)
  end
end
-- the finds spot i of a family can give
function TCF.RareFindsAt(fam, i)
  local out = {}
  for _, r in ipairs(TCF.RARE_FINDS[fam] or {}) do if i >= r.spot then out[#out + 1] = r end end
  return out
end

local function S(self) return self:ProfState() end
local function W(self)
  local s = S(self)
  if type(s.ws) ~= "table" then s.ws = { combo = 0, best = 0, found = 0 } end
  return s.ws, s
end
TCF.WorkshopState = W
local function now() return GetTime and GetTime() or 0 end
local function perk(self, key) return self.RenownPerk and self:RenownPerk(key) or 0 end
-- playing this family on the cat you play (not a catch-up of another cat)
local function live(self, f)
  return self.db and not self.tradeQuiet and not (self.tradeClass and self.tradeClass ~= self.db.class) and f == self:MainProf()
end

-- (1.9.3) the glint combo's multiplier for rare finds: 1 + 25% a point, at most 3 times (8 points)
TCF.GLINT_COMBO_STEP, TCF.GLINT_COMBO_MAX = 0.25, 3
function TCF.GlintComboMult(combo) return min(TCF.GLINT_COMBO_MAX, 1 + TCF.GLINT_COMBO_STEP * max(0, combo or 0)) end
-- (1.9.3) what each click by hand gathers (gold and goods, TCF:WorkshopClick) has its own step and cap, so the
-- developer can tune it apart from rare finds: these two numbers are the whole change (every text reads them)
TCF.GLINT_GATHER_STEP, TCF.GLINT_GATHER_MAX = 0.05, 1.4
function TCF.GlintGatherComboMult(combo) return min(TCF.GLINT_GATHER_MAX, 1 + TCF.GLINT_GATHER_STEP * max(0, combo or 0)) end
-- the combo at which the gathering multiplier reaches its cap (8 at 0.25 and 3, and at 0.05 and 1.4)
function TCF.GlintGatherCapCombo()
  local step = TCF.GLINT_GATHER_STEP
  if step <= 0 then return 0 end
  return math.ceil((TCF.GLINT_GATHER_MAX - 1) / step - 1e-6)
end
function TCF:GlintGatherMult(f)
  if f and f ~= self:MainProf() then return 1 end
  return TCF.GlintGatherComboMult(W(self).combo)
end
-- the chance a click by hand on spot i finds something rare (combo and Keen Eye count)
function TCF:RareFindChance(f, i)
  if #TCF.RareFindsAt(f, i) == 0 then return 0 end
  local ws = W(self)
  local combo = TCF.GlintComboMult(ws.combo)
  return TCF.RARE_FIND_CHANCE * combo * (1 + 0.2 * perk(self, "keeneye"))
end

local function rollFind(self, f, i, force)
  local list = TCF.RareFindsAt(f, i)
  if #list == 0 then return nil end
  if not force and random() >= self:RareFindChance(f, i) then return nil end
  local total = 0
  for _, r in ipairs(list) do total = total + r.w end
  local x = random() * total
  for _, r in ipairs(list) do
    x = x - r.w
    if x <= 0 then return r end
  end
  return list[#list]
end

local function giveFind(self, r)
  local ws, s = W(self)
  s.mats[r.key] = (s.mats[r.key] or 0) + 1
  ws.found = (ws.found or 0) + 1
  self.lastRareFind = { key = r.key, at = now() }
  self:Print(string.format("Rare find: |cffa335ee%s|r. It goes into your profession's best recipes and work orders.", r.name), true)
  self:PlaySound("rare")
end

---------------------------------------------------------------- glints and spot events
TCF.GLINT_TIME, TCF.GLINT_GAP = 2.5, { 10, 25 }     -- seconds a glint lasts; seconds between glints
TCF.GLINT_MULT, TCF.RICH_MULT = 5, 3
TCF.EVENT_GAP = { 120, 240 }                          -- seconds between spot events
TCF.STASH_CLICKS, TCF.STASH_TIME, TCF.RICH_TIME, TCF.HIDE_TIME, TCF.HIDE_BUFF = 10, 8, 30, 6, 60

local glint, event, nextGlint, nextEvent, buffUntil = nil, nil, nil, nil, {}
TCF.WorkshopTest = { reset = function() glint, event, nextGlint, nextEvent, buffUntil = nil, nil, nil, nil, {} end,
  setGlint = function(g) glint = g end, setEvent = function(e) event = e end }

-- the event texts, by family: stash, rich, patrol
local EVENT_TEXT = {
  mining = { stash = "A kobold is guarding a stash of ore at %s. Click it %d times in %d seconds to chase it off.",
             rich = "A rich vein opened up at %s: clicks by hand there pay 3 times as much for %d seconds.",
             patrol = "A Dark Iron patrol is coming. Don't click anything for %d seconds and your %s work twice as fast for a minute." },
  skinning = { stash = "A poacher dropped a bundle of hides at %s. Click it %d times in %d seconds before he comes back.",
               rich = "A rare beast was spotted at %s: clicks by hand there pay 3 times as much for %d seconds.",
               patrol = "A pack of hungry wolves is coming. Don't click anything for %d seconds and your %s work twice as fast for a minute." },
  cloth = { stash = "A Defias thief is sitting on a chest of stolen cloth at %s. Click it %d times in %d seconds to shoo him away.",
            rich = "A merchant's wagon tipped over at %s: clicks by hand there pay 3 times as much for %d seconds.",
            patrol = "A town guard patrol is coming. Don't click anything for %d seconds and your %s work twice as fast for a minute." },
}
TCF.WORKSHOP_EVENT_TEXT = EVENT_TEXT

-- the open spots of the family you play, from the ones shown (visible: list of spot numbers)
local function openSpots(self, f, visible)
  local s = S(self)
  local out = {}
  for _, i in ipairs(visible or {}) do
    local st = s.ops[f] and s.ops[f][i]
    if st and (i == 1 or st.n > 0) and st.n > 0 then out[#out + 1] = i end
  end
  return out
end

-- called by the spots page while it is shown (visible: the spot numbers on screen)
function TCF:WorkshopTick(visible, t)
  local f = self:MainProf()
  if not live(self, f) then return end
  t = t or now()
  local ws = W(self)
  -- (1.7.4) a glint or stash on a spot you can't see (you turned the page) ends quietly
  local onScreen = {}
  for _, i in ipairs(visible or {}) do onScreen[i] = true end
  if glint and not onScreen[glint.i] then glint = nil end
  if event and event.kind == "stash" and not onScreen[event.i] then
    event = nil
    nextEvent = t + TCF.EVENT_GAP[1] + random() * (TCF.EVENT_GAP[2] - TCF.EVENT_GAP[1])
  end
  -- glints
  if glint and t >= glint.ends then
    if (ws.combo or 0) > 0 then self:Print(string.format("Your combo ended at %d.", ws.combo)) end
    ws.combo, glint = 0, nil
  end
  if not glint then
    nextGlint = nextGlint or (t + TCF.GLINT_GAP[1])
    if t >= nextGlint then
      local spots = openSpots(self, f, visible)
      if #spots > 0 then glint = { fam = f, i = spots[random(#spots)], ends = t + TCF.GLINT_TIME } end
      local gap = TCF.GLINT_GAP[1] + random() * (TCF.GLINT_GAP[2] - TCF.GLINT_GAP[1])
      nextGlint = t + gap / (1 + 0.25 * perk(self, "glints"))
    end
  end
  -- events
  if event and t >= event.ends then
    if event.kind == "stash" then self:Print("The stash got away this time.")
    elseif event.kind == "patrol" then
      local fam = TCF.FAMILIES[f]
      buffUntil[f .. ":" .. (self.db.class or "")] = t + TCF.HIDE_BUFF   -- (1.7.13) the cat you played, not every cat of the family
      self:Print(string.format("You stayed hidden. Your %s work twice as fast for a minute.", fam.hirePlural:lower()), true)
      self:PlaySound("click")
    end
    event = nil
    nextEvent = t + TCF.EVENT_GAP[1] + random() * (TCF.EVENT_GAP[2] - TCF.EVENT_GAP[1])
  end
  if not event then
    nextEvent = nextEvent or (t + TCF.EVENT_GAP[1])
    if t >= nextEvent then
      local spots = openSpots(self, f, visible)
      if #spots > 0 then
        local kinds = { "stash", "rich", "patrol" }
        local kind = kinds[random(3)]
        local i = spots[random(#spots)]
        local fam = TCF.FAMILIES[f]
        local spot = fam.ops[i][1]
        local txt
        if kind == "stash" then
          event = { kind = kind, fam = f, i = i, ends = t + TCF.STASH_TIME, clicks = 0 }
          txt = EVENT_TEXT[f].stash:format(spot, TCF.STASH_CLICKS, TCF.STASH_TIME)
        elseif kind == "rich" then
          event = { kind = kind, fam = f, i = i, ends = t + TCF.RICH_TIME }
          txt = EVENT_TEXT[f].rich:format(spot, TCF.RICH_TIME)
        else
          event = { kind = kind, fam = f, ends = t + TCF.HIDE_TIME }
          txt = EVENT_TEXT[f].patrol:format(TCF.HIDE_TIME, fam.hirePlural:lower())
        end
        event.text = txt
        self:Print(txt, true)
        self:PlaySound("click")
      else
        nextEvent = t + 30
      end
    end
  end
end

function TCF:WorkshopGlint() return glint end
function TCF:WorkshopEvent() return event end
function TCF:WorkshopCombo() return (W(self).combo or 0) end

-- any click on a spot row (before the cooldown check): stash clicks count here, and a patrol sees you
function TCF:WorkshopRowClick(f, i, t)
  if not live(self, f) or not event then return end
  t = t or now()
  if event.kind == "stash" and event.i == i and t < event.ends then
    event.clicks = event.clicks + 1
    if event.clicks >= TCF.STASH_CLICKS then
      -- the stash: two minutes of this family's spots' income, and a good chance of a rare find
      local inc = self.GatherIncome and self:GatherIncome(f) or 0
      local gold = self:EarnGold(max(inc * 120, self:ToolGold(f, i) * 20))
      local s = S(self)
      local op = TCF.FAMILIES[f].ops[i]
      local mats = 5 + floor(self:OpMatsPerCycle(f, i) * 10)
      s.mats[op[2]] = (s.mats[op[2]] or 0) + mats
      self:Print(string.format("You grabbed the stash: %s and %d %s.", TCF.GoldStr(gold), mats, op[3]), true)
      if random() < 0.5 then local r = rollFind(self, f, i, true); if r then giveFind(self, r) end end
      self:PlaySound("loot")
      event = nil
      nextEvent = t + TCF.EVENT_GAP[1] + random() * (TCF.EVENT_GAP[2] - TCF.EVENT_GAP[1])
    end
  elseif event.kind == "patrol" and t < event.ends then
    self:Print("The patrol spotted you. Maybe next time.")
    event = nil
    nextEvent = t + TCF.EVENT_GAP[1] + random() * (TCF.EVENT_GAP[2] - TCF.EVENT_GAP[1])
  end
end

-- a successful click by hand (Professions.lua TCF:GatherClick): glint, rich spot, Sharp Tools perk,
-- and the rare find roll. Adds the extra itself; returns the extra gold and material for the line.
-- gold: the click's gold BEFORE Renown (1.7.13; EarnGold below adds Renown once)
function TCF:WorkshopClick(f, i, gold, got)
  if not live(self, f) then return 0, 0 end
  local t = now()
  local ws, s = W(self)
  local mult = 1 + 0.25 * perk(self, "sharptools")
  if glint and glint.fam == f and glint.i == i and t < glint.ends then
    mult = mult * TCF.GLINT_MULT
    ws.combo = (ws.combo or 0) + 1
    ws.best = max(ws.best or 0, ws.combo)
    self.db.stats.glints = (self.db.stats.glints or 0) + 1   -- (1.7.17) for the Glint Hunter quest
    glint = nil
    self.lastGlintHit = t
    self:PlaySound("loot")
  end
  if event and event.kind == "rich" and event.i == i and t < event.ends then mult = mult * TCF.RICH_MULT end
  -- (1.9.3) the glint combo multiplies what every click by hand gathers too (the glint just hit counts)
  mult = mult * TCF.GlintGatherComboMult(ws.combo)
  local g2, m2 = 0, 0
  if mult > 1 then
    g2 = self:EarnGold(gold * (mult - 1))
    m2 = floor(got * (mult - 1) + random())
    local op = TCF.FAMILIES[f].ops[i]
    if m2 > 0 then s.mats[op[2]] = (s.mats[op[2]] or 0) + m2 end
  end
  local r = rollFind(self, f, i)
  if r then giveFind(self, r) end
  return g2, m2
end

---------------------------------------------------------------- named helpers
local NAMES = {
  mining = { "Gorm", "Brannik", "Dagna", "Thurg", "Kragg", "Bolli", "Hilda", "Durgan", "Muradin Jr.", "Grimble", "Tova", "Rokk" },
  skinning = { "Tavi", "Ryn", "Kesh", "Mara", "Grath", "Oona", "Sable", "Wren", "Tarok", "Fen", "Lysa", "Bruk" },
  cloth = { "Pip", "Wendle", "Marla", "Fizzik", "Odo", "Nessa", "Quill", "Bertie", "Lark", "Tilly", "Corwin", "Mabel" },
}
-- trait: name, text, and what it does (goods: more ore, leather or cloth; learning: levels faster)
TCF.HELPER_TRAITS = {
  { key = "strong", name = "Strong",      text = "brings 8% more goods" },
  { key = "lucky",  name = "Lucky",       text = "brings 10% more goods" },
  { key = "eager",  name = "Eager",       text = "learns twice as fast" },
  { key = "steady", name = "Steady",      text = "brings 5% more goods and learns a bit faster" },
}
local TRAIT_BY_KEY = {}
for _, tr in ipairs(TCF.HELPER_TRAITS) do TRAIT_BY_KEY[tr.key] = tr end
TCF.HELPER_MAX_LEVEL = 20
-- cycles worked to reach a level: level L needs 25 * L^2 cycles (a few hours at the first spots)
local function levelOf(xp) return min(TCF.HELPER_MAX_LEVEL, 1 + floor(math.sqrt((xp or 0) / 25))) end

-- give a spot's helper a name and a trait (once)
function TCF:HelperHired(f, i)
  local st = S(self).ops[f] and S(self).ops[f][i]
  if not st or not st.mgr then return end
  if not st.hname then
    local list = NAMES[f] or NAMES.cloth
    st.hname = list[random(#list)]
    st.htrait = TCF.HELPER_TRAITS[random(#TCF.HELPER_TRAITS)].key
    st.hxp = st.hxp or 0
  end
end
-- name, level, trait of a spot's helper (nil without one)
function TCF:HelperInfo(f, i)
  local st = S(self).ops[f] and S(self).ops[f][i]
  if not st or not st.mgr then return nil end
  if not st.hname then self:HelperHired(f, i) end
  return { name = st.hname, level = levelOf(st.hxp), trait = TRAIT_BY_KEY[st.htrait] or TCF.HELPER_TRAITS[1], xp = st.hxp or 0,
           next = 25 * levelOf(st.hxp) ^ 2 }
end
-- a helper worked some cycles (Professions.lua produce)
function TCF:HelperWorked(f, i, cycles)
  local st = S(self).ops[f] and S(self).ops[f][i]
  if not st or not st.mgr then return end
  if not st.hname then self:HelperHired(f, i) end
  local gain = cycles
  if st.htrait == "eager" then gain = gain * 2 elseif st.htrait == "steady" then gain = gain * 1.3 end
  local before = levelOf(st.hxp)
  st.hxp = (st.hxp or 0) + gain
  local after = levelOf(st.hxp)
  if after > before and not self.tradeQuiet and not (self.tradeClass and self.tradeClass ~= self.db.class) then
    self:Print(string.format("%s, your %s at %s, reached level %d.", st.hname, TCF.FAMILIES[f].hire:lower(), TCF.FAMILIES[f].ops[i][1], after))
  end
end
-- goods multiplier of a spot's helper: 2% a level, its trait, and the Busy Hands perk
function TCF:HelperGoodsMult(f, i)
  local st = S(self).ops[f] and S(self).ops[f][i]
  if not (st and st.mgr) then return 1 end
  local m = 1 + 0.02 * (levelOf(st.hxp) - 1)
  if st.htrait == "lucky" then m = m * 1.1 elseif st.htrait == "strong" then m = m * 1.08 elseif st.htrait == "steady" then m = m * 1.05 end
  return m * (1 + 0.1 * perk(self, "helpers"))
end

-- (1.9.2) each glint combo point also makes clicks by hand a bit faster, the way Hand speed did: the
-- click cooldown is divided by 1 + 3% a point, up to 8 points (24% more clicks a second), the same
-- point where rare finds stop getting likelier. It ends with the combo. Only the click by hand of the
-- family you play changes: helpers, offline work, spot cycles and Renown never see it.
-- (notes/1.9.2/hotfix.md: casual players click about 5% more, steady clickers 12 to 20%)
TCF.GLINT_SPEED, TCF.GLINT_SPEED_POINTS = 0.03, 8
-- the combo's points that count for speed, and how many times as fast clicks by hand are (1 to 1.24)
function TCF:GlintSpeedPoints(f)
  if f and not live(self, f) then return 0 end
  return min(TCF.GLINT_SPEED_POINTS, max(0, W(self).combo or 0))
end
function TCF:GlintSpeedMult(f) return 1 + TCF.GLINT_SPEED * self:GlintSpeedPoints(f) end
-- the percent shown in the text: 3% a point, 24% at most
function TCF:GlintSpeedPct(f) return floor(TCF.GLINT_SPEED * 100 * self:GlintSpeedPoints(f) + 0.5) end

-- speed of a spot: twice as fast for a minute after hiding from a patrol
local function buffKey(self, f) return f .. ":" .. ((self.tradeClass or (self.db and self.db.class)) or "") end
function TCF:WorkshopSpeedMult(f, i)
  local b = buffUntil[buffKey(self, f)]
  if b and now() < b then return 2 end
  return 1
end
function TCF:WorkshopBuffLeft(f)
  local b = buffUntil[buffKey(self, f)]
  return b and max(0, b - now()) or 0
end

-- (1.7.1) where each profession's rare drops come from, for its Help guide and the guild view
local function oneIn(p) return p > 0 and ("1 in " .. TCF.Commas(math.floor(1 / p + 0.5))) or "never" end
function TCF:RareDropText(prof)
  local lines = {}
  local fam = TCF.FAMILIES and TCF.FAMILIES[prof]
  if fam and TCF.RARE_FINDS[prof] then
    lines[#lines + 1] = string.format("by hand only, %s clicks from the second spot on (glint combos up to 3 times that).", oneIn(TCF.RARE_FIND_CHANCE))
    for _, r in ipairs(TCF.RARE_FINDS[prof]) do
      local op = fam.ops[r.spot]
      local share = r.w >= 50 and "common" or r.w >= 20 and "less common" or "very rare"
      lines[#lines + 1] = string.format("|cffa335ee%s|r (%s): %s and later spots", r.name, share, op and op[1] or ("spot " .. r.spot))
    end
  elseif prof == "herbalism" and TCF.RARE_HERBS then
    lines[#lines + 1] = "with some harvests (Moonwell doubles the chance)."
    for _, r in ipairs(TCF.RARE_HERBS) do
      local lo, hi
      for _, sd in ipairs(TCF.SEEDS or {}) do
        if sd.rare and sd.rare[1] == r.key then lo = math.min(lo or 1, sd.rare[2]); hi = math.max(hi or 0, sd.rare[2]) end
      end
      local odds = lo and (lo == hi and string.format("%g%%", lo * 100) or string.format("%g to %g%%", lo * 100, hi * 100)) or "?"
      lines[#lines + 1] = string.format("|cffa335ee%s|r: %s (%s)", r.name, TCF.RareSources(r.key), odds)
    end
  elseif prof == "fishing" and TCF.FISH_ODDS then
    local o = TCF.FISH_ODDS
    lines[#lines + 1] = "any spot. A Perfect reel and fishing dishes make them likelier; auto fishing and Pip find some too, far more rarely."
    lines[#lines + 1] = string.format("|cffa335eeMr. Pinchy|r: about %s casts by hand (auto %s)", oneIn(o.pinchy), oneIn(o.buddyPinchy))
    lines[#lines + 1] = string.format("|cffa335eeMessages in a Bottle|r: about %s casts by hand (auto %s)", oneIn(o.treasure), oneIn(o.buddyTreasure))
    if o.find then
      lines[#lines + 1] = string.format("|cffa335eeAngler's Finds|r (by hand only): about %s casts. Deviate Fish anywhere, Winter Squid from Feralas, Old Ironjaw from Stranglethorn Vale, Old Crafty in Azshara.", oneIn(o.find))
    end
  else
    return nil
  end
  return table.concat(lines, "\n")
end

---------------------------------------------------------------- test boosts (1.9.2)
-- a full glint combo (the speed's cap) to see clicks by hand at their fastest, a glint to click now,
-- and the combo ended, as if a glint was missed
if TCF.RegisterTestBoost then
  TCF.RegisterTestBoost("Professions", "glintcombo", "Glint combo 8", function(self)
    local ws = W(self)
    ws.combo = TCF.GLINT_SPEED_POINTS
    ws.best = max(ws.best or 0, ws.combo)
  end)
  TCF.RegisterTestBoost("Professions", "glintnow", "A glint on the first spot", function(self)
    local f = self:MainProf()
    if not f then return false end
    glint = { fam = f, i = 1, ends = now() + TCF.GLINT_TIME * 4 }
  end)
  TCF.RegisterTestBoost("Professions", "glintend", "End the glint combo", function(self)
    W(self).combo = 0
    glint = nil
  end)
end

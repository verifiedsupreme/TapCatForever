-- TapCatForever: Deepdelve's Upgrades tab on the Hub (1.8.0, milestone M4, design 5.2, 5.3 and 5.9).
-- A grid of cards, one an upgrade (icon, name, level, what it does now and next, cost, Buy), plus the
-- Mine Lift card for the next lift stop. Locked cards show their gate. "Buy best" buys the cheapest
-- upgrade you can afford again and again until the Glimmer runs out, like Craft All. Glimmer shows at
-- the top right. An upgrade of a later milestone (later = "M8") is not shown until it comes. Deepdelve.lua
-- decides costs, gates and buys; this file only shows them.
--   full window: 3 columns of 284 x 64 cards (all 18 under the tab row); compact: 2 columns as wide as the Hub's column
local ADDON, TCF = ...
local floor, min, max, sin = math.floor, math.min, math.max, math.sin

TCF.UI = TCF.UI or {}
local UD = TCF.UI.DD or {}
TCF.UI.DD = UD

local function fmt(n) return TCF.Commas(floor((n or 0) + 0.5)) end
local function setText(fs, t) if fs.cache ~= t then fs.cache = t; fs:SetText(t) end end

UD.UP_CARD_W, UD.UP_CARD_H, UD.UP_GAP, UD.UP_TOP = 284, 64, 4, 36

-- the card art: a cartoon HUD icon (hud) or a real Classic icon (icon)
UD.UP_ICON = {
  pick = { icon = "INV_Pick_02" }, paws = { hud = "paw" }, oil = { hud = "clock" }, wick = { hud = "lantern" },
  pouch = { hud = "pouch" }, cart = { hud = "cart" }, ladder = { hud = "ladder" }, powder = { icon = "INV_Misc_Bomb_08" },
  sense = { icon = "INV_Misc_Gem_Variety_02" }, fur = { icon = "INV_Misc_Pelt_Bear_03" }, luck = { hud = "star" },
  ear = { icon = "INV_Misc_Gem_Crystal_01" }, brawl = { icon = "INV_Gauntlets_04" }, gauge = { icon = "INV_Misc_Gear_01" },
  ward = { icon = "Spell_Fire_FireArmor" }, drill = { icon = "INV_Gizmo_02" }, track = { icon = "INV_Misc_Gear_08" },
  lift = { hud = "lift" },
}
-- what each upgrade does, for its tooltip
UD.UP_TIP = {
  pick = "A better pickaxe breaks rock in fewer hits. Deeper rock is harder, so the pick is what lets you dig further down.",
  paws = "Your cat swings its pickaxe faster.",
  oil = "More lantern oil: a longer dive.",
  wick = "A brighter wick: your light reaches further, so you see ore and hazards sooner.",
  pouch = "A bigger ore pouch holds more ore before you have to head up.",
  cart = "A mine cart that takes a full pouch up to the surface and comes back down, so your cat can keep digging.",
  ladder = "More ladders a dive, to climb back up out of the holes you dig.",
  powder = "Blasting Powder charges to set with a click near your cat. They break the rock around them, and the ore drops as loot. Dense Blasting Powder blasts further.",
  sense = "Ore Sense: every few seconds, ore past your light shows as a blip. Gems and geodes from level 3, rare nodes and relics from level 6.",
  fur = "Thick Fur: one more stamina paw a level, and from level 2 your cat can fall further without getting hurt.",
  luck = "Lucky Paw: more Glimmer from every dive.",
  ear = "Geologist's Ear: in Geode Seams the glow under your cursor picks up a hidden seam 15% further away a level (a strike still has to land on it), the crystals glow 1 second longer a level, and level 3 adds a 4th Stress pip.",
  brawl = "Brawler's Paws: your bonks hit creatures harder, so they go down in fewer bonks.",
  gauge = "Gnomish Depth Gauge: loose rock and hazard tells show a cell or more past your light.",
  ward = "Fire Ward Charm: level 1 keeps the heat of the Magma Halls off your cat, level 3 the Molten Core's. Each level also gives touching lava a 15% chance to cost no paw, 75% at most.",
  drill = "A Venture Co. Drill Rig digs while you are away, at a small share of your best diving: Glimmer and the ore of your deepest lift stop, into the drill cart on the Drills tab.",
  track = "Mine Cart Track: the drills dig a little more, and bring up more ore each level.",
}

-- what an upgrade does at level L
function UD.UpgradeEffect(key, L)
  local DD = TCF.DD
  local N = DD.N
  L = L or 0
  if key == "pick" then return string.format("pick power %.2f", DD.Power(L, 1))
  elseif key == "paws" then return string.format("a swing every %.2f s", DD.Swing(L))
  elseif key == "oil" then return string.format("%d s of oil", N.OIL + N.OIL_STEP * L)
  elseif key == "wick" then return string.format("light of %.1f cells", N.LIGHT + N.LIGHT_STEP * L)
  elseif key == "pouch" then return string.format("%d ore", N.POUCH + N.POUCH_STEP * L)
  elseif key == "cart" then return L == 0 and "no cart" or string.format("%d cart %s a dive", L, L == 1 and "trip" or "trips")
  elseif key == "ladder" then return string.format("%d ladders", N.LADDERS + L)
  elseif key == "powder" then
    if L == 0 then return "no charges" end
    return string.format("%d %s a dive%s", L, L == 1 and "charge" or "charges", L >= N.BOMB_BIG and ", bigger blasts" or "")
  elseif key == "sense" then
    if L == 0 then return "no Ore Sense" end
    -- Dive:Sense reaches 1 + L cells past the light, more for a Mining cat
    local R = 1 + L + (TCF.DeepdelveSenseBonus and TCF:DeepdelveSenseBonus() or 0)
    if L >= N.SENSE_RARE then return string.format("%d cells, rare nodes and relics", R) end
    if L >= N.SENSE_GEMS then return string.format("%d cells, gems and geodes", R) end
    return string.format("%d cells past the light", R)
  elseif key == "fur" then return string.format("%d paws%s", N.PAWS + L, L >= 2 and ", softer falls" or "")
  elseif key == "luck" then return string.format("Glimmer x%.2f", N.LUCK ^ L)
  elseif key == "ear" then
    if L == 0 then return "no Ear" end
    return string.format("+%d%% reach, crystals %d s%s", floor(N.GEO_EAR * 100 * L + 0.5), N.GEO_CRYSTAL + L, L >= N.GEO_EAR_PIP and ", 4 pips" or "")
  elseif key == "brawl" then return string.format("bonks x%.2f", N.BRAWL ^ L)
  elseif key == "gauge" then return L == 0 and "no gauge" or string.format("tells %d %s past the light", L, L == 1 and "cell" or "cells")
  elseif key == "ward" then
    if L == 0 then return "no ward" end
    return string.format("%s, lava %d%% safe", L >= 3 and "no Core heat" or "no Magma heat", floor(math.min(N.WARD_MAX, N.WARD_LAVA * L) * 100 + 0.5))
  elseif key == "drill" then return L == 0 and "no rig" or string.format("%.1f%% of your best rate", N.DRILL_SHARE * 100 * L)
  elseif key == "track" then return L == 0 and "no track" or string.format("+%.1f%% share, ore x%d", N.TRACK_SHARE * 100 * L, 1 + L)
  end
  return string.format("level %d", L)
end

-- the upgrades this milestone shows (later ones come with their milestones)
function UD.UpgradeList()
  local out = {}
  for _, u in ipairs(TCF.DD.UPGRADES) do if not u.later then out[#out + 1] = u end end
  return out
end

-- the gate of a locked upgrade: short for its card (one line), full for its tooltip
function UD.GateText(u, full)
  if u.gate == "geode" then return full and "Play your first geode to unlock this: geodes are round speckled stones in the rock, and breaking one starts Geode Seams." or "Find a geode to unlock this" end
  local b = TCF.DD.BIOMES[u.gate]
  if not b then return "" end
  if full then return string.format("Reach %s (%d yd) on this run to unlock this.", TCF.DD.BiomeInText(b), b.top) end
  return string.format("Reach %s this run", TCF.DD.BiomeInText(b))
end

-- the next lift stop to buy, or nil when every stop on sale is bought (the stops of held-back biomes,
-- past DD.LIFT_OPEN, come with their milestone)
function UD.NextLift()
  local DD = TCF.DD
  local st = TCF:DeepdelveState()
  for b = DD.LIFT_FIRST, DD.LIFT_OPEN do
    if not st.lifts[b] and DD.BIOMES[b] then return b end
  end
  return nil
end

-- the lift card's two lines for stop b (nil: every stop on sale is bought)
function UD.LiftLines(b, open)
  local bio = b and TCF.DD.BIOMES[b]
  if not bio then return "Every lift stop is yours.", "All the way down to the Molten Core." end
  return string.format("Next stop: %s", bio.name),
    open and string.format("%d yd down. Your dives can start there.", bio.top) or string.format("Reach %s this run", TCF.DD.BiomeInText(bio))
end

-- buys the cheapest upgrade you can afford, again and again (like Craft All); the number bought
function UD.BuyBest()
  local DD = TCF.DD
  local st = TCF:DeepdelveState()
  local n = 0
  for _ = 1, 500 do
    local best, cost
    for _, u in ipairs(UD.UpgradeList()) do
      local c = TCF:DeepdelveUpgradeCost(u.key)
      if c and c <= st.glim and TCF:DeepdelveUpgradeOpen(u.key) and (not cost or c < cost) then best, cost = u.key, c end
    end
    if not best or not TCF:DeepdelveBuy(best) then break end
    n = n + 1
    UD.GlowCard(best)
  end
  if n > 0 then TCF:PlaySound("buy"); if TCF.MarkDirty then TCF:MarkDirty() end end
  UD.RefreshUpgrades()
  return n
end

-- lift stops bought, and the number on sale
function UD.LiftCount()
  local DD = TCF.DD
  local st = TCF:DeepdelveState()
  local n = 0
  for b = DD.LIFT_FIRST, DD.LIFT_OPEN do if st.lifts[b] then n = n + 1 end end
  return n, max(0, DD.LIFT_OPEN - DD.LIFT_FIRST + 1)
end

function UD.BuyUpgrade(key)
  local ok
  if key == "lift" then
    local b = UD.NextLift()
    ok = b and TCF:DeepdelveBuyLift(b)
  else ok = TCF:DeepdelveBuy(key) end
  if ok then
    TCF:PlaySound("buy")
    UD.GlowCard(key)
    if TCF.MarkDirty then TCF:MarkDirty() end
  end
  UD.RefreshUpgrades()
  return ok and true or false
end

function UD.GlowCard(key)
  local v = UD.v
  local page = v and v.hubPages and v.hubPages.upgrades
  local card = page and page.cards and page.cardBy[key]
  if card then card.glowT = 0.8 end
end

---------------------------------------------------------------- the tab
local function cardIcon(card, spec)
  local U = TCF.UI
  if spec.hud then
    local t = UD.HudTex(card, spec.hud, 30); t:SetPoint("TOPLEFT", 8, -8)
    return t
  end
  local t = card:CreateTexture(nil, "ARTWORK"); t:SetSize(32, 32); t:SetPoint("TOPLEFT", 7, -7)
  t:SetTexture(TCF.Icon(spec.icon)); t:SetTexCoord(0.08, 0.92, 0.08, 0.92)
  return t
end

local function buildCard(page, key)
  local U = TCF.UI
  local W, H = UD.UP_CARD_W, UD.UP_CARD_H
  local card = CreateFrame("Frame", nil, page)
  card:SetSize(W, H)
  local bg = card:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.13, 0.09, 0.06, 0.92)
  local edge = card:CreateTexture(nil, "BORDER"); edge:SetPoint("TOPLEFT"); edge:SetPoint("TOPRIGHT"); edge:SetHeight(2)
  edge:SetColorTexture(0.42, 0.28, 0.16, 1)
  local glow = card:CreateTexture(nil, "OVERLAY"); glow:SetAllPoints(); glow:SetColorTexture(1, 0.8, 0.35, 0.35); glow:Hide()
  card.bg, card.glow, card.key = bg, glow, key
  card.icon = cardIcon(card, UD.UP_ICON[key] or { hud = "star" })
  card.name = U.Text(card, "GameFontNormal", "", "LEFT"); card.name:SetPoint("TOPLEFT", 46, -5); card.name:SetWidth(W - 110)
  if card.name.SetWordWrap then card.name:SetWordWrap(false) end
  card.lvl = U.Text(card, "GameFontHighlightSmall", "", "RIGHT"); card.lvl:SetPoint("TOPRIGHT", card, "TOPRIGHT", -8, -9)
  card.eff = U.Text(card, "GameFontHighlightSmall", "", "LEFT"); card.eff:SetPoint("TOPLEFT", 46, -21); card.eff:SetWidth(W - 54)
  if card.eff.SetWordWrap then card.eff:SetWordWrap(false) end
  card.next = U.Text(card, "GameFontDisableSmall", "", "LEFT"); card.next:SetPoint("TOPLEFT", 46, -33); card.next:SetWidth(W - 54)
  if card.next.SetWordWrap then card.next:SetWordWrap(false) end
  local gl = UD.HudTex(card, "glimmer", 16); gl:SetPoint("BOTTOMLEFT", 46, 4)
  card.gl = gl
  card.cost = U.Text(card, "GameFontNormalSmall", "", "LEFT"); card.cost:SetPoint("LEFT", gl, "RIGHT", 3, 0); card.cost:SetWidth(W - 140)
  card.buy = U.Button(card, "Buy", 64, 20, function() UD.BuyUpgrade(key) end)
  card.buy:SetPoint("BOTTOMRIGHT", card, "BOTTOMRIGHT", -6, 4)
  card:EnableMouse(true)
  U.Tip(card, function(tt) UD.UpgradeTip(tt, key) end)
  U.Tip(card.buy, function(tt) UD.UpgradeTip(tt, key) end)
  return card
end

local function buildUpgrades(v, page)
  local U = TCF.UI
  page.title = U.Text(page, "GameFontNormalLarge", "Upgrades", "LEFT"); page.title:SetPoint("TOPLEFT", page, "TOPLEFT", 4, -6)
  page.title:SetTextColor(1, 0.86, 0.45)
  page.sub = U.Text(page, "GameFontDisableSmall", "Glimmer buys your cat's mining kit. Every upgrade stays until Deep Strata.", "LEFT")
  page.sub:SetPoint("TOPLEFT", page, "TOPLEFT", 120, -10); page.sub:SetWidth(380)
  if page.sub.SetWordWrap then page.sub:SetWordWrap(false) end
  page.best = U.Button(page, "Buy best", 96, 22, function() UD.BuyBest() end)
  U.Tip(page.best, function(tt)
    tt:AddLine("Buy best", 1, 0.82, 0)
    tt:AddLine("Buys the cheapest upgrade you can afford, again and again, until your Glimmer runs out. The Mine Lift is left for you to choose.", 1, 1, 1, true)
  end)
  page.glIcon = UD.HudTex(page, "glimmer", 22)
  page.glim = U.Text(page, "GameFontNormalLarge", "", "RIGHT"); page.glim:SetTextColor(1, 0.85, 0.3)
  local gHover = CreateFrame("Frame", nil, page); gHover:SetSize(160, 26); gHover:EnableMouse(true)
  page.glHover = gHover
  U.Tip(gHover, function(tt)
    tt:AddLine("Glimmer", 1, 0.82, 0)
    tt:AddLine("Deepdelve's own currency, from ore, gems and depth. It stays in Deepdelve and is never sold or spent anywhere else.", 1, 1, 1, true)
  end)
  page.cards, page.cardBy = {}, {}
  for _, u in ipairs(UD.UpgradeList()) do
    local c = buildCard(page, u.key)
    page.cards[#page.cards + 1] = c
    page.cardBy[u.key] = c
  end
  local lift = buildCard(page, "lift")
  page.cards[#page.cards + 1] = lift
  page.cardBy.lift = lift
end

-- the Glimmer total grows to the left from the top right corner: its icon, the hover over both and
-- Buy best move with it, so a total in the millions never runs over them
UD.GLIM_CHAR_W = 9                           -- GameFontNormalLarge, a digit or comma, when the width is unknown
function UD.GlimmerWidth(page)
  local text = page.glim.cache or ""
  local tw = page.glim.GetStringWidth and page.glim:GetStringWidth()
  if type(tw) ~= "number" or tw <= 0 then tw = #text * UD.GLIM_CHAR_W end
  return max(UD.GLIM_CHAR_W, tw)
end
function UD.PlaceGlimmer(page)
  local width = page.upW
  if not width then return end
  local tw = floor(UD.GlimmerWidth(page) + 0.5)
  if page.glimW == tw then return end
  page.glimW = tw
  local right = width - 6 - tw - 4                -- the icon's right edge
  page.glIcon:ClearAllPoints(); page.glIcon:SetPoint("TOPRIGHT", page, "TOPLEFT", right, -6)
  page.glHover:ClearAllPoints(); page.glHover:SetPoint("TOPRIGHT", page, "TOPLEFT", width - 2, -4)
  page.glHover:SetWidth(width - 2 - (right - 26))
  page.best:ClearAllPoints(); page.best:SetPoint("TOPRIGHT", page, "TOPLEFT", right - 22 - 10, -6)
end

function UD.RefreshUpgrades()
  local v = UD.v
  local page = v and v.hubPages and v.hubPages.upgrades
  if not (page and page.cards) then return end
  local DD = TCF.DD
  local st = TCF:DeepdelveState()
  setText(page.glim, fmt(st.glim))
  UD.PlaceGlimmer(page)
  local any = false
  for _, card in ipairs(page.cards) do
    local key = card.key
    local open, cost, name, lvl, eff, nxt
    if key == "lift" then
      local b = UD.NextLift()
      name = "Mine Lift"
      if b then
        open = TCF:DeepdelveLiftOpen(b)
        cost = DD.LiftCost(b)
      else open = false end
      eff, nxt = UD.LiftLines(b, open)
      local n, all = UD.LiftCount()
      lvl = string.format("%d/%d", n, all)
    else
      local u = DD.UPGRADE_BY_KEY[key]
      local L = st.up[key] or 0
      open = TCF:DeepdelveUpgradeOpen(key)
      cost = TCF:DeepdelveUpgradeCost(key)
      name = DD.UpgradeName(key, L)
      lvl = string.format("Lv %d/%d", L, u.max)
      eff = "Now: " .. UD.UpgradeEffect(key, L)
      if not open then nxt = UD.GateText(u)
      elseif cost then nxt = "Next: " .. UD.UpgradeEffect(key, L + 1)
      else nxt = "Fully upgraded." end
    end
    setText(card.name, name)
    setText(card.lvl, lvl)
    setText(card.eff, eff)
    setText(card.next, nxt or "")
    local afford = open and cost and st.glim >= cost
    if afford and key ~= "lift" then any = true end
    setText(card.cost, cost and fmt(cost) or "")
    card.gl:SetShown(cost ~= nil)
    card.buy:SetShown(cost ~= nil and open and true or false)
    card.buy:SetEnabled(afford and true or false)
    local dim = not open
    if card.dim ~= dim then
      card.dim = dim
      card.icon:SetAlpha(dim and 0.35 or 1)
      if card.icon.SetDesaturated then card.icon:SetDesaturated(dim) end
      card.bg:SetColorTexture(dim and 0.08 or 0.13, dim and 0.07 or 0.09, dim and 0.06 or 0.06, 0.92)
    end
    local poor = cost and open and st.glim < cost
    if card.poor ~= poor then
      card.poor = poor
      if poor then card.cost:SetTextColor(1, 0.45, 0.4) else card.cost:SetTextColor(1, 0.85, 0.3) end
    end
  end
  page.best:SetEnabled(any)
end

function UD.UpgradeTip(tt, key)
  local DD = TCF.DD
  local st = TCF:DeepdelveState()
  if key == "lift" then
    tt:AddLine("Mine Lift", 1, 0.82, 0)
    tt:AddLine("A lift stop at the top of a biome. Bought once for this cat, it lets your dives start there: choose it under Start at on the Dive tab.", 1, 1, 1, true)
    tt:AddLine("Each stop needs this run's record to reach that biome first.", 0.8, 0.8, 0.8, true)
    local b = UD.NextLift()
    if b then
      local bio = DD.BIOMES[b]
      tt:AddLine(string.format("Next: %s (%d yd) for %s Glimmer.", bio.name, bio.top, fmt(DD.LiftCost(b))), 1, 0.85, 0.3, true)
    else
      tt:AddLine("Every stop down to the Molten Core is yours.", 0.8, 0.8, 0.8, true)
    end
    return
  end
  local u = DD.UPGRADE_BY_KEY[key]
  local L = st.up[key] or 0
  tt:AddLine(DD.UpgradeName(key, L), 1, 0.82, 0)
  tt:AddLine(UD.UP_TIP[key] or "", 1, 1, 1, true)
  tt:AddLine(string.format("Level %d of %d: %s.", L, u.max, UD.UpgradeEffect(key, L)), 0.8, 0.8, 0.8, true)
  local cost = TCF:DeepdelveUpgradeCost(key)
  if not TCF:DeepdelveUpgradeOpen(key) then tt:AddLine(UD.GateText(u, true), 1, 0.45, 0.4, true)
  elseif cost then
    tt:AddLine(string.format("Next level: %s, for %s Glimmer.", UD.UpgradeEffect(key, L + 1), fmt(cost)), 1, 0.85, 0.3, true)
  end
end

local function layoutUpgrades(v, page, compact, colW)
  local cols = compact and 2 or 3
  local gap = UD.UP_GAP
  local W = compact and floor((colW - gap) / 2) or UD.UP_CARD_W
  local H = UD.UP_CARD_H
  local width = compact and colW or UD.HUB_W
  page.glim:ClearAllPoints()
  page.glimW = nil
  page.glim:SetPoint("TOPRIGHT", page, "TOPLEFT", width - 6, -8)
  page.upW = width
  UD.PlaceGlimmer(page)
  page.sub:SetShown(not compact)
  for i, card in ipairs(page.cards) do
    local col, row = (i - 1) % cols, floor((i - 1) / cols)
    card:SetSize(W, H)
    card.name:SetWidth(W - 110); card.eff:SetWidth(W - 54); card.next:SetWidth(W - 54); card.cost:SetWidth(W - 140)
    card:ClearAllPoints()
    card:SetPoint("TOPLEFT", page, "TOPLEFT", col * (W + gap), -(UD.UP_TOP + row * (H + gap)))
  end
  local rows = floor((#page.cards + cols - 1) / cols)
  local h = UD.UP_TOP + rows * (H + gap)
  return compact and h or max(UD.HUB_H, h)
end

local function renderUpgrades(v, page, e)
  for _, card in ipairs(page.cards or {}) do
    if card.glowT then
      card.glowT = card.glowT - e
      if card.glowT <= 0 then card.glowT = nil; card.glow:Hide()
      else card.glow:SetAlpha(min(1, card.glowT / 0.8)); card.glow:Show() end
    end
  end
end

UD.AddHubTab({ key = "upgrades", name = "Upgrades", order = 20, tip = "Spend Glimmer on your cat's mining kit and the Mine Lift.",
  build = buildUpgrades, refresh = function() UD.RefreshUpgrades() end, render = renderUpgrades, layout = layoutUpgrades })

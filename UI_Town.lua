-- TapCatForever: the Town Hub look's home screen (db.ui.skin = "town", SkinTown.lua). Your homestead:
-- buildings and helpers appear as you level, unlock trades and hire help; the cat stands in the middle;
-- a top bar with the cat's portrait, level, currencies and big feature icons; a news corner. Clicking a
-- place opens its system in the window, which sits in a gilded frame over the homestead. The compact
-- window has no homestead (it is too small): it keeps the gilded frame and the town buttons.
local ADDON, TCF = ...
local S = TCF.SKINS.town
local ART = S.art
local floor, min, max, sin, cos = math.floor, math.min, math.max, math.sin, math.cos

local HUB_W, HUB_H = 1100, 740
local TOP = 96            -- the top bar's height
local WIN_Y = -112        -- the window's top under the hub's top
TCF.TOWN_HUB = { W = HUB_W, H = HUB_H, TOP = TOP, WIN_Y = WIN_Y }

local Town = {}
TCF.Town = Town

---------------------------------------------------------------- helpers
local function U() return TCF.UI end
local function tex(parent, layer, file, sub)
  local t = parent:CreateTexture(nil, layer or "ARTWORK", nil, sub)
  if file then t:SetTexture(ART .. file) end
  return t
end
-- a sprite from the sheets with its feet at (x, y) (hub units, y down from the top)
local function setSprite(t, name, k)
  local d = TCF.TOWN_SPR[name]
  if not d then return 0, 0, 0 end
  k = k or 1
  t:SetTexture(ART .. "sheet_" .. d[1]); t:SetTexCoord(d[2], d[3], d[4], d[5])
  t:SetSize(d[6] * k, d[7] * k)
  return d[6] * k, d[7] * k, d[8] * k
end
Town.setSprite = setSprite
local function sprite(parent, name, x, y, k, layer, sub)
  local t = parent:CreateTexture(nil, layer or "ARTWORK", nil, sub)
  local _, _, m = setSprite(t, name, k)
  t:SetPoint("BOTTOM", parent, "TOPLEFT", x, -(y + m))
  t.feetX, t.feetY, t.k = x, y, k
  return t
end
local function fs(parent, font, txt, justify)
  local f = parent:CreateFontString(nil, "OVERLAY", font)
  if txt then f:SetText(txt) end
  if justify then f:SetJustifyH(justify) end
  return f
end
local function own(k) return S.own[k] end
local function db() return TCF.db end
local function safe(fn, ...)
  local ok, a, b, c = pcall(fn, ...)
  if ok then return a, b, c end
end

---------------------------------------------------------------- what the homestead shows (read from the save)
local function catLevel() local cd = safe(TCF.CD, TCF); return cd and cd.level or 1 end
local function family()
  local fam = safe(TCF.MainProf, TCF) or "mining"
  return fam, TCF.FAMILIES and TCF.FAMILIES[fam]
end
local function ops()
  local s = safe(TCF.ProfState, TCF)
  local fam = family()
  return s and s.ops and s.ops[fam] or {}, s
end
local function unlocked(p) return safe(TCF.ProfUnlocked, TCF, p) and true or false end
local function gardenPlots()
  local g = TCF.GardenState and safe(TCF.GardenState, TCF)
  if not g then return 0, {} end
  local out = {}
  for i = 1, (g.n or 0) do
    local p = g.plots and g.plots[i]
    local st = "empty"
    if p and p.seed then
      local sd = TCF.SEED_BY_KEY and TCF.SEED_BY_KEY[p.seed]
      st = (sd and (p.grown or 0) >= (sd[4] or 1)) and "ripe" or "sprout"
    end
    out[i] = st
  end
  return g.n or 0, out
end

---------------------------------------------------------------- the places
local function placeLabel(d) if type(d.label) == "function" then return d.label() end return d.label end
local function placeTip(d) if type(d.tip) == "function" then return d.tip() end return d.tip end

-- key, sprite (or a function choosing one), feet x/y, scale, label, what a click opens, shown(), a tip
local function openTab(tab, after)
  return function()
    Town:Open(tab, after)
  end
end
local function openProf(key, view)
  return function()
    Town:Open("TAB_PROFESSIONS", function(w)
      w.profSel = key or safe(TCF.MainProf, TCF); w.profView = view or "main"; w.spotScroll = 0
    end)
  end
end

local PLACES = {
  { key = "gate", spr = "gate", x = 550, y = 280, k = 0.64, label = "Adventure", open = openTab("TAB_ADVENTURE"),
    tip = "Your cat fights through zones and dungeons." },
  { key = "dummies", spr = "dummies", x = 432, y = 322, k = 0.8, label = "Abilities", open = openTab("TAB_ABILITIES"),
    tip = "Train your cat's abilities." },
  { key = "caravan", spr = "caravan", x = 668, y = 320, k = 0.78, label = "Expeditions", open = openTab("TAB_EXPEDITIONS"),
    tip = "Send your cats out on expeditions." },
  { key = "library", spr = "library", x = 1036, y = 352, k = 0.72, label = "Compendium",
    open = function() if TCF.ToggleCompendium then TCF:ToggleCompendium(); TCF:PlaySound("click") end end,
    tip = "Every item in the game and how to get it." },
  { key = "site", spr = function() return "site_" .. family() end, x = 150, y = 372, k = 1.0,
    label = function() local _, F = family(); return F and F.spotsTitle or "Trade" end, open = openProf(nil, "main"),
    tip = function() local _, F = family(); return F and ("Your " .. F.spotNounPlural .. " and " .. F.hirePlural .. ".") or "" end },
  { key = "house", spr = function() local l = catLevel(); return l >= 40 and "house3" or l >= 15 and "house2" or "house1" end,
    x = 550, y = 452, k = 0.86, label = "Home", tagUp = { house1 = 88, house2 = 128, house3 = 136 }, open = openTab("TAB_ACH"),
    tip = "Your cat's home. Its trophies and achievements are kept here." },
  { key = "statue", spr = function()
      local t = safe(TCF.MonumentTier, TCF) or 0
      return t >= 12 and "statue_gold" or t >= 6 and "statue_silver" or "statue_bronze"
    end, x = 414, y = 470, k = 0.66, label = "Leaderboard", open = openTab("TAB_LEADERBOARD"),
    tip = "Cats of players on your realm." },
  { key = "wardrobe", spr = "wardrobe", x = 694, y = 456, k = 0.8, label = "Appearance", open = openTab("TAB_WARDROBE"),
    tip = "The cosmetics you collected." },
  { key = "tavern", spr = "tavern", x = 890, y = 420, k = 0.92, label = "Casino", open = openTab("TAB_CASINO"),
    tip = "Slots, Blackjack, Solitaire and Party Games.", npc = { disp = 7052, x = 966, y = 452, w = 56, h = 78, facing = -0.5 } },
  { key = "armory", spr = "armory", x = 292, y = 482, k = 0.92, label = "Gear", open = openTab("TAB_GEAR"),
    tip = "Your cat's gear for this class.", npc = { disp = 4950, x = 212, y = 492, w = 56, h = 76, facing = 0.5 } },
  { key = "market", spr = "market", x = 806, y = 534, k = 0.84, label = "Shop", open = openTab("TAB_SHOP"),
    tip = "Cat skins, chests and cosmetics for TapCoins.", npc = { disp = 7164, x = 862, y = 530, w = 44, h = 62, facing = -0.3 } },
  { key = "questboard", spr = "questboard", x = 690, y = 556, k = 0.78, label = "Quests", open = openTab("TAB_QUESTS"),
    tip = "Quests and their rewards." },
  { key = "workshop", spr = "workshop", x = 128, y = 560, k = 0.88,
    label = function() local _, F = family(); return F and F.craftName or "Workshop" end, open = openProf(nil, "craft"),
    tip = "Craft gear and cosmetics from your materials." },
  { key = "aid", spr = "aidtent", x = 238, y = 566, k = 0.6, label = "First Aid", open = openProf("firstaid"),
    shown = function() return unlocked("firstaid") end, tip = "Turn cloth into bandages." },
  { key = "kitchen", spr = "kitchen", x = 1030, y = 556, k = 0.74, label = "Cooking", open = openProf("cooking"),
    shown = function() return unlocked("cooking") end, tip = "Cook food from your catch." },
  { key = "dock", spr = "dock", x = 852, y = 650, k = 0.8, label = "Fishing", open = openProf("fishing"),
    shown = function() return unlocked("fishing") end, tip = "Fish with Pip." },
}
-- decorations: (sprite, x, y, scale, shown by level)
local DECOR = {
  { "tree_b", 28, 330, 0.9 }, { "tree_a", 250, 330, 0.8 }, { "tree_b", 360, 316, 0.7 }, { "tree_a", 760, 318, 0.75 },
  { "tree_b", 830, 312, 0.7 }, { "tree_a", 1085, 700, 1.0 },
  { "tree_b", 12, 700, 1.1 }, { "bush", 470, 470, 0.9 }, { "bush", 636, 474, 0.9 }, { "bush", 430, 548, 0.7 },
  { "bush", 748, 600, 0.8 }, { "flowers", 500, 476, 1.0 }, { "flowers", 604, 480, 1.0 }, { "flowers", 440, 612, 1.0, 10 },
  { "lamp", 516, 380, 1.0, 5 }, { "lamp", 586, 380, 1.0, 5 }, { "lamp", 506, 640, 1.0, 20 }, { "lamp", 598, 640, 1.0, 20 },
  { "banner", 486, 300, 0.9, 30 }, { "banner", 616, 300, 0.9, 30 }, { "barrels", 1060, 470, 0.8 }, { "barrels", 748, 540, 0.8 },
  { "well", 372, 570, 0.8, 12 }, { "rocks", 90, 430, 0.9 }, { "rocks", 996, 604, 0.8 },
  { "campfire", 690, 708, 0.9 }, { "helper", 724, 712, 0.9, 10 }, { "bush", 650, 716, 0.7 },
}
-- the gathering spots round the site, and the garden's plots
local SPOTS = { { 52, 420 }, { 104, 442 }, { 166, 450 }, { 226, 436 }, { 272, 408 }, { 24, 392 }, { 236, 384 }, { 62, 466 }, { 128, 478 } }
local PLOTS = { { 318, 648 }, { 390, 650 }, { 462, 652 }, { 314, 686 }, { 388, 688 }, { 460, 690 }, { 310, 724 }, { 386, 726 }, { 458, 728 } }

---------------------------------------------------------------- building the hub
function Town:Build(win)
  if self.hub then return self.hub end
  local hub = CreateFrame("Frame", "TapCatForeverTown", UIParent)
  hub:SetSize(HUB_W, HUB_H); hub:SetPoint("CENTER")
  hub:SetFrameStrata("MEDIUM")
  hub:SetMovable(true); hub:EnableMouse(true); hub:SetClampedToScreen(true)
  hub:RegisterForDrag("LeftButton")
  hub:SetScript("OnDragStart", hub.StartMoving)
  hub:SetScript("OnDragStop", hub.StopMovingOrSizing)
  hub:Hide()
  tinsert(UISpecialFrames, "TapCatForeverTown")
  self.hub, self.win = hub, win

  -- the scene: the painted background in two halves, clipped to the hub
  local scene = CreateFrame("Frame", nil, hub)
  scene:SetAllPoints(); if scene.SetClipsChildren then scene:SetClipsChildren(true) end
  self.scene = scene
  local bg1 = tex(scene, "BACKGROUND", "bg_1"); bg1:SetPoint("TOPLEFT"); bg1:SetSize(HUB_W / 2, HUB_H)
  local bg2 = tex(scene, "BACKGROUND", "bg_2"); bg2:SetPoint("TOPLEFT", HUB_W / 2, 0); bg2:SetSize(HUB_W / 2, HUB_H)
  -- parallax clouds drifting over the mountains, the sun's glow breathing
  self.clouds = {}
  for i, c in ipairs({ { "cloud1", 160, 214, 0.9, 6 }, { "cloud2", 700, 186, 0.8, 9 }, { "cloud1", 980, 232, 0.6, 4 }, { "cloud2", 380, 200, 0.55, 3 } }) do
    local t = scene:CreateTexture(nil, "BACKGROUND", nil, 2)
    setSprite(t, c[1], c[4]); t:SetAlpha(0.92)
    t.x0, t.y, t.speed = c[2], c[3], c[5]
    t:SetPoint("BOTTOM", scene, "TOPLEFT", t.x0, -t.y)
    self.clouds[i] = t
  end
  local sun = tex(scene, "BACKGROUND", "ui_glow", 3); sun:SetBlendMode("ADD"); sun:SetSize(320, 320)
  sun:SetPoint("CENTER", scene, "TOPLEFT", 820, -236); sun:SetVertexColor(1, 0.75, 0.4); sun:SetAlpha(0.5)
  self.sun = sun

  -- the places, each its own button, later (lower) ones drawn in front
  self.places, self.decor = {}, {}
  local base = hub:GetFrameLevel() or 1
  local tags = CreateFrame("Frame", nil, scene); tags:SetAllPoints(); tags:SetFrameLevel(base + 58)
  self.tagLayer = tags
  local items = {}
  for _, d in ipairs(PLACES) do items[#items + 1] = { y = d.y, place = d } end
  for _, d in ipairs(DECOR) do items[#items + 1] = { y = d[3], decor = d } end
  table.sort(items, function(a, b) return a.y < b.y end)
  for order, it in ipairs(items) do
    if it.place then self:MakePlace(it.place, base + 2 + order)
    else
      local d = it.decor
      local f = CreateFrame("Frame", nil, scene); f:SetAllPoints(); f:SetFrameLevel(base + 2 + order)
      local t = sprite(f, d[1], d[2], d[3], d[4])
      t.minLevel = d[5]
      self.decor[#self.decor + 1] = t
    end
  end
  -- the gathering spots and their helpers, the garden's plots (over the ground, under the buildings)
  local low = CreateFrame("Frame", nil, scene); low:SetAllPoints(); low:SetFrameLevel(base + 1)
  self.low = low
  self.spots = {}
  for i, p in ipairs(SPOTS) do
    local s = { spot = sprite(low, "spot_mining", p[1], p[2], 0.8), helper = sprite(low, "helper", p[1] + 14, p[2] + 4, 0.9) }
    s.sale = sprite(low, "forsale", p[1], p[2], 0.7)
    self.spots[i] = s
  end
  self.plots = {}
  for i, p in ipairs(PLOTS) do self.plots[i] = sprite(low, "plot_empty", p[1], p[2], 0.8) end
  self.fisher = sprite(low, "fisher", 880, 622, 0.8)
  -- the garden's sign (Herbalism): a plate by the plots, a click opens the garden
  local gs = CreateFrame("Button", nil, self.tagLayer); gs:SetSize(64, 17)
  gs:SetPoint("CENTER", scene, "TOPLEFT", 390, -610)
  local gst = gs:CreateTexture(nil, "BACKGROUND"); gst:SetAllPoints(); gst:SetTexture(ART .. "ui_plate"); gst:SetAlpha(0.9)
  gs.text = fs(gs, own("Tag"), "Garden"); gs.text:SetPoint("CENTER", 0, 0)
  local gw = tonumber(gs.text.GetStringWidth and gs.text:GetStringWidth())
  if gw then gs:SetWidth(gw + 20) end
  gs:SetScript("OnClick", function() TCF:PlaySound("click"); openProf("herbalism")() end)
  U().Tip(gs, function(tt) tt:AddLine("Garden", 1, 0.82, 0); tt:AddLine("Your herb plots. Plant seeds and pick what is ripe.", 1, 1, 1, true) end)
  self.gardenSign = gs

  self:BuildCat(base + 60)
  self:BuildParticles(base + 70)
  -- depth: a soft vignette round the scene's edges (over the places, under the plates and the bar)
  local vig = CreateFrame("Frame", nil, scene); vig:SetAllPoints(); vig:SetFrameLevel(base + 57)
  if vig.EnableMouse then vig:EnableMouse(false) end
  local vt = tex(vig, "OVERLAY", "ui_vignette"); vt:SetAllPoints(); vt:SetAlpha(1)
  self.vignette = vt
  -- the dim over the homestead while a window is open, and the window's drop shadow on it
  local dim = CreateFrame("Frame", nil, hub); dim:SetAllPoints(); dim:SetFrameLevel(base + 90)
  local dt = dim:CreateTexture(nil, "OVERLAY"); dt:SetAllPoints(); dt:SetColorTexture(0.02, 0.03, 0.07, 0.62)
  local sh = dim:CreateTexture(nil, "OVERLAY", nil, 3); sh:SetTexture(ART .. "ui_shadow")
  sh:SetPoint("TOPLEFT", win, "TOPLEFT", -46, 40); sh:SetPoint("BOTTOMRIGHT", win, "BOTTOMRIGHT", 46, -56)
  dim:Hide(); self.dim = dim
  self:BuildTopBar(base + 120)
  self:BuildNews(base + 100)
  self:BuildHover(base + 110)

  hub:SetScript("OnShow", function() Town:Refresh(); Town:SyncDim() end)
  hub:SetScript("OnHide", function()
    if win:IsShown() and not win:IsCompact() then win:Hide() end
  end)
  local acc, t = 0, 0
  hub:SetScript("OnUpdate", function(_, el)
    el = el or 0
    t = t + el; acc = acc + el
    Town:Animate(t, el)
    if acc >= 1 then acc = 0; Town:Refresh(true) end
  end)
  return hub
end

-- a ready badge breathes: a warm glow behind it (Animate)
function Town:BadgeGlow(badge)
  local g = badge:CreateTexture(nil, "BACKGROUND"); g:SetTexture(ART .. "ui_glow"); g:SetBlendMode("ADD")
  g:SetPoint("TOPLEFT", -12, 12); g:SetPoint("BOTTOMRIGHT", 12, -12); g:SetVertexColor(1, 0.45, 0.25); g:SetAlpha(0.6)
  self.badgeGlows = self.badgeGlows or {}
  self.badgeGlows[#self.badgeGlows + 1] = g
end

function Town:MakePlace(d, level)
  local scene = self.scene
  local b = CreateFrame("Button", nil, scene)
  b:SetFrameLevel(level)
  local t = b:CreateTexture(nil, "ARTWORK")
  b.tex = t
  local glow = b:CreateTexture(nil, "OVERLAY"); glow:SetBlendMode("ADD"); glow:SetAlpha(0.32); glow:Hide()
  b.glow = glow
  b.def = d
  function b:Place(name)
    if self.sprName == name then return end
    self.sprName = name
    local w, h, m = setSprite(self.tex, name, d.k)
    setSprite(self.glow, name, d.k)
    self:ClearAllPoints()
    self:SetSize(w, h)
    self:SetPoint("BOTTOM", scene, "TOPLEFT", d.x, -(d.y + m))
    self.tex:ClearAllPoints(); self.tex:SetAllPoints()
    self.glow:ClearAllPoints(); self.glow:SetAllPoints()
    self.tag:ClearAllPoints()
    -- (the house's sits on its roof: the cat stands at its door)
    local up = d.tagUp and d.tagUp[name] or 0
    self.tag:SetPoint("TOP", self, "BOTTOM", 0, m + 8 + up)
    -- a click hits the drawing, not its margins
    if self.SetHitRectInsets then self:SetHitRectInsets(w * 0.12, w * 0.12, h * 0.1, m + 2) end
  end
  -- its name on a small plate at its foot (always there, as in a browser game's town)
  local tag = CreateFrame("Frame", nil, self.tagLayer); tag:SetSize(80, 17)
  local tt = tag:CreateTexture(nil, "BACKGROUND"); tt:SetAllPoints(); tt:SetTexture(ART .. "ui_plate"); tt:SetAlpha(0.9)
  tag.plate = tt
  tag.text = fs(tag, own("Tag")); tag.text:SetPoint("CENTER", 0, 0)
  b.tag = tag
  b:SetScript("OnEnter", function(s) Town:Hover(s, true) end)
  b:SetScript("OnLeave", function(s) Town:Hover(s, false) end)
  b:SetScript("OnClick", function(s)
    TCF:PlaySound("click")
    if s.def.open then s.def.open() end
  end)
  -- a badge (things ready) on the building's roof
  local badge = CreateFrame("Frame", nil, b); badge:SetSize(24, 24); badge:SetPoint("TOPRIGHT", -4, -2)
  badge:SetFrameLevel(level + 1)
  local bt = badge:CreateTexture(nil, "ARTWORK"); bt:SetAllPoints(); bt:SetTexture(ART .. "ui_badge")
  Town:BadgeGlow(badge)
  badge.text = fs(badge, own("Badge")); badge.text:SetPoint("CENTER", 0, 0)
  badge:Hide()
  b.badge = badge
  -- a real 3D NPC standing by it, on a soft stage glow
  if d.npc then
    local n = d.npc
    local st = scene:CreateTexture(nil, "ARTWORK", nil, 1)
    local holder = CreateFrame("Frame", nil, scene); holder:SetFrameLevel(level + 2); holder:SetAllPoints()
    local glow2 = holder:CreateTexture(nil, "BACKGROUND"); glow2:SetTexture(ART .. "ui_stage"); glow2:SetBlendMode("ADD")
    glow2:SetSize(n.w * 1.5, n.w * 0.5); glow2:SetPoint("CENTER", scene, "TOPLEFT", n.x, -n.y); glow2:SetAlpha(0.6)
    local m = CreateFrame("PlayerModel", nil, holder)
    m:SetSize(n.w, n.h); m:SetPoint("BOTTOM", scene, "TOPLEFT", n.x, -n.y - 4)
    if m.SetDisplayInfo then pcall(m.SetDisplayInfo, m, n.disp) end
    if m.SetFacing then pcall(m.SetFacing, m, n.facing or 0) end
    if m.SetPortraitZoom then pcall(m.SetPortraitZoom, m, 0) end
    m.standin = { h = 0.92, foot = 0.04, w = 0.9 }
    if m.EnableMouse then m:EnableMouse(false) end
    b.npc, b.npcGlow = m, glow2
    st:Hide()
  end
  self.places[d.key] = b
  return b
end

-- the cat on its plaza: a soft stage light and slow light rays behind it
function Town:BuildCat(level)
  local scene = self.scene
  local f = CreateFrame("Frame", nil, scene); f:SetAllPoints(); f:SetFrameLevel(level)
  local rays = tex(f, "BACKGROUND", "ui_rays"); rays:SetBlendMode("ADD"); rays:SetSize(300, 300)
  rays:SetPoint("CENTER", scene, "TOPLEFT", 550, -500); rays:SetVertexColor(1, 0.85, 0.5); rays:SetAlpha(0.28)
  local glow = tex(f, "BACKGROUND", "ui_stage", 1); glow:SetBlendMode("ADD"); glow:SetSize(210, 70)
  glow:SetPoint("CENTER", scene, "TOPLEFT", 550, -560); glow:SetAlpha(0.85)
  self.rays, self.catGlow = rays, glow
  local holder = CreateFrame("Button", nil, f); holder:SetSize(150, 150)
  holder:SetPoint("BOTTOM", scene, "TOPLEFT", 550, -578); holder:SetFrameLevel(level + 1)
  local cat = TCF.CreateCat(holder, 150, { preview = true })
  cat.frame:SetPoint("BOTTOM", 0, 0)
  self.cat = cat
  holder:SetScript("OnClick", function() if cat.Pet then cat:Pet() end; TCF:PlaySound("click") end)
  holder:SetScript("OnEnter", function(s)
    GameTooltip:SetOwner(s, "ANCHOR_RIGHT")
    GameTooltip:AddLine("Your cat", 1, 0.82, 0)
    GameTooltip:AddLine("Click to pet it. Click a building to open it.", 1, 1, 1, true)
    GameTooltip:Show()
  end)
  holder:SetScript("OnLeave", function() GameTooltip:Hide() end)
  -- the companion beside it (a real 3D model), as on the character page
  if TCF.CompanionPreview then
    local cp = safe(TCF.CompanionPreview, f, 84, 84)
    if cp then
      cp:ClearAllPoints(); cp:SetPoint("BOTTOM", scene, "TOPLEFT", 462, -590)
      cp:SetFrameLevel(level + 2)
      self.companion = cp
    end
  end
end

-- particles made of textures: chimney smoke, sparkles over the plaza, fireflies over the pond
function Town:BuildParticles(level)
  local scene = self.scene
  local f = CreateFrame("Frame", nil, scene); f:SetAllPoints(); f:SetFrameLevel(level)
  if f.EnableMouse then f:EnableMouse(false) end
  self.fx = {}
  local function add(file, n, spawn, blend)
    for i = 1, n do
      local t = f:CreateTexture(nil, "OVERLAY")
      t:SetTexture(ART .. file); if blend then t:SetBlendMode(blend) end
      t.spawn, t.phase = spawn, (i - 1) / n
      self.fx[#self.fx + 1] = t
    end
  end
  -- smoke from the house's and the armory's chimneys, the kitchen's fire
  add("ui_smoke", 5, function(p)
    local k = Town.places.kitchen
    if k and k:IsShown() then return 1036, 522, "smoke" end
  end)
  add("ui_smoke", 5, function(p) return 244, 338, "smoke" end)
  add("ui_spark", 8, function(p) return 550, 540, "spark" end, "ADD")
  add("ui_spark", 7, function(p) return 900, 620, "firefly" end, "ADD")
  add("ui_spark", 5, function(p) return 690, 700, "ember" end, "ADD")
end

function Town:Animate(t, el)
  -- clouds drift right and wrap
  for _, c in ipairs(self.clouds or {}) do
    local x = (c.x0 + t * c.speed) % (HUB_W + 240) - 120
    c:ClearAllPoints(); c:SetPoint("BOTTOM", self.scene, "TOPLEFT", x, -c.y)
  end
  if self.sun then self.sun:SetAlpha(0.42 + 0.1 * sin(t * 0.7)) end
  if self.rays and self.rays.SetRotation then self.rays:SetRotation(t * 0.08) end
  if self.catGlow then self.catGlow:SetAlpha(0.75 + 0.15 * sin(t * 1.6)) end
  local ba = 0.45 + 0.35 * sin(t * 3.2)
  for _, g in ipairs(self.badgeGlows or {}) do g:SetAlpha(ba) end
  for _, p in ipairs(self.fx or {}) do
    local ph = (t * 0.18 + p.phase) % 1
    local x, y, kind = p.spawn(p)
    p:SetShown(kind ~= nil)
    if not kind then
    elseif kind == "smoke" then
      local s = 10 + ph * 26
      p:SetSize(s, s); p:SetAlpha((1 - ph) * 0.5)
      p:ClearAllPoints(); p:SetPoint("CENTER", self.scene, "TOPLEFT", x + ph * 18 + sin(ph * 6) * 4, -(y - ph * 60))
    elseif kind == "spark" then
      local a = ph * 6.283 + p.phase * 40
      local r = 60 + 16 * sin(p.phase * 20)
      p:SetSize(10, 10); p:SetAlpha(0.5 + 0.5 * sin(ph * 12.6))
      p:ClearAllPoints(); p:SetPoint("CENTER", self.scene, "TOPLEFT", x + cos(a) * r, -(y - 30 - sin(a) * r * 0.3 - ph * 40))
      p:SetVertexColor(1, 0.9, 0.55)
    elseif kind == "ember" then
      local e = (t * 0.45 + p.phase) % 1
      p:SetSize(6, 6); p:SetAlpha((1 - e) * 0.9); p:SetVertexColor(1, 0.6, 0.2)
      p:ClearAllPoints(); p:SetPoint("CENTER", self.scene, "TOPLEFT", x + sin(e * 9 + p.phase * 20) * 6, -(y - 8 - e * 46))
    else
      local a = p.phase * 40 + t * 0.6
      p:SetSize(7, 7); p:SetAlpha(0.35 + 0.35 * sin(t * 2 + p.phase * 9))
      p:ClearAllPoints(); p:SetPoint("CENTER", self.scene, "TOPLEFT", x + cos(a) * 120 * (0.4 + p.phase), -(y - 24 - sin(a * 1.3) * 18))
      p:SetVertexColor(0.85, 1, 0.55)
    end
  end
end

---------------------------------------------------------------- the top bar
-- name (the tab's, for its tip), what opens, icon, the short label under it
local FEATURES = {
  { "Gear", "TAB_GEAR", "INV_Helmet_03" }, { "Adventure", "TAB_ADVENTURE", "INV_Sword_04" },
  { "Professions", "TAB_PROFESSIONS", "Trade_BlackSmithing", "Trades" }, { "Appearance", "TAB_WARDROBE", "INV_Misc_Cape_02", "Wardrobe" },
  { "Quests", "TAB_QUESTS", "INV_Misc_Note_01" }, { "Shop", 8, "INV_Box_01" }, { "Casino", "TAB_CASINO", "INV_Misc_Coin_02" },
  { "Leaderboard", "TAB_LEADERBOARD", "INV_Crown_02", "Ranks" }, { "Achievements", "TAB_ACH", "Achievement_General", "Trophies" },
  { "Treasure Bag", "bag", "INV_Misc_Bag_10", "Bag" },
}

function Town:BuildTopBar(level)
  local hub = self.hub
  local bar = CreateFrame("Frame", nil, hub); bar:SetPoint("TOPLEFT"); bar:SetPoint("TOPRIGHT"); bar:SetHeight(TOP + 24)
  bar:SetFrameLevel(level)
  local bt = tex(bar, "BACKGROUND", "ui_topbar"); bt:SetAllPoints(); bt:SetTexCoord(0, 1, 0, 1)
  self.bar = bar
  -- the portrait: the cat's head in a gold ring, its level on the plaque
  local pf = CreateFrame("Frame", nil, bar); pf:SetSize(70, 70); pf:SetPoint("TOPLEFT", 18, -10)
  if pf.SetClipsChildren then pf:SetClipsChildren(true) end
  pf:SetFrameLevel(level + 1)
  local pbg = pf:CreateTexture(nil, "BACKGROUND"); pbg:SetAllPoints(); pbg:SetTexture(ART .. "ui_iconback")
  local pcat = TCF.CreateCat(pf, 132, { preview = true })
  pcat.frame:SetPoint("TOP", pf, "TOP", 0, 6)
  self.portraitCat = pcat
  local ring = CreateFrame("Frame", nil, bar); ring:SetSize(96, 96); ring:SetPoint("CENTER", pf, "CENTER", 0, -3)
  ring:SetFrameLevel(level + 5)
  local rt = tex(ring, "ARTWORK", "ui_portrait"); rt:SetAllPoints()
  self.levelText = fs(ring, own("Level")); self.levelText:SetPoint("BOTTOM", 0, 5)
  -- name, class and title, the XP bar
  self.nameText = fs(bar, own("Title"), nil, "LEFT"); self.nameText:SetPoint("TOPLEFT", 112, -14)
  self.subText = fs(bar, S.fonts.GameFontHighlightSmall, nil, "LEFT"); self.subText:SetPoint("TOPLEFT", 113, -42)
  local xpf = CreateFrame("Frame", nil, bar); xpf:SetSize(200, 16); xpf:SetPoint("TOPLEFT", 110, -60); xpf:SetFrameLevel(level + 2)
  local xpb = CreateFrame("StatusBar", nil, xpf); xpb:SetPoint("TOPLEFT", 3, -3); xpb:SetPoint("BOTTOMRIGHT", -3, 3)
  xpb:SetStatusBarTexture(ART .. "ui_barfill"); xpb:SetStatusBarColor(0.66, 0.28, 0.92); xpb:SetMinMaxValues(0, 1)
  local xpbg = xpb:CreateTexture(nil, "BACKGROUND"); xpbg:SetAllPoints(); xpbg:SetColorTexture(0.03, 0.03, 0.06, 0.95)
  local xfr = tex(xpf, "OVERLAY", "ui_barframe"); xfr:SetPoint("TOPLEFT", -2, 3); xfr:SetPoint("BOTTOMRIGHT", 2, -3)
  local xtop = CreateFrame("Frame", nil, xpf); xtop:SetAllPoints(); xtop:SetFrameLevel(level + 4)
  local xpt = fs(xtop, own("Badge")); xpt:SetPoint("CENTER", 0, 0)
  self.xpBar, self.xpText = xpb, xpt
  -- currencies: TapCoins, Trade Gold, Faire tickets, in pills
  self.money = {}
  local function pill(i, icon, tipFn)
    local p = CreateFrame("Button", nil, bar); p:SetSize(150, 26); p:SetPoint("TOPLEFT", 324, -8 - (i - 1) * 27)
    p:SetFrameLevel(level + 2)
    local pt = tex(p, "BACKGROUND", "ui_plate"); pt:SetPoint("TOPLEFT", -4, 5); pt:SetPoint("BOTTOMRIGHT", 4, -5)
    local ic = p:CreateTexture(nil, "ARTWORK"); ic:SetSize(18, 18); ic:SetPoint("LEFT", 8, 0); ic:SetTexture(icon)
    if not icon:find("TapCatForever") then ic:SetTexCoord(0.08, 0.92, 0.08, 0.92) end
    p.text = fs(p, own("Num"), nil, "LEFT"); p.text:SetPoint("LEFT", ic, "RIGHT", 8, 0)
    if tipFn then U().Tip(p, tipFn) end
    self.money[i] = p
    return p
  end
  pill(1, TCF.ART_PATH .. "ui_coin", function(tt) tt:AddLine("TapCoins", 1, 0.82, 0); tt:AddLine("Earned by tapping, quests, Adventure and chests.", 1, 1, 1, true) end)
  pill(2, TCF.Icon("INV_Misc_Coin_17"), function(tt) tt:AddLine("Trade Gold", 1, 0.82, 0); tt:AddLine("What your cat's trade earns.", 1, 1, 1, true) end)
  pill(3, TCF.Icon("INV_Misc_Ticket_Darkmoon_01"), function(tt) tt:AddLine("Faire tickets", 1, 0.82, 0); tt:AddLine("Won at the Darkmoon Faire.", 1, 1, 1, true) end)
  -- the big feature icons with their labels and ready badges
  self.features = {}
  self.featByName = {}
  local x0, step = 486, 56
  for i, f in ipairs(FEATURES) do
    local b = CreateFrame("Button", nil, bar); b:SetSize(46, 46); b:SetPoint("TOPLEFT", x0 + (i - 1) * step, -9)
    b:SetFrameLevel(level + 3)
    local back = tex(b, "BACKGROUND", "ui_iconback"); back:SetPoint("TOPLEFT", -3, 3); back:SetPoint("BOTTOMRIGHT", 3, -3)
    local ic = b:CreateTexture(nil, "ARTWORK"); ic:SetPoint("TOPLEFT", 5, -5); ic:SetPoint("BOTTOMRIGHT", -5, 5)
    ic:SetTexture(TCF.Icon(f[3])); ic:SetTexCoord(0.08, 0.92, 0.08, 0.92)
    local fr = tex(b, "OVERLAY", "ui_iconframe"); fr:SetPoint("TOPLEFT", -6, 6); fr:SetPoint("BOTTOMRIGHT", 6, -6)
    local gl = tex(b, "HIGHLIGHT", "ui_glow"); gl:SetBlendMode("ADD"); gl:SetPoint("TOPLEFT", -14, 14); gl:SetPoint("BOTTOMRIGHT", 14, -14); gl:SetAlpha(0.5)
    local lab = fs(b, own("Label"), f[4] or f[1]); lab:SetPoint("TOP", b, "BOTTOM", 0, -5)
    -- selected (its page is open): a warm light behind it and a gold line under its label
    local sg = tex(b, "BACKGROUND", "ui_glow", -1); sg:SetBlendMode("ADD"); sg:SetPoint("TOPLEFT", -26, 26); sg:SetPoint("BOTTOMRIGHT", 26, -26)
    sg:SetVertexColor(1, 0.75, 0.3); sg:SetAlpha(1); sg:Hide()
    local sb = tex(b, "OVERLAY", "ui_underline"); sb:SetSize(70, 9); sb:SetPoint("TOP", lab, "BOTTOM", 0, 1); sb:Hide()
    b.selGlow, b.selBar, b.label, b.icon = sg, sb, lab, ic
    local badge = CreateFrame("Frame", nil, b); badge:SetSize(22, 22); badge:SetPoint("TOPRIGHT", 9, 8); badge:SetFrameLevel(level + 6)
    local bt2 = badge:CreateTexture(nil, "ARTWORK"); bt2:SetAllPoints(); bt2:SetTexture(ART .. "ui_badge")
    Town:BadgeGlow(badge)
    badge.text = fs(badge, own("Badge")); badge.text:SetPoint("CENTER", 0, 0)
    badge:Hide()
    b.badge, b.key = badge, f[2]
    b:SetScript("OnClick", function()
      TCF:PlaySound("click")
      if f[2] == "bag" then if TCF.ToggleBag then TCF:ToggleBag() end
      else Town:Open(f[2]) end
    end)
    U().Tip(b, function(tt)
      local icons = TCF.WIN_TAB_ICONS and TCF.WIN_TAB_ICONS[f[1]]
      tt:AddLine(f[1], 1, 0.82, 0)
      if icons then tt:AddLine(icons[2], 1, 1, 1, true)
      elseif f[2] == "bag" then tt:AddLine("Unopened chests from quests, dungeons, raids, expeditions and level-ups.", 1, 1, 1, true) end
    end)
    self.features[f[4] or f[1]] = b
    self.featByName[f[1]] = b
  end
  -- close and settings, small round buttons at the far right
  local close = CreateFrame("Button", nil, bar); close:SetFrameLevel(level + 4)
  S:StyleClose(close); close:SetSize(26, 26); close:SetPoint("TOPRIGHT", -8, -8)
  close:SetScript("OnClick", function() TCF:PlaySound("click"); Town:Close() end)
  local gear = CreateFrame("Button", nil, bar); gear:SetSize(26, 26); gear:SetPoint("TOP", close, "BOTTOM", 0, -6); gear:SetFrameLevel(level + 4)
  local gi = gear:CreateTexture(nil, "ARTWORK"); gi:SetPoint("TOPLEFT", 4, -4); gi:SetPoint("BOTTOMRIGHT", -4, 4)
  gi:SetTexture(TCF.Icon("Trade_Engineering")); gi:SetTexCoord(0.08, 0.92, 0.08, 0.92)
  local gr = tex(gear, "OVERLAY", "ui_iconframe"); gr:SetPoint("TOPLEFT", -3, 3); gr:SetPoint("BOTTOMRIGHT", 3, -3)
  gear:SetScript("OnClick", function() TCF:PlaySound("click"); Town:Open("TAB_SETTINGS") end)
  U().Tip(gear, function(tt) tt:AddLine("Settings", 1, 0.82, 0) end)
  self.close, self.settings = close, gear
end

---------------------------------------------------------------- the news corner
function Town:BuildNews(level)
  local hub = self.hub
  local n = CreateFrame("Frame", nil, hub, U().BT)
  n:SetSize(256, 134); n:SetPoint("BOTTOMLEFT", 12, 12); n:SetFrameLevel(level)
  S:StylePanel(n, 0.78)
  local title = fs(n, own("Label"), "Town news", "LEFT"); title:SetPoint("TOPLEFT", 12, -9)
  local div = tex(n, "ARTWORK", "ui_divider"); div:SetSize(232, 10); div:SetPoint("TOPLEFT", 12, -24)
  n.lines = {}
  for i = 1, 5 do
    local l = fs(n, S.fonts.GameFontHighlightSmall, nil, "LEFT")
    l:SetPoint("TOPLEFT", 14, -36 - (i - 1) * 15); l:SetWidth(232)
    if l.SetWordWrap then l:SetWordWrap(i == 5) end
    if i == 5 and l.SetMaxLines then l:SetMaxLines(2) end
    n.lines[i] = l
  end
  n.lines[5]:SetTextColor(0.78, 0.80, 0.86)
  self.news = n
end

-- lines from the save: Adventure, quests, the trade, the garden, the last notice
function Town:NewsLines()
  local out = {}
  local adv = safe(function() return TCF:CD().adv end)
  local run = TCF.advRun
  if adv and adv.active and run then
    local zone = safe(TCF.AdvZoneName, TCF) or (run.zoneName) or "Adventure"
    local packs = run.packs and #run.packs or run.nPacks
    if run.packIndex and packs then out[#out + 1] = string.format("|cffffd100Adventure|r  %s, pack %d of %d", zone, run.packIndex, packs)
    else out[#out + 1] = "|cffffd100Adventure|r  your cat is out fighting" end
  else
    out[#out + 1] = "|cffffd100Adventure|r  your cat is resting at home"
  end
  local ready = safe(TCF.QuestsReady, TCF) or 0
  out[#out + 1] = ready > 0 and string.format("|cffffd100Quests|r  |cff20ff20%d ready to hand in|r", ready) or "|cffffd100Quests|r  nothing to hand in yet"
  local _, F = family()
  local o = ops()
  local owned, hired = 0, 0
  for i = 1, 9 do local st = o[i]; if st and (st.n or 0) > 0 then owned = owned + 1; if st.mgr then hired = hired + 1 end end end
  if F and owned == 0 then
    out[#out + 1] = string.format("|cffffd100%s|r  none yet, your first %s is for sale", F.spotsTitle, F.spotNoun)
  elseif F then
    out[#out + 1] = string.format("|cffffd100%s|r  %d %s, %d %s working", F.spotsTitle, owned, owned == 1 and F.spotNoun or F.spotNounPlural, hired, hired == 1 and F.hire or F.hirePlural)
  end
  if unlocked("herbalism") then
    local n, st = gardenPlots()
    local ripe = 0
    for _, v in ipairs(st) do if v == "ripe" then ripe = ripe + 1 end end
    out[#out + 1] = string.format("|cffffd100Garden|r  %d plots, %d ready to pick", n, ripe)
  end
  local log = TCF.noticeLog
  if log and #log > 0 then
    -- the latest notice, its first sentence
    local l = tostring(log[#log])
    local first = l:match("^(.-[%.])%s") or l
    out[#out + 1] = (first:gsub("%s*%b()", ""))
  end
  return out
end

---------------------------------------------------------------- hover
function Town:BuildHover(level)
  local p = CreateFrame("Frame", nil, self.hub); p:SetSize(170, 34); p:SetFrameLevel(level)
  local t = tex(p, "BACKGROUND", "ui_plate"); t:SetAllPoints()
  p.text = fs(p, own("Banner")); p.text:SetPoint("CENTER", 0, 0)
  p:Hide()
  self.plate = p
end
function Town:Hover(b, on)
  b.glow:SetShown(on)
  local tag = b.tag
  tag.text:SetFontObject(own(on and "TagHot" or "Tag"))
  tag.plate:SetVertexColor(on and 1.25 or 1, on and 1.1 or 1, on and 0.8 or 1); tag.plate:SetAlpha(on and 1 or 0.9)
  local tw = tonumber(tag.text.GetStringWidth and tag.text:GetStringWidth())
  if tw then tag:SetWidth(tw + (on and 26 or 20)); tag:SetHeight(on and 20 or 17) end
  if on then
    local label = placeLabel(b.def)
    GameTooltip:SetOwner(b, "ANCHOR_NONE")
    GameTooltip:SetPoint("TOP", b, "BOTTOM", 0, 0)
    GameTooltip:AddLine(label, 1, 0.82, 0)
    local tip = placeTip(b.def)
    if tip and tip ~= "" then GameTooltip:AddLine(tip, 1, 1, 1, true) end
    GameTooltip:AddLine("Click to open", 0.5, 0.8, 1)
    GameTooltip:Show()
  else
    GameTooltip:Hide()
  end
end

---------------------------------------------------------------- refresh
function Town:Refresh(light)
  if not self.hub or not self.hub:IsShown() then return end
  local d = db()
  if not d then return end
  local lvl = catLevel()
  -- places: which sprite, shown or not, badges
  for key, b in pairs(self.places) do
    local def = b.def
    local name = type(def.spr) == "function" and def.spr() or def.spr
    b:Place(name)
    local label = placeLabel(def)
    if b.tag.label ~= label then
      b.tag.label = label; b.tag.text:SetText(label)
      local w = tonumber(b.tag.text.GetStringWidth and b.tag.text:GetStringWidth()) or (#label * 6)
      b.tag:SetWidth(w + 20)
    end
    local show = not def.shown or def.shown()
    b:SetShown(show); b.tag:SetShown(show)
    if b.npc then b.npc:SetShown(show); b.npcGlow:SetShown(show) end
  end
  local function badge(b, n)
    if not b then return end
    if n and n > 0 then b.badge.text:SetText(n > 99 and "99" or n); b.badge:Show() else b.badge:Hide() end
  end
  local ready = safe(TCF.QuestsReady, TCF) or 0
  local ab, ex = 0, 0
  if TCF.AdventureCounts then ab, ex = safe(TCF.AdventureCounts, TCF) end
  ab, ex = ab or 0, ex or 0
  badge(self.places.questboard, ready); badge(self.features.Quests, ready)
  badge(self.places.dummies, ab); badge(self.places.caravan, ex); badge(self.features.Adventure, ab + ex)
  local chests = safe(TCF.ChestCount, TCF) or 0
  badge(self.features.Bag, chests)
  -- decorations that come with levels
  for _, t in ipairs(self.decor) do t:SetShown(not t.minLevel or lvl >= t.minLevel) end
  -- the gathering spots: one per spot owned, a helper where one is hired, a sign on the next to buy
  local fam = family()
  local o = ops()
  local sale = false
  for i, s in ipairs(self.spots) do
    local st = o[i]
    local own = st and (st.n or 0) > 0
    setSprite(s.spot, "spot_" .. fam, 0.8)
    s.spot:SetShown(own and true or false)
    s.helper:SetShown(own and st.mgr and true or false)
    local nextOne = not own and not sale and i <= 9
    if nextOne then sale = true end
    s.sale:SetShown(nextOne)
  end
  -- the garden (Herbalism): a plot for each one bought, sprouting or ripe
  local herb = unlocked("herbalism")
  local n, st = gardenPlots()
  for i, t in ipairs(self.plots) do
    local v = herb and i <= n and st[i]
    if v then setSprite(t, "plot_" .. v, 0.8); t:Show() else t:Hide() end
  end
  self.fisher:SetShown(unlocked("fishing"))
  self.gardenSign:SetShown(herb)
  self:RefreshTop()
  -- news
  local lines = self:NewsLines()
  for i, l in ipairs(self.news.lines) do l:SetText(lines[i] or "") end
  -- the panel as tall as its lines (the last one can take two)
  local n = #lines
  local last = self.news.lines[min(n, 5)]
  local lw = last and tonumber(last.GetStringWidth and last:GetStringWidth()) or 0
  self.news:SetHeight(44 + min(n, 5) * 15 + ((lw > 232) and 15 or 0))
  if not light and self.cat then
    local look = safe(TCF.GetAppearance, TCF)
    if look then
      self.cat:ApplyAppearance(look)
      if self.portraitCat then self.portraitCat:ApplyAppearance(look) end
    end
  end
  if self.companion then
    local c = TCF.Companion and safe(TCF.Companion, TCF)
    if c then safe(self.companion.SetComp, self.companion, c); self.companion:Show() else self.companion:Hide() end
  end
end

function Town:RefreshTop()
  local d = db()
  local cd = safe(TCF.CD, TCF)
  if not cd then return end
  local cl = TCF.CLASS_BY_KEY and TCF.CLASS_BY_KEY[d.class]
  self.levelText:SetText(cd.level)
  self.nameText:SetText((UnitName and UnitName("player")) or "Your cat")
  local title = safe(TCF.GetTitle, TCF) or ""
  local hex = cl and string.format("%02x%02x%02x", floor(cl.color[1] * 255), floor(cl.color[2] * 255), floor(cl.color[3] * 255)) or "ffffff"
  self.subText:SetText(string.format("|cff%s%s|r  Level %d  |cffbbbbbb%s|r", hex, cl and cl.name or "", cd.level, title))
  local need = TCF.XPForLevel and TCF.XPForLevel(cd.level) or 1
  local maxed = TCF.IsMaxLevel and safe(TCF.IsMaxLevel, TCF)
  self.xpBar:SetMinMaxValues(0, need); self.xpBar:SetValue(maxed and need or (cd.xp or 0))
  self.xpText:SetText(maxed and "Max level" or (TCF.Commas(cd.xp or 0) .. " / " .. TCF.Commas(need)))
  local c = d.coins or 0
  self.money[1].text:SetText(c < 1e7 and TCF.Commas(c) or TCF.FormatBig(c))
  local s = safe(TCF.ProfState, TCF)
  self.money[2].text:SetText(s and TCF.FormatBig(s.gold or 0) or "0")
  local tk = TCF.FaireTickets and safe(TCF.FaireTickets, TCF) or 0
  self.money[3].text:SetText(TCF.Commas(tk or 0))
end

-- the top bar's icon for the open page lights up (none on the homestead)
local FEAT_OF = { Abilities = "Adventure", Expeditions = "Adventure" }
function Town:SelectFeature(name)
  if not self.featByName then return end
  name = name and (FEAT_OF[name] or name)
  for n, b in pairs(self.featByName) do
    local on = (n == name)
    b.selGlow:SetShown(on); b.selBar:SetShown(on)
    if on then b.label:SetTextColor(1, 1, 1) else b.label:SetTextColor(1, 0.93, 0.74) end
    -- with a page open the other icons step back a little, so the open one stands out
    local k = (name and not on) and 0.62 or 1
    b.icon:SetVertexColor(k, k, k); b.label:SetAlpha((name and not on) and 0.75 or 1)
  end
end

---------------------------------------------------------------- opening and closing
function Town:Active()
  local win = TCF.window
  return TCF:IsSkin("town") and win and not win:IsCompact()
end

-- the homestead, no window over it
function Town:Home()
  local win = TCF.window
  if not win then TCF:CreateWindow(); win = TCF.window end
  if win:IsCompact() then win:Show(); return end
  self.hub:Show()
  if win:IsShown() then win:Hide() end
  self:SyncDim()
end

local TAB_BY_NAME = { TAB_WARDROBE = "Appearance", TAB_SHOP = "Shop" }
-- a tab (a window field name like "TAB_GEAR", or its number) in the window over the homestead
function Town:Open(tab, after)
  local win = TCF.window
  if not win then TCF:CreateWindow(); win = TCF.window end
  if not win:IsCompact() then self.hub:Show() end
  if not win:IsShown() then win:Show() end
  local i = type(tab) == "number" and tab or win[tab]
  if type(i) ~= "number" then i = nil end
  if not i and TAB_BY_NAME[tab] then
    -- (the window doesn't name every tab: find it by its name)
    for k, n in ipairs(win.tabNames or {}) do if n == TAB_BY_NAME[tab] then i = k end end
  end
  if i then
    if after then after(win) end
    win:SelectTab(i)
    if after then after(win); win:Refresh() end
  end
  self:SyncDim()
end

function Town:Close()
  if self.hub then self.hub:Hide() end
  if TCF.window and TCF.window:IsShown() then TCF.window:Hide() end
end

function Town:SyncDim()
  if not self.dim then return end
  local win = TCF.window
  local open = win and win:IsShown() and not win:IsCompact()
  self.dim:SetShown(open and true or false)
  self.news:SetShown(not open)
  if not open then self:SelectFeature(nil)
  elseif win.tabNames then self:SelectFeature(win.tabNames[win.PageIndex and win:PageIndex() or win.tab]) end
  if self.plate then self.plate:Hide() end
end

---------------------------------------------------------------- the window's title band and page header
-- One way round the town: the top bar's icons. So the window's own two rows of tabs and its header
-- icons (Compendium, Achievements, Settings, tickets: all in the top bar) stay hidden in the full and
-- narrow window; the title band has Back to town on the left and the window's own two buttons (fold
-- the character column, compact) by the close button. Where the tabs were, a header names the page.
local HEAD = {
  Gear = { "INV_Helmet_03", "Your cat's gear for this class. Pick a slot to change what it wears." },
  Adventure = { "INV_Sword_04", "Your cat fights through zones and dungeons." },
  Abilities = { "Ability_Warrior_BattleShout", "Train your cat's abilities for Adventure." },
  Expeditions = { "INV_Misc_Map_01", "Send your cats out on expeditions." },
  Professions = { "Trade_BlackSmithing", "Gathering and crafting. Buy spots, hire helpers and craft gear." },
  Appearance = { "INV_Misc_Cape_02", "The cosmetics you collected. Cosmetic only." },
  Quests = { "INV_Misc_Note_01", "Quests and their rewards." },
  Shop = { "INV_Box_01", "Cat skins, chests and cosmetics for TapCoins." },
  Leaderboard = { "INV_Crown_02", "Cats of players on your realm." },
  Achievements = { "Achievement_General", "Your cat's trophies and achievements." },
  Settings = { "Trade_Engineering", "Cat, display, chat and sound options, help and info." },
}

function Town:BuildHeader(win)
  local base = win:GetFrameLevel() or 1
  local back = CreateFrame("Button", nil, win)
  S:StyleButton(back); back:SetSize(128, 24)
  back:SetPoint("TOPLEFT", win, "TOPLEFT", 24, -12)
  back:SetText("\226\128\185  Back to town")
  back:SetFrameLevel(base + 312)
  back:SetScript("OnClick", function() TCF:PlaySound("click"); Town:Home() end)
  U().Tip(back, function(tt) tt:AddLine("Back to town", 1, 0.82, 0); tt:AddLine("Close this window and go back to your homestead.", 1, 1, 1, true) end)
  win.townBack = back
  -- the fold and compact buttons in gold frames
  for _, b in ipairs({ win.paneButton, win.layoutButton }) do
    if b then
      local fr = tex(b, "OVERLAY", "ui_iconframe", 6); fr:SetPoint("TOPLEFT", -5, 5); fr:SetPoint("BOTTOMRIGHT", 5, -5)
      b:SetFrameLevel(base + 312)
    end
  end
  -- the page header: the page's icon in a gold frame and what the page is for, a gold line at the left
  local head = CreateFrame("Frame", nil, win, U().BT); head:SetSize(560, 48)
  S:StylePanel(head, 0.82)
  head:SetFrameLevel(base + 6)
  local acc = head:CreateTexture(nil, "ARTWORK"); acc:SetTexture(ART .. "ui_white"); acc:SetVertexColor(1, 0.78, 0.3)
  acc:SetPoint("TOPLEFT", 4, -6); acc:SetPoint("BOTTOMLEFT", 4, 6); acc:SetWidth(3)
  local ib = CreateFrame("Frame", nil, head); ib:SetSize(34, 34); ib:SetPoint("LEFT", 16, 0)
  local ic = ib:CreateTexture(nil, "ARTWORK"); ic:SetAllPoints(); ic:SetTexCoord(0.08, 0.92, 0.08, 0.92)
  local ifr = tex(ib, "OVERLAY", "ui_iconframe"); ifr:SetPoint("TOPLEFT", -5, 5); ifr:SetPoint("BOTTOMRIGHT", 5, -5)
  head.icon = ic
  head.text = fs(head, own("Head"), nil, "LEFT"); head.text:SetPoint("LEFT", ib, "RIGHT", 14, 0); head.text:SetWidth(480)
  head:Hide()
  win.townHead = head
end

-- compact: in place of the addon's title, the cat's portrait in a gold ring with its level, its name and class
function Town:BuildMini(win)
  local base = win:GetFrameLevel() or 1
  local m = CreateFrame("Frame", nil, win); m:SetSize(200, 36); m:SetPoint("TOPLEFT", win, "TOPLEFT", 22, -2)
  m:SetFrameLevel(base + 312)
  local pf = CreateFrame("Frame", nil, m); pf:SetSize(28, 28); pf:SetPoint("LEFT", 5, 2)
  if pf.SetClipsChildren then pf:SetClipsChildren(true) end
  local pbg = pf:CreateTexture(nil, "BACKGROUND"); pbg:SetAllPoints(); pbg:SetTexture(ART .. "ui_iconback")
  local ok, cat = pcall(TCF.CreateCat, pf, 54, { preview = true })
  if ok and cat then cat.frame:SetPoint("TOP", pf, "TOP", 0, 3); m.cat = cat end
  local ring = CreateFrame("Frame", nil, m); ring:SetSize(37, 37); ring:SetPoint("CENTER", pf, "CENTER", 0, -2)
  ring:SetFrameLevel(base + 316)
  local rt = tex(ring, "ARTWORK", "ui_portrait"); rt:SetAllPoints()
  m.lvlText = fs(ring, own("Badge")); m.lvlText:SetPoint("BOTTOM", 0, 1)
  m.nameText = fs(m, own("Name"), nil, "LEFT"); m.nameText:SetPoint("TOPLEFT", pf, "TOPRIGHT", 12, 3)
  m.subText = fs(m, S.fonts.GameFontHighlightSmall, nil, "LEFT"); m.subText:SetPoint("TOPLEFT", m.nameText, "BOTTOMLEFT", 1, -2)
  m:Hide()
  win.townMini = m
end

function Town:RefreshMini(win)
  local m = win.townMini
  if not m then return end
  local cd = safe(TCF.CD, TCF)
  local d = db()
  if not cd or not d then return end
  local cl = TCF.CLASS_BY_KEY and TCF.CLASS_BY_KEY[d.class]
  m.lvlText:SetText(cd.level)
  m.nameText:SetText((UnitName and UnitName("player")) or "Your cat")
  local hex = cl and string.format("%02x%02x%02x", floor(cl.color[1] * 255), floor(cl.color[2] * 255), floor(cl.color[3] * 255)) or "ffffff"
  m.subText:SetText(string.format("Level %d  |cff%s%s|r", cd.level, hex, cl and cl.name or ""))
  local look = safe(TCF.GetAppearance, TCF)
  if m.cat and look and m.look ~= look then m.look = look; safe(m.cat.ApplyAppearance, m.cat, look) end
  local w = max(tonumber(m.nameText.GetStringWidth and m.nameText:GetStringWidth()) or 80, tonumber(m.subText.GetStringWidth and m.subText:GetStringWidth()) or 80)
  m:SetWidth(46 + w)
  local achB = win.tabButtons and win.TAB_ACH and win.tabButtons[win.TAB_ACH]
  if achB then achB:ClearAllPoints(); achB:SetPoint("LEFT", m, "RIGHT", 14, 0) end
end

function Town:StyleHeader(win)
  if not win.townHead then return end
  local compact = win:IsCompact()
  local P = win.parts or {}
  win.townBack:SetShown(not compact)
  if win.townMini then win.townMini:SetShown(compact) end
  if P.title then P.title:Hide() end
  if P.ver then P.ver:Hide() end
  if compact then
    win.townHead:Hide()
    -- the Achievements and Settings icons and the header's extra buttons come back (hidden in the full window)
    for i, b in pairs(win.parts.iconTabs or {}) do local tb = win.tabButtons and win.tabButtons[i]; if tb then tb:Show() end end
    for _, e in ipairs(win.headerExtras or {}) do if e.frame and e.frame.__townHid then e.frame.__townHid = nil; e.frame:Show() end end
    -- the gold frames round the fold and layout buttons need a little more room between them
    local pane, lay = win.paneButton, win.layoutButton
    if pane and lay then
      lay:ClearAllPoints(); lay:SetPoint("LEFT", pane, "RIGHT", 14, 0)
      if P.compBtn then P.compBtn:ClearAllPoints(); P.compBtn:SetPoint("LEFT", lay, "RIGHT", 12, 0) end
    end
    self:RefreshMini(win)
    return
  end
  -- (the Adventure tab's views, Abilities and Expeditions, are buttons on its own switch row: they stay)
  for _, b in ipairs(win.tabButtons or {}) do if not b.folded then b:Hide() end end
  if win.compIcon then win.compIcon:Hide() end
  for _, e in ipairs(win.headerExtras or {}) do
    if e.frame and e.frame:IsShown() then e.frame.__townHid = true; e.frame:Hide() end
  end
  local pane, lay = win.paneButton, win.layoutButton
  if lay and P.close then lay:ClearAllPoints(); lay:SetPoint("RIGHT", P.close, "LEFT", -14, 0) end
  if pane and lay then pane:ClearAllPoints(); pane:SetPoint("RIGHT", lay, "LEFT", -12, 0) end
  local head = win.townHead
  local name = win.tabNames and win.tabNames[win.PageIndex and win:PageIndex() or win.tab]
  local wide = win.IsWideView and win:IsWideView()
  local TB = TCF.TownBattle
  local battle = TB and TB.root and TB.root.IsVisible and TB.root:IsVisible()
  local h = HEAD[name]
  local show = h and not wide and not battle
  head:SetShown(show and true or false)
  if show then
    head:ClearAllPoints(); head:SetPoint("TOPLEFT", win, "TOPLEFT", 16 + (win.layoutPaneW or 0), -46)
    if head.tabName ~= name then
      head.tabName = name
      head.icon:SetTexture(TCF.Icon(h[1])); head.text:SetText(h[2])
    end
  end
end

---------------------------------------------------------------- the window in the town look
local TAB_TITLE = { Gear = "Gear", Adventure = "Adventure", Professions = "Professions", Appearance = "Appearance",
  Quests = "Quests", Shop = "Shop", Casino = "Casino", Leaderboard = "Leaderboard", Achievements = "Achievements", Settings = "Settings" }

function S:WindowFrame(win)
  local P = win.parts
  -- the window's own background: deep navy, in the gilded frame
  if win.SetBackdrop then
    win:SetBackdrop(S.backdrops.dialog)
    win:SetBackdropColor(1, 1, 1, 1); win:SetBackdropBorderColor(1, 1, 1, 1)
  end
  local gild = S:GildFrame(win, 300)
  win.townGild = gild
  -- the section plaque over the top edge
  local plaque = CreateFrame("Frame", nil, win); plaque:SetSize(250, 46); plaque:SetPoint("CENTER", win, "TOP", 0, 2)
  plaque:SetFrameLevel((win:GetFrameLevel() or 1) + 310)
  local pt = plaque:CreateTexture(nil, "ARTWORK"); pt:SetAllPoints(); pt:SetTexture(ART .. "ui_banner")
  plaque.text = fs(plaque, own("Banner")); plaque.text:SetPoint("CENTER", 0, 1)
  win.townPlaque = plaque
  -- the title and the close button in the town style
  if P.title then P.title:SetFontObject(S.fonts.GameFontNormalLarge); P.title:SetText("|cffffc864TapCat|r|cffffffffForever|r") end
  if P.close then S:StyleClose(P.close); P.close:ClearAllPoints(); P.close:SetPoint("TOPRIGHT", -12, -12) end
  if P.coins then P.coins:SetFontObject(own("NumBig")) end
  -- the character column's stage: a showcase (deep blue with a warm light under the cat)
  if P.stage then
    local st = P.stage
    local glow = st:CreateTexture(nil, "BACKGROUND", nil, 3); glow:SetTexture(ART .. "ui_stage"); glow:SetBlendMode("ADD")
    glow:SetPoint("BOTTOM", 0, 10); glow:SetSize(200, 70); glow:SetAlpha(0.9)
    local rays = st:CreateTexture(nil, "BACKGROUND", nil, 2); rays:SetTexture(ART .. "ui_rays"); rays:SetBlendMode("ADD")
    rays:SetPoint("CENTER", 0, 10); rays:SetSize(300, 300); rays:SetAlpha(0.12); rays:SetVertexColor(1, 0.85, 0.5)
    for _, r in ipairs({ st:GetRegions() }) do
      if r.GetObjectType and r:GetObjectType() == "Texture" and r ~= glow and r ~= rays and r.GetDrawLayer and r:GetDrawLayer() == "BACKGROUND" then
        r:SetColorTexture(0.07, 0.10, 0.19, 1)
        if r.SetGradient and CreateColor then pcall(r.SetGradient, r, "VERTICAL", CreateColor(0.05, 0.06, 0.12, 1), CreateColor(0.12, 0.17, 0.32, 1)) end
      end
    end
    if st.SetClipsChildren then st:SetClipsChildren(true) end
  end
  Town:Build(win)
  Town:BuildHeader(win)
  Town:BuildMini(win)

  -- the window sits in the homestead (full and narrow); compact stands alone
  local place = win.PlaceTopLeft
  win.PlaceTopLeft = function(self, x, y)
    if self:IsCompact() then return place(self, x, y) end
    self:ClearAllPoints()
    self:SetPoint("TOP", Town.hub, "TOP", 0, WIN_Y)
  end
  win:HookScript("OnShow", function(self)
    if not self:IsCompact() then
      if not Town.hub:IsShown() then Town.hub:Show() end
      self:ClearAllPoints(); self:SetPoint("TOP", Town.hub, "TOP", 0, WIN_Y)
    end
    Town:SyncDim()
  end)
  win:HookScript("OnHide", function() Town:SyncDim(); if Town.hub:IsShown() then Town:Refresh() end end)
  -- moving the window moves the homestead
  win:SetScript("OnDragStart", function(self)
    if self:IsCompact() then self:StartMoving() else Town.hub:StartMoving() end
  end)
  win:SetScript("OnDragStop", function(self)
    self:StopMovingOrSizing(); Town.hub:StopMovingOrSizing()
    if TCF.PlaceCompendium then TCF:PlaceCompendium("window") end
  end)
  -- the layout: the homestead's scale follows the window's; the header's coins and bag live in the top bar
  local onLayout = win.OnLayout
  function win:OnLayout(mode)
    if onLayout then onLayout(self, mode) end
    Town:StyleHeader(self)
    local compact = mode == "compact"
    if Town.hub then
      Town.hub:SetScale(self:GetScale() or 1)
      if compact then Town.hub:Hide()
      elseif self:IsShown() and not Town.hub:IsShown() then Town.hub:Show() end
      if not compact then self:ClearAllPoints(); self:SetPoint("TOP", Town.hub, "TOP", 0, WIN_Y) end
    end
    if P.coins then P.coins:SetShown(compact) end
    if P.bagBtn then P.bagBtn:SetShown(compact) end
    if P.bagLabel then P.bagLabel:SetShown(false) end
    if self.townPlaque then self.townPlaque:SetShown(not compact) end
    Town:SyncDim()
  end
  local onScale = win.OnWindowScale
  function win:OnWindowScale(v)
    if onScale then onScale(self, v) end
    if Town.hub then Town.hub:SetScale(v) end
  end
  -- the plaque names the tab
  local onSel = win.OnTabSelected
  function win:OnTabSelected(...)
    if onSel then onSel(self, ...) end
    local name = self.tabNames and self.tabNames[self.PageIndex and self:PageIndex() or self.tab]
    if self.townPlaque then self.townPlaque.text:SetText(TAB_TITLE[name] or name or "") end
    S:Apply(self)
    Town:StyleHeader(self)
    Town:SyncDim()
  end
  local refresh = win.Refresh
  function win:Refresh(...)
    local a, b = refresh(self, ...)
    Town:StyleHeader(self)
    return a, b
  end
  if win.ApplyLayout then win:ApplyLayout() end
end

-- the window button: the homestead, or the window alone in compact
local toggle = TCF.ToggleWindow
function TCF:ToggleWindow()
  if not self.window then self:CreateWindow() end   -- (reads the look)
  if not self:IsSkin("town") then return toggle(self) end
  local win = self.window
  if win:IsCompact() then return toggle(self) end
  if Town.hub and Town.hub:IsShown() then Town:Close() else Town:Home() end
end

-- TapCatForever: Deepdelve's treasure maps on screen (1.8.0, milestone M6, design 4.2 and 5.10).
-- DeepdelveMaps.lua decides everything; this file only draws it:
--   the Maps tab on the Hub: the map case (5 parchments, each drawn with its hint: the biome, the band
--     and side, or the X), pins for the next dive, the day's pieces, the Treasure Hunter set by Map
--     Fragments and the Pirate King's trail
--   the Hub's Dive tab: the notice board's free piece (pinned to the board on the surface picture) and
--     a line for the maps pinned to the next dive
--   in a dive: the treasure plaque at the playfield's top right (the pinned maps, the dowsing meter, the
--     Dowsing Sprig and Flash Powder), reading a map (the dive waits), the depth gauge's map bands and
--     X marks, the X and the band's edges in the mine, Flash Powder's heat squares, the twitching sprig,
--     the cache's coin burst, the buried chest, the bottle, and the Dive Report's lines
-- Everything in the mine rides on v.gridFx from small pools made once with the playfield.
local ADDON, TCF = ...
local floor, min, max, sin, abs = math.floor, math.min, math.max, math.sin, math.abs

TCF.UI = TCF.UI or {}
local UD = TCF.UI.DD or {}
TCF.UI.DD = UD

local CELL, COLS, SROWS = 40, 16, 12
local GOLDC, GREY, PARCH = { 1, 0.85, 0.3 }, { 0.8, 0.8, 0.8 }, { 0.98, 0.9, 0.7 }
local FLASH_N = 18
local function fmt(n) return TCF.Commas(floor((n or 0) + 0.5)) end
local function setText(fs, t) if fs.cache ~= t then fs.cache = t; fs:SetText(t) end end
local function level(f, parent, plus) if UD.Level then UD.Level(f, parent, plus) end end
local function icon(name) return TCF.Icon(name or "INV_Misc_QuestionMark") end
local function sound(kind) if UD.Sound then UD.Sound(kind) elseif TCF.PlaySound then TCF:PlaySound(kind) end end

UD.MAP_ICON, UD.SPRIG_ICON, UD.FLASH_ICON = "INV_Misc_Map_01", "INV_Staff_01", "INV_Misc_Dust_02"
-- the report: one more line for caches and map pieces, and a taller card to hold it
UD.REPORT_LINES = 4
UD.REPORT_H = 420

-- the heat's colour: blue (cold) to red (hot)
function UD.HeatColor(h)
  h = max(0, min(1, h or 0))
  if h < 0.5 then local k = h / 0.5; return 0.3 + 0.7 * k, 0.55 + 0.35 * k, 1 - 0.7 * k end
  local k = (h - 0.5) / 0.5
  return 1, 0.9 - 0.65 * k, 0.3 - 0.2 * k
end

---------------------------------------------------------------- a map drawn on parchment
-- the parchment's inner area (fractions of its size) where the biome's rows and columns are drawn
local IN = { 0.15, 0.85, 0.32, 0.84 }
function UD.MapWidget(parent, size)
  local U = TCF.UI
  local w = CreateFrame("Frame", nil, parent)
  w:SetSize(size, size)
  local bg = w:CreateTexture(nil, "ARTWORK", nil, 0); bg:SetAllPoints(); bg:SetTexture(UD.ART .. "map")
  w.bg = bg
  local band = w:CreateTexture(nil, "ARTWORK", nil, 2); band:SetColorTexture(0.75, 0.25, 0.18, 0.28); band:Hide()
  w.band = band
  local x = w:CreateTexture(nil, "ARTWORK", nil, 4); x:SetTexture(UD.ART .. "xmark"); x:SetSize(size * 0.16, size * 0.16); x:Hide()
  w.x = x
  w.biome = U.Text(w, size >= 160 and "GameFontNormal" or "GameFontNormalSmall", "", "CENTER")
  w.biome:SetPoint("TOP", w, "TOP", size * 0.06, -size * 0.12); w.biome:SetWidth(size * 0.62)
  w.biome:SetTextColor(0.42, 0.26, 0.14)
  if w.biome.SetShadowColor then w.biome:SetShadowColor(0, 0, 0, 0) end
  w.q = U.Text(w, "GameFontNormalLarge", "?", "CENTER"); w.q:SetPoint("CENTER", w, "CENTER", 0, -size * 0.06)
  w.q:SetTextColor(0.55, 0.36, 0.2)
  w.size = size
  return w
end
-- shows map m (nil: an empty parchment)
function UD.MapWidgetSet(w, m)
  local DD = TCF.DD
  local s = w.size
  local key = m and (m.seed .. ":" .. m.pieces) or "none"
  if w.key == key then return end
  w.key = key
  w.band:Hide(); w.x:Hide()
  if not m then
    setText(w.biome, ""); w.q:Hide()
    if w.bg.SetDesaturated then w.bg:SetDesaturated(true) end
    w.bg:SetAlpha(0.35)
    return
  end
  if w.bg.SetDesaturated then w.bg:SetDesaturated(false) end
  w.bg:SetAlpha(1)
  local sp = DD.MapSpot(m)
  local bio = DD.BIOMES[sp.b]
  setText(w.biome, bio.name)
  local x0, x1, y0, y1 = IN[1] * s, IN[2] * s, IN[3] * s, IN[4] * s
  local function X(c) return x0 + (x1 - x0) * (c - 0.5) / (DD.W - 1) end
  local function Y(r) return y0 + (y1 - y0) * (r - bio.top + 0.5) / (bio.bottom - bio.top + 1) end
  w.q:SetShown(m.pieces <= 1)
  if m.pieces == 2 then
    local left = sp.side == "left"
    local bx0, bx1 = left and x0 or X(7.5), left and X(7.5) or x1
    w.band:ClearAllPoints()
    w.band:SetPoint("TOPLEFT", w, "TOPLEFT", bx0, -Y(sp.lo))
    w.band:SetSize(max(4, bx1 - bx0), max(4, Y(sp.hi) - Y(sp.lo)))
    w.band:Show()
  elseif m.pieces >= 3 then
    w.x:ClearAllPoints(); w.x:SetPoint("CENTER", w, "TOPLEFT", X(sp.xc), -Y(sp.r)); w.x:Show()
  end
end

function UD.ChestName(key)
  local ch = TCF.CHEST_BY_KEY and TCF.CHEST_BY_KEY[key]
  return ch and ch.name or "chest"
end
function UD.MapTip(tt, m)
  local DD = TCF.DD
  local t = DD.MAP_TIER_BY_KEY[m.tier]
  tt:AddLine(t.name, 1, 0.82, 0)
  tt:AddLine(string.format("%d of %d pieces. %s", m.pieces, DD.N.MAP_PIECES, DD.MapHint(m)), 1, 1, 1, true)
  if m.pieces < DD.N.MAP_PIECES then
    tt:AddLine("More pieces narrow the hint: 2 pieces show 12 rows and the side, 3 pieces an X on the exact row.", 0.8, 0.8, 0.8, true)
  end
  tt:AddLine("Pinned to a dive, the map places its Bloodsail Cache in that dive's mine. The same map always points to the same spot.", 0.8, 0.8, 0.8, true)
  tt:AddLine(string.format("Its cache: %s of your cat's income in Trade Gold, a %s, %d rare %s, %d Map %s, %d TapCoins and some Glimmer.",
    TCF.PG.Clock(t.gold), UD.ChestName(t.chest), t.rare, t.rare == 1 and "find" or "finds", t.frags, t.frags == 1 and "Fragment" or "Fragments", t.coins),
    0.7, 0.9, 0.7, true)
end

---------------------------------------------------------------- the Maps tab
UD.MAPCARD_W, UD.MAPCARD_H, UD.MAPCARD_GAP = 164, 250, 7
UD.MAPS_TOP = 30
UD.MAP_PIC = 140

local function pinClick(card)
  local m = card.m
  if not m then return end
  local ok, why = TCF:DeepdelvePin(m.seed)
  if ok then TCF:PlaySound("click")
  elseif why == "max" and TCF.Print then TCF:Print("Deepdelve: 2 maps can be pinned to a dive. Unpin one first.", true) end
  UD.RefreshMaps()
end

local function buildCard(page, i)
  local U = TCF.UI
  local card = U.Panel(page, UD.MAPCARD_W, UD.MAPCARD_H, 0.9)
  card.map = UD.MapWidget(card, UD.MAP_PIC); card.map:SetPoint("TOP", card, "TOP", 0, -6)
  card.pinGlow = card:CreateTexture(nil, "BACKGROUND", nil, 1); card.pinGlow:SetTexture(TCF.UI.PG.ART .. "glow")
  card.pinGlow:SetPoint("CENTER", card.map, "CENTER"); card.pinGlow:SetSize(UD.MAP_PIC * 1.4, UD.MAP_PIC * 1.4)
  if card.pinGlow.SetBlendMode then card.pinGlow:SetBlendMode("ADD") end
  card.pinGlow:SetVertexColor(1, 0.75, 0.35); card.pinGlow:SetAlpha(0.35); card.pinGlow:Hide()
  card.name = U.Text(card, "GameFontNormal", "", "CENTER"); card.name:SetPoint("TOP", card.map, "BOTTOM", 0, -2)
  card.name:SetWidth(UD.MAPCARD_W - 10)
  if card.name.SetWordWrap then card.name:SetWordWrap(false) end
  card.pips = {}
  for k = 1, 3 do
    local t = card:CreateTexture(nil, "ARTWORK"); t:SetTexture(UD.ART .. "map"); t:SetSize(14, 14)
    t:SetPoint("TOP", card.map, "BOTTOM", (k - 2) * 18, -20)
    card.pips[k] = t
  end
  card.hint = U.Text(card, "GameFontHighlightSmall", "", "CENTER"); card.hint:SetPoint("TOP", card.map, "BOTTOM", 0, -38)
  card.hint:SetWidth(UD.MAPCARD_W - 14)
  card.empty = U.Text(card, "GameFontDisable", "An empty slot in the map case", "CENTER"); card.empty:SetPoint("CENTER", card, "CENTER", 0, -40)
  card.empty:SetWidth(UD.MAPCARD_W - 20)
  card.pin = U.Button(card, "Pin to next dive", UD.MAPCARD_W - 24, 20, function() pinClick(card) end)
  card.pin:SetPoint("BOTTOM", card, "BOTTOM", 0, 8)
  U.Tip(card.pin, function(tt)
    tt:AddLine("Pin a map", 1, 0.82, 0)
    tt:AddLine("Up to 2 pinned maps go with your cat on its next dive and place their caches in that mine. They stay pinned until their cache is dug up.", 1, 1, 1, true)
  end)
  local hover = CreateFrame("Frame", nil, card); hover:SetAllPoints(card.map); hover:EnableMouse(true)
  U.Tip(hover, function(tt)
    if card.m then UD.MapTip(tt, card.m)
    else
      tt:AddLine("Map case", 1, 0.82, 0)
      tt:AddLine("Your cat can keep 5 maps. Map pieces come from bottles you reel in yourself, finished work orders, Treasure Bag chests, the notice board at the mine entrance and buried chests in the mine.", 1, 1, 1, true)
    end
  end)
  card.i = i
  return card
end

local function buildSetRow(parent, r)
  local U = TCF.UI
  local f = CreateFrame("Frame", nil, parent)
  f:SetSize(400, 26)
  f.icon = f:CreateTexture(nil, "ARTWORK"); f.icon:SetSize(22, 22); f.icon:SetPoint("LEFT", 0, 0); f.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
  local it = TCF.ITEMS and TCF.ITEMS[r.id]
  f.icon:SetTexture(icon(it and it.icon or "INV_Misc_Map_01"))
  f.name = U.Text(f, "GameFontHighlightSmall", r.name, "LEFT"); f.name:SetPoint("LEFT", f.icon, "RIGHT", 6, 0); f.name:SetWidth(170)
  if f.name.SetWordWrap then f.name:SetWordWrap(false) end
  f.need = U.Text(f, "GameFontDisableSmall", "", "LEFT"); f.need:SetPoint("LEFT", f.icon, "RIGHT", 180, 0); f.need:SetWidth(110)
  f.state = U.Text(f, "GameFontNormalSmall", "", "RIGHT"); f.state:SetPoint("RIGHT", f, "RIGHT", 0, 0); f.state:SetWidth(90)
  f.key = r.key
  f:EnableMouse(true)
  U.Tip(f, function(tt)
    for _, x in ipairs(TCF:DeepdelveTreasureRewards()) do
      if x.key == r.key then
        tt:AddLine(x.name, 1, 0.82, 0)
        tt:AddLine(string.format("A cosmetic for your cat's %s, for %s.", x.slot, x.how), 1, 1, 1, true)
        if x.owned then tt:AddLine("Your cat has it.", 0.6, 1, 0.6)
        elseif x.earned then tt:AddLine("Earned. It is given after your cat's next dive.", 0.6, 1, 0.6, true)
        else tt:AddLine("Not earned yet.", 0.8, 0.8, 0.8) end
      end
    end
  end)
  return f
end

local function buildMaps(v, page)
  local U = TCF.UI
  local DD = TCF.DD
  page.title = U.Text(page, "GameFontNormalLarge", "Treasure Maps", "LEFT"); page.title:SetPoint("TOPLEFT", page, "TOPLEFT", 4, -6)
  page.title:SetTextColor(1, 0.86, 0.45)
  page.sub = U.Text(page, "GameFontDisableSmall", "Three pieces make a map. Pin up to 2 to your next dive and dig up their Bloodsail Caches.", "LEFT")
  page.sub:SetPoint("TOPLEFT", page, "TOPLEFT", 150, -10); page.sub:SetWidth(470)
  if page.sub.SetWordWrap then page.sub:SetWordWrap(false) end
  page.today = U.Text(page, "GameFontNormalSmall", "", "RIGHT"); page.today:SetPoint("TOPRIGHT", page, "TOPRIGHT", -4, -10); page.today:SetWidth(220)
  local th = CreateFrame("Frame", nil, page); th:SetSize(220, 18); th:SetPoint("TOPRIGHT", page, "TOPRIGHT", -4, -6); th:EnableMouse(true)
  U.Tip(th, function(tt) UD.PiecesTip(tt) end)
  page.todayHover = th
  page.cards = {}
  for i = 1, DD.N.MAPS_MAX do page.cards[i] = buildCard(page, i) end
  -- the Treasure Hunter set
  local sp = U.Panel(page, 430, 168, 0.9)
  sp.title = U.Text(sp, "GameFontNormal", "Treasure Hunter set", "LEFT"); sp.title:SetPoint("TOPLEFT", 12, -10)
  sp.title:SetTextColor(1, 0.86, 0.45)
  sp.frags = U.Text(sp, "GameFontNormalSmall", "", "RIGHT"); sp.frags:SetPoint("TOPRIGHT", -12, -12); sp.frags:SetWidth(260)
  if sp.frags.SetWordWrap then sp.frags:SetWordWrap(false) end
  sp.bar = UD.Bar(sp, 406, 6, GOLDC); sp.bar:SetPoint("TOPLEFT", 12, -30)
  sp.rows = {}
  for i, r in ipairs(DD.TREASURE_SET) do
    local row = buildSetRow(sp, r)
    row:SetPoint("TOPLEFT", 12, -42 - (i - 1) * 28)
    sp.rows[i] = row
  end
  sp:EnableMouse(true)
  U.Tip(sp, function(tt)
    tt:AddLine("Map Fragments", 1, 0.82, 0)
    tt:AddLine("Every Bloodsail Cache your cat digs up gives Map Fragments: 1 for a Tattered Map up to 5 for a Pirate King's Map, and 1 more when your cat opens it with at least 30% of its lantern oil left.", 1, 1, 1, true)
    tt:AddLine("10, 25, 45 and 70 fragments earn the Treasure Hunter set.", 0.8, 0.8, 0.8, true)
  end)
  page.set = sp
  -- the Pirate King's trail
  local tp = U.Panel(page, 433, 168, 0.9)
  tp.title = U.Text(tp, "GameFontNormal", "The Pirate King's trail", "LEFT"); tp.title:SetPoint("TOPLEFT", 12, -10)
  tp.title:SetTextColor(1, 0.86, 0.45)
  tp.count = U.Text(tp, "GameFontNormalSmall", "", "RIGHT"); tp.count:SetPoint("TOPRIGHT", -12, -12)
  tp.steps = {}
  for i = 1, DD.N.PIRATE_STEPS do
    local f = CreateFrame("Frame", nil, tp); f:SetSize(400, 18); f:SetPoint("TOPLEFT", 12, -30 - (i - 1) * 19)
    f.t = U.Text(f, "GameFontHighlightSmall", "", "LEFT"); f.t:SetPoint("LEFT"); f.t:SetWidth(400)
    if f.t.SetWordWrap then f.t:SetWordWrap(false) end
    f.i = i
    f:EnableMouse(true)
    U.Tip(f, function(tt)
      local st = TCF:DeepdelveState()
      local s = DD.PIRATE_STORY[f.i]
      if st.pirate >= f.i then
        tt:AddLine(s[1], 1, 0.82, 0); tt:AddLine(s[2], 1, 1, 1, true); tt:AddLine(s[3], 1, 1, 1, true)
      else
        tt:AddLine("Still hidden", 1, 0.82, 0)
        tt:AddLine("Each Bloodsail Cache your cat digs up with a Pirate King's Map tells the next part of the story.", 1, 1, 1, true)
      end
    end)
    tp.steps[i] = f
  end
  tp.reward = U.Text(tp, "GameFontNormalSmall", "", "LEFT"); tp.reward:SetPoint("TOPLEFT", 12, -128); tp.reward:SetWidth(400)
  tp.later = U.Text(tp, "GameFontDisableSmall", "", "LEFT"); tp.later:SetPoint("TOPLEFT", 12, -146); tp.later:SetWidth(400)
  if tp.later.SetWordWrap then tp.later:SetWordWrap(false); tp.reward:SetWordWrap(false) end
  page.trail = tp
end

function UD.PiecesTip(tt)
  local N = TCF.DD.N
  tt:AddLine("Map pieces", 1, 0.82, 0)
  tt:AddLine(string.format("Your account finds up to %d map pieces a day, from every source and every cat together.", N.PIECES_DAY), 1, 1, 1, true)
  tt:AddLine("A Message in a Bottle you reel in yourself always holds one. A finished work order has a 15% chance, and a Treasure Bag chest 5% (Pouch) to 20% (Heroic Cache). Chests from caches never do.", 0.8, 0.8, 0.8, true)
  tt:AddLine("The notice board at the mine entrance has a free Tattered piece once a day, for the first cat to look. In the mine, buried miners' chests and bottles on the Fishing Hook hold pieces too.", 0.8, 0.8, 0.8, true)
  tt:AddLine(string.format("The day starts over in %s.", TCF.PG.Clock(TCF.PG.DayResetIn())), 0.7, 0.7, 0.7)
end

function UD.RefreshMaps()
  local v = UD.v
  local page = v and v.hubPages and v.hubPages.maps
  if not (page and page.cards) then return end
  local DD = TCF.DD
  local N = DD.N
  local st = TCF:DeepdelveState()
  setText(page.today, string.format("Map pieces today: %d of %d", N.PIECES_DAY - TCF:DeepdelvePiecesLeft(), N.PIECES_DAY))
  for i, card in ipairs(page.cards) do
    local m = st.maps[i]
    card.m = m
    UD.MapWidgetSet(card.map, m)
    if m then
      local t = DD.MAP_TIER_BY_KEY[m.tier]
      setText(card.name, t.name); card.name:SetTextColor(t.color[1], t.color[2], t.color[3])
      for k, p in ipairs(card.pips) do
        p:Show(); if p.SetDesaturated then p:SetDesaturated(k > m.pieces) end; p:SetAlpha(k <= m.pieces and 1 or 0.35)
      end
      setText(card.hint, DD.MapHint(m))
      card.hint:Show(); card.empty:Hide(); card.pin:Show()
      card.pin:SetText(m.pin and "Unpin" or "Pin to next dive")
      card.pinGlow:SetShown(m.pin and true or false)
    else
      setText(card.name, ""); setText(card.hint, "")
      for _, p in ipairs(card.pips) do p:Hide() end
      card.hint:Hide(); card.empty:Show(); card.pin:Hide(); card.pinGlow:Hide()
    end
  end
  -- the set
  local sp = page.set
  local nextR, need = TCF:DeepdelveNextTreasure()
  setText(sp.frags, nextR and string.format("%d Map Fragments, %d more for the next piece", st.frags, need)
    or string.format("%d Map Fragments, the whole set earned", st.frags))
  local prev = 0
  for _, r in ipairs(DD.TREASURE_SET) do if st.frags >= r.n then prev = r.n end end
  sp.bar:Set(nextR and (st.frags - prev) / max(1, nextR.n - prev) or 1)
  local rewards = {}
  for _, x in ipairs(TCF:DeepdelveTreasureRewards()) do rewards[x.key] = x end
  for _, row in ipairs(sp.rows) do
    local x = rewards[row.key]
    if x then
      setText(row.need, string.format("%d fragments", x.n))
      local word, col = "", GREY
      if UD.CabRewardWord then word, col = UD.CabRewardWord(x) end
      setText(row.state, word)
      row.state:SetTextColor(col[1], col[2], col[3])
      if row.icon.SetDesaturated then row.icon:SetDesaturated(not x.owned) end
      row.icon:SetAlpha((x.owned or x.earned) and 1 or 0.45)
    end
  end
  -- the trail
  local tp = page.trail
  setText(tp.count, string.format("%d of %d", st.pirate, N.PIRATE_STEPS))
  for i, f in ipairs(tp.steps) do
    local s = DD.PIRATE_STORY[i]
    if st.pirate >= i then setText(f.t, string.format("%d. %s", i, s[1])); f.t:SetTextColor(1, 0.85, 0.4)
    elseif st.pirate + 1 == i then setText(f.t, string.format("%d. Next: dig up a cache with a Pirate King's Map", i)); f.t:SetTextColor(0.85, 0.85, 0.85)
    else setText(f.t, string.format("%d. Still hidden", i)); f.t:SetTextColor(0.55, 0.55, 0.55) end
  end
  local parrot = rewards.parrot
  if parrot and parrot.earned then
    setText(tp.reward, string.format("The %s is your cat's, and the title \"%s\" is yours.", parrot.name, DD.PIRATE_TITLE))
    tp.reward:SetTextColor(0.6, 1, 0.6)
  else
    setText(tp.reward, string.format("The end of the trail: the %s and the title \"%s\".", DD.PIRATE_PARROT.name, DD.PIRATE_TITLE))
    tp.reward:SetTextColor(0.85, 0.85, 0.85)
  end
  setText(tp.later, DD.MapTierOpen("pirate") and "" or "Pirate King's Maps lead to the Magma Halls and the Molten Core, which open in a later update.")
end

local function layoutMaps(v, page, compact, colW)
  local W, H, G = UD.MAPCARD_W, UD.MAPCARD_H, UD.MAPCARD_GAP
  local width = compact and colW or UD.HUB_W
  page.sub:SetShown(not compact)
  local per = max(1, min(#page.cards, floor((width + G) / (W + G))))
  local rows = math.ceil(#page.cards / per)
  local x0 = floor((width - (per * W + (per - 1) * G)) / 2)
  for i, card in ipairs(page.cards) do
    local col, row = (i - 1) % per, floor((i - 1) / per)
    card:ClearAllPoints(); card:SetPoint("TOPLEFT", page, "TOPLEFT", x0 + col * (W + G), -(UD.MAPS_TOP + row * (H + G)))
  end
  local y = UD.MAPS_TOP + rows * (H + G)
  local sp, tp = page.set, page.trail
  sp:ClearAllPoints(); tp:ClearAllPoints()
  page.today:ClearAllPoints(); page.today:SetPoint("TOPRIGHT", page, "TOPLEFT", width - 4, -10)
  page.todayHover:ClearAllPoints(); page.todayHover:SetPoint("TOPRIGHT", page, "TOPLEFT", width - 4, -6)
  if compact then
    sp:SetWidth(width); tp:SetWidth(width)
    sp:SetPoint("TOPLEFT", page, "TOPLEFT", 0, -y)
    tp:SetPoint("TOPLEFT", page, "TOPLEFT", 0, -(y + sp:GetHeight() + G))
    page.colBottom = y + sp:GetHeight() + G + tp:GetHeight()
    return page.colBottom + 4
  end
  local half = floor((width - G) / 2)
  sp:SetWidth(half); tp:SetWidth(width - half - G)
  sp:SetPoint("TOPLEFT", page, "TOPLEFT", 0, -y)
  tp:SetPoint("TOPLEFT", page, "TOPLEFT", half + G, -y)
  page.colBottom = y + sp:GetHeight()
  return max(UD.HUB_H, page.colBottom)
end

local function renderMaps(v, page, e)
  page.t = (page.t or 0) + e
  local a = 0.28 + 0.12 * sin(page.t * 3)
  for _, card in ipairs(page.cards) do if card.pinGlow:IsShown() then card.pinGlow:SetAlpha(a) end end
end

UD.AddHubTab({ key = "maps", name = "Maps", order = 50,
  tip = "Your cat's treasure maps: pin them to a dive, and see the Treasure Hunter set and the Pirate King's trail.",
  build = buildMaps, refresh = function() UD.RefreshMaps() end, render = renderMaps, layout = layoutMaps })

---------------------------------------------------------------- the Hub's Dive tab: the notice board and the pinned maps
UD.BOARD = { x = 484, y = 172, w = 54, h = 46 }   -- the notice board on the 600 x 300 surface picture
function UD.BuildBoard(v, page)
  local U = TCF.UI
  local pic = page.pic
  local B = UD.BOARD
  local b = CreateFrame("Button", nil, pic)
  b:SetSize(B.w, B.h); b:SetPoint("CENTER", pic, "TOPLEFT", B.x, -B.y)
  level(b, pic, 16)
  local glow = b:CreateTexture(nil, "BACKGROUND"); glow:SetTexture(TCF.UI.PG.ART .. "glow"); glow:SetSize(76, 76); glow:SetPoint("CENTER", 0, 0)
  if glow.SetBlendMode then glow:SetBlendMode("ADD") end
  glow:SetVertexColor(1, 0.8, 0.4)
  local paper = b:CreateTexture(nil, "ARTWORK"); paper:SetTexture(UD.ART .. "map"); paper:SetSize(30, 30); paper:SetPoint("CENTER", 6, 0)
  if paper.SetRotation then paper:SetRotation(0.18) end
  local pin = b:CreateTexture(nil, "OVERLAY"); pin:SetColorTexture(0.85, 0.2, 0.2, 1); pin:SetSize(4, 4); pin:SetPoint("TOP", paper, "TOP", 0, -2)
  b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
  b.glow, b.paper, b.pinT = glow, paper, pin
  b:SetScript("OnClick", function() UD.BoardClick() end)
  U.Tip(b, function(tt) UD.BoardTip(tt) end)
  local acc = 0
  b:SetScript("OnUpdate", function(self, e)
    acc = acc + e
    if self.ready then self.glow:SetAlpha(0.35 + 0.25 * sin(acc * 3.2)) end
  end)
  page.board = b
  -- the maps pinned to the next dive, over the last dive's line
  local line = CreateFrame("Frame", nil, page.side)
  line:SetSize(230, 18); line:SetPoint("BOTTOMLEFT", page.side, "BOTTOMLEFT", 12, 92)
  line.icon = line:CreateTexture(nil, "ARTWORK"); line.icon:SetSize(16, 16); line.icon:SetPoint("LEFT", 0, 0); line.icon:SetTexture(UD.ART .. "map")
  line.t = U.Text(line, "GameFontHighlightSmall", "", "LEFT"); line.t:SetPoint("LEFT", line.icon, "RIGHT", 4, 0); line.t:SetWidth(208)
  if line.t.SetWordWrap then line.t:SetWordWrap(false) end
  line:EnableMouse(true)
  U.Tip(line, function(tt)
    local pins = TCF:DeepdelvePinned()
    tt:AddLine("Pinned maps", 1, 0.82, 0)
    if #pins == 0 then tt:AddLine("No map is pinned. Pin up to 2 on the Maps tab: their Bloodsail Caches are placed in your next dive's mine.", 1, 1, 1, true) end
    for _, m in ipairs(pins) do
      local t = TCF.DD.MAP_TIER_BY_KEY[m.tier]
      tt:AddLine(t.name, t.color[1], t.color[2], t.color[3])
      tt:AddLine(TCF.DD.MapHint(m), 1, 1, 1, true)
    end
  end)
  page.mapLine = line
end
function UD.RefreshBoard(v, page)
  local b = page and page.board
  if not b then return end
  local ready = TCF:DeepdelveBoardReady() and true or false
  if b.ready ~= ready then
    b.ready = ready
    b.glow:SetShown(ready); b.paper:SetShown(ready); b.pinT:SetShown(ready)
  end
  local line = page.mapLine
  local pins = TCF:DeepdelvePinned()
  local names = {}
  for _, m in ipairs(pins) do names[#names + 1] = TCF.DD.MAP_TIER_BY_KEY[m.tier].name end
  local st = TCF:DeepdelveState()
  if #names > 0 then setText(line.t, "Pinned: " .. table.concat(names, ", "))
  elseif #st.maps > 0 then setText(line.t, "No map pinned: see the Maps tab")
  else setText(line.t, "") end
  -- (a long start list in the full window's column needs the room: the line steps aside)
  local rows = 0
  for _, sb in ipairs(page.starts or {}) do if sb:IsShown() then rows = rows + 1 end end
  local crowded = (page.startX or 0) < 100 and -(page.startY or 0) + rows * 26 > UD.HUB_H - 114
  line:SetShown((#names > 0 or #st.maps > 0) and not crowded)
end
function UD.BoardTip(tt)
  local ok, why = TCF:DeepdelveBoardReady()
  tt:AddLine("Notice board", 1, 0.82, 0)
  tt:AddLine("Prospector Ironband pins a scrap of a treasure map here every day: a free Tattered Map piece for the first cat on your account to take it.", 1, 1, 1, true)
  if ok then tt:AddLine("A map piece is waiting. Click to take it.", 0.6, 1, 0.6, true)
  elseif why == "taken" then tt:AddLine(string.format("Today's piece is taken. A new one in %s.", TCF.PG.Clock(TCF.PG.DayResetIn())), 0.8, 0.8, 0.8, true)
  else tt:AddLine("Your map case is full for today.", 0.8, 0.8, 0.8, true) end
end
function UD.BoardClick()
  local v = UD.v
  local m, why = TCF:DeepdelveBoardPiece()
  if m then
    TCF:PlaySound("loot")
    local page = v and v.hubPages and v.hubPages.dive
    if page and page.P then page.P:Emit(UD.BOARD.x, UD.BOARD.y, 10, "sparkle", { color = PARCH }) end
  elseif TCF.Print then
    TCF:Print(why == "taken" and "Deepdelve: today's piece on the notice board is taken. Come back tomorrow." or "Deepdelve: your map case is full for today.", true)
  end
  if v and v.hubPages and v.hubPages.dive then UD.RefreshBoard(v, v.hubPages.dive) end
  return m
end

local buildKitBar = UD.BuildKitBar
function UD.BuildKitBar(v, page)
  local bar = buildKitBar and buildKitBar(v, page)
  UD.BuildBoard(v, page)
  return bar
end
local refreshKitBar = UD.RefreshKitBar
function UD.RefreshKitBar(v, page)
  if refreshKitBar then refreshKitBar(v, page) end
  UD.RefreshBoard(v, page)
end

---------------------------------------------------------------- in a dive: the treasure plaque
UD.PLAQUE_W, UD.PLAQUE_H = 214, 52
local function plaqueButton(parent, size)
  local U = TCF.UI
  local b = CreateFrame("Button", nil, parent)
  b:SetSize(size, size)
  local well = b:CreateTexture(nil, "BACKGROUND"); well:SetAllPoints(); well:SetColorTexture(0.1, 0.07, 0.05, 0.95)
  b.icon = b:CreateTexture(nil, "ARTWORK"); b.icon:SetPoint("TOPLEFT", 1, -1); b.icon:SetPoint("BOTTOMRIGHT", -1, 1)
  b.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
  b.armedT = b:CreateTexture(nil, "OVERLAY"); b.armedT:SetAllPoints(); b.armedT:SetColorTexture(1, 0.8, 0.3, 0.45); b.armedT:Hide()
  b.n = U.Text(b, "NumberFontNormalSmall", "", "RIGHT"); b.n:SetPoint("BOTTOMRIGHT", 0, 1)
  b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
  return b
end
function UD.BuildPlaque(v)
  local U = TCF.UI
  local p = CreateFrame("Frame", nil, v.fieldHolder)
  p:SetSize(UD.PLAQUE_W, UD.PLAQUE_H); p:SetPoint("TOPRIGHT", v.field, "TOPRIGHT", -6, -6)
  level(p, v.field, 20)
  local bg = p:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.1, 0.07, 0.045, 0.86)
  local edge = p:CreateTexture(nil, "BORDER"); edge:SetPoint("BOTTOMLEFT"); edge:SetPoint("BOTTOMRIGHT"); edge:SetHeight(2)
  edge:SetColorTexture(0.55, 0.38, 0.2, 1)
  -- the pinned maps: click to read
  p.maps = {}
  for i = 1, 2 do
    local b = CreateFrame("Button", nil, p)
    b:SetSize(28, 28); b:SetPoint("TOPLEFT", 6 + (i - 1) * 32, -4)
    b.t = b:CreateTexture(nil, "ARTWORK"); b.t:SetAllPoints(); b.t:SetTexture(UD.ART .. "map")
    b.x = b:CreateTexture(nil, "OVERLAY"); b.x:SetTexture(UD.ART .. "xmark"); b.x:SetSize(14, 14); b.x:SetPoint("CENTER", 1, -2); b.x:Hide()
    b.done = b:CreateTexture(nil, "OVERLAY", nil, 2); b.done:SetColorTexture(0, 0, 0, 0.55); b.done:SetAllPoints(); b.done:Hide()
    b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    b.i = i
    b:SetScript("OnClick", function() UD.ReadMap(true) end)
    U.Tip(b, function(tt) UD.PlaqueMapTip(tt, b.i) end)
    p.maps[i] = b
  end
  p.read = U.Text(p, "GameFontDisableSmall", "Read", "CENTER"); p.read:SetPoint("TOPLEFT", 6, -34); p.read:SetWidth(60)
  -- the dowsing meter
  p.word = U.Text(p, "GameFontNormalSmall", "", "LEFT"); p.word:SetPoint("TOPLEFT", 72, -6); p.word:SetWidth(84)
  if p.word.SetWordWrap then p.word:SetWordWrap(false) end
  p.meter = UD.Bar(p, 80, 8, { 0.3, 0.55, 1 }); p.meter:SetPoint("TOPLEFT", 72, -24)
  p.mark = p:CreateTexture(nil, "OVERLAY"); p.mark:SetColorTexture(1, 1, 1, 0.9); p.mark:SetSize(2, 14)
  local mh = CreateFrame("Frame", nil, p); mh:SetSize(84, 34); mh:SetPoint("TOPLEFT", 70, -4); mh:EnableMouse(true)
  U.Tip(mh, function(tt) UD.DowseTip(tt) end)
  -- the Dowsing Sprig and Flash Powder (a Herbalism cat's)
  p.sprig = plaqueButton(p, 24); p.sprig:SetPoint("TOPRIGHT", -34, -6); p.sprig.icon:SetTexture(icon(UD.SPRIG_ICON))
  p.sprig:SetScript("OnClick", function() UD.UseMapTool("sprig") end)
  U.Tip(p.sprig, function(tt) UD.MapToolTip(tt, "sprig") end)
  p.flash = plaqueButton(p, 24); p.flash:SetPoint("TOPRIGHT", -6, -6); p.flash.icon:SetTexture(icon(UD.FLASH_ICON))
  p.flash:SetScript("OnClick", function() UD.UseMapTool("flash") end)
  U.Tip(p.flash, function(tt) UD.MapToolTip(tt, "flash") end)
  p.tools = U.Text(p, "GameFontDisableSmall", "", "RIGHT"); p.tools:SetPoint("TOPRIGHT", -6, -34); p.tools:SetWidth(52)
  p:Hide()
  v.plaque = p
  return p
end

function UD.RefreshPlaque(v)
  local p = v and v.plaque
  if not p then return end
  local d = v.d
  local show = d and not d.done and d.maps and #d.maps > 0 and not v.ending
  if not show then if p:IsShown() then p:Hide() end; return end
  if not p:IsShown() then p:Show() end
  for i, b in ipairs(p.maps) do
    local m = d.maps[i]
    if m then
      b:Show()
      b.x:SetShown(m.pieces >= 3)
      b.done:SetShown(m.found and true or false)
    else b:Hide() end
  end
  local heat = d:Dowse()
  if heat then
    setText(p.word, TCF.DD.HeatWord(heat))
    local r, g, bl = UD.HeatColor(heat)
    p.word:SetTextColor(r, g, bl)
    p.meter:Set(heat)
    p.meter.fill:SetColorTexture(r, g, bl, 1); p.meter.cur = nil
    p.mark:ClearAllPoints(); p.mark:SetPoint("CENTER", p.meter, "LEFT", 80 * heat, 0); p.mark:Show()
  else
    setText(p.word, d:MapsLeft() > 0 and "Out of range" or "Cache found")
    p.word:SetTextColor(0.7, 0.7, 0.7)
    p.meter:Set(0); p.mark:Hide()
  end
  local herb = (d.lo.sprig or 0) > 0 or (d.lo.flash or 0) > 0
  p.sprig:SetShown(herb); p.flash:SetShown(herb)
  if herb then
    setText(p.sprig.n, tostring(d.sprigN or 0)); setText(p.flash.n, tostring(d.flashN or 0))
    if p.sprig.icon.SetDesaturated then
      p.sprig.icon:SetDesaturated((d.sprigN or 0) <= 0 and (d.sprigT or 0) <= 0)
      p.flash.icon:SetDesaturated((d.flashN or 0) <= 0)
    end
    p.sprig.armedT:SetShown((d.sprigT or 0) > 0)
    p.flash.armedT:SetShown(d.tool == "flash")
    setText(p.tools, (d.sprigT or 0) > 0 and string.format("%d s", math.ceil(d.sprigT)) or "")
  else setText(p.tools, "") end
end

function UD.UseMapTool(key)
  local v = UD.v
  local d = v and v.d
  if not d or d.done or v.ending then return false end
  local ok
  if key == "flash" then ok = d:Arm("flash") ~= nil else ok = d:UseKit("sprig") end
  if d.events and #d.events > 0 then UD.HandleEvents(d:PopEvents()) end
  UD.RefreshPlaque(v)
  return ok
end

function UD.PlaqueMapTip(tt, i)
  local v = UD.v
  local d = v and v.d
  local m = d and d.maps and d.maps[i]
  if not m then return end
  local t = TCF.DD.MAP_TIER_BY_KEY[m.tier]
  tt:AddLine(t.name, 1, 0.82, 0)
  if m.found then tt:AddLine("Its cache is dug up. The loot is in your Lockbox.", 0.6, 1, 0.6, true); return end
  tt:AddLine(TCF.DD.MapHint(m), 1, 1, 1, true)
  tt:AddLine("Click to read your maps. The lantern waits while you read.", 0.6, 0.8, 1, true)
end
function UD.DowseTip(tt)
  local N = TCF.DD.N
  tt:AddLine("Dowsing meter", 1, 0.82, 0)
  tt:AddLine("Inside a pinned map's band (its biome with 1 piece, its 12 rows with more) the meter reads how close the cache is: cold far away, burning hot right next to it.", 1, 1, 1, true)
  tt:AddLine(string.format("A Bloodsail Cache takes %d hits to break the lock, whatever your pickaxe.", N.CACHE_HITS), 0.8, 0.8, 0.8, true)
end
function UD.MapToolTip(tt, key)
  local v = UD.v
  local d = v and v.d
  local N = TCF.DD.N
  if key == "sprig" then
    tt:AddLine("Dowsing Sprig", 1, 0.82, 0)
    tt:AddLine(string.format("Herbalism: click to raise the sprig for %d seconds. While it is up it twitches when you hover over a cache's row or column.", N.SPRIG_T), 1, 1, 1, true)
    tt:AddLine(string.format("%d uses a dive with a pinned map. %d left.", N.SPRIG_USES, d and d.sprigN or 0), 0.8, 0.8, 0.8)
  else
    tt:AddLine("Flash Powder", 1, 0.82, 0)
    tt:AddLine("Herbalism, from your Alchemy: click here, then a cell. A puff of powder shows how hot the 3 x 3 cells around it are for the rest of the dive: blue is cold, red is hot.", 1, 1, 1, true)
    tt:AddLine(string.format("%d uses a dive with a pinned map. %d left.", N.FLASH_USES, d and d.flashN or 0), 0.8, 0.8, 0.8)
  end
end

---------------------------------------------------------------- reading a map (the dive waits)
function UD.BuildReader(v)
  local U = TCF.UI
  local O = TCF.UI.PG.Overlay(v.diveRoot, { w = 470, h = 330, title = "Your treasure maps", level = 88,
    onClose = function() UD.ReaderClosed() end })
  O.boxScale = v.fs or 1
  local c = O.content
  O.maps = {}
  for i = 1, 2 do
    local w = UD.MapWidget(c, 200); w:SetPoint("TOPLEFT", c, "TOPLEFT", 14 + (i - 1) * 222, -2)
    w.name = U.Text(c, "GameFontNormal", "", "CENTER"); w.name:SetPoint("TOP", w, "BOTTOM", 0, -2); w.name:SetWidth(210)
    w.hint = U.Text(c, "GameFontHighlightSmall", "", "CENTER"); w.hint:SetPoint("TOP", w.name, "BOTTOM", 0, -2); w.hint:SetWidth(210)
    O.maps[i] = w
  end
  O.close = U.Button(c, "Back to digging", 150, 24, function() UD.ReadMap(false) end)
  O.close:SetPoint("BOTTOM", c, "BOTTOM", 0, 4)
  v.reader = O
  return O
end
function UD.ReadMap(on)
  local v = UD.v
  local d = v and v.d
  if not v or not v.reader then return false end
  if on then
    if not d or d.done or v.ending or v.blocked then return false end
    v.blocked, v.reading = true, true
    d:Pause(true)
    for i, w in ipairs(v.reader.maps) do
      local m = d.maps[i]
      w:SetShown(m ~= nil); w.name:SetShown(m ~= nil); w.hint:SetShown(m ~= nil)
      if m then
        UD.MapWidgetSet(w, m)
        local t = TCF.DD.MAP_TIER_BY_KEY[m.tier]
        setText(w.name, t.name)
        setText(w.hint, m.found and "Its cache is dug up." or TCF.DD.MapHint(m))
      end
    end
    v.reader.boxScale = v.fs or 1
    v.reader:Open()
    TCF:PlaySound("click")
    return true
  end
  v.reader:Close()
  return true
end
function UD.ReaderClosed()
  local v = UD.v
  if not v then return end
  if v.reading then
    v.reading, v.blocked = nil, nil
    if v.d and not v.d.done and v.mode == "dive" then v.d:Pause(false) end
  end
end

---------------------------------------------------------------- the side panel's depth gauge: map bands and X marks
function UD.BuildGaugeMaps(v)
  local p = v.panel
  if not p or p.mapBands then return end
  p.mapBands, p.mapXs = {}, {}
  for i = 1, 2 do
    local b = p:CreateTexture(nil, "OVERLAY", nil, 1); b:SetColorTexture(0.95, 0.72, 0.35, 0.55); b:SetWidth(10); b:Hide()
    p.mapBands[i] = b
    local x = p:CreateTexture(nil, "OVERLAY", nil, 3); x:SetTexture(UD.ART .. "xmark"); x:SetSize(14, 14); x:Hide()
    p.mapXs[i] = x
  end
end
function UD.RefreshGaugeMaps(v)
  local p = v and v.panel
  if not (p and p.mapBands and p:IsShown()) then return end
  local d = v.d
  local rows = TCF.DD.ROWS - 1
  for i = 1, 2 do
    local m = d and d.maps and d.maps[i]
    local band, x = p.mapBands[i], p.mapXs[i]
    if m and not m.found then
      if m.pieces >= 3 then
        band:Hide()
        x:ClearAllPoints(); x:SetPoint("CENTER", p, "TOPLEFT", 29, -(24 + 392 * m.r / rows)); x:Show()
      else
        local lo, hi = TCF.DD.MapBand(m, m)
        local y0, y1 = 24 + 392 * lo / rows, 24 + 392 * hi / rows
        band:ClearAllPoints(); band:SetPoint("TOPLEFT", p, "TOPLEFT", 24, -y0); band:SetHeight(max(3, y1 - y0)); band:Show()
        x:Hide()
      end
    else band:Hide(); x:Hide() end
  end
end

---------------------------------------------------------------- in the mine: the X, the band's edges, Flash Powder, the sprig
function UD.BuildMapWorld(v)
  local fx = v.gridFx
  if not fx or v.mapX then return end
  v.mapX, v.mapEdge, v.flashTex = {}, {}, {}
  for i = 1, 2 do
    local x = fx:CreateTexture(nil, "ARTWORK", nil, 6); x:SetTexture(UD.ART .. "xmark"); x:SetSize(30, 30); x:SetAlpha(0.75); x:Hide()
    v.mapX[i] = x
  end
  for i = 1, 4 do
    local t = fx:CreateTexture(nil, "ARTWORK", nil, 5); t:SetColorTexture(PARCH[1], PARCH[2], PARCH[3], 0.35); t:SetHeight(2); t:Hide()
    v.mapEdge[i] = t
  end
  for i = 1, FLASH_N do
    local t = fx:CreateTexture(nil, "ARTWORK", nil, 3); t:SetSize(CELL - 6, CELL - 6); t:SetColorTexture(1, 1, 1, 1); t:SetAlpha(0.3); t:Hide()
    v.flashTex[i] = t
  end
  local s = fx:CreateTexture(nil, "OVERLAY", nil, 4); s:SetTexture(icon(UD.SPRIG_ICON)); s:SetSize(22, 22); s:SetTexCoord(0.08, 0.92, 0.08, 0.92); s:Hide()
  v.sprigTex = s
end
function UD.ClearMapWorld(v)
  for _, t in ipairs(v.mapX or {}) do t:Hide() end
  for _, t in ipairs(v.mapEdge or {}) do t:Hide() end
  for _, t in ipairs(v.flashTex or {}) do t:Hide() end
  if v.sprigTex then v.sprigTex:Hide(); v.sprigTex.on = false end
end
local function onScreen(r, base) return r - base >= -1 and r - base <= SROWS end
local EDGES = { 0, 0 }
function UD.RenderMapWorld(d, e, base)
  local v = UD.v
  if not v.mapX then return end
  local grid = v.grid
  local t = v.t or 0
  local nx, ne = 0, 0
  for _, m in ipairs(d.maps or {}) do
    if not m.found and TCF.DD.BiomeOpen(m.b) then
      if m.pieces >= 3 then
        if onScreen(m.r, base) and nx < 2 then
          nx = nx + 1
          local x = v.mapX[nx]
          x:ClearAllPoints(); x:SetPoint("CENTER", grid, "TOPLEFT", m.xc * CELL + CELL / 2, -(m.r - base) * CELL - CELL / 2)
          x:SetAlpha(0.6 + 0.2 * sin(t * 2.5)); x:Show()
        end
      elseif m.pieces == 2 then
        EDGES[1], EDGES[2] = m.lo, m.hi + 1
        for k = 1, 2 do
          local row = EDGES[k]
          if onScreen(row, base) and ne < 4 then
            ne = ne + 1
            local l = v.mapEdge[ne]
            local left = m.side == "left"
            l:ClearAllPoints()
            l:SetPoint("TOPLEFT", grid, "TOPLEFT", left and CELL or 8 * CELL, -(row - base) * CELL)
            l:SetWidth(left and 7 * CELL or 8 * CELL); l:Show()
          end
        end
      end
    end
  end
  for i = nx + 1, 2 do v.mapX[i]:Hide() end
  for i = ne + 1, 4 do v.mapEdge[i]:Hide() end
  -- Flash Powder's heat squares
  local k = 0
  for _, f in ipairs(d.flashes or {}) do
    if k < FLASH_N and onScreen(f.r, base) then
      k = k + 1
      local sq = v.flashTex[k]
      if sq.heat ~= f.heat then
        sq.heat = f.heat
        local r, g, b = UD.HeatColor(f.heat)
        sq:SetColorTexture(r, g, b, 1)
      end
      sq:ClearAllPoints(); sq:SetPoint("CENTER", grid, "TOPLEFT", f.c * CELL + CELL / 2, -(f.r - base) * CELL - CELL / 2)
      sq:SetAlpha(0.22 + 0.06 * sin(t * 2 + f.c)); sq:Show()
    end
  end
  for i = k + 1, FLASH_N do v.flashTex[i]:Hide() end
  -- the sprig twitches over a cache's row or column
  local h, s = v.hoverCell, v.sprigTex
  local show = false
  if s and h and (d.sprigT or 0) > 0 and onScreen(h.r, base) and d:SprigAt(h.r, h.c) then
    show = true
    s:ClearAllPoints(); s:SetPoint("CENTER", grid, "TOPLEFT", h.c * CELL + CELL - 6 + 2 * sin(t * 30), -(h.r - base) * CELL - 8)
    if s.SetRotation then s:SetRotation(0.35 * sin(t * 24)) end
  end
  if s and s.on ~= show then s.on = show; s:SetShown(show) end
end

---------------------------------------------------------------- hooks into the scene
local buildWorld = UD.BuildWorld
function UD.BuildWorld(v)
  if buildWorld then buildWorld(v) end
  UD.BuildMapWorld(v)
  UD.BuildPlaque(v)
end
local clearWorld = UD.ClearWorld
function UD.ClearWorld(v)
  if clearWorld then clearWorld(v) end
  UD.ClearMapWorld(v)
end
local renderWorld = UD.RenderWorld
function UD.RenderWorld(d, e, base)
  if renderWorld then renderWorld(d, e, base) end
  UD.RenderMapWorld(d, e, base)
end
local buildPanel = UD.BuildPanel
function UD.BuildPanel(v)
  local p = buildPanel(v)
  UD.BuildGaugeMaps(v)
  return p
end
local refreshPanel = UD.RefreshPanel
function UD.RefreshPanel()
  refreshPanel()
  local v = UD.v
  if v and v.d then UD.RefreshPlaque(v); UD.RefreshGaugeMaps(v) end
end
local buildConfirm = UD.BuildConfirm
function UD.BuildConfirm(v)
  local O = buildConfirm(v)
  UD.BuildReader(v)
  return O
end
local layout = UD.Layout
function UD.Layout(view, mode, k)
  layout(view, mode, k)
  local v = UD.v
  if v and v.reader then v.reader.boxScale = v.fs or 1 end
end
local attach = UD.Attach
function UD.Attach(d)
  attach(d)
  local v = UD.v
  if v and v.reader and v.reader:IsShown() then v.reader:Hide(); v.reading, v.blocked = nil, nil end
  if v then UD.RefreshPlaque(v) end
end
-- the status strip while Flash Powder is armed or the sprig is up
local hintLine = UD.HintLine
function UD.HintLine(d)
  if d and d.geo then return hintLine(d) end
  if d and not d.done and d.tool == "flash" then return "Click a cell to throw Flash Powder: the 3 x 3 cells around it show how hot the cache is. Click the button again to put it away." end
  if d and not d.done and (d.sprigT or 0) > 0 then return "The Dowsing Sprig is up: hover over the mine. It twitches over a cache's row or column." end
  return hintLine(d)
end

---------------------------------------------------------------- the events
local ON = UD.ON or {}
UD.ON = ON
local COIN = { power = 0.9 }
ON.cache = function(v, d, ev)
  local DD = TCF.DD
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 1, "ring", { color = GOLDC })
  v.P:Emit(x, y, 18, "coins", COIN)
  v.P:Emit(x, y, 14, "sparkle", { color = { 1, 0.9, 0.5 } })
  local t = DD.MAP_TIER_BY_KEY[ev.tier]
  v.B:Play(DD.CACHE_NAME, t and ("The treasure of your " .. t.name) or "Pirate treasure", GOLDC)
  UD.Float("+" .. fmt(ev.glim) .. " Glimmer", ev.r, ev.c, GOLDC, true)
  local fx, fy = UD.FieldToRoot(x, y)
  local tx, ty = UD.LockboxTarget()
  UD.Fly(icon("INV_Misc_Coin_02"), fx, fy, tx, ty, function() UD.Bounce("lockbox") end)
  if v.cat and v.cat.SetFaceFor then v.cat:SetFaceFor("sparkle", 3) end
  UD.Kick(UD.SHAKE.small, 0.25)
  v.dirty = true
  sound("rare")
  UD.RefreshPlaque(v)
end
ON.chest = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 10, "coins", { power = 0.6 })
  v.P:Emit(x, y, 4, "embers")
  UD.Float(string.format("+%s Glimmer, +%d s oil", fmt(ev.glim), ev.candle or 0), ev.r, ev.c, GOLDC, true)
  if ev.piece then UD.Float("A map piece", ev.r - 1, ev.c, PARCH, true) end
  if UD.Bounce then UD.Bounce("oil") end
  if v.cat and v.cat.SetFaceFor then v.cat:SetFaceFor("happy", 1.5) end
  v.dirty = true
  sound("loot")
end
ON.bottle = function(v, d, ev)
  UD.Float("A Message in a Bottle", ev.r, ev.c, PARCH, true)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 8, "sparkle", { color = PARCH })
  sound("rare")
end
ON.sprig = function(v, d, ev)
  UD.Float("The Dowsing Sprig is up", d.cat.r, d.cat.c, { 0.6, 1, 0.6 })
  UD.RefreshPlaque(v)
  sound("click")
end
ON.flash = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 12, "dust", { color = { 1, 0.95, 0.8 } })
  v.P:Emit(x, y, 1, "ring", { color = { 1, 1, 0.9 } })
  local best = 0
  for _, c in ipairs(ev.cells or {}) do best = max(best, c.heat or 0) end
  UD.Float(TCF.DD.HeatWord(best), ev.r, ev.c, { UD.HeatColor(best) }, true)
  UD.RefreshPlaque(v)
  sound("click")
end
ON.noFlash = function(v, d, ev) UD.Float("Throw it at a cell in the mine", d.cat.r, d.cat.c, GREY); UD.RefreshPlaque(v) end
local onArm = ON.arm
ON.arm = function(v, d, ev)
  if ev.tool == "flash" then UD.Float("Click a cell to throw the powder", d.cat.r, d.cat.c, { 1, 0.95, 0.8 }); UD.RefreshPlaque(v); return end
  if onArm then onArm(v, d, ev) end
  UD.RefreshPlaque(v)
end
local onEmpty = ON.kitEmpty
ON.kitEmpty = function(v, d, ev)
  if ev.tool == "sprig" then UD.Float("The sprig is used up", d.cat.r, d.cat.c, GREY); return end
  if ev.tool == "flash" then UD.Float("No Flash Powder left", d.cat.r, d.cat.c, GREY); return end
  if onEmpty then onEmpty(v, d, ev) end
end

---------------------------------------------------------------- the Dive Report
-- caches and chests are Lockbox Glimmer: they join the Lockbox row (or get one)
local showReport = UD.ShowReport
function UD.ShowReport(rep)
  showReport(rep)
  local v = UD.v
  local f = v and v.report
  local res = rep and rep.result
  if not (f and f.rows and res) then return end
  local extra = (res.cacheGlim or 0) + (res.chestGlim or 0)
  if extra <= 0 then return end
  local rows = {}
  for _, r in ipairs(f.rows) do
    if (r.l.cache or "") ~= "" then rows[#rows + 1] = { r.l.cache, r.r.cache or "" } end
  end
  local merged = false
  for _, e in ipairs(rows) do
    if not merged and (e[1]:find("Lockbox", 1, true) or e[1]:find("^Sent up")) then
      local n = tonumber((tostring(e[2]):gsub(",", ""))) or 0
      e[2] = fmt(n + extra)
      if not e[1]:find("caches", 1, true) and #e[1] <= 26 then e[1] = e[1] .. " and caches" end
      merged = true
    end
  end
  if not merged then table.insert(rows, min(2, #rows + 1), { "Caches and buried chests", fmt(extra) }) end
  for i, r in ipairs(f.rows) do
    local e = rows[i]
    setText(r.l, e and e[1] or ""); setText(r.r, e and e[2] or "")
  end
end

-- the report's line for caches and map pieces: "Bloodsail Cache: 2 Map Fragments, a Cat Treat Pouch,
-- Black Diamond. 1 map piece" (a line of its own when one is free, else joined to the shortest that fits)
function UD.MapHomeLine(rep)
  if not rep then return nil end
  local parts = {}
  for _, c in ipairs(rep.caches or {}) do
    local bits = { string.format("%d Map %s", c.frags or 0, (c.frags or 0) == 1 and "Fragment" or "Fragments") }
    local t = TCF.DD.MAP_TIER_BY_KEY[c.tier]
    if c.chest == "chest" and t then bits[#bits + 1] = UD.ChestName(t.chest)
    elseif c.chest == "pouch" then bits[#bits + 1] = "a Pouch" end
    for _, r in ipairs(c.finds or {}) do bits[#bits + 1] = r.name or r.key end
    parts[#parts + 1] = "Bloodsail Cache: " .. table.concat(bits, ", ")
  end
  local n = #(rep.pieces or {})
  if n > 0 then parts[#parts + 1] = n == 1 and "1 map piece" or string.format("%d map pieces", n)
  elseif (rep.piecesLost or 0) > 0 then parts[#parts + 1] = "Map case full for today" end
  if #parts == 0 then return nil end
  return table.concat(parts, ". ")
end
local homeLines = UD.HomeLines
function UD.HomeLines(rep)
  local out = homeLines(rep)
  local line = UD.MapHomeLine(rep)
  if not line then return out end
  if UD.TextLen(line) > UD.REPORT_CHARS then line = line:sub(1, UD.REPORT_CHARS - 4) .. "..." end
  if #out < UD.REPORT_LINES then out[#out + 1] = line; return out end
  local best
  for i, l in ipairs(out) do
    if UD.TextLen(l) + 2 + UD.TextLen(line) <= UD.REPORT_CHARS and (not best or UD.TextLen(l) < UD.TextLen(out[best])) then best = i end
  end
  if best then out[best] = out[best] .. ". " .. line else out[#out] = line end
  return out
end

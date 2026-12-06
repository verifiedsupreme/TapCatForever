-- TapCatForever: Deepdelve's Drills tab on the Hub (1.8.0, milestone M7, design 5.6 and 5.10).
--   the rig: a Venture Co. drill rig chugging in a cut-away of the deepest biome with a lift stop, and
--     the drill cart beside it, bobbing and piled with ore while it holds a haul. Collect unloads it
--     (Glimmer coins and ore chips burst out of the cart, and the haul floats up)
--   the numbers: your best rate, the drill's share and where it comes from, Glimmer and ore a minute and
--     a day, the cart's 24 hours and when it is full
--   the Drill Rig and Mine Cart Track, to buy here too (the Upgrades tab has them as well)
-- The Dive tab's surface shows the rig and its cart once a Drill Rig is bought: a click on the cart
-- collects. The Professions button glows and says "Drill haul ready" when an hour's haul or a full cart
-- waits. DeepdelveDrills.lua decides everything; this file only shows it.
--   full window: the cut-away on the left (400 x 300), the numbers and the two cards on the right;
--   compact: one column
local ADDON, TCF = ...
local floor, min, max, sin = math.floor, math.min, math.max, math.sin

TCF.UI = TCF.UI or {}
local UD = TCF.UI.DD or {}
TCF.UI.DD = UD

local function fmt(n) return TCF.Commas(floor((n or 0) + 0.5)) end
local function setText(fs, t) if fs.cache ~= t then fs.cache = t; fs:SetText(t) end end
local function pct(f) return string.format("%.2f%%", (f or 0) * 100) end

UD.DRILL_PIC_W, UD.DRILL_PIC_H = 400, 300
UD.DRILL_LINES = 7
UD.DRILL_CARD_H = 64

-- drill.tga: two 128 px frames side by side
local function drillFrame(t, f)
  if f == 1 then t:SetTexCoord(0.5, 1, 0, 1) else t:SetTexCoord(0, 0.5, 0, 1) end
end

-- the numbers' lines
function UD.DrillLines(info)
  local DD = TCF.DD
  local out = {}
  local function add(s) out[#out + 1] = s end
  if info.ref > 0 then add(string.format("Your best: %s Glimmer a minute (your 3 best dives this run)", fmt(info.ref)))
  else add("Your best: no dive of 90 seconds or more this run yet") end
  if info.drill <= 0 then
    add("No Drill Rig yet. Buy one below to start digging while you are away.")
  else
    local p = info.parts
    add(string.format("Drill share: %s (rig %s, track %s, Steady Drill %s, Foremen %s)", pct(info.share), pct(p.drill), pct(p.track),
      pct(p.steady), pct(p.foremen)))
    add(string.format("It digs %s Glimmer a minute, %s a day", string.format("%.1f", info.perMin), fmt(info.perDay)))
    if info.ore then
      add(string.format("Ore: %s from %s, about %s a day", info.ore.name, DD.BiomeInText(DD.BIOMES[info.oreBiome]), fmt(info.oreDay)))
    end
  end
  if info.full then add("The cart is full. Collect it so the drill keeps digging.")
  elseif info.fullIn then add(string.format("The cart holds 24 hours: %s Glimmer. Full in %s", fmt(info.cap), TCF.PG.Clock(info.fullIn)))
  else add("The cart holds 24 hours of digging.") end
  return out
end

-- the haul's report line
function UD.HaulLine(h)
  if not h then return "The cart is empty." end
  local parts = { fmt(h.glim) .. " Glimmer" }
  for _, e in ipairs(h.ore or {}) do parts[#parts + 1] = string.format("%s %s", fmt(e.n), e.ore.name) end
  local s = "Collected " .. table.concat(parts, ", ")
  if (h.leftN or 0) > 0 then s = s .. string.format(". %d blocks past today's ore limit stayed in the rock", h.leftN) end
  return s .. "."
end

-- collects the cart: the burst over the cart, the floats and the line. page: { P, F, cartX, cartY, line }
-- (the Drills tab's page, or the Dive tab's cart effects)
function UD.CollectDrill(page)
  local h = TCF:DeepdelveCollect()
  if page and page.line then setText(page.line, UD.HaulLine(h)) end
  if h then
    TCF:PlaySound("loot")
    if page and page.P then
      local x, y = page.cartX or 300, page.cartY or 230
      page.P:Emit(x, y, 14, "coins")
      page.P:Emit(x, y, 10, "chips", { color = { 0.6, 0.45, 0.4 }, spread = 2.4 })
      if page.F then
        if (h.glim or 0) > 0 then page.F:Add("+" .. fmt(h.glim) .. " Glimmer", x, y - 30, { 1, 0.85, 0.3 }, true) end
        for i, e in ipairs(h.ore or {}) do
          if i > 2 then break end
          page.F:Add(string.format("+%s %s", fmt(e.n), e.ore.name), x, y + 4 + 22 * (i - 1), { 0.85, 0.8, 0.7 })
        end
      end
    end
    if TCF.MarkDirty then TCF:MarkDirty() end
  end
  UD.RefreshHub()
  return h
end

---------------------------------------------------------------- the cut-away (the Drills tab, and the Dive tab's surface)
-- a drill rig and its cart on parent: { rig, cart, pile, glow }
local function buildRig(parent, size)
  local ART = UD.ART
  local w = {}
  w.rig = parent:CreateTexture(nil, "ARTWORK"); w.rig:SetTexture(ART .. "drill"); w.rig:SetSize(size, size); drillFrame(w.rig, 0)
  w.cart = parent:CreateTexture(nil, "ARTWORK", nil, 2); w.cart:SetTexture(ART .. "props"); w.cart:SetSize(size * 0.55, size * 0.55)
  local tc = UD.PROP_TC.cart; w.cart:SetTexCoord(tc[1], tc[2], tc[3], tc[4])
  w.pile = parent:CreateTexture(nil, "ARTWORK", nil, 3); w.pile:SetSize(size * 0.3, size * 0.3)
  w.pile:SetTexCoord(0.08, 0.92, 0.08, 0.92)
  w.glow = parent:CreateTexture(nil, "ARTWORK", nil, 1); w.glow:SetTexture(TCF.UI.PG.ART .. "glow"); w.glow:SetSize(size * 0.9, size * 0.9)
  if w.glow.SetBlendMode then w.glow:SetBlendMode("ADD") end
  w.glow:SetVertexColor(1, 0.8, 0.35); w.glow:Hide()
  w.size = size
  return w
end
-- one frame: the rig chugs while it digs, the cart bobs with a haul in it
local function renderRig(w, t, info)
  local on = info and info.drill > 0 and info.ref > 0 and not info.full
  if w.on ~= on then
    w.on = on
    if w.rig.SetDesaturated then w.rig:SetDesaturated(not on) end
    w.rig:SetAlpha(on and 1 or 0.7)
  end
  if on then drillFrame(w.rig, floor(t * 6) % 2) end
  local haul = info and info.cart >= 1
  local bob = haul and sin(t * 3) * 2 or 0
  w.cart:ClearAllPoints(); w.cart:SetPoint("BOTTOMLEFT", w.rig, "BOTTOMRIGHT", -w.size * 0.08, bob)
  w.pile:ClearAllPoints(); w.pile:SetPoint("BOTTOM", w.cart, "TOP", 0, -w.size * 0.22)
  if haul then
    local ore = info.ore
    local key = ore and ore.icon or "INV_Misc_Gem_Diamond_01"
    if w.iconKey ~= key then w.iconKey = key; w.pile:SetTexture(TCF.Icon(key)) end
  end
  w.pile:SetShown(haul and true or false)
  w.glow:ClearAllPoints(); w.glow:SetPoint("CENTER", w.cart, "CENTER", 0, 4)
  w.glow:SetShown(info and info.ready or false)
  if info and info.ready then w.glow:SetAlpha(0.35 + 0.25 * sin(t * 4)) end
end
UD.BuildRig, UD.RenderRig = buildRig, renderRig

---------------------------------------------------------------- the tab
local function upCard(page, key)
  local U = TCF.UI
  local c = CreateFrame("Frame", nil, page)
  c:SetSize(420, UD.DRILL_CARD_H)
  local bg = c:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.13, 0.09, 0.06, 0.92)
  local edge = c:CreateTexture(nil, "BORDER"); edge:SetPoint("TOPLEFT"); edge:SetPoint("TOPRIGHT"); edge:SetHeight(2)
  edge:SetColorTexture(0.42, 0.28, 0.16, 1)
  local ic = c:CreateTexture(nil, "ARTWORK"); ic:SetSize(36, 36); ic:SetPoint("TOPLEFT", 8, -8)
  ic:SetTexture(TCF.Icon(key == "drill" and "INV_Gizmo_02" or "INV_Misc_Gear_08")); ic:SetTexCoord(0.08, 0.92, 0.08, 0.92)
  c.name = U.Text(c, "GameFontNormal", "", "LEFT"); c.name:SetPoint("TOPLEFT", 52, -8); c.name:SetWidth(260)
  c.lvl = U.Text(c, "GameFontHighlightSmall", "", "RIGHT"); c.lvl:SetPoint("TOPRIGHT", -8, -9)
  c.eff = U.Text(c, "GameFontHighlightSmall", "", "LEFT"); c.eff:SetPoint("TOPLEFT", 52, -26); c.eff:SetWidth(280)
  c.cost = U.Text(c, "GameFontNormalSmall", "", "LEFT"); c.cost:SetPoint("BOTTOMLEFT", 52, 8); c.cost:SetWidth(240)
  for _, fs in ipairs({ c.name, c.eff, c.cost }) do if fs.SetWordWrap then fs:SetWordWrap(false) end end
  c.buy = U.Button(c, "Buy", 64, 20, function() UD.BuyUpgrade(key); UD.RefreshHub() end)
  c.buy:SetPoint("BOTTOMRIGHT", -8, 6)
  c:EnableMouse(true)
  U.Tip(c, function(tt) UD.UpgradeTip(tt, key) end)
  U.Tip(c.buy, function(tt) UD.UpgradeTip(tt, key) end)
  c.key = key
  return c
end

local function buildDrills(v, page)
  local U = TCF.UI
  local W, H = UD.DRILL_PIC_W, UD.DRILL_PIC_H
  page.title = U.Text(page, "GameFontNormalLarge", "Venture Co. Drills", "LEFT"); page.title:SetPoint("TOPLEFT", page, "TOPLEFT", 4, -6)
  page.title:SetTextColor(1, 0.86, 0.45)
  local pic = CreateFrame("Frame", nil, page); pic:SetSize(W, H)
  page.pic = pic
  local frame = pic:CreateTexture(nil, "BACKGROUND", nil, -1); frame:SetPoint("TOPLEFT", -2, 2); frame:SetPoint("BOTTOMRIGHT", 2, -2)
  frame:SetColorTexture(0.24, 0.15, 0.09, 1)
  page.wall = pic:CreateTexture(nil, "BACKGROUND"); page.wall:SetAllPoints(); page.wall:SetVertexColor(0.6, 0.58, 0.6)
  local floorT = pic:CreateTexture(nil, "BORDER"); floorT:SetPoint("BOTTOMLEFT"); floorT:SetPoint("BOTTOMRIGHT"); floorT:SetHeight(46)
  floorT:SetColorTexture(0.12, 0.08, 0.06, 0.92)
  page.rig = buildRig(pic, 170)
  page.rig.rig:SetPoint("BOTTOMLEFT", pic, "BOTTOMLEFT", 70, 30)
  page.P = TCF.UI.PG.Particles(pic, { max = 32, level = 8 })
  page.F = TCF.UI.PG.Floats(pic, { max = 4, level = 9 })
  page.chipT = 0
  local hover = CreateFrame("Button", nil, pic); hover:SetSize(110, 110); hover:SetPoint("BOTTOMLEFT", pic, "BOTTOMLEFT", 225, 26)
  hover:SetScript("OnClick", function() UD.CollectDrill(page) end)
  U.Tip(hover, function(tt) UD.CartTip(tt) end)
  page.cartHover = hover
  page.collect = U.Button(page, "Collect the haul", 180, 26, function() UD.CollectDrill(page) end)
  U.Tip(page.collect, function(tt) UD.CartTip(tt) end)
  page.line = U.Text(page, "GameFontHighlightSmall", "", "LEFT"); page.line:SetWidth(W)
  page.lines = {}
  for i = 1, UD.DRILL_LINES do
    local fs = U.Text(page, i == 1 and "GameFontNormal" or "GameFontHighlightSmall", "", "LEFT"); fs:SetWidth(430)
    page.lines[i] = fs
  end
  page.cards = { upCard(page, "drill"), upCard(page, "track") }
  page.note = U.Text(page, "GameFontDisableSmall",
    "The drills follow your best diving at a small share, so a day of drilling is worth less than a short day of diving. They dig Glimmer and ore, never Trade Gold, rare finds or TapCoins.", "LEFT")
  page.note:SetWidth(430)
  local info = CreateFrame("Frame", nil, page); info:SetSize(430, 140); info:EnableMouse(true)
  U.Tip(info, function(tt) UD.ShareTip(tt) end)
  page.infoHover = info
end

function UD.CartTip(tt)
  local info = TCF:DeepdelveDrillInfo()
  tt:AddLine("The drill cart", 1, 0.82, 0)
  tt:AddLine(string.format("%s Glimmer and %s ore waiting. Click to collect: the Glimmer is your cat's, the ore goes into its Bag.",
    fmt(info.cart), fmt(info.cartOre)), 1, 1, 1, true)
  tt:AddLine("It holds 24 hours of digging. When it is full the drill stops until you collect.", 0.8, 0.8, 0.8, true)
  tt:AddLine(string.format("Drill ore counts toward the %d ore blocks a day your cat can bring home. Past that, the drill leaves its ore in the rock and only the Glimmer comes up.",
    TCF.DD.N.ORE_DAY), 0.8, 0.8, 0.8, true)
end

function UD.ShareTip(tt)
  local N = TCF.DD.N
  tt:AddLine("How the drills dig", 1, 0.82, 0)
  tt:AddLine("A drill digs a share of your best rate: the average Glimmer a minute of your 3 best dives of 90 seconds or more this run.", 1, 1, 1, true)
  tt:AddLine(string.format("Each Drill Rig level adds %.1f%%, each Mine Cart Track level %.1f%% and each Steady Drill rank %.1f%%. A Mining cat's Foremen add %.2f%% each. With no Drill Rig there is no share at all.",
    N.DRILL_SHARE * 100, N.TRACK_SHARE * 100, N.STEADY_SHARE * 100, N.FOREMAN_SHARE * 100), 0.8, 0.8, 0.8, true)
  tt:AddLine("Lucky Paw and Strata Stones are already in your best rate, so they are not added again.", 0.8, 0.8, 0.8, true)
  tt:AddLine("The drill brings up the ore of the deepest biome where you have a lift stop. The Track also brings up more of it.", 0.8, 0.8, 0.8, true)
  tt:AddLine("It digs while you are away (up to 24 hours at a time) and for your other cats too.", 0.8, 0.8, 0.8, true)
end

local function refreshDrills(v, page)
  local DD = TCF.DD
  local info = TCF:DeepdelveDrillInfo()
  page.info = info
  local wall = UD.WallFile(info.oreBiome or 1)
  if page.wallFile ~= wall then page.wallFile = wall; page.wall:SetTexture(UD.ART .. wall, "REPEAT", "REPEAT"); page.wall:SetTexCoord(0, 400 / 256, 0, 300 / 256) end
  local lines = UD.DrillLines(info)
  for i, fs in ipairs(page.lines) do setText(fs, lines[i] or "") end
  page.collect:SetEnabled(info.cart >= 1 or info.cartOre >= 1)
  page.collect:SetText(info.cart >= 1 and string.format("Collect %s Glimmer", fmt(info.cart)) or "Collect the haul")
  local st = TCF:DeepdelveState()
  for _, c in ipairs(page.cards) do
    local u = DD.UPGRADE_BY_KEY[c.key]
    local L = st.up[c.key] or 0
    local open = TCF:DeepdelveUpgradeOpen(c.key)
    local cost = TCF:DeepdelveUpgradeCost(c.key)
    setText(c.name, u.name)
    setText(c.lvl, string.format("Lv %d/%d", L, u.max))
    setText(c.eff, open and (c.key == "drill" and string.format("+%.1f%% share a level", DD.N.DRILL_SHARE * 100)
      or string.format("+%.1f%% share and more ore a level", DD.N.TRACK_SHARE * 100)) or UD.GateText(u))
    setText(c.cost, cost and (fmt(cost) .. " Glimmer") or "Fully upgraded")
    c.buy:SetShown(cost ~= nil and open)
    c.buy:SetEnabled(open and cost ~= nil and st.glim >= cost)
  end
end

-- the chips off the bit (file scope: the emitter only reads it, so nothing new is made each burst)
local O_CHIPS = { color = { 0.55, 0.45, 0.4 }, power = 0.6 }
local function renderDrills(v, page, e)
  page.t = (page.t or 0) + e
  local info = page.info
  if info then renderRig(page.rig, page.t, info) end
  -- chips fly off the bit while it digs
  if info and page.rig.on then
    page.chipT = page.chipT - e
    if page.chipT <= 0 then
      page.chipT = 0.25
      page.P:Emit(70 + 85, UD.DRILL_PIC_H - 34, 2, "chips", O_CHIPS)
    end
  end
  page.P:Update(e); page.F:Update(e)
end

local function layoutDrills(v, page, compact, colW)
  local W, H = UD.DRILL_PIC_W, UD.DRILL_PIC_H
  local x0, y0 = 0, 34
  page.pic:ClearAllPoints(); page.collect:ClearAllPoints(); page.line:ClearAllPoints(); page.note:ClearAllPoints()
  local rx, ry
  if compact then
    local x = max(0, floor((colW - W) / 2))
    page.pic:SetPoint("TOPLEFT", page, "TOPLEFT", x, -y0)
    page.collect:SetPoint("TOPLEFT", page, "TOPLEFT", x, -(y0 + H + 8))
    page.line:SetPoint("TOPLEFT", page, "TOPLEFT", x, -(y0 + H + 40)); page.line:SetWidth(min(colW, W))
    rx, ry = 4, y0 + H + 70
  else
    page.pic:SetPoint("TOPLEFT", page, "TOPLEFT", x0, -y0)
    page.collect:SetPoint("TOPLEFT", page, "TOPLEFT", x0, -(y0 + H + 10))
    page.line:SetPoint("TOPLEFT", page, "TOPLEFT", x0, -(y0 + H + 44)); page.line:SetWidth(W)
    rx, ry = W + 24, y0
  end
  local lw = compact and (colW - 8) or (UD.HUB_W - rx - 4)
  for i, fs in ipairs(page.lines) do
    fs:ClearAllPoints(); fs:SetPoint("TOPLEFT", page, "TOPLEFT", rx, -(ry + (i - 1) * 20)); fs:SetWidth(lw)
    if fs.SetWordWrap then fs:SetWordWrap(false) end
  end
  page.infoHover:ClearAllPoints(); page.infoHover:SetPoint("TOPLEFT", page, "TOPLEFT", rx, -ry); page.infoHover:SetSize(lw, UD.DRILL_LINES * 20)
  local cy = ry + UD.DRILL_LINES * 20 + 8
  for i, c in ipairs(page.cards) do
    c:ClearAllPoints(); c:SetPoint("TOPLEFT", page, "TOPLEFT", rx, -(cy + (i - 1) * (UD.DRILL_CARD_H + 6))); c:SetWidth(lw)
  end
  local ny = cy + 2 * (UD.DRILL_CARD_H + 6) + 4
  page.note:SetPoint("TOPLEFT", page, "TOPLEFT", rx, -ny); page.note:SetWidth(lw)
  page.cartX, page.cartY = 280, UD.DRILL_PIC_H - 80
  if compact then return ny + 50 end
  return UD.HUB_H
end

UD.AddHubTab({ key = "drills", name = "Drills", order = 30,
  tip = "Venture Co. Drill Rigs dig Glimmer and ore while you are away, at a small share of your best diving.",
  build = buildDrills, refresh = refreshDrills, render = renderDrills, layout = layoutDrills })

---------------------------------------------------------------- the Dive tab's surface: the rig and its cart
do
  for _, tab in ipairs(UD.HUB_TABS) do
    if tab.key == "dive" then
      local build, refresh, render = tab.build, tab.refresh, tab.render
      tab.build = function(v, page)
        build(v, page)
        local rig = buildRig(page.pic, 80)
        rig.rig:SetPoint("BOTTOMLEFT", page.pic, "BOTTOMLEFT", 478, 34)
        page.drillRig = rig
        local b = CreateFrame("Button", nil, page.pic); b:SetSize(50, 50); b:SetPoint("BOTTOMLEFT", page.pic, "BOTTOMLEFT", 551, 30)
        if UD.Level then UD.Level(b, page.pic, 14) end
        -- the cart's unloading burst and floats, over the cart on the surface
        local fx = { cartX = 551 + 25, cartY = UD.SURF_H - 30 - 25 }
        fx.P = TCF.UI.PG.Particles(page.pic, { max = 28, level = 16 })
        fx.F = TCF.UI.PG.Floats(page.pic, { max = 3, level = 17 })
        page.drillFX = fx
        b:SetScript("OnClick", function() UD.CollectDrill(page.drillFX) end)
        TCF.UI.Tip(b, function(tt) UD.CartTip(tt) end)
        page.drillCart = b
      end
      tab.refresh = function(v, page)
        refresh(v, page)
        if not page.drillRig then return end
        local ok, info = pcall(TCF.DeepdelveDrillInfo, TCF)
        page.drillInfo = ok and info or nil
        local show = page.drillInfo and (page.drillInfo.drill > 0 or page.drillInfo.cart >= 1) or false
        for _, t in ipairs({ page.drillRig.rig, page.drillRig.cart }) do t:SetShown(show) end
        if not show then page.drillRig.pile:Hide(); page.drillRig.glow:Hide() end
        page.drillCart:SetShown(show)
        page.drillShown = show
      end
      tab.render = function(v, page, e)
        render(v, page, e)
        if page.drillRig and page.drillInfo and page.drillShown then renderRig(page.drillRig, page.t or 0, page.drillInfo) end
        if page.drillFX then page.drillFX.P:Update(e); page.drillFX.F:Update(e) end
      end
    end
  end
end

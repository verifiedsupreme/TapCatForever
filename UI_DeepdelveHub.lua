-- TapCatForever: Deepdelve's Hub, the mine entrance between dives (1.8.0), and the ways in.
--   the Hub: a tab row on the view's top strip (M2: Dive; M4: Upgrades and Records, in their own
--     files; the rest come with their milestones through UD.AddHubTab). The Dive tab shows the Fargodeep Mine entrance with
--     your cat in its candle helmet, how a dive works, where to start and the Dive button.
--   ways in: a Deepdelve button on the Professions page header (every profession), an "Enter
--     Fargodeep Mine" card in a Mining cat's Veins, and /tcf delve
--   test boosts: open Deepdelve, the lantern nearly out, a full pouch, a quick report
local ADDON, TCF = ...
local floor, min, max, sin = math.floor, math.min, math.max, math.sin

TCF.UI = TCF.UI or {}
local UD = TCF.UI.DD or {}
TCF.UI.DD = UD

local function fmt(n) return TCF.Commas(floor((n or 0) + 0.5)) end
local function level(f, parent, plus) if UD.Level then UD.Level(f, parent, plus) end end
local function setText(fs, t) if fs.cache ~= t then fs.cache = t; fs:SetText(t) end end

---------------------------------------------------------------- tabs
-- { key, name, tip, build(v, frame), refresh(v, frame), render(v, frame, e),
--   layout(v, frame, compact, colW) -> height }; later milestones add theirs in order.
-- The Hub sits in a scroll frame. In the full window it is 870 x 456 at 1:1 and nothing scrolls. In
-- the compact window (design 5.10) the scroll frame and the tab row take the playfield's scale, and
-- each tab lays its content out in one column (colW wide) that scrolls with the mouse wheel. A tab
-- with no layout function is shrunk to the column's width instead.
UD.HUB_TABS = UD.HUB_TABS or {}
-- tab.order places it in the row (Dive 0, Upgrades 20, Records 90; the later tabs fit between)
function UD.AddHubTab(tab)
  for _, t in ipairs(UD.HUB_TABS) do if t.key == tab.key then return end end
  tab.order = tab.order or #UD.HUB_TABS * 10
  local at = #UD.HUB_TABS + 1
  for i, t in ipairs(UD.HUB_TABS) do
    if (t.order or 0) > tab.order then at = i; break end
  end
  table.insert(UD.HUB_TABS, at, tab)
end

UD.HUB_W, UD.HUB_H = 870, 456
UD.SURF_W, UD.SURF_H = 600, 300      -- the surface picture (surface.tga is 1024 x 512)
UD.SIDE_X = 612                       -- the Dive tab's right column
UD.HUB_M = 4                          -- a margin inside the scroll frame, so nothing at the edge is clipped
UD.HUB_TAB_DROP = 6                   -- compact: the scaled tab row is taller, the Hub starts this much lower
UD.HUB_WHEEL = 48                     -- compact: one mouse wheel notch

function UD.BuildHub(v)
  local U = TCF.UI
  local M = UD.HUB_M
  local sf = CreateFrame("ScrollFrame", nil, v.area)
  sf:SetSize(UD.HUB_W + 2 * M, UD.HUB_H + 2 * M); sf:SetPoint("TOPLEFT", v.area, "TOPLEFT", -M, M)
  if sf.EnableMouseWheel then sf:EnableMouseWheel(true) end
  sf:SetScript("OnMouseWheel", function(_, delta) UD.ScrollHub(-(delta or 0) * UD.HUB_WHEEL) end)
  v.hubScroll = sf
  local hub = CreateFrame("Frame", nil, sf)
  hub:SetSize(UD.HUB_W + 2 * M, UD.HUB_H + 2 * M)
  if sf.SetScrollChild then sf:SetScrollChild(hub) end
  v.hub = hub
  -- compact: a slim bar on the right shows how far down the column you are
  local track = sf:CreateTexture(nil, "OVERLAY"); track:SetColorTexture(0.1, 0.07, 0.05, 0.7); track:SetWidth(4); track:Hide()
  local thumb = sf:CreateTexture(nil, "OVERLAY", nil, 1); thumb:SetColorTexture(0.95, 0.72, 0.38, 0.85); thumb:SetWidth(4); thumb:Hide()
  v.hubTrack, v.hubThumb = track, thumb
  v.hubY, v.hubViewH, v.hubContentH = 0, UD.HUB_H + 2 * M, UD.HUB_H + 2 * M
  local tabs = CreateFrame("Frame", nil, v.top)
  tabs:SetPoint("TOPLEFT", v.top, "TOPLEFT", 0, 0); tabs:SetSize(870, 26)
  v.hubTabs = tabs
  v.hubTabBtns, v.hubPages = {}, {}
  for i, tab in ipairs(UD.HUB_TABS) do
    local b = U.Button(tabs, tab.name, 108, 22, function() UD.SelectHubTab(tab.key); TCF:PlaySound("click") end)
    b:SetPoint("TOPLEFT", (i - 1) * 112, -2)
    if tab.tip then U.Tip(b, function(tt) tt:AddLine(tab.name, 1, 0.82, 0); tt:AddLine(tab.tip, 1, 1, 1, true) end) end
    v.hubTabBtns[tab.key] = b
    local page = CreateFrame("Frame", nil, hub)
    page:SetPoint("TOPLEFT", hub, "TOPLEFT", M, -M); page:SetSize(UD.HUB_W, UD.HUB_H)
    page:Hide()
    v.hubPages[tab.key] = page
    tab.build(v, page)
  end
  v.hubTab = v.hubTab or (UD.HUB_TABS[1] and UD.HUB_TABS[1].key)
  return hub
end

function UD.SelectHubTab(key)
  local v = UD.v
  if not (v and v.hubPages and v.hubPages[key]) then return false end
  if v.hubTab ~= key then v.hubY = 0 end
  v.hubTab = key
  UD.FitHub()
  UD.RefreshHub()
  return true
end

-- the scroll child takes the shown tab's height; the scroll stays in range
function UD.FitHub()
  local v = UD.v
  if not (v and v.hubScroll) then return end
  local M = UD.HUB_M
  local page = v.hubPages[v.hubTab]
  local h = (page and page.colH) or UD.HUB_H
  local w = (v.hubCompact and v.hubColW) or UD.HUB_W
  v.hubContentH = h + 2 * M
  v.hub:SetSize(w + 2 * M, v.hubContentH)
  UD.ScrollHub(0)
end

-- scrolls the compact column by dy units (down is positive); nothing to scroll in the full window
function UD.ScrollHub(dy)
  local v = UD.v
  if not (v and v.hubScroll) then return 0 end
  local range = max(0, (v.hubContentH or 0) - (v.hubViewH or 0))
  if not v.hubCompact then range = 0 end
  local y = max(0, min(range, (v.hubY or 0) + (dy or 0)))
  v.hubY, v.hubRange = y, range
  if v.hubScroll.SetVerticalScroll then v.hubScroll:SetVerticalScroll(y) end
  local track, thumb = v.hubTrack, v.hubThumb
  if range > 0 then
    local vh = v.hubViewH
    local th = max(24, vh * vh / v.hubContentH)
    track:ClearAllPoints(); track:SetPoint("TOPRIGHT", v.hubScroll, "TOPRIGHT", -1, -2); track:SetHeight(vh - 4); track:Show()
    thumb:ClearAllPoints(); thumb:SetPoint("TOPRIGHT", v.hubScroll, "TOPRIGHT", -1, -2 - (vh - 4 - th) * (y / range)); thumb:SetHeight(th); thumb:Show()
  else
    track:Hide(); thumb:Hide()
  end
  return y
end

function UD.RefreshHub()
  local v = UD.v
  if not (v and v.hubPages) then return end
  for _, tab in ipairs(UD.HUB_TABS) do
    local page = v.hubPages[tab.key]
    local on = tab.key == v.hubTab
    page:SetShown(on)
    local b = v.hubTabBtns[tab.key]
    if b then if on then b:LockHighlight() else b:UnlockHighlight() end end
    if on and tab.refresh then tab.refresh(v, page) end
  end
  if v.SetSign then v:SetSign(nil, UD.HubPlace and UD.HubPlace() or "Fargodeep Mine, Elwynn Forest") end
end

function UD.RenderHub(e)
  local v = UD.v
  local tab = v.hubTab
  for _, t in ipairs(UD.HUB_TABS) do
    if t.key == tab and t.render then t.render(v, v.hubPages[t.key], e) end
  end
  v.hubT = (v.hubT or 0) - e
  if v.hubT <= 0 then
    v.hubT = 1
    for _, t in ipairs(UD.HUB_TABS) do
      if t.key == tab and t.refresh then t.refresh(v, v.hubPages[t.key]) end
    end
  end
end

-- the tab buttons across the row (rowW wide at the row's scale): 108 wide, or narrower so they all fit
function UD.PlaceHubTabs(v, rowW)
  local n = #UD.HUB_TABS
  if n == 0 then return end
  local step = min(112, floor(rowW / n))
  for i, tab in ipairs(UD.HUB_TABS) do
    local b = v.hubTabBtns[tab.key]
    if b then
      b:ClearAllPoints()
      b:SetPoint("TOPLEFT", (i - 1) * step, -2)
      b:SetWidth(step - 4)
    end
  end
end

function UD.LayoutHub(compact)
  local v = UD.v
  if not (v and v.hubScroll) then return end
  local M = UD.HUB_M
  local fs = compact and UD.COMPACT_SCALE or 1
  v.hubCompact = compact and true or false
  -- the column: the area's width at the playfield's scale
  local colW = floor(870 / fs) - 2 * M
  v.hubColW = colW
  local sf = v.hubScroll
  sf:SetScale(fs)
  sf:ClearAllPoints()
  if compact then
    local viewH = (UD.COMPACT_ROOT_H - UD.HUB_TAB_DROP) / fs
    sf:SetPoint("TOPLEFT", v.area, "TOPLEFT", 0, -UD.HUB_TAB_DROP / fs)
    sf:SetSize(colW + 2 * M, viewH)
    v.hubViewH = viewH
  else
    sf:SetPoint("TOPLEFT", v.area, "TOPLEFT", -M, M)
    sf:SetSize(UD.HUB_W + 2 * M, UD.HUB_H + 2 * M)
    v.hubViewH = UD.HUB_H + 2 * M
  end
  -- the tab row at the same scale
  v.hubTabs:SetScale(fs)
  v.hubTabs:SetSize(870 / fs, 26)
  UD.PlaceHubTabs(v, 870 / fs)
  for _, tab in ipairs(UD.HUB_TABS) do
    local page = v.hubPages[tab.key]
    if page then
      page:SetScale(1)
      if tab.layout then
        page.colH = tab.layout(v, page, compact, colW) or UD.HUB_H
        page:SetSize(compact and colW or UD.HUB_W, page.colH)
      elseif compact then
        local s = colW / UD.HUB_W
        page:SetScale(s)
        page:SetSize(UD.HUB_W, UD.HUB_H)
        page.colH = UD.HUB_H * s
      else
        page:SetSize(UD.HUB_W, UD.HUB_H)
        page.colH = UD.HUB_H
      end
    end
  end
  UD.FitHub()
  -- (during a dive the sign shows the biome: the Hub refreshes when it shows again)
  if v.mode == "hub" then UD.RefreshHub() end
end

---------------------------------------------------------------- the Dive tab
local LIFT_ROWS = 9   -- the surface and every lift stop (biomes 2 to 9)
UD.HOW_H = 140        -- "How a dive works"
UD.SIDE_COMPACT_H = 280   -- compact: the side panel, wide, at the top of the column

-- "How a dive works": the lantern line, with the seconds the cat you play starts with now (the Oil
-- upgrade, Lantern Wicks and packed Blackmouth Lantern Oil)
function UD.OilLine()
  local ok, oil = pcall(TCF.DeepdelveStartOil, TCF)
  if not ok or type(oil) ~= "number" then oil = TCF.DD.N.OIL end
  return string.format("Lantern oil is your clock. A dive starts with %d seconds, and the light shrinks at the end.", floor(oil))
end
function UD.RefreshOilLine(page)
  if page and page.oilLine then setText(page.oilLine, UD.OilLine()) end
end

local function buildDive(v, page)
  local U = TCF.UI
  local ART = UD.ART
  local W, H = UD.SURF_W, UD.SURF_H
  -- the surface at the Fargodeep Mine entrance
  local pic = CreateFrame("Frame", nil, page)
  pic:SetSize(W, H); pic:SetPoint("TOPLEFT", 0, 0)
  page.pic = pic
  local surf = pic:CreateTexture(nil, "BACKGROUND"); surf:SetAllPoints(); surf:SetTexture(ART .. "surface")
  local frame = pic:CreateTexture(nil, "BORDER"); frame:SetPoint("TOPLEFT", -2, 2); frame:SetPoint("BOTTOMRIGHT", 2, -2)
  frame:SetColorTexture(0.24, 0.15, 0.09, 1)
  if frame.SetDrawLayer then frame:SetDrawLayer("BACKGROUND", -1) end
  -- the lantern on its post flickers, and fireflies drift over the grass
  local lamp = pic:CreateTexture(nil, "ARTWORK"); lamp:SetTexture(TCF.UI.PG.ART .. "glow"); lamp:SetSize(60, 60)
  if lamp.SetBlendMode then lamp:SetBlendMode("ADD") end
  lamp:SetVertexColor(1, 0.75, 0.3); lamp:SetPoint("CENTER", pic, "TOPLEFT", 636 * W / 1024, -290 * H / 512)
  page.lamp = lamp
  page.P = TCF.UI.PG.Particles(pic, { max = 16, level = 6 })
  page.fireT = 0
  -- your cat at the mine mouth, in its candle helmet
  local holder = CreateFrame("Frame", nil, pic)
  holder:SetSize(84, 84); holder:SetPoint("BOTTOM", pic, "TOPLEFT", 196, -262)
  level(holder, pic, 3)
  local cat = TCF.CreateCat(holder, 84, { preview = true })
  cat.frame:SetPoint("CENTER")
  page.cat = cat
  local over = CreateFrame("Frame", nil, holder); over:SetAllPoints(holder); level(over, holder, 8)
  local helm = over:CreateTexture(nil, "ARTWORK"); helm:SetTexture(ART .. "cat_helm"); helm:SetAllPoints(cat.frame)
  local catHover = CreateFrame("Frame", nil, pic); catHover:SetSize(84, 84); catHover:SetPoint("CENTER", holder, "CENTER")
  catHover:EnableMouse(true); level(catHover, pic, 12)
  U.Tip(catHover, function(tt)
    tt:AddLine("Ready to dig", 1, 0.82, 0)
    tt:AddLine("Your cat wears its own looks with a miner's candle helmet on top.", 1, 1, 1, true)
  end)
  local npcHover = CreateFrame("Frame", nil, pic); npcHover:SetSize(70, 110); npcHover:SetPoint("CENTER", pic, "TOPLEFT", 428, -196)
  npcHover:EnableMouse(true); level(npcHover, pic, 12)
  U.Tip(npcHover, function(tt)
    tt:AddLine("Prospector Ironband", 1, 0.82, 0)
    tt:AddLine("\"Fargodeep goes a lot deeper than the kobolds think. Bring back what you find, and mind your candle.\"", 1, 1, 1, true)
  end)
  -- how a dive works
  local how = CreateFrame("Frame", nil, page)
  how:SetSize(W, UD.HOW_H); how:SetPoint("TOPLEFT", 0, -(H + 10))
  page.how = how
  local hTitle = U.Text(how, "GameFontNormal", "How a dive works", "LEFT"); hTitle:SetPoint("TOPLEFT", 4, 0)
  local lines = {
    { "lantern", UD.OilLine() },
    { "pouch", "Click a block next to your cat to dig it, or hold the button to keep digging. Ore fills your pouch, gems go to the Lockbox." },
    { "ladder", "Click further away to walk there. Click the open cell above your cat to put up a ladder. Falls, falling rock and creatures cost paws." },
    { "rope", "Head Up any time to bank your Glimmer. With 10 seconds of oil left you get 10% more for a clean dive." },
  }
  for i, l in ipairs(lines) do
    local ic = UD.HudTex(how, l[1], 22); ic:SetPoint("TOPLEFT", 4, -18 - (i - 1) * 30)
    local t = U.Text(how, "GameFontHighlightSmall", l[2], "LEFT"); t:SetPoint("LEFT", ic, "RIGHT", 6, 0); t:SetWidth(W - 40)
    if i == 1 then page.oilLine = t end
  end
  -- the right column: the cat's mine, where to start and the Dive button
  local side = U.Panel(page, UD.HUB_W - UD.SIDE_X, UD.HUB_H, 0.9); side:SetPoint("TOPLEFT", UD.SIDE_X, 0)
  page.side = side
  local sTitle = U.Text(side, "GameFontNormalLarge", "Fargodeep Mine", "LEFT"); sTitle:SetPoint("TOPLEFT", 14, -12)
  sTitle:SetTextColor(1, 0.86, 0.45)
  local gl = UD.HudTex(side, "glimmer", 22); gl:SetPoint("TOPLEFT", 12, -38)
  page.glim = U.Text(side, "GameFontNormalLarge", "", "LEFT"); page.glim:SetPoint("LEFT", gl, "RIGHT", 4, 0)
  page.glim:SetTextColor(1, 0.85, 0.3)
  local rec = UD.HudTex(side, "record", 20); rec:SetPoint("TOPLEFT", 13, -64)
  page.rec = U.Text(side, "GameFontHighlightSmall", "", "LEFT"); page.rec:SetPoint("LEFT", rec, "RIGHT", 5, 0); page.rec:SetWidth(200)
  page.dives = U.Text(side, "GameFontDisableSmall", "", "LEFT"); page.dives:SetPoint("TOPLEFT", 14, -86); page.dives:SetWidth(230)
  local gHover = CreateFrame("Frame", nil, side); gHover:SetSize(230, 64); gHover:SetPoint("TOPLEFT", 10, -36); gHover:EnableMouse(true)
  U.Tip(gHover, function(tt)
    local st = TCF:DeepdelveState()
    tt:AddLine("Glimmer", 1, 0.82, 0)
    tt:AddLine("Deepdelve's own currency, from ore, gems and depth. It stays in Deepdelve and is never sold or spent anywhere else.", 1, 1, 1, true)
    tt:AddLine(string.format("Earned in all: %s.", fmt(st.lifeGlim)), 0.8, 0.8, 0.8)
    tt:AddLine(string.format("Your deepest dive: %d yards. Every row past it pays extra Glimmer.", st.rec), 0.8, 0.8, 0.8, true)
  end)
  -- where to start: the surface, or a lift stop bought for this cat
  local sLabel = U.Text(side, "GameFontNormal", "Start at", "LEFT"); sLabel:SetPoint("TOPLEFT", 14, -112)
  page.sLabel = sLabel
  page.startX, page.startY = 12, -130
  page.starts = {}
  for i = 1, LIFT_ROWS do
    local b = CreateFrame("Button", nil, side)
    b:SetSize(230, 24); b:SetPoint("TOPLEFT", 12, -130 - (i - 1) * 26)
    local bg = b:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.16, 0.11, 0.07, 0.9)
    local sel = b:CreateTexture(nil, "BORDER"); sel:SetAllPoints(); sel:SetColorTexture(0.9, 0.65, 0.25, 0.35); sel:Hide()
    b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    local ic = UD.HudTex(b, i == 1 and "rope" or "lift", 18); ic:SetPoint("LEFT", 4, 0)
    local t = U.Text(b, "GameFontHighlightSmall", "", "LEFT"); t:SetPoint("LEFT", ic, "RIGHT", 5, 0); t:SetWidth(196)
    if t.SetWordWrap then t:SetWordWrap(false) end
    b.sel, b.text = sel, t
    b.biome = (i == 1) and 1 or i
    b:SetScript("OnClick", function(s) v.hubStart = s.biome; TCF:PlaySound("click"); UD.RefreshHub() end)
    U.Tip(b, function(tt, s)
      s = s or b
      local bio = TCF.DD.BIOMES[s.biome]
      if s.biome == 1 then
        tt:AddLine("The surface", 1, 0.82, 0)
        tt:AddLine("Your cat hops into the shaft at the Fargodeep Mine mouth in Elwynn Forest.", 1, 1, 1, true)
      else
        tt:AddLine("Lift stop: " .. bio.name, 1, 0.82, 0)
        tt:AddLine(string.format("The lift cage drops your cat %d yards down to %s. Depth Glimmer and the record bonus count only the rows dug below the stop.", bio.top, bio.place), 1, 1, 1, true)
      end
      if UD.StartTipMaps then UD.StartTipMaps(tt, s.biome) end
    end)
    page.starts[i] = b
  end
  page.noLift = U.Text(side, "GameFontDisableSmall", "", "LEFT"); page.noLift:SetWidth(230)
  -- the last dive
  page.last = U.Text(side, "GameFontHighlightSmall", "", "LEFT"); page.last:SetWidth(230)
  page.last:SetPoint("BOTTOMLEFT", side, "BOTTOMLEFT", 14, 66)
  -- Dive
  local go = U.Button(side, "Dive", 230, 40, function() UD.HubDive() end)
  go:SetPoint("BOTTOM", side, "BOTTOM", 0, 14)
  if go.SetNormalFontObject then go:SetNormalFontObject("GameFontNormalLarge"); go:SetHighlightFontObject("GameFontHighlightLarge") end
  local pick = go:CreateTexture(nil, "OVERLAY"); pick:SetSize(24, 24); pick:SetPoint("LEFT", 12, 0)
  pick:SetTexture(TCF.Icon("Trade_Mining")); pick:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  U.Tip(go, function(tt)
    local run = UD.Running()
    tt:AddLine(run and "Back to your dive" or "Dive", 1, 0.82, 0)
    if run then tt:AddLine("Your cat is still down there, paused. Carry on where you left off.", 1, 1, 1, true)
    else
      tt:AddLine("Your cat lights its candle and climbs into the shaft. Every dive is a new mine.", 1, 1, 1, true)
      tt:AddLine("Dives are free and unlimited.", 0.7, 0.9, 0.7, true)
    end
  end)
  page.go = go
  -- (M4, UI_DeepdelveKit.lua) the Dive Kit bar over the top of the picture
  if UD.BuildKitBar then UD.BuildKitBar(v, page) end
end

local function refreshDive(v, page)
  local DD = TCF.DD
  local st = TCF:DeepdelveState()
  UD.RefreshOilLine(page)
  setText(page.glim, fmt(st.glim) .. " Glimmer")
  setText(page.rec, st.rec > 0 and string.format("Deepest dive: %d yd, %s", st.rec, DD.BiomeInText(DD.BiomeAt(st.rec))) or "No dives yet")
  setText(page.dives, st.stats.dives > 0 and string.format("%s %s, %s blocks dug", fmt(st.stats.dives), st.stats.dives == 1 and "dive" or "dives", fmt(st.stats.blocks)) or "")
  -- the start list: the surface and the stops this cat bought
  if not v.hubStart or not TCF:DeepdelveCanStartAt(v.hubStart) then v.hubStart = 1 end
  local row = 0
  for i, b in ipairs(page.starts) do
    local ok = i == 1 or TCF:DeepdelveCanStartAt(b.biome)
    if ok then
      row = row + 1
      b:ClearAllPoints(); b:SetPoint("TOPLEFT", page.startX, page.startY - (row - 1) * 26); b:Show()
      local bio = DD.BIOMES[b.biome]
      setText(b.text, i == 1 and "The surface (Elwynn Forest)" or string.format("%s, %d yd", bio.name, bio.top))
      b.sel:SetShown(v.hubStart == b.biome)
    else b:Hide() end
  end
  page.noLift:ClearAllPoints(); page.noLift:SetPoint("TOPLEFT", page.startX + 2, page.startY - 2 - row * 26)
  setText(page.noLift, row == 1 and "Lift stops you buy start your dives deeper down." or "")
  -- the last dive this session
  local rep = TCF.ddReport
  local res = rep and rep.result
  if res and rep.class == (TCF.tradeClass or TCF.db.class) then
    setText(page.last, string.format("Last dive: %s Glimmer, %d yd deep%s.", fmt(rep.glim), res.deep or 0, rep.newRecord and ", a new record" or ""))
  else setText(page.last, "") end
  local run = UD.Running()
  page.go:SetText(run and "Back to your dive" or "Dive")
  if UD.RefreshKitBar then UD.RefreshKitBar(v, page) end
  -- the cat's looks (a hat gives way to the candle helmet), again whenever any worn piece or dye changes
  local ok, look = pcall(TCF.GetAppearance, TCF)
  if ok and type(look) == "table" then
    local sig = UD.LookSig(look)
    if sig ~= page.lookSig then
      page.lookSig = sig
      local l = {}
      for k, x in pairs(look) do l[k] = x end
      l.head = nil
      pcall(page.cat.ApplyAppearance, page.cat, l)
    end
  end
end

-- full: the picture and "How a dive works" on the left, the side panel on the right. Compact: one
-- column, the side panel first (wide, with the start list on its right half, so Dive shows without
-- scrolling), then the picture, then "How a dive works".
local function layoutDive(v, page, compact, colW)
  local W, H = UD.SURF_W, UD.SURF_H
  local side, go = page.side, page.go
  page.pic:ClearAllPoints(); page.how:ClearAllPoints(); side:ClearAllPoints()
  go:ClearAllPoints(); page.sLabel:ClearAllPoints()
  if compact then
    local SH = UD.SIDE_COMPACT_H
    local x = floor((colW - W) / 2)
    side:SetSize(colW - 2 * x, SH); side:SetPoint("TOPLEFT", page, "TOPLEFT", x, 0)
    page.pic:SetPoint("TOPLEFT", page, "TOPLEFT", x, -(SH + 12))
    page.how:SetPoint("TOPLEFT", page, "TOPLEFT", x, -(SH + 12 + H + 10))
    go:SetPoint("BOTTOMLEFT", side, "BOTTOMLEFT", 14, 14)
    local half = floor((colW - 2 * x) / 2)
    page.startX, page.startY = half + 12, -34
    page.sLabel:SetPoint("TOPLEFT", side, "TOPLEFT", half + 14, -14)
    return SH + 12 + H + 10 + UD.HOW_H
  end
  side:SetSize(UD.HUB_W - UD.SIDE_X, UD.HUB_H); side:SetPoint("TOPLEFT", page, "TOPLEFT", UD.SIDE_X, 0)
  page.pic:SetPoint("TOPLEFT", page, "TOPLEFT", 0, 0)
  page.how:SetPoint("TOPLEFT", page, "TOPLEFT", 0, -(H + 10))
  go:SetPoint("BOTTOM", side, "BOTTOM", 0, 14)
  page.startX, page.startY = 12, -130
  page.sLabel:SetPoint("TOPLEFT", side, "TOPLEFT", 14, -112)
  return UD.HUB_H
end

-- a look's signature: every worn piece by slot, with its dyes
function UD.LookSig(look)
  local t = {}
  for k, x in pairs(look) do
    local id = x
    if type(x) == "table" then
      id = tostring(x.id or x.key or x.name or "?")
      if x.dyed then id = id .. "+" .. tostring(x.dye1) .. "/" .. tostring(x.dye2) end
    end
    t[#t + 1] = tostring(k) .. "=" .. tostring(id)
  end
  table.sort(t)
  return tostring(TCF.db and TCF.db.class) .. ":" .. table.concat(t, ";")
end

local function renderDive(v, page, e)
  page.t = (page.t or 0) + e
  local t = page.t
  page.lamp:SetAlpha(0.45 + 0.12 * sin(t * 9) * sin(t * 3.7))
  page.fireT = page.fireT - e
  if page.fireT <= 0 then
    page.fireT = 0.6 + math.random() * 0.8
    page.P:Emit(40 + math.random() * 520, 250 + math.random() * 40, 1, "pollen", { color = { 1, 0.95, 0.5 } })
  end
  page.P:Update(e)
end

UD.AddHubTab({ key = "dive", name = "Dive", order = 0, tip = "The Fargodeep Mine entrance: choose where to start and dive.",
  build = buildDive, refresh = refreshDive, render = renderDive, layout = layoutDive })

-- the Dive button: back to a paused dive, or a new one from the chosen start
function UD.HubDive()
  local v = UD.v
  local run = UD.Running()
  if run then
    UD.Attach(run)
    UD.SetMode("dive")
    run:Pause(false)
    return run
  end
  return UD.StartDive(v.hubStart or 1)
end

---------------------------------------------------------------- the Professions page: the Deepdelve button
-- a wooden sign with a pickaxe after the header's other buttons, on every profession
function TCF.UI.DeepdelveHeader(page, win, anchor)
  local U = TCF.UI
  local btn = CreateFrame("Button", nil, page)
  btn:SetSize(30, 26)
  if anchor then btn:SetPoint("LEFT", anchor, "RIGHT", 6, 0) else btn:SetPoint("TOPLEFT", 200, -8) end
  if btn.SetFrameLevel and page.GetFrameLevel and page:GetFrameLevel() then btn:SetFrameLevel(page:GetFrameLevel() + 6) end
  local plank = btn:CreateTexture(nil, "BACKGROUND"); plank:SetAllPoints(); plank:SetTexture(UD.ART .. "sign")
  plank:SetTexCoord(0.02, 0.2, 0.08, 0.92)
  local ic = btn:CreateTexture(nil, "ARTWORK"); ic:SetSize(20, 20); ic:SetPoint("CENTER")
  ic:SetTexture(TCF.Icon("Trade_Mining")); ic:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  local glow = btn:CreateTexture(nil, "OVERLAY"); glow:SetTexture(TCF.UI.PG.ART .. "glow"); glow:SetSize(44, 44); glow:SetPoint("CENTER")
  if glow.SetBlendMode then glow:SetBlendMode("ADD") end
  glow:SetVertexColor(1, 0.75, 0.3); glow:Hide()
  btn.glow = glow
  btn:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
  btn:SetScript("OnClick", function() TCF:PlaySound("click"); UD.Open() end)
  U.Tip(btn, function(tt)
    tt:AddLine("Deepdelve", 1, 0.82, 0)
    tt:AddLine("Your cat puts on a candle helmet and digs down from the Fargodeep Mine, one click at a time. Every cat can dive, whatever its profession.", 1, 1, 1, true)
    -- a cat that never dived gets no Deepdelve save from a hover
    local s = TCF:ProfState()
    local st = type(s) == "table" and type(s.dd) == "table" and TCF:DeepdelveState() or nil
    if st and st.rec > 0 then tt:AddLine(string.format("Deepest dive: %d yards. Glimmer: %s.", st.rec, fmt(st.glim)), 0.8, 0.8, 0.8, true) end
    if UD.Running() then tt:AddLine("A dive is waiting for you, paused.", 0.6, 1, 0.6, true) end
    -- (M7) the drill cart
    local haul = TCF.DeepdelveHaulLine and TCF:DeepdelveHaulLine()
    if haul then tt:AddLine(haul .. ". Collect it on the Drills tab.", 1, 0.85, 0.3, true) end
    tt:AddLine("Click to go to the mine. You can also type /tcf delve.", 0.6, 0.8, 1, true)
  end)
  -- the lantern glows while a paused dive waits
  local acc = 0
  btn:SetScript("OnUpdate", function(self, e)
    acc = acc + e
    if acc < 0.25 then return end
    acc = 0
    -- the lantern glows while a paused dive waits, or (M7) a drill haul does, checked every few seconds
    self.haulT = (self.haulT or 0) - 0.25
    if self.haulT <= 0 then
      self.haulT = 5
      self.haul = TCF.DeepdelveHaulLine and TCF:DeepdelveHaulLine() ~= nil or false
    end
    local run = (UD.Running() or self.haul) and true or false
    if run ~= self.run then self.run = run; self.glow:SetShown(run) end
    if run then self.glow:SetAlpha(0.5 + 0.3 * sin((GetTime and GetTime() or 0) * 4)) end
  end)
  page.deepdelveBtn = btn
  return btn
end

---------------------------------------------------------------- the Mining Veins card
function TCF.UI.DeepdelveVeinsCard(spotView, anchor, win)
  local U = TCF.UI
  local b = U.Button(spotView, "Enter Fargodeep Mine", 186, 24, function() TCF:PlaySound("click"); UD.Open() end)
  if anchor then b:SetPoint("LEFT", anchor, "RIGHT", 6, 0) else b:SetPoint("TOPLEFT", 216, -6 * 61 - 2) end
  local ic = b:CreateTexture(nil, "OVERLAY"); ic:SetSize(18, 18); ic:SetPoint("LEFT", 6, 0)
  ic:SetTexture(TCF.Icon("Trade_Mining")); ic:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  U.Tip(b, function(tt)
    tt:AddLine("Deepdelve", 1, 0.82, 0)
    tt:AddLine("Dig down from the Fargodeep Mine through the Deadmines and Silver Stream Mine toward the Molten Core. Ore and gems turn into Glimmer for your cat's mining kit.", 1, 1, 1, true)
  end)
  -- only on a Mining cat's Veins
  local function sync(self)
    local mining = TCF:MainProf() == "mining"
    if self.mining ~= mining then self.mining = mining; self:SetAlpha(mining and 1 or 0); self:EnableMouse(mining) end
  end
  local acc = 0
  b:SetScript("OnShow", function(self) sync(self) end)
  b:SetScript("OnUpdate", function(self, e) acc = acc + e; if acc >= 0.5 then acc = 0; sync(self) end end)
  sync(b)
  spotView.deepdelveCard = b
  return b
end

---------------------------------------------------------------- test boosts (test mode)
local function running() local d = TCF.ddDive; return (d and not d.done) and d or nil end
UD.BOOSTS = {
  { "dd_ui_open", "Open Deepdelve", function(self) return UD.Open() end },
  { "dd_ui_lowoil", "Dive: lantern down to 16 seconds", function(self)
      local d = running()
      if not d then return false end
      d.oil = min(d.oil, TCF.DD.N.LOW_OIL + 1)
    end },
  { "dd_ui_fullpouch", "Dive: fill the ore pouch", function(self)
      local d = running()
      if not d then return false end
      local DD = TCF.DD
      local ores = DD.BiomeAt(d.cat.r).ores
      local key = (ores[1] and ores[1][1]) or "o_copper"
      while #d.pouch < d.lo.pouch do d.pouch[#d.pouch + 1] = DD.B[key] end
    end },
  { "dd_ui_gems", "Dive: a gem of every kind in the Lockbox", function(self)
      local d = running()
      if not d then return false end
      for _, g in ipairs(TCF.DD.GEMS) do
        d.box.gems[g.key] = (d.box.gems[g.key] or 0) + 1
        d.box.glim = d.box.glim + (g.glim or 0)
      end
    end },
}
if TCF.RegisterTestBoost then
  for _, b in ipairs(UD.BOOSTS) do TCF.RegisterTestBoost("Deepdelve", b[1], b[2], b[3]) end
end

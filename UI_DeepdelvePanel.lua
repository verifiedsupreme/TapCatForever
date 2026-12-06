-- TapCatForever: Deepdelve's side panel, the compact HUD, the Dive Report and the "Head up?"
-- question (1.8.0). UI_Deepdelve.lua builds the playfield and calls these; nothing here decides a
-- rule, it only reads the dive (TCF.ddDive) and the cat's Deepdelve state.
--   side panel (214 x 440, right of the playfield): biome and depth, the depth gauge, the lantern,
--     stamina paws, the ore pouch, the Lockbox, ladders and cart trips, Glimmer this dive, Head Up
--   compact HUD (640 x 42 playfield units, scaled with the playfield): the same in two rows
--   Dive Report: a card over the playfield when the rope has pulled the cat up
--   the question: Back to Professions during a dive asks "Head up and bank?"
local ADDON, TCF = ...
local floor, min, max, abs, sin = math.floor, math.min, math.max, math.abs, math.sin

TCF.UI = TCF.UI or {}
local UD = TCF.UI.DD or {}
TCF.UI.DD = UD

local PX, PW, PH = 656, 214, 440            -- the side panel in the dive root
local CX, CW = 42, 160                      -- its content column (right of the depth gauge)
local GOLD, WHITE, GREY = { 1, 0.85, 0.3 }, { 1, 1, 1 }, { 0.75, 0.75, 0.75 }
-- the bars' colours: shared tables, so a bar's colour cache (by reference) skips repeat SetColorTexture calls
local OIL_C, OIL_LOW_C, OIL_FLASH_C = { 1, 0.72, 0.25 }, { 1, 0.6, 0.2 }, { 1, 0.35, 0.2 }
local POUCH_C, POUCH_FULL_C = { 0.85, 0.6, 0.3 }, { 1, 0.4, 0.3 }
UD.BAR_C = { oil = OIL_C, oilLow = OIL_LOW_C, oilFlash = OIL_FLASH_C, pouch = POUCH_C, pouchFull = POUCH_FULL_C }
UD.POUCH_SLOTS = 8                          -- ore kinds shown in the pouch grid

local function fmt(n) return TCF.Commas(floor((n or 0) + 0.5)) end
local function level(f, parent, plus) if UD.Level then UD.Level(f, parent, plus) end end

-- a plain bar: a dark track and a fill whose width follows a fraction
local function bar(parent, w, h, col)
  local b = CreateFrame("Frame", nil, parent)
  b:SetSize(w, h)
  local bg = b:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.08, 0.06, 0.05, 0.95)
  local edge = b:CreateTexture(nil, "BORDER"); edge:SetPoint("TOPLEFT", -1, 1); edge:SetPoint("BOTTOMRIGHT", 1, -1)
  edge:SetColorTexture(0.32, 0.22, 0.14, 1)
  local fill = b:CreateTexture(nil, "ARTWORK"); fill:SetPoint("TOPLEFT"); fill:SetSize(w, h)
  fill:SetColorTexture(col[1], col[2], col[3], 1)
  local shine = b:CreateTexture(nil, "OVERLAY"); shine:SetPoint("TOPLEFT", fill, "TOPLEFT"); shine:SetPoint("RIGHT", fill, "RIGHT")
  shine:SetHeight(max(1, floor(h / 3))); shine:SetColorTexture(1, 1, 1, 0.18)
  b.fill, b.w, b.col, b.cur = fill, w, col, col
  function b:Set(f)
    f = max(0, min(1, f or 0))
    if f == self.f then return end
    self.f = f
    if f <= 0 then self.fill:Hide(); return end
    self.fill:Show(); self.fill:SetWidth(max(1, self.w * f))
  end
  function b:Color(c)
    if c == self.cur then return end
    self.cur = c
    self.fill:SetColorTexture(c[1], c[2], c[3], 1)
  end
  b:Set(1)
  return b
end
UD.Bar = bar

-- sets a FontString's text only when it changed
local function setText(fs, t)
  if fs.cache ~= t then fs.cache = t; fs:SetText(t) end
end
UD.SetText = setText

-- a hover area with a tooltip
local function tipArea(parent, w, h, fn)
  local f = CreateFrame("Frame", nil, parent)
  f:SetSize(w, h)
  f:EnableMouse(true)
  TCF.UI.Tip(f, fn)
  return f
end

---------------------------------------------------------------- what the panel shows (shared by the HUD)
local ORE_ID
local function oreId(key)
  if not ORE_ID then
    ORE_ID = {}
    for _, o in ipairs(TCF.DD.ORES) do ORE_ID[o.ore] = o.id end
  end
  return ORE_ID[key]
end
-- what the pouch holds, as two numbers that change whenever its contents do (a swap keeps the count
-- but changes the ids); no tables made
local function pouchSig(d)
  local p = d.pouch
  local n, ids = #p, 0
  for i = 1, n do ids = ids + (tonumber(p[i]) or 0) * (1 + i % 7) end
  return n, ids
end
UD.PouchSig = pouchSig
-- the pouch by ore kind: list of { key, id, n }, the most valuable first (worked out again only when
-- the pouch changed)
local KINDS = { list = {} }
function UD.PouchKinds(d)
  local n, ids = pouchSig(d)
  local K = KINDS
  if K.d == d and K.n == n and K.ids == ids then return K.list end
  K.d, K.n, K.ids = d, n, ids
  K.builds = (K.builds or 0) + 1
  local BLOCKS = TCF.DD.BLOCKS
  local by, list = {}, {}
  K.list = list
  for _, id in ipairs(d.pouch) do
    local def = BLOCKS[id]
    local key = def and (def.ore or def.key)
    if key then
      local e = by[key]
      if not e then e = { key = key, id = id, n = 0, glim = def.glim or 0 }; by[key] = e; list[#list + 1] = e end
      e.n = e.n + 1
    end
  end
  table.sort(list, function(a, b) if a.glim ~= b.glim then return a.glim > b.glim end return a.key < b.key end)
  return list
end
UD.KINDS = KINDS
function UD.GemCount(d)
  local n = 0
  for _, k in pairs(d.box.gems) do n = n + k end
  return n
end
-- the rock of the cat's biome needs this many hits (10 or more: too hard for the pick)
function UD.BiomeHits(d)
  local DD = TCF.DD
  local b = DD.BiomeAt(d.cat.r)
  return d:HitsFor(DD.B[b.rock[1][1]])
end
UD.TOO_HARD = 10

---------------------------------------------------------------- the side panel
-- an ore pouch slot: its x, its top (y down) and its height. "low": the pouch moved down by UD.PANEL_ROW
-- to make room for a row under the stamina paws (UI_DeepdelveMaps.lua's dowsing meter), its slots 30 px
-- tall, so the Lockbox and everything under it stay where they are
UD.PANEL_ROW = 20
local function slotPos(i, low)
  local col, row = (i - 1) % 4, floor((i - 1) / 4)
  if low then return CX + col * 40, 172 + UD.PANEL_ROW - 2 + row * 32, 30 end
  return CX + col * 40, 172 + row * 40, 36
end
-- the panel's content column, for rows other files add
UD.PANEL_CX, UD.PANEL_CW = CX, CW

function UD.BuildPanel(v)
  local U = TCF.UI
  local root = v.diveRoot
  local p = CreateFrame("Frame", nil, root)
  p:SetSize(PW, PH); p:SetPoint("TOPLEFT", root, "TOPLEFT", PX, 0)
  level(p, root, 4)
  v.panel = p
  local bg = p:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetTexture(UD.ART .. "panel")
  -- the depth gauge: all ten biomes top to bottom, the cat's marker and the record tick
  local g = p:CreateTexture(nil, "ARTWORK"); g:SetTexture(UD.ART .. "gauge"); g:SetSize(14, 392); g:SetPoint("TOPLEFT", 22, -24)
  g:SetTexCoord(0.1, 0.9, 0.02, 0.98)
  p.gauge = g
  local gHover = tipArea(p, 22, 392, function(tt) UD.GaugeTip(tt) end); gHover:SetPoint("TOPLEFT", 18, -24)
  local rec = p:CreateTexture(nil, "OVERLAY"); rec:SetColorTexture(1, 0.84, 0.3, 1); rec:SetSize(22, 2); rec:Hide()
  p.recTick = rec
  local mark = UD.HudTex(p, "cat", 20, "OVERLAY"); mark:Hide()
  p.catMark = mark
  -- biome and depth
  local biome = U.Text(p, "GameFontNormal", "", "LEFT"); biome:SetPoint("TOPLEFT", CX, -22); biome:SetWidth(CW)
  if biome.SetWordWrap then biome:SetWordWrap(false) end
  p.biome = biome
  local depth = U.Text(p, "GameFontHighlightLarge", "", "LEFT"); depth:SetPoint("TOPLEFT", CX, -40)
  p.depth = depth
  local best = U.Text(p, "GameFontDisableSmall", "", "RIGHT"); best:SetPoint("TOPRIGHT", p, "TOPLEFT", CX + CW, -45)
  p.best = best
  local hard = U.Text(p, "GameFontNormalSmall", "", "LEFT"); hard:SetPoint("TOPLEFT", CX, -62); hard:SetWidth(CW)
  hard:SetTextColor(1, 0.45, 0.35)
  p.hard = hard
  local hHover = tipArea(p, CW, 46, function(tt) UD.DepthTip(tt) end); hHover:SetPoint("TOPLEFT", CX, -20)
  -- the lantern
  local lamp = UD.HudTex(p, "lantern", 22); lamp:SetPoint("TOPLEFT", CX - 2, -80)
  p.lamp = lamp
  local oil = bar(p, CW - 58, 10, OIL_C); oil:SetPoint("TOPLEFT", CX + 24, -86)
  p.oil = oil
  local oilT = U.Text(p, "GameFontHighlightSmall", "", "RIGHT"); oilT:SetPoint("TOPRIGHT", p, "TOPLEFT", CX + CW, -84)
  p.oilT = oilT
  local oHover = tipArea(p, CW, 24, function(tt) UD.OilTip(tt) end); oHover:SetPoint("TOPLEFT", CX - 2, -78)
  -- stamina paws (3 to 6)
  p.paws = {}
  for i = 1, 6 do
    local t = UD.HudTex(p, "paw", 22); t:SetPoint("TOPLEFT", CX - 2 + (i - 1) * 25, -108)
    p.paws[i] = t
  end
  local pHover = tipArea(p, CW, 24, function(tt) UD.PawsTip(tt) end); pHover:SetPoint("TOPLEFT", CX - 2, -106)
  -- the ore pouch: a fill bar and a grid of the ore kinds in it
  local pouchI = UD.HudTex(p, "pouch", 20); pouchI:SetPoint("TOPLEFT", CX - 2, -138)
  p.pouchI = pouchI
  local pouchL = U.Text(p, "GameFontNormalSmall", "Ore pouch", "LEFT"); pouchL:SetPoint("LEFT", pouchI, "RIGHT", 3, 0)
  local pouchN = U.Text(p, "GameFontHighlightSmall", "", "RIGHT"); pouchN:SetPoint("TOPRIGHT", p, "TOPLEFT", CX + CW, -142)
  p.pouchN = pouchN
  local pouchBar = bar(p, CW, 6, POUCH_C); pouchBar:SetPoint("TOPLEFT", CX, -160)
  p.pouchBar = pouchBar
  p.slots = {}
  for i = 1, UD.POUCH_SLOTS do
    local s = CreateFrame("Frame", nil, p)
    local sx, sy, sh = slotPos(i, false)
    s:SetSize(36, sh); s:SetPoint("TOPLEFT", sx, -sy)
    local sb = s:CreateTexture(nil, "BACKGROUND"); sb:SetAllPoints(); sb:SetColorTexture(0.1, 0.07, 0.05, 0.9)
    local ic = s:CreateTexture(nil, "ARTWORK"); ic:SetSize(30, 30); ic:SetPoint("CENTER"); ic:SetTexCoord(0.08, 0.92, 0.08, 0.92); ic:Hide()
    local n = U.Text(s, "NumberFontNormalSmall", "", "RIGHT"); n:SetPoint("BOTTOMRIGHT", -1, 2)
    s.icon, s.n = ic, n
    s:EnableMouse(true)
    TCF.UI.Tip(s, function(tt) UD.SlotTip(tt, s) end)
    p.slots[i] = s
  end
  local pHover2 = tipArea(p, CW, 24, function(tt) UD.PouchTip(tt) end); pHover2:SetPoint("TOPLEFT", CX - 2, -136)
  p.pouchHover = pHover2
  -- the Lockbox (gems): never lost
  local box = UD.HudTex(p, "lockbox", 20); box:SetPoint("TOPLEFT", CX - 2, -256)
  local boxT = U.Text(p, "GameFontHighlightSmall", "", "LEFT"); boxT:SetPoint("LEFT", box, "RIGHT", 4, 0); boxT:SetWidth(CW - 26)
  p.boxT = boxT
  local bHover = tipArea(p, CW, 22, function(tt) UD.LockboxTip(tt) end); bHover:SetPoint("TOPLEFT", CX - 2, -255)
  p.boxHover = bHover
  -- ladders and cart trips
  local lad = UD.HudTex(p, "ladder", 20); lad:SetPoint("TOPLEFT", CX - 2, -282)
  local ladT = U.Text(p, "GameFontHighlightSmall", "", "LEFT"); ladT:SetPoint("LEFT", lad, "RIGHT", 3, 0)
  p.ladT = ladT
  local cart = UD.HudTex(p, "cart", 20); cart:SetPoint("TOPLEFT", CX + 78, -282)
  local cartT = U.Text(p, "GameFontHighlightSmall", "", "LEFT"); cartT:SetPoint("LEFT", cart, "RIGHT", 3, 0)
  p.cartT = cartT
  local lHover = tipArea(p, 76, 22, function(tt) UD.LadderTip(tt) end); lHover:SetPoint("TOPLEFT", CX - 2, -281)
  local cHover = tipArea(p, 80, 22, function(tt) UD.CartTip(tt) end); cHover:SetPoint("TOPLEFT", CX + 78, -281)
  -- Glimmer this dive
  local gl = UD.HudTex(p, "glimmer", 24); gl:SetPoint("TOPLEFT", CX - 4, -312)
  local glL = U.Text(p, "GameFontNormalSmall", "Glimmer this dive", "LEFT"); glL:SetPoint("TOPLEFT", CX + 24, -310)
  local glT = U.Text(p, "GameFontNormalLarge", "", "LEFT"); glT:SetPoint("TOPLEFT", CX + 24, -324); glT:SetTextColor(1, 0.85, 0.3)
  p.glT = glT
  local clean = U.Text(p, "GameFontDisableSmall", "", "LEFT"); clean:SetPoint("TOPLEFT", CX, -346); clean:SetWidth(CW)
  p.clean = clean
  local gHover2 = tipArea(p, CW, 50, function(tt) UD.GlimTip(tt) end); gHover2:SetPoint("TOPLEFT", CX - 4, -308)
  -- Head Up
  local up = U.Button(p, "Head Up", CW, 34, function() UD.HeadUp() end)
  up:SetPoint("BOTTOMLEFT", p, "BOTTOMLEFT", CX, 22)
  local rope = UD.HudTex(up, "rope", 22, "OVERLAY"); rope:SetPoint("LEFT", 10, 0)
  U.Tip(up, function(tt) UD.HeadUpTip(tt) end)
  p.up = up
  return p
end

-- moves the ore pouch down to make room for a row under the stamina paws (on), or back (off)
function UD.PanelMakeRoom(v, on)
  local p = v and v.panel
  on = on and true or false
  if not p or (p.low or false) == on then return end
  p.low = on
  local dy = on and UD.PANEL_ROW or 0
  p.pouchI:ClearAllPoints(); p.pouchI:SetPoint("TOPLEFT", p, "TOPLEFT", CX - 2, -138 - dy)
  p.pouchN:ClearAllPoints(); p.pouchN:SetPoint("TOPRIGHT", p, "TOPLEFT", CX + CW, -142 - dy)
  p.pouchHover:ClearAllPoints(); p.pouchHover:SetPoint("TOPLEFT", p, "TOPLEFT", CX - 2, -136 - dy)
  p.pouchBar:ClearAllPoints(); p.pouchBar:SetPoint("TOPLEFT", p, "TOPLEFT", CX, -160 - dy)
  for i, s in ipairs(p.slots) do
    local x, y, h = slotPos(i, on)
    s:ClearAllPoints(); s:SetPoint("TOPLEFT", p, "TOPLEFT", x, -y); s:SetHeight(h)
  end
end

-- where the next ore of this kind lands (dive root units, y down)
function UD.PouchTarget(key)
  local v = UD.v
  if v.compact then
    local h = v.hudBar
    if h and h.pouchX then return h.pouchX * v.fs, h.pouchY * v.fs end
    return 40, 40
  end
  local p = v.panel
  local d = v.d
  if d then
    local list = UD.PouchKinds(d)
    for i, e in ipairs(list) do
      if e.key == key and i <= UD.POUCH_SLOTS then
        local x, y, h = slotPos(i, p and p.low)
        return PX + x + 18, y + h / 2
      end
    end
  end
  return PX + CX + 60, 150
end
function UD.LockboxTarget()
  local v = UD.v
  if v.compact then
    local h = v.hudBar
    if h and h.boxX then return h.boxX * v.fs, h.boxY * v.fs end
    return 80, 40
  end
  return PX + CX + 8, 266
end

-- whether Head Up can bank the dive right now (UI_DeepdelveGeode.lua: not in the middle of a geode)
function UD.CanHeadUp(d) return (d and not d.done) and true or false end

-- the dive ends at once with Head Up (the rope pulls the cat up)
function UD.HeadUp()
  local v = UD.v
  local d = v and v.d
  if not d or d.done or v.ending then return false end
  local res = d:HeadUp()
  TCF:PlaySound("click")
  return res ~= nil
end

-- refreshed 10 times a second while a dive shows
function UD.RefreshPanel()
  local v = UD.v
  local d = v and v.d
  if not d then return end
  local DD = TCF.DD
  local t = v.t or 0
  v.bounce = v.bounce or {}
  local bounce = v.bounce
  for k, left in pairs(bounce) do
    left = left - 0.1
    bounce[k] = left > 0 and left or nil
  end
  v.info = v.info or {}
  local info = UD.DiveInfo(d, v.info)
  if v.panel and v.panel:IsShown() then UD.RefreshSide(v, d, info, t, bounce) end
  if v.hudBar and v.hudBar:IsShown() then UD.RefreshHUD(v, d, info, t, bounce) end
end

-- the Glimmer the dive would bank now: dive:Result() is worked out again only when something it
-- counts changed (the pouch, depth, worms, the cart, the Lockbox, the upgrades), not 10 times a second
local EST = {}
UD.EST = EST
function UD.Estimate(d)
  if d.done then return d.result and d.result.glim or 0 end
  local n, ids = pouchSig(d)
  local E = EST
  local box = d.box
  if E.d ~= d or E.n ~= n or E.ids ~= ids or E.deep ~= d.deep or E.drops ~= d.drops or E.sent ~= #d.sent
    or E.box ~= box.glim or E.ev ~= box.events or E.clean ~= d.clean or E.ch ~= d.chamber or E.mult ~= d.lo.mult then
    E.d, E.n, E.ids, E.deep, E.drops, E.sent = d, n, ids, d.deep, d.drops, #d.sent
    E.box, E.ev, E.clean, E.ch, E.mult = box.glim, box.events, d.clean, d.chamber, d.lo.mult
    local res = d:Result()
    E.glim = res and res.glim or 0
    E.calls = (E.calls or 0) + 1
  end
  return E.glim
end

-- the numbers both the panel and the HUD show (into: a table to fill again, so none is made)
function UD.DiveInfo(d, into)
  local DD = TCF.DD
  local info = into or {}
  info.biome, info.row, info.deep, info.rec = DD.BiomeAt(d.cat.r), d.cat.r, d.deep, d.lo.rec
  info.oil, info.oilMax, info.low = max(0, d.oil), d.oilMax, d.oil < DD.N.LOW_OIL
  info.paws, info.pawsMax = d.paws, d.pawsMax
  info.pouch, info.cap, info.gems, info.boxGlim = #d.pouch, d.lo.pouch, UD.GemCount(d), d.box.glim
  info.ladders, info.trips, info.cart = d.ladders, d.trips, d.lo.cart
  info.glim, info.clean = UD.Estimate(d), d.oil >= DD.N.CLEAN_OIL
  info.hits = UD.BiomeHits(d)
  return info
end

function UD.RefreshSide(v, d, info, t, bounce)
  local p = v.panel
  local DD = TCF.DD
  local b = info.biome
  local c = b.color
  setText(p.biome, b.name)
  p.biome:SetTextColor(0.55 + 0.45 * c[1], 0.55 + 0.45 * c[2], 0.55 + 0.45 * c[3])
  setText(p.depth, string.format("%d yd", info.row))
  setText(p.best, info.rec > 0 and string.format("Best %d yd", info.rec) or "")
  local hard = info.hits >= UD.TOO_HARD
  setText(p.hard, hard and string.format("Too hard for your pick: %d hits", info.hits) or "")
  -- gauge: red where the rock is too hard
  if hard ~= p.gaugeHard then
    p.gaugeHard = hard
    if hard then p.gauge:SetVertexColor(1, 0.5, 0.45) else p.gauge:SetVertexColor(1, 1, 1) end
  end
  local gy = 24 + 392 * (info.row / (DD.ROWS - 1))
  p.catMark:ClearAllPoints(); p.catMark:SetPoint("CENTER", p, "TOPLEFT", 29, -gy); p.catMark:Show()
  if info.rec > 0 then
    p.recTick:ClearAllPoints(); p.recTick:SetPoint("CENTER", p, "TOPLEFT", 29, -(24 + 392 * (info.rec / (DD.ROWS - 1)))); p.recTick:Show()
  else p.recTick:Hide() end
  -- lantern: the bar flashes in the last 15 s
  p.oil:Set(info.oil / max(1, info.oilMax))
  local flash = info.low and (sin(t * 10) > 0)
  p.oil:Color(info.low and (flash and OIL_FLASH_C or OIL_LOW_C) or OIL_C)
  p.lamp:SetAlpha(info.low and (flash and 1 or 0.45) or 1)
  setText(p.oilT, string.format("%d s", math.ceil(info.oil)))
  -- paws
  for i, tex in ipairs(p.paws) do
    if i > info.pawsMax then tex:Hide()
    else
      tex:Show()
      local full = i <= info.paws
      if tex.full ~= full then tex.full = full; UD.SetHud(tex, full and "paw" or "pawEmpty") end
    end
  end
  -- the pouch
  setText(p.pouchN, string.format("%d / %d", info.pouch, info.cap))
  p.pouchBar:Set(info.pouch / max(1, info.cap))
  p.pouchBar:Color(info.pouch >= info.cap and POUCH_FULL_C or POUCH_C)
  local list = UD.PouchKinds(d)
  for i, s in ipairs(p.slots) do
    local e = list[i]
    if e then
      if s.key ~= e.key then s.key = e.key; s.icon:SetTexture(UD.BlockIcon(e.id)); s.icon:Show() end
      s.entry = e
      setText(s.n, tostring(e.n))
      local bz = bounce[e.key]
      local z = bz and (30 + 10 * sin((0.25 - bz) / 0.25 * math.pi)) or 30
      if s.z ~= z then s.z = z; s.icon:SetSize(z, z) end
    else
      if s.key then s.key = nil; s.icon:Hide() end
      s.entry = nil
      setText(s.n, "")
    end
  end
  -- Lockbox, ladders, cart, Glimmer
  setText(p.boxT, info.gems > 0 and string.format("%d %s, %s Glimmer", info.gems, info.gems == 1 and "gem" or "gems", fmt(info.boxGlim)) or "Lockbox: no gems yet")
  setText(p.ladT, string.format("x %d", info.ladders))
  setText(p.cartT, info.cart > 0 and string.format("%d %s", info.trips, info.trips == 1 and "trip" or "trips") or "none")
  setText(p.glT, fmt(info.glim))
  setText(p.clean, info.clean and "Head up now for a clean +10%" or "Under 10 s of oil: no bonus")
  p.up:SetEnabled(UD.CanHeadUp(d) and not v.ending)
end

---------------------------------------------------------------- tooltips
function UD.GaugeTip(tt)
  local DD = TCF.DD
  local v = UD.v
  local d = v and v.d
  tt:AddLine("Depth gauge", 1, 0.82, 0)
  tt:AddLine("The whole way down, from the Elwynn grass to Ragnaros's chamber. The cat marks where your cat is, the gold line your deepest dive.", 1, 1, 1, true)
  for i, b in ipairs(DD.BIOMES) do
    local col = b.color
    tt:AddDoubleLine(b.name, string.format("%d yd", b.top), 0.5 + 0.5 * col[1], 0.5 + 0.5 * col[2], 0.5 + 0.5 * col[3], 0.8, 0.8, 0.8)
  end
  if d and UD.BiomeHits(d) >= UD.TOO_HARD then
    tt:AddLine("The gauge turns red where the rock takes 10 or more hits: a better pickaxe digs it much faster.", 1, 0.5, 0.4, true)
  end
end
function UD.DepthTip(tt)
  local v = UD.v
  local d = v and v.d
  if not d then return end
  local b = TCF.DD.BiomeAt(d.cat.r)
  tt:AddLine(b.name, 1, 0.82, 0)
  tt:AddLine(b.place, 0.8, 0.8, 0.8)
  tt:AddLine(b.lore, 1, 1, 1, true)
  tt:AddLine(string.format("Your cat is %d yards down. The deepest it went this dive: %d yards.", d.cat.r, d.deep), 1, 1, 1, true)
  tt:AddLine("Every row deeper than your deepest dive pays extra Glimmer.", 0.7, 0.9, 0.7, true)
  local hits = UD.BiomeHits(d)
  tt:AddLine(string.format("The rock here takes %d %s with your pickaxe.", hits, hits == 1 and "hit" or "hits"), 0.8, 0.8, 0.8, true)
end
function UD.OilTip(tt)
  local v = UD.v
  local d = v and v.d
  if not d then return end
  tt:AddLine("Lantern oil", 1, 0.82, 0)
  tt:AddLine(string.format("%d of %d seconds left. The oil is your dive's clock: it burns while your cat is in the mine.", math.ceil(max(0, d.oil)), d.oilMax), 1, 1, 1, true)
  tt:AddLine("In the last 15 seconds the light shrinks. When the lantern goes out, your cat feels its way back along the rope and keeps everything, but gets no clean dive bonus.", 0.8, 0.8, 0.8, true)
end
function UD.PawsTip(tt)
  local v = UD.v
  local d = v and v.d
  if not d then return end
  tt:AddLine("Stamina", 1, 0.82, 0)
  tt:AddLine(string.format("%d of %d paws. A fall of %d rows or more costs a paw.", d.paws, d.pawsMax, d.lo.fallAt), 1, 1, 1, true)
  tt:AddLine("So do rock falling on your cat, lava, a gas blast, a bat's bite, a thrown hammer and a Lava Spawn's touch. "
    .. "After a hurt your cat can't be hurt again for a moment.", 0.8, 0.8, 0.8, true)
  tt:AddLine("Click a creature within 2 cells, with open ground between you, to bonk it. Hover over one to see how many bonks it takes.",
    0.8, 0.8, 0.8, true)
  tt:AddLine(string.format("At 0 paws %s drag your cat out by the tail, and half the ore in its pouch is lost. The Lockbox is always safe.",
    TCF.DD.BiomeAt(d.deep).rescue:gsub("^The ", "the ")), 0.8, 0.8, 0.8, true)
end
function UD.PouchTip(tt)
  local v = UD.v
  local d = v and v.d
  if not d then return end
  tt:AddLine("Ore pouch", 1, 0.82, 0)
  tt:AddLine(string.format("%d of %d slots. Every ore block takes one slot.", #d.pouch, d.lo.pouch), 1, 1, 1, true)
  tt:AddLine("When it is full, your cat asks once whether to swap out its cheapest ore for a better one, or leave new ore on the floor to pick up later.", 0.8, 0.8, 0.8, true)
  if d.lo.cart > 0 then tt:AddLine("A mine cart at a station sends the whole pouch up, safe from a knockout.", 0.7, 0.9, 0.7, true) end
end
function UD.SlotTip(tt, s)
  local e = s.entry
  if not e then return end
  local def = TCF.DD.BLOCKS[e.id]
  tt:AddLine(def.name, 1, 0.82, 0)
  tt:AddLine(string.format("%d in the pouch, %s Glimmer each.", e.n, fmt(def.glim or 0)), 1, 1, 1, true)
end
function UD.LockboxTip(tt)
  local v = UD.v
  local d = v and v.d
  if not d then return end
  tt:AddLine("Lockbox", 1, 0.82, 0)
  tt:AddLine("Gems go into the Lockbox. It never fills, and nothing in it is lost, not even when your cat is knocked out.", 1, 1, 1, true)
  local any = false
  for key, n in pairs(d.box.gems) do
    local id = TCF.DD.B[key]
    local def = id and TCF.DD.BLOCKS[id]
    if def then
      any = true
      tt:AddDoubleLine("|T" .. TCF.Icon(def.icon) .. ":14:14|t " .. def.name, "x" .. n, 1, 1, 1, 0.8, 0.8, 0.8)
    end
  end
  if not any then tt:AddLine("No gems yet. Look for glinting gem pockets in the light.", 0.8, 0.8, 0.8, true) end
end
function UD.LadderTip(tt)
  local v = UD.v
  local d = v and v.d
  tt:AddLine("Ladders", 1, 0.82, 0)
  tt:AddLine(string.format("%d left. Click the open cell above your cat to put up a ladder and climb. Ladders stay where you put them for the rest of the dive.", d and d.ladders or 0), 1, 1, 1, true)
end
function UD.CartTip(tt)
  local v = UD.v
  local d = v and v.d
  tt:AddLine("Mine cart", 1, 0.82, 0)
  if d and d.lo.cart > 0 then
    tt:AddLine(string.format("%d %s left this dive. Click a mine cart at a station when your cat stands next to it to send the pouch up. Ore sent up is banked safely.",
      d.trips, d.trips == 1 and "trip" or "trips"), 1, 1, 1, true)
  else
    tt:AddLine("Carts stand at every lift stop and halfway down each part of the mine. The Mine Cart upgrade lets your cat send its pouch up from them.", 1, 1, 1, true)
  end
end
function UD.GlimTip(tt)
  local v = UD.v
  local d = v and v.d
  tt:AddLine("Glimmer this dive", 1, 0.82, 0)
  tt:AddLine("Deepdelve's own currency: ore and gems, a little for every row down, and more for each row past your deepest dive.", 1, 1, 1, true)
  tt:AddLine("Heading up with 10 seconds of oil or more adds 10% for a clean dive.", 0.7, 0.9, 0.7, true)
  if d and d.lo.mult ~= 1 then tt:AddLine(string.format("Your upgrades multiply it by %.2f.", d.lo.mult), 0.8, 0.8, 0.8) end
end
function UD.HeadUpTip(tt)
  tt:AddLine("Head Up", 1, 0.82, 0)
  tt:AddLine("The rope pulls your cat up and the whole haul is banked: the pouch, the Lockbox and everything sent up by cart.", 1, 1, 1, true)
  tt:AddLine("With 10 seconds of oil or more left you get 10% extra for a clean dive.", 0.7, 0.9, 0.7, true)
end

---------------------------------------------------------------- the compact HUD (two rows over the playfield)
function UD.BuildHUD(v)
  local U = TCF.UI
  local h = CreateFrame("Frame", nil, v.diveRoot)
  h:SetSize(640, UD.HUD_H); h:SetPoint("TOPLEFT", v.diveRoot, "TOPLEFT", 0, 0)
  level(h, v.diveRoot, 6)
  h:Hide()
  v.hudBar = h
  local bg = h:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.09, 0.06, 0.045, 0.97)
  local line = h:CreateTexture(nil, "BORDER"); line:SetPoint("BOTTOMLEFT"); line:SetPoint("BOTTOMRIGHT"); line:SetHeight(2)
  line:SetColorTexture(0.42, 0.28, 0.16, 1)
  -- row 1: depth and biome, the lantern, the paws
  h.depth = U.Text(h, "GameFontNormal", "", "LEFT"); h.depth:SetPoint("TOPLEFT", 6, -4); h.depth:SetWidth(250)
  if h.depth.SetWordWrap then h.depth:SetWordWrap(false) end
  local lamp = UD.HudTex(h, "lantern", 18); lamp:SetPoint("TOPLEFT", 262, -2)
  h.lamp = lamp
  h.oil = bar(h, 150, 8, OIL_C); h.oil:SetPoint("TOPLEFT", 284, -7)
  h.oilT = U.Text(h, "GameFontHighlightSmall", "", "LEFT"); h.oilT:SetPoint("TOPLEFT", 440, -5)
  h.paws = {}
  for i = 1, 6 do
    local t = UD.HudTex(h, "paw", 18); t:SetPoint("TOPLEFT", 500 + (i - 1) * 22, -2)
    h.paws[i] = t
  end
  -- row 2: pouch, Lockbox, ladders, cart trips, Glimmer, Head Up
  local pouch = UD.HudTex(h, "pouch", 18); pouch:SetPoint("TOPLEFT", 6, -22)
  h.pouchT = U.Text(h, "GameFontHighlightSmall", "", "LEFT"); h.pouchT:SetPoint("LEFT", pouch, "RIGHT", 3, 0)
  h.pouchX, h.pouchY = 15, 31
  local box = UD.HudTex(h, "lockbox", 18); box:SetPoint("TOPLEFT", 92, -22)
  h.boxT = U.Text(h, "GameFontHighlightSmall", "", "LEFT"); h.boxT:SetPoint("LEFT", box, "RIGHT", 3, 0)
  h.boxX, h.boxY = 101, 31
  local lad = UD.HudTex(h, "ladder", 18); lad:SetPoint("TOPLEFT", 162, -22)
  h.ladT = U.Text(h, "GameFontHighlightSmall", "", "LEFT"); h.ladT:SetPoint("LEFT", lad, "RIGHT", 3, 0)
  local cart = UD.HudTex(h, "cart", 18); cart:SetPoint("TOPLEFT", 216, -22)
  h.cartT = U.Text(h, "GameFontHighlightSmall", "", "LEFT"); h.cartT:SetPoint("LEFT", cart, "RIGHT", 3, 0)
  local gl = UD.HudTex(h, "glimmer", 18); gl:SetPoint("TOPLEFT", 300, -22)
  h.glT = U.Text(h, "GameFontNormal", "", "LEFT"); h.glT:SetPoint("LEFT", gl, "RIGHT", 3, 0); h.glT:SetTextColor(1, 0.85, 0.3)
  h.up = U.Button(h, "Head Up", 110, 20, function() UD.HeadUp() end); h.up:SetPoint("BOTTOMRIGHT", -4, 3)
  U.Tip(h.up, function(tt) UD.HeadUpTip(tt) end)
  -- tooltips over the HUD's parts
  local spots = {
    { 0, 0, 256, 20, UD.DepthTip }, { 260, 0, 236, 20, UD.OilTip }, { 498, 0, 140, 20, UD.PawsTip },
    { 4, 20, 84, 20, UD.PouchTip }, { 90, 20, 70, 20, UD.LockboxTip }, { 160, 20, 54, 20, UD.LadderTip },
    { 214, 20, 84, 20, UD.CartTip }, { 298, 20, 112, 20, UD.GlimTip },
  }
  for _, sp in ipairs(spots) do
    local a = tipArea(h, sp[3], sp[4], sp[5]); a:SetPoint("TOPLEFT", sp[1], -sp[2])
  end
  return h
end

function UD.RefreshHUD(v, d, info, t, bounce)
  local h = v.hudBar
  setText(h.depth, string.format("%d yd  %s", info.row, info.biome.name))
  h.oil:Set(info.oil / max(1, info.oilMax))
  local flash = info.low and (sin(t * 10) > 0)
  h.oil:Color(info.low and (flash and OIL_FLASH_C or OIL_LOW_C) or OIL_C)
  h.lamp:SetAlpha(info.low and (flash and 1 or 0.45) or 1)
  setText(h.oilT, string.format("%d s", math.ceil(info.oil)))
  for i, tex in ipairs(h.paws) do
    if i > info.pawsMax then tex:Hide()
    else
      tex:Show()
      local full = i <= info.paws
      if tex.full ~= full then tex.full = full; UD.SetHud(tex, full and "paw" or "pawEmpty") end
    end
  end
  setText(h.pouchT, string.format("%d/%d", info.pouch, info.cap))
  setText(h.boxT, tostring(info.gems))
  setText(h.ladT, tostring(info.ladders))
  setText(h.cartT, info.cart > 0 and tostring(info.trips) or "-")
  setText(h.glT, fmt(info.glim))
  h.up:SetEnabled(UD.CanHeadUp(d) and not v.ending)
end

---------------------------------------------------------------- the Dive Report
UD.REPORT_W, UD.REPORT_H = 460, 352
function UD.BuildReport(v)
  local U = TCF.UI
  local W, H = UD.REPORT_W, UD.REPORT_H
  local f = CreateFrame("Frame", nil, v.diveRoot)
  f:SetAllPoints(v.diveRoot)
  level(f, v.diveRoot, 60)
  f:EnableMouse(true)
  f:Hide()
  v.report = f
  local dim = f:CreateTexture(nil, "BACKGROUND"); dim:SetAllPoints(); dim:SetColorTexture(0, 0, 0, 0.45)
  local card = U.Panel(f, W, H, 0.97); card:SetPoint("CENTER", v.fieldHolder, "CENTER", 0, 0)
  f.card = card
  local glow = card:CreateTexture(nil, "BACKGROUND", nil, -1); glow:SetTexture(TCF.UI.PG.ART .. "glow")
  glow:SetSize(W * 1.25, H * 1.25); glow:SetPoint("CENTER"); if glow.SetBlendMode then glow:SetBlendMode("ADD") end
  glow:SetVertexColor(1, 0.7, 0.3); glow:SetAlpha(0.25)
  f.glow = glow
  local title = U.Text(card, "GameFontNormalLarge", "Dive Report", "CENTER"); title:SetPoint("TOP", 0, -16)
  title:SetTextColor(1, 0.86, 0.45)
  local line = U.Text(card, "GameFontHighlight", "", "CENTER"); line:SetPoint("TOP", 0, -40); line:SetWidth(W - 40)
  f.line = line
  local depth = U.Text(card, "GameFontNormal", "", "CENTER"); depth:SetPoint("TOP", 0, -78); depth:SetWidth(W - 40)
  f.depth = depth
  local rec = U.Text(card, "GameFontNormalLarge", "New record", "CENTER"); rec:SetPoint("TOP", depth, "BOTTOM", 0, -4)
  rec:SetTextColor(1, 0.85, 0.25); rec:Hide()
  f.rec = rec
  -- the haul: ore and gems as icons with counts
  f.cells = {}
  for i = 1, 10 do
    local c = CreateFrame("Frame", nil, card); c:SetSize(34, 34)
    local ic = c:CreateTexture(nil, "ARTWORK"); ic:SetAllPoints(); ic:SetTexCoord(0.08, 0.92, 0.08, 0.92)
    local n = U.Text(c, "NumberFontNormal", "", "RIGHT"); n:SetPoint("BOTTOMRIGHT", 1, 1)
    c.icon, c.n = ic, n
    c:EnableMouse(true)
    TCF.UI.Tip(c, function(tt) if c.tipName then tt:AddLine(c.tipName, 1, 0.82, 0); tt:AddLine(c.tipText, 1, 1, 1, true) end end)
    c:Hide()
    f.cells[i] = c
  end
  local none = U.Text(card, "GameFontDisable", "No ore this time.", "CENTER"); none:SetPoint("TOP", 0, -126); none:Hide()
  f.none = none
  -- the Glimmer: how it adds up, then the total counting up
  f.rows = {}
  for i = 1, 5 do
    local l = U.Text(card, "GameFontHighlightSmall", "", "LEFT"); l:SetPoint("TOPLEFT", 70, -172 - (i - 1) * 15); l:SetWidth(220)
    local r = U.Text(card, "GameFontHighlightSmall", "", "RIGHT"); r:SetPoint("TOPRIGHT", card, "TOPLEFT", W - 70, -172 - (i - 1) * 15)
    f.rows[i] = { l = l, r = r }
  end
  local gl = UD.HudTex(card, "glimmer", 28); gl:SetPoint("TOPLEFT", 110, -252)
  local total = U.Text(card, "GameFontNormalHuge", "", "LEFT"); total:SetPoint("LEFT", gl, "RIGHT", 6, 0)
  total:SetTextColor(1, 0.85, 0.3)
  f.total = total
  local have = U.Text(card, "GameFontDisableSmall", "", "CENTER"); have:SetPoint("TOP", 0, -286); have:SetWidth(W - 40)
  f.have = have
  local rate = U.Text(card, "GameFontDisableSmall", "", "CENTER"); rate:SetPoint("TOP", have, "BOTTOM", 0, -2); rate:SetWidth(W - 40)
  f.rate = rate
  f.again = U.Button(card, "Dive again", 140, 26, function() UD.DiveAgain() end)
  f.again:SetPoint("BOTTOMRIGHT", card, "BOTTOM", -6, 14)
  f.hub = U.Button(card, "Mine entrance", 140, 26, function() UD.ToHub() end)
  f.hub:SetPoint("BOTTOMLEFT", card, "BOTTOM", 6, 14)
  U.Tip(f.again, function(tt)
    tt:AddLine("Dive again", 1, 0.82, 0)
    tt:AddLine("A fresh lantern and a new mine, from the same start.", 1, 1, 1, true)
  end)
  U.Tip(f.hub, function(tt)
    tt:AddLine("Mine entrance", 1, 0.82, 0)
    tt:AddLine("Back up to the Fargodeep Mine entrance, where you choose where your next dive starts.", 1, 1, 1, true)
  end)
  f.P = TCF.UI.PG.Particles(card, { max = 40, level = 10 })
  return f
end

-- the report of the dive that just ended (TCF.ddReport from TCF:DeepdelveBank)
function UD.ShowReport(rep)
  local v = UD.v
  local f = v.report
  if not f then return end
  local res = rep and rep.result
  if not res then UD.ToHub(); return end
  local DD = TCF.DD
  local B, BLOCKS = DD.B, DD.BLOCKS
  setText(f.line, res.line or "")
  local b = DD.BIOMES[res.biome] or DD.BIOMES[1]
  setText(f.depth, string.format("Deepest: %d yd, %s", res.deep or 0, TCF.DD.BiomeInText(b)))
  f.rec:SetShown(rep.newRecord and true or false)
  -- ore (by kind, most valuable first), then gems
  local cells = {}
  local ORES = {}
  for key, n in pairs(res.ore or {}) do
    local id = oreId(key) or B[key]
    if id then ORES[#ORES + 1] = { id = id, n = n } end
  end
  table.sort(ORES, function(a, c) return (BLOCKS[a.id].glim or 0) > (BLOCKS[c.id].glim or 0) end)
  for _, e in ipairs(ORES) do cells[#cells + 1] = e end
  for key, n in pairs(res.gems or {}) do
    local id = B[key]
    if id then cells[#cells + 1] = { id = id, n = n, gem = true } end
  end
  local shown = min(#cells, #f.cells)
  local x0 = -(shown * 38 - 4) / 2
  for i, c in ipairs(f.cells) do
    local e = cells[i]
    if e and i <= shown then
      local def = BLOCKS[e.id]
      c.icon:SetTexture(TCF.Icon(def.icon))
      c.n:SetText(e.n > 1 and tostring(e.n) or "")
      c.tipName = def.name
      c.tipText = e.gem and string.format("%d in the Lockbox, %s Glimmer each.", e.n, fmt(def.glim or 0))
        or string.format("%d brought home, %s Glimmer each.", e.n, fmt(def.glim or 0))
      c:ClearAllPoints(); c:SetPoint("TOPLEFT", f.card, "TOP", x0 + (i - 1) * 38, -118)
      c:Show()
    else c:Hide() end
  end
  f.none:SetShown(shown == 0)
  -- how the Glimmer adds up
  local rows = {}
  local pouch = floor((res.pouchPart or 0) * (res.koFactor or 1))
  rows[#rows + 1] = { res.ko and "Pouch and depth (half after the knockout)" or "Pouch and depth", fmt(pouch) }
  if (res.safePart or 0) > 0 then rows[#rows + 1] = { "Sent up and Lockbox", fmt(res.safePart) } end
  if (res.record or 0) > 0 then rows[#rows + 1] = { "Past your deepest dive", fmt(res.record) } end
  -- the upgrades' own factor: on a clean dive res.mult holds the clean bonus too
  local CLEAN = DD.N.CLEAN_MULT or 1.1
  local up = (res.mult or 1) / (res.clean and CLEAN or 1)
  if up > 1.0001 then rows[#rows + 1] = { "Upgrades", string.format("x%.2f", up) } end
  if res.clean then rows[#rows + 1] = { "Clean dive", string.format("+%d%%", floor((CLEAN - 1) * 100 + 0.5)) } end
  for i, r in ipairs(f.rows) do
    local e = rows[i]
    setText(r.l, e and e[1] or ""); setText(r.r, e and e[2] or "")
  end
  f.goal, f.count, f.t = rep.glim or res.glim or 0, 0, 0
  setText(f.total, "0")
  setText(f.have, string.format("Your cat has %s Glimmer.", fmt(rep.total)))
  local before = v.rateBefore or 0
  if (res.runSecs or 0) < DD.N.RATE_SECS then
    setText(f.rate, string.format("Dives of %d seconds or more set your best rate.", DD.N.RATE_SECS))
  elseif (rep.bestRate or 0) > before + 0.5 then
    setText(f.rate, string.format("Best rate: %s to %s Glimmer a minute.", fmt(before), fmt(rep.bestRate)))
  else
    setText(f.rate, string.format("This dive: %s Glimmer a minute. Best rate: %s.", fmt(res.rate), fmt(rep.bestRate)))
  end
  f.burst = rep.newRecord and true or false
  f.P:Clear()
  f:SetAlpha(0)
  f:Show()
  if UD.Sound then UD.Sound(rep.newRecord and "ach" or "loot") end
end

function UD.RenderReport(e)
  local v = UD.v
  local f = v.report
  f.t = (f.t or 0) + e
  local t = f.t
  f:SetAlpha(min(1, t / 0.2))
  -- (at the playfield's scale: v.fs is 1 in the full window)
  if f.card.SetScale then f.card:SetScale(max(0.05, (v.fs or 1) * (t < 0.25 and (0.85 + 0.15 * TCF.UI.PG.Ease.back(t / 0.25)) or 1))) end
  f.glow:SetAlpha(0.22 + 0.08 * sin(t * 3))
  -- the total counts up over a second
  if f.count < f.goal then
    local p = min(1, max(0, (t - 0.3) / 1.0))
    local n = floor(f.goal * TCF.UI.PG.Ease.out(p) + 0.5)
    if n ~= f.count then f.count = n; setText(f.total, fmt(n)) end
    if p >= 1 then
      f.count = f.goal; setText(f.total, fmt(f.goal))
      f.P:Emit(150, 264, 10, "coins", { power = 0.6 })
    end
  end
  if f.burst and t > 0.35 then
    f.burst = false
    f.P:Emit(UD.REPORT_W / 2, 92, 1, "ring"); f.P:Emit(UD.REPORT_W / 2, 92, 18, "sparkle")
  end
  f.P:Update(e)
end

-- a new dive from the same start (or the surface when that lift is gone)
function UD.DiveAgain()
  local v = UD.v
  local start = v.d and v.d.lo.start or v.hubStart or 1
  return UD.StartDive(start)
end
function UD.StartDive(start)
  local v = UD.v
  if UD.Running() then return false end
  if not TCF:DeepdelveCanStartAt(start or 1) then start = 1 end
  v.hubStart = start
  local st = TCF:DeepdelveState()
  v.rateBefore = st.bestRate
  local d = TCF:DeepdelveStart({ start = start })
  UD.Attach(d)
  UD.SetMode("dive")
  TCF:PlaySound("click")
  return d
end
function UD.ToHub()
  local v = UD.v
  if v.report then v.report:Hide() end
  v.ending = nil
  UD.SetMode("hub")
end

---------------------------------------------------------------- Back to Professions during a dive
function UD.BuildConfirm(v)
  local U = TCF.UI
  -- over the dive root (it only asks during a dive), so in the compact window its dim covers the whole
  -- taller playfield; UD.Layout sets O.boxScale to the playfield's scale
  local O = TCF.UI.PG.Overlay(v.diveRoot, { w = 380, h = 176, title = "Head up and bank?", level = 90,
    onClose = function() UD.ConfirmClosed() end })
  O.boxScale = v.fs or 1
  v.confirm = O
  local c = O.content
  local txt = U.Text(c, "GameFontHighlight", "", "CENTER"); txt:SetPoint("TOP", 0, -2); txt:SetWidth(350)
  txt:SetText("Your cat is still in the mine. Head up now to bank the haul, or leave the dive paused and come back to it later.")
  O.text = txt
  O.up = U.Button(c, "Head Up", 112, 24, function() UD.ConfirmChoice("up") end)
  O.pause = U.Button(c, "Pause and leave", 120, 24, function() UD.ConfirmChoice("pause") end)
  O.stay = U.Button(c, "Keep digging", 112, 24, function() UD.ConfirmChoice("stay") end)
  O.pause:SetPoint("BOTTOM", 0, 6)
  O.up:SetPoint("RIGHT", O.pause, "LEFT", -6, 0)
  O.stay:SetPoint("LEFT", O.pause, "RIGHT", 6, 0)
  U.Tip(O.up, function(tt) UD.ConfirmUpTip(tt) end)
  U.Tip(O.pause, function(tt)
    tt:AddLine("Pause and leave", 1, 0.82, 0)
    tt:AddLine("The dive waits, paused, with its oil and pouch as they are. Open Deepdelve again to carry on. Logging out banks it.", 1, 1, 1, true)
  end)
  U.Tip(O.stay, function(tt)
    tt:AddLine("Keep digging", 1, 0.82, 0)
    tt:AddLine("Back to the dive.", 1, 1, 1, true)
  end)
  return O
end
function UD.ConfirmUpTip(tt)
  tt:AddLine("Head Up", 1, 0.82, 0)
  tt:AddLine("Banks the whole haul now and leaves the mine. With 10 seconds of oil left it counts as a clean dive.", 1, 1, 1, true)
end
function UD.AskClose()
  local v = UD.v
  if not v.confirm then return false end
  if UD.DropReader then UD.DropReader() end
  v.blocked = true
  if v.d then v.d:Pause(true) end
  v.confirm.up:SetEnabled(UD.CanHeadUp(v.d))
  v.confirm:Open()
  return true
end
function UD.ConfirmChoice(what)
  local v = UD.v
  local d = v.d
  v.confirmWhat = what
  v.confirm:Close()
  v.blocked = nil
  if what == "up" then
    if d and not d.done then
      d:Pause(false)
      -- (Head Up can wait, in the middle of a geode: then this is Keep digging)
      if d:HeadUp() == nil and not d.done then TCF:PlaySound("click"); return end
    end
    -- banked: the Hub shows next time, with this dive's report on its Dive tab
    if d then d:PopEvents() end
    v.ending = nil
    if v.report then v.report:Hide() end
    UD.SetMode("hub")
    v:Close(true)
  elseif what == "pause" then
    if d then d:Pause(true) end
    v:Close(true)
  else
    if d and not d.done then d:Pause(false) end
  end
  TCF:PlaySound("click")
end
function UD.ConfirmClosed()
  local v = UD.v
  v.blocked = nil
  -- closed any other way (the view hid): the dive stays paused until the view shows again
end

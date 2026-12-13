-- TapCatForever: Cart Stops and the town on screen (1.9.0, the endless mine, build steps 8 and 10; MineStops.lua holds the
-- rules; notes/1.9.0/mine_v2_proposal.md sections 3.5 and 3.6). This file draws:
--   Cart Stops      the stop in its tunnel cell (the ore cart and its sign, UI_Mine.lua's cell look), the fifth thing to place
--                   on the side panel once the Deep Anvil stands, the readout over a stop, the floats
--   the Go to list  "Go to camp" on the haul bar becomes "Go to..." once the stops open: a short list over the bar of the
--                   camp, the face and every stop, a free ride of 2 seconds at most each
--   the town        the camp's stage on the surface, west of the mine mouth: a well, a second cabin and a cart track
--                   (Hamlet); a market stall, a lamp-lit cobbled street and a chapel (Claim Town); a lift tower over the
--                   mouth and a saloon (Boomtown); stone halls, a big forge glow and banners (Deep City). The camp picture
--                   (the side panel, the Bag's Mine section) grows with it, and its tag names the stage.
-- Everything is made once and pooled. The town is placed only when the view crosses a cell or the camp changes, and only
-- what is in view shows; the glows breathe a frame without making garbage.
local ADDON, TCF = ...
local floor, min, max, abs, sin = math.floor, math.min, math.max, math.abs, math.sin

TCF.UI = TCF.UI or {}
local UM = TCF.UI.MINE
local MK = TCF.UI.MK
local MN = TCF.MINE
local ART = UM.ART

local function setText(fs, t)
  t = t or ""
  if fs.shown ~= t then fs.shown = t; fs:SetText(t) end
end
local function setShown(f, on)
  on = on and true or false
  if (f:IsShown() and true or false) ~= on then f:SetShown(on) end
end
local function tc(t, q) t:SetTexCoord(q[1], q[2], q[3], q[4]) end
local function level(f, parent, plus) MK.Level(f, parent, plus) end

---------------------------------------------------------------- Cart Stops: the side panel's fifth button, the readout
-- the things to place: four (42 px, 50 apart) until the stops open, then five (36 px, 40 apart); the compact HUD likewise
function UM.StopShown(sv) return MN.StopsOpen(sv) or MN.StopCount(sv) > 0 end
function UM.LayoutItems(v, open)
  if v.itemsOpen == open then return end
  v.itemsOpen = open
  local n = open and #MN.PLACE or #MN.PLACE - 1
  local size, step = open and 36 or 42, open and 40 or 50
  for i, b in ipairs(v.items) do
    b:SetSize(size, size)
    b:ClearAllPoints(); b:SetPoint("TOPLEFT", v.panel, "TOPLEFT", 8 + (i - 1) * step, -322 - (42 - size) / 2)
    setShown(b, i <= n)
  end
  for i, b in ipairs(v.hudItems) do
    b:ClearAllPoints(); b:SetPoint("TOPRIGHT", v.hud, "TOPRIGHT", -4 - (n - i) * 38, -3)
    setShown(b, i <= n)
  end
  -- a Cart Stop chosen while they are closed (a reset) goes back to the ladder
  if not open and v.m and v.m.selected == "stop" then v.m:Select("ladder") end
end
local refreshPanel0 = UM.RefreshPanel
function UM.RefreshPanel()
  refreshPanel0()
  local v = UM.v
  local m = v and v.m
  if not m then return end
  local sv = m.sv
  UM.LayoutItems(v, UM.StopShown(sv))
  -- the haul bar's button: "Go to..." once there is a list to choose from
  if v.btnCamp then v.btnCamp:SetText(UM.StopShown(sv) and "Go to..." or "Go to camp") end
  -- the camp picture's tag names the stage
  if v.campTagText then
    local st = MN.TownStage(sv)
    setText(v.campTagText, st > 1 and MN.TOWN[st].name or "Your camp")
  end
end

UM.CANT_PLACE.locked = "Cart Stops come with the Deep Anvil."
UM.CANT_PLACE.max = "All 12 Cart Stops are out. Pick one up to move it."
UM.CANT_PLACE.floor = "A Cart Stop needs a floor under it."
UM.CANT_PLACE.cost = "A Cart Stop takes 60 Cut Stone and 30 Thorium Bars."

-- where a stop or the face is, short: "row 480, Deep 2" or "row 84, Flooded Deadmines"
function UM.PlaceText(m, r, c)
  if r < 0 then return "the camp" end
  local L = m.claim:LayerAt(r, c)
  local Ld = MN.Layer(L)
  local name = Ld and (Ld.deep and ("Deep " .. Ld.deep) or Ld.short or Ld.name) or "the mine"
  return string.format("row %s, %s", TCF.Commas(r), name)
end
local readout0 = UM.Readout
function UM.Readout(m, r, c, lit)
  if r >= 0 and m.claim:Item(r, c) == "s" then
    local i = MN.StopIndex(m.sv, r, c) or 0
    if not m:Supported(r, c) then
      return string.format("Cart Stop %d, %s. It has no floor now: hang a ladder under it to ride here again.", i, UM.PlaceText(m, r, c))
    end
    return string.format("Cart Stop %d, %s. Ride here with Go to. Right-click it to pick it up.", i, UM.PlaceText(m, r, c))
  end
  return readout0(m, r, c, lit)
end

---------------------------------------------------------------- the Go to list (over the haul bar)
UM.GO_ROWS = MN.STOP_MAX + 2
UM.GO_W, UM.GO_ROW_H = 320, 20
function UM.BuildGoList(v)
  local U = TCF.UI
  local f = CreateFrame("Frame", nil, v.haulBar, U.BT)
  f:SetSize(UM.GO_W, 40)
  level(f, v.root, 66)
  if f.SetBackdrop and U.BACKDROP_DIALOG then pcall(f.SetBackdrop, f, U.BACKDROP_DIALOG) end
  local bg = f:CreateTexture(nil, "BACKGROUND"); bg:SetPoint("TOPLEFT", 4, -4); bg:SetPoint("BOTTOMRIGHT", -4, 4); bg:SetColorTexture(0.08, 0.06, 0.05, 0.96)
  f:EnableMouse(true)
  f:Hide()
  local L = { frame = f, rows = {} }
  L.title = U.Text(f, "GameFontNormal", "Ride to", "LEFT"); L.title:SetPoint("TOPLEFT", 12, -10)
  L.note = U.Text(f, "GameFontDisableSmall", "Free, 2 seconds at most.", "RIGHT"); L.note:SetPoint("TOPRIGHT", -12, -12)
  for i = 1, UM.GO_ROWS do
    local b = CreateFrame("Button", nil, f)
    b:SetSize(UM.GO_W - 20, UM.GO_ROW_H)
    b:SetPoint("TOPLEFT", 10, -30 - (i - 1) * UM.GO_ROW_H)
    b:SetHighlightTexture("Interface\\Buttons\\UI-Listbox-Highlight2", "ADD")
    b.icon = b:CreateTexture(nil, "ARTWORK"); b.icon:SetSize(18, 18); b.icon:SetPoint("LEFT", 2, 0)
    b.text = U.Text(b, "GameFontHighlightSmall", "", "LEFT"); b.text:SetPoint("LEFT", 24, 0); b.text:SetWidth(UM.GO_W - 50)
    if b.text.SetWordWrap then b.text:SetWordWrap(false) end
    b:SetScript("OnClick", function(self) UM.GoChoose(self.dest) end)
    b:Hide()
    L.rows[i] = b
  end
  L.hint = U.Text(f, "GameFontDisableSmall", "", "LEFT"); L.hint:SetWidth(UM.GO_W - 24)
  v.go = L
end
-- fills the list (the camp, the face when there is one, then every stop in the order placed) and shows it over the button
function UM.OpenGo()
  local v = UM.v
  local L = v and v.go
  if not (L and v.m) then return false end
  local m = v.m
  local sv = m.sv
  if v.mapShown and UM.CloseMap then UM.CloseMap() end
  if v.campShown then UM.CloseCamp() end
  if v.journalShown and UM.CloseJournal then UM.CloseJournal() end
  if v.welcomeShown and UM.HideWelcome then UM.HideWelcome() end
  local n = 0
  local function row(dest, text, art)
    n = n + 1
    local b = L.rows[n]
    b.dest = dest
    setText(b.text, text)
    b.icon:SetTexture(ART .. (art == "camp" and "camp_build" or "props"))
    tc(b.icon, art == "camp" and UM.CAMP_TC.tent or UM.PROP_TC[art])
    b:Show()
  end
  row("camp", "The camp, by the mine mouth", "camp")
  local f = sv.face
  if f and m:Passable(f[1], f[2]) then row("face", "Back to the face: " .. UM.PlaceText(m, f[1], f[2]), "pin") end
  local ns = MN.StopCount(sv)
  for i = 1, ns do
    local r, c = MN.StopAt(sv, i)
    -- (v2, step 8 review) a stop whose floor is gone says so (the ride waits for a ladder under it)
    row(i, string.format(MN.StopHeld(m, i) and "Cart Stop %d: %s" or "Cart Stop %d: %s, no floor", i, UM.PlaceText(m, r, c)), "cartstop")
  end
  for i = n + 1, UM.GO_ROWS do L.rows[i]:Hide() end
  local h = 30 + n * UM.GO_ROW_H
  if ns == 0 then
    setText(L.hint, "Your Cart Stops show here once you place some.")
    L.hint:ClearAllPoints(); L.hint:SetPoint("TOPLEFT", 12, -h - 2)
    L.hint:Show()
    h = h + 18
  else L.hint:Hide() end
  L.frame:SetHeight(h + 10)
  L.frame:ClearAllPoints(); L.frame:SetPoint("BOTTOMLEFT", v.btnCamp, "TOPLEFT", -8, 4)
  L.frame:Show()
  v.goShown = true
  return true
end
function UM.CloseGo()
  local v = UM.v
  if not (v and v.go) then return end
  v.go.frame:Hide()
  v.goShown = false
end
-- a row chosen: the ride starts (the camp also opens, as Go to camp always did)
function UM.GoChoose(dest)
  local v = UM.v
  UM.CloseGo()
  if not (v and v.m) then return false end
  local ok
  if dest == "camp" then ok = v.m:GoCamp(); UM.OpenCamp()
  elseif dest == "face" then
    ok = v.m:BackToFace()
    if not ok then UM.Float("Dig somewhere first.", v.m.r, v.m.c, UM.GREY) end
  else
    local why
    ok, why = v.m:Ride(dest)
    if why == "floor" then UM.Float("That Cart Stop has no floor now. Hang a ladder under it.", v.m.r, v.m.c, UM.GREY)
    elseif not ok then UM.Float("Your cat can't ride there.", v.m.r, v.m.c, UM.GREY) end
  end
  TCF:PlaySound("click")
  return ok
end
-- the haul bar's Go to camp: the old ride and the camp until the stops open, then the list
function UM.GoCampButton()
  local v = UM.v
  if not (v and v.m) then return end
  if UM.StopShown(v.m.sv) then
    if v.goShown then UM.CloseGo() else UM.OpenGo() end
    TCF:PlaySound("click")
    return
  end
  v.m:GoCamp(); UM.OpenCamp(); TCF:PlaySound("click")
end
local buildHaul0 = UM.BuildHaul
function UM.BuildHaul(v)
  buildHaul0(v)
  local U = TCF.UI
  v.btnCamp:SetScript("OnClick", function() UM.GoCampButton() end)
  U.Tip(v.btnCamp, function(tt)
    local sv = v.m and v.m.sv
    if sv and UM.StopShown(sv) then
      tt:AddLine("Go to...", 1, 0.82, 0)
      tt:AddLine("Free. Choose the camp, the face or one of your Cart Stops, and your cat rides there in 2 seconds at most.", 1, 1, 1, true)
    else
      tt:AddLine("Go to camp", 1, 0.82, 0)
      tt:AddLine("Free. Your cat hurries up through your tunnels to the camp by the mine mouth, in 2 seconds at most, and the camp opens.", 1, 1, 1, true)
    end
  end)
  UM.BuildGoList(v)
end
-- the list makes way for the cards, and a click on the playfield only closes it
local press0 = UM.Press
function UM.Press(button)
  local v = UM.v
  if v and v.goShown then UM.CloseGo(); return false end
  return press0(button)
end
for _, name in ipairs({ "OpenCamp", "OpenMap", "OpenJournal", "ShowWelcome" }) do
  local f0 = UM[name]
  if f0 then UM[name] = function(...) if UM.v and UM.v.goShown then UM.CloseGo() end return f0(...) end end
end
local closed0 = UM.OnClosed
function UM.OnClosed(view)
  closed0(view)
  UM.CloseGo()
end

---------------------------------------------------------------- the miner's events
do
  local ON = UM.ON
  local place0, pickup0 = ON.place, ON.pickup
  ON.place = function(v, m, ev)
    place0(v, m, ev)
    if ev.a == "stop" then
      UM.Float(string.format("Cart Stop %d of %d", MN.StopCount(m.sv), MN.STOP_MAX), ev.r - 0.6, ev.c, UM.GOLDC)
      if v.goShown then UM.OpenGo() end
    end
  end
  ON.pickup = function(v, m, ev)
    pickup0(v, m, ev)
    if ev.a == "stop" then
      UM.Float("Cart Stop picked up: its goods are back in the Bag", ev.r - 0.6, ev.c, UM.GREY)
      if v.goShown then UM.OpenGo() end
    end
  end
  -- (v2, step 8 review) the block or ladder under a stop went: the stop says it has no floor
  ON.stopfloor = function(v, m, ev)
    UM.Float(string.format("Cart Stop %d has no floor now. Hang a ladder under it to ride there.", ev.a or 0), ev.r - 0.6, ev.c, UM.GREY)
    if v.goShown then UM.OpenGo() end
  end
  local O_GOLD = { color = { 1, 0.85, 0.35 } }
  ON.town = function(v, m, ev)
    local t = MN.TOWN[ev.a]
    if not t then return end
    UM.Float(string.format("Your camp is %s now", t.a), m.r - 1, m.c, UM.GOLDC, true)
    local x, y = UM.CellXY(m.r, m.c)
    v.P:Emit(x, y, 18, "sparkle", O_GOLD)
    UM.Sound("ach")
    v.dirty, v.panelDirty = true, true
  end
end

---------------------------------------------------------------- the town on the surface (looks only)
-- { stage, art in camp_build.tga, column, size in px }: west of the Curio Cabinet (column -22), so the camp stays as it was
UM.TOWN_PIECES = {
  { 2, "well", -26, 56 }, { 2, "cabin2", -29, 88 },
  { 3, "stall", -32, 80 }, { 3, "chapel", -36, 104 },
  { 4, "saloon", -39, 96 },
  { 5, "halls", -43, 124 }, { 5, "banner", -24, 72 }, { 5, "banner", -46, 72 },
}
-- the lamp-lit street's lamps (Claim Town): the camp's Lamp Post with a glow
UM.TOWN_LAMPS = { -27, -34, -41 }
UM.TOWN_TRACK = { -1, -47 }      -- the cart track's columns (Hamlet), from beside the mouth west through the town
UM.TOWN_STREET = { -23, -47 }    -- the cobbled street's columns (Claim Town)
UM.LIFT_SIZE = 152               -- the lift tower over the mine mouth (Boomtown), behind the cells
UM.FORGE_COLS = { -7, -43 }      -- the big forge glows (Deep City): the Smelter, the halls' door
local STRIP = UM.SC + 4
function UM.BuildTown(v)
  local fx = v.gridFx
  local s = v.campSurf
  local T = { pieces = {}, lamps = {}, lampGlows = {}, rail = {}, street = {}, glows = {} }
  for i, p in ipairs(UM.TOWN_PIECES) do
    local t = fx:CreateTexture(nil, "ARTWORK", nil, p[2] == "banner" and 1 or -1)
    t:SetTexture(ART .. "camp_build"); tc(t, UM.CAMP_TC[p[2]]); t:SetSize(p[4], p[4]); t:Hide()
    T.pieces[i] = t
  end
  for i = 1, #UM.TOWN_LAMPS do
    local t = fx:CreateTexture(nil, "ARTWORK", nil, 1); t:SetTexture(ART .. "decor"); tc(t, UM.DECOR_TC.lamp_post)
    t:SetSize(UM.CELL * 1.1, UM.CELL * 1.1); t:Hide()
    T.lamps[i] = t
    local g = fx:CreateTexture(nil, "BACKGROUND"); g:SetTexture(ART .. "glow")
    if g.SetBlendMode then g:SetBlendMode("ADD") end
    g:SetVertexColor(1, 0.78, 0.4); g:SetSize(UM.CELL * 2.4, UM.CELL * 2.4); g:Hide()
    T.lampGlows[i] = g
  end
  for i = 1, STRIP do
    local t = fx:CreateTexture(nil, "BORDER", nil, 1); t:SetTexture(ART .. "props"); tc(t, UM.PROP_TC.rail)
    t:SetSize(UM.CELL, UM.CELL); t:Hide()
    T.rail[i] = t
    t = fx:CreateTexture(nil, "BORDER", nil, 0); t:SetTexture(ART .. "props"); tc(t, UM.PROP_TC.street)
    t:SetSize(UM.CELL, UM.CELL); t:Hide()
    T.street[i] = t
  end
  for i = 1, #UM.FORGE_COLS do
    local g = fx:CreateTexture(nil, "BACKGROUND"); g:SetTexture(ART .. "glow")
    if g.SetBlendMode then g:SetBlendMode("ADD") end
    g:SetVertexColor(1, 0.5, 0.18); g:SetSize(UM.CELL * 4, UM.CELL * 3.2); g:Hide()
    T.glows[i] = g
  end
  -- the lift tower stands behind the cells (the mouth's signpost and the cat in front of its legs)
  local lift = (v.backLayer or fx):CreateTexture(nil, "ARTWORK", nil, 1); lift:SetTexture(ART .. "camp_build"); tc(lift, UM.CAMP_TC.lift)
  lift:SetSize(UM.LIFT_SIZE, UM.LIFT_SIZE); lift:Hide()
  T.lift = lift
  T.breathe = 0
  s.town = T
end
local buildSurf0 = UM.BuildCampSurface
function UM.BuildCampSurface(v)
  buildSurf0(v)
  UM.BuildTown(v)
end

-- after the view moved a cell or the camp changed: the stage's pieces that are in view
local function inView(c, bC, half)
  local x = c + 0.5 - bC
  return x > -half - 1 and x < UM.SC + half + 1, x * UM.CELL
end
function UM.PlaceTown()
  local v = UM.v
  local s = v and v.campSurf
  local T = s and s.town
  if not (T and v.m) then return end
  local st = MN.TownStage(v.m.sv)
  local bR, bC = v.baseR, v.baseC
  local CELL = UM.CELL
  local show = bR <= MN.SURFACE
  local y = -(MN.SURFACE - bR + 1) * CELL + 2
  local nVis = 0
  for i, p in ipairs(UM.TOWN_PIECES) do
    local t = T.pieces[i]
    local on, x = inView(p[3], bC, p[4] / CELL / 2)
    if show and st >= p[1] and on then
      t:ClearAllPoints(); t:SetPoint("BOTTOM", v.grid, "TOPLEFT", x, y)
      t:Show()
      nVis = nVis + 1
    else t:Hide() end
  end
  for i, c in ipairs(UM.TOWN_LAMPS) do
    local on, x = inView(c, bC, 1.2)
    local t, g = T.lamps[i], T.lampGlows[i]
    if show and st >= 3 and on then
      t:ClearAllPoints(); t:SetPoint("BOTTOM", v.grid, "TOPLEFT", x, y)
      g:ClearAllPoints(); g:SetPoint("CENTER", v.grid, "TOPLEFT", x, y + CELL * 0.85)
      t:Show(); g:Show()
      nVis = nVis + 1
    else t:Hide(); g:Hide() end
  end
  -- the track and the street, one cell a texture, only over the columns in view
  local k1, k2 = 0, 0
  for i = 0, UM.SC + 1 do
    local c = bC - 1 + i
    local x = (c - bC) * CELL
    if show and st >= 2 and c <= UM.TOWN_TRACK[1] and c >= UM.TOWN_TRACK[2] and k1 < STRIP then
      k1 = k1 + 1
      local t = T.rail[k1]
      t:ClearAllPoints(); t:SetPoint("BOTTOMLEFT", v.grid, "TOPLEFT", x, y - 4)
      t:Show()
    end
    if show and st >= 3 and c <= UM.TOWN_STREET[1] and c >= UM.TOWN_STREET[2] and k2 < STRIP then
      k2 = k2 + 1
      local t = T.street[k2]
      t:ClearAllPoints(); t:SetPoint("BOTTOMLEFT", v.grid, "TOPLEFT", x, y - 6)
      t:Show()
    end
  end
  for i = k1 + 1, STRIP do T.rail[i]:Hide() end
  for i = k2 + 1, STRIP do T.street[i]:Hide() end
  T.nRail, T.nStreet = k1, k2
  for i, c in ipairs(UM.FORGE_COLS) do
    local on, x = inView(c, bC, 2)
    local g = T.glows[i]
    if show and st >= 5 and on then
      g:ClearAllPoints(); g:SetPoint("CENTER", v.grid, "TOPLEFT", x, y + CELL * 0.9)
      g:Show()
    else g:Hide() end
  end
  local on, x = inView(MN.MOUTH_COL, bC, UM.LIFT_SIZE / CELL / 2)
  if show and st >= 4 and on then
    T.lift:ClearAllPoints(); T.lift:SetPoint("BOTTOM", v.grid, "TOPLEFT", x, y - 2)
    T.lift:Show()
  else T.lift:Hide() end
  T.nVis = nVis
end
local placeCamp0 = UM.PlaceCamp
function UM.PlaceCamp()
  placeCamp0()
  UM.PlaceTown()
end
-- the glows breathe (only while some show; no garbage)
local campFrame0 = UM.CampFrame
function UM.CampFrame(e)
  campFrame0(e)
  local v = UM.v
  local T = v and v.campSurf and v.campSurf.town
  if not T then return end
  T.breathe = (T.breathe + e) % 62.83
  local a = 0.32 + 0.08 * sin(T.breathe * 1.7)
  for _, g in ipairs(T.lampGlows) do if g:IsShown() then g:SetAlpha(a) end end
  local b = 0.5 + 0.15 * sin(T.breathe * 1.1)
  for _, g in ipairs(T.glows) do if g:IsShown() then g:SetAlpha(b) end end
end

-- the readout over the town's pieces
local NAMES = { well = "The well", cabin2 = "The second cabin", stall = "The market stall", chapel = "The chapel",
                saloon = "The saloon", halls = "The stone halls", banner = "The claim's banner" }
function UM.TownAt(r, c)
  local v = UM.v
  if not (v and v.m) or r > MN.SURFACE or r < MN.SURFACE - 3 then return nil end
  local st = MN.TownStage(v.m.sv)
  for _, p in ipairs(UM.TOWN_PIECES) do
    local half = p[4] / UM.CELL / 2
    if st >= p[1] and abs(c + 0.5 - (p[3] + 0.5)) <= half - 0.2 and MN.SURFACE - r < p[4] / UM.CELL - 0.3 then return p[2] end
  end
  if st >= 4 and c == MN.MOUTH_COL and r < MN.SURFACE then return "lift" end
  return nil
end
local campReadout0 = UM.CampReadout
function UM.CampReadout(r, c)
  local own = campReadout0(r, c)
  if own then return own end
  local key = UM.TownAt(r, c)
  if not key then return nil end
  local t = MN.TOWN[MN.TownStage(UM.v.m.sv)]
  if key == "lift" then return string.format("The lift tower over the mine mouth, part of your %s.", t.name) end
  return string.format("%s, part of your %s.", NAMES[key] or "Your town", t.name)
end

---------------------------------------------------------------- the camp picture grows too
-- { stage, art, x (part of the width), size (part of the height), raised (part of the height), back }: the back row stands
-- a little higher, behind the camp's buildings, like a town up the slope; the lift tower stands over the mouth
UM.PIC_TOWN = {
  { 2, "cabin2", 0.2, 0.42, 0.2, true },
  { 3, "chapel", 0.41, 0.5, 0.22, true }, { 3, "stall", 0.66, 0.34, 0.2, true },
  { 4, "lift", 0.875, 0.56, 0.02, false }, { 4, "saloon", 0.1, 0.44, 0.2, true },
  { 5, "halls", 0.3, 0.56, 0.24, true }, { 5, "banner", 0.535, 0.4, 0.28, true },
}
local newPic0 = UM.NewCampPicture
function UM.NewCampPicture(parent, w, h, decorN)
  local p = newPic0(parent, w, h, decorN)
  local f = p.frame
  p.town = {}
  for i, q in ipairs(UM.PIC_TOWN) do
    local t
    if q[6] then t = f:CreateTexture(nil, "BACKGROUND", nil, 3 + (q[2] == "halls" and 0 or 1))
    else t = f:CreateTexture(nil, "ARTWORK", nil, q[2] == "lift" and 1 or 3) end
    t:SetTexture(ART .. "camp_build"); tc(t, UM.CAMP_TC[q[2]])
    local sz = floor(h * q[4])
    t:SetSize(sz, sz); t:SetPoint("BOTTOM", f, "TOPLEFT", w * q[3], -(p.base - h * q[5]))
    if q[6] then t:SetVertexColor(0.86, 0.88, 0.95) end
    t:Hide()
    p.town[i] = t
  end
  local refresh0 = p.Refresh
  p.Refresh = function(self, sv, force)
    local st = MN.TownStage(sv)
    if self.townSt ~= st then self.townSt = st; force = true end
    refresh0(self, sv, force)
    for i, q in ipairs(UM.PIC_TOWN) do setShown(self.town[i], st >= q[1]) end
  end
  return p
end

---------------------------------------------------------------- built once with the mine screen; the boosts
local buildPanel0 = UM.BuildPanel
function UM.BuildPanel(v)
  buildPanel0(v)
  v.itemsOpen = nil
  UM.LayoutItems(v, false)
end
if TCF.RegisterTestBoost then
  TCF.RegisterTestBoost("Mine", "minegolist", "Mine: open the Go to list", function(self)
    UM.Open()
    return UM.OpenGo()
  end)
end

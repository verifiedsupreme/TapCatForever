-- TapCatForever: Gilly, the Claim Trader, on screen (1.9.1, the mine redesign M3; MineGilly.lua holds the rules). This file:
--   her stall     on the grass just east of the mine mouth from the first minute (camp_build's "gilly"), with a purse
--                 bubble over it while the cat carries goods she buys. Point at her for the readout; click her to trade.
--   her card      over the playfield like the camp card: Sell (every good with its price and Keep, Sell all leftovers),
--                 Picks and upgrades (the next pick down to the ore, where each good is found, Smelt and make, the
--                 Whetstone, the Helmet Lamp and the Strong Haft), Your pick (the Pick Ladder's pieces) and What the mine
--                 gives. It opens only with the cat up top.
--   the trip      Go up, Back to the face, a Cart Stop ride and Go to... are instant behind a short fade to black and back
--                 (UM.FADE each way); Go up opens her card once the screen is back.
--   the moved card  once, for an account that dug before 1.9.1: picks and selling moved to Gilly, press Go up.
-- Everything is made once and reused. Her stall is placed with the camp (when the view crosses a cell or the camp changes);
-- the purse bobs a frame only while it shows, and works out whether to show only when the Bag or the camp changed.
local ADDON, TCF = ...
local floor, min, max, abs, sin, ceil = math.floor, math.min, math.max, math.abs, math.sin, math.ceil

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
local function bag() return TCF:ProfState().mats end
local function iconOf(key) local m = TCF.MAT_BY_KEY[key]; return TCF.Icon(m and m.icon or "INV_Misc_QuestionMark") end
local function small(fs, size)
  if fs.SetFont then fs:SetFont(STANDARD_TEXT_FONT or "Fonts\\FRIZQT__.TTF", size or 9, "") end
end
local function oneLine(fs) if fs.SetWordWrap then fs:SetWordWrap(false) end end

UM.FADE = 0.3           -- the trip's fade to black, and back, in seconds
UM.GILLY_SIZE = 104     -- her stall on the grass (camp_build's 128 px cell)
UM.PURSE_SIZE = 34

-- a Trade Gold price, short: "0.008", "0.19", "12.5", "1.24K"
function UM.PriceText(n)
  n = tonumber(n) or 0
  if n ~= n or n <= 0 then return "0" end
  if n < 1 then
    local digits = n >= 0.1 and 2 or 3
    if n < 0.001 then return "0.001" end
    return (string.format("%." .. digits .. "f", n):gsub("0+$", ""):gsub("%.$", ""))
  end
  if n < 100 then return (string.format("%.1f", n):gsub("%.0$", "")) end
  return TCF.FormatBig(floor(n + 0.5))
end

---------------------------------------------------------------- her stall on the grass
local buildSurf0 = UM.BuildCampSurface
function UM.BuildCampSurface(v)
  buildSurf0(v)
  local s = v.campSurf
  local fx = v.gridFx
  local st = fx:CreateTexture(nil, "ARTWORK", nil, 0); st:SetTexture(ART .. "camp_build"); tc(st, UM.CAMP_TC.gilly)
  st:SetSize(UM.GILLY_SIZE, UM.GILLY_SIZE); st:Hide()
  local pu = fx:CreateTexture(nil, "ARTWORK", nil, 3); pu:SetTexture(ART .. "camp_build"); tc(pu, UM.CAMP_TC.purse)
  pu:SetSize(UM.PURSE_SIZE, UM.PURSE_SIZE); pu:Hide()
  s.gilly, s.purse = st, pu
  s.purseT = 0
end
-- the purse's place: over Gilly's head (she stands in the right half of her picture)
UM.PURSE_DX, UM.PURSE_DY = 0.66, 0.74
local placeCamp0 = UM.PlaceCamp
function UM.PlaceCamp()
  placeCamp0()
  local v = UM.v
  local s = v and v.campSurf
  if not (s and s.gilly and v.m) then return end
  local bR, bC = v.baseR, v.baseC
  local CELL = UM.CELL
  local x = (MN.GILLY_COL - bC + 0.5) * CELL
  local y = -(MN.SURFACE - bR + 1) * CELL + 2
  local on = bR <= MN.SURFACE and x > -2 * CELL and x < (UM.SC + 2) * CELL
  if on then
    s.gilly:ClearAllPoints(); s.gilly:SetPoint("BOTTOM", v.grid, "TOPLEFT", x, y)
    s.gilly:Show()
  else s.gilly:Hide() end
  s.gx, s.gy, s.gOn = x, y, on
  UM.PlacePurse()
end
function UM.PlacePurse()
  local v = UM.v
  local s = v and v.campSurf
  if not (s and s.purse) then return end
  local show = s.gOn and v.gillyGoods and true or false
  if show then
    local bob = 2 * sin((s.purseT or 0) * 3)
    s.purse:ClearAllPoints()
    s.purse:SetPoint("BOTTOM", v.grid, "TOPLEFT", s.gx + (UM.PURSE_DX - 0.5) * UM.GILLY_SIZE, s.gy + UM.PURSE_DY * UM.GILLY_SIZE + bob)
  end
  setShown(s.purse, show)
end
-- whether she would buy something: worked out again only when the Bag or the camp changed, and only near the surface
function UM.GillyGoodsCheck()
  local v = UM.v
  if not (v and v.m) then return end
  if v.gillyRev == (TCF.mineCampRev or 0) and not v.gillyBagDirty then return end
  if not (v.baseR and v.baseR <= MN.SURFACE + 2) then return end
  v.gillyRev, v.gillyBagDirty = TCF.mineCampRev or 0, nil
  local goods = TCF:MineGillyBuys()
  if goods ~= v.gillyGoods then v.gillyGoods = goods; UM.PlacePurse() end
end
local campFrame0 = UM.CampFrame
function UM.CampFrame(e)
  campFrame0(e)
  local v = UM.v
  local s = v.campSurf
  UM.GillyGoodsCheck()
  if s and s.purse and s.purse:IsShown() then
    s.purseT = (s.purseT + e) % 62.83
    UM.PlacePurse()
  end
end
-- a drop landed in the Bag: the purse looks again (the next time the stall is in view)
local onDrop0 = UM.OnDrop
function UM.OnDrop(v, m, ev)
  if onDrop0 then onDrop0(v, m, ev) end
  v.gillyBagDirty = true
end

-- her cells on the grass: the stall's picture, a cell either side of her column
function UM.GillyAt(r, c)
  return r <= MN.SURFACE and r >= MN.SURFACE - 2 and c >= MN.GILLY_COL - 1 and c <= MN.GILLY_COL + 1
end
local campReadout0 = UM.CampReadout
function UM.CampReadout(r, c)
  if UM.GillyAt(r, c) then
    local v = UM.v
    if v and v.gillyGoods then return "Gilly, the Claim Trader. She would buy goods you carry. Click to trade." end
    return "Gilly, the Claim Trader. She buys your goods and makes your picks and upgrades. Click to trade."
  end
  return campReadout0(r, c)
end
local campClick0 = UM.CampClick
function UM.CampClick(r, c, button)
  if UM.GillyAt(r, c) then
    UM.VisitGilly()
    return true
  end
  return campClick0(r, c, button)
end

---------------------------------------------------------------- the trip: a fade to black and back
function UM.BuildFade(v)
  local f = CreateFrame("Frame", nil, v.field)
  f:SetAllPoints(v.field); MK.Level(f, v.field, 80)
  f:EnableMouse(true)
  local t = f:CreateTexture(nil, "OVERLAY"); t:SetAllPoints(); t:SetColorTexture(0, 0, 0, 1)
  f:SetAlpha(0); f:Hide()
  v.fade = f
end
-- go(): moves the cat (at full black); after(ok): once the screen is back. -> false while a trip is under way
function UM.Trip(go, after)
  local v = UM.v
  if not (v and v.m and v.fade) or v.tripPhase then return false end
  UM.CloseCards()
  UM.Lift()
  if v.hoverOn then UM.HoverOff() end
  v.tripPhase, v.tripT, v.tripGo, v.tripAfter, v.tripOk = "out", 0, go, after, nil
  v.fade:SetAlpha(0); v.fade:Show()
  return true
end
function UM.TripFrame(e)
  local v = UM.v
  local ph = v.tripPhase
  if not ph then return end
  v.tripT = v.tripT + e
  if ph == "out" then
    v.fade:SetAlpha(min(1, v.tripT / UM.FADE))
    if v.tripT >= UM.FADE then
      local go = v.tripGo
      v.tripGo = nil
      v.tripOk = go and go() or false
      v.snap, v.dirty, v.panelDirty = true, true, true
      v.tripPhase, v.tripT = "in", 0
    end
  else
    v.fade:SetAlpha(max(0, 1 - v.tripT / UM.FADE))
    if v.tripT >= UM.FADE then
      v.fade:Hide()
      local after, ok = v.tripAfter, v.tripOk
      v.tripPhase, v.tripAfter = nil, nil
      if after then after(ok) end
    end
  end
end
-- the view closed mid-trip: the cat is where it was going, the screen clear
function UM.TripFinish()
  local v = UM.v
  if not (v and v.tripPhase) then return end
  if v.tripGo then local go = v.tripGo; v.tripGo = nil; go() end
  v.tripPhase, v.tripAfter = nil, nil
  v.fade:SetAlpha(0); v.fade:Hide()
  v.snap = true
end
local onUpdate0 = UM.OnUpdate
function UM.OnUpdate(view, e)
  local v = UM.v
  if v and v.tripPhase then
    local s = tonumber(e) or 0
    if s < 0 then s = 0 elseif s > UM.MAX_STEP then s = UM.MAX_STEP end
    UM.TripFrame(s)
  end
  return onUpdate0(view, e)
end

-- every card over the playfield makes way (the trip, or another card)
function UM.CloseCards()
  local v = UM.v
  if not v then return end
  if v.campShown then UM.CloseCamp() end
  if v.mapShown and UM.CloseMap then UM.CloseMap() end
  if v.journalShown and UM.CloseJournal then UM.CloseJournal() end
  if v.welcomeShown and UM.HideWelcome then UM.HideWelcome() end
  if v.goShown and UM.CloseGo then UM.CloseGo() end
  if v.gillyShown then UM.CloseGilly() end
  if v.movedShown then UM.HideMoved() end
end

-- Go up: to Gilly's stall, then her card (tab: the page to open, key: a good to show on Sell). From the grass the cat just
-- walks over to her.
function UM.GoUp(tab, key)
  local v = UM.v
  local m = v and v.m
  if not m then return false end
  if m.r <= MN.SURFACE then return UM.VisitGilly(tab, key) end
  return UM.Trip(function() return m:GoUp() end, function(ok) if ok then UM.OpenGilly(tab, key) end end)
end
-- the cat on the grass walks to her stall, and her card opens
function UM.VisitGilly(tab, key)
  local v = UM.v
  local m = v and v.m
  if not m then return false end
  if m.r > MN.SURFACE then return UM.GoUp(tab, key) end
  -- (review) the held-up grass nearest her stand: a shaft under it would take the cat down it
  local spot = m:SurfaceSpot(MN.GILLY_STAND)
  if m.r ~= MN.SURFACE or m.c ~= spot then
    m:Press(MN.SURFACE, spot, "left"); m:Release()
  end
  return UM.OpenGilly(tab, key)
end
-- Back to the face, with the fade
function UM.GoFace()
  local v = UM.v
  local m = v and v.m
  if not m then return false end
  local f = m.sv.face
  if not (f and m:Passable(f[1], f[2])) then
    UM.Float("Dig somewhere first.", m.r, m.c, UM.GREY)
    return false
  end
  return UM.Trip(function() return m:BackToFace() end)
end
-- a Cart Stop ride (dest: a stop's number), with the fade; a stop with no floor says so and stays put
function UM.GoStop(dest)
  local v = UM.v
  local m = v and v.m
  if not m then return false end
  local r, c = MN.StopAt(m.sv, tonumber(dest) or 0)
  if not r or not m:Passable(r, c) then UM.Float("Your cat can't ride there.", m.r, m.c, UM.GREY); return false end
  if not m:Supported(r, c) then UM.Float("That Cart Stop has no floor now. Hang a ladder under it.", m.r, m.c, UM.GREY); return false end
  return UM.Trip(function() return m:Ride(dest) end)
end

-- the haul bar: Go up (Go to... once the stops open) and Back to the face
function UM.GoCampButton()
  local v = UM.v
  if not (v and v.m) then return end
  if UM.StopShown(v.m.sv) then
    if v.goShown then UM.CloseGo() else UM.OpenGo() end
    TCF:PlaySound("click")
    return
  end
  UM.GoUp(); TCF:PlaySound("click")
end
local buildHaul0 = UM.BuildHaul
function UM.BuildHaul(v)
  buildHaul0(v)
  local U = TCF.UI
  v.btnCamp:SetText("Go up")
  U.Tip(v.btnCamp, function(tt)
    local sv = v.m and v.m.sv
    if sv and UM.StopShown(sv) then
      tt:AddLine("Go to...", 1, 0.82, 0)
      tt:AddLine("Free and instant. Choose Gilly's stall up top, the face or one of your Cart Stops.", 1, 1, 1, true)
    else
      tt:AddLine("Go up", 1, 0.82, 0)
      tt:AddLine("Free and instant. Your cat goes up to Gilly's stall by the mine mouth, and her card opens: sell your goods, make your next pick and its upgrades.", 1, 1, 1, true)
    end
  end)
  v.btnFace:SetScript("OnClick", function() UM.GoFace(); TCF:PlaySound("click") end)
  U.Tip(v.btnFace, function(tt)
    tt:AddLine("Back to the face", 1, 0.82, 0)
    tt:AddLine("Free and instant. Your cat goes back to where it last dug before it went up.", 1, 1, 1, true)
  end)
end
-- a row of the Go to list (UI_MineTown.lua): Gilly's stall up top, the face or a stop
function UM.GoChoose(dest)
  local v = UM.v
  UM.CloseGo()
  if not (v and v.m) then return false end
  local ok
  if dest == "up" or dest == "camp" then ok = UM.GoUp()
  elseif dest == "face" then ok = UM.GoFace()
  else ok = UM.GoStop(dest) end
  TCF:PlaySound("click")
  return ok
end

---------------------------------------------------------------- her card
UM.GILLY_TABS = {
  { key = "sell", name = "Sell" }, { key = "picks", name = "Picks and upgrades" },
  { key = "pick", name = "Your pick" }, { key = "gives", name = "What the mine gives" },
}
UM.GILLY_X, UM.GILLY_W = 128, 504
UM.GILLY_TAB_W = 122   -- the tab buttons in the small font (the tests check every label fits; (M3 review) 4 px wider)
UM.SELL_ROWS, UM.SELL_ROW_H, UM.SELL_Y = 9, 30, -58
UM.GILLY_KEEP_STEPS = { 0, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000 }
UM.PICK_ROWS, UM.PICK_ROW_H = 6, 24
UM.PICK_BAR_W = 488
-- Smelt and make, and the two lines beside it (what it does now, what is still to dig)
UM.PICK_BTN_W, UM.PICK_ABOUT_W = 130, 350

local function sellRow(parent, i)
  local U = TCF.UI
  local r = CreateFrame("Frame", nil, parent)
  r:SetSize(UM.GILLY_W, UM.SELL_ROW_H - 2)
  local bg = r:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(1, 1, 1, i % 2 == 0 and 0.04 or 0.08)
  r.hl = r:CreateTexture(nil, "BORDER"); r.hl:SetAllPoints(); r.hl:SetColorTexture(1, 0.82, 0.3, 0.16); r.hl:Hide()
  r.icon = r:CreateTexture(nil, "ARTWORK"); r.icon:SetSize(24, 24); r.icon:SetPoint("LEFT", 3, 0); r.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  r.name = U.Text(r, "GameFontNormal", "", "LEFT"); r.name:SetPoint("TOPLEFT", 32, -2); r.name:SetWidth(178); oneLine(r.name)
  r.sub = U.Text(r, "GameFontDisableSmall", "", "LEFT"); r.sub:SetPoint("TOPLEFT", 32, -16); r.sub:SetWidth(178); oneLine(r.sub); small(r.sub, 9)
  r.have = U.Text(r, "GameFontHighlight", "", "RIGHT"); r.have:SetPoint("RIGHT", r, "LEFT", 262, 0); r.have:SetWidth(52); oneLine(r.have)
  r.less = U.Button(r, "-", 18, 18, function() UM.GillyKeepStep(r, -1) end); r.less:SetPoint("LEFT", 270, 0)
  r.keep = CreateFrame("Button", nil, r); r.keep:SetSize(46, 18); r.keep:SetPoint("LEFT", 290, 0)
  local kb = r.keep:CreateTexture(nil, "BACKGROUND"); kb:SetAllPoints(); kb:SetColorTexture(0, 0, 0, 0.55)
  r.keepText = U.Text(r.keep, "GameFontHighlightSmall", "", "CENTER"); r.keepText:SetPoint("CENTER", 0, 0); r.keepText:SetWidth(44); oneLine(r.keepText)
  r.keep:SetScript("OnClick", function() UM.GillyKeepReset(r) end)
  U.Tip(r.keep, function(tt)
    tt:AddLine("Keep", 1, 0.82, 0)
    tt:AddLine("Sell leaves this many in the Bag. Gilly starts from what your next pick and upgrades still need. Click to go back to that.", 1, 1, 1, true)
  end)
  r.more = U.Button(r, "+", 18, 18, function() UM.GillyKeepStep(r, 1) end); r.more:SetPoint("LEFT", 338, 0)
  r.each = U.Text(r, "GameFontHighlightSmall", "", "RIGHT"); r.each:SetPoint("RIGHT", r, "LEFT", 412, 0); r.each:SetWidth(54); oneLine(r.each)
  r.sell = U.Button(r, "Sell", 84, 20, function() UM.GillySell(r) end); r.sell:SetPoint("RIGHT", -4, 0)
  r:EnableMouse(true)
  U.Tip(r, function(tt) UM.GillyRowTip(tt, r) end)
  r:Hide()
  return r
end
local function pickRow(parent)
  local U = TCF.UI
  local r = {}
  local bar = CreateFrame("StatusBar", nil, parent)
  bar:SetSize(UM.PICK_BAR_W, 13)
  bar:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar"); bar:SetStatusBarColor(0.85, 0.55, 0.2)
  bar:SetMinMaxValues(0, 1)
  local bg = bar:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0, 0, 0, 0.6)
  bar.text = U.Text(bar, "GameFontHighlightSmall", "", "LEFT"); bar.text:SetPoint("LEFT", 4, 0); bar.text:SetWidth(UM.PICK_BAR_W - 70); oneLine(bar.text)
  bar.count = U.Text(bar, "GameFontHighlightSmall", "", "RIGHT"); bar.count:SetPoint("RIGHT", -4, 0); bar.count:SetWidth(90); oneLine(bar.count)
  for _, fs in ipairs({ bar.text, bar.count }) do if fs.SetFont then fs:SetFont(STANDARD_TEXT_FONT or "Fonts\\FRIZQT__.TTF", 9, "OUTLINE") end end
  bar:Hide()
  -- (a longer list's last row names the rest: a click shows them)
  bar:SetScript("OnMouseUp", function() if r.more then UM.GillyPickMore(r.more) end end)
  bar:EnableMouse(false)
  r.bar = bar
  r.where = U.Text(parent, "GameFontDisableSmall", "", "LEFT"); r.where:SetWidth(UM.PICK_BAR_W); oneLine(r.where); small(r.where, 9)
  r.where:Hide()
  return r
end
local function upRow(parent, i)
  local U = TCF.UI
  local r = CreateFrame("Frame", nil, parent)
  r:SetSize(UM.GILLY_W, 27)
  local bg = r:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(1, 1, 1, i % 2 == 0 and 0.04 or 0.08)
  r.icon = r:CreateTexture(nil, "ARTWORK"); r.icon:SetSize(22, 22); r.icon:SetPoint("LEFT", 3, 0); r.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  r.name = U.Text(r, "GameFontNormalSmall", "", "LEFT"); r.name:SetPoint("TOPLEFT", 30, -2); r.name:SetWidth(276); oneLine(r.name)
  -- (1.9.1, M4 review) its Trade Gold at the right of the name line, so the goods keep the whole line under it
  r.gold = U.Text(r, "GameFontHighlightSmall", "", "RIGHT"); r.gold:SetPoint("TOPRIGHT", -92, -2); r.gold:SetWidth(104); oneLine(r.gold)
  r.line = U.Text(r, "GameFontHighlightSmall", "", "LEFT"); r.line:SetPoint("TOPLEFT", 30, -14); r.line:SetWidth(380); oneLine(r.line); small(r.line, 9)
  r.btn = U.Button(r, "Make", 84, 20, function() UM.GillyUpgrade(r) end); r.btn:SetPoint("RIGHT", -4, 0)
  r:EnableMouse(true)
  U.Tip(r, function(tt) UM.GillyUpTip(tt, r) end)
  return r
end

function UM.BuildGilly(v)
  local U = TCF.UI
  local f = CreateFrame("Frame", nil, v.field)
  f:SetAllPoints(v.field); MK.Level(f, v.field, 42)
  f:EnableMouse(true)
  if f.EnableMouseWheel then f:EnableMouseWheel(true) end
  f:SetScript("OnMouseWheel", function(_, delta) UM.GillyScroll((tonumber(delta) or 0) > 0 and -1 or 1) end)
  f:Hide()
  local bg = f:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.06, 0.045, 0.04, 0.97)
  local g = { frame = f, tab = "picks", page = 0, rows = {}, tabs = {}, pick = {}, ups = {}, gives = {} }
  -- the left column: Gilly at her stall over a strip of sky and grass, her name, the tabs
  local sky = f:CreateTexture(nil, "BORDER"); sky:SetSize(112, 84); sky:SetPoint("TOPLEFT", 8, -8); sky:SetColorTexture(0.47, 0.68, 0.9, 1)
  local grass = f:CreateTexture(nil, "BORDER", nil, 1); grass:SetSize(112, 10); grass:SetPoint("BOTTOMLEFT", sky, "BOTTOMLEFT", 0, 0)
  grass:SetColorTexture(0.36, 0.62, 0.27, 1)
  local pic = f:CreateTexture(nil, "ARTWORK"); pic:SetSize(92, 92); pic:SetPoint("BOTTOM", sky, "BOTTOM", 2, 4)
  pic:SetTexture(ART .. "camp_build"); tc(pic, UM.CAMP_TC.gilly)
  g.sky, g.pic = sky, pic
  g.name = U.Text(f, "GameFontNormalLarge", "Gilly", "CENTER"); g.name:SetPoint("TOP", sky, "BOTTOM", 0, -4); g.name:SetWidth(112)
  g.role = U.Text(f, "GameFontHighlightSmall", "Claim Trader", "CENTER"); g.role:SetPoint("TOP", g.name, "BOTTOM", 0, -2); g.role:SetWidth(112)
  for i, t in ipairs(UM.GILLY_TABS) do
    local b = U.Button(f, t.name, UM.GILLY_TAB_W, 22, function() UM.GillyTab(t.key); TCF:PlaySound("click") end)
    b:SetPoint("TOPLEFT", 3, -132 - (i - 1) * 25)
    if b.SetNormalFontObject then b:SetNormalFontObject("GameFontNormalSmall"); b:SetHighlightFontObject("GameFontHighlightSmall") end
    b.key = t.key
    g.tabs[i] = b
  end
  g.who = U.Text(f, "GameFontDisableSmall", "", "LEFT"); g.who:SetPoint("TOPLEFT", 10, -132 - #UM.GILLY_TABS * 25 - 6); g.who:SetWidth(110)
  -- the title, its line and Close
  g.title = U.Text(f, "GameFontNormalLarge", "", "LEFT"); g.title:SetPoint("TOPLEFT", UM.GILLY_X, -9); g.title:SetWidth(420); oneLine(g.title)
  g.sub = U.Text(f, "GameFontHighlightSmall", "", "LEFT"); g.sub:SetPoint("TOPLEFT", UM.GILLY_X, -28); g.sub:SetWidth(UM.GILLY_W); oneLine(g.sub)
  local close = U.Button(f, "Close", 64, 20, function() UM.CloseGilly(); TCF:PlaySound("click") end)
  close:SetPoint("TOPRIGHT", -8, -8)
  g.status = U.Text(f, "GameFontNormalSmall", "", "LEFT"); g.status:SetPoint("BOTTOMLEFT", UM.GILLY_X, 6); g.status:SetWidth(UM.GILLY_W); oneLine(g.status)
  ------------------------------------------------ Sell
  local sp = CreateFrame("Frame", nil, f); sp:SetPoint("TOPLEFT", UM.GILLY_X, -40); sp:SetSize(UM.GILLY_W, 336)
  g.sellPage = sp
  local function head(text, x, w, just)
    local fs = U.Text(sp, "GameFontDisableSmall", text, just or "LEFT"); fs:SetPoint("TOPLEFT", x, -4); fs:SetWidth(w)
    return fs
  end
  head("Good", 32, 120); head("In Bag", 210, 52, "RIGHT"); head("Keep", 270, 86, "CENTER"); head("Each", 358, 54, "RIGHT")
  for i = 1, UM.SELL_ROWS do
    local r = sellRow(sp, i)
    r:SetPoint("TOPLEFT", 0, -18 - (i - 1) * UM.SELL_ROW_H)
    g.rows[i] = r
  end
  local box = CreateFrame("Frame", nil, sp); box:SetSize(UM.GILLY_W, 40); box:SetPoint("TOPLEFT", 0, -18 - UM.SELL_ROWS * UM.SELL_ROW_H - 4)
  local bb = box:CreateTexture(nil, "BACKGROUND"); bb:SetAllPoints(); bb:SetColorTexture(0.16, 0.12, 0.06, 0.95)
  local be = box:CreateTexture(nil, "BORDER"); be:SetPoint("TOPLEFT"); be:SetPoint("TOPRIGHT"); be:SetHeight(1); be:SetColorTexture(1, 0.82, 0.3, 0.7)
  g.allTitle = U.Text(box, "GameFontNormal", "Sell all leftovers", "LEFT"); g.allTitle:SetPoint("TOPLEFT", 8, -5)
  g.allLine = U.Text(box, "GameFontHighlightSmall", "", "LEFT"); g.allLine:SetPoint("TOPLEFT", 8, -22); g.allLine:SetWidth(400); oneLine(g.allLine)
  g.allBtn = U.Button(box, "Sell all", 84, 22, function() UM.GillySellAll() end); g.allBtn:SetPoint("RIGHT", -4, 0)
  U.Tip(g.allBtn, function(tt)
    tt:AddLine("Sell all leftovers", 1, 0.82, 0)
    tt:AddLine("Sells the mine goods in this cat's Bag that nothing asks for now. It keeps every good's Keep amount, what your camp's builds, picks, upgrades and new decor, your mine quests, Commissions and work orders still need, the goods that make them, enough for one of each recipe and dish that uses mine goods, and your lamps.", 1, 1, 1, true)
  end)
  g.sellBox = box
  g.empty = U.Text(sp, "GameFontHighlight", "", "CENTER"); g.empty:SetPoint("TOP", sp, "TOP", 0, -120); g.empty:SetWidth(400)
  g.prev = U.Button(f, "<", 26, 20, function() UM.GillyScroll(-1); TCF:PlaySound("click") end); g.prev:SetPoint("TOPLEFT", 10, -356)
  g.next = U.Button(f, ">", 26, 20, function() UM.GillyScroll(1); TCF:PlaySound("click") end); g.next:SetPoint("TOPLEFT", 92, -356)
  g.pageText = U.Text(f, "GameFontHighlightSmall", "", "CENTER"); g.pageText:SetPoint("TOPLEFT", 36, -360); g.pageText:SetWidth(56)
  ------------------------------------------------ Picks and upgrades
  local pp = CreateFrame("Frame", nil, f); pp:SetPoint("TOPLEFT", UM.GILLY_X, -40); pp:SetSize(UM.GILLY_W, 336)
  g.picksPage = pp
  local P = g.pick
  local pbox = CreateFrame("Frame", nil, pp); pbox:SetSize(UM.GILLY_W, 216); pbox:SetPoint("TOPLEFT", 0, 0)
  local pbg = pbox:CreateTexture(nil, "BACKGROUND"); pbg:SetAllPoints(); pbg:SetColorTexture(0.14, 0.1, 0.06, 0.95)
  for _, side in ipairs({ { "TOPLEFT", "TOPRIGHT" }, { "BOTTOMLEFT", "BOTTOMRIGHT" } }) do
    local e = pbox:CreateTexture(nil, "BORDER"); e:SetPoint(side[1]); e:SetPoint(side[2]); e:SetHeight(1); e:SetColorTexture(1, 0.82, 0.3, 0.7)
  end
  P.box = pbox
  P.icon = pbox:CreateTexture(nil, "ARTWORK"); P.icon:SetSize(30, 30); P.icon:SetPoint("TOPLEFT", 6, -6)
  P.icon:SetTexture(TCF.Icon("INV_Pick_02")); P.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  P.title = U.Text(pbox, "GameFontNormalLarge", "", "LEFT"); P.title:SetPoint("TOPLEFT", 42, -6); P.title:SetWidth(450); oneLine(P.title)
  P.line = U.Text(pbox, "GameFontHighlightSmall", "", "LEFT"); P.line:SetPoint("TOPLEFT", 42, -24); P.line:SetWidth(450); oneLine(P.line)
  P.rows = {}
  for k = 1, UM.PICK_ROWS do
    local row = pickRow(pbox)
    local y = -42 - (k - 1) * UM.PICK_ROW_H
    row.bar:SetPoint("TOPLEFT", 8, y)
    row.where:SetPoint("TOPLEFT", 10, y - 13)
    P.rows[k] = row
  end
  -- under the rows: Smelt and make, what it does now and the first good still to dig
  local by = -44 - UM.PICK_ROWS * UM.PICK_ROW_H
  P.btn = U.Button(pbox, "Smelt and make", UM.PICK_BTN_W, 24, function() UM.GillyMakePick() end); P.btn:SetPoint("TOPLEFT", 8, by)
  local ax = 8 + UM.PICK_BTN_W + 8
  P.ax, P.by = ax, by
  P.about = U.Text(pbox, "GameFontHighlightSmall", "", "LEFT"); P.about:SetPoint("TOPLEFT", ax, by); P.about:SetWidth(UM.PICK_ABOUT_W); oneLine(P.about)
  P.short = U.Text(pbox, "GameFontNormalSmall", "", "LEFT"); P.short:SetPoint("TOPLEFT", ax, by - 13); P.short:SetWidth(UM.PICK_ABOUT_W); oneLine(P.short)
  U.Tip(P.btn, function(tt)
    if P.campFirst then
      tt:AddLine("Open the camp", 1, 0.82, 0)
      tt:AddLine("This pick is made at a camp building you have not built yet. Your camp's buildings work from anywhere in the mine.", 1, 1, 1, true)
      return
    end
    tt:AddLine("Smelt and make", 1, 0.82, 0)
    tt:AddLine("Smelts, fires and cuts what the pick still needs from the goods in this cat's Bag, at your camp's buildings, then hands it all in. Once everything is in, your pick is made.", 1, 1, 1, true)
    tt:AddLine("What one cat hands in stays handed in: another of your cats can bring the rest.", 0.8, 0.8, 0.8, true)
  end)
  g.upTitle = U.Text(pp, "GameFontNormal", "Upgrades for your pick", "LEFT"); g.upTitle:SetPoint("TOPLEFT", 0, -222)
  for k, u in ipairs(MN.UPGRADES) do
    local r = upRow(pp, k)
    r:SetPoint("TOPLEFT", 0, -238 - (k - 1) * 29)
    r.u = u
    r.icon:SetTexture(TCF.Icon(UM.UPGRADE_ICON[u.key]))
    g.ups[k] = r
  end
  g.after = U.Text(pp, "GameFontDisableSmall", "", "LEFT"); g.after:SetPoint("TOPLEFT", 0, -238 - #MN.UPGRADES * 29 - 2); g.after:SetWidth(UM.GILLY_W); oneLine(g.after)
  ------------------------------------------------ What the mine gives
  local gp = CreateFrame("Frame", nil, f); gp:SetPoint("TOPLEFT", UM.GILLY_X, -46); gp:SetSize(UM.GILLY_W, 330)
  g.givesPage = gp
  -- each section under the one before, however many lines its text takes
  for k = 1, 6 do
    local t = U.Text(gp, "GameFontNormal", "", "LEFT"); t:SetWidth(UM.GILLY_W); oneLine(t)
    if k == 1 then t:SetPoint("TOPLEFT", 0, 0) else t:SetPoint("TOPLEFT", g.gives[k - 1].text, "BOTTOMLEFT", 0, -9) end
    local l = U.Text(gp, "GameFontHighlightSmall", "", "LEFT"); l:SetPoint("TOPLEFT", t, "BOTTOMLEFT", 0, -3); l:SetWidth(UM.GILLY_W)
    if l.SetJustifyV then l:SetJustifyV("TOP") end
    if l.SetMaxLines then l:SetMaxLines(3) end
    g.gives[k] = { title = t, text = l }
  end
  v.gilly = g
  return g
end

-- her card opens only with the cat up top (Go up first, UM.GoUp). tab: the page; key: a good to show on Sell
function UM.OpenGilly(tab, key)
  local v = UM.v
  if not (v and v.gilly and v.m) then return false end
  if v.m.r > MN.SURFACE then return false end
  UM.CloseCards()
  UM.Lift()
  if v.hoverOn then UM.HoverOff() end
  local g = v.gilly
  if tab then
    if g.tab ~= tab then g.page = 0 end
    g.tab = tab
  elseif not v.gillyOpened then
    -- the first time a session: Sell when she would buy something, else the picks
    g.tab = v.gillyGoods and "sell" or "picks"
  end
  v.gillyOpened = true
  g.focus = key
  if key and g.tab == "sell" then
    local list, n = UM.SellList()
    for i = 1, n do if list[i] == key then g.page = floor((i - 1) / UM.SELL_ROWS) end end
  end
  g.frame:Show()
  v.gillyShown = true
  v.hintT = 0   -- (the hint clears on the next frame)
  UM.PlateFollow()
  setText(g.status, "")
  UM.RefreshGilly()
  return true
end
function UM.CloseGilly()
  local v = UM.v
  if not (v and v.gilly) then return end
  v.gilly.frame:Hide()
  v.gillyShown = false
  UM.PlateFollow()
end
-- the layer's name plate (top left of the playfield) steps aside while her card or the camp card covers the playfield, so
-- no line of it shows through behind a card's title
function UM.PlateFollow()
  local v = UM.v
  local p = v and v.wherePlate
  if not p then return end
  if v.gillyShown or v.campShown then p:Hide() else p:Show() end
end
function UM.GillyTab(key)
  local g = UM.v.gilly
  if g.tab ~= key then g.page = 0 end
  g.tab = key
  g.focus = nil
  setText(g.status, "")
  UM.RefreshGilly()
end
function UM.GillyScroll(d)
  local g = UM.v.gilly
  if g.tab == "picks" then
    -- (M3 review) a pick that takes more goods than the rows hold: the list scrolls
    local P = g.pick
    if not (P.rowsN and P.vis and P.rowsN > P.vis) then return end
    P.off = max(0, min(P.rowsN - P.vis, (P.off or 0) + d))
    UM.RefreshGilly()
    return
  end
  if g.tab ~= "sell" then return end
  g.page = max(0, g.page + d)
  UM.RefreshGilly()
end
-- the last row of a longer list, clicked: the goods it names come into view (dir 1: the ones below, -1: above)
function UM.GillyPickMore(dir)
  local P = UM.v.gilly.pick
  if not (P.rowsN and P.vis and P.rowsN > P.vis) then return end
  P.off = (dir or 1) > 0 and (P.rowsN - P.vis) or 0
  TCF:PlaySound("click")
  UM.RefreshGilly()
end

---------------------------------------------------------------- filling it
local SELL = {}
-- every mine good in this cat's Bag, in the Bag's order (a reused list)
function UM.SellList()
  local mats = bag()
  local n = 0
  for _, m in ipairs(MN.MATS) do
    if floor(tonumber(mats[m.key]) or 0) >= 1 then n = n + 1; SELL[n] = m.key end
  end
  local keys, nd = TCF:MineDeepKeys(mats)
  for i = 1, nd do n = n + 1; SELL[n] = keys[i] end
  for i = n + 1, #SELL do SELL[i] = nil end
  return SELL, n
end
local function keptFor(why, n)
  if not why or n <= 0 then return nil end
  if why == "holes" then return string.format("%s kept to fill holes", TCF.Commas(n)) end
  return "kept for the " .. why
end
function UM.RefreshGillySell(g, sv)
  local mats = bag()
  local list, n = UM.SellList()
  local keep, why = TCF:MineKeepNeeds()
  -- (M3 review) what Sell all leftovers keeps (camp builds, decor, quests, orders, recipes too): a row whose Keep is
  -- under it says so, so its own Sell is not a surprise
  local asked = TCF:MineAsked()
  local pages = max(1, ceil(n / UM.SELL_ROWS))
  g.page = min(g.page, pages - 1)
  local base = g.page * UM.SELL_ROWS
  for i, r in ipairs(g.rows) do
    local key = list[base + i]
    r.key = key
    if key then
      local m = TCF.MAT_BY_KEY[key]
      r.icon:SetTexture(iconOf(key))
      setText(r.name, TCF.UI.MineBagRowName and TCF.UI.MineBagRowName(key) or (m and m.name or key))
      local have = floor(tonumber(mats[key]) or 0)
      local k, w, own = TCF:MineKeepNow(key, keep, why)
      r.keepN, r.keepOwn = k, own
      local ask = floor(tonumber(asked[key]) or 0)
      r.askN = (ask > k and have > k) and min(have, ask) or nil
      if r.askN then setText(r.sub, string.format("Sell all keeps %s: still needed", TCF.Commas(r.askN)))
      else setText(r.sub, own and (k > 0 and "your own Keep" or "") or (keptFor(w, k) or "")) end
      setText(r.have, TCF.Commas(have))
      setText(r.keepText, TCF.Commas(k))
      setText(r.each, UM.PriceText(TCF.UI.MineSellPreview(key, 1)))
      local sellN = max(0, have - k)
      r.sell:SetText(sellN > 0 and ("Sell " .. (sellN < 1e5 and TCF.Commas(sellN) or UM.ShortCount(sellN))) or "All kept")
      r.sell:SetEnabled(sellN > 0)
      r.less:SetEnabled(k > 0)
      setShown(r.hl, g.focus == key)
      r:Show()
    else r:Hide() end
  end
  setShown(g.empty, n == 0)
  setText(g.empty, n == 0 and "Nothing to sell yet. Dig in the mine and come back with your goods." or "")
  setShown(g.prev, pages > 1); setShown(g.next, pages > 1); setShown(g.pageText, pages > 1)
  setText(g.pageText, string.format("%d / %d", g.page + 1, pages))
  local ln, lg = TCF:MineLeftoverPreview(asked)
  setText(g.allLine, ln > 0 and string.format("%s goods nothing asks for now: about %s Trade Gold.",
    TCF.Commas(ln), UM.PriceText(lg * TCF:MineSellMult())) or "Nothing left over: everything here is kept or still needed.")
  g.allBtn:SetEnabled(ln > 0)
end

local ROWS, NEEDS, ROWKEY, ROWN, ROWSUB, DEEPN, SHORTROWS = {}, {}, {}, {}, {}, {}, {}
local DKIND = { ore = 1, bar = 2, stone = 3 }
local function deepOrder(a, b)
  local ka, ta = MN.DeepOf(a)
  local kb, tb = MN.DeepOf(b)
  if ka ~= kb then return ka < kb end
  return DKIND[ta] < DKIND[tb]
end
-- "Iron Bars, Iron Ore and Coal" from keys[a..b]; room: est px in the normal font. A longer list names what fits, then
-- "and 2 more"
local NAMES = {}
function UM.NameList(keys, a, b, room)
  local n = 0
  for i = a, b do n = n + 1; NAMES[n] = MN.MatName(keys[i], 2) end
  local out = MN.JoinAnd(NAMES, n)
  if room and n > 1 and UM.EstW(out) > room then
    for keep = n - 1, 1, -1 do
      out = table.concat(NAMES, ", ", 1, keep) .. string.format(" and %d more", n - keep)
      if UM.EstW(out) <= room then break end
    end
  end
  for i = 1, n do NAMES[i] = nil end
  return out
end
-- Still to dig's list from { key, n } rows: "75 Rough Stone and 74 Tin Ore" (the line says dug, so the names leave out
-- "(dug)"); too long for room (px, the small font), the names alone (the rows above have the counts), then what fits
-- and "and 2 more". -> the list, and whether the counts were left out to fit
local DIGP = {}
local function digName(key) return (MN.MatName(key, 2):gsub(" %(dug%)", "")) end
function UM.DigList(rows, n, room)
  for i = 1, n do DIGP[i] = TCF.Commas(rows[i][2]) .. " " .. digName(rows[i][1]) end
  local out, cut = MN.JoinAnd(DIGP, n), false
  if UM.EstW(out, UM.SMALL) > room then
    cut = true
    for i = 1, n do DIGP[i] = digName(rows[i][1]) end
    out = MN.JoinAnd(DIGP, n)
    if n > 1 and UM.EstW(out, UM.SMALL) > room then
      for keep = n - 1, 1, -1 do
        out = table.concat(DIGP, ", ", 1, keep) .. string.format(" and %d more", n - keep)
        if UM.EstW(out, UM.SMALL) <= room then break end
      end
    end
  end
  for i = 1, n do DIGP[i] = nil end
  return out, cut
end
local function nextPick(sv)
  local _, cur = MN.PickOf(sv)
  return MN.Pick(cur + 1), cur
end
-- Still to dig on one line under what Smelt and make does, or (two) on both lines beside the button
function UM.PickShortLines(P, two)
  if (P.two or false) == two then return end
  P.two = two
  P.short:ClearAllPoints(); P.short:SetPoint("TOPLEFT", P.ax, P.by - (two and 0 or 13))
  if P.short.SetWordWrap then P.short:SetWordWrap(two) end
  setShown(P.about, not two)
end
function UM.RefreshGillyPicks(g, sv, m)
  local P = g.pick
  local mats = bag()
  local np, cur = nextPick(sv)
  local p = MN.Pick(cur) or MN.PICKS[1]
  if not np then
    setText(P.title, "Your pick: " .. p.name)
    setText(P.line, "There is no pick past this one.")
    for _, row in ipairs(P.rows) do row.bar:Hide(); row.where:Hide(); row.more = nil end
    P.btn:Hide(); setText(P.about, ""); setText(P.short, ""); UM.PickShortLines(P, false)
    P.def, P.rowsN, P.vis, P.off = nil, nil, nil, 0
  else
    local def, pwhy = MN.Project(sv, np.pkey)
    P.def = def
    -- a new pick's list starts at its top
    if P.offFor ~= np.pkey then P.offFor, P.off = np.pkey, 0 end
    local home = MN.Layer(np.home)
    local at = MN.LevelName("smelter", np.smelter or 1)
    setText(P.title, "Next: " .. np.name)
    setText(P.line, string.format("Power %s (yours: %s). Made for %s, at %s.", UM.PowerText(np.power), UM.PowerText(p.power),
      home and MN.WhereName(np.home) or "the mine", at ~= "" and at or "your camp"))
    -- the cost, then the goods that make what is short ("Copper Ore for the bars")
    local n = MN.CostRows(MN.ProjectCost(sv, def), ROWS)
    local k = 0
    for i = 1, n do
      k = k + 1
      ROWKEY[k], ROWN[k], ROWSUB[k] = ROWS[i][1], ROWS[i][2], false
    end
    for key in pairs(NEEDS) do NEEDS[key] = nil end
    for key, x in pairs(MN.ProjectNeeds(sv, mats, np.pkey)) do NEEDS[key] = x end
    -- (M3 review) a Deep's goods are not in MN.MATS (MN.MAT builds them when asked, so it can't tell them apart):
    -- MN.DeepOf finds them, in the Bag's order
    local nd = 0
    for key in pairs(NEEDS) do if MN.DeepOf(key) then nd = nd + 1; DEEPN[nd] = key end end
    for i = nd + 1, #DEEPN do DEEPN[i] = nil end
    table.sort(DEEPN, deepOrder)
    -- the goods that make the rest, every one: the ones still short first (the bars before their ore), then the ones in
    -- hand. More than the rows hold scroll (UM.GillyScroll), and the last row says what is out of sight
    local cost = MN.ProjectCost(sv, def)
    for pass = 1, 2 do
      for _, mt in ipairs(MN.MATS) do
        local x = NEEDS[mt.key]
        local short = x and floor(tonumber(mats[mt.key]) or 0) < x
        if x and not cost[mt.key] and (short == (pass == 1)) then k = k + 1; ROWKEY[k], ROWN[k], ROWSUB[k] = mt.key, x, true end
      end
      for i = 1, nd do
        local key = DEEPN[i]
        local x = NEEDS[key]
        local short = floor(tonumber(mats[key]) or 0) < x
        if not cost[key] and (short == (pass == 1)) then k = k + 1; ROWKEY[k], ROWN[k], ROWSUB[k] = key, x, true end
      end
    end
    -- what is still to dig: every good short and made by no recipe (of all the needs, shown or not; NEEDS counts what is
    -- still to hand in of the cost, so the Bag alone is measured against it)
    local ns = 0
    for i = 1, #MN.MATS + nd do
      local key = i <= #MN.MATS and MN.MATS[i].key or DEEPN[i - #MN.MATS]
      local x = NEEDS[key]
      local have = floor(tonumber(mats[key]) or 0)
      if x and have < x and not MN.RefineFor(key) then
        ns = ns + 1
        local row = SHORTROWS[ns] or {}
        SHORTROWS[ns] = row
        row[1], row[2] = key, x - have
      end
    end
    -- the rows in view: all of them, or (a longer list) UM.PICK_ROWS - 1 from the scroll and a last row for the rest
    local vis = k
    if k > UM.PICK_ROWS then
      vis = UM.PICK_ROWS - 1
      P.off = max(0, min(P.off or 0, k - vis))
    else P.off = 0 end
    P.rowsN, P.vis = k, vis
    for i, row in ipairs(P.rows) do
      local j = (P.off or 0) + i
      row.more = nil
      if i <= vis then
        local key, need = ROWKEY[j], ROWN[j]
        local have
        if ROWSUB[j] then have = floor(tonumber(mats[key]) or 0)
        else have = MN.Paid(sv, np.pkey, key) + floor(tonumber(mats[key]) or 0) end
        local bar = row.bar
        bar:SetMinMaxValues(0, max(1, need)); bar:SetValue(min(have, need))
        local done = have >= need
        bar:SetStatusBarColor(done and 0.3 or 0.85, done and 0.75 or 0.55, done and 0.3 or 0.2)
        local name = MN.MatName(key, need)
        setText(bar.text, ROWSUB[j] and ("   " .. name .. " to make them") or (TCF.Commas(need) .. " " .. name))
        bar.text:SetWidth(UM.PICK_BAR_W - 100)
        setText(bar.count, string.format("%s / %s", TCF.Commas(min(have, need)), TCF.Commas(need)))
        setText(row.where, (ROWSUB[j] and "   " or "") .. MN.GoodWhere(key))
        bar:EnableMouse(false)
        bar:Show(); row.where:Show()
      elseif i == vis + 1 and k > vis then
        -- the rest: the ones below the view, else the ones above it
        local off = P.off or 0
        local below = k - off - vis
        local a, b = off + vis + 1, k
        if below <= 0 then a, b = 1, off end
        local bar = row.bar
        row.more = below > 0 and 1 or -1
        bar:SetMinMaxValues(0, 1); bar:SetValue(0)
        bar:SetStatusBarColor(0.5, 0.5, 0.5)
        local head = string.format("%d more %s: ", b - a + 1, below > 0 and "below" or "above")
        setText(bar.text, head .. UM.NameList(ROWKEY, a, b, (UM.PICK_BAR_W - 12) * 12 / 9 - UM.EstW(head)))
        bar.text:SetWidth(UM.PICK_BAR_W - 12)
        setText(bar.count, "")
        setText(row.where, "Scroll the list, or click this line, to see them.")
        bar:EnableMouse(true)
        bar:Show(); row.where:Show()
      else row.bar:Hide(); row.where:Hide() end
    end
    for i = k + 1, #ROWKEY do ROWKEY[i], ROWN[i], ROWSUB[i] = nil, nil, nil end
    local made, could, left, why = MN.SmeltPreview(TCF, sv, np.pkey)
    P.btn:Show()
    -- (M3 review) a pick made at a camp building not built yet: the button opens the camp (in either layout)
    P.campFirst = pwhy ~= nil and pwhy ~= "done"
    if P.campFirst then
      P.btn:SetEnabled(true)
      P.btn:SetText("Open the camp")
    else
      P.btn:SetEnabled(why == nil and (made > 0 or could > 0))
      P.btn:SetText(why == nil and could >= left and left > 0 and "Smelt and make" or (made > 0 and "Smelt and hand in" or "Hand in"))
    end
    if pwhy == "done" then
      setText(P.about, "Made.")
    elseif pwhy then
      setText(P.about, UM.NeedsText(pwhy) .. " Build it at your camp first.")
    elseif could >= left and left > 0 then
      setText(P.about, string.format("You have everything: Gilly has the %s made.", np.name))
    elseif made > 0 or could > 0 then
      setText(P.about, "Smelts what it can, then hands in what you have.")
    else
      setText(P.about, "Nothing to hand in yet. Any of your cats can bring goods.")
    end
    local two = false
    if ns > 0 then
      -- (a tenth of the line kept spare: the estimate runs a little narrow on long lists of names). A list too long for
      -- its line takes the line above too, after the camp building the pick waits for if there is one
      local room = UM.PICK_ABOUT_W * 0.9 - UM.EstW("Still to dig: .", UM.SMALL)
      local list, cut = UM.DigList(SHORTROWS, ns, room)
      local head = ""
      if cut then
        two = true
        head = pwhy and pwhy ~= "done" and (UM.NeedsText(pwhy) .. " ") or ""
        list = UM.DigList(SHORTROWS, ns, room + UM.PICK_ABOUT_W * 0.8 - UM.EstW(head, UM.SMALL))
      end
      setText(P.short, head .. "Still to dig: " .. list .. ".")
      if two then setText(P.about, "") end
    else setText(P.short, "") end
    UM.PickShortLines(P, two)
  end
  -- the upgrades: each line's next rank
  for _, r in ipairs(g.ups) do
    local u = r.u
    local rank = MN.RankOf(sv, u.key)
    local what
    if u.key == "whet" then what = string.format("+%d%% pick power", floor(MN.N.WHET * 100 + 0.5))
    elseif u.key == "lamp" then what = string.format("light reaches %d cells", MN.N.LIGHT[min(#MN.N.LIGHT, rank + 2)])
    else what = string.format("a swing takes %.2f s", MN.N.HAFT[min(#MN.N.HAFT, rank + 2)]) end
    r.def = nil
    if rank >= u.ranks then
      setText(r.name, string.format("%s %d of %d", u.name, rank, u.ranks))
      setText(r.line, u.key == "whet" and "Every rank is made. Your next pick starts again at 0." or "Every rank is made.")
      setText(r.gold, "")
      r.btn:Hide()
    else
      local def, why = MN.Project(sv, u.pkeys[rank + 1])
      r.def = def
      setText(r.name, string.format("%s %d of %d, next: %s", u.name, rank, u.ranks, what))
      local cost = MN.ProjectCost(sv, def)
      local n = MN.CostRows(cost, ROWS)
      local parts = {}
      for i = 1, n do
        local key, need = ROWS[i][1], ROWS[i][2]
        local have = MN.Paid(sv, def.pkey, key) + floor(tonumber(mats[key]) or 0)
        parts[#parts + 1] = string.format("%s/%s %s", TCF.Commas(min(have, need)), TCF.Commas(need), MN.MatName(key, need))
      end
      -- (1.9.1, M4) and its Trade Gold on the name line, white when this cat has it, red when short
      local gold, _, canPay = TCF:MineGoldNow(sv, def)
      setText(r.gold, gold > 0 and ((canPay and "|cffffffff" or "|cffff7a5a") .. TCF.FormatBig(gold) .. " Trade Gold|r") or "")
      local takes = table.concat(parts, ", ", 1, n)
      setText(r.line, why and (UM.NeedsText(why) .. " " .. takes) or ("Takes " .. takes))
      local made, could, left = MN.SmeltPreview(TCF, sv, def.pkey)
      r.btn:SetText(could >= left and canPay and "Make" or "Hand in")
      r.btn:SetEnabled(why == nil and (made > 0 or could > 0 or (left <= 0 and canPay)))
      r.btn:Show()
    end
  end
  -- after the next pick
  local after = np and MN.Pick(cur + 2)
  if after then
    local home = MN.Layer(after.home)
    setText(g.after, string.format("After it: the %s, power %s, made for %s.", after.name, UM.PowerText(after.power),
      home and MN.WhereName(after.home) or "deeper down"))
  else setText(g.after, "") end
end

function UM.RefreshGillyGives(g, sv)
  local list, n = MN.GivesLines(TCF, sv)
  for k, s in ipairs(g.gives) do
    local l = list[k]
    if k <= n and l then setText(s.title, l[1]); setText(s.text, l[2]); s.title:Show(); s.text:Show()
    else s.title:Hide(); s.text:Hide() end
  end
end

-- "Made at the Kiln." -> "Needs the Kiln." (a project's reason, short)
function UM.NeedsText(why)
  local at = why and why:match("^Made at (.+)%.$")
  if at then return "Needs " .. at .. "." end
  return why or ""
end
local TITLES = { sell = "Sell your goods", picks = "Picks and upgrades", pick = "Your pick", gives = "What the mine gives" }
function UM.RefreshGilly()
  local v = UM.v
  local g = v and v.gilly
  if not (g and v.gillyShown and v.m) then return end
  local m = v.m
  local sv = m.sv
  for _, b in ipairs(g.tabs) do if b.key == g.tab then b:LockHighlight() else b:UnlockHighlight() end end
  local cl = TCF.CLASS_BY_KEY and TCF.CLASS_BY_KEY[TCF.db.class]
  local catName = cl and cl.name or "cat"
  setText(g.who, string.format("Gilly buys from and makes with what is in your %s's Bag.", catName))
  setText(g.title, TITLES[g.tab] or "")
  local sub
  if g.tab == "sell" then sub = string.format("Prices follow your %s's income. Keep saves goods.", catName)
  elseif g.tab == "picks" then sub = "Bring the goods and Gilly has your pick made at your camp."
  elseif g.tab == "pick" then sub = "The Pick Ladder: something always comes next."
  else sub = "Why dig: what the mine gives you and your other professions." end
  setText(g.sub, sub)
  setShown(g.sellPage, g.tab == "sell"); setShown(g.picksPage, g.tab == "picks"); setShown(g.givesPage, g.tab == "gives")
  if g.tab ~= "sell" then g.prev:Hide(); g.next:Hide(); g.pageText:Hide() end
  if g.tab == "sell" then UM.RefreshGillySell(g, sv)
  elseif g.tab == "picks" then UM.RefreshGillyPicks(g, sv, m)
  elseif g.tab == "gives" then UM.RefreshGillyGives(g, sv) end
  if UM.RefreshLadder then UM.RefreshLadder(g.tab == "pick") end
end

---------------------------------------------------------------- its buttons
function UM.GillyKeepStep(r, dir)
  if not r.key then return end
  local cur = r.keepN or 0
  local steps, nxt = UM.GILLY_KEEP_STEPS, 0
  if dir > 0 then
    nxt = steps[#steps]
    for _, x in ipairs(steps) do if x > cur then nxt = x; break end end
  else
    for _, x in ipairs(steps) do if x < cur then nxt = x end end
  end
  -- Keep 0 is a Keep of its own (the default may be more), so it is written as 0, not cleared
  local sv = TCF:MineState()
  if type(sv.keep) ~= "table" then sv.keep = {} end
  if nxt <= 0 then sv.keep[r.key] = 0 else TCF:MineSetKeep(r.key, nxt) end
  -- (M3 review) a Keep changes what she would buy: the purse looks again
  UM.v.gillyBagDirty = true
  TCF:PlaySound("click")
  UM.RefreshGilly()
end
function UM.GillyKeepReset(r)
  if not r.key then return end
  local sv = TCF:MineState()
  if type(sv.keep) == "table" then sv.keep[r.key] = nil end
  UM.v.gillyBagDirty = true
  TCF:PlaySound("click")
  UM.RefreshGilly()
end
local function say(msg)
  local v = UM.v
  if v and v.gilly then setText(v.gilly.status, msg or "") end
end
function UM.GillySell(r)
  if not r.key then return end
  local key = r.key
  local gold, n = TCF:MineGillySell(key)
  if n > 0 then say(string.format("Sold %s %s for %s Trade Gold.", TCF.Commas(n), MN.MatName(key, n), UM.PriceText(gold)))
  else say("Nothing to sell: the Bag holds no more than you keep.") end
  UM.v.panelDirty = true
  UM.RefreshGilly()
end
function UM.GillySellAll()
  local gold, n = TCF:MineSellLeftovers()
  if n > 0 then say(string.format("Sold %s leftover goods for %s Trade Gold.", TCF.Commas(n), UM.PriceText(gold)))
  else say("Nothing left over to sell.") end
  UM.v.panelDirty = true
  UM.RefreshGilly()
end
-- the status line after Smelt and make (one line of 504 px: the list of what is still to come names what fits)
local LEFTROWS = {}
local function madeText(made, handed, done, why, def)
  if done then return string.format("%s: done.", def.name) end
  if why == "gold" then return TCF:MineGoldWhy(TCF:MineState(), def) end
  if handed <= 0 then
    local head = made > 0 and string.format("Made %s goods at your camp. ", TCF.Commas(made)) or ""
    if why == "none" then return head .. "This cat's Bag has none of what it still needs." end
    return head .. (why or "")
  end
  local sv = TCF:MineState()
  local head = made > 0 and string.format("Made %s goods, handed in %s. Still to come: ", TCF.Commas(made), TCF.Commas(handed))
    or string.format("Handed in %s goods. Still to come: ", TCF.Commas(handed))
  local n = MN.CostRows(MN.ProjectCost(sv, def), ROWS)
  local k = 0
  for i = 1, n do
    local left = ROWS[i][2] - MN.Paid(sv, def.pkey, ROWS[i][1])
    if left > 0 then
      k = k + 1
      local row = LEFTROWS[k] or {}
      LEFTROWS[k] = row
      row[1], row[2] = ROWS[i][1], left
    end
  end
  return head .. UM.CampCountList(LEFTROWS, k, UM.GILLY_W - 6 - UM.EstW(head .. ".", UM.SMALL)) .. "."
end
function UM.GillyMakePick()
  local v = UM.v
  local P = v.gilly.pick
  local def = P.def
  if not def then return end
  if P.campFirst then UM.OpenCamp("build"); return end
  local made, handed, done, why = TCF:MineSmeltAndMake(def.pkey)
  if done then UM.Sound("ach") elseif handed > 0 or made > 0 then UM.Sound("loot") end
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  v.panelDirty = true
  UM.RefreshGilly()
  say(madeText(made, handed, done, why, def))
end
function UM.GillyUpgrade(r)
  local v = UM.v
  local def = r.def
  if not def then return end
  local made, handed, done, why = TCF:MineSmeltAndMake(def.pkey)
  if done then UM.Sound("ach") elseif handed > 0 or made > 0 then UM.Sound("loot") end
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  v.panelDirty = true
  UM.RefreshGilly()
  say(madeText(made, handed, done, why, def))
end
function UM.GillyRowTip(tt, r)
  local key = r.key
  if not key then return end
  local m = TCF.MAT_BY_KEY[key]
  tt:AddLine(m and m.name or key, 1, 0.82, 0)
  tt:AddLine(MN.GoodWhere(key) .. ".", 1, 1, 1, true)
  if r.askN then
    tt:AddLine(string.format("Sell all leftovers keeps %s of these: your camp, quests, orders or recipes still need them. This row's Sell goes by its Keep.",
      TCF.Commas(r.askN)), 1, 0.6, 0.3, true)
  end
  local use = TCF.UI.MineBagUseLine and TCF.UI.MineBagUseLine(key)
  if use then tt:AddLine(use, 0.4, 1, 0.4, true) end
  tt:AddLine(string.format("Sells for %s Trade Gold each (about %s seconds of this cat's income).", UM.PriceText(TCF.UI.MineSellPreview(key, 1)),
    TCF.UI.MineSecsText(MN.SellSecs(key, TCF:MineSellPick()))), 1, 0.82, 0.3, true)
  local waits = TCF.UI.MineSellWaitPick(key)
  if waits then tt:AddLine(string.format("It sells for more once you make the %s.", waits.name), 1, 0.82, 0.3, true) end
end
function UM.GillyUpTip(tt, r)
  local u = r.u
  tt:AddLine(u.name, 1, 0.82, 0)
  if u.key == "whet" then tt:AddLine("Each rank makes your pick 5% stronger. Made at the Mason's Bench from the stone your pick digs for its next pick. It starts again on each new pick.", 1, 1, 1, true)
  elseif u.key == "lamp" then tt:AddLine("Your helmet lamp lights further. Made at the Kiln from Glass, Coal and a gem.", 1, 1, 1, true)
  else tt:AddLine("Your cat swings faster. Made at the Smelter from bars.", 1, 1, 1, true) end
  tt:AddLine("Make smelts what it needs first, like Smelt and make for a pick.", 0.8, 0.8, 0.8, true)
  local sv = TCF:MineState()
  if r.def then
    local gold, secs = TCF:MineProjectGold(sv, r.def)
    if gold > 0 then
      tt:AddLine(string.format("This rank also takes %s Trade Gold, about %s of this cat's income, paid with the last goods.", TCF.FormatBig(gold), MN.DurText(secs)), 1, 0.82, 0.3, true)
    end
  end
end

---------------------------------------------------------------- the one-time card: picks and selling moved to Gilly
function UM.BuildMoved(v)
  local U = TCF.UI
  local f = CreateFrame("Frame", nil, v.field)
  f:SetSize(460, 176); f:SetPoint("CENTER", v.field, "CENTER", 0, 10); MK.Level(f, v.field, 46)
  f:EnableMouse(true)
  f:Hide()
  local bg = f:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.07, 0.05, 0.04, 0.97)
  local edge = f:CreateTexture(nil, "BORDER"); edge:SetPoint("TOPLEFT"); edge:SetPoint("TOPRIGHT"); edge:SetHeight(2); edge:SetColorTexture(1, 0.82, 0.3, 0.8)
  local pic = f:CreateTexture(nil, "ARTWORK"); pic:SetSize(84, 84); pic:SetPoint("TOPLEFT", 10, -10)
  pic:SetTexture(ART .. "camp_build"); tc(pic, UM.CAMP_TC.gilly)
  local M = { frame = f }
  M.title = U.Text(f, "GameFontNormal", "Gilly, the Claim Trader, has a stall up top", "LEFT"); M.title:SetPoint("TOPLEFT", 102, -14); M.title:SetWidth(346)
  M.line1 = U.Text(f, "GameFontHighlight", "Picks, upgrades and selling moved to her, by the mine mouth. Go up is free and instant, and Back to the face brings your cat right back here.", "LEFT")
  M.line1:SetPoint("TOPLEFT", M.title, "BOTTOMLEFT", 0, -6); M.line1:SetWidth(346)
  M.line2 = U.Text(f, "GameFontHighlightSmall", "Your camp's buildings still work from anywhere: click the camp picture.", "LEFT")
  M.line2:SetPoint("TOPLEFT", M.line1, "BOTTOMLEFT", 0, -6); M.line2:SetWidth(346)
  M.up = U.Button(f, "Go up", 120, 22, function() UM.MovedButton("up") end); M.up:SetPoint("BOTTOMLEFT", 102, 12)
  M.later = U.Button(f, "Later", 80, 22, function() UM.MovedButton("later") end); M.later:SetPoint("BOTTOMRIGHT", -14, 12)
  v.moved = M
end
function UM.ShowMoved()
  local v = UM.v
  if not (v and v.moved and v.m) then return false end
  UM.CloseCards()
  UM.Lift()
  if v.hoverOn then UM.HoverOff() end
  -- (M3 review) the camp picture is on the side panel; the compact layout folds that away, and the Bag's Open the camp
  -- is the way there
  setText(v.moved.line2, v.compact and "Your camp's buildings still work from anywhere: press Open the camp in the Bag."
    or "Your camp's buildings still work from anywhere: click the camp picture.")
  v.moved.frame:Show()
  v.movedShown = true
  MN.GillyMovedSeen(v.m.sv)
  return true
end
function UM.HideMoved()
  local v = UM.v
  if not (v and v.moved) then return end
  v.moved.frame:Hide()
  v.movedShown = false
end
function UM.MovedButton(which)
  UM.HideMoved()
  if which == "up" then UM.GoUp("picks") end
  TCF:PlaySound("click")
end

---------------------------------------------------------------- the rest of the screen follows
-- the cards: one at a time
for _, name in ipairs({ "OpenCamp", "OpenMap", "OpenJournal", "ShowWelcome" }) do
  local f0 = UM[name]
  if f0 then
    UM[name] = function(...)
      local v = UM.v
      if v and v.tripPhase then return false end
      if v and v.gillyShown then UM.CloseGilly() end
      if v and v.movedShown then UM.HideMoved() end
      return f0(...)
    end
  end
end
for _, name in ipairs({ "OpenCamp", "CloseCamp" }) do
  local f0 = UM[name]
  if f0 then
    UM[name] = function(...)
      local a, b = f0(...)
      UM.PlateFollow()
      return a, b
    end
  end
end
-- nothing to point at while her card covers the playfield (as for the camp card, UI_MinePanel.lua)
local hintNow0 = UM.HintNow
function UM.HintNow(v, m)
  if v and v.gillyShown then return "" end
  return hintNow0(v, m)
end
-- no clicks or readout through her card, the moved card or the fade
local press0 = UM.Press
function UM.Press(button)
  local v = UM.v
  if v and (v.gillyShown or v.movedShown or v.tripPhase) then return false end
  return press0(button)
end
local hover0 = UM.UpdateHover
function UM.UpdateHover(force)
  local v = UM.v
  if v.gillyShown or v.movedShown or v.tripPhase then
    if v.hoverOn then UM.HoverOff() end
    return
  end
  return hover0(force)
end
local wheel0 = UM.Wheel
function UM.Wheel(delta)
  local v = UM.v
  if v and v.gillyShown then UM.GillyScroll((tonumber(delta) or 0) > 0 and -1 or 1); return end
  if v and (v.movedShown or v.tripPhase) then return end
  return wheel0(delta)
end
-- the camp changed (a sale, a hand-in): the open card follows
local campFrame1 = UM.CampFrame
function UM.CampFrame(e)
  local v = UM.v
  local rev = v.campRev
  campFrame1(e)
  if rev ~= v.campRev and v.gillyShown then UM.RefreshGilly() end
end
-- the Pick Ladder lives on her card now: the pick on the side panel, the welcome back card and the Deep Anvil open it there
function UM.OpenLadder() return UM.GoUp("pick") end
-- NEXT's Hand in: a pick is Gilly's, so from below it takes the cat up to her
local nextHand0 = UM.NextHandIn
function UM.NextHandIn()
  local v = UM.v
  local m = v and v.m
  if m then
    local _, _, kind = MN.NextGoal(m.sv)
    if kind == "pick" and m.r > MN.SURFACE then return UM.GoUp("picks") end
  end
  return nextHand0()
end
-- (M3 review) the compact HUD's NEXT line: a pick is Gilly's (up top, her Picks page), a build the camp's
local hudNextClick0 = UM.HudNextClick
function UM.HudNextClick()
  local v = UM.v
  local m = v and v.m
  if m then
    local _, _, kind = MN.NextGoal(m.sv)
    if kind == "pick" then return UM.GoUp("picks") end
  end
  return hudNextClick0()
end
local hudNextTip0 = UM.HudNextTip
function UM.HudNextTip(tt)
  local v = UM.v
  local m = v and v.m
  if m then
    local name, _, kind = MN.NextGoal(m.sv)
    if kind == "pick" then
      tt:AddLine(name and ("Next: " .. name) or "Your next pick", 1, 0.82, 0)
      tt:AddLine(m.r > MN.SURFACE and "Click to go up to Gilly's stall: she has your picks made from what you dig."
        or "Click to see it at Gilly's stall: she has your picks made from what you dig.", 1, 1, 1, true)
      return
    end
  end
  return hudNextTip0(tt)
end
local nextRefresh0 = UM.NextHandRefresh
function UM.NextHandRefresh(pkey, bars)
  nextRefresh0(pkey, bars)
  local v = UM.v
  local m = v and v.m
  if not (m and v.nextHand and pkey) then return end
  local def = MN.PROJECTS[pkey]
  if def and def.kind == "pick" and m.r > MN.SURFACE then
    v.nextHand:SetText("Go up")
    v.nextHand:SetEnabled(true)
  end
end
function UM.NextTip(tt)
  local v = UM.v
  local m = v and v.m
  if not m then return end
  local name, _, kind = MN.NextGoal(m.sv)
  tt:AddLine(name and ("Next: " .. name) or "Everything is built", 1, 0.82, 0)
  if kind == "pick" then
    tt:AddLine("Gilly, up top by the mine mouth, has your picks made at your camp from what you dig. Deeper rock breaks in fewer swings with a better pick.", 1, 1, 1, true)
  elseif kind == "build" then
    tt:AddLine("The next building for your camp by the mine mouth.", 1, 1, 1, true)
  end
  if kind then
    tt:AddLine("The bars count what was handed in already and what this cat's Bag holds. Hand in gives what this cat has; the rest can come later from any of your cats.", 0.8, 0.8, 0.8, true)
  end
end

-- the view opens: the moved card, once, for an account that dug before Gilly came; the view closes: everything finishes
local opened0 = UM.OnOpened
function UM.OnOpened(view)
  opened0(view)
  local v = UM.v
  local sv = v.m and v.m.sv
  v.gillyBagDirty = true
  if sv and MN.GillyMovedDue(sv) then UM.ShowMoved()
  elseif sv then MN.GillyMovedSeen(sv) end
end
local closed0 = UM.OnClosed
function UM.OnClosed(view)
  UM.TripFinish()
  closed0(view)
  UM.CloseGilly()
  UM.HideMoved()
end

-- built once with the mine screen (UM.BuildPanel calls UM.BuildGilly between the camp and the Pick Ladder)
local buildPanel0 = UM.BuildPanel
function UM.BuildPanel(v)
  buildPanel0(v)
  UM.BuildFade(v)
  UM.BuildMoved(v)
end

---------------------------------------------------------------- test mode boosts (TestTools.lua)
if TCF.RegisterTestBoost then
  TCF.RegisterTestBoost("Mine", "minegillyopen", "Mine: Gilly's card (the cat goes up)", function(self)
    UM.Open()
    local v = UM.v
    if v.m and v.m.r > MN.SURFACE then v.m:GoUp(); v.snap = true end
    return UM.OpenGilly()
  end)
  TCF.RegisterTestBoost("Mine", "minegillymoved", "Mine: show the card that says picks and selling moved to Gilly", function(self)
    UM.Open()
    return UM.ShowMoved()
  end)
end

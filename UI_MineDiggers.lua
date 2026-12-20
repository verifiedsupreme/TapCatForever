-- TapCatForever: the hired diggers on screen (1.9.1, the mine redesign M4; MineDiggers.lua holds the rules). This file:
--   their cart   on the grass just east of Gilly's stall (camp_build's "digcart", a digger kitten in a miner's helmet by a
--                mine cart), with the heap of their haul in it ("dighaul") while it holds goods. Point at it for the readout,
--                click it for their page. The decor slots start two columns further east (UI_MineCamp.lua's UM.SlotCol).
--   their page   on Gilly's card, "Your diggers": the crew, where they dig and how fast, the cart (how full, Take the haul),
--                the four upgrades (Hire, Faster, Bigger cart, Deeper) with their Trade Gold, the layer they work, and the
--                running tally. Before the Clay Furnace it says when Gilly has diggers for hire.
-- Everything is made once; the page is refreshed once a second while it shows (their work counts by the clock).
local ADDON, TCF = ...
local floor, min, max, abs = math.floor, math.min, math.max, math.abs

local UM = TCF.UI.MINE
local MK = TCF.UI.MK
local MN = TCF.MINE
local ART = UM.ART
local D = MN.DIG

local function setText(fs, t)
  t = t or ""
  if fs.shown ~= t then fs.shown = t; fs:SetText(t) end
end
local function setShown(f, on)
  on = on and true or false
  if (f:IsShown() and true or false) ~= on then f:SetShown(on) end
end
local function tc(t, q) t:SetTexCoord(q[1], q[2], q[3], q[4]) end
local function oneLine(fs) if fs.SetWordWrap then fs:SetWordWrap(false) end end
local function small(fs, size)
  if fs.SetFont then fs:SetFont(STANDARD_TEXT_FONT or "Fonts\\FRIZQT__.TTF", size or 9, "") end
end

-- the cart's column (east of her stall) and the decor slots after it
MN.DIG_CART_COL = MN.GILLY_COL + 2
function UM.SlotCol(i) return MN.GILLY_COL + 3 + i end
UM.DIG_CART_SIZE = 84   -- the cart on the grass (camp_build's 128 px cell)

---------------------------------------------------------------- their cart on the grass
local buildSurf0 = UM.BuildCampSurface
function UM.BuildCampSurface(v)
  buildSurf0(v)
  local s = v.campSurf
  local fx = v.gridFx
  local cart = fx:CreateTexture(nil, "ARTWORK", nil, 0); cart:SetTexture(ART .. "camp_build"); tc(cart, UM.CAMP_TC.digcart)
  cart:SetSize(UM.DIG_CART_SIZE, UM.DIG_CART_SIZE); cart:Hide()
  local heap = fx:CreateTexture(nil, "ARTWORK", nil, 1); heap:SetTexture(ART .. "camp_build"); tc(heap, UM.CAMP_TC.dighaul)
  heap:SetSize(UM.DIG_CART_SIZE, UM.DIG_CART_SIZE); heap:Hide()
  s.digCart, s.digHeap = cart, heap
end
-- whether the cart stands (the account can hire diggers) and has goods in it: worked out once a second
function UM.DigCartState(v)
  local sv = v.m and v.m.sv
  if not sv then return false, false end
  local open = MN.DigOpen(sv)
  local n = open and MN.DigHaulCount(sv) or 0
  return open, n > 0
end
local placeCamp0 = UM.PlaceCamp
function UM.PlaceCamp()
  placeCamp0()
  UM.PlaceDigCart()
end
function UM.PlaceDigCart()
  local v = UM.v
  local s = v and v.campSurf
  if not (s and s.digCart and v.m and v.baseR) then return end
  local CELL = UM.CELL
  local x = (MN.DIG_CART_COL - v.baseC + 0.75) * CELL
  local y = -(MN.SURFACE - v.baseR + 1) * CELL + 1
  local on = v.baseR <= MN.SURFACE and x > -2 * CELL and x < (UM.SC + 2) * CELL and v.digCartOpen and true or false
  if on then
    s.digCart:ClearAllPoints(); s.digCart:SetPoint("BOTTOM", v.grid, "TOPLEFT", x, y)
    s.digHeap:ClearAllPoints(); s.digHeap:SetPoint("BOTTOM", v.grid, "TOPLEFT", x, y)
  end
  setShown(s.digCart, on)
  setShown(s.digHeap, on and v.digCartFull)
end
local campFrame0 = UM.CampFrame
function UM.CampFrame(e)
  campFrame0(e)
  local v = UM.v
  if not (v and v.m) then return end
  v.digT = (v.digT or 1) + (e or 0)
  if v.digT < 1 then return end
  v.digT = 0
  -- their work counts by the clock: once a second near the surface or with her card open
  if (v.baseR and v.baseR <= MN.SURFACE + 2) or v.gillyShown then
    TCF:MineDiggersUpdate()
    local open, full = UM.DigCartState(v)
    if open ~= v.digCartOpen or full ~= v.digCartFull then
      v.digCartOpen, v.digCartFull = open, full
      UM.PlaceDigCart()
    end
    if v.gillyShown and v.gilly and v.gilly.tab == "diggers" and UM.DiggersChanged(v.gilly) then UM.RefreshDiggers() end
  end
end
-- its cells on the grass
function UM.DigCartAt(r, c)
  local v = UM.v
  return v and v.digCartOpen and r <= MN.SURFACE and r >= MN.SURFACE - 1 and c >= MN.DIG_CART_COL - 1 and c <= MN.DIG_CART_COL or false
end
local campReadout0 = UM.CampReadout
function UM.CampReadout(r, c)
  if UM.DigCartAt(r, c) then
    local sv = UM.v.m.sv
    local n = MN.DigHaulCount(sv)
    local d = sv.dig
    if not d or d.n <= 0 then return "Your diggers' cart. Gilly hires out diggers who dig while you are away. Click to see them." end
    if n > 0 then return string.format("Your diggers' cart: %s goods%s. Click to take the haul.", TCF.Commas(n), MN.DigCartFull(sv) and ", full" or "") end
    local dayLeft, rest = MN.DigDayLeft(sv)
    if dayLeft <= 0 and rest > 0 then
      return string.format("Your diggers' cart, empty for now: they dug today's cartload and dig again in about %s. Click to see them.", MN.DurText(rest))
    end
    return "Your diggers' cart, empty for now: they are digging. Click to see them."
  end
  return campReadout0(r, c)
end
local campClick0 = UM.CampClick
function UM.CampClick(r, c, button)
  if UM.DigCartAt(r, c) then
    UM.VisitGilly("diggers")
    return true
  end
  return campClick0(r, c, button)
end

---------------------------------------------------------------- their page on Gilly's card
table.insert(UM.GILLY_TABS, 3, { key = "diggers", name = "Your diggers" })
UM.DIG_ICON = { hire = "INV_Pick_03", speed = "Ability_Rogue_Sprint", cart = "INV_Crate_04", deep = "INV_Misc_Lantern_01" }
UM.DIG_NAME = { hire = "Hire a digger", speed = "Faster", cart = "Bigger cart", deep = "Deeper" }
UM.DIG_BTN = { hire = "Hire", speed = "Buy", cart = "Buy", deep = "Buy" }
UM.DIG_ROW_H = 31

local function digRow(parent, i, kind)
  local U = TCF.UI
  local r = CreateFrame("Frame", nil, parent)
  r:SetSize(UM.GILLY_W, UM.DIG_ROW_H - 2)
  local bg = r:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(1, 1, 1, i % 2 == 0 and 0.04 or 0.08)
  r.icon = r:CreateTexture(nil, "ARTWORK"); r.icon:SetSize(24, 24); r.icon:SetPoint("LEFT", 3, 0); r.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  r.icon:SetTexture(TCF.Icon(UM.DIG_ICON[kind]))
  r.name = U.Text(r, "GameFontNormalSmall", "", "LEFT"); r.name:SetPoint("TOPLEFT", 32, -3); r.name:SetWidth(250); oneLine(r.name)
  -- its Trade Gold, at the right of the name line (white when this cat has it, red when short)
  r.cost = U.Text(r, "GameFontHighlightSmall", "", "RIGHT"); r.cost:SetPoint("TOPRIGHT", -96, -3); r.cost:SetWidth(120); oneLine(r.cost)
  r.line = U.Text(r, "GameFontHighlightSmall", "", "LEFT"); r.line:SetPoint("TOPLEFT", 32, -16); r.line:SetWidth(370); oneLine(r.line); small(r.line, 9)
  r.btn = U.Button(r, UM.DIG_BTN[kind], 84, 20, function() UM.DigBuy(r) end); r.btn:SetPoint("RIGHT", -4, 0)
  r.kind = kind
  r:EnableMouse(true)
  U.Tip(r, function(tt) UM.DigRowTip(tt, r) end)
  return r
end

local buildGilly0 = UM.BuildGilly
function UM.BuildGilly(v)
  local g = buildGilly0(v)
  local U = TCF.UI
  local f = g.frame
  local dp = CreateFrame("Frame", nil, f); dp:SetPoint("TOPLEFT", UM.GILLY_X, -40); dp:SetSize(UM.GILLY_W, 336)
  dp:Hide()
  g.digPage = dp
  local P = {}
  g.dig = P
  -- the crew and the cart: their picture, how many and where, how fast, the cart's bar, Take the haul
  local box = CreateFrame("Frame", nil, dp); box:SetSize(UM.GILLY_W, 112); box:SetPoint("TOPLEFT", 0, 0)
  local bb = box:CreateTexture(nil, "BACKGROUND"); bb:SetAllPoints(); bb:SetColorTexture(0.14, 0.1, 0.06, 0.95)
  for _, side in ipairs({ { "TOPLEFT", "TOPRIGHT" }, { "BOTTOMLEFT", "BOTTOMRIGHT" } }) do
    local e = box:CreateTexture(nil, "BORDER"); e:SetPoint(side[1]); e:SetPoint(side[2]); e:SetHeight(1); e:SetColorTexture(1, 0.82, 0.3, 0.7)
  end
  local sky = box:CreateTexture(nil, "BORDER", nil, 1); sky:SetSize(96, 96); sky:SetPoint("TOPLEFT", 8, -8); sky:SetColorTexture(0.47, 0.68, 0.9, 1)
  local grass = box:CreateTexture(nil, "BORDER", nil, 2); grass:SetSize(96, 10); grass:SetPoint("BOTTOMLEFT", sky, "BOTTOMLEFT", 0, 0)
  grass:SetColorTexture(0.36, 0.62, 0.27, 1)
  P.cart = box:CreateTexture(nil, "ARTWORK", nil, 0); P.cart:SetSize(92, 92); P.cart:SetPoint("BOTTOM", sky, "BOTTOM", 0, 3)
  P.cart:SetTexture(ART .. "camp_build"); tc(P.cart, UM.CAMP_TC.digcart)
  P.heap = box:CreateTexture(nil, "ARTWORK", nil, 1); P.heap:SetSize(92, 92); P.heap:SetPoint("BOTTOM", sky, "BOTTOM", 0, 3)
  P.heap:SetTexture(ART .. "camp_build"); tc(P.heap, UM.CAMP_TC.dighaul)
  P.box = box
  local x0 = 114
  P.title = U.Text(box, "GameFontNormalLarge", "", "LEFT"); P.title:SetPoint("TOPLEFT", x0, -8); P.title:SetWidth(UM.GILLY_W - x0 - 8); oneLine(P.title)
  P.rate = U.Text(box, "GameFontHighlightSmall", "", "LEFT"); P.rate:SetPoint("TOPLEFT", x0, -28); P.rate:SetWidth(UM.GILLY_W - x0 - 8); oneLine(P.rate)
  local bar = CreateFrame("StatusBar", nil, box)
  bar:SetSize(UM.GILLY_W - x0 - 100, 16); bar:SetPoint("TOPLEFT", x0, -48)
  bar:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar"); bar:SetStatusBarColor(0.85, 0.55, 0.2)
  bar:SetMinMaxValues(0, 1)
  local bbg = bar:CreateTexture(nil, "BACKGROUND"); bbg:SetAllPoints(); bbg:SetColorTexture(0, 0, 0, 0.6)
  bar.text = U.Text(bar, "GameFontHighlightSmall", "", "LEFT"); bar.text:SetPoint("LEFT", 4, 0); bar.text:SetWidth(UM.GILLY_W - x0 - 108); oneLine(bar.text)
  P.bar = bar
  P.take = U.Button(box, "Take the haul", 92, 22, function() UM.DigTake() end); P.take:SetPoint("TOPRIGHT", -6, -45)
  U.Tip(P.take, function(tt)
    tt:AddLine("Take the haul", 1, 0.82, 0)
    tt:AddLine("Everything in the cart goes into this cat's Bag, and your diggers fill it again, up to one cartload a day. Sell it here, or use it at your camp like anything you dig.", 1, 1, 1, true)
  end)
  P.cartLine = U.Text(box, "GameFontHighlightSmall", "", "LEFT"); P.cartLine:SetPoint("TOPLEFT", x0, -70); P.cartLine:SetWidth(UM.GILLY_W - x0 - 8); oneLine(P.cartLine)
  P.where = U.Text(box, "GameFontNormalSmall", "", "LEFT"); P.where:SetPoint("TOPLEFT", x0, -88); P.where:SetWidth(UM.GILLY_W - x0 - 66); oneLine(P.where)
  P.prev = U.Button(box, "<", 24, 18, function() UM.DigLayerStep(-1) end); P.prev:SetPoint("TOPRIGHT", -34, -86)
  P.next = U.Button(box, ">", 24, 18, function() UM.DigLayerStep(1) end); P.next:SetPoint("TOPRIGHT", -6, -86)
  U.Tip(P.where, function(tt) UM.DigWhereTip(tt) end)
  -- the upgrades
  P.upTitle = U.Text(dp, "GameFontNormal", "Upgrades, for Trade Gold", "LEFT"); P.upTitle:SetPoint("TOPLEFT", 0, -120)
  P.rows = {}
  for i, kind in ipairs(MN.DIG_KINDS) do
    local r = digRow(dp, i, kind)
    r:SetPoint("TOPLEFT", 0, -136 - (i - 1) * UM.DIG_ROW_H)
    P.rows[i] = r
  end
  -- the tally, and what they are
  P.tally = U.Text(dp, "GameFontHighlightSmall", "", "LEFT"); P.tally:SetPoint("TOPLEFT", 0, -136 - #MN.DIG_KINDS * UM.DIG_ROW_H - 6)
  P.tally:SetWidth(UM.GILLY_W); oneLine(P.tally)
  P.about = U.Text(dp, "GameFontDisableSmall", "", "LEFT"); P.about:SetPoint("TOPLEFT", P.tally, "BOTTOMLEFT", 0, -6); P.about:SetWidth(UM.GILLY_W)
  if P.about.SetJustifyV then P.about:SetJustifyV("TOP") end
  if P.about.SetMaxLines then P.about:SetMaxLines(3) end
  -- before the Clay Furnace: when she has diggers for hire
  P.closed = U.Text(dp, "GameFontHighlight", "", "CENTER"); P.closed:SetPoint("TOP", dp, "TOP", 0, -150); P.closed:SetWidth(420)
  return g
end

-- "1 hour", "40 minutes"
local function dur(s) return MN.DurText(s) end
-- (final review) what the page shows, as numbers: the once-a-second look rebuilds its lines only when one of them changed
-- (a block dug, the cart a percent fuller, a minute of their day gone, the Trade Gold for an upgrade come in), so an open
-- page makes no garbage while nothing on it moves
local function durKey(s)
  s = max(0, s)
  if s < 90 then return floor(s + 0.5) end
  if s < 3570 then return 1000 + floor(s / 60 + 0.5) end
  return 100000 + floor(s / 360 + 0.5)
end
local SIG_N = 0
local function sig(P, i, x)
  if P.sig[i] ~= x then P.sig[i] = x; SIG_N = SIG_N + 1 end
end
function UM.DiggersChanged(g)
  local P = g and g.dig
  if not P then return false end
  P.sig = P.sig or {}
  local sv = TCF:MineState()
  TCF:MineDiggersUpdate()
  SIG_N = 0
  local d = sv.dig
  local open = MN.DigOpen(sv)
  sig(P, 1, open)
  if open then
    local cap = MN.DigCartSecs(sv)
    local load = d and d.load or 0
    local dayLeft, rest = MN.DigDayLeft(sv)
    sig(P, 2, d and d.n or 0)
    sig(P, 3, (MN.DigHaulCount(sv)))
    sig(P, 4, floor(100 * min(1, load / cap) + 0.5))
    sig(P, 5, MN.DigCartFull(sv))
    sig(P, 6, durKey(dayLeft))
    sig(P, 7, durKey(rest))
    sig(P, 8, durKey(cap - load))
    sig(P, 9, floor((d and d.blocks or 0) + 0.5))
    sig(P, 10, d and d.goods or 0)
    sig(P, 11, MN.DigLayer(sv))
    sig(P, 12, MN.DigMaxLayer(sv))
    -- the upgrades: whether this cat has each one's Trade Gold (the cost the rows show), every second; the costs
    -- themselves (they follow the income, worked out afresh with the clock) every 10 seconds
    local have = tonumber(TCF:ProfState().gold) or 0
    P.costT = (P.costT or 0) + 1
    local costs = P.costT >= 10
    if costs then P.costT = 0 end
    for i, r in ipairs(P.rows) do
      sig(P, 12 + 3 * i, have >= (r.gold or 0))
      if costs then
        local gold, _, why = TCF:MineDigCost(r.kind, sv)
        sig(P, 12 + 3 * i - 2, gold)
        sig(P, 12 + 3 * i - 1, why or "")
      end
    end
  end
  return SIG_N > 0
end
local function speedX(rank) return D.SPEED[rank + 1] or 1 end
function UM.RefreshDiggers()
  local v = UM.v
  local g = v and v.gilly
  if not (g and g.dig and v.m) then return end
  local P = g.dig
  local sv = v.m.sv
  TCF:MineDiggersUpdate()
  local open = MN.DigOpen(sv)
  local d = sv.dig
  local n = d and d.n or 0
  for _, fs in ipairs({ P.tally, P.about, P.upTitle }) do setShown(fs, open) end
  setShown(P.box, open)
  for _, r in ipairs(P.rows) do setShown(r, open) end
  setShown(P.closed, not open)
  if not open then
    setText(P.closed, "Gilly hires out diggers once your camp has its Clay Furnace. They dig for you while you are away, and you can make them faster, deeper and more.")
    return
  end
  local L = MN.DigLayer(sv)
  local where = MN.WhereName(L)
  local bpm = 60 * MN.DigRate(sv, L)
  if n <= 0 then
    setText(P.title, "No diggers yet")
    setText(P.rate, "Hire one below: diggers dig the mine for you, even while you are away.")
  else
    setText(P.title, string.format("%d %s in %s", n, n == 1 and "digger" or "diggers", where))
    setText(P.rate, string.format("About %s blocks a minute, at a quarter of your pick's power.", bpm >= 10 and TCF.Commas(floor(bpm + 0.5)) or string.format("%.1f", bpm)))
  end
  -- the cart
  local cap = MN.DigCartSecs(sv)
  local load = d and d.load or 0
  local goods = MN.DigHaulCount(sv)
  local full = MN.DigCartFull(sv)
  P.bar:SetMinMaxValues(0, cap); P.bar:SetValue(min(cap, load))
  P.bar:SetStatusBarColor(full and 0.85 or 0.3, full and 0.35 or 0.7, full and 0.2 or 0.3)
  setText(P.bar.text, string.format("Cart: %s goods, %d%% full", TCF.Commas(goods), floor(100 * min(1, load / cap) + 0.5)))
  -- one cartload a day: what is left of their day, and when the next begins
  local dayLeft, rest = MN.DigDayLeft(sv)
  local line
  if n <= 0 then line = string.format("Their cart holds %s of digging, one cartload a day. Take the haul here.", dur(cap))
  elseif full and dayLeft <= 0 and rest > 0 then line = string.format("Full: take the haul, and they dig again in about %s.", dur(rest))
  elseif full then line = "The cart is full, so they wait. Take the haul and they dig on."
  elseif dayLeft <= 0 then line = string.format("They dug today's cartload and dig again in about %s.", dur(rest))
  elseif dayLeft < cap - load then line = string.format("One cartload a day: they dig about %s more today.", dur(dayLeft))
  else line = string.format("It holds %s of their digging: full in about %s.", dur(cap), dur(cap - load)) end
  setText(P.cartLine, line)
  P.take:SetEnabled(goods > 0)
  setShown(P.heap, goods > 0)
  -- where they dig
  local top = MN.DigMaxLayer(sv)
  -- (1.9.1 review) "for now" while a Deeper rank would take them further
  local _, _, deepWhy = TCF:MineDigCost("deep", sv)
  setText(P.where, string.format("Digging in %s%s", where, L == top and (deepWhy == "max" and ", as deep as they go" or ", the deepest for now") or ""))
  P.prev:SetEnabled(L > 1)
  P.next:SetEnabled(L < top)
  -- the upgrades
  for _, r in ipairs(P.rows) do UM.RefreshDigRow(r, sv) end
  -- the tally
  setText(P.tally, string.format("So far: %s blocks dug and %s goods hauled.", TCF.Commas(floor((d and d.blocks or 0) + 0.5)), TCF.Commas(d and d.goods or 0)))
  setText(P.about, "Diggers belong to your whole account and work old faces of their own in a layer you have reached, so your tunnels stay as they are. They work while you play, while you play another cat and while you are away, one cartload a day.")
end
function UM.RefreshDigRow(r, sv)
  local kind = r.kind
  local rank, last = MN.DigRank(sv, kind)
  local gold, secs, why = TCF:MineDigCost(kind, sv)
  local have = tonumber(TCF:ProfState().gold) or 0
  local name, what
  if kind == "hire" then
    name = string.format("%s (%d of %d hired)", UM.DIG_NAME.hire, rank, last)
    if why ~= "max" then
      local per = 60 / MN.DigBlockSecs(sv, MN.DigLayer(sv))
      what = string.format("One more digger: about %s more blocks a minute here.", string.format("%.1f", per))
    else what = "Every digger is hired." end
  elseif kind == "speed" then
    name = string.format("%s (%d of %d)", UM.DIG_NAME.speed, rank, last)
    what = why == "max" and string.format("They swing and carry %s times as fast as at first.", (string.format("%.1f", speedX(rank)))) or
      string.format("They swing and carry %s times as fast (now %s).", (string.format("%.1f", speedX(rank + 1))), (string.format("%.1f", speedX(rank))))
  elseif kind == "cart" then
    name = string.format("%s (%d of %d)", UM.DIG_NAME.cart, rank, last)
    local h = D.CART_HOURS
    what = why == "max" and string.format("Their day's cartload: %s of digging.", dur(3600 * h[rank + 1])) or
      string.format("Their day's cartload: %s of digging (now %s).", dur(3600 * h[rank + 2]), dur(3600 * h[rank + 1]))
  else
    local nextL = D.BASE_LAYER + rank + 1
    name = string.format("%s (rank %d)", UM.DIG_NAME.deep, rank)
    local nl = MN.Layer(nextL)
    if why == "max" or not nl then what = "They dig as deep as the mine goes."
    elseif why == "deep" then what = string.format("Next: %s. Reach it yourself first.", MN.WhereName(nextL))
    else what = string.format("They can dig one layer deeper: %s.", MN.WhereName(nextL)) end
  end
  setText(r.name, name)
  local cost = ""
  if why ~= "max" and gold > 0 then cost = string.format("%s%s Trade Gold|r", have >= gold and "|cffffffff" or "|cffff7a5a", TCF.FormatBig(gold)) end
  setText(r.line, what)
  setText(r.cost, cost)
  r.gold, r.secs, r.why = gold, secs, why
  setShown(r.btn, why ~= "max")
  r.btn:SetEnabled(why == nil and have >= gold)
end

-- the buttons
local function say(msg)
  local v = UM.v
  if v and v.gilly then setText(v.gilly.status, msg or "") end
end
function UM.DigBuy(r)
  local ok, why = TCF:MineDigBuy(r.kind)
  local sv = TCF:MineState()
  if ok then
    UM.Sound("ach")
    local rank = MN.DigRank(sv, r.kind)
    if r.kind == "hire" then say(string.format("Gilly hired you a digger: %d at work in %s.", rank, MN.WhereName(MN.DigLayer(sv))))
    elseif r.kind == "speed" then say(string.format("Your diggers swing and carry %s times as fast now.", (string.format("%.1f", speedX(rank)))))
    elseif r.kind == "cart" then say(string.format("A bigger cart: they dig %s a day into it now.", MN.DurText(3600 * D.CART_HOURS[rank + 1])))
    else say(string.format("Your diggers can dig down to %s now.", MN.WhereName(MN.DigMaxLayer(sv)))) end
  elseif why == "gold" then say("This cat does not have the Trade Gold for that yet.")
  elseif why == "deep" then say("Reach that layer yourself first: diggers only work where you have been.")
  end
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  UM.v.panelDirty = true
  UM.RefreshGilly()
end
function UM.DigTake()
  local n, kinds = TCF:MineDigTake()
  if n > 0 then
    UM.Sound("loot")
    say(string.format("Took the haul: %s goods of %d %s into this cat's Bag. Gilly buys them on the Sell page.", TCF.Commas(n), kinds, kinds == 1 and "kind" or "kinds"))
    if UM.v then UM.v.gillyBagDirty = true end
  else say("The cart is empty.") end
  UM.v.panelDirty = true
  UM.RefreshGilly()
end
function UM.DigLayerStep(d)
  local sv = TCF:MineState()
  local L = MN.DigLayer(sv) + d
  if L >= 1 and L <= MN.DigMaxLayer(sv) then TCF:MineDigSetLayer(L); TCF:PlaySound("click") end
  UM.RefreshGilly()
end
function UM.DigWhereTip(tt)
  local sv = TCF:MineState()
  tt:AddLine("Where they dig", 1, 0.82, 0)
  tt:AddLine("Any layer your account has reached, down to the deepest their Deeper rank allows. Soft old rock goes quickly; deeper goods sell for more and make your next pick.", 1, 1, 1, true)
  local y = MN.DigYield(MN.DigLayer(sv))
  if y then
    local list = {}
    for _, gd in ipairs(y.list) do if gd[2] >= 0.02 then list[#list + 1] = MN.MatName(gd[1], 2) end end
    if #list > 0 then tt:AddLine("They bring up: " .. MN.JoinAnd(list) .. ".", 0.8, 0.8, 0.8, true) end
  end
end
function UM.DigRowTip(tt, r)
  local k = r.kind
  tt:AddLine(UM.DIG_NAME[k], 1, 0.82, 0)
  if k == "hire" then tt:AddLine(string.format("Up to %d diggers. Each one digs, then carries what it dug up to the cart.", D.MAX), 1, 1, 1, true)
  elseif k == "speed" then tt:AddLine("They swing and carry faster, so they dig more blocks a minute.", 1, 1, 1, true)
  elseif k == "cart" then tt:AddLine("Their cart holds more of their digging. They dig one cartload a day, so a bigger cart means more goods each day.", 1, 1, 1, true)
  else tt:AddLine("One layer deeper each rank, on into the Deeps, but never deeper than you have been.", 1, 1, 1, true) end
  if r.why ~= "max" and (r.gold or 0) > 0 then
    if TCF:MineEarnsGold() then
      tt:AddLine(string.format("%s Trade Gold, about %s of this cat's income.", TCF.FormatBig(r.gold), MN.DurText(r.secs)), 1, 0.82, 0.3, true)
    else   -- (1.9.1, M8) a cat with no income of its own yet
      tt:AddLine(string.format("%s Trade Gold. %s", TCF.FormatBig(r.gold), MN.GOLD_FROM), 1, 0.82, 0.3, true)
    end
  end
end

local refreshGilly0 = UM.RefreshGilly
function UM.RefreshGilly()
  refreshGilly0()
  local v = UM.v
  local g = v and v.gilly
  if not (g and g.digPage and v.gillyShown) then return end
  local on = g.tab == "diggers"
  setShown(g.digPage, on)
  if on then
    setText(g.title, "Your diggers")
    setText(g.sub, "Hire diggers with Trade Gold: they dig for you, even while you are away.")
    UM.RefreshDiggers()
  end
end

---------------------------------------------------------------- test mode boosts (TestTools.lua)
if TCF.RegisterTestBoost then
  TCF.RegisterTestBoost("Mine", "minediggersopen", "Mine: Gilly's diggers page (the cat goes up)", function(self)
    UM.Open()
    return UM.GoUp("diggers")
  end)
end

-- TapCatForever: the Casino tab. The money and the rules are in Casino.lua; this file draws them.
--   The page covers the whole window under the tabs (the profile column too), with a sign where
--   the profile cat sits. (1.9.3) Two sections, picked by a switch on the sign: Casino (Slots, Blackjack and
--   Solitaire) and Party Games (Death roll, Rock paper scissors and Chess). Both party dice-and-hands games play in
--   one arena (DeathRoll.lua and UI_DeathRoll.lua fill it through TCF.UI.CasinoDeathRoll(container, win); rock paper
--   scissors is RPS.lua and UI_RPS.lua): its view is "deathroll", and the arena shows the game picked. Chess has its
--   own view, "chess" (UI_Chess.lua, TCF.UI.ChessView; the games are ChessPlay.lua).
--   Slots: a cartoon cat slot machine; the reels scroll, slow down and stop left to right, the
--   lever pulls, the bulbs chase, and a win glows on the line and bursts coins (a big win does a
--   bigger show, inside the window only). Blackjack: cards slide from the shoe, the hole card flips.
--   Winnings are paid when the animation ends (TCF:CasinoCollect), or at once if the tab closes.
--   The stats line and the TapCoins on screen wait for the result too (TCF:CasinoVeil, Casino.lua): each
--   game lifts its veil when its reveal ends, and the page lifts them all when it closes or changes game.
local ADDON, TCF = ...
local floor, min, max, random = math.floor, math.min, math.max, math.random
local sin, cos, abs, pi = math.sin, math.cos, math.abs, math.pi

local CART = TCF.ART_PATH .. "casino\\"
local CW, CH = 870, 456            -- each game's area (the Death roll container is this size too)
TCF.CASINO_AREA = { CW, CH }

local function tex(parent, name, w, h, layer, sub)
  local t = parent:CreateTexture(nil, layer or "ARTWORK", nil, sub or 0)
  if name then t:SetTexture(CART .. name) end
  if w then t:SetSize(w, h) end
  return t
end
-- place by centre, x right and y down from the parent's top left
local function at(r, parent, x, y, point)
  r:ClearAllPoints(); r:SetPoint(point or "CENTER", parent, "TOPLEFT", x, -y)
end
local function easeOut(p) return 1 - (1 - p) ^ 3 end
-- (1.9.2) a line's full width on one line, in the client's own font (GetUnboundedStringWidth where the
-- client has it); nil where it can't be measured
local function textWidth(fs)
  local w = fs.GetUnboundedStringWidth and fs:GetUnboundedStringWidth()
  if type(w) ~= "number" then w = fs.GetStringWidth and fs:GetStringWidth() end
  return type(w) == "number" and w or nil
end
-- (1.9.2) shows the first of texts (longest first) that fits on one line in room px; the last one when none
-- does. Each line laid out this way leaves room for a font about a quarter wider than the default
-- (tools/tests/test_casino_layout.py), and a wider one still gets a shorter text rather than a cut one.
-- Returns which text it showed.
local function fitText(fs, room, texts)
  for i, t in ipairs(texts) do
    fs:SetText(t)
    local w = textWidth(fs)
    if not w or w <= room or i == #texts then return i end
  end
end
TCF.CasinoFitText = fitText
local function level(f, parent, plus)
  if f.SetFrameLevel and parent.GetFrameLevel then pcall(f.SetFrameLevel, f, (parent:GetFrameLevel() or 1) + plus) end
end

---------------------------------------------------------------- coin bursts (inside the window)
-- (1.8.0) the burst helper moved to FaireReveal.lua (TCF.FaireBurst), which the Faire's card reveal shares
local function Burst(parent) return TCF.FaireBurst(parent) end

-- a "Big win" style banner that pops in, holds and fades (a frame, so it can scale)
local function Banner(parent, x, y)
  local f = CreateFrame("Frame", nil, parent)
  f:SetSize(360, 70); at(f, parent, x, y)
  level(f, parent, 45)
  local g = tex(f, "glow", 420, 120, "BACKGROUND"); g:SetPoint("CENTER"); g:SetBlendMode("ADD"); g:SetVertexColor(1, 0.75, 0.2)
  f.text = TCF.UI.Text(f, "GameFontNormalHuge"); f.text:SetPoint("CENTER")
  f.sub = TCF.UI.Text(f, "GameFontHighlightLarge"); f.sub:SetPoint("TOP", f.text, "BOTTOM", 0, -4)
  f:Hide()
  function f:Play(text, sub, r, g2, b)
    self.text:SetText(text); self.text:SetTextColor(r or 1, g2 or 0.85, b or 0.2)
    self.sub:SetText(sub or "")
    self.t = 0; self:SetAlpha(1); self:Show()
  end
  function f:Update(e)
    if not self:IsShown() or not self.t then return end
    self.t = self.t + e
    local t = self.t
    local s = t < 0.25 and (0.3 + 0.95 * t / 0.25) or t < 0.4 and (1.25 - (t - 0.25) / 0.15 * 0.25) or (1 + 0.04 * sin(t * 6))
    if self.SetScale then self:SetScale(max(0.05, s)) end
    if t > 2.6 then self:SetAlpha(max(0, 1 - (t - 2.6) / 0.5)) end
    if t > 3.1 then self:Hide(); self.t = nil end
  end
  return f
end

---------------------------------------------------------------- bet chooser (shared by the games)
-- TCF.UI.CasinoBetChooser(parent, onChange): - and + buttons, the bet, and quick 10 / 50 / 100 / Max.
-- The bet is TCF.db.casino.bet, clamped to TCF:CasinoLimits(). f:SetLocked(true) while a round runs.
local function stepFor(bet) return TCF.CasinoBetStep(bet) end

-- a bet short enough for the bet box: 4,500 / 125.5K / 4.5M (the bet box is 100 px wide)
function TCF.CasinoShortBet(n)
  local function trim(x) return (x:gsub("%.?0+$", "")) end
  if n >= 1e9 then return trim(string.format("%.2f", n / 1e9)) .. "B" end
  if n >= 1e6 then return trim(string.format("%.2f", n / 1e6)) .. "M" end
  if n >= 1e5 then return trim(string.format("%.1f", n / 1e3)) .. "K" end
  return TCF.Commas(n)
end

function TCF.UI.CasinoBetChooser(parent, onChange)
  local U = TCF.UI
  local f = CreateFrame("Frame", nil, parent); f:SetSize(232, 54)
  local function set(n)
    local c = TCF:CasinoData()
    c.bet = TCF:CasinoClampBet(n) or TCF.CASINO_MIN_BET
    TCF:PlaySound("click")
    if onChange then onChange() end
  end
  local label = U.Text(f, "GameFontNormal", "Bet", "LEFT"); label:SetPoint("TOPLEFT", 0, -4)
  local minus = U.Button(f, "-", 28, 24, function()
    local b = TCF:CasinoData().bet or 10; local s = stepFor(b - 1); set(math.ceil(b / s) * s - s)
  end)
  minus:SetPoint("TOPLEFT", 34, 0)
  local val = U.Text(f, "GameFontHighlightLarge"); val:SetPoint("LEFT", minus, "RIGHT", 4, 0); val:SetWidth(100)
  if val.SetWordWrap then val:SetWordWrap(false) end
  local plus = U.Button(f, "+", 28, 24, function()
    local b = TCF:CasinoData().bet or 10; local s = stepFor(b); set(floor(b / s) * s + s)
  end)
  plus:SetPoint("LEFT", minus, "RIGHT", 108, 0)
  f.minus, f.plus, f.val = minus, plus, val
  local quick = {}
  for i, q in ipairs({ 10, 50, 100, "Max" }) do
    local b = U.Button(f, tostring(q), 54, 22, function()
      if q == "Max" then local _, hi = TCF:CasinoShownLimits(); set(hi) else set(q) end
    end)
    b:SetPoint("TOPLEFT", (i - 1) * 58, -30)
    b.q = q
    quick[i] = b
  end
  f.quick = quick
  function f:SetLocked(v) self.locked = v; self:Refresh() end
  function f:Refresh()
    local c = TCF:CasinoData()
    local rlo, rhi = TCF:CasinoLimits()
    if rhi >= rlo then c.bet = TCF:CasinoClampBet(c.bet or rlo) end
    -- what can be picked follows the TapCoins on screen (a win still on its way isn't counted yet)
    local lo, hi = TCF:CasinoShownLimits()
    local ok = hi >= lo and not self.locked
    local bet = c.bet or lo
    val:SetText(hi >= lo and ("|T" .. TCF.ART_PATH .. "ui_coin:16:16|t " .. TCF.CasinoShortBet(bet)) or "|cff888888-|r")
    local function en(b, v) if v then b:Enable() else b:Disable() end end
    en(minus, ok and bet > lo); en(plus, ok and bet < hi)
    for _, b in ipairs(quick) do en(b, ok and (b.q == "Max" or b.q <= hi)) end
  end
  return f
end

---------------------------------------------------------------- slots
local SYM_PLURAL = { cat = "cats", gem = "gems", bell = "bells", coin = "coins", fish = "fish", yarn = "yarn balls", paw = "paws" }
local MACHINE_X, MACHINE_Y, MACHINE = 14, 18, 420    -- the machine art (viewBox 420, tools/make_casino_art.py)
local WIN_X, WIN_Y, WIN_W, WIN_H = 60, 118, 300, 216 -- the reel window inside it
local ROW = 72                                       -- a reel row
-- (1.9.2) the bottom of the right column (box coordinates, the dark card ends at x 866 and y 450): the result
-- line and the line under it take the column's whole width, the Lucky Respin button sits under the cat
TCF.CASINO_SLOTS_LAYOUT = { resultY = 332, subY = 353, textW = 384, betY = 372, spinX = 712, spinY = 382, spinW = 128,
  respinX = 670, respinY = 286, respinW = 180 }
-- reel motion: full speed (rows per second), then a cubic ease-out to the stop, then a small
-- fixed bounce. Each reel stops at least REEL_GAP after the one to its left; the first one no
-- sooner than FIRST_STOP. 28 rows a second is about half a row per frame at 60 fps.
local REEL_SPEED, REEL_EASE, REEL_BOUNCE, BOUNCE_ROWS = 28, 0.45, 0.14, 0.22
local FIRST_STOP, REEL_GAP = 0.75, 0.32

-- how often each line comes up (for the odds on hover), from the reel strips
local function slotOdds()
  local R = TCF.SLOT_REELS
  local n, count = 0, {}
  for _, a in ipairs(R[1]) do for _, b in ipairs(R[2]) do for _, c in ipairs(R[3]) do
    n = n + 1
    local m, kind = TCF.SlotsPay(a, b, c)
    local key = kind == "three" and a or kind
    if key then count[key] = (count[key] or 0) + 1 end
  end end end
  return n, count
end

local function SlotsView(box, cv)
  local U = TCF.UI
  local S = { reels = {}, pos = {}, spinning = false }
  local bg = tex(box, "room", CW, CH, "BACKGROUND"); bg:SetAllPoints(); bg:SetTexCoord(0, 1, 0, 0.92)

  local m = CreateFrame("Frame", nil, box); m:SetSize(MACHINE, MACHINE); at(m, box, MACHINE_X, MACHINE_Y, "TOPLEFT")
  local body = tex(m, "machine", MACHINE, MACHINE, "BORDER"); body:SetAllPoints()
  -- reels (each a clipped strip of five symbols scrolling past three rows)
  local last = TCF:CasinoData().slotsLast
  for r = 1, 3 do
    local clip = CreateFrame("Frame", nil, m)
    clip:SetSize(WIN_W / 3, WIN_H); at(clip, m, WIN_X + (r - 1) * WIN_W / 3, WIN_Y, "TOPLEFT")
    if clip.SetClipsChildren then clip:SetClipsChildren(true) end
    local cells = {}
    for k = -2, 2 do
      local t = clip:CreateTexture(nil, "ARTWORK"); t:SetSize(64, 64)
      cells[k] = t
    end
    local shadeTop = clip:CreateTexture(nil, "OVERLAY"); shadeTop:SetPoint("TOPLEFT"); shadeTop:SetPoint("TOPRIGHT"); shadeTop:SetHeight(26); shadeTop:SetColorTexture(0.23, 0.15, 0.12, 0.16)
    local shadeBot = clip:CreateTexture(nil, "OVERLAY"); shadeBot:SetPoint("BOTTOMLEFT"); shadeBot:SetPoint("BOTTOMRIGHT"); shadeBot:SetHeight(26); shadeBot:SetColorTexture(0.23, 0.15, 0.12, 0.16)
    S.reels[r] = { clip = clip, cells = cells }
    local stop = type(last) == "table" and type(last.stops) == "table" and tonumber(last.stops[r]) or random(#TCF.SLOT_REELS[r])
    S.pos[r] = stop
  end
  for i = 1, 2 do   -- the dividers between the reels (over the symbols)
    local d = tex(m, "reel_divider", 12, WIN_H, "OVERLAY", 2); at(d, m, WIN_X + i * WIN_W / 3, WIN_Y + WIN_H / 2)
  end
  -- the pay line (over the reels) and its win glow
  local glowLayer = CreateFrame("Frame", nil, m); glowLayer:SetAllPoints(); level(glowLayer, m, 6)
  local line = glowLayer:CreateTexture(nil, "OVERLAY", nil, 3); line:SetSize(WIN_W - 8, 3); at(line, m, WIN_X + WIN_W / 2, WIN_Y + WIN_H / 2)
  line:SetColorTexture(0.91, 0.31, 0.36, 0.45)
  for _, sx in ipairs({ -1, 1 }) do   -- the pay line arrows on both sides of the window
    local mk = tex(glowLayer, "payline", 24, 24, "OVERLAY", 4)
    at(mk, m, WIN_X + WIN_W / 2 + sx * (WIN_W / 2 + 2), WIN_Y + WIN_H / 2)
    if sx > 0 then mk:SetTexCoord(1, 0, 0, 1) end
  end
  local glow = tex(glowLayer, "glow", WIN_W + 40, ROW + 50, "OVERLAY"); at(glow, m, WIN_X + WIN_W / 2, WIN_Y + WIN_H / 2)
  glow:SetBlendMode("ADD"); glow:SetVertexColor(1, 0.8, 0.25); glow:Hide()
  S.glow = glow
  -- the marquee and its chase lights
  local marquee = U.Text(m, "GameFontNormalLarge", "Lucky Paws"); at(marquee, m, 210, 69)
  marquee:SetTextColor(1, 0.85, 0.3)
  local bulbs = {}
  for i = 0, 7 do
    for _, x in ipairs({ 37, 383 }) do
      local b = tex(m, "bulb", 16, 16, "OVERLAY", 5); at(b, m, x, 132 + i * 28)
      b.i = #bulbs; bulbs[#bulbs + 1] = b
    end
  end
  for i = 0, 5 do
    local b = tex(m, "bulb", 14, 14, "OVERLAY", 5); at(b, m, 120 + i * 36, 36)
    b.i = #bulbs; bulbs[#bulbs + 1] = b
  end
  S.bulbs = bulbs
  -- the lever: hub on the side, a rod and a red ball that comes down when pulled
  local HUB_X, HUB_Y, LEN = 400, 236, 118
  local rod = tex(m, "lever_rod", 20, LEN, "BORDER", -1); rod:SetTexCoord(0.19, 0.81, 0, 1)
  local hub = tex(m, "lever_hub", 30, 30, "BORDER", 1); at(hub, m, HUB_X, HUB_Y)
  local ball = tex(m, "lever_ball", 38, 38, "ARTWORK", 2)
  local function setLever(d)  -- d = 0 up ... 1 pulled down
    local dy = LEN * (1 - 1.5 * d)
    at(ball, m, HUB_X, HUB_Y - dy)
    rod:ClearAllPoints()
    if dy >= 0 then rod:SetPoint("BOTTOM", hub, "CENTER", 0, 0); rod:SetHeight(max(1, dy))
    else rod:SetPoint("TOP", hub, "CENTER", 0, 0); rod:SetHeight(max(1, -dy)) end
  end
  setLever(0)
  local leverBtn = CreateFrame("Button", nil, m); leverBtn:SetSize(48, 60); at(leverBtn, m, HUB_X, HUB_Y - LEN + 10)
  level(leverBtn, m, 8)
  leverBtn:SetScript("OnClick", function() S:Spin() end)
  U.Tip(leverBtn, function(tt) tt:AddLine("Pull the lever", 1, 0.82, 0); tt:AddLine("Spins the reels for your bet.", 1, 1, 1) end)
  -- click the reels to stop them at once
  local skip = CreateFrame("Button", nil, m); skip:SetSize(WIN_W, WIN_H); at(skip, m, WIN_X, WIN_Y, "TOPLEFT"); level(skip, m, 7)
  skip:SetScript("OnClick", function() if S.spinning then S:StopNow() end end)

  local burst = Burst(box)
  -- the big-win banner sits on the marquee, so the winning line stays in view
  local banner = Banner(box, MACHINE_X + MACHINE / 2, MACHINE_Y + 72)
  S.burst, S.banner = burst, banner

  ------------------------------------------------ right side: title, how it works, pay table, cat, bet, spin
  -- (1.9.2) the bottom of the column, top to bottom: the pay table's note, the result line and the line
  -- under it (each the column's whole width), then the bet and Spin. The Lucky Respin button (or its
  -- note once bought) sits under the cat, beside the pay table's last rows, so a long result never runs
  -- under it; everything stays 12 px or more inside the dark card. Laid out for a font up to about a
  -- quarter wider than the default (tools/tests/test_casino_layout.py).
  local RX = 470
  local L = TCF.CASINO_SLOTS_LAYOUT
  -- a dark card behind the right column, so its text never sits on the busy room art
  local card = tex(box, nil, 408, 444, "BACKGROUND", 2); at(card, box, RX - 12, 6, "TOPLEFT")
  card:SetColorTexture(0.07, 0.05, 0.11, 0.72)
  local title = U.Text(box, "GameFontNormalHuge", "Lucky Paws slots", "LEFT"); at(title, box, RX, 16, "TOPLEFT")
  local how = U.Text(box, "GameFontHighlightSmall", "|cffffd100How it works:|r pick a bet and pull the lever. Three of a kind on the middle line wins, " ..
    "any two alike pay 2x, two cats 6x. Hover here for the odds.", "LEFT")
  at(how, box, RX, 44, "TOPLEFT"); how:SetWidth(380); if how.SetSpacing then how:SetSpacing(2) end
  local howHit = CreateFrame("Frame", nil, box); howHit:SetSize(380, 30); at(howHit, box, RX, 42, "TOPLEFT")
  local hh = how.GetStringHeight and how:GetStringHeight()
  if type(hh) == "number" and hh > 0 then howHit:SetHeight(hh + 6) end
  howHit:EnableMouse(true)
  U.Tip(howHit, function(tt)
    local n, count = slotOdds()
    local rtp = TCF:SlotsExactRTP()
    tt:AddLine("Lucky Paws slots", 1, 0.82, 0)
    tt:AddLine("Three reels of 20 symbols. Only the middle line counts.", 1, 1, 1, true)
    tt:AddLine(" ")
    for _, s in ipairs(TCF.SLOT_ORDER) do
      local c = count[s] or 0
      tt:AddDoubleLine("Three " .. SYM_PLURAL[s], string.format("%dx   (1 in %s)", TCF.SLOT_PAY3[s], TCF.Commas(floor(n / max(1, c) + 0.5))), 1, 1, 1, 1, 0.82, 0)
    end
    tt:AddDoubleLine("Two cats", string.format("%dx   (1 in %d)", TCF.SLOT_PAY_TWO_CATS, floor(n / max(1, count.twocats or 1) + 0.5)), 1, 1, 1, 1, 0.82, 0)
    tt:AddDoubleLine("Two alike", string.format("%dx   (1 in %d)", TCF.SLOT_PAY_PAIR, floor(n / max(1, count.pair or 1) + 0.5)), 1, 1, 1, 1, 0.82, 0)
    tt:AddLine(" ")
    tt:AddLine(string.format("On the house's usual odds the machine pays back about %.1f%% of what is bet.", rtp * 100), 0.8, 0.8, 0.8, true)
    tt:AddLine("On lucky odds a win pays 10% more on the part of the bet that plays at lucky odds.", 0.4, 1, 0.4, true)
    tt:AddLine(string.format("Lucky Respin (%s TapCoins, once): a spin that pays nothing spins again on its own up to %d%% of the time, only within lucky play: a bet that plays at lucky odds in full gets the whole chance, one that does in part gets that part of it.",
      TCF.Commas(TCF.SLOTS_RESPIN_PRICE), floor(TCF.CASINO_LUCKY.slots_respin * 100 + 0.5)), 0.4, 1, 0.4, true)
    tt:AddLine(TCF:CasinoLuckyText(), 0.4, 1, 0.4, true)
    tt:AddLine("The pays include your bet: 2x on a bet of 50 hands back 100, so you win 50.", 0.8, 0.8, 0.8, true)
  end)
  -- the pay table
  local rows = {}
  -- (the three-of-a-kind rows by pay, then, 4 px apart from them, the rows that pay anywhere on the line:
  -- two cats, and (1.9.2) any two alike, shown as two gold marks)
  local function payRow(i, syms, mult, what)
    local y = 86 + (i - 1) * 25 + (i > #TCF.SLOT_ORDER and 4 or 0)
    for k = 1, 3 do
      local t
      if syms[k] == "any" then t = tex(box, "bulb", 14, 14); t:SetVertexColor(1, 0.82, 0.2)
      elseif syms[k] then t = tex(box, TCF.SLOT_SYMBOLS[syms[k]].art, 22, 22)
      else t = tex(box, "bulb", 10, 10); t:SetVertexColor(0.6, 0.55, 0.7) end
      at(t, box, RX + 12 + (k - 1) * 24, y + 11)
    end
    local txt = U.Text(box, "GameFontHighlight", string.format("|cffffd100%dx|r  %s", mult, what or "your bet"), "LEFT")
    at(txt, box, RX + 82, y + 11, "LEFT")
    rows[i] = txt
  end
  for i, s in ipairs(TCF.SLOT_ORDER) do payRow(i, { s, s, s }, TCF.SLOT_PAY3[s]) end
  payRow(8, { "cat", "cat" }, TCF.SLOT_PAY_TWO_CATS)
  payRow(9, { "any", "any" }, TCF.SLOT_PAY_PAIR, "any pair")
  local anyNote = U.Text(box, "GameFontHighlightSmall", "Pairs pay anywhere on the line.", "LEFT"); at(anyNote, box, RX + 12, 314, "TOPLEFT")
  anyNote:SetTextColor(0.75, 0.72, 0.85)

  -- the cat (your own look) cheers you on
  local cat = TCF.CreateCat(box, 128, { preview = true })
  cat.viewFrame = box   -- (1.9.1) the area it is laid out in (Cat:SetRoom)
  at(cat.frame, box, 790, 190)
  -- (1.9.1) 16 px from the area's right edge, which cuts: a look reaching further right (an aura, a wide
  -- cape) moves the cat that much to the left, still clear of the pay table (it ends by x 650)
  -- (1.9.2) the Lucky Respin button (or its note) under it
  cat.onLook = function(c)
    local _, _, cR = c:Overflow(true, true)
    local x = 790 - math.max(0, math.ceil(cR) + 2 - 16)
    at(c.frame, box, x, 190)
    c:SetRoom("Casino slots", { left = x - 64 - 650, bottom = L.respinY - (190 + 64) }, { top = 190 - 64, right = CW - x - 64, bottom = CH - 190 - 64 })
  end
  S.cat = cat

  -- the result, and under it what the spin paid back (the pays include the bet)
  local result = U.Text(box, "GameFontNormalLarge", "", "LEFT"); at(result, box, RX, L.resultY, "TOPLEFT"); result:SetWidth(L.textW)
  if result.SetWordWrap then result:SetWordWrap(false) end
  local resultSub = U.Text(box, "GameFontHighlightSmall", "", "LEFT"); at(resultSub, box, RX, L.subY, "TOPLEFT"); resultSub:SetWidth(L.textW)
  if resultSub.SetWordWrap then resultSub:SetWordWrap(false) end
  resultSub:SetTextColor(0.85, 0.82, 0.72)
  S.result, S.resultSub = result, resultSub
  local bet = TCF.UI.CasinoBetChooser(box, function() cv:Refresh(true) end); at(bet, box, RX, L.betY, "TOPLEFT")
  S.bet = bet
  local spin = U.Button(box, "Spin", L.spinW, 34, function() S:Spin() end); at(spin, box, L.spinX, L.spinY, "TOPLEFT")
  S.spinBtn = spin
  if TCF.SkinMark then TCF:SkinMark(spin, "primary") end   -- (look test: the main action, Skin.lua)
  -- (1.7.12) the Lucky Respin upgrade: a button until it's bought, then a small note
  local respin = U.Button(box, "", L.respinW, 22, function()
    local ok, why = TCF:BuySlotsRespin()
    if not ok and why then TCF:Notice(why, "why") end
    cv:Refresh(true)
  end)
  at(respin, box, L.respinX, L.respinY, "TOPLEFT")
  S.respinBtn = respin
  local respinNote = U.Text(box, "GameFontHighlightSmall", "", "LEFT"); at(respinNote, box, L.respinX, L.respinY + 2, "TOPLEFT"); respinNote:SetWidth(L.respinW)
  S.respinNote = respinNote
  U.Tip(respin, function(tt)
    tt:AddLine("Lucky Respin", 1, 0.82, 0)
    tt:AddLine(string.format("Only within lucky play: a spin that pays nothing spins again on its own, %d%% of the time when the whole bet plays at lucky odds and less when only part of it does. Bought once, for good.",
      floor(TCF.CASINO_LUCKY.slots_respin * 100 + 0.5)), 1, 1, 1, true)
  end)

  ------------------------------------------------ drawing the reels
  local function drawReel(r)
    local reel, pos = S.reels[r], S.pos[r]
    local idx = floor(pos)
    local frac = pos - idx
    for k = -2, 2 do
      local t = reel.cells[k]
      local sym = TCF.SlotSymbol(r, idx + k)
      if t.sym ~= sym then t.sym = sym; t:SetTexture(CART .. TCF.SLOT_SYMBOLS[sym].art) end
      local size = 64
      if t.bounce and k == 0 then size = 64 * (1 + 0.12 * abs(sin(t.bounce * 7))) end
      t:SetSize(size, size)
      at(t, reel.clip, WIN_W / 6, WIN_H / 2 + (k - frac) * ROW)
    end
  end
  for r = 1, 3 do drawReel(r) end

  local function bulbsUpdate(mode, t)
    for _, b in ipairs(bulbs) do
      local on
      if mode == "big" then on = floor(t * 8) % 2 == 0
      elseif mode == "spin" then on = (b.i + floor(t * 12)) % 3 == 0
      else on = (b.i + floor(t * 2)) % 2 == 0 end
      if on then b:SetVertexColor(1, 0.86, 0.3) else b:SetVertexColor(0.55, 0.32, 0.3) end
    end
  end

  -- where reel r is t seconds into the spin (rows; the strip moves down, so the position falls)
  local function reelPos(r, t)
    local from, T1, P = S.from[r], S.t1[r], S.to[r]
    if t < T1 then return from - REEL_SPEED * t end
    local q = t - T1
    if q < REEL_EASE then
      local e = q / REEL_EASE
      return from - REEL_SPEED * T1 - (REEL_SPEED * REEL_EASE / 3) * (1 - (1 - e) ^ 3)
    end
    q = q - REEL_EASE
    if q < REEL_BOUNCE then return P - BOUNCE_ROWS * sin(pi * q / REEL_BOUNCE) end
    return P
  end
  S.ReelPos = reelPos

  function S:Spin()
    if self.spinning then self:StopNow(); return end
    local c = TCF:CasinoData()
    local lo, hi = TCF:CasinoLimits()
    if hi < lo then
      self:ShowResult(nil, "|cffff7070You need at least " .. TCF.CASINO_MIN_COINS .. " TapCoins to play.|r"); return
    end
    local res = TCF:SlotsSpin(TCF:CasinoClampBet(c.bet or lo))
    if not res then self:ShowResult(nil, "|cffff7070That bet can't be taken right now.|r"); return end
    self.res, self.spinning, self.t, self.stopped = res, true, 0, {}
    self.from, self.to, self.t1, self.stopAt = {}, {}, {}, {}
    -- each reel runs at full speed, eases into its stop and bounces a little; the travel is the
    -- shortest that lands on the result no sooner than FIRST_STOP (and REEL_GAP after the last reel)
    local easeRows = REEL_SPEED * REEL_EASE / 3
    local earliest = FIRST_STOP
    for r = 1, 3 do
      local n = #TCF.SLOT_REELS[r]
      local start = self.pos[r]
      local dist = (start - res.stops[r]) % n
      local need = easeRows + REEL_SPEED * max(0, earliest - REEL_EASE)
      while dist < need do dist = dist + n end
      self.from[r], self.to[r] = start, start - dist
      self.t1[r] = (dist - easeRows) / REEL_SPEED
      self.stopAt[r] = self.t1[r] + REEL_EASE
      earliest = self.stopAt[r] + REEL_GAP
      for k = -2, 2 do self.reels[r].cells[k].bounce = nil end
    end
    self.endAt = self.stopAt[3] + REEL_BOUNCE
    glow:Hide()
    self:ShowResult(nil, "")
    self.leverT = 0
    if cat.Tap then cat:Tap("R") end
    TCF:PlaySound("click")
    cv:Refresh(true)
  end

  -- the reels land: pay, then the show
  function S:Land(quiet)
    self.spinning = false
    local res = self.res
    for r = 1, 3 do self.pos[r] = res.stops[r]; drawReel(r) end
    local paid = TCF:CasinoCollect("slots")
    TCF:CasinoUnveil("slots")   -- the stats line and the TapCoins show the spin now, with its result
    local win = res.win
    self:ShowResult(res)
    if win > 0 then
      for r = 1, 3 do if TCF.SlotsLineReel(res, r) then self.reels[r].cells[0].bounce = 0 end end
      self.glowT = 0; glow:Show()
      if not quiet then
        local big = res.mult >= TCF.SLOT_BIG_WIN
        local tx, ty = MACHINE_X + 210, CH - (MACHINE_Y + 376)
        if big then
          burst:Emit(tx, ty, 34, 1.25, true)
          burst:Emit(MACHINE_X + WIN_X + WIN_W / 2, CH - (MACHINE_Y + WIN_Y + WIN_H / 2), 16, 1.1, true)
          banner:Play(res.mult >= 100 and "Jackpot" or "Big win", "+" .. TCF.Commas(win - res.bet) .. " TapCoins")
          self.bigT = 0
          cat:SetFaceFor("sparkle", 3); if cat.Pet then cat:Pet() end
          TCF:PlaySound(res.mult >= 40 and "legendary" or "rare")
        else
          burst:Emit(tx, ty, res.mult >= 5 and 14 or 7, 0.85)
          cat:SetFaceFor("happy", 2)
          TCF:PlaySound("loot")
        end
      end
    end
    cv:Refresh(true)
    return paid
  end

  -- (1.9.2) the result line, and under it what a win paid back: "Two yarn balls. You win 10,000 TapCoins", then
  -- "Pays 2x: 20,000 back for your 10,000 bet" (the pays include the bet, so a 2x win on 10,000 hands back
  -- 20,000). Each takes the shorter of its texts when the longer one doesn't fit (textW). res = nil: text
  -- alone on the result line (a bet that can't be taken), nothing under it.
  function S:ShowResult(res, text)
    local C = TCF.Commas
    if not res then fitText(result, L.textW, { text or "" }); fitText(resultSub, L.textW, { "" }); return end
    local win = tonumber(res.win) or 0
    if win <= 0 then
      fitText(result, L.textW, { "|cffbbbbbbNo win this time.|r" }); fitText(resultSub, L.textW, { "" })
      return
    end
    local what = TCF.SlotsLineName(res) or "A win"
    fitText(result, L.textW, {
      string.format("|cffffd100%s. You win %s TapCoins|r", what, C(win - res.bet)),
      string.format("|cffffd100%s. You win %s|r", what, C(win - res.bet)),
    })
    -- on lucky odds the lucky part of the bet pays 10% more than the table
    local pays = string.format("Pays %dx", res.mult or 0) .. (win > (res.mult or 0) * res.bet and ", more on lucky odds" or "")
    fitText(resultSub, L.textW, {
      string.format("%s: %s back for your %s bet", pays, C(win), C(res.bet)),
      string.format("%s: %s back", pays, C(win)),
    })
  end

  -- Stop (or a click on the reels): every reel lands now, with one click
  function S:StopNow()
    if not self.spinning then return end
    self.t = self.endAt
    for r = 1, 3 do self.stopped[r] = true end
    TCF:PlaySound("click")
  end

  -- the tab or the window closes mid-spin: land at once and pay
  function S:Finish()
    if self.spinning then self:Land(true) end
    burst:Clear(); banner:Hide(); self.leverT = nil; setLever(0)
  end

  box:SetScript("OnUpdate", function(_, e)
    S.clock = (S.clock or 0) + e
    if S.leverT then
      S.leverT = S.leverT + e
      local p = S.leverT / 0.5
      setLever(p < 0.4 and easeOut(p / 0.4) or p < 1 and 1 - easeOut((p - 0.4) / 0.6) or 0)
      if p >= 1 then S.leverT = nil end
    end
    if S.spinning then
      S.t = S.t + e
      for r = 1, 3 do
        S.pos[r] = reelPos(r, S.t)
        -- each reel lands with a click
        if S.t >= S.stopAt[r] and not S.stopped[r] then S.stopped[r] = true; TCF:PlaySound("click") end
        drawReel(r)
      end
      if S.t >= S.endAt then S:Land(false) end
    end
    -- the winning symbols bounce and the line glows for a while
    if S.glowT then
      S.glowT = S.glowT + e
      glow:SetAlpha(0.45 + 0.4 * sin(S.glowT * 6))
      for r = 1, 3 do
        local c0 = S.reels[r].cells[0]
        if c0.bounce then c0.bounce = c0.bounce + e; drawReel(r) end
      end
      if S.glowT > 2.4 then
        S.glowT = nil; glow:Hide()
        for r = 1, 3 do S.reels[r].cells[0].bounce = nil; drawReel(r) end
      end
    end
    if S.bigT then S.bigT = S.bigT + e; if S.bigT > 3 then S.bigT = nil end end
    bulbsUpdate(S.bigT and "big" or S.spinning and "spin" or "idle", S.clock)
    burst:Update(e)
    banner:Update(e)
    -- the banner sits on the marquee: its name comes back when the banner is gone
    local free = not banner:IsShown()
    if marquee:IsShown() ~= free then marquee:SetShown(free) end
  end)

  function S:Refresh(light)
    local lo, hi = TCF:CasinoLimits()
    self.bet:SetLocked(self.spinning)
    self.bet:Refresh()
    if hi >= lo then spin:Enable() else spin:Disable() end
    spin:SetText(self.spinning and "Stop" or "Spin")
    local has = TCF:HasSlotsRespin()
    respin:SetShown(not has); respinNote:SetShown(has)
    if has then
      respinNote:SetText(TCF:CasinoShownLuckyLeft() > 0 and "|cff40ff40Lucky Respin is on|r" or "|cffaaaaaaLucky Respin: back with lucky odds tomorrow|r")
    else
      respin:SetText("Lucky Respin: " .. TCF.Commas(TCF.SLOTS_RESPIN_PRICE))
      respin:SetEnabled((tonumber(TCF.db.coins) or 0) >= TCF.SLOTS_RESPIN_PRICE and not self.spinning)
    end
    if not light then cat:ApplyAppearance(TCF:GetAppearance()) end
  end
  return S
end

---------------------------------------------------------------- blackjack
local CARD_W, CARD_H = 72, 101
local SHOE_X, SHOE_Y = 790, 64
local RED, BLACK = { 0.86, 0.2, 0.28 }, { 0.18, 0.15, 0.26 }

-- (1.9.2) the Casino's playing card, shared with Solitaire (UI_Solitaire.lua): TCF.UI.CasinoCard(parent, opts).
-- opts.sol: Solitaire's corners (the rank top left and a small suit top right, so the 17 to 24 px of a card
-- that a column shows have both), a smaller rank, and the card fronts (c:SetFront). c:SetBack(path) changes
-- the back (blackjack shows the back chosen in Solitaire). Set and Face build no tables.
local SUIT_TEX, WHITE_SUIT_TEX, COURT_TEX = {}, {}, { [11] = CART .. "court_j", [12] = CART .. "court_q", [13] = CART .. "court_k" }
-- (1.9.3) the corner ranks are drawn textures (tools/make_card_ranks.py: white, tinted here), sharp and on the same
-- spot at any UI scale; the game font came out thin and a little off in the corner
local RANK_TEX = {}
for r, name in ipairs({ "A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K" }) do RANK_TEX[r] = CART .. "rank_" .. name end
-- a rank texture's size (the glyph is 46 of its 64 px tall): Blackjack, Solitaire's classic and four-colour fronts,
-- and Solitaire's big front
local RANK_BJ, RANK_SOL, RANK_BIG = 22, 16, 20
for s, name in ipairs({ "spades", "hearts", "clubs", "diamonds" }) do
  SUIT_TEX[s] = CART .. "suit_" .. name
  WHITE_SUIT_TEX[s] = CART .. "sol_suit_" .. name
end
local FOUR = { { 0.16, 0.14, 0.24 }, { 0.86, 0.2, 0.28 }, { 0.13, 0.55, 0.24 }, { 0.16, 0.38, 0.86 } }
local function Card(parent, opts)
  local sol = opts and opts.sol
  local c = CreateFrame("Frame", nil, parent)
  c:SetSize(CARD_W, CARD_H)
  local sh = tex(c, "card_face", nil, nil, "BACKGROUND"); sh:SetPoint("TOPLEFT", 3, -4); sh:SetPoint("BOTTOMRIGHT", 3, -4)
  sh:SetTexCoord(0, 1, 0, 180 / 256); sh:SetVertexColor(0, 0, 0); sh:SetAlpha(0.3)
  c.shadow = sh
  c.face = tex(c, "card_face", nil, nil, "BORDER"); c.face:SetAllPoints(); c.face:SetTexCoord(0, 1, 0, 180 / 256)
  c.back = tex(c, "card_back", nil, nil, "BORDER", 1); c.back:SetAllPoints(); c.back:SetTexCoord(0, 1, 0, 180 / 256)
  c.backPath = CART .. "card_back"
  c.rank = tex(c, nil, sol and RANK_SOL or RANK_BJ, sol and RANK_SOL or RANK_BJ, "OVERLAY")
  c.rank2 = tex(c, nil, sol and RANK_SOL or RANK_BJ, sol and RANK_SOL or RANK_BJ, "OVERLAY")
  if sol then
    -- (the top 17 px of a card a column shows, and the left 18 px of a card covered in the Draw 3 fan, hold it)
    c.rank:SetPoint("TOPLEFT", 4, -3); c.rank2:SetPoint("BOTTOMRIGHT", -4, 4)
    c.small = tex(c, nil, 13, 13, "OVERLAY"); c.small:SetPoint("TOPRIGHT", -6, -5)
  else
    c.rank:SetPoint("TOPLEFT", 5, -4); c.rank2:SetPoint("BOTTOMRIGHT", -5, 5)
    c.small = tex(c, nil, 13, 13, "OVERLAY"); c.small:SetPoint("TOPLEFT", 8, -26)
  end
  c.big = tex(c, nil, 40, 40, "ARTWORK"); c.big:SetPoint("CENTER", 0, -2)
  c.sol, c.front = sol, "classic"
  -- (Solitaire) the small suit under the rank instead of top right: a card covered in the Draw 3 waste fan shows
  -- only its left edge
  local function placeSmall(self)
    self.small:ClearAllPoints()
    if self.suitLeft then self.small:SetPoint("TOPLEFT", 5, self.front == "big" and -24 or -20)
    else self.small:SetPoint("TOPRIGHT", -6, -5) end
  end
  function c:SuitLeft(on)
    on = (on and self.sol) and true or false
    if (self.suitLeft or false) == on then return end
    self.suitLeft = on
    placeSmall(self)
  end
  function c:SetBack(path)
    if path and self.backPath ~= path then
      self.backPath = path; self.back:SetTexture(path); self.back:SetTexCoord(0, 1, 0, 180 / 256)
    end
  end
  -- (Solitaire) "classic", "big" (bigger ranks) or "four" (a colour for each suit)
  function c:SetFront(front)
    if self.front == front then return end
    self.front = front
    if self.sol then
      local size = front == "big" and RANK_BIG or RANK_SOL
      self.rank:SetSize(size, size); self.rank2:SetSize(size, size)
    end
    if self.suitLeft then placeSmall(self) end
    if self.code then self:Set(self.code, self.up) end
  end
  function c:Set(code, up)
    self.code = code
    local r, s = TCF.BJCard(code)
    local four = self.front == "four"
    local col = four and FOUR[s] or ((s == 2 or s == 4) and RED or BLACK)
    self.rank:SetTexture(RANK_TEX[r]); self.rank:SetVertexColor(col[1], col[2], col[3])
    self.rank2:SetTexture(RANK_TEX[r]); self.rank2:SetVertexColor(col[1], col[2], col[3])
    local suitTex = four and WHITE_SUIT_TEX[s] or SUIT_TEX[s]
    self.small:SetTexture(suitTex)
    if four then self.small:SetVertexColor(col[1], col[2], col[3]) else self.small:SetVertexColor(1, 1, 1) end
    if r >= 11 then
      -- the court cat sits a little low and right, clear of the corner rank and suit
      self.big:SetTexture(COURT_TEX[r]); self.big:SetSize(54, 54); self.big:SetVertexColor(1, 1, 1)
      self.big:ClearAllPoints(); self.big:SetPoint("CENTER", 4, -8)
    else
      self.big:SetTexture(suitTex); local sz = r == 1 and 46 or 36; self.big:SetSize(sz, sz)
      if four then self.big:SetVertexColor(col[1], col[2], col[3]) else self.big:SetVertexColor(1, 1, 1) end
      self.big:ClearAllPoints(); self.big:SetPoint("CENTER", 0, -2)
    end
    self:Face(up)
  end
  function c:Face(up)
    self.up = up
    self.back:SetShown(not up); self.face:SetShown(up)
    self.rank:SetShown(up); self.rank2:SetShown(up); self.small:SetShown(up); self.big:SetShown(up)
  end
  return c
end
TCF.UI.CasinoCard = Card
TCF.CASINO_CARD = { CARD_W, CARD_H }

local function BlackjackView(box, cv)
  local U = TCF.UI
  local B = { cards = {}, planned = {}, queue = {}, pool = {} }
  local bg = tex(box, "felt", CW, CH, "BACKGROUND"); bg:SetAllPoints()
  local shoe = tex(box, "shoe", 96, 96, "BORDER"); at(shoe, box, SHOE_X, SHOE_Y)
  local table_ = CreateFrame("Frame", nil, box); table_:SetAllPoints(); level(table_, box, 2)
  B.table = table_
  local rules = U.Text(box, "GameFontNormal", "Blackjack pays 3 to 2 (2 to 1 on lucky odds)      Dealer stands on soft 17")
  at(rules, box, CW / 2, 178); rules:SetTextColor(0.75, 0.95, 0.82); rules:SetAlpha(0.8)
  local dealerLabel = U.Text(box, "GameFontHighlight", "Dealer"); at(dealerLabel, box, 396, 22)
  local resultFrame = CreateFrame("Frame", nil, box); resultFrame:SetAllPoints(); level(resultFrame, box, 30)
  local result = U.Text(resultFrame, "GameFontNormalHuge", ""); at(result, box, CW / 2, 206)
  -- (1.9.2) inside the table: in the big font, or the large one when it doesn't fit (two split hands and a
  -- tie that goes to you on lucky odds make the longest)
  local RESULT_W = CW - 40
  result:SetWidth(RESULT_W); if result.SetWordWrap then result:SetWordWrap(false) end
  local function setResult(t)
    if result.SetFontObject then result:SetFontObject("GameFontNormalHuge") end
    result:SetText(t or "")
    local w = textWidth(result)
    if w and w > RESULT_W and result.SetFontObject then result:SetFontObject("GameFontNormalLarge") end
  end
  B.result = result
  local labels, marks = {}, {}
  for h = 1, 2 do
    labels[h] = U.Text(box, "GameFontHighlight", ""); marks[h] = tex(box, "sparkle", 22, 22, "OVERLAY")
    marks[h]:Hide()
  end
  local cat = TCF.CreateCat(box, 120, { preview = true }); at(cat.frame, box, 92, 286)
  cat.viewFrame = box
  cat:SetRoom("Casino blackjack", nil, { left = 92 - 60, top = 286 - 60, bottom = CH - 286 - 60 })   -- (1.9.1) the area's edges
  B.cat = cat
  local burst = Burst(box)
  -- the blackjack banner takes the result line's place while it shows (the line comes back after)
  local banner = Banner(box, CW / 2, 176)   -- between the dealer's cards and yours
  level(banner, box, 250); level(burst.layer, box, 240)

  local bet = TCF.UI.CasinoBetChooser(box, function() cv:Refresh(true) end); at(bet, box, 24, 376, "TOPLEFT")
  B.bet = bet
  local deal = U.Button(box, "Deal", 150, 34, function() B:Deal() end); at(deal, box, 470, 384, "TOPLEFT")
  if TCF.SkinMark then TCF:SkinMark(deal, "primary") end   -- (look test: the main action, Skin.lua)
  local btns = {}
  for i, a in ipairs({ { "hit", "Hit" }, { "stand", "Stand" }, { "double", "Double" }, { "split", "Split" } }) do
    local b = U.Button(box, a[2], 86, 30, function() B:Action(a[1]) end)
    at(b, box, 300 + (i - 1) * 92, 386, "TOPLEFT")
    btns[a[1]] = b
  end
  U.Tip(btns.double, function(tt) tt:AddLine("Double", 1, 0.82, 0); tt:AddLine("Double your bet and take exactly one more card.", 1, 1, 1, true) end)
  U.Tip(btns.split, function(tt) tt:AddLine("Split", 1, 0.82, 0); tt:AddLine("Split the pair into two hands, each with its own bet (once per hand). Split aces get one card each.", 1, 1, 1, true) end)
  B.deal, B.btns = deal, btns
  local how = U.Text(box, "GameFontHighlightSmall", "|cffffd100How it works:|r get closer to 21 than the dealer without going over. Hover here for the rules.", "LEFT")
  -- (1.9.2) one line to the table's right edge (470 px wrapped it in a wider font, close to the bottom)
  at(how, box, 300, 428, "TOPLEFT"); how:SetWidth(556)
  local howHit = CreateFrame("Frame", nil, box); howHit:SetSize(556, 18); at(howHit, box, 300, 424, "TOPLEFT"); howHit:EnableMouse(true)
  U.Tip(howHit, function(tt)
    tt:AddLine("Blackjack", 1, 0.82, 0)
    for _, l in ipairs({
      "Get closer to 21 than the dealer without going over. Picture cards count 10, aces 1 or 11.",
      "A win pays 1 to 1. A blackjack (an ace and a 10 card as your first two cards) pays 3 to 2 (half a TapCoin is rounded down).",
      "A tie is a push: you get your bet back. On lucky odds a tie goes to you, and a blackjack pays 2 to 1, on the part of the bet that plays at lucky odds.",
      "The dealer draws to 17 and stands on every 17, soft 17 too. The dealer checks for blackjack first.",
      "Double: double your bet on your first two cards and take one more card.",
      "Split: split a pair into two hands once. Split aces get one card each.",
      "No insurance. Six decks, shuffled again when a quarter of the shoe is left.",
      "On the house's usual odds, with perfect play the house keeps about half a percent.",
      "A hand in play waits for you if you close the window.",
    }) do tt:AddLine(l, 1, 1, 1, true) end
    tt:AddLine(TCF:CasinoLuckyText(), 0.4, 1, 0.4, true)
  end)

  ------------------------------------------------ card positions
  -- 50 px apart, closer after the fifth card, so long hands stay clear of the shoe and of the
  -- other split hand
  local function fan(i) return i <= 5 and (i - 1) * 50 or 200 + (i - 5) * 26 end
  B.fan = fan
  local function posOf(key)
    local who, h, i = key:match("^(%a)(%d)c(%d+)$")
    if not who then who, i = "d", key:match("^d(%d+)$"); h = 0 end
    h, i = tonumber(h), tonumber(i)
    if who == "d" then return 360 + fan(i), 36 end
    local x0 = B.split and (h == 1 and 160 or 500) or 360
    return x0 + fan(i), 226
  end
  local function newCard()
    local c = table.remove(B.pool) or Card(table_)
    c:Show(); c:SetWidth(CARD_W)
    -- (1.9.2) the back chosen in Solitaire, unless that is turned off there
    if TCF.SolBlackjackBack then c:SetBack(TCF:SolBlackjackBack()) end
    return c
  end
  local z = 0
  local function place(c, x, y) c.x, c.y = x, y; c:ClearAllPoints(); c:SetPoint("TOPLEFT", table_, "TOPLEFT", x, -y) end
  local function moveTo(c, key, dur)
    local x, y = posOf(key)
    if dur <= 0 then c.anim = nil; place(c, x, y); return end
    c.anim = { fx = c.x or x, fy = c.y or y, tx = x, ty = y, t = 0, dur = dur }
  end

  function B:Clear()
    z = 0
    for k, c in pairs(self.cards) do c:Hide(); c.anim, c.flip = nil, nil; table.insert(self.pool, c); self.cards[k] = nil end
    self.planned, self.queue, self.cur = {}, {}, nil
    self.split, self.holeUp, self.resultShown, self.shownId = false, false, false, nil
    self.plannedSplit, self.plannedHole, self.plannedResult = false, false, false
    setResult("")
  end

  local function push(step) table.insert(B.queue, step) end

  -- compare what the table shows with the hand in Casino.lua and queue what is missing
  function B:Sync(animate)
    local st = TCF:BJState()
    if not st then self:Clear(); self:Labels(); return end
    if st.id ~= self.shownId then
      self:Clear()
      self.shownId = st.id
      local h1 = st.hands[1].cards
      -- a split hand starts from its first two cards
      local first = st.split and { h1[1], st.hands[2].cards[1] } or { h1[1], h1[2] }
      for _, s in ipairs({ { "h1c1", first[1], true }, { "d1", st.dealer[1], true }, { "h1c2", first[2], true }, { "d2", st.dealer[2], false } }) do
        push({ kind = "deal", key = s[1], code = s[2], up = s[3], dur = 0.32 }); self.planned[s[1]] = true
      end
    end
    if #st.hands == 2 and not self.plannedSplit then
      self.plannedSplit = true
      push({ kind = "split", dur = 0.35 }); self.planned.h1c2 = nil; self.planned.h2c1 = true
    end
    for h, hand in ipairs(st.hands) do
      for i, code in ipairs(hand.cards) do
        local key = "h" .. h .. "c" .. i
        if not self.planned[key] then push({ kind = "deal", key = key, code = code, up = true, dur = 0.32 }); self.planned[key] = true end
      end
    end
    if st.holeShown and not self.plannedHole then
      self.plannedHole = true
      push({ kind = "flip", dur = 0.4 })
    end
    for i = 3, #st.dealer do
      local key = "d" .. i
      if not self.planned[key] then
        push({ kind = "wait", dur = 0.35 })
        push({ kind = "deal", key = key, code = st.dealer[i], up = true, dur = 0.32 }); self.planned[key] = true
      end
    end
    if st.phase == "done" and not self.plannedResult then
      self.plannedResult = true
      push({ kind = "result", dur = 0, quiet = not animate })
    end
    if not animate then self:RunAll() end
    self:Labels()
  end

  local function startStep(s, instant)
    local d = instant and 0 or s.dur
    if s.kind == "deal" then
      local c = newCard()
      c:Set(s.code, s.up)
      z = z + 1; level(c, table_, min(z, 30) + 1)
      B.cards[s.key] = c
      if d > 0 then place(c, SHOE_X - CARD_W / 2 - 10, SHOE_Y - CARD_H / 2 - 6); TCF:PlaySound("click") end
      moveTo(c, s.key, d)
    elseif s.kind == "split" then
      B.split = true
      B.cards.h2c1, B.cards.h1c2 = B.cards.h1c2, nil
      for k, c in pairs(B.cards) do if k:sub(1, 1) == "h" then moveTo(c, k, d) end end
    elseif s.kind == "flip" then
      B.holeUp = true
      local c = B.cards.d2
      if c then
        if d > 0 then c.flip = { t = 0, dur = d } else c:Face(true) end
      end
    elseif s.kind == "result" then
      B:ShowResult(s.quiet or instant)
    end
  end

  local function endStep(s)
    if s.kind == "flip" and B.cards.d2 then local c = B.cards.d2; c.flip = nil; c:SetWidth(CARD_W); c:Face(true) end
    if s.kind == "deal" or s.kind == "split" then
      for k, c in pairs(B.cards) do if c.anim then c.anim.t = c.anim.dur end end
    end
    B:Labels()
  end

  -- everything left at once (reopened window, the tab closing)
  function B:RunAll()
    if self.cur then endStep(self.cur); self.cur = nil end
    while #self.queue > 0 do
      local s = table.remove(self.queue, 1)
      startStep(s, true); endStep(s)
    end
    for k, c in pairs(self.cards) do
      if c.anim then local a = c.anim; place(c, a.tx, a.ty); c.anim = nil end
      if c.flip then c.flip = nil; c:SetWidth(CARD_W); c:Face(true) end
    end
    self:Labels()
  end

  function B:Busy() return self.cur ~= nil or #self.queue > 0 end

  function B:ShowResult(quiet)
    local st = TCF:BJState()
    if not st then return end
    TCF:CasinoCollect("blackjack")
    TCF:CasinoUnveil("blackjack")   -- the stats line shows the hand now, with its result
    self.resultShown = true
    local net = (st.pay or 0) - (st.staked or 0)
    setResult(st.text or "")
    result:Show(); rules:Show()
    if net > 0 then result:SetTextColor(1, 0.85, 0.2) elseif net < 0 then result:SetTextColor(1, 0.55, 0.5) else result:SetTextColor(0.9, 0.9, 0.9) end
    if quiet or net <= 0 then return end
    local hx = B.split and 430 or 400
    local bj = st.natural == "player"
    burst:Emit(hx, CH - 270, bj and 26 or min(24, 8 + floor(net / max(1, st.bet) * 6)), bj and 1.1 or 0.9, bj)
    if bj then
      -- the banner shows in the result line's place; the line (and the rules) come back after it
      banner:Play("Blackjack", "You win " .. TCF.Commas(net) .. " TapCoins")
      result:Hide(); rules:Hide()
    end
    cat:SetFaceFor(bj and "sparkle" or "happy", 2.5); if cat.Pet then cat:Pet() end
    TCF:PlaySound(bj and "rare" or "loot")
  end

  -- hand totals and the dealer's, from the cards on the table
  local function totalText(codes, natural)
    if #codes == 0 then return "" end
    local t, soft = TCF.BJTotal(codes)
    if t > 21 then return "|cffff7070Bust|r" end
    if natural then return "|cffffd100Blackjack|r" end
    if soft and t < 21 then return "Soft " .. t end
    return tostring(t)
  end
  function B:Labels()
    local st = TCF:BJState()
    local d = {}
    for i = 1, 12 do
      local c = self.cards["d" .. i]
      if c and (i ~= 2 or self.holeUp) then d[#d + 1] = c.code end
    end
    dealerLabel:SetText(#d > 0 and ("Dealer   " .. totalText(d, self.holeUp and #d == 2 and st and st.natural and st.natural ~= "player" and TCF.BJTotal(d) == 21)) or "Dealer")
    for h = 1, 2 do
      local codes = {}
      for i = 1, 12 do local c = self.cards["h" .. h .. "c" .. i]; if c then codes[#codes + 1] = c.code end end
      local hand = st and st.hands[h]
      if #codes > 0 and hand then
        local x = (self.split and (h == 1 and 160 or 500) or 360) + (CARD_W + fan(#codes)) / 2
        at(labels[h], box, x, 342)
        labels[h]:SetText(totalText(codes, st.natural == "player" or st.natural == "both" and h == 1) ..
          "   |cffbbbbbb" .. TCF.UI.coinStr(hand.bet, 12) .. (hand.doubled and " (doubled)" or "") .. "|r")
        labels[h]:Show()
        local active = st.phase == "player" and #st.hands == 2 and st.active == h and not self:Busy()
        marks[h]:SetShown(active)
        if active then at(marks[h], box, x, 216) end
      else
        labels[h]:Hide(); marks[h]:Hide()
      end
    end
  end

  function B:Deal()
    if self:Busy() or TCF:BJInPlay() then return end
    local c = TCF:CasinoData()
    local lo, hi = TCF:CasinoLimits()
    if hi < lo then setResult("You need at least " .. TCF.CASINO_MIN_COINS .. " TapCoins to play."); result:SetTextColor(1, 0.55, 0.5); return end
    -- the last hand's win is paid before the next deal
    TCF:CasinoCollect("blackjack")
    banner:Hide(); result:Show(); rules:Show()
    local st = TCF:BJDeal(TCF:CasinoClampBet(c.bet or lo))
    if not st then setResult("That bet can't be taken right now."); result:SetTextColor(1, 0.55, 0.5); return end
    self:Sync(true)
    if st.shuffled then setResult("A fresh shoe."); result:SetTextColor(0.8, 0.95, 0.85) end
    cv:Refresh(true)
  end

  function B:Action(a)
    if self:Busy() then return end
    local ok
    if a == "hit" then ok = TCF:BJHit()
    elseif a == "stand" then ok = TCF:BJStand()
    elseif a == "double" then ok = TCF:BJDouble()
    elseif a == "split" then ok = TCF:BJSplit() end
    if ok then TCF:PlaySound("click"); self:Sync(true) end
    cv:Refresh(true)
  end

  function B:Finish()
    self:RunAll()
    burst:Clear(); banner:Hide(); result:Show(); rules:Show()
  end

  box:SetScript("OnUpdate", function(_, e)
    -- card movement and flips
    for _, c in pairs(B.cards) do
      local a = c.anim
      if a then
        a.t = min(a.dur, a.t + e)
        local p = easeOut(a.t / a.dur)
        place(c, a.fx + (a.tx - a.fx) * p, a.fy + (a.ty - a.fy) * p)
        if a.t >= a.dur then c.anim = nil end
      end
      local f = c.flip
      if f then
        f.t = min(f.dur, f.t + e)
        local p = f.t / f.dur
        c:SetWidth(max(1, CARD_W * abs(cos(p * pi))))
        if p >= 0.5 and not c.up then c:Face(true); c.rank:Hide(); c.rank2:Hide(); c.small:Hide(); c.big:Hide() end
        if p >= 1 then c.flip = nil; c:SetWidth(CARD_W); c:Face(true) end
      end
    end
    -- the queue of deals, flips and the result
    if not B.cur and #B.queue > 0 then
      B.cur = table.remove(B.queue, 1); B.cur.t = 0
      startStep(B.cur, false)
    end
    if B.cur then
      B.cur.t = B.cur.t + e
      if B.cur.t >= B.cur.dur then
        local s = B.cur; B.cur = nil
        endStep(s)
        if not B:Busy() then cv:Refresh(true) end
      end
    end
    burst:Update(e)
    banner:Update(e)
    if not banner:IsShown() and not result:IsShown() then result:Show(); rules:Show() end
  end)

  function B:Refresh(light)
    local inPlay = TCF:BJInPlay()
    local busy = self:Busy()
    -- a hand that changed while the tab was closed (or a reload): show it as it is now
    if not busy then
      local st = TCF:BJState()
      if (st and st.id ~= self.shownId) or (not st and self.shownId) then
        local old = st and st.phase == "done" and st.collected
        self:Sync(false)
        -- a hand that ended (and was paid) long ago shows its cards without the old result
        if old then setResult("") end
      elseif st and st.phase == "done" and not self.resultShown and not self.plannedResult then
        self:Sync(false)
      end
    end
    self.bet:SetLocked(inPlay or busy)
    self.bet:Refresh()
    local lo, hi = TCF:CasinoLimits()
    -- a hand that ended at once (a blackjack on the deal) or on a hit (a bust) keeps its buttons, greyed out,
    -- until its cards are on the table and the result shows: they never tell the result first
    local st = TCF:BJState()
    local ending = busy and not self.resultShown and st and st.phase == "done" or false
    local onTable = inPlay or ending
    deal:SetShown(not onTable)
    if not busy and hi >= lo then deal:Enable() else deal:Disable() end
    for a, b in pairs(btns) do
      b:SetShown(onTable)
      local can = not busy and (a == "hit" and TCF:BJCanHit() or a == "stand" and inPlay or a == "double" and TCF:BJCanDouble() or a == "split" and TCF:BJCanSplit())
      if can then b:Enable() else b:Disable() end
    end
    self:Labels()
    if not light then cat:ApplyAppearance(TCF:GetAppearance()) end
  end
  return B
end

---------------------------------------------------------------- the tab
-- Is the Casino showing game on screen right now (so a round of it plays its reveal there)? Casino.lua
-- only veils a round's numbers then (TCF:CasinoVeil).
function TCF.CasinoWatching(game)
  local cv, win = TCF.casinoView, TCF.window
  if not (cv and win and win:IsShown() and cv:IsVisible()) then return false end
  if win.IsCasinoTab and not win:IsCasinoTab() then return false end
  local v = cv.view
  if v == "deathroll" then
    local shown = TCF.DR and TCF.DR.ViewGame and TCF.DR.ViewGame() or "deathroll"
    return (game == "deathroll" or game == "rps") and cv.deathroll:IsShown() and game == shown
  end
  return v == game and (v == "slots" and cv.slotsBox or cv.bjBox):IsShown() or false
end

TCF.UI.Builders.casino = function(page, win)
  local U = TCF.UI
  -- the page covers the whole window under the tabs, the profile column too
  local cv = U.Panel(page, 888, 494, 1)
  cv:ClearAllPoints(); cv:SetPoint("TOPLEFT", win, "TOPLEFT", 16, -106)
  level(cv, win, 60)
  cv:EnableMouse(true)
  TCF.casinoView = cv
  -- the sign where the profile cat's stage starts (left of the tabs)
  local sign = U.Panel(cv, 316, 60, 1)
  sign:ClearAllPoints(); sign:SetPoint("TOPLEFT", win, "TOPLEFT", 16, -46)
  level(sign, win, 60)
  sign:EnableMouse(true)
  cv.sign = sign   -- the window's compact layout moves and scales the sign with the table (UI_Window.lua)
  local plate = tex(sign, "sign", 300, 56, "ARTWORK"); plate:SetPoint("CENTER", 0, -1); plate:SetTexCoord(0, 1, 0.1, 1)
  -- (1.9.3) the title a little higher, and under it the switch between the two sections (in place of "Just for
  -- fun"), like the Adventure tab's switch row: two buttons 18 high, the lit one is the section shown
  local sTitle = U.Text(sign, "GameFontNormalLarge", "TapCat Casino"); sTitle:SetTextColor(1, 0.85, 0.3)
  local secBtns = {}
  for _, sec in ipairs({ { "casino", "Casino" }, { "party", "Party Games" } }) do
    secBtns[sec[1]] = U.Button(sign, sec[2], 118, 18, function() cv:SetSection(sec[1]); TCF:PlaySound("click") end)
  end
  cv.sectionBtns = secBtns
  -- where the switch sits: on the sign under its title, or (compact, where the Casino is drawn at half size) as two
  -- bigger buttons in the empty strip right of the sign, the title alone on the sign, so they stay easy to read
  -- and click
  local function placeSwitch(compact)
    local a, b = secBtns.casino, secBtns.party
    a:ClearAllPoints(); b:ClearAllPoints()
    sTitle:ClearAllPoints()
    local font = compact and "GameFontNormalHuge" or "GameFontNormal"
    if a.fontNow ~= font then
      for _, x in ipairs({ a, b }) do
        x.fontNow = font
        if x.SetNormalFontObject then
          -- (GameFontNormalHuge for both: the huge highlight font isn't in every client)
          x:SetNormalFontObject(font); x:SetHighlightFontObject(compact and font or "GameFontHighlight")
        end
      end
    end
    if compact then
      sTitle:SetPoint("CENTER", sign, "TOP", 0, -30)
      a:SetSize(240, 40); b:SetSize(240, 40)
      a:SetPoint("TOPLEFT", sign, "TOPRIGHT", 16, -10); b:SetPoint("TOPLEFT", a, "TOPRIGHT", 12, 0)
    else
      sTitle:SetPoint("CENTER", sign, "TOP", 0, -20)
      a:SetSize(118, 18); b:SetSize(118, 18)
      a:SetPoint("TOPRIGHT", sign, "TOP", -3, -28); b:SetPoint("TOPLEFT", sign, "TOP", 3, -28)
    end
  end
  placeSwitch(false)
  U.Tip(secBtns.casino, function(tt)
    tt:AddLine("Casino", 1, 0.82, 0)
    tt:AddLine("Slots, Blackjack and Solitaire.", 1, 1, 1, true)
  end)
  U.Tip(secBtns.party, function(tt)
    tt:AddLine("Party Games", 1, 0.82, 0)
    tt:AddLine("Death roll and rock paper scissors, against the house cat or a friend in your party or raid, and chess, against the computer or another player.", 1, 1, 1, true)
  end)
  local signBulbs = {}
  for i = 0, 9 do
    local b = tex(sign, "bulb", 9, 9, "OVERLAY"); b:SetPoint("CENTER", sign, "TOPLEFT", 30 + i * 28.5, -8)
    signBulbs[#signBulbs + 1] = b
  end
  local SKIN = TCF.skinActive   -- (look test) a window skin's own sign (Skin.lua)
  if SKIN and SKIN.CasinoSign then SKIN.CasinoSign(sign, plate, sTitle, signBulbs) end

  local c = TCF:CasinoData()
  cv.view = c.view or "slots"
  -- the game buttons, the limits and the stats. (1.9.3) Each section has its own game buttons, spread over the
  -- room the four had (x 9 to 338, 3 apart), so the two lines keep their 534 px from x 346. Rock paper scissors
  -- has its own button: it opens the arena on that game (cv:OpenGame). Party Games' three buttons are as wide as
  -- their names need (Death roll, Rock paper scissors, Chess); the Casino's three share the room evenly.
  local SECTION_GAMES = {
    casino = { { "slots", "Slots" }, { "blackjack", "Blackjack" }, { "solitaire", "Solitaire" } },
    party = { { "deathroll", "Death roll", 98 }, { "rps", "Rock paper scissors", 152 }, { "chess", "Chess", 73 } },
  }
  local ROW_X, ROW_W, ROW_GAP = 9, 329, 3
  local vbtns = {}
  for sec, list in pairs(SECTION_GAMES) do
    local even = floor((ROW_W - (#list - 1) * ROW_GAP) / #list)
    local x = ROW_X
    for _, v in ipairs(list) do
      local w = v[3] or even
      local b = U.Button(cv, v[2], w, 24, function() cv:OpenGame(v[1]); TCF:PlaySound("click") end)
      b:SetPoint("TOPLEFT", x, -5)
      x = x + w + ROW_GAP
      b.section = sec
      vbtns[v[1]] = b
    end
  end
  cv.viewBtns = vbtns
  U.Tip(vbtns.deathroll, function(tt)
    tt:AddLine("Death roll", 1, 0.82, 0)
    tt:AddLine("Take turns rolling, each roll 1 to the last number. Whoever rolls a 1 loses.", 1, 1, 1, true)
    local why = not vbtns.deathroll:IsEnabled() and TCF.DR and TCF.DR.ShowGameWhy and TCF.DR.ShowGameWhy("deathroll")
    if why then tt:AddLine(why, 1, 0.5, 0.5, true) end
  end)
  U.Tip(vbtns.rps, function(tt)
    tt:AddLine("Rock paper scissors", 1, 0.82, 0)
    tt:AddLine("Pick rock, paper or scissors. Rock beats scissors, scissors beat paper, paper beats rock. A tie plays again.", 1, 1, 1, true)
    local why = not vbtns.rps:IsEnabled() and TCF.DR and TCF.DR.ShowGameWhy and TCF.DR.ShowGameWhy("rps")
    if why then tt:AddLine(why, 1, 0.5, 0.5, true) end
  end)
  U.Tip(vbtns.chess, function(tt)
    tt:AddLine("Chess", 1, 0.82, 0)
    tt:AddLine("Play the computer at eight levels, or challenge a friend in your group or anyone by name.", 1, 1, 1, true)
  end)
  -- (1.9.2) two lines of 534 px that never wrap (a wrapped line ran on under the game): the bets and how much
  -- lucky play is left, then the game's numbers. Each shows a shorter text when its longer one doesn't fit.
  local BAR_W = 534
  local limits = U.Text(cv, "GameFontHighlightSmall", "", "LEFT"); limits:SetPoint("TOPLEFT", 346, -5); limits:SetWidth(BAR_W)
  local stats = U.Text(cv, "GameFontDisableSmall", "", "LEFT"); stats:SetPoint("TOPLEFT", 346, -19); stats:SetWidth(BAR_W)
  for _, fs in ipairs({ limits, stats }) do if fs.SetWordWrap then fs:SetWordWrap(false) end end
  cv.limits, cv.stats, cv.barW = limits, stats, BAR_W
  local statsHit = CreateFrame("Frame", nil, cv); statsHit:SetSize(534, 28); statsHit:SetPoint("TOPLEFT", 346, -3); statsHit:EnableMouse(true)
  U.Tip(statsHit, function(tt)
    if cv.view == "chess" then
      tt:AddLine("Chess", 1, 0.82, 0)
      tt:AddLine("Chess is a game of skill, not a bet: nothing is staked. Rated games change your ratings.", 0.8, 0.8, 0.8, true)
      tt:AddLine("A rating with a ? is new: it settles after 20 games.", 0.7, 0.7, 0.7, true)
      return
    end
    if cv.view == "solitaire" then
      -- (Solitaire isn't a bet: its own numbers)
      local l1, l2 = TCF:SolHeader()
      tt:AddLine("Solitaire", 1, 0.82, 0)
      tt:AddLine(l1, 1, 1, 1, true)
      tt:AddLine(l2, 0.8, 0.8, 0.8, true)
      tt:AddLine("Solitaire is a game of skill, not a bet: nothing is staked. The Collection has every stat.", 0.7, 0.7, 0.7, true)
      return
    end
    tt:AddLine("Casino stats", 1, 0.82, 0)
    for _, g in ipairs(TCF.CASINO_GAMES) do
      tt:AddLine(g.name, 1, 1, 1)
      tt:AddLine(TCF:CasinoStatsLine(g.key), 0.8, 0.8, 0.8, true)
    end
    tt:AddLine("All games", 1, 1, 1)
    tt:AddLine(TCF:CasinoStatsLine(nil), 0.8, 0.8, 0.8, true)
    tt:AddLine("Bets are at least 10 TapCoins and at most half your TapCoins.", 0.7, 0.7, 0.7, true)
  end)

  local function Area(top, h)
    local f = CreateFrame("Frame", nil, cv); f:SetSize(CW, h or CH); f:SetPoint("TOPLEFT", 9, -(top or 32))
    if f.SetClipsChildren then f:SetClipsChildren(true) end
    f:Hide()
    return f
  end
  -- (1.9.3) the top of the Party Games section keeps a strip for a small banner (TCF.UI.InviteBanner(parent, width),
  -- 22 high, the games' full width), and the arena sits under it, as much shorter. Without the banner the strip
  -- stays empty.
  local BANNER_H, BANNER_GAP = 22, 2
  local bannerSlot = CreateFrame("Frame", nil, cv); bannerSlot:SetSize(CW, BANNER_H); bannerSlot:SetPoint("TOPLEFT", 9, -32)
  bannerSlot:Hide()
  cv.bannerSlot = bannerSlot
  if TCF.UI.InviteBanner then
    local ok, banner = pcall(TCF.UI.InviteBanner, bannerSlot, CW)
    if ok and type(banner) == "table" then
      cv.banner = banner
      if banner.GetNumPoints and banner.SetAllPoints and banner:GetNumPoints() == 0 then banner:SetAllPoints(bannerSlot) end
    end
  end
  local slotsBox, bjBox, solBox = Area(), Area(), Area()
  local drBox = Area(32 + BANNER_H + BANNER_GAP, CH - BANNER_H - BANNER_GAP)
  -- (chess) under the strip too: 432 high (full) or 656 (compact), the chess view drawn to fit (V:SetLayout's room)
  local chessBox = Area(32 + BANNER_H + BANNER_GAP, CH - BANNER_H - BANNER_GAP)
  local CHESS_DROP = BANNER_H + BANNER_GAP
  cv.slotsBox, cv.bjBox, cv.deathroll, cv.solBox, cv.chessBox = slotsBox, bjBox, drBox, solBox, chessBox
  cv.slots = SlotsView(slotsBox, cv)
  cv.bj = BlackjackView(bjBox, cv)
  -- the Death roll view (DeathRoll.lua / UI_DeathRoll.lua)
  local drRefresh
  if TCF.UI.CasinoDeathRoll then
    local ok, fn = pcall(TCF.UI.CasinoDeathRoll, drBox, win)
    if ok and type(fn) == "function" then drRefresh = fn
    elseif not ok then
      local err = U.Text(drBox, "GameFontRedSmall", "The death roll table could not be set up: " .. tostring(fn)); err:SetPoint("CENTER"); err:SetWidth(700)
    end
  else
    local soon = U.Text(drBox, "GameFontNormalLarge", "The death roll table is being built."); soon:SetPoint("CENTER")
  end

  -- (1.9.2) the Solitaire table (Solitaire.lua / UI_Solitaire.lua)
  local solRefresh
  if TCF.UI.CasinoSolitaire then
    local ok, fn, view = pcall(TCF.UI.CasinoSolitaire, solBox, win)
    if ok and type(fn) == "function" then solRefresh, cv.sol = fn, view
    elseif not ok then
      local err = U.Text(solBox, "GameFontRedSmall", "The Solitaire table could not be set up: " .. tostring(fn)); err:SetPoint("CENTER"); err:SetWidth(700)
    end
  end
  -- (1.10.0) chess (ChessPlay.lua / UI_Chess.lua): the whole view is TCF.UI.ChessView, Party Games' third game
  if TCF.UI.ChessView then
    local ok, view = pcall(TCF.UI.ChessView, chessBox)
    if ok then cv.chess = view
    else
      local err = U.Text(chessBox, "GameFontRedSmall", "The chess board could not be set up: " .. tostring(view)); err:SetPoint("CENTER"); err:SetWidth(700)
    end
  end
  -- the games that use the compact page's whole height (Solitaire and chess)
  local TALL = { solitaire = true, chess = true }
  -- the Casino's height: 554 with its sign, or (compact) 778 for Solitaire and chess, which use the room the compact
  -- page has under the other games (UI_Window.lua places it)
  function cv:Height(mode)
    mode = mode or self.placedMode
    return (mode == "compact" and TALL[self.view]) and 778 or 554
  end
  function cv:OnPlaced(mode)
    self.placedMode = mode
    placeSwitch(mode == "compact")
    self:SetHeight(self:Height(mode) - 60)
    solBox:SetHeight((mode == "compact" and self.view == "solitaire") and TCF.SOL_BOX_H.compact or CH)
    if self.sol and self.sol.SetLayout and self.sol.mode ~= (mode == "compact" and "compact" or "full") then self.sol:SetLayout(mode) end
    -- (chess) under the Party Games strip: the box is CHESS_DROP shorter than the chess layout, which fits itself to it
    local chessH = ((mode == "compact" and self.view == "chess") and TCF.CHESS_BOX_H.compact or CH) - CHESS_DROP
    chessBox:SetHeight(chessH)
    local cm = mode == "compact" and self.view == "chess" and "compact" or "full"
    if self.chess and (self.chess.mode ~= cm or self.chess.room ~= chessH) then self.chess:SetLayout(cm, chessH) end
  end

  local boxes = { slots = slotsBox, blackjack = bjBox, deathroll = drBox, solitaire = solBox, chess = chessBox }
  -- (1.9.3) the section a view is in: the arena ("deathroll") and chess are Party Games, the rest the Casino
  local function sectionOf(v) return (v == "deathroll" or v == "chess") and "party" or "casino" end
  function cv:Section() return sectionOf(self.view) end
  -- (chess) a save whose Casino game says chess (chess was the Casino's fifth game while it was being made) opens
  -- Party Games on chess
  if c.casinoGame == "chess" then c.casinoGame, c.partyGame, c.view = nil, "chess", "chess"; cv.view = "chess" end
  -- the Casino section's last game (an old save without one: its last view, if that was a Casino game)
  local function casinoGame()
    local g = c.casinoGame
    if boxes[g] and sectionOf(g) == "casino" then return g end
    return (boxes[c.view] and sectionOf(c.view) == "casino") and c.view or "slots"
  end
  -- Party Games' last game: the arena or chess
  local function partyGame()
    return (c.partyGame == "chess" and boxes.chess) and "chess" or "deathroll"
  end
  -- the game buttons, the switch and the banner's strip as the view on screen has them: the section's own game
  -- buttons, its game lit (in Party Games the game the arena shows, or chess); a party game the arena can't show
  -- now (the other one is being played) can't be picked (chess always can)
  local function syncButtons()
    local sec = sectionOf(cv.view)
    local lit = cv.view
    local DR = TCF.DR
    if cv.view == "deathroll" then lit = DR and DR.ViewGame and DR.ViewGame() or "deathroll" end
    for k, b in pairs(vbtns) do
      local mine = b.section == sec
      if (b:IsShown() and true or false) ~= mine then b:SetShown(mine) end
      if k == lit then b:LockHighlight() else b:UnlockHighlight() end
      if b.section == "party" and k ~= "chess" then b:SetEnabled(not (DR and DR.CanShowGame) or DR.CanShowGame(k)) end
    end
    for k, b in pairs(secBtns) do if k == sec then b:LockHighlight() else b:UnlockHighlight() end end
    if (bannerSlot:IsShown() and true or false) ~= (sec == "party") then bannerSlot:SetShown(sec == "party") end
  end
  cv.SyncButtons = syncButtons
  -- a section: its last game (Party Games: chess, or the arena on the game it showed last)
  function cv:SetSection(sec)
    if sec == "party" then self:SetView(partyGame()) else self:SetView(casinoGame()) end
  end
  -- a game button: a Casino game, or a party game (the arena, on that game: refused while the other one is
  -- being played, as the arena's own switch was)
  function cv:OpenGame(key)
    if key == "deathroll" or key == "rps" then
      self:SetView("deathroll")
      if TCF.DR and TCF.DR.ShowGame then TCF.DR.ShowGame(key) end
      syncButtons()
      self:Refresh(false)
    else
      self:SetView(key)
    end
  end
  function cv:SetView(v)
    -- (1.9.3) "rps": the arena on rock paper scissors; "casino" and "party": a section's last game
    if v == "rps" then return self:OpenGame("rps") end
    if v == "casino" or v == "party" then return self:SetSection(v) end
    if not boxes[v] then v = "slots" end
    local was = self.view
    -- leaving a game mid-animation finishes it (and pays)
    if self.view ~= v then
      if self.view == "slots" then self.slots:Finish() elseif self.view == "blackjack" then self.bj:Finish()
      elseif self.view == "deathroll" then TCF:CasinoCollect("rps") end   -- a win whose signs were still showing
      TCF:CasinoUnveil()   -- the game left behind is up to date when it shows again
    end
    self.view = v
    TCF:CasinoData().view = v
    if sectionOf(v) == "casino" then TCF:CasinoData().casinoGame = v else TCF:CasinoData().partyGame = v end
    -- (compact) Solitaire is taller: the Casino is placed again when it comes or goes
    if (TALL[was] or false) ~= (TALL[v] or false) and self.placedMode == "compact" and win.PlaceCasino then win:PlaceCasino()
    elseif TALL[was] and TALL[v] and was ~= v and self.placedMode == "compact" then self:OnPlaced("compact") end
    for k, b in pairs(boxes) do b:SetShown(k == v) end
    syncButtons()
    -- (the compact menu button names the section: "Casino: Party Games")
    if win.RefreshMenuButton then win:RefreshMenuButton() end
    self:Refresh(false)
  end
  function cv:SetBet(n)
    TCF:CasinoData().bet = TCF:CasinoClampBet(n) or TCF.CASINO_MIN_BET
    self:Refresh(true)
  end
  function cv:StepBet(dir)
    local b = TCF:CasinoData().bet or TCF.CASINO_MIN_BET
    if dir > 0 then local s = stepFor(b); self:SetBet(floor(b / s) * s + s)
    else local s = stepFor(b - 1); self:SetBet(math.ceil(b / s) * s - s) end
  end
  -- a round still running in the game on screen when the page shows it again (after changing game, closing
  -- and opening the window, or a /reload) is veiled as it was before the round, like one played here: its
  -- bet doesn't show as lost before it ends (TCF:CasinoVeilRunning). Returns true when it veiled one now.
  local function veilRunning()
    local key = cv.view
    if key == "deathroll" and TCF.DR and TCF.DR.ViewGame then key = TCF.DR.ViewGame() end
    if TCF:CasinoVeiled(key) then return false end
    local stake, luck
    if key == "blackjack" then
      local st = TCF:BJInPlay() and TCF:BJState()
      if st then
        stake, luck = 0, 0
        for _, h in ipairs(st.hands) do
          local b = tonumber(h.bet) or 0
          stake, luck = stake + b, luck + max(0, min(b, tonumber(h.luck) or 0))
        end
      end
    elseif key == "deathroll" or key == "rps" then
      local g, running
      if key == "deathroll" then g, running = TCF:DeathRollSolo() else g, running = TCF:RPSSolo() end
      if running and g then stake, luck = g.bet, g.luck end
    end
    return stake ~= nil and TCF:CasinoVeilRunning(key, stake, luck)
  end
  function cv:Refresh(light)
    syncButtons()
    if self.view == "chess" then
      -- (not a bet: the two lines are the ratings)
      local CPl = TCF.ChessPlay
      local c = TCF.ChessData and TCF:ChessData()
      local N = TCF.Commas
      if CPl and c then
        fitText(limits, BAR_W, { string.format("Chess rating %s   Vs computer rating %s", CPl.RatingText(c.pvp.r, c.pvp.n), CPl.RatingText(c.cpu.r, c.cpu.n)) })
        fitText(stats, BAR_W, {
          string.format("Against players: won %s, lost %s, drawn %s   Against the computer: won %s, lost %s, drawn %s", N(c.pvp.w), N(c.pvp.l), N(c.pvp.d), N(c.cpu.w), N(c.cpu.l), N(c.cpu.d)),
          string.format("Players: %s-%s-%s   Computer: %s-%s-%s", N(c.pvp.w), N(c.pvp.l), N(c.pvp.d), N(c.cpu.w), N(c.cpu.l), N(c.cpu.d)) })
      end
      if self.chess then self.chess:Refresh() end
      return
    end
    if self.view == "solitaire" then
      -- (not a bet: the two lines are Solitaire's, each the shorter one when the longer doesn't fit)
      local a1, a2 = TCF:SolHeader(1)
      local b1, b2 = TCF:SolHeader(2)
      local c1, c2 = TCF:SolHeader(3)
      fitText(limits, BAR_W, { a1, b1, c1 }); fitText(stats, BAR_W, { a2, b2, c2 })
      if solRefresh then solRefresh(light) end
      return
    end
    veilRunning()
    local lo, hi = TCF:CasinoShownLimits()
    local luck = "   " .. TCF:CasinoLuckyBarText()
    if hi >= lo then
      local range = string.format("Bets: %s to %s TapCoins", lo, TCF.Commas(hi))
      fitText(limits, BAR_W, {
        range .. " |cff999999(at most half your TapCoins)|r" .. luck,
        range .. luck,
        string.format("Bets: %s to %s", lo, TCF.CasinoShortBet(hi)) .. luck,
      })
    else
      local need = "|cffff8080You need at least " .. TCF.CASINO_MIN_COINS .. " TapCoins to play: a bet is at most half your TapCoins.|r"
      fitText(limits, BAR_W, { need .. luck, need })
    end
    -- the Death roll view also plays rock paper scissors: the stats of the game on screen (lucky play is
    -- on the line above; the stats' tooltip has everything)
    local key = self.view
    if key == "deathroll" and TCF.DR and TCF.DR.ViewGame then key = TCF.DR.ViewGame() end
    fitText(stats, BAR_W, { TCF:CasinoStatsLine(key, 1), TCF:CasinoStatsLine(key, 2), TCF:CasinoStatsLine(key, 3) })
    if self.view == "slots" then self.slots:Refresh(light)
    elseif self.view == "blackjack" then self.bj:Refresh(light)
    elseif drRefresh then drRefresh(light) end
  end
  -- the tab or the window closes: finish any spin or deal and pay what it won
  cv:SetScript("OnHide", function()
    cv.slots:Finish(); cv.bj:Finish()
    TCF:CasinoCollect("slots"); TCF:CasinoCollect("blackjack"); TCF:CasinoCollect("rps")
    TCF:CasinoUnveil()   -- and everything on the page is up to date the next time it shows
  end)
  cv:SetScript("OnShow", function() cv:Refresh(true) end)
  -- a game whose reveal is still playing on screen (its veil stays on until it ends)
  local function revealing(game)
    if game == "slots" then return cv.slots.spinning and true or false
    elseif game == "blackjack" then return cv.bj:Busy() or TCF:BJInPlay()
    elseif game == "deathroll" then return TCF.DR and TCF.DR.Revealing and TCF.DR.Revealing() or false
    elseif game == "rps" then return TCF.RPS and TCF.RPS.Revealing and TCF.RPS.Revealing() or false end
    return false
  end
  cv:SetScript("OnUpdate", function(_, e)
    cv.clock = (cv.clock or 0) + e
    -- (1.9.3) the arena can change its game by itself (a challenge comes in): the game buttons follow
    cv.syncAt = (cv.syncAt or 0) + e
    if cv.syncAt >= 0.25 then cv.syncAt = 0; syncButtons() end
    -- a veil whose game isn't on screen or isn't showing a round any more comes off (the games lift their
    -- own when the reveal ends; this catches the rest)
    for game in pairs(TCF.casinoVeils) do
      if not (TCF.CasinoWatching(game) and revealing(game)) then
        TCF:CasinoCollect(game)   -- a win its game was still holding for the reveal (a reveal cut short)
        TCF:CasinoUnveil(game); cv:Refresh(true)
      end
    end
    if veilRunning() then cv:Refresh(true) end
    for i, b in ipairs(signBulbs) do
      if (i + floor(cv.clock * 2.5)) % 2 == 0 then b:SetVertexColor(1, 0.86, 0.3) else b:SetVertexColor(0.55, 0.32, 0.3) end
    end
  end)
  cv:SetView(cv.view)
  return function(light) cv:Refresh(light) end
end

-- TapCatForever: the Casino's Solitaire table (1.9.2). The rules, saves and rewards are in Solitaire.lua; this file
-- draws them: TCF.UI.CasinoSolitaire(box, win) fills the Solitaire box of the Casino tab (UI_Casino.lua) and
-- returns its refresh function (and the view, TCF.solView).
--
-- Full layout (the box is 870 x 456): the table on the left (cards 72 x 101, columns 84 apart from x 24, the
-- stock, the waste and the four foundations on top at y 12, the columns from y 126), and a side board on the
-- right (x 628): the mode, Easy / Classic / Hard, the clock and moves, New game / Undo / Hint / Finish, the
-- Daily Deal, the Solitaire level (with the Leaderboard button, 1.9.3) and the card back with the Collection button.
-- The Collection's tabs: Card backs, Table, Stats and (1.9.3) Leaderboard, the realm's Solitaire boards.
-- Compact layout (the window's compact Casino is 888 x 778 for Solitaire, so the box is 870 x 680): the same
-- cards in a card layer at 1.5 times their size, no side board, a status line and a row of big buttons at the
-- bottom (New game, Undo, Hint, Finish, Daily, Collection, Leaderboard); New game opens a small chooser (Easy,
-- Classic, Hard, Daily Deal).
--
-- Everything is clicked with the mouse: click a card to pick it up (and the cards over it), click where it goes.
-- A double click or a right click sends a card home (or to the best column); a right click on the felt sends
-- every safe card home. Cards can be dragged too. The clock only runs while the table shows, and after 90
-- seconds without a click the table pauses behind a cover until the next click. (The Daily Deal's first try is
-- timed from its first move whatever the window does: Solitaire.lua catchUp.)
--
-- The 52 cards are made once and moved around; the cards take no mouse clicks themselves: one hit frame over the
-- table works out which pile and card is under the cursor (V:HitTest, from the rectangles V:Render keeps). One
-- OnUpdate runs only while something moves or the clock runs.
local ADDON, TCF = ...
local floor, min, max, abs, sin, cos, pi, random = math.floor, math.min, math.max, math.abs, math.sin, math.cos, math.pi, math.random
local S = TCF.Sol

local CART = TCF.ART_PATH .. "casino\\"
local CW, FULL_H, COMPACT_H = 870, 456, 680
local BAR_H = 98                  -- the compact button row (and the status line over it)
TCF.SOL_BOX_H = { full = FULL_H, compact = COMPACT_H }
local CARD_W, CARD_H = 72, 101
local STOCK, WASTE = S.STOCK, S.WASTE

-- the card layer's layout, in its own units (compact: the layer is scaled 1.5, so 13, 34 and 26 Casino units
-- are 26/3, 34/1.5 and 26/1.5 here; it ends at the button row, 582 Casino units down). A column keeps its
-- face-up step at minUp or more up to 10 cards; a longer one squeezes, never under 12, and always ends above
-- the bottom (tools/tests/test_solitaire_ui.py tries every column a game can make)
local LAYOUTS = {
  full = { scale = 1, w = 620, h = FULL_H, x0 = 24, step = 84, topY = 12, tabY = 126, bottom = 450, down = 9, up = 24, minUp = 17, fan = 18 },
  compact = { scale = 1.5, w = 580, h = 388, x0 = 8, step = 82, topY = 2, tabY = 108, bottom = 386, down = 26 / 3, up = 34 / 1.5, minUp = 26 / 1.5, fan = 16 },
}
TCF.SOL_LAYOUTS = LAYOUTS
local DOUBLE_CLICK, DRAG_PX = 0.35, 5
local SLIDE, DEAL_TIME, FINISH_STEP, MISS_BACK = 0.12, 0.6, 0.08, 0.15
local GOLD_RING, GREEN_RING, CYAN_RING = { 1, 0.82, 0.25 }, { 0.35, 1, 0.45 }, { 0.3, 0.9, 1 }

local function tex(parent, name, w, h, layer, sub)
  local t = parent:CreateTexture(nil, layer or "ARTWORK", nil, sub or 0)
  if name then t:SetTexture(CART .. name) end
  if w then t:SetSize(w, h) end
  return t
end
local function at(r, parent, x, y, point)
  r:ClearAllPoints(); r:SetPoint(point or "TOPLEFT", parent, "TOPLEFT", x, -y)
end
local function level(f, parent, plus)
  if f.SetFrameLevel and parent.GetFrameLevel then pcall(f.SetFrameLevel, f, (parent:GetFrameLevel() or 1) + plus) end
end
local function easeOut(p) return 1 - (1 - p) ^ 3 end
local function now() return GetTime and GetTime() or 0 end
local function bigFont(fs, size)
  if fs and fs.SetFont and fs.GetFont then local f = fs:GetFont(); if f then fs:SetFont(f, size, "") end end
end
-- a button's text at a bigger size in every state (a button puts its normal, highlight or disabled font back on
-- its text when its state changes, so the size goes into font objects made once)
local bigFonts = {}
local function bigButton(b, size)
  if not (CreateFont and b.SetNormalFontObject and b.SetDisabledFontObject) then bigFont(b.GetFontString and b:GetFontString(), size); return end
  local set = bigFonts[size]
  if not set then
    set = {}
    for i, base in ipairs({ "GameFontNormal", "GameFontHighlight", "GameFontDisable" }) do
      local f = CreateFont("TapCatForeverSolFont" .. size .. "_" .. i)
      if _G[base] and f.CopyFontObject then f:CopyFontObject(_G[base]) end
      local path = f.GetFont and f:GetFont()
      if path then f:SetFont(path, size, "") end
      set[i] = f
    end
    bigFonts[size] = set
  end
  b:SetNormalFontObject(set[1]); b:SetHighlightFontObject(set[2]); b:SetDisabledFontObject(set[3])
end

-- a button back at the template's own text (the full layout, after the compact one made it big)
local function plainButton(b)
  if b.SetNormalFontObject and _G.GameFontNormal and _G.GameFontHighlight and _G.GameFontDisable then
    b:SetNormalFontObject(_G.GameFontNormal); b:SetHighlightFontObject(_G.GameFontHighlight); b:SetDisabledFontObject(_G.GameFontDisable)
  end
end

---------------------------------------------------------------- where piles and cards go
local function pileXY(lay, p)
  if p == STOCK then return lay.x0, lay.topY end
  if p == WASTE then return lay.x0 + lay.step, lay.topY end
  if p >= 11 and p <= 14 then return lay.x0 + (p - 10 + 2) * lay.step, lay.topY end
  return lay.x0 + (p - 1) * lay.step, lay.tabY
end
TCF.SolPileXY = pileXY

-- a column's steps: face-down, face-up (closer together for a long column, so it ends above lay.bottom)
local function colSteps(lay, nd, nu)
  local ds, us = lay.down, lay.up
  if nu > 1 then
    local room = lay.bottom - lay.tabY - CARD_H - nd * ds
    us = min(lay.up, room / (nu - 1))
    if us < lay.minUp then
      -- still too long at the closest the face-up cards go: the face-down ones close up, then the face-up ones
      if nd > 0 then ds = min(lay.down, max(4, (lay.bottom - lay.tabY - CARD_H - (nu - 1) * lay.minUp) / nd)) end
      room = lay.bottom - lay.tabY - CARD_H - nd * ds
      us = max(12, min(lay.minUp, room / (nu - 1)))
    end
  end
  return ds, us
end
TCF.SolColSteps = colSteps

---------------------------------------------------------------- the view
function TCF.UI.CasinoSolitaire(box, win)
  local U = TCF.UI
  local V = { box = box, win = win, cards = {}, mode = "full", anims = 0 }
  TCF.solView = V
  TCF:SolData()

  -- the felt: the wood and its rail (three slices, so a taller table keeps the same rail), and the tinted cloth
  local function sliced(name, sub)
    local parts = {}
    for i, r in ipairs({ { 0, 0.25 }, { 0.25, 0.75 }, { 0.75, 1 } }) do
      local t = tex(box, name, nil, nil, "BACKGROUND", sub)
      t:SetTexCoord(0, 1, r[1], r[2])
      parts[i] = t
    end
    return parts
  end
  V.felt = sliced("sol_felt", 0)
  V.cloth = sliced("sol_cloth", 1)

  -- the card layer (its own scale in compact) and what sits in it
  local layer = CreateFrame("Frame", nil, box)
  layer:SetSize(LAYOUTS.full.w, LAYOUTS.full.h)
  at(layer, box, 0, 0)
  level(layer, box, 2)
  V.layer = layer
  local slots = {}
  local function slot(p, suitArt)
    local t = tex(layer, "sol_slot", CARD_W, CARD_H, "BACKGROUND", 2); t:SetTexCoord(0, 1, 0, 180 / 256)
    local icon
    if suitArt then icon = tex(layer, suitArt, 34, 34, "BORDER"); icon:SetAlpha(0.22) end
    slots[p] = { t = t, icon = icon }
  end
  slot(STOCK); slot(WASTE)
  for s, name in ipairs({ "spades", "hearts", "clubs", "diamonds" }) do slot(10 + s, "suit_" .. name) end
  for i = 1, 7 do slot(i) end
  slots[WASTE].t:SetAlpha(0.45)
  V.slots = slots
  local recycle = tex(layer, "sol_recycle", 30, 30, "BORDER"); V.recycle = recycle

  -- the 52 cards, made once
  local cardFrame = CreateFrame("Frame", nil, layer); cardFrame:SetAllPoints(layer); level(cardFrame, layer, 1)
  V.cardFrame = cardFrame
  for code = 1, 52 do
    local c = TCF.UI.CasinoCard(cardFrame, { sol = true })
    c:Set(code, false)
    c:Hide()
    c.x, c.y = 0, 0
    V.cards[code] = c
  end
  -- the showpiece backs' moving layer, over the stock's top card
  local fxOver = CreateFrame("Frame", nil, layer); fxOver:SetAllPoints(layer); level(fxOver, layer, 100)
  local stockFx = tex(fxOver, nil, CARD_W, CARD_H, "OVERLAY", 3); stockFx:SetBlendMode("ADD"); stockFx:Hide()
  V.stockFx = stockFx
  -- how many cards the stock has left, on its top card
  local stockBadge = fxOver:CreateTexture(nil, "ARTWORK"); stockBadge:SetColorTexture(0.05, 0.04, 0.08, 0.78); stockBadge:SetSize(26, 15)
  local stockCount = fxOver:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall"); V.stockCount, V.stockBadge = stockCount, stockBadge
  stockCount:SetShadowOffset(1, -1)

  -- rings: the picked cards (gold), where they can go (green), a hint (cyan)
  local ringFrame = CreateFrame("Frame", nil, layer); ringFrame:SetAllPoints(layer); level(ringFrame, layer, 150)
  local ringPool = {}
  local function ring(i)
    local r = ringPool[i]
    if not r then
      r = ringFrame:CreateTexture(nil, "OVERLAY"); r:SetTexture(CART .. "sol_ring"); r:SetTexCoord(0, 1, 0, 180 / 256)
      ringPool[i] = r
    end
    return r
  end
  V.ringPool = ringPool

  -- the hit frame: one frame over the table answers every click and drag
  local hit = CreateFrame("Frame", nil, layer); hit:SetAllPoints(layer); level(hit, layer, 200)
  hit:EnableMouse(true)
  V.hit = hit

  -- the pause cover
  local cover = CreateFrame("Button", nil, box); level(cover, box, 260)
  local coverBg = cover:CreateTexture(nil, "BACKGROUND"); coverBg:SetAllPoints(); coverBg:SetColorTexture(0.05, 0.12, 0.08, 0.95)
  local coverText = U.Text(cover, "GameFontNormalHuge", "Paused, click to go on"); coverText:SetPoint("CENTER", 0, 10)
  local coverSub = U.Text(cover, "GameFontHighlight", "The clock waits for you."); coverSub:SetPoint("TOP", coverText, "BOTTOM", 0, -8)
  coverSub:SetTextColor(0.8, 0.9, 0.85)
  cover:SetScript("OnClick", function() V:Resume() end)
  cover:Hide()
  V.cover, V.coverText, V.coverSub = cover, coverText, coverSub

  -- the win: bouncing cards (their trails), the banner, coins
  local fx = CreateFrame("Frame", nil, box); fx:SetAllPoints(box); level(fx, box, 1)
  if fx.SetClipsChildren then fx:SetClipsChildren(true) end
  V.fxFrame = fx
  local trails = {}
  V.trails = trails
  -- (the banner grows and pulses with SetScale, so it hangs on a 1 px anchor with no offset: it stays centred)
  local bannerAt = CreateFrame("Frame", nil, box); bannerAt:SetSize(1, 1)
  local banner = CreateFrame("Frame", nil, box); banner:SetSize(440, 80); level(banner, box, 280)
  banner:SetPoint("CENTER", bannerAt, "CENTER", 0, 0)
  V.bannerAt = bannerAt
  local bglow = tex(banner, "glow", 500, 130, "BACKGROUND"); bglow:SetPoint("CENTER"); bglow:SetBlendMode("ADD"); bglow:SetVertexColor(1, 0.75, 0.2)
  local bplate = banner:CreateTexture(nil, "BORDER"); bplate:SetPoint("TOPLEFT", 10, 4); bplate:SetPoint("BOTTOMRIGHT", -10, -6)
  bplate:SetColorTexture(0.05, 0.04, 0.08, 0.82)
  banner.text = U.Text(banner, "GameFontNormalHuge"); banner.text:SetPoint("CENTER", 0, 10)
  banner.sub = U.Text(banner, "GameFontHighlight"); banner.sub:SetPoint("TOP", banner.text, "BOTTOM", 0, -6)
  banner:Hide()
  V.banner = banner
  local burst = TCF.FaireBurst and TCF.FaireBurst(box)
  if burst and burst.layer then level(burst.layer, box, 270) end
  V.burst = burst

  ---------------------------------------------------------------- the side board (full layout)
  local side = CreateFrame("Frame", nil, box); side:SetSize(232, 440); at(side, box, 628, 8); level(side, box, 20)
  local sideBg = side:CreateTexture(nil, "BACKGROUND"); sideBg:SetAllPoints(); sideBg:SetColorTexture(0.03, 0.09, 0.06, 0.74)
  V.side = side
  local SX = 12
  local modeName = U.Text(side, "GameFontNormalHuge", "", "CENTER"); at(modeName, side, 116, 8, "TOP"); modeName:SetTextColor(1, 0.85, 0.3)
  local modeDesc = U.Text(side, "GameFontHighlightSmall", "", "CENTER"); at(modeDesc, side, 116, 34, "TOP"); modeDesc:SetTextColor(0.8, 0.85, 0.8)
  local help = U.Button(side, "?", 24, 22, nil); at(help, side, 200, 8)
  U.Tip(help, function(tt) V:HowToPlay(tt) end)
  V.modeName, V.modeDesc, V.help = modeName, modeDesc, help
  local modeBtns = {}
  for i, key in ipairs(S.MODE_ORDER) do
    local b = U.Button(side, S.MODES[key].name, 68, 22, function() V:SetMode(key) end)
    at(b, side, SX + (i - 1) * 70, 52)
    U.Tip(b, function(tt)
      local m = S.MODES[key]
      tt:AddLine(m.name, 1, 0.82, 0)
      tt:AddLine(m.desc .. ". Undo as much as you like.", 1, 1, 1, true)
      tt:AddLine(string.format("A win is worth %d XP.", m.xp), 0.4, 1, 0.4)
      if key == "easy" then tt:AddLine("Easy wins don't count toward win streaks.", 0.8, 0.8, 0.8, true) end
      tt:AddLine("Each mode keeps its own game, so you can switch and come back.", 0.8, 0.8, 0.8, true)
    end)
    modeBtns[key] = b
  end
  V.modeBtns = modeBtns
  local tLabel = U.Text(side, "GameFontNormalSmall", "Time"); at(tLabel, side, 62, 84, "TOP")
  local mLabel = U.Text(side, "GameFontNormalSmall", "Moves"); at(mLabel, side, 170, 84, "TOP")
  local tValue = U.Text(side, "GameFontHighlightLarge", "0:00"); at(tValue, side, 62, 99, "TOP"); bigFont(tValue, 22)
  local mValue = U.Text(side, "GameFontHighlightLarge", "0"); at(mValue, side, 170, 99, "TOP"); bigFont(mValue, 22)
  V.tValue, V.mValue = tValue, mValue
  local actions = {}
  for i, a in ipairs({ { "new", "New game" }, { "undo", "Undo" }, { "hint", "Hint" }, { "finish", "Finish" } }) do
    local b = U.Button(side, a[2], 102, 24, function() V:Action(a[1]) end)
    at(b, side, SX + ((i - 1) % 2) * 106, 130 + floor((i - 1) / 2) * 28)
    if a[1] == "new" then if TCF.SkinMark then TCF:SkinMark(b, "primary") end end   -- (look test, Skin.lua)
    actions[a[1]] = b
  end
  V.actions = actions
  U.Tip(actions.new, function(tt)
    if V.key == "daily" then
      tt:AddLine("Restart", 1, 0.82, 0)
      tt:AddLine("Start the Daily Deal again, for practice. Only your first try can go on the realm board.", 1, 1, 1, true)
    else
      tt:AddLine("New game", 1, 0.82, 0)
      tt:AddLine("Deal a new game. Leaving a game you've played counts as a loss.", 1, 1, 1, true)
    end
  end)
  U.Tip(actions.undo, function(tt)
    tt:AddLine("Undo", 1, 0.82, 0)
    tt:AddLine("Take back your last move.", 1, 1, 1, true)
    if V.key == "daily" then tt:AddLine("On the Daily Deal each Undo adds 5 seconds to your time.", 1, 0.7, 0.4, true) end
  end)
  U.Tip(actions.hint, function(tt)
    tt:AddLine("Hint", 1, 0.82, 0)
    tt:AddLine("Shows a move that helps.", 1, 1, 1, true)
    if V.key == "daily" then tt:AddLine("On the Daily Deal each Hint adds 15 seconds to your time.", 1, 0.7, 0.4, true) end
  end)
  U.Tip(actions.finish, function(tt)
    tt:AddLine("Finish", 1, 0.82, 0)
    tt:AddLine("Once every card is face up, plays all the cards home for you.", 1, 1, 1, true)
  end)
  local msg = U.Text(side, "GameFontHighlightSmall", "", "CENTER"); at(msg, side, 116, 188, "TOP"); msg:SetWidth(212)
  msg:SetTextColor(1, 0.9, 0.6)
  V.msg = msg

  -- the Daily Deal box
  local daily = CreateFrame("Frame", nil, side); daily:SetSize(216, 120); at(daily, side, 8, 214)
  local dBg = daily:CreateTexture(nil, "BACKGROUND"); dBg:SetAllPoints(); dBg:SetColorTexture(0.1, 0.07, 0.16, 0.85)
  local dEdge = daily:CreateTexture(nil, "BORDER"); dEdge:SetPoint("TOPLEFT"); dEdge:SetPoint("TOPRIGHT"); dEdge:SetHeight(2); dEdge:SetColorTexture(1, 0.82, 0.3, 0.8)
  local dTitle = U.Text(daily, "GameFontNormal", "Daily Deal", "LEFT"); at(dTitle, daily, 8, 7)
  local dDay = U.Text(daily, "GameFontHighlightSmall", "", "RIGHT"); dDay:SetPoint("TOPRIGHT", daily, "TOPRIGHT", -8, -9)
  local dLine1 = U.Text(daily, "GameFontHighlightSmall", "Same deal for everyone today.", "LEFT"); at(dLine1, daily, 8, 26)
  local dLine2 = U.Text(daily, "GameFontHighlightSmall", "", "LEFT"); at(dLine2, daily, 8, 41); dLine2:SetWidth(204)
  local dLine3 = U.Text(daily, "GameFontHighlightSmall", "", "LEFT"); at(dLine3, daily, 8, 56); dLine3:SetWidth(204)
  local dPlay = U.Button(daily, "Play", 74, 22, function()
    local info = TCF:SolDailyInfo()
    if info.played and info.won and V.key == "daily" then V:NewGame("daily") else V:PlayDaily() end
  end)
  at(dPlay, daily, 8, 74)
  local dStreak = U.Text(daily, "GameFontHighlightSmall", "", "LEFT"); at(dStreak, daily, 90, 79); dStreak:SetWidth(120)
  local dLeft = U.Text(daily, "GameFontDisableSmall", "", "LEFT"); at(dLeft, daily, 8, 102); dLeft:SetWidth(204)
  if dStreak.SetWordWrap then dStreak:SetWordWrap(false) end
  V.dailyBox = { frame = daily, day = dDay, line2 = dLine2, line3 = dLine3, play = dPlay, streak = dStreak, left = dLeft }
  local dHit = CreateFrame("Frame", nil, daily); dHit:SetSize(216, 70); at(dHit, daily, 0, 0); dHit:EnableMouse(true)
  U.Tip(dHit, function(tt) V:DailyTip(tt) end)
  U.Tip(dPlay, function(tt) V:DailyTip(tt) end)

  -- the level bar
  local lvlTitle = U.Text(side, "GameFontNormal", "", "LEFT"); at(lvlTitle, side, SX, 344)
  local bar = CreateFrame("StatusBar", nil, side); bar:SetSize(208, 10); at(bar, side, SX, 362)
  if bar.SetStatusBarTexture then bar:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar") end
  if bar.SetStatusBarColor then bar:SetStatusBarColor(1, 0.78, 0.2) end
  bar:SetMinMaxValues(0, 1); bar:SetValue(0)
  local barBg = bar:CreateTexture(nil, "BACKGROUND"); barBg:SetAllPoints(); barBg:SetColorTexture(0, 0, 0, 0.6)
  local lvlText = U.Text(side, "GameFontHighlightSmall", "", "LEFT"); at(lvlText, side, SX, 376); lvlText:SetWidth(212)
  if lvlText.SetWordWrap then lvlText:SetWordWrap(false) end
  V.lvlTitle, V.bar, V.lvlText = lvlTitle, bar, lvlText
  local lvlHit = CreateFrame("Frame", nil, side); lvlHit:SetSize(212, 46); at(lvlHit, side, SX, 342); lvlHit:EnableMouse(true)
  U.Tip(lvlHit, function(tt) V:LevelTip(tt) end)
  -- (1.9.3) the realm's Solitaire boards, on the level's row (the Collection's Leaderboard tab)
  local lbBtn = U.Button(side, "Leaderboard", 92, 20, function() V:ShowCollection(true, "board") end); at(lbBtn, side, SX + 116, 340)
  level(lbBtn, side, 5)
  U.Tip(lbBtn, function(tt) V:BoardTip(tt) end)
  V.lbBtn = lbBtn

  -- the card back in use, and the Collection
  local backPic = tex(side, nil, 32, 45, "ARTWORK"); at(backPic, side, SX, 392); backPic:SetTexCoord(0, 1, 0, 180 / 256)
  local backFx = tex(side, nil, 32, 45, "OVERLAY"); at(backFx, side, SX, 392); backFx:SetBlendMode("ADD"); backFx:Hide()
  local coll = U.Button(side, "Collection", 110, 22, function() V:ShowCollection(true) end); at(coll, side, SX + 44, 394)
  local collText = U.Text(side, "GameFontHighlightSmall", "", "LEFT"); at(collText, side, SX + 46, 421)
  V.backPic, V.backFx, V.collBtn, V.collText = backPic, backFx, coll, collText
  U.Tip(coll, function(tt)
    tt:AddLine("Collection", 1, 0.82, 0)
    tt:AddLine("Card backs, table felts, card fronts, your Solitaire stats and the realm leaderboard.", 1, 1, 1, true)
  end)

  ---------------------------------------------------------------- the compact controls
  local bottom = CreateFrame("Frame", nil, box); bottom:SetSize(CW, BAR_H); at(bottom, box, 0, COMPACT_H - BAR_H); level(bottom, box, 20)
  local bottomBg = bottom:CreateTexture(nil, "BACKGROUND"); bottomBg:SetAllPoints(); bottomBg:SetColorTexture(0.03, 0.09, 0.06, 0.62)
  local status = U.Text(bottom, "GameFontHighlightLarge", "", "CENTER"); at(status, bottom, CW / 2 - 22, 7, "TOP"); bigFont(status, 26)
  status:SetWidth(CW - 64)
  if status.SetWordWrap then status:SetWordWrap(false) end
  local cbtns = {}
  -- (1.9.3) seven buttons: the leaderboard joined the row, so each is as wide as its word needs (836 px in all,
  -- centred) and the text a little smaller
  local bx = 17
  local ROW = { { "new", "New game", 120 }, { "undo", "Undo", 104 }, { "hint", "Hint", 104 }, { "finish", "Finish", 104 },
                { "daily", "Daily", 104 }, { "coll", "Collection", 126 }, { "board", "Leaderboard", 138 } }
  TCF.SOL_COMPACT_ROW = ROW
  for _, a in ipairs(ROW) do
    local b = U.Button(bottom, a[2], a[3], 48, function()
      if a[1] == "daily" then V:PlayDaily() elseif a[1] == "coll" then V:ShowCollection(true)
      elseif a[1] == "board" then V:ShowCollection(true, "board") else V:Action(a[1]) end
    end)
    at(b, bottom, bx, 44)
    bx = bx + a[3] + 6
    if a[1] == "new" then if TCF.SkinMark then TCF:SkinMark(b, "primary") end end   -- (look test, Skin.lua)
    bigButton(b, 20)
    cbtns[a[1]] = b
  end
  U.Tip(cbtns.board, function(tt) V:BoardTip(tt) end)
  -- how to play (the full layout's "?")
  local chelp = U.Button(bottom, "?", 36, 32, nil); at(chelp, bottom, CW - 42, 4)
  bigButton(chelp, 20)
  U.Tip(chelp, function(tt) V:HowToPlay(tt) end)
  U.Tip(cbtns.daily, function(tt) V:DailyTip(tt) end)
  bottom:Hide()
  V.bottom, V.status, V.cbtns, V.chelp = bottom, status, cbtns, chelp
  -- New game's chooser (compact): the three modes, the Daily Deal (Restart when it is the game on the table) and
  -- what the full layout's Daily Deal box says
  local chooser = U.Panel(box, 460, 390, 0.97); level(chooser, box, 300)
  local chBg = chooser:CreateTexture(nil, "BACKGROUND", nil, -1); chBg:SetPoint("TOPLEFT", 4, -4); chBg:SetPoint("BOTTOMRIGHT", -4, 4)
  chBg:SetColorTexture(0.06, 0.05, 0.09, 1)
  chooser:SetPoint("CENTER", box, "CENTER", 0, 0)
  chooser:EnableMouse(true)
  local chTitle = U.Text(chooser, "GameFontNormalLarge", "New game"); chTitle:SetPoint("TOP", 0, -14); bigFont(chTitle, 26)
  local chBtns = {}
  for i, key in ipairs({ "easy", "classic", "hard", "daily" }) do
    local label = key == "daily" and "Daily Deal" or S.MODES[key].name
    local b = U.Button(chooser, label, 400, 46, function()
      chooser:Hide()
      if key == V.key then V:NewGame(key)   -- (the Daily Deal on the table: a restart, for practice)
      elseif key == "daily" then V:PlayDaily() else V:SetMode(key) end
    end)
    b:SetPoint("TOP", 0, -50 - (i - 1) * 52)
    bigButton(b, 22)
    if key == "daily" then U.Tip(b, function(tt) V:DailyTip(tt) end)
    else
      U.Tip(b, function(tt)
        local m = S.MODES[key]
        tt:AddLine(m.name, 1, 0.82, 0)
        tt:AddLine(m.desc .. ". Undo as much as you like.", 1, 1, 1, true)
        tt:AddLine(string.format("A win is worth %d XP.", m.xp), 0.4, 1, 0.4)
        tt:AddLine("Leaving a game you've played counts as a loss.", 0.8, 0.8, 0.8, true)
      end)
    end
    chBtns[key] = b
  end
  local chInfo = {}
  for i = 1, 3 do
    local fs = U.Text(chooser, "GameFontHighlight", "", "CENTER"); fs:SetPoint("TOP", 0, -260 - (i - 1) * 24); fs:SetWidth(420)
    bigFont(fs, 17)
    if fs.SetWordWrap then fs:SetWordWrap(false) end
    chInfo[i] = fs
  end
  local chClose = U.Button(chooser, "Close", 160, 38, function() chooser:Hide() end); chClose:SetPoint("BOTTOM", 0, 14)
  bigButton(chClose, 20)
  chooser:Hide()
  V.chooser, V.chBtns, V.chInfo = chooser, chBtns, chInfo

  ---------------------------------------------------------------- state
  function V:Lay() return LAYOUTS[self.mode] end

  function V:Load()
    self.key = TCF:SolMode()
    local st = TCF:SolState(self.key)
    if not st then st = TCF:SolSetMode(self.key) end
    self.st = st
    self.sel, self.hint, self.drag, self.press, self.finishing, self.queue = nil, nil, nil, nil, nil, nil
    return st
  end

  function V:Rec() local _, g = TCF:SolState(self.key); return g end

  ---------------------------------------------------------------- placing the cards
  local function setPos(c, x, y)
    c.x, c.y = x, y
    c:ClearAllPoints(); c:SetPoint("TOPLEFT", layer, "TOPLEFT", x + (CARD_W - (c.w or CARD_W)) / 2, -y)
  end
  -- card c goes to x, y (face up or down) at frame level lv; dur > 0 slides it there (and flips it if it turns
  -- over); delay holds the slide back (the deal)
  local function place(c, x, y, up, lv, dur, delay)
    if not c:IsShown() then c:Show(); if not delay then setPos(c, x, y) end end
    if c.lv ~= lv then c.lv = lv; level(c, cardFrame, lv) end
    if up ~= c.up then
      if dur and dur > 0 and up and c.up == false then
        if not c.flip then V.anims = V.anims + 1 end
        c.flip = { t = -(delay or 0), dur = max(0.16, dur) }
      else
        c:Face(up)
      end
    end
    local moving = dur and dur > 0 and (abs((c.x or x) - x) > 0.5 or abs((c.y or y) - y) > 0.5 or delay)
    if moving then
      if not c.anim then V.anims = V.anims + 1 end
      c.anim = { fx = c.x or x, fy = c.y or y, tx = x, ty = y, t = -(delay or 0), dur = dur }
    elseif c.anim then
      c.anim.tx, c.anim.ty = x, y
    else
      setPos(c, x, y)
    end
    c.tx, c.ty = x, y
  end
  V.Place = place

  -- where every card of the board goes, and the rectangles the hit tests use
  function V:Render(dur, dealing)
    local st, lay = self.st, self:Lay()
    if not st then return end
    local s = TCF:SolData()
    local backArt = TCF.SolBackArt(s.back)
    local front = s.front
    local shown = {}
    local rects = {}
    self.rects = rects
    local function card(code, x, y, up, lv, delay, suitLeft)
      local c = self.cards[code]
      if c.backPath ~= backArt then c:SetBack(backArt) end
      if c.front ~= front then c:SetFront(front) end
      if (c.suitLeft or false) ~= (suitLeft or false) then c:SuitLeft(suitLeft) end
      shown[code] = true
      place(c, x, y, up, lv, dur, delay)
    end
    for p, sl in pairs(slots) do
      local x, y = pileXY(lay, p)
      at(sl.t, layer, x, y)
      if sl.icon then sl.icon:ClearAllPoints(); sl.icon:SetPoint("CENTER", layer, "TOPLEFT", x + CARD_W / 2, -(y + CARD_H / 2)) end
    end
    -- the stock: its top card (and the one under it, which shows while the top one leaves)
    local sx, sy = pileXY(lay, STOCK)
    local n = #st.stock
    for i = max(1, n - 1), n do card(st.stock[i], sx, sy, false, 2 + i) end
    rects[#rects + 1] = { p = STOCK, x = sx, y = sy, w = CARD_W, h = CARD_H, n = 0 }
    recycle:SetShown(n == 0 and #st.waste > 0)
    recycle:ClearAllPoints(); recycle:SetPoint("CENTER", layer, "TOPLEFT", sx + CARD_W / 2, -(sy + CARD_H / 2))
    stockCount:SetShown(n > 0)
    stockCount:SetText(n > 0 and tostring(n) or "")
    stockCount:ClearAllPoints(); stockCount:SetPoint("BOTTOM", layer, "TOPLEFT", sx + CARD_W / 2, -(sy + CARD_H - 5))
    stockBadge:SetShown(n > 0)
    stockBadge:ClearAllPoints(); stockBadge:SetPoint("BOTTOM", layer, "TOPLEFT", sx + CARD_W / 2, -(sy + CARD_H - 3))
    -- the waste: the top card (Draw 3: the top three fanned out)
    local wx, wy = pileXY(lay, WASTE)
    local nw = #st.waste
    local fanN = st.draw == 3 and min(3, nw) or min(1, nw)
    for i = max(1, nw - fanN), nw do
      local k = i - (nw - fanN)   -- 0 for the card under the fan, then 1..fanN
      local x = wx + max(0, k - 1) * lay.fan
      card(st.waste[i], x, wy, true, 60 + (i % 40), nil, i < nw and k >= 1)   -- (a covered card of the fan: its suit under the rank)
      if i == nw then rects[#rects + 1] = { p = WASTE, x = x, y = wy, w = CARD_W, h = CARD_H, n = 1, top = true } end
    end
    if nw == 0 then rects[#rects + 1] = { p = WASTE, x = wx, y = wy, w = CARD_W, h = CARD_H, n = 0, base = true } end
    -- the foundations: the top card and the one under it
    for s2 = 1, 4 do
      local x, y = pileXY(lay, 10 + s2)
      local f = st.f[s2]
      for r = max(1, f - 1), f do card((s2 - 1) * 13 + r, x, y, true, 2 + r) end
      rects[#rects + 1] = { p = 10 + s2, x = x, y = y, w = CARD_W, h = CARD_H, n = f > 0 and 1 or 0, top = f > 0, base = f == 0 }
    end
    -- the columns
    local di = 0
    for i = 1, 7 do
      local t = st.tab[i]
      local x, y = pileXY(lay, i)
      local nd, nu = #t.down, #t.up
      local ds, us = colSteps(lay, nd, nu)
      local lv = 2
      rects[#rects + 1] = { p = i, x = x, y = y, w = CARD_W, h = CARD_H, n = 0, base = nd + nu == 0 }
      for k = 1, nd do
        di = di + 1
        card(t.down[k], x, y, false, lv, dealing and (di * DEAL_TIME / 30) or nil)
        rects[#rects + 1] = { p = i, x = x, y = y, w = CARD_W, h = ds, n = 0 }
        y = y + ds; lv = lv + 1
      end
      for k = 1, nu do
        di = di + 1
        card(t.up[k], x, y, true, lv, dealing and (di * DEAL_TIME / 30) or nil)
        rects[#rects + 1] = { p = i, x = x, y = y, w = CARD_W, h = k == nu and CARD_H or us, n = nu - k + 1, top = k == nu }
        y = y + us; lv = lv + 1
      end
      self.colEnd = self.colEnd or {}
      self.colEnd[i] = y - (nu > 0 and us or (nd > 0 and ds or 0)) + CARD_H
    end
    -- everything else is out of sight
    for code = 1, 52 do
      local c = self.cards[code]
      if not shown[code] and c:IsShown() then
        c:Hide()
        if c.anim then c.anim = nil; self.anims = max(0, self.anims - 1) end
        if c.flip then c.flip = nil; c.w = nil; c:SetWidth(CARD_W); self.anims = max(0, self.anims - 1) end
      end
    end
    self:Rings()
    self:Showpiece()
    if self.anims > 0 then self:Wake() end
    self:Wake()
  end

  -- the dealt cards start at the stock and fly to their places, face down, turning over when they land
  function V:Deal()
    local lay = self:Lay()
    local sx, sy = pileXY(lay, STOCK)
    for code = 1, 52 do local c = self.cards[code]; c:Hide(); c.anim, c.flip, c.w = nil, nil, nil; c:SetWidth(CARD_W) end
    self.anims = 0
    for i = 1, 7 do
      local t = self.st.tab[i]
      for _, list in ipairs({ t.down, t.up }) do
        for _, code in ipairs(list) do local c = self.cards[code]; c:Show(); c:Face(false); setPos(c, sx, sy) end
      end
    end
    self.dealing = true
    self:Render(0.2, true)
    TCF:PlaySound("click")
  end

  -- every slide and flip ends now (a click during the deal or a slide)
  function V:SkipAnims()
    for code = 1, 52 do
      local c = self.cards[code]
      if c.anim then setPos(c, c.anim.tx, c.anim.ty); c.anim = nil end
      if c.flip then c.flip = nil; c.w = nil; c:SetWidth(CARD_W); c:Face(true); setPos(c, c.tx or c.x, c.ty or c.y) end
    end
    self.anims = 0
    if self.dealing then self.dealing = false; TCF:SolStarted(self.key) end
  end

  ---------------------------------------------------------------- rings
  -- the box of pile p's cards from its n-th card from the top (the run being moved)
  function V:RunBox(p, n)
    local first, last
    for _, rc in ipairs(self.rects or {}) do
      if rc.p == p and (rc.n or 0) >= 1 and rc.n <= n then
        if rc.n == n then first = rc end
        if rc.top then last = rc end
      end
    end
    if not first then return nil end
    last = last or first
    return first.x, first.y, CARD_W, (last.y + CARD_H) - first.y
  end
  -- the box of the spot cards would land on (pile p's top card, or the empty pile)
  function V:PileBox(p)
    local best
    for _, rc in ipairs(self.rects or {}) do if rc.p == p and (rc.top or rc.base) then best = rc end end
    if not best then return nil end
    return best.x, best.y, CARD_W, CARD_H
  end

  function V:Rings()
    local lay = self:Lay()
    local used = 0
    local function put(x, y, w, h, col)
      used = used + 1
      local r = ring(used)
      r:ClearAllPoints(); r:SetPoint("TOPLEFT", layer, "TOPLEFT", x - 5, -(y - 5)); r:SetSize(w + 10, h + 10)
      r:SetVertexColor(col[1], col[2], col[3]); r:Show()
    end
    local sel = self.drag or self.sel
    if self.sel and not self.drag then
      local x, y, w, h = self:RunBox(self.sel.p, self.sel.n)
      if x then put(x, y - 3, w, h, GOLD_RING) end
    end
    -- (1.9.3) where the picked cards can go shows only in Easy; Classic, Hard and the Daily Deal leave it to you
    if sel and self.key == "easy" then
      for _, p in ipairs(self:Targets(sel.p, sel.n)) do
        local x, y, w, h = self:PileBox(p)
        if x then put(x, y, w, h, GREEN_RING) end
      end
    end
    local h = self.hint
    if h then
      if h.stock then local x, y = pileXY(lay, STOCK); put(x, y, CARD_W, CARD_H, CYAN_RING)
      else
        local x, y, w, hh = self:RunBox(h.from, h.n)
        if x then put(x, y, w, hh, CYAN_RING) end
        local x2, y2, w2, h2 = self:PileBox(h.to)
        if x2 then put(x2, y2, w2, h2, CYAN_RING) end
      end
    end
    for i = used + 1, #ringPool do ringPool[i]:Hide() end
    self.ringsShown = used
    -- the picked cards rise a little
    for code = 1, 52 do
      local c = self.cards[code]
      if c.lift then c.lift = nil; if not c.anim and c.tx then setPos(c, c.tx, c.ty) end end
    end
    if self.sel and not self.drag then
      local list = self:PileCards(self.sel.p)
      for k = #list - self.sel.n + 1, #list do
        local c = self.cards[list[k]]
        if c and not c.anim and c.tx then c.lift = true; setPos(c, c.tx, c.ty - 3) end
      end
    end
  end

  -- every pile the cards from p (n of them) can go to now
  function V:Targets(p, n)
    local out = {}
    local st = self.st
    if not st or not p or not n or n < 1 then return out end
    for to = 1, 14 do
      if (to <= 7 or to >= 11) and to ~= p and S.Check(st, S.Code(p, to, n)) then out[#out + 1] = to end
    end
    return out
  end

  ---------------------------------------------------------------- hit tests
  -- the pile and card under x, y (layer units): pile, n (how many cards from that one to the top; 0 = nothing to
  -- take: a face-down card, an empty pile, the stock). nil on the felt.
  function V:HitTest(x, y)
    local rects = self.rects or {}
    for i = #rects, 1, -1 do
      local r = rects[i]
      if x >= r.x and x <= r.x + r.w and y >= r.y and y <= r.y + r.h then return r.p, r.n end
    end
    return nil
  end

  -- the best place for dragged cards whose first card is at x, y: the legal pile they overlap the most
  function V:DropTarget(x, y, p, n)
    local best, bestA
    for _, to in ipairs(self:Targets(p, n)) do
      local bx, by = self:PileBox(to)
      if bx then
        local ox = min(x + CARD_W, bx + CARD_W) - max(x, bx)
        local oy = min(y + CARD_H, by + CARD_H) - max(y, by)
        if ox > 0 and oy > 0 and (not bestA or ox * oy > bestA) then best, bestA = to, ox * oy end
      end
    end
    return best
  end

  local function cursor()
    local cx, cy = GetCursorPosition()
    local es = layer.GetEffectiveScale and layer:GetEffectiveScale() or 1
    local l, t = layer:GetLeft(), layer:GetTop()
    if type(cx) ~= "number" or type(l) ~= "number" or type(t) ~= "number" or type(es) ~= "number" or es <= 0 then return nil end
    return cx / es - l, t - cy / es
  end
  V.Cursor = cursor

  ---------------------------------------------------------------- input
  function V:Input() self.lastInput = now() end
  function V:Busy() return (self.finishing or self.bouncing or self.queue) and true or false end
  -- (1.9.2) a card over the whole window (Welcome back, What's new, the title picker): the table can't be played
  -- under it, so its clock waits as it does behind the Collection
  function V:Covered()
    local w = self.win
    local f1, f2, f3 = TCF.welcomeBack, TCF.newsPopup, w and w.titlePicker
    return (f1 and f1:IsShown() or f2 and f2:IsShown() or f3 and f3:IsShown()) and true or false
  end

  -- a press on the table (left: pick up or drag; right: send home)
  function V:Press(x, y, button)
    self:Input()
    if self.paused then self:Resume(); return end
    if self.dealing or self.anims > 0 then self:SkipAnims() end
    if self.bouncing then self:StopBounce(); return end
    if self:Busy() or not self.st then return end
    local g = self:Rec()
    if not g or g.won then return end
    local p, n = self:HitTest(x, y)
    if button == "RightButton" then self:RightClick(p, n); return end
    self.press = { p = p, n = n, x = x, y = y }
    self:Wake()
  end

  function V:Move(x, y)
    local pr = self.press
    if not pr then return end
    if not self.drag then
      if not pr.p or not pr.n or pr.n < 1 or (abs(x - pr.x) < DRAG_PX and abs(y - pr.y) < DRAG_PX) then return end
      -- start dragging the cards from the pressed one to the top
      local list = self:PileCards(pr.p)
      local cards = {}
      for k = #list - pr.n + 1, #list do cards[#cards + 1] = self.cards[list[k]] end
      local first = cards[1]
      if not first then return end
      local fx0, fy0 = first.tx or first.x, first.ty or first.y
      self.drag = { p = pr.p, n = pr.n, cards = cards, ox = pr.x - fx0, oy = pr.y - fy0, sx = fx0, sy = fy0 }
      self.sel = nil
      for i, c in ipairs(cards) do level(c, cardFrame, 120 + i); c.lv = nil end
      self:Rings()
    end
    local d = self.drag
    local bx, by = x - d.ox, y - d.oy
    for _, c in ipairs(d.cards) do setPos(c, bx, by + ((c.ty or c.y) - d.sy)) end
    d.x, d.y = bx, by
  end

  function V:Release(x, y)
    local pr = self.press
    self.press = nil
    if self.drag then
      local d = self.drag
      self.drag = nil
      local to = self:DropTarget(d.x or d.sx, d.y or d.sy, d.p, d.n)
      if to and self:DoMove(S.Code(d.p, to, d.n)) then return end
      -- nowhere it can go: back where they came from
      for _, c in ipairs(d.cards) do c.lv = nil; c.x, c.y = c.x, c.y end
      self:Render(MISS_BACK)
      return
    end
    if pr then self:Click(pr.p, pr.n) end
  end

  -- the cards that can be taken from a pile, bottom to top (the waste and foundations: only the top one)
  function V:PileCards(p)
    local st = self.st
    if p == WASTE then return #st.waste > 0 and { st.waste[#st.waste] } or {} end
    if p and p >= 11 and p <= 14 then return st.f[p - 10] > 0 and { (p - 11) * 13 + st.f[p - 10] } or {} end
    if p and p >= 1 and p <= 7 then return st.tab[p].up end
    return {}
  end

  function V:Click(p, n)
    local st = self.st
    self.hint = nil
    if p == STOCK then
      self.sel = nil
      if #st.stock > 0 then self:DoMove(S.DRAW) elseif #st.waste > 0 then self:DoMove(S.REDEAL) else self:Rings() end
      return
    end
    local t = now()
    local sel = self.sel
    if sel then
      if p == sel.p and n == sel.n then
        -- the same card again: soon after, a double click sends it home (or to its best column); else put it down
        self.sel = nil
        if t - (self.selT or 0) <= DOUBLE_CLICK then
          local c = S.SendTo(st, p, n)
          if c and self:DoMove(c) then return end
        end
        self:Rings(); return
      end
      if p then
        local c = S.Code(sel.p, p, sel.n)
        if S.Check(st, c) then self.sel = nil; self:DoMove(c); return end
      end
      self.sel = nil
      if not p or not n or n < 1 then self:Rings(); return end
    end
    if p and n and n >= 1 then
      self.sel = { p = p, n = n }; self.selT = t
      TCF:PlaySound("click")
    end
    self:Rings()
  end

  function V:RightClick(p, n)
    local st = self.st
    self.sel, self.hint = nil, nil
    if p and n and n >= 1 then
      local c = S.SendTo(st, p, n)
      if c and self:DoMove(c) then return end
      self:Rings(); return
    end
    if not p then
      -- the felt: every card that can safely go home, one after another
      local list = S.SafeMoves(st)
      if #list > 0 then self.queue = list; self.queueT = FINISH_STEP; self:Wake() end
    end
    self:Rings()
  end

  -- a move; true when it was made
  function V:DoMove(c, fin)
    local ok, res = TCF:SolMove(self.key, c, fin)
    if not ok then
      if self.st and #self.st.mv >= S.MAX_MOVES then self:SetMessage("This game can't take any more moves. Try a new game.") end
      return false
    end
    self.sel, self.hint = nil, nil
    if not fin then TCF:PlaySound("click") end
    self:Input()
    if not fin then self:SetMessage(nil) end
    self:Render(fin and FINISH_STEP or SLIDE)
    self:RefreshInfo()
    if res then self:Won(res) end
    return true
  end

  ---------------------------------------------------------------- buttons
  function V:Action(a)
    self:Input()
    if self.paused then self:Resume() end
    if a == "new" then
      if self:FinishFirst() then return end
      if self.mode == "compact" then self:ShowChooser(); return end
      self:NewGame(self.key)
    elseif a == "undo" then
      if self:Busy() then return end
      local ok, st = TCF:SolUndo(self.key)
      if ok then self.st = st; self.sel, self.hint = nil, nil; self:Render(SLIDE); self:RefreshInfo(); TCF:PlaySound("click") end
    elseif a == "hint" then
      if self:Busy() then return end
      local h = TCF:SolHint(self.key)
      self.sel = nil
      if h == "stock" then
        self.hint = { stock = true, t = 0 }
        self:SetMessage("Try the stock.")
      elseif h then
        local from, to, n = S.Parse(h)
        self.hint = { from = from, to = to, n = n, t = 0 }
        self:SetMessage(nil)
      else
        self.hint = nil
        self:SetMessage("No moves that help. Try Undo or a new game.")
      end
      self:Rings(); self:RefreshInfo(); self:Wake()
    elseif a == "finish" then
      if self:Busy() then return end
      local plan = TCF:SolFinishPlan(self.key)
      if not plan then return end
      TCF:SolFinishUsed(self.key)
      self.sel, self.hint = nil, nil
      self.finishing = { plan = plan, i = 1, t = FINISH_STEP }
      self:RefreshInfo()
      self:Wake()
    end
  end

  function V:NewGame(key)
    if self:FinishFirst() then return end
    self:StopBounce()
    TCF:SolNewGame(key)
    self:Load()
    self:Deal()
    self:RefreshAll()
  end

  function V:SetMode(key)
    if key == self.key then return end
    if self:FinishFirst() then return end
    self:StopBounce()
    TCF:SolSetMode(key)
    self:Load()
    local g = self:Rec()
    if g and #g.mv == 0 and not g.started then self:Deal() else self:SkipAnims(); self:Render(0) end
    self:RefreshAll()
    TCF:PlaySound("click")
  end

  function V:PlayDaily()
    self:Input()
    if self.paused then self:Resume() end
    if self:FinishFirst() then return end
    self:StopBounce()
    local info = TCF:SolDailyInfo()
    if not info.seed then return end
    TCF:SolPlayDaily()
    self:Load()
    local g = self:Rec()
    if g and #g.mv == 0 and not g.started then self:Deal() else self:SkipAnims(); self:Render(0) end
    self:RefreshAll()
    TCF:PlaySound("click")
  end

  -- (compact) New game's chooser, with the Daily Deal box's lines
  function V:ShowChooser()
    local info = TCF:SolDailyInfo()
    for k, b in pairs(self.chBtns) do
      if k == "daily" then
        b:SetText(self.key == "daily" and "Restart the Daily Deal" or info.played and "Back to the Daily Deal" or "Daily Deal")
        b:SetEnabled(info.seed and true or false)
      else
        b:SetText(k == self.key and ("New " .. S.MODES[k].name .. " game") or S.MODES[k].name)
      end
    end
    local l = self.chInfo
    if info.seed then
      local tier = S.TIERS[info.tier]
      l[1]:SetText(string.format("|cffffd100Daily Deal:|r %s, %s, Draw %d", info.weekday, tier.name, tier.draw))
      local pay = info.won and "|cff9be09bWon today|r" or info.paid and "|cff9be09bPaid today|r" or string.format("|cff40ff40Win it for %d TapCoins|r", S.DAILY_COINS)
      l[2]:SetText(string.format("%s   Streak %s %s", pay, TCF.Commas(info.streak), info.streak == 1 and "day" or "days"))
      local best = TCF.SolRealmBest and TCF:SolRealmBest(info.D)
      local left = "New deal in " .. TCF.SolUntil(info.left)
      l[3]:SetText(best and string.format("Realm best %s by %s   %s", TCF.SolClock(best.s), best.short or best.n, left) or left)
    else
      for i = 1, 3 do l[i]:SetText("") end
    end
    self.chooser:Show()
  end

  function V:SetMessage(text)
    self.msgText = text
    self.msgT = text and 6 or nil
    self.msg:SetText(text or "")
    if self.mode == "compact" then self:RefreshClock() end
  end

  ---------------------------------------------------------------- pause
  function V:Pause()
    if self.paused then return end
    self.paused = true
    local hadDrag = self.drag
    self.press, self.drag, self.sel = nil, nil, nil
    if hadDrag and self.st then self:Render(0) end   -- (cards being dragged go back)
    self.coverSub:SetText(TCF:SolBoardClock(self.key) and "On your first try of the Daily Deal the clock keeps going." or "The clock waits for you.")
    self.cover:Show()
  end
  function V:Resume()
    self.paused = false
    self.cover:Hide()
    self:Input()
    self:Wake()
  end

  ---------------------------------------------------------------- winning
  function V:Won(res)
    self.sel, self.hint, self.finishing, self.queue = nil, nil, nil, nil
    local parts = {}
    if res.xp and res.xp > 0 then parts[#parts + 1] = "+" .. res.xp .. " XP" end
    if res.coins and res.coins > 0 then parts[#parts + 1] = "+" .. res.coins .. " TapCoins" end
    local nextR = TCF:SolNextReward()
    if res.gained and res.gained > 0 then parts[#parts + 1] = "Solitaire level " .. res.level
    elseif nextR then parts[#parts + 1] = "Next: " .. nextR end
    local title = res.daily and (res.first and "Daily Deal won" or "Daily Deal won again") or "You win"
    self.banner.text:SetText(title); self.banner.text:SetTextColor(1, 0.85, 0.2)
    local line = TCF.SolClock(res.secs) .. "   " .. TCF.Commas(res.moves) .. " moves"
    self.banner.sub:SetText(line .. (#parts > 0 and ("\n" .. table.concat(parts, "   ")) or ""))
    self.banner.t = 0; self.banner:SetAlpha(1); self.banner:Show()
    if self.burst and res.coins and res.coins > 0 then
      self.burst:Emit(self.mode == "compact" and CW / 2 or 312, (self.mode == "compact" and COMPACT_H or FULL_H) - 220, 22, 1.1, true)
    end
    TCF:PlaySound(res.daily and res.first and "rare" or "loot")
    self:StartBounce()
    self:RefreshAll()
  end

  -- the classic finish: the cards jump off the foundations one by one and bounce away, leaving a trail
  -- (at most 40 trail pictures, reused; at most 4 seconds; a click ends it)
  function V:StartBounce()
    self.bouncing = { t = 0, order = {}, trail = 0 }
    for r = 13, 1, -1 do for s2 = 1, 4 do self.bouncing.order[#self.bouncing.order + 1] = (s2 - 1) * 13 + r end end
    self:Wake()
  end
  function V:StopBounce()
    if not self.bouncing then return end
    self.bouncing = nil
    for _, t in ipairs(trails) do t:Hide() end
    if self.st then self:Render(0) end
  end
  local function trailTex(i)
    local t = trails[i]
    if not t then
      t = fx:CreateTexture(nil, "ARTWORK"); t:SetTexture(CART .. "card_face"); t:SetTexCoord(0, 1, 0, 180 / 256)
      trails[i] = t
    end
    return t
  end
  local function stepBounce(e)
    local b = V.bouncing
    local lay = V:Lay()
    local sc = lay.scale
    b.t = b.t + e
    if b.t > 4 then V:StopBounce(); return end
    local l = b.live
    if not l and #b.order > 0 then
      local code = table.remove(b.order, 1)
      local c = V.cards[code]
      local s2 = floor((code - 1) / 13) + 1
      local x, y = pileXY(lay, 10 + s2)
      l = { c = c, x = x, y = y, vx = (random() < 0.5 and -1 or 1) * (110 + random() * 120), vy = -80 - random() * 140 }
      c:Show(); level(c, cardFrame, 140); c.lv = nil
      b.live = l
    end
    if not l then V:StopBounce(); return end
    l.vy = l.vy + 1100 * e
    l.x, l.y = l.x + l.vx * e, l.y + l.vy * e
    local floorY = lay.h - CARD_H - 4
    if l.y > floorY then l.y = floorY; l.vy = -l.vy * 0.74 end
    setPos(l.c, l.x, l.y)
    b.trail = b.trail + 1
    if b.trail % 2 == 0 then
      local i = (floor(b.trail / 2) % 40) + 1
      local t = trailTex(i)
      t:ClearAllPoints(); t:SetPoint("TOPLEFT", box, "TOPLEFT", l.x * sc, -l.y * sc); t:SetSize(CARD_W * sc, CARD_H * sc)
      t:SetAlpha(0.6); t:Show()
    end
    if l.x < -CARD_W or l.x > (V.mode == "full" and 620 or lay.w) then l.c:Hide(); b.live = nil end
  end

  ---------------------------------------------------------------- the one OnUpdate
  local lastSec = -1
  local function onUpdate(_, e)
    e = min(e or 0, 0.25)
    local busy = false
    -- slides and flips
    if V.anims > 0 then
      busy = true
      local left = 0
      for code = 1, 52 do
        local c = V.cards[code]
        local a = c.anim
        if a then
          a.t = a.t + e
          if a.t >= 0 then
            local p = min(1, a.t / a.dur)
            local q = easeOut(p)
            setPos(c, a.fx + (a.tx - a.fx) * q, a.fy + (a.ty - a.fy) * q)
            if p >= 1 then c.anim = nil else left = left + 1 end
          else left = left + 1 end
        end
        local f = c.flip
        if f then
          f.t = f.t + e
          if f.t >= 0 and not c.anim then
            local p = min(1, f.t / f.dur)
            c.w = max(1, CARD_W * abs(cos(p * pi)))
            c:SetWidth(c.w)
            if p >= 0.5 and not c.up then c:Face(true) end
            setPos(c, c.x, c.y)
            if p >= 1 then c.flip = nil; c.w = nil; c:SetWidth(CARD_W); setPos(c, c.x, c.y) else left = left + 1 end
          else left = left + 1 end
        end
      end
      V.anims = left
      if left == 0 and V.dealing then V.dealing = false; TCF:SolStarted(V.key); V:RefreshInfo() end
    end
    -- Finish: a card home every 0.08 seconds
    local fin = V.finishing
    if fin then
      busy = true
      fin.t = fin.t + e
      if fin.t >= FINISH_STEP then
        fin.t = 0
        local c = fin.plan[fin.i]
        fin.i = fin.i + 1
        if not c or not V:DoMove(c, true) then V.finishing = nil; V:RefreshInfo() end
      end
    end
    -- a right click on the felt: the safe cards go home one by one
    if V.queue then
      busy = true
      V.queueT = V.queueT + e
      if V.queueT >= FINISH_STEP then
        V.queueT = 0
        local c = table.remove(V.queue, 1)
        if not c or not V:DoMove(c) then V.queue = nil end
        if V.queue and #V.queue == 0 then V.queue = nil end
      end
    end
    if V.bouncing then busy = true; stepBounce(e) end
    local bn = V.banner
    if bn:IsShown() and bn.t then
      busy = true
      bn.t = bn.t + e
      local t = bn.t
      local s = t < 0.25 and (0.3 + 0.95 * t / 0.25) or t < 0.4 and (1.25 - (t - 0.25) / 0.15 * 0.25) or (1 + 0.04 * sin(t * 6))
      if bn.SetScale then bn:SetScale(max(0.05, s) * (bn.base or 1)) end
      if t > 3.6 then bn:SetAlpha(max(0, 1 - (t - 3.6) / 0.5)) end
      if t > 4.1 then bn:Hide(); bn.t = nil end
    end
    if V.burst then V.burst:Update(e) end
    -- a hint fades after a while, a message too
    if V.hint then
      busy = true
      V.hint.t = (V.hint.t or 0) + e
      if V.hint.t > 3 then V.hint = nil; V:Rings() end
    end
    if V.msgT then busy = true; V.msgT = V.msgT - e; if V.msgT <= 0 then V:SetMessage(nil) end end
    -- a drag follows the cursor
    if V.press then
      busy = true
      local x, y = cursor()
      if x then V:Move(x, y) end
    end
    -- a showpiece back moves
    if V.fxKind then
      busy = true
      V.fxT = (V.fxT or 0) + e
      local t = V.fxT
      for _, r in ipairs(V.fxRegions) do
        if r:IsShown() then
          if V.fxKind == "drift" then local o = (t * 0.04) % 1; r:SetTexCoord(o, o + 1, 0, 180 / 256)
          elseif V.fxKind == "shine" then local o = 1.2 - ((t * 0.35) % 2.6); r:SetTexCoord(o, o + 1, 0, 180 / 256)
          else r:SetAlpha(0.3 + 0.3 * sin(t * 2.2)) end
        end
      end
    end
    -- the clock: only while the game is on, the table shows and it isn't paused (the Collection pauses it too, and
    -- a card over the window: its time doesn't count as idle either). The first try of the Daily Deal keeps time
    -- by the realm's clock whatever happens (Solitaire.lua catchUp)
    local g = V.key and V:Rec()
    if g and not g.won and g.started then
      local covered = V:Covered()
      if covered then busy = true; V:Input() end   -- (awake, so the clock goes on as the card closes)
      local stopped = V.paused or V.collOpen or covered
      if not stopped then
        busy = true
        TCF:SolTick(V.key, e)
        if now() - (V.lastInput or now()) > S.IDLE then V:Pause() end
      elseif TCF:SolBoardClock(V.key) then
        busy = true
        TCF:SolClockNow(V.key)
      end
      local sec = floor(g.t)
      if sec ~= lastSec then lastSec = sec; V:RefreshClock() end
    end
    if not busy then box:SetScript("OnUpdate", nil); V.awake = false end
  end
  function V:Wake()
    if not self.awake then self.awake = true; box:SetScript("OnUpdate", onUpdate) end
  end
  V.OnUpdate = onUpdate

  ---------------------------------------------------------------- the showpiece backs
  function V:Showpiece()
    local s = TCF:SolData()
    local b = TCF.SOL_BACK_BY_KEY[s.back]
    local kind = b and b.anim and b.anim.kind
    self.fxKind = kind
    local st, lay = self.st, self:Lay()
    local fxPath = kind and (TCF.SOL_BACK_PATH .. b.key .. "_fx")
    local onStock = kind and st and #st.stock > 0
    stockFx:SetShown(onStock and true or false)
    if onStock then
      local x, y = pileXY(lay, STOCK)
      stockFx:SetTexture(fxPath); stockFx:SetTexCoord(0, 1, 0, 180 / 256); stockFx:SetAlpha(0.6)
      at(stockFx, layer, x, y)
    end
    backFx:SetShown(kind and true or false)
    if kind then backFx:SetTexture(fxPath); backFx:SetTexCoord(0, 1, 0, 180 / 256); backFx:SetAlpha(0.6); self:Wake() end
  end
  V.fxRegions = { stockFx, backFx }

  ---------------------------------------------------------------- text
  function V:RefreshClock()
    local g = self:Rec()
    local secs = g and floor(TCF:SolClockNow(self.key)) or 0
    local moves = g and floor(#g.mv / 3) or 0
    self.tValue:SetText(TCF.SolClock(secs))
    self.mValue:SetText(TCF.Commas(moves))
    if self.mode == "compact" then
      local s = TCF:SolData()
      local info = TCF:SolDailyInfo()
      local dtext = info.seed and (info.won and "Daily Deal: won" or ("Daily Deal: " .. S.TIERS[info.tier].name)) or ""
      local name = self.key == "daily" and "Daily Deal" or S.MODES[self.key].name
      self.status:SetText(self.msgText or string.format("%s   %s   %s moves   Level %d   %s", name, TCF.SolClock(secs), TCF.Commas(moves), s.level, dtext))
    end
  end

  function V:RefreshInfo()
    local s = TCF:SolData()
    local key = self.key or TCF:SolMode()
    local g = self:Rec()
    local st = self.st
    if key == "daily" then
      local D = g and g.D or S.Day()
      local tier = S.TIERS[S.DailyTier(D)]
      self.modeName:SetText("Daily Deal")
      self.modeDesc:SetText(string.format("%s: %s, Draw %d", S.WEEKDAYS[S.Weekday(D) + 1], tier.name, tier.draw))
    else
      self.modeName:SetText(S.MODES[key].name)
      self.modeDesc:SetText(S.MODES[key].desc)
    end
    for k, b in pairs(self.modeBtns) do if k == key then b:LockHighlight() else b:UnlockHighlight() end end
    local won = g and g.won
    local busy = self:Busy()
    local canUndo = g and not won and #g.mv >= 3 and g.fin == 0 and not busy
    local canFinish = st and not won and not busy and not S.AnyDown(st) and S.FinishPlan(st) ~= nil
    for _, set in ipairs({ self.actions, self.cbtns }) do
      set.undo:SetEnabled(canUndo and true or false)
      set.finish:SetEnabled(canFinish and true or false)
      set.hint:SetEnabled((st and not won and not busy) and true or false)
    end
    self.canFinish = canFinish and true or false
    self.actions.new:SetText(key == "daily" and "Restart" or "New game")
    self:RefreshClock()
    -- the Daily Deal box
    local info = TCF:SolDailyInfo()
    local db = self.dailyBox
    if info.seed then
      local tier = S.TIERS[info.tier]
      db.day:SetText(string.format("%s: %s, Draw %d", info.weekday, tier.name, tier.draw))
      local best = TCF.SolRealmBest and TCF:SolRealmBest(info.D)
      db.line2:SetText(best and string.format("Realm best %s by %s", TCF.SolClock(best.s), best.short or best.n) or "")
      if info.won then db.line3:SetText("|cff9be09bWon today|r")
      elseif info.paid then db.line3:SetText("|cff9be09bPaid today|r")
      else db.line3:SetText(string.format("|cff40ff40Win it for %d TapCoins|r", S.DAILY_COINS)) end
      -- (here and won: Play again restarts it, for practice)
      local here = info.played and key == "daily"
      db.play:SetText(here and (info.won and "Play again" or "Playing") or info.played and "Go back" or "Play")
      db.play:SetEnabled(not here or info.won)
      db.streak:SetText(string.format("Streak %s %s", TCF.Commas(info.streak), info.streak == 1 and "day" or "days"))
      db.left:SetText("New deal in " .. TCF.SolUntil(info.left))
    else
      db.day:SetText(""); db.line2:SetText(""); db.line3:SetText(""); db.play:Disable(); db.streak:SetText(""); db.left:SetText("")
    end
    local L, into, need = S.LevelFor(s.xp)
    self.lvlTitle:SetText("Solitaire level " .. L)
    self.bar:SetMinMaxValues(0, max(1, need)); self.bar:SetValue(need > 0 and into or 1)
    local nextR = TCF:SolNextReward()
    self.lvlText:SetText(need > 0 and string.format("%s / %s XP%s", TCF.Commas(into), TCF.Commas(need), nextR and ("   Next: " .. nextR) or "") or "The top level. Well played.")
    self.backPic:SetTexture(TCF.SolBackArt(s.back)); self.backPic:SetTexCoord(0, 1, 0, 180 / 256)   -- (a new texture resets its coordinates)
    local n, total = TCF:SolOwnedCount()
    self.collText:SetText(string.format("%d of %d card backs", n, total))
    local f = TCF.SOL_FELT_BY_KEY[s.felt] or TCF.SOL_FELTS[1]
    for _, t in ipairs(self.cloth) do t:SetVertexColor(f.tint[1], f.tint[2], f.tint[3]) end
  end

  function V:RefreshAll()
    self:RefreshInfo()
    if self.collOpen then self:RefreshCollection() end
    if self.onChange then self.onChange() end
  end

  ---------------------------------------------------------------- tooltips
  function V:HowToPlay(tt)
    tt:AddLine("How to play", 1, 0.82, 0)
    for _, l in ipairs({
      "Build the four foundations up from ace to king, one suit each.",
      "In the columns, put a card on the next higher card of the other colour: a red 6 on a black 7. Only a king goes into an empty column.",
      "Click a card to pick it up with the cards on it, then click where it goes. Or drag it there.",
      "Double-click or right-click a card to send it home. Right-click the felt to send every safe card home.",
      "Click the stock to turn cards over. When it runs out, click it again to go through the cards once more.",
      "Finish plays the cards home for you once every card is face up.",
    }) do tt:AddLine(l, 1, 1, 1, true) end
    tt:AddLine(" ")
    tt:AddLine("Easy deals can always be won, and Easy shows where a picked card can go. Classic and Hard can be any deal, and not every deal can be won.", 0.8, 0.8, 0.8, true)
    tt:AddLine("Wins give Solitaire XP. Levels and goals unlock card backs, felts and titles.", 0.4, 1, 0.4, true)
    tt:AddLine("The clock runs only while the table is open, and stops after 90 seconds without a click.", 0.8, 0.8, 0.8, true)
    tt:AddLine("On your first try of the Daily Deal it keeps going from your first move until you win.", 0.8, 0.8, 0.8, true)
  end

  function V:DailyTip(tt)
    local info = TCF:SolDailyInfo()
    tt:AddLine("Daily Deal", 1, 0.82, 0)
    tt:AddLine("One deal a day, the same for everyone, and every one of them can be won.", 1, 1, 1, true)
    tt:AddLine("Monday and Tuesday Easy, Wednesday and Thursday Medium, Friday and Saturday Tricky (Draw 1), Sunday Expert (Draw 3).", 0.85, 0.85, 0.85, true)
    tt:AddLine(string.format("The first win each day pays %d TapCoins and %d XP or more. Win 5 in a week (Monday to Sunday) for %d TapCoins more.",
      S.DAILY_COINS, S.DAILY_XP, S.WEEK_COINS), 0.4, 1, 0.4, true)
    tt:AddLine("Only your first try counts for the realm leaderboard. A Hint adds 15 seconds and an Undo 5.", 0.85, 0.85, 0.85, true)
    tt:AddLine("On your first try the clock keeps going from your first move, even with the window closed.", 0.85, 0.85, 0.85, true)
    if info.seed and info.par then tt:AddLine(string.format("It can be won in about %s moves.", TCF.Commas(info.par)), 0.7, 0.7, 0.7) end
  end

  function V:BoardTip(tt)
    tt:AddLine("Leaderboard", 1, 0.82, 0)
    tt:AddLine("Your realm's Solitaire boards: today's Daily Deal, the fastest wins of Easy, Classic and Hard, the best win streaks and Solitaire levels.", 1, 1, 1, true)
  end
  function V:LevelTip(tt)
    local s = TCF:SolData()
    local L = S.LevelFor(s.xp)
    tt:AddLine("Solitaire level " .. L, 1, 0.82, 0)
    tt:AddLine(string.format("A win: Easy %d XP, Classic %d, Hard %d. The Daily Deal's first win each day: %d to %d.",
      S.MODES.easy.xp, S.MODES.classic.xp, S.MODES.hard.xp, S.DAILY_XP, S.DAILY_XP + S.TIERS.expert.xp), 1, 1, 1, true)
    tt:AddLine(string.format("A game you leave with %d or more cards home: %d XP (up to %d games a day).", S.LOSS_MIN_HOME, S.LOSS_XP, S.LOSS_PER_DAY), 0.85, 0.85, 0.85, true)
    local nextR = TCF:SolNextReward()
    if nextR then tt:AddLine("Next reward: " .. nextR, 0.4, 1, 0.4, true) end
    tt:AddLine(string.format("Level %d is the top.", S.MAX_LEVEL), 0.7, 0.7, 0.7)
  end

  ---------------------------------------------------------------- the Collection
  local coll = U.Panel(box, CW - 16, FULL_H - 16, 0.97); level(coll, box, 320)
  -- (solid: the table and the side board must not show through)
  local collBg = coll:CreateTexture(nil, "BACKGROUND", nil, -1); collBg:SetPoint("TOPLEFT", 4, -4); collBg:SetPoint("BOTTOMRIGHT", -4, 4)
  collBg:SetColorTexture(0.06, 0.05, 0.09, 1)
  coll:SetPoint("TOPLEFT", box, "TOPLEFT", 8, -8)
  coll:EnableMouse(true)
  coll:Hide()
  V.coll = coll
  local cTitle = U.Text(coll, "GameFontNormalLarge", "Collection", "LEFT"); cTitle:SetPoint("TOPLEFT", 14, -13)
  local cClose = U.Button(coll, "Close", 80, 22, function() V:ShowCollection(false) end); cClose:SetPoint("TOPRIGHT", -10, -10)
  local tabs = {}
  for i, tb in ipairs({ { "backs", "Card backs" }, { "table", "Table" }, { "stats", "Stats" }, { "board", "Leaderboard" } }) do
    local b = U.Button(coll, tb[2], 100, 22, function() V.collTab = tb[1]; V:RefreshCollection(); TCF:PlaySound("click") end)
    b:SetPoint("TOPLEFT", 150 + (i - 1) * 104, -10)
    tabs[tb[1]] = b
  end
  V.collTabs, V.collClose, V.collTitle = tabs, cClose, cTitle
  local cHint = U.Text(coll, "GameFontHighlightSmall", "", "LEFT"); cHint:SetPoint("BOTTOMLEFT", 14, 12)
  local cCount = U.Text(coll, "GameFontNormal", "", "RIGHT"); cCount:SetPoint("BOTTOMRIGHT", -14, 11)
  V.collHint, V.collCount = cHint, cCount
  -- the backs grid
  local backsView = CreateFrame("Frame", nil, coll); backsView:SetAllPoints(coll)
  local cells = {}
  for i, b in ipairs(TCF.SOL_BACKS) do
    local cell = CreateFrame("Button", nil, backsView)
    cell.pic = cell:CreateTexture(nil, "ARTWORK"); cell.pic:SetAllPoints(); cell.pic:SetTexture(b.art); cell.pic:SetTexCoord(0, 1, 0, 180 / 256)
    cell.sel = cell:CreateTexture(nil, "OVERLAY"); cell.sel:SetTexture(CART .. "sol_ring"); cell.sel:SetTexCoord(0, 1, 0, 180 / 256)
    cell.sel:SetPoint("TOPLEFT", -5, 5); cell.sel:SetPoint("BOTTOMRIGHT", 5, -5); cell.sel:SetVertexColor(1, 0.82, 0.25)
    cell.lock = cell:CreateTexture(nil, "OVERLAY", nil, 2); cell.lock:SetTexture(CART .. "sol_lock"); cell.lock:SetSize(22, 22); cell.lock:SetPoint("BOTTOMRIGHT", -1, 1)
    cell.entry = b
    cell:SetScript("OnClick", function(sf)
      if TCF:SolChoose("back", sf.entry.key) then TCF:PlaySound("click"); V:RefreshCollection(); V:Render(0); V:RefreshInfo() end
    end)
    U.Tip(cell, function(tt, sf) V:BackTip(tt, sf.entry) end)
    cells[i] = cell
  end
  V.collCells = cells
  local collFx = backsView:CreateTexture(nil, "OVERLAY", nil, 1); collFx:SetBlendMode("ADD"); collFx:Hide()
  V.collFx = collFx
  V.fxRegions[#V.fxRegions + 1] = collFx
  V.backsView = backsView
  -- the table tab: felts, fronts, the blackjack option
  local tableView = CreateFrame("Frame", nil, coll); tableView:SetAllPoints(coll)
  local fTitle = U.Text(tableView, "GameFontNormal", "Table felt", "LEFT"); fTitle:SetPoint("TOPLEFT", 18, -46)
  local felts = {}
  for i, f in ipairs(TCF.SOL_FELTS) do
    local b = CreateFrame("Button", nil, tableView); b:SetSize(90, 56)
    b:SetPoint("TOPLEFT", 22 + (i - 1) * 104, -70)
    b.pic = b:CreateTexture(nil, "ARTWORK"); b.pic:SetAllPoints(); b.pic:SetTexture(CART .. "sol_cloth"); b.pic:SetTexCoord(0.06, 0.34, 0.08, 0.46)
    b.pic:SetVertexColor(f.tint[1], f.tint[2], f.tint[3])
    b.sel = b:CreateTexture(nil, "OVERLAY"); b.sel:SetTexture(CART .. "sol_ring"); b.sel:SetTexCoord(0, 1, 0, 180 / 256)
    b.sel:SetPoint("TOPLEFT", -5, 5); b.sel:SetPoint("BOTTOMRIGHT", 5, -5); b.sel:SetVertexColor(1, 0.82, 0.25)
    b.lock = b:CreateTexture(nil, "OVERLAY", nil, 2); b.lock:SetTexture(CART .. "sol_lock"); b.lock:SetSize(20, 20); b.lock:SetPoint("BOTTOMRIGHT", -2, 2)
    b.name = U.Text(tableView, "GameFontHighlightSmall", f.name); b.name:SetPoint("TOP", b, "BOTTOM", 0, -4); b.name:SetWidth(100)
    b.entry = f
    b:SetScript("OnClick", function(sf) if TCF:SolChoose("felt", sf.entry.key) then TCF:PlaySound("click"); V:RefreshCollection(); V:RefreshInfo() end end)
    U.Tip(b, function(tt, sf) V:FeltTip(tt, sf.entry) end)
    felts[i] = b
  end
  V.feltCells = felts
  local frTitle = U.Text(tableView, "GameFontNormal", "Card fronts", "LEFT"); frTitle:SetPoint("TOPLEFT", 18, -176)
  local fronts = {}
  for i, f in ipairs(TCF.SOL_FRONTS) do
    local b = U.Button(tableView, f.name, 130, 24, function() if TCF:SolChoose("front", f.key) then TCF:PlaySound("click"); V:RefreshCollection(); V:Render(0) end end)
    b:SetPoint("TOPLEFT", 18 + (i - 1) * 138, -198)
    U.Tip(b, function(tt) tt:AddLine(f.name, 1, 0.82, 0); tt:AddLine(f.desc, 1, 1, 1, true) end)
    b.key = f.key
    fronts[i] = b
  end
  V.frontBtns = fronts
  local preview = {}
  for i, code in ipairs({ 13, 18, 33, 51 }) do
    local c = TCF.UI.CasinoCard(tableView, { sol = true })
    c:SetPoint("TOPLEFT", 470 + (i - 1) * 84, -176)
    c:Set(code, true)
    preview[i] = c
  end
  V.frontPreview = preview
  local bj = CreateFrame("CheckButton", nil, tableView, "UICheckButtonTemplate")
  bj:SetSize(26, 26); bj:SetPoint("TOPLEFT", 14, -240)
  local bjText = U.Text(tableView, "GameFontHighlight", "Show my card back on Blackjack", "LEFT"); bjText:SetPoint("LEFT", bj, "RIGHT", 4, 0)
  bj:SetScript("OnClick", function(sf)
    local s = TCF:SolData(); s.bjBack = sf:GetChecked() and true or false
    TCF:PlaySound("click")
  end)
  V.bjCheck = bj
  V.tableView = tableView
  -- the stats tab
  local statsView = CreateFrame("Frame", nil, coll); statsView:SetAllPoints(coll)
  local statCols = {}
  for i = 1, 5 do
    local fs = U.Text(statsView, i == 1 and "GameFontNormal" or "GameFontHighlight", "", i == 1 and "LEFT" or "RIGHT")
    fs:SetPoint("TOPLEFT", 18 + (i == 1 and 0 or 120 + (i - 2) * 112), -46); fs:SetWidth(i == 1 and 130 or 100)
    if fs.SetSpacing then fs:SetSpacing(4) end
    statCols[i] = fs
  end
  local histText = U.Text(statsView, "GameFontHighlightSmall", "", "LEFT"); histText:SetPoint("TOPLEFT", 600, -46); histText:SetWidth(236)
  if histText.SetSpacing then histText:SetSpacing(3) end
  V.statCols, V.histText, V.statsView = statCols, histText, statsView

  ---------------------------------------------------------------- the leaderboard tab (1.9.3)
  -- The realm's Solitaire boards (Leaderboard.lua TCF:LeaderboardSolBoard): a row of board buttons, the board's
  -- heading, the top 10 (your own row highlighted), your place when you are further down, how many players the
  -- board has heard from, and how to join when you don't share. Every row is made here once and filled on refresh.
  -- { key, button, heading, description (one line), value column, second column, more for the button's tooltip }
  local FAST = "Each player's fastest win. A Hint adds 15 seconds and an Undo 5. Ties go to fewer moves."
  local FAST_TIP = "Closing the window doesn't stop the clock. A game dealt before you logged in only counts if you had already made a move in it. Players with the same time and moves share a place."
  local BOARDS = {
    { "daily", "Daily Deal", "Today's Daily Deal", "Each player's first try at today's deal, fastest first. A Hint adds 15 seconds and an Undo 5.", "Time", "Moves",
      "The board starts again each day." },
    { "easy", "Easy", "Fastest win: Easy", FAST, "Time", "Moves", FAST_TIP },
    { "classic", "Classic", "Fastest win: Classic", FAST, "Time", "Moves", FAST_TIP },
    { "hard", "Hard", "Fastest win: Hard", FAST, "Time", "Moves", FAST_TIP },
    { "streak", "Win streak", "Best win streak: Classic and Hard", "Games of Classic and Hard won in a row, counted from this update. An unfinished game ends it.", "Wins in a row", "",
      "Easy games don't count, and this streak started at 0 with this update, so it can be lower than the streaks in your stats." },
    { "level", "Level", "Solitaire level", "Ties go to the player with more Classic and Hard wins.", "Level", "Wins",
      "Players with the same level and wins share a place." },
  }
  TCF.SOL_BOARDS = BOARDS
  local BOARD_ROWS = 10
  local boardView = CreateFrame("Frame", nil, coll); boardView:SetAllPoints(coll)
  local bBtns = {}
  for i, bd in ipairs(BOARDS) do
    local b = U.Button(boardView, bd[2], 104, 22, function() V.boardKind = bd[1]; V:RefreshBoard(); TCF:PlaySound("click") end)
    b.key = bd[1]
    U.Tip(b, function(tt)
      tt:AddLine(bd[3], 1, 0.82, 0); tt:AddLine(bd[4], 1, 1, 1, true)
      if bd[7] then tt:AddLine(bd[7], 0.8, 0.8, 0.8, true) end
    end)
    bBtns[i] = b
  end
  local bHead = U.Text(boardView, "GameFontNormalLarge", "", "LEFT")
  local bDesc = U.Text(boardView, "GameFontHighlightSmall", "", "LEFT"); bDesc:SetTextColor(0.8, 0.85, 0.8)
  if bDesc.SetWordWrap then bDesc:SetWordWrap(false) end
  local cols = {}
  for i, h in ipairs({ { "#", "RIGHT" }, { "Name", "LEFT" }, { "", "RIGHT" }, { "", "RIGHT" } }) do
    cols[i] = U.Text(boardView, "GameFontNormalSmall", h[1], h[2])
  end
  local bRows = {}
  for i = 1, BOARD_ROWS do
    local r = CreateFrame("Frame", nil, boardView)
    r.bg = r:CreateTexture(nil, "BACKGROUND"); r.bg:SetAllPoints()
    r.rank = U.Text(r, "GameFontHighlight", "", "RIGHT")
    r.name = U.Text(r, "GameFontHighlight", "", "LEFT")
    r.val = U.Text(r, "GameFontHighlight", "", "RIGHT")
    r.sub = U.Text(r, "GameFontHighlight", "", "RIGHT")
    for _, fs in ipairs({ r.rank, r.name, r.val, r.sub }) do if fs.SetWordWrap then fs:SetWordWrap(false) end end
    bRows[i] = r
  end
  local bYou = U.Text(boardView, "GameFontNormal", "", "CENTER")
  local bHeard = U.Text(boardView, "GameFontHighlightSmall", "", "CENTER")
  local bJoin = U.Text(boardView, "GameFontHighlightSmall", "", "CENTER"); bJoin:SetTextColor(1, 0.82, 0.4)
  if bYou.SetWordWrap then bYou:SetWordWrap(false) end   -- (the two notes under it may take two lines in compact)
  V.boardView, V.boardBtns, V.boardHead, V.boardDesc, V.boardCols, V.boardRows = boardView, bBtns, bHead, bDesc, cols, bRows
  V.boardYou, V.boardHeard, V.boardJoin = bYou, bHeard, bJoin

  -- where everything goes: full (the 854 x 440 panel) or compact (854 x 664, everything bigger)
  local BOARD_LAY = {
    full = { btnW = 104, btnH = 22, btnY = 44, btnFont = nil, w = 540, headY = 78, head = 16, descY = 100, desc = 11,
      colY = 122, col = 11, rowY = 138, rowH = 22, row = 13, youY = 366, you = 13, heardY = 390, heard = 11, rank = 40, nameX = 52, valR = 420, subR = 534 },
    compact = { btnW = 132, btnH = 38, btnY = 52, btnFont = 20, w = 720, headY = 102, head = 24, descY = 134, desc = 16,
      colY = 164, col = 16, rowY = 188, rowH = 34, row = 21, youY = 534, you = 20, heardY = 564, heard = 16, rank = 54, nameX = 70, valR = 560, subR = 712 },
  }
  TCF.SOL_BOARD_LAY = BOARD_LAY
  function V:LayoutBoard()
    local L = BOARD_LAY[self.mode == "compact" and "compact" or "full"]
    local PW = CW - 16
    local x0 = floor((PW - L.w) / 2)
    local step = L.btnW + 6
    local bx = floor((PW - (#bBtns * step - 6)) / 2)
    for i, b in ipairs(bBtns) do
      b:SetSize(L.btnW, L.btnH)
      b:ClearAllPoints(); b:SetPoint("TOPLEFT", coll, "TOPLEFT", bx + (i - 1) * step, -L.btnY)
      if L.btnFont then bigButton(b, L.btnFont) else plainButton(b) end
    end
    bHead:ClearAllPoints(); bHead:SetPoint("TOPLEFT", coll, "TOPLEFT", x0, -L.headY); bigFont(bHead, L.head)
    bDesc:ClearAllPoints(); bDesc:SetPoint("TOPLEFT", coll, "TOPLEFT", x0, -L.descY); bDesc:SetWidth(PW - x0 - 20); bigFont(bDesc, L.desc)
    local spots = { { 0, L.rank }, { L.nameX, L.valR - 130 - L.nameX }, { L.valR - 150, 150 }, { L.subR - 100, 100 } }
    self.boardNameW, self.boardWideW = spots[2][2], L.subR - L.nameX   -- (a name; the one line of an empty board)
    for i, fs in ipairs(cols) do
      fs:ClearAllPoints(); fs:SetPoint("TOPLEFT", coll, "TOPLEFT", x0 + spots[i][1], -L.colY); fs:SetWidth(spots[i][2]); bigFont(fs, L.col)
    end
    for i, r in ipairs(bRows) do
      r:ClearAllPoints(); r:SetPoint("TOPLEFT", coll, "TOPLEFT", x0 - 8, -(L.rowY + (i - 1) * L.rowH)); r:SetSize(L.w + 16, L.rowH - 2)
      local fy = -floor((L.rowH - 2 - L.row) / 2)
      local fss = { r.rank, r.name, r.val, r.sub }
      for j, fs in ipairs(fss) do
        fs:ClearAllPoints(); fs:SetPoint("TOPLEFT", r, "TOPLEFT", 8 + spots[j][1], fy); fs:SetWidth(spots[j][2]); bigFont(fs, L.row)
      end
    end
    for _, it in ipairs({ { bYou, L.youY, L.you }, { bHeard, L.heardY, L.heard } }) do   -- (bYou: placed again on refresh)
      it[1]:ClearAllPoints(); it[1]:SetPoint("TOP", coll, "TOPLEFT", PW / 2, -it[2]); it[1]:SetWidth(PW - 40); bigFont(it[1], it[3])
    end
    bJoin:SetWidth(PW - 40); bigFont(bJoin, L.heard)
    self:PlaceJoin()
  end

  local function boardValue(kind, v)
    if kind == "streak" or kind == "level" then return TCF.Commas(v) end
    return TCF.SolClock(v)
  end
  local RANK_COL = { { 1, 0.84, 0.2 }, { 0.62, 0.76, 1 }, { 0.86, 0.55, 0.3 } }   -- gold, silver (a cool blue, apart from white rows), bronze
  local SELF_COL, ROW_COL = { 0.45, 1, 0.45 }, { 1, 1, 1 }
  -- the join line: under the heard line, or (not sharing: no heard line, and your own row at most) right under your
  -- row and the line under it
  function V:PlaceJoin()
    bJoin:ClearAllPoints()
    if self.boardJoined == false then bJoin:SetPoint("TOP", bYou, "BOTTOM", 0, self.mode == "compact" and -16 or -12)
    else bJoin:SetPoint("TOP", bHeard, "BOTTOM", 0, -6) end
  end
  function V:RefreshBoard()
    local kind = self.boardKind or "daily"
    local bd
    for _, x in ipairs(BOARDS) do if x[1] == kind then bd = x end end
    if not bd then bd = BOARDS[1]; kind = bd[1] end
    self.boardKind = kind
    for _, b in ipairs(bBtns) do if b.key == kind then b:LockHighlight() else b:UnlockHighlight() end end
    bHead:SetText(bd[3]); bDesc:SetText(bd[4])
    cols[3]:SetText(bd[5]); cols[4]:SetText(bd[6])
    local list, heard = {}, 0
    if TCF.LeaderboardSolBoard then list, heard = TCF:LeaderboardSolBoard(kind) end
    local joined = TCF.LeaderboardOptedIn and TCF.LeaderboardOptedIn() or false
    -- (not sharing: the board holds only your own row, so it gets no place)
    local me, meAt
    for i, r in ipairs(list) do if r.self then me, meAt = r, i end end
    self.boardList = list
    for i, row in ipairs(bRows) do
      local r = list[i]
      row.name:SetWidth(r and self.boardNameW or self.boardWideW)
      if r then
        row.rank:SetText(joined and TCF.Commas(r.rank) or "")
        row.name:SetText(r.self and (joined and r.short or "You (not shared)") or r.short)
        row.val:SetText(boardValue(kind, r.val))
        row.sub:SetText((bd[6] ~= "" and r.sub) and TCF.Commas(r.sub) or "")
        local c = r.self and SELF_COL or ROW_COL
        for _, fs in ipairs({ row.name, row.val, row.sub }) do fs:SetTextColor(c[1], c[2], c[3]) end
        local rc = RANK_COL[r.rank] or c
        row.rank:SetTextColor(rc[1], rc[2], rc[3])
        if r.self then row.bg:SetColorTexture(1, 0.82, 0.25, 0.22)
        else row.bg:SetColorTexture(0, 0, 0, i % 2 == 1 and 0.28 or 0.12) end
        row:Show()
      elseif i == 1 then
        row.rank:SetText(""); row.val:SetText(""); row.sub:SetText("")
        row.name:SetText(joined and "No one on this board yet." or "Your realm's players show here once you join.")
        row.name:SetTextColor(0.7, 0.7, 0.7)
        row.bg:SetColorTexture(0, 0, 0, 0.28)
        row:Show()
      else
        row:Hide()
      end
    end
    -- your place: under the list when your row is further down (a shared place can be 10 or better there), or how
    -- to get on the board (right under the last row)
    local last = bRows[max(1, min(#list, BOARD_ROWS))]
    bYou:ClearAllPoints(); bYou:SetPoint("TOP", last, "BOTTOM", 0, self.mode == "compact" and -8 or -6)
    if me and meAt > BOARD_ROWS then
      local v = boardValue(kind, me.val)
      if kind == "level" then v = "level " .. v elseif kind == "streak" then v = v .. (me.val == 1 and " win in a row" or " wins in a row") end
      bYou:SetText(string.format("Your place: %s of %s, %s", TCF.Commas(me.rank), TCF.Commas(#list), v))
    elseif me then
      bYou:SetText("")
    else
      bYou:SetText(kind == "daily" and "Win today's Daily Deal on your first try to get on this board." or
        (kind == "streak" or kind == "level") and "Win a game of Classic or Hard to get on this board." or
        ("Win a game of " .. bd[2] .. " to get on this board."))
    end
    -- not sharing: the realm's boards stay hidden (as on the Leaderboard tab), and one line says how to join
    self.boardJoined = joined
    self:PlaceJoin()
    if joined then
      bHeard:SetText(string.format("Heard from %s %s on your realm so far. The boards fill as players with TapCatForever meet you in a party, raid or guild.",
        heard == 0 and "no" or TCF.Commas(heard), heard == 1 and "player" or "players"))
      bJoin:SetText("")
    else
      bHeard:SetText("")
      bJoin:SetText("Join to see your realm's players here and to be on these boards. Turn on Share my cat's progress in Settings > Help and info, or join from the Leaderboard tab.")
    end
  end

  -- tab: open on that tab ("board": the leaderboard, from its own button)
  function V:ShowCollection(on, tab)
    self.collOpen = on and true or false
    self.coll:SetShown(self.collOpen)
    if on then self.collTab = tab or self.collTab or "backs"; self:RefreshCollection(); TCF:PlaySound("click") end
    self:Input()
    self:Wake()
  end

  function V:RefreshCollection()
    local s = TCF:SolData()
    local tab = self.collTab or "backs"
    for k, b in pairs(tabs) do if k == tab then b:LockHighlight() else b:UnlockHighlight() end end
    backsView:SetShown(tab == "backs"); tableView:SetShown(tab == "table"); statsView:SetShown(tab == "stats"); boardView:SetShown(tab == "board")
    cTitle:SetText(tab == "board" and "Solitaire" or "Collection")
    local compact = self.mode == "compact"
    local n, total = TCF:SolOwnedCount()
    cCount:SetText(tab == "board" and "" or string.format("%d of %d card backs", n, total))
    collFx:Hide()
    if tab == "board" then
      cHint:SetText("")
      self:RefreshBoard()
    elseif tab == "backs" then
      cHint:SetText("Click a back you own to use it. Hover any back to see how to get it.")
      local cols = compact and 8 or 13
      local w = compact and 74 or 56
      local h = floor(w * 180 / 128 + 0.5)
      local gx, gy = compact and 26 or 7, compact and 14 or 9
      local x0 = floor(((CW - 16) - (cols * w + (cols - 1) * gx)) / 2)
      self.grid = { cols = cols, w = w, h = h, gx = gx, gy = gy, x0 = x0, y0 = 46 }
      for i, cell in ipairs(cells) do
        local col, row = (i - 1) % cols, floor((i - 1) / cols)
        cell:SetSize(w, h)
        cell:ClearAllPoints(); cell:SetPoint("TOPLEFT", coll, "TOPLEFT", x0 + col * (w + gx), -(46 + row * (h + gy)))
        local owned = s.backs[cell.entry.key] and true or false
        cell.pic:SetDesaturated(not owned)
        cell.pic:SetAlpha(owned and 1 or 0.6)
        cell.lock:SetShown(not owned)
        cell.sel:SetShown(s.back == cell.entry.key)
        if s.back == cell.entry.key and cell.entry.anim then
          collFx:SetTexture(TCF.SOL_BACK_PATH .. cell.entry.key .. "_fx"); collFx:SetTexCoord(0, 1, 0, 180 / 256)
          collFx:ClearAllPoints(); collFx:SetAllPoints(cell); collFx:SetAlpha(0.6); collFx:Show()
        end
      end
    elseif tab == "table" then
      cHint:SetText("Felts come with Solitaire levels and goals. Card fronts are free to change.")
      for _, b in ipairs(felts) do
        local owned = s.felts[b.entry.key] and true or false
        b.pic:SetAlpha(owned and 1 or 0.4)
        b.lock:SetShown(not owned); b.sel:SetShown(s.felt == b.entry.key)
      end
      for _, b in ipairs(fronts) do if b.key == s.front then b:LockHighlight() else b:UnlockHighlight() end end
      for _, c in ipairs(preview) do c:SetFront(s.front) end
      bj:SetChecked(s.bjBack)
    else
      cHint:SetText("Your Solitaire games so far. Easy, Classic, Hard and the Daily Deal each count on their own.")
      local rows = { "Played", "Won", "Win rate", "Best streak", "Best time", "Fewest moves", "Time played", "Cards home", "Undos", "Hints", "Finish used" }
      statCols[1]:SetText(" \n" .. table.concat(rows, "\n"))
      for i, key in ipairs({ "easy", "classic", "hard", "daily" }) do
        local st = s.stats[key]
        local name = key == "daily" and "Daily Deal" or S.MODES[key].name
        local vals = { TCF.Commas(st.played), TCF.Commas(st.won), (st.played > 0 and floor(st.won / st.played * 100 + 0.5) or 0) .. "%",
          TCF.Commas(st.best), st.bestT > 0 and TCF.SolClock(st.bestT) or "-", st.bestM > 0 and TCF.Commas(st.bestM) or "-",
          TCF.SolClock(st.totalT), TCF.Commas(st.home), TCF.Commas(st.undos), TCF.Commas(st.hints), TCF.Commas(st.finishes) }
        statCols[i + 1]:SetText("|cffffd100" .. name .. "|r\n" .. table.concat(vals, "\n"))
      end
      local d = s.daily
      local lines = { "|cffffd100Daily Deal|r", "Days played: " .. TCF.Commas(d.days), "Days won: " .. TCF.Commas(d.wins),
        string.format("Streak: %s (best %s)", TCF.Commas(TCF:SolDailyInfo().streak), TCF.Commas(d.bestStreak)), " ", "|cffffd100Recent days|r" }
      for i = #d.hist, max(1, #d.hist - 9), -1 do
        local e = d.hist[i]
        local wd = S.WEEKDAYS[S.Weekday(e.D) + 1]
        lines[#lines + 1] = e.won and string.format("%s: won in %s, %s moves", wd, TCF.SolClock(e.s or 0), TCF.Commas(e.m or 0)) or (wd .. ": not won")
      end
      if #d.hist == 0 then lines[#lines + 1] = "None yet." end
      histText:SetText(table.concat(lines, "\n"))
    end
  end

  function V:BackTip(tt, e) TCF:SolBackTooltip(tt, e) end
  function V:FeltTip(tt, e)
    local s = TCF:SolData()
    local owned = s.felts[e.key]
    tt:AddLine(e.name, 1, 0.82, 0)
    tt:AddLine(e.how or "", 1, 1, 1, true)
    if not owned then TCF:SolProgressLine(tt, e) end
    if s.felt == e.key then tt:AddLine("Your table felt.", 0.4, 1, 0.4)
    elseif owned then tt:AddLine("Click to use it.", 0, 1, 0)
    else tt:AddLine("Not earned yet.", 0.7, 0.7, 0.7) end
  end

  ---------------------------------------------------------------- layouts
  function V:SetLayout(mode)
    mode = mode == "compact" and "compact" or "full"
    local lay = LAYOUTS[mode]
    self.mode = mode
    local h = mode == "compact" and COMPACT_H or FULL_H
    box:SetHeight(h)
    -- the felt slices: a quarter of the picture's height at the top and the bottom, the middle stretched
    local top = floor(CW * 512 / 1024 * 0.25 + 0.5)
    for _, set in ipairs({ self.felt, self.cloth }) do
      at(set[1], box, 0, 0); set[1]:SetSize(CW, top)
      at(set[2], box, 0, top); set[2]:SetSize(CW, h - 2 * top)
      at(set[3], box, 0, h - top); set[3]:SetSize(CW, top)
    end
    layer:SetScale(lay.scale)
    layer:SetSize(lay.w, lay.h)
    at(layer, box, 0, 0)
    self.side:SetShown(mode == "full")
    self.bottom:SetShown(mode == "compact")
    self.cover:ClearAllPoints(); self.cover:SetPoint("TOPLEFT", box, "TOPLEFT", 0, 0)
    if mode == "full" then self.cover:SetSize(624, FULL_H) else self.cover:SetSize(CW, COMPACT_H - BAR_H) end
    self.coll:SetSize(CW - 16, h - 16)
    -- the Collection's tabs and Close: big in compact, like the rest of its buttons
    local big = mode == "compact"
    for i, k in ipairs({ "backs", "table", "stats", "board" }) do
      local b = self.collTabs[k]
      b:SetSize(big and 140 or 100, big and 34 or 22)
      b:ClearAllPoints(); b:SetPoint("TOPLEFT", self.coll, "TOPLEFT", big and 140 + (i - 1) * 146 or 150 + (i - 1) * 104, big and -8 or -10)
      if big then bigButton(b, 20) else plainButton(b) end
    end
    self:LayoutBoard()
    self.collClose:SetSize(big and 110 or 80, big and 34 or 22)
    if big then bigButton(self.collClose, 20) else plainButton(self.collClose) end
    self.bannerAt:ClearAllPoints(); self.bannerAt:SetPoint("CENTER", box, "TOPLEFT", mode == "full" and 312 or CW / 2, -(mode == "full" and 196 or 260))
    self.banner.base = mode == "compact" and 1.6 or 1
    if mode ~= "compact" then self.chooser:Hide() end
    for _, b in pairs(self.chBtns) do b:SetShown(true) end
    if self.st then self:SkipAnims(); self:Render(0) end
    if self.collOpen then self:RefreshCollection() end
    self:RefreshInfo()
  end

  ---------------------------------------------------------------- the hit frame's scripts
  hit:SetScript("OnMouseDown", function(_, button)
    local x, y = cursor()
    if x then V:Press(x, y, button) end
  end)
  hit:SetScript("OnMouseUp", function(_, button)
    if button == "RightButton" then return end
    local x, y = cursor()
    if x then V:Move(x, y); V:Release(x, y) else V.press = nil end
  end)

  -- shown again: back to the game as it is saved; hidden: the clock stops (the OnUpdate only runs while shown)
  box:HookScript("OnShow", function() V:Input(); V:Refresh(false) end)
  box:HookScript("OnHide", function() V:Hidden() end)
  function V:Hidden()
    local hadDrag = self.drag
    self.press, self.drag = nil, nil
    self:StopBounce()
    -- (the window closed during Finish: the rest of the cards go home now)
    if self:CompleteFinish() then self:Load()
    elseif hadDrag and self.st then self:Render(0) end   -- cards being dragged go back to their pile
    if self.queue then self.queue = nil end
    if self.dealing then self:SkipAnims() end
  end

  -- Finish still playing: every card it has left goes home now. Returns true, and the win's result
  function V:CompleteFinish()
    local fin = self.finishing
    if not fin then return false end
    self.finishing = nil
    local res
    for i = fin.i, #fin.plan do
      local ok, r = TCF:SolMove(self.key, fin.plan[i], true)
      if not ok then break end
      if r then res = r; break end
    end
    return true, res
  end
  -- a button that would leave the game while Finish plays: Finish ends at once and the win shows instead
  function V:FinishFirst()
    if not self.finishing then return false end
    local _, res = self:CompleteFinish()
    self:Load(); self:SkipAnims(); self:Render(0)
    if res then self:Won(res) else self:RefreshAll() end
    return true
  end

  function V:Refresh(light)
    local key = TCF:SolMode()
    local st = TCF:SolState(key)
    if key ~= self.key or not self.st or st ~= self.st then
      self:Load()
      local g = self:Rec()
      if g and #g.mv == 0 and not g.started then self:Deal() else self:SkipAnims(); self:Render(0) end
    end
    if not light then self:RefreshInfo() end
    if self.collOpen and not light then self:RefreshCollection() end
  end

  -- (the test boost "win this game now" shows its win here)
  function V:Rebuild(res)
    self:Load(); self:SkipAnims(); self:Render(0)
    if res then self:Won(res) end
  end

  V:SetLayout("full")
  V:Load()
  local g = V:Rec()
  if g and #g.mv == 0 and not g.started then V:Deal() else V:Render(0) end
  V:RefreshInfo()
  return function(light) V:Refresh(light) end, V
end

---------------------------------------------------------------- shared with the Compendium
-- how far along an entry (a back or felt) is, as a tooltip line
function TCF:SolProgressLine(tt, e)
  if e.stat then
    if e.have then tt:AddLine(string.format(e.have, TCF.Commas(self:SolCount(e.haveStat or e.stat))), 0.6, 0.9, 1) end
  elseif e.level then
    tt:AddLine(string.format("Your Solitaire level: %d", self:SolData().level), 0.6, 0.9, 1)
  elseif e.all then
    local n, total = self:SolOwnedCount()
    tt:AddLine(string.format("Card backs so far: %d of %d", n, total), 0.6, 0.9, 1)
  end
end

-- a card back's tooltip: how to get it, how far along you are, and what a click does
function TCF:SolBackTooltip(tt, e)
  local s = self:SolData()
  local owned = s.backs[e.key]
  tt:AddLine(e.name, 1, 0.82, 0)
  tt:AddLine(e.how or "", 1, 1, 1, true)
  if not owned then self:SolProgressLine(tt, e) end
  if e.anim then tt:AddLine("A showpiece: it shimmers on the table.", 0.8, 0.7, 1, true) end
  if s.back == e.key then tt:AddLine("Your card back.", 0.4, 1, 0.4)
  elseif owned then tt:AddLine("Click to use it.", 0, 1, 0)
  else tt:AddLine("Not earned yet.", 0.7, 0.7, 0.7) end
end

-- open the main window on the Casino's Solitaire
function TCF:SolOpen()
  if not self.window and self.CreateWindow then self:CreateWindow() end
  local win = self.window
  if not win then return end
  win:Show()
  if win.TAB_CASINO and win.SelectTab then win:SelectTab(win.TAB_CASINO) end
  local cv = self.casinoView
  if cv and cv.SetView then cv:SetView("solitaire") end
end

-- The Compendium's Cards category, Card backs: every back, packed to the left and honouring All / Owned /
-- Missing (ctx.passes). Returns how many show. (Compendium.lua calls it; the page is made on its first use.)
local CB_COLS, CB_W, CB_GAP = 13, 52, 6
local CB_H = math.floor(CB_W * 180 / 128 + 0.5)
function TCF:RefreshCompendiumSolBacks(cf, ctx)
  local U = TCF.UI
  local pg = cf.solBacksView
  if not pg then
    pg = CreateFrame("Frame", nil, cf)
    pg:SetPoint("TOPLEFT", 18, ctx.top); pg:SetSize(ctx.width, 452)
    pg.cells = {}
    for i, b in ipairs(TCF.SOL_BACKS) do
      local cell = CreateFrame("Button", nil, pg)
      cell:SetSize(CB_W, CB_H)
      cell.pic = cell:CreateTexture(nil, "ARTWORK"); cell.pic:SetAllPoints(); cell.pic:SetTexture(b.art); cell.pic:SetTexCoord(0, 1, 0, 180 / 256)
      cell.sel = cell:CreateTexture(nil, "OVERLAY"); cell.sel:SetTexture(CART .. "sol_ring"); cell.sel:SetTexCoord(0, 1, 0, 180 / 256)
      cell.sel:SetPoint("TOPLEFT", -4, 4); cell.sel:SetPoint("BOTTOMRIGHT", 4, -4); cell.sel:SetVertexColor(1, 0.82, 0.25)
      cell.lock = cell:CreateTexture(nil, "OVERLAY", nil, 2); cell.lock:SetTexture(CART .. "sol_lock"); cell.lock:SetSize(20, 20); cell.lock:SetPoint("BOTTOMRIGHT", -1, 1)
      -- (two lines, so the longer names show whole)
      cell.name = U.Text(pg, "GameFontHighlightSmall", b.name, "CENTER"); cell.name:SetPoint("TOP", cell, "BOTTOM", 0, -2); cell.name:SetWidth(CB_W + 4)
      if cell.name.SetWordWrap then cell.name:SetWordWrap(true) end
      if cell.name.SetMaxLines then cell.name:SetMaxLines(2) end
      cell.entry = b
      cell:SetScript("OnClick", function(sf)
        if TCF:SolChoose("back", sf.entry.key) then TCF:PlaySound("click"); TCF:RefreshCompendiumSolBacks(cf, ctx) end
      end)
      U.Tip(cell, function(tt, sf) TCF:SolBackTooltip(tt, sf.entry) end)
      pg.cells[i] = cell
    end
    pg.open = U.Button(pg, "Play Solitaire", 130, 22, function() cf:Hide(); TCF:SolOpen(); TCF:PlaySound("click") end)
    pg.open:SetPoint("BOTTOMRIGHT", -4, 4)
    U.Tip(pg.open, function(tt)
      tt:AddLine("Solitaire", 1, 0.82, 0)
      tt:AddLine("In the Casino. Wins and Solitaire levels earn card backs.", 1, 1, 1, true)
    end)
    cf.solBacksView = pg
  end
  pg:Show()
  local s = self:SolData()
  local have, k = 0, 0
  for _, cell in ipairs(pg.cells) do
    local owned = s.backs[cell.entry.key] and true or false
    if owned then have = have + 1 end
    if not ctx.passes or ctx.passes(owned) then
      local col, row = k % CB_COLS, math.floor(k / CB_COLS)
      cell:ClearAllPoints(); cell:SetPoint("TOPLEFT", col * (CB_W + CB_GAP), -(4 + row * (CB_H + 32)))
      cell.pic:SetDesaturated(not owned); cell.pic:SetAlpha(owned and 1 or 0.6)
      cell.lock:SetShown(not owned)
      cell.sel:SetShown(s.back == cell.entry.key)
      cell:Show(); cell.name:Show()
      k = k + 1
    else
      cell:Hide(); cell.name:Hide()
    end
  end
  if ctx.collected then ctx.collected(have, #TCF.SOL_BACKS) end
  if ctx.setPages then ctx.setPages(1, 1) end
  return k
end

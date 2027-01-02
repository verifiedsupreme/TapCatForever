-- TapCatForever: the chess board (1.10.0). The games, ratings and messages are ChessPlay.lua (rules Chess.lua, the
-- computer ChessAI.lua); this file draws them.
--   TCF.UI.ChessView(parent) builds the whole chess view into any frame of 870 x 456 (the full layout) or 870 x 680
--   (the compact window's layout, V:SetLayout("compact")) and returns the view (also TCF.chessView). Party Games
--   has it as its third game (UI_Casino.lua, the Chess button), under the Party Games banner strip, so its box is
--   24 px shorter: V:SetLayout(mode, room) draws the whole view smaller to fit a box only room high:
--       local chess = TCF.UI.ChessView(chessBox); chess:SetLayout(mode, room); chess:Refresh()
--   TCF:OpenChess (ChessPlay.lua) opens Party Games on it.
--
-- Full layout: the board on the left (456 x 456: a wooden frame 12 wide and squares of 54), the players, the
-- clocks, the move list and the buttons on the right (x 466, 402 wide). Compact layout: the board at 552 x 552
-- (the same board scaled), the players and the last moves in big text on the right, one row of big buttons at
-- the bottom. The New game panel (against the computer, against a player, the leaderboard) covers the right
-- side (full) or the whole view (compact, scaled up).
--
-- Click a piece and then a square, or drag the piece. The selected piece shows its legal moves (dots, rings on
-- pieces it can take); the last move and a king in check are lit; a pawn reaching the last rank asks which piece.
-- You play from your side of the board (Flip turns it). One hit frame over the squares takes the clicks
-- (V:Press, V:Move, V:Release in board units, from the board's top left); one OnUpdate runs only while a piece
-- slides or a piece is dragged; a running clock redraws only the clocks (10 times a second), and the rest of the
-- side redraws once a second while a game against a player runs or a challenge waits.
local ADDON, TCF = ...
local floor, min, max, abs = math.floor, math.min, math.max, math.abs
local Chess, AI = TCF.Chess, TCF.ChessAI
local CP = TCF.ChessPlay

local ART = TCF.ART_PATH .. "chess\\"
local CW, FULL_H, COMPACT_H = 870, 456, 680
local BOARD, RIM, SQ = 456, 12, 54
local COMPACT_BOARD = 552
local SIDE_X, SIDE_W = 466, 402
local DRAG_PX, SLIDE = 5, 0.14
TCF.CHESS_BOX_H = { full = FULL_H, compact = COMPACT_H }

local function tex(parent, name, w, h, layer, sub)
  local t = parent:CreateTexture(nil, layer or "ARTWORK", nil, sub or 0)
  if name then t:SetTexture(ART .. name) end
  if w then t:SetSize(w, h) end
  return t
end
local function at(r, parent, x, y, point)
  r:ClearAllPoints(); r:SetPoint(point or "TOPLEFT", parent, "TOPLEFT", x, -y)
end
local function level(f, parent, plus)
  if f.SetFrameLevel and parent.GetFrameLevel then pcall(f.SetFrameLevel, f, (parent:GetFrameLevel() or 1) + plus) end
end
local function now() return GetTime and GetTime() or 0 end
local function bigFont(fs, size, outline)
  if fs and fs.SetFont and fs.GetFont then local f = fs:GetFont(); if f then fs:SetFont(f, size, outline or "") end end
end
local bigFonts = {}
local function bigButton(b, size)
  if not (CreateFont and b.SetNormalFontObject and b.SetDisabledFontObject) then bigFont(b.GetFontString and b:GetFontString(), size); return end
  local set = bigFonts[size]
  if not set then
    set = {}
    for i, base in ipairs({ "GameFontNormal", "GameFontHighlight", "GameFontDisable" }) do
      local f = CreateFont("TapCatForeverChessFont" .. size .. "_" .. i)
      if _G[base] and f.CopyFontObject then f:CopyFontObject(_G[base]) end
      local p = f.GetFont and f:GetFont()
      if p then f:SetFont(p, size, "") end
      set[i] = f
    end
    bigFonts[size] = set
  end
  b:SetNormalFontObject(set[1]); b:SetHighlightFontObject(set[2]); b:SetDisabledFontObject(set[3])
end
local function enable(b, on) b.chessOn = on and true or false; if on then b:Enable() else b:Disable() end end
local function clockText(s)
  s = max(0, s or 0)
  if s < 10 then return string.format("0:%04.1f", floor(s * 10) / 10) end
  s = floor(s + 0.999)
  return string.format("%d:%02d", floor(s / 60), s % 60)
end
TCF.ChessClockText = clockText
local function short(full) return CP.ShortName(full) end
local COLOR_NAME = { w = "white", b = "black" }

---------------------------------------------------------------- the invite on screen (like the death roll's)
local prompt
local function buildPrompt()
  local U = TCF.UI
  local f = CreateFrame("Frame", "TapCatForeverChessPrompt", UIParent, U.BT)
  f:SetSize(260, 70)
  f:SetFrameStrata("MEDIUM")
  if f.SetBackdrop then
    f:SetBackdrop(U.BACKDROP_PANEL)
    f:SetBackdropColor(0.08, 0.06, 0.1, 0.92); f:SetBackdropBorderColor(0.95, 0.75, 0.35, 1)
  end
  f:EnableMouse(true)
  if f.SetClampedToScreen then f:SetClampedToScreen(true) end
  f.text = U.Text(f, "GameFontHighlightSmall"); f.text:SetPoint("TOP", 0, -8); f.text:SetWidth(246)
  f.yes = U.Button(f, "Accept", 72, 20, function()
    local ok, err = TCF:ChessAnswer(true)
    if err then TCF:Notice(err, "why") end
    TCF:PlaySound("click")
    if ok then TCF:OpenChess() end
  end)
  f.yes:SetPoint("BOTTOMLEFT", 10, 8)
  f.no = U.Button(f, "Decline", 72, 20, function() TCF:ChessAnswer(false); TCF:PlaySound("click") end)
  f.no:SetPoint("LEFT", f.yes, "RIGHT", 6, 0)
  f.left = U.Text(f, "GameFontDisableSmall", nil, "RIGHT"); f.left:SetPoint("BOTTOMRIGHT", -12, 12)
  local acc = 0
  f:SetScript("OnUpdate", function(self, e)
    acc = acc + e
    if acc < 0.25 then return end
    acc = 0
    local d = CP.net
    if not d or d.state ~= "invited" then self:Hide(); return end
    self.left:SetText(string.format("%d s", max(0, floor(d.expires - now()))))
  end)
  f:Hide()
  if TCF.SkinPopup then TCF.SkinPopup(f) end   -- (look test: the Forged look, Skin_forged_popups.lua)
  return f
end
local function inviteText(d)
  local tc = d.tc > 0 and string.format("%d minutes each", d.tc) or "untimed"
  local col = d.want == "r" and "colours at random" or ("you play " .. COLOR_NAME[d.want == "w" and "b" or "w"])
  return string.format("%s challenges you to chess\n%s, %s. Their rating %s", short(d.opp), tc, col, CP.RatingText(d.oppR, d.oppN))
end
CP.InviteText = inviteText
local function updatePrompt()
  local d = CP.net
  if not d or d.state ~= "invited" then
    if prompt then prompt:Hide() end
    return
  end
  if not prompt then prompt = buildPrompt() end
  prompt.text:SetText(inviteText(d))
  prompt.left:SetText(string.format("%d s", max(0, floor(d.expires - now()))))
  local th = prompt.text.GetStringHeight and prompt.text:GetStringHeight()
  prompt:SetHeight(max(70, (type(th) == "number" and th > 0) and floor(th + 0.5) + 40 or 70))
  prompt:ClearAllPoints()
  local hud = TCF.hud
  if hud and hud:IsShown() then prompt:SetPoint("BOTTOM", hud, "TOP", 0, 22 + (TCF.DR and TCF.DR.UpdatePrompt and _G.TapCatForeverDeathRollPrompt
    and _G.TapCatForeverDeathRollPrompt:IsShown() and 80 or 0))
  else prompt:SetPoint("BOTTOM", UIParent, "BOTTOM", 0, 340) end
  prompt:Show()
end
CP.UpdatePrompt = updatePrompt

---------------------------------------------------------------- the view
local views = {}
function TCF.UI.ChessView(parent)
  local U = TCF.UI
  local V = { box = parent, mode = "full", flipOverride = false, tab = "cpu", boardKind = nil, rowsOff = 0 }
  TCF.chessView = V
  views[#views + 1] = V
  local root = CreateFrame("Frame", nil, parent)
  root:SetAllPoints(parent)
  V.root = root

  ---------------------------------------------------------------- the board
  local bf = CreateFrame("Frame", nil, root)
  bf:SetSize(BOARD, BOARD); at(bf, root, 0, 0)
  V.bf = bf
  local boardTex = tex(bf, "board", BOARD, BOARD, "BACKGROUND"); boardTex:SetAllPoints()
  local SKIN = TCF.skinActive   -- (look test) a window skin's own board (Skin.lua)
  if SKIN and SKIN.textures and SKIN.textures.chessBoard then boardTex:SetTexture(SKIN.textures.chessBoard) end
  V.lastA = bf:CreateTexture(nil, "BORDER"); V.lastA:SetColorTexture(1, 0.86, 0.25, 0.42); V.lastA:SetSize(SQ, SQ)
  V.lastB = bf:CreateTexture(nil, "BORDER"); V.lastB:SetColorTexture(1, 0.86, 0.25, 0.42); V.lastB:SetSize(SQ, SQ)
  V.selTex = bf:CreateTexture(nil, "BORDER", nil, 1); V.selTex:SetColorTexture(0.45, 0.85, 0.35, 0.55); V.selTex:SetSize(SQ, SQ)
  V.checkTex = tex(bf, "check", SQ, SQ, "ARTWORK")
  V.hintA = bf:CreateTexture(nil, "BORDER", nil, 2); V.hintA:SetColorTexture(0.25, 0.7, 1, 0.45); V.hintA:SetSize(SQ, SQ)
  V.hintB = tex(bf, "hintring", SQ, SQ, "ARTWORK", 1)
  for _, t in ipairs({ V.lastA, V.lastB, V.selTex, V.checkTex, V.hintA, V.hintB }) do t:Hide() end
  -- the file letters along the bottom row and the rank numbers down the left column (inside the squares)
  V.files, V.ranks = {}, {}
  for i = 1, 8 do
    local f = U.Text(bf, "GameFontNormalSmall", "", "RIGHT"); V.files[i] = f
    local r = U.Text(bf, "GameFontNormalSmall", "", "LEFT"); V.ranks[i] = r
  end
  -- the pieces and the marks above them
  local pl = CreateFrame("Frame", nil, bf); pl:SetAllPoints(); level(pl, bf, 2)
  V.pl = pl
  V.pieces = {}
  for i = 1, 32 do local t = pl:CreateTexture(nil, "ARTWORK"); t:SetSize(SQ, SQ); t:Hide(); V.pieces[i] = t end
  V.dots, V.rings = {}, {}
  for i = 1, 28 do
    local d = tex(pl, "dot", SQ, SQ, "OVERLAY"); d:Hide(); V.dots[i] = d
    local r = tex(pl, "ring", SQ, SQ, "OVERLAY"); r:Hide(); V.rings[i] = r
  end
  local dl = CreateFrame("Frame", nil, bf); dl:SetAllPoints(); level(dl, bf, 6)
  V.dragTex = dl:CreateTexture(nil, "OVERLAY"); V.dragTex:SetSize(SQ * 1.1, SQ * 1.1); V.dragTex:Hide()
  V.slideTex = dl:CreateTexture(nil, "ARTWORK"); V.slideTex:SetSize(SQ, SQ); V.slideTex:Hide()
  -- the hit frame over the squares
  local hit = CreateFrame("Frame", nil, bf); hit:SetPoint("TOPLEFT", RIM, -RIM); hit:SetSize(SQ * 8, SQ * 8)
  hit:EnableMouse(true); level(hit, bf, 4)
  V.hit = hit

  -- the promotion picker
  local promo = CreateFrame("Frame", nil, bf, U.BT); level(promo, bf, 9)
  promo:SetSize(SQ + 8, SQ * 4 + 8)
  if promo.SetBackdrop then promo:SetBackdrop(U.BACKDROP_PANEL); promo:SetBackdropColor(0.1, 0.08, 0.12, 0.96); promo:SetBackdropBorderColor(1, 0.82, 0.3, 1) end
  promo:EnableMouse(true)
  promo.btns = {}
  for i, k in ipairs({ "q", "r", "b", "n" }) do
    local b = CreateFrame("Button", nil, promo)
    b:SetSize(SQ, SQ); at(b, promo, 4, 4 + (i - 1) * SQ)
    b.pic = b:CreateTexture(nil, "ARTWORK"); b.pic:SetAllPoints()
    b.hl = b:CreateTexture(nil, "BACKGROUND"); b.hl:SetAllPoints(); b.hl:SetColorTexture(1, 0.85, 0.3, 0.25); b.hl:Hide()
    b:SetScript("OnEnter", function(s) s.hl:Show() end)
    b:SetScript("OnLeave", function(s) s.hl:Hide() end)
    b:SetScript("OnClick", function() V:Promote(k) end)
    b.kind = k
    promo.btns[i] = b
  end
  promo:Hide()
  V.promo = promo

  -- the result banner over the board
  local banner = CreateFrame("Frame", nil, bf, U.BT); level(banner, bf, 8)
  banner:SetSize(360, 92); banner:SetPoint("CENTER", bf, "CENTER", 0, 0)
  if banner.SetBackdrop then banner:SetBackdrop(U.BACKDROP_PANEL); banner:SetBackdropColor(0.08, 0.06, 0.1, 0.94); banner:SetBackdropBorderColor(1, 0.82, 0.3, 1) end
  banner.title = U.Text(banner, "GameFontNormalLarge", ""); banner.title:SetPoint("TOP", 0, -14); bigFont(banner.title, 22)
  banner.sub = U.Text(banner, "GameFontHighlight", ""); banner.sub:SetPoint("TOP", banner.title, "BOTTOM", 0, -8); banner.sub:SetWidth(340)
  banner:EnableMouse(true)
  banner:SetScript("OnMouseDown", function() banner:Hide(); V.bannerClosed = V.cur end)
  banner:Hide()
  V.banner = banner

  ---------------------------------------------------------------- the side (players, clocks, moves): one for each layout
  local function card(parent, w, h, big)
    local c = U.Panel(parent, w, h, 0.9)
    c.turn = c:CreateTexture(nil, "ARTWORK"); c.turn:SetColorTexture(0.45, 0.95, 0.4, 1); c.turn:SetSize(big and 10 or 7, big and 10 or 7)
    c.name = U.Text(c, "GameFontNormalLarge", "", "LEFT")
    c.rating = U.Text(c, "GameFontHighlight", "", "LEFT")
    c.clockBg = c:CreateTexture(nil, "BORDER"); c.clockBg:SetColorTexture(0, 0, 0, 0.55)
    c.clock = U.Text(c, "GameFontHighlightLarge", "", "RIGHT")
    c.capt = {}
    for i = 1, 15 do local t = c:CreateTexture(nil, "ARTWORK"); t:Hide(); c.capt[i] = t end
    c.plus = U.Text(c, "GameFontDisableSmall", "", "LEFT")
    local s = big and 1.55 or 1
    bigFont(c.name, floor(14 * s + 0.5)); bigFont(c.rating, floor(12 * s + 0.5)); bigFont(c.clock, big and 32 or 22); bigFont(c.plus, floor(11 * s + 0.5))
    c.big = big
    if big then
      at(c.turn, c, 10, 16); at(c.name, c, 26, 8); c.name:SetWidth(w - 36)
      at(c.rating, c, 12, 40); c.rating:SetWidth(w - 24)
      c.clockBg:SetSize(132, 44); at(c.clockBg, c, w - 140, h - 52)
      c.clock:SetWidth(124); at(c.clock, c, w - 136, h - 44)
      c.captX, c.captY, c.captS = 8, h - 42, 30
    else
      at(c.turn, c, 9, 13); at(c.name, c, 22, 7); c.name:SetWidth(w - 140)
      at(c.rating, c, 10, 27); c.rating:SetWidth(w - 130)
      c.clockBg:SetSize(104, 34); at(c.clockBg, c, w - 112, 12)
      c.clock:SetWidth(96); at(c.clock, c, w - 108, 18)
      c.captX, c.captY, c.captS = 8, 45, 24
    end
    for _, t in ipairs(c.capt) do t:SetSize(c.captS, c.captS) end
    return c
  end
  local function makeSide(big)
    local s = CreateFrame("Frame", nil, root)
    local w = big and 304 or SIDE_W
    s:SetSize(w, big and COMPACT_BOARD or FULL_H)
    s.big = big
    local ch = big and 120 or 72
    s.opp = card(s, w, ch, big); at(s.opp, s, 0, 0)
    s.status = U.Text(s, "GameFontNormal", "", "LEFT"); s.status:SetWidth(w - (big and 8 or 150))
    if s.status.SetWordWrap then s.status:SetWordWrap(true) end
    bigFont(s.status, big and 20 or 13)
    at(s.status, s, 4, ch + (big and 10 or 8))
    -- draw offer answers next to the status (full) or under it (compact)
    s.yes = U.Button(s, "Accept", big and 130 or 66, big and 36 or 22, function() TCF:ChessAnswerDraw(true); TCF:PlaySound("click"); V:Refresh() end)
    s.no = U.Button(s, "Decline", big and 130 or 66, big and 36 or 22, function() TCF:ChessAnswerDraw(false); TCF:PlaySound("click"); V:Refresh() end)
    if big then bigButton(s.yes, 18); bigButton(s.no, 18); at(s.yes, s, 4, ch + 80); at(s.no, s, 142, ch + 80)
    else at(s.yes, s, w - 140, ch + 6); at(s.no, s, w - 70, ch + 6) end
    -- the move list
    local listY = big and ch + 92 or ch + 42
    local listH = big and (COMPACT_BOARD - 2 * ch - 92 - 12) or 176
    s.list = U.Panel(s, w, listH, 0.6); at(s.list, s, 0, listY)
    s.rows = {}
    local rowH = big and 30 or 17
    s.rowH = rowH
    local nRows = floor((listH - 10) / rowH)
    for i = 1, nRows do
      local r = {}
      r.n = U.Text(s.list, "GameFontDisable", "", "RIGHT"); r.w = U.Text(s.list, "GameFontHighlight", "", "LEFT"); r.b = U.Text(s.list, "GameFontHighlight", "", "LEFT")
      for _, fs in ipairs({ r.n, r.w, r.b }) do bigFont(fs, big and 19 or 12) end
      local y = 6 + (i - 1) * rowH
      r.n:SetWidth(big and 56 or 40); at(r.n, s.list, 4, y)
      r.w:SetWidth(big and 110 or 90); at(r.w, s.list, big and 70 or 52, y)
      r.b:SetWidth(big and 110 or 90); at(r.b, s.list, big and 180 or 150, y)
      r.hl = s.list:CreateTexture(nil, "BORDER"); r.hl:SetColorTexture(1, 0.85, 0.3, 0.18); r.hl:SetSize(big and 104 or 70, rowH); r.hl:Hide()
      s.rows[i] = r
    end
    s.list:EnableMouseWheel(true)
    s.list:SetScript("OnMouseWheel", function(_, d) V.rowsOff = max(0, (V.rowsOff or 0) + d); V:RefreshSide() end)
    s.empty = U.Text(s.list, "GameFontDisable", "", "CENTER"); s.empty:SetPoint("CENTER"); s.empty:SetWidth(w - 20)
    bigFont(s.empty, big and 18 or 12)
    s.me = card(s, w, ch, big); at(s.me, s, 0, big and COMPACT_BOARD - ch or listY + listH + 6)
    s.foot = U.Text(s, "GameFontDisableSmall", "", "LEFT"); s.foot:SetWidth(w - 4)
    at(s.foot, s, 2, FULL_H - 14)
    s.foot:SetShown(not big)
    return s
  end
  V.sideFull, V.sideCompact = makeSide(false), makeSide(true)
  at(V.sideFull, root, SIDE_X, 0)
  at(V.sideCompact, root, COMPACT_BOARD + 14, 0)

  ---------------------------------------------------------------- the buttons (both layouts)
  local function makeButtons(big)
    local bar = CreateFrame("Frame", nil, root)
    local B = {}
    local function mk(key, text, fn)
      local b = U.Button(bar, text, big and 136 or 96, big and 46 or 24, function() fn(); TCF:PlaySound("click"); V:Refresh() end)
      if big then bigButton(b, 20) end
      b.key = key
      if key == "new" or key == "claim" then if TCF.SkinMark then TCF:SkinMark(b, "primary") end end   -- (look test, Skin.lua)
      B[key] = b
      return b
    end
    mk("new", "New game", function() V:OpenSetup(V.tab == "board" and "cpu" or V.tab) end)
    mk("resign", "Resign", function()
      local ok, err = TCF:ChessResign()
      if err then TCF:Notice(err, "why") end
    end)
    mk("draw", "Offer draw", function()
      local ok, err = TCF:ChessOfferDraw()
      if err then TCF:Notice(err, "why") end
    end)
    mk("undo", "Undo", function()
      local ok, err = TCF:ChessUndo()
      if err then TCF:Notice(err, "why") end
      V:Deselect()
    end)
    mk("hint", "Hint", function()
      local ok, err = TCF:ChessHint()
      if err then TCF:Notice(err, "why") end
    end)
    mk("claim", "Claim win", function()
      if not TCF:ChessClaim() then TCF:ChessAbort() end
    end)
    mk("abort", "Abort", function() TCF:ChessAbort() end)
    mk("flip", "Flip board", function() V.flipOverride = not V.flipOverride; V:Deselect(); V:Render() end)
    mk("ratings", "Leaderboard", function() V:OpenSetup("ratings") end)
    mk("elsewhere", "Resign it", function()
      local ok = TCF:ChessResignElsewhere()
      if ok then TCF:Notice("You resigned that game. It counts as a loss.", "why") end
    end)
    mk("resume", "Back to game", function()
      local ok, err = TCF:ChessResumeCpu()
      if err then TCF:Notice(err, "why") end
      V.setupOpen = false
    end)
    bar.B = B
    bar.big = big
    return bar
  end
  V.barFull, V.barCompact = makeButtons(false), makeButtons(true)

  ---------------------------------------------------------------- the New game panel (computer, player, ratings)
  local cover = CreateFrame("Frame", nil, root); cover:SetAllPoints(root); level(cover, root, 11)
  cover.fill = cover:CreateTexture(nil, "BACKGROUND"); cover.fill:SetAllPoints(); cover.fill:SetColorTexture(0.03, 0.02, 0.05, 0.9)
  cover:EnableMouse(true); cover:Hide()
  V.cover = cover
  local setup = U.Panel(root, SIDE_W, FULL_H, 0.97); level(setup, root, 12)
  setup:EnableMouse(true)
  setup.fill = setup:CreateTexture(nil, "BACKGROUND", nil, -8)
  setup.fill:SetPoint("TOPLEFT", 3, -3); setup.fill:SetPoint("BOTTOMRIGHT", -3, 3); setup.fill:SetColorTexture(0.05, 0.04, 0.07, 1)
  V.setup = setup
  local tabs = {}
  for i, t in ipairs({ { "cpu", "Computer" }, { "player", "Player" }, { "ratings", "Leaderboard" } }) do
    local b = U.Button(setup, t[2], 100, 24, function() V.tab = t[1]; TCF:PlaySound("click"); V:RefreshSetup() end)
    at(b, setup, 8 + (i - 1) * 104, 8)
    tabs[t[1]] = b
  end
  local close = U.Button(setup, "Close", 60, 24, function() V.setupOpen = false; V.closedOnce = true; TCF:PlaySound("click"); V:Refresh() end)
  at(close, setup, SIDE_W - 66, 8)
  V.setupClose = close
  setup.tabs = tabs
  local pages = {}
  for _, k in ipairs({ "cpu", "player", "ratings" }) do
    local p = CreateFrame("Frame", nil, setup); p:SetPoint("TOPLEFT", 0, -38); p:SetSize(SIDE_W, FULL_H - 38); p:Hide()
    pages[k] = p
  end
  setup.pages = pages
  -- a row of buttons, one lit (w: one width for all, or e[3] each)
  local function choice(parent, x, y, list, get, set, w)
    local out = {}
    local bx = x
    for _, e in ipairs(list) do
      local bw = e[3] or w or 84
      local b = U.Button(parent, e[2], bw, 22, function() set(e[1]); TCF:PlaySound("click"); V:RefreshSetup() end)
      at(b, parent, bx, y)
      bx = bx + bw + 4
      out[#out + 1] = b
      b.val = e[1]
    end
    function out.Update() for _, b in ipairs(out) do if b.val == get() then b:LockHighlight() else b:UnlockHighlight() end end end
    return out
  end

  -- against the computer
  do
    local p = pages.cpu
    local head = U.Text(p, "GameFontNormal", "Pick a level", "LEFT"); at(head, p, 12, 2)
    p.rows = {}
    for i, lv in ipairs(AI.LEVELS) do
      local b = CreateFrame("Button", nil, p)
      b:SetSize(SIDE_W - 20, 25); at(b, p, 10, 20 + (i - 1) * 26)
      b.bg = b:CreateTexture(nil, "BACKGROUND"); b.bg:SetAllPoints(); b.bg:SetColorTexture(1, 1, 1, 0.05)
      b.sel = b:CreateTexture(nil, "BORDER"); b.sel:SetAllPoints(); b.sel:SetColorTexture(1, 0.8, 0.25, 0.28); b.sel:Hide()
      b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
      b.name = U.Text(b, "GameFontHighlight", string.format("%d   %s", i, lv.name), "LEFT"); at(b.name, b, 8, 6)
      b.rating = U.Text(b, "GameFontNormal", TCF.Commas(lv.rating), "RIGHT"); b.rating:SetWidth(70); at(b.rating, b, 150, 6)
      b.rec = U.Text(b, "GameFontDisableSmall", "", "RIGHT"); b.rec:SetWidth(150); at(b.rec, b, SIDE_W - 20 - 158, 7)
      b:SetScript("OnClick", function() TCF:ChessData().opts.level = i; TCF:PlaySound("click"); V:RefreshSetup() end)
      p.rows[i] = b
    end
    local y = 20 + 8 * 26 + 6
    local colL = U.Text(p, "GameFontNormal", "Colour", "LEFT"); at(colL, p, 12, y + 4)
    p.colors = choice(p, 80, y, { { "w", "White" }, { "b", "Black" }, { "r", "Random" } },
      function() return TCF:ChessData().opts.color end, function(v) TCF:ChessData().opts.color = v end)
    local rated = CreateFrame("CheckButton", nil, p, "UICheckButtonTemplate")
    rated:SetSize(24, 24); at(rated, p, 8, y + 28)
    rated:SetScript("OnClick", function(s) TCF:ChessData().opts.rated = s:GetChecked() and true or false; TCF:PlaySound("click"); V:RefreshSetup() end)
    p.rated = rated
    local ratedL = U.Text(p, "GameFontHighlight", "Rated game (no Undo or Hint)", "LEFT"); at(ratedL, p, 36, y + 33)
    p.ratingLine = U.Text(p, "GameFontNormal", "", "LEFT"); p.ratingLine:SetWidth(SIDE_W - 24); at(p.ratingLine, p, 12, y + 58)
    p.start = U.Button(p, "Start", 140, 28, function()
      local o = TCF:ChessData().opts
      local ok, err = TCF:ChessNewCpu(o.level, o.color, o.rated)
      if not ok then if err then TCF:Notice(err, "why") end; return end
      TCF:PlaySound("click")
      V.setupOpen = false; V.flipOverride = false; V:Deselect(); V:Refresh()
    end)
    at(p.start, p, 12, y + 80)
    if TCF.SkinMark then TCF:SkinMark(p.start, "primary") end   -- (look test: the main action, Skin.lua)
    p.resume = U.Button(p, "Back to your game", 170, 28, function()
      local ok, err = TCF:ChessResumeCpu()
      if not ok then if err then TCF:Notice(err, "why") end; return end
      V.setupOpen = false; V:Refresh()
    end)
    at(p.resume, p, 160, y + 80)
    p.note = U.Text(p, "GameFontDisableSmall", "Rated games change your Vs computer rating against the level's rating.", "LEFT")
    p.note:SetWidth(SIDE_W - 24); at(p.note, p, 12, y + 116)
  end

  -- against a player
  do
    local p = pages.player
    local head = U.Text(p, "GameFontNormal", "Challenge a player who has TapCatForever", "LEFT"); at(head, p, 12, 2)
    p.rows = {}
    for i = 1, 5 do
      local b = CreateFrame("Button", nil, p)
      b:SetSize(SIDE_W - 20, 23); at(b, p, 10, 20 + (i - 1) * 24)
      b.bg = b:CreateTexture(nil, "BACKGROUND"); b.bg:SetAllPoints(); b.bg:SetColorTexture(1, 1, 1, 0.05)
      b.sel = b:CreateTexture(nil, "BORDER"); b.sel:SetAllPoints(); b.sel:SetColorTexture(1, 0.8, 0.25, 0.28); b.sel:Hide()
      b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
      b.name = U.Text(b, "GameFontHighlight", "", "LEFT"); at(b.name, b, 8, 5)
      b.info = U.Text(b, "GameFontDisableSmall", "In your group", "RIGHT"); b.info:SetWidth(140); at(b.info, b, SIDE_W - 20 - 148, 6)
      b:SetScript("OnClick", function(s) V.pick = s.who; if V.nameBox then V.nameBox:SetText("") end; TCF:PlaySound("click"); V:RefreshSetup() end)
      p.rows[i] = b
    end
    p.none = U.Text(p, "GameFontDisable", "Nobody in your group has TapCatForever right now. Type a name below.", "LEFT")
    p.none:SetWidth(SIDE_W - 30); at(p.none, p, 14, 26)
    local y = 20 + 5 * 24 + 6
    local nl = U.Text(p, "GameFontNormal", "Or a name", "LEFT"); at(nl, p, 12, y + 5)
    local e = CreateFrame("EditBox", nil, p, "InputBoxTemplate")
    e:SetSize(200, 24); e:SetAutoFocus(false); at(e, p, 96, y)
    e:SetScript("OnEscapePressed", function(s) s:ClearFocus() end)
    e:SetScript("OnEnterPressed", function(s) s:ClearFocus() end)
    e:SetScript("OnTextChanged", function(s, user) if user then V.pick = nil; V:RefreshSetup() end end)
    if e.SetMaxLetters then e:SetMaxLetters(48) end
    V.nameBox = e
    local tl = U.Text(p, "GameFontNormal", "Time", "LEFT"); at(tl, p, 12, y + 34)
    p.tcs = choice(p, 80, y + 30, { { 0, "Untimed" }, { 15, "15 min" }, { 5, "5 min" } },
      function() return TCF:ChessData().opts.tc end, function(v) TCF:ChessData().opts.tc = v end)
    local cl = U.Text(p, "GameFontNormal", "Colour", "LEFT"); at(cl, p, 12, y + 62)
    p.colors = choice(p, 80, y + 58, { { "w", "White" }, { "b", "Black" }, { "r", "Random" } },
      function() return TCF:ChessData().opts.pcolor end, function(v) TCF:ChessData().opts.pcolor = v end)
    p.go = U.Button(p, "Challenge", 140, 28, function()
      local who = V.pick or (V.nameBox and V.nameBox:GetText()) or ""
      local o = TCF:ChessData().opts
      local ok, err = TCF:ChessChallenge(who, o.tc, o.pcolor)
      if not ok then if err then TCF:Notice(err, "why") end; return end
      TCF:PlaySound("click")
      V:RefreshSetup()
    end)
    at(p.go, p, 12, y + 90)
    p.withdraw = U.Button(p, "Withdraw", 100, 28, function() TCF:ChessWithdraw(); V:RefreshSetup() end)
    at(p.withdraw, p, 160, y + 90)
    p.state = U.Text(p, "GameFontHighlight", "", "LEFT"); p.state:SetWidth(SIDE_W - 24); at(p.state, p, 12, y + 124)
    p.accept = U.Button(p, "Accept", 90, 24, function()
      local ok, err = TCF:ChessAnswer(true)
      if err then TCF:Notice(err, "why") end
      if ok then V.setupOpen = false; V.flipOverride = false; V:Deselect() end
      V:Refresh()
    end)
    p.decline = U.Button(p, "Decline", 90, 24, function() TCF:ChessAnswer(false); V:Refresh() end)
    at(p.accept, p, 12, y + 164); at(p.decline, p, 108, y + 164)
    -- who may challenge you (your ignore list never can)
    local il = U.Text(p, "GameFontNormal", "Challenges from", "LEFT"); at(il, p, 12, y + 202)
    p.invites = choice(p, 122, y + 198, { { "all", "Everyone", 76 }, { "known", "Friends and guild", 118 }, { "off", "Nobody", 66 } },
      function() return TCF:ChessData().opts.invites end, function(v) TCF:ChessData().opts.invites = v end)
    if p.invites[2].HookScript then
      p.invites[2]:HookScript("OnEnter", function(b)
        if GameTooltip then GameTooltip:SetOwner(b, "ANCHOR_TOP"); GameTooltip:SetText("Players in your group, your friends and your guild"); GameTooltip:Show() end
      end)
      p.invites[2]:HookScript("OnLeave", function() if GameTooltip then GameTooltip:Hide() end end)
    end
    p.ratingLine = U.Text(p, "GameFontDisableSmall", "", "LEFT"); p.ratingLine:SetWidth(SIDE_W - 24); at(p.ratingLine, p, 12, FULL_H - 38 - 36)
  end

  -- the leaderboard: the two rating boards and one for each computer level (rows made once, filled by RefreshSetup)
  do
    local p = pages.ratings
    p.kinds = choice(p, 10, 2, { { "pvp", "Chess rating", 124 }, { "cpu", "Vs computer rating", 156 } },
      function() return TCF:ChessData().opts.board end, function(v) TCF:ChessData().opts.board = v end)
    local ll = U.Text(p, "GameFontNormal", "Level", "LEFT"); at(ll, p, 12, 32)
    local lv = {}
    for i = 1, #AI.LEVELS do lv[i] = { i, tostring(i), 38 } end
    p.levels = choice(p, 58, 28, lv, function() return TCF:ChessData().opts.board end, function(v) TCF:ChessData().opts.board = v end)
    for i, b in ipairs(p.levels) do
      if b.HookScript then
        b:HookScript("OnEnter", function(s)
          if GameTooltip then GameTooltip:SetOwner(s, "ANCHOR_TOP"); GameTooltip:SetText(string.format("Level %d, %s", i, AI.LEVELS[i].name)); GameTooltip:Show() end
        end)
        b:HookScript("OnLeave", function() if GameTooltip then GameTooltip:Hide() end end)
      end
    end
    p.title = U.Text(p, "GameFontNormal", "", "LEFT"); p.title:SetWidth(SIDE_W - 24); at(p.title, p, 12, 58)
    -- the columns: rank, name and four numbers (a rating board: rating, won, lost, drawn; a level: moves, time, wins)
    local COLS = { { 196, 58 }, { 258, 44 }, { 304, 40 }, { 346, 40 } }
    p.hd = { name = U.Text(p, "GameFontDisableSmall", "Player", "LEFT") }
    at(p.hd.name, p, 46, 78)
    for j, c in ipairs(COLS) do
      local h = U.Text(p, "GameFontDisableSmall", "", "RIGHT"); h:SetWidth(c[2]); at(h, p, c[1], 78)
      p.hd[j] = h
    end
    p.rows = {}
    local ROW_Y, ROW_H = 94, 19
    for i = 1, 11 do
      local r = {}
      local y = ROW_Y + (i - 1) * ROW_H + (i == 11 and 18 or 0)
      r.bg = p:CreateTexture(nil, "BACKGROUND"); r.bg:SetSize(SIDE_W - 20, ROW_H - 1); at(r.bg, p, 10, y - 3)
      r.bg:SetColorTexture(1, 1, 1, i % 2 == 0 and 0.04 or 0.08)
      r.rank = U.Text(p, "GameFontNormal", "", "RIGHT"); r.rank:SetWidth(26); at(r.rank, p, 12, y)
      r.name = U.Text(p, "GameFontHighlight", "", "LEFT"); r.name:SetWidth(148); at(r.name, p, 46, y)
      if r.name.SetWordWrap then r.name:SetWordWrap(false) end
      r.c = {}
      for j, c in ipairs(COLS) do
        local fs = U.Text(p, j == 1 and "GameFontNormal" or "GameFontHighlightSmall", "", "RIGHT"); fs:SetWidth(c[2]); at(fs, p, c[1], y + (j == 1 and 0 or 1))
        r.c[j] = fs
      end
      p.rows[i] = r
    end
    p.empty = U.Text(p, "GameFontDisable", "", "LEFT"); p.empty:SetWidth(SIDE_W - 40); at(p.empty, p, 20, ROW_Y)
    p.place = U.Text(p, "GameFontNormalSmall", "Your place", "LEFT"); at(p.place, p, 14, ROW_Y + 10 * ROW_H + 2)
    local below = ROW_Y + 11 * ROW_H + 18
    p.heard = U.Text(p, "GameFontDisableSmall", "", "LEFT"); p.heard:SetWidth(SIDE_W - 24); at(p.heard, p, 12, below + 6)
    p.stats1 = U.Text(p, "GameFontHighlightSmall", "", "LEFT"); p.stats1:SetWidth(SIDE_W - 24); at(p.stats1, p, 12, below + 24)
    p.stats2 = U.Text(p, "GameFontDisableSmall", "", "LEFT"); p.stats2:SetWidth(SIDE_W - 24); at(p.stats2, p, 12, below + 56)
    for _, fs in ipairs({ p.stats1, p.stats2 }) do if fs.SetWordWrap then fs:SetWordWrap(true) end end
  end
  setup:Hide()

  ---------------------------------------------------------------- where things are on the board
  function V:Flipped()
    local cur = self.cur
    local mine = cur and cur.color or "w"
    if cur and cur.kind == "self" then mine = "w" end
    local f = mine == "b"
    if self.flipOverride then f = not f end
    return f
  end
  function V:SqXY(name)
    local f, r = name:byte(1) - 96, name:byte(2) - 48
    if self.flip then return RIM + (8 - f) * SQ, RIM + (r - 1) * SQ end
    return RIM + (f - 1) * SQ, RIM + (8 - r) * SQ
  end
  function V:SqAt(x, y)
    local cx, cy = floor((x - RIM) / SQ), floor((y - RIM) / SQ)
    if cx < 0 or cx > 7 or cy < 0 or cy > 7 then return nil end
    local f, r
    if self.flip then f, r = 8 - cx, cy + 1 else f, r = cx + 1, 8 - cy end
    return string.char(96 + f) .. string.char(48 + r)
  end
  local function place(t, x, y, s)
    t:ClearAllPoints(); t:SetPoint("TOPLEFT", bf, "TOPLEFT", x - (s and (s - SQ) / 2 or 0), -(y - (s and (s - SQ) / 2 or 0)))
  end
  V.Place = place
  local function pieceTex(code)   -- "wK" -> "wk"
    return ART .. code:sub(1, 1) .. code:sub(2, 2):lower()
  end
  V.PieceTex = pieceTex

  -- the game on screen: the running one, else a fresh board
  function V:Game()
    local cur = CP.cur
    if cur and cur.g then return cur end
    self.idle = self.idle or { g = Chess.NewGame(), color = "w", kind = "idle", over = true, idle = true }
    return self.idle
  end

  ---------------------------------------------------------------- drawing the board
  function V:Render()
    local cur = self:Game()
    self.cur = cur
    self.flip = self:Flipped()
    local g = cur.g
    -- labels
    for i = 1, 8 do
      local fch = self.flip and string.char(96 + 9 - i) or string.char(96 + i)
      local rch = self.flip and tostring(i) or tostring(9 - i)
      local fl, rl = self.files[i], self.ranks[i]
      fl:SetText(fch); rl:SetText(rch)
      fl:ClearAllPoints(); fl:SetPoint("BOTTOMRIGHT", bf, "TOPLEFT", RIM + i * SQ - 3, -(RIM + 8 * SQ - 2))
      rl:ClearAllPoints(); rl:SetPoint("TOPLEFT", bf, "TOPLEFT", RIM + 3, -(RIM + (i - 1) * SQ + 3))
      -- dark text on the light squares, light text on the dark ones (a1 is dark)
      local fDark = (i % 2 == (self.flip and 0 or 1))   -- the bottom row: column i's square
      if fDark then fl:SetTextColor(0.96, 0.88, 0.74) else fl:SetTextColor(0.6, 0.4, 0.25) end
      local rDark = (i % 2 == 0)
      if rDark then rl:SetTextColor(0.96, 0.88, 0.74) else rl:SetTextColor(0.6, 0.4, 0.25) end
    end
    -- pieces
    local n = 0
    local hideSq = self.drag and self.sel or nil
    local slide = self.slide
    for r = 1, 8 do
      for f = 1, 8 do
        local name = string.char(96 + f) .. string.char(48 + r)
        local code = g:PieceAt(name)
        if code and name ~= hideSq and not (slide and slide.to == name) then
          n = n + 1
          local t = self.pieces[n]
          t:SetTexture(pieceTex(code))
          local x, y = self:SqXY(name)
          place(t, x, y)
          t:Show()
        end
      end
    end
    for i = n + 1, 32 do self.pieces[i]:Hide() end
    -- the last move, check, the hint
    local last = g:LastMove()
    if last and last.from then
      local x, y = self:SqXY(last.from); place(self.lastA, x, y); self.lastA:Show()
      x, y = self:SqXY(last.to); place(self.lastB, x, y); self.lastB:Show()
    else self.lastA:Hide(); self.lastB:Hide() end
    if g:InCheck() then
      local k = g:KingSquare(g:Turn())
      local x, y = self:SqXY(k); place(self.checkTex, x, y); self.checkTex:Show()
    else self.checkTex:Hide() end
    local h = cur.hint
    if h and not cur.over then
      local x, y = self:SqXY(h.from); place(self.hintA, x, y); self.hintA:Show()
      x, y = self:SqXY(h.to); place(self.hintB, x, y); self.hintB:Show()
    else self.hintA:Hide(); self.hintB:Hide() end
    -- the selected piece and where it can go
    local nd, nr = 0, 0
    if self.sel then
      local x, y = self:SqXY(self.sel); place(self.selTex, x, y); self.selTex:Show()
      for _, mv in ipairs(self.targets or {}) do
        if not self.seenTo or not self.seenTo[mv.to] then
          local tx, ty = self:SqXY(mv.to)
          if g:PieceAt(mv.to) or (g:PieceAt(self.sel) or ""):sub(2) == "P" and mv.to:sub(1, 1) ~= self.sel:sub(1, 1) then
            nr = nr + 1; local t = self.rings[nr]; if t then place(t, tx, ty); t:Show() end
          else
            nd = nd + 1; local t = self.dots[nd]; if t then place(t, tx, ty); t:Show() end
          end
        end
      end
    else self.selTex:Hide() end
    for i = nd + 1, #self.dots do self.dots[i]:Hide() end
    for i = nr + 1, #self.rings do self.rings[i]:Hide() end
    -- a sliding piece
    if slide then
      self.slideTex:SetTexture(pieceTex(slide.code)); self.slideTex:Show()
      self:SlideStep(0)
    else self.slideTex:Hide() end
  end

  function V:SlideStep(e)
    local s = self.slide
    if not s then return end
    s.t = s.t + e
    local p = min(1, s.t / SLIDE)
    p = 1 - (1 - p) ^ 3
    local x0, y0 = self:SqXY(s.from)
    local x1, y1 = self:SqXY(s.to)
    place(self.slideTex, x0 + (x1 - x0) * p, y0 + (y1 - y0) * p)
    if s.t >= SLIDE then self.slide = nil; self.slideTex:Hide(); self:Render() end
  end

  ---------------------------------------------------------------- input
  function V:CanMove()
    local cur = self.cur
    if not cur or cur.idle or cur.over or self.setupOpen and self.mode == "compact" then return false end
    return CP.MyTurn(cur) and not cur.thinking
  end
  function V:Deselect()
    self.sel, self.targets, self.drag, self.press = nil, nil, nil, nil
    self.promo:Hide(); self.promoFrom = nil
    self.dragTex:Hide()
  end
  function V:Select(sq)
    local cur = self.cur
    self.sel = sq
    self.targets = cur.g:LegalFrom(sq)
    self.seenTo = nil
    -- (a promotion has four moves to one square: one mark)
    local seen = {}
    local list = {}
    for _, mv in ipairs(self.targets) do if not seen[mv.to] then seen[mv.to] = true; list[#list + 1] = mv end end
    self.targets = list
  end
  local function ownPiece(cur, sq)
    local code = cur.g:PieceAt(sq)
    if not code then return false end
    local side = cur.g:Turn()
    if cur.kind ~= "self" and side ~= cur.color then return false end
    return code:sub(1, 1) == side
  end
  function V:Target(sq)
    for _, mv in ipairs(self.targets or {}) do if mv.to == sq then return mv end end
  end
  -- plays from -> to (asks which piece for a promotion); true when a move was made or the picker opened
  function V:TryMove(from, to)
    local cur = self.cur
    if not self:Target(to) then return false end
    if cur.g:IsPromotion(from, to) then
      self:OpenPromo(from, to)
      return true
    end
    return self:Play(from .. to)
  end
  function V:Play(uci)
    local cur = self.cur
    local code = cur.g:PieceAt(uci:sub(1, 2))
    local rec, why = TCF:ChessMove(uci)
    self:Deselect()
    if not rec then
      if why then TCF:Notice(why, "why") end
      self:Render()
      return false
    end
    self.slide = nil
    TCF:PlaySound(rec.capture and "loot" or "click")
    self:Refresh()
    return true
  end
  function V:Press(x, y, button)
    if button == "RightButton" then self:Deselect(); self:Render(); return end
    if self.promo:IsShown() then self:Deselect(); self:Render(); return end
    if self.slide then self.slide = nil end
    local sq = self:SqAt(x, y)
    if not sq or not self:CanMove() then self:Deselect(); self:Render(); return end
    local cur = self.cur
    if self.sel and self:Target(sq) then
      self:TryMove(self.sel, sq)
      return
    end
    if ownPiece(cur, sq) then
      local again = self.sel == sq
      self:Select(sq)
      self.press = { x = x, y = y, sq = sq, again = again }
      self:Render()
      return
    end
    self:Deselect(); self:Render()
  end
  function V:Move(x, y)
    local p = self.press
    if not p then return end
    if not self.drag and (abs(x - p.x) > DRAG_PX or abs(y - p.y) > DRAG_PX) then
      self.drag = true
      local code = self.cur.g:PieceAt(p.sq)
      if code then self.dragTex:SetTexture(pieceTex(code)) end
      self.dragTex:Show()
      self:Render()
    end
    if self.drag then place(self.dragTex, x - SQ / 2, y - SQ / 2, SQ * 1.1) end
  end
  function V:Release(x, y)
    local p = self.press
    self.press = nil
    if not p then return end
    if self.drag then
      self.drag = nil
      self.dragTex:Hide()
      local sq = self:SqAt(x, y)
      if sq and sq ~= p.sq and self:Target(sq) then self:TryMove(p.sq, sq); return end
      self:Render()
      return
    end
    -- a second click on the selected piece puts it down
    if p.again then self:Deselect(); self:Render() end
  end
  local function cursor()
    local cx, cy = GetCursorPosition()
    local es = bf.GetEffectiveScale and bf:GetEffectiveScale() or 1
    local l, t = bf:GetLeft(), bf:GetTop()
    if type(cx) ~= "number" or type(l) ~= "number" or type(t) ~= "number" or type(es) ~= "number" or es <= 0 then return nil end
    return cx / es - l, t - cy / es
  end
  V.Cursor = cursor
  hit:SetScript("OnMouseDown", function(_, button)
    local x, y = cursor()
    if x then V:Press(x, y, button) end
  end)
  hit:SetScript("OnMouseUp", function(_, button)
    if button == "RightButton" then return end
    local x, y = cursor()
    if x then V:Move(x, y); V:Release(x, y) else V.press = nil end
  end)

  -- the promotion picker: four pieces in a column over the target square, toward the board's middle
  function V:OpenPromo(from, to)
    local cur = self.cur
    local side = cur.g:Turn()
    self.promoFrom, self.promoTo = from, to
    for _, b in ipairs(self.promo.btns) do b.pic:SetTexture(ART .. side .. b.kind) end
    -- (black pieces on a light backing, white ones on the dark one, so both read clearly)
    if self.promo.SetBackdropColor then
      if side == "b" then self.promo:SetBackdropColor(0.86, 0.8, 0.68, 0.98) else self.promo:SetBackdropColor(0.1, 0.08, 0.12, 0.96) end
    end
    local x, y = self:SqXY(to)
    local down = y < BOARD / 2
    self.promo:ClearAllPoints()
    if down then self.promo:SetPoint("TOPLEFT", bf, "TOPLEFT", x - 4, -(y - 4))
    else self.promo:SetPoint("TOPLEFT", bf, "TOPLEFT", x - 4, -(y + SQ - SQ * 4 - 4)) end
    -- (the queen nearest the square)
    for i, b in ipairs(self.promo.btns) do
      local k = down and i or (5 - i)
      at(b, self.promo, 4, 4 + (k - 1) * SQ)
    end
    self.promo:Show()
    self:Render()
  end
  function V:Promote(kind)
    local from, to = self.promoFrom, self.promoTo
    self.promo:Hide()
    if not from then return end
    self:Play(from .. to .. kind)
  end

  ---------------------------------------------------------------- the side: players, clocks, status, moves
  local function setCaptured(c, list, colorOfPieces)
    local n = 0
    for i, k in ipairs(list or {}) do
      local t = c.capt[i]
      if not t then break end
      t:SetTexture(ART .. colorOfPieces .. k:lower())
      t:ClearAllPoints(); t:SetPoint("TOPLEFT", c, "TOPLEFT", c.captX + (i - 1) * (c.captS - 8), -c.captY)
      t:Show()
      n = i
    end
    for i = n + 1, #c.capt do c.capt[i]:Hide() end
    return n
  end
  local VAL = { p = 1, n = 3, b = 3, r = 5, q = 9 }
  local function material(list) local s = 0; for _, k in ipairs(list or {}) do s = s + (VAL[k:lower()] or 0) end; return s end

  -- names and rating lines for the two cards: me, opp (each { name, rating, side })
  function V:Players()
    local cur = self.cur
    local c = TCF:ChessData()
    local myName = (TCF.SelfName and TCF.SelfName()) or "You"
    local me = { name = myName, side = cur.color or "w" }
    local opp = { side = (cur.color == "b") and "w" or "b" }
    if cur.kind == "cpu" then
      local lv = AI.LEVELS[cur.level]
      opp.name = lv.name
      opp.rating = string.format("Level %d, rating %s", cur.level, TCF.Commas(lv.rating))
      if cur.rated then me.rating = "Vs computer rating " .. CP.RatingText(c.cpu.r, c.cpu.n)
      else me.rating = "Unrated game" .. ((cur.undos > 0 or cur.hints > 0) and string.format(" (%d Undo, %d Hint)", cur.undos, cur.hints) or "") end
    elseif cur.kind == "pvp" or cur.kind == "self" then
      opp.name = short(cur.opp)
      opp.rating = "Chess rating " .. CP.RatingText(cur.oppR, cur.oppN)
      me.rating = "Chess rating " .. CP.RatingText(cur.myR or c.pvp.r, cur.myN or c.pvp.n)
      if cur.kind == "self" then me.rating = me.rating .. " (test game)" end
    else
      opp.name = "No game yet"
      opp.rating = "Press New game to play"
      me.rating = "Chess rating " .. CP.RatingText(c.pvp.r, c.pvp.n)
    end
    return me, opp
  end

  -- the line under the opponent: whose move, check, the result
  function V:StatusText()
    local cur = self.cur
    if cur.idle then
      local d = CP.net
      if d and d.state == "asking" then return string.format("Waiting for %s to answer.", short(d.opp)) end
      local other = CP.ElsewhereText and CP.ElsewhereText()
      if other then return other end
      return "Play the computer or challenge a player in your group."
    end
    local g = cur.g
    if cur.over then
      local r = cur.result
      local how = CP.REASON_TEXT[cur.reason] or ""
      if r == "abort" then return cur.reason == "lost" and "The other player's addon no longer had this game, so it was called off." or "The game was aborted. No rating change." end
      if cur.reason == "gone" or cur.reason == "slow" then
        if r == "win" then return "You win " .. how .. "." end
        return cur.reason == "slow" and "You lose, as your move took more than 10 minutes." or "You lose, as you were away for 5 minutes."
      end
      if r == "draw" then return "Draw " .. how .. "." end
      if r == "win" then return "You win " .. how .. "." end
      return "You lose " .. how .. "."
    end
    local turn = g:Turn()
    local who
    if cur.kind == "self" then who = (turn == "w" and "White" or "Black") .. " to move"
    elseif turn == cur.color then who = "Your move"
    elseif cur.kind == "cpu" then who = AI.LEVELS[cur.level].name .. " is thinking"
    else who = short(cur.opp) .. "'s move" end
    if cur.hinting then who = "Looking for a hint" end
    if g:InCheck() then who = "Check. " .. who end
    if cur.kind == "pvp" then
      if cur.drawOffer == "opp" then return short(cur.opp) .. " offers a draw." end
      if cur.drawOffer == "me" then who = who .. ". You offered a draw" end
      local ok, how = CP.CanClaim(cur)
      if ok then
        if how == "abort" then return short(cur.opp) .. " hasn't moved. You can abort the game." end
        if how == "time" then return short(cur.opp) .. "'s clock ran out. Claim the win." end
        if how == "slow" then return short(cur.opp) .. " has taken 10 minutes over this move. You can claim the win." end
        return short(cur.opp) .. " has been away 5 minutes. You can claim the win."
      end
      if cur.oppLost and not CP.MyTurn(cur) then return who .. ". Their addon lost this game, so they may not answer." end
      if cur.resumeTries and not CP.MyTurn(cur) then who = who .. ". Waiting to hear from them" end
    end
    return who .. "."
  end

  function V:ResultText()
    local cur = self.cur
    if not cur.over or cur.idle then return nil end
    local r = cur.result
    local title = r == "win" and "You win" or r == "loss" and "You lose" or r == "draw" and "Draw" or "Game over"
    local sub = CP.REASON_TEXT[cur.reason] or ""
    if sub ~= "" then sub = sub:sub(1, 1):upper() .. sub:sub(2) end
    if r == "abort" then sub = "No rating change" end
    if cur.reason == "gone" or cur.reason == "slow" then
      if r == "loss" then sub = cur.reason == "slow" and "Your move took more than 10 minutes" or "You were away for 5 minutes" end
    end
    if cur.change then
      local c = TCF:ChessData()
      local mine = cur.change.me or cur.change
      local label = cur.kind == "cpu" and "Vs computer rating" or "Chess rating"
      local after = cur.kind == "cpu" and c.cpu.r or c.pvp.r
      if type(cur.change) == "number" then mine = cur.change end
      sub = string.format("%s. %s %s (%s%d)", sub, label, TCF.Commas(after), mine >= 0 and "+" or "", mine)
      if type(cur.change) == "table" and cur.kind ~= "cpu" then
        sub = sub .. string.format("\n%s %s%d", short(cur.opp), cur.change.opp >= 0 and "+" or "", cur.change.opp)
      end
    end
    if cur.best and cur.kind == "cpu" and TCF.ChessTimeText then
      local lv = AI.LEVELS[cur.level]
      sub = sub .. string.format("\nA new best against %s: %d moves in %s.", lv and lv.name or "the computer", cur.best.moves, TCF.ChessTimeText(cur.best.secs))
    end
    return title, sub
  end

  -- a card's clock (the text and colour change only when they need to)
  local function setClock(c, clock, active)
    if not clock then c.clock:Hide(); c.clockBg:Hide(); c.clockKey = nil; return end
    local text = clockText(clock)
    local tone = clock < 30 and 1 or active and 2 or 3
    if c.clockKey ~= text .. tone then
      c.clockKey = text .. tone
      c.clock:SetText(text)
      if tone == 1 then c.clock:SetTextColor(1, 0.4, 0.35) elseif tone == 2 then c.clock:SetTextColor(1, 0.95, 0.7) else c.clock:SetTextColor(0.75, 0.72, 0.66) end
    end
    c.clock:Show(); c.clockBg:Show()
  end
  local function fillCard(c, info, active, clock, capt, captColor, diff)
    c.name:SetText(info.name or "")
    c.rating:SetText(info.rating or "")
    c.turn:SetShown(active and true or false)
    setClock(c, clock, active)
    local n = setCaptured(c, capt, captColor)
    if diff and diff > 0 and n > 0 then
      c.plus:SetText("+" .. diff); c.plus:ClearAllPoints(); c.plus:SetPoint("TOPLEFT", c, "TOPLEFT", c.captX + n * (c.captS - 8) + 12, -(c.captY + floor(c.captS / 2) - 6)); c.plus:Show()
    else c.plus:Hide() end
  end

  function V:RefreshSide()
    local s = self.mode == "compact" and self.sideCompact or self.sideFull
    local cur = self.cur
    local g = cur.g
    local me, opp = self:Players()
    local turn = g:Turn()
    local wc, bc
    if (cur.kind == "pvp" or cur.kind == "self") and (cur.tc or 0) > 0 then wc, bc = CP.Clocks(cur) end
    local capt = g:Captured()
    local myCapt, oppCapt = capt[me.side], capt[opp.side]
    local mm, om = material(myCapt), material(oppCapt)
    -- (captured pieces are the other side's colour)
    fillCard(s.me, me, not cur.over and not cur.idle and turn == me.side, me.side == "w" and wc or bc, myCapt, opp.side, mm - om)
    fillCard(s.opp, opp, not cur.over and not cur.idle and turn == opp.side, opp.side == "w" and wc or bc, oppCapt, me.side, om - mm)
    if cur.kind == "self" then
      s.me.name:SetText(me.name .. " (White)"); s.opp.name:SetText(opp.name .. " (Black)")
    end
    s.status:SetText(self:StatusText())
    local offer = cur.kind == "pvp" and not cur.over and cur.drawOffer == "opp"
    s.yes:SetShown(offer); s.no:SetShown(offer)
    -- the moves, newest at the bottom (the wheel scrolls back)
    local sans = g:History()
    local white = (g:StartFEN() or ""):find(" w ", 1, true) ~= nil
    local num0 = tonumber((g:StartFEN() or ""):match("(%d+)%s*$")) or 1
    local list = {}
    local i = 1
    if not white and #sans > 0 then list[1] = { num0, "...", sans[1], 1 }; i = 2; num0 = num0 + 1 end
    while i <= #sans do
      list[#list + 1] = { num0, sans[i], sans[i + 1] or "", i }
      i, num0 = i + 2, num0 + 1
    end
    local nRows = #s.rows
    local maxOff = max(0, #list - nRows)
    if (self.rowsOff or 0) > maxOff then self.rowsOff = maxOff end
    local first = max(1, #list - nRows + 1 - (self.rowsOff or 0))
    for k, r in ipairs(s.rows) do
      local e = list[first + k - 1]
      if e then
        r.n:SetText(e[1] .. "."); r.w:SetText(e[2]); r.b:SetText(e[3])
        local lastIdx = #sans
        r.hl:ClearAllPoints()
        if e[4] == lastIdx and e[2] ~= "..." then r.hl:SetPoint("LEFT", r.w, "LEFT", -4, 0); r.hl:Show()
        elseif e[4] + 1 == lastIdx or (e[2] == "..." and lastIdx == 1) then r.hl:SetPoint("LEFT", r.b, "LEFT", -4, 0); r.hl:Show()
        else r.hl:Hide() end
      else r.n:SetText(""); r.w:SetText(""); r.b:SetText(""); r.hl:Hide() end
    end
    s.empty:SetText(#list == 0 and (cur.idle and "Moves show here." or "No moves yet.") or "")
    if s.foot then
      local c = TCF:ChessData()
      local t
      if cur.kind == "cpu" and not cur.over then t = cur.rated and "Rated: counts for your Vs computer rating. No Undo or Hint." or "Unrated: Undo and Hint are on."
      elseif cur.kind == "pvp" and not cur.over then t = ((cur.tc or 0) > 0 and string.format("%d minutes each. ", cur.tc) or "Untimed. ") .. "Rated: counts for your Chess rating."
      else t = string.format("Chess rating %s   Vs computer rating %s", CP.RatingText(c.pvp.r, c.pvp.n), CP.RatingText(c.cpu.r, c.cpu.n)) end
      s.foot:SetText(t)
    end
  end

  -- only the two clocks (ten times a second while a timed game runs)
  function V:RefreshClocks()
    local cur = self.cur
    if not cur or not cur.clock or (cur.tc or 0) <= 0 then return end
    local s = self.mode == "compact" and self.sideCompact or self.sideFull
    local wc, bc = CP.Clocks(cur)
    local mine = cur.color or "w"
    local theirs = mine == "w" and "b" or "w"
    local turn = cur.g:Turn()
    local live = not cur.over and not cur.idle
    setClock(s.me, mine == "w" and wc or bc, live and turn == mine)
    setClock(s.opp, theirs == "w" and wc or bc, live and turn == theirs)
  end

  -- which buttons show, in order
  function V:ButtonList()
    local cur = self.cur
    local out = {}
    local running = not cur.over and not cur.idle
    if cur.kind == "cpu" and running then
      out = cur.rated and { "new", "resign", "flip", "ratings" } or { "new", "resign", "undo", "hint", "flip", "ratings" }
    elseif (cur.kind == "pvp" or cur.kind == "self") and running then
      out = { "resign", "draw" }
      if cur.kind == "pvp" then
        local ok = CP.CanClaim(cur)
        if ok then out[#out + 1] = "claim" elseif cur.g:Ply() < CP.ABORT_PLIES then out[#out + 1] = "abort" end
      end
      out[#out + 1] = "flip"; out[#out + 1] = "ratings"
    else
      out = { "new", "flip", "ratings" }
      if CP.SavedCpu and CP.SavedCpu() and not (CP.net and CP.net.state == "play") then table.insert(out, 2, "resume") end
      if CP.Elsewhere and CP.Elsewhere() and cur.idle then table.insert(out, 2, "elsewhere") end
    end
    return out
  end
  function V:RefreshButtons()
    local bar = self.mode == "compact" and self.barCompact or self.barFull
    local other = self.mode == "compact" and self.barFull or self.barCompact
    other:Hide(); bar:Show()
    local cur = self.cur
    local list = self:ButtonList()
    local shown = {}
    for i, k in ipairs(list) do
      local b = bar.B[k]
      shown[k] = true
      b:ClearAllPoints()
      if bar.big then
        b:SetPoint("TOPLEFT", self.root, "TOPLEFT", 2 + (i - 1) * 145, -(COMPACT_BOARD + 22))
      else
        local col, row = (i - 1) % 4, floor((i - 1) / 4)
        b:SetPoint("TOPLEFT", self.root, "TOPLEFT", SIDE_X + col * 101, -(FULL_H - 76 + row * 28))
      end
      b:Show()
    end
    for k, b in pairs(bar.B) do if not shown[k] then b:Hide() end end
    local B = bar.B
    local running = not cur.over and not cur.idle
    enable(B.new, not running or (cur.kind == "cpu" and not (cur.rated and cur.g:Ply() >= 2)))
    enable(B.resign, running)
    if cur.kind == "pvp" or cur.kind == "self" then
      local offer = cur.drawOffer
      B.draw:SetText(offer == "opp" and "Accept draw" or offer == "me" and "Draw offered" or "Offer draw")
      enable(B.draw, running and offer ~= "me")
    end
    if cur.kind == "cpu" and not cur.rated then
      enable(B.undo, running and not cur.rated and cur.g:Ply() > 0 and not cur.hinting)
      enable(B.hint, running and not cur.rated and CP.MyTurn(cur) and not cur.thinking and not cur.hinting)
    end
    if B.claim:IsShown() then
      local _, how = CP.CanClaim(cur)
      B.claim:SetText(how == "abort" and "Abort game" or "Claim win")
    end
  end

  ---------------------------------------------------------------- the New game panel
  function V:OpenSetup(tab)
    self.setupOpen = true
    if tab then self.tab = tab end
    if self.tab ~= "cpu" and self.tab ~= "player" and self.tab ~= "ratings" then self.tab = "cpu" end
    self:Deselect()
    self:Refresh()
  end
  -- the group members whose cats show (they have the addon), at most 5
  local function friends()
    local out = {}
    if TCF.PartyMembers then
      local ok, list = pcall(TCF.PartyMembers, TCF)
      if ok and type(list) == "table" then
        for _, m in ipairs(list) do
          if not m.fake and type(m.name) == "string" and #out < 5 then out[#out + 1] = m end
        end
      end
    end
    return out
  end
  V.Friends = friends
  function V:RefreshSetup()
    local c = TCF:ChessData()
    local o = c.opts
    for k, b in pairs(setup.tabs) do if k == self.tab then b:LockHighlight() else b:UnlockHighlight() end end
    for k, p in pairs(setup.pages) do p:SetShown(k == self.tab) end
    local cur = CP.cur
    enable(self.setupClose, cur ~= nil)
    if self.tab == "cpu" then
      local p = setup.pages.cpu
      for i, b in ipairs(p.rows) do
        b.sel:SetShown(o.level == i)
        local l = c.levels[i]
        local parts = {}
        if l.w + l.l + l.d > 0 then parts[#parts + 1] = string.format("Won %s  Lost %s", TCF.Commas(l.w), TCF.Commas(l.l)) end
        if l.d > 0 then parts[#parts + 1] = string.format("Drawn %s", TCF.Commas(l.d)) end
        b.rec:SetText(table.concat(parts, "  "))
      end
      p.colors.Update()
      p.rated:SetChecked(o.rated)
      p.ratingLine:SetText(string.format("Vs computer rating %s, %s rated %s", CP.RatingText(c.cpu.r, c.cpu.n), TCF.Commas(c.cpu.n), c.cpu.n == 1 and "game" or "games"))
      local saved = CP.SavedCpu and CP.SavedCpu()
      p.resume:SetShown(saved ~= nil)
      if saved then p.resume:SetText("Back to " .. (AI.Level(saved.level)).name) end
      enable(p.start, not (CP.net and CP.net.state == "play"))
    elseif self.tab == "player" then
      local p = setup.pages.player
      local list = friends()
      for i, b in ipairs(p.rows) do
        local m = list[i]
        if m then
          b.who = m.sender or m.name
          b.name:SetText(short(m.name))
          b.sel:SetShown(self.pick ~= nil and CP.Base(self.pick) == CP.Base(b.who))
          b:Show()
        else b:Hide() end
      end
      p.none:SetShown(#list == 0)
      p.tcs.Update(); p.colors.Update(); p.invites.Update()
      local d = CP.net
      local asking = d and d.state == "asking"
      local invited = d and d.state == "invited"
      local playing = d and d.state == "play"
      local typed = self.nameBox and self.nameBox:GetText() or ""
      enable(p.go, not asking and not invited and not playing and (self.pick ~= nil or typed:find("%a%a") ~= nil))
      p.withdraw:SetShown(asking and true or false)
      p.accept:SetShown(invited and true or false); p.decline:SetShown(invited and true or false)
      local st = ""
      if asking then st = string.format("Waiting for %s to answer (%d s). Players without the newest TapCatForever won't answer.", short(d.opp), max(0, floor(d.expires - now())))
      elseif invited then st = inviteText(d):gsub("\n", ". ")
      elseif playing then st = "You have a game with " .. short(d.opp) .. " on the board."
      elseif d and d.over and not d.g then
        local r = d.result
        st = r == "declined" and (short(d.opp) .. " said no this time.") or r == "busy" and (short(d.opp) .. " is in another game.")
          or r == "noanswer" and (short(d.opp) .. " didn't answer. They may be away or need the newest TapCatForever.")
          or r == "expired" and "The challenge ran out." or r == "withdrawn" and "The challenge was called off."
          or r == "closed" and (short(d.opp) .. " isn't taking challenges right now.") or ""
      elseif CP.ElsewhereText and CP.ElsewhereText() then st = CP.ElsewhereText()
      end
      p.state:SetText(st)
      p.ratingLine:SetText(string.format("Chess rating %s, won %s, lost %s, drawn %s. Best %s. Every game against a player is rated.",
        CP.RatingText(c.pvp.r, c.pvp.n), TCF.Commas(c.pvp.w), TCF.Commas(c.pvp.l), TCF.Commas(c.pvp.d), TCF.Commas(c.pvp.best)))
    else
      self:RefreshBoard()
    end
  end

  -- "2:31", or "1:02:03" past an hour
  local function timeText(secs)
    secs = max(0, floor(secs or 0))
    if secs >= 3600 then return string.format("%d:%02d:%02d", floor(secs / 3600), floor(secs / 60) % 60, secs % 60) end
    return string.format("%d:%02d", floor(secs / 60), secs % 60)
  end
  TCF.ChessTimeText = timeText
  local function plural(n, one, many) return TCF.Commas(n) .. " " .. (n == 1 and one or many) end
  -- the leaderboard page: the board picked in opts.board
  function V:RefreshBoard()
    local c = TCF:ChessData()
    local p = setup.pages.ratings
    local kind = c.opts.board
    p.kinds.Update(); p.levels.Update()
    local rows, mine, heard, joined, total = {}, nil, 0, true, 0
    if TCF.LeaderboardChess then rows, mine, heard, joined, total = TCF:LeaderboardChess(kind) end
    local N = TCF.Commas
    local level = type(kind) == "number" and AI.LEVELS[kind]
    local cols
    if kind == "pvp" then p.title:SetText("Chess rating: the best on your realm"); cols = { "Rating", "Won", "Lost", "Drawn" }
    elseif kind == "cpu" then p.title:SetText("Vs computer rating: the best on your realm"); cols = { "Rating", "Won", "Lost", "Drawn" }
    else p.title:SetText(string.format("Level %d, %s: fewest moves to win", kind, level.name)); cols = { "Moves", "Time", "Wins", "" } end
    for j = 1, 4 do p.hd[j]:SetText(cols[j]) end
    local function cells(e)
      if level then return N(e.moves), timeText(e.secs), N(e.wins), "" end
      local function n(v) return v and N(v) or "" end
      return CP.RatingText(e.r, e.n), n(e.w), n(e.l), n(e.d)
    end
    local low = mine and (mine.rank or 0) > 10
    for i = 1, 11 do
      local r = p.rows[i]
      local e = (i <= 10 and rows[i]) or (i == 11 and low and mine) or nil
      if e then
        r.rank:SetText(tostring(e.rank or ""))
        r.name:SetText(e.name .. (e.self and " (you)" or ""))
        if e.self then r.name:SetTextColor(1, 0.85, 0.3) else r.name:SetTextColor(1, 1, 1) end
        local a, b2, c3, d4 = cells(e)
        r.c[1]:SetText(a); r.c[2]:SetText(b2); r.c[3]:SetText(c3); r.c[4]:SetText(d4)
        r.bg:Show()
      else
        r.rank:SetText(""); r.name:SetText("")
        for j = 1, 4 do r.c[j]:SetText("") end
        r.bg:SetShown(i <= 10)
      end
    end
    p.place:SetShown(low and true or false)
    local empty = ""
    if #rows == 0 then
      -- (not joined, the board only knows you)
      if level then empty = string.format(joined and "Nobody has beaten %s in a rated game yet." or "You haven't beaten %s in a rated game yet.", level.name)
      elseif kind == "pvp" then empty = (joined and "Nobody here yet. " or "") .. "Play a player to get a Chess rating."
      else empty = (joined and "Nobody here yet. " or "") .. "Play a rated game against the computer." end
    end
    p.empty:SetText(empty); p.empty:SetShown(empty ~= "")
    if not joined then p.heard:SetText("Join the realm leaderboard (the Leaderboard tab) to see other players here.")
    else p.heard:SetText(string.format("Heard from %s with chess numbers.", plural(heard, "player", "players"))) end
    if level then
      local l = c.levels[kind]
      local line = string.format("Your games against %s: won %s, lost %s, drawn %s.", level.name, N(l.w), N(l.l), N(l.d))
      if l.w + l.l + l.d == 0 then line = string.format("You haven't played %s yet.", level.name) end
      if l.fw > 0 and l.bm and l.bs then line = line .. string.format("\nBest rated win: %s in %s.", plural(l.bm, "move", "moves"), timeText(l.bs)) end
      p.stats1:SetText(line)
      p.stats2:SetText("Rated wins count here when played start to finish without a reload. The time is your own thinking time. Equal records share a place.")
    else
      local rec = kind == "cpu" and c.cpu or c.pvp
      local label = kind == "cpu" and "Vs computer rating" or "Chess rating"
      -- (a comma after the rating: a new one ends in "?")
      p.stats1:SetText(string.format("%s %s, rated games won %s, lost %s, drawn %s. Best %s.", label, CP.RatingText(rec.r, rec.n),
        N(rec.rw), N(rec.rl), N(rec.rd), N(rec.best)))
      p.stats2:SetText("Equal ratings share a place. A ? means fewer than 20 rated games.")
    end
  end

  ---------------------------------------------------------------- refresh and layout
  function V:Refresh()
    if not self.root:IsVisible() and not self.forceRefresh then return end
    local cur = self:Game()
    if self.cur ~= cur then self:Deselect(); self.rowsOff = 0; self.bannerClosed = nil end
    self.cur = cur
    -- no game at all, or an invite waiting: the panel opens by itself
    local d = CP.net
    if d and d.state == "invited" and not self.inviteSeen then self.inviteSeen = d; self.setupOpen = true; self.tab = "player" end
    if cur.idle and not self.setupOpen and not self.closedOnce then self.setupOpen = true end
    self:Render()
    self:RefreshSide()
    self:RefreshButtons()
    local title, sub = self:ResultText()
    if title and self.bannerClosed ~= cur and not self.setupOpen then
      self.banner.title:SetText(title); self.banner.sub:SetText(sub or "")
      local th = self.banner.sub.GetStringHeight and self.banner.sub:GetStringHeight()
      self.banner:SetHeight(max(84, 58 + ((type(th) == "number" and th > 0) and th or 16)))
      if cur.result == "win" then self.banner.title:SetTextColor(1, 0.85, 0.3) elseif cur.result == "loss" then self.banner.title:SetTextColor(1, 0.55, 0.5) else self.banner.title:SetTextColor(0.85, 0.85, 0.95) end
      self.banner:Show()
    else self.banner:Hide() end
    self.setup:SetShown(self.setupOpen and true or false)
    self.cover:SetShown((self.setupOpen and self.mode == "compact") and true or false)
    -- (the panel covers the side, which would show through it)
    local side = self.mode == "compact" and self.sideCompact or self.sideFull
    side:SetShown(not self.setupOpen)
    ;(self.mode == "compact" and self.sideFull or self.sideCompact):Hide()
    if self.setupOpen then self.barFull:Hide(); self.barCompact:Hide() end
    if self.setupOpen then self:RefreshSetup() end
    self:Ticking()
  end
  -- what the OnUpdate redraws: the clocks of a running timed game (fast), and once a second the side, the
  -- buttons and the challenge countdown (a game against a player: who is away, the claim)
  function V:Ticking()
    local cur = self.cur
    local running = cur and not cur.over and not cur.idle
    local timed = running and (cur.kind == "pvp" or cur.kind == "self") and (cur.tc or 0) > 0
    local d = CP.net
    local waiting = d and (d.state == "asking" or d.state == "invited")
    self.fast = timed and true or false
    self.tick = (timed or waiting or (running and cur.kind == "pvp")) and true or false
  end

  -- (1.9.3 merge) room: the box's height when it is shorter than the layout's (Party Games keeps a banner strip
  -- over it): the whole view is drawn smaller to fit it, from the box's top left (the board stays on the left edge,
  -- so nothing behind the page shows beside it). Clicks follow (cursor() reads the board's effective scale).
  function V:SetLayout(mode, room)
    mode = mode == "compact" and "compact" or "full"
    self.mode = mode
    local big = mode == "compact"
    local H = big and COMPACT_H or FULL_H
    local fit = (type(room) == "number" and room > 0 and room < H) and room / H or 1
    self.room, self.fit = room, fit
    root:ClearAllPoints(); root:SetScale(fit); root:SetSize(CW, H)
    root:SetPoint("TOPLEFT", self.box, "TOPLEFT", 0, 0)
    bf:SetScale(big and COMPACT_BOARD / BOARD or 1)
    at(bf, root, 0, 0)
    self.sideFull:SetShown(not big); self.sideCompact:SetShown(big)
    self.setup:ClearAllPoints()
    if big then
      -- the panel over the whole view, scaled up so its text reads on a phone-size window
      local s = 1.48
      self.setup:SetScale(s)
      -- (across the box, also when the view is drawn smaller to fit it: the box is CW / fit wide in the view's units)
      self.setup:SetPoint("TOPLEFT", root, "TOPLEFT", (CW / fit / s - SIDE_W) / 2, -((COMPACT_H / s - FULL_H) / 2))
    else
      self.setup:SetScale(1)
      self.setup:SetPoint("TOPLEFT", root, "TOPLEFT", SIDE_X, 0)
    end
    self.banner:SetScale(1)
    self:Deselect()
    self:Refresh()
  end

  -- one OnUpdate: slides, the dragged piece, clocks and the challenge countdown
  local acc, slow = 0, 0
  root:SetScript("OnUpdate", function(_, e)
    if V.slide then V:SlideStep(e) end
    if V.drag then local x, y = cursor(); if x then V:Move(x, y) end end
    if not V.tick then return end
    acc, slow = acc + e, slow + e
    if slow >= 1 then
      slow, acc = 0, 0
      V:RefreshSide()
      if V.setupOpen and V.tab == "player" then V:RefreshSetup() end
      if V.cur and V.cur.kind == "pvp" then V:RefreshButtons() end
      V:Ticking()
    elseif V.fast and acc >= 0.1 then
      acc = 0
      V:RefreshClocks()
    end
  end)
  root:SetScript("OnShow", function() V:Refresh() end)
  root:SetScript("OnHide", function() if V.drag then V.drag = nil; V.dragTex:Hide() end; V.press = nil end)

  V:SetLayout("full")
  return V
end

---------------------------------------------------------------- events from ChessPlay.lua
CP.OnChange = function(ev, a, b)
  updatePrompt()
  for _, v in ipairs(views) do
    if ev == "move" and type(a) == "table" and b ~= "me" and v.root:IsVisible() then
      -- the other side's move slides in
      v.slide = { from = a.from, to = a.to, t = 0, code = a.color .. (a.promo and a.promo:upper() or a.piece) }
      if v.sel then v:Deselect() end
    end
    if ev == "start" then v.setupOpen = false; v.flipOverride = false; v.bannerClosed = nil; v.closedOnce = true; v:Deselect() end
    if ev == "end" or ev == "sync" then v:Deselect() end
    if ev == "invite" then v.inviteSeen = nil end
    v:Refresh()
  end
end

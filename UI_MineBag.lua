-- TapCatForever: the Bag's Mine section (1.9.0, milestone M3). The Profession Bag (Bag.lua, UI_Professions.lua)
-- has a Mine tab for the goods dug in the mine and made at its camp: rows grouped Earth, Stone, Ore, Bars
-- and goods, and Gems, each with what it is used for and a Send to cat button (mine goods move to another
-- of the account's cats for free, MineCamp.lua). The camp's small picture sits beside them, with its
-- buildings and the next goal.
-- UI_Professions.lua calls TCF.UI.MineBagBuild(bagFrame, win) once while it builds the Bag, and
-- TCF.UI.MineBagRefresh(...) at the end of every Bag refresh; the grid of the other tabs hides while the
-- Mine tab shows. Everything is made once and reused.
local ADDON, TCF = ...
local floor, min, max, ceil = math.floor, math.min, math.max, math.ceil

TCF.UI = TCF.UI or {}
local MN = TCF.MINE

-- each row: the icon with its count, the name, Send, and the Used for line on up to two lines
local COLS, PER_COL = 2, 7
local ROW_W, ROW_H, COL_X = 186, 37, 190
local USE_X = 36
TCF.UI.MINE_BAG_USE_W = ROW_W - USE_X - 2   -- (the tests check every Used for line fits two lines of this)

local function setText(fs, t)
  t = t or ""
  if fs.shown ~= t then fs.shown = t; fs:SetText(t) end
end
local function short(n)
  n = floor(n or 0)
  if n < 1e4 then return TCF.Commas(n) end
  if n < 1e6 then return floor(n / 1000) .. "K" end
  return string.format("%.1fM", n / 1e6)
end
-- a good's name: dug ore keeps its "(dug)", since a Mining cat's Bag holds vein ore of the same name
local function matName(key)
  local m = TCF.MAT_BY_KEY[key]
  return m and m.name or tostring(key)
end
-- the "Used for" line of a mine good (the same lines the mine's first-time cards use); brief: the row's
-- two-line version
local function useLine(key, brief)
  local u = brief and MN.USES_SHORT[key] or MN.USES[key]
  if u then return "Used for: " .. u .. "." end
  local a = MN.ABOUT[key]
  return a or "Not used by anything yet."
end
TCF.UI.MineBagUseLine = useLine

local function row(parent, k)
  local U = TCF.UI
  local r = CreateFrame("Frame", nil, parent)
  r:SetSize(ROW_W, ROW_H - 1)
  r.bg = r:CreateTexture(nil, "BACKGROUND"); r.bg:SetAllPoints(); r.bg:SetColorTexture(1, 1, 1, k % 2 == 0 and 0.04 or 0.08)
  r.icon = r:CreateTexture(nil, "ARTWORK"); r.icon:SetSize(30, 30); r.icon:SetPoint("TOPLEFT", 2, -3); r.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  -- the count on the icon, as in the Bag's other tabs, so the name has room for "(dug)"
  r.count = U.Text(r, "NumberFontNormalSmall", "", "RIGHT"); r.count:SetPoint("BOTTOMRIGHT", r.icon, "BOTTOMRIGHT", 1, 0)
  r.name = U.Text(r, "GameFontHighlightSmall", "", "LEFT"); r.name:SetPoint("TOPLEFT", USE_X, -3); r.name:SetWidth(ROW_W - USE_X - 40)
  r.use = U.Text(r, "GameFontDisableSmall", "", "LEFT"); r.use:SetPoint("TOPLEFT", USE_X, -15); r.use:SetWidth(TCF.UI.MINE_BAG_USE_W)
  if r.use.SetFont then r.use:SetFont(STANDARD_TEXT_FONT or "Fonts\\FRIZQT__.TTF", 9, "") end
  if r.use.SetJustifyV then r.use:SetJustifyV("TOP") end
  if r.use.SetMaxLines then r.use:SetMaxLines(2) end
  for _, fs in ipairs({ r.name, r.count }) do if fs.SetWordWrap then fs:SetWordWrap(false) end end
  -- a group's heading uses the same row
  r.head = U.Text(r, "GameFontNormal", "", "LEFT"); r.head:SetPoint("BOTTOMLEFT", 2, 4)
  r.rule = r:CreateTexture(nil, "ARTWORK"); r.rule:SetColorTexture(1, 0.82, 0.3, 0.5); r.rule:SetHeight(1)
  r.rule:SetPoint("BOTTOMLEFT", 2, 2); r.rule:SetPoint("BOTTOMRIGHT", -2, 2)
  r.send = U.Button(r, "Send", 36, 15, function() TCF.UI.MineSendPick(r) end)
  r.send:SetPoint("TOPRIGHT", -1, -1)
  if r.send.SetNormalFontObject then r.send:SetNormalFontObject("GameFontNormalSmall"); r.send:SetHighlightFontObject("GameFontHighlightSmall") end
  r:EnableMouse(true)
  U.Tip(r, function(tt) TCF.UI.MineBagTip(tt, r) end)
  U.Tip(r.send, function(tt)
    tt:AddLine("Send to cat", 1, 0.82, 0)
    tt:AddLine("Moves this good to another of your cats for free, so that cat can use it at the camp.", 1, 1, 1, true)
  end)
  r:Hide()
  return r
end

function TCF.UI.MineBagBuild(bagFrame, win)
  local U = TCF.UI
  local mb = CreateFrame("Frame", nil, bagFrame)
  mb:SetPoint("TOPLEFT", 16, -92); mb:SetSize(508, 274)
  if mb.SetFrameLevel and bagFrame.GetFrameLevel and bagFrame:GetFrameLevel() then mb:SetFrameLevel(bagFrame:GetFrameLevel() + 2) end
  mb:Hide()
  mb.rows = {}
  for k = 1, COLS * PER_COL do
    local r = row(mb, k)
    local col, i = floor((k - 1) / PER_COL), (k - 1) % PER_COL
    r:SetPoint("TOPLEFT", col * COL_X, -i * ROW_H)
    mb.rows[k] = r
  end
  -- the camp beside the rows
  local pic = TCF.UI.MINE and TCF.UI.MINE.NewCampPicture and TCF.UI.MINE.NewCampPicture(mb, 124, 58, 4)
  if pic then
    pic.frame:SetPoint("TOPLEFT", 384, 0)
    pic.frame:SetScript("OnClick", function() TCF.UI.MineOpenCamp() end)
    U.Tip(pic.frame, function(tt)
      tt:AddLine("Your camp", 1, 0.82, 0)
      tt:AddLine("By the mine mouth. Click to go there.", 1, 1, 1, true)
    end)
  end
  mb.pic = pic
  mb.camp = U.Text(mb, "GameFontHighlightSmall", "", "LEFT"); mb.camp:SetPoint("TOPLEFT", 384, -64); mb.camp:SetWidth(124)
  mb.next = U.Text(mb, "GameFontNormalSmall", "", "LEFT"); mb.next:SetPoint("TOPLEFT", 384, -136); mb.next:SetWidth(124)
  mb.go = U.Button(mb, "Go to the camp", 124, 20, function() TCF.UI.MineOpenCamp() end); mb.go:SetPoint("TOPLEFT", 384, -184)
  mb.prev = U.Button(mb, "<", 26, 20, function() win.mineBagScroll = max(0, (win.mineBagScroll or 0) - 1); win:Refresh() end)
  mb.prev:SetPoint("TOPLEFT", 120, -PER_COL * ROW_H - 2)
  mb.pageText = U.Text(mb, "GameFontHighlightSmall", "", "CENTER"); mb.pageText:SetPoint("TOPLEFT", 148, -PER_COL * ROW_H - 6); mb.pageText:SetWidth(80)
  mb.nextBtn = U.Button(mb, ">", 26, 20, function() win.mineBagScroll = (win.mineBagScroll or 0) + 1; win:Refresh() end)
  mb.nextBtn:SetPoint("TOPLEFT", 230, -PER_COL * ROW_H - 2)
  -- the Send to cat picker
  local pk = CreateFrame("Frame", nil, bagFrame, U.BT)
  pk:SetSize(220, 176); pk:SetPoint("CENTER", bagFrame, "CENTER", 0, -10)
  if pk.SetFrameLevel and bagFrame.GetFrameLevel and bagFrame:GetFrameLevel() then pk:SetFrameLevel(bagFrame:GetFrameLevel() + 20) end
  if pk.SetBackdrop then pk:SetBackdrop(U.BACKDROP_PANEL); pk:SetBackdropColor(0.08, 0.06, 0.08, 0.98); pk:SetBackdropBorderColor(0.9, 0.7, 0.3, 1) end
  pk:EnableMouse(true)
  pk.title = U.Text(pk, "GameFontNormal", "", "LEFT"); pk.title:SetPoint("TOPLEFT", 10, -10); pk.title:SetWidth(200)
  pk.half = false
  pk.amount = U.Button(pk, "", 200, 18, function() pk.half = not pk.half; TCF.UI.MineSendRefresh() end)
  pk.amount:SetPoint("TOPLEFT", 10, -30)
  pk.cats = {}
  for i = 1, 8 do
    local b = U.Button(pk, "", 98, 20, function() TCF.UI.MineSendTo(i) end)
    b:SetPoint("TOPLEFT", 10 + ((i - 1) % 2) * 102, -54 - floor((i - 1) / 2) * 23)
    pk.cats[i] = b
  end
  pk.close = U.Button(pk, "Cancel", 80, 18, function() pk:Hide() end); pk.close:SetPoint("BOTTOM", 0, 8)
  pk:Hide()
  bagFrame.mineBag, bagFrame.minePick = mb, pk
  mb.bagFrame, mb.win = bagFrame, win
  TCF.UI.mineBag = mb
  if bagFrame.HookScript then bagFrame:HookScript("OnHide", function() pk:Hide() end) end
end

-- the Mine tab's rows: a heading for each group with goods in this cat's Bag, then its goods (made once, reused)
local LIST_KIND, LIST_KEY = {}, {}
local function buildList(mats)
  local n = 0
  for _, g in ipairs(MN.MAT_GROUPS) do
    local headAt = nil
    for _, m in ipairs(MN.MATS) do
      if m.group == g.key and floor(mats[m.key] or 0) >= 1 then
        if not headAt then n = n + 1; LIST_KIND[n], LIST_KEY[n] = "head", g.name; headAt = n end
        n = n + 1; LIST_KIND[n], LIST_KEY[n] = "mat", m.key
      end
    end
  end
  for i = n + 1, #LIST_KIND do LIST_KIND[i], LIST_KEY[i] = nil, nil end
  return n
end
TCF.UI.MineBagList = function(mats)
  local n = buildList(mats)
  local out = {}
  for i = 1, n do out[i] = { LIST_KIND[i], LIST_KEY[i] } end
  return out
end

function TCF.UI.MineBagRefresh(bagFrame, win, cells, bagPage, bagPrev, bagNext, bagNote)
  local mb = bagFrame.mineBag
  if not mb then return end
  if win.bagTab ~= "mine" then
    if mb:IsShown() then mb:Hide() end
    if bagFrame.minePick:IsShown() then bagFrame.minePick:Hide() end
    return
  end
  for _, c in ipairs(cells) do c:Hide() end
  bagPage:Hide(); bagPrev:Hide(); bagNext:Hide()
  mb:Show()
  local mats = TCF:ProfState().mats
  local n = buildList(mats)
  local per = COLS * PER_COL
  local pages = max(1, ceil(n / per))
  win.mineBagScroll = min(max(0, win.mineBagScroll or 0), pages - 1)
  local base = win.mineBagScroll * per
  for k, r in ipairs(mb.rows) do
    local i = base + k
    local kind, key = LIST_KIND[i], LIST_KEY[i]
    r.key = kind == "mat" and key or nil
    if not kind then r:Hide()
    elseif kind == "head" then
      r.bg:Hide(); r.icon:Hide(); r.name:Hide(); r.count:Hide(); r.use:Hide(); r.send:Hide()
      setText(r.head, key); r.head:Show(); r.rule:Show()
      r:Show()
    else
      local m = TCF.MAT_BY_KEY[key]
      r.bg:Show(); r.icon:Show(); r.name:Show(); r.count:Show(); r.use:Show(); r.send:Show()
      r.head:Hide(); r.rule:Hide()
      r.icon:SetTexture(TCF.Icon(m and m.icon or "INV_Misc_QuestionMark"))
      setText(r.name, matName(key))
      setText(r.count, short(mats[key]))
      setText(r.use, useLine(key, true))
      r:Show()
    end
  end
  local show = pages > 1
  mb.prev:SetShown(show); mb.nextBtn:SetShown(show); mb.pageText:SetShown(show)
  setText(mb.pageText, string.format("%d / %d", win.mineBagScroll + 1, pages))
  bagNote:SetText(n == 0 and "Nothing from the mine yet. Dig in the mine and its goods land here."
    or "Goods from the mine and its camp. Send moves a good to another of your cats for free.")
  -- the camp (a save with a camp level it doesn't have is repaired once, here or wherever it is read first)
  local sv = type(TCF.db.mine) == "table" and TCF:MineState() or nil
  if mb.pic then mb.pic:Refresh(sv or {}) end
  local lines = {}
  for _, b in ipairs(MN.CAMP) do
    local lv = MN.CampLevel(sv or {}, b.key)
    local l = lv > 0 and b.levels[lv]
    lines[#lines + 1] = b.name .. ": " .. (l and l.name or "not built")
  end
  setText(mb.camp, table.concat(lines, "\n"))
  local name = MN.NextGoal(sv or {})
  setText(mb.next, name and ("Next: " .. name) or "Everything is built.")
end

function TCF.UI.MineBagTip(tt, r)
  local key = r.key
  if not key then return end
  local m = TCF.MAT_BY_KEY[key]
  local n = floor(TCF:ProfState().mats[key] or 0)
  tt:AddLine(m and m.name or key, 1, 0.82, 0)
  tt:AddLine(string.format("In this cat's Bag: %s", TCF.Commas(n)), 1, 1, 1)
  tt:AddLine(useLine(key), 0.4, 1, 0.4, true)
  local uses = TCF:MatUses(key)
  if #uses > 0 then tt:AddLine("Recipes: " .. table.concat(uses, ", ", 1, min(5, #uses)), 0.8, 0.8, 0.8, true) end
  tt:AddLine("Send moves it to another of your cats for free.", 0.6, 0.8, 1, true)
end

function TCF.UI.MineOpenCamp()
  local UM = TCF.UI.MINE
  if not (UM and UM.Open) then return end
  local mb = TCF.UI.mineBag
  if mb and mb.bagFrame then mb.bagFrame:Hide() end
  if UM.Open() and UM.OpenCamp then UM.OpenCamp() end
  TCF:PlaySound("click")
end

---------------------------------------------------------------- Send to cat
local function otherCats()
  local list, n = TCF.UI.mineSendCats or {}, 0
  TCF.UI.mineSendCats = list
  for _, cl in ipairs(TCF.CLASSES or {}) do
    if cl.key ~= TCF.db.class and type(TCF.db.classData[cl.key]) == "table" and n < 8 then n = n + 1; list[n] = cl end
  end
  for i = n + 1, #list do list[i] = nil end
  return list, n
end
function TCF.UI.MineSendPick(r)
  local mb = TCF.UI.mineBag
  local pk = mb and mb.bagFrame.minePick
  if not (pk and r.key) then return end
  pk.key, pk.half = r.key, false
  pk:Show()
  TCF.UI.MineSendRefresh()
  TCF:PlaySound("click")
end
function TCF.UI.MineSendAmount()
  local mb = TCF.UI.mineBag
  local pk = mb.bagFrame.minePick
  local have = floor(TCF:ProfState().mats[pk.key] or 0)
  return pk.half and floor(have / 2) or have, have
end
function TCF.UI.MineSendRefresh()
  local mb = TCF.UI.mineBag
  local pk = mb.bagFrame.minePick
  local n, have = TCF.UI.MineSendAmount()
  setText(pk.title, "Send " .. matName(pk.key) .. " to:")
  pk.amount:SetText(pk.half and string.format("Half: %s (click for all)", TCF.Commas(n)) or string.format("All: %s (click for half)", TCF.Commas(have)))
  local list, k = otherCats()
  for i, b in ipairs(pk.cats) do
    local cl = list[i]
    if cl then
      local cd = TCF.db.classData[cl.key]
      b:SetText(string.format("%s %d", cl.name, tonumber(cd.level) or 1))
      b:SetEnabled(n > 0)
      b:Show()
    else b:Hide() end
  end
end
function TCF.UI.MineSendTo(i)
  local mb = TCF.UI.mineBag
  local pk = mb.bagFrame.minePick
  local cl = (TCF.UI.mineSendCats or {})[i]
  if not cl then return end
  local n = TCF.UI.MineSendAmount()
  TCF:MineSendToCat(cl.key, pk.key, n)
  pk:Hide()
  TCF:PlaySound("click")
  if mb.win and mb.win.Refresh then mb.win:Refresh() end
end

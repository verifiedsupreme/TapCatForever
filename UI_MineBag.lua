-- TapCatForever: the Bag's Mine section (1.9.0, milestones M3 and M4). The Profession Bag (Bag.lua, UI_Professions.lua)
-- has a Mine tab for the goods dug in the mine and made at its camp: rows grouped Earth, Stone, Ore, Bars
-- and goods, and Gems, each with what it is used for and a Send to cat button (mine goods move to another
-- of the account's cats for free, MineCamp.lua). The camp's small picture sits beside them, with its
-- buildings and the next goal.
-- UI_Professions.lua calls TCF.UI.MineBagBuild(bagFrame, win) once while it builds the Bag, and
-- TCF.UI.MineBagRefresh(...) at the end of every Bag refresh; the grid of the other tabs hides while the
-- Mine tab shows. Everything is made once and reused.
-- (M4) Selling (MineTrade.lua): a click on a row opens the sale card (Keep N, then Sell), and Sell leftovers
-- under the camp sells what nothing in the game asks for now. Prices are seconds of this cat's income.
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
-- (final review) a row's name in its 110 px: a Deep's ore leaves out "(dug)" (no vein ore shares its name; the
-- tooltip keeps the whole name), so "Crystalline Ore III" fits
local function rowName(key)
  local m = TCF.MAT_BY_KEY[key]
  if m and m.dug == "deep" then return (m.name:gsub(" %(dug%)$", "")) end
  return matName(key)
end
TCF.UI.MineBagRowName = rowName
-- (final review) a Deep's heading in the row's 182 px of GameFontNormal (about 6.7 px a letter): its title when it
-- fits ("- Deep 3: Titan Vaults"), else its short name ("+ Deep 7, done"); the tooltip has the whole title
TCF.UI.MINE_BAG_HEAD_CHARS = 27
function TCF.UI.MineBagDeepHead(k, open, done)
  local mark, tail = open and "- " or "+ ", done and ", done" or ""
  local t = mark .. MN.LayerTitle(MN.NAMED + k) .. tail
  if #t <= TCF.UI.MINE_BAG_HEAD_CHARS then return t end
  return mark .. "Deep " .. k .. tail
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
  r.head = U.Text(r, "GameFontNormal", "", "LEFT"); r.head:SetPoint("BOTTOMLEFT", 2, 4); r.head:SetWidth(ROW_W - 4)
  if r.head.SetWordWrap then r.head:SetWordWrap(false) end
  r.rule = r:CreateTexture(nil, "ARTWORK"); r.rule:SetColorTexture(1, 0.82, 0.3, 0.5); r.rule:SetHeight(1)
  r.rule:SetPoint("BOTTOMLEFT", 2, 2); r.rule:SetPoint("BOTTOMRIGHT", -2, 2)
  r.send = U.Button(r, "Send", 36, 15, function() TCF.UI.MineSendPick(r) end)
  r.send:SetPoint("TOPRIGHT", -1, -1)
  if r.send.SetNormalFontObject then r.send:SetNormalFontObject("GameFontNormalSmall"); r.send:SetHighlightFontObject("GameFontHighlightSmall") end
  r:EnableMouse(true)
  U.Tip(r, function(tt) TCF.UI.MineBagTip(tt, r) end)
  -- (M4) a click on the row opens its sale card; (v2, step 5) a click on a Deep's heading folds or opens it
  r:SetScript("OnMouseUp", function(_, button)
    if button == "RightButton" then return end
    if r.deepHead then TCF.UI.MineBagFold(r.deepHead)
    elseif r.key then TCF.UI.MineSellOpen(r.key) end
  end)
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
  -- (final review) under the camp list, however many lines it takes (the Deep Anvil and the Assay Office add one or two)
  mb.next = U.Text(mb, "GameFontNormalSmall", "", "LEFT"); mb.next:SetPoint("TOPLEFT", mb.camp, "BOTTOMLEFT", 0, -4); mb.next:SetWidth(124)
  mb.go = U.Button(mb, "Go to the camp", 124, 20, function() TCF.UI.MineOpenCamp() end); mb.go:SetPoint("TOPLEFT", 384, -184)
  -- (M4) Sell leftovers: everything nothing in the game asks for now
  mb.left = U.Button(mb, "Sell leftovers", 124, 20, function() TCF.UI.MineSellOpen(nil) end); mb.left:SetPoint("TOPLEFT", 384, -212)
  U.Tip(mb.left, function(tt)
    tt:AddLine("Sell leftovers", 1, 0.82, 0)
    tt:AddLine("Sells the mine goods in this cat's Bag that nothing asks for now. It keeps what your camp's builds, picks, upgrades and new decor, your mine quests, Commissions and work orders still need, the goods that make them, enough for one of each recipe and dish that uses mine goods, your lamps, your Mortar, Glazed Tile and Potting Soil, and each good's Keep amount.", 1, 1, 1, true)
    tt:AddLine("Goods sell for a few seconds of this cat's income each, so they are worth more as your business grows.", 0.6, 0.8, 1, true)
  end)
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
  -- (M4) the sale card: one good with its Keep amount, or the leftovers
  local sc = CreateFrame("Frame", nil, bagFrame, U.BT)
  sc:SetSize(250, 176); sc:SetPoint("CENTER", bagFrame, "CENTER", 0, -10)
  if sc.SetFrameLevel and bagFrame.GetFrameLevel and bagFrame:GetFrameLevel() then sc:SetFrameLevel(bagFrame:GetFrameLevel() + 20) end
  if sc.SetBackdrop then sc:SetBackdrop(U.BACKDROP_PANEL); sc:SetBackdropColor(0.08, 0.06, 0.08, 0.98); sc:SetBackdropBorderColor(0.9, 0.7, 0.3, 1) end
  sc:EnableMouse(true)
  sc.title = U.Text(sc, "GameFontNormal", "", "LEFT"); sc.title:SetPoint("TOPLEFT", 10, -10); sc.title:SetWidth(230)
  sc.have = U.Text(sc, "GameFontHighlightSmall", "", "LEFT"); sc.have:SetPoint("TOPLEFT", 10, -30); sc.have:SetWidth(230)
  sc.keepLabel = U.Text(sc, "GameFontHighlightSmall", "", "LEFT"); sc.keepLabel:SetPoint("TOPLEFT", 10, -52); sc.keepLabel:SetWidth(130)
  sc.less = U.Button(sc, "-", 24, 18, function() TCF.UI.MineKeepStep(-1) end); sc.less:SetPoint("TOPLEFT", 150, -50)
  sc.more = U.Button(sc, "+", 24, 18, function() TCF.UI.MineKeepStep(1) end); sc.more:SetPoint("TOPLEFT", 178, -50)
  sc.none = U.Button(sc, "0", 26, 18, function() TCF.UI.MineKeepStep(0) end); sc.none:SetPoint("TOPLEFT", 206, -50)
  U.Tip(sc.none, function(tt) tt:AddLine("Keep none", 1, 0.82, 0) end)
  sc.text = U.Text(sc, "GameFontHighlightSmall", "", "LEFT"); sc.text:SetPoint("TOPLEFT", 10, -76); sc.text:SetWidth(230)
  if sc.text.SetJustifyV then sc.text:SetJustifyV("TOP") end
  sc.sell = U.Button(sc, "Sell", 100, 20, function() TCF.UI.MineSellDo() end); sc.sell:SetPoint("BOTTOMLEFT", 16, 10)
  sc.cancel = U.Button(sc, "Cancel", 100, 20, function() sc:Hide() end); sc.cancel:SetPoint("BOTTOMRIGHT", -16, 10)
  sc:Hide()
  bagFrame.mineSell = sc
  bagFrame.mineBag, bagFrame.minePick = mb, pk
  mb.bagFrame, mb.win = bagFrame, win
  TCF.UI.mineBag = mb
  if bagFrame.HookScript then bagFrame:HookScript("OnHide", function() pk:Hide(); sc:Hide() end) end
end

-- the Mine tab's rows: a heading for each group with goods in this cat's Bag, then its goods (made once, reused).
-- (v2, step 5) Then each Deep's own goods under one heading of their own ("Deep 6: Obsidian Deeps II"); a Deep that
-- is done (MN.DeepFinished: nothing asks for its goods any more, Sell leftovers clears them) is folded to its
-- heading until clicked. LIST_DEEP: the Deep a heading folds.
local LIST_KIND, LIST_KEY, LIST_DEEP = {}, {}, {}
TCF.UI.mineBagOpen = TCF.UI.mineBagOpen or {}
-- whether Deep k's rows show: a done Deep folded unless opened, any other open unless folded
function TCF.UI.MineBagDeepOpen(k, sv)
  local o = TCF.UI.mineBagOpen[k]
  if o ~= nil then return o end
  return not (sv and MN.DeepFinished and MN.DeepFinished(sv, k))
end
function TCF.UI.MineBagFold(k)
  local sv = type(TCF.db.mine) == "table" and TCF.db.mine or nil
  TCF.UI.mineBagOpen[k] = not TCF.UI.MineBagDeepOpen(k, sv)
  TCF:PlaySound("click")
  local mb = TCF.UI.mineBag
  if mb and mb.win and mb.win.Refresh then mb.win:Refresh() end
end
local function buildList(mats)
  local n = 0
  for _, g in ipairs(MN.MAT_GROUPS) do
    local headAt = nil
    for _, m in ipairs(MN.MATS) do
      if m.group == g.key and floor(mats[m.key] or 0) >= 1 then
        if not headAt then n = n + 1; LIST_KIND[n], LIST_KEY[n], LIST_DEEP[n] = "head", g.name, nil; headAt = n end
        n = n + 1; LIST_KIND[n], LIST_KEY[n], LIST_DEEP[n] = "mat", m.key, nil
      end
    end
  end
  local sv = type(TCF.db.mine) == "table" and TCF.db.mine or nil
  local keys, nd = TCF:MineDeepKeys(mats)
  local at = nil
  for i = 1, nd do
    local key = keys[i]
    local k = MN.DeepOf(key)
    local open = TCF.UI.MineBagDeepOpen(k, sv)
    if k ~= at then
      at = k
      n = n + 1
      LIST_KIND[n], LIST_KEY[n], LIST_DEEP[n] = "head", TCF.UI.MineBagDeepHead(k, open, sv and MN.DeepFinished(sv, k)), k
    end
    if open then n = n + 1; LIST_KIND[n], LIST_KEY[n], LIST_DEEP[n] = "mat", key, nil end
  end
  for i = n + 1, #LIST_KIND do LIST_KIND[i], LIST_KEY[i], LIST_DEEP[i] = nil, nil, nil end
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
    if bagFrame.mineSell and bagFrame.mineSell:IsShown() then bagFrame.mineSell:Hide() end
    return
  end
  for _, c in ipairs(cells) do c:Hide() end
  bagPage:Hide(); bagPrev:Hide(); bagNext:Hide()
  mb:Show()
  -- (M5) the Bag's Mine tab seen once the Miner's Pick is made: the hint that points here is done. Opened
  -- before the pick, it doesn't count, so the hint still comes (design 9.6).
  local sv = TCF.db and TCF.db.mine
  if type(sv) == "table" and not (type(sv.tips) == "table" and sv.tips.bag)
    and (tonumber(type(sv.up) == "table" and sv.up.pick) or 1) >= 2 then
    if type(sv.tips) ~= "table" then sv.tips = {} end
    sv.tips.bag = true
  end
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
    r.deepHead = kind == "head" and LIST_DEEP[i] or nil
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
      setText(r.name, rowName(key))
      setText(r.count, short(mats[key]))
      setText(r.use, useLine(key, true))
      r:Show()
    end
  end
  local show = pages > 1
  mb.prev:SetShown(show); mb.nextBtn:SetShown(show); mb.pageText:SetShown(show)
  setText(mb.pageText, string.format("%d / %d", win.mineBagScroll + 1, pages))
  bagNote:SetText(n == 0 and "Nothing from the mine yet. Dig in the mine and its goods land here."
    or "Goods from the mine and its camp. Click a good to sell it. Send moves it to another of your cats for free.")
  mb.left:SetEnabled(n > 0)
  if bagFrame.mineSell and bagFrame.mineSell:IsShown() then TCF.UI.MineSellRefresh() end
  -- the camp (a save with a camp level it doesn't have is repaired once, here or wherever it is read first)
  local sv = type(TCF.db.mine) == "table" and TCF:MineState() or nil
  if mb.pic then mb.pic:Refresh(sv or {}) end
  local lines = {}
  local late = {}
  for _, b in ipairs(MN.CAMP) do
    local lv = MN.CampLevel(sv or {}, b.key)
    local l = lv > 0 and b.levels[lv]
    -- (v2, step 6) the Deep Anvil and the Assay Office share one short line, once one of them stands
    if b.late then
      if lv > 0 then late[#late + 1] = #b.levels > 1 and (b.name .. " " .. lv) or b.name end
    else
      -- (final review) "Mason's Bench: level 2", not "Mason's Bench: Mason's Bench, level 2" (one line, not two)
      local ln = l and l.name or "not built"
      if ln:sub(1, #b.name + 2) == b.name .. ", " then ln = ln:sub(#b.name + 3) end
      lines[#lines + 1] = b.name .. ": " .. ln
    end
  end
  if #late > 0 then lines[#lines + 1] = table.concat(late, ", ") end
  setText(mb.camp, table.concat(lines, "\n"))
  local name = MN.NextGoal(sv or {})
  setText(mb.next, name and ("Next: " .. name) or "Everything is built.")
end

function TCF.UI.MineBagTip(tt, r)
  local key = r.key
  if r.deepHead then
    local k = r.deepHead
    tt:AddLine(MN.LayerTitle(MN.NAMED + k), 1, 0.82, 0)
    tt:AddLine("The goods of this Deep. Click to fold them under this heading or to show them again.", 1, 1, 1, true)
    local sv = type(TCF.db.mine) == "table" and TCF.db.mine or nil
    if sv and MN.DeepFinished(sv, k) then tt:AddLine("Your pick is past this Deep, so nothing asks for its goods now. Sell leftovers sells them.", 0.8, 0.8, 0.8, true) end
    return
  end
  if not key then return end
  local m = TCF.MAT_BY_KEY[key]
  local n = floor(TCF:ProfState().mats[key] or 0)
  tt:AddLine(m and m.name or key, 1, 0.82, 0)
  tt:AddLine(string.format("In this cat's Bag: %s", TCF.Commas(n)), 1, 1, 1)
  tt:AddLine(useLine(key), 0.4, 1, 0.4, true)
  local uses = TCF:MatUses(key)
  if #uses > 0 then tt:AddLine("Recipes: " .. table.concat(uses, ", ", 1, min(5, #uses)), 0.8, 0.8, 0.8, true) end
  -- (M4) what it sells for, and the row's Keep amount
  local each = TCF.UI.MineSellPreview(key, 1)
  tt:AddLine(string.format("Sells for %s Trade Gold each (about %s seconds of this cat's income).", TCF.GoldStr(each, 10), TCF.UI.MineSecsText(MN.SellSecs(key, TCF:MineSellPick()))), 1, 0.82, 0.3, true)
  -- (v2 review) a good from deeper than the pick is made for: its full price waits for that pick
  local waits = TCF.UI.MineSellWaitPick(key)
  if waits then tt:AddLine(string.format("It sells for more once you make the %s.", waits.name), 1, 0.82, 0.3, true) end
  -- (v2) a dug good's layer: deeper layers' goods sell for more
  local L = MN.MAT[key] and MN.MAT[key].secs and MN.GoodLayer and MN.GoodLayer(key)
  if L and MN.Layer(L) then tt:AddLine(string.format("Mostly found in %s. Goods from deeper layers sell for more.", MN.LayerInText(L)), 0.8, 0.8, 0.8, true) end
  -- (v2, step 5) a Deep's own good that nothing asks for any more
  local dk = MN.DeepOf(key)
  local sv = type(TCF.db.mine) == "table" and TCF.db.mine or nil
  if dk and sv and MN.DeepFinished(sv, dk) then tt:AddLine("Your pick is past this Deep: nothing asks for its goods now, and Sell leftovers sells them.", 0.8, 0.8, 0.8, true) end
  local keep = TCF:MineKeep(key)
  if keep then tt:AddLine(string.format("Keep: %s. Selling leaves that many in the Bag.", TCF.Commas(keep)), 0.8, 0.8, 0.8, true) end
  tt:AddLine("Click to sell. Send moves it to another of your cats for free.", 0.6, 0.8, 1, true)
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

---------------------------------------------------------------- selling (M4, MineTrade.lua)
-- what n of a good brings now, with this cat's Renown, Monument and Hall of Renown as TCF:EarnGold adds them (once)
function TCF.UI.MineSellPreview(key, n)
  return TCF:MineSellValue(key, n) * TCF:MineSellMult()
end
-- (v2 review) the pick whose making brings a good's full price, while the account's pick sells it for less
function TCF.UI.MineSellWaitPick(key)
  if MN.SellSecs(key, TCF:MineSellPick()) >= MN.SellSecs(key) then return nil end
  local _, pick = MN.SellFullPick(key)
  return pick
end
-- "0.5", "2", "1.25"
function TCF.UI.MineSecsText(v)
  v = tonumber(v) or 0
  if v >= 10 or math.abs(v - floor(v + 0.5)) < 0.005 then return TCF.Commas(floor(v + 0.5)) end
  return (string.format("%.2f", v):gsub("0+$", ""):gsub("%.$", ""))
end
-- the Keep amounts the - and + buttons step through
TCF.UI.MINE_KEEP_STEPS = { 0, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000 }
local function card()
  local mb = TCF.UI.mineBag
  return mb and mb.bagFrame and mb.bagFrame.mineSell
end
-- opens the sale card for a good (key), or for the leftovers (nil)
function TCF.UI.MineSellOpen(key)
  local sc = card()
  if not sc then return end
  local mb = TCF.UI.mineBag
  if mb.bagFrame.minePick then mb.bagFrame.minePick:Hide() end
  sc.key = key
  sc:Show()
  TCF.UI.MineSellRefresh()
  TCF:PlaySound("click")
end
function TCF.UI.MineKeepStep(dir)
  local sc = card()
  if not (sc and sc.key) then return end
  local cur = TCF:MineKeep(sc.key) or 0
  local steps, nxt = TCF.UI.MINE_KEEP_STEPS, 0
  if dir > 0 then
    nxt = steps[#steps]
    for _, v in ipairs(steps) do if v > cur then nxt = v; break end end
  elseif dir < 0 then
    for _, v in ipairs(steps) do if v < cur then nxt = v end end
  end
  TCF:MineSetKeep(sc.key, nxt)
  TCF.UI.MineSellRefresh()
  TCF:PlaySound("click")
end
function TCF.UI.MineSellRefresh()
  local sc = card()
  if not (sc and sc:IsShown()) then return end
  local key = sc.key
  local mats = TCF:ProfState().mats
  if key then
    local have = floor(mats[key] or 0)
    local keep = TCF:MineKeep(key) or 0
    local n = max(0, have - keep)
    setText(sc.title, "Sell " .. matName(key))
    setText(sc.have, string.format("In this cat's Bag: %s", TCF.Commas(have)))
    setText(sc.keepLabel, string.format("Keep: %s", TCF.Commas(keep)))
    for _, b in ipairs({ sc.keepLabel, sc.less, sc.more, sc.none }) do b:Show() end
    local waits = TCF.UI.MineSellWaitPick(key)
    setText(sc.text, n > 0 and (string.format("Sells %s for about %s Trade Gold.", TCF.Commas(n), TCF.GoldStr(TCF.UI.MineSellPreview(key, n), 10))
      .. (waits and string.format(" They sell for more once you make the %s.", waits.name) or ""))
      or "Nothing to sell: the Bag holds no more than you keep.")
    sc.sell:SetText(n > 0 and ("Sell " .. TCF.Commas(n)) or "Sell")
    sc.sell:SetEnabled(n > 0)
  else
    local n, g = TCF:MineLeftoverPreview()
    local mult = TCF:MineSellMult()
    setText(sc.title, "Sell leftovers")
    setText(sc.have, "Goods nothing in the game asks for now.")
    for _, b in ipairs({ sc.keepLabel, sc.less, sc.more, sc.none }) do b:Hide() end
    setText(sc.text, n > 0 and string.format("Sells %s goods for about %s Trade Gold. What your camp, quests, Commissions and work orders still need stays, with enough for one of each recipe, your lamps, Keep amounts and goods that sell for more with a better pick.",
      TCF.Commas(n), TCF.GoldStr(g * mult, 10)) or "Nothing to sell: your camp, quests, orders and recipes still need everything here, or you keep it.")
    sc.sell:SetText("Sell")
    sc.sell:SetEnabled(n > 0)
  end
end
function TCF.UI.MineSellDo()
  local sc = card()
  if not sc then return end
  if sc.key then TCF:MineSellGood(sc.key) else TCF:MineSellLeftovers() end
  sc:Hide()
  local mb = TCF.UI.mineBag
  if mb.win and mb.win.Refresh then mb.win:Refresh() end
end

---------------------------------------------------------------- a mine use's row in a Crafting list (M4, MineUses.lua)
function TCF.UI.MineUseRecipeRow(r, rec, it, s, lockedRow, skillTxt)
  r.cell:Hide(); r.gearBtn:Hide()
  r.pot.tex:SetTexture(TCF.Icon(it.icon))
  r.pot.tex:SetDesaturated(lockedRow and true or false)
  r.pot.tex:SetAlpha(lockedRow and 0.55 or 1)
  local n = 0
  if it.vials then n = TCF:MineVialsLeft()
  elseif it.makes then n = floor(s.mats[it.makes] or 0)
  elseif it.bait then local f = TCF.FishState and TCF:FishState(); n = f and type(f.baits) == "table" and floor(tonumber(f.baits[it.bait]) or 0) or 0 end
  r.pot.count:SetText(n > 0 and n or "")
  local col = lockedRow and "|cff888888" or ("|c" .. TCF.RARITY[it.rarity].hex)
  r.name:SetText(col .. it.name .. "|r" .. (skillTxt or ""))
  r.info:SetText("|cffd9b37aMine goods|r  |cffcccccc" .. TCF.MineUseInfo(it) .. "|r")
  r.delta:SetText("")
end

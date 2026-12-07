# 1.8.0 merge review fixes:
#   - the Professions header: only Help, Bag, the Monument and Deepdelve after the name (the mini-games
#     have no buttons there any more); the gold uses its smaller font when the row reaches it
#   - each mini-game's card in its own profession's view (Rush Hour under Cooking's Kitchen,
#     Cross-Pollination under the Herbalism garden, Pattern Stitch in Tailoring, The Rare Hunt in the
#     Hunting Grounds) for every family, clear of the view's other content: its Fresh rounds or leads,
#     its glow, Play opens the game; the practice offers on Cooking's and Herbalism's locked cards and
#     in the other families' crafting views and spots, gone once tried or hidden with the x; every
#     line on a card fits its width, the note in the one line's place, the icon's ring near the card;
#     the Kitchen's unknown recipes on one short line
#   - one takeover at a time: opening a game (or /tcf delve) closes the one that is open, and a running
#     dive asks first and keeps the window
#   - a cache's Pouch: the Prize Tickets for the Ticket Jar, or the TapCoins a full Jar pays, or the Trade
#     Gold past the week's Pouches, are named in the cache's chat line and the Dive Report, and the
#     report's totals count them
#   - the "Into the Deep" Trade Quest says a dive has to dig down at least one row
def check(seed, load_addon):
    _header(seed, load_addon)
    _cards(seed, load_addon)
    _takeovers(seed, load_addon)
    _caches(seed, load_addon)
    print("merge 1.8.0 review section (header has only Help, Bag, Monument and Deepdelve, gold font when crowded, "
          "each mini-game's card in its own view and the practice offers, one takeover "
          "at a time, a dive asks first, a cache's Pouch and its Trade Gold in words and totals, the dive quest "
          "text): all checks passed")


PRELUDE = r'''
  local T = TapCatForever
  local DD, PG = T.DD, T.PG
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  _now = 1900000000 - 1900000000 % 86400 + 3600
  time = function() return _now end
  GetServerTime = function() return _now end
  local printed = {}
  T.Print = function(self, m) printed[#printed + 1] = tostring(m) end
  T.db.ui = T.db.ui or {}; T.db.ui.testMode = true
  local function cat(class) T.db.class = class; T.tradeClass = nil end
'''


def _run(lua, body, what):
    r = lua.execute(PRELUDE + body + "\n  return table.concat(fails, '; ')")
    if r:
        raise AssertionError("merge 1.8.0 review %s: %s" % (what, r))


# a recorder of the frames' anchors and sizes (the test mock keeps none), so a card's place can be
# measured against everything else in its view. Each view is 560 x 418 under the page's header; the
# compact window scales the whole page (0.78), so what fits here fits there too.
GEOM = r"""
  local G = {}
  local origCreate = CreateFrame
  local CHAR = { GameFontHighlightSmall = 5.6, GameFontNormalSmall = 5.6, GameFontDisableSmall = 5.6, NumberFontNormal = 7,
    GameFontNormal = 6.6, GameFontHighlight = 6.6, GameFontDisable = 6.6, GameFontNormalLarge = 8.2, GameFontHighlightLarge = 8.2 }
  local function track(o, parent)
    o._parent, o._pts = parent, {}
    o.SetPoint = function(self, point, a, b, c, d)
      local rel, relPoint, x, y = self._parent, point, 0, 0
      if type(a) == "table" then rel = a; if type(b) == "string" then relPoint, x, y = b, c or 0, d or 0 else x, y = b or 0, c or 0 end
      elseif type(a) == "number" then x, y = a, b or 0 end
      self._pts[#self._pts + 1] = { point, rel, relPoint, x, y }
    end
    o.ClearAllPoints = function(self) self._pts = {} end
    o.SetAllPoints = function(self, rel) rel = rel or self._parent; self._pts = { { "TOPLEFT", rel, "TOPLEFT", 0, 0 }, { "BOTTOMRIGHT", rel, "BOTTOMRIGHT", 0, 0 } } end
    o.SetSize = function(self, w, h) self._w, self._h = w, h end
    o.SetWidth = function(self, w) self._w = w end
    o.SetHeight = function(self, h) self._h = h end
    o.SetParent = function(self, p) self._parent = p end
    local cfs, ctx = o.CreateFontString, o.CreateTexture
    o.CreateFontString = function(self, _, _, font) local fs = cfs(self); track(fs, self); fs._font = font or "GameFontHighlight"; return fs end
    o.CreateTexture = function(self) local t = ctx(self); track(t, self); return t end
  end
  CreateFrame = function(kind, name, parent, template)
    local f = origCreate(kind, name, parent, template)
    track(f, parent)
    return f
  end
  G.restore = function() CreateFrame = origCreate end
  local function pt(l, t, r, b, p)
    local cx, cy = (l + r) / 2, (t + b) / 2
    local x = p:find("LEFT") and l or (p:find("RIGHT") and r or cx)
    local y = p:find("TOP") and t or (p:find("BOTTOM") and b or cy)
    return x, y
  end
  -- a font string's size: its width (or the text's), one line per width of text (12 a line, 16 large)
  local function textSize(o)
    local per = CHAR[o._font] or 6.6
    local txt = tostring(o.text or ""):gsub("|T.-|t", "xxx"):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
    local w = o._w
    local line = (o._font or ""):find("Large") and 16 or 12
    local n = 0
    for part in (txt .. "\n"):gmatch("(.-)\n") do
      local tw = #part * per
      if w and w > 0 then n = n + math.max(1, math.ceil(tw / w)) else n = n + 1; w = math.max(w or 0, tw) end
    end
    if txt == "" then n = 0 end
    return w or 0, n * line
  end
  -- a frame's rect (left, top, right, bottom) in root's coordinates (y down is negative), or nil
  function G.rect(o, root, depth)
    depth = depth or 0
    if o == root then return 0, 0, root._w or 560, -(root._h or 418) end
    if depth > 12 or not o._pts or #o._pts == 0 then return nil end
    local w, h = o._w, o._h
    if o.kind == "FontString" then local tw, th = textSize(o); w = w or tw; h = h or th end
    local xs, ys = {}, {}
    for _, a in ipairs(o._pts) do
      local l, t, r, b = G.rect(a[2], root, depth + 1)
      if not l then return nil end
      local x, y = pt(l, t, r, b, a[3])
      x, y = x + a[4], y + a[5]
      local p = a[1]
      xs[#xs + 1] = { p:find("LEFT") and "l" or (p:find("RIGHT") and "r" or "c"), x }
      ys[#ys + 1] = { p:find("TOP") and "t" or (p:find("BOTTOM") and "b" or "c"), y }
    end
    local function span(list, size, lo, hi)
      local got = {}
      for _, v in ipairs(list) do got[v[1]] = v[2] end
      if got[lo] and got[hi] then return got[lo], got[hi] end
      size = size or 0
      local sign = (lo == "l") and 1 or -1
      if got[lo] then return got[lo], got[lo] + size * sign end
      if got[hi] then return got[hi] - size * sign, got[hi] end
      return got.c - size * sign / 2, got.c + size * sign / 2
    end
    local l, r = span(xs, w, "l", "r")
    local t, b = span(ys, h, "t", "b")
    return l, t, r, b
  end
  -- the shown frames and texts in a view (its direct children) that overlap the card
  function G.overlaps(card, view)
    local cl, ct, cr, cb = G.rect(card, view)
    if not cl then return { "(the card's place is unknown)" } end
    local hits = {}
    for _, o in ipairs(_frames) do
      if o ~= card and o._parent == view and o.shown and o.kind ~= "Texture" then
        local l, t, r, b = G.rect(o, view)
        if l and r - l > 0 and t - b > 0 and l < cr - 0.5 and r > cl + 0.5 and t > cb + 0.5 and b < ct - 0.5 then
          hits[#hits + 1] = string.format("%s %s (%d,%d .. %d,%d)", o.kind, tostring(o.text or o._font or ""), l, t, r, b)
        end
      end
    end
    -- and the card inside the view
    if cl < 0 or cr > 560 or ct > 0 or cb < -418 then hits[#hits + 1] = string.format("(the card leaves the view: %d,%d .. %d,%d)", cl, ct, cr, cb) end
    return hits
  end
"""


def _header(seed, load_addon):
    # the header: only Help, Bag, the Monument and Deepdelve after the name (no mini-game buttons, no
    # Mini-games fold button); the gold's smaller font when the row reaches it
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r"""
  cat("MAGE")
  T:CreateWindow()
  local win = T.window
  win:Show()
  win:SelectTab(win.TAB_PROFESSIONS)
  local page = win.parts.pages[win.TAB_PROFESSIONS]
  ck(page.helpBtn and page.bagBtn and page.monumentBtn and page.deepdelveBtn, "Help, Bag, the Monument and Deepdelve")
  ck(page.monumentBtn:IsShown() and page.deepdelveBtn:IsShown(), "the Monument and Deepdelve show")
  for _, k in ipairs({ "psBtn", "huntBtn", "groveBtn", "kitchenBtn", "gamesBtn", "gamesFly" }) do ck(page[k] == nil, "no " .. k .. " in the header") end
  ck(T.UI.PG.HeaderButtons == nil, "no header-button machinery")
  -- every header extra is something other than a button in the row (the Grove's readout beside Renown)
  for _, h in ipairs(T.UI.PROF_HEADER) do ck(h.key == "grove", "a header extra: " .. tostring(h.key)) end
  -- the client's sizes: the page 560 wide, the header's own buttons, a 9-letter name and a gold amount
  local nameW, goldW = 70, 69
  page.GetWidth = function() return 560 end
  page.helpBtn.GetWidth = function() return 54 end
  page.bagBtn.GetWidth = function() return 48 end
  page.monumentBtn.GetWidth = function() return 24 end
  page.deepdelveBtn.GetWidth = function() return 30 end
  page.profName.GetStringWidth = function() return nameW end
  page.goldText.GetStringWidth = function() return goldW end
  win:Refresh()
  local x, goldX = T.UI.PG.HeaderRow(page)
  ck(x == 450 and goldX == 560 - 14 - goldW, "the row: " .. tostring(x) .. " " .. tostring(goldX))
  ck(not page.headerCrowded and not page.goldText.small, "room before the gold: its big font")
  -- a long name: the row reaches the gold, which takes its smaller font
  nameW = 120
  win:Refresh()
  ck(page.headerCrowded and page.goldText.small, "the row reaches the gold: its smaller font")
  -- a long amount does too
  nameW, goldW = 70, 120
  win:Refresh()
  ck(page.headerCrowded and page.goldText.small, "a long amount: the smaller font")
  nameW, goldW = 50, 50
  win:Refresh()
  ck(not page.headerCrowded and not page.goldText.small, "short again: the big font")
  -- the dive quest says a dive has to dig
  for _, q in ipairs(DD.QUEST_DAILY) do
    if q[1] == "Into the Deep" then ck(q[2] == "Finish %s Deepdelve dive(s) of 30 seconds or more that dig down at least one row.", "the dive quest: " .. q[2]) end
  end
""", "header")


def _cards(seed, load_addon):
    # each game's card in its own profession's view, for every family: where it is, what it says,
    # its glow, Play opens the game, the practice offers, and nothing in the view under it
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, GEOM + r"""
  T:CreateWindow()
  local win = T.window
  win:Show()
  win:SelectTab(win.TAB_PROFESSIONS)
  local page = win.parts.pages[win.TAB_PROFESSIONS]
  local GAME = { kitchen = T.UI.KITCHEN, grove = T.UI.GV, ps = T.UI.PS, hunt = T.UI.HUNT }
  local function learn(on) T:ProfState().runEarned = on and 1e17 or 0 end
  -- every one-line text on the card fits its width (the font's width a letter, CHAR above): the name,
  -- the one line, the status on the right and the note in the one line's place
  local function fits(c, label)
    for _, fs in ipairs({ c.name, c.desc, c.status, c.note }) do
      if fs.shown and fs._w and not (c.mode == "practice" and fs == c.desc) then
        local t = tostring(fs.text or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
        ck(#t * (CHAR[fs._font] or 6.6) <= fs._w + 0.5, string.format("%s: '%s' fits its %d px", label, t, fs._w))
      end
    end
    -- a practice line fits its two lines
    if c.mode == "practice" and c.desc._w then
      ck(#tostring(c.desc.text or "") * CHAR[c.desc._font] <= 2 * c.desc._w - 40, label .. ": the practice line fits two lines")
    end
    -- the note takes the one line's place: never both
    ck(not (c.desc.shown and c.note.shown), label .. ": the one line or the note, not both")
  end
  -- the card shown for a tab and view: its key and mode, after checking its place in the view
  local function show(prof, view, label)
    win.profSel, win.profView = prof, view
    win:Refresh()
    local c = page.gameCard
    if not c then return nil end
    local v = c._parent
    ck(v and v:IsShown(), label .. ": the card's view shows")
    for _, hit in ipairs(G.overlaps(c, v)) do ck(false, label .. ": the card overlaps " .. hit) end
    -- the card's own parts stay inside it
    local cl, ct, cr, cb = G.rect(c, v)
    for _, part in ipairs({ c.icon, c.play, c.name, c.desc, c.note, c.status, c.hide }) do
      local l, t, r, b = G.rect(part, v)
      ck(l and cl and l >= cl - 0.5 and r <= cr + 0.5 and t <= ct + 0.5 and b >= cb - 0.5,
        string.format("%s: a part of the card inside it (%s,%s .. %s,%s)", label, tostring(l), tostring(t), tostring(r), tostring(b)))
    end
    fits(c, label)
    -- the icon's glow ring stays within 6 of the card's top and bottom (the gaps around it)
    local rl, rt, rr, rb = G.rect(c.ring, v)
    ck(rt and rt <= ct + 6.5 and rb >= cb - 6.5, string.format("%s: the ring stays near the card (%s .. %s, card %s .. %s)", label, tostring(rt), tostring(rb), tostring(ct), tostring(cb)))
    return c.def.key, c.mode, c
  end
  local function opens(c, key, label)
    c.play.scripts.OnClick(c.play)
    local v = GAME[key].view
    ck(v and v:IsOpen() and win:Takeover() == v, label .. ": Play opens the game")
    if v and v.help then v.help:Hide() end
    if v then v:Close(true) end
    win:Refresh()
  end

  -- a Mage (cloth) that has learned Cooking and Herbalism
  cat("MAGE"); learn(true)
  local k, m, c = show("cooking", "main", "Mage Kitchen")
  ck(k == "kitchen" and m == "play", "Rush Hour under the Kitchen: " .. tostring(k) .. " " .. tostring(m))
  ck(c and c.status:GetText():find("3 of 3 Fresh shifts ready", 1, true) and c.glow:IsShown(), "its Fresh shifts, glowing")
  ck(c and c.desc:GetText() == "Cook, plate and serve for 75 seconds." and c.icon.tex.tex and c.play:GetText() == "Play", "its line, icon and Play")
  -- the Kitchen's unknown recipes: one short line a row (the hint in the tooltip too)
  for _, f in ipairs(_frames) do
    if f.kind == "FontString" and type(f.text) == "string" and f.text:find("??? (", 1, true) then
      ck(not f.text:find("ingredients", 1, true), "an unknown recipe's short line: " .. f.text)
    end
  end
  -- the Night Crew's Stars, a long count: the note in the one line's place, fitting
  T:KitchenState().up.crew = 1
  T:PGIdleCart("kitchen").amt = 1234567
  k, m, c = show("cooking", "main", "Mage Kitchen, the crew")
  ck(c.note:GetText():find("Night Crew", 1, true) and c.note:IsShown() and not c.desc:IsShown(), "the crew's Stars in the one line's place")
  T:KitchenState().up.crew = 0
  opens(c, "kitchen", "Mage Kitchen")
  k, m, c = show("herbalism", "main", "Mage garden")
  ck(k == "grove" and m == "play" and c.glow:IsShown(), "Cross-Pollination under the garden")
  -- the Bless button beside the potion line: shown with a seed, and not under the card
  T:GroveState().pouch = 2
  local g = T:GardenState(); g.n = math.max(g.n or 0, 1)
  win:Refresh()
  ck(T.UI.GV.garden.btn:IsShown(), "Bless a plot shows")
  for _, hit in ipairs(G.overlaps(c, c._parent)) do ck(false, "garden with Bless: the card overlaps " .. hit) end
  T.UI.GV.garden.btn.scripts.OnClick(T.UI.GV.garden.btn)
  ck(c.note:GetText():find("Click a plot to bless", 1, true), "Bless mode: the card says what to do")
  fits(c, "Bless mode")
  T.UI.GV.garden.btn.scripts.OnClick(T.UI.GV.garden.btn)
  opens(c, "grove", "Mage garden")
  k, m, c = show(nil, "craft", "Mage Tailoring")
  ck(k == "ps" and m == "play" and win.craftRows == 6, "Pattern Stitch in Tailoring, 6 recipes a page")
  opens(c, "ps", "Mage Tailoring")
  k, m, c = show(nil, "main", "Mage Cloth Spots")
  ck(k == "hunt" and m == "practice" and win.spotRows == 5, "the Rare Hunt's practice in the Cloth Spots")
  ck(c.play:GetText() == "Try it" and not c.glow:IsShown(), "Try it, no glow")
  opens(c, "hunt", "Mage Cloth Spots")
  k = show(nil, "upg", "Mage Upgrades"); ck(k == nil, "no card in Upgrades")
  k = show(nil, "guild", "Mage Guild"); ck(k == nil, "no card in the Guild view")
  k = show(nil, "renown", "Mage Renown"); ck(k == nil, "no card in Renown")
  k = show("fishing", "main", "Mage Fishing"); ck(k == nil, "no card in Fishing")
  k = show("herbalism", "craft", "Mage Herbalism crafting"); ck(k == nil and not win.craftRows, "no card in Herbalism's crafting")
  -- no Fresh rounds: when the next comes, no glow
  T:PGState("ps").pg.ch.n = 0
  k, m, c = show(nil, "craft", "Mage Tailoring, none ready")
  ck(c.status:GetText():find("Next Fresh round in", 1, true) and not c.glow:IsShown(), "none ready: " .. tostring(c.status:GetText()))
  T:PGRefill("ps")
  -- the compact window: the same card in the same place (the page is scaled as a whole)
  T.db.ui.winCompact = true
  if win.ApplyLayout then win:ApplyLayout() end
  k, m, c = show("cooking", "main", "compact Kitchen")
  ck(k == "kitchen" and c:IsShown(), "compact: the Kitchen's card")
  T.db.ui.winCompact = nil
  if win.ApplyLayout then win:ApplyLayout() end

  -- a Warrior (mining) that hasn't learned Cooking or Herbalism: the practice offers
  cat("WARRIOR"); learn(false)
  k, m, c = show("cooking", "main", "Warrior Cooking (locked)")
  ck(k == "kitchen" and m == "practice", "Rush Hour's practice on Cooking's locked card")
  ck(c and c.desc:GetText() == "Rush Hour opens with Cooking. Until then you can try one practice shift.", "the line: " .. tostring(c and c.desc:GetText()))
  opens(c, "kitchen", "Warrior Cooking (locked)")
  k, m, c = show("herbalism", "main", "Warrior Herbalism (locked)")
  ck(k == "grove" and m == "practice", "Cross-Pollination's practice on Herbalism's locked card")
  opens(c, "grove", "Warrior Herbalism (locked)")
  k = show("fishing", "main", "Warrior Fishing (locked)"); ck(k == nil, "no card on Fishing's locked card")
  k, m, c = show(nil, "craft", "Warrior Blacksmithing")
  ck(k == "ps" and m == "practice", "Pattern Stitch's practice in Blacksmithing")
  k, m, c = show(nil, "main", "Warrior Veins")
  ck(k == "hunt" and m == "practice", "the Rare Hunt's practice in the Veins")
  ck(c.hide:IsShown(), "the Veins' offer has its x")
  -- the Deepdelve card stays on a Mining cat's Veins, beside the tool, clear of the hunt's card
  ck(c and c._parent.deepdelveCard, "the Deepdelve card on the Veins")
  -- the x hides an offer in another family's list for this cat: the list has its row back
  c.hide.scripts.OnClick(c.hide)
  k = show(nil, "main", "Warrior Veins, hidden"); ck(k == nil and not win.spotRows, "the Rare Hunt's offer hidden: 6 spots a page")
  k, m, c = show(nil, "craft", "Warrior Blacksmithing, hunt hidden"); ck(k == "ps" and m == "practice", "Pattern Stitch's offer still there")
  c.hide.scripts.OnClick(c.hide)
  k = show(nil, "craft", "Warrior Blacksmithing, hidden"); ck(k == nil and not win.craftRows, "Pattern Stitch's offer hidden: 7 recipes a page")
  cat("PALADIN")
  k, m, c = show(nil, "main", "Paladin Veins"); ck(k == "hunt" and m == "practice", "another cat still has the offer")
  cat("WARRIOR")
  T:ProfState().gameOfferHidden = nil
  k, m, c = show(nil, "main", "Warrior Veins, shown again"); ck(k == "hunt" and m == "practice", "the offer back")
  -- the locked cards' offers have no x (they take no list row)
  k, m, c = show("cooking", "main", "Warrior Cooking (locked), again"); ck(k == "kitchen" and not c.hide:IsShown(), "no x on Cooking's locked card")
  -- once tried, each offer is gone and the lists have their rows back
  T:KitchenState().freeTry = true; T:GroveState().freeTry = true; T:PSState().freeTry = true; T:HuntState().freeTry = true
  k = show("cooking", "main", "Warrior Cooking, tried"); ck(k == nil, "no Rush Hour offer once tried")
  k = show("herbalism", "main", "Warrior Herbalism, tried"); ck(k == nil, "no Cross-Pollination offer once tried")
  k = show(nil, "craft", "Warrior Blacksmithing, tried"); ck(k == nil and not win.craftRows, "no Pattern Stitch offer once tried: 7 recipes a page")
  k = show(nil, "main", "Warrior Veins, tried"); ck(k == nil and not win.spotRows, "no Rare Hunt offer once tried: 6 spots a page")

  -- a Rogue (leather): the Rare Hunt in its Hunting Grounds, its leads and the scouts' Spoor
  cat("ROGUE"); learn(true)
  T:ProfState().huntReach = 2
  k, m, c = show(nil, "main", "Rogue Hunting Grounds")
  ck(k == "hunt" and m == "play" and win.spotRows == 5 and c.glow:IsShown(), "the Rare Hunt in the Hunting Grounds, leads ready")
  ck(T:ProfState().hunt == nil, "no hunt save from the card")
  opens(c, "hunt", "Rogue Hunting Grounds")
  local hst = T:HuntState()
  hst.leads = 0; hst.leadT = PG.Now()
  hst.up.scouts = 1
  T:PGIdleCart("hunt").amt = 120
  k, m, c = show(nil, "main", "Rogue Hunting Grounds, no leads")
  ck(c and c.status:GetText():find("Next lead in", 1, true), "no leads: when the next comes: " .. tostring(c and c.status:GetText()))
  ck(c and c.note:GetText() == "Scouts: 120 Spoor waiting", "the scouts' Spoor: " .. tostring(c and c.note:GetText()))
  k, m, c = show(nil, "craft", "Rogue Leatherworking")
  ck(k == "ps" and m == "practice", "Pattern Stitch's practice in Leatherworking")
  k, m, c = show("cooking", "main", "Rogue Kitchen")
  ck(k == "kitchen" and m == "play", "Rush Hour under the Rogue's Kitchen")
  G.restore()
""", "cards")


def _takeovers(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  cat("MAGE")
  T:CreateWindow()
  local win = T.window
  win:Show()
  win:SelectTab(win.TAB_PROFESSIONS)
  DD.WrapSlash()
  T.OpenCrossPollination()
  local grove = win:Takeover()
  ck(grove and grove:IsOpen() and grove:IsShown(), "Cross-Pollination opens")
  SlashCmdList.TAPCATFOREVER("delve")
  local U = T.UI.DD
  local v = U.v
  ck(v and v:IsOpen() and v:IsShown() and win:Takeover() == v, "/tcf delve opens Deepdelve")
  ck(not grove:IsOpen() and not grove:IsShown(), "and closes Cross-Pollination, so it stops under the mine")
  local shown = 0
  for _, t in ipairs(T.TAKEOVERS) do if t:IsShown() then shown = shown + 1 end end
  ck(shown == 1, "one takeover shows: " .. shown)
  -- a running dive asks first: the game does not open over it
  local d = U.StartDive(1)
  for _ = 1, 20 do _clock = (_clock or 0) + 0.05; v.scripts.OnUpdate(v, 0.05) end
  ck(d and not d.paused, "a dive runs")
  T.OpenCrossPollination()
  ck(v:IsOpen() and v:IsShown() and v.confirm:IsShown() and d.paused, "the dive asks first and waits")
  ck(not grove:IsOpen() and win:Takeover() == v, "the game stays closed")
  -- from another tab: the window goes back to the dive's question
  U.ConfirmChoice("stay")
  win:SelectTab(win.TAB_SETTINGS or 1)
  T.OpenCrossPollination()
  ck(win.tab == win.TAB_PROFESSIONS and v:IsShown() and v.confirm:IsShown() and not grove:IsOpen(), "back on the dive's tab, asking")
  U.ConfirmChoice("pause")
  ck(not v:IsOpen() and d.paused, "paused and left")
  T.OpenCrossPollination()
  ck(grove:IsOpen() and grove:IsShown() and win:Takeover() == grove and not v:IsShown(), "now the game opens")
  grove:Close(true)
''', "takeovers")


def _caches(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  cat("WARRIOR")
  local st = T:DeepdelveState()
  T.GatherIncome = function() return 1000 end
  local UD = T.UI.DD
  local function giveMap(tier)
    st.mapN = st.mapN + 1
    local t = DD.MAP_TIER_BY_KEY[tier]
    local m = { tier = tier, pieces = 3, seed = PG.Hash("review", tier, st.mapN), b = t.biomes[1] }
    st.maps[#st.maps + 1] = m
    return m
  end
  local hook
  for _, h in ipairs(DD.BANK_HOOKS) do
    local info = debug.getinfo(h, "S")
    if info and info.source == "@DeepdelveMaps.lua" then hook = h end
  end
  ck(hook, "the caches' bank hook")
  local function bank(m)
    local report = { gold = 0, coins = 0 }
    hook(T, st, { caches = { { seed = m.seed, oil = 0 } }, pieces = {}, chests = 0 }, report, 0)
    return report
  end
  -- the map's tooltip names the Ticket Jar and what comes instead
  ck(UD.ChestReward("pouch") == "3 Prize Tickets for your Ticket Jar", "the Pouch in words: " .. UD.ChestReward("pouch"))
  local lines = {}
  local tt = { AddLine = function(_, t) lines[#lines + 1] = t end }
  UD.MapTip(tt, giveMap("tattered"))
  local all = table.concat(lines, " | ")
  ck(all:find("3 Prize Tickets for your Ticket Jar", 1, true) and all:find("Ticket Jar is full for the day, a Pouch pays 10 TapCoins", 1, true)
    and all:find("5 Pouches a week", 1, true), "the tooltip: " .. all)
  table.remove(st.maps)
  -- room in the Jar: the tickets, in the chat line and on the report
  local jar0 = T:FaireJar()
  local r = bank(giveMap("tattered"))
  local c = r.caches[1]
  ck(c.chest == "pouch" and c.tickets == 3 and c.jarCoins == 0 and T:FaireJar() == jar0 + 3, "a Pouch's 3 tickets into the Jar")
  ck(printed[#printed]:find("3 Prize Tickets for your Ticket Jar", 1, true), "the chat line: " .. printed[#printed])
  local home = UD.MapHomeLine(r, 200)
  ck(home and home:find("3 Prize Tickets", 1, true), "the report: " .. tostring(home))
  -- a full Jar: 10 TapCoins, said so, and counted in the report's coins
  T:AddTickets(100, "test", true)
  ck(T:FaireJar() == 30, "the Jar is full")
  local coins0 = T.db.coins
  r = bank(giveMap("tattered"))
  c = r.caches[1]
  ck(c.chest == "pouch" and c.tickets == 0 and c.jarCoins == 10, "a full Jar: no tickets, 10 TapCoins")
  ck(printed[#printed]:find("10 TapCoins (your Ticket Jar is full for today)", 1, true), "the chat line: " .. printed[#printed])
  ck(r.coins == (c.coins or 0) + 10 and T.db.coins - coins0 == r.coins, "the report's TapCoins count them: " .. r.coins .. " " .. (T.db.coins - coins0))
  home = UD.MapHomeLine(r, 200)
  ck(home and home:find("10 TapCoins (Ticket Jar full)", 1, true) and not home:find("Prize Tickets", 1, true), "the report: " .. tostring(home))
  -- past the week's 5 Pouches: Trade Gold in their place, named and in the report's gold
  while PG.inIdle == nil and T:PGTake("dd", "pouches", 1, 5, "week", "account") > 0 do end
  local l0 = T:ProfState().lifetime
  r = bank(giveMap("tattered"))
  c = r.caches[1]
  ck(c.chest == "gold" and (c.chestGold or 0) > 0, "Trade Gold in place of a Pouch")
  ck(math.abs(r.gold - (c.gold + c.chestGold)) < 1e-6 and r.cacheGold == r.gold, "the report's gold has it: " .. r.gold)
  ck(math.abs(T:ProfState().lifetime - l0 - r.gold) < 1e-3 * r.gold, "paid once")
  ck(printed[#printed]:find("Trade Gold in place of a Pouch", 1, true), "the chat line: " .. printed[#printed])
  home = UD.MapHomeLine(r, 200)
  ck(home and home:find("Trade Gold in place of a Pouch", 1, true), "the report: " .. tostring(home))
  -- an old report without the new fields still reads
  ck(UD.CacheChestShort({ chest = "pouch" }) == "3 Prize Tickets for your Ticket Jar", "an old report's Pouch")
''', "caches")

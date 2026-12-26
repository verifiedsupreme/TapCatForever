# 1.9.2: the abilities page is inside the Adventure tab (UI.lua, UI_Abilities.lua, UI_Window.lua). The Abilities tab is
# gone from the tab rows: the Adventure tab's switch row (Fight, Abilities, Expeditions; test_exped_adventure.py checks
# the row itself and Expeditions) opens the abilities page in the same tab (win.tab is the Adventure tab, win.subTab
# TAB_ABILITIES), and its Fight button or the Adventure tab goes back. Checked here:
# - the tab rows: eight text tabs, no Abilities, two rows of four, each row as wide as the 560 page with equal tabs,
#   every label (with a count) inside its tab; the same in the narrow window (the rows move with the pages); the
#   compact round tabs: eight, four and four, each row spread evenly over the width, none for Abilities
# - the Abilities button is the old tab's button, on the switch row; the ability icons are centred in their bar
# - every way in lands on the abilities page: SelectTab(TAB_ABILITIES) (the old tab's number, which WelcomeBack
#   and older code use), TCF:OpenAbilities() with the window closed, /tcf abilities, the Abilities button
#   itself, compact (the round tabs, the menu open, the character view)
# - the fight runs on behind the abilities page, and a rank trained there is the one the cat fights with
# - the way back: the Fight button, the Adventure tab (text tab, round tab), and another tab and back
# - the pages: only the abilities page shows (the Adventure page hides under it, also after a takeover sync), the
#   Adventure tab is the lit one, the page refreshes (Train all's count follows a train)
# - the badge: ranks and abilities ready to train (Train all's count) on the Adventure tab, its round tab and the
#   Abilities button, gone at 0 (no expeditions waiting here, so the tab's count is the abilities count)
# - the level-up notice says where the page is now; the compact menu says "Adventure: Abilities"
# - player text on the new buttons: no exclamation marks, no em dashes
# - an old (1.9.1) save: no last tab was ever saved, so the window opens on the Adventure tab's fight, in the
#   compact layout and menu it remembered too, and the old Abilities tab's number still lands on the abilities page
import os, importlib.util
_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("test_winpane", os.path.join(_here, "test_winpane.py"))
_pane = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_pane)
RECORDER = _pane.RECORDER


def est_width(text):
    # tools/test_harness.py's estimate of GameFontNormal (colour codes left out)
    import re
    text = re.sub(r"\|c[0-9a-fA-F]{8}|\|r", "", text)
    w = 0.0
    for ch in text:
        if ch in "il.,'|": w += 3.5
        elif ch in "fjrt ": w += 4.5
        elif ch in "mw": w += 10
        elif ch in "MW": w += 11.5
        elif ch.isupper(): w += 8.5
        elif ch.isdigit(): w += 7
        else: w += 6.8
    return w


SETUP = r'''
  local T = TapCatForever
  T:CreateWindow()
  local win = T.window
  local P = win.parts
  local C = T.WIN_COMPACT
  fails = {}
  function ck(c, m) if not c then fails[#fails + 1] = m end end
  function near(a, b) return type(a) == "number" and type(b) == "number" and math.abs(a - b) < 1e-6 end
  -- a level 57 Warrior with every ability learned at Rank 1: ranks wait to be trained
  local cd = T:CD()
  cd.level = 57
  cd.abilityRanks = {}
  for _, ab in ipairs(T.ABILITIES[T.db.class]) do if ab.level <= cd.level then cd.abilities[ab.key] = true end end
  T.db.coins = 1000
  -- the lit tab: LockHighlight / UnlockHighlight remembered
  for _, b in pairs(win.tabButtons) do
    b.LockHighlight = function(s) s._lit = true end
    b.UnlockHighlight = function(s) s._lit = false end
  end
  function onAbilities(m)
    local pg = P.pages
    ck(win.tab == win.TAB_ADVENTURE and win.subTab == win.TAB_ABILITIES, m .. ": the Adventure tab's abilities page (" .. tostring(win.tab) .. ", " .. tostring(win.subTab) .. ")")
    ck(pg[win.TAB_ABILITIES]:IsShown() and not pg[win.TAB_ADVENTURE]:IsShown(), m .. ": only the abilities page shows")
    ck(win:PageIndex() == win.TAB_ABILITIES, m .. ": PageIndex")
    for i, p in pairs(pg) do if i ~= win.TAB_ABILITIES then ck(not p:IsShown(), m .. ": page " .. i .. " hidden") end end
    ck(win:IsShown(), m .. ": the window is open")
  end
  function onFight(m)
    local pg = P.pages
    ck(win.tab == win.TAB_ADVENTURE and win.subTab == nil, m .. ": the Adventure tab's fight (" .. tostring(win.tab) .. ", " .. tostring(win.subTab) .. ")")
    ck(pg[win.TAB_ADVENTURE]:IsShown() and not pg[win.TAB_ABILITIES]:IsShown(), m .. ": the Adventure page shows, not the abilities page")
  end
  function click(b) b.scripts.OnClick(b) end
'''


def run(lua, name, body):
    lua.execute(RECORDER + SETUP + body)
    f = lua.eval("fails")
    lines = [f[i] for i in range(1, len(f) + 1)]
    if lines:
        raise AssertionError("abilities in Adventure (%s): %d failed: %s" % (name, len(lines), " || ".join(lines[:12])))


ROWS = r'''
  win:Show(); win:SelectTab(win.TAB_GEAR)
  -- the order and the rows
  local order = win.tabOrder
  ck(#order == 8, "eight text tabs in the rows: " .. #order)
  for _, i in ipairs(order) do ck(i ~= win.TAB_ABILITIES, "no Abilities in the rows") end
  ck(win.tabRows and win.tabRows[1] == 4 and win.tabRows[2] == 4 and #win.tabRows == 2, "two rows of four")
  ck(win.foldedTabs[win.TAB_ABILITIES] == win.TAB_ADVENTURE, "Abilities folded into Adventure")
  local function rowsCheck(mode)
    local k = 0
    for row, n in ipairs(win.tabRows) do
      local y, w, ends
      for col = 1, n do
        k = k + 1
        local b = win.tabButtons[order[k]]
        local p = _pt(b, "BOTTOMLEFT")
        ck(b:IsShown(), mode .. ": tab " .. win.tabNames[order[k]] .. " shows")
        ck(p and p[2] == P.right and p[3] == "TOPLEFT", mode .. ": tab " .. win.tabNames[order[k]] .. " sits over the pages")
        if p then
          y = y or p[5]; w = w or b._w
          ck(p[5] == y and near(b._w, w), mode .. ": a row's tabs are the same size and height: " .. win.tabNames[order[k]])
          ck(near(p[4], (col - 1) * (w + 2.5)), mode .. ": even steps: " .. win.tabNames[order[k]] .. " at " .. p[4])
          ends = p[4] + b._w
        end
        _labels[#_labels + 1] = { b:GetText() or "", b._w or 0 }
      end
      ck(near(ends, 560), mode .. ": row " .. row .. " ends at the page's right edge: " .. tostring(ends))
      ck((row == 1 and y == 31) or (row == 2 and y == 4), mode .. ": row " .. row .. " height: " .. tostring(y))
    end
  end
  _labels = {}
  rowsCheck("full")
  win:SetPaneShown(false)
  ck(win.layoutMode == "narrow", "the narrow window")
  rowsCheck("narrow")
  win:SetPaneShown(true)
  -- the Abilities button is no text tab: it is on the Adventure tab's switch row
  local ab = win.tabButtons[win.TAB_ABILITIES]
  ck(ab.folded == win.TAB_ADVENTURE and ab == win.viewButtons[win.TAB_ABILITIES], "the old tab's button is the switch row's Abilities button")
  local bp = _pt(ab, "TOPLEFT")
  ck(bp and bp[2] == win.viewBar and bp[5] == 0, "on the switch row")
  -- the ability icons centred in their bar (532 wide: its centre is 266 from its left), nothing else on it
  win:SelectTab(win.TAB_ADVENTURE); win:Refresh()
  local icons = T.UI.advAbilityButtons
  local shown, lo, hi = 0, 999, -999
  for _, b in ipairs(icons) do
    if b:IsShown() then
      shown = shown + 1
      local p = _pt(b, "LEFT")
      ck(p and p[3] == "CENTER" and p[4] >= -266 and p[4] + 30 <= 266, "an icon inside the bar: " .. tostring(p and p[4]))
      if p then lo = math.min(lo, p[4]); hi = math.max(hi, p[4] + 30) end
    end
  end
  ck(shown >= 5, "the icons show: " .. shown)
  ck(math.abs(lo + hi) <= 4, "the icons centred: " .. lo .. " " .. hi)
  ck(P.pages[win.TAB_ADVENTURE].advAbilitiesBtn == nil, "no Abilities button on the ability bar")
  -- compact: eight round tabs, four and four, spread evenly
  win:SetCompact(true)
  local n, rows = 0, {}
  for i, b in pairs(win.roundTabs) do
    n = n + 1
    local p = _pt(b, "TOP")
    local r = -p[5] / C.TAB_ROW
    rows[r] = rows[r] or {}
    table.insert(rows[r], p[4])
  end
  ck(n == 8 and not win.roundTabs[win.TAB_ABILITIES], "eight round tabs: " .. n)
  ck(rows[0] and rows[1] and #rows[0] == 4 and #rows[1] == 4, "round rows of four and four")
  for r, xs in pairs(rows) do
    table.sort(xs)
    local step = C.CW / #xs
    for c, x in ipairs(xs) do ck(near(x, step * (c - 0.5)), "round row " .. r .. " evenly spread: " .. x) end
  end
  ck(ab:IsShown(), "the Abilities button stays on the switch row in compact")
  win:SetCompact(false)
'''

WAYS = r'''
  -- 1. the old tab number, with the window closed and open
  win:Hide()
  win:SelectTab(win.TAB_GEAR)
  T:OpenAbilities()
  onAbilities("OpenAbilities with the window closed")
  ck(win.tabButtons[win.TAB_ADVENTURE]._lit == true and win.tabButtons[win.TAB_GEAR]._lit == false, "the Adventure tab is the lit one")
  win:SelectTab(win.TAB_QUESTS)
  win:SelectTab(win.TAB_ABILITIES)
  onAbilities("SelectTab(TAB_ABILITIES)")
  win:SelectTab(3)
  onAbilities("SelectTab(3), the old Abilities tab's number")
  -- every tab in turn, as the harness does: the old number is the abilities page
  for i = 1, #win.tabButtons do win:SelectTab(i); if i == win.TAB_ABILITIES then onAbilities("tab sweep") end end
  -- 2. /tcf abilities (the Welcome back card has one Collect button and no rows to open, feat/welcome-simple)
  win:SelectTab(win.TAB_GEAR)
  SlashCmdList.TAPCATFOREVER("abilities")
  onAbilities("/tcf abilities")
  -- 3. the Abilities button on the Adventure tab's switch row
  win:SelectTab(win.TAB_ADVENTURE)
  onFight("the Adventure tab")
  click(win.tabButtons[win.TAB_ABILITIES])
  onAbilities("the Abilities button")
  -- the way back: the Fight button, the Adventure tab
  ck(T.UI.abilitiesPage.abil.back == nil, "no Back to the fight button: the switch row has Fight")
  local fightBtn = win.viewButtons[win.TAB_ADVENTURE]
  ck(fightBtn and fightBtn:IsShown() and fightBtn:GetText() == "Fight", "the Fight button")
  click(fightBtn)
  onFight("the Fight button")
  click(win.tabButtons[win.TAB_ABILITIES])
  click(win.tabButtons[win.TAB_ADVENTURE])
  onFight("the Adventure tab clicked again")
  click(win.tabButtons[win.TAB_ABILITIES])
  click(win.tabButtons[win.TAB_GEAR])
  ck(win.tab == win.TAB_GEAR and win.subTab == nil and P.pages[win.TAB_GEAR]:IsShown() and not P.pages[win.TAB_ABILITIES]:IsShown(), "another tab: its own page")
  click(win.tabButtons[win.TAB_ADVENTURE])
  onFight("the Adventure tab from another tab")
  -- the window closed and opened again keeps the page it was on
  T:OpenAbilities(); win:Hide(); win:Show()
  onAbilities("the window opened again")
  -- a takeover sync (OnTabSelected, the Fargodeep Claim) never shows the Adventure page under the abilities page
  win:SyncTakeovers()
  onAbilities("after a takeover sync")
  -- the abilities page refreshes while it shows: Train all's count follows a train
  local ta = T.UI.abilitiesPage.abil.trainAll
  local before = T:AbilityReadyCount()
  ck(before > 0 and ta:GetText() == "Train all (" .. before .. ")", "Train all counts what is ready: " .. tostring(ta:GetText()))
  T.db.coins = 5000000
  T:TrainAllAbilities(T.db.class)
  win:Refresh()
  ck(T:AbilityReadyCount() == 0 and ta:GetText() == "Train all (0)", "after Train all: " .. tostring(ta:GetText()))
  -- the fight keeps running while the abilities page shows (Core's ticker drives it, not the page), and a rank
  -- trained mid-fight is the one the cat uses
  T:CD().abilityRanks = {}
  win:SelectTab(win.TAB_ADVENTURE)
  T:AdvStart()
  T:OpenAbilities()
  onAbilities("the abilities page during a fight")
  local t0
  for _ = 1, 400 do T:AdvTick(0.25); if T.advRun and T.advRun.t then t0 = t0 or T.advRun.t end end
  ck(T:CD().adv.active and T.advRun and T.advRun.t and t0 and T.advRun.t > t0, "the fight runs on behind the abilities page")
  local hs = T.ABILITIES[T.db.class][1]
  T:TrainAbility(T.db.class, hs.key)
  local live
  for _, a in ipairs(T:AbilityLive(T.db.class)) do if a.key == hs.key then live = a end end
  ck(live and live.rank == 2, "a rank trained mid-fight is the one the cat fights with: " .. tostring(live and live.rank))
  click(win.viewButtons[win.TAB_ADVENTURE])
  onFight("back to the running fight")
  ck(T:CD().adv.active, "still fighting after the Fight button")
  T:AdvRetreat()
  -- 4. compact: round tabs, the menu, the character view
  win:SetCompact(true)
  win:SelectTab(win.TAB_GEAR)
  T:OpenAbilities()
  onAbilities("compact")
  ck(win.roundTabs[win.TAB_ADVENTURE].selected and not win.roundTabs[win.TAB_GEAR].selected, "compact: the Adventure round tab glows")
  click(win.roundTabs[win.TAB_ADVENTURE])
  onFight("compact: the Adventure round tab")
  win:ShowCharacterView(true)
  ck(win.compactChar, "the character view")
  T:OpenAbilities()
  onAbilities("compact: from the character view")
  ck(not win.compactChar, "the character view closes")
  T.db.ui.compactMenu = true
  win.menuOpen = true; win:ApplyLayout()
  T:OpenAbilities()
  onAbilities("compact menu")
  ck(not win.menuOpen, "the menu closes")
  ck(win.compactMenuButton.text:GetText() == "Adventure: Abilities", "the menu button: " .. tostring(win.compactMenuButton.text:GetText()))
  click(win.roundTabs[win.TAB_ADVENTURE])
  ck(win.compactMenuButton.text:GetText() == "Adventure", "the menu button on the fight: " .. tostring(win.compactMenuButton.text:GetText()))
  T.db.ui.compactMenu = nil
  win:SetCompact(false)
'''

BADGE = r'''
  win:Show(); win:SelectTab(win.TAB_GEAR); win:Refresh()
  local n = T:AbilityReadyCount()
  local steps = #T:AbilitySteps(T.db.class)
  ck(n > 0 and n == steps, "ready count is Train all's count: " .. n .. " " .. steps)
  local want = "Adventure |cff20ff20(" .. n .. ")|r"
  ck(win.tabButtons[win.TAB_ADVENTURE]:GetText() == want, "the Adventure tab's badge: " .. tostring(win.tabButtons[win.TAB_ADVENTURE]:GetText()))
  ck(win.tabButtons[win.TAB_ABILITIES]:GetText() == "Abilities |cff20ff20(" .. n .. ")|r", "the Abilities button's count: " .. tostring(win.tabButtons[win.TAB_ABILITIES]:GetText()))
  _labels = { { win.tabButtons[win.TAB_ADVENTURE]:GetText(), win.tabButtons[win.TAB_ADVENTURE]._w }, { win.tabButtons[win.TAB_ABILITIES]:GetText(), win.tabButtons[win.TAB_ABILITIES]._w } }
  win:SetCompact(true); win:RefreshLight()
  ck(win.roundTabs[win.TAB_ADVENTURE].label:GetText() == want, "the round Adventure tab's badge: " .. tostring(win.roundTabs[win.TAB_ADVENTURE].label:GetText()))
  win:SetCompact(false)
  -- one rank trained: one fewer
  local s1 = T:AbilitySteps(T.db.class)[1]
  T.db.coins = 1000000
  if s1.learn then T:LearnAbility(T.db.class, s1.ab.key) else T:TrainAbility(T.db.class, s1.ab.key) end
  win:Refresh()
  ck(T:AbilityReadyCount() == n - 1 and win.tabButtons[win.TAB_ADVENTURE]:GetText() == "Adventure |cff20ff20(" .. (n - 1) .. ")|r", "one fewer after a train: " .. tostring(win.tabButtons[win.TAB_ADVENTURE]:GetText()))
  -- nothing ready: no badge
  T:TrainAllAbilities(T.db.class)
  win:Refresh()
  ck(T:AbilityReadyCount() == 0, "all trained")
  ck(win.tabButtons[win.TAB_ADVENTURE]:GetText() == "Adventure" and win.tabButtons[win.TAB_ABILITIES]:GetText() == "Abilities", "no badge at 0: " .. tostring(win.tabButtons[win.TAB_ADVENTURE]:GetText()))
  win:SetCompact(true); win:RefreshLight()
  ck(win.roundTabs[win.TAB_ADVENTURE].label:GetText() == "Adventure", "no round badge at 0")
  win:SetCompact(false)
  -- a level up opens more: the badge comes back
  T:CD().level = 60
  win:Refresh()
  local n2 = T:AbilityReadyCount()
  ck(n2 > 0 and win.tabButtons[win.TAB_ADVENTURE]:GetText():find("(" .. n2 .. ")", 1, true), "a level up brings the badge back: " .. n2)
  -- the level-up notice says where the page is
  T:CD().level = 57
  T:CD().abilityRanks = {}
  local txt = T:AbilityLevelText(T.db.class, 56) or T:AbilityLevelText(T.db.class, 52) or ""
  ck(txt:find("Click Abilities at the top of the Adventure tab to ", 1, true) and not txt:find("Abilities page", 1, true), "the level-up notice: " .. txt)
  -- tooltips: plain text
  local function tip(b)
    local lines = {}
    local add = GameTooltip.AddLine
    GameTooltip.AddLine = function(_, t) lines[#lines + 1] = t end
    b.scripts.OnEnter(b)
    GameTooltip.AddLine = add
    return table.concat(lines, " ")
  end
  for _, b in ipairs({ win.tabButtons[win.TAB_ABILITIES], win.viewButtons[win.TAB_ADVENTURE] }) do
    local t = tip(b)
    ck(#t > 20 and not t:find("!", 1, true) and not t:find("\226\128\148", 1, true), "plain tooltip: " .. t)
  end
'''


OLDSAVE = r'''
  local T = TapCatForever
  fails = {}
  function ck(c, m) if not c then fails[#fails + 1] = m end end
  -- a 1.9.1 save: compact, the menu folded, the pane hidden; no tab saved anywhere
  T.db.ui.winCompact = true; T.db.ui.compactMenu = true; T.db.ui.winPaneHidden = true
  T.window = nil
  T:CreateWindow()
  local win = T.window
  win:Show(); win:Refresh()
  ck(win.tab == win.TAB_ADVENTURE and win.subTab == nil, "an old save opens on the Adventure tab's fight: " .. tostring(win.tab) .. " " .. tostring(win.subTab))
  ck(win.parts.pages[win.TAB_ADVENTURE]:IsShown() and not win.parts.pages[win.TAB_ABILITIES]:IsShown(), "an old save: the fight shows")
  local n = 0
  for _ in pairs(win.roundTabs) do n = n + 1 end
  ck(win:IsCompact() and n == 8 and not win.roundTabs[win.TAB_ABILITIES], "an old compact save: eight round tabs, none for Abilities: " .. n)
  ck(win.compactMenuButton.text:GetText() == "Adventure", "an old save's menu: " .. tostring(win.compactMenuButton.text:GetText()))
  win:SelectTab(3)
  ck(win.tab == win.TAB_ADVENTURE and win.subTab == win.TAB_ABILITIES and win.parts.pages[3]:IsShown(), "an old save: tab 3 is the abilities page")
  ck(win.compactMenuButton.text:GetText() == "Adventure: Abilities", "an old save's menu on the abilities page: " .. tostring(win.compactMenuButton.text:GetText()))
'''


def check(seed, load_addon):
    lua = load_addon()
    run(lua, "rows", ROWS)
    labels = lua.eval("_labels")
    for i in range(1, len(labels) + 1):
        text, w = labels[i][1], labels[i][2]
        assert est_width(text) <= w - 10, "abilities in Adventure: tab label %r (about %.1f) fits %s" % (text, est_width(text), w)
    lua = load_addon()
    run(lua, "ways in", WAYS)
    lua = load_addon()
    run(lua, "badge", BADGE)
    labels = lua.eval("_labels")
    for i in range(1, len(labels) + 1):
        text, w = labels[i][1], labels[i][2]
        assert est_width(text) <= w - 10, "abilities in Adventure: label with its count %r (about %.1f) fits %s" % (text, est_width(text), w)
    lua = load_addon()
    lua.execute(RECORDER + OLDSAVE)
    f = lua.eval("fails")
    lines = [f[i] for i in range(1, len(f) + 1)]
    assert not lines, "abilities in Adventure (old save): %d failed: %s" % (len(lines), " || ".join(lines[:12]))
    print("abilities in Adventure section (eight tabs in rows of four, compact rows, the Abilities button on the switch row, every way in, the way back, the badge, the notice, plain text, an old save): all checks passed")

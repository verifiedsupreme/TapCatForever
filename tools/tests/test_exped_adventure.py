# 1.9.2: Expeditions is inside the Adventure tab too (UI.lua, UI_Expeditions.lua, UI_Window.lua, Expeditions.lua,
# PartyExpeditions.lua, WelcomeBack.lua, Core.lua). The Adventure tab holds three views, the fight, Abilities and
# Expeditions, picked by a switch row at the top of its page; tab 4 is a folded tab like Abilities (win.tab is the
# Adventure tab, win.subTab TAB_EXPEDITIONS). Checked here:
# - the tab rows: eight text tabs in two even rows of four, each as wide as the 560 page, every label (with its
#   count) inside its tab, full and narrow; the compact round tabs: eight, four over four, spread evenly
# - the switch row: Fight, Abilities and Expeditions, the same size side by side as wide as the fight panel, over
#   the three views' pages (each 19 lower than the other pages); it shows only on the Adventure tab and not under a
#   takeover; the view shown is the lit button; each view's content still fits its page (ten ability rows, nine
#   trips, the party view's Invite button)
# - every way in lands on the Expeditions view: SelectTab(4) and SelectTab(TAB_EXPEDITIONS), by its name in
#   tabNames, TCF:OpenExpeditions() with the window closed (and "party"), /tcf expeditions and /tcf exp (and
#   /tcf abilities), the switch row's button, compact (the menu says "Adventure: Expeditions", the character view
#   closes). (1.9.2) The Welcome back card has one Collect button and no rows to open (feat/welcome-simple).
# - Claim, Again and Send again keep the view; a party coming home (OpenExpeditions("party") opens the Party
#   view); the notices and the invite say "Expeditions on the Adventure tab"
# - the fight runs on behind the Expeditions view, and switching views never stops it
# - the badges: a trip home shows on Solo, the Expeditions button and (added to the abilities count) the Adventure
#   tab and its round tab; a party invite adds one (Party (1)); the tooltips say which is which; gone at 0; an
#   invite arriving updates the tab at once
# - the Adventure guide (Help) names the switch row
# - player text: no exclamation marks, no em dashes
# - an old (1.9.1) save opens on the Adventure fight with eight round tabs, and tab 4 lands on Expeditions
# - (review) with a friend, end to end: the invite counts on Bob's Adventure tab at once, he gets to it by the tab
#   and the switch row, accepts in the Party view and stays there, the trip comes home (the notice, the count),
#   the tab and the Expeditions button land on Party again and Claim keeps the view and clears the count; OpenExpeditions from the Casino,
#   over the Fargodeep Claim's takeover and in the narrow window; the free party slot's text clear of its icon
import os, importlib.util
_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("test_winpane", os.path.join(_here, "test_winpane.py"))
_pane = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_pane)
RECORDER = _pane.RECORDER
_spec2 = importlib.util.spec_from_file_location("test_abil_adventure", os.path.join(_here, "test_abil_adventure.py"))
_abil = importlib.util.module_from_spec(_spec2); _spec2.loader.exec_module(_abil)
est_width = _abil.est_width
_spec3 = importlib.util.spec_from_file_location("test_party_expeditions", os.path.join(_here, "test_party_expeditions.py"))
_party = importlib.util.module_from_spec(_spec3); _spec3.loader.exec_module(_party)


SETUP = r'''
  local T = TapCatForever
  T:CreateWindow()
  local win = T.window
  local P = win.parts
  local C = T.WIN_COMPACT
  fails = {}
  function ck(c, m) if not c then fails[#fails + 1] = m end end
  function near(a, b) return type(a) == "number" and type(b) == "number" and math.abs(a - b) < 1e-6 end
  -- every ability learned and trained: no abilities count unless a test makes one
  T.db.coins = 50000000
  T:CD().level = 60
  for _, ab in ipairs(T.ABILITIES[T.db.class]) do T:LearnAbility(T.db.class, ab.key) end
  T:TrainAllAbilities(T.db.class)
  T.db.coins = 1000
  -- the lit button: LockHighlight / UnlockHighlight remembered
  for _, b in pairs(win.tabButtons) do
    b.LockHighlight = function(s) s._lit = true end
    b.UnlockHighlight = function(s) s._lit = false end
  end
  for _, b in pairs(win.viewButtons) do
    b.LockHighlight = function(s) s._lit = true end
    b.UnlockHighlight = function(s) s._lit = false end
  end
  function onView(view, m)
    local pg = P.pages
    local sub = view ~= win.TAB_ADVENTURE and view or nil
    ck(win.tab == win.TAB_ADVENTURE and win.subTab == sub, m .. ": the Adventure tab's view " .. view .. " (" .. tostring(win.tab) .. ", " .. tostring(win.subTab) .. ")")
    ck(win:PageIndex() == view, m .. ": PageIndex " .. tostring(win:PageIndex()))
    for i, p in pairs(pg) do ck((i == view) == (p:IsShown() and true or false), m .. ": page " .. i .. (i == view and " shows" or " hidden")) end
    ck(win:IsShown(), m .. ": the window is open")
    ck(win.viewBar:IsShown(), m .. ": the switch row shows")
    for i, b in pairs(win.viewButtons) do ck((b._lit and true or false) == (i == view), m .. ": the lit view button " .. i) end
    ck(win.tabButtons[win.TAB_ADVENTURE]._lit == true, m .. ": the Adventure tab is lit")
  end
  function onExp(m, sv)
    onView(win.TAB_EXPEDITIONS, m)
    if sv then ck(win.expView == sv, m .. ": the " .. sv .. " view (" .. tostring(win.expView) .. ")") end
    local s = win.expSwitch
    if s and win.expView then ck((s.partyPage:IsShown() and true or false) == (win.expView == "party"), m .. ": Solo or Party shows as picked") end
  end
  function click(b) b.scripts.OnClick(b) end
  function tip(b)
    local lines = {}
    local add = GameTooltip.AddLine
    GameTooltip.AddLine = function(_, t) lines[#lines + 1] = t end
    b.scripts.OnEnter(b)
    GameTooltip.AddLine = add
    return lines
  end
  function plain(t) return type(t) == "string" and not t:find("!", 1, true) and not t:find("\226\128\148", 1, true) end
'''


def run(lua, name, body):
    lua.execute(RECORDER + SETUP + body)
    f = lua.eval("fails")
    lines = [f[i] for i in range(1, len(f) + 1)]
    if lines:
        raise AssertionError("expeditions in Adventure (%s): %d failed: %s" % (name, len(lines), " || ".join(lines[:12])))


ROWS = r'''
  win:Show(); win:SelectTab(win.TAB_GEAR)
  local order = win.tabOrder
  ck(#order == 8, "eight text tabs in the rows: " .. #order)
  for _, i in ipairs(order) do ck(i ~= win.TAB_ABILITIES and i ~= win.TAB_EXPEDITIONS, "no Abilities or Expeditions in the rows") end
  ck(win.tabRows and #win.tabRows == 2 and win.tabRows[1] == 4 and win.tabRows[2] == 4, "two rows of four")
  ck(win.foldedTabs[win.TAB_EXPEDITIONS] == win.TAB_ADVENTURE and win.foldedTabs[win.TAB_ABILITIES] == win.TAB_ADVENTURE, "both folded into Adventure")
  local function rowsCheck(mode)
    local k, w0 = 0
    for row, n in ipairs(win.tabRows) do
      local y, ends
      for col = 1, n do
        k = k + 1
        local b = win.tabButtons[order[k]]
        local p = _pt(b, "BOTTOMLEFT")
        ck(b:IsShown(), mode .. ": tab " .. win.tabNames[order[k]] .. " shows")
        ck(p and p[2] == P.right and p[3] == "TOPLEFT", mode .. ": tab " .. win.tabNames[order[k]] .. " sits over the pages")
        if p then
          y = y or p[5]; w0 = w0 or b._w
          ck(p[5] == y and near(b._w, w0), mode .. ": every tab the same size, a row the same height: " .. win.tabNames[order[k]])
          ck(near(p[4], (col - 1) * (w0 + 2.5)), mode .. ": even steps: " .. win.tabNames[order[k]] .. " at " .. p[4])
          ends = p[4] + b._w
        end
        _labels[#_labels + 1] = { b:GetText() or "", b._w or 0 }
      end
      ck(near(ends, 560), mode .. ": row " .. row .. " ends at the page's right edge: " .. tostring(ends))
      ck((row == 1 and y == 31) or (row == 2 and y == 4), mode .. ": row " .. row .. " height: " .. tostring(y))
    end
    ck(near(w0, (560 - 3 * 2.5) / 4), mode .. ": four to a row: " .. tostring(w0))
  end
  _labels = {}
  -- the widest labels the tabs show: the Adventure tab with a big count, Quests with one
  win.tabButtons[win.TAB_ADVENTURE]:SetText(T.AdventureTabLabel(1234))
  rowsCheck("full")
  win:SetPaneShown(false)
  ck(win.layoutMode == "narrow", "the narrow window")
  rowsCheck("narrow")
  win:SetPaneShown(true)
  -- compact: eight round tabs, four over four, spread evenly
  win:SetCompact(true)
  local n, rows = 0, {}
  for i, b in pairs(win.roundTabs) do
    n = n + 1
    local p = _pt(b, "TOP")
    local r = -p[5] / C.TAB_ROW
    rows[r] = rows[r] or {}
    table.insert(rows[r], p[4])
  end
  ck(n == 8 and not win.roundTabs[win.TAB_EXPEDITIONS] and not win.roundTabs[win.TAB_ABILITIES], "eight round tabs: " .. n)
  ck(rows[0] and rows[1] and #rows[0] == 4 and #rows[1] == 4, "round rows of four and four")
  for r, xs in pairs(rows) do
    table.sort(xs)
    local step = C.CW / #xs
    for c, x in ipairs(xs) do ck(near(x, step * (c - 0.5)), "round row " .. r .. " evenly spread: " .. x) end
  end
  win:SetCompact(false)

  -- the switch row
  local vb = win.viewBar
  local vp = _pt(vb, "TOPLEFT")
  ck(vp and vp[2] == nil and vp[4] == 14 and vp[5] == -3 and vb._w == 532 and vb._h == 18, "the switch row over the top of the page, as wide as the fight panel")
  local views = win.adventureViews
  -- (2.0) four views: Raids after the fight (UI_Raids.lua)
  ck(#views == 4 and views[1] == win.TAB_ADVENTURE and views[2] == win.TAB_RAIDS and views[3] == win.TAB_ABILITIES and views[4] == win.TAB_EXPEDITIONS, "four views: fight, Raids, Abilities, Expeditions")
  local names = { "Fight", "Raids", "Abilities", "Expeditions" }
  local x0, w0
  for k, i in ipairs(views) do
    local b = win.viewButtons[i]
    local p = _pt(b, "TOPLEFT")
    ck(b:GetText() == names[k], "view button " .. k .. ": " .. tostring(b:GetText()))
    ck(p and p[2] == vb and p[5] == 0, "view button " .. k .. " on the row")
    w0 = w0 or b._w
    ck(near(b._w, w0) and b._h == 18, "view buttons the same size")
    if p then ck(near(p[4], (k - 1) * (w0 + 6)), "view button " .. k .. " evenly placed: " .. p[4]); x0 = p[4] + b._w end
    if i ~= win.TAB_ADVENTURE then ck(win.tabButtons[i] == b and b.folded == win.TAB_ADVENTURE, "the old tab's button is its view button: " .. i) end
    -- the page sits under the row
    local pg = P.pages[i]
    local tl, br = _pt(pg, "TOPLEFT"), _pt(pg, "BOTTOMRIGHT")
    ck(tl and tl[2] == P.right and tl[5] == -win.viewTop and br and br[5] == 0, "view " .. i .. "'s page under the row")
    _labels[#_labels + 1] = { names[k] .. " |cff20ff20(1,234)|r", b._w }
  end
  ck(near(x0, 532), "the row's last button ends at its right edge: " .. tostring(x0))
  ck(win.viewTop == 19, "19 for the row")
  -- other pages keep the whole panel
  local gp = _pt(P.pages[win.TAB_GEAR], "TOPLEFT")
  ck(gp == nil, "the Gear page fills the panel")
  -- each view's content fits its page (494 high, less the row)
  local H = 494 - win.viewTop
  T:SetClass("MAGE")
  win:SelectTab(win.TAB_ABILITIES); win:Refresh()
  local rows = T.UI.abilitiesPage.abil.rows
  local r10 = rows[10]
  ck(#T.ABILITIES.MAGE == 10 and r10:IsShown(), "the Mage's ten rows show")
  local p10 = _pt(r10, "TOP")
  ck(p10 and -p10[5] + r10._h <= H - 4, "the tenth ability row fits: " .. tostring(p10 and (-p10[5] + r10._h)) .. " of " .. H)
  local ta = _pt(T.UI.abilitiesPage.abil.trainAll, "TOPRIGHT")
  ck(ta and ta[5] == -6 and -_pt(rows[1], "TOP")[5] >= 50, "Train all above the rows")
  T:SetClass("WARRIOR")
  T.db.coins = 50000000; T:TrainAllAbilities(T.db.class); T.db.coins = 1000
  local trips = win.expTripRows
  local last = trips[#trips]
  local lp = _pt(last, "TOP")
  ck(#trips == #T.EXPEDITIONS and lp and -lp[5] + last._h <= H - 4, "the last trip fits: " .. tostring(lp and (-lp[5] + last._h)) .. " of " .. H)
  local go = win.partyExpUI and win.partyExpUI.go
  local gop = go and _pt(go, "TOPLEFT")
  ck(gop and -gop[5] + go._h <= H - 4, "the party view's Invite button fits")
  local logBottom = P.pages[win.TAB_ADVENTURE].advLogTop + P.pages[win.TAB_ADVENTURE].advLogH
  ck(logBottom <= H - 34 - 4, "the fight log above the status row: " .. logBottom)
  -- shown on the Adventure tab only
  win:SelectTab(win.TAB_GEAR)
  ck(not vb:IsShown(), "no switch row on Gear")
  win:SelectTab(win.TAB_ADVENTURE)
  ck(vb:IsShown(), "the switch row on the fight")
  win:SelectTab(win.TAB_QUESTS)
  ck(not vb:IsShown(), "no switch row on Quests")
  -- not under a takeover (one open over every tab)
  win:SelectTab(win.TAB_EXPEDITIONS)
  local tk = CreateFrame("Frame"); tk.open = true; tk:Hide()
  T.TAKEOVERS = T.TAKEOVERS or {}
  table.insert(T.TAKEOVERS, tk)
  win:SyncTakeovers()
  ck(not vb:IsShown() and not P.pages[win.TAB_EXPEDITIONS]:IsShown(), "a takeover covers the row and the view")
  tk.open = false
  win:SyncTakeovers()
  ck(vb:IsShown() and P.pages[win.TAB_EXPEDITIONS]:IsShown(), "the takeover gone: the row and the view are back")
  table.remove(T.TAKEOVERS)
  -- tooltips
  for _, i in ipairs(views) do
    local l = tip(win.viewButtons[i])
    ck(#l >= 2 and l[1] == names[_] and plain(table.concat(l, " ")), "view button tooltip: " .. table.concat(l, " / "))
  end
  -- the Adventure guide (Help) names the switch row
  win:SelectTab(win.TAB_ADVENTURE)
  T:ShowAdventureGuide(1)
  local gb = P.pages[win.TAB_ADVENTURE].advGuide.body:GetText() or ""
  ck(gb:find("Raids, Abilities and Expeditions", 1, true) and gb:find("keeps fighting while you look at the others", 1, true) and plain(gb), "the guide names the switch row")
  P.pages[win.TAB_ADVENTURE].advGuide:Hide()
  local l = tip(win.tabButtons[win.TAB_ADVENTURE])
  ck(l[1] == "Adventure" and #l == 2 and plain(table.concat(l, " ")), "the Adventure tab's tooltip, nothing waiting: " .. table.concat(l, " / "))
'''

WAYS = r'''
  -- 1. the old tab number
  win:Show()
  win:SelectTab(win.TAB_GEAR)
  win:SelectTab(4)
  onExp("SelectTab(4)")
  win:SelectTab(win.TAB_QUESTS)
  win:SelectTab(win.TAB_EXPEDITIONS)
  onExp("SelectTab(TAB_EXPEDITIONS)")
  -- by its name, as code that looks tabs up by name does
  win:SelectTab(win.TAB_GEAR)
  for i, nm in ipairs(win.tabNames) do if nm == "Expeditions" then win:SelectTab(i) end end
  onExp("by name")
  -- every tab in turn, as the harness does
  for i = 1, #win.tabButtons do win:SelectTab(i); if i == win.TAB_EXPEDITIONS then onExp("tab sweep") end end
  -- 2. OpenExpeditions with the window closed, and the Party view
  win:Hide(); win:SelectTab(win.TAB_GEAR)
  T:OpenExpeditions()
  onExp("OpenExpeditions with the window closed")
  win:Hide()
  T:OpenExpeditions("party")
  onExp("OpenExpeditions('party')", "party")
  -- 3. (1.9.2) the Welcome back card has one Collect button and no rows to open (feat/welcome-simple): the
  -- Solo view again, as an expeditions notice's way in would have opened it
  win:SelectTab(win.TAB_GEAR); win:Hide()
  T:OpenExpeditions("solo")
  onExp("OpenExpeditions('solo') after the Party view", "solo")
  -- 4. slash commands
  win:Hide(); win:SelectTab(win.TAB_GEAR)
  SlashCmdList.TAPCATFOREVER("expeditions")
  onExp("/tcf expeditions")
  win:SelectTab(win.TAB_GEAR)
  SlashCmdList.TAPCATFOREVER("exp")
  onExp("/tcf exp")
  win:SelectTab(win.TAB_GEAR)
  SlashCmdList.TAPCATFOREVER("abilities")
  onView(win.TAB_ABILITIES, "/tcf abilities")
  ck(T.SLASH_HELP:find("abilities | expeditions", 1, true), "the help line names them")
  local chat = {}
  local chat0 = T.Chat
  T.Chat = function(self, m) chat[#chat + 1] = m end
  SlashCmdList.TAPCATFOREVER("nosuchword")
  T.Chat = chat0
  ck(chat[1] and chat[1]:find("abilities | expeditions", 1, true), "the help line for an unknown word names them: " .. tostring(chat[1]))
  -- 5. the switch row
  win:SelectTab(win.TAB_ADVENTURE)
  onView(win.TAB_ADVENTURE, "the Adventure tab")
  click(win.viewButtons[win.TAB_EXPEDITIONS])
  onExp("the Expeditions button")
  click(win.viewButtons[win.TAB_ABILITIES])
  onView(win.TAB_ABILITIES, "Expeditions to Abilities in one click")
  click(win.viewButtons[win.TAB_EXPEDITIONS])
  click(win.viewButtons[win.TAB_ADVENTURE])
  onView(win.TAB_ADVENTURE, "the Fight button")
  click(win.viewButtons[win.TAB_EXPEDITIONS])
  click(win.tabButtons[win.TAB_ADVENTURE])
  onView(win.TAB_ADVENTURE, "the Adventure tab goes back to the fight")
  click(win.viewButtons[win.TAB_EXPEDITIONS])
  click(win.tabButtons[win.TAB_GEAR])
  ck(win.tab == win.TAB_GEAR and win.subTab == nil and not win.viewBar:IsShown(), "another tab: no switch row")
  -- the window closed and opened again keeps the view
  T:OpenExpeditions(); win:Hide(); win:Show()
  onExp("the window opened again")
  win:SyncTakeovers()
  onExp("after a takeover sync")

  -- 6. Claim, Again and Send again keep the view
  local cls = {}
  for _, c in ipairs(T.CLASSES) do if c.key ~= T.db.class then cls[#cls + 1] = c.key end end
  ck(T:StartExpedition(T.EXPEDITIONS[1].key, { cls[1], cls[2], cls[3] }), "a trip sets out")
  local st = T.db.expeditions
  st.active[1].finish = time() - 1
  win.expView = "solo"
  T:OpenExpeditions(); win:Refresh()
  local r1 = win.expRows[1]
  ck(r1.claim:IsShown(), "Claim shows on a trip home")
  click(r1.claim)
  onExp("after Claim", "solo")
  ck(#st.active == 0, "claimed")
  ck(T:StartExpedition(T.EXPEDITIONS[1].key, { cls[1], cls[2], cls[3] }), "it sets out again")
  st.active[1].finish = time() - 1
  win:Refresh()
  ck(r1.again:IsShown(), "Again shows on a trip home")
  click(r1.again)
  onExp("after Again", "solo")
  ck(#st.active == 1 and st.active[1].finish > time(), "Again claimed it and sent it again")
  win:Refresh()
  -- the trip sent again is under way; a free row's Send again (when it shows) keeps the view too
  for _, r in ipairs(win.expRows) do if r.sendAgain and r.sendAgain:IsShown() and r.sendAgain:IsEnabled() then click(r.sendAgain) end end
  onExp("after Send again", "solo")
  st.active = {}

  -- 7. a party coming home: the notice, OpenExpeditions("party") opens the Party view
  local said = {}
  local print0 = T.Print
  T.Print = function(self, m) said[#said + 1] = m end
  st.group = { place = "sm", len = 1, diff = 1, finish = 0, start = 0, chance = 800, members = { T.db.class }, players = {} }
  T.awayReady = true
  ck(T:GroupExpBackCheck(false), "the party is home")
  ck(said[#said] and said[#said]:find("Open Expeditions on the Adventure tab to claim the rewards.", 1, true) and plain(said[#said]), "the party notice: " .. tostring(said[#said]))
  win:SelectTab(win.TAB_GEAR)
  T:OpenExpeditions("party")
  onExp("a party home: OpenExpeditions('party')", "party")
  st.group = nil
  -- a solo trip home while you play: the notice
  ck(T:StartExpedition(T.EXPEDITIONS[1].key, { cls[1], cls[2], cls[3] }), "a trip for the notice")
  st.active[1].finish = time() - 1
  T:ExpeditionsTick(false)
  ck(said[#said] and said[#said]:find("Open Expeditions on the Adventure tab to claim the rewards.", 1, true) and plain(said[#said]), "the trip notice: " .. tostring(said[#said]))
  T.Print = print0
  st.active = {}
  -- the invite above the cat
  T.GX.inv = { id = "abcdef", fromBase = "bob", from = "Bob", place = "sm", len = 1, diff = 1, state = "invited", cats = { T.db.class }, expires = GetTime() + 50, waitUntil = GetTime() + 60 }
  T.GX.UpdatePrompt()
  local pr = _G.TapCatForeverGroupExpPrompt
  local pt = pr and pr.text:GetText() or ""
  ck(pt:find("More cats: Expeditions on the Adventure tab.", 1, true) and plain(pt), "the invite: " .. pt)
  T.GX.inv = nil
  T.GX.UpdatePrompt()

  -- 8. the fight runs on behind the Expeditions view
  win:SelectTab(win.TAB_ADVENTURE)
  T:AdvStart()
  T:OpenExpeditions()
  onExp("the Expeditions view during a fight")
  local t0
  for _ = 1, 400 do T:AdvTick(0.25); if T.advRun and T.advRun.t then t0 = t0 or T.advRun.t end end
  ck(T:CD().adv.active and T.advRun and T.advRun.t and t0 and T.advRun.t > t0, "the fight runs on behind the Expeditions view")
  click(win.viewButtons[win.TAB_ABILITIES]); click(win.viewButtons[win.TAB_EXPEDITIONS])
  local t1 = T.advRun.t
  for _ = 1, 40 do T:AdvTick(0.25) end
  ck(T:CD().adv.active and T.advRun.t > t1, "switching views never stops it")
  click(win.viewButtons[win.TAB_ADVENTURE])
  onView(win.TAB_ADVENTURE, "back to the running fight")
  ck(T:CD().adv.active, "still fighting on the fight view")
  T:AdvRetreat()

  -- 9. compact: the round Adventure tab, the switch row, the menu and the character view
  win:SetCompact(true)
  win:SelectTab(win.TAB_GEAR)
  T:OpenExpeditions()
  onExp("compact")
  ck(win.roundTabs[win.TAB_ADVENTURE].selected and not win.roundTabs[win.TAB_GEAR].selected, "compact: the Adventure round tab glows")
  click(win.roundTabs[win.TAB_ADVENTURE])
  onView(win.TAB_ADVENTURE, "compact: the Adventure round tab")
  click(win.viewButtons[win.TAB_EXPEDITIONS])
  onExp("compact: the switch row")
  win:ShowCharacterView(true)
  ck(win.compactChar, "the character view")
  T:OpenExpeditions()
  onExp("compact: from the character view")
  ck(not win.compactChar, "the character view closes")
  T.db.ui.compactMenu = true
  win.menuOpen = true; win:ApplyLayout()
  T:OpenExpeditions()
  onExp("compact menu")
  ck(not win.menuOpen, "the menu closes")
  ck(win.compactMenuButton.text:GetText() == "Adventure: Expeditions", "the menu button: " .. tostring(win.compactMenuButton.text:GetText()))
  click(win.viewButtons[win.TAB_ADVENTURE])
  ck(win.compactMenuButton.text:GetText() == "Adventure", "the menu button on the fight: " .. tostring(win.compactMenuButton.text:GetText()))
  T.db.ui.compactMenu = nil
  win:SetCompact(false)
'''

BADGE = r'''
  win:Show(); win:SelectTab(win.TAB_GEAR); win:Refresh()
  local adv, vb = win.tabButtons[win.TAB_ADVENTURE], win.viewButtons
  ck(T:AbilityReadyCount() == 0 and T:ExpeditionsWaiting() == 0, "nothing waiting to start")
  ck(adv:GetText() == "Adventure" and vb[win.TAB_EXPEDITIONS]:GetText() == "Expeditions" and vb[win.TAB_ABILITIES]:GetText() == "Abilities", "no counts at 0: " .. tostring(adv:GetText()))
  -- a solo trip home
  local cls = {}
  for _, c in ipairs(T.CLASSES) do if c.key ~= T.db.class then cls[#cls + 1] = c.key end end
  ck(T:StartExpedition(T.EXPEDITIONS[1].key, { cls[1], cls[2], cls[3] }), "a trip")
  ck(T:StartExpedition(T.EXPEDITIONS[2].key, { cls[4], cls[5], cls[6] }), "and another, still away")
  local st = T.db.expeditions
  st.active[1].finish = time() - 1
  win:Refresh()
  local n, solo, party = T:ExpeditionsWaiting()
  ck(n == 1 and solo == 1 and party == 0, "one trip home: " .. n .. " " .. solo .. " " .. party)
  ck(vb[win.TAB_EXPEDITIONS]:GetText() == "Expeditions |cff20ff20(1)|r", "the Expeditions button: " .. tostring(vb[win.TAB_EXPEDITIONS]:GetText()))
  ck(adv:GetText() == "Adventure |cff20ff20(1)|r", "the Adventure tab: " .. tostring(adv:GetText()))
  T:OpenExpeditions("solo"); win:Refresh()
  ck(win.expSwitch.solo:GetText() == "Solo |cff20ff20(1)|r" and win.expSwitch.party:GetText() == "Party", "Solo (1): " .. tostring(win.expSwitch.solo:GetText()))
  -- ranks ready to train too: the tab adds them up, each button keeps its own
  T:CD().abilityRanks = {}
  win:Refresh()
  local abil = T:AbilityReadyCount()
  ck(abil > 0, "ranks ready: " .. abil)
  ck(adv:GetText() == "Adventure |cff20ff20(" .. (abil + 1) .. ")|r", "the tab adds both: " .. tostring(adv:GetText()))
  ck(vb[win.TAB_ABILITIES]:GetText() == "Abilities |cff20ff20(" .. abil .. ")|r" and vb[win.TAB_EXPEDITIONS]:GetText() == "Expeditions |cff20ff20(1)|r", "each button its own count")
  local l = tip(adv)
  local lt = table.concat(l, " / ")
  ck(l[1] == "Adventure" and lt:find("Abilities: " .. abil .. " ready to train or learn.", 1, true) and lt:find("Expeditions: 1 trip is home to claim.", 1, true) and plain(lt), "the tab's tooltip says which is which: " .. lt)
  local le = table.concat(tip(vb[win.TAB_EXPEDITIONS]), " / ")
  ck(le:find("Expeditions: 1 trip is home to claim.", 1, true) and plain(le), "the Expeditions button's tooltip: " .. le)
  win:SetCompact(true); win:RefreshLight()
  ck(win.roundTabs[win.TAB_ADVENTURE].label:GetText() == "Adventure |cff20ff20(" .. (abil + 1) .. ")|r", "the round tab adds both: " .. tostring(win.roundTabs[win.TAB_ADVENTURE].label:GetText()))
  win:SetCompact(false)
  _labels = { { adv:GetText(), adv._w }, { vb[win.TAB_ABILITIES]:GetText(), vb[win.TAB_ABILITIES]._w }, { vb[win.TAB_EXPEDITIONS]:GetText(), vb[win.TAB_EXPEDITIONS]._w }, { win.expSwitch.solo:GetText(), 74 } }
  T.db.coins = 50000000; T:TrainAllAbilities(T.db.class); T.db.coins = 1000
  -- a party invite: Party (1), and one more on the Expeditions button and the tab, at once (no refresh call)
  win:SelectTab(win.TAB_GEAR); win:Refresh()
  T.GX.inv = { id = "abcdef", fromBase = "bob", from = "Bob", place = "sm", len = 1, diff = 1, state = "invited", cats = { T.db.class }, expires = GetTime() + 50, waitUntil = GetTime() + 60 }
  T.GX.OnChange()
  ck(select(3, T:ExpeditionsWaiting()) == 1, "the invite counts")
  ck(adv:GetText() == "Adventure |cff20ff20(2)|r" and vb[win.TAB_EXPEDITIONS]:GetText() == "Expeditions |cff20ff20(2)|r", "an invite arriving updates the counts: " .. tostring(adv:GetText()))
  local li = table.concat(tip(adv), " / ")
  ck(li:find("a party invite is waiting", 1, true), "the tooltip names the invite: " .. li)
  T:OpenExpeditions("party"); win:Refresh()
  ck(win.expSwitch.party:GetText() == "Party |cff20ff20(1)|r", "Party (1)")
  T.GX.inv = nil
  -- claimed: gone
  st.active[1].finish = time() - 1
  T:ClaimExpedition(1)
  win:Refresh()
  ck(T:ExpeditionsWaiting() == 0 and adv:GetText() == "Adventure" and vb[win.TAB_EXPEDITIONS]:GetText() == "Expeditions" and win.expSwitch.solo:GetText() == "Solo", "claimed: no counts: " .. tostring(adv:GetText()))
  -- a party trip home counts one
  st.group = { place = "sm", len = 1, diff = 1, finish = 0, start = 0, chance = 800, members = { T.db.class }, players = {}, notified = true }
  win:Refresh()
  ck(adv:GetText() == "Adventure |cff20ff20(1)|r" and win.expSwitch.party:GetText() == "Party |cff20ff20(1)|r", "a party trip home: " .. tostring(adv:GetText()))
  ck(table.concat(T:ExpeditionsWaitingLines(), " "):find("your party trip is home to claim", 1, true), "its line")
  st.group = nil
'''

OLDSAVE = r'''
  local T = TapCatForever
  fails = {}
  function ck(c, m) if not c then fails[#fails + 1] = m end end
  -- a 1.9.1 save: compact, the menu folded, the pane hidden, the Party view picked last; no tab saved anywhere
  T.db.ui.winCompact = true; T.db.ui.compactMenu = true; T.db.ui.winPaneHidden = true
  T.window = nil
  T:CreateWindow()
  local win = T.window
  win:Show(); win:Refresh()
  ck(win.tab == win.TAB_ADVENTURE and win.subTab == nil, "an old save opens on the Adventure tab's fight: " .. tostring(win.tab) .. " " .. tostring(win.subTab))
  ck(win.parts.pages[win.TAB_ADVENTURE]:IsShown() and not win.parts.pages[win.TAB_EXPEDITIONS]:IsShown(), "an old save: the fight shows")
  local n = 0
  for _ in pairs(win.roundTabs) do n = n + 1 end
  ck(win:IsCompact() and n == 8 and not win.roundTabs[win.TAB_EXPEDITIONS], "an old compact save: eight round tabs, none for Expeditions: " .. n)
  win:SelectTab(4)
  ck(win.tab == win.TAB_ADVENTURE and win.subTab == win.TAB_EXPEDITIONS and win.parts.pages[4]:IsShown(), "an old save: tab 4 is the Expeditions view")
  ck(win.compactMenuButton.text:GetText() == "Adventure: Expeditions", "an old save's menu: " .. tostring(win.compactMenuButton.text:GetText()))
  win:SetCompact(false); win:SetPaneShown(true)
  ck(win.viewBar:IsShown() and win.layoutMode == "full", "back to the full window, the switch row shows")
'''



MORE = r"""
  local T = TapCatForever
  -- font strings remember their points too (the slot's text below)
  local cf = CreateFrame
  CreateFrame = function(...)
    local f = cf(...)
    local cfs = f.CreateFontString
    f.CreateFontString = function(s, ...)
      local fs = cfs(s, ...)
      fs.ClearAllPoints = function(x) x._pts = {} end
      fs.SetPoint = function(x, p, rel, rp, px, py)
        x._pts = x._pts or {}
        if type(rel) == "number" then rel, rp, px, py = nil, p, rel, rp end
        x._pts[#x._pts + 1] = { p, rel, rp or p, px or 0, py or 0 }
      end
      return fs
    end
    return f
  end
  T:CreateWindow(); local w = T.window; w:Show()
  local out = {}
  w:SelectTab(w.TAB_CASINO)
  T:OpenExpeditions()
  if not (w.subTab == w.TAB_EXPEDITIONS and w.viewBar:IsShown() and w.parts.pages[w.TAB_EXPEDITIONS]:IsShown()) or w:IsWideView() then out[#out + 1] = "from the Casino" end
  T:OpenMine()
  local tk = w:Takeover()
  if not tk then out[#out + 1] = "the Claim's takeover opens" end
  T:OpenExpeditions()
  if not (w.subTab == w.TAB_EXPEDITIONS and w.viewBar:IsShown() and w.parts.pages[w.TAB_EXPEDITIONS]:IsShown() and not w:Takeover()) then out[#out + 1] = "over the Claim's takeover" end
  w:SelectTab(w.TAB_PROFESSIONS)
  if w:Takeover() ~= tk or w.viewBar:IsShown() then out[#out + 1] = "the Claim waits on Professions, no switch row there" end
  T:OpenAbilities()
  if not (w.subTab == w.TAB_ABILITIES and w.viewBar:IsShown() and not w:Takeover()) then out[#out + 1] = "Abilities over the Claim" end
  w:SetPaneShown(false); T:OpenExpeditions("party")
  if w.layoutMode ~= "narrow" or not w.viewBar:IsShown() or w.expView ~= "party" then out[#out + 1] = "narrow" end
  w:SetPaneShown(true)
  -- the free party slot: its text right of the (greyed) icon
  local s = w.expPartySlot
  local p = s and s.empty and s.empty._pts and s.empty._pts[1]
  if not (s.empty:IsShown() and p and p[2] == s.icon and p[3] == "RIGHT") then out[#out + 1] = "the free party slot's text clear of its icon" end
  return table.concat(out, "; ")
"""


def friend(seed, load_addon):
    # two clients in a group (test_party_expeditions.py's Net): Alice invites, Bob answers through the view
    ck = _party.ck
    net = _party.Net(load_addon, seed + 11)
    net.add("Alice", cls="MAGE", level=25); net.add("Bob", cls="WARRIOR", level=25)
    net.group(["Alice", "Bob"])
    for n in ("Alice", "Bob"):
        net.ex(n, "local T = TapCatForever; T:CreateWindow(); T.window:Show(); T.window:SelectTab(T.window.TAB_GEAR); T.db.coins = 50000000; "
                  "for _, ab in ipairs(T.ABILITIES[T.db.class]) do if ab.level <= T:CD().level then T:LearnAbility(T.db.class, ab.key) end end; "
                  "T:TrainAllAbilities(T.db.class); T.awayReady = true; T.window:Refresh()")
    W = "TapCatForever.window"
    adv = W + ".tabButtons[" + W + ".TAB_ADVENTURE]:GetText()"
    ui = W + ".partyExpUI"
    view = lambda n: (net.ev(n, W + ".tab"), net.ev(n, W + ".subTab"), net.ev(n, W + ".expView"))
    ck(net.ev("Bob", adv) == "Adventure", "with a friend: nothing waiting for Bob: %s" % net.ev("Bob", adv))
    net.ex("Alice", "TapCatForever:OpenExpeditions('party')")
    net.ex("Alice", "%s.go.scripts.OnClick(%s.go)" % (ui, ui))
    net.pump(1)
    ck(net.ev("Bob", "_inv('state')") == "invited", "with a friend: Bob is invited")
    ck(net.ev("Bob", adv) == "Adventure |cff20ff20(1)|r" and net.ev("Bob", W + ".tab") == 1, "with a friend: the invite counts on Bob's Adventure tab, he stays on Gear: %s" % net.ev("Bob", adv))
    net.ex("Bob", "local w = %s; local b = w.tabButtons[w.TAB_ADVENTURE]; b.scripts.OnClick(b); local e = w.viewButtons[w.TAB_EXPEDITIONS]; e.scripts.OnClick(e); "
                  "local p = w.expSwitch.party; p.scripts.OnClick(p)" % W)
    ck(view("Bob") == (2, 4, "party") and net.ev("Bob", ui + ".inv:IsShown()"), "with a friend: the tab, Expeditions, Party: the invite: %s" % (view("Bob"),))
    net.ex("Bob", "local y = %s.inv.yes; y.scripts.OnClick(y)" % ui)
    net.pump(70)
    ck(net.ev("Bob", "_g('id')") is not None and view("Bob") == (2, 4, "party"), "with a friend: accepted, still on the Party view")
    ck(net.ev("Bob", adv) == "Adventure", "with a friend: no count while the party is away: %s" % net.ev("Bob", adv))
    net.ex("Bob", "TapCatForever.window:SelectTab(1); _said = {}; local p0 = TapCatForever.Print; TapCatForever.Print = function(s, m, ...) _said[#_said + 1] = m; return p0(s, m, ...) end")
    net.pump(5 * 3600, dt=60)
    said = net.ev("Bob", "table.concat(_said, ' || ')")
    ck("Open Expeditions on the Adventure tab to claim the rewards." in said and "!" not in said, "with a friend: the coming home notice: %s" % said)
    net.ex("Bob", W + ":Refresh()")
    ck(net.ev("Bob", adv) == "Adventure |cff20ff20(1)|r", "with a friend: home, one to claim: %s" % net.ev("Bob", adv))
    net.ex("Bob", "local w = %s; local b = w.tabButtons[w.TAB_ADVENTURE]; b.scripts.OnClick(b); local e = w.viewButtons[w.TAB_EXPEDITIONS]; e.scripts.OnClick(e)" % W)
    ck(view("Bob") == (2, 4, "party") and net.ev("Bob", ui + ".slot.claim:IsShown()"), "with a friend: the tab and the Expeditions button land on Party again, with Claim: %s" % (view("Bob"),))
    net.ex("Bob", "local c = %s.slot.claim; c.scripts.OnClick(c)" % ui)
    ck(view("Bob") == (2, 4, "party") and net.ev("Bob", adv) == "Adventure" and net.ev("Bob", W + ".expSwitch.party:GetText()") == "Party",
       "with a friend: claimed on the view, the counts gone: %s" % net.ev("Bob", adv))
    lua = load_addon()
    lua.execute(RECORDER)
    r = lua.execute(MORE)
    assert not r, "expeditions in Adventure (more ways in): " + r


def check(seed, load_addon):
    lua = load_addon()
    run(lua, "rows", ROWS)
    labels = lua.eval("_labels")
    for i in range(1, len(labels) + 1):
        text, w = labels[i][1], labels[i][2]
        assert est_width(text) <= w - 10, "expeditions in Adventure: label %r (about %.1f) fits %s" % (text, est_width(text), w)
    lua = load_addon()
    run(lua, "ways in", WAYS)
    lua = load_addon()
    run(lua, "badges", BADGE)
    labels = lua.eval("_labels")
    for i in range(1, len(labels) + 1):
        text, w = labels[i][1], labels[i][2]
        assert est_width(text) <= w - 10, "expeditions in Adventure: label with its count %r (about %.1f) fits %s" % (text, est_width(text), w)
    lua = load_addon()
    lua.execute(RECORDER + OLDSAVE)
    f = lua.eval("fails")
    lines = [f[i] for i in range(1, len(f) + 1)]
    assert not lines, "expeditions in Adventure (old save): %d failed: %s" % (len(lines), " || ".join(lines[:12]))
    friend(seed, load_addon)
    print("expeditions in Adventure section (eight tabs in two even rows, compact four over four, the switch row and the views under it, every way in, the notices, the fight running behind, the two counts, an old save, a party with a friend end to end): all checks passed")

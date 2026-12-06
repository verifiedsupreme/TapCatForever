# 1.8.0 merge review fixes:
#   - the Professions header: the mini-game buttons fold into one Mini-games button (a small panel holds
#     them) when they would reach the Trade Gold readout; the gold uses its smaller font when even that
#     row reaches it; buttons that fit stay in the row
#   - one takeover at a time: opening a game (or /tcf delve) closes the one that is open, and a running
#     dive asks first and keeps the window
#   - a cache's Pouch: the Prize Tickets for the Ticket Jar, or the TapCoins a full Jar pays, or the Trade
#     Gold past the week's Pouches, are named in the cache's chat line and the Dive Report, and the
#     report's totals count them
#   - the "Into the Deep" Trade Quest says a dive has to dig down at least one row
def check(seed, load_addon):
    _header(seed, load_addon)
    _takeovers(seed, load_addon)
    _caches(seed, load_addon)
    print("merge 1.8.0 review section (header folds the mini-game buttons, gold font when crowded, one takeover "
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


def _header(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  cat("MAGE")
  T:CreateWindow()
  local win = T.window
  win:Show()
  win:SelectTab(win.TAB_PROFESSIONS)
  local page = win.parts.pages[win.TAB_PROFESSIONS]
  -- the client's sizes: the page 560 wide, the header's own buttons, a 9-letter name and a gold amount
  local nameW, goldW = 70, 69
  page.GetWidth = function() return 560 end
  page.helpBtn.GetWidth = function() return 54 end
  page.bagBtn.GetWidth = function() return 48 end
  page.monumentBtn.GetWidth = function() return 24 end
  page.deepdelveBtn.GetWidth = function() return 30 end
  local games = { page.psBtn, page.huntBtn, page.groveBtn, page.kitchenBtn }
  for _, b in ipairs(games) do b.GetWidth = function() return 24 end end
  page.profName.GetStringWidth = function() return nameW end
  page.goldText.GetStringWidth = function() return goldW end
  win:Refresh()
  local fly, more = page.gamesFly, page.gamesBtn
  -- a new cat: every game's free try is unused, so all four buttons are there, folded
  for _, b in ipairs(games) do ck(b:IsShown() and b.headerFolded, "a new cat's game buttons are there, folded") end
  ck(more and more:IsShown() and not fly:IsShown(), "one Mini-games button, its panel closed")
  local x, goldX = T.UI.PG.HeaderRow(page)
  ck(x == 450 and goldX == 560 - 14 - goldW, "the row: " .. tostring(x) .. " " .. tostring(goldX))
  ck(page.headerCrowded and page.goldText.small, "the row still reaches the gold: its smaller font")
  -- the panel opens, and a game clicked there closes it and opens the game
  more.scripts.OnClick(more)
  ck(fly:IsShown(), "the panel opens")
  page.psBtn.scripts.OnClick(page.psBtn)
  ck(not fly:IsShown(), "a game clicked in the panel closes it")
  ck(win:Takeover() and win:Takeover() == T.UI.PS.view, "and opens its game")
  win:Takeover():Close(true)
  -- a short name and amount: the folded row clears the gold, which keeps its big font
  nameW, goldW = 50, 50
  win:Refresh()
  ck(more:IsShown() and not page.headerCrowded and not page.goldText.small, "the gold's big font with room")
  -- room for every shown button (two of them): they stay in the row, no Mini-games button
  T:HuntState().freeTry = true
  T:KitchenState().freeTry = true
  nameW, goldW = 20, 20
  win:Refresh()
  ck(page.psBtn:IsShown() and page.groveBtn:IsShown() and not page.huntBtn:IsShown() and not page.kitchenBtn:IsShown(), "two buttons left")
  ck(not page.psBtn.headerFolded and not page.groveBtn.headerFolded and not more:IsShown(), "both in the row")
  ck(page.psBtn.headerAnchor == page.deepdelveBtn and page.groveBtn.headerAnchor == page.psBtn, "chained after Deepdelve")
  -- a long name again: one button alone never folds (the Mini-games button would take the same room)
  T:GroveState().freeTry = true
  nameW, goldW = 70, 69
  win:Refresh()
  ck(not page.psBtn.headerFolded and not more:IsShown() and page.psBtn.headerAnchor == page.deepdelveBtn, "one button stays in the row")
  ck(page.headerCrowded and page.goldText.small, "the gold's smaller font")
  -- the dive quest says a dive has to dig
  for _, q in ipairs(DD.QUEST_DAILY) do
    if q[1] == "Into the Deep" then ck(q[2] == "Finish %s Deepdelve dive(s) of 30 seconds or more that dig down at least one row.", "the dive quest: " .. q[2]) end
  end
''', "header")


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

# 1.8.0 without the profession mini-games and the old Deepdelve (taken out before the release; a new mine
# comes in 1.9.0). Checks:
#   - nothing of them is left: no Deepdelve button or mini-game card in the Professions header and views,
#     no /tcf delve, no take-over views, no game boards on the Leaderboard, no side perks in the Renown
#     shop, no Monument friezes or decorations, no hooks, quests, test boosts, cosmetics, sets, companion
#     or titles of theirs
#   - the shared views are as they were before them: the Professions header (Help, Bag, Monument), the
#     Kitchen's recipe list (1.9.1: 14 apart from 114, 14 high, the upgrades at 384), Tailoring's 7 recipes a
#     page, the Hunting Grounds and other spots 6 a page, the garden's potion line 520 wide, the 10
#     Professions boards
#   - a save from the 1.8.0 test build that played them (tools/tests/fixtures/save_180test.lua, made by
#     tools/tests/make_save_180test.py): it loads, every page draws, its games' data stay as they were,
#     their titles, cosmetics and companion aren't listed (1.9.2: the cosmetics' ids stay in the save), their quests give their places to new ones,
#     and Leaderboard entries with their numbers still read
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_deathroll as TD


def check(seed, load_addon):
    _gone(seed, load_addon)
    _views(seed, load_addon)
    _save(seed, load_addon)
    print("1.8.0 without the mini-games and the old Deepdelve (none of their buttons, cards, views, boards, perks, "
          "friezes, hooks, quests, boosts, cosmetics or titles; the Professions header, Kitchen list, Tailoring and "
          "spot pages, potion line and Professions boards as before; a test build save loads, keeps its games' "
          "data untouched and lists none of their rewards): all checks passed")


PRELUDE = r'''
  local T = TapCatForever
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local printed = {}
  T.Print = function(self, m) printed[#printed + 1] = tostring(m) end
  T.Chat = function(self, m) printed[#printed + 1] = tostring(m) end   -- (1.9.1) slash command replies
  T.db.ui = T.db.ui or {}; T.db.ui.testMode = true
  local function cat(class) T.db.class = class; T.tradeClass = nil end
  local function learn(on) T:ProfState().runEarned = on and 1e17 or 0 end
  -- words from the removed features that no text the window draws may hold
  -- (not "Geode", "Grove" or "Delve" alone: Galgann's Geode Staff, Crown of the Grove and Delve Blackrock Depths stay)
  local WORDS = { "Deepdelve", "Deep Delve", "Mini-game", "mini-game", "Pattern Stitch", "Rare Hunt", "Cross-Pollination",
    "Rush Hour", "Nectar", "Grove Mastery", "Thimble", "Kitchen Star", "geode", "Fargodeep", "Ragnaros's chamber",
    "Firelord's Heat", "Practice", "practice", "Bless a plot", "frieze", "Frieze" }
  local function badText(t)
    if type(t) ~= "string" then return nil end
    for _, w in ipairs(WORDS) do if t:find(w, 1, true) then return w end end
  end
'''


def _run(lua, body, what):
    r = lua.execute(PRELUDE + body + "\n  return table.concat(fails, '; ')")
    if r:
        raise AssertionError("1.8.0 without the mini-games, %s: %s" % (what, r))


def _gone(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r"""
  -- their code and data
  for _, k in ipairs({ "DD", "PG", "PS", "HUNT", "GROVE", "KITCHEN", "LB_GAME_STATS", "LB_GAME_BOARD",
      "LeaderboardAddGameStat", "MONUMENT_DECOR", "MONUMENT_FRIEZES", "MonumentAddDecor", "TRADE_MERGERS", "ITEM_SOURCE_LINES",
      "GARDEN_SPEED_HOOKS", "GARDEN_HARVEST_HOOKS", "MASTERWORK_BONUS", "MASTERWORK_USED", "RARE_FIND_HOOKS",
      "DeepdelveState", "PGState", "OpenCrossPollination" }) do
    ck(T[k] == nil, "no TapCatForever." .. k)
  end
  for _, k in ipairs({ "PG", "DD", "PS", "HUNT", "GV", "KITCHEN", "DeepdelveHeader", "DeepdelveVeinsCard", "GroveBlessClick",
      "GrovePlotTip", "GroveGardenAttach", "GroveGardenRefresh", "PSGuildAttach", "PSGuildRefresh" }) do
    ck(T.UI[k] == nil, "no TapCatForever.UI." .. k)
  end
  -- their cosmetics, sets, companion and Renown perks
  for id, it in pairs(T.ITEMS) do
    ck(not (it.deepdelveSet or it.source == "grove" or it.source == "kitchen" or it.source == "patternstitch" or it.source == "rarehunt"),
      "a removed game's cosmetic: " .. id)
    ck(not badText(it.name), "a cosmetic's name: " .. tostring(it.name))
  end
  for _, def in ipairs(T.COSMETIC_SETS) do ck(not def.deepdelve and def.key ~= "ddreg" and def.key ~= "thunt", "a removed set: " .. def.key) end
  ck(T.COMPANION_BY_KEY.bobbin == nil, "no Bobbin")
  for _, p in ipairs(T.RENOWN_PERKS) do ck(not p.side and not p.can and p.key ~= "nimble" and p.key ~= "apiarist", "a side perk: " .. p.key) end
  -- their quests and test boosts
  for _, kind in ipairs({ "daily", "weekly" }) do
    for _, t in ipairs(T.QUEST_TEMPLATES[kind]) do
      ck(T.QUEST_COUNTERS[t[3]] and not badText(t[1]) and not badText(t[2]), "a quest of theirs: " .. t[1])
    end
  end
  for _, g in ipairs(T.TEST_BOOST_GROUPS) do ck(not badText(g) and g ~= "The Rare Hunt" and g ~= "Mini-games", "a test boost group: " .. g) end
  for _, b in ipairs(T.TEST_BOOSTS) do ck(not badText(b.label), "a test boost: " .. tostring(b.label)) end
  -- their Leaderboard boards: the 10 Professions boards (Trade Gold, Renown, Tycoons and 7 skills), and (1.9.0)
  -- the new mine's two (deepest row and blocks dug)
  ck(#T.LB_PROF_BOARDS == 15 and T.LB_PROF_BOARDS[11][1] == "minedeep" and T.LB_PROF_BOARDS[12][1] == "mineblocks" and T.LB_PROF_BOARDS[13][1] == "collector"
    and T.LB_PROF_BOARDS[14][1] == "sollevel" and T.LB_PROF_BOARDS[15][1] == "soldaily", "15 Professions boards (1.9.1: the Faire's Collector Level; 1.9.2: Solitaire's two): " .. #T.LB_PROF_BOARDS)
  for _, pb in ipairs(T.LB_PROF_BOARDS) do ck(pb[1] ~= "delve" and not pb.stat, "a game board: " .. tostring(pb[1])) end
  -- the slash command
  local was = #printed
  SlashCmdList.TAPCATFOREVER("delve")
  local said = table.concat(printed, " ", was + 1)
  ck(said:find("/tapcat - open window", 1, true) and not said:find("delve", 1, true), "/tcf delve only shows the commands: " .. said)
  -- the window: no take-over views of theirs (1.9.0 brings the plumbing back for the mine screen only),
  -- checked once the window and the mine screen are made
  T:CreateWindow()
  local win = T.window
  win:Show()
  local mineA = #_frames
  ck(T:OpenMine(), "the mine screen opens")
  local mineB = #_frames   -- (the mine's own frames: its texts name the Fargodeep Claim)
  ck(#(T.TAKEOVERS or {}) >= 1, "the mine's take-over view is made")
  for _, v in ipairs(T.TAKEOVERS or {}) do ck(v.key == "mine", "a take-over view of theirs: " .. tostring(v.key)) end
  T.mineView:Close()
  ck(not win.Takeover or win:Takeover() == nil, "no take-over view open")
  win:SelectTab(win.TAB_PROFESSIONS)
  local page = win.parts.pages[win.TAB_PROFESSIONS]
  ck(page.deepdelveBtn == nil and page.monumentBtn, "the header: the Monument, no Deepdelve")
  ck(page.gameCard == nil and page.cardsRefresh == nil and page.headerRefresh == nil, "no game cards")
  -- every profession and view, for a cloth, a mining and a leather cat, with and without the side trades:
  -- no text from them anywhere in the window
  local VIEWS = { "main", "upg", "craft", "guild", "renown" }
  for _, cls in ipairs({ "MAGE", "WARRIOR", "ROGUE" }) do
    cat(cls)
    for _, on in ipairs({ false, true }) do
      learn(on)
      for _, prof in ipairs({ false, "cooking", "herbalism", "fishing", "firstaid" }) do
        for _, view in ipairs(VIEWS) do
          win.profSel, win.profView = prof or nil, view
          local ok, err = pcall(win.Refresh, win)
          ck(ok, cls .. " " .. tostring(prof) .. " " .. view .. ": " .. tostring(err))
        end
      end
    end
  end
  for i = 1, 14 do if win.parts.pages[i] then pcall(win.SelectTab, win, i); pcall(win.Refresh, win) end end
  for i, f in ipairs(_frames) do
    if i <= mineA or i > mineB then
      local w = badText(f.text)
      ck(not w, "a text with '" .. tostring(w) .. "': " .. tostring(f.text))
    end
  end
""", "nothing left")


# a recorder of the frames' anchors and sizes (the test mock keeps none)
GEOM = r'''
  local origCreate = CreateFrame
  local function track(o)
    o._pts = {}
    o.SetPoint = function(self, point, a, b, c, d)
      local x, y = 0, 0
      if type(a) == "table" then if type(b) == "string" then x, y = c or 0, d or 0 else x, y = b or 0, c or 0 end
      elseif type(a) == "number" then x, y = a, b or 0 end
      self._pts[#self._pts + 1] = { point, x, y }
    end
    o.ClearAllPoints = function(self) self._pts = {} end
    o.SetSize = function(self, w, h) self._w, self._h = w, h end
    o.SetWidth = function(self, w) self._w = w end
    o.SetHeight = function(self, h) self._h = h end
    local cfs, ctx = o.CreateFontString, o.CreateTexture
    o.CreateFontString = function(self, ...) local fs = cfs(self, ...); fs._parent = self; track(fs); return fs end
    o.CreateTexture = function(self, ...) local t = ctx(self, ...); track(t); return t end
  end
  CreateFrame = function(...) local f = origCreate(...); track(f); return f end
  local function at(o, x, y)
    for _, p in ipairs(o._pts or {}) do if p[1] == "TOPLEFT" and p[2] == x and p[3] == y then return true end end
    return false
  end
'''


def _views(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, GEOM + r'''
  cat("MAGE"); learn(true)
  T:CreateWindow()
  local win = T.window
  win:Show()
  win:SelectTab(win.TAB_PROFESSIONS)
  local page = win.parts.pages[win.TAB_PROFESSIONS]
  -- the header: Help, Bag and the Monument after the name, the Trade Gold in its big font
  local help, bag = 0, 0
  for _, f in ipairs(_frames) do
    if f.kind == "Button" and f.text == "Help" and f._w == 54 then help = help + 1 end
    if f.kind == "Button" and f.text == "Bag" then bag = bag + 1 end
  end
  ck(help == 1 and bag >= 1 and page.monumentBtn, "the header's Help, Bag and Monument")
  local s = T:ProfState()
  win:Refresh()
  local big = false
  for _, f in ipairs(_frames) do if f.text == T.GoldStr(s.gold, 16) then big = true end end
  ck(big, "the Trade Gold in its big font")
  -- the Kitchen: a row every 19 from 128, 18 high, Eat, Cook and Chef 18 high, the upgrades at 384. (1.9.0) The
  -- mine's two salted dishes make fifteen, so the rows are 17 apart and 16 high (buttons too) to end above the
  -- upgrades, which stay at 384. (1.9.1) The two Angler's Finds dishes make seventeen: 14 apart from 114, 14 high
  local rows, eat, ups = 0, 0, 0
  local TOP, GAP, RH = 114, 14, 14
  for _, f in ipairs(_frames) do
    if f.kind == "Frame" and f._w == 532 and f._h == RH then
      for i = 1, #T.COOK_RECIPES do if at(f, 6, -TOP - (i - 1) * GAP) then rows = rows + 1 end end
    end
    if f.kind == "Button" and (f.text == "Eat" or f.text == "Cook" or f.text == "Chef") and f._h == RH then eat = eat + 1 end
    if at(f, 12, -384) or at(f, 276, -384) then ups = ups + 1 end
    ck(not (f._w == 532 and (f._h == 17 or f._h == 16)), "no 16 or 17-high Kitchen rows")
  end
  ck(#T.COOK_RECIPES == 17 and TOP + 16 * GAP + RH <= 384, "seventeen dishes end above the upgrades")
  ck(rows == #T.COOK_RECIPES, "the Kitchen's recipes 14 apart from 114: " .. rows .. " of " .. #T.COOK_RECIPES)
  ck(eat == 3 * #T.COOK_RECIPES, "Eat, Cook and Chef as high as the rows: " .. eat)
  ck(ups == #T.COOK_UPGRADES, "the Kitchen's upgrades at 384: " .. ups)
  -- an unknown recipe's line says how many ingredients
  win.profSel, win.profView = "cooking", "main"; win:Refresh()
  local unknown = false
  for _, f in ipairs(_frames) do if type(f.text) == "string" and f.text:find("??? (", 1, true) and f.text:find("ingredients, skill", 1, true) then unknown = true end end
  ck(unknown, "an unknown recipe: ??? (n ingredients, skill n)")
  -- the garden: the potion line 520 wide at 344
  local pot = 0
  for _, f in ipairs(_frames) do
    -- ((1.9.2) the Casino's Solitaire side board has its level line at 12, -344 too)
    if f.kind == "FontString" and at(f, 12, -344) and not (T.solView and f._parent == T.solView.side) then ck(f._w == 520, "the potion line's width: " .. tostring(f._w)); pot = pot + 1 end
  end
  ck(pot == 1, "one potion line: " .. pot)
  -- Tailoring: 7 recipes a page
  win.profSel, win.profView = nil, "craft"; win:Refresh()
  local found
  for _, f in ipairs(_frames) do if type(f.text) == "string" and f.text:find("^Recipes 1%-") then found = f.text end end
  ck(found and found:find("^Recipes 1%-7 of ") and win.craftRows == nil, "Tailoring: 7 recipes a page: " .. tostring(found))
  -- the spots: 6 a page, for cloth, mining and leather cats
  for _, cls in ipairs({ "MAGE", "WARRIOR", "ROGUE" }) do
    cat(cls)
    win.profSel, win.profView = nil, "main"
    win.spotScroll = 0; win:Refresh()
    local pg
    for _, f in ipairs(_frames) do if type(f.text) == "string" and f.text:find("^1%-%d of 9$") then pg = f.text end end
    ck(pg == "1-6 of 9" and win.spotRows == nil, cls .. ": spots 6 a page: " .. tostring(pg))
  end
  CreateFrame = origCreate
''', "the shared views")


SAVE_KEYS = ("dd", "ps", "hunt", "grove", "kitchen", "pgShared")
ACCOUNT_KEYS = ("dd", "ps", "hunt", "groveAcct", "kitchen", "pgkit")


def _games_data(lua):
    # every save table of the games, as text: the account's, and each cat's (in its trade, ProfState)
    return lua.execute(r'''
      local sv = TapCatForeverDB
      local acct = rawget(sv, "cats") or sv
      local data, out = {}, {}
      for _, k in ipairs({ %s }) do data["db." .. k] = _ser(rawget(acct, k) or rawget(sv, k)) end
      for cls, c in pairs(rawget(acct, "classData") or {}) do
        local tr = type(c) == "table" and c.trade
        if type(tr) == "table" then for _, k in ipairs({ %s }) do data[cls .. "." .. k] = _ser(tr[k]) end end
      end
      local keys = {}
      for k in pairs(data) do keys[#keys + 1] = k end
      table.sort(keys)
      for _, k in ipairs(keys) do out[#out + 1] = k .. "=" .. data[k] end
      return table.concat(out, "\n")
    ''' % (", ".join('"%s"' % k for k in ACCOUNT_KEYS), ", ".join('"%s"' % k for k in SAVE_KEYS)))


def _save(seed, load_addon):
    path = os.path.join(HERE, "fixtures", "save_180test.lua")
    src = open(path).read()
    src = src[src.index("return "):]
    lua = load_addon(login=False)
    lua.execute("math.randomseed(%d)" % seed)
    lua.execute(TD.CLIENT)
    lua.execute('_charName = "Gem"; UnitClass = function() return "Mage", "MAGE" end')
    lua.execute("TapCatForeverDB = loadstring(%r)()" % src)
    before = _games_data(lua)
    if before.count("=nil") > 0 or before.count("\n") < 20:
        raise AssertionError("1.8.0 without the mini-games, the test build save: the fixture's games data were not all found: %r" % before[:300])
    lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    _run(lua, r'''
  local errs = {}
  local function try(what, f, ...) local ok, err = pcall(f, ...); if not ok then errs[#errs + 1] = what .. ": " .. tostring(err) end end
  -- every page draws, for each of the cats that played the games
  try("the window", function() T:CreateWindow(); T.window:Show() end)
  local win = T.window
  for _, cls in ipairs({ "MAGE", "WARRIOR", "ROGUE" }) do
    try("class " .. cls, T.SetClass, T, cls)
    for i = 1, 14 do if win.parts.pages[i] then try(cls .. " tab " .. i, function() win:SelectTab(i); win:Refresh() end) end end
    for _, prof in ipairs({ false, "cooking", "herbalism", "fishing", "firstaid" }) do
      for _, view in ipairs({ "main", "upg", "craft", "guild", "renown" }) do
        win:SelectTab(win.TAB_PROFESSIONS)
        win.profSel, win.profView = prof or nil, view
        try(cls .. " " .. tostring(prof) .. " " .. view, win.Refresh, win)
      end
    end
    -- an hour away: the idle trades catch up
    try(cls .. " catch-up", function() T:ProfState().last = (T:ProfState().last or time()) - 3600; if T.ProfCatchUp then T:ProfCatchUp() end end)
  end
  T:SetClass("MAGE")
  try("stats", SlashCmdList.TAPCATFOREVER, "stats")
  try("delve", SlashCmdList.TAPCATFOREVER, "delve")
  try("leaderboard rows", T.LeaderboardRows, T)
  try("own extra", T.LeaderboardOwnExtra, T)
  ck(#errs == 0, "errors: " .. table.concat(errs, " | "))
  -- their titles stay in the save but aren't listed or shown
  ck(T.db.titles["Royal Tailor"] and T.db.titles["the Deep Delver"] and T.db.titleSel == "Royal Tailor", "the save keeps its titles")
  for _, t in ipairs(T:EarnedTitles()) do ck(not T.RETIRED_TITLES[t], "a retired title listed: " .. t) end
  ck(T:GetTitle() ~= "Royal Tailor", "a retired title shown: " .. T:GetTitle())
  T:CycleTitle()
  ck(not T.RETIRED_TITLES[T:GetTitle()], "cycling skips them: " .. T:GetTitle())
  T.db.titleSel = "Royal Tailor"
  -- their cosmetics aren't listed or worn, the companion isn't drawn
  -- (1.9.2) the ids stay in the save (an id this version doesn't know is no longer removed at login, so
  -- playing an older version can't take a cat's things away), but the collection count leaves them out
  local unknown, known = 0, 0
  for id in pairs(T:Owned("MAGE")) do if T.ITEMS[id] then known = known + 1 else unknown = unknown + 1 end end
  ck(unknown > 0 and T:Owned("MAGE").kitchen_ladle and T:Owned("MAGE").set_ddreg_cart, "their cosmetics stay in the save: " .. unknown)
  local nOwned = T:CountOwned("MAGE")
  ck(nOwned <= known, "the collection count leaves them out: " .. nOwned .. " of " .. known)
  for slot, it in pairs(T:GetAppearance("MAGE")) do
    ck(type(it) ~= "table" or T.ITEMS[it.id] or tostring(it.id):find("^gear:"), "an unknown cosmetic worn: " .. slot)
  end
  ck(T:Companion("MAGE") == nil, "Bobbin isn't drawn")
  -- their quests gave their places to new ones (three dailies, all doable); their weekly can't be done, so
  -- (1.9.0) the week's pick is open again
  local q = T.db.quests
  ck(#q.daily == 3 and #q.weekly == 0 and #T:WeeklyChoices() >= 3, "a full board: " .. #q.daily .. " and " .. #q.weekly)
  for _, list in ipairs({ q.daily, q.weekly }) do
    for _, quest in ipairs(list) do
      ck(T.QUEST_COUNTERS[quest.counter] and not badText(quest.name) and not badText(quest.desc), "a quest of theirs on the board: " .. tostring(quest.name))
    end
  end
  ck(T:QuestProgress({ counter = "ddDives", base = 0, goal = 3 }) == 0, "a gone counter reads 0")
  -- the Bag lists none of the Chef's Specials (materials it doesn't know)
  for _, tab in ipairs(T.BAG_TABS) do for _, k in ipairs(T:BagList(tab.key)) do ck(T.MAT_BY_KEY[k], "an unknown material in the Bag: " .. k) end end
  -- the Leaderboard: the test build's entries are kept, with what this version reads
  local b = T.LeaderboardBoard(false)
  local z = b and b.e["zed-forever"]
  ck(z and z.x and z.x.y and z.x.y[1] == 4, "an entry with the test build's numbers: " .. tostring(z and z.x and z.x.y and z.x.y[1]))
  local own = T:LeaderboardOwnExtra()
  ck(own and own.dd == nil and own.m == nil, "our own numbers: no Deepdelve or mini-game numbers")
  local text = T.LeaderboardExtraText({ n = "Gem-Forever", xts = time(), x = own }) or ""
  ck(not text:find(";D", 1, true) and not text:find(";m", 1, true), "our L2 has no ;D or ;m field: " .. text)
  -- a test build player's L2 still reads, without its ;D and ;m fields
  local now = time()
  for _, l2 in ipairs({ "L2;Zed-Forever;%d;1.2.3.4.5.6.7.8.9;12345;1.2.3.4.5.6.7;4.900.3.2.1;D310.4.2;mgm=12,ks=40",
                        "L2;Yva-Forever;%d;1.2.3.4.5.6.7.8.9;999;1.2.3.4.5.6.7;;mps=7",
                        "L2;Xan-Forever;%d;1.2.3.4.5.6.7.8.9;999;1.2.3.4.5.6.7;D12.0.0" }) do
    local n, ts, x = T.LeaderboardParseExtra(string.format(l2, now))
    ck(n and x and x.g and x.dd == nil and x.m == nil, "a test build L2 reads: " .. l2)
  end
  -- the side perks' points come back once (150 for each rank 1), and the ranks are cleared
  local d = T:ProfState().depth
  ck(d and d.perks.nimble == nil and d.perks.apiarist == nil, "the side perks' ranks are cleared")
  local rp = T:RenownPoints()
  d.rp = 0
  T:SetClass("WARRIOR"); T:SetClass("MAGE")
  ck(T:RenownPoints() == 0, "the side perks pay back only once: " .. T:RenownPoints())
  d.rp = rp
  ck(rp >= 300, "the side perks paid back: " .. rp)
  -- Master Chef from Rush Hour (the Feast of the Ages set isn't whole): kept, but not listed, shown or counted
  local have, total = T:CosmeticSetProgress("feast")
  ck(T.db.titles["Master Chef"] and have < total, "the save has Master Chef without the set")
  for _, t in ipairs(T:EarnedTitles()) do ck(t ~= "Master Chef", "Master Chef listed without the set") end
  local sel = T.db.titleSel
  T.db.titleSel = "Master Chef"
  ck(T:GetTitle() ~= "Master Chef", "Master Chef shown without the set")
  ck(select(5, T:TycoonStats()) == 0, "Master Chef counts as a finished set: " .. tostring(select(5, T:TycoonStats())))
  -- with the whole set it is listed and counted again
  local def = T.COSMETIC_SET_BY_KEY.feast
  local owned = {}
  for _, it in ipairs(def.items) do owned[it.id] = T.db.owned[it.id]; T.db.owned[it.id] = true end
  ck(T:GetTitle() == "Master Chef", "Master Chef with the set: " .. T:GetTitle())
  ck(select(5, T:TycoonStats()) == 1, "the whole Feast set counts")
  for _, it in ipairs(def.items) do T.db.owned[it.id] = owned[it.id] end
  T.db.titleSel = sel
''', "the test build save")
    after = _games_data(lua)
    if before != after:
        a = set(before.split("\n"))
        diff = [x for x in after.split("\n") if x not in a][:3]
        raise AssertionError("1.8.0 without the mini-games, the test build save: their data changed: %r" % [d[:200] for d in diff])

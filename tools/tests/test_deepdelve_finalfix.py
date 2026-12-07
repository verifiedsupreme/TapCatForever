# Deepdelve (1.8.0) final review fixes:
#   - leaving the view while a treasure map is open (Back to Professions, then Keep digging or Pause and
#     leave) puts the map away, so the dive never runs on behind an open reader
#   - compact window: the cat button's character view hides an open takeover (the dive pauses under it)
#     and the takeover comes back with the page
#   - a Compendium hover over a Regalia or Treasure Hunter piece makes no Deepdelve save
#   - Trade Gold's depth part follows the rows dug below the start and the time spent (a wait at a deep
#     lift stop and Head Up pays little), and so does the Trade Quests dive counter
#   - a knockout keeps every other pouch block in pickup order, not the best half
#   - biome names inside sentences read "the Molten Core"; the Head Up hint says "10 s of oil or more"
#   - the compact Hub's tab buttons fit across the view
def check(seed, load_addon):
    _logic(seed, load_addon)
    _ui(seed, load_addon)
    print("deepdelve final fixes section (map reader and leaving the view, compact character view over a takeover, "
          "no save from a hover, depth gold and quest dives need rows dug, knockout ore, biome names in text, "
          "the Head Up hint): all checks passed")


PRELUDE = r'''
  local T = TapCatForever
  local DD, PG, N = T.DD, T.PG, T.DD.N
  local B = DD.B
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  _now = 1900000000 - 1900000000 % 86400 + 3600
  time = function() return _now end
  GetServerTime = function() return _now end
  T.Print = function() end
  T.db.ui = T.db.ui or {}; T.db.ui.testMode = true
  local function cat(class) T.db.class = class; T.tradeClass = nil end
  local function fake(t)
    local r = { kind = "headup", ko = false, koFactor = 1, deep = 0, biome = 1, glim = 0, ore = {}, oreBlocks = 0,
                gems = {}, blocks = 0, runSecs = 120, rate = 0, kobolds = 0, finds = {}, fish = {}, used = {} }
    for k, v in pairs(t or {}) do r[k] = v end
    return r
  end
'''


def _run(lua, body, what):
    r = lua.execute(PRELUDE + body + "\n  return table.concat(fails, '; ')")
    if r:
        raise AssertionError("deepdelve final fixes %s: %s" % (what, r))


def _logic(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  -- a hover makes no save
  cat("ROGUE")
  local s = T:ProfState()
  s.dd = nil
  local candle = T:DeepdelveSetLines({ id = "set_ddreg_candle" })
  local aura = T:DeepdelveSetLines({ id = "set_ddreg_aura" })
  local thunt = T:DeepdelveSetLines({ id = DD.TREASURE_SET[1].id })
  ck(s.dd == nil, "a hover over Regalia and Treasure Hunter pieces makes no Deepdelve save")
  ck(candle[1]:find("(your cat has 0)", 1, true) and aura[1]:find("(your cat is at Heat 0)", 1, true), "0 without a save: " .. candle[1] .. " | " .. aura[1])
  ck(thunt[1]:find("(your cat has 0)", 1, true), "0 fragments without a save: " .. thunt[1])
  s.dd = { stats = "junk", heat = "x", frags = 0 / 0 }
  ck(T:DeepdelveSetLines({ id = "set_ddreg_candle" })[1]:find("has 0", 1, true)
    and T:DeepdelveSetLines({ id = DD.TREASURE_SET[1].id })[1]:find("has 0", 1, true), "junk reads as 0")
  s.dd = nil
  local st = T:DeepdelveState()
  st.stats.kobolds, st.frags = 12, 7
  ck(T:DeepdelveSetLines({ id = "set_ddreg_candle" })[1]:find("(your cat has 12)", 1, true), "a real save shows its count")
  ck(T:DeepdelveSetLines({ id = DD.TREASURE_SET[1].id })[1]:find("(your cat has 7)", 1, true), "and its fragments")

  -- Trade Gold: the depth part needs rows dug below the start and time
  local mc = DD.BIOMES[9].top
  ck(DD.GoldSeconds(fake({ biome = 9, startRow = mc, deep = mc, runSecs = 31 })) == 20, "waiting at the lift: the base only")
  ck(DD.GoldSeconds(fake({ biome = 9, startRow = mc, deep = mc + 20, runSecs = 90 })) == 20 + 135, "20 rows and 90 s: in full")
  local half = DD.GoldSeconds(fake({ biome = 9, startRow = mc, deep = mc + 10, runSecs = 45 }))
  ck(math.abs(half - (20 + 135 * 0.25)) < 1e-6, "10 rows in 45 s: a quarter of it: " .. half)
  ck(DD.GoldSeconds(fake({ biome = 3 })) == 20 + 45, "an older result without a start row: in full")
  ck(DD.GoldSeconds(fake({ biome = 3, startRow = 0, deep = 60, runSecs = 120 })) == 20 + 45, "a dive from the surface")
  -- the loop of the finding: start at the Molten Core lift, wait 31 s, Head Up, again, pays well under a real dive
  local loop = DD.GoldSeconds(fake({ biome = 9, startRow = mc, deep = mc, runSecs = 31 })) / 31
  ck(loop < 1, "the lift loop pays under a second a second: " .. loop)
  -- the quest's dive counter: a row dug below the start
  cat("WARRIOR")
  local w = T:DeepdelveState()
  local q0 = w.stats.qdives or 0
  T:DeepdelveBank(fake({ biome = 9, startRow = mc, deep = mc, runSecs = 40 }))
  ck((w.stats.qdives or 0) == q0, "no quest dive for a wait at the lift")
  T:DeepdelveBank(fake({ biome = 9, startRow = mc, deep = mc + 1, runSecs = 40 }))
  ck((w.stats.qdives or 0) == q0 + 1, "a quest dive with a row dug")

  -- a knockout keeps every other pouch block in pickup order
  table.insert(DD.INIT_HOOKS, function(d) d.SpawnMob = function() end; d.MobsTick = function() end end)
  local d = DD.NewDive(31, { paws = 1, oil = 1e6 })
  d.pouch = { B.o_copper, B.o_copper, B.o_copper, B.o_copper, B.o_copper, B.o_copper, B.o_copper, B.o_copper, B.o_copper,
              B.o_copper, B.o_obsidian or B.o_mithril, B.o_obsidian or B.o_mithril }
  d:Teleport(20, 8)
  ck(d:Hurt("test") and d.done and d.result.ko, "knocked out")
  local res = d.result
  local best = 0
  for k, n in pairs(res.ore) do if k ~= "copper" then best = best + n end end
  ck(res.oreBlocks == 6 and (res.ore.copper or 0) == 5 and best == 1, "half the blocks, every other one, not the best half: " ..
    tostring(res.ore.copper) .. " copper, " .. best .. " better")
  local odd = DD.NewDive(32, { paws = 1, oil = 1e6 })
  odd.pouch = { B.o_copper, B.o_tin, B.o_iron }
  odd:Teleport(20, 8)
  odd:Hurt("test")
  ck(odd.result.oreBlocks == 1 and odd.result.ore.tin == 1, "3 blocks keep 1, the second: " .. odd.result.oreBlocks)

  -- biome names in sentences
  local UD = T.UI.DD
  ck(DD.BiomeInText and DD.BiomeInText(DD.BIOMES[9]) == "the Molten Core" and DD.BiomeInText(DD.BIOMES[1]) == DD.BIOMES[1].name, "the lowercase helper")
  ck(UD.GateText({ gate = 3 }) == "Reach the Flooded Deadmines this run", "the card gate: " .. UD.GateText({ gate = 3 }))
  ck(UD.GateText({ gate = 3 }, true):find("Reach the Flooded Deadmines (", 1, true), "the tooltip gate")
  local _, l2 = UD.LiftLines(6, false)
  ck(l2 == "Reach the Cauldron this run", "the lift card: " .. tostring(l2))
  for r = 1, 6 do
    local p = DD.PerkText("lift", r)
    ck(not p:find(" The ", 1, true), "the Deep Strata lift perk: " .. p)
  end
  local said = {}
  local realPrint = T.Print
  T.Print = function(_, msg) said[#said + 1] = msg end
  T.tradeQuiet = nil
  cat("PRIEST")
  local p9 = T:DeepdelveState()
  p9.firsts[9] = nil
  T:DeepdelveBank(fake({ biome = 9, deep = DD.BIOMES[9].top + 5, startRow = 0, runSecs = 300 }))
  T.Print = realPrint
  local reached
  for _, m in ipairs(said) do if type(m) == "string" and m:find("reached", 1, true) then reached = m end end
  ck(reached and reached:find("reached the Molten Core", 1, true), "the first-time chat line: " .. tostring(reached))
  -- the hints
  ck(DD.TUTORIAL_BY_KEY.headup.text == "Head Up any time to bank. With 10 s of oil or more left you get +10%.", "the Head Up hint")
  ck(UD.UP_TIP.ear:find("15% further away a level", 1, true), "the Geologist's Ear")
''', "logic")


def _ui(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  cat("WARRIOR")
  T:CreateWindow()
  local win = T.window
  win:Show()
  win:SelectTab(win.TAB_PROFESSIONS)
  local ppage = win.parts.pages[win.TAB_PROFESSIONS]
  ppage.deepdelveBtn.scripts.OnClick(ppage.deepdelveBtn)
  local U = T.UI.DD
  local v = U.v
  ck(v and v.mode == "hub", "the Hub opens")
  local function frame(e) _clock = (_clock or 0) + e; v.scripts.OnUpdate(v, e) end
  local d = U.StartDive(1)
  for _ = 1, 30 do frame(0.05) end
  ck(d and not d.paused, "a dive runs")

  -- the reader, then Back to Professions, then Keep digging
  ck(U.ReadMap(true) and v.reading and d.paused and v.reader:IsShown(), "reading pauses the dive")
  ck(v:Close() == false and v.confirm:IsShown(), "Back asks first")
  ck(not v.reading and not v.reader:IsShown(), "the map is put away under the question")
  U.ConfirmChoice("stay")
  ck(not d.paused and not v.reading and not v.blocked and not v.reader:IsShown(), "Keep digging: the dive runs, no reader over it")
  -- the reader, Back, then Pause and leave, then open again
  ck(U.ReadMap(true) and v.reading, "reading again")
  v:Close()
  U.ConfirmChoice("pause")
  ck(not v:IsOpen() and d.paused, "paused and left")
  ck(not v.reading and not v.reader:IsShown(), "no reader left behind")
  ppage.deepdelveBtn.scripts.OnClick(ppage.deepdelveBtn)
  ck(v:IsOpen() and v.mode == "dive" and not d.paused and not v.reader:IsShown() and not v.reading, "back to the dive, no reader")
  -- the view closed some other way while reading
  ck(U.ReadMap(true), "reading once more")
  v:Close(true)
  ck(not v.reading and not v.reader:IsShown() and not v.blocked and d.paused, "closed: map put away, dive paused")
  ppage.deepdelveBtn.scripts.OnClick(ppage.deepdelveBtn)
  ck(not d.paused, "and on again")

  -- compact: the cat button's character view hides the takeover and pauses the dive
  win:SetCompact(true)
  ck(v:IsShown() and win:Takeover() == v, "compact: the takeover shows")
  win.paneButton.scripts.OnClick(win.paneButton)
  ck(win.compactChar and not v:IsShown(), "the character view hides the takeover")
  v.scripts.OnHide(v)   -- (the mock's Hide runs no scripts: as the game does)
  ck(d.paused, "and the dive waits")
  win.paneButton.scripts.OnClick(win.paneButton)
  ck(not win.compactChar and v:IsShown(), "back to the page: the takeover again")
  v.scripts.OnShow(v)
  ck(not d.paused, "and the dive goes on")
  -- the bottom strip's character view too, and leaving compact brings it back
  win:ShowCharacterView(true)
  ck(not v:IsShown(), "the strip's character view hides it too")
  win:SetCompact(false)
  ck(v:IsShown() and not win.compactChar, "the full window: the takeover again")
  -- compact: a game opened while the character view is up shows, not hidden under it
  win:SetCompact(true)
  win:ShowCharacterView(true)
  ck(not v:IsShown(), "under the character view again")
  v:Open()
  ck(not win.compactChar and v:IsShown(), "opening it brings the page and the takeover back")
  win:SetCompact(false)

  -- compact: the Hub's 7 tabs fit across the view; the full window keeps 108-wide tabs
  -- (the mock keeps no geometry: each tab button records its own)
  local n = #U.HUB_TABS
  for _, tab in ipairs(U.HUB_TABS) do
    local b = v.hubTabBtns[tab.key]
    b.SetPoint = function(s, pt, x, y) s.ptX = x end
    b.SetWidth = function(s, w) s.wd = w end
  end
  local tabScale = 1
  local realScale = v.hubTabs.SetScale
  v.hubTabs.SetScale = function(s, k) tabScale = k end
  U.LayoutHub(true)
  local last = v.hubTabBtns[U.HUB_TABS[n].key]
  ck(n == 7 and tabScale > 1.3 and last.ptX and (last.ptX + last.wd) * tabScale <= 870 + 0.5,
    "the compact tab row ends inside the view: " .. tostring(last.ptX) .. " + " .. tostring(last.wd) .. " at " .. tabScale)
  for i = 2, n do
    local a, b = v.hubTabBtns[U.HUB_TABS[i - 1].key], v.hubTabBtns[U.HUB_TABS[i].key]
    ck(a.ptX and b.ptX and b.ptX >= a.ptX + a.wd, "compact tab " .. i .. " after the one before")
  end
  U.LayoutHub(false)
  ck(tabScale == 1 and last.ptX == (n - 1) * 112 and last.wd == 108, "the full tab row as before: " .. tostring(last.ptX) .. " " .. tostring(last.wd))
  v.hubTabs.SetScale = realScale

  -- the hint plate wraps a long hint onto a second line instead of cutting it off
  local Utext = T.UI.Text
  local made
  T.UI.Text = function(...)
    local fs = Utext(...)
    fs.SetWordWrap = function(s, on) s.wrap = on end
    fs.SetMaxLines = function(s, k) s.maxLines = k end
    fs.SetWidth = function(s, w) s.wd = w end
    made = fs
    return fs
  end
  local probe = { field = v.field }
  U.BuildHint(probe)
  T.UI.Text = Utext
  local tx = probe.hint and probe.hint.text
  ck(tx == made and tx.wrap == true and tx.maxLines == 2, "the hint text wraps, 2 lines: " .. tostring(tx and tx.wrap))
  local w = tx and tx.wd or 0
  ck(w >= 400 and 8 + 26 + 8 + w <= 460, "the hint text fits the plate: " .. w)
  for _, h in ipairs(DD.TUTORIAL) do
    -- about 6.7 px a letter at 12 pt (the repo's 5.6 px at 10 pt): every hint fits in 2 lines
    ck(#h.text * 6.7 <= 2 * w - 40, "hint " .. h.key .. " fits 2 lines: " .. #h.text)
  end
''', "ui")

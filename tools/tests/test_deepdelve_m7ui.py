# Deepdelve milestone M7 on screen (1.8.0), smoke tests in the frame mock:
# - the Drills tab: the cut-away with the rig and its cart, the numbers, the Drill Rig and Track cards (Buy),
#   Collect empties the cart into Glimmer and the Bag and says what came; the Dive tab's surface shows the
#   rig once one is bought; the Professions button's haul line; fits in the full window and the compact column
# - the Deep Strata tab: the Stratum, Stones and Points, the gate's reason, the question before Deep Strata
#   (Not yet keeps everything, Go deeper does it), the perk cards (Buy), the Hub's sign shows the Stratum;
#   fits in full and compact
# - a dive in the deep halls: the new creatures draw from their own frames of creatures.tga, the charges,
#   the fire trail and the burning runes draw from pools made once (nothing new made while it plays), the
#   heat haze shows in the Magma Halls without the Fire Ward and not with it, the Aqual Quintessence and a
#   Demolitionist's powder join the kit row, the cat sways on Dark Iron Ale, every new event has a handler
# - art: tiles_7 to tiles_9, wall_7 to wall_9, creatures.tga (512 x 512 since M8) and drill.tga are power-of-two TGAs
import os, re, struct

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")


def check(seed, load_addon):
    _art()
    _ui(seed, load_addon)
    print("deepdelve M7 ui section (the Drills tab, Collect, the rig on the surface, the Deep Strata tab, its question, "
          "perks, the sign, fit in full and compact, deep creatures, charges, fire trails, runes, heat haze, the kit "
          "row, Dark Iron Ale, event handlers, art): all checks passed")


def _art():
    for name, w, h in (("tiles_7", 512, 512), ("tiles_8", 512, 512), ("tiles_9", 512, 512), ("wall_7", 256, 256),
                       ("wall_8", 256, 256), ("wall_9", 256, 256), ("creatures", 512, 512), ("drill", 256, 128)):
        p = os.path.join(ROOT, "Art", "deepdelve", name + ".tga")
        assert os.path.exists(p), name + ".tga is missing"
        b = open(p, "rb").read(18)
        tw, th = struct.unpack("<HH", b[12:16])
        assert (tw, th) == (w, h), "%s.tga is %dx%d, not %dx%d" % (name, tw, th, w, h)
    # the art script and the UI list the same atlas cells for the deep halls
    src = open(os.path.join(ROOT, "tools", "make_deepdelve_art.py"), encoding="utf-8").read()
    ui = open(os.path.join(ROOT, "UI_Deepdelve.lua"), encoding="utf-8").read()
    for b in (7, 8, 9):
        m = re.search(r"\n    %d: \[(.*?)\],\n" % b, src, re.S)
        assert m, "the art script's atlas %d" % b
        py = re.findall(r'\("(\w+)", (\d+)\)', m.group(1))
        m2 = re.search(r"\[%d\] = \{(.*?)\n(?:  \[|\})" % b, ui, re.S)
        assert m2, "UD.ATLAS[%d]" % b
        lu = re.findall(r'\{ "(\w+)", (\d+) \}', m2.group(1))
        assert py == lu, "atlas %d differs: %s vs %s" % (b, py, lu)
        assert sum(int(n) for _, n in py) <= 64, "atlas %d has more than 64 cells" % b


def _hub_prelude():
    # the hub test's frame geometry (every frame records its size and points), reused here
    src = open(os.path.join(HERE, "test_deepdelve_hub.py"), encoding="utf-8").read()
    a = src.index("  -- geometry: every frame made from here on")
    b = src.index("  local function frame(e) _clock = _clock + e; v.scripts.OnUpdate(v, e) end")
    return src[a:b]


PRELUDE = r'''
  local T = TapCatForever
  local DD, PG, N = T.DD, T.PG, T.DD.N
  local B, BLOCKS = DD.B, DD.BLOCKS
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function near(a, b, eps) return math.abs((a or 0) - (b or 0)) <= (eps or 1e-6) end
  local function idx(r, c) return r * 16 + c end
  T.Print = function() end
  T.db.ui = T.db.ui or {}; T.db.ui.testMode = true
'''


def _run(lua, body, what):
    r = lua.execute(PRELUDE + body + "\n  return table.concat(fails, '; ')")
    if r:
        raise AssertionError("deepdelve m7 ui %s: %s" % (what, r))


def _ui(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, _hub_prelude() + r'''
  local function frame(e) _clock = _clock + e; v.scripts.OnUpdate(v, e) end
  local st = T:DeepdelveState()

  ---------------------------------------------------------------- the Drills tab
  ck(U.SelectHubTab("drills"), "select Drills")
  local dp = v.hubPages.drills
  ck(dp:IsShown() and dp.lines[1].text:find("Your best", 1, true), "the Drills page shows: " .. tostring(dp.lines[1].text))
  ck(dp.lines[2].text:find("No Drill Rig", 1, true), "no rig yet")
  pageFits(dp, nil, "full Drills", 8)
  -- a rig: the Iron record opens it, the card buys it
  st.runRec, st.glim = 120, 1e6
  st.pg.best = { 600, 600, 600 }
  U.RefreshHub()
  local dc = dp.cards[1]
  ck(dc.buy:IsShown(), "the Drill Rig card has Buy")
  dc.buy.scripts.OnClick(dc.buy)
  ck(st.up.drill == 1, "Buy on the card buys a level")
  U.RefreshHub()
  ck(dp.lines[2].text:find("Drill share: 0.10%", 1, true), "the share line: " .. tostring(dp.lines[2].text))
  -- a day of digging, then Collect
  PG.MODULE.advance(T, 86400, true)
  U.RefreshHub()
  local info = T:DeepdelveDrillInfo()
  ck(info.full and info.ready and info.cart > 0, "a full cart")
  ck(dp.lines[#U.DrillLines(info)].text:find("full", 1, true), "the cart line says it is full")
  ck(T:DeepdelveHaulLine():find("Drill haul ready", 1, true), "the Professions button's line")
  for _ = 1, 10 do frame(0.05) end
  ck(dp.rig.pile:IsShown() and dp.rig.glow:IsShown(), "the cart is piled and glows")
  local g0 = st.glim
  dp.collect.scripts.OnClick(dp.collect)
  ck(st.glim > g0 and dp.line.text:find("Collected", 1, true), "Collect: " .. tostring(dp.line.text))
  ck(T:DeepdelveDrillInfo().cart == 0, "the cart is empty")
  for _ = 1, 10 do frame(0.05) end
  ck(not dp.rig.pile:IsShown(), "and shows empty")
  -- the Dive tab's surface shows the rig
  ck(U.SelectHubTab("dive"), "select Dive")
  ck(v.hubPages.dive.drillShown, "the rig on the surface")
  for _ = 1, 5 do frame(0.05) end

  ---------------------------------------------------------------- the Deep Strata tab
  ck(U.SelectHubTab("strata"), "select Deep Strata")
  local sp = v.hubPages.strata
  pageFits(sp, nil, "full Deep Strata", 14)
  st.runRec, st.lifeGlim = 100, 0
  U.RefreshHub()
  ck(not T:DeepdelveStrata().can and sp.whyLine.text:find("Uldaman", 1, true), "the gate's reason: " .. tostring(sp.whyLine.text))
  st.runRec, st.lifeGlim = 150, 16 * N.STONE_DIV
  U.RefreshHub()
  ck(T:DeepdelveStrata().can and sp.gainLine.text:find("+4", 1, true), "ready: " .. tostring(sp.gainLine.text))
  sp.go.scripts.OnClick(sp.go)
  ck(sp.ask:IsShown() and sp.ask.text.text:find("4 Strata Stones", 1, true), "the question: " .. tostring(sp.ask.text.text))
  sp.ask.no.scripts.OnClick(sp.ask.no)
  ck(not sp.ask:IsShown() and st.strata.n == 0 and st.up.drill == 1, "Not yet keeps everything")
  sp.go.scripts.OnClick(sp.go)
  sp.ask.yes.scripts.OnClick(sp.ask.yes)
  ck(st.strata.n == 1 and st.strata.stones == 4 and st.up.drill == 0 and st.glim == 0, "Go deeper")
  ck(sp.stratum.text == "Stratum I" and sp.pts.text:find("4 Strata Points", 1, true), "the Stratum: " .. tostring(sp.stratum.text))
  ck(U.HubPlace():find("Stratum I", 1, true), "the sign: " .. U.HubPlace())
  for _ = 1, 20 do frame(0.05) end
  local lc = sp.cardBy.lift
  lc.buy.scripts.OnClick(lc.buy)
  ck(st.strata.perks.lift == 1 and st.strata.pts == 3 and lc.glowT, "Buy a perk")
  ck(not sp.cardBy.ember.cost.text:find("later", 1, true), "Ember Heart is for sale (M8): " .. tostring(sp.cardBy.ember.cost.text))
  local tips = {}
  local tt = { AddLine = function(_, t) tips[#tips + 1] = t end }
  for _, p in ipairs(DD.PERKS) do U.PerkTip(tt, p.key) end
  U.StrataTip(tt); U.CartTip(tt); U.ShareTip(tt)
  ck(#tips >= 30, "the tooltips")
  for _, t in ipairs(tips) do ck(not t:find("!", 1, true) and not t:find("\226\128\148", 1, true), "plain tooltip: " .. t) end

  ---------------------------------------------------------------- compact
  win:SetCompact(true)
  for _ = 1, 3 do frame(0.05) end
  ck(U.SelectHubTab("drills"), "compact Drills")
  pageFits(dp, nil, "compact Drills", 8)
  ck(U.SelectHubTab("strata"), "compact Deep Strata")
  pageFits(sp, nil, "compact Deep Strata", 14)
  win:SetCompact(false)
  for _ = 1, 3 do frame(0.05) end

  ---------------------------------------------------------------- a dive in the deep halls
  st.aqual = true
  U.SelectHubTab("dive")
  U.HubDive()
  local d = v.d
  for _ = 1, 30 do frame(0.05) end
  d.oil, d.oilMax, d.paws, d.pawsMax = 1e4, 1e4, 60, 60
  ck(d.aqual == 1, "the dive carries the Aqual Quintessence")
  local keys = U.DiveTools(d, {})
  local hasAqual = false
  for _, k in ipairs(keys) do if k == "aqual" then hasAqual = true end end
  ck(hasAqual, "its button in the kit row")
  -- a room in the Magma Halls
  local function box(r0, r1, c0, c1, id) for r = r0, r1 do for c = c0, c1 do d:SetCell(r, c, id) end end end
  for r = 310, 336 do d:Cell(r, 1) end
  d.mobs, d.hammers, d.arriveT = {}, {}, -1e9
  box(317, 323, 1, 15, B.magma)
  box(319, 321, 2, 13, 0)
  for r = 317, 323 do for c = 1, 15 do d.carts[idx(r, c)], d.cages[idx(r, c)], d.ladder[idx(r, c)] = nil, nil, nil end end
  for i in pairs(d.liq) do d.liq[i] = nil end
  d.liqN, d.pockets = 0, {}
  d:Teleport(321, 7)
  for r = 315, 327 do for c = 0, 15 do d.seen[idx(r, c)] = true end end
  for _ = 1, 30 do frame(0.05) end
  ck(v.haze[1]:IsShown() and (v.hazeA or 0) > 0.1, "the heat haze in the Magma Halls: " .. tostring(v.hazeA))
  -- the flame and the seconds to the next paw on the stamina row, in the side panel and the compact HUD
  local ph = v.panel.heat
  local _, hs = d:HeatInfo()
  ck(ph and ph:IsShown() and ph.text:GetText() == tostring(math.ceil(hs)), "the heat count on the stamina row: " .. tostring(ph and ph.text:GetText()) .. " " .. tostring(hs))
  ck(ph and ph.state == "hot" and ph.step == U.HEAT_ROW.side.hotStep, "hot, and the paws close up to fit it")
  d:SetCell(321, 8, B.o_obsidian)
  for _ = 1, 3 do frame(0.05) end
  ck(ph:IsShown() and ph.state == "cool" and ph.text:GetText() == "", "next to Obsidian: pale, no count")
  d:SetCell(321, 8, 0)
  win:SetCompact(true)
  for _ = 1, 3 do frame(0.05) end
  local hh = v.hudBar.heat
  ck(hh and hh:IsShown() and hh.state == "hot" and tonumber(hh.text:GetText()), "the compact HUD shows it too")
  win:SetCompact(false)
  for _ = 1, 3 do frame(0.05) end
  local htips = {}
  U.HeatRowTip({ AddLine = function(_, t) htips[#htips + 1] = t end })
  ck(#htips >= 4 and htips[1] == "Heat", "the heat tooltip: " .. table.concat(htips, " / ") .. " row " .. d.cat.r)
  for _, t in ipairs(htips) do ck(not t:find("!", 1, true) and not t:find("\226\128\148", 1, true), "plain heat tip: " .. t) end
  d.lo.ward = 1
  for _ = 1, 40 do frame(0.05) end
  ck(not v.haze[1]:IsShown(), "not with the Fire Ward")
  ck(not ph:IsShown() and ph.step == U.HEAT_ROW.side.step, "no flame with the Fire Ward, the paws spread out again")
  -- one of each new creature, a charge, a fire trail and a burning rune
  local mobs = {}
  for i, key in ipairs({ "anvilrage", "demolitionist", "fireguard", "lavaelem", "surger", "firesworn", "giant" }) do
    mobs[key] = d:SpawnMob(key, 321, 1 + i)
  end
  d:Charge(321, 12, 3, 2)
  d.trail[idx(321, 13)] = d.t + 3
  d:SetCell(320, 7, B.rune)
  d.runes[#d.runes + 1] = { r = 320, c = 7, id = B.rune, placed = true, found = d.t }
  for _ = 1, 4 do frame(0.05) end
  local shown, frames = 0, {}
  for _, t in ipairs(v.mobTex) do if t:IsShown() then shown = shown + 1 end end
  ck(shown >= 5, "the deep creatures draw: " .. shown)
  for key, m in pairs(mobs) do frames[key] = U.MobFrame(m, 0) end
  for key, f in pairs(frames) do ck(f >= 16 and f <= 29, key .. " draws from its own frames: " .. f) end
  mobs.surger.state = "glow"
  ck(U.MobFrame(mobs.surger, 0) == DD.MOBS.surger.frame + 1, "a glowing Surger's frame")
  ck(v.chargeTex[1]:IsShown(), "the charge draws")
  local fl = false
  for _, t in ipairs(v.flameTex) do if t:IsShown() then fl = true end end
  ck(fl, "the fire trail draws")
  ck(v.runeGlow[1]:IsShown() and v.runeText[1].text ~= nil, "the burning rune and its seconds")
  -- Dark Iron Ale: the cat sways
  d.aleT = 10
  for _ = 1, 4 do frame(0.05) end
  d.aleT = 0
  -- every new event has a handler that runs
  local evs = {
    { kind = "runeFound", r = 320, c = 7, secs = 20 }, { kind = "runeDoused", r = 320, c = 7, glim = 1000, how = "water" },
    { kind = "runeErupt", r = 320, c = 7 }, { kind = "plant", r = 321, c = 12 }, { kind = "surgeGlow", r = 321, c = 6, mob = mobs.surger },
    { kind = "surge", r = 321, c = 6, mob = mobs.surger }, { kind = "surgeStop", r = 321, c = 6, mob = mobs.surger },
    { kind = "giantWake", r = 321, c = 8 }, { kind = "stomp", r = 321, c = 8, n = 2 }, { kind = "powder", n = 1 },
    { kind = "rubble", r = 321, c = 8, block = B.o_elementium, n = 3 }, { kind = "swell", r = 321, c = 7 },
    { kind = "hydraxis" }, { kind = "ale", r = 321, c = 8, secs = 20 }, { kind = "noDouse", why = "far" },
    { kind = "arm", tool = "aqual" }, { kind = "kitEmpty", tool = "aqual" },
  }
  for _, e in ipairs(evs) do
    ck(type(U.ON[e.kind]) == "function", "a handler for " .. e.kind)
    local ok, err = pcall(U.HandleEvents, { e })
    ck(ok, e.kind .. ": " .. tostring(err))
  end
  -- the bomb button for a cat with no powder of its own
  d.lo.bombs, d.bombs = 0, 1
  local k2 = U.DiveTools(d, {})
  ck(k2[1] == "bomb", "the Demolitionist's powder gets a button")
  -- nothing new is made while the deep halls play (the particle and float pools fill on first use)
  for _ = 1, 20 do frame(0.05) end
  local made0 = 0
  for _, n in pairs(made) do made0 = made0 + n end
  d.mobs = {}
  for i, key in ipairs({ "anvilrage", "demolitionist", "fireguard", "lavaelem", "surger", "firesworn", "giant" }) do d:SpawnMob(key, 321, 1 + i) end
  d:Charge(321, 12, 3, 2)
  d.trail[idx(321, 13)] = d.t + 3
  d.runes[#d.runes + 1] = { r = 320, c = 9, id = B.rune, placed = true, found = d.t }
  d:SetCell(320, 9, B.rune)
  d.aleT = 2
  d.lo.ward = 0
  for _ = 1, 60 do frame(0.05) end
  local made1 = 0
  for _, n in pairs(made) do made1 = made1 + n end
  ck(made1 == made0, "no textures made while it plays: " .. (made1 - made0))
  -- the boosts run in a dive
  for _, bt in ipairs(DD.DEEP_BOOSTS) do T:TestBoost(bt[1]) end
  for _ = 1, 20 do frame(0.05) end
''', "ui")

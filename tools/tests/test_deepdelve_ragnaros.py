# Deepdelve milestone M8 (1.8.0 flagship mini-game, design 3.3, 5.8, 6.4, 7 and 8.4 section 9): Ragnaros's
# chamber and the polish.
# - the chamber: open (no lift stop), its own map (a crust of core rock, ledges, chain ladders, the lava lake
#   and pools, 12 vein slots), breaking in wakes the Firelord: the crust seals, the cat lands on a ledge, the
#   opening scene holds the dive (no clicks, no oil, no creatures), Executus and Ragnaros speak
# - the Sulfuron Harvest: 4 veins glow at a time, 8 + Heat in all, 3 to 6 hits with the cat's pick, each a
#   Sulfuron Shard (1,700 x (1 + 0.15 Heat)) into the Lockbox, the dug slot goes dark and another glows 1.5 s
#   later; the Wrath of Ragnaros is telegraphed 1 s ahead and comes every 6 s (quicker with Heat), it knocks
#   the cat 3 cells away from him (stopped by rock), harmless on rock, a paw on lava; Lava Bursts mark the
#   cat's cell 1 s ahead; standing on the lake burns; the Fire Ward can spare a paw; Sons of Flame at 15 s
#   (more with Heat: 4 at Heat 10), 3 bonks each; the lantern's oil waits; Ember Heart adds 5 s a rank
# - the end: "BY FIRE BE PURGED.", Executus's Ember, the chamber bonus of 25% on everything, the dive banks
#   in full; Heat +1 (to 10) and the title only for a finished finale, played at the chosen Heat; a
#   knockout or Head Up keeps the shards in the Lockbox but no bonus and no Heat; 500 TapCoins once
# - the Deepdelver's Regalia: the set's items, the Molten Miner's Helm, the Kobold Candle at 100 kobolds,
#   the Ember Aura at Heat 5, the Sulfuron Pick from 5 finales, the Deep Strata Glow, the Cabinet's pieces
#   with Crystal Chips in the set, where each comes from, given once per cat
# - Trade Quests counters and templates, the Leaderboard's Deepdelve numbers (sent, read, older
#   versions skip them, the Deepdelve board), the first-time hints once per account
# - save repair and merge, test boosts, plain player-facing text
# - on screen (frame mock): the chamber's tiles and wall, Ragnaros (sprite, or the model when it loads),
#   the bar, the ring, the burst marks, the speech plate, the hint plate, the Heat row on the Dive tab,
#   the Records line, the report line, the Sulfuron Pick in the mine, every new event has a handler
# - art: ragnaros.tga, chamber.tga, wall_10.tga, creatures.tga (with the Sons of Flame) are power-of-two TGAs
import os, re, struct

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")


def check(seed, load_addon):
    _art()
    _chamber(seed, load_addon)
    _bank(seed, load_addon)
    _regalia(seed, load_addon)
    _hooks(seed, load_addon)
    _ui(seed, load_addon)
    _text()
    print("deepdelve ragnaros section (the chamber, the scene, veins and shards, the Wrath, Lava Bursts, the lake, Sons of "
          "Flame, the end and the chamber bonus, Heat, the Regalia, titles, quests, the leaderboard, hints, save, boosts, "
          "the scene on screen, art, plain text): all checks passed")


PRELUDE = r'''
  local T = TapCatForever
  local DD, PG, N = T.DD, T.PG, T.DD.N
  local B, BLOCKS = DD.B, DD.BLOCKS
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function near(a, b, eps) return math.abs((a or 0) - (b or 0)) <= (eps or 1e-6) end
  local function idx(r, c) return r * 16 + c end
  T.Print = function() end
  local function steps(d, n) for _ = 1, n do d:Step(0.05) end end
  local function evs(d, n)
    local out = {}
    for _ = 1, n do
      d:Step(0.05)
      for _, e in ipairs(d:PopEvents()) do e.at = d.rag and d.rag.ft or d.t; out[#out + 1] = e end
      if d.done then break end
    end
    return out
  end
  local function find(list, kind)
    local r = {}
    for _, e in ipairs(list) do if e.kind == kind then r[#r + 1] = e end end
    return r
  end
  -- a dive at the Molten Core's floor, about to break in (lo: the loadout)
  local function atFloor(seed, lo)
    lo = lo or {}
    lo.oil = lo.oil or 1e4
    local d = DD.NewDive(seed or 4242, lo)
    steps(d, 30)
    d.mobs, d.arriveT = {}, -1e9
    d:Teleport(394, 7)
    d:PopEvents()
    return d
  end
  local function wake(d)
    d:SetCell(395, d.cat.c, 0)
    steps(d, 4)
    return d
  end
  -- straight to the round (the scene played out)
  local function fight(d)
    wake(d)
    while d.rag and d.rag.phase == "intro" do d:Step(0.05) end
    d:PopEvents()
    return d
  end
  -- quiet: no Wrath, no Bursts, no Sons (for tests of one thing at a time)
  local function calm(d)
    d.rag.wrathT, d.rag.burstT, d.rag.waves = 1e9, 1e9, 99
  end
'''


def _run(lua, body, what):
    r = lua.execute(PRELUDE + body + "\n  return table.concat(fails, '; ')")
    if r:
        raise AssertionError("deepdelve ragnaros %s: %s" % (what, r))


def _art():
    for name, w, h in (("ragnaros", 512, 256), ("chamber", 256, 256), ("wall_10", 256, 256), ("creatures", 512, 512)):
        p = os.path.join(ROOT, "Art", "deepdelve", name + ".tga")
        assert os.path.exists(p), name + ".tga is missing"
        b = open(p, "rb").read(18)
        tw, th = struct.unpack("<HH", b[12:16])
        assert (tw, th) == (w, h), "%s.tga is %dx%d, not %dx%d" % (name, tw, th, w, h)
    src = open(os.path.join(ROOT, "tools", "make_deepdelve_art.py"), encoding="utf-8").read()
    ui = open(os.path.join(ROOT, "UI_DeepdelveRagnaros.lua"), encoding="utf-8").read()
    # the art script's chamber cells and the UI's names agree
    cells = re.search(r'CHAMBER = \[(.*?)\]', src).group(1)
    names = re.findall(r'"(\w+)"', cells)
    for k, n in (("lake", 0), ("vein", 2), ("rock", 3), ("burst", 5), ("shard", 6), ("chain", 7)):
        assert names[n] == k, "chamber cell %d is %s, not %s" % (n, names[n], k)
    assert 'UD.CHAMBER_ART = { lake = { 0, 1 }, vein = 2, rock = { 3, 4 }, burst = 5, shard = 6, chain = 7 }' in ui, "UD.CHAMBER_ART"
    crea = re.search(r'CREATURES = \[(.*?)\]', src, re.S).group(1)
    assert re.findall(r'"(\w+)"', crea)[32:34] == ["sonflame", "sonflame"], "the Sons of Flame at cells 32 and 33"
    for f in ("Sets/DeepdelversRegalia.lua", "tools/sets/deepdelvers_regalia.py", "DeepdelveRagnaros.lua", "DeepdelveRegalia.lua",
              "UI_DeepdelveRagnaros.lua", "UI_DeepdelveRegalia.lua"):
        assert os.path.exists(os.path.join(ROOT, f)), f
    toc = open(os.path.join(ROOT, "TapCatForever.toc"), encoding="utf-8").read().splitlines()
    for f in ("Sets\\DeepdelversRegalia.lua", "DeepdelveRagnaros.lua", "DeepdelveRegalia.lua", "UI_DeepdelveRagnaros.lua", "UI_DeepdelveRegalia.lua"):
        assert toc.count(f) == 1, "the TOC lists %s once" % f
    assert toc.index("DeepdelveStrata.lua") < toc.index("DeepdelveRagnaros.lua") < toc.index("DeepdelveRegalia.lua"), "load order"
    assert toc.index("UI_DeepdelveStrata.lua") < toc.index("UI_DeepdelveRagnaros.lua") < toc.index("UI_DeepdelveRegalia.lua"), "UI load order"
    assert toc.index("Sets\\TreasureHunter.lua") < toc.index("Sets\\DeepdelversRegalia.lua") < toc.index("DeepdelveData.lua"), "the set loads first"


def _chamber(seed, load_addon):
    lua = load_addon()
    _run(lua, r'''
  ck(DD.BiomeOpen(10) and DD.LIFT_OPEN == 9 and not T:DeepdelveCanStartAt(10), "the chamber is open, with no lift stop")
  ck(#DD.CHAMBER_SLOTS == 12, "12 vein slots: " .. #DD.CHAMBER_SLOTS)
  -- the map
  local d = atFloor(11)
  for c = 1, 15 do ck(d:Cell(395, c) == B.corerock, "the crust " .. c) end
  for _, s in ipairs(DD.CHAMBER_SLOTS) do ck(d:Cell(s.r, s.c) == B.sulfuron, "a dark slot before the round") end
  ck(d:Cell(402, 6) == B.raglake and d:Cell(402, 3) == B.raglake and d:Cell(402, 12) == B.raglake and d:Cell(402, 4) == B.sulfuron and d:Cell(402, 2) == B.sulfuron, "the lake and the pools")
  ck(not DD.Diggable(B.raglake) and DD.Diggable(B.ragvein), "the lake can't be dug, a vein can")
  ck(d:OnLake(401, 7) and d:OnLake(401, 12) and not d:OnLake(401, 4) and not d:OnLake(401, 2), "over the lava")
  -- breaking in: the scene
  wake(d)
  local rg = d.rag
  ck(rg and rg.phase == "intro" and d.cat.r == 397 and (d.cat.c == 3 or d.cat.c == 12), "the cat lands on a ledge: " .. d.cat.r .. "," .. d.cat.c)
  for c = 1, 15 do ck(d:Cell(395, c) == B.sulfuron, "the crust seals " .. c) end
  ck(d:LightAt(402, 15) == "lit", "the lake lights the chamber")
  local list = evs(d, 1)
  local oil, t = d.oil, d.t
  ck(not d:Click(d.cat.c + 1, 397, true), "no clicks in the scene")
  list = evs(d, 80)
  ck(#find(list, "ragRise") == 1 and #find(list, "ragLine") >= 1, "Ragnaros rises and speaks")
  ck(d.oil == oil and d.t == t, "the scene holds the dive")
  while d.rag.phase == "intro" do list = evs(d, 1) end
  ck(rg.phase == "fight" and rg.intro == N.RAG_INTRO, "the first time the scene is the long one")
  -- the round: veins, the lantern waits
  list = evs(d, 1)
  local info = d:RagInfo()
  ck(info.live == N.VEINS_LIVE and info.veins == N.VEINS and #find(list, "veinGlow") == N.VEINS_LIVE, "4 veins glow, 8 in all: " .. info.live)
  oil = d.oil
  steps(d, 40)
  ck(near(d.oil, oil), "the oil waits in the chamber")

  -- hits: 6 at most, 3 at least
  ck(d:HitsFor(B.ragvein) == 6, "a weak pick: 6 hits")
  d.lo.power = 1e6
  ck(d:HitsFor(B.ragvein) == 3, "a great pick: 3 hits")
  d.lo.power = 300 / 4
  ck(d:HitsFor(B.ragvein) == 4, "in between: ceil(300 / P)")

  -- digging a vein: its shard into the Lockbox, the slot goes dark, another glows 1.5 s later
  d = fight(atFloor(12, { power = 1e6 }))
  calm(d)
  steps(d, 1)
  d:PopEvents()
  d:Teleport(401, 2)
  d:SetCell(401, 1, B.ragvein)
  local box0 = d.box.events
  d:Click(1, 401, true)
  list = evs(d, 30)
  d:Release()
  ck(#find(list, "shard") == 1 and d.rag.shards == 1 and d:Cell(401, 1) == B.sulfuron, "a shard, the slot goes dark")
  ck(d.box.events - box0 == DD.ShardGlim(0) and DD.ShardGlim(0) == 1700 and DD.ShardGlim(4) == 2720, "1,700 into the Lockbox")
  local shardAt = find(list, "shard")[1] and find(list, "shard")[1].at or 0
  for _, e in ipairs(evs(d, 40)) do list[#list + 1] = e end
  local grew = find(list, "veinGlow")
  ck(#grew == 1 and grew[1].at >= shardAt + N.VEIN_REGROW - 0.06 and grew[1].at <= shardAt + N.VEIN_REGROW + 0.11, "another vein 1.5 s later")
  -- the veins run out
  d.rag.spawned = d.rag.veins
  d.rag.regrow = { 0.01 }
  steps(d, 2)
  ck(d.rag.spawned == d.rag.veins, "no more than 8 + Heat veins")

  -- the Wrath of Ragnaros: a 1 s glow, then the ring, every 6 s
  d = fight(atFloor(13))
  d.rag.burstT, d.rag.waves = 1e9, 99
  d:Teleport(401, 11)
  list = evs(d, 260)
  local glows, rings = find(list, "wrathGlow"), find(list, "wrath")
  ck(#glows >= 2 and #rings >= 2, "the Wrath comes: " .. #glows .. " " .. #rings)
  ck(near(rings[1].at - glows[1].at, N.WRATH_TELL, 0.06) and near(glows[1].at, N.WRATH_EVERY - N.WRATH_TELL, 0.06), "telegraphed 1 s ahead: " .. glows[1].at)
  ck(near(rings[2].at - rings[1].at, N.WRATH_EVERY, 0.06), "every 6 s")
  -- the knock: 3 cells away from Ragnaros, harmless on rock
  d = fight(atFloor(14))
  calm(d)
  d:Teleport(401, 11)
  local paws = d.paws
  ck(d:Wrath(), "a cat by the lake is hit")
  steps(d, 20)
  ck(d.cat.r == 401 and d.cat.c == 14 and d.paws == paws, "knocked to 14, on rock, no harm: " .. d.cat.c)
  -- onto a pool: a paw
  d.invuln = 0
  d:Teleport(401, 9)
  paws = d.paws
  d:Wrath()
  list = evs(d, 20)
  ck(d.paws == paws - 1 and #find(list, "lakeBurn") == 1 and not d:OnLake(d.cat.r, d.cat.c), "into the pool: a paw, and the cat hops off")
  -- out of reach: no knock; rock stops it
  d.invuln = 0
  d:Teleport(397, 2)
  ck(not d:Wrath(), "the far ledge is out of reach")
  d:Teleport(397, 4)
  d:Wrath(); steps(d, 10)
  ck(d.cat.c == 2, "stopped by the wall: " .. d.cat.c)
  -- Heat makes him quicker
  d = DD.NewDive(15, { oil = 1e4, heat = 5 })
  steps(d, 30); d.mobs = {}; d:Teleport(394, 7)
  fight(d)
  d.rag.burstT, d.rag.waves = 1e9, 99
  list = evs(d, 120)
  glows = find(list, "wrathGlow")
  ck(#glows >= 1 and near(glows[1].at, N.WRATH_EVERY / 1.5 - N.WRATH_TELL, 0.06), "Heat 5: every 4 s: " .. tostring(glows[1] and glows[1].at))
  ck(d.rag.veins == N.VEINS + 5 and DD.SonsWave(5) == 3 and DD.SonsWave(10) == 4 and DD.SonsWave(0) == 2
    and DD.SonsWave(1) == 2 and DD.SonsWave(2) == 2 and DD.SonsWave(3) == 3 and DD.SonsWave(8) == 4, "Heat: veins and Sons, a step at a time")

  -- Lava Bursts: the cat's cell glows 1 s, then erupts; stepping off saves the paw
  d = fight(atFloor(16))
  d.rag.wrathT, d.rag.waves = 1e9, 99
  d:Teleport(401, 4)
  paws = d.paws
  list = evs(d, 82)
  local marks, bursts = find(list, "burstMark"), find(list, "burst")
  ck(#marks >= 1 and #bursts >= 1 and near(bursts[1].at - marks[1].at, N.BURST_TELL, 0.06) and marks[1].r == 401 and marks[1].c == 4, "marked under the cat, 1 s ahead")
  ck(bursts[1] and bursts[1].hit and d.paws < paws, "standing still costs a paw")
  d.invuln = 0
  d.rag.burstT = 0.01
  steps(d, 2)
  d:Click(6, 401, false)
  list = evs(d, 25)
  ck(#find(list, "burst") >= 1 and not find(list, "burst")[1].hit, "stepping off: no paw")
  -- the lake: standing on it burns, the Fire Ward may spare the paw
  d = fight(atFloor(17, { ward = 5 }))
  calm(d)
  local warded, burned = 0, 0
  for k = 1, 30 do
    d.invuln, d.paws = 0, 9
    d:Teleport(401, 7)
    list = evs(d, 10)
    warded = warded + #find(list, "warded")
    burned = burned + #find(list, "hurt")
  end
  ck(warded > 10 and burned > 2 and warded + burned >= 28, "the Fire Ward spares about 3 in 4: " .. warded .. " / " .. burned)

  -- the Sons of Flame: 2 at 15 s (one wave), 3 bonks each
  d = fight(atFloor(18))
  d.rag.wrathT, d.rag.burstT = 1e9, 1e9
  d.invuln = 1e9
  d:Teleport(397, 3)
  list = evs(d, 15 * 20 - 4)
  ck(d.rag.sons == 0, "no Sons before 15 s")
  list = evs(d, 6)
  ck(#find(list, "mobArrive") == 2 and d.rag.sons == 2, "2 Sons at 15 s: " .. d.rag.sons)
  list = evs(d, 10 * 20)
  ck(d.rag.sons == 2 and d.rag.waves == 1, "one wave: " .. d.rag.sons)
  local son = d.mobs[1]
  ck(son and son.key == "sonflame" and son.hp == 3 and son.def.fire and not son.def.fizzle, "a Son of Flame: 3 bonks, never fizzles")

  -- the end: the purge, the Ember, the chamber bonus, the dive banks in full
  d = fight(atFloor(19, { ember = 1 }))
  ck(d.rag.dur == N.RAG_SECS + N.RAG_EMBER, "Ember Heart: +5 s")
  calm(d)
  d.invuln = 1e9
  d.pouch = { B.o_elementium, B.o_elementium }
  d.rag.ft = d.rag.dur - 0.06
  list = evs(d, 2)
  ck(d.rag.phase == "outro" and d.rag.cleared and d.chamber and #find(list, "ragPurge") == 1, "the round ends")
  ck(#find(list, "relic") == 1 and d.relicsFound[#d.relicsFound] == "ember", "Executus's Ember")
  ck(not d:Click(3, 397, true), "no clicks while the rope pulls")
  list = evs(d, 80)
  ck(d.done and d.ending == "chamber" and not d.result.ko and d.result.mult == 1.25 and d.result.rag.cleared, "banked in full with +25%")
  ck(d.result.line:find("BY FIRE BE PURGED.", 1, true) and d.result.oreBlocks == 2, "the line, the whole pouch")
  -- a knockout in the round: shards kept, no bonus
  d = fight(atFloor(20, { paws = 1 }))
  calm(d)
  d:Teleport(401, 2)
  d:SetCell(401, 1, B.ragvein)
  d.lo.power = 1e6
  d:Click(1, 401, true)
  steps(d, 25)
  local ev0 = d.box.events
  d:Hurt("test")
  ck(d.done and d.ending == "ko" and d.result.mult == 1 and not d.result.rag.cleared and d.result.events >= ev0 and ev0 >= 1700, "a knockout keeps the shards, no bonus")
  -- a second visit: the short scene
  d = DD.NewDive(21, { oil = 1e4, ragClears = 1 })
  steps(d, 30); d.mobs = {}; d:Teleport(394, 7)
  wake(d)
  ck(d.rag.intro == N.RAG_INTRO_AGAIN and not d.rag.first, "the short scene after the first finale")
''', "chamber")


def _bank(seed, load_addon):
    lua = load_addon()
    _run(lua, r'''
  local function playOut(heatSet)
    T:DeepdelveSetHeat(heatSet)
    local d = T:DeepdelveStart({ seed = 777 })
    steps(d, 30); d.mobs = {}
    ck(d.lo.heat == T:DeepdelveHeat().play, "the loadout plays the chosen Heat")
    d:Teleport(394, 7)
    d:SetCell(395, 7, 0)
    steps(d, 4)
    while d.rag and d.rag.phase == "intro" do d:Step(0.05) end
    d.rag.wrathT, d.rag.burstT, d.rag.waves = 1e9, 1e9, 99
    d.invuln = 1e9
    d.rag.ft = d.rag.dur
    for _ = 1, 100 do if d.done then break end; d:Step(0.05) end
    return d
  end
  local st = T:DeepdelveState()
  local a = T:DeepdelveAccount()
  local coins = T.db.coins
  local d = playOut(nil)
  ck(d.done and d.result.kind == "chamber", "a finished finale")
  local rep = T.ddReport
  ck(st.ragClears == 1 and st.heat == 1 and rep.rag.cleared and rep.rag.first and rep.rag.heatUp == 1, "Heat 1, one finale")
  ck(T.db.titles[DD.RAG_TITLE] and T.db.titles[DD.DEEP_TITLE], "the titles Waker of the Firelord and the Deep Delver")
  ck(a.biomeFirst[10] and T.db.coins - coins >= 500, "500 TapCoins for the account's first reach: " .. (T.db.coins - coins))
  ck(st.relics.ember, "Executus's Ember on the Relic shelf")
  ck(st.stats.shards == 0 and rep.rag.shards == 0, "no shards dug")
  -- again at Heat 1: Heat 2; a lower Heat never raises it
  playOut(nil)
  ck(st.heat == 2 and st.ragClears == 2, "Heat 2")
  ck(T:DeepdelveSetHeat(0).play == 0 and st.heatSet == 0, "set Heat 0")
  playOut(0)
  ck(st.heat == 2 and st.ragClears == 3, "a finale at Heat 0 keeps Heat 2")
  ck(T:DeepdelveSetHeat(9).play == 2 and st.heatSet == nil, "never above the cat's Heat; the top means always the highest")
  st.heat = 10
  playOut(nil)
  ck(st.heat == 10, "Heat stops at 10")
  -- the coins only once per account
  coins = T.db.coins
  playOut(nil)
  ck(T.db.coins - coins < 500, "the 500 TapCoins once")
  -- the drills never give Heat (nothing in the idle path), a knockout gives none
  local d2 = T:DeepdelveStart({ seed = 778 })
  steps(d2, 30); d2.mobs = {}
  d2:Teleport(394, 7); d2:SetCell(395, 7, 0); steps(d2, 4)
  while d2.rag and d2.rag.phase == "intro" do d2:Step(0.05) end
  local clears = st.ragClears
  d2.invuln = 0; d2.paws = 1; d2:Hurt("test")
  ck(d2.done and st.ragClears == clears and st.heat == 10 and not T.ddReport.rag.cleared, "a knockout: no finale")
  -- save: junk Heat settings, shards, merging
  st.heatSet, st.stats.shards = "x", -4
  DD.Repair(st)
  ck(st.heatSet == nil and st.stats.shards == 0, "junk repaired")
  st.heatSet = 15
  DD.GAME.repair(st)
  ck(st.heatSet == nil, "a Heat over the cat's own goes")
  st.heatSet = 3
  DD.GAME.repair(st)
  ck(st.heatSet == 3, "a lower Heat is kept")
  local x, y = DD.Defaults(), DD.Defaults()
  x.heat, x.ragClears, x.stats.shards = 4, 6, 10
  y.heat, y.ragClears, y.stats.shards, y.heatSet = 2, 1, 5, 1
  DD.GAME.merge(x, y)
  ck(y.heat == 4 and y.ragClears == 6 and y.stats.shards == 15 and y.heatSet == 1, "merge: the best Heat and finales, shards summed")
  -- an older save with no M8 fields loads
  local old = { v = 1, glim = 5, stats = { dives = 2 } }
  DD.GAME.repair(old)
  ck(old.heat == 0 and old.heatSet == nil and old.stats.shards == 0, "an old save loads")
''', "bank")


def _regalia(seed, load_addon):
    lua = load_addon()
    _run(lua, r'''
  local set = T.COSMETIC_SET_BY_KEY[DD.REGALIA_SET]
  ck(set and set.deepdelve and #set.items == 9, "the Deepdelver's Regalia: 9 pieces: " .. (set and #set.items or 0))
  for _, id in ipairs({ "set_ddreg_helm", "set_ddreg_candle", "set_ddreg_cart", "set_ddreg_pick", "set_ddreg_lantern",
                        "set_ddreg_satchel", "set_ddreg_aura", "set_ddreg_glow", "set_ddreg_chips" }) do
    local it = T.ITEMS[id]
    ck(it and it.set == DD.REGALIA_SET and not it.bossName, id .. " in the set")
    local lines = it and T:CosmeticSetLines(it) or {}
    ck(lines[1] and lines[1]:find("Deepdelve", 1, true) and lines[#lines]:find("Deepdelver's Regalia", 1, true), id .. ": where it comes from")
  end
  ck(T.ITEMS.set_ddreg_aura.slot == "effect" and T.ITEMS.set_ddreg_chips.slot == "tap" and T.ITEMS.set_ddreg_lantern.slot == "off", "slots")
  local cls = T.db.class
  local owned = T:Owned(cls)
  local st = T:DeepdelveState()
  -- nothing earned yet
  ck(#T:DeepdelveRegaliaGrant() == 0, "nothing yet")
  -- the helm: the Molten Core
  st.firsts[DD.MC] = PG.Day()
  T:DeepdelveRegaliaGrant()
  ck(owned.set_ddreg_helm, "the Molten Miner's Helm")
  -- the candle: 100 kobolds, through a dive's bank
  st.stats.kobolds = 99
  ck(#T:DeepdelveRegaliaGrant() == 0, "99 kobolds: not yet")
  T:DeepdelveBank({ glim = 0, deep = 5, kobolds = 1, runSecs = 10 })
  ck(owned.set_ddreg_candle and T.ddReport.cosmetics and #T.ddReport.cosmetics >= 1, "the 100th kobold: the Kobold Candle, in the report")
  -- the aura: Heat 5
  st.heat = 4
  T:DeepdelveRegaliaGrant()
  ck(not owned.set_ddreg_aura, "Heat 4: no aura")
  st.heat = 5
  T:DeepdelveRegaliaGrant()
  ck(owned.set_ddreg_aura, "Heat 5: the Ragnaros Ember Aura")
  -- the Sulfuron Pick: 5 finales (or 8 relics)
  st.ragClears = 4
  T:DeepdelveRegaliaGrant()
  ck(not owned.set_ddreg_pick, "4 finales: no pick")
  st.ragClears = 5
  T:DeepdelveRegaliaGrant()
  ck(owned.set_ddreg_pick, "5 finales: the Sulfuron Pick")
  local how
  for _, r in ipairs(T:DeepdelveCabinetRewards()) do if r.key == "sulfpick" then how = r.how end end
  ck(how and how:find("5 Ragnaros finales", 1, true), "the Cabinet says how: " .. tostring(how))
  -- the Deep Strata Glow at Stratum 10
  st.strata.n = 10
  T:DeepdelveRegaliaGrant()
  ck(owned.set_ddreg_glow, "the Deep Strata Glow")
  -- the Cabinet's third row: Crystal Chips
  for i = 13, 18 do st.cab[DD.CRYSTALS[i].key] = true end
  T:DeepdelveRegaliaGrant()
  ck(owned.set_ddreg_chips, "Crystal Chips")
  -- once, and for this cat only
  ck(#T:DeepdelveRegaliaGrant() == 0, "once")
  local other
  for _, c in ipairs(T.CLASSES) do if c.key ~= cls then other = c.key; break end end
  ck(not T:Owned(other).set_ddreg_helm, "this cat only")
  -- the boost earns all of them
  T.db.ui = T.db.ui or {}; T.db.ui.testMode = true
  ck(T:TestBoost("dd_regalia_all"), "the boost runs")
  for _, it in ipairs(set.items) do ck(owned[it.id], "the boost gives " .. it.id) end
''', "regalia")


def _hooks(seed, load_addon):
    lua = load_addon()
    _run(lua, r'''
  local C = T.QUEST_COUNTERS
  local st = T:DeepdelveState()
  ck(C.ddDives and C.ddOre and C.ddGeodes and C.ddDepth, "the four counters")
  local d0, o0, g0, p0 = C.ddDives(T.db), C.ddOre(T.db), C.ddGeodes(T.db), C.ddDepth(T.db)
  ck(not T:QuestCounterOpen("ddDives") and not T:QuestCounterOpen("ddDepth"), "no Deepdelve quest before a first dive")
  T:DeepdelveBank({ glim = 10, deep = 60, biome = 3, oreBlocks = 4, runSecs = 100, geodes = { { grade = 1, tier = 1, time = 5 }, { grade = 2, tier = 1, time = 5 }, { grade = 3, tier = 1 } } })
  ck(C.ddDives(T.db) == d0 + 1 and C.ddOre(T.db) == o0 + 4 and C.ddGeodes(T.db) == g0 + 2 and C.ddDepth(T.db) == p0 + 2,
    "dives, ore, Clean or Perfect geodes and new biomes count: " .. C.ddGeodes(T.db) .. " " .. C.ddDepth(T.db))
  ck(T:QuestCounterOpen("ddDives") and T:QuestCounterOpen("ddGeodes") and T:QuestCounterOpen("ddDepth"), "offered once a cat has dived")
  T:DeepdelveBank({ glim = 1, deep = 2, runSecs = 8 })
  ck(C.ddDives(T.db) == d0 + 1 and st.stats.dives >= 2, "a quick Head Up is not a quest's dive")
  -- "Delve Deeper" follows the account's deepest record: an alt's first biomes don't count, a deeper one does
  local main = T.db.class
  local alt
  for _, c in ipairs(T.CLASSES) do if c.key ~= main then alt = c.key; break end end
  T.db.class = alt; T.tradeClass = nil
  T:DeepdelveBank({ glim = 5, deep = 40, biome = 2, runSecs = 20 })
  ck(C.ddDepth(T.db) == p0 + 2, "an alt's Fargodeep is no new biome for the account: " .. C.ddDepth(T.db))
  T:DeepdelveBank({ glim = 5, deep = 100, biome = 4, runSecs = 20 })
  ck(C.ddDepth(T.db) == p0 + 3, "the alt's record past the account's: " .. C.ddDepth(T.db))
  ck(T:QuestCounterOpen("ddDepth"), "still offered while a biome is left")
  local ast = T:DeepdelveState()
  ast.rec = DD.CHAMBER_TOP
  ck(not T:QuestCounterOpen("ddDepth"), "not offered once the account has reached Ragnaros's chamber")
  ast.rec = 100
  T.db.class = main; T.tradeClass = nil
  st.stats.qdives = "junk"
  DD.Repair(st)
  ck(st.stats.qdives == 0, "junk quest dives repaired")
  st.stats.qdives = 1
  local names = {}
  for _, t in ipairs(T.QUEST_TEMPLATES.daily) do names[t[1]] = t end
  for _, t in ipairs(T.QUEST_TEMPLATES.weekly) do names[t[1]] = t end
  ck(names["Into the Deep"] and names["Seam Reader"] and names["Delve Deeper"] and names["Delve Deeper"][3] == "ddDepth", "the templates")
  for _, t in pairs(names) do ck(not t[2]:find("!", 1, true), "quest text " .. t[1]) end
  -- the Drills never count a dive
  PG.MODULE.advance(T, 3600, true)
  ck(C.ddDives(T.db) == d0 + 1, "the drills are not dives")

  -- the Leaderboard: the deepest record, Stratum and Heat
  st.rec, st.strata.n, st.heat = 397, 3, 2
  local x = T:LeaderboardOwnExtra()
  ck(x.dd and x.dd[1] == 397 and x.dd[2] == 3 and x.dd[3] == 2, "the Deepdelve numbers")
  local e = { n = "Kitty-Forever", xts = 1700000000, x = x }
  local text = T.LeaderboardExtraText(e)
  ck(text and text:find(";D397.3.2", 1, true), "sent as a field: " .. tostring(text))
  local n, ts, back = T.LeaderboardParseExtra(text)
  ck(back and back.dd and back.dd[1] == 397 and back.dd[3] == 2, "read back")
  -- an older version's line (no Deepdelve field) reads fine, a line with one and no Tycoon field too
  x.y = nil
  local t2 = T.LeaderboardExtraText(e)
  local _, _, b2 = T.LeaderboardParseExtra(t2)
  ck(b2 and b2.dd and b2.dd[1] == 397 and b2.y == nil, "Deepdelve without the Tycoon numbers")
  local old = t2:gsub(";D[%d%.]+", "")
  local _, _, b3 = T.LeaderboardParseExtra(old)
  ck(b3 and b3.dd == nil, "an older line")
  ck(not T.LeaderboardValidExtra({ lv = x.lv, sk = x.sk, g = 1, dd = { 1, 2 } }), "a broken Deepdelve field is refused")
  local board
  for _, pb in ipairs(T.LB_PROF_BOARDS) do if pb[1] == "delve" then board = pb end end
  ck(board and not board[5]:find("!", 1, true), "the Deepdelve board")

  -- the first-time hints: each once per account, never with hints off
  local a = T:DeepdelveAccount()
  a.tutorial = {}
  local d = DD.NewDive(5, {})
  local k, txt = T:DeepdelveTutorial(d, { kind = "go" })
  ck(k == "dig" and txt:find("Hold to keep digging", 1, true), "the first hint")
  ck(T:DeepdelveTutorial(d, { kind = "go" }) == nil, "once")
  ck(T:DeepdelveTutorial(d, { kind = "ore" }) == "ore" and T:DeepdelveTutorial(d, { kind = "creak" }) == "creak", "ore and creaks")
  d.t, d.oil, d.oilMax = 30, 40, 100
  ck(T:DeepdelveTutorial(d, nil) == "headup", "half the oil gone: heading up")
  ck(a.tutorial.dig and a.tutorial.ore and a.tutorial.creak and a.tutorial.headup, "kept per account")
  for _, h in ipairs(DD.TUTORIAL) do ck(not h.text:find("!", 1, true) and #h.text <= 80, "hint text " .. h.key) end
  T:TestBoost("dd_tutorial_again")
  T.db.ui.ddHints = false
  ck(T:DeepdelveTutorial(d, { kind = "go" }) == nil, "hints off")
  T.db.ui.ddHints = nil

  -- boosts
  T.db.ui.testMode = true
  for _, list in ipairs({ DD.RAG_BOOSTS, DD.REGALIA_BOOSTS }) do
    for _, b in ipairs(list) do ck(not b[2]:find("!", 1, true) and b[1]:find("^dd_"), "boost " .. b[1]) end
  end
  T:DeepdelveStart({ seed = 31 })
  steps(T.ddDive, 30)
  ck(T:TestBoost("dd_rag_floor") and T.ddDive.cat.r == 394, "boost: the Molten Core's floor")
  ck(T:TestBoost("dd_rag_wake") and T.ddDive.rag, "boost: wake Ragnaros")
  ck(T:TestBoost("dd_rag_end") and T.ddDive.rag.ft >= T.ddDive.rag.dur - 3, "boost: the round's end")
  ck(T:TestBoost("dd_rag_heat") and T:DeepdelveState().heat >= 1, "boost: Heat")
  ck(T:TestBoost("dd_rag_heatmax") and T:DeepdelveState().heat == 10, "boost: Heat 10")
  ck(T:TestBoost("dd_rag_cool") and T:DeepdelveState().heat == 0, "boost: Heat 0")
''', "hooks")


def _ui(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  T.db.ui = T.db.ui or {}; T.db.ui.testMode = true
  local U = T.UI.DD
  ck(T.UI.DeepdelveOpen, "the way in")
  T.UI.DeepdelveOpen()
  local v = U.v
  ck(v and v.ragTex and v.ragBar and v.ragSay and v.burstTex and #v.burstTex == 4 and v.hint, "the chamber's pools are made with the playfield")
  local function frame(e) _clock = _clock + e; v.scripts.OnUpdate(v, e) end
  -- the hub: the Heat row shows once the cat has Heat
  local st = T:DeepdelveState()
  U.SelectHubTab("dive")
  ck(not v.hubPages.dive.heat:IsShown(), "no Heat row before the first finale")
  st.heat = 3
  U.RefreshHub()
  ck(v.hubPages.dive.heat:IsShown() and v.hubPages.dive.heat.text.text == "Heat 3", "the Heat row")
  v.hubPages.dive.heat.down.scripts.OnClick(v.hubPages.dive.heat.down)
  ck(T:DeepdelveHeat().play == 2 and v.hubPages.dive.heat.text.text == "Heat 2", "- plays lower")
  v.hubPages.dive.heat.up.scripts.OnClick(v.hubPages.dive.heat.up)
  ck(T:DeepdelveHeat().play == 3 and st.heatSet == nil, "+ back to the top")
  st.ragClears = 2
  local lines = U.RecordLines("records")
  ck(lines[2][1] == "Firelord's Heat" and lines[2][2] == "3, 2 finales", "the Records line")
  -- a dive into the chamber
  st.heat, st.heatSet = 0, nil
  T.db.owned = T.db.owned or {}
  T:Owned().set_ddreg_pick = 1
  U.HubDive()
  local d = T.ddDive
  for _ = 1, 30 do frame(0.05) end
  ck(v.sulfPick, "the Sulfuron Pick is the cat's pick")
  d.mobs = {}
  T:TestBoost("dd_rag_floor")
  for _ = 1, 3 do frame(0.05) end
  T:TestBoost("dd_rag_wake")
  -- the particle and float pools fill on first use (and the model frame is tried once): fill them first
  for _ = 1, 2 do frame(0.05) end
  v.P:Emit(0, 0, v.P.max, "sparks")
  for _ = 1, 8 do U.Float("x", d.cat.r, d.cat.c) end
  local made = #_frames
  for _ = 1, 40 do frame(0.05) end
  ck(d.rag and d.rag.phase == "intro" and v.ragSay:IsShown(), "the scene: the speech plate")
  ck(v.ragTex:IsShown() or (v.ragModel and v.ragModel:IsShown()), "Ragnaros shows")
  local slot = v.slots[((402 - v.baseRow) * 16) + 7 + 1]
  ck(slot and slot.file == "chamber", "the lake is drawn from chamber.tga: " .. tostring(slot and slot.file))
  ck(v.wallFile == "wall_10", "the chamber's wall: " .. tostring(v.wallFile))
  while d.rag.phase == "intro" do frame(0.05) end
  for _ = 1, 10 do frame(0.05) end
  ck(v.ragBar:IsShown() and v.ragBar.title.text:find("Sulfuron Harvest", 1, true), "the round's bar: " .. tostring(v.ragBar.title.text))
  -- the bar reads the round straight from d.rag (no RagInfo table a tick)
  local infos, ragInfo = 0, d.RagInfo
  d.RagInfo = function(...) infos = infos + 1; return ragInfo(...) end
  for _ = 1, 10 do frame(0.05) end
  d.RagInfo = nil
  ck(infos == 0, "the bar builds no RagInfo while it plays: " .. infos)
  ck(v.ragBar.right.text:find("of " .. d.rag.veins .. " shards", 1, true), "the bar's shards: " .. tostring(v.ragBar.right.text))
  ck(U.HintLine(d):find("veins", 1, true), "the status strip's hint")
  -- the Wrath: the ring grows; a burst mark shows
  d.rag.wrathT = 0.01
  local ringSeen, wrathSeen = false, false
  local onWrath = U.ON.wrath
  U.ON.wrath = function(...) wrathSeen = true; return onWrath(...) end
  for _ = 1, 44 do
    frame(0.05)
    if v.ringT ~= nil and v.ragRing:IsShown() then ringSeen = true end
  end
  U.ON.wrath = onWrath
  ck(wrathSeen and ringSeen, "the Wrath's ring is drawn when the wrath comes: " .. tostring(wrathSeen) .. " " .. tostring(ringSeen))
  ck(v.ringT == nil and not v.ragRing:IsShown(), "and the ring goes")
  U.ON.wrath(v, d, { kind = "wrath" })
  U.RenderRagnaros(d, 0.05, v.baseRow)
  ck(v.ringT and v.ringT > 0 and v.ragRing:IsShown(), "a wrath event: the ring")
  d.rag.burstT = 0.01
  frame(0.05); frame(0.05)
  ck(v.burstTex[1]:IsShown(), "the burst mark")
  -- every new event has a handler
  for _, k in ipairs({ "ragnaros", "ragLine", "ragRise", "ragFight", "veinGlow", "shard", "wrathGlow", "wrath", "knock",
                       "burstMark", "burst", "lakeBurn", "ragPurge" }) do
    ck(U.ON[k], "a handler for " .. k)
  end
  ck(#_frames == made, "nothing new made while it plays: " .. (#_frames - made))
  -- the end: the report's line
  d.invuln = 1e9
  T:TestBoost("dd_rag_end")
  for _ = 1, 160 do frame(0.05) end
  ck(d.done and d.ending == "chamber", "the finale ends the dive")
  local rl = U.HomeLines(T.ddReport)
  local found = false
  for _, l in ipairs(rl) do if l:find("Ragnaros's chamber", 1, true) then found = true end end
  ck(found, "the report's chamber line: " .. table.concat(rl, " | "))
  ck(#rl <= U.REPORT_LINES, "the report's lines fit")
  -- the model check: a frame that loaded a file counts, one that didn't doesn't
  -- the 3D model stays inside the playfield: under the lake it waits at the bottom edge, faded out
  local fh = U.FIELD.h
  v.frac = 0
  local y, a = U.RagModelPlace(v, 600)
  ck(y <= fh and a == 0, "deep in the lake: hidden, at the edge: " .. y .. " " .. a)
  y, a = U.RagModelPlace(v, fh - 10)
  ck(y == fh and a > 0 and a < 1, "coming up: fading in at the edge: " .. y .. " " .. a)
  y, a = U.RagModelPlace(v, 300)
  ck(y == 330 and a == 1, "risen: where he stands")
  v.frac = 0.5
  y, a = U.RagModelPlace(v, fh)
  ck(y - 0.5 * 40 <= fh, "the camera's scroll counts")
  -- the tooltips say what is true
  local tl = {}
  local tt = { AddLine = function(_, t) tl[#tl + 1] = t end }
  U.RagTip(tt)
  U.HeatTip(tt)
  local all = table.concat(tl, " | ")
  ck(all:find("after 15 seconds", 1, true) and not all:find("halfway", 1, true), "the Sons' time: " .. all)
  ck(all:find("at its highest Heat", 1, true), "the Heat goes up at its highest Heat")
  ck(U.SonsLine() == "2 Sons of Flame at Heat 0, 3 from Heat 3 and 4 from Heat 8.", "the Sons by Heat: " .. U.SonsLine())
  ck(U.RagModelLoaded({ GetModelFileID = function() return 123 end }) and not U.RagModelLoaded({ GetModelFileID = function() return nil end }), "the model check")
  -- the hint plate
  T:DeepdelveAccount().tutorial = {}
  U.HandleEvents({ { kind = "go" } })
  ck(v.hint:IsShown() and v.hint.text.text:find("block below your cat", 1, true), "the first hint shows")
  -- an ore while it shows: the dig hint stays, and the ore hint is not used up
  U.RenderHint(0.5)
  local function oreEv() return { kind = "ore", r = d.cat.r, c = d.cat.c, block = B.o_copper } end
  U.HandleEvents({ oreEv(), { kind = "creak", r = d.cat.r - 1, c = d.cat.c } })
  ck(v.hint.text.text:find("block below your cat", 1, true), "a new hint never cuts one off")
  ck(not T:DeepdelveAccount().tutorial.ore and not T:DeepdelveAccount().tutorial.creak, "and the skipped ones stay for later")
  for _ = 1, 200 do U.RenderHint(0.05) end
  ck(not v.hint:IsShown(), "and goes")
  U.HandleEvents({ oreEv() })
  ck(v.hint:IsShown() and v.hint.text.text:find("Ore glints", 1, true), "the next ore brings the ore hint")
''', "ui")


def _text():
    bad = []
    for fn in ("DeepdelveRagnaros.lua", "DeepdelveRegalia.lua", "UI_DeepdelveRagnaros.lua", "UI_DeepdelveRegalia.lua",
               os.path.join("tools", "sets", "deepdelvers_regalia.py")):
        src = open(os.path.join(ROOT, fn), encoding="utf-8").read()
        for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', src):
            s = m.group(1)
            if "!" in s and " " in s and not s.startswith("^"):
                bad.append("%s: %s" % (fn, s))
        if "—" in src:
            bad.append(fn + ": an em dash")
    notes = open(os.path.join(ROOT, "notes", "1.7.17", "deepdelve.md"), encoding="utf-8").read()
    bullets = [l for l in notes.splitlines() if l.startswith("- ")]
    if not (2 <= len(bullets) <= 6) or "—" in notes or "!" in notes or "Ragnaros" not in notes or "Regalia" not in notes \
            or "What's New card:" not in notes or not notes.startswith("**"):
        bad.append("notes: %d bullets, Ragnaros and the Regalia named, the What's New card" % len(bullets))
    if bad:
        raise AssertionError("deepdelve ragnaros text: " + "; ".join(bad))

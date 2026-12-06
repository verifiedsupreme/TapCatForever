# Deepdelve's deep halls (1.8.0 flagship mini-game), milestone M7 (design 2.4 to 2.6, 3.1, 4.3, 5.2 and 6.4):
# Blackrock Depths, the Magma Halls and the Molten Core are open, with their ores, hazards, lift stops (to the
# Molten Core, none in Ragnaros's chamber) and the Fire Ward Charm on sale; Anvilrage Guardsmen throw two
# hammers in a row after one wind up and may leave the Shadowforge Key; Dark Iron Demolitionists plant a 3 s
# charge (radius 2) at a wall near the cat and give a bomb when bonked; Fireguards climb out of new lava in
# Blackrock Depths and leave Blood of the Mountain; Lava Elementals leave a fire trail that costs a paw; Lava
# Surgers glow 1 s and charge along their row to the first rock; Firesworn blow up (radius 1) half a second
# after they go down; Molten Giants wake on a bonk, stomp the loose rock down, shrug off lava and water, take
# 5 from falling rock and blasts, and leave 2 to 4 Elementium; Runes of the Firelord (2 a dive) burn for 20 s
# once the light finds them, water or the Aqual Quintessence douses them for 150 x the biome's Glimmer, left
# alone or dug they erupt as lava; Duke Hydraxis's messenger brings the Aqual Quintessence the first time a cat
# reaches the Molten Core, and every later dive carries one; the Grim Guzzler keg (3 dives in 10) gives 30%
# faster swings for 20 s; the heat; the title for reaching the Molten Core; save repair; test boosts.
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")


def check(seed, load_addon):
    _biomes(seed, load_addon)
    _dwarves(seed, load_addon)
    _fire(seed, load_addon)
    _giant(seed, load_addon)
    _trophy(seed, load_addon)
    _runes(seed, load_addon)
    _bank(seed, load_addon)
    _text()
    print("deepdelve deep halls section (Blackrock Depths, the Magma Halls, the Molten Core, Anvilrage Guardsmen, "
          "Demolitionists, Fireguards, Lava Elementals, Lava Surgers, Firesworn, Molten Giants, runes and the Aqual "
          "Quintessence, the Grim Guzzler keg, heat, title, save, boosts, plain text): all checks passed")


PRELUDE = r'''
  local T = TapCatForever
  local DD, PG, N = T.DD, T.PG, T.DD.N
  local B, BLOCKS = DD.B, DD.BLOCKS
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function near(a, b, eps) return math.abs((a or 0) - (b or 0)) <= (eps or 1e-6) end
  local function idx(r, c) return r * 16 + c end
  local function steps(d, n) for _ = 1, n do d:Step(0.05) end end
  CALM = true
  table.insert(DD.INIT_HOOKS, function(d)
    if CALM then d.SpawnMob = function() end end
  end)
  local function dive(seed, lo)
    lo = lo or {}
    lo.oil = lo.oil or 1e4
    local d = DD.NewDive(seed or 4242, lo)
    steps(d, 20)
    d.mobs, d.arriveT = {}, -1e9
    return d
  end
  local function box(d, r0, r1, c0, c1, id)
    for r = r0, r1 do for c = c0, c1 do d:SetCell(r, c, id) end end
  end
  local function room(d, r0, r1, c0, c1, rock)
    for r = math.max(0, r0 - 12), math.min(404, r1 + 12) do d:Cell(r, 1) end
    d.mobs, d.charges, d.booms = {}, {}, {}
    for _, p in ipairs(d.runes) do if p.r >= r0 - 3 and p.r <= r1 + 3 then p.state = "gone" end end
    box(d, r0 - 3, r1 + 3, 1, 15, rock or B.blackrock)
    box(d, r0, r1, c0, c1, 0)
    for r = r0 - 3, r1 + 3 do for c = 1, 15 do d.carts[idx(r, c)], d.cages[idx(r, c)], d.ladder[idx(r, c)] = nil, nil, nil end end
    for i in pairs(d.liq) do d.liq[i] = nil end
    for i in pairs(d.gas) do d.gas[i] = nil end
    d.liqN, d.pockets = 0, {}
  end
  local function spawn(d, key, r, c)
    local f = d.SpawnMob
    d.SpawnMob = nil
    local m = d:SpawnMob(key, r, c)
    d.SpawnMob = f
    return m
  end
  local function evs(d, n)
    local out = {}
    for _ = 1, n do
      d:Step(0.05)
      for _, e in ipairs(d:PopEvents()) do e.at = d.t; out[#out + 1] = e end
      if d.done then break end
    end
    return out
  end
  local function find(list, kind)
    local r = {}
    for _, e in ipairs(list) do if e.kind == kind then r[#r + 1] = e end end
    return r
  end
'''


def _run(lua, body, what):
    r = lua.execute(PRELUDE + body + "\n  return table.concat(fails, '; ')")
    if r:
        raise AssertionError("deepdelve deep %s: %s" % (what, r))


def _biomes(seed, load_addon):
    lua = load_addon()
    _run(lua, r'''
  local base = BASESEED
  for b = 7, 9 do ck(DD.BiomeOpen(b) and DD.BiomeCoins(b) == DD.BIOME_COINS[b], "biome " .. b .. " is open, with its coins") end
  ck(DD.BiomeOpen(10) and DD.LAST_OPEN == 10 and DD.LIFT_OPEN == 9, "Ragnaros's chamber is open (M8), with no lift stop")
  ck(DD.LiftCost(8) == 250 * 5 ^ 7 and math.floor(DD.LiftCost(9) / 1e5) == 976, "lift prices: " .. DD.LiftCost(9))
  -- ores, hazards and gems of each deep biome, over a few mines
  local want = {
    [7] = { "o_darkiron", "o_thorium", "hot_blackrock", "gas_blackrock", "loose_blackrock" },
    [8] = { "o_obsidian", "o_darkiron", "hot_magma", "loose_magma" },
    [9] = { "o_elementium", "o_sulfuron", "o_obsidian", "hot_corerock", "loose_corerock" },
  }
  local seen, darkiron, cells = {}, 0, 0
  for s = 1, 12 do
    local d = DD.NewDive(base + s, {})
    for b = 7, 9 do
      local bio = DD.BIOMES[b]
      for r = bio.top + 2, bio.bottom - 2 do
        for c = 1, 15 do
          local def = BLOCKS[d:Cell(r, c)]
          seen[b .. def.key] = true
          if b == 7 then cells = cells + 1; if def.key == "o_darkiron" then darkiron = darkiron + 1 end end
        end
      end
    end
  end
  for b, list in pairs(want) do for _, k in ipairs(list) do ck(seen[b .. k], k .. " in biome " .. b) end end
  local share = darkiron / cells
  ck(share > 0.08 * 0.6 and share < 0.08 * 1.4, "Dark Iron density in Blackrock Depths: " .. share)
  -- the Fire Ward, the drills and the track are on sale, behind their records
  local st = T:DeepdelveState()
  st.glim = 1e9
  ck(not T:DeepdelveBuy("ward"), "the Fire Ward needs the Blackrock Depths record")
  st.runRec = 250
  ck(T:DeepdelveBuy("ward") and st.up.ward == 1, "the Fire Ward is on sale")
  ck(T:DeepdelveBuy("drill") and T:DeepdelveBuy("track"), "the drills and the track are on sale")
  -- the heat: the Magma Halls with no Fire Ward, not with level 1; the Molten Core needs level 3
  local d = dive(base, { ward = 0 })
  room(d, 320, 320, 2, 12, B.magma)
  d:Teleport(320, 6)
  local hot, left = d:HeatInfo()
  ck(hot == true and near(left, N.HEAT, 0.1), "heat in the Magma Halls")
  steps(d, math.floor(N.HEAT / 0.05) + 2)
  ck(d.paws == d.pawsMax - 1, "the heat costs a paw every 25 s")
  local w1 = dive(base, { ward = 1 })
  room(w1, 320, 320, 2, 12, B.magma)
  w1:Teleport(320, 6)
  ck(w1:HeatInfo() == false, "Fire Ward 1 keeps the Magma Halls' heat off")
  room(w1, 370, 370, 2, 12, B.corerock)
  w1:Teleport(370, 6)
  ck(w1:HeatInfo() == true, "but not the Molten Core's")
  ck(dive(base, {}):HeatInfo() == nil, "no heat near the surface")
  -- the keg: 3 dives in 10 (within reason over 200 mines), in Blackrock Depths
  local kegs = 0
  for s = 1, 200 do local k = DD.NewDive(base + 1000 + s, {}).keg; if k then kegs = kegs + 1; ck(DD.BiomeIndex(k.r) == 7, "the keg is in Blackrock Depths") end end
  ck(kegs >= 40 and kegs <= 80, "kegs in 200 mines: " .. kegs)
  local kd = dive(base, { power = 1e6 })
  room(kd, 260, 260, 2, 8)
  kd:Teleport(260, 5)
  kd:SetCell(260, 6, B.keg)
  local sw = kd:Swing()
  kd:Click(6, 260, false)
  local e = find(evs(kd, 20), "ale")[1]
  ck(e and near(kd.aleT, N.KEG_SECS - (kd.t - e.at), 0.11), "the keg taps with one swing")
  ck(near(kd:Swing(), sw / N.KEG_SWING), "30% faster swings")
  steps(kd, 420)
  ck(near(kd:Swing(), sw), "for 20 s")
  -- new arrivals never bring a Molten Giant
  local ad = dive(base, {})
  local list = DD.ArrivalWeights(ad, DD.BIOMES[9])
  local keys = {}
  for _, e in ipairs(list) do keys[e[1]] = true end
  ck(keys.surger and keys.firesworn and not keys.giant, "arrivals in the Molten Core")
'''.replace("BASESEED", str(seed % 100000 + 7)), "biomes")


def _dwarves(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local base = BASESEED
  -- an Anvilrage Guardsman: one 0.8 s wind up, two hammers 0.4 s apart
  local d = dive(base, { paws = 6 })
  room(d, 260, 260, 2, 12)
  d:Teleport(260, 3)
  local m = spawn(d, "anvilrage", 260, 7)
  d:PopEvents()
  local l = evs(d, 40)
  local w, th = find(l, "windup"), find(l, "throw")
  ck(#w == 1 and #th == 2, "one wind up, two throws: " .. #w .. " " .. #th)
  if #w == 1 and #th == 2 then
    ck(near(th[1].at - w[1].at, 0.8, 0.11) and near(th[2].at - th[1].at, 0.4, 0.11), "0.8 s, then 0.4 s")
  end
  -- its Shadowforge Key: only when the cat hasn't found it
  local old = DD.MOBS.anvilrage.relic[2]
  DD.MOBS.anvilrage.relic[2] = 1
  local kd = dive(base + 1, {})
  room(kd, 260, 260, 2, 12)
  local km = spawn(kd, "anvilrage", 260, 7)
  kd:KnockOut(km, "bonk")
  ck(kd.relicsFound[1] == "key" and kd.box.events > 0, "the Shadowforge Key")
  local kd2 = dive(base + 2, { relics = { key = true } })
  room(kd2, 260, 260, 2, 12)
  kd2:KnockOut(spawn(kd2, "anvilrage", 260, 7), "bonk")
  ck(#kd2.relicsFound == 0, "not twice")
  DD.MOBS.anvilrage.relic[2] = old
  -- a Demolitionist at a wall with the cat close: a 3 s charge that breaks the rock within 2 cells
  local dd = dive(base + 3, { paws = 6 })
  room(dd, 260, 260, 3, 9)
  dd:Teleport(260, 4)
  local dm = spawn(dd, "demolitionist", 260, 9)
  dm.face = 1
  local pl = find(evs(dd, 10), "plant")[1]
  ck(pl and pl.r == 260 and pl.c == 9 and #dd.charges == 1, "it plants a charge at the wall")
  ck(dd:Describe(260, 9):find("charge", 1, true) ~= nil or dd:LightAt(260, 9) ~= "lit", "the strip names the charge")
  local before = dd:Cell(260, 11)
  local bl = find(evs(dd, 70), "blast")[1]
  ck(bl and pl and near(bl.at - pl.at, 3, 0.11) and bl.radius == 2, "3 s later, radius 2")
  ck(before ~= 0 and dd:Open(260, 11) and dd:Open(260, 10), "the wall is gone")
  -- bonked, it drops Dense Blasting Powder
  local bd = dive(base + 4, { bombs = 0 })
  room(bd, 260, 260, 2, 12)
  local b0 = bd.bombs
  bd:KnockOut(spawn(bd, "demolitionist", 260, 7), "bonk")
  ck(bd.bombs == b0 + 1, "+1 bomb")
'''.replace("BASESEED", str(seed % 100000 + 11)), "dwarves")


def _fire(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local base = BASESEED
  -- Fireguards climb out of new lava in Blackrock Depths
  local got = 0
  for s = 1, 12 do
    local d = dive(base + s, {})
    d.SpawnMob = nil
    room(d, 260, 262, 2, 12)
    d:Teleport(262, 2)
    d:Spill("lava", 262, 10, 6)
    for _, m in ipairs(d.mobs) do if m.key == "fireguard" then got = got + 1 end end
  end
  ck(got >= 3 and got <= 11, "Fireguards from lava: " .. got)
  -- its rare find is always Blood of the Mountain
  local old = DD.MOBS.fireguard.rare
  DD.MOBS.fireguard.rare = 1
  local fd = dive(base, { geoRare = true })
  fd.lo.geoRare = true
  room(fd, 260, 260, 2, 12)
  fd:KnockOut(spawn(fd, "fireguard", 260, 7), "bonk")
  ck(fd.finds[1] == "bloodmountain", "Blood of the Mountain: " .. tostring(fd.finds[1]))
  DD.MOBS.fireguard.rare = old
  -- a Lava Elemental's trail burns for 3 s and costs a paw
  local d = dive(base + 20, { paws = 6 })
  room(d, 320, 320, 2, 12, B.magma)
  d:Teleport(320, 2)
  local m = spawn(d, "lavaelem", 320, 12)
  steps(d, 8)
  ck(d:TrailAt(320, 12) or d:TrailAt(320, 11), "a fire trail behind it")
  local tr
  for c = 2, 12 do if d:TrailAt(320, c) then tr = c end end
  if tr then
    d.mobs = {}
    d.invuln = 0
    d:Teleport(320, tr)
    local p = d.paws
    steps(d, 1)
    ck(d.paws == p - 1, "the trail costs a paw")
    steps(d, 70)
    ck(not d:TrailAt(320, tr), "it goes out after 3 s")
  end
  -- a Lava Surger: a 1 s glow, then a charge along its row that stops at rock
  local sd = dive(base + 21, { paws = 6 })
  room(sd, 370, 370, 2, 12, B.corerock)
  sd:Teleport(370, 2)
  local sm = spawn(sd, "surger", 370, 9)
  sm.face = -1
  local l = evs(sd, 60)
  local g, s = find(l, "surgeGlow")[1], find(l, "surge")[1]
  ck(g and s and near(s.at - g.at, 1, 0.11), "glow 1 s, then charge")
  ck(#find(l, "hurt") >= 1, "the charge hurts the cat in its row")
  local sd2 = dive(base + 22, {})
  room(sd2, 370, 371, 2, 12, B.corerock)
  box(sd2, 371, 371, 2, 12, B.corerock)
  sd2:Teleport(370, 12)
  local sm2 = spawn(sd2, "surger", 370, 3)
  sd2:SetCell(370, 7, B.corerock)
  sd2:Teleport(370, 6)
  evs(sd2, 80)
  ck(sm2.c < 7, "a charge stops at the first rock: " .. sm2.c)
  -- a Firesworn blows up half a second after it goes down: the cat beside it is hurt, 2 cells off is not
  local xd = dive(base + 23, { paws = 6 })
  room(xd, 370, 370, 2, 12, B.corerock)
  xd:Teleport(370, 5)
  xd:KnockOut(spawn(xd, "firesworn", 370, 6), "bonk")
  local l2 = evs(xd, 12)
  local sw, bl = find(l2, "swell")[1], find(l2, "blast")[1]
  ck(sw and bl and bl.radius == 1 and #find(l2, "hurt") == 1, "the cat beside it is hurt")
  local xd2 = dive(base + 24, { paws = 6 })
  room(xd2, 370, 370, 2, 12, B.corerock)
  xd2:Teleport(370, 4)
  xd2:KnockOut(spawn(xd2, "firesworn", 370, 6), "bonk")
  local l3 = evs(xd2, 12)
  ck(#find(l3, "blast") == 1 and #find(l3, "hurt") == 0, "2 cells off is safe")
  local xd3 = dive(base + 25, {})
  room(xd3, 370, 370, 2, 12, B.corerock)
  xd3:KnockOut(spawn(xd3, "firesworn", 370, 6), "water")
  ck(#find(evs(xd3, 12), "blast") == 0, "doused by water, it just goes out")
'''.replace("BASESEED", str(seed % 100000 + 21)), "fire")


def _trophy(seed, load_addon):
    # design 3.2: a Sulfuron vein gives Elementium x 2 plus a 2% Sulfuron Ingot trophy, dug or blasted
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local base = BASESEED
  local V = B.o_sulfuron
  ck(BLOCKS[V].trophy and BLOCKS[V].trophy[1] == "ingot" and BLOCKS[V].trophy[2] == 0.02, "the vein carries a 2% ingot trophy")
  ck(not BLOCKS[B.o_elementium].trophy, "plain Elementium has none")
  -- about 2 veins in 100, from the dive's own trophy stream (the mine's rolls stay where they were)
  local hits, n = 0, 0
  for k = 1, 3 do
    local dk = dive(base + k, {})
    local s0 = dk.rng.s
    for _ = 1, 2000 do n = n + 1; if DD.TrophyRoll(dk) < 0.02 then hits = hits + 1 end end
    ck(dk.rng.s == s0, "the trophy rolls leave the mine's rng alone")
  end
  ck(hits / n > 0.01 and hits / n < 0.03, "about 2% of veins: " .. hits .. " of " .. n)
  local function stream(d, v) d.trophyRng = { Next = function() return v end } end
  local function ready(seed, lo)
    local dd = dive(seed, lo)
    room(dd, 370, 372, 2, 12, B.corerock)
    dd:Teleport(372, 12)
    return dd
  end
  local d = ready(base, {})
  stream(d, 0.5)
  d:SetCell(372, 4, V)
  d:Break(372, 4, V)
  ck(#d.relicsFound == 0, "an unlucky vein: just its ore")
  stream(d, 0.01)
  d:SetCell(372, 5, V)
  d:Break(372, 5, V)
  ck(d.relicsFound[1] == "ingot", "a lucky vein dug: the Sulfuron Ingot")
  d:SetCell(372, 6, V)
  d:Break(372, 6, V)
  ck(#d.relicsFound == 1, "only once a dive")
  local de = ready(base, {})
  stream(de, 0.01)
  de:SetCell(372, 5, B.o_elementium)
  de:Break(372, 5, B.o_elementium)
  ck(#de.relicsFound == 0, "plain Elementium rolls nothing")
  -- a blast over a lucky vein finds it too
  local db = ready(base, {})
  stream(db, 0.01)
  db:SetCell(371, 5, V)
  db:Blast(371, 5, 1, "powder")
  ck(db.relicsFound[1] == "ingot" and db:Cell(371, 5) == 0, "a lucky vein blasted: the Sulfuron Ingot")
  -- a cat that has it already finds no second one
  local dh = ready(base, { relics = { ingot = true } })
  stream(dh, 0.01)
  dh:SetCell(372, 5, V)
  dh:Break(372, 5, V)
  ck(#dh.relicsFound == 0, "a cat with the ingot finds no second one")
  -- an old stream without its methods (a junk table) starts again from the seed
  local dj = ready(base, {})
  dj.trophyRng = { s = 5 }
  local x = DD.TrophyRoll(dj)
  ck(type(x) == "number" and x >= 0 and x < 1 and dj.trophyRng.Next, "a junk stream is made again")
'''.replace("BASESEED", str(seed % 100000 + 31)), "trophy")


def _giant(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local base = BASESEED
  local d = dive(base, { paws = 6, brawl = 1 })
  room(d, 370, 372, 2, 12, B.corerock)
  box(d, 373, 373, 2, 12, B.corerock)
  d:Teleport(372, 4)
  local m = spawn(d, "giant", 372, 6)
  -- a sleeping 2 x 2 rock: its cell, the one to its right and the two above all count, the rest don't
  for _, rc in ipairs({ { 372, 6 }, { 372, 7 }, { 371, 6 }, { 371, 7 } }) do
    ck(d:MobsAt(rc[1], rc[2])[1] == m and d:MobIn(rc[1], rc[2]), "the giant fills " .. rc[1] .. "," .. rc[2])
  end
  for _, rc in ipairs({ { 372, 5 }, { 372, 8 }, { 370, 6 }, { 373, 6 } }) do
    ck(d:MobsAt(rc[1], rc[2])[1] == nil, "the giant is not in " .. rc[1] .. "," .. rc[2])
  end
  ck(DD.ReachMob(d, m) == 372, "the cat reaches its nearest cell")
  -- the mine only makes a giant where all four cells are open with ground under both
  ck(DD.MOBS.giant.span == 2, "span 2")
  -- loose rock over open cells within 3 columns (and one too far off)
  d:SetCell(369, 8, B.loose_corerock)
  d:SetCell(369, 11, B.loose_corerock)
  steps(d, 10)
  ck(m.state ~= "wake" and d:Cell(369, 8) == B.loose_corerock, "asleep, the loose rock stays up")
  d:Click(6, 372, false)
  local l = evs(d, 50)
  local wk, st = find(l, "giantWake")[1], find(l, "stomp")[1]
  ck(wk and st and near(st.at - wk.at, 1, 0.11), "a bonk wakes it, it stomps a second later")
  ck(d:Cell(369, 8) ~= B.loose_corerock and d:Cell(369, 11) == B.loose_corerock, "the stomp drops the loose rock within 3 columns")
  -- it shrugs off lava and water, and a falling block or a blast takes 5
  local hp = m.hp
  d:KnockOut(m, "lava"); d:KnockOut(m, "water")
  ck(m.alive and m.hp == hp, "lava and water do nothing")
  d:KnockOut(m, "rock")
  ck(m.alive and near(m.hp, hp - N.TOUGH_HIT), "falling rock takes 5")
  -- one blast covering all four of its cells hits it once, not once per cell (a fresh mine each time)
  for k, bl in ipairs({ { 372, 6, 1 }, { 371, 7, 2 } }) do
    local db = dive(base + 40 + k, { paws = 6, brawl = 1 })
    room(db, 370, 372, 2, 12, B.corerock)
    box(db, 373, 373, 2, 12, B.corerock)
    db:Teleport(372, 11)
    local gb = spawn(db, "giant", 372, 6)
    local hb = gb.hp
    db:Blast(bl[1], bl[2], bl[3], "powder")
    ck(gb.alive and near(gb.hp, hb - N.TOUGH_HIT), "a radius " .. bl[3] .. " blast over the whole giant takes 5: " .. gb.hp .. " of " .. hb)
  end
  -- toppled: 2 to 4 Elementium on the floor
  m.hp = 0.5
  d:Click(6, 372, false)
  local l2 = evs(d, 40)
  local rb = find(l2, "rubble")[1]
  ck(not m.alive and rb and rb.n >= 2 and rb.n <= 4, "toppled, rubble with Elementium")
  -- a click on its top right cell bonks it too
  local d2 = dive(base + 1, { paws = 6, brawl = 1 })
  room(d2, 370, 372, 2, 12, B.corerock)
  box(d2, 373, 373, 2, 12, B.corerock)
  d2:Teleport(372, 9)
  local g2 = spawn(d2, "giant", 372, 6)
  local h2 = g2.hp
  d2:Click(7, 371, false)
  evs(d2, 30)
  ck(g2.hp < h2, "a bonk on its top right cell lands")
  local lt = d.loot[idx(372, 6)] or {}
  ck(#lt == (rb and rb.n or -1) and lt[1] == B.o_elementium, "the Elementium on the floor")
'''.replace("BASESEED", str(seed % 100000 + 31)), "giant")


def _runes(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local base = BASESEED
  -- 2 runes a dive, in the Molten Core, one in each half, laid in the rock
  for s = 1, 10 do
    local d = DD.NewDive(base + s, {})
    ck(#d.runes == 2, "2 runes")
    for _, p in ipairs(d.runes) do
      d:Cell(p.r, 1)
      ck(DD.BiomeIndex(p.r) == 9 and p.placed and d:Cell(p.r, p.c) == B.rune, "a rune in the Molten Core at " .. p.r)
    end
    ck(d.runes[1].r < 370 and d.runes[2].r >= 370, "one in each half")
  end
  -- found by the light, it erupts as lava 20 s later
  local function runeRoom(sd)
    local d = dive(sd, { paws = 6 })
    room(d, 370, 370, 2, 12, B.corerock)
    d:Teleport(370, 6)
    d:SetCell(369, 7, B.rune)
    local p = { r = 369, c = 7, id = B.rune, placed = true }
    d.runes[#d.runes + 1] = p
    return d, p
  end
  local d, p = runeRoom(base)
  local l = evs(d, 2)
  local f = find(l, "runeFound")[1]
  ck(f and p.found, "the light finds the rune")
  ck(d:Describe(369, 7):find("douse", 1, true), "the strip says how to douse it: " .. d:Describe(369, 7))
  local l2 = evs(d, math.floor(N.RUNE_SECS / 0.05) + 2)
  local er = find(l2, "runeErupt")[1]
  ck(er and p.state == "erupted" and near(er.at - p.found, N.RUNE_SECS, 0.11), "erupts 20 s later")
  ck(#find(l2, "release") >= 1, "as a lava pocket")
  -- water next to it douses it: 150 x the Molten Core's value into the Lockbox
  local d2, p2 = runeRoom(base + 1)
  evs(d2, 2)
  d2:Spill("water", 370, 7, 3)
  local l3 = evs(d2, 4)
  local dz = find(l3, "runeDoused")[1]
  ck(dz and dz.how == "water" and dz.glim == 150 * 760 and d2.box.events >= 150 * 760, "doused by water")
  ck(d2:Cell(369, 7) == B.corerock and p2.state == "doused", "the rune goes dark")
  -- the Aqual Quintessence: one charge, within 3 cells, only on a found rune
  local d3, p3 = runeRoom(base + 2)
  d3.aqual = 1
  ck(d3:Arm("aqual") == "aqual", "armed")
  ck(not d3:Click(9, 370, false) and d3.aqual == 1 and d3.tool == nil, "not on plain ground")
  evs(d3, 2)
  ck(d3:Arm("aqual") == "aqual" and d3:Click(7, 369, false) and p3.state == "doused" and d3.aqual == 0, "doused with the Aqual Quintessence")
  ck(d3:Arm("aqual") == nil, "one charge")
  local d4, p4 = runeRoom(base + 3)
  d4.aqual = 1
  d4:Teleport(370, 12)
  p4.found = d4.t
  ck(not d4:UseKit("aqual", 369, 7) and d4.aqual == 1, "too far off")
  -- dug before it is doused, the lava comes out
  local d5, p5 = runeRoom(base + 4)
  d5.lo.power = 1e6
  d5:Teleport(370, 7)
  d5:Click(7, 369, false)
  local l5 = evs(d5, 10)
  ck(#find(l5, "release") == 1 and p5.state == "erupted", "dug, it erupts")
  -- Duke Hydraxis's messenger: the first time this cat reaches the Molten Core
  local h = dive(base + 5, {})
  ck(h.aqual == 0, "no charge before the Molten Core")
  room(h, 350, 350, 2, 12, B.corerock)
  h:Teleport(350, 5)
  local lh = evs(h, 2)
  ck(#find(lh, "hydraxis") == 1 and h.aqual == 1 and h:Result().aqualGift, "the messenger brings one")
  local h2 = dive(base + 6, { aqual = true })
  ck(h2.aqual == 1, "a cat that has reached the Molten Core carries one every dive")
  room(h2, 350, 350, 2, 12, B.corerock)
  h2:Teleport(350, 5)
  ck(#find(evs(h2, 2), "hydraxis") == 0 and h2.aqual == 1, "and meets no messenger")
'''.replace("BASESEED", str(seed % 100000 + 41)), "runes")


def _bank(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  CALM = false
  local st = T:DeepdelveState()
  T.db.titles = {}
  -- a dive to the Molten Core: the title, the Aqual Quintessence for later dives, runes counted
  local d = T:DeepdelveStart({ seed = 77 })
  steps(d, 25)
  d:Teleport(DD.BIOMES[9].top + 2, 5)
  d.runesDoused, d.runeGlim = 1, 1000
  d:HeadUp()
  ck(T.db.titles[DD.DEEP_TITLE], "the title for the Molten Core")
  ck(st.aqual == true and st.stats.runes == 1, "the Aqual Quintessence stays, runes counted")
  ck(T:DeepdelveLoadout(1, {}).aqual == true, "into every later dive's loadout")
  -- save repair
  st.aqual = "yes"; st.stats.runes = -3; st.stats.drill = "x"
  st = T:DeepdelveState()
  ck(st.aqual == nil and st.stats.runes == 0 and st.stats.drill == 0, "junk repaired")
  -- test boosts: each runs, with and without a dive
  T.db.ui.testMode = true
  local rp = T.Print
  T.Print = function() end
  T.ddDive = nil
  for _, bt in ipairs(DD.DEEP_BOOSTS) do T:TestBoost(bt[1]) end
  T:DeepdelveStart({ seed = 78 })
  steps(T.ddDive, 25)
  for _, bt in ipairs(DD.DEEP_BOOSTS) do ck(T:TestBoost(bt[1]), "boost " .. bt[1]) end
  for _ = 1, 7 do T:TestBoost("dd_deepmob") end
  local keys = {}
  for _, m in ipairs(T.ddDive.mobs) do keys[m.key] = true end
  for _, k in ipairs(DD.DEEP_MOBS) do ck(keys[k], "boost creature " .. k) end
  for _ = 1, 100 do T.ddDive:Step(0.05) end
  T.Print = rp
'''.replace("BASESEED", str(seed % 100000 + 51)), "bank")


def _text():
    # plain player-facing text in the new files: no exclamation marks, no em dashes
    for fn in ("DeepdelveDeep.lua", "DeepdelveDrills.lua", "DeepdelveStrata.lua"):
        src = open(os.path.join(ROOT, fn), encoding="utf-8").read()
        assert "—" not in src, fn + ": an em dash"
        for s in re.findall(r'"((?:[^"\\]|\\.)*)"', src):
            assert "!" not in s or s.startswith("~=") or "!=" in s, fn + ": an exclamation mark in " + s

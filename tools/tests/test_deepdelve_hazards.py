# Deepdelve hazards and creatures (1.8.0 flagship mini-game), milestone M3 (design sections 2.4 to 2.6,
# test plan 8.4 sections 4, 5 and the liquid half of 7).
# 4 Hazards: a loose block creaks 0.9 s after it loses support, then falls, and hurts the cat only when
#   it is under it (the cat is nudged aside, or the rock bursts when there is no room); loose blocks
#   chain; the mine never starts with a loose block over an open cell. Lava flows down, then sideways,
#   and cools into magma crust after 20 s; lava next to water makes obsidian. Gas: the cat's candle
#   lights a 2.0 s fuse, the blast breaks every block within 2 cells but bedrock, ore inside drops as
#   loot, gems go into the Lockbox, pockets inside open; the cat is hurt only if still inside; gas
#   fades after 12 s. Water drains after 8 s and makes swings 1.5 x slower. Heat in the Magma Halls
#   and the Molten Core (and not with the Fire Ward, or in a cool cell). Lava contact costs a paw and
#   hops the cat out; the Fire Ward saves 15% a level, 75% at most. A knockout by a hazard banks half.
# 5 Creatures: a kobold steals the top ore and gives it back when bonked (and drops a candle half the
#   time); bats are drawn to light and bite; a Geomancer that sees the cat glows 1 s, then turns a
#   cell beside the cat (on solid ground) into gravel, never over its head or from behind rock; the Dark Iron dwarves wind up 0.8 s before the throw, the hammer flies at 6 cells/s and
#   stops at rock, they never step off their ledge and need a clear line; a Lava Spawn fizzles 15 s
#   out of lava and dies to water, and a knocked-out one leaves a rare find of its depth's tier 3% of
#   the time while the day has finds left; falling rock and blasts knock creatures out; Brawler's Paws; the
#   creatures of each biome; the arrival cap.
# Edges: a move never ends inside a block (rock landing or gravel in the cell the cat steps into: the
#   rock hits and nudges the cat, gravel picks another cell), a bonking cat still falls, creatures are
#   bonked only across open cells, lava cools under creatures (a Lava Spawn fizzles with it), lava that
#   catches a cat at the bottom of a shaft crusts over after one paw, the Lava Spawn backs off after a
#   burn, the Dark Iron dwarves drop 2 of their own biome's ore every time (design 2.6), a lava hop
#   never goes through rock (only to cells reached through open ground), and the "creature next to
#   your cat" boost always leaves it within reach on a floor.
# 7 Liquids beyond 24 rows of the cat don't move; a dive never holds more than 160 liquid cells.
# Also: biomes 5 and 6 (Uldaman and the Cauldron) have their ores, gems and hazards; the status strip
# describes hazards and creatures; test boosts; plain player-facing text. On screen (UI_DeepdelveWorld.lua):
# creatures, the "!" of a wind-up, hammers, falling rock, liquids and hazard tells draw from pools made
# once (nothing new on the grid or its effects frame), creatures face the way they walk, liquids
# animate, hazard blocks look like plain rock out of the light, and every new event has a handler.
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")


def check(seed, load_addon):
    _cavein(seed, load_addon)
    _liquids(seed, load_addon)
    _gas(seed, load_addon)
    _heat(seed, load_addon)
    _creatures(seed, load_addon)
    _edges(seed, load_addon)
    _world(seed, load_addon)
    _scene(seed, load_addon)
    _text()
    print("deepdelve hazards section (cave-ins, water, lava and obsidian, gas and blasts, heat and the Fire Ward, "
          "kobolds, bats, Geomancers, Dark Iron dwarves, Lava Spawn, Uldaman and the Cauldron, liquid limits, "
          "boosts, the living mine on screen, plain text): all checks passed")


PRELUDE = r'''
  local T = TapCatForever
  local DD, PG, N = T.DD, T.PG, T.DD.N
  local B, BLOCKS = DD.B, DD.BLOCKS
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function near(a, b, eps) return math.abs((a or 0) - (b or 0)) <= (eps or 1e-6) end
  local function idx(r, c) return r * 16 + c end
  local function steps(d, n) for _ = 1, n do d:Step(0.05) end end
  -- creatures only where a check asks for them (CALM = false): the mine's own would get in the way
  CALM = true
  table.insert(DD.INIT_HOOKS, function(d)
    if CALM then d.SpawnMob = function() end end
  end)
  local function dive(seed, lo)
    local d = DD.NewDive(seed or 4242, lo)
    steps(d, 20)
    d.mobs, d.arriveT = {}, -1e9
    return d
  end
  local function box(d, r0, r1, c0, c1, id)
    for r = r0, r1 do for c = c0, c1 do d:SetCell(r, c, id) end end
  end
  -- a test room: solid rock around, the rows r0..r1 and columns c0..c1 open
  local function room(d, r0, r1, c0, c1, rock)
    -- the mine around is made first, and its own creatures sent away
    for r = math.max(0, r0 - 12), math.min(404, r1 + 12) do d:Cell(r, 1) end
    d.mobs = {}
    box(d, r0 - 3, r1 + 3, 1, 15, rock or B.stone)
    box(d, r0, r1, c0, c1, 0)
    -- and no mine carts, lift cages or ladders of the mine's own in it
    for r = r0 - 3, r1 + 3 do for c = 1, 15 do d.carts[idx(r, c)], d.cages[idx(r, c)], d.ladder[idx(r, c)] = nil, nil, nil end end
  end
  -- steps until an event of this kind; returns it and the seconds it took (nil past max seconds)
  local function untilEv(d, kind, maxS)
    local t = 0
    while t < (maxS or 10) do
      d:Step(0.05); t = t + 0.05
      for _, e in ipairs(d:PopEvents()) do if e.kind == kind then return e, t end end
      if d.done then return nil, t end
    end
    return nil, t
  end
  local function count(set, kind)
    local n = 0
    for _, l in pairs(set) do if not kind or l.k == kind then n = n + 1 end end
    return n
  end
'''


def _run(lua, body, what):
    r = lua.execute(PRELUDE + body + "\n  return table.concat(fails, '; ')")
    if r:
        raise AssertionError("deepdelve hazards %s: %s" % (what, r))


def _cavein(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local base = BASESEED
  -- from the side: the cat digs the block under a loose one and is not hurt
  local d = dive(base, { power = 1e6 })
  room(d, 61, 61, 2, 6)
  d:SetCell(60, 7, B.loose_stone)
  d:Teleport(61, 6)
  d:PopEvents()
  d:Click(7, 61, false)
  local creak, tc = untilEv(d, "creak", 2)
  ck(creak and creak.r == 60 and creak.c == 7, "the loose block creaks when the cell under it opens")
  local fall, tf = untilEv(d, "rockFall", 3)
  ck(fall and near(tf, N.CREAK, 0.051), "it falls 0.9 s after it lost its support: " .. tostring(tf))
  local land = untilEv(d, "rockLand", 2)
  ck(land and land.r == 61 and land.c == 7 and d:Cell(61, 7) == B.loose_stone and d:Cell(60, 7) == 0, "and lands a row lower")
  ck(d.paws == d.pawsMax, "a cat beside it is not hurt")

  -- under it: a paw, and the cat is nudged aside
  local d2 = dive(base + 1, { power = 1e6 })
  room(d2, 61, 61, 2, 8)
  d2:SetCell(59, 5, B.loose_stone)
  d2:Teleport(61, 5)
  d2:Click(5, 60, false)
  local hurt = untilEv(d2, "hurt", 3)
  ck(hurt and hurt.why == "rock", "a falling block costs a paw")
  steps(d2, 20)
  ck(d2.paws == d2.pawsMax - 1 and d2.cat.c ~= 5 and d2.cat.r == 61, "the cat was nudged aside: " .. d2.cat.r .. "," .. d2.cat.c)
  ck(d2:Cell(61, 5) == B.loose_stone, "the block lands where the cat stood")

  -- loose blocks above chain
  local d3 = dive(base + 2, { power = 1e6 })
  room(d3, 61, 61, 2, 8)
  d3:SetCell(59, 3, B.loose_stone); d3:SetCell(58, 3, B.loose_stone); d3:SetCell(57, 3, B.stone)
  d3:Teleport(61, 6)
  d3:Click(3, 60, false)   -- not next to the cat: it walks there and digs from below
  steps(d3, 120)
  ck(d3:Cell(61, 3) == B.loose_stone and d3:Cell(60, 3) == B.loose_stone and d3:Cell(59, 3) == 0 and d3:Cell(58, 3) == 0,
    "two loose blocks fall one after the other")

  -- no room to step aside: the rock bursts on the cat's helmet
  local d4 = dive(base + 3, { power = 1e6 })
  room(d4, 61, 61, 5, 5)
  d4:SetCell(59, 5, B.loose_stone)
  d4:Teleport(61, 5)
  d4:Click(5, 60, false)
  local sh = untilEv(d4, "shatter", 3)
  steps(d4, 10)
  ck(sh and d4.paws == d4.pawsMax - 1 and d4:Cell(61, 5) == 0 and d4.cat.r == 61, "in a narrow shaft the rock bursts")

  -- the cat walks out during the creak
  local d5 = dive(base + 4, { power = 1e6 })
  room(d5, 61, 61, 2, 8)
  d5:SetCell(59, 5, B.loose_stone)
  d5:Teleport(61, 5)
  d5:Click(5, 60, false)
  untilEv(d5, "creak", 2)
  d5:Click(8, 61, false)
  steps(d5, 40)
  ck(d5.paws == d5.pawsMax and d5:Cell(61, 5) == B.loose_stone, "stepping out during the creak keeps the paw")

  -- the mine never starts with a loose block over an open cell
  local bad = 0
  for s = 1, 12 do
    local g = DD.NewDive(base * 3 + s, {})
    for r = 1, 243 do
      for c = 1, 15 do
        local def = BLOCKS[g:Cell(r, c)]
        if def.loose and g:Cell(r + 1, c) == 0 then bad = bad + 1 end
      end
    end
  end
  ck(bad == 0, "settled loose rock in new mines: " .. bad)
  ck(#d.creaks == 0 and #d.falls == 0, "nothing left falling")
'''.replace("BASESEED", str(seed % 10000 + 3)), "cave-ins")


def _liquids(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local base = BASESEED
  -- lava flows down, then sideways, and cools after 20 s
  local d = dive(base, { oil = 1e4 })
  room(d, 60, 66, 2, 10)
  box(d, 66, 66, 13, 13, 0)
  d:Teleport(66, 13)
  local p = d:Spill("lava", 60, 6, 8)
  ck(p and p.n == 8 and count(d.liq, "lava") == 1, "lava pours out of its source cell by cell")
  steps(d, 120)
  local cells, low = count(d.liq, "lava"), true
  for i, l in pairs(d.liq) do if math.floor(i / 16) < 65 then low = false end end
  ck(cells == 8 and low, "8 lava cells on the floor after 6 s: " .. cells)
  local bottom = 0
  for c = 2, 10 do if d:LiquidAt(66, c) == "lava" then bottom = bottom + 1 end end
  ck(bottom >= 5, "the lava pools on the bottom row (it moves about, so most of its 9 cells): " .. bottom)
  steps(d, 12 * 20)
  ck(count(d.liq, "lava") == 8, "still lava at 18 s")
  steps(d, 3 * 20)
  local magma = 0
  for r = 60, 66 do for c = 2, 10 do if d:Cell(r, c) == B.magma then magma = magma + 1 end end end
  ck(count(d.liq, "lava") == 0 and magma == 8 and d.liqN == 0, "after 20 s the lava cools into magma crust: " .. magma)

  -- lava next to water makes obsidian
  local d2 = dive(base + 1, { oil = 1e4 })
  room(d2, 66, 66, 2, 10)
  box(d2, 66, 66, 13, 13, 0)
  d2:Teleport(66, 13)
  d2:Spill("lava", 66, 4, 1)
  d2:Spill("water", 66, 5, 1)
  local ob = untilEv(d2, "obsidian", 1)
  ck(ob and d2:Cell(66, 4) == B.o_obsidian and d2:LiquidAt(66, 5) == nil, "lava meeting water turns into obsidian")
  -- a flood over a lava pool
  local d3 = dive(base + 2, { oil = 1e4 })
  room(d3, 60, 66, 2, 10)
  box(d3, 66, 66, 13, 13, 0)
  d3:Teleport(66, 13)
  d3:Spill("lava", 66, 3, 6)
  steps(d3, 40)
  d3:Spill("water", 60, 3, 14)
  steps(d3, 80)
  local obs = 0
  for r = 60, 66 do for c = 2, 10 do if d3:Cell(r, c) == B.o_obsidian then obs = obs + 1 end end end
  ck(obs >= 2, "a flood over lava leaves obsidian ore: " .. obs)
  ck(BLOCKS[B.o_obsidian].kind == "ore", "obsidian is ore the cat can dig")

  -- water: swings 1.5 x slower in it, and it drains after 8 s
  local d4 = dive(base + 3, { oil = 1e4, swing = 0.4 })
  room(d4, 66, 66, 2, 6)
  d4:Teleport(66, 3)
  ck(near(d4:Swing(), 0.4), "a dry swing")
  d4:Spill("water", 66, 3, 5)
  ck(d4:LiquidAt(66, 3) == "water" and near(d4:Swing(), 0.6), "a swing in water takes 1.5 x longer: " .. d4:Swing())
  steps(d4, 7 * 20)
  ck(count(d4.liq, "water") > 0, "water still there at 7 s")
  steps(d4, 25)
  ck(count(d4.liq, "water") == 0 and d4.liqN == 0 and #d4.pockets == 0, "drained after 8 s")

  -- breaking a dripping block lets the water out
  local d5 = dive(base + 4, { power = 1e6, oil = 1e4 })
  room(d5, 66, 66, 2, 6)
  d5:SetCell(66, 7, B.water_stone)
  d5:Teleport(66, 6)
  d5:Click(7, 66, false)
  local rel = untilEv(d5, "release", 2)
  ck(rel and rel.k == "water" and rel.n >= N.WATER_N[1] and rel.n <= N.WATER_N[2], "a dripping block floods: " .. tostring(rel and rel.n))

  -- 7: liquids beyond 24 rows of the cat don't move; never more than 160 liquid cells
  local d6 = dive(base + 5, { oil = 1e4 })
  room(d6, 100, 104, 2, 10)
  room(d6, 60, 60, 5, 5)
  d6:Teleport(60, 5)
  d6:Spill("water", 100, 5, 12)
  steps(d6, 40)
  ck(count(d6.liq) == 1 and d6:LiquidAt(100, 5) == "water" and d6.pockets[1].age == 0, "far from the cat the water waits")
  d6:Teleport(104, 9)
  steps(d6, 20)
  ck(count(d6.liq) > 1 and d6:LiquidAt(100, 5) == nil, "near the cat it flows")
  local d7 = dive(base + 6, { oil = 1e4 })
  room(d7, 40, 47, 1, 15)
  d7:Teleport(47, 8)
  local most = 0
  for k = 1, 12 do
    d7:Spill("water", 40, k, 20)
    d7:Spill("gas", 41, k, 6)
    for _ = 1, 4 do d7:Step(0.05); most = math.max(most, d7.liqN, count(d7.liq) + count(d7.gas)) end
  end
  for _ = 1, 80 do d7:Step(0.05); most = math.max(most, d7.liqN, count(d7.liq) + count(d7.gas)) end
  ck(most <= N.LIQ_MAX and most > 100, "at most 160 liquid and gas cells: " .. most)
  ck(d7.liqN == count(d7.liq) + count(d7.gas), "the count matches the cells")
'''.replace("BASESEED", str(seed % 10000 + 11)), "liquids")


def _gas(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local base = BASESEED
  -- the candle lights the gas: a 2.0 s fuse, then a blast that breaks everything within 2 cells
  local d = dive(base, { oil = 1e4, paws = 5 })
  room(d, 72, 72, 2, 14)
  d:SetCell(70, 8, B.g_moonstone)   -- 2 rows up: inside the blast
  d:SetCell(71, 7, B.o_tin)
  d:SetCell(74, 8, B.water_stone)   -- 2 rows down: a pocket inside opens
  d:SetCell(72, 0, B.bedrock)
  d:Teleport(72, 8)
  d:PopEvents()
  d:Spill("gas", 72, 8, 3)
  local fuse = untilEv(d, "fuse", 0.2)
  ck(fuse and d.fuse, "the candle lights a fuse in the gas")
  local blast, tb = untilEv(d, "blast", 3)
  ck(blast and near(tb, N.FUSE, 0.11), "the blast comes 2.0 s later: " .. tostring(tb))
  ck(d.paws == 4, "the cat still inside loses a paw")
  local broken = 0
  for dr = -2, 2 do for dc = -2, 2 do
    if dr * dr + dc * dc <= 5 and d:Cell(72 + dr, 8 + dc) == 0 then broken = broken + 1 end
  end end
  ck(broken == 21, "every block 2 cells around breaks: " .. broken)
  ck(d:Cell(70, 7) == 0 and d:Cell(69, 8) ~= 0 and d:Cell(71, 11) ~= 0, "and nothing further")
  ck(d.loot[idx(71, 7)] and d.loot[idx(71, 7)][1] == B.o_tin, "ore inside drops as loot")
  ck(d.box.gems.g_moonstone == 1, "a gem inside goes into the Lockbox")
  ck(#d.pockets >= 1 and d.pockets[#d.pockets].k == "water", "the dripping block inside floods")
  ck(count(d.gas) == 0, "the cloud burned away")
  ck(d:Cell(72, 0) == B.bedrock, "bedrock stays")

  -- stepping out during the fuse keeps the paw
  local d2 = dive(base + 1, { oil = 1e4 })
  room(d2, 72, 72, 2, 14)
  d2:Teleport(72, 4)
  d2:Spill("gas", 72, 4, 1)
  untilEv(d2, "fuse", 0.2)
  d2:Click(12, 72, false)
  local b2 = untilEv(d2, "blast", 3)
  ck(b2 and b2.r == 72 and b2.c == 4 and d2.paws == d2.pawsMax, "out of the cloud and the blast: no paw lost")
  ck(d2:Cell(71, 3) == 0 and d2:Cell(70, 4) == 0, "the blast breaks the walls where the gas was")

  -- gas fades after 12 s; a firedamp block lets it out
  local d3 = dive(base + 2, { oil = 1e4, power = 1e6 })
  room(d3, 72, 72, 2, 14)
  room(d3, 66, 66, 6, 6)
  d3:SetCell(72, 15, B.stone)
  d3:Teleport(66, 6)
  d3:Spill("gas", 72, 10, 4)
  steps(d3, 40)
  ck(count(d3.gas) == 4, "the cloud spreads to its size: " .. count(d3.gas))
  steps(d3, 9 * 20)
  ck(count(d3.gas) > 0, "gas at 11 s")
  steps(d3, 25)
  ck(count(d3.gas) == 0 and d3.liqN == 0, "faded after 12 s")
  local d4 = dive(base + 3, { power = 1e6, oil = 1e4 })
  room(d4, 72, 72, 2, 6)
  d4:SetCell(72, 7, B.gas_granite)
  d4:Teleport(72, 6)
  d4:Click(7, 72, false)
  local rel = untilEv(d4, "release", 2)
  ck(rel and rel.k == "gas" and rel.n >= 3 and rel.n <= 6, "a firedamp block lets out 3 to 6 cells of gas")

  -- a blast on the cat's last paw knocks it out: half the pouch, the Lockbox kept
  local d5 = dive(base + 4, { oil = 1e4, paws = 1 })
  room(d5, 72, 72, 2, 14)
  d5:Teleport(72, 8)
  d5.pouch = { B.o_tin, B.o_tin, B.o_tin, B.o_tin }
  d5.box.glim = 50
  d5:Spill("gas", 72, 8, 1)
  local e = untilEv(d5, "end", 3)
  ck(e and d5.result.ko and d5.result.oreBlocks == 2, "a blast knockout banks half the pouch")
  ck(d5.result.safePart == 50, "the Lockbox is kept")

  -- the blast with no gas (bombs and Demolitionists use it later)
  local d6 = dive(base + 5, {})
  box(d6, 75, 85, 1, 15, B.granite)
  d6:Teleport(60, 8)
  d6:Blast(80, 8, 2, "test")
  local n = 0
  for r = 75, 85 do for c = 1, 15 do if d6:Cell(r, c) == 0 then n = n + 1 end end end
  ck(n == 21, "a blast of radius 2 opens 21 cells: " .. n)
'''.replace("BASESEED", str(seed % 10000 + 21)), "gas")


def _heat(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local base = BASESEED
  -- heat: a paw every 25 s in the Magma Halls without the Fire Ward
  local function heated(row, ward, cool)
    local d = dive(base + row + ward, { oil = 1e4, paws = 5, ward = ward })
    room(d, row, row, 4, 8, BLOCKS[d:Cell(row + 3, 8)].kind == "rock" and d:Cell(row + 3, 8) or B.magma)
    if cool then d:SetCell(row, 9, B.o_obsidian) end
    d:Teleport(row, 8)
    steps(d, 24.9 * 20)
    local early = d.paws
    steps(d, 2)
    return early, d.paws, d
  end
  local e1, p1, h1 = heated(320, 0)
  ck(e1 == 5 and p1 == 4, "a paw after 25 s in the Magma Halls: " .. e1 .. " " .. p1)
  ck(DD.BiomeIndex(320) == 8, "row 320 is the Magma Halls")
  local _, p2 = heated(320, 1)
  ck(p2 == 5, "Fire Ward 1 keeps the Magma Halls' heat off")
  local _, p3 = heated(360, 1)
  ck(p3 == 4, "Fire Ward 1 is not enough in the Molten Core")
  local _, p4 = heated(360, 3)
  ck(p4 == 5, "Fire Ward 3 keeps the Molten Core's heat off")
  local _, p5 = heated(320, 0, true)
  ck(p5 == 5, "a cool cell (next to obsidian) keeps the heat off")
  local _, p6 = heated(150, 0)
  ck(p6 == 5, "no heat in Uldaman")

  -- lava contact: a paw and a hop out, the Fire Ward saves 15% a level (75% at most)
  local d = dive(base + 7, { oil = 1e4, paws = 3 })
  room(d, 66, 66, 2, 10)
  d:Teleport(66, 6)
  d:Spill("lava", 66, 6, 1)
  local h = untilEv(d, "hurt", 0.2)
  local a = d.act
  ck(a and a.kind == "hop" and (a.r ~= 66 or a.c ~= 6) and d:LiquidAt(a.r, a.c) ~= "lava", "and the cat hops out")
  steps(d, 10)
  ck(h and h.why == "lava" and d.paws == 2, "lava costs a paw")
  local function saved(L)
    local w = dive(base + 8 + L, { oil = 1e4, ward = L })
    room(w, 66, 66, 2, 10)
    w:Teleport(66, 6)
    local n = 0
    for _ = 1, 400 do
      w.invuln, w.paws, w.act = 0, 99, nil
      w.cat.r, w.cat.c = 66, 6
      local before = w.paws
      w:TouchLava()
      if w.paws == before then n = n + 1 end
    end
    return n / 400
  end
  local s0, s2, s5 = saved(0), saved(2), saved(5)
  ck(s0 == 0, "no Fire Ward: every touch hurts")
  ck(s2 > 0.2 and s2 < 0.4, "Fire Ward 2 saves about 30%: " .. s2)
  ck(s5 > 0.66 and s5 < 0.84, "Fire Ward 5 saves 75%, never more: " .. s5)
'''.replace("BASESEED", str(seed % 10000 + 31)), "heat and lava")


def _creatures(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local base = BASESEED
  CALM = false
  -- a kobold steals the top ore, runs, and gives it back when bonked
  local d = dive(base, { oil = 1e4, swing = 0.05 })
  room(d, 30, 30, 2, 14, B.sandstone)
  d:Teleport(30, 10)
  d.pouch = { B.o_copper, B.o_tin }
  local m = d:SpawnMob("kobold", 30, 5)
  m.face = 1
  ck(m.name == "Kobold Tunneler" and m.hp == 2, "a Kobold Tunneler in the Copper Seams")
  local st = untilEv(d, "steal", 6)
  ck(st and st.block == B.o_tin and m.stolen == B.o_tin and #d.pouch == 1, "it steals the top ore")
  ck(st and st.shout == "You no take candle.", "and shouts about its candle")
  ck(d.paws == d.pawsMax, "a kobold costs no paw")
  ck(d:Click(m.c, m.r, true), "a click on it within 2 cells starts a bonk")
  local ko = untilEv(d, "mobKO", 2)
  d:Release()
  ck(ko and ko.mob == m and ko.why == "bonk" and ko.back == B.o_tin and #d.pouch == 2, "bonked twice: the ore comes back")
  ck(d.drops == 2 and d.kobolds == 1 and #d.mobs == 0, "2 Glimmer, and it counts as a kobold bonked")
  local candles, oil0 = 0, d.oil
  for k = 1, 200 do
    local x = d:SpawnMob("kobold", 30, 4)
    local before = d.oil
    d:KnockOut(x, "bonk")
    if d.oil > before + 7.9 then candles = candles + 1 end
  end
  ck(candles > 70 and candles < 130, "half the kobolds drop a Kobold Candle (+8 s of oil): " .. candles)
  local far = d:SpawnMob("kobold", 30, 2)
  d:PopEvents()
  ck(d:Click(2, 30, false) and not d.bonk, "a kobold 8 cells away is not bonked: the cat walks")
  d:KnockOut(far, "bonk")
  local res = d:HeadUp()
  ck(res.kobolds == 202, "the dive counts the kobolds")

  -- Brawler's Paws: damage 1.5 ^ level
  local lo = T:DeepdelveLoadout(1)
  ck(near(lo.brawl, 1), "Brawler's Paws 0: 1 damage")
  T:DeepdelveState().up.brawl = 2
  lo = T:DeepdelveLoadout(1)
  ck(near(lo.brawl, 2.25), "Brawler's Paws 2: 2.25 damage")
  local db = dive(base + 1, { oil = 1e4, swing = 0.05, brawl = 2.25 })
  room(db, 30, 30, 2, 14, B.sandstone)
  db:Teleport(30, 10)
  local tough = db:SpawnMob("geomancer", 30, 9)
  db:Click(9, 30, false)
  steps(db, 3)
  ck(#db.mobs == 1 and near(tough.hp, 0.75), "one bonk at Brawler's Paws 2 takes 2.25 of a Geomancer's 3")

  -- bats are drawn to light, chase the cat and bite
  local dl = dive(base + 2, { light = 2 })
  local dh = dive(base + 3, { light = 6 })
  local function batShare(x)
    local list, total = DD.ArrivalWeights(x, DD.BIOMES[3])
    for _, e in ipairs(list) do if e[1] == "bat" then return e[2] / total end end
    return 0
  end
  ck(batShare(dh) > batShare(dl) * 1.5, "a brighter lantern brings more bats: " .. batShare(dl) .. " " .. batShare(dh))
  local d2 = dive(base + 4, { oil = 1e4 })
  room(d2, 70, 71, 2, 14)
  d2:Teleport(71, 10)
  local bat = d2:SpawnMob("bat", 70, 7)
  ck(bat.name == "Cave Bat", "a Cave Bat in the Deadmines")
  local bite = untilEv(d2, "hurt", 5)
  ck(bite and bite.why == "bat" and bat.flee > 0, "it flies to the cat and bites")
  ck(d2.paws == d2.pawsMax - 1, "a bite costs a paw")
  local vb = d2:SpawnMob("bat", 170, 5)
  ck(vb.name == "Vampire Bat" and vb.hp == 1, "a Vampire Bat in Uldaman, one bonk shoos it")

  -- a Geomancer that sees the cat glows for 1 s every 6 s, then turns an open cell beside the cat
  -- into gravel: a wall on the floor, never a rock on the cat's head
  local d3 = dive(base + 5, { oil = 1e4, paws = 5 })
  room(d3, 119, 120, 2, 14, B.granite)
  d3:Teleport(120, 8)
  d3.cat.face = 1
  local g = d3:SpawnMob("geomancer", 120, 4)
  local cast, t1 = untilEv(d3, "cast", 8)
  ck(cast and near(t1, 6, 0.11), "it glows after 6 s near the cat: " .. tostring(t1))
  local gr, t2 = untilEv(d3, "gravel", 2)
  ck(gr and near(t2, 1, 0.11) and gr.r == 120 and gr.c == 9 and d3:Cell(120, 9) == B.gravel, "1 s later: gravel beside the cat")
  ck(d3:Open(119, 8), "nothing over the cat's head")
  local cast2 = untilEv(d3, "cast", 7)
  local gr2 = untilEv(d3, "gravel", 2)
  ck(gr2 and gr2.r == 120 and gr2.c == 7, "the next one on its other side")
  ck(untilEv(d3, "hurt", 3) == nil and d3.paws == 5, "gravel beside the cat costs no paw")
  -- gravel over an open cell never: a cell beside the cat with a hole under it stays open
  local d3b = dive(base + 13, { oil = 1e4, paws = 5 })
  room(d3b, 119, 120, 2, 14, B.granite)
  d3b:SetCell(121, 9, 0); d3b:SetCell(121, 7, 0)
  d3b:Teleport(120, 8)
  d3b:SpawnMob("geomancer", 120, 4)
  untilEv(d3b, "cast", 8)
  ck(untilEv(d3b, "gravel", 2) == nil, "no gravel over a hole")
  -- sealed in rock it never sees the cat: no glow, no gravel, even 4 cells from a cat in a shaft
  local d3c = dive(base + 14, { oil = 1e4, paws = 5 })
  room(d3c, 110, 120, 8, 8, B.granite)
  d3c:SetCell(118, 4, 0)
  d3c:Teleport(120, 8)
  d3c:SpawnMob("geomancer", 118, 4)
  local hurts = 0
  for _ = 1, 600 do
    d3c:Step(0.05)
    for _, e in ipairs(d3c:PopEvents()) do
      if e.kind == "cast" or e.kind == "gravel" then hurts = hurts + 10 end
      if e.kind == "hurt" then hurts = hurts + 1 end
    end
  end
  ck(hurts == 0, "a Geomancer behind rock does nothing to a cat in a shaft: " .. hurts)
  -- and in plain sight down a 1-wide shaft there is no room beside the cat, so nothing happens
  local d3d = dive(base + 15, { oil = 1e4, paws = 5 })
  room(d3d, 110, 120, 8, 8, B.granite)
  d3d:SetCell(118, 7, 0)   -- a niche off the shaft, 2 cells from the cat, with a clear line to it
  d3d:Teleport(120, 8)
  d3d:SpawnMob("geomancer", 118, 7)
  local quiet, casts = 0, 0
  for _ = 1, 400 do
    d3d:Step(0.05)
    for _, e in ipairs(d3d:PopEvents()) do
      if e.kind == "gravel" or e.kind == "hurt" then quiet = quiet + 1 end
      if e.kind == "cast" then casts = casts + 1 end
    end
  end
  ck(casts >= 2 and quiet == 0 and d3d.paws == 5, "it casts, but no gravel and no paw in a 1-wide shaft: " .. casts .. " " .. quiet)

  -- the Dark Iron dwarves: a 0.8 s wind-up, a hammer at 6 cells a second that stops at rock
  local d4 = dive(base + 6, { oil = 1e4, paws = 5 })
  room(d4, 170, 170, 2, 14, B.slate)
  d4:Teleport(170, 9)
  local a = d4:SpawnMob("ambusher", 170, 4)
  ck(a.name == "Shadowforge Ambusher", "a Shadowforge Ambusher in Uldaman")
  a.face = 1
  local wu = untilEv(d4, "windup", 1)
  ck(wu, "it sees the cat in its row and winds up")
  local th, tt = untilEv(d4, "throw", 2)
  ck(th and near(tt, 0.8, 0.11), "it throws 0.8 s after the wind-up: " .. tostring(tt))
  local hit, th2 = untilEv(d4, "hurt", 2)
  ck(hit and hit.why == "hammer" and d4.paws == 4, "the hammer hits the cat")
  ck(th2 and th2 > 0.55 and th2 < 1.0, "it flies 4 to 5 cells at 6 cells a second: " .. tostring(th2))
  -- rock in the way: no wind-up; a wall put up during the wind-up stops the hammer
  local d5 = dive(base + 7, { oil = 1e4, paws = 5 })
  room(d5, 170, 170, 2, 14, B.slate)
  d5:SetCell(170, 7, B.slate)
  d5:Teleport(170, 9)
  local a2 = d5:SpawnMob("taskmaster", 170, 4)
  a2.face = 1
  ck(a2.name == "Dark Iron Taskmaster", "a Dark Iron Taskmaster")
  ck(untilEv(d5, "windup", 3) == nil, "no wind-up through rock")
  d5:SetCell(170, 7, 0)
  ck(untilEv(d5, "windup", 4), "a clear line: the wind-up")
  d5:SetCell(170, 7, B.slate)
  local clang = untilEv(d5, "clang", 2)
  steps(d5, 20)
  ck(clang and clang.c == 6 and d5.paws == 5, "the hammer stops at the rock")
  -- the patrol never steps off its ledge
  local d6 = dive(base + 8, { oil = 1e4 })
  room(d6, 170, 170, 2, 10, B.slate)
  d6:SetCell(171, 7, 0); d6:SetCell(171, 2, 0)
  d6:Teleport(170, 10)
  d6:SetCell(170, 9, B.slate)
  local p = d6:SpawnMob("ambusher", 170, 4)
  local lo6, hi6 = 4, 4
  for _ = 1, 200 do d6:Step(0.05); lo6 = math.min(lo6, p.c); hi6 = math.max(hi6, p.c) end
  ck(lo6 == 3 and hi6 == 6, "it walks its ledge from 3 to 6 and turns: " .. lo6 .. "-" .. hi6)

  -- the Lava Spawn fizzles 15 s out of lava and dies to water
  local d7 = dive(base + 9, { oil = 1e4, paws = 9 })
  room(d7, 220, 220, 2, 14, B.basalt)
  room(d7, 200, 200, 8, 8, B.basalt)
  d7:Teleport(200, 8)
  local ls = d7:SpawnMob("lavaspawn", 220, 4)
  local fz, tf = untilEv(d7, "mobKO", 20)
  ck(fz and fz.why == "fizzle" and near(tf, 15, 0.11), "it fizzles 15 s after leaving lava: " .. tostring(tf))
  ck(fz and fz.glim == 0, "a fizzled Lava Spawn drops nothing")
  local ls2 = d7:SpawnMob("lavaspawn", 220, 4)
  d7:Spill("water", 220, 4, 1)
  local wet = untilEv(d7, "mobKO", 1)
  ck(wet and wet.why == "water" and wet.glim == 30, "water knocks it out, and it drops 30 Glimmer")
  -- a knocked-out Lava Spawn leaves a rare find 3% of the time (design 2.6), its tier for the Cauldron's
  -- depth (Black Diamond or Star Ruby, never Blood of the Mountain above Blackrock Depths), only while
  -- the day has finds left, and never from one that fizzled
  do
    local function lavaFinds(lo, why, n)
      local dr = dive(base + 30, lo)
      room(dr, 220, 220, 2, 14, B.basalt)
      room(dr, 200, 200, 8, 8, B.basalt)
      dr:Teleport(200, 8)
      local evs, tiers = 0, {}
      for _ = 1, n do
        local m = dr:SpawnMob("lavaspawn", 220, 4)
        dr:KnockOut(m, why)
        for _, e in ipairs(dr:PopEvents()) do
          if e.kind == "rare" then evs = evs + 1; tiers[e.find] = (tiers[e.find] or 0) + 1 end
        end
      end
      return #(dr.finds or {}), evs, tiers
    end
    local nf, ne, tiers = lavaFinds({ oil = 1e4, paws = 9, geoRare = true }, "bonk", 3000)
    ck(nf >= 55 and nf <= 130 and ne == nf, "about 3% of knocked-out Lava Spawn leave a rare find: " .. nf .. " of 3000")
    ck((tiers.blackdiamond or 0) > (tiers.starruby or 0) and (tiers.starruby or 0) > 0 and not tiers.bloodmountain,
      "Black Diamond or Star Ruby in the Cauldron: " .. tostring(tiers.blackdiamond) .. " " .. tostring(tiers.starruby))
    ck(lavaFinds({ oil = 1e4, paws = 9 }, "bonk", 600) == 0, "no find once the day's rare finds are in")
    ck(lavaFinds({ oil = 1e4, paws = 9, geoRare = true }, "fizzle", 600) == 0, "a fizzled Lava Spawn leaves no find")
    ck(DD.RollFind(PG.NewRNG(7), 2) == nil and DD.RollFind(PG.NewRNG(7), 3) == "blackdiamond",
      "rare finds start in the Flooded Deadmines")
    local bm = 0
    local rb = PG.NewRNG(base + 31)
    for _ = 1, 400 do if DD.RollFind(rb, 7) == "bloodmountain" then bm = bm + 1 end end
    ck(bm > 15 and bm < 70, "Blood of the Mountain from Blackrock Depths down, 1 in 10: " .. bm)
  end
  -- it climbs out of new lava in the Cauldron, chases the cat and burns
  local d8 = dive(base + 10, { oil = 1e4, paws = 9 })
  room(d8, 220, 220, 2, 14, B.basalt)
  d8:Teleport(220, 12)
  local got
  for k = 1, 20 do
    d8:Spill("lava", 220, 3, 1)
    if #d8.mobs > 0 then got = d8.mobs[1]; break end
  end
  ck(got and got.key == "lavaspawn" and got.name == "Lava Spawn", "a Lava Spawn climbs out of new lava")
  d8.liq, d8.pockets, d8.liqN = {}, {}, 0   -- the lava itself would reach the cat first now and then
  local burn, tb = untilEv(d8, "hurt", 8)
  ck(burn and burn.why == "fire", "it chases the cat and burns: " .. tostring(burn and burn.why) .. " after " .. tb .. " s, "
    .. (got and (got.r .. "," .. got.c .. " " .. tostring(got.alive)) or "none") .. ", cat " .. d8.cat.r .. "," .. d8.cat.c)

  -- falling rock and blasts knock creatures out (with their loot)
  local d9 = dive(base + 11, { oil = 1e4, power = 1e6 })
  room(d9, 30, 30, 2, 14, B.sandstone)
  d9:SetCell(28, 6, B.gravel); d9:SetCell(29, 6, B.sandstone)
  d9:Teleport(30, 10)
  local k1 = d9:SpawnMob("kobold", 30, 6)
  k1.flee, k1.face = 0, 1
  local function hold() k1.md, k1.r, k1.c = 0, 30, 6 end
  d9:SetCell(29, 6, 0); d9:Opened(29, 6, B.sandstone)
  local rk
  for _ = 1, 40 do hold(); d9:Step(0.05); for _, e in ipairs(d9:PopEvents()) do if e.kind == "mobKO" then rk = e end end if rk then break end end
  ck(rk and rk.why == "rock" and rk.glim == 2, "a falling block knocks a kobold out")
  local k2 = d9:SpawnMob("kobold", 30, 4)
  d9:Blast(30, 4, 2, "test")
  local bl = untilEv(d9, "mobKO", 0.1)
  ck(#d9.mobs == 0, "a blast knocks creatures out")

  -- the mine's own creatures: the right ones in each biome, on a floor
  local seen, wrong, floating = {}, 0, 0
  local allowed = {}
  for bi, b in ipairs(DD.BIOMES) do
    allowed[bi] = {}
    for _, e in ipairs(b.mobs or {}) do allowed[bi][e[1]] = true end
  end
  for s = 1, 20 do
    local g2 = DD.NewDive(base * 5 + s, {})
    for r = 0, 244, 4 do g2:Cell(r, 3) end
    for _, x in ipairs(g2.mobs) do
      local bi = DD.BiomeIndex(x.r)
      seen[x.key] = (seen[x.key] or 0) + 1
      if not allowed[bi][x.key] then wrong = wrong + 1 end
      if not x.def.fly and g2:Open(x.r + 1, x.c) then floating = floating + 1 end
      if not g2:Open(x.r, x.c) then wrong = wrong + 1 end
    end
  end
  ck(wrong == 0 and floating == 0, "creatures in their own biomes, in open cells, on a floor: " .. wrong .. " " .. floating)
  for _, k in ipairs({ "kobold", "geomancer", "bat", "ambusher", "taskmaster" }) do
    ck((seen[k] or 0) > 0, "the mines hold " .. k)
  end
  -- the same seed makes the same creatures, in any reading order
  local ga, gb = DD.NewDive(base * 9, {}), DD.NewDive(base * 9, {})
  for r = 0, 244 do ga:Cell(r, 2) end
  for r = 244, 0, -1 do gb:Cell(r, 2) end
  local function sig(x)
    local t = {}
    for _, m2 in ipairs(x.mobs) do t[#t + 1] = m2.key .. m2.r .. ":" .. m2.c end
    table.sort(t)
    return table.concat(t, ",")
  end
  ck(sig(ga) == sig(gb) and #ga.mobs > 0, "the same creatures from the same seed: " .. #ga.mobs .. " " .. #gb.mobs)
  -- neighbouring chunks roll their own dice: every one of 40 dives has creatures
  local empty = 0
  for s = 1, 40 do
    local g3 = DD.NewDive(base * 11 + s * 101, {})
    for r = 0, 244, 4 do g3:Cell(r, 3) end
    if #g3.mobs < 4 then empty = empty + 1 end
  end
  ck(empty == 0, "every mine holds creatures: " .. empty .. " of 40 with fewer than 4")

  -- new arrivals: at most one each 20 s, and never with 6 or more about
  local d10 = dive(base + 12, { oil = 1e4, paws = 99 })
  room(d10, 60, 66, 1, 15)
  d10:Teleport(66, 8)
  d10.arriveT = 0
  d10.Hurt = function() return false end
  local most, arrivals = 0, 0
  for _ = 1, 400 * 20 do
    d10:Step(0.05)
    for _, e in ipairs(d10:PopEvents()) do if e.kind == "mobArrive" then arrivals = arrivals + 1 end end
    most = math.max(most, #d10.mobs)
  end
  ck(arrivals >= 4 and arrivals <= 20 and most <= 6, "arrivals: " .. arrivals .. ", at most " .. most .. " about")
'''.replace("BASESEED", str(seed % 10000 + 41)), "creatures")



def _edges(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r"""
  local base = BASESEED
  -- a loose block falls into the cell the cat is stepping into: whatever the timing, the cat never
  -- ends inside it (the rock hits it and it hops aside, or the rock bursts on its helmet)
  local inside, hits = 0, 0
  for k = 0, 30 do
    local d = dive(base + k, { oil = 1e4, paws = 9 })
    room(d, 61, 61, 2, 7)
    d:SetCell(60, 7, 0); d:SetCell(59, 7, B.loose_stone)
    d:Teleport(61, 6)
    d:CheckLoose(59, 7, false)
    for _ = 1, k do d:Step(0.05) end
    d:Click(7, 61, false)
    for _ = 1, 60 do
      d:Step(0.05)
      if not d:Open(d.cat.r, d.cat.c) then inside = inside + 1 end
    end
    if d.paws < 9 then hits = hits + 1 end
  end
  ck(inside == 0, "the cat never ends a move inside falling rock: " .. inside)
  ck(hits > 0, "and rock landing in the cell it steps into hurts it: " .. hits)
  -- a cell that fills while the cat walks into it: the cat stays where it was
  local db = dive(base + 40, { oil = 1e4 })
  room(db, 61, 61, 2, 9)
  db:Teleport(61, 5)
  db:Click(6, 61, false)
  db:Step(0.05)
  db:SetCell(61, 6, B.stone)
  steps(db, 10)
  ck(db.cat.r == 61 and db.cat.c == 5 and not db.act, "a blocked step leaves the cat where it was")
  -- the Geomancer's gravel never lands in the cell the cat is walking into
  CALM = false
  local inGravel, gravels = 0, 0
  for k = 0, 8 do
    local d = dive(base + 50 + k, { oil = 1e4, paws = 9 })
    room(d, 120, 120, 2, 14, B.granite)
    d:Teleport(120, 8)
    local g = d:SpawnMob("geomancer", 120, 3)
    g.state, g.t = "glow", g.def.glow - 0.05 * k
    d:Click(11, 120, false)
    for _ = 1, 40 do
      d:Step(0.05)
      if not d:Open(d.cat.r, d.cat.c) then inGravel = inGravel + 1 end
      for _, e in ipairs(d:PopEvents()) do if e.kind == "gravel" then gravels = gravels + 1 end end
    end
  end
  ck(inGravel == 0 and gravels > 0, "a walking cat never ends inside gravel: " .. inGravel .. " (" .. gravels .. " gravel)")

  -- a bonking cat still falls when the floor opens
  local df = dive(base + 60, { oil = 1e4, paws = 9, swing = 0.3 })
  room(df, 150, 150, 2, 14, B.granite)
  df:Teleport(150, 8)
  local gm = df:SpawnMob("geomancer", 150, 9)
  gm.hp = 1e6
  ck(df:Click(9, 150, true) and df.bonk, "a held bonk")
  steps(df, 4)
  for r = 151, 160 do df:SetCell(r, 8, 0) end
  steps(df, 40)
  df:Release()
  ck(df.cat.r > 150 and not df.bonk, "the floor opens: the cat falls and the bonk stops: row " .. df.cat.r)

  -- no bonks through rock: a creature in a sealed pocket can't be reached
  local dr = dive(base + 61, { oil = 1e4, paws = 9 })
  room(dr, 170, 170, 2, 9, B.basalt)
  dr:SetCell(170, 11, 0); dr:SetCell(169, 10, B.basalt)
  dr:Teleport(170, 9)
  local tm = dr:SpawnMob("taskmaster", 170, 11)
  dr:Click(11, 170, true)
  steps(dr, 20)
  dr:Release()
  ck(not dr.bonk and tm.alive and tm.hp == tm.def.hits, "a creature behind a wall can't be bonked")
  ck(DD.Reach(dr, 170, 8) and DD.Reach(dr, 170, 7), "creatures in the open within 2 cells can")
  dr:SetCell(169, 9, 0); dr:SetCell(169, 10, 0)
  ck(DD.Reach(dr, 169, 10) and DD.Reach(dr, 169, 11) == false, "a diagonal through an open cell, never through rock")
  dr:SetCell(169, 11, 0)
  ck(not DD.Reach(dr, 170, 11), "a creature round a pillar is not reached either (the cat walks over)")

  -- lava cools even with a creature in it: a Lava Spawn fizzles with it, a bat is pushed out
  local dl = dive(base + 62, { oil = 1e4, paws = 9 })
  room(dl, 220, 220, 2, 2, B.basalt)
  room(dl, 213, 213, 2, 6, B.basalt)
  room(dl, 200, 200, 8, 8, B.basalt)
  dl:Teleport(200, 8)
  local p = dl:Spill("lava", 220, 2, 1)
  steps(dl, 20)
  local ls = dl:SpawnMob("lavaspawn", 220, 2)
  ls.md = 0
  local stay = function() ls.r, ls.c, ls.md, ls.out = 220, 2, 0, 0 end
  local ko
  for _ = 1, 500 do
    if ls.alive and dl:LiquidAt(220, 2) == "lava" then stay() end
    dl:Step(0.05)
    for _, e in ipairs(dl:PopEvents()) do if e.kind == "mobKO" then ko = e end end
    if ko then break end
  end
  ck(ko and ko.why == "fizzle" and dl:Cell(220, 2) == B.magma, "the lava cools under a Lava Spawn and it fizzles")
  dl:SetCell(214, 5, 0); dl:SetCell(215, 5, B.basalt)
  local p2 = dl:Spill("lava", 214, 5, 1)
  steps(dl, 4)
  local bat = dl:SpawnMob("bat", 214, 5)
  local hold = true
  for _ = 1, 500 do
    if hold and bat.alive then bat.r, bat.c, bat.md = 214, 5, 0 end
    dl:Step(0.05)
    if dl:Cell(214, 5) == B.magma then hold = false end
  end
  ck(dl:Cell(214, 5) == B.magma and bat.alive and dl:Open(bat.r, bat.c), "lava under a bat cools, and the bat flies out of the crust: "
    .. bat.r .. "," .. bat.c .. " " .. tostring(bat.alive))

  -- lava that pours onto a cat at the bottom of a shaft costs one paw, then crusts over
  CALM = true
  local ds = dive(base + 63, { oil = 1e4, paws = 9 })
  room(ds, 210, 222, 8, 8, B.basalt)
  ds:Teleport(222, 8)
  ds:Spill("lava", 214, 8, 10)
  steps(ds, 200)
  ck(ds.paws == 8, "a shaft full of lava costs one paw: " .. (9 - ds.paws))
  ck(ds:Open(222, 8) and ds:LiquidAt(222, 8) == nil and ds:Cell(221, 8) == B.magma, "and crusts over the cat")

  -- the Lava Spawn backs off after a burn: one paw an approach, not one every 1.5 s
  CALM = false
  local dc = dive(base + 64, { oil = 1e4, paws = 20 })
  room(dc, 220, 220, 2, 14, B.basalt)
  dc:Teleport(220, 12)
  local sp = dc:SpawnMob("lavaspawn", 220, 9)
  sp.out = -1e9
  local burns = 0
  for _ = 1, 200 do
    dc:Step(0.05)
    for _, e in ipairs(dc:PopEvents()) do if e.kind == "hurt" and e.why == "fire" then burns = burns + 1 end end
  end
  ck(burns >= 1 and burns <= 3, "a Lava Spawn burns at most once every few seconds: " .. burns .. " in 10 s")

  -- the dwarves drop 2 of their own biome's ore, every time (design 2.6)
  local dd = dive(base + 65, { oil = 1e4 })
  local mith, thor, other = 0, 0, 0
  for k = 1, 200 do
    for _, key in ipairs({ "ambusher", "taskmaster" }) do
      local m = dd:SpawnMob(key, 170, 5)
      dd:KnockOut(m, "bonk")
    end
  end
  for _, e in ipairs(dd.events) do end
  for i, list in pairs(dd.loot) do
    for _, id in ipairs(list) do
      if id == B.o_mithril then mith = mith + 1 elseif id == B.o_thorium then thor = thor + 1 else other = other + 1 end
    end
  end
  ck(other == 0, "no Dark Iron or other ore from the dwarves")
  ck(mith == 400 and thor == 400, "Mithril from Ambushers, Thorium from Taskmasters, 2 every time: " .. mith .. " " .. thor)

  -- a lava hop (and a blocked move) only goes to a cell reached through open ground: a cat in a
  -- one-cell basalt pocket with a cave on the far side of the wall stays put, and the lava crusts over
  CALM = true
  local dp = dive(base + 66, { oil = 1e4, paws = 9 })
  room(dp, 220, 220, 6, 6, B.basalt)
  box(dp, 220, 220, 8, 10, 0)
  dp:Teleport(220, 6)
  ck(dp:SafeCell() == nil, "no safe cell on the far side of a wall")
  dp:Spill("lava", 220, 6, 1)
  steps(dp, 10)
  ck(dp.cat.r == 220 and dp.cat.c == 6 and dp.paws == 8, "the cat never hops through basalt: "
    .. dp.cat.r .. "," .. dp.cat.c .. " " .. dp.paws .. " paws")
  ck(dp:LiquidAt(220, 6) == nil, "the lava that caught it crusts over")
  -- with the wall dug out the cave is reached, and a cat walled into its own cell finds it too
  dp:SetCell(220, 7, 0)
  local sc = dp:SafeCell()
  ck(sc and sc[1] == 220 and sc[2] == 7, "the open cell next door is the hop")
  dp:SetCell(220, 7, B.basalt)
  dp:SetCell(220, 6, B.basalt)
  ck(dp:SafeCell() == nil, "a cat inside rock finds no cell through more rock")
  dp:SetCell(220, 7, 0)
  sc = dp:SafeCell()
  ck(sc and sc[1] == 220 and sc[2] == 7, "and finds the open cell beside it")

  -- the "creature next to your cat" boost in a one-wide shaft at the right edge: the cell between
  -- them is dug out (even when another cell further left is open) and the creature stands on a floor
  local kob
  for _, bt in ipairs(DD.HAZARD_BOOSTS) do if bt[1] == "dd_kobold" then kob = bt[3] end end
  for _, col in ipairs({ 14, 15 }) do
    local dk = dive(base + 67 + col, { oil = 1e4 })
    dk.SpawnMob = nil
    room(dk, 60, 66, col, col)
    dk:SetCell(66, col - 3, 0)
    dk:SetCell(67, col - 2, 0)
    dk:Teleport(66, col)
    T.ddDive = dk
    ck(kob and kob(T) ~= false, "the boost puts a creature by the cat in column " .. col)
    local mk = dk.mobs[#dk.mobs]
    ck(mk and mk.r == 66 and mk.c == col - 2 and DD.Reach(dk, mk.r, mk.c), "within reach across open ground in column " .. col)
    ck(mk and (mk.def.fly or dk:Solid(mk.r + 1, mk.c)), "on a floor in column " .. col)
    T.ddDive = nil
  end

  -- a scripted play test: a cat that holds the button and digs straight down through Silver Stream,
  -- Uldaman and the Cauldron (the mine's own creatures about) never ends up inside rock, rock never
  -- falls on it in Silver Stream (the Geomancers wall it in, they don't drop rock on it), and no 17 s
  -- stretch costs more than a few paws to the mine itself (falls, rock, gas, lava: this cat never bonks,
  -- so bats and hammers are left out)
  CALM = false
  for _, bi in ipairs({ 4, 5, 6 }) do
    local b = DD.BIOMES[bi]
    local hurts, stuck, burst = {}, 0, 0
    for k = 1, 6 do
      local d = DD.NewDive(base * 3 + k * 37 + bi, { oil = 1e5, paws = 999, power = 3 })
      steps(d, 100)
      d:Teleport(b.top, 7); d:SetCell(b.top, 7, 0)
      local recent = {}
      while d.cat.r < b.bottom - 2 and d.t < 600 and not d.done do
        if not d.act and not d.dig and not d.bonk then d:Click(d.cat.c, d.cat.r + 1, true) end
        d:Step(0.05)
        if not d.act and not d:Open(d.cat.r, d.cat.c) then stuck = stuck + 1 end
        for _, e in ipairs(d:PopEvents()) do
          if e.kind == "hurt" then hurts[e.why] = (hurts[e.why] or 0) + 1 end
          if e.kind == "hurt" and e.why ~= "bat" and e.why ~= "hammer" and e.why ~= "fire" then
            recent[#recent + 1] = d.t
            local n = 0
            for _, t in ipairs(recent) do if d.t - t <= 17 then n = n + 1 end end
            burst = math.max(burst, n)
          end
        end
      end
    end
    ck(stuck == 0, b.name .. ": the cat never stands inside rock: " .. stuck)
    ck(bi ~= 4 or (hurts.rock or 0) <= 2, b.name .. ": rock seldom falls on a digging cat: " .. (hurts.rock or 0))
    ck(burst <= 5, b.name .. ": at most 5 paws to the mine in any 17 s: " .. burst)
  end
""".replace("BASESEED", str(seed % 10000 + 51)), "edges")


def _world(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local base = BASESEED
  -- Uldaman and the Cauldron: their ores, gems and hazards in the mine
  local found = {}
  for s = 1, 16 do   -- (a diamond is rare: 8 mines miss it about 1 time in 100)
    local g = DD.NewDive(base + s, {})
    for r = 145, 244 do
      for c = 1, 15 do
        local key = BLOCKS[g:Cell(r, c)].key
        found[DD.BiomeIndex(r) .. key] = true
      end
    end
  end
  for _, k in ipairs({ "5o_mithril", "5o_truesilver", "5g_aquamarine", "5loose_slate", "5gas_slate", "5water_slate",
                       "6o_thorium", "6o_truesilver", "6o_arcane", "6g_opal", "6g_diamond", "6gas_basalt", "6hot_basalt" }) do
    ck(found[k], "found " .. k)
  end
  ck(not found["5o_copper"] and not found["6o_iron"], "no upper ore down there")
  -- hazard blocks keep their rock's hardness
  for _, k in ipairs({ "loose", "water", "gas", "hot" }) do
    for _, rk in ipairs({ "stone", "granite", "slate", "basalt" }) do
      local h = BLOCKS[B[k .. "_" .. rk]]
      ck(h and h.H == BLOCKS[B[rk]].H and h.base == rk, k .. "_" .. rk .. " has " .. rk .. "'s hardness")
    end
  end
  -- the status strip
  local d = dive(base, { oil = 1e4, power = 1 })
  room(d, 66, 66, 2, 12)
  d:SetCell(65, 9, B.water_stone)
  d:SetCell(65, 8, B.loose_stone)
  d:SetCell(66, 14, B.gas_stone)
  d:Teleport(66, 9)
  local s1 = d:Describe(65, 9)
  ck(s1:find("Dripping stone", 1, true) and s1:find("floods", 1, true), "a dripping block says it floods: " .. s1)
  ck(d:Describe(65, 8):find("falls when the cell under it opens", 1, true), "loose rock says how it falls")
  d:Spill("lava", 66, 8, 1)
  ck(d:Describe(66, 8):find("Lava", 1, true), "lava is described")
  ck(d:Describe(66, 3) == "Darkness", "out of the light: darkness")
  d.SpawnMob = nil
  local m = d:SpawnMob("kobold", 66, 10)
  local s2 = d:Describe(66, 10)
  ck(s2:find("Kobold Tunneler", 1, true) or s2:find("Kobold", 1, true), "a creature is described: " .. s2)
  ck(s2:find("2 bonks", 1, true), "with the bonks it takes: " .. s2)
  local s3 = d:Describe(66, 14)
  ck(s3 == "Darkness" or s3 == "Stone", "a firedamp block out of the light shows only its rock: " .. s3)
  -- every hover line fits the one-line status strip (110 characters): each block at the weakest
  -- pick, each creature under each of its names at Brawler's Paws 0, and water, lava, gas and a creak
  local dl = dive(base + 2, { oil = 1e4, power = 1 })
  room(dl, 66, 66, 2, 12)
  dl:Teleport(66, 9)
  dl.SpawnMob = nil
  local long, lines = {}, 0
  local function fits(line, what)
    lines = lines + 1
    if type(line) ~= "string" or #line > 110 then long[#long + 1] = what .. " (" .. #tostring(line) .. "): " .. tostring(line) end
  end
  for key, id in pairs(B) do
    if id ~= 0 then
      dl:SetCell(65, 9, id)
      fits(dl:Describe(65, 9), key)
    end
  end
  dl:SetCell(65, 9, B.stone)
  for key, def in pairs(DD.MOBS) do
    for bi = 1, #DD.BIOMES do
      local mm = dl:SpawnMob(key, 66, 10)
      mm.name = DD.MobName(key, bi)
      fits(dl:Describe(66, 10), key .. " in biome " .. bi)
      dl.mobs = {}
    end
  end
  dl:Spill("water", 66, 11, 1)
  fits(dl:Describe(66, 11), "water")
  dl:Spill("lava", 66, 7, 1)
  fits(dl:Describe(66, 7), "lava")
  dl.gas[idx(66, 10)] = dl.gas[idx(66, 10)] or { t = 0 }
  fits(dl:Describe(66, 10), "firedamp")
  dl.creakAt[idx(65, 9)] = 0.5
  fits(dl:Describe(65, 9), "a creak")
  ck(#long == 0 and lines > 60, "hover lines fit the status strip (" .. lines .. " read): " .. table.concat(long, " | "))

  -- the save keeps the kobolds bonked
  local st = T:DeepdelveState()
  local before = st.stats.kobolds
  T:DeepdelveBank({ glim = 0, deep = 0, kobolds = 3 })
  ck(st.stats.kobolds == before + 3, "banked kobolds")

  -- test boosts
  T.db.ui = T.db.ui or {}
  T.db.ui.testMode = true
  local keys = { "dd_kobold", "dd_hazards", "dd_uldaman", "dd_cauldron", "dd_lastpaw", "dd_calm", "dd_cauldronrec" }
  local have = {}
  for _, bt in ipairs(T.TEST_BOOSTS) do have[bt.key] = bt end
  for _, k in ipairs(keys) do ck(have[k], "a test boost " .. k) end
  CALM = false
  T.ddDive = nil
  T:DeepdelveStart({ seed = base })
  local dv = T.ddDive
  steps(dv, 30)
  ck(T:TestBoost("dd_uldaman") ~= false and DD.BiomeIndex(dv.cat.r) == 5, "jump to Uldaman")
  ck(T:TestBoost("dd_kobold") ~= false and #dv.mobs > 0, "a kobold next to the cat")
  ck(T:TestBoost("dd_hazards") ~= false, "the hazard sampler")
  ck(T:TestBoost("dd_calm") ~= false and #dv.mobs == 0, "calm clears the creatures")
  ck(T:TestBoost("dd_cauldron") ~= false and DD.BiomeIndex(dv.cat.r) == 6, "jump to the Cauldron")
  ck(T:TestBoost("dd_lastpaw") ~= false and dv.paws == 1, "the last paw")
  T:TestBoost("dd_cauldronrec")
  ck(T:DeepdelveState().runRec >= DD.BIOMES[6].top and T:DeepdelveState().lifts[6], "record and lift to the Cauldron")
  T.db.ui.testMode = nil
'''.replace("BASESEED", str(seed % 10000 + 51)), "world")


def _scene(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  CALM = false
  T.db.class = "WARRIOR"
  T:CreateWindow()
  local win = T.window
  win:Show()
  win:SelectTab(win.TAB_PROFESSIONS)
  local page = win.parts.pages[win.TAB_PROFESSIONS]
  page.deepdelveBtn.scripts.OnClick(page.deepdelveBtn)
  local U = T.UI.DD
  local v = U.v
  ck(v and v.mobTex and #v.mobTex == 8 and #v.hamTex == 4 and #v.fallTex == 4 and #v.marks == 4,
    "pools: 8 creatures, 4 hammers, 4 falling blocks, 4 marks")
  -- from here on nothing new may be made on the grid or on its effects frame
  local made = 0
  for _, f in ipairs({ v.grid, v.gridFx }) do
    local real = f.CreateTexture
    f.CreateTexture = function(self, ...) made = made + 1; return real(self, ...) end
  end
  -- texture coordinates, recorded
  local tcOf = {}
  local function spyTC(t)
    local real = t.SetTexCoord
    t.SetTexCoord = function(self, a, b, c2, d2) tcOf[self] = { a, b, c2, d2 }; if real then return real(self, a, b, c2, d2) end end
  end
  for _, t in ipairs(v.mobTex) do spyTC(t) end
  for _, s in ipairs(v.slots) do spyTC(s.base) end
  local alphaOf = {}
  for _, s in ipairs(v.slots) do
    local real = s.base.SetAlpha
    s.base.SetAlpha = function(self, a) alphaOf[self] = a; if real then return real(self, a) end end
  end
  U.HubDive()
  local d = v.d
  local function frame(e) _clock = _clock + e; v.scripts.OnUpdate(v, e) end
  for _ = 1, 30 do frame(0.05) end
  d.oil, d.oilMax, d.paws = 1e4, 1e4, 60

  -- every new event has a handler
  local kinds = { "creak", "rockFall", "rockLand", "shatter", "release", "drain", "gasFade", "cool", "obsidian", "fuse",
    "blast", "oreDrop", "gem", "hop", "warded", "mobArrive", "steal", "cast", "gravel", "windup", "throw", "clang",
    "hammerHit", "bonk", "miss", "mobKO" }
  for _, k in ipairs(kinds) do ck(type(U.ON[k]) == "function", "a handler for " .. k) end

  -- a room in Uldaman with one of each creature of the upper Badlands and the Searing Gorge
  room(d, 170, 172, 2, 13, B.slate)
  d:Teleport(172, 7)
  for r = 166, 176 do for c = 0, 15 do d.seen[idx(r, c)] = true end end
  d.mobs, d.hammers, d.arriveT = {}, {}, -1e9
  local kob = d:SpawnMob("kobold", 172, 3)
  local bat = d:SpawnMob("bat", 170, 5)
  local geo = d:SpawnMob("geomancer", 172, 12)
  local amb = d:SpawnMob("ambusher", 172, 10)
  amb.face = -1
  local spawn = d:SpawnMob("lavaspawn", 170, 2)
  for _ = 1, 4 do frame(0.05) end
  ck(v.baseRow == 168, "the camera over the room: " .. tostring(v.baseRow))
  local shownN = 0
  for _, t in ipairs(v.mobTex) do if t:IsShown() then shownN = shownN + 1 end end
  ck(shownN == #d.mobs and #d.mobs == 5, "every creature in sight is drawn: " .. shownN .. " of " .. #d.mobs)
  local k, flips = 0, 0
  for _, m in ipairs(d.mobs) do
    k = k + 1
    local q = tcOf[v.mobTex[k]]
    if q and ((m.face < 0) == (q[1] > q[2])) then flips = flips + 1 end
  end
  ck(flips == #d.mobs, "creatures face the way they walk: " .. flips)
  -- the Ambusher winds up (a "!" over it), then a hammer flies
  local wound, ham = false, false
  for _ = 1, 80 do
    frame(0.05)
    if amb.state == "windup" and v.marks[1]:IsShown() then wound = true end
    if #d.hammers > 0 and v.hamTex[1]:IsShown() then ham = true end
  end
  ck(wound, "a \"!\" over the Ambusher while it winds up")
  ck(ham, "a hammer is drawn in flight")
  d.mobs, d.hammers = {}, {}
  frame(0.05)
  shownN = 0
  for _, t in ipairs(v.mobTex) do if t:IsShown() then shownN = shownN + 1 end end
  ck(shownN == 0 and not v.hamTex[1]:IsShown() and not v.marks[1]:IsShown(), "gone creatures are hidden")

  -- a loose block creaks (its slot shakes), then falls (drawn as it falls) and lands
  d:Teleport(172, 4)
  d:SetCell(169, 10, B.loose_slate)
  d:PopEvents()
  ck(d:CheckLoose(169, 10, false), "the loose block over the room creaks")
  local wob, fell, landed = false, false, false
  for _ = 1, 40 do
    frame(0.05)
    if next(v.wobbled) then wob = true end
    if v.fallTex[1].t:IsShown() then fell = true end
    if d:Cell(172, 10) == B.loose_slate then landed = true end
  end
  ck(wob and fell and landed, "creak shake, fall and landing: " .. tostring(wob) .. " " .. tostring(fell) .. " " .. tostring(landed))
  ck(not next(v.wobbled) and not v.fallTex[1].t:IsShown(), "and every slot back in place")

  -- water: drawn by the cells' base layer from liquid.tga, see-through, two frames
  d:Spill("water", 170, 12, 10)
  for _ = 1, 30 do frame(0.05) end
  local wet, firstTC, firstSlot = 0, nil, nil
  for _, s in ipairs(v.slots) do
    if s.liq and s.file == "liquid" and s.base:IsShown() then
      wet = wet + 1
      if not firstSlot then firstSlot = s; firstTC = tcOf[s.base] and tcOf[s.base][1] end
    end
  end
  ck(wet >= 3 and #v.liqSlots == wet, "water cells drawn: " .. wet)
  ck(firstSlot and near(alphaOf[firstSlot.base], 0.78), "water is see-through")
  local changed = false
  for _ = 1, 12 do
    frame(0.05)
    if firstSlot.liq and tcOf[firstSlot.base] and tcOf[firstSlot.base][1] ~= firstTC then changed = true end
  end
  ck(changed, "the water animates")
  for _ = 1, 200 do frame(0.05) end
  local left = 0
  for _, s in ipairs(v.slots) do if s.liq then left = left + 1 end end
  ck(next(d.liq) == nil and left == 0, "drained water leaves the cells: " .. left)
  ck(not firstSlot.base:IsShown() or near(alphaOf[firstSlot.base], 1), "a cell back to rock is solid again")

  -- hazard tells: a coloured glint in the light, plain rock out of it
  d:SetCell(173, 3, B.water_slate)
  d:SetCell(173, 5, B.gas_slate)
  d:SetCell(173, 4, B.hot_slate)
  d.wver = d.wver + 1
  frame(0.05)
  local function slotOf(r, c) return v.slots[(r - v.baseRow) * 16 + c + 1] end
  local sw, sg, sh = slotOf(173, 3), slotOf(173, 5), slotOf(173, 4)
  ck(sw.gl == "water" and sg.gl == "gas" and sh.gl == "lava" and sw.glint:IsShown(), "tells glint in the light: " ..
    tostring(sw.gl) .. " " .. tostring(sg.gl) .. " " .. tostring(sh.gl) .. " at light " .. d:LightRadius() .. " from " .. d.cat.r .. "," .. d.cat.c)
  ck((sh.gs or 0) > (sw.gs or 0), "hot rock pulses faster")
  local kd = U.BaseLook(d, 160, 8, B.gas_slate, "dark")
  local kp = U.BaseLook(d, 160, 8, B.slate, "dark")
  local kl = U.BaseLook(d, 160, 8, B.gas_slate, "lit")
  ck(kd == kp and kl ~= kp, "out of the light a hazard block looks like plain slate")
  ck(U.ATLAS[5] and U.ATLAS[6] and U.TILE[B.slate] and U.TILE[B.hot_basalt], "biomes 5 and 6 have their own tiles")
  ck(U.WallFile(5) == "wall_5" and U.WallFile(6) == "wall_6" and U.WallFile(9) == "wall_9" and U.WallFile(10) == "wall_10", "their walls (M8: the chamber has its own)")

  -- a firedamp cloud at the cat: the fuse fizzes, then the blast
  box(d, 173, 173, 1, 15, B.slate)
  d:Teleport(172, 7)
  d:PopEvents()
  d:Spill("gas", 172, 7, 3)
  local fizz = false
  local p0 = v.P:Live()
  for _ = 1, 60 do
    frame(0.05)
    if d.fuse and v.P:Live() > p0 then fizz = true end
  end
  ck(fizz, "the fuse fizzes")
  local gasN = 0
  for i in pairs(d.gas) do gasN = gasN + 1 end
  ck(gasN == 0, "the gas went up in the blast: " .. gasN .. " left, fuse " .. tostring(d.fuse and d.fuse.t) .. ", done " .. tostring(d.done))

  -- a bonk swings the pick
  d:Teleport(172, 7)
  room(d, 170, 172, 2, 13, B.slate)
  d.mobs = {}
  local tgt = d:SpawnMob("geomancer", 172, 8)
  frame(0.05)
  ck(d:Click(8, 172, true), "a click on the Geomancer bonks it")
  local swung = false
  for _ = 1, 20 do frame(0.05); if v.pickDig and v.pickDig == d.bonk then swung = true end end
  d:Release()
  ck(swung, "the pickaxe swings at the creature")

  -- every handler, once, by hand
  local m = d:SpawnMob("kobold", 172, 4)
  for _, kind in ipairs(kinds) do
    local ok, err = pcall(U.ON[kind], v, d, { kind = kind, r = 171, c = 6, block = B.o_mithril, k = "lava", mob = m, glim = 15,
      candle = 8, back = B.o_mithril, why = "bonk", radius = 2, shout = "You no take candle.", n = 6, rows = 2, dir = 1, hp = 1 })
    ck(ok, kind .. ": " .. tostring(err))
  end
  for _ = 1, 20 do frame(0.05) end
  ck(made == 0, "nothing new made on the grid or its effects: " .. made)
''', "scene")


def _text():
    bad = []
    for fn in ("DeepdelveHazards.lua", "DeepdelveCreatures.lua", "DeepdelveData.lua", "UI_DeepdelveWorld.lua"):
        path = os.path.join(ROOT, fn)
        if not os.path.exists(path):
            bad.append("missing " + fn)
            continue
        src = open(path, encoding="utf-8").read()
        for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', src):
            s = m.group(1)
            if "—" in s or ("!" in s and " " in s and not s.startswith("^")):
                bad.append("%s: %s" % (fn, s))
        if "—" in src:
            bad.append(fn + ": an em dash")
    if bad:
        raise AssertionError("deepdelve hazards text: " + "; ".join(bad))

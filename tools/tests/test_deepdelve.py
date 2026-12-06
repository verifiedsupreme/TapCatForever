# Deepdelve rules (1.8.0 flagship mini-game), milestone M1: the core dig loop, logic only.
# 1 Generation: the same seed gives the same mine (in any reading order), different seeds differ;
#   biome bands at their rows; ore density per biome within 30% of the table over 50 seeds; a cat
#   playing by the rules reaches every cart station and lift stop; Ragnaros's chamber at rows 395 to
#   404; no ore in bedrock.
# 2 Digging: hits = ceil(H / P), swing timing, a tap is one swing, holding repeats into the next block
#   (down and sideways), broken ore goes into the pouch, a full pouch offers Swap or Leave it (and
#   remembers the choice), gems go into the Lockbox.
# 3 Movement: gravity, a fall of 4 or more rows costs a paw (7 with rope ladders), ladders placed and
#   climbed, the breadth-first path around an obstacle, no diagonal digs, no digging under a ladder.
# 6 Endings: Head Up banks 100% with the clean bonus (none under 10 s of oil), lantern out banks 100%
#   without it, a knockout banks half the pouch (every other block) and all of the Lockbox and the cart-sent ore, Ninth
#   Life, the logout force-bank (half the pouch on 1 paw or a paw lost in the last 10 s).
# Also: save state (defaults, repair, merge), upgrade costs and record gates, lifts (a lift stop's own
# rows pay no depth Glimmer), the fixed-step clock, test boosts, a chosen seed (/tcf ddseed), and plain
# player-facing text.
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")


def check(seed, load_addon):
    _generation(seed, load_addon)
    _digging(seed, load_addon)
    _movement(seed, load_addon)
    _endings(seed, load_addon)
    _save(seed, load_addon)
    _text()
    print("deepdelve section (generation, digging, movement, endings and banking, save state, upgrades and lifts, "
          "clock, boosts, plain text): all checks passed")


PRELUDE = r'''
  local T = TapCatForever
  local DD, PG, N = T.DD, T.PG, T.DD.N
  local B, BLOCKS = DD.B, DD.BLOCKS
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function near(a, b, eps) return math.abs((a or 0) - (b or 0)) <= (eps or 1e-6) end
  local function idx(r, c) return r * 16 + c end
  local function steps(d, n) for _ = 1, n do d:Step(0.05) end end
  -- a dive past its "lantern lit" second
  local function dive(seed, lo)
    local d = DD.NewDive(seed or 4242, lo)
    steps(d, 20)
    return d
  end
  -- carves a test room: every cell in rows r0..r1, cols c0..c1 set to id
  local function fill(d, r0, r1, c0, c1, id)
    for r = r0, r1 do for c = c0, c1 do d:SetCell(r, c, id) end end
  end
  local function has(list, kind)
    for _, e in ipairs(list) do if e.kind == kind then return e end end
  end
  -- (M3) these rules are checked without creatures: a kobold stealing from a test pouch would only get
  -- in the way. test_deepdelve_hazards.py checks the creatures.
  table.insert(DD.INIT_HOOKS, function(d)
    if not CREATURES then d.SpawnMob = function() end; d.MobsTick = function() end end
  end)
'''


def _run(lua, body, what):
    r = lua.execute(PRELUDE + body + "\n  return table.concat(fails, '; ')")
    if r:
        raise AssertionError("deepdelve %s: %s" % (what, r))


def _generation(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local base = BASESEED
  local function dump(d, r0, r1)
    local t = {}
    for r = r0, r1 do for c = 0, 15 do t[#t + 1] = d:Cell(r, c) end end
    return table.concat(t, ",")
  end
  local a, b, c = DD.NewDive(base, {}), DD.NewDive(base, {}), DD.NewDive(base + 1, {})
  for r = 404, 0, -3 do b:Cell(r, 7) end   -- b is read bottom up: the order must not matter
  local da = dump(a, 0, 404)
  ck(da == dump(b, 0, 404), "the same seed gives the same mine")
  ck(da ~= dump(c, 0, 404), "different seeds give different mines")
  ck(#DD.BIOMES == 10, "ten biomes")

  -- bands
  local bands = { {0, 11}, {12, 49}, {50, 94}, {95, 144}, {145, 194}, {195, 244}, {245, 299}, {300, 344}, {345, 394}, {395, 404} }
  for i, bd in ipairs(bands) do
    ck(DD.BiomeIndex(bd[1]) == i and DD.BiomeIndex(bd[2]) == i, "biome " .. i .. " rows")
    ck(DD.BIOMES[i].top == bd[1] and DD.BIOMES[i].bottom == bd[2], "biome " .. i .. " data rows")
  end
  -- inside a band (away from the 3-row blend) the rock is that biome's own
  for bi = 1, 6 do
    local bio = DD.BIOMES[bi]
    local own = {}
    for _, e in ipairs(bio.rock) do own[B[e[1]]] = true end
    own[B[bio.floor]] = true
    for _, h in ipairs(bio.hazards or {}) do own[B[h[1]]] = true end
    for r = bio.top + 2, bio.bottom - 2 do
      if r > 0 then
        for col = 1, 15 do
          local id = a:Cell(r, col)
          local k = BLOCKS[id].kind
          -- (M7's set pieces, the old mine cart and Lokhtos's runner, sit inside a band too)
          ck(id == 0 or k == "ore" or k == "gem" or k == "geode" or k == "relic" or k == "chest" or k == "cache" or k == "oldcart" or k == "smuggler" or own[id], "rock of biome " .. bi .. " at row " .. r .. ": " .. BLOCKS[id].key)
        end
      end
    end
  end
  ck(a:Cell(0, 8) == 0 and a:Cell(0, 2) == B.grass, "the grass line and the mine mouth")
  ck(a.cat.r == 0 and a.cat.c == DD.START_COL and a:Supported(0, DD.START_COL), "the cat starts at the mouth on solid ground")

  -- ore density per biome over 50 seeds: within 30% of the table
  local count = {}
  for s = 1, 50 do
    local d = DD.NewDive(base * 7 + s, {})
    for r = 0, 244 do
      local bi = DD.BiomeIndex(r)
      for col = 1, 15 do
        local id = d:Cell(r, col)
        if BLOCKS[id].kind == "ore" then
          local key = bi .. ":" .. BLOCKS[id].key
          count[key] = (count[key] or 0) + 1
        end
      end
    end
  end
  for bi = 1, 6 do
    local bio = DD.BIOMES[bi]
    local cells = (bio.bottom - bio.top + 1) * 15 * 50
    for _, o in ipairs(bio.ores) do
      local got = (count[bi .. ":" .. o[1]] or 0) / cells
      ck(got >= o[2] * 0.7 and got <= o[2] * 1.3, string.format("%s in %s: %.4f vs %.4f", o[1], bio.name, got, o[2]))
    end
  end

  -- lift stops and stations: in place, standable, and reached from the surface by a real cat (below)
  for _, d in ipairs({ a, c }) do
    for bi = DD.LIFT_FIRST, DD.LIFT_LAST do
      local top = DD.BIOMES[bi].top
      ck(d:Cell(top, 0) == 0 and d.cages[idx(top, 0)] == bi, "lift cage of biome " .. bi)
      ck(d:Supported(top, 0) and d:Cell(top, 1) == 0, "the cage stands on the shaft floor and opens to a ledge " .. bi)
    end
    local carts = 0
    for i in pairs(d.carts) do
      carts = carts + 1
      local r, col = math.floor(i / 16), i % 16
      ck(d:Cell(r, col) == 0 and d:Supported(r, col), "a cart on a ledge at " .. r .. "," .. col)
    end
    ck(carts == 9 + 8, "a station halfway down biomes 1 to 9 and one at every lift stop: " .. carts)
  end

  -- a real cat digs, walks, drops and climbs (with the dive's own clicks and paths) from the mouth to
  -- every cart station and lift stop in turn, and steps into each lift cage from its ledge. It has a
  -- strong pick and deep pockets, but a normal fall: every route is one with no hurtful drop.
  do
    local w = DD.NewDive(a.seed, { power = 1e6, swing = 0.05, oil = 1e6, paws = 999, pouch = 999, ladders = 999, fallAt = 4 })
    local fallAt = w.lo.fallAt
    local falls, hurt = 0, w.Hurt
    w.Hurt = function(s, why) if why == "fall" then falls = falls + 1 end return hurt(s, why) end
    -- (M3) the mine's own structure is checked here: pockets let out nothing (test_deepdelve_hazards.py)
    w.Spill = function() end
    steps(w, 40)
    local targets = {}
    for i, bi in pairs(w.carts) do targets[#targets + 1] = { r = math.floor(i / 16), c = i % 16, what = "station " .. bi } end
    for i, bi in pairs(w.cages) do targets[#targets + 1] = { r = math.floor(i / 16), c = 0, what = "lift stop " .. bi } end
    table.sort(targets, function(x, y) if x.r ~= y.r then return x.r < y.r end return x.c > y.c end)
    local function idle()
      return not (w.act or w.dig or w.path or w.goal) and w.falling == 0 and w:Supported(w.cat.r, w.cat.c)
    end
    local function settle() for _ = 1, 400 do if idle() then return end w:Step(0.05) end end
    -- where the cat comes to rest after entering (r, c) (dug open if it is rock), or nil past 30 rows
    local function land(r, c)
      for k = r, math.min(404, r + 30) do
        if k > r and not w:Open(k, c) then return nil end
        if (k + 1 > 404) or w:Solid(k + 1, c) or w.ladder[idx(k, c)] or w.ladder[idx(k + 1, c)] then return k end
      end
    end
    local function enterable(r, c)
      if r < 0 or r > 404 or c < 0 or c > 15 then return false end
      if c == 0 then return w:Open(r, 0) end   -- the shaft wall, but for a cage
      return w:Open(r, c) or DD.Diggable(w:Cell(r, c))
    end
    -- the first step of the shortest safe route (up by ladder, across, down; dig as needed; no drop
    -- of fallAt rows), planned again after every step since digging changes the mine
    local function plan(tr, tc)
      local sr, sc = w.cat.r, w.cat.c
      local lo, hi = math.max(0, math.min(sr, tr) - 12), math.min(404, math.max(sr, tr) + 12)
      local start = idx(sr, sc)
      local first = { [start] = false }
      local queue, head = { start }, 1
      while queue[head] do
        local cur = queue[head]
        head = head + 1
        local r, c = math.floor(cur / 16), cur % 16
        if r == tr and c == tc then return first[cur] end
        local function try(nr, nc, up)
          if nr < lo or nr > hi or not enterable(nr, nc) then return end
          local lr = up and nr or land(nr, nc)
          if not lr or lr - r >= fallAt then return end
          local k = idx(lr, nc)
          if first[k] ~= nil then return end
          first[k] = first[cur] or { r = nr, c = nc }
          queue[#queue + 1] = k
        end
        try(r - 1, c, true)
        try(r, c - 1)
        try(r, c + 1)
        try(r + 1, c)
      end
    end
    local function move(tr, tc)
      local nxt = plan(tr, tc)
      if not nxt then return false end
      local nr, nc = nxt.r, nxt.c
      if w:Cell(nr, nc) ~= 0 then w:Click(nc, nr, false)
      elseif nr < w.cat.r then w:Climb(nr, nc)
      else w:GoTo(nr, nc) end
      settle()
      return true
    end
    local reached = 0
    for _, t in ipairs(targets) do
      local tc = t.c
      for _ = 1, 3000 do
        if w.done or (w.cat.r == t.r and w.cat.c == tc) then break end
        if not move(t.r, tc) then break end
      end
      if w.cat.r == t.r and w.cat.c == tc then reached = reached + 1
      else ck(false, t.what .. " not reached: the cat is at " .. w.cat.r .. "," .. w.cat.c) end
    end
    ck(reached == 17 + 8 and not w.done, "every station and lift stop reached by a cat: " .. reached)
    ck(falls == 0, "no route needs a hurtful fall: " .. falls .. " falls")
  end

  -- Ragnaros's chamber
  for r = 395, 404 do ck(DD.BiomeIndex(r) == 10, "chamber row " .. r) end
  -- (M8) the chamber's own map: a crust of core rock, ledges, chain ladders, the lake, a Sulfuron floor
  for col = 1, 15 do
    ck(a:Cell(404, col) == B.sulfuron and a:Cell(395, col) == B.corerock, "the chamber's crust and Sulfuron floor")
  end
  for col = 6, 9 do ck(a:Cell(402, col) == B.raglake and a:Cell(401, col) == 0, "the lava lake") end
  ck(a:Cell(397, 3) == 0 and a:Cell(398, 3) == B.sulfuron and a.ladder[398 * 16 + 5] and a.ladder[400 * 16 + 10], "ledges and chain ladders")
  ck(not DD.Diggable(B.sulfuron) and not DD.Diggable(B.bedrock), "Sulfuron bedrock and bedrock can't be dug")
  ck(DD.BiomeIndex(394) == 9, "the Molten Core ends at 394")

  -- no ore in bedrock: column 0 is the shaft wall (or a cage), never ore
  for _, d in ipairs({ a, c }) do
    for r = 0, 404 do
      local id = d:Cell(r, 0)
      ck(id == B.bedrock or (id == 0 and d.cages[idx(r, 0)]), "shaft wall at row " .. r)
    end
    for col = 0, 15 do ck(BLOCKS[d:Cell(0, col)].kind ~= "ore", "no ore on the grass line") end
  end
  -- (M7) the deep halls have their own rock
  local deepRock = { [270] = "blackrock", [320] = "magma", [370] = "corerock" }
  for row, key in pairs(deepRock) do
    local n = 0
    for col = 1, 15 do local def = BLOCKS[a:Cell(row, col)]; if def.key == key or def.base == key then n = n + 1 end end
    ck(n >= 6, key .. " in its band: " .. n)
  end
  -- a Mining cat's richer seams (oreMult) give more ore from the same seed
  local function ores(d) local n = 0 for r = 12, 94 do for col = 1, 15 do if BLOCKS[d:Cell(r, col)].kind == "ore" then n = n + 1 end end end return n end
  ck(ores(DD.NewDive(base, { oreMult = 1.15 })) > ores(DD.NewDive(base, {})), "ore density multiplier")
'''.replace("BASESEED", str(seed % 100000 + 1)), "generation")


def _digging(seed, load_addon):
    lua = load_addon()
    _run(lua, r'''
  -- hits = ceil(H / P)
  ck(DD.Hits(8, DD.Power(3)) == math.ceil(8 / 1.17 ^ 3), "hits formula")
  ck(DD.Hits(1, 1) == 1 and DD.Hits(3, 1) == 3 and DD.Hits(3, DD.Power(10)) == 1, "hits examples")
  ck(DD.Hits(5, 1.25) == 4 and DD.Hits(5, 5 / 4) == 4, "no rounding error at exact quotients")
  ck(near(DD.Swing(0), 0.40) and near(DD.Swing(5), 0.40 * 0.96 ^ 5) and DD.Swing(60) == 0.18, "swing formula")

  -- a held swing breaks granite (H 16) at pick 8 after exactly hits x swing seconds
  local d = dive(11, { power = DD.Power(8), swing = 0.4 })
  d:SetCell(1, 8, B.granite)
  local hits = d:HitsFor(B.granite)
  ck(hits == 5, "granite at pick 8 needs 5 hits: " .. hits)
  ck(d:Click(8, 1, true), "press on the block below")
  local brokeAt
  for i = 1, 80 do
    d:Step(0.05)
    if not brokeAt and d:Cell(1, 8) == 0 then brokeAt = i end
  end
  ck(brokeAt == 40, "breaks after 5 x 0.4 s = 40 ticks: " .. tostring(brokeAt))
  -- (each hit before the break reported its crack stage)
  d:Release()

  -- swing timing with Strong Paws 5
  local sw = DD.Swing(5)
  local d2 = dive(12, { swing = sw })
  d2:SetCell(1, 8, B.dirt)
  d2:Click(8, 1, true)
  local at
  for i = 1, 20 do d2:Step(0.05); if not at and d2:Cell(1, 8) == 0 then at = i end end
  ck(at == math.ceil(sw / 0.05 - 1e-9), "one swing of " .. sw .. " s: " .. tostring(at))

  -- a tap is one swing; tapping again swings again
  local d3 = dive(13, { power = 1, swing = 0.4 })
  d3:SetCell(1, 8, B.granite)
  d3:Click(8, 1, true); d3:Step(0.05); d3:Release()
  steps(d3, 60)
  ck(d3.hp[idx(1, 8)] == 1 and d3:Cell(1, 8) == B.granite, "a tap lands one hit")
  d3:Click(8, 1, false); steps(d3, 20)
  ck(d3.hp[idx(1, 8)] == 2, "a second tap lands a second hit")
  local ev = d3:PopEvents()
  local h = has(ev, "hit")
  ck(h and h.hits == 16 and h.stage == 1, "hit events report the crack stage")
  ck(d3:Describe(1, 8):find("Granite: 14 hits", 1, true), "the status line: " .. d3:Describe(1, 8))

  -- holding below digs a straight shaft: the cat drops into each hole and keeps going
  local d4 = dive(14, { power = 1, swing = 0.4 })
  fill(d4, 1, 10, 8, 8, B.dirt)
  d4:SetCell(11, 8, B.stone)
  d4:Click(8, 1, true)
  steps(d4, 120)
  ck(d4.cat.r == 10 and d4.cat.c == 8, "held digging went 10 rows down: " .. d4.cat.r)
  ck(d4.blocks == 10 and d4.paws == d4.pawsMax, "10 blocks, no fall damage")
  local hpAt = d4.hp[idx(11, 8)] or 0
  d4:Release()
  steps(d4, 40)
  ck(d4:Cell(11, 8) == B.stone and (d4.hp[idx(11, 8)] or 0) <= hpAt + 1, "released: it stops after the swing")

  -- holding sideways steps into each hole and digs the next block; it stops at bedrock
  local d5 = dive(15, { power = 1, swing = 0.4 })
  fill(d5, 19, 21, 2, 9, B.stone)
  fill(d5, 20, 20, 3, 3, 0)
  fill(d5, 20, 20, 4, 6, B.dirt)
  d5:SetCell(20, 7, B.bedrock)
  d5:Teleport(20, 3)
  ck(d5:Supported(20, 3), "standing in the side tunnel")
  d5:Click(4, 20, true)
  steps(d5, 80)
  ck(d5.cat.r == 20 and d5.cat.c == 6, "held digging went 3 blocks right: " .. d5.cat.r .. "," .. d5.cat.c)
  ck(d5:Cell(20, 7) == B.bedrock, "bedrock stays")
  d5:Release()

  -- ore goes into the pouch, a gem into the Lockbox
  local d6 = dive(16, { power = 10, pouch = 2 })
  d6:SetCell(1, 8, B.o_copper)
  d6:SetCell(2, 8, B.g_malachite)
  d6:SetCell(3, 8, B.o_tin)
  d6:SetCell(4, 8, B.o_iron)
  d6:SetCell(5, 8, B.o_copper)
  d6:SetCell(6, 8, B.stone)
  d6:Click(8, 1, true)
  steps(d6, 12)
  ck(#d6.pouch == 1 and d6.pouch[1] == B.o_copper, "copper in the pouch")
  steps(d6, 30)
  ck(d6.box.glim == 6 and d6.box.gems.g_malachite == 1, "malachite in the Lockbox")
  ck(#d6.pouch == 2, "tin in the pouch: full now")
  -- iron with a full pouch: it lies where it broke and the cat asks, Swap by default (worth more)
  local full
  for i = 1, 40 do
    d6:Step(0.05)
    for _, e in ipairs(d6:PopEvents()) do if e.kind == "full" then full = e end end
    if full then break end
  end
  ck(full and full.block == B.o_iron and full.default == "swap", "a full pouch asks: Swap or Leave it")
  ck(d6.loot[idx(4, 8)] and d6.loot[idx(4, 8)][1] == B.o_iron, "the iron lies on the floor")
  ck(d6:Choose("swap"), "swap")
  local pouchHas = {}
  for _, id in ipairs(d6.pouch) do pouchHas[id] = true end
  ck(pouchHas[B.o_iron] and pouchHas[B.o_tin] and not pouchHas[B.o_copper], "swap drops the cheapest ore (copper)")
  ck(d6.loot[idx(4, 8)][1] == B.o_copper, "the copper lies there instead")
  -- the choice is remembered: the next copper (worth less than anything held) is left
  steps(d6, 60)
  ck(#d6.pouch == 2 and d6.loot[idx(5, 8)] and d6.loot[idx(5, 8)][1] == B.o_copper, "a cheaper ore is left lying")
  d6:Release()

  -- Leave it: the pouch stays as it is
  local d7 = dive(17, { power = 20, pouch = 1 })
  d7.pouch = { B.o_copper }
  d7:SetCell(1, 8, B.o_iron)
  d7:Click(8, 1, false)
  steps(d7, 10)
  ck(d7.pending and d7:Choose("leave") and d7.pouch[1] == B.o_copper and d7.fullChoice == "leave", "leave it")
  -- room in the pouch: walking over loose ore picks it up
  steps(d7, 10)
  ck(d7.cat.r == 1 and #d7.pouch == 1, "the cat dropped into the hole, the pouch still full")
  d7.pouch = {}
  d7:Click(8, 1, false)
  ck(d7.pouch[1] == B.o_iron, "the cat picks up loose ore once there is room")
  -- worms in roots: 1 Glimmer each
  local d8 = dive(18, { power = 10 })
  d8:SetCell(1, 8, B.roots)
  d8:Click(8, 1, false); steps(d8, 10)
  ck(d8.drops == 1 and has(d8:PopEvents(), "worm"), "a worm in the roots")
  -- bedrock never breaks
  steps(d8, 10)
  ck(not d8:Click(0, 2, true) and has(d8:PopEvents(), "hard"), "clicking the shaft wall")
  d8:Release()
  steps(d8, 20)
  ck(d8:Cell(2, 0) == B.bedrock, "the shaft wall stays")

  -- the mine cart sends the pouch up (safe from a knockout); a click from afar walks there first
  local mc = dive(19, { cart = 1 })
  local ci
  for i, bi in pairs(mc.carts) do if bi == 1 then ci = i end end
  local cr, cc = math.floor(ci / 16), ci % 16
  mc:Teleport(cr, cc - 1)
  mc.pouch = { B.o_copper, B.o_tin }
  ck(mc:Click(cc, cr, false) and #mc.pouch == 0 and #mc.sent == 2 and mc.trips == 0, "the cart takes the pouch")
  mc.pouch = { B.o_copper }
  ck(not mc:Click(cc, cr, false) and has(mc:PopEvents(), "noCart") and #mc.pouch == 1, "one trip a Mine Cart level")
  local mc3 = dive(19, { cart = 1 })
  fill(mc3, cr - 1, cr + 1, cc + 2, cc + 4, B.stone)
  fill(mc3, cr, cr, cc + 2, cc + 3, 0)
  mc3:Teleport(cr, cc + 3)
  mc3.pouch = { B.o_iron }
  ck(mc3:Click(cc, cr, false) and #mc3.sent == 0, "a cart further away: walk first")
  steps(mc3, 30)
  ck(#mc3.sent == 1 and #mc3.pouch == 0 and has(mc3:PopEvents(), "cart"), "sent on arrival")
''', "digging")


def _movement(seed, load_addon):
    lua = load_addon()
    _run(lua, r'''
  -- gravity: a 3-row fall is safe, a 4-row fall costs a paw
  local function dropTest(rows, lo)
    local d = dive(21, lo)
    fill(d, 29, 40, 4, 6, B.stone)
    fill(d, 30, 30 + rows - 1, 5, 5, 0)
    d:Teleport(30, 5)
    steps(d, 40)
    return d
  end
  local d = dropTest(4, {})
  ck(d.cat.r == 33 and d.paws == d.pawsMax, "a 3-row fall is safe: " .. d.cat.r .. " paws " .. d.paws)
  d = dropTest(5, {})
  ck(d.cat.r == 34 and d.paws == d.pawsMax - 1, "a 4-row fall costs a paw")
  ck(has(d:PopEvents(), "land"), "landing event")
  -- Rope Ladders come in the packed kit: the cat's own loadout adds 3 safe rows
  local rope = T:DeepdelveLoadout(1, { rope = true })
  ck(rope.fallAt == N.FALL_HURT + N.ROPE_FALL and rope.fallAt == 7 and T:DeepdelveLoadout(1).fallAt == 4,
    "rope ladders in the loadout: " .. rope.fallAt)
  ck(DD.FillLoadout({ rope = true }).fallAt == 7 and DD.FillLoadout({}).fallAt == 4, "rope ladders filled in")
  ck(DD.FillLoadout(DD.FillLoadout(rope)).fallAt == 7, "a filled loadout filled again keeps its rows")
  d = dropTest(7, rope)
  ck(d.cat.r == 36 and d.paws == d.pawsMax, "rope ladders: 6 rows are safe")
  d = dropTest(8, rope)
  ck(d.paws == d.pawsMax - 1, "rope ladders: 7 rows cost a paw")
  -- falling takes 1/8 s a row
  local f = dive(22, {})
  fill(f, 29, 40, 4, 6, B.stone)
  fill(f, 30, 37, 5, 5, 0)
  f:Teleport(30, 5)
  steps(f, 10)   -- 0.5 s: 4 rows
  ck(f.cat.r == 34, "8 rows a second: " .. f.cat.r)

  -- ladders: clicking the open cell above places one and climbs
  local l = dive(23, { ladders = 1 })
  fill(l, 40, 46, 3, 7, B.stone)
  fill(l, 41, 45, 5, 5, 0)
  l:Teleport(45, 5)
  steps(l, 2)
  ck(l:Click(5, 44, false) and l.ladders == 0 and l.ladder[idx(44, 5)], "a ladder placed")
  steps(l, 6)
  ck(l.cat.r == 44 and l:Supported(44, 5), "the cat climbed onto it")
  ck(not l:Click(5, 43, false) and has(l:PopEvents(), "noLadders") and l.cat.r == 44, "no ladders left: no climb")
  -- back down and up again on the same ladder uses none
  l:Click(5, 45, false); steps(l, 8)
  ck(l.cat.r == 45, "down the ladder")
  ck(l:Click(5, 44, false), "climb the old ladder")
  steps(l, 8)
  ck(l.cat.r == 44 and l.ladders == 0, "no new ladder used")
  -- no digging away the ground under a cat on a ladder
  l:SetCell(45, 5, B.dirt)
  ck(not l:Click(5, 45, true) and has(l:PopEvents(), "onLadder"), "can't dig under a ladder")
  l:Release()

  -- breadth-first path around a pillar: down a dip and up a ladder
  local p = dive(24, {})
  fill(p, 40, 45, 1, 12, B.stone)
  fill(p, 42, 42, 2, 4, 0)
  fill(p, 42, 42, 6, 8, 0)
  fill(p, 43, 43, 4, 6, 0)
  p.ladder[idx(42, 6)] = true
  p:Teleport(42, 2)
  steps(p, 2)
  local visited = {}
  ck(p:Click(8, 42, false), "a path exists")
  for _ = 1, 80 do p:Step(0.05); visited[idx(p.cat.r, p.cat.c)] = true end
  ck(p.cat.r == 42 and p.cat.c == 8, "walked around the pillar: " .. p.cat.r .. "," .. p.cat.c)
  ck(visited[idx(43, 5)] and p:Cell(42, 5) == B.stone, "through the dip, the pillar untouched")
  -- an unreachable cell: no path
  fill(p, 42, 42, 10, 10, 0)
  ck(not p:Click(10, 42, false) and has(p:PopEvents(), "noPath"), "unreachable")
  -- walking to a block further away, then digging it from a side
  ck(p:Click(5, 42, true), "dig the pillar from afar")
  local brokeFrom
  for _ = 1, 100 do
    p:Step(0.05)
    for _, e in ipairs(p:PopEvents()) do if e.kind == "break" and e.r == 42 and e.c == 5 then brokeFrom = { p.cat.r, p.cat.c } end end
  end
  ck(brokeFrom and math.abs(brokeFrom[1] - 42) + math.abs(brokeFrom[2] - 5) == 1, "dug from a cell next to it")
  p:Release()

  -- no diagonal digs: a diagonal block with no free side can't be dug from here
  local g = dive(25, {})
  fill(g, 49, 53, 3, 8, B.stone)
  g:SetCell(50, 5, 0)
  g:Teleport(50, 5)
  steps(g, 2)
  ck(not g:Click(6, 51, true) and has(g:PopEvents(), "noPath"), "no diagonal dig")
  steps(g, 40)
  ck(g:Cell(51, 6) == B.stone and g.cat.r == 50 and g.cat.c == 5, "nothing dug, the cat stays")
  g:Release()
  -- the walk speed: 5 cells a second
  local w = dive(26, {})
  fill(w, 59, 61, 1, 12, B.stone)
  fill(w, 60, 60, 2, 11, 0)
  w:Teleport(60, 2)
  steps(w, 2)
  w:Click(7, 60, false)
  steps(w, 20)
  ck(w.cat.c == 7, "5 cells in 1 s: " .. w.cat.c)
  -- a click while the cat is between cells waits for it
  w:Click(2, 60, false); w:Step(0.05)
  ck(w.act ~= nil, "moving")
  ck(w:Click(11, 60, false) and w.queued ~= nil, "the click waits")
  steps(w, 40)
  ck(w.cat.c == 11, "then it is followed: " .. w.cat.c)
''', "movement")


def _endings(seed, load_addon):
    lua = load_addon()
    _run(lua, r'''
  local function value(ids) local n = 0 for _, id in ipairs(ids) do n = n + BLOCKS[id].glim end return n end
  -- a dive with a known haul: 3 copper and a tin in the pouch, 2 iron sent up, a malachite, 20 rows down
  local function haul(lo)
    local d = dive(31, lo)
    d.pouch = { B.o_copper, B.o_copper, B.o_copper, B.o_tin }
    d.sent = { B.o_iron, B.o_iron }
    d.box.glim, d.box.gems.g_malachite = 6, 1
    d:Teleport(20, 8)
    return d
  end
  local function recordBonus(from, to) local n = 0 for r = from + 1, to do n = n + DD.BiomeAt(r).v end return n end
  local pouchV, safeV = 2 * 3 + 5 + 0.5 * 20, 24 + 6

  -- Head Up with 10 s or more of oil: 100% and the clean bonus
  local d = haul({ runRec = 5, mult = 1.21 })
  local res = d:HeadUp()
  ck(d.done and res.kind == "headup" and res.clean and res.koFactor == 1, "head up: clean")
  local want = math.floor((pouchV + safeV + recordBonus(5, 20)) * 1.21 * 1.10 + 1e-6)
  ck(res.glim == want, "head up glimmer " .. res.glim .. " vs " .. want)
  ck(res.record == recordBonus(5, 20) and res.record == 2 * 7 + 2 * 8, "record bonus: v a row past this run's record")
  ck(res.ore.copper == 3 and res.ore.tin == 1 and res.ore.iron == 2 and res.oreBlocks == 6, "all the ore comes home")
  ck(d:HeadUp() == nil, "a finished dive can't end twice")
  -- under 10 s of oil: no clean bonus
  d = haul({})
  d.oil = 9.5
  res = d:HeadUp()
  ck(not res.clean and res.glim == math.floor(pouchV + safeV + recordBonus(0, 20) + 1e-6), "no clean bonus under 10 s")

  -- lantern out: 100%, no bonus
  d = dive(32, { oil = 3 })
  d.pouch = { B.o_tin }
  steps(d, 59)
  ck(not d.done and d.oil > 0, "oil left")
  ck(d:LightRadius() < d.lo.light, "the light shrinks in the last 15 s")
  steps(d, 2)
  res = d.result
  ck(d.done and res.kind == "out" and not res.clean and res.koFactor == 1, "lantern out")
  ck(res.glim == 5 and res.line:find("gutters out", 1, true), "lantern out banks the pouch in full")

  -- knocked out: half the pouch, all of the Lockbox and the cart-sent ore
  d = haul({ paws = 1 })
  ck(d:Hurt("test") and d.done, "0 paws: knocked out")
  res = d.result
  ck(res.kind == "ko" and res.ko and res.koFactor == 0.5, "a knockout")
  want = math.floor(pouchV * 0.5 + safeV + recordBonus(0, 20) + 1e-6)
  ck(res.glim == want, "knockout glimmer " .. res.glim .. " vs " .. want)
  ck(res.ore.iron == 2 and res.ore.tin == 1 and (res.ore.copper or 0) == 1, "half the pouch (every other block) and all cart ore")
  ck(res.gems.g_malachite == 1 and res.line:find("kobolds of Fargodeep", 1, true), "the Lockbox is kept; the kobolds drag it out")

  -- Ninth Life: once a dive, a knockout leaves 1 paw
  d = haul({ paws = 1, ninth = true })
  ck(d:Hurt("test") and not d.done and d.paws == 1, "Ninth Life saves the cat")
  ck(not d:Hurt("test"), "1.5 s of safety after a paw")
  steps(d, 31)
  ck(d:Hurt("test") and d.done and d.result.kind == "ko", "only once a dive")

  -- the logout force-bank
  d = haul({})
  res = d:ForceBank()
  ck(res.kind == "logout" and res.koFactor == 1 and not res.clean, "a healthy logout banks the pouch in full")
  d = haul({ paws = 3 })
  d:Hurt("test")
  steps(d, 100)   -- 5 s later
  res = d:ForceBank()
  ck(res.ko and res.koFactor == 0.5, "a paw lost in the last 10 s: half the pouch")
  d = haul({ paws = 3 })
  d:Hurt("test")
  d.oil = 1000
  steps(d, 220)   -- 11 s later
  res = d:ForceBank()
  ck(not res.ko and res.koFactor == 1, "a paw lost 11 s ago: full pouch")
  d = haul({ paws = 1, ninth = true })
  res = d:ForceBank()
  ck(res.ko and res.koFactor == 0.5 and d.paws == 1 and not d.ninthUsed, "on 1 paw: half the pouch; Ninth Life isn't used")

  -- through the cat: start, dig, Head Up banks into the trade state once
  local st = T:DeepdelveState()
  local g0, dives0 = st.glim, st.dives
  local dv = T:DeepdelveStart()
  ck(TapCatForever.ddDive == dv and st.dives == dives0 + 1, "a dive starts and counts")
  ck(T:DeepdelveStart() == dv, "a running dive is given back")
  steps(dv, 20)
  dv:SetCell(1, 8, B.o_copper)
  dv:Click(8, 1, true)
  steps(dv, 60)
  dv:Release()
  res = dv:HeadUp()
  ck(res.banked and st.glim == g0 + res.glim and st.lifeGlim >= res.glim and st.runGlim >= res.glim, "banked into the cat")
  ck(st.rec == res.deep and st.runRec == res.deep and st.stats.dives == 1 and st.stats.blocks == res.blocks, "records and stats")
  ck(T.ddReport and T.ddReport.result == res and T.ddReport.glim == res.glim, "the Dive Report")
  ck(T:DeepdelveBank(res) == nil and st.glim == g0 + res.glim, "banked once")
  ck(st.bestRate == 0 and #st.pg.best == 0, "a short dive sets no best rate")
  -- a seed from the cat and its dive count: a new mine each dive, the same for the same count
  ck(dv.seed == PG.Hash(T.db.class, st.dives), "seeded by cat and dive count")

  -- a 90 s dive sets the best rate
  local dv2 = T:DeepdelveStart()
  ck(dv2 ~= dv and dv2.seed ~= dv.seed, "a new mine")
  dv2.lo.oil = 1000; dv2.oil = 1000
  steps(dv2, 20 + 20 * 95)
  dv2.pouch = { B.o_copper, B.o_tin }
  res = dv2:HeadUp()
  ck(res.runSecs >= 90 and st.bestRate > 0 and near(st.bestRate, res.rate, 1e-6), "best rate from a long dive")
  ck(near(res.rate, res.haulBase * dv2.lo.mult / math.max(2, res.runSecs / 60), 1e-9), "rate: haul per running minute (2 at least)")

  -- the logout handler banks the running dive
  local dv3 = T:DeepdelveStart()
  steps(dv3, 25)
  local before = st.glim
  local h = DD.logoutFrame:GetScript("OnEvent")
  h(DD.logoutFrame, "PLAYER_LOGOUT")
  ck(dv3.done and dv3.result.kind == "logout" and st.glim == before + dv3.result.glim, "PLAYER_LOGOUT banks the dive")
  ck(T:DeepdelveForceBank() == nil, "nothing left to bank")

  -- a dive banks into its own cat even when another cat's trade is in focus
  local other
  for _, cl in ipairs(T.CLASSES) do if cl.key ~= T.db.class then other = cl.key; break end end
  local dv4 = T:DeepdelveStart()
  steps(dv4, 25)
  dv4.class = other
  local mine, theirs = st.glim, T:DeepdelveState(other).glim
  res = dv4:HeadUp()
  ck(st.glim == mine and T:DeepdelveState(other).glim == theirs + res.glim, "banked into the dive's own cat")

  -- the dive pauses: no oil, no movement
  local pz = dive(33, {})
  pz:Pause(true)
  local oil, t = pz.oil, pz.t
  steps(pz, 40)
  ck(pz.oil == oil and pz.t == t and not pz:Click(8, 1, true), "paused: the clock and the cat stop")
  pz:Pause(false)
  steps(pz, 20)
  ck(pz.oil < oil, "resumed")
  -- a release missed outside the playfield stops the swing on the next tick
  local hc = dive(34, { power = 0.1 })
  hc:SetCell(1, 8, B.stone)
  local down = true
  hc.holdCheck = function() return down end
  hc:Click(8, 1, true)
  steps(hc, 4)
  down = false
  hc:Step(0.05)
  ck(not hc.holding, "the hold re-check releases")
  -- the fixed clock: at most 4 ticks for one long frame
  local fc = dive(35, {})
  local t0 = fc.t
  ck(fc:Advance(1.0) == 4 and near(fc.t - t0, 0.2, 1e-9), "4 ticks at most a frame")
  ck(fc:Advance(0.03) == 0 and fc:Advance(0.03) == 1, "time carries between frames")
''', "endings")


def _save(seed, load_addon):
    lua = load_addon()
    _run(lua, r'''
  -- a fresh cat gets the defaults
  local st = T:DeepdelveState()
  ck(st.v == 1 and st.glim == 0 and st.rec == 0 and st.up.pick == 0 and st.strata.stones == 0, "defaults")
  ck(type(st.pg) == "table" and type(st.cab) == "table" and #st.kit == 3 and st.stats.geodes[4] == 0, "default tables")
  ck(type(T:DeepdelveAccount().biomeFirst) == "table", "account defaults")
  -- broken types are repaired, junk cleaned
  local s = T:ProfState()
  s.dd = { glim = "abc", lifeGlim = -4, up = { pick = "7", junk = 3, oil = 99 }, lifts = { [3] = true, [20] = true, x = true, [4] = 1 },
           strata = 5, stats = { geodes = "no", blocks = "12" }, rec = -5, runRec = 30, maps = { 1, {}, { tier = "tattered", seed = 5, pieces = 2, b = 2 }, "x" }, kit = { 5, "lunch" },
           heat = 50, geo = { best = { a = "x", rough = 3, b = 4 } } }
  st = T:DeepdelveState()
  ck(st.glim == 0 and st.lifeGlim == 0 and st.up.pick == 7 and st.up.junk == nil and st.up.oil == 15, "numbers and levels")
  ck(st.lifts[3] == true and st.lifts[20] == nil and st.lifts.x == nil and st.lifts[4] == nil, "lifts")
  ck(type(st.strata) == "table" and st.strata.n == 0 and type(st.stats.geodes) == "table" and st.stats.blocks == 12, "tables")
  ck(st.rec == 30 and st.runRec == 30 and #st.maps == 1 and #st.kit == 1 and st.heat == 10, "records, maps, kit, heat")
  ck(st.geo.best.a == nil and st.geo.best.rough == 3 and st.geo.best.b == nil and st.up.ladder == 0, "geode bests (a geode tier's only) and missing levels")
  -- merging two cats' trades (old split saves): records max, Glimmer added, collections joined
  local a, b = DD.Defaults(), DD.Defaults()
  a.glim, a.lifeGlim, a.rec, a.cab.c_rosequartz = 100, 500, 60, true
  a.up.pick, b.up.pick, b.up.oil = 5, 3, 2
  b.glim, b.lifeGlim, b.rec, b.cab.c_topaz = 50, 70, 20, true
  a.strata.stones, a.strata.perks.deep = 4, 2
  local src, dst = { dd = a }, { dd = b }
  PG.MergeGames(src, dst)
  ck(b.glim == 150 and b.lifeGlim == 570 and b.rec == 60 and b.cab.c_rosequartz and b.cab.c_topaz, "merge: sums, max, union")
  ck(b.up.pick == 5 and b.up.oil == 2 and b.strata.stones == 4 and b.strata.pts == 4 - 3, "merge: levels, stones, points")

  -- upgrade costs: base x growth ^ L at two significant figures, capped
  ck(DD.UpgradeCost("pick", 0) == 40 and DD.UpgradeCost("pick", 1) == 58 and DD.UpgradeCost("pick", 60) == nil, "pick costs (40 x 1.45 ^ L since M8's sim)")
  ck(DD.UpgradeCost("oil", 3) == DD.Round2(15 * 1.75 ^ 3) and DD.Round2(1234567) == 1200000, "rounding")
  ck(DD.UpgradeName("pick", 4) == "Bronze Pickaxe" and DD.UpgradeName("pick", 3) == "Copper Pickaxe", "pick tiers")
  s.dd = nil
  st = T:DeepdelveState()
  ck(T:DeepdelveUpgradeOpen("pick") and not T:DeepdelveUpgradeOpen("cart") and not T:DeepdelveUpgradeOpen("ear"), "record gates")
  ck(not T:DeepdelveBuy("pick"), "no Glimmer, no buy")
  st.glim = 100
  ck(T:DeepdelveBuy("pick") and st.glim == 60 and st.up.pick == 1, "a buy")
  st.runRec = 12
  ck(T:DeepdelveUpgradeOpen("cart") and not T:DeepdelveUpgradeOpen("fur"), "the Copper record opens the Mine Cart")
  -- the loadout follows the levels
  st.up.oil, st.up.wick, st.up.pouch, st.up.ladder, st.up.fur, st.up.paws, st.up.luck = 2, 2, 3, 1, 2, 5, 1
  st.strata.stones, st.strata.perks.deep, st.strata.perks.ninth = 2, 1, 1
  local lo = T:DeepdelveLoadout()
  ck(lo.oil == 124 and lo.light == 3 and lo.pouch == 54 and lo.ladders == 3 and lo.paws == 5, "loadout numbers")
  ck(T:DeepdelveLoadout(1, { rope = true }).fallAt == 9 and T:DeepdelveLoadout(1, {}).fallAt == 6, "soft paws and rope ladders add up")
  ck(lo.fallAt == 6 and lo.ninth and near(lo.swing, 0.4 * 0.96 ^ 5) and near(lo.power, 1.17), "soft paws, ninth life, swing, pick")
  ck(near(lo.mult, 1.1 * 1.1), "Lucky Paw x Strata Stones")
  -- lifts: 250 x 5 ^ (b - 1), the record first
  ck(DD.LiftCost(2) == 1250 and DD.LiftCost(6) == 781250 and DD.LiftCost(9) == 250 * 5 ^ 8, "lift costs")
  st.glim = 1e6
  ck(not T:DeepdelveBuyLift(3) and T:DeepdelveBuyLift(2) and st.lifts[2], "a lift needs the record")
  ck(not T:DeepdelveBuyLift(2), "bought once")
  local dv = T:DeepdelveStart({ start = 2 })
  ck(dv.cat.r == 12 and dv.cat.c == 0 and dv.ride == 2 and dv.intro == 1.5, "a dive from the lift stop")
  dv:Step(1.5)
  ck(dv.intro == 0 and dv.oil == dv.oilMax, "the cage ride costs no oil")
  dv:HeadUp()
  ck(T:DeepdelveStart({ start = 4 }).cat.r == 0, "an unbought stop starts on the surface")
  T.ddDive:HeadUp()
  -- a lift stop's own rows pay no depth Glimmer: Start then Head Up is no farm
  local g0 = st.glim
  for _ = 1, 5 do
    local dz = T:DeepdelveStart({ start = 2 })
    local rz = dz:HeadUp()   -- during the cage ride
    ck(rz.glim == 0 and rz.pouchPart == 0 and not rz.clean and rz.startRow == 12, "leaving in the cage pays nothing")
  end
  local dz = T:DeepdelveStart({ start = 2 })
  dz:Step(1.5)
  local rz = dz:HeadUp()
  ck(rz.glim == 0 and rz.pouchPart == 0 and rz.record == 0, "Head Up at the stop pays nothing: " .. rz.glim)
  ck(st.glim == g0, "no Glimmer from ten empty dives")
  dz = T:DeepdelveStart({ start = 2 })
  dz:Step(1.5)
  dz:Teleport(18, 1)
  rz = dz:HeadUp()
  ck(rz.pouchPart == N.DEPTH_GLIM * 6 and rz.deep == 18, "depth pays for the 6 rows below the stop: " .. rz.pouchPart)
  ck(rz.record == 6 * DD.BIOMES[2].v and st.runRec == 18, "the record still pays for new rows")
  -- a stop kept past this run's record (Lift Pass after a Deep Strata): the cage ride pays no record
  local keptRec = st.runRec
  st.lifts[4], st.runRec = true, 0
  dz = T:DeepdelveStart({ start = 4 })
  dz:Step(1.5)
  rz = dz:HeadUp()
  ck(rz.startRow == DD.BIOMES[4].top and rz.record == 0 and rz.glim == 0, "no record for rows the cage passed: " .. rz.glim)
  dz = T:DeepdelveStart({ start = 4 })
  dz:Step(1.5)
  dz:Teleport(DD.BIOMES[4].top + 3, 1)
  rz = dz:HeadUp()
  ck(rz.record == 3 * DD.BIOMES[4].v, "only the rows dug below a kept stop: " .. rz.record)
  st.lifts[4], st.runRec = nil, math.max(keptRec, st.runRec)

  -- the hover line
  local d = dive(41, {})
  d:SetCell(1, 8, B.o_copper)
  ck(d:Describe(1, 8) == "Copper Ore: 3 hits, 2 Glimmer", "hover: " .. d:Describe(1, 8))
  ck(d:Describe(200, 8) == "Darkness", "darkness")
  d:SetCell(1, 9, B.gravel)
  ck(d:Describe(1, 9):find("Loose", 1, true), "loose gravel")
  d:SetCell(1, 10, 0)
  d.carts[idx(1, 10)] = 1
  ck(d:Describe(1, 10) == "Mine cart. Buy the Mine Cart upgrade to send ore up from here.", "cart, none bought: " .. d:Describe(1, 10))
  d.trips = 2   -- (trips without the upgrade never happen; the hover line goes by the upgrade)
  ck(d:Describe(1, 10) == "Mine cart. Buy the Mine Cart upgrade to send ore up from here.", "cart, none bought, trips: " .. d:Describe(1, 10))
  d.lo.cart = 2
  ck(d:Describe(1, 10) == "Mine cart: click it to send your pouch up (2 trips left).", "cart: " .. d:Describe(1, 10))
  d.trips = 1
  ck(d:Describe(1, 10):find("(1 trip left)", 1, true), "one trip")
  d.trips = 0
  ck(d:Describe(1, 10) == "Mine cart. Your cat has used all its cart trips this dive.", "cart bought, trips used: " .. d:Describe(1, 10))

  -- test boosts: each runs without an error, with and without a dive
  T.db.ui.testMode = true
  local printed = {}
  local rp = T.Print
  T.Print = function(self, m, ...) printed[#printed + 1] = tostring(m) end
  for _, bt in ipairs(DD.BOOSTS) do ck(not bt[2]:find("!", 1, true), "boost label") ; T:TestBoost(bt[1]) end
  T:DeepdelveStart()
  steps(T.ddDive, 20)
  local r0 = T.ddDive:Biome()
  for _, bt in ipairs(DD.BOOSTS) do if bt[1] ~= "dd_fresh" then ck(T:TestBoost(bt[1]), "boost " .. bt[1]) end end
  st = T:DeepdelveState()
  ck(st.glim >= 1e6 and st.up.pick == 60 and st.lifts[DD.LIFT_OPEN] and st.runRec >= DD.BIOMES[DD.LIFT_OPEN].top, "Glimmer, max upgrades, lifts")
  ck(DD.LIFT_OPEN == 9 and DD.LAST_OPEN == 10 and st.lifts[9] and T:DeepdelveCanStartAt(9) and not T:DeepdelveCanStartAt(10), "lift stops down to the Molten Core, none in Ragnaros's chamber")
  ck(T.ddDive:Biome() == r0 + 1 and T.ddDive.ladders >= 10, "the dive boosts")
  T:TestBoost("dd_fresh")
  st = T:DeepdelveState()
  ck(st.glim == 0 and st.up.pick == 0 and T.ddDive == nil, "a fresh start")
  -- a chosen seed: the same mine again (test mode), and its seed for a report
  ck(T:DeepdelveSeedCommand("") == nil, "no dive yet")
  local r1 = T:DeepdelveReplay(777)
  local ref = DD.NewDive(777, {})
  local same = r1 and r1.seed == 777
  for r = 1, 60 do for col = 1, 15 do if r1:Cell(r, col) ~= ref:Cell(r, col) then same = false end end end
  ck(same, "the replayed mine is the seed's mine")
  r1.pouch = { B.o_copper }
  ck(T:DeepdelveSeedCommand("") == 777, "the seed of this dive")
  local r2 = T:DeepdelveSeedCommand("4242 2")
  ck(r2 and r2.seed == 4242 and r2.cat.r == 0 and r1.done and T.ddDive == r2, "ddseed plays that mine (no lift bought: the surface)")
  ck(T:DeepdelveState().glim == 0, "the dropped dive banks nothing")
  ck(T:TestBoost("dd_replay") and T.ddDive.seed == 4242 and T.ddDive ~= r2 and r2.done, "the replay boost")
  T:TestBoost("dd_silver")
  local r3 = T:DeepdelveSeedCommand("  31337   4 ")
  ck(r3 and r3.seed == 31337 and r3.ride == 4, "a seed from a lift stop")
  ck(T:DeepdelveSeedCommand("abc") == 31337, "a word just shows the seed")
  DD.WrapSlash()
  SlashCmdList.TAPCATFOREVER("ddseed 55")
  ck(T.ddDive.seed == 55, "/tcf ddseed 55")
  T.db.ui.testMode = false
  local nPrinted = #printed
  ck(T:DeepdelveSeedCommand("99") == 55 and T.ddDive.seed == 55, "outside test mode a number just shows the seed")
  ck(#printed == nPrinted + 1 and printed[#printed]:find("seed is 55", 1, true) and not printed[#printed]:lower():find("test mode", 1, true),
    "and says nothing of test mode: " .. tostring(printed[#printed]))
  ck(T:DeepdelveReplay(99) == nil, "replay needs test mode")
  SlashCmdList.TAPCATFOREVER("ddseed")
  T.db.ui.testMode = true
  T.ddDive:HeadUp()
  T.Print = rp
  for _, m in ipairs(printed) do ck(not m:find("failed", 1, true), m) end
  ck(T.TEST_DAY_RESETS.deepdelve ~= nil, "a New day reset")
  local seenKeys = {}
  for _, bt in ipairs(T.TEST_BOOSTS) do ck(not seenKeys[bt.key], "unique boost key " .. bt.key); seenKeys[bt.key] = true end
''', "save")


def _text():
    bad = []
    for fn in ("Deepdelve.lua", "DeepdelveData.lua"):
        src = open(os.path.join(ROOT, fn), encoding="utf-8").read()
        for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', src):
            s = m.group(1)
            if "—" in s or ("!" in s and " " in s and not s.startswith("^")):
                bad.append("%s: %s" % (fn, s))
        if "—" in src:
            bad.append(fn + ": an em dash")
    if bad:
        raise AssertionError("deepdelve text: " + "; ".join(bad))

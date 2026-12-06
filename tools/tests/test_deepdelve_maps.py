# Deepdelve treasure maps, Bloodsail caches and buried chests (1.8.0 flagship mini-game), milestone M6
# (design 4.2, 5.4, 6.4, 8.1 and 8.4 section 7).
# 1 Map pieces and the hooks: a hand-cast Message in a Bottle gives a piece, the fishing buddy's and one
#   caught up into a bag don't; a whole work order (15%, forced here) and a Treasure Bag chest (its kind's
#   chance, forced) give pieces, a chest that came out of a cache doesn't; at most 4 pieces a day per account
#   (two cats share them, the fifth says the case is full); the notice board's free Tattered piece once a day
#   per account and inside the 4; a piece joins an unfinished map of its tier, else starts one (5 at most),
#   else joins the fullest unfinished map of the same or a lower tier (a Tattered piece never finishes an
#   Ancient map), and a case of 5 whole maps takes no more; the tier roll follows the cat's record and
#   never gives a held-back tier; only a whole map can be pinned or taken on a dive.
# 2 Hints: the same map always points to the same cell; 1 piece names the biome, 2 give 12 rows (holding
#   the cache) and the side, 3 an X on the exact row within a column; the dowsing band and the gauge band.
# 3 In a dive: a pinned map places its cache in the same cell in any dive (an unpinned one places none);
#   the lock takes 6 swings whatever the pickaxe; 40v Glimmer goes into the Lockbox and survives a knockout;
#   the dowsing meter reads only inside the band and heats up closer; the Dowsing Sprig (3 uses, 12 s, a
#   Herbalism cat with a pinned map) twitches on the row or column; Flash Powder (a Dive Kit slot, 2 puffs,
#   1 of the cat's cheapest potions each, never a fortitude elixir) shows the heat of 3 x 3 cells; a blast opens a cache; buried chests in about half the open biomes, with
#   20v Glimmer, a candle and 1 in 4 for a piece; a Fishing Hook cast lands a bottle 1 time in 40; a logout
#   banks a dug cache.
# 4 Cache rewards by tier: Trade Gold outside the day's cap (Renown once), the chest inside the account's
#   weekly caps, rare finds of the cat's own family on top of the day's cap, Map Fragments (+1 with 30% of
#   the oil), TapCoins inside the account's 40 a day, the map gone and paid once; five Pirate King caches walk
#   the trail to the Bloodsail Parrot and the title; 10 / 25 / 45 / 70 fragments give the Treasure Hunter set
#   per cat; automation never digs a cache; the cache's Trade Gold is in the chat line and on the report.
# 5 Save: junk maps cleaned, at most 2 pins, fragments and the trail repaired, an old save loads, merging two
#   cats keeps both cats' maps (5 at most) and adds the fragments.
# Also: the Maps tab (full and compact), the notice board on the Hub, the pinned line, the dowsing row under
# the paws (off the playfield) and the map tools in the kit row, reading a map (the dive waits), the gauge's
# bands, the X in the mine, the cache's events, the Dive Report's lines (a full report keeps its lines),
# test boosts, the art and plain player-facing text.
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")


def check(seed, load_addon):
    _pieces(seed, load_addon)
    _hints(seed, load_addon)
    _dive(seed, load_addon)
    _rewards(seed, load_addon)
    _save(seed, load_addon)
    _ui(seed, load_addon)
    _art()
    _text()
    print("deepdelve maps section (map pieces and their hooks, daily and account caps, the notice board, hints, "
          "caches placed by pinned maps, the lock, dowsing, the Sprig and Flash Powder, buried chests, bottles, "
          "cache rewards by tier, the Pirate King's trail, the Treasure Hunter set, save state, the Maps tab, the "
          "dowsing row and map tools, reading a map, the report, boosts, art, plain text): all checks passed")


PRELUDE = r'''
  local T = TapCatForever
  local DD, PG, N = T.DD, T.PG, T.DD.N
  local B, BLOCKS = DD.B, DD.BLOCKS
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function near(a, b, eps) return math.abs((a or 0) - (b or 0)) <= (eps or 1e-6) * math.max(1, math.abs(b or 0)) end
  local function steps(d, n) for _ = 1, n do d:Step(0.05) end end
  _now = 1900000000 - 1900000000 % 86400 + 3600
  time = function() return _now end
  GetServerTime = function() return _now end
  local said = {}
  T.Print = function(self, m) said[#said + 1] = tostring(m) end
  T.db.ui = T.db.ui or {}; T.db.ui.testMode = true
  table.insert(DD.INIT_HOOKS, function(d) if not CREATURES then d.SpawnMob = function() end; d.MobsTick = function() end end end)
  local function cat(class) T.db.class = class; T.tradeClass = nil end
  local function lastSaid() return said[#said] or "" end
  local function resetDay() T:TestBoost("dd_rewards_day") end
  -- a whole map of a tier for the cat you play (no daily limit)
  local function giveMap(tier, pieces, pin)
    local st = T:DeepdelveState()
    st.mapN = st.mapN + 1
    local t = DD.MAP_TIER_BY_KEY[tier]
    local m = { tier = tier, pieces = pieces or 3, seed = PG.Hash("test", tier, st.mapN), b = t.biomes[1] }
    st.maps[#st.maps + 1] = m
    if pin then m.pin = true end
    return m
  end
  -- digs the cell (r, c) from the cell above it: the cat stands there, then swings until it breaks
  local function dig(d, r, c)
    d:SetCell(r - 1, c, 0); d:SetCell(r - 2, c, B.stone)
    d:Teleport(r - 1, c)
    d.intro = 0
    d:Click(c, r, true)
    for _ = 1, 400 do
      d:Step(0.05)
      if d:Cell(r, c) == 0 or d.done then break end
    end
    d:Release()
  end
'''


def _run(lua, body, what):
    r = lua.execute(PRELUDE + body + "\n  return table.concat(fails, '; ')")
    if r:
        raise AssertionError("deepdelve maps %s: %s" % (what, r))


def _pieces(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  cat("WARRIOR")
  local st = T:DeepdelveState()
  -- a Message in a Bottle you reel in yourself: a piece; the buddy's and a bagged one: none
  T.AwardChest = function() end
  local odds = T.FISH_ODDS
  odds.pinchy, odds.treasure, odds.buddyPinchy, odds.buddyTreasure = 0, 1, 0, 1
  local name, kind = T:CatchFish(false)
  ck(kind == "treasure" and #st.maps == 1 and st.maps[1].pieces == 1 and st.maps[1].tier == "tattered", "a hand-cast bottle gives a piece: " .. tostring(kind) .. " " .. #st.maps)
  ck(lastSaid():find("Message in a Bottle", 1, true) and lastSaid():find("1 of 3", 1, true), "the chat line names the bottle: " .. lastSaid())
  T:CatchFish(true)
  T:CatchFish(false, {})
  ck(st.maps[1].pieces == 1 and T:DeepdelvePiecesLeft() == 3, "the buddy's bottles give no piece")
  odds.treasure, odds.buddyTreasure = 0.011, 0.0015
  -- a whole work order: 15% (forced to 100% here); a part delivery: none
  local craft = T:CraftProf()
  local list = T:WorkOrders(craft)
  local s = T:ProfState()
  s.mats.copper = 10
  list[#list + 1] = { id = 4242, kind = "mat", key = "copper", n = 4, gold = 100, rep = 1, expires = _now + 9999 }
  N.ORDER_PIECE = 1
  s.mats.copper = 2
  local ok, how = T:FillOrder(4242, craft)
  ck(ok and how == "partial" and st.maps[1].pieces == 1, "a part delivery gives no piece")
  s.mats.copper = 10
  ok, how = T:FillOrder(4242, craft)
  ck(ok == true and how == nil and st.maps[1].pieces == 2, "a whole order gives a piece: " .. tostring(st.maps[1].pieces))
  N.ORDER_PIECE = 0.15
  -- a Treasure Bag chest opened: its kind's chance (forced); a chest from a cache never
  T.AwardChest = nil
  local oldAward = T.AwardChest
  DD.CHEST_PIECE.strong = 1
  T:AddChests("strong", 1)
  T:OpenChest("strong", true)
  ck(st.maps[1].pieces == 3, "an opened Strongbox gives a piece: " .. st.maps[1].pieces)
  local acc = T:DeepdelveAccount()
  acc.cacheChests.strong = 1
  T:AddChests("strong", 1)
  local before = 4 - T:DeepdelvePiecesLeft()
  T:OpenChest("strong", true)
  ck(4 - T:DeepdelvePiecesLeft() == before and acc.cacheChests.strong == nil, "a chest from a cache gives no piece")
  -- the day's 4: the fourth comes, the fifth doesn't
  ck(T:DeepdelvePiecesLeft() == 1, "three pieces so far: " .. T:DeepdelvePiecesLeft())
  ck(T:DeepdelveAddMapPiece("tattered", "test") ~= nil, "the fourth piece")
  local m, why = T:DeepdelveAddMapPiece("tattered", "test")
  ck(m == nil and why == "cap" and lastSaid():find("Your map case is full for today.", 1, true), "the fifth piece is not given: " .. tostring(why))
  T:AddChests("strong", 1)
  local pieces = 0
  for _, x in ipairs(st.maps) do pieces = pieces + x.pieces end
  T:OpenChest("strong", true)
  local after = 0
  for _, x in ipairs(st.maps) do after = after + x.pieces end
  ck(after == pieces, "a chest past the day's 4 gives none")
  DD.CHEST_PIECE.strong = 0.10
  -- two cats share the 4, and the notice board's piece once per account
  cat("MAGE")
  ck(T:DeepdelvePiecesLeft() == 0 and not T:DeepdelveBoardReady(), "a second cat shares the day's pieces")
  _now = _now + 86400
  ck(T:DeepdelveBoardReady(), "a new day: the board has a piece")
  local bm = T:DeepdelveBoardPiece()
  ck(bm and bm.tier == "tattered" and T:DeepdelveState().maps[1] == bm, "the Mage takes the board's piece")
  cat("WARRIOR")
  local ready, bwhy = T:DeepdelveBoardReady()
  ck(not ready and bwhy == "taken" and T:DeepdelveBoardPiece() == nil, "the board's piece is once per account")
  ck(T:DeepdelvePiecesLeft() == 3, "the board's piece counts toward the 4")
  -- where a piece goes: an unfinished map of its tier, a new map, then the fullest unfinished map
  st.maps = {}
  resetDay()
  local a = T:DeepdelveAddMapPiece("tattered", "test")
  local b = T:DeepdelveAddMapPiece("tattered", "test")
  ck(a == b and a.pieces == 2 and #st.maps == 1, "a piece joins its tier's unfinished map")
  st.mapN = 0
  st.rec = 200
  st.maps = {}
  for i = 1, 5 do st.maps[i] = { tier = (i <= 4) and "tattered" or "old", pieces = (i == 5) and 2 or 3, seed = 900 + i, b = (i <= 4) and 2 or 4 } end
  resetDay()
  local j = T:DeepdelveAddMapPiece("ancient", "test")
  ck(j == st.maps[5] and j.pieces == 3 and #st.maps == 5, "a full case: the piece joins the fullest unfinished map of a lower tier")
  local none, fwhy = T:DeepdelveAddMapPiece("tattered", "test")
  ck(none == nil and fwhy == "full" and lastSaid():find("5 whole maps", 1, true), "5 whole maps take no more pieces: " .. tostring(fwhy) .. " " .. lastSaid())
  -- a lower-tier piece never finishes a better map
  resetDay()
  st.maps[5] = { tier = "ancient", pieces = 2, seed = 999, b = 6 }
  local low, lwhy = T:DeepdelveAddMapPiece("tattered", "test")
  ck(low == nil and lwhy == "full" and st.maps[5].pieces == 2 and lastSaid():find("takes a Tattered Map piece", 1, true), "a Tattered piece leaves an Ancient map alone: " .. lastSaid())
  ck(T:DeepdelveAddMapPiece("ancient", "test") == st.maps[5] and st.maps[5].pieces == 3, "an Ancient piece finishes it")
  -- only a whole map is pinned
  st.maps[5] = { tier = "old", pieces = 2, seed = 998, b = 4 }
  local okp, pwhy = T:DeepdelvePin(998)
  ck(not okp and pwhy == "partial" and not st.maps[5].pin, "a map with 2 pieces can't be pinned: " .. tostring(pwhy))
  st.maps[5].pin = true
  ck(#T:DeepdelvePinned() == 0, "a partial map's pin is ignored")
  ck(#DD.FillLoadout({ maps = { { tier = "old", seed = 998, pieces = 2, b = 4 }, { tier = "old", seed = 997, pieces = 1, b = 4 } } }).maps == 0,
    "a dive takes no partial map")
  ck(T:DeepdelvePin(901) and st.maps[1].pin and #T:DeepdelvePinned() == 1, "a whole map pins")
  st.maps[1].pin, st.maps[5].pin = nil, nil
  -- the tier roll: Tattered always, deeper tiers by the record, never a held-back tier
  st.rec = 0
  local rng = PG.NewRNG(7)
  local seen = {}
  for _ = 1, 200 do seen[T:DeepdelveRollMapTier(rng).key] = true end
  ck(seen.tattered and not seen.old and not seen.ancient and not seen.pirate, "a new cat rolls Tattered pieces only")
  st.rec = 400
  seen = {}
  for _ = 1, 400 do seen[T:DeepdelveRollMapTier(rng).key] = true end
  ck(seen.tattered and seen.old and seen.ancient and seen.pirate, "(M7) the Pirate King's tier with its biomes")
  ck(DD.MapTierFor(9).key == "pirate" and DD.MapTierFor(7).key == "ancient" and DD.MapTierFor(3).key == "tattered" and DD.MapTierFor(5).key == "old", "a biome's own tier")
  -- automation never finds a map
  PG.inIdle = true
  ck(T:DeepdelveAddMapPiece("tattered", "test") == nil, "the drills find no maps")
  PG.inIdle = false
''', "pieces")


def _hints(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  cat("WARRIOR")
  for s = 1, 60 do
    local tier = DD.MAP_TIERS[1 + s % 3]
    local m = { tier = tier.key, seed = PG.Hash("hint", s), b = tier.biomes[1 + s % 2], pieces = 1 }
    local a, b = DD.MapSpot(m), DD.MapSpot(m)
    local bio = DD.BIOMES[a.b]
    ck(a.r == b.r and a.c == b.c and a.xc == b.xc, "the same map, the same spot")
    ck(a.r > bio.top and a.r < bio.bottom and a.c >= 1 and a.c < DD.W, "the spot is inside its biome: " .. a.r)
    ck(a.lo <= a.r and a.hi >= a.r and a.hi - a.lo == N.MAP_BAND and a.lo >= bio.top and a.hi <= bio.bottom, "the band holds the cache")
    ck(math.abs(a.xc - a.c) <= 1, "the X is within a column")
    ck((a.side == "left") == (a.c <= 7), "the side")
    local lo, hi = DD.MapBand(m)
    ck(lo == bio.top and hi == bio.bottom, "1 piece: the biome")
    ck(DD.MapHint(m):find(bio.name:gsub("^The ", "the "), 1, true), "1 piece names the biome")
    m.pieces = 2
    lo, hi = DD.MapBand(m)
    ck(lo == a.lo and hi == a.hi and DD.MapHint(m):find(a.side .. " side", 1, true), "2 pieces: 12 rows and the side")
    m.pieces = 3
    lo, hi = DD.MapBand(m)
    ck(lo == a.r and hi == a.r and DD.MapHint(m):find("X marks the spot: " .. a.r .. " yards", 1, true), "3 pieces: an X on the row")
    local dlo, dhi = DD.DowseBand(m)
    ck(dlo == a.lo - N.DOWSE_SLACK and dhi == a.hi + N.DOWSE_SLACK, "the dowsing band with 3 pieces, a few rows to spare")
  end
  ck(DD.HeatWord(0) == "Cold" and DD.HeatWord(0.5) == "Warm" and DD.HeatWord(0.95) == "Burning hot", "heat words")
  -- a pinned cache above the lift stop picked for the dive (the dive starts below it)
  local st = T:DeepdelveState()
  local tm = giveMap("tattered", 3, true)
  local om = giveMap("old", 3, true)
  local ospot = DD.MapSpot(om)
  ck(#T:DeepdelveMapsAbove(1) == 0, "the surface is above every cache")
  local a4 = T:DeepdelveMapsAbove(4)
  ck(#a4 == 1 and a4[1] == tm, "a stop in Silver Stream Mine is below the Tattered cache only")
  ck(#T:DeepdelveMapsAbove(6) == 2, "the Cauldron's stop is below both")
  ck(#T:DeepdelveMapsAbove(ospot.b) == ((ospot.r < DD.BIOMES[ospot.b].top) and 2 or 1), "the cache's own biome's stop is above its cache")
  ck(#T:DeepdelveMapsAbove(99) == 0 and #T:DeepdelveMapsAbove("x") == 0, "no such stop")
  tm.pin = nil
  ck(#T:DeepdelveMapsAbove(6) == 1, "only pinned maps count")
  st.maps = {}
  -- the treasure line on the Maps tab
  ck(DD.TreasureStatsLine({ stats = {} }):find("not dug up", 1, true), "no treasure yet")
  ck(DD.TreasureStatsLine({ stats = { caches = 1, chests = 2 } }) == "Your cat has dug up 1 Bloodsail Cache and opened 2 buried miners' chests.",
    "the treasure line: " .. DD.TreasureStatsLine({ stats = { caches = 1, chests = 2 } }))
  ck(DD.TreasureStatsLine({ stats = { caches = 3, chests = 1 } }):find("3 Bloodsail Caches and opened 1 buried miner's chest.", 1, true), "singular chest")
  ck(DD.TreasureStatsLine(nil):find("not dug up", 1, true), "a broken save")
''', "hints")


def _dive(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  cat("WARRIOR")
  local st = T:DeepdelveState()
  local herb = false
  T.ProfUnlocked = function(self, p) if p == "herbalism" then return herb end return false end
  local m = giveMap("tattered", 3, true)
  local un = giveMap("old", 3, false)
  local sp = DD.MapSpot(m)
  -- the same cell in two different mines
  local d1 = T:DeepdelveStart({ seed = 11 })
  ck(#d1.maps == 1 and d1.maps[1].seed == m.seed, "only the pinned map goes on the dive")
  local c1 = d1:Cell(sp.r, d1.maps[1].pc)
  ck(BLOCKS[c1].kind == "cache" and BLOCKS[c1].tier == "tattered" and math.abs(d1.maps[1].pc - sp.c) <= 3, "the cache is in its cell: " .. tostring(BLOCKS[c1].key))
  local usp = DD.MapSpot(un)
  ck(BLOCKS[d1:Cell(usp.r, usp.c)].kind ~= "cache", "an unpinned map places no cache")
  ck(d1.sprigN == 0 and d1.flashN == 0, "no Herbalism, no map tools")
  d1.onEnd = nil; d1.done = true; T.ddDive = nil
  local d2 = T:DeepdelveStart({ seed = 9999 })
  local pc = d2.maps[1].pc
  ck(BLOCKS[d2:Cell(sp.r, pc)].kind == "cache", "and in another mine")
  -- the lock: 6 hits whatever the pickaxe
  ck(d2:HitsFor(d2:Cell(sp.r, pc)) == 6, "6 hits")
  d2.lo.power = 1e6
  ck(d2:HitsFor(d2:Cell(sp.r, pc)) == 6, "6 hits with any pickaxe")
  ck(d2:HitsFor(B.stone) == 1, "other rock follows the pick")
  -- dowsing: nothing outside the band, hotter closer
  d2:Teleport(1, 8)
  ck(d2:Dowse() == nil, "no reading outside the band")
  local h0 = d2:HeatAt(sp.lo, sp.c > 7 and 1 or 15)
  local h1 = d2:HeatAt(sp.r - 1, pc)
  ck(h1 > h0 and h1 > 0.9, "hotter closer: " .. h0 .. " " .. h1)
  -- break the lock: 40v Glimmer into the Lockbox
  local ev0 = d2.box.events or 0
  d2:PopEvents()
  dig(d2, sp.r, pc)
  ck(d2:Cell(sp.r, pc) == 0 and #d2.cachesFound == 1 and d2.maps[1].found, "the lock breaks")
  ck(d2.box.events - ev0 == N.CACHE_GLIM * DD.BiomeValue(DD.BiomeIndex(sp.r)), "40v Glimmer in the Lockbox: " .. (d2.box.events - ev0))
  local ev = d2:PopEvents()
  local got, swings = nil, 0
  for _, e in ipairs(ev) do
    if e.kind == "cache" then got = e end
    if e.kind == "hit" and e.r == sp.r and e.c == pc then swings = swings + 1 end
  end
  ck(got and got.map == m.seed and got.tier == "tattered", "the cache event")
  ck(swings == 5, "6 swings with the strongest pick (5 hits, then the lock breaks): " .. swings)
  -- a knockout keeps it
  d2:Finish("ko")
  local res = d2.result
  ck(res.ko and #res.caches == 1 and res.caches[1].seed == m.seed and res.cacheGlim > 0, "a knockout keeps the cache")
  ck(T:DeepdelveMapBySeed(m.seed) == nil and st.frags >= 1, "banked: the map is used up and fragments come")
  -- the Herbalism tools
  herb = true
  local m2 = giveMap("tattered", 3, true)
  local sp2 = DD.MapSpot(m2)
  -- Flash Powder is a kit tool: nothing packed, no powder
  local s = T:ProfState()
  s.mats.p_lion, s.mats.p_fort = 1, 5
  st.kit = {}
  local d0 = T:DeepdelveStart({ seed = 76 })
  ck(d0.sprigN == 3 and d0.flashN == 0, "the sprig comes free, Flash Powder only when packed")
  d0.onEnd = nil; d0.done = true; T.ddDive = nil
  ck(T:DeepdelveToggleKit("flash"), "pack Flash Powder")
  local info = T:DeepdelveKitTool("flash")
  ck(info.uses == 1 and info.key == "p_lion", "one potion that isn't a fortitude elixir: " .. tostring(info.key) .. " " .. info.uses)
  s.mats.p_swift = 3
  info = T:DeepdelveKitTool("flash")
  ck(info.uses == 2 and info.list[1] == "p_lion" and info.list[2] == "p_swift", "the cheapest potions first")
  local d3 = T:DeepdelveStart({ seed = 77 })
  ck(d3.sprigN == 3 and d3.flashN == 2, "a Herbalism cat brings 3 sprigs and 2 Flash Powders")
  d3.intro = 0
  ck(d3:SprigAt(sp2.r, 1) == nil, "the sprig is down at first")
  ck(d3:UseKit("sprig") and d3.sprigN == 2 and d3.sprigT == N.SPRIG_T, "raise the sprig")
  ck(d3:SprigAt(sp2.r, d3.maps[1].pc) == "both" and d3:SprigAt(sp2.r, d3.maps[1].pc == 1 and 2 or 1) == "row", "it twitches on the row")
  local pc2 = d3.maps[1].pc
  ck(d3:SprigAt(sp2.r + 1, pc2) == "col", "and on the column")
  ck(d3:Describe(sp2.r + 1, pc2):find("Dowsing Sprig twitches", 1, true), "the status strip says it twitches")
  steps(d3, 260)
  ck(d3.sprigT == 0 and d3:SprigAt(sp2.r, pc2) == nil, "it drops after 12 seconds")
  ck(d3:Arm("flash") == "flash", "arm Flash Powder")
  d3:Click(pc2, sp2.r)
  ck(d3.flashN == 1 and #d3.flashes == 9, "a 3 x 3 puff: " .. #d3.flashes)
  ck(s.mats.p_lion == 0 and s.mats.p_fort == 5 and s.mats.p_swift == 3, "the puff ground up the Elixir of Lion's Strength")
  local hot = 0
  for _, f in ipairs(d3.flashes) do if f.r == sp2.r and f.c == pc2 then hot = f.heat end end
  ck(hot == 1, "the cache's own cell is burning hot")
  ck(d3:UseKit("flash", sp2.r, pc2) and d3.flashN == 0 and not d3:UseKit("flash", sp2.r, pc2), "2 uses")
  ck(s.mats.p_swift == 2, "the second puff used a Swiftness Potion")
  -- potions sold during the dive: no more powder
  d3.flashN = 1
  s.mats.p_swift = 0
  ck(not d3:UseKit("flash", sp2.r, pc2) and d3.flashN == 0, "no potion in the Bag, no puff")
  st.kit = {}
  -- a blast opens a cache
  d3:Teleport(sp2.r - 3, pc2)
  d3:Blast(sp2.r, pc2, 1, "bomb")
  ck(#d3.cachesFound == 1, "a bomb opens a cache whole")
  d3.onEnd = nil; d3.done = true; T.ddDive = nil
  -- buried miners' chests: about half the open biomes, Glimmer, a candle, 1 in 4 a piece
  local n, plans = 0, 0
  for s = 1, 80 do
    local d = DD.NewDive(s, {})
    plans = plans + #d.chestPlans
    n = n + DD.LAST_OPEN
  end
  ck(plans > n * 0.35 and plans < n * 0.65, "a chest in about half the biomes: " .. plans .. " of " .. n)
  local d4 = DD.NewDive(5, {})
  local p = d4.chestPlans[1]
  if p then
    d4:Cell(p.r, p.c)
    ck(BLOCKS[d4:Cell(p.r, p.c)].kind == "chest", "the chest is laid in its row")
  end
  d4:SetCell(30, 5, DD.CHEST_BLOCK.id)
  local oil, evs = d4.oil, d4.box.events or 0
  ck(d4:HitsFor(DD.CHEST_BLOCK.id) == 3, "a lid takes 3 hits")
  dig(d4, 30, 5)
  ck(d4.chestN == 1 and d4.box.events - evs == N.CHEST_GLIM * DD.BiomeValue(2), "a chest's Glimmer")
  ck(d4.oil > oil - 30 * 0.05 + 7, "and a candle for the lantern")
  local pieces = 0
  for s = 1, 400 do
    local d = DD.NewDive(s, {})
    d:SetCell(20, 4, DD.CHEST_BLOCK.id)
    d:FoundChest(DD.CHEST_BLOCK, 20, 4)
    pieces = pieces + #d.pieces
  end
  ck(pieces > 60 and pieces < 140, "1 chest in 4 holds a piece: " .. pieces)
  -- a Fishing Hook cast: 1 in 40 lands a bottle too
  local bottles = 0
  for s = 1, 800 do
    local d = DD.NewDive(s, { kit = { hook = true, hookFish = 0 } })
    d.liq = { [DD.Idx(1, 8)] = { k = "water" } }
    d.cat.r, d.cat.c = 1, 7
    if d:Cast(1, 8) then bottles = bottles + #d.pieces end
  end
  ck(bottles >= 8 and bottles <= 36, "1 cast in 40 lands a bottle: " .. bottles)
  -- a logout banks a dug cache
  herb = false
  local m3 = giveMap("tattered", 3, true)
  local sp3 = DD.MapSpot(m3)
  local d5 = T:DeepdelveStart({ seed = 5 })
  local pc3
  for _, x in ipairs(d5.maps) do if x.seed == m3.seed then d5:Cell(x.r, x.c); pc3 = x.pc end end
  dig(d5, sp3.r, pc3)
  local frags = st.frags
  T:DeepdelveForceBank()
  ck(T:DeepdelveMapBySeed(m3.seed) == nil and st.frags > frags, "a logout banks the cache")
  -- the cell's line
  local d6 = DD.NewDive(3, {})
  d6:SetCell(2, 8, DD.CACHE_BLOCKS.tattered.id)
  ck(d6:Describe(2, 8):find("Bloodsail Cache", 1, true) and d6:Describe(2, 8):find("6 hits", 1, true), "the cache's line: " .. d6:Describe(2, 8))
  d6:SetCell(40, 8, DD.CACHE_BLOCKS.tattered.id)
  ck(not d6:Describe(40, 8):find("Cache", 1, true), "hidden out of the light")
''', "dive")


def _rewards(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  cat("WARRIOR")
  local st = T:DeepdelveState()
  local s = T:ProfState()
  s.renown = 10
  T.GatherIncome = function(self, fam) return 1000 end
  local hall = T.HallGoldMult and T:HallGoldMult() or 1
  local mon = T.MonumentMult and T:MonumentMult() or 1
  local K = 1000 * 1.2 * hall * mon
  local awarded = {}
  T.AwardChest = function(self, key) awarded[#awarded + 1] = key end
  T.AddTickets = nil
  -- the day's gold, finds and coins used up first: a cache pays on top
  for _ = 1, 40 do T:PGPay("dd", 9999) end
  ck(T:PGPayable("dd", 100) == 0, "the day's gold is used up")
  while T:PGRareLeft("dd") > 0 do T:PGRareGive("dd", 2) end
  for k, t in ipairs(DD.MAP_TIERS) do
    if DD.MapTierOpen(t) then
      local m = giveMap(t.key, 3)
      local l0, frag0 = s.lifetime, st.frags
      local coins0 = T.db.coins
      local got = T:DeepdelveOpenCache({ seed = m.seed, oil = 0.1 })
      ck(got and got.tier == t.key, t.key .. ": paid")
      ck(near(s.lifetime - l0, t.gold * K) and got.secs == t.gold, t.key .. ": Trade Gold outside the cap, Renown once: " .. (s.lifetime - l0))
      ck(#got.finds == t.rare, t.key .. ": rare finds on top of the day's: " .. #got.finds)
      local own = {}
      for _, x in ipairs(T.RARE_FINDS[T:MainProf()] or {}) do own[x.key] = true end
      for _, r in ipairs(got.finds) do ck(own[r.key], t.key .. ": a find of the cat's own family: " .. tostring(r.key)) end
      -- (the Pirate King's maps add the trail's story line after it)
      local line = (t.key == "pirate") and (said[#said - 1] or "") or lastSaid()
      ck(line:find("broke open a Bloodsail Cache", 1, true) and line:find("Trade Gold", 1, true), t.key .. ": the chat line has the gold: " .. line)
      ck(got.frags == t.frags and st.frags - frag0 == t.frags, t.key .. ": fragments")
      ck(got.coins == T.db.coins - coins0 and got.coins <= t.coins, t.key .. ": TapCoins")
      ck(T:DeepdelveMapBySeed(m.seed) == nil and T:DeepdelveOpenCache({ seed = m.seed }) == nil, t.key .. ": the map is used up, paid once")
      ck(awarded[#awarded] == t.chest or got.chest == "pouch", t.key .. ": its chest: " .. tostring(awarded[#awarded]))
    end
  end
  -- 30% of the oil left: one more fragment
  local m = giveMap("tattered", 3)
  ck(T:DeepdelveOpenCache({ seed = m.seed, oil = 0.3 }).frags == 2, "+1 fragment with 30% of the oil")
  -- TapCoins inside the account's 40 a day
  resetDay()
  local paid = 0
  for i = 1, 6 do paid = paid + T:DeepdelveOpenCache({ seed = giveMap("ancient", 3).seed, oil = 0 }).coins end
  ck(paid == 40, "cache TapCoins stay inside the day's 40: " .. paid)
  -- the weekly chest caps: Strongboxes past 2 a week become Pouches; a cache's chests never roll a piece
  local acc = T:DeepdelveAccount()
  -- (the Pirate King's Heroic Cache took one of the week's two bigger chests)
  ck((acc.cacheChests.strong or 0) + (acc.cacheChests.heroic or 0) == 2 and (acc.cacheChests.pouch or 0) >= 1, "the cache's chests are marked: " .. tostring(acc.cacheChests.strong))
  -- automation never digs a cache
  PG.inIdle = true
  local mi = giveMap("tattered", 3)
  ck(T:DeepdelveOpenCache({ seed = mi.seed }) == nil and T:DeepdelveMapBySeed(mi.seed), "the drills open no cache")
  PG.inIdle = false
  -- the Pirate King's trail: the deep halls opened for the test
  local saved = {}
  for _, b in ipairs({ 7, 8, 9 }) do saved[b] = DD.BIOMES[b].later; DD.BIOMES[b].later = nil end
  ck(DD.MapTierOpen("pirate"), "the Pirate King's tier opens with its biomes")
  T.db.titles = {}
  st.pirate = 0
  for i = 1, 5 do
    local pm = giveMap("pirate", 3)
    local got = T:DeepdelveOpenCache({ seed = pm.seed, oil = 0 })
    ck(got.story == i and st.pirate == i, "the trail, step " .. i)
    ck(lastSaid():find(DD.PIRATE_STORY[i][1], 1, true), "the story's chat line " .. i)
  end
  local given = T:DeepdelveTreasureGrant()
  local owned = T:Owned()
  ck(owned.set_thunt_parrot == 1 and T.db.titles[DD.PIRATE_TITLE], "the Bloodsail Parrot and the title")
  ck(T:DeepdelveOpenCache({ seed = giveMap("pirate", 3).seed, oil = 0 }).story == nil and st.pirate == 5, "the trail ends at 5")
  -- a Pirate King's map in a dive places its cache in the Magma Halls or the Molten Core
  local pm = giveMap("pirate", 3, true)
  local d = T:DeepdelveStart({ seed = 3 })
  local psp = DD.MapSpot(pm)
  ck(psp.b == 8 or psp.b == 9, "its biome")
  local pmap
  for _, x in ipairs(d.maps) do if x.seed == pm.seed then pmap = x end end
  d:Cell(psp.r, psp.c)
  ck(pmap and pmap.placed and BLOCKS[d:Cell(pmap.r, pmap.pc)].kind == "cache", "its cache in the deep halls")
  d.onEnd = nil; d.done = true; T.ddDive = nil
  for b, v in pairs(saved) do DD.BIOMES[b].later = v end
  -- and a held-back biome holds no cache (the deep halls held back for the test)
  for _, b in ipairs({ 8, 9 }) do DD.BIOMES[b].later = "test" end
  local d2 = T:DeepdelveStart({ seed = 3 })
  ck(BLOCKS[d2:Cell(psp.r, psp.c)].kind ~= "cache", "no cache in a held-back biome")
  d2.onEnd = nil; d2.done = true; T.ddDive = nil
  for _, b in ipairs({ 8, 9 }) do DD.BIOMES[b].later = nil end
  -- the Treasure Hunter set: 10 / 25 / 45 / 70 fragments, per cat
  for _, r in ipairs(DD.TREASURE_SET) do owned[r.id] = nil end
  st.frags = 9
  T:DeepdelveTreasureGrant()
  ck(not owned.set_thunt_eyepatch, "not at 9 fragments")
  st.frags = 10
  T:DeepdelveTreasureGrant()
  ck(owned.set_thunt_eyepatch == 1 and not owned.set_thunt_bandolier, "the eyepatch at 10")
  st.frags = 70
  local g2 = T:DeepdelveTreasureGrant()
  ck(owned.set_thunt_bandolier and owned.set_thunt_sack and owned.set_thunt_shovel and #g2 == 3, "the rest at 25, 45 and 70")
  ck(#T:DeepdelveTreasureGrant() == 0, "given once")
  for _, r in ipairs(DD.TREASURE_SET) do ck(T.ITEMS[r.id] and T.ITEMS[r.id].set == "thunt", "a set piece: " .. r.id) end
  local how = table.concat(T:HowToGet(T.ITEMS.set_thunt_shovel), " | ")
  ck(how:find("70 Map Fragments", 1, true) and how:find("Treasure Hunter set", 1, true), "where it comes from: " .. how)
  cat("MAGE")
  ck(not T:Owned().set_thunt_eyepatch and T:DeepdelveState().frags == 0, "another cat has its own")
  -- the cache in the bank: report lines
  cat("WARRIOR")
  local rm = giveMap("tattered", 3, true)
  local dr = T:DeepdelveStart({ seed = 21 })
  local rsp = DD.MapSpot(rm)
  local rpc
  for _, x in ipairs(dr.maps) do if x.seed == rm.seed then dr:Cell(x.r, x.c); rpc = x.pc end end
  dig(dr, rsp.r, rpc)
  dr:HeadUp()
  local rep = T.ddReport
  ck(#rep.caches == 1 and rep.caches[1].frags >= 1, "the report has the cache")
  -- its Trade Gold joins the dive's (the day's dive gold is used up, the cache's is not)
  -- (with the week's Pouches found, the Trade Gold paid in a Pouch's place is the cache's too)
  ck((rep.cacheGold or 0) > 0 and rep.gold >= rep.cacheGold and rep.caches[1].gold + (rep.caches[1].chestGold or 0) == rep.cacheGold, "the cache's gold on the report")
  local head = T.UI.DD.HomeLines(rep)[1] or ""
  ck(head:find("Trade Gold", 1, true) and not head:find("all paid", 1, true), "the report's first line shows it: " .. head)
''', "rewards")


def _save(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  cat("WARRIOR")
  local s = T:ProfState()
  s.dd = { maps = { "x", { tier = "bogus", seed = 1 }, { tier = "old", seed = "12", pieces = 9, b = 99, pin = "yes" },
                    { tier = "tattered", seed = 8, pieces = 2, pin = true }, { tier = "tattered", seed = 6, pieces = 3, pin = true },
                    { tier = "tattered", seed = 7, pieces = 3, pin = true }, { tier = "tattered", seed = 6 } },
           frags = -4, pirate = 99, mapN = "z", stats = { caches = "q" } }
  local st = T:DeepdelveState()
  ck(#st.maps == 4, "junk maps cleaned: " .. #st.maps)
  local old = st.maps[1]
  ck(old.tier == "old" and old.seed == 12 and old.pieces == 3 and old.b == 4 and old.pin == nil, "a broken map repaired")
  local pins = 0
  for _, m in ipairs(st.maps) do if m.pin then pins = pins + 1 end end
  ck(pins == 2, "at most 2 pins: " .. pins)
  ck(not T:DeepdelveMapBySeed(8).pin, "a partial map's pin is dropped")
  ck(st.frags == 0 and st.pirate == 5 and st.mapN == 0 and st.stats.caches == 0, "numbers repaired")
  -- an old save with none of it
  s.dd = { v = 1, glim = 5 }
  st = T:DeepdelveState()
  ck(type(st.maps) == "table" and st.frags == 0 and st.pirate == 0 and st.mapN == 0, "an old save loads")
  local a = T:DeepdelveAccount()
  a.cacheChests = { strong = "2", junk = -1, [5] = 3 }
  a = T:DeepdelveAccount()
  ck(a.cacheChests.strong == 2 and a.cacheChests.junk == nil and a.cacheChests[5] == nil, "the account's cache chests repaired")
  -- merging two cats
  local x = DD.Defaults(); local y = DD.Defaults()
  x.maps = { { tier = "tattered", seed = 1, pieces = 3, b = 2 }, { tier = "old", seed = 2, pieces = 1, b = 4 } }
  y.maps = { { tier = "tattered", seed = 3, pieces = 2, b = 3 }, { tier = "tattered", seed = 4, pieces = 2, b = 3 },
             { tier = "tattered", seed = 5, pieces = 2, b = 3 }, { tier = "tattered", seed = 1, pieces = 3, b = 2 } }
  x.frags, y.frags, x.pirate, y.pirate, x.mapN, y.mapN = 7, 5, 2, 4, 9, 3
  DD.Merge(x, y)
  ck(#y.maps == 5 and y.frags == 12 and y.pirate == 4 and y.mapN == 9, "merged: " .. #y.maps .. " " .. y.frags)
  local seeds = {}
  for _, m in ipairs(y.maps) do ck(not seeds[m.seed], "no map twice"); seeds[m.seed] = true end
''', "save")


def _ui(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  cat("WARRIOR")
  -- frames remember their parent, their last point, their width and whether they are enabled (the mock
  -- keeps none of it)
  local realCF = CreateFrame
  local function remember(f, parent)
    f._parent = parent
    f.GetParent = function(self) return self._parent end
    f.SetPoint = function(self, pt, rel, rp, x, y)
      if rel == nil or type(rel) == "number" then x, y = rel, rp elseif type(rp) == "number" then x, y = rp, x end
      self._pt = { pt, x or 0, y or 0 }
    end
    f.GetPoint = function(self) local q = self._pt or {}; return q[1], nil, q[1], q[2], q[3] end
    f.SetWidth = function(self, w) self.width = w end
    f.SetEnabled = function(self, on) self.enabled = on end
    local cfs, ct = f.CreateFontString, f.CreateTexture
    f.CreateFontString = function(self, ...) local fs = cfs(self, ...); remember(fs, self); return fs end
    f.CreateTexture = function(self, ...) local t = ct(self, ...); remember(t, self); return t end
  end
  CreateFrame = function(kind, name, parent, tmpl)
    local f = realCF(kind, name, parent, tmpl)
    remember(f, parent)
    return f
  end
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
  local order = {}
  for _, t in ipairs(U.HUB_TABS) do order[#order + 1] = t.key end
  ck(table.concat(order, ","):find("cabinet,maps,strata,records", 1, true), "the Maps tab between the Cabinet and Deep Strata: " .. table.concat(order, ","))
  -- the notice board on the Dive tab
  local dp = v.hubPages.dive
  ck(dp.board and dp.board.ready, "the board has a piece")
  dp.board.scripts.OnClick(dp.board)
  local st = T:DeepdelveState()
  ck(#st.maps == 1 and st.maps[1].pieces == 1 and not dp.board.ready, "a click takes it")
  dp.board.scripts.OnClick(dp.board)
  ck(st.maps[1].pieces == 1 and lastSaid():find("taken", 1, true), "once a day")
  local tips = {}
  local tt = { AddLine = function(_, t) tips[#tips + 1] = t end, AddDoubleLine = function() end }
  U.BoardTip(tt)
  ck(table.concat(tips, " "):find("taken", 1, true), "the board's tooltip")
  -- the Maps tab
  st.maps[1].pieces = 3
  giveMap("old", 2)
  ck(U.SelectHubTab("maps"), "select Maps")
  local mp = v.hubPages.maps
  ck(mp:IsShown() and #mp.cards == 5, "5 cards")
  ck(mp.cards[1].name.text == "Tattered Map" and mp.cards[1].map.x:IsShown() and mp.cards[2].map.band:IsShown(), "the X and the band on parchment")
  ck(mp.cards[3].empty:IsShown() and not mp.cards[3].pin:IsShown(), "an empty slot")
  ck(mp.today.text == "Map pieces today: 1 of 4", "the day's pieces: " .. tostring(mp.today.text))
  mp.cards[1].pin.scripts.OnClick(mp.cards[1].pin)
  ck(st.maps[1].pin and mp.cards[1].pin.text == "Unpin" and mp.cards[1].pinGlow:IsShown(), "pinned")
  -- a map with 2 of 3 pieces can't be pinned
  ck(mp.cards[2].pin.text == "2 of 3 pieces" and mp.cards[2].pin.enabled == false, "a partial map's button: " .. tostring(mp.cards[2].pin.text))
  mp.cards[2].pin.scripts.OnClick(mp.cards[2].pin)
  ck(not st.maps[2].pin and lastSaid():find("Only a whole map", 1, true), "a partial map stays unpinned: " .. lastSaid())
  tips = {}
  GameTooltip.AddLine = function(_, t) tips[#tips + 1] = t end
  mp.cards[2].pin.scripts.OnEnter(mp.cards[2].pin)
  ck(table.concat(tips, " "):find("Find the rest", 1, true), "its tooltip says why")
  giveMap("old", 3)
  giveMap("tattered", 3)
  U.RefreshMaps()
  mp.cards[3].pin.scripts.OnClick(mp.cards[3].pin)
  ck(st.maps[3].pin, "a whole Old Map pins")
  mp.cards[4].pin.scripts.OnClick(mp.cards[4].pin)
  ck(not st.maps[4].pin and lastSaid():find("2 maps", 1, true), "2 pins at most")
  ck(mp.set.frags.text:find("10 more", 1, true), "the set's next piece: " .. tostring(mp.set.frags.text))
  ck(mp.trail.later.text == "", "(M7) the deep halls are open: no later-update line")
  local tab
  for _, t in ipairs(U.HUB_TABS) do if t.key == "maps" then tab = t end end
  local hFull = tab.layout(v, mp, false, U.HUB_W)
  ck(hFull == U.HUB_H and mp.colBottom <= U.HUB_H, "the full Maps tab fits: " .. tostring(mp.colBottom))
  local hC = tab.layout(v, mp, true, 632)
  ck(hC > U.HUB_H, "compact: one column")
  tab.layout(v, mp, false, U.HUB_W)
  tips = {}
  U.MapTip(tt, st.maps[1]); U.PiecesTip(tt)
  ck(#tips >= 6 and table.concat(tips, " "):find("X marks the spot", 1, true), "map tooltips")
  -- the pinned line on the Dive tab
  ck(U.SelectHubTab("dive"), "back to Dive")
  U.RefreshBoard(v, dp)
  ck(dp.mapLine.t.text == "Pinned: Tattered Map, Old Map", "the pinned line: " .. tostring(dp.mapLine.t.text))
  -- a lift stop below a pinned cache: the line turns orange and the tooltip says why
  v.hubStart = 6
  U.RefreshBoard(v, dp)
  ck(dp.mapLine.t.text == "Pinned maps: above this lift stop", "a stop below both caches: " .. tostring(dp.mapLine.t.text))
  tips = {}
  GameTooltip.AddLine = function(_, t) tips[#tips + 1] = t end
  dp.mapLine.scripts.OnEnter(dp.mapLine)
  ck(table.concat(tips, " "):find("above the lift stop you picked", 1, true), "the pinned line's tooltip")
  v.hubStart = 4
  U.RefreshBoard(v, dp)
  ck(dp.mapLine.t.text == "Pinned: 1 of 2 maps above this stop", "a stop below one cache: " .. tostring(dp.mapLine.t.text))
  v.hubStart = 1
  U.RefreshBoard(v, dp)
  ck(dp.mapLine.t.text == "Pinned: Tattered Map, Old Map", "back to the surface")
  -- every lift stop owned: the start list is too long for the line, so a warning takes the last dive's place
  local DD = T.DD
  ck(DD.LIFT_OPEN == 9, "all 8 lift stops open: " .. tostring(DD.LIFT_OPEN))
  for b = DD.LIFT_FIRST, DD.LIFT_OPEN do st.lifts[b] = true end
  U.RefreshHub()
  local shownStarts = 0
  for _, sb in ipairs(dp.starts) do if sb:IsShown() then shownStarts = shownStarts + 1 end end
  ck(shownStarts == 9, "9 start rows: " .. shownStarts)
  ck(not dp.mapLine:IsShown() and dp.last:IsShown(), "a crowded list with nothing above: the line steps aside")
  v.hubStart = 9
  U.RefreshHub()
  ck(v.hubStart == 9 and dp.mapLine:IsShown() and dp.mapLine.warnSpot, "the warning stays visible with every stop owned")
  ck(dp.mapLine.t.text == "Pinned maps: above this lift stop", "the warning's text: " .. tostring(dp.mapLine.t.text))
  ck(select(5, dp.mapLine:GetPoint()) == 62 and not dp.last:IsShown(), "in the last dive's place")
  ck(dp.starts[9].mapWarn and dp.starts[9].mapIc:IsShown() and not dp.starts[1].mapWarn, "the picked stop is marked")
  tips = {}
  dp.starts[9].scripts.OnEnter(dp.starts[9])
  ck(table.concat(tips, " "):find("lie above this stop", 1, true), "the stop's tooltip: " .. table.concat(tips, " "))
  tips = {}
  dp.starts[1].scripts.OnEnter(dp.starts[1])
  ck(not table.concat(tips, " "):find("above this stop", 1, true), "the surface's tooltip has no warning")
  v.hubStart = 1
  U.RefreshHub()
  ck(not dp.mapLine:IsShown() and dp.last:IsShown() and not dp.starts[9].mapWarn and not dp.starts[9].mapIc:IsShown(), "back to the surface: no marks")
  ck(select(5, dp.mapLine:GetPoint()) == 92, "the line back in its own place")
  for b = DD.LIFT_FIRST, DD.LIFT_OPEN do st.lifts[b] = nil end
  U.RefreshHub()
  ck(U.SelectHubTab("maps") and mp.trail.stats.text:find("not dug up", 1, true), "the Maps tab's treasure line: " .. tostring(mp.trail.stats.text))
  ck(U.SelectHubTab("dive"), "and back to Dive")
  -- a dive with pinned maps: the dowsing row, the map tools, reading, the gauge, the X
  T.ProfUnlocked = function(self, p) return p == "herbalism" end
  T:ProfState().mats.p_lion = 4
  st.kit = { "flash" }
  local slotY0 = select(5, v.panel.slots[1]:GetPoint())
  local d = U.StartDive(1)
  ck(d and #d.maps == 2, "a dive with 2 maps")
  for _ = 1, 30 do frame(0.05) end
  local p = v.plaque
  ck(p and p:IsShown() and p.read:IsShown() and p.read.x:IsShown() and p.read.n.text == "2", "the dowsing row")
  ck(p:GetParent() == v.panel and select(5, p:GetPoint()) == -132, "under the stamina paws, off the playfield")
  ck(v.panel.low and select(5, v.panel.slots[1]:GetPoint()) < slotY0 and select(5, v.panel.slots[5]:GetPoint()) - 30 >= -256,
    "the ore pouch moves down to make room, above the Lockbox")
  ck(v.plaqueHud and v.plaqueHud:GetParent() == v.hudBar and v.hudBar.depth.width == U.HUD_DEPTH_W, "the compact HUD's row")
  local kb = {}
  for _, b in ipairs(v.panel.kit) do if b.key then kb[b.key] = b end end
  ck(kb.sprig and kb.flash and kb.sprig:IsShown() and kb.sprig.n.text == "3" and kb.flash.n.text == "2", "the Herbalism tools in the kit row")
  ck(p.word.text == "Out of range", "out of range on the surface: " .. tostring(p.word.text))
  local m1 = d.maps[1]
  d:Cell(m1.r, m1.c)
  d:SetCell(m1.r - 1, m1.pc, 0)
  d:Teleport(m1.r - 1, m1.pc)
  for _ = 1, 4 do frame(0.05) end
  U.RefreshPanel()
  ck(p.word.text ~= "Out of range" and p.meter.f and p.meter.f > 0.5, "the meter heats up near the cache: " .. tostring(p.word.text))
  ck(v.panel.mapXs[1]:IsShown() and v.panel.mapXs[2]:IsShown() and not v.panel.mapBands[2]:IsShown(), "the gauge shows both X marks")
  ck(v.mapX[1]:IsShown(), "the X in the mine")
  -- reading the maps: the dive waits
  local t0 = d.t
  p.read.scripts.OnClick(p.read)
  ck(v.reader:IsShown() and d.paused and v.blocked, "reading pauses the dive")
  for _ = 1, 20 do frame(0.05) end
  ck(d.t == t0, "the lantern waits")
  v.reader.close.scripts.OnClick(v.reader.close)
  v.reader.scripts.OnUpdate(v.reader, 0.3)
  for _ = 1, 10 do frame(0.05) end
  ck(not v.reader:IsShown() and not d.paused and not v.blocked, "back to digging")
  -- the tools on screen
  kb.sprig.scripts.OnClick(kb.sprig)
  ck(d.sprigN == 2 and (d.sprigT or 0) > 0, "the sprig is up")
  for _ = 1, 2 do frame(0.05) end
  ck(kb.sprig.on and U.HintLine(d):find("Dowsing Sprig is up for 12 more seconds", 1, true), "the strip says so: " .. U.HintLine(d))
  kb.flash.scripts.OnClick(kb.flash)
  ck(d.tool == "flash" and U.HintLine(d):find("Flash Powder", 1, true), "Flash Powder armed")
  d:Click(m1.pc, m1.r)
  for _ = 1, 4 do frame(0.05) end
  ck(#d.flashes == 9 and v.flashTex[1]:IsShown() and T:ProfState().mats.p_lion == 3, "the heat squares, a potion used")
  -- the cache on screen and in the report
  dig(d, m1.r, m1.pc)
  for _ = 1, 4 do frame(0.05) end
  tips = {}
  U.PlaqueMapTip(tt)
  ck(d:MapsLeft() == 1 and table.concat(tips, " "):find("Its cache is dug up", 1, true), "the maps' tooltip marks the dug map")
  d:HeadUp()
  for _ = 1, 80 do frame(0.05) end
  local rep = T.ddReport
  ck(v.report:IsShown(), "the report shows")
  local lines = U.HomeLines(rep)
  local found = false
  for _, l in ipairs(lines) do if l:find("Bloodsail Cache", 1, true) then found = true end ck(U.TextLen(l) <= U.REPORT_CHARS, "a report line fits: " .. l) end
  ck(found and #lines <= U.REPORT_LINES, "the cache's report line: " .. table.concat(lines, " | "))
  ck(not v.panel.low and not p:IsShown(), "the pouch moves back after the dive")
  ck(#v.report.home == 4 and U.REPORT_H <= 440, "4 report lines in a card that fits")
  local rowFound = false
  for _, r in ipairs(v.report.rows) do if (r.l.text or ""):lower():find("caches", 1, true) then rowFound = true end end
  ck(rowFound, "the cache's Glimmer joins the Lockbox row")
  -- a full report keeps every line
  local function fullRep(withCache)
    local r = { gold = 100, coins = 5, finds = { { name = "Black Diamond" } }, smelt = 5, smeltN = 2, geodes = { 1, 0, 0, 0 },
      bag = { { mat = "copper", n = 3 }, { mat = "tin", n = 4 }, { mat = "iron", n = 2 }, { mat = "mithril", n = 6 }, { mat = "silver", n = 1 } } }
    if withCache then
      r.caches = { { tier = "ancient", frags = 4, chest = "chest", finds = { { name = "Star Ruby" }, { name = "Black Diamond" } } } }
      r.pieces = { { tier = "old" } }
    end
    return r
  end
  local base = U.HomeLines(fullRep(false))
  local full = U.HomeLines(fullRep(true))
  ck(#full <= U.REPORT_LINES and #full == #base, "never more than 4 lines")
  for i, l in ipairs(full) do
    ck(U.TextLen(l) <= U.REPORT_CHARS, "fits: " .. l)
    ck(l:sub(1, #base[i]) == base[i], "a full report keeps every line it had: " .. l)
  end
  -- a cache line that has to shrink keeps whole names: no cut word or colour code
  local short = U.MapHomeLine(fullRep(true), 40)
  ck(short == "Bloodsail Cache: 4 Map Fragments and more" or short == "Bloodsail Cache: 4 Map Fragments", "a short cache line: " .. tostring(short))
  ck(U.MapHomeLine(fullRep(true), 20) == nil, "no room, no line")
  -- boosts
  for _, b in ipairs(DD.MAP_BOOSTS) do
    local reg
    for _, tb in ipairs(T.TEST_BOOSTS) do if tb.key == b[1] then reg = tb end end
    ck(reg and reg.group == "Deepdelve" and reg.label == b[2], "boost registered: " .. b[1])
  end
  U.ToHub()
  local d2 = U.StartDive(1)
  for _ = 1, 30 do frame(0.05) end
  ck(T:TestBoost("dd_maps_cache_here") and BLOCKS[d2:Cell(d2.cat.r + 1, math.max(1, d2.cat.c))].kind == "cache", "a cache next to the cat")
  ck(T:TestBoost("dd_maps_chest_here"), "a chest next to the cat")
  ck(T:TestBoost("dd_maps_tools") and d2.flashN == N.FLASH_USES, "refill the tools")
  T:TestBoost("dd_maps_frags")
  ck(T:DeepdelveState().frags >= 10 and T:Owned().set_thunt_eyepatch == 1, "+10 fragments gives the eyepatch")
  T:TestBoost("dd_maps_clear")
  ck(#T:DeepdelveState().maps == 0, "an empty map case")
  T:TestBoost("dd_maps_full")
  local openTiers = 0
  for _, t in ipairs(DD.MAP_TIERS) do if DD.MapTierOpen(t) then openTiers = openTiers + 1 end end
  ck(openTiers == 4 and #T:DeepdelveState().maps == openTiers, "a whole map of each open tier")
  T:TestBoost("dd_maps_pirate")
  ck(T:DeepdelveState().pirate == 4, "the trail one step from the end")
''', "ui")


def _art():
    import importlib.util
    from PIL import Image
    spec = importlib.util.spec_from_file_location("mkdd", os.path.join(ROOT, "tools", "make_deepdelve_art.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    bad = []
    want = {1: ["chest"], 2: ["cache_tattered", "chest"], 3: ["cache_tattered", "chest"], 4: ["cache_old", "chest"],
            5: ["cache_old", "chest"], 6: ["cache_ancient", "chest"]}
    for b, keys in want.items():
        have = [k for k, _ in m.ATLAS[b]]
        for k in keys:
            if k not in have:
                bad.append("tiles_%d has no %s" % (b, k))
        if sum(n for _, n in m.ATLAS[b]) > 64:
            bad.append("atlas %d is full" % b)
    for name, size in (("map", (256, 256)), ("xmark", (64, 64))):
        p = os.path.join(ROOT, "Art", "deepdelve", name + ".tga")
        if not os.path.exists(p):
            bad.append("missing " + name)
            continue
        if Image.open(p).size != size:
            bad.append("%s is %s" % (name, Image.open(p).size))
    lua = open(os.path.join(ROOT, "Sets", "TreasureHunter.lua"), encoding="utf-8").read()
    for tex in re.findall(r'"(k_thunt_[a-z0-9_]+)"', lua):
        p = os.path.join(ROOT, "Art", "v", tex + ".tga")
        if not os.path.exists(p):
            bad.append("missing " + tex)
            continue
        w, h = Image.open(p).size
        if w & (w - 1) or h & (h - 1):
            bad.append("%s is not a power of two" % tex)
    for piece in ("eyepatch", "bandolier", "sack", "shovel", "parrot"):
        if not os.path.exists(os.path.join(ROOT, "Art", "thunt_%s.tga" % piece)):
            bad.append("no pixel fallback for " + piece)
    toc = open(os.path.join(ROOT, "TapCatForever.toc"), encoding="utf-8").read()
    for line in ("DeepdelveMaps.lua", "UI_DeepdelveMaps.lua", "Sets\\TreasureHunter.lua"):
        if line not in toc:
            bad.append("the TOC has no " + line)
    if toc.index("DeepdelveGeode.lua") > toc.index("DeepdelveMaps.lua") or toc.index("UI_DeepdelveCabinet.lua") > toc.index("UI_DeepdelveMaps.lua"):
        bad.append("load order")
    if bad:
        raise AssertionError("deepdelve maps art: " + "; ".join(bad))


def _text():
    bad = []
    for fn in ("DeepdelveMaps.lua", "UI_DeepdelveMaps.lua", os.path.join("tools", "sets", "treasure_hunter.py")):
        src = open(os.path.join(ROOT, fn), encoding="utf-8").read()
        for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', src):
            s = m.group(1)
            if "!" in s and " " in s and not s.startswith("^"):
                bad.append("%s: %s" % (fn, s))
        if "—" in src:
            bad.append(fn + ": an em dash")
    notes = open(os.path.join(ROOT, "notes", "1.7.17", "deepdelve.md"), encoding="utf-8").read()
    bullets = [l for l in notes.splitlines() if l.startswith("- ")]
    low = notes.lower()
    if not (2 <= len(bullets) <= 6) or "—" in notes or "!" in notes or "treasure map" not in low or "bloodsail cache" not in low \
            or "Treasure Hunter" not in notes:
        bad.append("notes: %d bullets, treasure maps, Bloodsail Caches and the Treasure Hunter set named" % len(bullets))
    for l in bullets:
        if len(l) > 650:
            bad.append("notes: a bullet of %d characters (two bullets run together?): %s" % (len(l), l[:60]))
    if bad:
        raise AssertionError("deepdelve maps text: " + "; ".join(bad))

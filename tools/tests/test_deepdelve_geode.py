# Deepdelve geodes, relics and the Cabinet (1.8.0 flagship mini-game), milestone M5 (design 4.1, 4.3, 6.4).
# 1 Geode Seams on its own: seams by tier (3, 4, 5, never crossing, 3 to 5 parts), Y-seams from Solid
#   geodes, a two-strike seam from Dense ones, red fault points from Dark Iron ones (never on a seam);
#   the same seed gives the same geode; the first seam (two of five) shows its first part from the
#   start; listening falls off as (1 - d / radius) squared and is "on" within the 10 unit strike
#   radius; the 0.5 s strike cooldown; a miss adds 1 Stress and shows the nearest hidden seam, a fault 2,
#   3 Stress shatters (4 with Geologist's Ear 3); with nothing to follow for 5 s the nearest hidden seam
#   shows; the help card holds the geode in its intro; the help card once an account; the lantern (25 s
#   down to 22 s) shatters it too; Perfect needs no Stress and a quick open, Clean 1 Stress, Rough more;
#   crystals glow 4 s + 1 s an Ear level and pay per crystal; the loot by grade; the rare roll only from
#   the Flooded Deadmines down while the day has finds; the Cabinet roll only on Perfect, only a crystal
#   of its tier the cat hasn't found, about 1 in 8.
# 2 In a dive: about 1 geode a 70 plain rock cells (Mining x 1.5), the biome's geode block, never in a
#   held-back biome; breaking one opens the game and the dive waits (oil, clock and creatures stop),
#   clicks and Head Up wait, the loot is in the Lockbox at once and never halved by a knockout, the
#   geode's ore and Trade Gold seconds come home; a logout mid-geode banks it as Shattered; a blast
#   cracks a geode for good and digs a relic out whole; relics about 1 dive in 25, one the cat hasn't
#   found in a biome it can reach, once each; Ore Sense shows geodes from L3 and relics from L6; the
#   cell's text stays hidden out of the light.
# 3 Banking: stats by grade, the Perfect streak and best streak, the best time a tier; the account's
#   first Perfect geode of the day pays 5 TapCoins once; new crystals and relics go into the Cabinet;
#   rows of 6 crystals and 4 and 8 relics give their cosmetics (when the item is in the game) and all 18
#   crystals the title; save repair drops junk, merging two cats unions the Cabinet.
# Also: test boosts (registered under Deepdelve, and what each dive boost does), the overlay and the
# Cabinet tab on screen (full and compact), the first geode's help card (the lantern waits for "Got it"),
# what a click that does nothing says, the result staying a moment before a click on the stone closes
# it, a click where a seam part is drawn strikes that part (full window and compact, where the box is
# drawn 1.5 times bigger), no listening or strikes while the dive is paused, the
# "Head up?" box waits for the geode, the right column fits, the Records tab's geode stats, the report
# lines (the Kit's lines are kept), a bomb that knocks the cat out keeps what it dug, the chamber's
# Ember, the Deepdelve source name, the art, and plain player-facing text.
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")


def check(seed, load_addon):
    _game(seed, load_addon)
    _dive(seed, load_addon)
    _bank(seed, load_addon)
    _ui(seed, load_addon)
    _art()
    _text()
    print("deepdelve geode section (Geode Seams by tier, listening, Stress, the lantern, grades and loot, crystals, "
          "the Cabinet roll, geodes and relics in a dive, the dive waiting, blasts and logouts, banking, streaks, "
          "TapCoins, Cabinet cosmetics and title, save state, boosts, the overlay and Cabinet tab, art, plain text): "
          "all checks passed")


PRELUDE = r'''
  local T = TapCatForever
  local DD, PG, N = T.DD, T.PG, T.DD.N
  local B, BLOCKS = DD.B, DD.BLOCKS
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function near(a, b, eps) return math.abs((a or 0) - (b or 0)) <= (eps or 1e-6) end
  local function steps(d, n) for _ = 1, n do d:Step(0.05) end end
  _now = 1900000000 - 1900000000 % 86400 + 3600
  time = function() return _now end
  GetServerTime = function() return _now end
  T.Print = function() end
  T.db.ui = T.db.ui or {}; T.db.ui.testMode = true
  table.insert(DD.INIT_HOOKS, function(d) if not CREATURES then d.SpawnMob = function() end; d.MobsTick = function() end end end)
  local function mid(s) return (s.x1 + s.x2) / 2, (s.y1 + s.y2) / 2 end
  -- a point far from every seam part and fault (a sure miss), inside the shell
  local function missAt(g)
    for y = 20, 180, 4 do
      for x = 20, 180, 4 do
        if (x - 100) ^ 2 + (y - 100) ^ 2 < 88 * 88 then
          local ok = true
          for _, s in ipairs(g.segs) do if DD.SegDist(s, x, y) <= g.strikeR + 1 then ok = false; break end end
          for _, f in ipairs(g.faults) do if (f.x - x) ^ 2 + (f.y - y) ^ 2 <= (N.GEO_FAULT_R + 1) ^ 2 then ok = false; break end end
          if ok then return x, y end
        end
      end
    end
  end
  -- plays a geode: strikes every part in order (each strike 0.5 s apart), with `misses` misses first
  local function play(g, misses, wait)
    while g.phase == "intro" do g:Step(0.05) end
    for _ = 1, misses or 0 do
      local x, y = missAt(g)
      g:Strike(x, y); for _ = 1, 10 do g:Step(0.05) end
    end
    if wait then for _ = 1, wait * 20 do g:Step(0.05) end end
    for _, s in ipairs(g.segs) do
      while not s.cracked and g.phase == "play" do
        local x, y = mid(s)
        g:Strike(x, y); for _ = 1, 10 do g:Step(0.05) end
      end
    end
  end
'''


def _run(lua, body, what):
    r = lua.execute(PRELUDE + body + "\n  return table.concat(fails, '; ')")
    if r:
        raise AssertionError("deepdelve geode %s: %s" % (what, r))


def _game(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local base = %d
  ck(#DD.GEODE_TIERS == 9 and #DD.GEODE_GRADES == 4 and #DD.CRYSTALS == 18 and #DD.RELICS == 12, "the tables")
  for tier = 1, 9 do
    local T9 = DD.GEODE_TIERS[tier]
    ck(T9.seams == (tier <= 3 and 3 or tier <= 6 and 4 or 5), "seams of tier " .. tier)
    local yes, tough, faults = 0, 0, 0
    for s = 1, 40 do
      local g = DD.NewGeode(PG.Hash(base, tier, s), tier, {})
      ck(#g.seams == T9.seams, "tier " .. tier .. " has its seams: " .. #g.seams)
      local lo, hi = DD.GeodeSegRange(tier)
      for k, sm in ipairs(g.seams) do
        local main = 0
        for _, sg in ipairs(sm) do if not sg.branchOf and not (sg.prev and sg.prev.branchOf) then main = main + 1 end end
        ck(#sm >= 3 and main >= lo and main <= hi and hi <= 5, "3 to 5 parts a seam, fewer deeper (tier " .. tier .. "): " .. main)
      end
      -- seams never cross: parts of different seams stay apart
      for i, a in ipairs(g.segs) do
        for j = i + 1, #g.segs do
          local b = g.segs[j]
          if a.seam ~= b.seam then
            local dmin = math.min(DD.SegDist(a, b.x1, b.y1), DD.SegDist(a, b.x2, b.y2), DD.SegDist(b, a.x1, a.y1), DD.SegDist(b, a.x2, a.y2))
            if dmin < 10 then ck(false, "seams cross in tier " .. tier); break end
          end
        end
        ck((a.x2 - 100) ^ 2 + (a.y2 - 100) ^ 2 <= N.GEO_SEAM_R ^ 2 + 1, "a seam inside the stone")
      end
      local y, t = false, false
      for _, sg in ipairs(g.segs) do if sg.branchOf then y = true end; if sg.need == 2 then t = true end end
      if y then yes = yes + 1 end
      if t then tough = tough + 1 end
      faults = faults + #g.faults
      for _, f in ipairs(g.faults) do
        for _, sg in ipairs(g.segs) do ck(DD.SegDist(sg, f.x, f.y) > g.strikeR + N.GEO_FAULT_R, "a fault point never on a seam") end
      end
    end
    ck((tier >= 4) == (yes == 40) and (tier < 4) == (yes == 0), "Y-seams from Solid geodes, tier " .. tier .. ": " .. yes)
    ck((tier >= 5) == (tough == 40) and (tier < 5) == (tough == 0), "a two-strike seam from Dense geodes, tier " .. tier .. ": " .. tough)
    ck((tier >= 6) == (faults >= 70) and (tier < 6) == (faults == 0), "fault points from Dark Iron geodes, tier " .. tier .. ": " .. faults)
  end
  -- the same seed, the same geode
  local a, b = DD.NewGeode(PG.Hash(base, "same"), 5, {}), DD.NewGeode(PG.Hash(base, "same"), 5, {})
  local same = #a.segs == #b.segs
  for i, s in ipairs(a.segs) do same = same and near(s.x1, b.segs[i].x1) and near(s.y2, b.segs[i].y2) end
  ck(same, "the same seed gives the same geode")
  -- the lantern: 25 s at the top, 22 s for the Obsidian Egg
  ck(near(DD.GeodeTime(1), 25) and near(DD.GeodeTime(9), 22) and DD.GeodeTime(5) < DD.GeodeTime(4), "the lantern by tier")

  -- the first strike is never blind: the first seam shows its first part (two seams in a geode of 5)
  local function shownSeams(h)
    local n = 0
    for _, sm in ipairs(h.seams) do
      for _, sg in ipairs(sm) do if sg.hint or sg.cracked or (sg.hits or 0) > 0 then n = n + 1; break end end
    end
    return n
  end
  for tier = 1, 9 do
    for k = 1, 10 do
      local h = DD.NewGeode(PG.Hash(base, "start", tier, k), tier, {})
      local starts = 0
      for _, sm in ipairs(h.seams) do if sm[1].start and sm[1].hint then starts = starts + 1 end end
      local want = (#h.seams >= 5) and 2 or 1
      ck(shownSeams(h) == want and starts == want and h:Following(), "tier " .. tier .. ": " .. shownSeams(h) .. " seams show from the start")
    end
  end
  -- listening: (1 - d / radius) squared by the nearest part still to crack, "on" within the strike radius
  ck(near(N.GEO_STRIKE, 10) and near(N.GEO_LISTEN, 44), "the strike and listening radius")
  local lc = DD.NewGeode(PG.Hash(base, "curve"), 1, {})
  while lc.phase == "intro" do lc:Step(0.05) end
  local curveOk, faint = true, 0
  for yy = 20, 180, 8 do
    for xx = 20, 180, 8 do
      local dmin = math.huge
      for _, sg in ipairs(lc.segs) do dmin = math.min(dmin, DD.SegDist(sg, xx, yy)) end
      local l, o = lc:Listen(xx, yy)
      if not near(l, math.max(0, 1 - dmin / lc.listenR) ^ 2, 1e-9) or o ~= (dmin <= lc.strikeR) then curveOk = false end
      if dmin >= 30 and l > 0.11 then faint = faint + 1 end
    end
  end
  ck(curveOk and faint == 0, "listening falls off fast: " .. faint)

  -- listening: loudest on a seam, a tink only right on one
  local g = DD.NewGeode(PG.Hash(base, "listen"), 1, {})
  ck(g:Listen(100, 100) == 0 and g.phase == "intro", "no listening before the lantern is lit")
  while g.phase == "intro" do g:Step(0.05) end
  local s = g.segs[1]
  local x, y = mid(s)
  local loudOn, on = g:Listen(x, y)
  local mx, my = missAt(g)
  local loudOff, on2 = g:Listen(mx, my)
  ck(on and not on2 and loudOn > 0.9 and loudOn > loudOff, "listening: " .. loudOn .. " on, " .. loudOff .. " off")
  -- a strike: the cooldown, a crack, a hairline toward the next part
  ck(g:Strike(x, y) == "crack" and s.cracked, "a strike on a seam cracks it")
  ck(g:Strike(mid(g.segs[2])) == "wait", "0.5 s between strikes")
  ck(s.next == nil or s.next.hint, "a hairline toward the next part")
  for _ = 1, 10 do g:Step(0.05) end
  local lastS = g.lastStrike
  ck(g:Strike(x, y) == "cracked" and g.stress == 0 and g.lastStrike == lastS, "a cracked part costs nothing, not even the pick's wait")
  for _ = 1, 10 do g:Step(0.05) end
  ck(g:Strike(500, 500) == "outside" and g.stress == 0, "outside the stone is nothing")
  ck(g:Strike(mx, my) == "miss" and g.stress == 1, "a miss adds 1 Stress")

  -- a miss shows the nearest hidden seam (a geode of 4 seams: 1 shows, 3 hidden)
  local rv = DD.NewGeode(PG.Hash(base, "reveal"), 4, {})
  local evs = {}
  rv.emitFn = function(kind, a) evs[#evs + 1] = { kind = kind, a = a }; return a end
  while rv.phase == "intro" do rv:Step(0.05) end
  ck(shownSeams(rv) == 1, "one seam shows")
  local function nearestHidden(h, x, y)
    local want, wd
    for _, sm in ipairs(h.seams) do
      local hid = true
      for _, sg in ipairs(sm) do if sg.hint or sg.cracked then hid = false end end
      if hid then for _, sg in ipairs(sm) do local dd = DD.SegDist(sg, x, y); if not wd or dd < wd then want, wd = sg, dd end end end
    end
    return want
  end
  local rx, ry = missAt(rv)
  local want = nearestHidden(rv, rx, ry)
  ck(rv:Strike(rx, ry) == "miss" and rv.stress == 1 and want and want.hint and shownSeams(rv) == 2, "a miss shows the nearest hidden seam")
  local revEv
  for _, e in ipairs(evs) do if e.kind == "geoReveal" then revEv = e.a end end
  ck(revEv and revEv.seg == want and revEv.why == "miss", "and says so (geoReveal)")
  for _, sm in ipairs(rv.seams) do sm[1].hint = true end
  ck(rv:Reveal(100, 100, "miss") == nil, "every seam showing: nothing more to show")
  -- with no crack to follow for 5 s, the nearest hidden seam to the last strike shows by itself
  local q = DD.NewGeode(PG.Hash(base, "quiet"), 1, {})
  while q.phase == "intro" do q:Step(0.05) end
  for _, sg in ipairs(q.seams[1]) do
    while not sg.cracked and q.phase == "play" do q:Strike(mid(sg)); for _ = 1, 10 do q:Step(0.05) end end
  end
  ck(not q:Following() and shownSeams(q) == 1 and q:SeamsOpen() == 1, "the first seam cracked, nothing to follow")
  local qwant = nearestHidden(q, q.lx, q.ly)
  for _ = 1, 80 do q:Step(0.05) end
  ck(shownSeams(q) == 1, "not before 5 s")
  for _ = 1, 12 do q:Step(0.05) end
  ck(shownSeams(q) == 2 and qwant.hint and q:Following(), "then the nearest hidden seam shows")
  ck(q.shown == 1, "a seam the stone showed is counted: " .. tostring(q.shown))
  -- for the grade it counts like a miss (no Stress): waiting is never better than looking
  local qs = {}
  for k = 1, 2 do
    local w = DD.NewGeode(PG.Hash(base, "waiter", k), 1, {})
    while w.phase == "intro" do w:Step(0.05) end
    local n = 0
    while w.phase == "play" and n < 2000 do
      local vis
      for _, sg in ipairs(w.segs) do if not sg.cracked and sg.hint then vis = sg; break end end
      if vis then w:Strike(mid(vis)); for _ = 1, 10 do w:Step(0.05) end else w:Step(0.05) end
      n = n + 1
    end
    qs[k] = w
  end
  for _, w in ipairs(qs) do
    ck(w.stress == 0 and w.shown >= 2 and w.grade == 3, "a geode opened only by waiting is Rough: stress " .. w.stress .. ", shown " .. tostring(w.shown) .. ", grade " .. tostring(w.grade))
  end
  local one = DD.NewGeode(PG.Hash(base, "shownone"), 1, {})
  one.shown = 1
  play(one, 0)
  ck(one.grade == 2, "1 seam shown and no Stress: Clean at best")
  local one2 = DD.NewGeode(PG.Hash(base, "shownone2"), 1, {})
  one2.shown = 1
  play(one2, 1)
  ck(one2.grade == 3, "1 seam shown and 1 Stress: Rough")
  ck(DD.NewGeode(1, 1, {}):SeamsOpen() == 0, "no seam open yet")
  -- the help card holds the geode in its intro: the lantern waits
  local hg = DD.NewGeode(PG.Hash(base, "hold"), 1, {})
  ck(hg:Hold(true), "hold")
  for _ = 1, 100 do hg:Step(0.05) end
  ck(hg.phase == "intro" and hg.t == 0, "the lantern waits for the help card")
  hg:Hold(false)
  for _ = 1, 13 do hg:Step(0.05) end
  ck(hg.phase == "play" and not hg:Hold(true), "then it lights, and no hold once it plays")
  -- the help card: once an account, off with the first-time hints, back with "show the hints again"
  T.db.ui.ddHints = nil
  T:DeepdelveTutorialReset()
  ck(T:DeepdelveGeodeHelp() and T:DeepdelveGeodeHelp(), "the help card until it is seen")
  T:DeepdelveGeodeHelpSeen()
  ck(not T:DeepdelveGeodeHelp(), "the help card once an account")
  T:DeepdelveTutorialReset()
  T.db.ui.ddHints = false
  ck(not T:DeepdelveGeodeHelp(), "not with the first-time hints off")
  T.db.ui.ddHints = nil
  ck(T:DeepdelveGeodeHelp(), "back after the hints are shown again")

  -- Stress: 3 shatters, 4 with Geologist's Ear 3
  for _, ear in ipairs({ 0, 2, 3, 6 }) do
    local h = DD.NewGeode(PG.Hash(base, "stress", ear), 2, { ear = ear })
    play(h, 0, 0)
    local h2 = DD.NewGeode(PG.Hash(base, "stress", ear), 2, { ear = ear })
    while h2.phase == "intro" do h2:Step(0.05) end
    local n = 0
    while h2.phase == "play" and n < 10 do
      h2:Strike(missAt(h2)); n = n + 1
      for _ = 1, 10 do h2:Step(0.05) end
    end
    ck(n == (ear >= 3 and 4 or 3) and h2.grade == 4 and h2.why == "stress", "Ear " .. ear .. ": shattered after " .. n .. " misses")
    ck(h2.stressMax == DD.EarStress(ear) and near(h2.crystalT, 4 + ear) and near(h2.listenR, 44 * (1 + 0.15 * ear)), "the Ear's numbers")
    ck(near(h2.strikeR, N.GEO_STRIKE), "the Ear never widens the strike: " .. h2.strikeR)
  end
  -- a fault point: 2 Stress
  local f = DD.NewGeode(PG.Hash(base, "fault"), 7, {})
  while f.phase == "intro" do f:Step(0.05) end
  ck(f:Strike(f.faults[1].x, f.faults[1].y) == "fault" and f.stress == 2, "a fault costs 2 Stress")
  -- a two-strike part: once, then cracked
  local tg = DD.NewGeode(PG.Hash(base, "tough"), 5, {})
  while tg.phase == "intro" do tg:Step(0.05) end
  local tp
  for _, sg in ipairs(tg.segs) do if sg.need == 2 then tp = sg; break end end
  ck(tg:Strike(mid(tp)) == "chip" and not tp.cracked, "a tough part takes the first strike")
  for _ = 1, 10 do tg:Step(0.05) end
  ck(tg:Strike(mid(tp)) == "crack" and tp.cracked, "and cracks on the second")
  -- the lantern runs out
  local lg = DD.NewGeode(PG.Hash(base, "time"), 9, {})
  for _ = 1, 20 * 30 do lg:Step(0.05) end
  ck(lg.grade == 4 and lg.why == "time" and lg.phase == "gone", "the lantern runs out: shattered")

  -- grades: Perfect, Clean, Rough
  local function graded(misses, wait, tier)
    local h = DD.NewGeode(PG.Hash(base, "grade", misses, wait or 0, tier or 1), tier or 1, { v = 2, ore = "copper", biome = 2 })
    play(h, misses, wait)
    return h
  end
  local p = graded(0)
  ck(p.grade == 1 and p.phase == "open" and p.openT < p.perfectT, "no Stress and quick: Perfect")
  ck(p:SeamsOpen() == #p.seams, "every seam open")
  ck(graded(0, 10).grade == 2 and graded(0, 10).stress == 0, "no Stress but slow: Clean")
  ck(graded(1).grade == 2, "1 Stress: Clean")
  ck(graded(2).grade == 3, "2 Stress: Rough")
  ck(near(DD.NewGeode(1, 1, {}).perfectT, 12) and DD.NewGeode(PG.Hash(base, 9), 9, {}).perfectT > 12, "under 12 s, a little longer for long geodes")
  -- crystals: they glow 4 s, each one clicked pays 2v (Perfect and Clean)
  for _ = 1, 12 do p:Step(0.05) end
  ck(p.phase == "crystals" and #p.crystals >= 3, "the crystals glow")
  ck(p:Collect(p.crystals[1].x, p.crystals[1].y) and not p:Collect(p.crystals[1].x, p.crystals[1].y), "a crystal once")
  ck(not p:Collect(-50, -50), "a click beside the crystals")
  for _ = 1, 20 * 4 do p:Step(0.05) end
  ck(p.phase == "result" and p.result and p.result.crystals == 1, "the glow ends: the result")
  ck(p.result.glim == 14 * 2 + 2 * 2 * 1 and p.result.oreN == 8 and p.result.secs == 240, "Perfect loot: " .. p.result.glim)
  for _ = 1, 20 * 7 do p:Step(0.05) end
  ck(p.phase == "gone", "the result closes by itself")
  local r = graded(2)
  ck(r.grade == 3 and #r.crystals == 0, "a Rough geode has no crystals to click")
  for _ = 1, 14 do r:Step(0.05) end
  ck(r.phase == "result", "a Rough geode goes straight to its result: " .. r.phase)
  ck(r.result.glim == 5 * 2 and r.result.crystals == 0 and r.result.oreN == 3 and r.result.secs == 90, "Rough loot: a flat 5v")
  ck(DD.GEODE_GRADES[3].crystal == 0 and DD.GEODE_GRADES[4].crystal == 0, "Rough and Shattered pay nothing a crystal")
  -- collecting every crystal ends the glow at once
  local c = graded(0)
  for _ = 1, 12 do c:Step(0.05) end
  for _, cr in ipairs(c.crystals) do c:Collect(cr.x, cr.y) end
  ck(c.phase == "result" and c.result.crystals == #c.crystals and c.result.glim == 14 * 2 + 2 * 2 * #c.crystals, "all crystals: the result at once")
  -- Abort: an unopened geode shatters, an opened one keeps its grade
  local ab = DD.NewGeode(PG.Hash(base, "abort"), 1, {})
  ck(ab:Abort().grade == 4 and ab.why == "away", "abort before it opens: Shattered")
  local ab2 = graded(1)
  ck(ab2:Abort().grade == 2, "abort after it opens keeps Clean")

  -- the rare roll: never above the Flooded Deadmines, never once the day's finds are in
  local finds = { [2] = 0, [3] = 0, off = 0 }
  for s = 1, 400 do
    for _, bi in ipairs({ 2, 3 }) do
      local h = DD.NewGeode(PG.Hash(base, "rare", s), 2, { rare = true, biome = bi, v = 5 })
      play(h, 0); h:Abort()
      if h.result.find then finds[bi] = finds[bi] + 1 end
    end
    local h = DD.NewGeode(PG.Hash(base, "rare", s), 2, { rare = false, biome = 3, v = 5 })
    play(h, 0); h:Abort()
    if h.result.find then finds.off = finds.off + 1 end
  end
  ck(finds[2] == 0 and finds.off == 0 and finds[3] >= 25 and finds[3] <= 80, "rare rolls: " .. finds[2] .. " " .. finds[3] .. " " .. finds.off)
  -- the Cabinet roll: Perfect only, a crystal of its tier the cat hasn't found, about 1 in 8
  local got, wrong, clean = 0, 0, 0
  for s = 1, 600 do
    local h = DD.NewGeode(PG.Hash(base, "cab", s), 3, { cab = { c_bluestone = true } })
    play(h, 0); h:Abort()
    if h.result.crystal then got = got + 1; if h.result.crystal ~= "c_amethyst" then wrong = wrong + 1 end end
    local h2 = DD.NewGeode(PG.Hash(base, "cab", s), 3, {})
    play(h2, 1); h2:Abort()
    if h2.result.crystal then clean = clean + 1 end
  end
  ck(wrong == 0 and clean == 0 and got >= 45 and got <= 110, "Cabinet rolls: " .. got .. " " .. wrong .. " " .. clean)
  -- a tier whose crystals are all found: a Perfect geode never holds one
  local fullP, fullGot = 0, 0
  for s = 1, 300 do
    local h = DD.NewGeode(PG.Hash(base, "cabfull", s), 3, { cab = { c_bluestone = true, c_amethyst = true } })
    play(h, 0); h:Abort()
    if h.result.grade == 1 then fullP = fullP + 1 end
    if h.result.crystal then fullGot = fullGot + 1 end
  end
  ck(fullP == 300 and fullGot == 0, "a full row: no crystal from " .. fullP .. " Perfect geodes, got " .. fullGot)
  -- the Perfect clock: this geode's own limit, gone with the first Stress or once the time is up
  local pc = DD.NewGeode(PG.Hash(base, "pclock"), 9, {})
  ck(near(pc:PerfectLeft(), pc.perfectT), "the Perfect clock starts at the geode's own limit")
  while pc.phase == "intro" do pc:Step(0.05) end
  pc:Step(1)
  ck(near(pc:PerfectLeft(), pc.perfectT - 1), "it counts down in play")
  ck(pc:Strike(missAt(pc)) == "miss" or pc.stress > 0, "a sure miss")
  ck(pc.stress > 0 and pc:PerfectLeft() == nil, "a miss ends the Perfect clock")
  local pt = DD.NewGeode(PG.Hash(base, "pclock2"), 1, {})
  while pt.phase == "intro" do pt:Step(0.05) end
  -- (a tier 1 geode of more than 12 parts has a little longer than 12 s: wait out its own limit)
  while pt.phase == "play" and pt.t < pt.perfectT + 0.5 do pt:Step(0.05) end
  ck(pt.phase == "play" and pt.perfectT < pt.timeMax and pt:PerfectLeft() == nil, "so does the time running out: " .. pt.perfectT)
  -- names in a sentence
  ck(DD.TheName("Elwynn Rose Quartz") == "the Elwynn Rose Quartz" and DD.TheName("Executus's Ember") == "Executus's Ember"
     and DD.TheName("Ironband's Compass") == "Ironband's Compass" and DD.TheName("Defias Miner's Lamp") == "the Defias Miner's Lamp",
     "names after the")
''' % seed, "game")


def _dive(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local base = %d
  -- frequency: about 1 geode a 70 plain rock cells, x 1.5 for Mining cats, none in held-back biomes
  local function count(lo)
    local geo, relic, later = 0, 0, 0
    for s = 1, 30 do
      local d = DD.NewDive(base * 31 + s, lo)
      for r = 0, 404 do
        for c = 1, 15 do
          local def = BLOCKS[d:Cell(r, c)]
          if def.kind == "geode" then
            geo = geo + 1
            if not DD.BiomeOpen(DD.BiomeIndex(r)) then later = later + 1 end
            ck(def.biome == DD.BiomeIndex(r) and DD.GeodeBlockAt(r) == def, "a biome's own geode block")
          elseif def.kind == "relic" then relic = relic + 1 end
        end
      end
    end
    return geo / 30, relic, later
  end
  local g1, r1, later = count({})
  local g2 = count({ geoMult = N.GEO_MINING })
  ck(g1 >= 25 and g1 <= 70 and later == 0, "geodes a dive: " .. g1 .. ", in held-back biomes: " .. later)
  ck(g2 > g1 * 1.3 and g2 < g1 * 1.7, "Mining cats find 1.5 times as many: " .. g2 .. " vs " .. g1)
  -- the same mine in any reading order
  local a, b = DD.NewDive(base, {}), DD.NewDive(base, {})
  for r = 404, 0, -5 do b:Cell(r, 3) end
  local same = true
  for r = 0, 404 do for c = 1, 15 do if a:Cell(r, c) ~= b:Cell(r, c) then same = false end end end
  ck(same, "geodes placed the same in any reading order")

  -- breaking a geode: the game opens, the dive waits
  local d = DD.NewDive(base + 1, { power = 1e6, swing = 0.05 })
  steps(d, 30)
  local cat = d.cat
  d:SetCell(cat.r + 1, cat.c, DD.GEODE_BLOCKS[2].id)
  ck(d:Describe(cat.r + 1, cat.c):find("Geode Seams", 1, true), "the text names the game: " .. d:Describe(cat.r + 1, cat.c))
  d:Click(cat.c, cat.r + 1)
  steps(d, 4)
  ck(d.geo and d.geo.phase == "intro" and d.geo.tier == 1, "breaking a geode opens Geode Seams")
  local ev = {}
  for _, e in ipairs(d:PopEvents()) do ev[e.kind] = e end
  ck(ev.geode and ev["break"], "events: break, geode")
  local t0, oil0 = d.t, d.oil
  steps(d, 100)
  ck(d.t == t0 and d.oil == oil0, "the dive waits: no oil, no clock")
  ck(d:Click(cat.c + 1, cat.r) == false and d:HeadUp() == nil and not d.done, "clicks and Head Up wait")
  ck(d:GeodeListen(100, 100) >= 0, "the dive listens for the UI")
  local g = d.geo
  -- paused (the "Head up?" box, the page left): no listening, no strikes, the lantern waits
  local ps = g.segs[1]
  d:Pause(true)
  local gt0 = g.t
  steps(d, 40)
  ck(d:GeodeListen((ps.x1 + ps.x2) / 2, (ps.y1 + ps.y2) / 2) == 0 and select(2, d:GeodeListen((ps.x1 + ps.x2) / 2, (ps.y1 + ps.y2) / 2)) == false, "no listening while paused")
  ck(d:GeodeStrike((ps.x1 + ps.x2) / 2, (ps.y1 + ps.y2) / 2) == nil and not ps.cracked and g.t == gt0, "no strikes while paused, the lantern waits")
  d:Pause(false)
  ck(d:GeodeListen((ps.x1 + ps.x2) / 2, (ps.y1 + ps.y2) / 2) > 0.9, "listening again once it carries on")
  for _, s in ipairs(g.segs) do
    while not s.cracked do d:GeodeStrike((s.x1 + s.x2) / 2, (s.y1 + s.y2) / 2); steps(d, 10) end
  end
  ck(g.grade == 1, "a Perfect geode in a dive")
  steps(d, 14)
  ck(d:GeodeCollect(g.crystals[1].x, g.crystals[1].y), "a crystal in a dive")
  steps(d, 20 * 6)
  ck(g.phase == "result" and g.banked, "graded: banked into the Lockbox at once")
  ck(d.box.events == g.result.glim and d.geoSecs == 240 and d.geoOre.copper == 8, "the Lockbox has the loot: " .. tostring(d.box.events))
  ck(d:GeodeDone() and d.geo == nil, "Back to digging")
  steps(d, 10)
  ck(d.t > t0 and d.oil < oil0, "the dive runs again")
  -- a knockout keeps the geode's loot whole
  d:Finish("ko")
  local res = d.result
  ck(res.geoSecs == 240 and res.ore.copper and res.ore.copper >= 8 and #res.geodes == 1 and res.geodes[1].grade == 1, "the result carries the geode")
  ck(res.glim >= g.result.glim, "Lockbox Glimmer is never halved")

  -- a logout mid-geode: the unopened geode banks as Shattered
  local d2 = DD.NewDive(base + 2, {})
  steps(d2, 30)
  d2:StartGeode(DD.GEODE_BLOCKS[3].id, d2.cat.r, d2.cat.c)
  steps(d2, 30)
  local r2 = d2:ForceBank()
  ck(r2 and #r2.geodes == 1 and r2.geodes[1].grade == 4 and r2.geoSecs == 40, "a logout mid-geode banks it as Shattered")
  ck(d2.geo == nil, "and the geode is gone")

  -- a blast: geodes crack for good, relics come out whole
  -- (the mine lays its own geodes and relics too: any near a test blast become plain stone first)
  local special = {}
  for _, gb in ipairs(DD.GEODE_BLOCKS) do special[gb.id] = true end
  for _, rl in ipairs(DD.RELICS) do special[rl.block] = true end
  local function clearSpecial(dv, cr, cc, rad)
    for rr = cr - rad, cr + rad do
      for c2 = cc - rad, cc + rad do
        if special[dv:Cell(rr, c2)] then dv:SetCell(rr, c2, DD.B.stone) end
      end
    end
  end
  local d3 = DD.NewDive(base + 3, { oil = 1e6, paws = 99 })
  steps(d3, 30)
  local r, c = d3.cat.r + 3, 5
  clearSpecial(d3, r, c, 3)
  d3:SetCell(r, c, DD.GEODE_BLOCKS[2].id)
  d3:SetCell(r, c + 1, DD.RELICS[1].block)
  d3:Blast(r, c, 2, "bomb")
  ck(d3:Cell(r, c) == 0 and d3.geo == nil and #d3.geodes == 1 and d3.geodes[1].grade == 4, "a blast cracks a geode: Shattered, no game")
  ck(#d3.relicsFound == 1 and d3.relicsFound[1] == "candle" and d3.box.events > 0, "a blast digs a relic out whole")
  -- a bomb that knocks the cat out still banks what it dug: the relic and the cracked geode are in the result
  local d4 = DD.NewDive(base + 6, { oil = 1e6, paws = 1 })
  steps(d4, 30)
  d4.invuln = 0
  local kr, kc = d4.cat.r + 1, d4.cat.c
  local kc2 = (kc > 1) and kc - 1 or kc + 1
  clearSpecial(d4, d4.cat.r, d4.cat.c, 3)
  d4:SetCell(kr, kc, DD.GEODE_BLOCKS[2].id)
  d4:SetCell(kr, kc2, DD.RELICS[1].block)
  d4:Blast(d4.cat.r, d4.cat.c, 2, "bomb")
  local kres = d4.result
  ck(d4.done and kres and kres.kind == "ko", "the bomb knocks the cat out")
  ck(kres and #kres.relics == 1 and kres.relics[1] == "candle" and #kres.geodes == 1 and kres.geodes[1].grade == 4
    and (kres.relicGlim or 0) > 0, "the knockout's result keeps the relic and the cracked geode")
  -- the chamber's relic (Executus's Ember) is never laid as a block: the chamber finale gives it (M8)
  for s = 1, 200 do
    local dv = DD.NewDive(base * 11 + s, { relicSure = true, rec = 404 })
    if dv.relicPlan then ck(dv.relicPlan.key ~= DD.CHAMBER_RELIC, "no Ember block") end
  end
  local cd = DD.NewDive(base + 7, {})
  steps(cd, 30)
  ck(cd:ChamberRelic() and not cd:ChamberRelic() and cd.relicsFound[1] == "ember", "the chamber finale gives the Ember once")
  ck(not DD.NewDive(base + 7, { relics = { ember = true } }):ChamberRelic(), "not to a cat that has it")

  -- relics: about 1 dive in 25, one the cat hasn't found, in a biome it can reach
  local n, where = 0, true
  for s = 1, 500 do
    local dv = DD.NewDive(base * 7 + s, { rec = 60 })
    if dv.relicPlan then
      n = n + 1
      local rl = DD.RELIC_BY_KEY[dv.relicPlan.key]
      where = where and rl.biome <= DD.BiomeIndex(60) + 1 and DD.BiomeIndex(dv.relicPlan.r) == rl.biome
    end
  end
  ck(n >= 8 and n <= 35 and where, "relics in " .. n .. " dives of 500, in reach: " .. tostring(where))
  local dv = DD.NewDive(base, { relicSure = true, rec = 60, relics = { candle = true } })
  ck(dv.relicPlan and dv.relicPlan.key ~= "candle", "never one the cat has")
  for row = 0, dv.relicPlan.r do dv:Cell(row, 3) end
  ck(dv.relicPlan.placed and dv:Cell(dv.relicPlan.r, dv.relicPlan.c) == DD.RELIC_BY_KEY[dv.relicPlan.key].block, "the relic block is placed")
  local all = {}
  for _, rl in ipairs(DD.RELICS) do all[rl.key] = true end
  ck(DD.NewDive(base, { relicSure = true, rec = 400, relics = all }).relicPlan == nil, "none once every relic is found")
  -- digging the relic
  local rd = DD.NewDive(base + 4, { power = 1e6, swing = 0.05 })
  steps(rd, 30)
  rd:SetCell(rd.cat.r + 1, rd.cat.c, DD.RELICS[2].block)
  rd:Click(rd.cat.c, rd.cat.r + 1)
  steps(rd, 6)
  ck(#rd.relicsFound == 1 and rd.relicsFound[1] == "lamp" and rd.box.events == math.floor(N.RELIC_V * DD.BiomeValue(3)), "a relic dug: the Lockbox")
  rd:FoundRelic(BLOCKS[DD.RELICS[2].block], 1, 1)
  ck(#rd.relicsFound == 1, "a relic once a dive")
  ck(rd:HeadUp().relics[1] == "lamp", "the result carries it")

  -- out of the light: just rock; Ore Sense: geodes from L3, relics from L6
  local sd = DD.NewDive(base + 5, { sense = 3, light = 1 })
  steps(sd, 30)
  local rr = sd.cat.r + 6
  sd:SetCell(rr, 2, DD.GEODE_BLOCKS[2].id); sd:SetCell(rr, 4, DD.RELICS[1].block)
  ck(not sd:Describe(rr, 2):find("Geode", 1, true) and not sd:Describe(rr, 4):find("glints", 1, true), "hidden out of the light")
  local function sensed(L)
    local x = DD.NewDive(base + 5, { sense = L })
    steps(x, 30)
    local r0 = x.cat.r + math.floor(x:LightRadius()) + 2
    local c0 = x.cat.c
    local c1 = c0 > 1 and c0 - 1 or c0 + 1
    x:SetCell(r0, c0, DD.GEODE_BLOCKS[2].id); x:SetCell(r0, c1, DD.RELICS[1].block)
    x:Sense()
    local geo, rel = false, false
    for _, b in ipairs(x.blips) do
      if b.r == r0 and b.c == c0 then geo = true end
      if b.r == r0 and b.c == c1 then rel = b.rare end
    end
    return geo, rel
  end
  local g2a, r2a = sensed(2)
  local g3, r3 = sensed(3)
  local g6, r6 = sensed(6)
  ck(not g2a and g3 and not r3 and g6 and r6, "Ore Sense: geodes from L3, relics from L6")
''' % seed, "dive")


def _bank(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local function fake(t)
    local r = { kind = "headup", ko = false, koFactor = 1, deep = 0, biome = 1, glim = 0, ore = {}, oreBlocks = 0,
                gems = {}, blocks = 0, runSecs = 120, rate = 0, kobolds = 0, finds = {}, fish = {}, used = {} }
    for k, v in pairs(t or {}) do r[k] = v end
    return r
  end
  local function cat(class) T.db.class = class; T.tradeClass = nil end
  cat("WARRIOR")
  local st = T:DeepdelveState()
  -- stats, streaks, best times
  local rep = T:DeepdelveBank(fake({ geodes = { { tier = 2, grade = 1, time = 8.5 }, { tier = 2, grade = 1, time = 9.5 }, { tier = 1, grade = 3, time = 20 } } }))
  ck(st.stats.geodes[1] == 2 and st.stats.geodes[3] == 1, "stats by grade")
  ck(st.geo.perfect == 2 and st.geo.streak == 0 and st.geo.bestStreak == 2, "the Perfect streak: " .. st.geo.streak .. " " .. st.geo.bestStreak)
  ck(near(st.geo.best.coarse, 8.5) and near(st.geo.best.rough, 20), "best times a tier")
  ck(rep.perfectCoins == 5 and rep.coins >= 5, "the first Perfect geode of the day: 5 TapCoins")
  T:DeepdelveBank(fake({ geodes = { { tier = 1, grade = 1, time = 7 } } }))
  ck(st.geo.streak == 1 and near(st.geo.best.rough, 7), "a streak again, a better time")
  cat("PALADIN")
  local rep2 = T:DeepdelveBank(fake({ geodes = { { tier = 1, grade = 1, time = 7 } } }))
  ck(not rep2.perfectCoins, "once a day for the whole account")
  _now = _now + 86400
  rep2 = T:DeepdelveBank(fake({ geodes = { { tier = 1, grade = 1, time = 7 } } }))
  ck(rep2.perfectCoins == 5, "again the next day")
  -- automation never pays it
  _now = _now + 86400
  PG.inIdle = true
  rep2 = T:DeepdelveBank(fake({ geodes = { { tier = 1, grade = 1, time = 7 } } }))
  PG.inIdle = false
  ck(not rep2.perfectCoins, "no TapCoins for the helper")
  -- Trade Gold: geode seconds join the dive's
  ck(DD.GoldSeconds(fake({ geoSecs = 240 })) == DD.GoldSeconds(fake({})) + 240, "geode seconds in the dive's pay")
  _now = _now + 86400
  local gr = T:DeepdelveBank(fake({ geoSecs = 160 }))
  ck(gr.goldSecs == DD.GoldSeconds(fake({})) + 160, "banked: " .. tostring(gr.goldSecs))

  -- the Cabinet: new crystals and relics
  cat("WARRIOR")
  st = T:DeepdelveState()
  rep = T:DeepdelveBank(fake({ crystals = { "c_rosequartz", "nonsense" }, relics = { "candle", "lamp", "nonsense" } }))
  ck(st.cab.c_rosequartz and not st.cab.nonsense and st.relics.candle and st.relics.lamp and not st.relics.nonsense, "the Cabinet keeps them")
  ck(#rep.newCrystals == 1 and #rep.newRelics == 2, "the report lists what is new")
  rep = T:DeepdelveBank(fake({ relics = { "candle" } }))
  ck(#rep.newRelics == 0, "nothing new the second time")
  -- cosmetics: a row of 6, 4 relics (only once the item exists), the title for 18
  local cab = T:DeepdelveCabinet()
  ck(cab.crystals == 1 and cab.relics == 2 and not cab.rows[1].done, "the Cabinet counts")
  for _, c in ipairs(DD.CabinetRow(1)) do st.cab[c.key] = true end
  st.relics.compass, st.relics.idol = true, true
  local rw = {}
  for _, r in ipairs(T:DeepdelveCabinetRewards()) do rw[r.key] = r end
  ck(rw.lantern.earned and not rw.satchel.earned and rw.cartpack.earned and not rw.sulfpick.earned, "earned rewards")
  -- (M8) the Deepdelver's Regalia brought the items into the game: both are given at once
  ck(T.ITEMS.set_ddreg_lantern and T.ITEMS.set_ddreg_cart and T.ITEMS.set_ddreg_lantern.deepdelveSet, "the Regalia's items are in the game")
  T.tradeQuiet = true
  local given = T:DeepdelveCabinetGrant()
  T.tradeQuiet = nil
  ck(#given == 2 and T:Owned("WARRIOR").set_ddreg_lantern and T:Owned("WARRIOR").set_ddreg_cart, "the row and the 4 relics give their cosmetics: " .. #given)
  local srcRec = T:ItemSourceRecord("set_ddreg_lantern", "WARRIOR")
  ck(srcRec and srcRec.first[1] == "Deepdelve", "the source is Deepdelve, like the other Deepdelve items: " .. tostring(srcRec and srcRec.first[1]))
  ck(#T:DeepdelveCabinetGrant() == 0, "once")
  ck(not T:Owned("PALADIN").set_ddreg_lantern, "for this cat only")
  local titled
  local earn = T.EarnTitle
  T.EarnTitle = function(self, t) titled = t end
  for _, c in ipairs(DD.CRYSTALS) do st.cab[c.key] = true end
  T:DeepdelveCabinetGrant()
  T.EarnTitle = earn
  ck(titled == DD.GEODE_TITLE, "all 18 crystals: the title")

  -- save: junk out, merging unions the Cabinet
  st.cab.bogus, st.cab.c_topaz, st.relics[5] = true, "yes", true
  st.geo.best.bogus, st.geo.best.rough, st.geo.streak, st.geo.bestStreak = 3, -1, 4, 1
  st.stats.geodes = { 1, "x", nil, 2 }
  DD.Repair(st)
  ck(not st.cab.bogus and st.cab.c_topaz == nil and st.relics[5] == nil, "junk Cabinet keys go")
  ck(st.geo.best.bogus == nil and st.geo.best.rough == nil and st.geo.bestStreak == 4, "best times and the streak repaired")
  ck(st.stats.geodes[2] == 0 and st.stats.geodes[3] == 0 and st.stats.geodes[4] == 2, "the grade counts repaired")
''', "bank")


def _ui(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  T.db.class = "WARRIOR"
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
  -- the Cabinet tab: after Upgrades, before Maps (M6) and Records
  local order = {}
  for _, t in ipairs(U.HUB_TABS) do order[#order + 1] = t.key end
  ck(table.concat(order, ","):find("upgrades,drills,cabinet,maps,strata,records", 1, true), "the Cabinet tab's place: " .. table.concat(order, ","))
  local st = T:DeepdelveState()
  st.cab.c_rosequartz, st.relics.candle = true, true
  st.stats.geodes = { 3, 2, 1, 0 }
  st.geo.best.rough, st.geo.streak, st.geo.bestStreak = 9.25, 1, 3
  ck(U.SelectHubTab("cabinet"), "select the Cabinet")
  local cp = v.hubPages.cabinet
  ck(cp and cp:IsShown() and #cp.crystals.rows == 3 and #cp.relics.slots == 12, "two shelves")
  ck(cp.crystals.count.text == "1 of 18" and cp.relics.count.text == "1 of 12", "the counts: " .. tostring(cp.crystals.count.text))
  ck(cp.crystals.rows[1].slots[1].got and not cp.crystals.rows[1].slots[2].got and cp.relics.slots[1].got, "found ones light up")
  local lines = {}
  for i = 1, U.CAB_LINES do lines[cp.geodes.left[i].l.text or ""] = cp.geodes.left[i].r.text; lines[cp.geodes.right[i].l.text or ""] = cp.geodes.right[i].r.text end
  ck(lines["Perfect"] == "3" and lines["Geodes opened"] == "6" and lines["Best Perfect streak"] == "3"
    and (lines["Rough Geode"] == "best 9.2 s" or lines["Rough Geode"] == "best 9.3 s"), "the geode box: " .. tostring(lines["Rough Geode"]))
  -- the report row names only what the dive had
  local LN = U.LockboxRowName
  ck(LN({ geoGlim = 20, geodes = { {} }, relics = {} }) == "Lockbox: a geode", "one geode: " .. LN({ geoGlim = 20, geodes = { {} } }))
  ck(LN({ relicGlim = 30, geodes = {}, relics = { "lamp" } }) == "Lockbox: a relic", "a relic alone")
  ck(LN({ geoGlim = 20, relicGlim = 30, hookGlim = 5, geodes = { {}, {} }, relics = { "lamp" } }) == "Lockbox: geodes, a relic and the hook", "all three")
  ck(LN({ geoGlim = 20, geodes = { {}, {} } }, "Sent up, Lockbox") == "Sent up, Lockbox and geodes", "merged, one kind")
  ck(LN({ relicGlim = 30, hookGlim = 5, relics = { "lamp" } }, "Sent up, Lockbox") == "Sent up, Lockbox, a relic and the hook", "merged, two kinds")
  ck(cp.whisper.text:find("All 18 crystals earn", 1, true) and cp.whisper.text:find("Geode Whisperer", 1, true), "the title line: " .. tostring(cp.whisper.text))
  -- a row earned before its item came to the game is given when the Cabinet is looked at
  do
    local keep = {}
    for _, c in ipairs(DD.CabinetRow(1)) do keep[c.key] = st.cab[c.key] or false; st.cab[c.key] = true end
    local had = T.ITEMS.set_ddreg_lantern
    T.ITEMS.set_ddreg_lantern = had or { id = "set_ddreg_lantern", name = "Geode Lantern", slot = "off", rarity = 3 }
    local owned = T:Owned()
    owned.set_ddreg_lantern = nil
    -- the way a player gets it: GrantItem (its RefreshAll runs the Cabinet again), stubs for the noise
    local grants, coins = 0, T.db.coins
    local oldGrant, oldReveal, oldPrint = T.GrantItem, T.ShowLootReveal, T.Print
    T.GrantItem = function(self, it, ...) if it.id == "set_ddreg_lantern" then grants = grants + 1 end return oldGrant(self, it, ...) end
    T.ShowLootReveal = function() end
    T.Print = function() end
    U.RefreshCabinet()
    U.RefreshCabinet()
    T.GrantItem, T.ShowLootReveal, T.Print = oldGrant, oldReveal, oldPrint
    ck(owned.set_ddreg_lantern == 1 and grants == 1, "the Cabinet gives a late cosmetic once when it is looked at: " .. tostring(owned.set_ddreg_lantern) .. " " .. grants)
    ck(T.db.coins == coins, "no salvage coins for a new cosmetic")
    ck(cp.crystals.rows[1].reward.state.text == "Owned", "and shows it owned: " .. tostring(cp.crystals.rows[1].reward.state.text))
    owned.set_ddreg_lantern = nil
    T.ITEMS.set_ddreg_lantern = had
    for k, was in pairs(keep) do st.cab[k] = was or nil end
    U.RefreshCabinet()
    ck(cp.crystals.count.text == "1 of 18" and not cp.crystals.rows[1].slots[2].got, "the Cabinet is put back: " .. tostring(cp.crystals.count.text))
  end
  -- the layout: full fits the Hub, compact stacks
  local tab
  for _, t in ipairs(U.HUB_TABS) do if t.key == "cabinet" then tab = t end end
  local hFull = tab.layout(v, cp, false, U.HUB_W)
  ck(hFull == U.HUB_H and cp.csH + U.CAB_TOP + cp.gbH + 2 * U.CAB_GAPS + 22 <= U.HUB_H, "the full Cabinet fits: " .. tostring(hFull))
  local hC = tab.layout(v, cp, true, 430)
  ck(hC > U.HUB_H and cp.gbH > 189, "compact: one column: " .. tostring(hC))
  tab.layout(v, cp, false, U.HUB_W)
  -- tooltips
  local tips = {}
  local tt = { AddLine = function(_, t) tips[#tips + 1] = t end }
  U.GeodeBoxTip(tt); U.GeodeStressTip(tt)
  for _, row in ipairs(cp.crystals.rows) do for _, s in ipairs(row.slots) do s.scripts.OnEnter(s) end end
  ck(#tips >= 6, "tooltips")
  -- boosts
  for _, b in ipairs(DD.GEODE_BOOSTS) do
    local reg
    for _, tb in ipairs(T.TEST_BOOSTS) do if tb.key == b[1] then reg = tb end end
    ck(reg and reg.group == "Deepdelve" and reg.fn == b[3] and reg.label == b[2], "boost registered under Deepdelve: " .. b[1])
  end
  -- the Records tab: geodes by grade and the best Perfect streak
  ck(U.SelectHubTab("records"), "select Records")
  local rstats = {}
  for _, row in ipairs(v.hubPages.records.boxes[2].rows) do rstats[row.l.text or ""] = row.r.text end
  ck(rstats["Geodes by grade"] == "3 / 2 / 1 / 0" and rstats["Best Perfect streak"] == "3", "the Records tab's geode stats: " .. tostring(rstats["Geodes by grade"]))
  ck(#U.RecordLines("stats") <= U.REC_LINES and 32 + U.REC_LINES * U.REC_LINE_H <= U.REC_BOX_H, "the stats fit their box")
  -- the overlay's right column: its labels fit on one line
  local CW = U.GEO_W - U.GEO_COL - 10
  for _, t in ipairs({ U.GeodeCrackedText(5, 5), "Crystals glow", "Lantern 25 s", "Stress 4 of 4", "Perfect: 14.8 s" }) do
    ck(#t * 6.5 <= CW, "fits the right column: " .. t)
  end
  ck(U.GeodeCrackedText(1, 3) == "Seams open 1 of 3", "the counter counts seams: " .. U.GeodeCrackedText(1, 3))
  -- each label on a row of its own: the Perfect clock under the lantern bar, not beside the lantern's label
  local R = U.GEO_ROW
  ck(R.perfect <= R.bar - 12 and R.stress <= R.perfect - 14 and R.pips <= R.stress - 14 and R.seams <= R.pips - 20
    and R.hint <= R.seams - 14, "the right column's rows do not overlap")
  -- the hint wraps (4 lines at most) and ends above the result's button (hidden in play anyway)
  for _, h in pairs(U.GEO_HINT) do ck(math.ceil(#h * 6.5 / CW) * 13 <= U.GEO_H + R.hint - 10, "the hint fits: " .. h) end
  -- the help card: 3 lines of at most 3 rows each in its 52 px rows
  for i, l in ipairs({ U.GeodeHelpLines({ stressMax = 4 }) }) do
    ck(math.ceil(#l * 6.5 / (U.GEO_W - 40)) <= 3, "help line " .. i .. " fits: " .. #l)
  end
  -- the loot text: a geode lost to time shattered, and a seam the stone showed is explained
  ck(U.GeodeLootText({ grade = 4, why = "time", glim = 0, secs = 0 }):find("The lantern ran out: the geode shattered.", 1, true), "lost to time")
  ck(U.GeodeLootText({ grade = 3, shown = 2, glim = 10, secs = 90 }):find("2 cracks. Each counts as a miss", 1, true), "cracks the stone showed")
  ck(not U.GeodeLootText({ grade = 2, shown = 0, glim = 10, secs = 90 }):find("stone showed", 1, true), "none shown, nothing said")

  ---------------------------------------------------------------- a geode in a dive, on screen
  ck(U.SelectHubTab("dive"), "back to Dive")
  local d = U.StartDive(1)
  ck(d and v.mode == "dive", "a dive")
  for _ = 1, 30 do frame(0.05) end
  T:TestBoost("dd_geode_play")
  ck(d.geo, "the boost opens a geode")
  frame(0.05)
  local O = v.geoO
  ck(O and O.g == d.geo and O:IsOpen(), "the overlay opens")
  ck(O.title.text == d.geo.def.name, "its name: " .. tostring(O.title.text))
  -- the account's first geode: the help card, and the lantern waits for it
  ck(O.help:IsShown() and d.geo.hold and (O.help.lines[1].text or ""):find("pulsing crack", 1, true)
    and (O.help.lines[3].text or ""):find("3 Stress", 1, true), "the help card: " .. tostring(O.help.lines[3].text))
  for _ = 1, 40 do frame(0.05) end
  ck(d.geo.phase == "intro" and d.geo.t == 0, "the lantern waits for Got it")
  ck(T:DeepdelveGeodeHelp(), "not seen until Got it")
  -- the overlay opening again over the same geode (the hub's "Back to your dive") keeps the card up
  U.Attach(d)
  frame(0.05)
  ck(O.help:IsShown() and d.geo.hold, "the card stays up when the overlay opens again")
  T:DeepdelveGeodeHelpSeen()   -- (even once marked seen, a card holding its geode comes back with it)
  U.SetMode("hub"); U.HubDive()
  for _ = 1, 60 do frame(0.05) end
  ck(v.mode == "dive" and O.help:IsShown() and d.geo.hold and d.geo.phase == "intro", "and after the hub and back to the dive")
  O.help.ok.scripts.OnClick(O.help.ok)
  ck(not O.help:IsShown() and not d.geo.hold and not T:DeepdelveGeodeHelp(), "Got it: seen")
  -- a click while the lantern lights says so
  local realIn0 = T.UI.PG.CursorIn
  local saidIntro
  local fAdd0 = O.F.Add
  O.F.Add = function(self, t, ...) saidIntro = t; return fAdd0(self, t, ...) end
  T.UI.PG.CursorIn = function(f) if f == O.area then return 50, 50, true end return realIn0(f) end
  ck(d.geo.phase == "intro" and U.GeodeClick() == nil and saidIntro == "The lantern is lighting", "a click while it lights: " .. tostring(saidIntro))
  T.UI.PG.CursorIn, O.F.Add = realIn0, fAdd0
  for _ = 1, 20 do frame(0.05) end
  ck(d.geo.phase == "play", "the lantern lit")
  ck(O.lanternL.text == "Lantern 25 s" and O.stressL.text == "Stress 0 of 3", "the plain labels: " .. tostring(O.lanternL.text) .. ", " .. tostring(O.stressL.text))
  ck(O.hint.text == U.GEO_HINT.play and O.pulseN == 1, "a crack to follow: " .. tostring(O.hint.text))
  ck((O.perfL.text or ""):match("^Perfect: %d+ s$") and O.perfTick:IsShown(), "the geode's own Perfect clock: " .. tostring(O.perfL.text))
  ck(U.HintLine(d):find("Geode Seams", 1, true), "the status strip")
  -- the cursor over the geode: listening, a tink, a strike
  local realIn = T.UI.PG.CursorIn
  local cx, cy = 0, 0
  T.UI.PG.CursorIn = function(f) if f == O.area then return cx, cy, true end return realIn(f) end
  local s1 = d.geo.segs[1]
  cx, cy = (s1.x1 + s1.x2) / 2 * U.GEO_S, (s1.y1 + s1.y2) / 2 * U.GEO_S
  local played = {}
  local realPS = T.PlaySound
  T.PlaySound = function(self, k) played[#played + 1] = k end
  local earCol
  O.ear.SetVertexColor = function(_, r, g, b) earCol = { r, g, b } end
  frame(0.05)
  T.PlaySound = realPS
  ck(O.onSeam and O.loud > 0.8 and O.tinks == 1, "on a seam: loud, a tink")
  ck(played[#played] == "tink", "the tink has its own sound: " .. tostring(played[#played]))
  ck(O.ear:IsShown() and O.ready and earCol and earCol[1] == 1 and earCol[3] < 0.5, "the glow turns gold right on a seam (sounds on or off)")
  local mx0, my0 = missAt(d.geo)
  cx, cy = mx0 * U.GEO_S, my0 * U.GEO_S
  frame(0.05)
  ck(not O.onSeam and earCol[3] > 0.5 and O.loud < 0.6, "and not off it: " .. tostring(O.loud))
  cx, cy = (s1.x1 + s1.x2) / 2 * U.GEO_S, (s1.y1 + s1.y2) / 2 * U.GEO_S
  frame(0.05)
  O.ear.SetVertexColor = nil
  frame(0.1)
  ck(O.tinks == 1, "the tink waits 0.3 s")
  frame(0.15)
  ck(O.tinks == 2, "then tinks again")
  -- the "Head up?" box over a geode: no listening under it, and its Head Up waits for the geode
  local upOn
  v.confirm.up.SetEnabled = function(_, x) upOn = x end
  local tinks0 = O.tinks
  U.AskClose()
  ck(d.paused and v.blocked and upOn == false, "the box pauses the dive and its Head Up waits")
  for _ = 1, 8 do frame(0.1) end
  ck(O.tinks == tinks0 and not O.onSeam and O.loud == 0, "no listening while the box is open")
  local tips2 = {}
  U.ConfirmUpTip({ AddLine = function(_, t) tips2[#tips2 + 1] = t end })
  ck((tips2[2] or ""):find("Finish the geode first", 1, true), "its tooltip says why")
  U.ConfirmChoice("up")
  ck(not d.done and d.geo and not d.paused and v.mode == "dive", "Head Up there keeps digging instead")
  v.confirm.up.SetEnabled = nil
  ck(not U.CanHeadUp(d), "the panel's Head Up waits too")
  frame(0.35)
  ck(U.GeodeClick() == "crack" and s1.cracked, "a click strikes")
  -- a click that does nothing says why, and costs nothing
  local said = {}
  local fAdd = O.F.Add
  O.F.Add = function(self, t, ...) said[#said + 1] = t; return fAdd(self, t, ...) end
  cx, cy = s1.x1 * U.GEO_S, s1.y1 * U.GEO_S
  ck(U.GeodeClick() == "wait" and said[#said] == "Too quick", "too soon: " .. tostring(said[#said]))
  frame(0.05)
  ck(not O.ready and O.ear:IsShown(), "the glow is grey while the pick is not ready")
  for _ = 1, 10 do frame(0.05) end
  ck(O.ready, "then ready again")
  ck(U.GeodeClick() == "cracked" and said[#said] == "Already open" and d.geo.stress == 0, "on an open seam: " .. tostring(said[#said]))
  frame(0.05)
  ck(O.ready, "the pick stays ready after a click on an open seam")
  O.F.Add = fAdd
  frame(0.05)
  ck(U.DrawSeams(O) >= 1, "the cracked seam is drawn")
  -- play it out
  local g = d.geo
  for _, s in ipairs(g.segs) do
    while not s.cracked and g.phase == "play" do
      cx, cy = (s.x1 + s.x2) / 2 * U.GEO_S, (s.y1 + s.y2) / 2 * U.GEO_S
      U.GeodeClick()
      for _ = 1, 10 do frame(0.05) end
    end
  end
  ck(g.phase == "open" or g.phase == "crystals", "opened: " .. g.phase)
  for _ = 1, 14 do frame(0.05) end
  local c1 = g.crystals[1]
  cx, cy = c1.x * U.GEO_S, c1.y * U.GEO_S
  ck(U.GeodeClick() == true and c1.got, "a crystal clicked")
  for _ = 1, 20 * 8 do frame(0.05) end
  ck(g.phase == "result" and O.loot.text:find("Glimmer", 1, true) and O.done:IsShown(), "the result: " .. tostring(O.loot.text))
  ck(U.GeodeBack() and d.geo == nil, "Back to digging")
  frame(0.05); frame(0.3)
  ck(not O.g, "the overlay closes")
  T.UI.PG.CursorIn = realIn
  -- a relic in the dive: the banner and the fly to the Lockbox
  T:TestBoost("dd_relic_here")
  frame(0.05)
  -- the report: geode lines and the Lockbox row
  local res = d:HeadUp()
  for _ = 1, 80 do frame(0.05) end
  local rep = T.ddReport
  ck(rep and rep.geodes and (rep.geodes[1] or 0) + (rep.geodes[2] or 0) + (rep.geodes[3] or 0) == 1, "the report counts the geode")
  local home = U.HomeLines(rep)
  local hasGeo = false
  for _, l in ipairs(home) do if l:find("Geodes:", 1, true) then hasGeo = true end end
  ck(hasGeo and #home <= U.REPORT_LINES, "a report line for the geodes: " .. table.concat(home, " | "))
  local rowGeo = false
  for _, r in ipairs(v.report.rows) do if (r.l.text or ""):find("a geode", 1, true) and not (r.l.text or ""):find("relic", 1, true) then rowGeo = true end end
  local rl = {}
  for _, r in ipairs(v.report.rows) do rl[#rl + 1] = tostring(r.l.text) .. "=" .. tostring(r.r.text) end
  ck(rowGeo, "the Lockbox row names the geodes: " .. table.concat(rl, ", ") .. " geoGlim " .. tostring(rep.result and rep.result.geoGlim))
  ck(#U.HomeLines({ geodes = { 1, 0, 0, 0 }, newCrystals = { "c_amethyst" }, gold = 100, coins = 5,
    finds = { { name = "Black Diamond" } }, bag = { { mat = "copper", n = 3 } }, smelt = 5, smeltN = 2 }) == U.REPORT_LINES, "never more than 3 lines")
  -- the Kit's lines all stay when they fill the report: the geode count joins a short one
  local full = table.concat(U.HomeLines({ geodes = { 1, 1, 0, 0 }, newCrystals = { "c_amethyst" }, newRelics = { "seal", "mug" },
    gold = 100, coins = 5, bag = { { mat = "copper", n = 3 } }, smelt = 5, smeltN = 2 }), " | ")
  ck(full:find("Into your Bag", 1, true) and full:find("smelted", 1, true) and full:find("Geodes: 1 Perfect, 1 Clean", 1, true),
    "the Kit's lines and the geodes: " .. full)
  for _, l in ipairs(U.HomeLines({ geodes = { 2, 1, 1, 1 }, newCrystals = { "c_amethyst" }, newRelics = { "seal" }, gold = 100 })) do
    ck(#l <= U.REPORT_CHARS, "a geode line that fits: " .. l)
  end
  -- a logout mid-geode on screen
  U.ToHub()
  local d2 = U.StartDive(1)
  for _ = 1, 30 do frame(0.05) end
  T:TestBoost("dd_geode_play")
  frame(0.05)
  ck(v.geoO.g == d2.geo, "the overlay for the next geode")
  ck(not v.geoO.help:IsShown(), "the help card only for the first geode")
  T:DeepdelveForceBank()
  frame(0.05); frame(0.3)
  ck(d2.done and d2.geo == nil and not v.geoO.g, "a logout closes it")

  -- a geode shattered by clicking: the result stays a moment before a click on the stone closes it
  U.ToHub()
  local ds = U.StartDive(1)
  for _ = 1, 30 do frame(0.05) end
  T:TestBoost("dd_geode_play")
  for _ = 1, 20 do frame(0.05) end
  local gs = ds.geo
  local OS = v.geoO
  T.UI.PG.CursorIn = function(f) if f == OS.area then return cx, cy, true end return realIn(f) end
  while gs.phase == "play" do
    local mx, my = missAt(gs)
    cx, cy = mx * U.GEO_S, my * U.GEO_S
    U.GeodeClick()
    for _ = 1, 10 do frame(0.05) end
  end
  ck(gs.phase == "result" and gs.why == "stress" and OS.loot.text:find("Too much Stress", 1, true), "shattered by Stress: " .. tostring(OS.loot.text))
  local live0 = OS.P:Live()
  ck(U.GeodeClick() == nil and ds.geo == gs and OS.g == gs, "a click right after does not hide the result")
  ck(OS.P:Live() > live0, "but the button sparkles")
  for _ = 1, 16 do frame(0.05) end
  ck(U.GeodeClick() == true and ds.geo == nil, "a click a moment later closes it")
  T.UI.PG.CursorIn = realIn
  ds:Finish("headup")
  frame(0.05); frame(0.3)

  -- screen to geode: a click where a seam part is drawn strikes that part, in the full window and in
  -- compact mode (there the box is drawn 1.5 times bigger: about as big on screen as in the full window)
  local K = 438 / 888   -- the compact window's scale (UI_Window.lua: its page width over the Casino's)
  local perUnit = {}
  for _, compact in ipairs({ false, true }) do
    win:SetCompact(compact)
    U.ToHub()
    local dm = U.StartDive(1)
    for _ = 1, 30 do frame(0.05) end
    T:TestBoost("dd_geode_play")
    for _ = 1, 20 do frame(0.05) end
    local gm, OM = dm.geo, v.geoO
    ck(v.compact == compact and near(OM.boxScale, compact and U.GEO_COMPACT_BOX or 1), "the box's scale, compact " .. tostring(compact) .. ": " .. tostring(OM.boxScale))
    -- where DrawSeams draws each line (the area's units: x right, y up from its top left)
    local drawn = {}
    for i, l in ipairs(OM.lines) do
      l.SetPoint = function(_, pt, rel, rp, x, y) drawn[i] = { x, y } end
      l.SetStartPoint = function(_, pt, rel, x, y) drawn[i] = drawn[i] or {}; drawn[i].sx, drawn[i].sy = x, y end
      l.SetEndPoint = function(_, pt, rel, x, y) drawn[i] = drawn[i] or {}; drawn[i].ex, drawn[i].ey = x, y end
    end
    U.DrawSeams(OM)
    local sp = gm.segs[1]
    local at = drawn[1]
    local px, py = at and (at[1] or (at.sx + at.ex) / 2), at and (at[2] or (at.sy + at.ey) / 2)
    -- the area on screen: its top left at (200, 700) in its own units, the scales of the window, the
    -- playfield and the box above it
    local es = (compact and v.fs * K or 1) * OM.boxScale
    perUnit[#perUnit + 1] = es * U.GEO_S
    OM.area.GetLeft = function() return 200 end
    OM.area.GetTop = function() return 700 end
    OM.area.GetWidth = function() return 200 * U.GEO_S end
    OM.area.GetHeight = function() return 200 * U.GEO_S end
    OM.area.GetEffectiveScale = function() return es end
    local realPos = GetCursorPosition
    GetCursorPosition = function() return (200 + (px or 0)) * es, (700 + (py or 0)) * es end
    local x, y = T.UI.PG.CursorIn(OM.area)
    local mx, my = (sp.x1 + sp.x2) / 2, (sp.y1 + sp.y2) / 2
    ck(px and near(x / U.GEO_S, mx, 1e-6) and near(y / U.GEO_S, my, 1e-6), "the drawn seam maps back to the geode, compact " .. tostring(compact))
    ck(U.GeodeClick() == "crack" and sp.cracked, "a click on the drawn seam strikes it, compact " .. tostring(compact))
    -- a click a little off the line (inside the strike radius) still strikes the next part
    local nx = sp.next
    if nx then
      for _ = 1, 12 do frame(0.05) end
      local qx, qy = ((nx.x1 + nx.x2) / 2 + 6) * U.GEO_S, ((nx.y1 + nx.y2) / 2) * U.GEO_S
      GetCursorPosition = function() return (200 + qx) * es, (700 - qy) * es end
      local r2 = U.GeodeClick()
      ck(r2 == "crack" or r2 == "chip" or DD.SegDist(nx, (nx.x1 + nx.x2) / 2 + 6, (nx.y1 + nx.y2) / 2) > gm.strikeR, "6 units off the line still strikes, compact " .. tostring(compact) .. ": " .. tostring(r2))
    end
    GetCursorPosition = realPos
    OM.area.GetLeft, OM.area.GetTop, OM.area.GetWidth, OM.area.GetHeight, OM.area.GetEffectiveScale = nil, nil, nil, nil, nil
    for _, l in ipairs(OM.lines) do l.SetPoint, l.SetStartPoint, l.SetEndPoint = nil, nil, nil end
    dm:Finish("headup")
    frame(0.05); frame(0.3)
  end
  win:SetCompact(false)
  ck(perUnit[2] >= perUnit[1] * 0.9, string.format("compact draws the geode about as big on screen: %.3f vs %.3f px a unit", perUnit[2], perUnit[1]))

  -- the boosts run
  U.ToHub()
  local d3 = U.StartDive(1)
  for _ = 1, 30 do frame(0.05) end
  local bc = d3.cat
  ck(T:TestBoost("dd_geode_here") and BLOCKS[d3:Cell(bc.r + 1, math.max(1, bc.c))].kind == "geode", "a geode under the cat")
  ck(T:TestBoost("dd_relic_here") and BLOCKS[d3:Cell(bc.r + 1, math.max(1, bc.c))].kind == "relic", "a relic under the cat")
  ck(T:TestBoost("dd_geode_play") and d3.geo and d3.geo.phase == "intro", "open a geode now")
  local g1 = d3.geo
  for _ = 1, 3 do d3.geo:Step(0.05) end
  local ph1, t1 = g1.phase, g1.pt
  T:TestBoost("dd_geode_play")
  ck(d3.geo == g1 and g1.phase == ph1 and g1.pt == t1, "only one geode at a time: the first one is left alone")
  ck(T:TestBoost("dd_geode_show"), "show the seams")
  local allHint = true
  for _, sg in ipairs(d3.geo.segs) do if not sg.hint then allHint = false end end
  ck(allHint, "every seam part shows")
  d3:Finish("headup")
  T:TestBoost("dd_cabinet_fill")
  ck(T:DeepdelveCabinet().crystals == 18 and T:DeepdelveCabinet().relics == 12, "fill the Cabinet")
  T:TestBoost("dd_cabinet_empty")
  ck(T:DeepdelveCabinet().crystals == 0 and st.stats.geodes[1] == 0, "empty the Cabinet")
  T:TestBoost("dd_relic_next")
  ck(T:DeepdelveLoadout(1).relicSure, "a relic in the next dive")
  T:TestBoost("dd_ear_max")
  ck(st.up.ear == 6 and T:DeepdelveLoadout(1).ear == 6, "the Ear in the loadout")
''', "ui")


def _art():
    import importlib.util
    from PIL import Image
    spec = importlib.util.spec_from_file_location("mkdd", os.path.join(ROOT, "tools", "make_deepdelve_art.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    bad = []
    keys = set()
    for b, lst in m.ATLAS.items():
        for k, n in lst:
            keys.add(k)
        if sum(n for _, n in lst) > 64:
            bad.append("atlas %d is full" % b)
    for k in ("geode_topsoil", "geode_copper", "geode_deadmines", "geode_silverstream", "geode_uldaman", "geode_cauldron",
              "relic_candle", "relic_lamp", "relic_compass", "relic_idol", "relic_seal"):
        if k not in keys:
            bad.append("no tile for " + k)
    for name, size in (("geode_table", (512, 512)), ("geode_shell", (256, 256)), ("geode_inside", (256, 256)), ("crystal", (64, 64))):
        p = os.path.join(ROOT, "Art", "deepdelve", name + ".tga")
        if not os.path.exists(p):
            bad.append("missing " + name)
            continue
        im = Image.open(p)
        if im.size != size:
            bad.append("%s is %s" % (name, im.size))
    if bad:
        raise AssertionError("deepdelve geode art: " + "; ".join(bad))


def _text():
    bad = []
    for fn in ("DeepdelveGeode.lua", "UI_DeepdelveGeode.lua", "UI_DeepdelveCabinet.lua"):
        path = os.path.join(ROOT, fn)
        src = open(path, encoding="utf-8").read()
        for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', src):
            s = m.group(1)
            if "!" in s and " " in s and not s.startswith("^"):
                bad.append("%s: %s" % (fn, s))
        if "—" in src:
            bad.append(fn + ": an em dash")
    data = open(os.path.join(ROOT, "DeepdelveData.lua"), encoding="utf-8").read()
    if "—" in data:
        bad.append("DeepdelveData.lua: an em dash")
    for m in re.finditer(r'lore = "((?:[^"\\]|\\.)*)"', data):
        if "!" in m.group(1):
            bad.append("lore: " + m.group(1))
    notes = open(os.path.join(ROOT, "notes", "1.7.17", "deepdelve.md"), encoding="utf-8").read()
    bullets = [l for l in notes.splitlines() if l.startswith("- ")]
    if not (2 <= len(bullets) <= 6) or "—" in notes or "!" in notes or "geode" not in notes.lower() or "Cabinet" not in notes:
        bad.append("notes: %d bullets, geodes and the Cabinet named" % len(bullets))
    if bad:
        raise AssertionError("deepdelve geode text: " + "; ".join(bad))

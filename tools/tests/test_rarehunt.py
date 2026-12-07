# 1.8.0 The Rare Hunt, the Skinning mini-game (HuntData.lua, HuntField.lua, Hunt.lua, HuntArt.lua,
# UI_Hunt.lua, UI_HuntCamp.lua) and its hooks (the rare-find hook in Workshop.lua, the Masterwork bonus
# and used lists, the Professions page card in the Hunting Grounds, the Compendium's source lines).
# Data: nine beasts on nine grounds, their trophies (and Albino versions) with art, the tabard,
# sixteen upgrades on six camp tiers, grades best first.
# Field: every beast's trail, stalk and cut can be played to a Perfect by a careful player; a careless
# dash makes the beast flee, and a snare across its escape path catches it at Ragged; wrong prints
# cost seconds; snow, decoys, the dark, the walker, two heads and the sensing ring work as told.
# Rules: who plays (skinning cats) and the one free practice hunt for the rest; leads (3, every 3 hours,
# Lead Sense, Mastery 10), 5 hunts a day; beasts need the ground reached; gold is seconds of the cat's
# own income through ONE EarnGold (Renown applied there, once), 1,200 seconds a day, Albinos double up
# to 480; rare finds (Pristine and Perfect only, 2 a day per cat, 3 per account), reputation 600 a day;
# Perfect Pelts and the Masterwork bonus; the Pack (2 a day, its own 160 s pool and 60 reputation,
# never a find); Camp Scouts (a fifth of the best Cold Trail pace at most, the cache's hours, Spoor
# only); Cold Trails and the Trail Streak; Seasons, Stars and Lodge Mastery (rank gates, TapCoins once
# per account, keeps, the tabard, the titles); trophies once per account; Patronage with Renown
# points; merge; repair of broken saves; Trade Quest counters; test boosts and the day reset.
# UI: the card in the Hunting Grounds (and the free hunt's offer in the other families' spots), the takeover and its four tabs, a whole hunt with the cursor, the result
# card, Cold Trails from the field, no new textures once warm, buying, closing a Season, Patronage,
# the locked card and the free practice hunt, closing the view mid-hunt.
# Plain text: no exclamation marks or em dashes in player-facing strings and the notes.
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")


def check(seed, load_addon):
    _data(seed, load_addon)
    _field(seed, load_addon)
    _rules(seed, load_addon)
    _economy(seed, load_addon)
    _idle(seed, load_addon)
    _season(seed, load_addon)
    _saves(seed, load_addon)
    _ui(seed, load_addon)
    _review(seed, load_addon)
    _gates(seed, load_addon)
    _final(seed, load_addon)
    _text()
    print("rare hunt section (beasts, trophies and art, upgrades and tiers; every beast huntable to a Perfect, "
          "careless stalks flee, snares, wrong prints; who plays and the free practice hunt, leads and 5 hunts "
          "a day, ground gates; gold in income seconds with Renown once and the 1,200 s cap, Albinos, rare finds "
          "per cat and per account, reputation, Perfect Pelts; the Pack, Camp Scouts and the cache, Cold Trails "
          "and the streak; Seasons, Stars, Lodge Mastery, trophies once, Patronage; merge, repair, quests, "
          "boosts; the Hunting Grounds card, takeover, a hunt with the cursor, tabs, pools, locked card; a hunt pays the cat "
          "that started it, an uncut pelt is Ragged, no scrubbing for accuracy, Mastery when the rank comes, the "
          "cache banked on open, the model reloaded, a quiet HUD; grounds reached stay open after a sale, the unlock boost, Elder Trails as a tier, a guarded tick; the reach of a cat that never opened the game, leather after a sale, "
          "the pack note on a first open, the help before the locked card, the result card after the stamp, Hunt again "
          "or a Cold Trail, the knife's slip, the watched half, a quiet frame, the compact view; plain text): "
          "all checks passed")


PRELUDE = r'''
  local T = TapCatForever
  local PG, H = T.PG, T.HUNT
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function near(a, b, eps) return math.abs((a or 0) - (b or 0)) <= (eps or 1e-6) * math.max(1, math.abs(b or 0)) end
  _now = 1900000000 - 1900000000 % 86400 + 3600
  time = function() return _now end
  GetServerTime = function() return _now end
  T:SetClass("HUNTER")
  T.GatherIncome = function(self, fam) return fam == "skinning" and 1000 or 0 end
  T.SpotUnlocked = function() return true end
  H.ALBINO = 0   -- (Albinos only where a check asks for one)
  -- (Fresh Tracks: the Hunter has owned two hunting grounds; _rules checks the gate itself)
  if not T:ProfState().huntReach then T:ProfState().huntReach = 2 end
  local function reach(n) T:HuntState().reach = math.max(T:HuntState().reach, n) end
  -- the trail like a player reads it: sniff every print, click the freshest one that points ahead
  local function TRACK(h, wrongFirst)
    local tr = h.trail
    local guard = 0
    while not tr:Done() and guard < 50 and h.phase == "track" do
      guard = guard + 1
      if tr.style.dark then for _, p in ipairs(tr.prints) do tr:Reveal(p.x, p.y) end end
      for i = 1, #tr.prints do tr:Hover(i, 0.32); H.Step(h, 0.32) end
      local best, bi, worst = -1, nil, nil
      for i, p in ipairs(tr.prints) do
        local r = tr:Reading(i)
        if r and not p.flip and r > best then best, bi = r, i end
        if r and not p.correct then worst = i end
      end
      if wrongFirst and worst then tr:Click(worst); wrongFirst = false end
      tr:Click(bi)
    end
    H.Step(h, 0.01)
  end
  -- the stalk: careful (creep at a quiet pace only while it is safe) or careless (dash at it)
  local function STALK(h, careless, snare)
    local s = h.stalk
    local dt = 1 / 30
    local guard = 0
    if snare then s:SetSnare((s.beast.x + s.exit.x) / 2, (s.beast.y + s.exit.y) / 2) end
    if careless then s.bushes = {} end   -- (a dash across the open)
    while h.phase == "stalk" and guard < 30 * 200 do
      guard = guard + 1
      if careless then s:Lead(s.mark.x, s.mark.y, dt)
      elseif s:InMark() then
        s:Pounce(s.beast.x, s.beast.y - 30)
      else
        local st = s.style
        local tx, ty = s.mark.x, s.mark.y
        local go = s.state == "idle" and s.timer > 0.8
        if st.heads then
          -- two heads: move in the half nobody watches, cross over while they switch
          if s.state == "warn" then go = true
          elseif s.state == "look" and s:Half() ~= s.watch then
            go = true
            if s.watch == "top" then ty = math.max(ty, H.LANE_MID + 4) else ty = math.min(ty, H.LANE_MID - 4) end
          else go = false end
        end
        if st.walker and not s:Hidden() and (s.state ~= "idle" or s.timer < 3) then
          -- be inside a bush before he walks
          local bb, bd = nil, 1e9
          for _, b in ipairs(s.bushes) do
            local d = math.sqrt((b.x - s.cat.x) ^ 2 + (b.y - s.cat.y) ^ 2)
            if d < bd then bb, bd = b, d end
          end
          tx, ty, go = bb.x, bb.y, true
        end
        if go then
          local dx, dy = tx - s.cat.x, ty - s.cat.y
          local d = math.sqrt(dx * dx + dy * dy)
          local k = math.min(d, 20) / math.max(d, 1e-9)
          s:Lead(s.cat.x + dx * k, s.cat.y + dy * k, dt)
        else s:Lead(nil) end
      end
      H.Step(h, dt)
    end
  end
  -- the cut: along the line, `off` units to the side, 3 units a 60th of a second
  local function SKIN(h, off)
    local k = h.skin
    local x, y = k:PointAt(k.progress)
    k:Press(x, y)
    local s, guard = k.progress, 0
    while h.phase == "skin" and guard < 5000 do
      guard = guard + 1
      s = math.min(k.len, s + 3)
      local px, py = k:PointAt(s)
      if not k.holding then local qx, qy = k:PointAt(k.progress); k:Press(qx, qy) end
      k:Move(px, py + (off or 0))
      H.Step(h, 1 / 60)
    end
  end
  local function HUNT(key, opts)
    opts = opts or {}
    local h, why = T:HuntStart(key or "humar", opts)
    if not h then return nil, why end
    TRACK(h, opts.wrong)
    if h.phase == "stalk" then STALK(h, opts.careless, opts.snare) end
    if h.phase == "skin" then SKIN(h, opts.off) end
    return T:HuntFinish(h), h
  end
  local function TRAIL(wrong)
    local ct = T:HuntTrailStart()
    if not ct then return nil end
    TRACK(ct, wrong)
    return T:HuntTrailFinish(ct), ct
  end
  local function newDay()
    _now = _now + 86400
    PG.ResetDaily(T)
  end
'''


def _run(lua, body, what):
    r = lua.execute(PRELUDE + body + "\n  return table.concat(fails, '; ')")
    if r:
        raise AssertionError("rare hunt %s: %s" % (what, r))


def _data(seed, load_addon):
    lua = load_addon()
    _run(lua, r'''
  ck(#H.BEASTS == 9, "nine beasts")
  local grounds, keys = {}, {}
  for i, b in ipairs(H.BEASTS) do
    ck(b.ground == i and not grounds[b.ground], "one beast a ground " .. b.key); grounds[b.ground] = true
    ck(not keys[b.key], "unique " .. b.key); keys[b.key] = true
    ck(b.name and b.zone and b.lore and b.tip and b.display and b.icon and b.pelt and b.cut and b.style, "fields " .. b.key)
    ck(({ paw = 1, claw = 1, foot = 1, dino = 1, drop = 1, hound = 1, bug = 1 })[b.print], "a print cell " .. b.key)
    for _, pale in ipairs({ false, true }) do
      local it = H.TrophyItem(b, pale)
      ck(it and it.source == "rarehunt" and it.slot == b.trophy.slot, "trophy item " .. b.key .. tostring(pale))
      ck(it and T.VEC and T.VEC["cos:" .. it.art .. ":f"], "trophy art " .. b.key .. tostring(pale))
      ck(it and it.rarity == (pale and 5 or 4), "rarity " .. b.key)
    end
  end
  -- the style each beast is told to have
  local want = { razormaw = "decoy", grizzlegut = "snow", duskwing = "dark", kingmosh = "walker", magmadar = "heads", huhuran = "pulse" }
  for k, f in pairs(want) do ck(H.BEAST_BY_KEY[k].style[f], "style " .. k .. " " .. f) end
  local tab = T.ITEMS[H.TABARD.id]
  ck(tab and tab.slot == "chest" and T.VEC["cos:" .. tab.art .. ":f"], "the tabard")
  ck(T.ITEM_SOURCE_LINES.rarehunt and T.ITEM_SOURCE_LINES.rarehunt(T, tab)[1]:find("Mastery 15"), "the Compendium source line")
  ck(#H.UPGRADES == 16, "sixteen upgrades")
  ck(#H.TIERS == 6, "six camp tiers")
  for _, u in ipairs(H.UPGRADES) do
    ck(u.tier >= 1 and u.tier <= 6 and u.max >= 1 and u.base > 0 and u.growth >= 1 and u.text and u.icon, "upgrade " .. u.key)
  end
  for i = 2, #H.GRADES do
    local a, b = H.GRADES[i - 1], H.GRADES[i]
    ck(a.min > b.min and a.secs > b.secs and a.mult > b.mult and a.leather > b.leather, "grades best first " .. b.key)
  end
  ck(H.GRADES[1].secs <= H.GOLD_HUNT_MAX and H.GRADES[1].secs * 2 == H.GOLD_HUNT_MAX, "an Albino Perfect is the 480 s top")
  ck(#H.PATRONAGE == 4, "four Patronage pieces")
''', "data")


def _field(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  -- every beast: a careful hunt is a Perfect (Elder too, from Lodge Mastery 10)
  reach(9)
  local st = T:HuntState()
  for _, b in ipairs(H.BEASTS) do
    for _, elder in ipairs({ false, true }) do
      st.leads = 3; st.pg.d = {}
      if elder then st.mastery = 10 else st.mastery = 0 end
      local res, h = HUNT(b.key, { elder = elder })
      ck(res and res.outcome == "skinned", "a careful hunt skins " .. b.key .. tostring(elder) .. ": " .. tostring(res and res.outcome) .. " alert " .. tostring(h and h.stalk and h.stalk.alert))
      ck(res and res.grade and res.grade.key == "perfect", "Perfect " .. b.key .. tostring(elder) .. ": " .. tostring(res and res.score))
    end
  end
  st.mastery = 0
  -- a careless dash: the beast flees (the lead is spent, some Spoor from the trail)
  st.leads = 3; st.pg.d = {}
  local s0 = st.spoor
  local res = HUNT("humar", { careless = true })
  ck(res.outcome == "fled" and not res.grade and (res.gold or 0) == 0, "a careless stalk flees: " .. tostring(res.outcome))
  ck(st.spoor > s0 and res.spoor > 0, "the trail still pays a little Spoor")
  -- the Snare Line: a snare across the escape path catches it at Ragged
  st.up.snare = 1
  local res2 = HUNT("humar", { careless = true, snare = true })
  ck(res2.outcome == "snared" and res2.grade.key == "ragged" and res2.gold > 0, "snared at Ragged: " .. tostring(res2.outcome))
  st.up.snare = nil
  -- wrong prints cost 4 seconds each and lower the trail's grade
  local tr = H.NewTrail(H.BEASTS[1], { seed = 5 })
  local wrong
  for i, p in ipairs(tr.prints) do if not p.correct then wrong = i end end
  ck(tr:Click(wrong) == "wrong" and tr.penalty == H.WRONG_SECS and tr:Click(wrong) == nil, "a wrong print, once")
  -- a raptor's decoy is as fresh as the real print but points back
  local tr2 = H.NewTrail(H.BEAST_BY_KEY.razormaw, { seed = 9 })
  local dec, right
  for i, p in ipairs(tr2.prints) do if p.decoy then dec = p end if p.correct then right = p end end
  ck(dec and dec.flip and dec.fresh >= right.fresh and not right.flip, "a decoy points back")
  -- bats: no prints until the cat sniffs near them
  local tr3 = H.NewTrail(H.BEAST_BY_KEY.duskwing, { seed = 3 })
  ck(not tr3.prints[1].seen and tr3:Click(1) == nil and tr3:Reveal(tr3.prints[1].x, tr3.prints[1].y) >= 1 and tr3.prints[1].seen, "the dark")
  -- snow: the readings blur toward the same faint smell as time goes by (the order stays)
  local tr4 = H.NewTrail(H.BEAST_BY_KEY.grizzlegut, { seed = 4 })
  for i = 1, #tr4.prints do tr4:Hover(i, 0.5) end
  local r0 = tr4:Reading(tr4.right)
  tr4:Step(5)
  local r1 = tr4:Reading(tr4.right)
  ck(r1 < r0 and r1 > 0.45, "snow fades the scent")
  -- Tracker's Instinct (Lodge Mastery 5): a shimmer after 2 seconds of sniffing
  local tr5 = H.NewTrail(H.BEASTS[1], { seed = 6, instinct = true })
  tr5:Hover(1, 1.5); ck(not tr5.shimmer, "no shimmer yet"); tr5:Hover(2, 0.6); ck(tr5.shimmer, "the shimmer")
  -- two heads: only the watched half is seen
  local s = H.NewStalk(H.BEAST_BY_KEY.magmadar, { seed = 2 })
  s.state, s.watch = "look", "top"
  s.cat.y = H.LANE_TOP + 5; ck(s:Watched(), "the top head sees the top half")
  s.cat.y = H.LANE_BOT - 5; ck(not s:Watched(), "but not the bottom half")
  -- ... and only while they look (the screen tints the half then): the first quiet seconds are safe
  for _, half in ipairs({ "top", "bottom" }) do
    local s2 = H.NewStalk(H.BEAST_BY_KEY.magmadar, { seed = 2 })
    s2.watch, s2.bushes = half, {}
    ck(s2.state == "idle" and s2.timer > 2, "two heads start idle")
    s2.cat.y = half == "top" and H.LANE_TOP + 10 or H.LANE_BOT - 10
    s2.target.y = s2.cat.y
    ck(not s2:Watched(), "nobody watches during the idle " .. half)
    for _ = 1, 60 do s2:Lead(s2.cat.x + 8, s2.cat.y, 1 / 30); s2:Step(1 / 30) end
    ck(s2.state == "idle" and s2.alert == 0, "a slow creep in the first seconds is unseen " .. half .. ": " .. s2.alert)
  end
  -- the paw mark: a press on it (or just past its edge) leads the cat, it is never a failed pounce
  local pm = H.NewStalk(H.BEASTS[1], { seed = 3 })
  local mk = pm.mark
  for _, dx in ipairs({ 0, mk.r - 2, mk.r + 6 }) do
    ck(pm:Pounce(mk.x + dx, mk.y) == nil and pm.alert == 0, "a press on the mark is no pounce " .. dx)
  end
  ck(pm:Pounce(pm.beast.x, pm.beast.y - 30) == "far" and pm.alert > 0, "a press on the beast from afar is")
  pm.alert = 0; pm.cat.x, pm.cat.y = mk.x, mk.y
  ck(pm:Pounce(pm.beast.x, pm.beast.y - 30) == "pounce", "from the mark it is a pounce")
  -- prints of one step never overlap, also with five or six of them (Huhuran, Elder trails)
  for _, b in ipairs(H.BEASTS) do
    for _, elder in ipairs({ false, true }) do
      for sd = 1, 12 do
        local t = H.NewTrail(b, { seed = sd * 7, elder = elder })
        for _ = 1, t.steps do
          for i = 1, #t.prints do
            local p = t.prints[i]
            ck(p.y >= H.LANE_TOP and p.y <= H.LANE_BOT and p.x > 0 and p.x < H.FW, "a print inside the lane " .. b.key)
            for j = i + 1, #t.prints do
              local q = t.prints[j]
              local d = math.sqrt((p.x - q.x) ^ 2 + (p.y - q.y) ^ 2)
              ck(d >= H.PRINT_GAP - 0.5, string.format("prints apart %s n=%d: %.1f", b.key, #t.prints, d))
            end
          end
          t:Click(t.right)
        end
      end
    end
  end
  -- the devilsaur: walking at you while you're in the open raises Alert, in a bush much less
  local w = H.NewStalk(H.BEAST_BY_KEY.kingmosh, { seed = 2 })
  w.state, w.timer = "walk", 5
  w:Step(1)
  local open = w.alert
  local w2 = H.NewStalk(H.BEAST_BY_KEY.kingmosh, { seed = 2 })
  w2.state, w2.timer = "walk", 5
  w2.cat.x, w2.cat.y = w2.bushes[1].x, w2.bushes[1].y; w2.target.x, w2.target.y = w2.cat.x, w2.cat.y
  w2:Step(1)
  ck(open > 0.3 and w2.alert < open * 0.3 and w.beast.x < 515, "the walker: " .. open .. " " .. w2.alert)
  -- the sensing ring: moving when it passes is felt, holding still is not
  local q = H.NewStalk(H.BEAST_BY_KEY.huhuran, { seed = 2 })
  q.state, q.timer, q.ring = "pulse", 3, 0
  q.bushes = {}
  q:Lead(q.cat.x + 30, q.cat.y, 1 / 30)
  for _ = 1, 90 do q:Lead(q.cat.x + 30, q.cat.y, 1 / 30); q:Step(1 / 30) end
  ck(q.ringHit and q.alert >= H.RING_HIT * 0.5, "the ring finds a moving cat")
  -- the leash: a cursor near the cat is a quiet creep, far ahead a noisy dash
  local l = H.NewStalk(H.BEASTS[1], { seed = 1 })
  l:Lead(l.cat.x + 20, l.cat.y, 1 / 30); l:Step(1 / 30)
  ck(l.speed < H.CALM and l.alert == 0, "a quiet creep")
  l:Lead(l.cat.x + 300, l.cat.y, 1 / 30); l:Step(1 / 30)
  ck(l.speed > H.CALM and l.alert > 0, "a dash is heard")
  -- the cut: off the line nicks the hide, far off drops the knife
  local k = H.NewSkin(H.BEASTS[1], { seed = 1 })
  local x, y = k:PointAt(0)
  ck(not k:Press(x + 60, y) and k:Press(x, y), "press on the knife")
  for d = 3, 60, 3 do local px, py = k:PointAt(d); k:Move(px, py + k.tol * 2) end
  ck(#k.nicks >= 1 and k.holding, "nicks beside the line")
  local px, py = k:PointAt(70); k:Move(px, py + k.tol * 5)
  ck(not k.holding, "the knife slips far off the line")
''', "field")


def _rules(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  -- who plays: Rogue, Druid, Hunter and Shaman
  for _, cl in ipairs({ "ROGUE", "DRUID", "HUNTER", "SHAMAN" }) do T:SetClass(cl); ck(T:HuntOpen(), "open for " .. cl) end
  T:SetClass("WARRIOR")
  ck(not T:HuntOpen(), "a warrior cat doesn't hunt")
  ck(not T:HuntStart("humar"), "no real hunt")
  ck(not T:HuntTrailStart(), "no Cold Trail")
  local coins, st = T.db.coins, T:HuntState()
  local res = HUNT("humar", { practice = true })
  ck(res and res.practice and res.grade and (res.spoor or 0) == 0 and (res.gold or 0) == 0, "the free practice hunt pays nothing")
  ck(st.freeTry and st.spoor == 0 and T.db.coins == coins, "used, and nothing paid")
  ck(not T:HuntStart("humar", { practice = true }), "only one")
  ck(not T:HuntBuy("nose"), "a warrior buys nothing")
  -- leads: 3 stored, one a hunt, a new one every 3 hours; 5 hunts a day
  T:SetClass("HUNTER")
  local n, mx = T:HuntLeads()
  ck(n == 3 and mx == 3, "3 leads to start: " .. n)
  -- Fresh Tracks: a skinning cat hunts once it owns two hunting grounds (the free practice is not for it)
  local ps = T:ProfState()
  ps.huntReach, st.reach = nil, 0
  local h0, w0 = T:HuntStart("humar")
  ck(not h0 and w0:find("two hunting grounds") and w0:find("Wetlands Raptors"), "no hunt before two grounds: " .. tostring(w0))
  ck(not T:HuntTrailStart(), "no Cold Trail before two grounds")
  ck(not T:HuntStart("humar", { practice = true }), "no practice hunt for a skinning cat")
  ck(T:HuntTier() == 1 and not T:HuntUpgradeOpen("nose"), "Fresh Tracks still closed")
  ps.ops = ps.ops or {}; ps.ops.skinning = ps.ops.skinning or {}
  ps.ops.skinning[2] = { n = 1 }
  ck(T:HuntReady() and T:HuntUpgradeOpen("nose"), "two grounds: Fresh Tracks")
  ps.ops.skinning[2] = nil
  ck(T:HuntReady() and ps.huntReach == 2, "and it stays after a sale")
  for _ = 1, 3 do ck(HUNT("humar"), "a hunt") end
  ck(T:HuntLeads() == 0, "all used")
  local h, why = T:HuntStart("humar")
  ck(not h and why:find("lead"), "no lead, no hunt")
  _now = _now + 3 * 3600
  ck(T:HuntLeads() == 1, "a lead after 3 hours")
  ck(HUNT("humar"), "the fourth hunt")
  T:HuntAddLead(3)
  ck(HUNT("humar") and T:HuntsLeft() == 0, "the fifth")
  local h2, why2 = T:HuntStart("humar")
  ck(not h2 and why2:find("5 times"), "5 hunts a day: " .. tostring(why2))
  ck(TRAIL(), "Cold Trails have no limit")
  newDay()
  ck(T:HuntsLeft() == 5, "a new day")
  -- Lead Sense and Lodge Mastery 10 store more
  st = T:HuntState()
  st.up.sense = 1; ck(H.LeadMax(st) == 4, "Lead Sense"); st.mastery = 10; ck(H.LeadMax(st) == 5, "Mastery 10"); st.mastery = 0; st.up.sense = nil
  -- leads stored above the max (Lead Sense reset by a Season close) stay until spent, none come meanwhile
  st.leads, st.leadT = 4, _now
  _now = _now + 3 * 3600
  local nl, ml = T:HuntLeads()
  ck(nl == 4 and ml == 3, "a 4th lead outlives Lead Sense: " .. nl)
  T:HuntAddLead(1)
  ck(st.leads == 4, "a rare find adds none over the max, and takes none away")
  st.leads = 99; H.def.repair(st); ck(st.leads == H.LEAD_MAX + 2, "junk leads trimmed")
  st.leads, st.leadT = 3, _now
  -- a rare find skinned by hand brings a lead
  st.leads, st.leadT = 0, _now
  for _, fn in ipairs(T.RARE_FIND_HOOKS) do fn(T, { fam = "skinning" }) end
  ck(T:HuntLeads() == 1, "a lead from a rare find")
  -- beasts need their hunting ground reached (and kept after a sale)
  st.reach = 0; T:ProfState().huntReach = nil
  ck(not T:HuntBeastOpen("razormaw") and T:HuntBeastOpen("humar"), "ground 1 only")
  local s = T:ProfState()
  s.ops = s.ops or {}; s.ops.skinning = s.ops.skinning or {}
  s.ops.skinning[4] = { n = 1 }
  ck(T:HuntBeastOpen("grizzlegut") and T:HuntState().reach == 4, "owning ground 4 opens beasts 1 to 4")
  s.ops.skinning[4] = nil
  ck(T:HuntBeastOpen("grizzlegut"), "still open after a sale")
  ck(H.BestBeast(T).key == "grizzlegut", "the best open beast")
  -- Elder Trails need Lodge Mastery 10
  local e, ew = T:HuntStart("humar", { elder = true })
  ck(not e and ew:find("Mastery 10"), "no Elder before Mastery 10")
  -- tiers: the Camp after a first hunt, the Kennel at 10,000 Spoor this Season, the Lodge with a Perfect
  local fresh = T:HuntState()
  ck(T:HuntTier() >= 2, "the Camp after the first hunt")
  ck(T:HuntUpgradeOpen("nose") and T:HuntUpgradeOpen("scouts") and not T:HuntUpgradeOpen("pack"), "tier gates")
  fresh.season = 1e4
  ck(T:HuntTier() >= 3, "the Kennel")
  fresh.season = 2.5e5
  ck(T:HuntTier() == 4, "the Trophy Lodge (a Perfect was hunted)")
  fresh.season = 5e6
  ck(T:HuntTier() == 4 and not T:HuntUpgradeOpen("pack"), "the Pack needs Mastery 3")
  fresh.mastery = 3
  ck(T:HuntTier() == 5 and T:HuntUpgradeOpen("pack"), "the Pack")
  -- buying: costs grow, Spoor is spent, the top level stops
  fresh.spoor = 1e9
  local c1 = T:HuntUpgradeCost("nose")
  ck(T:HuntBuy("nose") and fresh.up.nose == 1 and T:HuntUpgradeCost("nose") > c1, "buy Keen Nose")
  ck(T:HuntBuy("streak") and not T:HuntBuy("streak"), "one-time upgrades once")
  fresh.spoor = 0
  local ok, why3 = T:HuntBuy("lore")
  ck(not ok and why3:find("Spoor"), "not enough Spoor")
''', "rules")


def _economy(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local st = T:HuntState()
  local calls = {}
  local realEarn = T.EarnGold
  T.EarnGold = function(self, n, plain) calls[#calls + 1] = n; return realEarn(self, n, plain) end
  -- a Perfect: 240 s of the cat's own skinning income in ONE EarnGold, Renown applied there once
  local ps = T:ProfState()
  ps.renown = 100
  local g0 = ps.gold
  local res = HUNT("humar")
  ck(res.grade.key == "perfect", "a Perfect")
  ck(#calls == 1 and near(calls[1], 240 * 1000), "one EarnGold of 240 s of income: " .. tostring(calls[1]))
  local mon = T.MonumentMult and T:MonumentMult() or 1
  ck(near(ps.gold - g0, 240 * 1000 * 3 * mon, 1e-6), "Renown 100 triples it, once: " .. (ps.gold - g0))
  ck(res.spoor == 240 and res.leather > 0 and res.rep == 120, "240 Spoor, leather, 120 reputation")
  ck(st.pelts == 1, "a Perfect Pelt")
  -- 1,200 seconds a day: an Albino Perfect is 480 (double, the top), so 240 + 480 + 480 and then none
  H.forceAlbino = true
  local a1 = HUNT("humar")
  ck(a1.albino and a1.secs == 480, "an Albino Perfect pays 480 s: " .. tostring(a1.secs))
  ck(not a1.pouch and not table.concat(a1.lines, " "):find("Darkmoon"), "no Darkmoon pouch or Prize Tickets from a hunt")
  H.forceAlbino = true; T:HuntAddLead(3)
  local a2 = HUNT("humar")
  ck(a2.secs == 480 and T:PGUsed("hunt", "sec", "day") == 1200, "1,200 s paid: " .. tostring(a2.secs))
  local a3 = HUNT("humar")
  ck((a3.gold or 0) == 0 and a3.lines[2]:find("1,200"), "then no gold, and the card says why: " .. tostring(a3.gold))
  -- reputation: 60 a hunt (120 a Perfect), 600 a day
  T:HuntAddLead(3)
  HUNT("humar")
  ck(T:PGUsed("hunt", "rep", "day") == 600, "600 reputation from 5 Perfects")
  T:PGState("hunt").pg.d.hunts = 0
  local a4 = HUNT("humar")
  ck(a4 and (a4.rep or 0) == 0, "600 reputation a day")
  T.EarnGold = realEarn
  -- rare finds: Pristine or Perfect only, 2 a day per cat, 3 per account, never from ground 1 (no hide there)
  newDay()
  reach(2)
  local saved = H.RARE.perfect
  H.RARE.perfect = 1
  st.leads = 3
  local r1 = HUNT("razormaw"); local r2 = HUNT("razormaw"); local r3 = HUNT("razormaw")
  ck(r1.rare and r2.rare and not r3.rare, "2 rare finds a day per cat: " .. tostring(r1.rare) .. tostring(r2.rare) .. tostring(r3.rare))
  T:SetClass("ROGUE")
  reach(2)
  local q1 = HUNT("razormaw"); local q2 = HUNT("razormaw")
  ck(q1.rare and not q2.rare, "3 a day per account")
  local rr = HUNT("razormaw", { off = 30 })
  ck(not (rr and rr.rare), "a poor grade never finds")
  H.RARE.perfect = saved
  T:SetClass("HUNTER")
  -- trophies once per account (and the Albino version as well as the normal one)
  local acc = T:HuntAccount()
  ck(acc.trophies.humar and acc.trophies.humar_w and acc.trophies.razormaw, "trophies on the wall")
  local it = H.TrophyItem(H.BEASTS[1], false)
  ck(T:Owned()[it.id], "the trophy is the hunter's")
  local c0 = T.db.coins
  newDay(); st.leads = 3
  local again = HUNT("humar")
  ck(#(again.trophies or {}) == 0 and T.db.coins == c0, "a second Perfect gives no second trophy or TapCoins")
  -- every trophy: the Huntmaster
  for _, b in ipairs(H.BEASTS) do H.GiveTrophy(T, b, false) end
  ck(T.db.titles and T.db.titles["the Huntmaster"], "the Huntmaster title")
  -- Perfect Pelts: +10% Masterwork on a Leatherworking gear craft, used up by it
  st.pelts = 2
  local rec = { prof = "leatherworking", gear = true }
  local bonus = 0
  for _, fn in ipairs(T.MASTERWORK_BONUS) do bonus = bonus + fn(T, rec) end
  ck(near(bonus, 0.10), "+10% Masterwork with a pelt: " .. bonus)
  for _, fn in ipairs(T.MASTERWORK_USED) do fn(T, rec) end
  ck(st.pelts == 1, "one used")
  local other = 0
  for _, fn in ipairs(T.MASTERWORK_BONUS) do other = other + fn(T, { prof = "tailoring", gear = true }) end
  ck(other == 0, "never for other crafts")
  -- Trade Quests count real hunts and Cold Trails
  ck(T.QUEST_COUNTERS.rareHunts(T.db) >= 10 and T.QUEST_COUNTER_OPEN.rareHunts(T), "the hunts counter")
  local ct0 = T.QUEST_COUNTERS.coldTrails(T.db)
  TRAIL()
  ck(T.QUEST_COUNTERS.coldTrails(T.db) == ct0 + 1, "the Cold Trail counter")
  local have = {}
  for _, t in ipairs(T.QUEST_TEMPLATES.daily) do have[t[3]] = true end
  ck(have.rareHunts and have.coldTrails, "the daily templates")
''', "economy")


def _idle(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local st = T:HuntState()
  -- Cold Trails: Spoor only, the Trail Streak, a lost trail ends it
  local res = TRAIL()
  ck(res and not res.lost and res.spoor > 0 and res.word, "a Cold Trail pays Spoor")
  st.up.streak = 1
  local base = TRAIL().spoor
  for _ = 1, 4 do TRAIL() end
  local later = TRAIL()
  ck(later.streak > 1 and later.spoor > base, "the streak adds Spoor: " .. later.streak)
  _now = _now + 61
  local after = TRAIL()
  ck(after.streak == 1, "a minute without a trail ends the streak")
  -- the minute counts from the end of the last trail: a slow trail still leaves the whole minute
  for _ = 1, 3 do TRAIL() end
  local slow = T:HuntTrailStart()
  _now = _now + 50
  TRACK(slow)
  local sres = T:HuntTrailFinish(slow)
  ck(sres and not sres.lost and st.streakN >= 3, "a slow trail keeps the streak")
  _now = _now + 50
  ck(TRAIL().streak > 1, "50 s after the end is still within the minute")
  -- the scouts: a fifth of the best Cold Trail pace at most, the cache's hours, Spoor only
  st.firstHunt = true
  st.up.scouts = 100
  local ref = T:PGRef("hunt")
  ck(ref > 0, "the best trails set the pace: " .. ref)
  local rate = T:PGIdleRate("hunt")
  local ceil = H.ScoutCeiling(T, st, ref)
  ck(rate > 0 and rate <= ceil + 1e-9 and near(ceil, 0.2 * math.min(ref, H.CLEAN_PACE) * H.KN(st) * H.Mult(T, st) / 3600), "held to the ceiling")
  -- weaker than playing: a Clean Cold Trail every 25 seconds pays 5 times the ceiling
  ck(rate * 3600 <= 0.2 * 144 * 10 * H.KN(st) * H.Mult(T, st) + 1e-6, "a fifth of active play at most")
  local g0, s0, rep0 = T:ProfState().gold, st.spoor, T:GuildRep("leatherworking")
  PG.MODULE.advance(T, 20 * 3600)
  local cart = T:PGIdleCart("hunt")
  ck(near(cart.amt, rate * 4 * 3600, 1e-6) and cart.full, "the cache holds 4 hours: " .. cart.amt)
  st.up.larder = 2
  ck(near(T:PGIdleCap("hunt"), rate * 6 * 3600, 1e-6), "the Camp Larder adds hours")
  local got = T:HuntCollect()
  ck(got > 0 and st.spoor - s0 == got and T:ProfState().gold == g0 and T:GuildRep("leatherworking") == rep0, "Spoor only, never gold or reputation")
  -- the Pack: full leads overflow into its hunts, 2 a day, 160 s of its own gold, 60 reputation, never a find
  st.up.pack = 1
  local calls = {}
  local realEarn = T.EarnGold
  T.EarnGold = function(self, n, plain) calls[#calls + 1] = n; return realEarn(self, n, plain) end
  local saved = H.RARE.rough
  st.leads, st.leadT = 3, _now
  local before = st.packHunts
  _now = _now + 12 * 3600
  T:HuntLeads()
  ck(st.packHunts - before == 2, "2 pack hunts a day: " .. (st.packHunts - before))
  ck(#calls == 2 and near(calls[1], 80 * 1000) and near(calls[2], 80 * 1000), "80 s each from the pack's pool")
  ck(T:PGUsed("hunt", "packrep", "day") == 60, "60 reputation")
  ck(not PG.inIdle, "the idle flag is cleared")
  _now = _now + 3 * 3600
  T:HuntLeads()
  ck(st.packHunts - before == 2, "no more today")
  newDay()
  st.leads, st.leadT = 3, _now
  _now = _now + 6 * 3600
  T:HuntLeads()
  ck(st.packHunts - before == 4, "two more the next day")
  T.EarnGold = realEarn
  -- the pack never runs without its upgrade, and never for a cat that doesn't hunt
  st.up.pack = nil
  st.leads, st.leadT = 3, _now
  _now = _now + 12 * 3600
  newDay()
  T:HuntLeads()
  ck(st.packHunts - before == 4, "no pack without the upgrade")
''', "idle")


def _season(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local st = T:HuntState()
  ck(not T:HuntCloseSeason(), "nothing to close at first")
  st.season, st.spoor = 1e5 * 32, 5e6
  st.up.nose, st.up.streak, st.up.scouts = 4, 1, 10
  ck(H.SeasonGain(T) == 4, "Stars = (Spoor / 100,000) ^ 0.4: " .. H.SeasonGain(T))
  local coins = T.db.coins
  local gain = T:HuntCloseSeason()
  ck(gain == 4 and st.stars == 4 and st.spoor == 0 and st.season == 0 and st.seasons == 1, "closed for 4 Stars")
  ck(st.up.nose == nil and st.up.streak == nil, "upgrades start over (no keeps before Mastery 2)")
  ck(st.mastery == 1 and T.db.coins == coins + 20, "Lodge Mastery 1 and 20 TapCoins: " .. st.mastery)
  ck(near(H.Mult(T, st), 1.2), "+5% Spoor a Star")
  -- Mastery 2 keeps the one-time upgrades
  st.season = 1e5 * 182   -- 8 more Stars: 12, Lodge Mastery 2
  st.up.streak, st.up.wind, st.up.nose = 1, 1, 3
  local g2 = T:HuntCloseSeason()
  ck(st.stars == 4 + g2 and st.mastery == 2, "Mastery 2: " .. st.mastery .. " " .. st.stars)
  ck(st.up.streak == 1 and st.up.wind == 1 and not st.up.nose, "one-time upgrades kept")
  -- rank gates: Mastery 5 needs Journeyman with the Hide and Hunt Lodge
  st.stars = 80
  local realRank = T.GuildRank
  T.GuildRank = function() return 2 end
  H.CheckMastery(T, st)
  ck(st.mastery == 4, "held at 4 without Journeyman: " .. st.mastery)
  T.GuildRank = function() return 3 end
  H.CheckMastery(T, st)
  ck(st.mastery == 5, "Mastery 5 with Journeyman")
  -- TapCoins once per account: a second cat reaching the same levels gets none
  T:SetClass("DRUID")
  local c2 = T.db.coins
  local d = T:HuntState()
  d.stars = 80
  local said = {}
  local realPrint = T.Print
  T.Print = function(self, m, ...) said[#said + 1] = tostring(m); return realPrint(self, m, ...) end
  H.CheckMastery(T, d)
  ck(d.mastery == 5 and T.db.coins == c2, "no TapCoins twice on one account")
  local line = said[#said] or ""
  ck(line:find("Lodge Mastery 5") and not line:find("TapCoins"), "the chat line promises no TapCoins it didn't pay: " .. line)
  T.Print = realPrint
  ck(T:HuntAccount().mastery == 5, "the account's best Lodge Mastery")
  ck(#H.Friezes(T) == 0, "no frieze before Mastery 10")
  -- Mastery 15 the tabard, 20 the title, then Elder Stars
  T.GuildRank = function() return 7 end
  d.stars = 1200
  H.CheckMastery(T, d)
  ck(d.mastery == 20 and T:Owned()[H.TABARD.id], "Mastery 20 and the tabard")
  local fz = H.Friezes(T)
  ck(#fz == 2 and fz[1].key == "m10" and fz[2].key == "m20", "the Lodge and Huntmaster's friezes on the Monument")
  ck(T.MONUMENT_FRIEZES and #T.MONUMENT_FRIEZES >= 1, "the frieze is registered with the Monument")
  for _, b in ipairs(H.BEASTS) do T:HuntAccount().trophies[b.key] = true end
  ck(#H.Friezes(T) == 3, "the Trophy Frieze for the Huntmaster")
  ck(T.db.titles and T.db.titles["Master of the Hunt"] ~= nil, "Master of the Hunt")
  d.season = 1e5 * 2 ^ 2.5
  local g3 = T:HuntCloseSeason()
  ck(d.elderStars == g3 and g3 > 0, "Elder Stars from Mastery 20")
  ck(H.Tolerance(d) <= 1 + H.TOLERANCE_CAP, "the cut width cap")
  d.up.knife = 8
  ck(near(H.Tolerance(d), 1 + H.TOLERANCE_CAP), "Steady Knife and Mastery together at most +60%")
  T.GuildRank = realRank
  -- a Season close never refills a daily cap (the kit keeps them) and banks the cache first
  local rep = T:PGUsed("hunt", "rep", "day")
  d.season = 1e5 * 2 ^ 2.5
  T:HuntCloseSeason()
  ck(T:PGUsed("hunt", "rep", "day") == rep, "daily caps stay")
  -- Lodge Patronage: Renown points, looks only
  T:AddRenownPoints(600)
  local rp = T:RenownPoints()
  ck(T:HuntBuyPatron("tent") and T:HuntPatron("tent") and T:RenownPoints() == rp - 500, "a tent for 500 Renown points")
  ck(not T:HuntBuyPatron("tent"), "once")
  ck(not T:HuntBuyPatron("pavilion"), "not enough points")
  -- the Lodge banner also stands behind the cat: a back effect, given once
  T:AddRenownPoints(5000)
  ck(not T:Owned()[H.BANNER_FX.id], "no banner effect yet")
  ck(T:HuntBuyPatron("banner") and T:Owned()[H.BANNER_FX.id] == 1, "the banner effect")
  local fx = T.ITEMS[H.BANNER_FX.id]
  ck(fx and fx.slot == "effect" and fx.fxLayer == "back" and fx.source == "rarehunt" and T.ITEM_SOURCE_LINES.rarehunt(T, fx)[1]:find("Patronage"), "a back effect with its source")
''', "season")


def _saves(seed, load_addon):
    lua = load_addon()
    _run(lua, r'''
  -- an old save without the Hunt loads nil-safe, and a broken one is repaired
  local s = T:ProfState()
  s.hunt = nil
  local st = T:HuntState()
  ck(st.spoor == 0 and st.up and st.journal and st.patron, "a fresh state")
  s.hunt = { spoor = "lots", season = 0 / 0, stars = -5, mastery = 99, pelts = 50, reach = 40, up = { nose = "7", bogus = 3, streak = 9 },
             journal = { humar = { best = "x" }, nobody = {} }, patron = { tent = 1, castle = true }, leads = "x", firstHunt = 1 }
  st = T:HuntState()
  ck(st.spoor == 0 and st.season == 0 and st.stars == 0 and st.mastery == 20 and st.pelts == 3 and st.reach == 9, "numbers repaired")
  ck(st.up.nose == 7 and st.up.bogus == nil and st.up.streak == 1, "upgrades repaired")
  ck(st.journal.nobody == nil and st.journal.humar.best == 0 and st.patron.castle == nil and st.patron.tent == true, "tables repaired")
  ck(st.leads == 0 and st.firstHunt == true, "leads and flags")
  s.hunt.packNew = "x"; st = T:HuntState(); ck(st.packNew == nil, "junk pack note cleared")
  s.hunt.packNew = 3.7; st = T:HuntState(); ck(st.packNew == 3, "a pack note kept")
  local a = T:HuntAccount()
  a.trophies = { humar = true, humar_w = true, ghost = true }
  T.db.hunt.trophies.ghost = true
  T.db.hunt = { trophies = "bad" }
  a = T:HuntAccount()
  ck(type(a.trophies) == "table", "account repaired")
  T.db.hunt.mastery = "x"; a = T:HuntAccount(); ck(a.mastery == nil, "junk account Mastery cleared")
  T.db.hunt.mastery = 99; a = T:HuntAccount(); ck(a.mastery == 20, "account Mastery held to 20")
  -- merge: the higher of each field, nothing summed, leads held to storage
  local A = { spoor = 10, stars = 5, leads = 9, up = { nose = 2 }, journal = { humar = { hunts = 3, best = 2 } }, patron = { tent = true }, firstHunt = true }
  local B = { spoor = 4, stars = 7, up = { nose = 5, lore = 1 }, journal = { humar = { hunts = 1, best = 4 } }, patron = {} }
  H.def.merge(A, B)
  ck(B.spoor == 10 and B.stars == 7 and B.up.nose == 5 and B.up.lore == 1 and B.journal.humar.hunts == 3 and B.journal.humar.best == 2, "merged")
  ck(B.leads == H.LEAD_MAX and B.patron.tent and B.firstHunt, "merged leads and flags: " .. tostring(B.leads))
  -- leads no more than the merged cat's own store (Lead Sense and Mastery 10 make it bigger)
  local A2 = { leads = 9, up = { sense = 1 } }
  local B2 = { leads = 1, mastery = 10, up = { sense = "x" } }
  H.def.merge(A2, B2)
  ck(B2.leads == H.LEAD_MAX + 2, "merged leads held to the merged store: " .. tostring(B2.leads))
  local A3 = { leads = 9 }
  local B3 = { leads = 2 }
  H.def.merge(A3, B3)
  ck(B3.leads == H.LEAD_MAX, "merged leads without Lead Sense: " .. tostring(B3.leads))
  -- an older character's own Hunter joins the account's: the camp keeps the better of both
  do
    local sv = { cats = { classData = { HUNTER = { level = 30, trade = { lifetime = 900, hunt = { spoor = 3, stars = 2, up = { nose = 1 } } } } } },
                 chars = { ["Old-Realm"] = { class = "HUNTER", classData = { HUNTER = { level = 10, trade = { lifetime = 5, hunt = { spoor = 80, stars = 9, up = { nose = 4 } } } } } } } }
    local ok, err = pcall(T.MergeAccountCats, T, sv)
    ck(ok, "the account merge runs: " .. tostring(err))
    local h = sv.cats.classData.HUNTER.trade.hunt
    ck(h and h.spoor == 80 and h.stars == 9 and h.up.nose == 4, "the account merge keeps the better camp")
  end
  -- test boosts and the day reset
  local keys = {}
  for _, b in ipairs(T.TEST_BOOSTS or {}) do keys[b.key] = b end
  for _, k in ipairs({ "hunt_open", "hunt_spoor", "hunt_leads", "hunt_unlock", "hunt_maxup", "hunt_stars", "hunt_trophies", "hunt_albino", "hunt_pelts", "hunt_free", "hunt_daily", "hunt_cart" }) do
    ck(keys[k], "boost " .. k)
  end
  ck(T.TEST_DAY_RESETS and T.TEST_DAY_RESETS.hunt, "the day reset")
  T:SetClass("HUNTER")
  keys.hunt_spoor.fn(T)
  ck(T:HuntState().spoor >= 1e6, "the Spoor boost")
  keys.hunt_unlock.fn(T)
  ck(T:HuntTier() == 6 and T:HuntState().mastery >= 10, "the unlock boost: Elder Trails is the camp tier")
  T:PGAddCount("hunt", "hunts", 5, "day")
  T.TEST_DAY_RESETS.hunt(T)
  ck(T:HuntsLeft() == 5, "the day reset clears the hunts")
''', "saves")


def _ui(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local UI = T.UI.HUNT
  T:CreateWindow()
  local win = T.window
  win:Show()
  win:SelectTab(win.TAB_PROFESSIONS)
  win:Refresh()
  local page = win.parts.pages[win.TAB_PROFESSIONS]
  ck(not page.huntBtn and not page.gamesBtn, "no header button")
  -- the card in the Hunting Grounds, in the sixth spot row's place (5 spots a page)
  win.profSel, win.profView = nil, "main"
  win:Refresh()
  local card = page.gameCards and page.gameCards.hunt
  ck(card and card:IsShown() and page.gameCard == card and card.mode == "play" and win.spotRows == 5, "the card in the Hunting Grounds, 5 spots a page")
  ck(card and card.glow:IsShown() and card.status:GetText():find("Leads ready", 1, true), "a cat that never hunted has its leads ready: " .. tostring(card and card.status:GetText()))
  -- the card's refresh never makes a hunt save for a cat (skinning or not) that hasn't opened the game
  for _, cl in ipairs({ "PRIEST", "ROGUE", "HUNTER" }) do
    T:SetClass(cl)
    win:Refresh()
    ck(T:ProfState().hunt == nil, "no hunt save from the card for " .. cl)
    ck(card:IsShown() and card.mode == (cl == "PRIEST" and "practice" or "play"), "the card for " .. cl .. ": " .. tostring(card.mode))
  end
  -- a skinning cat with one hunting ground: the way there, no glow
  T:SetClass("ROGUE")
  win:Refresh()
  ck(card.status:GetText() == "Needs two hunting grounds" and not card.glow:IsShown(), "one hunting ground: " .. tostring(card.status:GetText()))
  T:SetClass("HUNTER")
  win:Refresh()
  -- the Huntmaster friezes on the Tycoon's Monument: drawn under the statue, with no error
  if page.monumentBtn and page.monumentFrame then
    T:HuntAccount().mastery = 20
    local said = {}
    local realPrint = T.Print
    T.Print = function(self, m, ...) said[#said + 1] = tostring(m); return realPrint(self, m, ...) end
    page.monumentBtn.scripts.OnClick(page.monumentBtn)
    ck(page.monumentFrame:IsShown(), "the Monument panel")
    page.monumentRefresh()
    T.Print = realPrint
    for _, m in ipairs(said) do ck(not m:find("error"), "the Monument draws: " .. m) end
    T:HuntAccount().mastery = nil
    page.monumentRefresh()
    page.monumentFrame:Hide()
  end
  card.play.scripts.OnClick(card.play)
  local S = UI.S
  ck(UI.view and UI.view:IsShown() and win:Takeover() == UI.view, "opens as a takeover")
  ck(UI.view.help:IsShown(), "the help card the first time")
  UI.view.help:Hide()
  ck(S.idle:IsShown() and S.idle.why:GetText() == "", "the field before a hunt, ready")
  ck(S.side.pips.timer:GetText() == "All leads ready", "the lead pips speak of leads: " .. tostring(S.side.pips.timer:GetText()))
  local cx, cy = 0, 0
  UI.CursorOverride = function() return cx, cy end
  local function frame() UI.Step(1 / 60); UI.Render(1 / 60) end
  -- a whole hunt with the cursor
  local function huntUI()
    local h = S.h
    local n = 0
    while h.phase == "track" and n < 200 do
      local tr = h.trail
      if tr.style.dark then for _, p in ipairs(tr.prints) do cx, cy = p.x, p.y; frame() end end
      for _, p in ipairs(tr.prints) do cx, cy = p.x, p.y; for _ = 1, 21 do frame() end end
      local best, bi = -1
      for i, p in ipairs(tr.prints) do local r = tr:Reading(i); if r and not p.flip and r > best then best, bi = r, i end end
      cx, cy = tr.prints[bi].x, tr.prints[bi].y
      ck(UI.Press("LeftButton"), "a click on a print")
      frame()
      n = n + 1
    end
    if h.cold then return end
    local s = h.stalk
    ck(h.phase == "stalk" and S.cat:IsShown() and S.mark:IsShown(), "the stalk shows")
    cx, cy = s.cat.x, s.cat.y
    UI.Press("LeftButton")
    n = 0
    while h.phase == "stalk" and not s:InMark() and n < 20000 do
      n = n + 1
      if s.state ~= "idle" or s.timer < 0.8 then cx, cy = s.cat.x, s.cat.y
      else
        local dx, dy = s.mark.x - s.cat.x, s.mark.y - s.cat.y
        local d = math.sqrt(dx * dx + dy * dy)
        cx, cy = s.cat.x + dx / d * math.min(d, 20), s.cat.y + dy / d * math.min(d, 20)
      end
      frame()
    end
    UI.Lift()
    cx, cy = s.beast.x, s.beast.y - 30
    ck(UI.Press("LeftButton"), "pounce")
    frame()
    ck(h.phase == "skin" and S.hide:IsShown() and S.knife:IsShown(), "the skin shows")
    local k = h.skin
    cx, cy = k:PointAt(0)
    ck(UI.Press("LeftButton"), "pick up the knife")
    local sd = 0
    n = 0
    while not h.done and n < 5000 do sd = sd + 2.5; cx, cy = k:PointAt(math.min(sd, k.len)); frame(); n = n + 1 end
    UI.Lift()
  end
  local h = UI.Start()
  ck(h and S.h == h and not S.idle:IsShown(), "a hunt starts")
  ck(S.hud:IsShown(), "the HUD")
  huntUI()
  ck(h.done and S.res and S.res.grade and S.res.grade.key == "perfect", "a Perfect with the cursor: " .. tostring(S.res and S.res.score))
  -- the card waits for the grade stamp and its burst on the field
  ck(not S.result:IsShown() and S.stamp:IsShown(), "the stamp first, the card after it")
  for _ = 1, 70 do frame() end
  ck(S.result:IsShown() and S.result.lines[1]:GetText():find("Spoor"), "the result card")
  ck(#S.result.lines >= 10, "room for every line")
  local many = { beast = H.BEASTS[1], grade = H.GRADES[1], lines = {} }
  for i = 1, 16 do many.lines[i] = "line " .. i end
  UI.ShowResult(many)
  ck(S.result.lines[#S.result.lines]:GetText():find("more"), "more lines than slots: the last one says so")
  -- hunt again: no new textures once warm
  local made = 0
  local function count(f)
    local real = f.CreateTexture
    f.CreateTexture = function(...) made = made + 1; return real(...) end
  end
  count(S.field); count(S.scene)
  S.result.again.scripts.OnClick(S.result.again)
  ck(S.h and not S.h.done, "hunt again")
  huntUI()
  ck(S.h.done and made == 0 and S.parts.made <= S.parts.max, "no new textures on a second hunt: " .. made)
  S.result.done.scripts.OnClick(S.result.done)
  ck(S.idle:IsShown() and not S.h, "back to the field")
  -- Cold Trails, and the next one from a click on the field
  local ct = UI.StartTrail()
  ck(ct and ct.cold, "a Cold Trail")
  huntUI()
  ck(ct.done and S.trailRes and not S.result:IsShown(), "a Cold Trail ends without the result card")
  ck(UI.Press("LeftButton") and S.h ~= ct and S.h.cold, "a click follows the next trail")
  -- closing the view mid-hunt ends it as it stands
  UI.view:Close()
  ck(not UI.view:IsShown() and not H.active, "closed")
  UI.Open("hunt")
  local h3 = UI.Start()
  UI.view:Close()
  ck(h3.done and h3.res and h3.res.outcome == "time", "a hunt closed early lets the beast get away")
  -- the pack's note: shown once on the next visit, then gone
  T:HuntState().packNew = 2
  UI.Open("hunt")
  ck(S.side.info:GetText():find("pack hunted 2 leads") and T:HuntState().packNew == nil, "the pack's note")
  UI.view:Close(); UI.Open("hunt")
  ck(not S.side.info:GetText():find("pack hunted"), "only once")
  UI.view:Close()
  -- a hunt lost before the trail ended paid nothing from the trail, and the card doesn't say it did
  UI.Open("hunt")
  UI.ShowResult({ beast = H.BEASTS[1], outcome = "time", lines = {}, spoor = 0 })
  ck(not S.result.stats:GetText():find("taught"), "no trail lesson without Spoor")
  UI.ShowResult({ beast = H.BEASTS[1], outcome = "fled", lines = { "5 Spoor from the trail." }, spoor = 5 })
  ck(S.result.stats:GetText():find("taught"), "the trail lesson with Spoor")
  UI.view:Close()
  -- the tabs
  UI.Open("camp")
  for _, tab in ipairs({ "camp", "journal", "season", "hunt" }) do
    local ok, err = pcall(UI.SelectTab, tab)
    ck(ok, "tab " .. tab .. ": " .. tostring(err))
    ck(UI.view.pages[tab]:IsShown(), "shown " .. tab)
  end
  -- buy from the Camp
  UI.SelectTab("camp")
  local st = T:HuntState()
  st.spoor = 1000
  local card = UI.T.camp.cards[1]
  ck(card.u.key == "nose", "the first card")
  local lv = st.up.nose or 0
  card.buy.scripts.OnClick(card.buy)
  ck((st.up.nose or 0) == lv + 1, "bought from the card")
  -- the cache: scouts and a collect
  st.up.scouts = 5
  st.pg.idle.amt = 50
  UI.Refresh()
  local sp = st.spoor
  UI.T.camp.collect.scripts.OnClick(UI.T.camp.collect)
  ck(st.spoor >= sp + 50, "collected")
  -- the Journal shows the trophies
  UI.SelectTab("journal")
  local perfectCard = false
  for _, c in ipairs(UI.T.journal.cards) do if (c.best:GetText() or ""):find("Perfect") then perfectCard = true end end
  ck(perfectCard, "the Journal's best grade")
  -- close a Season from its tab
  UI.SelectTab("season")
  st.season = 1e5 * 32
  UI.Refresh()
  UI.T.season.close.scripts.OnClick(UI.T.season.close)
  ck(UI.T.season.confirm:IsShown(), "a confirmation")
  UI.T.season.yes.scripts.OnClick(UI.T.season.yes)
  ck(st.stars == 4, "closed from the tab: " .. st.stars)
  T:AddRenownPoints(1000)
  UI.Refresh()
  local row = UI.T.season.patrons[1]
  row.buy.scripts.OnClick(row.buy)
  ck(st.patron.tent, "Patronage from the tab")
  UI.SelectTab("camp")
  ck(UI.T.camp.tent:IsShown(), "the tent stands in the camp")
  -- Lodge Mastery 10: Elder Trails is the tier shown, and never offered as the next one
  local m0, s0, p0, f0 = st.mastery, st.season, st.perfects, st.firstHunt
  st.mastery, st.season, st.perfects, st.firstHunt = 10, 6e6, 1, true
  UI.Refresh()
  ck(UI.T.camp.tier:GetText() == "Elder Trails" and not UI.T.camp.next:GetText():find("Elder"), "Elder Trails in the Camp tab: " .. tostring(UI.T.camp.next:GetText()))
  st.season = 0
  UI.Refresh()
  ck(not UI.T.camp.next:GetText():find("Elder"), "Elder Trails already open is never the next tier")
  st.mastery, st.season, st.perfects, st.firstHunt = m0, s0, p0, f0
  UI.SelectTab("hunt")
  UI.view:Close()
  -- a warrior: the locked card and the free practice hunt
  T:SetClass("WARRIOR")
  win:Refresh()
  win.profSel, win.profView = nil, "main"
  win:Refresh()
  local hcard = page.gameCards.hunt
  ck(hcard:IsShown() and hcard.mode == "practice" and win.spotRows == 5, "the free hunt in the Veins")
  ck(hcard.desc:GetText() == "The Rare Hunt is the Skinning game of Rogue, Druid, Hunter and Shaman cats. You can try one practice hunt now.", "its line")
  UI.Open("hunt")
  ck(S.locked:IsShown(), "the locked card")
  S.locked.try.scripts.OnClick(S.locked.try)
  ck(S.h and S.h.practice, "the free practice hunt")
  huntUI()
  ck(S.h.done and S.res.practice and (S.res.spoor or 0) == 0, "nothing paid")
  UI.view:Close()
  win:Refresh()
  ck(not hcard:IsShown() and not win.spotRows, "no offer once the free hunt is used: 6 spots a page again")
  UI.Open("hunt")
  ck(S.locked:IsShown() and not S.locked.try:IsShown(), "the locked card, no free hunt")
  UI.view:Close()
  UI.CursorOverride = nil
''', "ui")


# review fixes: who a hunt pays after a cat switch, the uncut pelt, scrubbing the cut, Mastery from a
# Lodge rank, the locked-beast line, the cache banked on open, the model reloaded, the HUD's strings
def _review(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local function on(cl, fn) return T:WithTradeClass(cl, fn) end
  -- a hunt started by the Hunter and finished after switching to the Druid (or a Mage) pays the Hunter
  for _, other in ipairs({ "DRUID", "MAGE" }) do
    T:SetClass("HUNTER")
    local hs = T:HuntState()
    hs.leads = 3
    local h = T:HuntStart("humar")
    ck(h and h.class == "HUNTER", "a hunt remembers its cat")
    TRACK(h); if h.phase == "stalk" then STALK(h) end
    ck(h.phase == "skin", "to the cut " .. other)
    T:SetClass(other)
    local oSpoor = on(other, function(me) return me:ProfState().hunt and me:HuntState().spoor or 0 end)
    local oLeather = on(other, function(me) return me:ProfState().mats.lightleather or 0 end)
    local hSpoor, hHunts = hs.spoor, hs.hunts
    local hLeather = on("HUNTER", function(me) return me:ProfState().mats.lightleather or 0 end)
    local hRep = on("HUNTER", function(me) return me:PGUsed("hunt", "rep", "day") end)
    SKIN(h)
    local res = T:HuntFinish(h)
    ck(res and res.grade, "graded " .. other)
    ck(T.db.class == other and T.tradeClass == nil, "still playing the " .. other)
    ck(hs.spoor > hSpoor and hs.hunts == hHunts + 1, "the Hunter's camp got the Spoor " .. other)
    ck(on("HUNTER", function(me) return me:ProfState().mats.lightleather or 0 end) > hLeather, "the Hunter got the leather " .. other)
    ck(on("HUNTER", function(me) return me:PGUsed("hunt", "rep", "day") end) > hRep, "the Hunter's reputation cap " .. other)
    ck(on(other, function(me) return me:ProfState().hunt and me:HuntState().spoor or 0 end) == oSpoor, "nothing for the " .. other)
    ck(on(other, function(me) return me:ProfState().mats.lightleather or 0 end) == oLeather, "no leather for the " .. other)
  end
  -- a Cold Trail too
  T:SetClass("HUNTER")
  local hs = T:HuntState()
  local ct = T:HuntTrailStart()
  TRACK(ct)
  T:SetClass("DRUID")
  local tr0 = hs.trails
  T:HuntTrailFinish(ct)
  ck(hs.trails == tr0 + 1, "a Cold Trail counts for the cat that followed it")
  T:SetClass("HUNTER")
  -- a pelt never cut (the view closed or the clock ran out in the Skin phase) is Ragged
  hs.leads = 3
  local h = T:HuntStart("humar")
  TRACK(h); if h.phase == "stalk" then STALK(h) end
  ck(h.phase == "skin", "to the cut")
  h.outcome, h.phase = "skinned", "over"
  local res = T:HuntFinish(h)
  ck(res.grade and res.grade.key == "ragged" and res.uncut, "an uncut pelt is Ragged: " .. tostring(res.grade and res.grade.key))
  -- the clock running out before the first cut: Ragged too
  hs.leads = 3
  h = T:HuntStart("humar")
  TRACK(h); if h.phase == "stalk" then STALK(h) end
  H.Step(h, h.total + 5)
  res = T:HuntFinish(h)
  ck(h.outcome == "skinned" and res.grade.key == "ragged", "out of time before the cut: Ragged")
  -- scrubbing back and forth on a finished part never wins back accuracy lost by straying
  local b = H.BEAST_BY_KEY.humar
  local function cut(scrub)
    local k = H.NewSkin(b, { seed = 77 })
    local x, y = k:PointAt(0)
    k:Press(x, y)
    local s = 0
    for _ = 1, 30 do s = s + 3; local px, py = k:PointAt(s); k:Move(px, py + k.tol * 1.4) end   -- a stray
    for _ = 1, 60 do s = s + 3; local px, py = k:PointAt(s); if not k.holding then local qx, qy = k:PointAt(k.progress); k:Press(qx, qy) end; k:Move(px, py) end
    if scrub then
      for _ = 1, 40 do
        for d = 1, 6 do local px, py = k:PointAt(k.progress - 2 * d); k:Move(px, py) end
        for d = 5, 0, -1 do local px, py = k:PointAt(k.progress - 2 * d); k:Move(px, py) end
      end
    end
    while not k:Done() do s = math.min(k.len, s + 3); local px, py = k:PointAt(s); if not k.holding then local qx, qy = k:PointAt(k.progress); k:Press(qx, qy) end; k:Move(px, py) end
    return k:Score(), k
  end
  local plain, k1 = cut(false)
  local scrubbed, k2 = cut(true)
  ck(k1.offLen > 0 and plain < 1, "the stray costs accuracy: " .. plain)
  ck(scrubbed <= plain + 1e-9, string.format("no accuracy from scrubbing: %.4f vs %.4f", scrubbed, plain))
  ck(k2.onLen <= k2.len + 1e-6, "on-line length never more than the cut")
  -- Lodge Mastery opens when the Lodge rank arrives (a work order), not only after a hunt
  local realRank = T.GuildRank
  T.GuildRank = function() return 2 end
  hs.stars, hs.mastery = 80, 0
  H.CheckMastery(T, hs)
  ck(hs.mastery == 4, "held at 4: " .. hs.mastery)
  T.GuildRank = function() return 3 end
  H.MODULE.advance(T, 1)
  ck(hs.mastery == 5, "Mastery 5 once Journeyman arrives: " .. hs.mastery)
  T.GuildRank = realRank
  -- the locked-beast line names the spot to buy
  hs.reach = 1; T:ProfState().huntReach = nil
  local ok, why = T:HuntBeastOpen("razormaw")
  ck(not ok and why == "Buy the Wetlands Raptors on the Professions page to find this beast's tracks.", "the locked line: " .. tostring(why))
  ok, why = T:HuntBeastOpen("huhuran")
  ck(not ok and why == "Buy the Silithid Swarm on the Professions page to find this beast's tracks.", "no (Ahn'Qiraj): " .. tostring(why))
  T:ProfState().huntReach = 2
  -- the quest names what counts
  for _, t in ipairs(T.QUEST_TEMPLATES and T.QUEST_TEMPLATES.daily or {}) do
    if t[3] == "rareHunts" then ck(t[2] == "Skin %s beast(s) in The Rare Hunt.", "the quest text: " .. t[2]) end
  end
  -- the UI: the cache is banked when the Hunt opens, the model loads again when the view shows
  T:CreateWindow()
  local win = T.window
  win:Show()
  win:SelectTab(win.TAB_PROFESSIONS)
  win:Refresh()
  local UI = T.UI.HUNT
  hs.up.scouts = 1
  hs.pg.idle.amt = 120
  local sp = hs.spoor
  UI.Open("hunt")
  local S = UI.S
  if UI.view.help then UI.view.help:Hide() end
  ck(hs.spoor >= sp + 120 and hs.pg.idle.amt < 1, "the Camp Cache banked on open: " .. hs.spoor - sp)
  local loads = 0
  local realSet = S.model.SetDisplayInfo
  S.model.SetDisplayInfo = function(m, ...) loads = loads + 1; if realSet then return realSet(m, ...) end end
  UI.ModelReload()
  ck(loads == 1 and S.model:IsShown(), "the idle model reloads")
  -- a hunt to the stalk: the model loads there even for the same beast
  hs.leads = 3
  T:HuntState().pg.d.hunts = 0
  local cx, cy = 0, 0
  UI.CursorOverride = function() return cx, cy end
  local hh = UI.Start()
  ck(hh, "a hunt from the view")
  loads = 0
  TRACK(hh)
  UI.Render(1 / 60)
  ck(hh.phase == "stalk" and loads >= 1 and S.model:IsShown(), "the stalk loads the model: " .. loads)
  loads = 0
  UI.ModelReload()
  ck(loads == 1, "the stalk's model reloads when the view shows again")
  -- the HUD sets its clock text only when the whole second changes
  local sets = 0
  local realText = S.hudTime.SetText
  S.hudTime.SetText = function(f, ...) sets = sets + 1; return realText(f, ...) end
  for _ = 1, 30 do UI.Render(1 / 60) end
  ck(sets <= 1, "the clock text is set once a second at most: " .. sets)
  S.hudTime.SetText = realText
  S.model.SetDisplayInfo = realSet
  -- the escape path is drawn from where the beast stands now (King Mosh walks)
  local sk = hh.stalk
  sk.snareOn = true
  local lastX
  local d1 = S.escape[1]
  local realPt = d1.SetPoint
  d1.SetPoint = function(f, a, rel, b, x, y, ...) lastX = x; return realPt(f, a, rel, b, x, y, ...) end
  UI.Render(1 / 60)
  local u = 1 / (#S.escape + 1)
  ck(lastX and math.abs(lastX - (sk.beast.x + (sk.exit.x - sk.beast.x) * u)) < 1e-6, "the escape path drawn from the beast")
  sk.beast.x = sk.beast.x - 120
  UI.Render(1 / 60)
  ck(lastX and math.abs(lastX - (sk.beast.x + (sk.exit.x - sk.beast.x) * u)) < 1e-6, "the escape path follows the beast when it walks")
  d1.SetPoint = realPt
  -- the clock keeps running while the field is hidden (another tab, the window closed)
  local realGT = GetTime
  local gt = 5000
  GetTime = function() return gt end
  local t0 = hh.t
  UI.ViewAway(); gt = gt + 20; UI.ViewBack()
  ck(math.abs(hh.t - t0 - 20) < 1e-6, "the hunt clock ran while away: " .. (hh.t - t0))
  UI.ViewBack()
  ck(math.abs(hh.t - t0 - 20) < 1e-6, "the time away counts once")
  GetTime = realGT
  -- a wrong print is marked with a cross
  ck(tostring(S.prints[1].x.tex):find("hunt\\cross$"), "the wrong-print cross: " .. tostring(S.prints[1].x.tex))
  UI.view:Close()
  UI.CursorOverride = nil
''', "review")


# the hunting grounds with the real spot ladder (the PRELUDE opens every spot): grounds reached stay
# open after the business is sold, the later grounds keep their Renown gates, the unlock boost opens
# them all; the camp tier and the Camp tab's next line at Mastery 10
def _gates(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d); TapCatForever._realSpot = TapCatForever.SpotUnlocked" % seed)
    _run(lua, r'''
  T.SpotUnlocked = T._realSpot
  local realGain = T.RenownOnReset
  -- a Rogue that never opened the game: the grounds it owned are remembered through a sale, with
  -- no hunt save made for it
  T:SetClass("ROGUE")
  local rs = T:ProfState()
  rs.huntReach = nil
  rs.ops = rs.ops or {}; rs.ops.skinning = rs.ops.skinning or {}
  for i = 1, 3 do rs.ops.skinning[i] = { n = 1, p = 0, run = false, mgr = false } end
  T:ProfAdvance(1)
  ck(rs.hunt == nil and rs.huntReach == 3, "the tick notes the grounds, no hunt save: " .. tostring(rs.huntReach))
  T.RenownOnReset = function() return 10 end
  ck(T:PrestigeTrade() ~= false, "the Rogue sold its business")
  T.RenownOnReset = realGain
  ck(T:HuntReach() == 3 and T:HuntBeastOpen(H.BEASTS[3]) and T:HuntReady(), "the Rogue keeps grounds 1 to 3 after the sale")
  -- its leather follows the new run: one ground past the best it owns again
  local function leatherOf(key)
    local res = HUNT(key)
    local name = res and res.leatherName
    for _, op in ipairs(T.FAMILIES.skinning.ops) do if op[3] == name then return op[2], res end end
    return nil, res
  end
  rs.hunt.leads = 3
  local m1 = leatherOf("sindall")
  ck(m1 == "lightleather", "after the sale: the first ground's leather: " .. tostring(m1))
  rs.ops.skinning[1] = { n = 1, p = 0, run = false, mgr = false }
  local m2 = leatherOf("sindall")
  ck(m2 == "mediumleather", "owning ground 1 again: the second ground's: " .. tostring(m2))
  rs.ops.skinning[3] = { n = 1, p = 0, run = false, mgr = false }
  local m3 = leatherOf("sindall")
  ck(m3 == "heavyleather", "owning ground 3: the beast's own: " .. tostring(m3))
  for i = 1, 3 do rs.ops.skinning[i] = { n = 0, p = 0, run = false, mgr = false } end
  T:SetClass("HUNTER")
  local s = T:ProfState()
  s.huntReach = nil
  s.ops = s.ops or {}; s.ops.skinning = s.ops.skinning or {}
  ck(not T:HuntBeastOpen(H.BEASTS[2]), "a fresh cat hunts the first ground only")
  for i = 1, 5 do s.ops.skinning[i] = { n = 2, p = 0, run = false, mgr = false } end
  ck(T:HuntReach() == 5, "grounds 1 to 5 reached")
  for i = 1, 5 do ck(T:HuntBeastOpen(H.BEASTS[i]), "beast " .. i .. " open while owned") end
  -- sell the business the way the Professions page does
  T.RenownOnReset = function() return 10 end
  ck(T:PrestigeTrade() ~= false, "the business sold")
  T.RenownOnReset = realGain
  ck((s.ops.skinning[2].n or 0) == 0 and T:HuntReach() == 5, "the spots are gone, the reach stays")
  for i = 1, 5 do
    local ok, why = T:HuntBeastOpen(H.BEASTS[i])
    ck(ok, "beast " .. i .. " stays open after the sale: " .. tostring(why))
  end
  ck(not T:HuntBeastOpen(H.BEASTS[6]), "ground 6 was never reached")
  ck(H.BestBeast(T) == H.BEASTS[5], "the Pack and Cold Trails keep the best reached beast")
  -- the later grounds keep their Renown gates even when reached
  local hs = T:HuntState()
  hs.reach = 9
  s.spotsOpen = nil; s.renownEver = 0
  local ok7, why7 = T:HuntBeastOpen(H.BEASTS[7])
  ck(not ok7 and tostring(why7):find("Renown"), "beast 7 waits for its Renown gate: " .. tostring(why7))
  ck(T:HuntBeastOpen(H.BEASTS[6]), "beast 6 has no gate past the reach")
  -- the unlock boost opens every ground, Elder Trails show as the camp tier
  local keys = {}
  for _, b in ipairs(T.TEST_BOOSTS or {}) do keys[b.key] = b end
  hs.reach = 1
  keys.hunt_unlock.fn(T)
  for i = 1, #H.BEASTS do
    local ok, why = T:HuntBeastOpen(H.BEASTS[i])
    ck(ok, "the unlock boost opens beast " .. i .. ": " .. tostring(why))
  end
  local t, row = T:HuntTier()
  ck(t == 6 and row.key == "elder" and H.TierOpen(T, hs, 6), "Elder Trails as the camp tier: " .. tostring(t))
  -- Mastery 10 after a Season close: a lower tier shows, and the next line skips Elder Trails (open)
  hs.season, hs.perfects = 0, 0
  ck(T:HuntTier() < 5 and H.TierOpen(T, hs, 6), "Elder Trails open on Mastery alone")
  -- the module's tick survives a broken save (and says so once)
  local said = 0
  local realPrint = T.Print
  T.Print = function(self, m) if tostring(m):find("Rare Hunt") then said = said + 1 end end
  local realLeads = T.HuntLeads
  T.HuntLeads = function() error("broken") end
  local okA = pcall(H.MODULE.advance, T, 1, false)
  pcall(H.MODULE.advance, T, 1, false)
  T.HuntLeads = realLeads
  T.Print = realPrint
  ck(okA and said == 1 and not PG.inIdle, "the module's tick is guarded: " .. said)
''', "gates")


# final review: the pack note on the first open of a session and after a cat switch, the help card
# before the locked card, a numeric-string lead clock, the table-form light, a frame with no state
# reads and no re-anchor, Hunt again or a Cold Trail, the knife's slip, the watched half and the one
# to come, the sign, the Star counts, the compact view (its reach and the character view over it)
def _final(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local UI = T.UI.HUNT
  T:CreateWindow()
  local win = T.window
  win:Show()
  win:SelectTab(win.TAB_PROFESSIONS)
  win:Refresh()
  -- the pack's note on the first open of a session
  local st = T:HuntState()
  st.packNew = 2
  UI.Open("hunt")
  local S = UI.S
  ck(S.side.info:GetText():find("pack hunted 2 leads") and st.packNew == nil, "the pack's note on the first open: " .. tostring(S.side.info:GetText()))
  -- the help card first: no locked card under it (a warrior on a fresh account)
  UI.view:Close()
  T:SetClass("WARRIOR")
  T:HuntAccount().helped = nil
  UI.Open("hunt")
  ck(UI.view.help:IsShown() and not S.locked:IsShown(), "the help card alone")
  UI.view.help:Close(); UI.view.help.scripts.OnUpdate(UI.view.help, 1)
  ck(not UI.view.help:IsShown() and S.locked:IsShown(), "the locked card once the help is closed")
  UI.view:Close()
  -- the note after a cat switch: the Rogue's own
  T:SetClass("ROGUE")
  T:ProfState().huntReach = 2
  T:HuntState().packNew = 1
  UI.Open("hunt")
  ck(S.side.info:GetText():find("pack hunted 1 lead") and T:HuntState().packNew == nil, "the note after a switch: " .. tostring(S.side.info:GetText()))
  UI.view:Close()
  T:SetClass("HUNTER")
  -- a numeric-string lead clock is cleaned, and leads still come
  st = T:HuntState()
  st.leadT = tostring(_now)
  H.def.repair(st)
  ck(st.leadT == nil or type(st.leadT) == "number", "the lead clock as a number")
  local okL = pcall(T.HuntLeads, T)
  ck(okL, "leads read with no error")
  -- the light: the table form when the old one is refused, for a normal beast too
  UI.Open("hunt")
  if UI.view.help:IsShown() then UI.view.help:Hide() end
  local lit
  S.model.SetLight = function(m, on, a) if type(a) ~= "table" then error("old form") end; lit = a end
  UI.ModelReload()
  ck(lit and lit.ambientIntensity == 0.7 and lit.diffuseIntensity == 0.8, "a normal beast's own light in the table form")
  -- a quiet frame on the field: no state read, no re-anchor
  local reads, anchors = 0, 0
  local realState = T.HuntState
  T.HuntState = function(self, ...) reads = reads + 1; return realState(self, ...) end
  local realPt = S.field.SetPoint
  S.field.SetPoint = function(...) anchors = anchors + 1; return realPt(...) end
  local ct = UI.StartTrail()
  ct.trail.t = 0; ct.done = false
  UI.Finish()
  UI.Render(1 / 60)   -- (the first frame places the field)
  reads, anchors = 0, 0
  for _ = 1, 30 do UI.Render(1 / 60) end
  ck(reads == 0, "no state read a frame after a Cold Trail: " .. reads)
  ck(anchors == 0, "no re-anchor while nothing shakes: " .. anchors)
  T.HuntState = realState
  S.field.SetPoint = realPt
  -- Hunt again, or a Cold Trail when no hunt can start
  local fake = { beast = H.BEASTS[1], grade = H.GRADES[2], lines = { "x" } }
  st.leads = 2
  UI.ShowResult(fake)
  ck(S.result.again:IsShown() and S.result.again:GetText() == "Hunt again", "Hunt again with a lead")
  st.leads = 0
  UI.ShowResult(fake)
  ck(S.result.again:IsShown() and S.result.again:GetText() == "Cold Trail", "a Cold Trail with no lead")
  S.result.again.scripts.OnClick(S.result.again)
  ck(S.h and S.h.cold, "it follows a Cold Trail")
  UI.view:Close()
  -- the knife's slip is told
  UI.Open("hunt")
  if UI.view.help:IsShown() then UI.view.help:Hide() end
  st.leads = 3
  local cx, cy = 0, 0
  UI.CursorOverride = function() return cx, cy end
  local h = UI.Start()
  TRACK(h); STALK(h)
  UI.Render(1 / 60)
  ck(h.phase == "skin", "to the cut")
  local said = {}
  local realAdd = S.floats.Add
  S.floats.Add = function(self, text, ...) said[#said + 1] = text; return realAdd(self, text, ...) end
  cx, cy = h.skin:PointAt(0)
  UI.Press("LeftButton")
  UI.Step(1 / 60)
  cx, cy = cx + 2, cy + 200
  UI.Step(1 / 60)
  local slip = false
  for _, t in ipairs(said) do if t:find("knife slipped") then slip = true end end
  ck(slip and not h.skin.holding, "the slip is told: " .. table.concat(said, "|"))
  ck(S.hint:GetText():find("knife slips"), "the hint tells it too")
  S.floats.Add = realAdd
  UI.view:Close()
  -- Magmadar's watched half, and the half to come during the warning
  st.reach, st.leads = 9, 3
  st.sel = "magmadar"
  UI.Open("hunt")
  if UI.view.help:IsShown() then UI.view.help:Hide() end
  local hm = UI.Start()
  ck(hm and hm.beast.key == "magmadar", "a Magmadar hunt")
  TRACK(hm)
  UI.Render(1 / 60)
  local sk = hm.stalk
  sk.state, sk.watch, sk.timer = "warn", "top", 0.5
  UI.Render(1 / 60)
  ck(S.half:IsShown() and S.halfEdge:IsShown() and S.halfShown == "bottom", "the warning shows the half to come")
  sk.state, sk.watch = "look", "bottom"
  UI.Render(1 / 60)
  ck(S.half:IsShown() and S.halfShown == "bottom", "the watched half")
  -- the sign: the Spoor, short enough to read
  st.spoor = 2e9
  UI.Refresh()
  local sub = UI.view.sign.sub:GetText()
  ck(sub:find("2.00B Spoor") and not sub:find("Elder"), "the sign's Spoor: " .. sub)
  UI.view:Close()
  -- one Star, not 1 Stars
  st.spoor, st.season = 0, 1e5
  UI.Open("season")
  ck(UI.T.season.gain:GetText():find("1 Star|r") and not UI.T.season.gain:GetText():find("1 Stars"), "one Star: " .. UI.T.season.gain:GetText())
  UI.view:Close()
  -- compact: the field's reach grows to match the smaller view, and the character view covers it
  win:SetCompact(true)
  st.sel, st.leads = "humar", 3
  T:PGState("hunt").pg.d.hunts = 0
  UI.Open("hunt")
  if UI.view.help:IsShown() then UI.view.help:Hide() end
  ck(UI.uiK and UI.uiK < 0.6, "compact scale noted: " .. tostring(UI.uiK))
  local hc = UI.Start()
  ck(hc and hc.reach > 1.9 and hc.skinOpts.tol > H.Tolerance(st) * 1.9, "the cut line keeps its size on the screen")
  win:ShowCharacterView(true)
  ck(not UI.view:IsShown() and UI.view:IsOpen(), "the character view over the hunt")
  win:ShowCharacterView(false)
  ck(UI.view:IsShown(), "and the hunt back")
  UI.view:Close()
  win:SetCompact(false)
  ck(UI.uiK == 1 or UI.uiK == nil or not UI.view:IsShown(), "full size again")
  UI.CursorOverride = nil
''', "final")


def _text():
    bad = []
    for fn in ("HuntData.lua", "HuntField.lua", "Hunt.lua", "UI_Hunt.lua", "UI_HuntCamp.lua"):
        src = open(os.path.join(ROOT, fn), encoding="utf-8").read()
        for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', src):
            s = m.group(1)
            if "—" in s or ("!" in s and " " in s and not s.startswith("^")):
                bad.append("%s: %s" % (fn, s))
        if "—" in src:
            bad.append(fn + ": an em dash")
    notes = open(os.path.join(ROOT, "notes", "1.7.17", "rarehunt.md"), encoding="utf-8").read()
    if "!" in notes or "—" in notes:
        bad.append("notes")
    lines = [l for l in notes.splitlines() if l.strip()]
    if not (lines[0].startswith("**") and 2 <= len(lines) - 1 <= 6 and all(l.startswith("- ") for l in lines[1:])):
        bad.append("notes: a bold heading and 2 to 6 bullets")
    if bad:
        raise AssertionError("rare hunt text: " + "; ".join(bad))

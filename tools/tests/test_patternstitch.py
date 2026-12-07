# 1.8.0 Pattern Stitch, the Tailoring mini-game (PatternStitchData.lua, PatternStitch.lua,
# PatternStitchArt.lua, UI_PatternStitch.lua) and its hooks (the kit's function-valued idle.offline,
# the Masterwork bonus and used lists, the Professions page card in Tailoring, the Compendium's source lines).
# Data: 18 patterns, 3 a cloth tier, every one inside the cloth and sewable to an S at a fair pace,
# pins and glints where they belong, the Twin Needle's half-size copy.
# Rules: who plays (cloth cats) and the one free practice round for the rest; Fresh rounds pay seconds
# of the cat's own income through ONE EarnGold and at most 12 a day; practice pays no gold or coins;
# reputation and TapCoin caps (coins per account, one cap shared by every mini-game); spools, the
# Tailor's Eye and the Masterwork cap; rare finds (A or S, pity from S seams only, 4 a day per account);
# skill-ups from Fresh and practice rounds, 5 a day, at teach levels near each tier's skill; a round
# is begun and paid on the cat that made it; no pouch chests; the Seam Streak per green stitch; the
# Seven-Glint Chain can be earned; the needle can be picked up along its shaft; upgrades
# and Workroom tiers with their real-profession gates; kittens (ceiling, offline share with the Night
# Lamp, never gold), the Spool Winder once a day; Bolts (rack, seam, 2 a day, own pool); Monograms (a
# crest per class, paid at the best cloth tier) and the Twin Needle; the Silver Thimble hand tool; Season close (gain, minimum, keeps, a weekly spool, no caps refilled); milestones
# (items once per cat, TapCoins once per account, titles, Bobbin); merge; repair of broken saves; the
# Trade Quest counter; the Nimble Needle perk (cloth cats only); test boosts.
# UI: the card in the Tailoring view (and the free round's offer in Blacksmithing), the takeover and its four tabs, sewing with the cursor, the result card,
# buying, closing a Season, the locked card and the free round, no new textures once warm, the
# result card's room for every line (after the grade stamp), the Workroom wall in the Guild view,
# a class switch on another tab, the free round's card, the kittens' basket on opening, compact.
# Plain text: no exclamation marks or em dashes in player-facing strings and the notes.
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")


def check(seed, load_addon):
    _data(seed, load_addon)
    _rules(seed, load_addon)
    _economy(seed, load_addon)
    _season(seed, load_addon)
    _ui(seed, load_addon)
    _text()
    print("pattern stitch section (patterns and seams, who plays, Fresh gold in income seconds with Renown once, "
          "caps per cat and per account, spools and the Tailor's Eye, rare finds, skill, upgrades and Workroom "
          "tiers, kittens and the Spool Winder, Bolts, Monograms, Twin Needle, Seasons, milestones, merge, repair, "
          "quests, perk, boosts; the Tailoring card, takeover, sewing, tabs, locked card, pools; plain text): "
          "all checks passed")


PRELUDE = r'''
  local T = TapCatForever
  local PG, PS = T.PG, T.PS
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function near(a, b, eps) return math.abs((a or 0) - (b or 0)) <= (eps or 1e-6) * math.max(1, math.abs(b or 0)) end
  _now = 1900000000 - 1900000000 % 86400 + 3600
  time = function() return _now end
  GetServerTime = function() return _now end
  T:SetClass("MAGE")
  local function learn(skill)
    local s = T:ProfState()
    s.skill.tailoring = skill or s.skill.tailoring or 1
  end
  -- sews a round along its own line: `off` units beside it, at `pace` x 1.3 the pattern's pace
  local function SEW(round, off, pace)
    local seam = round.seam
    local g = seam.geo
    T:PSBegin(round)
    seam:Grab(g.px[1], g.py[1])
    local speed = g.len / g.secs * 1.3 * (pace or 1)
    local s, dt, t = 0, 1 / 30, 0
    while not seam:Done() and t < 1000 do
      s = s + speed * dt
      local x, y = PS.PointAt(g, math.min(s, g.len))
      seam:Step(dt); seam:Move(x, y + (off or 0))
      t = t + dt
    end
    return T:PSFinish(round)
  end
  local function play(key, off, pace, opts)
    local r, why = T:PSNewRound(key or "linenvest", opts)
    if not r then return nil, why end
    return SEW(r, off, pace)
  end
'''


def _run(lua, body, what):
    r = lua.execute(PRELUDE + body + "\n  return table.concat(fails, '; ')")
    if r:
        raise AssertionError("pattern stitch %s: %s" % (what, r))


def _data(seed, load_addon):
    lua = load_addon()
    _run(lua, r'''
  ck(#PS.PATTERNS == 18, "18 patterns")
  for t = 1, 6 do ck(#PS.TierPatterns(t) == 3, "3 patterns in tier " .. t) end
  local keys = {}
  for _, p in ipairs(PS.PATTERNS) do
    ck(not keys[p.key], "unique key " .. p.key); keys[p.key] = true
    ck(p.name and p.about and p.icon and p.gear, "pattern fields " .. p.key)
    for _, mirror in ipairs({ false, true }) do
      local g = PS.Geometry(p.key, mirror)
      local inside = true
      for i = 1, #g.px do if g.px[i] < 4 or g.py[i] < 4 or g.px[i] > PS.CW - 4 or g.py[i] > PS.CH - 4 then inside = false end end
      ck(inside, "inside the cloth " .. p.key .. tostring(mirror))
      if mirror then
        local half = true
        for i = 1, #g.px do if g.px[i] > PS.CW / 2 - 4 then half = false end end
        ck(half, "the Twin Needle's copy fits the left half " .. p.key)
      end
      ck(g.secs >= 25 and g.secs <= 40, "25 to 40 seconds " .. p.key)
      ck(#g.pins == PS.TIERS[p.tier].pins, "pins " .. p.key .. " " .. #g.pins)
      ck(#g.glints == PS.TIERS[p.tier].glints, "glints " .. p.key)
      for _, q in ipairs(g.pins) do ck(PS.MinDist(g, q.x, q.y) >= (PS.TIERS[p.tier].green + 5) * g.scale - 1e-6, "a pin clear of the line " .. p.key) end
      -- a perfect seam at 1.3 x the pace is an S, with no pricks
      local seam = PS.NewSeam(p.key, { mirror = mirror })
      seam:Grab(g.px[1], g.py[1])
      local s, speed = 0, g.len / g.secs * 1.3
      while not seam:Done() do
        s = s + speed / 30
        local x, y = PS.PointAt(g, math.min(s, g.len))
        seam:Step(1 / 30); seam:Move(x, y)
      end
      local r = seam:Result()
      ck(seam.why == "done" and r.completion == 1 and r.R == 0 and r.pricks == 0 and r.glintsHit == #g.glints, "a clean seam " .. p.key)
      ck(PG.Grade("ps", r.score).key == "S", "S at 1.3x " .. p.key .. " " .. r.score)
    end
  end
  local g = PS.Geometry("monogram")
  ck(g and g.secs == 20 and #g.pins == 0, "the Monogram: 20 s, no pins")
  -- each cloth class's own crest: inside the cloth, 20 s, no pins, a clean seam is an S
  local nm = 0
  for cl, m in pairs(PS.MONOGRAMS) do
    nm = nm + 1
    ck(m.monogram and m.class == cl and PS.PATTERN_BY_KEY[m.key] == m and PS.MonogramFor(cl) == m, "the " .. cl .. " Monogram")
    local mg = PS.Geometry(m.key)
    ck(mg.secs == 20 and #mg.pins == 0, "20 s, no pins " .. m.key)
    local inside = true
    for i = 1, #mg.px do if mg.px[i] < 4 or mg.py[i] < 4 or mg.px[i] > PS.CW - 4 or mg.py[i] > PS.CH - 4 then inside = false end end
    ck(inside, "inside the cloth " .. m.key)
    local seam = PS.NewSeam(m.key)
    seam:Grab(mg.px[1], mg.py[1])
    local s, speed = 0, mg.len / mg.secs * 1.3
    while not seam:Done() do
      s = s + speed / 30
      local x, y = PS.PointAt(mg, math.min(s, mg.len))
      seam:Step(1 / 30); seam:Move(x, y)
    end
    ck(PG.Grade("ps", seam:Result().score).key == "S", "a clean Monogram is an S " .. m.key)
  end
  ck(nm == 3 and PS.MonogramFor("WARRIOR") == PS.MONOGRAM and PS.MonogramFor(nil) == PS.MONOGRAM, "three class crests and a fallback")
  -- grabbing only near the needle; the clock waits for it
  local seam = PS.NewSeam("linenvest")
  ck(not seam:Grab(300, 200), "a grab away from the needle does nothing")
  seam:Step(5); ck(seam:Left() == seam.secs, "no clock before the needle is picked up")
  ck(seam:Grab(seam.geo.px[1] + 5, seam.geo.py[1] + 5), "grab near the start")
  local out = seam:Move(seam.geo.px[1] + 60, seam.geo.py[1] + 80)
  ck(#out == 0 and seam.events[#seam.events].kind == "lost", "far off the line: nothing laid")
  for _ = 1, 50 do seam:Step(1) end
  ck(seam:Done() and seam.why == "time" and seam:Result().score < 0.1, "out of time")
  -- off the line by a little: gold stitches, no S
  local r2 = PS.NewSeam("linenvest")
  local g2 = r2.geo
  r2:Grab(g2.px[1], g2.py[1])
  local s = 0
  while not r2:Done() do
    s = s + g2.len / g2.secs * 1.3 / 30
    local a = math.min(s, g2.len)
    local x, y = PS.PointAt(g2, a)
    local x0, y0 = PS.PointAt(g2, math.max(0, a - 2))
    local x1, y1 = PS.PointAt(g2, math.min(g2.len, a + 2))
    local dx, dy = x1 - x0, y1 - y0
    local n = math.sqrt(dx * dx + dy * dy); if n < 1e-6 then dx, dy, n = 1, 0, 1 end
    local off = (r2.green + r2.gold) / 2
    r2:Step(1 / 30); r2:Move(x - dy / n * off, y + dx / n * off)
  end
  local res = r2:Result()
  ck(res.Y > 0 and res.G == 0 and PG.Grade("ps", res.score).key ~= "S", "off the line: gold, not an S")
''', "data")


def _rules(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  -- who plays
  for _, cl in ipairs({ "MAGE", "PRIEST", "WARLOCK" }) do T:SetClass(cl); ck(T:PSOpen(), cl .. " plays") end
  T:SetClass("WARRIOR")
  ck(not T:PSOpen(), "a warrior does not")
  local coins0, life0 = T.db.coins, T:ProfState().lifetime
  local res = play("silkhood")
  ck(res and res.grade and res.stitches == 0 and (res.gold or 0) == 0, "the free round pays nothing")
  ck(T.db.coins == coins0 and T:ProfState().lifetime == life0, "no coins or gold from the free round")
  ck(T:PSState().freeTry and T:PSState().stitches == 0, "the free round is used")
  ck(not T:PSNewRound("linenvest"), "only one free round")
  ck(not T:PSBuy("needle"), "a warrior buys nothing")

  -- a Mage: Fresh rounds pay seconds of the cat's own income, one EarnGold each
  T:SetClass("MAGE"); learn(1)
  T.GatherIncome = function(self, fam) return fam == "cloth" and 1000 or 0 end
  local calls = {}
  local realEarn = T.EarnGold
  T.EarnGold = function(self, n) calls[#calls + 1] = n; return realEarn(self, n) end
  local n, mx = T:PGCharges("ps")
  ck(n == 4 and mx == 4, "4 Fresh rounds")
  local st = T:PSState()
  local rep0 = T:GuildRep("tailoring")
  local res = play("linenvest")
  ck(res.fresh and res.grade.key == "S", "a Fresh S")
  ck(#calls == 1 and near(calls[1], 400 * 1000), "one EarnGold of 400 s of income: " .. tostring(calls[1]))
  ck(res.gold > 0 and res.coins == 5 and res.spool, "gold, 5 TapCoins and a spool")
  ck(T:GuildRep("tailoring") - rep0 == 50, "50 Silken Thread reputation")
  ck(st.spools == 1 and st.stars.linenvest == 3, "spool and 3 stars")
  ck(T.db.stats.seamsSewn == 1, "the quest counter")
  local fresh = res.stitches
  -- practice: no gold, no coins, a third of the Stitches
  st.saveFresh = true
  local coins = T.db.coins
  calls = {}
  local p = play("linenvest")
  ck(not p.fresh and #calls == 0 and T.db.coins == coins and (p.gold or 0) == 0, "practice: no gold or coins")
  ck(math.abs(p.stitches * 3 - fresh) <= 3, "practice: a third of the Stitches " .. p.stitches .. " " .. fresh)
  ck(T:PGCharges("ps") == 3, "practice keeps the Fresh rounds")
  st.saveFresh = nil
  -- 12 Fresh payouts a day at most, 40 TapCoins a day per account, 250 reputation a day
  for _ = 1, 3 do play("linenvest") end
  ck(T:PGCharges("ps") == 0, "all 4 used")
  ck(not play("linenvest").fresh, "then practice")
  for _ = 1, 12 do T:PGRefill("ps"); for _ = 1, 4 do play("linenvest") end end
  ck(T:PGUsed("ps", "payouts", "day") == 12, "12 payouts a day: " .. T:PGUsed("ps", "payouts", "day"))
  ck(T:GuildRep("tailoring") - rep0 == 250, "250 reputation a day: " .. (T:GuildRep("tailoring") - rep0))
  ck(T:PGRepLeft() == 0 and T:PGRep(20) == 0, "the mini-games' shared daily reputation cap: no other game pays past it today")
  ck(T:PGUsed("ps", "coins", "day", "account") == 40, "40 TapCoins a day")
  T:SetClass("PRIEST"); learn(1)
  T:PGRefill("ps")
  local c0 = T.db.coins
  local pr = play("linenvest")
  ck(pr.fresh and (pr.coins or 0) == 0 and T.db.coins == c0, "the TapCoin cap is per account")
  -- every mini-game shares the one cap of 40 a day per account
  PG.Register({ key = "pgtest", name = "Test Game", coins = { day = 40 } })
  ck(T:PGCoinsLeft("pgtest") == 0 and T:PGCoins("pgtest", 5) == 0, "a second mini-game gets none of the 40 already paid")
  T.db.pgkit.pg.d = {}
  ck(T:PGCoins("pgtest", 50) == 40, "a game's own cap: " .. T:PGUsed(nil, "coins", "day", "shared"))
  T.db.ps.pg.d.coins = 0
  ck(T:PGCoinsLeft("ps") == 0 and T:PGCoins("ps", 3) == 0, "the shared cap holds after another game paid it")
  T.db.pgkit.pg.d = {}; T.db.pgkit.pg.day = nil
  T:PGAccount("pgtest").pg.d = {}
  T:PGCoins("ps", 30)
  ck(T:PGCoins("pgtest", 50) == 10 and T:PGUsed(nil, "coins", "day", "shared") == 40, "30 and 10 make the 40")
  PG.ResetDaily(T)
  ck(T:PGCoinsShared() == 40, "a new day refills the shared cap")
  ck((pr.gold or 0) > 0, "the priest's own payouts")
  T.EarnGold = realEarn
  T:SetClass("MAGE")

  -- spools: hold 3, one used by the next Tailoring gear craft, the Masterwork cap
  st = T:PSState()
  ck(st.spools == 3, "spools held at 3: " .. st.spools)
  local rec
  for _, r in ipairs(T.RECIPES.tailoring) do if r.gear and not r.starter and r.mats and r.mats.wool then rec = r; break end end
  ck(rec, "a wool recipe")
  local base = T.MASTERWORK_CHANCE + 0.03 * T:RenownPerk("masterwork")
  ck(near(T:MasterworkChance(rec), base + 0.15), "+15% with a spool: " .. T:MasterworkChance(rec))
  for _, fn in ipairs(T.MASTERWORK_USED) do fn(T, rec) end
  ck(st.spools == 2, "a spool is used")
  local other
  for prof, list in pairs(T.RECIPES) do
    if prof ~= "tailoring" then for _, r in ipairs(list) do if r.gear and not r.starter then other = other or r end end end
  end
  if other then ck(near(T:MasterworkChance(other), base), "no bonus on other crafts") end
  -- the Tailor's Eye
  for _, p in ipairs(PS.TierPatterns(2)) do st.stars[p.key] = 3 end
  ck(PS.Eye(st, 2) and not PS.Eye(st, 3), "the wool Eye")
  ck(near(PS.EyeBonus(T, rec), 0.02), "+2% from the wool Eye on a wool recipe")
  for _, p in ipairs(PS.TierPatterns(1)) do st.stars[p.key] = 3 end
  ck(near(PS.EyeBonus(T, rec), 0.04), "linen and wool: +4%")
  local linenRec
  for _, r in ipairs(T.RECIPES.tailoring) do
    if r.gear and not r.starter and r.mats and r.mats.linen and not r.mats.wool and not r.mats.silk then linenRec = r; break end
  end
  if linenRec then ck(near(PS.EyeBonus(T, linenRec), 0.02), "a linen recipe: only the linen Eye") end
  T.MASTERWORK_BONUS[#T.MASTERWORK_BONUS + 1] = function() return 0.9 end
  ck(near(T:MasterworkChance(rec), 0.5), "the Masterwork chance stops at 50%")
  T.MASTERWORK_BONUS[#T.MASTERWORK_BONUS] = nil
  -- a real craft uses a spool
  local s2 = T:ProfState()
  s2.skill.tailoring = 300
  for m, k in pairs(rec.mats) do s2.mats[m] = (s2.mats[m] or 0) + k * 2 end
  local before = st.spools
  if T:CanCraft(rec) then T:Craft(rec); ck(st.spools == before - 1, "Craft uses a spool") end

  -- rare finds: an A or S Fresh round, pity, 4 a day per account
  for _, cl in ipairs({ "MAGE", "PRIEST", "WARLOCK" }) do
    T:SetClass(cl); learn(300)
    local cst = T:PSState()
    cst.pg.d, cst.pg.day = {}, nil
  end
  T.db.ps.pg.d, T.db.ps.pg.day = {}, nil
  for _, cl in ipairs({ "MAGE", "PRIEST", "WARLOCK" }) do
    T:SetClass(cl)
    for _ = 1, 3 do T:PGRefill("ps"); T:PSState().pg.pity = 50; play("linenvest") end
  end
  ck(T:PGUsed("ps", "rare", "day", "account") == 4, "4 rare finds a day per account: " .. T:PGUsed("ps", "rare", "day", "account"))
  T:SetClass("MAGE")
  T.db.ps.pg.d, T.db.ps.pg.day = {}, nil
  T:PSState().pg.d, T:PSState().pg.day = {}, nil
  T:PSState().pg.pity = 0
  T:PGRefill("ps")
  local c = play("linenvest", 40)
  ck(c.grade.key == "C" and T:PSState().pg.pity == 0, "a C rolls no find")
  -- pity counts S seams only: an A rolls at the same chance but never counts toward a sure find
  local mst = T:PSState()
  mst.saveFresh = true
  local offA
  for o = 2, 40 do
    local x = play("linenvest", o)
    if x.grade.key == "A" then offA = o; break end
  end
  mst.saveFresh = nil
  ck(offA, "an offset that sews an A")
  if offA then
    local realChance = T.RARE_FIND_CHANCE
    T.RARE_FIND_CHANCE = 0   -- only pity can find now
    T.db.ps.pg.d, T.db.ps.pg.day = {}, nil
    mst.pg.d, mst.pg.day = {}, nil
    mst.pg.pity = 0
    for _ = 1, 20 do
      T:PGRefill("ps")
      local x = play("linenvest", offA)
      ck(x.fresh and x.grade.key == "A" and not x.find, "a Fresh A finds nothing at 0% chance")
    end
    ck(mst.pg.pity == 0, "A grades never count toward pity: " .. mst.pg.pity)
    local found = 0
    for k = 1, 12 do T:PGRefill("ps"); local x = play("linenvest"); if x.find and found == 0 then found = k end end
    ck(found == 12, "a sure find on the 12th S seam: " .. found)
    T.RARE_FIND_CHANCE = realChance
  end

  -- Tailoring skill: Fresh and practice rounds, at most PS.SKILL_DAY points a day, at teach levels near each tier's skill
  for i, t in ipairs(PS.TIERS) do ck(PS.TEACH[i] >= t.skill and PS.TEACH[i] <= math.max(t.skill, 270), "teach level " .. i .. ": " .. PS.TEACH[i]) end
  ck(PS.TEACH[6] == PS.TIERS[6].skill and PS.TEACH[4] < PS.TIERS[6].skill, "specialization teaches at its own skill")
  T:SetClass("WARLOCK")
  local ws = T:ProfState()
  ck(T:ProfUnlocked("tailoring"), "Tailoring is a family craft, always open to a cloth cat")
  ws.skill.tailoring = 1
  local wst = T:PSState()
  wst.pg.d, wst.pg.day = {}, nil
  wst.saveFresh = true
  for _ = 1, 10 do play("linenvest") end
  ck(ws.skill.tailoring > 1 and ws.skill.tailoring <= 1 + PS.SKILL_DAY, "practice rounds teach skill too: " .. ws.skill.tailoring)
  wst.saveFresh = nil
  for _ = 1, 6 do T:PGRefill("ps"); for _ = 1, 4 do play("linenvest") end end
  ck(ws.skill.tailoring == 1 + PS.SKILL_DAY and T:PSSkillLeft() == 0, "Fresh and practice rounds: 5 points a day: " .. ws.skill.tailoring)
  wst.pg.d, wst.pg.day = {}, nil
  for _ = 1, 3 do T:PGRefill("ps"); play("linenvest") end
  ck(ws.skill.tailoring > 1 + PS.SKILL_DAY, "more the next day: " .. ws.skill.tailoring)
  ws.skill.tailoring = 100
  ck(T:PSPatternOpen("pearlcloak") and not T:PSPatternOpen("silkhood"), "patterns open with the skill")
  ck(not T:PSNewRound("runecloak"), "a closed pattern can't be sewn")

  -- no pouch chests from Pattern Stitch (neither design has them)
  ck(not (PS.def.chests and ((PS.def.chests.pouches or 0) > 0 or (PS.def.chests.big or 0) > 0)), "no chests")
  T:SetClass("MAGE"); learn(300)
  do
    local chests = {}
    local realAward = T.AwardChest
    T.AwardChest = function(_, k) chests[#chests + 1] = k end
    T:PGRefill("ps")
    local res = play("linenvest")
    T.AwardChest = realAward
    ck(res.fresh and res.grade.key == "S" and #chests == 0 and not res.pouch, "a Fresh S gives no chest: " .. #chests)
    for _, l in ipairs(res.lines) do ck(not l.text:find("Darkmoon"), "no Darkmoon line") end
  end

  -- a round belongs to the cat that made it: switching cats on another tab changes nothing
  do
    local m = T:PSState(); m.up.hoop = 1; m.mono = 1; m.stitches = 0
    local r = T:PSNewRound("linenvest", { mono = true })
    ck(r and r.mono and r.cls == "MAGE", "a Monogram round on the Mage")
    T:SetClass("PRIEST"); learn(1)
    local p = T:PSState()
    local pStitches, pMono = p.stitches, p.mono or 0
    local res = SEW(r)
    ck(m.mono == 0 and m.stitches > 0 and res.stitches == m.stitches, "the Mage's Monogram is used and paid to the Mage: " .. m.mono .. " " .. m.stitches)
    ck(p.stitches == pStitches and (p.mono or 0) == pMono, "the Priest gets nothing: " .. p.stitches)
    T:SetClass("MAGE")
    T:PGRefill("ps")
    local r2 = T:PSNewRound("runecloak")
    T:SetClass("PRIEST")
    local s0, skill0 = p.stitches, T:ProfSkill("tailoring")
    local res2 = SEW(r2)
    ck(p.stitches == s0 and not p.stars.runecloak and T:ProfSkill("tailoring") == skill0, "a Runecloth round made on the Mage pays nothing to the Priest")
    ck(res2.fresh and (m.stars.runecloak or 0) >= 1, "it is the Mage's Fresh round and record")
    T:SetClass("MAGE")
  end

  -- the Seam Streak: +1% a green stitch in a row, +25% cap a Steady Paw level, x3 at level 8 on a long seam
  do
    local st = T:PSState()
    st.up = { paw = 8 }; st.saveFresh = true
    local res = play("runecloak")
    ck(res.seam.streakBest >= 200 and near(res.streak, 3), "x3 at Steady Paw 8 on the Runecloth Cloak: " .. res.seam.streakBest .. " " .. res.streak)
    st.up.paw = 1
    res = play("runecloak")
    ck(near(res.streak, 1.25), "level 1 caps at +25%: " .. res.streak)
    st.up.paw = 4
    res = play("linenvest")
    ck(res.streak > 1.9 and res.streak <= 2.0, "level 4 on the Brown Linen Vest: " .. res.streak)
    -- the Seven-Glint Chain: every glint of a Runecloth seam
    ck(PS.WALL[1].key == "glint7" and res.seam.chainBest < PS.WALL_CHAIN, "a Linen seam has too few glints")
    local rc = play("runecloak")
    ck(rc.seam.chainBest >= PS.WALL_CHAIN and st.wall.glint7, "the Seven-Glint Chain: " .. rc.seam.chainBest)
    st.saveFresh = nil
    st.wall.glint10 = true
    PS.Repair(st)
    ck(st.wall.glint10 == nil and st.wall.glint7, "old wall keys cleaned")
  end

  -- the needle can be picked up anywhere along it, not only at its tip
  do
    local seam = PS.NewSeam("linenvest")
    local g = seam.geo
    ck(seam:Grab(g.px[1] + 25, g.py[1] - 25), "the needle's eye picks it up")
    seam:Release()
    ck(not seam:Grab(g.px[1] - 25, g.py[1] + 25), "the other side of the tip does not")
    ck(not seam:Grab(g.px[1] + 40, g.py[1] + 10), "beside the needle does not")
  end
''', "rules")


def _economy(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  learn(300)
  local st = T:PSState()
  local s = T:ProfState()
  -- upgrades: costs, the tier lock, the multiplier
  ck(T:PSUpgradeCost("needle") == 25 and T:PSUpgradeCost("wax") == 150, "costs")
  ck(not T:PSBuy("needle"), "no Stitches, no buy")
  st.stitches = 1e4
  ck(T:PSBuy("needle") and st.stitches == 1e4 - 25 and st.up.needle == 1, "buy")
  ck(near(T:PSMult(), 1.1), "x1.1")
  ck(T:PSTier() == 1 and not T:PSBuy("kitten"), "kittens need the Tailor's Stall")
  -- Workroom tiers: Stitches this Season, then the real profession's gates
  st.season = 3000
  ck(T:PSTier() == 2, "the Stall at 3,000")
  st.season = 1e6
  s.skill.tailoring = 140
  ck(T:PSTier() == 2, "the Workroom needs Tailoring 150")
  s.skill.tailoring = 300
  ck(T:PSTier() == 3, "the Workroom")
  st.season = 2e8
  ck(T:PSTier() == 3, "the Atelier needs Expert")
  T:AddGuildRep("tailoring", 3000 - T:GuildRep("tailoring"))
  ck(T:PSTier() == 4, "the Atelier")
  st.season = 1e10
  T:AddGuildRep("tailoring", 7500 - T:GuildRep("tailoring"))
  s.renownEver, s.renown = 100, 0
  ck(T:PSTier() == 4, "the Royal Workroom needs 500 Renown earned")
  s.renownEver = 500
  ck(T:PSTier() == 5, "the Royal Workroom")
  -- specialization patterns pay like Runecloth before the Atelier
  st.season = 1e6
  ck(T:PSPayTier("moonvest") == 5 and T:PSPayTier("runecloak") == 5, "spec pays tier 5 before the Atelier")
  st.season = 2e8
  ck(T:PSPayTier("moonvest") == 6, "tier 6 at the Atelier")

  -- kittens: a rate, a ceiling of 8 reference rounds an hour, the Night Lamp away, never gold
  st.season, st.stitches = 3000, 1e9
  ck(T:PGIdleRate("ps") == 0, "no kittens, no rate")
  ck(T:PSBuy("kitten") and T:PSBuy("kitten"), "two kittens")
  ck(T:PGIdleRate("ps") == 0, "no reference round yet")
  st.pg.best = { 1e6, 1e6, 1e6, 1e6, 1e6 }
  local M = T:PSMult() * PS.TierMult(T:PSBestTier())
  ck(near(T:PGIdleRate("ps"), 0.4 * 2 * M), "0.4 a second each, times M and the best cloth: " .. T:PGIdleRate("ps"))
  st.pg.best = { 100 }
  ck(near(T:PGRef("ps"), 20), "the reference round counts missing runs as 0")
  ck(near(T:PGIdleRate("ps"), 8 * 20 / 3600), "the ceiling: 8 reference rounds an hour")
  st.pg.best = { 1e6, 1e6, 1e6, 1e6, 1e6 }
  local rate = T:PGIdleRate("ps")
  local gold0 = s.gold
  PG.MODULE.advance(T, 1000, true)
  ck(near(st.pg.idle.amt, rate * 1000 * 0.5), "away: 50% " .. st.pg.idle.amt)
  st.up.lamp = 2
  st.pg.idle.amt = 0
  PG.MODULE.advance(T, 1000, true)
  ck(near(st.pg.idle.amt, rate * 1000 * 0.7), "the Night Lamp: 70%")
  PG.MODULE.advance(T, 1000, false)
  ck(near(st.pg.idle.amt, rate * 1000 * 1.7), "while playing: 100%")
  ck(s.gold == gold0, "kittens never pay gold")
  local before = st.stitches
  local got = T:PSCollect()
  ck(got > 0 and st.stitches == before + got and st.pg.idle.amt < 1, "collect into Stitches")
  -- the Spool Winder: one spool a realm day on a day the kittens sewed
  st.up.bobbin, st.spools = 3, 0
  PG.MODULE.advance(T, 3600, true); PG.MODULE.advance(T, 3600, true)
  T:PSCollect()
  ck(st.spools == 1, "one spool a day: " .. st.spools)
  _now = _now + 86400
  PG.MODULE.advance(T, 3600, true); T:PSCollect()
  ck(st.spools == 2, "and one the next day")
  -- the Pattern Drawer: 5 Fresh rounds
  st.up.drawer = 1
  T:PGRefill("ps")
  ck(select(2, T:PGCharges("ps")) == 5, "the drawer stores 5")

  -- Bolts: a rack, a seam, Stitches; 2 sold a day through the bolt pool
  st.up.rack, st.seams, st.bolts = nil, 0, 0
  ck(not T:PSMakeBolt(), "no rack")
  st.up.rack = 1
  ck(not T:PSMakeBolt(), "no seam")
  st.season = 2e8
  local best = T:PSBestTier()
  local key = PS.TierPatterns(best)[1].key
  local res = play(key)
  ck(res.grade.key == "S" or res.grade.key == "A", "a good round on the best cloth: " .. res.grade.key)
  ck(st.seams == 1, "a Finishing Seam: " .. st.seams)
  play("linenvest")
  ck(st.seams == 1, "not from a lower cloth")
  play(key); play(key)
  ck(st.seams == 2, "hold 2, earn 2 a day: " .. st.seams)
  st.stitches = 0
  ck(not T:PSMakeBolt(), "Stitches needed")
  st.stitches = 1e15
  local cost = T:PSBoltCost()
  ck(near(cost, math.max(1000, math.floor(40 * T:PGRef("ps") + 0.5))), "40 reference rounds: " .. cost)
  ck(T:PSMakeBolt() and T:PSMakeBolt() and not T:PSMakeBolt(), "two on the rack")
  ck(st.bolts == 2 and st.seams == 0, "seams used")
  T.GatherIncome = function() return 1000 end
  local calls = {}
  local realEarn = T.EarnGold
  T.EarnGold = function(self, n) calls[#calls + 1] = n; return realEarn(self, n) end
  local ok = T:PSSellBolt()
  ck(ok and #calls == 1 and near(calls[1], 400 * 1000), "a Bolt: (300 + 100) s of income: " .. tostring(calls[1]))
  st.seams = 1; T:PSMakeBolt()
  ck(T:PSSellBolt() and not T:PSSellBolt(), "2 a day")
  ck(st.bolts == 1, "the third stays on the rack")
  T.EarnGold = realEarn

  -- Monograms: the Hoop, every 5th S, 5 times the Stitches, not a reference round
  st.up.hoop, st.sCount, st.mono = 1, 0, 0
  st.saveFresh = true
  for _ = 1, 5 do play("linenvest") end
  ck(st.mono == 1, "a Monogram after 5 S grades: " .. st.mono)
  local refBefore = T:PGRef("ps")
  local mres = play("linenvest", nil, nil, { mono = true })
  ck(mres and mres.mono and st.mono == 0 and T:PGRef("ps") == refBefore, "a Monogram round")
  ck(not T:PSNewRound("linenvest", { mono = true }), "no Monogram ready")
  -- the Mage's own crest, paid at the best cloth tier: 5 times a round of it, never a Linen round's
  local bestTier = T:PSBestTier()
  ck(mres.key == "monogram_mage" and bestTier >= 5 and mres.payTier == bestTier, "the Mage crest at the best tier: " .. tostring(mres.key) .. " " .. tostring(mres.payTier))
  local rune = play(PS.TierPatterns(5)[1].key)
  ck(rune and (rune.grade.key == "S" or rune.grade.key == "A"), "a Runecloth round")
  st.mono = 1
  local mres2 = play("linenvest", nil, nil, { mono = true })
  ck(mres2.grade.key == "S" and mres2.stitches > 2 * rune.stitches, "a Monogram S pays more than twice a Runecloth round: " .. mres2.stitches .. " vs " .. rune.stitches)
  -- the Twin Needle: twice the Stitches at the Royal Workroom
  st.up.twin = 1
  st.season = 1e10
  local r = T:PSNewRound("linenvest", { mirror = true })
  ck(r and r.mirror, "a mirrored round")
  local tw = SEW(r)
  ck(tw.grade.key == "S" or tw.grade.key == "A", "the twin seam can be sewn: " .. tw.grade.key)
  st.up.twin = 0
  ck(not T:PSNewRound("linenvest", { mirror = true }).mirror, "no Twin Needle, no mirror")
  st.saveFresh = nil
''', "economy")


def _season(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  learn(300)
  local st = T:PSState()
  -- Season close: Thimbles from lifetime Stitches, at least 3
  st.life = 4e6
  ck(T:PSSeasonGain() == 2 and not T:PSCloseSeason(), "2 is not enough")
  st.life = 9e6; st.stitches = 5e6; st.season = 5e6
  st.up = { needle = 20, wax = 3, kitten = 30, lamp = 2, rack = 1, ledger = 1 }
  st.pg.best = { 1000, 1000, 1000, 1000, 1000 }
  T:PGStartRound("ps")
  local charges = T:PGCharges("ps")
  local spools = st.spools
  local gain = T:PSCloseSeason()
  ck(gain == 3 and st.thimbles == 3, "3 Thimbles")
  ck(st.stitches == 0 and st.season == 0 and next(st.up) == nil, "a fresh start, nothing kept below 10 Thimbles")
  ck(st.lastRef == 1000 and #st.pg.best == 0, "the last Season's reference round is kept for Bolts")
  ck(T:PGCharges("ps") == charges, "no charges refilled")
  ck(st.spools == spools + 1, "a spool for the first close of the week")
  ck(near(T:PSMult(), 1.3), "+10% a Thimble")
  ck(T:PSTier() == 2, "3 Thimbles open the Stall at once")
  ck(near(T:PSBoltCost(), math.max(1000, 40 * 0.25 * 1000)), "Bolts cost a quarter of last Season's reference")
  -- keeps at 10, 25, 50, 100
  st.thimbles = 99; st.life = 1e6 * 100 ^ 2
  st.up = { needle = 20, wax = 1, kitten = 30, lamp = 2, rack = 3, ledger = 1 }
  local sp = st.spools
  ck(T:PSCloseSeason() == 1 == false, "a Season needs 3 new Thimbles")
  st.life = 1e6 * 102 ^ 2
  ck(T:PSCloseSeason() == 3, "three more Thimbles")
  ck(st.up.wax == 5 and st.up.ledger == 1 and st.up.kitten == 10 and st.up.lamp == 2 and st.up.rack == 3 and st.up.needle == 10, "Thimble keeps")
  ck(st.spools == sp, "one spool a week from closes")
  ck(T:PSTier() == 3, "100 Thimbles: the Workroom from the start")
  ck(st.silver and T.db.titles["the Needleworker"] and T.db.titles["the Couturier"], "titles and the Silver Thimble")
  -- the Silver Thimble look on the hand tool (the spots page's Shears)
  ck(T:ToolName("cloth"):find("^Silver "), "Silver Shears: " .. T:ToolName("cloth"))
  local tx = { SetDesaturated = function(self, v) self.d = v end, SetVertexColor = function(self, r, g, b) self.c = { r, g, b } end }
  T:HallToolLook(tx, false)
  ck(tx.d == true and tx.c[1] < 1 and tx.c[3] == 1, "the Shears shine silver")
  T:HallToolLook(tx, true)
  ck(tx.d == true and tx.c[1] == 1, "a locked spot stays plain grey")
  T:HallToolLook(tx, false)
  ck(T:PSSetSilver(false) and not T:ToolName("cloth"):find("Silver") and tx.c[1] == 1, "the look turns off")
  T:PSSetSilver(true)
  T:SetClass("WARRIOR")
  ck(not T:ToolName("mining"):find("Silver") and not T:PSSetSilver(true), "only the cloth cat's tool")
  T:SetClass("MAGE")
  ck(st.wall.speed, "two closes in a day: the Speed Tailor")
  -- 250 Thimbles: Royal Tailor and Bobbin, TapCoins once per account
  local coins = T.db.coins
  st.thimbles = 249; st.life = 1e6 * 252 ^ 2
  T:PSCloseSeason()
  ck(T.db.titles["Royal Tailor"] and T:CompanionState().owned.bobbin, "Royal Tailor and Bobbin")
  ck(T.db.coins == coins + 250, "250 TapCoins once: " .. (T.db.coins - coins))
  ck(T.COMPANION_BY_KEY.bobbin.display == 143523, "Bobbin's look")
  -- the Workroom tier items: once per cat, TapCoins once per account
  local function settle()
    T:PSFinish({ seam = PS.NewSeam("linenvest"), pattern = PS.PATTERN_BY_KEY.linenvest, key = "linenvest", begun = true })
  end
  local cm = T.db.coins
  settle()
  ck(T.db.coins == cm + 200, "the mage's Stall and Workroom: 50 + 150 TapCoins: " .. (T.db.coins - cm))
  T:SetClass("PRIEST"); learn(300)
  local pst = T:PSState()
  local c0 = T.db.coins
  pst.season = 1e6
  settle()
  ck(pst.tierBest == 3 and T:Owned()["tap_ps_chalk"], "the Chalk Dust at the Workroom")
  ck(T.db.coins == c0, "the TapCoins were the mage's: " .. (T.db.coins - c0))
  T.db.ps.pg.once = {}
  T:SetClass("WARLOCK"); learn(300)
  local wst = T:PSState()
  local c1 = T.db.coins
  wst.season = 1e6
  settle()
  ck(T:Owned()["tap_ps_chalk"] and T.db.coins == c1 + 50 + 150, "TapCoins the first time on the account: " .. (T.db.coins - c1))
  ck(T.ITEMS.acc_ps_tape and T.ITEMS.head_ps_cap and T.VEC["cos:ps_tape:f"] and T.VEC["cos:ps_pincushion:f"], "the cosmetics and their drawings")
  local lines = T:HowToGet(T.ITEMS.head_ps_cap)
  ck(lines[1] and lines[1]:find("Royal Workroom"), "the Compendium says where: " .. tostring(lines[1]))
  for _, p in ipairs(PS.PATTERNS) do wst.stars[p.key] = 3 end
  T:PGCheckMilestones("ps")
  ck(T.db.titles["Seamstress of Stormwind"], "every pattern at 3 stars")

  -- merge (an old save with two cats of one class): the higher of everything, the base cat's Stitches
  local a = { ps = { thimbles = 10, life = 5e7, stitches = 99, stars = { linenvest = 3 }, up = { needle = 4 }, wall = { perfect = true }, pg = { best = { 50 } } } }
  local b = { ps = { thimbles = 4, life = 9e7, stitches = 7, stars = { linenvest = 1, silkhood = 2 }, up = { needle = 9 }, pg = { best = { 70 } } } }
  for _, m in ipairs(T.TRADE_MERGERS) do m(a, b) end
  local m = b.ps
  ck(m.thimbles == 10 and m.life == 9e7 and m.stitches == 7 and m.stars.linenvest == 3 and m.stars.silkhood == 2 and m.up.needle == 9 and m.wall.perfect, "merge")

  -- repair: a broken save loads
  T:ProfState().ps = { stitches = "lots", up = "x", stars = { linenvest = 9, nope = 2 }, best = 5, sel = "nope", thimbles = -3, tierBest = 99, pg = "junk" }
  local r = T:PSState()
  ck(r.stitches == 0 and type(r.up) == "table" and r.stars.linenvest == 3 and r.stars.nope == nil and type(r.best) == "table", "repair")
  ck(r.sel == "linenvest" and r.thimbles == 0 and r.tierBest == 5 and type(r.pg) == "table", "repair 2")
  ck(T:PSNewRound("linenvest"), "plays after a repair")
  T:ProfState().ps = nil
  ck(T:PSState().stitches == 0, "a missing table is made")

  -- the Trade Quest counter, the Nimble Needle, the boosts
  ck(T.QUEST_COUNTERS.seamsSewn(T.db) == (T.db.stats.seamsSewn or 0), "counter")
  ck(T:QuestCounterOpen("seamsSewn"), "offered with a cloth cat")
  local found = false
  for _, t in ipairs(T.QUEST_TEMPLATES.daily) do if t[3] == "seamsSewn" then found = true end end
  ck(found, "Seamstress's Errand")
  ck(T.RENOWN_PERK_BY_KEY.nimble and #T.RENOWN_PERK_BY_KEY.nimble.costs == 3 and T.RENOWN_PERK_BY_KEY.nimble.side, "the Nimble Needle perk, a side perk")
  local d = T:DepthState(); d.perks.nimble = 2
  ck(near(T:PSMult(), 1.2), "the perk: +10% a rank " .. T:PSMult())
  d.perks.nimble = nil
  T:SetClass("WARRIOR")
  local wd = T:DepthState(); wd.rp = 5000
  local okP, whyP = T:BuyRenownPerk("nimble")
  ck(not okP and whyP and (wd.perks.nimble or 0) == 0 and wd.rp == 5000, "a Warrior can't buy the Nimble Needle")
  T:SetClass("WARLOCK")
  local wd2 = T:DepthState(); wd2.rp = 5000
  ck(T:BuyRenownPerk("nimble") and wd2.perks.nimble == 1, "a Warlock can")
  wd2.perks.nimble = nil
  local keys = {}
  for _, b in ipairs(T.TEST_BOOSTS or {}) do if b.key:sub(1, 3) == "ps_" then keys[b.key] = b end end
  for _, k in ipairs({ "ps_charges", "ps_daily", "ps_cart", "ps_stitches", "ps_tier", "ps_gates", "ps_thimbles", "ps_stars", "ps_spools", "ps_mono", "ps_free", "ps_open" }) do
    ck(keys[k], "boost " .. k)
    if keys[k] and k ~= "ps_open" then local ok, err = pcall(keys[k].fn, T); ck(ok, "boost runs " .. k .. " " .. tostring(err)) end
  end
  ck(T.TEST_DAY_RESETS and T.TEST_DAY_RESETS.ps, "New day")
  if T.TEST_DAY_RESETS and T.TEST_DAY_RESETS.ps then
    T:PSState().windDay = 5; T.TEST_DAY_RESETS.ps(T); ck(T:PSState().windDay == nil, "New day clears the winder")
  end
''', "season")


def _ui(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  learn(300)
  local UI = T.UI.PS
  T:CreateWindow()
  local win = T.window
  win:Show()
  win:SelectTab(win.TAB_PROFESSIONS)
  win:Refresh()
  local page = win.parts.pages[win.TAB_PROFESSIONS]
  ck(not page.psBtn and not page.gamesBtn, "no header button")
  -- the card in the Tailoring view, in the seventh recipe row's place
  win.profSel, win.profView = nil, "craft"
  win:Refresh()
  local card = page.gameCards and page.gameCards.ps
  ck(card and card:IsShown() and page.gameCard == card and card.mode == "play" and win.craftRows == 6, "the card in Tailoring, 6 recipes a page")
  ck(card and card.status:GetText():find("of 4 Fresh rounds ready", 1, true) and card.glow:IsShown(), "Fresh rounds, glowing: " .. tostring(card and card.status:GetText()))
  win.profView = "main"
  win:Refresh()
  ck(not card:IsShown() and not win.craftRows, "not in the Cloth Spots")
  win.profView = "craft"
  win:Refresh()
  card.play.scripts.OnClick(card.play)
  local S = UI.S
  ck(UI.view and UI.view:IsShown() and win:Takeover() == UI.view, "opens as a takeover")
  ck(UI.view.help:IsShown(), "the help card the first time")
  UI.view.help:Hide()
  ck(S and S.round and not S.round.begun, "a round is ready")
  local function sewUI(pace, off)
    local g = S.round.seam.geo
    local sx = 0
    UI.CursorOverride = function() local x, y = PS.PointAt(g, math.min(sx, g.len)); return x, y + (off or 0) end
    ck(UI.Press(), "press on the needle")
    local speed = g.len / g.secs * 1.3 * (pace or 1)
    local n = 0
    while not S.round.done and n < 6000 do
      sx = sx + speed / 60
      UI.Step(1 / 60); UI.Render(1 / 60)
      n = n + 1
    end
    UI.CursorOverride = nil
  end
  -- the grade stamp plays first; the result card opens after it
  local function settle()
    ck(S.resultIn and S.stamp:IsShown(), "the stamp before the card")
    for _ = 1, 20 do UI.Render(0.1) end
  end
  UI.CursorOverride = function() return 400, 250 end
  ck(not UI.Press() and not S.round.begun, "a press away from the needle does nothing")
  sewUI()
  ck(S.round.done and S.res and S.res.grade.key == "S" and S.res.fresh, "a Fresh S: " .. tostring(S.res and S.res.grade.key))
  ck(not S.result:IsShown(), "no card under the stamp")
  settle()
  ck(S.result:IsShown() and S.result.lines[1]:GetText():find("Stitches"), "the result card")
  -- room for every reward line a round can give (a Fresh S with a record gives up to 12)
  ck(#S.result.lines >= 12, "result card lines: " .. #S.result.lines)
  local many = { grade = S.res.grade, seam = S.res.seam, lines = {} }
  for i = 1, 16 do many.lines[i] = { text = "line " .. i } end
  UI.ShowResult(many)
  ck(S.result.lines[#S.result.lines]:GetText():find("more"), "more lines than slots: the last one says so")
  UI.ShowResult(S.res)
  -- the Workroom wall in the Guild view header
  local gh = CreateFrame("Frame", nil, UIParent)
  gh.name = gh:CreateFontString()
  T.UI.PSGuildAttach(gh)
  ck(gh.psWall and #gh.psWall.slots == 4, "four wall keepsakes")
  T:PSState().wall.perfect = true
  T.UI.PSGuildRefresh(gh)
  ck(gh.psWall:IsShown() == (T:CraftProf() == "tailoring"), "shown for a tailor")
  -- the next round: no new textures once warm
  S.result.again.scripts.OnClick(S.result.again)
  local made = 0
  local function count(f)
    local real = f.CreateTexture
    f.CreateTexture = function(...) made = made + 1; return real(...) end
  end
  count(S.field); count(S.table)
  sewUI(); settle()
  -- (the particle pool fills lazily up to its fixed cap)
  ck(S.round.done and made == 0 and S.parts.made <= S.parts.max, "no new textures on a second seam: " .. made .. " " .. S.parts.made)
  S.result.done.scripts.OnClick(S.result.done)
  -- let go: the ring shows where to pick the needle up again
  local r = S.round
  local g = r.seam.geo
  UI.CursorOverride = function() return g.px[1], g.py[1] end
  UI.Press()
  ck(not S.start:IsShown(), "no ring while held")
  UI.Lift()
  ck(S.start:IsShown(), "the ring at the last stitch")
  UI.Press()
  UI.CursorOverride = nil
  -- a half-sewn seam is finished when the view closes
  UI.view:Close()
  ck(r.done and not UI.view:IsShown(), "closing finishes the seam")
  -- another cat picked on another tab: the round is rebuilt when the view shows again
  UI.Open("sew")
  local r0 = S.round
  ck(r0 and r0.cls == "MAGE", "a Mage round")
  win:SelectTab(win.TAB_CHARACTER or 1)
  T:SetClass("PRIEST")
  win:SelectTab(win.TAB_PROFESSIONS)
  ck(UI.view:IsShown() and S.round ~= r0 and S.round and S.round.cls == "PRIEST", "a Priest round once the view shows again")
  UI.view:Close()
  T:SetClass("MAGE")
  -- the kittens' basket, collected on opening, is told
  do
    local realCollect = T.PSCollect
    T.PSCollect = function() return 1234, { spool = 1 } end
    local nChat, chat0 = #_chat, T.db.ui.chat
    T.db.ui.chat = true
    UI.Open("sew")
    T.PSCollect = realCollect
    T.db.ui.chat = chat0
    local said = false
    for i = nChat + 1, #_chat do if tostring(_chat[i]):find("kittens sewed 1,?234 Stitches and wound a Spool of Gold Thread while you were away") then said = true end end
    ck(said and UI.view.welcome:IsShown() and UI.view.welcome.text:GetText() == "Welcome back", "the kittens' Stitches are told on opening")
    UI.view:Close()
  end
  -- compact: a card says the game plays best in the full window
  if win.SetCompact then
    win:SetCompact(true)
    UI.Open("sew")
    ck(S.small:IsShown(), "the small window card")
    S.small.here.scripts.OnClick(S.small.here)
    UI.Refresh()
    ck(not S.small:IsOpen(), "once per visit")
    UI.view:Close()
    win:SetCompact(false)
  end
  -- the tabs
  UI.Open("room")
  for _, tab in ipairs({ "room", "book", "season", "sew" }) do
    local ok, err = pcall(UI.SelectTab, tab)
    ck(ok, "tab " .. tab .. ": " .. tostring(err))
    ck(UI.view.pages[tab]:IsShown(), "shown " .. tab)
  end
  -- buy from the Workroom
  UI.SelectTab("room")
  local st = T:PSState()
  st.stitches = 1000
  local card = S.room.cards[1]
  ck(card.u.key == "needle", "the first card")
  local lv = st.up.needle or 0
  card.buy.scripts.OnClick(card.buy)
  ck((st.up.needle or 0) == lv + 1, "bought from the card")
  -- close a Season from its tab
  UI.SelectTab("season")
  st.life = 9e6
  S.season.close.scripts.OnClick(S.season.close)
  ck(S.season.confirm:IsShown(), "a confirmation")
  S.season.yes.scripts.OnClick(S.season.yes)
  ck(st.thimbles == 3, "closed from the tab: " .. st.thimbles)
  UI.SelectTab("book")
  ck(S.book.rows[1].cards[1].drawn, "the book draws its previews")
  UI.SelectTab("sew")
  UI.view:Close()
  -- a warrior: the locked card and the free round
  T:SetClass("WARRIOR")
  win:Refresh()
  win.profSel, win.profView = nil, "craft"
  win:Refresh()
  local pcard = page.gameCards.ps
  ck(pcard:IsShown() and pcard.mode == "practice" and win.craftRows == 6, "the free round in Blacksmithing")
  ck(pcard.desc:GetText() == "Pattern Stitch is the Tailoring game of Mage, Priest and Warlock cats. You can try one practice round now.", "its line")
  UI.Open("sew")
  ck(S.locked:IsShown(), "the locked card")
  S.locked.try.scripts.OnClick(S.locked.try)
  ck(S.round and S.round.free, "the free round")
  sewUI(); settle()
  ck(S.round.done and S.res.stitches == 0 and S.res.free, "nothing paid")
  ck(S.banner.text:GetText() == "Free round", "the free round's banner: " .. tostring(S.banner.text:GetText()))
  ck(not S.result.again:IsShown() and S.result.done:IsShown(), "after the free round: Close only")
  S.result.done.scripts.OnClick(S.result.done)
  ck(S.locked:IsShown() and not S.locked.try:IsShown(), "the locked card comes back")
  UI.view:Close()
  win:Refresh()
  ck(not pcard:IsShown() and not win.craftRows, "no offer once the free round is used: 7 recipes a page again")
  UI.Open("sew")
  ck(S.locked:IsShown() and not S.locked.try:IsShown(), "the locked card, no free round")
  UI.view:Close()
''', "ui")


def _text():
    bad = []
    for fn in ("PatternStitchData.lua", "PatternStitch.lua", "UI_PatternStitch.lua"):
        src = open(os.path.join(ROOT, fn), encoding="utf-8").read()
        for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', src):
            s = m.group(1)
            if "—" in s or ("!" in s and " " in s and not s.startswith("^")):
                bad.append("%s: %s" % (fn, s))
        if "—" in src:
            bad.append(fn + ": an em dash")
    notes = open(os.path.join(ROOT, "notes", "1.7.17", "patternstitch.md"), encoding="utf-8").read()
    if "!" in notes or "—" in notes:
        bad.append("notes")
    lines = [l for l in notes.splitlines() if l.strip()]
    if not (lines[0].startswith("**") and 2 <= len(lines) - 1 <= 6 and all(l.startswith("- ") for l in lines[1:])):
        bad.append("notes: a bold heading and 2 to 6 bullets")
    if bad:
        raise AssertionError("pattern stitch text: " + "; ".join(bad))

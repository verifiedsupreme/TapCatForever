# 1.9.1 (the mine redesign merged into the 1.9.1 integration branch): the mine's town bonus (Hamlet +1% up to Deep City
# +5%, MineStops.lua, paid in TCF:EarnGold) on every profession path the other 1.9.1 branches added or changed, and the
# income ceilings with fishing, the diggers and the town together.
#   - the same action from the same state and the same random numbers, at a plain camp and at Deep City, pays 1.05 times
#     as much: the spots' work, a by-hand gathering click, a material sale, a fish sold from the Bag, fishing by hand, your
#     cat's auto fishing, Pip, Mr. Pinchy's wish; a sale at Gilly's pays the same (the mine never feeds itself)
#   - Fishing's numbers count the town, as EarnGold pays it: TCF:FishGoldMult (the dock's "about" prices and the Bag price),
#     so a hand catch pays exactly what the dock says
#   - the ceilings, in the cat's real income (the spots' Trade Gold a second as EarnGold pays it, the town in it): by-hand
#     gathering stays the same share of income at any stage; the mine's worst minute (8.14 x, test_mine_price) and the
#     diggers' best minute (test_mine_diggers) sell without the town, so they only shrink against an income that has it;
#     with every digger and upgrade, Pip at his top level and auto fishing on, at Deep City, the mine's worst minute and
#     the diggers' best stay under by-hand gathering's 8.4 x (as test_mine_diggers holds without the town)
# Run on its own:  python3 tools/tests/test_town_bonus_191.py [seed]

LUA = r'''
  local T = TapCatForever
  local MN = T.MINE
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local out = {}
  T.db.ui.testMode = true
  T:SetClass("MAGE")
  local ps = T:ProfState()
  ps.lifetime, ps.runEarned = 1e17, 1e17          -- every profession learned, Fishing too
  ps.ops.mining[1].n, ps.ops.mining[4].n = 100, 20   -- some income
  T.db.mine = MN.SaveDefaults(SEEDVAL); T:MineForget()
  local sv = T:MineState()
  local function stage(i) sv.town = i end
  local function near(a, b, tol) return math.abs(a - b) <= math.max(1e-6, math.abs(b) * (tol or 1e-9)) end
  -- the odds of rare and junk catches off where a pay is checked exactly
  local o = T.FISH_ODDS
  local keep = { o.pinchy, o.treasure, o.find, o.buddyPinchy, o.buddyTreasure, T.FISH_JUNK.hand, T.FISH_JUNK.auto, T.FISH_BIG_CHANCE }
  local function quiet(on)
    if on then o.pinchy, o.treasure, o.find, o.buddyPinchy, o.buddyTreasure, T.FISH_JUNK.hand, T.FISH_JUNK.auto, T.FISH_BIG_CHANCE = 0, 0, 0, 0, 0, 0, 0, 0
    else o.pinchy, o.treasure, o.find, o.buddyPinchy, o.buddyTreasure, T.FISH_JUNK.hand, T.FISH_JUNK.auto, T.FISH_BIG_CHANCE = unpack(keep) end
  end
  -- the same action twice from the same state: at a plain camp and at Deep City
  local f = T:FishState()
  local function copy(t) local c = {}; for k, v in pairs(t) do c[k] = type(v) == "table" and copy(v) or v end; return c end
  local function both(name, fn, want)
    local saved = { mats = copy(ps.mats), bank = ps.matBank and copy(ps.matBank), fish = copy(f), streak = T.fishStreak,
                    skill = copy(ps.skill), coins = T.db.coins }
    local function restore()
      ps.mats = copy(saved.mats); ps.matBank = saved.bank and copy(saved.bank); T.fishStreak = saved.streak
      for k, v in pairs(saved.fish) do f[k] = type(v) == "table" and copy(v) or v end
      ps.skill = copy(saved.skill); T.db.coins = saved.coins
      T.toolNext = {}; T.fishRun = nil
    end
    local got = {}
    for i, st in ipairs({ 0, 5 }) do
      restore(); stage(st)
      math.randomseed(SEEDVAL)
      local g0 = ps.gold
      fn()
      got[i] = ps.gold - g0
    end
    restore(); stage(0)
    local r = got[1] > 0 and got[2] / got[1] or 0
    ck(got[1] > 0 and near(r, want or 1.05, 1e-6), string.format("%s: Deep City pays %.6f times a plain camp's (%.4g, %.4g)", name, r, got[1], got[2]))
    out[#out + 1] = string.format("%s %.4f", name, r)
  end
  T.tradeQuiet = true
  local m0 = T:MineTownMult()
  stage(5)
  ck(near(m0, 1) and near(T:MineTownMult(), 1.05), "a plain camp +0%, Deep City +5%")
  stage(0)
  -- 1. every profession path
  both("the spots' work", function() T:ProfAdvance(600, true) end)
  both("a by-hand gathering click", function() T:GatherClick(nil, 1) end)
  both("a material sale", function() ps.mats.copper = 500; T:SellMat("copper", 100) end)
  quiet(true)
  both("fishing by hand", function()
    T:FishCast(); T.fishRun.big = false; T.fishRun.state = "bite"; T.fishRun.biteT = 0.3; T:FishReel()
  end)
  f.auto = true
  both("auto fishing", function() f.ap = 0; T.FishAdvance(T, 600, true) end)
  f.buddy = #T.BUDDY_LEVELS
  both("auto fishing and Pip at his top level", function() f.ap, f.bp = 0, 0; T.FishAdvance(T, 3600, true) end)
  quiet(false)
  local pinchy = o.pinchy
  o.pinchy, o.buddyPinchy = 1, 1
  both("Mr. Pinchy's wishes", function() f.ap, f.bp = 0, 0; T.FishAdvance(T, 600, true) end)
  o.pinchy, o.buddyPinchy = keep[1], keep[4]
  both("a fish sold from the Bag", function()
    quiet(true); f.ap = 0; T.FishAdvance(T, 1200, true); quiet(false)
    for k, n in pairs(ps.mats) do if T.FISH_PAY[k] and n >= 1 then T:SellMat(k, math.floor(n)) end end
  end)
  -- the mine's own sales leave it out
  both("a sale at Gilly's", function() ps.mats.mn_rough = 400; T:MineSellGood("mn_rough", 0) end, 1)
  T.tradeQuiet = nil

  -- 2. Fishing's numbers count the town, as EarnGold pays it
  stage(5)
  local m = (1 + 0.02 * (ps.renown or 0)) * (T.MonumentMult and T:MonumentMult() or 1) * (T.HallGoldMult and T:HallGoldMult() or 1) * 1.05
  ck(near(T:FishGoldMult(), m), "FishGoldMult has the town in it: " .. T:FishGoldMult() .. " for " .. m)
  quiet(true)
  T.fishStreak = 0; T.fishRun = nil
  T:FishCast(); T.fishRun.big = false; T.fishRun.state = "bite"; T.fishRun.biteT = 0.8
  local g0 = ps.gold
  T:FishReel()
  local key = T.fishRun.key
  ck(near(ps.gold - g0, T.FISH_PAY[key] * T:FishIncome() * T:FishGoldMult()), "a hand catch pays what the dock says: " .. (ps.gold - g0))
  quiet(false)

  -- 3. the ceilings in the cat's real income (the town in it)
  local real = T:ExchangeIncome()
  ck(near(real, T:GatherIncome() * T:FishGoldMult()), "the real income: the spots' with Renown, the Monument and the town: " .. real)
  -- by-hand gathering: the same share of income at a plain camp and at Deep City
  local function handShare(st)
    stage(st)
    T.toolNext = {}
    math.randomseed(SEEDVAL)
    local g0 = ps.gold
    T.tradeQuiet = true
    T:GatherClick(nil, 1)
    T.tradeQuiet = nil
    return (ps.gold - g0) / T:ExchangeIncome()
  end
  ck(near(handShare(0), handShare(5), 1e-9), "by-hand gathering is the same share of income at any stage")
  -- every digger and upgrade, Pip at his top level, auto fishing on, at Deep City
  stage(5)
  T:TestBoost("minecampall"); stage(5)
  T:TestBoost("minediggersall")
  local D = MN.DIG
  local d = sv.dig
  d.n, d.speed = D.MAX, #D.SPEED - 1
  -- the diggers' best minute, sold at Gilly's (no town), in real income
  local worst = 0
  for _, pick in ipairs({ 1, 2, 4, 6, 7, 8, 9, 12, 16, 20, 30 }) do
    sv.up.pick, sv.up.whet = pick, 5
    for L = 1, MN.Pick(pick).home + 1 do
      local yy = MN.DigYield(L)
      local secs = 0
      for _, g in ipairs(yy.list) do secs = secs + g[2] * MN.SellSecs(g[1], pick) end
      local x = 60 * MN.DigRate(sv, L) * secs * 1.25 / 60 * T:MineIncomeNow() / T:ExchangeIncome()
      if x > worst then worst = x end
    end
  end
  sv.up.pick, sv.up.whet = 1, 0
  -- the mine's worst minute (8.14 x of the sale income, test_mine_price) in real income
  local mineWorst = 8.14 * T:MineIncomeNow() / T:ExchangeIncome()
  ck(mineWorst < 8.14 and worst < 0.25, string.format("the mine's sales shrink against an income with the town: %.3f, %.3f", mineWorst, worst))
  ck(mineWorst + worst < 8.4, string.format("the mine's worst minute and the diggers' best under by-hand gathering: %.3f", mineWorst + worst))
  -- auto fishing and Pip over ten hours away: their share of income (it is income of its own, paid whatever the cat does)
  f.auto, f.buddy, f.ap, f.bp = true, #T.BUDDY_LEVELS, 0, 0
  local gf = ps.gold
  T.tradeQuiet = true
  T.FishAdvance(T, 36000, true)
  T.tradeQuiet = nil
  local fishX = (ps.gold - gf) / (36000 * T:ExchangeIncome())
  ck(fishX > 0 and fishX < 0.2, string.format("auto fishing and Pip: %.3f x income", fishX))
  out[#out + 1] = string.format("ceiling: mine %.3f + diggers %.3f = %.3f; auto fishing and Pip %.3f", mineWorst, worst, mineWorst + worst, fishX)
  stage(0)
  return table.concat(fails, "; ") .. "\n" .. table.concat(out, "; ")
'''


def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(LUA.replace("SEEDVAL", str(seed % 100000 + 1)))
    fails, _, info = r.partition("\n")
    assert fails == "", "town bonus 1.9.1: " + fails
    print("town bonus 1.9.1 section (+5%% at Deep City on the spots, a hand click, a material sale, a fish sold, fishing by hand, auto "
          "fishing, Pip and Mr. Pinchy, none on a sale at Gilly's; Fishing's numbers count it; the ceilings in real income: %s): all checks passed" % info)


if __name__ == "__main__":
    import os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    import test_harness as H
    check(int(sys.argv[1]) if len(sys.argv) > 1 else 1, H.load_addon)

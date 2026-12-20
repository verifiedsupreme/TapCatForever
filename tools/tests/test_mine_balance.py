# 1.9.0 the Fargodeep Claim, M5: balance and polish.
#   - every mine good has at least two uses outside the mine, not counting selling it, placing it in the
#     mine or the mine's own tools (picks and upgrades): the camp's refining (through what it is made
#     into), builds and decor, the
#     profession recipes, dyes and dishes, the delivery quests, the Commission part and the work orders
#   - every mine good sells for something, and deeper goods are never worth less than the stone around them
#   - the pace (tools/mine_sim.py, the bot that digs like a player): the Clay Furnace in the first quarter
#     hour or so and the Miner's Pick within the first session; the dug goods sell for about 0.03 of
#     the cat's income per active minute at the start (it was a third before the selling cap scaled the prices
#     down; a short run; the whole run is the sim's own)
#   - (the costs tools/mine_sim.py was tuned with are pinned in test_mine_camp.py: a change there needs a new sim run)
#   - (V7, the balance pass) the bot plays on past the Shadowforge Pick: a Forge Star and a Cart Stop in a short run, and the
#     costs the pass tuned (the Deep Anvil, the Magmaforged Pick, the Core Splitter, the Deep picks, the curio share)
import os, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")

USES = r'''
local T = TapCatForever
local MN = T.MINE
local fails = {}
local function ck(c, m) if not c then fails[#fails + 1] = m end end
T.db.ui.testMode = true
T:SetClass("MAGE")
T.db.mine = MN.SaveDefaults(5); T:MineForget()
local sv = T:MineState()
for _, b in ipairs(MN.CAMP) do sv.camp[b.key] = #b.levels end
sv.stats.blocks = 10
local U = {}
local function add(g, label) if MN.MAT[g] then U[g] = U[g] or {}; U[g][label] = true end end
-- the camp: refining (followed through what it makes), builds and decor. The picks and the upgrade lines are
-- the mine's own tools (design 5), so they are not a use outside the mine.
for _, r in ipairs(MN.REFINE) do for g in pairs(r.ins) do add(g, "refine:" .. r.out) end end
-- (v2, step 5) the Deeps' bars and Cut Stone
for k = 1, 5 do for _, r in ipairs({ MN.DeepRefines(k) }) do for g in pairs(r.ins) do add(g, "refine:" .. r.out) end end end
for pkey, def in pairs(MN.PROJECTS) do
  if def.kind == "build" or def.kind == "decor" then
    for g in pairs(def.cost or {}) do add(g, "camp " .. pkey) end
  end
end
-- the professions: every Crafting list, the Dye Vats, the cook pot
-- (M5 review) Dyes.lua lists each dye in Herbalism's Crafting list too: a dye counts once, from T.DYES
for prof, list in pairs(T.RECIPES) do
  for i, r in ipairs(list) do
    if not r.dye then
      for g in pairs(type(r.mats) == "table" and r.mats or {}) do add(g, "recipe " .. prof .. " " .. tostring(r.mineUse or r.item or r.supply or i)) end
    end
  end
end
for _, d in ipairs(T.DYES) do for g in pairs(d.mats or {}) do add(g, "dye " .. d.key) end end
for _, r in ipairs(T.COOK_RECIPES) do for _, g in ipairs(r[4]) do add(g, "dish " .. r[1]) end end
for g in pairs(T.COOK_STANDS_IN or {}) do add(g, "cooking spices") end
-- quests, the Commission part and work orders, for an account that reached each layer in turn ((v2, step 5) and each of
-- the first five Deeps, with the pick made for it: a Deep's goods count while it is the deepest)
for L = 1, #MN.LAYERS + 5 do
  sv.reached = {}
  for k = 1, L do sv.reached[k] = true end
  sv.stats.deepest = MN.Layer(L).top + 1
  sv.up.pick = (MN.PickFor(L))   -- (final review) the asks stop at the layer under the pick's home, named layers too
  for c, q in pairs(T.QUEST_DELIVERY) do
    for i = 1, 80 do
      local quest = { counter = c, tier = 1 + i % 3, goal = 20 }
      q.setup(T, quest)
      for _, line in ipairs(quest.deliver or {}) do add(line[1], "quest " .. c) end
    end
  end
  for tier = 1, 3 do
    local b = T:CommissionBuildFor(tier)
    for _, line in ipairs(b and b.mats or {}) do add(line[1], "Commission") end
  end
  for _, craft in ipairs({ "blacksmithing", "leatherworking", "tailoring" }) do
    for _ = 1, 400 do local o = T:MineWorkOrder(craft, "MAGE", 1); if o then add(o.key, "work order " .. craft) end end
  end
end
-- a good's uses are its own and those of what the camp makes from it
local memo = {}
local function ends(g, depth)
  if memo[g] then return memo[g] end
  local out = {}
  for label in pairs(U[g] or {}) do
    local p = label:match("^refine:(.+)$")
    if p then
      if depth < 6 then for l in pairs(ends(p, depth + 1)) do out[l] = true end end
    else out[label] = true end
  end
  memo[g] = out
  return out
end
local n2 = 0
local GOODS = {}
for _, m in ipairs(MN.MATS) do GOODS[#GOODS + 1] = m end
for k = 1, 5 do for _, kind in ipairs(MN.DEEP_KINDS) do GOODS[#GOODS + 1] = MN.MAT[MN.DeepMatKey(k, kind)] end end
for _, m in ipairs(GOODS) do
  local n, list = 0, {}
  for l in pairs(ends(m.key, 0)) do n = n + 1; list[#list + 1] = l end
  table.sort(list)
  ck(n >= 2, m.key .. " has " .. n .. " uses outside the mine: " .. table.concat(list, ", "))
  if n >= 2 then n2 = n2 + 1 end
  -- every good sells, and says what it is for
  ck(MN.SellSecs(m.key) > 0, m.key .. " sells for something")
  ck(MN.UseLine(m.key), m.key .. " has a Used for line")
end
ck(n2 == #GOODS, "every good: " .. n2 .. " / " .. #GOODS)
-- a layer's ore is worth more than its stone
for _, L in ipairs(MN.LAYERS) do
  for _, o in ipairs(L.ores) do
    local d = MN.BLOCKS[MN.B[o[1]]]
    ck(MN.SellSecs(d.drop[1]) > MN.SellSecs(L.stone), d.drop[1] .. " sells for more than " .. L.stone)
  end
end
-- (v2, step 5) nothing runs out: the year check becomes a distance check (proposal 2.4). The mine goes on to the sides
-- without end and every Deep has a Coal seam, so the question is no longer "does the world hold enough" but "how far
-- does a player walk for it". Everything the camp, the picks (to Deep 5) and the upgrades ask for once, plus three
-- years of every weekly ask at the top tier (the claim foreman's crate every week, the three Commission parts, each
-- mine daily about 1.5 times a week at its top goal, three mine work orders), is dug out of whole columns of the mine
-- next to the mouth, both ways: the nearest untouched Clay, Coal and Thorium (and every other good the asks take) are
-- then still within MINE_DIST_MAX columns of the mouth (2,000: about five minutes of walking at 0.15 s a cell), on
-- every world seed tried. A column's yield is measured far out (generator 2), from the grass to Deep 5's bottom.
local need = {}
local FIRST = {}
for _, r in ipairs(MN.REFINE) do if not FIRST[r.out] then FIRST[r.out] = r end end
local function firstOf(k) return FIRST[k] or MN.RefineFor(k) end
local function want(t, k, n, depth)
  local r = firstOf(k)
  if r and k ~= "mn_cutstone" and depth < 6 then
    for i, x in pairs(r.ins) do want(t, i, n * x / r.n, depth + 1) end
  else t[k] = (t[k] or 0) + n end
end
for pkey, def in pairs(MN.PROJECTS) do
  if def.kind == "upgrade" and def.up.key == "whet" then
    for _, t in pairs(MN.WHET_COSTS) do for k, n in pairs(t[def.rank]) do want(need, k, n, 0) end end
  else
    for k, n in pairs(def.cost or {}) do if MN.MAT[k] then want(need, k, n, 0) end end
  end
end
for i = MN.NAMED_PICKS + 1, MN.NAMED_PICKS + 5 do
  local p = MN.Pick(i)
  for k, n in pairs(p.cost) do want(need, k, n, 0) end
  for rank = 1, MN.N.WHET_MAX do for k, n in pairs(MN.WhetCost(p, rank)) do want(need, k, n, 0) end end
end
-- a week of asks at a tier (the deepest layer reached, the pick made for it)
local function weekAt(L)
  local week = {}
  local function lines(d, f) for _, line in ipairs(d or {}) do want(week, line[1], line[2] * f, 0) end end
  sv.reached = {}
  for k = 1, L do sv.reached[k] = true end
  sv.stats.deepest = MN.Layer(L).top + 1
  sv.up.pick = (MN.PickFor(L))
  for k = 1, 3 do lines(T:MineCrate(nil, k), 1) end   -- (1.9.1) the weekly's three tiers, a crate each
  for tier = 1, 3 do local b = T:CommissionBuildFor(tier); ck(b, "the Commission part of tier " .. tier .. " at layer " .. L); lines(b and b.mats, 1) end
  for _, tpl in ipairs(T.MINE_QUEST_DAILY) do
    local N = 300
    for _ = 1, N do
      local quest = { counter = tpl[3], tier = #tpl[4], goal = tpl[4][#tpl[4]] }
      T.QUEST_DELIVERY[tpl[3]].setup(T, quest)
      lines(quest.deliver, 1.5 / N)
    end
  end
  for _, craft in ipairs({ "blacksmithing", "leatherworking", "tailoring" }) do
    local N = 300
    for _ = 1, N do local o = T:MineWorkOrder(craft, "MAGE", 1); if o then want(week, o.key, o.n / N, 0) end end
  end
  return week
end
MINE_DIST_MAX = 2000
local BOTTOM = MN.Deep(5).bottom
local dists, worst = {}, 0
for _, wseed in ipairs({ 5, 7, 51 }) do
  -- one column's yield, far out: 64 columns from the grass to Deep 5's bottom, averaged
  local per, w = {}, MN.NewWorld(wseed)
  local C0, NC = 40000, 128
  for cx = C0 / 16, C0 / 16 + NC / 16 - 1 do
    for cy = 0, math.floor(BOTTOM / 16) do
      local ch = w:Chunk(cx, cy)
      for i = 0, 255 do
        local r = cy * 16 + math.floor(i / 16)
        local d = r <= BOTTOM and MN.BLOCKS[ch.cells[i]]
        if d and d.drop then
          local L = w:LayerAt(r, cx * 16 + i % 16)
          local k = MN.DropKey(d, L)
          local n = (d.kind == "ore" or d.kind == "seam") and 1.35 or (d.drop[2] or 1)
          per[k] = (per[k] or 0) + n / NC
          if d.kind == "ore" then local st = MN.Layer(L).stone; per[st] = (per[st] or 0) + MN.ORE_STONE / NC end
          if d.drop2 then per[d.drop2[1]] = (per[d.drop2[1]] or 0) + d.drop2[2] / NC end
          if d.extra then per[d.extra[1]] = (per[d.extra[1]] or 0) + d.extra[2] / NC end
        end
      end
    end
  end
  for _, L in ipairs({ 7, 9, 12 }) do
    local week = weekAt(L)
    for k, n in pairs(week) do
      if n > 0 and MN.MAT[k] and MN.MAT[k].secs then
        local total = 156 * n + (need[k] or 0)
        local cols = per[k] and per[k] > 0 and total / per[k] or 1e9
        local d = cols / 2
        if not dists[k] or d > dists[k] then dists[k] = d end
        if d > worst then worst = d end
        ck(d <= MINE_DIST_MAX, string.format("%s: three years of asks at layer %d (%.1f a week) need %.0f columns each way (world seed %d)", k, L, n, d, wseed))
      end
    end
  end
end
for _, k in ipairs({ "mn_clay", "mn_coal", "mn_thorium" }) do ck(dists[k] and dists[k] > 0, k .. " is asked for and measured") end
MINE_DIST = string.format("clay %.0f, coal %.0f, thorium %.0f, worst %.0f columns", dists.mn_clay or -1, dists.mn_coal or -1, dists.mn_thorium or -1, worst)
sv.up.pick = 1
-- the uses this milestone added are real asks
ck(MN.DECOR_BY_KEY.fish_pond.cost.mn_worm and MN.DECOR_BY_KEY.flagstone_path.cost.mn_flint, "the fish pond takes Earthworms, the flagstone path Flint")
ck(MN.PICKS[6].cost.mn_darkiron and MN.CAMP_BY_KEY.smelter.levels[3].cost.mn_brimstone, "the Shadowforge Pick takes Dark Iron Ore, the Dwarven Forge Brimstone")
-- the tuned amounts' lines, from the UI's own line builders and measured below: (1.9.1, M5) the goal card's steps (the
-- side panel's 120 px line and 62 px count, a small font, and its 182 px where line in 8 pt) and the camp card's bars
-- (136 px, a 9 pt font), done (the longest: " in" when it fits) and one short; and the compact view's goal line (440 px, a
-- small font), each step all but one in
local UM = T.UI.MINE
local lines, huds = {}, {}
local VERB = { smelter = "Smelt", kiln = "Fire", mason = "Make" }
for pkey, def in pairs(MN.PROJECTS) do
  local cost = def.cost
  if def.kind == "upgrade" and def.up.key == "whet" then cost = MN.WHET_COSTS.shadow[def.rank] end
  for _, mm in ipairs(MN.MATS) do
    local need = cost and cost[mm.key]
    if need then
      local r = MN.RefineFor(mm.key)
      local text = (r and (VERB[r.station] or "Make") or "Dig") .. " " .. MN.GoalName(mm.key, need)
      local st = { text = text, have = need - 1, need = need }
      local where = UM.FitWhere(MN.GoodWhereShort(mm.key), UM.GOAL_WHERE_W, 8 / 12)
      lines[#lines + 1] = text .. "\t" .. UM.GoalCountText(st) .. "\t" .. where .. "\t" .. UM.CampBarLine(mm.key, need, need, true)
      lines[#lines + 1] = text .. "\t" .. UM.GoalCountText({ have = 0, need = need }) .. "\t" .. where .. "\t" .. UM.CampBarLine(mm.key, need - 1, need, false)
      huds[#huds + 1] = UM.HudGoalLine(def.name, st)
    end
  end
end
MINE_HUD_LINES = table.concat(huds, "\n")
-- every good's first-time card line (282 px, two lines)
local cards = {}
for _, mm in ipairs(MN.MATS) do cards[#cards + 1] = UM.CardLine(mm.key) end
MINE_CARD_LINES = table.concat(cards, "\n")
MINE_BAR_LINES = table.concat(lines, "\n")
return table.concat(fails, "\n")
'''


def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(USES)
    assert not r, "mine balance (uses):\n" + r
    lua_dist = [lua.globals().MINE_DIST]
    # the bar lines fit (est_width is for GameFontNormal; the small font is about 10/12 of it, 9 pt about 9/12)
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from test_harness import est_width
    for ln in lua.globals().MINE_BAR_LINES.split("\n"):
        text, count, where, camp = ln.split("\t")
        assert est_width(text) * 10 / 12 <= 120, "a goal step's line fits: %r is about %.0f" % (text, est_width(text) * 10 / 12)
        assert est_width(count) * 10 / 12 <= 62, "a goal step's count fits: %r is about %.0f" % (count, est_width(count) * 10 / 12)
        assert est_width(where) * 8 / 12 <= 182, "a goal step's where line fits: %r is about %.0f" % (where, est_width(where) * 8 / 12)
        assert est_width(camp) * 9 / 12 <= 136, "the camp bar line fits: %r is about %.0f" % (camp, est_width(camp) * 9 / 12)
    for ln in lua.globals().MINE_CARD_LINES.split("\n"):
        # two lines of 282 px, with room for where the wrap falls
        assert est_width(ln) * 10 / 12 <= 2 * 282 - 40, "the first-time card's line fits two lines: %r is about %.0f" % (ln, est_width(ln) * 10 / 12)
    for ln in lua.globals().MINE_HUD_LINES.split("\n"):
        assert est_width(ln) * 10 / 12 <= 440, "the compact goal line fits: %r is about %.0f" % (ln, est_width(ln) * 10 / 12)

    # the first session, played by the bot (tools/mine_sim.py) on the real rules
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import mine_sim
    lua = mine_sim.new_bot(seed, "MAGE", hours=1.0, lua=load_addon())
    S = lua.globals().SIM_RUN()
    log = {S.log[i].what: S.log[i].t for i in range(1, len(S.log) + 1)}
    furnace, miner = log.get("built Clay Furnace"), log.get("built Miner's Pick")
    assert furnace and 6 * 60 <= furnace <= 25 * 60, "the Clay Furnace in about a quarter hour: %s" % furnace
    assert miner and miner <= 55 * 60, "the Miner's Pick in the first session: %s" % miner
    first = S.log[2]
    for i in range(1, len(S.log) + 1):
        if S.log[i].what == "built Miner's Pick":
            first = S.log[i]
    ratio = first.secs / first.t
    # (the careful bot's first session measured 0.26 to 0.31 on most seeds at the 1.9.0 prices, 0.233 to 0.311 over
    # the harness seeds 1 to 315 and 31337: the bot's luck in its first hour, not the prices, moves it. The
    # developer's final call on selling, "deeper pays more, capped", scaled the whole price ladder so the cap
    # holds deep down and every pick's home pays at least as much as the multi-swing layers above it: the Topsoil
    # sells at 0.061 of those prices and the Copper Seams at 0.163, so the first session pays about 0.04 to 0.05
    # of the income now, still far under clicking by hand, 5.7 times, on day 1. (v2, step 5) The cap now holds in a
    # layer the pick breaks in one swing too, which took the whole ladder down to 0.78 of that at the top: the
    # Topsoil sells at 0.0474 and the Copper Seams at 0.122, about 0.03 to 0.04 of the income. (V7 review) The cap
    # counts ore smelted into bars now, which took the whole ladder to 0.85 of that: the Topsoil at 0.0403 and the
    # Copper Seams at 0.104, about 0.03 of the income)
    assert 0.02 <= ratio <= 0.06, "the dug goods sell for about 0.03 of the cat's income per active minute in the first session: %.3f" % ratio

    # (V7, the balance pass) the bot plays on past the Shadowforge Pick (the whole run is the sim's own, 20 to 40 minutes of
    # wall time; this is a short one): with the Shadowforge Pick and the Deep Anvil it reforges the Old Kobold Pick's
    # first Forge Star in an old layer (about 10 minutes of digging), places a Cart Stop where its tunnels start and rides
    # to it, and the Deep Anvil and the endless picks cost what the balance pass tuned them to
    lua = mine_sim.new_bot(seed, "MAGE", hours=0.6, lua=load_addon())
    lua.execute(r"""
      local T = TapCatForever
      local MN = T.MINE
      local sv = T:MineState()
      for _, b in ipairs(MN.CAMP) do sv.camp[b.key] = #b.levels end
      sv.up.pick = 6
      for L = 1, 8 do sv.reached[L] = true end
      local mats = T:ProfState().mats
      mats.mn_cutstone, mats.mn_bar_thorium = 120, 60
    """)
    S = lua.globals().SIM_RUN()
    whats = [S.log[i].what for i in range(1, len(S.log) + 1)]
    assert "built Forge Star 1 of the Old Kobold Pick" in whats, "the bot reforges a Forge Star with the Shadowforge Pick: %s" % whats
    assert (S.stopsPlaced or 0) >= 1, "the bot places a Cart Stop once the Deep Anvil stands: %s" % S.stopsPlaced
    costs = lua.eval("""function()
      local MN = TapCatForever.MINE
      local a = MN.CAMP_BY_KEY.anvil.levels[1].cost
      return string.format("%d %d %d %d %d %d %d %d %.2f %.3f %d %d %d", a.mn_scorched, a.mn_bar_sulfuron, a.mn_fierycore, MN.PICKS[7].cost.mn_bar_sulfuron,
        MN.PICKS[8].cost.mn_bar_elementium, MN.Pick(9).cost.mn_d1_bar, MN.Pick(10).cost.mn_d2_bar, MN.DEEP_PICK_BARS, MN.CURIO_CHUNKS,
        MN.DEEP_PICK_RATE, MN.DEEP_WHET, MN.MASTERY_CAP, MN.MASTERY_AT[MN.MASTERY_RANKS])
    end""")()
    # (the developer's waits choice) and the Mastery cap the waits were measured with: 500 blocks a rank at most, 7,598 in all
    assert costs == "300 60 1 1670 2620 1970 1620 1500 0.80 1.025 140 500 7598", "the balance pass's costs (a change needs a new sim run): %s" % costs
    print("mine balance (two uses outside the mine for every good, sale prices, nothing runs out: %s; the first session: Clay Furnace %.0f min, "
          "Miner's Pick %.0f min, sells for %.3f x income; past the Shadowforge Pick: a Forge Star and a Cart Stop): all checks passed" % (
              lua_dist[0], furnace / 60, miner / 60, ratio))

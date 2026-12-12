# 1.9.0 the Fargodeep Claim, M5: balance and polish.
#   - every mine good has at least two uses outside the mine, not counting selling it, placing it in the
#     mine or the mine's own tools (picks and upgrades): the camp's refining (through what it is made
#     into), builds and decor, the
#     profession recipes, dyes and dishes, the delivery quests, the Commission part and the work orders
#   - every mine good sells for something, and deeper goods are never worth less than the stone around them
#   - the pace (tools/mine_sim.py, the bot that digs like a player): the Clay Furnace in the first quarter
#     hour or so and the Miner's Pick within the first session; the dug goods sell for about 0.04 to 0.05 of
#     the cat's income per active minute at the start (it was a third before the selling cap scaled the prices
#     down; a short run; the whole run is the sim's own)
#   - (the costs tools/mine_sim.py was tuned with are pinned in test_mine_camp.py: a change there needs a new sim run)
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
-- quests, the Commission part and work orders, for an account that reached each layer in turn
for L = 1, #MN.LAYERS do
  sv.reached = {}
  for k = 1, L do sv.reached[k] = true end
  sv.stats.deepest = MN.LAYERS[L].top + 1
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
for _, m in ipairs(MN.MATS) do
  local n, list = 0, {}
  for l in pairs(ends(m.key, 0)) do n = n + 1; list[#list + 1] = l end
  table.sort(list)
  ck(n >= 2, m.key .. " has " .. n .. " uses outside the mine: " .. table.concat(list, ", "))
  if n >= 2 then n2 = n2 + 1 end
  -- every good sells, and says what it is for
  ck(MN.SellSecs(m.key) > 0, m.key .. " sells for something")
  ck(MN.UseLine(m.key), m.key .. " has a Used for line")
end
ck(n2 == #MN.MATS, "every good: " .. n2 .. " / " .. #MN.MATS)
-- a layer's ore is worth more than its stone
for _, L in ipairs(MN.LAYERS) do
  for _, o in ipairs(L.ores) do
    local d = MN.BLOCKS[MN.B[o[1]]]
    ck(MN.SellSecs(d.drop[1]) > MN.SellSecs(L.stone), d.drop[1] .. " sells for more than " .. L.stone)
  end
end
-- the world is finite: everything the camp, the picks and the upgrades ask for (once each, every pick's
-- Whetstone) takes well under half of the ore the whole mine holds, so a mine never runs dry. (v2, step 4) The
-- 1.9.0 world (rows 0 to 305, columns -512 to 511) and its own goods: the mine now goes on to the sides and
-- down, so the Magma Halls' and the Molten Core's goods never run out (proposal 2.4); this check keeps the
-- 1.9.0 box as it was tuned (its distance check, with the world endless, comes with the Deeps)
local world = MN.NewWorld(5)
local held, all = {}, {}
local function addAll(k, n) all[k] = (all[k] or 0) + n end
local function oldGood(k) return (MN.GOOD_LAYER[k] or 1) <= 7 end
for cy = 0, MN.CY_MAX do
  for cx = MN.CX_MIN, MN.CX_MAX do
    local ch = world:Chunk(cx, cy)
    for i = 0, MN.CHUNK * MN.CHUNK - 1 do
      local d = cy * MN.CHUNK + math.floor(i / MN.CHUNK) <= MN.ROW_MAX and MN.BLOCKS[ch.cells[i]]
      if d and (d.kind == "ore" or d.kind == "seam") then held[d.drop[1]] = (held[d.drop[1]] or 0) + 1.35 end
      if d and d.drop then
        addAll(d.drop[1], (d.kind == "ore" or d.kind == "seam") and 1.35 or (d.drop[2] or 1))
        if d.drop2 then addAll(d.drop2[1], d.drop2[2]) end
        if d.extra then addAll(d.extra[1], d.extra[2]) end
      end
    end
  end
end
local need = {}
local FIRST = {}
for _, r in ipairs(MN.REFINE) do if not FIRST[r.out] then FIRST[r.out] = r end end
local function want(k, n, depth)
  local r = FIRST[k]
  if r and k ~= "mn_cutstone" and depth < 6 then
    for i, x in pairs(r.ins) do want(i, n * x / r.n, depth + 1) end
  else need[k] = (need[k] or 0) + n end
end
for pkey, def in pairs(MN.PROJECTS) do
  if def.kind == "upgrade" and def.up.key == "whet" then
    for _, t in pairs(MN.WHET_COSTS) do for k, n in pairs(t[def.rank]) do want(k, n, 0) end end
  else
    for k, n in pairs(def.cost or {}) do if MN.MAT[k] then want(k, n, 0) end end
  end
end
-- (the check itself runs on each of the five world seeds of the year check below: a rarer ore can pass on
-- one world and not on another)
local function underHalf(h, wseed)
  for k, n in pairs(need) do
    local m = MN.MAT[k]
    if m and (m.group == "ore") and h[k] and oldGood(k) then
      ck(n <= 0.45 * h[k], string.format("%s: the camp and the picks take %d of the %d in the mine (%.0f%%%%, world seed %d)", k, n, h[k], 100 * n / h[k], wseed))
    end
  end
end
-- (M5 review) the asks that come back every week, at the top tier, leave the world's goods for a year and
-- more after the one-time projects: the three Commission parts a week, the Claim Foreman crate every week
-- (1.9.0: the player picks the weekly, so it can be the crate every week; it was one random weekly in four
-- on the mine branch), each mine daily about 1.5 times a week (3 of the dailies a
-- day) at its top goal, and three mine work orders a week. The world never refills: before this, the
-- crate and the Commission parts used up every Clay block in about seven weeks.
do
  local week = {}
  local function wantW(k, n, depth)
    local r = FIRST[k]
    if r and k ~= "mn_cutstone" and depth < 6 then
      for i, x in pairs(r.ins) do wantW(i, n * x / r.n, depth + 1) end
    else week[k] = (week[k] or 0) + n end
  end
  local function lines(d, f) for _, line in ipairs(d or {}) do wantW(line[1], line[2] * f, 0) end end
  -- (v2, step 4) the top tier of the 1.9.0 world: Blackrock Depths
  sv.reached = {}
  for k = 1, 7 do sv.reached[k] = true end
  sv.stats.deepest = MN.LAYERS[7].top + 1
  lines(T:MineCrate(7), 1)
  for tier = 1, 3 do local b = T:CommissionBuildFor(tier); ck(b, "the Commission part of tier " .. tier); lines(b and b.mats, 1) end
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
    for _ = 1, N do local o = T:MineWorkOrder(craft, "MAGE", 1); if o then wantW(o.key, o.n / N, 0) end end
  end
  -- (1.9.0 merge review) every account digs its own random world (MN.NewSeed), so this is the worst of
  -- several: world seed 5 and the four that ran shortest over 124 seeds with the 1.9.0 merge's first crate
  -- (7, 51 and 83 for Thorium, 56 for Emeralds)
  local short = 1e9
  for _, wseed in ipairs({ 5, 7, 51, 56, 83 }) do
    local wAll, wHeld = all, held
    if wseed ~= 5 then
      wAll, wHeld = {}, {}
      local w = MN.NewWorld(wseed)
      for cy = 0, MN.CY_MAX do
        for cx = MN.CX_MIN, MN.CX_MAX do
          local ch = w:Chunk(cx, cy)
          for i = 0, MN.CHUNK * MN.CHUNK - 1 do
            local d = cy * MN.CHUNK + math.floor(i / MN.CHUNK) <= MN.ROW_MAX and MN.BLOCKS[ch.cells[i]]
            if d and (d.kind == "ore" or d.kind == "seam") then wHeld[d.drop[1]] = (wHeld[d.drop[1]] or 0) + 1.35 end
            if d and d.drop then
              local k = d.drop[1]
              wAll[k] = (wAll[k] or 0) + ((d.kind == "ore" or d.kind == "seam") and 1.35 or (d.drop[2] or 1))
              if d.drop2 then wAll[d.drop2[1]] = (wAll[d.drop2[1]] or 0) + d.drop2[2] end
              if d.extra then wAll[d.extra[1]] = (wAll[d.extra[1]] or 0) + d.extra[2] end
            end
          end
        end
      end
    end
    underHalf(wHeld, wseed)
    for k, n in pairs(week) do
      if wAll[k] and n > 0 and oldGood(k) then
        local weeks = (wAll[k] - (need[k] or 0)) / n
        short = math.min(short, weeks)
        ck(weeks >= 52, string.format("%s: the weekly asks at the top tier (%.1f a week) leave it for only %.0f weeks (world seed %d)", k, n, weeks, wseed))
      end
    end
  end
  ck(short < 1e9, "the weekly asks were counted")
end
-- the uses this milestone added are real asks
ck(MN.DECOR_BY_KEY.fish_pond.cost.mn_worm and MN.DECOR_BY_KEY.flagstone_path.cost.mn_flint, "the fish pond takes Earthworms, the flagstone path Flint")
ck(MN.PICKS[6].cost.mn_darkiron and MN.CAMP_BY_KEY.smelter.levels[3].cost.mn_brimstone, "the Shadowforge Pick takes Dark Iron Ore, the Dwarven Forge Brimstone")
-- the tuned amounts' bar lines, from the UI's own line builders and measured below: NEXT's (the side panel's
-- 198 px bar, a small font) and the camp card's (136 px, a 9 pt font), done (the longest: "(done)" / " in"
-- when it fits) and one short; and the compact view's one NEXT line (440 px, a small font), nothing in yet
-- and all but one of each good
local UM = T.UI.MINE
local lines, huds = {}, {}
local hk, hh, hn = {}, {}, {}
for pkey, def in pairs(MN.PROJECTS) do
  local cost = def.cost
  if def.kind == "upgrade" and def.up.key == "whet" then cost = MN.WHET_COSTS.shadow[def.rank] end
  local n = 0
  for _, mm in ipairs(MN.MATS) do
    local need = cost and cost[mm.key]
    if need then
      lines[#lines + 1] = UM.NextBarLine(mm.key, need, need) .. "\t" .. UM.CampBarLine(mm.key, need, need, true)
      lines[#lines + 1] = UM.NextBarLine(mm.key, need - 1, need) .. "\t" .. UM.CampBarLine(mm.key, need - 1, need, false)
      n = n + 1; hk[n], hn[n] = mm.key, need
    end
  end
  if n > 0 then
    for i = 1, n do hh[i] = 0 end
    huds[#huds + 1] = UM.HudNextLine(def.name, n, hk, hh, hn)
    for i = 1, n do hh[i] = hn[i] - 1 end
    huds[#huds + 1] = UM.HudNextLine(def.name, n, hk, hh, hn)
    huds[#huds + 1] = UM.HudNextLine(def.name, 0, hk, hh, hn)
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
    # the bar lines fit (est_width is for GameFontNormal; the small font is about 10/12 of it, 9 pt about 9/12)
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from test_harness import est_width
    for ln in lua.globals().MINE_BAR_LINES.split("\n"):
        nx, camp = ln.split("\t")
        assert est_width(nx) * 10 / 12 <= 194, "the NEXT bar line fits: %r is about %.0f" % (nx, est_width(nx) * 10 / 12)
        assert est_width(camp) * 9 / 12 <= 136, "the camp bar line fits: %r is about %.0f" % (camp, est_width(camp) * 9 / 12)
    for ln in lua.globals().MINE_CARD_LINES.split("\n"):
        # two lines of 282 px, with room for where the wrap falls
        assert est_width(ln) * 10 / 12 <= 2 * 282 - 40, "the first-time card's line fits two lines: %r is about %.0f" % (ln, est_width(ln) * 10 / 12)
    for ln in lua.globals().MINE_HUD_LINES.split("\n"):
        assert est_width(ln) * 10 / 12 <= 440, "the compact NEXT line fits: %r is about %.0f" % (ln, est_width(ln) * 10 / 12)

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
    # of the income now, still far under clicking by hand, 5.7 times, on day 1)
    assert 0.03 <= ratio <= 0.07, "the dug goods sell for about 0.04 to 0.05 of the cat's income per active minute in the first session: %.3f" % ratio
    print("mine balance (two uses outside the mine for every good, sale prices, the first session: Clay Furnace %.0f min, "
          "Miner's Pick %.0f min, sells for %.3f x income): all checks passed" % (furnace / 60, miner / 60, ratio))

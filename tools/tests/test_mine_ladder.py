# 1.9.0 the endless mine, step 6 (notes/1.9.0/mine_v2_proposal.md section 3, approved_v2.md, build step 6): the Pick Ladder.
#   - Layer Mastery: 20 ranks in every layer (the named ones too), rank n takes 150 x 1.12 ^ (n - 1) blocks dug there, at most
#     500 (the developer's waits choice), each
#     rank +0.75% pick power in that layer only; a filled cell never counts; a new rank is told; the Map band's medal
#     (bronze, silver, gold, glowing at 5, 10, 15, 20)
#   - depth markers every 10 new rows: the save keeps the column, an event, a sign on the wall in view and on the Map, the
#     Leaderboard's depth follows the deepest row; a far jump leaves signs only on its last markers
#   - the Deep Anvil: a camp building of Magma Halls goods, NEXT after the Shadowforge Pick; Forge Stars: 3 per retired
#     pick, paid in that pick's home stone and bars (j times about 10 minutes' worth there, measured from the world's
#     cells with the pick that reforges it), in order, any cat, in parts; +1% power each up to
#     +20%; then a pick finish every 3 stars (Ember Edge at 23 ...), worn and drawn on the pick; Sell leftovers keeps the
#     next star's goods once the Anvil stands
#   - the Assay Office: three levels of ore sight (Magma Halls and Molten Core goods); ore past the lamp glints through
#     the dark, 1 to 3 cells further, and reads as itself
#   - the Pick Ladder tab: the next pick with its bars, the Whetstone, this layer's Mastery, the Forge Stars with Hand in,
#     the finish, the Journal line, the next milestones; its texts fit; the side panel's pick opens it; the star badge
#   - save repair, the test boosts, no frames made or garbage once built, plain player text
import os, re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local MN, U = T.MINE, T.UI.MINE
      local B, BLOCKS = MN.B, MN.BLOCKS
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local function near(a, b) return math.abs(a - b) <= 1e-9 * math.max(1, math.abs(b)) end
      local _out = {}
      local printed = {}
      local print0 = T.Print
      T.Print = function(self, m, ...) printed[#printed + 1] = tostring(m); return print0(self, m, ...) end
      T.db.ui.testMode = true
      T:SetClass("MAGE")
      T:ProfState().gold = 1e12   -- (1.9.1, M4) builds and upgrades take Trade Gold too
      T.db.mine = MN.SaveDefaults(SEEDVAL)
      T:MineForget()
      local sv = T:MineState()
      local m = T:Miner()
      local s = T:ProfState()
      local function bump() T.mineCampRev = (T.mineCampRev or 0) + 1 end
      local function events(kind)
        local list, n = m:PopEvents()
        local out = {}
        for i = 1, n do if list[i].kind == kind then out[#out + 1] = { a = list[i].a, b = list[i].b, r = list[i].r, c = list[i].c } end end
        return out
      end

      ------------------------------------------------ 1. Layer Mastery: the numbers
      local all = 0
      for n = 1, 20 do
        local want = math.floor(math.min(500, 150 * 1.12 ^ (n - 1)) + 0.5)
        ck(MN.MASTERY_NEED[n] == want, "rank " .. n .. " takes " .. want .. " blocks: " .. tostring(MN.MASTERY_NEED[n]))
        all = all + want
        ck(MN.MASTERY_AT[n] == all, "blocks in all for rank " .. n)
      end
      -- (the developer's waits choice) no rank takes more than 500 blocks (MN.MASTERY_CAP): ranks 12 to 20 take 500 each
      ck(MN.MASTERY_CAP == 500 and MN.MASTERY_NEED[1] == 150 and MN.MASTERY_NEED[11] == 466 and MN.MASTERY_NEED[12] == 500
        and MN.MASTERY_NEED[20] == 500 and all == 7598, "rank 1: 150 blocks, rank 11: 466, ranks 12 to 20: 500, 7,598 in all: " .. MN.MASTERY_NEED[20] .. " " .. all)
      -- remade after a change (the bot tries other caps with MN.MasteryBuild), and back
      MN.MASTERY_CAP = 1e9; MN.MasteryBuild()
      ck(MN.MASTERY_NEED[20] == 1292 and MN.MasteryRankOf(MN.MASTERY_AT[20]) == 20, "MN.MasteryBuild remakes the ranks: " .. MN.MASTERY_NEED[20])
      MN.MASTERY_CAP = 500; MN.MasteryBuild()
      ck(MN.MASTERY_AT[20] == all, "and back")
      ck(MN.MasteryRankOf(0) == 0 and MN.MasteryRankOf(149) == 0 and MN.MasteryRankOf(150) == 1 and MN.MasteryRankOf(317) == 1
        and MN.MasteryRankOf(318) == 2 and MN.MasteryRankOf(all) == 20 and MN.MasteryRankOf(1e12) == 20, "the rank a count gives")
      ck(MN.MasteryMedal(4) == 0 and MN.MasteryMedal(5) == 1 and MN.MasteryMedal(9) == 1 and MN.MasteryMedal(10) == 2
        and MN.MasteryMedal(15) == 3 and MN.MasteryMedal(19) == 3 and MN.MasteryMedal(20) == 4, "the Map medals at 5, 10, 15 and 20")
      -- the power: +0.75% a rank, in that layer only, layers 1 to 7 too
      sv.mastery[2] = MN.MASTERY_AT[20]
      sv.mastery[5] = MN.MASTERY_AT[7]
      ck(near(m:Power(2), MN.Power(1, 0) * 1.15) and near(m:Power(3), MN.Power(1, 0)) and near(m:Power(5), MN.Power(1, 0) * 1.0525)
        and near(m:Power(), MN.Power(1, 0)), "Mastery: +0.75% a rank in its own layer only (Copper Seams 20, Uldaman 7)")
      local rk, bl, into, need = MN.LayerMastery(sv, 5)
      ck(rk == 7 and bl == MN.MASTERY_AT[7] and into == 0 and need == MN.MASTERY_NEED[8], "a layer's rank, blocks and the next rank's blocks")
      rk, bl, into, need = MN.LayerMastery(sv, 2)
      ck(rk == 20 and need == 0, "rank 20 is the top")
      -- the swings follow it: a Copper Seams block with Mastery 20 against none
      local hr, hc
      for c = -60, 60 do
        local id = m.claim:Cell(30, c)
        if MN.Diggable(id) and BLOCKS[id].kind == "rock" then hr, hc = 30, c; break end
      end
      local H = MN.BlockH(m.claim:Cell(hr, hc), hr, m.claim:LayerAt(hr, hc))
      ck(m:HitsAt(hr, hc) == MN.Hits(H, MN.Power(1, 0) * 1.15), "the hits use the layer's Mastery")
      sv.mastery = {}
      ck(m:HitsAt(hr, hc) == MN.Hits(H, MN.Power(1, 0)), "and without it, the pick alone")

      ------------------------------------------------ 2. Mastery: digging counts, a new rank is told, a fill never counts
      printed = {}
      m:PopEvents()
      local broke, ranks = 0, {}
      for r = 20, 50 do
        for c = -400, 400 do
          if broke >= 152 then break end
          local id = m.claim:Cell(r, c)
          local d = BLOCKS[id]
          if d and (d.kind == "rock" or d.kind == "ore" or d.kind == "seam") and m.claim:LayerAt(r, c) == 2 then
            m:Break(r, c, id); broke = broke + 1
            for _, e in ipairs(events("mastery")) do ranks[#ranks + 1] = e end
          end
        end
      end
      ck(MN.MasteryBlocks(sv, 2) == 152, "every block dug in the Copper Seams counts: " .. MN.MasteryBlocks(sv, 2))
      ck(#ranks == 1 and ranks[1].a == 2 and ranks[1].b == 1, "one rank-up at 150 blocks: " .. #ranks)
      local saidRank = false
      for _, p in ipairs(printed) do if p:find("Copper Seams Mastery 1: pick power +0.75% there.", 1, true) then saidRank = true end end
      ck(saidRank, "a new rank is told: " .. tostring(printed[#printed]))
      -- a filled cell dug again gives its Dirt back and does not count
      local fr, fc = hr, hc
      m.claim:SetDug(fr, fc, true); m.claim:SetItem(fr, fc, "d")
      local before = MN.MasteryBlocks(sv, 2)
      m:Break(fr, fc, m.claim:Cell(fr, fc))
      ck(MN.MasteryBlocks(sv, 2) == before, "a filled cell never counts toward Mastery")
      -- a medal rank is told in chat even with chat lines off
      sv.mastery[3] = MN.MASTERY_AT[5] - 1
      T.db.ui.chat = false
      local nPrinted = #printed
      for c = -400, 400 do
        local id = m.claim:Cell(80, c)
        if MN.Diggable(id) and BLOCKS[id].kind == "rock" and m.claim:LayerAt(80, c) == 3 then m:Break(80, c, id); break end
      end
      T.db.ui.chat = true
      -- (final review) any line the block gave: on some seeds it held a curio too, told after the rank (seed 281998347)
      local medal
      for i = nPrinted + 1, #printed do
        if printed[i]:find("Deadmines Mastery 5", 1, true) and printed[i]:find("turns bronze", 1, true) then medal = printed[i] end
      end
      ck(medal ~= nil, "Mastery 5 turns the band bronze: " .. tostring(printed[#printed]))
      m:PopEvents()

      ------------------------------------------------ 3. depth markers
      T.db.mine = MN.SaveDefaults(SEEDVAL)
      T:MineForget()
      sv = T:MineState(); m = T:Miner()
      m:PopEvents()
      -- a column the cat can stand in at rows 25, 38 and 15 (rock under each)
      local mc0 = 37
      while not (MN.Solid(m.claim:Cell(26, mc0)) and MN.Solid(m.claim:Cell(39, mc0)) and MN.Solid(m.claim:Cell(16, mc0))) do mc0 = mc0 + 1 end
      m:Teleport(25, mc0)
      local mk = events("marker")
      ck(sv.stats.deepest == 25 and sv.marks[1] == mc0 and sv.marks[2] == mc0 and sv.marks[3] == nil, "rows 10 and 20 get a marker where the cat got there")
      ck(#mk == 1 and mk[1].a == 20, "one marker told, the deepest: " .. tostring(mk[1] and mk[1].a))
      m:Teleport(38, mc0)
      ck(sv.marks[3] == mc0 and #events("marker") == 1, "row 30 next")
      m:Teleport(15, mc0)
      ck(#events("marker") == 0 and sv.stats.deepest == 38, "going back up marks nothing")
      local nr, togo = MN.NextMarker(sv)
      ck(nr == 40 and togo == 2 and MN.MarkerAt(sv, 20) == mc0 and MN.MarkerAt(sv, 25) == nil and MN.MarkerAt(sv, 50) == nil, "the next marker: row 40, 2 rows on")
      -- a column with rock under row 5000 (on some worlds column 7 is a cave there, and the cat falls on)
      local fc = 7
      while not MN.Solid(m.claim:Cell(5001, fc)) do fc = fc + 1 end
      m:Teleport(5000, fc)
      local nm = 0
      for _ in pairs(sv.marks) do nm = nm + 1 end
      local dl = math.floor(sv.stats.deepest / 10) * 10
      ck(sv.stats.deepest >= 5000 and nm == 3 + MN.MARK_JUMP and MN.MarkerAt(sv, dl) == fc and MN.MarkerAt(sv, 1000) == nil, "a far jump leaves signs on its last 64 markers: " .. nm)
      local deepLB = T:MineLeaderStats()
      ck(deepLB == sv.stats.deepest, "the Leaderboard's depth is the deepest row: " .. tostring(deepLB))
      ck(T:TestBoost("minemarkreset") and next(sv.marks) == nil and sv.stats.deepest == m.r, "boost: the markers start again from the cat's row")
      m:Teleport(-1, 0)

      ------------------------------------------------ 4. the Deep Anvil, NEXT after the Shadowforge Pick
      local A = MN.CAMP_BY_KEY.anvil
      local MAGMA = { mn_scorched = true, mn_bar_sulfuron = true, mn_fierycore = true, mn_sulfuron = true }
      local DEEPGOODS = { mn_scorched = true, mn_bar_sulfuron = true, mn_fierycore = true, mn_sulfuron = true, mn_corestone = true,
        mn_bar_elementium = true, mn_elementium = true, mn_lavacore = true }
      local okA = A and #A.levels == 1 and A.levels[1].name == "Deep Anvil"
      for k in pairs(A.levels[1].cost) do if not MAGMA[k] then okA = false end end
      ck(okA, "the Deep Anvil: one level, built with Magma Halls goods")
      local Y = MN.CAMP_BY_KEY.assay
      local okY = Y and #Y.levels == 3
      for _, lv in ipairs(Y.levels) do for k in pairs(lv.cost) do if not DEEPGOODS[k] then okY = false end end end
      ck(okY, "the Assay Office: three levels, Magma Halls and Molten Core goods")
      T:TestBoost("minecampall")
      sv.camp.anvil, sv.camp.assay = 0, 0
      sv.up.pick = 6
      local gname = MN.NextGoal(sv)
      ck(gname == "Deep Anvil", "NEXT after the Shadowforge Pick: the Deep Anvil: " .. tostring(gname))
      local _, why0 = MN.Project(sv, "s:1:1")
      ck(why0 and why0:find("Deep Anvil", 1, true), "a star waits for the Deep Anvil: " .. tostring(why0))
      for k, n in pairs(A.levels[1].cost) do s.mats[k] = n end
      local _, doneA = T:MineHandIn(A.levels[1].pkey)
      ck(doneA and MN.CampLevel(sv, "anvil") == 1 and MN.NextGoal(sv) == "Magmaforged Pick", "the Deep Anvil built, then the Magmaforged Pick")

      ------------------------------------------------ 5. Forge Stars
      local function same(a, b)
        for k, x in pairs(a) do if b[k] ~= x then return false end end
        for k, x in pairs(b) do if a[k] ~= x then return false end end
        return true
      end
      local st1, br1 = MN.StarBase(4)
      ck(same(MN.StarDef(4, 1).cost, { mn_solid = st1, mn_bar_mithril = br1 }) and same(MN.StarDef(4, 3).cost, { mn_solid = 3 * st1, mn_bar_mithril = 3 * br1 }),
        "star 1 of the Dwarven Pick: Solid Stone and Mithril Bars; star 3 takes three times as much")
      local function homeGoods(i, stoneKey, barKey)
        local c = MN.StarDef(i, 1).cost
        local n = 0
        for _ in pairs(c) do n = n + 1 end
        return n == 2 and (c[stoneKey] or 0) > 0 and (c[barKey] or 0) > 0
      end
      ck(homeGoods(1, "mn_rough", "mn_bar_copper") and homeGoods(6, "mn_blackrock", "mn_darkiron") and homeGoods(8, "mn_corestone", "mn_bar_elementium")
        and homeGoods(9, "mn_d1_stone", "mn_d1_bar") and same(MN.StarDef(8, 2).cost, { mn_corestone = 2 * select(1, MN.StarBase(8)), mn_bar_elementium = 2 * select(2, MN.StarBase(8)) }),
        "each pick's stars take its home layer's stone and bars")
      -- (review) star 1 is about 10 minutes of digging at the old pick's home, measured: the home layer's real cells (what
      -- each drops, and its swings with the pick that reforges the star, no Whetstone) give the blocks the star's stone
      -- and bars take and the seconds they take (0.39 s a swing plus 0.28 s a block, the proposal's timing)
      do
        local oreOf = {}
        for _, rr in ipairs(MN.REFINE) do if not oreOf[rr.out] then for k in pairs(rr.ins) do oreOf[rr.out] = k end end end
        local seed = sv.seed
        local burst = 0
        for _, i in ipairs({ 1, 2, 3, 4, 5, 6, 7, 8, 9, 10 }) do
          local p = MN.Pick(i)
          local L = p.home
          local lay = MN.Layer(L)
          local barKey = MN.StarBarOf(L)
          local oreKey = oreOf[barKey] or (MN.RefineFor(barKey) and next(MN.RefineFor(barKey).ins)) or barKey
          local power = MN.Power(MN.StarPicker(i), 0)
          local stone, ore, blocks, secs = 0, 0, 0, 0
          for r = lay.top + 1, lay.bottom - 1, 2 do
            for c = -60, 60 do
              local id = m.claim:Cell(r, c)
              local d = BLOCKS[id]
              if d and MN.Diggable(id) and d.kind ~= "fill" and d.kind ~= "chest" and d.kind ~= "rare" and m.claim:LayerAt(r, c) == L then
                blocks = blocks + 1
                secs = secs + 0.39 * MN.Hits(MN.BlockH(id, r, L), power) + 0.28
                if d.kind == "ore" then
                  local _, rich = m.claim.world:Base(r, c)
                  local n = MN.CellRoll(seed, r, c, 1) < (rich and MN.ORE_DOUBLE_RICH or MN.ORE_DOUBLE) and 2 or 1
                  if MN.DropKey(d, L) == oreKey then ore = ore + n end
                  if lay.stone == p.stone then stone = stone + MN.ORE_STONE end
                else
                  if d.drop and MN.DropKey(d, L) == p.stone then stone = stone + d.drop[2] end
                  if d.extra and d.extra[1] == p.stone then stone = stone + d.extra[2] end
                end
              end
            end
          end
          local cost = MN.StarDef(i, 1).cost
          local need = math.max(cost[p.stone] / math.max(1e-6, stone / blocks), cost[barKey] / math.max(1e-6, ore / blocks))
          local mins = need * secs / blocks / 60
          if i <= 6 then burst = burst + 6 * mins end
          ck(mins >= 7 and mins <= 13, string.format("star 1 of the %s is about 10 minutes of digging at its home: %.1f min (%d blocks)", p.name, mins, need))
        end
        ck(burst >= 4.5 * 60 and burst <= 7.5 * 60, string.format("the first six picks' 18 stars: about 6 hours (%.1f h)", burst / 60))
      end
      ck(MN.StarDef(1, 4) == nil and MN.StarDef(0, 1) == nil and MN.PROJECTS["s:4:2"] == MN.StarDef(4, 2) and MN.PROJECTS["s:4:9"] == nil, "three stars a pick, as projects")
      local _, whyCur = MN.Project(sv, "s:6:1")
      ck(whyCur and whyCur:find("better pick", 1, true), "the pick in use is not reforged: " .. tostring(whyCur))
      local _, whyOrd = MN.Project(sv, "s:2:2")
      ck(whyOrd == "Star 1 first.", "stars in order: " .. tostring(whyOrd))
      printed = {}
      local c11 = MN.StarDef(1, 1).cost
      s.mats.mn_rough, s.mats.mn_bar_copper = c11.mn_rough - 20, c11.mn_bar_copper
      local h1, d1 = T:MineHandIn("s:1:1")
      ck(h1 == c11.mn_rough - 20 + c11.mn_bar_copper and not d1 and MN.Paid(sv, "s:1:1", "mn_rough") == c11.mn_rough - 20, "a star is handed in in parts")
      T:SetClass("WARRIOR")
      T:ProfState().gold = 1e12   -- (1.9.1, M4) builds and upgrades take Trade Gold too
      T:ProfState().mats.mn_rough = 300
      local _, d2 = T:MineHandIn("s:1:1")
      T:SetClass("MAGE")
      T:ProfState().gold = 1e12   -- (1.9.1, M4) builds and upgrades take Trade Gold too
      ck(d2 and MN.Stars(sv, 1) == 1 and MN.StarTotal(sv) == 1, "another cat brings the rest: the first star")
      ck(near(m:Power(), MN.Power(6, sv.up.whet) * 1.01), "+1% pick power a star, everywhere")
      ck((printed[#printed] or ""):find("Forge Star 1 of 3. Forge Stars: 1, pick power +1%.", 1, true), "the star is told: " .. tostring(printed[#printed]))
      -- the cap and the finishes
      sv.up.pick = 9
      for i = 1, 7 do sv.stars[i] = 3 end
      sv.stars[8] = 1
      bump()
      ck(MN.StarTotal(sv) == 22 and near(MN.StarMult(sv), 1.2), "stars stop adding power at +20%")
      ck(MN.FinishesUnlocked(20) == 0 and MN.FinishesUnlocked(22) == 0 and MN.FinishesUnlocked(23) == 1 and MN.FinishesUnlocked(26) == 2
        and MN.NextFinishAt(22) == 23 and MN.NextFinishAt(23) == 26, "a finish at 23 stars, then every 3")
      ck(MN.Finish(1).name == "Ember Edge" and MN.Finish(2).name == "Frost Edge" and MN.Finish(3).name == "Runed" and MN.Finish(4).name == "Gilded"
        and MN.Finish(5).name == "Starlit" and MN.Finish(#MN.FINISHES + 1).name == "Ember Edge II" and MN.Finish(0) == nil, "the finishes, then round again")
      for k, n in pairs(MN.StarDef(8, 2).cost) do s.mats[k] = n end
      printed = {}
      local _, d3 = T:MineHandIn("s:8:2")
      ck(d3 and MN.StarTotal(sv) == 23 and sv.finish == 1 and MN.WornFinish(sv).name == "Ember Edge", "the 23rd star: Ember Edge, worn at once")
      ck((printed[#printed] or ""):find("A new pick finish: Ember Edge.", 1, true), "the new finish is told: " .. tostring(printed[#printed]))
      ck(T:MineNextFinish() == nil and sv.finish == 0 and MN.WornFinish(sv) == nil, "the finish can be taken off")
      ck(T:MineNextFinish().name == "Ember Edge", "and put on again")
      -- the next star to offer: the first old pick with one left, and stepping on from a pick
      ck(MN.NextStar(sv) == 8 and select(2, MN.NextStar(sv)) == 3 and MN.StarsLeft(sv) == 1, "the next star: the Core Splitter's third")
      -- Sell leftovers keeps the next star's goods once the Anvil stands
      sv.stars[8] = 3; sv.stars[2] = 0
      bump()
      local asked = T:MineAsked()
      local withA = asked.mn_coarse or 0
      sv.camp.anvil = 0
      asked = T:MineAsked()
      local without = asked.mn_coarse or 0
      sv.camp.anvil = 1
      ck(withA >= without + MN.StarDef(2, 1).cost.mn_coarse, "the next star's stone is kept once the Deep Anvil stands: " .. withA .. " against " .. without)

      ------------------------------------------------ 6. the Assay Office: ore sight
      sv.camp.assay = 0
      ck(MN.SightRank(sv) == 0 and m:SightRadius() == m:LightRadius(), "no Assay Office: no ore sight")
      sv.camp.assay = 2
      ck(MN.SightRank(sv) == 2 and m:SightRadius() == m:LightRadius() + 2, "level 2: two cells past the lamp")

      ------------------------------------------------ 7. on screen
      T:OpenMine()
      local v = U.v
      local function frame(e) _clock = _clock + e; v.scripts.OnUpdate(v, e) end
      for _ = 1, 3 do frame(0.05) end
      -- ore sight: ore just past the light glints through the dark, and reads as ore
      local found, sightSlot
      for c = -300, 300, 9 do
        m.claim:SetDug(90, c, true)
        m:Teleport(90, c)
        v.dirty = true
        frame(0.05)
        for _, sl in ipairs(v.slots) do
          local rr, cc = v.baseR + sl.j, v.baseC + sl.i
          local d = BLOCKS[sl.id or 0]
          local dist = math.sqrt((rr - m.r) ^ 2 + (cc - m.c) ^ 2)
          if d and d.kind == "ore" and dist > m:LightRadius() + 0.2 and dist <= m:LightRadius() + 2 and sl.fa > 0.3 then
            found = { rr, cc, d }; sightSlot = sl; break
          end
        end
        if found then break end
      end
      ck(found and sightSlot.sightOn and sightSlot.sight:IsShown(), "ore past the lamp glints by ore sight")
      if found then
        ck(U.Readout(m, found[1], found[2], true):find(found[3].name, 1, true), "and reads as the ore it is")
        local far = 0
        for _, sl in ipairs(v.slots) do
          local rr, cc = v.baseR + sl.j, v.baseC + sl.i
          if sl.sightOn and math.sqrt((rr - m.r) ^ 2 + (cc - m.c) ^ 2) > m:LightRadius() + 2 + 1e-9 then far = far + 1 end
        end
        ck(far == 0, "nothing glints past the sight's reach")
        sv.camp.assay = 0
        v.dirty = true; frame(0.05)
        ck(not sightSlot.sightOn and not sightSlot.sight:IsShown() and v.nSights == 0, "no Assay Office, no glint")
        sv.camp.assay = 3
      end
      -- a marker sign on the wall in view, its row on it
      T:TestBoost("minemarkreset")
      local mr = math.floor((m.r + 10) / 10) * 10 + 10
      local sc = m.c
      while not MN.Solid(m.claim:Cell(mr + 2, sc)) do sc = sc + 1 end
      m.claim:SetDug(mr + 1, sc, true)
      m:Teleport(mr + 1, sc)
      m:PopEvents()
      v.dirty = true
      for _ = 1, 3 do frame(0.05) end
      local signOk = false
      for k = 1, v.nSigns or 0 do if v.signs[k].row == mr and v.signs[k].text:GetText() == U.Count(mr) and v.signs[k].tex:IsShown() then signOk = true end end
      ck(signOk, "a sign on the wall at the marker row in view: " .. tostring(v.nSigns))
      -- the Map: the markers and the Mastery medals
      sv.mastery[3] = MN.MASTERY_AT[20]
      sv.mastery[2] = MN.MASTERY_AT[5]
      U.OpenMap()
      local mp = v.map
      ck((mp.nMarks or 0) >= 1, "the Map shows the depth markers: " .. tostring(mp.nMarks))
      local glow3, strip2, plain = false, false, true
      for i = 1, mp.nBands do
        local t = mp.bands[i]
        if t:IsShown() and t.i0 == 3 and t.i1 == 3 and t.medal == 4 and mp.medals[i].glow:IsShown() then glow3 = true end
        if t:IsShown() and t.i0 == 2 and t.medal == 1 and mp.medals[i].strip:IsShown() and not mp.medals[i].glow:IsShown() then strip2 = true end
        if t:IsShown() and t.i0 == 1 and (t.medal ~= 0 or mp.medals[i].strip:IsShown()) then plain = false end
      end
      ck(glow3 and strip2 and plain, "the Map bands: the Deadmines glowing, the Copper Seams bronze, the Topsoil plain")
      U.CloseMap()
      -- a pick finish drawn on the pick (24 stars: Ember Edge)
      for i = 1, 8 do sv.stars[i] = 3 end
      sv.finish = 1
      bump()
      U.TintPick()
      ck(v.finEdge and v.finEdge:IsShown() and v.finWorn and v.finWorn.name == "Ember Edge", "Ember Edge on the pick")
      local inPick = 0
      for _, t in ipairs(v.pick) do if t == v.finEdge or t == v.finMark then inPick = inPick + 1 end end
      ck(inPick == 2, "the finish swings with the pick")
      local col
      local sv0 = v.pick[2].SetVertexColor
      v.pick[2].SetVertexColor = function(self, r2, g2, b2) col = { r2, g2, b2 } end
      for i = 1, 11 do sv.stars[i] = 3 end
      bump()
      sv.finish = 4
      U.TintPick()
      ck(col and near(col[1], 1) and near(col[2], 0.8) and near(col[3], 0.35), "Gilded turns the pick head gold")
      sv.finish = 3
      U.TintPick()
      ck(v.finMark:IsShown() and v.finMarkFile == "runes", "Runed draws runes on the head")
      v.pick[2].SetVertexColor = sv0
      -- the side panel: the star badge
      v.panelDirty = true; frame(0.05)
      ck(v.pickStar:IsShown() and v.pickStarN:GetText() == tostring(MN.StarTotal(sv)), "the Forge Stars on the panel's pick: " .. tostring(v.pickStarN:GetText()))

      ------------------------------------------------ 8. the Pick Ladder: (1.9.1) Your pick, on Gilly's card
      local c = v.gilly
      local L = c.ladder
      local r8, c8 = m.r, m.c
      v.ladderBtn.scripts.OnClick(v.ladderBtn)
      for _ = 1, 14 do frame(0.05) end
      ck(v.gillyShown and c.tab == "pick" and L.frame:IsShown() and m.r == MN.SURFACE, "the panel's pick takes the cat up to Gilly's Your pick page")
      ck(not c.sellPage:IsShown() and not c.picksPage:IsShown() and not c.givesPage:IsShown(), "the Pick Ladder has its own page")
      ck(L.pick.title:GetText() == "Your pick: " .. MN.Pick(sv.up.pick).name and not L.bars[1]:IsShown() and L.pickLine1:GetText():find("^Power "),
        "your pick and its power: " .. tostring(L.pick.title:GetText()))
      ck(L.pickLine2:GetText():find(MN.Pick(sv.up.pick + 1).name, 1, true), "and the next one: " .. tostring(L.pickLine2:GetText()))
      ck(L.whet.title:GetText():find("Whetstone", 1, true) and L.whetBar:IsShown(), "the Whetstone")
      ck(L.mastery.title:GetText():find("Mastery", 1, true) and L.mBar:IsShown(), "this layer's Mastery: " .. tostring(L.mastery.title:GetText()))
      ck(L.stars.title:GetText() == "Forge Stars " .. MN.StarTotal(sv) and L.starMore:GetText() == "+" .. (MN.StarTotal(sv) - 10), "the Forge Stars and the row")
      ck(L.finBtn:GetText() == "Finish: Runed" and L.journalLine:GetText() ~= "" and L.ms[1]:IsShown() and L.ms[1]:GetText():find("^%- The row"), "the finish, the Journal line, the milestones")
      -- reforge from the page: the next star, Hand in
      sv.stars[2], sv.stars[5] = 0, 1
      bump()
      U.ladderStarFrom = nil
      U.RefreshGilly()
      ck(L.starDef and L.starDef.pick == 2 and L.starDef.star == 1 and L.starBars[1]:IsShown(), "the page offers the Miner's Pick's first star")
      U.LadderStarPick(1)
      ck(L.starDef and L.starDef.pick == 5 and L.starDef.star == 2, "the arrows step to the next old pick with a star left")
      for k, n in pairs(MN.StarDef(5, 2).cost) do s.mats[k] = n end
      U.RefreshGilly()
      U.LadderHandIn("star")
      ck(MN.Stars(sv, 5) == 2 and (c.status:GetText() or ""):find("done", 1, true), "Hand in on the page makes the star: " .. tostring(c.status:GetText()))
      local f0, have = sv.finish or 0, MN.FinishesUnlocked(MN.StarTotal(sv))
      U.LadderFinish()
      local want = f0 + 1 > have and 0 or f0 + 1
      ck((sv.finish or 0) == want and L.finBtn:GetText() == "Finish: " .. (want > 0 and MN.Finish(want).name or "none"), "the finish button wears the next one")
      -- (review) the next layer's TapCoins name the pick that pays them when the pick in use is too far behind
      do
        local keepR, keepC, keepP = sv.reached, T.db.mineLayerCoins, sv.up.pick
        sv.reached, T.db.mineLayerCoins, sv.up.pick = { [1] = true, [2] = true, [3] = true }, { [2] = true, [3] = true }, 1
        local function line()
          local list, nm = U.LadderMilestones(T, sv, m)
          for k = 1, nm do if list[k]:find("^Reach") then return list[k] end end
          return ""
        end
        local lay4 = MN.Layer(4)
        local want = string.format("Reach %s (row %s) with the Miner's Pick or better: %s TapCoins, once.", lay4.name, T.Commas(lay4.top), T.Commas(MN.LayerCoins(4)))
        ck(line() == want, "the Old Kobold Pick at the Deadmines: Silver Stream's TapCoins wait for the Miner's Pick: " .. line())
        sv.up.pick = 2
        ck(line() == string.format("Reach %s (row %s): %s TapCoins, once.", lay4.name, T.Commas(lay4.top), T.Commas(MN.LayerCoins(4))),
          "with the Miner's Pick they pay on arrival: " .. line())
        sv.reached, T.db.mineLayerCoins, sv.up.pick = keepR, keepC, keepP
      end
      -- the texts the Python side measures, in a few states
      local function grab()
        U.RefreshGilly()
        for _, sec in ipairs({ L.pick, L.whet, L.mastery, L.stars, L.journal, L.next }) do
          _out[#_out + 1] = "ltitle\t" .. (sec.title:GetText() or ""); _out[#_out + 1] = "lnote\t" .. (sec.note:GetText() or "")
        end
        for _, b in ipairs(L.bars) do if b:IsShown() then _out[#_out + 1] = "lbar\t" .. (b.text:GetText() or "") end end
        for _, b in ipairs(L.starBars) do if b:IsShown() then _out[#_out + 1] = "lbar\t" .. (b.text:GetText() or "") end end
        _out[#_out + 1] = "lbar\t" .. (L.whetBar.text:GetText() or "")
        _out[#_out + 1] = "lwide\t" .. (L.mBar.text:GetText() or "")
        _out[#_out + 1] = "lshort\t" .. (L.starLine:GetText() or "")
        _out[#_out + 1] = "lfin\t" .. (L.finLine:GetText() or "")
        _out[#_out + 1] = "lline\t" .. (L.journalLine:GetText() or "")
        _out[#_out + 1] = "lline\t" .. (L.pickLine1:GetText() or "")
        _out[#_out + 1] = "lline\t" .. (L.pickLine2:GetText() or "")
        for k = 1, #L.ms do if L.ms[k]:IsShown() then _out[#_out + 1] = "lline\t" .. (L.ms[k]:GetText() or "") end end
      end
      grab()
      -- (final review) the finish button's text for every star finish to round 40 and every Journal page's finish to
      -- its 36th round, and the line beside it far on
      for n = 1, 400 do _out[#_out + 1] = "lfbtn\t" .. U.FinishButtonText(MN.Finish(n).name) end
      for pg = 1, 14 do
        for fr = 0, 36 do
          local d = MN.JournalFinishDef("j:" .. MN.PageKey(pg, fr))
          if d then _out[#_out + 1] = "lfbtn\t" .. U.FinishButtonText(d.name) end
        end
      end
      ck(U.FinishButtonText(nil) == "Finish: none" and U.FinishButtonText("Runed") == "Finish: Runed", "the finish button's text")
      _out[#_out + 1] = "lfin\t" .. string.format("Next finish at %s stars: %s.", T.Commas(1523), MN.Finish(400).name)
      local keep = { pick = sv.up.pick, stars = sv.stars, anvil = sv.camp.anvil }
      sv.up.pick, sv.stars, sv.camp.anvil = 1, {}, 0; bump(); grab()
      sv.up.pick = 3; grab()
      sv.camp.anvil = 1; grab()
      sv.up.pick = 8 + 38; sv.up.whet = 2
      for i = 1, 45 do sv.stars[i] = 3 end
      sv.stars[44] = 1
      bump()
      m:Teleport(MN.Deep(37).top + 5, m.c)
      sv.mastery[MN.NAMED + 37] = MN.MASTERY_AT[13] + 77
      grab()
      sv.up.pick, sv.stars, sv.camp.anvil, sv.up.whet = keep.pick, keep.stars, keep.anvil, 0; bump()
      U.CloseGilly()
      m:Teleport(r8, c8)

      ------------------------------------------------ 9. no frames made, no garbage, with the ladder's things in view
      do
        m:Teleport(MN.SURFACE, MN.GILLY_STAND)
        for _ = 1, 10 do frame(0.05) end
        U.OpenLadder(); U.GillyTab("picks"); U.GillyTab("pick"); U.CloseGilly()
        U.OpenMap(); U.MapPan(3, 2); U.CloseMap()
        local n0 = #_frames
        for _ = 1, 3 do U.OpenLadder(); U.CloseGilly(); U.OpenMap(); U.CloseMap() end
        m:Teleport(90, 5)
        bump()
        for _ = 1, 20 do frame(0.05) end
        ck(#_frames == n0, "the Pick Ladder, the signs and the Map make no frames once built: " .. (#_frames - n0))
        -- (final review) a first stretch standing there, then measured: on about 2.5% of seeds (9, 10, 119) something made
        -- 1.00 KB once in these first frames and never again (the next four stretches of 100 frames made 0.00 each)
        for _ = 1, 100 do frame(0.033) end
        collectgarbage("collect")
        local kb0 = collectgarbage("count")
        for _ = 1, 100 do frame(0.033) end
        local kb1 = collectgarbage("count")
        ck(kb1 - kb0 < 0.5, string.format("a standing cat with ore sight and a finish makes no garbage: %.2f KB", kb1 - kb0))
      end
      v:Close()

      ------------------------------------------------ 10. save repair
      local bad = MN.SaveDefaults(7)
      bad.mastery = { [2] = 500, [0] = 5, x = 1, [3] = -4, [4] = 1.5e13, [5] = "12" }
      bad.stars = { [1] = 5, [2] = "2", [0] = 1, [3] = 0 }
      bad.marks = { [1] = 4, [2] = 1.5, [-1] = 3, x = 2, [3] = "9" }
      bad.finish = "x"
      bad.paid = { ["s:1:1"] = { mn_rough = 5 }, ["s:1:9"] = { mn_rough = 1 }, ["s:x"] = { mn_rough = 1 } }
      MN.SaveRepair(bad)
      ck(bad.mastery[2] == 500 and bad.mastery[0] == nil and bad.mastery.x == nil and bad.mastery[3] == nil and bad.mastery[4] == 1e12 and bad.mastery[5] == 12, "Mastery repaired")
      ck(bad.stars[1] == 3 and bad.stars[2] == 2 and bad.stars[0] == nil and bad.stars[3] == nil, "the stars repaired")
      ck(bad.marks[1] == 4 and bad.marks[2] == nil and bad.marks[-1] == nil and bad.marks.x == nil and bad.marks[3] == 9, "the markers repaired")
      ck(bad.finish == nil and bad.paid["s:1:1"] and bad.paid["s:1:9"] == nil and bad.paid["s:x"] == nil, "the finish and the star hand-ins repaired")
      local old = MN.SaveDefaults(8)
      old.mastery, old.stars, old.marks, old.finish = nil, nil, nil, 2.7
      MN.SaveRepair(old)
      ck(type(old.mastery) == "table" and type(old.stars) == "table" and type(old.marks) == "table" and old.finish == 2, "a step 5 save gets the ladder's tables")
      -- (review) a save from before the markers, already at row 304: rows 10 to 300 get theirs once, in the cat's column
      local old2 = MN.SaveDefaults(9)
      old2.marks, old2.stats.deepest, old2.pos = nil, 304, { 300, 17 }
      MN.SaveRepair(old2)
      local nm2, allAt = 0, true
      for n, c in pairs(old2.marks) do nm2 = nm2 + 1; if c ~= 17 or n < 1 or n > 30 then allAt = false end end
      ck(nm2 == 30 and allAt and MN.MarkerAt(old2, 300) == 17 and MN.MarkerAt(old2, 10) == 17, "an older save gets the markers of the rows it reached: " .. nm2)
      old2.marks[5] = nil
      MN.SaveRepair(old2)
      ck(old2.marks[5] == nil, "only once: a later load adds none")
      local old3 = MN.SaveDefaults(10)
      old3.marks, old3.stats.deepest = nil, MN.KEY_ROW_MAX
      MN.SaveRepair(old3)
      local nm3 = 0
      for _ in pairs(old3.marks) do nm3 = nm3 + 1 end
      ck(nm3 == MN.MARK_FILL and old3.marks[math.floor(MN.KEY_ROW_MAX / 10)] ~= nil, "a far save gets the deepest " .. MN.MARK_FILL .. " only: " .. nm3)
      local new0 = MN.SaveDefaults(11)
      MN.SaveRepair(new0)
      ck(next(new0.marks) == nil, "a new save has none")

      ------------------------------------------------ 11. the test boosts
      T.db.mine = MN.SaveDefaults(SEEDVAL); T:MineForget()
      sv = T:MineState(); m = T:Miner()
      -- (final review) a spot with rock under it: over a cave the cat falls on and layer 3 is not reached yet (world 8552)
      local c3 = 3
      while c3 < 400 and not (m.claim:LayerAt(80, c3) == 3 and MN.Solid(m.claim:Cell(81, c3))) do c3 = c3 + 1 end
      m:Teleport(80, c3)
      ck(not m:Busy() and sv.reached[3], "the cat stands in layer 3 at column " .. c3)
      ck(T:TestBoost("minemastery5") and MN.LayerMastery(sv, 3) == 5, "boost: +5 Mastery ranks here")
      ck(T:TestBoost("minemasteryall") and MN.LayerMastery(sv, 1) == 20 and MN.LayerMastery(sv, 3) == 20, "boost: Mastery 20 in every layer reached")
      ck(T:TestBoost("minemasteryreset") and next(sv.mastery) == nil, "boost: Mastery reset")
      ck(T:TestBoost("mineanvil") and MN.CampLevel(sv, "anvil") == 1 and MN.SightRank(sv) == 3, "boost: the Deep Anvil and the Assay Office")
      ck(not T:TestBoost("minestarsall"), "no old pick yet: nothing to reforge")
      sv.up.pick = 5
      ck(T:TestBoost("minestarsall") and MN.StarTotal(sv) == 12, "boost: every star of the old picks")
      ck(T:TestBoost("minestars50") and MN.StarTotal(sv) >= 51 and MN.FinishesUnlocked(MN.StarTotal(sv)) >= 10, "boost: 51 stars")
      ck(T:TestBoost("minefinishnext") and MN.WornFinish(sv) ~= nil, "boost: the next finish")
      ck(T:TestBoost("minestarsreset") and MN.StarTotal(sv) == 0 and sv.finish == nil, "boost: the stars reset")
      ck(T:TestBoost("mineassayreset") and MN.CampLevel(sv, "anvil") == 0 and MN.SightRank(sv) == 0, "boost: the Anvil and the Assay Office taken down")
      ck(T:TestBoost("mineladderopen"), "boost: open the Pick Ladder")
      for _ = 1, 14 do _clock = _clock + 0.05; U.v.scripts.OnUpdate(U.v, 0.05) end
      ck(U.v.gillyShown and U.v.gilly.tab == "pick", "on Gilly's card")
      U.CloseGilly(); U.v:Close()
      T.Print = print0
      if #fails > 0 then return table.concat(fails, "\n") end
      return "ok\n" .. table.concat(_out, "\n")
    '''.replace("SEEDVAL", str(seed * 11 + 5)))
    assert r.startswith("ok\n"), "mine ladder:\n" + str(r)
    import importlib, sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    est_width = importlib.import_module("test_harness").est_width
    rows = [ln.split("\t", 1) for ln in r.split("\n")[1:]]
    seen = set()
    for kind, t in rows:
        seen.add(kind)
        for bad in ("!", "—", "Too hard", "test mode"):
            assert bad not in t, "plain text on the Pick Ladder: %r" % t
        if kind == "ltitle":
            assert est_width(t) <= 330, "a Pick Ladder title fits its 330 px: %r is about %.0f" % (t, est_width(t))
        elif kind == "lnote":
            assert est_width(t) * 10 / 12 <= 170, "a Pick Ladder note fits its 170 px: %r" % t
        elif kind == "lbar":
            assert est_width(t) * 9 / 12 <= 236, "a Pick Ladder bar's text fits its 236 px: %r is about %.0f" % (t, est_width(t) * 9 / 12)
        elif kind == "lwide":
            assert est_width(t) * 9 / 12 <= 492, "the Mastery bar's text fits: %r" % t
        elif kind == "lshort":
            assert est_width(t) * 10 / 12 <= 354, "a Forge Stars line fits its 354 px: %r is about %.0f" % (t, est_width(t) * 10 / 12)
        elif kind == "lline":
            assert est_width(t) * 10 / 12 <= 504, "a Pick Ladder line fits its 504 px: %r is about %.0f" % (t, est_width(t) * 10 / 12)
        elif kind == "lfin":
            assert est_width(t) * 10 / 12 <= 308, "the finish line fits its 308 px: %r is about %.0f" % (t, est_width(t) * 10 / 12)
        elif kind == "lfbtn":
            assert est_width(t) * 10 / 12 <= 176, "the finish button's text fits its 190 px: %r is about %.0f" % (t, est_width(t) * 10 / 12)
    assert {"ltitle", "lnote", "lbar", "lwide", "lshort", "lline", "lfin", "lfbtn"} <= seen, seen
    assert any(k == "lfbtn" and t.startswith("Frosted Obsidian Sheen") for k, t in rows), "the Journal's finishes are measured"
    # player text: no exclamation marks, no em dashes, test mode never named, no removed feature
    for name in ("MineLadder.lua", "UI_MineLadder.lua"):
        text = open(os.path.join(ROOT, name), encoding="utf-8").read()
        assert "—" not in text, name + " has an em dash"
        for s in re.findall(r'"((?:[^"\\]|\\.)*)"', text):
            assert "!" not in s, name + ": exclamation mark in " + s
            low = s.lower()
            assert "test mode" not in low and "too hard" not in low, name + ": " + s
            for w in ("geode", "stamina", "energy", "mini-game", "timer", "hazard"):
                assert w not in low, name + ": " + w + " in " + s
    print("mine ladder section (Layer Mastery: the ranks, +0.75% a rank in its own layer, digging counts, fills never, the ranks told, the Map "
          "medals; depth markers: the save, the event, the wall sign, the Map, the Leaderboard depth, a far jump; the Deep Anvil and NEXT; "
          "Forge Stars: costs, order, parts across cats, +1% to +20%, the finishes worn and drawn, Sell leftovers keeps them; ore sight; "
          "the Pick Ladder on Gilly's card and its texts; no frames or garbage; save repair; the boosts; plain text): all checks passed")

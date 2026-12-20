# 1.9.0 the endless mine, steps 7 and 9 (notes/1.9.0/mine_v2_proposal.md sections 4.1 and 4.3, approved_v2.md): the Claim
# Journal and the welcome back card.
#   - the data: 14 places (the nine named layers, the five Deep themes) x three sets of 4 (Fossils, Relics, Lore; 2 common,
#     1 uncommon, 1 rare) = 168 curios, each with its own icon in curios.tga; a Wonder, a finish, a Curio Stand and three
#     kinds of sideways landmark (with a Lore page) a place; the art files and their sizes
#   - curios: about one a chunk (V7 balance: in 4 chunks of 5), fixed per cell by the seed (the same seed, the same curios; another seed, others), in plain
#     rock below the grass, never in a Wonder; found 75 / 20 / 5% common / uncommon / rare; a Relic beside ore where the
#     chunk has such a cell; the chunk cache forgets a chunk's curio when its table is used again
#   - digging one: into the Journal with who found it and where (no opening step, no timer), an event, a chat line; dug
#     again after a Fill it gives nothing; one the Journal has is an Old Curio in the Bag; a Deep from the second time round
#     gives its theme's curios in a finish (Gilded, Frosted, Ember), a page of their own
#   - full sets: the first a shelf in the Curio Cabinet, the second the place's Curio Stand (decor, set out), the third a
#     pick finish (worn, cycled with the star finishes); never TapCoins
#   - Wonders: one a layer, fixed by the seed, its cells plain rock near the mouth and outside every landmark; dig its last
#     cell and it is in the Journal and stands in the camp as decor
#   - the sideways landmarks every 512 columns: three kinds a place (the Deeps their theme's), the room as big as before,
#     the chest's Lore page the first time
#   - the Claim Log's plain lines; Old Curios and the display cases at the Mason's Bench
#   - the welcome back card after 7 or more server days away: where the cat is, the next pick and what is left, the set
#     nearest done; its buttons
#   - on screen: the sparkle on a lit curio, the readout's line, the Wonder's glint and its picture in the cells dug, the
#     flight into the Journal button, the Journal card's tabs (silhouettes and hints, "Collected X / Y", the cabinet, the
#     log), the Curio Cabinet on the surface, the Journal's decor in the Decor tab and the slots, the Pick Ladder's line;
#     the texts fit; no frames made and no garbage once built
#   - the curio rate a player meets (a tunnel bot that digs over to the sparkles in its light), save repair, the boosts,
#     plain player text
import os, re, struct

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def tga_size(name):
    with open(os.path.join(ROOT, "Art", "mine", name + ".tga"), "rb") as f:
        h = f.read(18)
    return struct.unpack("<HH", h[12:16])


def check(seed, load_addon):
    # the art: the files the screen draws from, at their sizes
    assert tga_size("curios") == (1024, 1024), tga_size("curios")
    assert tga_size("wonders") == (512, 512), tga_size("wonders")
    assert tga_size("old_curio") == (64, 64)
    assert tga_size("decor") == (256, 256) and tga_size("camp_build") == (512, 1024)
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local MN, U = T.MINE, T.UI.MINE
      local B, BLOCKS = MN.B, MN.BLOCKS
      local CH = MN.CHUNK
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local _out = {}
      local function say(kind, t) if t and t ~= "" then _out[#_out + 1] = kind .. "\t" .. t end end
      local printed = {}
      local print0 = T.Print
      T.Print = function(self, m, ...) printed[#printed + 1] = tostring(m); return print0(self, m, ...) end
      T.db.ui.testMode = true
      T:SetClass("MAGE")
      local DAY = 86400
      local srv = 1800000000
      GetServerTime = function() return srv end
      T.db.mine = MN.SaveDefaults(SEEDVAL)
      T:MineForget()
      local sv = T:MineState()
      local m = T:Miner()
      local s = T:ProfState()
      local function events(kind)
        local list, n = m:PopEvents()
        local out = {}
        for i = 1, n do if list[i].kind == kind then out[#out + 1] = { a = list[i].a, b = list[i].b, x = list[i].x, r = list[i].r, c = list[i].c } end end
        return out
      end
      local coins0 = T.db.coins

      ------------------------------------------------ 1. the data
      local P = MN.JOURNAL_PLACES
      ck(#P == 14, "14 places: " .. #P)
      local names, n = {}, 0
      for p = 1, #P do
        ck(#P[p].curios == 12, "12 curios a place: " .. p)
        if p <= MN.NAMED then ck(P[p].layer == p, "place " .. p .. " is layer " .. p) else ck(P[p].theme == p - MN.NAMED, "place " .. p .. " is theme " .. (p - MN.NAMED)) end
        for s2 = 1, 3 do for k = 1, 4 do
          local cur = MN.Curio(p, s2, k, 0)
          n = n + 1
          ck(not names[cur.name], "every curio has a name of its own: " .. cur.name)
          names[cur.name] = true
          ck(cur.icon == n - 1, "curio " .. n .. "'s icon is cell " .. (n - 1))
          ck(cur.rarity == (k <= 2 and "common" or k == 3 and "uncommon" or "rare"), "2 common, 1 uncommon, 1 rare a set")
          ck(cur.line and #cur.line > 10, "a line about it: " .. cur.name)
          say("cname", cur.name); say("cline", cur.line); say("hint", MN.CurioHint(p, s2, k, 0))
        end end
        ck(P[p].wonder and P[p].wonder[2] >= 3 and P[p].wonder[3] >= 2 and P[p].wonder[2] * P[p].wonder[3] >= 8, "a big Wonder a place")
        ck(#P[p].side == 3, "three kinds of sideways landmark a place")
        for i = 1, 3 do local lo = MN.LoreOf(p, i); say("lore", lo.title); say("lore", lo.text); say("lore", lo.name) end
        say("wonder", P[p].wonder[1]); say("wonder", P[p].wonder[4]); say("decor", P[p].decor); say("finish", P[p].finish[1])
      end
      ck(n == 168 and MN.CURIO_COUNT == 168, "168 curios: " .. n)
      ck(MN.JournalCount(sv) == 0, "a new Journal is empty")

      ------------------------------------------------ 2. where the curios lie (fixed by the seed)
      local world = m.claim.world
      local counts, sets, beside, relics, inW, total, none = { 0, 0, 0, 0 }, { 0, 0, 0 }, 0, 0, 0, 0, 0
      local firstOf = {}
      for cy = 0, 40 do for cx = -24, 23 do
        local i, s2, k = MN.ChunkCurio(world, cx, cy)
        total = total + 1
        if i < 0 then none = none + 1 else
          counts[k] = counts[k] + 1; sets[s2] = sets[s2] + 1
          local r, c = cy * CH + math.floor(i / CH), cx * CH + i % CH
          local d = BLOCKS[world:Base(r, c)]
          ck(r >= 1 and d.kind == "rock" and world:Base(r, c) ~= B.grass, "a curio lies in plain rock below the grass: " .. r .. "," .. c)
          local cs, cn = MN.CurioAt(world, r, c)
          ck(cs == s2 and cn == k, "the curio's cell says which curio it is: " .. r .. "," .. c)
          local c2 = (i % CH < CH - 1) and c + 1 or c - 1
          ck(MN.CurioAt(world, r, c2) == nil, "one curio a chunk: the cell beside it has none: " .. r .. "," .. c2)
          if MN.WonderAt(world, r, c) then inW = inW + 1 end
          if s2 == 2 then
            relics = relics + 1
            for _, dd in ipairs({ { -1, 0 }, { 1, 0 }, { 0, -1 }, { 0, 1 } }) do
              local x = BLOCKS[world:Base(r + dd[1], c + dd[2])]
              if x and (x.kind == "ore" or x.kind == "seam" or x.kind == "gem") then beside = beside + 1; break end
            end
          end
          firstOf[cy * 100 + cx] = i * 16 + s2 * 4 + k
        end
      end end
      local found = total - none
      -- (V7 balance) 4 chunks in 5 hold a curio (MN.CURIO_CHUNKS), so the bot digs one every 3 to 5 minutes
      ck(found >= total * (MN.CURIO_CHUNKS - 0.06) and found <= total * (MN.CURIO_CHUNKS + 0.06) and MN.CURIO_CHUNKS == 0.8,
        "about 4 chunks in 5 hold a curio: " .. found .. " of " .. total)
      ck(counts[1] + counts[2] >= found * 0.70 and counts[1] + counts[2] <= found * 0.80, "about 75% common: " .. (counts[1] + counts[2]) .. " of " .. found)
      ck(counts[3] >= found * 0.16 and counts[3] <= found * 0.24, "about 20% uncommon: " .. counts[3])
      ck(counts[4] >= found * 0.03 and counts[4] <= found * 0.075, "about 5% rare: " .. counts[4])
      for s2 = 1, 3 do ck(sets[s2] >= found * 0.28, "the three sets about alike: " .. sets[s2]) end
      ck(inW == 0, "no curio inside a Wonder: " .. inW)
      ck(beside >= relics * 0.6, "Relics are often found beside ore and seams: " .. beside .. " of " .. relics)
      _out[#_out + 1] = string.format("stat\tcurios: %d of %d chunks; common %d, uncommon %d, rare %d; Relics beside ore %d of %d", found, total, counts[1] + counts[2], counts[3], counts[4], beside, relics)
      -- the same seed, the same curios (a fresh world), and the chunk cache made again comes out the same
      local w2 = MN.NewWorld(sv.seed)
      local same = true
      for cy = 0, 40, 5 do for cx = -24, 23, 7 do
        local i, s2, k = MN.ChunkCurio(w2, cx, cy)
        if (i >= 0 and firstOf[cy * 100 + cx] ~= i * 16 + s2 * 4 + k) or (i < 0 and firstOf[cy * 100 + cx]) then same = false end
      end end
      ck(same, "the same seed gives the same curios")
      for k = 1, 700 do w2:Chunk(k, 3) end
      local kept = 0
      for cx = -24, 23 do
        local i0, a0, b0 = MN.ChunkCurio(w2, cx, 2)
        if (i0 >= 0 and firstOf[200 + cx] == i0 * 16 + a0 * 4 + b0) or (i0 < 0 and firstOf[200 + cx] == nil) then kept = kept + 1 end
      end
      ck(kept == 48, "a chunk built again keeps its curio (or none): " .. kept)
      local w3 = MN.NewWorld(sv.seed + 1)
      local diff = 0
      for cx = -24, 23 do local i = MN.ChunkCurio(w3, cx, 2); if firstOf[200 + cx] ~= nil and i >= 0 and (firstOf[200 + cx] - firstOf[200 + cx] % 16) / 16 ~= i then diff = diff + 1 end end
      ck(diff >= 20, "another seed, other curios: " .. diff)

      ------------------------------------------------ 3. digging one up
      local function curioIn(L, skip)
        for cy = math.floor(MN.Layer(L).top / CH), math.floor(MN.Layer(L).bottom / CH) do
          for cx = -12, 12 do
            local i, s2, k = MN.ChunkCurio(world, cx, cy)
            if i >= 0 then
              local r, c = cy * CH + math.floor(i / CH), cx * CH + i % CH
              if m.claim:LayerAt(r, c) == L and not m.claim:Dug(r, c) and not (skip and skip(s2, k, r, c)) then return r, c, s2, k end
            end
          end
        end
      end
      -- (1.9.1) the first curio dug is one with a second copy in the layer (the check below digs that copy): the first
      -- one met was sometimes a rare 3 or 4 of its set with no other copy in reach, and the test failed on that seed
      -- (249414454). Each world (from the seed) places its own curios, so the test picks one that has a pair.
      local function curioPair(L)
        local seen = {}
        for cy = math.floor(MN.Layer(L).top / CH), math.floor(MN.Layer(L).bottom / CH) do
          for cx = -40, 40 do
            local i, s2, k = MN.ChunkCurio(world, cx, cy)
            if i >= 0 then
              local r, c = cy * CH + math.floor(i / CH), cx * CH + i % CH
              if m.claim:LayerAt(r, c) == L and not m.claim:Dug(r, c) then
                local id = s2 * 8 + k
                if seen[id] then return seen[id][1], seen[id][2], s2, k end
                seen[id] = { r, c }
              end
            end
          end
        end
      end
      local cr, cc, cs, cn = curioPair(2)
      m:PopEvents(); printed = {}
      m:Break(cr, cc, m.claim:Cell(cr, cc))
      local key = MN.CurioKey(2, cs, cn, 0)
      local ev = events("curio")
      ck(#ev == 1 and ev[1].a == key and not ev[1].b, "a curio event: " .. tostring(ev[1] and ev[1].a))
      ck(sv.journal.found[key] ~= nil, "the curio is in the Journal")
      local who, row, L, day = MN.StampParts(sv.journal.found[key])
      ck(who == "Your Mage cat" and row == cr and L == 2 and day == 1, "who found it and where: " .. tostring(sv.journal.found[key]))
      say("found", MN.FoundLine(sv.journal.found[key]))
      local said = false
      for _, p2 in ipairs(printed) do if p2:find("Claim Journal: " .. MN.Curio(2, cs, cn, 0).name, 1, true) then said = true; say("chat", p2) end end
      ck(said, "a chat line names it: " .. tostring(printed[1]))
      ck(MN.JournalCount(sv) == 1, "1 of 168")
      -- filled and dug again: only its Dirt
      m.claim:SetItem(cr, cc, "d")
      m:Break(cr, cc, m.claim:Cell(cr, cc))
      ck(#events("curio") == 0, "a filled cell dug again gives no curio")
      -- the same curio from another cell: an Old Curio in the Bag
      local dr, dc
      for cy = 1, 40 do for cx = -40, 40 do
        if not dr then
          local i, s2, k = MN.ChunkCurio(world, cx, cy)
          if i >= 0 and s2 == cs and k == cn then
            local r, c = cy * CH + math.floor(i / CH), cx * CH + i % CH
            if m.claim:LayerAt(r, c) == 2 and (r ~= cr or c ~= cc) and not m.claim:Dug(r, c) then dr, dc = r, c end
          end
        end
      end end
      if dr then
        local old0 = s.mats.mn_oldcurio or 0
        m:Break(dr, dc, m.claim:Cell(dr, dc))
        local e2 = events("curio")
        ck(#e2 == 1 and e2[1].b == true and (s.mats.mn_oldcurio or 0) == old0 + 1 and sv.journal.dups == 1, "one the Journal has: an Old Curio in the Bag")
      else ck(false, "no second copy of the curio found to dig") end
      -- a Deep from the second time round: its theme's curios in a finish
      local p6, f6 = MN.JournalPlaceOf(MN.NAMED + 6)
      ck(p6 == 10 and f6 == 1 and MN.Curio(10, 1, 1, 1).name == "Gilded " .. MN.Curio(10, 1, 1, 0).name and MN.PageTitle(10, 1) == "Obsidian Deeps II, Gilded",
        "Deep 6 is the Obsidian Deeps II: Gilded curios, a page of their own")
      ck(MN.Curio(10, 1, 1, 2).name:find("^Frosted ") and MN.Curio(10, 1, 1, 3).name:find("^Ember ") and MN.Curio(10, 1, 1, 4).name:find("^Gilded .* II$"),
        "then Frosted, then Ember, then Gilded again with a numeral")
      ck(MN.Curio(10, 1, 1, 1).tint and MN.Curio(10, 1, 1, 1).icon == MN.Curio(10, 1, 1, 0).icon, "the same icon, tinted")
      ck(select(1, MN.JournalPlaceOf(MN.NAMED + 1)) == 10 and select(2, MN.JournalPlaceOf(MN.NAMED + 1)) == 0 and select(1, MN.JournalPlaceOf(MN.NAMED + 7)) == 11,
        "Deep 1 the Obsidian Deeps, Deep 7 the Crystal Hollows")

      ------------------------------------------------ 4. full sets: a shelf, a Curio Stand, a pick finish; never TapCoins
      local function finishSet(p, s2, f)
        for k = 1, 3 do sv.journal.found[MN.CurioKey(p, s2, k, f)] = "MAGE|10|2|1" end
        sv.journal.found[MN.CurioKey(p, s2, 4, f)] = nil
        -- the last piece dug as in play: a cell of that curio
        local fr, fc
        for cy = 1, 60 do for cx = -80, 80 do
          if not fr then
            local i, a, b = MN.ChunkCurio(world, cx, cy)
            if i >= 0 and a == s2 and b == 4 then
              local r, c = cy * CH + math.floor(i / CH), cx * CH + i % CH
              local pp, ff = MN.JournalPlaceOf(m.claim:LayerAt(r, c))
              if pp == p and ff == f and not m.claim:Dug(r, c) then fr, fc = r, c end
            end
          end
        end end
        if not fr then return false end
        m:Break(fr, fc, m.claim:Cell(fr, fc))
        return true
      end
      sv.journal.found = {}
      m:PopEvents()
      local slotsBefore = 0
      for i = 1, MN.SLOTS_MAX do if sv.slots[i] then slotsBefore = slotsBefore + 1 end end
      ck(finishSet(3, 2, 0), "a rare Relic of the Deadmines to dig")
      local js = events("jset")
      ck(#js == 1 and js[1].a == "3" and js[1].b == 2 and js[1].x == 1 and MN.PageDone(sv, 3, 0) == "2", "the first full set")
      local shelves = {}
      ck(MN.CabinetShelves(sv, shelves) == 1 and shelves[1] == "3", "a shelf in the Curio Cabinet")
      ck(finishSet(3, 1, 0), "a rare Fossil of the Deadmines to dig")
      ck(MN.PageDone(sv, 3, 0) == "21" and MN.DecorOwned(sv, "jd:3") == 1 and MN.DecorPlaced(sv, "jd:3") == 1, "the second: the Deadmines Curio Stand, set out")
      local jd = MN.DECOR_BY_KEY["jd:3"]
      ck(jd and jd.name == "Deadmines Curio Stand" and jd.max == 1 and jd.icon == MN.Curio(3, 2, 4, 0).icon, "the stand carries the place's rare Relic")
      ck(finishSet(3, 3, 0), "a rare Lore piece of the Deadmines to dig")
      ck(MN.PageDone(sv, 3, 0) == "213" and sv.finish == "j:3" and MN.WornFinish(sv) and MN.WornFinish(sv).name == "Tidewater", "the third: a pick finish, worn")
      ck(MN.CabinetShelves(sv, shelves) == 1, "still one shelf for the page")
      ck(T.db.coins == coins0, "never TapCoins: " .. tostring(T.db.coins) .. " " .. tostring(coins0))
      -- the finish cycles with the star finishes
      for i = 1, 8 do sv.stars[i] = 3 end
      sv.finish = nil
      local seen2 = {}
      for _ = 1, 4 do local f = T:MineNextFinish(); seen2[#seen2 + 1] = f and f.name or "none" end
      ck(seen2[1] == MN.Finish(1).name and seen2[2] == "Tidewater" and seen2[3] == "none" and seen2[4] == MN.Finish(1).name, "the finishes in turn: " .. table.concat(seen2, ", "))
      sv.stars = {}; sv.finish = "j:3"
      ck(MN.WornFinish(sv).name == "Tidewater", "a Journal finish needs no stars")
      MN.SaveRepair(sv)
      ck(sv.finish == "j:3" and MN.DecorOwned(sv, "jd:3") == 1, "repair keeps the Journal finish and the stand")
      sv.finish = "j:5"; MN.SaveRepair(sv)
      ck(sv.finish == nil, "a finish not unlocked goes")

      ------------------------------------------------ 5. Wonders
      for L = 1, 14 do
        local W = MN.Wonder(world, L)
        ck(W and W.n == W.w * W.h, "layer " .. L .. "'s Wonder lies whole in the rock: " .. tostring(W and W.n))
        ck(W and W.r >= MN.Layer(L).top + 6 and W.r + W.h - 1 <= MN.Layer(L).bottom - 6 and math.abs(W.c) <= MN.WONDER_COLS, "inside its layer, near the mouth: " .. L)
        local clear = true
        for k = 1, W.n do if MN.LandmarkAt(W.cr[k], W.cc[k]) or MN.ChestAt(W.cr[k], W.cc[k]) then clear = false end end
        ck(clear, "outside every landmark: " .. L)
        ck(MN.Wonder(MN.NewWorld(sv.seed), L).r == W.r and MN.Wonder(MN.NewWorld(sv.seed), L).c == W.c, "fixed by the seed: " .. L)
      end
      local W = MN.Wonder(world, 3)
      m:PopEvents()
      for k = 1, W.n - 1 do m:Break(W.cr[k], W.cc[k], m.claim:Cell(W.cr[k], W.cc[k])) end
      ck(#events("wonder") == 0 and not sv.journal.wonders[3], "not found until its last cell")
      m:Break(W.cr[W.n], W.cc[W.n], m.claim:Cell(W.cr[W.n], W.cc[W.n]))
      local we = events("wonder")
      ck(#we == 1 and we[1].a == 3 and sv.journal.wonders[3] and MN.DecorOwned(sv, "wd:3") == 1, "the last cell: the Sunken Ship's Bell in the Journal and the camp")
      ck(MN.DECOR_BY_KEY["wd:3"].name == "Sunken Ship's Bell" and MN.DECOR_BY_KEY["wd:3"].wonder == 3, "its decor")
      local nW, allW = MN.WonderCount(sv)
      ck(nW == 1 and allW == 9, "Wonders 1 of 9 (no Deep reached): " .. nW .. " / " .. allW)
      ck(MN.Wonder(world, MN.NAMED + 6).name == "Gilded Obsidian Wyrm Skull", "a Deep's Wonder takes its round's finish")

      ------------------------------------------------ 6. the sideways landmarks and their Lore pages
      for _, L in ipairs({ 2, 3, 9, MN.NAMED + 1, MN.NAMED + 7 }) do
        for band = 1, 6 do
          local lm = MN.SideLandmark(L, band)
          local h = MN.Hash("side", L, band)
          ck(lm.w == 10 + h % 5 and lm.h == 3, "the room is as big as before: " .. L .. " " .. band)
          local p = MN.JournalPlaceOf(L)
          ck(lm.lore and lm.lore.p == p and lm.name == P[p].side[lm.lore.i][1], "a kind of its place, with its Lore page: " .. L .. " " .. lm.name)
        end
      end
      local kinds = {}
      for band = 1, 12 do kinds[MN.SideLandmark(3, band).lore.i] = true end
      ck(kinds[1] and kinds[2] and kinds[3], "the three kinds turn up a few bands out")
      local lm = MN.SideLandmark(3, 1)
      m:PopEvents()
      local chr, chc = lm.r + lm.chest[1], lm.c + lm.chest[2]
      m:Break(chr, chc, m.claim:Cell(chr, chc))
      local le = events("lore")
      ck(#le == 1 and sv.journal.pages["3." .. lm.lore.i], "the chest holds its Lore page")
      for band = 2, 12 do
        local l2 = MN.SideLandmark(3, band)
        if l2.lore.i == lm.lore.i then
          m:Break(l2.r + l2.chest[1], l2.c + l2.chest[2], m.claim:Cell(l2.r + l2.chest[1], l2.c + l2.chest[2]))
          break
        end
      end
      ck(#events("lore") == 0, "the same kind again: no second page")
      ck(select(1, MN.LorePageCount(sv)) == 1 and select(2, MN.LorePageCount(sv)) == 42, "Lore pages 1 of 42")

      ------------------------------------------------ 7. the Claim Log
      local logText = table.concat(sv.journal.log, "\n")
      ck(logText:find("Sunken Ship's Bell", 1, true) and logText:find("Deadmines Relics are complete", 1, true) and logText:find("Lore page", 1, true), "the log tells the finds")
      -- (final review) the third set: "Lore pieces are complete", never "Lore are complete"
      do
        local said0, print0 = nil, T.Print
        T.Print = function(_, x) said0 = x end
        local n0 = #sv.journal.log
        local pk4 = MN.PageKey(4, nil)
        local done0, finish0 = sv.journal.done[pk4], sv.finish
        MN.SetComplete(T, sv, 4, 3, nil, nil)
        sv.journal.done[pk4], sv.finish = done0, finish0
        T.Print = print0
        local ll = MN.LogLine(sv.journal.log[#sv.journal.log])
        ck(#sv.journal.log == n0 + 1 and ll:find("Lore pieces are complete.", 1, true) and not ll:find("Lore are", 1, true)
          and said0 and said0:find("Lore pieces are complete.", 1, true), "the Lore set: " .. ll .. " / " .. tostring(said0))
        table.remove(sv.journal.log)
      end
      sv.reached[3] = nil
      m:Reach(3)
      ck(MN.LogLine(sv.journal.log[#sv.journal.log]) == "Day 1. Your Mage cat broke into the Flooded Deadmines.", "a new layer: " .. MN.LogLine(sv.journal.log[#sv.journal.log]))
      srv = srv + 46 * DAY
      T:TestBoost("minecampall")
      sv.up.pick = 1
      T:TestBoost("minecampnext")
      ck(MN.LogLine(sv.journal.log[#sv.journal.log]) == "Day 47. Your camp made the Miner's Pick.", "a pick made, on day 47: " .. MN.LogLine(sv.journal.log[#sv.journal.log]))
      for k = 1, 400 do MN.JournalLog(sv, "line " .. k) end
      ck(#sv.journal.log == MN.LOG_MAX and sv.journal.log[MN.LOG_MAX]:find("line 400", 1, true), "the last 300 lines")
      for _, e in ipairs(sv.journal.log) do say("log", MN.LogLine(e)) end

      ------------------------------------------------ 8. Old Curios and the display cases
      local oc = T.MAT_BY_KEY.mn_oldcurio
      ck(oc and oc.prof == "mine" and oc.source:find("Claim Journal", 1, true) and MN.SellSecs("mn_oldcurio") > 0 and MN.UseLine("mn_oldcurio"), "the Old Curio: a mine good with a use")
      local dc, gc = MN.DECOR_BY_KEY.display_case, MN.DECOR_BY_KEY.grand_case
      ck(dc and dc.cost.mn_oldcurio and dc.station == "mason" and gc and gc.cost.mn_oldcurio and gc.station == "mason", "two display cases at the Mason's Bench, made of Old Curios")
      say("decor", dc.name); say("decor", gc.name); say("use", MN.UseLine("mn_oldcurio"))

      ------------------------------------------------ 9. the welcome back card
      T.db.mine = MN.SaveDefaults(SEEDVAL); T:MineForget()
      sv = T:MineState(); m = T:Miner(); world = m.claim.world
      ck(not MN.WelcomeDue(sv), "the first time: no card")
      srv = srv + 6 * DAY
      ck(not MN.WelcomeDue(sv), "6 days away: no card")
      srv = srv + 7 * DAY
      ck(MN.WelcomeDue(sv) and not MN.WelcomeDue(sv), "7 days away: the card, once")
      T:TestBoost("minecampall")
      sv.up.pick = 12
      for L = 1, 13 do sv.reached[L] = true end
      local Lk = MN.NAMED + 4
      local tr = m.claim.world:Top(Lk, 3) + 10
      m.claim:SetDug(tr, 3, true); m.claim:SetDug(tr + 1, 3, true)
      m:Teleport(tr + 1, 3)
      sv.journal.found[MN.CurioKey(11, 1, 1, 0)] = "MAGE|470|11|1"
      local l1, l2, l3 = MN.WelcomeLines(T, sv, m)
      ck(l1 == string.format("Your Mage cat is in Deep 4 (the Earthen Halls), at row %s.", T.Commas(m.r)), "where the cat is: " .. l1)
      ck(l2 and l2:find("^Next: the Rift Pick%. [%d,]+ Elemental Bars to go%.$"), "the next pick and what is left: " .. tostring(l2))
      ck(l3 == "3 Fossils left in the Crystal Hollows set.", "the set nearest done: " .. tostring(l3))
      say("welcome", l1); say("welcome", l2); say("welcome", l3)
      sv.journal.found = {}
      local _, _, l3b = MN.WelcomeLines(T, sv, m)
      say("welcome", l3b)
      m:Teleport(-1, 0)
      local l1b = MN.WelcomeLines(T, sv, m)
      ck(l1b == "Your Mage cat is at the camp by the mine mouth.", l1b)

      ------------------------------------------------ 10. on screen
      T.db.mine = MN.SaveDefaults(SEEDVAL); T:MineForget()
      sv = T:MineState(); m = T:Miner(); world = m.claim.world; s = T:ProfState()
      T:OpenMine()
      local v = U.v
      local function frame(e) _clock = _clock + e; v.scripts.OnUpdate(v, e) end
      for _ = 1, 3 do frame(0.05) end
      ck(v.jBtn and v.jBtn:IsShown(), "the Journal button on the haul bar")
      -- a curio next to the cat sparkles in its light, and the readout tells it
      -- (1.9.1) the cat stands beside it in the same layer: the layers' border is not a straight row, and a cat standing
      -- in the Topsoil beside a Copper Seams curio opened the Journal on the Topsoil's page (seeds 1663395378, 976635408)
      local function standBy(r, c)
        for _, d in ipairs({ { 0, -1 }, { 0, 1 }, { -1, 0 }, { 1, 0 } }) do
          local r2, c2 = r + d[1], c + d[2]
          if MN.Solid(m.claim:Cell(r2 + 1, c2)) and not MN.CurioAt(world, r2, c2) and m.claim:Cell(r2, c2) ~= B.chest
            and m.claim:LayerAt(r2, c2) == 2 then return r2, c2 end
        end
      end
      cr, cc = curioIn(2, function(a, b, r, c) return not standBy(r, c) end)
      local sr, sc = standBy(cr, cc)
      ck(sr, "a curio in the Copper Seams with room beside it")
      sr, sc = sr or cr, sc or (cc - 1)
      m.claim:SetDug(sr, sc, true)
      m:Teleport(sr, sc)
      v.dirty = true
      for _ = 1, 4 do frame(0.05) end
      local spark
      for k = 1, v.nSpark do if v.jSpark[k]:IsShown() then spark = true end end
      ck(v.nSpark >= 1 and spark, "a lit curio sparkles: " .. tostring(v.nSpark))
      local ro = U.Readout(m, cr, cc, true)
      ck(ro:find("Something is buried in this rock.", 1, true), "the readout: " .. ro)
      say("readout", ro)
      ck(not U.Readout(m, cr, cc, false):find("buried", 1, true), "out of the light: nothing told")
      -- dig it: it flies into the Journal button and lands there
      m:Break(cr, cc, m.claim:Cell(cr, cc))
      frame(0.05)
      local flying
      for _, f in ipairs(v.fly) do if f.on and f.journal then flying = f end end
      ck(flying and flying.x1 == v.jX and flying.y1 == v.jY, "the curio flies to the Journal button")
      local bumped = false
      for _ = 1, 30 do frame(0.05); if (v.jBump or 0) > 0 then bumped = true end end
      ck(bumped and not (flying and flying.on), "it lands in the Journal (the button bumps)")
      v.dirty = true; frame(0.05)
      local still = false
      for k = 1, v.nSpark do
        local t = v.jSpark[k]
        if t:IsShown() then
          local _, _, _, x, y = t:GetPoint(1)
          local j, i = (cr - v.baseR), (cc - v.baseC)
          if x == i * U.CELL and y == -j * U.CELL then still = true end
        end
      end
      ck(not still, "a dug curio sparkles no more")
      -- the Journal card
      ck(T:TestBoost("minejournalopen") and v.journalShown, "boost: open the Claim Journal")
      local J = v.journal
      ck(J.head:GetText() == MN.PageTitle(2, 0), "it opens on this layer's page: " .. tostring(J.head:GetText()))
      local _, cs2, cn2 = MN.CurioOfKey(next(sv.journal.found))
      local cell = J.sets[cs2].cells[cn2]
      ck(not cell.q:IsShown() and cell.cur:IsShown(), "the found curio shows")
      local other = J.sets[cs2 % 3 + 1].cells[1]
      ck(other.q:IsShown(), "a curio not found yet: a silhouette")
      ck(J.count:GetText():find("Collected", 1, true) and J.count:GetText():find("1 / 12", 1, true), "Collected X / Y: " .. tostring(J.count:GetText()))
      say("jsub", J.sub:GetText()); say("jhead", J.head:GetText()); say("jcount", J.count:GetText())
      for s2 = 1, 3 do say("jtitle", J.sets[s2].title:GetText()); say("jnote", J.sets[s2].note:GetText()); for k = 1, 4 do say("jname", J.sets[s2].names[k]:GetText()) end end
      GameTooltip = GameTooltip or CreateFrame("GameTooltip", "GameTooltip", UIParent, "GameTooltipTemplate")
      U.JournalCellTip(cell); U.JournalCellTip(other)
      -- every page, every tab
      for p = 1, 14 do
        J.page.curios = p - 1; U.RefreshJournal()
        say("jhead", J.head:GetText())
        for s2 = 1, 3 do say("jnote", J.sets[s2].note:GetText()); for k = 1, 4 do say("jname", J.sets[s2].names[k]:GetText()) end end
      end
      ck(J.next:IsShown() and J.page.curios == 13, "the last page")
      for _, t in ipairs(U.JOURNAL_TABS) do
        U.JournalTab(t.key)
        say("jhead", J.head:GetText()); say("jcount", J.count:GetText()); say("jempty", J.empty:IsShown() and J.empty:GetText() or "")
        for pg = 0, 7 do
          J.page[t.key] = pg; U.RefreshJournal()
          for _, w in ipairs(J.wonders) do if w.name:IsShown() then say("wname", w.name:GetText()); say("wline", w.line:GetText()) end end
          for _, w in ipairs(J.pages) do if w.name:IsShown() then say("pname", w.name:GetText()); say("pline", w.line:GetText()) end end
        end
      end
      U.JournalTab("log")
      ck(J.log[1]:IsShown() and J.log[1]:GetText():find("^Day 1%. "), "the Claim Log's lines, newest first: " .. tostring(J.log[1]:GetText()))
      U.CloseJournal()
      ck(not v.journalShown, "closed")
      -- the Curio Cabinet on the surface, once a set is full
      ck(not U.CabinetShown(sv), "no cabinet before a full set")
      m:Teleport(math.max(1, m.r), m.c)
      ck(T:TestBoost("minecurioset") and U.CabinetShown(sv), "boost: a full set, and the cabinet stands")
      m:Teleport(-1, -20)
      v.dirty = true
      for _ = 1, 8 do frame(0.05) end
      ck(v.campSurf.cabinet:IsShown(), "the Curio Cabinet on the surface")
      local cro = U.CampReadout(-1, U.CABINET_COL)
      ck(cro and cro:find("Curio Cabinet", 1, true), "its readout: " .. tostring(cro))
      say("readout", cro)
      ck(U.CampClick(-1, U.CABINET_COL, "left") and v.journalShown and J.tab == "cabinet" and J.shelves[1].name:IsShown(), "a click opens its shelves")
      say("shelf", J.shelves[1].name:GetText()); say("shelf", J.shelves[1].line:GetText())
      U.CloseJournal()
      -- the Journal's decor in the Decor tab, set out with Place
      sv.decor["wd:2"] = 1
      U.OpenCamp("decor")
      v.camp.page.decor = 99; U.RefreshCamp()   -- (the Journal's pieces come after the ones made at stations)
      local row
      for _, r2 in ipairs(v.camp.rows) do if r2:IsShown() and r2.entry and r2.entry.kind == "jdecor" then row = r2 end end
      ck(row and row.btnB:IsShown() and row.btnB:GetText() == "Place", "the Wonder's row in the Decor tab, with Place")
      if row then
        say("decorrow", row.name:GetText()); say("decorrow", row.sub:GetText())
        U.CampButton(row, "b")
        ck(MN.DecorPlaced(sv, "wd:2") == 1, "Place sets it out")
      end
      U.CloseCamp()
      v.dirty = true; frame(0.05)
      -- the Pick Ladder's Journal line
      -- (1.9.1) on Gilly's card: the cat goes up first, behind the fade
      U.OpenLadder()
      for _ = 1, 14 do frame(0.05) end
      local L2 = v.gilly.ladder
      ck(L2.jOpen and L2.jOpen:IsShown() and L2.journal.note:GetText():find("curios", 1, true), "the Pick Ladder's Journal line")
      say("lline", L2.journalLine:GetText()); say("lnote", L2.journal.note:GetText())
      L2.jOpen.scripts.OnClick(L2.jOpen)
      ck(v.journalShown and not v.gillyShown, "its button opens the Journal")
      U.CloseJournal()
      -- a Wonder's cells glint in the light, and its picture shows in the cells dug
      ck(T:TestBoost("minewonderto"), "boost: to this layer's Wonder")
      v.dirty = true
      for _ = 1, 4 do frame(0.05) end
      ck(v.nGlint >= 1, "a Wonder's cells glint gold in the light: " .. v.nGlint)
      local W2 = MN.Wonder(world, m.claim:LayerAt(m.r, m.c))
      m:Break(W2.cr[1], W2.cc[1], m.claim:Cell(W2.cr[1], W2.cc[1]))
      v.dirty = true
      for _ = 1, 3 do frame(0.05) end
      ck(v.nWonder >= 1, "the Wonder's picture in the cell dug out of it")
      ck(U.Readout(m, W2.cr[2], W2.cc[2], true):find(U.BURIED_WONDER, 1, true), "the readout on its cells")
      -- the welcome back card on opening after 7 days away
      v:Close()
      srv = srv + 8 * DAY
      T:OpenMine(); frame(0.05)
      ck(v.welcomeShown and v.welcome.frame:IsShown(), "after 8 days away: the welcome back card")
      for k = 1, 3 do say("welcome", v.welcome.lines[k]:GetText()) end
      v.welcome.ladder.scripts.OnClick(v.welcome.ladder)
      for _ = 1, 14 do frame(0.05) end
      ck(not v.welcomeShown and v.gillyShown and v.gilly.tab == "pick", "Open the Pick Ladder: Gilly's Your pick page")
      U.CloseGilly()
      v:Close()
      srv = srv + 3 * DAY
      T:OpenMine(); frame(0.05)
      ck(not v.welcomeShown, "3 days later: no card")
      ck(T:TestBoost("minewelcomenow") and v.welcomeShown, "boost: the card now")
      v.welcome.face.scripts.OnClick(v.welcome.face)
      ck(not v.welcomeShown, "Back to the face closes it")
      -- (1.9.1) the trip back behind its fade
      for _ = 1, 14 do frame(0.05) end
      ck(not v.tripPhase, "and the fade is done")
      -- (review) one card at a time: the Journal, the camp, the Map and the welcome back card each close the others
      do
        local function only(which)
          local want = { journal = v.journalShown, camp = v.campShown, map = v.mapShown, welcome = v.welcomeShown }
          local shown = { journal = v.journal.frame:IsShown(), camp = v.camp.frame:IsShown(), map = v.map.frame:IsShown(), welcome = v.welcome.frame:IsShown() }
          local ok = true
          for k, on in pairs(want) do if (on and true or false) ~= (k == which) or (shown[k] and true or false) ~= (k == which) then ok = false end end
          return ok
        end
        U.OpenJournal(); ck(only("journal"), "the Journal alone")
        U.OpenCamp(); ck(only("camp"), "Go to camp over the Journal: the camp alone")
        U.OpenJournal(); U.OpenMap(); ck(only("map"), "the Map over the Journal: the Map alone")
        U.OpenJournal(); ck(only("journal"), "the Journal over the Map: the Journal alone")
        U.ShowWelcome(); ck(only("welcome"), "the welcome back card: alone")
        U.OpenJournal(); ck(only("journal"), "the Journal from the haul bar over the card: the Journal alone")
        U.ShowWelcome(); U.OpenCamp(); ck(only("camp"), "Go to camp over the card: the camp alone")
        U.ShowWelcome(); U.OpenMap(); ck(only("map"), "the Map over the card: the Map alone")
        U.CloseMap()
        -- while the card is up the playfield under it takes no click and shows no readout
        U.ShowWelcome()
        ck(not U.Press("left") and not v.pressed, "no click on the playfield under the card")
        U.UpdateHover(true)
        ck(not v.hoverOn, "no readout under the card")
        U.WelcomeButton("close")
        ck(only(nil), "every card closed")
      end
      -- (review) a Journal finish is drawn on the pick, and each one in turn (the third full set's reward)
      do
        sv.stars = {}; sv.finish = 0
        sv.journal.done["3"] = "213"; sv.journal.done["10.1"] = "213"
        local seen3 = {}
        for _ = 1, 3 do
          U.LadderFinish(); U.CloseCamp()
          for _ = 1, 2 do frame(0.05) end
          local w = v.finWorn
          seen3[#seen3 + 1] = w and w.name or "none"
          ck((w ~= nil) == (v.finEdge ~= nil and v.finEdge:IsShown()), "the pick's edge shows with a finish and goes without one")
          ck(w == MN.WornFinish(sv), "the pick wears the finish chosen: " .. tostring(w and w.name))
        end
        ck(seen3[1] == "Tidewater" and seen3[2] == "Gilded Obsidian Sheen" and seen3[3] == "none", "the Journal finishes on the pick in turn: " .. table.concat(seen3, ", "))
        local a, b = MN.JournalFinishDef("j:10"), MN.JournalFinishDef("j:10.1")
        ck(a.head[1] ~= b.head[1] or a.head[2] ~= b.head[2] or a.head[3] ~= b.head[3], "a Gilded page's finish takes the round's tint")
        ck(a.edge[1] ~= b.edge[1] or a.edge[2] ~= b.edge[2] or a.edge[3] ~= b.edge[3], "its edge too")
        sv.journal.done["3"] = nil; sv.journal.done["10.1"] = nil; sv.finish = nil
      end
      -- no frames made, no garbage, with sparkles and glints in view
      do
        local Lh = m.claim:LayerAt(m.r, m.c)
        for _ = 1, 10 do frame(0.05) end
        U.OpenJournal(); for _, t in ipairs(U.JOURNAL_TABS) do U.JournalTab(t.key) end; U.CloseJournal()
        U.ShowWelcome(); U.WelcomeButton("close")
        local n0 = #_frames
        for _ = 1, 3 do U.OpenJournal(); U.JournalTab("curios"); U.JournalScroll(1); U.CloseJournal(); U.ShowWelcome(); U.WelcomeButton("close") end
        T.mineCampRev = (T.mineCampRev or 0) + 1
        for _ = 1, 20 do frame(0.05) end
        ck(#_frames == n0, "the Journal, the card and the sparkles make no frames once built: " .. (#_frames - n0))
        collectgarbage("collect")
        local kb0 = collectgarbage("count")
        for _ = 1, 100 do frame(0.033) end
        local kb1 = collectgarbage("count")
        ck(kb1 - kb0 < 0.5, string.format("a standing cat with sparkles and glints in view makes no garbage: %.2f KB", kb1 - kb0))
      end
      v:Close()

      ------------------------------------------------ 11. the curio rate a player meets: a tunnel that digs over to the sparkles in its light
      do
        T.db.mine = MN.SaveDefaults(SEEDVAL); T:MineForget()
        local m2 = T:Miner()
        local cl2 = m2.claim
        local w4 = cl2.world
        local blocks, got = 0, 0
        local row = 36
        -- the light a new player's cat carries (the Old Kobold Pick's lamp, rank 0)
        local lr = m2:LightRadius()
        ck(lr == MN.N.LIGHT[1], "a new player's light: " .. lr)
        local function dig(r, c) if MN.Diggable(cl2:Cell(r, c)) and not cl2:Dug(r, c) then m2:Break(r, c, cl2:Cell(r, c)); blocks = blocks + 1 end end
        m2:PopEvents()
        for c = -2400, 2400 do
          dig(row, c)
          -- the sparkles in the light: dig over to each
          for dr = -lr, lr do
            for dc = -lr, lr do
              local r, cc2 = row + dr, c + dc
              if dr * dr + dc * dc <= lr * lr and not cl2:Dug(r, cc2) and MN.CurioAt(w4, r, cc2) then
                local step = dr > 0 and 1 or -1
                for rr = row + step, r, step do if rr ~= row then dig(rr, c) end end
                for x = c, cc2, (cc2 >= c and 1 or -1) do dig(r, x) end
              end
            end
          end
          if c % 200 == 0 then m2:PopEvents() end
        end
        m2:PopEvents()
        got = select(1, MN.JournalCount(m2.sv)) + m2.sv.journal.dups
        -- (V7 review) held to the tuned rate in the tunnel's own unit, blocks dug a curio: with 4 chunks in 5
        -- (MN.CURIO_CHUNKS 0.8) a 4,801-cell tunnel finds one every 39 to 51 blocks on seeds 1 to 20 (45 on all of
        -- them), with one in every chunk 37 (at most 39), with 3 in 5 about 60. The bot, which also digs over to ore,
        -- walks, climbs and goes to camp, finds one every 3.1 to 3.5 minutes after the Shadowforge Pick (the typical
        -- player) and every 2.4 to 3.1 (the careful bot), the proposal's 3 to 5 (notes/1.9.0/mine.md, the balance pass)
        local per = blocks / math.max(1, got)
        _out[#_out + 1] = string.format("stat\ta tunnel of 4,801 cells with detours to the sparkles in a light of %d: %d blocks, %d curios, one every %.1f blocks", lr, blocks, got, per)
        ck(per >= 36 and per <= 58, string.format("a curio every 36 to 58 blocks of a tunnel (the tuned 4 chunks in 5): one every %.1f", per))
      end

      ------------------------------------------------ 12. save repair
      sv = T:MineState()
      sv.journal = { found = { ["1.1.1"] = "MAGE|5|1|1", ["99.1.1"] = "MAGE|5|1|1", ["2.1.1"] = 7, ["1.1.1.2"] = "MAGE|5|1|1" },
        wonders = { [3] = "MAGE|80|3|2", [0] = "x", ["a"] = "MAGE|1|1|1" }, pages = { ["3.1"] = "MAGE|1|3|1", ["3.9"] = "MAGE|1|3|1" },
        done = { ["3"] = "21", ["4"] = "11", ["99"] = "1", ["10.1"] = "3" }, log = { "4|a line", 7, "x" }, dups = "n", day0 = "q", seen = 0 / 0 }
      MN.SaveRepair(sv)
      local J2 = sv.journal
      ck(J2.found["1.1.1"] and not J2.found["99.1.1"] and not J2.found["2.1.1"] and not J2.found["1.1.1.2"], "repair: the curios")
      ck(J2.wonders[3] and not J2.wonders[0] and not J2.wonders.a and J2.pages["3.1"] and not J2.pages["3.9"], "repair: the Wonders and pages")
      ck(J2.done["3"] == "21" and not J2.done["4"] and not J2.done["99"] and J2.done["10.1"] == "3", "repair: the full sets")
      ck(#J2.log == 1 and J2.dups == 0 and type(J2.day0) == "number" and J2.seen == nil, "repair: the log and the numbers")
      sv.journal = nil; MN.SaveRepair(sv)
      ck(type(sv.journal) == "table" and type(sv.journal.found) == "table", "a save from before the Journal gets one")

      ------------------------------------------------ 13. the boosts
      T.db.mine = MN.SaveDefaults(SEEDVAL); T:MineForget()
      sv = T:MineState(); m = T:Miner()
      m:Teleport(30, 0)
      ck(T:TestBoost("minecurio") and MN.JournalCount(sv) + sv.journal.dups == 1, "boost: dig up the nearest curio")
      ck(T:TestBoost("minecurioset") and #MN.PageDone(sv, 2, 0) == 1, "boost: a full set of this layer")
      ck(T:TestBoost("minewonder") and sv.journal.wonders[2], "boost: this layer's Wonder")
      ck(T:TestBoost("minelore") and select(1, MN.LorePageCount(sv)) == 42, "boost: every Lore page")
      ck(T:TestBoost("minejournalall") and MN.JournalCount(sv) == 168 and sv.finish ~= nil, "boost: every curio, every reward")
      ck(T:TestBoost("minewelcome") and MN.WelcomeDue(sv), "boost: the card on the next opening")
      ck(T:TestBoost("minejournalreset") and MN.JournalCount(sv) == 0 and next(sv.journal.wonders) == nil and sv.finish == nil
        and MN.DecorOwned(sv, "jd:2") == 0, "boost: the Journal reset")
      T.Print = print0
      if #fails > 0 then return table.concat(fails, "\n") end
      return "ok\n" .. table.concat(_out, "\n")
    '''.replace("SEEDVAL", str(seed * 13 + 7)))
    assert r.startswith("ok\n"), "mine journal:\n" + str(r)
    import importlib, sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    est_width = importlib.import_module("test_harness").est_width
    rows = [ln.split("\t", 1) for ln in r.split("\n")[1:]]
    seen = set()
    small = 10 / 12
    for kind, t in rows:
        seen.add(kind)
        if kind == "stat":
            print("  " + t)
            continue
        for bad in ("!", "—", "Too hard", "test mode", "Test mode"):
            assert bad not in t, "plain player text: %r" % t
        low = t.lower()
        for w in ("timer", "energy", "stamina", "geode", "mini-game", "hazard"):
            assert w not in low, "no %s in the player text: %r" % (w, t)
        if kind == "jsub":
            assert est_width(t) * small <= 420, "the Journal's top line fits 420 px: %r" % t
        elif kind == "jhead":
            assert est_width(t) <= 280, "a Journal page title fits 280 px: %r" % t
        elif kind == "jnote":
            assert est_width(t) * small <= 310, "a set's note fits 310 px: %r is about %.0f" % (t, est_width(t) * small)
        elif kind == "jname":
            assert est_width(t) * small <= 244, "a curio's name fits beside its cells: %r is about %.0f" % (t, est_width(t) * small)
        elif kind == "cname":
            assert est_width(t) * small <= 244, "a curio's name fits beside its cells: %r is about %.0f" % (t, est_width(t) * small)
        elif kind == "wname":
            assert est_width(t) <= 186, "a Wonder's name fits 186 px: %r is about %.0f" % (t, est_width(t))
        elif kind == "wline":
            assert est_width(t) * small <= 186 * 4, "a Wonder's line fits four lines: %r" % t
        elif kind == "pname":
            assert est_width(t) <= 452, "a Lore page's title fits: %r" % t
        elif kind == "pline":
            assert est_width(t) * small <= 452 * 3, "a Lore page's text fits three lines: %r" % t
        elif kind == "welcome":
            assert est_width(t) <= 412 * 2, "a welcome back line fits two lines: %r is about %.0f" % (t, est_width(t))
        elif kind == "lline":
            assert est_width(t) * small <= 376, "the Pick Ladder's Journal line fits 376 px: %r" % t
        elif kind == "log":
            assert est_width(t) * small <= 504 or t.startswith("Day") and "line " in t, "a Claim Log line fits 504 px: %r is about %.0f" % (t, est_width(t) * small)
        elif kind == "shelf":
            assert est_width(t) * small <= 298 or est_width(t) <= 298, "a shelf's text fits: %r" % t
    assert {"cname", "hint", "lore", "found", "chat", "readout", "jsub", "jhead", "jcount", "jnote", "jname", "welcome", "lline", "log", "wname", "pname"} <= seen, seen
    # (final review) the welcome back card's lines each sit under the one before (line 1 often wraps), and three lines
    # of two rows each (about 14 px a row) fit above the buttons
    uj = open(os.path.join(ROOT, "UI_MineJournal.lua"), encoding="utf-8").read()
    assert 'fs:SetPoint("TOPLEFT", W.lines[k - 1], "BOTTOMLEFT", 0, -6)' in uj, "the welcome back lines are anchored under each other"
    hm = re.search(r'f:SetSize\(440, (\d+)\); f:SetPoint\("CENTER", v.field', uj)
    assert hm and 14 + 3 * 28 + 2 * 6 <= int(hm.group(1)) - 12 - 22 - 4, "the welcome back card is tall enough for six rows"
    # player text in the Journal's files: no exclamation marks, no em dashes, test mode never named, no removed feature
    for name in ("MineJournal.lua", "MineJournalData.lua", "UI_MineJournal.lua"):
        text = open(os.path.join(ROOT, name), encoding="utf-8").read()
        assert "—" not in text, name + " has an em dash"
        for s in re.findall(r'"((?:[^"\\]|\\.)*)"', text):
            assert "!" not in s, name + ": exclamation mark in " + s
            low = s.lower()
            assert "test mode" not in low and "too hard" not in low, name + ": " + s
            for w in ("geode", "stamina", "energy", "mini-game", "timer", "hazard"):
                assert w not in low, name + ": " + w + " in " + s
    print("mine journal section (168 curios in 14 places, three sets of 4, their icons; in 4 chunks of 5, fixed by the seed, 75/20/5%; "
          "dug into the Journal with who and where, Old Curios, the finish pages; full sets: a shelf, a Curio Stand, a pick finish, "
          "never TapCoins; Wonders; the sideways landmarks' Lore pages; the Claim Log; the welcome back card; on screen: the sparkle, "
          "the readout, the flight, the Journal's tabs, the cabinet, the decor, the Pick Ladder's line; the curio rate; no frames "
          "or garbage; save repair; the boosts; plain text): all checks passed")

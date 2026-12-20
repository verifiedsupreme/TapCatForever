# 1.9.1 the mine redesign, M7 (MineClimb.lua, UI_MineClimb.lua; notes/1.9.1/mine_redesign.md): ladders made by the cat's own
# crafting profession.
#   - the kinds: Tailoring (Mage, Priest, Warlock) the Rope Ladder from Linen Cloth, Leatherworking (Rogue, Druid, Hunter,
#     Shaman) the Rawhide Ladder from Light Leather, Blacksmithing (Warrior, Paladin) the Copper-Rung Ladder from the
#     profession's Copper Ore (not the mine's dug Copper Ore); the families as Professions.lua has them
#   - every cat starts with 50, each its own; hanging one takes one, climbing takes one a cell, picking one up gives it back
#     to the cat in the mine
#   - out of ladders: the cat makes 25 from 5 material by itself (fewer from less), the screen floats it; with none of
#     either a ladder can't go up and the climb stops where it is, and Go up still takes the cat to the top (no path)
#   - Gilly trades 5 for 20 Dirt; Make 25 on her Sell page
#   - the save: counts per cat, kept over a reload; a 1.9.0 save gives every cat it has 50 plus one per ladder hung
#     (tools/tests/fixtures/mine_190_save.lua: 27 hung) and has played (a trade), any other 50; a broken stock table is repaired
#   - on screen: the cells draw the cat's own ladder (ladders.tga), the tool row shows the count (never "free") and the
#     ladder, its tooltip, the floats, the hint line, Gilly's strip; the material's tooltip names the ladders; plain text
#   - the boosts; the art: ladders.tga, three ladders that stack without a seam
import os, re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def plain(t):
    return "!" not in t and "\u2014" not in t and "\u2013" not in t


def check(seed, load_addon):
    from PIL import Image
    im = Image.open(os.path.join(ROOT, "Art", "mine", "ladders.tga")).convert("RGBA")
    assert im.size == (256, 64), "ladders.tga is 4 cells of 64 px"
    for i in range(3):
        cell = im.crop((i * 64, 0, i * 64 + 64, 64))
        assert cell.split()[3].getextrema()[1] > 200, "ladder %d is drawn" % i
        top = [cell.getpixel((x, 0))[3] for x in range(64)]
        bot = [cell.getpixel((x, 63))[3] for x in range(64)]
        assert sum(1 for a in top if a > 128) >= 8 and sum(1 for a in bot if a > 128) >= 8, "ladder %d runs off its top and bottom" % i
        assert sum(abs(a - b) for a, b in zip(top, bot)) < 64 * 60, "ladder %d stacks without a seam" % i
    assert im.crop((192, 0, 256, 64)).getbbox() is None, "the fourth cell is empty"

    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local MN, U = T.MINE, T.UI.MINE
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local texts = {}
      local function say(t) if t and t ~= "" then texts[#texts + 1] = t end end
      T.db.ui.testMode = true
      T:SetClass("MAGE")
      T.db.mine = MN.SaveDefaults(SEEDVAL)
      T:MineForget()
      local sv = T:MineState()
      -- (no first-time cards or hints over the screen)
      T:TestBoost("minefirstdone")
      sv.tips = { dig = true, hold = true, vein = true, climb = true, lamp = true, chest = true, bag = true, gilly = true, how = true }
      local m = T:Miner()
      local cl = m.claim
      local function mats() return T:ProfState().mats end
      local function dig(r, c) if MN.Diggable(cl:Cell(r, c)) then cl:SetDug(r, c, true); cl:SetItem(r, c, nil) end end
      local function events()
        local list, n = m:PopEvents()
        local out = {}
        for i = 1, n do out[list[i].kind] = list[i] end
        return out
      end

      ------------------------------------------------ 1. the kinds, by the real families
      local want = { MAGE = { "Rope Ladder", "linen", "Linen Cloth", "Tailoring" }, PRIEST = { "Rope Ladder", "linen" },
                     WARLOCK = { "Rope Ladder", "linen" }, ROGUE = { "Rawhide Ladder", "lightleather", "Light Leather", "Leatherworking" },
                     DRUID = { "Rawhide Ladder", "lightleather" }, HUNTER = { "Rawhide Ladder", "lightleather" },
                     SHAMAN = { "Rawhide Ladder", "lightleather" }, WARRIOR = { "Copper-Rung Ladder", "copper", "Copper Ore", "Blacksmithing" },
                     PALADIN = { "Copper-Rung Ladder", "copper" } }
      for cls, w in pairs(want) do
        local k = MN.LadderKind(T, cls)
        ck(k.name == w[1] and k.mat == w[2], cls .. " makes the " .. w[1] .. " from " .. w[2] .. ": " .. k.name .. " " .. k.mat)
        if w[3] then ck(k.matName == w[3] and k.craft == w[4], cls .. ": " .. k.matName .. " by " .. k.craft) end
        local fam = T:MainProf(cls)
        ck(T.FAMILIES[fam].ops[1][2] == k.mat and T.MAT_BY_KEY[k.mat], cls .. "'s ladder material is its family's first spot's")
        ck(k.mat ~= "mn_copper", "the profession's Copper Ore, never the mine's dug one")
      end
      ck(MN.LADDER_KINDS.cloth.cell == 0 and MN.LADDER_KINDS.skinning.cell == 1 and MN.LADDER_KINDS.mining.cell == 2, "the cells of ladders.tga")

      ------------------------------------------------ 2. 50 each, taken and given back
      ck(T:MineLadders() == 50 and T:MineLadders("WARRIOR") == 50 and T:MineLadders("DRUID") == 50, "every cat starts with 50")
      for r = 0, 12 do dig(r, 4) end
      for c = 5, 9 do dig(12, c) end
      m:Teleport(12, 6)
      local p = m:Place("ladder", 12, 7)
      local e = events()
      ck(p and cl:Ladder(12, 7) and T:MineLadders() == 49 and e.place, "a ladder hung takes one: " .. T:MineLadders())
      ck(m:PickUp(12, 7) and not cl:Ladder(12, 7) and T:MineLadders() == 50, "picked up, it comes back")
      m:Place("ladder", 12, 7)
      T:SetClass("WARRIOR"); T:MineForget(); m = T:Miner(); cl = m.claim
      m:Teleport(12, 6)
      ck(m:PickUp(12, 7) and T:MineLadders("WARRIOR") == 51 and T:MineLadders("MAGE") == 49, "picked up by another cat: back to the cat in the mine")
      T:SetClass("MAGE"); T:MineForget(); m = T:Miner(); cl = m.claim
      T:MineLadderAdd(1)
      ck(T:MineLadders() == 50, "each cat its own")

      ------------------------------------------------ 3. climbing takes one a cell; out: made by itself, or stops
      -- (M8 review) a column solid from the grass down to row 11: a natural open cell in it stops a held climb (seed 277415450
      -- has an open cave at rows 5 and 6 of column 20), as the later climbs here already choose
      local C = 20
      local function solidUp(cc)
        for rr = 1, 11 do if not MN.Diggable(cl:Cell(rr, cc)) then return false end end
        return MN.Solid(cl:Cell(13, cc))
      end
      while not solidUp(C) do C = C + 1 end
      dig(12, C)
      for c = 7, C do dig(12, c) end
      m:Teleport(12, C)
      local function climb(sec)
        m:Press(11, C, "left")
        for _ = 1, math.floor(sec / 0.02) do m:Step(0.02) end
        m:Release()
        for _ = 1, 50 do m:Step(0.02) end
        events()
      end
      T:MineLadderAdd(-T:MineLadders() + 5)
      mats().linen = 3
      climb(60)
      local hung = 0
      for r = 0, 12 do if cl:Ladder(r, C) then hung = hung + 1 end end
      -- 5 on hand, then 15 made from the 3 Linen Cloth: 12 cells climbed
      ck(hung == 12 and m.r == 1 and T:MineLadders() == 5 + 15 - 12 and (mats().linen or 0) == 0, "climbing 12 cells: 5, then 15 made from 3 Linen Cloth: " .. hung .. " hung, " .. T:MineLadders() .. " left, row " .. m.r)
      ck((tonumber(sv.stats.ladMade) or 0) >= 15, "the ladders made are counted")
      -- with 8 Linen Cloth and none on hand: 25 from 5, 3 kept
      local C2 = C + 3
      dig(12, C2); dig(12, C2 - 1); dig(12, C2 - 2)
      m:Teleport(12, C2)
      T:MineLadderAdd(-T:MineLadders()); mats().linen = 8
      ck(m:Place("ladder", 12, C2 - 1) and T:MineLadders() == 24 and mats().linen == 3, "out: 25 made from 5 Linen Cloth, one hung")
      local ev = events()
      ck(ev.laddermade and ev.laddermade.a == 25 and ev.laddermade.b == 5, "and the screen hears of it")
      m:PickUp(12, C2 - 1)
      -- none and no material: can't hang one, and the climb stops where it is
      T:TestBoost("mineladders0")
      ck(T:MineLadders() == 0 and (mats().linen or 0) == 0, "the boost: no ladders, no Linen Cloth")
      ck(not m:Place("ladder", 12, C2 - 1) and not cl:Ladder(12, C2 - 1), "none and nothing to make them from: no ladder")
      ev = events()
      ck(ev.cantplace and ev.cantplace.a == "noladders", "it says why")
      local b0 = sv.stats.blocks
      local C3 = C2 + 6
      while not (MN.Diggable(cl:Cell(11, C3)) and MN.Diggable(cl:Cell(10, C3)) and MN.Solid(cl:Cell(13, C3))) do C3 = C3 + 1 end
      dig(12, C3); for c = C2, C3 do dig(12, c) end
      m:Teleport(12, C3)
      events()
      m:Press(11, C3, "left")
      for _ = 1, 300 do m:Step(0.02) end
      m:Release(); for _ = 1, 50 do m:Step(0.02) end
      ev = events()
      ck(m.r == 12 and not cl:Ladder(12, C3) and not cl:Ladder(11, C3) and sv.stats.blocks - b0 == 1 and not m:Busy(), "out of ladders: the block above breaks, the cat stays on its floor: row " .. m.r .. ", " .. (sv.stats.blocks - b0) .. " blocks")
      ck(ev.noladders, "and the screen hears of it")
      -- ladders back (Gilly's trade): pressing the open cell above climbs into it, and holding the block above goes on
      T:MineLadderAdd(20)
      m:Press(11, C3, "left"); m:Release()
      for _ = 1, 100 do m:Step(0.02) end
      ev = events()
      ck(m.r == 11 and cl:Ladder(12, C3) and cl:Ladder(11, C3) and T:MineLadders() == 18 and not ev.nopath, "ladders back: the cat climbs into the open cell above: row " .. m.r .. ", " .. T:MineLadders() .. " left")
      m:Press(10, C3, "left")
      for _ = 1, 300 do m:Step(0.02) end
      m:Release(); for _ = 1, 50 do m:Step(0.02) end
      events()
      ck(m.r <= 10 and cl:Ladder(10, C3), "and holding the block above climbs on: row " .. m.r)
      -- or holding the block over the open cell: the cat climbs in and digs on
      local C4 = C3 + 3
      while not (MN.Diggable(cl:Cell(11, C4)) and MN.Diggable(cl:Cell(10, C4)) and MN.Diggable(cl:Cell(9, C4)) and MN.Solid(cl:Cell(13, C4))) do C4 = C4 + 1 end
      for c = C3, C4 do dig(12, c) end
      m:Teleport(12, C4)
      T:TestBoost("mineladders0")
      events()
      m:Press(11, C4, "left")
      for _ = 1, 300 do m:Step(0.02) end
      m:Release(); for _ = 1, 50 do m:Step(0.02) end
      ev = events()
      ck(m.r == 12 and not MN.Diggable(cl:Cell(11, C4)) and not cl:Ladder(11, C4) and ev.noladders, "out again: an open cell above with no ladder: row " .. m.r)
      T:MineLadderAdd(20)
      m:Press(10, C4, "left")
      for _ = 1, 300 do m:Step(0.02) end
      m:Release(); for _ = 1, 50 do m:Step(0.02) end
      ev = events()
      ck(m.r <= 10 and cl:Ladder(11, C4) and cl:Ladder(10, C4) and not ev.nopath, "ladders back: holding the block over it climbs in and digs on: row " .. m.r)
      T:TestBoost("mineladders0")
      events()
      -- never stuck: Go up needs no path
      m:Teleport(60, C3); dig(60, C3)
      ck(m:GoUp() and m.r == MN.SURFACE, "Go up from anywhere with no ladders")
      -- one left and two to hang: it makes more first
      T:MineLadderAdd(1); mats().linen = 1
      dig(30, C3 + 2); m:Teleport(30, C3 + 2)
      ck(m:HangClimb(29, C3 + 2) and T:MineLadders() == 4 and mats().linen == 0, "one on hand, two needed: 5 made from the last Linen Cloth")

      ------------------------------------------------ 4. Gilly's trade
      T:MineLadderAdd(-T:MineLadders())
      mats().mn_dirt = 19
      ck(not T:MineLadderTrade() and T:MineLadders() == 0 and mats().mn_dirt == 19, "19 Dirt: no trade")
      mats().mn_dirt = 45
      ck(T:MineLadderTrade() and T:MineLadderTrade() and not T:MineLadderTrade() and T:MineLadders() == 10 and mats().mn_dirt == 5, "20 Dirt for 5 ladders")
      mats().linen = 12
      local made, used = T:MineLadderMake(5)
      ck(made == 25 and used == 5 and T:MineLadders() == 35 and mats().linen == 7, "Make 25: 5 Linen Cloth")
      ck(T:MineLadderMake(0) == 0, "nothing from nothing")

      ------------------------------------------------ 5. the save: a reload keeps every cat's count; a broken table
      T:MineLadderAdd(-T:MineLadders() + 123)
      ck(sv.ladders.MAGE == 123 and sv.ladders.WARRIOR == 51, "the counts in the save")
      sv.ladders = { MAGE = "12", WARRIOR = -4, [5] = 3, DRUID = 1e99, ROGUE = "x" }
      MN.SaveRepair(sv)
      ck(sv.ladders.MAGE == 12 and sv.ladders.WARRIOR == 0 and sv.ladders[5] == nil and sv.ladders.DRUID == MN.LADDER_MAX and sv.ladders.ROGUE == nil, "a broken stock table is repaired")
      sv.ladders = "no"
      MN.SaveRepair(sv)
      ck(type(sv.ladders) == "table", "and a stock that is not a table is made again")

      ------------------------------------------------ 6. the material's tooltip and the boosts
      local uses = T:MatUses("linen")
      ck(uses[1] == "Rope Ladders for the mine", "Linen Cloth is used for Rope Ladders: " .. tostring(uses[1]))
      ck(T:MatUses("lightleather")[1] == "Rawhide Ladders for the mine" and T:MatUses("copper")[1] == "Copper-Rung Ladders for the mine", "and the others")
      local mc = T:MatUses("mn_copper")
      for _, u in ipairs(mc) do ck(not u:find("Ladder"), "the mine's dug Copper Ore makes no ladders") end
      T:MineLadderAdd(-T:MineLadders())
      T:TestBoost("mineladders100")
      ck(T:MineLadders() == 100, "the boost: +100")

      ------------------------------------------------ 7. on screen
      T:MineLadderAdd(-T:MineLadders() + 38)
      m:Teleport(12, 6)
      T:OpenMine()
      local v = U.v
      local function frame(e) _clock = _clock + e; v.scripts.OnUpdate(v, e) end
      local function run(sec) for _ = 1, math.floor(sec / 0.05 + 0.5) do frame(0.05) end end
      v.panelDirty = true; run(0.3)
      local b = v.items[1]
      ck(b.key == "ladder" and b.count:GetText() == "38", "the tool row shows the count: " .. tostring(b.count:GetText()))
      ck(v.hudItems[1].count:GetText() == "38", "and the compact row")
      for _, it in ipairs(v.items) do ck(it.count:GetText() ~= "free", "never free") end
      ck(b.ladderCell == 0, "the Rope Ladder's picture")
      -- the cell: the ladder of the cat in the mine
      cl:SetLadder(12, 7, true); v.dirty = true; run(0.1)
      local key = U.Look(cl, 12, 7, 0, true, 1)
      ck(key == U.F_LADDERS * 1000 + 0, "a Mage sees Rope Ladders: " .. tostring(key))
      T:SetClass("WARRIOR"); run(0.2)
      ck(U.Look(cl, 12, 7, 0, true, 1) == U.F_LADDERS * 1000 + 2, "a Warrior sees Copper-Rung Ladders")
      ck(v.items[1].ladderCell == 2, "and its tool shows one")
      T:SetClass("DRUID"); run(0.2)
      ck(U.Look(cl, 12, 7, 0, true, 1) == U.F_LADDERS * 1000 + 1, "a Druid sees Rawhide Ladders")
      local tex = false
      for _, t in ipairs(U.TEXTURES) do if t == "ladders" then tex = true end end
      ck(tex and U.FILES[U.F_LADDERS] == "ladders", "the screen knows ladders.tga")
      T:SetClass("MAGE"); run(0.2)
      cl:SetLadder(12, 7, false)
      -- the tooltip
      local lines = {}
      GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
      U.LadderTip(GameTooltip)
      GameTooltip.AddLine = nil
      local tip = table.concat(lines, "\n")
      ck(lines[1] == "Rope Ladders: 38" and tip:find("Made by your Tailoring: 1 Linen Cloth makes 5.", 1, true)
         and tip:find("makes 25 more from 5 Linen Cloth by itself", 1, true) and tip:find("Gilly trades 5 ladders for 20 Dirt", 1, true)
         and not tip:lower():find("free"), "the ladder's tooltip: " .. tip)
      for _, l in ipairs(lines) do say(l) end
      -- the floats
      local floats = {}
      local add0 = v.F.Add
      v.F.Add = function(self, t, ...) floats[#floats + 1] = t; return add0(self, t, ...) end
      T:MineLadderAdd(-T:MineLadders()); mats().linen = 6
      m:Place("ladder", 12, 7); run(0.1)
      ck(floats[1] == "+25 Rope Ladders (5 Linen Cloth)", "the float when it makes them: " .. tostring(floats[1]))
      m:PickUp(12, 7)
      T:TestBoost("mineladders0")
      m:Place("ladder", 12, 7); run(0.1)
      ck(floats[2] == "Out of ladders and cloth", "the float when out: " .. tostring(floats[2]))
      v.F.Add = add0
      for _, f in ipairs(floats) do say(f) end
      -- the hint line
      run(0.2)
      ck(v.hintText == "Out of ladders and cloth. Gilly trades 5 for 20 Dirt.", "the hint line says what to do: " .. tostring(v.hintText))
      say(v.hintText)
      mats().linen = 1; run(0.2)
      ck(v.hintText ~= U.NoLaddersHint(), "and goes once there is material")
      mats().linen = 0
      -- a Warrior's says its Copper Ore (its Bag holds the mine's dug ore too)
      T:SetClass("WARRIOR"); T:TestBoost("mineladders0")
      ck(U.NoLaddersText() == "Out of ladders and Copper Ore" and U.NoLaddersHint() == "Out of ladders and Copper Ore. Gilly trades 5 for 20 Dirt.", "a Warrior's: " .. U.NoLaddersText())
      say(U.NoLaddersText()); say(U.NoLaddersHint())
      local wl = {}
      GameTooltip.AddLine = function(_, t) wl[#wl + 1] = tostring(t) end
      U.LadderTip(GameTooltip)
      GameTooltip.AddLine = nil
      ck(table.concat(wl, "\n"):find("Out of Copper Ore too? Gilly trades 5 ladders for 20 Dirt.", 1, true), "and its tooltip: " .. table.concat(wl, " / "))
      T:SetClass("MAGE"); run(0.2)
      -- the side panel is not rebuilt while the profession gathers the material (only whether the cat could make more counts)
      T:MineLadderAdd(-T:MineLadders() + 38); mats().linen = 10; run(1.5)
      local nRef, rp = 0, U.RefreshPanel
      U.RefreshPanel = function(...) nRef = nRef + 1; return rp(...) end
      collectgarbage("collect"); collectgarbage("stop")
      local kb0 = collectgarbage("count")
      for i = 1, 200 do
        if i % 20 == 0 then mats().linen = mats().linen + 3 end
        frame(0.05)
      end
      local kb = collectgarbage("count") - kb0
      collectgarbage("restart")
      U.RefreshPanel = rp
      ck(nRef == 0 and kb < 0.5, string.format("Linen Cloth coming in: no panel rebuilds and no garbage: %d, %.2f KB", nRef, kb))
      T:MineLadderAdd(-T:MineLadders()); mats().linen = 0
      -- Gilly's strip
      m:GoUp(); run(1)
      U.OpenGilly("sell"); run(0.2)
      local g = v.gilly
      local s = g.ladders
      ck(s and s:IsShown() and s.name:GetText() == "Rope Ladders: 0" and s.sub:GetText() == "Your Tailoring makes them. Linen Cloth: 0", "her strip: " .. tostring(s and s.name:GetText()) .. " / " .. tostring(s and s.sub:GetText()))
      ck(s.make:GetText() == "Make 25" and s.trade:GetText() == "5 for 20 Dirt", "its buttons")
      mats().mn_dirt = 20
      s.trade.scripts.OnClick(s.trade)
      ck(T:MineLadders() == 5 and mats().mn_dirt == 0 and g.status:GetText() == "Gilly gives you 5 Rope Ladders for 20 Dirt.", "her trade: " .. tostring(g.status:GetText()))
      say(g.status:GetText())
      mats().linen = 2
      U.RefreshGilly()
      ck(s.make:GetText() == "Make 10", "Make says what it makes: " .. tostring(s.make:GetText()))
      s.make.scripts.OnClick(s.make)
      ck(T:MineLadders() == 15 and mats().linen == 0 and g.status:GetText() == "Your cat made 10 Rope Ladders from 2 Linen Cloth.", "Make: " .. tostring(g.status:GetText()))
      say(g.status:GetText())
      ck(s.name:GetText() == "Rope Ladders: 15", "the strip follows")
      -- every row of her Sell page and the strip fit the page
      local _, _, _, _, sy = s:GetPoint(1)
      ck(sy and -sy + U.LADDER_STRIP_H <= 336, "the strip inside the page: " .. tostring(sy))
      -- the text is plain
      say(U.NoLaddersText()); say(U.NoLaddersHint())
      v:Close()
      T:MineLadderAdd(-T:MineLadders() + 50)

      if #fails > 0 then return table.concat(fails, "\n") end
      return "ok\t" .. table.concat(texts, "\t")
    '''.replace("SEEDVAL", str(seed * 13 + 7)))
    assert r.startswith("ok"), "mine ladders:\n" + str(r)
    for t in r.split("\t")[1:]:
        assert plain(t), "plain player text: %r" % t

    # 8. a 1.9.0 save: every cat it has gets 50 plus one per ladder hung, a new cat 50; a reload keeps the counts
    fx = open(os.path.join(ROOT, "tools", "tests", "fixtures", "mine_190_save.lua"), encoding="utf-8").read()
    C = load_addon(login=False)
    C.execute("math.randomseed(%d)" % seed)
    C.execute("_fx = assert(loadstring(%r))()" % fx)
    C.execute("TapCatForeverDB = { mine = _fx.mine }")
    C.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    r2 = C.execute(r'''
      local T = TapCatForever
      local MN = T.MINE
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      ck(rawget(_fx.mine, "ladders") == nil, "the 1.9.0 save has no ladder counts")
      local hung = MN.LadderCountHung(T.db.mine)
      ck(hung == 27, "the 1.9.0 save's ladders: " .. hung)
      local sv = T:MineState()
      ck(T:MineLadders() == 77, "the Mage: 50 plus 27: " .. T:MineLadders())
      local m = T:Miner()
      local n = 0
      for r = 0, 26 do if m.claim:Ladder(r, 0) then n = n + 1 end end
      ck(n == 27, "every ladder still hangs: " .. n)
      -- picking them all up gives the Mage 27 more; nothing anyone hung costs a ladder
      m:Teleport(26, 1)
      for r = 24, 26 do ck(m:PickUp(r, 0), "picked up " .. r) end
      ck(T:MineLadders() == 80, "picked up: " .. T:MineLadders())
      if #fails > 0 then return table.concat(fails, "\n") end
      return "ok"
    ''')
    assert r2 == "ok", "mine ladders, a 1.9.0 save:\n" + str(r2)
    # the Warrior existed too: 77; a cat made later: 50; a reload keeps them
    D = load_addon(login=False)
    D.execute("_fx = assert(loadstring(%r))()" % fx)
    D.execute("TapCatForeverDB = { mine = _fx.mine, classData = { WARRIOR = { trade = { mats = { copper = 40 } } } } }")
    D.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    r3 = D.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      ck(T:MineLadders("WARRIOR") == 77 and T:MineLadders("MAGE") == 77, "both cats of the 1.9.0 account: 77: " .. T:MineLadders("WARRIOR") .. " " .. T:MineLadders("MAGE"))
      ck(T:MineLadders("ROGUE") == 50, "a cat never played: 50: " .. T:MineLadders("ROGUE"))
      T:MineLadderAdd(-7, "WARRIOR")
      if #fails > 0 then return table.concat(fails, "\n") end
      return "ok"
    ''')
    assert r3 == "ok", "mine ladders, a 1.9.0 account:\n" + str(r3)
    D.execute(r'''
      function _ser(v)
        local t = type(v)
        if t == "string" then return string.format("%q", v) end
        if t == "number" or t == "boolean" then return tostring(v) end
        if t ~= "table" then return "nil" end
        local parts = {}
        for k, x in pairs(v) do
          local tk = type(k)
          if (tk == "string" or tk == "number") and type(x) ~= "function" then parts[#parts + 1] = "[" .. _ser(k) .. "]=" .. _ser(x) end
        end
        return "{" .. table.concat(parts, ",") .. "}"
      end
    ''')
    db = D.eval("(function() setmetatable(TapCatForeverDB, nil); return _ser(TapCatForeverDB) end)()")
    E = load_addon(login=False)
    E.execute("TapCatForeverDB = loadstring(%r)()" % ("return " + db))
    E.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    r4 = E.execute(r'''
      local T = TapCatForever
      if T:MineLadders("WARRIOR") ~= 70 or T:MineLadders("MAGE") ~= 77 or T:MineLadders("ROGUE") ~= 50 then
        return "a reload keeps every cat's ladders: " .. T:MineLadders("WARRIOR") .. " " .. T:MineLadders("MAGE") .. " " .. T:MineLadders("ROGUE")
      end
      return "ok"
    ''')
    assert r4 == "ok", "mine ladders, a reload:\n" + str(r4)
    print("mine ladders section (the kinds by profession family, the profession's Copper Ore; 50 each, hung and given back; climbing one a cell, made by itself when out, stopped with none; Go up with none; Gilly's trade and Make 25; the save, a 1.9.0 save 50 plus one per ladder hung for every cat played, any other 50, a reload; the cells, the tool row, the tooltip, the floats, the hint line, Gilly's strip; the material's tooltip; the boosts; the art; plain text): all checks passed")

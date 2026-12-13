# 1.9.0 the Fargodeep Claim, M2 (UI_MineKit.lua, UI_Mine.lua, UI_MinePanel.lua): the mine screen.
#   - it opens from the Professions header sign, /tcf mine and the test boost, as a takeover over the
#     Professions page (the page under it hidden), and Back closes it with the cat left where it was
#   - the cursor maps to the right cell at normal and compact scale: a left-click digs the block under it,
#     holding digs on, a right-click places the chosen thing there and picks it up again
#   - only the visible window of the mine is drawn: 17 x 11 slots, re-skinned when the view moves a cell;
#     ore shows only in the light, unseen rock is black, lamps light their cells, dug tunnels stay drawn
#   - every drop flies into the Bag and counts up on the haul bar (the last 6 kinds), gems leave a gold
#     trail, Simple drops lands them at once; "Last finds this trip" counts them
#   - the first time a good drops a card says what it is for (once); the first-five-minutes hints follow
#     the cat (dig, hold, lamp)
#   - the readout names the hovered block, its swings (and swings left) and its drops
#   - the side panel: NEXT (Clay Furnace first), the pick card, the depth bar and the things to place
#   - the Map draws the dug tunnels as rectangles (a shaft is one piece), never leaves a tunnel out (a
#     40,000-cell dig, and a coarser map past the cap), and zooms with the wheel
#   - more lamps than glows near the view: every lamp still lights its cells
#   - the sign has room for its title and "where, Deepest" line; the readout and the hint never meet
#   - the mine cat holds the pick, not its weapons, and changes with the cat picked while it is open
#   - the mouse wheel looks around, and the view drifts back once the cat moves
#   - no frame or texture is made per dig after a warm-up, and frames of a standing or walking cat make
#     no garbage
#   - the art layout matches tools/make_mine_art.py, every texture it uses exists, and the player text has
#     no exclamation marks or em dashes
import ast, os, re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local MN, U = T.MINE, T.UI.MINE
      local B = MN.B
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      T.db.ui.testMode = true
      T:SetClass("MAGE")
      T.db.mine = MN.SaveDefaults(SEEDVAL)
      T:MineForget()

      ------------------------------------------------ opening and closing
      T:ToggleWindow()
      local win = T.window
      win:SelectTab(win.TAB_PROFESSIONS)
      local page = win.parts.pages[win.TAB_PROFESSIONS]
      ck(page.mineBtn ~= nil, "the Fargodeep Claim sign on the Professions header")
      ck(page:IsShown(), "the Professions page shows")
      page.mineBtn.scripts.OnClick(page.mineBtn)
      local v = U.v
      ck(v and v:IsOpen() and v:IsShown(), "the sign opens the mine screen")
      ck(not page:IsShown(), "the page under the mine is hidden")
      ck(win:Takeover() == v and win:LayoutMode() == "full", "the mine covers the whole window")
      local m = T:Miner()
      local function frame(e) _clock = _clock + e; v.scripts.OnUpdate(v, e) end
      for _ = 1, 5 do frame(0.05) end
      ck(v.m == m and v.baseR == U.CAM_MIN, "the view shows the cat at the mouth, the sky above: " .. tostring(v.baseR))
      ck(#v.slots == U.SC * U.SR and U.SC * U.CELL >= U.FIELD_W and U.SR * U.CELL >= U.FIELD_H, "17 x 11 slots cover the playfield")
      ck((v.signSub or ""):find("Deepest", 1, true) ~= nil, "the sign says where the cat is: " .. tostring(v.signSub))
      -- the title beside Back, the "where, Deepest" line under both at the sign's whole width (Friz at 10 px:
      -- about 5.4 px a letter)
      ck(v.sign.titleW >= 160 and v.sign.subW >= 270, "the sign has room: " .. v.sign.titleW .. " " .. v.sign.subW)
      ck(#"Fargodeep Copper Seams, row 55. Deepest: row 305" * 5.4 <= v.sign.subW, "the longest sign line fits")
      -- (final review) in the Deeps, and far down, the line takes the layer's short name and still fits
      ck(U.SignLine(2, 55, 305) == "Fargodeep Copper Seams, row 55. Deepest: row 305", "a named layer: " .. U.SignLine(2, 55, 305))
      local s17 = U.SignLine(26, 1086, 1091)
      ck(s17:find("^Deep 17, row 1,?086%. Deepest: row 1,?091$"), "Deep 17: " .. s17)
      for _, e in ipairs({ { 2, 55, 4194303 }, { 26, 1086, 1091 }, { 18, 999999, 1000000 }, { 1009, 4194000, 4194303 } }) do
        local t = U.SignLine(e[1], e[2], e[3]):gsub("(%d)(%d%d%d)$", "%1,%2"):gsub("(%d)(%d%d%d)([,.])", "%1,%2%3")
        ck(#t * 5.4 <= v.sign.subW and #t <= U.SIGN_SUB_CHARS + 4, "the sign line fits: " .. t)
      end
      ck(U.SignLine(nil, -1, 0) == "At the camp. Deepest: row 0", "at the camp: " .. U.SignLine(nil, -1, 0))
      -- the mine cat: the pick in its paws, not its own weapons
      T:SetClass("WARRIOR")
      for _ = 1, 3 do frame(0.05) end
      ck(v.lookClass == "WARRIOR", "the look follows the cat picked while the mine is open: " .. tostring(v.lookClass))
      local tex = v.cat.tex or {}
      ck(not (tex.main_a and tex.main_a:IsShown()) and not (tex.off_a and tex.off_a:IsShown()) and not (tex.offw_a and tex.offw_a:IsShown()),
        "the mine cat holds no weapon or shield")
      ck(v.pick[1]:IsShown() and v.pick[2]:IsShown(), "it holds the pick")
      T:SetClass("MAGE")
      for _ = 1, 3 do frame(0.05) end
      ck(v.lookClass == "MAGE", "and back")
      v.back.scripts.OnClick(v.back)
      ck(not v:IsOpen() and not v:IsShown() and page:IsShown(), "Back closes it and the page comes back")
      SlashCmdList.TAPCATFOREVER("mine")
      ck(v:IsOpen() and v:IsShown(), "/tcf mine opens it")
      v:Close()
      ck(T:TestBoost("mineopen") and v:IsOpen(), "the test boost opens it")
      -- every cat can use it: a cat with no profession yet
      T:SetClass("PRIEST")
      for _ = 1, 3 do frame(0.05) end
      ck(v:IsShown() and v.m == T:Miner(), "a Priest sees the same mine")
      T:SetClass("MAGE")

      ------------------------------------------------ the cursor and the controls (normal scale)
      local field = v.field
      local L0, T0, ES = 100, 600, 1
      field.GetLeft = function() return L0 end
      field.GetTop = function() return T0 end
      field.GetWidth = function() return U.FIELD_W end
      field.GetHeight = function() return U.FIELD_H end
      field.GetEffectiveScale = function() return ES end
      local function cursorAt(r, c)
        local x = (c - v.camC + 0.5) * U.CELL
        local y = (r - v.camR + 0.5) * U.CELL
        GetCursorPosition = function() return (L0 + x) * ES, (T0 - y) * ES end
      end
      for _ = 1, 30 do frame(0.05) end
      cursorAt(m.r + 1, m.c)
      local cr, cc, inside = U.CursorCell()
      ck(inside and cr == m.r + 1 and cc == m.c, "the cursor finds the grass under the cat: " .. tostring(cr) .. "," .. tostring(cc))
      frame(0.05)
      ck((v.statusText or ""):find("Elwynn grass, 1 swing, drops 1 Dirt", 1, true) == 1, "the readout: " .. tostring(v.statusText))
      ck(v.hintText == U.HINTS.dig, "the first hint: " .. tostring(v.hintText))
      local held = true
      IsMouseButtonDown = function() return held end
      local d0 = T:ProfState().mats.mn_dirt or 0
      v.hit.scripts.OnMouseDown(v.hit, "LeftButton")
      ck(m.swinging and m.sr == 0 and m.sc == 0, "a press swings at the block under the cursor")
      held = false
      v.hit.scripts.OnMouseUp(v.hit, "LeftButton")
      for _ = 1, 40 do frame(0.05) end
      ck(m.claim:Cell(0, 0) == 0 and (T:ProfState().mats.mn_dirt or 0) == d0 + 1, "the grass broke and its Dirt is in the Bag")
      ck(v.hintText == U.HINTS.hold, "the next hint: " .. tostring(v.hintText))
      -- (some seeds turn up an Earthworm with the grass's Dirt: it flies in after it and counts too)
      local worm = v.haul[1] == "mn_worm" and 1 or 0
      ck(v.haul[1 + worm] == "mn_dirt" and v.trip == 1 + worm, "the Dirt flew into the Bag and counts: " .. tostring(v.haul[1]) .. " " .. tostring(v.trip))
      ck(v.card:IsShown() and (v.card.title:GetText() or "") == "New: Dirt" and (v.card.line:GetText() or ""):find("Used for", 1, true), "the first-time card for Dirt")
      for _ = 1, 60 do frame(0.05) end
      ck(not v.card:IsShown(), "the card goes after 2 seconds")
      -- holding: the cat digs on down
      held = true
      local b0 = m.sv.stats.blocks
      cursorAt(m.r + 1, m.c)
      v.hit.scripts.OnMouseDown(v.hit, "LeftButton")
      for _ = 1, 120 do frame(0.05) end
      ck(m.sv.stats.blocks - b0 >= 4, "holding digs on: " .. (m.sv.stats.blocks - b0) .. " blocks")
      held = false
      for _ = 1, 4 do frame(0.05) end
      ck(not m.held, "a release missed outside the playfield still stops the hold")
      for _ = 1, 60 do frame(0.05) end
      ck(m.sv.tips and m.sv.tips.hold, "the hold hint is done")
      -- right-click: the chosen thing goes where the cursor is, and comes back
      T:TestBoost("minegoods")
      m:Teleport(m.r, m.c)
      m.claim:SetDug(m.r, m.c + 1, true); m.claim:SetDug(m.r, m.c + 2, true)
      for _ = 1, 3 do frame(0.05) end
      v.items[2].scripts.OnClick(v.items[2])
      ck(m.selected == "candle", "the panel chooses the candle")
      local c0 = T:ProfState().mats.mn_candle
      cursorAt(m.r, m.c + 2)
      v.hit.scripts.OnMouseDown(v.hit, "RightButton")
      ck(m.claim:Item(m.r, m.c + 2) == "c" and T:ProfState().mats.mn_candle == c0 - 1, "a right-click places a candle there")
      for _ = 1, 3 do frame(0.05) end
      local ls = v.slots[(m.r - v.baseR) * U.SC + (m.c + 2 - v.baseC) + 1]
      ck(ls and ls.key == U.F_PROPS * 1000 + 5, "the candle is drawn in its cell")
      v.hit.scripts.OnMouseDown(v.hit, "RightButton")
      ck(m.claim:Item(m.r, m.c + 2) == nil and T:ProfState().mats.mn_candle == c0, "a right-click picks it up again")
      v.hit.scripts.OnMouseUp(v.hit, "RightButton")

      ------------------------------------------------ the view: only the visible window, light and seen tunnels
      -- a cell far from the cat and from any tunnel is black; the cat's own neighbours are clear
      local far = v.slots[(U.SR - 1) * U.SC + 1]
      ck(far.fa == 1, "unseen rock is black: " .. tostring(far.fa))
      local me = v.slots[(m.r - v.baseR) * U.SC + (m.c - v.baseC) + 1]
      ck(me and me.fa == 0, "the cat's cell is lit")
      -- ore out of the light looks like the layer's rock; in the light it is ore and glints
      do
        local cl = m.claim
        local found
        for r = 20, 50 do
          for c = 200, 400 do
            local id = cl:Cell(r, c)
            local d = MN.BLOCKS[id]
            if d and d.kind == "ore" then found = { r, c, id }; break end
          end
          if found then break end
        end
        ck(found ~= nil, "some ore to look at")
        if found then
          local L = cl:LayerAt(found[1], found[2])
          local kDark = U.Look(cl, found[1], found[2], found[3], false, L)
          local kLit = U.Look(cl, found[1], found[2], found[3], true, L)
          local kRock = U.Look(cl, found[1], found[2], MN.B[MN.LAYERS[L].rock[1][1]], true, L)
          ck(kDark ~= kLit and math.floor(kDark / 1000) == math.floor(kRock / 1000), "ore in the dark shows as rock")
          -- a lamp next to it lights it
          m:Teleport(-1, found[2] + 30)
          local lr, lc = found[1], found[2] + 1
          cl:SetDug(lr, lc, true); cl:SetItem(lr, lc, "n")
          U.v.lookR = 0
          v.snap = true
          m:Teleport(math.max(-1, found[1] - 6), found[2])
          for _ = 1, 3 do frame(0.05) end
          local s = v.slots[(found[1] - v.baseR) * U.SC + (found[2] - v.baseC) + 1]
          ck(s and s.fa <= 0.3 and s.gl, "a lantern lights the ore beside it, and it glints")
          ck(v.lampGlows[1]:IsShown(), "the lantern's light is drawn")
          cl:SetItem(lr, lc, nil)
        end
      end
      -- more lamps than glows: candles all over the rows above the view and lanterns every 4 cells in it;
      -- every lantern in view still lights the cells beside it (the light has no cap)
      do
        local cl = m.claim
        m:Teleport(-1, 300)
        v.snap = true
        for _ = 1, 3 do frame(0.05) end
        local placed = {}
        local function put(r, c, code) cl:SetItem(r, c, code); placed[#placed + 1] = { r, c } end
        local top = 120
        for r = top - 6, top - 1 do for c = 290, 330, 2 do put(r, c, "c") end end
        local lanterns = {}
        for r = top + 2, top + 8, 4 do
          for c = 292, 308, 4 do put(r, c, "n"); lanterns[#lanterns + 1] = { r, c } end
        end
        m:Teleport(top - 1, 300)
        cl:SetDug(top - 1, 300, true)
        v.snap = true
        for _ = 1, 3 do frame(0.05) end
        ck(U.nLamps > U.LAMPS_MAX, "more lamps near the view than glows: " .. tostring(U.nLamps))
        local dark = 0
        for _, p in ipairs(lanterns) do
          local j, i = p[1] - v.baseR, p[2] - v.baseC + 1
          if j >= 0 and j < U.SR and i >= 0 and i < U.SC then
            local sl = v.slots[j * U.SC + i + 1]
            if not (sl and sl.fa <= 0.2) then dark = dark + 1 end
          end
        end
        ck(dark == 0, "every lantern in view lights the cell beside it: " .. dark .. " dark")
        local glowsShown = 0
        for k = 1, U.LAMPS_MAX do if v.lampGlows[k]:IsShown() then glowsShown = glowsShown + 1 end end
        ck(glowsShown == U.LAMPS_MAX, "the glows are all in use: " .. glowsShown)
        for _, p in ipairs(placed) do cl:SetItem(p[1], p[2], nil) end
        cl:SetDug(top - 1, 300, false)
        m:Teleport(-1, 0)
        v.snap = true
        for _ = 1, 3 do frame(0.05) end
      end
      -- dug tunnels stay drawn (dim) once the cat is gone
      m:Teleport(-1, 0)
      v.snap = true
      for _ = 1, 3 do frame(0.05) end
      local shaft = v.slots[(4 - v.baseR) * U.SC + (0 - v.baseC) + 1]
      ck(shaft and shaft.fa < 1 and shaft.key == nil, "the dug shaft stays drawn, dim: " .. tostring(shaft and shaft.fa))
      ck(v.reskins > 0 and v.lastReskin <= #v.slots, "re-skinning touches at most the visible slots")

      ------------------------------------------------ the mouse wheel looks around
      local r0 = v.camR
      for _ = 1, 3 do v.hit.scripts.OnMouseWheel(v.hit, -1) end
      for _ = 1, 30 do frame(0.05) end
      ck(v.camR > r0 + 4, "the wheel looks down: " .. r0 .. " -> " .. v.camR)
      m:Press(-1, 3, "left"); m:Release()
      for _ = 1, 40 do frame(0.05) end
      ck(v.lookR == 0, "the view drifts back once the cat moves: " .. v.lookR)

      ------------------------------------------------ drops fly and count, gems trail gold, Simple drops
      do
        T.db.ui.mineSimpleDrops = nil
        local landed0, trip0 = v.landed or 0, v.trip
        m:Teleport(-1, 0)
        m.claim:SetDug(0, 1, true)
        local gr, gc = 1, 1
        -- a gem pocket under the cat (a test stamp), dug with one click
        local w = m.claim.world
        local cx, cy = math.floor(gc / 16), math.floor(gr / 16)
        local ch = w:Chunk(cx, cy)
        local i = (gr - cy * 16) * 16 + (gc - cx * 16)
        local was = ch.cells[i]
        ch.cells[i] = B.g_malachite
        m:Teleport(0, 1)
        m.sv.up.pick = 6
        for _ = 1, 3 do frame(0.05) end
        m:Press(gr, gc, "left"); m:Release()
        local flying, trail = false, 0
        for _ = 1, 20 do
          frame(0.05)
          for _, f in ipairs(v.fly) do if f.on and f.key == "mn_malachite" then flying = true end end
          trail = math.max(trail, v.P2:Live())
        end
        ck(flying and trail > 0, "the gem flies with a gold trail: " .. tostring(flying) .. " " .. trail)
        for _ = 1, 20 do frame(0.05) end
        ck(v.haul[1] == "mn_malachite" and v.trip == trip0 + 1, "the gem landed and counts")
        local s = v.haulSlots[1]
        ck(s:IsShown() and s.count:GetText() == U.ShortCount(T:ProfState().mats.mn_malachite) and s.label:GetText() == "Malachite", "its haul slot shows the Bag's count")
        -- the names under the slots get the slot's whole step and two lines, and the slots end before the buttons
        ck(U.HAUL_STEP - 2 >= 54 and U.HAUL_X + (U.HAUL_N - 1) * U.HAUL_STEP + U.HAUL_SLOT <= 512, "the haul slots and their names fit")
        ch.cells[i] = was
        -- Simple drops: no flight, the count goes straight up
        T.db.ui.mineSimpleDrops = true
        local t1 = v.trip
        m:Teleport(-1, 6)
        m.claim:SetDug(0, 6, false)
        for _ = 1, 3 do frame(0.05) end
        m:Press(0, 6, "left"); m:Release()
        local anyFly = false
        for _ = 1, 20 do frame(0.05); for _, f in ipairs(v.fly) do if f.on then anyFly = true end end end
        ck(not anyFly and v.trip > t1, "Simple drops: no arcs, the trip still counts")
        T.db.ui.mineSimpleDrops = nil
        -- the last 6 kinds, most recent first, each once
        for _, k in ipairs({ "mn_clay", "mn_coal", "mn_tin", "mn_iron", "mn_jade", "mn_heavy", "mn_coal" }) do U.Landed(k, 1) end
        frame(0.05)
        ck(v.haul[1] == "mn_coal" and v.haul[2] == "mn_heavy" and #v.haul == U.HAUL_N, "the haul bar keeps the last 6 kinds: " .. table.concat(v.haul, ","))
        local seen = {}
        for _, k in ipairs(v.haul) do ck(not seen[k], "a kind once: " .. k); seen[k] = true end
        ck(v.haulSlots[1].badge:IsShown() and v.haulSlots[1].badge:GetText() == "+1", "the +1 badge")
        m.sv.up.pick = 1
      end

      ------------------------------------------------ the side panel
      U.RefreshPanel()
      ck(v.nextTitle:GetText() == "NEXT: Clay Furnace" and v.nextBars[1]:IsShown() and v.nextBars[2]:IsShown() and not v.nextBars[3]:IsShown(),
        "NEXT: the Clay Furnace with its two materials: " .. tostring(v.nextTitle:GetText()))
      ck((v.nextBars[1].text:GetText() or ""):find("Clay", 1, true) or (v.nextBars[1].text:GetText() or ""):find("Rough Stone", 1, true), "a material bar: " .. tostring(v.nextBars[1].text:GetText()))
      ck(v.pickName:GetText() == "Old Kobold Pick" and (v.hitsBelow:GetText() or ""):find("swings.", 1, true), "the pick card: " .. tostring(v.hitsBelow:GetText()))
      ck((v.hitsHere:GetText() or ""):find("Here: 1 swing.", 1, true), "the Topsoil: one swing: " .. tostring(v.hitsHere:GetText()))
      ck(v.hitsWarn == nil, "(v2) no warning line: a block takes its real swings")
      -- ((v2) "Dirt 1 swing, Sandstone below 3-4"; while a layer's TapCoins wait, the rock below can give way)
      ck((v.hudPick:GetText() or ""):find("Dirt 1 swing[,.]") and not (v.hudPick:GetText() or ""):find(" 1 swings", 1, true), "the HUD says 1 swing: " .. tostring(v.hudPick:GetText()))
      -- design 9.6: the Miner's Pick comes right after the Clay Furnace
      ck(MN.NextGoal({ camp = { smelter = 1 }, up = { pick = 1 } }) == "Miner's Pick", "after the Clay Furnace: the Miner's Pick")
      m.sv.up.pick = 1
      m:Teleport(150, 0)
      m.claim:SetDug(150, 0, true)
      m:Teleport(150, 0)
      U.RefreshPanel()
      -- (v2) two layers too deep: just more swings, the range over the layer's rock
      ck((v.hitsHere:GetText() or ""):find("Here: 11%-14 swings%.") and (v.hitsBelow:GetText() or ""):find("Below, Uldaman: 34%-42 swings%."),
        "two layers too deep: more swings, no label: " .. tostring(v.hitsHere:GetText()) .. " / " .. tostring(v.hitsBelow:GetText()))
      -- the hit lines fit 200 px (about 5.4 px a letter, UM.HIT_LINE_CHARS), with an old pick deep down too (the Old
      -- Kobold Pick: 115-143 in Blackrock Depths (step 6: a little harder); a long line takes the layer's first word)
      ck(U.HIT_LINE_CHARS * 5.4 <= 200, "the hit line budget fits 200 px")
      for p = 1, #MN.PICKS do
        for i = 1, #MN.LAYERS do
          local hereLine = "Here: " .. U.SwingsRange(U.LayerSwings(i, MN.Power(p, 0))) .. "."
          ck(#hereLine <= U.HIT_LINE_CHARS, "the here line fits: " .. hereLine)
        end
      end
      m.sv.up.pick = 1
      m:Teleport(260, 0)
      m.claim:SetDug(230, 0, true); m:Teleport(230, 0)
      U.RefreshPanel()
      local below = (v.hitsBelow:GetText() or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
      ck(#below <= U.HIT_LINE_CHARS and below:find("115%-143 swings"), "the long below line fits: " .. below)
      -- the depth line: a layer reached before its pick says which pick pays its TapCoins (two lines at most)
      ck((v.depthText:GetText() or ""):find("The Miner's Pick pays the 6,?000 TapCoins for Silver Stream%."), "the depth line: " .. tostring(v.depthText:GetText()))
      local plain = (v.depthText:GetText() or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
      ck(#plain * 5.4 <= 400, "the TapCoins line takes two lines at most: " .. plain)
      T.db.mineLayerCoins = { true, true, true, true, true, true, true }
      U.RefreshPanel()
      ck((v.depthText:GetText() or ""):find("layer 6 of 9", 1, true), "the depth bar: " .. tostring(v.depthText:GetText()))
      -- (v2 review) the compact HUD's pick line with no TapCoins waiting fits for every pick in every layer
      -- (the rock below gives way when it would not)
      T.db.mineLayerCoins = { true, true, true, true, true, true, true, true, true }
      -- (v2, step 5) and the Deeps' first-reach TapCoins too, so no line waits on them
      for L = 10, 40 do T.db.mineLayerCoins[L] = true end
      do
        local tops = m.claim.world.tops
        for _, p in ipairs({ 1, 2, 3, 4, 5, 6, 7, 8, 9, 13, 14, 20 }) do
          m.sv.up.pick = p
          for _, L in ipairs({ 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 14, 15, 20, 30 }) do
            local rr = L >= 2 and tops[L][0] + 2 or 2
            m.claim:SetDug(rr, 0, true); m:Teleport(rr, 0)
            U.RefreshPanel()
            local hud = (v.hudPick:GetText() or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
            local tail = L > MN.NAMED and ("%.  Deep " .. (L - MN.NAMED) .. "$") or ("%.  Layer " .. L .. "$")
            ck(#hud <= U.HUD_LINE_CHARS and hud:find(tail), "the HUD line fits, pick " .. p .. ": " .. hud)
          end
        end
        m.sv.up.pick = 1
      end
      m:Teleport(-1, 0)
      ck(T:TestBoost("minepicks"), "every pick")
      U.RefreshPanel()
      ck(m.sv.up.pick >= MN.NAMED_PICKS and v.pickName:GetText() == MN.Pick(m.sv.up.pick).name, "the pick card follows the pick (every pick: to the deepest layer reached, the Core Splitter at least)")
      T:TestBoost("minereset")
      for _ = 1, 3 do frame(0.05) end
      ck(v.m == T:Miner() and v.m.sv.stats.blocks == 0, "a reset mine shows at once")
      m = v.m

      ------------------------------------------------ the Map
      do
        for r = 0, 40 do m.claim:SetDug(r, 0, true) end
        for c = 1, 30 do m.claim:SetDug(20, c, true) end
        m.sv.stats.blocks = m.sv.stats.blocks + 71
        v.btnMap.scripts.OnClick(v.btnMap)
        local mp = v.map
        ck(v.mapShown and mp.frame:IsShown(), "Map opens")
        ck(mp.nRuns >= 3 and mp.nRuns <= 8 and mp.grain == 1, "a shaft is one piece, the tunnel another: " .. mp.nRuns)
        ck(mp.catPin:IsShown(), "the cat's pin")
        local z0 = mp.zoom
        mp.frame.scripts.OnMouseWheel(mp.frame, 1)
        ck(mp.zoom == z0 * 2, "the wheel zooms the map")
        -- (v2, step 5) the explored box: the depth ruler and the layers' names in view, a drag pans (and does not close)
        ck(mp.nTicks >= 2 and mp.nLabels >= 1 and mp.tickText[1]:IsShown(), "the depth ruler and the layers' names: " .. tostring(mp.nTicks) .. " " .. tostring(mp.nLabels))
        local vr0 = mp.vr
        U.MapPan(0, -60)
        ck(mp.vr ~= vr0 and v.mapShown, "a drag pans the map")
        mp.frame.scripts.OnMouseWheel(mp.frame, -1)
        mp.frame.scripts.OnMouseWheel(mp.frame, -1)
        ck(mp.zoom == 1, "and zooms back out to the whole box")
        local cb = m.sv.stats.blocks
        v.hit.scripts.OnMouseDown(v.hit, "LeftButton")
        ck(m.sv.stats.blocks == cb and not m.swinging, "clicks don't dig through the map")
        -- (M5 review) no readout or hint for the cells under the Map
        cursorAt(m.r + 1, m.c)
        frame(0.05); frame(0.05)
        ck(not v.hoverOn and (v.statusText or v.status:GetText() or "") == "" and v.hintText == "", "the Map hides the readout and the hint: " .. tostring(v.status:GetText()) .. " / " .. tostring(v.hintText))
        mp.frame.scripts.OnMouseDown(mp.frame, "LeftButton")
        mp.frame.scripts.OnMouseUp(mp.frame, "LeftButton")
        ck(not v.mapShown, "a click closes it")
        -- (v2, step 5) the explored box: far out east and west the box grows to hold the cat and its tunnels, the pin on it
        local r0, c0 = m.r, m.c
        for _, side in ipairs({ { 5000, "east" }, { -5000, "west" } }) do
          m.claim:SetDug(20, side[1], true); m.claim:SetDug(21, side[1], true); m:Teleport(21, side[1])
          v.btnMap.scripts.OnClick(v.btnMap)
          ck(v.mapShown and mp.catPin:IsShown() and mp.c0 <= side[1] and mp.c1 >= side[1] and mp.c0 <= 0 and mp.c1 >= 0,
            "far " .. side[2] .. ": the box holds the cat and the mouth: " .. tostring(mp.c0) .. ".." .. tostring(mp.c1))
          ck(mp.vc >= mp.c0 and mp.vc <= mp.c1 + 1, "the view's middle stays in the box")
          mp.frame.scripts.OnMouseDown(mp.frame, "LeftButton"); mp.frame.scripts.OnMouseUp(mp.frame, "LeftButton")
        end
        m:Teleport(r0, c0)
        v.btnMap.scripts.OnClick(v.btnMap)
        ck(mp.foot:GetText() == U.MAP_FOOT, "the footer")
        mp.frame.scripts.OnMouseDown(mp.frame, "LeftButton"); mp.frame.scripts.OnMouseUp(mp.frame, "LeftButton")
        local f = U.MAP_FOOT
        ck(not f:find("!", 1, true) and not f:find("\226\128\148", 1, true) and #f * 5.4 <= U.FIELD_W - 16, "the Map footer: plain, one line: " .. f)
        -- a big mine: 40,000 cells dug like a player following ore (a random walk); every one is drawn
        local cl = m.claim
        local touched, cells = {}, {}
        math.randomseed(3)
        local r, c, dr, dc, n = 0, 0, 1, 0, 0
        local dugSet = {}
        while n < 40000 do
          local key = r * 2048 + c
          if not dugSet[key] then
            dugSet[key] = true
            n = n + 1
            cells[n] = key
            local cy, cx = math.floor(r / 16), math.floor(c / 16)
            local ck2 = MN.ChunkKey(cx, cy)
            cl:Bits("dug", ck2)[(r - cy * 16) * 16 + (c - cx * 16)] = true
            touched[ck2] = true
          end
          local x = math.random()
          if x < 0.15 then dr, dc = 0, (math.random() < 0.5 and 1 or -1)
          elseif x < 0.22 then dr, dc = 1, 0
          elseif x < 0.25 then dr, dc = -1, 0 end
          r, c = math.max(0, math.min(300, r + dr)), math.max(-500, math.min(500, c + dc))
        end
        for k2 in pairs(touched) do cl:Write(k2) end
        local function covered(grain)
          local cov = {}
          for k2 = 1, mp.nRuns do
            local t = mp.runs[k2]
            ck(t:IsShown(), "a map piece in use shows")
          end
          -- the rectangles, back in cells (U.MapRect gives the k-th one in cells)
          for k2 = 1, mp.nRuns do
            local r0, c0, w, h = U.MapRect(k2)
            for rr = r0, r0 + h - 1 do for cc = c0, c0 + w - 1 do cov[rr * 2048 + cc] = true end end
          end
          local miss = 0
          for k2 = 1, n do if not cov[cells[k2]] then miss = miss + 1 end end
          return miss
        end
        m.sv.stats.blocks = m.sv.stats.blocks + n
        U.OpenMap()
        ck(mp.grain == 1 and mp.nRuns <= U.MAP_MAX * 4, "a 40,000-cell mine fits the map at full detail: " .. mp.nRuns .. " rectangles")
        ck(covered() == 0, "every dug cell of it is on the map")
        U.CloseMap()
        -- (v2, step 5) only the pieces something was dug in are made again
        m.claim:SetDug(330, 3, true)
        U.OpenMap()
        ck(mp.rebuilt == 1, "one dug cell: one piece made again: " .. tostring(mp.rebuilt))
        U.CloseMap()
        U.OpenMap()
        ck(mp.rebuilt == 0, "nothing dug: no piece made again")
        U.CloseMap()
        m.claim:SetDug(330, 3, false)
        -- past the cap a piece is made coarser, and still leaves nothing out
        local cap = U.MAP_MAX
        U.MAP_MAX = 150
        U.BuildMapRuns(true)
        U.OpenMap()
        ck(mp.grain > 1, "past the cap: a coarser map: grain " .. mp.grain .. ", " .. mp.nRuns .. " rectangles")
        ck(covered() == 0, "the coarser map still shows every dug cell")
        U.CloseMap()
        U.MAP_MAX = cap
        -- (final review) the whole Map has a cap too: past UM.MAP_TOTAL rectangles every piece is made coarser
        local capT = U.MAP_TOTAL
        U.MAP_TOTAL = 200
        U.BuildMapRuns(true)
        U.OpenMap()
        ck(mp.grain > 1 and mp.nRuns <= 200, "past the Map's cap: coarser: grain " .. mp.grain .. ", " .. mp.nRuns .. " rectangles")
        ck(covered() == 0, "and it still shows every dug cell")
        U.CloseMap()
        U.MAP_TOTAL = capT
        U.BuildMapRuns(true)
        ck(mp.grain == 1, "back under the cap: full detail again")
        T:TestBoost("minereset")
        for _ = 1, 3 do frame(0.05) end
        m = v.m
      end

      ------------------------------------------------ compact: the panel folds into the HUD, the cursor still maps
      -- record the scales and points the code sets (the harness keeps none)
      for _, f in ipairs({ win, v, v.holder }) do
        local orig = f.SetScale
        f.SetScale = function(self, sc) self._sc = sc; if orig then return orig(self, sc) end end
      end
      for _, f in ipairs({ v.grid, v.holder }) do
        local orig = f.SetPoint
        -- (one table each, filled again on every call: the recorder makes no garbage of its own, so the
        -- garbage checks below count only the mine's)
        local pt = {}
        f.SetPoint = function(self, a, rel, b, x, y) pt[1], pt[2] = x or 0, y or 0; self._pt = pt; if orig then return orig(self, a, rel, b, x, y) end end
      end
      v.fR, v.fC = nil, nil   -- (the grid is placed again on the next frame)
      win:SetCompact(true)
      ck(v.compact and v.fs == U.COMPACT_SCALE and v.hud:IsShown() and not v.panel:IsShown(), "compact: the HUD row, no side panel")
      m:Teleport(-1, 5)
      v.snap = true
      for _ = 1, 3 do frame(0.05) end
      local C = T.WIN_COMPACT
      local k = C.CW / 888
      -- the field's scale is the window's, the view's and the holder's, as they were set
      ES = (win._sc or 1) * (v._sc or 1) * (v.holder._sc or 1)
      ck(math.abs(ES - (win._sc or 1) * k * U.COMPACT_SCALE) < 1e-6, "compact: the view is scaled by k and the playfield to the width: " .. ES)
      L0, T0 = 50 / ES, 500 / ES
      -- put the cursor on the middle of the texture that draws a cell (the slot's place on the grid, and the
      -- grid's place as it was set), and the cursor must find that cell
      local function drawnAt(r, c)
        local sl = v.slots[(r - v.baseR) * U.SC + (c - v.baseC) + 1]
        local gp = v.grid._pt
        return gp[1] + sl.x + U.CELL / 2, -(gp[2] + sl.y) + U.CELL / 2
      end
      local dx, dy = drawnAt(m.r + 1, m.c + 1)
      GetCursorPosition = function() return (L0 + dx) * ES, (T0 - dy) * ES end
      cr, cc, inside = U.CursorCell()
      ck(inside and cr == m.r + 1 and cc == m.c + 1, "compact: the cursor finds the cell drawn under it: " .. tostring(cr) .. "," .. tostring(cc))
      held = true
      cursorAt(m.r + 1, m.c)
      v.hit.scripts.OnMouseDown(v.hit, "LeftButton")
      ck(m.swinging and m.sr == m.r + 1 and m.sc == m.c, "compact: a press digs the cell under the cursor")
      held = false
      v.hit.scripts.OnMouseUp(v.hit, "LeftButton")
      for _ = 1, 30 do frame(0.05) end
      -- a drop from a cell flies from where it is drawn: the root point of a cell is the playfield's, scaled
      local gx, gy = U.CellXY(m.r, m.c)
      local rx, ry = U.GridToRoot(gx, gy)
      local hx, hy = drawnAt(m.r, m.c)
      local hp = v.holder._pt
      local fsc = v.holder._sc or 1
      ck(math.abs(rx - (hp[1] + hx) * fsc) < 1e-6 and math.abs(ry - (-hp[2] + hy) * fsc) < 1e-6,
        "compact: drops start where the block is drawn: " .. rx .. "," .. ry .. " vs " .. (hp[1] + hx) * fsc .. "," .. (-hp[2] + hy) * fsc)
      ck(math.abs(v.bagY - (U.HUD_H + U.FIELD_H + U.STATUS_H + 4 + 30) * v.fs) < 1e-6, "compact: the Bag is under the playfield")
      ck(-C.PAGE_Y + (60 + U.COMPACT_VIEW_H) * k <= -C.PAGE_BOTTOM + 8, "compact: the mine fits above the level line: " .. (-C.PAGE_Y + (60 + U.COMPACT_VIEW_H) * k) .. " <= " .. (-C.PAGE_BOTTOM + 8))
      win:SetCompact(false)
      ck(not v.compact and v.fs == 1 and v.panel:IsShown() and not v.hud:IsShown(), "back to the full layout")
      ES, L0, T0 = 1, 100, 600

      ------------------------------------------------ no frames per dig after a warm-up, no garbage per frame
      do
        T:TestBoost("minegoods")
        m:Teleport(-1, 40)
        for _ = 1, 3 do frame(0.05) end
        -- warm-up: a few blocks, drops, floats, a card, a placed ladder
        m:Press(0, 40, "left"); m:Release()
        for _ = 1, 60 do frame(0.05) end
        local n0 = #_frames
        held = true
        m:Press(m.r + 1, m.c, "left")
        for _ = 1, 200 do frame(0.05) end
        m:Release(); held = false
        for _ = 1, 20 do frame(0.05) end
        m:Press(m.r, m.c + 1, "left")
        for _ = 1, 160 do frame(0.05) end
        m:Release()
        m:GoCamp(); for _ = 1, 60 do frame(0.05) end
        m:BackToFace(); for _ = 1, 60 do frame(0.05) end
        local dug = m.sv.stats.blocks
        ck(dug >= 15, "dug a good stretch: " .. dug)
        ck(#_frames == n0, "no frame or texture made while digging: " .. (#_frames - n0) .. " new")
        -- garbage: a cat standing, then walking, with the cursor over the mine (the panel still refreshes
        -- once a second)
        cursorAt(m.r, m.c + 1)
        for _ = 1, 20 do frame(0.05) end
        collectgarbage("collect")
        local kb0 = collectgarbage("count")
        for _ = 1, 100 do frame(0.033) end
        local kb1 = collectgarbage("count")
        ck(kb1 - kb0 < 0.5, string.format("a standing cat makes no garbage: %.2f KB", kb1 - kb0))
        m:Teleport(-1, 60)
        m:Press(-1, 75, "left"); m:Release()
        for _ = 1, 5 do frame(0.033) end
        local seen0 = U.nSeen or 0
        collectgarbage("collect")
        kb0 = collectgarbage("count")
        for _ = 1, 40 do frame(0.033) end
        kb1 = collectgarbage("count")
        -- (the session's seen cells are one table: when the walk takes it past a power of two, Lua moves it into a
        -- table twice the size once, and the old part, 40 bytes a cell, is garbage. Seed 1817343718 took it from
        -- 990 to 1,028 cells here: 41 KB once, not per frame. That one-off growth is not counted)
        local grow = 0
        for p = 4, 24 do if seen0 < 2 ^ p and (U.nSeen or 0) >= 2 ^ p then grow = grow + 2 ^ p * 40 / 1024 end end
        kb1 = kb1 - grow
        -- (measured 0.6 to 3 KB over many seeds: the readout as the hovered cell changes, the panel's refresh
        -- once a second while the cat's place changes what it says, and now and then a chunk made the first
        -- time the view reaches it. The grid's SetPoint recorder above reuses its table, so it adds nothing.)
        ck(kb1 - kb0 < 5, string.format("a walking cat makes (almost) no garbage: %.2f KB", kb1 - kb0))
      end

      ------------------------------------------------ hints and cards: once, and the boost brings them back
      do
        local sv = m.sv
        sv.tips = { dig = true, hold = true, chest = true }
        frame(0.3)
        ck(v.hintText == U.HINTS.lamp, "after the kobold chest: the lamp hint: " .. tostring(v.hintText))
        ck(v.hintW >= #U.HINTS.lamp * 5.4 and v.statusW + v.hintW + 14 <= U.FIELD_W - 12, "the lamp hint gets its width, the readout the rest: " .. v.hintW .. " " .. v.statusW)
        U.Tip(m, "lamp")
        frame(0.3)
        ck(v.hintText ~= U.HINTS.lamp, "placing a lamp ends it")
        ck(sv.seenMats and sv.seenMats.mn_dirt, "the goods whose card was shown are remembered")
        ck(T:TestBoost("minetips") and sv.tips == nil and sv.seenMats == nil, "the boost shows them again")
        -- Go to camp ends the climbing hint (a cat that never climbs would see it for good)
        sv.tips = { dig = true, hold = true, vein = true, chest = true, lamp = true }
        m:Teleport(10, 0); m.claim:SetDug(10, 0, true); m:Teleport(10, 0)
        frame(0.3)
        ck(v.hintText == U.HINTS.climb, "deep down: the climbing hint: " .. tostring(v.hintText))
        m:GoCamp()
        for _ = 1, 50 do frame(0.05) end
        ck(sv.tips.climb and v.hintText == "", "after Go to camp it is done: " .. tostring(v.hintText))
        sv.tips, sv.seenMats = nil, nil
        -- the first-time cards say something for every good the camp makes, and the burrow's candles
        ck(MN.UseLine("mn_candle") and MN.UseLine("mn_candle"):find("Right-click", 1, true), "the candle's card says how to place one")
        ck(not (MN.UseLine("mn_flint") or ""):find("Mortar", 1, true), "Flint is not used for Mortar")
        for _, mt in ipairs(MN.MATS) do
          if mt.group == "bars" then ck(MN.UseLine(mt.key), "a card line for " .. mt.key) end
        end
        ck(T:TestBoost("minesimple") and T.db.ui.mineSimpleDrops and T:TestBoost("minesimple") and not T.db.ui.mineSimpleDrops, "the Simple drops boost")
      end

      ------------------------------------------------ art in use exists (checked below), text
      _mineArt = {}
      for p in pairs(_textures) do local f = p:match("Art\\(mine\\.+)$"); if f then _mineArt[#_mineArt + 1] = f end end
      _mineAtlas = U.ATLAS
      _mineProps = U.PROPS
      v:Close()
      if #fails > 0 then return table.concat(fails, "\n") end
      return "ok"
    '''.replace("SEEDVAL", str(seed)))
    assert r == "ok", "mine screen:\n" + str(r)
    # every texture the screen used exists
    used = list(lua.eval("_mineArt").values())
    assert len(used) >= 10, used
    for f in used:
        path = os.path.join(ROOT, "Art", f.replace("\\", "/") + ("" if f.endswith(".tga") else ".tga"))
        assert os.path.exists(path), "missing art: " + path
    # the atlas layout matches the art script
    src = open(os.path.join(ROOT, "tools", "make_mine_art.py")).read()
    tree = ast.parse(src)
    atlas = props = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id == "ATLAS":
                atlas = ast.literal_eval(node.value)
            if node.targets[0].id == "PROPS":
                props = ast.literal_eval(node.value)
    la = lua.eval("_mineAtlas")
    for layer, cells in atlas.items():
        lc = la[layer]
        got = [(lc[i][1], lc[i][2]) for i in range(1, len(lc) + 1)]
        assert got == list(cells), "atlas %d differs: %s vs %s" % (layer, got, cells)
        assert sum(n for _, n in cells) <= 64
    lp = lua.eval("_mineProps")
    assert [lp[i] for i in range(1, len(lp) + 1)] == props, "props differ"
    # player text: no exclamation marks or em dashes in the screen's strings
    for name in ("UI_MineKit.lua", "UI_Mine.lua", "UI_MinePanel.lua"):
        text = open(os.path.join(ROOT, name), encoding="utf-8").read()
        assert "—" not in text, name + " has an em dash"
        for s in re.findall(r'"((?:[^"\\]|\\.)*)"', text):
            assert "!" not in s, name + ": exclamation mark in " + s
    print("mine screen section: all checks passed")

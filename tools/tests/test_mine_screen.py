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
#   - the readout names the hovered block, its hits (and hits left) and its drops
#   - the side panel: NEXT (Clay Furnace first), the pick card, the depth bar and the things to place
#   - the Map draws the dug tunnels as runs (a shaft is one piece a chunk) and zooms with the wheel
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
      ck((v.statusText or ""):find("Elwynn grass, 1 hit, drops 1 Dirt", 1, true) == 1, "the readout: " .. tostring(v.statusText))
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
      ck(v.haul[1] == "mn_dirt" and v.trip == 1, "the Dirt flew into the Bag and counts: " .. tostring(v.haul[1]) .. " " .. tostring(v.trip))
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
      ck(ls and ls.key == 8000 + 5, "the candle is drawn in its cell")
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
        ck(s:IsShown() and s.count:GetText() == tostring(T:ProfState().mats.mn_malachite) and s.label:GetText() == "Malachite", "its haul slot shows the Bag's count")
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
      ck(v.pickName:GetText() == "Old Kobold Pick" and (v.hitsBelow:GetText() or ""):find("hits", 1, true), "the pick card: " .. tostring(v.hitsBelow:GetText()))
      m.sv.up.pick = 1
      m:Teleport(150, 0)
      m.claim:SetDug(150, 0, true)
      m:Teleport(150, 0)
      U.RefreshPanel()
      ck((v.hitsHere:GetText() or ""):find("Too hard for your pick", 1, true), "two layers too deep: too hard: " .. tostring(v.hitsHere:GetText()))
      ck((v.depthText:GetText() or ""):find("layer 4 of 7", 1, true), "the depth bar: " .. tostring(v.depthText:GetText()))
      m:Teleport(-1, 0)
      ck(T:TestBoost("minepicks"), "every pick")
      U.RefreshPanel()
      ck(v.pickName:GetText() == "Shadowforge Pick", "the pick card follows the pick")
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
        ck(mp.nRuns >= 3 and mp.nRuns <= 8, "a shaft is one piece a chunk, a tunnel a piece a chunk: " .. mp.nRuns)
        ck(mp.catPin:IsShown(), "the cat's pin")
        local z0 = mp.zoom
        mp.frame.scripts.OnMouseWheel(mp.frame, 1)
        ck(mp.zoom == z0 * 2, "the wheel zooms the map")
        local cb = m.sv.stats.blocks
        v.hit.scripts.OnMouseDown(v.hit, "LeftButton")
        ck(m.sv.stats.blocks == cb and not m.swinging, "clicks don't dig through the map")
        mp.frame.scripts.OnMouseDown(mp.frame, "LeftButton")
        ck(not v.mapShown, "a click closes it")
      end

      ------------------------------------------------ compact: the panel folds into the HUD, the cursor still maps
      win:SetCompact(true)
      ck(v.compact and v.fs == U.COMPACT_SCALE and v.hud:IsShown() and not v.panel:IsShown(), "compact: the HUD row, no side panel")
      m:Teleport(-1, 5)
      v.snap = true
      for _ = 1, 3 do frame(0.05) end
      local C = T.WIN_COMPACT
      local k = C.CW / 888
      ES = U.COMPACT_SCALE * k
      L0, T0 = 50 / ES, 500 / ES
      cursorAt(m.r + 1, m.c + 1)
      cr, cc, inside = U.CursorCell()
      ck(inside and cr == m.r + 1 and cc == m.c + 1, "compact: the cursor finds its cell: " .. tostring(cr) .. "," .. tostring(cc))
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
      ck(math.abs(ry - (U.HUD_H + gy - v.fR * U.CELL) * v.fs) < 1e-6 and math.abs(rx - (gx - v.fC * U.CELL) * v.fs) < 1e-6, "compact: drops start where the block is drawn")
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
        -- garbage: a cat standing, then walking, with the cursor over the mine
        v.panelT = 1e9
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
        collectgarbage("collect")
        kb0 = collectgarbage("count")
        for _ = 1, 40 do frame(0.033) end
        kb1 = collectgarbage("count")
        ck(kb1 - kb0 < 4, string.format("a walking cat makes (almost) no garbage: %.2f KB", kb1 - kb0))
        v.panelT = 0
      end

      ------------------------------------------------ hints and cards: once, and the boost brings them back
      do
        local sv = m.sv
        sv.tips = { dig = true, hold = true, chest = true }
        frame(0.3)
        ck(v.hintText == U.HINTS.lamp, "after the kobold chest: the lamp hint: " .. tostring(v.hintText))
        U.Tip(m, "lamp")
        frame(0.3)
        ck(v.hintText ~= U.HINTS.lamp, "placing a lamp ends it")
        ck(sv.seenMats and sv.seenMats.mn_dirt, "the goods whose card was shown are remembered")
        ck(T:TestBoost("minetips") and sv.tips == nil and sv.seenMats == nil, "the boost shows them again")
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

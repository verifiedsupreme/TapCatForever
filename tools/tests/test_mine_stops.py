# 1.9.0 the endless mine, steps 8 and 10 (notes/1.9.0/mine_v2_proposal.md sections 3.5 and 3.6, approved_v2.md): Cart Stops
# and the camp growing into a town.
#   - Cart Stops: closed until the Deep Anvil stands (no fifth button, Go to camp as before); then placed with a right-click
#     like a lamp, up to 12, each 60 Cut Stone and 30 Thorium Bars from the placing cat's Bag, on a floor; a right-click picks
#     one up with everything back (into the cat that picks it up); the save keeps them in order, and a reload keeps them
#   - rides: Go to camp becomes "Go to...", a list of the camp, the face and every stop; a ride is free and (1.9.1) instant
#     at most, along the tunnels or (walled off, too far to search) straight there; leaving from the mine notes the face
#     (1.9.1: Go up becomes Go to..., its first row Gilly's stall up top; every ride is instant behind a short fade)
#   - on screen: the stop in its cell (the old ore cart and a sign), the fifth button and its count, the readout, the list's
#     rows and buttons, a click on the playfield only closes the list, the cards close it; no frames or garbage
#   - the town: Camp, Hamlet (Clay Furnace, Kiln, Mason's Bench, Timber Cabin), Claim Town (Stone Lodge, Dwarven Forge, 6
#     decor), Boomtown (Deep Anvil, 3 Cart Stops, 12 decor), Deep City (Deep 5, 20 decor); each needs the one before; told
#     once (a chat line, the Claim Log, a float); a stage stays; no TapCoins and no pick power (its Trade Gold bonus:
#     test_mine_town_bonus.py)
#   - the town on screen: its pieces west of the mine mouth by stage, only in view; the cart track and the street; the lift
#     tower over the mouth; the lamps and glows; the camp picture grows and its tag names the stage; the Build tab's line;
#     the readouts; the art cells
#   - save repair, the boosts, plain player text
import os, re, struct

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def tga_size(name):
    with open(os.path.join(ROOT, "Art", "mine", name + ".tga"), "rb") as f:
        h = f.read(18)
    return struct.unpack("<HH", h[12:16])


def check(seed, load_addon):
    # the art: the town's eight pieces after the cabinet in camp_build.tga, the track, the stop and the street in props.tga
    assert tga_size("camp_build") == (512, 1024) and tga_size("props") == (256, 256)
    from PIL import Image
    camp = Image.open(os.path.join(ROOT, "Art", "mine", "camp_build.tga")).convert("RGBA")
    for i in range(18, 26):
        cell = camp.crop(((i % 4) * 128, (i // 4) * 128, (i % 4) * 128 + 128, (i // 4) * 128 + 128))
        assert cell.split()[3].getextrema()[1] > 200, "camp_build.tga cell %d is drawn" % i
    props = Image.open(os.path.join(ROOT, "Art", "mine", "props.tga")).convert("RGBA")
    for i in (13, 14, 15):
        cell = props.crop(((i % 4) * 64, (i // 4) * 64, (i % 4) * 64 + 64, (i // 4) * 64 + 64))
        assert cell.split()[3].getextrema()[1] > 200, "props.tga cell %d is drawn" % i
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local MN, U = T.MINE, T.UI.MINE
      local B = MN.B
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local _out = {}
      local function say(kind, t) if t and t ~= "" then _out[#_out + 1] = kind .. "\t" .. t end end
      local printed = {}
      local print0 = T.Print
      T.Print = function(self, m, ...) printed[#printed + 1] = tostring(m); return print0(self, m, ...) end
      local function lastPrint() return printed[#printed] or "" end
      T.db.ui.testMode = true
      T:SetClass("MAGE")
      T:ProfState().gold = 1e12   -- (1.9.1, M4) builds and upgrades take Trade Gold too
      T.db.mine = MN.SaveDefaults(SEEDVAL)
      T:MineForget()
      local sv = T:MineState()
      local m = T:Miner()
      local cl = m.claim
      local mats = T:ProfState().mats
      local function events(kind)
        local list, n = m:PopEvents()
        local out = {}
        for i = 1, n do if list[i].kind == kind then out[#out + 1] = { a = list[i].a, b = list[i].b, r = list[i].r, c = list[i].c } end end
        return out
      end
      -- (the layers' first-reach TapCoins are paid already, so any TapCoins seen here would come from the stops or the town)
      T.db.mineLayerCoins = {}
      for L = 1, 40 do T.db.mineLayerCoins[L] = true end
      local coins0 = T.db.coins

      ------------------------------------------------ 1. the data
      _out[#_out + 1] = "campart\t" .. table.concat(U.CAMP_ART, ",")
      _out[#_out + 1] = "props\t" .. table.concat(U.PROPS, ",")
      local P = MN.PLACE_BY_KEY.stop
      ck(P and P.code == "s" and P.cost.mn_cutstone == 60 and P.cost.mn_bar_thorium == 30 and MN.STOP_MAX == 12, "a Cart Stop: 60 Cut Stone, 30 Thorium Bars, 12 at most")
      ck(#MN.TOWN == 5 and MN.TOWN[1].name == "Camp" and MN.TOWN[2].name == "Hamlet" and MN.TOWN[3].name == "Claim Town"
        and MN.TOWN[4].name == "Boomtown" and MN.TOWN[5].name == "Deep City", "the five stages")
      ck(type(sv.stops) == "table" and #sv.stops == 0 and sv.town == 1, "a new save: no stops, a plain camp")

      ------------------------------------------------ 2. a tunnel with a floor, the stops closed
      local row = 30
      for c = -2, 40 do cl:SetDug(row, c, true) end
      local floorAt = {}
      for c = -2, 40 do if MN.Solid(cl:Cell(row + 1, c)) and cl:Cell(row, c) == 0 then floorAt[#floorAt + 1] = c end end
      ck(#floorAt >= 14, "a tunnel with a floor for the stops: " .. #floorAt)
      local fc = floorAt[2]
      m:Teleport(row, fc)
      m:Select("stop")
      ck(m:CantPlace("stop", row, fc + 1) == "locked" or m:CantPlace("stop", row, fc) == "locked", "closed before the Deep Anvil: " .. tostring(m:CantPlace("stop", row, fc)))
      ck(not m:Place("stop", row, fc) and cl:Item(row, fc) == nil, "nothing placed before the Deep Anvil")
      sv.camp.anvil = 1
      ck(m:CantPlace("stop", row, fc) == "cost", "no goods: " .. tostring(m:CantPlace("stop", row, fc)))
      mats.mn_cutstone, mats.mn_bar_thorium = 60 * 13, 30 * 13
      -- a cell with no floor under it (dig one cell below the tunnel)
      local hole = floorAt[3]
      m:Teleport(row, hole - 1)
      cl:SetDug(row + 1, hole, true)
      ck(m:CantPlace("stop", row, hole) == "floor", "a Cart Stop needs a floor: " .. tostring(m:CantPlace("stop", row, hole)))
      cl:SetDug(row + 1, hole, false)
      m:Teleport(row, fc)
      ck(m:CantPlace("stop", row, fc + 5) == "far", "within 2 cells, like a lamp")
      ck(m:CantPlace("stop", row - 1, fc) == "blocked" or MN.Passable(cl:Cell(row - 1, fc)), "only in an open cell")

      ------------------------------------------------ 3. placing, picking up, the most
      m:PopEvents()
      local cs0, th0 = mats.mn_cutstone, mats.mn_bar_thorium
      ck(m:RightClick(row, fc), "a right-click places a Cart Stop")
      ck(cl:Item(row, fc) == "s" and #sv.stops == 1 and sv.stops[1] == MN.CellKey(row, fc) and MN.StopIndex(sv, row, fc) == 1, "its cell holds it, the save lists it")
      ck(mats.mn_cutstone == cs0 - 60 and mats.mn_bar_thorium == th0 - 30, "it took 60 Cut Stone and 30 Thorium Bars from this cat")
      local ev = events("place")
      ck(#ev == 1 and ev[1].a == "stop", "a place event")
      ck(m:CantPlace("stop", row, fc) == "taken", "one to a cell")
      ck(MN.Passable(cl:Cell(row, fc)) and cl:Way(row, fc) >= 1, "a stop never blocks the tunnel")
      local placed = { fc }
      for i = 3, #floorAt do
        if #placed >= 12 then break end
        local c = floorAt[i]
        m:Teleport(row, c)
        if m:Place("stop", row, c) then placed[#placed + 1] = c end
      end
      ck(#placed == 12 and MN.StopCount(sv) == 12, "12 stops: " .. #placed)
      local extra
      for _, c in ipairs(floorAt) do if cl:Item(row, c) == nil then extra = c end end
      if extra then m:Teleport(row, extra); ck(m:CantPlace("stop", row, extra) == "max", "a 13th: " .. tostring(m:CantPlace("stop", row, extra))) end
      ck(mats.mn_cutstone == cs0 - 720 and mats.mn_bar_thorium == th0 - 360, "12 stops cost 720 Cut Stone and 360 Thorium Bars")
      -- another cat picks one up: everything back, into its own Bag
      T:SetClass("WARRIOR")
      T:ProfState().gold = 1e12   -- (1.9.1, M4) builds and upgrades take Trade Gold too
      local wm = T:ProfState().mats
      local wcs = wm.mn_cutstone or 0
      local c3 = placed[3]
      m:Teleport(row, c3)
      m:PopEvents()
      ck(m:RightClick(row, c3) and cl:Item(row, c3) == nil, "a right-click picks a stop up")
      ck((wm.mn_cutstone or 0) == wcs + 60 and (wm.mn_bar_thorium or 0) >= 30, "everything it cost comes back, to the cat that picks it up")
      ck(MN.StopCount(sv) == 11 and MN.StopIndex(sv, row, placed[4]) == 3, "the list closes up: the 4th is now stop 3")
      local pe = events("pickup")
      ck(#pe == 1 and pe[1].a == "stop", "a pickup event")
      T:SetClass("MAGE")
      T:ProfState().gold = 1e12   -- (1.9.1, M4) builds and upgrades take Trade Gold too
      mats = T:ProfState().mats

      ------------------------------------------------ 4. rides
      local function ride(dest, secs)
        local t = 0
        ck(m:Ride(dest), "a ride to " .. tostring(dest))
        while (m.moving or m.swinging) and t < 5 do m:Step(0.05); t = t + 0.05 end
        return t
      end
      -- the face: a tunnel cell that holds no stop
      local dc
      for c = -2, 40 do if not dc and cl:Item(row, c) == nil and cl:Cell(row, c) == 0 and m:Supported(row, c) then dc = c end end
      m:Teleport(row, dc)
      local s5r, s5c = MN.StopAt(sv, 5)
      local t = ride(5)
      ck(m.r == s5r and m.c == s5c, "Ride: the cat is at stop 5")
      ck(t == 0 and not m.moving, string.format("a ride is instant: %.2f", t))
      ck(sv.face and sv.face[1] == row and sv.face[2] == dc, "leaving from the mine notes the face")
      t = ride("face")
      ck(m.r == row and m.c == dc and t <= 2.05, "Back to the face")
      t = ride("camp")
      ck(m.r == MN.SURFACE and m.c == MN.CAMP_COL and t <= 2.05, "the camp")
      t = ride(1)
      ck(m.r == row and m.c == placed[1], "from the camp to stop 1")
      ck(not m:Ride(99), "no stop 99")
      ck(T.db.coins == coins0, "rides are free")
      -- a stop out of reach of the path search (another tunnel 5,000 columns away): there at once all the same
      local far = 5000
      cl:SetDug(row, far, true); cl:SetDug(row, far + 1, true)
      if not MN.Solid(cl:Cell(row + 1, far)) then cl:SetItem(row + 1, far, "d") end
      m:Teleport(row, far)
      ck(T:TestBoost("minestophere") and cl:Item(row, far) == "s", "boost: a Cart Stop where the cat stands")
      local farI = MN.StopIndex(sv, row, far)
      m:Teleport(row, placed[1])
      t = ride(farI)
      ck(m.r == row and m.c == far and t <= 2.05, string.format("a far stop: there in %.2f s", t))
      -- (review) a trip round the stops comes back to where the cat dug: a ride from a stop, or Go to camp from one, never
      -- moves the face
      m:Teleport(row, dc)
      ride(1)
      ck(sv.face[1] == row and sv.face[2] == dc, "the face is where the cat dug")
      ride(2)
      ck(sv.face[1] == row and sv.face[2] == dc, "a ride from stop 1 to stop 2 keeps the face: " .. sv.face[1] .. "," .. sv.face[2])
      t = ride("face")
      ck(m.r == row and m.c == dc and t <= 2.05, "stop, stop, then Back to the face: where the cat dug")
      ride(3)
      ride("camp")
      ck(sv.face[1] == row and sv.face[2] == dc, "Go to camp from a stop keeps the face")
      ride("face")
      ck(m.r == row and m.c == dc, "face, stop, camp, then Back to the face: where the cat dug")
      -- (review) a stop whose floor goes: the cell under it dug, or the ladder under it picked up. It says so, and no ride
      -- there drops the cat; a ladder under it puts it back in use
      local s2r, s2c = MN.StopAt(sv, 2)
      m:Teleport(s2r, s2c)
      m:PopEvents()
      local fid = cl:Cell(s2r + 1, s2c)
      ck(MN.Diggable(fid), "the floor under stop 2 can be dug")
      m:Break(s2r + 1, s2c, fid)
      local fe = events("stopfloor")
      ck(#fe == 1 and fe[1].a == 2 and fe[1].r == s2r and fe[1].c == s2c, "the stop says it lost its floor")
      ck(not MN.StopHeld(m, 2) and MN.StopHeld(m, 1), "stop 2 has no floor, stop 1 has")
      m:Teleport(row, dc)
      local ok2, why2 = m:Ride(2)
      ck(not ok2 and why2 == "floor" and m.r == row and m.c == dc and not m.moving, "no ride to a stop with no floor: " .. tostring(why2))
      ck(sv.face[1] == row and sv.face[2] == dc, "nor does it move the face")
      ck(U.Readout(m, s2r, s2c, true):find("no floor", 1, true), "its readout says so")
      say("readout", U.Readout(m, s2r, s2c, true))
      m:Teleport(s2r, s2c)
      ck(m:Place("ladder", s2r + 1, s2c) and MN.StopHeld(m, 2), "a ladder under it holds it")
      m:Teleport(row, dc)
      t = ride(2)
      ck(m.r == s2r and m.c == s2c, "and the ride is back: the cat stands at stop 2")
      m:PopEvents()
      ck(m:RightClick(s2r + 1, s2c) and not cl:Ladder(s2r + 1, s2c), "the ladder picked up again")
      fe = events("stopfloor")
      ck(#fe == 1 and fe[1].a == 2, "the stop says it lost its floor again")
      cl:SetDug(s2r + 1, s2c, false)
      ck(MN.StopHeld(m, 2), "(its floor back for what follows)")
      m:PopEvents()
      -- (review) a stop in a cell that is no open tunnel (a broken or edited save) goes when the claim loads, paying nothing
      local rockR, rockC = row + 4, placed[1]
      while cl:Cell(rockR, rockC) == 0 do rockR = rockR + 1 end
      local rk = MN.CellKey(rockR, rockC)
      sv.items[rk] = "s"; sv.stops[#sv.stops + 1] = rk
      local n0s, cs1 = MN.StopCount(sv), mats.mn_cutstone
      ck(MN.StopsCheckCells(m) and MN.StopCount(sv) == n0s - 1 and sv.items[rk] == nil and mats.mn_cutstone == cs1, "a stop in rock goes, with nothing paid back")
      ck(not MN.StopsCheckCells(m), "the good ones stay")

      ------------------------------------------------ 5. the save keeps them; repair
      local copy = {}
      for k, x in pairs(sv) do copy[k] = x end
      copy.stops = { sv.stops[1], sv.stops[1], 12345, "x", MN.CellKey(row, placed[2]) }
      copy.items = {}
      for k, x in pairs(sv.items) do copy.items[k] = x end
      copy.items[MN.CellKey(77, 7)] = "s"
      MN.SaveRepair(copy)
      ck(copy.stops[1] == sv.stops[1] and copy.stops[2] == MN.CellKey(row, placed[2]), "repair keeps the order of the good ones")
      local seen, dup = {}, false
      for _, k in ipairs(copy.stops) do if seen[k] then dup = true end; seen[k] = true; ck(copy.items[k] == "s", "every stop's cell holds it") end
      ck(not dup and #copy.stops == MN.STOP_MAX, "no twice, a lost stop rejoins, 12 at most: " .. #copy.stops)
      local nS = 0
      for _, x in pairs(copy.items) do if x == "s" then nS = nS + 1 end end
      ck(nS == MN.STOP_MAX, "a stop past the most leaves the save: " .. nS)
      local j = { stops = "junk", items = { [MN.CellKey(3, 3)] = "s" }, town = "x", camp = { home = 1 } }
      for k, x in pairs(MN.SaveDefaults(1)) do if j[k] == nil then j[k] = x end end
      j.stops = "junk"; j.town = 0 / 0
      -- (review) stops outside the mine: past every key, in the sky, far past the deepest row
      j.items[math.huge] = "s"; j.items[-math.huge] = "s"; j.items[MN.CellKey(-5, 3)] = "s"; j.items[MN.CellKey(2 ^ 30, 3)] = "s"
      MN.SaveRepair(j)
      ck(type(j.stops) == "table" and j.stops[1] == MN.CellKey(3, 3) and #j.stops == 1 and j.town == 1, "junk repaired: " .. #j.stops)
      ck(j.items[math.huge] == nil and j.items[-math.huge] == nil and j.items[MN.CellKey(-5, 3)] == nil and j.items[MN.CellKey(2 ^ 30, 3)] == nil,
        "a stop outside the mine leaves the save")
      local old = MN.SaveDefaults(2)
      old.stops, old.town = nil, nil
      old.camp.smelter, old.camp.kiln, old.camp.mason, old.camp.home = 3, 1, 1, 3
      old.decor = { lamp_post = 6 }
      MN.SaveRepair(old)
      ck(old.town == 3 and type(old.stops) == "table", "a save from before the town starts at the stage it has met: " .. tostring(old.town))
      -- a reload keeps them
      local keep = MN.StopCount(sv)
      T:MineForget(); sv = T:MineState(); m = T:Miner(); cl = m.claim
      ck(MN.StopCount(sv) == keep and cl:Item(MN.StopAt(sv, 1)) == "s", "a reload keeps the stops")

      ------------------------------------------------ 6. the town: the stages, each needing the one before
      T.db.mine = MN.SaveDefaults(SEEDVAL); T:MineForget()
      sv = T:MineState(); m = T:Miner(); cl = m.claim
      local function stage() return MN.TownStage(sv) end
      ck(stage() == 1 and not MN.TownCheck(T, sv, m), "a new camp")
      say("townline", MN.TownLine(sv))
      ck(MN.TownLine(sv) == "Next, Hamlet (+1%): the Clay Furnace, Kiln, Mason's Bench and Timber Cabin.", "a new camp's line: " .. MN.TownLine(sv))
      -- (final review) the Camp board's line over it says what the town gives the professions
      ck(MN.TownSubLine(sv) == "A camp for now. As it grows, every cat's professions earn more Trade Gold.", "a new camp's sub line: " .. MN.TownSubLine(sv))
      sv.camp.smelter, sv.camp.kiln, sv.camp.mason = 1, 1, 1
      ck(not MN.TownCheck(T, sv, m) and stage() == 1, "the Timber Cabin still to come: a camp")
      local miss = {}
      local n = MN.TownMissing(sv, 2, miss)
      ck(n == 1 and miss[1] == "the Timber Cabin", "Hamlet needs the Timber Cabin: " .. table.concat(miss, ", ", 1, n))
      say("townline", MN.TownLine(sv))
      m:PopEvents(); printed = {}
      -- the real path: the Timber Cabin handed in and built at the camp (MineCamp.lua's finish)
      local def, why = MN.Project(sv, "b:home:2")
      ck(def and not why, "the Timber Cabin can be built: " .. tostring(why))
      for k, x in pairs(MN.ProjectCost(sv, def)) do T:ProfState().mats[k] = (T:ProfState().mats[k] or 0) + x end
      printed = {}
      local handed, done = T:MineHandIn("b:home:2")
      ck(done and sv.camp.home == 2 and stage() == 2, "the Timber Cabin built: a Hamlet " .. tostring(stage()))
      local told = false
      for _, p in ipairs(printed) do if p:find("Your camp has grown into a Hamlet: a well, a second cabin and a cart track, west of the mine mouth.", 1, true) then told = true end say("chat", p) end
      ck(told, "told in chat")
      local tev = events("town")
      ck(#tev == 1 and tev[1].a == 2, "a town event")
      ck(table.concat(sv.journal.log, "\n"):find("The camp grew into a Hamlet.", 1, true), "a line in the Claim Log")
      ck(not MN.TownCheck(T, sv, m), "told once")
      say("townline", MN.TownLine(sv))
      ck(MN.TownLine(sv) == "Next, Claim Town (+2%): the Stone Lodge, Dwarven Forge and 6 more decor." and
        MN.TownSubLine(sv) == "Your Hamlet gives every cat's professions +1% Trade Gold.", "a Hamlet's lines: " .. MN.TownLine(sv) .. " / " .. MN.TownSubLine(sv))
      -- Claim Town: the Stone Lodge, the Dwarven Forge and 6 decor
      sv.camp.home, sv.camp.smelter = 3, 3
      sv.decor = { lamp_post = 5 }
      n = MN.TownMissing(sv, 3, miss)
      ck(n == 1 and miss[1] == "1 more decor", "Claim Town: one more decor: " .. table.concat(miss, ", ", 1, n))
      say("townline", MN.TownLine(sv))
      ck(not MN.TownCheck(T, sv, m), "5 decor: not yet")
      sv.decor["wd:2"] = 1
      ck(MN.DecorCount(sv) == 6 and MN.TownCheck(T, sv, m) == 3, "6 decor (a Wonder counts): Claim Town")
      say("townline", MN.TownLine(sv))
      -- Boomtown: the Deep Anvil, 3 Cart Stops and 12 decor; Deep City: Deep 5 and 20 decor, all at once from Claim Town
      sv.decor.lamp_post = 30
      sv.reached[MN.NAMED + 5] = true
      ck(not MN.TownCheck(T, sv, m) and stage() == 3, "Deep City waits for Boomtown")
      n = MN.TownMissing(sv, 4, miss)
      ck(n == 2 and miss[1] == "the Deep Anvil" and miss[2] == "3 more Cart Stops", "Boomtown: " .. table.concat(miss, ", ", 1, n))
      say("townline", MN.TownLine(sv))
      sv.camp.anvil = 1
      mats = T:ProfState().mats
      mats.mn_cutstone, mats.mn_bar_thorium = 600, 300
      local row2 = 30
      for c = -2, 40 do cl:SetDug(row2, c, true) end
      local k = 0
      printed = {}
      for c = -2, 40 do
        if k < 3 and MN.Solid(cl:Cell(row2 + 1, c)) then
          m:Teleport(row2, c)
          if m:Place("stop", row2, c) then k = k + 1 end
        end
      end
      ck(k == 3 and stage() == 5, "the third Cart Stop: Boomtown, and Deep City at once: " .. stage())
      local grew = 0
      for _, p in ipairs(printed) do if p:find("Your camp has grown into", 1, true) then grew = grew + 1; say("chat", p) end end
      ck(grew == 1 and lastPrint():find("Deep City", 1, true), "one line for the stage it grew to")
      for _, t2 in ipairs(MN.TOWN) do
        local line = string.format("Your camp has grown into %s: %s.", t2.a, t2.adds or "")
        local _, mouths = line:gsub("mine mouth", "")
        ck(mouths <= 1, "the mine mouth once a line: " .. line)
        say("chat", line)
      end
      say("townline", MN.TownLine(sv))
      for i = 1, #MN.TOWN do sv.town = i; say("townline", MN.TownLine(sv)); say("townsub", MN.TownSubLine(sv)) end
      sv.town = 5
      -- a stage stays
      for i = MN.StopCount(sv), 1, -1 do local r2, c2 = MN.StopAt(sv, i); m:Teleport(r2, c2); m:RightClick(r2, c2) end
      ck(MN.StopCount(sv) == 0 and stage() == 5, "picking the stops up never takes the town down")
      MN.SaveRepair(sv)
      ck(stage() == 5, "nor does a reload")
      ck(T.db.coins == coins0, "the town pays no TapCoins")
      local p0 = m:Power(1)
      sv.town = 1
      ck(m:Power(1) == p0, "the town gives the pick no power")
      sv.town = 5

      ------------------------------------------------ 7. on screen: the stops
      T.db.mine = MN.SaveDefaults(SEEDVAL); T:MineForget()
      sv = T:MineState(); m = T:Miner(); cl = m.claim
      T:OpenMine()
      local v = U.v
      local function frame(e) _clock = _clock + e; v.scripts.OnUpdate(v, e) end
      for _ = 1, 3 do frame(0.05) end
      ck(not v.items[5]:IsShown() and v.items[4]:IsShown(), "no fifth button before the Deep Anvil")
      ck(v.btnCamp:GetText() == "Go up", "Go up as before")
      v.btnCamp.scripts.OnClick(v.btnCamp)
      ck(v.gillyShown and not v.goShown, "Go up opens Gilly's card, no list")
      U.CloseGilly()
      ck(T:TestBoost("minestops") and MN.StopsOpen(sv) and m.selected == "stop", "boost: the Deep Anvil and the goods for 12")
      v.panelDirty = true
      for _ = 1, 3 do frame(0.05) end
      ck(v.items[5]:IsShown() and v.btnCamp:GetText() == "Go to...", "the fifth button, and Go to...")
      ck(v.itemsOpen and v.hudItems[5]:IsShown(), "laid out for five, the compact HUD too")
      ck(8 + 4 * 40 + 36 <= U.PANEL.w - 6, "five buttons fit the side panel")
      ck(v.items[5].count:GetText() == "0/12", "its count: " .. tostring(v.items[5].count:GetText()))
      GameTooltip = GameTooltip or CreateFrame("GameTooltip", "GameTooltip", UIParent, "GameTooltipTemplate")
      -- place one by the screen's right-click
      for c = -2, 40 do cl:SetDug(row, c, true) end
      local sc
      for c = 2, 40 do if not sc and MN.Solid(cl:Cell(row + 1, c)) and MN.Solid(cl:Cell(row + 1, c + 1)) then sc = c end end
      m:Teleport(row, sc)
      v.dirty = true
      for _ = 1, 3 do frame(0.05) end
      U.CursorCell = function() return row, sc + 1, true end
      v.hit.scripts.OnMouseDown(v.hit, "RightButton")
      ck(cl:Item(row, sc + 1) == "s", "a right-click on the playfield places a Cart Stop")
      for _ = 1, 3 do frame(0.05) end
      local ls = v.slots[(row - v.baseR) * U.SC + (sc + 1 - v.baseC) + 1]
      local stopI
      for i2, k2 in ipairs(U.PROPS) do if k2 == "cartstop" then stopI = i2 - 1 end end
      ck(ls and ls.key == U.F_PROPS * 1000 + stopI, "the stop is drawn in its cell (the ore cart and its sign)")
      ck(v.items[5].count:GetText() == "1/12", "the count: " .. tostring(v.items[5].count:GetText()))
      local ro = U.Readout(m, row, sc + 1, true)
      ck(ro:find("^Cart Stop 1, row 30") ~= nil, "the readout: " .. ro)
      say("readout", ro)
      for _, why in ipairs({ "locked", "max", "floor", "cost" }) do say("cant", U.CANT_PLACE[why]) end
      -- the list
      m:Teleport(row, sc - 1)
      cl:SetDug(row, sc - 1, true)
      m:Teleport(-1, MN.CAMP_COL)
      sv.face = { row, sc - 1 }
      v.btnCamp.scripts.OnClick(v.btnCamp)
      local L = v.go
      ck(v.goShown and L.frame:IsShown(), "Go to... opens the list")
      ck(L.rows[1].dest == "up" and L.rows[2].dest == "face" and L.rows[3].dest == 1 and not L.rows[4]:IsShown(), "Gilly's stall up top, the face, the stop")
      for i = 1, 3 do say("gorow", L.rows[i].text:GetText()) end
      say("gotitle", L.title:GetText()); say("gonote", L.note:GetText())
      L.rows[3].scripts.OnClick(L.rows[3])
      -- (1.9.1) instant behind the fade: out, the cat is there at black, back in
      ck(not v.goShown and v.tripPhase == "out" and m.r == -1, "a row starts the trip and closes the list")
      for _ = 1, 7 do frame(0.05) end
      ck(v.tripPhase == "in" and m.r == row and m.c == sc + 1, "at full black the cat is at the stop")
      for _ = 1, 7 do frame(0.05) end
      ck(v.tripPhase == nil and not v.fade:IsShown(), "and the screen is back")
      ck(m.r == row and m.c == sc + 1, "the cat rode to the stop")
      v.btnCamp.scripts.OnClick(v.btnCamp)
      ck(v.goShown, "open again")
      local b0 = sv.stats.blocks
      U.CursorCell = function() return row, sc + 2, true end
      v.hit.scripts.OnMouseDown(v.hit, "LeftButton")
      ck(not v.goShown and not m.swinging and sv.stats.blocks == b0, "a click on the playfield only closes the list")
      v.btnCamp.scripts.OnClick(v.btnCamp)
      U.OpenJournal()
      ck(not v.goShown, "a card closes the list")
      U.CloseJournal()
      v.btnCamp.scripts.OnClick(v.btnCamp)
      L.rows[1].scripts.OnClick(L.rows[1])
      for _ = 1, 15 do frame(0.05) end
      ck(v.gillyShown and m.r == MN.SURFACE and m.c == MN.GILLY_STAND, "the first row: up to Gilly's stall, and her card opens")
      U.CloseGilly()
      -- no stops yet but open: a hint row
      T:TestBoost("minestopsreset")
      ck(MN.StopCount(sv) == 0 and cl:Item(row, sc + 1) == nil, "boost: every stop picked up")
      ck(T:TestBoost("minegolist") and v.goShown and L.hint:IsShown(), "boost: the list, with a hint when there are no stops")
      say("gohint", L.hint:GetText())
      U.CloseGo()
      -- 12 stops: the list's 14 rows fit
      for c = -2, 40 do cl:SetDug(row + 1, c, false) end
      local nn = 0
      for c = -2, 40 do
        if nn < 12 and MN.Solid(cl:Cell(row + 1, c)) and cl:Item(row, c) == nil then
          m:Teleport(row, c); if T:TestBoost("minestophere") then nn = nn + 1 end
        end
      end
      ck(MN.StopCount(sv) == 12, "12 stops for the list: " .. MN.StopCount(sv))
      U.OpenGo()
      ck(L.rows[14]:IsShown() and L.rows[14].dest == 12, "the 12th stop is the 14th row")
      for i = 1, 14 do say("gorow", L.rows[i].text:GetText()) end
      U.CloseGo()
      -- no frames made, no garbage
      do
        for _ = 1, 3 do U.OpenGo(); U.CloseGo() end
        local n0 = #_frames
        for _ = 1, 5 do U.OpenGo(); U.CloseGo() end
        v.panelDirty = true
        for _ = 1, 10 do frame(0.05) end
        ck(#_frames == n0, "the list and the stops make no frames once built: " .. (#_frames - n0))
      end

      ------------------------------------------------ 8. on screen: the town
      local surf = v.campSurf
      local TW = surf.town
      -- (the mock keeps no points) where the mouth and the lift tower are put along the grid
      for _, t2 in ipairs({ surf.mouth, TW.lift }) do
        local set0 = t2.SetPoint
        t2.SetPoint = function(self, a, rel, b, x, y) self.px = x; return set0(self, a, rel, b, x, y) end
      end
      local function placeAt(c) m:Teleport(-1, c); v.dirty = true; for _ = 1, 4 do frame(0.05) end end
      local campPic
      sv.town = 1; T.mineCampRev = (T.mineCampRev or 0) + 1
      placeAt(-34)
      local anyPiece = false
      for _, t2 in ipairs(TW.pieces) do if t2:IsShown() then anyPiece = true end end
      ck(not anyPiece and TW.nRail == 0 and not TW.lift:IsShown(), "a plain camp: nothing west of the cabinet, no track")
      for st = 2, 5 do
        sv.town = st; T.mineCampRev = T.mineCampRev + 1
        placeAt(-34)
        local shown = {}
        for i, p in ipairs(U.TOWN_PIECES) do if TW.pieces[i]:IsShown() then shown[p[2]] = true end end
        ck(shown.cabin2 and TW.nRail > 0, st .. ": the second cabin and the track")
        ck((st >= 3) == (shown.chapel == true) and (st >= 3) == (TW.nStreet > 0), st .. ": the chapel and the street from Claim Town")
        ck((st >= 4) == (shown.saloon == true), st .. ": the saloon from Boomtown")
        ck((st >= 5) == (shown.halls == true), st .. ": the halls at Deep City")
        local lamps = 0
        for _, t2 in ipairs(TW.lamps) do if t2:IsShown() then lamps = lamps + 1 end end
        ck((st >= 3) == (lamps > 0), st .. ": the lamp-lit street")
        ck(TW.nRail <= U.SC + 4 and TW.nStreet <= U.SC + 4, "the track and the street: only the columns in view")
        local tro = U.CampReadout(-1, -29)
        ck(tro and tro:find("second cabin, part of your", 1, true), "the readout over the second cabin: " .. tostring(tro))
        say("readout", tro)
        placeAt(MN.MOUTH_COL)
        ck((st >= 4) == TW.lift:IsShown(), st .. ": the lift tower over the mouth from Boomtown")
        -- (review) the mine mouth is drawn once, at its own column, so the tower stands over it
        ck(surf.mouth:IsShown() and surf.mouth.px and math.abs(surf.mouth.px - (MN.MOUTH_COL - v.baseC + 0.5) * U.CELL) < 0.01,
          "the mine mouth at its column: " .. tostring(surf.mouth.px))
        if st >= 4 then ck(TW.lift.px and math.abs(TW.lift.px - surf.mouth.px) < 0.01, "the lift tower right over it") end
        if st >= 4 then local lro = U.CampReadout(-2, MN.MOUTH_COL); ck(lro and lro:find("lift tower", 1, true), "its readout"); say("readout", lro) end
        local glow = TW.glows[1]:IsShown()
        placeAt(-7)
        ck((st >= 5) == TW.glows[1]:IsShown(), st .. ": the big forge glow at Deep City")
        -- the camp picture (the Bag's Mine section has it; (1.9.1, M5) the side panel's goal card took its place)
        campPic = campPic or U.NewCampPicture(v.panel, 204, 88)
        campPic:Refresh(sv)
        local pic = 0
        for i, q in ipairs(U.PIC_TOWN) do
          if campPic.town[i]:IsShown() then pic = pic + 1 end
          ck(campPic.town[i]:IsShown() == (st >= q[1]), st .. ": the picture's " .. q[2])
        end
        U.OpenCamp("build")
        say("head", v.camp.head:GetText())
        ck(v.camp.head:GetText() == MN.TownLine(sv), "the Build tab says the stage")
        U.CloseCamp()
      end
      placeAt(-36)
      ck(not surf.mouth:IsShown(), "in the town, west of the camp: no mine mouth in view")
      placeAt(-200)
      anyPiece = false
      for _, t2 in ipairs(TW.pieces) do if t2:IsShown() then anyPiece = true end end
      ck(not anyPiece and TW.nRail == 0, "far west of the town: nothing of it drawn")
      ck(T:TestBoost("minetownreset") and MN.TownStage(sv) == 1, "boost: a plain camp again")
      ck(T:TestBoost("minetownnext") and MN.TownStage(sv) == 2, "boost: the next stage")
      ck(T:TestBoost("minetownall") and MN.TownStage(sv) == 5 and not T:TestBoost("minetownnext"), "boost: Deep City, and no stage after it")
      v.panelDirty = true; frame(0.05)
      -- the town event's float
      m:Emit("town", m.r, m.c, 4)
      frame(0.05)
      -- no frames, no garbage in the town
      do
        placeAt(-36)
        local n0 = #_frames
        for st = 1, 5 do sv.town = st; T.mineCampRev = T.mineCampRev + 1; frame(0.05); v.dirty = true; frame(0.05) end
        for c = -40, -30 do m:Teleport(-1, c); frame(0.05) end
        ck(#_frames == n0, "the town makes no frames: " .. (#_frames - n0))
        for _ = 1, 10 do frame(0.05) end
        collectgarbage("collect")
        local kb0 = collectgarbage("count")
        for _ = 1, 100 do frame(0.033) end
        local kb1 = collectgarbage("count")
        ck(kb1 - kb0 < 0.5, string.format("a cat standing in the town with its glows makes no garbage: %.2f KB", kb1 - kb0))
      end
      v:Close()
      T.Print = print0
      if #fails > 0 then return table.concat(fails, "\n") end
      return "ok\n" .. table.concat(_out, "\n")
    '''.replace("SEEDVAL", str(seed * 7 + 3)))
    assert r.startswith("ok\n"), "mine stops:\n" + str(r)
    import importlib, sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    est_width = importlib.import_module("test_harness").est_width
    rows = [ln.split("\t", 1) for ln in r.split("\n")[1:]]
    small = 10 / 12
    seen = set()
    # the screen's atlas layouts are the art tool's (tools/make_mine_art.py, tools/mine_town_art.py)
    mma = importlib.import_module("make_mine_art")
    for kind, t in rows:
        if kind == "campart":
            assert t.split(",") == mma.CAMP_ART, "UM.CAMP_ART is make_mine_art.CAMP_ART: %r" % t
        elif kind == "props":
            assert t.split(",") == mma.PROPS, "UM.PROPS is make_mine_art.PROPS: %r" % t
    rows = [(k, t) for k, t in rows if k not in ("campart", "props")]
    for kind, t in rows:
        seen.add(kind)
        for bad in ("!", "—", "Too hard", "test mode", "Test mode", "Test:"):
            assert bad not in t, "plain player text: %r" % t
        low = t.lower()
        for w in ("timer", "energy", "stamina", "geode", "mini-game", "hazard"):
            assert w not in low, "no %s in the player text: %r" % (w, t)
        if kind == "head":
            assert est_width(t) * small <= 460, "the Build tab's line fits its 504 px with room to spare: %r is about %.0f" % (t, est_width(t) * small)
        elif kind == "townline":
            assert est_width(t) * small <= 460, "a town line fits the Build tab's 504 px with room to spare: %r is about %.0f" % (t, est_width(t) * small)
        elif kind == "townsub":
            assert est_width(t) * small <= 420, "the Camp board's town line fits its 430 px: %r is about %.0f" % (t, est_width(t) * small)
        elif kind == "gorow":
            assert est_width(t) * small <= 270, "a Go to row fits its 270 px: %r is about %.0f" % (t, est_width(t) * small)
        elif kind == "gohint":
            assert est_width(t) * small <= 296, "the list's hint fits: %r" % t
        elif kind == "readout":
            assert est_width(t) * small <= 600, "a readout fits the status line: %r" % t
    assert {"townline", "townsub", "chat", "readout", "gorow", "head", "gohint", "cant"} <= seen, seen
    # player text in the new files: no exclamation marks, no em dashes, test mode never named, no removed feature
    for name in ("MineStops.lua", "UI_MineTown.lua"):
        text = open(os.path.join(ROOT, name), encoding="utf-8").read()
        assert "—" not in text, name + " has an em dash"
        for s in re.findall(r'"((?:[^"\\]|\\.)*)"', text):
            assert "!" not in s, name + ": exclamation mark in " + s
            low = s.lower()
            assert "test mode" not in low and "too hard" not in low, name + ": " + s
            for w in ("geode", "stamina", "energy", "mini-game", "timer", "hazard", "creature"):
                assert w not in low, name + ": " + w + " in " + s
    print("mine stops and town section (Cart Stops with the Deep Anvil: 12 at most, 60 Cut Stone and 30 Thorium Bars, a floor, "
          "picked up with everything back; instant rides to the camp, the face and every stop, far ones too; the "
          "save and its repair; the Go to list; the town's five stages, each after the one before, told once, staying, with "
          "its Trade Gold bonus; its pieces, track, street, lamps, lift tower and glows by stage and in view; the camp picture and its tag; the "
          "Build tab's line; no frames or garbage; the boosts; plain text): all checks passed")

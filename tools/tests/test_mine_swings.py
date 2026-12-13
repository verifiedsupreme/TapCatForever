# 1.9.0 the endless mine, step 1 (notes/1.9.0/mine_v2_proposal.md section 1): no "Too hard for your pick".
#   - the label and its rule are gone from the game (MN.TooHard, MN.N.TOO_HARD, every player text); a block
#     takes its real swings, ceil(H / power), however many
#   - the readout says swings, swings left and, over 12 swings, about how long they take ("104 swings, about
#     40 s"); counts read "6,017" and "2.1 million", times "about 35 minutes"
#   - a block of more than 12 swings gets a ring that fills and a count ("31 / 104"); the three crack stages
#     spread over the block's swings
#   - the cracks are remembered: the last 16 blocks hit this session keep their swings (step aside and come
#     back), and the one the cat was working on is saved (sv.wear) and comes back after a reload
#   - one press still digs at most 12 blocks (HOLD_MAX unchanged)
#   - the panel's hit lines: "Here: 5-7 swings." and "Below, <layer>: 7-8 swings."
#   - test mode: the boost that forgets the cracks
import os, re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")

SER = r'''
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
function _dbString() setmetatable(TapCatForeverDB, nil); return _ser(TapCatForeverDB) end
'''


def check(seed, load_addon):
    # 1. no "too hard" text anywhere in the addon's code
    for fn in os.listdir(ROOT):
        if fn.endswith(".lua"):
            src = open(os.path.join(ROOT, fn), encoding="utf-8").read()
            assert not re.search(r"too hard for your pick", src, re.I), "no Too hard label in " + fn
            assert "TooHard" not in src and "TOO_HARD" not in src, "no too hard rule in " + fn

    lua = load_addon()
    lua.execute(SER)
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
      ck(MN.TooHard == nil and MN.N.TOO_HARD == nil, "no too hard rule")
      ck(MN.N.HOLD_MAX == 12 and MN.N.RING == 12 and MN.N.WEAR == 16, "one press: 12 blocks at most; the ring over 12 swings; 16 blocks remembered")

      -- 2. the numbers the player reads (the real comma rule, not the test's BreakUpLargeNumbers)
      local bu = BreakUpLargeNumbers
      BreakUpLargeNumbers = nil
      ck(U.Count(96) == "96" and U.Count(6017) == "6,017" and U.Count(2100000) == "2.1 million" and U.Count(3000000) == "3 million",
        "counts: " .. U.Count(6017) .. " / " .. U.Count(2100000) .. " / " .. U.Count(3000000))
      ck(U.TimeText(104 * 0.4) == "about 40 s" and U.TimeText(35 * 60) == "about 35 minutes" and U.TimeText(415 * 0.4) == "about 3 minutes"
        and U.TimeText(60670 * 0.4) == "about 7 hours" and U.TimeText(3) == "about 5 s" and U.TimeText(61) == "about 1 minute",
        "times: " .. U.TimeText(104 * 0.4) .. " / " .. U.TimeText(35 * 60) .. " / " .. U.TimeText(60670 * 0.4))
      ck(U.SwingsText(1) == "1 swing" and U.SwingsText(6017) == "6,017 swings", "swing words")
      BreakUpLargeNumbers = bu

      -- 3. the Old Kobold Pick in Blackrock Depths: 104 swings and a readout that says how long
      T:TestBoost("minebottom")
      local m = T:Miner()
      local cl = m.claim
      ck(m.sv.up.pick == 1 and cl:LayerAt(m.r, m.c) == 7, "the kobold pick in Blackrock Depths: row " .. m.r)
      -- the block beside the cat that is plain Blackrock (the shaft's ladder holds the cat)
      local br, bc
      for _, dc in ipairs({ 1, -1 }) do
        if not br and cl:Cell(m.r, m.c + dc) == B.blackrock then br, bc = m.r, m.c + dc end
      end
      -- (some worlds have ore, a gem or a cave on both sides of the shaft: then the cell to the right is made Blackrock)
      br, bc = br or m.r, bc or m.c + 1
      if cl:Cell(br, bc) ~= B.blackrock then
        -- (a test stamp when the cell beside the shaft is ore, a gem or open)
        local ch = cl.world:Chunk(math.floor(bc / 16), math.floor(br / 16))
        ch.cells[(br - math.floor(br / 16) * 16) * 16 + (bc - math.floor(bc / 16) * 16)] = B.blackrock
      end
      local hits = m:HitsAt(br, bc)
      local H = MN.BlockH(B.blackrock, br, 7)
      ck(hits == math.ceil(H / MN.Power(1, 0) - 1e-9) and hits >= 104, "its real swings, however many: " .. hits)
      local name, h2, third = m:Describe(br, bc)
      ck(name == "Blackrock" and h2 == hits and third == nil, "Describe: name and swings, nothing else")
      local line = U.Readout(m, br, bc, true)
      ck(line:find("^Blackrock, " .. hits .. " swings, about %d+ s, drops 1 Blackrock Chunk$"), "the readout says swings and time: " .. line)
      ck(not line:lower():find("too hard", 1, true), "no too hard")

      -- 4. swinging at it: cracks spread over its swings, the ring and the count, the readout counts down
      T:ToggleWindow()
      U.Open()
      local v = U.v
      local function frame(e) _clock = _clock + e; v.scripts.OnUpdate(v, e) end
      for _ = 1, 5 do frame(0.05) end
      local function swing(n)
        for _ = 1, n do
          m:Press(br, bc, "left"); m:Release()
          for _ = 1, 20 do if not m:Busy() then break end; frame(0.05) end
          frame(0.01)
        end
      end
      swing(1)
      local slot = v.slots[(br - v.baseR) * U.SC + (bc - v.baseC) + 1]
      ck(m.dmg == 1 and m:DamageAt(br, bc) == 1, "one swing in: " .. tostring(m.dmg))
      ck(slot and slot.ck == 1, "crack stage 1 after one swing of " .. hits)
      ck(v.ring:IsShown() and v.count:IsShown() and v.count:GetText() == "1 / " .. hits, "the ring and the count: " .. tostring(v.count:GetText()))
      ck(v.ringFrame == 1, "the ring starts to fill: " .. tostring(v.ringFrame))
      swing(40)
      ck(m.dmg == 41 and slot.ck == 2 and v.count:GetText() == "41 / " .. hits, "a third of the way: crack stage 2, the count ticks: " .. tostring(v.count:GetText()) .. " " .. tostring(slot.ck))
      ck(v.ringFrame == math.floor(15 * 41 / hits), "the ring fills with the swings: " .. tostring(v.ringFrame))
      line = U.Readout(m, br, bc, true)
      ck(line:find("(" .. (hits - 41) .. " left), about", 1, true), "the readout counts down: " .. line)
      ck(m.sv.wear and m.sv.wear[1] == br and m.sv.wear[2] == bc and m.sv.wear[3] == 41, "the block the cat works on is saved")
      -- the ring and the count make nothing a frame (they change only with a swing)
      for _ = 1, 10 do frame(0.05) end
      collectgarbage("collect"); collectgarbage("stop")
      local kb = collectgarbage("count")
      for _ = 1, 100 do frame(0.02) end
      local used = collectgarbage("count") - kb
      collectgarbage("restart")
      ck(v.ring:IsShown() and used < 2, "100 frames with the ring up make no garbage: " .. string.format("%.2f KB", used))

      -- 5. step aside: the cracks stay. A block of 6 swings or so has no ring.
      -- (the cat hangs on the shaft's ladder: the other block it can reach is on the far side of the shaft)
      local fr, fc = m.r, m.c - (bc - m.c)
      if MN.Diggable(cl:Cell(fr, fc)) then
        m:Press(fr, fc, "left"); m:Release()
        for _ = 1, 20 do if not m:Busy() then break end; frame(0.05) end
        frame(0.01)
        ck(m:DamageAt(fr, fc) == 1 and m:DamageAt(br, bc) == 41, "another block: the first keeps its 41 swings")
        ck(slot.ck == 2, "and its cracks still show")
        ck(m.sv.wear[1] == fr and m.sv.wear[2] == fc, "the save holds the block the cat works on now")
      end
      swing(1)
      ck(m.dmg == 42 and m:DamageAt(br, bc) == 42, "back to it: the 42nd swing, not the first: " .. tostring(m.dmg))
      ck(v.count:GetText() == "42 / " .. hits, "the count goes on: " .. tostring(v.count:GetText()))

      -- 6. the last 16 blocks: hitting 17 others forgets the oldest
      local mm = m
      local function hitOnce(r, c)
        mm.dmgR, mm.dmgC = nil, nil
        mm:AddWear(r, c, 1)
      end
      mm:ForgetWear()
      mm:AddWear(500, 500, 7)
      for k = 1, 16 do hitOnce(500, 500 + k) end
      ck(mm:DamageAt(500, 500) == 0 and mm:DamageAt(500, 516) == 1 and mm.nWear == 16, "16 blocks remembered, the oldest forgotten: " .. mm.nWear)
      mm:AddWear(500, 510, 0)
      ck(mm:DamageAt(500, 510) == 0 and mm.nWear == 15, "a broken block is forgotten")
      -- the last 16 hit, strictly: a block hit again is the newest, and after a removal the oldest still goes
      mm:ForgetWear()
      for k = 1, 16 do hitOnce(600, k) end
      mm:AddWear(600, 1, 5)
      hitOnce(600, 17)
      ck(mm:DamageAt(600, 1) == 5 and mm:DamageAt(600, 2) == 0 and mm:DamageAt(600, 17) == 1,
        "a block hit again is kept, the one hit longest ago goes")
      mm:AddWear(600, 5, 0)
      hitOnce(600, 18)
      hitOnce(600, 19)
      ck(mm.nWear == 16 and mm:DamageAt(600, 18) == 1 and mm:DamageAt(600, 19) == 1 and mm:DamageAt(600, 3) == 0
        and mm:DamageAt(600, 4) == 1 and mm:DamageAt(600, 1) == 5, "after a removal the free row is used, then the oldest goes")

      -- 7. a block of few swings: no ring; breaking a block clears its cracks and the saved one
      mm:ForgetWear()
      T:TestBoost("minepicks")
      local lr, lc
      for _, d in ipairs({ { 0, 1 }, { 0, -1 }, { 1, 0 } }) do
        if not lr and MN.Diggable(cl:Cell(m.r + d[1], m.c + d[2])) then lr, lc = m.r + d[1], m.c + d[2] end
      end
      if lr then
        local few = m:HitsAt(lr, lc)
        m:Press(lr, lc, "left"); m:Release()
        for _ = 1, 20 do if not m:Busy() then break end; frame(0.05) end
        frame(0.01)
        ck(few <= 12 and (few == 1 or (m.dmg == 1 and not v.ring:IsShown())), "a block of " .. few .. " swings has no ring")
        for _ = 1, few + 2 do
          if MN.Diggable(cl:Cell(lr, lc)) then
            m:Press(lr, lc, "left"); m:Release()
            for _ = 1, 20 do if not m:Busy() then break end; frame(0.05) end
          end
        end
        frame(0.05)
        ck(cl:Cell(lr, lc) == 0 and m:DamageAt(lr, lc) == 0 and m.sv.wear == nil, "broken: its cracks and the saved block are gone")
      end

      -- 8. the panel's hit lines: the Core Splitter in Blackrock Depths, the Magma Halls below (v2, step 4); in the
      -- Molten Core, nothing below yet (the Deeps are build step 5)
      U.RefreshPanel()
      ck((v.hitsHere:GetText() or ""):find("Here: 2 swings.", 1, true) and (v.hitsBelow:GetText() or ""):find("Below, Magma Halls: 3 swings.", 1, true),
        "the hit lines: " .. tostring(v.hitsHere:GetText()) .. " / " .. tostring(v.hitsBelow:GetText()))
      -- (final review) a long line keeps a Deep's number, and past that the fewest swings only
      local function bl(L, a, b) return U.BelowLine(MN.Layer(L), a, b) end
      ck(bl(7, 104, 130) == "Below, Blackrock Depths: 104-130 swings." or bl(7, 104, 130) == "Below, Blackrock: 104-130 swings.", "Blackrock: " .. bl(7, 104, 130))
      ck(bl(109, 12345, 15432):find("^Below, Deep 100: 12,?345"), "a Deep keeps its number: " .. bl(109, 12345, 15432))
      ck(bl(209, 2.55e25, 3.19e25) == "Below, Deep 200: 25.5 septillion+ swings." or bl(209, 2.55e25, 3.19e25) == "Deep 200: 25.5 septillion+ swings.", "the fewest only: " .. bl(209, 2.55e25, 3.19e25))
      for _, L in ipairs({ 2, 7, 9, 12, 109, 209, 1009 }) do
        for _, a in ipairs({ 1, 99, 12345, 2.55e25, 1e200 }) do
          local t = bl(L, a, a * 1.25)
          ck(#t <= U.HIT_LINE_CHARS and (not MN.Layer(L).deep or t:find("Deep " .. MN.Layer(L).deep .. ":", 1, true)), "fits and names the Deep: " .. t)
        end
      end
      local mr, mc = m.r, m.c
      T:TestBoost("minecore")
      U.RefreshPanel()
      local ca, cb = U.LayerSwings(9, m:Power())
      ck(ca == 4 and cb == 5 and (v.hitsHere:GetText() or ""):find("Here: 4-5 swings.", 1, true) and (v.hitsBelow:GetText() or ""):find("Below, Deep 1: 6-7 swings.", 1, true),
        "the hit lines in the Molten Core: " .. tostring(v.hitsHere:GetText()) .. " / " .. tostring(v.hitsBelow:GetText()))
      m:Teleport(mr, mc)
      m.sv.up.pick = 3
      m:Teleport(-1, 0)
      m.claim:SetDug(120, 0, true); m:Teleport(120, 0)
      U.RefreshPanel()
      local a, b = U.LayerSwings(4, m:Power())
      local c1, d1 = U.LayerSwings(5, m:Power())
      ck(v.hitsHere:GetText() == "|cff70e070Here: " .. a .. "-" .. b .. " swings.|r" and v.hitsBelow:GetText() == "|cffbbbbbbBelow, Uldaman: " .. c1 .. "-" .. d1 .. " swings.|r",
        "Here: and Below, <layer>: " .. tostring(v.hitsHere:GetText()) .. " / " .. tostring(v.hitsBelow:GetText()))

      -- 9. the boost forgets the cracks
      m:AddWear(120, 1, 3); m.sv.wear = { 120, 1, 3 }
      ck(T:TestBoost("minewearreset") and m.nWear == 0 and m.sv.wear == nil, "boost: forget the cracks")
      -- the saved block for the reload check: one still in the rock, two swings in
      local wr, wc
      for dc = 2, 40 do if not wr and MN.Diggable(cl:Cell(120, dc)) and m:HitsAt(120, dc) > 2 then wr, wc = 120, dc end end
      m:AddWear(wr, wc, 2)
      m.sv.wear = { wr, wc, 2 }
      _G._wear = { wr, wc, m:HitsAt(wr, wc) }
      return table.concat(fails, "; ")
    '''.replace("SEEDVAL", str(seed * 7 + 3)))
    assert r == "", "mine swings: " + r

    # 10. a reload: the block the cat was working on keeps its swings
    db = lua.eval("_dbString()")
    wr, wc, whits = lua.eval("_wear[1]"), lua.eval("_wear[2]"), lua.eval("_wear[3]")
    B = load_addon(login=False)
    B.execute(SER)
    B.execute("TapCatForeverDB = loadstring(%r)()" % ("return " + db))
    B.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    r2 = B.execute(r'''
      local T = TapCatForever
      local m = T:Miner()
      local r, c, hits = %d, %d, %d
      local fails = {}
      local function ck(ok, msg) if not ok then fails[#fails + 1] = msg end end
      ck(m:DamageAt(r, c) == 2 and m.dmgR == r and m.dmgC == c and m.dmg == 2, "after a reload the block keeps its 2 swings: " .. m:DamageAt(r, c))
      local line = T.UI.MINE.Readout(m, r, c, true)
      ck(line:find("(" .. (hits - 2) .. " left)", 1, true), "and the readout says so: " .. line)
      return table.concat(fails, "; ")
    ''' % (wr, wc, whits))
    assert r2 == "", "mine swings (reload): " + r2
    print("mine swings section (no too hard anywhere, real swings, readout with swings left and time, counts and times, the ring and count over 12 swings, cracks spread over the swings, 16 blocks remembered, the saved block after a reload, HOLD_MAX 12, hit lines, the boost): all checks passed")

# Makes tools/tests/fixtures/mine_v1_save.lua: a mine saved in format 1 (the first 1.9.0 keys) by the code from
# before the endless keys, for test_mine_keys.py. The old code comes from the tag:
#   mkdir /tmp/old && git archive endless-V1-start | tar -x -C /tmp/old
#   python3 tools/tests/make_mine_v1_save.py /tmp/old tools/tests/fixtures/mine_v1_save.lua
import sys, os
OLD = sys.argv[1]; OUT = sys.argv[2]
sys.path.insert(0, os.path.join(OLD, "tools"))
import test_harness as th
lua = th.load_addon()
lua.execute(r'''
function _ser(v)
  local t = type(v)
  if t == "string" then return string.format("%q", v) end
  if t == "number" or t == "boolean" then return tostring(v) end
  if t ~= "table" then return "nil" end
  local keys = {}
  for k in pairs(v) do keys[#keys + 1] = k end
  table.sort(keys, function(a, b) if type(a) == type(b) then return a < b end return type(a) == "number" end)
  local parts = {}
  for _, k in ipairs(keys) do
    local x = v[k]
    if type(x) ~= "function" then parts[#parts + 1] = "[" .. _ser(k) .. "]=" .. _ser(x) end
  end
  return "{" .. table.concat(parts, ",") .. "}"
end
''')
r = lua.execute(r'''
local T = TapCatForever
local MN = T.MINE
T.db.ui.testMode = true
T:SetClass("WARRIOR")
T.db.mine = MN.SaveDefaults(90210)
T:MineForget()
local m = T:Miner()
local cl = m.claim
local function run(n) for _ = 1, n or 2000 do if not m:Busy() then break end; m:Step(0.05) end end
-- a held shaft straight down from the mouth (ladders on the way back up come from holding up later)
m.sv.up.pick = 4
m:Teleport(-1, 6)
for _ = 1, 4 do m:Press(m.r + 1, m.c, "left"); run(); m:Release(); run() end
-- tunnels sideways both ways
m:Press(m.r, m.c + 1, "left"); run(); m:Release(); run()
local r0, c0 = m.r, m.c
m:Teleport(r0, 6)
m:Press(r0, 5, "left"); run(); m:Release(); run()
-- climb back: dig up with a hold (ladders in every cell)
m:Teleport(r0, 6)
m:Press(r0 - 1, 6, "left"); run(); m:Release(); run()
-- lamps, a filled cell, a ladder by hand
local s = T:ProfState()
s.mats.mn_candle, s.mats.mn_lantern, s.mats.mn_dirt = 3, 2, 10
m:Teleport(r0, 6)
m:Place("candle", r0, 7); m:Place("lantern", r0, 5); m:Place("fill", r0, 4); m:Place("ladder", r0, 8)
-- a long tunnel through several chunks, a shaft far west, one at the far east edge
cl:SetDug(40, -300, true)
for c = -330, -260 do cl:SetDug(40, c, true) end
for r = 41, 75 do cl:SetDug(r, -300, true); cl:SetLadder(r, -300, true) end
for r = 0, 20 do cl:SetDug(r, 510, true); cl:SetLadder(r, 510, true) end
-- a ladder in a natural cave of a chunk where nothing was dug
local w = cl.world
local cr, cc
for r = 60, 200 do for c = 200, 400 do
  if not cr and w:Base(r, c) == 0 and not cl:Dug(r, c) then
    local cx, cy = math.floor(c / 16), math.floor(r / 16)
    if not T.db.mine.dug[cy * 64 + (cx + 32)] then cr, cc = r, c end
  end
end end
cl:SetLadder(cr, cc, true)
m:Teleport(r0, 6)
m.sv.face = { r0, 5 }
-- what it reads back as: every touched cell and its neighbours
local seen, out = {}, {}
local function add(r, c)
  local k = r * 4096 + c
  if seen[k] or r < 0 or r > 305 or c < -512 or c > 511 then return end
  seen[k] = true
  out[#out + 1] = string.format("%d,%d,%d,%d,%s", r, c, cl:Cell(r, c), cl:Ladder(r, c) and 1 or 0, cl:Item(r, c) or "-")
end
local function around(r, c) for dr = -1, 1 do for dc = -1, 1 do add(r + dr, c + dc) end end end
for ck in pairs(T.db.mine.dug) do
  local cy = math.floor(ck / 64); local cx = ck - cy * 64 - 32
  for i = 0, 255 do
    local r, c = cy * 16 + math.floor(i / 16), cx * 16 + i % 16
    if r <= 305 and (cl:Cell(r, c) ~= w:Base(r, c) or cl:Ladder(r, c) or cl:Item(r, c)) then around(r, c) end
  end
end
for ck in pairs(T.db.mine.lad) do
  local cy = math.floor(ck / 64); local cx = ck - cy * 64 - 32
  for i = 0, 255 do
    local r, c = cy * 16 + math.floor(i / 16), cx * 16 + i % 16
    if cl:Ladder(r, c) then around(r, c) end
  end
end
return "return { mine = " .. _ser(T.db.mine) .. ",\n  cave = { " .. cr .. ", " .. cc .. " },\n  expect = \"" .. table.concat(out, ";") .. "\" }\n", #out
''')
text, n = r
open(OUT, "w").write("-- A mine saved in format 1 (the first 1.9.0 keys) by the code before the endless keys (tag endless-V1-start),\n"
                     "-- dug like a player; expect: r,c,block id,ladder,item of every cell of its chunks as that code read them.\n"
                     "-- tools/tests/test_mine_keys.py loads it into today's code (made by tools/tests/make_mine_v1_save.py).\n" + text)
print("cells", n, "bytes", len(text))

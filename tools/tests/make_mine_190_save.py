# Makes tools/tests/fixtures/mine_190_save.lua: a mine saved by the released 1.9.0 code, played like a player (a tunnel
# down to the Copper Seams with ladders, a candle and a lantern, the Clay Furnace and the Kiln built, part of the Mason's Bench and part
# of the Miner's Pick handed in, the Whetstone at rank 1, a Lamp Post set out, a Keep amount of the player's own, the face
# noted by Go to camp, the cat back down at the face), and the cat's Bag of mine goods. test_mine_gilly.py loads it into
# today's code (1.9.1: Gilly, the Claim Trader). The old code comes from the 1.9.0 release:
#   mkdir /tmp/old && git archive v1.7.17 | tar -x -C /tmp/old
#   python3 tools/tests/make_mine_190_save.py /tmp/old tools/tests/fixtures/mine_190_save.lua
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
T:SetClass("MAGE")
T.db.mine = MN.SaveDefaults(90190); T:MineForget()
local sv = T:MineState()
local m = T:Miner()
local cl = m.claim
local mats = T:ProfState().mats
local function dig(r, c) if MN.Diggable(cl:Cell(r, c)) then cl:SetDug(r, c, true); cl:SetItem(r, c, nil) end end
-- a shaft down the mouth with ladders, a tunnel east at row 26 with a Kobold Candle and an Iron Lantern
for r = 0, 26 do dig(r, 0); cl:SetLadder(r, 0, true) end
for c = 1, 14 do dig(26, c) end
cl:SetItem(26, 5, "c"); cl:SetItem(26, 11, "n")
sv.stats.blocks, sv.stats.deepest = 41, 26
sv.reached[2] = true
-- the camp: the Clay Furnace and the Kiln built, part of the Mason's Bench and of the Miner's Pick handed in
for k, n in pairs({ mn_rough = 400, mn_clay = 200, mn_dirt = 300, mn_copper = 300, mn_tin = 120, mn_coal = 60, mn_gravel = 40 }) do mats[k] = n end
local function hand(p) local n, done, why = T:MineHandIn(p); return done, why end
for pkey, def in pairs(MN.PROJECTS) do
  if def.kind == "build" and def.lvl == 1 and (def.b.key == "smelter" or def.b.key == "kiln") then assert(hand(pkey)) end
end
for pkey, def in pairs(MN.PROJECTS) do
  if def.kind == "upgrade" and def.up.key == "whet" and def.rank == 1 then
    for k in pairs(MN.ProjectCost(sv, def)) do mats[k] = (mats[k] or 0) + 2000 end
  end
end
for pkey, def in pairs(MN.PROJECTS) do
  if def.kind == "build" and def.lvl == 1 and def.b.key == "mason" then mats.mn_bar_copper = 0; hand(pkey) end
end
for pkey, def in pairs(MN.PROJECTS) do
  if def.kind == "upgrade" and def.up.key == "whet" and def.rank == 1 then sv.camp.mason = 1; assert(hand(pkey)); sv.camp.mason = 0 end
end
for pkey, def in pairs(MN.PROJECTS) do
  if def.kind == "pick" and def.pick == 2 then mats.mn_bar_bronze = 37; hand(pkey) end
end
-- a Lamp Post set out in the first slot (looks only)
sv.decor = sv.decor or {}; sv.decor.lamp_post = 1
T:MinePlaceDecor("lamp_post", 1)
-- the player's own Keep
T:MineSetKeep("mn_clay", 50)
-- the tips a player who dug a while has seen
sv.tips = { dig = true, hold = true, vein = true, climb = true, lamp = true }
-- Go to camp from the face (it is noted), then back down to the face
m:Teleport(26, 14)
m:GoCamp(); for _ = 1, 80 do m:Step(0.05) end
assert(m.r == MN.SURFACE, "at the camp")
m:BackToFace(); for _ = 1, 80 do m:Step(0.05) end
assert(m.r == 26 and m.c == 14, "back at the face")
sv.pos[1], sv.pos[2] = m.r, m.c
local keep = {}
for _, mt in ipairs(MN.MATS) do if mats[mt.key] and mats[mt.key] > 0 then keep[mt.key] = mats[mt.key] end end
return "return { mine = " .. _ser(T.db.mine) .. ", mats = " .. _ser(keep) .. " }"
''')
with open(OUT, "w") as f:
    f.write("-- A mine saved by the released 1.9.0 code (made by tools/tests/make_mine_190_save.py; read by test_mine_gilly.py)\n")
    f.write(r + "\n")
print("wrote", OUT, len(r))

# Makes tools/tests/fixtures/mine_190_chest_save.lua: a mine saved by the released 1.9.0 code that opened the kobold
# burrow's chest and dug a little, with no Clay Furnace (the 1.9.0 first-time flow sends players into the burrow, and
# many never built the furnace). test_mine_goals.py loads it into today's code: First steps start, and the chest
# step is already ticked, since the burrow's chest never comes back. The old code comes from the 1.9.0 release:
#   mkdir /tmp/old && git archive v1.7.17 | tar -x -C /tmp/old
#   python3 tools/tests/make_mine_190_chest_save.py /tmp/old tools/tests/fixtures/mine_190_chest_save.lua
import sys, os
OLD = sys.argv[1]; OUT = os.path.abspath(sys.argv[2])
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(OLD, "tools"))
os.chdir(OLD)
import test_harness as th
lua = th.load_addon()
src = open(os.path.join(HERE, "make_mine_190_save.py")).read()
lua.execute(src.split("lua.execute(r'''", 1)[1].split("''')", 1)[0])   # _ser
r = lua.execute(r'''
local T = TapCatForever
local MN = T.MINE
T.db.ui.testMode = true
T:SetClass("MAGE")
T.db.mine = MN.SaveDefaults(90190); T:MineForget()
local sv = T:MineState()
local m = T:Miner()
local lm
for _, l in ipairs(MN.LANDMARKS) do if l.key == "burrow" then lm = l end end
local cr, cc = lm.r + lm.chest[1], lm.c + lm.chest[2]
assert(MN.ChestAt(cr, cc), "the burrow's chest")
m:Teleport(cr, cc - 1)
m:Break(cr, cc, m.claim:Cell(cr, cc))
m:Break(1, 0, m.claim:Cell(1, 0))
assert(sv.stats.chests == 1, "the chest opened")
sv.pos[1], sv.pos[2] = m.r, m.c
local keep = {}
for _, mt in ipairs(MN.MATS) do local mats = T:ProfState().mats; if mats[mt.key] and mats[mt.key] > 0 then keep[mt.key] = mats[mt.key] end end
return "return { mine = " .. _ser(T.db.mine) .. ", mats = " .. _ser(keep) .. " }"
''')
with open(OUT, "w") as f:
    f.write("-- A mine saved by the released 1.9.0 code, the burrow's chest opened and no Clay Furnace (made by tools/tests/make_mine_190_chest_save.py; read by test_mine_goals.py)\n")
    f.write(r + "\n")
print("wrote", OUT, len(r))

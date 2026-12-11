# Writes tools/tests/fixtures/save_180test.lua: a TapCatForeverDB saved by the 1.8.0 test build that still
# had the four profession mini-games and the old Deepdelve (commit cb06558, the tag pre-removal-180),
# for tools/tests/test_merge180_review.py. One character, Gem, plays a Mage, a Warrior and a Rogue:
#   every test boost of Deepdelve, Pattern Stitch, The Rare Hunt, Cross-Pollination, Rush Hour and the
#   mini-game kit (their saves: s.dd, s.ps, s.hunt, s.grove, s.kitchen, db.dd, db.pgkit, ...), every
#   cosmetic those games give (owned, and worn by the Mage), Bobbin chosen as the Mage's companion, a
#   game's title shown, the two side Renown perks, a quest board of the games' quests, and two other
#   players on the Leaderboard who sent Deepdelve (";D") and mini-game (";m") numbers.
# Run:  python3 tools/tests/make_save_180test.py
import os, sys, tempfile, tarfile, io, subprocess, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.join(HERE, "..", "..")
REV = "cb06558"

import make_save_1536 as M   # (its serializer)

PLAY = r'''
local T = TapCatForever
math.randomseed(180)
T.Print = function() end
T.db.ui.testMode = true
local GAMES = { ["Deepdelve"] = true, ["Pattern Stitch"] = true, ["The Rare Hunt"] = true, ["Cross-Pollination"] = true,
  ["Rush Hour"] = true, ["Mini-games"] = true }
local SOURCES = { grove = true, kitchen = true, patternstitch = true, rarehunt = true }
local function boosts()
  for _, b in ipairs(T.TEST_BOOSTS) do if GAMES[b.group] then pcall(b.fn, T) end end
end
for _, cls in ipairs({ "WARRIOR", "ROGUE", "MAGE" }) do
  T:SetClass(cls)
  T:AddClassXP(cls, 200000)
  T:ProfState().runEarned = 1e17
  boosts()
end
-- every cosmetic the games give, owned by the Mage, and worn where a slot takes it
local worn = {}
for id, it in pairs(T.ITEMS) do
  if SOURCES[it.source] or it.deepdelveSet then
    if not T.db.owned[id] then T:GrantItem(it, "test") end
    if not worn[it.slot] then worn[it.slot] = id; pcall(T.Equip, T, it, "MAGE") end
  end
end
-- Bobbin, chosen; a game's title shown; the side perks
pcall(T.PS.GiveBobbin, T)
T:SetCompanion("bobbin", "MAGE")
T:EarnTitle("Royal Tailor", true); T:EarnTitle("the Deep Delver", true)
T.db.titleSel = "Royal Tailor"
local perks = T:ProfState().depth and T:ProfState().depth.perks
if perks then perks.nimble = 1; perks.apiarist = 1 end
-- the quest board: the games' quests, unclaimed (one finished), and the Deepdelve weekly
T:EnsureQuests()
local q = T.db.quests
q.daily = {}
for _, t in ipairs(T.QUEST_TEMPLATES.daily) do
  if t[3]:find("^dd") or t[3] == "seamsSewn" or t[3] == "grovePollinations" or t[3] == "kitchenShifts" or t[3] == "rareHunts" then
    if #q.daily < 3 then q.daily[#q.daily + 1] = T.QuestMakeDaily(t, T.db, 1) end
  end
end
q.daily[1].base = q.daily[1].base - q.daily[1].goal
for _, t in ipairs(T.QUEST_TEMPLATES.weekly) do
  if t[3] == "ddDepth" then
    q.weekly[1] = T.QuestMakeDaily(t, T.db, 1); q.weekly[1].kind = "weekly"; q.weekly[1].key = "strong"
  end
end
-- two players on the Leaderboard with the games' numbers
local b = T.LeaderboardBoard(true)
local now = (GetServerTime or time)()
for i, who in ipairs({ "Zed-Forever", "Yva-Forever" }) do
  local e = T.LeaderboardParse(string.format("L1;%s;MAGE;30;12345;5;3;1.8.0;%d", who, now - i))
  T.LeaderboardMerge(b, e, now, nil)
end
for k, text in pairs({ ["zed-forever"] = "L2;Zed-Forever;%d;1.2.3.4.5.6.7.8.9;12345;1.2.3.4.5.6.7;4.900.3.2.1;D310.4.2;mgm=12,ks=40",
                        ["yva-forever"] = "L2;Yva-Forever;%d;1.2.3.4.5.6.7.8.9;999;1.2.3.4.5.6.7;;mps=7" }) do
  local _, ts, x = T.LeaderboardParseExtra(string.format(text, now))
  assert(x and (x.dd or x.m), "the test build reads its own L2: " .. k)
  assert(T.LeaderboardMergeExtra(b, k, x, ts, now, nil) == "updated", "on the board: " .. k)
end
T:MarkDirty()
'''


def old_harness(dst):
    data = subprocess.check_output(["git", "-C", ROOT, "archive", REV])
    tarfile.open(fileobj=io.BytesIO(data)).extractall(dst)
    spec = importlib.util.spec_from_file_location("harness_180test", os.path.join(dst, "tools", "test_harness.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def main():
    with tempfile.TemporaryDirectory() as tmp:
        H = old_harness(tmp)
        lua = H.load_addon(login=False)
        lua.execute(M.SER)
        lua.execute('_charName = "Gem"; UnitClass = function() return "Mage", "MAGE" end')
        lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
        lua.execute(PLAY)
        db = lua.eval("_dbString()")
    out = os.path.join(HERE, "fixtures", "save_180test.lua")
    with open(out, "w") as fh:
        fh.write("-- TapCatForeverDB saved by the TapCatForever 1.8.0 test build with the mini-games and the old Deepdelve (" + REV + "): made by tools/tests/make_save_180test.py\n")
        fh.write("return " + db + "\n")
    print("wrote", os.path.relpath(out, ROOT), len(db), "bytes")


if __name__ == "__main__":
    main()

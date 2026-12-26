# 1.9.2 hotfix: a dungeon's set doesn't come again for a cat that has it. Over every set a real place
# gives (Classic dungeons, WoW: Forever dungeons, Onyxia's Lair):
#   - the first clear gives the whole set once, in the reward box, naming the cat
#   - repeat clears by the last boss and by the group finder: no box, and nothing on screen that reads
#     like an unlock ("Nothing new from X. This cat already has the whole X set." goes to the log only)
#   - after a reload, on a second character of the same class, back on the class after another one
#   - another class's cat earns its own set; its box names the cats that have the set already (one, two,
#     more than two) and the note fits under the rows
#   - a reload or a relog inside the instance right after the kill: the group finder, the boss again and
#     another wing's last boss give nothing
#   - every set's place is matched by map ID and by name, one set per place
#   - old saves: one from before setKeep, ids this version doesn't know stay, a save an older version
#     stripped of its sets gets them back quietly at login (from setKeep, or from the cat's itemSources
#     records when the sets were lost before setKeep existed)
#   - a clear that gives only the companion shows only the companion: no set preview, no Wear the set
#   - the onyxiaclear test boost takes the set away for good
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_deathroll as TD


def ck(c, m):
    if not c:
        raise AssertionError("set repeat: " + m)


# GameFontNormal (12 px) widths, as tools/test_harness.py est_width; the note is GameFontDisableSmall (10 px)
def est_width(text):
    w = 0.0
    for ch in text:
        if ch in "il.,'|": w += 3.5
        elif ch in "fjrt ": w += 4.5
        elif ch in "mw": w += 10
        elif ch in "MW": w += 11.5
        elif ch.isupper(): w += 8.5
        elif ch.isdigit(): w += 7
        else: w += 6.8
    return w


PRELUDE = r'''
T = TapCatForever
T.db.ui.testMode = true
_fails = {}
function ck(c, m) if not c then _fails[#_fails + 1] = tostring(m) end end
_grants, _gave = 0, 0
local grant = T.GrantRealDungeonReward
T.GrantRealDungeonReward = function(self, run, how)
  _grants = _grants + 1
  local g = grant(self, run, how)
  if g then _gave = _gave + 1 end
  return g
end
_place = { "Nowhere", 0 }
GetInstanceInfo = function() return _place[1], _inInstance, 1, "Normal", 5, 0, false, _place[2] end
-- every place with a set: its map ID, name, kind and last boss (and a second wing's last boss)
_P = {}
for _, r in ipairs(T:RealDungeonList()) do
  if r.set then
    local t = r.tier
    local map = t.maps and t.maps[1]
    if not map then
      for id, key in pairs(T.INSTANCE_TIER) do if key == t.key and (not map or id < map) then map = id end end
    end
    local bosses = T.DUNGEON_FINAL_BOSSES[t.key] or {}
    _P[#_P + 1] = { key = t.key, name = t.name, map = map, kind = t.raid and "raid" or "party", set = r.set,
      boss = bosses[1], boss2 = bosses[2], comps = #r.companions }
  end
end
table.sort(_P, function(a, b) return a.key < b.key end)
function enter(p) _place = { p.name, p.map }; _inInstance = p.kind; _fire("PLAYER_ENTERING_WORLD") end
function leave() _inInstance = false; _fire("ZONE_CHANGED_NEW_AREA") end
function kill(b) _fire("ENCOUNTER_END", b.enc[1], b.name, 1, 5, 1) end
function box() local f = T.dungeonRewardWin; return f and f:IsShown() and f or nil end
function hideBox() if T.dungeonRewardWin then T.dungeonRewardWin:Hide() end end
function owns(p, class)
  local o = T:Owned(class)
  for _, it in ipairs(p.set.items) do if not o[it.id] then return false end end
  return true
end
-- what went on screen since mark
function mark() return #_shown, #_notes end
function shownSince(m) local out = {}; for i = m + 1, #_shown do out[#out + 1] = _shown[i] end; return out end
function notesSince(m) local out = {}; for i = m + 1, #_notes do out[#out + 1] = _notes[i] end; return out end
function unlockOnScreen(list)
  for _, s in ipairs(list) do
    if s:find("You completed", 1, true) or s:find(" set", 1, true) or s:find("Nothing new", 1, true) then return s end
  end
end
-- a clear by the last boss, then out
function clearBoss(p)
  hideBox(); enter(p); kill(p.boss)
  local b = box(); local shown = b and true or false
  hideBox(); leave()
  return shown
end
-- (not Onyxia: the group finder gives a raid's set nothing)
function clearLfg(p)
  hideBox(); enter(p); _fire("LFG_COMPLETION_REWARD")
  local shown = box() and true or false
  hideBox(); leave()
  return shown
end
function fails() local f = table.concat(_fails, "; "); _fails = {}; return f end
'''


def boot(load_addon, seed, name, cls, db=None, inside=None):
    lua = load_addon(login=False)
    lua.execute("math.randomseed(%d)" % seed)
    lua.execute(TD.CLIENT)
    lua.execute('_charName = "%s"; UnitClass = function() return "%s", "%s" end' % (name, cls.title(), cls))
    if db:
        lua.execute("TapCatForeverDB = loadstring(%r)()" % ("return " + db))
    lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    lua.execute(PRELUDE)
    return lua


def run(lua, body, what):
    lua.execute(body)
    f = lua.eval("fails()")
    if f:
        raise AssertionError("set repeat, %s: %s" % (what, f))


def save(lua):
    return lua.eval("_ser(TapCatForeverDB)")


def check(seed, load_addon):
    A = boot(load_addon, seed, "Ann", "MAGE")
    n = A.eval("#_P")
    ck(n >= 29, "every place with a set: %d" % n)
    keys = A.eval("(function() local k = {} for _, p in ipairs(_P) do k[#k + 1] = p.key end return table.concat(k, ' ') end)()")
    for k in ("ony", "dm", "sm", "brd", "kroldok", "shapers"):
        ck(k in keys.split(), "%s is a place with a set: %s" % (k, keys))

    # place matching: by map ID and by name, one set per place, a last boss each
    run(A, r'''
      local perPlace = {}
      for _, def in ipairs(T.COSMETIC_SETS) do
        if def.realDungeon then perPlace[def.realDungeon] = (perPlace[def.realDungeon] or 0) + 1 end
      end
      for _, p in ipairs(_P) do
        ck(p.map and p.boss and p.boss.enc and p.boss.enc[1], "a map ID and a last boss: " .. p.key)
        local byMap = T.RealDungeonTier({ id = p.map, name = "?" })
        local byName = T.RealDungeonTier({ id = -1, name = p.name })
        ck(byMap and byMap.key == p.key, "by map ID: " .. p.key .. " -> " .. tostring(byMap and byMap.key))
        ck(byName and byName.key == p.key, "by name: " .. p.name .. " -> " .. tostring(byName and byName.key))
        ck(perPlace[p.key] == 1, "one set for " .. p.key .. ": " .. tostring(perPlace[p.key]))
        local r = T:RealDungeonRewards(p.key)
        ck(r and r.set == p.set, "the place gives its own set: " .. p.key)
      end
    ''', "place matching")

    # 1. the first clear: the box once, the whole set, the cat named; then repeats by boss and group finder
    run(A, r'''
      for _, p in ipairs(_P) do
        ck(not owns(p), "not owned before: " .. p.key)
        local g0 = _gave
        hideBox(); enter(p); kill(p.boss)
        local b = box()
        ck(b and _gave == g0 + 1 and owns(p), "the first clear gives the set in the box: " .. p.key)
        ck(b and b.sub:GetText() == "Here's your reward for your Mage cat", "the box names the cat: " .. tostring(b and b.sub:GetText()))
        ck(b and b.wear:IsShown() and #b.items > 0, "Wear the set on a first clear: " .. p.key)
        local note = b and b.note:GetText() or ""
        ck(note:find("cosmetic only", 1, true) and not note:find("has this set too", 1, true), "the note of a first clear on the account: " .. note)
        ck((T:CD("MAGE").setKeep or {})[p.set.items[1].id], "the piece is kept: " .. p.key)
        hideBox(); leave()
        -- again by the last boss: nothing on screen about a set, the line in the log only
        local m, mn = mark()
        local again = clearBoss(p)
        local s = unlockOnScreen(shownSince(m))
        ck(not again and _gave == g0 + 1 and not s, "a repeat clear by the boss: no box, nothing on screen: " .. p.key .. " " .. tostring(s))
        local want = string.format("Nothing new from %s. This cat already has the whole %s set.", p.name, (p.set.name:gsub("^The ", "")))
        local logged = false
        for _, l in ipairs(notesSince(mn)) do if l == want then logged = true end end
        ck(logged, "the repeat line in the log: " .. want)
        if p.kind ~= "raid" then
          m = mark()
          again = clearLfg(p)
          s = unlockOnScreen(shownSince(m))
          ck(not again and _gave == g0 + 1 and not s, "a repeat clear by the group finder: no box, nothing on screen: " .. p.key .. " " .. tostring(s))
        end
      end
      for _, s in ipairs(_shown) do ck(not s:find("This cat already has", 1, true), "never on screen: " .. s) end
    ''', "the same cat again")
    db1 = save(A)

    # 2. after a reload: still owned, no box
    B = boot(load_addon, seed, "Ann", "MAGE", db1)
    run(B, r'''
      for _, p in ipairs(_P) do
        ck(owns(p), "still owned after a reload: " .. p.key)
        local m = mark()
        ck(not clearBoss(p) and _gave == 0, "after a reload, by the boss: " .. p.key)
        if p.kind ~= "raid" then ck(not clearLfg(p) and _gave == 0, "after a reload, by the group finder: " .. p.key) end
        ck(not unlockOnScreen(shownSince(m)), "nothing on screen: " .. p.key)
      end
    ''', "after a reload")

    # 3. a second Mage character on the account: the same cat
    C = boot(load_addon, seed, "Bea", "MAGE", save(B))
    run(C, r'''
      ck(T.db.class == "MAGE", "Bea plays the Mage")
      for _, p in ipairs(_P) do
        ck(owns(p) and not clearBoss(p) and _gave == 0, "a second Mage character: " .. p.key)
      end
    ''', "a second character of the class")

    # 4. a Warrior: its own sets, a box naming it and the Mage
    W = boot(load_addon, seed, "Cid", "WARRIOR", save(C))
    run(W, r'''
      ck(T.db.class == "WARRIOR", "Cid plays the Warrior")
      for _, p in ipairs(_P) do
        ck(not owns(p) and owns(p, "MAGE"), "the Warrior doesn't have it yet: " .. p.key)
        local g0 = _gave
        hideBox(); enter(p); kill(p.boss)
        local b = box()
        ck(b and _gave == g0 + 1 and owns(p), "the Warrior's first clear: " .. p.key)
        ck(b and b.sub:GetText() == "Here's your reward for your Warrior cat", "the Warrior's box: " .. tostring(b and b.sub:GetText()))
        local note = b and b.note:GetText() or ""
        ck(note:find("^Your Mage cat has this set too: each cat earns its own by defeating ") and not note:find("!", 1, true),
          "the note names the Mage: " .. note)
        local rows = 0
        for _, rw in ipairs(b and b.rows or {}) do if rw:IsShown() then rows = rows + 1 end end
        ck(rows == 6, "six pieces, no companion (the account has it): " .. p.key .. " " .. rows)
        _notesText = _notesText or {}
        _notesText[#_notesText + 1] = note
        hideBox(); leave()
        ck(not clearBoss(p) and _gave == g0 + 1, "the Warrior again: " .. p.key)
      end
    ''', "another class")
    for i in range(1, W.eval("#_notesText") + 1):
        note = W.eval("_notesText[%d]" % i)
        ck(est_width(note) * 10 / 12 <= 2 * 470 - 40, "the note fits two lines: %r (%d)" % (note, est_width(note) * 10 / 12))
    # back on the Mage after the Warrior: nothing
    M = boot(load_addon, seed, "Ann", "MAGE", save(W))
    run(M, r'''
      for _, p in ipairs(_P) do ck(owns(p) and not clearBoss(p) and _gave == 0, "back on the Mage: " .. p.key) end
    ''', "back on the Mage")

    # two and more other cats: named, then counted; every box fits (rows and note)
    run(M, r'''
      local p
      for _, x in ipairs(_P) do if x.key == "brd" then p = x end end
      local function giveSet(class) local o = T:Owned(class); for _, it in ipairs(p.set.items) do o[it.id] = 1 end end
      T:SetClass("ROGUE")
      local function firstClear(class)
        T:SetClass(class)
        hideBox(); enter(p); kill(p.boss)
        local b = box()
        local note = b and b.note:GetText() or ""
        hideBox(); leave()
        return b, note
      end
      local b, note = firstClear("ROGUE")
      ck(b and note:find("^Your Warrior and Mage cats have this set too: each cat earns its own by defeating ") , "two other cats: " .. note)
      _two = note
      b, note = firstClear("HUNTER")
      ck(b and note:find("^3 of your other cats have this set too: each cat earns its own by defeating ") , "three other cats: " .. note)
      _three = note
      T:SetClass("MAGE")
    ''', "two and more other cats")
    for v in ("_two", "_three"):
        note = M.eval(v)
        ck(est_width(note) * 10 / 12 <= 2 * 470 - 40, "the note fits two lines: %r" % note)

    # 5. the companion-only box: the cat has the set, the account lost the companion
    run(M, r'''
      local p
      for _, x in ipairs(_P) do if x.key == "dm" then p = x end end
      ck(owns(p), "the Mage has the Deadmines set")
      T:CompanionState().owned.alleycat = nil
      local g0 = _gave
      local look0 = {}
      local function idOf(v) return type(v) == "table" and v.id or v end
      for k, v in pairs(T:GetAppearance()) do look0[k] = idOf(v) end
      hideBox(); enter(p); kill(p.boss)
      local b = box()
      ck(b and _gave == g0 + 1 and T:CompanionOwned("alleycat"), "the companion comes in a box")
      local rows = 0
      for _, rw in ipairs(b and b.rows or {}) do if rw:IsShown() then rows = rows + 1 end end
      ck(rows == 1 and b.rows[1].name:GetText():find("Alley Cat", 1, true), "only the companion in the box: " .. rows)
      ck(b and not b.wear:IsShown() and #b.items == 0, "no Wear the set, no set preview")
      ck(b and b.sub:GetText() == "Here's your reward", "the sub line: " .. tostring(b and b.sub:GetText()))
      ck(b and b.note:GetText() == "Alley Cat joins all your cats: choose it in the Companion Cats window. This cat already has the Deadmines set.",
        "the note: " .. tostring(b and b.note:GetText()))
      for k, v in pairs(T:GetAppearance()) do ck(look0[k] == idOf(v), "the cat's look didn't change: " .. k) end
      hideBox(); leave()
      ck(not clearBoss(p) and _gave == g0 + 1, "and then nothing")
    ''', "the companion-only box")

    # 6. a reload or a relog inside the instance right after the kill
    for how in ("reload", "relog"):
        X = boot(load_addon, seed, "Dee", "PALADIN", save(M))
        X.execute(r'''
          for _, x in ipairs(_P) do if x.key == "sm" then _p = x end end
          hideBox(); enter(_p); kill(_p.boss)
          _ok = box() and owns(_p) and T.db.dungeonRun.rewarded
          hideBox()
        ''')
        ck(X.eval("_ok"), "%s: the Paladin's Scarlet Monastery clear" % how)
        db = save(X)
        Y = load_addon(login=False)
        Y.execute(TD.CLIENT)
        Y.execute('_charName = "Dee"; UnitClass = function() return "Paladin", "PALADIN" end')
        Y.execute("TapCatForeverDB = loadstring(%r)()" % ("return " + db))
        Y.execute('_place = { "Scarlet Monastery", %d }; _inInstance = "party"; GetInstanceInfo = function() return _place[1], _inInstance, 1, "Normal", 5, 0, false, _place[2] end'
                  % X.eval("_p.map"))
        Y.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN"); _fire("PLAYER_ENTERING_WORLD")')
        if how == "relog":
            Y.execute('_fire("ZONE_CHANGED_NEW_AREA")')
        Y.execute(PRELUDE)
        run(Y, r'''
          for _, x in ipairs(_P) do if x.key == "sm" then _p = x end end
          ck(T.db.dungeonRun and T.db.dungeonRun.rewarded, "the run is still finished")
          _fire("LFG_COMPLETION_REWARD")
          kill(_p.boss)
          if _p.boss2 then kill(_p.boss2) end
          ck(_gave == 0 and not box() and owns(_p), "the group finder, the boss again and another wing: nothing")
        ''', "a %s inside the instance" % how)

    # 7. old saves
    old = boot(load_addon, seed, "Ann", "MAGE", save(M))
    old.execute(r'''
      _future = 0
      for cl, cd in pairs(TapCatForeverDB.cats and TapCatForeverDB.cats.classData or {}) do
        if type(cd) == "table" then cd.setKeep = nil; if type(cd.owned) == "table" then cd.owned.set_from_a_later_version = 1 end end
      end
    ''')
    # a save from before setKeep: filled in at login; an id this version doesn't know stays
    P = boot(load_addon, seed, "Ann", "MAGE", save(old))
    run(P, r'''
      for _, cl in ipairs(T.CLASSES) do
        ck(T:Owned(cl.key).set_from_a_later_version == 1, "an unknown id stays: " .. cl.key)
      end
      for _, p in ipairs(_P) do
        for _, it in ipairs(p.set.items) do ck((T:CD("MAGE").setKeep or {})[it.id] and (T:CD("WARRIOR").setKeep or {})[it.id], "kept at login: " .. it.id) end
        ck(not clearBoss(p) and _gave == 0, "no box: " .. p.key)
      end
    ''', "a save from before setKeep")
    # a save an older version opened: it dropped the set pieces it didn't know (here all of them)
    strip = boot(load_addon, seed, "Ann", "MAGE", save(P))
    strip.execute(r'''
      for cl, cd in pairs(TapCatForeverDB.cats.classData) do
        if type(cd) == "table" and type(cd.owned) == "table" then
          for id in pairs(cd.owned) do if T.ITEMS[id] and T.ITEMS[id].realDungeon then cd.owned[id] = nil end end
          cd.owned.set_from_a_later_version = nil
        end
      end
    ''')
    Q = boot(load_addon, seed, "Ann", "MAGE", save(strip))
    run(Q, r'''
      for _, s in ipairs(_shown) do ck(not s:find(" set", 1, true), "nothing on screen at login: " .. s) end
      for _, p in ipairs(_P) do
        ck(owns(p, "MAGE") and owns(p, "WARRIOR"), "back at login: " .. p.key)
        ck(not clearBoss(p) and _gave == 0, "no box after an older version: " .. p.key)
      end
      ck(not box(), "no reward box at login")
    ''', "a save an older version opened")

    # a save an older version stripped before setKeep existed (1.9.1 and older): the cat's own records of
    # where its cosmetics came from (itemSources, never removed) bring the sets back; a cat with no record
    # of a set doesn't get it
    strip2 = boot(load_addon, seed, "Ann", "MAGE", save(P))
    strip2.execute(r'''
      for cl, cd in pairs(TapCatForeverDB.cats.classData) do
        if type(cd) == "table" and type(cd.owned) == "table" then
          cd.setKeep = nil
          for id in pairs(cd.owned) do if T.ITEMS[id] and T.ITEMS[id].realDungeon then cd.owned[id] = nil end end
        end
      end
      -- the Warrior never had a record of the Deadmines set (as if it never got it)
      local w = TapCatForeverDB.cats.classData.WARRIOR
      for _, x in ipairs(_P) do if x.key == "dm" then for _, it in ipairs(x.set.items) do w.itemSources[it.id] = nil end end end
    ''')
    Q2 = boot(load_addon, seed, "Ann", "MAGE", save(strip2))
    run(Q2, r'''
      for _, s in ipairs(_shown) do ck(not s:find(" set", 1, true), "nothing on screen at login: " .. s) end
      ck(not box(), "no reward box at login")
      for _, p in ipairs(_P) do
        ck(owns(p, "MAGE"), "back at login from the records: " .. p.key)
        ck(owns(p, "WARRIOR") == (p.key ~= "dm"), "the Warrior's sets from its records: " .. p.key)
        ck(not clearBoss(p) and _gave == 0, "no box after an older version: " .. p.key)
      end
    ''', "a save an older version stripped before setKeep")

    # 8. the onyxiaclear test boost takes the set away for good (not back at the next login)
    run(Q, r'''
      local p
      for _, x in ipairs(_P) do if x.key == "ony" then p = x end end
      T:TestBoost("onyxiaclear")
      ck(not owns(p) and not (T:CD("MAGE").setKeep or {})[p.set.items[1].id], "the boost takes it away")
    ''', "the onyxiaclear boost")
    R = boot(load_addon, seed, "Ann", "MAGE", save(Q))
    run(R, r'''
      local p
      for _, x in ipairs(_P) do if x.key == "ony" then p = x end end
      ck(not owns(p), "not back at login")
      ck(clearBoss(p) and owns(p), "the next Onyxia kill gives it again")
    ''', "the onyxiaclear boost after a login")

    print("set repeat section (%d sets: the first clear once with the cat named, repeat clears by the boss and the "
          "group finder quiet, a reload, a second character, back after another class, other cats named in the "
          "note, a reload or relog inside, place matching, old saves, unknown ids, the companion-only box, the "
          "onyxiaclear boost): all checks passed" % n)

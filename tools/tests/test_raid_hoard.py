# 1.9.1: every real raid boss kill in WoW gives a Raider's Hoard (Dungeons.lua TCF:RaidHoardKill), once per
# boss each week (the realm's weekly reset) on each character. Checks:
#   - a real Onyxia kill (Onyxia's Lair, encounter 1084) pays one Hoard, with its notice, besides Onyxia's Brood
#   - the same boss again that week pays nothing (and says why); after the weekly reset it pays again
#   - another raid boss (not only a raid's last one) pays its own; a boss this version doesn't list pays too
#   - a wipe (success 0), a dungeon boss, and a raid boss's encounter in a dungeon pay nothing
#   - the boss is the same by encounter ID, NPC ID (any language) and English name; with everything hidden a
#     second ENCOUNTER_END still pays once
#   - double ENCOUNTER_END pays once (also across the weekly reset); a /reload after the kill pays nothing new;
#     a /reload mid-fight still pays
#   - unlisted bosses with non-Latin names, and several fully hidden bosses, each pay their own; a lockout
#     dated in the future is dropped
#   - another character pays its own; the lockouts are kept per character
#   - old saves load: a 1.9.0 save with no lockouts, a broken lockout table, the 1.8.0 test build's save
#   - test mode: the Onyxia kill boost pays the Hoard too, a boost and "New week" clear this week's lockouts
#   - what players read: the banner, the Treasure Bag and Shop sources, the Compendium, the real dungeon text
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_save_1536 as M   # its serializer (_ser, _dbString)
import test_deathroll as TD

# the realm's clock and weekly reset (Tuesday 15:00 UTC), with the computer's clock the same
CLOCK = r'''
  local W, D = 7 * 86400, 86400
  local RESET = 5 * D + 15 * 3600
  _srv = _srv or (math.floor((2000000000 - RESET) / W) * W + RESET + 3600)   -- an hour after a weekly reset
  GetServerTime = function() return _srv end
  C_DateAndTime = { GetSecondsUntilWeeklyReset = function()
    local start = math.floor((_srv - RESET) / W) * W + RESET
    return start + W - _srv
  end }
  time = function(t) if t then return os.time(t) end return _srv end
'''

HEAD = r'''
  local T = TapCatForever
  local W, D = 7 * 86400, 86400
  local bad = {}
  local function ck(c, m) if not c then bad[#bad + 1] = m end end
  local place = { "Onyxia's Lair", 249 }
  GetInstanceInfo = function() return place[1], _inInstance, 1, "Normal", 40, 0, false, place[2] end
  local bossNpc
  UnitGUID = function(u) if u == "boss1" and bossNpc then return "Creature-0-1-2-3-" .. bossNpc .. "-0001" end return nil end
  local ev = T.realBossEvents
  local function enter(name, id, kind) place = { name, id }; _inInstance = kind or "raid"; _fire("PLAYER_ENTERING_WORLD") end
  local function leave()
    _inInstance = false; _fire("ZONE_CHANGED_NEW_AREA")
    if T.db.dungeonRun and T.db.dungeonRun.leftAt then T.db.dungeonRun.leftAt = T.db.dungeonRun.leftAt - 3600; _fire("ZONE_CHANGED_NEW_AREA") end
  end
  local function kill(id, name, npc, success)
    bossNpc = npc
    ev.scripts.OnEvent(ev, "ENCOUNTER_START", id, name, 9, 40)
    _fire("ENCOUNTER_END", id, name, 9, 40, success == nil and 1 or success)
    bossNpc = nil
  end
  local function hoards() return T:ChestsOf("raid") end
  local function said(s, from)
    for i = (from or 0) + 1, #_notes do if _notes[i]:find(s, 1, true) then return _notes[i] end end
  end
  -- (1.9.1) what was a chat line is a notice (Notices.lua): every one is in _notes, the ones put on screen in _shown
  local function shown(s, from)
    for i = (from or 0) + 1, #_shown do if _shown[i]:find(s, 1, true) then return _shown[i] end end
  end
  local function plainChat(from)
    for i = (from or 0) + 1, #_notes do
      local l = _notes[i]
      ck(not l:find("!", 1, true) and not l:find("\226\128\148", 1, true) and not l:lower():find("test", 1, true), "plain notice: " .. l)
    end
  end
  T.db.ui.chat = true
'''
TAIL = r'''
  return table.concat(bad, "\n")
'''


def run(lua, code, what):
    r = lua.execute(HEAD + code + TAIL)
    if r:
        raise AssertionError("raid hoard (%s):\n%s" % (what, r))


MAIN = r'''
  local db = T.db
  local cd = T:CD()
  ck(T.RAID_HOARD_BY_ID[1084] and T.RAID_HOARD_BY_ID[1084][2] == "Onyxia", "Onyxia is a listed raid boss")
  local log0 = T.charData.raidHoards
  ck(log0 == nil or next(log0) == nil, "no lockouts yet")

  -- a wipe on Onyxia pays nothing
  local h0 = hoards()
  enter("Onyxia's Lair", 249)
  kill(1084, "Onyxia", 10184, 0)
  ck(hoards() == h0, "a wipe pays no Hoard")

  -- 1. the real Onyxia kill: one Hoard, its notice on screen (with "Notices in chat" off too), and Onyxia's Brood
  local c0, s0 = #_notes, #_shown
  db.ui.chat = false
  kill(1084, "Onyxia", 10184)
  db.ui.chat = true
  ck(hoards() == h0 + 1, "Onyxia's kill pays one Raider's Hoard: " .. hoards() - h0)
  local line = said("Onyxia: you earned a |c", c0)
  ck(line and line:find("Raider's Hoard|r (level " .. cd.level .. "). Open it from your Treasure Bag.", 1, true), "the notice: " .. tostring(line))
  ck(shown("Onyxia: you earned a |c", s0), "the Hoard's notice shows on screen")
  ck(T.COSMETIC_SET_BY_KEY.onyxia and T.db.owned[T.COSMETIC_SET_BY_KEY.onyxia.items[1].id], "Onyxia's Brood is still given")
  ck(T:RaidHoardPaidThisWeek("e1084") and T.charData.raidHoards.e1084 == _srv, "the time paid is saved on the character")
  if T.dungeonRewardWin then T.dungeonRewardWin:Hide() end
  -- 2. ENCOUNTER_END a second time for the same kill: nothing more, nothing said
  local c1 = #_notes
  _fire("ENCOUNTER_END", 1084, "Onyxia", 9, 40, 1)
  _fire("ENCOUNTER_END", _SECRET, "Onyxia", 9, 40, 1)
  ck(hoards() == h0 + 1, "a double ENCOUNTER_END pays once")
  ck(not said("Raider's Hoard", c1), "and says nothing about a Hoard: " .. tostring(_notes[#_notes]))

  -- the banner: every boss gives one once a week, and how many this raid has left for you
  T:ToggleWindow()
  local bl = table.concat(T:DungeonBannerLines() or {}, " / ")
  ck(bl:find("Every boss here gives you a Raider's Hoard, once a week for each boss on each character.", 1, true), "the banner tooltip: " .. bl)
  ck(bl:find("You have this week's Raider's Hoard from every boss here. More after the weekly reset.", 1, true), "the banner says Onyxia's is had: " .. bl)
  local short = T:DungeonBannerShort() or {}
  ck((short[3] or ""):find("Hoards this week: 1/1.", 1, true), "the banner's short line: " .. tostring(short[3]))
  for _, s in ipairs(short) do ck(#s:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "") <= 52, "a short banner line fits: " .. s) end
  for _, s in ipairs({ bl, table.concat(short, " / ") }) do ck(not s:find("!", 1, true) and not s:find("\226\128\148", 1, true), "plain banner: " .. s) end
  leave()

  -- 3. Onyxia again two days later, the same week: no Hoard, and a quiet notice says why (/tcf log, and chat
  -- with "Notices in chat" on, as with chat messages on before)
  _srv = _srv + 2 * D
  enter("Onyxia's Lair", 249)
  local c2, s2 = #_notes, #_shown
  kill(1084, "Onyxia", 10184)
  ck(hoards() == h0 + 1, "the same boss the same week pays nothing")
  ck(said("You already got a Raider's Hoard from Onyxia this week on this character. The next one comes after the weekly reset.", c2), "a notice says why: " .. tostring(_notes[#_notes]))
  ck(not shown("You already got a Raider's Hoard", s2), "quietly: in the log only")
  -- the same boss by her NPC ID (a hidden encounter ID, another language) or her English name (an ID this version doesn't know)
  kill(_SECRET, "Ониксия", 10184)
  kill(999003, "Onyxia")
  ck(hoards() == h0 + 1, "Onyxia by NPC ID or by name is the same boss: no second Hoard")
  -- a raid boss's encounter whose fight is still going on (Onyxia pulled with another): not Onyxia's
  leave()

  -- 4. other raid bosses: each pays its own, not only a raid's last boss; a wipe there pays nothing
  enter("Molten Core", 409)
  kill(663, "Lucifron", nil, 0)
  ck(hoards() == h0 + 1, "a wipe on Lucifron pays nothing")
  local c3 = #_notes
  kill(663, "Lucifron")
  ck(hoards() == h0 + 2 and said("Lucifron: you earned a |c", c3), "Lucifron (not the last boss) pays his own Hoard")
  kill(_SECRET, _SECRET, 11502)
  ck(hoards() == h0 + 3 and said("Ragnaros: you earned a |c", c3), "Ragnaros by his NPC ID alone pays his own")
  kill(672, "Ragnaros", 11502)
  ck(hoards() == h0 + 3, "and only once (by encounter ID after his NPC ID)")
  leave()
  -- a raid boss this version doesn't list (a WoW: Forever raid): by its encounter ID, then by its name
  enter("The Sunken Spire", 3999)
  local c4 = #_notes
  kill(99901, "Tidelord Vexx")
  ck(hoards() == h0 + 4 and said("Tidelord Vexx: you earned a |c", c4), "an unlisted raid boss pays a Hoard")
  kill(99901, "Tidelord Vexx")
  kill(_SECRET, "Tidelord Vexx")
  ck(hoards() == h0 + 4, "once a week")
  kill(_SECRET, "Deepcaller Ruun")
  ck(hoards() == h0 + 5 and said("Deepcaller Ruun: you earned", c4), "by its name when the ID is hidden")
  leave()
  -- everything hidden (place, ID, name and NPC): pays once, and a second ENCOUNTER_END pays nothing
  _srv = _srv + 600
  enter(_SECRET, _SECRET)
  kill(_SECRET, _SECRET)
  ck(hoards() == h0 + 6 and said("A raid boss: you earned a |c", c4), "a hidden raid boss pays a Hoard")
  _fire("ENCOUNTER_END", _SECRET, _SECRET, 9, 40, 1)
  ck(hoards() == h0 + 6, "a hidden boss's double ENCOUNTER_END pays once")
  leave()

  -- 5. dungeons pay no Hoard: a dungeon boss, and a raid boss's encounter ID in a dungeon
  enter("The Deadmines", 36, "party")
  kill(2747, "Edwin VanCleef", 639)
  kill(1084, "Onyxia", 10184)
  kill(1119, "Sapphiron")
  ck(hoards() == h0 + 6, "a boss in a dungeon pays no Hoard")
  ck(not T.charData.raidHoards.e1119, "and saves no lockout")
  leave()
  -- outside any instance: nothing
  _fire("ENCOUNTER_END", 1119, "Sapphiron", 9, 40, 1)
  ck(hoards() == h0 + 6, "an encounter outside an instance pays nothing")
  -- the group finder's completion of a raid is no boss kill
  enter("Molten Core", 409)
  _fire("LFG_COMPLETION_REWARD")
  ck(hoards() == h0 + 6, "the group finder's completion pays no Hoard")
  leave()

  -- 6. the weekly reset: Onyxia pays again (one second before it, still nothing)
  local left = C_DateAndTime.GetSecondsUntilWeeklyReset()
  _srv = _srv + left - 1
  enter("Onyxia's Lair", 249)
  kill(1084, "Onyxia", 10184)
  ck(hoards() == h0 + 6, "a second before the weekly reset: nothing")
  leave()
  _srv = _srv + 2
  enter("Onyxia's Lair", 249)
  local c5 = #_notes
  kill(1084, "Onyxia", 10184)
  ck(hoards() == h0 + 7 and said("Onyxia: you earned a |c", c5), "after the weekly reset Onyxia pays again")
  local bl2 = table.concat(T:DungeonBannerLines() or {}, " / ")
  ck(bl2:find("You have this week's Raider's Hoard from every boss here", 1, true), "the banner: " .. bl2)
  leave()
  -- in Molten Core this week: the banner lists the bosses still waiting
  enter("Molten Core", 409)
  kill(664, "Magmadar")
  local bl3 = table.concat(T:DungeonBannerLines() or {}, " / ")
  ck(bl3:find("Raider's Hoards still waiting this week: Lucifron, Gehennas,", 1, true) and not bl3:find("Magmadar,", 1, true), "Molten Core's banner: " .. bl3)
  ck(((T:DungeonBannerShort() or {})[3] or ""):find("Hoards this week: 1/10.", 1, true), "Molten Core's short line: " .. tostring((T:DungeonBannerShort() or {})[3]))
  leave()
  -- old entries are dropped (last week's Lucifron, two weeks ago)
  T.charData.raidHoards.e9 = _srv - 3 * W
  T.charData.raidHoards[5] = _srv
  T.charData.raidHoards.junk = "x"
  local log = T.RaidHoardLog()
  ck(log.e9 == nil and log[5] == nil and log.junk == nil and log.e1084 and log.e664, "old and broken entries are dropped, this week's kept")
  plainChat(c0)
'''

ALT = r'''
  local h0 = hoards()
  ck(T.charData.raidHoards == nil or next(T.charData.raidHoards) == nil, "the other character has no lockouts")
  enter("Onyxia's Lair", 249)
  kill(1084, "Onyxia", 10184)
  ck(hoards() == h0 + 1, "another character pays its own Hoard")
  kill(1084, "Onyxia", 10184)
  ck(hoards() == h0 + 1, "once")
  leave()
'''

BACK = r'''
  ck(T.charData.raidHoards and T.charData.raidHoards.e1084 and T.charData.raidHoards.e664, "the first character's lockouts are its own")
  local h0 = hoards()
  enter("Onyxia's Lair", 249)
  kill(1084, "Onyxia", 10184)
  ck(hoards() == h0, "still locked on the first character")
  -- mid-fight: Gehennas is pulled, then the UI reloads (in the next runtime)
  leave()
  enter("Molten Core", 409)
  ev.scripts.OnEvent(ev, "ENCOUNTER_START", 665, "Gehennas", 9, 40)
  _killed = { hoards = hoards() }
'''

# after the /reload: the same character, same clock
RELOADED = r'''
  ck(T.charData.raidHoards and T.charData.raidHoards.e1084 and T.charData.raidHoards.e664, "the lockouts survive a /reload")
  local h0 = hoards()
  enter("Onyxia's Lair", 249)
  local c0 = #_notes
  -- an ENCOUNTER_END for Onyxia seen again after the reload: nothing, and nothing said (the same kill)
  _fire("ENCOUNTER_END", 1084, "Onyxia", 9, 40, 1)
  ck(hoards() == h0 and not said("Raider's Hoard", c0), "a /reload after the kill pays nothing new")
  leave()
  -- the fight pulled before the reload ends after it: Gehennas pays (no ENCOUNTER_START seen in this session)
  enter("Molten Core", 409)
  _fire("ENCOUNTER_END", 665, "Gehennas", 9, 40, 1)
  ck(hoards() == h0 + 1, "a reload mid-fight still pays the kill")
  leave()

  -- test mode: the Onyxia kill boost pays the Hoard too, and the lockouts can be cleared
  T.db.ui.testMode = true
  local keys = {}
  for _, b in ipairs(T.TEST_BOOSTS) do keys[b.key] = b end
  ck(keys.onyxiakill and keys.raidhoardreset and T.TEST_WEEK_RESETS.raidhoards, "the boosts and the week reset are registered")
  local h1 = hoards()
  ck(T:TestBoost("onyxiakill") == false and hoards() == h1, "the kill boost: Onyxia already paid this week")
  ck(T:TestBoost("raidhoardreset") and next(T.charData.raidHoards) == nil, "the reset boost clears this week's lockouts")
  ck(T:TestBoost("onyxiakill") and hoards() == h1 + 1, "the kill boost pays the Hoard like a real kill")
  ck(T:TestBoost("onyxiakill") == false and hoards() == h1 + 1, "and only once")
  T:TestNewWeek()
  ck(next(T.charData.raidHoards) == nil, "New week clears the lockouts")
  ck(T:TestBoost("onyxiakill") and hoards() == h1 + 2, "and Onyxia pays again")
  if T.dungeonRewardWin then T.dungeonRewardWin:Hide() end
  T.db.ui.testMode = false

  -- what players read
  local raidSrc
  for _, l in ipairs(T.CHEST_SOURCES) do if l:find("^Raider's Hoard:") then raidSrc = l end end
  ck(raidSrc and raidSrc:find("every raid boss you defeat in real WoW (once a week for each boss, on each character)", 1, true), "the Hoard's source list: " .. tostring(raidSrc))
  ck(T.CHEST_BAG_TEXT.raid:find("Real WoW raid bosses (each one once a week)", 1, true), "the Treasure Bag's Comes from: " .. T.CHEST_BAG_TEXT.raid)
  ck(T.DUNGEON_CHEST_TEXT:find("Every boss you defeat in a real raid gives a Raider's Hoard, once a week for each boss on each character.", 1, true), "the real dungeon text: " .. T.DUNGEON_CHEST_TEXT)
  local leg
  for _, it in ipairs(T:Legendaries()) do leg = leg or it end
  local how = leg and table.concat(T:HowToGet(leg), " / ") or ""
  ck(how:find("Raider's Hoards come from raids: real raid bosses in WoW (each one once a week)", 1, true), "a Legendary's sources: " .. how)
  for _, s in ipairs({ raidSrc or "", T.CHEST_BAG_TEXT.raid, T.DUNGEON_CHEST_TEXT, how }) do
    ck(not s:find("!", 1, true) and not s:find("\226\128\148", 1, true) and not s:lower():find("test", 1, true), "plain text: " .. s)
    ck(not s:find("no Raider's Hoard", 1, true) and not s:find("only looks", 1, true), "no text says real raids give no Hoard: " .. s)
  end
'''

# edge cases from review: non-Latin names, several hidden bosses, a hidden ID then a visible one, a double
# event across the weekly reset, a lockout dated in the future
EDGE = r'''
  local h0 = hoards()
  -- two raid bosses this version doesn't list, with Russian (or Chinese) names: each pays its own
  enter("Затонувший шпиль", 3999)
  local c0 = #_notes
  kill(99901, "Повелитель глубин")
  ck(hoards() == h0 + 1, "an unlisted boss with a Russian name pays")
  _srv = _srv + 600
  kill(99902, "Другой босс")
  ck(hoards() == h0 + 2, "a second unlisted boss with a Russian name pays its own")
  _srv = _srv + 600
  kill(99903, "深渊之王")
  ck(hoards() == h0 + 3, "an unlisted boss with a Chinese name pays its own")
  _srv = _srv + 600
  local c1 = #_notes
  kill(_SECRET, "Другой босс")
  ck(hoards() == h0 + 3 and said("from Другой босс this week", c1), "the same unlisted boss by name: once a week")
  ck(T.charData.raidHoards["n:"] == nil, "no empty name key")
  _srv = _srv + 600
  kill(99904, "...")
  ck(hoards() == h0 + 4, "a name with no letters is no key, the ID still pays")
  leave()
  -- two different bosses with everything hidden, ten minutes apart: each pays; a double event pays once
  _srv = _srv + 600
  enter(_SECRET, _SECRET)
  kill(_SECRET, _SECRET)
  _fire("ENCOUNTER_END", _SECRET, _SECRET, 9, 40, 1)
  ck(hoards() == h0 + 5, "a hidden boss pays once")
  _srv = _srv + 600
  kill(_SECRET, _SECRET)
  ck(hoards() == h0 + 6, "a second hidden boss pays its own")
  leave()
  -- Lucifron with a hidden ID and a Russian name (his NPC ID), then by ID: the same boss
  _srv = _srv + 600
  enter("Огненные Недра", 409)
  kill(_SECRET, "Люцифрон", 12118)
  ck(hoards() == h0 + 7 and T.charData.raidHoards.e663, "Lucifron by his NPC ID is Lucifron")
  _srv = _srv + 600
  local c2 = #_notes
  kill(663, "Lucifron")
  ck(hoards() == h0 + 7 and said("from Lucifron this week", c2), "and pays nothing more by ID")
  -- a lockout dated a month ahead (a wrong clock) is dropped, and that boss pays
  T.charData.raidHoards.e670 = _srv + 30 * D
  ck(T.RaidHoardLog().e670 == nil, "a lockout dated in the future is dropped")
  _srv = _srv + 600
  kill(670, "Golemagg the Incinerator")
  ck(hoards() == h0 + 8, "and Golemagg pays")
  leave()
  -- a kill 30 seconds before the weekly reset, its second ENCOUNTER_END 10 seconds after it: one Hoard
  _srv = _srv + C_DateAndTime.GetSecondsUntilWeeklyReset() - 30
  enter("Onyxia's Lair", 249)
  kill(1084, "Onyxia", 10184)
  ck(hoards() == h0 + 9, "Onyxia just before the reset pays")
  _srv = _srv + 40
  local c3 = #_notes
  _fire("ENCOUNTER_END", 1084, "Onyxia", 9, 40, 1)
  ck(hoards() == h0 + 9 and not said("Raider's Hoard", c3), "its double event just after the reset pays nothing")
  _srv = _srv + 3600
  kill(1084, "Onyxia", 10184)
  ck(hoards() == h0 + 10, "a real kill in the new week pays")
  leave()
  plainChat(c0)
'''

# an old save with a broken lockout table still loads, and pays
BROKEN = r'''
  local h0 = hoards()
  enter("Onyxia's Lair", 249)
  local ok, e = pcall(function() return table.concat(T:DungeonBannerLines() or {}, " / ") end)
  ck(ok and e:find("Raider's Hoards still waiting this week: Onyxia.", 1, true), "the banner with a broken lockout table: " .. tostring(e))
  kill(1084, "Onyxia", 10184)
  ck(hoards() == h0 + 1 and type(T.charData.raidHoards) == "table", "a broken lockout table: the kill still pays")
  leave()
'''

# the 1.8.0 test build's save: loads, and its first Onyxia kill pays
OLD180 = r'''
  local h0 = hoards()
  enter("Onyxia's Lair", 249)
  kill(1084, "Onyxia", 10184)
  ck(hoards() == h0 + 1, "a 1.8.0 save: Onyxia pays a Hoard")
  leave()
'''


def boot(load_addon, seed, name, db=None, cls=None, srv=None):
    lua = load_addon(login=False)
    lua.execute("math.randomseed(%d)" % seed)
    lua.execute(TD.CLIENT)
    if srv is not None:
        lua.execute("_srv = %d" % srv)
    lua.execute(CLOCK)
    lua.execute('_charName = "%s"' % name)
    if cls:
        lua.execute('UnitClass = function() return "%s", "%s" end' % (cls.title(), cls))
    if db:
        lua.execute("TapCatForeverDB = loadstring(%r)()" % db)
    lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    return lua


def check(seed, load_addon):
    lua = boot(load_addon, seed, "Kittyhawk")
    run(lua, MAIN, "kills, weeks and texts")
    lua.execute('_loginAs("Raidalt")')
    run(lua, ALT, "another character")
    lua.execute('_loginAs("Kittyhawk")')
    run(lua, BACK, "back on the first character")
    # a /reload: the saved variables written out and read back by a fresh copy of the addon
    lua.execute(M.SER)
    db = "return " + lua.eval("_dbString()")
    srv = int(lua.eval("_srv"))
    lua2 = boot(load_addon, seed, "Kittyhawk", db=db, srv=srv)
    run(lua2, RELOADED, "after a /reload")

    # an old save: the lockouts were never saved (1.9.0), or saved broken
    lua.execute(r'''
      local sv = TapCatForeverDB
      for _, ch in pairs(sv.chars) do ch.raidHoards = nil end
      sv.chars["Kittyhawk-Forever"].raidHoards = "broken"
    ''')
    db = "return " + lua.eval("_dbString()")
    lua3 = boot(load_addon, seed, "Kittyhawk", db=db, srv=srv + 8 * 86400)
    run(lua3, BROKEN, "an old save")

    lua5 = boot(load_addon, seed, "Edgecase")
    run(lua5, EDGE, "non-Latin names, hidden bosses, the reset edge, a future lockout")

    path = os.path.join(HERE, "fixtures", "save_180test.lua")
    src = open(path).read()
    src = src[src.index("return "):]
    lua4 = boot(load_addon, seed, "Gem", db=src, cls="MAGE")
    run(lua4, OLD180, "the 1.8.0 test build's save")
    print("raid hoard section (a Raider's Hoard for every real raid boss kill, once per boss each week per character: "
          "Onyxia and other bosses, wipes, dungeons, the weekly reset, double events, reloads, hidden IDs and names, "
          "old saves, test boosts, player texts): all checks passed")


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(HERE, ".."))
    import test_harness
    sys.modules["__main__"].LB_CLIENT = test_harness.LB_CLIENT
    check(int(sys.argv[1]) if len(sys.argv) > 1 else 1, test_harness.load_addon)

# 2.0: gifts from the TapCat Discord. "host giveaways that we can like honor next patch with an item set or some shit,
# or like a special title or something idk, or tapcat coins to their wow character name i feel like we could do that
# automatically and have it tracked right?" The Discord bot writes winners into giveaways/winners.json,
# tools/make_gifts.py turns it into GiftsData.lua (hashes only), Gifts.lua gives each prize once at login.
# Checks:
#   - the tool: Core.lua's keyHash (the developer's two name hashes), names and realms normalized like the addon
#     (A-Z and Latin-1's accented capitals lowered byte for byte, NFC, so an accented name hashes the same in Python
#     and Lua), every kind of bad file refused with
#     its reason (unknown prize or key, duplicate id, empty name or realm, bad amount, unknown field, a name in the
#     note, an exclamation mark), the example renders without a name in it, the real file starts empty and
#     GiftsData.lua is what it makes (the release check), and the example winners are only in the test fixture
#   - giving: the winner gets 25,000 TapCoins (counted for achievements, kept apart in db.giftCoins) and a title
#     once, with one notice; a relog gives nothing again; the same name on another realm gets only its own gift;
#     the wrong realm gets nothing; with no realm from the game a gift goes by name, and one the account already
#     got is not given again; a character's own record holds even if the account's is lost; a reset keeps them
#   - WoW: Forever's two-word names (UnitName gives the first word, UnitFullName the second where the realm goes),
#     and a name the game hides until it comes back on our own messages (TCF.LearnSelf)
#   - the set: all nine cats get the six pieces, where they came from is noted, a lost piece comes back; the
#     Compendium's lines ("Win a TapCat Discord giveaway"), the Item Sets tag and tooltip
#   - the titles: the picker's "TapCat Discord" group, "Win a TapCat Discord giveaway." while not earned
#   - the card: shows when the window opens (after the Welcome back card), its title, lines and buttons, plain text,
#     "Show this title" and "Wear the set", not again once closed; the Welcome back line when that card is due
#   - the test boosts (give each prize, forget, take away)
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import make_gifts as M

FIXTURE = os.path.join(HERE, "fixtures", "winners_example.json")


def ck(c, m):
    if not c: raise AssertionError("gifts: " + m)


def refused(entries, want):
    try:
        M.validate(entries)
    except M.WinnersError as e:
        ck(want in str(e), "refused for the wrong reason (want %r): %s" % (want, e))
        return str(e)
    raise AssertionError("gifts: a bad winners file was accepted (want %r): %r" % (want, entries))


def check_tool():
    # Core.lua's keyHash: the developer's names (DevView.lua DEV_NAME_HASH)
    ck(M.key_hash("ziggutrip") == 1306739114 and M.key_hash("ziggu") == 282723659, "keyHash matches Core.lua")
    ck(M.char_key("Ziggu Trip", "Moonfang's Rest") == "ziggutrip-moonfangsrest", "name-realm key")
    ck(M.char_key("SIR WHISKERS", "whisker-vale") == "sirwhiskers-whiskervale", "capitals, spaces and hyphens")
    ck(M.lower_az("\u00c9LODIE \u00d7") == "\u00e9lodie \u00d7", "A-Z and Latin-1's accented capitals are lowered (not the times sign)")
    ck(M.char_key("\u00e9lodie", "Whisker Vale") == M.char_key("\u00c9lodie", "Whisker Vale") == M.char_key("E\u0301lodie", "whisker vale"),
       "an accented capital, a small one and a decomposed accent are one name")
    ck(M.norm_realm("Kel\u2019Thuzad") == M.norm_realm("Kel'Thuzad") == "kelthuzad", "a typographic apostrophe in a realm")
    good = json.load(open(FIXTURE, encoding="utf-8"))
    ck(len(M.validate(good)) == 4, "the example is valid")
    one = dict(good[0])
    refused([one, dict(one)], "duplicate id")
    refused([dict(one, character="")], "character is missing or empty")
    refused([dict(one, character="   ")], "character is missing or empty")
    refused([dict(one, realm="")], "realm is missing or empty")
    refused([dict(one, realm="- '")], "is not a realm name")
    refused([dict(one, id="")], "id is missing or empty")
    refused([dict(one, id="a b")], "use letters, digits")
    refused([dict(one, date="27/12/2026")], "is not YYYY-MM-DD")
    refused([dict(one, prize="mount")], "unknown prize")
    t = {k: v for k, v in good[1].items()}
    refused([dict(t, key="title_kingofcats")], "unknown title key")
    refused([dict(t, prize="set")], "unknown set key")
    refused([t, dict(t, id="2027-02-01-again", character="PAWSLEY", realm="whisker-vale")], "already won title_luckypaw")
    refused([dict(one, amount=0)], "coins are a whole number from 1 to 100,000")
    refused([dict(one, amount=100001)], "coins are a whole number from 1 to 100,000")
    refused([dict(one, amount="25000")], "coins are a whole number")
    refused([dict(one, amount=True)], "coins are a whole number")
    refused([dict(one, key="title_luckypaw")], "a coins prize has an amount, not a key")
    refused([dict(one, colour="blue")], "unknown field 'colour'")
    refused([dict(one, note="Weekly paw giveaway!")], "exclamation mark")
    refused([dict(one, note="Paw giveaway \u2014 week 1")], "long dash")
    refused([dict(one, note="Pawsley wins")], "the winner's name is in the id or note")
    refused([dict(one, id="2026-12-27-pawsley")], "the winner's name is in the id or note")
    refused([dict(one, character="Paws-ley")], "a name is only letters")
    refused([dict(one, character="Pawsley2")], "a name is only letters")
    refused([dict(one, character="Paws\u200bley")], "a name is only letters")
    refused([dict(one, date="20261227")], "is not YYYY-MM-DD")
    refused([dict(one, note="Weekly paw giveaway \U0001f43e")], "emoji")
    refused([dict(one, note="Weekly paw giveaway.")], "ends with punctuation")
    refused([dict(one, note="Weekly  paw giveaway")], "two in a row")
    refused([dict(one, character="Sir Whiskers", note="Sir whiskers wins")], "the winner's name is in the id or note")
    refused([dict(one, character="Sir Whiskers", note="Go sirwhiskers")], "the winner's name is in the id or note")
    # a short name inside another word is not the name ("Al" in "Annual raffle")
    ck(len(M.validate([dict(one, character="Al", note="Annual raffle")])) == 1, "a short name inside a word is fine")
    refused({"winners": []}, "must be a JSON list")
    msg = refused([dict(one, prize="mount"), dict(one, id="x2", character="")], "2 problems")
    ck("winner 1" in msg and "winner 2" in msg, "every problem is listed: " + msg)
    # the generated Lua: hashes and notes only
    text = M.render(M.validate(good))
    for w in good:
        ck(w["character"] not in text and w["character"].lower() not in text.lower() and w["realm"] not in text, "no names in GiftsData.lua")
    ck(text.count("\n  { ") == 4 and 'note = "Weekly paw giveaway"' in text and "amount = 25000" in text and 'key = "set_discord"' in text, "the example renders")
    ck(("k = %d" % M.key_hash("pawsley-whiskervale")) in text and ("n = %d" % M.key_hash("pawsley")) in text, "k and n hashes")
    ck(M.render([]).strip().endswith("TCF.GIFTS = {}"), "an empty file renders an empty list")
    # the real file: starts empty, and GiftsData.lua is what it makes (the release check, make_gifts.py --check)
    real = json.load(open(os.path.join(ROOT, "giveaways", "winners.json"), encoding="utf-8"))
    ck(real == [], "the real winners file starts empty: %r" % real)
    have = open(os.path.join(ROOT, "GiftsData.lua"), encoding="utf-8").read()
    ck(have == M.build(os.path.join(ROOT, "giveaways", "winners.json")), "GiftsData.lua is up to date with giveaways/winners.json (run tools/make_gifts.py)")
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()):
        ck(M.main(["--check"]) == 0, "make_gifts.py --check passes")
    for w in good:
        ck(w["character"] not in have, "the example winners are only in the test fixture")
    # the packaged addon leaves the winners file out (it has names in it)
    ck("  - giveaways" in open(os.path.join(ROOT, ".pkgmeta"), encoding="utf-8").read(), ".pkgmeta leaves giveaways/ out of the package")
    return text


SETUP = r'''
_realm = "Whisker Vale"
function GetRealmName() return _realm end
GetNormalizedRealmName = nil
UnitFullName = nil
ReloadUI = function() _reloaded = true end
function _login(name)
  _charName = name
  _notes, _shown = {}, {}
  _fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")
end
function _discordNotes()
  local n, last = 0, nil
  for _, m in ipairs(_shown) do if tostring(m):find("TapCat Discord", 1, true) then n = n + 1; last = m end end
  return n, last
end
'''

BODY = r'''
local T = TapCatForever
local fails = {}
local function ck(c, m) if not c then fails[#fails + 1] = m end end
local function clean(s, what)
  s = tostring(s or "")
  ck(not s:find("!", 1, true), what .. ": no exclamation marks: " .. s)
  ck(not s:find("\226\128\148", 1, true), what .. ": no em dashes: " .. s)
  ck(not s:lower():find("test mode", 1, true), what .. ": never mentions test mode: " .. s)
end
BreakUpLargeNumbers = nil   -- (the game's own puts in commas; the mock's doesn't)
local function plainText(s) return (tostring(s or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")) end
local db = function() return T.db end

-- the hash and names, the same as the tool's
ck(T.GiftHash("ziggutrip") == 1306739114, "Lua keyHash")
ck(T.GiftHash(T.GiftNormName("\195\137lodie") .. "-" .. T.GiftNormRealm("Whisker Vale")) == _pyAccent, "an accented name hashes the same in Lua and Python")
ck(T.GiftNormRealm("Moonfang's Rest") == "moonfangsrest" and T.GiftNormName("Sir Whiskers") == "sirwhiskers", "normalized like the tool")
ck(T.GiftNormName("\195\137LODIE") == "\195\169lodie" and T.GiftNormName("A\195\151B") == "a\195\151b", "Latin-1 accented capitals lowered in Lua too, not the times sign")

-- 1. Pawsley on Whisker Vale: the coins and the Lucky Paw, once, with one notice
_login("Nobody")   -- (the day's treat and the rest of a first login, so only the gift changes the TapCoins below)
local c0, e0 = T.db.coins, T.db.coinsEarned
ck(not next(T.db.giftsGiven or {}) and _discordNotes() == 0, "nothing for a character who won nothing")
_login("Pawsley")
ck(T.db.coins == c0 + 25000, "25,000 TapCoins given: " .. (T.db.coins - c0))
ck(T.db.coinsEarned == e0 + 25000 and T.db.giftCoins == 25000, "the gift counts for TapCoins earned (achievements) and is kept apart in giftCoins")
ck(T.db.titles["the Lucky Paw"] and not T.db.titles["Discord Champion"], "the Lucky Paw, not Discord Champion (another realm's)")
ck(T.db.giftsGiven["2026-12-27-weekly"] and T.db.giftsGiven["2027-01-01-newyear"] and not T.db.giftsGiven["2027-01-10-champ"], "kept account-wide")
ck(T.charData.gifts["2026-12-27-weekly"] and T.charData.gifts["2027-01-01-newyear"], "kept on the character")
local n, line = _discordNotes()
ck(n == 1, "one notice on screen: " .. n)
ck(plainText(line) == "2 gifts from the TapCat Discord: 25,000 TapCoins and New title: the Lucky Paw.", "the notice: " .. plainText(line))
clean(line, "notice")
local owned = 0
for _, it in ipairs(T.COSMETIC_SET_BY_KEY.discord.items) do if T.db.owned[it.id] then owned = owned + 1 end end
ck(owned == 0, "no set for Pawsley (it was Sir Whiskers' prize)")
-- one gift alone reads as the line asked for
ck(plainText(T.GiftLine({ prize = "coins", amount = 25000, note = "Weekly paw giveaway" })) == "A gift from the TapCat Discord: Weekly paw giveaway. 25,000 TapCoins.", "one gift's line")
ck(plainText(T.GiftLine({ prize = "title", key = "title_luckypaw", note = "New year raffle" })) == "A gift from the TapCat Discord: New year raffle. New title: the Lucky Paw.", "a title's line")
ck(plainText(T.GiftLine({ prize = "set", key = "set_discord", note = "Server birthday giveaway" })) == "A gift from the TapCat Discord: Server birthday giveaway. The TapCat Discord Party set for all your cats.", "a set's line")

-- 2. a relog gives nothing again
local c1 = T.db.coins
_login("Pawsley")
ck(T.db.coins == c1 and _discordNotes() == 0, "a relog gives nothing again")
-- /tcf giftname: what to give the bot
local nchat = #_chat
SlashCmdList.TAPCATFOREVER("giftname")
ck(#_chat == nchat + 1 and plainText(_chat[#_chat]):find("For TapCat Discord giveaways this character is Pawsley on Whisker Vale. Gifts received on this account: 2.", 1, true), "giftname: " .. tostring(_chat[#_chat]))
clean(_chat[#_chat], "giftname")

-- 3. the same name on another realm (the same account): only that realm's gift
_realm = "Moonfang's Rest"
_login("Pawsley")
ck(T.db.coins == c1, "no coins again on another realm")
ck(T.db.titles["Discord Champion"] and T.db.giftsGiven["2027-01-10-champ"], "Moonfang's Rest's Pawsley gets Discord Champion")
ck(_discordNotes() == 1, "its own notice")

-- 4. the game won't say the realm: by name alone, and what the account already got is not given again
_realm = ""
_login("Pawsley")
ck(T.db.coins == c1 and _discordNotes() == 0, "with no realm, nothing the account already got")
ck(T:GiftNameLine() == "For TapCat Discord giveaways this character is Pawsley. The game doesn't tell addons your realm here, so give the realm you see in game. Gifts received on this account: 3.", "giftname without a realm: " .. T:GiftNameLine())
-- a character's own record holds even if the account's record is lost
_realm = "Whisker Vale"
TapCatForeverDB.giftsGiven = nil
_login("Pawsley")
ck(T.db.coins == c1 and _discordNotes() == 0, "the character's own record still stops a second gift")
TapCatForeverDB.giftsGiven = { ["2026-12-27-weekly"] = { prize = "coins" }, ["2027-01-01-newyear"] = { prize = "title", key = "title_luckypaw" },
  ["2027-01-10-champ"] = { prize = "title", key = "title_discordchampion" } }

-- 5. the wrong realm, a fresh account: nothing at all
local acct = TapCatForeverDB
TapCatForeverDB = nil
_realm = "Forever"
_login("Pawsley")
ck(not next(T.db.giftsGiven or {}) and _discordNotes() == 0 and not (T.db.titles or {})["the Lucky Paw"], "the wrong realm gets nothing")
ck(not T.db.giftCoins, "no coins on the wrong realm")
-- a realm the game won't say, on a fresh account: by name (Pawsley's three gifts)
_realm = ""
_login("Pawsley")
ck(T.db.giftsGiven["2026-12-27-weekly"] and T.db.giftsGiven["2027-01-10-champ"] and T.db.giftCoins == 25000, "no realm from the game: matched by name alone")
-- a reset of everything keeps the gifts given
T:ResetProgress("all")
ck(_reloaded and TapCatForeverDB.giftsGiven and TapCatForeverDB.giftsGiven["2026-12-27-weekly"], "a reset keeps what was given")
TapCatForeverDB = acct
_login("Nobody")

-- 6. Sir Whiskers, WoW: Forever style: UnitName gives "Sir", UnitFullName "Sir", "Whiskers"; the set
_realm = "Whisker Vale"
local before = {}
for _, cl in ipairs(T.CLASSES) do
  local o = T.db.classData[cl.key].owned
  for _, it in ipairs(T.COSMETIC_SET_BY_KEY.discord.items) do ck(not o[it.id], "no cat has the set yet: " .. cl.key) end
end
local realUnitName = UnitName
UnitName = function(u) if u == "player" then return "Sir" end return realUnitName(u) end
UnitFullName = function(u) if u == "player" then return "Sir", "Whiskers" end end
_login("Sir")
local def = T.COSMETIC_SET_BY_KEY.discord
for _, cl in ipairs(T.CLASSES) do
  local o = T.db.classData[cl.key].owned
  local have = 0
  for _, it in ipairs(def.items) do if o[it.id] then have = have + 1 end end
  ck(have == #def.items and #def.items == 6, "every cat has the six pieces: " .. cl.key .. " " .. have)
end
ck(T:GiftNameLine():find("this character is Sir Whiskers on Whisker Vale.", 1, true), "giftname, a two-word name: " .. T:GiftNameLine())
-- one name only: Sir Whiskers never claims a gift won by a character called Sir
local idn = T:GiftIdentity()
ck(#idn == 1 and idn[1] == "sirwhiskers", "one name for a two-word name: " .. table.concat(idn, ","))
local sirs = { { id = "sir-1", k = T.GiftHash("sir-whiskervale"), n = T.GiftHash("sir"), prize = "coins", amount = 5 } }
ck(#T:GiftsForMe(sirs) == 0, "Sir Whiskers doesn't get Sir's gift")
local rec = T:ItemSourceRecord("set_discord_hat", "WARRIOR")
ck(rec and rec.first and tostring(rec.first[1]):find("TapCat Discord", 1, true), "where the hat came from: " .. tostring(rec and rec.first and rec.first[1]))
local n2, line2 = _discordNotes()
ck(n2 == 1 and plainText(line2) == "A gift from the TapCat Discord: Server birthday giveaway. The TapCat Discord Party set for all your cats.", "the set's notice: " .. plainText(line2))
-- a piece an older version took comes back quietly
T.db.classData.MAGE.owned.set_discord_vest = nil
_login("Sir")
ck(T.db.classData.MAGE.owned.set_discord_vest and _discordNotes() == 0, "a lost piece comes back quietly")
UnitFullName = nil
UnitName = realUnitName

-- 7. a name the game hides comes back on our own messages (Party.lua TCF.LearnSelf)
local acct2 = TapCatForeverDB
TapCatForeverDB = nil
UnitName = function(u) if u == "player" then return _SECRET end return realUnitName(u) end
_login("Pawsley")
ck(not next(T.db.giftsGiven or {}), "no gift while the name is hidden")
T.LearnSelf("Pawsley-WhiskerVale")
ck(T.db.giftsGiven["2026-12-27-weekly"] and T.db.giftCoins == 25000, "given once the name came back on our own messages")
local idl = T:GiftIdentity()
ck(#idl == 1 and idl[1] == "pawsley", "the name on our own messages is the one name: " .. table.concat(idl, ","))
UnitName = realUnitName
T.SelfSender, T.SelfBase = nil, nil
TapCatForeverDB = acct2
_login("Pawsley")

-- 8. the Compendium and Item Sets
local hat = T.ITEMS.set_discord_hat
local how = T:HowToGet(hat)
ck(how[1] == "Win a TapCat Discord giveaway", "the Compendium's first line: " .. tostring(how[1]))
ck(plainText(how[2] or ""):find("TapCat Discord Party set (6/6), cosmetic only: party hat, vest, cape, party popper, balloon, confetti", 1, true), "the set line: " .. plainText(how[2] or ""))
for _, l in ipairs(how) do clean(l, "Compendium") end
ck(hat.source == "set" and hat.giftSet and not hat.realDungeon, "a giveaway set piece")
for _, list in pairs(T.BOSS_COSMETICS) do for _, id in ipairs(list) do ck(not id:find("^set_discord"), "not an Adventure drop: " .. id) end end
ck(T.CosmeticSetTag(def) == "Discord", "the Item Sets tag: " .. tostring(T.CosmeticSetTag(def)))
local tip = {}
local tt = { AddLine = function(_, s) tip[#tip + 1] = tostring(s) end }
T:CosmeticSetTooltip(tt, def)
ck(table.concat(tip, " | "):find("Win a TapCat Discord giveaway. The whole set comes at once, for all your cats.", 1, true), "the Item Sets tooltip: " .. table.concat(tip, " | "))
-- a cat without it reads (0/6)
local saved = T.db.classData.DRUID.owned
T.db.classData.DRUID.owned = {}
T:SetClass("DRUID")
ck(plainText(T:HowToGet(hat)[2] or ""):find("(0/6)", 1, true), "a cat without the set: " .. plainText(T:HowToGet(hat)[2] or ""))
-- Completionist stays in reach: a giveaway piece counts toward a cat's collection only when it has it
local nD, totD = T:CountOwned("DRUID")
T.db.classData.DRUID.owned.set_discord_hat = 1
local nD1, totD1 = T:CountOwned("DRUID")
ck(totD1 == totD + 1 and nD1 == nD + 1, "giveaway pieces count toward the collection only when owned: " .. totD .. " -> " .. totD1)
T.db.classData.DRUID.owned.set_discord_hat = nil
local wantAll = 0
for _, it in ipairs(T.ITEM_LIST) do if it.giftSet then wantAll = wantAll + 1 end end
ck(wantAll == 6, "six giveaway pieces")
T.db.classData.DRUID.owned = saved
T:SetClass("MAGE")
-- no chest, shop or Faire ever holds a piece
for i = 1, 200 do
  local it = T:RollItem(T:RollRarity({ 0, 0, 0, 50, 50 }), true)
  ck(not (it and it.giftSet), "a chest never holds a giveaway piece")
end

-- 9. the titles: their own group in the picker
local grp
for _, g in ipairs(T:TitleCatalog()) do if g.key == "discord" then grp = g end end
ck(grp and grp.name == "TapCat Discord" and #grp.titles == 2, "the TapCat Discord group")
if grp then
  ck(grp.titles[1].title == "the Lucky Paw" and grp.titles[2].title == "Discord Champion", "its two titles")
  for _, e in ipairs(grp.titles) do ck(e.how == "Win a TapCat Discord giveaway." and e.earned, "how and earned: " .. e.title) end
end
local oldTitles = T.db.titles
T.db.titles = {}
for _, g in ipairs(T:TitleCatalog()) do
  if g.key == "discord" then for _, e in ipairs(g.titles) do ck(not e.earned and e.how == "Win a TapCat Discord giveaway.", "not earned: " .. e.title) end end
end
ck(not T:SetTitle("Discord Champion"), "an unearned giveaway title can't be chosen")
T.db.titles = oldTitles
ck(T:SetTitle("Discord Champion") and T:GetTitle() == "Discord Champion", "a giveaway title can be chosen")
T:SetTitle(nil)

return table.concat(fails, "\n")
'''

CARD = r'''
local T = TapCatForever
local fails = {}
local function ck(c, m) if not c then fails[#fails + 1] = m end end
local function clean(s, what)
  s = tostring(s or "")
  ck(not s:find("!", 1, true), what .. ": no exclamation marks: " .. s)
  ck(not s:find("\226\128\148", 1, true), what .. ": no em dashes: " .. s)
  ck(not s:lower():find("test mode", 1, true), what .. ": never mentions test mode: " .. s)
end
BreakUpLargeNumbers = nil
local function plainText(s) return (tostring(s or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")) end
local function tick(n) for i = 1, n or 4 do _update(0.3) end end
-- (the mock doesn't show a frame's children with it: the window's watchers are told, as in the game)
local function open()
  if not T.window then T:ToggleWindow() else T.window:Show() end
  T.window.awayWatch.scripts.OnShow(T.window.awayWatch)
  T.window.giftWatch.scripts.OnShow(T.window.giftWatch)
end
local function close()
  T.window:Hide()
  T.window.awayWatch.scripts.OnHide(T.window.awayWatch)
  T.window.giftWatch.scripts.OnHide(T.window.giftWatch)
end

-- a player who has seen the welcome tour, away for 8 hours, so the Welcome back card is due at this login
_login("Nobody")
TapCatForeverDB.welcomed = true
if T.welcome then T.welcome:Hide() end
TapCatForeverDB.awaySeen = time() - 8 * 3600
_login("Pawsley")
local a = T.db.away
local row = a and a.rows and a.rows.discordgift
ck(row and row.lines[1] == "2 gifts from the TapCat Discord came in.", "the Welcome back line: " .. tostring(row and row.lines[1]))
-- the card waits for the window, and for the Welcome back card
ck(not T.giftCard, "no card before the window opens")
open()
tick()
ck(T.welcomeBack and T.welcomeBack:IsShown(), "the Welcome back card first")
local lines = {}
for _, l in ipairs(T.welcomeBack.shownLines or {}) do lines[#lines + 1] = l.text end
ck(table.concat(lines, " | "):find("2 gifts from the TapCat Discord came in.", 1, true), "the Welcome back card has the gift line: " .. table.concat(lines, " | "))
ck(not (T.giftCard and T.giftCard:IsShown()), "the gift card waits behind the Welcome back card")
T.welcomeBack:Hide()
tick()
local f = T.giftCard
ck(f and f:IsShown(), "the gift card shows once the Welcome back card is closed")
if f then
  ck(f.title.text == "Gifts from the TapCat Discord", "title: " .. tostring(f.title.text))
  ck(f.sub.text == "Thank you for being part of the TapCat Discord.", "sub: " .. tostring(f.sub.text))
  ck(plainText(f.rows[1].text.text) == "25,000 TapCoins." and f.rows[1].note.text == "Weekly paw giveaway", "row 1: " .. plainText(f.rows[1].text.text) .. " / " .. tostring(f.rows[1].note.text))
  ck(plainText(f.rows[2].text.text) == "New title: the Lucky Paw." and f.rows[2].note.text == "New year raffle", "row 2: " .. plainText(f.rows[2].text.text))
  ck(not f.rows[3]:IsShown() and not f.cat.frame:IsShown(), "two rows, no cat without a set")
  ck(f.act:IsShown() and f.act.text == "Show this title" and f.ok.text == "OK", "buttons: " .. tostring(f.act.text))
  ck(f.veil:IsShown() and f.cardScale == T.AwayCardScale(T.window, f.cardH, 380), "over the window with the veil, scaled like the Welcome back card")
  for _, s in ipairs({ f.title.text, f.sub.text, f.rows[1].text.text, f.rows[1].note.text, f.rows[2].text.text, f.rows[2].note.text, f.act.text }) do clean(s, "card") end
  f.act.scripts.OnClick(f.act)
  ck(T:GetTitle() == "the Lucky Paw" and not f:IsShown(), "Show this title chooses it and closes the card")
  ck(T.charData.giftCard == nil, "the card is done with")
end
close(); tick(); open(); tick()
ck(not (T.giftCard and T.giftCard:IsShown()), "not again at the next opening")
T:SetTitle(nil)

-- the set: the card shows the cat in it, and Wear the set puts it on
local realUnitName = UnitName
UnitName = function(u) if u == "player" then return "Sir Whiskers" end return realUnitName(u) end
if T.welcomeBack then T.welcomeBack:Hide() end
_login("Sir Whiskers")
tick()
f = T.giftCard
ck(f and f:IsShown(), "with the window open the card shows at once")
if f then
  ck(f.title.text == "A gift from the TapCat Discord" and f.sub.text == "Server birthday giveaway", "one gift: " .. tostring(f.title.text) .. " / " .. tostring(f.sub.text))
  ck(plainText(f.rows[1].text.text) == "The TapCat Discord Party set for all your cats." and f.rows[1].note.text == "Cosmetic only. Find it in Appearance on every cat.", "the set row: " .. plainText(f.rows[1].text.text))
  ck(f.cat.frame:IsShown() and f.act.text == "Wear the set", "the cat in the set, Wear the set")
  f.act.scripts.OnClick(f.act)
  local look = T:LookOf()
  local worn = 0
  for _, it in ipairs(T.COSMETIC_SET_BY_KEY.discord.items) do
    if look[it.slot] == it.id or T:GetLoadout()[it.slot] == it.id then worn = worn + 1 end
  end
  ck(worn == 6, "Wear the set puts on all six pieces: " .. worn)
end
UnitName = realUnitName

-- the test boosts
T.db.ui.testMode = true
local c0 = T.db.coins
ck(T:TestBoost("giftcoins") and T.db.coins == c0 + 25000, "boost: 25,000 TapCoins")
ck(T:TestBoost("gifttitle") and T:TestBoost("giftchamp"), "boost: the titles")
ck(T:TestBoost("giftclear") and not T.db.titles["the Lucky Paw"] and not T.db.owned.set_discord_hat, "boost: take the titles and set away")
_login("Sir Whiskers")
ck(not T.db.titles["the Lucky Paw"], "taken away and forgotten: they don't come back")
ck(T:TestBoost("giftset") and T.db.owned.set_discord_hat, "boost: the set")
ck(T:TestBoost("giftforget") and not next(T.db.giftsGiven or {}) and not T.giftTest, "boost: forget given gifts")
T.db.ui.testMode = nil
return table.concat(fails, "\n")
'''


def check(seed, load_addon):
    text = check_tool()
    accent = M.key_hash(M.char_key("\u00c9lodie", "Whisker Vale"))
    # the addon with the example's GiftsData in place of the real (empty) one
    lua = load_addon(login=False)
    lua.execute("math.randomseed(%d)" % seed)
    lua.execute(SETUP)
    lua.execute("_pyAccent = %d" % accent)
    lua.execute("return function(src) assert(loadstring(src, '@GiftsData(example)'))('TapCatForever', TapCatForever) end")(text)
    r = lua.execute(BODY)
    if r: raise AssertionError("gifts:\n" + r)
    # the card, on a fresh account
    lua = load_addon(login=False)
    lua.execute("math.randomseed(%d)" % seed)
    lua.execute(SETUP)
    lua.execute("return function(src) assert(loadstring(src, '@GiftsData(example)'))('TapCatForever', TapCatForever) end")(text)
    r = lua.execute(CARD)
    if r: raise AssertionError("gifts card:\n" + r)
    print("gifts section (tool: hash, names, every bad file refused, no names written, real file empty and up to date; "
          "giving once, relog, another realm, wrong realm, no realm, character record, reset, two-word and hidden names; "
          "the set on all cats, restore, Compendium, Item Sets; the titles' group; the card, Welcome back line, buttons; boosts): all checks passed")

-- TapCatForever: realm leaderboard (opt-in). It uses the same checkbox as the developer stats
-- (Settings > Help and info, db.ui.shareDev), and nothing is sent or shown without it.
--
-- How it works, all inside the game (addon messages, no internet):
--   * Opted-in players share a short summary of their own cat on the hidden addon channel that
--     DevView.lua joins for them (never shown in chat): a little after login, about every 2 minutes while
--     your taps go up (otherwise every 12 to 15
--     minutes after that, and sooner when something changes a lot (a level, an achievement, a zone,
--     many taps).
--   * Everyone also passes on a few of the entries they know (gossip): after their own summary, and
--     when someone new turns up on the channel. So the board spreads to everyone opted in on the
--     realm, even to players who are never online at the same time.
--   * Each client keeps the board in SavedVariables, account-wide, per realm: at most MAX_ENTRIES
--     players, newest summary wins. (1.9.3) Nobody drops off for not being seen: a player stays however long
--     ago they were heard from, and only a full board makes room, by dropping the player seen longest ago.
--   * Turning sharing off sends a "take me off" message for every character on the account that
--     shared (each sends its own, the next time it logs in, as clients only take R1 from the player
--     it is about). It is saved until it has gone out. Other clients keep a note, pass it on like
--     the board (X1), so players who were offline get it too, and older copies passed on later
--     don't bring the player back. Only the player's own summary, heard from them, clears the note.
--     (1.9.3) The notes never run out of time either (their own MAX_REMOVED cap aside).
--   * Limits per sender: a few messages a minute and a few new players an hour each, so one
--     character can't flood the board. Nothing is signed, so a summary can still be made up.
--   * The board is the Leaderboard tab of the main window (UI_Leaderboard.lua): Total taps, Per class
--     and Professions sections, or the opt-in panel for players who haven't joined. (1.9.3) Solitaire's boards are
--     also in the Casino's Solitaire view, its Collection's Leaderboard tab (TCF:LeaderboardSolBoard).
--   * (1.6.1) Party members' stats also come in the party message (Party.lua), which gets through where
--     these messages don't: a member who joined goes on the board from it (TCF.LeaderboardFromParty),
--     one who says they are not on it comes off (TCF.LeaderboardLeftFromParty).
--
-- Protocol (prefix "TapCatFvr", CHANNEL only, every field checked; older versions ignore it):
--   L1;<Name-Realm>;<class>;<level>;<taps>;<achievements>;<zones>;<version>;<time>   one player's summary
--   L2;<Name-Realm>;<time>;<levels>;<gold>;<skills>[;...]                            the extra fields (1.5.3)
--   R1;<time>                                                                        take me off
--   X1;<Name-Realm>;<time>                                                           that player took themselves off
-- <time> is the realm's clock (GetServerTime), so summaries from different players compare fairly.
-- L2 always follows its player's L1 (own summary and passed on alike) and has its own time: the newest
-- L2 of a player on the board wins, and it never adds a player. Clients that only know L1 skip it.
--   <levels>  the cat level of each class, in LB_CLASSES order, "." between them (0 = no cat)
--   <gold>    Trade Gold earned in total by all the player's cats: digits, or <digits>e<exponent>
--   <skills>  the best skill of any of the player's cats, in LB_SKILLS order, "." between them
--   (1.7.17) an optional sixth field, the Tycoon numbers: <m>.<rn>.<mw>.<gr>.<st> (Monument tier, best
--   Renown (the Renown board reads it), Masterworks crafted, best guild rank, profession sets finished; Monument.lua TCF:TycoonStats).
--   Older clients skip it; a sixth field this version can't read is skipped too.
--   (1.9.0) an optional seventh field, the mine: <deepest row>.<blocks dug> (the account's Fargodeep Claim,
--   MineTrade.lua TCF:MineLeaderStats; x.dig, as the 1.8.0 test build kept its own x.m). It always comes after a sixth field (all zeros when there are no
--   Tycoon numbers), so a client that reads only six fields never takes it for the Tycoon numbers.
--   (1.9.1) an optional eighth field, the Darkmoon Faire's Collector Level: <collector level> (the four deck
--   levels added up, FaireLevels.lua TCF:FaireCollectorLevel; x.fc). It always comes after a seventh field (zeros
--   when there are no mine numbers), so a client that reads only seven fields never takes it for the mine.
--   (1.9.2) an optional ninth field, Solitaire (Solitaire.lua TCF:SolLeaderStats; x.sol):
--   <level>.<wins>.<D>.<secs>.<moves>: the Solitaire level, Classic and Hard wins, and the first try of a Daily Deal
--   that was won: its day D (floor(GetServerTime() / 86400)), seconds and moves (0.0.0 without one). It always
--   comes after an eighth field (0 when there is no Collector Level), so a client that reads only eight fields
--   never takes it for anything else. Daily Deal times are kept apart from the rest of the player's row: the board
--   keeps the first time heard from the player for each D, today's and yesterday's only (b.sol, solRecord), so a
--   later L2 can't better a time. Every reader checks the same bounds as the sender (TCF.Sol.BoardOK). Solitaire
--   is the account's: only one character sends it (TCF:SolLeaderStats levelHere, dailyHere), and the Solitaire
--   boards leave out the account's other characters (ownAccount).
--   (1.9.3) an optional tenth field, Solitaire's bests (Solitaire.lua TCF:SolBests; x.solb):
--   <easy secs>.<easy moves>.<classic secs>.<classic moves>.<hard secs>.<hard moves>.<win streak>: each mode's fastest
--   fair win (0.0 without one) and the most Classic and Hard games won in a row. It only ever comes after a ninth
--   field (the same character sends both, never solHome), so a 1.9.2 client, which reads nine fields, skips it, and
--   a message from a 1.9.2 client simply has no bests. Every reader checks each time with the sender's bounds
--   (TCF.Sol.ModeBoardOK) and against field 9's wins (the streak can't pass them; a Classic or Hard record is a win);
--   a field 10 with any number out of bounds is dropped whole, and only it. A 1.9.2 client passes on such an L2
--   without field 10 under the same time, so the full copy is taken over a cut one (fuller). The Casino's Solitaire
--   view shows these boards to players who share (UI_Solitaire.lua, TCF:LeaderboardSolBoard).
--   (1.10.0) chess: the L3 and L4 messages after the L2. Everything about them is the chess block at the end of this
--   file (see there and notes/chess/game.md); the rest of the file only calls it (LBC).
-- A later version may add more numbers to a list or more fields at the end; they are skipped.
local ADDON, TCF = ...
local floor, min, max, random = math.floor, math.min, math.max, math.random

local PREFIX = "TapCatFvr"           -- shared with Party.lua and DevView.lua
local CHANNEL = "TapCatFvrShare"     -- DevView.lua's hidden channel
-- (1.9.3) Nobody drops off with time: a full board drops the player seen longest ago. 3,000 players: a row with
-- every field is about 1 KB in the saved file (about 3 MB for a full realm, most rows are smaller), and a full
-- board draws in 15 to 30 ms (the tab redraws every 5 seconds; scrolling reuses the ranked list), sorts at login in
-- about 50 ms and takes a new player in under a millisecond (tools/tests/test_lb_keep.py measures them). 5,000 would
-- be 5 MB a realm and a 60 ms redraw; 500 leaves little room once nobody drops off with time.
local MAX_ENTRIES = 3000             -- players kept per realm
local MAX_REMOVED = 3000             -- "take me off" notes kept per realm (their own cap: a note never makes a player go)
local RELAY_RECENT = 30 * 86400      -- a player or note last heard of longer ago is passed on to newcomers only, not hourly
local SKEW = 600                     -- a summary may be this far ahead of our clock (clocks differ a little)
local FIRST_DELAY = 45               -- seconds after login or opting in before our first summary (the channel joins at 20)
local OWN_GAP, OWN_JITTER = 12 * 60, 3 * 60   -- then every 12 to 15 minutes
local OWN_MIN_GAP = 5 * 60           -- a big change sends sooner, but not more often than this
local TAP_GAP = 2 * 60               -- while your taps go up, your summary goes out about every 2 minutes
local RELAY_GAP = 12 * 60            -- other players' entries are passed on at most this often
local CHECK_GAP = 60                 -- how often we look for a big change
local RELAY_BATCH = 3                -- entries passed on at a time
local RELAY_FRESH = 15 * 60          -- an entry heard on the channel this recently is not passed on again
local RELAY_AGAIN = 60 * 60          -- and we pass on the same entry at most once an hour (newcomers aside)
local HELLO_GAP = 2 * 60             -- at most one newcomer batch this often
local SEND_GAP = 3                   -- seconds between our messages
local SEND_BUDGET, SEND_WINDOW = 40, 600     -- at most 40 messages in 10 minutes (an L1, its L2 and its L3 are three)
local READ_BUDGET, READ_WINDOW = 600, 60     -- at most 600 messages read a minute; the rest are ignored
local SENDER_MSGS, SENDER_WINDOW = 60, 600   -- at most 60 messages read from one sender in 10 minutes (L1, L2, L3)
local SENDER_ADDS, SENDER_ADD_WINDOW = 40, 3600   -- and at most 40 players added or taken off by them an hour
local REMOVE_GAP = 10                -- seconds between two of our "take me off" (unless we shared in between)
local MAX_QUEUE, QUEUE_TTL = 12, 120

TCF.LB_MAX_ENTRIES, TCF.LB_MAX_REMOVED, TCF.LB_SEND_BUDGET, TCF.LB_READ_BUDGET = MAX_ENTRIES, MAX_REMOVED, SEND_BUDGET, READ_BUDGET
TCF.LB_SENDER_MSGS, TCF.LB_SENDER_ADDS = SENDER_MSGS, SENDER_ADDS

-- the order of the numbers in an L2 message: never reorder, only add at the end
local LB_CLASSES = { "WARRIOR", "PALADIN", "HUNTER", "ROGUE", "PRIEST", "SHAMAN", "MAGE", "WARLOCK", "DRUID" }
local LB_SKILLS = { "blacksmithing", "leatherworking", "tailoring", "herbalism", "firstaid", "fishing", "cooking" }
local CLASS_INDEX, SKILL_INDEX = {}, {}
for i, k in ipairs(LB_CLASSES) do CLASS_INDEX[k] = i end
for i, k in ipairs(LB_SKILLS) do SKILL_INDEX[k] = i end
TCF.LB_CLASSES, TCF.LB_SKILLS = LB_CLASSES, LB_SKILLS

local function isSecret(v) return TCF.IsSecret and TCF.IsSecret(v) end
local function plain(v) return type(v) == "string" and not isSecret(v) end
local function now() return GetTime and GetTime() or 0 end

-- the realm's clock in seconds (GetServerTime), or the computer's clock without it
local function serverNow()
  local t
  if GetServerTime then local ok, v = pcall(GetServerTime); if ok then t = v end end
  if (isSecret(t) or type(t) ~= "number") and time then local ok, v = pcall(time); t = ok and v or nil end
  if isSecret(t) or type(t) ~= "number" then return 0 end
  return floor(t)
end

local function optedIn() return TCF.db and TCF.db.ui and TCF.db.ui.shareDev and true or false end
local LBC = {}   -- (1.10.0) chess: the L3 and L4 messages and the chess boards, filled in by the chess block at the end

---------------------------------------------------------------- names
-- "Name-Realm" as it travels: a name of letters (1.6.1.1: WoW: Forever allows a single space inside
-- a name, "Ziggu Trip"), a realm without spaces or hyphens
local function validName(s)
  if not plain(s) or #s > 80 then return false end
  local n, r = s:match("^([^%-]+)%-([^%-]+)$")
  if not n or #n < 2 or #n > 48 or #r > 48 then return false end
  if n:find("^%s") or n:find("%s$") or n:find("%s%s") then return false end
  return n:find("^[%a\128-\255 ]+$") ~= nil and r:find("^[^%s%c;|:,]+$") ~= nil
end
TCF.LeaderboardValidName = validName

local function keyOf(full) return TCF.DevFullKey and TCF.DevFullKey(full) or nil end

-- (1.6.0) before 1.6.0 an addon that couldn't read its own name shared its row as "You-<realm>" (or
-- "Unknown-<realm>"): everyone's stand-in shared one key, so such rows are dropped and never taken in
local STAND_IN = { you = true, unknown = true }
local function standIn(full)
  local n = type(full) == "string" and full:match("^([^%-]+)")
  return n ~= nil and STAND_IN[n:lower()] == true
end
TCF.LeaderboardStandIn = standIn

local function myRealm()
  local r = TCF.DevMyRealm and TCF.DevMyRealm()
  if not plain(r) then return nil end
  r = r:gsub("[%s%-]", "")
  if r == "" or #r > 48 then return nil end
  return r
end

-- your "Name-Realm" as it travels, or nil while it isn't known. (1.6.0) The game may not let addons
-- read your own name (UnitName("player") can be a protected value), and may write your realm
-- differently from what GetRealmName says: the name the game puts on your own messages (learned
-- in Party.lua) is the one other players' addons see, so it wins when it has a realm.
local function myFull()
  local ss = TCF.SelfSender
  if plain(ss) and ss:find("-", 1, true) then
    local n0, r0 = ss:match("^([^%-]+)%-(.+)$")
    local full = n0 and (n0:gsub("^%s+", ""):gsub("%s+$", "") .. "-" .. r0:gsub("%s", ""))
    if full and validName(full) then return full end
  end
  -- (1.6.1.2) only the name the game puts on our own messages is what other players see: WoW:
  -- Forever gives UnitName("player") the first word of a two-word name only. Until that name is
  -- learned (a party message or a probe coming back), nothing is shared under a guess.
  if not plain(ss) then return nil end
  local n = TCF.SelfName and TCF.SelfName()
  local r = myRealm()
  if not plain(n) or not r then return nil end
  local full = n .. "-" .. r
  return validName(full) and full or nil
end
local function myKey() local f = myFull(); return f and keyOf(f) end
-- (1.6.5) rows left by the 1.6.1.1 two-word-name bug: a player under some other realm ("Its
-- Caffeinated-Trip", "Ziggu Trip-Caffeinated": the second word of the sharer's name taken for a realm)
-- while the same player has a row on your realm, or is you. Such a row is dropped and not taken in again.
-- and the two such rows players reported by name, wherever they turn up
local KNOWN_SHADOWS = { ["itscaffeinated-trip"] = true, ["ziggutrip-caffeinated"] = true,
  ["ziggu-trip"] = true, ["its-caffeinated"] = true }
-- your realm as it is in a key ("forever"), or false while it isn't known
local function realmKey()
  local mr = myRealm()
  return mr and (mr:gsub("[%s%-']", "")):lower() or false
end
-- (1.9.3) mrk: realmKey(), worked out once by a caller that checks every row of a full board
local function shadowed(b, k, mrk)
  if type(k) ~= "string" then return false end
  if KNOWN_SHADOWS[k] then return true end
  local n, r = k:match("^([^%-]+)%-(.+)$")
  if mrk == nil then mrk = realmKey() end
  if not n or not mrk then return false end
  if r == mrk then return false end
  local function real(key) return (b and b.e and b.e[key] ~= nil) or key == myKey() end
  -- the same player under the second word of someone's name ("Its Caffeinated-Trip")
  if real(n .. "-" .. mrk) then return true end
  -- or the first word as the name and the second as the realm ("Ziggu-Trip" for "Ziggu Trip")
  return real(n .. r .. "-" .. mrk)
end
TCF.LeaderboardShadowed = shadowed
-- a sender key that is ours: the learned name, or, while that isn't known, the name the game gives us
-- (good enough for telling our own echoes apart, not for sharing under)
local function mineForReads()
  local mine = myKey()
  if mine then return mine end
  local n = UnitName and UnitName("player")
  if not plain(n) or n == "" then return nil end
  local r = myRealm()
  return r ~= nil and keyOf(n .. "-" .. r) or nil
end
local function looksMine(sk) return sk ~= nil and sk == mineForReads() end
-- (1.6.1.2) WoW: Forever tells an addon only the first word of its own two-word name and hands it the
-- second as the realm, so an addon before 1.6.1.2 on "Its Caffeinated" calls itself "Its-Caffeinated"
-- (key "its-caffeinated"). From a sender whose name has two words, that key is their own.
local function splitAlias(sender)
  if not plain(sender) then return nil end
  local n = sender:match("^([^%-]+)") or sender
  local a, c = n:match("^%s*(%S+)%s+(%S+)%s*$")
  if not a then return nil end
  return (a .. "-" .. c):lower()
end

---------------------------------------------------------------- the saved board
-- TapCatForeverDB.board[realm] = { e = { [key] = entry }, rm = { [key] = time }, rmn = { [key] = "Name-Realm" } }
-- entry = { n = "Name-Realm", c = class, l = level, t = taps, a = achievements, z = zones, v = version, ts = time,
--           d = true when heard from that player (a full board drops second-hand entries first) }
-- rm holds the "take me off" notes, rmn their names (a note without a name, from before 1.5.3 was
-- finished, is kept but not passed on).
local function validEntry(e)
  return type(e) == "table" and validName(e.n) and type(e.c) == "string" and TCF.CLASS_BY_KEY[e.c] ~= nil
    and type(e.l) == "number" and e.l >= 1 and e.l <= 200 and type(e.t) == "number" and e.t >= 0 and e.t < 1e15
    and type(e.a) == "number" and e.a >= 0 and e.a <= 2000 and type(e.z) == "number" and e.z >= 0 and e.z <= 200
    and type(e.v) == "string" and #e.v <= 16 and type(e.ts) == "number" and e.ts > 0
end

-- the extra fields of an L2: x = { lv = { level per LB_CLASSES }, g = Trade Gold, sk = { skill per LB_SKILLS } }
local MAX_GOLD = 1e100
local function validList(l, n, hi)
  if type(l) ~= "table" or #l ~= n then return false end
  for i = 1, n do
    local v = l[i]
    if type(v) ~= "number" or v < 0 or v > hi or v ~= floor(v) then return false end
  end
  return true
end
-- (1.7.17) x.y = { Monument tier, best Renown, Masterworks, best guild rank, sets finished } (optional)
local TYCOON_N, TYCOON_MAX = 5, 999999999
-- (1.9.0) x.dig = { deepest row in the mine, blocks dug } (optional)
local MINE_N = 2
-- (1.9.1) x.fc = { Collector Level } (optional): at most the four decks at Level 100 (FaireData.lua)
local FC_N = 1
local FC_MAX = (TCF.FAIRE and TCF.FAIRE.DECKS and TCF.FAIRE.LEVEL_MAX) and #TCF.FAIRE.DECKS * TCF.FAIRE.LEVEL_MAX or 400
-- (1.9.2) x.sol = { Solitaire level, wins, D, seconds, moves } (optional)
local SOL_N = 5
local function validSol(l)
  if not validList(l, SOL_N, TYCOON_MAX) then return false end
  return l[1] >= 1 and l[1] <= 50
end
-- (1.9.3) x.solb = { easy secs, moves, classic secs, moves, hard secs, moves, win streak } (optional). wins: field 9's
-- Classic and Hard wins (x.sol[2]), which the streak can't pass, and which a Classic or a Hard record needs (each is
-- a win of its own; Easy's wins aren't in field 9). Without wins the list alone is checked.
local SOLB_N, SOLB_DRAW, SOLB_RUN = 7, { 1, 1, 3 }, 100000
local function validSolB(l, wins)
  if not validList(l, SOLB_N, TYCOON_MAX) or l[7] > SOLB_RUN or not TCF.Sol then return false end
  for i = 1, 3 do
    local secs, moves = l[i * 2 - 1], l[i * 2]
    if not ((secs == 0 and moves == 0) or TCF.Sol.ModeBoardOK(SOLB_DRAW[i], secs, moves)) then return false end
  end
  if wins ~= nil then
    if type(wins) ~= "number" then return false end
    local need = (l[3] > 0 and 1 or 0) + (l[5] > 0 and 1 or 0)
    if l[7] > wins or need > wins then return false end
  end
  return true
end
TCF.LeaderboardValidSolB = validSolB
-- drops x.solb when it doesn't hold (only it: the rest of x stays), and when there is no field 9 to go with it
local function cleanSolB(x)
  if type(x) == "table" and x.solb ~= nil and not (type(x.sol) == "table" and validSolB(x.solb, x.sol[2])) then x.solb = nil end
end
local function validExtra(x)
  return type(x) == "table" and validList(x.lv, #LB_CLASSES, 200) and validList(x.sk, #LB_SKILLS, 999)
    and type(x.g) == "number" and x.g >= 0 and x.g < MAX_GOLD and x.g == x.g
    and (x.y == nil or validList(x.y, TYCOON_N, TYCOON_MAX))
    and (x.dig == nil or validList(x.dig, MINE_N, TYCOON_MAX))
    and (x.fc == nil or validList(x.fc, FC_N, FC_MAX))
    and (x.sol == nil or validSol(x.sol))
end
TCF.LeaderboardValidExtra = validExtra

local pruned = {}   -- realm -> true once tidied this session

-- (1.9.2) the account's other characters (they shared from this account, db.ui.lbShared): the Solitaire boards leave
-- them out, as Solitaire is the account's and your own row already shows it. (1.9.3) A full board never drops them.
local function ownAccount(k)
  local ui = TCF.db and TCF.db.ui
  return ui and type(ui.lbShared) == "table" and ui.lbShared[k] and true or false
end
TCF.LeaderboardOwnAccount = ownAccount

-- which of two entries a full board keeps: the account's own characters first, then the one seen most recently,
-- then one heard from the player over one passed on, then by key (so every client drops the same one)
local function keepFirst(ka, a, kb, b)
  local oa, ob = ownAccount(ka), ownAccount(kb)
  if oa ~= ob then return oa end
  if a.ts ~= b.ts then return a.ts > b.ts end
  if (a.d and true or false) ~= (b.d and true or false) then return a.d and true or false end
  return ka < kb
end

-- drop anything odd or too far ahead, and keep MAX_ENTRIES (1.9.3: however old; a full board keeps keepFirst's)
local function prune(b, t)
  local n, list, mrk = 0, {}, realmKey()
  for k, e in pairs(b.e) do
    if type(k) ~= "string" or not validEntry(e) or keyOf(e.n) ~= k or standIn(e.n) or e.ts > t + SKEW
       or shadowed(b, k, mrk) then
      b.e[k] = nil
    else
      cleanSolB(e.x)   -- (1.9.3) a bad field 10 goes on its own
      if e.x ~= nil and not (validExtra(e.x) and type(e.xts) == "number" and e.xts > 0 and e.xts <= t + SKEW) then e.x, e.xts = nil, nil end
      LBC.prune(e, t + SKEW)   -- (1.10.0) the row's chess numbers, checked again
      n = n + 1; list[n] = k
    end
  end
  if n > MAX_ENTRIES then
    table.sort(list, function(x, y) return keepFirst(x, b.e[x], y, b.e[y]) end)
    for i = MAX_ENTRIES + 1, n do b.e[list[i]] = nil end
  end
  -- the "take me off" notes: never too old (1.9.3), only odd or too far ahead ones go, and the newest MAX_REMOVED stay
  local rn, rlist = 0, {}
  for k, ts in pairs(b.rm) do
    if type(k) ~= "string" or type(ts) ~= "number" or ts > t + SKEW then b.rm[k] = nil
    else rn = rn + 1; rlist[rn] = k end
  end
  if rn > MAX_REMOVED then
    table.sort(rlist, function(x, y) if b.rm[x] ~= b.rm[y] then return b.rm[x] > b.rm[y] end; return x < y end)
    for i = MAX_REMOVED + 1, rn do b.rm[rlist[i]] = nil end
  end
  if type(b.rmn) ~= "table" then b.rmn = {} end
  -- (1.9.2) the Daily Deal times: today's and yesterday's days only, every record checked again
  if type(b.sol) ~= "table" then b.sol = {} end
  local today = floor(t / 86400)
  for D, byD in pairs(b.sol) do
    if type(D) ~= "number" or type(byD) ~= "table" or (t > 0 and (D < today - 1 or D > today + 1)) then b.sol[D] = nil
    else
      for k, r in pairs(byD) do
        if type(k) ~= "string" or type(r) ~= "table" or not validName(r.n) or type(r.s) ~= "number" or type(r.m) ~= "number"
           or not (TCF.Sol and TCF.Sol.BoardOK(D, r.s, r.m, t > 0 and floor((t + SKEW) / 86400) or D)) then byD[k] = nil end
      end
    end
  end
  for k, nm in pairs(b.rmn) do
    if type(k) ~= "string" or not b.rm[k] or not validName(nm) or keyOf(nm) ~= k then b.rmn[k] = nil end
  end
end

local function board(create)
  local sv = TapCatForeverDB
  if type(sv) ~= "table" then return nil end
  local realm = myRealm()
  if not realm then return nil end
  local rk = realm:lower()
  local all = sv.board
  if type(all) ~= "table" then
    if not create then return nil end
    all = {}; sv.board = all
  end
  local b = all[rk]
  if type(b) ~= "table" then
    if not create then return nil end
    b = {}; all[rk] = b
  end
  if type(b.e) ~= "table" then b.e = {} end
  if type(b.rm) ~= "table" then b.rm = {} end
  if type(b.rmn) ~= "table" then b.rmn = {} end
  if type(b.sol) ~= "table" then b.sol = {} end
  if not pruned[rk] then pruned[rk] = true; prune(b, serverNow()) end
  return b
end
TCF.LeaderboardBoard = board

---------------------------------------------------------------- messages
local function numStr(n) return string.format("%.0f", n) end

local function entryText(e)
  local text = string.format("L1;%s;%s;%s;%s;%s;%s;%s;%s", e.n, e.c, numStr(e.l), numStr(min(e.t, 1e14)),
    numStr(e.a), numStr(e.z), e.v, numStr(e.ts))
  return #text <= 250 and text or nil
end
TCF.LeaderboardEntryText = entryText

local function parseEntry(text)
  if not plain(text) or #text > 255 then return nil end
  local n, c, l, t, a, z, v, ts = text:match("^L1;([^;|]+);(%u+);(%d+);(%d+);(%d+);(%d+);([%w%.%-]+);(%d+)$")
  if not n or #l > 3 or #t > 15 or #a > 4 or #z > 3 or #v > 16 or #ts > 11 then return nil end
  local e = { n = n, c = c, l = tonumber(l), t = tonumber(t), a = tonumber(a), z = tonumber(z), v = v, ts = tonumber(ts) }
  return validEntry(e) and e or nil
end
TCF.LeaderboardParse = parseEntry

-- Trade Gold as it travels: whole numbers up to 7 digits, then 7 digits and a power of ten
local function bigText(n)
  n = max(0, floor(n))
  if n < 1e7 then return numStr(n) end
  local e = floor(math.log10(n)) - 6
  local m = floor(n / 10 ^ e)
  if m >= 1e7 then m, e = floor(m / 10), e + 1 end
  return numStr(m) .. "e" .. numStr(e)
end
local function parseBig(s)
  local m, e = s:match("^(%d+)e(%d+)$")
  if m then
    if #m > 7 or #e > 2 then return nil end
    local v = tonumber(m) * 10 ^ tonumber(e)
    return v < MAX_GOLD and v or nil
  end
  if not s:find("^%d+$") or #s > 7 then return nil end
  return tonumber(s)
end
TCF.LeaderboardBigText, TCF.LeaderboardParseBig = bigText, parseBig

-- the L2 for entry e (nil without extra fields)
local function extraText(e)
  local x = e.x
  if not validExtra(x) or type(e.xts) ~= "number" then return nil end
  local lv, sk = {}, {}
  for i = 1, #LB_CLASSES do lv[i] = numStr(x.lv[i]) end
  for i = 1, #LB_SKILLS do sk[i] = numStr(x.sk[i]) end
  local text = "L2;" .. e.n .. ";" .. numStr(e.xts) .. ";" .. table.concat(lv, ".") .. ";" .. bigText(x.g) .. ";" .. table.concat(sk, ".")
  local sol = x.sol and not x.solHome
  if x.y or x.dig or x.fc or sol then
    local y = {}
    for i = 1, TYCOON_N do y[i] = x.y and numStr(x.y[i]) or "0" end
    local more = text .. ";" .. table.concat(y, ".")
    -- (1.9.0) the mine's two numbers after the Tycoon ones
    if x.dig or x.fc or sol then
      local mm = more .. ";" .. (x.dig and (numStr(x.dig[1]) .. "." .. numStr(x.dig[2])) or "0.0")
      -- (1.9.1) the Collector Level after the mine's
      if x.fc or sol then
        local fc = mm .. ";" .. (x.fc and numStr(x.fc[1]) or "0")
        -- (1.9.2) Solitaire after the Collector Level (not when another character on the account sends it: solHome)
        if sol then
          local so = {}
          for i = 1, SOL_N do so[i] = numStr(x.sol[i]) end
          local sol = fc .. ";" .. table.concat(so, ".")
          -- (1.9.3) Solitaire's bests after it (dropped when the message would be too long)
          if x.solb and validSolB(x.solb, x.sol[2]) then
            local sb = {}
            for i = 1, SOLB_N do sb[i] = numStr(x.solb[i]) end
            local best = sol .. ";" .. table.concat(sb, ".")
            if #best <= 250 then return best end
          end
          if #sol <= 250 then return sol end
        end
        if x.fc and #fc <= 250 then return fc end
      end
      if x.dig and #mm <= 250 then return mm end
    end
    if x.y and #more <= 250 then return more end
  end
  return #text <= 250 and text or nil
end
TCF.LeaderboardExtraText = extraText

-- "1.2.3" -> { 1, 2, 3 }: at least n numbers of up to 3 digits; more (from a later version) are skipped
local function numList(s, n, hi)
  if #s > 120 then return nil end
  local out = {}
  for part in (s .. "."):gmatch("([^%.]*)%.") do
    if not part:find("^%d+$") or #part > 3 then return nil end
    if #out < n then
      local v = tonumber(part)
      if v > hi then return nil end
      out[#out + 1] = v
    end
  end
  return #out == n and out or nil
end

-- an L2: the player's name, the time, and x; nil when anything is off
local function parseExtra(text)
  if not plain(text) or #text > 255 then return nil end
  local n, ts, lv, g, sk = text:match("^L2;([^;|]+);(%d+);([%d%.]+);([%de]+);([%d%.]+)")
  if not n or #ts > 11 or not validName(n) then return nil end
  -- whatever follows must be a new field (";..."), not more of the last one
  local rest = text:sub(#("L2;" .. n .. ";" .. ts .. ";" .. lv .. ";" .. g .. ";" .. sk) + 1)
  if rest ~= "" and rest:sub(1, 1) ~= ";" then return nil end
  local x = { lv = numList(lv, #LB_CLASSES, 200), g = parseBig(g), sk = numList(sk, #LB_SKILLS, 999) }
  -- (1.7.17) the Tycoon numbers, when the sixth field is ours; anything else there is skipped
  local yt = rest:match("^;([%d%.]+)")
  if yt and #yt <= 120 then
    local y = {}
    for part in (yt .. "."):gmatch("([^%.]*)%.") do
      if #y >= TYCOON_N then break end
      if not part:find("^%d+$") or #part > 9 then y = nil; break end
      y[#y + 1] = tonumber(part)
    end
    if y and #y == TYCOON_N then x.y = y end
    -- (1.9.0) the mine's numbers, when the seventh field is ours (they come after a sixth field we could read)
    if x.y then
      local mt = rest:match("^;[%d%.]+;([%d%.]+)")
      if mt and #mt <= 120 then
        local m = {}
        for part in (mt .. "."):gmatch("([^%.]*)%.") do
          if #m >= MINE_N then break end
          if not part:find("^%d+$") or #part > 9 then m = nil; break end
          m[#m + 1] = tonumber(part)
        end
        if m and #m == MINE_N then x.dig = m end
      end
      -- (1.9.1) the Collector Level, when the eighth field is ours (after a seventh we could read)
      if x.dig then
        local ft, after = rest:match("^;[%d%.]+;[%d%.]+;([%d%.]+)(.*)$")
        if after and after ~= "" and after:sub(1, 1) ~= ";" then ft = nil end   -- (not a number of ours: skipped)
        if ft and #ft <= 120 then
          local v = ft:match("^(%d+)")
          if v and #v <= 9 and tonumber(v) <= FC_MAX then x.fc = { tonumber(v) } end   -- (no one can be past 400)
        end
        -- (1.9.2) Solitaire, when the ninth field is ours (after an eighth we could read)
        if x.fc then
          local stt, after2 = rest:match("^;[%d%.]+;[%d%.]+;[%d%.]+;([%d%.]+)(.*)$")
          if after2 and after2 ~= "" and after2:sub(1, 1) ~= ";" then stt = nil end
          if stt and #stt <= 120 then
            local so = {}
            for part in (stt .. "."):gmatch("([^%.]*)%.") do
              if #so >= SOL_N then break end
              if not part:find("^%d+$") or #part > 9 then so = nil; break end
              so[#so + 1] = tonumber(part)
            end
            if so and #so == SOL_N and validSol(so) then
              x.sol = so
              if x.fc[1] == 0 then x.fc = nil end   -- (a 0 there only holds the place)
              -- (1.9.3) Solitaire's bests, when the tenth field is ours (after a ninth we could read)
              local bt, after3 = rest:match("^;[%d%.]+;[%d%.]+;[%d%.]+;[%d%.]+;([%d%.]+)(.*)$")
              if after3 and after3 ~= "" and after3:sub(1, 1) ~= ";" then bt = nil end
              if bt and #bt <= 120 then
                local sb = {}
                for part in (bt .. "."):gmatch("([^%.]*)%.") do
                  if #sb >= SOLB_N then break end
                  if not part:find("^%d+$") or #part > 9 then sb = nil; break end
                  sb[#sb + 1] = tonumber(part)
                end
                if sb and #sb == SOLB_N and validSolB(sb, so[2]) then x.solb = sb end
              end
            end
          end
        end
      end
    end
  end
  ts = tonumber(ts)
  if not ts or ts <= 0 or not validExtra(x) then return nil end
  return n, ts, x
end
TCF.LeaderboardParseExtra = parseExtra

local function parseRemove(text)
  if not plain(text) or #text > 20 then return nil end
  local ts = text:match("^R1;(%d+)$")
  if not ts or #ts > 11 then return nil end
  ts = tonumber(ts)
  return ts and ts > 0 and ts or nil
end

-- a "take me off" passed on: the player's name and the note's time
local function parseRemoval(text)
  if not plain(text) or #text > 100 then return nil end
  local n, ts = text:match("^X1;([^;|]+);(%d+)$")
  if not n or #ts > 11 or not validName(n) then return nil end
  ts = tonumber(ts)
  if not ts or ts <= 0 then return nil end
  return n, ts
end
TCF.LeaderboardParseRemoval = parseRemoval

local function removalText(n, ts)
  local text = "X1;" .. n .. ";" .. numStr(ts)
  return #text <= 250 and text or nil
end

-- (1.9.3) the same L2 (same time) again, now with field 10 where the copy we have has none: a 1.9.2 client passes
-- on what it read, so its copy of a newer player's L2 comes without the bests; the full one may follow
local function fuller(x, xts, curX, curXts)
  return xts == curXts and type(x) == "table" and x.solb ~= nil and not (type(curX) == "table" and curX.solb ~= nil)
end

-- Puts one summary on the board. The newest summary of a player wins; one older than what we have,
-- or older than that player's "take me off", never replaces it; your own entry only ever comes from
-- you. `direct`: heard from that player (kept ahead of a second-hand entry seen at the same time when the board is
-- full). (1.9.3) However old a summary is, it is taken: only a full board makes room, by dropping the player seen
-- longest ago (keepFirst), never one of the account's own characters, and a summary older than all of them is
-- not taken. Returns "added" or "updated", or nil and why not.
local function merge(b, e, t, mine, direct)
  local k = keyOf(e.n)
  if not k or standIn(e.n) then return nil, "name" end
  if mine and k == mine then return nil, "self" end
  if shadowed(b, k) then return nil, "shadow" end
  if e.ts > t + SKEW then return nil, "future" end
  local rm = b.rm[k]
  if rm and rm >= e.ts then return nil, "removed" end
  local cur = b.e[k]
  local copy = { n = e.n, c = e.c, l = e.l, t = e.t, a = e.a, z = e.z, v = e.v, ts = e.ts,
    d = (direct or (cur and cur.d)) and true or nil }
  -- the extra fields: the newest of what we had and what came with e (an L2 follows its L1)
  if cur and cur.x then copy.x, copy.xts = cur.x, cur.xts end
  if cur and cur.ch then LBC.carry(copy, cur) end   -- (1.10.0) the row's chess numbers
  if validExtra(e.x) and type(e.xts) == "number" and e.xts <= t + SKEW and (not copy.xts or e.xts > copy.xts or fuller(e.x, e.xts, copy.x, copy.xts)) then
    copy.x, copy.xts = e.x, e.xts
  end
  if cur then
    if cur.ts >= e.ts then return nil, "older" end
    b.e[k] = copy; b.rm[k] = nil; b.rmn[k] = nil
    return "updated"
  end
  local n, oldK, old = 0, nil, nil
  for kk, v in pairs(b.e) do
    n = n + 1
    -- (the cheap time check first: keepFirst only on a tie, ownAccount only for a new candidate)
    if (not old or v.ts < old.ts or (v.ts == old.ts and keepFirst(oldK, old, kk, v))) and not ownAccount(kk) then oldK, old = kk, v end
  end
  if n >= MAX_ENTRIES then
    -- full: the player seen longest ago makes room (never the account's own characters), unless this one is older
    if not old or not keepFirst(k, copy, oldK, old) then return nil, "full" end
    b.e[oldK] = nil
  end
  b.e[k] = copy; b.rm[k] = nil; b.rmn[k] = nil
  return "added"
end
TCF.LeaderboardMerge = merge

-- An L2 for key k: only for a player already on the board, newest wins (or the same one with Solitaire's bests that a
-- 1.9.2 client passed on without them, fuller), never older than the
-- player's "take me off", never about yourself. Returns "updated", or nil and why not.
local function mergeExtra(b, k, x, xts, t, mine)
  if mine and k == mine then return nil, "self" end
  if xts > t + SKEW then return nil, "future" end
  local rm = b.rm[k]
  if rm and rm >= xts then return nil, "removed" end
  local cur = b.e[k]
  if not cur then return nil, "unknown" end
  if cur.xts and cur.xts >= xts and not fuller(x, xts, cur.x, cur.xts) then return nil, "older" end
  cur.x, cur.xts = x, xts
  return "updated"
end
TCF.LeaderboardMergeExtra = mergeExtra

-- (1.9.2) A Daily Deal time for key k (name: the player's name on the board), from field 9 of an L2: kept for its
-- day D, today's or yesterday's (by our clock and SKEW). The first time heard from the player sticks: a later L2
-- (theirs or passed on) can't better it. One passed on by someone else is kept until the player's own comes, so a
-- made-up relay can't pin a time on a player for good. Every record passes the sender's bounds (TCF.Sol.BoardOK).
local function solRecord(b, k, name, sol, direct, t)
  if type(sol) ~= "table" or not TCF.Sol then return nil, "none" end
  local D, secs, moves = sol[3], sol[4], sol[5]
  if not D or D == 0 then return nil, "none" end
  local okNow = TCF.Sol.BoardOK(D, secs, moves, floor((t + SKEW) / 86400)) or TCF.Sol.BoardOK(D, secs, moves, floor((t - SKEW) / 86400))
  if not okNow then return nil, "bounds" end
  if type(b.sol) ~= "table" then b.sol = {} end
  local byD = b.sol[D]
  if not byD then
    byD = {}; b.sol[D] = byD
    for d in pairs(b.sol) do if d < D - 1 then b.sol[d] = nil end end
  end
  local cur = byD[k]
  if cur and (cur.d or not direct) then return nil, "first" end
  if not cur then
    local n = 0
    for _ in pairs(byD) do n = n + 1 end
    if n >= MAX_ENTRIES then return nil, "full" end
  end
  byD[k] = { n = name, s = secs, m = moves, ts = t, d = direct and true or nil }
  return "added"
end
TCF.LeaderboardSolRecord = solRecord

-- a "take me off" for key k at time ts: from the player (R1) or passed on (X1). `name` is kept so
-- the note can be passed on. Returns true when it changed the board. (1.9.3) However old: the note stays for good
-- (b.rm has its own cap, MAX_REMOVED, the oldest note going first, so notes and players never push each other out).
local function remove(b, k, ts, t, name)
  if ts > t + SKEW then return false end
  local cur = b.e[k]
  if cur and cur.ts > ts then return false end   -- they shared again after this
  name = name and validName(name) and keyOf(name) == k and name or nil
  if b.rm[k] == ts and name and not b.rmn[k] then b.rmn[k] = name end
  if (b.rm[k] or 0) >= ts then return false end
  b.e[k] = nil
  b.rm[k], b.rmn[k] = ts, name
  local n, oldK, oldTs = 0, nil, nil
  for kk, v in pairs(b.rm) do
    n = n + 1
    -- (the same note prune would drop: the oldest, and of two as old the later key)
    if not oldTs or v < oldTs or (v == oldTs and kk > oldK) then oldK, oldTs = kk, v end
  end
  if n > MAX_REMOVED then b.rm[oldK] = nil; b.rmn[oldK] = nil end
  return true
end
TCF.LeaderboardRemove = remove

---------------------------------------------------------------- your own summary
local function countAchievements()
  local n = 0
  local got = TCF.db and TCF.db.achievements or {}
  for _, a in ipairs(TCF.ACHIEVEMENTS or {}) do if got[a.id] then n = n + 1 end end
  return n
end
TCF.LeaderboardAchievements = countAchievements   -- (1.6.1) the party message carries the same number

function TCF:LeaderboardOwnEntry()
  local db = self.db
  if not db or not TCF.CLASS_BY_KEY[db.class] then return nil end
  local full = myFull()
  local guess = false
  if not full then
    -- 1.5.3.3: your own row always shows, even when the realm name can't be read. (1.6.0) Such a
    -- stand-in name is never shared: other players would get a made-up player.
    local n = TCF.SelfName and TCF.SelfName()
    if not plain(n) or n == "" then n = "You" end
    full, guess = n .. "-" .. (myRealm() or "Realm"), true
  end
  local cd = self:CD()
  local okS, s = pcall(function() return self.DevSummary and self:DevSummary() end)
  if not okS then s = nil end
  local v = s and s.version or "?"
  if not v:find("^[%w%.%-]+$") then v = "?" end
  local ts = serverNow()
  return { n = full, c = db.class, l = max(1, min(200, floor(cd and cd.level or 1))), t = max(0, floor(TCF:SharedTaps())),
    a = countAchievements(), z = min(200, TCF.DevZonesCleared and TCF.DevZonesCleared() or 0), v = v, ts = ts, guess = guess or nil,
    x = (function() local ok, x = pcall(self.LeaderboardOwnExtra, self); return ok and x or nil end)(), xts = ts }
end

-- every class cat's level, Trade Gold earned by all the cats, and the best skill of any cat
function TCF:LeaderboardOwnExtra()
  local db = self.db
  local lv, sk, g = {}, {}, 0
  for i, ck in ipairs(LB_CLASSES) do
    local cd = type(db.classData) == "table" and db.classData[ck]
    local l = type(cd) == "table" and tonumber(cd.level) or 0
    lv[i] = max(0, min(200, floor(l)))
  end
  for i = 1, #LB_SKILLS do sk[i] = 1 end   -- a skill is at least 1, as ProfSkill says
  if TCF.TradeClasses and self.ProfState then
    for _, ck in ipairs(TCF.TradeClasses(self)) do
      local s = self:ProfState(ck)
      if type(s) == "table" then
        g = g + max(0, tonumber(s.lifetime) or 0)
        for i, key in ipairs(LB_SKILLS) do
          local v = type(s.skill) == "table" and tonumber(s.skill[key]) or 1
          sk[i] = max(sk[i], max(0, min(999, floor(v))))
        end
      end
    end
  end
  local y
  if self.TycoonStats then
    local ok, m, rn, mw, gr, st = pcall(self.TycoonStats, self)
    if ok then y = { m, rn, mw, gr, st } end
    for i = 1, TYCOON_N do if y and (type(y[i]) ~= "number" or y[i] ~= y[i]) then y = nil end end
    if y then for i = 1, TYCOON_N do y[i] = max(0, min(TYCOON_MAX, floor(y[i]))) end end
  end
  -- (1.9.0) the mine: the deepest row and the blocks dug (MineTrade.lua)
  local m
  if self.MineLeaderStats then
    local ok, deep, blocks = pcall(self.MineLeaderStats, self)
    if ok and type(deep) == "number" and type(blocks) == "number" and deep == deep and blocks == blocks then
      m = { max(0, min(TYCOON_MAX, floor(deep))), max(0, min(TYCOON_MAX, floor(blocks))) }
    end
  end
  -- (1.9.1) the Darkmoon Faire's Collector Level (FaireLevels.lua), once a deck is turned in
  local fc
  if self.FaireCollectorLevel then
    local ok, cl = pcall(self.FaireCollectorLevel, self)
    if ok and type(cl) == "number" and cl == cl and cl >= 1 then fc = { max(0, min(TYCOON_MAX, floor(cl))) } end
  end
  -- (1.9.2) Solitaire (Solitaire.lua), once a game has been won. The numbers are the account's: only the character
  -- that last won a game sends them (and only the one that won it sends a Daily Deal time), so the account shows
  -- once on the realm board. On the others they stay on your own row (solHome: not sent).
  local sol, solHome, solb
  if self.SolBests then
    -- (1.9.3) the fastest fair wins and the best win streak (field 10, with field 9)
    local ok, b = pcall(self.SolBests, self)
    if ok and type(b) == "table" and validSolB(b) then solb = b end
  end
  if self.SolLeaderStats then
    local ok, lvl, wins, D, secs, moves, levelHere, dailyHere = pcall(self.SolLeaderStats, self)
    if ok and type(lvl) == "number" and (lvl > 1 or (tonumber(wins) or 0) > 0 or (tonumber(D) or 0) > 0 or solb) then
      sol = { max(1, min(50, floor(lvl))), max(0, min(TYCOON_MAX, floor(wins or 0))), max(0, floor(D or 0)), max(0, min(TYCOON_MAX, floor(secs or 0))), max(0, min(TYCOON_MAX, floor(moves or 0))) }
      if sol[3] == 0 or dailyHere == false then sol[3], sol[4], sol[5] = 0, 0, 0 end
      if levelHere == false then solHome = true end
      if solb and not validSolB(solb, sol[2]) then solb = nil end
    end
  end
  return { lv = lv, g = min(g, MAX_GOLD * 0.99), sk = sk, y = y, dig = m, fc = fc, sol = sol, solHome = solHome, solb = sol and solb or nil }
end

---------------------------------------------------------------- sending
local queue = {}            -- { text, own, at, tries, key (a relay: the player it is about), follow (an L2 after its L1) }
local sentAt = {}           -- GetTime of our recent messages (SEND_BUDGET)
local lastSend = -1e9
local ownAt, lastOwnAt, lastOwn = nil, -1e9, nil
local lastOwnSentAt = -1e9  -- GetTime our own summary last went out
local lastRelayAt = -1e9    -- GetTime we last passed on other players' entries (RELAY_GAP)
local checkAt = nil
local helloAt, helloSince, lastHello = nil, nil, -1e9
local heardAt, relayedAt, senders = {}, {}, {}   -- entry key -> GetTime; direct sender key -> first heard
local readAt = {}           -- GetTime of messages read (READ_BUDGET)
local senderMsgs, senderAdds, lastSweep = {}, {}, -1e9   -- sender key -> GetTimes (per-sender limits)
local lastRemoveAt = -1e9
local signupPending = false
local dirty = false

-- text (an L1) and, right after it, extra (its L2, or nil) and chess (its L3, or nil; chess4, its L4, goes out once
-- the L3 has, on the chess block's own budget)
local function enqueue(text, own, key, extra, chess, chess4)
  if not text then return false end
  local t = now()
  for i = #queue, 1, -1 do
    if not queue[i].own and t - queue[i].at > QUEUE_TTL then table.remove(queue, i) end
  end
  if own then
    for i = #queue, 1, -1 do if queue[i].own then table.remove(queue, i) end end   -- only the newest summary
    table.insert(queue, 1, { text = text, own = true, at = t, tries = 0 })
    local at = 2
    if extra then table.insert(queue, at, { text = extra, own = true, at = t, tries = 0, follow = true }); at = 3 end
    if chess then table.insert(queue, at, { text = chess, own = true, at = t, tries = 0, follow = true, l4 = chess4 }) end
    return true
  end
  if #queue + 1 + (extra and 1 or 0) + (chess and 1 or 0) > MAX_QUEUE then return false end
  queue[#queue + 1] = { text = text, at = t, tries = 0, key = key }
  if extra then queue[#queue + 1] = { text = extra, at = t, tries = 0, key = key, follow = true } end
  if chess then queue[#queue + 1] = { text = chess, at = t, tries = 0, key = key, follow = true, l4 = chess4 } end
  return true
end

-- drops the L2 (and L3) waiting right behind an L1 that won't go out
local function dropFollow(item)
  while true do
    local nxt = queue[1]
    if nxt and nxt.follow and not item.follow and nxt.key == item.key and nxt.own == item.own then table.remove(queue, 1) else return end
  end
end

-- the account's characters that shared (db.ui.lbShared) and those still to send "take me off" (db.ui.lbRemove)
local function accountTable(name)
  local ui = TCF.db and TCF.db.ui
  if not ui then return nil end
  if type(ui[name]) ~= "table" then ui[name] = {} end
  return ui[name]
end

-- this character's "take me off" still to send (its time), or nil. (1.9.3) However long ago: players no longer drop
-- off other boards with time, so it waits until this character logs in and sends it
local function pendingRemoval()
  local ui = TCF.db and TCF.db.ui
  if not ui or type(ui.lbRemove) ~= "table" then return nil end
  local mk = myKey()
  if not mk then return nil end
  local ts = ui.lbRemove[mk]
  if ts == nil then return nil end
  if type(ts) ~= "number" then ui.lbRemove[mk] = nil; return nil end
  return ts
end

-- DevView.lua keeps the hidden channel joined while this is true (opted out, removal not sent yet)
-- (1.6.1.2) while the own name isn't known yet, a saved "take me off" may be ours: the channel stays
-- (1.9.3) A saved "take me off" no longer runs out of time, so one for a character that is never played again would
-- keep every character of an opted-out account on the channel for good: only one that may be this character's counts,
-- its name starting with the first word of the name the game gives us (the whole name when it has one word).
local function removalMaybe()
  local ui = TCF.db and TCF.db.ui
  if not ui or type(ui.lbRemove) ~= "table" or next(ui.lbRemove) == nil or myKey() ~= nil then return false end
  local n = UnitName and UnitName("player")
  local first = plain(n) and n:match("^%s*(%S+)")
  if not first then return true end   -- (no name at all: any of them may be ours)
  first = first:lower()
  for k in pairs(ui.lbRemove) do
    local kn = type(k) == "string" and k:match("^([^%-]+)")
    if kn and kn:sub(1, #first) == first then return true end
  end
  return false
end
local nameWait = false   -- (1.9.3) the channel was kept for a "take me off" that may have been ours
function TCF.LeaderboardRemovePending()
  if optedIn() then return false end
  return pendingRemoval() ~= nil or removalMaybe()
end

local function underBudget(t)
  for i = #sentAt, 1, -1 do if t - sentAt[i] >= SEND_WINDOW then table.remove(sentAt, i) end end
  return #sentAt < SEND_BUDGET
end

-- Where our messages go (1.5.3.2): your party or raid and your guild, the same addon messages
-- party cats use, plus the hidden channel when the game lets us join and use it (WoW: Forever may
-- not allow addon messages on custom channels). Every route gets the same message.
local function groupRoute()
  if not IsInGroup then return nil end
  local ok, g = pcall(IsInGroup)
  if not ok or not g or isSecret(g) then return nil end
  local inst = LE_PARTY_CATEGORY_INSTANCE and IsInGroup(LE_PARTY_CATEGORY_INSTANCE)
  local home = LE_PARTY_CATEGORY_HOME and IsInGroup(LE_PARTY_CATEGORY_HOME)
  if inst and not isSecret(inst) and not home then return "INSTANCE_CHAT" end
  local okR, raid = pcall(function() return IsInRaid and IsInRaid() end)
  if okR and raid and not isSecret(raid) then return "RAID" end
  return "PARTY"
end
local function guildRoute()
  if not IsInGuild then return false end
  local ok, g = pcall(IsInGuild)
  return ok and g and not isSecret(g) and true or false
end
local function routes()
  local out = {}
  local id = TCF.DevChannelId and TCF.DevChannelId() or 0
  if id > 0 then out[#out + 1] = { "CHANNEL", tostring(id) } end
  local g = groupRoute()
  if g then out[#out + 1] = { g } end
  if guildRoute() then out[#out + 1] = { "GUILD" } end
  return out
end
TCF.LeaderboardRoutes = routes
-- true when there is somewhere to send (kept the old name: it used to mean "in the channel")
local function channel() return #routes() > 0 end
-- send on every route; true when at least one took it
local sendLog = {}   -- route -> "sent" / "refused" (for /tcf lbdebug)
local function sendAll(text)
  if not TCF.DevSendRaw then return false end
  local okAny = false
  for _, r in ipairs(routes()) do
    local ok = TCF.DevSendRaw(text, r[1], r[2])
    sendLog[r[1]] = ok and "sent" or "refused"
    if ok then okAny = true end
  end
  return okAny
end
TCF.LeaderboardSendLog = sendLog

-- one message every SEND_GAP seconds, within the budget, only while sharing and in the channel
local function pump(t)
  if #queue == 0 then return end
  if not optedIn() then wipe(queue); return end
  if t - lastSend < SEND_GAP or not underBudget(t) then return end
  if InCombatLockdown and InCombatLockdown() then return end   -- addon messages can be blocked in fights: after
  if not channel() or not TCF.DevSendRaw then return end   -- nowhere to send yet (no group, guild or channel)
  local item = table.remove(queue, 1)
  -- someone else passed this one on while ours waited: no need to send it again
  if item.key and not item.follow and heardAt[item.key] and heardAt[item.key] >= item.at then dropFollow(item); return pump(t) end
  lastSend = t
  if item.own then
    -- counted as shared even when the game reports a failure: it may still have gone out
    lastOwnSentAt = t
    local mk, shared = myKey(), accountTable("lbShared")
    if mk and shared then shared[mk] = true end
  end
  if sendAll(item.text) then
    sentAt[#sentAt + 1] = t
    if item.key and not item.follow then heardAt[item.key], relayedAt[item.key] = t, t end   -- the others online heard it from us
    if item.l4 then LBC.queue4(item.l4) end   -- (1.10.0) an L3's L4 right after it
  else
    item.tries = item.tries + 1   -- throttled or blocked: try once or twice more
    if item.tries < 3 then table.insert(queue, 1, item) else dropFollow(item) end
  end
end

-- What is worth passing on: entries and "take me off" notes not heard on the channel since `since`
-- (and, hourly, not passed on by us in the last hour). At most one note, the freshest, goes first;
-- then the freshest entries, plus one older one picked at random so older players keep spreading too.
-- (1.9.3) Nothing is too old to pass on, and the cost is the same RELAY_BATCH. The hourly batches pick as before,
-- among players and notes from the last RELAY_RECENT: the others online kept what they heard (a player no longer
-- drops off), and clients before 1.9.3 refuse anything older, so a long-gone player there would waste a place in
-- every batch. A newcomer's batch can pick any age: a newcomer is the one likely to be missing them, so long-gone
-- players spread through its random place, and a newcomer may still hold a player whose note is old.
local function pickRelays(t, since, hourly)
  local b = board(false)
  if not b then return {} end
  local mine, st = myKey(), serverNow()
  local queued = {}
  for _, item in ipairs(queue) do if item.key then queued[item.key] = true end end
  local function wanted(k)
    return k ~= mine and not queued[k] and not (heardAt[k] and heardAt[k] >= since)
      and not (hourly and relayedAt[k] and t - relayedAt[k] < RELAY_AGAIN)
  end
  local out = {}
  local rk, rts
  for k, ts in pairs(b.rm) do
    if b.rmn[k] and (not hourly or st == 0 or ts >= st - RELAY_RECENT) and wanted(k) and (not rts or ts > rts or (ts == rts and k < rk)) then rk, rts = k, ts end
  end
  if rk then out[1] = rk end
  local list = {}
  for k, e in pairs(b.e) do
    if wanted(k) and (not hourly or st == 0 or e.ts >= st - RELAY_RECENT) then list[#list + 1] = k end
  end
  table.sort(list, function(x, y)
    if b.e[x].ts ~= b.e[y].ts then return b.e[x].ts > b.e[y].ts end
    return x < y
  end)
  local room = RELAY_BATCH - #out
  for i = 1, min(room - 1, #list) do out[#out + 1] = list[i] end
  if room >= 1 and #list >= room then out[#out + 1] = list[random(room, #list)] end
  return out
end

-- queues what pickRelays chose; marked as heard once it actually goes out (pump)
local function relay(t, since, hourly)
  local b = board(false)
  if not b or not channel() then return 0 end
  local n = 0
  for _, k in ipairs(pickRelays(t, since, hourly)) do
    local text, extra, chess, chess4
    if b.e[k] then
      text, extra = entryText(b.e[k]), extraText(b.e[k])
      chess, chess4 = LBC.relayTexts(b.e[k])   -- (1.10.0)
    elseif b.rm[k] and b.rmn[k] then text = removalText(b.rmn[k], b.rm[k]) end
    if text and enqueue(text, nil, k, extra, chess, chess4) then n = n + 1 end
  end
  return n
end

-- this character's "take me off", if the channel is there and the limits allow; true once it went out
local function sendRemove(t)
  if not channel() or not TCF.DevSendRaw then return false end
  if InCombatLockdown and InCombatLockdown() then return false end
  -- a second one within REMOVE_GAP only when our own summary went out after the last one
  if t - lastRemoveAt < REMOVE_GAP and lastOwnSentAt < lastRemoveAt then return false end
  if not underBudget(t) then return false end
  lastRemoveAt, lastSend = t, t
  if not sendAll("R1;" .. numStr(serverNow())) then return false end   -- tried again later
  sentAt[#sentAt + 1] = t
  local mk, ui = myKey(), TCF.db and TCF.db.ui
  if mk and ui and type(ui.lbRemove) == "table" then
    ui.lbRemove[mk] = nil
    if next(ui.lbRemove) == nil then ui.lbRemove = nil end
  end
  return true
end

local function sum(l) local n = 0; for _, v in ipairs(l) do n = n + v end; return n end
-- (1.9.3) so: Solitaire's Daily Deal time and bests (fields 9 and 10, not the wins), so a new record goes out soon
local function snapshot(e)
  local x = e.x
  local so = ""
  if x and x.sol and not x.solHome then
    so = x.sol[3] .. "." .. x.sol[4] .. "." .. x.sol[5] .. (x.solb and ("/" .. table.concat(x.solb, ".")) or "")
  end
  return { c = e.c, l = e.l, a = e.a, z = e.z, t = e.t, lv = x and table.concat(x.lv, "."), sk = x and sum(x.sk) or 0,
    g = x and x.g or 0, so = so }
end

-- our own summary, then (unless noRelay) a few entries the others online haven't heard lately
-- (1.6.0) your name isn't known yet: a probe on our routes teaches it (it comes back with the name
-- the game uses for you, Party.lua), a few times at most
local probeAt, probes = -1e9, 0
local function probeSelf(t)
  if TCF.SelfSender or not TCF.SelfProbe or probes >= 5 or t - probeAt < 30 then return end
  probeAt, probes = t, probes + 1
  for _, r in ipairs(routes()) do TCF.SelfProbe(r[1], r[2]) end
end

local function sendOwn(t, noRelay)
  local e = TCF:LeaderboardOwnEntry()
  if not e then return false end
  if e.guess then
    -- not shared under a stand-in name: try again once the name is known
    probeSelf(t)
    ownAt = t + 10
    return false
  end
  local chess, chess4 = LBC.ownTexts(e, t)   -- (1.10.0)
  enqueue(entryText(e), true, nil, extraText(e), chess, chess4)
  lastOwnAt, lastOwn = t, snapshot(e)
  ownAt = t + OWN_GAP + random() * OWN_JITTER
  -- passing on others' entries stays on the slow schedule, however often our own taps go out
  if not noRelay and t - lastRelayAt >= RELAY_GAP then lastRelayAt = t; relay(t, t - RELAY_FRESH, true) end
  dirty = true
  return true
end

-- a level (of any class cat), an achievement, a zone, a quarter more taps, 10 more skill points,
-- twice the Trade Gold or (1.9.3) a new Solitaire record or Daily Deal time since our last summary
local function bigChange()
  if not lastOwn then return false end
  local e = TCF:LeaderboardOwnEntry()
  if not e then return false end
  local now_ = snapshot(e)
  return e.c ~= lastOwn.c or e.l ~= lastOwn.l or e.a ~= lastOwn.a or e.z ~= lastOwn.z
    or e.t >= lastOwn.t * 1.25 + 500 or now_.lv ~= lastOwn.lv or now_.sk >= lastOwn.sk + 10
    or now_.g >= lastOwn.g * 2 + 1e6 or (now_.so ~= "" and now_.so ~= lastOwn.so)
end

---------------------------------------------------------------- receiving
local function readBudget(t)
  for i = #readAt, 1, -1 do if t - readAt[i] >= READ_WINDOW then table.remove(readAt, i) end end
  if #readAt >= READ_BUDGET then return false end
  readAt[#readAt + 1] = t
  return true
end

-- keeps the times in `list` newer than `window`; returns how many are left
local function within(list, t, window)
  local j = 0
  for i = 1, #list do if t - list[i] < window then j = j + 1; list[j] = list[i] end end
  for i = #list, j + 1, -1 do list[i] = nil end
  return j
end

-- per-sender limits: SENDER_MSGS messages read in SENDER_WINDOW, SENDER_ADDS players added or
-- taken off in SENDER_ADD_WINDOW (only for players other than the sender)
local function senderOk(sk, t)
  if t - lastSweep >= 300 then
    lastSweep = t
    for k, l in pairs(senderMsgs) do if within(l, t, SENDER_WINDOW) == 0 then senderMsgs[k] = nil end end
    for k, l in pairs(senderAdds) do if within(l, t, SENDER_ADD_WINDOW) == 0 then senderAdds[k] = nil end end
  end
  local l = senderMsgs[sk]
  if not l then l = {}; senderMsgs[sk] = l end
  if within(l, t, SENDER_WINDOW) >= SENDER_MSGS then return false end
  l[#l + 1] = t
  return true
end
local function addOk(sk, t)
  local l = senderAdds[sk]
  return not l or within(l, t, SENDER_ADD_WINDOW) < SENDER_ADDS
end
local function noteAdd(sk, t)
  local l = senderAdds[sk]
  if not l then l = {}; senderAdds[sk] = l end
  l[#l + 1] = t
end

-- "Name-Realm" of a sender (the game leaves the realm off for some players on your own realm)
-- a row (and its take-me-off note) saved under a key that belongs to nobody: an older addon's idea
-- of a two-word player's own name
local function forgetKey(b, k)
  if not b or not k then return false end
  local had = b.e[k] ~= nil or (b.rm and b.rm[k] ~= nil)
  b.e[k] = nil
  if b.rm then b.rm[k] = nil end
  if b.rmn then b.rmn[k] = nil end
  if had then dirty = true end
  return had
end
local function senderFull(s)
  if validName(s) then return s end
  if plain(s) and not s:find("-", 1, true) then
    local r = myRealm()
    if r and validName(s .. "-" .. r) then return s .. "-" .. r end
  end
  return nil
end

-- the hidden channel, and (1.5.3.2) your party, raid, instance group and guild
local ROUTE_OK = { CHANNEL = true, PARTY = true, RAID = true, INSTANCE_CHAT = true, GUILD = true }
-- what /tcf lbdebug shows (1.5.3.6): messages heard and kept, and the last one heard; (1.6.1) why heard
-- messages were dropped (drop.<reason> counts) and how many rows the party messages fed (party)
local DBG = { heard = 0, kept = 0, sent = 0, failed = 0, party = 0, drop = {} }
TCF.LeaderboardDebug = DBG
local DROP_ORDER = { "optout", "hidden", "route", "channel", "nokey", "own", "sender", "read", "board", "parse", "name" }
local function drop(why) DBG.drop[why] = (DBG.drop[why] or 0) + 1 end

-- (1.6.1) A party member's stats came in their party message (Party.lua: m.class, m.level, m.taps,
-- m.ach, m.zones, m.joined, m.version, m.sender). When we share and they have joined, they go on
-- the board exactly as their own L1 would: same name rules, same checks, heard from them. The
-- leaderboard's own messages don't get through on every client; the party messages do.
-- Returns "added" or "updated", or nil and why not.
function TCF.LeaderboardFromParty(m)
  if type(m) ~= "table" then return nil, "member" end
  if not optedIn() then return nil, "optout" end
  if m.joined ~= true then return nil, "not joined" end
  local sender = plain(m.sender) and m.sender or m.name
  local full = senderFull(sender)
  if not full then return nil, "name" end
  -- the version may be left out of a long message (Party.lua): shown as "?", like your own row's is
  local version = (plain(m.version) and m.version ~= "") and m.version or "?"
  local e = { n = full, c = m.class, l = floor(tonumber(m.level) or 0), t = floor(tonumber(m.taps) or -1),
    a = floor(tonumber(m.ach) or -1), z = min(200, floor(tonumber(m.zones) or -1)), v = version, ts = serverNow() }
  if not validEntry(e) then return nil, "invalid" end
  local b = board(true)
  if not b then return nil, "board" end
  local mine = myKey()
  local alias = splitAlias(sender)
  if alias and alias ~= keyOf(full) then forgetKey(b, alias) end
  local res, why = merge(b, e, serverNow(), mine, true)
  if res then dirty = true; DBG.party = DBG.party + 1 end
  return res, why
end

-- (1.6.1) A party member's message says they are not on the leaderboard (l=0). When their row is on
-- our board, it goes, exactly as their own "take me off" (R1) would take it: that message is the one
-- that doesn't get through, so the party message stands in for it, and the note is passed on like
-- any other. A player who never was on the board costs nothing. Returns true when the board changed.
function TCF.LeaderboardLeftFromParty(m)
  if type(m) ~= "table" or m.joined ~= false then return false end
  if not optedIn() then return false end
  local sender = plain(m.sender) and m.sender or m.name
  local full = senderFull(sender)
  if not full then return false end
  local k = keyOf(full)
  if not k then return false end
  local mine = myKey()
  if mine and k == mine then return false end
  local b = board(false)
  if not b or not b.e[k] then return false end
  local st = serverNow()
  if remove(b, k, st, st, full) then dirty = true; return true end
  return false
end

-- (1.6.1) Your own row never belongs in the saved board: a party message of yours sent before a
-- /reload comes back before your name is known and may have put it there (Party.lua calls this once
-- the name is learned).
function TCF.LeaderboardForgetSelf()
  local b = board(false)
  local mine = myKey()
  if not b or not mine then return false end
  local gone = false
  if b.e[mine] then b.e[mine] = nil; gone = true end
  -- (1.6.1.1) before this version a two-word name ("Ziggu Trip") was saved as a row of its own under a
  -- wrong key ("ziggu-trip": the second word taken for the realm); that one exact key goes too
  local n = TCF.SelfName and TCF.SelfName()
  local first, second = plain(n) and n:match("^(%S+)%s+(%S+)$") or nil, nil
  if first then first, second = n:match("^(%S+)%s+(%S+)$") end
  if first and second then
    local wrong = (first .. "-" .. second):lower()
    if wrong ~= mine then
      if b.e[wrong] then b.e[wrong] = nil; gone = true end
      if b.rm and b.rm[wrong] then b.rm[wrong] = nil end
      if b.rmn and b.rmn[wrong] then b.rmn[wrong] = nil end
    end
  end
  if gone then dirty = true end
  return gone
end
local onAddonInner
local function onAddon(prefix, text, chan, sender, chanName)
  if not isSecret(prefix) and prefix == PREFIX and plain(text) then
    local kind = text:sub(1, 3)
    if kind == "L1;" or kind == "L2;" or kind == "L3;" or kind == "L4;" or kind == "R1;" or kind == "X1;" then
      DBG.heard = DBG.heard + 1
      DBG.lastFrom = plain(sender) and sender or "(hidden)"
      DBG.lastChan = plain(chan) and chan or "?"
      DBG.lastKind = kind
      local d0 = dirty
      dirty = false
      onAddonInner(prefix, text, chan, sender, chanName)
      if dirty then DBG.kept = DBG.kept + 1 end
      dirty = dirty or d0
      return
    end
  end
  return onAddonInner(prefix, text, chan, sender, chanName)
end
function onAddonInner(prefix, text, chan, sender, chanName)
  if isSecret(prefix) or prefix ~= PREFIX or not plain(text) then return end
  local kind = text:sub(1, 3)
  if kind ~= "L1;" and kind ~= "L2;" and kind ~= "L3;" and kind ~= "L4;" and kind ~= "R1;" and kind ~= "X1;" then return end
  -- (1.6.1) from here on every way out is counted, for /tcf lbdebug
  if not optedIn() then return drop("optout") end        -- opted out: nothing is read
  if not plain(chan) or not plain(sender) or isSecret(chanName) then return drop("hidden") end
  if not ROUTE_OK[chan] then return drop("route") end
  if chan == "CHANNEL" and type(chanName) == "string" and chanName ~= "" and not chanName:lower():find(CHANNEL:lower(), 1, true) then return drop("channel") end
  local sk = keyOf(sender)
  if not sk then return drop("nokey") end
  local mine = mineForReads()
  if sk == mine then return drop("own") end             -- our own message coming back: costs nothing
  local alias = splitAlias(sender)                       -- the key an older addon on a two-word name used for itself
  if alias == sk then alias = nil end
  local t = now()
  if not (kind == "L4;" and LBC.senderOk4(sk, t) or kind ~= "L4;" and senderOk(sk, t)) then return drop("sender") end  -- one sender can't use up everyone's reading (an L4 has its own limit)
  if not readBudget(t) then return drop("read") end
  local b = board(true)
  if not b then return drop("board") end
  local st = serverNow()
  if kind == "L1;" then
    local e = parseEntry(text)
    if not e then return drop("parse") end
    local k = keyOf(e.n)
    if not k then return drop("name") end
    if alias and k == alias then   -- their own row under the split name: it is theirs
      local full = senderFull(sender)
      if full then e.n, k = full, sk end
    end
    local direct = k == sk
    if not direct then
      -- a player who took themselves off comes back only by sharing again themselves
      if b.rm[k] then return end
      if not b.e[k] and not addOk(sk, t) then return end
    elseif alias then
      forgetKey(b, alias)
    end
    local res = merge(b, e, st, mine, direct)
    if res == "added" and not direct then noteAdd(sk, t) end
    local cur = b.e[k]
    if cur and cur.ts == e.ts then heardAt[k] = t end   -- everyone online now has this one
    if res then dirty = true end
    -- someone new on the channel: pass on what they missed (a few of us, not everyone)
    if k == sk and not senders[sk] then
      senders[sk] = t
      local active = 0
      for _, at in pairs(senders) do if t - at < 30 * 60 then active = active + 1 end end
      if not helloAt and t - lastHello >= HELLO_GAP and random() < min(1, 2 / max(1, active - 1)) then
        helloAt, helloSince = t + 5 + random() * 15, t
      end
    end
  elseif kind == "L2;" then
    -- the extra fields of a player already on the board
    local n, ts, x = parseExtra(text)
    if not n then return drop("parse") end
    local k = keyOf(n)
    if not k then return drop("name") end
    if alias and k == alias then k = sk end
    if k ~= sk and b.rm[k] then return end   -- like L1: only the player's own brings them back
    if mergeExtra(b, k, x, ts, st, mine) then dirty = true end
    -- (1.9.2) a Daily Deal time, for a player on the board (never our own)
    if x.sol and b.e[k] and k ~= mine and not shadowed(b, k) and solRecord(b, k, b.e[k].n, x.sol, k == sk, st) then dirty = true end
  elseif kind == "L3;" or kind == "L4;" then
    -- (1.10.0) the chess numbers of a player already on the board
    local res = LBC.read(kind, b, text, sk, alias, st, mine)
    if res == "parse" or res == "name" then return drop(res) end
    if res == true then dirty = true end
  elseif kind == "R1;" then
    -- the player's own "take me off"
    local ts = parseRemove(text)
    if not ts then return drop("parse") end
    if remove(b, sk, ts, st, senderFull(sender)) then dirty = true end
    if b.rm[sk] == ts then heardAt[sk] = t end           -- everyone online has heard it
  else
    -- a "take me off" passed on by someone else
    local n, ts = parseRemoval(text)
    if not n then return drop("parse") end
    local k = keyOf(n)
    if not k then return drop("name") end
    if alias and k == alias then k, n = sk, senderFull(sender) or n end
    if k == mine then return drop("own") end
    if k ~= sk and not addOk(sk, t) then return end
    if remove(b, k, ts, st, n) then
      dirty = true
      if k ~= sk then noteAdd(sk, t) end
    end
    if b.rm[k] == ts then heardAt[k] = t end
  end
end

---------------------------------------------------------------- opting in and out
-- the first time this account ever opts in: a Heroic Cache for the current cat, once, forever
local function signupReward()
  local ui = TCF.db and TCF.db.ui
  if not ui or ui.lbSignupChest then return false end
  ui.lbSignupChest = true
  if TCF.AwardChest and TCF.CHEST_BY_KEY and TCF.CHEST_BY_KEY.heroic then
    TCF:AwardChest("heroic", "Thanks for joining the realm leaderboard", true)
  end
  return true
end

function TCF:LeaderboardShareChanged(on)
  local t = now()
  local ui = self.db and self.db.ui
  if on then
    signupReward()
    if ui then ui.lbRemove = nil end   -- sharing again: the summaries to come replace any "take me off"
    ownAt = t + 5 + random() * 5   -- once the channel is joined
    checkAt = t + CHECK_GAP
  else
    wipe(queue)
    ownAt, checkAt, helloAt, lastOwn = nil, nil, nil, nil
    -- Every character on the account that shared sends its own "take me off" (other clients only
    -- take it from that character): saved until it has gone out, at that character's next login
    -- for the others. This one too when it was in the channel and may have shared before this was
    -- kept, unless it already sent one since its last summary.
    if ui then
      local st, mk = serverNow(), myKey()
      local rmList = accountTable("lbRemove")
      if type(ui.lbShared) == "table" then
        for k in pairs(ui.lbShared) do if type(k) == "string" then rmList[k] = st end end
      end
      ui.lbShared = nil
      if mk and channel() and lastOwnSentAt >= lastRemoveAt then rmList[mk] = st end
      if next(rmList) == nil then ui.lbRemove = nil end
    end
    -- straight away while still in the channel; otherwise once DevView.lua has joined it for this
    if pendingRemoval() then sendRemove(t) end
  end
  dirty = true
end

---------------------------------------------------------------- the rows
local SORTS = {
  taps = { "t", "Taps" }, level = { "l", "Cat level" }, ach = { "a", "Achievements" }, zones = { "z", "Zones" },
}
TCF.LB_SORTS = SORTS

-- the boards of the Professions section: { key, name, heading, icon }
local PROF_BOARDS = {
  { "gold", "Trade Gold", "Trade Gold earned by all cats", "INV_Misc_Coin_02" },
  { "blacksmithing", "Blacksmithing", "Best Blacksmithing skill", "Trade_BlackSmithing" },
  { "leatherworking", "Leatherworking", "Best Leatherworking skill", "Trade_LeatherWorking" },
  { "tailoring", "Tailoring", "Best Tailoring skill", "Trade_Tailoring" },
  { "herbalism", "Herbalism", "Best Herbalism skill", "Trade_Herbalism" },
  { "firstaid", "First Aid", "Best First Aid skill", "Spell_Holy_SealOfSacrifice" },
  { "fishing", "Fishing", "Best Fishing skill", "Trade_Fishing" },
  { "cooking", "Cooking", "Best Cooking skill", "INV_Misc_Food_15" },
  -- (1.7.17) the Hall of Renown: the highest Renown any one of a player's cats ever had
  { "renown", "Renown", "Best Renown of one cat", "INV_Crown_01", "The highest Renown any one of a player's cats has reached. Renown comes from selling a cat's business in Professions." },
  -- (1.7.17) the Tycoons: Monument tier (Monument.lua), ties to the best Renown
  { "tycoon", "Tycoons", "Tycoons: highest Monument tier", "Interface\\AddOns\\TapCatForever\\Art\\v\\ic_mon_gold" },
  -- (1.9.0) the Fargodeep Claim (MineTrade.lua): how deep the account's mine goes, and how much was dug
  { "minedeep", "Mine depth", "Deepest row in the mine", "INV_Pick_02", "The deepest row any of a player's cats has reached in their mine, the Fargodeep Claim. Row 0 is the grass, Blackrock Depths starts at row 256." },
  { "mineblocks", "Blocks dug", "Blocks dug in the mine", "INV_Stone_04", "How many blocks a player's cats have dug in their mine, all cats together." },
  -- (1.9.1) the Darkmoon Faire (FaireLevels.lua): the four deck levels added up
  { "collector", "Collector Level", "Darkmoon Collector Level", "inv_misc_ticket_tarot_maelstrom_01", "A player's Darkmoon Faire Collector Level: the levels of their four Darkmoon decks added up. Professor Paleo raises a deck a level for one Spare of each of its cards." },
  -- (1.9.2) the Casino's Solitaire (Solitaire.lua): the level (ties to more wins), and today's Daily Deal, fastest first
  { "sollevel", "Solitaire level", "Solitaire level", "INV_Misc_Ticket_Tarot_Portal", "A player's Solitaire level, from the Casino's Solitaire. Ties go to the player with more Classic and Hard wins." },
  { "soldaily", "Daily Deal", "Today's Daily Deal", "INV_Misc_Note_01", "Today's Solitaire Daily Deal: each player's first try, fastest first, then fewer moves. A Hint adds 15 seconds and an Undo 5.", asc = true },
}
TCF.LB_PROF_BOARDS = PROF_BOARDS

-- A section's value for entry e: nil when e is not on that board.
--   "taps": the sort column. "class": that class cat's level (from L2, or L1 for the class being
--   played). "prof": Trade Gold or a skill (L2 only). Your own row is always there.
local function sectionValue(e, section, sub)
  if section == "class" then
    if e.c == sub then return e.l end   -- the class they play: L1's level is the freshest
    local i = CLASS_INDEX[sub]
    local v = i and e.x and e.x.lv[i]
    if v and (v >= 2 or e.self) then return v end
    return e.self and 1 or nil
  elseif section == "prof" then
    local v
    if sub == "gold" then v = e.x and e.x.g
    elseif sub == "renown" then v = e.x and e.x.y and e.x.y[2]   -- (1.7.17) the Hall of Renown: the best Renown, from the Tycoon numbers
    elseif sub == "tycoon" then v = e.x and e.x.y and e.x.y[1]
    elseif sub == "minedeep" then v = e.x and e.x.dig and e.x.dig[1]   -- (1.9.0) the mine
    elseif sub == "mineblocks" then v = e.x and e.x.dig and e.x.dig[2]
    elseif sub == "collector" then v = e.x and e.x.fc and e.x.fc[1]   -- (1.9.1) the Faire's Collector Level
    elseif sub == "sollevel" then v = e.x and e.x.sol and e.x.sol[1]   -- (1.9.2) Solitaire
    else local i = SKILL_INDEX[sub]; v = i and e.x and e.x.sk[i] end
    local low = (sub == "gold" or sub == "renown" or sub == "tycoon" or sub == "minedeep" or sub == "mineblocks" or sub == "collector") and 0 or 1
    if v and (v > low or e.self) then return v end
    return e.self and low or nil
  end
  return e[(SORTS[sub] or SORTS.taps)[1]]
end

-- Everyone on your realm's board and you, ranked for a section of the Leaderboard tab:
--   ("taps", sortKey)    sortKey "taps", "level", "ach" or "zones"
--   ("class", classKey)  by that class cat's level, ties by taps
--   ("prof", boardKey)   "gold" or a skill key from LB_SKILLS
-- Each row has the entry's fields, rank, val (the section's number) and self for your own.
-- Empty when you don't share.
function TCF:LeaderboardSection(section, sub)
  local list = {}
  if not optedIn() then return list end
  if section ~= "class" and section ~= "prof" then section = "taps" end
  if section == "taps" and not SORTS[sub] then sub = "taps" end
  if section == "class" and not CLASS_INDEX[sub] then sub = self.db.class end
  if section == "prof" and sub ~= "gold" and sub ~= "renown" and sub ~= "tycoon" and sub ~= "minedeep" and sub ~= "mineblocks" and sub ~= "collector"
     and sub ~= "sollevel" and sub ~= "soldaily" and not SKILL_INDEX[sub] then sub = "gold" end
  local mine, st = myKey(), serverNow()
  if section == "prof" and sub == "soldaily" then return self:LeaderboardSolDaily(floor(st / 86400)) end
  local function add(e, isSelf)
    local r = { n = e.n, c = e.c, l = e.l, t = e.t, a = e.a, z = e.z, v = e.v, ts = e.ts, x = e.x, self = isSelf }
    r.val = sectionValue(r, section, sub)
    -- (1.7.17) Tycoons with the same tier: the best Renown first
    if sub == "tycoon" and r.val then r.tie = e.x and e.x.y and e.x.y[2] or 0 end
    if sub == "sollevel" and r.val then r.tie = e.x and e.x.sol and e.x.sol[2] or 0 end   -- (1.9.2) more wins first
    if r.val then list[#list + 1] = r end
  end
  local b = board(false)
  if b then
    local mrk = realmKey()
    for k, e in pairs(b.e) do
      -- (1.9.3: however long ago they were seen. The Solitaire level: not the account's other characters)
      if k ~= mine and not shadowed(b, k, mrk) and not (sub == "sollevel" and ownAccount(k)) then add(e) end
    end
  end
  local own = self:LeaderboardOwnEntry()
  if own then add(own, true) end
  table.sort(list, function(x, y)
    if x.val ~= y.val then return x.val > y.val end
    if (x.tie or 0) ~= (y.tie or 0) then return (x.tie or 0) > (y.tie or 0) end
    if x.t ~= y.t then return x.t > y.t end
    if x.l ~= y.l then return x.l > y.l end
    return x.n < y.n
  end)
  for i, r in ipairs(list) do r.rank = i end
  return list
end

-- (1.9.2) The Daily Deal board for day D: each player's first-try time (b.sol) and yours, fastest first, then fewer
-- moves, then whoever was first. Rows: n, c, val (seconds), moves, ts, rank, self.
function TCF:LeaderboardSolDaily(D)
  local list = {}
  if not optedIn() then return list end
  local mine, st = myKey(), serverNow()
  local b = board(false)
  local byD = b and type(b.sol) == "table" and b.sol[D]
  if byD then
    local mrk = realmKey()
    for k, r in pairs(byD) do
      local e = b.e[k]
      if k ~= mine and e and not shadowed(b, k, mrk) and not ownAccount(k) then
        list[#list + 1] = { n = e.n, c = e.c, l = e.l, t = e.t, v = e.v, ts = r.ts, seen = e.ts, val = r.s, moves = r.m }
      end
    end
  end
  if self.SolLeaderStats then
    local ok, _, _, myD, secs, moves = pcall(self.SolLeaderStats, self)
    local own = self:LeaderboardOwnEntry()
    if ok and myD == D and secs > 0 and own then
      list[#list + 1] = { n = own.n, c = own.c, l = own.l, t = own.t, v = own.v, ts = 0, seen = st, val = secs, moves = moves, self = true }
    end
  end
  table.sort(list, function(x, y)
    if x.val ~= y.val then return x.val < y.val end
    if x.moves ~= y.moves then return x.moves < y.moves end
    if x.ts ~= y.ts then return x.ts < y.ts end
    return x.n < y.n
  end)
  for i, r in ipairs(list) do r.rank = i end
  return list
end

-- the best Daily Deal time on the realm board for day D ({ s, m, n, short, self }), or nil (or not joined)
function TCF:SolRealmBest(D)
  if not optedIn() then return nil end
  local r = self:LeaderboardSolDaily(D)[1]
  if not r then return nil end
  local short = TCF.LeaderboardDisplayName and TCF.LeaderboardDisplayName(r.n) or r.n
  return { s = r.val, m = r.moves, n = r.n, short = r.self and "you" or short, self = r.self }
end

-- (1.9.3) Sample players for the Solitaire view's boards (the "solboard" test boost in Solitaire.lua): kept in this
-- session only, never in the saved board, so they are never sent or passed on. With no argument: the list (or nil);
-- false clears it; a list sets it. Each: { n = "Name-Realm", c, level, wins, daily = { s, m, D }, bests = field 10 }
local solFakes
function TCF.LeaderboardSolFakes(list)
  if list == nil then return solFakes end
  solFakes = type(list) == "table" and #list > 0 and list or nil
  dirty = true
  return solFakes
end

-- the Solitaire view's boards: { key, values asc (lower is better) }
local SOL_KINDS = { daily = { asc = true }, easy = { asc = true, i = 1 }, classic = { asc = true, i = 2 }, hard = { asc = true, i = 3 },
  streak = {}, level = {} }
TCF.LB_SOL_KINDS = SOL_KINDS

-- (1.9.3) A board of the Casino's Solitaire view (UI_Solitaire.lua): kind "daily" (today's Daily Deal, each player's
-- first try), "easy", "classic" or "hard" (fastest win, field 10), "streak" (best win streak, field 10) or "level"
-- (field 9, ties to more wins). Like the other boards it shows the realm only to a player who shares: one who hasn't
-- joined (or left) sees just their own row, from their own save, and heard is 0. The account's other characters are
-- left out, as on the other Solitaire boards. Returns the rows (n, short, c, val, sub (moves, or wins on the level
-- board), rank, self) best first, and how many players the board has heard from. Players with the same value (and
-- the same moves, or wins on the level board) share a rank, and are listed by name among themselves.
function TCF:LeaderboardSolBoard(kind)
  if not SOL_KINDS[kind] then kind = "daily" end
  local K = SOL_KINDS[kind]
  local list, heard = {}, 0
  local mine, st = myKey(), serverNow()
  local today = floor(st / 86400)
  -- (as TCF.LeaderboardDisplayName, with your realm read once for a full board)
  local mrl = myRealm()
  mrl = mrl and mrl:lower()
  local function short(n)
    local nm, r = n:match("^([^%-]+)%-(.+)$")
    if nm and mrl and r:lower() == mrl then return nm end
    return n
  end
  -- one player's value on this board from their field 9 and 10 (x), or nil
  local function value(x)
    if type(x) ~= "table" then return nil end
    if kind == "level" then
      if x.sol then return x.sol[1], x.sol[2] end
    elseif kind == "streak" then
      if x.solb and x.solb[7] > 0 then return x.solb[7] end
    elseif K.i then
      local secs = x.solb and x.solb[K.i * 2 - 1]
      if secs and secs > 0 then return secs, x.solb[K.i * 2] end
    end
  end
  local joined = optedIn()
  local b = joined and board(false)
  if b then
    local byD = kind == "daily" and type(b.sol) == "table" and b.sol[today] or nil
    local mrk = realmKey()
    for k, e in pairs(b.e) do
      if k ~= mine and not shadowed(b, k, mrk) and not ownAccount(k) then
        heard = heard + 1
        local v, sub
        if kind == "daily" then
          local r = byD and byD[k]
          if r then v, sub = r.s, r.m end
        else v, sub = value(e.x) end
        if v then list[#list + 1] = { n = e.n, c = e.c, val = v, sub = sub, ts = kind == "daily" and byD[k].ts or e.ts } end
      end
    end
  end
  for _, f in ipairs(joined and solFakes or {}) do
    heard = heard + 1
    local v, sub
    if kind == "daily" then
      if f.daily and f.daily.D == today then v, sub = f.daily.s, f.daily.m end
    else v, sub = value({ sol = { f.level, f.wins, 0, 0, 0 }, solb = f.bests }) end
    if v then list[#list + 1] = { n = f.n, c = f.c, val = v, sub = sub, ts = 0, fake = true } end
  end
  -- your own row, from your own save (shown on every character of the account)
  local own = self:LeaderboardOwnEntry()
  if own then
    local v, sub
    if kind == "daily" then
      if self.SolLeaderStats then
        local ok, _, _, myD, secs, moves = pcall(self.SolLeaderStats, self)
        if ok and myD == today and (secs or 0) > 0 then v, sub = secs, moves end
      end
    elseif kind == "level" then
      -- (as field 9: once you have won a game or gone past level 1)
      local s = self.SolData and self:SolData()
      if s and (s.level > 1 or s.cnt.gameWins > 0) then v, sub = s.level, s.cnt.gameWins end
    elseif self.SolBests then
      local ok, sb = pcall(self.SolBests, self)
      if ok and sb then v, sub = value({ solb = sb }) end
    end
    if v then list[#list + 1] = { n = own.n, c = own.c, val = v, sub = sub, self = true } end
  end
  -- (the streak board has no second number: a tie there is the same streak)
  local function subOf(r) return kind == "streak" and 0 or (r.sub or 0) end
  for _, r in ipairs(list) do r.short = short(r.n) end
  table.sort(list, function(x, y)
    if x.val ~= y.val then if K.asc then return x.val < y.val end; return x.val > y.val end
    local xs, ys = subOf(x), subOf(y)
    if xs ~= ys then if K.asc then return xs < ys end; return xs > ys end   -- (times: fewer moves; level: more wins)
    if x.short ~= y.short then return x.short < y.short end   -- (a tie: by name, whoever's row it is)
    return x.n < y.n
  end)
  for i, r in ipairs(list) do
    local p = list[i - 1]
    r.rank = (p and p.val == r.val and subOf(p) == subOf(r)) and p.rank or i
  end
  return list, heard
end

-- the Total taps board, ranked by sortKey ("taps", "level", "ach" or "zones")
function TCF:LeaderboardRows(sortKey)
  return self:LeaderboardSection("taps", SORTS[sortKey] and sortKey or "taps")
end

local function ago(ts, t)
  local d = max(0, t - ts)
  if d < 120 then return "just now" end
  if d < 3600 then return floor(d / 60) .. " min ago" end
  if d < 2 * 86400 then return floor(d / 3600) .. " h ago" end
  -- (1.9.3) players stay for good: a long time ago reads in months, then years
  if d < 60 * 86400 then return floor(d / 86400) .. " days ago" end
  if d < 730 * 86400 then return floor(d / (30 * 86400)) .. " months ago" end
  return floor(d / (365 * 86400)) .. " years ago"
end
TCF.LeaderboardAgo = ago

-- "Name" for players on your realm, "Name-Realm" otherwise
function TCF.LeaderboardDisplayName(full)
  local n, r = full:match("^([^%-]+)%-(.+)$")
  local mine = myRealm()
  if n and mine and r:lower() == mine:lower() then return n end
  return full
end
TCF.LeaderboardRealm = myRealm
TCF.LeaderboardServerNow = serverNow
TCF.LeaderboardOptedIn = optedIn

-- whether the board changed since the Leaderboard tab last drew it; clear: it is drawing now
function TCF.LeaderboardDirty(clear)
  local d = dirty
  if clear then dirty = false end
  return d
end

---------------------------------------------------------------- the tab
-- The board is the Leaderboard tab of the main window (UI_Leaderboard.lua).
function TCF:ShowLeaderboard()
  if not self.window and self.CreateWindow then self:CreateWindow() end
  local win = self.window
  if not win then return nil end
  win:Show()
  if win.SelectTab and win.TAB_LEADERBOARD then win:SelectTab(win.TAB_LEADERBOARD) end
  return win
end

-- /tcf top: wrapped at login, after every file has added its own commands (Compendium.lua answers
-- any word it doesn't know with the usage line), like DevView.lua's /tcf players
local function wrapSlash()
  if TCF.leaderboardSlash or not (SlashCmdList and SlashCmdList.TAPCATFOREVER) then return end
  TCF.leaderboardSlash = true
  local inner = SlashCmdList.TAPCATFOREVER
  local WORDS = { top = true, leaderboard = true }
  SlashCmdList.TAPCATFOREVER = function(msg, ...)
    local cmd = type(msg) == "string" and msg:lower():match("^%s*(%S*)") or ""
    if cmd == "lbdebug" and TCF.db then return TCF:LeaderboardDebugPrint() end
    if WORDS[cmd] and TCF.db then TCF:ShowLeaderboard(); return end
    return inner(msg, ...)
  end
end

-- /tcf lbdebug: what the leaderboard sees, to send to the developer when players don't show up
function TCF:LeaderboardDebugPrint()
  local function show(v) if v == nil then return "nil" end; if isSecret(v) then return "(hidden)" end; return tostring(v) end
  local rawRealm
  if GetNormalizedRealmName then local ok, v = pcall(GetNormalizedRealmName); rawRealm = ok and v or nil end
  local rs = {}
  for _, r in ipairs(routes()) do rs[#rs + 1] = r[1] .. "=" .. (sendLog[r[1]] or "not yet") end
  local b = board(false)
  local n = 0
  if b then for _ in pairs(b.e) do n = n + 1 end end
  self:Chat(string.format("Leaderboard check: joined %s, realm %s (game says %s), you are %s", tostring(optedIn()),
    show(myRealm()), show(rawRealm), show(myKey())))
  self:Chat(string.format("Sending to: %s. Players saved: %d. Heard %d leaderboard messages, kept %d. Last from %s on %s (%s).",
    #rs > 0 and table.concat(rs, ", ") or "nowhere (no party, raid, guild or channel)", n, DBG.heard, DBG.kept,
    show(DBG.lastFrom), show(DBG.lastChan), show(DBG.lastKind)))
  -- (1.6.1) rows fed by party messages, and why heard messages were dropped
  local ds = {}
  for _, why in ipairs(DROP_ORDER) do if (DBG.drop[why] or 0) > 0 then ds[#ds + 1] = why .. " " .. DBG.drop[why] end end
  self:Chat(string.format("Rows from party messages: %d. Dropped: %s.", DBG.party, #ds > 0 and table.concat(ds, ", ") or "none"))
end

---------------------------------------------------------------- events
local ev = CreateFrame("Frame")
for _, e in ipairs({ "CHAT_MSG_ADDON", "PLAYER_LOGIN", "GROUP_ROSTER_UPDATE", "PLAYER_GUILD_UPDATE" }) do pcall(ev.RegisterEvent, ev, e) end
local groupSize = 0

local function onEvent(_, event, a1, a2, a3, a4, _, _, _, a8)
  if event == "PLAYER_LOGIN" then
    wrapSlash()
    if not TCF.db then return end
    board(false)   -- tidies the saved board (odd rows go; 1.9.3: old players stay)
    if myKey() then TCF.LeaderboardForgetSelf() end   -- (1.6.1.1) rows saved under a wrong key for your own name
    -- "take me off" still to send for characters on this account: odd ones go (1.9.3: old ones wait, however old)
    local rmList = TCF.db.ui.lbRemove
    if type(rmList) == "table" then
      for k, ts in pairs(rmList) do
        if type(k) ~= "string" or type(ts) ~= "number" then rmList[k] = nil end
      end
      if next(rmList) == nil then TCF.db.ui.lbRemove = nil end
    elseif rmList ~= nil then
      TCF.db.ui.lbRemove = nil
    end
    if optedIn() then
      -- shared before this version: the sign-up chest once (on the first tick, once the cat is up)
      signupPending = true
      ownAt = now() + FIRST_DELAY + random() * 15
      checkAt = now() + CHECK_GAP
    end
    return
  end
  if (event == "GROUP_ROSTER_UPDATE" or event == "PLAYER_GUILD_UPDATE") and TCF.db then
    -- someone joined your group (or you joined a guild): share your cat and pass on the board soon
    local n = 0
    if GetNumGroupMembers then
      local ok, v = pcall(GetNumGroupMembers)
      if ok and type(v) == "number" and not isSecret(v) then n = v end
    end
    local grew = event == "PLAYER_GUILD_UPDATE" or n > groupSize
    groupSize = n
    if grew and optedIn() then
      local t = now()
      if t - lastOwnAt >= 30 then ownAt = min(ownAt or 1e18, t + 3 + random() * 5) end
      if not helloAt and t - lastHello >= 30 then helloAt, helloSince = t + 6 + random() * 8, t end
    end
    return
  end
  if event == "CHAT_MSG_ADDON" and TCF.db then onAddon(a1, a2, a3, a4, a8) end
end
ev:SetScript("OnEvent", onEvent)

local acc = 0
ev:SetScript("OnUpdate", function(_, e)
  acc = acc + e
  if acc < 1 then return end
  acc = 0
  if not TCF.db then return end
  local t = now()
  if not optedIn() then
    if #queue > 0 then wipe(queue) end
    signupPending = false
    -- this character's "take me off", once DevView.lua has joined the channel for it; then it leaves
    if removalMaybe() then nameWait = true; probeSelf(t)   -- the note is sent under the name the game uses for us
    elseif nameWait and not pendingRemoval() then
      -- (1.9.3) the name is known now and none of them is ours: the channel goes, unless something else needs it
      nameWait = false
      if TCF.DevLeaveIfUnwanted then TCF.DevLeaveIfUnwanted() end
    end
    if pendingRemoval() and sendRemove(t) and TCF.DevLeaveIfUnwanted then TCF.DevLeaveIfUnwanted() end
    return
  end
  if signupPending then signupPending = false; signupReward() end
  if ownAt and t >= ownAt then
    if channel() then sendOwn(t) else ownAt = t + 5 end   -- wait for the channel
  end
  if checkAt and t >= checkAt then
    checkAt = t + CHECK_GAP
    if bigChange() and t - lastOwnAt >= OWN_MIN_GAP then ownAt = t
    elseif lastOwn and t - lastOwnAt >= TAP_GAP then
      -- taps went up since our last summary: share them (nothing goes out when nothing changed)
      local e = TCF:LeaderboardOwnEntry()
      if e and e.t > lastOwn.t then ownAt = t end
    end
  end
  if helloAt and t >= helloAt then
    -- a newcomer: our own summary (unless just sent) and what they missed while away
    helloAt, lastHello = nil, t
    if channel() and t - lastOwnAt >= 60 then sendOwn(t, true) end
    relay(t, helloSince or t, false)   -- nothing without the channel
  end
  pump(t)
  LBC.pump(t)   -- (1.10.0) the L4s
end)

-- test hooks (the harness)
TCF.LeaderboardTest = {
  state = function() return { queue = queue, sentAt = sentAt, ownAt = ownAt, lastOwnAt = lastOwnAt, helloAt = helloAt,
    checkAt = checkAt, heardAt = heardAt, relayedAt = relayedAt, senders = senders, readAt = readAt,
    lastRemoveAt = lastRemoveAt, lastOwnSentAt = lastOwnSentAt, senderMsgs = senderMsgs, senderAdds = senderAdds } end,
  -- a reload: everything kept only for the session goes
  reset = function()
    wipe(queue); wipe(sentAt); wipe(heardAt); wipe(relayedAt); wipe(senders); wipe(readAt); wipe(pruned)
    wipe(senderMsgs); wipe(senderAdds)
    lastSend, ownAt, lastOwnAt, lastOwn, checkAt = -1e9, nil, -1e9, nil, nil
    helloAt, helloSince, lastHello, lastRemoveAt, lastOwnSentAt, lastSweep = nil, nil, -1e9, -1e9, -1e9, -1e9
    lastRelayAt = -1e9
    if LBC.reset then LBC.reset() end   -- (1.10.0)
    signupPending = false
    probeAt, probes, nameWait = -1e9, 0, false
    TCF.SelfSender, TCF.SelfBase = nil, nil   -- the tests' stand-in for a relog: the own name is learned again
  end,
  setOwnAt = function(t) ownAt = t end,
  event = function(...) onEvent(ev, ...) end,
  prune = prune,
  removalMaybe = removalMaybe,
  serverNow = serverNow,
  pickRelays = pickRelays,
  relay = relay,
}

---------------------------------------------------------------- chess (1.10.0): the L3 and L4 messages and the boards
-- Everything chess on the realm board is in this block; the rest of the file only calls LBC: prune (LBC.prune), the
-- relay (LBC.relayTexts), our own summary (LBC.ownTexts), the send queue (enqueue's chess and chess4, pump's
-- LBC.queue4), the reader (LBC.read, LBC.senderOk4), the OnUpdate (LBC.pump) and the test reset (LBC.reset).
-- The numbers come from ChessPlay.lua (TCF:ChessLeaderStats) and every reader checks the same bounds as the sender
-- (TCF.ChessPlay.BoardOK). A row's chess numbers are e.ch with their own time e.chts; nothing here drops a player
-- or their chess numbers by age (the boards show whoever the board keeps).
--   L3;<Name-Realm>;<time>;<pr>.<pn>.<pb>;<cr>.<cn>;<w1>...<w8>;<f1>...<f8>[;<pw>.<pl>.<pd>.<cw>.<cl>.<cd>]
--     the Chess rating, rated games and best; the Vs computer rating and rated games; for each computer level the
--     fair wins (rated, played start to finish in one sitting, no Undo or Hint, never a test game) and the fewest
--     moves of one (0 for none); then (field 7) the won, lost and drawn rated games of each rating. Right after the
--     player's L2, on the main budget.
--   L4;<Name-Realm>;<time>;<s1>...<s8>;<g1>...<g8>
--     for each level the time of that fewest-moves win (seconds of your own thinking) and the rated games against
--     it. Its <time> is its L3's: it joins only the row whose chess numbers have that exact time, and the two are
--     checked together. Right after its L3 has gone out, on its own budget (L4_BUDGET sent in 10 minutes, L4_READ
--     read from one sender in 10 minutes, apart from the L1, L2 and L3 limits).
-- Old clients: before 1.10.0 neither is known (both skipped). A reader of the first L3 (no field 7, no L4) skips
-- field 7 as a later field and drops an L4 unread before any limit; its own L3 shows here on the rating boards
-- without won, lost and drawn, and on no level board (a level board needs the L4).
-- Like an L2: never adds a player, never about yourself, the newest wins, never older than a "take me off". The
-- player's own L3 or L4 (heard from them) takes the place of one passed on by someone else, whatever its time, so a
-- made-up relay can't keep a player's real numbers out. Chess numbers more than CHESS_STALE older than
-- the row's own L1 time go (and an L3 that old isn't taken): the player has been online since without sending them,
-- so another character of the account plays chess now (the account shows once) or they were never the player's.
-- That counts the player's own clock only (their L1 against their L3), never ours: a player who stops playing keeps
-- their numbers on the boards for good.
do
  local CHESS_REFRESH = 3600        -- our own L3 goes out when the chess numbers change, else at most hourly
  local CHESS_STALE = 4 * 3600      -- (above: an own L3 goes at least hourly while its player is online)
  local L4_GAP, L4_BUDGET, L4_WINDOW = 3, 14, 600
  local L4_READ, L4_READ_WINDOW = 20, 600
  local L4_QUEUE = 6
  local q4, sent4, read4 = {}, {}, {}
  local last4, sweep4, lastKey, lastAt, lastCall = -1e9, -1e9, nil, -1e9, -1e9
  local OWN_QUIET = 20 * 60         -- no own summary for this long (left the board, no route): the next has the L3 again
  TCF.LB_L4_BUDGET, TCF.LB_L4_READ = L4_BUDGET, L4_READ

  local function valid(ch) local CP = TCF.ChessPlay; return CP and CP.BoardOK and CP.BoardOK(ch) or false end
  TCF.LeaderboardValidChess = valid
  local function list(t) local o = {}; for i = 1, 8 do o[i] = numStr(t[i]) end; return table.concat(o, ".") end

  -- the L3 and L4 for a row's chess numbers (ch, at time ts); nil when they fail the bounds or don't fit
  local function texts(n, ch, ts)
    if not valid(ch) or type(ts) ~= "number" or ts <= 0 or not validName(n) then return nil end
    local head = n .. ";" .. numStr(ts) .. ";"
    local t3 = "L3;" .. head .. numStr(ch.pr) .. "." .. numStr(ch.pn) .. "." .. numStr(ch.pb) .. ";" .. numStr(ch.cr) .. "."
      .. numStr(ch.cn) .. ";" .. list(ch.w) .. ";" .. list(ch.f)
    if ch.pw ~= nil then
      local more = t3 .. ";" .. table.concat({ numStr(ch.pw), numStr(ch.pl), numStr(ch.pd), numStr(ch.cw), numStr(ch.cl), numStr(ch.cd) }, ".")
      if #more <= 250 then t3 = more end
    end
    if #t3 > 250 then return nil end
    local t4
    if ch.s and ch.g then
      t4 = "L4;" .. head .. list(ch.s) .. ";" .. list(ch.g)
      if #t4 > 250 then t4 = nil end
    end
    return t3, t4
  end
  TCF.LeaderboardChessTexts = texts
  TCF.LeaderboardChessText = function(n, ch, ts) return (texts(n, ch, ts)) end

  -- "1.2.3": k whole numbers of up to 6 digits (more at the end, from a later version, are skipped)
  local function nums(sx, k)
    if #sx > 120 then return nil end
    local out = {}
    for part in (sx .. "."):gmatch("([^%.]*)%.") do
      if #out >= k then break end
      if not part:find("^%d+$") or #part > 6 then return nil end
      out[#out + 1] = tonumber(part)
    end
    return #out == k and out or nil
  end
  -- an L3: the name, the time and the chess numbers; nil when anything is off. Field 7 is read when it is ours
  -- (anything else there, or after it, is skipped).
  local function parse3(text)
    if not plain(text) or #text > 255 then return nil end
    local n, ts, p, c, w, f, rest = text:match("^L3;([^;|]+);(%d+);([%d%.]+);([%d%.]+);([%d%.]+);([%d%.]+)(.*)$")
    if not n or #ts > 11 or not validName(n) or (rest ~= "" and rest:sub(1, 1) ~= ";") then return nil end
    local pl, cl, wl, fl = nums(p, 3), nums(c, 2), nums(w, 8), nums(f, 8)
    ts = tonumber(ts)
    if not (pl and cl and wl and fl and ts and ts > 0) then return nil end
    local ch = { pr = pl[1], pn = pl[2], pb = pl[3], cr = cl[1], cn = cl[2], w = wl, f = fl }
    local r7 = rest:match("^;([%d%.]+)")
    local x = r7 and nums(r7, 6)
    if x then ch.pw, ch.pl, ch.pd, ch.cw, ch.cl, ch.cd = x[1], x[2], x[3], x[4], x[5], x[6] end
    if not valid(ch) then return nil end
    return n, ts, ch
  end
  TCF.LeaderboardParseChess = parse3
  -- an L4: the name, the time, the times and the games; nil when anything is off (bounds: with its L3, merge4)
  local function parse4(text)
    if not plain(text) or #text > 255 then return nil end
    local n, ts, sx, gx, rest = text:match("^L4;([^;|]+);(%d+);([%d%.]+);([%d%.]+)(.*)$")
    if not n or #ts > 11 or not validName(n) or (rest ~= "" and rest:sub(1, 1) ~= ";") then return nil end
    local sl, gl = nums(sx, 8), nums(gx, 8)
    ts = tonumber(ts)
    if not (sl and gl and ts and ts > 0) then return nil end
    return n, ts, sl, gl
  end
  TCF.LeaderboardParseChess4 = parse4

  -- chess numbers at time chts still go with a row whose L1 has time ts (CHESS_STALE, above)
  local function current(chts, ts) return type(ts) ~= "number" or chts >= ts - CHESS_STALE end
  -- an L3 for key k: only a player already on the board, newest wins, never older than their "take me off" or
  -- CHESS_STALE before their L1, never yourself; direct: heard from the player (theirs takes the place of one
  -- passed on, whatever its time). ch.d marks numbers heard from the player. Returns "updated", or nil and why not.
  local function merge3(b, k, ch, ts, t, mine, direct)
    if mine and k == mine then return nil, "self" end
    if ts > t + SKEW then return nil, "future" end
    local rm = b.rm[k]
    if rm and rm >= ts then return nil, "removed" end
    local cur = b.e[k]
    if not cur then return nil, "unknown" end
    if not current(ts, cur.ts) then return nil, "stale" end
    -- (the player's own always takes the place of one passed on; else the newest wins)
    local overRelay = direct and not (type(cur.ch) == "table" and cur.ch.d)
    if cur.chts and cur.chts >= ts and not overRelay then return nil, "older" end
    ch.d = direct and true or nil
    cur.ch, cur.chts = ch, ts
    return "updated"
  end
  TCF.LeaderboardMergeChess = merge3
  -- an L4 for key k: joins the row's chess numbers of the same time, once, when the two pass the bounds together
  -- (direct: heard from the player, whose L4 takes the place of one passed on; ch.sd marks it)
  local function merge4(b, k, s, g, ts, t, mine, direct)
    if mine and k == mine then return nil, "self" end
    local cur = b.e[k]
    if not cur or type(cur.ch) ~= "table" then return nil, "unknown" end
    if cur.chts ~= ts then return nil, "time" end
    if cur.ch.s and (cur.ch.sd or not direct) then return nil, "have" end
    local ch = {}
    for key, v in pairs(cur.ch) do ch[key] = v end
    ch.s, ch.g, ch.sd = s, g, direct and true or nil
    if not valid(ch) then return nil, "bounds" end
    cur.ch = ch
    return "updated"
  end
  TCF.LeaderboardMergeChess4 = merge4

  -- (prune) a saved row's chess numbers, checked again: a level part that fails goes, then the rest if it fails
  function LBC.prune(e, tmax)
    local ch = e.ch
    if ch == nil then return end
    if type(ch) == "table" and (ch.s ~= nil or ch.g ~= nil) and not valid(ch) then ch.s, ch.g, ch.sd = nil, nil, nil end
    if not (valid(ch) and type(e.chts) == "number" and e.chts > 0 and e.chts <= tmax and current(e.chts, e.ts)) then e.ch, e.chts = nil, nil end
  end
  -- (merge) a newer L1 (copy) keeps the row's chess numbers, unless they are CHESS_STALE older than it
  function LBC.carry(copy, cur)
    if type(cur.chts) == "number" and current(cur.chts, copy.ts) then copy.ch, copy.chts = cur.ch, cur.chts end
  end
  -- (relay) the L3 and L4 of a row passed on with its L1 (whenever the L1 is)
  function LBC.relayTexts(e)
    if type(e) ~= "table" or e.ch == nil or type(e.chts) ~= "number" then return nil end
    return texts(e.n, e.ch, e.chts)
  end
  -- (our own summary) our L3 and L4: only from the character that finished the last rated game (the account's
  -- numbers), never test ratings, and only when they changed, an hour went by, or our own summaries stopped for a
  -- while (OWN_QUIET: after leaving and joining again the others took our row off, chess numbers and all)
  local function own(e)
    if not TCF.ChessLeaderStats or not e then return nil end
    local ok, ch, here = pcall(TCF.ChessLeaderStats, TCF)
    if not ok or not ch or not here then return nil end
    return texts(e.n, ch, serverNow())
  end
  function TCF:LeaderboardOwnChess(e) return (own(e)) end   -- (the L3 text, for the tests)
  function LBC.ownTexts(e, t)
    local t3, t4 = own(e)
    if not t3 then return nil end
    local key = t3:match("^L3;[^;]*;%d+;(.*)$") .. "|" .. (t4 and t4:match("^L4;[^;]*;%d+;(.*)$") or "")
    local quiet = t - lastCall >= OWN_QUIET
    lastCall = t
    if key == lastKey and t - lastAt < CHESS_REFRESH and not quiet then return nil end
    lastKey, lastAt = key, t
    return t3, t4
  end
  -- (pump) an L3 went out: its L4 follows on the L4 budget
  function LBC.queue4(text)
    if type(text) ~= "string" then return end
    if #q4 >= L4_QUEUE then table.remove(q4, 1) end
    q4[#q4 + 1] = { text = text, at = now() }
  end
  function LBC.pump(t)
    if t - sweep4 >= L4_READ_WINDOW then
      sweep4 = t
      for k, l in pairs(read4) do if within(l, t, L4_READ_WINDOW) == 0 then read4[k] = nil end end
    end
    if #q4 == 0 then return end
    if not optedIn() then wipe(q4); return end
    if t - last4 < L4_GAP or within(sent4, t, L4_WINDOW) >= L4_BUDGET then return end
    if InCombatLockdown and InCombatLockdown() then return end
    if not channel() or not TCF.DevSendRaw then return end
    local item = table.remove(q4, 1)
    if t - item.at > QUEUE_TTL then return end
    last4 = t
    if sendAll(item.text) then sent4[#sent4 + 1] = t end
  end
  -- (the reader) one sender's L4s: at most L4_READ in 10 minutes
  function LBC.senderOk4(sk, t)
    local l = read4[sk]
    if not l then l = {}; read4[sk] = l end
    if within(l, t, L4_READ_WINDOW) >= L4_READ then return false end
    l[#l + 1] = t
    return true
  end
  -- (the reader) an L3 or L4 heard: true when it changed the board, "parse" or "name" when it was refused
  function LBC.read(kind, b, text, sk, alias, st, mine)
    local n, ts, a, c
    if kind == "L3;" then n, ts, a = parse3(text) else n, ts, a, c = parse4(text) end
    if not n then return "parse" end
    local k = keyOf(n)
    if not k then return "name" end
    if alias and k == alias then k = sk end
    if k ~= sk and b.rm[k] then return nil end   -- like L1: only the player's own brings them back
    if kind == "L3;" then return merge3(b, k, a, ts, st, mine, k == sk) and true or nil end
    return merge4(b, k, a, c, ts, st, mine, k == sk) and true or nil
  end
  function LBC.reset()
    wipe(q4); wipe(sent4); wipe(read4)
    last4, sweep4, lastKey, lastAt, lastCall = -1e9, -1e9, nil, -1e9, -1e9
  end
  TCF.LeaderboardChessTest = { q4 = q4, sent4 = sent4, read4 = read4, ownTexts = LBC.ownTexts }

  -- A chess board: kind "pvp" (Chess rating), "cpu" (Vs computer rating) or a computer level 1..8 (players who beat
  -- it in a fair rated game: fewest moves, then fastest, then most wins against it). Returns the top 10 rows, your
  -- own row (with its place; nil without numbers), how many players' chess numbers were heard, whether you share
  -- (not: only your own row), and how many are ranked. Rows: name, rank (equal numbers share a place), self, sample,
  -- and r, n, w, l, d (a rating board; w, l, d nil when not known) or moves, secs, wins, games (a level board). The
  -- account's other characters are left out (chess is the account's), and TestTools sample players
  -- (TCF.ChessPlay.samples, this session only) count as realm rows.
  function TCF:LeaderboardChess(kind)
    local lvl = tonumber(kind)
    local joined = optedIn()
    if kind ~= "pvp" and kind ~= "cpu" and not (lvl and lvl >= 1 and lvl <= 8 and lvl == floor(lvl)) then return {}, nil, 0, joined, 0 end
    local rating = not lvl
    local list, heard = {}, 0
    -- (a row keeps its key for the order; the name to show is worked out for the rows shown only)
    local function row(key, ch, self_, sample)
      local r
      if kind == "pvp" then
        if ch.pn <= 0 then return nil end
        r = { r = ch.pr, n = ch.pn, w = ch.pw, l = ch.pl, d = ch.pd }
      elseif kind == "cpu" then
        if ch.cn <= 0 then return nil end
        r = { r = ch.cr, n = ch.cn, w = ch.cw, l = ch.cl, d = ch.cd }
      else
        if not (ch.s and ch.g) or ch.w[lvl] <= 0 then return nil end
        r = { moves = ch.f[lvl], secs = ch.s[lvl], wins = ch.w[lvl], games = ch.g[lvl] }
      end
      r.key, r.self, r.sample = key, self_ or nil, sample or nil
      return r
    end
    local full = {}   -- key -> the full name, for the rows shown
    local function add(key, n, ch, self_, sample)
      local r = row(key, ch, self_, sample)
      if r then list[#list + 1] = r; full[r] = n end
      return r
    end
    if joined then
      -- (every row's chess numbers passed the bounds on the way in: merge3, merge4, prune; not checked again here)
      local mine, b = myKey(), board(false)
      if b then
        for k, e in pairs(b.e) do
          if k ~= mine and type(e.ch) == "table" and not ownAccount(k) and not shadowed(b, k) then
            heard = heard + 1
            add(k, e.n, e.ch)
          end
        end
      end
      local CP = TCF.ChessPlay
      for _, sm in ipairs(CP and CP.samples or {}) do
        if valid(sm.ch) then heard = heard + 1; add(sm.n:lower(), sm.n, sm.ch, nil, true) end
      end
    end
    local mineRow
    if self.ChessLeaderStats then
      local ok, ch = pcall(self.ChessLeaderStats, self)
      if ok and ch then mineRow = add(myKey() or "", nil, ch, true) end
      if mineRow then mineRow.name = (self.SelfName and self.SelfName()) or "You" end
    end
    local function ahead(x, y)
      if rating then return x.r > y.r end
      if x.moves ~= y.moves then return x.moves < y.moves end
      if x.secs ~= y.secs then return x.secs < y.secs end
      return x.wins > y.wins
    end
    table.sort(list, function(x, y)
      if ahead(x, y) then return true end
      if ahead(y, x) then return false end
      if rating and x.n ~= y.n then return x.n > y.n end
      if (x.self and true or false) ~= (y.self and true or false) then return x.self and true or false end
      return x.key < y.key
    end)
    local top = {}
    for i, r in ipairs(list) do
      local prev = list[i - 1]
      r.rank = (prev and not ahead(prev, r)) and prev.rank or i
      if i <= 10 then
        top[i] = r
        if not r.name then r.name = TCF.LeaderboardDisplayName(full[r]) end
      end
    end
    return top, mineRow, heard, joined, #list
  end
end

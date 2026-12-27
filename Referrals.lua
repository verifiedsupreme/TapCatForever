-- TapCatForever: the Cat family (invite your friends). A player asks a friend to install TapCat and /reload; the
-- friend opens Cat family (the Leaderboard tab's Cat family button, or the banner at the top of the party games)
-- and types the name of the one who invited them. The next time the two are in a party or raid together with the
-- addon running, the invite is confirmed: both clients online at once proves two different players.
--
-- What it gives (every number is in TCF.REF below, so it can be tuned in one place):
--   * Once, when confirmed: TapCoins to both, about 30 minutes of each player's own TapCoin income (measured by
--     this file while the game runs, TCF:RefIncome), never under GRANT_FLOOR or over GRANT_CAP. A small card says so.
--     The one who invited gets it for at most PAY_PER_DAY new invites a day (more wait for the next free day) and
--     PAY_MAX invites in all.
--   * More XP together: +10% cat XP from tapping while you are grouped with the one who invited you or anyone you
--     invited (their addon running). Core.lua TCF:Tap asks TCF:RefXPMult.
--   * The Cat family bonus on your OWN TapCoins from tapping (nothing ever moves between players): +1% for each
--     invite that counts (an invite counts from its pay day, PAY_PER_DAY a day), +0.25% for each of their invites
--     (level 2), +0.05% for each of theirs (level 3), nothing deeper. Levels 2 and 3 together at most DEEP_CAP, the
--     whole bonus at most BONUS_CAP. Core.lua TCF:Tap asks TCF:RefCoinMult. Level 1 is only what this account
--     confirmed in a group; levels 2 and 3 only what each invite said about itself (F3 in a group, or its own F6),
--     each one bounded (L2_PER_MAX, L3_PER_MAX). What others pass on never counts.
--   * Achievements (First invite, Five invites) and the title Head of the Family for 10 invites that count.
--
-- Saved (account-wide, TapCatForeverDB.ref, TCF.db.ref; kept by "Reset all progress", Core.lua):
--   acct   a random id for this account (8 hex digits): a friend's alt is still family
--   up     { n = name as typed or as the game wrote it, k = key, at = when it was typed (realm time), ts = confirmed
--            (realm time), acct = their account id, chain = { the names above them }, ctoks = { the accounts above
--            them, hashed }, paid = TapCoins given, bare = typed without a realm, why = why they refused ("loop", "full") }
--   down   [key] = { n = name, ts = confirmed, acct, c1, c2, cts (their counts and when heard), pd = the realm day it
--            counts and pays from, paid = TapCoins given (0: over PAY_MAX) }
--   own    [key] = true: this account's own characters (learned as they log in), never a referrer
--   card   the grants still to show on the card (list), bannerDay (the local day the banner was put away), inc (the meter)
-- The family tree, passed player to player (TapCatForeverDB.catFamily[realm], no time-based expiry):
--   l      [referred key] = { r = referrer name, n = referred name, ts = confirmed (0: named, not confirmed yet),
--            d = heard from the referred (2) or the referrer (1), h = when last heard (realm time) }
--   c      [key] = { n = name, a = their own invites, b = their level 2 count, ts, d = heard from them (1), h }
--
-- Protocol (prefix "TapCatFvr"; every field checked; older versions read only their own letters and skip these):
--  party, raid or instance group only, needs no opt-in (two players in one group):
--   F1;1;<referrer Name-Realm>;<acct>;<at>          I named that player as the one who invited me (at that time)
--   F2;1;<referred Name-Realm>;<time>;<acct>;<ctoks> I am that player and I agree (both save it, with the realm time);
--                                                    ctoks: the accounts above me, hashed, so nobody above can be
--                                                    invited by anyone below (no loops, alts included)
--   F3;1;<tok>;<d1>;<d2>;<names>;<ctoks>             family hello: tok = my account id hashed with my name (only
--                                                    family, who know the account id, can tell it is me); my invites,
--                                                    my level 2 count, the names and hashed accounts above me. Only
--                                                    when family is in the group; to anyone else just the tok.
--   F4;1;<asker Name-Realm>;<why>                    I can't be the one who invited you: "loop" or "full"
--  the leaderboard's routes (hidden channel, guild, group), only with the leaderboard opt-in (Share my cat's progress):
--   F5;<referrer>;<referred>;<time>                 a link (time 0: named, not confirmed yet, only from the referred)
--   F6;<Name-Realm>;<d1>;<d2>;<time>                that player's counts
-- Limits like the leaderboard's: a few messages a minute from each sender, a few new entries an hour from each, a
-- send budget, and a bounded store per realm (MAX_LINKS, MAX_COUNTS; when full the entry heard longest ago makes
-- room, second-hand news first, never your own family's). notes/referrals/design.md has the numbers and what can't
-- be stopped.
local ADDON, TCF = ...
local floor, min, max, random = math.floor, math.min, math.max, math.random

TCF.REF = {
  GRANT_MINUTES = 30,        -- the one-time TapCoins: this many minutes of the player's TapCoin income
  GRANT_FLOOR = 500,         -- never less (a new player)
  GRANT_CAP = 10000,         -- never more
  PAY_PER_DAY = 3,           -- new invites a day that pay the one who invited and start counting (more wait a day)
  PAY_MAX = 25,              -- invites that ever pay the one who invited (more are family, with no TapCoins)
  XP_BONUS = 0.10,           -- more cat XP from tapping while grouped with family
  L1 = 0.01,                 -- the Cat family bonus for each invite of yours that counts
  L2 = 0.0025,               -- for each of their invites
  L3 = 0.0005,               -- for each of theirs
  DEEP_CAP = 0.03,           -- levels 2 and 3 together at most
  BONUS_CAP = 0.10,          -- the whole bonus at most
  L2_PER_MAX = 10,           -- one invite of yours counts at most this many invites of theirs
  L3_PER_MAX = 60,           -- and at most this many at level 3
  UPLINE = 5,                -- levels shown above you
  ACH = { { id = "ref_first", goal = 1, coins = 100, name = "First Invite" }, { id = "ref_five", goal = 5, coins = 500, name = "Five Invites" } },
  TITLE = "Head of the Family", TITLE_AT = 10,
  INCOME_HOURS = 6,          -- the income meter keeps this many hours of play
  INCOME_MIN_MINUTES = 20,   -- and needs this many minutes before it counts (the floor until then)
  INCOME_MINUTE_CAP = 2000,  -- one minute adds at most this many TapCoins to the meter (a big one-off reward)
  MAX_DOWN = 500,            -- invites kept on this account
  MAX_LINKS = 2000,          -- links kept per realm (no expiry; full: the one heard longest ago makes room)
  MAX_COUNTS = 2000,         -- counts kept per realm
  MIN_TS = 1793491200,       -- 1 November 2026: no Cat family before it, so older times are made up
  ASK_GAP = 20,              -- seconds between our F1 while the one we named is in the group
  NO_ANSWER = 6,             -- asks without an answer before the view says they may need the newest TapCat
  HELLO_GAP = 20,            -- and between family hellos (F3), at least
  HELLO_AGAIN = 300,         -- a family hello again this often while grouped with addon users
  SEND_GAP = 3, SEND_BUDGET = 20, SEND_WINDOW = 600,   -- the tree's own messages (F5, F6)
  RELAY_GAP = 600, RELAY_JITTER = 120, RELAY_BATCH = 3, FIRST_DELAY = 60,
  READ_BUDGET = 300, SENDER_MSGS = 30, SENDER_WINDOW = 600, SENDER_ADDS = 30, SENDER_ADD_WINDOW = 3600,
  SKEW = 600,
}
local REF = TCF.REF
local PREFIX = "TapCatFvr"
local VER = "1"
local STEPS = "Ask a friend to install TapCat and type /reload. They open Cat family and type your name. Then group up once."
TCF.REF_STEPS = STEPS
TCF.REF_TITLES = { { title = REF.TITLE, how = string.format("Have %d invites that count in your Cat family.", REF.TITLE_AT) } }

local function isSecret(v) return TCF.IsSecret and TCF.IsSecret(v) end
local function plain(v) return type(v) == "string" and not isSecret(v) end
local function now() return GetTime and GetTime() or 0 end
local function serverNow() return TCF.LeaderboardServerNow and TCF.LeaderboardServerNow() or floor(time and time() or 0) end
local function keyOf(full) return TCF.DevFullKey and TCF.DevFullKey(full) or nil end
local function optedIn() return TCF.db and TCF.db.ui and TCF.db.ui.shareDev and true or false end
local function numStr(n) return string.format("%.0f", n) end
-- the realm day (pay days)
local function today() return floor(serverNow() / 86400) end

-- a short hash (8 hex digits) of a string: account ids travel hashed, so a stranger can't tie characters together
local function hash(s)
  local h1, h2 = 5381, 7
  for i = 1, #s do
    local b = s:byte(i)
    h1 = (h1 * 33 + b) % 65521
    h2 = (h2 * 131 + b + h1) % 65519
  end
  return string.format("%04x%04x", h1, h2)
end
-- the account id hashed with a character's key (the family hello's tok)
local function tokOf(acct, key) return (plain(acct) and plain(key)) and hash(acct .. ":" .. key) or nil end
-- an account id hashed on its own (the accounts above you, ctoks)
local function ctokOf(acct) return plain(acct) and hash("cf:" .. acct) or nil end
TCF.RefTok, TCF.RefCtok = tokOf, ctokOf

---------------------------------------------------------------- saved data
local function ref()
  local db = TCF.db
  if not db then return nil end
  local r = db.ref
  if type(r) ~= "table" then r = {}; db.ref = r end
  if type(r.acct) ~= "string" or not r.acct:find("^%x%x%x%x%x%x%x%x$") then r.acct = string.format("%04x%04x", random(0, 0xFFFF), random(0, 0xFFFF)) end
  if r.up ~= nil and (type(r.up) ~= "table" or type(r.up.k) ~= "string" or type(r.up.n) ~= "string") then r.up = nil end
  if type(r.down) ~= "table" then r.down = {} end
  if type(r.own) ~= "table" then r.own = {} end
  if type(r.card) ~= "table" then r.card = {} end
  return r
end
TCF.RefData = ref

local function myRealm() return TCF.LeaderboardRealm and TCF.LeaderboardRealm() or nil end

-- the tree passed on by others, per realm
local function store(create)
  local sv = TapCatForeverDB
  if type(sv) ~= "table" then return nil end
  local realm = myRealm()
  if not realm then return nil end
  local all = rawget(sv, "catFamily")
  if type(all) ~= "table" then
    if not create then return nil end
    all = {}; rawset(sv, "catFamily", all)
  end
  local rk = realm:lower()
  local s = all[rk]
  if type(s) ~= "table" then
    if not create then return nil end
    s = {}; all[rk] = s
  end
  if type(s.l) ~= "table" then s.l = {} end
  if type(s.c) ~= "table" then s.c = {} end
  return s
end
TCF.RefStore = store

---------------------------------------------------------------- names
-- what a player typed, tidied: spaces trimmed and single, "Name" or "Name-Realm"; nil when it can't be a name
local function cleanName(s)
  if not plain(s) then return nil end
  s = s:gsub("^%s+", ""):gsub("%s+$", ""):gsub("%s+", " ")
  if s == "" or #s > 80 then return nil end
  local n, r = s:match("^([^%-]+)%-(.*)$")
  if not n then n = s end
  n = n:gsub("%s+$", "")
  if r then r = r:gsub("%s", ""); if r == "" then r = nil end end
  if #n < 2 or #n > 48 or not n:find("^[%a\128-\255 ]+$") then return nil end
  if r and (#r > 48 or not r:find("^[^%s%c;|:,%-]+$")) then return nil end
  -- a capital first letter, as the game writes names
  n = n:gsub("^%l", string.upper):gsub(" (%l)", function(c) return " " .. c:upper() end)
  return r and (n .. "-" .. r) or n
end
TCF.RefCleanName = cleanName

-- "Name-Realm" as it travels (your own realm when none is given)
local function fullOf(s)
  local c = cleanName(s)
  if not c then return nil end
  if c:find("-", 1, true) then return c end
  local realm = myRealm()
  return realm and (c .. "-" .. realm) or nil
end
local function validName(s) return TCF.LeaderboardValidName and TCF.LeaderboardValidName(s) or false end
-- "Name" for players on your realm
local function shortName(full) return TCF.LeaderboardDisplayName and plain(full) and TCF.LeaderboardDisplayName(full) or tostring(full or "?") end
TCF.RefShortName = shortName

-- your own name and key: the name the game puts on your messages once known (Party.lua), else UnitName's
local function myName()
  local ss = TCF.SelfSender
  if plain(ss) and ss ~= "" then return ss end
  return TCF.SelfName and TCF.SelfName() or nil
end
local function myKey() local n = myName(); return n and keyOf(n) or nil end

-- this account's own characters: every character in the save, the ones that shared on the leaderboard, and the
-- names this account learned as its own
local function ownKeys()
  local out = {}
  local sv = TapCatForeverDB
  local chars = type(sv) == "table" and rawget(sv, "chars")
  for k in pairs(type(chars) == "table" and chars or {}) do
    if type(k) == "string" then
      local n, r = k:match("^([^%-]+)%-(.*)$")
      local kk = keyOf((n or k) .. ((r and r ~= "") and ("-" .. r) or ""))
      if kk then out[kk] = true end
    end
  end
  local ui = TCF.db and TCF.db.ui
  for k in pairs(ui and type(ui.lbShared) == "table" and ui.lbShared or {}) do if type(k) == "string" then out[k] = true end end
  local r = ref()
  for k in pairs(r and r.own or {}) do if type(k) == "string" then out[k] = true end end
  local mk = myKey()
  if mk then out[mk] = true end
  return out
end
TCF.RefOwnKeys = ownKeys

local function isOwn(k) return k ~= nil and ownKeys()[k] == true end

-- a list of hashed accounts from a message ("a1b2c3d4,..."): at most 4, nil when there are none
local function parseToks(s)
  if not plain(s) or s == "" then return nil end
  local out = {}
  for x in s:gmatch("[^,]+") do
    if not x:find("^%x%x%x%x%x%x%x%x$") then return nil end
    if #out < 4 then out[#out + 1] = x end
  end
  return #out > 0 and out or nil
end
-- the accounts above this one, hashed (the one who invited us first): what our invites get in F2 and F3
local function upToks()
  local r = ref()
  local up = r and r.up
  if not (up and (up.ts or 0) > 0) then return "" end
  local out = {}
  local c = ctokOf(up.acct)
  if c then out[1] = c end
  for _, x in ipairs(type(up.ctoks) == "table" and up.ctoks or {}) do
    if #out < 4 and plain(x) and x:find("^%x%x%x%x%x%x%x%x$") then out[#out + 1] = x end
  end
  return table.concat(out, ",")
end
-- is this account id above us (the one who invited us, or one of the accounts above them)?
local function acctAbove(acct)
  local r = ref()
  local up = r and r.up
  if not (up and (up.ts or 0) > 0 and plain(acct)) then return false end
  if up.acct == acct then return true end
  local c = ctokOf(acct)
  for _, x in ipairs(type(up.ctoks) == "table" and up.ctoks or {}) do if x == c then return true end end
  return false
end

---------------------------------------------------------------- the tree
local storeVer = 0       -- goes up whenever the tree changes (RefInvites keeps its waiting list until then)
-- 1 or 2: heard from one of the two (the referrer, the referred); 0: passed on
local function srcOf(l)
  local d = type(l) == "table" and l.d
  if d == true then return 1 end
  return tonumber(d) or 0
end

-- the confirmed parent of key k in the passed-on tree, or nil
local function linkParent(s, k)
  local l = s and s.l[k]
  if type(l) == "table" and (l.ts or 0) > 0 then return keyOf(l.r), l.r end
end

-- is key k anywhere below this account (an invite of yours, or below one)?
local function belowMe(k)
  local r = ref()
  if not r or not k then return false end
  if r.down[k] then return true end
  local s = store(false)
  local own = ownKeys()
  local cur = k
  for _ = 1, 12 do
    local p = linkParent(s, cur)
    if not p then return false end
    if own[p] or r.down[p] then return true end
    cur = p
  end
  return false
end

-- the names above you: { { n = name, level = 1 }, ... } up to REF.UPLINE (1 = the one who invited you). Above the
-- one who invited you: what they said in their family hello first, then the passed-on tree.
function TCF:RefUpline()
  local r = ref()
  local out = {}
  if not r or not r.up then return out end
  out[1] = { n = r.up.n, k = r.up.k, confirmed = (r.up.ts or 0) > 0, ts = r.up.ts }
  if not out[1].confirmed then return out end
  local s = store(false)
  local chain = type(r.up.chain) == "table" and r.up.chain or {}
  local seen = { [r.up.k] = true }
  local cur = r.up.k
  local fromChain = #chain > 0
  for i = 2, REF.UPLINE do
    local pk, pn
    if fromChain then
      pn = chain[i - 1]
      pk = pn and keyOf(pn)
    else
      pk, pn = linkParent(s, cur)
    end
    if not pk or seen[pk] then break end
    seen[pk] = true
    out[i] = { n = pn, k = pk, confirmed = true }
    cur = pk
  end
  return out
end

-- a direct invite's counts: c1 (their own invites) and c2 (their level 2), each bounded. Only what they said about
-- themselves: their family hello in a group (e.c1, e.c2 at e.cts) or their own F6 on the routes (d set), the newer.
local function inviteCounts(s, k, e)
  local c1, c2, at = tonumber(e.c1) or 0, tonumber(e.c2) or 0, tonumber(e.cts) or 0
  local rep = s and s.c[k]
  if type(rep) == "table" and srcOf(rep) >= 1 and (tonumber(rep.ts) or 0) > at then
    c1, c2 = tonumber(rep.a) or 0, tonumber(rep.b) or 0
  end
  return min(REF.L2_PER_MAX, max(0, floor(c1))), min(REF.L3_PER_MAX, max(0, floor(c2)))
end

-- does this invite count yet (confirmed, and its pay day has come)?
local function counts(e, day)
  return type(e) == "table" and (e.ts or 0) > 0 and (type(e.pd) ~= "number" or e.pd <= day)
end

-- your family's numbers: d1 (invites that count), all (every confirmed invite), d2, d3 (levels 2 and 3), the bonus
-- and its parts. Kept for a few seconds (every paid tap asks); fresh = true counts again now.
local countsCache, countsAt = nil, -1e9
local function invalidate() countsCache, countsAt = nil, -1e9 end
TCF.RefInvalidate = invalidate
function TCF:RefCounts(fresh)
  local t = now()
  if not fresh and countsCache and t - countsAt < 5 then return countsCache end
  local c = self:RefCountsNow()
  countsCache, countsAt = c, t
  return c
end
function TCF:RefCountsNow()
  local r = ref()
  local out = { d1 = 0, all = 0, soon = 0, d2 = 0, d3 = 0, b1 = 0, b2 = 0, b3 = 0, deep = 0, bonus = 0, raw = 0 }
  if not r then return out end
  local s = store(false)
  local day = today()
  for k, e in pairs(r.down) do
    if type(e) == "table" and (e.ts or 0) > 0 then
      out.all = out.all + 1
      if counts(e, day) then
        out.d1 = out.d1 + 1
        local c1, c2 = inviteCounts(s, k, e)
        out.d2, out.d3 = out.d2 + c1, out.d3 + c2
      else
        out.soon = out.soon + 1
      end
    end
  end
  out.b1, out.b2, out.b3 = out.d1 * REF.L1, out.d2 * REF.L2, out.d3 * REF.L3
  out.deep = min(REF.DEEP_CAP, out.b2 + out.b3)
  out.deepCapped = out.b2 + out.b3 > REF.DEEP_CAP + 1e-12
  out.raw = out.b1 + out.deep
  out.bonus = min(REF.BONUS_CAP, out.raw)
  return out
end

-- each tap's TapCoins are worth this much more (1 + the Cat family bonus)
function TCF:RefCoinMult()
  local ok, c = pcall(self.RefCounts, self)
  return 1 + (ok and c.bonus or 0)
end

-- your invites, newest first: { { n, k, ts, confirmed, waiting, later } }; waiting ones are players who named you and
-- haven't grouped with you yet (heard through the tree); later = days until a confirmed one counts
local waitCache, waitVer, waitMine = nil, -1, nil
function TCF:RefInvites()
  local r = ref()
  local out = {}
  if not r then return out end
  local day = today()
  for k, e in pairs(r.down) do
    if type(e) == "table" then
      local later = (e.ts or 0) > 0 and type(e.pd) == "number" and e.pd > day and (e.pd - day) or nil
      out[#out + 1] = { n = e.n, k = k, ts = e.ts or 0, confirmed = (e.ts or 0) > 0, later = later }
    end
  end
  -- the waiting ones from the tree (a walk over the store: kept until the tree changes)
  local mk = myKey()
  if waitVer ~= storeVer or waitMine ~= mk or not waitCache then
    waitCache, waitVer, waitMine = {}, storeVer, mk
    local s = store(false)
    local mine = ownKeys()
    for k, l in pairs(s and s.l or {}) do
      if type(l) == "table" and mine[keyOf(l.r) or ""] then waitCache[#waitCache + 1] = { n = l.n, k = k } end
    end
  end
  for _, w in ipairs(waitCache) do
    if not r.down[w.k] then out[#out + 1] = { n = w.n, k = w.k, ts = 0, confirmed = false, waiting = true } end
  end
  table.sort(out, function(a, b)
    if a.confirmed ~= b.confirmed then return a.confirmed end
    if a.ts ~= b.ts then return a.ts > b.ts end
    return tostring(a.n) < tostring(b.n)
  end)
  return out
end

---------------------------------------------------------------- income and the one-time TapCoins
-- the meter: TapCoins earned per minute of play, kept in 10-minute buckets for REF.INCOME_HOURS
local function meter()
  local r = ref()
  if not r then return nil end
  local m = r.inc
  if type(m) ~= "table" or type(m.b) ~= "table" then m = { b = {}, cur = 0, mins = 0 }; r.inc = m end
  return m
end
local function meterTick()
  local m = meter()
  if not m then return end
  local earned = tonumber(TCF.db.coinsEarned) or 0
  if type(m.last) ~= "number" or earned < m.last then m.last = earned; return end
  local d = min(REF.INCOME_MINUTE_CAP, max(0, earned - m.last))
  m.last = earned
  m.cur, m.mins = (tonumber(m.cur) or 0) + d, (tonumber(m.mins) or 0) + 1
  if m.mins >= 10 then
    table.insert(m.b, 1, m.cur)
    while #m.b > REF.INCOME_HOURS * 6 do table.remove(m.b) end
    m.cur, m.mins = 0, 0
  end
end
TCF.RefMeterTick = meterTick

-- TapCoins an hour, as measured while you play (nil until enough play was measured)
function TCF:RefIncome()
  local m = meter()
  if not m then return nil end
  local sum, mins = tonumber(m.cur) or 0, tonumber(m.mins) or 0
  for _, v in ipairs(m.b) do sum, mins = sum + (tonumber(v) or 0), mins + 10 end
  if mins < REF.INCOME_MIN_MINUTES then return nil end
  return sum * 60 / mins
end

-- the one-time TapCoins for a confirmed invite: about GRANT_MINUTES of your income, floor and cap
function TCF:RefGrantAmount()
  local inc = self:RefIncome() or 0
  local n = floor(inc * REF.GRANT_MINUTES / 60 + 0.5)
  return max(REF.GRANT_FLOOR, min(REF.GRANT_CAP, n))
end

local function grant(self, kind, name)
  local n = self:RefGrantAmount()
  self:AddCoins(n)
  local r = ref()
  r.card[#r.card + 1] = { kind = kind, n = name, coins = n }
  while #r.card > 6 do table.remove(r.card, 1) end
  local who = shortName(name)
  local line = kind == "up" and string.format("%s invited you to the Cat family. You both get a bonus: +%s TapCoins.", who, TCF.Commas(n))
    or string.format("You invited %s to the Cat family. You both get a bonus: +%s TapCoins.", who, TCF.Commas(n))
  self:Notice(line, "show")
  if self.PlaySound then self:PlaySound("ach") end
  if self.cat and self.cat.Celebrate then self.cat:Celebrate("Cat family", 1, 0.75, 0.35, "+" .. TCF.Commas(n) .. " TapCoins") end
  if self.RefCardCheck then self:RefCardCheck() end
  return n
end

-- the first realm day from `day` with a free pay slot (PAY_PER_DAY invites a day)
local function slotDay(r, day)
  local used = {}
  for _, e in pairs(r.down) do
    if type(e) == "table" and type(e.pd) == "number" then used[e.pd] = (used[e.pd] or 0) + 1 end
  end
  local d = day
  while (used[d] or 0) >= REF.PAY_PER_DAY do d = d + 1 end
  return d
end
-- the one who invited gets TapCoins for at most PAY_MAX invites: 0 after that
local function paidSoFar(r)
  local n = 0
  for _, e in pairs(r.down) do if type(e) == "table" and (tonumber(e.paid) or 0) > 0 then n = n + 1 end end
  return n
end
local function payInvite(self, r, e)
  if e.paid ~= nil then return end
  if paidSoFar(r) >= REF.PAY_MAX then e.paid = 0; return end
  e.paid = grant(self, "down", e.n)
end

-- achievements and the title for invites that count
local function checkRewards(self)
  local c = self:RefCounts(true)
  if self.CheckAchievements then pcall(self.CheckAchievements, self) end
  if c.d1 >= REF.TITLE_AT and self.EarnTitle then self:EarnTitle(REF.TITLE) end
end
TCF.RefCheckRewards = function(self) return checkRewards(self or TCF) end

-- invites whose pay day has come: paid now (once a minute, and at login)
local function payDue(self)
  local r = ref()
  if not r then return end
  local day, any = today(), false
  for _, e in pairs(r.down) do
    if type(e) == "table" and (e.ts or 0) > 0 and type(e.pd) == "number" and e.pd <= day and e.paid == nil then
      payInvite(self, r, e); any = true
    end
  end
  if any then
    invalidate()
    checkRewards(self)
    if self.RefRefreshViews then self:RefRefreshViews() end
  end
end
TCF.RefPayDue = function(self) return payDue(self or TCF) end

do
  for _, a in ipairs(REF.ACH) do
    local def = { id = a.id, name = a.name, stat = "ref:invites", goal = a.goal, coins = a.coins, icon = "Ability_Druid_CatForm",
      desc = a.goal == 1 and "Invite a friend to your Cat family and group up once." or string.format("Have %d invites that count in your Cat family.", a.goal) }
    local dup = false
    for _, x in ipairs(TCF.ACHIEVEMENTS or {}) do if x.id == def.id then dup = true end end
    if TCF.ACHIEVEMENTS and not dup then table.insert(TCF.ACHIEVEMENTS, def) end
  end
  local getStat = TCF.GetStat
  if getStat then
    function TCF:GetStat(stat)
      if stat == "ref:invites" then
        local ok, c = pcall(self.RefCounts, self)
        return ok and c.d1 or 0
      end
      return getStat(self, stat)
    end
  end
end

---------------------------------------------------------------- naming who invited you
-- the waiting or confirmed one who invited this account: up (or nil), confirmed
function TCF:RefInviter()
  local r = ref()
  local up = r and r.up
  return up, up ~= nil and (up.ts or 0) > 0
end

-- text: the name typed in Cat family. Returns ok, and a plain sentence for the player.
function TCF:RefSetInviter(text)
  local r = ref()
  if not r then return false, "Cat family isn't ready yet." end
  local up, confirmed = self:RefInviter()
  if confirmed then return false, string.format("%s is already the one who invited you.", shortName(up.n)) end
  if not plain(text) or text:gsub("%s", "") == "" then return false, "Type the name of the friend who invited you." end
  local c = cleanName(text)
  local full = c and fullOf(c)
  local k = full and keyOf(full)
  if not (k and validName(full)) then return false, "That doesn't look like a character name. Type it as it shows in the game." end
  if k == myKey() then return false, "That's you. Type the name of the friend who invited you." end
  if isOwn(k) then return false, "That's one of your own characters. Type the name of a friend." end
  if belowMe(k) then return false, string.format("%s is in your Cat family already, below you, so they can't be the one who invited you.", shortName(full)) end
  -- (typed without a realm: a player of that name from another realm in your group is offered, never taken by itself)
  r.up = { n = full, k = k, at = serverNow(), bare = not c:find("-", 1, true) or nil }
  -- groups we are in now get the news at once
  self.refAskNow = true
  if self.RefRefreshViews then self:RefRefreshViews() end
  return true, string.format("Saved. Group up with %s once, both with TapCat running, and you both get a bonus.", shortName(full))
end

-- forget a name that wasn't confirmed yet (a typo); a confirmed one stays
function TCF:RefClearInviter()
  local r = ref()
  local up, confirmed = self:RefInviter()
  if not up or confirmed then return false end
  r.up = nil
  self.refCand, self.refNoAnswer = nil, nil
  if self.RefRefreshViews then self:RefRefreshViews() end
  return true
end

-- named without a realm, and a player of that name from another realm is in the group: "That's them" takes them
function TCF:RefPickCandidate()
  local r = ref()
  local up, confirmed = self:RefInviter()
  local cand = self.refCand
  if not up or confirmed or not (plain(cand) and validName(cand)) then return false end
  local k = keyOf(cand)
  if not k or isOwn(k) or belowMe(k) then return false end
  up.n, up.k, up.bare, up.why = cand, k, nil, nil
  self.refCand, self.refAskNow = nil, true
  if self.RefRefreshViews then self:RefRefreshViews() end
  return true
end

---------------------------------------------------------------- group messages
local function inGroup()
  if not IsInGroup then return false end
  local ok, g = pcall(IsInGroup)
  return ok and g and not isSecret(g) and true or false
end
local function groupChat()
  local home = LE_PARTY_CATEGORY_HOME and IsInGroup and IsInGroup(LE_PARTY_CATEGORY_HOME)
  local inst = LE_PARTY_CATEGORY_INSTANCE and IsInGroup and IsInGroup(LE_PARTY_CATEGORY_INSTANCE)
  if inst and not home then return "INSTANCE_CHAT" end
  if IsInRaid and IsInRaid() then return "RAID" end
  return "PARTY"
end
local function sendGroup(text)
  if not inGroup() or #text > 250 then return false end
  if InCombatLockdown and InCombatLockdown() then return false end
  return TCF.DevSendRaw and TCF.DevSendRaw(text, groupChat()) or false
end

-- party members with the addon running (Party.lua), each with its key
local function members()
  local out = {}
  local ok, list = pcall(TCF.PartyMembers, TCF)
  for _, m in ipairs(ok and list or {}) do
    if type(m) == "table" and not m.fake then
      local k = keyOf(plain(m.sender) and m.sender or m.name)
      if k then out[#out + 1] = { m = m, k = k } end
    end
  end
  return out
end

local familyAlt = {}     -- key -> true: a family member's other character (their account id matched, F3)
local senderLog = {}     -- key -> GetTimes (party messages read from them)
local function senderOk(sk, t)
  local l = senderLog[sk]
  if not l then l = {}; senderLog[sk] = l end
  local j = 0
  for i = 1, #l do if t - l[i] < 60 then j = j + 1; l[j] = l[i] end end
  for i = #l, j + 1, -1 do l[i] = nil end
  if j >= 20 then return false end
  l[j + 1] = t
  return true
end

-- is key k family: the one who invited you, an invite of yours, or one of their other characters
local function isFamily(k)
  local r = ref()
  if not r or not k then return false end
  if r.up and (r.up.ts or 0) > 0 and r.up.k == k then return true end
  local e = r.down[k]
  if type(e) == "table" and (e.ts or 0) > 0 then return true end
  return familyAlt[k] == true
end
TCF.RefIsFamily = isFamily

local fakeOnline = false   -- test mode: a family member in the group
-- family members in your group right now (their addon running): { member, ... }
function TCF:RefFamilyOnline()
  local out = {}
  for _, e in ipairs(members()) do if isFamily(e.k) then out[#out + 1] = e.m end end
  return out
end
function TCF:RefXPMult()
  if fakeOnline and self:TestModeOn() then return 1 + REF.XP_BONUS end
  local ok, list = pcall(self.RefFamilyOnline, self)
  return (ok and #list > 0) and (1 + REF.XP_BONUS) or 1
end

local function baseOf(k) return type(k) == "string" and k:match("^[^%-]+") or nil end

local lastAsk, asks, lastHello, helloSent = -1e9, 0, -1e9, 0
local memberCount = 0
local helloAt

local function upChainText()
  local r = ref()
  local names = {}
  if r.up and (r.up.ts or 0) > 0 then
    names[1] = fullOf(r.up.n)
    for i, u in ipairs(TCF:RefUpline()) do if i >= 2 and i <= 4 and u.n then names[#names + 1] = fullOf(u.n) end end
  end
  local out, len = {}, 0
  for _, n in ipairs(names) do
    if n and validName(n) and len + #n + 1 <= 150 then out[#out + 1] = n; len = len + #n + 1 end
  end
  return table.concat(out, ",")
end

-- full: family is in the group (counts, the names and accounts above us); otherwise only the tok, so a family
-- member's other character can know us and a stranger learns nothing
local function sendHello(t, full)
  local r = ref()
  local tok = tokOf(r.acct, myKey())
  if not tok then return false end
  local text
  if full then
    local c = TCF:RefCounts()
    text = string.format("F3;%s;%s;%d;%d;%s;%s", VER, tok, min(9999, c.d1), min(99999, c.d2), upChainText(), upToks())
  else
    text = string.format("F3;%s;%s;;;;", VER, tok)
  end
  if sendGroup(text) then lastHello, helloSent = t, helloSent + 1; return true end
  return false
end

local function hasFamily()
  local r = ref()
  if not r then return false end
  if r.up and (r.up.ts or 0) > 0 then return true end
  for _, e in pairs(r.down) do if type(e) == "table" and (e.ts or 0) > 0 then return true end end
  return false
end

-- once a second: ask the one we named (F1) while they are in the group, and say hello to family (F3)
local function groupTick(t)
  if not inGroup() then memberCount, helloAt = 0, nil; TCF.refCand = nil; return end
  local r = ref()
  local list = members()
  -- the one we named is here: ask (every ASK_GAP; slower after a while, in case their addon is too old to answer)
  local up = r.up
  if up and (up.ts or 0) == 0 then
    local here, cand
    for _, e in ipairs(list) do
      if e.k == up.k then here = e
      elseif up.bare and baseOf(e.k) == baseOf(up.k) then cand = e end
    end
    -- (named without a realm: someone of that name from another realm is only offered, Cat family asks "is it them?")
    local cn = (not here and cand) and fullOf(plain(cand.m.sender) and cand.m.sender or cand.m.name or "") or nil
    if TCF.refCand ~= cn then TCF.refCand = cn; if TCF.RefRefreshViews then TCF:RefRefreshViews() end end
    if TCF.refAskNow then TCF.refAskNow, lastAsk, asks, TCF.refNoAnswer = nil, -1e9, 0, nil end
    local gap = asks < 15 and REF.ASK_GAP or 120
    if here and t - lastAsk >= gap then
      local named = fullOf(plain(here.m.sender) and here.m.sender or here.m.name or "") or fullOf(up.n)
      if named and validName(named) and sendGroup(string.format("F1;%s;%s;%s;%s", VER, named, r.acct, numStr(tonumber(up.at) or 0))) then
        lastAsk, asks = t, asks + 1
        if asks >= REF.NO_ANSWER and not TCF.refNoAnswer and not up.why then
          TCF.refNoAnswer = true
          if TCF.RefRefreshViews then TCF:RefRefreshViews() end
        end
      end
    end
  else
    TCF.refCand = nil
  end
  -- someone new with the addon: a family hello soon (when we have family)
  if #list > memberCount and hasFamily() then helloAt = helloAt or (t + 2 + random() * 2) end
  memberCount = #list
  if #list > 0 and hasFamily() and t - lastHello >= REF.HELLO_AGAIN then helloAt = helloAt or t end
  if helloAt and t >= helloAt and t - lastHello >= REF.HELLO_GAP then
    helloAt = nil
    local full = false
    for _, e in ipairs(list) do if isFamily(e.k) then full = true end end
    sendHello(t, full)
  end
end

local lastAnswer = {}   -- sender key -> GetTime of our last F2 or F4 to them
local function answer(sk, full, e, t)
  if t - (lastAnswer[sk] or -1e9) < 3 then return end
  lastAnswer[sk] = t
  sendGroup(string.format("F2;%s;%s;%s;%s;%s", VER, full, numStr(e.ts), ref().acct, upToks()))
end
local function refuse(sk, full, why, t)
  if t - (lastAnswer[sk] or -1e9) < 30 then return end
  lastAnswer[sk] = t
  sendGroup(string.format("F4;%s;%s;%s", VER, full, why))
end

-- F1 from sk: they named us. Checks, saves, pays (on its pay day) and answers.
local function onAsk(self, sk, sender, text, t)
  local named, acct, at = text:match("^F1;1;([^;|]+);(%x+);(%d+)$")
  if not named then named, acct = text:match("^F1;1;([^;|]+);(%x+)$") end
  if not named or #acct ~= 8 or not validName(named) or (at and #at > 11) then return end
  local mk = myKey()
  if not mk or keyOf(named) ~= mk then return end            -- not about us
  if isOwn(sk) then return end                                 -- (one of our own characters: can't happen online)
  local r = ref()
  if acct == r.acct then return end                            -- our own account id: a copy
  local full = fullOf(sender)
  if not (full and validName(full)) then return end
  local e = r.down[sk]
  if e then answer(sk, full, e, t); return end                 -- asked again (a reload): the same answer
  -- the same account under another name (their other character): the first one stands
  for _, x in pairs(r.down) do if type(x) == "table" and x.acct == acct then answer(sk, full, x, t); return end end
  local up = r.up
  -- we named each other: the one who named first is the invite (a tie: the name that sorts first)
  if up and (up.ts or 0) == 0 and up.k == sk then
    local mine, theirs = tonumber(up.at) or 0, tonumber(at) or 1e18
    if mine < theirs or (mine == theirs and mk < sk) then return end   -- we named first: they agree on their side
    r.up = nil
    self.refCand, self.refNoAnswer = nil, nil
    self:Notice(string.format("You and %s named each other. %s named you first, so %s is your invite now.", shortName(full), shortName(full), shortName(full)), "show")
    up = nil
  end
  -- a loop: the one who invited us, anyone above us, or one of their accounts can't be invited by us
  if up and (up.ts or 0) > 0 then
    if up.k == sk or acctAbove(acct) then refuse(sk, full, "loop", t); return end
    for _, u in ipairs(self:RefUpline()) do if u.k == sk then refuse(sk, full, "loop", t); return end end
  end
  local n = 0
  for _ in pairs(r.down) do n = n + 1 end
  if n >= REF.MAX_DOWN then refuse(sk, full, "full", t); return end
  local day = today()
  e = { n = full, ts = serverNow(), acct = acct, pd = slotDay(r, day) }
  r.down[sk] = e
  invalidate()
  if e.pd <= day then
    payInvite(self, r, e)
  else
    self:Notice(string.format("You invited %s to the Cat family. You get your bonus for this invite %s.", shortName(full),
      e.pd - day == 1 and "tomorrow" or string.format("in %d days", e.pd - day)), "show")
  end
  checkRewards(self)
  helloAt = t + 1
  if self.RefRefreshViews then self:RefRefreshViews() end
  if self.MarkDirty then self:MarkDirty() end
  answer(sk, full, e, t)
end

-- F2 from sk: the one we named agrees
local function onAgree(self, sk, sender, text, t)
  local who, ts, acct, toks = text:match("^F2;1;([^;|]+);(%d+);(%x+);([%x,]*)$")
  if not who then who, ts, acct = text:match("^F2;1;([^;|]+);(%d+);(%x+)$") end
  if not who or #ts > 11 or #acct ~= 8 or not validName(who) then return end
  local mk = myKey()
  if not mk or keyOf(who) ~= mk then return end
  local r = ref()
  local up = r.up
  if not up or up.k ~= sk or (up.ts or 0) > 0 then return end
  if r.down[sk] or acct == r.acct then return end              -- (we invited them: no loops)
  -- their account is one of our invites' (their other character): no loops
  for _, x in pairs(r.down) do
    if type(x) == "table" and x.acct == acct then
      if up.why ~= "loop" then up.why = "loop"; if self.RefRefreshViews then self:RefRefreshViews() end end
      return
    end
  end
  local st = serverNow()
  ts = tonumber(ts)
  if not ts or ts < REF.MIN_TS or ts > st + REF.SKEW then ts = st end
  up.ts, up.acct, up.why = ts, acct, nil
  up.ctoks = parseToks(toks)
  local full = fullOf(sender)
  if full and validName(full) then up.n = full end
  up.bare = nil
  self.refCand, self.refNoAnswer = nil, nil
  up.paid = grant(self, "up", up.n)
  helloAt = t + 1
  if self.RefRefreshViews then self:RefRefreshViews() end
  if self.MarkDirty then self:MarkDirty() end
end

-- F3 from sk: a family hello (their account as a tok, counts, who is above them)
local function onHello(self, sk, sender, text, t)
  local tok, d1, d2, chain, toks = text:match("^F3;1;(%x+);(%d*);(%d*);([^;|]*);([%x,]*)$")
  if not tok or #tok ~= 8 or #d1 > 4 or #d2 > 5 or #chain > 200 then return end
  local r = ref()
  local st = serverNow()
  local hasCounts = d1 ~= "" and d2 ~= ""
  local learned = false
  local up = r.up
  if up and (up.ts or 0) > 0 and (up.k == sk or tokOf(up.acct, sk) == tok) then
    if up.k ~= sk and not familyAlt[sk] then familyAlt[sk] = true; learned = true end
    if hasCounts then
      local names = {}
      for n in chain:gmatch("[^,]+") do
        if #names < 4 and validName(n) and keyOf(n) ~= myKey() then names[#names + 1] = n end
      end
      up.chain = names
      up.ctoks = parseToks(toks)
    end
  end
  for k, e in pairs(r.down) do
    if type(e) == "table" and (e.ts or 0) > 0 and (k == sk or tokOf(e.acct, sk) == tok) then
      if k ~= sk and not familyAlt[sk] then familyAlt[sk] = true; learned = true end
      if hasCounts then e.c1, e.c2, e.cts = tonumber(d1), tonumber(d2), st; invalidate() end
    end
  end
  -- family we didn't know by this name: our full hello soon
  if learned then helloAt = helloAt or (t + 1) end
end

-- F4 from sk: the one we named can't be the one who invited us
local function onRefuse(self, sk, sender, text, t)
  local who, why = text:match("^F4;1;([^;|]+);(%a+)$")
  if not who or not validName(who) or (why ~= "loop" and why ~= "full") then return end
  local mk = myKey()
  if not mk or keyOf(who) ~= mk then return end
  local r = ref()
  local up = r.up
  if not up or up.k ~= sk or (up.ts or 0) > 0 or up.why == why then return end
  up.why = why
  self.refNoAnswer = nil
  if self.RefRefreshViews then self:RefRefreshViews() end
end

local function onGroupMessage(self, text, chan, sender)
  if chan ~= "PARTY" and chan ~= "RAID" and chan ~= "INSTANCE_CHAT" then return end
  local sk = keyOf(sender)
  if not sk then return end
  if (TCF.PartyIsMe and TCF.PartyIsMe(sender)) or sk == myKey() then return end   -- our own coming back
  if #text > 255 then return end
  local t = now()
  if not senderOk(sk, t) then return end
  local kind = text:sub(1, 3)
  if kind == "F1;" then onAsk(self, sk, sender, text, t)
  elseif kind == "F2;" then onAgree(self, sk, sender, text, t)
  elseif kind == "F3;" then onHello(self, sk, sender, text, t)
  elseif kind == "F4;" then onRefuse(self, sk, sender, text, t) end
end

---------------------------------------------------------------- the tree, passed on (opt-in)
local queue, sentAt, lastSend, relayAt = {}, {}, -1e9, nil
local heard = {}         -- link or count id -> GetTime heard on our routes (not passed on again soon)
local readAt, readLog, addLog = {}, {}, {}
local dirty = false

local function linkText(l, k)
  local text = "F5;" .. l.r .. ";" .. l.n .. ";" .. numStr(l.ts or 0)
  return #text <= 250 and text or nil
end
local function countText(c)
  local text = string.format("F6;%s;%d;%d;%s", c.n, min(9999, c.a or 0), min(99999, c.b or 0), numStr(c.ts or 0))
  return #text <= 250 and text or nil
end

local function enqueue(text, id)
  if not text or #queue >= 16 then return false end
  for _, q in ipairs(queue) do if q.text == text then return false end end
  queue[#queue + 1] = { text = text, id = id, at = now() }
  return true
end

local function within(list, t, window)
  local j = 0
  for i = 1, #list do if t - list[i] < window then j = j + 1; list[j] = list[i] end end
  for i = #list, j + 1, -1 do list[i] = nil end
  return j
end

local function pump(t)
  if #queue == 0 then return end
  if not optedIn() then wipe(queue); return end
  if t - lastSend < REF.SEND_GAP then return end
  if within(sentAt, t, REF.SEND_WINDOW) >= REF.SEND_BUDGET then return end
  if InCombatLockdown and InCombatLockdown() then return end
  local routes = TCF.LeaderboardRoutes and TCF.LeaderboardRoutes() or {}
  if #routes == 0 or not TCF.DevSendRaw then return end
  local item = table.remove(queue, 1)
  if item.id and heard[item.id] and heard[item.id] >= item.at then return end   -- someone else passed it on meanwhile
  lastSend = t
  local okAny = false
  for _, rt in ipairs(routes) do if TCF.DevSendRaw(item.text, rt[1], rt[2]) then okAny = true end end
  if okAny then sentAt[#sentAt + 1] = t; if item.id then heard[item.id] = t end end
end

-- our own links and counts, then a few others the routes haven't heard lately
local function relay(t)
  local r = ref()
  local s = store(true)
  if not (r and s) then return 0 end
  local me = fullOf(myName() or "")
  if not (me and validName(me)) then return 0 end
  local n = 0
  local mk = keyOf(me)
  if r.up and validName(fullOf(r.up.n) or "") then
    if enqueue(linkText({ r = fullOf(r.up.n), n = me, ts = (r.up.ts or 0) }), "l:" .. mk) then n = n + 1 end
  end
  local downs = {}
  for k, e in pairs(r.down) do if type(e) == "table" and (e.ts or 0) > 0 and validName(e.n) then downs[#downs + 1] = { k = k, e = e } end end
  table.sort(downs, function(a, b) return (a.e.ts or 0) > (b.e.ts or 0) end)
  for i = 1, min(4, #downs) do
    local d = downs[i]
    if enqueue(linkText({ r = me, n = d.e.n, ts = d.e.ts }), "l:" .. d.k) then n = n + 1 end
  end
  local c = TCF:RefCounts()
  if c.d1 > 0 or (r.up and (r.up.ts or 0) > 0) then
    if enqueue(countText({ n = me, a = c.d1, b = c.d2, ts = serverNow() }), "c:" .. mk) then n = n + 1 end
  end
  -- others: random confirmed links and counts not heard on the routes in the last RELAY_GAP
  local pool = {}
  for k, l in pairs(s.l) do
    if type(l) == "table" and (l.ts or 0) > 0 and not (heard["l:" .. k] and t - heard["l:" .. k] < REF.RELAY_GAP) then pool[#pool + 1] = { "l", k } end
  end
  for k, cc in pairs(s.c) do
    if type(cc) == "table" and k ~= mk and not (heard["c:" .. k] and t - heard["c:" .. k] < REF.RELAY_GAP) then pool[#pool + 1] = { "c", k } end
  end
  for _ = 1, min(REF.RELAY_BATCH, #pool) do
    local i = random(#pool)
    local p = table.remove(pool, i)
    local text = p[1] == "l" and linkText(s.l[p[2]]) or countText(s.c[p[2]])
    if enqueue(text, p[1] .. ":" .. p[2]) then n = n + 1 end
  end
  return n
end

-- entries in a store's table, counted once and then kept up to date (2,000 entries: not counted per message)
local counts_ = setmetatable({}, { __mode = "k" })
local function count(t)
  local n = counts_[t]
  if not n then n = 0; for _ in pairs(t) do n = n + 1 end; counts_[t] = n end
  return n
end
local function put(t, k, v)
  local n = count(t)
  if t[k] == nil and v ~= nil then counts_[t] = n + 1 elseif t[k] ~= nil and v == nil then counts_[t] = n - 1 end
  t[k] = v
  storeVer = storeVer + 1
end

-- room in a full table for news heard with src: the entry heard longest ago goes, second-hand ones first (never one
-- heard more directly than the news), and never your own family's (you, your invites, who is above you, and the
-- players who named you). Returns true when room was made.
local function makeRoom(t, isLink, src)
  local r = ref()
  local keep = ownKeys()
  for k in pairs(r and r.down or {}) do keep[k] = true end
  for _, u in ipairs(TCF:RefUpline()) do if u.k then keep[u.k] = true end end
  local best, bs, bh
  for k, v in pairs(t) do
    local mine = keep[k] or type(v) ~= "table"
    if not mine and isLink and (v.ts or 0) == 0 then mine = keep[keyOf(v.r) or ""] == true end
    if not mine then
      local s_, h = srcOf(v), tonumber(v.h) or 0
      if not best or s_ < bs or (s_ == bs and h < bh) then best, bs, bh = k, s_, h end
    end
  end
  if not best or bs > src then return false end
  put(t, best, nil)
  return true
end

-- one link into the store. src: heard from the referred (2), the referrer (1), passed on (0). Returns true when it
-- changed. The referred has the last word; the referrer beats passed-on news; between equals the first one stays.
local function mergeLink(s, rn, nn, ts, src, st)
  if src == true then src = 1 elseif not src then src = 0 end
  local k, rk = keyOf(nn), keyOf(rn)
  if not k or not rk or k == rk then return false end
  if ts ~= 0 and (ts < REF.MIN_TS or ts > st + REF.SKEW) then return false end
  local cur = s.l[k]
  if type(cur) == "table" then
    local cs = srcOf(cur)
    local same = keyOf(cur.r) == rk
    if ts == 0 then
      -- a named-not-confirmed link: only the referred says it, and it never replaces a confirmed one
      if (cur.ts or 0) > 0 then return false end
      if same and cs >= 2 then cur.h = st; return false end
      put(s.l, k, { r = rn, n = nn, ts = 0, d = 2, h = st })
      return true
    end
    if same then
      local changed = false
      cur.h = st
      if (cur.ts or 0) == 0 then cur.ts = ts; changed = true
      elseif ts < cur.ts and src >= cs then cur.ts = ts; changed = true end   -- the first confirmation stands
      if src > cs then cur.d = src; changed = true end
      if changed then storeVer = storeVer + 1 end
      return changed
    end
    -- another referrer for the same player
    if (cur.ts or 0) == 0 then
      if src < 1 then return false end         -- a waiting claim goes only for news from one of the two
    elseif src <= cs then
      return false
    end
    put(s.l, k, { r = rn, n = nn, ts = ts, d = src > 0 and src or nil, h = st })
    return true
  end
  if count(s.l) >= REF.MAX_LINKS and not makeRoom(s.l, true, src) then return false end
  put(s.l, k, { r = rn, n = nn, ts = ts, d = src > 0 and src or nil, h = st })
  return true
end
TCF.RefMergeLink = mergeLink

-- a player's counts into the store. direct: heard from that player (never replaced by passed-on news)
local function mergeCount(s, n, a, b, ts, direct, st)
  local k = keyOf(n)
  if not k or ts < REF.MIN_TS or ts > st + REF.SKEW then return false end
  local src = direct and 1 or 0
  local cur = s.c[k]
  if type(cur) == "table" then
    local cs = srcOf(cur)
    if src < cs or (src == cs and (cur.ts or 0) >= ts) then return false end
  elseif count(s.c) >= REF.MAX_COUNTS and not makeRoom(s.c, false, src) then
    return false
  end
  put(s.c, k, { n = n, a = a, b = b, ts = ts, d = src > 0 and src or nil, h = st })
  return true
end
TCF.RefMergeCount = mergeCount

local ROUTE_OK = { CHANNEL = true, PARTY = true, RAID = true, INSTANCE_CHAT = true, GUILD = true }
local DBG = { heard = 0, kept = 0, drop = {} }
TCF.RefDebug = DBG
local function drop(why) DBG.drop[why] = (DBG.drop[why] or 0) + 1 end

-- a new entry from someone who isn't the player it is about: SENDER_ADDS an hour from each sender
local function addOk(sk, t)
  local a = addLog[sk]
  if not a then a = {}; addLog[sk] = a end
  return within(a, t, REF.SENDER_ADD_WINDOW) < REF.SENDER_ADDS
end
local function added(sk, t) local a = addLog[sk]; a[#a + 1] = t end

local function onTreeMessage(self, text, chan, sender, chanName)
  local kind = text:sub(1, 3)
  DBG.heard = DBG.heard + 1
  if not optedIn() then return drop("optout") end
  if not ROUTE_OK[chan] then return drop("route") end
  if chan == "CHANNEL" and plain(chanName) and chanName ~= "" and not chanName:lower():find("tapcatfvrshare", 1, true) then return drop("channel") end
  local sk = keyOf(sender)
  if not sk then return drop("nokey") end
  if sk == myKey() or (TCF.PartyIsMe and TCF.PartyIsMe(sender)) then return drop("own") end
  if #text > 255 then return drop("parse") end
  local t = now()
  -- every reader's budget, and each sender's
  if within(readAt, t, 60) >= REF.READ_BUDGET then return drop("read") end
  readAt[#readAt + 1] = t
  local l = readLog[sk]
  if not l then l = {}; readLog[sk] = l end
  if within(l, t, REF.SENDER_WINDOW) >= REF.SENDER_MSGS then return drop("sender") end
  l[#l + 1] = t
  local s = store(true)
  if not s then return drop("store") end
  local st = serverNow()
  local r = ref()
  if kind == "F5;" then
    local rn, nn, ts = text:match("^F5;([^;|]+);([^;|]+);(%d+)$")
    if not rn or #ts > 11 or not validName(rn) or not validName(nn) then return drop("parse") end
    ts = tonumber(ts)
    local k, rk = keyOf(nn), keyOf(rn)
    local src = (k == sk) and 2 or ((rk == sk) and 1 or 0)
    if ts == 0 and src ~= 2 then return drop("claim") end      -- a named-not-confirmed link only from the referred
    heard["l:" .. (k or "")] = t
    -- (each player's own link is one entry; anything else new counts toward the sender's adds)
    local isNew = s.l[k] == nil
    if isNew and src < 2 and not addOk(sk, t) then return drop("adds") end
    if mergeLink(s, rn, nn, ts, src, st) then
      dirty = true; DBG.kept = DBG.kept + 1
      if isNew and src < 2 then added(sk, t) end
    end
  else
    local n, a, b, ts = text:match("^F6;([^;|]+);(%d+);(%d+);(%d+)$")
    if not n or #a > 4 or #b > 5 or #ts > 11 or not validName(n) then return drop("parse") end
    local k = keyOf(n)
    heard["c:" .. (k or "")] = t
    local direct = k == sk
    local isNew = s.c[k] == nil
    if isNew and not direct and not addOk(sk, t) then return drop("adds") end
    if mergeCount(s, n, tonumber(a), tonumber(b), tonumber(ts), direct, st) then
      dirty = true; DBG.kept = DBG.kept + 1
      if isNew and not direct then added(sk, t) end
      -- (only an invite's own counts change our bonus)
      if direct and r and r.down[k] then invalidate() end
    end
  end
end

local function onAddon(prefix, text, chan, sender, chanName)
  if isSecret(prefix) or prefix ~= PREFIX or not plain(text) or not plain(chan) or not plain(sender) then return end
  local kind = text:sub(1, 3)
  if kind == "F1;" or kind == "F2;" or kind == "F3;" or kind == "F4;" then onGroupMessage(TCF, text, chan, sender)
  elseif kind == "F5;" or kind == "F6;" then onTreeMessage(TCF, text, chan, sender, chanName) end
end

-- something in the family changed: counted again, and the open views drawn again (UI_Referrals.lua)
function TCF:RefRefreshViews()
  invalidate()
  dirty = true
  storeVer = storeVer + 1
  if self.RefUIRefresh then pcall(self.RefUIRefresh, self) end
end

-- has the family or the tree changed since the view last looked (the view clears it)
function TCF.RefDirty(clear)
  local d = dirty
  if clear then dirty = false end
  return d
end

---------------------------------------------------------------- the banner's day
-- the player's own day (their computer's clock and time zone), so "until tomorrow" means after their midnight
local function localDay()
  if date then
    local ok, s = pcall(date, "%Y%m%d", serverNow())
    if ok and type(s) == "string" then return s end
  end
  return tostring(today())
end
function TCF:RefBannerShown()
  local r = ref()
  return r ~= nil and r.bannerDay ~= localDay()
end
function TCF:RefBannerDismiss()
  local r = ref()
  if r then r.bannerDay = localDay() end
end

---------------------------------------------------------------- events
-- the per-sender logs of this session, tidied every 10 minutes
local function tidy(t)
  for k, v in pairs(heard) do if t - v > 2 * (REF.RELAY_GAP + REF.RELAY_JITTER) then heard[k] = nil end end
  for _, logT in ipairs({ { readLog, REF.SENDER_WINDOW }, { addLog, REF.SENDER_ADD_WINDOW }, { senderLog, 60 } }) do
    for k, l in pairs(logT[1]) do if within(l, t, logT[2]) == 0 then logT[1][k] = nil end end
  end
  for k, v in pairs(lastAnswer) do if t - v > 60 then lastAnswer[k] = nil end end
end

local ev = CreateFrame("Frame")
for _, e in ipairs({ "CHAT_MSG_ADDON", "PLAYER_LOGIN", "GROUP_ROSTER_UPDATE" }) do pcall(ev.RegisterEvent, ev, e) end
if C_ChatInfo and C_ChatInfo.RegisterAddonMessagePrefix then pcall(C_ChatInfo.RegisterAddonMessagePrefix, PREFIX) end
local groupSize = 0
ev:SetScript("OnEvent", function(_, event, a1, a2, a3, a4, _, _, _, a8)
  if not TCF.db then return end
  if event == "CHAT_MSG_ADDON" then onAddon(a1, a2, a3, a4, a8)
  elseif event == "PLAYER_LOGIN" then
    ref()
    relayAt = now() + REF.FIRST_DELAY + random() * 30
    -- (the title only: the achievements are checked where the game checks them, never as a login side effect)
    pcall(function() if TCF:RefCounts(true).d1 >= REF.TITLE_AT and TCF.EarnTitle then TCF:EarnTitle(REF.TITLE) end end)
  elseif event == "GROUP_ROSTER_UPDATE" then
    local n = 0
    if GetNumGroupMembers then
      local ok, v = pcall(GetNumGroupMembers)
      if ok and type(v) == "number" and not isSecret(v) then n = v end
    end
    if n > groupSize and optedIn() then relayAt = min(relayAt or 1e18, now() + 8 + random() * 8) end
    groupSize = n
  end
end)

local acc, meterAcc, tidyAcc = 0, 0, 0
local payChecked = false
ev:SetScript("OnUpdate", function(_, e)
  acc = acc + e
  if acc < 1 then return end
  meterAcc, tidyAcc = meterAcc + acc, tidyAcc + acc
  acc = 0
  if not TCF.db then return end
  local t = now()
  if meterAcc >= 60 or not payChecked then
    if meterAcc >= 60 then meterAcc = meterAcc - 60; pcall(meterTick) end
    payChecked = true
    pcall(payDue, TCF)
  end
  if tidyAcc >= 600 then tidyAcc = 0; pcall(tidy, t) end
  -- this account's own name, once the game tells it (an alt is never a referrer)
  local ss = TCF.SelfSender
  if plain(ss) then local k = keyOf(ss); local r = ref(); if k and not r.own[k] then r.own[k] = true end end
  pcall(groupTick, t)
  if optedIn() then
    if relayAt and t >= relayAt then
      relayAt = t + REF.RELAY_GAP + random() * REF.RELAY_JITTER
      pcall(relay, t)
    end
    pump(t)
  elseif #queue > 0 then wipe(queue) end
end)

---------------------------------------------------------------- test boosts (TestTools.lua, test mode only)
local FAKE = {
  up = { "Whiskerton", "Mittensworth", "Purrcival", "Tabbytha", "Sir Pounce" },
  down = { "Biscuit", "Marmalade", "Pepper Jack", "Noodle", "Clementine", "Waffles" },
}
function TCF:RefTestFamily()
  local r = ref()
  local realm = myRealm() or "Realm"
  local s = store(true)
  local st = serverNow()
  local function f(n) return n .. "-" .. realm end
  r.up = { n = f(FAKE.up[1]), k = keyOf(f(FAKE.up[1])), at = st - 9 * 86400, ts = st - 8 * 86400, acct = "0badcafe" }
  local prev = FAKE.up[1]
  for i = 2, #FAKE.up do
    mergeLink(s, f(FAKE.up[i]), f(prev), st - (8 + i) * 86400, 0, st)
    prev = FAKE.up[i]
  end
  r.up.chain = nil
  for i, n in ipairs(FAKE.down) do
    local full = f(n)
    if i <= 4 then
      r.down[keyOf(full)] = { n = full, ts = st - i * 3 * 86400 - i * 3600, acct = string.format("%08x", 0x1000 + i), c1 = (i == 1 and 3) or (i == 2 and 1) or 0, c2 = (i == 1 and 2) or 0, cts = st, pd = today() - i * 3, paid = 500 }
    else
      -- named you, not grouped with you yet
      put(s.l, keyOf(full), { r = fullOf(myName() or "You") or ("You-" .. realm), n = full, ts = 0, d = 2, h = st })
    end
  end
  dirty = true
  if self.RefRefreshViews then self:RefRefreshViews() end
end

if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  R("Cat family", "reffake", "A family: an upline of 5, 4 invites with their own, 2 waiting", function(self) self:RefTestFamily() end)
  R("Cat family", "refconfirm", "Confirm the waiting invite now", function(self)
    local r = ref()
    if not r.up or (r.up.ts or 0) > 0 then
      local realm = myRealm() or "Realm"
      r.up = { n = "Whiskerton-" .. realm, k = keyOf("Whiskerton-" .. realm), at = serverNow() }
    end
    r.up.ts, r.up.acct, r.up.why = serverNow(), r.up.acct or "0badcafe", nil
    r.up.paid = grant(self, "up", r.up.n)
    if self.RefRefreshViews then self:RefRefreshViews() end
  end)
  R("Cat family", "refinvite", "One more confirmed invite of yours (it pays now, whatever the day)", function(self)
    local r = ref()
    local realm = myRealm() or "Realm"
    local n = 0
    for _ in pairs(r.down) do n = n + 1 end
    local full = "Kitten" .. string.char(65 + (n % 26)) .. string.char(97 + floor(n / 26) % 26) .. "-" .. realm
    local e = { n = full, ts = serverNow(), acct = string.format("%08x", 0x2000 + n), pd = today() }
    r.down[keyOf(full)] = e
    payInvite(self, r, e)
    checkRewards(self)
    if self.RefRefreshViews then self:RefRefreshViews() end
  end)
  R("Cat family", "refonline", "A family member in your group (more XP)", function() fakeOnline = not fakeOnline end)
  R("Cat family", "refreset", "Start the Cat family over", function(self)
    local r = ref()
    r.up, r.down, r.card, r.bannerDay = nil, {}, {}, nil
    local sv = TapCatForeverDB
    if type(sv) == "table" then rawset(sv, "catFamily", nil) end
    fakeOnline = false
    self.refCand, self.refNoAnswer = nil, nil
    if self.RefRefreshViews then self:RefRefreshViews() end
  end)
end

-- test hooks (the harness)
TCF.RefTest = {
  reset = function()
    wipe(queue); wipe(sentAt); wipe(heard); wipe(readAt); wipe(readLog); wipe(addLog); wipe(familyAlt); wipe(senderLog); wipe(lastAnswer)
    lastSend, relayAt, lastAsk, asks, lastHello, helloSent, memberCount, helloAt = -1e9, nil, -1e9, 0, -1e9, 0, 0, nil
    fakeOnline = false
    TCF.refCand, TCF.refNoAnswer = nil, nil
    invalidate()
    storeVer = storeVer + 1
    for k in pairs(counts_) do counts_[k] = nil end
  end,
  state = function() return { queue = queue, asks = asks, helloSent = helloSent, familyAlt = familyAlt, heard = heard, readLog = readLog, addLog = addLog } end,
  relay = relay, pump = pump, setRelayAt = function(t) relayAt = t end, tidy = tidy, payDue = payDue,
  belowMe = belowMe, ownKeys = ownKeys, myKey = myKey, hash = hash,
}

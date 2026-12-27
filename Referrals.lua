-- TapCatForever: the Cat family (invite your friends). A player asks a friend to install TapCat and /reload; the
-- friend opens Cat family (the Leaderboard tab's Cat family button, or the banner at the top of the party games)
-- and types the name of the one who invited them. The next time the two are in a party or raid together with the
-- addon running, the invite is confirmed: both clients online at once proves two different accounts.
--
-- What it gives (every number is in TCF.REF below, so it can be tuned in one place):
--   * Once, when confirmed: TapCoins to both, about 30 minutes of each player's own TapCoin income (measured by
--     this file while the game runs, TCF:RefIncome), never under GRANT_FLOOR or over GRANT_CAP. A small card says so.
--   * More XP together: +10% cat XP from tapping while you are grouped with the one who invited you or anyone you
--     invited (their addon running). Core.lua TCF:Tap asks TCF:RefXPMult.
--   * The Cat family bonus on your OWN TapCoins from tapping (nothing ever moves between players): +1% for each
--     invite you confirmed, +0.25% for each of their invites (level 2), +0.05% for each of theirs (level 3), nothing
--     deeper, at most +10%. Core.lua TCF:Tap asks TCF:RefCoinMult. Level 1 is only what this account confirmed in a
--     group; levels 2 and 3 are counts your invites report, each one bounded (L2_PER_MAX, L3_PER_MAX).
--   * Achievements (First invite, Five invites) and the title Head of the Family for 10 confirmed invites.
--
-- Saved (account-wide, TapCatForeverDB.ref, TCF.db.ref):
--   acct   a random id for this account (8 hex digits): a friend's alt is still family
--   up     { n = name as typed or as the game wrote it, k = key, at = when it was typed, ts = confirmed (realm time),
--            acct = their account id, chain = { the names above them }, paid = TapCoins given }
--   down   [key] = { n = name, ts = confirmed, acct, c1, c2, cts (their counts and when heard), paid }
--   own    [key] = true: this account's own characters (learned as they log in), never a referrer
--   card   the grants still to show on the card (list), bannerDay (the day the banner was put away), inc (the meter)
-- The family tree, passed player to player (TapCatForeverDB.catFamily[realm], no time-based expiry):
--   l      [referred key] = { r = referrer name, n = referred name, ts = confirmed (0: named, not confirmed yet),
--            d = heard from one of the two }
--   c      [key] = { n = name, a = their own confirmed invites, b = their level 2 count, ts, d = heard from them }
--
-- Protocol (prefix "TapCatFvr"; every field checked; older versions read only their own letters and skip these):
--  party, raid or instance group only, needs no opt-in (two players in one group):
--   F1;1;<referrer Name-Realm>;<acct>              I named that player as the one who invited me
--   F2;1;<referred Name-Realm>;<time>;<acct>       I am that player and I agree (both save it, with the realm time)
--   F3;1;<acct>;<d1>;<d2>;<name>,<name>...         family hello: my account, my confirmed invites, my level 2 count,
--                                                   and who is above me (up to 4 names)
--  the leaderboard's routes (hidden channel, guild, group), only with the leaderboard opt-in (Share my cat's progress):
--   F5;<referrer>;<referred>;<time>                a link (time 0: named, not confirmed yet, only from the referred)
--   F6;<Name-Realm>;<d1>;<d2>;<time>               that player's counts
-- Limits like the leaderboard's: a few messages a minute from each sender, a few new links an hour from each, a
-- send budget, and a bounded store per realm (MAX_LINKS, MAX_COUNTS; a full store keeps what it has and drops new
-- second-hand news, so confirmed links stay). notes/referrals/design.md has the numbers and what can't be stopped.
local ADDON, TCF = ...
local floor, min, max, random = math.floor, math.min, math.max, math.random

TCF.REF = {
  GRANT_MINUTES = 30,        -- the one-time TapCoins: this many minutes of the player's TapCoin income
  GRANT_FLOOR = 500,         -- never less (a new player)
  GRANT_CAP = 10000,         -- never more
  XP_BONUS = 0.10,           -- more cat XP from tapping while grouped with family
  L1 = 0.01,                 -- the Cat family bonus for each confirmed invite of yours
  L2 = 0.0025,               -- for each of their invites
  L3 = 0.0005,               -- for each of theirs
  BONUS_CAP = 0.10,          -- the whole bonus at most
  L2_PER_MAX = 40,           -- one invite of yours counts at most this many invites of theirs
  L3_PER_MAX = 400,          -- and at most this many at level 3
  UPLINE = 5,                -- levels shown above you
  ACH = { { id = "ref_first", goal = 1, coins = 100, name = "First Invite" }, { id = "ref_five", goal = 5, coins = 500, name = "Five Invites" } },
  TITLE = "Head of the Family", TITLE_AT = 10,
  INCOME_HOURS = 6,          -- the income meter keeps this many hours of play
  INCOME_MIN_MINUTES = 20,   -- and needs this many minutes before it counts (the floor until then)
  INCOME_MINUTE_CAP = 2000,  -- one minute adds at most this many TapCoins to the meter (a big one-off reward)
  MAX_DOWN = 500,            -- invites kept on this account
  MAX_LINKS = 5000,          -- links kept per realm (no expiry)
  MAX_COUNTS = 5000,         -- counts kept per realm
  ASK_GAP = 20,              -- seconds between our F1 while the one we named is in the group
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
TCF.REF_TITLES = { { title = REF.TITLE, how = string.format("Have %d confirmed invites in your Cat family.", REF.TITLE_AT) } }

local function isSecret(v) return TCF.IsSecret and TCF.IsSecret(v) end
local function plain(v) return type(v) == "string" and not isSecret(v) end
local function now() return GetTime and GetTime() or 0 end
local function serverNow() return TCF.LeaderboardServerNow and TCF.LeaderboardServerNow() or floor(time and time() or 0) end
local function keyOf(full) return TCF.DevFullKey and TCF.DevFullKey(full) or nil end
local function optedIn() return TCF.db and TCF.db.ui and TCF.db.ui.shareDev and true or false end
local function numStr(n) return string.format("%.0f", n) end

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

---------------------------------------------------------------- the tree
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

-- the names above you: { { n = name, level = 1 }, ... } up to REF.UPLINE (1 = the one who invited you)
function TCF:RefUpline()
  local r = ref()
  local out = {}
  if not r or not r.up then return out end
  out[1] = { n = r.up.n, k = r.up.k, confirmed = (r.up.ts or 0) > 0, ts = r.up.ts }
  local s = store(false)
  local chain = type(r.up.chain) == "table" and r.up.chain or {}
  local seen = { [r.up.k] = true }
  local cur = r.up.k
  for i = 2, REF.UPLINE do
    local pk, pn = linkParent(s, cur)
    if not pk and chain[i - 1] then pn = chain[i - 1]; pk = keyOf(pn) end
    if not pk or seen[pk] then break end
    seen[pk] = true
    out[i] = { n = pn, k = pk, confirmed = true }
    cur = pk
  end
  return out
end

-- a direct invite's counts: c1 (their own confirmed invites) and c2 (their level 2), each bounded
-- the passed-on tree's confirmed children: parent key -> { child key, ... } (made once per count)
local function childIndex(s)
  local kids = {}
  for ck, l in pairs(s and s.l or {}) do
    if type(l) == "table" and (l.ts or 0) > 0 then
      local pk = keyOf(l.r)
      if pk then local t = kids[pk]; if not t then t = {}; kids[pk] = t end; t[#t + 1] = ck end
    end
  end
  return kids
end

-- a direct invite's counts: c1 (their own confirmed invites) and c2 (their level 2), each bounded. The most of what
-- they said themselves (F3 in a group), what the tree passed on says they said (F6), and the links the tree knows.
local function inviteCounts(s, kids, k, e)
  local c1, c2 = tonumber(e.c1) or 0, tonumber(e.c2) or 0
  local rep = s and s.c[k]
  if type(rep) == "table" then c1, c2 = max(c1, tonumber(rep.a) or 0), max(c2, tonumber(rep.b) or 0) end
  local mine = kids[k]
  if mine then
    local grand = 0
    for _, ck in ipairs(mine) do grand = grand + (kids[ck] and #kids[ck] or 0) end
    c1, c2 = max(c1, #mine), max(c2, grand)
  end
  return min(REF.L2_PER_MAX, max(0, floor(c1))), min(REF.L3_PER_MAX, max(0, floor(c2)))
end

-- your family's numbers: d1 (confirmed invites), d2, d3 (levels 2 and 3), the bonus and its parts. Kept for a few
-- seconds (every paid tap asks); fresh = true counts again now.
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
  local out = { d1 = 0, d2 = 0, d3 = 0, b1 = 0, b2 = 0, b3 = 0, bonus = 0 }
  if not r then return out end
  local s = store(false)
  local kids = childIndex(s)
  for k, e in pairs(r.down) do
    if type(e) == "table" and (e.ts or 0) > 0 then
      out.d1 = out.d1 + 1
      local c1, c2 = inviteCounts(s, kids, k, e)
      out.d2, out.d3 = out.d2 + c1, out.d3 + c2
    end
  end
  out.b1, out.b2, out.b3 = out.d1 * REF.L1, out.d2 * REF.L2, out.d3 * REF.L3
  out.raw = out.b1 + out.b2 + out.b3
  out.bonus = min(REF.BONUS_CAP, out.raw)
  return out
end

-- each tap's TapCoins are worth this much more (1 + the Cat family bonus)
function TCF:RefCoinMult()
  local ok, c = pcall(self.RefCounts, self)
  return 1 + (ok and c.bonus or 0)
end

-- your invites, newest first: { { n, k, ts, confirmed, waiting } }; waiting ones are players who named you and
-- haven't grouped with you yet (heard through the tree)
function TCF:RefInvites()
  local r = ref()
  local out = {}
  if not r then return out end
  for k, e in pairs(r.down) do
    if type(e) == "table" then out[#out + 1] = { n = e.n, k = k, ts = e.ts or 0, confirmed = (e.ts or 0) > 0 } end
  end
  local s = store(false)
  local mine = ownKeys()
  if s then
    for k, l in pairs(s.l) do
      if type(l) == "table" and not r.down[k] and mine[keyOf(l.r) or ""] then
        out[#out + 1] = { n = l.n, k = k, ts = 0, confirmed = false, waiting = true }
      end
    end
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

-- achievements and the title for confirmed invites
local function checkRewards(self)
  local c = self:RefCounts()
  if self.CheckAchievements then pcall(self.CheckAchievements, self) end
  if c.d1 >= REF.TITLE_AT and self.EarnTitle then self:EarnTitle(REF.TITLE) end
end
TCF.RefCheckRewards = function(self) return checkRewards(self or TCF) end

do
  for _, a in ipairs(REF.ACH) do
    local def = { id = a.id, name = a.name, stat = "ref:invites", goal = a.goal, coins = a.coins, icon = "Ability_Druid_CatForm",
      desc = a.goal == 1 and "Invite a friend to your Cat family and group up once." or string.format("Have %d confirmed invites in your Cat family.", a.goal) }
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
  -- (typed without a realm: a player of that name on a connected realm counts too, until confirmed)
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

-- the one we named, or (named without a realm) a player of that name from another realm
local function baseOf(k) return type(k) == "string" and k:match("^[^%-]+") or nil end
local function upMatches(up, k)
  return k ~= nil and up ~= nil and (k == up.k or (up.bare and baseOf(k) == baseOf(up.k)))
end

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
    if n and validName(n) and len + #n + 1 <= 170 then out[#out + 1] = n; len = len + #n + 1 end
  end
  return table.concat(out, ",")
end

local function sendHello(t)
  local r = ref()
  local c = TCF:RefCounts()
  local text = string.format("F3;%s;%s;%d;%d;%s", VER, r.acct, min(9999, c.d1), min(99999, c.d2), upChainText())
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
  if not inGroup() then memberCount, helloAt = 0, nil; return end
  local r = ref()
  local list = members()
  -- the one we named is here: ask (every ASK_GAP; slower after a while, in case their addon is too old to answer)
  local up = r.up
  if up and (up.ts or 0) == 0 then
    local here
    for _, e in ipairs(list) do
      if e.k == up.k then here = e elseif not here and upMatches(up, e.k) then here = e end
    end
    if TCF.refAskNow then TCF.refAskNow, lastAsk, asks = nil, -1e9, 0 end
    local gap = asks < 15 and REF.ASK_GAP or 120
    if here and t - lastAsk >= gap then
      local named = fullOf(plain(here.m.sender) and here.m.sender or here.m.name or "") or fullOf(up.n)
      if named and validName(named) and sendGroup(string.format("F1;%s;%s;%s", VER, named, r.acct)) then lastAsk, asks = t, asks + 1 end
    end
  end
  -- someone new with the addon: a family hello soon (when we have family)
  if #list > memberCount and hasFamily() then helloAt = helloAt or (t + 2 + random() * 2) end
  memberCount = #list
  if #list > 0 and hasFamily() and t - lastHello >= REF.HELLO_AGAIN then helloAt = helloAt or t end
  if helloAt and t >= helloAt and t - lastHello >= REF.HELLO_GAP then
    helloAt = nil
    sendHello(t)
  end
end

local lastAnswer = {}   -- sender key -> GetTime of our last F2 to them
local function answer(sk, full, e, t)
  if t - (lastAnswer[sk] or -1e9) < 3 then return end
  lastAnswer[sk] = t
  sendGroup(string.format("F2;%s;%s;%s;%s", VER, full, numStr(e.ts), ref().acct))
end

-- F1 from sk: they named us. Checks, saves, pays once and answers.
local function onAsk(self, sk, sender, text, t)
  local named, acct = text:match("^F1;1;([^;|]+);(%x+)$")
  if not named or #acct ~= 8 or not validName(named) then return end
  local mk = myKey()
  if not mk or keyOf(named) ~= mk then return end            -- not about us
  if isOwn(sk) then return end                                 -- (one of our own characters: can't happen online)
  local r = ref()
  -- a loop: the one who invited us (or anyone above us) can't be invited by us
  for _, u in ipairs(self:RefUpline()) do if u.k == sk then return end end
  local full = fullOf(sender)
  if not (full and validName(full)) then return end
  local e = r.down[sk]
  if not e then
    -- the same account under another name (their other character): the first one stands
    for _, x in pairs(r.down) do if type(x) == "table" and x.acct == acct then e = x end end
    if e then answer(sk, full, e, t); return end
    local n = 0
    for _ in pairs(r.down) do n = n + 1 end
    if n >= REF.MAX_DOWN then return end
    e = { n = full, ts = serverNow(), acct = acct }
    r.down[sk] = e
    invalidate()
    e.paid = grant(self, "down", full)
    checkRewards(self)
    helloAt = t + 1
    if self.RefRefreshViews then self:RefRefreshViews() end
    if self.MarkDirty then self:MarkDirty() end
  end
  answer(sk, full, e, t)
end

-- F2 from sk: the one we named agrees
local function onAgree(self, sk, sender, text, t)
  local who, ts, acct = text:match("^F2;1;([^;|]+);(%d+);(%x+)$")
  if not who or #ts > 11 or #acct ~= 8 or not validName(who) then return end
  local mk = myKey()
  if not mk or keyOf(who) ~= mk then return end
  local r = ref()
  local up = r.up
  if not up or not upMatches(up, sk) or (up.ts or 0) > 0 then return end
  if r.down[sk] then return end                                -- (we invited them: no loops)
  local st = serverNow()
  ts = tonumber(ts)
  if not ts or ts <= 0 or ts > st + REF.SKEW then ts = st end
  up.ts, up.acct = ts, acct
  local full = fullOf(sender)
  if full and validName(full) then up.n = full end
  up.k, up.bare = sk, nil
  up.paid = grant(self, "up", up.n)
  helloAt = t + 1
  if self.RefRefreshViews then self:RefRefreshViews() end
  if self.MarkDirty then self:MarkDirty() end
end

-- F3 from sk: a family hello (counts, who is above them, their account)
local function onHello(self, sk, sender, text, t)
  local acct, d1, d2, chain = text:match("^F3;1;(%x+);(%d+);(%d+);([^;|]*)$")
  if not acct or #acct ~= 8 or #d1 > 4 or #d2 > 5 or #chain > 200 then return end
  local r = ref()
  local st = serverNow()
  local up = r.up
  if up and (up.ts or 0) > 0 and (up.k == sk or up.acct == acct) then
    if up.k ~= sk then familyAlt[sk] = true end
    local names = {}
    for n in chain:gmatch("[^,]+") do
      if #names < 4 and validName(n) and keyOf(n) ~= myKey() then names[#names + 1] = n end
    end
    up.chain = names
  end
  for k, e in pairs(r.down) do
    if type(e) == "table" and (e.ts or 0) > 0 and (k == sk or e.acct == acct) then
      if k ~= sk then familyAlt[sk] = true end
      e.c1, e.c2, e.cts = tonumber(d1), tonumber(d2), st
      invalidate()
    end
  end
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
  elseif kind == "F3;" then onHello(self, sk, sender, text, t) end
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

-- entries in a store's table, counted once and then kept up to date (5,000 entries: not counted per message)
local counts = setmetatable({}, { __mode = "k" })
local function count(t)
  local n = counts[t]
  if not n then n = 0; for _ in pairs(t) do n = n + 1 end; counts[t] = n end
  return n
end
local function put(t, k, v)
  local n = count(t)
  if t[k] == nil and v ~= nil then counts[t] = n + 1 elseif t[k] ~= nil and v == nil then counts[t] = n - 1 end
  t[k] = v
end

-- one link into the store. direct: heard from the referred or the referrer. Returns true when it changed.
local function mergeLink(s, rn, nn, ts, direct, st)
  local k, rk = keyOf(nn), keyOf(rn)
  if not k or not rk or k == rk then return false end
  if ts > st + REF.SKEW then return false end
  local cur = s.l[k]
  if type(cur) == "table" then
    local same = keyOf(cur.r) == rk
    if ts == 0 then
      -- a named-not-confirmed link: only the referred says it, and it never replaces a confirmed one
      if (cur.ts or 0) > 0 or (same and cur.d) then return false end
      put(s.l, k, { r = rn, n = nn, ts = 0, d = true })
      return true
    end
    if same then
      local changed = false
      if (cur.ts or 0) == 0 or ts < cur.ts then cur.ts = ts; changed = true end   -- the first confirmation stands
      if direct and not cur.d then cur.d = true; changed = true end
      return changed
    end
    -- another referrer for the same player: the first confirmed one stands, unless only the new one was heard
    -- from one of the two
    if (cur.ts or 0) > 0 and (cur.d or not direct) and cur.ts <= ts then return false end
    if (cur.ts or 0) > 0 and cur.d and not direct then return false end
    put(s.l, k, { r = rn, n = nn, ts = ts, d = direct or nil })
    return true
  end
  if count(s.l) >= REF.MAX_LINKS then
    -- full: a link heard from one of the two takes the place of a named-not-confirmed one; nothing else goes
    if not direct then return false end
    local drop
    for kk, l in pairs(s.l) do if type(l) ~= "table" or (l.ts or 0) == 0 then drop = kk; break end end
    if not drop then return false end
    put(s.l, drop, nil)
  end
  put(s.l, k, { r = rn, n = nn, ts = ts, d = direct or nil })
  return true
end
TCF.RefMergeLink = mergeLink

local function mergeCount(s, n, a, b, ts, direct, st)
  local k = keyOf(n)
  if not k or ts <= 0 or ts > st + REF.SKEW then return false end
  local cur = s.c[k]
  if type(cur) == "table" then
    if cur.d and not direct then return false end
    if (cur.ts or 0) >= ts and (cur.d or not direct) then return false end
  elseif count(s.c) >= REF.MAX_COUNTS then
    return false
  end
  put(s.c, k, { n = n, a = a, b = b, ts = ts, d = direct or nil })
  return true
end
TCF.RefMergeCount = mergeCount

local ROUTE_OK = { CHANNEL = true, PARTY = true, RAID = true, INSTANCE_CHAT = true, GUILD = true }
local DBG = { heard = 0, kept = 0, drop = {} }
TCF.RefDebug = DBG
local function drop(why) DBG.drop[why] = (DBG.drop[why] or 0) + 1 end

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
  if kind == "F5;" then
    local rn, nn, ts = text:match("^F5;([^;|]+);([^;|]+);(%d+)$")
    if not rn or #ts > 11 or not validName(rn) or not validName(nn) then return drop("parse") end
    ts = tonumber(ts)
    local k, rk = keyOf(nn), keyOf(rn)
    local direct = (k == sk) or (rk == sk)
    if ts == 0 and k ~= sk then return drop("claim") end      -- a named-not-confirmed link only from the referred
    heard["l:" .. (k or "")] = t
    local isNew = s.l[k] == nil
    if isNew and not direct then
      local a = addLog[sk]
      if not a then a = {}; addLog[sk] = a end
      if within(a, t, REF.SENDER_ADD_WINDOW) >= REF.SENDER_ADDS then return drop("adds") end
    end
    if mergeLink(s, rn, nn, ts, direct, st) then
      dirty = true; DBG.kept = DBG.kept + 1; invalidate()
      if isNew and not direct then local a = addLog[sk]; a[#a + 1] = t end
    end
  else
    local n, a, b, ts = text:match("^F6;([^;|]+);(%d+);(%d+);(%d+)$")
    if not n or #a > 4 or #b > 5 or #ts > 11 or not validName(n) then return drop("parse") end
    local k = keyOf(n)
    heard["c:" .. (k or "")] = t
    if mergeCount(s, n, tonumber(a), tonumber(b), tonumber(ts), k == sk, st) then dirty = true; DBG.kept = DBG.kept + 1; invalidate() end
  end
  if dirty and self.RefRefreshViews then self:RefRefreshViews() end
end

local function onAddon(prefix, text, chan, sender, chanName)
  if isSecret(prefix) or prefix ~= PREFIX or not plain(text) or not plain(chan) or not plain(sender) then return end
  local kind = text:sub(1, 3)
  if kind == "F1;" or kind == "F2;" or kind == "F3;" then onGroupMessage(TCF, text, chan, sender)
  elseif kind == "F5;" or kind == "F6;" then onTreeMessage(TCF, text, chan, sender, chanName) end
end

-- something in the family changed: counted again, and the open views drawn again (UI_Referrals.lua)
function TCF:RefRefreshViews()
  invalidate()
  dirty = true
  if self.RefUIRefresh then pcall(self.RefUIRefresh, self) end
end

function TCF.RefDirty(clear)
  local d = dirty
  if clear then dirty = false end
  return d
end

---------------------------------------------------------------- the banner's day
local function today() return floor(serverNow() / 86400) end
function TCF:RefBannerShown()
  local r = ref()
  return r ~= nil and r.bannerDay ~= today()
end
function TCF:RefBannerDismiss()
  local r = ref()
  if r then r.bannerDay = today() end
end

---------------------------------------------------------------- events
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

local acc, meterAcc = 0, 0
ev:SetScript("OnUpdate", function(_, e)
  acc = acc + e
  if acc < 1 then return end
  meterAcc = meterAcc + acc
  acc = 0
  if not TCF.db then return end
  local t = now()
  if meterAcc >= 60 then meterAcc = meterAcc - 60; pcall(meterTick) end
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
    mergeLink(s, f(FAKE.up[i]), f(prev), st - (8 + i) * 86400, false, st)
    prev = FAKE.up[i]
  end
  r.up.chain = nil
  for i, n in ipairs(FAKE.down) do
    local full = f(n)
    if i <= 4 then
      r.down[keyOf(full)] = { n = full, ts = st - i * 3 * 86400 - i * 3600, acct = string.format("%08x", 0x1000 + i), c1 = (i == 1 and 3) or (i == 2 and 1) or 0, c2 = (i == 1 and 2) or 0, cts = st }
    else
      -- named you, not grouped with you yet
      put(s.l, keyOf(full), { r = fullOf(myName() or "You") or ("You-" .. realm), n = full, ts = 0, d = true })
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
    r.up.ts, r.up.acct = serverNow(), r.up.acct or "0badcafe"
    r.up.paid = grant(self, "up", r.up.n)
    if self.RefRefreshViews then self:RefRefreshViews() end
  end)
  R("Cat family", "refinvite", "One more confirmed invite of yours", function(self)
    local r = ref()
    local realm = myRealm() or "Realm"
    local n = 0
    for _ in pairs(r.down) do n = n + 1 end
    local full = "Kitten" .. string.char(65 + (n % 26)) .. string.char(97 + floor(n / 26) % 26) .. "-" .. realm
    r.down[keyOf(full)] = { n = full, ts = serverNow(), acct = string.format("%08x", 0x2000 + n) }
    r.down[keyOf(full)].paid = grant(self, "down", full)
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
    if self.RefRefreshViews then self:RefRefreshViews() end
  end)
end

-- test hooks (the harness)
TCF.RefTest = {
  reset = function()
    wipe(queue); wipe(sentAt); wipe(heard); wipe(readAt); wipe(readLog); wipe(addLog); wipe(familyAlt); wipe(senderLog); wipe(lastAnswer)
    lastSend, relayAt, lastAsk, asks, lastHello, helloSent, memberCount, helloAt = -1e9, nil, -1e9, 0, -1e9, 0, 0, nil
    fakeOnline = false
    invalidate()
    for k in pairs(counts) do counts[k] = nil end
  end,
  state = function() return { queue = queue, asks = asks, helloSent = helloSent, familyAlt = familyAlt } end,
  relay = relay, pump = pump, setRelayAt = function(t) relayAt = t end,
  belowMe = belowMe, ownKeys = ownKeys, myKey = myKey,
}

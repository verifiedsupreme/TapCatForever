-- TapCatForever: the welcome back card (1.9.1). One card that gathers what happened while you were away:
-- the daily treat, what every cat's professions earned, the garden, what your cat and Pip caught, expeditions that
-- came home, a companion's present, the Ticket Jar, chests, and anything another part adds (auto fishing,
-- the mine's diggers) with one call, TCF:AwayAdd.
--
-- When it shows: the first time you open the TapCatForever window after logging in (5 minutes or more
-- after the game last ran), or after the window has been closed for 2 hours or more while you play.
-- Never on its own at login, never while the welcome tour is up, and never twice for the same stretch:
-- whatever it showed is gone once the window has opened. With nothing to say it doesn't show at all.
--
-- A stretch (db.away, account-wide, so a card not seen yet survives a logout and adds up):
--   from   when the stretch began (the window closed, or the game last ran)
--   due    a login of 5 minutes or more happened in it, so the next opening shows the card
--   rows   [key] = { key, title, icon, order, open, button, parts = { {n, one, many, gold, color}... },
--            lines = { "a plain sentence", ... } }
-- Notices that come up during the login catch-up (a weekly quest, a care package) wait: they join the card
-- when it is due (but a chest's or Prize Tickets' notice is left out: the Chests and Ticket Jar rows count
-- those), or show on screen as usual once the catch-up is over when it isn't.
-- Nothing is counted twice: the Professions, Goods, Chests and Ticket Jar rows come from a before-and-after
-- snapshot, and what another row already says (the Fishing row's chests, the diggers' ore) is taken out
-- of them with TCF:AwayTake (a part's key in TCF:AwayAdd does it for you).
local ADDON, TCF = ...
local floor, max, min = math.floor, math.max, math.min

TCF.AWAY_MIN = 5 * 60          -- a login after this long away makes the card due
TCF.AWAY_LONG = 2 * 3600       -- the window closed this long while playing does too
TCF.AWAY_HEARTBEAT = 15        -- seconds between notes of "the game is running" (db.awaySeen)
TCF.AWAY_MAX_ROWS = { full = 8, compact = 6 }

-- where the parts this file adds sit (lower first); other parts pick their own number in between
-- ((1.9.1 merge) "mine", a place kept for the mine, had no row: the mine's only away row is its diggers', and the mine's
-- own welcome back card stays inside the mine)
TCF.AWAY_ORDER = {
  daily = 10, professions = 20, goods = 22, chests = 24, garden = 26, autofish = 32, minediggers = 37,
  expeditions = 40, party = 45, companion = 50, tickets = 60, news = 90,
}

local function now() return time() end

local function store(self)
  local db = self.db
  if type(db.away) ~= "table" then return nil end
  local a = db.away
  if type(a.rows) ~= "table" then a.rows = {} end
  return a
end

local function newStretch(self, from)
  self.db.away = { from = from or now(), rows = {} }
  return self.db.away
end

-- the window is open: you're watching, so nothing needs saving for later
local function watching(self)
  return self.window and self.window:IsShown() and not self.awayCapture and not self.awayFilling
end

---------------------------------------------------------------- feeding the card
-- TCF:AwayAdd(key, row, what): the one call that puts something on the card.
--   key    one row per key; feeding the same key again adds to that row (amounts are summed)
--   row    { title = "Auto fishing", icon = "Trade_Fishing" (an icon name or a full path), order = 32,
--            open = "professions" (what its button opens: a tab, "bag", "mine" or "companions"),
--            button = "Open" (its label, "Open" by default), lead = "Your diggers brought up " (words before
--            the amounts) }; the first call's fields stay
--   what   a list of parts, each { n = 12, one = "Heroic Cache", many = "Heroic Caches", gold = true (an amount
--          of Trade Gold, written short), color = "ffa335ee", key = ... (what the part is, so the snapshot rows
--          leave it out: see TCF:AwayTake), cat = "MAGE" (with key = "gold": whose gold, default the cat you
--          play) }, or a plain sentence (a string), or a list of both
-- A row whose button says "Claim" keeps it: a later call for the same key with button = "Claim" changes an
-- "Open" into a "Claim" (something is waiting there now).
-- Returns true when it went on the card, false while the window is open (show a notice instead).
function TCF:AwayAdd(key, row, what)
  if not (self.db and key) then return false end
  if watching(self) then return false end
  local a = store(self) or newStretch(self)
  local r = a.rows[key]
  if not r then
    row = row or {}
    r = { key = key, title = row.title or key, icon = row.icon, order = row.order or TCF.AWAY_ORDER[key] or 80,
          open = row.open, button = row.button, lead = row.lead, parts = {}, lines = {} }
    a.rows[key] = r
  elseif row and row.button == "Claim" then
    r.button = "Claim"
  end
  if type(what) == "string" or (type(what) == "table" and (what.n or what.one)) then what = { what } end
  for _, p in ipairs(type(what) == "table" and what or {}) do
    if type(p) == "string" then
      local dup = false
      for _, l in ipairs(r.lines) do if l == p then dup = true end end
      if not dup then r.lines[#r.lines + 1] = p end
    elseif type(p) == "table" and (tonumber(p.n) or 0) > 0 then
      if p.key then self:AwayTake(p.key, p.n, p.cat) end
      local id = p.one or p.many or "?"
      local got
      for _, q in ipairs(r.parts) do if q.one == id then got = q end end
      if got then got.n = got.n + p.n
      else r.parts[#r.parts + 1] = { n = p.n, one = id, many = p.many, gold = p.gold, color = p.color } end
    end
  end
  return true
end

-- TCF:AwayTake(key, n, cat): n of something another row already says, so the rows worked out from the
-- before-and-after snapshot (Professions, Goods, Chests, Ticket Jar) leave it out. TCF:AwayAdd calls it for
-- every part with a key; call it yourself for an amount your row sums up without listing it.
--   key  a material key ("copper": the Goods row), "gold" (Trade Gold: the Professions row; cat = whose,
--        default the cat you play), "chest:strong" (a chest key: the Chests row), "tickets" (Prize Tickets)
--        or "jarcoins" (the TapCoins a full Ticket Jar paid instead: both the Ticket Jar row)
-- Counts only while a snapshot is waiting (the login catch-up, or the window closed); false otherwise.
local function takenNow(self)
  local cap = self.awayCapture
  local snap = cap and cap.snap or self.awaySnap
  if type(snap) ~= "table" then return nil end
  if type(snap.taken) ~= "table" then snap.taken = {} end
  return snap.taken
end
function TCF:AwayTake(key, n, cat)
  n = tonumber(n) or 0
  if not (self.db and key) or n <= 0 or watching(self) then return false end
  local t = takenNow(self)
  if not t then return false end
  if key == "gold" then key = "gold:" .. tostring(cat or self.db.class) end
  t[key] = (t[key] or 0) + n
  return true
end

-- what a row says, in one or two sentences
local function partText(p)
  local word = (p.n == 1 or not p.many) and p.one or p.many
  if p.color then word = "|c" .. p.color .. word .. "|r" end
  if p.gold then return TCF.GoldStr(p.n) .. " " .. word end
  if p.n == 1 and not p.many then return word end
  return TCF.Commas(p.n) .. " " .. word
end
local function andList(list)
  if #list <= 1 then return list[1] or "" end
  return table.concat(list, ", ", 1, #list - 1) .. " and " .. list[#list]
end
function TCF.AwayRowText(r)
  local out = {}
  if #r.parts > 0 then
    local bits = {}
    for _, p in ipairs(r.parts) do bits[#bits + 1] = partText(p) end
    out[#out + 1] = (r.lead or "") .. andList(bits) .. "."
  end
  for _, l in ipairs(r.lines) do out[#out + 1] = l end
  return table.concat(out, " ")
end

---------------------------------------------------------------- what the game had before (snapshots)
local function tradeClasses(self) return TCF.TradeClasses and TCF.TradeClasses(self) or { self.db.class } end

-- withDig: also the mine diggers' tally (MineDiggers.lua), for a stretch while you play: at login the diggers' own
-- login code puts their work on the card, so the login snapshot leaves them out
local function snapshot(self, withDig)
  local snap = { cats = {}, chests = {}, taken = {} }
  if withDig and self.MineDigAwaySnap then
    local ok, d = pcall(self.MineDigAwaySnap, self)
    snap.dig = ok and d or nil
  end
  for _, cl in ipairs(tradeClasses(self)) do
    local s = self:ProfState(cl)
    local mats = {}
    for k, n in pairs(s.mats or {}) do mats[k] = tonumber(n) or 0 end
    snap.cats[cl] = { life = tonumber(s.lifetime) or 0, gold = tonumber(s.gold) or 0, mats = mats }
  end
  for _, cd in ipairs(TCF.CLASSES or {}) do
    local t = {}
    for _, ch in ipairs(TCF.CHESTS or {}) do t[ch.key] = self:ChestsOf(ch.key, cd.key) end
    snap.chests[cd.key] = t
  end
  if self.FaireState then
    local f = self:FaireState()
    snap.tickets = tonumber(f.tickets) or 0
    snap.jarCoins = tonumber(f.stats and f.stats.jarCoins) or 0
  end
  return snap
end

local function className(cl)
  local c = TCF.CLASS_BY_KEY and TCF.CLASS_BY_KEY[cl]
  return c and c.name or tostring(cl)
end

-- the rows for what changed since a snapshot: Trade Gold, goods, chests, Prize Tickets; whatever another
-- row already says (snap.taken, TCF:AwayTake) is left out
local function addSince(self, snap)
  if not snap then return end
  local taken = type(snap.taken) == "table" and snap.taken or {}
  local function take(key, n)
    local t = taken[key]
    if not t or t <= 0 or n <= 0 then return n end
    local d = min(t, n)
    taken[key] = t - d
    return n - d
  end
  -- Trade Gold, every cat
  local total, who = 0, {}
  local goods, goodsN = {}, 0
  for _, cl in ipairs(tradeClasses(self)) do
    local was = snap.cats[cl]
    if was then
      local s = self:ProfState(cl)
      local earned = (tonumber(s.lifetime) or 0) - was.life
      if earned < 1 then earned = (tonumber(s.gold) or 0) - was.gold end
      earned = take("gold:" .. tostring(cl), earned)
      if earned >= 1 then
        total = total + earned
        who[#who + 1] = { cl = cl, n = earned }
      end
      for k, n in pairs(s.mats or {}) do
        local d = (tonumber(n) or 0) - (was.mats[k] or 0)
        if d >= 1 and TCF.MAT_BY_KEY and TCF.MAT_BY_KEY[k] then
          goods[k] = (goods[k] or 0) + floor(d)
        end
      end
    end
  end
  if total >= 1 then
    self:AwayAdd("professions", { title = "Professions", icon = "INV_Misc_Coin_02", open = "professions" },
      { { n = total, one = "Trade Gold", gold = true } })
    -- by cat too: the card names the cat when there is one, and the three best when there are more
    local r = self.db.away.rows.professions
    r.byCat = type(r.byCat) == "table" and r.byCat or {}
    for _, w in ipairs(who) do r.byCat[w.cl] = (r.byCat[w.cl] or 0) + w.n end
  end
  -- goods another row already counts (the mine's diggers, the fishing catch) are left out
  for k, n in pairs(goods) do
    n = take(k, n)
    if n < 1 then goods[k] = nil else goods[k] = n; goodsN = goodsN + 1 end
  end
  if goodsN > 0 then
    local list = {}
    for k, n in pairs(goods) do list[#list + 1] = { k = k, n = n } end
    table.sort(list, function(x, y) if x.n ~= y.n then return x.n > y.n end return x.k < y.k end)
    local parts = {}
    for i = 1, min(4, #list) do
      local m = TCF.MAT_BY_KEY[list[i].k]
      parts[#parts + 1] = { n = list[i].n, one = m.name }
    end
    self:AwayAdd("goods", { title = "Goods", icon = "INV_Misc_Bag_10_Blue", open = "professions" }, parts)
    local r = self.db.away.rows.goods
    r.lead = "Your helpers gathered and made "
    r.more = (r.more or 0) + max(0, #list - 4)
  end
  -- chests, every cat (but not the ones another row names: the Fishing row's)
  local chests = {}
  for _, cd in ipairs(TCF.CLASSES or {}) do
    local was = snap.chests[cd.key] or {}
    for _, ch in ipairs(TCF.CHESTS or {}) do
      local d = self:ChestsOf(ch.key, cd.key) - (was[ch.key] or 0)
      if d > 0 then chests[ch.key] = (chests[ch.key] or 0) + d end
    end
  end
  local parts = {}
  for _, ch in ipairs(TCF.CHESTS or {}) do
    local n = chests[ch.key] and take("chest:" .. ch.key, chests[ch.key]) or 0
    if n > 0 then
      local col = TCF.RARITY[TCF.ChestQuality(ch)]
      parts[#parts + 1] = { n = n, one = ch.name, many = ch.plural or ch.name, color = ch.color or (col and col.hex) }
    end
  end
  if #parts > 0 then
    self:AwayAdd("chests", { title = "Chests", icon = "INV_Box_02", open = "bag", button = "Bag" }, parts)
    self.db.away.rows.chests.lead = "New in your Treasure Bags: "
  end
  -- Prize Tickets (from anywhere: quests, expeditions, bottles), and TapCoins when the Jar was full
  if snap.tickets and self.FaireState then
    local f = self:FaireState()
    local got = take("tickets", (tonumber(f.tickets) or 0) - snap.tickets)
    local coins = take("jarcoins", (tonumber(f.stats and f.stats.jarCoins) or 0) - (snap.jarCoins or 0))
    if got > 0 or coins > 0 then
      local p = {}
      if got > 0 then p[#p + 1] = { n = got, one = "Prize Ticket", many = "Prize Tickets" } end
      if coins > 0 then p[#p + 1] = { n = coins, one = "TapCoin from your full Ticket Jar", many = "TapCoins from your full Ticket Jar" } end
      -- (1.9.1 review) "Prize Tickets", not "Ticket Jar": these are every ticket from anywhere (quests, expeditions,
      -- bottles), far more than the Jar's 30 a day, so the Ticket Booth's Jar would not match
      self:AwayAdd("tickets", { title = "Prize Tickets", icon = "INV_Misc_Ticket_Darkmoon_01", open = "quests" }, p)
      self.db.away.rows.tickets.lead = "You got "
    end
  end
  -- (1.9.1 review) what the mine's diggers dug while you played with the window closed (MineDiggers.lua)
  if snap.dig and self.MineDigAwaySince then self:MineDigAwaySince(snap.dig) end
end

-- rows that come from how things stand now (only on a card that shows anyway)
local function addNow(self)
  -- a present waiting from the companion with your cat
  local c = self.Companion and self:Companion()
  if c and self.CompanionGiftProblem and not self:CompanionGiftProblem(c.key) then
    self:AwayAdd("companion", { title = "Companions", icon = "INV_Box_PetCarrier_01", open = "companions", button = "See" },
      string.format("%s has a present for you.", c.name))
  end
  -- garden plots ready to pick (a cat without the gardener)
  local ripe = self.GardenRipe and self:GardenRipe() or 0
  if ripe > 0 then
    self:AwayAdd("garden", { title = "Garden", icon = "INV_Misc_Herb_07", open = "professions" },
      ripe == 1 and "A garden plot is ready to pick." or string.format("%d garden plots are ready to pick.", ripe))
  end
  -- expeditions home and still to claim (the rows say which came back; this adds the ones to claim now,
  -- unless a row already says so: a row of Repeat trips that went again has nothing to claim)
  local ready = self.ExpeditionsReady and self:ExpeditionsReady() or 0
  local a = store(self)
  local ex = a and a.rows.expeditions
  if ready > 0 and a and not (ex and ex.button == "Claim") then
    self:AwayAdd("expeditions", { title = "Expeditions", icon = "INV_Misc_Map_01", open = "expeditions", button = "Claim" },
      ready == 1 and "A party is home. Claim what it brought back." or string.format("%d parties are home. Claim what they brought back.", ready))
  end
end

---------------------------------------------------------------- login
-- Core.lua's login code calls Begin before the professions catch up and Login (this file's own
-- PLAYER_LOGIN, after every other file's) calls End, so everything that happens in between is counted.
-- TCF.awayReady: End has run (the heartbeat and the expedition timers wait for it, so nothing that
-- happens before the catch-up is counted as now)
function TCF:AwayLoginBegin()
  if not self.db then return end
  local t = now()
  local seen = tonumber(self.db.awaySeen)
  local a = store(self)
  if not a then a = newStretch(self, seen or t) end
  local gap = seen and (t - seen) or 0
  if gap >= TCF.AWAY_MIN then a.due = true end
  a.login = t
  -- the rows already there (an unseen card from before): a stretch with no card logs only what this login added
  local had = {}
  for k, r in pairs(a.rows) do had[k] = TCF.AwayRowText(r) end
  self.awayCapture = { snap = snapshot(self), notices = {}, gap = gap, had = had }
end

-- the kinds of notice the card's own rows already count (Core.lua's AwardChest, FairePouches.lua)
local COUNTED = { chest = true, tickets = true }
-- the rows worked out from the snapshot, and the daily treat: a login with no card says them some other way or not at all
local SNAP_ROWS = { daily = true, professions = true, goods = true, chests = true, tickets = true, news = true }

function TCF:AwayLoginEnd()
  local cap = self.awayCapture
  if not cap then self.awayReady = true; return end
  -- parties that came home while you were away (Repeat ones go again now), still inside the catch-up
  if self.ExpeditionsTick then
    local ok, err = pcall(self.ExpeditionsTick, self, true)
    if not ok and geterrorhandler then geterrorhandler()(err) end
  end
  if self.GroupExpBackCheck then
    local ok, err = pcall(self.GroupExpBackCheck, self, true)
    if not ok and geterrorhandler then geterrorhandler()(err) end
  end
  -- the catch-up is over: from here notices show again and the heartbeat runs, whatever happens below
  self.awayCapture = nil
  self.awayReady = true
  self.db.awaySeen = now()
  local daily = self.awayDailyLine
  self.awayDailyLine = nil
  local ok, err = pcall(addSince, self, cap.snap)
  if not ok and geterrorhandler then geterrorhandler()(err) end
  local a = store(self)
  if a and self:AwayDue() then
    -- notices from the login catch-up go on the card (a chest or Prize Tickets: its own row says it)
    for _, n in ipairs(cap.notices) do
      if not COUNTED[n.kind] then self:AwayAdd("news", { title = "Other news", icon = "INV_Scroll_03" }, n.msg) end
    end
  else
    -- no card for this stretch: the daily treat and the held notices show on screen now
    if daily and a and a.rows.daily then
      a.rows.daily = nil
      if TCF.noticeTap then TCF.noticeTap(daily, "late") end
      if self.ShowNotice then self:ShowNotice(daily, "show") end
    end
    for _, n in ipairs(cap.notices) do
      if TCF.noticeTap then TCF.noticeTap(n.msg, "late") end
      if self.ShowNotice then self:ShowNotice(n.msg, n.how) end
    end
    -- (1.9.1 review) what another part put on the card at this login (the diggers' work, the auto fishing catch, a
    -- party home): without a card it would be gone once the window opens, so it goes in the log (/tcf log)
    if a and self.Print then
      for k, r in pairs(a.rows) do
        if not SNAP_ROWS[k] then
          local text = TCF.AwayRowText(r)
          if text ~= "" and cap.had[k] ~= text then self:Print(text) end
        end
      end
    end
  end
  -- (an empty stretch from a short logout is kept only while the window stays closed)
  local okSnap, snap = pcall(snapshot, self, true)
  self.awaySnap = okSnap and snap or nil
end

-- TCF:Notice during the login catch-up: kept for the card (Core.lua asks). TCF.noticeKind, set by the
-- caller around its notice, says what it is about ("chest", "tickets")
function TCF:AwayHoldNotice(msg, how)
  local cap = self.awayCapture
  if not cap or how == "quiet" then return false end
  cap.notices[#cap.notices + 1] = { msg = msg, how = how, kind = self.noticeKind }
  return true
end

---------------------------------------------------------------- the window
function TCF:AwayWindowClosed()
  if not self.db then return end
  -- a card that waited for another popup and never showed: it shows at the next opening
  local pend = self.awayPending
  self.awayPending = nil
  if pend and not store(self) then pend.due = true; self.db.away = pend end
  if not store(self) then newStretch(self) end
  self.awaySnap = snapshot(self, true)
end

-- the card is due now (the window just opened): true when it has something to show
function TCF:AwayDue()
  local a = self.db and store(self)
  if not a then return false end
  local long = (now() - (tonumber(a.from) or now())) >= TCF.AWAY_LONG
  return (a.due or long) and true or false
end

-- another popup over the window (What's new, the Discord invite): the card waits until it is closed
function TCF:AwayPopupUp()
  return (self.newsPopup and self.newsPopup:IsShown()) or (self.discordWin and self.discordWin:IsShown()) or false
end

local waiter
local function waitForPopups(self, a)
  self.awayPending = a
  if not waiter then
    waiter = CreateFrame("Frame")
    local t = 0
    waiter:SetScript("OnUpdate", function(w, e)
      t = t + e
      if t < 0.25 then return end
      t = 0
      local pend = TCF.awayPending
      if not pend or not (TCF.window and TCF.window:IsShown()) then w:Hide(); return end
      if TCF:AwayPopupUp() then return end
      TCF.awayPending = nil
      w:Hide()
      TCF:ShowWelcomeBack(pend)
    end)
    TCF.awayWaiter = waiter   -- (the test harness drives it)
  end
  waiter:Show()
  return true
end

-- the card gives way to a popup that comes after it (What's new): it comes back once that is closed
function TCF:AwayYield()
  local f = self.welcomeBack
  if not (f and f:IsShown() and f.stretch) then return false end
  local a = f.stretch
  f:Hide()
  return waitForPopups(self, a)
end

-- the window opened: show the card if this stretch is due and has anything in it; the stretch ends here
-- (the card waits while another popup is up; closing the window before it showed keeps it for next time)
function TCF:AwayWindowOpened()
  if not self.db or self.awayCapture then return false end
  if self.awayPending then return false end
  if self.welcome and self.welcome:IsShown() then return false end   -- a new player's tour comes first
  local a = store(self)
  if not a then return false end
  local shown = false
  if self:AwayDue() then
    self.awayFilling = true
    local ok, err = pcall(function()
      if not a.due then addSince(self, self.awaySnap) end   -- a long stretch in play: what changed since the window closed
      addNow(self)
    end)
    self.awayFilling = nil
    if not ok then self.db.away = nil; error(err, 0) end
    a = store(self)
    if a and next(a.rows) then
      if self:AwayPopupUp() then shown = waitForPopups(self, a)
      else shown = self:ShowWelcomeBack(a) end
    end
  end
  self.db.away = nil
  self.awaySnap = nil
  return shown
end

---------------------------------------------------------------- the card
local CARD_W, ROW_H, TOP_H, BOTTOM_H = 430, 44, 64, 46

-- the rows in order, at most n; the last one says how many more there were. (1.9.1 review) When rows are left off,
-- a row with something to claim (its button says Claim) stays and a row that only tells is left off instead
local function byOrder(x, y) if x.order ~= y.order then return x.order < y.order end return tostring(x.key) < tostring(y.key) end
function TCF.AwayDropRow(list)
  for i = #list, 1, -1 do
    if list[i].button ~= "Claim" then return table.remove(list, i), i end
  end
  return table.remove(list), #list + 1
end
function TCF.AwayRows(a, n)
  local list = {}
  for _, r in pairs(a.rows or {}) do list[#list + 1] = r end
  table.sort(list, byOrder)
  local out = {}
  for i = 1, #list do out[i] = list[i] end
  while n and #out > n do TCF.AwayDropRow(out) end
  return out, #list - #out
end

-- "8 hours", "25 minutes", "3 days"
function TCF.AwayDuration(s)
  s = max(0, floor(tonumber(s) or 0))
  if s >= 2 * 86400 then return string.format("%d days", floor(s / 86400)) end
  if s >= 2 * 3600 then return string.format("%d hours", floor(s / 3600)) end
  if s >= 3600 then return "an hour" end
  if s >= 120 then return string.format("%d minutes", floor(s / 60)) end
  return "a moment"
end

-- what one row's detail line says (the split by cat and the goods left out are added here)
function TCF.AwayRowDetail(r)
  local list = {}
  for cl, n in pairs(type(r.byCat) == "table" and r.byCat or {}) do list[#list + 1] = { cl = cl, n = n } end
  if r.byCat then r.lead = #list == 1 and string.format("Your %s cat earned ", className(list[1].cl)) or "Your cats earned " end
  local text = TCF.AwayRowText(r)
  if r.byCat then
    if #list > 1 then
      table.sort(list, function(x, y) if x.n ~= y.n then return x.n > y.n end return x.cl < y.cl end)
      local bits = {}
      for i = 1, min(3, #list) do bits[#bits + 1] = string.format("%s %s", className(list[i].cl), TCF.FormatBig(list[i].n)) end
      if #list > 3 then bits[#bits + 1] = string.format("%d more", #list - 3) end
      text = text .. " |cffaaaaaa" .. andList(bits) .. ".|r"
    end
  end
  if (r.more or 0) > 0 then text = text:gsub("%.$", "") .. string.format(", and %d more kinds.", r.more) end
  return text
end

-- about how many lines a row's detail takes (the game wraps it at the row's width; this sizes the row).
-- At most AWAY_MAX_LINES: a full Fishing row (fish, gold, Mr. Pinchy, bottles, chests, tickets and the
-- TapCoins of a full Jar) needs five, and its last part is said nowhere else.
TCF.AWAY_LINE_CHARS = 44
TCF.AWAY_MAX_LINES = 5
function TCF.AwayDetailLines(text)
  local plain = tostring(text or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("|T.-|t", " ")
  return max(1, min(TCF.AWAY_MAX_LINES, math.ceil(#plain / TCF.AWAY_LINE_CHARS)))
end

-- (1.9.3) abilities (3) and expeditions (4): views of the Adventure tab (UI.lua opens those numbers there)
local TAB = { gear = 1, adventure = 2, abilities = 3, expeditions = 4, professions = 5, appearance = 6, quests = 7 }
function TCF:AwayOpen(what)
  local f = self.welcomeBack
  if f then f:Hide() end
  if what == "bag" then if self.ToggleBag and not (self.bag and self.bag:IsShown()) then self:ToggleBag() end
  elseif what == "mine" then if self.OpenMine then self:OpenMine() end
  elseif what == "companions" then if self.ToggleCompanions and not (self.companionWin and self.companionWin:IsShown()) then self:ToggleCompanions() end
  -- (1.9.3) abilities and expeditions are views of the Adventure tab: their Open helpers open the window there
  elseif what == "partyexp" and self.OpenExpeditions then self:OpenExpeditions("party")
  elseif what == "expeditions" and self.OpenExpeditions then self:OpenExpeditions("solo")
  elseif what == "abilities" and self.OpenAbilities then self:OpenAbilities()
  elseif TAB[what] and self.window and self.window.SelectTab then
    self.window:SelectTab(TAB[what])
  end
  self:PlaySound("click")
end

local function iconPath(icon)
  if type(icon) ~= "string" then return TCF.Icon("INV_Misc_QuestionMark") end
  if icon:find("\\") then return icon end
  return TCF.Icon(icon)
end

local function createCard(win)
  local U = TCF.UI
  local f = CreateFrame("Frame", "TapCatForeverWelcomeBack", win, U.BT)
  f:SetSize(CARD_W, 300)
  if f.SetBackdrop then f:SetBackdrop(U.BACKDROP_DIALOG) end
  if f.SetBackdropBorderColor then f:SetBackdropBorderColor(1, 0.82, 0.2, 1) end
  f:EnableMouse(true)
  f.fill = f:CreateTexture(nil, "BACKGROUND", nil, 1)
  f.fill:SetPoint("TOPLEFT", 11, -12); f.fill:SetPoint("BOTTOMRIGHT", -12, 11)
  f.fill:SetColorTexture(0.06, 0.05, 0.09, 0.97)
  -- the rest of the window dimmed behind it, as with What's new (News.lua)
  local veil = CreateFrame("Frame", nil, win)
  veil:SetPoint("TOPLEFT", win, "TOPLEFT", 4, -4); veil:SetPoint("BOTTOMRIGHT", win, "BOTTOMRIGHT", -4, 4)
  veil.tex = veil:CreateTexture(nil, "BACKGROUND"); veil.tex:SetAllPoints(); veil.tex:SetColorTexture(0, 0, 0, 0.55)
  veil:EnableMouse(true)
  veil:Hide()
  f.veil = veil
  f:SetScript("OnShow", function() veil:Show() end)
  f:SetScript("OnHide", function() veil:Hide() end)
  local close = CreateFrame("Button", nil, f, "UIPanelCloseButton"); close:SetPoint("TOPRIGHT", -4, -4)
  close:SetScript("OnClick", function() f:Hide() end)
  f.title = U.Text(f, "GameFontNormalHuge", "Welcome back"); f.title:SetPoint("TOP", 0, -20)
  f.sub = U.Text(f, "GameFontDisableSmall", ""); f.sub:SetPoint("TOP", f.title, "BOTTOM", 0, -4)
  f.rows = {}
  f.done = U.Button(f, "Close", 100, 24, function() f:Hide() end)
  f.done:SetPoint("BOTTOMRIGHT", -22, 16)
  f.more = U.Text(f, "GameFontDisableSmall", "", "LEFT"); f.more:SetPoint("BOTTOMLEFT", 24, 22)
  f.more:SetWidth(CARD_W - 24 - 22 - 100 - 10)
  f:Hide()
  return f
end

local function rowFrame(f, i)
  local r = f.rows[i]
  if r then return r end
  local U = TCF.UI
  r = CreateFrame("Frame", nil, f)
  r:SetSize(CARD_W - 40, ROW_H - 4)
  r.bg = r:CreateTexture(nil, "BACKGROUND"); r.bg:SetAllPoints(); r.bg:SetColorTexture(1, 1, 1, 0.04)
  -- (1.9.1 review) the icon and the name at the row's top, so a tall row has no empty band over its name
  r.icon = r:CreateTexture(nil, "ARTWORK"); r.icon:SetSize(30, 30); r.icon:SetPoint("TOPLEFT", 5, -5)
  r.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  r.btn = U.Button(r, "Open", 58, 20, function() TCF:AwayOpen(r.open) end)
  r.btn:SetPoint("RIGHT", -5, 0)
  r.name = U.Text(r, "GameFontNormal", "", "LEFT"); r.name:SetPoint("TOPLEFT", r.icon, "TOPRIGHT", 8, 1)
  r.text = U.Text(r, "GameFontHighlightSmall", "", "LEFT"); r.text:SetPoint("TOPLEFT", r.name, "BOTTOMLEFT", 0, -2)
  r.text:SetWidth(CARD_W - 40 - 5 - 30 - 8 - 70)
  if r.text.SetMaxLines then r.text:SetMaxLines(TCF.AWAY_MAX_LINES) end
  if r.text.SetWordWrap then r.text:SetWordWrap(true) end
  f.rows[i] = r
  return r
end

-- the window's own height (the drag-to-resize changes its scale, not this) and the card's room in it
local function windowHeight(win)
  if win.IsCompact and win:IsCompact() and TCF.WIN_COMPACT and TCF.WIN_COMPACT.H then return TCF.WIN_COMPACT.H end
  return win.layoutH or 620
end
TCF.AWAY_CARD_MARGIN = 24        -- kept free above and below the card, in the window's units
TCF.AWAY_CARD_SCALE = { full = 1.15, compact = 1, least = 0.9 }

-- the card's scale: a little bigger in the wide window, smaller when that would not fit (never under least)
function TCF.AwayCardScale(win, h)
  local compact = win.IsCompact and win:IsCompact()
  local S = TCF.AWAY_CARD_SCALE
  local want = compact and S.compact or S.full
  local room = windowHeight(win) - 2 * TCF.AWAY_CARD_MARGIN
  if h * want <= room then return want end
  return max(S.least, room / h)
end

function TCF:FitWelcomeBack()
  local f, win = self.welcomeBack, self.window
  if not f or not win then return end
  f:ClearAllPoints(); f:SetPoint("CENTER", win, "CENTER", 0, 0)
  f.cardScale = TCF.AwayCardScale(win, f.cardH or 300)
  if f.SetScale then f:SetScale(f.cardScale) end
  if f.SetFrameLevel and win.GetFrameLevel then pcall(f.SetFrameLevel, f, (win:GetFrameLevel() or 1) + 120) end
  if f.veil and f.veil.SetFrameLevel and win.GetFrameLevel then pcall(f.veil.SetFrameLevel, f.veil, (win:GetFrameLevel() or 1) + 119) end
end

-- how tall a row is for its words: the name, then one to five lines of detail. (1.9.1 review) Measured on the row's own
-- text where the game can (fs:GetStringHeight), else worked out from its length (TCF.AwayDetailLines)
local function rowHeight(detail, fs)
  local h = fs and fs.GetStringHeight and fs:GetStringHeight()
  if type(h) == "number" and h > 0 then return max(ROW_H, 24 + min(h, TCF.AWAY_MAX_LINES * 12) + 8) end
  return max(ROW_H, 24 + TCF.AwayDetailLines(detail) * 12 + 8)
end

-- puts a stretch on the card (a = db.away); true when it showed
function TCF:ShowWelcomeBack(a)
  if not (a and self.window) then return false end
  local f = self.welcomeBack or createCard(self.window)
  self.welcomeBack = f
  local win = self.window
  local compact = win.IsCompact and win:IsCompact()
  local list = TCF.AwayRows(a, compact and TCF.AWAY_MAX_ROWS.compact or TCF.AWAY_MAX_ROWS.full)
  if #list == 0 then return false end
  local all = TCF.AwayRows(a)
  -- rows off the end while the card is too tall for the window even at its smallest scale
  local details, heights, y = {}, {}, TOP_H + BOTTOM_H
  for i, r in ipairs(list) do
    details[i] = TCF.AwayRowDetail(r)
    local rf = rowFrame(f, i)
    rf.text:SetText(details[i])
    heights[i] = rowHeight(details[i], rf.text)
    y = y + heights[i]
  end
  local room = (windowHeight(win) - 2 * TCF.AWAY_CARD_MARGIN) / TCF.AWAY_CARD_SCALE.least
  while #list > 1 and y > room do
    local _, i = TCF.AwayDropRow(list)
    y = y - heights[i]
    table.remove(details, i); table.remove(heights, i)
  end
  local away = now() - (tonumber(a.from) or now())
  f.sub:SetText(away >= 60 and string.format("You were away for %s. Here is what your cats did.", TCF.AwayDuration(away))
    or "Here is what your cats did.")
  y = TOP_H
  for i, r in ipairs(list) do
    local rf = rowFrame(f, i)
    rf.icon:SetTexture(iconPath(r.icon))
    rf.name:SetText(r.title)
    rf.text:SetText(details[i])
    rf.open = r.open
    rf.btn:SetText(r.button or "Open")
    rf.btn:SetShown(r.open ~= nil)
    rf:SetHeight(heights[i] - 4)
    rf:ClearAllPoints(); rf:SetPoint("TOPLEFT", 20, -y)
    y = y + heights[i]
    rf:Show()
  end
  for i = #list + 1, #f.rows do f.rows[i]:Hide() end
  -- the rows that didn't fit, by name (each has its own place in the window)
  local rest, on = {}, {}
  for _, r in ipairs(list) do on[r] = true end
  for _, r in ipairs(all) do if not on[r] then rest[#rest + 1] = r.title end end
  if #rest > 3 then rest = { rest[1], rest[2], string.format("%d more", #rest - 2) } end
  f.more:SetText(#rest > 0 and ("More: " .. andList(rest) .. ".") or "")
  f.cardH = y + BOTTOM_H
  f:SetHeight(f.cardH)
  f.shownRows = list
  f.stretch = a
  self:FitWelcomeBack()
  f:Show()
  self:PlaySound("click")
  return true
end

---------------------------------------------------------------- hooks
-- the game is running: noted every few seconds, so a login knows how long you were away
do
  local beat = CreateFrame("Frame")
  TCF.awayBeat = beat   -- (the test harness drives it)
  local acc = 0
  beat:SetScript("OnUpdate", function(_, e)
    acc = acc + e
    if acc < TCF.AWAY_HEARTBEAT then return end
    acc = 0
    -- (only once the login catch-up is over: before it, "now" would hide how long you were away)
    if TCF.db and TCF.awayReady and not TCF.awayCapture then TCF.db.awaySeen = now() end
  end)
  local ev = CreateFrame("Frame")
  ev:RegisterEvent("PLAYER_LOGIN")
  pcall(ev.RegisterEvent, ev, "PLAYER_LOGOUT")   -- pcall: the test mock doesn't list this event
  ev:SetScript("OnEvent", function(_, event)
    if not TCF.db then return end
    if event == "PLAYER_LOGIN" then
      -- this file loads after the others, so their login code has run: the catch-up is over
      TCF:AwayLoginEnd()
    elseif event == "PLAYER_LOGOUT" then
      if TCF.awayReady and not TCF.awayCapture then TCF.db.awaySeen = now() end
    end
  end)
end

-- watch the window: a hidden child gets OnShow when it opens and OnHide when it closes
do
  local create = TCF.CreateWindow
  function TCF:CreateWindow(...)
    local r = create(self, ...)
    local win = self.window
    if win and not win.awayWatch then
      win.awayWatch = CreateFrame("Frame", nil, win)
      win.awayWatch:SetScript("OnShow", function() TCF:AwayWindowOpened() end)
      win.awayWatch:SetScript("OnHide", function()
        if TCF.welcomeBack then TCF.welcomeBack:Hide() end
        TCF:AwayWindowClosed()
      end)
    end
    return r
  end
end

---------------------------------------------------------------- test mode boosts (TestTools.lua)
if TCF.RegisterTestBoost then
  local function sample(self)
    self.awayFilling = true
    self:AwayAdd("daily", { title = "Daily treat", icon = "INV_Misc_Food_15" }, { { n = 50, one = "TapCoin", many = "TapCoins" } })
    addNow(self)
    self.awayFilling = nil
  end
  -- the next opening of the window shows the card, as after a login 8 hours later
  TCF.RegisterTestBoost("Welcome back", "awaycard", "Welcome back: the card on the next opening", function(self)
    local a = store(self) or newStretch(self)
    a.from = now() - 8 * 3600
    a.due = true
    sample(self)
    return true
  end)
  TCF.RegisterTestBoost("Welcome back", "awaynow", "Welcome back: show the card now", function(self)
    if not self.window then self:CreateWindow() end
    self.window:Show()
    local a = store(self) or newStretch(self, now() - 8 * 3600)
    a.due = true
    sample(self)
    local ok = self:ShowWelcomeBack(store(self))
    self.db.away = nil
    return ok
  end)
end

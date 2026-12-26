-- TapCatForever: the welcome back card (1.9.1; one small card since 1.9.2). What happened while you were away:
-- the daily treat, what every cat's professions earned, the garden, what your cat and Pip caught, expeditions that
-- came home, a companion's present, the Prize Tickets, chests, and anything another part adds (auto fishing,
-- the mine's diggers) with one call, TCF:AwayAdd.
--
-- (1.9.2) The card is a short title ("Welcome back", how long you were away), a few plain lines that merge the
-- rows (TCF.AwaySummary: "Your cats earned 1.32Qi Trade Gold and 340 goods.", "2 expeditions came home.") and
-- ONE button, Collect: it claims what is safe to claim at once (expeditions home, the party expedition, the
-- diggers' cart, a companion's present, ripe garden plots) and closes the card. Nothing that needs a choice is
-- claimed: a row that says so (row.wait, or a Claim row no collector knows) gets one grey line instead.
-- The X closes it and claims nothing.
--
-- When it shows: the first time you open the TapCatForever window after logging in (5 minutes or more
-- after the game last ran), or after the window has been closed for 2 hours or more while you play.
-- Never on its own at login, never while the welcome tour is up, and never twice for the same stretch:
-- whatever it showed is gone once the window has opened. With nothing to say it doesn't show at all.
--
-- A stretch (db.away, account-wide, so a card not seen yet survives a logout and adds up):
--   from   when the stretch began (the window closed, or the game last ran)
--   due    a login of 5 minutes or more happened in it, so the next opening shows the card
--   rows   [key] = { key, title, icon, order, open, button, wait, parts = { {n, one, many, gold, color, kind}... },
--            lines = { "a plain sentence", ... }, counts = { [what] = n } }
-- Notices that come up during the login catch-up (a weekly quest, a care package) wait: they join the card
-- when it is due (but a chest's or Prize Tickets' notice is left out: the card counts those itself), or show
-- on screen as usual once the catch-up is over when it isn't.
-- Nothing is counted twice: the Professions, Goods, Chests and Prize Tickets rows come from a before-and-after
-- snapshot, and what another row already says (the Fishing row's chests, the diggers' ore) is taken out
-- of them with TCF:AwayTake (a part's key in TCF:AwayAdd does it for you).
local ADDON, TCF = ...
local floor, max, min = math.floor, math.max, math.min

TCF.AWAY_MIN = 5 * 60          -- a login after this long away makes the card due
TCF.AWAY_LONG = 2 * 3600       -- the window closed this long while playing does too
TCF.AWAY_HEARTBEAT = 15        -- seconds between notes of "the game is running" (db.awaySeen)
TCF.AWAY_CARD_LINES = { full = 6, compact = 5 }   -- (1.9.2) the most summary lines on the card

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
--            the amounts), wait = "Claim Foreman's crates wait at Gilly's." (1.9.2: something there needs your
--            choice, so Collect leaves it: the card says this sentence in its grey line) }; the first call's
--            fields stay (a later wait sentence replaces the earlier one)
--   what   a list of parts, each { n = 12, one = "Heroic Cache", many = "Heroic Caches", gold = true (an amount
--          of Trade Gold, written short), color = "ffa335ee", key = ... (what the part is, so the snapshot rows
--          leave it out: see TCF:AwayTake), cat = "MAGE" (with key = "gold": whose gold, default the cat you
--          play), kind = ... (what the part is, for the card's merged lines, without taking it from the snapshot
--          rows; key sets it too) }, or a plain sentence (a string), or a list of both
-- A row whose button says "Claim" keeps it: a later call for the same key with button = "Claim" changes an
-- "Open" into a "Claim" (something is waiting there now). (1.9.2) The card has no buttons per row any more:
-- "Claim" on a row Collect can't claim (TCF.AWAY_COLLECT) puts it in the grey "waits for you" line.
-- Returns true when it went on the card, false while the window is open (show a notice instead).
function TCF:AwayAdd(key, row, what)
  if not (self.db and key) then return false end
  if watching(self) then return false end
  local a = store(self) or newStretch(self)
  local r = a.rows[key]
  if not r then
    row = row or {}
    r = { key = key, title = row.title or key, icon = row.icon, order = row.order or TCF.AWAY_ORDER[key] or 80,
          open = row.open, button = row.button, lead = row.lead, wait = row.wait, parts = {}, lines = {} }
    a.rows[key] = r
  else
    if row and row.button == "Claim" then r.button = "Claim" end
    if row and row.wait then r.wait = row.wait end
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
      else r.parts[#r.parts + 1] = { n = p.n, one = id, many = p.many, gold = p.gold, color = p.color, kind = p.kind or p.key } end
    end
  end
  return true
end

-- (1.9.2) TCF:AwayCount(key, what, n): counts something on a row that is on the card (the card's merged lines
-- read them: the expeditions row counts "home", "again" and "stuck" trips). False when there is no such row.
function TCF:AwayCount(key, what, n)
  local a = self.db and store(self)
  local r = a and a.rows[key]
  if not (r and what) then return false end
  r.counts = type(r.counts) == "table" and r.counts or {}
  r.counts[what] = (r.counts[what] or 0) + (tonumber(n) or 1)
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
    -- (1.9.2) every good, for the card's "and 340 goods"
    local all = 0
    for _, g in ipairs(list) do all = all + g.n end
    r.total = (tonumber(r.total) or 0) + all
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
      parts[#parts + 1] = { n = n, one = ch.name, many = ch.plural or ch.name, color = ch.color or (col and col.hex), kind = "chest:" .. ch.key }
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
      if got > 0 then p[#p + 1] = { n = got, one = "Prize Ticket", many = "Prize Tickets", kind = "tickets" } end
      if coins > 0 then p[#p + 1] = { n = coins, one = "TapCoin from your full Ticket Jar", many = "TapCoins from your full Ticket Jar", kind = "jarcoins" } end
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
    -- (1.9.2) only when the card has something worth saying
    if a and next(a.rows) and #(self:AwaySummary(a)) > 0 then
      if self:AwayPopupUp() then shown = waitForPopups(self, a)
      else shown = self:ShowWelcomeBack(a) end
    end
  end
  self.db.away = nil
  self.awaySnap = nil
  return shown
end

---------------------------------------------------------------- the card
-- (1.9.2) One small card: a title, a few plain lines and one button (Collect). The rows are merged into the
-- lines here (TCF.AwaySummary); what Collect claims is in TCF.AWAY_COLLECT.

-- "8 hours", "25 minutes", "3 days"
function TCF.AwayDuration(s)
  s = max(0, floor(tonumber(s) or 0))
  if s >= 2 * 86400 then return string.format("%d days", floor(s / 86400)) end
  if s >= 2 * 3600 then return string.format("%d hours", floor(s / 3600)) end
  if s >= 3600 then return "an hour" end
  if s >= 120 then return string.format("%d minutes", floor(s / 60)) end
  return "a moment"
end

-- what one row says in full, with the split by cat and the goods left out (the log at a login with no card,
-- and the tests, still read rows this way)
function TCF.AwayRowDetail(r)
  local list = {}
  for cl, n in pairs(type(r.byCat) == "table" and r.byCat or {}) do list[#list + 1] = { cl = cl, n = n } end
  if r.byCat then r.lead = #list == 1 and string.format("Your %s cat earned ", className(list[1].cl)) or "Your cats earned " end
  local text = TCF.AwayRowText(r)
  if r.byCat and #list > 1 then
    table.sort(list, function(x, y) if x.n ~= y.n then return x.n > y.n end return x.cl < y.cl end)
    local bits = {}
    for i = 1, min(3, #list) do bits[#bits + 1] = string.format("%s %s", className(list[i].cl), TCF.FormatBig(list[i].n)) end
    if #list > 3 then bits[#bits + 1] = string.format("%d more", #list - 3) end
    text = text .. " |cffaaaaaa" .. andList(bits) .. ".|r"
  end
  if (r.more or 0) > 0 then text = text:gsub("%.$", "") .. string.format(", and %d more kinds.", r.more) end
  return text
end

-- about how many lines a row's full text takes at the old card's width (the Fishing and diggers' tests keep
-- their rows short with it)
TCF.AWAY_LINE_CHARS = 44
TCF.AWAY_MAX_LINES = 5
function TCF.AwayDetailLines(text)
  local plain = tostring(text or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("|T.-|t", " ")
  return max(1, min(TCF.AWAY_MAX_LINES, math.ceil(#plain / TCF.AWAY_LINE_CHARS)))
end

local function plural(n, one, many)
  if n == 1 then return one end
  return TCF.Commas(n) .. " " .. many
end

-- the cart's goods (MineDiggers.lua keeps them in sv.dig.haul until you take them)
local function cartGoods(self)
  local sv = self.db and self.db.mine
  local d = type(sv) == "table" and type(sv.dig) == "table" and sv.dig
  if not d or type(d.haul) ~= "table" then return 0 end
  local n = 0
  for _, v in pairs(d.haul) do n = n + (tonumber(v) or 0) end
  return floor(n + 0.5)
end

local function ripePlots(self)
  local G = TCF.GardenState
  if not (G and self.ProfUnlocked and self:ProfUnlocked("herbalism")) then return {} end
  local g = G(self)
  local out = {}
  for i = 1, g.n or 0 do
    local p = g.plots and g.plots[i]
    local sd = p and p.seed and TCF.SEED_BY_KEY[p.seed]
    if sd and (p.grown or 0) >= sd[4] then out[#out + 1] = i end
  end
  return out
end

local function giftReady(self)
  local c = self.Companion and self:Companion()
  if c and self.CompanionGiftProblem and not self:CompanionGiftProblem(c.key) then return c end
  return nil
end

local function chestsNow(self)
  local n = 0
  for _, cd in ipairs(TCF.CLASSES or {}) do
    for _, ch in ipairs(TCF.CHESTS or {}) do n = n + (self:ChestsOf(ch.key, cd.key) or 0) end
  end
  return n
end

-- What Collect claims, in this order: only for a row that is on the card, and only what can be claimed now.
-- Each is safe: nothing to choose, nothing lost by claiming it now. take returns a few words for the notice
-- ("2 expeditions"), or nil. Another part can add its own: TCF.AWAY_COLLECT[#TCF.AWAY_COLLECT + 1] = {...}.
TCF.AWAY_COLLECT = {
  { key = "expeditions",
    can = function(self) return (self.ExpeditionsReady and self:ExpeditionsReady() or 0) > 0 end,
    take = function(self)
      local st = self.db.expeditions
      local n, failed, guard = 0, 0, 0
      while guard < 50 do
        guard = guard + 1
        local idx
        for i, ex in ipairs(st and st.active or {}) do if time() >= ex.finish then idx = i; break end end
        if not idx then break end
        local ex = st.active[idx]
        -- (a Repeat trip home before its timer saw it: claimed and sent again, as the timer would)
        local won
        if ex.rep and self.ClaimAndSendAgain then won = select(3, self:ClaimAndSendAgain(idx)) else won = self:ClaimExpedition(idx) end
        if st.active[idx] == ex then break end   -- (it wasn't claimed: no endless loop)
        n = n + 1
        if won == false then failed = failed + 1 end
      end
      if n == 0 then return nil end
      local words = n == 1 and "an expedition" or string.format("%d expeditions", n)
      -- (1.9.2 review) each claim's own line goes to the log, so the notice says when one failed
      if failed > 0 then words = words .. (n == 1 and " (it failed)" or string.format(" (%d failed)", failed)) end
      return words
    end },
  { key = "party",
    can = function(self) return self.GroupExpReady and self:GroupExpReady() or false end,
    take = function(self)
      -- (1.9.2 review) every one home: two characters' parties merged wait in a queue for the slot (AccountCats.lua)
      local n, failed = 0, 0
      while n < 10 and self:GroupExpReady() do
        local won = self:GroupExpClaim()
        if won == nil then break end
        n = n + 1
        if won == false then failed = failed + 1 end
      end
      if n == 0 then return nil end
      local words = n == 1 and "your party expedition" or string.format("%d party expeditions", n)
      if failed > 0 then words = words .. (n == 1 and " (it failed)" or string.format(" (%d failed)", failed)) end
      return words
    end },
  { key = "minediggers",
    can = function(self) return self.MineDigTake and cartGoods(self) > 0 end,
    take = function(self)
      local n = self:MineDigTake()
      return (n or 0) > 0 and string.format("%s from the diggers' cart", plural(floor(n + 0.5), "1 good", "goods")) or nil
    end },
  { key = "companion",
    can = function(self) return giftReady(self) ~= nil end,
    take = function(self)
      local c = giftReady(self)
      local ok, what = self:ClaimCompanionGift(c.key)
      if not ok then return nil end
      local words = string.format(tostring(c.name):find("s$") and "%s' present" or "%s's present", c.name)
      -- (1.9.2 review) what it was (a rare find, herbs): its own line goes to the log
      if type(what) == "string" and what ~= "" then words = words .. " (" .. what .. ")" end
      return words
    end },
  { key = "garden",
    can = function(self) return #ripePlots(self) > 0 end,
    take = function(self)
      local n = 0
      for _, i in ipairs(ripePlots(self)) do if self:PlotClick(i) then n = n + 1 end end
      return n > 0 and (n == 1 and "a garden plot" or string.format("%d garden plots", n)) or nil
    end },
}
local function collectorOf(key)
  for _, c in ipairs(TCF.AWAY_COLLECT) do if c.key == key then return c end end
  return nil
end

-- the collectors with something to claim now, for the rows of stretch a
function TCF:AwayCollectable(a)
  local out = {}
  for _, c in ipairs(TCF.AWAY_COLLECT) do
    if a and a.rows and a.rows[c.key] then
      local ok, yes = pcall(c.can, self, a.rows[c.key])
      if ok and yes then out[#out + 1] = c end
    end
  end
  return out
end

-- what a part is (p.kind). A card from 1.9.1 that was due but not seen yet has parts with no kind: they are
-- known by their words, so its chests and Prize Tickets still show on the 1.9.2 card
local function partKind(p)
  if p.kind then return tostring(p.kind) end
  local one = tostring(p.one or "")
  for _, ch in ipairs(TCF.CHESTS or {}) do if ch.name == one then return "chest:" .. ch.key end end
  if one:find("^Prize Ticket") then return "tickets" end
  if one:find("^TapCoin from your full Ticket Jar") then return "jarcoins" end
  return ""
end

-- the card's lines for stretch a: { { key, icon, text }... } (at most maxLines; the lines about something
-- Collect claims are kept first), and the grey line of what waits for a choice (or nil)
function TCF:AwaySummary(a, maxLines)
  local rows = a and a.rows or {}
  local lines, used = {}, {}
  local function add(key, icon, text, keep)
    if text and text ~= "" then lines[#lines + 1] = { key = key, icon = icon, text = text, keep = keep } end
  end
  -- what every part of the card says about one kind of thing (chests, tickets) or gold
  local gold, chests, chestKinds, tickets, jar = 0, 0, {}, 0, 0
  for k, r in pairs(rows) do
    for _, p in ipairs(r.parts or {}) do
      local kind = partKind(p)
      if p.gold then gold = gold + p.n
      elseif kind:find("^chest:") then
        chests = chests + p.n
        if not chestKinds[kind] then chestKinds[kind] = p; chestKinds[#chestKinds + 1] = kind end
      elseif kind == "tickets" then tickets = tickets + p.n
      elseif kind == "jarcoins" then jar = jar + p.n end
    end
  end
  -- 1. Trade Gold and goods, every cat (the fishing catch's gold too)
  local pr, gd = rows.professions, rows.goods
  local goods = 0
  if gd then
    goods = tonumber(gd.total) or 0
    if goods <= 0 then for _, p in ipairs(gd.parts or {}) do goods = goods + p.n end end
  end
  if gold >= 1 or goods > 0 then
    local cats = 0
    local one
    for cl in pairs(pr and type(pr.byCat) == "table" and pr.byCat or {}) do cats = cats + 1; one = cl end
    local who = cats > 1 and "Your cats" or (cats == 1 and string.format("Your %s cat", className(one))) or "Your cat"
    local bits = {}
    if gold >= 1 then bits[#bits + 1] = TCF.GoldStr(gold) .. " Trade Gold" end
    if goods > 0 then bits[#bits + 1] = plural(floor(goods), "1 good", "goods") end
    add("earned", "INV_Misc_Coin_02", string.format("%s earned %s.", who, andList(bits)))
  end
  -- 2. expeditions home (and Repeat ones that set out again), solo and the party's
  local ex, party = rows.expeditions, rows.party
  if ex or party then
    local c = ex and type(ex.counts) == "table" and ex.counts or {}
    local again = c.again or 0
    local came = (c.home or 0) + again + (c.stuck or 0)
    local ready = self.ExpeditionsReady and self:ExpeditionsReady() or 0
    local n = max(came, ready + again) + (party and 1 or 0)
    local text
    if n > 0 then
      text = n == 1 and "An expedition came home" or string.format("%d expeditions came home", n)
      if again >= n then text = text .. " and set out again."
      elseif again > 0 then text = text .. string.format(", and %d set out again.", again)
      else text = text .. "." end
    elseif ex then
      text = TCF.AwayRowText(ex)
    end
    add("expeditions", "INV_Misc_Map_01", text, true)
    used.expeditions, used.party = true, true
  end
  -- 3. the diggers' cart
  local dig = rows.minediggers
  if dig then
    local n = 0
    for _, p in ipairs(dig.parts or {}) do n = n + p.n end
    add("minediggers", "Trade_Mining", string.format("Your diggers hauled %s to their cart.", plural(n, "1 good", "goods")), true)
  end
  -- 4. chests and Prize Tickets, from everywhere (and the TapCoins a full Ticket Jar paid instead)
  if chests > 0 or tickets > 0 or jar > 0 then
    local bits = {}
    if chests > 0 then
      if #chestKinds == 1 then
        local p = chestKinds[chestKinds[1]]
        local word = (chests == 1 or not p.many) and p.one or p.many
        if p.color then word = "|c" .. p.color .. word .. "|r" end
        bits[#bits + 1] = chests == 1 and ((tostring(p.one):find("^[AEIOU]") and "an " or "a ") .. word) or (TCF.Commas(chests) .. " " .. word)
      else
        bits[#bits + 1] = string.format("%s new chests", TCF.Commas(chests))
      end
    end
    if tickets > 0 then bits[#bits + 1] = plural(tickets, "a Prize Ticket", "Prize Tickets") end
    if jar > 0 then bits[#bits + 1] = plural(jar, "a TapCoin", "TapCoins") .. " from your full Ticket Jar" end
    add("new", chests > 0 and "INV_Box_02" or "INV_Misc_Ticket_Darkmoon_01", "You got " .. andList(bits) .. ".")
  end
  -- 5. a companion's present, the garden
  for _, k in ipairs({ "companion", "garden" }) do
    if rows[k] then add(k, rows[k].icon, TCF.AwayRowText(rows[k]), true) end
  end
  -- 6. the daily treat
  local daily = rows.daily
  if daily then
    local coins = 0
    for _, p in ipairs(daily.parts or {}) do coins = coins + p.n end
    local streak = self.db.daily and tonumber(self.db.daily.streak) or 0
    local text = string.format("Daily treat: +%s TapCoins", TCF.Commas(coins))
    if streak > 0 then text = text .. string.format(" (streak: %d day%s)", streak, streak == 1 and "" or "s") end
    add("daily", daily.icon or "INV_Misc_Food_15", text .. ".")
  end
  -- 7. the fishing catch (its gold, chests and tickets are said above)
  local fish = rows.autofish
  if fish then
    local bits = {}
    for _, p in ipairs(fish.parts or {}) do
      local kind = partKind(p)
      if not (p.gold or kind:find("^chest:") or kind == "tickets" or kind == "jarcoins") then
        local word = (p.n == 1 or not p.many) and p.one or p.many
        bits[#bits + 1] = TCF.Commas(p.n) .. " " .. word
      end
    end
    if #bits > 0 then add("autofish", "Trade_Fishing", (fish.lead or "Your cat caught ") .. andList(bits) .. ".") end
  end
  -- 8. anything else another part put on the card, in its order, and last the notices from the login
  local known = { professions = true, goods = true, chests = true, tickets = true, expeditions = true, party = true,
    minediggers = true, companion = true, garden = true, autofish = true, daily = true, news = true }
  local rest = {}
  for k, r in pairs(rows) do if not known[k] then rest[#rest + 1] = r end end
  table.sort(rest, function(x, y) if x.order ~= y.order then return (x.order or 80) < (y.order or 80) end return tostring(x.key) < tostring(y.key) end)
  for _, r in ipairs(rest) do add(r.key, r.icon, TCF.AwayRowText(r), collectorOf(r.key) ~= nil) end
  if rows.news then for _, l in ipairs(rows.news.lines or {}) do add("news", rows.news.icon or "INV_Scroll_03", l) end end
  -- at most maxLines: the last ones go first, but a line about something Collect claims stays
  local dropped = {}
  while maxLines and #lines > maxLines do
    local drop
    for i = #lines, 1, -1 do if not lines[i].keep then drop = i; break end end
    table.insert(dropped, 1, table.remove(lines, drop or #lines))
  end
  -- what waits for a choice: a row's own sentence, or a Claim row no collector takes
  local waits = {}
  local wl = {}
  for k, r in pairs(rows) do wl[#wl + 1] = r end
  table.sort(wl, function(x, y) if x.order ~= y.order then return (x.order or 80) < (y.order or 80) end return tostring(x.key) < tostring(y.key) end)
  for _, r in ipairs(wl) do
    if r.wait then waits[#waits + 1] = r.wait
    elseif r.button == "Claim" and not collectorOf(r.key) and not used[r.key] then
      waits[#waits + 1] = string.format("%s waits for you.", r.title or r.key)
    end
  end
  return lines, #waits > 0 and table.concat(waits, " ") or nil, dropped
end

-- Collect: claims what is safe to claim now for the card's rows, once, says it in one notice and closes the card
function TCF:AwayCollect()
  local f = self.welcomeBack
  if not (f and f:IsShown()) or f.collected then return false end
  f.collected = true
  local a = f.stretch
  local list = self:AwayCollectable(a)
  local function ticketsNow() local fs = self.FaireState and self:FaireState(); return fs and tonumber(fs.tickets) or 0 end
  local coins0, chests0, tickets0 = tonumber(self.db.coins) or 0, chestsNow(self), ticketsNow()
  local got = {}
  local quiet = self.awaySilent
  self.awaySilent = true   -- (each claim's own notices go to the log: one notice says it all)
  for _, c in ipairs(list) do
    local ok, what = pcall(c.take, self, a.rows[c.key])
    if ok and what then got[#got + 1] = what
    elseif not ok and geterrorhandler then self.awaySilent = quiet; geterrorhandler()(what); self.awaySilent = true end
  end
  self.awaySilent = quiet
  f:Hide()
  if #got > 0 then
    local gain = {}
    local coins = (tonumber(self.db.coins) or 0) - coins0
    local chests = chestsNow(self) - chests0
    if coins >= 1 then gain[#gain + 1] = string.format("+%s TapCoin%s", TCF.Commas(floor(coins)), floor(coins) == 1 and "" or "s") end
    if chests > 0 then gain[#gain + 1] = chests == 1 and "a new chest" or string.format("%d new chests", chests) end
    local tickets = ticketsNow() - tickets0
    if tickets > 0 then gain[#gain + 1] = string.format("+%s Prize Ticket%s", TCF.Commas(tickets), tickets == 1 and "" or "s") end
    self:Print("Collected " .. andList(got) .. (#gain > 0 and (": " .. andList(gain)) or "") .. ".", true)
    self:PlaySound("loot")
  else
    self:PlaySound("click")
  end
  if self.RefreshAll then self:RefreshAll() end
  return #got > 0, got
end

local function iconPath(icon)
  if type(icon) ~= "string" then return TCF.Icon("INV_Misc_QuestionMark") end
  if icon:find("\\") then return icon end
  return TCF.Icon(icon)
end

local CARD_W, TOP_H, BOTTOM_H, LINE_GAP, ICON = 380, 70, 52, 7, 18
TCF.AWAY_CARD_W = CARD_W

local function createCard(win)
  local U = TCF.UI
  local f = CreateFrame("Frame", "TapCatForeverWelcomeBack", win, U.BT)
  f:SetSize(CARD_W, 200)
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
  -- the X closes it and claims nothing
  f.close = CreateFrame("Button", nil, f, "UIPanelCloseButton"); f.close:SetPoint("TOPRIGHT", -4, -4)
  f.close:SetScript("OnClick", function() f:Hide() end)
  f.title = U.Text(f, "GameFontNormalHuge", "Welcome back"); f.title:SetPoint("TOP", 0, -20)
  f.sub = U.Text(f, "GameFontDisableSmall", ""); f.sub:SetPoint("TOP", f.title, "BOTTOM", 0, -4)
  f.lines = {}
  f.wait = U.Text(f, "GameFontDisableSmall", "", "CENTER"); f.wait:SetWidth(CARD_W - 48)
  if f.wait.SetWordWrap then f.wait:SetWordWrap(true) end
  if f.wait.SetMaxLines then f.wait:SetMaxLines(2) end
  -- the one button
  f.collect = U.Button(f, "Collect", 120, 24, function() TCF:AwayCollect() end)
  f.collect:SetPoint("BOTTOM", 0, 18)
  f.done = f.collect   -- (the old name)
  f:Hide()
  return f
end

local function lineFrame(f, i)
  local l = f.lines[i]
  if l then return l end
  local U = TCF.UI
  l = CreateFrame("Frame", nil, f)
  l:SetSize(CARD_W - 48, ICON)
  l.icon = l:CreateTexture(nil, "ARTWORK"); l.icon:SetSize(ICON, ICON); l.icon:SetPoint("TOPLEFT", 0, 0)
  l.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  l.text = U.Text(l, "GameFontHighlight", "", "LEFT"); l.text:SetPoint("TOPLEFT", l.icon, "TOPRIGHT", 8, -2)
  l.text:SetWidth(CARD_W - 48 - ICON - 8)
  if l.text.SetWordWrap then l.text:SetWordWrap(true) end
  if l.text.SetMaxLines then l.text:SetMaxLines(2) end
  f.lines[i] = l
  return l
end

-- the window's own size (the drag-to-resize changes its scale, not this) and the card's room in it
local function windowHeight(win)
  if win.IsCompact and win:IsCompact() and TCF.WIN_COMPACT and TCF.WIN_COMPACT.H then return TCF.WIN_COMPACT.H end
  return win.layoutH or 620
end
local function windowWidth(win)
  if win.IsCompact and win:IsCompact() and TCF.WIN_COMPACT and TCF.WIN_COMPACT.W then return TCF.WIN_COMPACT.W end
  return win.layoutW or 920
end
TCF.AWAY_CARD_MARGIN = 24        -- kept free around the card, in the window's units
TCF.AWAY_CARD_SCALE = { full = 1.15, compact = 1, least = 0.8 }

-- the card's scale: a little bigger in the wide window, smaller when that would not fit (never under least)
function TCF.AwayCardScale(win, h, w)
  local compact = win.IsCompact and win:IsCompact()
  local S = TCF.AWAY_CARD_SCALE
  local want = compact and S.compact or S.full
  local room = (windowHeight(win) - 2 * TCF.AWAY_CARD_MARGIN) / h
  local roomW = (windowWidth(win) - 2 * TCF.AWAY_CARD_MARGIN) / (w or CARD_W)
  return max(S.least, min(want, room, roomW))
end

function TCF:FitWelcomeBack()
  local f, win = self.welcomeBack, self.window
  if not f or not win then return end
  f:ClearAllPoints(); f:SetPoint("CENTER", win, "CENTER", 0, 0)
  f.cardScale = TCF.AwayCardScale(win, f.cardH or 200, CARD_W)
  if f.SetScale then f:SetScale(f.cardScale) end
  -- ((1.9.2) over the Casino's Solitaire table too, whose layers reach about the window's level + 400)
  if f.SetFrameLevel and win.GetFrameLevel then pcall(f.SetFrameLevel, f, (win:GetFrameLevel() or 1) + 520) end
  if f.veil and f.veil.SetFrameLevel and win.GetFrameLevel then pcall(f.veil.SetFrameLevel, f.veil, (win:GetFrameLevel() or 1) + 519) end
end

-- how tall a line of words is (the game measures it; else about 46 letters a line)
local function textHeight(fs, text, lineH)
  local h = fs and fs.GetStringHeight and fs:GetStringHeight()
  if type(h) == "number" and h > 0 then return min(h, 2 * lineH + 2) end
  local plain = tostring(text or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("|T.-|t", "  ")
  return lineH * max(1, min(2, math.ceil(#plain / 46)))
end

-- puts a stretch on the card (a = db.away); true when it showed (false: nothing worth saying)
function TCF:ShowWelcomeBack(a)
  if not (a and self.window) then return false end
  local win = self.window
  local compact = win.IsCompact and win:IsCompact()
  local list, wait, dropped = self:AwaySummary(a, compact and TCF.AWAY_CARD_LINES.compact or TCF.AWAY_CARD_LINES.full)
  if #list == 0 then return false end
  -- (1.9.2 review) a line with no room on the card goes in the log (/tcf log), so it isn't lost (the daily treat
  -- and the login's notices are there already)
  local f0 = self.welcomeBack
  if not (f0 and f0.stretch == a) then   -- (not again when it comes back after What's new)
    for _, l in ipairs(dropped or {}) do
      if l.key ~= "daily" and l.key ~= "news" and self.Print then self:Print(l.text) end
    end
  end
  local f = self.welcomeBack or createCard(win)
  self.welcomeBack = f
  local away = now() - (tonumber(a.from) or now())
  f.sub:SetText(away >= 60 and string.format("You were away for %s.", TCF.AwayDuration(away)) or "Here is what your cats did.")
  local y = TOP_H
  for i, l in ipairs(list) do
    local lf = lineFrame(f, i)
    lf.icon:SetTexture(iconPath(l.icon))
    lf.text:SetText(l.text)
    local h = max(ICON, textHeight(lf.text, l.text, 14) + 2)
    lf:SetHeight(h)
    lf:ClearAllPoints(); lf:SetPoint("TOPLEFT", 24, -y)
    lf:Show()
    lf.key = l.key
    y = y + h + LINE_GAP
  end
  for i = #list + 1, #f.lines do f.lines[i]:Hide() end
  f.wait:SetText(wait or "")
  f.wait:ClearAllPoints(); f.wait:SetPoint("TOP", f, "TOP", 0, -(y + 2))
  if wait then y = y + textHeight(f.wait, wait, 12) + 8 end
  -- one button: Collect when there is something to claim now, else OK (both close the card)
  local can = self:AwayCollectable(a)
  f.canCollect = #can
  f.collect:SetText(#can > 0 and "Collect" or "OK")
  f.collected = nil
  f.cardH = y + BOTTOM_H
  f:SetHeight(f.cardH)
  f.shownLines = list
  f.shownRows = {}
  for _, r in pairs(a.rows or {}) do f.shownRows[#f.shownRows + 1] = r end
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

-- TapCatForever: the Casino's money and its games' rules (the tab is drawn by UI_Casino.lua).
--   Money: TCF:CasinoLimits(), TCF:CasinoBet(), TCF:CasinoPay(), TCF:CasinoSettleDuel() and the
--   stats in TCF.db.casino (account-wide, like TapCoins). Every game here keeps a house edge, so on
--   average the casino takes TapCoins out of the game, never puts them in. There is no free spin.
--   (1.9.1) A bit better for the player: each house game pays back about 97% (death roll and rock paper
--   scissors 1.94x a win, the slots 97.0% exact; blackjack already paid back about 99.4% with good play and
--   is unchanged), and lucky play is 2,500 TapCoins a day. notes/1.9.1/casino_odds.md has the numbers.
--   (1.9.3) The slots win more often: any two alike on the line pay, 98.5% back exact
--   (notes/1.9.3/slots_odds.md).
--   Winnings and stakes are kept out of "TapCoins earned" and "TapCoins spent" (achievements and
--   the leaderboard), so playing can't farm those.
--   Slots: three reel strips and a pay table (RTP worked out exactly by TCF:SlotsExactRTP(): 98.5% since 1.9.3).
--   Blackjack: a 6-deck shoe, dealer stands on soft 17, blackjack pays 3 to 2, double on any two
--   cards, split once, no insurance. The hand lives in TCF.db.casino.bj, so it survives closing the
--   window or a reload.
--   Payouts wait in TCF.db.casino.pending until the game's animation ends (UI_Casino.lua collects
--   them); anything still waiting is paid at login, when the tab closes, or on the next bet.
--   What the player sees of a round (the stats line, the TapCoins on screen) waits for the game's reveal
--   too: see TCF:CasinoVeil below.
local ADDON, TCF = ...
local floor, min, max, random = math.floor, math.min, math.max, math.random

TCF.CASINO_GAMES = {
  { key = "slots", name = "Slots" },
  { key = "blackjack", name = "Blackjack" },
  { key = "deathroll", name = "Death roll" },
  { key = "rps", name = "Rock paper scissors" },
}
-- 1.6.0: no fixed top bet. A bet is at least 10 TapCoins and at most half your TapCoins (rounded
-- down to the bet step), so you need at least 20 to play.
TCF.CASINO_MIN_BET, TCF.CASINO_MAX_SHARE = 10, 0.5
TCF.CASINO_MIN_COINS = TCF.CASINO_MIN_BET * 2

-- The - and + buttons' step at a bet: 10 under 100, 25 under 250, 50 under 1,000, then 1, 2.5 and 5
-- in each power of ten (100 from 1,000, 250 from 2,500, 500 from 5,000, 1,000 from 10,000 ...)
function TCF.CasinoBetStep(bet)
  bet = tonumber(bet) or 0
  if bet < 100 then return 10 elseif bet < 250 then return 25 elseif bet < 1000 then return 50 end
  local p = 1000
  while p * 10 <= bet do p = p * 10 end
  local r = bet / p
  return p / 10 * (r < 2.5 and 1 or r < 5 and 2.5 or 5)
end

local function num(v)
  if TCF.IsSecret(v) then return nil end
  v = tonumber(v)
  if not v or v ~= v or v == math.huge or v == -math.huge then return nil end
  return v
end

local function newStats() return { played = 0, wagered = 0, won = 0, biggest = 0 } end
local GAME_KEY = {}
for _, g in ipairs(TCF.CASINO_GAMES) do GAME_KEY[g.key] = true end

-- TCF.db.casino, made and repaired on first use
function TCF:CasinoData()
  local db = self.db
  local c = db.casino
  if type(c) ~= "table" then c = {}; db.casino = c end
  for _, g in ipairs(TCF.CASINO_GAMES) do
    if type(c[g.key]) ~= "table" then c[g.key] = newStats() end
  end
  if type(c.total) ~= "table" then c.total = newStats() end
  for _, k in ipairs({ "total", "slots", "blackjack", "deathroll", "rps" }) do
    local s = c[k]
    for _, f in ipairs({ "played", "wagered", "won", "biggest" }) do s[f] = num(s[f]) or 0 end
  end
  if type(c.pending) ~= "table" then c.pending = {} end
  return c
end

-- Bet limits: at least 10, at most half your TapCoins rounded down to the bet step (no fixed top).
-- max < min means you can't play right now (fewer than 20 TapCoins).
-- coins: work them out for this many TapCoins instead (the TapCoins on screen, TCF:CasinoShownLimits)
function TCF:CasinoLimits(coins)
  coins = num(coins) or num(self.db and self.db.coins) or 0
  local half = floor(max(0, coins) * TCF.CASINO_MAX_SHARE)
  local step = TCF.CasinoBetStep(half)
  return TCF.CASINO_MIN_BET, floor(half / step) * step
end

-- Clamp a bet to the limits (nil when you can't play)
function TCF:CasinoClampBet(amount)
  local lo, hi = self:CasinoLimits()
  if hi < lo then return nil end
  amount = floor(num(amount) or lo)
  return max(lo, min(hi, amount))
end

-- (1.7.12) Lucky odds: games against the house lean toward you (you win more often and wins pay more).
-- (1.9.0) Lucky play is TCF.CASINO_LUCKY_CAP a day, for real: only the part of a bet that fits under what
-- is left today plays at lucky odds (TCF:CasinoLuckyPart), the rest of it at the usual house odds. What is
-- left is the cap less the lucky parts staked today (TCF.db.casino.luck.used, taken when the bet is placed,
-- win or lose), so the lucky parts of a day's bets add up to at most TCF.CASINO_LUCKY_CAP and lucky odds are
-- worth only a few hundred TapCoins a day on average (1.9.1, 2,500 a day: about 170 to 610 a day, by game,
-- notes/1.9.1/casino_odds.md). (An earlier 1.9.0 build gave a losing lucky part's
-- stake back to lucky play, so a day that was behind could keep betting lucky parts without end.)
-- luck.net (what lucky parts paid back less staked) is kept only to read.
-- The day is the server's, and only a later one starts over (Faire.lua TCF.FaireNewDay), so moving the
-- computer's clock doesn't bring lucky odds back. (1.7.12 to 1.8.0: 50,000, checked only when a bet was
-- placed, so a last bet of half your TapCoins played lucky in full, and the day was the computer's.
-- 1.9.0: 1,000.)
TCF.CASINO_LUCKY_CAP = 2500
TCF.CASINO_LUCKY = {
  dr_roll = 0.27,        -- death roll: a lucky roll (the higher of two) this often: you win about 55%
  rps_win = 0.55,        -- rock paper scissors: of the rounds that aren't a tie, you win this many
  pay_num = 210,         -- death roll and rock paper scissors: a win pays 2.1x (over DR.PAY_DEN and R.PAY_DEN, 100;
                         -- 1.94x on house odds since 1.9.1, 1.9x before)
  slots_pay = 1.1,       -- slots: wins pay 10% more
  slots_respin = 0.15,   -- slots, with the Lucky Respin upgrade: a spin that pays nothing spins again this often
  bj_pay_num = 2,        -- blackjack: a blackjack pays 2 to 1 (3 to 2 on house odds)
}
function TCF:CasinoLuck()
  local c = self:CasinoData()
  local l = c.luck
  if type(l) ~= "table" then l = { day = "", net = 0 }; c.luck = l end
  local nd
  if TCF.FaireNewDay then nd = TCF.FaireNewDay(l.day)
  else local d = (date and date("%Y%m%d")) or "day"; if l.day ~= d then nd = d end end
  if nd then l.day, l.net, l.used = nd, 0, 0 end   -- (a day saved before 1.9.0, "YYYY-MM-DD", reads as an earlier one)
  l.net = num(l.net) or 0
  l.used = max(0, num(l.used) or 0)
  l.inplay = nil   -- (an earlier 1.9.0 build)
  return l
end
-- how much lucky play is left today (0: house odds until tomorrow)
function TCF:CasinoLuckyLeft()
  local l = self:CasinoLuck()
  return max(0, floor(TCF.CASINO_LUCKY_CAP - l.used))
end
function TCF:CasinoLucky() return self:CasinoLuckyLeft() > 0 end
-- the part of a bet that plays at lucky odds: what fits under what is left today
function TCF:CasinoLuckyPart(bet)
  bet = floor(num(bet) or 0)
  if bet <= 0 then return 0 end
  return min(bet, self:CasinoLuckyLeft())
end
-- when a game ends: its lucky part (stake, already taken off today's lucky play by TCF:CasinoBet) and what
-- that part paid back. Only for luck.net: what is left of lucky play doesn't change.
function TCF:CasinoLuckSettle(stake, back)
  stake, back = max(0, floor(num(stake) or 0)), max(0, floor(num(back) or 0))
  if stake <= 0 and back <= 0 then return end
  local l = self:CasinoLuck()
  l.net = l.net + back - stake
end

-- (1.7.12) Lucky Respin: an upgrade for the slots, bought once per account. While lucky odds last, a
-- spin that pays nothing spins again on its own TCF.CASINO_LUCKY.slots_respin of the time. (1.9.0) Only
-- within lucky play: the chance is scaled by the part of the bet that plays at lucky odds.
TCF.SLOTS_RESPIN_PRICE = 100000
function TCF:HasSlotsRespin() return self:CasinoData().respin and true or false end
function TCF:BuySlotsRespin()
  local c = self:CasinoData()
  if c.respin then return false, "You already have Lucky Respin." end
  if not self:SpendCoins(TCF.SLOTS_RESPIN_PRICE) then
    return false, string.format("Lucky Respin costs %s TapCoins.", TCF.Commas(TCF.SLOTS_RESPIN_PRICE))
  end
  c.respin = time and time() or true
  self:Print("Lucky Respin is yours: while lucky odds last, a losing spin sometimes spins again on its own.", true)
  if self.PlaySound then self:PlaySound("buy") end
  self:MarkDirty()
  return true
end

-- the odds as players read them: how many times the bet a death roll or rock paper scissors win pays on
-- house odds, and (1.9.0) the lucky part's pay while some lucky play is left today. Worked out from the
-- pays themselves (game.PAY_NUM / game.PAY_DEN, TCF.CASINO_LUCKY.pay_num), so they can't drift. game is
-- the game's table (TCF.DR or TCF.RPS); left out, it is the death roll's.
local function times(n, d)
  local s = string.format("%.2f", n / d):gsub("0+$", ""):gsub("%.$", "")
  return s
end
local function payOf(game)
  game = game or TCF.DR
  return game and game.PAY_NUM or 194, game and game.PAY_DEN or 100
end
function TCF:CasinoHousePayText(game)
  return times(payOf(game))
end
function TCF:CasinoLuckyPayClause(game)
  if self:CasinoShownLuckyLeft() <= 0 then return "" end
  local _, d = payOf(game)
  return " (" .. times(TCF.CASINO_LUCKY.pay_num, d) .. " times on the part of it that plays at lucky odds)"
end
-- one plain line about lucky odds today (tooltips and the How to play steps)
function TCF:CasinoLuckyText()
  local C = TCF.Commas
  local left = self:CasinoShownLuckyLeft()
  if left > 0 then
    return string.format("Lucky odds today: %s TapCoins of lucky play left. The part of a bet that fits in it plays at lucky odds (you win more often and wins pay more), the rest at the usual house odds. Each day brings %s TapCoins of lucky play, and the part of a bet that plays at lucky odds uses it up, win or lose.",
      C(left), C(TCF.CASINO_LUCKY_CAP))
  end
  return "Today's lucky play is used up, so every bet plays at the usual house odds until tomorrow."
end
-- the short version, for the death roll and rock paper scissors scenes
function TCF:CasinoLuckyShortText()
  local left = self:CasinoShownLuckyLeft()
  if left > 0 then
    return string.format("Lucky play left today: %s TapCoins. That part of a bet plays at lucky odds, the rest at house odds.",
      TCF.Commas(left))
  end
  return "Today's lucky play is used up, so every bet plays at the usual house odds until tomorrow."
end

local function addStat(c, game, field, n)
  local s = c[game]
  if s then s[field] = (s[field] or 0) + n end
  c.total[field] = (c.total[field] or 0) + n
end

-- Takes a stake. extra = true for a blackjack double or split: the same stake again, which only
-- needs the TapCoins (the limits are for the bet you start a round with). lucky (1.9.0): the part of it
-- that plays at lucky odds (TCF:CasinoLuckyPart), taken off today's lucky play. Returns true or false.
function TCF:CasinoBet(amount, game, extra, lucky)
  amount = num(amount)
  if not amount or amount ~= floor(amount) or amount <= 0 then return false end
  local c = self:CasinoData()
  if not GAME_KEY[game] then return false end
  self:CasinoCollect(game)
  if not extra then
    local lo, hi = self:CasinoLimits()
    if amount < lo or amount > hi then return false end
  end
  if (num(self.db.coins) or 0) < amount then return false end
  self.db.coins = self.db.coins - amount
  lucky = floor(num(lucky) or 0)
  if lucky > 0 then local l = self:CasinoLuck(); l.used = l.used + min(lucky, amount) end   -- used, win or lose
  addStat(c, game, "wagered", amount)
  if not extra then addStat(c, game, "played", 1) end
  self:MarkDirty()
  return true
end

-- Pays winnings (the whole amount handed back, stake included) at once. stake: what was bet for
-- them, so "Biggest win" counts the profit (a push or a 2x line on a small bet is not a big win).
function TCF:CasinoPay(amount, game, stake)
  amount = floor(num(amount) or 0)
  if amount <= 0 then return 0 end
  local c = self:CasinoData()
  if not GAME_KEY[game] then game = nil end
  self.db.coins = self.db.coins + amount
  self:CasinoVeilCoins(game, amount)
  local profit = amount - max(0, floor(num(stake) or 0))
  if game then
    addStat(c, game, "won", amount)
    if profit > 0 then c[game].biggest = max(c[game].biggest, profit) end
  else
    c.total.won = c.total.won + amount
  end
  if profit > 0 then c.total.biggest = max(c.total.biggest, profit) end
  self:MarkDirty()
  return amount
end

-- Winnings that wait for the game's animation. stat: an achievement counter (db.stats) to add
-- one to when it is paid. stake: the bet those winnings were for (see CasinoPay).
function TCF:CasinoHold(amount, game, stat, stake)
  local c = self:CasinoData()
  local p = c.pending[game]
  if type(p) ~= "table" then p = { amount = 0 }; c.pending[game] = p end
  p.amount = (num(p.amount) or 0) + floor(num(amount) or 0)
  p.stake = (num(p.stake) or 0) + floor(num(stake) or 0)
  if stat then p.stats = p.stats or {}; table.insert(p.stats, stat) end
end

-- Pays what a game (or every game, game = nil) still owes. Returns the TapCoins paid.
function TCF:CasinoCollect(game)
  local c = self:CasinoData()
  local paid = 0
  for g, p in pairs(c.pending) do
    if game == nil or g == game then
      c.pending[g] = nil
      if type(p) == "table" then
        paid = paid + self:CasinoPay(p.amount, g, p.stake)
        for _, st in ipairs(type(p.stats) == "table" and p.stats or {}) do
          if type(st) == "string" then self.db.stats[st] = (self.db.stats[st] or 0) + 1 end
        end
      end
    end
  end
  if game == nil or game == "blackjack" then
    local st = c.bj
    if type(st) == "table" and st.phase == "done" then st.collected = true end
  end
  return paid
end

-- Party death roll and rock paper scissors: moves TapCoins between you and another player. delta > 0
-- credits you, < 0 debits you (never below zero). stake: the bet both sides agreed (each checked it
-- against their own limits and held it); delta is never more than it either way. Without a stake,
-- the stake is the amount moved. Also for the stats: it counts as bet, and a win counts stake + delta
-- as paid back, so the net is right. game: "deathroll" (the default) or "rps", for the stats. Logged in TCF.db.casino.duels
-- (the last 20). Returns the change really made.
function TCF:CasinoSettleDuel(delta, opponent, stake, game)
  delta = num(delta)
  if not delta then return 0 end
  delta = floor(delta + 0.5)
  stake = num(stake)
  stake = stake and max(0, floor(stake)) or math.abs(delta)
  delta = max(-stake, min(stake, delta))
  local c = self:CasinoData()
  local coins = num(self.db.coins) or 0
  if delta < 0 then delta = -min(-delta, coins) end
  if delta == 0 then return 0 end
  self.db.coins = coins + delta
  if game ~= "rps" then game = "deathroll" end
  local s = c[game]
  s.duels = (s.duels or 0) + 1
  s.net = (s.net or 0) + delta
  addStat(c, game, "played", 1)
  addStat(c, game, "wagered", stake)
  local back = max(0, stake + delta)
  if back > 0 then addStat(c, game, "won", back) end
  if delta > 0 then
    s.biggest = max(s.biggest, delta); c.total.biggest = max(c.total.biggest, delta)
  end
  if type(opponent) ~= "string" or TCF.IsSecret(opponent) or opponent == "" then opponent = "another player" end
  c.duels = type(c.duels) == "table" and c.duels or {}
  table.insert(c.duels, { t = time and time() or 0, opp = opponent:sub(1, 48), delta = delta, game = game })
  while #c.duels > 20 do table.remove(c.duels, 1) end
  self:MarkDirty()
  return delta
end

---------------------------------------------------------------- what the player has seen
-- A round is settled the moment it is played: the bet, the result and their stats are saved at once, so a
-- /reload mid-spin never loses or doubles TapCoins. The player only sees the result when the game shows it
-- (the reels stop, the last card is shown, the last roll lands), so while a round is still on its way the
-- game is "veiled": the stats line (Played, Total bet, Paid back, Net, Biggest win, lucky play left) shows
-- the numbers from before the round, and TapCoins a veiled game paid out at once (the death roll, games
-- with friends) stay out of the TapCoins on screen. A veil is only what is drawn, never saved. It is put on
-- when a round starts or ends while the Casino shows that game (TCF.CasinoWatching, UI_Casino.lua), the
-- game's scene lifts it when its reveal ends, and the Casino page lifts every veil when it closes or
-- shows another game, so the page is up to date the next time it shows.
local veils, veilSeq = {}, 0
TCF.casinoVeils = veils

local function statCopy(s) return { played = s.played, wagered = s.wagered, won = s.won, biggest = s.biggest } end
-- the oldest veil (its totals and lucky play are what the page showed before any veiled round)
local function firstVeil()
  local first
  for _, v in pairs(veils) do if not first or v.seq < first.seq then first = v end end
  return first
end

-- game's round starts (fresh = true: a new round, so a veil left from the last one is lifted first) or
-- ends. Nothing happens unless the Casino shows that game right now. Returns true when it is veiled.
function TCF:CasinoVeil(game, fresh)
  if not GAME_KEY[game] then return false end
  if veils[game] then
    if not fresh then return true end
    self:CasinoUnveil(game)
  end
  local watching = TCF.CasinoWatching
  if not (watching and watching(game)) then return false end
  local c = self:CasinoData()
  local first = firstVeil()
  veilSeq = veilSeq + 1
  veils[game] = { seq = veilSeq, stats = statCopy(c[game]), total = first and first.total or statCopy(c.total),
                  left = first and first.left or self:CasinoLuckyLeft(), coins = 0 }
  return true
end
-- a round of game that is still running when the page shows it again (after changing game, closing and
-- opening the window, or a /reload): veiled as it was before the round, so its bet doesn't show as lost
-- while the round can still go either way. stake: what the round has bet so far, luck: the part of that
-- which took lucky play. Nothing happens unless the Casino shows game right now. Returns true when veiled.
function TCF:CasinoVeilRunning(game, stake, luck)
  if not GAME_KEY[game] then return false end
  if veils[game] then return true end
  local watching = TCF.CasinoWatching
  if not (watching and watching(game)) then return false end
  stake = max(0, floor(num(stake) or 0))
  luck = max(0, min(stake, floor(num(luck) or 0)))
  local c = self:CasinoData()
  local function before(s)
    local b = statCopy(s)
    b.played = max(0, (num(b.played) or 0) - 1)
    b.wagered = max(0, (num(b.wagered) or 0) - stake)
    return b
  end
  local first = firstVeil()
  veilSeq = veilSeq + 1
  veils[game] = { seq = veilSeq, stats = before(c[game]), total = first and first.total or before(c.total),
                  left = first and first.left or min(TCF.CASINO_LUCKY_CAP, self:CasinoLuckyLeft() + luck), coins = 0 }
  return true
end
function TCF:CasinoVeiled(game) return veils[game] ~= nil end
-- TapCoins a veiled game moved (paid out, or a duel's stake and result): kept off the TapCoins on screen
function TCF:CasinoVeilCoins(game, n)
  local v = game and veils[game]
  n = num(n)
  if v and n then v.coins = v.coins + n end
end
-- the reveal is over (game = nil: every game): the page shows everything as it is now
function TCF:CasinoUnveil(game)
  local any = false
  for g in pairs(veils) do
    if game == nil or g == game then veils[g] = nil; any = true end
  end
  if any and self.MarkDirty then self:MarkDirty() end   -- the header's TapCoins follow on the next refresh
  return any
end
-- the TapCoins on screen: yours, less what veiled games paid that the game hasn't shown yet
function TCF:CasinoShownCoins()
  local coins = num(self.db and self.db.coins) or 0
  for _, v in pairs(veils) do coins = coins - v.coins end
  return coins
end
function TCF:CasinoShownLimits() return self:CasinoLimits(self:CasinoShownCoins()) end
function TCF:CasinoShownLuckyLeft()
  local first = firstVeil()
  if first then return first.left end
  return self:CasinoLuckyLeft()
end

-- how much lucky play is left today, as the player has seen it (the end of the stats line; (1.9.3) the Casino's
-- bar shows it after the bets)
function TCF:CasinoLuckyBarText()
  local left = self:CasinoShownLuckyLeft()
  return left > 0 and string.format("|cff40ff40Lucky play left today: %s|r", TCF.Commas(left)) or "|cffaaaaaaLucky play: back tomorrow|r"
end
-- One line for the stats bar: a game's numbers, or the account totals (game = nil), as the player has seen them.
-- (1.9.3) bar: for the Casino's stats bar, where lucky play is on the line above: 1 the same numbers without
-- it, 2 closer together, 3 also the big numbers short (125.5K, 4.25M), each for a narrower room (the bar's
-- tooltip has the whole line)
function TCF:CasinoStatsLine(game, bar)
  local c = self:CasinoData()
  local s = (game and c[game]) or c.total
  local first = firstVeil()
  if game and veils[game] then s = veils[game].stats
  elseif not game and first then s = first.total end
  local C = TCF.Commas
  local net = s.won - s.wagered
  local sign = net >= 0 and "|cff40ff40+" or "|cffff6060-"
  if bar == 3 then
    C = TCF.CasinoShortBet or C
    return string.format("Played %s  Total bet %s  Paid back %s  Net %s%s|r  Biggest win %s", TCF.Commas(s.played), C(s.wagered), C(s.won),
      sign, C(math.abs(net)), C(s.biggest))
  end
  local gap = bar == 2 and "  " or "   "
  local line = string.format("Played %s" .. gap .. "Total bet %s" .. gap .. "Paid back %s" .. gap .. "Net %s%s|r" .. gap .. "Biggest win %s",
    C(s.played), C(s.wagered), C(s.won), sign, C(math.abs(net)), C(s.biggest))
  if bar then return line end
  return line .. "   " .. self:CasinoLuckyBarText()
end

---------------------------------------------------------------- slots
-- Three reel strips of 20 stops, each with its own mix, so the rarer a line the more it pays:
-- three cats 1 in 2,000, gems 1 in 1,333, bells 1 in 667, coins 1 in 533, fish 1 in 296,
-- yarn balls 1 in 267, paws 1 in 222; two cats 1 in 54, any other two alike 1 in 2.9. One line: the
-- middle row. 98.5% back exactly, and a line comes up on 38.0% of spins.
-- (1.6.2: a coin and a bell swapped places between reels 2 and 3: about 95.5% back instead of 94.2%.
-- 1.9.1: three paws pay 4x (was 3x) and three yarn balls 7x (was 5x): 97.0% back exactly, the same reels.
-- 1.9.3: pairs pay. Any two alike on the line pay 2x and two cats 6x (was 5x), and one cat alone no longer
-- pays (it paid 2x). New reels, each leaning on its own symbols (reel 2 on yarn and bells, reel 3 on paws
-- and coins), so pairs come up on about a third of spins: a line on 38.0% of spins (was 29.1%), every one
-- paying more than the bet, and 98.5% back (was 97.0%), so the house still keeps an edge. notes/1.9.3/
-- slots_odds.md has the numbers. The "How it works" tooltip works the odds and payback out from the reels
-- and this table, so it stays exact.)
TCF.SLOT_SYMBOLS = {
  cat = { name = "Cat", art = "sym_cat" }, gem = { name = "Gem", art = "sym_gem" },
  bell = { name = "Bell", art = "sym_bell" }, coin = { name = "Coin", art = "sym_coin" },
  fish = { name = "Fish", art = "sym_fish" }, yarn = { name = "Yarn ball", art = "sym_yarn" },
  paw = { name = "Paw", art = "sym_paw" },
}
-- (1.9.3) for a line's name: "Two yarn balls"
TCF.SLOT_PLURAL = { cat = "cats", gem = "gems", bell = "bells", coin = "coins", fish = "fish", yarn = "yarn balls", paw = "paws" }
TCF.SLOT_REELS = {
  { "fish", "yarn", "bell", "gem", "coin", "yarn", "paw", "fish", "bell", "yarn", "paw", "coin", "cat", "yarn", "bell", "fish", "cat", "yarn", "coin", "paw" },
  { "bell", "yarn", "fish", "gem", "yarn", "bell", "paw", "yarn", "fish", "cat", "bell", "yarn", "gem", "paw", "yarn", "bell", "fish", "yarn", "cat", "coin" },
  { "cat", "coin", "paw", "gem", "yarn", "paw", "coin", "fish", "paw", "coin", "gem", "bell", "paw", "coin", "gem", "paw", "fish", "coin", "paw", "fish" },
}
-- what a line pays, as times your bet (your bet included)
TCF.SLOT_PAY3 = { cat = 100, gem = 30, bell = 15, coin = 12, fish = 10, yarn = 5, paw = 3 }
TCF.SLOT_PAY_TWO_CATS, TCF.SLOT_PAY_PAIR = 6, 2   -- two cats anywhere on the line; any other two alike
TCF.SLOT_ORDER = { "cat", "gem", "bell", "coin", "fish", "yarn", "paw" }
TCF.SLOT_BIG_WIN = 10  -- this many times the bet or more: the big celebration

-- multiplier and the kind of line ("three", "twocats", "pair" or nil); only the best line pays.
-- (1.9.3) Two alike anywhere on the line pay ("pair", with the paired symbol as a third value: two paws
-- and a cat are a pair of paws), two cats more; one cat alone no longer pays.
function TCF.SlotsPay(a, b, c)
  if a == b and b == c and TCF.SLOT_PAY3[a] then return TCF.SLOT_PAY3[a], "three" end
  local cats = (a == "cat" and 1 or 0) + (b == "cat" and 1 or 0) + (c == "cat" and 1 or 0)
  if cats == 2 then return TCF.SLOT_PAY_TWO_CATS, "twocats" end
  local two = (a == b or a == c) and a or (b == c) and b or nil
  if two and TCF.SLOT_PAY3[two] then return TCF.SLOT_PAY_PAIR, "pair", two end
  return 0, nil
end

-- (1.9.3) a spin's line for the result: "Three gems", "Two cats", "Two yarn balls" (nil: no line)
function TCF.SlotsLineName(res)
  if type(res) ~= "table" or type(res.symbols) ~= "table" then return nil end
  local _, kind, two = TCF.SlotsPay(res.symbols[1], res.symbols[2], res.symbols[3])
  local P = TCF.SLOT_PLURAL
  if kind == "three" then return "Three " .. (P[res.symbols[1]] or "of a kind") end
  if kind == "twocats" then return "Two cats" end
  if kind == "pair" then return "Two " .. (P[two] or "alike") end
  return nil
end

-- (1.9.3) whether reel r shows a symbol of the spin's winning line (its reel bounces when it lands)
function TCF.SlotsLineReel(res, r)
  if type(res) ~= "table" or type(res.symbols) ~= "table" then return false end
  local s = res.symbols
  local _, kind, two = TCF.SlotsPay(s[1], s[2], s[3])
  if kind == "three" then return true end
  if kind == "twocats" then return s[r] == "cat" end
  if kind == "pair" then return s[r] == two end
  return false
end

-- the symbol at a stop (wraps around the strip)
function TCF.SlotSymbol(reel, stop)
  local strip = TCF.SLOT_REELS[reel]
  return strip[(stop - 1) % #strip + 1]
end

-- the exact return to player (every stop combination) and how often a line pays
function TCF:SlotsExactRTP()
  local R = TCF.SLOT_REELS
  local total, ret, hits = 0, 0, 0
  for _, a in ipairs(R[1]) do
    for _, b in ipairs(R[2]) do
      for _, c in ipairs(R[3]) do
        local m = TCF.SlotsPay(a, b, c)
        total = total + 1; ret = ret + m
        if m > 0 then hits = hits + 1 end
      end
    end
  end
  return ret / total, hits / total
end

-- Spin: takes the bet, picks the stops and holds the win for the reels to land.
-- Returns the result table (also TCF.db.casino.slotsLast) or nil when the bet can't be taken.
function TCF:SlotsSpin(bet, stops)
  local lp = self:CasinoLuckyPart(bet)   -- (1.9.0) the part that plays at lucky odds
  local lucky = lp > 0
  local veiled = self:CasinoVeil("slots", true)   -- the stats line waits for the reels (UI_Casino.lua lifts it)
  if not self:CasinoBet(bet, "slots", nil, lp) then
    if veiled then self:CasinoUnveil("slots") end
    return nil
  end
  local c = self:CasinoData()
  -- stops: tests pass them in; play rolls them
  local function roll()
    local s = {}
    for i = 1, 3 do
      local n = #TCF.SLOT_REELS[i]
      s[i] = (stops and stops[i]) and ((floor(stops[i]) - 1) % n + 1) or random(n)
    end
    return s, TCF.SlotSymbol(1, s[1]), TCF.SlotSymbol(2, s[2]), TCF.SlotSymbol(3, s[3])
  end
  local s, a, b, cc = roll()
  local mult, kind = TCF.SlotsPay(a, b, cc)
  -- (1.7.12) lucky odds: wins pay more, and with Lucky Respin a spin that pays nothing sometimes spins again
  -- (1.9.0: only the lucky part pays more, and the respin's chance is the lucky part's share of it)
  local respun = false
  if lucky and c.respin and mult == 0 and not stops and random() < TCF.CASINO_LUCKY.slots_respin * lp / bet then
    s, a, b, cc = roll()
    mult, kind = TCF.SlotsPay(a, b, cc)
    respun = true
  end
  local last = c.slotsLast
  local win = mult * bet
  if lucky and win > 0 then
    local back = floor(mult * lp * TCF.CASINO_LUCKY.slots_pay + 0.5)
    win = mult * (bet - lp) + back
    self:CasinoLuckSettle(lp, back)
  elseif lucky then
    self:CasinoLuckSettle(lp, 0)
  end
  local res = { id = ((type(last) == "table" and num(last.id)) or 0) + 1, stops = s, symbols = { a, b, cc },
                bet = bet, mult = mult, kind = kind, win = win, lucky = lucky, luckyPart = lp, respun = respun }
  c.slotsLast = res
  if res.win > 0 then
    self:CasinoHold(res.win, "slots", (kind == "three" and a == "cat") and "casinoCats" or nil, bet)
  end
  return res
end

---------------------------------------------------------------- blackjack
TCF.BJ_DECKS = 6
TCF.BJ_RESHUFFLE = 0.25   -- a new shoe when a quarter of it is left
local SHOE_SIZE = 52 * 6
TCF.BJ_RANKS = { "A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K" }
TCF.BJ_SUITS = { "spades", "hearts", "clubs", "diamonds" }

-- card codes 1-52: rank (1 = ace ... 13 = king) and suit (1-4)
function TCF.BJCard(code) return (code - 1) % 13 + 1, floor((code - 1) / 13) + 1 end
local function cardValue(code)
  local r = (code - 1) % 13 + 1
  if r == 1 then return 11 end
  return r >= 10 and 10 or r
end
TCF.BJCardValue = cardValue

-- total, soft (an ace still counted as 11)
function TCF.BJTotal(cards)
  local t, aces = 0, 0
  for _, code in ipairs(cards) do
    local v = cardValue(code)
    t = t + v
    if v == 11 then aces = aces + 1 end
  end
  while t > 21 and aces > 0 do t = t - 10; aces = aces - 1 end
  return t, aces > 0
end

-- The shoe is kept as how many of each card are left (never the order, so the saved file can't
-- show the next card). Drawing picks one of the cards left at random: the same as a shuffled shoe.
local function newShoe(c)
  local counts = {}
  for i = 1, 52 do counts[i] = TCF.BJ_DECKS end
  c.shoe = { counts = counts, left = 52 * TCF.BJ_DECKS }
end

local function validShoe(c)
  local sh = c.shoe
  if type(sh) ~= "table" or type(sh.counts) ~= "table" then return false end
  local n = 0
  for i = 1, 52 do
    local k = num(sh.counts[i])
    if not k or k < 0 or k > TCF.BJ_DECKS then return false end
    n = n + k
  end
  sh.left = n
  return n > 0
end

local function draw(c)
  local sh = c.shoe
  if not validShoe(c) then newShoe(c); sh = c.shoe end
  -- tools/tests/test_casino.py stacks the next cards here (never set in play)
  local stacked = type(TCF.bjTestStack) == "table" and table.remove(TCF.bjTestStack, 1)
  if stacked and sh.counts[stacked] and sh.counts[stacked] > 0 then
    sh.counts[stacked] = sh.counts[stacked] - 1; sh.left = sh.left - 1
    return stacked
  end
  local r = random(sh.left)
  for i = 1, 52 do
    r = r - sh.counts[i]
    if r <= 0 then
      sh.counts[i] = sh.counts[i] - 1
      sh.left = sh.left - 1
      return i
    end
  end
  return 1  -- not reached
end
TCF.BJDrawForTests = function() return draw(TCF:CasinoData()) end

function TCF:BJState()
  local st = self:CasinoData().bj
  if type(st) ~= "table" or type(st.hands) ~= "table" or type(st.dealer) ~= "table" then return nil end
  return st
end

function TCF:BJInPlay()
  local st = self:BJState()
  return st and st.phase == "player" or false
end

local function isPair(h)
  return #h.cards == 2 and cardValue(h.cards[1]) == cardValue(h.cards[2])
end

-- what the active hand may do now
function TCF:BJCanHit()
  local st = self:BJState()
  local h = st and st.phase == "player" and st.hands[st.active]
  return h and not h.done or false
end
function TCF:BJCanDouble()
  local st = self:BJState()
  local h = st and st.phase == "player" and st.hands[st.active]
  return (h and not h.done and #h.cards == 2 and (num(self.db.coins) or 0) >= h.bet) and true or false
end
function TCF:BJCanSplit()
  local st = self:BJState()
  local h = st and st.phase == "player" and st.hands[st.active]
  return (h and not h.done and #st.hands == 1 and isPair(h) and (num(self.db.coins) or 0) >= h.bet) and true or false
end

local RESULT_TEXT = { win = "Win", lose = "Lose", push = "Push", bust = "Bust", bj = "Blackjack" }

-- (1.9.0) the part of a hand's bet that plays at lucky odds: what it was dealt or doubled with, and
-- whether today's lucky play counted it (a hand from before 1.9.0: all of it on lucky odds, not counted)
local function handLuck(st, h)
  local l = num(h.luck)
  if not l then return st.lucky and h.bet or 0, false end
  return max(0, min(h.bet, floor(l))), true
end

-- dealer plays (stands on every 17, soft or hard), then every hand is paid
local function finish(self, st, c)
  st.phase = "done"
  st.holeShown = true
  local live = false
  for _, h in ipairs(st.hands) do if h.result ~= "bust" then live = true end end
  if live then
    while true do
      local t = TCF.BJTotal(st.dealer)
      if t >= 17 then break end
      table.insert(st.dealer, draw(c))
    end
  end
  local d = TCF.BJTotal(st.dealer)
  local dealerBust = d > 21
  st.dealerBust = live and dealerBust or false
  local pay, staked, luckStake, back = 0, 0, 0, 0
  for _, h in ipairs(st.hands) do
    staked = staked + h.bet
    local L, counted = handLuck(st, h)
    local b = 0
    if h.result ~= "bust" then
      local p = TCF.BJTotal(h.cards)
      if dealerBust or p > d then h.result, h.pay = "win", h.bet * 2; b = 2 * L
      -- (1.7.12) lucky: ties go to you (1.9.0: on the hand's lucky part; the rest is a push)
      elseif p == d and L > 0 then h.result, h.pay, h.tieWin = "win", h.bet + L, true; b = 2 * L
      elseif p == d then h.result, h.pay = "push", h.bet
      else h.result, h.pay = "lose", 0 end
    else
      h.pay = 0
    end
    if counted then luckStake, back = luckStake + L, back + b end
    pay = pay + h.pay
  end
  self:CasinoLuckSettle(luckStake, back)
  st.pay, st.staked = pay, staked
  if pay > 0 then self:CasinoHold(pay, "blackjack", nil, staked) end
  st.collected = pay <= 0
  st.text = TCF.BJResultText(st)
end

-- "You win 100 TapCoins", "Push", "Dealer busts. You win 200 TapCoins", ...
function TCF.BJResultText(st)
  local net = (st.pay or 0) - (st.staked or 0)
  local parts = {}
  if st.natural == "both" then parts[#parts + 1] = "You both have blackjack"
  elseif st.natural == "dealer" then parts[#parts + 1] = "Dealer has blackjack"
  elseif st.natural == "player" then parts[#parts + 1] = "Blackjack"
  elseif st.dealerBust then parts[#parts + 1] = "Dealer busts"
  elseif #st.hands == 1 and st.hands[1].result == "bust" then parts[#parts + 1] = "Bust" end
  if #st.hands > 1 then
    local hs = {}
    for i, h in ipairs(st.hands) do hs[i] = "hand " .. i .. ": " .. (RESULT_TEXT[h.result] or "?"):lower() end
    parts[#parts + 1] = (table.concat(hs, ", "):gsub("^h", "H"))
  end
  local tie = false
  for _, h in ipairs(st.hands or {}) do if h.tieWin then tie = true end end
  if tie then parts[#parts + 1] = "Lucky odds: the tie goes to you" end
  if net > 0 then parts[#parts + 1] = "You win " .. TCF.Commas(net) .. " TapCoins"
  elseif net < 0 then parts[#parts + 1] = "You lose " .. TCF.Commas(-net) .. " TapCoins"
  elseif #parts == 0 then parts[1] = "Push"
  else parts[#parts + 1] = "You get your bet back" end
  return table.concat(parts, ". ")
end

local function advance(self, st, c)
  for i, h in ipairs(st.hands) do
    if not h.done then st.active = i; return end
  end
  finish(self, st, c)
end

local function hitHand(st, c, h)
  table.insert(h.cards, draw(c))
  local t = TCF.BJTotal(h.cards)
  if t > 21 then h.done, h.result = true, "bust"
  elseif t == 21 then h.done = true end
end

-- Start a hand. cards: tests can pass the first four cards (player, dealer, player, dealer).
-- Returns the state, or nil when the bet can't be taken or a hand is still being played.
function TCF:BJDeal(bet, cards)
  if self:BJInPlay() then return nil end
  self:CasinoCollect("blackjack")
  local lp = self:CasinoLuckyPart(bet)   -- (1.9.0) the part that plays at lucky odds
  local lucky = lp > 0
  local veiled = self:CasinoVeil("blackjack", true)   -- the stats line waits for the hand's result on the table
  if not self:CasinoBet(bet, "blackjack", nil, lp) then
    if veiled then self:CasinoUnveil("blackjack") end
    return nil
  end
  local c = self:CasinoData()
  local shuffled = false
  if not validShoe(c) or c.shoe.left < SHOE_SIZE * TCF.BJ_RESHUFFLE then newShoe(c); shuffled = true end
  local function card(i)
    if cards and cards[i] then
      local code = cards[i]
      if c.shoe.counts[code] and c.shoe.counts[code] > 0 then c.shoe.counts[code] = c.shoe.counts[code] - 1; c.shoe.left = c.shoe.left - 1 end
      return code
    end
    return draw(c)
  end
  local p1, d1, p2, d2 = card(1), card(2), card(3), card(4)
  local old = self:BJState()
  local st = { id = ((old and num(old.id)) or 0) + 1, phase = "player", bet = bet, active = 1, shuffled = shuffled,
               hands = { { cards = { p1, p2 }, bet = bet, luck = lp } }, dealer = { d1, d2 }, holeShown = false, lucky = lucky }
  c.bj = st
  local h = st.hands[1]
  local pBJ = TCF.BJTotal(h.cards) == 21
  -- the dealer peeks under an ace or a ten
  local dBJ = (cardValue(d1) >= 10) and TCF.BJTotal(st.dealer) == 21
  if pBJ or dBJ then
    st.phase, st.holeShown, h.done = "done", true, true
    -- (1.7.12) lucky: a tie goes to you and a blackjack pays 2 to 1 (1.9.0: on the lucky part of the bet)
    local H = bet - lp
    if pBJ and dBJ and lucky then h.result, h.pay, h.tieWin, st.natural = "win", bet + lp, true, "both"; self:CasinoLuckSettle(lp, 2 * lp)
    elseif pBJ and dBJ then h.result, h.pay, st.natural = "push", bet, "both"
    elseif pBJ then
      -- 3 to 2 on house odds, half a TapCoin rounded down
      h.result, h.pay, st.natural = "bj", lp * (1 + TCF.CASINO_LUCKY.bj_pay_num) + H + floor(H * 3 / 2), "player"
      self:CasinoLuckSettle(lp, lp * (1 + TCF.CASINO_LUCKY.bj_pay_num))
    else h.result, h.pay, st.natural = "lose", 0, "dealer"; self:CasinoLuckSettle(lp, 0) end
    st.pay, st.staked = h.pay, bet
    if h.pay > 0 then self:CasinoHold(h.pay, "blackjack", pBJ and not dBJ and "casinoBlackjacks" or nil, bet) end
    st.collected = h.pay <= 0
    st.text = TCF.BJResultText(st)
  end
  return st
end

function TCF:BJHit()
  if not self:BJCanHit() then return false end
  local st, c = self:BJState(), self:CasinoData()
  hitHand(st, c, st.hands[st.active])
  if st.hands[st.active].done then advance(self, st, c) end
  return true
end

function TCF:BJStand()
  local st = self:BJState()
  if not (st and st.phase == "player") then return false end
  st.hands[st.active].done = true
  advance(self, st, self:CasinoData())
  return true
end

function TCF:BJDouble()
  if not self:BJCanDouble() then return false end
  local st, c = self:BJState(), self:CasinoData()
  local h = st.hands[st.active]
  local lp = self:CasinoLuckyPart(h.bet)   -- (1.9.0) the doubled stake's own lucky part
  self:CasinoVeil("blackjack")
  if not self:CasinoBet(h.bet, "blackjack", true, lp) then return false end
  h.luck = (handLuck(st, h)) + lp
  h.bet, h.doubled = h.bet * 2, true
  hitHand(st, c, h)
  h.done = true
  advance(self, st, c)
  return true
end

function TCF:BJSplit()
  if not self:BJCanSplit() then return false end
  local st, c = self:BJState(), self:CasinoData()
  local h = st.hands[1]
  local lp = self:CasinoLuckyPart(h.bet)   -- (1.9.0) the second hand's own lucky part
  self:CasinoVeil("blackjack")
  if not self:CasinoBet(h.bet, "blackjack", true, lp) then return false end
  local aces = cardValue(h.cards[1]) == 11
  h.luck = (handLuck(st, h))
  local h2 = { cards = { h.cards[2] }, bet = h.bet, split = true, luck = lp }
  h.cards, h.split = { h.cards[1] }, true
  st.hands[2] = h2
  st.split = true
  for _, x in ipairs({ h, h2 }) do
    hitHand(st, c, x)
    -- split aces get one card each
    if aces then x.done = true end
  end
  advance(self, st, c)
  return true
end

---------------------------------------------------------------- login: pay what was left owing
local ev = CreateFrame("Frame")
ev:RegisterEvent("PLAYER_LOGIN")
ev:SetScript("OnEvent", function()
  if TCF.db then TCF:CasinoCollect() end
end)

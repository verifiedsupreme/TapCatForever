-- TapCatForever: Solitaire (Klondike) in the Casino (1.9.2). The rules, saved games, the Daily Deal, Solitaire
-- levels and what they unlock. UI_Solitaire.lua draws the table; SolitaireBacks.lua lists the collection;
-- SolitaireDeals.lua holds the Daily Deals (tools/solitaire_deals.py, which has the same deal, plain player and
-- move order in Python). notes/1.9.2/hotfix.md (Solitaire) has the design and the numbers.
--
-- Solitaire is a skill game, not a bet: nothing is staked, and it pays only small, capped amounts (the first win
-- of each day's Daily Deal, 5 Daily wins in a week, and its achievements, once). It is not in TCF.CASINO_GAMES.
--
-- The rules (TCF.Sol, the engine):
--   Cards are the blackjack codes 1-52 (TCF.BJCard: rank (c - 1) % 13 + 1, suit 1-4 spades, hearts, clubs,
--   diamonds). A deal is TCF.SeededRandom(seed) and a Fisher-Yates shuffle, dealt the standard way.
--   A state: tab[1..7] = { down = {...}, up = {...} } (the last is the top), stock and waste (the last is the
--   top), f[1..4] (cards home per suit), passes (times the waste went back to the stock).
--   A move is 3 characters: from, to, count. Piles: "S" stock, "W" waste, "1".."7" the columns, "A".."D" the
--   foundations of suits 1-4; the count is "a" (1) .. "m" (13). "SWa" draws, "WSa" turns the waste over.
--   A face-down card left on top of a column turns over by itself.
--   A saved game is its seed and its moves (games[key].mv). It is played again through the rules when it loads
--   and after every Undo, so a saved board can't be edited into a win: a move that isn't legal ends the replay
--   there, and that game can't go on the realm board.
--
-- Modes: Easy (Draw 1, a deal the plain player wins), Classic (Draw 1, any deal), Hard (Draw 3, any deal), all
-- with unlimited passes and free Undo. One saved game each, and one for the Daily Deal.
--
-- The Daily Deal: one deal a day for everyone, by the realm's day D = floor(GetServerTime() / 86400) (UTC). The
-- weekday picks the tier (Monday and Tuesday Easy, Wednesday and Thursday Medium, Friday and Saturday Tricky, all
-- Draw 1; Sunday Expert, Draw 3) and the deal comes from that tier's list, counted in weeks from S.EPOCH (a
-- Monday), so each list lasts a year and then starts over. Only the first try of a day can go on the realm board;
-- a Hint adds 15 seconds and an Undo 5 to its time. The first win of each day's deal pays (once per D: daily.paidD
-- only moves forward, so the computer's clock changes nothing). A Daily started on D still counts for D, if it
-- is won by the next day.
local ADDON, TCF = ...
local floor, min, max, random = math.floor, math.min, math.max, math.random

local S = {}
TCF.Sol = S

S.MODES = {
  easy = { key = "easy", name = "Easy", draw = 1, xp = 10, desc = "Draw 1, a deal you can win" },
  classic = { key = "classic", name = "Classic", draw = 1, xp = 25, desc = "Draw 1, any deal" },
  hard = { key = "hard", name = "Hard", draw = 3, xp = 40, desc = "Draw 3, any deal" },
}
S.MODE_ORDER = { "easy", "classic", "hard" }
S.TIERS = {
  easy = { key = "easy", name = "Easy", draw = 1, xp = 0 },
  medium = { key = "medium", name = "Medium", draw = 1, xp = 15 },
  tricky = { key = "tricky", name = "Tricky", draw = 1, xp = 30 },
  expert = { key = "expert", name = "Expert", draw = 3, xp = 50 },
}
S.WEEKDAY_TIER = { "easy", "easy", "medium", "medium", "tricky", "tricky", "expert" }   -- Monday first
S.WEEKDAYS = { "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday" }
S.EPOCH = 20794               -- Monday 7 December 2026, as a UTC day number (the Daily Deal's first week)
S.DAILY_XP = 60               -- the first win of a day's Daily Deal (and the tier's xp), in place of the mode's
S.REPLAY_XP = 10              -- a Daily Deal won again (practice)
S.DAILY_COINS = 25            -- the first win of each day's Daily Deal
S.WEEK_COINS, S.WEEK_WINS = 50, 5   -- the first time a week (Monday to Sunday, by D) reaches 5 Daily wins
S.LOSS_XP, S.LOSS_MIN_HOME, S.LOSS_PER_DAY = 3, 10, 10   -- a lost game with 10 cards home: 3 XP, 10 such a day
S.MAX_LEVEL = 50
S.IDLE = 90                   -- seconds without a click before the table pauses (UI_Solitaire.lua)
S.HINT_SECS, S.UNDO_SECS = 15, 5    -- added to the Daily Deal's time
S.MIN_SECS, S.SECS_PER_MOVE = 30, 0.25
S.MIN_MOVES = { [1] = 76, [3] = 60 } -- 52 cards home and the stock drawn once (24 draws, or 8 of 3)
S.PRACTICE_BASE = 1073741824  -- 2^30: practice games' seeds start here (the Daily Deals' are below)
S.EASY_TRIES = 30
S.GREEDY_STEPS = 4000
S.MAX_MOVES = 2500            -- moves kept in a saved game (more than any real game needs)
S.HIST = 30                   -- Daily Deals kept in the history
S.MAX_BOARD_SECS = 86400      -- (1.9.3) a fastest win slower than a day stays off the realm board
S.MAX_RUN = 100000            -- (1.9.3) the most wins in a row the realm board takes

local function serverNow()
  if GetServerTime then
    local ok, t = pcall(GetServerTime)
    if ok and type(t) == "number" and not (TCF.IsSecret and TCF.IsSecret(t)) and t > 0 then return t end
  end
  return time()
end
S.Now = serverNow

local function int(v, lo, hi)
  v = tonumber(v)
  if not v or v ~= v or v == math.huge or v == -math.huge then v = lo or 0 end
  v = floor(v)
  if lo and v < lo then v = lo end
  if hi and v > hi then v = hi end
  return v
end
local function num(v, lo, hi)
  v = tonumber(v)
  if not v or v ~= v or v == math.huge or v == -math.huge then v = lo or 0 end
  if lo and v < lo then v = lo end
  if hi and v > hi then v = hi end
  return v
end
local function tbl(t) return type(t) == "table" and t or {} end

---------------------------------------------------------------- days
function S.Day(t) return floor((t or serverNow()) / 86400) end
function S.Weekday(D) return (D + 3) % 7 end            -- 0 = Monday (day 0, 1 January 1970, was a Thursday)
function S.Week(D) return floor((D - S.EPOCH) / 7) end
function S.DailyTier(D) return S.WEEKDAY_TIER[S.Weekday(D) + 1] end
function S.SecondsToNewDay(t) t = t or serverNow(); return 86400 - (floor(t) % 86400) end

-- the Daily Deal of day D: seed, par, tier key, draw (nil when there are no deals)
function S.DailyDeal(D)
  local tier = S.DailyTier(D)
  local list = TCF.SOL_DEALS and TCF.SOL_DEALS[tier]
  if type(list) ~= "table" or #list == 0 then return nil end
  local wd = S.Weekday(D)
  local per = tier == "expert" and 1 or 2
  local slot = tier == "expert" and 0 or wd % 2
  local idx = (S.Week(D) * per + slot) % #list + 1
  local e = list[idx]
  return e[1], e[2], tier, S.TIERS[tier].draw, idx
end

---------------------------------------------------------------- cards and moves
local function rank(c) return (c - 1) % 13 + 1 end
local function suit(c) return floor((c - 1) / 13) + 1 end
local function isRed(c) local s = floor((c - 1) / 13) + 1; return s == 2 or s == 4 end
local function fits(c, onto) return rank(c) == rank(onto) - 1 and isRed(c) ~= isRed(onto) end
S.Rank, S.Suit, S.Red, S.Fits = rank, suit, isRed, fits

-- pile ids: 1-7 the columns, 11-14 the foundations (suit + 10), 20 the stock, 21 the waste
local STOCK, WASTE = 20, 21
S.STOCK, S.WASTE = STOCK, WASTE
local CH, ID = { [STOCK] = "S", [WASTE] = "W" }, {}
for i = 1, 7 do CH[i] = tostring(i) end
for s = 1, 4 do CH[10 + s] = string.char(64 + s) end
for k, v in pairs(CH) do ID[v] = k end
local COUNT = {}
for n = 1, 13 do COUNT[n] = string.char(96 + n) end
local CODES = {}   -- from -> to -> n -> code (made once: no strings built while playing)
local function code(a, b, n)
  local ta = CODES[a]; if not ta then ta = {}; CODES[a] = ta end
  local tb = ta[b]; if not tb then tb = {}; ta[b] = tb end
  local c = tb[n]
  if not c then c = CH[a] .. CH[b] .. COUNT[n]; tb[n] = c end
  return c
end
S.Code = code
local PARSED = {}
function S.Parse(c)
  local p = PARSED[c]
  if p then return p[1], p[2], p[3] end
  if type(c) ~= "string" or #c ~= 3 then return nil end
  local a, b, n = ID[c:sub(1, 1)], ID[c:sub(2, 2)], c:byte(3) - 96
  if not a or not b or n < 1 or n > 13 then return nil end
  PARSED[c] = { a, b, n }
  return a, b, n
end
local parse = S.Parse
local DRAW, REDEAL = code(STOCK, WASTE, 1), code(WASTE, STOCK, 1)
S.DRAW, S.REDEAL = DRAW, REDEAL

function S.Shuffle(seed)
  local r = TCF.SeededRandom(seed)
  local d = {}
  for i = 1, 52 do d[i] = i end
  for i = 52, 2, -1 do
    local j = r(i)
    d[i], d[j] = d[j], d[i]
  end
  return d
end

function S.New(seed, draw)
  local d = S.Shuffle(seed)
  local st = { seed = seed, draw = draw == 3 and 3 or 1, tab = {}, stock = {}, waste = {}, f = { 0, 0, 0, 0 }, passes = 0, mv = {} }
  for i = 1, 7 do st.tab[i] = { down = {}, up = {} } end
  local k = 0
  for row = 1, 7 do
    for col = row, 7 do
      k = k + 1
      local t = st.tab[col]
      if col == row then t.up[1] = d[k] else t.down[#t.down + 1] = d[k] end
    end
  end
  for i = k + 1, 52 do st.stock[#st.stock + 1] = d[i] end
  return st
end

function S.Copy(st)
  local o = { seed = st.seed, draw = st.draw, tab = {}, f = { st.f[1], st.f[2], st.f[3], st.f[4] }, passes = st.passes, mv = {} }
  local function cp(a) local b = {}; for i = 1, #a do b[i] = a[i] end; return b end
  for i = 1, 7 do o.tab[i] = { down = cp(st.tab[i].down), up = cp(st.tab[i].up) } end
  o.stock, o.waste = cp(st.stock), cp(st.waste)
  return o
end

function S.Home(st) return st.f[1] + st.f[2] + st.f[3] + st.f[4] end
function S.Won(st) return S.Home(st) == 52 end
function S.AnyDown(st)
  for i = 1, 7 do if #st.tab[i].down > 0 then return true end end
  return false
end
-- a finished board (TestTools' "win this game now")
function S.Solved(seed, draw)
  local st = S.New(seed, draw)
  for i = 1, 7 do st.tab[i] = { down = {}, up = {} } end
  st.stock, st.waste, st.f = {}, {}, { 13, 13, 13, 13 }
  return st
end

-- the card a move takes first (its run's bottom card), or nil
local function moving(st, a, n)
  if a == WASTE then return n == 1 and st.waste[#st.waste] or nil end
  if a >= 1 and a <= 7 then
    local up = st.tab[a].up
    if n > #up then return nil end
    return up[#up - n + 1]
  end
  if a >= 11 and a <= 14 then
    local s = a - 10
    if n ~= 1 or st.f[s] < 1 then return nil end
    return (s - 1) * 13 + st.f[s]
  end
  return nil
end
S.Moving = moving

-- can the move be made now? (true, or false)
function S.Check(st, c)
  local a, b, n = parse(c)
  if not a then return false end
  if a == STOCK then return b == WASTE and n == 1 and #st.stock > 0 end
  if a == WASTE and b == STOCK then
    return n == 1 and #st.stock == 0 and #st.waste > 0 and (not st.maxPasses or st.passes + 1 < st.maxPasses)
  end
  if a == b then return false end
  local card = moving(st, a, n)
  if not card then return false end
  if b >= 11 and b <= 14 then
    return n == 1 and (a <= 7 or a == WASTE) and suit(card) == b - 10 and st.f[b - 10] == rank(card) - 1
  end
  if b >= 1 and b <= 7 then
    local t = st.tab[b]
    if #t.up > 0 then return fits(card, t.up[#t.up]) end
    return #t.down == 0 and rank(card) == 13
  end
  return false
end

local function put(st, b, card)
  if b >= 11 then st.f[b - 10] = st.f[b - 10] + 1
  else local up = st.tab[b].up; up[#up + 1] = card end
end

-- make a (legal) move in place; returns what Undo needs (a number: draws taken, or 1 when a card turned over)
function S.Do(st, c)
  local a, b, n = parse(c)
  if a == STOCK then
    local k = min(st.draw, #st.stock)
    for _ = 1, k do st.waste[#st.waste + 1] = st.stock[#st.stock]; st.stock[#st.stock] = nil end
    return k
  end
  if a == WASTE and b == STOCK then
    while #st.waste > 0 do st.stock[#st.stock + 1] = st.waste[#st.waste]; st.waste[#st.waste] = nil end
    st.passes = st.passes + 1
    return 0
  end
  local flipped = 0
  if a == WASTE then
    local card = st.waste[#st.waste]; st.waste[#st.waste] = nil
    put(st, b, card)
  elseif a <= 7 then
    local t = st.tab[a]
    local up = t.up
    local first = #up - n + 1
    for i = first, #up do put(st, b, up[i]) end
    for i = #up, first, -1 do up[i] = nil end
    if #up == 0 and #t.down > 0 then up[1] = t.down[#t.down]; t.down[#t.down] = nil; flipped = 1 end
  else
    local s = a - 10
    local card = (s - 1) * 13 + st.f[s]
    st.f[s] = st.f[s] - 1
    put(st, b, card)
  end
  return flipped
end

-- take back a move S.Do just made (info: what it returned)
function S.UnDo(st, c, info)
  local a, b, n = parse(c)
  if a == STOCK then
    for _ = 1, info do st.stock[#st.stock + 1] = st.waste[#st.waste]; st.waste[#st.waste] = nil end
    return
  end
  if a == WASTE and b == STOCK then
    while #st.stock > 0 do st.waste[#st.waste + 1] = st.stock[#st.stock]; st.stock[#st.stock] = nil end
    st.passes = st.passes - 1
    return
  end
  if a <= 7 and info == 1 then
    local t = st.tab[a]
    t.down[#t.down + 1] = t.up[1]; t.up[1] = nil
  end
  -- the cards back from b
  local cards = {}
  if b >= 11 then
    local s = b - 10
    cards[1] = (s - 1) * 13 + st.f[s]; st.f[s] = st.f[s] - 1
  else
    local up = st.tab[b].up
    local first = #up - n + 1
    for i = first, #up do cards[#cards + 1] = up[i] end
    for i = #up, first, -1 do up[i] = nil end
  end
  for _, card in ipairs(cards) do
    if a == WASTE then st.waste[#st.waste + 1] = card else put(st, a, card) end
  end
end

-- a player's move: checked, made and written down. Returns true when it was legal.
function S.Play(st, c)
  if not S.Check(st, c) then return false end
  S.Do(st, c)
  st.mv[#st.mv + 1] = c
  return true
end

-- every move worth trying, best first (the order of tools/solitaire_deals.py's Klondike.moves):
-- codes and their priorities (0, 1 cards home; 2 a run that turns a card over; 3 a king to an empty column that
-- turns a card over; 4 other runs, or part of a run that frees a card for home; 5 the waste card to a column;
-- 6 draw; 7 turn the waste over; 8 a card back from home)
local bucket = {}
for i = 1, 9 do bucket[i] = {} end
function S.Moves(st)
  for i = 1, 9 do local bk = bucket[i]; for j = #bk, 1, -1 do bk[j] = nil end end
  local function add(pr, c) local bk = bucket[pr + 1]; bk[#bk + 1] = c end
  local tab, f, waste = st.tab, st.f, st.waste
  if #waste > 0 then
    local c = waste[#waste]
    if f[suit(c)] == rank(c) - 1 then add(0, code(WASTE, 10 + suit(c), 1)) end
  end
  for i = 1, 7 do
    local t = tab[i]
    local u = t.up
    if #u > 0 then
      local c = u[#u]
      if f[suit(c)] == rank(c) - 1 then add((#u == 1 and #t.down > 0) and 1 or 0, code(i, 10 + suit(c), 1)) end
    end
  end
  for i = 1, 7 do
    local t = tab[i]
    local u, dn = t.up, #t.down > 0
    for k = 1, #u do
      local c = u[k]
      local whole = k == 1
      local ok = true
      if not whole then
        local under = u[k - 1]
        if f[suit(under)] ~= rank(under) - 1 then ok = false end
      end
      if ok then
        local cnt = #u - k + 1
        for j = 1, 7 do
          if j ~= i then
            local t2 = tab[j]
            if #t2.up > 0 then
              if fits(c, t2.up[#t2.up]) then add((whole and dn) and 2 or 4, code(i, j, cnt)) end
            elseif #t2.down == 0 and rank(c) == 13 and not (whole and not dn) then
              add(3, code(i, j, cnt))
              break   -- one empty column is as good as another
            end
          end
        end
      end
    end
  end
  if #waste > 0 then
    local c = waste[#waste]
    for j = 1, 7 do
      local t2 = tab[j]
      if #t2.up > 0 and fits(c, t2.up[#t2.up]) then add(5, code(WASTE, j, 1))
      elseif #t2.up == 0 and #t2.down == 0 and rank(c) == 13 then add(5, code(WASTE, j, 1)); break end
    end
  end
  if #st.stock > 0 then add(6, DRAW)
  elseif #waste > 0 and (not st.maxPasses or st.passes + 1 < st.maxPasses) then add(7, REDEAL) end
  for s = 1, 4 do
    if f[s] >= 3 then
      local c = (s - 1) * 13 + f[s]
      for j = 1, 7 do
        local t2 = tab[j]
        if #t2.up > 0 and fits(c, t2.up[#t2.up]) then add(8, code(10 + s, j, 1)) end
      end
    end
  end
  local codes, prs = {}, {}
  for pr = 0, 8 do
    for _, c in ipairs(bucket[pr + 1]) do codes[#codes + 1] = c; prs[#prs + 1] = pr end
  end
  return codes, prs
end

-- a state as a string, the columns in any order (two states that differ only by which column is where are one)
local CARD_CH = {}
for c = 1, 52 do CARD_CH[c] = string.char(64 + c) end
local cols, parts = {}, {}
local function cardsStr(list)
  local n = #list
  if n == 0 then return "" end
  for i = 1, n do parts[i] = CARD_CH[list[i]] end
  for i = #parts, n + 1, -1 do parts[i] = nil end
  return table.concat(parts, "", 1, n)
end
function S.Key(st)
  for i = 1, 7 do cols[i] = cardsStr(st.tab[i].down) .. "|" .. cardsStr(st.tab[i].up) end
  table.sort(cols)
  return table.concat(cols, "/") .. "#" .. cardsStr(st.stock) .. "#" .. cardsStr(st.waste) .. "#" ..
    st.f[1] .. "." .. st.f[2] .. "." .. st.f[3] .. "." .. st.f[4]
end

-- The plain player (tools/solitaire_deals.py greedy): each turn the first move, in S.Moves' order, that leads
-- somewhere it has not been (never a card back from home). It never looks under a face-down card.
-- Plays st itself; returns won, cards home, and the moves it made.
function S.GreedyFrom(st, steps)
  local seen, plan = {}, {}
  for _ = 1, steps or S.GREEDY_STEPS do
    if S.Home(st) == 52 then break end
    local codes, prs = S.Moves(st)
    local chosen
    for i = 1, #codes do
      if prs[i] ~= 8 then
        local c = codes[i]
        local info = S.Do(st, c)
        local k = S.Key(st)
        S.UnDo(st, c, info)
        if not seen[k] then chosen = c; break end
      end
    end
    if not chosen then break end
    seen[S.Key(st)] = true
    S.Do(st, chosen)
    plan[#plan + 1] = chosen
  end
  return S.Home(st) == 52, S.Home(st), plan
end
function S.Greedy(seed, draw, steps) return S.GreedyFrom(S.New(seed, draw), steps) end
TCF.SolGreedy = S.Greedy

-- the moves of a saved game played again from its deal: the state, and true when a move wasn't legal (the game
-- is then cut back to the moves before it)
function S.Replay(seed, draw, mv)
  local st = S.New(seed, draw)
  if type(mv) ~= "string" then return st, mv ~= nil end
  for i = 1, #mv - 2, 3 do
    if not S.Play(st, mv:sub(i, i + 2)) then return st, true end
  end
  return st, (#mv % 3) ~= 0
end

-- every state a game has been in (its keys), for the hint
function S.HistoryKeys(seed, draw, mv)
  local st = S.New(seed, draw)
  local seen = { [S.Key(st)] = true }
  for i = 1, #(mv or "") - 2, 3 do
    if not S.Play(st, mv:sub(i, i + 2)) then break end
    seen[S.Key(st)] = true
  end
  return seen
end

-- A hint: a move that helps (a card home, a run that turns a card over, the waste card into play, part of a run
-- that frees a card for home), never one back to a board already seen. "stock" when only the stock is left to try,
-- nil when nothing helps. It looks only at what the player can see.
function S.Hint(st, seen)
  local codes, prs = S.Moves(st)
  local order = { 0, 1, 2, 3, 5, 4 }
  for _, want in ipairs(order) do
    for i = 1, #codes do
      if prs[i] == want then
        local c = codes[i]
        local ok = true
        if want == 4 then   -- only part of a run (a whole run with nothing under it just moves house)
          local a, _, n = parse(c)
          ok = a >= 1 and a <= 7 and n < #st.tab[a].up
        end
        if ok then
          local info = S.Do(st, c)
          local k = S.Key(st)
          S.UnDo(st, c, info)
          if not (seen and seen[k]) then return c end
        end
      end
    end
  end
  for i = 1, #codes do
    if prs[i] == 6 or prs[i] == 7 then
      local info = S.Do(st, codes[i])
      local k = S.Key(st)
      S.UnDo(st, codes[i], info)
      if not (seen and seen[k]) then return "stock", codes[i] end
    end
  end
  return nil
end

-- Finish: with no card face down, the moves that play every card home (the plain player from here), or nil
function S.FinishPlan(st)
  if S.Won(st) or S.AnyDown(st) then return nil end
  local won, _, plan = S.GreedyFrom(S.Copy(st), 1000)
  return won and plan or nil
end

-- where a double-click (or right-click) sends the cards from pile a (n of them): home, else the best column
-- (one that has cards, then an empty one for a king). nil when they can go nowhere.
function S.SendTo(st, a, n)
  if a >= 11 and a <= 14 then return nil end   -- (a card at home stays there)
  local card = moving(st, a, n)
  if not card then return nil end
  if n == 1 and (a <= 7 or a == WASTE) then
    local s = suit(card)
    if st.f[s] == rank(card) - 1 then return code(a, 10 + s, 1) end
  end
  local empty
  for j = 1, 7 do
    if j ~= a then
      local t = st.tab[j]
      if #t.up > 0 then
        if fits(card, t.up[#t.up]) then return code(a, j, n) end
      elseif #t.down == 0 and rank(card) == 13 and not empty then
        -- (a king already alone at the top of a column stays where it is)
        if not (a >= 1 and a <= 7 and #st.tab[a].down == 0 and n == #st.tab[a].up) then empty = j end
      end
    end
  end
  return empty and code(a, empty, n) or nil
end

-- a card that can safely go home now: both foundations of the other colour are no more than one rank behind
local function safeHome(st, card)
  local r, s = rank(card), suit(card)
  if st.f[s] ~= r - 1 then return false end
  if r <= 2 then return true end
  local red = isRed(card)
  for os = 1, 4 do
    local other = os == 2 or os == 4
    if other ~= red and st.f[os] < r - 1 then return false end
  end
  return true
end
-- the moves that send every safe card home (right-click on the felt)
function S.SafeMoves(st)
  local c2 = S.Copy(st)
  local out = {}
  for _ = 1, 60 do
    local found
    local w = c2.waste[#c2.waste]
    if w and safeHome(c2, w) then found = code(WASTE, 10 + suit(w), 1) end
    if not found then
      for i = 1, 7 do
        local u = c2.tab[i].up
        local c = u[#u]
        if c and safeHome(c2, c) then found = code(i, 10 + suit(c), 1); break end
      end
    end
    if not found then break end
    S.Do(c2, found)
    out[#out + 1] = found
  end
  return out
end

---------------------------------------------------------------- levels
function S.LevelCost(L) return 40 + 15 * L end
-- level, XP into it, XP the level needs (0 at the cap)
function S.LevelFor(xp)
  xp = max(0, floor(tonumber(xp) or 0))
  local L, used = 1, 0
  while L < S.MAX_LEVEL do
    local c = S.LevelCost(L)
    if xp < used + c then break end
    used = used + c
    L = L + 1
  end
  return L, xp - used, L < S.MAX_LEVEL and S.LevelCost(L) or 0
end
function S.XPFor(level)
  local t = 0
  for L = 1, min(S.MAX_LEVEL, level) - 1 do t = t + S.LevelCost(L) end
  return t
end

---------------------------------------------------------------- formatting
function TCF.SolClock(secs)
  secs = max(0, floor(tonumber(secs) or 0))
  if secs >= 3600 then return string.format("%d:%02d:%02d", floor(secs / 3600), floor(secs / 60) % 60, secs % 60) end
  return string.format("%d:%02d", floor(secs / 60), secs % 60)
end
function TCF.SolUntil(secs)
  secs = max(0, floor(secs))
  local h, m = floor(secs / 3600), floor(secs / 60) % 60
  if h > 0 then return string.format("%dh %dm", h, m) end
  return string.format("%dm", max(1, m))
end
local CARD_NAMES = { "ace", "2", "3", "4", "5", "6", "7", "8", "9", "10", "jack", "queen", "king" }
function TCF.SolCardName(c)
  return CARD_NAMES[rank(c)] .. " of " .. TCF.BJ_SUITS[suit(c)]
end

---------------------------------------------------------------- the save
local STAT_FIELDS = { "played", "won", "streak", "best", "bestT", "bestM", "totalT", "home", "undos", "hints", "finishes" }
local CNT_FIELDS = { "wins", "gameWins", "easyWins", "classicWins", "hardWins", "run", "bestRun", "hardRun", "hardBestRun",
  "noUndo", "clean", "under180", "under90", "fewPasses", "night", "finishes", "dayD", "dayN", "bestDay", "lossD", "lossN" }
local DAILY_FIELDS = { "paidD", "weekPaid", "triesD", "tries", "wins", "days", "streak", "bestStreak", "lastWonD",
  "expertWins", "trickyWins", "fullWeeks", "bestWeek", "bestT", "lastPlayedD" }
S.STAT_FIELDS = STAT_FIELDS

local function validRecord(g)
  if type(g) ~= "table" then return nil end
  local seed = tonumber(g.seed)
  if not seed or seed ~= floor(seed) or seed < 1 or seed >= 2147483647 then return nil end
  if type(g.mv) ~= "string" or #g.mv > S.MAX_MOVES * 3 or g.mv:find("[^%w]") then g.mv = "" end
  g.seed = seed
  g.draw = g.draw == 3 and 3 or 1
  g.t = num(g.t, 0, 1e7)
  g.undo, g.hint, g.fin = int(g.undo, 0, 1e6), int(g.hint, 0, 1e6), int(g.fin, 0, S.MAX_MOVES)
  g.boardTry = g.boardTry == true or nil
  -- moved: a move was ever made (Undo back to none still leaves a loss behind); t0: the server time the clock
  -- counts from since the first move; rd: times the waste went back to the stock, Undo or not
  g.moved = (g.moved == true or #g.mv > 0) or nil
  if g.t0 ~= nil then g.t0 = tonumber(g.t0) and num(g.t0, 0, 4e9) or nil end
  g.rd = int(g.rd, 0, 1e6)
  g.boost, g.void, g.won, g.started = g.boost == true or nil, g.void == true or nil, g.won == true or nil, g.started == true or nil
  -- (1.9.3) late: its first move came in a later session than its deal (SolMove), so it never sets a fastest win
  g.late = g.late == true or nil
  if g.D ~= nil then g.D = int(g.D, 0, 1e7) end
  return g
end

-- TCF.db.solitaire: account-wide (like the Casino's), made and repaired on first use
function TCF:SolData()
  local db = self.db
  local s = db.solitaire
  if type(s) ~= "table" then s = {}; db.solitaire = s end
  if S.checked == s then return s end   -- (repaired once per load: it is read every frame while the table shows)
  s.v = 1
  if not (S.MODES[s.mode] or s.mode == "daily") then s.mode = nil end
  if not TCF.SOL_BACK_BY_KEY[s.back or ""] then s.back = "luckypaw" end
  if not TCF.SOL_FRONT_BY_KEY[s.front or ""] then s.front = "classic" end
  if not TCF.SOL_FELT_BY_KEY[s.felt or ""] then s.felt = "green" end
  if s.bjBack == nil then s.bjBack = true end
  s.bjBack = s.bjBack and true or false
  s.xp = int(s.xp, 0, 1e9)
  s.level = S.LevelFor(s.xp)
  s.games = tbl(s.games)
  for k, g in pairs(s.games) do
    if not (S.MODES[k] or k == "daily") then s.games[k] = nil else s.games[k] = validRecord(g) end
    -- a Daily Deal that isn't its day's deal (an edited save) plays on, but never for the realm board
    local r = s.games[k]
    if r and k == "daily" then
      local seed, _, _, draw = S.DailyDeal(r.D or -1)
      if not r.D or seed ~= r.seed or draw ~= r.draw then r.void, r.boardTry = true, nil end
    end
  end
  s.stats = tbl(s.stats)
  for _, k in ipairs({ "easy", "classic", "hard", "daily" }) do
    local st = tbl(s.stats[k]); s.stats[k] = st
    for _, f in ipairs(STAT_FIELDS) do st[f] = int(st[f], 0, 1e9) end
  end
  s.cnt = tbl(s.cnt)
  for _, f in ipairs(CNT_FIELDS) do s.cnt[f] = int(s.cnt[f], 0, 1e9) end
  local d = tbl(s.daily); s.daily = d
  for _, f in ipairs(DAILY_FIELDS) do d[f] = int(d[f], 0, 1e9) end
  d.won = tbl(d.won); d.weekWins = tbl(d.weekWins)
  d.hist = tbl(d.hist)
  for i = #d.hist, 1, -1 do
    local h = d.hist[i]
    if type(h) ~= "table" or not tonumber(h.D) then table.remove(d.hist, i) end
  end
  while #d.hist > S.HIST do table.remove(d.hist, 1) end
  if type(d.board) ~= "table" or not tonumber(d.board.D) then d.board = nil
  elseif type(d.board.who) ~= "string" then d.board.who = nil end
  if type(s.who) ~= "string" or s.who == "" then s.who = nil end
  -- (1.9.3) the realm board's own records (Leaderboard.lua field 10): only fair wins write them (SolWin), and an
  -- edited save that holds an impossible one loses it here
  local bb = tbl(s.bests); s.bests = bb
  for _, k in ipairs(S.MODE_ORDER) do
    local r = bb[k]
    if type(r) ~= "table" or not S.ModeBoardOK(S.MODES[k].draw, r.s, r.m) then bb[k] = nil else bb[k] = { s = floor(r.s), m = floor(r.m) } end
  end
  bb.run, bb.runNow = int(bb.run, 0, S.MAX_RUN), int(bb.runNow, 0, S.MAX_RUN)
  if bb.run > s.cnt.gameWins then bb.run = s.cnt.gameWins end
  -- (a Classic or a Hard record is a win of its own, so it needs as many Classic and Hard wins)
  if s.cnt.gameWins < (bb.classic and 1 or 0) + (bb.hard and 1 or 0) then bb.hard = nil end
  if s.cnt.gameWins < (bb.classic and 1 or 0) then bb.classic = nil end
  if bb.runNow > bb.run then bb.runNow = bb.run end
  s.backs, s.felts = tbl(s.backs), tbl(s.felts)
  for _, b in ipairs(TCF.SOL_BACKS) do if b.start and not s.backs[b.key] then s.backs[b.key] = 1 end end
  for _, f in ipairs(TCF.SOL_FELTS) do if f.start and not s.felts[f.key] then s.felts[f.key] = 1 end end
  if not s.backs[s.back] then s.back = "luckypaw" end
  if not s.felts[s.felt] then s.felt = "green" end
  S.live = S.live or {}
  S.checked = s
  return s
end
-- repair the save again on next use (after something outside changed it, a test or a reload)
function S.Recheck() S.checked = nil; S.live = {} end

---------------------------------------------------------------- counters
-- a counter the collection and achievements read (SolitaireBacks.lua stat = ...)
function TCF:SolCount(stat)
  local s = self:SolData()
  local d = s.daily
  if stat == "dailyWins" then return d.wins
  elseif stat == "dailyDays" then return d.days
  elseif stat == "dailyBestStreak" then return d.bestStreak
  elseif stat == "expertWins" then return d.expertWins
  elseif stat == "trickyWins" then return d.trickyWins
  elseif stat == "fullWeeks" then return d.fullWeeks
  elseif stat == "bestWeek" then return d.bestWeek
  elseif stat == "level" then return s.level
  elseif stat == "achievements" then
    local n, got = 0, self.db.achievements or {}
    for _, a in ipairs(S.ACHIEVEMENTS) do if got[a.id] then n = n + 1 end end
    return n
  end
  return s.cnt[stat] or 0
end

---------------------------------------------------------------- games
S.live = {}

local function practiceSeed() return S.PRACTICE_BASE + random(0, S.PRACTICE_BASE - 2) end

-- (1.9.3) the seed of each mode's game dealt in this session (never saved). A game that loads from the save with no
-- move yet could have been played through and closed without saving, so it was seen before: its first move marks it
-- late (SolMove) and it can't set a fastest win. A game saved after its first move keeps its clock from then (t0).
local dealtHere = {}
S.dealtHere = dealtHere

-- an Easy deal: a practice seed the plain player wins (tried in turn from a random one)
function S.EasySeed(start)
  local seed = start or practiceSeed()
  for _ = 1, S.EASY_TRIES do
    if S.Greedy(seed, 1) then return seed end
    seed = seed + 1
    if seed >= 2147483646 then seed = S.PRACTICE_BASE end
  end
  return seed
end

-- the live board of a saved game (played again from its moves the first time it is asked for)
function TCF:SolState(key)
  local s = self:SolData()
  local g = s.games[key]
  if not g then return nil end
  local st = S.live[key]
  if st and st.rec == g then return st, g end
  local bad
  if g.won and g.boost then st = S.Solved(g.seed, g.draw)
  else st, bad = S.Replay(g.seed, g.draw, g.mv) end
  if bad then
    -- cut back to what was legal: the game goes on, but never on the realm board
    g.mv = table.concat(st.mv)
    g.void, g.boardTry = true, nil
    g.fin = min(g.fin, #st.mv)
  end
  if g.won and not S.Won(st) and not g.boost then g.won = nil end
  if st.passes > (g.rd or 0) then g.rd = st.passes end
  st.rec = g
  S.live[key] = st
  return st, g
end

function TCF:SolMode()
  local s = self:SolData()
  return s.mode or "easy"
end

local function modeDraw(key, g)
  if key == "daily" then return g and g.draw or 1 end
  return S.MODES[key].draw
end

-- a game left unfinished (after at least one move) when another one is dealt in its place: a loss
local function abandon(self, key)
  local s = self:SolData()
  local g = s.games[key]
  if not g or g.won or not (g.moved or #g.mv > 0) then return false end
  local st = self:SolState(key)
  local home = st and S.Home(st) or 0
  local ss = s.stats[key]
  ss.played = ss.played + 1
  ss.streak = 0
  ss.totalT = ss.totalT + floor(g.t)
  ss.home = ss.home + home
  local c = s.cnt
  if key == "classic" or key == "hard" then
    c.run = 0
    if key == "hard" then c.hardRun = 0 end
    s.bests.runNow = 0
  end
  -- a few XP for a game that got somewhere
  if home >= S.LOSS_MIN_HOME and not g.boost then
    local today = S.Day()
    if c.lossD ~= today then c.lossD, c.lossN = today, 0 end
    if c.lossN < S.LOSS_PER_DAY then
      c.lossN = c.lossN + 1
      self:SolAddXP(S.LOSS_XP)
    end
  end
  return true
end

-- Deal a new game of a mode ("easy", "classic", "hard"), or the same Daily Deal again ("daily": a restart, which
-- is practice: only a day's first try can go on the realm board). Returns the board.
function TCF:SolNewGame(key)
  local s = self:SolData()
  key = key or self:SolMode()
  if key == "daily" then
    local g = s.games.daily
    if not g then return self:SolPlayDaily() end
    abandon(self, "daily")
    local d = s.daily
    if d.triesD == g.D then d.tries = d.tries + 1 end
    s.games.daily = { seed = g.seed, D = g.D, draw = g.draw, mv = "", t = 0, undo = 0, hint = 0, fin = 0, rd = 0 }
    s.mode = "daily"
    S.live.daily = nil
    self:MarkDirty()
    return self:SolState("daily")
  end
  if not S.MODES[key] then return nil end
  abandon(self, key)
  local seed = key == "easy" and S.EasySeed() or practiceSeed()
  s.games[key] = { seed = seed, draw = S.MODES[key].draw, mv = "", t = 0, undo = 0, hint = 0, fin = 0, rd = 0 }
  dealtHere[key] = seed
  s.mode = key
  S.live[key] = nil
  self:MarkDirty()
  return self:SolState(key)
end

-- switch to a mode: its saved game, or a new one
function TCF:SolSetMode(key)
  local s = self:SolData()
  if key == "daily" then
    if s.games.daily then s.mode = "daily"; return self:SolState("daily") end
    return self:SolPlayDaily()
  end
  if not S.MODES[key] then return nil end
  s.mode = key
  if s.games[key] then return self:SolState(key) end
  return self:SolNewGame(key)
end

-- today's Daily Deal: { D, seed, par, tier, draw, played (a game of it exists), won, paid, tries, left (seconds) }
function TCF:SolDailyInfo()
  local s = self:SolData()
  local now = serverNow()
  local D = S.Day(now)
  local seed, par, tier, draw = S.DailyDeal(D)
  local d = s.daily
  local g = s.games.daily
  return { D = D, seed = seed, par = par, tier = tier, draw = draw, weekday = S.WEEKDAYS[S.Weekday(D) + 1],
    played = (g and g.D == D) and true or false, won = d.won[D] and true or false, paid = d.paidD >= D,
    tries = d.triesD == D and d.tries or 0, left = S.SecondsToNewDay(now),
    streak = (d.lastWonD >= D - 1) and d.streak or 0, game = g }
end

-- Play on the Daily Deal box: today's deal (the one in progress, if it is today's)
function TCF:SolPlayDaily()
  local s = self:SolData()
  local D = S.Day()
  local seed, _, _, draw = S.DailyDeal(D)
  if not seed then return nil end
  local g = s.games.daily
  if g and g.D == D then s.mode = "daily"; return self:SolState("daily") end
  if g then abandon(self, "daily") end
  local d = s.daily
  if d.triesD ~= D then d.triesD, d.tries = D, 0 end
  d.tries = d.tries + 1
  if d.lastPlayedD ~= D then d.lastPlayedD = D; d.days = d.days + 1 end
  s.games.daily = { seed = seed, D = D, draw = draw, mv = "", t = 0, undo = 0, hint = 0, fin = 0, rd = 0, boardTry = d.tries == 1 or nil }
  -- the history keeps the day even if it is never won
  local h = d.hist
  if not (h[#h] and h[#h].D == D) then
    h[#h + 1] = { D = D }
    while #h > S.HIST do table.remove(h, 1) end
  end
  s.mode = "daily"
  S.live.daily = nil
  self:MarkDirty()
  self:SolCheckUnlocks()
  return self:SolState("daily")
end

-- the deal animation is over: the clock may run
function TCF:SolStarted(key)
  local _, g = self:SolState(key)
  if g and not g.started then g.started = true end
end

-- The first try of a Daily Deal (the realm board's) is timed by the realm's clock from the first move, window
-- open or not, paused or not: its time is never less than the seconds since then (plus what Hint and Undo add).
-- Other games only count while the table shows (SolTick), but Quick Paws and Lightning Paws need the seconds
-- since the first move to be short too (SolWin).
local function sinceFirst(g)
  return g.t0 and max(0, serverNow() - g.t0) or nil
end
local function catchUp(g)
  if not g or g.won or not g.boardTry or not g.t0 then return end
  local w = sinceFirst(g) + g.hint * S.HINT_SECS + g.undo * S.UNDO_SECS
  if w > g.t then g.t = min(1e7, w) end
end
S.SinceFirst = sinceFirst

-- the clock (UI_Solitaire.lua, while the table shows and isn't paused)
function TCF:SolTick(key, dt)
  local s = self:SolData()
  local g = s.games[key]
  if not g or g.won or not g.started then return end
  g.t = min(1e7, g.t + max(0, min(1, dt)))
  catchUp(g)
end

-- the time a game shows now (the Daily Deal's first try catches up with the realm's clock)
function TCF:SolClockNow(key)
  local s = self:SolData()
  local g = s.games[key]
  if not g then return 0 end
  catchUp(g)
  return g.t
end

-- the first try of today's Daily Deal is on (its clock runs whatever the window does)
function TCF:SolBoardClock(key)
  local s = self:SolData()
  local g = s.games[key]
  return (g and g.boardTry and not g.won and g.t0) and true or false
end

-- a move by the player (or by Finish: fin = true). Returns true, and the win's result when it won the game.
function TCF:SolMove(key, c, fin)
  local st, g = self:SolState(key)
  if not st or g.won then return false end
  if #st.mv >= S.MAX_MOVES then return false end
  if not S.Play(st, c) then return false end
  g.mv = g.mv .. c
  if fin then g.fin = g.fin + 1 end
  if c == REDEAL then g.rd = (g.rd or 0) + 1 end
  if not g.t0 then
    g.t0 = serverNow() - floor(g.t)
    if S.MODES[key] and dealtHere[key] ~= g.seed then g.late = true end
  end
  g.moved = true
  g.started = true
  local s = self:SolData()
  if not s.who and TCF.charKey then s.who = TCF.charKey end
  self:MarkDirty()
  if S.Won(st) then return true, self:SolWin(key) end
  return true
end

function TCF:SolUndo(key)
  local st, g = self:SolState(key)
  if not st or g.won or #g.mv < 3 or g.fin > 0 then return false end
  g.mv = g.mv:sub(1, -4)
  g.undo = g.undo + 1
  if key == "daily" then g.t = g.t + S.UNDO_SECS end
  local s = self:SolData()
  s.stats[key].undos = s.stats[key].undos + 1
  S.live[key] = nil
  self:MarkDirty()
  return true, self:SolState(key)
end

-- a hint: a move code, "stock" (and the stock's move), or nil when nothing helps
function TCF:SolHint(key)
  local st, g = self:SolState(key)
  if not st or g.won then return nil end
  g.hint = g.hint + 1
  if key == "daily" then g.t = g.t + S.HINT_SECS end
  local s = self:SolData()
  s.stats[key].hints = s.stats[key].hints + 1
  self:MarkDirty()
  return S.Hint(st, S.HistoryKeys(g.seed, g.draw, g.mv))
end

-- Finish: the moves that play every card home now, or nil (only when no card is face down)
function TCF:SolFinishPlan(key)
  local st, g = self:SolState(key)
  if not st or g.won then return nil end
  return S.FinishPlan(st)
end
function TCF:SolFinishUsed(key)
  local s = self:SolData()
  s.cnt.finishes = s.cnt.finishes + 1
  if s.stats[key] then s.stats[key].finishes = s.stats[key].finishes + 1 end
end

---------------------------------------------------------------- winning
-- the realm board's checks (the sender's and every receiver's): a time and move count a real game can have
function S.BoardOK(D, secs, moves, today)
  D, secs, moves = tonumber(D), tonumber(secs), tonumber(moves)
  if not (D and secs and moves) or D <= 0 then return false end
  today = today or S.Day()
  if D > today or D < today - 1 then return false end
  local draw = S.TIERS[S.DailyTier(D)].draw
  if moves < S.MIN_MOVES[draw] or moves > S.MAX_MOVES then return false end
  if secs < S.MIN_SECS or secs > 86400 * 2 then return false end
  -- (Finish plays up to 52 cards home on its own, so a receiver checks the moves past those)
  if secs < S.SECS_PER_MOVE * (moves - 52) then return false end
  return true
end

-- (1.9.3) the same for a fastest win of a mode (Draw 1 or Draw 3), any day: a won game draws the whole stock at
-- least once and plays 52 cards home, so it has at least S.MIN_MOVES moves
function S.ModeBoardOK(draw, secs, moves)
  secs, moves = tonumber(secs), tonumber(moves)
  local least = S.MIN_MOVES[draw]
  if not (least and secs and moves) then return false end
  if moves ~= floor(moves) or secs ~= floor(secs) then return false end
  if moves < least or moves > S.MAX_MOVES then return false end
  if secs < S.MIN_SECS or secs > S.MAX_BOARD_SECS then return false end
  if secs < S.SECS_PER_MOVE * (moves - 52) then return false end
  return true
end

local function hourNow()
  if GetGameTime then
    local ok, h = pcall(GetGameTime)
    if ok and type(h) == "number" and not (TCF.IsSecret and TCF.IsSecret(h)) then return h end
  end
  local t = date and date("*t")
  return t and t.hour or 12
end

-- a game is won: stats, XP, the Daily Deal's rewards, unlocks. Returns { xp, coins, daily, first, level, gained,
-- backs = { names }, secs, moves }
function TCF:SolWin(key)
  local s = self:SolData()
  local st, g = self:SolState(key)
  if not g or g.won then return nil end
  catchUp(g)
  g.won = true
  local secs, moves = floor(g.t), #g.mv / 3
  -- (Quick Paws: the clock and the seconds since the first move, so closing the window to think doesn't help)
  local fast = max(secs, floor(sinceFirst(g) or secs))
  if TCF.charKey then s.who = TCF.charKey end
  local hand = moves - g.fin
  local out = { xp = 0, coins = 0, secs = secs, moves = moves, key = key }
  local c = s.cnt
  local today = S.Day()
  c.wins = c.wins + 1
  if hourNow() < 4 then c.night = c.night + 1 end
  local ss = s.stats[key]
  ss.played, ss.won = ss.played + 1, ss.won + 1
  ss.streak = ss.streak + 1
  ss.best = max(ss.best, ss.streak)
  if ss.bestT == 0 or secs < ss.bestT then ss.bestT = secs end
  if ss.bestM == 0 or moves < ss.bestM then ss.bestM = moves end
  ss.totalT = ss.totalT + secs
  ss.home = ss.home + 52
  if key == "daily" then
    local d = s.daily
    local D = g.D or today
    local tier = S.DailyTier(D)
    out.daily, out.tier = true, tier
    if not d.won[D] and D >= today - 1 and not g.boost then
      out.first = true
      d.won[D] = true
      d.wins = d.wins + 1
      out.xp = S.DAILY_XP + S.TIERS[tier].xp
      if D == d.lastWonD + 1 then d.streak = d.streak + 1 elseif D > d.lastWonD then d.streak = 1 end
      d.lastWonD = max(d.lastWonD, D)
      d.bestStreak = max(d.bestStreak, d.streak)
      if tier == "expert" then d.expertWins = d.expertWins + 1 elseif tier == "tricky" then d.trickyWins = d.trickyWins + 1 end
      local w = S.Week(D)
      local wk = tostring(w)
      d.weekWins[wk] = int(d.weekWins[wk], 0, 7) + 1
      d.bestWeek = max(d.bestWeek, d.weekWins[wk])
      if d.weekWins[wk] == 7 then d.fullWeeks = d.fullWeeks + 1 end
      if D > d.paidD then
        d.paidD = D
        out.coins = out.coins + S.DAILY_COINS
      end
      if d.weekWins[wk] >= S.WEEK_WINS and (d.weekPaid == 0 or w + 100000 > d.weekPaid) then
        -- (weekPaid is stored as week + 100000, so 0 means never; it only moves forward)
        d.weekPaid = w + 100000
        out.coins = out.coins + S.WEEK_COINS
        out.week = true
      end
      -- the realm board: the day's first try, never a game a test boost touched or that didn't replay
      if g.boardTry and not g.void and S.BoardOK(D, secs, moves, today) and secs >= S.SECS_PER_MOVE * hand then
        d.board = { D = D, s = secs, m = moves, who = TCF.charKey }
        out.board = true
      end
      -- (old days drop out of the won list and the weeks)
      for k in pairs(d.won) do if type(k) ~= "number" or k < today - 14 then d.won[k] = nil end end
      for k in pairs(d.weekWins) do if (tonumber(k) or -1e9) < w - 2 then d.weekWins[k] = nil end end
    elseif not g.boost then
      out.xp = S.REPLAY_XP
    end
    if d.bestT == 0 or secs < d.bestT then d.bestT = secs end
    local h = d.hist
    for i = #h, 1, -1 do
      if h[i].D == D then
        local e = h[i]
        if not e.won or secs < (e.s or 1e9) then e.won, e.s, e.m = true, secs, moves end
        break
      end
    end
  else
    local mode = S.MODES[key]
    out.xp = g.boost and 0 or mode.xp
    -- (1.9.3) the realm board's fastest win (timed like Quick Paws: the clock or the seconds since the first move,
    -- whichever is longer, and Hint and Undo add their seconds as on the Daily Deal) and clean win streak: never a
    -- game a test boost touched or that didn't replay, and no fastest win from a game seen in an earlier session
    local bb = s.bests
    local fair = not g.boost and not g.void
    local rec = min(1e7, fast + g.hint * S.HINT_SECS + g.undo * S.UNDO_SECS)
    out.rec = rec
    if fair and not g.late and S.ModeBoardOK(mode.draw, rec, moves) and rec >= S.SECS_PER_MOVE * hand then
      local r = bb[key]
      if not r or rec < r.s or (rec == r.s and moves < r.m) then bb[key] = { s = rec, m = moves }; out.best = true end
    end
    if key ~= "easy" then
      if fair then bb.runNow = min(S.MAX_RUN, bb.runNow + 1); bb.run = max(bb.run, bb.runNow) else bb.runNow = 0 end
    end
    if key == "easy" then c.easyWins = c.easyWins + 1
    else
      c.gameWins = c.gameWins + 1
      c.run = c.run + 1
      c.bestRun = max(c.bestRun, c.run)
      if c.dayD ~= today then c.dayD, c.dayN = today, 0 end
      c.dayN = c.dayN + 1
      c.bestDay = max(c.bestDay, c.dayN)
      if key == "classic" then c.classicWins = c.classicWins + 1
      else
        c.hardWins = c.hardWins + 1
        c.hardRun = c.hardRun + 1
        c.hardBestRun = max(c.hardBestRun, c.hardRun)
        -- through the stock at most 3 times: every redeal counts, even one taken back with Undo
        if max(g.rd or 0, st.passes) <= 2 then c.fewPasses = c.fewPasses + 1 end
      end
      if g.undo == 0 then c.noUndo = c.noUndo + 1 end
      if g.undo == 0 and g.hint == 0 then c.clean = c.clean + 1 end
      if fast < 180 then c.under180 = c.under180 + 1 end
      if fast < 90 then c.under90 = c.under90 + 1 end
    end
  end
  local before = s.level
  if out.xp > 0 then self:SolAddXP(out.xp, true) end
  out.level, out.gained = s.level, s.level - before
  if out.coins > 0 then self:AddCoins(out.coins) end
  out.backs = self:SolCheckUnlocks()
  if self.CheckAchievements then self:CheckAchievements() end
  out.backs = out.backs or {}
  for _, n in ipairs(self:SolCheckUnlocks() or {}) do out.backs[#out.backs + 1] = n end   -- (Emerald, after an achievement)
  -- (a new board time or record goes out with the next summary soon: Leaderboard.lua bigChange)
  self:MarkDirty()
  return out
end

-- add Solitaire XP (levels and what they unlock follow)
function TCF:SolAddXP(n, quiet)
  local s = self:SolData()
  local before = s.level
  s.xp = min(S.XPFor(S.MAX_LEVEL), s.xp + max(0, floor(n)))
  s.level = S.LevelFor(s.xp)
  if s.level > before then
    for L = before + 1, s.level do
      if not quiet or L == s.level then self:Print(string.format("Solitaire level %d.", L), true) end
    end
    if not quiet then self:SolCheckUnlocks() end
  end
  return s.level - before
end

-- the next level reward: "Calico back at 14" (nil at the cap)
function TCF:SolNextReward()
  local s = self:SolData()
  local best
  local function consider(L, text) if L > s.level and (not best or L < best[1]) then best = { L, text } end end
  for _, b in ipairs(TCF.SOL_BACKS) do if b.level then consider(b.level, b.name .. " back at " .. b.level) end end
  for _, f in ipairs(TCF.SOL_FELTS) do if f.level then consider(f.level, f.name .. " felt at " .. f.level) end end
  for _, t in ipairs(TCF.SOL_TITLES) do if t.level then consider(t.level, "the " .. t.title .. " title at " .. t.level) end end
  return best and best[2] or nil, best and best[1] or nil
end

-- is a collection entry (a back, felt or title) earned?
function TCF:SolEarned(e, owned)
  local s = self:SolData()
  if e.start then return true end
  if e.level then return s.level >= e.level end
  if e.stat then return self:SolCount(e.stat) >= (e.n or 1) end
  if e.all then
    for _, b in ipairs(TCF.SOL_BACKS) do if b ~= e and not (owned or s.backs)[b.key] then return false end end
    return true
  end
  return false
end

-- give every back, felt and title now earned; returns the names of new backs and felts (and prints them)
function TCF:SolCheckUnlocks(quiet)
  local s = self:SolData()
  local new = {}
  local t = time()
  for _, b in ipairs(TCF.SOL_BACKS) do
    if not s.backs[b.key] and not b.all and self:SolEarned(b) then
      s.backs[b.key] = t
      new[#new + 1] = b.name .. " back"
      if not quiet then self:Print(string.format("New card back: %s. Choose it in the Casino's Solitaire, under Collection.", b.name), true) end
    end
  end
  for _, b in ipairs(TCF.SOL_BACKS) do
    if b.all and not s.backs[b.key] and self:SolEarned(b) then
      s.backs[b.key] = t
      new[#new + 1] = b.name .. " back"
      if not quiet then self:Print(string.format("New card back: %s. Choose it in the Casino's Solitaire, under Collection.", b.name), true) end
    end
  end
  for _, f in ipairs(TCF.SOL_FELTS) do
    if not s.felts[f.key] and self:SolEarned(f) then
      s.felts[f.key] = t
      new[#new + 1] = f.name .. " felt"
      if not quiet then self:Print(string.format("New table felt: %s. Choose it in the Casino's Solitaire, under Collection.", f.name), true) end
    end
  end
  for _, ti in ipairs(TCF.SOL_TITLES) do
    if self:SolEarned(ti) and self.EarnTitle then self:EarnTitle(ti.title, quiet) end
  end
  return new
end

function TCF:SolOwnedCount()
  local s = self:SolData()
  local n = 0
  for _, b in ipairs(TCF.SOL_BACKS) do if s.backs[b.key] then n = n + 1 end end
  return n, #TCF.SOL_BACKS
end

-- choose a back, felt or front (owned ones only); returns true when it changed
function TCF:SolChoose(kind, key)
  local s = self:SolData()
  if kind == "back" and TCF.SOL_BACK_BY_KEY[key] and s.backs[key] then s.back = key
  elseif kind == "felt" and TCF.SOL_FELT_BY_KEY[key] and s.felts[key] then s.felt = key
  elseif kind == "front" and TCF.SOL_FRONT_BY_KEY[key] then s.front = key
  else return false end
  self:MarkDirty()
  if self.RefreshAll then self:RefreshAll() end
  return true
end

-- the back blackjack's cards show (Lucky Paw when the option is off)
function TCF:SolBlackjackBack()
  local s = self.db and type(self.db.solitaire) == "table" and self:SolData()
  if not s or not s.bjBack then return TCF.SolBackArt("luckypaw") end
  return TCF.SolBackArt(s.back)
end

---------------------------------------------------------------- the realm board (Leaderboard.lua field 9)
-- level, Classic and Hard wins, and today's (or yesterday's) first-try Daily Deal: D, seconds, moves (zeros without)
-- The save is the account's, the board's rows are characters': levelHere and dailyHere say whether this character
-- sends them (the one that last won a game, and the one that won the Daily Deal's first try), so the other
-- characters on the account don't show the same numbers again. Your own rows show on every character.
function TCF:SolLeaderStats()
  local s = self:SolData()
  local D, secs, moves = 0, 0, 0
  local b = s.daily.board
  if b and S.BoardOK(b.D, b.s, b.m) then D, secs, moves = b.D, b.s, b.m end
  local me = TCF.charKey
  local levelHere = not s.who or not me or s.who == me
  local dailyHere = not (b and b.who) or not me or b.who == me
  return s.level, s.cnt.gameWins, D, secs, moves, levelHere, dailyHere
end

-- (1.9.3) field 10: the fastest fair win of Easy, Classic and Hard (seconds and moves each, 0 and 0 without one) and
-- the best clean win streak of Classic and Hard: { eS, eM, cS, cM, hS, hM, run }, or nil when there is none yet
function TCF:SolBests()
  local s = self:SolData()
  local bb = s.bests
  local out, any = {}, false
  for i, k in ipairs(S.MODE_ORDER) do
    local r = bb[k]
    local ok = r and S.ModeBoardOK(S.MODES[k].draw, r.s, r.m)
    out[i * 2 - 1], out[i * 2] = ok and r.s or 0, ok and r.m or 0
    if ok then any = true end
  end
  out[7] = min(bb.run, s.cnt.gameWins, S.MAX_RUN)
  if out[7] > 0 then any = true end
  return any and out or nil
end

---------------------------------------------------------------- achievements (TCF.ACHIEVEMENTS, account-wide)
S.ACHIEVEMENTS = {
  { id = "sol_win", name = "Patience Pays", stat = "sol:wins", goal = 1, coins = 25, icon = "INV_Misc_Ticket_Tarot_Portal", desc = "Win a game of Solitaire." },
  { id = "sol_daily", name = "Deal of the Day", stat = "sol:dailyWins", goal = 1, coins = 25, icon = "INV_Misc_Note_01", desc = "Win a Daily Deal." },
  { id = "sol_nine", name = "Nine in a Row", stat = "sol:bestRun", goal = 9, coins = 50, icon = "Ability_Druid_CatForm", desc = "Win 9 games of Classic or Hard in a row." },
  { id = "sol_quick", name = "Quick Paws", stat = "sol:under180", goal = 1, coins = 50, icon = "INV_Misc_PocketWatch_01", desc = "Win a game of Classic or Hard in under 3 minutes." },
  { id = "sol_clean", name = "No Take-Backs", stat = "sol:clean", goal = 1, coins = 50, icon = "Spell_Holy_SealOfWisdom", desc = "Win a game of Classic or Hard without Undo or Hint." },
  { id = "sol_hard", name = "Three Card Tabby", stat = "sol:hardWins", goal = 1, coins = 50, icon = "INV_Misc_Ticket_Tarot_Maelstrom_01", desc = "Win a game of Hard (Draw 3)." },
  { id = "sol_mrgl", name = "Mrglglgl", stat = "sol:fewPasses", goal = 1, coins = 100, icon = "INV_Misc_Fish_09", desc = "Win a game of Hard going through the stock no more than 3 times." },
  { id = "sol_100", name = "Card Sharp", stat = "sol:gameWins", goal = 100, coins = 100, icon = "INV_Misc_Ticket_Tarot_Elementals_01", desc = "Win 100 games of Classic or Hard." },
  { id = "sol_daily30", name = "Regular at the Table", stat = "sol:dailyWins", goal = 30, coins = 100, icon = "INV_Misc_Note_02", desc = "Win the Daily Deal 30 times." },
  { id = "sol_expert", name = "Sunday Best", stat = "sol:expertWins", goal = 1, coins = 100, icon = "INV_Misc_Ticket_Tarot_Beasts_01", desc = "Win a Sunday Daily Deal (Expert, Draw 3)." },
}
do
  if TCF.ACHIEVEMENTS then
    for _, a in ipairs(S.ACHIEVEMENTS) do
      local dup = false
      for _, x in ipairs(TCF.ACHIEVEMENTS) do if x.id == a.id then dup = true end end
      if not dup then table.insert(TCF.ACHIEVEMENTS, a) end
    end
  end
  local getStat = TCF.GetStat
  if getStat then
    function TCF:GetStat(stat)
      if type(stat) == "string" and stat:sub(1, 4) == "sol:" then
        if not self.db then return 0 end
        return self:SolCount(stat:sub(5))
      end
      return getStat(self, stat)
    end
  end
end

---------------------------------------------------------------- test boosts (TestTools.lua, test mode only)
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  -- the game on the table is won at once (it never goes on the realm board)
  R("Solitaire", "solwin", "Solitaire: win this game now", function(self)
    local s = self:SolData()
    local key = self:SolMode()
    local _, g = self:SolState(key)
    if not g then _, g = self:SolNewGame(key) end
    if not g or g.won then return false end
    g.boost, g.boardTry = true, nil
    g.started = true
    if g.t < S.MIN_SECS then g.t = 95 end
    local out = self:SolWin(key)
    S.live[key] = nil
    if TCF.solView and TCF.solView.Rebuild then pcall(TCF.solView.Rebuild, TCF.solView, out) end
  end)
  R("Solitaire", "sollevel", "Solitaire: one level up", function(self)
    local s = self:SolData()
    if s.level >= S.MAX_LEVEL then return false end
    self:SolAddXP(S.XPFor(s.level + 1) - s.xp)
  end)
  R("Solitaire", "solbacks", "Solitaire: every card back and felt", function(self)
    local s = self:SolData()
    for _, b in ipairs(TCF.SOL_BACKS) do s.backs[b.key] = s.backs[b.key] or time() end
    for _, f in ipairs(TCF.SOL_FELTS) do s.felts[f.key] = s.felts[f.key] or time() end
  end, { all = true })
  -- (1.9.3) sample players on the Solitaire view's realm boards: kept for this session only, never saved, never sent
  -- or passed on (Leaderboard.lua TCF.LeaderboardSolFakes). Again: they go.
  R("Solitaire", "solboard", "Solitaire: sample players on the realm boards (again to clear)", function(self)
    if not TCF.LeaderboardSolFakes then return false end
    if TCF.LeaderboardSolFakes() then TCF.LeaderboardSolFakes(false)
    else
      local names = { "Whiskerton", "Mittensa", "Pawsley", "Tabbytha", "Purrcival", "Felixia", "Gingersnap", "Mouser",
        "Clawdia", "Sootfoot", "Nibbles", "Marmalade", "Biscuit", "Pumpkinpaw", "Shadowtail", "Velvetine", "Ziggu Trip",
        "Bramblepaw", "Cinderwhisk", "Duskmane", "Embercat", "Frostwhisker", "Goldtail", "Hazelnook" }
      local realm = TCF.LeaderboardRealm and TCF.LeaderboardRealm() or "Forever"
      if not realm or realm == "" then realm = "Forever" end
      local D = S.Day()
      local list = {}
      for i, n in ipairs(names) do
        local f = { n = n .. "-" .. realm:gsub("[%s%-]", ""), c = TCF.LB_CLASSES[(i - 1) % #TCF.LB_CLASSES + 1] }
        f.level = 4 + (i * 7) % 37
        f.wins = 20 + (i * 53) % 900
        if i % 3 ~= 0 then f.daily = { s = 96 + (i * 37) % 420, m = 84 + (i * 11) % 90, D = D } end
        f.bests = { 70 + (i * 29) % 230, 80 + (i * 7) % 40, 150 + (i * 41) % 520, 90 + (i * 13) % 80,
          i % 4 == 0 and 0 or 210 + (i * 67) % 700, i % 4 == 0 and 0 or 70 + (i * 5) % 90, (i * 5) % 17 }
        list[i] = f
      end
      TCF.LeaderboardSolFakes(list)
    end
    if TCF.solView and TCF.solView.collOpen then pcall(TCF.solView.RefreshCollection, TCF.solView) end
  end)
  R("Solitaire", "solstreak", "Solitaire: a Daily Deal streak of 6 days", function(self)
    local d = self:SolData().daily
    local today = S.Day()
    d.streak, d.lastWonD = 6, today - 1
    d.bestStreak = max(d.bestStreak, 6)
  end)
end
if TCF.RegisterTestDayReset then
  -- today's Daily Deal can be played, won and paid again as if it were new, and the day's caps start over
  TCF.RegisterTestDayReset("solitaire_daily", function(self)
    local s = self:SolData()
    local d = s.daily
    local today = S.Day()
    if d.paidD >= today then d.paidD = today - 1 end
    if d.won[today] then
      -- the win is taken back from the counts it went into (best ones stay)
      d.won[today] = nil
      d.wins = max(0, d.wins - 1)
      local wk = tostring(S.Week(today))
      if d.weekWins[wk] then d.weekWins[wk] = max(0, d.weekWins[wk] - 1) end
      local tier = S.DailyTier(today)
      if tier == "expert" then d.expertWins = max(0, d.expertWins - 1) elseif tier == "tricky" then d.trickyWins = max(0, d.trickyWins - 1) end
      if d.lastWonD == today then
        d.streak = max(0, d.streak - 1)
        d.lastWonD = d.streak > 0 and today - 1 or 0
      end
    end
    if d.board and d.board.D == today then d.board = nil end
    d.triesD, d.tries = 0, 0
    if d.lastPlayedD == today then d.lastPlayedD = today - 1; d.days = max(0, d.days - 1) end
    local h = d.hist
    if h[#h] and h[#h].D == today then table.remove(h) end
    if s.games.daily and s.games.daily.D == today then s.games.daily = nil; S.live.daily = nil end
    if s.mode == "daily" then s.mode = "easy" end
    -- the day's caps: XP for lost games, and the wins of the day
    local c = s.cnt
    c.lossD, c.lossN = 0, 0
    c.dayD, c.dayN = 0, 0
  end)
end
if TCF.RegisterTestWeekReset then
  -- this week's Daily Deal wins start over, and the weekly 5 can pay again
  TCF.RegisterTestWeekReset("solitaire_week", function(self)
    local d = self:SolData().daily
    local w = S.Week(S.Day())
    d.weekWins[tostring(w)] = nil
    if d.weekPaid >= w + 100000 then d.weekPaid = w - 1 + 100000 end
  end)
end

---------------------------------------------------------------- the Casino's two header lines (UI_Casino.lua)
local function rate(won, played) return played > 0 and floor(won / played * 100 + 0.5) or 0 end
-- (1.9.2) fit: 1 (or nil) the whole lines, 2 the same closer together, 3 shorter still ("Daily Deal: won", no
-- mode name), for the 534 px each line has in the Casino's header (UI_Casino.lua shows the first that fits; its
-- tooltip has the whole lines)
function TCF:SolHeader(fit)
  local s = self:SolData()
  local key = self:SolMode()
  local info = self:SolDailyInfo()
  local short = fit == 3
  local gap = (fit == 2 or short) and "  " or "   "
  local today = short and "Daily Deal: " or "Today's Daily Deal: "
  local daily
  if not info.seed then daily = ""
  elseif info.won then daily = "|cff9be09b" .. today .. "won|r"
  elseif info.played then daily = "|cffffd100" .. today .. S.TIERS[info.tier].name .. ", playing|r"
  else daily = "|cff40ff40" .. today .. S.TIERS[info.tier].name .. ", not played yet|r" end
  local streak
  if key == "daily" then streak = "Daily streak " .. TCF.Commas(info.streak)
  else streak = "Win streak " .. TCF.Commas(s.stats[key].streak) end
  local line1 = string.format("Solitaire level %d" .. gap .. "%s" .. gap .. "%s", s.level, streak, daily)
  local st = s.stats[key]
  local name = key == "daily" and "Daily Deal" or S.MODES[key].name
  -- (3: without the mode's name, which the table shows)
  local fmt = "Played %s" .. gap .. "Won %s (%d%%)" .. gap .. "Best streak %s" .. gap .. "Best time %s" .. gap .. "Fewest moves %s"
  local line2 = string.format((short and "" or (name .. ": ")) .. fmt,
    TCF.Commas(st.played), TCF.Commas(st.won), rate(st.won, st.played), TCF.Commas(st.best),
    st.bestT > 0 and TCF.SolClock(st.bestT) or "-", st.bestM > 0 and TCF.Commas(st.bestM) or "-")
  return line1, line2
end

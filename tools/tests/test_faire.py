# 1.8.0: the Darkmoon Faire core (FaireData.lua, Faire.lua). Prize Tickets and the Ticket Jar, Sayge's
# Darkmoon Deck: the odds the roll reads are the odds shown, the long-run rates of 3 million draws match
# the Odds panel, hard pity (Rare or better every 10th, Epic by the 30th, Legendary by the 89th), the
# featured prize within 178 draws, a Spread of Five is five single draws, and the seed survives a crash
# (a save from before the draw deals the same cards again; a save from after it keeps them).
# Also the Album (Gilded, spares), what each rarity holds, Professor Paleo, Lhara, Sayge's Reading, the
# Deck Box, Sayge's Dark Fortunes, the banner rotation, older saves and the test boosts.
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

SER = r'''
  local function ser(v)
    local t = type(v)
    if t == "number" then return string.format("%.17g", v) elseif t == "boolean" then return tostring(v)
    elseif t == "string" then return string.format("%q", v) elseif t ~= "table" then return "nil" end
    local out = {}
    for k, x in pairs(v) do out[#out + 1] = "[" .. ser(k) .. "]=" .. ser(x) end
    return "{" .. table.concat(out, ",") .. "}"
  end
  local mt = getmetatable(TapCatForeverDB); setmetatable(TapCatForeverDB, nil)
  local s = ser(TapCatForeverDB)
  setmetatable(TapCatForeverDB, mt)
  return s'''

# the rarities and cards a deal gave, the Album, the seed and pity (what can't depend on the receiving cat)
CARDS = r'''
  local f = TapCatForever:FaireState()
  local out = {}
  for _, e in ipairs(f.history) do out[#out + 1] = e.r .. ":" .. ((e.k == "card" or e.k == "prize") and e.id or "-") .. ":" .. tostring(e.tag) end
  local album = {}
  for _, c in ipairs(TapCatForever.FAIRE.CARDS) do album[#album + 1] = (f.album[c.id] or 0) .. "/" .. (f.spares[c.id] or 0) end
  return table.concat(out, ";") .. "|" .. table.concat(album, ",") .. "|" .. f.seed .. "|" .. f.pity.l .. "," .. f.pity.e .. "," .. f.pity.r .. "," .. tostring(f.pity.guar)'''

# what a list of results is, without the time stamps
DIGEST = r'''
  local T = TapCatForever
  local f = T:FaireState()
  local out = {}
  for _, e in ipairs(f.history) do
    out[#out + 1] = table.concat({ e.r, e.k, tostring(e.id), tostring(e.n), tostring(e.tag), tostring(e.coins), tostring(e.tokens), tostring(e.feat), tostring(e.cls) }, ":")
  end
  local album = {}
  for _, c in ipairs(T.FAIRE.CARDS) do album[#album + 1] = (f.album[c.id] or 0) .. "/" .. (f.spares[c.id] or 0) end
  local bag = {}
  for id, n in pairs(T:Bag("MAGE")) do bag[#bag + 1] = id .. "=" .. n end
  table.sort(bag)
  return table.concat(out, ";") .. "|" .. table.concat(album, ",") .. "|" .. f.tickets .. "|" .. f.tokens .. "|" .. f.seed
    .. "|" .. f.pity.l .. "," .. f.pity.e .. "," .. f.pity.r .. "," .. tostring(f.pity.guar) .. "|" .. T.db.coins .. "|" .. table.concat(bag, ",")
    .. "|" .. T:ChestsOf("heroic", "MAGE")'''


def check(seed, load_addon):
    fails = []

    def ck(c, m):
        if not c:
            fails.append(m)

    # ---------------------------------------------------------------- core rules in one Lua state
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % (seed % 2147483647))
    lua.execute("TapCatForever:SetClass('MAGE')")
    r = lua.execute(r'''
      local T = TapCatForever
      local F = T.FAIRE
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local function near(a, b, eps) return math.abs(a - b) <= (eps or 1e-9) end

      -- data: 32 cards in 4 decks, 12 Uncommon, 12 Rare, 4 Eights, 4 Aces
      ck(#F.CARDS == 32 and #F.DECKS == 4, "32 cards in 4 decks")
      ck(#F.CARDS_BY_RARITY[2] == 12 and #F.CARDS_BY_RARITY[3] == 12 and #F.CARDS_BY_RARITY[4] == 4 and #F.CARDS_BY_RARITY[5] == 4, "12 / 12 / 4 / 4 cards by rarity")
      ck(F.CARD_BY_ID.portals_a.name == "Ace of Portals" and F.CARD_BY_ID.beasts_6.name == "Six of Beasts", "real Darkmoon card names")
      local sum = 0
      for _, b in ipairs(F.BASE) do sum = sum + b end
      ck(near(sum, 1), "base odds add up to 100%")
      local w = 0
      for _, e in ipairs(F.COMMON) do w = w + e.weight end
      ck(w == 100, "the Faire Prize table adds up to 100")
      ck(#F.FEATURED == 8 and #F.CARNIVAL == 8, "8 featured Legendaries, 8 Carnival Epics")

      -- the first login with the Faire gives 100 welcome tickets (FairePouches.lua, tested in test_faire_pouches.py)
      ck(T.db.faire and T.db.faire.pouchMigrated and T.db.faire.tickets == 100, "the first login gives 100 welcome tickets")
      -- an older save has no Faire; a broken one is cleaned
      T.db.faire = nil
      local f = T:FaireState()
      ck(f.tickets == 0 and f.tokens == 0 and f.pity.l == 0 and f.seed >= 1 and f.seed < 2147483647, "a new Faire")
      T.db.faire = { tickets = "x", tokens = -5, seed = -3, pity = { l = 500, e = "a", r = 0 / 0, guar = 1 },
        jar = "full", album = { bogus = 3, beasts_2 = 7, beasts_4 = 0 }, spares = { beasts_3 = 2, nope = 1 },
        prizes = { faire_tiger = 123, junk = 1 }, decks = { beasts = 1, nope = 1 }, backs = { horde = true, x = true },
        back = "nope", history = { 5, { r = 2, k = "card", id = "beasts_2" }, "x" }, stats = "s", earnedBy = { [1] = 2, quest = "3" },
        dealFor = "NOPE", shift = -4, deckBoxes = 1.7 }
      f = T:FaireState()
      ck(f.tickets == 0 and f.tokens == 0 and f.deckBoxes == 1, "broken numbers repaired")
      ck(f.seed >= 1 and f.seed < 2147483647 and f.seed == math.floor(f.seed), "a broken seed is replaced")
      ck(f.pity.l == F.LEG_HARD - 1 and f.pity.e == 0 and f.pity.r == 0 and f.pity.guar == true, "pity counters clamped")
      ck(f.album.bogus == nil and f.album.beasts_2 == 2 and f.album.beasts_4 == nil, "album cleaned")
      ck(f.album.beasts_3 == 2 and f.spares.beasts_3 == nil and f.spares.nope == nil, "a spare without a Gilded copy fills the album first")
      ck(f.prizes.faire_tiger and f.prizes.junk == nil and f.decks.beasts and f.decks.nope == nil, "prizes and decks cleaned")
      ck(f.backs.darkmoon and f.backs.horde and f.backs.x == nil and f.back == "darkmoon", "card backs cleaned, the Darkmoon back is free")
      ck(#f.history == 1 and f.stats.draws == 0 and f.earnedBy.quest == 3 and f.earnedBy[1] == nil, "history and stats cleaned")
      ck(f.dealFor == nil and f.shift == nil and type(f.jar) == "table" and f.jar.n == 0, "deal-for, banner shift and jar cleaned")
      T.db.faire = nil
      f = T:FaireState()

      -- Prize Tickets: direct sources pay in full, the Jar holds 30 a day, then 20 TapCoins a drop (1.9.0)
      local coins0 = T.db.coins
      ck(T:AddTickets(10, "quest") == 10 and f.tickets == 10, "direct tickets")
      ck(T:AddTickets(0, "x") == 0 and T:AddTickets(-5, "x") == 0 and T:AddTickets(0 / 0, "x") == 0 and f.tickets == 10, "no tickets from nothing")
      for i = 1, 9 do T:AddTickets(3, "adventure", true) end
      ck(f.tickets == 37 and T:FaireJar() == 27, "jar: 27 of 30")
      local g, c = T:AddTickets(5, "adventure", true)
      ck(g == 3 and c == 20 and f.tickets == 40 and T:FaireJar() == 30, "jar: the last 3 fit, the rest pays 20 TapCoins")
      g, c = T:AddTickets(3, "adventure", true)
      ck(g == 0 and c == 20 and f.tickets == 40 and T.db.coins == coins0 + 40, "a full jar pays 20 TapCoins a drop")
      ck(T:AddTickets(10, "quest") == 10 and f.tickets == 50, "a full jar never stops direct tickets")
      f.jar.day = "19990101"
      ck(T:FaireJar() == 0, "the jar empties on a new day")
      ck(f.stats.earned == 50 and f.earnedBy.adventure == 30 and f.earnedBy.quest == 20, "tickets earned by source")

      -- odds: the table the roll reads is the one the Odds panel shows, for every pity state
      local bad = 0
      for l = 0, F.LEG_HARD - 1 do
        for _, e in ipairs({ 0, 12, 28, 29 }) do
          for _, rr in ipairs({ 0, 5, 8, 9 }) do
            f.pity.l, f.pity.e, f.pity.r = l, e, math.min(rr, e)
            local od = T:FaireOdds()
            local s = 0
            for k = 1, 5 do s = s + od.odds[k] end
            if not near(s, 1, 1e-9) then bad = bad + 1 end
            for _, row in ipairs(od.rows) do
              local shown = tonumber(row.text:match("([%d%.]+)%%$"))
              if not shown or math.abs(shown - row.chance * 100) > 0.051 or row.chance ~= od.odds[row.rarity]
                or not row.text:find(T.RARITY[row.rarity].name, 1, true) then bad = bad + 1 end
            end
            local legShown = tonumber(od.line:match("Legendary ([%d%.]+)%%"))
            if math.abs(legShown - od.odds[5] * 100) > 0.051 or not od.line:find("(draw " .. (l + 1) .. ")", 1, true) then bad = bad + 1 end
            -- the roll lands where the table says: just under each boundary is that rarity
            local acc = 0
            for k = 5, 1, -1 do
              if od.odds[k] > 1e-12 then
                if T.FaireRollRarity(od.odds, acc + od.odds[k] * 0.999999) ~= k then bad = bad + 1 end
              end
              acc = acc + od.odds[k]
            end
          end
        end
      end
      ck(bad == 0, "odds shown equal the odds rolled: " .. bad .. " mismatches")
      f.pity.l, f.pity.e, f.pity.r, f.pity.guar = 71, 24, 3, true
      local od = T:FaireOdds()
      ck(od.line == "Next draw: Legendary 15.5% (draw 72), Epic or better within 6 draws, your next Legendary is the featured prize.", "the live line: " .. od.line)
      f.pity.l, f.pity.e, f.pity.r, f.pity.guar = 0, 0, 0, nil
      od = T:FaireOdds()
      ck(od.rows[1].text == "Legendary 0.5%" and od.rows[5].text == "Common 55.0%" and od.rows[4].text == "Uncommon 30.0%"
        and od.rows[3].text == "Rare 11.5%" and od.rows[2].text == "Epic 3.0%", "base odds shown")
      ck(od.longrun:find("Legendary 1 in 62 draws", 1, true) and od.longrun:find("Epic or better 1 in 16", 1, true), "long-run line: " .. od.longrun)
      for _, x in ipairs({ od.line, od.longrun }) do ck(not x:find("!", 1, true), "no exclamation marks: " .. x) end
      ck(near(TapCatForever.FaireOddsFor({ l = 69, e = 0, r = 0 })[5], 0.055) and near(TapCatForever.FaireOddsFor({ l = 74, e = 0, r = 0 })[5], 0.305)
        and near(TapCatForever.FaireOddsFor({ l = 84, e = 0, r = 0 })[5], 0.805) and TapCatForever.FaireOddsFor({ l = 88, e = 0, r = 0 })[5] == 1,
        "soft pity: 70: 5.5%, 75: 30.5%, 85: 80.5%, 89: certain")
      local box = TapCatForever.FaireOddsFor({ l = 0, e = 0, r = 0 }, "box")
      ck(near(box[4] + box[5], 1) and box[1] == 0 and box[3] == 0, "a Deck Box is Epic or better")

      -- the rolls at one state, from the stream, land on the shown odds
      local st = { seed = 12345 }
      local rnd = T.FaireStream(st)
      local o = TapCatForever.FaireOddsFor({ l = 74, e = 20, r = 9 })
      local cnt = { 0, 0, 0, 0, 0 }
      local N = 200000
      for i = 1, N do local k = T.FaireRollRarity(o, rnd()); cnt[k] = cnt[k] + 1 end
      for k = 1, 5 do ck(math.abs(cnt[k] / N - o[k]) < 0.005, "empirical rate " .. k .. ": " .. cnt[k] / N .. " vs " .. o[k]) end

      -- hard pity, the worst luck there is (every number 0.9999): Rare on the 10th, Epic on the 30th,
      -- Legendary on the 89th, and a missed featured prize comes on the next Legendary: draw 178
      local p = { l = 0, e = 0, r = 0 }
      local worst = function() return 0.9999 end
      local firstR, firstE, legs, featAt = nil, nil, {}, nil
      for n = 1, 200 do
        local k = T.FaireRollRarity(TapCatForever.FaireOddsFor(p), worst())
        local feat = T.FaireAdvancePity(p, k, worst)
        if k >= 3 and not firstR then firstR = n end
        if k >= 4 and not firstE then firstE = n end
        if k == 5 then legs[#legs + 1] = n end
        if feat and not featAt then featAt = n end
      end
      ck(firstR == 10 and firstE == 30 and legs[1] == 89 and legs[2] == 178 and featAt == 178,
        "worst luck: Rare " .. tostring(firstR) .. ", Epic " .. tostring(firstE) .. ", Legendary " .. tostring(legs[1]) .. " and " .. tostring(legs[2]) .. ", featured " .. tostring(featAt))

      -- real draws: pity counters at their limits
      f.tickets = 10000
      f.pity.l, f.pity.e, f.pity.r, f.pity.guar = 88, 0, 0, true
      local res = T:FaireDraw(1)[1]
      ck(res.r == 5 and res.feat and res.k == "prize" and res.id == T:FaireBanner().legendary.id, "draw 89: the featured Legendary")
      ck(f.pity.l == 0 and f.pity.e == 0 and f.pity.r == 0 and not f.pity.guar and f.prizes[res.id], "a Legendary resets every counter")
      local tok0 = f.tokens
      f.pity.l, f.pity.guar = 88, true
      res = T:FaireDraw(1)[1]
      ck(res.tag == "owned" and res.tokens == 150 and f.tokens == tok0 + 151, "a featured Legendary you have: 150 tokens (+1 for the draw)")
      for i = 1, 30 do
        f.pity.e, f.pity.r, f.pity.l = 29, 0, 0
        res = T:FaireDraw(1)[1]
        ck(res.r >= 4, "draw 30 since the last Epic is Epic or better")
        f.pity.r, f.pity.e = 9, 0
        res = T:FaireDraw(1)[1]
        ck(res.r >= 3, "the 10th draw without a Rare is Rare or better")
      end

      -- a missed featured prize: the next Legendary is featured
      f.pity.l, f.pity.guar = 0, nil
      local missed = false
      for i = 1, 400 do
        f.pity.l = 88
        local before = f.pity.guar
        res = T:FaireDraw(1)[1]
        if not before and not res.feat then
          missed = true
          ck(f.pity.guar == true, "a miss promises the next one")
          f.pity.l = 88
          res = T:FaireDraw(1)[1]
          ck(res.feat and res.id == T:FaireBanner().legendary.id, "the Legendary after a miss is the featured prize")
          break
        end
      end
      ck(missed, "a 50/50 miss happens")

      -- Deck Box: Epic or better, counts toward pity
      T:FaireAddDeckBox(3)
      for i = 1, 3 do
        f.pity.l, f.pity.e, f.pity.r = 10, 15, 5
        local d0 = f.stats.draws
        res = T:FaireOpenDeckBox()[1]
        ck(res.r >= 4 and f.pity.e == 0 and f.pity.r == 0 and f.stats.draws == d0 + 1, "a Deck Box: Epic or better, counted")
      end
      ck(T:FaireOpenDeckBox() == nil and f.deckBoxes == 0, "no Deck Box left")

      -- draws: tickets, counts, Deal everything
      f.tickets = 25
      ck(T:FaireDraw(5) == nil and f.tickets == 25, "a Spread needs 50 tickets")
      ck(T:FaireDraw(0) == nil and T:FaireDraw(101) == nil and T:FaireDraw("x") == nil, "1 to 100 cards a click")
      local two, back2 = T:FaireDealAll(), 0
      for _, x in ipairs(two) do if x.k == "tickets" then back2 = back2 + x.n end end
      ck(#two == 2 and f.tickets == 5 + back2, "Deal everything: as many as the tickets cover")
      f.tickets = 2000
      local dealt, back = T:FaireDealAll(), 0
      for _, x in ipairs(dealt) do if x.k == "tickets" then back = back + x.n end end
      ck(#dealt == 100 and f.tickets == 1000 + back, "Deal everything: at most 100 a click")
      ck(#f.history == 100, "History keeps the last 100")
      ck(T.db.stats.faireDraws == f.stats.draws, "draws counted")

      return table.concat(fails, "\n")
    ''')
    if r:
        fails.extend(r.split("\n"))

    # ---------------------------------------------------------------- 3 million draws
    r = lua.execute(r'''
      local T = TapCatForever
      local F = T.FAIRE
      local OddsFor, Roll, Adv = T.FaireOddsFor, T.FaireRollRarity, T.FaireAdvancePity
      local st = { seed = %d }
      local rnd = T.FaireStream(st)
      local p = { l = 0, e = 0, r = 0 }
      local cnt = { 0, 0, 0, 0, 0 }
      local N = 3000000
      local sinceE, sinceR, maxE, maxR, maxL, sinceL = 0, 0, 0, 0, 0, 0
      local sinceF, maxF, featN, featSum, gaps = 0, 0, 0, 0, {}
      for i = 1, N do
        local k = Roll(OddsFor(p), rnd())
        local feat = Adv(p, k, rnd)
        cnt[k] = cnt[k] + 1
        sinceL, sinceE, sinceR, sinceF = sinceL + 1, sinceE + 1, sinceR + 1, sinceF + 1
        if k >= 3 then if sinceR > maxR then maxR = sinceR end; sinceR = 0 end
        if k >= 4 then if sinceE > maxE then maxE = sinceE end; sinceE = 0 end
        if k == 5 then if sinceL > maxL then maxL = sinceL end; sinceL = 0 end
        if feat then
          if sinceF > maxF then maxF = sinceF end
          featN, featSum = featN + 1, featSum + sinceF
          gaps[#gaps + 1] = sinceF
          sinceF = 0
        end
      end
      table.sort(gaps)
      local out = {}
      for k = 1, 5 do out[k] = 100 * cnt[k] / N end
      return string.format("%%.4f %%.4f %%.4f %%.4f %%.4f %%.3f %%.3f %%d %%d %%d %%d %%.2f %%d",
        out[1], out[2], out[3], out[4], out[5], N / cnt[5], N / (cnt[4] + cnt[5]), maxR, maxE, maxL, maxF, featSum / featN, gaps[math.floor(0.9 * #gaps)])
    ''' % (seed % 2147483646 + 1))
    v = r.split()
    rates = [float(x) for x in v[:5]]
    longrun = [51.7, 28.2, 13.6, 4.8, 1.61]
    shown = lua.eval("TapCatForever.FAIRE.LONGRUN")
    ck([shown[i] for i in range(1, 6)] == longrun, "the long-run table is the design's")
    for i, (a, b) in enumerate(zip(rates, longrun)):
        tol = 0.05 if i == 4 else 0.2
        ck(abs(a - b) <= tol, "3M draws: rarity %d at %.3f%% vs %.2f%% shown" % (i + 1, a, b))
    perL, perE = float(v[5]), float(v[6])
    ck(round(perL) == lua.eval("TapCatForever.FAIRE.LONGRUN_LEG_EVERY"), "3M draws: a Legendary every %.2f draws (shown 1 in 62)" % perL)
    ck(round(perE) == lua.eval("TapCatForever.FAIRE.LONGRUN_EPIC_EVERY"), "3M draws: Epic or better every %.2f draws (shown 1 in 16)" % perE)
    maxR, maxE, maxL, maxF = int(v[7]), int(v[8]), int(v[9]), int(v[10])
    ck(maxR <= 10 and maxE <= 30 and maxL <= 89, "hard pity held over 3M draws: %d / %d / %d" % (maxR, maxE, maxL))
    ck(maxF <= 178, "the featured prize always within 178 draws: %d" % maxF)
    ck(88 <= float(v[11]) <= 98 and 140 <= int(v[12]) <= 158, "featured prize every %s draws on average, 9 in 10 within %s" % (v[11], v[12]))

    # ---------------------------------------------------------------- prizes, Album, Paleo, Lhara, Reading
    r = lua.execute(r'''
      local T = TapCatForever
      local F = T.FAIRE
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local function near(a, b, eps) return math.abs(a - b) <= (eps or 1e-6) * math.max(1, math.abs(b)) end
      T.db.faire = nil
      local f = T:FaireState()

      -- what each rarity holds, over many draws: cards land in the Album with the right tags
      f.tickets = 1e6
      local kinds, firstCoins, ok = {}, true, true
      local seenTag = {}
      local coinLo, coinHi, ticketsBack = math.huge, 0, true
      for i = 1, 20 do
        for _, res in ipairs(T:FaireDraw(100)) do
          kinds[res.r .. res.k] = (kinds[res.r .. res.k] or 0) + 1
          if res.k == "coins" then coinLo, coinHi = math.min(coinLo, res.n), math.max(coinHi, res.n) end
          if res.k == "tickets" and res.n ~= 10 then ticketsBack = false end
          if res.k == "card" then
            local c = F.CARD_BY_ID[res.id]
            if c.rarity ~= res.r then ok = false end
            seenTag[res.tag] = true
            if res.tag == "new" and (F.FIRST_COPY_COINS[c.rarity] or nil) ~= res.coins then firstCoins = false end
          end
        end
      end
      ck(ok, "a card's rarity is the draw's rarity")
      ck(firstCoins, "a first Uncommon pays 150 TapCoins, a first Rare 400")
      -- (1.9.1) a TapCoin prize is worth at least about a draw's 10 tickets (a full Jar pays 20 TapCoins for 3
      -- tickets, so about 67); was 20 to 50, 3 tickets back, and 25 and 75 for first copies
      ck(F.FIRST_COPY_COINS[2] == 150 and F.FIRST_COPY_COINS[3] == 400 and F.FIRST_COPY_COINS[4] == nil, "first copies: 150 and 400")
      ck(F.COIN_PRIZE[1] == 60 and F.COIN_PRIZE[2] == 120 and F.TICKETS_BACK == 10 and F.TICKETS_BACK == F.TICKETS_PER_DRAW, "the Faire Prize: 60 to 120 TapCoins or the draw's 10 tickets back")
      ck(coinLo >= 60 and coinHi <= 120 and coinHi > coinLo, "TapCoin prizes paid 60 to 120: " .. coinLo .. " to " .. coinHi)
      ck(ticketsBack, "a tickets prize hands back 10")
      ck(seenTag.new and seenTag.gilded and seenTag.spare, "new, Gilded and Spare copies")
      ck((kinds["1coins"] or 0) > 0 and (kinds["1gear"] or 0) > 0 and (kinds["1fortune"] or 0) > 0 and (kinds["1tickets"] or 0) > 0, "Common: TapCoins, gear, Fortunes, tickets")
      ck((kinds["4card"] or 0) > 0 and (kinds["4prize"] or 0) > 0 and (kinds["4chest"] or 0) > 0, "Epic: Eights, featured Epics, Prize Chests")
      ck((kinds["2card"] or 0) > 0 and (kinds["3card"] or 0) > 0, "Uncommon and Rare are cards")
      for id, n in pairs(f.album) do ck(n >= 1 and n <= 2, "album copies 1 or 2") end
      ck(T:ChestsOf("heroic", "MAGE") > 0, "Prize Chests are Heroic Caches in the cat's bag")
      -- the gear prize: a cat with no Trade Gold income gets TapCoins instead of Trade Gold
      ck((kinds["1gold"] or 0) == 0, "no Trade Gold prize without income")

      -- Trade Gold: 15 minutes of the cat's income, through EarnGold (Renown once)
      local s = T:ProfState()
      s.renown = 10
      local realInc = T.GatherIncome
      T.GatherIncome = function() return 2 end
      local got
      for i = 1, 40 do
        for _, res in ipairs(T:FaireDraw(100)) do if res.k == "gold" then got = res.n end end
        if got then break end
      end
      local want = 2 * 900 * T:HallGoldMult() * (1 + 0.02 * 10) * T:MonumentMult()
      ck(got and near(got, want), "Trade Gold prize: 15 minutes of income with Renown once: " .. tostring(got) .. " vs " .. want)
      T.GatherIncome = realInc

      -- Sayge's Dark Fortunes: drawn ones wait in the cat's bank (up to 8 hours of each kind, never running
      -- out); the player starts one (2 hours) when they like, and it gives +10% while it runs
      local cd = T:CD("MAGE")
      local function now() return (GetServerTime and GetServerTime()) or time() end
      cd.faireFortune = nil
      local base = T:CombatStats("MAGE")
      ck(T:FaireFortuneMult("dmg", "MAGE") == 1, "no Fortune: no bonus")
      cd.faireFortune = { on = { dmg = now() + 7200, hp = now() + 3600, junk = 5 }, bank = { speed = "x", nope = 3 } }
      local boosted = T:CombatStats("MAGE")
      ck(near(boosted.dps, base.dps * 1.1) and near(boosted.hp, base.hp * 1.1), "Fortunes: +10% damage and Health")
      ck(T:FaireFortuneMult("speed", "MAGE") == 1 and T:FaireFortuneMult("dmg", "WARRIOR") == 1, "a Fortune is for its kind and its cat")
      T:FaireFortunes("MAGE")
      ck(cd.faireFortune.on.junk == nil and cd.faireFortune.bank.speed == nil and cd.faireFortune.bank.nope == nil, "unknown Fortunes cleaned")
      cd.faireFortune = { on = { dmg = now() - 1 } }
      ck(T:FaireFortuneMult("dmg", "MAGE") == 1, "an ended Fortune gives nothing")
      -- an early save kept end times right in the table: they are running Fortunes
      cd.faireFortune = { dmg = now() + 600, hp = "junk", bogus = 4 }
      ck(T:FaireFortuneMult("dmg", "MAGE") > 1, "an early save's running Fortune still counts")
      local tf = T:FaireFortunes("MAGE")
      ck(tf.on.dmg and tf.dmg == nil and tf.hp == nil and tf.bogus == nil and next(tf.bank) == nil, "an early save is moved over and cleaned")
      local fortunes, lostRes, lostSeen = 0, nil, false
      cd.faireFortune = nil
      for i = 1, 60 do
        local out = T:FaireDraw(100)
        for _, res in ipairs(out) do
          if res.k == "fortune" and res.cls == "MAGE" then fortunes = fortunes + 1 end
          if res.lost then lostRes = res end
        end
        if lostRes and not lostSeen then
          lostSeen = true
          ck(T:FaireSummary(out):find("didn't fit in a full bank", 1, true), "the summary says when Fortunes didn't fit: " .. T:FaireSummary(out))
        end
        if fortunes >= 20 then break end
      end
      local most, active = 0, false
      for _, fo in ipairs(F.FORTUNES) do
        most = math.max(most, T:FaireFortuneBanked(fo.key, "MAGE"))
        if T:FaireFortuneMult(fo.key, "MAGE") > 1 then active = true end
      end
      ck(fortunes >= 20 and most == 8 * 3600, "Fortunes bank up to 8 hours of each kind: " .. most)
      ck(not active, "a drawn Fortune waits in the bank until it is started")
      ck(lostRes and lostRes.n == 8 * 3600 and T:FaireResultText(lostRes):find("the bank was full so 2 h didn't fit", 1, true), "a Fortune that didn't fit says so: " .. (lostRes and T:FaireResultText(lostRes) or "none"))
      -- the bank never runs out, even days later
      local realGST = GetServerTime
      GetServerTime = function() return (realGST and realGST() or time()) + 5 * 86400 end
      ck(T:FaireFortuneBanked(lostRes and lostRes.id or "dmg", "MAGE") == 8 * 3600, "banked Fortunes never run out")
      GetServerTime = realGST
      -- starting one: 2 hours from the bank, stacking up to 8 hours ahead
      cd.faireFortune = { bank = { dmg = 8 * 3600, hp = 3600 } }
      ck(T:FaireUseFortune("dmg", "MAGE") == 7200 and T:FaireFortuneBanked("dmg", "MAGE") == 6 * 3600, "start a Fortune: 2 hours leave the bank")
      ck(T:FaireFortuneMult("dmg", "MAGE") > 1 and T:FaireFortuneLeft("dmg", "MAGE") > 7100, "a started Fortune runs")
      for i = 1, 3 do T:FaireUseFortune("dmg", "MAGE") end
      local u, why = T:FaireUseFortune("dmg", "MAGE")
      ck(u == nil and why == "none" and T:FaireFortuneBanked("dmg", "MAGE") == 0 and T:FaireFortuneLeft("dmg", "MAGE") > 7.9 * 3600, "four Fortunes in a row: 8 hours ahead")
      cd.faireFortune.bank.dmg = 7200
      u, why = T:FaireUseFortune("dmg", "MAGE")
      ck(u == nil and why == "full" and T:FaireFortuneBanked("dmg", "MAGE") == 7200, "no more than 8 hours ahead: the rest stays banked")
      ck(T:FaireUseFortune("hp", "MAGE") == 3600 and T:FaireFortuneBanked("hp", "MAGE") == 0, "a part-filled bank starts what it has")
      ck(T:FaireUseFortune("speed", "MAGE") == nil and T:FaireUseFortune("nope", "MAGE") == nil, "nothing banked, nothing started")
      cd.faireFortune = nil

      -- Deal for: gear, chests and Fortunes go to the chosen cat
      ck(T:SetFaireDealFor("WARRIOR") and T:FaireDealFor() == "WARRIOR", "Deal for the Warrior")
      ck(not T:SetFaireDealFor("NOPE"), "only a real cat")
      local wbag0 = 0
      for _, n in pairs(T:Bag("WARRIOR")) do wbag0 = wbag0 + n end
      local wgear, mage = 0, 0
      for _, res in ipairs(T:FaireDraw(100)) do
        if res.k == "gear" then wgear = wgear + 1 end
        if res.cls ~= "WARRIOR" then mage = mage + 1 end
      end
      local wbag1 = 0
      for _, n in pairs(T:Bag("WARRIOR")) do wbag1 = wbag1 + n end
      ck(mage == 0 and wbag1 - wbag0 == wgear and wgear > 0, "gear goes to the Warrior's bag: " .. wgear .. " " .. (wbag1 - wbag0))
      T:SetFaireDealFor(nil)
      ck(T:FaireDealFor() == "MAGE", "back to the cat you play")

      -- the Album: Gilded deck, turn-in, re-deal (1.9.1: Professor Paleo's raise)
      T.db.faire = nil
      f = T:FaireState()
      T.db.titles = {}
      local d = F.DECK_BY_KEY.beasts
      for i = 1, 7 do f.album[d.cards[i].id] = 1 end
      ck(not T:FaireCanTurnIn("beasts") and T:FaireDeckCount("beasts") == 7, "7 of 8: not yet")
      f.album[d.cards[8].id] = 1
      local c0, h0 = T.db.coins, T:ChestsOf("heroic", "MAGE")
      ck(T:FaireTurnIn("beasts") and T.db.coins == c0 + 2000 and T:ChestsOf("heroic", "MAGE") == h0 + 1, "turn-in: 2,000 TapCoins and a Heroic Cache")
      ck(T.db.titles["Keeper of Beasts"] and f.decks.beasts and T:FaireDeckCount("beasts") == 8, "the title, and the cards stay in the Album")
      ck(not T:FaireTurnIn("beasts"), "a deck is turned in once")
      for _, k in ipairs({ "elementals", "portals", "warlords" }) do
        for _, cc in ipairs(F.DECK_BY_KEY[k].cards) do f.album[cc.id] = 1 end
        T:FaireTurnIn(k)
      end
      ck(T.db.titles["Stormcaller"] and T.db.titles["Walker of the Nether"] and T.db.titles["Warlord of the Faire"] and T.db.titles["the Fortune-Teller"], "every deck's title and the Fortune-Teller")
      ck(not T:FaireCanRedeal("beasts") and not T:FaireRedeal("beasts"), "a re-deal needs a spare of each card")
      for _, cc in ipairs(d.cards) do f.album[cc.id] = 2; f.spares[cc.id] = 1 end
      f.spares[d.cards[1].id] = 2
      c0, h0 = T.db.coins, T:ChestsOf("heroic", "MAGE")
      local t0 = f.tokens
      local realPrint, said = T.Print, nil
      T.Print = function(self, msg) said = said or msg end   -- (the raise's own line: a Collector Level line may follow)
      local redealt = T:FaireRedeal("beasts")
      T.Print = realPrint
      -- (1.9.1) the re-deal is Professor Paleo's raise: to Level 2 it pays what a re-deal paid in TapCoins, and
      -- 40 + 10 x 2 Faire Tokens (test_faire_levels.py has the rest)
      ck(said and said:find(T.Commas(750) .. " TapCoins", 1, true) and said:find("Level 2", 1, true), "the raise message says Level 2 and 750 TapCoins: " .. tostring(said))
      ck(redealt and T.db.coins == c0 + 750 and f.tokens == t0 + 60 and T:ChestsOf("heroic", "MAGE") == h0 + 1, "a raise to Level 2: Heroic Cache, 750 TapCoins, 60 tokens")
      ck(f.spares[d.cards[1].id] == 1 and f.spares[d.cards[2].id] == nil and T:FaireDeckLevel("beasts") == 2, "a raise takes one spare of each, and the deck is Level 2")
      -- the last Gilded copy of a deck gives its halo title
      T.db.faire = nil
      f = T:FaireState()
      for _, cc in ipairs(d.cards) do f.album[cc.id] = 2 end
      f.album[d.cards[3].id] = 1
      ck(not T.db.titles["Gilded Keeper of Beasts"] and not f.gilded.beasts, "no Gilded title yet")
      ck(T:FairePrice("card", d.cards[3].id) == nil, "Lhara only sells cards you're missing")
      f.album[d.cards[3].id] = nil
      ck(T:FairePrice("card", d.cards[3].id) == 40, "a missing Uncommon costs 40 tokens")
      f.album[d.cards[3].id] = 1
      f.tickets = 1e6
      for i = 1, 50 do
        T:FaireDraw(100)
        if f.gilded.beasts then break end
      end
      ck(f.gilded.beasts and T.db.titles["Gilded Keeper of Beasts"], "a full Gilded deck: the Gilded title")

      -- Lhara: spares for tokens, missing cards, past prizes, card backs; never tickets
      T.db.faire = nil
      f = T:FaireState()
      f.album.beasts_2, f.spares.beasts_2 = 2, 3
      f.album.beasts_8, f.spares.beasts_8 = 2, 1
      f.album.beasts_a, f.spares.beasts_a = 2, 1
      ck(T:FaireSellSpares("beasts_2", 2) == 6 and f.spares.beasts_2 == 1 and f.tokens == 6, "2 Uncommon spares: 6 tokens")
      ck(T:FaireSellSpares() == 3 + 25 + 80 and f.tokens == 114 and next(f.spares) == nil, "every spare: Uncommon 3, Eight 25, Ace 80")
      ck(T:FaireSellSpares() == 0, "no spares left")
      ck(T:FairePrice("card", "portals_5") == 100 and T:FairePrice("card", "portals_8") == 300 and T:FairePrice("card", "portals_a") == 600, "card prices 40 / 100 / 300 / 600")
      ck(T:FaireBuy("card", "portals_5") and f.album.portals_5 == 1 and f.tokens == 14, "buy a missing card")
      ck(not T:FaireBuy("card", "portals_8") and f.album.portals_8 == nil, "not enough tokens")
      ck(T:FairePrice("back", "darkmoon") == nil and T:FairePrice("back", "horde") == 150, "card backs: Darkmoon free, the rest 150")
      f.tokens = 150
      ck(T:FaireBuy("back", "horde") and f.backs.horde and f.back == "horde" and f.tokens == 0, "buy a card back")
      ck(T:SetFaireBack("darkmoon") and not T:SetFaireBack("goblin"), "pick an owned back")
      ck(T:FairePrice("ticket", "x") == nil, "Lhara never sells tickets")
      -- past featured prizes (the banner moved on): Legendary 400, Epic 150, never the current ones
      local realQWK = T.QuestWeekKey
      T.QuestWeekKey = function() return F.EPOCH end
      ck(T:FaireFortnight() == 0, "fortnight 0 at the start")
      local legs, epics = T:FairePastPrizes()
      ck(#legs == 0 and #epics == 0, "nothing past in fortnight 0")
      local cur0 = T:FaireBanner()
      f.shift = 1
      legs, epics = T:FairePastPrizes()
      ck(#legs == 1 and legs[1].id == cur0.legendary.id and #epics == 2, "fortnight 1: fortnight 0's prizes are past")
      ck(T:FairePrice("prize", cur0.legendary.id) == 400 and T:FairePrice("prize", cur0.epics[1].id) == 150, "past prizes: 400 and 150")
      ck(T:FairePrice("prize", T:FaireBanner().legendary.id) == nil, "the current featured prize isn't sold")
      f.tokens = 400
      ck(T:FaireBuy("prize", cur0.legendary.id) and f.prizes[cur0.legendary.id] and f.tokens == 0, "buy a past Legendary")
      ck(T:FairePrice("prize", cur0.legendary.id) == nil, "an owned prize isn't sold")
      f.shift = nil

      -- the banner: every second Tuesday, the next one shown in advance
      local function key(days)
        local y, m, dd = F.EPOCH:match("^(%d%d%d%d)(%d%d)(%d%d)$")
        return date("%Y%m%d", time({ year = tonumber(y), month = tonumber(m), day = tonumber(dd) + days, hour = 12 }))
      end
      T.QuestWeekKey = function() return key(7) end
      ck(T:FaireFortnight() == 0, "the second week is the same fortnight")
      T.QuestWeekKey = function() return key(14) end
      ck(T:FaireFortnight() == 1, "two weeks on: the next fortnight")
      T.QuestWeekKey = function() return key(7 * 33) end
      ck(T:FaireFortnight() == 16, "33 weeks on: fortnight 16")
      T.QuestWeekKey = function() return "19990105" end
      ck(T:FaireFortnight() == 0, "before the start: fortnight 0")
      local live = 0
      for _, p in ipairs(F.FEATURED) do if not p.later then live = live + 1 end end
      local seenLeg, seenEpic = {}, {}
      for i = 0, 2 * live - 1 do
        local b = T.FaireBannerOf(i)
        ck(not b.legendary.later, "a later prize is never featured")
        seenLeg[b.legendary.id] = (seenLeg[b.legendary.id] or 0) + 1
        ck(b.epics[1] ~= b.epics[2], "two different Epics")
        seenEpic[b.epics[1].id] = true; seenEpic[b.epics[2].id] = true
        ck(T.FaireBannerOf(i + 1).legendary ~= b.legendary or live == 1, "the Legendary changes every fortnight")
      end
      local nEpic = 0
      for _ in pairs(seenEpic) do nEpic = nEpic + 1 end
      ck(nEpic == 8, "all 8 Carnival Epics come round")
      for id, n in pairs(seenLeg) do ck(n == 2, "each live Legendary twice in two rounds") end

      -- duplicates of a featured Epic pay 25 tokens; all 8 give "of the Darkmoon"
      T.db.faire = nil
      f = T:FaireState()
      T.db.titles = {}
      for i = 1, 7 do f.prizes[F.CARNIVAL[i].id] = 1 end
      f.tickets = 1e6
      local dupEpic = false
      for i = 1, 60 do
        for _, rr in ipairs(T:FaireDraw(100)) do
          if rr.k == "prize" and rr.r == 4 and rr.tag == "owned" then
            dupEpic = true
            ck(rr.tokens == 25, "a featured Epic you have: 25 tokens")
          end
        end
        if dupEpic then break end
      end
      ck(dupEpic, "a duplicate featured Epic came up")
      ck(not T.db.titles["of the Darkmoon"], "7 of 8 Carnival pieces: no title yet")
      -- the 8th, bought from Lhara once its fortnight has passed: the whole set gives "of the Darkmoon"
      T.QuestWeekKey = function() return F.EPOCH end
      f.shift = 4
      f.tokens = 150
      ck(T:FaireBuy("prize", F.CARNIVAL[8].id) and T.db.titles["of the Darkmoon"], "the whole Carnival set: of the Darkmoon")
      f.shift = nil
      T.QuestWeekKey = realQWK

      -- a Legendary that isn't featured: a missing Ace, then a past featured Legendary you missed, then
      -- another copy of an Ace, so Aces turn Gilded and give Spares
      T.db.faire = nil
      f = T:FaireState()
      T.QuestWeekKey = function() return F.EPOCH end
      f.album.beasts_a = 1
      local function nonFeatured()
        for i = 1, 400 do
          f.pity.l, f.pity.guar = 88, nil
          local rr = T:FaireDraw(1)[1]
          if not rr.feat then return rr end
        end
      end
      ck(T:FaireCardChance("beasts_a") == 0 and near(T:FaireCardChance("portals_a"), T.FaireOddsFor(f.pity)[5] * 0.5 / 3), "Ace odds: only the missing ones while you miss one")
      f.tickets = 1e6
      local rr = nonFeatured()
      ck(rr and rr.k == "card" and F.CARD_BY_ID[rr.id].rarity == 5 and rr.tag == "new" and rr.id ~= "beasts_a", "a missing Ace first")
      for _, cc in ipairs(F.CARDS_BY_RARITY[5]) do f.album[cc.id] = f.album[cc.id] or 1 end
      f.pity.l, f.pity.guar = 0, nil
      ck(near(T:FaireCardChance("beasts_a"), T.FaireOddsFor(f.pity)[5] * 0.5 / 4), "every Ace yours: each one a quarter of the non-featured Legendaries")
      rr = nonFeatured()
      ck(rr and rr.k == "card" and F.CARD_BY_ID[rr.id].rarity == 5 and rr.tag == "gilded", "every Ace yours: another copy turns one Gilded")
      -- a past featured Legendary you missed comes before more Ace copies
      local cur0 = T:FaireBanner()
      f.prizes[cur0.legendary.id] = nil   -- (the featured draws above gave it: say it was missed)
      f.shift = 1
      f.pity.guar = nil
      ck(T:FaireCardChance("beasts_a") == 0, "Ace copies wait while a past featured Legendary is missing")
      rr = nonFeatured()
      ck(rr and rr.k == "prize" and rr.id == cur0.legendary.id and rr.tag == "new", "a past featured Legendary you missed")
      f.shift = nil
      T.QuestWeekKey = realQWK

      -- real play only (draws, Paleo and Lhara, nothing written by hand): a whole deck Gilded, its Tarot
      -- Halo and Gilded title, then a re-deal from Spares
      T.db.faire = nil
      T.db.titles = {}
      f = T:FaireState()
      T.QuestWeekKey = function() return F.EPOCH end
      f.tickets = 1e7
      local beasts = F.DECK_BY_KEY.beasts
      local dealt, turned, redealt, bought = 0, false, false, 0
      for i = 1, 600 do
        T:FaireDraw(100)
        dealt = dealt + 100
        -- Lhara sells a card you're missing when the tokens cover it
        for _, cc in ipairs(beasts.cards) do
          if T:FairePrice("card", cc.id) and f.tokens >= T:FairePrice("card", cc.id) and T:FaireBuy("card", cc.id) then bought = bought + 1 end
        end
        if not turned and T:FaireCanTurnIn("beasts") then turned = T:FaireTurnIn("beasts") end
        if turned and f.gilded.beasts and T:FaireCanRedeal("beasts") then redealt = T:FaireRedeal("beasts"); break end
      end
      ck(f.gilded.beasts and T.db.titles["Gilded Keeper of Beasts"] and T:FaireDeckCount("beasts", true) == 8, "draws alone make a Gilded deck (" .. dealt .. " draws)")
      ck(T:Owned("MAGE")[beasts.halo] or not T.ITEMS[beasts.halo], "the Gilded deck's Tarot Halo for every cat")
      ck(turned and redealt, "draws alone make a re-deal: a Spare of all 8 cards, the Ace too (" .. dealt .. " draws)")
      ck(dealt <= 20000, "a Gilded deck and a re-deal in a sensible number of draws: " .. dealt)
      T.QuestWeekKey = realQWK

      -- Sayge's Reading: free once a day, three cards, yours counts toward pity
      T.db.faire = nil
      f = T:FaireState()
      ck(T:FaireReadingReady(), "the Reading is ready")
      local t0 = f.tickets
      local rd = T:FaireReading()
      ck(rd and #rd == 3 and rd[1].src == "reading" and rd[2].seen and rd[3].seen, "three cards: yours and two Sayge also saw")
      ck(f.tickets == t0 + (rd[1].k == "tickets" and rd[1].n or 0) and f.stats.draws == 1 and #f.history == 1
        and f.pity.l == (rd[1].r == 5 and 0 or 1), "free, and a normal draw that counts toward pity")
      ck(T:FaireReading() == nil and not T:FaireReadingReady(), "once a day")
      for _, x in ipairs(rd) do ck(x.r >= 1 and x.r <= 5 and T:FaireResultText(x) ~= "", "every card has a face") end
      f.readingDay = "19990101"
      ck(T:FaireReading() ~= nil, "a new day, a new Reading")

      -- texts: no exclamation marks
      T.db.faire = nil
      f = T:FaireState()
      f.tickets = 1e6
      local out = T:FaireDraw(100)
      local summary = T:FaireSummary(out)
      ck(summary:match("^100 cards: %d+ new, %d+ Gilded"), "the Haul summary: " .. summary)
      ck(not summary:find("!", 1, true), "no exclamation marks in the summary")
      for _, x in ipairs(out) do ck(not T:FaireResultText(x):find("!", 1, true), "no exclamation marks: " .. T:FaireResultText(x)) end

      return table.concat(fails, "\n")
    ''')
    if r:
        fails.extend(r.split("\n"))

    # ---------------------------------------------------------------- Draw(5) is five single draws, and the seed survives a crash
    lua.execute("TapCatForever.db.faire = nil")
    lua.execute(r'''
      local T = TapCatForever
      T:SetClass("MAGE")
      local f = T:FaireState()
      f.tickets = 5000
      f.pouchMigrated = true   -- (the welcome tickets were given at the first login)
      f.seed = %d
      f.pity.l, f.pity.e, f.pity.r = 60, 20, 5
      f.deckBoxes = 2
      for _, c in ipairs(T.FAIRE.CARDS) do if c.rarity == 2 then f.album[c.id] = 1 end end
    ''' % (seed % 2000000000 + 7))
    save = lua.execute(SER)

    def fresh(sv):
        l2 = load_addon(login=False)
        l2.execute("TapCatForeverDB = " + sv)
        l2.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
        l2.execute("TapCatForever:SetClass('MAGE')")
        return l2

    a = fresh(save)
    a.execute("TapCatForever:FaireDraw(5); TapCatForever:FaireDraw(5)")
    b = fresh(save)
    b.execute("for i = 1, 10 do TapCatForever:FaireDraw(1) end")
    da, db_ = a.execute(DIGEST), b.execute(DIGEST)
    ck(da == db_, "two Spreads of Five equal ten single draws:\n%s\n%s" % (da[:300], db_[:300]))
    c = fresh(save)
    c.execute("TapCatForever:FaireDraw(10)")
    ck(c.execute(DIGEST) == da, "Draw(10) equals ten single draws")

    # a crash before the game saves: the save from before the draw deals exactly the same cards
    # (the reveal is told only after everything is saved and given)
    a = fresh(save)
    a.execute(r'''
      local T = TapCatForever
      _seenAtReveal = nil
      function T:PlayFaireReveal(list, kind)
        local f = self:FaireState()
        local back = 0
        for _, x in ipairs(list) do if x.k == "tickets" then back = back + x.n end end
        _seenAtReveal = { n = #list, hist = #f.history, tickets = f.tickets - back, kind = kind, last = f.history[#f.history] == list[#list] }
        _ticketsAfter = f.tickets
      end
      T:FaireDraw(20)
    ''')
    ck(a.eval("_seenAtReveal.n == 20 and _seenAtReveal.hist == 20 and _seenAtReveal.tickets == 4800 and _seenAtReveal.last and _seenAtReveal.kind == 'grid'"),
       "the reveal starts after the tickets, history and prizes are saved")
    after = a.execute(SER)
    first = a.execute(DIGEST)
    crashed = fresh(save)
    crashed.execute("TapCatForever:FaireDraw(20)")
    ck(crashed.execute(DIGEST) == first, "a crash before the save: the same 20 cards again, never a reroll")
    reloaded = fresh(after)
    ck(reloaded.execute(DIGEST) == first, "a reload after the draw keeps every card, ticket and the seed")
    ck(reloaded.eval("TapCatForever:FaireState().tickets") == a.eval("_ticketsAfter") and a.eval("_ticketsAfter") < 5000, "the tickets stay spent")
    # the Reading can't be rerolled either: your card is rolled first, whichever card you pick
    a = fresh(save)
    a.execute("TapCatForever:FaireReading()")
    b = fresh(save)
    b.execute("TapCatForever:FaireReading()")
    ck(a.execute(DIGEST) == b.execute(DIGEST), "Sayge's Reading gives the same card after a crash")

    # nothing about a deal moves the next card's numbers: a crash and a deal for another cat, or with a
    # cat that has Trade Gold income, deals the same rarities and cards (only what a Common prize is for
    # the cat can change)
    a = fresh(save)
    a.execute("TapCatForever:FaireDraw(100, 'MAGE')")
    b = fresh(save)
    b.execute("TapCatForever:FaireDraw(100, 'WARRIOR')")
    c = fresh(save)
    c.execute("TapCatForever.GatherIncome = function() return 2 end; TapCatForever:FaireDraw(100, 'MAGE')")
    ca, cb, cc = a.execute(CARDS), b.execute(CARDS), c.execute(CARDS)
    ck(ca == cb, "a crash and a deal for another cat: the same rarities and cards\n%s\n%s" % (ca[:300], cb[:300]))
    ck(ca == cc, "a cat with Trade Gold income: the same rarities and cards\n%s\n%s" % (ca[:300], cc[:300]))
    ck(a.eval("TapCatForever:FaireState().history[1].cls") == "MAGE" and b.eval("TapCatForever:FaireState().history[1].cls") == "WARRIOR", "each deal went to its cat")
    # the Reading and Deck Boxes have streams of their own: doing one first never moves the deck's
    seeds = "local f = TapCatForever:FaireState(); return f.seed .. ':' .. f.seedRead .. ':' .. f.seedBox"
    a = fresh(save)
    a.execute("TapCatForever:FaireReading(); TapCatForever:FaireOpenDeckBox(); TapCatForever:FaireDraw(20)")
    b = fresh(save)
    b.execute("TapCatForever:FaireDraw(20); TapCatForever:FaireOpenDeckBox(); TapCatForever:FaireReading()")
    ck(a.execute(seeds) == b.execute(seeds), "the Reading or a Deck Box first leaves the deck's numbers where they were")
    ck(a.eval("#TapCatForever:FaireState().history") == 22, "the Reading, a Deck Box and 20 cards")

    # a save from before the Faire existed (no seed yet): the first seed comes from the save as it was
    # loaded, so a crash before the first save deals the same cards, whatever happened after login
    lua.execute("local f = TapCatForever.db.faire; f.seed, f.seedRead, f.seedBox = nil, nil, nil")
    seedless = lua.execute(SER)
    lua.execute("TapCatForever.db.taps = (TapCatForever.db.taps or 0) + 777")
    other = lua.execute(SER)
    a = fresh(seedless)
    a.execute("TapCatForever:FaireDraw(20)")
    b = fresh(seedless)
    b.execute("local T = TapCatForever; T.db.taps = (T.db.taps or 0) + 500; T:AddCoins(1234); T:FaireDraw(20)")
    ck(a.execute(CARDS) == b.execute(CARDS), "a save with no seed: the same first cards after a crash, whatever was played after login")
    o = fresh(other)
    o.execute("TapCatForever:FaireDraw(20)")
    ck(o.eval("TapCatForever:FaireState().seed") != a.eval("TapCatForever:FaireState().seed"), "another account starts from another seed")

    # an error part way through a deal: the cards dealt are kept and shown, the rest cost nothing
    a = fresh(save)
    a.execute(r"""
      local T = TapCatForever
      local f = T:FaireState()
      f.tickets = 1000
      local real, calls = T.AddCoins, 0
      T.AddCoins = function(self, ...) calls = calls + 1; if calls == 3 then error("boom") end; return real(self, ...) end
      _shown = nil
      function T:PlayFaireReveal(list) _shown = #list end
      _ok, _err = pcall(T.FaireDraw, T, 100)
      T.AddCoins = real
      local back = 0
      for _, e in ipairs(f.history) do if e.k == "tickets" then back = back + e.n end end
      _dealt, _back, _left, _spent = #f.history, back, f.tickets, f.stats.spent
    """)
    dealt = a.eval("_dealt")
    ck(not a.eval("_ok") and "boom" in str(a.eval("_err")), "the error still shows")
    ck(1 <= dealt < 100 and a.eval("_shown") == dealt, "the cards dealt before the error are revealed: %s" % dealt)
    ck(a.eval("_left") == 1000 - 10 * dealt + a.eval("_back") and a.eval("_spent") == 10 * dealt,
       "only the cards dealt cost tickets: %s left after %s cards" % (a.eval("_left"), dealt))

    # ---------------------------------------------------------------- test boosts, Casino, words
    lua.execute("TapCatForever.db.ui.testMode = true; TapCatForever.db.faire = nil")
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local keys = {}
      for _, b in ipairs(T.TEST_BOOSTS) do if b.group == "Faire" then keys[b.key] = b end end
      for _, k in ipairs({ "faire100", "faire1000", "fairetokens", "fairebox", "fairelegpity", "faireepicpity", "fairefeat",
          "fairecards", "faireshort", "fairegilded", "fairespares", "fairebanner", "fairefortunes" }) do
        ck(keys[k], "test boost " .. k)
      end
      ck(not keys.fairefeat.all and not keys.fairespares.all and not keys.fairebanner.all and keys.faire100.all, "which boosts are in All")
      local f = T:FaireState()
      ck(T:TestBoost("faire100") and f.tickets == 100, "+100 tickets")
      ck(T:TestBoost("faire1000") and f.tickets == 1100, "+1,000 tickets")
      ck(T:TestBoost("fairetokens") and f.tokens == 500, "+500 tokens")
      ck(T:TestBoost("fairebox") and f.deckBoxes == 1, "a Deck Box")
      ck(T:TestBoost("fairelegpity") and f.pity.l == 85, "Legendary pity to 85")
      ck(T:TestBoost("faireepicpity") and f.pity.e == 29, "Epic pity to 29")
      ck(T:TestBoost("fairefeat") and f.pity.guar, "featured guarantee")
      ck(T:TestBoost("faireshort") and T:FaireDeckCount("beasts") == 7 and not T:FaireCanTurnIn("beasts"), "one card short in each deck")
      ck(T:TestBoost("fairecards") and T:FaireCanTurnIn("portals"), "every card")
      ck(T:TestBoost("fairegilded") and T:FaireDeckCount("warlords", true) == 8 and f.gilded.warlords, "all Gilded")
      ck(T:TestBoost("fairespares") and f.spares.beasts_2 == 3, "+3 spares")
      ck(T:TestBoost("fairefortunes") and T:FaireFortuneBanked("speed") == 8 * 3600, "8 h of every Fortune banked")
      local b0 = T:FaireFortnight()
      ck(T:TestBoost("fairebanner") and T:FaireFortnight() == b0 + 1, "next banner")
      ck(T:TestBoostAll("Faire") >= 9, "All Faire boosts")
      T:AddTickets(30, "test", true)
      T:FaireReading()
      T:TestNewDay()
      ck(T:FaireJar() == 0 and T:FaireReadingReady(), "New day: the Jar and Sayge's Reading start over")
      return table.concat(fails, "\n")
    ''')
    if r:
        fails.extend(r.split("\n"))

    for name in ("Casino.lua", "UI_Casino.lua"):
        src = open(os.path.join(ROOT, name), encoding="utf-8").read()
        ck("AddTickets" not in src and "FaireState" not in src, "%s never pays or takes tickets" % name)
    for name in ("Faire.lua", "FaireData.lua"):
        src = open(os.path.join(ROOT, name), encoding="utf-8").read()
        ck("!" not in src and "—" not in src, "%s: no exclamation marks or em dashes" % name)
        ck("random(" not in src, "%s: never math.random" % name)
    adv = open(os.path.join(ROOT, "Adventure.lua"), encoding="utf-8").read()
    ck('FaireFortuneMult("speed", run.class)' in adv, "the Fortune of Agility speeds up the cat's attacks in Adventure")
    toc = open(os.path.join(ROOT, "TapCatForever.toc")).read().split()
    ck(toc.index("FaireData.lua") + 1 == toc.index("Faire.lua") and toc.index("TestTools.lua") < toc.index("FaireData.lua"),
       "FaireData.lua then Faire.lua, after TestTools.lua")

    assert not fails, "faire section:\n  " + "\n  ".join(fails)
    print("faire section (Prize Tickets and the Jar, odds shown = odds rolled, 3M draws: %s, hard pity 10/30/89, featured within %d,"
          " Draw(5) = 5 singles, the seed survives a crash, Album, Paleo, Lhara, Reading, Deck Box, Fortunes, banner, boosts): all checks passed"
          % (" / ".join("%.2f" % x for x in rates), maxF))

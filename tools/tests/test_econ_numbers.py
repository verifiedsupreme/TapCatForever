# 1.9.0 economy: every payout and price the approved proposal changed (notes/1.9.0/economy_proposal.md,
# sections 3 and 4), read from the real code and, where it is cheap, paid or charged through it.
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

HEAD = r'''
  local T = TapCatForever
  local F = T.FAIRE
  local db = T.db
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
'''
TAIL = r'''
  return table.concat(fails, "\n")'''


def check(seed, load_addon):
    fails = []

    def run(lua, code):
        r = lua.execute(HEAD + code + TAIL)
        if r:
            fails.extend(r.split("\n"))

    lua = load_addon()
    lua.execute("math.randomseed(%d)" % (seed % 2147483647))
    lua.execute("TapCatForever:SetClass('MAGE')")

    # ---------------------------------------------------------------- section 3: pay out more
    run(lua, r'''
      -- tapping: a TapCoin per 25 taps (10 a second still earn)
      local cd = T:CD()
      cd.level = T.MAX_LEVEL
      local gi = T.GrantItem
      T.GrantItem = function() end
      local v0 = db.coins + db.coinFrac
      for i = 1, 250 do T:Tap(); _clock = _clock + 0.2 end
      T.GrantItem = gi
      ck(math.abs(db.coins + db.coinFrac - v0 - 10) < 1e-6, "250 taps: 10 TapCoins: " .. (db.coins + db.coinFrac - v0))
      ck(T.TAP_COIN_CAP == 10, "the 10-a-second limit stays")
      -- the login treat: 50 + 10 a streak day (60 to 150)
      ck(T.DailyTreat(1) == 60 and T.DailyTreat(3) == 80 and T.DailyTreat(10) == 150 and T.DailyTreat(25) == 150, "login treat 60 / 80 / 150")
      db.daily.last = ""
      local c0 = db.coins
      T:CheckDaily()
      ck(db.coins == c0 + T.DailyTreat(db.daily.streak), "the treat pays it")
      -- test mode's New day gives the next day's treat, and the streak goes on
      db.ui.testMode = true
      local s0, c1 = db.daily.streak, db.coins
      T:TestNewDay()
      ck(db.daily.streak == s0 + 1 and db.coins >= c1 + T.DailyTreat(s0 + 1), "New day: the next treat, streak " .. db.daily.streak)
      db.ui.testMode = false
      -- daily bounties x3, the Purse 150, the coffer 75 / 100 / 100, the Jar's overflow 20
      ck(F.BOUNTY_COIN_MULT == 3, "bounties x3")
      for _, tpl in ipairs(T.QUEST_TEMPLATES.daily) do
        local qd = T.QuestMakeDaily(tpl, db, 1)
        ck(qd.reward == tpl[5][1] * 3, "bounty " .. tpl[1] .. " x3: " .. qd.reward)
      end
      ck(F.PURSE_COINS == 150, "Silas's Purse 150")
      ck(F.COFFER_GRADES[1].coins == 75 and F.COFFER_GRADES[2].coins == 100 and F.COFFER_GRADES[3].coins == 100, "coffer 75 / 100 / 100")
      ck(F.JAR_OVERFLOW_COINS == 20, "Ticket Jar overflow 20")
      -- Sayge's deck: a TapCoin prize 60 to 120, 10 tickets back, first copies 150 / 400 (was 20 to 50, 3, 25 / 75)
      ck(F.COIN_PRIZE[1] == 60 and F.COIN_PRIZE[2] == 120, "the Faire's TapCoin prize 60 to 120")
      ck(F.TICKETS_BACK == 10, "the Faire's tickets prize hands back 10")
      ck(F.FIRST_COPY_COINS[2] == 150 and F.FIRST_COPY_COINS[3] == 400, "first copies 150 / 400")
      -- a TapCoin prize is worth at least about the 10 tickets a draw costs, at the Jar's rate (20 for 3 tickets)
      ck(F.COIN_PRIZE[1] >= 0.9 * F.TICKETS_PER_DRAW * F.JAR_OVERFLOW_COINS / 3, "the smallest TapCoin prize is about a draw's tickets")
      -- Professor Paleo: a deck's turn-in 2,000 (was 1,000), a re-deal 750 (was 300). The turn-in pays more
      -- than the deck's first copies (3 Uncommon, 3 Rare), and a re-deal (8 Spares) more than a first Rare
      ck(F.TURNIN_COINS == 2000 and F.REDEAL_COINS == 750, "turn-in 2,000, re-deal 750")
      local firsts = 0
      for _, c in ipairs(F.DECKS[1].cards) do firsts = firsts + (F.FIRST_COPY_COINS[c.rarity] or 0) end
      ck(firsts == 1650 and F.TURNIN_COINS > firsts, "a turn-in pays more than its deck's first copies: " .. firsts)
      ck(F.REDEAL_COINS > F.FIRST_COPY_COINS[3], "a re-deal pays more than a first Rare")
      -- (1.9.1) the weekly quest's tiers: 40,000 / 10,000 / 20,000 TapCoins (70,000 in all; 1.9.0 paid 50,000),
      -- 25 / 25 / 50 Prize Tickets, a Strongbox, a Strongbox and a Heroic Cache
      local WT = T.WEEKLY_TIERS
      ck(WT[1].coins == 40000 and WT[2].coins == 10000 and WT[3].coins == 20000, "weekly tiers 40,000 / 10,000 / 20,000")
      ck(WT[1].tickets == 25 and WT[2].tickets == 25 and WT[3].tickets == 50, "weekly tier tickets 25 / 25 / 50")
      ck(WT[1].chest == "strong" and WT[2].chest == "strong" and WT[3].chest == "heroic", "weekly tier chests")
      ck(T.WEEKLY_QUEST_COINS == 50000, "1.9.0's weekly (carried over) 50,000")
      ck(T.ADV_WEEK_DAY_CAP == 6 * 3600, "Adventurer's Week counts 6 hours a day at most")
      ck(T.ORDERS_WEEK_DAY_CAP == 12, "Master Artisan counts 12 work orders a day at most")
      -- Weekly Commissions 450 / 1,050 / 2,250
      local CT = T.COMMISSION_TIERS
      ck(CT[1].coins == 450 and CT[2].coins == 1050 and CT[3].coins == 2250, "Commissions 450 / 1,050 / 2,250")
      -- real WoW dungeon and raid bosses 15 / 30
      ck(T.DUNGEON_BOSS_COINS.party == 15 and T.DUNGEON_BOSS_COINS.raid == 30, "real bosses 15 / 30")
      -- work orders 50 / 40 / 20
      ck(T.ORDER_COINS.daily == 50 and T.ORDER_COINS.rare == 40 and T.ORDER_COINS.gear == 20, "work orders 50 / 40 / 20")
      -- level-ups 25 + 5 x level (325 at 60)
      ck(T.LevelReward(2) == 35 and T.LevelReward(10) == 75 and T.LevelReward(60) == 325, "level-ups 25 + 5 x level")
      -- chest coins: every range doubled
      local want = { pouch = { 4, 10, 80, 160 }, strong = { 6, 16, 160, 300 }, heroic = { 10, 30, 300, 600 },
                     dungeon = { 6, 16, 160, 300 }, raid = { 10, 30, 300, 600 } }
      for key, w in pairs(want) do
        local c = T.CHEST_BY_KEY[key].coins
        ck(c.tiny[1] == w[1] and c.tiny[2] == w[2] and c.big[1] == w[3] and c.big[2] == w[4], "chest coins doubled: " .. key)
      end
      -- found gear sells for twice what it did
      local n = 0
      for _, it in pairs(T.GEAR) do
        if not it.crafted and n < 200 then
          n = n + 1
          local f = it.q <= 1 and 0.05 or it.q == 2 and 0.15 or it.q == 3 and 0.35 or it.q == 4 and 1.0 or 3
          local v, cur = T:GearSellValue(it)
          ck(cur == "coins" and v == 2 * math.max(1, math.floor(it.ilvl * f)), "gear sale doubled: " .. tostring(it.name) .. " " .. v)
        end
      end
      ck(n > 50, "gear checked")
      -- party expeditions 15 an hour (Normal, one hour, two players' bonus)
      local _, coins = T.GroupExpRewards("x", 3, 1, 2)
      ck(T.GX.COINS_PER_HOUR == 15 and coins == math.floor(15 * 1 * 1.1 + 0.5), "party expeditions: 15 an hour on Normal (with the second player's 10%): " .. tostring(coins))
    ''')

    # ---------------------------------------------------------------- solo expeditions 75% / 15%
    run(lua, r'''
      ck(T.EXPEDITION_WIN_SHARE == 0.75 and T.EXPEDITION_FAIL_SHARE == 0.15, "solo expeditions 75% / 15%")
      local members = {}
      for i, cl in ipairs(T.CLASSES) do if i <= 3 then members[i] = cl.key; T:CD(cl.key).level = T.MAX_LEVEL end end
      local realTime = time
      local clock = realTime()
      time = function(t) if t then return realTime(t) end return clock end
      for _, chance in ipairs({ 1, 0 }) do
        for k = 1, 20 do
          db.expeditions = { active = {} }
          ck(T:StartExpedition("sm", members), "an expedition starts")
          local ex = db.expeditions.active[1]
          ex.chance = chance
          clock = ex.finish + 1
          -- the expedition's own pay is the first AddCoins; the field haul and chests can add more after it
          local first, realAdd = nil, T.AddCoins
          T.AddCoins = function(self, n, ...) if first == nil then first = n end return realAdd(self, n, ...) end
          T:ClaimExpedition(1)
          T.AddCoins = realAdd
          local got, e = first or 0, T.EXPEDITION_BY_KEY.sm
          if chance == 1 then
            ck(got >= math.floor(e.coins * 0.75 * 0.8) and got <= math.floor(e.coins * 0.75 * 1.2), "a success pays about 75%: " .. got)
          else
            ck(got == math.floor(e.coins * 0.15), "a failure pays 15%: " .. got)
          end
        end
      end
      time = realTime
    ''')

    # ---------------------------------------------------------------- section 4: up the prices
    run(lua, r"""
      -- Daily Wares: Rare 1,000, Epic 3,000, Legendary 12,500; Common 60 and Uncommon 180 stay
      local R = T.RARITY
      ck(R[1].price == 60 and R[2].price == 180 and R[3].price == 1000 and R[4].price == 3000 and R[5].price == 12500, "Daily Wares prices")
      ck(R[5].salvage == 1000, "Legendary salvage stays 1,000")
      local rare
      for _, it in ipairs(T.ITEM_LIST) do if it.source == "loot" and it.rarity == 3 and not db.owned[it.id] and not rare then rare = it end end
      ck(rare and rare.price == 1000, "a Rare cosmetic is 1,000")
      if rare then
        db.coins = 999
        ck(not T:BuyItem(rare.id) and not db.owned[rare.id], "999 doesn't buy it")
        db.coins = 1000
        ck(T:BuyItem(rare.id) and db.owned[rare.id] and db.coins == 0, "1,000 does")
      end
      -- shop skins: Rare x2 (3,600 to 5,000), Epic and Legendary x2.5 (15,000 to 30,000), the rest as they were
      local lo, hi, total = { }, { }, 0
      for _, it in ipairs(T.ITEM_LIST) do
        if it.slot == "skin" and it.skinPrice then
          local r = it.rarity
          lo[r] = math.min(lo[r] or 1e9, it.skinPrice); hi[r] = math.max(hi[r] or 0, it.skinPrice)
          if r >= 4 then total = total + it.skinPrice end
        end
      end
      ck(lo[3] == 3600 and hi[3] == 5000, "Rare skins 3,600 to 5,000: " .. tostring(lo[3]) .. " " .. tostring(hi[3]))
      ck(math.min(lo[4], lo[5]) == 15000 and math.max(hi[4], hi[5]) == 30000, "Epic and Legendary skins 15,000 to 30,000")
      ck(total == 146250, "all 7 Epic and Legendary skins: 146,250: " .. total)
      ck(lo[1] == 300 and hi[2] == 800, "Common and Uncommon skins stay 300 to 800")
      -- the Skin of the Day is still a fifth off
      local shop = db.shop
      T:FeaturedSkin()
      shop.featured[db.class] = "skin_spectral"
      ck(T:SkinPrice(T.ITEMS.skin_spectral) == 24000, "Skin of the Day: 30,000 becomes 24,000")
      -- a skin already owned stays owned and isn't charged again
      db.owned.skin_lion = 1
      db.coins = 50000
      ck(not T:BuySkin("skin_lion") and db.owned.skin_lion and db.coins == 50000, "an owned skin stays owned, nothing charged")
      -- chests
      -- (1.9.2) Strongbox 900 and Heroic Cache 2,750 (1.9.0: 800 and 2,500; tools/tests/test_crate_prices.py)
      ck(T.CHEST_BY_KEY.strong.cost == 900 and T.CHEST_BY_KEY.heroic.cost == 2750, "Strongbox 900, Heroic Cache 2,750")
      db.coins = 900
      local n0 = db.stats.chests
      T:OpenChest("strong")
      ck(db.stats.chests == n0 + 1 and db.coins < 900, "a Strongbox for 900")
      if T.reel then T.reel:Hide(); T.reel.queue = {}; T.reel.pending = {} end
      -- the Daily Wares' New Stock: 200, 400, 800, 1,600, then 3,200
      shop.rerolls = 0
      local want = { 200, 400, 800, 1600, 3200, 3200, 3200 }
      for k, w in ipairs(want) do
        ck(T:RerollCost() == w, "New Stock " .. k .. ": " .. w .. " (" .. T:RerollCost() .. ")")
        shop.rerolls = shop.rerolls + 1
      end
      -- the bounty reroll: the first free, then 100, 250, 500 and 500
      T:EnsureQuests()
      local b = T:FaireBountyState()
      b.freeDay, b.paidDay, b.paidN = "", "", 0
      local costs = {}
      for k = 1, 5 do
        db.quests.daily[1] = T.QuestMakeDaily(T.QUEST_TEMPLATES.daily[5], db, 1)   -- an open bounty to reroll
        db.coins = 10000
        local c = T:BountyRerollCost()
        local c0 = db.coins
        local ok = T:RerollBounty(1)
        costs[#costs + 1] = c
        ck(ok and db.coins == c0 - c, "reroll " .. k .. " charged " .. c)
      end
      ck(costs[1] == 0 and costs[2] == 100 and costs[3] == 250 and costs[4] == 500 and costs[5] == 500, "rerolls: free, 100, 250, 500, 500: " .. table.concat(costs, ", "))
      b.paidDay = "19990101"   -- (a later server day starts the price over)
      b.freeDay = T.FaireServerDay()
      ck(T:BountyRerollCost() == 100, "the next day's first paid reroll is 100 again")
      -- Dye Vats: Basic 2,500 (starter), Two-Tone 40,000, Prismatic 150,000
      ck(T.DYE_VATS[1].coins == 2500 and T.DYE_VATS[2].coins == 40000 and T.DYE_VATS[3].coins == 150000, "Dye Vats 2,500 / 40,000 / 150,000")
      -- Weekly Commission couriers 1,125 / 1,875 / 3,000, still more than the commission pays
      local CT = T.COMMISSION_TIERS
      ck(CT[1].courier == 1125 and CT[2].courier == 1875 and CT[3].courier == 3000, "couriers 1,125 / 1,875 / 3,000")
      for i = 1, 3 do ck(CT[i].courier > CT[i].coins, "a courier costs more than its commission pays: tier " .. i) end
      -- the Satchel's Quartermaster refill 200
      ck(T.SATCHEL_REFILL_COINS == 200, "Satchel refill 200")
      -- starter items stay cheap: the racial piece 600, Lucky Respin and companions unchanged
      ck(T.RACE_PRICE == 600 and T.SLOTS_RESPIN_PRICE == 100000, "racial 600, Lucky Respin 100,000")
      -- (1.9.1, notes/1.9.1/casino_odds.md) the Casino a bit better: every house game about 97% back, still
      -- under 100% so it stays a TapCoin sink; lucky play 2,500 a day, its pays as before
      ck(T.DR.PAY_NUM == 194 and T.DR.PAY_DEN == 100 and T.RPS.PAY_NUM == 194 and T.RPS.PAY_DEN == 100, "death roll and rock paper scissors pay 1.94x")
      ck(T.DR.PAY_NUM / T.DR.PAY_DEN < 2 and T.RPS.PAY_NUM / T.RPS.PAY_DEN < 2, "a coin flip game pays under 2x: the house keeps an edge")
      ck(T.CASINO_LUCKY.pay_num == 210 and T.CASINO_LUCKY.slots_pay == 1.1 and T.CASINO_LUCKY.slots_respin == 0.15
         and T.CASINO_LUCKY.dr_roll == 0.27 and T.CASINO_LUCKY.rps_win == 0.55 and T.CASINO_LUCKY.bj_pay_num == 2, "lucky odds as before")
      ck(T.CASINO_LUCKY_CAP == 2500, "lucky play 2,500 a day: " .. tostring(T.CASINO_LUCKY_CAP))
      -- (1.9.2, notes/1.9.2/hotfix.md) the slots: any two alike pay 2x, 98.5% back, still under 100%
      local rtp, hit = T:SlotsExactRTP()
      ck(math.abs(rtp - 0.985) < 1e-9 and rtp < 1, "slots 98.5% back: " .. rtp)
      ck(math.abs(hit - 0.38) < 1e-9, "slots: a line on 38.0% of spins: " .. hit)
      ck(T.SLOT_PAY3.paw == 3 and T.SLOT_PAY3.yarn == 5 and T.SLOT_PAY3.cat == 100 and T.SLOT_PAY_TWO_CATS == 6 and T.SLOT_PAY_PAIR == 2,
         "slots: paws 3x, yarn 5x, cats 100x, two cats 6x, two alike 2x")
      -- a day of slots, its lucky play first, then house odds (notes/1.9.2/hotfix.md, The economy): lucky play
      -- 108.35% back, with Lucky Respin 118.43%; past it 15 of every 1,000 bet stay with the house (was 30)
      local lucky = rtp * T.CASINO_LUCKY.slots_pay
      local respin = lucky * (1 + T.CASINO_LUCKY.slots_respin * (1 - hit))
      local function day(bet, r) return math.floor(T.CASINO_LUCKY_CAP * (r - 1) - (bet - T.CASINO_LUCKY_CAP) * (1 - rtp) + 0.5) end
      ck(math.abs(lucky - 1.0835) < 1e-9 and math.abs(respin - 1.1842655) < 1e-9, "slots lucky odds: " .. lucky .. " " .. respin)
      ck(day(2500, lucky) == 209 and day(10000, lucky) == 96 and day(50000, lucky) == -504, "a day of slots: +209 / +96 / -504")
      ck(day(2500, respin) == 461 and day(10000, respin) == 348 and day(50000, respin) == -252, "a day of slots with Lucky Respin: +461 / +348 / -252")
      ck(lucky < 1.25 and respin < 1.25, "slots: lucky play stays under 125%")
      ck(T:CasinoHousePayText() == "1.94", "the pay the death roll and rock paper scissors show: " .. T:CasinoHousePayText())
    """)

    if fails:
        raise AssertionError("econ numbers:\n  " + "\n  ".join(fails))
    print("econ numbers section (taps 1 per 25, login treat 60-150, bounties x3, Purse 150, coffer 75/100/100, solo expeditions 75%/15%, "
          "party 15 an hour, Commissions 450/1,050/2,250, real bosses 15/30, work orders 50/40/20, chest coins and gear sales doubled, "
          "Jar overflow 20, Faire prizes 60 to 120 / 10 tickets / first copies 150 and 400 / turn-in 2,000 / re-deal 750, level-ups 25 + 5 x level; Daily Wares 1,000/3,000/12,500, skins x2 and x2.5 with Skin of the Day 20%% off, "
          "Strongbox 900, Heroic Cache 2,750 (1.9.2), New Stock 200 to 3,200, bounty rerolls free/100/250/500, Dye Vats 40,000 and 150,000, "
          "couriers 1,125/1,875/3,000, Satchel refill 200, starter prices kept, owned stays owned; 1.9.1 Casino: 1.94x, lucky play 2,500 a day; 1.9.2 slots 98.5%%, a line on 38%% of spins): all checks passed".replace("%%", "%"))

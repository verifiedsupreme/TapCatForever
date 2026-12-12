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
      -- daily bounties x3, the Purse 150, the coffer 75 / 100 / 100, the Jar's overflow 20
      ck(F.BOUNTY_COIN_MULT == 3, "bounties x3")
      for _, tpl in ipairs(T.QUEST_TEMPLATES.daily) do
        local qd = T.QuestMakeDaily(tpl, db, 1)
        ck(qd.reward == tpl[5][1] * 3, "bounty " .. tpl[1] .. " x3: " .. qd.reward)
      end
      ck(F.PURSE_COINS == 150, "Silas's Purse 150")
      ck(F.COFFER_GRADES[1].coins == 75 and F.COFFER_GRADES[2].coins == 100 and F.COFFER_GRADES[3].coins == 100, "coffer 75 / 100 / 100")
      ck(F.JAR_OVERFLOW_COINS == 20, "Ticket Jar overflow 20")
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
          local c0 = db.coins
          T:ClaimExpedition(1)
          local got, e = db.coins - c0, T.EXPEDITION_BY_KEY.sm
          if chance == 1 then
            ck(got >= math.floor(e.coins * 0.75 * 0.8) and got <= math.floor(e.coins * 0.75 * 1.2), "a success pays about 75%: " .. got)
          else
            ck(got == math.floor(e.coins * 0.15), "a failure pays 15%: " .. got)
          end
        end
      end
      time = realTime
    ''')

    if fails:
        raise AssertionError("econ numbers:\n  " + "\n  ".join(fails))
    print("econ numbers section (taps 1 per 25, login treat 60-150, bounties x3, Purse 150, coffer 75/100/100, solo expeditions 75%/15%, "
          "party 15 an hour, Commissions 450/1,050/2,250, real bosses 15/30, work orders 50/40/20, chest coins and gear sales doubled, "
          "Jar overflow 20, level-ups 25 + 5 x level): all checks passed")

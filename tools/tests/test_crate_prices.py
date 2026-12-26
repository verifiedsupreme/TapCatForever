# 1.9.3 crate prices (notes/1.9.3/crate_prices.md): the Shop's Adventurer's Strongbox 900 and Heroic Cache
# 2,750 TapCoins (were 800 and 2,500) and the Quartermaster's Guild Supply Crate 2,500 Guild Marks (was 2,000).
# The prices, buying one with exactly enough, refusing one short (nothing spent, nothing given), ten in a row
# charging exactly ten prices, the Shop's chest cards and banner and the Quartermaster's row showing the new
# prices and turning off when short, the test boosts, what stays the same (the Quartermaster's weekly Heroic
# Cache, the chests that are never sold), and a new account still tapping its way to a Strongbox in its first
# half hour.

HEAD = r'''
  local T = TapCatForever
  local db = T.db
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function plain(s, what)
    ck(type(s) == "string" and not s:find("!") and not s:find("\226\128\148"), what .. ": plain wording: " .. tostring(s))
  end
  db.ui.chat = false
  db.ui.chestAnim = false
  local function noReel() if T.reel then T.reel:Hide(); T.reel.queue = {}; T.reel.pending = {} end end
  -- every TapCoin a purchase takes, through the real SpendCoins
  local spent = {}
  local realSpend = T.SpendCoins
  T.SpendCoins = function(self, n) local ok = realSpend(self, n); if ok then spent[#spent + 1] = n end; return ok end
  local function spentSum() local s = 0; for _, n in ipairs(spent) do s = s + n end; return s end
  -- (the mock's numbers have no commas, so the texts are compared through T.Commas; its buttons keep no
  -- enabled state, so the ones read here keep their own)
  local C = T.Commas
  local function watchEn(b)
    b.en = true
    b.SetEnabled = function(self, e) self.en = e and true or false end
    b.IsEnabled = function(self) return self.en end
  end
'''
TAIL = r'''
  T.SpendCoins = realSpend
  return table.concat(fails, "\n")'''


def check(seed, load_addon):
    fails = []

    def run(lua, code):
        r = lua.execute(HEAD + code + TAIL)
        if r:
            fails.extend(r.split("\n"))

    # ---------------------------------------------------------------- the prices
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % (seed % 2147483647))
    lua.execute("TapCatForever:SetClass('MAGE')")
    run(lua, r'''
      local S, H = T.CHEST_BY_KEY.strong, T.CHEST_BY_KEY.heroic
      ck(S.cost == 900, "Adventurer's Strongbox 900 TapCoins: " .. tostring(S.cost))
      ck(H.cost == 2750, "Heroic Cache 2,750 TapCoins: " .. tostring(H.cost))
      ck(T.QM_PRICES.crate == 2500 and T.QM_GOOD_BY_KEY.gm_crate.marks == 2500, "Guild Supply Crate 2,500 Guild Marks: " .. tostring(T.QM_GOOD_BY_KEY.gm_crate.marks))
      ck(T.QM_GOOD_BY_KEY.gm_crate.coins == 0 and T.QM_GOOD_BY_KEY.gm_crate.limit == "repeat" and T.QM_GOOD_BY_KEY.gm_crate.rank == 1, "the crate: no TapCoins, any rank, as many as you like")
      -- a fair rise, not a shock: a quarter more at most, and the Heroic Cache still about three Strongboxes (2,750 against 2,700)
      ck(S.cost / 800 <= 1.25 and H.cost / 2500 <= 1.25 and T.QM_PRICES.crate / 2000 <= 1.25, "no price rises by more than a quarter")
      ck(H.cost >= 3 * S.cost and H.cost <= 3.1 * S.cost, "a Heroic Cache is about three Strongboxes")
      -- the same as before: the Quartermaster's weekly Heroic Cache and Deck Box, the chests that are never sold
      ck(T.QM_GOOD_BY_KEY.gm_heroic.marks == 600 and T.QM_GOOD_BY_KEY.gm_heroic.limit == "weekly", "the Quartermaster's Heroic Cache stays 600 marks a week")
      ck(not T.QM_GOOD_BY_KEY.gm_deckbox or T.QM_GOOD_BY_KEY.gm_deckbox.marks == 800, "the Darkmoon Deck Box stays 800 marks")
      local sold = {}
      for _, ch in ipairs(T.CHESTS) do if ch.cost then sold[#sold + 1] = ch.key end end
      ck(table.concat(sold, ",") == "strong,heroic", "only the Strongbox and the Heroic Cache are sold: " .. table.concat(sold, ","))
    ''')

    # ---------------------------------------------------------------- buying in the Shop, by the rules
    run(lua, r'''
      -- no TapCoins inside the chests here, so every sum is exact (duplicate cosmetics still pay salvage,
      -- which is why the spend is read from SpendCoins)
      local odds = T.CHEST_COIN_ODDS
      T.CHEST_COIN_ODDS = { tiny = 0, big = 0 }
      for _, key in ipairs({ "strong", "heroic" }) do
        local ch = T.CHEST_BY_KEY[key]
        -- one short: nothing is spent and nothing opens
        db.coins = ch.cost - 1
        local n0, k0 = db.stats.chests, T:ChestsOf(key)
        spent = {}
        T:OpenChest(key)
        noReel()
        ck(db.coins == ch.cost - 1 and db.stats.chests == n0 and #spent == 0, ch.name .. ": one TapCoin short buys nothing (" .. db.coins .. ")")
        ck(T:ChestsOf(key) == k0, ch.name .. ": the bag is untouched")
        -- exactly enough: it opens and the price is taken
        db.coins = ch.cost
        T:OpenChest(key)
        noReel()
        ck(db.stats.chests == n0 + 1 and spentSum() == ch.cost and spent[1] == ch.cost, ch.name .. ": bought for " .. T.Commas(ch.cost) .. " (spent " .. spentSum() .. ")")
        ck(db.coins >= 0 and db.coins < ch.cost, ch.name .. ": the price was taken: " .. db.coins)
        -- ten in a row cost exactly ten prices, and the eleventh is refused
        db.coins = 10 * ch.cost
        spent = {}
        local n1 = db.stats.chests
        for _ = 1, 10 do T:OpenChest(key); noReel() end
        ck(db.stats.chests == n1 + 10 and spentSum() == 10 * ch.cost, ch.name .. ": ten for " .. T.Commas(10 * ch.cost) .. " (spent " .. T.Commas(spentSum()) .. ")")
        -- (a salvaged duplicate can hand back a few TapCoins, so what is left is held under one price)
        local left = math.min(db.coins, ch.cost - 1)
        db.coins = left
        spent = {}
        T:OpenChest(key); noReel()
        ck(db.stats.chests == n1 + 10 and db.coins == left and #spent == 0, ch.name .. ": the eleventh is refused")
        -- a chest from the Treasure Bag is free, whatever the price
        db.coins = 0
        T:AddChests(key, 1)
        spent = {}
        local n2 = db.stats.chests
        T:OpenChest(key, true); noReel()
        ck(db.stats.chests == n2 + 1 and #spent == 0, ch.name .. ": a chest from the bag costs nothing")
      end
      -- the never-sold chests can't be bought at any price
      db.coins = 1e7
      spent = {}
      for _, key in ipairs({ "pouch", "dungeon", "raid" }) do T:OpenChest(key); noReel() end
      ck(#spent == 0 and db.coins == 1e7, "Cat Treat Pouches, Dungeon Chests and Raider's Hoards are never sold")
      T.CHEST_COIN_ODDS = odds
    ''')

    # ---------------------------------------------------------------- the Shop page shows the new prices
    run(lua, r'''
      T:ToggleWindow()
      local win = T.window
      local S = win.shopUI
      win:SelectTab(8)
      win:SetShopView("chests"); win:Refresh()
      ck(#S.chests == 2 and S.chests[1].chest.key == "strong" and S.chests[2].chest.key == "heroic", "two chest cards")
      local strong, heroic = S.chests[1], S.chests[2]
      watchEn(strong.open); watchEn(heroic.open); watchEn(S.banner.open)
      db.coins = 899
      win:Refresh()
      ck(strong.open:GetText():find(" " .. C(900), 1, true), "the Strongbox card shows 900: " .. strong.open:GetText())
      ck(heroic.open:GetText():find(" " .. C(2750), 1, true), "the Heroic Cache card shows 2,750: " .. heroic.open:GetText())
      ck(not strong.open:IsEnabled() and not heroic.open:IsEnabled(), "899 TapCoins: both Open buttons off")
      db.coins = 900
      win:Refresh()
      ck(strong.open:IsEnabled() and not heroic.open:IsEnabled(), "900 TapCoins: the Strongbox on, the Heroic Cache off")
      db.coins = 2749
      win:Refresh()
      ck(strong.open:IsEnabled() and not heroic.open:IsEnabled(), "2,749 TapCoins: the Heroic Cache still off")
      db.coins = 2750
      win:Refresh()
      ck(strong.open:IsEnabled() and heroic.open:IsEnabled(), "2,750 TapCoins: both on")
      -- the Open button buys it at the new price
      db.coins = 900
      win:Refresh()
      spent = {}
      local n0 = db.stats.chests
      strong.open:GetScript("OnClick")(strong.open)
      noReel()
      ck(db.stats.chests == n0 + 1 and spent[1] == 900, "Open on the Strongbox card spends 900")
      -- the Featured view's Heroic Cache banner
      win:SetShopView("featured")
      db.coins = 2749
      win:Refresh()
      ck(S.banner.open:GetText():find(" " .. C(2750), 1, true) and not S.banner.open:IsEnabled(), "the banner: 2,750, off at 2,749: " .. S.banner.open:GetText())
      db.coins = 2750
      win:Refresh()
      ck(S.banner.open:IsEnabled(), "the banner: on at 2,750")
      spent = {}
      S.banner.open:GetScript("OnClick")(S.banner.open)
      noReel()
      ck(spent[1] == 2750, "the banner's Open spends 2,750")
      -- the test boosts
      db.ui.testMode = true
      ck(T:TestBoost("chestshort") and db.coins == 899, "boost: 1 short of a Strongbox: " .. db.coins)
      win:SetShopView("chests"); win:Refresh()
      ck(not strong.open:IsEnabled(), "after the boost the Strongbox is off")
      ck(T:TestBoost("chestheroic") and db.coins == 2750, "boost: TapCoins for 1 Heroic Cache: " .. db.coins)
      win:Refresh()
      ck(heroic.open:IsEnabled(), "after the boost the Heroic Cache is on")
      for _, b in ipairs(T.TEST_BOOSTS) do
        if b.key == "chestshort" or b.key == "chestheroic" or b.key == "gmcrate" or b.key == "gmcrateshort" then plain(b.label, "boost label") end
      end
      db.ui.testMode = false
      T.window:Hide()
    ''')

    # ---------------------------------------------------------------- the Guild Supply Crate
    run(lua, r'''
      local craft = T:CraftProf()
      ck(craft == "tailoring", "a Mage's guild is The Silken Thread")
      local d = T:DepthState()
      local s = T:ProfState()
      T:GuildMarks(craft)
      -- one mark short: refused with the price, nothing spent, nothing given
      d.marks[craft] = 2499
      local mats0 = 0
      for _, v in pairs(s.mats) do mats0 = mats0 + v end
      local why = T:QuartermasterProblem("gm_crate", craft)
      ck(why == "You need " .. C(2500) .. " Guild Marks (you have " .. C(2499) .. ").", "one short: " .. tostring(why))
      plain(why, "the refusal")
      local ok, why2 = T:BuyQuartermasterGood("gm_crate", craft)
      local mats1 = 0
      for _, v in pairs(s.mats) do mats1 = mats1 + v end
      ck(not ok and why2 == why and d.marks[craft] == 2499 and T:QuartermasterBought("gm_crate") == 0 and mats1 == mats0, "one short buys nothing")
      -- exactly enough: bought, every mark spent, materials in the bag, no TapCoins
      d.marks[craft] = 2500
      local coins0 = db.coins
      local spent0 = (d.marksSpent or {})[craft] or 0
      ck(T:BuyQuartermasterGood("gm_crate", craft), "2,500 marks buy a crate")
      local mats2 = 0
      for _, v in pairs(s.mats) do mats2 = mats2 + v end
      ck(d.marks[craft] == 0 and mats2 > mats1 and db.coins == coins0, "the crate took 2,500 marks and gave materials")
      ck(d.marksSpent[craft] == spent0 + 2500, "2,500 counted as spent")
      -- ten in a row: 25,000 marks, and the eleventh is refused
      d.marks[craft] = 25000
      for _ = 1, 10 do T:BuyQuartermasterGood("gm_crate", craft) end
      ck(d.marks[craft] == 0 and T:QuartermasterBought("gm_crate") == 11 and d.marksSpent[craft] == spent0 + 27500, "ten crates for 25,000 marks")
      ck(not T:BuyQuartermasterGood("gm_crate", craft) and T:QuartermasterBought("gm_crate") == 11, "the eleventh is refused")
      -- the Quartermaster's row and tooltip say 2,500
      d.marks[craft] = 2499
      ck(T:ToggleQuartermaster(), "the Quartermaster opens")
      local f = T.quartermaster
      local row
      for page = 1, 5 do
        f.page = page; f:Refresh()
        for _, r in ipairs(f.rows) do if r:IsShown() and r.good and r.good.key == "gm_crate" then row = r end end
        if row then break end
      end
      ck(row, "the crate's row")
      if row then
        watchEn(row.buy)
        f:Refresh()
        ck(not row.buy:IsEnabled(), "short: Buy off")
        local t = row.desc:GetText() or ""
        ck(t:find(C(2500) .. " Guild Marks", 1, true) and t:find("|cffff5050", 1, true), "short: the row's price in red: " .. t)
        local lines = {}
        GameTooltip.AddLine = function(_, x) lines[#lines + 1] = tostring(x) end
        row:GetScript("OnEnter")(row)
        GameTooltip.AddLine = nil
        local tip = table.concat(lines, " / ")
        ck(tip:find("Costs " .. C(2500) .. " Guild Marks.", 1, true) and tip:find("You need " .. C(2500) .. " Guild Marks (you have " .. C(2499) .. ").", 1, true), "the tooltip: " .. tip)
        plain(tip, "the tooltip")
        d.marks[craft] = 2500
        f:Refresh()
        t = row.desc:GetText() or ""
        ck(t:find(C(2500) .. " Guild Marks", 1, true) and t:find("|cffffd100", 1, true) and row.buy:IsEnabled(), "enough: the price in gold, Buy on: " .. t)
        row.buy:GetScript("OnClick")(row.buy)
        ck(d.marks[craft] == 0 and T:QuartermasterBought("gm_crate") == 12, "Buy on the row takes 2,500 marks at once (no TapCoins, no second click)")
      end
      T:ToggleQuartermaster()
      -- the test boosts
      db.ui.testMode = true
      ck(T:TestBoost("gmcrate") and d.marks[craft] == 2500 and T:QuartermasterProblem("gm_crate", craft) == nil, "boost: marks for 1 supply crate")
      ck(T:TestBoost("gmcrateshort") and d.marks[craft] == 2499 and T:QuartermasterProblem("gm_crate", craft) ~= nil, "boost: 1 short")
      db.ui.testMode = false
    ''')

    # ---------------------------------------------------------------- a new account still gets its first chest soon
    # tapping alone, 5 taps a second through the real T:Tap (its TapCoins, level-ups and tap achievements) and the
    # login treat: the free Strongbox at level 5 comes first, and the Shop's 900 is there within half an hour
    # (measured: 800 at 14.4 minutes, 1,000 at 22.4; daily quests and Adventure make it sooner)
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % (seed % 2147483647))
    run(lua, r'''
      T:CheckDaily()
      local strongAt, freeAt
      for sec = 1, 30 * 60 do
        for _ = 1, 5 do T:Tap(); _clock = _clock + 0.2 end
        if not freeAt and T:ChestsOf("strong") > 0 then freeAt = sec end
        if not strongAt and db.coins >= T.CHEST_BY_KEY.strong.cost then strongAt = sec end
        if strongAt and freeAt then break end
      end
      ck(freeAt, "a free Strongbox (level 5) in the first half hour")
      ck(strongAt, "a new account taps its way to the Shop's Strongbox (900) within half an hour: " .. tostring(db.coins))
      ck(not (freeAt and strongAt) or freeAt <= strongAt, "the free one comes first")
    ''')

    if fails:
        raise AssertionError("crate prices:\n  " + "\n  ".join(fails))
    print("crate prices section (Strongbox 900, Heroic Cache 2,750, Guild Supply Crate 2,500 marks; one short buys nothing, "
          "exactly enough buys one, ten cost ten prices; Shop cards, banner and Quartermaster row; boosts; the weekly Heroic Cache "
          "and unsold chests unchanged; a new account's first Strongbox within half an hour): all checks passed")

# 1.9.3 Garden prices (Herbalism.lua, FirstAid.lua, Cooking.lua): plots, Bramble's ranks and the garden upgrades,
# the field medic's and the sous-chef's upgrades cost seconds of the cat's income, never less than the fixed prices
# of 1.9.1, never under half the best income since the part opened; they are kept through a sale; seeds cost and
# herbs pay seconds of income; a herb's Bag price is set at the harvest (no fixed floor for Herbalism's goods),
# potions and dyes carry it; offline catch-up; the texts; the test boosts. notes/1.9.3/garden_prices.md has the numbers.

SETUP = r'''
  T = TapCatForever
  fails = {}
  function ck(c, m) if not c then fails[#fails + 1] = m end end
  T.db.ui.chat = true
  ps = T:ProfState()
  ps.lifetime, ps.runEarned = 1e17, 1e17          -- every profession open
  INC = 0
  T.GatherIncome = function() return INC end        -- the cat's gathering income, set by each check
  function near(a, b) return math.abs(a - b) <= math.max(1e-6, math.abs(b) * 1e-9) end
  function herbMod(key) for _, m in ipairs(T.PROF_MODULES) do if m.key == key then return m end end end
  g = T:GardenState()
  function texty(s)   -- plain and friendly: no exclamation marks, no em dashes
    return not tostring(s):find("!", 1, true) and not tostring(s):find("\226\128\148", 1, true)
  end
'''

PRICES = r'''
  ps.renown = 0
  -- a cat that earns nothing: every price is the fixed price of 1.9.1
  INC = 0
  for n = 4, T.GARDEN_MAX_PLOTS do ck(T:PlotCost(n) == 2e4 * 3 ^ (n - 3), "no income: plot " .. n .. " at its fixed price") end
  for k, e in ipairs(T.GARDENER) do ck(T:GardenerCost(k) == e.cost, "no income: Bramble's " .. e.rank .. " at " .. e.cost) end
  for _, u in ipairs(T.GARDEN_UPGRADES) do ck(T:GardenUpgradeCost(u) == u.cost, "no income: " .. u.key .. " at its fixed price") end
  for _, u in ipairs(T.AID_UPGRADES) do ck(T:AidUpgradeCost(u) == u.cost, "no income: " .. u.key .. " at its fixed price") end
  for _, u in ipairs(T.COOK_UPGRADES) do ck(T:CookUpgradeCost(u) == u.cost, "no income: " .. u.key .. " at its fixed price") end
  -- every part has its seconds
  for n = 4, T.GARDEN_MAX_PLOTS do ck((T.GARDEN_PLOT_SECS[n] or 0) > 0, "plot " .. n .. " has seconds") end
  for k = 1, #T.GARDENER do ck((T.GARDENER_SECS[k] or 0) > 0, "rank " .. k .. " has seconds") end
  for _, u in ipairs(T.GARDEN_UPGRADES) do ck((T.GARDEN_UP_SECS[u.key] or 0) > 0, u.key .. " has seconds") end
  for _, u in ipairs(T.AID_UPGRADES) do ck((T.AID_UP_SECS[u.key] or 0) > 0, u.key .. " has seconds") end
  for _, u in ipairs(T.COOK_UPGRADES) do ck((T.COOK_UP_SECS[u.key] or 0) > 0, u.key .. " has seconds") end

  -- prices follow the income (with Renown: what the cat really earns), and never drop below the fixed price
  ps.renown = 50
  local MULT = T:ProfGoldMult()
  ck(MULT >= 2 - 1e-9, "Renown 50 doubles the income at least: " .. MULT)
  for _, inc in ipairs({ 2e5, 1e7, 3e8, 5e11 }) do
    INC = inc
    local full = inc * MULT
    local function want(fixed, secs) local p = math.max(fixed, secs * full); return p < 1e15 and math.ceil(p) or p end
    for n = 4, T.GARDEN_MAX_PLOTS do
      local c = T:PlotCost(n)
      ck(near(c, want(2e4 * 3 ^ (n - 3), T.GARDEN_PLOT_SECS[n])) and c >= 2e4 * 3 ^ (n - 3), "plot " .. n .. " at " .. inc)
      if n > 4 then ck(c > T:PlotCost(n - 1), "each plot costs more than the one before, at " .. inc) end
    end
    for k, e in ipairs(T.GARDENER) do
      local c = T:GardenerCost(k)
      ck(near(c, want(e.cost, T.GARDENER_SECS[k])) and c >= e.cost, e.rank .. " at " .. inc)
      if k > 1 then ck(c > T:GardenerCost(k - 1), "each rank costs more than the one before, at " .. inc) end
    end
    for _, u in ipairs(T.GARDEN_UPGRADES) do ck(near(T:GardenUpgradeCost(u), want(u.cost, T.GARDEN_UP_SECS[u.key])), u.key .. " at " .. inc) end
    for _, u in ipairs(T.AID_UPGRADES) do ck(near(T:AidUpgradeCost(u), want(u.cost, T.AID_UP_SECS[u.key])), u.key .. " at " .. inc) end
    for _, u in ipairs(T.COOK_UPGRADES) do ck(near(T:CookUpgradeCost(u), want(u.cost, T.COOK_UP_SECS[u.key])), u.key .. " at " .. inc) end
  end
  -- the developer's case: billions an hour when Herbalism opens, and far more later
  INC = 5e11
  ck(near(T:GardenerCost(5), 4 * 3600 * 5e11 * MULT), "Master Bramble: 4 hours of income (" .. T.FormatBig(T:GardenerCost(5)) .. ")")
  ck(T:GardenerCost(5) > 5e9 * 1000, "far past the old 5B")
  local whole = 0
  for n = 4, T.GARDEN_MAX_PLOTS do whole = whole + T:PlotCost(n) end
  for k = 1, #T.GARDENER do whole = whole + T:GardenerCost(k) end
  for _, u in ipairs(T.GARDEN_UPGRADES) do whole = whole + T:GardenUpgradeCost(u) end
  local hours = whole / (5e11 * MULT) / 3600
  ck(hours > 14 and hours < 16, string.format("the whole garden: about 15 hours of income (%.2f)", hours))

  -- the best income since the part opened: a fall in income (a sale) never makes the prices cheap
  INC = 1e10
  local best = INC * MULT
  herbMod("herbalism").advance(T, 1, false)
  ck(near(g.bestInc, best), "Herbalism's tick remembers the best income")
  herbMod("firstaid").advance(T, 1, false); herbMod("cooking").advance(T, 1, false)
  ck(near(T:AidState().bestInc, best) and near(T:CookState().bestInc, best), "First Aid's and Cooking's ticks too")
  INC = 1e6
  ck(near(T:GardenerCost(5), math.ceil(14400 * 0.5 * best)), "income down: Master Bramble at half the best income")
  ck(near(T:AidUpgradeCost(T.AID_UPGRADES[1]), math.ceil(300 * 0.5 * best)), "the field medic too")
  herbMod("herbalism").advance(T, 1, false)
  ck(near(g.bestInc, best), "a lower income never lowers the best")
  INC = 2e10
  herbMod("herbalism").advance(T, 1, false)
  ck(near(g.bestInc, 2e10 * MULT), "a higher one raises it")

  -- buying takes the price now
  ps.gold = 1e16
  INC = 1e9
  local c = T:GardenerCost(1)
  local g0 = ps.gold
  ck(T:TrainGardener() and near(g0 - ps.gold, c), "hiring Bramble costs what the button says")
  c = T:PlotCost(4); g0 = ps.gold
  ck(T:BuyPlot() and near(g0 - ps.gold, c), "a plot costs what it says")
  local u = T.GARDEN_UPGRADES[2]
  c = T:GardenUpgradeCost(u); g0 = ps.gold
  ck(T:BuyGardenUpgrade(u.key) and near(g0 - ps.gold, c), "Compost costs what it says")
  c = T:AidUpgradeCost(T.AID_UPGRADES[1]); g0 = ps.gold
  ck(T:BuyAidUpgrade("medic") and near(g0 - ps.gold, c), "the field medic costs what it says")
  c = T:CookUpgradeCost(T.COOK_UPGRADES[1]); g0 = ps.gold
  ck(T:BuyCookUpgrade("chef") and near(g0 - ps.gold, c), "the sous-chef costs what it says")
  -- not enough: nothing is bought, and the message has the price with commas
  ps.gold = 10
  local ok, why = T:TrainGardener()
  ck(not ok and why and why:find(T.FormatBig(T:GardenerCost(2)), 1, true) and texty(why), "can't afford Journeyman: " .. tostring(why))
  ck(not T:BuyPlot() and g.n == 4, "can't afford plot 5")
'''

PAY = r'''
  ps.renown = 50
  local MULT = T:ProfGoldMult()
  INC = 2e9
  ps.skill.herbalism = 300
  -- herbs pay seconds of gathering income (EarnGold adds Renown); a seed never costs as much as one herb pays
  for _, sd in ipairs(T.SEEDS) do
    ck(near(T:HerbPay(sd), T.HerbPaySecs(sd) * INC), sd[1] .. " pays its seconds of income")
    ck(T:SeedCost(sd) == math.ceil(T.SeedSecs(sd) * INC * MULT), sd[1] .. " seed costs its seconds of the full income, in whole Trade Gold")
    ck(T:SeedCost(sd) < T:HerbPay(sd) * MULT, sd[1] .. ": one herb pays more than its seed")
    if sd.index > 1 then ck(T.HerbPaySecs(sd) > T.HerbPaySecs(T.SEEDS[sd.index - 1]), sd[1] .. " pays more than the seed before") end
  end
  local ice = T.SEED_BY_KEY.icecap
  ck(math.abs(T.HerbPaySecs(ice) - 1.94) < 0.01, "Icecap: 1.94 seconds a herb: " .. T.HerbPaySecs(ice))
  ck(math.abs(T.HerbPaySecs(T.SEED_BY_KEY.peacebloom) - 0.0053) < 0.0001, "Peacebloom: 0.0053 seconds")
  -- a cat with almost no spots still gets the floor income
  INC = 0
  ck(near(T:HerbPay(ice), T.HerbPaySecs(ice) * T.HERB_INCOME_FLOOR), "no income: herbs count the floor income")
  INC = 2e9

  -- a harvest pays it, and the herbs' Bag price is a quarter of the pay, set now
  g.plots = { { seed = "icecap", grown = 1e9 } }; g.want = {}; g.gl = nil; g.up = {}
  ps.mats.icecap = 0
  if ps.matBank then ps.matBank.icecap = nil end
  local g0 = ps.gold
  ck(T:PlotClick(1), "harvested by hand")
  local n = ps.mats.icecap
  ck(n == 4, "skill 300: 4 herbs: " .. n)
  ck(near(ps.gold - g0, 4 * T:HerbPay(ice) * MULT), "the harvest paid 4 herbs' pay with Renown")
  local sale = T:MatSaleValue("icecap", n)
  ck(near(sale, 0.25 * 4 * T:HerbPay(ice)), "the Bag price: a quarter of the pay: " .. sale)
  ck(near(T:HerbSalePrice(ice), 0.25 * T:HerbPay(ice)), "HerbSalePrice says the same")
  -- no fixed floor for Herbalism's goods: an early herb (a cat earning 100K a second) sells for far less than the fixed 37.5M
  do
    INC = 1e5
    local m0, b0 = ps.mats.icecap, T:MatSaleValue("icecap", ps.mats.icecap)
    g.plots = { { seed = "icecap", grown = 1e9 } }
    T:PlotClick(1)
    local each = (T:MatSaleValue("icecap", ps.mats.icecap) - b0) / (ps.mats.icecap - m0)
    ck(near(each, 0.25 * T.HerbPaySecs(ice) * 1e5) and each < T.MAT_BY_KEY.icecap.value / 100, "an early Icecap sells far below its fixed value: " .. each)
    -- back to the first harvest only
    ps.mats.icecap = n; ps.matBank.icecap = { n = n, v = sale }
    INC = 2e9
  end
  -- the price stays what it was when picked, whatever the income does later
  INC = 2e12
  ck(near(T:MatSaleValue("icecap", n), sale), "a pile keeps the price it had")
  INC = 2e9
  -- herbs from before 1.9.3 (no Bag price) still sell at the fixed value
  ps.mats.icecap = n + 3
  ck(near(T:MatSaleValue("icecap", n + 3), sale + 3 * T.MAT_BY_KEY.icecap.value), "old herbs: the fixed value")
  -- selling: the priced ones go first
  local before = ps.gold
  T:SellMat("icecap", n)
  ck(ps.mats.icecap == 3 and T:MatSaleValue("icecap", 3) == 3 * T.MAT_BY_KEY.icecap.value, "sold the priced ones, the old ones are left")
  ck(ps.gold > before, "selling pays")
  ps.mats.icecap = 0
  -- a fish keeps its fixed floor (1.9.1)
  local fk
  for k in pairs(T.FISH_PAY) do if T.MAT_BY_KEY[k] and T.MAT_BY_KEY[k].value > 1 then fk = k; break end end
  ps.mats[fk] = 1; T:MatBankAdd(fk, 0.001, 1)
  ck(T:MatSaleValue(fk, 1) >= T.MAT_BY_KEY[fk].value, "a fish keeps its fixed floor")
  ps.mats[fk] = 0

  -- rare herbs are priced when found, against the top seed (Black Lotus is 1.33 Icecaps, as in 1.9.1's fixed values)
  do
    local top = T.SEEDS[#T.SEEDS]
    for _, r in ipairs(T.RARE_HERBS) do
      ck(near(T:RareHerbSalePrice(r.key), r.value / T.MAT_BY_KEY[top[1]].value * T:HerbSalePrice(top)), r.key .. ": priced against the top seed")
    end
    INC = 3e5
    ps.mats.lotus = 0; if ps.matBank then ps.matBank.lotus = nil end
    local rm = T.RareMult
    T.RareMult = function() return 1e6 end   -- the rare herb always comes
    g.plots = { { seed = "sungrass", grown = 1e9 } }
    T:PlotClick(1)
    T.RareMult = rm
    ck(ps.mats.lotus == 1, "a Black Lotus came with the Sungrass")
    ck(near(T:MatSaleValue("lotus", 1), T:RareHerbSalePrice("lotus")) and T:MatSaleValue("lotus", 1) < T.MAT_BY_KEY.lotus.value / 100,
      "an early Black Lotus sells for its price now, far below the fixed 50M: " .. T:MatSaleValue("lotus", 1))
    -- a whole day of a full Sungrass garden: its Black Lotus is worth far less than its harvests (1.9.1's fixed price: about 3 times)
    local s0 = { n = g.n, gl = g.gl, up = g.up, plots = g.plots, want = g.want }
    g.n, g.gl, g.up = 12, 5, { gardener = true }
    for _, u in ipairs(T.GARDEN_UPGRADES) do g.up[u.key] = true end
    g.plots, g.want = {}, {}
    for i = 1, 12 do g.plots[i] = { seed = "sungrass", grown = 0 }; g.want[i] = "sungrass" end
    ps.gold = 1e14; ps.mats.lotus = 0; ps.matBank.lotus = nil
    local g0 = ps.gold
    math.randomseed(3)
    for _ = 1, 24 * 60 do herbMod("herbalism").advance(T, 60, true) end
    local pay, lotus = ps.gold - g0, ps.mats.lotus
    local lv = T:MatSaleValue("lotus", lotus)
    ck(lotus > 20 and lv < pay * 0.05, string.format("a day of Sungrass: %d Black Lotus worth %.3g, harvests %.3g", lotus, lv, pay))
    g.n, g.gl, g.up, g.plots, g.want = s0.n, s0.gl, s0.up, s0.plots, s0.want
    ps.mats.lotus = 2; ps.matBank.lotus = nil
    ck(T:MatSaleValue("lotus", 2) == 2 * T.MAT_BY_KEY.lotus.value, "a Black Lotus from before 1.9.3: its fixed value")
    ps.mats.lotus = 0
    INC = 2e9
  end

  -- potions carry 1.2 times their herbs' price, dyes half: never more than the harvest paid
  INC = 1e5
  local rec
  for _, r in ipairs(T.RECIPES.herbalism) do if r.potion == "p_lion" then rec = r end end
  ps.mats.earthroot, ps.mats.silverleaf, ps.mats.p_lion = 0, 0, 0
  if ps.matBank then ps.matBank.earthroot, ps.matBank.silverleaf, ps.matBank.p_lion = nil, nil, nil end
  for _, k in ipairs({ "earthroot", "silverleaf" }) do
    ps.mats[k] = 2; T:MatBankAdd(k, 2 * T:HerbSalePrice(T.SEED_BY_KEY[k]), 2)
  end
  local herbs = T:MatSaleValue("earthroot", 2) + T:MatSaleValue("silverleaf", 2)
  local paid = 2 * T:HerbPay(T.SEED_BY_KEY.earthroot) + 2 * T:HerbPay(T.SEED_BY_KEY.silverleaf)
  ck(T:Craft(rec) and ps.mats.p_lion == 1, "brewed an Elixir of Lion's Strength")
  local pv = T:MatSaleValue("p_lion", 1)
  ck(near(pv, 1.2 * herbs), "the potion sells for 1.2 times its herbs: " .. pv .. " / " .. herbs)
  ck(pv < paid, "and for less than the harvest paid for its herbs")
  ck(pv < T.MAT_BY_KEY.p_lion.value, "below the potion's fixed value")
  -- goods packed for a party invite take their Bag price with them, and bring it back if the party doesn't set out
  -- (Provisions.lua): no way to turn a priced potion into one at the fixed value
  do
    local cls = T.db.class
    T.db.expeditions = T.db.expeditions or { active = {} }
    ps.mats.p_lion = 3; ps.matBank.p_lion = { n = 3, v = 3 * pv }
    T:ProvisionPack({ takes = { { cls, "p_lion", 2 } } })
    ck(ps.mats.p_lion == 1 and near(T:MatSaleValue("p_lion", 1), pv), "packing takes the priced potions, one is left at its price")
    T.db.expeditions.provHold = { id = "x", kind = "picnic", place = "brd", len = 5, takes = { { cls, "p_lion", 2, 2 * pv, 2 } } }
    T:ProvisionsPartyRelease(false)
    ck(ps.mats.p_lion == 3 and near(T:MatSaleValue("p_lion", 3), 3 * pv), "the potions came back with their price: " .. T:MatSaleValue("p_lion", 3))
    T.db.expeditions.provHold = { id = "y", kind = "picnic", place = "brd", len = 5, takes = { { cls, "p_lion", 1 } } }
    T:ProvisionsPartyRelease(false)
    ck(ps.mats.p_lion == 4, "a hold from before 1.9.3 (no price) still comes back")
    ps.mats.p_lion = 0; ps.matBank.p_lion = nil
  end
  -- a potion from old herbs (no Bag price) is worth what it was before
  ps.mats.earthroot, ps.mats.silverleaf = 2, 2
  ps.mats.p_lion = 0; if ps.matBank then ps.matBank.p_lion = nil end
  T:Craft(rec)
  ck(math.abs(T:MatSaleValue("p_lion", 1) - T.MAT_BY_KEY.p_lion.value) <= 1, "a potion of old herbs: its fixed value")
  ps.mats.p_lion = 0
  -- a herb dye
  local drec
  for _, r in ipairs(T.RECIPES.herbalism) do
    if r.dye and not r.gold then
      local herbOnly = true
      for m in pairs(r.mats) do if not T.SEED_BY_KEY[m] then herbOnly = false end end
      if herbOnly and next(r.mats) then drec = r; break end
    end
  end
  ck(drec, "a dye brewed from herbs")
  if drec then
    local d = T.DYE_BY_KEY[drec.dye]
    ps.skill.herbalism = 300
    local worth = 0
    for m, k in pairs(drec.mats) do
      ps.mats[m] = k; if ps.matBank then ps.matBank[m] = nil end
      T:MatBankAdd(m, k * T:HerbSalePrice(T.SEED_BY_KEY[m]), k)
      worth = worth + T:MatSaleValue(m, k)
    end
    ps.mats[d.key] = 0; if ps.matBank then ps.matBank[d.key] = nil end
    local blocked = T:CraftBlocked(drec)
    ck(blocked == nil, "the dye can be brewed: " .. tostring(blocked))
    if blocked == nil then
      ck(T:Craft(drec) and ps.mats[d.key] == d.makes, "brewed a batch of " .. d.name)
      ck(near(T:MatSaleValue(d.key, d.makes), 0.5 * worth), "the batch sells for half its herbs")
    end
  end
'''

KEEP = r'''
  ps.renown = 10
  INC = 1e9
  ps.gold = 1e30
  ps.skill.herbalism = 300
  g.plots, g.want, g.up, g.gl, g.n = {}, {}, {}, nil, 3
  for _ = 1, 5 do T:TrainGardener() end
  while T:BuyPlot() do end
  for _, u in ipairs(T.GARDEN_UPGRADES) do T:BuyGardenUpgrade(u.key) end
  T:GardenPlantAll("icecap")
  for _, u in ipairs(T.AID_UPGRADES) do T:BuyAidUpgrade(u.key) end
  for _, u in ipairs(T.COOK_UPGRADES) do T:BuyCookUpgrade(u.key) end
  herbMod("herbalism").advance(T, 1, false)
  ck(g.n == 12 and T:GardenerLevel() == 5, "the whole garden bought")
  local best = g.bestInc
  g.plots[1].grown = 100
  ck(T:PrestigeTrade(), "the business sells")
  ck(g.n == 12 and T:GardenerLevel() == 5 and g.up.gardener, "a sale keeps the plots and Bramble's ranks")
  local ups = 0
  for _, u in ipairs(T.GARDEN_UPGRADES) do if g.up[u.key] then ups = ups + 1 end end
  ck(ups == #T.GARDEN_UPGRADES, "and every garden upgrade: " .. ups)
  ck(g.plots[1] and g.plots[1].seed == "icecap" and T:PlotWant(12) == "icecap", "and what grows, and each plot's seed")
  ck(g.bestInc == best, "and the best income")
  local a, c = T:AidState(), T:CookState()
  ck(a.up.medic and a.up.contract and a.up.fast, "the field medic, the contract and Steady Hands stay")
  ck(c.up.chef and c.up.spices, "the sous-chef and the Spice Rack stay")
  -- Herbalism is closed until 1B is earned again, and the garden waits
  ck(not T:ProfUnlocked("herbalism"), "Herbalism closed after the sale")
  local grown = g.plots[1].grown
  T:ProfAdvance(600, true)
  ck(g.plots[1].grown == grown, "the garden waits while Herbalism is closed")
  ps.runEarned = 1e9
  ck(T:ProfUnlocked("herbalism"), "1B earned: open again")
  T:ProfAdvance(60, true)
  ck(g.plots[1].grown > grown, "and it grows again")
  -- Bramble stays, and picks a ripe crop at the next tick: the watering that ripens a crop picks it by hand (Green Paws)
  ps.gold = 1e30
  local sd = T.SEED_BY_KEY.peacebloom
  g.plots[2] = { seed = "peacebloom", grown = sd[4] - 1 }
  local h0, n0 = T.db.stats.herbsHarvested or 0, ps.mats.peacebloom or 0
  ck(T:PlotClick(2) and (T.db.stats.herbsHarvested or 0) == h0 + 1 and (ps.mats.peacebloom or 0) > n0, "with Bramble, the watering that ripens a crop picks it by hand")
  g.plots[2] = { seed = "peacebloom", grown = 0 }
  h0 = T.db.stats.herbsHarvested or 0
  ck(T:PlotClick(2) and g.plots[2].grown > 0 and (T.db.stats.herbsHarvested or 0) == h0, "a watering that doesn't ripen it only waters")
  -- nothing is bought twice
  ck(not T:TrainGardener() and not T:BuyPlot(), "nothing more to buy")
  for _, u in ipairs(T.GARDEN_UPGRADES) do ck(not T:BuyGardenUpgrade(u.key), u.key .. " can't be bought twice") end
'''

OFFLINE = r'''
  ps.renown = 0
  local MULT = T:ProfGoldMult()
  INC = 1e9
  ps.skill.herbalism = 300
  -- a full garden: 12 plots, every upgrade, Artisan Bramble (the gardener's seed saving at Expert counts)
  g.n, g.gl, g.up = 12, 4, { gardener = true }
  for _, u in ipairs(T.GARDEN_UPGRADES) do g.up[u.key] = true end
  g.plots, g.want = {}, {}
  for i = 1, 12 do g.plots[i] = { seed = "icecap", grown = 0 }; g.want[i] = "icecap" end
  ps.gold = 1e14
  ps.mats.icecap = 0; if ps.matBank then ps.matBank.icecap = nil end
  local g0 = ps.gold
  local H = 8 * 3600
  herbMod("herbalism").advance(T, H, true)
  local earned = ps.gold - g0
  local share = earned / (H * INC * MULT)
  ck(share > 0.06 and share < 0.09, string.format("8 hours away: the full garden earns about 8%% of gathering income (%.4f)", share))
  ck(ps.gold > 0 and earned > 0, "never below zero")
  local e = ps.matBank and ps.matBank.icecap
  ck(e and e.n == ps.mats.icecap and ps.mats.icecap > 0, "every herb picked away has its Bag price: " .. tostring(e and e.n) .. " / " .. tostring(ps.mats.icecap))
  ck(e and near(e.v / e.n, 0.25 * T:HerbPay(T.SEED_BY_KEY.icecap)), "a quarter of the pay each")
  -- twice the income: twice the garden's gold
  for i = 1, 12 do g.plots[i] = { seed = "icecap", grown = 0 } end
  INC = 2e9
  g0 = ps.gold
  math.randomseed(5)
  herbMod("herbalism").advance(T, H, true)
  local earned2 = ps.gold - g0
  ck(earned2 / earned > 1.85 and earned2 / earned < 2.15, string.format("twice the income, twice the gold (%.3f)", earned2 / earned))
  -- a cat out of Trade Gold: Bramble replants after each harvest (a seed costs less than one herb pays)
  for i = 1, 12 do g.plots[i] = { seed = "icecap", grown = 0 } end
  ps.gold = 0
  herbMod("herbalism").advance(T, H, true)
  local planted = 0
  for i = 1, 12 do if g.plots[i] and g.plots[i].seed then planted = planted + 1 end end
  ck(planted == 12 and ps.gold > 0, "no gold to start with: Bramble still replants every plot: " .. planted)
'''

TEXT = r'''
  ck(T.IncomeDurText(45) == "45 seconds" and T.IncomeDurText(1200) == "20 minutes" and T.IncomeDurText(3600) == "1 hour"
    and T.IncomeDurText(9000) == "2.5 hours" and T.IncomeDurText(14400) == "4 hours" and T.IncomeDurText(3.6e6) == T.Commas(1000) .. " hours",
    "durations: " .. T.IncomeDurText(9000) .. ", " .. T.IncomeDurText(3.6e6))
  ps.renown = 0
  INC = 1e8
  g.gl, g.n, g.up, g.bestInc = 1, 3, { gardener = true }, nil
  ck(T:IncomeCostText(g, T:GardenerCost(2)) == "about 20 minutes of your cat's income", "Journeyman: " .. tostring(T:IncomeCostText(g, T:GardenerCost(2))))
  INC = 0
  ck(T:IncomeCostText(g, T:GardenerCost(2)) == nil, "a cat that earns nothing gets no time")
  INC = 1e8
  ps.gold = 1e9
  -- the pages: Gardener (Bramble's button and the upgrades), Garden (seeds and the plot to buy), First Aid, Cooking, Renown
  local first = #_frames + 1
  local page = CreateFrame("Frame")
  local win = { profSel = "herbalism", profView = "upg", Refresh = function() end }
  T.db.profGuides = { family = true, herbalism = true, firstaid = true, fishing = true, cooking = true }
  local refresh = T.UI.Builders.professions(page, win)
  refresh()
  local function find(kind, text)
    for i = first, #_frames do local fr = _frames[i]; if fr.kind == kind and fr.text == text then return fr end end
  end
  local function findLike(kind, pat)
    for i = first, #_frames do local fr = _frames[i]; if fr.kind == kind and type(fr.text) == "string" and fr.text:find(pat, 1, true) then return fr end end
  end
  ck(find("Button", "Train: Journeyman  " .. T.GoldStr(T:GardenerCost(2), 10)), "Bramble's button has the price now")
  local rb = T.GARDEN_UPGRADES[1]
  ck(find("Button", rb.name .. "  " .. T.GoldStr(T:GardenUpgradeCost(rb), 10)), "the Rain Barrel button has its price now")
  local lines = {}
  local add = GameTooltip.AddLine
  GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
  local function tip(fr)
    lines = {}
    if fr and fr.scripts and fr.scripts.OnEnter then pcall(fr.scripts.OnEnter, fr) end
    if fr and fr.quietTip then pcall(fr.quietTip, GameTooltip, fr) end
    return table.concat(lines, "\n")
  end
  local t = tip(findLike("Button", "Train: Journeyman"))
  ck(t:find("Cost: " .. T.GoldStr(T:GardenerCost(2)) .. " (about 20 minutes of your cat's income)", 1, true), "Bramble's tooltip: " .. t)
  ck(t:find("stay when you sell", 1, true) and texty(t), "and says the ranks stay")
  t = tip(findLike("Button", rb.name .. "  "))
  ck(t:find("(about 2 minutes of your cat's income)", 1, true) and texty(t), "the Rain Barrel's tooltip: " .. t)
  -- the garden: the seed buttons' prices, the plot to buy
  win.profView = "main"; refresh()
  ck(findLike("FontString", T.FormatBig(T:SeedCost(T.SEED_BY_KEY.peacebloom))), "Peacebloom's price under its button")
  local plot
  for i = first, #_frames do local fr = _frames[i]; if fr.quietTip and fr.text == nil then plot = plot or (function() lines = {}; pcall(fr.quietTip, GameTooltip, fr); local s = table.concat(lines, "\n"); return s:find("Buy this plot", 1, true) and s end)() end end
  ck(plot and plot:find("Costs " .. T.GoldStr(T:PlotCost(4)), 1, true) and plot:find("of your cat's income", 1, true) and texty(plot), "the plot to buy: " .. tostring(plot))
  local seedTip
  for i = first, #_frames do
    local fr = _frames[i]
    if fr.seed == T.SEED_BY_KEY.peacebloom then seedTip = tip(fr) end
  end
  ck(seedTip and seedTip:find(T.GoldStr(T:SeedCost(T.SEED_BY_KEY.peacebloom)), 1, true) and seedTip:find("follow your cat's income", 1, true) and texty(seedTip),
    "the seed's tooltip: " .. tostring(seedTip))
  -- First Aid and Cooking upgrade buttons
  win.profSel = "firstaid"; refresh()
  local medic = T.AID_UPGRADES[1]
  ck(find("Button", medic.name .. "  " .. T.GoldStr(T:AidUpgradeCost(medic), 10)), "the field medic's price now")
  t = tip(findLike("Button", medic.name .. "  "))
  ck(t:find("(about 5 minutes of your cat's income)", 1, true), "the field medic's tooltip: " .. t)
  win.profSel = "cooking"; refresh()
  local chef = T.COOK_UPGRADES[1]
  ck(find("Button", chef.name .. "  " .. T.GoldStr(T:CookUpgradeCost(chef), 10)), "the sous-chef's price now")
  -- an upgrade bought says it stays
  T:CookState().up.chef = true; refresh()
  t = tip(find("Button", "|cff20ff20" .. chef.name .. "|r"))
  ck(t:find("stays when you sell", 1, true), "a bought upgrade says it stays: " .. t)
  GameTooltip.AddLine = add
  -- the Renown page says what a sale keeps
  win.profSel = "herbalism"; win.profView = "renown"; refresh()
  local ren = findLike("FontString", "Selling resets")
  ck(ren and ren.text:find("the garden, Pip, the medic and the sous-chef", 1, true) and not ren.text:find("garden plots", 1, true), "the Renown page: the garden is kept")

  -- the test boosts
  T.db.ui.testMode = true
  g.gl, g.up.gardener = 0, nil
  ck(T:TestBoost("gardenbramble") and T:GardenerLevel() == 1, "boost: Bramble to the next rank")
  ck(T:TestBoost("gardenall") and g.n == 12 and g.up.soil and g.up.rainbarrel, "boost: every plot and upgrade")
  INC = 0
  ck(T:TestBoost("gardenprice1t") and near(T:GardenerCost(1), 300 * 1e12) and near(T:AidUpgradeCost(T.AID_UPGRADES[1]), 300 * 1e12)
    and near(T:CookUpgradeCost(T.COOK_UPGRADES[1]), 600 * 1e12), "boost: prices at 1T a second")
  ck(T:TestBoost("gardenreset") and g.n == 3 and not g.up.soil and T:GardenerLevel() == 0 and g.bestInc == nil, "boost: garden reset")
  T.db.ui.testMode = nil
'''


def check(seed, load_addon):
    for name, part in (("prices", PRICES), ("pay", PAY), ("keep", KEEP), ("offline", OFFLINE), ("text", TEXT)):
        lua = load_addon()
        lua.execute("math.randomseed(%d)" % seed)
        r = lua.execute(SETUP + part + '\n  return table.concat(fails, "; ")')
        assert r == "", "garden prices 1.9.3 (%s): %s" % (name, r)
    print("garden prices 1.9.3 section (plots, Bramble, the garden upgrades, the field medic and the sous-chef cost seconds of income, never under "
          "the old fixed prices or half the best income; kept through a sale; seeds and herbs in seconds of income, a seed under one herb's pay; "
          "Bag prices set at the harvest, carried into potions and dyes; offline; the texts; the test boosts): all checks passed")

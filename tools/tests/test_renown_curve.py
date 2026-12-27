# 1.8.0 Renown fix: a click by hand pays at most TCF.PICK_MAX_SECONDS (10) seconds of a spot's output,
# and Renown past TCF.RENOWN_KNEE (25,000) needs Trade Gold earned to the 4th power instead of the
# square (TCF.RenownForLifetime / TCF.LifetimeForRenown). Once per cat (s.renownCurve180) a cat already
# past 25,000 gets a renownShift so it keeps its Renown and its next sale isn't empty; nobody loses
# Renown. The cats the 1.7.13 correction brought down to 25,000 stay there (no restore).
def check(seed, load_addon):
    lua = load_addon()
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local floor, sqrt = math.floor, math.sqrt
      local K = T.RENOWN_KNEE
      ck(K == 25000 and T.RENOWN_POWER == 4 and T.PICK_MAX_SECONDS == 10, "the constants")

      ---------------------------------------------------------------- the curve
      -- up to the knee: exactly the old sqrt(earned / 1e8)
      math.randomseed(SEED)
      for k = 1, 300 do
        local L = math.random() * 6.25e16
        if k <= 10 then L = (k * 2500) ^ 2 * 1e8 end
        ck(T.RenownForLifetime(L) == floor(sqrt(L / 1e8) * (1 + 1e-12)), "below the knee as before: " .. L)
      end
      ck(T.RenownForLifetime(0) == 0 and T.RenownForLifetime(-5) == 0 and T.RenownForLifetime(nil) == 0, "nothing earned, no Renown")
      ck(T.LifetimeForRenown(25000) == 6.25e16 and T.LifetimeForRenown(100) == 1e12, "the Trade Gold for 100 and 25,000 as before")
      -- past it: the 4th power
      ck(T.LifetimeForRenown(50000) == 6.25e16 * 16, "50,000 Renown takes 16 times the Trade Gold of 25,000: " .. T.LifetimeForRenown(50000))
      ck(T.RenownForLifetime(1e18) == 50000, "1e18 earned is 50,000 Renown (100,000 before): " .. T.RenownForLifetime(1e18))
      ck(T.RenownForLifetime(1.6e19) == 100000, "1.6e19 earned is 100,000 Renown: " .. T.RenownForLifetime(1.6e19))
      -- the inverse matches on both sides, and one copper less is one Renown less
      for _, R in ipairs({ 1, 5, 99, 100, 24999, 25000, 25001, 30000, 45650, 50000, 99999, 100000, 1000000, 3078897 }) do
        local L = T.LifetimeForRenown(R)
        ck(T.RenownForLifetime(L) == R, "inverse at " .. R .. ": " .. T.RenownForLifetime(L))
        ck(T.RenownForLifetime(L * (1 - 1e-9)) == R - 1, "just short of " .. R)
      end
      -- it never goes down, and past the knee it slows: the Trade Gold for the next Renown keeps growing
      local prev = -1
      for e = 8, 30, 0.25 do
        local R = T.RenownForLifetime(10 ^ e)
        ck(R >= prev, "never goes down at 1e" .. e); prev = R
        if 10 ^ e > 6.3e16 then ck(R < floor(sqrt(10 ^ e / 1e8)), "past the knee less than before at 1e" .. e) end
      end
      local step1 = T.LifetimeForRenown(25001) - T.LifetimeForRenown(25000)
      local step2 = T.LifetimeForRenown(50001) - T.LifetimeForRenown(50000)
      ck(step2 > 7 * step1, "the next Renown at 50,000 costs far more than at 25,000")

      ---------------------------------------------------------------- the click cap
      local f = T:MainProf()
      ck(T:ToolSeconds(f, 0) == 0.5 and math.abs(T:ToolSeconds(f, 10) - 0.5 * 1.15 ^ 10) < 1e-9, "a click is 0.5 s, +15% a level")
      ck(T:ToolSeconds(f, 21) < 10 and T:ToolSeconds(f, 22) == 10, "level 22 is the first at 10 seconds: " .. T:ToolSeconds(f, 21))
      for _, lv in ipairs({ 22, 30, 60, 100, 250 }) do ck(T:ToolSeconds(f, lv) == 10, "at most 10 seconds at level " .. lv) end
      ck(T:ToolCooldown(f, 40) < T:ToolCooldown(f, 22) and T:ToolRolls(f, 60) > T:ToolRolls(f, 22), "higher levels still click faster and roll more")
      local s = T:ProfState()
      local ops = s.ops[f]
      for i = 1, #ops do ops[i].n = 300 end
      for _, lv in ipairs({ 22, 60, 120 }) do
        s.tools[f] = lv
        for i = 1, #ops do
          local cyc = T:OpCycleTime(f, i)
          ck(math.abs(T:ToolCycleShare(f, i) - math.min(1, 10 / cyc)) < 1e-12, "level " .. lv .. " spot " .. i .. " share is 10 s of a cycle")
          -- a click never pays more than 10 seconds of the spot's output (spot 1's starter floor included)
          local perSecond = T:OpRevenue(f, i) / cyc
          ck(T:ToolGold(f, i) <= perSecond * 10 * (1 + 1e-9) + 1e-9, "level " .. lv .. " spot " .. i .. " pays at most 10 s: " .. T:ToolGold(f, i) / perSecond)
        end
      end
      -- the slowest spot at level 100: before 1.8.0 a whole cycle a click, now 10 seconds of it
      s.tools[f] = 100
      local last = #ops
      ck(T:ToolCycleShare(f, last) < 0.5, "the slowest spot is no longer a whole cycle a click: " .. T:ToolCycleShare(f, last))
      -- a fresh cat's first spot still has its starter floor
      for i = 1, #ops do ops[i].n = 0 end
      s.tools[f] = 0
      ck(T:ToolGold(f, 1) > 0, "a fresh cat's click pays")
      s.tools[f] = 50
      local g50 = T:ToolGold(f, 1)
      s.tools[f] = 22
      ck(T:ToolGold(f, 1) == g50, "the starter floor stops growing at the same ceiling")

      ---------------------------------------------------------------- the once-per-cat migration
      local cd = T.db.classData
      local function load(class, trade) cd[class] = cd[class] or {}; cd[class].trade = trade; return T:ProfState(class) end
      local function onReset(class) return T:WithTradeClass(class, function(self) return self:RenownOnReset() end) end
      T.renownFixNotes = {}
      -- an honest Druid past the knee, all its Trade Gold sold (lifetime = 100,000^2 x 1e8)
      local d = load("DRUID", { gold = 5e14, lifetime = 1e18, renown = 100000, renownEver = 100000, prestiges = 12, ops = {}, renownFix1713 = true, famMoved = true })
      ck(d.renown == 100000 and d.renownEver == 100000 and d.lifetime == 1e18 and d.gold == 5e14, "the Druid keeps its Renown, Trade Gold earned and Trade Gold")
      ck(d.renownCurve180 and d.renownShift == T.LifetimeForRenown(100000) - 1e18, "its shift: " .. tostring(d.renownShift))
      ck(onReset("DRUID") == 0, "nothing to sell yet: " .. onReset("DRUID"))
      -- earning 10% of its curve's Trade Gold gives a real sale (not weeks of nothing)
      d.lifetime = d.lifetime + 0.1 * T.LifetimeForRenown(100000)
      local g = onReset("DRUID")
      ck(g >= 2000 and g <= 3000, "10% more Trade Gold on the curve: about 2,400 Renown: " .. g)
      -- a Mage past the knee that hadn't sold yet keeps the Trade Gold earned since (at the new rate)
      local m = load("PRIEST", { gold = 1e15, lifetime = 1.7e17, renown = 40000, renownEver = 40000, prestiges = 10, ops = {}, renownFix1713 = true, famMoved = true })
      local pend = onReset("PRIEST")
      ck(m.renown == 40000 and pend > 0 and pend < floor(sqrt(1.7e17 / 1e8)) - 40000, "its unsold Trade Gold still counts, at the new rate: " .. pend)
      -- below the knee nothing changes
      local p = load("PALADIN", { gold = 5e14, lifetime = 3e16, renown = 17000, renownEver = 17000, prestiges = 9, ops = {}, renownFix1713 = true, famMoved = true })
      ck(p.renownShift == nil and p.renownCurve180 and onReset("PALADIN") == floor(sqrt(3e16 / 1e8)) - 17000, "17,000 Renown: no shift, the sale as before: " .. onReset("PALADIN"))
      -- once only: a cat already moved gets no second shift, whatever its numbers
      local again = load("SHAMAN", { gold = 1, lifetime = 1e18, renown = 100000, renownEver = 100000, prestiges = 12, ops = {}, renownFix1713 = true,
        renownCurve180 = true, famMoved = true })
      ck(again.renownShift == nil and onReset("SHAMAN") == 0, "the migration never runs twice")
      local kept = load("SHAMAN", { gold = 1, lifetime = 2e18, renown = 100000, renownEver = 100000, renownShift = 1.5e19, prestiges = 12, ops = {},
        renownFix1713 = true, renownCurve180 = true, famMoved = true })
      ck(kept.renownShift == 1.5e19 and onReset("SHAMAN") > 0, "a saved shift is kept as it is")

      ---------------------------------------------------------------- junk shifts
      for _, junk in ipairs({ "abc", -5, 0, 0 / 0, -1 / 0, {}, true }) do
        local j = load("HUNTER", { gold = 1, lifetime = 1e16, renown = 10000, renownEver = 10000, prestiges = 3, ops = {}, renownFix1713 = true,
          renownCurve180 = true, renownShift = junk, famMoved = true })
        ck(j.renownShift == nil, "junk shift " .. tostring(junk) .. " dropped: " .. tostring(j.renownShift))
        ck(onReset("HUNTER") == 0, "and the sale is as before")
      end
      -- a huge shift is junk too: below the knee it is dropped, past it it is cut down to the most a real
      -- shift can be (LifetimeForRenown of the cat's Renown), so a sale never gives more than the cat's own
      -- unsold Trade Gold would
      for _, junk in ipairs({ 1 / 0, "1e400", 1e21, "5e20", 5e15 }) do
        local j = load("HUNTER", { gold = 1, lifetime = 1e16, renown = 10000, renownEver = 10000, prestiges = 3, ops = {}, renownFix1713 = true,
          renownCurve180 = true, renownShift = junk, famMoved = true })
        ck(j.renownShift == nil and onReset("HUNTER") == 0, "a big shift below the knee dropped: " .. tostring(junk) .. " " .. onReset("HUNTER"))
      end
      local cap = T.LifetimeForRenown(100000)
      local fair = T.RenownForLifetime(cap + 1e18) - 100000
      ck(fair > 0 and fair < 2000, "the most a capped shift can give here: " .. fair)
      local big
      for _, junk in ipairs({ 1 / 0, "1e400", 1e21, "5e20" }) do
        big = load("HUNTER", { gold = 1, lifetime = 1e18, renown = 100000, renownEver = 100000, prestiges = 12, ops = {}, renownFix1713 = true,
          renownCurve180 = true, renownShift = junk, famMoved = true })
        ck(big.renownShift == cap, "a huge shift past the knee is cut down: " .. tostring(junk) .. " " .. tostring(big.renownShift))
        ck(onReset("HUNTER") == fair, "and the sale stays sensible: " .. onReset("HUNTER"))
      end
      ck(type(T.FormatBig(onReset("HUNTER"))) == "string", "and the page can still show the sale")
      -- a shift that breaks during play is caught by the cheap checks
      big.renownShift = 1 / 0
      T:ProfState("HUNTER")
      ck(big.renownShift == cap and onReset("HUNTER") == fair, "an infinite shift during play is cut down: " .. tostring(big.renownShift))
      big.renownShift = 1e21
      T:ProfState("HUNTER")
      ck(big.renownShift == cap, "a huge shift during play is cut down: " .. tostring(big.renownShift))
      big.renownShift = 0 / 0
      T:ProfState("HUNTER")
      ck(big.renownShift == nil, "a NaN shift during play is dropped")
      big.renownShift = "12"
      T:ProfState("HUNTER")
      ck(big.renownShift == 12, "a text shift becomes a number")
      big.renownShift = 1.5e19
      T:ProfState("HUNTER")
      ck(big.renownShift == 1.5e19, "a real shift during play is left alone")
      local low = load("HUNTER", { gold = 1, lifetime = 1e16, renown = 10000, renownEver = 10000, prestiges = 3, ops = {}, renownFix1713 = true,
        renownCurve180 = true, famMoved = true })
      low.renownShift = 5e15
      T:ProfState("HUNTER")
      ck(low.renownShift == nil and onReset("HUNTER") == 0, "a shift below the knee during play is dropped")

      ---------------------------------------------------------------- 1.7.13's capped cats stay at 25,000
      -- capped in 1.7.13 (it remembers it was 3,078,897), loaded by 1.8.0
      local w = load("WARLOCK", { gold = 1e15, lifetime = 6.25e16, renown = 25000, renownEver = 25000, renownFix1713 = true,
        renownFixedFrom = 3078897, prestiges = 40, ops = {}, famMoved = true })
      ck(w.renown == 25000 and w.renownEver == 25000 and w.lifetime == 6.25e16 and w.renownShift == nil, "a capped cat stays at 25,000, no shift")
      ck(onReset("WARLOCK") == 0 and w.renownRestored180 == nil, "no Renown handed back")
      -- a 1.7.12 save loaded for the first time: brought down to 25,000 by the 1.7.13 correction, then no shift
      local rg = load("ROGUE", { gold = 1e30, lifetime = 1e50, renown = 1e21, renownEver = 1e21, prestiges = 40, ops = {}, famMoved = true })
      ck(rg.renown == 25000 and rg.lifetime == 6.25e16 and rg.renownShift == nil and onReset("ROGUE") == 0, "a bug-sized save is capped as in 1.7.13: " .. tostring(rg.renown))
      ck(#T.renownFixNotes == 1, "one chat line, the 1.7.13 one: " .. #T.renownFixNotes)
      for _, n in ipairs(T.renownFixNotes) do ck(not n:find("back to", 1, true), "no restore line") end

      ---------------------------------------------------------------- sales on the new curve
      local cl = T.db.class
      local c = load(cl, { gold = 1e15, lifetime = 9e16, renown = 30000, renownEver = 30000, prestiges = 15, ops = {}, renownFix1713 = true, famMoved = true })
      ck(c.renownShift and c.renown == 30000 and T:RenownOnReset() == 0, "the played cat at 30,000 keeps it")
      local need = T:RenownNextNeed()
      ck(need > 0 and math.abs(need - (T.LifetimeForRenown(30001) - T:RenownLifetime())) < 1, "the Trade Gold the next Renown needs: " .. need)
      c.lifetime = c.lifetime + need * 1.0000001
      ck(T:RenownOnReset() == 1, "earning it gives one: " .. T:RenownOnReset())
      c.lifetime = c.lifetime + T.LifetimeForRenown(36000) - T:RenownLifetime()
      local gain = T:RenownOnReset()
      ck(gain == 6000, "a sale at 36,000 on the curve: +6,000: " .. gain)
      local rp0 = T:RenownPoints()
      ck(T:PrestigeTrade(), "the business sells")
      ck(c.renown == 36000 and c.renownEver == 36000 and T:RenownOnReset() == 0, "Renown 36,000, nothing more to sell: " .. c.renown)
      ck(T:RenownPoints() == rp0 + 6000, "Renown points as many as the sale gave")
      ck(T:RenownNextNeed() > need, "the next Renown needs more Trade Gold than at 30,000")
      -- the test boost gives Renown on the next sale on the new curve too
      T.db.ui.testMode = true
      ck(T:TestBoost("renown1k") and T:RenownOnReset() >= 1000 and T:RenownOnReset() < 1002, "+1,000 Renown on the next sale: " .. T:RenownOnReset())
      ck(T:PrestigeTrade() and c.renown >= 37000, "and the sale gives it: " .. c.renown)
      T.db.ui.testMode = nil
      ck(not T:TestBoost("renown1k"), "boosts are test mode only")

      ---------------------------------------------------------------- the tool button's tooltip at the cap
      -- past level 22 a level only shortens the click (until about level 46) or adds a roll (every 15 levels):
      -- the tooltip says which; from level 46 the upgrade buys every level up to the next roll and says so
      T:ToggleWindow()
      local win = T.window
      win:SelectTab(win.TAB_PROFESSIONS)
      local fam = T:MainProf()
      win.profSel = fam; win.profView = "main"; win:Refresh()
      local btn
      for _, fr in ipairs(_frames) do
        if fr.scripts and fr.scripts.OnEnter and fr.GetText and tostring(fr:GetText() or ""):find("^Upgrade ") then btn = fr end
      end
      ck(btn, "the tool upgrade button is on the page")
      local function tip(lv)
        c.tools[fam] = lv
        local lines = {}
        local a = GameTooltip.AddLine
        GameTooltip.AddLine = function(_, x) lines[#lines + 1] = tostring(x) end
        local ok, err = pcall(btn.scripts.OnEnter, btn)
        GameTooltip.AddLine = a
        ck(ok, "tooltip error: " .. tostring(err))
        local text = table.concat(lines, "\n")
        ck(not text:find("!", 1, true) and not text:find("\226\128\148", 1, true), "plain tooltip text: " .. text)
        return text
      end
      if btn then
        local tx = tip(10)
        ck(tx:find("15% more", 1, true) and tx:find("now ", 1, true), "below the cap: more of the output: " .. tx)
        tx = tip(30)
        ck(tx:find("pays the most it can", 1, true) and tx:find("This level makes clicks a little faster.", 1, true), "level 31 is faster: " .. tx)
        tx = tip(44)
        ck(tx:find("faster and adds a roll", 1, true), "level 45 is faster and rolls more: " .. tx)
        ck(T:ToolCooldown(fam, 46) == 0.75 and T:ToolCooldown(fam, 45) > 0.75, "level 46 is at 0.75 s, as before")
        -- (1.9.3) past 46 every level is one upgrade and clicks faster (1.8.0 to 1.9.2 jumped to the next roll)
        tx = tip(50)
        ck(tx:find("-> Lv 51: each click already pays the most it can", 1, true) and tx:find("This level makes clicks a little faster.", 1, true)
          and not tx:find("add nothing", 1, true), "from level 50 the upgrade is level 51, a faster click: " .. tx)
        tx = tip(59)
        ck(tx:find("This level makes clicks a little faster and adds a roll for", 1, true), "level 60 is faster and adds a roll: " .. tx)
        tx = tip(60)
        ck(tx:find("-> Lv 61", 1, true) and tx:find("This level makes clicks a little faster.", 1, true), "after 60 comes 61: " .. tx)
      end
      return table.concat(fails, "; ")
    '''.replace("SEED", str(int(seed) % 100000)))
    if r:
        raise AssertionError("renown curve: " + r)
    print("renown curve section (sqrt up to 25,000 and the 4th power past it, inverse matches, a click at most 10 s from level 22, once-per-cat shift keeps Renown, junk and oversized shifts repaired, 1.7.13's capped cats untouched, sales and the boost on the new curve, the tool tooltip at the cap, one level at a time): all checks passed")

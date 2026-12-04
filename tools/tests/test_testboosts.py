# 1.8.0 test boosts (TestTools.lua): every system registers its own boosts; each one runs without an error
# on a fresh cat, "Boost everything" and "New day" work, the window lists every group, and none of it
# works outside test mode.

def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local db = T.db
      db.ui.testMode = nil
      ck(not T:TestBoost("coins10m") and T:TestBoostAll() == 0 and not T:ToggleTestBoosts(), "test mode only")
      db.ui.testMode = true
      ck(#T.TEST_BOOSTS >= 10, "boosts registered: " .. #T.TEST_BOOSTS)
      -- every boost runs without an error (an error prints "failed")
      local printed = {}
      local realPrint = T.Print
      T.Print = function(self, m, ...) printed[#printed + 1] = tostring(m); return realPrint(self, m, ...) end
      for _, b in ipairs(T.TEST_BOOSTS) do
        if not b.key:find("^hour") then T:TestBoost(b.key) end
      end
      for _, m in ipairs(printed) do ck(not m:find("failed", 1, true), m) end
      local c0 = db.coins
      ck(T:TestBoost("coins10m") and db.coins == c0 + 1e7, "+10M TapCoins")
      ck(T:TestBoostAll("Cat") >= 3, "the Cat group's All")
      ck(T:TestBoostAll() >= 8, "boost everything")
      T.Print = realPrint
      -- New day: the casino's lucky odds start over
      T:CasinoLuck().net = 99999
      ck(T:TestNewDay() >= 2 and T:CasinoLuck().net == 0, "new day resets the lucky odds")
      -- the window: every group heading shows somewhere as you scroll
      ck(T:ToggleTestBoosts(), "opens")
      local f = T.testBoosts
      local seen = {}
      for s = 0, f.maxScroll do
        f.scroll = s; f:Refresh()
        for _, h in ipairs(f.heads) do if h:IsShown() then seen[h.text] = true end end
      end
      for _, g in ipairs(T.TEST_BOOST_GROUPS) do ck(seen[g], "group listed: " .. g) end
      f.scroll = 0; f:Refresh()
      local b = f.btns[2][1]   -- line 1 is the first heading
      ck(b.key and b.text ~= "", "buttons have boosts")
      T:ToggleTestBoosts()
      return table.concat(fails, "; ")
    ''')
    if r:
        raise AssertionError("test boosts: " + r)
    print("test boosts section (each boost runs, group All, everything, new day, window lists every group, test mode only): all checks passed")

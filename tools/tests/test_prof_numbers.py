# 1.7.13 Broken numbers in a cat's business never break the Professions page. A save can hold Trade
# Gold that is NaN or infinite, or a fractional or huge Renown; WoW's string.format errors on %d with
# a value that has no integer representation, which froze the page (every button with it). Now the
# numbers are repaired on load, big numbers are written safely, Trade Gold never takes NaN, and a
# drawing error is caught and reported once instead of freezing the page.
def check(seed, load_addon):
    lua = load_addon()
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      -- the strict rule: %d needs a number that fits in 64 bits (not NaN or infinite)
      local fmt = string.format
      string.format = function(f, ...)
        local args, i = { ... }, 0
        for spec in f:gmatch("%%[-+ #0]*%d*%.?%d*(%a)") do
          i = i + 1
          local v = args[i]
          if spec == "d" and type(v) == "number" and (v ~= v or math.abs(v) >= 2^63) then
            error("bad argument #" .. (i + 1) .. " to 'format' (number has no integer representation)")
          end
        end
        return fmt(f, ...)
      end
      local ok, err = pcall(function()
        T:SetClass("WARLOCK")
        local s = T:ProfState()
        s.renown = 3078897; s.renownEver = 3078897; s.lifetime = 9.5e20; s.gold = 1e22
        T:SetClass("DRUID")
        local d = T:ProfState()
        -- a broken business, as an old bug or a hand-edited save could leave it
        d.gold = 0/0; d.lifetime = 1/0; d.renown = 1e20 + 0.5; d.renownEver = 1e20; d.runEarned = 0/0
        d.ops.skinning[1].n = 0/0
      end)
      ck(ok, "setup: " .. tostring(err))
      -- a new session repairs it on load
      T.TradeRepairForTest = true
      local d = T:ProfState()
      ck(d.gold == d.gold and d.lifetime < math.huge, "repaired after load? gold " .. tostring(d.gold) .. " lifetime " .. tostring(d.lifetime))
      -- the page draws and its buttons work
      if not T.window then T:CreateWindow() end
      T.window:Show()
      local tab
      for i, b in ipairs(T.window.tabButtons) do if (b:GetText() or ""):find("Professions") then tab = i end end
      T.window:SelectTab(tab)
      local okR, errR = pcall(function() T.window:Refresh() end)
      ck(okR, "the page draws: " .. tostring(errR))
      -- Trade Gold never takes NaN, and a broken price buys nothing
      local s = T:ProfState()
      local g0 = s.gold
      T:EarnGold(0/0)
      ck(s.gold == g0, "NaN earned changes nothing")
      ck(not T:SpendGold(0/0) and not T:SpendGold(1/0), "a broken price buys nothing")
      ck(T.BigInt(3078897):find("3", 1, true) and T.BigInt(1e20) and T.BigInt(0/0) == "0", "big numbers are written safely")
      string.format = fmt
      return table.concat(fails, "; ")
    ''')
    if r:
        raise AssertionError("profession numbers: " + r)
    print("profession numbers section (NaN, infinite and fractional numbers repaired, WoW's %d rule, the page draws, broken prices buy nothing): all checks passed")

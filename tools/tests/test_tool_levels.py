# What each hand tool level adds, and the upgrade button. 1.8.0 to 1.9.2 never sold a level that added
# nothing: past level 46 (the old 0.75 s floor) only every 15th level added something (a roll), so
# TCF:ToolUpgrade jumped there for the sum of the prices. Since 1.9.3 every level makes clicks faster
# (TCF:ToolCooldown, tools/tests/test_tool_speed.py), so every upgrade is one level for one level's price
# (TCF:ToolCost), the button always reads "Upgrade <tool>  <price>" and takes exactly that price. Pay
# (up to level 22, the first at the 10 s cap) and the rolls (every 15 levels) are as before.
def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % (seed % 2147483647))
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      T:SetClass("MAGE")
      local s = T:ProfState()
      local fam = T:MainProf()

      -- what each level adds: pay up to 22, a faster click at every level, a roll every 15
      for lv = 1, 400 do
        local any, pay, faster, roll = T:ToolLevelAdds(fam, lv)
        ck(any and faster, "level " .. lv .. " clicks faster")
        ck(pay == (lv <= 22), "level " .. lv .. " pays more only up to the 10 s cap")
        ck(roll == (lv % 15 == 0), "level " .. lv .. " rolls more every 15 levels")
      end

      -- the next upgrade from every level is one level for that level's price
      for lv = 0, 400 do
        local to, cost = T:ToolUpgrade(fam, lv)
        ck(to == lv + 1 and cost == T:ToolCost(fam, lv), "from " .. lv .. " the upgrade is one level for its price: " .. to .. " " .. cost)
      end

      -- UpgradeTool takes exactly that, or nothing
      s.tools[fam] = 46
      local to, cost = T:ToolUpgrade(fam)
      ck(T:ToolUpgradeCost(fam) == cost and cost == T:ToolCost(fam, 46), "ToolUpgradeCost is level 47's price")
      s.gold = cost * (1 - 1e-9)
      ck(not T:UpgradeTool(fam) and s.tools[fam] == 46 and s.gold == cost * (1 - 1e-9), "short of the price: nothing bought, nothing taken")
      s.gold = cost * 3
      ck(T:UpgradeTool(fam) and s.tools[fam] == 47 and s.gold == cost * 2, "the upgrade buys level 47 for its price")
      ck(T:UpgradePick(fam) and s.tools[fam] == 48, "the old name buys the next level")

      -- a buyer that upgrades as often as it can goes up one level at a time and pays the sum of the prices
      s.tools[fam] = 0
      local spent = 0
      for k = 1, 120 do
        local c = T:ToolUpgradeCost(fam)
        s.gold = c * 1.5
        local g0 = s.gold
        ck(T:UpgradeTool(fam), "buys " .. k)
        ck(s.tools[fam] == k, "one level a purchase: " .. s.tools[fam])
        spent = spent + (g0 - s.gold)
        ck(math.abs((g0 - s.gold) - c) <= 1e-9 * c, "each purchase costs what it said")
      end
      local sum = 0
      for l = 0, 119 do sum = sum + T:ToolCost(fam, l) end
      ck(math.abs(spent - sum) <= 1e-9 * sum, "120 levels cost the sum of their prices")

      -- the page: the button names the tool and its price is what is taken, at every level
      for i = 1, #s.ops[fam] do s.ops[fam][i].n = 0 end
      s.ops[fam][1].n = 1
      T:ToggleWindow()
      local win = T.window
      win:SelectTab(win.TAB_PROFESSIONS)
      win.profSel = fam; win.profView = "main"
      local function button()
        win:Refresh()
        for _, fr in ipairs(_frames) do
          local t = fr.GetText and tostring(fr:GetText() or "")
          if fr.scripts and fr.scripts.OnClick and fr.scripts.OnEnter and t and t:find("^Upgrade ") then return fr, t end
        end
      end
      for _, lv in ipairs({ 30, 46, 50, 52, 59, 60, 100, 200 }) do
        s.tools[fam] = lv
        s.gold = 1e80
        local btn, label = button()
        cost = T:ToolCost(fam, lv)
        ck(btn and label:find("^Upgrade Shears") and not label:find("Lv", 1, true),
          "level " .. lv .. ": the button names the tool: " .. tostring(label))
        if btn then
          s.gold = cost * 2
          local g0 = s.gold
          btn.scripts.OnClick(btn)
          ck(s.tools[fam] == lv + 1 and g0 - s.gold == cost, "a click buys one level for its price: " .. tostring(s.tools[fam]))
        end
      end
      s.tools[fam] = 60
      s.gold = 1e80
      local _, label = button()
      ck(label and label:find(T.GoldStr(T:ToolCost(fam, 60), 10), 1, true), "the button shows one level's price: " .. tostring(label))
      -- too poor: the button is off
      s.tools[fam] = 50
      s.gold = 1
      local btn = button()
      ck(btn and btn.IsEnabled and not btn:IsEnabled(), "the button is off without the price")
      return table.concat(fails, "; ")
    ''')
    if r:
        raise AssertionError("tool levels: " + r)
    print("tool levels section (every level clicks faster, pays more up to 22 and rolls every 15; every upgrade is one level for its price, the button says so and takes exactly that): all checks passed")

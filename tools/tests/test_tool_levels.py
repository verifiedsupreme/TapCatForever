# 1.8.0: the hand tool's upgrade never stops on a level that adds nothing. With the 10 s click cap
# (level 22) and the 0.75 s cooldown floor (level 46), levels 47-59, 61-74, 76-89 and so on add no
# pay, no speed and no roll. TCF:ToolUpgrade(prof) goes from the tool's level to the next level that
# adds something, for the sum of the single levels' prices (TCF:ToolCost), and TCF:UpgradeTool buys
# exactly that. The button and its tooltip say where it goes and what it adds; the cost shown is what
# is taken. A cat already on a dead level (bought before) goes on to the next roll.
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

      -- which levels add something
      for lv = 1, 21 do
        local any, pay = T:ToolLevelAdds(fam, lv)
        ck(any and pay, "level " .. lv .. " pays more")
      end
      for lv = 22, 46 do
        local any, pay, faster = T:ToolLevelAdds(fam, lv)
        ck(any and faster and pay == (lv == 22), "level " .. lv .. " clicks faster")
      end
      local dead = 0
      for lv = 47, 300 do
        local any, pay, faster, roll = T:ToolLevelAdds(fam, lv)
        ck(not pay and not faster, "nothing but rolls past 46: " .. lv)
        ck(any == (lv % 15 == 0) and roll == (lv % 15 == 0), "past 46 only every 15th level adds something: " .. lv)
        if not any then dead = dead + 1 end
      end
      ck(dead > 200, "most levels past 46 add nothing: " .. dead)

      -- the next upgrade from every level: one level up to 46, then the next roll, for the sum of the prices
      local function nextUseful(lv) if lv < 46 then return lv + 1 end return 15 * (math.floor(lv / 15) + 1) end
      for lv = 0, 250 do
        local to, cost = T:ToolUpgrade(fam, lv)
        local sum = 0
        for l = lv, to - 1 do sum = sum + T:ToolCost(fam, l) end
        ck(to == nextUseful(lv), "from " .. lv .. " the upgrade goes to " .. nextUseful(lv) .. ", got " .. to)
        ck(cost == sum, "from " .. lv .. " the cost is the sum of the levels' prices")
        ck(T:ToolLevelAdds(fam, to), "the upgrade from " .. lv .. " lands on a level that adds something")
      end
      local to45, c45 = T:ToolUpgrade(fam, 45)
      ck(to45 == 46 and c45 == T:ToolCost(fam, 45), "45 -> 46 is one level (the last faster click)")
      local to46 = T:ToolUpgrade(fam, 46)
      ck(to46 == 60, "46 -> 60")

      -- UpgradeTool takes exactly that, or nothing
      s.tools[fam] = 46
      local to, cost = T:ToolUpgrade(fam)
      ck(T:ToolUpgradeCost(fam) == cost, "ToolUpgradeCost is the upgrade's cost")
      s.gold = cost * (1 - 1e-9)
      ck(not T:UpgradeTool(fam) and s.tools[fam] == 46 and s.gold == cost * (1 - 1e-9), "short of the whole price: nothing bought, nothing taken")
      s.gold = cost * 3
      ck(T:UpgradeTool(fam) and s.tools[fam] == 60 and s.gold == cost * 2, "the upgrade buys levels 47 to 60 for the sum")
      -- a cat already on a dead level (bought before 1.8.0) keeps it and goes on to the next roll
      s.tools[fam] = 52
      to, cost = T:ToolUpgrade(fam)
      local sum = 0
      for l = 52, 59 do sum = sum + T:ToolCost(fam, l) end
      ck(to == 60 and cost == sum, "from 52 the upgrade goes to 60 for levels 53-60")
      s.gold = sum
      ck(T:UpgradePick(fam) and s.tools[fam] == 60 and s.gold == 0, "the old name buys the same")

      -- a buyer that upgrades whenever it can never ends on a dead level past 46
      s.tools[fam] = 0
      s.gold = 1e60
      for k = 1, 60 do
        ck(T:UpgradeTool(fam), "buys " .. k)
        local lv = s.tools[fam]
        ck(lv <= 46 or lv % 15 == 0, "never stops on a dead level: " .. lv)
      end

      -- the page: the button says where the upgrade goes and its price is what is taken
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
      local function tip(btn)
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
      s.tools[fam] = 30
      s.gold = 1e40
      local btn, label = button()
      ck(btn and label:find("^Upgrade Shears"), "below 46 the button names the tool: " .. tostring(label))
      s.tools[fam] = 50
      btn, label = button()
      to, cost = T:ToolUpgrade(fam)
      ck(btn and label:find("Upgrade to Lv 60", 1, true) and label:find(T.FormatBig(cost), 1, true), "the button: to level 60 and its price: " .. tostring(label))
      if btn then
        local tx = tip(btn)
        ck(tx:find("Upgrade to level 60: adds a roll for cloth.", 1, true), "the tooltip says what level 60 adds: " .. tx)
        ck(tx:find("levels 51 to 59 add nothing by themselves", 1, true) and tx:find("all 10 levels at once, for " .. T.FormatBig(cost) .. " Trade Gold", 1, true),
          "the tooltip says why and the price: " .. tx)
        s.gold = cost * 2
        local g0 = s.gold
        btn.scripts.OnClick(btn)
        ck(s.tools[fam] == 60 and g0 - s.gold == cost, "a click buys up to level 60 for the price shown: "
          .. tostring(s.tools[fam]) .. " " .. (g0 - s.gold) .. " " .. cost)
        s.gold = 1e40
        btn, label = button()
        ck(label:find("Upgrade to Lv 75", 1, true), "then the button goes to 75: " .. tostring(label))
      end
      s.tools[fam] = 58
      btn, label = button()
      if btn then
        local tx = tip(btn)
        ck(tx:find("level 59 adds nothing by itself", 1, true) and tx:find("buys both levels at once", 1, true) and not tx:find("all 2 levels", 1, true), "one dead level in between: " .. tx)
      end
      s.tools[fam] = 59
      btn, label = button()
      ck(label:find("^Upgrade Shears"), "one level that adds a roll: the plain label: " .. tostring(label))
      if btn then ck(tip(btn):find("This level adds a roll for cloth.", 1, true), "59 -> 60 adds a roll") end
      -- too poor for the whole jump: the button is off
      s.tools[fam] = 50
      s.gold = 1
      btn = button()
      ck(btn and btn.IsEnabled and not btn:IsEnabled(), "the button is off without the whole price")
      return table.concat(fails, "; ")
    ''')
    if r:
        raise AssertionError("tool levels: " + r)
    print("tool levels section (levels that add nothing are never sold one by one: the upgrade goes to the next level that adds something for the sum of the prices, the button and tooltip say so, old saves on a dead level go on to the next roll): all checks passed")

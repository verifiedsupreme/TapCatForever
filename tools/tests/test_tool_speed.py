# 1.9.3 hand tool speed: every tool level makes clicks by hand a little faster, forever. Up to level 46
# the click cooldown is exactly the 1.8.0 to 1.9.2 curve, max(0.75, 1.5 x 0.985^level); from there it
# goes on smoothly toward TCF.TOOL_CD_TOP (0.40 s, 2.5 clicks a second):
#   TOP + (0.75 - TOP) x TCF.TOOL_CD_FADE^(level - 46)
# Checked here: never slower than the old curve at any level 0 to 400, strictly faster every level,
# no jump in the step at 46 and smaller steps after it, the top speed never reached or passed, a
# visible step in the levels long-time players buy (notes/1.9.3/shears.md), one level per upgrade,
# the tool's tooltip, an old save sitting on a level the 1.8.0 jumps skipped, and the 1.9.2 glint combo
# on top (never faster than one click every 0.3 s). Shears, Pickaxe and Skinning Knife share it.
def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % (seed % 2147483647))
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local function near(a, b) return type(a) == "number" and type(b) == "number" and math.abs(a - b) <= 1e-12 * math.max(1, math.abs(b)) end
      T.Print = function() end
      T.PlaySound = function() end
      T.glitchForce = false
      T:SetClass("MAGE")
      local s = T:ProfState()
      local fam = T:MainProf()
      local function old(lv) return math.max(0.75, 1.5 * 0.985 ^ lv) end
      local function cd(lv) return T:ToolCooldown(fam, lv) end

      ---------------------------------------------------------------- the curve
      ck(T.TOOL_CD_TOP == 0.4 and T.TOOL_CD_FADE == 0.9725 and T.TOOL_CD_KNEE == 46 and T.TOOL_CD_KNEE_SECONDS == 0.75
        and T.TOOL_CD_BASE == 1.5 and T.TOOL_CD_SHRINK == 0.985, "the constants")
      for lv = 0, 46 do ck(near(cd(lv), old(lv)), "level " .. lv .. ": the old curve exactly: " .. cd(lv) .. " " .. old(lv)) end
      ck(cd(46) == 0.75, "level 46: 0.75 s")
      for lv = 0, 400 do
        ck(cd(lv) <= old(lv), "never slower than before at level " .. lv)
        ck(cd(lv) > T.TOOL_CD_TOP, "never at or past the top speed at level " .. lv)
        if lv > 0 then ck(cd(lv) < cd(lv - 1), "level " .. lv .. " is faster than level " .. (lv - 1)) end
        if lv > 46 then
          ck(math.abs(cd(lv) - (0.4 + 0.35 * 0.9725 ^ (lv - 46))) < 1e-12, "the formula at level " .. lv)
          ck(cd(lv) < old(lv), "past 46 faster than before at level " .. lv)
        end
      end
      -- smooth at 46: the first step past it is a hair smaller than the last one before it, then every
      -- step is 2.75% smaller than the one before
      local function step(lv) return cd(lv - 1) - cd(lv) end
      ck(step(47) < step(46) and step(47) > 0.95 * step(46), "no jump at 46: " .. step(46) .. " then " .. step(47))
      ck(step(46) < step(45) and step(45) < step(44), "steps shrink up to 46")
      for lv = 48, 400 do ck(step(lv) < step(lv - 1) and math.abs(step(lv) / step(lv - 1) - 0.9725) < 1e-6 or step(lv) < 1e-12, "steps shrink past 46: " .. lv) end
      -- the top: 2.5 clicks a second at most; level 200 is within 2% of it
      ck(1 / cd(400) <= 2.5 and 1 / cd(400) > 2.499, "the top speed is 2.5 clicks a second: " .. 1 / cd(400))
      ck(1 / cd(200) > 0.98 * 2.5, "level 200 is close to the top: " .. 1 / cd(200))
      -- the levels long-time players buy (60 to 95, notes/1.9.3/shears.md) and a margin past them: every level at least 0.35%
      -- faster, and the cooldown shown with two decimals changes at least every 3 levels up to 80 and
      -- every 5 up to 110 (the tool's box shows three decimals and the percent, so every level shows there)
      for lv = 47, 110 do ck(cd(lv - 1) / cd(lv) - 1 >= 0.0035, "level " .. lv .. " is a visible step: " .. (cd(lv - 1) / cd(lv) - 1)) end
      local shown, same = string.format("%.2f", cd(46)), 0
      for lv = 47, 110 do
        local t = string.format("%.2f", cd(lv))
        if t == shown then same = same + 1 else same = 0 end
        shown = t
        ck(same < (lv <= 80 and 3 or 5), "the cooldown shown changes often enough: " .. lv)
      end
      -- some points
      for lv, want in pairs({ [60] = 0.637, [80] = 0.536, [100] = 0.478, [150] = 0.419, [200] = 0.405 }) do
        ck(math.abs(cd(lv) - want) < 0.0005, "level " .. lv .. ": about " .. want .. " s, got " .. cd(lv))
      end
      -- every family the same
      for _, f in ipairs({ "mining", "skinning", "cloth" }) do
        for _, lv in ipairs({ 0, 46, 47, 90, 300 }) do ck(T:ToolCooldown(f, lv) == cd(lv), f .. " level " .. lv) end
      end
      ck(T:ToolCooldown(fam, -3) == 1.5, "a broken negative level clicks like a new tool")
      -- the old names and clicks a second
      ck(T:PickCooldown(90, fam) == cd(90) and near(T:ClicksPerSecond(fam, 90), 1 / cd(90)), "PickCooldown and ClicksPerSecond")

      ---------------------------------------------------------------- one level per upgrade
      for lv = 0, 400 do
        local to, cost = T:ToolUpgrade(fam, lv)
        ck(to == lv + 1 and cost == T:ToolCost(fam, lv), "one level from " .. lv)
        local any, _, faster = T:ToolLevelAdds(fam, lv + 1)
        ck(any and faster, "level " .. (lv + 1) .. " adds a faster click")
      end
      ck(T.ToolFasterPct(1.5, cd(1)) == "1.5%" and T.ToolFasterPct(cd(199), cd(200)) == "0.03%" and T.ToolFasterPct(cd(399), cd(400)) == "under 0.01%",
        "the percent faster keeps its digits: " .. T.ToolFasterPct(cd(199), cd(200)))

      ---------------------------------------------------------------- an old save on a level the 1.8.0 jumps skipped
      local cdata = T.db.classData
      cdata.PRIEST = cdata.PRIEST or {}
      cdata.PRIEST.trade = { gold = 0, lifetime = 1e16, renown = 100, renownEver = 100, prestiges = 2, ops = {}, tools = { cloth = 52 },
        renownFix1713 = true, renownCurve180 = true, famMoved = true }
      T:SetClass("PRIEST")
      local ps = T:ProfState()
      ck(T:ToolLevel("cloth") == 52, "the old save keeps level 52")
      ck(near(T:ToolCooldown("cloth"), 0.4 + 0.35 * 0.9725 ^ 6) and T:ToolCooldown("cloth") < 0.75, "level 52 now clicks faster than 0.75 s: " .. T:ToolCooldown("cloth"))
      local to, cost = T:ToolUpgrade("cloth")
      ck(to == 53 and cost == T:ToolCost("cloth", 52), "its next upgrade is level 53 for one level's price")
      ps.gold = cost
      ck(T:UpgradeTool("cloth") and ps.tools.cloth == 53 and ps.gold == 0, "it buys level 53")
      ps.ops.cloth[1].n = 1
      T.toolNext = {}
      ck(T:GatherClick("cloth", 1) and near(T:ToolReadyIn("cloth"), cd(53)), "its click waits the new cooldown: " .. T:ToolReadyIn("cloth"))
      T:SetClass("MAGE")
      s = T:ProfState()

      ---------------------------------------------------------------- the glint combo on top, within a sane limit
      local ws = T:WorkshopState()
      for i = 1, 6 do s.ops[fam][i].n = 10 end
      for _, lv in ipairs({ 0, 46, 80, 150, 400, 5000 }) do
        s.tools[fam] = lv
        for k = 0, 12 do
          ws.combo = k
          local hc = T:HandCooldown(fam)
          ck(near(hc, cd(lv) / (1 + 0.03 * math.min(8, k))), "level " .. lv .. " combo " .. k .. ": the tool's cooldown shortened by the combo")
          ck(hc >= T.TOOL_CD_TOP / 1.24 and hc > 0.3, "never faster than one click every 0.32 s: " .. hc)
        end
      end
      -- ten seconds of clicking as fast as allowed with the best tool and a full combo: about 31 clicks
      s.tools[fam] = 400
      ws.combo = 8
      T.WorkshopTest.reset()
      T.toolNext = {}
      local clicks = 0
      for k = 1, 1000 do _clock = _clock + 0.01; if T:GatherClick(fam, 1) then clicks = clicks + 1 end end
      ck(clicks >= 30 and clicks <= 32, "10 s at the top with a full combo: about 31 clicks, got " .. clicks)
      ws.combo = 0
      T.WorkshopTest.reset()

      ---------------------------------------------------------------- the page and the tool's tooltip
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
      local function tip(lv)
        s.tools[fam] = lv
        s.gold = 1e80
        local btn = button()
        if not btn then ck(false, "the upgrade button at level " .. lv); return "" end
        local lines = {}
        local a = GameTooltip.AddLine
        GameTooltip.AddLine = function(_, x) lines[#lines + 1] = tostring(x) end
        local ok, err = pcall(btn.scripts.OnEnter, btn)
        GameTooltip.AddLine = a
        ck(ok, "tooltip error: " .. tostring(err))
        local text = table.concat(lines, "\n")
        ck(not text:find("!", 1, true) and not text:find("\226\128\148", 1, true), "plain tooltip text: " .. text)
        ck(not text:find("add nothing", 1, true) and not text:find("as short as", 1, true) and not text:find("0.75s)", 1, true), "no old floor words: " .. text)
        return text
      end
      local tx = tip(80)
      ck(tx:find("Shears (Lv 80) -> Lv 81: each click already pays the most it can, 10 seconds of a cloth spot's output. This level makes clicks a little faster.", 1, true),
        "level 80: what level 81 adds: " .. tx)
      ck(tx:find("Clicks now: one every 0.54s (1.87 a second). At level 81: one every 0.53s (1.88 a second), 0.7% faster.", 1, true), "level 80: the speed now and next: " .. tx)
      ck(tx:find("Every level makes clicks a little faster, a little less each time, and every 15 levels adds another roll for cloth.", 1, true), "the rule: " .. tx)
      tx = tip(89)
      ck(tx:find("This level makes clicks a little faster and adds a roll for cloth.", 1, true), "level 90: faster and a roll: " .. tx)
      tx = tip(10)
      ck(tx:find("15% more", 1, true) and tx:find("It also makes clicks a little faster.", 1, true), "level 11: pays more and faster: " .. tx)
      tx = tip(14)
      ck(tx:find("It also makes clicks a little faster and adds a roll for cloth.", 1, true), "level 15: pays more, faster and a roll: " .. tx)
      ck(T:ToolUpgradeAdds(fam) == "makes each click worth more, makes clicks a little faster and adds a roll for cloth", "all three: " .. T:ToolUpgradeAdds(fam))
      tx = tip(160)
      ck(tx:find("Clicks now: one every 0.415s (2.412 a second). At level 161: one every 0.414s (2.414 a second), 0.1% faster.", 1, true),
        "where two decimals look the same, the box shows three (for the clicks a second too): " .. tx)
      -- in the levels long-time players buy, the box always shows the next level as faster
      for _, lv in ipairs({ 46, 47, 60, 75, 80, 95, 100, 105, 110, 120, 150, 200 }) do
        tx = tip(lv)
        local a, ra, b, rb = tx:match("Clicks now: one every ([%d%.]+)s %(([%d%.]+) a second%)%. At level %d+: one every ([%d%.]+)s %(([%d%.]+) a second%)")
        ck(a and b and tonumber(b) < tonumber(a), "level " .. lv .. ": the box shows the step: " .. tostring(a) .. " " .. tostring(b))
        ck(ra and rb and tonumber(rb) > tonumber(ra), "level " .. lv .. ": and more clicks a second: " .. tostring(ra) .. " " .. tostring(rb))
      end
      -- the spots page's line
      s.tools[fam] = 150
      win:Refresh()
      local line
      for _, fr in ipairs(_frames) do
        local t = fr.GetText and fr:GetText()
        if type(t) == "string" and fr.shown and t:find("clicks a second", 1, true) then line = t end
      end
      ck(line == "By hand: 2.4 clicks a second, faster with a better shears. Hold Shift for details.", "the spots page's line at level 150: " .. tostring(line))
      return table.concat(fails, "; ")
    ''')
    if r:
        raise AssertionError("tool speed: " + r[:6000])
    print("tool speed section (the old curve to level 46, then every level faster toward 0.40 s, never slower, smooth at 46, the top bound, visible steps where long-time players buy, one level an upgrade, the tooltip, an old save on a skipped level, the glint combo on top above 0.3 s): all checks passed")

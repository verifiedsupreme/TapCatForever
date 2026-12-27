# 1.9.2 Glint combo speed: each glint combo point makes clicks by hand 3% faster (the click cooldown is
# divided by 1 + 3% a point), up to 8 points (24%), and it ends with the combo. Only the click by hand of
# the family you play changes: another family, another cat's catch-up and tradeQuiet stay at the tool's
# speed; helpers, spot cycles, offline work and the other cats earn exactly the same; a click still pays
# its gold with Renown counted once. The text: the spots page's combo line, the Shift box, the tool's box,
# the guild page's line and its hover, fitting the 520 wide lines (the page is 560 wide at every window
# size; the compact one scales the whole page). The test boosts.

COMMON = r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local function near(a, b) return type(a) == "number" and type(b) == "number" and math.abs(a - b) <= 1e-9 * math.max(1, math.abs(b)) end
      T.Print = function() end
      T.PlaySound = function() end
      T.glitchForce = false
      local fam = T:MainProf()
      local s = T:ProfState()
      local ws = T:WorkshopState()
'''


def run(lua, code, what):
    r = lua.execute(COMMON + code + "\n return table.concat(fails, '; ')")
    if r:
        raise AssertionError("glint speed (" + what + "): " + r)


def check(seed, load_addon):
    # ------------------------------------------------------------ speed per point, cap, the click, the end
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    run(lua, r'''
      ck(T.GLINT_SPEED == 0.03 and T.GLINT_SPEED_POINTS == 8, "3% a point, up to 8 points")
      for i = 1, 6 do s.ops[fam][i].n = 10 end
      for _, lvl in ipairs({ 0, 20, 46, 90 }) do
        s.tools[fam] = lvl
        local tool = T:ToolCooldown(fam)
        for k = 0, 12 do
          ws.combo = k
          local pts = math.min(8, k)
          ck(T:GlintSpeedPoints(fam) == pts, "points counted: combo " .. k)
          ck(near(T:GlintSpeedMult(fam), 1 + 0.03 * pts), "speed: combo " .. k)
          ck(T:GlintSpeedPct(fam) == 3 * pts, "percent: combo " .. k .. " -> " .. T:GlintSpeedPct(fam))
          ck(near(T:HandCooldown(fam), tool / (1 + 0.03 * pts)), string.format("tool %d, combo %d: %.4f", lvl, k, T:HandCooldown(fam)))
          ck(near(T:HandClicksPerSecond(fam), (1 + 0.03 * pts) / tool), "clicks a second: combo " .. k)
          ck(T:ToolCooldown(fam) == tool, "the tool's own cooldown never changes")
        end
      end
      s.tools[fam] = 46
      ws.combo = 100
      ck(near(T:HandCooldown(fam), 0.75 / 1.24) and T:GlintSpeedPct(fam) == 24, "a long combo stops at 24%: " .. T:HandCooldown(fam))
      ws.combo = 8
      ck(string.format("%.2f", T:HandCooldown(fam)) == "0.60", "a well upgraded tool at the cap: one click every 0.60s")

      -- the click by hand sets that cooldown
      for _, k in ipairs({ 0, 1, 5, 8, 20 }) do
        ws.combo = k
        T.WorkshopTest.reset()
        T.toolNext = {}
        ck(T:GatherClick(fam, 1), "a click by hand")
        ck(near(T:ToolReadyIn(fam), 0.75 / (1 + 0.03 * math.min(8, k))), "combo " .. k .. ": the click's cooldown " .. T:ToolReadyIn(fam))
        ck(not T:GatherClick(fam, 1), "no second click before it ends")
        _clock = _clock + T:ToolReadyIn(fam) + 1e-6
        ck(T:GatherClick(fam, 1), "the next click once it ends")
      end

      -- glints build the combo, every hit makes the next click faster, a missed glint ends it
      ws.combo = 0
      T.WorkshopTest.reset()
      T.toolNext = {}
      local last = T:HandCooldown(fam)
      ck(near(last, 0.75), "no combo: the tool's cooldown")
      for k = 1, 10 do
        T.WorkshopTest.setGlint({ fam = fam, i = 2, ends = GetTime() + 2.5 })
        _clock = _clock + 1
        ck(T:GatherClick(fam, 2), "a glint clicked " .. k)
        ck(T:WorkshopCombo() == k, "combo " .. k)
        local cd = T:HandCooldown(fam)
        if k <= 8 then ck(cd < last, "point " .. k .. " makes the next click faster")
        else ck(near(cd, last), "point " .. k .. " is past the cap") end
        last = cd
      end
      _clock = _clock + 1
      T.toolNext = {}
      T:GatherClick(fam, 1)
      ck(near(T:ToolReadyIn(fam), 0.75 / 1.24), "a click during the combo: 24% faster")
      T.WorkshopTest.setGlint({ fam = fam, i = 3, ends = GetTime() - 0.1 })
      T:WorkshopTick({ 1, 2, 3, 4, 5, 6 })
      ck(T:WorkshopCombo() == 0 and T:GlintSpeedPct(fam) == 0 and near(T:HandCooldown(fam), 0.75), "a missed glint ends the combo and its speed")
      _clock = _clock + 1
      T.toolNext = {}
      T:GatherClick(fam, 1)
      ck(near(T:ToolReadyIn(fam), 0.75), "the next click is at the tool's speed again")
      ck(ws.best >= 10, "the best combo is kept: " .. tostring(ws.best))

      -- only the family you play, live: another family, tradeQuiet and another cat stay at the tool's speed
      ws.combo = 8
      for _, f2 in ipairs({ "mining", "skinning", "cloth" }) do
        if f2 ~= fam then
          ck(T:GlintSpeedMult(f2) == 1 and near(T:HandCooldown(f2), T:ToolCooldown(f2)), "another family: no combo speed (" .. f2 .. ")")
        end
      end
      T.tradeQuiet = true
      ck(T:GlintSpeedMult(fam) == 1, "a quiet catch-up: no combo speed")
      T.tradeQuiet = nil
      local other = T.db.class == "WARRIOR" and "MAGE" or "WARRIOR"
      local otherFam = T:MainProf(other)
      local os_ = T:ProfState(other)
      os_.tools = os_.tools or {}
      os_.tools[otherFam] = 46
      T:WithTradeClass(other, function(self)
        self.toolNext = {}
        ck(self:GlintSpeedMult(otherFam) == 1, "another cat: no combo speed")
        ck(self:GatherClick(otherFam, 1) and near(self:ToolReadyIn(otherFam), self:ToolCooldown(otherFam)), "another cat's click: the tool's cooldown")
      end)
      ck(T:GlintSpeedMult(fam) == 1.24, "back on the cat you play: the combo's speed")
      ws.combo = 0
    ''', "speed")

    # ------------------------------------------------------------ helpers, offline, the other cats: the same
    def setup(combo):
        lua = load_addon()
        lua.execute("math.randomseed(%d)" % seed)
        lua.execute(COMMON + r'''
          s.gold, s.lifetime = 1e12, 1e15
          for i = 1, 6 do T:BuyOp(fam, i, 25); T:HireForeman(fam, i) end
          s.renown = 500
          local other = T.db.class == "WARRIOR" and "MAGE" or "WARRIOR"
          local o = T:ProfState(other)
          local of = T:MainProf(other)
          T:WithTradeClass(other, function(self)
            local st = self:ProfState(); st.gold, st.lifetime = 1e12, 1e15
            for i = 1, 4 do self:BuyOp(of, i, 25); self:HireForeman(of, i) end
          end)
          ws.combo = COMBO
          _glintOther = other
        '''.replace("COMBO", str(combo)))
        return lua
    a, b = setup(0), setup(8)
    STEP = r'''
      local T = TapCatForever
      local s = T:ProfState()
      local fam = T:MainProf()
      local out = {}
      out[#out + 1] = string.format("income %.6f", T:GatherIncome(fam))
      for i = 1, 6 do out[#out + 1] = string.format("cycle %d %.6f", i, T:OpCycleTime(fam, i)) end
      math.randomseed(SEED)
      T:ProfAdvance(3600)
      local o = T:ProfState(_glintOther)
      o.last = T.ProfNow() - 7200
      s.last = T.ProfNow() - 5400
      T:ProfCatchUp()
      T:ProfAdvance(5400, true)
      local function dump(st)
        out[#out + 1] = string.format("gold %.6f lifetime %.6f renown %s", st.gold, st.lifetime, tostring(st.renown))
        local keys = {}
        for k in pairs(st.mats) do keys[#keys + 1] = k end
        table.sort(keys)
        for _, k in ipairs(keys) do out[#out + 1] = k .. " " .. tostring(st.mats[k]) end
      end
      dump(s); dump(o)
      return table.concat(out, "\n")
    '''.replace("SEED", str(seed))
    ra, rb = a.execute(STEP), b.execute(STEP)
    if ra != rb:
        import difflib
        raise AssertionError("glint speed: helpers, offline work or other cats changed with a combo:\n" + "\n".join(difflib.unified_diff(ra.split("\n"), rb.split("\n"), lineterm="")))
    if b.execute("return TapCatForever:WorkshopCombo()") != 8:
        raise AssertionError("glint speed: the combo should stay through helpers and offline work")

    # ------------------------------------------------------------ Renown once per click
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    run(lua, r'''
      s.ops[fam][1].n = 10
      s.tools[fam] = 46
      local perks = T.DepthState and T.DepthState(T).perks
      if perks then perks.sharptools = 0 end
      for _, R in ipairs({ 0, 1000, 1e6 }) do
        s.renown = R
        for _, k in ipairs({ 0, 8 }) do
          for _, glintOn in ipairs({ false, true }) do
            ws.combo = k
            T.WorkshopTest.reset()
            if glintOn then T.WorkshopTest.setGlint({ fam = fam, i = 1, ends = GetTime() + 10 }) end
            T.toolNext = {}
            local base = T:ToolGold(fam, 1)
            local before = s.lifetime
            ck(T:GatherClick(fam, 1), "the click works")
            -- (1.9.3) the combo multiplies what the click gathers too, counting the glint just hit
            local want = base * (1 + 0.02 * R) * (glintOn and T.GLINT_MULT or 1) * T.GlintGatherComboMult(glintOn and k + 1 or k)
            ck(math.abs((s.lifetime - before) / want - 1) < 1e-6, string.format("Renown %d, combo %d, glint %s: pays %.6f times what it should", R, k, tostring(glintOn), (s.lifetime - before) / want))
          end
        end
        -- a minute of clicks at the cap: more clicks, each paying Renown once
        ws.combo = 8
        T.WorkshopTest.reset()
        T.toolNext = {}
        local base = T:ToolGold(fam, 1)
        local before, n = s.lifetime, 0
        local t1 = _clock + 60
        while _clock < t1 do
          if T:GatherClick(fam, 1) then n = n + 1 end
          _clock = _clock + 0.01
        end
        ck(n >= 98 and n <= 100, "a minute at the cap: about 80 x 1.24 clicks: " .. n)
        ck(math.abs((s.lifetime - before) / (n * base * (1 + 0.02 * R) * T.GlintGatherComboMult(8)) - 1) < 1e-6, "Renown " .. R .. ": every click counts Renown once (and the combo's gathering)")
      end
      s.renown = 0
      ws.combo = 0
    ''', "renown")

    # ------------------------------------------------------------ (1.9.3) the combo multiplies what clicks gather
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    run(lua, r'''
      -- rare finds keep their own curve: 25% a point, x3 from 8 points
      ck(T.GlintComboMult(0) == 1 and T.GlintComboMult(1) == 1.25 and T.GlintComboMult(4) == 2 and T.GlintComboMult(8) == 3 and T.GlintComboMult(50) == 3,
        "rare finds: x1 at no combo, 25% a point, x3 from 8 points")
      -- gathering: its own step and cap (TCF.GLINT_GATHER_STEP and TCF.GLINT_GATHER_MAX), read here, never written out
      local STEP, MAX, CAP = T.GLINT_GATHER_STEP, T.GLINT_GATHER_MAX, T.GlintGatherCapCombo()
      local GM = T.GlintGatherComboMult
      ck(STEP > 0 and MAX > 1 and GM(0) == 1 and math.abs(GM(1) - (1 + STEP)) < 1e-9 and math.abs(GM(CAP) - MAX) < 1e-9 and GM(CAP - 1) < MAX and GM(50) == MAX,
        "gathering: x1 at no combo, STEP a point, MAX from the cap's combo " .. CAP)
      local function gx(k) return "x" .. (string.format("%.2f", math.min(MAX, 1 + STEP * k)):gsub("0+$", ""):gsub("%.$", "")) end
      for _, k in ipairs({ 0, 1, 2, CAP, 50 }) do ck(T.UI.GlintComboX(k) == gx(k), "the x text, combo " .. k .. ": " .. T.UI.GlintComboX(k) .. " vs " .. gx(k)) end
      s.ops[fam][1].n = 10
      s.tools[fam] = 46
      s.renown = 0
      local perks = T.DepthState and T.DepthState(T).perks
      if perks then perks.sharptools = 0 end
      local op = T.FAMILIES[fam].ops[1]
      local m0base
      for _, k in ipairs({ 0, 2, 8 }) do
        ws.combo = k
        local gold = 0
        local m0 = s.mats[op[2]] or 0
        for n = 1, 400 do
          T.WorkshopTest.reset(); T.toolNext = {}
          local before = s.lifetime
          T:GatherClick(fam, 1)
          gold = gold + (s.lifetime - before)
        end
        local mats = (s.mats[op[2]] or 0) - m0
        local base = T:ToolGold(fam, 1)
        ck(math.abs(gold / (400 * base * T.GlintGatherComboMult(k)) - 1) < 1e-6, "combo " .. k .. ": gold x" .. T.GlintGatherComboMult(k) .. ", got " .. gold / (400 * base))
        if k == 0 then m0base = mats
        else
          local m = T.GlintGatherComboMult(k)
          ck(mats > m0base * m * 0.8 and mats < m0base * m * 1.2, "combo " .. k .. ": goods about x" .. m .. ": " .. mats .. " vs " .. m0base)
        end
      end
      ck(T:GlintGatherMult(fam) == T.GlintGatherComboMult(8) and T:GlintGatherMult(fam) == math.min(T.GLINT_GATHER_MAX, 1 + 8 * T.GLINT_GATHER_STEP), "the family you play")
      for f in pairs(T.FAMILIES) do if f ~= fam then ck(T:GlintGatherMult(f) == 1, "another family: x1") end end
      ws.combo = 0
    ''', "gather")

    # ------------------------------------------------------------ the text
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    run(lua, r'''
      BreakUpLargeNumbers = nil   -- (the harness's stand-in leaves numbers as they are; TCF.Commas' own commas)
      local function plain(t) return ((t or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")) end
      local function clean(t, what)
        ck(not t:find("!", 1, true) and not t:find("\226\128\148", 1, true), what .. ": no exclamation marks or em dashes: " .. t)
      end
      -- lines of a 520 wide small font string: about 94 letters a line, wrapped on words
      local function rows(text, cpl)
        local n, len = 1, 0
        for word in plain(text):gmatch("%S+") do
          if len == 0 then len = #word
          elseif len + 1 + #word <= cpl then len = len + 1 + #word
          else n = n + 1; len = #word end
        end
        return n
      end
      -- the gathering multiplier's text, from TCF.GLINT_GATHER_STEP and TCF.GLINT_GATHER_MAX (rare finds keep 25% a point)
      local STEP, MAX = T.GLINT_GATHER_STEP, T.GLINT_GATHER_MAX
      local function gx(k) return "x" .. (string.format("%.2f", math.min(MAX, 1 + STEP * k)):gsub("0+$", ""):gsub("%.$", "")) end
      local H = T.UI.GlintComboHint
      ck(plain(H(1, 3, "Pickaxe")) == "Glint combo 1: " .. gx(1) .. " gathered by hand, rare finds 25% likelier, clicks 3% faster. Click the next sparkling pickaxe in time to keep it going.",
        "combo 1: " .. plain(H(1, 3, "Pickaxe")))
      ck(plain(H(3, 9, "Shears")):find("Glint combo 3: " .. gx(3) .. " gathered by hand, rare finds 75% likelier, clicks 9% faster.", 1, true), "combo 3")
      ck(plain(H(8, 24, "Skinning Knife")):find(gx(8) .. " gathered by hand, rare finds 200% likelier, clicks 24% faster. Click the next sparkling skinning knife", 1, true), "combo 8")
      ck(plain(H(1234, 24, "Skinning Knife")):find("Glint combo 1,234: " .. gx(1234) .. " gathered by hand, rare finds 200% likelier, clicks 24% faster", 1, true), "commas: " .. plain(H(1234, 24, "Skinning Knife")))
      for _, f in pairs(T.FAMILIES) do
        if f.toolNoun then
          local t = H(1234, 24, f.toolNoun)
          clean(t, "the combo line")
          ck(rows(t, 94) <= 2, "the combo line fits two lines like the spot hints: " .. f.toolNoun)
          ck(#plain(t) <= #(f.clickHint or ""), "no longer than the hint a new cat sees there: " .. #plain(t) .. " vs " .. #(f.clickHint or ""))
        end
      end
      local S = T.UI.GlintComboStat
      ck(S(0, 0, 0) == "Best glint combo 0" and S(0, 0, 1234) == "Best glint combo 1,234", "no combo: the best one")
      ck(S(5, 15, 12) == "Glint combo 5: gather " .. gx(5) .. ", clicks 15% faster. Best 12", "a combo: " .. S(5, 15, 12))
      ck(S(1234, 24, 5678) == "Glint combo 1,234: gather " .. gx(1234) .. ", clicks 24% faster. Best 5,678", "commas: " .. S(1234, 24, 5678))
      -- a combo with no speed (another cat's page, tradeQuiet) never says "0% faster"
      ck(S(5, 0, 12) == "Glint combo 5: gather " .. gx(5) .. ". Best 12", "a combo with no speed: " .. S(5, 0, 12))
      ck(plain(H(5, 0, "Pickaxe")) == "Glint combo 5: " .. gx(5) .. " gathered by hand, rare finds 125% likelier. Click the next sparkling pickaxe by hand in time to keep it going.",
        "a combo with no speed, the hint: " .. plain(H(5, 0, "Pickaxe")))
      for _, list in pairs(T.RARE_FINDS) do
        local parts = {}
        for _, rf in ipairs(list) do parts[#parts + 1] = string.format("%s |cffa335ee%s|r", rf.name, T.Commas(12345)) end
        local line = string.format("Rare finds (clicks by hand only):  %s   |cff999999%s|r", table.concat(parts, "   "), S(1234, 24, 5678))
        clean(line, "the guild line")
        ck(rows(line, 94) <= 2, "the guild line fits two lines: " .. plain(line))
      end

      -- on the real page
      local lines = {}
      GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
      GameTooltip.AddDoubleLine = function(_, x, y) lines[#lines + 1] = tostring(x) .. " " .. tostring(y) end
      GameTooltip.SetOwner = function(self, o) self.owner = o end
      GameTooltip.IsOwned = function(self, o) return self.owner == o end
      local shift = false
      IsShiftKeyDown = function() return shift end
      local function tip(f) lines = {}; GameTooltip.shown = false; f.scripts.OnEnter(f); _update(0.1); local t = table.concat(lines, "\n"); f.scripts.OnLeave(f); return t end
      local F = T.FAMILIES[fam]
      for i = 1, 3 do s.ops[fam][i].n = 3 end
      s.tools[fam] = 46
      local page = CreateFrame("Frame")
      local w = { profSel = fam, profView = "main", Refresh = function() end, preview = T.window and T.window.preview }
      local refresh = T.UI.Builders.professions(page, w)
      ws.combo = 0
      T.WorkshopTest.reset()
      refresh()
      local hint = w.profSpotHint
      -- (1.9.3) level 46 is no longer the fastest tool: the line says a better tool clicks faster
      ck(hint and plain(hint:GetText()) == string.format("By hand: %.1f clicks a second, faster with a better %s. Hold Shift for details.", 1 / 0.75, F.toolNoun:lower()),
        "no combo: the tool's clicks a second: " .. tostring(hint and hint:GetText()))
      local tt = tip(w.profToolBtn)
      ck(tt:find("Clicks now: one every 0.75s (1.33 a second).", 1, true) and not tt:find("glint", 1, true), "no combo: the tool's box: " .. tt)
      ws.combo = 5
      refresh()
      local want = plain(T.UI.GlintComboHint(5, 15, F.toolNoun))
      ck(plain(hint:GetText()) == want and want:find(gx(5) .. " gathered by hand, rare finds 125% likelier, clicks 15% faster", 1, true), "combo 5 on the page: " .. tostring(hint:GetText()))
      tt = tip(w.profToolBtn)
      ck(tt:find("Your glint combo makes clicks by hand 15% faster for now: one click every 0.65s. It ends when you miss a glint.", 1, true), "the tool's box during a combo: " .. tt)
      -- (1.9.3, both merged) the tool's own speed (feat/shears-speed) and the combo's gathering (fix/craft-sets) side by side
      ck(tt:find("Clicks now: one every 0.75s (1.33 a second).", 1, true), "the tool's box during a combo keeps the tool's speed: " .. tt)
      ck(tt:find("It also multiplies what each click by hand gathers: " .. gx(5) .. " for now.", 1, true), "the tool's box during a combo, gathering: " .. tt)
      clean(tt, "the tool's box")
      shift = true
      local rows_ = w.profSpotRows
      tt = tip(rows_[1].pick)
      ck(tt:find("One click every 0.65s. Your glint combo makes it 15% faster. For now each click gathers " .. gx(5) .. ".", 1, true), "the Shift box: " .. tt)
      shift = false
      -- a level 80 tool (past the old 0.75s floor) with a combo of 5: the faster tool, the combo's speed on top and its gathering
      local lvl0 = s.tools[fam]
      s.tools[fam] = 80
      refresh()
      local cd80, cd81 = T:ToolCooldown(fam, 80), T:ToolCooldown(fam, 81)
      ck(cd80 < 0.75 and cd81 < cd80, "level 80 clicks faster than the old floor: " .. cd80)
      tt = tip(w.profToolBtn)
      ck(tt:find(string.format("Clicks now: one every %.3fs", cd80), 1, true) or tt:find(string.format("Clicks now: one every %.2fs", cd80), 1, true), "level 80, the tool's speed: " .. tt)
      ck(tt:find(string.format("At level 81: one every", 1, true), 1, true), "level 80, the next level: " .. tt)
      ck(tt:find(string.format("Your glint combo makes clicks by hand 15%% faster for now: one click every %.2fs.", cd80 / 1.15), 1, true), "level 80, the combo's speed: " .. tt)
      ck(tt:find("It also multiplies what each click by hand gathers: " .. gx(5) .. " for now.", 1, true), "level 80, the combo's gathering: " .. tt)
      clean(tt, "the level 80 tool's box")
      shift = true
      tt = tip(rows_[1].pick)
      ck(tt:find(string.format("One click every %.2fs. Your glint combo makes it 15%% faster. For now each click gathers %s.", cd80 / 1.15, gx(5)), 1, true), "level 80, the Shift box: " .. tt)
      shift = false
      s.tools[fam] = lvl0
      refresh()
      ws.combo = 20
      refresh()
      ck(plain(hint:GetText()):find("Glint combo 20: " .. gx(20) .. " gathered by hand, rare finds 200% likelier, clicks 24% faster", 1, true), "past the cap: " .. tostring(hint:GetText()))
      -- the swirl on the By hand buttons shows the cooldown the click set
      local swirl
      rows_[2].pick.cd.SetCooldown = function(_, start, len) swirl = len end
      T.toolNext = {}
      rows_[1].pick.scripts.OnClick(rows_[1].pick)
      ck(swirl and near(swirl, 0.75 / 1.24), "the swirl: " .. tostring(swirl))
      -- the guild page's line and its hover
      w.profView = "guild"
      local hoverH
      w.profRareHover.SetHeight = function(_, h) hoverH = h end
      refresh()
      -- the hover covers both lines: the combo's speed it explains sits on the second one
      ck(hoverH and hoverH >= 28, "the guild hover covers two lines: " .. tostring(hoverH))
      local gl = w.profRareLine and plain(w.profRareLine:GetText()) or ""
      ck(gl:find("Glint combo 20: gather " .. gx(20) .. ", clicks 24% faster. Best " .. T.Commas(ws.best), 1, true), "the guild line: " .. gl)
      tt = tip(w.profRareHover)
      ck(tt:find("Each glint in a row also makes clicks by hand 3% faster, up to 24% at a combo of 8. Missing a glint ends the combo.", 1, true), "the guild hover: " .. tt)
      ck(tt:find(string.format("It also multiplies what each click by hand gathers: %d%% more a glint, up to %s times as much at a combo of %d.",
        math.floor(STEP * 100 + 0.5), gx(1e9):sub(2), T.GlintGatherCapCombo()), 1, true), "the guild hover, gathering: " .. tt)
      clean(tt, "the guild hover")
      ws.combo = 0
      refresh()
      gl = plain(w.profRareLine:GetText())
      ck(gl:find("Best glint combo " .. T.Commas(ws.best), 1, true) and not gl:find("faster", 1, true), "no combo: the best one: " .. gl)
      -- the rare finds' counts have commas too
      local rf1 = T.RARE_FINDS[fam][1]
      s.mats[rf1.key] = 12345
      refresh()
      gl = plain(w.profRareLine:GetText())
      ck(gl:find(rf1.name .. " 12,345", 1, true), "rare find counts with commas: " .. gl)
    ''', "text")

    # ------------------------------------------------------------ test boosts
    lua = load_addon()
    run(lua, r'''
      T.db.ui.testMode = true
      ck(T:TestBoost("glintcombo") and T:WorkshopCombo() == 8 and T:GlintSpeedPct(fam) == 24, "Glint combo 8")
      ck(T:TestBoost("glintnow") and T:WorkshopGlint() and T:WorkshopGlint().i == 1 and T:WorkshopGlint().fam == fam, "a glint on the first spot")
      T.toolNext = {}
      ck(T:GatherClick(fam, 1) and T:WorkshopCombo() == 9, "clicking it adds to the combo")
      ck(T:TestBoost("glintend") and T:WorkshopCombo() == 0 and not T:WorkshopGlint() and T:GlintSpeedPct(fam) == 0, "End the glint combo")
      T.db.ui.testMode = nil
      ck(not T:TestBoost("glintcombo"), "test mode only")
    ''', "boosts")
    print("glint speed section (3% a point up to 8, the click's cooldown, ends with the combo, only the family you play, helpers/offline/other cats the same, Renown once, the text and its fit, test boosts): all checks passed")

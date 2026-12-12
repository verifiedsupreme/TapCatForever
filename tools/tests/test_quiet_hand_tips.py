# Quiet hand tips: the controls players click over and over to gather by hand (a spot's picture box
# and its "By hand" tool, Herbalism's garden plots) show no tooltip box while they click. Holding
# Shift while pointing shows the full box, and it comes and goes as Shift is pressed or let go. A
# locked spot, a spot not bought yet and a plot to buy still show their short box without Shift.
# The Help guide has the By hand numbers the tool's box had, and the plot controls.

def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local shift = false
      IsShiftKeyDown = function() return shift end
      local lines = {}
      GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
      GameTooltip.AddDoubleLine = function(_, a, b) lines[#lines + 1] = tostring(a) .. " " .. tostring(b) end
      local function tipText() return table.concat(lines, "\n") end
      local function enter(f) lines = {}; GameTooltip.shown = false; f.scripts.OnEnter(f) end
      local function leave(f) f.scripts.OnLeave(f) end

      local fam = T:MainProf()
      local F = T.FAMILIES[fam]
      local s = T:ProfState()
      s.ops[fam][1].n = 3
      local first = #_frames + 1
      local page = CreateFrame("Frame")
      local w = { profSel = fam, profView = "main", Refresh = function() end, preview = T.window and T.window.preview }
      local refresh = T.UI.Builders.professions(page, w)
      refresh()
      local guide = w.profGuide
      if guide and guide.shown then guide:Hide() end
      local rows = w.profSpotRows
      ck(rows and rows[1] and rows[1].pick and rows[1].box, "the spot rows are there")
      if not (rows and rows[1]) then return table.concat(fails, "; ") end
      local r1 = rows[1]

      -- the hand tool: no box without Shift, the full box with it
      enter(r1.pick)
      ck(not GameTooltip.shown and #lines == 0, "no box over the hand tool without Shift: " .. tipText())
      _update(0.1)
      ck(not GameTooltip.shown, "still no box a moment later")
      shift = true; _update(0.1)
      ck(GameTooltip.shown, "Shift pressed while pointing: the box comes up")
      local t = tipText()
      ck(t:find(T:ToolName(fam), 1, true), "the box names the tool: " .. t)
      ck(t:find("per click", 1, true) and t:find("One click every", 1, true), "the box has the click numbers: " .. t)
      shift = false; _update(0.1)
      ck(not GameTooltip.shown, "Shift let go: the box goes")
      leave(r1.pick)
      shift = true; enter(r1.pick)
      ck(GameTooltip.shown and tipText():find("per click", 1, true), "pointing with Shift held: the box right away")
      leave(r1.pick)
      ck(not GameTooltip.shown, "leaving hides it")
      shift = false

      -- the spot's picture box: quiet on an owned spot, the short box on one not bought or locked
      enter(r1.box)
      ck(not GameTooltip.shown and #lines == 0, "no box over an owned spot without Shift: " .. tipText())
      shift = true; _update(0.1)
      ck(GameTooltip.shown and tipText():find(F.ops[1][1], 1, true), "Shift: the spot's box")
      leave(r1.box); shift = false
      ck(not GameTooltip.shown, "leaving the spot hides it")
      local r2 = rows[2]
      if r2 and r2.spot == 2 and s.ops[fam][2].n == 0 then
        enter(r2.box)
        ck(GameTooltip.shown and tipText():find(F.ops[2][1], 1, true), "a spot not bought yet shows its box without Shift")
        leave(r2.box)
      end
      local last = rows[#rows]
      if last.spot and not T:SpotUnlocked(fam, last.spot) then
        enter(last.box)
        local _, why = T:SpotUnlocked(fam, last.spot)
        ck(GameTooltip.shown and tipText():find(why, 1, true), "a locked spot says why without Shift")
        leave(last.box)
      end

      -- the Help guide: the By hand numbers for the newest spot this cat owns
      T:ShowProfessionGuide(fam)
      ck(guide.shown, "Help opens the guide")
      local body = guide.body:GetText() or ""
      local ops = s.ops[fam]
      local top = 1
      for k = 1, #F.ops do if ops[k] and ops[k].n > 0 then top = k end end
      local cycle = T:OpRevenue(fam, top)
      local gold = T:ToolGold(fam, top)
      local share = cycle > 0 and gold / cycle or T:ToolCycleShare(fam, top)
      ck(body:find("By hand", 1, true), "the guide has a By hand part")
      ck(body:find(T:ToolName(fam), 1, true), "it names the tool and its level: " .. body)
      ck(body:find(F.ops[top][1], 1, true), "it names the spot")
      ck(body:find(T.GoldStr(gold), 1, true), "what a click pays")
      ck(body:find(string.format("%d%% of a full cycle", math.floor(share * 100 + 0.5)), 1, true), "the share of a full cycle")
      ck(body:find(string.format("at most %d seconds", T.PICK_MAX_SECONDS), 1, true), "the most a click pays")
      ck(body:find(string.format("%d%% chance of %s", T.PICK_ORE_CHANCE * 100, F.matNoun), 1, true), "the chance of materials")
      ck(body:find(string.format("One click every %.2fs", T:ToolCooldown(fam)), 1, true), "the click cooldown")
      ck(body:find("Upgrade your " .. F.toolNoun:lower(), 1, true), "how to upgrade the tool")
      ck(body:find("Hold Shift while pointing at a " .. F.spotNoun .. " or the " .. F.toolNoun:lower() .. " to see its details.", 1, true), "how to see the details")
      ck(not body:find("!", 1, true) and not body:find("\226\128\148", 1, true), "no exclamation marks or em dashes")
      -- the guide fits its frame (494 high page, the guide 74 from its top and 10 from its bottom): text
      -- measured about as WoW does (12px font, about 79 letters a line; the small one 10px, about 94)
      local function est(text, cpl, lh)
        text = (text or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("|T.-|t", "xx")
        local n = 0
        for line in (text .. "\n"):gmatch("(.-)\n") do n = n + math.max(1, math.ceil(#line / cpl)) end
        return n * lh
      end
      local room = 494 - 74 - 10
      guide.GetHeight = function() return room end
      guide.body.SetFontObject = function(self, f) self.font = f end
      guide.body.GetStringHeight = function(self)
        local small = self.font == "GameFontHighlightSmall"
        return est(self.text, small and 94 or 79, small and 12 or 15)
      end
      guide.rare.GetStringHeight = function(self) return est(self.text, 94, 12) end
      local function fits() return 48 + guide.body:GetStringHeight() + 10 + guide.rare:GetStringHeight() + 14 <= room end
      local cls0 = T.db.class
      for _, cls in ipairs({ "MAGE", "WARRIOR", "ROGUE" }) do
        T:SetClass(cls)
        local f2 = T:MainProf()
        local st = T:ProfState()
        for k = 1, #T.FAMILIES[f2].ops do st.ops[f2][k].n = 5 end
        T:ShowProfessionGuide(f2)
        ck(fits(), cls .. ": the guide fits its frame (small font: " .. tostring(guide.small) .. ")")
      end
      T:SetClass(cls0)
      guide.body.text = "short"; guide.rare.text = ""
      T:ShowProfessionGuide("cooking")
      ck(guide.small == false and fits(), "a short guide keeps the normal font")
      guide:Hide()

      -- Herbalism: the garden plots
      local g = T:GardenState()
      local first2 = #_frames + 1
      local page2 = CreateFrame("Frame")
      local w2 = { profSel = "herbalism", profView = "main", Refresh = function() end, preview = T.window and T.window.preview }
      local ps = T:ProfState(); ps.lifetime = math.max(ps.lifetime or 0, 1e17); ps.runEarned = ps.lifetime; ps.renownEver = math.max(ps.renownEver or 0, 200)
      local refresh2 = T.UI.Builders.professions(page2, w2)
      refresh2()
      if w2.profGuide.shown then w2.profGuide:Hide() end
      local plots = w2.profPlots
      ck(plots and plots[1], "the plots are there")
      ck(g.n >= 1, "a new cat has garden plots")
      if g.n >= 1 then
        enter(plots[1])
        ck(not GameTooltip.shown and #lines == 0, "no box over a plot of yours without Shift")
        shift = true; _update(0.1)
        ck(GameTooltip.shown and tipText():find("Plot 1", 1, true), "Shift: the plot's box")
        leave(plots[1]); shift = false
      end
      local buy = plots[g.n + 1]
      if buy then
        enter(buy)
        ck(GameTooltip.shown and tipText():find("Buy this plot", 1, true), "a plot to buy shows its box without Shift")
        leave(buy)
      end
      T:ShowProfessionGuide("herbalism")
      local hb = w2.profGuide.body:GetText() or ""
      ck(hb:find("By hand", 1, true) and hb:find("water it", 1, true), "the herbalism guide says what a click does: " .. hb)
      ck(hb:find("Right-click a plot", 1, true) and hb:find("Shift-right-click", 1, true), "right-click and Shift-right-click are in the guide")
      ck(hb:find("Hold Shift while pointing at a plot to see its details.", 1, true), "how to see a plot's details")
      ck(hb:find(string.format("each click grows it %d seconds", T:WaterSeconds()), 1, true) or hb:find("each click grows it", 1, true), "how much a watering click grows")
      ck(not hb:find("!", 1, true), "no exclamation marks")
      GameTooltip.AddLine, GameTooltip.AddDoubleLine = nil, nil
      return table.concat(fails, "; ")
    ''')
    assert r == "", "quiet hand tips: " + r
    print("quiet hand tips section (spots, the hand tool and garden plots show their box only with Shift; Help has the By hand numbers): all checks passed")

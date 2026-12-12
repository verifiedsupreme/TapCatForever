# Quiet hand tips: the controls players click over and over to gather by hand (a spot's picture box
# and its "By hand" tool, Herbalism's garden plots) show no tooltip box while they click. Holding
# Shift while pointing shows the full box, and it comes and goes as Shift is pressed or let go. A
# locked spot, a spot not bought yet (and its hand tool) and a plot to buy still show their short box
# without Shift. Whether the box is up is read from GameTooltip, so another control's box is left
# alone, and a box that errors is not drawn again every tick. The Help guide has the By hand numbers
# the tool's box had (never "0%" for a late spot), and the plot controls, and fits with the normal
# font on the gathering pages; the Help button mentions By hand and Shift only where the guide has them.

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
      -- GameTooltip knows its owner, as in WoW (the quiet box reads it to tell whether it is up)
      GameTooltip.SetOwner = function(self, o) self.owner = o end
      GameTooltip.IsOwned = function(self, o) return self.owner == o end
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
        -- its hand tool can't be used yet: the box by itself, saying why
        enter(r2.pick)
        ck(GameTooltip.shown and tipText():find("Buy " .. F.ops[2][1] .. " first to work it by hand.", 1, true), "the hand tool of a spot not bought yet says why: " .. tipText())
        _update(0.1)
        ck(GameTooltip.shown, "and stays up")
        leave(r2.pick)
        ck(not GameTooltip.shown, "leaving hides it")
      end

      -- the box is GameTooltip's: leaving never hides a box another control took, and a box something
      -- else hid comes back while Shift is held
      enter(r1.pick)
      local other = CreateFrame("Frame")
      GameTooltip:SetOwner(other, "ANCHOR_RIGHT"); GameTooltip:Show()
      leave(r1.pick)
      ck(GameTooltip.shown and GameTooltip.owner == other, "leaving a quiet control leaves another control's box alone")
      GameTooltip:Hide()
      shift = true; enter(r1.pick)
      ck(GameTooltip.shown, "Shift held: the box")
      GameTooltip:Hide(); _update(0.1)
      ck(GameTooltip.shown and GameTooltip.owner == r1.pick, "hidden by something else while Shift is held: it comes back")
      -- moving straight to the next control, its OnEnter before the last one's OnLeave: the old box goes
      lines = {}; r1.box.scripts.OnEnter(r1.box)
      ck(GameTooltip.owner == r1.box, "the new control's box with Shift")
      shift = false; r1.box.scripts.OnEnter(r1.box)
      ck(not GameTooltip.shown, "without Shift, no box is left up from the control before")
      leave(r1.pick); leave(r1.box)
      -- a box that errors stops being drawn (no error every tick while pointing)
      local bad = CreateFrame("Button")
      T.UI.QuietTip(bad, function() error("broken box") end)
      shift = true
      local ok1 = pcall(bad.scripts.OnEnter, bad)
      ck(not ok1, "a broken box reports its error")
      local errs = 0
      for _ = 1, 5 do if not pcall(_update, 0.1) then errs = errs + 1 end end
      ck(errs == 0 and not GameTooltip.shown, "and is not tried again every tick: " .. errs)
      leave(bad); shift = false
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
      ck(body:find("By hand button next to " .. F.ops[top][1] .. " pays", 1, true), "it says the By hand button pays, not the spot: " .. body)
      ck(body:find("Click a " .. F.spotNoun .. " (or its bar) to " .. F.verb:lower() .. " one cycle.", 1, true), "clicking the spot runs a cycle")
      ck(body:find(string.format("at most %d seconds", T.PICK_MAX_SECONDS), 1, true), "the most a click pays")
      ck(body:find(string.format("%d%% chance of %s", T.PICK_ORE_CHANCE * 100, F.matNoun), 1, true), "the chance of materials")
      ck(body:find(string.format("One click every %.2fs", T:ToolCooldown(fam)), 1, true), "the click cooldown")
      ck(body:find("Hold Shift while pointing at a " .. F.spotNoun .. " or its By hand button to see its details.", 1, true), "how to see the details")
      ck(not body:find("!", 1, true) and not body:find("\226\128\148", 1, true), "no exclamation marks or em dashes")
      -- the guide fits its frame (494 high page, the guide 74 from its top and 10 from its bottom): text
      -- measured about as WoW does (12px font, about 79 letters a line; the small one 10px, about 94)
      -- (wrapped on words, as WoW does)
      local function est(text, cpl, lh)
        text = (text or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("|T.-|t", "xx")
        local n = 0
        for line in (text .. "\n"):gmatch("(.-)\n") do
          local rows, len = 1, 0
          for word in line:gmatch("%S+") do
            if len == 0 then len = #word
            elseif len + 1 + #word <= cpl then len = len + 1 + #word
            else rows = rows + 1; len = #word end
          end
          n = n + rows
        end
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
        -- short enough for the normal font (the small one is hard to read in the compact window)
        ck(guide.small == false, cls .. ": the gathering guide keeps the normal font (small font text " .. guide.body:GetStringHeight() .. " high)")
        -- a late spot's click is under 1% of its cycle: never "0%"
        local bd = guide.body:GetText() or ""
        ck(not bd:find("%f[%d]0%%"), cls .. ": no 0% in the guide")
        local lastRow = w.profSpotRows[1]
        local h9 = nil
        for k = #T.FAMILIES[f2].ops, 1, -1 do
          local cyc = T:OpRevenue(f2, k)
          if cyc > 0 and T:ToolGold(f2, k) / cyc < 0.005 then h9 = k; break end
        end
        ck(h9, cls .. ": a spot whose click is under 1% of its cycle")
        if h9 then
          local saved = lastRow.spot
          lastRow.spot = h9; shift = true; enter(lastRow.pick)
          local bt = tipText()
          ck(bt:find("under 1% of a full cycle", 1, true) and not bt:find("%f[%d]0%%"), cls .. ": a late spot's box says under 1%: " .. bt)
          leave(lastRow.pick); shift = false; lastRow.spot = saved
        end
        -- a brand-new cat: no "at most" about spots it doesn't own
        for k = 1, #T.FAMILIES[f2].ops do st.ops[f2][k].n = 0 end
        T:ShowProfessionGuide(f2)
        ck(not (guide.body:GetText() or ""):find("at most", 1, true), cls .. ": no spots owned, no at most")
        for k = 1, #T.FAMILIES[f2].ops do st.ops[f2][k].n = 5 end
      end
      T:SetClass(cls0)
      guide.body.text = "short"; guide.rare.text = ""
      T:ShowProfessionGuide("cooking")
      ck(guide.small == false and fits(), "a short guide keeps the normal font")
      T:ShowProfessionGuide("herbalism")
      ck(fits(), "the Herbalism guide fits its frame (small font: " .. tostring(guide.small) .. ")")
      guide:Hide()

      -- the Help button's box: the By hand part and Shift only where the guide has them
      local helpBtn
      for k = first, #_frames do
        local fr = _frames[k]
        if fr.text == "Help" and fr.scripts.OnEnter then helpBtn = fr end
      end
      ck(helpBtn, "the Help button is there")
      if helpBtn then
        w.profSel = fam; lines = {}; helpBtn.scripts.OnEnter(helpBtn)
        ck(tipText():find("by hand", 1, true) and tipText():find("Hold Shift while pointing at a " .. F.spotNoun, 1, true), "Help on a gathering page: by hand and Shift: " .. tipText())
        for _, pk in ipairs({ "fishing", "cooking", "firstaid" }) do
          w.profSel = pk; lines = {}; helpBtn.scripts.OnEnter(helpBtn)
          ck(not tipText():find("by hand", 1, true) and not tipText():find("Shift", 1, true), "Help on " .. pk .. ": no By hand part: " .. tipText())
        end
        w.profSel = "herbalism"; lines = {}; helpBtn.scripts.OnEnter(helpBtn)
        ck(tipText():find("pointing at a plot", 1, true), "Help in Herbalism: Shift over a plot")
        w.profSel = fam
      end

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
      GameTooltip.SetOwner, GameTooltip.IsOwned, GameTooltip.owner = nil, nil, nil
      return table.concat(fails, "; ")
    ''')
    assert r == "", "quiet hand tips: " + r
    print("quiet hand tips section (spots, the hand tool and garden plots show their box only with Shift; Help has the By hand numbers): all checks passed")

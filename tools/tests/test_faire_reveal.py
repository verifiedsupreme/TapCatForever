# 1.8.0: the Faire reveal (FaireReveal.lua). Sayge's cards are turned over only after everything is saved and
# given; the reveal shows it. Checked here: the single card's shuffle, deal, honest tell (the glow never
# climbs past the card's true rarity), a Legendary's hold (dimmed screen, a growing shake, rays), the wait for
# a click and the 4 second self-flip; the Spread of Five with its best card last; the grid for "Deal
# everything" with its diagonal wave, the pause on an Epic and Legendaries face down in gold until after the
# wave; Sayge's Reading (no tells before the pick, the pick gets your card, the other two in grey); quick
# reveals; a click skipping to the end; the Haul for the Treasure Bag's "Open all" (tally jars past 100, the
# best find handed to the loot box); a pooled frame set that makes nothing new while it plays and no garbage
# each frame; and the Casino using the shared burst helper.
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

PRELUDE = r'''
  local T = TapCatForever
  local F = T.FAIRE
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  T:SetClass("MAGE")
  T.db.ui.testMode = true
  T.db.ui.sound = true
  local fs = T:FaireState()
  fs.tickets = 1e6
  _sounds = {}
  local origSound = T.PlaySound
  T.PlaySound = function(self, kind) _sounds[#_sounds + 1] = kind end
  -- (Faire.lua calls the reveal in a pcall: an error in it must still fail this test)
  local origPlay = T.PlayFaireReveal
  T.PlayFaireReveal = function(...)
    local ok, res = pcall(origPlay, ...)
    if not ok then fails[#fails + 1] = "the reveal broke: " .. tostring(res); error(res, 0) end
    return res
  end
  geterrorhandler = function() return function(e) fails[#fails + 1] = "a reveal step broke: " .. tostring(e) end end
  local function step(f, n, dt)
    for _ = 1, n do if f.shown and not f.done then f.scripts.OnUpdate(f, dt or 0.02) end end
  end
  -- runs until the reveal is done (or a limit), returning the seconds it took
  local function playOut(f, limit)
    local t0 = f.t
    for _ = 1, limit or 2000 do
      if f.done then break end
      f.scripts.OnUpdate(f, 0.02)
    end
    return f.t - t0
  end
  -- the next draw's rarity: pity set so the roll must land on it (Legendary 89th, Epic 30th, Rare 10th)
  local function force(r)
    fs.pity.l, fs.pity.e, fs.pity.r = 0, 0, 0
    if r == 5 then fs.pity.l = F.LEG_HARD - 1 elseif r == 4 then fs.pity.e = F.EPIC_HARD - 1 elseif r == 3 then fs.pity.r = F.RARE_EVERY - 1 end
  end
'''


def check(seed, load_addon):
    fails = []

    def ck(c, m):
        if not c:
            fails.append(m)

    lua = load_addon()
    lua.execute("math.randomseed(%d)" % (seed % 2147483647))
    r = lua.execute(PRELUDE + r'''
      local TM = T.FAIRE_REVEAL_TIMES
      ck(type(T.FaireBurst) == "function" and type(T.PlayFaireReveal) == "function", "the reveal and the burst helper exist")

      -- the tell climbs to the true rarity and never higher, reaching it by the end of the tell
      for rr = 1, 5 do
        local top, prev = math.min(4, rr), 0
        for k = 0, 50 do
          local lv = T.FaireTellLevel(rr, TM.tell * k / 50)
          ck(lv <= top and lv >= prev, "tell level for rarity " .. rr .. " at step " .. k .. ": " .. lv)
          prev = lv
        end
        ck(T.FaireTellLevel(rr, TM.tell) == top, "the tell reaches rarity " .. rr .. "'s colour")
      end

      -- ---------------------------------------------------------------- a single draw, a Legendary
      force(5)
      local out = T:FaireDraw(1)
      local f = T.FaireRevealFrame
      ck(f and f.shown and f.mode == "single" and not f.done, "a single draw plays the single reveal")
      ck(out[1].r == 5 and f.items[1].r == 5, "the forced draw is a Legendary")
      ck(f.ph == "shuffle", "it starts with the shuffle: " .. tostring(f.ph))
      local h = f.hero
      -- record the glow colours the tell shows while the card is face down
      local glowSeen, worst = {}, 0
      local origGlow = h.glow.SetVertexColor
      h.glow.SetVertexColor = function(self, r, g, b)
        if not h.faceUp then glowSeen[#glowSeen + 1] = string.format("%.2f,%.2f,%.2f", r, g, b) end
        return origGlow(self, r, g, b)
      end
      local phases, maxDim, maxShake, holdT = {}, 0, 0, 0
      for _ = 1, 400 do
        f.scripts.OnUpdate(f, 0.02)
        local ph = f.ph == "hero" and ("hero:" .. f.hs.ph) or f.ph
        if phases[#phases] ~= ph then phases[#phases + 1] = ph end
        if f.hs.ph == "hold" then
          holdT = holdT + 0.02
          maxDim = math.max(maxDim, f.dimA)
          maxShake = math.max(maxShake, math.abs((h.x or 0) - f.hs.x), math.abs((h.y or 0) - f.hs.y))
        end
        if f.hs.ph == "wait" then break end
      end
      local seq = table.concat(phases, " ")
      ck(seq:find("shuffle deal hero:tell hero:hold hero:wait", 1, true), "single Legendary phases: " .. seq)
      ck(maxDim >= 0.45 and maxDim <= 0.5 and f.dim.shown, "the screen dims to half for a Legendary: " .. maxDim)
      ck(maxShake > 1 and maxShake <= 2.01, "the card shakes up to 2 px: " .. maxShake)
      ck(f.rayA > 0.9, "rays fade in during the hold")
      ck(table.concat(_sounds, ","):find("rare,legendary", 1, true), "rare then legendary sounds in the hold: " .. table.concat(_sounds, ","))
      ck(not h.faceUp and f.hint:GetText():find("Click the card", 1, true), "the card waits face down for a click: " .. tostring(f.hint:GetText()))
      -- the 4 second self-flip
      local waited = 0
      while not h.faceUp and waited < 6 do f.scripts.OnUpdate(f, 0.05); waited = waited + 0.05 end
      ck(waited >= TM.wait - 0.06 and waited <= TM.wait + TM.flip, "the card turns itself after 4 s: " .. waited)
      playOut(f)
      ck(f.done and h.faceUp and f.collect.shown, "the single reveal ends face up with Collect")
      ck(f.line.shown and f.line:GetText() == f.items[1].line, "the prize line under the card")
      ck(f.odds:GetText():find("Next draw: Legendary", 1, true), "the live pity line under it: " .. tostring(f.odds:GetText()))
      ck(f.dimA == 0, "the dim lifts once it lands")
      h.glow.SetVertexColor = origGlow

      -- a single Epic: the tell never shows orange or gold, and climbs white, green, blue, purple
      force(4)
      T:FaireDraw(1)
      glowSeen = {}
      h.glow.SetVertexColor = function(self, r, g, b)
        if not h.faceUp then glowSeen[#glowSeen + 1] = string.format("%.2f,%.2f,%.2f", r, g, b) end
        return origGlow(self, r, g, b)
      end
      local total = 0
      for _ = 1, 300 do
        f.scripts.OnUpdate(f, 0.02); total = total + 0.02
        if f.hs.ph == "wait" then f:Click() end
        if f.done then break end
      end
      h.glow.SetVertexColor = origGlow
      local seenSet = {}
      for _, s in ipairs(glowSeen) do seenSet[s] = true end
      ck(not seenSet["1.00,0.50,0.00"] and not seenSet["1.00,0.72,0.18"], "an Epic's tell never shows a Legendary colour")
      local purple = T.RARITY[4].color
      ck(seenSet[string.format("%.2f,%.2f,%.2f", purple[1], purple[2], purple[3])], "an Epic's tell reaches purple")
      ck(f.done and total >= 1.8 and total <= 2.6, "a single Epic with a prompt click takes about 2.2 s: " .. total)

      -- a Common: white glow only
      force(1)
      fs.pity.r = 0
      T:FaireDraw(1)
      local onlyWhite = true
      h.glow.SetVertexColor = function(self, r, g, b)
        if not h.faceUp and not (r == 1 and g == 1 and b == 1) then onlyWhite = false end
        return origGlow(self, r, g, b)
      end
      for _ = 1, 300 do f.scripts.OnUpdate(f, 0.02); if f.hs.ph == "wait" then f:Click() end; if f.done then break end end
      h.glow.SetVertexColor = origGlow
      ck(f.items[1].r > 1 or onlyWhite, "a Common's glow stays white")

      -- a click before the card is ready skips to the end (nothing is lost: it was given before)
      T:FaireDraw(1)
      step(f, 5)
      f:Click()
      ck(f.done and h.faceUp and f.collect.shown, "a click skips to the end")

      -- ---------------------------------------------------------------- the Spread of Five
      force(4)
      local spread = T:FaireDraw(5)
      ck(f.mode == "spread" and f.used == 5, "a Spread deals five cards")
      local best = 0
      for _, x in ipairs(spread) do best = math.max(best, x.r) end
      ck(f.cards[5].item.r == best, "the best card is turned over last")
      for j = 1, 4 do ck(f.cards[j].item.r <= f.cards[j + 1].item.r, "the Spread is laid lowest first") end
      -- all five tells light at once
      local lit = false
      for _ = 1, 200 do
        f.scripts.OnUpdate(f, 0.02)
        if f.ph == "tells" and f.pt > 0.2 then
          lit = true
          for j = 1, 5 do if not f.cards[j].glow.shown then lit = false end end
          break
        end
      end
      ck(lit, "all five tells light together")
      local heroed = false
      for _ = 1, 600 do
        f.scripts.OnUpdate(f, 0.02)
        if f.ph == "hero" and f.hs.c == f.cards[5] then heroed = true end
        if f.done then break end
      end
      ck(heroed, "an Epic or better last card gets the full tell")
      ck(f.done and f.collect.shown, "the Spread ends with one Collect")
      for j = 1, 5 do ck(f.cards[j].faceUp, "Spread card " .. j .. " face up") end
      ck(f.summary:GetText():find("5 cards:", 1, true), "the Spread's summary: " .. tostring(f.summary:GetText()))
      -- a Spread without an Epic is about 4 s
      fs.pity.l, fs.pity.e, fs.pity.r = 0, 0, 0
      local tries, plain = 0, nil
      while tries < 20 do
        tries = tries + 1
        local s5 = T:FaireDraw(5)
        local top = 0
        for _, x in ipairs(s5) do top = math.max(top, x.r) end
        if top < 4 then plain = playOut(f); break end
        f:SkipToEnd()
      end
      ck(plain == nil or (plain >= 2.0 and plain <= 4.5), "a Spread without an Epic takes about 4 s: " .. tostring(plain))

      -- ---------------------------------------------------------------- Deal everything
      fs.pity.l, fs.pity.e, fs.pity.r = F.LEG_HARD - 40, 0, 0
      local deal = T:FaireDraw(100)
      ck(f.mode == "grid" and f.used == 100, "Deal everything lays 100 small cards")
      local legs, epics = 0, 0
      for _, x in ipairs(deal) do if x.r == 5 then legs = legs + 1 elseif x.r == 4 then epics = epics + 1 end end
      -- (1.9.1) at night the best card waits at the top for the last moment; every other Legendary gets its own flip
      local bestLeg = f.bestCard and f.bestCard.item.r == 5 and 1 or 0
      ck(legs >= 1 and #f.legs == legs - bestLeg, "every Legendary waits for its own flip: " .. legs .. " " .. #f.legs .. " " .. bestLeg)
      -- the wave goes along the diagonals; a Legendary stays face down in gold until the wave is over
      local prevDiag, diagOk, legUp, sawPause, waveT = 0, true, false, false, 0
      local seenUp = {}
      for _ = 1, 3000 do
        f.scripts.OnUpdate(f, 0.01)
        if f.ph == "wave" then
          waveT = waveT + 0.01
          if f.pause > 0 then sawPause = true end
          for i = 1, f.used do
            local c = f.cards[i]
            if c.faceUp and not seenUp[i] then
              seenUp[i] = true
              if c.item.r == 5 then legUp = true end
              local d = c.row + c.col
              if d < prevDiag then diagOk = false end
              prevDiag = math.max(prevDiag, d)
            end
          end
          for _, i in ipairs(f.legs) do if not f.cards[i].glow.shown then legUp = true end end
        end
        if f.done then break end
      end
      ck(diagOk, "the wave turns the cards along the diagonals")
      ck(not legUp, "Legendaries stay face down and glowing during the wave")
      ck(epics == 0 or sawPause, "the wave pauses on an Epic")
      local waveNoPause = 99 * TM.wave + TM.tileFlip
      ck(waveT >= waveNoPause - 0.05 and waveT <= waveNoPause + epics * TM.epicPause + 0.2, "the wave's length: " .. waveT)
      ck(f.done, "Deal everything ends")
      for i = 1, f.used do ck(f.cards[i].faceUp, "grid card " .. i .. " face up") end
      ck(not f.hero.shown and f.dimA == 0, "the big card is put away after the Legendaries")
      ck(f.summary:GetText():find("100 cards:", 1, true) and f.summary:GetText():find("Legendar", 1, true), "the grid summary: " .. tostring(f.summary:GetText()))

      -- quick reveals: everything at once, a 1 second glow for a Legendary
      T.db.ui.chestAnim = false
      force(5)
      T:FaireDraw(100)
      local q = playOut(f)
      ck(f.done and q >= TM.quickLeg and q <= TM.quickLeg + TM.quickFlip + 0.3, "quick Deal everything: " .. q)
      force(5)
      T:FaireDraw(1)
      q = playOut(f)
      ck(f.done and q >= TM.quickLeg and q <= TM.quickLeg + TM.flip + TM.land + 0.2, "quick single Legendary keeps a 1 s glow: " .. q)
      T.db.ui.chestAnim = true

      -- ---------------------------------------------------------------- Sayge's Reading
      local rd = T:FaireReading()
      ck(f.mode == "reading" and f.ph == "pick", "the Reading waits for a pick")
      for j = 1, 3 do ck(not f.cards[j].glow.shown and not f.cards[j].item, "no tell before the pick, card " .. j) end
      f:Click(); step(f, 20)
      ck(f.ph == "pick", "a click on the table doesn't pick")
      f.cards[3].scripts.OnMouseUp(f.cards[3])
      ck(f.cards[3].item == f.items[1] and f.cards[3].item.res == rd[1], "the picked card is yours")
      ck(f.cards[1].item.seen and f.cards[2].item.seen, "the other two are what Sayge also saw")
      playOut(f)
      ck(f.done and f.cards[1].faceUp and f.cards[2].faceUp and f.cards[3].faceUp, "all three turned over")
      ck(f.also[1].shown and f.also[2].shown, "Sayge also saw, over the other two")
      ck(f.summary:GetText():find("Yours:", 1, true), "the Reading's summary: " .. tostring(f.summary:GetText()))
      -- skipped before a pick (the Faire closes, or a new deal comes): the middle card is yours, all turn over
      fs.readingDay = ""
      rd = T:FaireReading()
      ck(f.mode == "reading" and f.ph == "pick", "a second Reading waits for a pick")
      T:FaireRevealSkip()
      ck(f.done and f.pick == 2 and f.cards[2].item == f.items[1] and f.cards[2].item.res == rd[1], "skipped before a pick: the middle card is yours")
      ck(f.cards[1].faceUp and f.cards[2].faceUp and f.cards[3].faceUp and f.cards[1].item.seen and f.cards[3].item.seen, "skipped before a pick: all three face up")
      ck(f.also[1].shown and f.also[2].shown and f.summary:GetText():find("Yours:", 1, true), "skipped before a pick: the summary and Sayge also saw")

      -- ---------------------------------------------------------------- a Deck Box is a single reveal
      T:FaireAddDeckBox(1)
      T:FaireOpenDeckBox()
      ck(f.mode == "single" and f.title:GetText() == "A Darkmoon Deck Box" and f.items[1].r >= 4, "a Deck Box: one Epic or better card")
      f:SkipToEnd()
      return table.concat(fails, "\n")
    ''')
    if r:
        fails.extend(r.split("\n"))

    # ---------------------------------------------------------------- the Haul, pooled frames, garbage
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % ((seed * 7 + 3) % 2147483647))
    r = lua.execute(PRELUDE + r'''
      -- a few raid hoards that always hold a Legendary: one Haul card each, the best to the loot box
      local legChance = T.CHEST_BY_KEY.raid.legendary
      T.CHEST_BY_KEY.raid.legendary = 1
      T.db.classData.MAGE.level = 60
      T:AddChests("raid", 3, "MAGE")
      _sounds = {}
      T:OpenAllChests("raid")
      T.CHEST_BY_KEY.raid.legendary = legChance
      local f = T.FaireRevealFrame
      ck(f and f.shown and f.mode == "haul" and f.extra == 3, "Open all plays the Haul")
      ck(#f.items >= 3 and f.used == #f.items, "every find gets a card")
      ck(#_sounds == 0, "the batch itself is quiet; the Haul plays the sounds: " .. table.concat(_sounds, ","))
      for i = 1, f.used do ck(f.cards[i].back.tex ~= nil and f.cards[i].item.chestIcon, "a Haul card shows its chest face down") end
      local d = playOut(f)
      ck(f.done and d < 12, "the Haul ends: " .. d)
      ck(_sounds[#_sounds] == "legendary", "a Haul with a Legendary ends on its sound: " .. table.concat(_sounds, ","))
      ck(f.summary:GetText():find("Opened 3 chests", 1, true), "the Haul's summary: " .. tostring(f.summary:GetText()))
      -- (1.9.3) no hint line under the summary: the Collect button sat on it
      ck((f.odds:GetText() or "") == "", "no hint line under the Haul's summary: " .. tostring(f.odds:GetText()))
      f:Hide(); f.scripts.OnHide(f)
      local lr = TapCatForeverLootReveal
      ck(lr and lr.shown and lr.item == f.bestItem.thing, "the best find waits in the loot box")
      lr:Hide()

      -- over 100 finds: the best 100 get cards and the jars count the rest
      -- (the layout is recorded: the summary lines wrap inside the panel, the jars sit clear of the table)
      local panelW, jarY = 0, {}
      f.SetSize = function(s, w, h) panelW = w end
      for _, fsx in ipairs({ f.summary, f.odds, f.line }) do fsx.SetWidth = function(s, w) s.w = w end end
      for _, j in ipairs(f.jars) do j.SetPoint = function(s, a, rel, b, x, y) jarY[s] = y end end
      T:TestBoost("fairehaul")
      local n0 = T:ChestCount()
      T:OpenAllChests()
      ck(f.mode == "haul" and f.used == 100 and #f.items > 100, "the Haul lays the best 100")
      local inJars, best, minTile = 0, 0, 5
      for _, j in ipairs(f.jars) do inJars = inJars + j.total end
      ck(inJars == #f.items - 100, "the jars hold the rest: " .. inJars .. " of " .. #f.items)
      for _, it in ipairs(f.items) do best = math.max(best, it.r) end
      for i = 1, 100 do minTile = math.min(minTile, f.cards[i].item.r) end
      for r = minTile + 1, 5 do ck(f.jars[r].total == 0, "nothing better than the table's worst card is in a jar: " .. r) end
      ck(f.extra == n0, "the Haul counts the chests opened: " .. tostring(f.extra) .. " " .. n0)
      playOut(f, 4000)
      ck(f.done, "a big Haul ends")
      for r, j in ipairs(f.jars) do if j.total > 0 then ck(j.shown == j.total and j.count:GetText() == "+" .. j.total, "jar " .. r .. " counted up") end end
      ck(f.summary:GetText():find("The jars count what didn't fit on the table.", 1, true) and (f.odds:GetText() or "") == "",
         "a big Haul's jars note joins the summary: " .. tostring(f.summary:GetText()))
      ck(panelW >= 400 and f.summary.w and f.summary.w <= panelW - 30 and f.odds.w == f.summary.w and f.line.w <= panelW - 30,
         string.format("the summary lines wrap inside the panel: %s, %s, %s in %s", tostring(f.summary.w), tostring(f.odds.w), tostring(f.line.w), panelW))
      for r, j in ipairs(f.jars) do if j.total > 0 then ck(jarY[j] and jarY[j] <= -12, "jar " .. r .. " sits clear of the table's last row: " .. tostring(jarY[j])) end end
      f:Hide(); f.scripts.OnHide(f)
      TapCatForeverLootReveal:Hide()

      -- without the reveal the loot box lists everything, as before
      local play = T.PlayFaireReveal
      T.PlayFaireReveal = nil
      T:AddChests("strong", 2, "MAGE")
      T:OpenAllChests("strong")
      T.PlayFaireReveal = play
      ck(TapCatForeverLootReveal.shown, "without the Haul, Open all fills the loot box")
      TapCatForeverLootReveal:Hide()

      -- pooled: once made, playing every kind of reveal makes no new frames, textures or text
      local function all()
        fs.pity.l = F.LEG_HARD - 1; T:FaireDraw(1); playOut(f); f:Hide(); f.scripts.OnHide(f)
        fs.pity.e = F.EPIC_HARD - 1; T:FaireDraw(5); playOut(f)
        fs.pity.l = F.LEG_HARD - 30; T:FaireDraw(100); playOut(f, 4000)
        fs.readingDay = ""; T:FaireReading(); f:Pick(2); playOut(f)
        T:AddChests("strong", 120, "MAGE"); T:OpenAllChests("strong"); playOut(f, 4000); f:Hide(); f.scripts.OnHide(f)
        if TapCatForeverLootReveal then TapCatForeverLootReveal:Hide() end
        -- (a milestone title floats over the cat from the cat's own pool, which takes its text and hearts
        -- back in the cat's OnUpdate: in the game the cat keeps ticking, so it ticks here too)
        if T.cat and T.cat.OnUpdate then T.cat:OnUpdate(5) end
      end
      -- (an item picture makes its cat layers the first time it shows a skin, fur or pattern and keeps them
      -- after that: whether the big card or the loot box first shows one on the first or the second round
      -- depends on the seed, so both pictures are shown a cat once before counting)
      local catLook
      for _, it in pairs(T.ITEMS) do if it.slot == "skin" then catLook = it; break end end
      ck(catLook, "found a skin to warm the pictures with")
      local lootBox = T.lootReveal or T:CreateLootReveal()
      for _, pic in ipairs({ f.pic, lootBox.pic }) do
        if catLook and pic.SetItem then pic:SetItem(catLook, false); ck(pic.catTex, "the picture drew the cat") end
      end
      f.pic:Hide(); lootBox:Hide()
      all()
      local made = #_frames
      all()
      ck(#_frames == made, "the reveal reuses its pool: " .. made .. " then " .. #_frames)

      -- no garbage each frame: the hold, the wave and a finished table
      T.db.ui.sound = false
      T.PlaySound = origSound
      -- (the test mock's SetTexture takes "..." and Lua 5.1 makes an arg table for each call: the game's
      -- own SetTexture doesn't, so the mock's is swapped for a plain one while measuring)
      local methods
      local idx = getmetatable(f.cards[1]).__index
      for u = 1, 20 do
        local name, val = debug.getupvalue(idx, u)
        if name == "methods" then methods = val end
      end
      local mockTex = methods and methods.SetTexture
      if methods then methods.SetTexture = function(self, path) self.tex = path end end
      -- (a full collect also shrinks Lua's own call stack, and the next deep call (an Epic's burst) grows
      -- it back, which counts as memory but is not garbage: a deep call after each collect keeps it grown)
      local function deep(n) local a, b, c, d, e, g, h, i, j, l, m, o, p, q, r = 1; if n > 0 then return deep(n - 1) + a end return 0 end
      local function settle() collectgarbage("collect"); collectgarbage("stop"); deep(40) end
      collectgarbage("collect")
      fs.pity.l = F.LEG_HARD - 1
      T:FaireDraw(1)
      for _ = 1, 60 do f.scripts.OnUpdate(f, 0.02) end   -- into the tell
      settle()
      local k0 = collectgarbage("count")
      for _ = 1, 50 do f.scripts.OnUpdate(f, 0.02) end
      local holdKB = collectgarbage("count") - k0
      collectgarbage("restart")
      fs.pity.l, fs.pity.e, fs.pity.r = 0, 0, 0
      T:FaireDraw(100)
      for _ = 1, 30 do f.scripts.OnUpdate(f, 0.02) end
      settle()
      k0 = collectgarbage("count")
      for _ = 1, 50 do f.scripts.OnUpdate(f, 0.02) end
      local waveKB = collectgarbage("count") - k0
      collectgarbage("restart")
      f:SkipToEnd()
      settle()
      k0 = collectgarbage("count")
      for _ = 1, 200 do f.scripts.OnUpdate(f, 0.02) end
      local idleKB = collectgarbage("count") - k0
      collectgarbage("restart")
      if methods then methods.SetTexture = mockTex end
      ck(methods ~= nil, "found the mock's methods")
      ck(holdKB < 0.5 and waveKB < 0.5 and idleKB < 0.5, string.format("no garbage each frame: hold %.2f KB, wave %.2f KB, done %.2f KB", holdKB, waveKB, idleKB))
      _garbage = string.format("%.2f/%.2f/%.2f KB", holdKB, waveKB, idleKB)
      return table.concat(fails, "\n")
    ''')
    if r:
        fails.extend(r.split("\n"))
    garbage = lua.eval("_garbage")

    # files: the text rules, the load order and the Casino's shared burst
    src = open(os.path.join(ROOT, "FaireReveal.lua"), encoding="utf-8").read()
    ck("!" not in src.replace("~=", "") and "—" not in src, "FaireReveal.lua: no exclamation marks or em dashes")
    casino = open(os.path.join(ROOT, "UI_Casino.lua"), encoding="utf-8").read()
    ck("TCF.FaireBurst(parent)" in casino and "function B:Emit" not in casino, "the Casino uses the shared burst helper")
    toc = open(os.path.join(ROOT, "TapCatForever.toc")).read().split()
    ck(toc.index("UI_FaireBounties.lua") < toc.index("FaireReveal.lua") < toc.index("UI_Casino.lua"),
       "FaireReveal.lua loads after the Faire and before the Casino")
    for name in ("card_back", "card_trim", "card_face", "card_frame", "card_glow", "shimmer", "tag", "jar", "jar_fill"):
        path = os.path.join(ROOT, "Art", "faire", name + ".tga")
        ck(os.path.exists(path), "art: " + name)
        if os.path.exists(path):
            with open(path, "rb") as fh:
                head = fh.read(18)
            w, h = head[12] | (head[13] << 8), head[14] | (head[15] << 8)
            ck(w & (w - 1) == 0 and h & (h - 1) == 0, "%s is a power of two: %dx%d" % (name, w, h))

    assert not fails, "faire reveal section:\n  " + "\n  ".join(fails)
    print("faire reveal section (single with the honest tell and a Legendary's hold, Spread best last, the grid's wave,"
          " the Reading, quick reveals, skip, the Haul with jars and the loot box, pooled frames, garbage %s): all checks passed" % garbage)

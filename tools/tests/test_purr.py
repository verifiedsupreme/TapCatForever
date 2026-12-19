# 1.6.6 Happy Purrs: pet your cat 100 times in a row (pauses up to TCF.PURR.GAP seconds) and it purrs,
# +5% XP for an hour; while it purrs, 50 pets in a row start the hour again. Each class's cat purrs on its
# own. Pet effects (slot "pet": what floats up when you pet, hearts until you pick another) unlock with
# Happy Purrs on more days and more days in a row. Small indicators only: a heart by the XP bar while it
# purrs, a heart by the class name in the window (grey until then), a one-time hint over the picture.

def check(seed, load_addon):
    lua = load_addon()
    r = lua.execute(r'''
      local T = TapCatForever
      local P = T.PURR
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local clockT = os.time({ year = 2026, month = 11, day = 2, hour = 12 })
      time = function() return clockT end
      local function pets(n, gap) for _ = 1, n do _clock = _clock + (gap or 0.3); T:PurrPet() end end
      T.PurrTest.reset()
      T:SetClass("MAGE")
      ck(not T:PurrActive() and T:PurrMult() == 1, "no purring to start")
      pets(99)
      ck(not T:PurrActive() and select(1, T:PurrStreak()) == 99, "99 pets: not yet, the count shows 99")
      _clock = _clock + P.GAP + 1
      ck(select(1, T:PurrStreak()) == 0, "a long pause starts the count again")
      pets(99)
      ck(not T:PurrActive(), "99 after the pause: not yet")
      pets(1)
      ck(T:PurrActive() and math.abs(T:PurrMult() - 1.05) < 1e-9 and T:PurrLeft() == 3600, "100 in a row: purring for an hour, +5% XP")
      -- XP from taps and the cat's other XP
      local cd = T:CD("MAGE"); cd.level = 10; cd.xp = 0
      T:AddClassXP("MAGE", 100)
      ck(math.abs(cd.xp - 105) < 1e-6, "the purring cat gets 5% more XP: " .. cd.xp)
      local wcd = T:CD("WARRIOR"); wcd.level = 10; wcd.xp = 0
      T:AddClassXP("WARRIOR", 100)
      ck(wcd.xp == 100 and not T:PurrActive("WARRIOR"), "another cat doesn't purr: no bonus")
      -- refresh with 50 while it purrs
      clockT = clockT + 1800
      ck(T:PurrLeft() == 1800, "half an hour left")
      pets(49)
      ck(T:PurrLeft() == 1800, "49 pets don't refresh it")
      pets(1)
      ck(T:PurrLeft() == 3600, "50 in a row while purring: the hour starts again")
      clockT = clockT + 3601
      ck(not T:PurrActive() and T:PurrMult() == 1, "after the hour it stops")
      -- days and unlocks
      local rr = T.PurrRecord(T)
      ck(rr.days == 1 and rr.run == 1, "one day counted (the refresh on the same day counts once): " .. tostring(rr.days) .. " " .. tostring(rr.run))
      ck(T.db.owned.pet_paw, "the first Happy Purrs unlocks Paw Prints")
      ck(not T.db.owned.pet_note and not T.db.owned.pet_star, "not the later ones yet")
      clockT = clockT + 86400; pets(100)
      clockT = clockT + 86400; pets(100)
      ck(rr.days == 3 and rr.run == 3 and rr.best == 3, "three days in a row: " .. rr.days .. " " .. rr.run)
      ck(T.db.owned.pet_note and T.db.owned.pet_star, "3 days: Purr Notes, 3 in a row: Little Stars")
      clockT = clockT + 2 * 86400; pets(100)
      ck(rr.days == 4 and rr.run == 1 and rr.best == 3, "a day missed starts the run again, the best is kept")
      -- the warrior has its own record and its own unlocks
      T:SetClass("WARRIOR")
      ck(not T.db.owned.pet_paw and not T:PurrActive(), "the Warrior's cat has its own pet effects and purr")
      T:SetClass("MAGE")
      -- the pet effect replaces the hearts
      T:Equip(T.ITEMS.pet_star)
      local look = T:GetAppearance()
      ck(look.pet == T.ITEMS.pet_star, "the pet effect is part of the look")
      local cat = T.cat
      cat:ApplyAppearance(look)
      cat:Pet()
      local used
      for _, o in ipairs(cat.pool.tex) do if o.inUse and o.tex and o.tex:find("t_star", 1, true) then used = true end end
      ck(used, "petting shows Little Stars")
      T:Unequip("pet")
      cat:ApplyAppearance(T:GetAppearance())
      for _, o in ipairs(cat.pool.tex) do o.inUse = false end
      cat:Pet()
      local hearts = true
      for _, o in ipairs(cat.pool.tex) do if o.inUse and o.tex and not o.tex:find("ui_heart", 1, true) then hearts = false end end
      ck(hearts, "with none picked: hearts")
      -- the slot and the how-to-get line
      ck(T.SLOT_BY_KEY.pet and T.SLOT_BY_KEY.pet.look, "a Pet Effect slot")
      ck(T:PurrUnlockLine(T.ITEMS.pet_rainbow):find("30 days in a row", 1, true), "how to get Rainbow Hearts")
      -- 1.6.7: every pet effect has its sprite, an unlock rule, and the full-colour ones aren't tinted
      local rules = {}
      for _, u in ipairs(T.PURR_UNLOCKS) do rules[u.id] = u end
      local npet = 0
      for _, it in ipairs(T.ITEM_LIST) do
        if it.slot == "pet" and it.source ~= "guild" and it.source ~= "faire" then   -- (1.7.17) guild ones come from the Quartermaster, (1.8.0) Faire ones from Professor Paleo
          npet = npet + 1
          ck(rules[it.id], "unlock rule for " .. it.id)
        end
      end
      ck(npet >= 27, "27 pet effects: " .. npet)
      ck(T.ITEMS.pet_fireball and T.ITEMS.pet_fireball.c1[1] == 1 and T.ITEMS.pet_fireball.c1[3] == 1, "full-colour sprites keep their colours")
      ck(T.db.owned.pet_yarn, "a second day with Happy Purrs: Yarn Balls")
      -- the small indicators
      local hud = T.hud
      clockT = clockT + 86400; pets(100)
      hud:Refresh()
      ck(hud.purr:IsShown(), "a heart by the XP bar while it purrs")
      clockT = clockT + 4000; hud:Refresh()
      ck(not hud.purr:IsShown(), "gone when it stops")
      T.db.purrHintSeen = nil
      T:ToggleWindow()
      local win = T.window
      ck(win.purrHint:IsShown(), "the first time the window opens: the hint over the picture")
      -- (1.9.1) the hint keeps clear of what the cat holds and wears: while it shows, a staff held up or a
      -- tall hat is drawn smaller so its top stays under the hint's last line; after it fades, full size again
      do
        local pv, hint = win.preview, win.purrHint
        local best, bestK
        for _, it in pairs(T.ITEMS) do
          if it.slot == "main" or it.slot == "head" then
            pv:ApplyAppearance({ fur = T.ITEMS.fur_ginger, [it.slot] = it })
            local k = pv:Reach(false, true) / pv.size
            if not bestK or k > bestK then best, bestK = it, k end
          end
        end
        ck(best and bestK > 0, "some piece reaches over the cat's square")
        pv:ApplyAppearance({ fur = T.ITEMS.fur_ginger, [best.slot] = best })
        local h = tonumber((hint:GetStringHeight())) or 0
        if h <= 0 then h = 26 end
        local function topOf() return (252 - pv.size) / 2 + 2 + (pv.noteDown or 0) - pv:Reach(false, true) end
        local top = topOf()   -- the drawing's top, down from the stage's top
        ck((pv.noteDown or 0) > 0, "it first moves down into the room at the stage's foot: " .. tostring(pv.noteDown))
        local _, _, _, rB = pv:Reach(false, true)
        ck((252 - pv.size) / 2 - 2 - (pv.noteDown or 0) - math.max(0, rB) >= 4 - 0.5, "its feet stay inside the stage")
        ck(top >= 12 + h + 3 - 0.5 or pv.size <= 120, "the Psst hint clears " .. best.name .. ": its top " .. top .. " px down, the hint ends at " .. (12 + h))
        ck(pv.size < 200, "the cat is drawn smaller under the hint: " .. pv.size)
        ck(top <= 12 + h + 3 + 2 or pv.size <= 120, "only as much smaller as the hint needs: its top " .. top .. " px down, the hint ends at " .. (12 + h))
        local under = pv.size
        -- a bare cat stops well under the hint: it keeps its size
        pv:ApplyAppearance({ fur = T.ITEMS.fur_ginger })
        ck(pv.size == 200 and (pv.noteDown or 0) == 0, "a bare cat keeps its size and place under the hint: " .. pv.size)
        -- as the hint fades the cat eases back, not in one jump
        pv:ApplyAppearance({ fur = T.ITEMS.fur_ginger, [best.slot] = best })
        hint.t = 5.9; hint.driver.scripts.OnUpdate(hint.driver, 0.1)
        ck(hint:IsShown() and pv.size > under and pv.size < 200, "half way through the fade the cat is half way back: " .. under .. " -> " .. pv.size)
        hint.t = 7.5; hint.driver.scripts.OnUpdate(hint.driver, 0.1)
        ck(not hint:IsShown(), "the hint fades by itself")
        local fitted = pv.size
        pv:ApplyAppearance({ fur = T.ITEMS.fur_ginger, [best.slot] = best })
        ck(fitted == pv.size and fitted > 120 and pv.noteDown == 0, "after the hint the cat takes its usual size and place again: " .. fitted)
        pv:ApplyAppearance({ fur = T.ITEMS.fur_ginger })
        hint:Show()
      end
      win:Hide(); win:Show()
      ck(T.db.purrHintSeen, "only once")
      win.purrButton.SetAlpha = function(f, a) f._alpha = a end
      win:RefreshPurr()
      ck((win.purrButton._alpha or 1) < 1, "the window's heart is grey while the cat doesn't purr")
      local n0 = T.db.stats.pets
      win.petPicture.scripts.OnClick(win.petPicture)
      ck(T.db.stats.pets == n0 + 1 and select(1, T:PurrStreak()) == 1, "the window's picture can be petted")
      -- the tooltip words
      local lines = {}
      local tt = { AddLine = function(_, s) lines[#lines + 1] = s end }
      T:PurrTooltip(tt, true)
      local all = table.concat(lines, " ")
      ck(all:find("100 times in a row", 1, true) and not all:find("!", 1, true), "tooltip: " .. all)
      return table.concat(fails, "; ")
    ''')
    if r:
        raise AssertionError("happy purrs: " + r)
    print("happy purrs section (100 pets in a row, pauses, +5% XP for an hour, 50 to refresh, per cat, days and runs unlock pet effects, the effect replaces the hearts, small indicators, one hint): all checks passed")

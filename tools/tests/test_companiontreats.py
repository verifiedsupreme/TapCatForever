# 1.7.17 Companion Treats and Fondness (CompanionTreats.lua, UI_CompanionTreats.lua): companions eat the
# fish and dishes your cats make (and Mr. Pinchy). Fondness is the account's, for each companion, and fills
# 10 hearts on a rising curve (60,000 in all): a name tag at 2, a Stroll trick at 4, a happy glow at 6, a
# daily present at 8 (3 a day for the whole account), Best Friends at 10. A hidden favourite treat and the
# Catnip Elixir (a new Herbalism potion) each double fondness. Companion Beds cost TapCoins (25,000, 60,000,
# 100,000) and need Companion Stroll. Two account achievements count Best Friends. Older saves load as they are.
import os, re

def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local db = T.db
      local day = "20261204"
      date = function(f, t) if f == "%Y%m%d" and not t then return day end return os.date(f, t) end
      T:SetClass("MAGE")
      local ps = T:ProfState()

      -- an older save: companions without any fondness data
      db.companions = { owned = { orange = 1 }, v175 = true }
      ck(T:CompanionFondness("orange") == 0 and T:CompanionHearts("orange") == 0, "an old save starts at 0 fondness")
      ck(T:CompanionBestFriends() == 0 and T:GetStat("companionBestFriends") == 0, "no Best Friends yet")
      db.companions = nil

      -- treats: fish 1 to 10, dishes 5 to 50, the Feast 200, Mr. Pinchy 1,000; no boots
      local TB = T.TREAT_BY_KEY
      ck(TB.smallfish.fond == 1 and TB.whitescale.fond == 10 and TB.eel.fond == 9, "fish 1 to 10")
      ck(TB.d_wolf.fond == 5 and TB.d_mightfish.fond == 50 and TB.d_soup.fond >= 30 and TB.d_soup.fond <= 45, "dishes 5 to 50")
      ck(TB.d_feast.fond == 200 and TB.pinchy.fond == 1000 and TB.boot == nil, "Feast 200, Mr. Pinchy 1,000, no boots")
      ck(#T.TREATS == 33, "33 treats (with the 1.9.0 salted dishes and the 1.9.1 hand catches and dishes): " .. #T.TREATS)
      -- (1.9.1) the hand-only catches; the trophy fish are rare; nobody's favourite changed
      ck(TB.tastyfish.fond == 12 and TB.deviate.fond == 15 and TB.wintersquid.fond == 25 and TB.ironjaw.fond == 300 and TB.crafty.fond == 300, "the 1.9.1 fish treats")
      ck(TB.ironjaw.rare and TB.crafty.rare and not TB.deviate.rare, "Old Ironjaw and Old Crafty ask before feeding")
      ck(TB.d_deviate and TB.d_squid and TB.d_deviate.fond >= 5 and TB.d_squid.fond <= 50, "the two new dishes are treats")
      for _, k in ipairs({ "orange", "calico", "tabby", "black", "spectral", "lion", "bombay", "darkmoon", "frostsaber", "nightsaber" }) do
        local fav = T.CompanionFavourite(k)
        ck(fav ~= "tastyfish" and fav ~= "deviate" and fav ~= "wintersquid" and fav ~= "ironjaw" and fav ~= "crafty" and fav ~= "d_deviate" and fav ~= "d_squid", "no 1.9.1 favourite for " .. k)
      end
      for _, t in ipairs(T.TREATS) do ck(T.MAT_BY_KEY[t.key], "a treat is a real material: " .. t.key) end
      -- the hearts: rising, 60,000 for all ten
      local H, last, lastStep = T.FONDNESS_HEARTS, 0, 0
      ck(#H == 10 and T.FONDNESS_MAX == 60000, "10 hearts, 60,000")
      for i, v in ipairs(H) do ck(v - last >= lastStep, "each heart takes more: " .. i); lastStep = v - last; last = v end
      ck(T.FondnessHearts(0) == 0 and T.FondnessHearts(499) == 0 and T.FondnessHearts(500) == 1 and T.FondnessHearts(60000) == 10, "hearts by fondness")
      -- favourites: one each, a fish or a dish, the Siamese loves Nightfin Soup
      ck(T.CompanionFavourite("siamese") == "d_soup", "the Siamese loves Nightfin Soup")
      for _, c in ipairs(T.COMPANIONS) do
        local f = T.CompanionFavourite(c.key)
        ck(f and TB[f] and f ~= "pinchy" and f ~= "d_feast", "a favourite for " .. c.key)
      end

      -- no companion: nothing to feed
      db.coins = 10000000
      ps.mats.smallfish, ps.mats.longjaw, ps.mats.boot, ps.mats.pinchy = 100, 50, 3, 200
      local ok, why = T:FeedCompanion("longjaw", 1)
      ck(not ok and why:find("Choose a companion", 1, true), "no companion with the cat: " .. tostring(why))
      ck(T:BuyCompanion("silver"), "bought the Silver Tabby")
      ok, why = T:FeedCompanion("boot", 1)
      ck(not ok and why:find("boots", 1, true) and ps.mats.boot == 3, "cats don't eat boots")
      ok, why = T:FeedCompanion("copper", 1)
      ck(not ok, "ore isn't a treat")
      -- Silver Tabby's favourite is the Longjaw: double, and found
      local chat0 = #_notes
      ok = T:FeedCompanion("smallfish", 10)
      ck(ok and T:CompanionFondness("silver") == 10 and ps.mats.smallfish == 90, "10 smallfish: 10 fondness")
      ck(not T:CompanionFavouriteKnown("silver"), "favourite not found yet")
      ok = T:FeedCompanion("longjaw", 5)
      ck(ok and T:CompanionFondness("silver") == 30 and ps.mats.longjaw == 45, "5 longjaw, the favourite: 2 x 2 x 5 = 20 more")
      ck(T:CompanionFavouriteKnown("silver") and select(1, T:CompanionFavouritesFound()) == 1, "favourite found")
      local told = false
      for i = chat0 + 1, #_notes do if _notes[i]:find("loves", 1, true) then told = true end end
      ck(told, "told in chat that it loves it")
      -- Mr. Pinchy: big fondness; never more than the last heart needs
      ok = T:FeedCompanion("pinchy", 1e9)
      ck(ok and T:CompanionFondness("silver") == 60000 and T:CompanionHearts("silver") == 10, "filled to Best Friends")
      ck(ps.mats.pinchy == 200 - 60, "only the Pinchies it needed: " .. ps.mats.pinchy)
      ok, why = T:FeedCompanion("pinchy", 1)
      ck(not ok and ps.mats.pinchy == 140, "a Best Friend needs no more treats")
      ck(db.achievements.comp_bff1 and not db.achievements.comp_bff5, "Best of Friends earned, not Cat Whisperer yet")

      -- fondness is the account's: another cat feeds the same companion
      ck(T:BuyCompanion("orange"), "bought the Orange Tabby")
      T:SetClass("WARRIOR")
      local wps = T:ProfState()
      ck(T:Companion() == nil, "the Warrior has no companion yet")
      T:SetCompanion("orange")
      wps.mats.d_feast = 5
      ok = T:FeedCompanion("d_feast", 2)
      ck(ok and T:CompanionFondness("orange") == 400 and wps.mats.d_feast == 3, "the Warrior's Feasts: 400 fondness")
      T:SetClass("MAGE"); T:SetCompanion("orange")
      ck(T:CompanionFondness("orange") == 400, "the Mage sees the same fondness")

      -- name tags at 2 hearts, plain text only
      ok = T:SetCompanionTag("orange", "Marmalade")
      ck(not ok, "no name tag at 0 hearts")
      ps.mats.d_feast = 10
      T:FeedCompanion("d_feast", 6)        -- 400 + 1200 = 1600: 2 hearts
      ck(T:CompanionHearts("orange") == 2, "2 hearts: " .. T:CompanionHearts("orange"))
      ok = T:SetCompanionTag("orange", "  |cffff0000Marmalade|r  the   Great and Very Long Named ")
      local tag = T:CompanionTag("orange")
      ck(ok and not tag:find("|", 1, true) and tag:find("^Marmalade the Great") and #tag <= T.COMPANION_TAG_LEN, "a clean name tag: " .. tag)
      T:SetCompanionTag("orange", "")
      ck(T:CompanionTag("orange") == "Orange Tabby", "an empty tag gives its own name back")
      -- the limit counts letters, as the name box does: a name in another alphabet is never cut short
      local function letters(x) local n = 0; for _ in x:gmatch("[\1-\127\192-\255][\128-\191]*") do n = n + 1 end return n end
      local zh = string.rep("\208\150", 13)                 -- 13 x Cyrillic Zhe, 26 bytes
      ck(T.CleanCompanionTag(zh) == zh, "13 Cyrillic letters stay 13: " .. letters(T.CleanCompanionTag(zh)))
      ck(letters(T.CleanCompanionTag(string.rep("\208\150", 30))) == 24, "30 Cyrillic letters cut to 24")
      ck(T.CleanCompanionTag("abcdefghijklmnopqrstuvw\195\169xyz") == "abcdefghijklmnopqrstuvw\195\169", "a whole accented letter is kept")
      ck(T.CleanCompanionTag("abc\208") == "abc", "a letter missing its last byte is dropped")
      T:SetCompanionTag("orange", "Marmalade")

      -- Catnip Elixir: a Herbalism potion that doubles fondness
      local cat = T.POTION_BY_KEY.p_catnip
      ck(cat and cat.kind == "fondness" and cat.minutes == 60 and T.MAT_BY_KEY.p_catnip and T.MAT_BY_KEY.p_catnip.value > 0, "the Catnip Elixir")
      local rec
      for _, r in ipairs(T.RECIPES.herbalism) do if r.potion == "p_catnip" then rec = r end end
      ck(rec and rec.teach and rec.mats.wintersbite and rec.mats.ghostshroom and rec.mats.firebloom, "brewed from the herbs that had no use")
      ck(T.PotionEffectText(cat):find("fondness", 1, true), "its text: " .. T.PotionEffectText(cat))
      ps.mats.p_catnip = 1
      ck(T:TreatGain("whitescale", "orange") == 10 and not T:CatnipActive(), "a Whitescale gives 10")
      ck(T:DrinkPotion("p_catnip") and T:CatnipActive() and T:TreatGain("whitescale", "orange") == 20, "with Catnip: 20")
      local buffOn = T:AlchemyState().buff
      local dmgOn, hpOn = T:FoodBuff("dmg"), T:FoodBuff("hp")
      T:AlchemyState().buff = nil
      ck(dmgOn == T:FoodBuff("dmg") and hpOn == T:FoodBuff("hp"), "no combat effect from it")
      T:AlchemyState().buff = buffOn
      ck(T:PotionBuff("dmg") == 1 and T:PotionBuff("hp") == 1, "Catnip is no combat buff")
      T:AlchemyState().buff = nil
      -- what the Treats panel shows: a favourite not found yet doesn't give itself away
      local om = T.CompanionFavourite("calico")
      ck(T:TreatGain(om, "calico") == 2 * TB[om].fond and T:TreatGain(om, "calico", true) == TB[om].fond, "a hidden favourite shows its plain fondness")
      ck(T:TreatGain("longjaw", "silver", true) == 4, "a found favourite shows double")

      -- presents at 8 hearts, once a day each, 3 a day for the account
      ok, why = T:ClaimCompanionGift()
      ck(not ok and why:find("8 hearts", 1, true), "no present at 2 hearts: " .. tostring(why))
      local S = T:CompanionState()
      S.fond.orange = 35000
      local chests0, earned0 = T:ChestCount(), T:FaireState().stats.earned
      local find0, herbs0 = 0, 0
      local function stock()
        local a, b = 0, 0
        for _, f in ipairs(T.RARE_FINDS[T:MainProf()]) do a = a + (ps.mats[f.key] or 0) end
        for _, sd in ipairs(T.SEEDS) do b = b + (ps.mats[sd[1]] or 0) end
        return a, b
      end
      find0, herbs0 = stock()
      ok = T:ClaimCompanionGift()
      local find1, herbs1 = stock()
      -- (1.8.0) Prize Tickets for the Ticket Jar instead of a Cat Treat Pouch, never a pouch in the bag
      local tk = T:FaireState().stats.earned - earned0
      ck(ok and T:ChestCount() == chests0 and ((tk == 3 and (T:FaireState().earnedBy.present or 0) == 3) or find1 == find0 + 1 or herbs1 >= herbs0 + 8),
        "a present: 3 Prize Tickets for the Jar, a rare find or herbs")
      ok, why = T:ClaimCompanionGift()
      ck(not ok and why:find("tomorrow", 1, true), "one present a day from each companion")
      ck(T:CompanionGiftsLeft() == 2, "2 left today")
      -- more friends: the account's cap
      for _, k in ipairs({ "bombay", "siamese", "cornishrex" }) do T:BuyCompanion(k); S.fond[k] = 50000 end
      ck(T:ClaimCompanionGift("bombay") and T:ClaimCompanionGift("siamese"), "two more friends bring presents")
      ok, why = T:ClaimCompanionGift("cornishrex")
      ck(not ok and why:find("most for one day", 1, true) and T:CompanionGiftsLeft() == 0, "3 a day for the whole account")
      day = "20261205"
      ck(T:CompanionGiftsLeft() == 3 and T:ClaimCompanionGift("cornishrex"), "a new day, new presents")
      -- a present never pays TapCoins straight out (the Ticket Jar goes by the server's day, which this
      -- test's moved date doesn't change, so it is emptied here to keep its overflow out of the count)
      local coins0 = db.coins
      for i = 1, 40 do
        day = "2027" .. string.format("%04d", i)
        T:FaireState().jar.n = 0
        T:ClaimCompanionGift("cornishrex")
      end
      ck(db.coins == coins0, "presents hold no TapCoins")
      -- rare finds from presents follow the Workshop's spots: none from spot 7 before it is open
      local top = 0
      for i = 1, T:SpotCount() do if T:SpotUnlocked(T:MainProf(), i) then top = i end end
      local late = 0
      for _, f in ipairs(T.RARE_FINDS[T:MainProf()]) do if f.spot > top then late = late + (ps.mats[f.key] or 0) end end
      ck(late == 0, "no rare finds from spots this cat hasn't opened (open: " .. top .. ")")

      -- tricks at 4 hearts and beds on Companion Stroll
      local orange = T.COMPANION_BY_KEY.orange
      ck(T:CompanionIdlePick(T.COMPANION_BY_KEY.calico, 0.6) == nil, "no trick before 4 hearts")
      local trick, hold = T:CompanionIdlePick(orange, 0.6)
      ck(trick and hold > 1, "a trick at 4 hearts")
      ck(T:CompanionIdlePick(orange, 0.9) == nil and T:CompanionIdlePick(orange, 0.1) == nil, "its usual rest most of the time")
      db.coins = 30000
      ok, why = T:BuyCompanionBed("wicker")
      ck(not ok and why:find("Companion Stroll", 1, true), "beds need Companion Stroll")
      db.coins = 250000 + 25000
      ck(T:BuyCompanionWalk(), "Companion Stroll")
      ok = T:BuyCompanionBed("wicker")
      ck(ok and db.coins == 0 and T:CompanionBed() and T:CompanionBed().key == "wicker", "Wicker Basket: 25,000")
      ck(not T:BuyCompanionBed("silk"), "Silk Cushion: 60,000 needed")
      db.coins = 160000
      ck(T:BuyCompanionBed("silk") and T:BuyCompanionBed("anvil") and db.coins == 0, "Silk Cushion 60,000, Anvil Bed 100,000")
      ck(T:CompanionBed().key == "anvil" and T:SetCompanionBed("wicker") and T:CompanionBed().key == "wicker", "choose a bed")
      ck(T:CompanionIdlePick(orange, 0.2) == T.COMPANION_ANIM.sleep, "with a bed it naps a little more")
      T:SetCompanionBed(nil)
      ck(T:CompanionBed() == nil and T:CompanionIdlePick(orange, 0.2) == nil, "bed put away")
      T:SetCompanionBed("anvil")

      -- the walker: name tag, glow at 6 hearts, bed while napping, a heart pops with a treat
      S.fond.orange = 7000                 -- 4 hearts
      T:CompanionRefresh()
      local w = T.CompanionWalkerFrame()
      ck(w and w:IsShown() and w.comp == orange, "the companion walks")
      _update(0.6)
      local d = w.treatDeco
      ck(d and d.tag:IsShown() and d.tag:GetText() == "Marmalade", "its name tag: " .. tostring(d and d.tag:GetText()))
      ck(d and not d.glow:IsShown(), "no glow at 4 hearts")
      S.fond.orange = 20000
      _update(0.6)
      ck(d.glow:IsShown(), "a happy glow at 6 hearts")
      w.anim = T.COMPANION_ANIM.sleep
      T:CompanionDecorate(w, "BOTTOMRIGHT", -40, 11)
      ck(d.bed:IsShown() and d.bed.tex:find("comp_bed_anvil", 1, true), "napping in its bed")
      w.anim = T.COMPANION_ANIM.walk
      T:CompanionDecorate(w, "BOTTOMRIGHT", -40, 11)
      ck(not d.bed:IsShown(), "no bed while it walks")
      ps.mats.trout = 3
      T:FeedCompanion("trout", 1)
      T:CompanionDecorate(w, "BOTTOMRIGHT", -40, 11)
      ck(d.pop:IsShown(), "a heart pops up with a treat")
      T:SetCompanionTagsShown(false); _update(0.6)
      ck(not d.tag:IsShown(), "name tags can be hidden")
      T:SetCompanionTagsShown(true)

      -- the window: hearts on cards, the Treats panel
      S.fond.orange = 36000                -- 8 hearts
      T:ToggleCompanions()
      local win = T.companionWin
      local p = win.treats
      ck(win:IsShown() and p and p:IsShown(), "the Treats panel opens with the window")
      local cardHearts = false
      for _, cell in ipairs(win.cells) do
        if cell.comp == T.COMPANION_BY_KEY.silver then cardHearts = cell.treatHearts:IsShown() and cell.treatHearts:GetText():find("comp_heart_gold", 1, true) end
      end
      ck(cardHearts, "a gold heart on the Best Friend's card")
      ck(p.name:GetText():find("Orange Tabby", 1, true), "the panel is for the companion with your cat")
      local nHeart = 0
      for _, h in ipairs(p.hearts) do if h.tex:find("comp_heart$") then nHeart = nHeart + 1 end end
      ck(nHeart == 8, "8 hearts filled: " .. nHeart)
      local cellT
      for _, b in ipairs(p.cells) do if b:IsShown() and b.treat and b.treat.key == "smallfish" then cellT = b end end
      ck(cellT, "Brilliant Smallfish among the treats")
      local f0, n0 = T:CompanionFondness("orange"), ps.mats.smallfish
      cellT.scripts.OnClick(cellT)
      ck(T:CompanionFondness("orange") == f0 + 2 and ps.mats.smallfish == n0 - 1, "clicking a treat feeds one (its favourite: 2)")
      _ctrl = true; cellT.scripts.OnClick(cellT); _ctrl = false
      ck((ps.mats.smallfish or 0) == 0, "ctrl-click feeds them all")
      -- Mr. Pinchy is rare: one a click, and only after asking
      local pin0, pinCell = ps.mats.pinchy
      p:Refresh()
      for _, b in ipairs(p.cells) do if b:IsShown() and b.treat and b.treat.key == "pinchy" then pinCell = b end end
      ck(pinCell and T.TREAT_BY_KEY.pinchy.rare and T.TREAT_BY_KEY.d_feast.rare and not T.TREAT_BY_KEY.trout.rare, "Mr. Pinchy and the Feast are rare treats")
      local asked
      StaticPopupDialogs = {}
      StaticPopup_Show = function(name, a, b) asked = { name = name, a = a, b = b }; return asked end
      _ctrl = true; pinCell.scripts.OnClick(pinCell); _ctrl = false
      ck(asked and asked.a == "Mr. Pinchy" and ps.mats.pinchy == pin0, "a ctrl-click on Mr. Pinchy asks first and feeds nothing yet")
      StaticPopupDialogs.TAPCATFOREVER_FEED_RARE.OnAccept(asked, asked.data)
      ck(ps.mats.pinchy == pin0 - 1, "yes feeds just one: " .. ps.mats.pinchy)
      StaticPopupDialogs, StaticPopup_Show = nil, nil
      day = "20280101"; p:Refresh()
      ck(p.gift:IsEnabled() ~= false and p.giftText:GetText():find("waiting", 1, true), "a present waits: " .. tostring(p.giftText:GetText()))
      p.gift.scripts.OnClick(p.gift)
      ck(p.giftText:GetText():find("tomorrow", 1, true), "opened: " .. tostring(p.giftText:GetText()))
      ck(p.beds[3]:GetText():find("in use", 1, true), "the Anvil Bed in use: " .. tostring(p.beds[3]:GetText()))
      p.beds[1].scripts.OnClick(p.beds[1])
      ck(T:CompanionBed().key == "wicker", "a bed button chooses it")
      ck(p.tagShow:GetText() == "Hide name tags", "name tag toggle")
      p.tagBtn.scripts.OnClick(p.tagBtn)
      p.edit:SetText("Sir Pounce")
      p.edit.scripts.OnEnterPressed(p.edit)
      ck(T:CompanionTag("orange") == "Sir Pounce", "renamed from the panel")
      win.treatsBtn.scripts.OnClick(win.treatsBtn)
      ck(not p:IsShown() and T:CompanionState().treatsHidden, "the Treats button hides the panel")
      win.treatsBtn.scripts.OnClick(win.treatsBtn)
      ck(p:IsShown(), "and shows it again")
      -- tooltips run
      local tt = { lines = {} }
      function tt:AddLine(s) self.lines[#self.lines + 1] = s end
      T:CompanionTooltip(tt, orange)
      local fondLine = false
      for _, l in ipairs(tt.lines) do if l:find("Fondness", 1, true) then fondLine = true end end
      ck(fondLine, "the companion tooltip shows fondness")

      -- Cat Whisperer: 5 Best Friends
      local coins1 = db.coins
      for _, k in ipairs({ "orange", "bombay", "siamese", "cornishrex" }) do S.fond[k] = 60000 end
      T:CheckAchievements()
      ck(db.achievements.comp_bff5 and db.coins == coins1 + 5000, "Cat Whisperer: 5 Best Friends, 5,000 TapCoins")
      for _, a in ipairs(T.ACHIEVEMENTS) do
        if a.stat == "companionBestFriends" then ck(a.desc and a.desc ~= "" and not a.desc:find("!", 1, true), "achievement text: " .. a.id) end
      end
      for i = 1, #_notes do
        if _notes[i]:find("!", 1, true) then fails[#fails + 1] = "exclamation mark in chat: " .. _notes[i] end
        if _notes[i]:find("New: a new", 1, true) then fails[#fails + 1] = "awkward unlock line: " .. _notes[i] end
      end
      for h, u in pairs(T.FONDNESS_UNLOCKS) do ck(not u:find(":", 1, true), "an unlock reads well after a colon: " .. u) end
      date = os.date
      return table.concat(fails, "; ")
    ''')
    if r:
        raise AssertionError("companion treats: " + r)
    # plain English in the new files: no exclamation marks or em dashes in player text
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    for fn in ("CompanionTreats.lua", "UI_CompanionTreats.lua"):
        src = open(os.path.join(root, fn), encoding="utf-8").read()
        if "—" in src:
            raise AssertionError("companion treats: an em dash in " + fn)
        for s in re.findall(r'"([^"\n]*)"', src):
            if "!" in s and " " in s:
                raise AssertionError("companion treats: an exclamation mark in %s: %s" % (fn, s))
    for art in ("comp_heart", "comp_heart_gold", "comp_heart_empty", "comp_glow", "comp_bed_wicker", "comp_bed_silk", "comp_bed_anvil"):
        if not os.path.exists(os.path.join(root, "Art", art + ".tga")):
            raise AssertionError("companion treats: missing Art/%s.tga" % art)
    print("companion treats section (treat values, rising hearts, favourites, account-wide fondness, name tags, Catnip Elixir, "
          "presents capped per account, tricks, beds for TapCoins, walker looks, Treats panel, Best Friends achievements): all checks passed")

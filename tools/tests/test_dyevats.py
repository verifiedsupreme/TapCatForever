# 1.7.17 Dye Vats (Dyes.lua, UI_Dyes.lua): dyes brewed in Herbalism's Crafting list from spare herbs,
# Oily Blackmouth, Workshop rare finds and the late spot materials (Prismatic Dye from rare finds and a
# daily material); the three vats bought once per account with TapCoins; applying a dye to a cosmetic
# slot (uses the dyes, a mordant for two-tone jobs), washing it out for free; the dyed look on the cat
# (Core.lua TCF:GetAppearance) and in party messages (y= code, older versions skip it); the rainbow and
# glow animation on the cartoon cat; old saves; and the windows (Dye Vat, Shop button, Appearance button,
# Herbalism's Crafting rows).
def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    res = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local function near(a, b) return math.abs(a - b) < 1e-6 end
      T.db.ui.chat = false
      T.ProfUnlocked = function() return true end
      T:SetClass("MAGE")

      ---------------------------------------------------------------- data
      local codes, keys = {}, {}
      for _, d in ipairs(T.DYES) do
        ck(not codes[d.code] and not keys[d.key], "dye code and key used once: " .. d.key); codes[d.code] = true; keys[d.key] = true
        ck(type(d.icon) == "string" and d.icon:find("^[%w_]+$"), d.key .. " has an icon")
        ck(#d.color == 3 and d.color[1] <= 1 and d.color[2] <= 1 and d.color[3] <= 1, d.key .. " colour")
        ck(T.MAT_BY_KEY[d.key] and T.MAT_BY_KEY[d.key].prof == "herbalism", d.key .. " is a material (Herbs tab)")
        ck(T.MatTab(d.key) == "herbs", d.key .. " shows in the bag's Herbs tab")
        ck(d.makes == ((d.kind == "gem" or d.kind == "prism") and 5 or 10), d.key .. " batch size")
        for m in pairs(d.mats or {}) do ck(T.MAT_BY_KEY[m], d.key .. " uses a known material: " .. m) end
        -- a dye never sells for more than its materials
        local worth = 0
        for m, n in pairs(d.mats or {}) do worth = worth + T.MAT_BY_KEY[m].value * n end
        ck(T.MAT_BY_KEY[d.key].value * d.makes <= worth, d.key .. " sells for less than its materials")
        ck(not T.ITEMS[d.key], d.key .. " is not a cosmetic")
        ck(T:MatSource(d.key):find("Brewed", 1, true), d.key .. " is brewed: " .. tostring(T:MatSource(d.key)))
      end
      ck(#T.DYES >= 20, "at least 20 dyes: " .. #T.DYES)
      for _, k in ipairs({ "firebloom", "wintersbite", "ghostshroom", "blackmouth", "blackdiamond", "starruby", "righteousorb",
                           "obsidian", "silithid", "primalbat", "ironweb", "wartorn" }) do
        ck(T.MatUsedInRecipe(k), k .. " has a use now")
      end
      ck(T.DYE_BY_KEY.dye_prism.special == "rainbow" and T.DYE_BY_KEY.dye_ghost.special == "glow", "special dyes")
      ck(T.DYE_VATS[1].coins == 2500 and T.DYE_VATS[2].coins == 40000 and T.DYE_VATS[3].coins == 150000, "vat prices (1.9.0: 2,500 / 40,000 / 150,000)")

      ---------------------------------------------------------------- recipes: each cat sees its own
      local rec = {}
      for _, r in ipairs(T.RECIPES.herbalism) do
        if r.dye then
          ck(r.prof == "herbalism" and r.skill and r.teach == r.skill, "dye recipe fields: " .. r.dye)
          rec[#rec + 1] = r
        end
      end
      local function visible(key)
        local n = 0
        for _, r in ipairs(rec) do if r.dye == key and T:RecipeItem(r) then n = n + 1 end end
        return n
      end
      ck(visible("dye_red") == 1 and visible("dye_wisp") == 1 and visible("dye_lacquer") == 0 and visible("dye_amber") == 0,
        "a Mage (Tailoring) sees herb dyes and cloth gem dyes, not ore or leather ones")
      ck(visible("dye_prism") == 1, "one Prismatic Dye recipe for a cat without a specialization: " .. visible("dye_prism"))
      T:SetClass("WARRIOR")
      ck(visible("dye_lacquer") == 1 and visible("dye_obsidian") == 1 and visible("dye_wisp") == 0, "a Warrior sees the mining dyes")
      T:SetClass("MAGE")
      local sigMage = T:DyeListSig()
      T:SetClass("WARRIOR"); ck(T:DyeListSig() ~= sigMage, "the Crafting list rebuilds for another cat"); T:SetClass("MAGE")

      ---------------------------------------------------------------- brewing
      local ps = T:ProfState()
      local function recipeFor(key)
        for _, r in ipairs(rec) do if r.dye == key and T:RecipeItem(r) then return r end end
      end
      local red = recipeFor("dye_red")
      ps.skill.herbalism = 100
      ps.mats.firebloom = 900
      ck(T:CraftBlocked(red) == "Needs Herbalism 205.", "red needs skill 205: " .. tostring(T:CraftBlocked(red)))
      ps.skill.herbalism = 205
      ck(T:CraftCount(red) == 2, "two brews of red: " .. T:CraftCount(red))
      ck(T:Craft(red) and ps.mats.dye_red == 10 and ps.mats.firebloom == 500, "a brew: 10 Firebloom Red for 400 Firebloom")
      local said
      local origPrint = T.Print
      T.Print = function(_, m) said = m end
      ck(T:CraftAll(red) == 1 and ps.mats.dye_red == 20 and ps.mats.firebloom == 100, "All: one more brew")
      T.Print = origPrint
      ck(said and said:find("^Brewed 10 Firebloom Red %(1 brew, in your bag's Herbs tab%)"), "All counts the dyes, not the brews: " .. tostring(said))
      -- a late dye costs Trade Gold too
      local silk = recipeFor("dye_silk")
      ps.skill.herbalism = 260
      ps.mats.ironweb = 5000; ps.gold = 1e8
      ck((T:CraftBlocked(silk) or ""):find("Trade Gold", 1, true) and not T:Craft(silk), "Silkweb White needs Trade Gold: " .. tostring(T:CraftBlocked(silk)))
      ps.gold = 6e8
      ck(T:CraftCount(silk) == 2, "Trade Gold limits All: " .. T:CraftCount(silk))
      ck(T:Craft(silk) and near(ps.gold, 3.5e8) and ps.mats.dye_silk == 10 and ps.mats.ironweb == 3000, "Silkweb White uses gold and silk")
      -- a gem dye
      local wisp = recipeFor("dye_wisp")
      ps.mats.essundeath = 1
      ck(T:Craft(wisp) and ps.mats.dye_wisp == 5 and ps.mats.essundeath == 0, "one Essence of Undeath makes 5")
      -- Prismatic Dye: the Prismatic Vat, three rare finds and a daily material
      local prism = recipeFor("dye_prism")
      ps.skill.herbalism = 280
      for m, n in pairs(prism.mats) do ps.mats[m] = n end
      ck((T:CraftBlocked(prism) or ""):find("Prismatic Dye Vat", 1, true), "Prismatic Dye needs the Prismatic Vat")
      T.db.dyeVat = 3
      ck(prism.mats.essundeath == 1 and prism.mats.demonicrune == 1 and prism.mats.righteousorb == 1, "the cloth finds")
      ck(T:Craft(prism) and ps.mats.dye_prism == 5, "brewed Prismatic Dye")
      T.db.dyeVat = nil

      ---------------------------------------------------------------- vats
      T.db.coins = 2000
      ck(not T:BuyDyeVat() and T:DyeVat() == 0, "2,000 TapCoins don't buy the Basic Vat")
      T.db.coins = 100000
      ck(T:BuyDyeVat() and T:DyeVat() == 1 and T.db.coins == 97500, "Basic Vat for 2,500")
      T:SetClass("WARRIOR"); ck(T:DyeVat() == 1, "the vat is for every cat"); T:SetClass("MAGE")

      ---------------------------------------------------------------- applying
      -- a two-part cosmetic hat on the cat
      local hat
      for _, it in ipairs(T.ITEM_LIST) do
        if it.slot == "head" and not it.class and it.c2 and it.source ~= "set" then hat = it; break end
      end
      ck(hat, "a cosmetic hat")
      T.db.owned[hat.id] = 1
      T:Equip(hat)
      local c1 = { hat.c1[1], hat.c1[2], hat.c1[3] }
      ck(T:GetAppearance().head == hat, "the hat, undyed")
      ck(not T:ApplyDye("head", "dye_red", "dye_silk"), "a trim colour needs the Two-Tone Vat")
      ck(not T:ApplyDye("head", "dye_prism"), "a special dye needs the Prismatic Vat")
      ck(not T:ApplyDye("fur", "dye_red"), "the fur can't be dyed")
      ck(not T:ApplyDye("head", "dye_violet"), "no violet dye in the bag")
      ck(T:ApplyDye("head", "dye_red") and ps.mats.dye_red == 19, "dyed red: one dye used")
      local h = T:GetAppearance().head
      local col = T.DYE_BY_KEY.dye_red.color
      ck(h ~= hat and h.id == hat.id and h.dyed and h.dyeBase == hat, "a dyed copy with the same id")
      ck(near(h.c1[1], col[1]) and near(h.c1[2], col[2]) and near(h.c2[1], col[1] * 0.62), "red with a darker red trim")
      ck(near(hat.c1[1], c1[1]) and near(hat.c1[2], c1[2]), "the cosmetic itself is unchanged")
      ck(T:GetAppearance().head == h, "the same dyed copy each time")
      ck(type(T.db.classData.MAGE.dyes.head) == "table" and T.db.classData.MAGE.dyes.head[1] == "dye_red", "saved per cat")
      ck(not T:ApplyDye("head", "dye_red"), "the same colour again is refused (nothing to change)")
      -- other cats don't share it
      ck(not (T:GetAppearance("WARRIOR").head and T:GetAppearance("WARRIOR").head.dyed), "the Warrior's head isn't dyed")
      -- washing out is free
      local n0 = ps.mats.dye_red
      ck(T:WashDye("head") and T:GetAppearance().head == hat and ps.mats.dye_red == n0, "washed out, free")
      ck(not T:WashDye("head"), "nothing to wash")
      -- two-tone: needs a mordant
      T.db.coins = 190000
      ck(T:BuyDyeVat() and T:DyeVat() == 2 and T.db.coins == 150000, "Two-Tone Vat for 40,000")
      for k in pairs(T.DAILY_MATS) do ps.mats[k] = 0 end
      local ok, why = T:CanApplyDye("head", "dye_red", "dye_silk")
      ck(not ok and tostring(why):find("mordant", 1, true), "two-tone needs a mordant: " .. tostring(why))
      ps.mats.shadowcloth = 2
      ck(T:ApplyDye("head", "dye_red", "dye_silk") and ps.mats.shadowcloth == 1 and ps.mats.dye_silk == 9 and ps.mats.dye_red == n0 - 1,
        "two-tone: one of each dye and one Shadowcloth")
      h = T:GetAppearance().head
      ck(near(h.c2[1], T.DYE_BY_KEY.dye_silk.color[1]) and near(h.c1[1], col[1]), "red with Silkweb White trim")
      -- special dyes with the Prismatic Vat
      ck(T:BuyDyeVat() and T:DyeVat() == 3 and T.db.coins == 0 and not T:BuyDyeVat(), "Prismatic Vat for 150,000, and no fourth")
      ck(T:ApplyDye("head", "dye_prism") and T:GetAppearance().head.dyeAnimA == "rainbow", "a rainbow hat")
      -- a skin hides the pattern: no dye job there (it would use dye and show nothing)
      local skin0, pattern0 = T:LookOf().skin, T:LookOf().pattern
      local skin, pat
      for _, it in ipairs(T.ITEM_LIST) do
        if it.slot == "skin" and T:CanEquip(it) then skin = skin or it end
        if it.slot == "pattern" and T:CanEquip(it) then pat = pat or it end
      end
      ck(skin and pat, "a cat skin and a pattern")
      T.db.owned[skin.id] = 1; T.db.owned[pat.id] = 1
      T:Equip(pat); T:Unequip("skin")
      ck(T:GetAppearance().pattern == pat and not T:GetAppearance().skin, "a pattern and no skin")
      ck(T:DyeSlotItem("pattern") == pat and T:CanApplyDye("pattern", "dye_red"), "the pattern takes a dye without a skin")
      T:Equip(skin)
      ck(T:GetAppearance().skin == skin and T:GetAppearance().pattern == pat, "the skin is worn over the pattern")
      local redN = ps.mats.dye_red
      local okP, whyP = T:ApplyDye("pattern", "dye_red")
      ck(not okP and whyP == "Your skin hides the pattern." and ps.mats.dye_red == redN and not T:SlotDyes("pattern"),
        "no dye job on a hidden pattern: " .. tostring(whyP))
      ck(T:DyeSlotItem("pattern") == nil, "the Dye Vat shows the pattern slot as empty under a skin")
      T:LookOf().skin, T:LookOf().pattern = skin0, pattern0
      -- a dye on real armour (a gear look)
      local gl = T:GearAppearance()
      local gslot
      for _, s in ipairs({ "chest", "main", "off", "back", "shoulder" }) do
        local lk = T:GetAppearance()[s]
        if lk and lk.gear and not T:GetLoadout()[s] then gslot = s; break end
      end
      ck(gslot, "the Mage shows a piece of real gear to dye")
      gslot = gslot or "main"
      ck(T:ApplyDye(gslot, "dye_red"), "real gear takes a dye too (" .. gslot .. ")")
      local g = T:GetAppearance()[gslot]
      ck(g and g.gear and g.dyed and near(g.c1[1], col[1]), "the gear look is red")
      -- preview (the Dye Vat window) leaves the cat alone
      T.dyePreview = { slot = "head", d1 = T.DYE_BY_KEY.dye_silk }
      ck(T:GetAppearance().head.dye1 == "dye_silk", "the preview shows on the look")
      T.dyePreview = nil
      ck(T:GetAppearance().head.dye1 == "dye_prism", "and is gone after")

      ---------------------------------------------------------------- party
      local payload = T:PartyPayloadParts()
      ck(payload:find(",y=h22", 1, true) or payload:find(";y=h22", 1, true), "the party message has the dyes: " .. payload)
      local kind, class, level, look = T.PartyParse("U1;" .. payload)
      ck(look and look.head and look.head.dyed and look.head.dye1 == "dye_prism", "a friend sees the rainbow hat")
      ck(look[gslot] and look[gslot].dye1 == "dye_red", "and the red " .. gslot)
      -- a message without dyes (older versions) and odd codes
      local plain = payload:gsub(",?y=[^,]+", "")
      local _, _, _, lk2 = T.PartyParse("U1;" .. plain)
      ck(lk2 and lk2.head and not lk2.head.dyed, "no y=, no dyes")
      local _, _, _, lk3 = T.PartyParse("U1;" .. payload:gsub("y=[^,]+", "y=h999:q5:c5_77:zz"))
      ck(lk3 and lk3.head and not lk3.head.dyed, "odd dye codes are skipped")
      ck(T.DyeApplyCode({}, string.rep("h5:", 200)) ~= nil, "a long code is refused safely")
      -- room: a long look leaves no room for the dyes, the message still fits
      for _, s in ipairs(T.DYE_SLOTS) do T:Dyes()[s] = { "dye_obsidian", "dye_teal" } end
      ck(#(T:DyePartyCode(nil, 12) or "") <= 12, "the code fits the room it is given")
      local p2 = T:PartyPayloadParts()
      ck(#p2 + 3 <= 240, "the message stays within 240 bytes: " .. (#p2 + 3))
      -- a long look with dyes still sends the achievements, zones and version (u, d, v): the dyes only
      -- get the room the stats leave
      local function stats(p) local t = {}; for c in p:gmatch("[,;](%l)=") do t[c] = true end; return t end
      local lookSave, loadSave = {}, {}
      for k, v in pairs(T:LookOf()) do lookSave[k] = v end
      for k, v in pairs(T:GetLoadout()) do loadSave[k] = v end
      local dyesSave = {}
      for k, v in pairs(T:Dyes()) do dyesSave[k] = v end
      for k in pairs(dyesSave) do T:Dyes()[k] = nil end
      -- the longest cosmetics that still leave room for every stat without dyes (a message near 240 bytes)
      local function wear(sl, id) if T.SLOT_BY_KEY[sl].look then T:LookOf()[sl] = id else T:GetLoadout()[sl] = id end end
      for _, sl in ipairs({ "chest", "main", "off", "back", "acc", "effect", "neck", "belt", "ring", "shoulder" }) do if T.SLOT_BY_KEY[sl] then
        local byLen = {}
        for _, it in ipairs(T.ITEM_LIST) do
          if it.slot == sl and T:CanEquip(it) and it.id:find("^[%w_:]+$") and not byLen[#it.id] then byLen[#it.id] = it end
        end
        local lens = {}
        for n in pairs(byLen) do lens[#lens + 1] = n end
        table.sort(lens, function(a, b) return a > b end)
        local was = T.SLOT_BY_KEY[sl].look and T:LookOf()[sl] or T:GetLoadout()[sl]
        for _, n in ipairs(lens) do
          wear(sl, byLen[n].id)
          local st = stats(T:PartyPayloadParts())
          if st.u and st.d and st.v then break end
          wear(sl, was)
        end
      end end
      local plain2 = T:PartyPayloadParts()
      for k, v in pairs(dyesSave) do T:Dyes()[k] = v end
      local dyed2 = T:PartyPayloadParts()
      local full = T:DyePartyCode(nil, 255) or ""
      ck(#plain2 + 3 + #full + 3 > 240, "the long look leaves too little room for every dye: " .. #plain2 .. " + " .. #full)
      local st0, st1 = stats(plain2), stats(dyed2)
      ck(st0.u and st0.d and st0.v and st0.t and st0.l and st0.z, "the plain message has every stat: " .. plain2)
      ck(st1.u and st1.d and st1.v and st1.t and st1.l and st1.z, "a dyed look still sends u, d and v: " .. dyed2)
      ck(#dyed2 + 3 <= 240, "the dyed message stays within 240 bytes: " .. (#dyed2 + 3))
      local _, _, _, _, _, stP = T.PartyParse("U1;" .. dyed2)
      ck(stP and stP.ach and stP.zones and stP.version, "a friend reads the achievements, zones and version")
      local lookNow, loadNow = T:LookOf(), T:GetLoadout()
      for k in pairs(lookNow) do lookNow[k] = nil end
      for k, v in pairs(lookSave) do lookNow[k] = v end
      for k in pairs(loadNow) do loadNow[k] = nil end
      for k, v in pairs(loadSave) do loadNow[k] = v end
      T:Dyes().shoulder = nil; T:Dyes().acc = nil; T:Dyes().effect = nil; T:Dyes().tap = nil; T:Dyes().pattern = nil
      for _, s in ipairs({ "back", "main", "off" }) do T:Dyes()[s] = nil end
      T:Dyes().chest = nil
      T:Dyes().head = { "dye_prism" }

      ---------------------------------------------------------------- the cartoon cat animates rainbow dyes
      local cat = T.CreateCat(UIParent, 200, { preview = true })
      cat:ApplyAppearance(T:GetAppearance())
      ck(cat.vec and cat.vt, "the preview cat is the cartoon cat")
      if cat.vec and cat.vt then
        cat:VecApply(T:GetAppearance())
        ck(cat.dyeAnim and #cat.dyeAnim >= 1, "the rainbow hat is animated: " .. tostring(cat.dyeAnim and #cat.dyeAnim))
        local okU, err = pcall(function() for i = 1, 5 do cat:VecUpdate(0.2) end end)
        ck(okU, "the animation runs: " .. tostring(err))
      end

      ---------------------------------------------------------------- old saves
      T.db.classData.PRIEST.dyes = nil
      T.db.classData.ROGUE.dyes = { head = "junk", chest = { "nope" }, back = { 5 } }
      local okO = pcall(function() T:GetAppearance("PRIEST"); T:GetAppearance("ROGUE"); T:PartyPayloadParts("ROGUE") end)
      ck(okO, "old or odd dye saves load")
      local saveVat = T.db.dyeVat
      T.db.dyeVat = "x"; ck(T:DyeVat() == 0, "an odd vat value reads as none"); T.db.dyeVat = saveVat

      ---------------------------------------------------------------- windows
      T:CreateWindow(); T.window:Show()
      -- the Appearance tab's Dyes button opens the Dye Vat on the chosen slot
      T.window:SelectTab(1); _update(0.2)
      local btn
      for _, f in ipairs(_frames) do if f.dyeButton then btn = f.dyeButton end end
      ck(btn and btn:GetText() == "Dyes" and btn.scripts.OnClick, "a Dyes button on the Appearance tab")
      -- a slot the Dye Vat can't colour opens it on the head; clicking again closes it
      T.window.slot = "fur"
      btn.scripts.OnClick(btn)
      local w = T.dyeVatWin
      ck(w and w:IsShown() and w.slot == "head", "the Dyes button opens the Dye Vat on the head for an undyeable slot")
      btn.scripts.OnClick(btn)
      ck(not w:IsShown(), "the Dyes button closes it again")
      -- the chosen slot: open on it, another slot moves the open window there, the same slot closes it
      T.window.slot = "back"
      btn.scripts.OnClick(btn)
      ck(w:IsShown() and w.slot == "back", "the Dyes button opens the Dye Vat on the chosen slot")
      T.window.slot = "head"
      btn.scripts.OnClick(btn)
      ck(w:IsShown() and w.slot == "head" and w.sel1 == T.DYE_BY_KEY.dye_prism, "the Dye Vat moves to the hat with its dye picked")
      -- a look changed in the Appearance tab redraws the open Dye Vat
      T:Unequip("head"); _update(0.6)
      ck((w.slotInfo:GetText() or ""):find("nothing shown", 1, true), "no hat: the Dye Vat says so: " .. tostring(w.slotInfo:GetText()))
      ck(w.cost:GetText() == "|cffff5050Your cat shows nothing in that slot.|r", "and won't apply: " .. tostring(w.cost:GetText()))
      T:Equip(hat); _update(0.6)
      ck((w.slotInfo:GetText() or ""):find(hat.name, 1, true), "the hat back on: the Dye Vat shows it at once: " .. tostring(w.slotInfo:GetText()))
      local okW, errW = pcall(function()
        for i = 1, 4 do _update(0.3) end
        w.grid1[5].scripts.OnEnter(w.grid1[5]); w.grid1[5].scripts.OnLeave(w.grid1[5])
        w.grid1[5].scripts.OnClick(w.grid1[5])
        w.grid2[20].scripts.OnClick(w.grid2[20])
        w:Refresh()
        for _, b in ipairs(w.slotBtns) do b.scripts.OnClick(b); b.scripts.OnEnter(b) end
        w:SelectSlot("head")
        w.grid1[5].scripts.OnClick(w.grid1[5])
        w.apply.scripts.OnClick(w.apply)
        w.wash.scripts.OnClick(w.wash)
        w.apply.scripts.OnEnter(w.apply); w.vat.buy.scripts.OnEnter(w.vat.buy)
      end)
      ck(okW, "the Dye Vat window works: " .. tostring(errW))
      ck(not T:Dyes().head, "applied, then washed out from the window")
      T:ToggleDyeVat(); ck(not w:IsShown(), "closes again")
      -- the Shop's Dyes button
      T.window:SelectTab(2); _update(0.2)
      local S = T.window.shopUI
      ck(S and S.nav[5] and S.nav[5]:GetText() == "Dyes", "the Shop has a Dyes button")
      if S and S.nav[5] then S.nav[5].scripts.OnClick(S.nav[5]); ck(w:IsShown(), "it opens the Dye Vat"); w:Hide() end
      -- Herbalism's Crafting list shows the dye rows
      T.window.profSel = "herbalism"; T.window.profView = "craft"; T.window.craftSearch = "Firebloom Red"
      local okP, errP = pcall(function() T.window:SelectTab(5); _update(0.2); T.window:Refresh() end)
      ck(okP, "the Crafting page with dyes: " .. tostring(errP))
      local row
      for _, f in ipairs(_frames) do
        local t = f.GetText and f:GetText()
        if type(t) == "string" and t:find("Firebloom Red", 1, true) and f.shown then row = t end
      end
      ck(row, "a Firebloom Red row")
      T.window.craftSearch = ""
      if #fails > 0 then return table.concat(fails, "\n") end
      return "ok"
    ''')
    assert res == "ok", "Dye Vats:\n" + str(res)
    print("Dye Vats section: all checks passed")

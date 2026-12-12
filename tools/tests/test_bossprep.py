# 1.7.17 Boss Prep (BossPrep.lua, UI_BossPrep.lua): zone threats and protection wards for Adventure bosses.
# Zones and real bosses have a threat school (Molten Core fire, Naxxramas shadow with Sapphiron and
# Kel'Thuzad frost). A matching protection potion cuts a threatened boss's damage by 15%, a Greater
# potion or a ward charm by 25% (15% in zones under level 45). Trash is never affected. Wards have
# their own slot, so they never replace the potion buff; the garden's Nature Protection Potions ward
# against nature bosses from the potion slot. Recipes come from the guild Quartermaster for Guild Marks;
# charms are crafted by every family from its own spot 7-9 materials and teach no skill. The satchel's
# ward toggle uses the best ward before a threatened boss. Old saves load, junk is cleaned.
# Run on its own:  python3 tools/tests/test_bossprep.py [seed]
import os, sys

def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % (seed % 2147483647))
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local function near(a, b) return math.abs((a or 0) - (b or 0)) < 1e-9 end
      local function clean(text, what)
        text = tostring(text or "")
        ck(not text:find("!", 1, true), what .. " has an exclamation mark: " .. text)
        ck(not text:find("\226\128\148", 1, true), what .. " has an em dash: " .. text)
      end
      local function tipText(fn)
        local lines = {}
        local a, b = GameTooltip.AddLine, GameTooltip.AddDoubleLine
        GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
        GameTooltip.AddDoubleLine = function(_, x, y) lines[#lines + 1] = tostring(x) .. " " .. tostring(y) end
        local ok, err = pcall(fn)
        GameTooltip.AddLine, GameTooltip.AddDoubleLine = a, b
        ck(ok, "tooltip error: " .. tostring(err))
        local text = table.concat(lines, "\n")
        clean(text, "tooltip")
        return text
      end
      local function tierOf(k) for i, t in ipairs(T.TIERS) do if t.key == k then return i end end end
      local MC, NAXX, RFC, ELW, ZG = tierOf("mc"), tierOf("naxx"), tierOf("rfc"), tierOf("elwynn"), tierOf("zg")

      T:SetClass("WARRIOR")   -- mining family, Blacksmithing
      local s = T:ProfState()
      local cd = T:CD()

      -- 1. threats
      ck(T.BossThreat(MC, "Ragnaros") == "fire" and T.BossThreat("mc", "Lucifron") == "fire", "Molten Core burns")
      ck(T.BossThreat(NAXX, "Gluth") == "shadow" and T.BossThreat(NAXX, "Sapphiron") == "frost" and T.BossThreat(NAXX, "Kel'Thuzad") == "frost", "Naxxramas: shadow, and frost from Sapphiron and Kel'Thuzad")
      ck(T.BossThreat(ELW, "Hogger") == nil, "Elwynn has no threat")
      ck(T.BossThreat(tierOf("sm"), "Arcanist Doan") == "arcane" and T.BossThreat(tierOf("sm"), "Herod") == nil, "Arcanist Doan is arcane, Herod has none")
      ck(T.ZoneThreatText(NAXX) == "Shadow and Frost" and T.ZoneThreatText(MC) == "Fire" and T.ZoneThreatText(ELW) == nil, "zone threat text: " .. tostring(T.ZoneThreatText(NAXX)))
      for _, k in ipairs({ "rfc", "brd", "brs", "mc", "ony", "bwl", "sfk", "scholo", "strat", "naxx", "wc", "mara", "zg", "st" }) do
        ck(tierOf(k) and #T.ZoneThreats(tierOf(k)) >= 1, "zone has a threat: " .. k)
      end
      for name in pairs(T.BOSS_THREAT) do
        local found = false
        for _, t in ipairs(T.TIERS) do for _, b in ipairs(t.bosses) do if b[1] == name then found = true end end end
        ck(found, "a real Adventure boss: " .. name)
      end
      for _, sc in ipairs(T.WARD_SCHOOL_ORDER) do
        local n = 0
        for _, it in pairs(T.WARD_BY_KEY) do if it.school == sc then n = n + 1 end end
        local threatened = false
        for _, t in ipairs(T.TIERS) do for _, e in ipairs(T.ZoneThreats(t)) do if e.school == sc then threatened = true end end end
        ck(threatened, sc .. " is some boss's threat")
        ck(n >= 1 or (sc == "nature" and T.NATURE_POTION_GRADE.p_nature), sc .. " has a ward")
      end

      -- 2. the wards and their recipes
      for key, it in pairs(T.WARD_BY_KEY) do
        clean(it.name, key)
        ck(T.MAT_BY_KEY[key] and T.MAT_BY_KEY[key].value > 0, key .. " is a material worth something")
        ck(T.MatSource and T:MatSource(key), key .. " says where it comes from")
        local uses = T:MatUses(key)
        ck(uses[1] and uses[1]:find("boss", 1, true), key .. " is used against bosses")
        for _, u in ipairs(uses) do
          ck(not u:find("Picnic", 1, true) and not u:find("Field Kit", 1, true), key .. " goes in no supply crate: " .. u)
        end
        if it.charm then
          ck(T.MatTab(key) == "bandages", key .. " sits in the Combat Kit")
          ck(T.MatSellsPlain(T.MAT_BY_KEY[key]), key .. " sells without the Renown bonus")
        else
          ck(T.MatTab(key) == "herbs" and T:MatSource(key):find("Brewed", 1, true), key .. " is brewed and sits with the herbs")
        end
      end
      for _, p in ipairs(T.POTIONS) do ck(not T.WARD_BY_KEY[p[1]], "TCF.POTIONS keeps only the potion-slot potions: " .. p[1]) end
      local herbRec, fishRec = {}, nil
      for _, r in ipairs(T.RECIPES.herbalism) do
        if r.potion and T.WARD_BY_KEY[r.potion] then herbRec[r.potion] = r end
        if r.fishOil and r.potion == "p_nature" then fishRec = r end
      end
      ck(herbRec.p_fireprot and herbRec.p_fireprot.mats.firebloom and herbRec.p_frostprot.mats.wintersbite and herbRec.p_shadowprot.mats.ghostshroom, "the dead herbs brew the protection potions")
      ck(herbRec.p_gshadowprot.mats.lotus and herbRec.p_gfireprot.mats.wildvine and herbRec.p_garcaneprot, "Greater ranks take Black Lotus or Wildvine")
      ck(fishRec and fishRec.mats.blackmouth and fishRec.mats.liferoot, "Oily Blackmouth and Liferoot brew Nature Protection")
      local picnic = false
      for _, u in ipairs(T:MatUses("p_nature")) do if u:find("Hearty Picnic", 1, true) then picnic = true end end
      ck(picnic, "the garden's Nature Protection Potion still goes in a Hearty Picnic")
      -- no ward or nature potion sells for more than about 1.2x its cheapest recipe's ingredients
      -- (a cheap second recipe would brew Trade Gold out of nothing)
      local cheapest = {}
      for _, r in ipairs(T.RECIPES.herbalism) do
        if r.potion and (T.WARD_BY_KEY[r.potion] or T.NATURE_POTION_GRADE[r.potion]) then
          local worth = 0
          for m, k in pairs(r.mats) do worth = worth + T.MAT_BY_KEY[m].value * k end
          if not cheapest[r.potion] or worth < cheapest[r.potion] then cheapest[r.potion] = worth end
        end
      end
      for key, worth in pairs(cheapest) do
        ck(T.MAT_BY_KEY[key].value <= worth * 1.2 + 1, key .. " sells for at most 1.2x its cheapest recipe: " .. T.MAT_BY_KEY[key].value .. " from " .. worth)
      end
      ck(cheapest.p_nature and cheapest.p_gnature, "both nature potions checked")
      -- a charm isn't so cheap that it makes the Greater potions of its school pointless: its
      -- materials are worth at least a quarter of the Greater potion's herbs (it was 1/15 to 1/50)
      for _, c in ipairs(T.WARD_CHARMS) do
        local mats = T.MAT_BY_KEY[c[1]].value / 0.9
        for key, it in pairs(T.WARD_BY_KEY) do
          if it.potion and it.grade == 2 and it.school == c[4] then
            ck(mats * 4 >= cheapest[key], c[1] .. " costs about what " .. key .. " does: " .. mats .. " vs " .. cheapest[key])
          end
        end
      end
      ck(T.WARD_CHARM_MINUTES <= T.WARD_POTION_MINUTES, "a charm lasts no longer than a potion")
      -- every craft makes every charm, from its own family's spot 7-9 materials
      for _, craft in ipairs({ "blacksmithing", "leatherworking", "tailoring" }) do
        local fam = T.FAMILIES[T.CRAFT_FAMILY[craft]]
        local late = {}
        for i = 7, 9 do late[fam.ops[i][2]] = true end
        local n = 0
        for _, r in ipairs(T.RECIPES[craft]) do
          if r.ward then
            n = n + 1
            for m in pairs(r.mats) do ck(late[m], craft .. " charm uses its own late materials: " .. m) end
            local worth = 0
            for m, k in pairs(r.mats) do worth = worth + T.MAT_BY_KEY[m].value * k end
            ck(T.MAT_BY_KEY[r.ward].value <= worth, r.ward .. " never sells for more than its materials")
          end
        end
        ck(n == 3, craft .. " makes three charms: " .. n)
      end
      ck(T.WARD_CHARM_MATS.blacksmithing.fire.obsidian and T.WARD_CHARM_MATS.tailoring.shadow.wartorn and T.WARD_CHARM_MATS.leatherworking.nature.silithid,
        "obsidian for fire, wartorn for shadow, silithid for nature")

      -- 3. learning from the Quartermaster
      s.skill.herbalism = 300
      local fire = herbRec.p_fireprot
      s.mats.firebloom, s.mats.kingsblood = 30, 30
      local why = T:CraftBlocked(fire)
      ck(why and why:find("Quartermaster", 1, true), "needs the formula first: " .. tostring(why))
      clean(why, "blocked text")
      ck(not T:Craft(fire), "can't brew it yet")
      for _, k in ipairs({ "bp_potions", "bp_greater", "bp_charms" }) do
        local g = T.QM_GOOD_BY_KEY[k]
        ck(g and g.kind == "recipe" and g.limit == "cat" and g.coins == 0, k .. " is a recipe for this cat, Guild Marks only")
        clean(g.desc, k); clean(g.name, k)
      end
      ck(T.QM_GOOD_BY_KEY.bp_potions.rank == 2 and T.QM_GOOD_BY_KEY.bp_greater.rank == 4 and T.QM_GOOD_BY_KEY.bp_charms.rank == 5, "ranks: Apprentice, Expert, Artisan")
      local craft = T:CraftProf()
      local d = T.DepthState(T)
      d.rep[craft] = 0
      T:GuildMarks(craft)
      d.marks[craft] = 100000
      ck(not T:BuyQuartermasterGood("bp_potions"), "Initiates can't buy the formula")
      d.rep[craft] = 300
      local m0 = T:GuildMarks(craft)
      local c0 = T.db.coins or 0
      ck(T:BuyQuartermasterGood("bp_potions"), "Apprentices can")
      ck(T:GuildMarks(craft) == m0 - 1500 and (T.db.coins or 0) == c0, "it costs 1,500 Guild Marks and no TapCoins")
      ck(not T:BuyQuartermasterGood("bp_potions"), "learned once")
      ck(T:CraftBlocked(fire) == nil and T:Craft(fire) and s.mats.p_fireprot == 1, "brewed a Fire Protection Potion")
      ck(T:CraftBlocked(herbRec.p_gfireprot) ~= nil, "the Greater formula is separate")
      ck(T:CraftBlocked(fishRec) == nil or not T:CraftBlocked(fishRec):find("Quartermaster", 1, true), "the nature potions were always known")
      -- another cat hasn't learned it
      T:SetClass("MAGE")
      ck(T:CraftBlocked(fire) ~= nil, "a recipe belongs to the cat that bought it")
      T:SetClass("WARRIOR")
      s = T:ProfState()

      -- charms: the pattern, the family, no skill-up
      local bsCharm, lwCharm
      for _, r in ipairs(T.RECIPES.blacksmithing) do if r.ward == "w_charm_fire" then bsCharm = r end end
      for _, r in ipairs(T.RECIPES.leatherworking) do if r.ward == "w_charm_fire" then lwCharm = r end end
      s.skill.blacksmithing = 300
      for m, n in pairs(bsCharm.mats) do s.mats[m] = n * 2 end
      ck(T:CraftBlocked(bsCharm):find("Quartermaster", 1, true), "charms need the pattern")
      d.rep[craft] = 7500
      ck(T:BuyQuartermasterGood("bp_charms") and T:BuyQuartermasterGood("bp_greater"), "Artisans buy the pattern and the Greater formula")
      ck(T:CraftBlocked(lwCharm) ~= nil, "a Warrior can't make the leatherworking charm")
      local sk = s.skill.blacksmithing
      ck(T:CraftCount(bsCharm) == 2 and T:CraftAll(bsCharm) == 2 and s.mats.w_charm_fire == 2, "two fire charms made")
      ck(s.skill.blacksmithing == sk, "charms teach no skill")
      ck(T:RecipeItem(bsCharm) == T.WARD_BY_KEY.w_charm_fire, "the recipe's item")

      -- 4. the ward slot: separate from the potion buff
      s.mats.p_titans = 1
      ck(T:DrinkPotion("p_titans"), "drank a Flask of the Titans")
      ck(T:DrinkPotion("p_fireprot") and s.mats.p_fireprot == 0, "drank a Fire Protection Potion")
      ck(T:PotionActive() and T:PotionActive().key == "p_titans", "the flask is still up")
      ck(T:WardActive() and T:WardActive().key == "p_fireprot", "the ward is up")
      ck(T:WardLine() and T:WardLine():find("15%% less damage from fire bosses"), "ward line: " .. tostring(T:WardLine()))
      clean(T:WardLine(), "ward line")
      ck(T:PotionReplaces(T.WARD_BY_KEY.w_charm_fire) == T:WardLine() and T:PotionReplaces(T.POTION_BY_KEY.p_lion) == T:PotionLine(), "a ward replaces the ward, a potion the potion")
      ck(not T:DrinkPotion("p_fireprot"), "none left")
      ck(T:PotionBuff("hp") > 1 and near(T:PotionBuff("garden"), 1) and near(T:PotionBuff("dmg"), 1), "the ward adds nothing to the potion buff")

      -- 5. what a ward does in a fight
      local function boss(tier, name) return { boss = 1, name = name, dmg = 100, alive = true } end
      local run = { class = "WARRIOR" }
      cd.adv.tier = MC
      ck(near(T:BossWardMult(run, boss(MC, "Ragnaros")), 0.85), "a fire potion: Ragnaros deals 15% less")
      ck(near(T:BossWardMult(run, { name = "Core Hound", dmg = 100 }), 1), "trash is never warded")
      cd.adv.tier = NAXX
      ck(near(T:BossWardMult(run, boss(NAXX, "Sapphiron")), 1), "a fire ward does nothing for Sapphiron")
      cd.adv.tier = MC
      ck(T:UseWard("w_charm_fire") and near(T:BossWardMult(run, boss(MC, "Ragnaros")), 0.75), "a fire charm: 25% less")
      cd.adv.tier = RFC
      ck(near(T:BossWardMult(run, boss(RFC, "Taragaman the Hungerer")), 0.85), "under level 45 every ward is a plain one")
      ck(near(T.WardCap(RFC), 0.15) and near(T.WardCap(MC), 0.25), "the caps")
      -- an expired ward
      s.alch.ward["until"] = time() - 1
      cd.adv.tier = MC
      ck(T:WardActive() == nil and near(T:BossWardMult(run, boss(MC, "Ragnaros")), 1), "an expired ward does nothing")
      -- the garden's nature potions ward from the potion slot
      cd.adv.tier = ZG
      s.mats.p_gnature = 1
      ck(T:DrinkPotion("p_gnature") and T:PotionActive().key == "p_gnature", "Greater Nature Protection is a potion-slot potion")
      ck(near(T:BossWardMult(run, boss(ZG, "Hakkar")), 0.75), "it wards against nature bosses: 25% less")
      ck(T:PotionBuff("garden") > 1, "and still grows the garden")
      ck(T.PotionEffectText(T.POTION_BY_KEY.p_nature):find("nature ward", 1, true), "its text says so")
      s.alch.buff = nil

      -- the hook in Adventure's swing loop
      cd.adv.tier, cd.adv.stage, cd.adv.active = MC, T:AdvStages(MC), true
      cd.level = 60
      T:AdvReset()
      local seen = {}
      local orig = T.BossWardMult
      T.BossWardMult = function(self, rn, m) local v = orig(self, rn, m); seen[#seen + 1] = { m.name, v }; return v end
      s.mats.w_charm_fire = 1
      T:UseWard("w_charm_fire")
      T.advRun.respawn = 0
      T:AdvSpawn()
      for _, m in ipairs(T.advRun.pack) do m.swing = T.ADV.MOB_SWING - 0.01; m.hp = 1e12; m.max = 1e12 end
      T.advRun.catHP, T.advRun.catMax = 1e12, 1e12
      T.advRun.stunUntil = -1
      T:AdvTick(0.05)
      T.BossWardMult = orig
      ck(#seen >= 1 and seen[1][1] == "Ragnaros" and near(seen[1][2], 0.75), "the swing loop asks for the ward: " .. tostring(seen[1] and seen[1][2]))

      -- 6. the satchel's ward toggle
      T.db.satchelPockets = { potion = true }
      local b = T:SatchelState()
      ck(not T:SatchelSet("potion", "p_fireprot"), "a protection potion can't go in the potion pocket")
      b.potion = "p_fireprot"
      ck(T:SatchelState().potion == nil, "and is taken out of an old save's potion pocket")
      s.alch.ward = nil
      s.mats.p_fireprot, s.mats.p_gfireprot, s.mats.w_charm_fire = 2, 2, 0
      T:SetWardPocket(false)
      T:AdvSpawn()
      ck(T:WardActive() == nil, "toggle off: no ward used")
      T:SetWardPocket(true)
      ck(T:WardPocketOn(), "toggle on")
      cd.adv.stage = 1
      T:AdvSpawn()
      ck(T:WardActive() == nil, "trash packs don't use a ward")
      cd.adv.stage = T:AdvStages(MC)
      T:AdvSpawn()
      ck(T:WardActive() and T:WardActive().key == "p_gfireprot" and s.mats.p_gfireprot == 1, "Molten Core: the Greater one (cuts more)")
      T:AdvSpawn()
      ck(s.mats.p_gfireprot == 1, "already warded: nothing used")
      s.alch.ward = nil
      cd.adv.tier, cd.adv.stage = RFC, T:AdvStages(RFC)
      T:AdvSpawn()
      ck(T:WardActive() and T:WardActive().key == "p_fireprot", "Ragefire Chasm: the plain one does as much, so the cheaper one")
      s.alch.ward = nil
      s.mats.p_fireprot, s.mats.p_gfireprot = 0, 0
      T:AdvSpawn()
      ck(T:WardActive() == nil, "nothing to use: nothing happens")
      -- nature: the toggle uses only the charm, and says where the nature potions go
      local logged = {}
      local advLog = T.AdvLog
      T.AdvLog = function(self, msg, ...) logged[#logged + 1] = tostring(msg); return advLog(self, msg, ...) end
      s.alch.buff = nil
      s.mats.w_charm_nature, s.mats.p_gnature = 0, 1
      -- (1.9.0) Sunken Temple, a nature zone Adventure goes to (Zul'Gurub isn't out yet: a cat there moves on)
      cd.adv.tier, cd.adv.stage = tierOf("st"), T:AdvStages(tierOf("st"))
      T:AdvSpawn()
      local said = table.concat(logged, "\n")
      ck(T:WardActive() == nil and s.mats.p_gnature == 1 and T:PotionActive() == nil, "the toggle drinks no nature potion over the potion slot")
      ck(said:find("Nature Ward Charm", 1, true) and said:find("potion pocket", 1, true), "it says where the nature potion goes: " .. said)
      clean(said, "nature log")
      s.mats.w_charm_nature = 1
      T:AdvSpawn()
      ck(T:WardActive() and T:WardActive().key == "w_charm_nature", "with a charm it holds that up")
      T.AdvLog = advLog
      s.alch.ward = nil
      T.db.satchelPockets = {}
      ck(not T:WardPocketOn(), "the toggle needs the potion pocket")

      -- 7. old and broken saves
      s.alch.ward = "junk"
      ck(T:WardActive() == nil and s.alch.ward == nil, "a junk ward is cleaned")
      s.alch.ward = { key = "nothing", ["until"] = time() + 99 }
      ck(T:WardActive() == nil and s.alch.ward == nil, "an unknown ward is cleaned")
      s.alch.ward = { key = "p_fireprot", ["until"] = "x" }
      ck(T:WardActive() == nil and s.alch.ward == nil, "a broken timer is cleaned")
      s.alch.ward = { key = "p_fireprot", ["until"] = tostring(time() + 600) }
      local okW, wNow = pcall(T.WardActive, T)
      ck(okW and wNow and wNow.key == "p_fireprot" and type(s.alch.ward["until"]) == "number", "a timer saved as a string is read as a number: " .. tostring(wNow))
      ck(pcall(T.WardCut, T, "fire", MC), "and the fight can compare it")
      s.alch.ward = nil
      s.alch = nil
      ck(T:WardActive() == nil and near(T:WardCut("fire", MC), 0), "no alchemy state at all")
      s.satchel = { ward = 5, wardWarned = "lava" }
      b = T:SatchelState()
      ck(b.ward == nil and b.wardWarned == nil, "a junk toggle is cleaned")
      ck(T:WardActive("PRIEST") == nil, "a cat never played")

      -- 8. tooltips and plain text
      for key in pairs(T.WARD_BY_KEY) do tipText(function() T:WardTooltip(GameTooltip, key) end) end
      local tip = tipText(function() T:WardTooltip(GameTooltip, "p_gshadowprot") end)
      ck(tip:find("Naxxramas", 1, true) and tip:find("level 45", 1, true), "the tooltip says where and the cap: " .. tip)

      -- 9. the Adventure page: the badge and the toggle
      T.db.satchelPockets = { potion = true }
      cd.adv.tier, cd.adv.stage = MC, 2
      s.mats.w_charm_fire = 1
      T:UseWard("w_charm_fire")
      T:ToggleWindow()
      local win = T.window
      win:SelectTab(2); win:Refresh()
      local page
      for _, f in ipairs(_frames) do if f.advThreat then page = f end end
      ck(page, "the Adventure page has the threat badge")
      if page then
        local badge = page.advThreat
        ck(badge:IsShown() and badge.text:GetText():find("Threat: Fire", 1, true) and badge.text:GetText():find("Prepared", 1, true), "badge: " .. tostring(badge.text:GetText()))
        clean(badge.text:GetText(), "badge")
        tipText(function() badge.scripts.OnEnter(badge) end)
        local tg = page.advWardToggle
        ck(tg and tg:IsShown(), "the ward toggle shows with the potion pocket")
        T:SetWardPocket(false)
        tg.scripts.OnClick(tg)
        ck(T:WardPocketOn(), "clicking turns it on")
        tipText(function() tg.scripts.OnEnter(tg) end)
        cd.adv.tier, cd.adv.stage = ELW, 2
        win:Refresh()
        ck(not badge:IsShown(), "no badge where there's no threat")
        s.alch.ward = nil
        s.alch.buff = nil
        cd.adv.tier, cd.adv.stage = NAXX, 10
        win:Refresh()
        -- at a boss: only that boss's school next to the status, so it fits the badge
        ck(badge.text:GetText():find("Threat: Frost", 1, true) and badge.text:GetText():find("Not prepared", 1, true)
          and not badge.text:GetText():find("Shadow", 1, true), "Naxxramas badge at Sapphiron: " .. tostring(badge.text:GetText()))
        cd.adv.stage = 9
        win:Refresh()
        ck(badge.text:GetText() == "Threat: Shadow and Frost", "Naxxramas badge between bosses: " .. tostring(badge.text:GetText()))
        local DIM = tierOf("dim")
        cd.adv.tier, cd.adv.stage = DIM, 1
        win:Refresh()
        ck(badge.text:GetText() == "Threat: Frost, Nature and Arcane" and badge.icons[3] and badge.icons[3]:IsShown(), "Dire Maul: three schools, three icons: " .. tostring(badge.text:GetText()))
        cd.adv.stage = 8
        win:Refresh()
        ck(badge.text:GetText():find("Threat: Arcane", 1, true) and badge.text:GetText():find("Not prepared", 1, true), "Dire Maul at Prince Tortheldrin: " .. tostring(badge.text:GetText()))
        for st = 1, 12 do
          for _, k in ipairs({ "naxx", "dim", "scholo", "aq40", "rfd" }) do
            cd.adv.tier, cd.adv.stage = tierOf(k), st
            win:Refresh()
            local plain = (badge.text:GetText() or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
            ck(#plain <= 34, "the badge text is short enough to fit: " .. plain)
          end
        end
        -- the test boost wards for the next boss: Sapphiron's frost, not the zone's shadow
        cd.adv.tier, cd.adv.stage = NAXX, 9
        T.db.ui.testMode = true
        ck(T:TestBoost("bp_wardnow") and T:WardActive() and T:WardActive().school == "frost", "boost: ward for the next boss (Sapphiron)")
        T.db.ui.testMode = nil
        s.alch.ward = nil
      end
      -- the Crafting list shows the charms
      win:SelectTab(win.TAB_PROFESSIONS)
      win.profSel = "mining"; win.profView = "craft"; win.craftSearch = "ward charm"; win:Refresh()
      win:Refresh()
      local rows = 0
      for _, f in ipairs(_frames) do
        if f.pot and f.recipe and f.recipe.ward and f:IsShown() then
          rows = rows + 1
          ck((f.info:GetText() or ""):find("Ward charm", 1, true), "a charm row says what it is")
          tipText(function() f.scripts.OnEnter(f) end)
          tipText(function() f.drink.scripts.OnEnter(f.drink) end)
        end
      end
      ck(rows == 3, "three charm rows: " .. rows)
      s.runEarned, s.lifetime = 1e18, 1e18
      if T.CheckProfUnlocks then T:CheckProfUnlocks() end
      win.profSel = "herbalism"; win.profView = "craft"; win.craftSearch = "protection"
      win:SelectTab(win.TAB_PROFESSIONS); _update(0.2); win:Refresh()
      rows = 0
      for _, f in ipairs(_frames) do
        if f.pot and f.recipe and f.recipe.potion and T.WARD_BY_KEY[f.recipe.potion] and f:IsShown() then
          rows = rows + 1
          tipText(function() f.scripts.OnEnter(f) end)
        end
      end
      ck(rows >= 4, "protection potion rows: " .. rows)
      win.craftSearch = ""

      -- 10. test boosts
      local n = 0
      for _, bb in ipairs(T.TEST_BOOSTS or {}) do if bb.group == "Boss Prep" then n = n + 1; ck(bb.key:find("^bp_"), "boost key prefix " .. bb.key) end end
      ck(n >= 5, "Boss Prep test boosts: " .. n)
      T.db.ui.testMode = true
      ck(T:TestBoost("bp_learn") and T:WardRecipeKnown("bp_charms"), "boost: learn everything")
      ck(T:TestBoost("bp_wards") and (T:ProfState().mats.w_charm_nature or 0) >= 20, "boost: wards")
      ck(T:TestBoostAll("Boss Prep") >= 4, "Boss Prep's All")
      T.db.ui.testMode = nil
      return table.concat(fails, "; ")
    ''')
    if r:
        raise AssertionError("boss prep: " + r)
    print("boss prep section (threats by zone and real boss, wards in their own slot, 15%/25% capped under level 45, bosses only, "
          "Quartermaster recipes for Guild Marks, charms from each family's late materials with no skill-up, nature potions ward from "
          "the potion slot, the satchel's ward toggle, old saves, the badge and toggle, charm and potion rows, test boosts): all checks passed")

if __name__ == "__main__":
    HERE = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(HERE, ".."))
    import test_harness
    check(int(sys.argv[1]) if len(sys.argv) > 1 else 1, test_harness.load_addon)

# 1.6 art, wiring: every cosmetic set in the TOC (Molten Core and the ten later dungeons), their
# bosses in TCF.BOSS_COSMETICS (exact Adventure boss names), the set lines in the Compendium, the
# animation budget with a whole set worn, and real gear shoulders (one drawing per shoulder icon)
# on the cat and on the Gear page's cat.
import glob, os, re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")

# set key -> dungeon (Adventure tier key) and the boss that gives the helm (its final boss)
SETS = {
    "mc": "Ragnaros", "sm": "High Inquisitor Whitemane", "uld": "Archaedas", "zf": "Chief Ukorz Sandscalp",
    "mara": "Princess Theradras", "st": "Shade of Eranikus", "brd": "Emperor Dagran Thaurissan",
    "brs": "General Drakkisath", "dim": "Immol'thar", "scholo": "Darkmaster Gandling", "strat": "Baron Rivendare",
    "rfc": "Taragaman the Hungerer",
    "wc": "Mutanus the Devourer",
    "dm": "Edwin VanCleef",
    "sfk": "Archmage Arugal",
    "bfd": "Aku'mai",
    "stocks": "Bazil Thredd",
    "gnomer": "Mekgineer Thermaplugg",
    "rfk": "Charlga Razorflank",
    "rfd": "Amnennar the Coldbringer",
}
# (1.8.0) the WoW: Forever dungeons' sets that ship: set key -> its dungeon (foreverDungeon). Half-Pint
# Tavern's set is held back (the dungeon isn't out; the fset/halfpint branch keeps it)
FOREVER_SETS = {
    "thanes": "thanes", "lordaeron": "lordaeron", "excav": "excav", "dalaran": "dalaran", "drowned": "drowned",
    "kroldok": "kroldok", "alcaz": "alcaz", "blackmaw": "blackmaw", "shapers": "shapers",
}
# sets taken out of 1.8.0 (the old Deepdelve's two sets, and Half-Pint Tavern's)
GONE = ("ddreg", "thunt", "halfpint")


def check(seed, load_addon):
    # every generated set file is loaded by the TOC
    toc = open(os.path.join(ROOT, "TapCatForever.toc"), encoding="utf-8").read()
    listed = set(re.findall(r"^Sets\\(\S+\.lua)", toc, re.M))
    files = set(os.path.basename(f) for f in glob.glob(os.path.join(ROOT, "Sets", "*.lua")))
    assert files and files == listed, "art sets section: TOC lists %s, Sets/ has %s" % (sorted(listed), sorted(files))
    srcs = set(os.path.basename(f)[:-3] for f in glob.glob(os.path.join(ROOT, "tools", "sets", "*.py")))
    assert len(srcs) == len(files), "art sets section: one tools/sets/*.py per Sets/*.lua (%d, %d)" % (len(srcs), len(files))

    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    want = "{" + ",".join('["%s"]="%s"' % (k, v.replace('"', '\\"')) for k, v in SETS.items()) + "}"
    fwant = "{" + ",".join('["%s"]="%s"' % (k, v) for k, v in FOREVER_SETS.items()) + "}"
    gone = "{" + ",".join('"%s"' % k for k in GONE) + "}"
    r = lua.execute(r'''
      local T = TapCatForever
      local WANT = ''' + want + r'''
      local FWANT, GONE = ''' + fwant + r''', ''' + gone + r'''
      local fails = {}
      local function ck(ok, msg) if not ok then fails[#fails + 1] = msg end end
      local db, cat = T.db, T.cat
      for _, f in ipairs(cat.vframes) do
        f.CreateMaskTexture = function(self, ...) local m = self:CreateTexture(...); m.isMask = true; return m end
      end
      local function shownAnimTex(c)
        local n = 0
        for _, list in pairs(c.anim and c.anim.tex or {}) do for _, t in ipairs(list) do if t:IsShown() then n = n + 1 end end end
        return n
      end
      local tiers = {}
      for _, t in ipairs(T.TIERS) do tiers[t.key] = t end

      -- 1. every set (one per SETS entry), 6 pieces in 6 slots from 6 different bosses of its own dungeon
      --    (a dungeon with fewer than 6 Adventure bosses shares its pieces out evenly among them)
      local nSets, ids, names, bossesSeen = 0, {}, {}, {}
      for key, finalBoss in pairs(WANT) do
        local def = T.COSMETIC_SET_BY_KEY[key]
        ck(def, "set loaded: " .. key)
        if def then
          nSets = nSets + 1
          local t = tiers[def.zone]
          ck(t and def.zone == key, key .. ": its dungeon is the Adventure zone " .. key)
          ck(t and t.bosses[#t.bosses][1] == finalBoss, key .. ": final boss is " .. finalBoss)
          ck(#def.items == 6, key .. ": 6 pieces")
          local slots = {}
          for _, it in ipairs(def.items) do
            slots[it.slot] = true
            ck(not ids[it.id], "unique item id " .. it.id); ids[it.id] = true
            ck(not names[it.name], "unique item name " .. it.name); names[it.name] = true
            ck(it.source == "set" and it.set == key, key .. ": " .. it.id .. " is a set piece")
            -- a boss gives one set piece; a dungeon with fewer than 6 Adventure bosses (The Stockade has 3)
            -- shares its pieces out evenly among them, still all from its own set
            local seen = bossesSeen[it.bossName or "?"]
            local share = (t and #t.bosses < 6) and math.ceil(6 / #t.bosses) or 1
            ck(not seen or (seen.set == key and seen.n < share), "a boss gives one set piece: " .. tostring(it.bossName))
            bossesSeen[it.bossName or "?"] = { set = key, n = (seen and seen.n or 0) + 1 }
            if it.slot == "head" then ck(it.bossName == finalBoss, key .. ": the helm comes from the final boss") end
            -- the hook Adventure reads: the exact boss display name lists this piece (1.7.12: only the
            -- raid's set; a dungeon's set comes all at once from finishing the real dungeon)
            local hit = false
            for _, id in ipairs(T.BOSS_COSMETICS[it.bossName] or {}) do if id == it.id then hit = true end end
            if t and t.raid then
              ck(hit, key .. ": TCF.BOSS_COSMETICS[" .. tostring(it.bossName) .. "] lists " .. it.id)
            else
              ck(not hit and it.realDungeon == key, key .. ": " .. it.id .. " is a real dungeon reward, not an Adventure drop")
            end
            local inZone = false
            for _, b in ipairs(t and t.bosses or {}) do if b[1] == it.bossName then inZone = true end end
            ck(inZone, key .. ": " .. tostring(it.bossName) .. " is a boss of " .. key)
            -- Compendium and tooltips: where it drops, set progress, cosmetic only, plain English
            local how = table.concat(T:HowToGet(it), " | ")
            if t and t.raid then
              local bossLine = "Adventure: " .. it.bossName .. " in " .. t.name
              local _, nBoss = how:gsub((bossLine:gsub("%p", "%%%0")), "")
              ck(nBoss == 1, "how to get " .. it.id .. " names its boss once: " .. how)
            else
              -- (1.7.17 hotfix) only the dungeon's last boss finishes a run, and the line names it
              local last = T.DUNGEON_FINAL_BOSSES[t.key]
              ck(how:find("In WoW: defeat the last boss of ", 1, true) and how:find(t.name, 1, true) and last and how:find(last[1].name, 1, true)
                and not how:find("Adventure:", 1, true), "how to get " .. it.id .. " says defeat the real dungeon's last boss: " .. how)
            end
            ck(how:find(def.name .. " set (", 1, true) and how:find("cosmetic only", 1, true), "set line for " .. it.id .. ": " .. how)
            ck(not how:find("!", 1, true) and not it.name:find("!", 1, true), "no exclamation marks: " .. it.id)
            ck(T.SLOT_BY_KEY[it.slot], key .. ": real slot " .. it.slot)
            ck(T.Icon and T.Icon(it.icon), key .. ": icon for " .. it.id)
          end
          for _, s in ipairs({ "head", "shoulder", "chest", "back", "main", "effect" }) do ck(slots[s], key .. " has a " .. s .. " piece") end
        end
      end
      local nDungeon = 0
      for _, d in ipairs(T.COSMETIC_SETS) do if not d.prof and not d.chest and not d.faire and not d.foreverDungeon and not d.realRaid and not d.advRaid and not d.gift then nDungeon = nDungeon + 1 end end   -- (1.8.0) the Darkmoon Carnival set is the Faire's; (1.8.x) the Forever dungeons' sets below; (2.0) the TapCat Discord giveaway set (test_gifts.py)
      ck(nSets == ''' + str(len(SETS)) + r''' and nDungeon == ''' + str(len(SETS)) + r''', "every dungeon set: " .. nSets .. " / " .. nDungeon)

      -- 1b. (1.8.x) WoW: Forever's own dungeons' sets (foreverDungeon instead of zone): 6 pieces in 6 slots,
      -- each naming a real boss of that dungeon (the helm its last boss), given whole for finishing it
      -- (never an Adventure drop), and their source line names the dungeon's last boss. Every shipped
      -- one, and a stand-in for one key so the checks run while none has shipped.
      local function checkForever(def)
        local key = def.key
        local fd = T.FOREVER_DUNGEON_BY_KEY[def.foreverDungeon or ""]
        ck(fd and not def.zone and def.realDungeon == def.foreverDungeon, key .. ": a WoW: Forever dungeon's set with no Adventure zone: " .. tostring(def.foreverDungeon))
        if not fd then return end
        local bossOk = { [fd.last.name] = true }
        for _, n in ipairs(fd.bosses) do bossOk[n] = true end
        for _, n in ipairs(fd.last.alt or {}) do bossOk[n] = true end
        ck(#def.items == 6, key .. ": 6 pieces")
        local slots = {}
        for _, it in ipairs(def.items) do
          slots[it.slot] = true
          ck(not ids[it.id], "unique item id " .. it.id); ids[it.id] = true
          ck(not names[it.name], "unique item name " .. it.name); names[it.name] = true
          ck(it.source == "set" and it.set == key and it.realDungeon == fd.key, key .. ": " .. it.id .. " is a real dungeon reward")
          ck(bossOk[it.bossName], key .. ": " .. tostring(it.bossName) .. " is a boss of " .. fd.name)
          if it.slot == "head" then ck(it.bossName == fd.last.name, key .. ": the helm comes from the last boss") end
          for _, list in pairs(T.BOSS_COSMETICS) do for _, id in ipairs(list) do ck(id ~= it.id, key .. ": " .. it.id .. " is not an Adventure drop") end end
          local how = table.concat(T:HowToGet(it), " | ")
          ck(how:find("In WoW: defeat the last boss of " .. fd.name .. " (" .. fd.last.name .. ")", 1, true) and not how:find("Adventure:", 1, true),
            "how to get " .. it.id .. " names " .. fd.name .. "'s last boss: " .. how)
          ck(how:find(def.name .. " set (", 1, true) and how:find("cosmetic only", 1, true), "set line for " .. it.id .. ": " .. how)
          ck(not how:find("!", 1, true) and not it.name:find("!", 1, true), "no exclamation marks: " .. it.id)
          ck(T.SLOT_BY_KEY[it.slot], key .. ": real slot " .. it.slot)
        end
        for _, s in ipairs({ "head", "shoulder", "chest", "back", "main", "effect" }) do ck(slots[s], key .. " has a " .. s .. " piece") end
        ck(T.CosmeticSetTag(def) == "WoW: " .. (fd.short or fd.name), key .. ": Item Sets tag " .. tostring(T.CosmeticSetTag(def)))
      end
      local nForever = 0
      for _, d in ipairs(T.COSMETIC_SETS) do if d.foreverDungeon then nForever = nForever + 1; checkForever(d) end end
      do
        local fake = T.AddCosmeticSet({ key = "fdtest", name = "Test Thane", foreverDungeon = "thanes", pieces = {
          { id = "set_fdtest_head", slot = "head", art = "scholo_head", name = "Test Thane Helm", rarity = 4, icon = "INV_Helmet_01", boss = "Durgen Dirgehammer" },
          { id = "set_fdtest_shoulder", slot = "shoulder", art = "scholo_shoulder", name = "Test Thane Shoulders", rarity = 4, icon = "INV_Shoulder_02", boss = "Faldrim Anvilmar" },
          { id = "set_fdtest_chest", slot = "chest", art = "scholo_chest", name = "Test Thane Chest", rarity = 4, icon = "INV_Chest_Plate01", boss = "Magmatus" },
          { id = "set_fdtest_back", slot = "back", art = "scholo_back", name = "Test Thane Cape", rarity = 4, icon = "INV_Misc_Cape_01", boss = "Plunder" },
          { id = "set_fdtest_main", slot = "main", art = "scholo_main", name = "Test Thane Hammer", rarity = 4, icon = "INV_Hammer_01", boss = "Faldrim Anvilmar" },
          { id = "set_fdtest_effect", slot = "effect", art = "scholo_effect", name = "Test Thane Aura", rarity = 4, icon = "Spell_Fire_Fire", boss = "Magmatus" } } })
        checkForever(fake)
        local nb = 0
        for _ in pairs(T.BOSS_COSMETICS) do nb = nb + 1 end
        ck(nb == 6 and not T.BOSS_COSMETICS["Durgen Dirgehammer"], "a Forever set adds no Adventure drops")
        -- a set naming a boss of another dungeon fails the check
        local nFail = #fails
        local wrong = { key = "fdwrong", foreverDungeon = "thanes", realDungeon = "thanes", name = "Wrong", items = {
          { id = "set_fdwrong_head", slot = "head", name = "Wrong Helm", source = "set", set = "fdwrong", realDungeon = "thanes", bossName = "Nanaya", word = "helm" } } }
        T.COSMETIC_SET_BY_KEY.fdwrong = wrong
        checkForever(wrong)
        ck(#fails > nFail, "a piece naming another dungeon's boss is caught")
        for i = #fails, nFail + 1, -1 do if fails[i] ~= "a piece naming another dungeon's boss is caught" then table.remove(fails, i) end end
        T.COSMETIC_SET_BY_KEY.fdwrong = nil
        -- take the stand-in out again
        for _, it in ipairs(fake.items) do
          T.ITEMS[it.id] = nil
          for i = #T.ITEM_LIST, 1, -1 do if T.ITEM_LIST[i] == it then table.remove(T.ITEM_LIST, i) end end
        end
        for i = #T.COSMETIC_SETS, 1, -1 do if T.COSMETIC_SETS[i] == fake then table.remove(T.COSMETIC_SETS, i) end end
        T.COSMETIC_SET_BY_KEY.fdtest = nil
      end
      _G.__nForever = nForever
      -- exactly the shipped Forever sets, and none of the sets taken out of 1.8.0
      local nWant = 0
      for key, fdk in pairs(FWANT) do
        nWant = nWant + 1
        local def = T.COSMETIC_SET_BY_KEY[key]
        ck(def and def.foreverDungeon == fdk, "the " .. key .. " set ships for " .. fdk)
      end
      ck(nForever == nWant, "the WoW: Forever dungeon sets: " .. nForever .. ", want " .. nWant)
      for _, key in ipairs(GONE) do
        ck(not T.COSMETIC_SET_BY_KEY[key], "the " .. key .. " set is not in 1.8.0")
        for _, d in ipairs(T.COSMETIC_SETS) do ck(d.key ~= key and d.foreverDungeon ~= key, "no set for " .. key .. ": " .. d.key) end
      end
      local nBoss = 0
      for b, list in pairs(T.BOSS_COSMETICS) do nBoss = nBoss + 1; ck(#list >= 1, "boss list not empty: " .. b) end
      ck(nBoss == 6, "6 Molten Core bosses give a set piece in Adventure: " .. nBoss)

      -- 2. progress counts owned pieces, and the line marks them
      local mc = T.COSMETIC_SET_BY_KEY.mc
      local have, total = T:CosmeticSetProgress("dim")
      ck(have == 0 and total == 6, "Dire Maul set starts at 0/6")
      local dim = T.COSMETIC_SET_BY_KEY.dim
      db.owned[dim.items[1].id] = 1; db.owned[dim.items[2].id] = 1
      have = T:CosmeticSetProgress("dim")
      ck(have == 2, "two owned pieces count: " .. have)
      local line = table.concat(T:HowToGet(dim.items[3]), " | ")
      ck(line:find("Dire Maul set (2/6)", 1, true), "progress in the set line: " .. line)

      -- 3. wearing each whole set: every layer runs, the paws lift, and it stays cheap
      local worst, worstKey = 0, ""
      for key in pairs(WANT) do
        local def = T.COSMETIC_SET_BY_KEY[key]
        for _, it in ipairs(def and def.items or {}) do db.owned[it.id] = 1; T:Equip(it) end
        local look = T:GetAppearance()
        ck(look.head and look.head.set == key and look.effect and look.effect.set == key, key .. ": whole set worn")
        local ok, err = pcall(function()
          cat:ApplyAppearance(look)
          for i = 1, 30 do _update(0.05) end
          cat:SetPaw("R", false); _update(0.05); cat:SetPaw("R", true); _update(0.05)
        end)
        ck(ok, key .. ": draws without errors: " .. tostring(err))
        local n = shownAnimTex(cat)
        if n > worst then worst, worstKey = n, key end
        ck(n <= 60, key .. ": a whole set shows at most 60 animated textures: " .. n)
        ck(cat.anim and #cat.anim.layers <= 24, key .. ": at most 24 layers: " .. (cat.anim and #cat.anim.layers or 0))
      end
      for _, s in ipairs({ "head", "shoulder", "chest", "back", "main", "effect" }) do T:Unequip(s) end

      -- 4. real gear shoulders: every shoulder icon has its own drawing, worn on the cat
      local icons, nItems, noArt = {}, 0, {}
      for _, g in ipairs(T.GEAR_LIST) do
        if g.slot == "SHOULDER" and g.icon then
          nItems = nItems + 1
          local k = g.icon:lower()
          if not icons[k] then
            icons[k] = g
            local e = T.VEC[k]
            if not (e and e[8] == "shoulder") then noArt[#noArt + 1] = k end
          end
        end
      end
      local nIcons = 0
      for _ in pairs(icons) do nIcons = nIcons + 1 end
      ck(#noArt == 0, "every shoulder icon has a drawing, missing: " .. table.concat(noArt, ", "))
      ck(nIcons >= 40, "shoulder icons: " .. nIcons)
      local sh
      for _, g in ipairs(T.GEAR_LIST) do
        if g.slot == "SHOULDER" and (T:GearTargetSlots(g, db.class) or {})[1] == "SHOULDER" and T.VEC[g.icon:lower()] then sh = g; break end
      end
      ck(sh, "a wearable shoulder item")
      if sh then
        local eq = T:GearEquipped()
        local old = eq.SHOULDER
        eq.SHOULDER = sh.id
        cat:ApplyAppearance(T:GetAppearance())
        -- (1.7.4) armour is drawn as one dyed outfit: the pauldrons of its armour type, in its quality's colours
        ck(cat.vt.shoulder_a:IsShown() and cat.vt.shoulder_a.tex and cat.vt.shoulder_a.tex:find("shoulder_", 1, true),
          "the cat wears the outfit's pauldrons: " .. tostring(cat.vt.shoulder_a.tex))
        local lk = T:GetAppearance().shoulder
        local want = T.GearOutfitColour(lk.art, sh, 0)
        ck(want and lk.c1 == want, "the pauldrons wear the outfit colour")
        -- an icon drawing still exists for every shoulder item (Compendium, tooltips), the switch shows it
        T.GearIconArmour = true; cat:ApplyAppearance(T:GetAppearance())
        ck(cat.vt.shoulder_f:IsShown() and cat.vt.shoulder_f.tex:find(T.VEC[sh.icon:lower()][1], 1, true), "the icon's own pauldrons behind the switch")
        T.GearIconArmour = nil
        -- the Gear page's cat (the paperdoll) shows them, also as a hover preview
        eq.SHOULDER = old
        if not T.window then T:ToggleWindow() end
        local win = T.window
        ck(win and win.preview, "the window's cat")
        if win and win.preview then
          T.UI.ShowTryOn(win, sh)
          ck(win.preview.vt.shoulder_f:IsShown(), "hovering a shoulder item shows it on the Gear page's cat")
          T.UI.HideTryOn(win)
          ck(old ~= nil or not win.preview.vt.shoulder_f:IsShown(), "and takes it off again")
        end
        local doll = false
        for _, s in ipairs(T.GEAR_SLOTS or {}) do if s.key == "SHOULDER" then doll = true end end
        ck(doll, "the paperdoll has a shoulder slot")
      end
      _G.__nShoulderIcons, _G.__nShoulderItems, _G.__worst = nIcons, nItems, worstKey .. " " .. worst
      return table.concat(fails, "\n")
    ''')
    if r:
        raise AssertionError("art sets section:\n" + r)
    g = lua.globals()
    print("art sets section (%d sets x 6 pieces, %d from real dungeons and Molten Core's 6 bosses in BOSS_COSMETICS, %d WoW: Forever dungeon sets and a stand-in, Compendium set lines, budget, most textures: %s; %d shoulder icons with drawings for %d items, Gear page cat): all checks passed"
          % (len(SETS), len(SETS) - 1, g.__nForever, g.__worst, g.__nShoulderIcons, g.__nShoulderItems))

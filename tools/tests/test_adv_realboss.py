# Adventure track D: rewards for killing specific real WoW bosses. Dungeon bosses through
# ENCOUNTER_END (by ID, boss NPC IDs or name), open-world bosses (Hogger) through the units the game lets addons read, secret
# values never compared (the mock knows few events, so units are scanned directly as the
# target-changed and health events would), kill counts per character, "In WoW:" source lines, and the skins that
# moved from Adventure drops to the real bosses.
def check(seed, load_addon):
    lua = load_addon()
    lua.execute("_seed = %d; math.randomseed(_seed)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local bad = {}
      local function ck(c, m) if not c then bad[#bad + 1] = m end end
      -- nothing needs a raid: every real boss is in a dungeon or the open world
      for _, b in ipairs(T.REAL_BOSSES) do
        for _, t in ipairs(T.TIERS) do ck(not (t.raid and t.name == b.place), b.name .. " is not in a raid") end
        for _, rw in ipairs(b.rewards) do ck(T.ITEMS[rw.id] or rw.id:find("^fx_boss_"), "reward item exists: " .. rw.id) end
      end
      -- the moved skins: no longer Adventure drops, now "In WoW:"
      for _, id in ipairs({ "skin_defias", "skin_ragefire", "skin_stonewatcher", "skin_scarlet", "skin_clockwork", "skin_maraudon", "skin_skeletal" }) do
        local how = table.concat(T:HowToGet(T.ITEMS[id]), " / ")
        ck(how:find("In WoW: kill ", 1, true) and not how:find("Adventure: dropped by", 1, true), id .. ": " .. how)
        ck(T.SkinSourceTag(T.ITEMS[id]) == "WoW", id .. " cell tag")
      end
      -- (1.7.12) dungeon bosses' skins are real boss drops now; raid bosses keep theirs in Adventure
      local how = table.concat(T:HowToGet(T.ITEMS.skin_emberheart), " / ")
      ck(how:find("Adventure: dropped by Ragnaros", 1, true), "Adventure keeps its raid boss skins: " .. how)
      for _, boss in ipairs({ "Edwin VanCleef", "Taragaman the Hungerer", "Archaedas", "High Inquisitor Whitemane", "Mekgineer Thermaplugg",
        "Princess Theradras", "Baron Rivendare" }) do ck(not T.SKIN_DROPS[boss], boss .. " no longer drops its skin in Adventure") end
      ck(T.SKIN_DROPS["Ragnaros"], "Ragnaros still drops the Emberheart skin in Adventure")
      -- dungeon bosses: ENCOUNTER_END inside the instance
      _inInstance = "party"
      _fire("PLAYER_ENTERING_WORLD")
      local skinOwned = function() return T.db.owned.skin_defias end
      local n0 = T:RealBossKills("vancleef")
      _fire("ENCOUNTER_END", 1, "Edwin VanCleef", 1, 5, 0)
      ck(T:RealBossKills("vancleef") == n0, "a wipe (success 0) is not a kill")
      _fire("ENCOUNTER_END", 1, _SECRET, 1, 5, 1)
      _fire("ENCOUNTER_END", 1, "Edwin VanCleef", 1, 5, _SECRET)
      ck(T:RealBossKills("vancleef") == n0, "secret names or results are skipped without comparing them")
      for i = 1, 80 do if not skinOwned() then _fire("ENCOUNTER_END", 1, "Edwin VanCleef", 1, 5, 1) end end
      ck(skinOwned() and T:RealBossKills("vancleef") >= 1, "killing the real Edwin VanCleef can give the Defias Bandit Cat")
      local k = T:RealBossKills("vancleef")
      how = table.concat(T:HowToGet(T.ITEMS.rb_arugal_hood), " / ")
      ck(how:find("In WoW: kill Archmage Arugal in Shadowfang Keep with TapCatForever on, 20% chance each kill", 1, true), "Arugal's hood source: " .. how)
      _fire("ENCOUNTER_END", 2, "Arugal", 1, 5, 1)
      ck(T:RealBossKills("arugal") == 1, "an alias name counts")
      how = table.concat(T:HowToGet(T.ITEMS.rb_arugal_hood), " / ")
      ck(T.db.owned.rb_arugal_hood or how:find("You have killed Archmage Arugal once on this character", 1, true), "kills are tracked: " .. how)
      _inInstance = false
      _fire("ZONE_CHANGED_NEW_AREA")
      -- open-world: Hogger through the target
      local unit = { name = "Hogger", dead = false, denied = false, combat = true, guid = "Creature-0-1-2-3-448-0001" }
      local saved = { UnitExists, UnitName, UnitIsDead, UnitIsTapDenied, UnitAffectingCombat, UnitGUID }
      UnitExists = function(u) return u == "player" or (u == "target" and unit ~= nil) end
      UnitName = function(u) if u == "target" and unit then return unit.name end return _charName end
      UnitIsDead = function(u) return u == "target" and unit and unit.dead or false end
      UnitIsTapDenied = function(u) return u == "target" and unit and unit.denied end
      UnitAffectingCombat = function(u) return unit and unit.combat end
      UnitGUID = function(u) if u == "target" and unit then return unit.guid end end
      local h0 = T:RealBossKills("hogger")
      -- dead without being fought first: not yours
      unit.dead = true
      T:RealBossScanUnit("target")
      ck(T:RealBossKills("hogger") == h0, "a dead Hogger you never fought doesn't count")
      -- fought and seen dead: counts once, gives the bandana
      unit.dead = false
      T:RealBossScanUnit("target")
      _clock = _clock + 20
      unit.dead = true
      T:RealBossScanUnit("target")
      _fire("PLAYER_REGEN_ENABLED")
      ck(T:RealBossKills("hogger") == h0 + 1 and T.db.owned.rb_hogger_bandana, "killing Hogger counts once and gives the bandana: " .. T:RealBossKills("hogger"))
      -- tapped by someone else: not yours
      unit.guid, unit.dead, unit.denied = "Creature-0-1-2-3-448-0002", false, true
      T:RealBossScanUnit("target")
      unit.dead = true
      T:RealBossScanUnit("target")
      ck(T:RealBossKills("hogger") == h0 + 1, "someone else's Hogger doesn't count")
      -- a secret name is skipped (comparing it would raise an error in the mock)
      unit.name, unit.dead, unit.denied = _SECRET, false, false
      T:RealBossScanUnit("target")
      -- a client in another language: Hogger matched by the NPC ID in his GUID
      _clock = _clock + 400
      unit.name, unit.guid, unit.dead, unit.denied = "Hogger le Gnoll", "Creature-0-1-2-3-448-0003", false, false
      T:RealBossScanUnit("target")
      _clock = _clock + 10
      unit.dead = true
      T:RealBossScanUnit("target")
      ck(T:RealBossKills("hogger") == h0 + 2, "Hogger counts by his NPC ID whatever his name says")
      -- a nameplate is looked at on its health events only once it is known to be the boss
      local scans = 0
      local S = T.RealBossScanUnit
      T.RealBossScanUnit = function(self, u, ...) scans = scans + 1; return S(self, u, ...) end
      -- (the mock doesn't know these events, so the handler is called as the game would)
      local ev = T.realBossEvents
      ev.scripts.OnEvent(ev, "UNIT_HEALTH", "nameplate7")
      ck(scans == 0, "an unknown nameplate's health events cost nothing")
      ev.scripts.OnEvent(ev, "NAME_PLATE_UNIT_ADDED", "nameplate7")
      ev.scripts.OnEvent(ev, "UNIT_HEALTH", "nameplate7")
      ck(scans == 1 and not T.realBossPlates.nameplate7, "a nameplate that isn't a watched boss is looked at once, when it appears")
      T.RealBossScanUnit = S
      UnitExists, UnitName, UnitIsDead, UnitIsTapDenied, UnitAffectingCombat, UnitGUID = unpack(saved)
      -- dungeon bosses in another language: matched through the boss frames' NPC IDs
      _inInstance = "party"
      _fire("PLAYER_ENTERING_WORLD")
      local G = UnitGUID
      UnitGUID = function(u) if u == "boss1" then return "Creature-0-1-2-3-7800-0001" end return G(u) end
      local th0 = T:RealBossKills("thermaplugg")
      T.realBossEvents.scripts.OnEvent(T.realBossEvents, "ENCOUNTER_START", 382, "Mekgineer Thermadrahtel", 1, 5)
      UnitGUID = G
      _fire("ENCOUNTER_END", 382, "Mekgineer Thermadrahtel", 1, 5, 1)
      ck(T:RealBossKills("thermaplugg") == th0 + 1, "a translated encounter name counts through the boss's NPC ID")
      -- a secret boss GUID is skipped without comparing it
      UnitGUID = function(u) if u == "boss1" then return _SECRET end return G(u) end
      T.realBossEvents.scripts.OnEvent(T.realBossEvents, "ENCOUNTER_START", 383, "Someone", 1, 5)
      UnitGUID = G
      _fire("ENCOUNTER_END", 383, "Someone", 1, 5, 1)
      local last = T.realBossLog[1] or ""
      ck(last:find("unmatched encounter: Someone (ID 383)", 1, true), "unmatched encounters are logged with their ID: " .. last)
      -- an encounter ID listed on a boss counts first
      T.REAL_BOSS_BY_ENCOUNTER[9999] = T.REAL_BOSS_BY_KEY.drakkisath
      local d0 = T:RealBossKills("drakkisath")
      _fire("ENCOUNTER_END", 9999, "Feldmarschall Drakkisath", 1, 5, 1)
      ck(T:RealBossKills("drakkisath") == d0 + 1, "a known encounter ID counts")
      T.REAL_BOSS_BY_ENCOUNTER[9999] = nil
      _inInstance = false
      _fire("ZONE_CHANGED_NEW_AREA")
      -- the moved skins still count as rare skins for the Tiger King achievement
      local ds0 = T:GetStat("dropSkins")
      local owned = T.db.owned.skin_ragefire
      T.db.owned.skin_ragefire = owned or 1
      ck(owned or T:GetStat("dropSkins") == ds0 + 1, "a skin from a real boss counts for dropSkins: " .. ds0 .. " -> " .. T:GetStat("dropSkins"))
      ck(T:GetStat("dropSkins") >= 1, "dropSkins sees the moved skins")
      -- the new cosmetics are cosmetic only and labelled "In WoW:"
      for _, id in ipairs({ "rb_hogger_bandana", "rb_arugal_hood", "rb_drakkisath_crown" }) do
        local it = T.ITEMS[id]
        ck(it and it.source == "realboss", id .. " exists")
        local lines = {}
        local tt = { AddLine = function(_, l) lines[#lines + 1] = l end }
        T.db.owned[id] = nil
        T:ItemTooltip(tt, it)
        local all = table.concat(lines, " / ")
        ck(all:find("Cosmetic", 1, true) and all:find("In WoW: kill ", 1, true) and not all:find("!", 1, true), id .. " tooltip: " .. all)
      end
      return table.concat(bad, "; ")
    ''')
    if r:
        raise AssertionError("adventure real bosses: " + r)
    print("adventure real bosses section (ENCOUNTER_END kills, Hogger by target and NPC ID, encounters by boss NPC ID and ID, dropSkins, secret values skipped, kill counts, In WoW: lines, 3 skins moved from Adventure): all checks passed")

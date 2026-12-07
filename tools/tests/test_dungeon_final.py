# 1.7.17 hotfix: a real dungeon run is finished only when its last boss dies (ENCOUNTER_END with
# success), matched by encounter ID, the boss units' NPC IDs (any language) or the English name.
# Places whose wings WoW runs as separate instances (Scarlet Monastery, Dire Maul, Blackrock Spire,
# Stratholme) finish on any wing's last boss. Leaving after a wipe or after a few bosses gives
# nothing; the group finder's completion still counts; an old save's run carries on.
def check(seed, load_addon):
    lua = load_addon()
    lua.execute("_seed = %d; math.randomseed(_seed)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local db = T.db
      local bad = {}
      local function ck(c, m) if not c then bad[#bad + 1] = m end end
      -- count the real completions: the set and companion are handed out here
      local grants = 0
      local grant = T.GrantRealDungeonReward
      T.GrantRealDungeonReward = function(self, run) grants = grants + 1; return grant(self, run) end
      local GI, UG = GetInstanceInfo, UnitGUID
      local place = { "The Deadmines", 36 }
      GetInstanceInfo = function() return place[1], _inInstance, 1, "Normal", 5, 0, false, place[2] end
      local bossNpc
      UnitGUID = function(u) if u == "boss1" and bossNpc then return "Creature-0-1-2-3-" .. bossNpc .. "-0001" end return nil end
      local ev = T.realBossEvents
      local function enter(name, id, kind) place = { name, id }; _inInstance = kind or "party"; _fire("PLAYER_ENTERING_WORLD") end
      local function leave(longAgo)
        _inInstance = false; _fire("ZONE_CHANGED_NEW_AREA")
        local run = db.dungeonRun
        if run and longAgo then run.leftAt = run.leftAt - 3600; _fire("ZONE_CHANGED_NEW_AREA") end
      end
      local function kill(id, name, npc, success)
        bossNpc = npc
        ev.scripts.OnEvent(ev, "ENCOUNTER_START", id, name, 1, 5)
        _fire("ENCOUNTER_END", id, name, 1, 5, success == nil and 1 or success)
        bossNpc = nil
      end

      -- every dungeon and raid has its last boss (or one per wing), with NPC and encounter IDs
      for mapId, key in pairs(T.INSTANCE_TIER) do
        local list = T.DUNGEON_FINAL_BOSSES[key]
        ck(list and #list >= 1, "a last boss for " .. key)
        for _, b in ipairs(list or {}) do
          ck(b.name and #b.npc >= 1 and #b.enc >= 1 and b.tier == key, "names, NPC and encounter IDs: " .. key .. " " .. tostring(b.name))
          ck(#list == 1 or b.wing, "a wing for each of " .. key .. "'s last bosses")
        end
      end
      ck(#T.DUNGEON_FINAL_BOSSES.sm == 4 and #T.DUNGEON_FINAL_BOSSES.dim == 3 and #T.DUNGEON_FINAL_BOSSES.brs == 2 and #T.DUNGEON_FINAL_BOSSES.strat == 2,
        "wings: Scarlet Monastery 4, Dire Maul 3, Blackrock Spire 2, Stratholme 2")

      -- 1. a wipe on the first boss, then leaving (even after a long time inside): nothing
      local coins0, dung0 = db.coins, db.stats.dungeons or 0
      enter("The Deadmines", 36)
      kill(2741, "Rhahk'Zor", nil, 0)
      db.dungeonRun.start = db.dungeonRun.start - 4000
      leave(true)
      ck(grants == 0 and not T:CompanionOwned("alleycat") and (db.stats.dungeons or 0) == dung0, "a wipe and leaving gives nothing")
      ck(db.dungeonRun == nil, "the run is dropped once you stay out")
      ck(db.coins == coins0, "a wipe pays no TapCoins")

      -- 2. two bosses that aren't the last, then leaving after 6 minutes: their TapCoins, nothing else
      local chat0 = db.ui.chat
      db.ui.chat = true
      enter("The Deadmines", 36)
      kill(2741, "Rhahk'Zor")
      kill(2742, "Sneed")
      db.ui.chat = chat0
      ck(db.dungeonRun.bosses == 2 and db.coins == coins0 + 10, "two bosses: 2 in the run and 10 TapCoins")
      local said = false
      for _, l in ipairs(_chat) do if l:find("Boss defeated: +5 TapCoins (2 bosses this run). Defeat Edwin VanCleef to finish the run.", 1, true) then said = true end end
      ck(said, "the chat line says which boss finishes the run")
      db.dungeonRun.start = db.dungeonRun.start - 400
      leave(false)
      ck(grants == 0 and not T:CompanionOwned("alleycat"), "leaving after 2 bosses gives nothing (the bug)")
      ck(db.dungeonRun and db.dungeonRun.leftAt, "the run waits for you to come back")
      -- coming back carries on, and the last boss finishes it: the companion once
      enter("The Deadmines", 36)
      ck(db.dungeonRun and not db.dungeonRun.leftAt and db.dungeonRun.bosses == 2, "back in: the run carries on")
      kill(2747, "Edwin VanCleef")
      ck(grants == 1 and T:CompanionOwned("alleycat") and (db.stats.dungeons or 0) == dung0 + 1, "the last boss finishes the run: Alley Cat")
      ck(db.dungeonRun.rewarded, "the run is finished")
      local box = T.dungeonRewardWin
      ck(box and box:IsShown() and box.title:GetText() == "You completed The Deadmines", "the reward box")
      if box then box:Hide() end
      kill(2747, "Edwin VanCleef")
      _fire("LFG_COMPLETION_REWARD")
      ck(grants == 1 and (db.stats.dungeons or 0) == dung0 + 1, "the same run finishes once")
      leave(false)
      ck(db.dungeonRun == nil, "a finished run ends when you leave")

      -- 3. Scarlet Monastery: each wing's last boss finishes a run there (the set and the companion)
      local sm = T.COSMETIC_SET_BY_KEY.sm
      db.dungeonDay = nil
      enter("Scarlet Monastery", 189)
      kill(444, "Interrogator Vishas")
      ck(grants == 1 and not db.owned[sm.items[1].id], "Interrogator Vishas isn't the Graveyard's last boss")
      kill(2779, "Bloodmage Thalnos")
      ck(grants == 2 and db.owned[sm.items[1].id] and T:CompanionOwned("crusaderlion"), "Bloodmage Thalnos finishes a Graveyard run: the set and the Lioness")
      leave(true)
      -- another cat, the Library, another language and a hidden encounter ID: the boss's NPC ID
      local other = db.class == "MAGE" and "WARRIOR" or "MAGE"
      T:SetClass(other)
      ck(not T.db.owned[sm.items[1].id], "the other cat doesn't have the set yet")
      enter("Scarlet Monastery", 189)
      kill(_SECRET, "Hundemeister Loksey", 3974)
      ck(grants == 2, "Houndmaster Loksey isn't the last boss")
      -- a last boss of another dungeon (its NPC ID) doesn't finish a Scarlet Monastery run
      kill(_SECRET, "Edwin van Cleef", 639)
      ck(grants == 2, "another dungeon's last boss doesn't count here")
      kill(_SECRET, "Arkanist Doan", 6487)
      ck(grants == 3 and T.db.owned[sm.items[1].id], "Arcanist Doan by NPC ID, with a German name and a hidden encounter ID")
      leave(true)
      -- the English name alone (an encounter ID this version doesn't know)
      T:SetClass(db.class == "MAGE" and "WARRIOR" or "MAGE")
      enter("Scarlet Monastery", 189)
      kill(999001, "High Inquisitor Whitemane")
      ck(grants == 4, "the Cathedral's last boss by its English name")
      leave(true)
      -- secret success values are never compared and count nothing
      enter("Scarlet Monastery", 189)
      kill(448, "Herod", 3975, _SECRET)
      ck(grants == 4 and db.dungeonRun.bosses == 0, "a secret success value counts nothing")
      kill(448, "Herod", 3975)
      ck(grants == 5, "Herod finishes an Armory run")
      leave(true)

      -- 4. a raid: its last boss too
      local raids0 = db.stats.raids or 0
      enter("Molten Core", 409, "raid")
      for i, id in ipairs({ 663, 664, 665, 666 }) do kill(id, "Boss " .. i) end
      db.dungeonRun.start = db.dungeonRun.start - 4000
      leave(false)
      enter("Molten Core", 409, "raid")
      ck(grants == 5 and (db.stats.raids or 0) == raids0, "four raid bosses and leaving: nothing")
      kill(672, "Ragnaros")
      ck(grants == 6 and (db.stats.raids or 0) == raids0 + 1, "Ragnaros finishes Molten Core")
      leave(true)

      -- 5. the group finder's completion still counts
      enter("Razorfen Kraul", 47)
      _fire("LFG_COMPLETION_REWARD")
      ck(grants == 7, "LFG_COMPLETION_REWARD still finishes a run")
      leave(true)

      -- 6. a place that can't be told (hidden map ID and name): its last boss says where it was
      enter(_SECRET, _SECRET)
      ck(db.dungeonRun and db.dungeonRun.id == -1, "a hidden place")
      kill(2785, "Amnennar the Coldbringer")
      ck(grants == 8 and db.dungeonRun.tierKey == "rfd" and T.RealDungeonTier(db.dungeonRun).key == "rfd", "the last boss names the place")
      leave(true)

      -- 7. an old save: a run in progress (2 bosses, left a minute ago) carries on and only its last
      -- boss finishes it; an old run left inside after 3 bosses gives nothing on leaving
      db.dungeonRun = { id = 70, name = "Uldaman", type = "party", bosses = 2, start = time() - 1200, rewarded = false, leftAt = time() - 60 }
      enter("Uldaman", 70)
      ck(db.dungeonRun.bosses == 2 and not db.dungeonRun.leftAt, "the old run carries on")
      kill(553, "Grimlok")
      ck(grants == 8 and db.dungeonRun.bosses == 3, "Grimlok isn't Uldaman's last boss")
      kill(554, "Archaedas")
      ck(grants == 9, "Archaedas finishes the old run")
      leave(true)
      db.dungeonRun = { id = 209, name = "Zul'Farrak", type = "party", bosses = 3, start = time() - 4000, rewarded = false }
      _inInstance = "party"; place = { "Zul'Farrak", 209 }
      leave(true)
      ck(grants == 9 and db.dungeonRun == nil, "an old run with 3 bosses ends with nothing when you leave")
      db.dungeonRun = "broken"
      enter("Zul'Farrak", 209)
      ck(type(db.dungeonRun) == "table" and db.dungeonRun.bosses == 0, "an unreadable old run is replaced")
      kill(600, "Chief Ukorz Sandscalp")
      ck(grants == 10, "Chief Ukorz Sandscalp finishes Zul'Farrak")
      leave(true)

      -- 9. two encounters at once (BRD: the Emperor and Moira): Moira dying first doesn't finish the run,
      -- a wipe on the Emperor neither, his kill does
      local units = {}
      UnitGUID = function(u) local n = units[u]; if n then return "Creature-0-1-2-3-" .. n .. "-0001" end return nil end
      enter("Blackrock Depths", 230)
      units = { boss1 = 9019, boss2 = 8929 }
      ev.scripts.OnEvent(ev, "ENCOUNTER_START", 2790, "Emperor Dagran Thaurissan", 1, 5)
      ev.scripts.OnEvent(ev, "ENCOUNTER_START", 2789, "Princess Moira Bronzebeard", 1, 5)
      ev.scripts.OnEvent(ev, "INSTANCE_ENCOUNTER_ENGAGE_UNIT")
      _fire("ENCOUNTER_END", 2789, "Princess Moira Bronzebeard", 1, 5, 1)
      ck(grants == 10 and not db.dungeonRun.rewarded and db.dungeonRun.bosses == 1, "Moira first, with the Emperor still fighting: not finished")
      _fire("ENCOUNTER_END", 2790, "Emperor Dagran Thaurissan", 1, 5, 0)
      ck(grants == 10 and not db.dungeonRun.rewarded, "a wipe on the Emperor: not finished")
      units = { boss1 = 9019 }
      ev.scripts.OnEvent(ev, "ENCOUNTER_START", 2790, "Emperor Dagran Thaurissan", 1, 5)
      _fire("ENCOUNTER_END", 2790, "Emperor Dagran Thaurissan", 1, 5, 1)
      ck(grants == 11 and db.dungeonRun.rewarded, "the Emperor's kill finishes it")
      units = {}
      leave(true)
      -- the same pull with an unknown Moira encounter ID: the Emperor's NPC still doesn't count while he fights
      enter("Blackrock Depths", 230)
      units = { boss1 = 9019, boss2 = 8929 }
      ev.scripts.OnEvent(ev, "ENCOUNTER_START", 2790, "Emperor Dagran Thaurissan", 1, 5)
      ev.scripts.OnEvent(ev, "ENCOUNTER_START", 999002, "Prinzessin Moira Bronzebart", 1, 5)
      _fire("ENCOUNTER_END", 999002, "Prinzessin Moira Bronzebart", 1, 5, 1)
      ck(grants == 11 and not db.dungeonRun.rewarded, "an unknown encounter while the Emperor fights: not finished")
      units = {}
      leave(true)
      -- an encounter that started alone still finds its last boss by NPC ID (another language, unknown ID)
      enter("Blackrock Depths", 230)
      units = { boss1 = 9019 }
      ev.scripts.OnEvent(ev, "ENCOUNTER_START", 999003, "Imperator Dagran Thaurissan", 1, 5)
      _fire("ENCOUNTER_END", 999003, "Imperator Dagran Thaurissan", 1, 5, 1)
      ck(grants == 12 and db.dungeonRun.rewarded, "the Emperor by NPC ID with an unknown encounter ID")
      units = {}
      leave(true)

      -- 10. WoW: Forever's Sunken Temple encounter ID for the Shade (3584), a German name, no boss units
      enter("Der Tempel von Atal'Hakkar", 109)
      kill(3583, "Avatar von Hakkar")
      ck(grants == 12, "the Avatar of Hakkar isn't the last boss")
      kill(3584, "Schemen von Eranikus")
      ck(grants == 13 and db.dungeonRun.rewarded, "Forever's Shade of Eranikus (3584) finishes Sunken Temple")
      leave(true)

      -- 11. a WoW: Forever dungeon with no Adventure zone finishes on its own last boss
      db.dungeonDay = nil
      local fd0 = db.stats.dungeons or 0
      enter("Forever Dungeon", 2959)
      kill(3298, "Arcane Anomaly")
      ck(db.dungeonRun and not db.dungeonRun.rewarded and (db.stats.dungeons or 0) == fd0, "its first boss doesn't finish it")
      kill(3303, "Shade of the Archmage")
      ck(db.dungeonRun.rewarded and (db.stats.dungeons or 0) == fd0 + 1, "its last boss finishes the run")
      leave(true)
      -- another place's last encounter doesn't finish a run there
      enter("Forever Dungeon", 2970)
      kill(3303, "Shade of the Archmage")
      ck(not db.dungeonRun.rewarded, "another Forever dungeon's last boss doesn't count here")
      local fl = table.concat(T:DungeonBannerLines() or {}, " / ")
      ck(fl:find("Min'loth the Serpent", 1, true), "the banner names its last boss: " .. fl)
      kill(3479, "Min'loth the Serpent")
      ck(db.dungeonRun.rewarded, "Min'loth finishes it")
      leave(true)
      UnitGUID = function(u) if u == "boss1" and bossNpc then return "Creature-0-1-2-3-" .. bossNpc .. "-0001" end return nil end

      -- 8. what players read: the last boss, by name
      ck(T.DungeonFinishText("dm") == "the last boss of The Deadmines (Edwin VanCleef)", "the Deadmines text: " .. tostring(T.DungeonFinishText("dm")))
      local smText = T.DungeonFinishText("sm") or ""
      ck(smText:find("a Scarlet Monastery wing", 1, true) and smText:find("Bloodmage Thalnos in the Graveyard", 1, true)
        and smText:find("or High Inquisitor Whitemane in the Cathedral", 1, true), "the Scarlet Monastery text: " .. smText)
      ck(T.DUNGEON_CHEST_TEXT:find("Defeat the last boss of a real dungeon", 1, true), "the real dungeon text: " .. T.DUNGEON_CHEST_TEXT)
      local lines = {}
      local tt = { AddLine = function(_, l) lines[#lines + 1] = l end, SetOwner = function() end, Show = function() end, AddDoubleLine = function() end }
      T:CompanionTooltip(tt, T.COMPANION_BY_KEY.ghostkit)
      local comp = table.concat(lines, " / ")
      ck(comp:find("defeat the last boss of Scholomance (Darkmaster Gandling)", 1, true), "the companion tooltip: " .. comp)
      local how = table.concat(T:HowToGet(T.COSMETIC_SET_BY_KEY.brd.items[1]), " / ")
      ck(how:find("defeat the last boss of Blackrock Depths (Emperor Dagran Thaurissan)", 1, true), "the set piece's source: " .. how)
      -- the banner: its tooltip names the last boss
      place = { "Shadowfang Keep", 33 }
      _inInstance = "party"
      T:ToggleWindow()
      _fire("PLAYER_ENTERING_WORLD")
      local bl = T:DungeonBannerLines() or {}
      local banner = table.concat(bl, " / ")
      ck(banner:find("the last boss of Shadowfang Keep (Archmage Arugal)", 1, true), "the banner tooltip: " .. banner)
      local short = T:DungeonBannerShort() or {}
      ck((short[2] or ""):find("Archmage Arugal", 1, true), "the banner names the last boss: " .. tostring(short[2]))
      ck(T.DungeonOtherFinalKill(2959, 3303) and not T.DungeonOtherFinalKill(2959, _SECRET), "Forever's last bosses by plain encounter ID only")
      for _, s in ipairs({ T.DUNGEON_CHEST_TEXT, smText, comp, how, banner, short[2] or "" }) do
        ck(not s:find("!", 1, true) and not s:find("\226\128\148", 1, true), "plain text: " .. s)
      end
      leave(true)
      GetInstanceInfo, UnitGUID = GI, UG
      return table.concat(bad, "; ")
    ''')
    if r:
        raise AssertionError("dungeon last boss: " + r)
    print("dungeon last boss section (a wipe or a few bosses and leaving give nothing, the last boss finishes the run once, "
          "Scarlet Monastery wings, NPC IDs in another language, English names, raids, the group finder, hidden places, old saves, "
          "player texts name the last boss): all checks passed")

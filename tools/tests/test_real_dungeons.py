# 1.7.12 Gear from TapCat, looks from real dungeons. Finishing a real dungeon in WoW gives its cosmetic
# set (all six pieces at once) and its companion cat in a "You completed ..." box, the first time each
# cat finishes it; no gear chest any more. Adventure bosses no longer drop dungeon set pieces or the
# dungeon companions (raid ones stay), dungeon bosses' skins are real boss drops. Instances are matched
# by map ID or name. The Compendium's Real Dungeons page lists every dungeon's rewards; real dungeon
# items carry a WoW tag and sort after TapCat ones.
def check(seed, load_addon):
    lua = load_addon()
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local db = T.db
      local sm = T.COSMETIC_SET_BY_KEY.sm
      -- matching a run to its dungeon
      ck(T.RealDungeonTier({ id = 189, name = "?" }).key == "sm", "map ID 189 is Scarlet Monastery")
      ck(T.RealDungeonTier({ id = -1, name = "Scarlet Monastery Library" }).key == "sm", "a wing's name")
      ck(T.RealDungeonTier({ id = -1, name = "Dire Maul - East" }).key == "dim", "Dire Maul East")
      ck(T.RealDungeonTier({ id = -1, name = "The Temple of Atal'Hakkar" }).key == "st", "Sunken Temple's other name")
      ck(T.RealDungeonTier({ id = -1, name = "Orgrimmar" }) == nil, "not a dungeon")
      -- finishing Scarlet Monastery: the whole set and the Crusader Lion, no chest
      local chests0 = T:ChestCount()
      for _, it in ipairs(sm.items) do ck(not db.owned[it.id], "not owned yet: " .. it.id) end
      T:DungeonComplete({ id = 189, name = "Scarlet Monastery", type = "party", kills = 4 })
      for _, it in ipairs(sm.items) do ck(db.owned[it.id], "owned after the run: " .. it.id) end
      ck(T:CompanionOwned("crusaderlion"), "the Crusader Lion companion")
      ck(T:ChestCount() == chests0, "no Dungeon Chest any more (" .. chests0 .. " -> " .. T:ChestCount() .. ")")
      local box = T.dungeonRewardWin
      ck(box and box:IsShown() and box.title:GetText() == "You completed Scarlet Monastery" and box.sub:GetText() == "Here's your reward for your " .. T.CLASS_BY_KEY[db.class].name .. " cat",
        "the reward box: " .. tostring(box and box.title:GetText()))
      local rows = 0
      for _, rw in ipairs(box.rows) do if rw:IsShown() then rows = rows + 1 end end
      ck(rows == 7, "6 pieces and the companion in the box: " .. rows)
      ck(not box.note:GetText():find("!", 1, true), "plain text")
      -- Wear the set
      box.wear.scripts.OnClick(box.wear)
      local worn = 0
      for _, it in ipairs(sm.items) do if T:IsEquipped(it) then worn = worn + 1 end end
      ck(worn >= 5, "Wear the set puts it on: " .. worn)
      ck(not box:IsShown(), "and closes the box")
      -- again: nothing new, no box
      box:Hide()
      T:DungeonComplete({ id = 189, name = "Scarlet Monastery", type = "party", kills = 4 })
      ck(not box:IsShown(), "a second run: no box")
      -- (1.8.0) the Deadmines gives its set as well as its companion; a set named "The ..." reads
      -- "The Deadmines set", not "The The Deadmines set"
      T:DungeonComplete({ id = 36, name = "The Deadmines", type = "party", kills = 5 })
      ck(T:CompanionOwned("alleycat") and box:IsShown() and box.title:GetText() == "You completed The Deadmines", "Deadmines: Alley Cat")
      ck(box.wear:IsShown() and T.db.owned[T.COSMETIC_SET_BY_KEY.dm.items[1].id], "Deadmines: its set, with a Wear button")
      local note = box.note:GetText() or ""
      ck(note:find("The Deadmines set is cosmetic only", 1, true) and not note:find("The The", 1, true), "Deadmines note: " .. note)
      box:Hide()
      -- another cat gets the set by finishing it with that cat
      local other = db.class == "MAGE" and "WARRIOR" or "MAGE"
      T:SetClass(other)
      ck(not T.db.owned[sm.items[1].id], "the other cat doesn't have it")
      T:DungeonComplete({ id = 189, name = "Scarlet Monastery", type = "party", kills = 4 })
      ck(T.db.owned[sm.items[1].id], "the other cat gets it from its own run")
      -- Adventure: no dungeon set pieces or dungeon companions; raids keep theirs
      ck(not T.BOSS_COSMETICS["High Inquisitor Whitemane"], "Whitemane drops nothing in Adventure")
      ck(T.BOSS_COSMETICS["Ragnaros"], "Ragnaros still drops Molten Core set pieces")
      local s = T:CompanionState()
      s.owned.ghostkit = nil
      local idx; for i, t in ipairs(T.TIERS) do if t.key == "scholo" then idx = i end end
      T:CompanionEarnFromClear(idx)
      ck(not T:CompanionOwned("ghostkit"), "clearing Scholomance in Adventure gives no companion")
      local mcIdx; for i, t in ipairs(T.TIERS) do if t.key == "mc" then mcIdx = i end end
      s.owned.firecat = nil
      T:CompanionEarnFromClear(mcIdx)
      ck(T:CompanionOwned("firecat"), "clearing Molten Core in Adventure still gives its companion")
      -- dungeon boss skins: real bosses
      ck(not T.SKIN_DROPS["High Inquisitor Whitemane"] and not T.SKIN_DROPS["Baron Rivendare"], "dungeon boss skins left Adventure")
      ck(T:ItemFromRealDungeon(T.ITEMS.skin_scarlet) and T:ItemFromRealDungeon(T.ITEMS.skin_party), "real boss and run skins are real dungeon items")
      ck(not T:ItemFromRealDungeon(T.ITEMS.skin_emberheart), "Ragnaros' skin is an Adventure drop")
      -- the Compendium: Real Dungeons page and the WoW tag
      local f = T:CreateCompendium(); f:Show()
      f.cat = "real"; f.filter = "all"; f:Refresh()
      ck(f.realView and f.realView:IsShown(), "Real Dungeons page")
      -- (1.8.0) every dungeon has a set now, and the WoW: Forever dungeons' sets add rows, so the list runs onto more pages
      local names = {}
      for p = 1, 10 do
        f.page = p; f:Refresh()
        if f.page ~= p then break end
        for _, rw in ipairs(f.realView.rows) do if rw:IsShown() then names[#names + 1] = rw.name:GetText() end end
      end
      f.page = 1; f:Refresh()
      local joined = table.concat(names, ", ")
      ck(joined:find("Ragefire Chasm", 1, true) and joined:find("Razorfen Downs", 1, true), "the new dungeon sets have rows: " .. joined)
      ck(joined:find("Scarlet Monastery", 1, true) and joined:find("Stratholme", 1, true) and joined:find("Any real dungeon", 1, true), "its rows: " .. joined)
      f.cat = "cos"; f.slot = "head"; f:Refresh()
      return table.concat(fails, "; ")
    ''')
    if r:
        raise AssertionError("real dungeons: " + r)
    print("real dungeons section (map IDs and names, the whole set and the companion in a reward box, no chest, Wear the set, once per cat, "
          "Adventure keeps only raid rewards, real boss skins, the Real Dungeons page): all checks passed")

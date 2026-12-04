# 1.7.12 Chest sets: four cosmetic sets only chests drop, one per rarity (Lucky Prospector Uncommon,
# Corsair's Plunder Rare, Dragon's Hoard Epic, Vaultkeeper Legendary). A chest that gives a cosmetic
# often gives a missing piece of its rarity's set; never a dungeon set piece. Their how-to-get lines
# name exactly the chests that can roll that rarity.
def check(seed, load_addon):
    lua = load_addon()
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local want = { [2] = "thpros", [3] = "thcors", [4] = "thhoard", [5] = "thvault" }
      for rar, key in pairs(want) do
        local def = T.COSMETIC_SET_BY_KEY[key]
        ck(def and def.chest == rar and #def.items == 6, key .. ": a 6-piece chest set of rarity " .. rar)
        if def then
          local got = {}
          for i = 1, 400 do local it = T:RollChestSetPiece(rar); if it then got[it.id] = true; ck(it.chestSet == rar, "piece of the right set") end end
          local n = 0; for _ in pairs(got) do n = n + 1 end
          ck(n == 6, key .. ": every piece can drop (" .. n .. ")")
          local how = table.concat(T:HowToGet(def.items[1]), " | ")
          ck(how:find("Found in chests", 1, true) and how:find(def.name .. " set (", 1, true), key .. ": how to get: " .. how)
          ck(not T:ItemFromRealDungeon(def.items[1]), key .. ": earned inside TapCat")
          for _, it in ipairs(def.items) do T.db.owned[it.id] = 1 end
          ck(T:RollChestSetPiece(rar) == nil, key .. ": nothing once the whole set is owned")
        end
      end
      ck(T:ChestSetSources(5) == "Adventurer's Strongboxes and Heroic Caches", "Legendary: " .. T:ChestSetSources(5))
      -- (1.8.0) the Cat Treat Pouch no longer drops, so it is not named; old ones still can hold a piece
      ck(T:ChestSetSources(2):find("Adventurer's Strongboxes", 1, true) and not T:ChestSetSources(2):find("Pouch", 1, true), "Uncommon: " .. T:ChestSetSources(2))
      -- chests never hand out dungeon set pieces
      for i = 1, 300 do
        local it = T:RollItem(T:RollRarity({ 20, 30, 30, 15, 5 }), true)
        ck(not (it and it.realDungeon), "a chest cosmetic is never a dungeon set piece")
      end
      return table.concat(fails, "; ")
    ''')
    if r:
        raise AssertionError("chest sets: " + r)
    print("chest sets section (4 sets, one per rarity, every piece can drop, none once owned, chest names, never dungeon pieces): all checks passed")

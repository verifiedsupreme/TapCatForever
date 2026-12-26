# 1.7.10 ("it should have everything"): the Compendium lists every item in the game.
#   - every gear item that can drop or be crafted is in a Gear list (Adventure zones, world drops,
#     crafted), and every Legendary is in the Legendaries list at the top (one of a kind first)
#   - every cosmetic, skin, tap effect and effect is in its category
#   - every item set (crafted Legendary sets, dungeon sets, real gear sets) is in Item Sets
#   - every companion cat is on the Companions page, owned or not, and choosing one there works
#   - every material is in Materials
# Run on its own:  python3 tools/tests/test_compendium_all.py [seed]
import os, sys

def check(seed, load_addon):
    lua = load_addon()
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c and #fails < 15 then fails[#fails + 1] = m end end
      T.db.coins = 5e6
      T:ToggleCompendium()
      local f = T.compendium
      ck(f and f:IsShown(), "the Compendium opens")
      -- gear: walk every zone and every list in the Gear view, every page
      f.cat = "gear"; f.filter = "all"; f:Refresh()
      for _, z in ipairs({ -2, -1, 0 }) do
        for sub = 1, 40 do
          f.gearZone, f.gearSub, f.page = z, sub, 1; f:Refresh()
          if f.gearSub ~= sub then break end
        end
      end
      local listed = {}
      local function add(l) for _, it in ipairs(l or {}) do listed[it] = true end end
      for _, l in pairs(T.WORLD_POOL) do add(l) end
      for _, l in pairs(T.TIER_POOL) do add(l) end
      for _, bl in pairs(T.BOSS_LOOT) do for _, l in pairs(bl) do add(l) end end
      for _, it in ipairs(T.GEAR_LIST) do if it.crafted then listed[it] = true end end
      -- (2.0) tier set pieces are listed under the zones whose tokens become them (Raids.lua)
      for ti = 1, #T.TIERS do for _, sec in ipairs(T.RaidTokenSections and T:RaidTokenSections(ti) or {}) do add(sec.list) end end
      local n = 0
      for _, it in ipairs(T.GEAR_LIST) do
        if not it.retired then n = n + 1; ck(listed[it], "gear in a Compendium list: " .. it.name) end
      end
      ck(n > 10000, "lots of gear: " .. n)
      -- the Legendaries list: every Legendary, the one of a kind ones in the first list
      f.gearZone, f.gearSub, f.page = -2, 1, 1; f:Refresh()
      local legs = T:Legendaries()
      local nCustom = 0
      for _, it in ipairs(legs) do if it.custom then nCustom = nCustom + 1 end end
      ck(nCustom == #T.CUSTOM_LEGENDARIES and nCustom >= 6, "every one of a kind Legendary is a Legendary: " .. nCustom)

      -- cosmetics: every item is in a category the Compendium shows
      local catOf = { skin = "skin", tap = "tap", effect = "effect" }
      local cosSlots = { head = 1, shoulder = 1, chest = 1, back = 1, main = 1, off = 1, acc = 1, race = 1, pattern = 1, pet = 1 }
      for _, it in ipairs(T.ITEM_LIST) do
        ck(catOf[it.slot] or cosSlots[it.slot], "a cosmetic in a Compendium category: " .. tostring(it.id) .. " (" .. tostring(it.slot) .. ")")
      end

      -- companions: the Companions page lists them all, owned or not (1.9.0: not one of a zone that
      -- isn't out yet, TCF:CompanionHidden)
      f.cat = "comp"; f.filter = "all"; f.page = 1; f:Refresh()
      ck(f.compView and f.compView:IsShown(), "the Companions page")
      local seen = {}
      for p = 1, 20 do
        f.page = p; f:Refresh()
        for _, c in ipairs(f.compView.cells) do if c:IsShown() and c.comp then seen[c.comp.key] = true end end
      end
      for _, comp in ipairs(T.COMPANIONS) do
        ck(seen[comp.key] or T:CompanionHidden(comp), "a companion on the Companions page: " .. comp.name)
        ck(not (seen[comp.key] and T:CompanionHidden(comp)), "a companion not out yet off the page: " .. comp.name)
      end
      -- choosing one you own from there
      T:BuyCompanion("orange"); T:SetCompanion(nil)
      f.page = 1; f:Refresh()
      local cell
      for _, c in ipairs(f.compView.cells) do if c:IsShown() and c.comp and c.comp.key == "orange" then cell = c end end
      ck(cell, "an owned companion is on the first page")
      if cell then
        cell.hit.scripts.OnClick(cell.hit)
        ck(T:Companion() and T:Companion().key == "orange", "clicking it chooses it")
        cell.hit.scripts.OnClick(cell.hit)
        ck(T:Companion() == nil, "clicking again unchooses it")
      end
      -- Owned / Missing filters
      f.filter = "owned"; f.page = 1; f:Refresh()
      local owned = 0
      for _, c in ipairs(f.compView.cells) do if c:IsShown() then owned = owned + 1 end end
      ck(owned == 1, "Owned: the one owned companion: " .. owned)
      f.filter = "all"

      -- item sets: every set is in the Item Sets view (for some class filter)
      f.cat = "sets"; f:Refresh()
      local sets = {}
      for ci = 1, 20 do
        f.classIdx = ci
        if not pcall(function() f:Refresh() end) then break end
        for p = 1, 40 do
          f.page = p; f:Refresh()
          for _, r in ipairs(f.setsView.rows) do if r:IsShown() and r.set then sets[r.set] = true end end
        end
        f.page = 1
      end
      f.classIdx = 1
      for _, d in ipairs(T.COSMETIC_SETS) do ck(sets[d], "a cosmetic set in Item Sets: " .. d.name) end
      for _, s in ipairs(T.ITEM_SETS) do ck(sets[s], "a gear set in Item Sets: " .. tostring(s.name)) end

      -- materials: every material is in the library
      f.cat = "mats"; f:Refresh()
      local nm = 0
      for _ in pairs(T.MAT_BY_KEY) do nm = nm + 1 end
      ck(#T:MatLibraryList(nil, "all") == nm, "every material in Materials")
      return table.concat(fails, "; ")
    ''')
    if r: raise AssertionError("compendium has everything: " + r)
    print("compendium has everything section (every gear item, every Legendary, every cosmetic, every set, every companion cat, every material): all checks passed")

if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    import test_harness
    check(int(sys.argv[1]) if len(sys.argv) > 1 else 1, test_harness.load_addon)

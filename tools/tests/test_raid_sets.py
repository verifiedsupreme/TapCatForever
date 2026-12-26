# 2.0: the eight Burning Crusade raid sets (tools/sets/karazhan.py and the seven after it, tools/raidsetlib.py).
# Each is a cosmetic set with advRaid (the raid's key) instead of a zone: the whole set is given once to each class
# cat on its first clear of that raid's last boss in Adventure (CosmeticSets.lua TCF:GrantRaidSet; the raid data
# marks the zone holding that boss with raidSet, Adventure.lua calls it). Checks:
#   - the 8 sets: keys, raids, 5 or 6 cosmetic pieces each with a head and an aura, a big animated showpiece
#   - every piece has its drawing, every animation frame and sprite exists, every texture is a power of two, the
#     drawings sit inside the canvas and the animation budget holds (layers, particles, flipbook frames)
#   - the fliers of every orbit layer stay inside the canvas for a whole lap, on a big cat and a small one
#   - each whole set draws without errors and stays cheap (animated textures, layers)
#   - the Compendium lists them with the source text ("Clear Karazhan in Adventure"), the Appearance tooltip too,
#     the Item Sets tag and tooltip; never an Adventure drop, a chest, the shop or a real WoW reward
#   - the grant: once per cat, the chat line, the notice and the reward box; another cat gets its own; the
#     Adventure hook on a zone marked raidSet; on the real raid data (when loaded) every raid's last wing names its
#     set and a Warrior's first Karazhan clear gives it; kept set pieces survive an older version; test boosts
import glob, os, struct

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")

# set key -> (raid key, raid name for the source line, Item Sets tag, last boss named on the helm)
RAID_SETS = {
    "kara": ("kara", "Karazhan", "Kara", "Prince Malchezaar"),
    "gruul": ("gruul", "Gruul's Lair", "Gruul", "Gruul the Dragonkiller"),
    "mag": ("mag", "Magtheridon's Lair", "Mag", "Magtheridon"),
    "ssc": ("ssc", "Serpentshrine Cavern", "SSC", "Lady Vashj"),
    "tk": ("tk", "Tempest Keep", "Eye", "Kael'thas Sunstrider"),
    "hyjal": ("hyjal", "Mount Hyjal", "Hyjal", "Archimonde"),
    "bt": ("bt", "Black Temple", "BT", "Illidan Stormrage"),
    "swp": ("swp", "Sunwell Plateau", "Sunwell", "Kil'jaeden"),
}


def tga_size(path):
    with open(path, "rb") as f:
        h = f.read(18)
    return struct.unpack("<HH", h[12:16])


def pow2(n): return n > 0 and (n & (n - 1)) == 0


def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    want = "{" + ",".join('["%s"]={"%s","%s","%s","%s"}' % ((k,) + tuple(x.replace('"', '\\"') for x in v)) for k, v in RAID_SETS.items()) + "}"
    r = lua.execute(r'''
      local T = TapCatForever
      local WANT = ''' + want + r'''
      local fails = {}
      local function ck(c, m) if not c and #fails < 40 then fails[#fails + 1] = m end end
      local db = T.db
      _tex, _sprites = {}, {}
      local function shown(c)
        local n = 0
        for _, list in pairs(c.anim and c.anim.tex or {}) do for _, t in ipairs(list) do if t:IsShown() then n = n + 1 end end end
        return n
      end

      -- 1. the sets
      local n = 0
      for _, d in ipairs(T.COSMETIC_SETS) do if d.advRaid then n = n + 1 end end
      ck(n == 8, "8 raid sets: " .. n)
      for key, w in pairs(WANT) do
        local def = T.COSMETIC_SET_BY_KEY[key]
        ck(def, "set loaded: " .. key)
        if def then
          ck(def.advRaid == w[1] and T.RAID_SET_BY_RAID[w[1]] == def and T:RaidSetFor(w[1]) == def and T:RaidSetFor(key) == def, key .. ": its raid is " .. w[1])
          ck(def.raidName == w[2] and def.zone == nil and def.realDungeon == nil and not def.realRaid, key .. ": no Adventure zone, no real dungeon: " .. tostring(def.raidName))
          ck(#def.items >= 5 and #def.items <= 6, key .. ": 5 or 6 pieces: " .. #def.items)
          ck(not def.name:find("!", 1, true), key .. ": plain name")
          local slots, showpiece = {}, false
          for _, it in ipairs(def.items) do
            ck(not slots[it.slot], key .. ": one piece a slot: " .. it.slot); slots[it.slot] = true
            ck(it.source == "set" and it.set == key and it.raidSet == w[1] and not it.realDungeon and not it.chestSet and not it.faireSet and not it.craftSet,
              key .. ": " .. it.id .. " is a raid set piece")
            ck(not it.gear and not it.stats and not it.ilvl, key .. ": " .. it.id .. " is cosmetic only")
            ck(not it.name:find("!", 1, true), "plain name: " .. it.name)
            local inRaid = false
            for _, b in ipairs(def.raidBosses or {}) do if b == it.bossName then inRaid = true end end
            ck(inRaid and it.boss == nil, it.id .. ": names a boss of the raid (flavour): " .. tostring(it.bossName))
            if it.slot == "head" then ck(it.bossName == w[4], key .. ": the helm names the last boss " .. w[4]) end
            ck(T.SLOT_BY_KEY[it.slot], key .. ": a real slot " .. it.slot)
            local anim = T.AnimOf(it)
            ck(anim and #anim >= 1, "animated: " .. it.id)
            -- 2. art: the piece's drawing (an aura's base texture), each layer's drawings and sprites
            if it.slot == "effect" then _tex[#_tex + 1] = it.art
            else ck(T.VEC["cos:" .. it.art .. ":f"], "a drawing for " .. it.id); _tex[#_tex + 1] = it.art end
            ck(#(anim or {}) <= 6, it.id .. ": at most 6 layers: " .. #(anim or {}))
            for _, L in ipairs(anim or {}) do
              for _, k in ipairs(L.keys or {}) do ck(T.VEC[k], it.id .. ": an animation frame " .. k) end
              for _, k in ipairs({ L.key, L.mask, L.puff }) do ck(T.VEC[k], it.id .. ": a drawing " .. k) end
              if L.sprite then _sprites[#_sprites + 1] = L.sprite end
              if L.trail and L.trail.sprite then _sprites[#_sprites + 1] = L.trail.sprite end
              if L.kind == "particles" then ck((L.n or 0) <= 8, it.id .. ": at most 8 particles") end
              if L.kind == "flip" then ck(#L.keys >= 2 and #L.keys <= 4, it.id .. ": 2 to 4 flipbook frames") end
              if L.kind == "orbit" or (L.kind == "flip" and #L.keys >= 3) then showpiece = true end
            end
          end
          ck(slots.head and slots.effect, key .. ": a helm and an aura")
          ck(showpiece, key .. ": a big animated showpiece (fliers or a flipbook)")
          -- every drawing of the set sits in the canvas, or reaches at most 64 past it (1.9.1: the cat's views fit
          -- such a look, like Molten Core's crown flames)
          for k, e in pairs(T.VEC) do
            if k:find("^cos:" .. key .. "_") then
              ck(e[2] >= -64 and e[3] >= -64 and e[2] + e[4] <= 576 and e[3] + e[5] <= 576, k .. " in the canvas")
              _tex[#_tex + 1] = "v/" .. e[1]
            end
          end
        end
      end

      -- 3. orbit fliers stay inside the canvas for a lap, on a big cat and a small one
      local wasAnim = db.ui.anim
      db.ui.anim = true
      for key in pairs(WANT) do
        local def = T.COSMETIC_SET_BY_KEY[key]
        for _, it in ipairs(def and def.items or {}) do
          for _, L in ipairs(T.AnimOf(it) or {}) do
            if L.kind == "orbit" then
              local files = {}
              for _, k in ipairs(L.keys) do files[T.VEC[k][1]] = true end
              if L.puff then files[T.VEC[L.puff][1]] = true end
              for _, size in ipairs({ 300, 64 }) do
                local fc = T.CreateCat(UIParent, size, { preview = true })
                fc:ApplyAppearance({ fur = T.ITEMS.fur_cream, [it.slot] = it })
                local s = size / 512
                for _, list in pairs(fc.anim.tex) do
                  for _, t in ipairs(list) do
                    t.SetSize = function(o, w, h) o._w, o._h = w, h end
                    t.SetPoint = function(o, p, _, _, x, y) o._p, o._x, o._y = p, x, y end
                  end
                end
                local box, seen, most = { 1e9, 1e9, -1e9, -1e9 }, 0, 0
                for i = 1, 200 do
                  _update(0.05)
                  local now = 0
                  for _, list in pairs(fc.anim.tex) do
                    for _, t in ipairs(list) do
                      local name = tostring(t.tex):match("([%w_]+)$")
                      if t:IsShown() and t._p == "TOPLEFT" and t._w and files[name] then
                        seen, now = seen + 1, now + 1
                        local x0, y0 = t._x / s, -t._y / s
                        box[1], box[2] = math.min(box[1], x0), math.min(box[2], y0)
                        box[3], box[4] = math.max(box[3], x0 + t._w / s), math.max(box[4], y0 + t._h / s)
                      end
                    end
                  end
                  most = math.max(most, now)
                end
                ck(seen >= 200 * (L.n or 1) and most <= (L.n or 1) * 2, string.format("%s: %d fliers in the air on a %d px cat (%d, at most %d at once)", it.id, L.n or 1, size, seen, most))
                ck(box[1] >= -32 and box[2] >= -32 and box[3] <= 544 and box[4] <= 544,
                  string.format("%s: the fliers stay in the canvas (32 past it at most) on a %d px cat: %.0f %.0f %.0f %.0f", it.id, size, box[1], box[2], box[3], box[4]))
              end
            end
          end
        end
      end

      -- 4. each whole set worn: draws, animates, paws tap, cheap
      local cat = T.cat
      for key in pairs(WANT) do
        local def = T.COSMETIC_SET_BY_KEY[key]
        for _, it in ipairs(def and def.items or {}) do db.owned[it.id] = 1; T:Equip(it) end
        local look = T:GetAppearance()
        ck(look.head and look.head.set == key and look.effect and look.effect.set == key, key .. ": whole set worn")
        local ok, err = pcall(function()
          cat:ApplyAppearance(look)
          for i = 1, 40 do _update(0.05) end
          cat:SetPaw("R", false); _update(0.05); cat:SetPaw("R", true); _update(0.05)
        end)
        ck(ok, key .. ": draws without errors: " .. tostring(err))
        local nt = shown(cat)
        ck(nt <= 60, key .. ": at most 60 animated textures: " .. nt)
        ck(cat.anim and #cat.anim.layers <= 24, key .. ": at most 24 layers: " .. (cat.anim and #cat.anim.layers or 0))
        -- small cats (the compact window) and animations off
        local sc = T.CreateCat(UIParent, 64, { preview = true })
        ok, err = pcall(function() sc:ApplyAppearance(look); for i = 1, 10 do _update(0.05) end end)
        ck(ok, key .. ": a 64 px cat draws it: " .. tostring(err))
        T:SetAnimEnabled(false)
        ok, err = pcall(function() cat:ApplyAppearance(look) end)
        ck(ok and shown(cat) == 0, key .. ": animations off: no animated textures: " .. tostring(err))
        T:SetAnimEnabled(true)
        for _, s in ipairs({ "head", "shoulder", "chest", "back", "main", "off", "effect" }) do T:Unequip(s) end
        for _, it in ipairs(def and def.items or {}) do db.owned[it.id] = nil end
      end
      db.ui.anim = wasAnim

      -- 5. where it comes from: Compendium and Appearance lines, Item Sets tag and tooltip; never anything else
      for key, w in pairs(WANT) do
        local def = T.COSMETIC_SET_BY_KEY[key]
        for _, it in ipairs(def and def.items or {}) do
          local how = table.concat(T:HowToGet(it), " | ")
          ck(how:find("Clear " .. w[2] .. " in Adventure", 1, true) and how:find(string.format("%s set (0/%d), cosmetic only", def.name, #def.items), 1, true)
            and not how:find("In WoW", 1, true) and not how:find("!", 1, true) and not how:lower():find("test", 1, true), "how to get " .. it.id .. ": " .. how)
          ck(not T:ItemFromRealDungeon(it), it.id .. " is not a real WoW reward")
          for boss, list in pairs(T.BOSS_COSMETICS) do for _, id in ipairs(list) do ck(id ~= it.id, "Adventure's " .. boss .. " doesn't drop " .. it.id) end end
        end
        ck(T.CosmeticSetTag(def) == w[3], key .. ": Item Sets tag " .. tostring(T.CosmeticSetTag(def)))
        local lines = {}
        local tt = setmetatable({ AddLine = function(_, l) lines[#lines + 1] = tostring(l) end }, { __index = function() return function() end end })
        T:CosmeticSetTooltip(tt, def)
        ck(table.concat(lines, " | "):find("Clear " .. w[2] .. " in Adventure and the whole set is yours at once", 1, true), key .. ": Item Sets tooltip: " .. table.concat(lines, " | "))
      end
      for i = 1, 400 do
        local a = T:RollChestSetPiece((i % 5) + 1)
        ck(not (a and a.raidSet), "a chest rolled " .. tostring(a and a.id))
        local b = T:RollItem((i % 5) + 1)
        ck(not (b and b.raidSet), "the shop's loot rolled " .. tostring(b and b.id))
      end
      -- the Appearance tab's tooltip shows the same lines
      local kara = T.COSMETIC_SET_BY_KEY.kara
      local lines = {}
      local tt = setmetatable({ AddLine = function(_, l) lines[#lines + 1] = tostring(l) end }, { __index = function() return function() end end })
      pcall(T.ItemTooltip, T, tt, kara.items[1])
      ck(table.concat(lines, " | "):find("Clear Karazhan in Adventure", 1, true), "the item tooltip names the source: " .. table.concat(lines, " | "))
      -- the Compendium lists every piece in its slot (owned or not) and every set on the Item Sets page
      T:ToggleCompendium()
      local f = T.compendium
      ck(f and f.cells, "the Compendium opens")
      if f and f.cells then
        local listed = {}
        f.cat, f.filter, f.classIdx = "cos", "all", 1
        for _, slot in ipairs({ "head", "shoulder", "back", "main", "off" }) do
          f.slot = slot
          for p = 1, 30 do
            f.page = p; f:Refresh()
            for _, c in ipairs(f.cells) do if c:IsShown() and c.item then listed[c.item.id] = true end end
          end
        end
        f.cat = "effect"
        for p = 1, 30 do
          f.page = p; f:Refresh()
          for _, c in ipairs(f.cells) do if c:IsShown() and c.item then listed[c.item.id] = true end end
        end
        for key in pairs(WANT) do
          for _, it in ipairs(T.COSMETIC_SET_BY_KEY[key].items) do ck(listed[it.id], "the Compendium lists " .. it.id) end
        end
        f.cat, f.page = "skin", 1; f:Refresh()
      end

      -- 6. the grant: once per cat
      local said = function(s) for _, l in ipairs(_chat) do if l:find(s, 1, true) then return true end end end
      db.ui.chat = true
      local function owned(def, d) local c = 0; for _, it in ipairs(def.items) do if (d or T.db).owned[it.id] then c = c + 1 end end; return c end
      local cd = T.db.classData[T:OwnerClass()]
      cd.raidSets = nil      -- an old save: no such field yet
      local chat0 = #_chat
      local got = T:GrantRaidSet("kara")
      ck(type(got) == "table" and #got == #kara.items and owned(kara) == #kara.items, "the first clear gives the whole set: " .. owned(kara))
      ck(type(cd.raidSets) == "table" and cd.raidSets.kara, "the cat notes it (classData.raidSets)")
      for _, it in ipairs(kara.items) do ck(cd.setKeep[it.id], "kept set piece " .. it.id) end
      local box = T.dungeonRewardWin
      ck(box and box:IsShown() and box.title:GetText() == "You cleared Karazhan", "the reward box: " .. tostring(box and box.title:GetText()))
      ck(box and box.note:GetText():find("Clear Karazhan in Adventure with another cat", 1, true), "the box says how other cats get it: " .. tostring(box and box.note:GetText()))
      if box then box:Hide() end
      ck(said("You cleared Karazhan: "), "the chat line")
      for i = chat0 + 1, #_chat do ck(not _chat[i]:find("!", 1, true) and not _chat[i]:lower():find("test", 1, true), "plain chat: " .. _chat[i]) end
      local ntc = T.effectNotice
      ck(ntc and ntc:IsShown() and ntc.text:GetText():find("Medivh's Haunt set", 1, true), "the big-moment notice: " .. tostring(ntc and ntc.text:GetText()))
      ck(table.concat(T:HowToGet(kara.items[1]), " | "):find(string.format("Medivh's Haunt set (%d/%d)", #kara.items, #kara.items), 1, true), "the set line counts the pieces")
      -- once: another clear gives nothing, even with a piece gone from the collection
      ck(T:GrantRaidSet("kara") == false, "a second clear gives nothing")
      T.db.owned[kara.items[2].id] = nil
      ck(T:GrantRaidSet("kara") == false and not T.db.owned[kara.items[2].id], "once per cat, not again for a missing piece")
      T.db.owned[kara.items[2].id] = 1
      -- by the set's own key, quietly (no box); unknown keys give nothing
      if T.dungeonRewardWin then T.dungeonRewardWin:Hide() end
      ck(T:GrantRaidSet("gruul", { quiet = true }) and owned(T.COSMETIC_SET_BY_KEY.gruul) == 5 and not (T.dungeonRewardWin and T.dungeonRewardWin:IsShown()), "quiet: no box")
      ck(T:GrantRaidSet("nope") == false and T:GrantRaidSet("onyxia") == false and T:GrantRaidSet("mc") == false, "only raid sets")
      -- another cat gets its own
      local mine = T:OwnerClass()
      local other
      for _, c in ipairs(T.CLASSES) do if c.key ~= mine then other = c.key; break end end
      T:SetClass(other)
      ck(owned(kara) == 0, "the other cat doesn't have it yet")
      ck(T:GrantRaidSet("kara", { quiet = true }) and owned(kara) == #kara.items, "the other cat's first clear gives it its own")
      -- the Adventure hook: the zone holding the raid's last boss is marked raidSet
      local ony, oi = T.TierByKey("ony")
      local adv = T:CD().adv
      local oldTier, oldStage, oldRS = adv.tier, adv.stage, ony.raidSet
      ony.raidSet = "bt"
      adv.tier, adv.stage = oi, 2 * #ony.bosses
      local last = ony.bosses[#ony.bosses]
      if T.dungeonRewardWin then T.dungeonRewardWin:Hide() end
      local okk, e = pcall(T.AdvMobKilled, T, { name = last[1], boss = #ony.bosses, final = true, level = 63 })
      ck(okk, "Adventure's final boss kill runs: " .. tostring(e))
      ck(owned(T.COSMETIC_SET_BY_KEY.bt) == 6 and said("You cleared Black Temple: "), "Adventure's last boss of a zone marked raidSet gives the set: " .. owned(T.COSMETIC_SET_BY_KEY.bt))
      ony.raidSet, adv.tier, adv.stage = oldRS, oldTier, oldStage
      if T.dungeonRewardWin then T.dungeonRewardWin:Hide() end
      -- a piece an older version took away comes back from the cat's kept set pieces (Core.lua TCF:InitOwned)
      local bt = T.COSMETIC_SET_BY_KEY.bt
      T.db.owned[bt.items[1].id] = nil
      T:InitOwned(nil)
      ck(T.db.owned[bt.items[1].id], "a kept raid set piece comes back")
      T:SetClass(mine)

      -- 6b. on the real raid data (RaidData.lua, when it is loaded): each Burning Crusade raid's last zone names its
      -- set, and a cat's first clear of it gives the set for real (the review found the hook never fired)
      local marked = {}
      for ti, t in ipairs(T.TIERS) do if t.raidSet then marked[t.raidSet] = ti end end
      if next(marked) then
        for _, def in ipairs(T.COSMETIC_SETS) do
          if def.advRaid then
            local ti = marked[def.advRaid]
            ck(ti, "the raid data marks " .. def.advRaid .. "'s last zone")
            if ti then ck(T.TIERS[ti].raidKey == def.advRaid and (T.TIERS[ti].wing or 1) == (T.TIERS[ti].wings or 1), def.advRaid .. ": the mark is on its last wing") end
          end
        end
        for key, ti in pairs(marked) do ck(T:RaidSetFor(key), "the zone " .. T.TIERS[ti].key .. " names a set: " .. key) end
        -- a Warrior clears Karazhan's Upper Tower for the first time
        T:SetClass("WARRIOR")
        local wcd = T:CD("WARRIOR"); wcd.level = 60; wcd.raidSets = nil
        local kara2 = marked.kara
        if kara2 then
          local nst = T:AdvStages(kara2)
          local wadv = wcd.adv
          wadv.best = T.AdvStageCode(kara2, nst - 1)
          wadv.tier, wadv.stage = kara2, nst
          if wadv.cleared then wadv.cleared[T.AdvStageCode(kara2, nst)] = nil end
          local realAward = T.AwardChest
          T.AwardChest = function() end
          local pack = T:AdvPack(kara2, nst)
          local boss
          for _, m in ipairs(pack) do if m.boss then boss = m end end
          if T.dungeonRewardWin then T.dungeonRewardWin:Hide() end
          local okk, e = pcall(T.AdvMobKilled, T, boss)
          T.AwardChest = realAward
          ck(okk, "Karazhan's last boss kill runs: " .. tostring(e))
          ck(type(wcd.raidSets) == "table" and wcd.raidSets.kara, "a Warrior's first Karazhan clear gives the Karazhan set (classData.raidSets)")
          ck(owned(kara) == #kara.items, "every Karazhan piece is owned: " .. owned(kara))
          if T.dungeonRewardWin then T.dungeonRewardWin:Hide() end
        end
        T:SetClass(mine)
      end

      -- 7. test boosts
      local was = T.db.ui.testMode
      T.db.ui.testMode = true
      local keys = {}
      for _, b in ipairs(T.TEST_BOOSTS) do keys[b.key] = b end
      ck(keys.raidsetall and keys.raidsetone and keys.raidsetclear, "the boosts are registered")
      T:Equip(kara.items[1])
      ck(T:TestBoost("raidsetclear") and owned(kara) == 0 and not T:IsEquipped(kara.items[1]), "the clear boost takes them away")
      ck(T:TestBoost("raidsetall"), "the all boost")
      local all = true
      for key in pairs(WANT) do local d = T.COSMETIC_SET_BY_KEY[key]; if owned(d) ~= #d.items then all = false end end
      ck(all, "every raid set given")
      ck(T:TestBoost("raidsetone") == false, "nothing left to give")
      T:TestBoost("raidsetclear")
      ck(T:TestBoost("raidsetone") and owned(kara) == #kara.items, "the next one, with the box")
      if T.dungeonRewardWin then T.dungeonRewardWin:Hide() end
      T:TestBoost("raidsetclear")
      T.db.ui.testMode = was
      return table.concat(fails, "\n")
    ''')
    if r:
        raise AssertionError("raid sets section:\n" + r)
    # every texture the sets use exists and is a power of two (Art/<art>.tga, Art/v/<tex>.tga, sprites)
    texs = list(lua.eval("_tex").values())
    sprites = set(lua.eval("_sprites").values())
    bad = []
    for name in texs + ["v/" + s for s in sprites]:
        p = os.path.join(ROOT, "Art", name + ".tga")
        if not os.path.exists(p):
            bad.append("missing " + name)
            continue
        w, h = tga_size(p)
        if not (pow2(w) and pow2(h)): bad.append("%s is %dx%d" % (name, w, h))
    assert not bad, "raid sets section: textures: " + ", ".join(bad[:20])
    # one set file per raid set, and the shared helpers outside tools/sets
    srcs = set(os.path.basename(f) for f in glob.glob(os.path.join(ROOT, "tools", "sets", "*.py")))
    for f in ("karazhan.py", "gruuls_lair.py", "magtheridons_lair.py", "serpentshrine_cavern.py", "tempest_keep.py", "mount_hyjal.py",
              "black_temple.py", "sunwell_plateau.py"):
        assert f in srcs, "raid sets section: tools/sets/" + f
    assert os.path.exists(os.path.join(ROOT, "tools", "raidsetlib.py")) and not os.path.exists(os.path.join(ROOT, "tools", "sets", "raidsetlib.py"))
    print("raid sets section (8 Burning Crusade raid sets: pieces, drawings, frames, power-of-two textures, orbit laps, budget, sources, "
          "Compendium, once per cat, Adventure hook, kept pieces, boosts; %d textures checked): all checks passed" % len(texs))

# 1.9.0: Onyxia's Brood, a cosmetic set given whole only for killing Onyxia in real WoW (Onyxia's Lair,
# map 249). Matched like a dungeon's last boss: the encounter ID (1084), then the boss units' NPC ID
# (10184, any language), then the English name. A wipe, an Onyxia fight still going on, another boss,
# the group finder's completion, Adventure's Onyxia's Lair, chests and the shop never give it. Each cat
# gets it once (like the dungeon sets), with the reward box, a chat line and the notice over the cat.
# Its source shows in the Compendium and Appearance tooltips, and test mode can grant and clear it.
def check(seed, load_addon):
    lua = load_addon()
    lua.execute("_seed = %d; math.randomseed(_seed)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local db = T.db
      local bad = {}
      local function ck(c, m) if not c then bad[#bad + 1] = m end end
      local def = T.COSMETIC_SET_BY_KEY.onyxia
      ck(def, "the Onyxia's Brood set is loaded")
      if not def then return table.concat(bad, "\n") end
      local function owned(d)
        local n = 0
        for _, it in ipairs(def.items) do if (d or T.db).owned[it.id] then n = n + 1 end end
        return n
      end

      -- the set: 6 pieces in 6 slots, a real raid boss's set with no Adventure zone
      ck(def.name == "Onyxia's Brood" and def.realRaid == "ony" and def.realDungeon == "ony" and def.zone == nil, "a real Onyxia set with no Adventure zone")
      ck(#def.items == 6, "6 pieces")
      -- every drawing of the set stays inside the canvas with a margin all round, so nothing is cut off
      -- flat at an edge (wings, fire and glows used to fill the whole canvas and showed as a square)
      local nvec = 0
      for k, e in pairs(T.VEC) do
        if k:find("^cos:onyxia_") then
          nvec = nvec + 1
          ck(e[2] >= 8 and e[3] >= 8 and e[2] + e[4] <= 504 and e[3] + e[5] <= 504, k .. " sits inside the canvas margin")
        end
      end
      ck(nvec >= 20, "the set's drawings are loaded (" .. nvec .. ")")
      for _, k in ipairs({ "helm:f", "cape:f", "cape:w1", "cape:w2", "cape:w3", "aura:fl1", "aura:gf1" }) do
        ck(T.VEC["cos:onyxia_" .. k], "a " .. k .. " drawing")
      end
      local slots = {}
      for _, it in ipairs(def.items) do
        slots[it.slot] = true
        ck(it.source == "set" and it.realDungeon == "ony" and not it.chestSet and not it.faireSet and not it.craftSet, "only from the real kill: " .. it.id)
        ck(not it.name:find("!", 1, true), "plain name: " .. it.name)
        ck(T.AnimOf(it) and #T.AnimOf(it) >= 1, "animated: " .. it.id)
      end
      for _, s in ipairs({ "head", "shoulder", "chest", "back", "main", "effect" }) do ck(slots[s], "a " .. s .. " piece") end
      local head = def.items[1]
      ck(head.slot == "head" and T.ITEMS.set_onyxia_helm == head, "the helm is the dragon")
      -- Onyxian whelps circle the helm: while animations play the helm is drawn alone and three whelps fly
      -- round it (in front on the near side, behind on the far side, flapping); with animations off the
      -- helm's own drawing shows them in a still pose
      local orbit, swap
      for _, L in ipairs(T.AnimOf(head) or {}) do
        if L.kind == "orbit" then orbit = L elseif L.kind == "swap" then swap = L end
      end
      ck(orbit and orbit.n == 3 and #orbit.keys >= 3 and orbit.back == "hat_back" and T.VEC_ORDER.hat_back, "three whelps circle the helm")
      ck(swap and T.VEC[swap.key] and T.VEC[orbit and orbit.puff or ""], "the helm alone, and a whelp's puff of fire")
      for _, k in ipairs(orbit and orbit.keys or {}) do ck(T.VEC[k], "a whelp drawing " .. k) end
      local wasAnim = db.ui.anim
      db.ui.anim = true
      local wcat = T.CreateCat(UIParent, 300, { preview = true })
      local wlook = { fur = T.ITEMS.fur_cream, head = head }
      wcat:ApplyAppearance(wlook)
      ck(wcat.vkey.head_f == "cos:onyxia_helm:core", "animated: the helm without the still whelps (" .. tostring(wcat.vkey.head_f) .. ")")
      local near, far = {}, {}
      for i = 1, 40 do
        _update(0.1)
        local nn, nf = 0, 0
        for order, list in pairs(wcat.anim.tex) do
          for _, t in ipairs(list) do
            if t:IsShown() and tostring(t.tex):find("k_onyxia_helm_wh", 1, true) then
              if order == "hat_back" then nf = nf + 1 else nn = nn + 1 end
            end
          end
        end
        ck(nn + nf == 3, "three whelps in the air at once (" .. (nn + nf) .. ")")
        near[nn] = true; far[nf] = true
      end
      ck(far[1] or far[2], "a whelp passes behind the helm")
      ck(near[2] or near[3], "and in front of it")
      -- where they fly, not only where the drawings sit: a whole lap (wings up on the far side, turning at
      -- the ends, puffs of fire) stays inside the canvas, on a big cat and on a small one (bigger whelps)
      for _, size in ipairs({ 300, 64 }) do
        local fc = T.CreateCat(UIParent, size, { preview = true })
        fc:ApplyAppearance(wlook)
        local s = size / 512
        local box, nseen = { 1e9, 1e9, -1e9, -1e9 }, 0
        for _, list in pairs(fc.anim.tex) do
          for _, t in ipairs(list) do
            t.SetSize = function(o, w, h) o._w, o._h = w, h end
            t.SetPoint = function(o, p, _, _, x, y) o._p, o._x, o._y = p, x, y end
          end
        end
        for i = 1, 160 do
          _update(0.05)
          for _, list in pairs(fc.anim.tex) do
            for _, t in ipairs(list) do
              local p = tostring(t.tex)
              if t:IsShown() and t._p == "TOPLEFT" and t._w and (p:find("k_onyxia_helm_wh", 1, true) or p:find("k_onyxia_helm_puff", 1, true)) then
                nseen = nseen + 1
                local x0, y0 = t._x / s, -t._y / s
                box[1], box[2] = math.min(box[1], x0), math.min(box[2], y0)
                box[3], box[4] = math.max(box[3], x0 + t._w / s), math.max(box[4], y0 + t._h / s)
              end
            end
          end
        end
        ck(nseen >= 160 * 3, "whelps flew a lap on a " .. size .. " px cat (" .. nseen .. ")")
        ck(box[1] >= 0 and box[2] >= 0 and box[3] <= 512 and box[4] <= 512,
          string.format("the whelps stay inside the canvas on a %d px cat: %.0f %.0f %.0f %.0f", size, box[1], box[2], box[3], box[4]))
      end
      T:SetAnimEnabled(false)
      wcat:ApplyAppearance(wlook)
      ck(wcat.vkey.head_f == "cos:onyxia_helm:f", "animations off: the helm with the whelps' still pose")
      T:SetAnimEnabled(true)
      db.ui.anim = wasAnim

      -- never from Adventure: no Adventure boss lists a piece, and Adventure's Onyxia gives nothing
      for boss, list in pairs(T.BOSS_COSMETICS) do
        for _, id in ipairs(list) do ck(not id:find("^set_onyxia_"), "Adventure's " .. boss .. " doesn't drop " .. id) end
      end
      local tier, ti = T.TierByKey("ony")
      ck(tier and tier.raid, "Onyxia's Lair is an Adventure raid")
      local cd = T:CD()
      local advTier = cd.adv.tier
      cd.adv.tier = ti
      local onyM
      for _, b in ipairs(tier.bosses) do if b[1] == "Onyxia" then onyM = { name = b[1], final = true } end end
      ck(onyM, "Adventure has Onyxia")
      if onyM then
        T:AdvBossCosmetics(onyM)
        if T.AdvBossEffect then T:AdvBossEffect(onyM) end
        if T.AdvFirstKillReward then pcall(T.AdvFirstKillReward, T, ti, onyM) end
        if T.CompanionEarnFromClear then T:CompanionEarnFromClear(ti, false, true) end
      end
      cd.adv.tier = advTier
      ck(owned() == 0, "beating Onyxia in Adventure gives no piece: " .. owned())
      -- chests and the shop's wares never roll a piece
      for i = 1, 300 do
        local rar = (i % 5) + 1
        local a = T:RollChestSetPiece(rar)
        ck(not (a and a.set == "onyxia"), "a chest rolled " .. tostring(a and a.id))
        local b = T:RollItem(rar)
        ck(not (b and b.set == "onyxia"), "the shop's loot rolled " .. tostring(b and b.id))
      end

      -- where it comes from: Compendium, Appearance tooltips, the Item Sets tag, the Real Dungeons page
      ck(T.DungeonFinishText("ony") == "Onyxia in Onyxia's Lair", "the finish text: " .. tostring(T.DungeonFinishText("ony")))
      for _, it in ipairs(def.items) do
        local how = table.concat(T:HowToGet(it), " | ")
        ck(how:find("In WoW: defeat Onyxia in Onyxia's Lair with TapCatForever on to get the whole set at once", 1, true)
          and how:find("Onyxia's Brood set (0/6), cosmetic only", 1, true) and not how:find("Adventure", 1, true) and not how:find("!", 1, true),
          "how to get " .. it.id .. ": " .. how)
        ck(T:ItemFromRealDungeon(it), "a real WoW reward: " .. it.id)
      end
      ck(T.CosmeticSetTag(def) == "WoW: Onyxia", "Item Sets tag: " .. tostring(T.CosmeticSetTag(def)))
      local row
      for _, rw in ipairs(T:RealDungeonList()) do if rw.tier.key == "ony" then row = rw end end
      ck(row and row.set == def and #row.companions == 0, "the Real Dungeons page lists Onyxia's Lair with the set")
      -- the Appearance tab's tooltip (UI.lua) shows the same lines
      local lines = {}
      local tt = { AddLine = function(_, l) lines[#lines + 1] = tostring(l) end, AddDoubleLine = function() end, SetText = function() end,
        Show = function() end, SetOwner = function() end, ClearLines = function() end }
      setmetatable(tt, { __index = function() return function() end end })
      pcall(T.ItemTooltip, T, tt, head)
      ck(table.concat(lines, " | "):find("defeat Onyxia in Onyxia's Lair", 1, true), "the item tooltip names the source: " .. table.concat(lines, " | "))

      -- the real game
      local GI, UG = GetInstanceInfo, UnitGUID
      local place = { "Onyxia's Lair", 249 }
      GetInstanceInfo = function() return place[1], _inInstance, 1, "Normal", 40, 0, false, place[2] end
      local bossNpc
      UnitGUID = function(u) if u == "boss1" and bossNpc then return "Creature-0-1-2-3-" .. bossNpc .. "-0001" end return nil end
      local ev = T.realBossEvents
      local function enter(name, id, kind) place = { name, id }; _inInstance = kind or "raid"; _fire("PLAYER_ENTERING_WORLD") end
      local function leave() _inInstance = false; _fire("ZONE_CHANGED_NEW_AREA"); if T.db.dungeonRun then T.db.dungeonRun.leftAt = T.db.dungeonRun.leftAt - 3600; _fire("ZONE_CHANGED_NEW_AREA") end end
      local function kill(id, name, npc, success)
        bossNpc = npc
        ev.scripts.OnEvent(ev, "ENCOUNTER_START", id, name, 1, 40)
        _fire("ENCOUNTER_END", id, name, 1, 40, success == nil and 1 or success)
        bossNpc = nil
      end
      local function said(s)
        for _, l in ipairs(_chat) do if l:find(s, 1, true) then return true end end
      end
      db.ui.chat = true

      -- a wipe on Onyxia gives nothing
      enter("Onyxia's Lair", 249)
      kill(1084, "Onyxia", 10184, 0)
      ck(owned() == 0 and not T.db.dungeonRun.rewarded, "a wipe gives nothing")
      -- Onyxia's fight still going on while another encounter ends (her NPC seen in it): nothing
      ev.scripts.OnEvent(ev, "ENCOUNTER_START", 1084, "Onyxia", 1, 40)
      bossNpc = 10184
      ev.scripts.OnEvent(ev, "ENCOUNTER_START", 999777, "Onyxian Warder", 1, 40)
      _fire("ENCOUNTER_END", 999777, "Onyxian Warder", 1, 40, 1)
      bossNpc = nil
      ck(owned() == 0 and not T.db.dungeonRun.rewarded, "an Onyxia fight still going on doesn't count")
      _fire("ENCOUNTER_END", 1084, "Onyxia", 1, 40, 0)
      -- another boss (Ragnaros, and a Forever dungeon's last boss) in Onyxia's Lair: nothing
      kill(672, "Ragnaros", 11502)
      kill(3334, "Varrox Bleakhoof", 247234)
      ck(owned() == 0, "other bosses don't give it")
      -- the group finder's completion of Onyxia's Lair doesn't either: only her kill
      _fire("LFG_COMPLETION_REWARD")
      ck(owned() == 0, "the group finder's completion doesn't give it")
      leave()
      -- Molten Core's last boss doesn't give it
      enter("Molten Core", 409)
      kill(672, "Ragnaros", 11502)
      ck(owned() == 0, "Ragnaros doesn't give it")
      leave()

      -- 1. by encounter ID: the whole set at once, the box, the chat line and the notice over the cat
      local chat0 = #_chat
      enter("Onyxia's Lair", 249)
      kill(1084, "Onyxia", 10184)
      ck(owned() == 6, "Onyxia's kill gives the whole set: " .. owned())
      local box = T.dungeonRewardWin
      ck(box and box:IsShown() and box.title:GetText() == "You completed Onyxia's Lair", "the reward box")
      local rows = 0
      for _, rw in ipairs(box and box.rows or {}) do if rw:IsShown() then rows = rows + 1 end end
      ck(rows == 6, "6 pieces in the box: " .. rows)
      ck(box and box.note:GetText():find("Defeat Onyxia in Onyxia's Lair with another cat", 1, true), "the box says how other cats get it: " .. tostring(box and box.note:GetText()))
      if box then box:Hide() end
      ck(said("You defeated Onyxia: "), "the chat line")
      for i = chat0 + 1, #_chat do ck(not _chat[i]:find("!", 1, true) and not _chat[i]:lower():find("test", 1, true), "plain chat: " .. _chat[i]) end
      local n = T.effectNotice
      ck(n and n:IsShown() and n.text:GetText() == "|cffffffffYou unlocked|r\nthe Onyxia's Brood set", "the big-moment notice: " .. tostring(n and n.text:GetText()))
      local how = table.concat(T:HowToGet(head), " | ")
      ck(how:find("Onyxia's Brood set (6/6)", 1, true), "the set line counts the pieces: " .. how)
      -- once: killing her again gives nothing new
      leave()
      enter("Onyxia's Lair", 249)
      local c1 = #_chat
      kill(1084, "Onyxia", 10184)
      ck(owned() == 6 and said("This cat already has the whole Onyxia's Brood set"), "once per cat")
      leave()

      -- 2. another cat, a non-English client and a hidden encounter ID: her NPC ID
      local classes = { "MAGE", "WARRIOR", "PRIEST", "ROGUE" }
      local others = {}
      for _, c in ipairs(classes) do if c ~= db.class then others[#others + 1] = c end end
      T:SetClass(others[1])
      ck(owned() == 0, "the other cat doesn't have it yet")
      enter("Onyxia's Lair", 249)
      kill(_SECRET, "Ониксия", 10184)
      ck(owned() == 6, "Onyxia by NPC ID with a Russian name and a hidden encounter ID: " .. owned())
      if T.dungeonRewardWin then T.dungeonRewardWin:Hide() end
      leave()

      -- 3. a third cat: an encounter ID this version doesn't know, her English name only
      T:SetClass(others[2])
      ck(owned() == 0, "the third cat doesn't have it yet")
      enter("Onyxia's Lair", 249)
      kill(999003, "Onyxia")
      ck(owned() == 6, "Onyxia by her English name: " .. owned())
      leave()

      -- 4. a fourth cat: a hidden map ID and name, her NPC ID alone finds the place
      T:SetClass(others[3])
      enter(_SECRET, _SECRET)
      kill(_SECRET, _SECRET, 10184)
      ck(owned() == 6, "a hidden place: her NPC ID tells it: " .. owned())
      leave()
      GetInstanceInfo, UnitGUID = GI, UG

      -- test mode: take it away and grant it again (the same real-kill grant)
      local was = T.db.ui.testMode
      T.db.ui.testMode = true
      local keys = {}
      for _, b in ipairs(T.TEST_BOOSTS) do keys[b.key] = b end
      ck(keys.onyxiakill and keys.onyxiaclear, "the boosts are registered")
      T:Equip(head)
      ck(T:TestBoost("onyxiaclear") and owned() == 0 and not T:IsEquipped(head), "the clear boost takes it away")
      ck(T:TestBoost("onyxiakill") and owned() == 6, "the grant boost gives it")
      ck(T:TestBoost("onyxiakill") == false, "and only once")
      T.db.ui.testMode = was
      return table.concat(bad, "\n")
    ''')
    if r:
        raise AssertionError("onyxia set section:\n" + r)
    edges()
    print("onyxia set section (Onyxia's Brood: real Onyxia kill by encounter ID, NPC ID and English name, once per cat; wipe, fight in progress, other bosses, group finder, Adventure, chests and shop give nothing; sources, box, chat, notice, boosts): all checks passed")


def edges():
    """the textures themselves fade out before the canvas edge: no layer (helm, wings, fire frames, glows) has
    more than a faint glow within 16 units of it, and the aura's base texture (drawn at 1.25 times the cat)
    is empty along its own border"""
    import os, re
    from PIL import Image
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    src = open(os.path.join(root, "Sets", "OnyxiasBrood.lua")).read()
    bad = []
    rows = re.findall(r'\["(cos:onyxia_[^"]+)"\] = \{ "([^"]+)", (\d+), (\d+), (\d+), (\d+)', src)
    assert len(rows) >= 20, "the set's drawings in Sets/OnyxiasBrood.lua"
    for key, tex, x, y, w, h in rows:
        x, y, w, h = int(x), int(y), int(w), int(h)
        a = Image.open(os.path.join(root, "Art", "v", tex + ".tga")).convert("RGBA").split()[-1]
        px = a.load()
        worst = 0
        # texture pixels are 2 canvas units; check every pixel whose canvas position is within 16 of an edge
        for j in range(h // 2):
            cy = y + 2 * j
            for i in range(w // 2):
                cx = x + 2 * i
                if cx < 16 or cy < 16 or cx >= 496 or cy >= 496:
                    worst = max(worst, px[i, j])
        if worst > 40: bad.append("%s is %.2f opaque within 16 units of the canvas edge" % (key, worst / 255.0))
    a = Image.open(os.path.join(root, "Art", "onyxia_aura.tga")).convert("RGBA").split()[-1]
    W, H = a.size
    border = [a.getpixel((i, 0)) for i in range(W)] + [a.getpixel((i, H - 1)) for i in range(W)] + \
             [a.getpixel((0, j)) for j in range(H)] + [a.getpixel((W - 1, j)) for j in range(H)]
    if max(border) > 0: bad.append("the aura's base texture reaches its border")
    if bad: raise AssertionError("onyxia set edges:\n" + "\n".join(bad))

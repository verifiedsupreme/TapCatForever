# 1.9.2 Sell junk (Gear.lua TCF:JunkGear, TCF:EquipBestWaiting, TCF:SellJunk; UI_Gear.lua's button,
# tooltip and confirm; Enchanting.lua TCF:DisenchantableJunk and the Forge's Disenchant junk button).
# While Equip best still has something to put on, Sell junk keeps the old rule (only gear that lowers
# Power, extra copies and gear the class can't use) and says "Equip best first ...". Once Equip best
# would change nothing, it sells everything the cat isn't wearing, gear for later levels included.
# Legendaries are never sold by it, worn gear (two copies of a ring or trinket too) is kept, crafted
# gear pays Trade Gold, and only the current class's bag is touched. Disenchant junk uses the same list.

LUA_HEAD = r'''
  local T = TapCatForever
  local fails = {}
  BreakUpLargeNumbers = nil   -- (the real client's commas; the mock has none)
  local said = {}
  local print0 = T.Print
  T.Print = function(self, m, f) said[#said + 1] = tostring(m); return print0(self, m, f) end
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function clean(s, what)
    ck(type(s) == "string" and not s:find("!", 1, true) and not s:find("\226\128\148"), what .. ": plain wording: " .. tostring(s))
  end
  local function tipText(frame)
    local lines = {}
    GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
    GameTooltip.AddDoubleLine = function(_, a, b) lines[#lines + 1] = tostring(a) .. " " .. tostring(b) end
    local fn = frame:GetScript("OnEnter")
    if fn then fn(frame) end
    GameTooltip.AddLine = nil; GameTooltip.AddDoubleLine = nil
    return table.concat(lines, " / ")
  end
'''


def _run(lua, body, what):
    r = lua.execute(LUA_HEAD + body + "\n return table.concat(fails, '; ')")
    if r:
        raise AssertionError("sell junk (%s): %s" % (what, r))


def check(seed, load_addon):
    _modes(seed, load_addon)
    _forge(seed, load_addon)
    print("sell junk section (keeps the old rule and says Equip best first while Equip best has something to put on; "
          "after Equip best sells everything not worn, gear for later levels too, with a plain confirm; Legendaries and "
          "worn gear kept, two worn copies of a ring kept, crafted gear for Trade Gold, only this class's bag; "
          "Disenchant junk follows the same list): all checks passed")


def _modes(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
      T:SetClass("WARRIOR")
      local c = "WARRIOR"
      T:CD(c).level = 30
      local bag, eq = T:Bag(c), T:GearEquipped(c)
      for k in pairs(bag) do bag[k] = nil end
      for k in pairs(eq) do eq[k] = nil end
      local function find(f)
        for _, it in ipairs(T.GEAR_LIST) do
          if not it.retired and not it.placeholder and f(it) then return it end
        end
      end
      local function statted(it) local st = T.GearStats(it); for k, v in pairs(st) do if k ~= "dps" and k ~= "spd" and v > 0 then return true end end end
      local mine = function(it) return T:GearUsable(it, c) and not it.crafted and not it.suffix and not it.custom end
      -- a ring worth wearing twice, a chest, an equal chest (another item), a chest for later levels,
      -- a Legendary, gear the class can't use, crafted gear for later levels
      local ring = find(function(it) return mine(it) and it.slot == "FINGER" and it.req >= 20 and it.req <= 30 and it.q == 2 and statted(it) end)
      local chest = find(function(it) return mine(it) and it.slot == "CHEST" and it.req >= 25 and it.req <= 30 and it.q == 2 and statted(it) end)
      local same = find(function(it) return mine(it) and it.slot == "CHEST" and it.id ~= chest.id and it.req <= 30 and it.ilvl <= chest.ilvl and it.q <= 2 end)
      local later = find(function(it) return mine(it) and it.slot == "CHEST" and it.req >= 50 and it.q == 3 end)
      local legend = find(function(it) return it.q == 5 and not it.custom end)
      local cant = find(function(it) return not T:GearUsable(it, c) and not it.crafted and it.q == 2 end)
      local crafted = find(function(it) return it.crafted and T:GearUsable(it, c) and it.req > 30 and it.slot ~= "FINGER" end)
      local legs = find(function(it) return mine(it) and it.slot == "LEGS" and it.req >= 20 and it.req <= 30 and it.q == 2 and statted(it) end)
      local head = find(function(it) return mine(it) and it.slot == "HEAD" and it.req >= 50 and it.q == 3 and statted(it) end)
      ck(ring and chest and same and later and legend and cant and crafted and legs and head, "test items found")
      bag[ring.id], bag[chest.id], bag[same.id], bag[later.id] = 2, 2, 1, 1
      bag[legend.id], bag[cant.id], bag[crafted.id] = 1, 1, 1
      -- another class's bag is never touched
      local mbag = T:Bag("MAGE")
      mbag[cant.id] = (mbag[cant.id] or 0) + 3
      local m0 = mbag[cant.id]

      ---------------------------------------------------------------- 1. Equip best, then everything not worn
      T:EquipBestGear(c)
      ck(eq.FINGER1 == ring.id and eq.FINGER2 == ring.id, "Equip best wears both copies of the ring")
      ck(eq.CHEST == chest.id, "Equip best wears the better chest")
      ck(not T:EquipBestWaiting(c), "after Equip best nothing is waiting")
      local junk, n, coins, gold, info = T:JunkGear()
      ck(info and info.all == true, "everything-not-worn mode")
      ck(not junk[ring.id], "two worn copies of the ring are kept")
      ck(junk[chest.id] == 1, "the spare copy of the worn chest goes")
      ck(junk[same.id] == 1, "an equal chest goes")
      ck(junk[later.id] == 1, "gear for later levels goes")
      ck(not junk[legend.id], "a Legendary is never sold")
      ck(junk[cant.id] == 1 and junk[crafted.id] == 1, "gear the class can't use and crafted gear go")
      ck(n == 5 and info.later == 2, "5 items, 2 of them for later levels: " .. n .. " " .. tostring(info.later))
      for slot, id in pairs(eq) do
        ck((junk[id] or 0) <= bag[id] - T.GearEquippedCount(eq, id), "worn gear is kept: " .. slot)
      end
      ck(gold > 0 and select(2, T:GearSellValue(crafted)) == "gold", "crafted gear pays Trade Gold: " .. gold)
      -- the words
      local paid = T.Commas(coins) .. " TapCoins and " .. T.Commas(gold) .. " Trade Gold"
      local conf = T.SellJunkConfirmText(n, paid, info)
      clean(conf, "confirm")
      ck(conf:find("Sell 5 items for " .. paid .. "?", 1, true), "the confirm says how many and what it pays: " .. conf)
      ck(conf:find("everything in your bag that your cat isn't wearing", 1, true) and conf:find("gear for later levels: 2 items", 1, true)
        and conf:find("Legendaries are kept", 1, true) and not conf:find("Equip best first", 1, true), "the confirm says what goes: " .. conf)
      local none = T.SellJunkConfirmText(1, "2 TapCoins", { all = true, later = 0 })
      clean(none, "confirm, nothing for later levels")
      ck(none:find("Sell 1 item for 2 TapCoins?", 1, true) and none:find("Gear for later levels would go too", 1, true), "one item, none for later levels: " .. none)
      ck(T.SellJunkConfirmText(1234, "x", info):find("Sell 1,234 items", 1, true), "commas in the count")

      -- the Gear page's button: tooltip, confirm, sell
      T:CreateWindow(); T.window:Show(); T.window:SelectTab(1); _update(0.2)
      local btn
      for _, f in ipairs(_frames) do if f.kind == "Button" and f.GetText and f:GetText() == "Sell junk" then btn = f end end
      ck(btn, "the Sell junk button")
      if btn then
        local tip = tipText(btn)
        clean(tip, "tooltip")
        ck(tip:find("wearing its best gear", 1, true) and tip:find("gear for later levels included", 1, true) and tip:find("Legendaries are kept", 1, true)
          and tip:find("Right now: 5 items for " .. paid, 1, true) and tip:find("Gear for later levels in that: 2 items", 1, true)
          and not tip:find("Equip best first", 1, true), "tooltip after Equip best: " .. tip)
        local asked
        StaticPopupDialogs = {}
        StaticPopup_Show = function(name, a) asked = { name = name, a = a }; return asked end
        btn.scripts.OnClick(btn)
        ck(asked and asked.name == "TAPCATFOREVER_SELL_JUNK" and asked.a == conf, "the button asks with that text: " .. tostring(asked and asked.a))
        ck(bag[later.id] == 1, "nothing is sold before the answer")
        local coins0, gold0, chat0 = T.db.coins, T:ProfState().gold, #said
        StaticPopupDialogs.TAPCATFOREVER_SELL_JUNK.OnAccept()
        StaticPopupDialogs, StaticPopup_Show = nil, nil
        ck(T.db.coins == coins0 + coins, "TapCoins paid: " .. (T.db.coins - coins0) .. " vs " .. coins)
        ck(T:ProfState().gold - gold0 >= gold, "Trade Gold paid: " .. (T:ProfState().gold - gold0) .. " vs " .. gold)
        local line = said[#said] or ""
        clean(line, "chat line")
        ck(#said > chat0 and line:find("Sold 5 items your cat wasn't wearing for", 1, true), "the chat line: " .. line)
      end
      ck(bag[ring.id] == 2 and bag[chest.id] == 1 and not bag[same.id] and not bag[later.id] and not bag[cant.id] and not bag[crafted.id]
        and bag[legend.id] == 1, "left: the worn gear and the Legendary")
      ck(mbag[cant.id] == m0, "the Mage's bag is untouched")
      ck(select(2, T:JunkGear()) == 0, "nothing left to sell")

      ---------------------------------------------------------------- 2. something waiting: the old rule
      bag[legs.id] = 1                                -- an upgrade for an empty slot
      bag[head.id] = 1                                -- an upgrade for later levels (the head slot is empty)
      bag[chest.id] = 2                               -- a spare copy of the worn chest
      bag[same.id] = 1                                -- a worse chest
      ck(T:EquipBestWaiting(c), "Equip best has the legs to put on")
      local snap = {}; for k, v in pairs(eq) do snap[k] = v end
      junk, n, coins, gold, info = T:JunkGear()
      local still = true; for k, v in pairs(snap) do if eq[k] ~= v then still = false end end
      for k in pairs(eq) do if snap[k] == nil then still = false end end
      ck(still, "checking Equip best changes nothing worn")
      ck(info and info.all == false, "the old rule while Equip best has something")
      ck(not junk[legs.id] and not junk[head.id], "upgrades are kept, even for later levels: " .. tostring(junk[legs.id]) .. " " .. tostring(junk[head.id]))
      ck(not junk[legend.id] and not junk[ring.id], "the Legendary and the worn rings are kept")
      ck(junk[chest.id] == 1, "the extra copy of the worn chest goes (one chest slot)")
      ck(junk[same.id] == 1, "the worse chest goes")
      conf = T.SellJunkConfirmText(n, "9 TapCoins", info)
      clean(conf, "old-rule confirm")
      ck(conf:find("of junk for 9 TapCoins?", 1, true) and conf:find("Equip best first to sell everything your cat isn't wearing.", 1, true)
        and conf:find("Legendaries are kept", 1, true), "the old-rule confirm: " .. conf)
      if btn then
        local tip = tipText(btn)
        clean(tip, "old-rule tooltip")
        ck(tip:find("Equip best first to sell everything your cat isn't wearing.", 1, true) and tip:find("Legendaries", 1, true)
          and not tip:find("Gear for later levels in that", 1, true), "the old-rule tooltip: " .. tip)
      end
      T:SellJunk()
      ck(bag[legs.id] == 1 and bag[head.id] == 1 and bag[legend.id] == 1 and bag[chest.id] == 1 and not bag[same.id], "the old rule sold only the junk")
      ck((said[#said] or ""):find("of junk for", 1, true), "the old chat line: " .. tostring(said[#said]))
      -- Equip best puts the legs on: now everything not worn goes
      T:EquipBestGear(c)
      ck(eq.LEGS == legs.id and not T:EquipBestWaiting(c), "Equip best wore the legs")
      junk, n, coins, gold, info = T:JunkGear()
      ck(info.all and junk[head.id] == 1 and n == 1 and info.later == 1, "then the helm for later levels goes: " .. n)
      -- the confirm sells only what it listed, even if Equip best is clicked while it is open
      local boots = find(function(it) return mine(it) and it.slot == "FEET" and it.req >= 20 and it.req <= 30 and it.q == 2 and statted(it) end)
      ck(boots, "found: boots")
      if btn and boots then
        bag[boots.id] = 1                               -- the feet slot is empty: the boots are waiting
        bag[same.id] = 1                                -- a worse chest: junk by the old rule
        ck(T:EquipBestWaiting(c), "the boots are waiting")
        local asked
        StaticPopupDialogs = {}
        StaticPopup_Show = function(name, a) asked = { name = name, a = a }; return asked end
        btn.scripts.OnClick(btn)
        ck(asked and asked.a:find("Sell 1 item of junk", 1, true), "the old-rule confirm lists one item: " .. tostring(asked and asked.a))
        T:EquipBestGear(c)                              -- clicked while the confirm is open
        ck(eq.FEET == boots.id and not T:EquipBestWaiting(c), "Equip best wore the boots")
        StaticPopupDialogs.TAPCATFOREVER_SELL_JUNK.OnAccept()
        StaticPopupDialogs, StaticPopup_Show = nil, nil
        ck(not bag[same.id] and bag[head.id] == 1 and bag[legend.id] == 1, "only the chest the confirm listed was sold, the helm for later levels stays")
        ck((said[#said] or ""):find("Sold 1 item of junk for", 1, true), "the chat line says what was sold: " .. tostring(said[#said]))
      end
      -- a list made for this class sells nothing once another class is picked
      do
        bag[same.id] = 1
        local j, jn, _, _, ji = T:JunkGear()
        ck(jn >= 1 and ji.class == c, "the list knows its class")
        T.db.class = "MAGE"
        ck(T:SellJunk(j, ji) == 0 and mbag[cant.id] == m0, "a Warrior list sells nothing from the Mage's bag")
        T.db.class = c
        ck(bag[same.id] == 1, "and nothing from the Warrior's")
        bag[same.id] = nil
      end

      ---------------------------------------------------------------- 3. odd cases
      -- a usable Legendary at the cat's level is never sold either, in both modes
      T:CD(c).level = 60
      for k in pairs(bag) do bag[k] = nil end
      for k in pairs(eq) do eq[k] = nil end
      local leg60 = find(function(it) return it.q == 5 and T:GearUsable(it, c) and it.req <= 60 end)
      ck(leg60, "found: leg60")
      if leg60 then
        bag[leg60.id] = 2
        local j = T:JunkGear()
        ck(not j[leg60.id], "a usable Legendary waiting in the bag is kept")
        T:EquipBestGear(c)
        j = T:JunkGear()
        ck(not j[leg60.id], "a spare Legendary is kept after Equip best")
      end
      -- two of the same trinket worn: both kept
      local trink = find(function(it) return mine(it) and it.slot == "TRINKET" and it.req <= 60 end)
      ck(trink, "found: trink")
      if trink then
        for k in pairs(bag) do bag[k] = nil end
        for k in pairs(eq) do eq[k] = nil end
        bag[trink.id] = 3
        eq.TRINKET1, eq.TRINKET2 = trink.id, trink.id
        local j, jn, _, _, ji = T:JunkGear()
        ck(ji.all and j[trink.id] == 1 and jn == 1, "two worn trinkets kept, the third goes: " .. jn)
      end
      -- two copies of a one-hander worn by a dual-wielder: both kept, the third goes
      local r = "ROGUE"
      T:CD(r).level = 60
      local rbag, req = T:Bag(r), T:GearEquipped(r)
      local blade = find(function(it) return it.slot == "1H" and T:GearUsable(it, r) and it.req <= 60 and (it.q or 0) < 5 end)
      ck(blade, "found: blade")
      if blade then
        for k in pairs(rbag) do rbag[k] = nil end
        for k in pairs(req) do req[k] = nil end
        rbag[blade.id] = 3
        req.MAINHAND, req.OFFHAND = blade.id, blade.id
        local j, jn, _, _, ji = T:JunkGear(r)
        ck(ji.all and j[blade.id] == 1 and jn == 1, "two worn one-handers kept, the third goes: " .. jn)
      end
      -- a starter weapon next to an empty main hand is waiting (a cat can wear its starter at any
      -- level), so Sell junk never sells it then
      local sc, sw
      for _, cl in ipairs(T.CLASSES) do
        local w = T:StarterWeapon(cl.key)
        if w and (not sw or w.req > sw.req) then sc, sw = cl.key, w end
      end
      ck(sw, "found: a starter weapon")
      if sw then
        local sbag, seq = T:Bag(sc), T:GearEquipped(sc)
        local lv0 = T:CD(sc).level
        T:CD(sc).level = 1
        for k in pairs(sbag) do sbag[k] = nil end
        for k in pairs(seq) do seq[k] = nil end
        sbag[sw.id] = 1
        ck(T:EquipBestWaiting(sc), "the starter weapon is waiting (class level " .. sw.req .. ")")
        local j, _, _, _, ji = T:JunkGear(sc)
        ck(not ji.all and not j[sw.id], "the starter weapon is kept")
        T:EquipBestGear(sc)
        ck(seq.MAINHAND == sw.id, "Equip best wears the starter weapon")
        T:CD(sc).level = lv0
      end
      -- an empty bag: nothing to sell, and the button says so without asking
      for k in pairs(bag) do bag[k] = nil end
      for k in pairs(eq) do eq[k] = nil end
      ck(select(2, T:JunkGear()) == 0 and T:SellJunk() == 0, "an empty bag sells nothing")
    ''', "modes")


def _forge(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
      T:SetClass("WARRIOR")
      local c = "WARRIOR"
      T:CD(c).level = 30
      local bag, eq = T:Bag(c), T:GearEquipped(c)
      for k in pairs(bag) do bag[k] = nil end
      for k in pairs(eq) do eq[k] = nil end
      local function find(f)
        for _, it in ipairs(T.GEAR_LIST) do if not it.retired and not it.placeholder and f(it) then return it end end
      end
      local mine = function(it) return T:GearUsable(it, c) and not it.crafted and not it.suffix and not it.custom end
      local now = find(function(it) return mine(it) and it.slot == "WRIST" and it.req >= 20 and it.req <= 30 and it.q == 2 end)
      local later = find(function(it) return mine(it) and it.slot == "WRIST" and it.req >= 50 and it.q == 3 end)
      local legend = find(function(it) return it.q == 5 and not it.custom end)
      ck(now and later and legend, "test items found")
      bag[now.id], bag[later.id], bag[legend.id] = 2, 1, 1
      -- before Equip best: the bracers for later levels are an upgrade and stay
      local j, n, info = T:DisenchantableJunk()
      ck(info.all == false and not j[later.id], "the old rule keeps upgrades for later levels")
      T:EquipBestGear(c)
      ck(eq.WRIST == now.id, "Equip best wears the bracers")
      j, n, info = T:DisenchantableJunk()
      ck(info.all and j[later.id] == 1 and j[now.id] == 1 and not j[legend.id] and n == 2 and info.later == 1, "after Equip best: everything not worn: " .. n)
      -- the Forge's button says the same
      T.db.classData[c].level = 30
      ck(T:ToggleForge(), "the Forge opens")
      local f = T.forge
      f.page = "disenchant"; f.list = 1; f:Refresh()
      local b = f.listView.junk
      local tip = tipText(b)
      clean(tip, "Disenchant junk tooltip")
      ck(tip:find("everything in your bag it isn't wearing, gear for later levels included", 1, true) and tip:find("Right now: 2 items.", 1, true),
        "the tooltip after Equip best: " .. tip)
      local chat0 = #said
      b.scripts.OnClick(b)
      local line = said[#said] or ""
      clean(line, "arm line")
      ck(#said > chat0 and line:find("This disenchants 2 items your cat isn't wearing, including 1 item for later levels.", 1, true), "asks first: " .. line)
      ck(bag[later.id] == 1, "nothing disenchanted yet")
      b.scripts.OnClick(b)
      ck(not bag[later.id] and bag[now.id] == 1 and bag[legend.id] == 1, "disenchanted all but the worn bracers and the Legendary")
      ck((said[#said] or ""):find("Disenchanted 2 items your cat wasn't wearing:", 1, true), "the result line: " .. tostring(said[#said]))
      -- with something waiting the tooltip says to Equip best first
      local legs = find(function(it) return mine(it) and it.slot == "LEGS" and it.req <= 30 and it.q == 2 end)
      bag[legs.id] = 1
      f:Refresh()
      tip = tipText(b)
      clean(tip, "old-rule Disenchant junk tooltip")
      ck(tip:find("Equip best first to disenchant everything your cat isn't wearing.", 1, true), "the old-rule tooltip: " .. tip)
      -- the second click disenchants what the first said, even if Equip best is clicked in between
      bag[now.id], bag[later.id] = 2, 1                -- a spare copy of the worn bracers, bracers for later levels
      j, n, info = T:DisenchantableJunk()
      ck(not info.all and n == 1 and j[now.id] == 1 and not j[later.id], "the old rule: only the spare bracers: " .. n)
      chat0 = #said
      b.scripts.OnClick(b)
      ck(#said > chat0 and (said[#said] or ""):find("This disenchants 1 item of junk.", 1, true), "asks about one item: " .. tostring(said[#said]))
      T:EquipBestGear(c)
      ck(eq.LEGS == legs.id and not T:EquipBestWaiting(c), "Equip best wore the legs")
      b.scripts.OnClick(b)
      ck(bag[now.id] == 1 and bag[later.id] == 1 and bag[legend.id] == 1, "only the spare bracers went, the bracers for later levels stay")
      ck((said[#said] or ""):find("Disenchanted 1 item of junk:", 1, true), "the result line: " .. tostring(said[#said]))
    ''', "forge")

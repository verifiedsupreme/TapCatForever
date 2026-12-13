# Adventure track E: the in-dungeon banner inside the main window (not a pop-up): shown only
# inside a real dungeon or raid, updates live (bosses this run, chest limits), hidden outside.
def check(seed, load_addon):
    lua = load_addon()
    lua.execute("_seed = %d; math.randomseed(_seed)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local bad = {}
      local function ck(c, m) if not c then bad[#bad + 1] = m end end
      T:ToggleWindow()
      T:RefreshDungeonBanner()
      ck(not (T.dungeonBanner and T.dungeonBanner.shown), "no banner outside instances")
      _inInstance = "party"
      _fire("PLAYER_ENTERING_WORLD")
      local b = T.dungeonBanner
      ck(b and b.shown, "the banner shows inside a dungeon while the window is open")
      local txt = b and b.text:GetText() or ""
      -- (1.7.12) finishing gives looks: (1.8.0) the Deadmines set first, then its companion cat
      ck(txt:find("You're in The Deadmines.", 1, true) and txt:find("Defeat Edwin VanCleef for the Deadmines set.", 1, true)
        and txt:find("Bosses this run: 0.", 1, true), "banner text: " .. txt)
      ck(txt:find("Real boss rewards: hover.", 1, true), "it says there are real boss rewards here: " .. txt)
      ck(not txt:find("!", 1, true), "no exclamation marks: " .. txt)
      -- it stays three short lines in a fixed height (the stats above it end about 55 px over
      -- the column's bottom), and the full lines are in its tooltip
      local function shortLines(t)
        local n, long = 0, 0
        for l in (t .. "\n"):gmatch("(.-)\n") do
          n = n + 1
          local plain = l:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
          long = math.max(long, #plain)
        end
        return n, long
      end
      local nl, longest = shortLines(txt)
      ck(nl <= 3 and longest <= 52 and T.DUNGEON_BANNER_H <= 50, string.format("three short lines (%d lines, longest %d, height %s)", nl, longest, tostring(T.DUNGEON_BANNER_H)))
      ck(b:GetParent() ~= T.window, "the banner belongs to the character column")
      -- a boss dies: the count goes up while it is open
      _fire("ENCOUNTER_END", 1, "Miner Johnson", 1, 5, 1)
      txt = b.text:GetText()
      ck(txt:find("Bosses this run: 1.", 1, true), "live boss count: " .. txt)
      -- (1.7.12) the tooltip says what real dungeons give and the daily rare skin limit
      local tip0 = {}
      local G0 = GameTooltip
      GameTooltip = { AddLine = function(_, l) tip0[#tip0 + 1] = l end, SetOwner = function() end, Show = function() end }
      b.scripts.OnEnter(b)
      GameTooltip = G0
      local t0 = table.concat(tip0, " / ")
      ck(t0:find("cosmetic set and companion cat", 1, true) and t0:find("Each boss gives 15 TapCoins", 1, true) and not t0:find("Dungeon Chest", 1, true),
        "the tooltip explains real dungeon rewards: " .. t0)
      -- a dungeon with a set says so
      do
        local CI = T.CurrentInstance
        T.CurrentInstance = function() local h = CI(); if h then h.name = "Scarlet Monastery"; h.id = 189 end; return h end
        T:RefreshDungeonBanner()
        ck(b.text:GetText():find("Defeat a wing's last boss for its set and companion.", 1, true), "Scarlet Monastery gives its set: " .. b.text:GetText())
        T.CurrentInstance = CI
      end
      -- every place and state stays short
      for _, nm in ipairs({ "Scarlet Monastery", "Blackrock Depths", "Ruins of Ahn'Qiraj" }) do
        local CI = T.CurrentInstance
        T.CurrentInstance = function() local h = CI(); if h then h.name = nm end; return h end
        T:RefreshDungeonBanner()
        local _, lg = shortLines(b.text:GetText())
        ck(lg <= 52, nm .. ": lines stay short: " .. b.text:GetText())
        T.CurrentInstance = CI
      end
      T.db.dungeonDay = nil
      -- the tooltip lists the real boss rewards
      local tip = {}
      local tt = { AddLine = function(_, l) tip[#tip + 1] = l end, SetOwner = function() end, Show = function() end }
      local G = GameTooltip
      GameTooltip = tt
      b.scripts.OnEnter(b)
      GameTooltip = G
      local all = table.concat(tip, " / ")
      ck(all:find("Edwin VanCleef (Defias Bandit Cat, 15% each kill)", 1, true), "tooltip lists real boss rewards: " .. all)
      -- a raid: no set or companion from Molten Core, the boss TapCoins, and (1.9.1) its bosses' Raider's Hoards this week
      _inInstance = "raid"
      local CIr = T.CurrentInstance
      T.CurrentInstance = function() local h = CIr(); if h then h.name = "Molten Core"; h.id = 409 end; return h end
      _fire("ZONE_CHANGED_NEW_AREA")
      txt = b.text:GetText()
      ck(txt:find("30 TapCoins a boss.", 1, true) and txt:find("Raider's Hoards this week: 0/10.", 1, true), "raid banner: " .. txt)
      T.CurrentInstance = CIr
      -- the window closed: hidden; leaving: hidden
      T.window:Hide()
      T:RefreshDungeonBanner()
      ck(not b.shown, "hidden while the window is closed")
      T.window:Show()
      _inInstance = false
      _fire("ZONE_CHANGED_NEW_AREA")
      ck(not b.shown, "hidden outside instances")
      return table.concat(bad, "; ")
    ''')
    if r:
        raise AssertionError("adventure banner: " + r)
    print("adventure dungeon banner section (inside the window only in dungeons and raids, live boss count, what finishing gives (set, companion), real boss rewards in its tooltip): all checks passed")

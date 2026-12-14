# 1.9.1: every Adventure raid boss kill drops a Raider's Hoard, with no fighting-time clock. Each boss
# of every raid, first kill and repeat kill, with an empty clock and a full one: exactly one Hoard a
# kill (the first clear's Hoard is the final boss's one). Zones and dungeons keep their Prize Ticket
# clock. A real fight in Molten Core: Hoards equal boss kills. The zone tooltip and the help say so.


def check(seed, load_addon):
    lua = load_addon()
    lua.execute("_seed = %d; math.randomseed(_seed)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local bad = {}
      local function ck(c, m) if not c then bad[#bad + 1] = m end end
      T:SetClass("WARRIOR")
      local cd = T:CD()
      local adv = cd.adv
      local function hoards() return T:ChestsOf("raid") end
      local nRaids, nKills = 0, 0
      for ti, t in ipairs(T.TIERS) do
        if t.raid and not t.advHidden then
          nRaids = nRaids + 1
          for bi = 1, #t.bosses do
            local final = bi == #t.bosses
            local code = T.AdvStageCode(ti, bi * 2)
            for _, c in ipairs({ { "first", 0 }, { "repeat", 0 }, { "repeat, full clock", 1e6 }, { "repeat, half clock", 1800 } }) do
              adv.tier, adv.stage = ti, bi * 2
              if c[1] == "first" then
                adv.cleared[code] = nil
                if final then T.db.zonesCleared = T.db.zonesCleared or {}; T.db.zonesCleared[t.key] = nil end
              else
                adv.cleared[code] = true
              end
              adv.chestClock = c[2]
              local h0 = hoards()
              T:AdvMobKilled({ name = t.bosses[bi][1], boss = bi, final = final, level = 63 })
              nKills = nKills + 1
              ck(hoards() == h0 + 1, string.format("%s boss %d (%s): one Raider's Hoard, got %d", t.name, bi, c[1], hoards() - h0))
              ck(adv.chestClock == 0, string.format("%s boss %d (%s): the Hoard resets the fighting clock", t.name, bi, c[1]))
            end
          end
        end
      end
      ck(nRaids >= 5, "raids checked: " .. nRaids)
      -- zones and dungeons keep their clock: an empty clock drops nothing, a full one drops Prize Tickets
      local function tierOf(key) for i, t in ipairs(T.TIERS) do if t.key == key then return i end end end
      for _, key in ipairs({ "westfall", "dm", "brd" }) do
        local ti = tierOf(key)
        if ti then
          local t = T.TIERS[ti]
          adv.tier, adv.stage = ti, 2
          adv.cleared[T.AdvStageCode(ti, 2)] = true
          local h0, j0 = hoards(), adv.clockDrops or 0
          adv.chestClock = 0
          T:AdvMobKilled({ name = t.bosses[1][1], boss = 1, level = t.diff or 20 })
          ck(hoards() == h0 and (adv.clockDrops or 0) == j0, key .. ": no drop on an empty clock")
          adv.chestClock = 1e6
          T:AdvMobKilled({ name = t.bosses[1][1], boss = 1, level = t.diff or 20 })
          ck(hoards() == h0 and (adv.clockDrops or 0) == j0 + 1 and adv.chestClock == 0, key .. ": a full clock drops Prize Tickets, never a Hoard")
        end
      end
      -- a real fight: a strong level 60 cat farming Molten Core's first boss gets a Hoard for every boss kill
      local mc = tierOf("mc")
      cd.level = 60
      for _ = 1, 120 do local g = T:RollRaidEpic("WARRIOR"); if g then T:GrantGear(g, "test") end end
      T:EquipBestGear("WARRIOR")
      adv.tier, adv.stage, adv.auto, adv.active, adv.chestClock = mc, 2, false, true, 0
      adv.best = math.max(adv.best, T.AdvStageCode(mc, 2))
      adv.cleared[T.AdvStageCode(mc, 2)] = true
      T:AdvReset()
      local k0, h0 = adv.bossKills, hoards()
      for _ = 1, 6000 do T:AdvTick(0.1); if adv.stage ~= 2 then adv.stage = 2 end end
      local kills = adv.bossKills - k0
      ck(kills >= 3, "the cat beat Molten Core's first boss a few times in 10 minutes: " .. kills)
      ck(hoards() - h0 == kills, string.format("a Hoard for every raid boss kill: %d kills, %d Hoards", kills, hoards() - h0))
      adv.active = false
      -- what players read
      local zs = table.concat(T:AdvZoneSummary(mc), " / ")
      ck(zs:find("Raider's Hoard from boss kills: every raid boss drops one, every time.", 1, true) and not zs:find("grows the longer", 1, true),
        "the raid zone tooltip: " .. zs)
      ck(select(1, T:AdvChestChances(mc)) == 1, "the raid chance is 100%")
      ck(T:AdvFirstKillText(mc) == "two pieces of its loot and a Raider's Hoard", "first kill text: " .. T:AdvFirstKillText(mc))
      for _, l in ipairs(T:AdvZoneSummary(mc)) do ck(not l:find("!", 1, true), "no exclamation marks: " .. l) end
      _raidHoard = string.format("%d raids, %d kills checked; a 10 minute Molten Core fight: %d boss kills, %d Hoards", nRaids, nKills, kills, hoards() - h0)
      return table.concat(bad, "\n")
    ''')
    # the Adventure guide's rewards page (a local table in UI_AdventureInfo.lua)
    import os
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    with open(os.path.join(root, "UI_AdventureInfo.lua"), encoding="utf-8") as fh:
        info = fh.read()
    if "every raid boss kill drops a Raider's Hoard" not in info:
        r += "\nthe rewards guide says every raid boss kill drops a Raider's Hoard"
    for old_line in ("chance of a Raider's Hoard", "(raids: a Raider's Hoard)"):
        if old_line in info:
            r += "\nthe rewards guide still says: " + old_line
    r = r.strip("\n")
    assert r == "", "raid Hoard section:\n  " + r.replace("\n", "\n  ")
    print("raid Hoard section (every Adventure raid boss kill drops one Raider's Hoard, first and repeat, any clock; zones and"
          " dungeons keep their clock; " + str(lua.globals()._raidHoard) + "; tooltip, first-kill text and help): all checks passed")

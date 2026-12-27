# 1.9.3: the leaderboards keep everyone. Nobody drops off for not being seen (before, 30 days did it): an entry
# 400 days old stays, shows and is passed on; a "take me off" 400 days old still keeps an old copy out; a full
# board (now 3,000 players) drops the player seen longest ago, never the account's own characters, and the
# notes have their own cap; a 1.9.2 save with exactly 500 players loads whole; a full board draws fast.
import sys, time

DAY = 86400

def ck(c, m):
    if not c: raise AssertionError("lb keep: " + m)

# the board as a 1.9.2 save holds it, every field filled (the biggest a row gets)
ROW = r'''
  local letters = "abcdefghijklmnopqrstuvwxyz"
  function _nm(prefix, i)
    local s, j = "", i
    for _ = 1, 3 do local a = j % 26; s = s .. letters:sub(a + 1, a + 1); j = math.floor(j / 26) end
    return prefix .. s .. "-Forever"
  end
  function _row(n, ts, d)
    return { n = n, c = "MAGE", l = 60, t = 12345678, a = 123, z = 28, v = "1.9.2", ts = ts, d = d or nil,
      x = { lv = {60,55,40,30,20,10,5,60,60}, sk = {300,300,300,300,300,300,300}, g = 123456789012, y = {5, 1234567, 12, 3, 9},
        dig = {120, 45678}, fc = {77}, sol = {42, 1234, 0, 0, 0}, solb = {95, 130, 260, 150, 410, 170, 12} }, xts = ts }
  end
  -- the size of a table as the game writes it to SavedVariables (tabs, ["key"] = value, -- [i] after list items)
  function _svSize(v)
    local n = 0
    local function ser(x, ind)
      if type(x) == "table" then
        n = n + 2
        local arr = #x
        for i = 1, arr do n = n + #ind + 1; ser(x[i], ind .. "\t"); n = n + 8 + #tostring(i) end
        for k, y in pairs(x) do
          if not (type(k) == "number" and k >= 1 and k <= arr) then
            n = n + #ind + 1 + 5 + #(type(k) == "string" and string.format("%q", k) or tostring(k)); ser(y, ind .. "\t"); n = n + 2
          end
        end
        n = n + #ind + 1
      elseif type(x) == "string" then n = n + #string.format("%q", x)
      else n = n + #tostring(x) end
    end
    ser(v, "")
    return n
  end
'''

def check(seed, load_addon):
    LB_CLIENT = sys.modules["__main__"].LB_CLIENT
    srv = 1800000000

    def client(before):
        lua = load_addon(login=False)
        lua.execute(LB_CLIENT)
        lua.execute(ROW)
        lua.execute("math.randomseed(%d)" % seed)
        lua.execute('_charName = "Kara"; _srv = %d; IsInGuild = function() return true end' % srv)
        lua.execute(before)
        lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
        lua.execute('TapCatForever.LearnSelf("Kara"); TapCatForever.db.class = "MAGE"')
        return lua

    # 1. a 1.9.2 save with exactly 500 players (the old cap), many of them close to the old 30 days, and notes
    lua = client(r'''
      local e, rm, rmn = {}, {}, {}
      for i = 1, 500 do
        local n = _nm("Old", i)
        e[n:lower()] = _row(n, _srv - math.floor(i * 29.99 * 86400 / 500), i % 3 == 0)
      end
      for i = 1, 20 do local n = _nm("Left", i); rm[n:lower()] = _srv - (10 + i) * 86400; rmn[n:lower()] = n end
      TapCatForeverDB = { ui = { shareDev = true }, board = { forever = { e = e, rm = rm, rmn = rmn, sol = {} } } }
    ''')
    MAXN = lua.eval("TapCatForever.LB_MAX_ENTRIES")
    MAXR = lua.eval("TapCatForever.LB_MAX_REMOVED")
    ck(MAXN == 3000 and MAXR == 3000 and lua.eval("TapCatForever.LB_EXPIRE") is None, "the caps: %s players, %s notes, no expiry" % (MAXN, MAXR))
    ck(lua.eval("_boardCount()") == 500, "the old save loads whole: %d" % lua.eval("_boardCount()"))
    ck(lua.eval("#TapCatForever:LeaderboardRows('taps')") == 501, "all 500 show, and your own row")
    # 400 days later, a new session: still everyone, notes too
    lua.execute('_srv = _srv + 400 * %d; TapCatForever.LeaderboardTest.reset(); _fire("PLAYER_LOGIN"); TapCatForever.LearnSelf("Kara")' % DAY)
    ck(lua.eval("_boardCount()") == 500, "400 days later every player is still there: %d" % lua.eval("_boardCount()"))
    ck(lua.eval("(function() local n = 0; for _ in pairs(TapCatForever.LeaderboardBoard(false).rm) do n = n + 1 end; return n end)()") == 20,
       "and every take-me-off note")
    ck(lua.eval("#TapCatForever:LeaderboardRows('taps')") == 501, "and they all still show")
    ck(lua.eval("TapCatForever:LeaderboardSolBoard('easy')") is not None and lua.eval("select(2, TapCatForever:LeaderboardSolBoard('easy'))") == 500,
       "the Solitaire boards still hear from all 500")
    ago = lua.eval("TapCatForever.LeaderboardAgo(_srv - 410 * 86400, _srv)")
    ck(ago == "13 months ago" and lua.eval("TapCatForever.LeaderboardAgo(_srv - 800 * 86400, _srv)") == "2 years ago"
       and lua.eval("TapCatForever.LeaderboardAgo(_srv - 20 * 86400, _srv)") == "20 days ago", "last seen long ago reads in months, then years: " + ago)

    # 2. an entry 400 days old: taken from a relay, kept at the next login, shown and passed on
    lua.execute(r'''
      local LT, b = TapCatForever.LeaderboardTest, TapCatForever.LeaderboardBoard(false)
      for k in pairs(b.e) do b.e[k] = nil end
      for k in pairs(b.rm) do b.rm[k] = nil; b.rmn[k] = nil end
      _deliver("TapCatFvr", "L1;Ancient-Forever;HUNTER;40;5000;10;3;1.9.2;" .. (_srv - 400 * 86400), "Relay-Forever")
      _deliver("TapCatFvr", "L1;Fresha-Forever;MAGE;10;100;1;0;1.9.3;" .. (_srv - 60), "Fresha-Forever")
      _deliver("TapCatFvr", "L1;Freshb-Forever;MAGE;10;100;1;0;1.9.3;" .. (_srv - 120), "Freshb-Forever")
      LT.reset(); _fire("PLAYER_LOGIN"); TapCatForever.LearnSelf("Kara")
      _r = { kept = _entry("ancient-forever") ~= nil, shown = false, relay = false, queued = false }
      for _, r in ipairs(TapCatForever:LeaderboardRows("taps")) do if r.n == "Ancient-Forever" then _r.shown = true end end
      -- (not in the hourly batches, which pick from the last 30 days as before; a newcomer's batch can pick it)
      _r.hourly = false
      for _, k in ipairs(LT.pickRelays(GetTime(), 1e12, true)) do if k == "ancient-forever" then _r.hourly = true end end
      for _, k in ipairs(LT.pickRelays(GetTime(), 1e12, false)) do if k == "ancient-forever" then _r.relay = true end end
      LT.relay(GetTime(), 1e12, false)
      for _, it in ipairs(LT.state().queue) do
        if it.text:find("^L1;Ancient%-Forever;") and it.text:find(";" .. (_srv - 400 * 86400) .. "$") then _r.queued = true end
      end
    ''')
    r = lua.eval("_r")
    ck(r.kept, "a summary 400 days old passed on by someone else is taken and kept")
    ck(r.shown, "it shows on the board")
    ck(r.relay and r.queued, "it is passed on to a newcomer, with its own time (the random older place)")
    ck(not r.hourly, "but not in the hourly batches, which still pick from the last 30 days (older clients refuse older)")

    # 3. a take-me-off 400 days old still keeps an old copy out, a newcomer still gets it, and only the player's own
    # summary brings them back
    lua.execute(r'''
      local LT, TCF = TapCatForever.LeaderboardTest, TapCatForever
      local b = TCF.LeaderboardBoard(false)
      _r = {}
      _r.rmOk = TCF.LeaderboardRemove(b, "gone-forever", _srv - 400 * 86400, _srv, "Gone-Forever")
      LT.reset(); _fire("PLAYER_LOGIN"); TCF.LearnSelf("Kara")
      b = TCF.LeaderboardBoard(false)
      _r.noteKept = b.rm["gone-forever"] == _srv - 400 * 86400
      _deliver("TapCatFvr", "L1;Gone-Forever;MAGE;30;900;4;1;1.9.2;" .. (_srv - 401 * 86400), "Relay-Forever")
      _r.oldCopy = _entry("gone-forever") == nil
      _r.oldMerge = select(2, TCF.LeaderboardMerge(b, { n = "Gone-Forever", c = "MAGE", l = 30, t = 900, a = 4, z = 1, v = "1.9.2", ts = _srv - 401 * 86400 }, _srv))
      _deliver("TapCatFvr", "L1;Gone-Forever;MAGE;30;900;4;1;1.9.2;" .. (_srv - 10), "Relay-Forever")
      _r.newCopy = _entry("gone-forever") == nil
      -- the note: not in the regular (hourly) relays at 400 days, but a newcomer can get it
      _r.hourly, _r.hello = false, false
      for _, k in ipairs(LT.pickRelays(GetTime(), 1e12, true)) do if k == "gone-forever" then _r.hourly = true end end
      for _, k in ipairs(LT.pickRelays(GetTime(), 1e12, false)) do if k == "gone-forever" then _r.hello = true end end
      -- they join again: their own summary brings them back and clears the note
      _deliver("TapCatFvr", "L1;Gone-Forever;MAGE;31;950;4;1;1.9.3;" .. _srv, "Gone-Forever")
      _r.back = _entry("gone-forever") ~= nil and b.rm["gone-forever"] == nil
    ''')
    r = lua.eval("_r")
    ck(r.rmOk and r.noteKept, "a take-me-off 400 days old is taken and kept at the next login")
    ck(r.oldCopy and r.oldMerge == "removed", "an older copy passed on later doesn't bring the player back (%s)" % r.oldMerge)
    ck(r.newCopy, "nor a newer one passed on by someone else")
    ck(not r.hourly and r.hello, "the old note goes to newcomers only, not in every regular relay")
    ck(r.back, "the player's own summary brings them back and clears the note")

    # 4. the cap: a full board drops the player seen longest ago, never the account's own characters; the notes
    # have their own cap and never push a player out
    lua.execute(r'''
      local TCF = TapCatForever
      local b, merge, t = TCF.LeaderboardBoard(false), TCF.LeaderboardMerge, _srv
      local MAXN = TCF.LB_MAX_ENTRIES
      for k in pairs(b.e) do b.e[k] = nil end
      for k in pairs(b.rm) do b.rm[k] = nil; b.rmn[k] = nil end
      -- the account's other character, seen longest ago of all; a player heard directly, seen next longest ago
      TCF.db.ui.lbShared = { ["karalt-forever"] = true }
      b.e["karalt-forever"] = _row("Karalt-Forever", t - 900 * 86400)
      b.e["direct-forever"] = _row("Direct-Forever", t - 800 * 86400, true)
      for i = 1, MAXN - 2 do local n = _nm("Cap", i); b.e[n:lower()] = _row(n, t - 1000 - i) end
      _r = {}
      _r.n0 = _boardCount()
      _r.add = merge(b, { n = "Newbie-Forever", c = "MAGE", l = 5, t = 1, a = 0, z = 0, v = "1.9.3", ts = t - 500 * 86400 }, t)
      _r.n1 = _boardCount()
      _r.alt = b.e["karalt-forever"] ~= nil
      _r.directGone = b.e["direct-forever"] == nil
      _r.newbie = b.e["newbie-forever"] ~= nil
      -- older than everyone but the account's own: not taken
      _r.older = select(2, merge(b, { n = "Olderst-Forever", c = "MAGE", l = 5, t = 1, a = 0, z = 0, v = "1.9.3", ts = t - 600 * 86400 }, t))
      -- a newer one pushes out the next seen longest ago (Newbie, 500 days)
      _r.add2 = merge(b, { n = "Newer-Forever", c = "MAGE", l = 5, t = 1, a = 0, z = 0, v = "1.9.3", ts = t }, t)
      _r.newbieGone = b.e["newbie-forever"] == nil and b.e["karalt-forever"] ~= nil and _boardCount() == MAXN
      -- a saved board over the cap (an edited save): the ones seen longest ago go at load, the account's own stays
      for i = 1, 50 do local n = _nm("Over", i); b.e[n:lower()] = _row(n, t - 700 * 86400 - i) end
      TCF.LeaderboardTest.prune(b, t)
      _r.pruned = _boardCount() == MAXN and b.e["karalt-forever"] ~= nil
      local over = 0
      for k in pairs(b.e) do if k:find("^over") then over = over + 1 end end
      _r.overLeft = over
      -- the notes: their own cap, the oldest note goes first, players untouched
      local MAXR = TCF.LB_MAX_REMOVED
      for i = 1, MAXR do local n = _nm("Note", i); b.rm[n:lower()] = t - 2000 - i; b.rmn[n:lower()] = n end
      local before = _boardCount()
      _r.rmNew = TCF.LeaderboardRemove(b, "latest-forever", t, t, "Latest-Forever")
      local rn = 0
      for _ in pairs(b.rm) do rn = rn + 1 end
      _r.rmN = rn
      _r.rmOldestGone = b.rm[_nm("Note", MAXR):lower()] == nil and b.rm["latest-forever"] == t
      _r.playersSame = _boardCount() == before
    ''')
    r = lua.eval("_r")
    ck(r.n0 == MAXN and r.add == "added" and r.n1 == MAXN, "a full board takes a new player: %s %s %s" % (r.n0, r.add, r.n1))
    ck(r.alt, "the account's own character stays, though seen longest ago")
    ck(r.directGone and r.newbie, "the player seen longest ago made room (heard directly or not)")
    ck(r.older == "full", "a player seen longer ago than everyone is not taken: %s" % r.older)
    ck(r.add2 == "added" and r.newbieGone, "the next one pushes out the next seen longest ago")
    ck(r.pruned and r.overLeft == 0, "an over-full save keeps the most recently seen, the account's own too (%s over left)" % r.overLeft)
    ck(r.rmNew and r.rmN == lua.eval("TapCatForever.LB_MAX_REMOVED") and r.rmOldestGone and r.playersSame,
       "the notes have their own cap: the oldest note goes, no player does (%s)" % r.rmN)

    # 5. your own row is never dropped: a full board of players seen after you still shows it; it is never in the
    # saved board, and a summary under your name from someone else is refused
    lua.execute(r'''
      local TCF = TapCatForever
      local b, t = TCF.LeaderboardBoard(false), _srv
      for k in pairs(b.e) do b.e[k] = nil end
      for k in pairs(b.rm) do b.rm[k] = nil; b.rmn[k] = nil end
      TCF.db.ui.lbShared = nil
      for i = 1, TCF.LB_MAX_ENTRIES do local n = _nm("Top", i); b.e[n:lower()] = _row(n, t + 500 - (i % 400)) end
      _deliver("TapCatFvr", "L1;Kara-Forever;MAGE;1;1;0;0;1.9.3;" .. (t + 550), "Relay-Forever")
      _r = { self = false, rows = 0, saved = b.e["kara-forever"] ~= nil }
      _r.refused = select(2, TCF.LeaderboardMerge(b, { n = "Kara-Forever", c = "MAGE", l = 1, t = 1, a = 0, z = 0, v = "1.9.3", ts = t + 560 }, t, "kara-forever"))
      local rows = TCF:LeaderboardRows("taps")
      _r.rows = #rows
      for _, row in ipairs(rows) do if row.self then _r.self = true end end
      _r.solSelf = false
      for _, row in ipairs((TCF:LeaderboardSolBoard("level"))) do if row.self then _r.solSelf = true end end
    ''')
    r = lua.eval("_r")
    ck(r.self and r.rows == MAXN + 1 and not r.saved, "your own row shows on a full board, and is never a saved row (%s rows)" % r.rows)
    ck(r.refused == "self", "a summary under your name from someone else is refused: %s" % r.refused)

    # 6. the board full of the biggest rows: the save size per player and how fast it draws
    lua.execute(r'''
      local b = TapCatForever.LeaderboardBoard(false)
      _r = { size = _svSize(b.e) }
    ''')
    size = lua.eval("_r.size")
    per = size / MAXN
    lua.execute("TapCatForever:ShowLeaderboard()")
    def tm(code, reps=4):
        f = lua.eval("function() " + code + " end")
        f()
        t0 = time.time()
        for _ in range(reps): f()
        return (time.time() - t0) / reps * 1000
    draw = tm("TapCatForever.window:Refresh()")
    rows = tm('TapCatForever:LeaderboardSection("prof", "gold")')
    sol = tm('TapCatForever:LeaderboardSolBoard("classic")')
    prune = tm("TapCatForever.LeaderboardTest.prune(TapCatForever.LeaderboardBoard(false), _srv)", 2)
    merge = tm('_mi = (_mi or 0) + 1; TapCatForever.LeaderboardMerge(TapCatForever.LeaderboardBoard(false), { n = _nm("Mrg", _mi), c = "MAGE", l = 5, t = 10, a = 1, z = 0, v = "1.9.3", ts = _srv + 590 }, _srv)', 20)
    ck(lua.eval("_boardCount()") == MAXN, "still full after the timing")
    ck(per < 1300, "a full row is about 1.1 KB in the save: %.0f bytes (%.2f MB for %d players)" % (per, size / 1e6, MAXN))
    # (generous bounds for a busy test machine; the numbers are printed)
    ck(draw < 400 and rows < 400 and sol < 400 and prune < 800 and merge < 20,
       "a full board draws fast: tab %.0f ms, a section %.0f ms, a Solitaire board %.0f ms, the load tidy %.0f ms, a new player %.1f ms" % (draw, rows, sol, prune, merge))

    # 7. a take-me-off still to send from long ago still goes out when that character logs in
    lua2 = client('TapCatForeverDB = { ui = { shareDev = false, lbRemove = { ["kara-forever"] = %d } } }' % (srv - 400 * DAY))
    ck(lua2.eval("TapCatForever.db.ui.lbRemove ~= nil and TapCatForever.db.ui.lbRemove['kara-forever'] ~= nil"), "a take-me-off 400 days old still waits to be sent")
    ck(lua2.eval("TapCatForever.LeaderboardRemovePending()") == True, "and the addon still means to send it")
    # 8. (1.9.3) a saved take-me-off for a character never played again keeps no other character on the channel:
    # only one that may be this character's (its name starting with the name the game gives us) does
    def optedOut(rm, name="Kara"):
        l = load_addon(login=False)
        l.execute(LB_CLIENT)
        l.execute('_charName = "%s"; _srv = %d; IsInGuild = function() return true end' % (name, srv))
        l.execute('TapCatForeverDB = { ui = { shareDev = false, lbRemove = { %s } } }' % rm)
        l.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
        return l
    l3 = optedOut('["oldalt-forever"] = %d' % (srv - 400 * DAY))
    ck(l3.eval("TapCatForever.LeaderboardRemovePending()") is False, "an old take-me-off of another character doesn't keep the channel")
    l4 = optedOut('["kara-forever"] = %d, ["oldalt-forever"] = %d' % (srv - 400 * DAY, srv - 400 * DAY))
    ck(l4.eval("TapCatForever.LeaderboardRemovePending()") is True, "one that may be ours does, until the name is known")
    l4.execute('TapCatForever.LearnSelf("Kara")')
    ck(l4.eval("TapCatForever.LeaderboardRemovePending()") is True, "and it is ours: it waits to be sent")
    l5 = optedOut('["ziggutrip-forever"] = %d' % (srv - 400 * DAY), name="Ziggu")
    ck(l5.eval("TapCatForever.LeaderboardRemovePending()") is True, "a two-word name: the first word the game gives is enough")
    l5.execute('TapCatForever.LearnSelf("Ziggu Other")')
    ck(l5.eval("TapCatForever.LeaderboardRemovePending()") is False, "once the name is known and it isn't ours, the channel can go")

    # 9. scrolling a full board moves the rows without ranking all of them again
    lua.execute(r'''
      local TCF = TapCatForever
      local calls, orig = 0, TCF.LeaderboardSection
      TCF.LeaderboardSection = function(...) calls = calls + 1; return orig(...) end
      local v = TCF.leaderboardView
      TCF.window.lbScroll = 0
      v:Refresh()
      _r = { first = calls }
      v.scripts.OnMouseWheel(v, -1)
      v.scripts.OnMouseWheel(v, -1)
      _r.wheel, _r.scroll = calls - _r.first, TCF.window.lbScroll
      _r.row1 = v.rows[1].entry and v.rows[1].entry.rank
      TCF.LeaderboardSection = orig
    ''')
    r = lua.eval("_r")
    ck(r.first >= 1 and r.wheel == 0 and r.scroll == 2 and r.row1 == 3,
       "the mouse wheel moves the rows of the ranked list without ranking again (%s, %s more, scroll %s, top row %s)" % (r.first, r.wheel, r.scroll, r.row1))
    print("leaderboard keeps everyone (no 30 days; %d players: %.0f bytes a full row, %.2f MB; tab %.0f ms, section %.0f ms, Solitaire %.0f ms, load tidy %.0f ms, new player %.1f ms): all checks passed"
          % (MAXN, per, size / 1e6, draw, rows, sol, prune, merge))

# 1.7.13 One-time Renown correction: a cat above 25,000 Renown (only the double-Renown bug could get
# there) is brought down to 25,000 the first time 1.7.13 loads it, with Trade Gold earned, Trade Gold
# and Renown points lowered to match, and one chat line. Cats at or below 25,000 are untouched, it never
# runs twice, and Renown grows past 25,000 normally afterwards.
def check(seed, load_addon):
    lua = load_addon()
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local cd = T.db.classData
      -- a Warlock cat from 1.7.11 with the bug's Renown (a new table: loaded for the first time)
      cd.WARLOCK = cd.WARLOCK or {}
      cd.WARLOCK.trade = { gold = 1e22, lifetime = 9.5e20, runEarned = 9e20, renown = 3078897, renownEver = 3078897, prestiges = 40,
        depth = { rp = 3000000, perks = {}, spec = {}, rep = {}, cds = {}, orders = {} }, ops = {}, famMoved = true }
      -- an honest Druid cat
      cd.DRUID = cd.DRUID or {}
      cd.DRUID.trade = { gold = 5e14, lifetime = 3e16, renown = 17000, renownEver = 17000, prestiges = 9, ops = {}, famMoved = true }
      T.renownFixNotes = {}
      local w = T:ProfState("WARLOCK")
      ck(w.renown == 25000 and w.renownEver == 25000, "Warlock brought down to 25,000: " .. tostring(w.renown))
      ck(w.lifetime == 25000 * 25000 * 1e8 and w.gold <= w.lifetime and w.runEarned <= w.lifetime, "its Trade Gold earned matches")
      ck(w.depth.rp == 25000, "its Renown points too: " .. tostring(w.depth.rp))
      ck(T:RenownOnReset() == 0 or T.db.class ~= "WARLOCK", "a sale doesn't hand it back")
      ck(w.renownFixedFrom == 3078897, "it remembers what it was")
      local d = T:ProfState("DRUID")
      ck(d.renown == 17000 and d.lifetime == 3e16 and d.gold == 5e14, "the honest Druid is untouched")
      ck(#T.renownFixNotes == 1 and T.renownFixNotes[1]:find("Warlock cat", 1, true) and T.renownFixNotes[1]:find("25,?000")
        and not T.renownFixNotes[1]:find("!", 1, true), "one plain chat line: " .. tostring(T.renownFixNotes[1]))
      -- never again: Renown above 25,000 earned afterwards stays
      w.renown = 30000
      local again = T:ProfState("WARLOCK")
      ck(again.renown == 30000, "it never runs twice")
      return table.concat(fails, "; ")
    ''')
    if r:
        raise AssertionError("renown fix: " + r)
    print("renown fix section (above 25,000 brought down once with Trade Gold and Renown points to match, honest cats untouched, one chat line, never twice): all checks passed")

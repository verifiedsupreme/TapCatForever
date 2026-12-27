# The Cat family (Referrals.lua, UI_Referrals.lua): invite your friends.
#   - naming who invited you: once per account, not yourself, not one of your own characters, not anyone below
#     you (no loops), a name with a space or without a realm, a typo changed while still waiting, locked once
#     confirmed
#   - confirming: the referred asks (F1) only while the one they named is in the group, the referrer agrees (F2),
#     both save it with the realm time; the referrer away at first (or installing later) confirms the next time
#     they group; a raid works too
#   - the one-time TapCoins: paid once to each, about 30 minutes of income, floor and cap; the card
#   - more XP together: only while a family member with the addon is in the group (a test party cat never counts)
#   - the Cat family bonus: level math, each invite's counts bounded, the cap, tap coins really grow by it
#   - relayed counts bounded, the tree's store bounded (no time-based expiry), spoofed messages rejected
#   - the Cat family view's rows, the banner (dismiss for the day), the Leaderboard tab's button
#   - older clients and the other modules ignore the new letters; saves are account-wide and survive a reload
#   - (review) loops through other characters (account ids), named each other, no answer, a second account farming
#     the one-time TapCoins (pay days, PAY_MAX, Reset all keeps the account), levels 2 and 3 only from the invite
#     itself and capped together, one sender can't fill or rewrite the tree, the hello tells strangers nothing
import sys

SER = r'''
function _ser(v)
  local t = type(v)
  if t == "string" then return string.format("%q", v) end
  if t == "number" or t == "boolean" then return tostring(v) end
  if t ~= "table" then return "nil" end
  local parts = {}
  for k, x in pairs(v) do
    local tk = type(k)
    if (tk == "string" or tk == "number") and type(x) ~= "function" then parts[#parts + 1] = "[" .. _ser(k) .. "]=" .. _ser(x) end
  end
  return "{" .. table.concat(parts, ",") .. "}"
end
function _dbString() local mt = getmetatable(TapCatForeverDB); setmetatable(TapCatForeverDB, nil); local s = _ser(TapCatForeverDB); setmetatable(TapCatForeverDB, mt); return s end
function _ref() return TapCatForever.RefData() end
function _click(b) local f = b:GetScript("OnClick"); f(b, "LeftButton") end
function _upTs() local r = _ref(); return r.up and (r.up.ts or 0) or -1 end
function _downTs(k) local r = _ref(); local e = r.down[k]; return e and e.ts or -1 end
function _grants() local n = 0; for _, m in ipairs(_notes) do if m:find("Cat family. You both get a bonus", 1, true) then n = n + 1 end end; return n end
'''


class World:
    """A few clients; the ones in `group` share a party (the game echoes to the sender too)."""
    def __init__(self, seed, load_addon):
        self.seed, self.load_addon = seed, load_addon
        self.srv = 1800000000
        self.clients = {}
        self.group = []
        self.chan = []          # opted-in clients that hear the hidden channel
        self.log = []
        self.realm = {}         # name -> realm (default Forever)

    def full(self, n): return n + "-" + self.realm.get(n, "Forever")

    def add(self, name, before=None, db=None, realm=None):
        if realm: self.realm[name] = realm
        H = sys.modules["__main__"]
        lua = self.load_addon(login=False)
        lua.execute(H.LB_CLIENT)
        lua.execute(SER)
        lua.execute("math.randomseed(%d)" % ((self.seed + sum(map(ord, name)) * 31) % 2147483647))
        lua.execute('_charName = %r; _srv = %d' % (name, self.srv))
        if realm: lua.execute('function GetNormalizedRealmName() return %r end; GetRealmName = GetNormalizedRealmName' % realm)
        if db: lua.execute("TapCatForeverDB = loadstring(%r)()" % ("return " + db))
        if before: lua.execute(before)
        lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
        lua.execute("TapCatForever.RefTest.reset()")
        self.clients[name] = lua
        return lua

    def set_group(self, names, raid=False):
        self.group = list(names)
        for n, lua in self.clients.items():
            if n in names:
                others = [o for o in names if o != n]
                unit = "raid" if raid else "party"
                mine = self.realm.get(n, "Forever")
                parts = ", ".join('%s%d = { %r, %s }' % (unit, i + 1, o, "nil" if self.realm.get(o, "Forever") == mine else repr(self.realm.get(o, "Forever"))) for i, o in enumerate(others))
                lua.execute("_group = { %s }; _raid = %s" % (parts, "true" if raid else "false"))
            else:
                lua.execute("_group = nil; _raid = false")
            lua.execute('_fire("GROUP_ROSTER_UPDATE")')
        # (Party.lua takes a cat off when it is missing from the roster twice, a few seconds apart)
        self.run(4)
        for lua in self.clients.values(): lua.execute('_fire("GROUP_ROSTER_UPDATE")')

    def run(self, seconds):
        for _ in range(seconds):
            self.srv += 1
            for n, lua in list(self.clients.items()):
                lua.globals()._tick(1, self.srv)
            for n, lua in list(self.clients.items()):
                out = lua.globals()._takeOut()
                for i in range(1, len(out) + 1):
                    p, msg, ch = out[i][1], out[i][2], out[i][3]
                    self.log.append((n, msg, ch))
                    if ch in ("PARTY", "RAID", "INSTANCE_CHAT"):
                        if n not in self.group: continue
                        for o in self.group:
                            if o in self.clients: self.clients[o].globals()._deliver(p, msg, self.full(n), ch, "")
                    elif ch == "CHANNEL":
                        for o in self.chan:
                            if o != n: self.clients[o].globals()._deliver(p, msg, n + "-Forever", "CHANNEL", "TapCatFvrShare")

    def sent(self, name, prefix):
        return [m for (n, m, ch) in self.log if n == name and m.startswith(prefix)]


def ck(c, m):
    if not c: raise AssertionError("referrals: " + m)


def check(seed, load_addon):
    rules(seed, load_addon)
    confirm(seed, load_addon)
    later(seed, load_addon)
    bonus(seed, load_addon)
    relays(seed, load_addon)
    spoof(seed, load_addon)
    views(seed, load_addon)
    saves(seed, load_addon)
    abuse(seed, load_addon)
    print("referrals section (Cat family: naming, confirming in a group, one-time TapCoins, XP together, bonus levels and cap, relays, spoofing, views, banner, saves, loops, farming, privacy, a full tree): all checks passed")


def rules(seed, load_addon):
    w = World(seed, load_addon)
    # an account with an alt (Altpaw) in its save
    A = w.add("Mittens", before="TapCatForeverDB = { chars = { ['Altpaw-Forever'] = { class = 'MAGE' } } }")
    set_ = lambda t: A.eval("(function() local ok, m = TapCatForever:RefSetInviter(%r); return tostring(ok) .. '|' .. tostring(m) end)()" % t)
    r = set_("Mittens"); ck(r.startswith("false|That's you"), "self accepted: " + r)
    r = set_("mittens-forever"); ck(r.startswith("false|That's you"), "self with realm accepted: " + r)
    r = set_("Altpaw"); ck(r.startswith("false|That's one of your own"), "alt accepted: " + r)
    r = set_("x1!"); ck(r.startswith("false|"), "bad name accepted: " + r)
    r = set_(""); ck(r.startswith("false|Type the name"), "empty accepted: " + r)
    # someone below you can't be the one who invited you (a confirmed invite of yours, and one further down)
    A.execute("""local r = _ref(); r.down['biscuit-forever'] = { n = 'Biscuit-Forever', ts = _srv - 50, acct = '00001111' }
      local s = TapCatForever.RefStore(true); s.l['crumb-forever'] = { r = 'Biscuit-Forever', n = 'Crumb-Forever', ts = _srv - 40 }""")
    r = set_("Biscuit"); ck(r.startswith("false|") and "below you" in r, "loop accepted: " + r)
    r = set_("Crumb"); ck(r.startswith("false|") and "below you" in r, "loop two down accepted: " + r)
    # a name with a space, typed in lower case with extra spaces and no realm
    r = set_("  sir   pounce "); ck(r.startswith("true|Saved"), "name with a space refused: " + r)
    ck(A.eval("_ref().up.n") == "Sir Pounce-Forever" and A.eval("_ref().up.k") == "sirpounce-forever", "name with a space saved as %r" % A.eval("_ref().up.n"))
    # a different realm stays
    r = set_("Whiskerton-Other Realm"); ck(r.startswith("true|"), "other realm refused: " + r)
    ck(A.eval("_ref().up.n") == "Whiskerton-OtherRealm", "other realm saved as %r" % A.eval("_ref().up.n"))
    # changing while waiting, locked once confirmed
    ck(A.eval("TapCatForever:RefClearInviter()") is True, "clear while waiting refused")
    ck(A.eval("_ref().up") is None, "cleared name still there")
    set_("Whiskerton")
    A.execute("_ref().up.ts = _srv")
    r = set_("Purrcival"); ck(r.startswith("false|") and "already" in r, "change after confirm accepted: " + r)
    ck(A.eval("TapCatForever:RefClearInviter()") is False, "clear after confirm accepted")
    ck(A.eval("_ref().up.n") == "Whiskerton-Forever", "confirmed inviter changed")
    print("referrals rules section: all checks passed")


def confirm(seed, load_addon):
    w = World(seed, load_addon)
    A = w.add("Newbie")                  # the referred
    B = w.add("Sir Pounce")              # the referrer, a name with a space
    C = w.add("Stranger")
    ck(A.eval("(TapCatForever:RefSetInviter('sir pounce'))") is True, "naming refused")
    # grouped with someone else: no ask
    w.set_group(["Newbie", "Stranger"]); w.run(60)
    ck(len(w.sent("Newbie", "F1;")) == 0, "asked while the one named isn't there")
    ck(A.eval("_upTs()") == 0, "confirmed without them")
    # the one named joins: asks, agrees, both save it once
    w.set_group(["Newbie", "Stranger", "Sir Pounce"]); w.run(60)
    ck(len(w.sent("Newbie", "F1;")) >= 1, "never asked")
    ck(w.sent("Newbie", "F1;")[0] == "F1;1;Sir Pounce-Forever;%s;%d" % (A.eval("_ref().acct"), A.eval("_ref().up.at")), "ask was %r" % w.sent("Newbie", "F1;")[0])
    f2 = w.sent("Sir Pounce", "F2;")
    ck(len(f2) >= 1 and f2[0].startswith("F2;1;Newbie-Forever;"), "agree was %r" % f2[:1])
    ts_a, ts_b = A.eval("_upTs()"), B.eval("_downTs('newbie-forever')")
    ck(ts_a > 0 and ts_b > 0 and abs(ts_a - ts_b) <= 2, "times %r %r" % (ts_a, ts_b))
    ck(A.eval("_ref().up.acct") == B.eval("_ref().acct"), "referrer's account id not saved")
    ck(B.eval("_ref().down['newbie-forever'].acct") == A.eval("_ref().acct"), "referred's account id not saved")
    ck(C.eval("next(_ref().down) == nil and _ref().up == nil"), "a stranger saved something")
    ga, gb = A.eval("_ref().up.paid"), B.eval("_ref().down['newbie-forever'].paid")
    floor_, cap = A.eval("TapCatForever.REF.GRANT_FLOOR"), A.eval("TapCatForever.REF.GRANT_CAP")
    ck(ga == floor_ and gb == floor_, "grants %r %r (no income measured: the floor)" % (ga, gb))
    ck(A.eval("_grants()") == 1 and B.eval("_grants()") == 1, "grant notices %r %r" % (A.eval("_grants()"), B.eval("_grants()")))
    ck(A.eval("#_ref().card") == 1 and B.eval("#_ref().card") == 1, "cards not queued")
    # first invite: the achievement
    ck(B.eval("TapCatForever:GetStat('ref:invites')") == 1, "invites stat")
    ck(B.eval("TapCatForever.db.achievements and TapCatForever.db.achievements.ref_first and true or false"), "First Invite not earned")
    # more time together (and the referrer asked again by a reloaded client): no second grant
    coinsA, coinsB = A.eval("TapCatForever.db.coins"), B.eval("TapCatForever.db.coins")
    w.run(400)
    A.execute("TapCatForever.RefTest.reset()")
    w.run(40)
    ck(A.eval("_grants()") == 1 and B.eval("_grants()") == 1, "granted twice")
    # the same account on another character asks again: the first stands, no new grant
    acct = A.eval("_ref().acct")
    A2 = w.add("Newbiealt", before="TapCatForeverDB = { ref = { acct = %r } }" % acct)
    A2.execute("TapCatForever:RefSetInviter('Sir Pounce')")
    w.set_group(["Newbiealt", "Sir Pounce"]); w.run(60)
    ck(B.eval("_grants()") == 1, "alt of the same account paid again")
    ck(B.eval("_ref().down['newbiealt-forever'] == nil"), "alt saved as a second invite")
    ck(A2.eval("_upTs()") > 0, "alt not confirmed by the answer")
    # family online: more XP only with family (a test party cat never counts)
    w.set_group(["Newbie", "Sir Pounce"]); w.run(30)
    ck(abs(A.eval("TapCatForever:RefXPMult()") - 1.1) < 1e-9, "referred XP mult %r" % A.eval("TapCatForever:RefXPMult()"))
    ck(abs(B.eval("TapCatForever:RefXPMult()") - 1.1) < 1e-9, "referrer XP mult %r" % B.eval("TapCatForever:RefXPMult()"))
    # the tap itself: XP with family is 1.1 times XP with a stranger (the party bonus the same)
    def tap_xp(lua):
        return lua.eval("(function() local T = TapCatForever; local cd = T:CD(); local x = cd.xp; T.PurrMult = function() return 1 end; T.FoodBuff = function() return 1 end; T:Tap(); return cd.xp - x end)()")
    xf = tap_xp(A)
    w.set_group(["Newbie", "Stranger"]); w.run(30)
    ck(A.eval("TapCatForever:RefXPMult()") == 1, "XP bonus with a stranger")
    xs = tap_xp(A)
    ck(xs > 0 and abs(xf / xs - 1.1) < 1e-6, "tap XP family %r stranger %r" % (xf, xs))
    w.set_group([]); w.run(5)
    ck(A.eval("TapCatForever:RefXPMult()") == 1, "XP bonus alone")
    A.execute("TapCatForever.db.ui.testMode = true; TapCatForever:PartyTestInject(2)") if A.eval("TapCatForever.PartyTestInject ~= nil") else None
    ck(A.eval("TapCatForever:RefXPMult()") == 1, "XP bonus from test party cats")
    # a raid works the same
    w2 = World(seed + 1, load_addon)
    R1, R2 = w2.add("Raidkid"), w2.add("Raidmom")
    R1.execute("TapCatForever:RefSetInviter('Raidmom')")
    w2.set_group(["Raidkid", "Raidmom", "Extra"], raid=True)
    w2.run(60)
    ck(R1.eval("_upTs()") > 0 and R2.eval("_downTs('raidkid-forever')") > 0, "raid confirm")
    ck(any(ch == "RAID" for (n, m, ch) in w2.log if m.startswith("F1;")), "raid ask not on RAID")
    print("referrals confirm section: all checks passed")


def later(seed, load_addon):
    w = World(seed + 2, load_addon)
    A = w.add("Earlycat")
    # names someone who hasn't installed yet; grouped with them, nobody answers
    A.execute("TapCatForever:RefSetInviter('Latecat')")
    w.set_group(["Earlycat", "Latecat"])   # (Latecat has no addon: not a client)
    w.run(90)
    ck(A.eval("_upTs()") == 0, "confirmed by nobody")
    ck(len(w.sent("Earlycat", "F1;")) == 0, "asked someone without the addon")
    # they install later (and their addon was offline the first time): the next group confirms
    B = w.add("Latecat")
    w.set_group([]); w.run(5)
    w.set_group(["Earlycat", "Latecat"]); w.run(60)
    ck(A.eval("_upTs()") > 0 and B.eval("_downTs('earlycat-forever')") > 0, "late install not confirmed")
    # named without a realm, the friend is on another realm: offered ("That's them"), never taken by itself; once
    # picked, confirmed and the realm saved
    D = w.add("Homecat")
    F = w.add("Farcat", realm="Otherrealm")
    D.execute("TapCatForever:RefSetInviter('farcat')")
    w.set_group(["Homecat", "Farcat"]); w.run(60)
    ck(D.eval("_upTs()") == 0 and len(w.sent("Homecat", "F1;")) == 0, "realm-less name on another realm taken without asking")
    ck(D.eval("TapCatForever.refCand") == "Farcat-Otherrealm", "candidate not offered: %r" % D.eval("TapCatForever.refCand"))
    D.execute("TapCatForever.db.ui.testMode = false; TapCatForever:ShowCatFamily(); for i = 1, 3 do _update(0.2) end")
    fvD = "TapCatForever.leaderboardView.family"
    ck(D.eval(fvD + ".pick:IsShown()") and "Farcat-Otherrealm" in D.eval(fvD + ".whoText:GetText()"), "That's them not shown")
    D.execute("_click(" + fvD + ".pick)")
    w.run(60)
    ck(D.eval("_upTs()") > 0, "picked realm-less name not confirmed")
    ck(D.eval("_ref().up.n") == "Farcat-Otherrealm" and D.eval("_ref().up.k") == "farcat-otherrealm", "realm not saved: %r" % D.eval("_ref().up.n"))
    ck(F.eval("_downTs('homecat-forever')") > 0, "referrer on another realm didn't save it")
    # named with the wrong realm: no match
    G = w.add("Wrongcat")
    G.execute("TapCatForever:RefSetInviter('Farcat-Elsewhere')")
    w.set_group(["Wrongcat", "Farcat"]); w.run(40)
    ck(G.eval("_upTs()") == 0 and len(w.sent("Wrongcat", "F1;")) == 0, "wrong realm matched")
    # income measured: the grant is about 30 minutes of it, capped
    C = w.add("Richcat")
    C.execute("""local T = TapCatForever; local r = _ref(); r.inc = { b = {}, cur = 0, mins = 0 }
      for i = 1, 6 do table.insert(r.inc.b, 3000) end""")    # 60 minutes, 18,000 TapCoins: 18,000 an hour
    ck(C.eval("TapCatForever:RefGrantAmount()") == 9000, "grant from income %r" % C.eval("TapCatForever:RefGrantAmount()"))
    C.execute("for i = 1, 6 do _ref().inc.b[i] = 20000 end")
    ck(C.eval("TapCatForever:RefGrantAmount()") == C.eval("TapCatForever.REF.GRANT_CAP"), "grant cap")
    # the meter: a minute adds at most INCOME_MINUTE_CAP
    C.execute("_ref().inc = nil; TapCatForever.db.coinsEarned = 1000; TapCatForever.RefMeterTick(); TapCatForever.db.coinsEarned = 1000000; TapCatForever.RefMeterTick()")
    ck(C.eval("_ref().inc.cur") == C.eval("TapCatForever.REF.INCOME_MINUTE_CAP"), "meter minute cap %r" % C.eval("_ref().inc.cur"))
    print("referrals later section: all checks passed")


def bonus(seed, load_addon):
    w = World(seed + 3, load_addon)
    A = w.add("Bossy")
    A.execute("""local r = _ref()
      r.down['aa-forever'] = { n = 'Aa-Forever', ts = _srv, c1 = 3, c2 = 5 }
      r.down['bb-forever'] = { n = 'Bb-Forever', ts = _srv, c1 = 1, c2 = 0 }
      r.down['cc-forever'] = { n = 'Cc-Forever', ts = 0 }     -- not confirmed: doesn't count
      TapCatForever:RefRefreshViews()""")
    c = A.eval("TapCatForever:RefCounts(true)")
    ck((c.d1, c.d2, c.d3) == (2, 4, 5), "counts %r" % ((c.d1, c.d2, c.d3),))
    ck(abs(c.bonus - (0.02 + 0.01 + 0.0025)) < 1e-9, "bonus %r" % c.bonus)
    # bounded per invite, and the cap
    A.execute("""local r = _ref(); r.down['aa-forever'].c1 = 5000; r.down['aa-forever'].c2 = 90000; TapCatForever:RefRefreshViews()""")
    c = A.eval("TapCatForever:RefCounts(true)")
    ck(c.d2 == 10 + 1 and c.d3 == 60, "bounded counts %r %r" % (c.d2, c.d3))
    ck(abs(c.deep - 0.03) < 1e-9 and c.deepCapped, "levels 2 and 3 together capped %r" % c.deep)
    ck(abs(c.bonus - 0.05) < 1e-9, "bonus with the deep cap %r" % c.bonus)
    ck(abs(A.eval("TapCatForever:RefCoinMult()") - 1.05) < 1e-9, "coin mult")
    # the tap's TapCoins grow by it
    def tap_coins(lua):
        return lua.eval("(function() local T = TapCatForever; local db = T.db; db.coinFrac = 0; T.lastTapCoinAt = nil; local f = db.coinFrac; local c = db.coins; T:Tap(); return (db.coins - c) + db.coinFrac - f end)()")
    with_b = tap_coins(A)
    A.execute("TapCatForever.RefCoinMult = function() return 1 end")
    without = tap_coins(A)
    ck(without > 0 and abs(with_b / without - 1.05) < 1e-6, "tap coins with %r without %r" % (with_b, without))
    # ten confirmed invites: the title; five: the achievement
    B = w.add("Matron")
    B.execute("""local r = _ref(); for i = 1, 10 do r.down['kid' .. i .. '-forever'] = { n = 'Kid' .. i .. '-Forever', ts = _srv } end
      TapCatForever:RefRefreshViews(); TapCatForever.RefCheckRewards(TapCatForever)""")
    ck(B.eval("TapCatForever:TitleEarned('Head of the Family')"), "title not earned")
    ck(abs(B.eval("TapCatForever:RefCounts(true).bonus") - 0.10) < 1e-9, "the whole cap")
    ck(B.eval("TapCatForever.db.achievements.ref_five and true or false"), "Five Invites not earned")
    cat = B.eval("(function() for _, g in ipairs(TapCatForever:TitleCatalog()) do if g.key == 'family' then return g.titles[1].title end end end)()")
    ck(cat == "Head of the Family", "title catalog %r" % cat)
    print("referrals bonus section: all checks passed")


def relays(seed, load_addon):
    w = World(seed + 4, load_addon)
    A = w.add("Relaya")
    B = w.add("Relayb")
    for lua in (A, B): lua.execute("_optIn(true)")
    w.chan = ["Relaya", "Relayb"]
    # B has a confirmed invite with counts; A hears the link and the counts on the channel
    B.execute("_ref().down['kitty-forever'] = { n = 'Kitty-Forever', ts = _srv - 100, acct = '0000aaaa' }; TapCatForever:RefRefreshViews()")
    B.execute("TapCatForever.RefTest.setRelayAt(0)")
    w.run(30)
    ck(A.eval("(function() local s = TapCatForever.RefStore(false); return s and s.l['kitty-forever'] and s.l['kitty-forever'].r end)()") == "Relayb-Forever", "link not relayed")
    ck(A.eval("(function() local s = TapCatForever.RefStore(false); return s and s.c['relayb-forever'] and s.c['relayb-forever'].a end)()") == 1, "counts not relayed")
    # A's own invite Kitty: B's counts heard through the tree make A's level 2 and 3
    deliver = lambda lua, msg, sender, ch="CHANNEL": lua.globals()._deliver("TapCatFvr", msg, sender, ch, "TapCatFvrShare")
    A.execute("_ref().down['bobcat-forever'] = { n = 'Bobcat-Forever', ts = _srv - 100 }; TapCatForever:RefRefreshViews()")
    deliver(A, "F6;Bobcat-Forever;9999;99999;%d" % w.srv, "Bobcat-Forever")
    c = A.eval("TapCatForever:RefCounts(true)")
    ck(c.d2 == 10 and c.d3 == 60, "relayed counts not bounded %r %r" % (c.d2, c.d3))
    # too long numbers: refused
    deliver(A, "F6;Tomcat-Forever;99999;1;%d" % w.srv, "Tomcat-Forever")
    ck(A.eval("TapCatForever.RefStore(false).c['tomcat-forever'] == nil"), "five digit count accepted")
    # a second-hand count never replaces one heard from the player
    deliver(A, "F6;Bobcat-Forever;0;0;%d" % (w.srv + 5), "Liar-Forever")
    ck(A.eval("TapCatForever.RefStore(false).c['bobcat-forever'].a") == 9999, "second-hand count replaced the player's own")
    # one sender adds at most SENDER_ADDS new links an hour
    A.execute("TapCatForever.RefTest.reset()")
    for i in range(45):
        deliver(A, "F5;Far%s-Forever;Away%s-Forever;%d" % (chr(97 + i % 26) + chr(97 + i // 26), chr(97 + i % 26) + chr(97 + i // 26), w.srv - 10), "Spammer-Forever")
    n = A.eval("(function() local n = 0; for k in pairs(TapCatForever.RefStore(false).l) do if k:find('^away') then n = n + 1 end end; return n end)()")
    ck(n == A.eval("TapCatForever.REF.SENDER_ADDS"), "adds from one sender %r" % n)
    # a named-not-confirmed link only from the referred
    deliver(A, "F5;Relaya-Forever;Fakekid-Forever;0", "Spammer2-Forever")
    ck(A.eval("TapCatForever.RefStore(false).l['fakekid-forever'] == nil"), "waiting claim from a third player")
    deliver(A, "F5;Relaya-Forever;Realkid-Forever;0", "Realkid-Forever")
    inv = A.eval("(function() for _, e in ipairs(TapCatForever:RefInvites()) do if e.k == 'realkid-forever' then return e.waiting end end end)()")
    ck(inv is True, "waiting invite not listed")
    ck(A.eval("TapCatForever:RefCounts(true).d1") == 1, "a waiting claim counted")
    # a full store makes room: the second-hand entry heard longest ago goes, never your own family's (the waiting
    # claim naming you stays), and news heard less directly than everything left is refused
    nlinks = "(function() local n = 0; for _ in pairs(TapCatForever.RefStore(false).l) do n = n + 1 end; return n end)()"
    A.execute("TapCatForever.REF.MAX_LINKS = " + nlinks)
    A.execute("TapCatForever.RefStore(false).l['awayaa-forever'].h = 5")     # heard longest ago
    full = A.eval("TapCatForever.REF.MAX_LINKS")
    A.execute("TapCatForever.RefTest.reset()")
    deliver(A, "F5;Xx-Forever;Yy-Forever;%d" % (w.srv - 5), "Other-Forever")
    ck(A.eval("TapCatForever.RefStore(false).l['yy-forever'] ~= nil") and A.eval(nlinks) == full, "second-hand link into a full store")
    ck(A.eval("TapCatForever.RefStore(false).l['awayaa-forever'] == nil"), "the one heard longest ago should make room")
    deliver(A, "F5;Zz-Forever;Direct-Forever;%d" % (w.srv - 5), "Direct-Forever")
    ck(A.eval("TapCatForever.RefStore(false).l['direct-forever'] ~= nil") and A.eval(nlinks) == full, "direct link in a full store (%r of %r)" % (A.eval(nlinks), full))
    ck(A.eval("TapCatForever.RefStore(false).l['realkid-forever'] ~= nil"), "the waiting claim naming you was dropped")
    # only direct news and your own family left: second-hand news is refused
    A.execute("for k, l in pairs(TapCatForever.RefStore(false).l) do if not l.d then l.d = 1 end end")
    deliver(A, "F5;Qa-Forever;Qb-Forever;%d" % (w.srv - 5), "Other2-Forever")
    ck(A.eval("TapCatForever.RefStore(false).l['qb-forever'] == nil") and A.eval(nlinks) == full, "second-hand news over direct news")
    # no time-based expiry: a year on, after relays, everything stays
    before = A.eval("(function() local n = 0; for _ in pairs(TapCatForever.RefStore(false).l) do n = n + 1 end; return n end)()")
    w.srv += 400 * 86400
    A.execute("TapCatForever.RefTest.setRelayAt(0)")
    w.run(60)
    after = A.eval("(function() local n = 0; for _ in pairs(TapCatForever.RefStore(false).l) do n = n + 1 end; return n end)()")
    ck(after >= before, "links dropped with time %r -> %r" % (before, after))
    # not opted in: the tree's messages are neither sent nor read
    A.execute("_optIn(false)")
    deliver(A, "F5;Qq-Forever;Optout-Forever;%d" % (w.srv - 5), "Optout-Forever")
    ck(A.eval("TapCatForever.RefStore(false).l['optout-forever'] == nil"), "read while opted out")
    w.log.clear(); A.execute("TapCatForever.RefTest.setRelayAt(0)"); w.run(30)
    ck(not w.sent("Relaya", "F5;") and not w.sent("Relaya", "F6;"), "sent while opted out")
    # the budget: at most SEND_BUDGET in SEND_WINDOW
    B.execute("for i = 1, 60 do _ref().down['k' .. i .. '-forever'] = { n = 'K' .. i .. '-Forever', ts = _srv - i } end")
    w.log.clear()
    for _ in range(12):
        B.execute("TapCatForever.RefTest.setRelayAt(0)"); w.run(25)
    nb = len(w.sent("Relayb", "F5;")) + len(w.sent("Relayb", "F6;"))
    ck(0 < nb <= B.eval("TapCatForever.REF.SEND_BUDGET"), "send budget %r" % nb)
    print("referrals relays section: all checks passed")


def spoof(seed, load_addon):
    w = World(seed + 5, load_addon)
    A = w.add("Kidcat")
    B = w.add("Momcat")
    E = w.add("Evilcat")
    A.execute("TapCatForever:RefSetInviter('Momcat')")
    w.set_group(["Kidcat", "Evilcat"])
    w.run(5)
    acct = "deadbeef"
    party = lambda lua, msg, sender, ch="PARTY": lua.globals()._deliver("TapCatFvr", msg, sender, ch, "")
    # an agree from someone who isn't the one named
    party(A, "F2;1;Kidcat-Forever;%d;%s" % (w.srv, acct), "Evilcat-Forever")
    ck(A.eval("_upTs()") == 0, "agree from the wrong player")
    # an agree naming someone else
    party(A, "F2;1;Othercat-Forever;%d;%s" % (w.srv, acct), "Momcat-Forever")
    ck(A.eval("_upTs()") == 0, "agree naming another player")
    # over a whisper or the channel: not group messages
    party(A, "F2;1;Kidcat-Forever;%d;%s" % (w.srv, acct), "Momcat-Forever", "WHISPER")
    A.globals()._deliver("TapCatFvr", "F2;1;Kidcat-Forever;%d;%s" % (w.srv, acct), "Momcat-Forever", "CHANNEL", "TapCatFvrShare")
    ck(A.eval("_upTs()") == 0, "agree over a whisper or the channel")
    # a future version, or broken fields
    for msg in ("F2;2;Kidcat-Forever;%d;%s" % (w.srv, acct), "F2;1;Kidcat-Forever;abc;%s" % acct, "F2;1;Kidcat-Forever;%d;xyz" % w.srv,
                "F2;1;Kidcat-Forever;%d;%s;extra" % (w.srv, acct), "F2;1;|cffKid-Forever;%d;%s" % (w.srv, acct)):
        party(A, msg, "Momcat-Forever")
    ck(A.eval("_upTs()") == 0, "broken agree accepted")
    # an ask naming someone else, or from a loop
    party(B, "F1;1;Othercat-Forever;%s" % acct, "Evilcat-Forever")
    ck(B.eval("next(_ref().down) == nil"), "ask naming another player saved")
    B.execute("TapCatForever:RefSetInviter('Evilcat'); _ref().up.ts = _srv")   # Evilcat invited Momcat
    party(B, "F1;1;Momcat-Forever;%s" % acct, "Evilcat-Forever")
    ck(B.eval("_ref().down['evilcat-forever'] == nil"), "the one who invited you saved as your invite")
    # a flood from one sender: only a few read
    for i in range(60): party(B, "F3;1;%s;1;1;;" % acct, "Floodcat-Forever")
    # a hello from a stranger changes nothing; a hello's counts too big are refused
    party(A, "F3;1;%s;99999;1;;" % acct, "Momcat-Forever")
    ck(A.eval("_ref().up.chain == nil"), "hello before confirming changed the inviter")
    # the right agree still works afterwards
    w.set_group(["Kidcat", "Momcat"]); w.run(60)
    ck(A.eval("_upTs()") > 0, "real agree refused after spoofs")
    # the other modules and older clients: the new letters change nothing there
    lb = A.eval("_boardKeys()")
    for msg in ("F1;1;Kidcat-Forever;%s" % acct, "F3;1;%s;1;1;;" % acct, "F4;1;Kidcat-Forever;loop", "F5;A-Forever;B-Forever;%d" % w.srv, "F6;A-Forever;1;1;%d" % w.srv, "F9;whatever;1"):
        for ch in ("PARTY", "CHANNEL", "GUILD"):
            A.globals()._deliver("TapCatFvr", msg, "Zed-Forever", ch, "TapCatFvrShare")
    ck(A.eval("_boardKeys()") == lb, "leaderboard changed by family messages")
    ck(A.eval("TapCatForever:PartyCount()") <= 1, "family message made a party member")
    print("referrals spoof section: all checks passed")


def views(seed, load_addon):
    lua = load_addon(login=False)
    lua.execute(sys.modules["__main__"].LB_CLIENT)
    lua.execute(SER)
    lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    lua.execute("TapCatForever.db.ui.testMode = true")
    lua.execute("TapCatForever:RefTestFamily()")
    lua.execute("TapCatForever:ShowCatFamily(); for i = 1, 5 do _update(0.2) end")
    ck(lua.eval("TapCatForever.window:IsShown() and TapCatForever.window.lbFamily == true"), "family view not open")
    fv = "TapCatForever.leaderboardView.family"
    ck(lua.eval(fv + ":IsShown()"), "family view hidden")
    texts = lua.eval("(function() local t = {}; for _, e in ipairs(%s.lines) do t[#t + 1] = e.text .. '|' .. (e.right or '') end; return table.concat(t, '\\n') end)()" % fv)
    for want in ("Your Cat family bonus", "Above you", "1. Whiskerton", "5. Sir Pounce", "Your invites (4 confirmed)", "Biscuit|confirmed", "Clementine|named you", "Further down"):
        ck(want in texts, "view lacks %r:\n%s" % (want, texts))
    ck("Whiskerton" in lua.eval(fv + ".whoText:GetText()"), "who invited you line")
    # it scrolls
    shown = lua.eval(fv + ".shown")
    total = lua.eval("#" + fv + ".lines")
    ck(shown < total, "nothing to scroll (%r of %r)" % (shown, total))
    lua.execute(fv + ":Scroll(-50)")
    ck(lua.eval(fv + ".scroll") > 0 and lua.eval(fv + ".scroll + " + fv + ".shown") == total, "scroll to the end")
    # compact window too
    lua.execute("TapCatForever.db.ui.winCompact = true; if TapCatForever.window.ApplyLayout then TapCatForever.window:ApplyLayout() end; for i = 1, 3 do _update(0.2) end")
    ck(lua.eval(fv + ":IsShown()"), "family view hidden in compact")
    # back to the board, then the board's button
    lua.execute("_click(" + fv + ".back)")
    ck(not lua.eval(fv + ":IsShown()"), "Back left the view open")
    lua.execute("_click(TapCatForever.leaderboardView.familyBtnJoin)")
    ck(lua.eval(fv + ":IsShown()"), "the opt-in panel's button")
    # the banner: once, in the Party Games strip above the arena (UI_Casino.lua cv.bannerSlot), put away for the day,
    # back the next day. The arena has none of its own (one banner only), and the Casino side doesn't show it.
    lua.execute("TapCatForever.window:SelectTab(TapCatForever.window.TAB_CASINO); TapCatForever.casinoView:SetView('deathroll'); for i = 1, 5 do _update(0.2) end")
    banners = lua.eval("#(TapCatForever.inviteBanners or {})")
    ck(banners >= 1, "no banner")
    b = "TapCatForever.casinoView.banner"
    slot = "TapCatForever.casinoView.bannerSlot"
    # two banners in all: the Casino's strip and Party expeditions; none in the arena
    ck(banners == 2 and lua.eval("(function() for _, x in ipairs(TapCatForever.inviteBanners) do if x == %s then return true end end end)()" % b),
       "banners: %r (the Casino strip and Party expeditions only)" % banners)
    ck(lua.eval(slot + ":IsShown()"), "the banner's strip not shown in Party Games")
    lua.execute("TapCatForever.casinoView:SetView('slots'); for i = 1, 3 do _update(0.2) end")
    ck(not lua.eval(slot + ":IsShown()"), "the banner's strip shown on the Casino side")
    lua.execute("TapCatForever.casinoView:SetView('rps'); for i = 1, 3 do _update(0.2) end")
    ck(lua.eval(slot + ":IsShown()"), "the banner's strip not shown with Rock paper scissors")
    ck(lua.eval(b + ".box:IsShown()") and "Invite your friends" in lua.eval(b + ".text:GetText()"), "banner hidden")
    lua.execute("_click(" + b + ".x)")
    ck(not lua.eval(b + ".box:IsShown()") and lua.eval("TapCatForever:RefBannerShown()") is False, "dismiss")
    lua.execute("_srv = _srv + 86400; " + b + ":Sync()")
    ck(lua.eval(b + ".box:IsShown()"), "banner not back the next day")
    lua.execute("TapCatForever.window.lbFamily = nil; _click(" + b + ".go); for i = 1, 3 do _update(0.2) end")
    ck(lua.eval("TapCatForever.window.tab == TapCatForever.window.TAB_LEADERBOARD and " + fv + ":IsShown()"), "banner button doesn't open Cat family")
    # the grant card waits for the window, then shows once
    lua.execute("TapCatForever.window:Hide(); _ref().card = { { kind = 'down', n = 'Biscuit-Forever', coins = 1234 } }; for i = 1, 3 do _update(0.6) end")
    ck(not (lua.eval("TapCatForever.familyCard ~= nil") and lua.eval("TapCatForever.familyCard:IsShown()")), "card over a closed window")
    lua.execute("TapCatForever.window:Show(); if TapCatForever.welcome then TapCatForever.welcome:Hide() end; for i = 1, 3 do _update(0.6) end")
    ck(lua.eval("TapCatForever.familyCard and TapCatForever.familyCard:IsShown()"), "card not shown")
    ck(str(lua.eval("TapCatForever.Commas(1234)")) in str(lua.eval("TapCatForever.familyCard.rows[1].text:GetText()")), "card amount %r" % lua.eval("TapCatForever.familyCard.rows[1].text:GetText()"))
    lua.execute("_click(TapCatForever.familyCard.ok); for i = 1, 3 do _update(0.6) end")
    ck(not lua.eval("TapCatForever.familyCard:IsShown()") and lua.eval("#_ref().card") == 0, "card OK")
    # the tooltip line for the bonus
    ck(lua.eval("TapCatForever.RefPct(0.051)") == "5.1%" and lua.eval("TapCatForever.RefPct(0.1)") == "10%", "pct text")
    # no exclamation marks or em dashes in what the player reads
    src = open("UI_Referrals.lua", encoding="utf-8").read() + open("Referrals.lua", encoding="utf-8").read()
    import re
    for s in re.findall(r'"([^"\n]*)"', src):
        ck("!" not in s, "exclamation mark in %r" % s)
        ck("\u2014" not in s, "em dash in %r" % s)
        low = s.lower()
        ck("pyramid" not in low and "scheme" not in low, "forbidden word in %r" % s)
    print("referrals views section: all checks passed")


def saves(seed, load_addon):
    w = World(seed + 6, load_addon)
    A = w.add("Savecat")
    A.execute("TapCatForever:RefSetInviter('Whiskerton'); _ref().up.ts = _srv; _ref().down['kit-forever'] = { n = 'Kit-Forever', ts = _srv }")
    A.execute("TapCatForever.RefStore(true).l['kit-forever'] = { r = 'Savecat-Forever', n = 'Kit-Forever', ts = _srv, d = true }")
    ck(A.eval("rawget(TapCatForeverDB, 'ref') ~= nil and rawget(TapCatForeverDB, 'catFamily') ~= nil"), "not saved account-wide")
    pc = A.eval("(function() for _, k in ipairs(TapCatForever.PER_CHARACTER or {}) do if k == 'ref' then return true end end; for k in pairs(TapCatForever.PER_CHARACTER or {}) do if k == 'ref' then return true end end; return false end)()")
    ck(not pc, "ref is per character")
    db = A.eval("_dbString()")
    acct = A.eval("_ref().acct")
    # another character of the account, after a reload: the same family
    A2 = w.add("Othersave", db=db)
    ck(A2.eval("_ref().acct") == acct, "account id changed on reload")
    ck(A2.eval("_upTs()") > 0 and A2.eval("_downTs('kit-forever')") > 0, "family lost on reload")
    ck(A2.eval("TapCatForever.RefStore(false).l['kit-forever'] ~= nil"), "tree lost on reload")
    ck(A2.eval("TapCatForever:RefCounts(true).d1") == 1, "counts after reload")
    # a broken save is repaired
    A3 = w.add("Brokensave", before="TapCatForeverDB = { ref = { acct = 5, up = 'x', down = 7, card = 'y' } }")
    ck(A3.eval("type(_ref().acct) == 'string' and _ref().up == nil and type(_ref().down) == 'table'"), "broken save not repaired")
    print("referrals saves section: all checks passed")


def nd(lua):
    return lua.eval("(function() local n = 0; for k, e in pairs(_ref().down) do if (e.ts or 0) > 0 then n = n + 1 end end; return n end)()")


def abuse(seed, load_addon):
    deliver = lambda lua, msg, sender, ch="CHANNEL": lua.globals()._deliver("TapCatFvr", msg, sender, ch, "TapCatFvrShare")
    # 1. a loop through other characters: Aone was invited by Bone; Btwo (Bone's account) names Atwo (Aone's account)
    w = World(seed + 10, load_addon)
    A1, B1 = w.add("Aone"), w.add("Bone")
    A1.execute("TapCatForever:RefSetInviter('Bone')")
    w.set_group(["Aone", "Bone"]); w.run(60)
    ck(A1.eval("_upTs()") > 0, "first invite not confirmed")
    dbA, dbB = A1.eval("_dbString()"), B1.eval("_dbString()")
    del w.clients["Aone"]; del w.clients["Bone"]
    A2, B2 = w.add("Atwo", db=dbA), w.add("Btwo", db=dbB)
    ck(B2.eval("(TapCatForever:RefSetInviter('Atwo'))") is True, "naming refused by name (it can't know the alt yet)")
    w.set_group(["Atwo", "Btwo"]); w.run(90)
    ck(B2.eval("_upTs()") == 0 and nd(A2) == 0 and A2.eval("_grants()") == 0 and B2.eval("_grants()") == 0, "loop through alts confirmed")
    ck(B2.eval("_ref().up.why") == "loop", "the refusal not told: %r" % B2.eval("_ref().up.why"))
    # (and the family still knows each other's other characters: more XP together)
    ck(abs(A2.eval("TapCatForever:RefXPMult()") - 1.1) < 1e-9 and abs(B2.eval("TapCatForever:RefXPMult()") - 1.1) < 1e-9, "alts not family")
    # a loop two levels down: Top invited Mid, Mid invited Low; Top names Low's other character
    w = World(seed + 11, load_addon)
    T, M, L = w.add("Topcat"), w.add("Midcat"), w.add("Lowcat")
    M.execute("TapCatForever:RefSetInviter('Topcat')"); w.set_group(["Topcat", "Midcat"]); w.run(60)
    L.execute("TapCatForever:RefSetInviter('Midcat')"); w.set_group(["Midcat", "Lowcat"]); w.run(60)
    ck(M.eval("_upTs()") > 0 and L.eval("_upTs()") > 0, "chain not confirmed")
    ck(L.eval("#(_ref().up.ctoks or {})") == 1, "the account above not passed down")
    dbL = L.eval("_dbString()"); del w.clients["Lowcat"]
    L2 = w.add("Lowalt", db=dbL)
    T.execute("TapCatForever:RefSetInviter('Lowalt')")
    w.set_group(["Topcat", "Lowalt"]); w.run(60)
    ck(T.eval("_upTs()") == 0 and nd(L2) == 0 and T.eval("_ref().up.why") == "loop", "loop two levels down confirmed")

    # 2. named each other: the one who named first is the invite
    w = World(seed + 12, load_addon)
    P, Q = w.add("Pawla"), w.add("Quill")
    P.execute("TapCatForever:RefSetInviter('Quill')")
    w.srv += 30
    Q.execute("_srv = %d; TapCatForever:RefSetInviter('Pawla')" % w.srv)
    w.set_group(["Pawla", "Quill"]); w.run(90)
    ck(P.eval("_upTs()") > 0 and P.eval("_ref().up.k") == "quill-forever", "the first to name isn't the invite")
    ck(Q.eval("_ref().up") is None and Q.eval("_downTs('pawla-forever')") > 0, "the second didn't become the one who invited")
    ck(any("named each other" in m for m in Q.eval("(function() local t = {}; for _, m in ipairs(_notes) do t[#t + 1] = m end; return table.concat(t, '\\n') end)()").split("\n")), "no notice for naming each other")
    # no answer (an older TapCat): the view says so
    R1, R2 = w.add("Askcat"), w.add("Oldcat")
    R2.execute("_deliver = function() end")
    R1.execute("TapCatForever:RefSetInviter('Oldcat')")
    w.set_group(["Askcat", "Oldcat"]); w.run(150)
    ck(R1.eval("TapCatForever.refNoAnswer") is True, "no answer not noticed")
    R1.execute("TapCatForever:ShowCatFamily(); for i = 1, 3 do _update(0.2) end")
    ck("newest TapCat" in R1.eval("TapCatForever.leaderboardView.family.whoNote:GetText()"), "no answer hint: %r" % R1.eval("TapCatForever.leaderboardView.family.whoNote:GetText()"))

    # 3. a second account farming the one who invited: new accounts (fresh saves) pay PAY_PER_DAY a day
    w = World(seed + 13, load_addon)
    F = w.add("Farmer")
    per = F.eval("TapCatForever.REF.PAY_PER_DAY")
    for i in range(per + 2):
        n = "Fake" + "abcdefgh"[i]
        X = w.add(n)
        X.execute("TapCatForever:RefSetInviter('Farmer')")
        w.set_group(["Farmer", n]); w.run(40)
        del w.clients[n]
    c = F.eval("TapCatForever:RefCounts(true)")
    ck(F.eval("_grants()") == per and c.d1 == per and c.all == per + 2 and c.soon == 2, "pay day: grants %r d1 %r all %r soon %r" % (F.eval("_grants()"), c.d1, c.all, c.soon))
    inv = F.eval("(function() local n = 0; for _, e in ipairs(TapCatForever:RefInvites()) do if e.later == 1 then n = n + 1 end end; return n end)()")
    ck(inv == 2, "invites counting tomorrow %r" % inv)
    w.srv += 86400; w.set_group([]); w.run(70)
    c = F.eval("TapCatForever:RefCounts(true)")
    ck(F.eval("_grants()") == per + 2 and c.d1 == per + 2, "the next day: grants %r d1 %r" % (F.eval("_grants()"), c.d1))
    # PAY_MAX: no more TapCoins after it, still family
    F.execute("TapCatForever.REF.PAY_MAX = %d" % (per + 2))
    w.srv += 86400
    X = w.add("Fakez"); X.execute("TapCatForever:RefSetInviter('Farmer')")
    w.set_group(["Farmer", "Fakez"]); w.run(40)
    ck(F.eval("_grants()") == per + 2 and F.eval("_ref().down['fakez-forever'].paid") == 0 and X.eval("_upTs()") > 0, "PAY_MAX")
    # Reset all progress keeps the account id and the family: the same account asking again is answered, not paid
    acct = X.eval("_ref().acct")
    X.execute("ReloadUI = function() end; TapCatForever:ResetProgress('all')")
    dbX = X.eval("_dbString()"); del w.clients["Fakez"]
    X2 = w.add("Fakezalt", db=dbX)
    ck(X2.eval("_ref().acct") == acct and X2.eval("_upTs()") > 0, "Reset all lost the Cat family")
    ck(X2.eval("(TapCatForever:RefSetInviter('Farmer'))") is False, "named again after Reset all")

    # 4. levels 2 and 3: a stranger's counts never count; the invite's own are capped
    w = World(seed + 14, load_addon)
    H, K = w.add("Honest"), w.add("Kid")
    K.execute("TapCatForever:RefSetInviter('Honest')"); w.set_group(["Honest", "Kid"]); w.run(60)
    w.set_group([]); w.run(5)
    H.execute("_optIn(true)")
    b0 = H.eval("TapCatForever:RefCounts(true).bonus")
    deliver(H, "F6;Kid-Forever;40;400;%d" % w.srv, "Stranger-Forever")
    for i in range(40):
        deliver(H, "F5;Kid-Forever;Fk%s-Forever;%d" % ("abcdefghijklmnopqrstuvwxyz"[i % 26] + "abcdefghijklmnopqrstuvwxyz"[i // 26], w.srv - 5), "Kid%s-Forever" % "abcdefghijklmnopqrstuvwxyz"[i % 26])
    ck(abs(H.eval("TapCatForever:RefCounts(true).bonus") - b0) < 1e-12, "passed-on counts or links raised the bonus %r -> %r" % (b0, H.eval("TapCatForever:RefCounts(true).bonus")))
    deliver(H, "F6;Kid-Forever;40;400;%d" % (w.srv + 1), "Kid-Forever")
    c = H.eval("TapCatForever:RefCounts(true)")
    ck(c.d2 == 10 and c.d3 == 60 and abs(c.bonus - (0.01 + 0.03)) < 1e-9, "the invite's own counts: %r %r %r" % (c.d2, c.d3, c.bonus))

    # 5. one sender can't fill the tree: the referrer's own links and counts count toward its adds
    V = w.add("Victim"); V.execute("_optIn(true)")
    i = 0
    for hour in range(2):
        for win in range(6):
            for j in range(30):
                i += 1
                nm = "Fake" + "".join(chr(97 + (i // 26 ** k) % 26) for k in range(3))
                deliver(V, "F5;Griefer-Forever;%s-Forever;%d" % (nm.capitalize(), w.srv), "Griefer-Forever")
                deliver(V, "F6;%s-Forever;9;9;%d" % ("Cnt" + nm[4:], w.srv), "Griefer-Forever")
            V.globals()._tick(601, w.srv); w.srv += 601
    nl = V.eval("(function() local n = 0; for _ in pairs(TapCatForever.RefStore(true).l) do n = n + 1 end; return n end)()")
    nc = V.eval("(function() local n = 0; for _ in pairs(TapCatForever.RefStore(true).c) do n = n + 1 end; return n end)()")
    adds = V.eval("TapCatForever.REF.SENDER_ADDS")
    ck(nl + nc <= 2 * adds + 2, "one sender in 2 hours: %r links %r counts" % (nl, nc))
    # 6. a link heard from the referred can't be rewritten: not by a made-up early time, not by a claimed referrer
    deliver(V, "F5;Realmom-Forever;Realkid-Forever;%d" % (w.srv - 100), "Realkid-Forever")
    deliver(V, "F5;Liar-Forever;Realkid-Forever;1", "Liar-Forever")
    deliver(V, "F5;Liar-Forever;Realkid-Forever;%d" % (w.srv - 5000), "Liar-Forever")
    deliver(V, "F5;Liar-Forever;Realkid-Forever;%d" % (w.srv - 5000), "Other-Forever")
    ck(V.eval("TapCatForever.RefStore(true).l['realkid-forever'].r") == "Realmom-Forever", "link rewritten to %r" % V.eval("TapCatForever.RefStore(true).l['realkid-forever'].r"))
    deliver(V, "F6;Early-Forever;1;1;1", "Early-Forever")
    ck(V.eval("TapCatForever.RefStore(true).c['early-forever'] == nil"), "a count from before Cat family")

    # 7. speed with a full tree: counting doesn't walk the tree, and passed-on news keeps the counts
    V.execute("""local s = TapCatForever.RefStore(true)
      for i = 1, 2000 do local n = 'Zz' .. string.char(97 + i % 26) .. string.char(97 + math.floor(i / 26) % 26) .. string.char(97 + math.floor(i / 676) % 26)
        s.l[n:lower() .. '-forever'] = { r = 'Par' .. string.char(97 + i % 26) .. '-Forever', n = n .. '-Forever', ts = _srv - 50 } end
      local r = _ref(); for i = 1, 30 do r.down['par' .. i .. '-forever'] = { n = 'Par' .. i .. '-Forever', ts = _srv - 50, acct = string.format('%08x', i) } end
      TapCatForever.RefTest.reset()""")
    import time as _t
    t0 = _t.time(); V.execute("for i = 1, 50 do TapCatForever:RefCountsNow() end"); ms = (_t.time() - t0) * 1000 / 50
    ck(ms < 3, "counting took %.2f ms" % ms)
    V.execute("TapCatForever:RefInvites()")
    t0 = _t.time(); V.execute("for i = 1, 50 do TapCatForever:RefInvites() end"); ms2 = (_t.time() - t0) * 1000 / 50
    ck(ms2 < 3, "the invites list took %.2f ms" % ms2)
    V.execute("_c1 = TapCatForever:RefCounts()")
    deliver(V, "F6;Newone-Forever;1;1;%d" % w.srv, "Other3-Forever")
    ck(V.eval("_c1 == TapCatForever:RefCounts()"), "passed-on news made the next tap count again")
    # the session's logs are tidied
    V.execute("TapCatForever.RefTest.tidy(GetTime() + 1e6)")
    ck(V.eval("next(TapCatForever.RefTest.state().readLog) == nil and next(TapCatForever.RefTest.state().addLog) == nil and next(TapCatForever.RefTest.state().heard) == nil"), "logs not tidied")

    # 8. privacy: with only a stranger in the group (no opt-in) the hello is just a tok: no account id, no names
    w = World(seed + 15, load_addon)
    Mo, Ch, St = w.add("Mom"), w.add("Child"), w.add("Outsider")
    Ch.execute("TapCatForever:RefSetInviter('Mom')"); w.set_group(["Mom", "Child"]); w.run(60)
    acct = Ch.eval("_ref().acct")
    w.log.clear()
    w.set_group(["Child", "Outsider"]); w.run(400)
    hellos = w.sent("Child", "F3;")
    ck(hellos and all(h.endswith(";;;;") and acct not in h and "Mom" not in h for h in hellos), "hello to a stranger: %r" % hellos[:2])
    # with family in the group: the full hello
    w.log.clear(); w.set_group(["Child", "Mom"]); w.run(400)
    ck(any("Mom-Forever" in h for h in w.sent("Child", "F3;")) and not any(acct in h for h in w.sent("Child", "F3;")), "family hello %r" % w.sent("Child", "F3;")[:2])
    print("referrals abuse section: all checks passed")

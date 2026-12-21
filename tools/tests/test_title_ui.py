# 1.9.2 the title line and titles on other players' cats. The developer: "i hate how big the "change" button is
# next to title. also title needs to show when you inspect other cats".
# - The window's title line: 1.9.1's 60 px Change button is a 14 px gold pencil (Art/ui_edit, drawn by
#   tools/make_title_edit_art.py, a power-of-two square) 5 px after the title, dimmed until the mouse is over it,
#   its click area 3 px larger all round, with the same tooltip and click; the title itself still opens the
#   picker. A long title steps down to the small font only when it would not fit at the normal size. Every
#   title in the game, at level 9 and 60, fits the 292 px column with the pencil after it, in the full window
#   and the compact character view (laid out as the game does: test_cat_clip.py's GEOM); the narrow window
#   folds the column away with the pencil in it.
# - Titles on other players' cats. The title travels as k= in the party message (1.8.0), but only while it fits
#   240 bytes, after the look: a dressed cat (long cosmetic ids) left no room, so it never went out, and a U1
#   without k= wiped the title a friend had. Now an H1 or U1 sent without k= is followed at once by a small
#   "K1;k=<title>,z=<tag>" (older versions read only H1 and U1); a K1 from a cat we know sets its title, our own
#   echo and anyone else's are ignored, odd ones too; a U1 without k= keeps the title; every title in the game
#   keeps its spelling over the wire (spaces, apostrophes, the hyphen, digits); a new title goes out within
#   12 s (like a new look) and nothing goes out while nothing changed.
# - Every view of another player's cat shows their title, or their level title when none came (a version
#   before 1.8.0): the party row's tooltip, the profile (updated while it is open) and the death roll and rock
#   paper scissors arena (a grey title under each cat's name, yours too, none for the house).
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

HEAD = r'''
  local T = TapCatForever
  local db = T.db
  local G = _geom
  local fails = {}
  local function ck(c, m) if not c and #fails < 40 then fails[#fails + 1] = m end end
  local function clean(s, what)
    s = tostring(s or "")
    ck(not s:find("!", 1, true), what .. ": no exclamation marks: " .. s)
    ck(not s:find("\226\128\148", 1, true), what .. ": no em dashes: " .. s)
    ck(not s:lower():find("test mode", 1, true), what .. ": never mentions test mode: " .. s)
  end
  local function tipOf(o)
    local lines = {}
    local add, show = GameTooltip.AddLine, GameTooltip.Show
    GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
    GameTooltip.Show = function() end
    o.scripts.OnEnter(o)
    GameTooltip.AddLine, GameTooltip.Show = add, show
    return table.concat(lines, " | ")
  end
'''
TAIL = r'''
  return table.concat(fails, "\n")'''

# recorders the mock lacks: alpha and the click area's insets
REC = r'''
local cf = CreateFrame
CreateFrame = function(...)
  local f = cf(...)
  f.SetAlpha = function(s, a) s.alpha = a end
  f.SetHitRectInsets = function(s, l, r, t, b) s.hit = { l, r, t, b } end
  local ct = f.CreateTexture
  f.CreateTexture = function(s, ...)
    local t = ct(s, ...)
    t.SetAlpha = function(x, a) x.alpha = a end
    return t
  end
  return f
end
'''

PENCIL = r'''
  T:SetClass("MAGE")
  T:ToggleWindow()
  local win = T.window
  win:SetCompact(false); win:SetPaneShown(true)
  win:Refresh()
  local pen, tb = win.titleChange, win.titleButton
  local lvl = tb.gPts[1][2]
  -- the game measures the text; here it is measured the way the layout below works it out
  lvl.GetStringWidth = function(s) return (G.textSize(s)) end
  local left = win.parts.left
  ck(pen and pen.gKind == "Button" and pen.text == nil, "the pencil is a button with no text (no Change button)")
  ck(pen.gW == 14 and pen.gH == 14, "the pencil is 14 px: " .. tostring(pen.gW) .. " x " .. tostring(pen.gH))
  local a = pen.gPts[1]
  ck(#pen.gPts == 1 and a[1] == "LEFT" and a[2] == lvl and a[3] == "RIGHT" and a[4] == 5 and a[5] == 0, "5 px after the title")
  ck(pen.icon and pen.icon.tex == T.ART_PATH .. "ui_edit", "its picture: " .. tostring(pen.icon and pen.icon.tex))
  ck(pen.hit and pen.hit[1] == -3 and pen.hit[2] == -3 and pen.hit[3] == -3 and pen.hit[4] == -3, "its click area is 3 px larger all round")
  ck(pen.icon.alpha and pen.icon.alpha < 1 and pen.icon.alpha >= 0.6, "dimmed until the mouse is over it: " .. tostring(pen.icon.alpha))
  local tip = tipOf(pen)
  ck(pen.icon.alpha == 1, "full colour under the mouse")
  ck(tip:find("Your cat's title", 1, true) and tip:find("Click to choose the title", 1, true), "its tooltip: " .. tip)
  clean(tip, "the pencil's tooltip")
  ck(tipOf(tb) == tip, "the title itself has the same tooltip")
  pen.scripts.OnLeave(pen)
  ck(pen.icon.alpha < 1, "dimmed again after")
  pen.scripts.OnClick(pen)
  ck(win.titlePicker and win.titlePicker:IsShown(), "the pencil opens the picker")
  win.titlePicker:Hide()
  tb.scripts.OnClick(tb)
  ck(win.titlePicker:IsShown(), "and the title itself does too")
  win.titlePicker:Hide()

  -- every title, at level 9 and level 60, in the full window and the compact character view
  local list = {}
  for _, gr in ipairs(T:TitleCatalog()) do for _, e in ipairs(gr.titles) do list[#list + 1] = e.title end end
  local real = T.GetTitle
  local cur
  T.GetTitle = function(self, level) if level or not cur then return real(self, level) end return cur end
  local cd = T:CD()
  local lv0 = cd.level
  local xp
  for _, o in ipairs(G.all) do if o.gKind == "StatusBar" and o.gParent == left and o.gW == 292 then xp = o end end
  ck(xp, "the XP bar under the title")
  local nSmall, nAll, widest = 0, 0, ""
  for _, mode in ipairs({ "full", "compact" }) do
    win:SetCompact(mode == "compact")
    if mode == "compact" then win:ShowCharacterView(true) end
    ck(left.shown ~= false, mode .. ": the character column shows")
    for _, level in ipairs({ 9, 60 }) do
      cd.level = level
      for _, t in ipairs(list) do
        cur = t
        win:RefreshLight()
        local memo = {}
        local ll, lb, lr, lt = G.rect(lvl, memo)
        local pl, pb, pr, pt = G.rect(pen, memo)
        local cl, _, cr = G.rect(left, memo)
        local k = G.rect and (cr - cl) / (left.gW or 1) or 1
        local what = string.format("%s, level %d, %q", mode, level, t)
        ck(ll and pl, what .. ": placed")
        if ll and pl then
          local colRight = ll + 292 * k   -- the column: from the title's left edge, 292 px
          ck(pl >= lr + 4 * k and pr <= colRight + 0.5, string.format("%s: the pencil (%.0f to %.0f) after the title (to %.0f), inside the column (to %.0f)", what, pl, pr, lr, colRight))
          ck(lvl.text:find(t, 1, true), what .. ": the line shows it")
          local xl, xb, xr, xt = G.rect(xp, memo)
          ck(xt and pb >= xt, what .. ": the pencil stays above the XP bar")
          -- the small font only when the normal one would not fit
          local w12 = #("Level " .. level .. "  " .. t) * 12 * 0.55
          ck((lvl.gFont == "GameFontHighlightSmall") == (w12 > 273), string.format("%s: the small font only when needed (%s, %.0f px at the normal size)", what, tostring(lvl.gFont), w12))
          nAll = nAll + 1
          if lvl.gFont == "GameFontHighlightSmall" then nSmall = nSmall + 1 end
          if #t > #widest then widest = t end
        end
      end
    end
    if mode == "compact" then win:ShowCharacterView(false) end
  end
  win:SetCompact(false)
  -- a made-up title far longer than any in the game still fits, in the small font
  cd.level = 60
  cur = string.rep("Wonderful ", 3) .. "Old Cat"
  win:RefreshLight()
  local memo = {}
  local ll = G.rect(lvl, memo)
  local _, _, pr = G.rect(pen, memo)
  ck(lvl.gFont == "GameFontHighlightSmall" and pr <= ll + 292 + 0.5, "a 37-letter title steps down and still fits: " .. tostring(pr and pr - ll))
  -- and back up once a short title comes again
  cur = "Kitten"
  win:RefreshLight()
  ck(lvl.gFont == "GameFontHighlight", "a short title is at the normal size again")
  cur = nil
  T.GetTitle = real
  cd.level = lv0
  -- the narrow window folds the column away, the pencil with it
  win:SetPaneShown(false)
  ck(left.shown == false, "narrow: the character column (and its pencil) folded away")
  win:SetPaneShown(true)
  ck(left.shown ~= false, "full again: it shows")
  T:ToggleWindow()
  _pencilStats = string.format("%d lines, %d small, widest %q", nAll, nSmall, widest)

  -- the arena: a title line under each cat's name and the bet under it; the corner notes (34% of the arena
  -- wide, was 27%) take two lines in the game's small font (about 5 px a letter) and stay under the bet line
  local box = CreateFrame("Frame", nil, UIParent); box:SetSize(870, 470); box:SetPoint("CENTER")
  db.coins = 50000
  T.UI.CasinoDeathRoll(box, nil)
  local v = T.DR.views[#T.DR.views]
  ck(T:DeathRollSoloStart(100, 1000), "a game with the house")
  v:SetMode("house"); v:Refresh(true)
  local memo = {}
  local _, nb = G.rect(v.L.name, memo)
  local _, tb2, _, tt2 = G.rect(v.L.title, memo)
  local bl, bb, br, bt = G.rect(v.L.bet, memo)
  local _, boxB = G.rect(box, memo)
  bb = bb and boxB and bb - boxB   -- (from the arena's bottom edge)
  ck(nb and tt2 and bt and tt2 <= nb + 0.5 and bt <= tb2 + 0.5, "name, title and bet one under the other")
  ck(v.R.title.text == "" and v.R.bet.text ~= "", "the house: no title, its bet")
  for _, mode in ipairs({ "house", "friend" }) do
    v.mode = mode; v:Refresh(true)   -- (SetMode waits while the house game runs)
    if mode == "friend" then ck(v.note.text:find("/roll", 1, true), "the friend notes: " .. tostring(v.note.text)) end
    for _, n in ipairs({ v.note, v.note2 }) do
      local w = n.gW or 0
      local lines = math.ceil(#(n.text or "") * 5 / math.max(1, w))
      ck(w >= 870 * 0.34 - 0.5 and lines <= 2 and 6 + lines * 11.5 < (bb or 0) - 2,
        string.format("%s: a corner note %d px wide, %d lines, under the bet line (%.0f): %s", mode, w, lines, bb or -1, tostring(n.text)))
    end
  end
  _arenaStats = string.format("bet line from %.0f px, notes up to %.0f px", bb or -1, 6 + 2 * 11.5)
'''


def check_pencil(seed, load_addon):
    from test_cat_clip import GEOM
    from PIL import Image
    fails = []
    # the picture: a power-of-two square
    path = os.path.join(ROOT, "Art", "ui_edit.tga")
    assert os.path.exists(path), "title ui: Art/ui_edit.tga is missing"
    im = Image.open(path)
    w, h = im.size
    assert w == h and w & (w - 1) == 0 and w >= 16 and im.mode == "RGBA", "title ui: ui_edit.tga is %dx%d %s" % (w, h, im.mode)
    assert os.path.exists(os.path.join(ROOT, "tools", "make_title_edit_art.py")), "title ui: its art tool"
    lua = load_addon(login=False)
    lua.execute(GEOM)
    lua.execute(REC)
    lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    lua.execute("math.randomseed(%d)" % (seed % 2147483647))
    r = lua.execute(HEAD + PENCIL + TAIL)
    if r:
        fails.extend(r.split("\n"))
    # the texts that told players to use the Change button
    for fn in ("ProfDepth.lua", "UI_HallOfRenown.lua", "UI_Commissions.lua"):
        src = open(os.path.join(ROOT, fn), encoding="utf-8").read()
        if "with Change by your cat" in src or "clicking your cat's title" not in src:
            fails.append("%s still says to use Change" % fn)
    if fails:
        raise AssertionError("title ui (pencil):\n  " + "\n  ".join(fails))
    return lua.eval("_pencilStats") + "; arena " + lua.eval("_arenaStats")


# a dressed cat: the longest cosmetic id of the main slots, as test_party_stats.py's long look
DRESS = r"""
  local T = TapCatForever
  local best = {}
  for _, it in ipairs(T.ITEM_LIST) do
    if type(it.id) == "string" and it.id:find("^[%w_:]+$") then
      local b = best[it.slot]
      if not b or #it.id > #b.id then best[it.slot] = it end
    end
  end
  local look = {}
  for _, s in ipairs({ "head", "chest", "main", "off", "back", "acc" }) do look[s] = best[s] end
  look.fur, look.skin = T.ITEMS.fur_ginger, best.skin
  T.GetAppearance = function(self, class) return look end
"""
# the title a client shows: _title (nil: as the game says)
PICK = r"""
  local T = TapCatForever
  local real = T.GetTitle
  T.GetTitle = function(self, level) if level or not _title then return real(self, level) end return _title end
"""


def _member(L, name):
    return L.eval('(function() for _, m in ipairs(TapCatForever:PartyMembers()) do if m.name == %r then return m end end end)()' % name)


def _wire(t):
    import re
    return re.sub(r"[^A-Za-z0-9]+", "_", t).strip("_")[:40]


def check_party(seed, load_addon):
    import random
    import test_selfname as TS
    fails = []

    def ck(c, m):
        if not c and len(fails) < 40: fails.append(m)

    rnd = random.Random(seed)
    net = TS.Net(load_addon, seed, rnd)
    A, B = net.add("Alice", cls="MAGE", level=20), net.add("Bob", cls="WARRIOR", level=33)
    for L in (A, B): L.execute(PICK)
    A.execute(DRESS)
    A.execute('_title = "Silas\'s Honoured Guest"')
    B.execute('_title = "the Fortune-Teller"')
    start = len(net.log)
    net.group(["Alice", "Bob"])
    net.pump(4)

    def sent(name, since, kinds=("H1", "U1", "K1")):
        return [m for (n, m, ch) in net.log[since:] if n == name and m[:2] in kinds]

    # --- a plain cat's hello carries its title; a dressed cat's is followed by a K1
    b = sent("Bob", start)
    ck(b and b[0].startswith("H1;") and ",k=the_Fortune_Teller," in b[0] and not any(m.startswith("K1;") for m in b), "Bob's hello carries k=: %r" % b)
    a = sent("Alice", start)
    ck(len(a) >= 2 and a[0].startswith("H1;") and ",k=" not in a[0] and len(a[0]) > 200, "Alice's dressed hello has no room for k= (%d bytes)" % len(a[0] if a else ""))
    for i, m in enumerate(a):
        if m[:2] in ("H1", "U1") and ",k=" not in m:
            nxt = a[i + 1] if i + 1 < len(a) else ""
            ck(nxt.startswith("K1;k=Silas_s_Honoured_Guest,z=") and len(nxt) <= 60, "the K1 follows straight away: %r" % nxt)
    ck(_member(B, "Alice").title == "Silas's Honoured Guest", "Bob sees Alice's title: %r" % _member(B, "Alice").title)
    ck(B.eval("TapCatForever.PartyTitle(TapCatForever:PartyMembers()[1])") == "Silas's Honoured Guest", "PartyTitle: Alice's")
    ck(_member(A, "Bob").title == "the Fortune-Teller", "Alice sees Bob's title")
    # our own K1 coming back: no cat of our own, nothing changed
    ck(A.eval("TapCatForever:PartyCount()") == 1 and _member(A, "Alice") is None, "Alice's own K1 echo is ignored")
    tagA = a[0].rsplit("z=", 1)[1]
    A.execute('_fire("CHAT_MSG_ADDON", "TapCatFvr", "K1;k=Kitten,z=%s", "PARTY", "Alice-Forever")' % tagA)
    ck(A.eval("TapCatForever:PartyCount()") == 1, "an echo again: still no own cat")

    def k1(L, text, sender="Alice-Forever", ch="PARTY"):
        L.execute('_fire("CHAT_MSG_ADDON", "TapCatFvr", %r, %r, %r)' % (text, ch, sender))

    # --- a K1 from someone we don't know, and odd ones
    k1(B, "K1;k=Kitten,z=abcde", "Zed-Forever")
    ck(B.eval("TapCatForever:PartyCount()") == 1 and _member(B, "Zed") is None, "a K1 from an unknown sender adds no cat")
    for odd in ("K1;k=Bad Title,z=abcde", "K1;k=" + "A" * 41 + ",z=abcde", "K1;k=Kitten", "K1;k=Kitten,z=abcde,x=1",
                "K1;k=,z=abcde", "K1;k=Kit|cten,z=abcde", "K1;q=Kitten,z=abcde", "K1;k=Kitten,z=xyz"):
        k1(B, odd)
    k1(B, "K1;k=Kitten,z=abcde", ch="WHISPER")
    k1(B, "K1;k=Kitten,z=abcde", ch="GUILD")
    ck(_member(B, "Alice").title == "Silas's Honoured Guest", "odd K1s change nothing: %r" % _member(B, "Alice").title)
    # --- a U1 without k= keeps the title; one with k= changes it
    k1(B, "U1;MAGE;20;;;;h=%s,t=5,u=1,d=0,l=0,v=1_9_2,z=abcde" % "hat_wizard")
    ck(_member(B, "Alice").title == "Silas's Honoured Guest", "a U1 without k= keeps it: %r" % _member(B, "Alice").title)
    # --- every title in the game keeps its spelling in a U1 and in a K1
    titles = list(B.eval('(function() local t = {} for _, gr in ipairs(TapCatForever:TitleCatalog()) do for _, e in ipairs(gr.titles) do t[#t + 1] = e.title end end return t end)()').values())
    titles += ["Cat 3000", "Agent 47"]   # (digits: no title in the game has any yet)
    special = 0
    for t in titles:
        w = _wire(t)
        if w != t.replace(" ", "_"): special += 1
        k1(B, "K1;k=Placeholder,z=abcde")
        k1(B, "U1;MAGE;20;;;;t=5,u=1,d=0,l=0,v=1_9_2,k=%s,z=abcde" % w)
        got_u = _member(B, "Alice").title
        k1(B, "K1;k=Placeholder,z=abcde")
        k1(B, "K1;k=%s,z=abcde" % w)
        got_k = _member(B, "Alice").title
        ck(got_u == t and got_k == t, "%r over the wire: U1 %r, K1 %r" % (t, got_u, got_k))
    ck(special >= 5, "titles with apostrophes and hyphens were among them (%d)" % special)
    # the sender's side: its own title goes out the same way
    for t in ("the Fortune-Teller", "Sayge's Favourite", "Cat 3000"):
        B.execute("_title = %r" % t)
        pl = B.eval("TapCatForever:PartyPayload()")
        ck(",k=%s," % _wire(t) in pl, "Bob sends %r as %s: %s" % (t, _wire(t), pl))
    B.execute('_title = "the Fortune-Teller"')
    net.pump(70)   # (the first updates: achievements from the first ticks and the like)

    # --- a new title goes out within 12 s, Alice's in a K1, Bob's in his U1; nothing while nothing changes
    for who, L, other, t in (("Alice", A, B, "Keeper of Beasts"), ("Bob", B, A, "Grand Master Tailor")):
        s0 = len(net.log)
        L.execute("_title = %r" % t)
        waited = 0
        while waited < 12 and (_member(other, "Bob" if who == "Bob" else "Alice").title != t):
            net.pump(1); waited += 1
        got = _member(other, who).title
        ck(got == t, "%s's new title reached the other side within 12 s: %r after %d s" % (who, got, waited))
        out = sent(who, s0)
        ck(len([m for m in out if m[:2] in ("H1", "U1")]) == 1, "%s sent one update: %r" % (who, out))
        if who == "Alice": ck(any(m.startswith("K1;k=Keeper_of_Beasts,") for m in out), "Alice's in a K1: %r" % out)
        else: ck(any(",k=Grand_Master_Tailor," in m for m in out), "Bob's in his U1: %r" % out)
    s0 = len(net.log)
    net.pump(30)
    ck(sent("Alice", s0) == [] and sent("Bob", s0) == [], "nothing sent while nothing changed: %r" % (sent("Alice", s0) + sent("Bob", s0)))
    # --- a K1 the game holds back (throttled) goes again with the next update, and then nothing more
    A.execute(r'''
      local real = C_ChatInfo.SendAddonMessage
      _dropK1 = 1
      C_ChatInfo.SendAddonMessage = function(p, msg, ...)
        if _dropK1 > 0 and type(msg) == "string" and msg:sub(1, 3) == "K1;" then _dropK1 = _dropK1 - 1; return false end
        return real(p, msg, ...)
      end
      _title = "Cat 3000"
    ''')
    waited = 0
    while waited < 25 and _member(B, "Alice").title != "Cat 3000":
        net.pump(1); waited += 1
    ck(A.eval("_dropK1") == 0 and _member(B, "Alice").title == "Cat 3000",
       "a held back K1 is sent again: %r after %d s" % (_member(B, "Alice").title, waited))
    A.execute('_title = "Keeper of Beasts"')
    net.pump(15)
    ck(_member(B, "Alice").title == "Keeper of Beasts", "and back: %r" % _member(B, "Alice").title)
    s0 = len(net.log)
    net.pump(30)
    ck(sent("Alice", s0) == [], "then nothing more: %r" % sent("Alice", s0))

    # --- the views: the party row's tooltip, the profile (live), an old version's cat
    # (which frame each text is made on: the mock keeps no parents)
    B.execute("""
      local cf = CreateFrame
      CreateFrame = function(...)
        local f = cf(...)
        local cfs = f.CreateFontString
        f.CreateFontString = function(s, ...) local fs = cfs(s, ...); fs.owner = s; return fs end
        return f
      end
    """)
    r = B.execute(HEAD + r"""
      local row = TapCatForeverPartyCats
      ck(row and row.cells[1] and row.cells[1].member and row.cells[1].member.name == "Alice", "Bob's party row has Alice")
      if row and row.cells[1] then
        local c = row.cells[1]
        local tip = tipOf(c)
        ck(tip:find("Alice | Keeper of Beasts | Level 20 Mage cat", 1, true), "the row's tooltip names her title: " .. tip)
        clean(tip, "the row's tooltip")
        c.scripts.OnClick(c, "LeftButton")
        local f = TapCatForeverPartyProfile
        ck(f and f:IsShown() and tostring(f.titleLine.text) == "|cffffd100Keeper of Beasts|r", "her profile: " .. tostring(f and f.titleLine.text))
        ck(f.names and f.title.owner == f.names and f.sub.owner == f.names and f.titleLine.owner == f.names, "the name lines are on their own layer above the cat")
      end
    """ + TAIL)
    if r: fails.extend(r.split("\n"))
    A.execute('_title = "Stormcaller"')
    net.pump(12)
    ck(B.eval("TapCatForeverPartyProfile.titleLine.text") == "|cffffd100Stormcaller|r", "the open profile follows a new title: %r" % B.eval("TapCatForeverPartyProfile.titleLine.text"))
    # Bob's live profile must not redraw Alice's cat when only her title changed
    r = B.execute(HEAD + r"""
      local f = TapCatForeverPartyProfile
      local n = 0
      local apply = f.cat.ApplyAppearance
      f.cat.ApplyAppearance = function(...) n = n + 1; return apply(...) end
      local m = f.member
      _fire("CHAT_MSG_ADDON", "TapCatFvr", "K1;k=Kitten,z=abcde", "PARTY", "Alice-Forever")
      ck(f.titleLine.text == "|cffffd100Kitten|r" and n == 0, "a title alone does not redraw the cat (" .. n .. ")")
      f.cat.ApplyAppearance = apply
      f:Hide()
      -- a version before 1.8.0 sends no title: its level title
      _fire("CHAT_MSG_ADDON", "TapCatFvr", "U1;WARRIOR;23;;;;t=5,u=1,d=0,l=0,v=1_7_0", "PARTY", "Olga-Forever")
      local olga
      for _, mm in ipairs(T:PartyMembers()) do if mm.name == "Olga" then olga = mm end end
      ck(olga and olga.title == nil and T.PartyTitle(olga) == T:GetTitle(23), "an old version's cat: its level title " .. tostring(olga and T.PartyTitle(olga)))
      if olga then
        T:ShowPartyProfile(olga)
        ck(f.titleLine.text == "|cffffd100" .. T:GetTitle(23) .. "|r", "and in its profile: " .. tostring(f.titleLine.text))
        f:Hide()
      end
      ck(T.PartyTitle({ level = 60, title = "" }) == T:GetTitle(60) and T.PartyTitle({}) == T:GetTitle(1) and T.PartyTitle(nil) == T:GetTitle(1), "PartyTitle with nothing to go on")
    """ + TAIL)
    if r: fails.extend(r.split("\n"))
    net.pump(8)   # (Olga is not in the group: she goes)

    # --- the death roll and rock paper scissors arena: yours, theirs, none for the house
    B.execute('_title = "the Fortune-Teller"'); A.execute('_title = "Keeper of Beasts"')
    net.pump(12)
    for L in (A, B):
        L.execute("_drRefresh = TapCatForever.UI.CasinoDeathRoll(CreateFrame('Frame', nil, UIParent), nil)")
    r = B.execute(HEAD + r"""
      local v = T.DR.views[#T.DR.views]
      for _, game in ipairs({ "dr", "rps" }) do
        if v.SetGame then v:SetGame(game) end
        v:SetMode("friend"); v:Refresh(true)
        ck(v.L.title.text == "the Fortune-Teller", game .. ": your own title under your name: " .. tostring(v.L.title.text))
        ck(v.R.name.text == "Alice" and v.R.title.text == "Keeper of Beasts", game .. ": your friend's: " .. tostring(v.R.name.text) .. " / " .. tostring(v.R.title.text))
        v:SetMode("house"); v:Refresh(true)
        ck(v.R.name.text ~= "" and v.R.title.text == "", game .. ": none for the house (" .. tostring(v.R.name.text) .. ")")
        ck(v.L.title.text == "the Fortune-Teller", game .. ": yours with the house too")
      end
      if v.SetGame then v:SetGame("dr") end
      v:SetMode("house"); v:Refresh(true)
      _drView = v
    """ + TAIL)
    if r: fails.extend(r.split("\n"))
    # a real duel, both sides
    ok = B.execute('return (TapCatForever:DeathRollChallenge("Alice", 50, 1000))')
    ck(ok, "Bob challenges Alice")
    net.pump(1)
    A.execute("TapCatForever:DeathRollAnswer(true)")
    net.pump(1)
    for L, me, them, mine, theirs in ((A, "Alice", "Bob", "Keeper of Beasts", "the Fortune-Teller"), (B, "Bob", "Alice", "the Fortune-Teller", "Keeper of Beasts")):
        L.execute("local v = TapCatForever.DR.views[#TapCatForever.DR.views]; v:SetMode('friend'); v:Refresh(true)")
        got = L.eval("(function() local v = TapCatForever.DR.views[#TapCatForever.DR.views]; return v.L.title.text .. ' / ' .. v.R.name.text .. ' / ' .. v.R.title.text .. ' / ' .. tostring(v.R.bet.text) end)()")
        ck(got.startswith("%s / %s / %s / Bet " % (mine, them, theirs)), "%s's duel: %r" % (me, got))
    if fails:
        raise AssertionError("title ui (party):\n  " + "\n  ".join(fails))
    return "%d titles over the wire, %d with apostrophes, hyphens or digits" % (len(titles), special)


def check(seed, load_addon):
    pencil = check_pencil(seed, load_addon)
    party = check_party(seed, load_addon)
    print("title ui section (the pencil after the title: 14 px, 5 px after it, its art, click area, tooltip, dimmed until "
          "hovered, opens the picker like the title; every title at level 9 and 60 fits the column in the full window and "
          "the compact character view (%s); narrow folds it away; a plain cat's hello carries its title, a dressed cat's is followed by a K1; echoes, strangers and odd K1s ignored; a U1 without k= keeps it; %s; a new title within 12 s, nothing when unchanged; the row tooltip, the profile live, an old version's level title, the arena in both games, a duel and the house): all checks passed" % (pencil, party))

# 1.9.2 the title line and titles on other players' cats. The developer: "i hate how big the "change" button is
# next to title. also title needs to show when you inspect other cats".
# - The window's title line: 1.9.1's 60 px Change button is a 14 px gold pencil (Art/ui_edit, drawn by
#   tools/make_title_edit_art.py, a power-of-two square) 5 px after the title, dimmed until the mouse is over it,
#   its click area 3 px larger all round, with the same tooltip and click; the title itself still opens the
#   picker. A long title steps down to the small font only when it would not fit at the normal size. Every
#   title in the game, at level 9 and 60, fits the 292 px column with the pencil after it, in the full window
#   and the compact character view (laid out as the game does: test_cat_clip.py's GEOM); the narrow window
#   folds the column away with the pencil in it.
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
    return lua.eval("_pencilStats")


def check(seed, load_addon):
    pencil = check_pencil(seed, load_addon)
    print("title ui section (the pencil after the title: 14 px, 5 px after it, its art, click area, tooltip, dimmed until "
          "hovered, opens the picker like the title; every title at level 9 and 60 fits the column in the full window and "
          "the compact character view (%s); narrow folds it away): all checks passed" % pencil)

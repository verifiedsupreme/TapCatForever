# 1.9.3: the Compendium never covers the cat. Items in it are tried on the main window's cat, so it
# opens beside the cat (and moves along when the main window shows, moves, changes size or layout):
# full, narrow and compact windows, small and big window sizes, small and big screens (UI scales),
# the window anywhere on the screen. It stays on the screen. Dragged by the player it stays put for the
# session, except that a try-on that starts while it covers the cat moves it off. On a screen too small
# to miss the cat at 65% it gets smaller (down to half) to keep the picture and the Clear preview button
# clear, or else keeps the Clear preview button and most of the picture clear.
GEOMETRY = r'''
  -- frames remember their parent, size, points and scale (the mock forgets them); the main window's and
  -- the Compendium's GetLeft / GetTop come from their points, like the game's
  _realCreateFrame = _realCreateFrame or CreateFrame
  _sw, _sh = 1365, 768
  function UIParent:GetWidth() return _sw end
  function UIParent:GetHeight() return _sh end
  local function eff(f)
    local s = 1
    while f and f ~= UIParent do s = s * (f._s or 1); f = f._parent end
    return s
  end
  local function anchor(r, p)
    local x = p:find("LEFT") and r.l or p:find("RIGHT") and r.r or (r.l + r.r) / 2
    local y = p:find("TOP") and r.t or p:find("BOTTOM") and r.b or (r.t + r.b) / 2
    return x, y
  end
  -- a frame's box on the screen (UIParent units), from its first point
  function _rect(f)
    if f == UIParent or f == nil then return { l = 0, b = 0, r = _sw, t = _sh } end
    local p = f._pts and f._pts[1]
    if not p then return nil end
    local rr = _rect(p[2] or f._parent)
    if not rr then return nil end
    local k = eff(f)
    local ax, ay = anchor(rr, p[3])
    ax, ay = ax + p[4] * k, ay + p[5] * k
    local w, h = (f._w or 0) * k, (f._h or 0) * k
    local l = p[1]:find("LEFT") and ax or p[1]:find("RIGHT") and ax - w or ax - w / 2
    local t = p[1]:find("TOP") and ay or p[1]:find("BOTTOM") and ay + h or ay + h / 2
    return { l = l, r = l + w, t = t, b = t - h }
  end
  CreateFrame = function(kind, name, parent, ...)
    local f = _realCreateFrame(kind, name, parent, ...)
    f._parent = parent
    f.SetSize = function(s, w, h) s._w, s._h = w, h end
    f.SetWidth = function(s, w) s._w = w end
    f.SetHeight = function(s, h) s._h = h end
    f.GetWidth = function(s) return s._w end
    f.GetHeight = function(s) return s._h end
    f.ClearAllPoints = function(s) s._pts = {} end
    f.SetPoint = function(s, p, rel, rp, x, y)
      s._pts = s._pts or {}
      if type(rel) == "number" then rel, rp, x, y = nil, p, rel, rp end
      if rel == nil and type(rp) == "number" then rp, x, y = p, rp, x end
      s._pts[#s._pts + 1] = { p, rel, rp or p, x or 0, y or 0 }
    end
    f.SetScale = function(s, v) s._s = v end
    f.GetScale = function(s) return s._s or 1 end
    if name == "TapCatForeverWindow" or name == "TapCatForeverCompendium" then
      f.GetLeft = function(s) local r = _rect(s); return r and r.l / eff(s) end
      f.GetTop = function(s) local r = _rect(s); return r and r.t / eff(s) end
      f.GetRight = function(s) local r = _rect(s); return r and r.r / eff(s) end
      f.GetBottom = function(s) local r = _rect(s); return r and r.b / eff(s) end
    end
    return f
  end
'''

def check(seed, load_addon):
    lua = load_addon()
    r = lua.execute(GEOMETRY + r'''
      local T = TapCatForever
      local U = T.UI
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      if not T.window then T:CreateWindow() end
      local win = T.window
      local P = win.parts
      ck(win._w ~= nil and P.stage and P.previewClear, "the window is measured")
      local over = T.CompendiumOverlap
      local function near(a, b) return a and b and math.abs(a.l - b.l) < 0.01 and math.abs(a.r - b.r) < 0.01
        and math.abs(a.t - b.t) < 0.01 and math.abs(a.b - b.b) < 0.01 end
      local function fmt(r) return r and string.format("%.0f..%.0f x %.0f..%.0f", r.l, r.r, r.b, r.t) or "nil" end
      local function onScreen(r) return r and r.l >= -0.01 and r.b >= -0.01 and r.r <= _sw + 0.01 and r.t <= _sh + 0.01 end
      local hat
      for _, it in ipairs(T.ITEM_LIST) do
        if it.slot == "head" and (not it.class or it.class == T.db.class) and T:GetAppearance().head ~= it then hat = it; break end
      end
      ck(hat, "a hat to try on")

      -- UI.lua's stage and its Clear preview button are where win:CatSpot says
      local sz = win.catStageSize
      ck(P.stage._w == sz[1] and P.stage._h == sz[2] and P.stage._pts[1][1] == "TOP" and P.stage._pts[1][5] == sz[3],
        "the stage's size and place match: " .. tostring(P.stage._w) .. " " .. tostring(P.stage._h))
      ck(P.previewClear._w == sz[4] and P.previewClear._h == sz[5] and P.previewClear._pts[1][1] == "BOTTOM"
        and P.previewClear._pts[1][5] == sz[6], "the Clear preview button's size and place match")

      -- the window hidden: the Compendium opens in the middle as before
      T:ToggleCompendium()
      local comp = T.compendium
      ck(comp:IsShown() and comp._pts[1][1] == "CENTER" and (comp._s or 1) == 1, "no window: in the middle")
      -- the window opens: the Compendium moves off its cat
      win:Show()
      local spot = win:CatSpot()
      ck(spot and near(spot.stage, _rect(P.stage)), "full: CatSpot's stage is the stage: " .. fmt(spot and spot.stage) .. " " .. fmt(_rect(P.stage)))
      ck(spot and near(spot.clear, _rect(P.previewClear)), "full: CatSpot's Clear preview is the button")
      ck(over(_rect(comp), spot.stage) == 0 and onScreen(_rect(comp)), "the window opens: off the cat " .. fmt(_rect(comp)))
      -- 1365 x 768, the window in the middle: right of the cat's column, full size
      ck(math.abs(_rect(comp).l - (spot.col.r + 4)) < 0.01 and (comp._s or 1) == 1, "beside the column: " .. fmt(_rect(comp)) .. " " .. fmt(spot.col))

      -- every layout, window size, screen and place
      local modes = { "full", "narrow", "compact", "compactChar", "compactMenu" }
      local function setMode(m)
        local u = T.db.ui
        u.compactMenu = (m == "compactMenu") or nil
        if m == "full" or m == "narrow" then
          if win:IsCompact() then win:SetCompact(false) end
          win:SetPaneShown(m == "full")
        else
          if not win:IsCompact() then win:SetCompact(true) end
          win:ShowCharacterView(m == "compactChar")
        end
        win:ApplyLayout()
      end
      local function place(where)
        local s = win:GetScale()
        local w, h = win.layoutW * s, win.layoutH * s
        local x, y = (_sw - w) / 2, (_sh + h) / 2
        if where == "left" then x = 0 elseif where == "right" then x = _sw - w
        elseif where == "topleft" then x, y = 0, _sh elseif where == "bottomright" then x, y = _sw - w, h end
        win.scripts.OnDragStart(win)
        win:PlaceTopLeft(x, y)
        win.scripts.OnDragStop(win)
      end
      local screens = { { 1365, 768 }, { 1024, 768 }, { 1920, 1080 }, { 2560, 1440 }, { 1187, 668 }, { 1600, 900 }, { 1280, 1024 },
                       { 1229, 768 }, { 960, 768 } }
      local n, shrunk, tight, seen, byScreen = 0, 0, 0, {}, {}
      -- room beside a box, on one side or another, for the Compendium at 65% (520 x 390), or at k
      local function room(b, k)
        k = k or 0.65
        return b.l >= 800 * k + 4 or _sw - b.r >= 800 * k + 4 or b.b >= 600 * k + 4 or _sh - b.t >= 600 * k + 4
      end
      -- the cat's picture and its Clear preview button together
      local function picBox(sp) return { l = sp.pic.l, r = sp.pic.r, t = sp.pic.t, b = sp.clear.b } end
      for _, scr in ipairs(screens) do
        _sw, _sh = scr[1], scr[2]
        for _, m in ipairs(modes) do
          setMode(m)
          ck(win.layoutMode == (m:match("^compact") and "compact" or m), "layout " .. m .. ": " .. tostring(win.layoutMode))
          for _, sc in ipairs({ 0.6, 1, 1.4 }) do
            win:SetWindowScale(sc)
            for _, where in ipairs({ "center", "left", "right", "topleft", "bottomright" }) do
              place(where)
              local sp = win:CatSpot()
              local cr = _rect(comp)
              local tag = string.format("%dx%d %s %.2f %s", _sw, _sh, m, win:GetScale(), where)
              n = n + 1
              if room(sp.stage) then
                ck(over(cr, sp.stage) == 0, tag .. ": covers the cat " .. fmt(cr) .. " / " .. fmt(sp.stage))
              else
                -- no room on any side of the cat at 65%: half size beside its picture and Clear button if that
                -- can be, else keep its Clear button clear if that can be
                tight = tight + 1
                if room(picBox(sp), 0.5) then
                  ck(over(cr, sp.pic) == 0 and over(cr, sp.clear) == 0 and (comp._s or 1) >= 0.5,
                    tag .. ": covers the picture or the Clear button " .. fmt(cr) .. " / " .. fmt(sp.pic))
                end
                ck(not room(sp.clear) or over(cr, sp.clear) == 0, tag .. ": covers the Clear button " .. fmt(cr) .. " / " .. fmt(sp.clear))
                ck(over(cr, sp.pic) < (sp.pic.r - sp.pic.l) * (sp.pic.t - sp.pic.b), tag .. ": covers all the picture")
              end
              ck(onScreen(cr), tag .. ": off the screen " .. fmt(cr))
              if (comp._s or 1) < 1 then
                shrunk = shrunk + 1
                byScreen[_sw] = (byScreen[_sw] or 0) + 1
              end
              if (comp._s or 1) == 1 and math.abs(cr.l - (sp.col.r + 4)) < 0.01 then seen.col = true end
              if math.abs(cr.l - (sp.win.r + 4)) < 0.01 then seen.win = true end
              if math.abs(cr.r - (sp.win.l - 4)) < 0.01 or math.abs(cr.r - (sp.col.l - 4)) < 0.01 then seen.left = true end
              -- the try-on cat beside a folded window: the small cat's box is where CatSpot said
              if not P.left:IsShown() then
                U.ShowTryOn(win, hat)
                ck(win.tryOnStage:IsShown() and near(_rect(win.tryOnStage), win:CatSpot().stage),
                  tag .. ": the try-on box is where CatSpot says " .. fmt(_rect(win.tryOnStage)) .. " " .. fmt(win:CatSpot().stage))
                ck(near(_rect(win.tryOnClear), win:CatSpot().clear), tag .. ": its Clear button too")
                ck(not room(win:CatSpot().stage) or over(_rect(comp), win:CatSpot().stage) == 0, tag .. ": the try-on box is clear")
                U.HideTryOn(win)
              elseif m == "compactChar" then
                ck(near(sp.stage, _rect(P.stage)), tag .. ": the compact character view's stage " .. fmt(sp.stage) .. " " .. fmt(_rect(P.stage)))
              end
            end
          end
        end
      end
      ck(n == #screens * #modes * 15, "every case ran: " .. n)
      ck(seen.col and seen.win and seen.left, "it went right of the column, right of the window and left of it")
      local bs = {}
      for k, v in pairs(byScreen) do bs[#bs + 1] = k .. "=" .. v end
      table.sort(bs)
      ck(shrunk > 0 and not byScreen[1920] and not byScreen[2560], "smaller only where it must (never on the big screens): " .. table.concat(bs, " "))
      ck(tight < n / 10, "no room beside the cat only now and then: " .. tight .. " of " .. n)

      -- the player drags it: kept for the session (window moves, sizes, layouts, closing and opening)
      _sw, _sh = 1365, 768
      setMode("full"); win:SetWindowScale(1); place("center")
      local st = win:CatSpot().stage
      local function drag(x, y)
        comp.scripts.OnDragStart(comp)
        comp:ClearAllPoints(); comp:SetPoint("TOPLEFT", UIParent, "BOTTOMLEFT", x / (comp._s or 1), y / (comp._s or 1))
        comp.scripts.OnDragStop(comp)
      end
      drag(st.l - 10, _sh - 20)
      local mine = _rect(comp)
      ck(over(mine, st) > 0, "dragged over the cat")
      place("left"); win:SetWindowScale(0.9); setMode("narrow"); setMode("full"); win:Hide(); win:Show()
      T:ToggleCompendium(); T:ToggleCompendium()
      ck(comp:IsShown() and near(_rect(comp), mine), "a dragged Compendium stays where the player put it " .. fmt(_rect(comp)))
      -- a try-on while it covers the cat moves it off
      st = win:CatSpot().stage
      drag(st.l - 10, st.t + 10)
      ck(over(_rect(comp), st) > 0, "over the cat")
      U.ShowTryOn(win, hat)
      ck(over(_rect(comp), win:CatSpot().stage) == 0 and onScreen(_rect(comp)), "a try-on moves it off the cat " .. fmt(_rect(comp)))
      U.HideTryOn(win)
      -- dragged somewhere clear of the cat: a try-on leaves it there
      local s0 = win:CatSpot()
      drag(math.max(0, s0.win.r - 300), _sh)
      mine = _rect(comp)
      if over(mine, s0.stage) == 0 then
        U.ShowTryOn(win, hat); U.HideTryOn(win)
        ck(near(_rect(comp), mine), "a try-on leaves a Compendium that is clear of the cat")
      end
      -- a shift-click in the Compendium (try it on) does the same over the cat
      drag(s0.stage.l + 20, s0.stage.t + 10)
      ck(over(_rect(comp), s0.stage) > 0, "dragged over the cat again")
      T:CompendiumPreview(hat)
      ck(over(_rect(comp), win:CatSpot().stage) == 0, "a shift-click try-on moves it off the cat")
      U.ClearPreview(win)
      -- the narrow window: dragged over the small try-on cat, a try-on moves it off
      setMode("narrow")
      local ts = win:CatSpot().stage
      drag(ts.l, ts.t)
      ck(over(_rect(comp), ts) > 0, "dragged over the try-on box")
      U.ShowTryOn(win, hat)
      ck(over(_rect(comp), win:CatSpot().stage) == 0, "narrow: a try-on moves it off the small cat")
      U.HideTryOn(win)

      -- a screen too small to miss the cat at 65%: smaller, down to half, clear of its picture and Clear button
      local box = function(l, b, w, h) return { l = l, r = l + w, b = b, t = b + h } end
      local sp = { win = box(300, 40, 340, 400), col = box(300, 40, 340, 400), stage = box(380, 100, 220, 252),
                   pic = box(380, 124, 220, 200), clear = box(438, 106, 104, 20) }
      local x, t, sc = T.CompendiumSpot(sp, 1000, 700, 800, 600)
      local cr = { l = x, r = x + 800 * sc, t = t, b = t - 600 * sc }
      ck(sc >= 0.5 and sc < 0.65 and cr.l >= 0 and cr.r <= 1000 and cr.b >= 0 and cr.t <= 700, "small: smaller, on the screen " .. fmt(cr) .. " " .. sc)
      ck(over(cr, sp.pic) == 0 and over(cr, sp.clear) == 0, "small: clear of the picture and the Clear button " .. fmt(cr))
      -- too small even at half: at 65%, the Clear preview button and most of the picture stay clear
      sp = { win = box(300, 140, 340, 400), col = box(300, 140, 340, 400), stage = box(380, 200, 220, 252),
             pic = box(380, 224, 220, 200), clear = box(438, 206, 104, 20) }
      x, t, sc = T.CompendiumSpot(sp, 960, 700, 800, 600)
      cr = { l = x, r = x + 800 * sc, t = t, b = t - 600 * sc }
      ck(sc == 0.65 and cr.l >= 0 and cr.r <= 960 and cr.b >= 0 and cr.t <= 700, "too small: 65%, on the screen " .. fmt(cr) .. " " .. sc)
      ck(over(cr, sp.clear) == 0, "too small: the Clear preview button stays clear " .. fmt(cr))
      ck(over(cr, sp.pic) <= 0.5 * 220 * 200, "too small: most of the picture stays clear " .. fmt(cr))
      -- a screen smaller than the Compendium: on the screen from its top-left
      x, t, sc = T.CompendiumSpot(sp, 500, 400, 800, 600)
      ck(x == 0 and t == 400, "smaller than the screen: its corner on the screen")

      if #fails > 0 then return table.concat(fails, "\n") end
      return "ok " .. n .. " cases, " .. shrunk .. " smaller (" .. table.concat(bs, " ") .. "), " .. tight .. " without room beside the cat"
    ''')
    assert r and r.startswith("ok"), "compendium_place:\n" + str(r)
    print("compendium_place section: all checks passed (" + r + ")")

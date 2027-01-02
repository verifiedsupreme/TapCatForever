# The Forged look's cost and its fonts (Skin.lua, Skin_forged.lua), on a stand-in that knows which frame holds which
# (parents, children, regions, visibility through the parents; the plain test stand-in has none of that):
#   - the walker restyles every frame of the window once: a second walk with nothing new restyles nothing and reads
#     no frame's regions again; a new row gets restyled on the next walk
#   - nothing walks while the window is hidden (SkinApplySoon); refreshes walk at most four times a second, and a
#     refresh that comes sooner leaves one walk waiting (one timer), which restyles what it made and does nothing if
#     the window was closed meanwhile
#   - while the window is hidden, no OnUpdate the look made runs (they all sit under the window, which stops them);
#     while it is shown, the fight's ones only run on the Adventure page, and the page fade stops itself
#   - fonts: when the client can't read our font files (files added to an addon are only found after the game
#     restarts), SetFont answers false and every Forged font falls back to the game's own at the same size, with no
#     hair spaces in the titles; a client that answers nothing for a good file counts it as read
PRE = r'''
local T = TapCatForever
local fails = {}
local function ck(c, m) if not c then fails[#fails + 1] = tostring(m) end end
'''

# frames that know their parent, children and regions; IsVisible through the parents; GetObjectType
TREE = r'''
local rawCF = CreateFrame
local function attach(o, parent)
  local old = rawget(o, "_parent")
  if old then
    local list = (o.kind == "Texture" or o.kind == "FontString") and old._regs or old._kids
    for i = #list, 1, -1 do if list[i] == o then table.remove(list, i) end end
  end
  o._parent = parent
  if parent then
    parent._kids = parent._kids or {}; parent._regs = parent._regs or {}
    table.insert((o.kind == "Texture" or o.kind == "FontString") and parent._regs or parent._kids, o)
  end
end
_regionReads = 0
local function visible(self) local p = self; while p do if not p.shown then return false end; p = rawget(p, "_parent") end; return true end
local function region(self, kind, ...)
  local r = (kind == "Texture" and self.__ct or self.__cf)(self, ...)
  r.kind = kind
  r.GetObjectType = function() return kind end
  r.GetParent = function(s) return s._parent end
  r.SetParent = function(s, p) attach(s, p) end
  r.IsVisible = visible
  attach(r, self)
  return r
end
function CreateFrame(kind, name, parent, tpl)
  local f = rawCF(kind, name, parent, tpl)
  f._kids, f._regs = {}, {}
  f.__ct, f.__cf = f.CreateTexture, f.CreateFontString
  f.CreateTexture = function(self, ...) return region(self, "Texture", ...) end
  f.CreateFontString = function(self, ...) return region(self, "FontString", ...) end
  f.GetChildren = function(self) return unpack(self._kids) end
  f.GetNumChildren = function(self) return #self._kids end
  f.GetRegions = function(self) _regionReads = _regionReads + 1; return unpack(self._regs) end
  f.GetNumRegions = function(self) return #self._regs end
  f.GetParent = function(self) return self._parent end
  f.SetParent = function(self, p) attach(self, p) end
  f.GetObjectType = function() return kind end
  f.IsVisible = visible
  attach(f, parent)
  return f
end
-- C_Timer.After, fired by _update
_timers = {}
C_Timer = { After = function(d, f) _timers[#_timers + 1] = { at = _clock + d, f = f } end }
local rawUpdate = _update
function _update(dt)
  rawUpdate(dt)
  local due = {}
  for i = #_timers, 1, -1 do if _timers[i].at <= _clock then due[#due + 1] = table.remove(_timers, i) end end
  for _, t in ipairs(due) do t.f() end
end
-- the OnUpdates running now: shown through every parent, made by the look (their code is in Skin*.lua)
function _skinUpdates()
  local out = {}
  for _, f in ipairs(_frames) do
    local fn = f.scripts and f.scripts.OnUpdate
    if fn and f.IsVisible and f:IsVisible() then
      local src = debug.getinfo(fn, "S").source or ""
      if src:find("Skin", 1, true) then out[#out + 1] = src:gsub("^@", "") .. ":" .. tostring(debug.getinfo(fn, "S").linedefined) end
    end
  end
  return out
end
'''

WALK = r'''
T.db.ui.skin = "forged"
T:ToggleWindow(); local win = T.window
ck(T.skinActive.key == "forged", "the look is Forged")
local tabs = 0
for i = 1, 20 do if win.tabButtons[i] then win:SelectTab(i); win:Refresh(); _update(0.3); tabs = tabs + 1 end end
ck(#T.skinErrors == 0 or not T.skinErrors[1]:find("Skin_forged.lua", 1, true) and not T.skinErrors[1]:find("(Skin", 1, true),
  "no errors from the framework or the Forged core: " .. tostring(T.skinErrors[1]))
-- every frame under the window is restyled once
local frames, done = 0, 0
local function count(f) frames = frames + 1; if rawget(f, "__skinned") then done = done + 1 end; for _, k in ipairs(f._kids or {}) do count(k) end end
T:SkinApply(win)
count(win)
ck(frames > 200 and done == frames, "every frame of the window is restyled: " .. done .. " of " .. frames)
-- a second walk: nothing new, nothing restyled, no regions read again
local F = T.SKINS.forged
local sf, sr = F.SkinFrame, F.SkinRegion
local nf, nr = 0, 0
F.SkinFrame = function(...) nf = nf + 1; return sf(...) end
F.SkinRegion = function(...) nr = nr + 1; return sr(...) end
local reads = _regionReads
T:SkinApply(win)
ck(nf == 0 and nr == 0 and _regionReads == reads, "a walk with nothing new restyles nothing: " .. nf .. " frames, " .. nr .. " regions, " .. (_regionReads - reads) .. " region reads")
-- a new row: restyled on the next walk, and only it
local page = win.parts.pages[win:PageIndex()]
local row = CreateFrame("Frame", nil, page); row:CreateFontString(nil, "OVERLAY"); row:CreateTexture(nil, "ARTWORK")
local check = CreateFrame("CheckButton", nil, row)
T:SkinApply(win)
ck(nf == 2 and nr == 2 and rawget(row, "__skinned") and rawget(check, "__skinned"), "a new row is restyled on the next walk: " .. nf .. " frames, " .. nr .. " regions")
-- a frame marked plain is left alone
local plain = CreateFrame("Frame", nil, page); T:SkinMark(plain, "plain"); local inner = CreateFrame("Frame", nil, plain)
T:SkinApply(win)
ck(not rawget(plain, "__skinned") and not rawget(inner, "__skinned"), "a frame marked plain, and what is in it, is left alone")
F.SkinFrame, F.SkinRegion = sf, sr
-- refreshes: at most four walks a second while shown, none while hidden
local w0 = T.skinWalks
for i = 1, 20 do win:Refresh(); _update(0.05) end   -- one second
ck(T.skinWalks - w0 <= 5 and T.skinWalks - w0 >= 3, "refreshes walk about four times a second: " .. (T.skinWalks - w0))
-- a refresh right after a walk: one walk waits, and restyles the row that refresh made
_update(1)
win:Refresh()
local late = CreateFrame("Frame", nil, page)
win:Refresh(); win:Refresh(); win:Refresh()
ck(#_timers == 1, "refreshes sooner than a quarter second leave one walk waiting: " .. #_timers)
ck(not rawget(late, "__skinned"), "(not yet)")
_update(0.3)
ck(rawget(late, "__skinned") and #_timers == 0, "the waiting walk restyles the new row")
-- closed while a walk waits: it does nothing
_update(1); win:Refresh(); win:Refresh()
w0 = T.skinWalks
win:Hide(); _update(0.3)
ck(T.skinWalks == w0 and #_timers == 0, "a walk waiting when the window closes does nothing")
w0 = T.skinWalks
for i = 1, 20 do T:SkinApplySoon(win); win:Refresh(); _update(0.3) end
ck(T.skinWalks == w0 and #_timers == 0, "no walk and no timer while the window is hidden: " .. (T.skinWalks - w0))
win:Show()
-- OnUpdates: none of the look's while hidden
win:SelectTab(win.TAB_ADVENTURE); win:Refresh(); for i = 1, 5 do _update(0.1) end
local onAdv = _skinUpdates()
ck(#onAdv >= 1, "the fight's readout runs on the Adventure page: " .. #onAdv)
win:SelectTab(win.TAB_GEAR); win:Refresh(); for i = 1, 5 do _update(0.1) end
local onGear = _skinUpdates()
ck(#onGear == 0, "on the Gear page none of the look's OnUpdates run: " .. table.concat(onGear, ", "))
ck(not (win.skinFade and win.skinFade:IsShown()), "the page fade stops itself")
win:SelectTab(win.TAB_ADVENTURE); win:Refresh()
win:Hide(); _update(0.1)
local hidden = _skinUpdates()
ck(#hidden == 0, "the window hidden: none of the look's OnUpdates run: " .. table.concat(hidden, ", "))
-- the compact window too
win:Show(); win:SetCompact(true); win:Refresh(); _update(0.1); win:Hide(); _update(0.1)
hidden = _skinUpdates()
ck(#hidden == 0, "the compact window hidden: none run: " .. table.concat(hidden, ", "))
'''

# a client font object: SetFont answers `answer(path)`; GetFont gives what was set
FONTS = r'''
_fontAnswer = _fontAnswer or function(p) return true end
function CreateFont(name)
  local f = { name = name }
  function f:SetFont(p, s, fl)
    local a = _fontAnswer(p)
    if a ~= false then self.path, self.size, self.flags = p, s, fl end
    return a
  end
  function f:GetFont() return self.path, self.size, self.flags end
  function f:SetTextColor() end
  function f:SetShadowColor() end
  function f:SetShadowOffset() end
  function f:SetFontObject(o) self.path, self.size = o.path, o.size end
  function f:GetName() return self.name end
  _G[name] = f
  return f
end
local save = _fontAnswer; _fontAnswer = function() return true end
GameFontNormal = CreateFont("GameFontNormal"); GameFontNormal:SetFont("Fonts\\FRIZQT__.TTF", 12, "")
NumberFontNormal = CreateFont("NumberFontNormal"); NumberFontNormal:SetFont("Fonts\\ARIALN.TTF", 14, "OUTLINE")
_fontAnswer = save
'''

FALLBACK = r'''
T.db.ui.skin = "forged"
T:ToggleWindow(); local win = T.window
local F = T.SKINS.forged
ck(F.fontFallback == true, "our files can't be read: the look knows")
local bad = {}
for _, set in ipairs({ F.fonts, F.own }) do
  for k, n in pairs(set) do
    local o = _G[n]
    if not (o and o.path and (o.path == "Fonts\\FRIZQT__.TTF" or o.path == "Fonts\\ARIALN.TTF") and (o.size or 0) > 0) then bad[#bad + 1] = k .. "=" .. tostring(o and o.path) end
  end
end
ck(#bad == 0, "every Forged font is the game's font instead: " .. table.concat(bad, ", "))
-- (and any font object another Forged file made with a plain SetFont, once the window is built or a tab changes)
win:SelectTab(win.TAB_GEAR)
local blank = {}
for k, v in pairs(_G) do
  if type(k) == "string" and k:sub(1, 9) == "TCFForged" and type(v) == "table" and v.GetFont and not v:GetFont() then blank[#blank + 1] = k end
end
ck(#blank == 0, "no Forged font object is left without a font: " .. table.concat(blank, ", "))
local said = 0
for _, m in ipairs(_notes) do if tostring(m):find("usually load after the game restarts", 1, true) then said = said + 1 end end
ck(said == 1, "the player is told once that the fonts come after a restart: " .. said)
ck(_G[F.own.hit2].path == "Fonts\\ARIALN.TTF", "the outlined numbers fall back to the game's number font")
ck(_G[F.own.title].size == 21, "at our size")
ck(F.Spaced("Gear") == "GEAR", "titles: plain capitals, no hair spaces the game's font doesn't have")
ck(not tostring(win.skinBand.title:GetText() or ""):find("\226\128\138"), "the page title has no hair spaces")
'''

FONTS_OK = r'''
T.db.ui.skin = "forged"
T:ToggleWindow()
local F = T.SKINS.forged
ck(not F.fontFallback, "our files read: no fallback")
ck(_G[F.own.title].path:find("InterDisplay%-ExtraBold%.ttf$"), "the title is Inter Display: " .. tostring(_G[F.own.title].path))
ck(F.Spaced("Gear"):find("\226\128\138"), "titles are letter-spaced")
'''

def run(lua, body, what):
    r = lua.execute(PRE + body + "\nreturn table.concat(fails, '\\n')")
    if r: raise AssertionError(what + ":\n" + r)

def check(seed, load_addon):
    lua = load_addon(login=False)
    lua.execute(TREE)
    lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    run(lua, WALK, "walker and OnUpdates")
    # fonts that can't be read, fonts that can, and a client that answers nothing for a good file
    for answer, body, what in (('function(p) if p:find("TapCatForever\\\\Fonts\\\\", 1, true) then return false end return true end', FALLBACK, "font fallback"),
                               ('function(p) return true end', FONTS_OK, "fonts read"),
                               ('function(p) return nil end', FONTS_OK, "fonts read, no answer")):
        lua = load_addon(login=False)
        lua.execute("_fontAnswer = " + answer)
        lua.execute(FONTS)
        lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
        run(lua, body, what)
    print("skin cost section (every frame restyled once, nothing new restyles nothing, no walk or OnUpdate of the look "
          "while the window is hidden, fonts fall back to the game's when they can't be read): all checks passed")

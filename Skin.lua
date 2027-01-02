-- TapCatForever: window skins (the look of the main window and its pages; the systems are the same in every skin).
--
-- TCF.SKINS.classic is empty: every hook in the shared helpers (UI.lua Panel, Text, Button, GearButton, the window,
-- UI_Window.lua's layout, the Casino sign, Adventure's numbers...) falls back to the look the addon always had when
-- the skin has no entry for it. Other skins (Skin_<key>.lua) register themselves with TCF:RegisterSkin.
--
-- The skin is db.ui.skin ("classic" by default), chosen in Settings or with /tcf skin <key>, and takes effect after a
-- reload: it is read once, when the main window is first built (TCF:ActivateSkin, from TCF:CreateWindow).
--
-- The hooks' contract, for page code (every one of them does nothing in classic):
--   TCF.SkinHook("Name", ...)      calls the skin's hooks.Name (or its Name field) with the arguments. A skin error
--                                  is reported (the game's error frame) and never breaks the page that called it.
--                                  Every hook in the shared files goes through it (or TCF.SkinTry, for a helper with
--                                  its own classic code to fall back on when the skin's part fails).
--   TCF:SkinMark(frame, "kind")    says what a frame is where it is made, so a skin doesn't have to guess it from
--                                  its text or its textures: "primary" (a page's main action), "close" (a close
--                                  button), "plain" (leave this frame and what is in it as it is).
--   TCF:SkinApply(root)            restyles what the shared helpers didn't make, once per frame (see the walker).
local ADDON, TCF = ...

TCF.SKINS = TCF.SKINS or {}
TCF.SKIN_ORDER = TCF.SKIN_ORDER or {}
local CLASSIC = { key = "classic", name = "Classic" }
TCF.SKINS.classic = CLASSIC
TCF.SKIN_ORDER[#TCF.SKIN_ORDER + 1] = "classic"

function TCF:RegisterSkin(s)
  if type(s) ~= "table" or type(s.key) ~= "string" or s.key == "" then return end
  if not TCF.SKINS[s.key] then TCF.SKIN_ORDER[#TCF.SKIN_ORDER + 1] = s.key end
  TCF.SKINS[s.key] = s
end

-- a saved or typed key that names a skin we have ("Forged" works as well as "forged"), or nil
local function known(k)
  if type(k) ~= "string" then return nil end
  k = k:lower():gsub("^%s+", ""):gsub("%s+$", "")
  return TCF.SKINS[k] and k or nil
end
TCF.SkinKnown = known

-- the skin in use: once the window is built, the one it was built with (a new choice waits for the reload). A saved
-- key we don't know (an old or mistyped one) is classic.
function TCF:Skin()
  if TCF.skinActive then return TCF.skinActive end
  local db = TCF.db
  local k = known(db and db.ui and db.ui.skin)
  return (k and TCF.SKINS[k]) or CLASSIC
end
function TCF:SkinKey() return self:Skin().key end
function TCF:IsClassicSkin() return self:Skin() == CLASSIC end

-- a skin's error: kept in TCF.skinErrors and shown once per place in the game's error frame, never thrown into the
-- page that called the hook
TCF.skinErrors = TCF.skinErrors or {}
local reported = {}
function TCF:SkinError(where, err)
  local msg = "TapCatForever look (" .. tostring(where) .. "): " .. tostring(err)
  local list = TCF.skinErrors
  if #list < 50 then list[#list + 1] = msg end
  if reported[where] then return end
  reported[where] = true
  local h = geterrorhandler and geterrorhandler()
  if type(h) == "function" then pcall(h, msg) end
end
local function safe(where, f, ...)
  local ok, err = pcall(f, ...)
  if not ok then TCF:SkinError(where, err) end
  return ok
end

-- called at the top of TCF:CreateWindow: fixes the skin for this session and lets it set itself up (fonts, backdrops).
-- A skin that fails to set itself up falls back to classic for the session.
function TCF:ActivateSkin()
  if TCF.skinActive then return TCF.skinActive end
  local s = self:Skin()
  TCF.skinActive = s
  if s ~= CLASSIC and s.Activate then
    local ok, err = pcall(s.Activate, s)
    if not ok then TCF:SkinError("Activate", err); s = CLASSIC; TCF.skinActive = CLASSIC end
  end
  return s
end

-- Settings and the slash command: save the choice and reload (the window is built with one skin)
function TCF:SetSkin(key)
  key = known(key) or "classic"
  if not (TCF.db and TCF.db.ui) then return end
  TCF.db.ui.skin = key
  if (TCF.skinActive and TCF.skinActive.key or "classic") == key then return end
  if ReloadUI then ReloadUI() end
end

-- /tcf skin [name]: with a name, that look; without one, which look is on and which there are
function TCF:SkinCommand(arg)
  arg = type(arg) == "string" and arg:gsub("^%s+", ""):gsub("%s+$", "") or ""
  local names = {}
  for _, k in ipairs(TCF.SKIN_ORDER) do names[#names + 1] = k end
  if arg == "" then
    self:Print("Window look: " .. (self:Skin().name or self:SkinKey()) .. ". Looks: " .. table.concat(names, ", ") ..
      ". Type /tcf skin and a look's name to change it.", true)
    return
  end
  local k = known(arg)
  if not k then
    self:Print("There is no look called " .. arg .. ". Looks: " .. table.concat(names, ", ") .. ".", true)
    return
  end
  self:SetSkin(k)
end

---------------------------------------------------------------- hooks and marks
-- TCF.SkinHook("Name", ...): the skin's hooks.Name, or its Name field, with the arguments (nothing in classic)
function TCF.SkinHook(name, ...)
  local s = TCF.skinActive
  if not s or s == CLASSIC then return end
  local h = (s.hooks and s.hooks[name]) or s[name]
  if type(h) ~= "function" then return end
  local ok, a, b, c = pcall(h, ...)
  if not ok then TCF:SkinError(name, a); return end
  return a, b, c
end

-- TCF.SkinTry("Name", ...): the same, for a helper that has its own classic code to fall back on: true (and the hook's
-- answers) when the skin's hook ran without an error, false when there is none or it failed (the error is reported)
function TCF.SkinTry(name, ...)
  local s = TCF.skinActive
  if not s or s == CLASSIC then return false end
  local h = (s.hooks and s.hooks[name]) or s[name]
  if type(h) ~= "function" then return false end
  local ok, a, b, c = pcall(h, ...)
  if not ok then TCF:SkinError(name, a); return false end
  return true, a, b, c
end

-- TCF:SkinMark(frame, kind[, on]): what the frame is, said where it is made (see the top of this file). Returns the
-- frame, so a maker can write `return TCF:SkinMark(b, "primary")`.
function TCF:SkinMark(f, kind, on)
  local s = TCF.skinActive
  if type(f) ~= "table" or not s or s == CLASSIC or type(kind) ~= "string" then return f end
  if on == nil then on = true end
  local m = rawget(f, "tcfMarks")
  if not m then m = {}; f.tcfMarks = m end
  m[kind] = on and true or nil
  if s.Mark then safe("Mark " .. kind, s.Mark, f, kind, on and true or false) end
  return f
end
function TCF.SkinMarked(f, kind)
  local m = type(f) == "table" and rawget(f, "tcfMarks")
  return m and m[kind] or false
end

---------------------------------------------------------------- the walker
-- Skins restyle what the shared helpers don't make (check boxes, edit boxes, status bars, font strings made with
-- CreateFontString directly) by walking the window's frames: TCF:SkinApply(root) calls skin.SkinFrame(f) once for
-- each frame and skin.SkinRegion(r) once for each texture or font string under root. It runs after the window is
-- built, when a tab is selected and (at most four times a second, only while the window is shown) after the window
-- refreshes, so pages that build their rows later are covered too.
--
-- Cost: each frame is restyled once (__skinned). A later walk only asks each frame how many children and regions it
-- has (two cheap calls), looks at its regions again only when it has new ones, and keeps its list of children until
-- the count changes. A frame marked "plain" (and everything under it) is left alone.
local function walk(s, f, depth)
  if depth > 40 or type(f) ~= "table" then return end
  local m = rawget(f, "tcfMarks")
  if m and m.plain then return end
  if not rawget(f, "__skinned") then
    f.__skinned = true
    if s.SkinFrame then safe("SkinFrame", s.SkinFrame, f) end
  end
  if s.SkinRegion and f.GetRegions then
    local n = f.GetNumRegions and f:GetNumRegions()
    if n == nil or n ~= rawget(f, "__skinNR") then
      f.__skinNR = n
      local regs = { f:GetRegions() }
      for i = 1, #regs do
        local r = regs[i]
        if type(r) == "table" and not rawget(r, "__skinned") then
          r.__skinned = true
          safe("SkinRegion", s.SkinRegion, r, f)
        end
      end
    end
  end
  if f.GetChildren then
    local n = f.GetNumChildren and f:GetNumChildren()
    if n == 0 then return end
    local kids = rawget(f, "__skinKids")
    if n == nil or not kids or #kids ~= n then
      kids = { f:GetChildren() }
      if n ~= nil then f.__skinKids = kids end
    end
    for i = 1, #kids do walk(s, kids[i], depth + 1) end
  end
end
TCF.skinWalks = 0   -- (how many walks ran: the tests count them)
function TCF:SkinApply(root)
  local s = TCF.skinActive
  if not s or s == CLASSIC or type(root) ~= "table" then return end
  if not (s.SkinFrame or s.SkinRegion) then return end
  TCF.skinWalks = TCF.skinWalks + 1
  walk(s, root, 0)
end
-- a cheap call for a refresh: nothing while the window is hidden; walks at most every 0.25 s. A refresh that comes
-- sooner leaves one walk waiting (a single C_Timer.After, at most one at a time), so rows it made are restyled a
-- moment later; the wait does nothing if the window was closed meanwhile.
local lastWalk, waiting = -1, false
function TCF:SkinApplySoon(root)
  local s = TCF.skinActive
  if not s or s == CLASSIC or type(root) ~= "table" then return end
  if root.IsVisible and not root:IsVisible() then return end
  if s.OnRefresh then safe("OnRefresh", s.OnRefresh, root) end
  local now = GetTime and GetTime() or 0
  if now >= lastWalk and now - lastWalk < 0.25 then
    if not waiting and C_Timer and C_Timer.After then
      waiting = true
      C_Timer.After(0.25 - (now - lastWalk), function()
        waiting = false
        if root.IsVisible and not root:IsVisible() then return end
        lastWalk = GetTime and GetTime() or 0
        TCF:SkinApply(root)
      end)
    end
    return
  end
  lastWalk = now
  self:SkinApply(root)
end

-- a font object name remapped by the skin (GameFontNormal -> the skin's own), for the shared Text helper
function TCF:SkinFont(font)
  local s = TCF.skinActive
  if not s or not s.fonts or not font then return font end
  if type(font) == "string" then return s.fonts[font] or font end
  local n = font.GetName and font:GetName()
  return (n and s.fonts[n]) or font
end

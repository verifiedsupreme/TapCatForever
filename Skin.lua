-- TapCatForever: window skins (the look of the main window and its pages; the systems are the same in every skin).
--
-- TCF.SKINS.classic is empty: every hook in the shared helpers (UI.lua Panel, Text, Button, GearButton, the window,
-- UI_Window.lua's layout, the Casino sign, Adventure's numbers...) falls back to the look the addon always had when
-- the skin has no entry for it. Other skins (Skin_<key>.lua) register themselves with TCF:RegisterSkin.
--
-- The skin is db.ui.skin ("classic" by default), chosen in Settings or with /tcf skin <key>, and takes effect after a
-- reload: it is read once, when the main window is first built (TCF:ActivateSkin, from TCF:CreateWindow).
local ADDON, TCF = ...

TCF.SKINS = TCF.SKINS or {}
TCF.SKIN_ORDER = TCF.SKIN_ORDER or {}
local CLASSIC = { key = "classic", name = "Classic" }
TCF.SKINS.classic = CLASSIC
TCF.SKIN_ORDER[#TCF.SKIN_ORDER + 1] = "classic"

function TCF:RegisterSkin(s)
  if not TCF.SKINS[s.key] then TCF.SKIN_ORDER[#TCF.SKIN_ORDER + 1] = s.key end
  TCF.SKINS[s.key] = s
end

-- the skin in use: once the window is built, the one it was built with (a new choice waits for the reload)
function TCF:Skin()
  if TCF.skinActive then return TCF.skinActive end
  local db = TCF.db
  local k = db and db.ui and db.ui.skin
  return (k and TCF.SKINS[k]) or CLASSIC
end
function TCF:SkinKey() return self:Skin().key end
function TCF:IsClassicSkin() return self:Skin() == CLASSIC end

-- called at the top of TCF:CreateWindow: fixes the skin for this session and lets it set itself up (fonts, backdrops)
function TCF:ActivateSkin()
  if TCF.skinActive then return TCF.skinActive end
  local s = self:Skin()
  TCF.skinActive = s
  if s.Activate then s:Activate() end
  return s
end

-- Settings and the slash command: save the choice and reload (the window is built with one skin)
function TCF:SetSkin(key)
  key = (key and TCF.SKINS[key]) and key or "classic"
  if not (TCF.db and TCF.db.ui) then return end
  TCF.db.ui.skin = key
  if (TCF.skinActive and TCF.skinActive.key or "classic") == key then return end
  if ReloadUI then ReloadUI() end
end

---------------------------------------------------------------- the walker
-- Skins restyle what the shared helpers don't make (check boxes, edit boxes, status bars, font strings made with
-- CreateFontString directly) by walking the window's frames: TCF:SkinApply(root) calls skin.SkinFrame(f) once for
-- each frame and skin.SkinRegion(r) once for each texture or font string under root. It runs after the window is
-- built, when a tab is selected and (at most four times a second) after the window refreshes, so pages that build
-- their rows later are covered too.
local function walk(s, f, depth)
  if depth > 40 then return end
  if not f.__skinned then
    f.__skinned = true
    if s.SkinFrame then s.SkinFrame(f) end
  end
  if s.SkinRegion and f.GetRegions then
    local regs = { f:GetRegions() }
    for i = 1, #regs do
      local r = regs[i]
      if r and not r.__skinned then r.__skinned = true; s.SkinRegion(r, f) end
    end
  end
  if f.GetChildren then
    local kids = { f:GetChildren() }
    for i = 1, #kids do local k = kids[i]; if k then walk(s, k, depth + 1) end end
  end
end
function TCF:SkinApply(root)
  local s = TCF.skinActive
  if not s or s == CLASSIC or not root then return end
  if not (s.SkinFrame or s.SkinRegion) then return end
  walk(s, root, 0)
end
-- a cheap call for a refresh: walks at most every 0.25 s
local lastWalk = -1
function TCF:SkinApplySoon(root)
  local s = TCF.skinActive
  if not s or s == CLASSIC then return end
  if s.OnRefresh then s.OnRefresh(root) end
  local now = GetTime and GetTime() or 0
  if now - lastWalk < 0.25 then return end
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

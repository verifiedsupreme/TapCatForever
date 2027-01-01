-- TapCatForever: window looks (skins). The classic look is the default and the empty skin: every hook in the
-- shared helpers (UI.lua Panel, Text, Button, GearButton; UI_Window.lua layout; UI_Casino.lua sign; UI_Adventure.lua
-- numbers) asks the skin first and falls back to today's code when the skin has nothing to say.
-- db.ui.skin picks the look ("classic" unless changed); /tcf skin <key> or the Settings row switch it (a reload).
local ADDON, TCF = ...

TCF.SKINS = TCF.SKINS or {}
TCF.SKINS.classic = TCF.SKINS.classic or { key = "classic", name = "Classic" }
TCF.SKIN_ORDER = TCF.SKIN_ORDER or { "classic" }

-- the skin in use: the one picked when the window was built (TCF.SKIN), else the saved choice
function TCF:Skin()
  if TCF.SKIN then return TCF.SKIN end
  local db = TCF.db
  local k = db and db.ui and db.ui.skin
  return (k and TCF.SKINS[k]) or TCF.SKINS.classic
end

function TCF:SkinKey() return self:Skin().key or "classic" end
function TCF:SkinOn() return self:Skin().key ~= "classic" end

-- fixed for the session when the window is built (the window is built once, on first open)
function TCF:SkinActivate()
  TCF.SKIN = nil
  local S = TCF:Skin()
  TCF.SKIN = S
  if S.Activate and not S.activated then S.activated = true; S:Activate() end
  return S
end

-- switch looks: saved, then the interface reloads (every frame is built again in the new look)
function TCF:SetSkin(key)
  if not (self.db and self.db.ui) then return end
  if not (key and TCF.SKINS[key]) then key = "classic" end
  self.db.ui.skin = key
  if ReloadUI then ReloadUI() end
end

TCF.UI = TCF.UI or {}

-- call the skin's hook name(obj, ...) if it has one; returns what the hook returns (nil: do the classic thing)
function TCF.UI.SkinHook(name, ...)
  local S = TCF:Skin()
  local f = S[name]
  if f then return f(S, ...) end
end

-- a GameFont* name (or font object) as the skin draws it: its own font object, or the name unchanged
function TCF.UI.Font(font)
  local S = TCF:Skin()
  if S.Font then return S:Font(font) or font end
  return font
end

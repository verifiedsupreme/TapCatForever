-- TapCatForever: window looks (skins). The classic look is the default and the empty skin: every
-- hook in the shared UI helpers (UI.lua Panel, Text, Button, GearButton; the window frame) falls
-- back to the code as it was when the skin is "classic". Another look (db.ui.skin, /tcf skin <key>)
-- is picked when the window is first built, so a change takes a /reload.
local ADDON, TCF = ...

TCF.SKINS = TCF.SKINS or {}
local CLASSIC = { key = "classic", name = "Classic" }
TCF.SKINS.classic = CLASSIC
TCF.SKIN_ORDER = TCF.SKIN_ORDER or { "classic" }

function TCF:Skin()
  if self.SKIN then return self.SKIN end
  local db = self.db
  if not db then return CLASSIC end
  local k = db.ui and db.ui.skin
  local S = TCF.SKINS[k] or CLASSIC
  self.SKIN = S
  if S.Init and not S.ready then S.ready = true; S:Init() end
  return S
end
-- (the window is built lazily: the look is read again right before it is)
function TCF:ResetSkin() self.SKIN = nil; return self:Skin() end
function TCF:SkinKey() return self:Skin().key end
function TCF:IsSkin(k) return self:Skin().key == k end

-- a font name (GameFontNormal ...) as the look draws it
function TCF:SkinFont(font)
  local S = self:Skin()
  if type(font) == "string" and S.fonts then return S.fonts[font] or font end
  return font
end

-- /tcf skin <key> and the Settings row: remember the look and reload
function TCF:SetSkin(k)
  if not (self.db and self.db.ui) then return end
  if not TCF.SKINS[k] then k = "classic" end
  self.db.ui.skin = k
  if ReloadUI then ReloadUI() end
end

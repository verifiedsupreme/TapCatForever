-- TapCatForever: window looks (skins). The classic look is the default and changes nothing: every hook in the
-- shared UI helpers (UI.lua Panel, Text, Button, GearButton; the window's layout in UI_Window.lua) asks
-- TCF:Skin() and falls back to today's code when the skin has no entry for it. Another look (Skin_neon.lua)
-- registers a table with its colours, fonts, backdrops and builders.
--
-- db.ui.skin picks the look ("classic" unless chosen in Settings or with /tcf skin <key>); it is read when the
-- player logs in and again when the main window is first built, so a new look needs a /reload.
local ADDON, TCF = ...

TCF.SKINS = TCF.SKINS or {}
TCF.SKIN_ORDER = TCF.SKIN_ORDER or {}

function TCF.RegisterSkin(S)
  if not (S and S.key) then return end
  if not TCF.SKINS[S.key] then TCF.SKIN_ORDER[#TCF.SKIN_ORDER + 1] = S.key end
  TCF.SKINS[S.key] = S
end
TCF.RegisterSkin({ key = "classic", name = "Classic" })

-- the look in use (the classic one until the saved choice is read)
function TCF:Skin() return TCF.SKIN or TCF.SKINS.classic end

-- reads db.ui.skin and makes that look the one in use. A look that fails to set itself up (its Init errors,
-- say a font file the client can't read) falls back to the classic one.
function TCF:SetSkinFromDB()
  local ui = self.db and self.db.ui
  local key = ui and ui.skin or "classic"
  local S = TCF.SKINS[key] or TCF.SKINS.classic
  if S.Init and not S.ready then
    S.ready = true
    local ok, err = pcall(S.Init, S)
    if not ok then S.failed = err or true end
  end
  if S.failed then S = TCF.SKINS.classic end
  TCF.SKIN = S
  -- the shared backdrops follow the look (UI.lua keeps the classic ones as CLASSIC_BACKDROP_*)
  local U = TCF.UI
  if U and U.CLASSIC_BACKDROP_PANEL then
    U.BACKDROP_PANEL = (S.backdrops and S.backdrops.panel) or U.CLASSIC_BACKDROP_PANEL
    U.BACKDROP_DIALOG = (S.backdrops and S.backdrops.dialog) or U.CLASSIC_BACKDROP_DIALOG
  end
  return S
end

-- a font object's name in the look in use ("GameFontNormal" stays itself in the classic look)
function TCF.SkinFont(name)
  local S = TCF.SKIN
  local f = S and S.fonts and name and S.fonts[name]
  return f or name
end

-- the saved choice; takes effect after a /reload (the window is built once)
function TCF:SetSkinKey(key)
  if not (key and TCF.SKINS[key]) then key = "classic" end
  if self.db and self.db.ui then self.db.ui.skin = key end
  return key
end

local ev = CreateFrame("Frame")
ev:RegisterEvent("PLAYER_LOGIN")
ev:SetScript("OnEvent", function() if TCF.db then TCF:SetSkinFromDB() end end)

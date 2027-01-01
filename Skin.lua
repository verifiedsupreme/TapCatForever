-- TapCatForever: window looks (skins). db.ui.skin picks one; "classic", the default, is the window as it has
-- always been, and every hook for a look (in UI.lua, UI_Window.lua and the page files) does nothing for it.
-- A look is a table in TCF.SKINS (Skin_<key>.lua) and only changes how things are drawn: the same frames,
-- pages, text and systems, in its own colours, fonts and art. The look is picked when the window is first
-- built (it is built once, on first open), so switching looks reloads the interface.
--
-- What a look can give (every field optional):
--   name          shown on its Settings button
--   navW          the width of a sidebar left of the window's columns (the window grows by it)
--   fonts         { GameFontNormal = <font object>, ... }: the game fonts it draws in its own
--   Panel(f, a)   after UI.Panel made a panel
--   Button(...)   makes UI.Button's button itself (same arguments, must behave the same)
--   GearButton(b) after UI.GearButton made a gear square
--   Bar(bar)      a status bar the pages made (health, XP, skill)
--   Begin()       before the window is built;  Finish(win) after it (and every part that adds to it) is built
--   OnLayout(win, mode)  after the window's layout was applied (full, narrow, compact)
--   CasinoSign(sign, parts), AdventureScene(scene, slots), ModelBox(box), Float(fs, big) and
--   Walk(root): the places named by the hooks in those files
local ADDON, TCF = ...

TCF.SKINS = TCF.SKINS or {}
TCF.SKINS.classic = TCF.SKINS.classic or { key = "classic", name = "Classic" }
TCF.SKIN_ORDER = TCF.SKIN_ORDER or { "classic" }

function TCF:Skin() return TCF.SKIN or TCF.SKINS.classic end

-- the look in use when it is not the classic one (nil for classic): what the hooks ask
function TCF.SkinOn()
  local S = TCF.SKIN
  if S and S.key ~= "classic" then return S end
  return nil
end

-- the saved choice, once the saved variables are in (the window asks before it is built)
function TCF:PickSkin()
  local ui = TCF.db and TCF.db.ui
  local key = ui and ui.skin or "classic"
  local S = TCF.SKINS[key] or TCF.SKINS.classic
  if TCF.SKIN ~= S then
    TCF.SKIN = S
    if S.Init and not S.inited then S.inited = true; S:Init() end
  end
  return S
end

-- a font name a look draws in its own font (or the name as it was)
function TCF.SkinFont(font)
  local S = TCF.SKIN
  local map = S and S.fonts
  if map and font then
    local k = type(font) == "string" and font or (font.GetName and font:GetName())
    return (k and map[k]) or font
  end
  return font
end

-- switching: saved, then the interface reloads so the window is built again in the new look
function TCF:SetSkin(key)
  key = (key and TCF.SKINS[key]) and key or "classic"
  local ui = TCF.db and TCF.db.ui
  if not ui then return end
  if (ui.skin or "classic") == key then return end
  ui.skin = key
  if TCF.window and ReloadUI then ReloadUI() end
end

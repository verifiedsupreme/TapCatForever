-- TapCatForever: window looks (skins). The classic look is the default and draws exactly as before:
-- every hook in the shared helpers (UI.lua Panel, Text, Button, the window's layout in UI_Window.lua,
-- a few page builders) asks TCF:Skin() and does nothing when the skin leaves that part out. A skin
-- file (Skin_banner.lua) adds itself with TCF.AddSkin. The look is chosen in Settings or with
-- /tcf skin <key>, saved in db.ui.skin, and read when the window is first built (a reload switches it).
local ADDON, TCF = ...

TCF.SKINS = TCF.SKINS or {}
TCF.SKIN_LIST = TCF.SKIN_LIST or {}
function TCF.AddSkin(s)
  if not TCF.SKINS[s.key] then TCF.SKIN_LIST[#TCF.SKIN_LIST + 1] = s end
  TCF.SKINS[s.key] = s
  return s
end
TCF.AddSkin({ key = "classic", name = "Classic" })

-- the look in use: picked once the saved settings are loaded (before that, classic, not remembered)
function TCF:Skin()
  local s = TCF.SKIN
  if s then return s end
  local db = TCF.db
  if not (db and db.ui) then return TCF.SKINS.classic end
  s = TCF.SKINS[db.ui.skin or "classic"] or TCF.SKINS.classic
  TCF.SKIN = s
  if s.Init then s:Init() end
  return s
end

function TCF:SkinKey() return self:Skin().key end

-- choose a look (a reload applies it everywhere)
function TCF:SetSkin(key)
  if not (key and TCF.SKINS[key]) then key = "classic" end
  if not (self.db and self.db.ui) then return end
  self.db.ui.skin = key
  if ReloadUI then ReloadUI() end
end

-- a font object's name in this look (the same name in the classic look)
function TCF:SkinFont(name)
  local S = self:Skin()
  return (name and S.fonts and S.fonts[name]) or name
end

-- how much wider the window is for a side navigation column (0 in the classic look)
function TCF:SkinNavW(mode)
  local S = self:Skin()
  return (S.NavW and S:NavW(mode)) or 0
end

-- Once every file has loaded, the window's builder gets one more step at the very end (after the other
-- files' additions to it): the look dresses what was built.
local ev = CreateFrame("Frame")
ev:RegisterEvent("ADDON_LOADED")
ev:SetScript("OnEvent", function(self, _, name)
  if name ~= ADDON then return end
  self:UnregisterEvent("ADDON_LOADED")
  local create = TCF.CreateWindow
  if not create then return end
  function TCF:CreateWindow(...)
    local r = create(self, ...)
    local win, S = self.window, self:Skin()
    if win and S.AfterWindow and not win.skinDressed then
      win.skinDressed = true
      S:AfterWindow(win)
    end
    return r
  end
end)

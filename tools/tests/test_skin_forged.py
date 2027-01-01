# The window looks (Skin.lua, Skin_forged.lua): "classic" is the default and leaves the window as it was (no skin
# table, no sidebar); "forged" opens the window with its sidebar, header and page title, every tab and the compact
# window open with it without a Lua error, the sidebar follows the chosen tab, and the Settings "Look" buttons and
# /tcf skin save the choice (a reload applies it).
PRE = r'''
local T = TapCatForever
local fails = {}
local function ck(c, m) if not c then fails[#fails + 1] = tostring(m) end end
'''

def run(lua, body, what):
    r = lua.execute(PRE + body + "\nreturn table.concat(fails, '\\n')")
    if r: raise AssertionError(what + ":\n" + r)

CLASSIC = r'''
ck(T.db.ui.skin == "classic", "classic is the default look")
T:ToggleWindow(); local win = T.window
ck(T.skinActive == nil or (T.skinActive.key == "classic" and T.skinActive.Panel == nil and T.skinActive.WindowFrame == nil), "classic: no skin hooks")
ck(win.skinNav == nil and win.navButtons == nil, "classic: no sidebar")
ck(T:SkinKey() == "classic", "SkinKey says classic")
'''

FORGED = r'''
T.db.ui.skin = "forged"
T:ToggleWindow(); local win = T.window
ck(T.skinActive and T.skinActive.key == "forged", "forged: the skin is on")
ck(win.skinNav and win.navButtons, "forged: the sidebar is built")
local n = 0
for i = 1, 20 do
  if win.tabButtons[i] then
    local ok, e = pcall(function() win:SelectTab(i); win:Refresh(); for _ = 1, 3 do _update(0.1) end end)
    ck(ok, "tab " .. i .. ": " .. tostring(e))
    n = n + 1
    local nb = win.navButtons[i]
    if nb then ck(nb.selected, "tab " .. i .. ": its sidebar row is lit") end
  end
end
ck(n >= 10, "every tab opened (" .. n .. ")")
for _, m in ipairs({ true, false }) do
  local ok, e = pcall(function() win:SetCompact(m); win:Refresh(); _update(0.1) end)
  ck(ok, "compact " .. tostring(m) .. ": " .. tostring(e))
end
-- the choice is saved; a reload applies it
local reloads = 0
local rl = ReloadUI; ReloadUI = function() reloads = reloads + 1 end
T:SetSkin("classic")
ck(T.db.ui.skin == "classic" and reloads == 1, "SetSkin saves the look and reloads")
T:SetSkin("forged")
ck(T.db.ui.skin == "forged" and reloads == 1, "the look the window already has: saved, no reload")
T:SetSkin("nonsense")
ck(T.db.ui.skin == "classic", "an unknown look falls back to classic")
ReloadUI = rl
'''

def check(seed, load_addon):
    run(load_addon(), CLASSIC, "classic")
    run(load_addon(), FORGED, "forged")

# The window looks (Skin.lua, Skin_forged.lua): "classic" is the default and leaves the window as it was (no skin
# table, no sidebar, none of the Forged art or fonts); "forged" opens the window with its sidebar, header and page
# title. Checked here:
#   - every tab, every sub-view (Adventure's Abilities and Expeditions, each Professions view, each Casino game and
#     Party Games, the Quests tab's Darkmoon Faire side) and every popup opens in Forged, in the full, narrow and
#     compact windows, without a Lua error and without a skin error (TCF.skinErrors), and nothing fails in Forged
#     that doesn't fail in classic; the sidebar row follows the chosen tab
#   - the hooks' contract: TCF.SkinHook and TCF:SkinMark do nothing in classic; a skin error is kept and reported, never
#     thrown into the page; a skin that can't set itself up leaves the window classic; a page's main action is the
#     one the page marks (not a guess from its words), a mark can be taken back, and a marked close button is ours
#   - switching: the Settings "Look" buttons and /tcf skin save the choice (a reload applies it), /tcf skin alone
#     says which look is on, a name we don't know changes nothing, a saved key we don't know opens classic, and a
#     reload keeps the choice; switching back to classic leaves nothing of Forged (no Forged art, fonts or backdrops)
#   - every skin hook in the shared files goes through TCF.SkinHook or TCF.SkinTry; in classic nothing is
#     wrapped or hooked (the openers, the builders, GameTooltip), and a place that fails in both looks fails alike
import os

PRE = r'''
local T = TapCatForever
local fails = {}
local function ck(c, m) if not c then fails[#fails + 1] = tostring(m) end end
'''

SER = r'''
function _ser(v)
  local t = type(v)
  if t == "string" then return string.format("%q", v) end
  if t == "number" or t == "boolean" then return tostring(v) end
  if t ~= "table" then return "nil" end
  local parts = {}
  for k, x in pairs(v) do
    local tk = type(k)
    if (tk == "string" or tk == "number") and type(x) ~= "function" then parts[#parts + 1] = "[" .. _ser(k) .. "]=" .. _ser(x) end
  end
  return "{" .. table.concat(parts, ",") .. "}"
end
function _dbString() setmetatable(TapCatForeverDB, nil); return _ser(TapCatForeverDB) end
'''

def run(lua, body, what):
    r = lua.execute(PRE + body + "\nreturn table.concat(fails, '\\n')")
    if r: raise AssertionError(what + ":\n" + r)

def boot(load_addon, db):
    lua = load_addon(login=False)
    lua.execute(SER)
    lua.execute("TapCatForeverDB = loadstring(%r)()" % ("return " + db))
    lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    return lua

# every tab, sub-view and popup, in the full, narrow and compact windows: returns the places that raised an error
TOUR = r'''
function _tour()
  local T = TapCatForever
  local errs, order = {}, {}
  local function try(name, f)
    local ok, e = pcall(f)
    if not ok then errs[name] = tostring(e); order[#order + 1] = name end
    pcall(_update, 0.1); pcall(_update, 0.1)
  end
  T.db.coins = math.max(T.db.coins or 0, 5e7)
  if not (T.window and T.window:IsShown()) then T:ToggleWindow() end
  local win = T.window
  local function pages(mode)
    for i = 1, 20 do
      if win.tabButtons[i] then try(mode .. " tab " .. i, function() win:SelectTab(i); win:Refresh() end) end
    end
    for _, v in ipairs({ "TAB_ABILITIES", "TAB_EXPEDITIONS" }) do
      if win[v] then try(mode .. " " .. v, function() win:SelectTab(win[v]); win:Refresh() end) end
    end
    if win.TAB_PROFESSIONS then
      for _, v in ipairs({ "main", "upg", "craft", "guild", "renown", "main" }) do
        try(mode .. " professions " .. v, function() win.profView = v; win:SelectTab(win.TAB_PROFESSIONS); win:Refresh() end)
      end
    end
    if win.TAB_CASINO then
      try(mode .. " casino", function() win:SelectTab(win.TAB_CASINO); win:Refresh() end)
      local cv = T.casinoView
      for _, v in ipairs({ "slots", "blackjack", "deathroll", "rps", "solitaire", "chess", "party", "casino" }) do
        if cv and cv.SetView then try(mode .. " casino " .. v, function() cv:SetView(v); win:Refresh() end) end
      end
    end
    if win.TAB_QUESTS then
      try(mode .. " the Faire", function() win:SelectTab(win.TAB_QUESTS); if T.ShowFaire then T:ShowFaire() end; win:Refresh() end)
      try(mode .. " back to quests", function() if T.HideFaire then T:HideFaire() end; win:Refresh() end)
    end
  end
  local it
  for _, x in ipairs(T.ITEM_LIST or {}) do if x.slot == "head" then it = x; break end end
  local POPUPS = {
    { "the Compendium", function() T:ToggleCompendium(); T:ToggleCompendium() end },
    { "the Treasure Bag", function() T:ToggleBag(); T:ToggleBag() end },
    { "companions", function() T:ToggleCompanions(); T:ToggleCompanions() end },
    { "commissions", function() T:ToggleCommissions(); T:ToggleCommissions() end },
    { "the Hall of Renown", function() T:ToggleHall(); T:ToggleHall() end },
    { "the quartermaster", function() T:ToggleQuartermaster(); T:ToggleQuartermaster() end },
    { "the dye vats", function() T:ToggleDyeVat(); T:ToggleDyeVat() end },
    { "the forge", function() T:ToggleForge(); T:ToggleForge() end },
    { "the title picker", function() T:OpenTitlePicker() end },
    { "a loot reveal", function() T:ShowLootReveal(it, true, 0, "Found") end },
    { "patch notes", function() T:ShowPatchNotes() end },
    { "the news", function() T:ShowNewsPopup() end },
    { "the welcome tour", function() T:ShowWelcome() end },
    { "feedback", function() T:ShowFeedback() end },
    { "Discord", function() T:ShowDiscord() end },
    { "the cat family", function() T:ShowCatFamily() end },
    { "the chess board", function() T:OpenChess() end },
    { "the mine", function() T:OpenMine() end },
    { "a chest", function() T:OpenChest("basic") end },
  }
  pages("full")
  for _, p in ipairs(POPUPS) do try("popup " .. p[1], p[2]) end
  try("narrow", function() win:SetPaneShown(false); win:Refresh() end)
  pages("narrow")
  try("full again", function() win:SetPaneShown(true); win:Refresh() end)
  try("compact", function() win:SetCompact(true); win:Refresh() end)
  pages("compact")
  for _, p in ipairs(POPUPS) do try("compact popup " .. p[1], p[2]) end
  try("compact off", function() win:SetCompact(false); win:Refresh() end)
  try("hide", function() win:Hide() end)
  try("show", function() win:Show(); win:Refresh() end)
  return errs, order
end
'''

FORGED_ART = r'''
function _forgedTrace()
  local n = 0
  for p in pairs(_textures) do if p:lower():find("skin\\forged", 1, true) then n = n + 1 end end
  for k in pairs(_G) do if type(k) == "string" and k:find("^TCFForged") then n = n + 1 end end
  return n
end
'''

CLASSIC = r'''
ck(T.db.ui.skin == "classic", "classic is the default look")
T:ToggleWindow(); local win = T.window
ck(T.skinActive == nil or (T.skinActive.key == "classic" and T.skinActive.Panel == nil and T.skinActive.WindowFrame == nil), "classic: no skin hooks")
ck(win.skinNav == nil and win.navButtons == nil and win.skinBand == nil and win.skinStatCard == nil, "classic: no sidebar, title band or stat card")
ck(T:SkinKey() == "classic", "SkinKey says classic")
ck(T.UI.BACKDROP_PANEL and not tostring(T.UI.BACKDROP_PANEL.bgFile or ""):find("forged"), "classic: the shared backdrops are WoW's")
-- the hooks do nothing
local b = CreateFrame("Button")
ck(T:SkinMark(b, "primary") == b and rawget(b, "tcfMarks") == nil, "classic: SkinMark leaves the frame as it is")
ck(T.SkinHook("Stats", win, {}, 1, 2, 3) == nil and T.SkinHook("Nothing") == nil, "classic: SkinHook does nothing")
local walks = T.skinWalks
T:SkinApply(win); T:SkinApplySoon(win)
ck(T.skinWalks == walks, "classic: the walker never runs")
-- the whole tour in classic: no Forged art or fonts anywhere
_classicErrs = _tour()
ck(_forgedTrace() == 0, "classic: nothing of Forged is used: " .. _forgedTrace())
ck(#T.skinErrors == 0, "classic: no skin errors: " .. tostring(T.skinErrors[1]))
ck(win.skinButtons and win.skinButtons.classic and win.skinButtons.forged, "the Settings Look row has Classic and Forged")
-- classic leaves the game's and the addon's functions alone: nothing wrapped, nothing hooked
local FG = T.SKINS.forged
ck(FG.popups.installed == nil and (FG.popups.wrapped == nil or next(FG.popups.wrapped) == nil), "classic: no opener is wrapped")
ck(FG.games.installed == nil and rawget(T.UI.Builders, "__fgWrapped") == nil, "classic: no page builder is wrapped")
ck(FG.pages.wrapped == nil, "classic: the patch notes opener is the addon's own")
ck(GameTooltip == nil or rawget(GameTooltip, "fgTipHooked") == nil, "classic: GameTooltip is not hooked")
for _, k in ipairs({ "ToggleBag", "ShowNotice", "ShowLootToast", "ShowPatchNotes", "ShowGearCompare", "ToggleCompendium" }) do
  ck(_origOpeners[k] == nil or T[k] == _origOpeners[k], "classic: TCF:" .. k .. " is the addon's own")
end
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
-- every tab, sub-view and popup, full, narrow and compact: nothing fails that doesn't fail in classic
local errs, order = _tour()
-- (a place that fails in classic too must fail the same way: a second fault only Forged has is not hidden by it)
local function same(e) return (tostring(e or ""):gsub("0x%x+", ""):gsub("table: %x+", "table")) end
for _, k in ipairs(order) do
  ck(_classicErrs[k] ~= nil and same(_classicErrs[k]) == same(errs[k]), "forged: " .. k .. ": " .. tostring(errs[k]) .. " (classic: " .. tostring(_classicErrs[k]) .. ")")
end
ck(#T.skinErrors == 0, "forged: no skin errors: " .. table.concat(T.skinErrors, " | "))
ck(_forgedTrace() > 0, "forged: the Forged art is used")
-- the stat card is filled from the numbers
win:SelectTab(win.TAB_GEAR); win:Refresh()
local card = win.skinStatCard
ck(card and card:IsShown() and card.tiles.Power.val:GetText() ~= nil and tostring(card.tiles.Crit.val:GetText()):find("%%$"), "the stat card shows the numbers")
ck(card and card.list[5].label:GetText() == "Daily streak" and tostring(card.list[5].val:GetText()):find("best"), "the stat card's list ends with the daily streak")
-- the hooks: an error in a skin hook is kept, never thrown
T.SKINS.forged.Boom = function() error("boom") end
local e0 = #T.skinErrors
local ok = pcall(T.SkinHook, "Boom", win)
ck(ok and #T.skinErrors == e0 + 1 and T.skinErrors[#T.skinErrors]:find("boom"), "a skin hook's error is kept, not thrown")
T.SKINS.forged.Boom = nil
-- a helper with its own classic code (UI.Panel, UI.Button): a failing skin part gives the classic one, and the error is kept
local FG = T.SKINS.forged
local rawPanel, rawButton = FG.Panel, FG.Button
FG.Panel = function() error("panel boom") end
FG.Button = function() error("button boom") end
local e1 = #T.skinErrors
local okP, pf = pcall(T.UI.Panel, win, 40, 20)
local okB, bf = pcall(T.UI.Button, win, "Try", 60, 20, function() end)
FG.Panel, FG.Button = rawPanel, rawButton
ck(okP and pf and okB and bf and bf.GetScript and bf:GetScript("OnClick") ~= nil, "a failing skin Panel or Button falls back to the classic one")
ck(#T.skinErrors == e1 + 2, "both failures are kept: " .. tostring(#T.skinErrors - e1))
-- every hook in the shared files goes through TCF.SkinHook or TCF.SkinTry (none is called straight)
ck(T.SkinTry and select(1, T.SkinTry("NoSuchHook")) == false, "SkinTry: no hook, nothing run")
T.skinErrors[e1 + 1], T.skinErrors[e1 + 2] = nil, nil
-- the main action is the one the page marks (the stand-in's buttons learn to be enabled and disabled first)
local M
do
  local idx = getmetatable(UIParent).__index
  for i = 1, 20 do local k, v = debug.getupvalue(idx, i); if k == "methods" then M = v end end
end
M.Enable = function(self) self._off = nil end
M.Disable = function(self) self._off = true end
M.IsEnabled = function(self) return not self._off end
local U = T.UI
local b = U.Button(win, "Open", 100, 22)
ck(not tostring(b.fgSet):find("^cta"), "a button's words don't make it the main action")
T:SkinMark(b, "primary")
ck(b.fgSet == "cta", "a marked button is the gold main action")
b:Disable(); ck(b.fgSet == "btn", "a disabled main action is plain")
b:Enable(); ck(b.fgSet == "cta", "and gold again when enabled")
T:SkinMark(b, "primary", false); ck(b.fgSet == "btn", "a mark can be taken back")
local best
for _, f in ipairs(_frames) do if f.fgButton and f.text == "Equip best" then best = f end end
if best then best.fgSet = nil; T.SKINS.forged.ButtonState(best) end
ck(best and T.SkinMarked(best, "primary") and best.fgSet == "cta", "the Gear page marks Equip best as its main action")
local c = CreateFrame("Button"); T:SkinMark(c, "close")
ck(c.fgClose, "a marked close button gets our X")
-- the choice is saved; a reload applies it
local reloads = 0
local rl = ReloadUI; ReloadUI = function() reloads = reloads + 1 end
T:SetSkin("classic")
ck(T.db.ui.skin == "classic" and reloads == 1, "SetSkin saves the look and reloads")
T:SetSkin("forged")
ck(T.db.ui.skin == "forged" and reloads == 1, "the look the window already has: saved, no reload")
T:SetSkin("nonsense")
ck(T.db.ui.skin == "classic" and reloads == 2, "an unknown look falls back to classic")
-- the Settings Look buttons
local sb = win.skinButtons
ck(sb and sb.forged and sb.classic, "the Settings Look row has Classic and Forged")
if sb and sb.forged then
  sb.forged.scripts.OnClick(sb.forged)
  ck(T.db.ui.skin == "forged" and reloads == 2, "Look: Forged saves it (already on: no reload)")
  sb.classic.scripts.OnClick(sb.classic)
  ck(T.db.ui.skin == "classic" and reloads == 3, "Look: Classic saves it and reloads")
end
-- /tcf skin
local slash = SlashCmdList.TAPCATFOREVER
local function said(txt, from) for i = from + 1, #_shown do if tostring(_shown[i]):find(txt, 1, true) then return true end end end
local shown = #_shown
slash("skin")
ck(T.db.ui.skin == "classic" and reloads == 3 and said("Window look: Forged", shown), "/tcf skin says which look is on")
shown = #_shown
slash("skin neon")
ck(T.db.ui.skin == "classic" and reloads == 3 and said("There is no look called neon", shown), "/tcf skin with a name we don't know changes nothing")
slash("skin Forged")
ck(T.db.ui.skin == "forged" and reloads == 3, "/tcf skin Forged: saved (already on: no reload)")
ReloadUI = rl
ck(T.SkinKnown("  FORGED ") == "forged" and T.SkinKnown("neon") == nil and T.SkinKnown(7) == nil, "SkinKnown reads a key")
_saved = _dbString()
'''

BROKEN = r'''
-- a skin that can't set itself up leaves the window classic
T:RegisterSkin({ key = "broken", name = "Broken", Activate = function() error("no art") end, WindowFrame = function() error("x") end })
T.db.ui.skin = "broken"
local ok, e = pcall(function() T:ToggleWindow() end)
ck(ok and T.window, "a broken skin: the window still opens: " .. tostring(e))
ck(T.skinActive and T.skinActive.key == "classic", "a broken skin: classic for the session")
ck(#T.skinErrors == 1 and tostring(T.skinErrors[1]):find("no art"), "a broken skin: the error is kept")
'''

RELOADED_FORGED = r'''
ck(T.db.ui.skin == "forged", "the choice survives a reload")
T:ToggleWindow()
ck(T.skinActive.key == "forged" and T.window.skinNav, "after the reload the window is Forged")
T.db.ui.skin = "classic"
_saved = _dbString()
'''

RELOADED_CLASSIC = r'''
ck(T.db.ui.skin == "classic", "classic survives a reload")
T:ToggleWindow(); local win = T.window
ck(T.skinActive.key == "classic" and win.skinNav == nil and win.navButtons == nil and win.skinBand == nil, "back to classic: no sidebar, no title band")
ck(not tostring(T.UI.BACKDROP_PANEL.bgFile or ""):find("forged"), "back to classic: WoW's backdrops")
_tour()
ck(_forgedTrace() == 0, "back to classic: nothing of Forged is used: " .. _forgedTrace())
'''

UNKNOWN = r'''
ck(T.db.ui.skin == "neon", "the save says neon")
ck(T:SkinKey() == "classic", "a saved look we don't know is classic")
T:ToggleWindow()
ck(T.skinActive.key == "classic" and T.window.skinNav == nil, "and the window opens classic")
'''

ORIG = r'''
_origOpeners = {}
for _, k in ipairs({ "ToggleBag", "ShowNotice", "ShowLootToast", "ShowPatchNotes", "ShowGearCompare", "ToggleCompendium" }) do
  _origOpeners[k] = rawget(TapCatForever, k)
end
'''

def shared_hooks_checked():
    """every skin hook the shared files call goes through TCF.SkinHook or TCF.SkinTry (a pcall that reports the
    error), never straight through the skin's table: a skin error must never break the page that called it"""
    import re, glob
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
    bad = []
    for fn in glob.glob(os.path.join(root, "*.lua")):
        if os.path.basename(fn).startswith("Skin"): continue
        for i, line in enumerate(open(fn, encoding="utf-8"), 1):
            if re.search(r"\b(SKIN|skinActive|S)\.(Panel|Button|ItemCell|GearButton|OnTab|WindowFrame|OnLayout|RoundTab|Scene|EnemySlot|FloatText|AbilityBar|AbilitySlot|CasinoSign|FaireSwitch|ShowcaseBox|Stats)\s*\(", line):
                bad.append("%s:%d" % (os.path.basename(fn), i))
    assert not bad, "skin hooks called straight (not through TCF.SkinHook or TCF.SkinTry): " + ", ".join(bad)

def check(seed, load_addon):
    shared_hooks_checked()
    lua = load_addon(login=False)
    lua.execute(ORIG)
    lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    lua.execute(TOUR + FORGED_ART)
    run(lua, CLASSIC, "classic")
    # the classic tour's failures (what the test stand-in can't do in either look), for the comparison
    classic_errs = dict(lua.eval("_classicErrs").items())
    lua2 = load_addon()
    lua2.execute(TOUR + FORGED_ART + SER)
    t = lua2.eval("{}")
    for k, v in classic_errs.items(): t[k] = v
    lua2.globals()._classicErrs = t
    run(lua2, FORGED, "forged")
    # a reload keeps forged; then classic, with nothing of Forged left
    lua3 = boot(load_addon, lua2.eval("_saved"))
    run(lua3, RELOADED_FORGED, "reloaded forged")
    lua4 = boot(load_addon, lua3.eval("_saved"))
    lua4.execute(TOUR + FORGED_ART)
    run(lua4, RELOADED_CLASSIC, "reloaded classic")
    # a saved look we don't know
    lua5 = load_addon()
    lua5.execute('TapCatForever.db.ui.skin = "neon"')
    run(lua5, UNKNOWN, "unknown look")
    run(load_addon(), BROKEN, "broken skin")
    print("skin looks section (classic untouched, every tab, sub-view and popup in Forged full, narrow and compact, "
          "the hooks' contract, the Look row, /tcf skin, reloads): all checks passed")

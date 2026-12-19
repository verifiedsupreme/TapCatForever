-- TapCatForever: a short welcome, shown once on first login (and from Settings or /tcf welcome).
-- Three pages: the logo with your tapping cat, a picture grid of what there is to do, and (1.7.11) the
-- TapCat Discord with its link and the thank you for joining (Discord.lua).
local ADDON, TCF = ...

local TILES = {
  { "INV_Helmet_08",        "Real gear",   "Every WoW item, drawn for your cat" },
  { "INV_Sword_04",         "Adventure",   "Fight through dungeons and raids" },
  { "INV_Misc_Map_01",      "Expeditions", "Send three cats out for loot" },
  { "Trade_Mining",         "Professions", "Gather materials and craft real gear or cosmetics" },
  { "INV_Box_02",           "Collect",     "Open chests for gear, skins and hats" },
  { "INV_Misc_GroupNeedMore", "Play with friends", "Friends with the addon in your group: taps count up to 50% more" },
}

function TCF:ShowWelcome()
  local f = self.welcome
  if not f then
    local U = TCF.UI
    f = CreateFrame("Frame", "TapCatForeverWelcome", UIParent, U.BT)
    f:SetSize(600, 380); f:SetPoint("CENTER")
    f:SetFrameStrata("DIALOG"); f:SetToplevel(true)
    f:EnableMouse(true); f:SetMovable(true); f:RegisterForDrag("LeftButton")
    f:SetScript("OnDragStart", f.StartMoving); f:SetScript("OnDragStop", f.StopMovingOrSizing)
    if f.SetBackdrop then f:SetBackdrop(U.BACKDROP_DIALOG) end
    tinsert(UISpecialFrames, "TapCatForeverWelcome")
    local close = CreateFrame("Button", nil, f, "UIPanelCloseButton"); close:SetPoint("TOPRIGHT", -6, -6)

    -- page 1: the logo and your cat, tapping away
    local p1 = CreateFrame("Frame", nil, f); p1:SetAllPoints()
    local logo = p1:CreateTexture(nil, "ARTWORK"); logo:SetSize(250, 250); logo:SetPoint("TOPLEFT", 26, -22)
    logo:SetTexture(TCF.ART_PATH .. "logo")
    local cat = TCF.CreateCat(p1, 170, { preview = true })
    cat.frame:SetPoint("TOPRIGHT", -70, -40)
    f.cat = cat
    local hello = U.Text(p1, "GameFontNormalHuge", "Meet your cat"); hello:SetPoint("TOP", cat.frame, "BOTTOM", 0, -6)
    -- (1.9.1) the line moves down under a long cape (Cat:Overflow); the logo, the box's edge and the close
    -- button are further off than anything a look draws
    cat.onLook = function(c)
      local oB = math.ceil(select(4, c:Overflow(false, true)))
      hello:ClearAllPoints(); hello:SetPoint("TOP", c.frame, "BOTTOM", 0, -6 - oB)
      c:SetRoom("Welcome", { bottom = 6 + oB, left = 360 - 276 }, { top = 40 - 12, right = 70 - 12 })   -- (the border is 12 px)
    end
    local line = U.Text(p1, "GameFontHighlight", "Every key you press, it taps too.\nTaps earn XP and TapCoins.")
    line:SetPoint("TOP", hello, "BOTTOM", 0, -8); line:SetWidth(240)
    local go1 = U.Button(p1, "Next", 120, 26, function() f:Page(2) end); go1:SetPoint("BOTTOMRIGHT", -24, 20)

    -- page 2: a picture grid of the things to do
    local p2 = CreateFrame("Frame", nil, f); p2:SetAllPoints(); p2:Hide()
    local t2 = U.Text(p2, "GameFontNormalHuge", "So much to do"); t2:SetPoint("TOP", 0, -24)
    for i, t in ipairs(TILES) do
      local col, row = (i - 1) % 3, math.floor((i - 1) / 3)
      local tile = U.Panel(p2, 176, 104, 0.9); tile:SetPoint("TOPLEFT", 22 + col * 188, -62 - row * 114)
      local ic = tile:CreateTexture(nil, "ARTWORK"); ic:SetSize(44, 44); ic:SetPoint("TOP", 0, -10); ic:SetTexture(TCF.Icon(t[1]))
      if t[2] == "Professions" then f.profIcon = ic end
      local name = U.Text(tile, "GameFontNormalLarge", t[2]); name:SetPoint("TOP", ic, "BOTTOM", 0, -4)
      local d = U.Text(tile, "GameFontHighlightSmall", t[3]); d:SetPoint("TOP", name, "BOTTOM", 0, -2); d:SetWidth(166)
    end
    local tip = U.Text(p2, "GameFontNormal", "Right-click your cat to open the window. Drag it to move it.")
    -- sits between the tiles and the buttons so nothing overlaps it
    tip:SetPoint("BOTTOM", 0, 58); tip:SetWidth(540)
    local back = U.Button(p2, "Back", 80, 26, function() f:Page(1) end); back:SetPoint("BOTTOMRIGHT", -154, 20)
    local go2 = U.Button(p2, "Next", 120, 26, function() f:Page(3) end); go2:SetPoint("BOTTOMRIGHT", -24, 20)

    -- page 3: the TapCat Discord, its link to copy and the thank you for joining
    local p3 = CreateFrame("Frame", nil, f); p3:SetAllPoints(); p3:Hide()
    local dIcon = p3:CreateTexture(nil, "ARTWORK"); dIcon:SetSize(84, 84); dIcon:SetPoint("TOP", 0, -26)
    dIcon:SetTexture(TCF.DISCORD_ICON or (TCF.ART_PATH .. "ic_discord"))
    local t3 = U.Text(p3, "GameFontNormalHuge", "Join the TapCat Discord"); t3:SetPoint("TOP", dIcon, "BOTTOM", 0, -10)
    local l3 = U.Text(p3, "GameFontHighlight", "Chat with other players, share your cats, and see what's coming next. Click the link, press Ctrl+C to copy it, then paste it into your browser.")
    l3:SetPoint("TOP", t3, "BOTTOM", 0, -8); l3:SetWidth(520)
    local box = CreateFrame("EditBox", nil, p3, "InputBoxTemplate")
    box:SetSize(360, 24); box:SetAutoFocus(false); box:SetPoint("TOP", l3, "BOTTOM", 0, -12)
    box.fixed = TCF.DISCORD_URL or ""; box:SetText(box.fixed); box:SetCursorPosition(0)
    box:SetScript("OnEscapePressed", function(s) s:ClearFocus() end)
    box:SetScript("OnTextChanged", function(s, user) if user then s:SetText(s.fixed); s:HighlightText() end end)
    box:SetScript("OnEditFocusGained", function(s) s:HighlightText() end)
    box:SetScript("OnMouseUp", function(s) s:SetFocus(); s:HighlightText() end)
    f.discordBox = box
    f.discordReward = U.Text(p3, "GameFontNormal", nil); f.discordReward:SetPoint("TOP", box, "BOTTOM", 0, -12); f.discordReward:SetWidth(520)
    f.discordClaim = U.Button(p3, "", 250, 26, function()
      if TCF.ClaimDiscordReward and TCF:ClaimDiscordReward() then f:Page(3) end
    end)
    f.discordClaim:SetPoint("BOTTOMLEFT", 24, 20)
    local back3 = U.Button(p3, "Back", 80, 26, function() f:Page(2) end); back3:SetPoint("BOTTOMRIGHT", -154, 20)
    local go3 = U.Button(p3, "Let's tap", 120, 26, function() f:Hide() end); go3:SetPoint("BOTTOMRIGHT", -24, 20)

    function f:Page(n)
      p1:SetShown(n == 1); p2:SetShown(n == 2); p3:SetShown(n == 3)
      if n == 1 then self.cat:SetFaceFor("happy", 1.5) end
      if n == 3 then
        local claimed = TCF.DiscordClaimed and TCF:DiscordClaimed()
        local nCaches = TCF.DISCORD_REWARD or 3
        self.discordReward:SetText(claimed and ("|cff66ff66Thanks for joining. Your " .. nCaches .. " Heroic Caches are in your Treasure Bag.|r")
          or string.format("A thank you for joining: |cffff8000%d Heroic Caches|r, once.", nCaches))
        self.discordClaim:SetText(string.format("I joined: claim %d Heroic Caches", nCaches))
        self.discordClaim:SetShown(not claimed)
        -- seen here: the one-time Discord popup isn't needed as well (Discord.lua)
        if TCF.db then TCF.db.discord = type(TCF.db.discord) == "table" and TCF.db.discord or {}; TCF.db.discord.shown = TCF.db.discord.shown or true end
      end
    end
    -- the cat taps on its own while the welcome is open
    local acc, side = 0, "L"
    f:SetScript("OnUpdate", function(_, e)
      acc = acc + e
      if acc > 0.3 then acc = 0; side = side == "L" and "R" or "L"; cat:Tap(side) end
    end)
    f:SetScript("OnHide", function() TCF.db.welcomed = true end)
    self.welcome = f
  end
  f.cat:ApplyAppearance(TCF:GetAppearance())
  -- the Professions tile shows the cat's own main profession (Mining, Skinning or Tailoring)
  local fam = TCF.MainProf and TCF.FAMILIES and TCF.FAMILIES[TCF:MainProf(TCF.db.class)]
  if f.profIcon and fam and type(fam.icon) == "string" then
    f.profIcon:SetTexture(TCF.Icon(fam.icon:match("([^\\/]+)$") or fam.icon))
  end
  f:Page(1)
  f:Show()
end

-- Make sure new players see the welcome. Core.lua shows it at the end of its login code, but if
-- anything earlier in that code failed (with Lua errors hidden, nobody would notice) the welcome
-- would be skipped. So it is also checked here on its own, a few seconds after entering the
-- world, and again the first time the main window opens.
do
  local function maybeShow()
    local db = TCF.db
    if not db or db.welcomed or not TCF.ShowWelcome then return end
    if TCF.welcome and TCF.welcome:IsShown() then return end
    TCF:ShowWelcome()
  end
  local ev = CreateFrame("Frame")
  ev:RegisterEvent("PLAYER_ENTERING_WORLD")
  ev:SetScript("OnEvent", function(self)
    self:UnregisterEvent("PLAYER_ENTERING_WORLD")
    if C_Timer and C_Timer.After then C_Timer.After(3, maybeShow) else maybeShow() end
  end)
  -- first time the window opens without the welcome having been seen
  local create = TCF.CreateWindow
  if create then
    function TCF:CreateWindow(...)
      local r = create(self, ...)
      local win = self.window
      if win and not win.welcomeWatch then
        win.welcomeWatch = CreateFrame("Frame", nil, win)
        win.welcomeWatch:SetScript("OnShow", maybeShow)
      end
      return r
    end
  end
end

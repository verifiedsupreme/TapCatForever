-- TapCatForever: the TapCat Discord (1.7.11). A "Join our Discord" button in Settings and a window with
-- the invite link to copy (addons can't open web pages). The first time a player opens the TapCat window
-- after updating, it pops up once by itself (after the welcome tour or What's new, if those are showing).
-- A thank you for joining: 3 Heroic Caches, once per account, by clicking (there's no way to check).
local ADDON, TCF = ...

TCF.DISCORD_URL = "https://discord.gg/8xnAanZbvT"
TCF.DISCORD_REWARD = 3          -- Heroic Caches
TCF.DISCORD_ICON = "Interface\\AddOns\\TapCatForever\\Art\\v\\ic_discord"

local function state(self)
  local db = self.db
  db.discord = type(db.discord) == "table" and db.discord or {}
  return db.discord
end

function TCF:DiscordClaimed() return state(self).claimed and true or false end

-- the thank you: 3 Heroic Caches in the Treasure Bag of the cat being played (once per account)
function TCF:ClaimDiscordReward()
  local s = state(self)
  if s.claimed then return false end
  s.claimed = time and time() or true
  self:AddChests("heroic", TCF.DISCORD_REWARD)
  self:Print(string.format("Thanks for joining the TapCat Discord. |cffffd100%d Heroic Caches|r are in your Treasure Bag.", TCF.DISCORD_REWARD), true)
  if self.PlaySound then self:PlaySound("buy") end
  if self.MarkDirty then self:MarkDirty() end
  if self.RefreshAll then self:RefreshAll() end
  return true
end

local function copyBox(parent, w)
  local e = CreateFrame("EditBox", nil, parent, "InputBoxTemplate")
  e:SetSize(w, 24); e:SetAutoFocus(false)
  e:SetScript("OnEscapePressed", function(s) s:ClearFocus() end)
  -- keep the link as written (players only copy it)
  e:SetScript("OnTextChanged", function(s, user) if user and s.fixed then s:SetText(s.fixed); s:HighlightText() end end)
  e:SetScript("OnEditFocusGained", function(s) s:HighlightText() end)
  e:SetScript("OnMouseUp", function(s) s:SetFocus(); s:HighlightText() end)
  return e
end

function TCF:ShowDiscord()
  local f = self.discordWin
  if not f then
    local U = TCF.UI
    f = CreateFrame("Frame", "TapCatForeverDiscord", UIParent, U.BT)
    f:SetSize(470, 250); f:SetPoint("CENTER", 0, 60)
    f:SetFrameStrata("DIALOG"); f:SetToplevel(true)
    f:EnableMouse(true); f:SetMovable(true); f:RegisterForDrag("LeftButton")
    f:SetScript("OnDragStart", f.StartMoving); f:SetScript("OnDragStop", f.StopMovingOrSizing)
    if f.SetBackdrop then f:SetBackdrop(U.BACKDROP_DIALOG) end
    if UISpecialFrames then tinsert(UISpecialFrames, "TapCatForeverDiscord") end
    local close = CreateFrame("Button", nil, f, "UIPanelCloseButton"); close:SetPoint("TOPRIGHT", -6, -6)
    f.icon = f:CreateTexture(nil, "ARTWORK"); f.icon:SetSize(40, 40); f.icon:SetPoint("TOPLEFT", 22, -18)
    f.icon:SetTexture(TCF.DISCORD_ICON)
    local title = U.Text(f, "GameFontNormalLarge", "Join the TapCat Discord", "LEFT"); title:SetPoint("TOPLEFT", f.icon, "TOPRIGHT", 12, -4)
    local sub = U.Text(f, "GameFontHighlightSmall", "Chat with other players, share your cats, and see what's coming next.", "LEFT")
    sub:SetPoint("TOPLEFT", title, "BOTTOMLEFT", 0, -4); sub:SetWidth(360)
    local how = U.Text(f, "GameFontHighlight", "Click the link, press Ctrl+C to copy it, then paste it into your browser.", "LEFT")
    how:SetPoint("TOPLEFT", 26, -78); how:SetWidth(420)
    f.box = copyBox(f, 410); f.box:SetPoint("TOPLEFT", 32, -100)
    f.box.fixed = TCF.DISCORD_URL; f.box:SetText(TCF.DISCORD_URL); f.box:SetCursorPosition(0)
    f.reward = U.Text(f, "GameFontNormal", nil, "LEFT"); f.reward:SetPoint("TOPLEFT", 26, -138); f.reward:SetWidth(420)
    f.claim = U.Button(f, "", 260, 28, function()
      if TCF:ClaimDiscordReward() then f:Refresh() end
    end)
    f.claim:SetPoint("BOTTOMLEFT", 26, 20)
    f.later = U.Button(f, "Not now", 110, 28, function() f:Hide() end)
    f.later:SetPoint("BOTTOMRIGHT", -26, 20)
    function f:Refresh()
      if TCF:DiscordClaimed() then
        self.reward:SetText("|cff66ff66Thanks for joining. Your " .. TCF.DISCORD_REWARD .. " Heroic Caches are in your Treasure Bag.|r")
        self.claim:Hide(); self.later:SetText("Close")
      else
        self.reward:SetText(string.format("A thank you for joining: |cffff8000%d Heroic Caches|r, once.", TCF.DISCORD_REWARD))
        self.claim:SetText(string.format("I joined: claim %d Heroic Caches", TCF.DISCORD_REWARD)); self.claim:Show()
        self.later:SetText("Not now")
      end
    end
    self.discordWin = f
  end
  f:Refresh()
  f:Show()
  return f
end

-- the one-time popup: the first time the TapCat window opens (after this update), once the welcome tour
-- and What's new (if they're showing) are out of the way
local waiter
local function busy()
  return (TCF.welcome and TCF.welcome:IsShown()) or (TCF.newsPopup and TCF.newsPopup:IsShown())
    or (TCF.welcomeBack and TCF.welcomeBack:IsShown())   -- (1.9.1) the welcome back card (WelcomeBack.lua)
end
function TCF:DiscordPopupCheck()
  if not self.db then return end
  local s = state(self)
  if s.shown then return end
  if not (self.window and self.window:IsShown()) then return end
  if busy() then
    -- try again a moment later
    if not waiter then
      waiter = CreateFrame("Frame")
      local t = 0
      waiter:SetScript("OnUpdate", function(w, e)
        t = t + e
        if t < 0.5 then return end
        t = 0
        if not (TCF.window and TCF.window:IsShown()) then w:Hide(); return end
        if not busy() then w:Hide(); TCF:DiscordPopupCheck() end
      end)
    end
    waiter:Show()
    return
  end
  s.shown = time and time() or true
  self:ShowDiscord()
end

-- hook the TapCat window: every time it opens, check (the check itself only pops up once)
do
  local createWindow = TCF.CreateWindow
  TCF.CreateWindow = function(self, ...)
    local r = createWindow(self, ...)
    local win = self.window
    -- a child frame's OnShow runs whenever the window opens (and doesn't touch the window's own scripts)
    if win and not win.discordWatch then
      win.discordWatch = CreateFrame("Frame", nil, win)
      win.discordWatch:SetScript("OnShow", function() TCF:DiscordPopupCheck() end)
    end
    return r
  end
end

-- TapCatForever: notices (1.9.1). What used to go into the chat window shows here instead.
--  * While the TapCatForever window is open: a slim line under it (under the loot lines, LootToast.lua).
--  * While it is closed: the same line just above the cat on your screen ("Popups on cat" in Settings);
--    with that off, or the cat hidden, at the top of the screen instead, so a chest earned or a party home
--    is never only in the log.
-- At most three at a time, newest on top. Each fades after a few seconds (longer for longer lines);
-- the mouse over one keeps it, a click puts it away. The same line again counts up (x2) instead of
-- stacking. A click that didn't work ("why") has an orange edge, everything else a gold one.
-- Every notice also goes into the log (/tcf log) and, with "Copy notices to chat" on, into chat
-- (Core.lua, TCF:Notice).
local ADDON, TCF = ...
local min, max = math.min, math.max

local W, GAP, MAX_SHOWN = 360, 2, 3
local H1, H2 = 20, 32         -- one line, two lines
local FADE = 0.8
TCF.NOTICE_LIFE_MIN, TCF.NOTICE_LIFE_MAX = 4, 9

local holder, lines = nil, {}

-- seconds a line stays: 4 for a short one, up to 9 for a long one
function TCF.NoticeLife(text)
  local n = #(tostring(text or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""))
  return min(TCF.NOTICE_LIFE_MAX, TCF.NOTICE_LIFE_MIN + n / 25)
end

-- where the lines go now: "window", "cat" or "top"
function TCF:NoticePlace()
  local win = self.window
  if win and win:IsShown() then return "window" end
  local ui = self.db and self.db.ui
  local hud = self.hud
  if ui and ui.shown ~= false and hud and hud:IsShown() then
    return ui.popups ~= false and "cat" or "top"
  end
  return "top"
end

local function anchorHolder()
  holder:ClearAllPoints()
  local place = TCF:NoticePlace()
  holder.place = place
  if place == "window" then
    local h, lootHolder = 0, nil
    if TCF.LootToastStack then h, lootHolder = TCF.LootToastStack() end
    if lootHolder and h > 0 then holder:SetPoint("TOP", lootHolder, "TOP", 0, -h)
    else holder:SetPoint("TOP", TCF.window, "BOTTOM", 0, -4) end
  elseif place == "cat" then
    holder:SetPoint("BOTTOM", TCF.hud, "TOP", 0, 8)
  else
    holder:SetPoint("TOP", UIParent, "TOP", 0, -140)
  end
end

local function layout()
  if not holder then return end
  anchorHolder()
  local y = 0
  local up = holder.place == "cat"   -- over the cat the stack grows upward, newest nearest the cat
  for i = #lines, 1, -1 do
    local l = lines[i]
    l:ClearAllPoints()
    if up then l:SetPoint("BOTTOM", holder, "BOTTOM", 0, y)
    else l:SetPoint("TOP", holder, "TOP", 0, -y) end
    y = y + (l.h or H1) + GAP
  end
end
TCF.NoticeLayout = layout

local function remove(l)
  for i, o in ipairs(lines) do if o == l then table.remove(lines, i); break end end
  l:Hide()
  l.free = true
  layout()
end

local pool = {}
local function getLine()
  for _, l in ipairs(pool) do if l.free then l.free = false; return l end end
  local U = TCF.UI
  local l = CreateFrame("Button", nil, holder)
  l:SetSize(W, H1)
  l:SetFrameStrata("DIALOG")
  l.bg = l:CreateTexture(nil, "BACKGROUND"); l.bg:SetAllPoints(); l.bg:SetColorTexture(0.04, 0.03, 0.06, 0.78)
  l.edge = l:CreateTexture(nil, "BORDER"); l.edge:SetPoint("TOPLEFT"); l.edge:SetPoint("BOTTOMLEFT"); l.edge:SetWidth(3)
  l.text = U.Text(l, "GameFontHighlightSmall", nil, "LEFT")
  l.text:SetPoint("LEFT", 10, 0); l.text:SetWidth(W - 18)
  if l.text.SetMaxLines then l.text:SetMaxLines(2) end
  l:RegisterForClicks("LeftButtonUp", "RightButtonUp")
  l:SetScript("OnClick", function(self) remove(self) end)
  l:SetScript("OnEnter", function(self)
    self.hover = true; self:SetAlpha(1)
    GameTooltip:SetOwner(self, "ANCHOR_TOP")
    GameTooltip:AddLine(self.msg or "", 1, 1, 1, true)
    GameTooltip:AddLine("Click to put it away. /tcf log shows the last ones again.", 0.6, 0.6, 0.6, true)
    GameTooltip:Show()
  end)
  l:SetScript("OnLeave", function(self) self.hover = false; GameTooltip:Hide() end)
  l:SetScript("OnUpdate", function(self, e)
    if self.hover then return end
    self.age = self.age + e
    if self.age > self.life then
      local a = 1 - (self.age - self.life) / FADE
      if a <= 0 then remove(self) else self:SetAlpha(a) end
    end
  end)
  pool[#pool + 1] = l
  return l
end

-- roughly how many lines the text takes at this width (the game wraps it; this only sizes the strip)
local function twoLines(text)
  local plain = tostring(text):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("|T.-|t", "  ")
  return #plain > 62
end

-- Notices.lua's part of TCF:Notice: put the line on screen
function TCF:ShowNotice(msg, how)
  if not self:NoticePlace() then return end
  if not holder then
    holder = CreateFrame("Frame", "TapCatForeverNotices", UIParent)
    holder:SetSize(W, H1)
    holder:SetFrameStrata("DIALOG")
  end
  -- the same line again (a stack of sold items, a second click on a locked button) counts up
  local last = lines[#lines]
  local l
  if last and last.msg == msg and not last.free then
    l = last
    l.count = (l.count or 1) + 1
  else
    l = getLine()
    l.count = 1
    lines[#lines + 1] = l
    while #lines > MAX_SHOWN do remove(lines[1]) end
  end
  l.msg, l.how, l.age, l.hover = msg, how, 0, false
  l.life = TCF.NoticeLife(msg)
  l:SetAlpha(1)
  l.text:SetText(msg .. (l.count > 1 and (" |cffaaaaaax" .. l.count .. "|r") or ""))
  if how == "why" then l.edge:SetColorTexture(1, 0.5, 0.15, 1) else l.edge:SetColorTexture(1, 0.82, 0.2, 1) end
  l.h = twoLines(msg) and H2 or H1
  l:SetHeight(l.h)
  l:Show()
  layout()
end

-- the lines on screen now (for the tests and the window's own refresh)
function TCF:NoticesShown()
  local out = {}
  for _, l in ipairs(lines) do if l:IsShown() and not l.free then out[#out + 1] = l.msg end end
  return out
end

-- the window opened or closed: the lines move with it
do
  local create = TCF.CreateWindow
  if create then
    function TCF:CreateWindow(...)
      local r = create(self, ...)
      local win = self.window
      if win and not win.noticeWatch then
        win.noticeWatch = CreateFrame("Frame", nil, win)
        win.noticeWatch:SetScript("OnShow", function() layout() end)
        win.noticeWatch:SetScript("OnHide", function() layout() end)
      end
      return r
    end
  end
end

---------------------------------------------------------------- test mode boosts (TestTools.lua)
if TCF.RegisterTestBoost then
  -- three sample lines where notices go now (under the window, or over the cat with the window closed)
  TCF.RegisterTestBoost("Notices", "noticesample", "Notices: show three sample lines", function(self)
    self:Notice("A sample notice: what used to go into chat shows here.", "show")
    self:Notice("A click that didn't work says why, with an orange edge.", "why")
    self:Notice("A longer sample notice, to see how two lines look: it stays a few seconds longer, and the mouse over it keeps it.", "show")
    return true
  end)
end

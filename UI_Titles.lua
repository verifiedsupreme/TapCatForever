-- TapCatForever: the title picker (1.9.1). The pencil (1.9.2; 1.9.1 had a "Change" button) after your cat's title in the window (and the title
-- itself) opens it: every title, grouped by where it comes from (Titles.lua TCF:TitleCatalog), the earned ones
-- with a round button to choose, the others greyed with how to earn them. The level title is the first choice
-- and the default. The choice is the account's (db.titleSel), so every cat shows it.
-- It sits over the main window (a child of it, so it moves and scales with it) and fits every layout: it takes
-- the window's size less a margin, and the list scrolls with the mouse wheel.
local ADDON, TCF = ...

local floor, min, max = math.floor, math.min, math.max
local RADIO = "Interface\\Buttons\\UI-RadioButton"
local W, TOP = 520, 74
local ROW_HEAD, ROW_TITLE = 22, 30   -- a group's heading; a title with how to earn it under its name

function TCF.UI.TitlePicker(win)
  local U = TCF.UI
  local Text, Button, Tip = U.Text, U.Button, U.Tip
  local f = CreateFrame("Frame", "TapCatForeverTitles", win, U.BT)
  f:SetSize(W, 470)
  f:SetPoint("CENTER", win, "CENTER", 0, -10)
  -- ((1.9.2) over the Casino's Solitaire table too, whose layers reach about the window's level + 400, and over
  -- the Welcome back card and What's new at + 520)
  if f.SetFrameLevel and win.GetFrameLevel then f:SetFrameLevel((win:GetFrameLevel() or 1) + 700) end
  if f.SetBackdrop then
    f:SetBackdrop(U.BACKDROP_DIALOG)
    if f.SetBackdropBorderColor then f:SetBackdropBorderColor(1, 0.8, 0.25, 1) end
    -- (the backdrop opaque too, out to the border, so no text of the page under its edge shows through)
    if f.SetBackdropColor then f:SetBackdropColor(0.05, 0.04, 0.08, 1) end
  end
  -- (a solid back, so nothing of the page shows through)
  local back = f:CreateTexture(nil, "BACKGROUND"); back:SetPoint("TOPLEFT", 5, -5); back:SetPoint("BOTTOMRIGHT", -5, 5)
  back:SetColorTexture(0.05, 0.04, 0.08, 1)
  f:EnableMouse(true)
  -- (1.9.1 review) the rest of the window dimmed behind it, as with the welcome back card, so the tabs and buttons that
  -- peek out round its edges read as behind it
  local veil = CreateFrame("Frame", nil, f)   -- (its child, so it shows and hides with it)
  veil:SetPoint("TOPLEFT", win, "TOPLEFT", 4, -4); veil:SetPoint("BOTTOMRIGHT", win, "BOTTOMRIGHT", -4, 4)
  if veil.SetFrameLevel and win.GetFrameLevel then veil:SetFrameLevel((win:GetFrameLevel() or 1) + 699) end
  veil.tex = veil:CreateTexture(nil, "BACKGROUND"); veil.tex:SetAllPoints(); veil.tex:SetColorTexture(0, 0, 0, 0.55)
  veil:EnableMouse(true)
  veil:SetScript("OnMouseDown", function() f:Hide() end)
  f.veil = veil
  f:Hide()
  if UISpecialFrames then tinsert(UISpecialFrames, "TapCatForeverTitles") end
  local title = Text(f, "GameFontNormalLarge", "Your cat's title", "LEFT"); title:SetPoint("TOPLEFT", 22, -18)
  local close = Button(f, "Close", 70, 22, function() f:Hide() end)
  close:SetPoint("TOPRIGHT", -18, -14)
  local sub = Text(f, "GameFontHighlightSmall", nil, "LEFT"); sub:SetPoint("TOPLEFT", 22, -42); sub:SetWidth(W - 44)
  f.sub = sub

  -- the list: heading lines and title lines (a title with how to earn it under its name), as many as fit
  local list = CreateFrame("Frame", nil, f)
  list:SetPoint("TOPLEFT", 14, -TOP)
  list:SetSize(W - 28, 470 - TOP - 16)
  local width = W
  list:EnableMouseWheel(true)
  f.list = list
  local rows = {}
  local function row(k)
    if rows[k] then return rows[k] end
    local r = CreateFrame("Button", nil, list)
    r:SetSize(W - 44, ROW_TITLE)
    r.hl = r:CreateTexture(nil, "BACKGROUND"); r.hl:SetAllPoints(); r.hl:SetColorTexture(1, 0.82, 0, 0.10); r.hl:Hide()
    r.radio = r:CreateTexture(nil, "ARTWORK"); r.radio:SetSize(16, 16); r.radio:SetPoint("TOPLEFT", 8, -7)
    r.radio:SetTexture(RADIO)
    r.name = Text(r, "GameFontHighlight", nil, "LEFT"); r.name:SetPoint("TOPLEFT", 30, -3)
    r.tag = Text(r, "GameFontHighlightSmall", nil, "LEFT"); r.tag:SetPoint("LEFT", r.name, "RIGHT", 8, 0)
    r.how = Text(r, "GameFontHighlightSmall", nil, "LEFT"); r.how:SetPoint("TOPLEFT", 30, -17)
    r.head = Text(r, "GameFontNormal", nil, "LEFT"); r.head:SetPoint("BOTTOMLEFT", 2, 3)
    for _, fs in ipairs({ r.name, r.how, r.head, r.tag }) do if fs.SetWordWrap then fs:SetWordWrap(false) end end
    r:SetScript("OnClick", function()
      local e = r.entry
      if not (e and e.pick ~= nil) then return end
      if e.earned then
        local ok = TCF:SetTitle(e.pick)
        if ok then TCF:PlaySound("click"); f:Refresh() end
      end
    end)
    Tip(r, function(tt)
      local e = r.entry
      if not e or e.head then return end
      if e.pick == "" then
        tt:AddLine("Level title", 1, 0.82, 0)
        tt:AddLine("Each cat shows the title of its own level: " .. TCF:GetTitle(TCF:CD().level) .. " for this one. It grows as your cats level up.", 1, 1, 1, true)
        return
      end
      tt:AddLine(e.title, 1, 0.82, 0)
      tt:AddLine(e.how or "", 1, 1, 1, true)
      if e.earned then
        tt:AddLine(e.chosen and "Your cats show this title." or "Earned. Click to show it on all your cats.", 0.25, 1, 0.25, true)
      else
        tt:AddLine("Not earned yet.", 0.6, 0.6, 0.6)
      end
    end)
    rows[k] = r
    return r
  end
  -- the thumb on the right shows where the list is
  local track = list:CreateTexture(nil, "BACKGROUND"); track:SetWidth(4); track:SetPoint("TOPRIGHT", 0, 0); track:SetPoint("BOTTOMRIGHT", 0, 0)
  track:SetColorTexture(1, 1, 1, 0.08)
  local thumb = list:CreateTexture(nil, "ARTWORK"); thumb:SetWidth(4); thumb:SetColorTexture(1, 0.82, 0, 0.7)
  f.thumb = thumb

  f.scroll = 0
  local lines = {}
  -- the lines to show: the level title first, then each group's heading and titles
  local function build()
    lines = {}
    local sel = TCF.db.titleSel
    if sel and not TCF:TitleEarned(sel) then sel = nil end
    lines[#lines + 1] = { pick = "", earned = true, chosen = sel == nil, title = "Level title",
      how = string.format("%s now, grows with each cat's level", TCF:GetTitle(TCF:CD().level)) }
    local have, total = 0, 0
    for _, gr in ipairs(TCF:TitleCatalog()) do
      local n = 0
      for _, e in ipairs(gr.titles) do if e.earned then n = n + 1 end end
      have, total = have + n, total + #gr.titles
      lines[#lines + 1] = { head = true, title = string.format("%s  |cffaaaaaa%d of %d|r", gr.name, n, #gr.titles) }
      for _, e in ipairs(gr.titles) do
        lines[#lines + 1] = { pick = e.title, title = e.title, how = e.how, earned = e.earned, chosen = sel == e.title, level = e.level }
      end
    end
    return have, total
  end
  local function lineH(e) return e.head and ROW_HEAD or ROW_TITLE end
  -- how many lines fit from line `from` on
  local function fits(from)
    local h, n = list:GetHeight() or 0, 0
    local y = 0
    for i = from, #lines do
      y = y + lineH(lines[i])
      if y > h then break end
      n = n + 1
    end
    return max(1, n)
  end
  -- the last first line that still fills the list
  local function maxScroll()
    local h, y = list:GetHeight() or 0, 0
    for i = #lines, 1, -1 do
      y = y + lineH(lines[i])
      if y > h then return i end
    end
    return 0
  end

  function f:Refresh()
    local have, total = build()
    local shown = TCF:GetTitle()
    local top = maxScroll()
    -- (opening) the chosen title in view: its group's heading at the top, or the title itself if the group is long
    if self.jump then
      self.jump = nil
      local at
      for i, e in ipairs(lines) do if e.chosen then at = i end end
      if at and at > fits(1) then
        local h = at
        while h > 1 and not lines[h].head do h = h - 1 end
        self.scroll = h - 1
        if at > self.scroll + fits(self.scroll + 1) then self.scroll = at - 1 end
      end
    end
    self.scroll = max(0, min(self.scroll, top))
    local vis = fits(self.scroll + 1)
    sub:SetText(string.format("Your cats show |cffffd100%s|r. Pick any title you have earned: it shows on all your cats. Earned %d of %d.%s",
      shown, have, total, top > 0 and " Scroll for more." or ""))
    local y = 0
    for k = 1, max(vis, #rows) do
      local r = row(k)
      local e = k <= vis and lines[self.scroll + k]
      r.entry = e or nil
      if not e then r:Hide()
      else
        r:Show()
        r:ClearAllPoints(); r:SetPoint("TOPLEFT", 0, -y)
        r:SetSize(width - 44, lineH(e))
        y = y + lineH(e)
        if e.head then
          r.head:SetText(e.title); r.head:Show()
          r.name:Hide(); r.how:Hide(); r.tag:Hide(); r.radio:Hide(); r.hl:Hide()
        else
          r.head:Hide(); r.name:Show(); r.how:Show(); r.tag:Show(); r.radio:Show()
          r.radio:SetTexCoord(e.chosen and 0.25 or 0, e.chosen and 0.5 or 0.25, 0, 1)
          if r.radio.SetDesaturated then r.radio:SetDesaturated(not e.earned) end
          r.radio:SetAlpha(e.earned and 1 or 0.35)
          r.hl:SetShown(e.chosen and true or false)
          if e.chosen then r.name:SetText("|cffffd100" .. e.title .. "|r")
          elseif e.earned then r.name:SetText(e.title)
          else r.name:SetText("|cff777777" .. e.title .. "|r") end
          r.tag:SetText(e.chosen and "|cffffd100shown|r" or (e.earned and e.pick ~= "" and "|cff40c040earned|r") or "")
          r.how:SetText((e.earned and "|cffaaaaaa" or "|cff808080") .. e.how .. "|r")
        end
      end
    end
    -- the thumb: as tall as the share shown, where the list is
    local h = list:GetHeight() or 1
    if top > 0 then
      local th = max(16, h * vis / #lines)
      thumb:SetHeight(th)
      thumb:ClearAllPoints(); thumb:SetPoint("TOPRIGHT", list, "TOPRIGHT", 0, -(h - th) * self.scroll / top)
      thumb:Show(); track:Show()
    else
      thumb:Hide(); track:Hide()
    end
  end
  list:SetScript("OnMouseWheel", function(_, d) f.scroll = f.scroll - d * 3; f:Refresh() end)

  -- as big as the window allows (the compact window is narrower and shorter)
  function f:Fit()
    local wh = win.GetHeight and win:GetHeight() or 0
    local ww = win.GetWidth and win:GetWidth() or 0
    local hgt = 480
    if type(wh) == "number" and wh > 300 then hgt = min(480, wh - 70) end
    width = W
    if type(ww) == "number" and ww > 300 then width = min(W, ww - 24) end
    self:SetSize(width, hgt)
    list:SetSize(width - 28, hgt - TOP - 16)
    sub:SetWidth(width - 44)
  end
  function f:Open()
    self.scroll, self.jump = 0, true
    self:Fit()
    self:Show()
    self:Refresh()
  end
  f:SetScript("OnShow", function(self) self:Fit() end)
  return f
end

-- opens the title picker over the window (the window opens first if it is closed)
function TCF:OpenTitlePicker()
  if not self.window and self.ToggleWindow then self:ToggleWindow() end
  local win = self.window
  if not win then return false end
  if not win:IsShown() then win:Show() end
  win.titlePicker = win.titlePicker or TCF.UI.TitlePicker(win)
  win.titlePicker:Open()
  return true
end

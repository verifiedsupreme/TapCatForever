-- TapCatForever: the Cat family's screens (the rules, messages and saved data are in Referrals.lua).
--   * TCF.UI.InviteBanner(parent, width): the small "Invite your friends" strip for the top of every party game,
--     with a Cat family button and an x that puts it away until tomorrow (the account's). It shows and hides
--     itself. One line adds it to a game's view:
--         TCF.UI.InviteBanner(view):SetPoint("TOP", view, "TOP", 0, -4)
--     (the Casino's Party Games strip shows it once for Death roll, Rock paper scissors and Chess, UI_Casino.lua
--     cv.bannerSlot; Party expeditions has one too, UI_PartyExpeditions.lua). holder.onSync(shown) is
--     called when it comes or goes, so a view can move what sits under it.
--   * TCF.UI.CatFamilyView(page, win): the Cat family view, over the Leaderboard tab's page (UI_Leaderboard.lua,
--     its Cat family button), opened from anywhere with TCF:ShowCatFamily(). Who invited you (a box to type the
--     name), your bonus and how it is made, who is above you, your invites, the counts further down and the
--     invite steps. The mouse wheel scrolls the middle part.
--   * the card for the one-time TapCoins: over the window when it is open, else the next time it opens.
local ADDON, TCF = ...
local floor, max, min = math.floor, math.max, math.min
local REF = TCF.REF

local function pct(x)
  local v = floor(x * 10000 + 0.5) / 100
  if v == floor(v) then return string.format("%d%%", v) end
  local s = string.format("%.2f", v):gsub("0+$", "")
  return s .. "%"
end
TCF.RefPct = pct
local function safe(n) return (tostring(n or "?"):gsub("|", "||")) end
local function short(n) return safe(TCF.RefShortName and TCF.RefShortName(n) or n) end

---------------------------------------------------------------- opening
function TCF:ShowCatFamily()
  if not self.window and self.CreateWindow then self:CreateWindow() end
  local win = self.window
  if not win then return nil end
  win:Show()
  win.lbFamily = true
  if win.SelectTab and win.TAB_LEADERBOARD then
    if win.tab == win.TAB_LEADERBOARD and self.leaderboardView then self.leaderboardView:Refresh()
    else win:SelectTab(win.TAB_LEADERBOARD) end
  end
  return win
end

function TCF:RefUIRefresh()
  local lb = self.leaderboardView
  if lb and lb.family and lb.family:IsShown() then lb.family:Refresh() end
  for _, b in ipairs(self.inviteBanners or {}) do b:Sync() end
end

---------------------------------------------------------------- the banner
local BANNER_W, BANNER_H = 360, 24
function TCF.UI.InviteBanner(parent, width)
  local U = TCF.UI
  width = width or BANNER_W
  local holder = CreateFrame("Frame", nil, parent)
  holder:SetSize(width, BANNER_H)
  local box = CreateFrame("Frame", nil, holder, U.BT)
  box:SetAllPoints(holder)
  if box.SetBackdrop then
    box:SetBackdrop(U.BACKDROP_PANEL)
    box:SetBackdropColor(0.10, 0.06, 0.14, 0.9)
    box:SetBackdropBorderColor(1, 0.72, 0.3, 1)
  end
  box:EnableMouse(true)
  local icon = box:CreateTexture(nil, "ARTWORK"); icon:SetSize(16, 16); icon:SetPoint("LEFT", 6, 0)
  icon:SetTexture(TCF.Icon("Ability_Druid_CatForm")); icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  local go = U.Button(box, "Cat family", 78, 18, function() TCF:PlaySound("click"); TCF:ShowCatFamily() end)
  local x = CreateFrame("Button", nil, box)
  x:SetSize(14, 14); x:SetPoint("RIGHT", -5, 0)
  x.label = U.Text(x, "GameFontNormalSmall", "x"); x.label:SetPoint("CENTER", 0, 1); x.label:SetTextColor(0.8, 0.75, 0.7)
  x:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
  go:SetPoint("RIGHT", x, "LEFT", -4, 0)
  local text = U.Text(box, "GameFontHighlightSmall", "Invite your friends and you both get a bonus.", "LEFT")
  text:SetPoint("LEFT", icon, "RIGHT", 6, 0); text:SetPoint("RIGHT", go, "LEFT", -6, 0)
  if text.SetWordWrap then text:SetWordWrap(false) end
  holder.box, holder.text, holder.go, holder.x = box, text, go, x
  local function tip(tt)
    tt:AddLine("Cat family", 1, 0.82, 0)
    tt:AddLine(TCF.REF_STEPS, 1, 1, 1, true)
    tt:AddLine(string.format("You both get TapCoins once, %s more cat XP while you play together, and every invite adds a little to your own TapCoins from tapping.", pct(REF.XP_BONUS)), 0.4, 1, 0.4, true)
  end
  U.Tip(box, tip)
  U.Tip(go, tip)
  U.Tip(x, function(tt) tt:AddLine("Hide until tomorrow", 1, 0.82, 0); tt:AddLine("Cat family stays on the Leaderboard tab.", 1, 1, 1, true) end)
  x:SetScript("OnClick", function()
    TCF:RefBannerDismiss(); TCF:PlaySound("click")
    for _, b in ipairs(TCF.inviteBanners or {}) do b:Sync() end
  end)
  function holder:Sync()
    local on = TCF.db and TCF:RefBannerShown() or false
    if (box:IsShown() and true or false) ~= on then box:SetShown(on) end
    if self.shownState ~= on then
      self.shownState = on
      if self.onSync then pcall(self.onSync, on) end
    end
    return on
  end
  -- (a new day brings it back while the view is open)
  local acc = 0
  holder:SetScript("OnUpdate", function(self, e) acc = acc + e; if acc >= 2 then acc = 0; self:Sync() end end)
  holder:SetScript("OnShow", function(self) self:Sync() end)
  TCF.inviteBanners = TCF.inviteBanners or {}
  table.insert(TCF.inviteBanners, holder)
  holder:Sync()
  return holder
end

---------------------------------------------------------------- the Cat family view
local VIEW_X, VIEW_W = 16, 528
local LIST_TOP, LIST_H = 140, 288     -- the scrolled part, from the page's top
local HEAD_H, LINE_H = 22, 17

function TCF.UI.CatFamilyView(page, win)
  local U = TCF.UI
  local Text, Button, Tip, Panel = U.Text, U.Button, U.Tip, U.Panel
  local f = CreateFrame("Frame", nil, page); f:SetAllPoints(page)
  f:Hide()
  f.scroll = 0
  local title = Text(f, "GameFontNormalLarge", "Cat family", "LEFT"); title:SetPoint("TOPLEFT", VIEW_X, -14)
  local back = Button(f, "Leaderboard", 100, 20, function() win.lbFamily = nil; TCF:PlaySound("click"); page:Refresh() end)
  back:SetPoint("TOPRIGHT", -16, -12)
  f.back = back
  Tip(back, function(tt) tt:AddLine("Back to the realm leaderboard", 1, 0.82, 0) end)
  local intro = Text(f, "GameFontHighlight", "Invite your friends to TapCat and you both get a bonus. Every invite also adds a little to your own TapCoins.", "LEFT")
  intro:SetPoint("TOPLEFT", VIEW_X, -40); intro:SetWidth(VIEW_W)
  f.intro = intro

  ------------------------------------------------ who invited you
  local who = Panel(f, VIEW_W, 64, 0.8)
  who:SetPoint("TOPLEFT", VIEW_X, -70)
  f.who = who
  local whoHead = Text(who, "GameFontNormal", "Who invited you", "LEFT"); whoHead:SetPoint("TOPLEFT", 10, -8)
  local edit = CreateFrame("EditBox", nil, who, "InputBoxTemplate")
  edit:SetSize(190, 20); edit:SetPoint("TOPLEFT", 16, -28)
  if edit.SetAutoFocus then edit:SetAutoFocus(false) end
  if edit.SetMaxLetters then edit:SetMaxLetters(60) end
  f.edit = edit
  local function save()
    local ok, msg = TCF:RefSetInviter(edit:GetText())
    if msg then TCF:Notice(msg, ok and "show" or "why") end
    if ok then edit:SetText(""); if edit.ClearFocus then edit:ClearFocus() end end
    f.msg = (not ok) and msg or nil
    TCF:PlaySound("click")
    f:Refresh()
  end
  edit:SetScript("OnEnterPressed", save)
  edit:SetScript("OnEscapePressed", function(self) if self.ClearFocus then self:ClearFocus() end end)
  local saveBtn = Button(who, "Save", 64, 20, save); saveBtn:SetPoint("LEFT", edit, "RIGHT", 6, 0)
  f.saveBtn = saveBtn
  Tip(saveBtn, function(tt)
    tt:AddLine("Who invited you", 1, 0.82, 0)
    tt:AddLine("Type the character name of the friend who invited you. Add -Realm for a friend on another realm. Then group up with them once, both with TapCat running.", 1, 1, 1, true)
  end)
  local whoHint = Text(who, "GameFontDisableSmall", "", "LEFT"); whoHint:SetPoint("LEFT", saveBtn, "RIGHT", 10, 0); whoHint:SetWidth(VIEW_W - 312)
  if whoHint.SetWordWrap then whoHint:SetWordWrap(true) end
  f.whoHint = whoHint
  local whoText = Text(who, "GameFontHighlight", "", "LEFT"); whoText:SetPoint("TOPLEFT", 16, -26); whoText:SetWidth(VIEW_W - 120)
  if whoText.SetWordWrap then whoText:SetWordWrap(false) end
  f.whoText = whoText
  -- (waiting) why grouping hasn't worked yet, or a player of the name from another realm to pick
  local whoNote = Text(who, "GameFontHighlightSmall", "", "LEFT"); whoNote:SetPoint("TOPLEFT", 16, -45); whoNote:SetWidth(VIEW_W - 120)
  if whoNote.SetWordWrap then whoNote:SetWordWrap(false) end
  f.whoNote = whoNote
  local change = Button(who, "Change", 80, 20, function()
    TCF:RefClearInviter(); TCF:PlaySound("click"); f:Refresh()
  end)
  change:SetPoint("TOPRIGHT", -10, -24)
  f.change = change
  local pick = Button(who, "That's them", 96, 20, function()
    TCF:RefPickCandidate(); TCF:PlaySound("click"); f:Refresh()
  end)
  pick:SetPoint("RIGHT", change, "LEFT", -6, 0)
  f.pick = pick
  Tip(pick, function(tt)
    tt:AddLine("That's them", 1, 0.82, 0)
    tt:AddLine(string.format("You typed a name without a realm, and %s from another realm is in your group. Press this if that is the friend who invited you.", short(TCF.refCand)), 1, 1, 1, true)
  end)
  Tip(change, function(tt)
    tt:AddLine("Change the name", 1, 0.82, 0)
    tt:AddLine("Until you have grouped up once, you can type a different name. After that it stays.", 1, 1, 1, true)
  end)

  ------------------------------------------------ the scrolled part
  local list = CreateFrame("Frame", nil, f)
  list:SetPoint("TOPLEFT", VIEW_X, -LIST_TOP); list:SetSize(VIEW_W, LIST_H)
  f.list = list
  f.rows = {}
  local function row(i)
    local r = f.rows[i]
    if r then return r end
    r = CreateFrame("Frame", nil, list); r:SetSize(VIEW_W, LINE_H)
    r.left = Text(r, "GameFontHighlight", "", "LEFT"); r.left:SetPoint("LEFT", 0, 0)
    r.right = Text(r, "GameFontHighlightSmall", "", "RIGHT"); r.right:SetPoint("RIGHT", 0, 0)
    for _, fs in ipairs({ r.left, r.right }) do if fs.SetWordWrap then fs:SetWordWrap(false) end end
    r.hl = r:CreateTexture(nil, "BACKGROUND"); r.hl:SetPoint("TOPLEFT", -4, 1); r.hl:SetPoint("BOTTOMRIGHT", 4, -1)
    r.hl:SetColorTexture(1, 0.82, 0.2, 0.12)
    f.rows[i] = r
    return r
  end
  local more = Text(f, "GameFontDisableSmall", "Scroll for more", "RIGHT"); more:SetPoint("TOPRIGHT", list, "BOTTOMRIGHT", 0, -2)
  f.more = more

  ------------------------------------------------ the steps
  local stepsHead = Text(f, "GameFontNormal", "How to invite", "LEFT"); stepsHead:SetPoint("BOTTOMLEFT", VIEW_X, 34)
  local steps = Text(f, "GameFontHighlightSmall", TCF.REF_STEPS, "LEFT"); steps:SetPoint("TOPLEFT", stepsHead, "BOTTOMLEFT", 0, -4); steps:SetWidth(VIEW_W)
  f.steps = steps

  -- the lines of the scrolled part: { text, right, kind = "head" | "line" | "row", color = { r, g, b }, rcolor, hl }
  local function lines()
    local out = {}
    local function head(t) out[#out + 1] = { text = t, kind = "head" } end
    local function line(t, c, r, rc, hl) out[#out + 1] = { text = t, kind = "line", color = c, right = r, rcolor = rc, hl = hl } end
    local c = TCF:RefCounts(true)
    local st = TCF.LeaderboardServerNow and TCF.LeaderboardServerNow() or 0
    local function ago(ts) return (ts and ts > 0 and TCF.LeaderboardAgo) and TCF.LeaderboardAgo(ts, st) or "" end
    -- your bonus
    head("Your Cat family bonus")
    if c.raw and c.raw >= REF.BONUS_CAP - 1e-12 then
      line(string.format("+%s TapCoins from tapping, the most there is.", pct(c.bonus)), { 0.4, 1, 0.4 })
    else
      line(string.format("+%s TapCoins from tapping, at most +%s.", pct(c.bonus), pct(REF.BONUS_CAP)), { 0.4, 1, 0.4 })
    end
    line(string.format("%s for each of your invites: %d, +%s", pct(REF.L1), c.d1, pct(c.b1)), { 0.85, 0.85, 0.85 },
      (c.soon or 0) > 0 and string.format("%d more soon", c.soon) or nil, { 0.7, 0.7, 0.7 })
    line(string.format("%s for each of their invites: %s, +%s", pct(REF.L2), TCF.Commas(c.d2), pct(c.b2)), { 0.85, 0.85, 0.85 })
    line(string.format("%s for each invite after that: %s, +%s", pct(REF.L3), TCF.Commas(c.d3), pct(c.b3)), { 0.85, 0.85, 0.85 })
    line(string.format("Their invites and the ones after that add up to +%s together.", pct(REF.DEEP_CAP)),
      c.deepCapped and { 1, 0.82, 0.4 } or { 0.6, 0.6, 0.6 }, c.deepCapped and ("+" .. pct(c.deep) .. " now") or nil, { 1, 0.82, 0.4 })
    local online = TCF:RefFamilyOnline()
    local xpOn = TCF:RefXPMult() > 1
    line(string.format("More XP together: +%s cat XP while you're grouped with family.", pct(REF.XP_BONUS)), { 0.85, 0.85, 0.85 },
      xpOn and (online[1] and ("Now, with " .. short(online[1].sender or online[1].name)) or "Now") or "", { 0.4, 1, 0.4 })
    -- above you
    local up = TCF:RefUpline()
    local upr = TCF:RefInviter()
    head("Above you")
    if #up == 0 then
      line("Nobody yet. Type the name of the friend who invited you above.", { 0.7, 0.7, 0.7 })
    else
      for i, u in ipairs(up) do
        local what = i == 1 and "invited you" or ("invited " .. short(up[i - 1].n))
        local wait = i == 1 and not u.confirmed
        local cant = wait and upr and upr.why ~= nil
        line(string.format("%d. %s", i, short(u.n)), { 1, 0.82, 0.4 }, cant and "can't be: press Change" or (wait and "waiting: group up once" or what),
          cant and { 1, 0.45, 0.35 } or (wait and { 0.7, 0.7, 0.7 } or { 0.85, 0.85, 0.85 }))
      end
    end
    -- your invites
    local inv = TCF:RefInvites()
    head(string.format("Your invites (%d confirmed)", c.all or c.d1))
    if #inv == 0 then
      line("No invites yet. Ask a friend to name you in their Cat family.", { 0.7, 0.7, 0.7 })
    else
      for _, e in ipairs(inv) do
        if e.confirmed and e.later then
          line(short(e.n), { 1, 1, 1 }, e.later == 1 and "confirmed, counts tomorrow" or string.format("confirmed, counts in %d days", e.later), { 1, 0.82, 0.4 })
        elseif e.confirmed then line(short(e.n), { 1, 1, 1 }, "confirmed " .. ago(e.ts), { 0.4, 1, 0.4 })
        else line(short(e.n), { 0.75, 0.75, 0.75 }, "named you: group up once", { 0.7, 0.7, 0.7 }) end
      end
    end
    -- further down
    head("Further down")
    line(string.format("Their invites: %s. The ones after that: %s.", TCF.Commas(c.d2), TCF.Commas(c.d3)), { 0.85, 0.85, 0.85 })
    line("These come from your invites' own counts, as they share them.", { 0.6, 0.6, 0.6 })
    return out
  end

  local function height(e) return e.kind == "head" and HEAD_H or LINE_H end
  function f:Scroll(d)
    self.scroll = max(0, min((self.maxScroll or 0), (self.scroll or 0) - d * 2))
    self:Refresh()
  end
  f:EnableMouseWheel(true)
  f:SetScript("OnMouseWheel", function(self, d) self:Scroll(d) end)

  function f:Refresh()
    TCF.RefDirty(true)
    -- who invited you
    local upr, confirmed = TCF:RefInviter()
    local hasUp = upr ~= nil
    edit:SetShown(not hasUp); saveBtn:SetShown(not hasUp); whoHint:SetShown(not hasUp)
    whoText:SetShown(hasUp)
    change:SetShown(hasUp and not confirmed)
    local cand = hasUp and not confirmed and TCF.refCand or nil
    pick:SetShown(cand ~= nil)
    whoText:SetWidth(VIEW_W - (cand and 236 or 120))
    whoNote:SetShown(hasUp and not confirmed)
    whoNote:SetText("")
    if not hasUp then
      whoHint:SetText(self.msg or "Their character name. Add -Realm for another realm.")
      if self.msg then whoHint:SetTextColor(1, 0.45, 0.35) else whoHint:SetTextColor(0.6, 0.6, 0.6) end
    elseif confirmed then
      local st = TCF.LeaderboardServerNow and TCF.LeaderboardServerNow() or 0
      whoText:SetText(string.format("|cffffd166%s|r invited you. Confirmed %s.", short(upr.n), TCF.LeaderboardAgo(upr.ts, st)))
    else
      whoText:SetText(string.format("You named |cffffd166%s|r. Group up once, both with TapCat on.", short(upr.n)))
      local note, col = nil, { 1, 0.82, 0.4 }
      if cand then
        whoText:SetText(string.format("Is |cffffd166%s|r your friend?", safe(cand)))
        note = string.format("You named %s. A player of that name from another realm is in your group.", short(upr.n))
      elseif upr.why == "loop" then
        whoText:SetText(string.format("You named |cffffd166%s|r.", short(upr.n)))
        note, col = "They can't be the one who invited you: they are below you. Press Change.", { 1, 0.45, 0.35 }
      elseif upr.why == "full" then
        whoText:SetText(string.format("You named |cffffd166%s|r.", short(upr.n)))
        note, col = "They have as many invites as Cat family keeps. Press Change.", { 1, 0.45, 0.35 }
      elseif TCF.refNoAnswer then
        note = "No answer yet. They need the newest TapCat, then /reload."
      end
      if note then whoNote:SetText(note); whoNote:SetTextColor(col[1], col[2], col[3]) end
    end
    -- the scrolled part
    local all = lines()
    local total = 0
    for _, e in ipairs(all) do total = total + height(e) end
    -- the most lines you can scroll past and still fill the box
    local maxS, tail = 0, 0
    for i = #all, 1, -1 do
      tail = tail + height(all[i])
      if tail > LIST_H then maxS = i; break end
    end
    self.maxScroll = maxS
    self.scroll = max(0, min(self.scroll or 0, maxS))
    local y, n = 0, 0
    for i = self.scroll + 1, #all do
      local e = all[i]
      local h = height(e)
      if y + h > LIST_H then break end
      n = n + 1
      local r = row(n)
      r:ClearAllPoints(); r:SetPoint("TOPLEFT", list, "TOPLEFT", 0, -y); r:SetHeight(h)
      r.left:SetFontObject(e.kind == "head" and "GameFontNormal" or "GameFontHighlightSmall")
      r.left:SetText(e.kind == "head" and e.text or ("  " .. e.text))
      if e.kind == "head" then r.left:SetTextColor(1, 0.82, 0)
      elseif e.color then r.left:SetTextColor(e.color[1], e.color[2], e.color[3]) else r.left:SetTextColor(1, 1, 1) end
      r.right:SetText(e.right or "")
      if e.rcolor then r.right:SetTextColor(e.rcolor[1], e.rcolor[2], e.rcolor[3]) else r.right:SetTextColor(0.85, 0.85, 0.85) end
      -- a long line on the left gives way to the words on the right
      r.left:SetWidth(VIEW_W - ((e.right and e.right ~= "") and 200 or 0))
      r.hl:SetShown(e.hl and true or false)
      r.entry = e
      r:Show()
      y = y + h
    end
    for i = n + 1, #self.rows do self.rows[i]:Hide(); self.rows[i].entry = nil end
    self.shown = n
    self.lines = all
    more:SetShown(self.scroll + n < #all)
  end

  local acc = 0
  f:SetScript("OnUpdate", function(self, e)
    acc = acc + e
    if acc >= 5 or (TCF.RefDirty() and acc >= 0.5) then acc = 0; self:Refresh() end
  end)
  return f
end

---------------------------------------------------------------- the card for the one-time TapCoins
local CARD_W = 380
local function cardBlocked(self)
  if self.welcome and self.welcome:IsShown() then return true end
  if self.welcomeBack and self.welcomeBack:IsShown() then return true end
  if self.awayPending then return true end
  if self.AwayPopupUp and self:AwayPopupUp() then return true end
  if self.giftCard and self.giftCard:IsShown() then return true end
  local win = self.window
  if win and win.titlePicker and win.titlePicker:IsShown() then return true end
  return false
end

local function createCard(win)
  local U = TCF.UI
  local f = CreateFrame("Frame", "TapCatForeverFamilyCard", win, U.BT)
  f:SetSize(CARD_W, 200)
  if f.SetFrameLevel and win.GetFrameLevel then pcall(f.SetFrameLevel, f, (win:GetFrameLevel() or 1) + 540) end
  if f.SetBackdrop then f:SetBackdrop(U.BACKDROP_DIALOG) end
  if f.SetBackdropBorderColor then f:SetBackdropBorderColor(1, 0.72, 0.3, 1) end
  f:EnableMouse(true)
  f.fill = f:CreateTexture(nil, "BACKGROUND", nil, 1)
  f.fill:SetPoint("TOPLEFT", 11, -12); f.fill:SetPoint("BOTTOMRIGHT", -12, 11)
  f.fill:SetColorTexture(0.09, 0.06, 0.12, 0.97)
  f.band = f:CreateTexture(nil, "BACKGROUND", nil, 2)
  f.band:SetPoint("TOPLEFT", 11, -12); f.band:SetPoint("TOPRIGHT", -12, -12); f.band:SetHeight(58)
  f.band:SetColorTexture(1, 0.6, 0.25, 0.18)
  local veil = CreateFrame("Frame", nil, win)
  veil:SetPoint("TOPLEFT", win, "TOPLEFT", 4, -4); veil:SetPoint("BOTTOMRIGHT", win, "BOTTOMRIGHT", -4, 4)
  if veil.SetFrameLevel and win.GetFrameLevel then pcall(veil.SetFrameLevel, veil, (win:GetFrameLevel() or 1) + 539) end
  veil.tex = veil:CreateTexture(nil, "BACKGROUND"); veil.tex:SetAllPoints(); veil.tex:SetColorTexture(0, 0, 0, 0.55)
  veil:EnableMouse(true)
  veil:Hide()
  f.veil = veil
  f:SetScript("OnShow", function() veil:Show() end)
  f:SetScript("OnHide", function() veil:Hide() end)
  f.close = CreateFrame("Button", nil, f, "UIPanelCloseButton"); f.close:SetPoint("TOPRIGHT", -4, -4)
  f.close:SetScript("OnClick", function() TCF:RefCardDone() end)
  f.icon = f:CreateTexture(nil, "ARTWORK"); f.icon:SetSize(34, 34); f.icon:SetPoint("TOPLEFT", 24, -22)
  f.icon:SetTexture(TCF.Icon("Ability_Druid_CatForm")); f.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  f.title = U.Text(f, "GameFontNormalLarge", "", "LEFT"); f.title:SetPoint("TOPLEFT", f.icon, "TOPRIGHT", 10, -2)
  f.sub = U.Text(f, "GameFontHighlightSmall", "", "LEFT"); f.sub:SetPoint("TOPLEFT", f.title, "BOTTOMLEFT", 0, -4)
  f.sub:SetWidth(CARD_W - 110)
  if f.sub.SetWordWrap then f.sub:SetWordWrap(false) end
  f.rows = {}
  for i = 1, 3 do
    local r = CreateFrame("Frame", nil, f); r:SetSize(CARD_W - 48, 36)
    r.icon = r:CreateTexture(nil, "ARTWORK"); r.icon:SetSize(26, 26); r.icon:SetPoint("LEFT", 0, 0)
    r.icon:SetTexture(TCF.Icon("INV_Misc_Coin_02")); r.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    r.text = U.Text(r, "GameFontHighlight", "", "LEFT"); r.text:SetPoint("TOPLEFT", r.icon, "TOPRIGHT", 10, 2)
    r.text:SetWidth(CARD_W - 48 - 36)
    r.note = U.Text(r, "GameFontDisableSmall", "", "LEFT"); r.note:SetPoint("TOPLEFT", r.text, "BOTTOMLEFT", 0, -3)
    r.note:SetWidth(CARD_W - 48 - 36)
    for _, fs in ipairs({ r.text, r.note }) do if fs.SetWordWrap then fs:SetWordWrap(false) end end
    f.rows[i] = r
  end
  f.xp = U.Text(f, "GameFontHighlightSmall", "", "CENTER"); f.xp:SetWidth(CARD_W - 48)
  f.xp:SetTextColor(0.4, 1, 0.4)
  f.view = U.Button(f, "See your family", 136, 24, function() TCF:RefCardDone(); TCF:ShowCatFamily() end)
  f.ok = U.Button(f, "OK", 100, 24, function() TCF:RefCardDone() end)
  f:Hide()
  return f
end

-- shows the card when there is a grant to tell about, the window is open and nothing else is up; true when it showed
function TCF:RefCardCheck()
  local r = self.RefData and self.RefData()
  local win = self.window
  if not (r and #r.card > 0 and win and win:IsShown()) then return false end
  if cardBlocked(self) then return false end
  local f = self.familyCard or createCard(win)
  self.familyCard = f
  local list = r.card
  local up = false
  for _, g in ipairs(list) do if g.kind == "up" then up = true end end
  f.title:SetText(up and "Welcome to the Cat family" or "Your Cat family grew")
  f.sub:SetText(#list == 1 and (list[1].kind == "up" and string.format("%s invited you, and you grouped up.", short(list[1].n))
    or string.format("You invited %s, and you grouped up.", short(list[1].n))) or "You grouped up with your family.")
  local y = 80
  local shown = min(#list, #f.rows)
  for i, rw in ipairs(f.rows) do
    local g = list[#list - shown + i]
    if g and i <= shown then
      rw.text:SetText(string.format("+%s TapCoins", TCF.Commas(g.coins or 0)))
      rw.note:SetText(g.kind == "up" and string.format("%s invited you. They got a bonus too.", short(g.n))
        or string.format("You invited %s. They got a bonus too.", short(g.n)))
      rw:ClearAllPoints(); rw:SetPoint("TOPLEFT", 24, -y); rw:Show()
      y = y + 40
    else rw:Hide() end
  end
  f.xp:SetText(string.format("+%s cat XP whenever you play together.", pct(REF.XP_BONUS)))
  f.xp:ClearAllPoints(); f.xp:SetPoint("TOP", f, "TOP", 0, -(y + 2))
  y = y + 22
  f.view:ClearAllPoints(); f.ok:ClearAllPoints()
  f.view:SetPoint("BOTTOMRIGHT", f, "BOTTOM", -6, 18); f.ok:SetPoint("BOTTOMLEFT", f, "BOTTOM", 6, 18)
  f.cardH = y + 50
  f:SetHeight(f.cardH)
  f:ClearAllPoints(); f:SetPoint("CENTER", win, "CENTER", 0, 0)
  local scale = TCF.AwayCardScale and TCF.AwayCardScale(win, f.cardH, CARD_W) or 1
  if f.SetScale then f:SetScale(scale) end
  f:Show()
  return true
end

function TCF:RefCardDone()
  local r = self.RefData and self.RefData()
  if r then r.card = {} end
  if self.familyCard then self.familyCard:Hide() end
end

-- the card waits for the window (and for any other card over it)
do
  local w = CreateFrame("Frame")
  local acc = 0
  w:SetScript("OnUpdate", function(_, e)
    acc = acc + e
    if acc < 0.5 then return end
    acc = 0
    if not TCF.db then return end
    local r = TCF.RefData and TCF.RefData()
    if r and #r.card > 0 and not (TCF.familyCard and TCF.familyCard:IsShown()) then TCF:RefCardCheck() end
  end)
end

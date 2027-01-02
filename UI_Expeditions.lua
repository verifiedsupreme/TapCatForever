-- TapCatForever: Expeditions page (send 3 cats away for real time)
-- (1.9.2) a view of the Adventure tab now, not a tab of its own: the switch row at the top of the Adventure
-- tab (Fight, Abilities, Expeditions; UI.lua) opens it, and SelectTab(4) (win.TAB_EXPEDITIONS) or
-- TCF:OpenExpeditions(view) still lands here. Its page sits under that row (19 lower than the other pages),
-- so everything here sits 6 higher than before and the trips are 26 apart.
local ADDON, TCF = ...
local floor, max, min = math.floor, math.max, math.min

TCF.UI.Builders.expeditions = function(page, win)
  local U = TCF.UI
  local Text, Button, Tip, Panel = U.Text, U.Button, U.Tip, U.Panel
  local title = Text(page, "GameFontNormalLarge", "Expeditions", "LEFT"); title:SetPoint("TOPLEFT", 16, -6)
  -- two views: Solo (three of your own cats, two slots) and Party (with group members, its own slot;
  -- built by TCF.UI.BuildPartyExpeditions below)
  local soloPage = CreateFrame("Frame", nil, page); soloPage:SetAllPoints()
  local root = page
  page = soloPage
  -- (1.6.0) trips your other characters had under way when the cats became shared all keep going;
  -- the two rows show the ones back first, this says how many more there are
  local more = Text(page, "GameFontDisableSmall", nil, "LEFT"); more:SetPoint("LEFT", title, "RIGHT", 12, -1)
  local sub = Text(page, "GameFontDisableSmall", "Send three cats away: they bring back TapCoins, XP, chests and materials, even offline.", "LEFT")
  sub:SetPoint("TOPLEFT", 16, -24); sub:SetWidth(530)

  -- active expeditions
  local act = {}
  for i = 1, TCF.MAX_EXPEDITIONS do
    local r = Panel(page, 528, 50, 0.9); r:SetPoint("TOP", 0, -44 - (i - 1) * 54)
    r.icon = r:CreateTexture(nil, "ARTWORK"); r.icon:SetSize(36, 36); r.icon:SetPoint("LEFT", 7, 0)
    r.name = Text(r, "GameFontNormal", nil, "LEFT"); r.name:SetPoint("TOPLEFT", r.icon, "TOPRIGHT", 8, -1)
    r.party = {}
    for k = 1, 3 do
      local t = r:CreateTexture(nil, "ARTWORK"); t:SetSize(18, 18); t:SetPoint("BOTTOMLEFT", r.icon, "BOTTOMRIGHT", 8 + (k - 1) * 20, 0)
      r.party[k] = t
    end
    r.bar = CreateFrame("StatusBar", nil, r); r.bar:SetSize(190, 12); r.bar:SetPoint("BOTTOMLEFT", r.icon, "BOTTOMRIGHT", 72, 2)
    r.bar:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar"); r.bar:SetStatusBarColor(0.9, 0.7, 0.2)
    local bg = r.bar:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0, 0, 0, 0.6)
    r.barText = Text(r.bar, "GameFontHighlightSmall"); r.barText:SetPoint("CENTER")
    r.chance = Text(r, "GameFontHighlightSmall", nil, "RIGHT"); r.chance:SetPoint("TOPRIGHT", -96, -8)
    -- (1.7.17) the supply crate packed for it (UI_Provisions.lua)
    r.crate = TCF.UI.ProvisionBadge(r); r.crate:SetPoint("LEFT", r.bar, "RIGHT", 6, 0)
    -- Claim once they're home; until then (1.7.11) Call back
    r.claim = Button(r, "Claim", 80, 22, function()
      local st = TCF.db.expeditions
      local ex = r.index and st and st.active[r.index]
      if not ex then return end
      if time() >= ex.finish then TCF:ClaimExpedition(r.index); return end
      local e = TCF.EXPEDITION_BY_KEY[ex.key]
      local xp = TCF:AnyCanLevel(ex.members) and TCF.RecallXP(time() - ex.start) or 0
      TCF.UI.ConfirmRecall(e and e.name or "the expedition", xp, false, function()
        local ok, why = TCF:RecallExpedition(ex)
        if not ok and why then TCF:Notice(why, "why") end
        win:Refresh()
      end)
    end)
    r.claim:SetPoint("RIGHT", -8, 0)
    Tip(r.claim, function(tt)
      local st = TCF.db.expeditions
      local ex = r.index and st and st.active[r.index]
      if not ex then return end
      if time() >= ex.finish then
        tt:AddLine("Claim", 1, 0.82, 0); tt:AddLine("Your party is home. Collect what they brought back.", 1, 1, 1, true)
      else
        tt:AddLine("Call back", 1, 0.82, 0)
        tt:AddLine("Your cats come home now with half the XP for the time they were away, but no TapCoins or chests.", 1, 1, 1, true)
      end
    end)
    -- (1.9.1) home: Again claims it and sends the same cats at once (Expeditions.lua)
    r.again = Button(r, "Again", 64, 22, function()
      local ok, why = TCF:ClaimAndSendAgain(r.index)
      if not ok and why then TCF:Notice(why, "why") end
      win:Refresh()
    end)
    r.again:SetPoint("RIGHT", r.claim, "LEFT", -4, 0)
    Tip(r.again, function(tt)
      tt:AddLine("Claim and send again", 1, 0.82, 0)
      tt:AddLine("Collect what they brought back, then send the same three cats on the same expedition.", 1, 1, 1, true)
    end)
    -- under way: Repeat sends it again by itself each time the party is home
    r.rep = CreateFrame("CheckButton", nil, r, "UICheckButtonTemplate")
    r.rep:SetSize(20, 20); r.rep:SetPoint("BOTTOMRIGHT", -150, 3)
    r.repText = Text(r, "GameFontHighlightSmall", "Repeat", "LEFT"); r.repText:SetPoint("LEFT", r.rep, "RIGHT", 1, 0)
    r.rep:SetScript("OnClick", function(b)
      local st = TCF.db.expeditions
      local ex = r.index and st and st.active[r.index]
      if ex then TCF:SetExpeditionRepeat(ex, b:GetChecked()) end
      TCF:PlaySound("click")
    end)
    Tip(r.rep, function(tt)
      tt:AddLine("Repeat", 1, 0.82, 0)
      tt:AddLine("When the party is home, collect what it brought back and send the same cats again, by itself. While you're logged out it waits, and goes again when you log in.", 1, 1, 1, true)
    end)
    r.empty = Text(r, "GameFontDisable", "Free expedition slot", "LEFT"); r.empty:SetPoint("LEFT", 16, 0)
    r.empty:SetWidth(330)
    -- (1.9.1) a free row offers the last trip again: the same cats, the same place
    r.sendAgain = Button(r, "Send again", 96, 22, function()
      if not r.trip then return end
      local ok, why = TCF:SendExpeditionAgain(r.trip)
      if not ok and why then TCF:Notice(why, "why") end
      win:Refresh()
    end)
    r.sendAgain:SetPoint("RIGHT", -8, 0)
    Tip(r.sendAgain, function(tt)
      local trip = r.trip
      local e = trip and TCF.EXPEDITION_BY_KEY[trip.key]
      if not e then return end
      tt:AddLine("Send again", 1, 0.82, 0)
      local names = {}
      for _, c in ipairs(trip.members) do names[#names + 1] = TCF.CLASS_BY_KEY[c] and TCF.CLASS_BY_KEY[c].name or c end
      tt:AddLine(string.format("%s with your %s, %s and %s cats (%s).", e.name, names[1] or "?", names[2] or "?", names[3] or "?", TCF.FormatDuration(e.dur)), 1, 1, 1, true)
      local why = TCF:ExpeditionAgainProblem(trip)
      if why then tt:AddLine(why, 1, 0.5, 0.2, true) end
    end)
    r.againIcons = {}
    for k = 1, 3 do
      local t = r:CreateTexture(nil, "ARTWORK"); t:SetSize(18, 18); t:SetPoint("RIGHT", r.sendAgain, "LEFT", -6 - (3 - k) * 20, 0)
      r.againIcons[k] = t
    end
    act[i] = r
  end
  win.expRows = act

  -- party picker
  win.party = win.party or {}
  local pickLabel = Text(page, "GameFontNormal", "Choose 3 cats:", "LEFT"); pickLabel:SetPoint("TOPLEFT", 16, -156)
  local partyPower = Text(page, "GameFontHighlight", nil, "RIGHT"); partyPower:SetPoint("TOPRIGHT", -16, -156)
  -- (1.7.17) the supply crate for the next trip (UI_Provisions.lua)
  local function chosen()
    local m = {}
    for _, cl in ipairs(TCF.CLASSES) do if win.party[cl.key] then m[#m + 1] = cl.key end end
    return m
  end
  local prov = TCF.UI.ProvisionPicker(page, win, "solo", function() return chosen() end)
  prov:SetPoint("TOPLEFT", 150, -153)
  win.expProvisions = prov
  local picks = {}
  for i, cl in ipairs(TCF.CLASSES) do
    local b = CreateFrame("Button", nil, page)
    b:SetSize(40, 40); b:SetPoint("TOPLEFT", 16 + (i - 1) * 58, -176)
    local t = b:CreateTexture(nil, "ARTWORK"); t:SetAllPoints(); TCF.SetClassIcon(t, cl.key)
    b.tex = t
    b.sel = b:CreateTexture(nil, "OVERLAY"); b.sel:SetPoint("TOPLEFT", -6, 6); b.sel:SetPoint("BOTTOMRIGHT", 6, -6)
    b.sel:SetTexture("Interface\\Buttons\\CheckButtonHilight"); b.sel:SetBlendMode("ADD")
    b.power = Text(page, "GameFontHighlightSmall"); b.power:SetPoint("TOP", b, "BOTTOM", 0, -2)
    b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    b:SetScript("OnClick", function()
      if TCF:IsOnExpedition(cl.key) then return end
      if win.party[cl.key] then win.party[cl.key] = nil
      else
        local n = 0
        for _ in pairs(win.party) do n = n + 1 end
        if n < 3 then win.party[cl.key] = true end
      end
      TCF:PlaySound("click"); win:Refresh()
    end)
    Tip(b, function(tt)
      local cs = TCF:CombatStats(cl.key)
      tt:AddLine(cl.name, cl.color[1], cl.color[2], cl.color[3])
      tt:AddLine(string.format("Level %d   Power %d", TCF:CD(cl.key).level, cs.power), 1, 1, 1)
      tt:AddLine("Power comes from gear and level.", 0.7, 0.7, 0.7)
      if TCF:IsOnExpedition(cl.key) then tt:AddLine("Away on an expedition", 1, 0.6, 0.2) end
    end)
    b.class = cl.key
    picks[i] = b
  end

  -- expedition list
  local rows = {}
  for i, e in ipairs(TCF.EXPEDITIONS) do
    -- (1.9.2: 26 apart, 25 high, so the nine fit under the Adventure tab's switch row)
    local r = Panel(page, 528, 25, 0.8); r:SetPoint("TOP", 0, -233 - (i - 1) * 26)
    local ic = r:CreateTexture(nil, "ARTWORK"); ic:SetSize(20, 20); ic:SetPoint("LEFT", 4, 0); ic:SetTexture(TCF.Icon(e.icon))
    r.name = Text(r, "GameFontNormalSmall", e.name, "LEFT"); r.name:SetPoint("LEFT", ic, "RIGHT", 6, 0)
    r.info = Text(r, "GameFontHighlightSmall", nil, "LEFT"); r.info:SetPoint("LEFT", 200, 0)
    r.chance = Text(r, "GameFontHighlightSmall", nil, "RIGHT"); r.chance:SetPoint("RIGHT", -76, 0)
    r.go = Button(r, "Send", 64, 19, function()
      local members = {}
      for _, cl in ipairs(TCF.CLASSES) do if win.party[cl.key] then members[#members + 1] = cl.key end end
      local ok, why = TCF:StartExpedition(e.key, members, TCF:ProvisionPick("solo"), true)
      if ok then win.party = {} elseif why then TCF:Notice(why, "why") end
      win:Refresh()
    end)
    r.go:SetPoint("RIGHT", -6, 0)
    Tip(r, function(tt)
      tt:AddLine(e.name, 1, 0.82, 0)
      tt:AddLine(string.format("Duration: %s   Recommended party power: %d", TCF.FormatDuration(e.dur), e.rec), 1, 1, 1)
      local function an(n) return (n:match("^[AEIOUaeiou]") and "an " or "a ") .. n end
      -- (1.8.0) a pouch is Prize Tickets for the Ticket Jar now (FairePouches.lua)
      local rewards = string.format("Rewards: %d XP for each cat, about %d TapCoins and a %d%% chance of %s.",
        floor(e.dur / 60 * 5), floor(e.coins * TCF.EXPEDITION_WIN_SHARE), floor(e.chest[2] * 100 + 0.5), TCF.ChestRewardText(e.chest[1], "expedition"))
      if e.rolls > 0 then
        rewards = rewards .. string.format(" Also %d bonus roll%s with a %d%% chance each of %s.", e.rolls, e.rolls == 1 and "" or "s",
          floor(TCF.ExpeditionBonusChance(e) * 100 + 0.5), TCF.ChestRewardText(e.chest[1] == "heroic" and "strong" or "pouch", "expedition"))
      else
        rewards = rewards .. " Short trips are mostly for XP and TapCoins; longer ones bring more chests."
      end
      if e.dchest then
        rewards = rewards .. string.format(" Also a %d%% chance of %s.", floor(e.dchest * 100 + 0.5), an(TCF.CHEST_BY_KEY.dungeon.name))
      end
      if e.hoard then
        rewards = rewards .. string.format(" Also a %d%% chance of %s.", floor(e.hoard * 100 + 0.5), an(TCF.CHEST_BY_KEY.raid.name))
      end
      tt:AddLine(rewards, 0.8, 0.8, 0.8, true)
      if TCF.FaireJarTip and (e.chest[1] == "pouch" or (e.rolls > 0 and e.chest[1] ~= "heroic")) then TCF:FaireJarTip(tt) end
      tt:AddLine("A failed expedition brings back half the XP and only a few TapCoins.", 0.7, 0.7, 0.7, true)
      -- (1.7.17) the field haul and the supply crate (UI_Provisions.lua)
      local m = chosen()
      TCF.UI.FieldHaulTip(tt, e.key, m)
      TCF.UI.ProvisionTripTip(tt, TCF:ProvisionPick("solo"), m, e.dur, e.rec, #m == 3 and TCF:ExpeditionChance(TCF:PartyPower(m), e.rec) or nil)
    end)
    r.exp = e
    rows[i] = r
  end
  win.expTripRows = rows

  local function refresh()
    local st = TCF.db.expeditions or { active = {} }
    local now = time()
    -- the trips back first (so one that can be claimed always has a row)
    local order = {}
    for i in ipairs(st.active) do order[i] = i end
    table.sort(order, function(a, b)
      local fa, fb = st.active[a].finish or 0, st.active[b].finish or 0
      if fa ~= fb then return fa < fb end
      return a < b
    end)
    local hidden = #st.active - #act
    more:SetText(hidden > 0 and string.format("%d more under way, shown when a row is free", hidden) or "")
    -- (1.9.1) the trips that could go again on the free rows: the newest first, not ones whose cats are away
    local trips = {}
    for _, trip in ipairs(TCF:ExpeditionAgainList()) do
      local away = false
      for _, c in ipairs(trip.members or {}) do if TCF:IsOnExpedition(c) then away = true end end
      if not away and TCF.EXPEDITION_BY_KEY[trip.key] then trips[#trips + 1] = trip end
    end
    local freeN = 0
    for i, r in ipairs(act) do
      local ex = order[i] and st.active[order[i]]
      r.index = ex and order[i]
      local show = ex ~= nil
      local home = ex and now >= ex.finish
      r.icon:SetShown(show); r.name:SetShown(show); r.bar:SetShown(show); r.claim:SetShown(show)
      r.chance:SetShown(show and not home)
      r.again:SetShown(home and true or false)
      r.rep:SetShown(show and not home); r.repText:SetShown(show and not home)
      r.rep:SetChecked(ex and ex.rep and true or false)
      r.crate:Set(ex and ex.crate)
      for _, t in ipairs(r.party) do t:SetShown(show) end
      r.empty:SetShown(not show)
      local trip
      if not show then freeN = freeN + 1; trip = trips[freeN] end
      r.trip = trip
      r.sendAgain:SetShown(trip ~= nil)
      for k, t in ipairs(r.againIcons) do
        t:SetShown(trip ~= nil)
        if trip and trip.members[k] then TCF.SetClassIcon(t, trip.members[k]) end
      end
      if trip then
        local e = TCF.EXPEDITION_BY_KEY[trip.key]
        r.empty:SetText(string.format("Free slot. Last time: |cffffd100%s|r", e.name))
        r.sendAgain:SetEnabled(TCF:ExpeditionAgainProblem(trip) == nil)
      else
        r.empty:SetText("Free expedition slot")
      end
      if ex then
        local e = TCF.EXPEDITION_BY_KEY[ex.key]
        r.icon:SetTexture(TCF.Icon(e.icon))
        r.name:SetText(e.name)
        for k, c in ipairs(ex.members) do TCF.SetClassIcon(r.party[k], c) end
        local total = ex.finish - ex.start
        local left = ex.finish - now
        r.bar:SetMinMaxValues(0, total); r.bar:SetValue(min(total, now - ex.start))
        r.barText:SetText(left > 0 and (TCF.FormatDuration(left) .. " left") or "Back home")
        r.chance:SetText(string.format("%d%% success", floor(ex.chance * 100 + 0.5)))
        r.claim:SetText(left > 0 and "Call back" or "Claim")
        r.claim:SetEnabled(true)
        if TCF.SkinMark then TCF:SkinMark(r.claim, "primary", left <= 0) end   -- (look test: Claim is the main action, Skin.lua)
      end
    end
    local members, n = {}, 0
    for _, b in ipairs(picks) do
      local away = TCF:IsOnExpedition(b.class)
      b.tex:SetDesaturated(away and true or false)
      b.sel:SetShown(win.party[b.class] and true or false)
      b.power:SetText(away and "|cffff9933away|r" or TCF.Commas(TCF:CombatStats(b.class).power))
      if win.party[b.class] then n = n + 1; members[#members + 1] = b.class end
    end
    local power = n > 0 and TCF:PartyPower(members) or 0
    partyPower:SetText(n == 3 and string.format("Party power |cffffd100%d|r", power) or string.format("|cff888888%d / 3 chosen|r", n))
    local full = #st.active >= TCF.MAX_EXPEDITIONS
    prov:Refresh()
    for _, r in ipairs(rows) do
      local e = r.exp
      r.info:SetText(string.format("|cffaaaaaa%s   rec. power %s|r", TCF.FormatDuration(e.dur), TCF.Commas(e.rec)))   -- (1.9.2 review: with commas)
      if n == 3 then
        local c, kit = TCF:ProvisionSoloChance(e, members, TCF:ExpeditionChance(power, e.rec))
        local col = c >= 0.8 and "|cff20ff20" or c >= 0.5 and "|cffffd100" or "|cffff5050"
        r.chance:SetText(col .. floor(c * 100 + 0.5) .. "%|r" .. (kit and "|cff66ccff*|r" or ""))
      else
        r.chance:SetText("")
      end
      r.go:SetEnabled(n == 3 and not full)
    end
  end

  -- keep the countdown and the Claim button current while this page is open
  -- (OnUpdate only runs while the page is shown)
  local acc = 0
  page:HookScript("OnUpdate", function(_, elapsed)
    acc = acc + elapsed
    if acc < 1 then return end
    acc = 0
    if TCF.db and TCF.db.expeditions and #TCF.db.expeditions.active > 0 then refresh() end
  end)

  -- Solo / Party switch, top right
  local partyPage = CreateFrame("Frame", nil, root); partyPage:SetAllPoints(); partyPage:Hide()
  local partyRefresh = TCF.UI.BuildPartyExpeditions(partyPage, win)
  win.expView = win.expView or "solo"
  local bSolo, bParty
  local function refreshAll()
    local party = win.expView == "party"
    soloPage:SetShown(not party); partyPage:SetShown(party)
    bSolo:SetEnabled(party); bParty:SetEnabled(not party)
    local inv = TCF.GX and TCF.GX.inv
    local waiting = (inv and inv.state == "invited") or (TCF.GroupExpReady and TCF:GroupExpReady())
    bParty:SetText(waiting and "Party |cff20ff20(1)|r" or "Party")
    -- (1.9.2) and Solo the trips home to claim: the two add up to the Expeditions button's count
    local home = TCF:ExpeditionsReady()
    bSolo:SetText(home > 0 and ("Solo |cff20ff20(" .. home .. ")|r") or "Solo")
    if party then partyRefresh() else refresh() end
  end
  local function setView(v) win.expView = v; TCF:PlaySound("click"); refreshAll() end
  bParty = Button(root, "Party", 74, 20, function() setView("party") end)
  bParty:SetPoint("TOPRIGHT", -16, -4)
  bSolo = Button(root, "Solo", 74, 20, function() setView("solo") end)
  bSolo:SetPoint("RIGHT", bParty, "LEFT", -4, 0)
  Tip(bSolo, function(tt) tt:AddLine("Solo expeditions", 1, 0.82, 0); tt:AddLine("Send three of your own cats. Two at a time.", 1, 1, 1, true) end)
  Tip(bParty, function(tt)
    tt:AddLine("Party expeditions", 1, 0.82, 0)
    tt:AddLine("Send cats out together with group members who have TapCatForever. They have their own slot, so your solo slots stay free.", 1, 1, 1, true)
  end)
  win.expSwitch = { solo = bSolo, party = bParty, soloPage = soloPage, partyPage = partyPage }
  -- an invite or a party back home refreshes the page (PartyExpeditions.lua calls this), and (1.9.2) the
  -- counts on the Adventure tab and its Expeditions button
  TCF.GX.OnChange = function()
    if root:IsVisible() then refreshAll() end
    if win:IsShown() and win.RefreshLight then win:RefreshLight() end
  end
  return refreshAll
end

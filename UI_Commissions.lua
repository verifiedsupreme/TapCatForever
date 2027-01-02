-- TapCatForever: the Weekly Commissions board (1.7.17, Commissions.lua). A panel on the Quests page shows
-- this week's commissions in one line and opens the board: a window with a tab per commission (its three
-- family parts, which cat brings each, the optional provisions and the reward) and a tab for the Seal shop.
-- (1.9.0) and the optional Building materials part from the mine camp (MineTrade.lua).
local ADDON, TCF = ...
local floor, min, max = math.floor, math.min, math.max

local FAMS = TCF.FAMILY_KEYS
local W, H = 600, 556

local function className(cl) local c = TCF.CLASS_BY_KEY and TCF.CLASS_BY_KEY[cl]; return c and c.name or cl end
local function classColor(cl)
  local c = TCF.CLASS_BY_KEY and TCF.CLASS_BY_KEY[cl]
  local col = c and c.color
  if not col then return "ffffffff" end
  return string.format("ff%02x%02x%02x", floor(col[1] * 255), floor(col[2] * 255), floor(col[3] * 255))
end
local function coin(n, size) return TCF.UI.coinStr and TCF.UI.coinStr(n, size or 12) or (TCF.Commas(n) .. " TapCoins") end
local function sealStr(n, size)
  size = size or 12
  return string.format("|T%s:%d:%d|t %d", TCF.Icon(TCF.COMMISSION_SEAL_ICON), size, size, n)
end

-- the cats that can bring a part, its own family's first (a cat of another family sends a courier)
local function giverList(fam)
  local own, other = {}, {}
  for _, cl in ipairs(TCF.TradeClasses(TCF)) do
    if TCF:MainProf(cl) == fam then own[#own + 1] = cl else other[#other + 1] = cl end
  end
  for _, cl in ipairs(other) do own[#own + 1] = cl end
  return own
end
-- the best cat to bring it: one of its family that can, else the one of its family closest to it,
-- else the cat you are playing (as a courier)
local function bestGiver(cm, fam)
  local best, bestFill
  for _, cl in ipairs(giverList(fam)) do
    if TCF:MainProf(cl) == fam then
      local need = TCF:CommissionNeed(cm, fam, cl)
      local fill = 0
      for _, e in ipairs(need) do fill = fill + min(1, e.have / max(1, e.n)) end
      fill = fill / max(1, #need)
      if not best or fill > bestFill then best, bestFill = cl, fill end
    end
  end
  return best or TCF.db.class
end

---------------------------------------------------------------- the board window
function TCF:CreateCommissionWindow()
  local U = TCF.UI
  local Text, Button, Panel, Tip = U.Text, U.Button, U.Panel, U.Tip
  local f = CreateFrame("Frame", "TapCatForeverCommissions", UIParent, U.BT)
  f:SetSize(W, H)
  f:SetPoint("CENTER", 0, 30)
  f:SetFrameStrata("DIALOG"); f:SetToplevel(true)
  f:EnableMouse(true); f:SetMovable(true); f:RegisterForDrag("LeftButton")
  f:SetScript("OnDragStart", f.StartMoving); f:SetScript("OnDragStop", f.StopMovingOrSizing)
  if f.SetBackdrop then f:SetBackdrop(U.BACKDROP_DIALOG) end
  f:Hide()
  if UISpecialFrames then tinsert(UISpecialFrames, "TapCatForeverCommissions") end
  f.title = Text(f, "GameFontNormalLarge", "Weekly Commissions"); f.title:SetPoint("TOP", 0, -18)
  local close = CreateFrame("Button", nil, f, "UIPanelCloseButton"); close:SetPoint("TOPRIGHT", -6, -6)
  f.sub = Text(f, "GameFontHighlightSmall", nil, "CENTER"); f.sub:SetPoint("TOP", f.title, "BOTTOM", 0, -6); f.sub:SetWidth(W - 60)
  f.sel = {}       -- [commission index .. fam] = the class chosen to bring that part
  f.tab = 1

  -- tabs: one per commission, then the Seal shop
  f.tabs = {}
  for i = 1, 4 do
    local b = Button(f, "", i == 4 and 110 or 146, 22, function() f.tab = i; TCF:PlaySound("click"); f:Refresh() end)
    b:SetPoint("TOPLEFT", 24 + (i - 1) * 150, -64)
    f.tabs[i] = b
  end

  ------------------------------------------------ a commission
  local cv = CreateFrame("Frame", nil, f); cv:SetPoint("TOPLEFT", 0, -92); cv:SetSize(W, H - 92)
  f.commView = cv
  local head = Panel(cv, W - 40, 72, 0.9); head:SetPoint("TOP", 0, 0)
  f.commHead = head
  head.icon = head:CreateTexture(nil, "ARTWORK"); head.icon:SetSize(44, 44); head.icon:SetPoint("LEFT", 10, 0)
  head.name = Text(head, "GameFontNormal", nil, "LEFT"); head.name:SetPoint("TOPLEFT", 64, -8); head.name:SetWidth(330)
  head.desc = Text(head, "GameFontHighlightSmall", nil, "LEFT"); head.desc:SetPoint("TOPLEFT", head.name, "BOTTOMLEFT", 0, -4); head.desc:SetWidth(330)
  head.reward = Text(head, "GameFontHighlight", nil, "RIGHT"); head.reward:SetPoint("TOPRIGHT", -12, -10)
  head.claim = Button(head, "Claim", 110, 22, function()
    local ok, why = TCF:CommissionClaim(f.tab)
    if not ok and why then TCF:Notice(why, "why") end
    f:Refresh()
  end)
  head.claim:SetPoint("BOTTOMRIGHT", -10, 8)
  Tip(head.claim, function(tt)
    local cm = f.cm
    if not cm then return end
    local coins, chest, seals, tickets = TCF:CommissionReward(cm)
    local ch = TCF.CHEST_BY_KEY[chest]
    tt:AddLine("The reward, for your whole account", 1, 0.82, 0)
    tt:AddLine(string.format("%s TapCoins, %s %s%s %d Commission Seal%s%s.", TCF.Commas(coins), ch and (ch.name:find("^[AEIOU]") and "an" or "a") or "a",
      ch and ch.name or "chest", tickets > 0 and "," or " and", seals, seals == 1 and "" or "s",
      tickets > 0 and string.format(" and %d Prize Tickets for Sayge's Darkmoon Deck", tickets) or ""), 1, 1, 1, true)
    tt:AddLine("It can be claimed once all three parts are in. The chest goes to the cat you are playing.", 0.8, 0.8, 0.8, true)
    if cm.prov and not TCF:CommissionProvDone(cm) then
      tt:AddLine("Deliver the provisions first for one more Seal and a quarter more TapCoins.", 0.4, 1, 0.4, true)
    end
    if type(cm.build) == "table" and not TCF:CommissionBuildDone(cm) then
      tt:AddLine("Deliver the building materials first for one more Seal and a quarter more TapCoins.", 0.4, 1, 0.4, true)
    end
  end)

  f.parts = {}
  for k, fam in ipairs(FAMS) do
    local r = Panel(cv, W - 40, 66, 0.85); r:SetPoint("TOP", 0, -78 - (k - 1) * 70)
    r.fam = fam
    r.icon = r:CreateTexture(nil, "ARTWORK"); r.icon:SetSize(36, 36); r.icon:SetPoint("TOPLEFT", 8, -8)
    r.icon:SetTexture(TCF.Icon(TCF.FAMILIES[fam].icon))
    r.title = Text(r, "GameFontNormal", nil, "LEFT"); r.title:SetPoint("TOPLEFT", 52, -6); r.title:SetWidth(330)
    r.need = Text(r, "GameFontHighlightSmall", nil, "LEFT"); r.need:SetPoint("TOPLEFT", r.title, "BOTTOMLEFT", 0, -3); r.need:SetWidth(345)
    r.fee = Text(r, "GameFontDisableSmall", nil, "LEFT"); r.fee:SetPoint("BOTTOMLEFT", 52, 6); r.fee:SetWidth(345)
    for _, fs in ipairs({ r.title, r.fee }) do if fs.SetWordWrap then fs:SetWordWrap(false) end end
    r.who = Button(r, "", 150, 22, function()
      local list = giverList(fam)
      if #list == 0 then return end
      local key = f.tab .. fam
      local cur = f.sel[key] or (f.cm and bestGiver(f.cm, fam))
      local idx = 0
      for i, cl in ipairs(list) do if cl == cur then idx = i end end
      f.sel[key] = list[idx % #list + 1]
      TCF:PlaySound("click")
      f:Refresh()
    end)
    r.who:SetPoint("TOPRIGHT", -8, -7)
    Tip(r.who, function(tt)
      tt:AddLine("Which cat brings it", 1, 0.82, 0)
      tt:AddLine(string.format("Click to choose another of your cats. A cat that gathers %s brings exactly what the part asks for, from its own bags.",
        TCF.COMMISSION_PART_NAMES[fam]:lower()), 1, 1, 1, true)
      tt:AddLine("A cat of another family can hire a courier instead: it pays TapCoins and brings three times as much of its own family's goods of the same tiers. A courier earns reputation but no Renown points.", 1, 0.65, 0.2, true)
    end)
    r.go = Button(r, "Hand in", 150, 22, function()
      local who = r.giver
      if not who then return end
      local ok, why = TCF:CommissionTurnIn(f.tab, fam, who)
      if not ok and why then TCF:Notice(why, "why") end
      f:Refresh()
    end)
    r.go:SetPoint("BOTTOMRIGHT", -8, 7)
    Tip(r.go, function(tt)
      local cm, who = f.cm, r.giver
      if not (cm and who) then return end
      local _, courier = TCF:CommissionNeed(cm, fam, who)
      local T = TCF:CommissionTier(cm)
      tt:AddLine(courier and "Hire a courier" or "Hand in this part", 1, 0.82, 0)
      tt:AddLine(string.format("Your %s cat gives the goods listed and pays a shipping fee of %s Trade Gold (about ten minutes of its income).",
        className(who), TCF.GoldStr(TCF:CommissionShipFee(who))), 1, 1, 1, true)
      tt:AddLine("Rare finds and daily materials can be any kind your cat's family makes. The biggest piles go first.", 0.8, 0.8, 0.8, true)
      if courier then
        tt:AddLine(string.format("A courier also costs %s TapCoins, and needs three times the goods.", TCF.Commas(T.courier)), 1, 0.65, 0.2, true)
      end
      if courier then
        tt:AddLine(string.format("Pays that cat +%d guild reputation right away. Renown points go only to a cat of the part's own family.", T.rep), 0.4, 1, 0.4, true)
      else
        tt:AddLine(string.format("Pays that cat +%d guild reputation and +%d Renown points right away.", T.rep, T.rp), 0.4, 1, 0.4, true)
      end
      local why = TCF:CommissionPartProblem(f.tab, fam, who)
      if why then tt:AddLine(why, 1, 0.3, 0.3, true) end
    end)
    f.parts[k] = r
  end

  -- provisions (Master and Grand)
  local pv = Panel(cv, W - 40, 50, 0.85); pv:SetPoint("TOP", 0, -78 - 3 * 70)
  pv.title = Text(pv, "GameFontNormalSmall", "Provisions (optional)", "LEFT"); pv.title:SetPoint("TOPLEFT", 10, -6)
  pv.note = Text(pv, "GameFontDisableSmall", nil, "LEFT"); pv.note:SetPoint("BOTTOMLEFT", 10, 7); pv.note:SetWidth(150)
  pv.note:SetText("+1 Seal, +25% TapCoins")
  pv.items = {}
  for i, kind in ipairs({ "dish", "bandage", "potion" }) do
    local it = CreateFrame("Frame", nil, pv); it:SetSize(130, 40); it:SetPoint("LEFT", 160 + (i - 1) * 134, 0)
    it.icon = it:CreateTexture(nil, "ARTWORK"); it.icon:SetSize(26, 26); it.icon:SetPoint("LEFT", 0, 0)
    it.icon:SetTexture(TCF.Icon(TCF.COMMISSION_PROV_ICONS[kind]))
    it.text = Text(it, "GameFontHighlightSmall", nil, "LEFT"); it.text:SetPoint("TOPLEFT", 30, -2); it.text:SetWidth(100)
    it.btn = Button(it, "Give", 60, 18, function()
      local ok, why = TCF:CommissionProvide(f.tab, kind)
      if not ok and why then TCF:Notice(why, "why") end
      f:Refresh()
    end)
    it.btn:SetPoint("BOTTOMLEFT", 30, 0)
    it:EnableMouse(true)
    Tip(it, function(tt)
      local cm = f.cm
      local e = cm and cm.prov and cm.prov[kind]
      if not e then return end
      local who, have = TCF:CommissionProvGiver(kind)
      tt:AddLine(string.format("%s %s", TCF.Commas(e.n), TCF.COMMISSION_PROV_NAMES[kind]), 1, 0.82, 0)
      tt:AddLine(string.format("Any kind of %s, all from one cat. Your %s cat has the most (%s), so it gives them. There is no shipping fee.",
        TCF.COMMISSION_PROV_NAMES[kind], className(who), TCF.Commas(have)), 1, 1, 1, true)
      tt:AddLine("With all three in, the commission pays one more Seal and a quarter more TapCoins.", 0.4, 1, 0.4, true)
    end)
    it.kind = kind
    pv.items[i] = it
  end
  f.prov = pv

  -- (1.9.0) Building materials (any tier, once the mine camp makes them)
  local bv = Panel(cv, W - 40, 50, 0.85); bv:SetPoint("TOP", 0, -78 - 3 * 70)
  bv.title = Text(bv, "GameFontNormalSmall", "Building materials (optional)", "LEFT"); bv.title:SetPoint("TOPLEFT", 10, -6)
  bv.note = Text(bv, "GameFontDisableSmall", "+1 Seal, +25% TapCoins", "LEFT"); bv.note:SetPoint("BOTTOMLEFT", 10, 7); bv.note:SetWidth(128)
  bv.items = {}
  -- (M5 review) 88 apart from x 140, so a name gets 61 px in the 9 pt font ("Thorium Bars" fits; it was 58 px
  -- in the small font); the fourth ends at 490, short of the Give button
  for i = 1, 4 do
    local it = CreateFrame("Frame", nil, bv); it:SetSize(86, 40); it:SetPoint("LEFT", 140 + (i - 1) * 88, 0)
    it.icon = it:CreateTexture(nil, "ARTWORK"); it.icon:SetSize(22, 22); it.icon:SetPoint("LEFT", 0, 0)
    it.text = Text(it, "GameFontHighlightSmall", nil, "LEFT"); it.text:SetPoint("TOPLEFT", 25, -3); it.text:SetWidth(61)
    it.name = Text(it, "GameFontDisableSmall", nil, "LEFT"); it.name:SetPoint("TOPLEFT", 25, -17); it.name:SetWidth(61)
    if it.name.SetFont then it.name:SetFont(STANDARD_TEXT_FONT or "Fonts\\FRIZQT__.TTF", 9, "") end
    for _, fs in ipairs({ it.text, it.name }) do if fs.SetWordWrap then fs:SetWordWrap(false) end end
    bv.items[i] = it
  end
  bv.btn = Button(bv, "Give", 60, 20, function()
    local ok, why = TCF:CommissionBuildGive(f.tab)
    if not ok and why then TCF:Notice(why, "why") end
    f:Refresh()
  end)
  bv.btn:SetPoint("RIGHT", -8, 0)
  bv:EnableMouse(true)
  Tip(bv, function(tt)
    local cm = f.cm
    if not (cm and type(cm.build) == "table") then return end
    tt:AddLine("Building materials", 1, 0.82, 0)
    tt:AddLine("Cut Stone, Bricks, Glass and bars from your mine camp, all from one cat. There is no shipping fee. Send to cat in the Bag's Mine tab moves mine goods between your cats for free.", 1, 1, 1, true)
    local who = TCF:CommissionBuildGiver(cm)
    tt:AddLine(string.format("Your %s cat would give them.", className(who)), 0.8, 0.8, 0.8, true)
    tt:AddLine("With them in, the commission pays one more Seal and a quarter more TapCoins.", 0.4, 1, 0.4, true)
  end)
  Tip(bv.btn, function(tt)
    tt:AddLine("Give the building materials", 1, 0.82, 0)
    tt:AddLine("Takes them from the cat that has all of them, the cat you play first.", 1, 1, 1, true)
  end)
  f.build = bv

  f.help = Text(cv, "GameFontDisableSmall", nil, "LEFT"); f.help:SetPoint("BOTTOMLEFT", 24, 18); f.help:SetWidth(W - 48)
  f.help:SetText("New commissions are posted at each weekly reset, and unclaimed ones leave with them. Each cat can only give from its own bags, so your Mining, Skinning and Tailoring cats work together. Amounts grow with your best Renown in each family.")

  ------------------------------------------------ the Seal shop
  local sv = CreateFrame("Frame", nil, f); sv:SetPoint("TOPLEFT", 0, -92); sv:SetSize(W, H - 92)
  f.shopView = sv
  sv.head = Text(sv, "GameFontHighlight", nil, "LEFT"); sv.head:SetPoint("TOPLEFT", 26, -4); sv.head:SetWidth(W - 52)
  f.shop = {}
  for i, e in ipairs(TCF.COMMISSION_SHOP) do
    local r = Panel(sv, W - 40, 62, 0.85); r:SetPoint("TOP", 0, -30 - (i - 1) * 68)
    r.icon = r:CreateTexture(nil, "ARTWORK"); r.icon:SetSize(40, 40); r.icon:SetPoint("LEFT", 10, 0)
    r.icon:SetTexture(TCF.Icon(e.icon))
    r.name = Text(r, "GameFontNormal", e.name, "LEFT"); r.name:SetPoint("TOPLEFT", 60, -10); r.name:SetWidth(330)
    r.desc = Text(r, "GameFontHighlightSmall", e.desc, "LEFT"); r.desc:SetPoint("TOPLEFT", r.name, "BOTTOMLEFT", 0, -4); r.desc:SetWidth(330)
    r.cost = Text(r, "GameFontHighlight", nil, "RIGHT"); r.cost:SetPoint("TOPRIGHT", -14, -10)
    r.btn = Button(r, "Buy", 100, 22, function()
      local ok, why = TCF:CommissionBuy(e.key)
      if not ok and why then TCF:Notice(why, "why") end
      f:Refresh()
    end)
    r.btn:SetPoint("BOTTOMRIGHT", -10, 8)
    r:EnableMouse(true)
    Tip(r, function(tt)
      local c = e.kind == "companion" and TCF.COMPANION_BY_KEY[e.key]
      if c and TCF.CompanionTooltip then TCF:CompanionTooltip(tt, c)
      else
        tt:AddLine(e.name, 1, 0.82, 0)
        tt:AddLine(e.desc, 1, 1, 1, true)
        tt:AddLine("Show it by clicking your cat's title in the main window.", 0.8, 0.8, 0.8, true)
      end
    end)
    r.entry = e
    f.shop[i] = r
  end
  sv.help = Text(sv, "GameFontDisableSmall", nil, "LEFT"); sv.help:SetPoint("BOTTOMLEFT", 24, 18); sv.help:SetWidth(W - 48)
  sv.help:SetText("Commission Seals come only from finished Weekly Commissions: 1 for a Journeyman, 2 for a Master and 3 for a Grand one, plus 1 more for each optional part: the provisions and the building materials. They belong to your whole account.")

  ------------------------------------------------ refresh
  local acc = 0
  f:SetScript("OnUpdate", function(_, e) acc = acc + e; if acc > 1 then acc = 0; f:Refresh() end end)
  f:SetScript("OnShow", function() f:Refresh() end)

  function f:Refresh()
    local list, st = TCF:CommissionBoard()
    self.sub:SetText(string.format("Posted each week for your whole account.  Commission Seals: %s", sealStr(st.seals, 14)))
    if self.tab ~= 4 and not list[self.tab] then self.tab = #list > 0 and 1 or 4 end
    for i = 1, 3 do
      local b, cm = self.tabs[i], list[i]
      b:SetShown(cm ~= nil)
      if cm then
        local T = TCF:CommissionTier(cm)
        local mark = cm.claimed and "|cff888888" or (TCF:CommissionReady(i) and "|cff20ff20" or "")
        b:SetText(mark .. T.name:gsub(" Commission", "") .. string.format(" %d/3", TCF:CommissionPartsIn(cm)) .. (mark ~= "" and "|r" or ""))
      end
      if i == self.tab then b:LockHighlight() else b:UnlockHighlight() end
    end
    self.tabs[4]:SetText("Seal Shop")
    if self.tab == 4 then self.tabs[4]:LockHighlight() else self.tabs[4]:UnlockHighlight() end
    self.commView:SetShown(self.tab ~= 4)
    self.shopView:SetShown(self.tab == 4)
    if self.tab == 4 then
      self.shopView.head:SetText(string.format("You have %s Commission Seals.", sealStr(st.seals, 14)))
      for _, r in ipairs(self.shop) do
        local e = r.entry
        local owned = TCF:CommissionShopOwned(e.key)
        r.cost:SetText(sealStr(e.seals, 14))
        r.btn:SetText(owned and "Owned" or "Buy")
        r.btn:SetEnabled(not owned and st.seals >= e.seals)
        r.icon:SetDesaturated(not owned)
      end
      return
    end
    local cm = list[self.tab]
    self.cm = cm
    if not cm then return end
    local tpl, T = TCF:CommissionTemplate(cm), TCF:CommissionTier(cm)
    head.icon:SetTexture(TCF.Icon(tpl.icon)); head.icon:SetDesaturated(cm.claimed)
    head.name:SetText(string.format("%s  |cff999999%s|r", tpl.name, T.name))
    head.desc:SetText(tpl.desc)
    local coins, chest, seals, tickets = TCF:CommissionReward(cm)
    local ch = TCF.CHEST_BY_KEY[chest]
    head.reward:SetText(coin(coins, 13) .. (ch and ("  |T" .. TCF.Icon(ch.icon) .. ":16:16|t") or "") .. "  " .. sealStr(seals, 14)
      .. (tickets > 0 and TCF.FaireTicketStr and ("  " .. TCF.FaireTicketStr(tickets, 14)) or ""))
    head.claim:SetText(cm.claimed and "Claimed" or "Claim")
    head.claim:SetEnabled(TCF:CommissionReady(self.tab))
    for _, r in ipairs(self.parts) do
      local fam, part = r.fam, cm.parts[r.fam]
      if part.done then
        r.giver = nil
        r.title:SetText(string.format("%s  |cff20ff20done|r", TCF.COMMISSION_PART_NAMES[fam]))
        r.need:SetText(string.format("Brought by your |c%s%s|r cat%s.", classColor(part.by), className(part.by), part.courier and " (by courier)" or ""))
        r.fee:SetText("")
        r.who:Hide(); r.go:Hide()
        r.icon:SetDesaturated(true)
      else
        local key = self.tab .. fam
        local who = self.sel[key]
        if not who or not TCF.db.classData[who] then who = bestGiver(cm, fam) end
        r.giver = who
        local need, courier = TCF:CommissionNeed(cm, fam, who)
        local bits = {}
        for _, e in ipairs(need) do
          bits[#bits + 1] = string.format("%s%s/%s|r %s", e.have >= e.n and "|cff20ff20" or "|cffff5050",
            TCF.FormatBig(min(e.have, e.n)), TCF.FormatBig(e.n), e.name)
        end
        r.title:SetText(string.format("%s  |cff999999from a %s cat%s|r", TCF.COMMISSION_PART_NAMES[fam], TCF.FAMILIES[fam].name,
          courier and ", or a courier" or ""))
        r.need:SetText(table.concat(bits, ",  "))
        r.fee:SetText(string.format("Shipping %s%s.  Pays +%d reputation%s.", TCF.GoldStr(TCF:CommissionShipFee(who), 10),
          courier and string.format(" and %s TapCoins", TCF.Commas(T.courier)) or "", T.rep,
          courier and "" or string.format(", +%d Renown points", T.rp)))
        r.who:SetText(string.format("|c%s%s|r cat%s", classColor(who), className(who), courier and " (courier)" or ""))
        r.go:SetText(courier and "Send courier" or "Hand in")
        r.go:SetEnabled(TCF:CommissionPartProblem(self.tab, fam, who) == nil)
        r.who:Show(); r.go:Show()
        r.icon:SetDesaturated(false)
      end
    end
    local pv = self.prov
    pv:SetShown(cm.prov ~= nil)
    if cm.prov then
      for _, it in ipairs(pv.items) do
        local e = cm.prov[it.kind]
        if e.done then
          it.text:SetText(string.format("|cff20ff20%s %s|r", TCF.Commas(e.n), TCF.COMMISSION_PROV_NAMES[it.kind]))
          it.btn:SetText("Done"); it.btn:SetEnabled(false)
        else
          local _, have = TCF:CommissionProvGiver(it.kind)
          it.text:SetText(string.format("%s%s/%s|r %s", have >= e.n and "|cff20ff20" or "|cffff5050", TCF.Commas(min(have, e.n)), TCF.Commas(e.n), TCF.COMMISSION_PROV_NAMES[it.kind]))
          it.btn:SetText("Give"); it.btn:SetEnabled(have >= e.n and not cm.claimed)
        end
      end
    end
    -- (1.9.0) Building materials: under the provisions, or in their place
    local bv = self.build
    local hasBuild = type(cm.build) == "table" and type(cm.build.mats) == "table"
    bv:SetShown(hasBuild)
    if hasBuild then
      bv:ClearAllPoints(); bv:SetPoint("TOP", 0, -78 - 3 * 70 - (cm.prov and 54 or 0))
      local done = TCF:CommissionBuildDone(cm)
      local who = TCF:CommissionBuildGiver(cm)
      local need = TCF:CommissionBuildNeed(cm, who)
      for i, it in ipairs(bv.items) do
        local e = need[i]
        it:SetShown(e ~= nil)
        if e then
          local m = TCF.MAT_BY_KEY[e.key]
          it.icon:SetTexture(TCF.Icon(m and m.icon or "INV_Misc_QuestionMark"))
          it.icon:SetDesaturated(done and true or false)
          if done then it.text:SetText("|cff20ff20" .. TCF.Commas(e.n) .. "|r")
          else it.text:SetText(string.format("%s%s/%s|r", e.have >= e.n and "|cff20ff20" or "|cffff5050", TCF.FormatBig(min(e.have, e.n)), TCF.FormatBig(e.n))) end
          it.name:SetText(e.name)
        end
      end
      local _, ok = TCF:CommissionBuildGiver(cm)
      bv.btn:SetText(done and "Done" or "Give")
      bv.btn:SetEnabled(not done and ok and not cm.claimed)
    end
  end
  return f
end

function TCF:ToggleCommissions()
  local f = self.commissionWin or self:CreateCommissionWindow()
  self.commissionWin = f
  if f:IsShown() then f:Hide() else f:Show(); f:Refresh() end
end

---------------------------------------------------------------- the Quests page panel
-- built by the Quests page (UI.lua) under the weekly quest
function TCF.UI.CommissionPanel(qp, win)
  local U = TCF.UI
  local p = U.Panel(qp, 508, 52, 0.85); p:SetPoint("TOP", 0, -358)
  p.icon = p:CreateTexture(nil, "ARTWORK"); p.icon:SetSize(36, 36); p.icon:SetPoint("LEFT", 10, 0)
  p.icon:SetTexture(TCF.Icon(TCF.COMMISSION_ICON))
  p.name = U.Text(p, "GameFontNormal", "Weekly Commissions", "LEFT"); p.name:SetPoint("TOPLEFT", 56, -8)
  p.text = U.Text(p, "GameFontHighlightSmall", nil, "LEFT"); p.text:SetPoint("TOPLEFT", p.name, "BOTTOMLEFT", 0, -4); p.text:SetWidth(330)
  p.btn = U.Button(p, "Open board", 100, 22, function() TCF:ToggleCommissions(); TCF:PlaySound("click") end)
  p.btn:SetPoint("RIGHT", -10, 0)
  if TCF.SkinMark then TCF:SkinMark(p.btn, "primary") end   -- (look test: the main action, Skin.lua)
  p:EnableMouse(true)
  U.Tip(p, function(tt)
    tt:AddLine("Weekly Commissions", 1, 0.82, 0)
    tt:AddLine("At each weekly reset the Guildhall posts big commissions that need ore, leather and cloth. Each of your cats can only give from its own bags, so your Mining, Skinning and Tailoring cats work together on them. A cat of another family can hire a courier instead.", 1, 1, 1, true)
    tt:AddLine("A finished commission pays TapCoins, a chest, Commission Seals and Prize Tickets (20, 40 or 60 by tier) for your whole account. Seals buy a title and companion cats you can't get anywhere else.", 0.4, 1, 0.4, true)
  end)
  function p:Update()
    local n, open, ready, seals = TCF:CommissionSummary()
    if n == 0 then
      self.text:SetText(string.format("The first one is posted once one of your cats opens its %s spot.  Seals: %d",
        ({ "first", "second", "third", "fourth", "fifth", "sixth", "seventh" })[TCF.COMMISSION_TIERS[1].reach] or "third", seals))
      return
    end
    local bits = { string.format("%d posted this week", n) }
    if ready > 0 then bits[#bits + 1] = string.format("|cff20ff20%d ready to claim|r", ready)
    elseif open == 0 and n > 0 then bits[#bits + 1] = "all done" end
    bits[#bits + 1] = string.format("Seals: %d", seals)
    self.text:SetText(table.concat(bits, ",  "))
  end
  return p
end

-- TapCatForever: Boss Prep on the Adventure page (on top of UI_Adventure.lua, UI_AdventureInfo.lua and
-- UI_Satchel.lua), and the ward charm rows of the Crafting list (UI_Professions.lua calls
-- TCF.UI.WardRecipeRow, so its page builder needs no new locals). BossPrep.lua has the rules.
--   * the threat badge in the fight panel's top-left corner: the zone's boss threats, and whether the
--     cat is warded against the boss it fights now
--   * the ward toggle in the satchel strip: use the best ward by itself before a boss with a threat
local ADDON, TCF = ...
local floor, max, min = math.floor, math.max, math.min

local function show(f, on) if on then f:Show() else f:Hide() end end

---------------------------------------------------------------- Crafting list: a ward charm's row
function TCF.UI.WardRecipeRow(r, rec, it, s, lockedRow, skillTxt)
  show(r.cell, false); show(r.gearBtn, false)
  r.pot.tex:SetTexture(TCF.Icon(it.icon))
  r.pot.tex:SetDesaturated(lockedRow and true or false)
  r.pot.tex:SetAlpha(lockedRow and 0.55 or 1)
  local have = floor(s.mats[it.id] or 0)
  r.pot.count:SetText(have > 0 and have or "")
  local col = lockedRow and "|cff888888" or ("|c" .. TCF.RARITY[it.rarity].hex)
  r.name:SetText(col .. it.name .. "|r" .. (skillTxt or ""))
  r.info:SetText(string.format("|cff66ccffWard charm|r  |cffcccccc%s for %s|r", TCF.WardEffectText(it), TCF.FormatDuration(TCF:WardMinutes(it) * 60)))
  r.delta:SetText("")
  r.drink:SetEnabled(have > 0)
end

---------------------------------------------------------------- the threat badge's tooltip
local function threatTooltip(tt)
  local cd = TCF:CD()
  local adv = cd.adv
  local t = TCF:AdvTier(adv.tier)
  local threats = TCF.ZoneThreats(adv.tier)
  tt:AddLine(t.name .. ": boss threats", 1, 0.82, 0)
  for _, e in ipairs(threats) do
    local sc = TCF.WARD_SCHOOLS[e.school]
    local cut = TCF:WardCut(e.school, adv.tier)
    tt:AddLine(string.format("|c%s%s|r: %s", sc.colour, sc.name, table.concat(e.bosses, ", ")), 1, 1, 1, true)
    tt:AddLine(cut > 0 and string.format("   Warded: they deal %d%% less damage to your cat.", floor(cut * 100 + 0.5))
      or "   Not warded.", cut > 0 and 0.2 or 0.7, cut > 0 and 1 or 0.7, cut > 0 and 0.2 or 0.7, true)
  end
  tt:AddLine(" ")
  tt:AddLine(string.format("A protection potion of the right school makes these bosses deal %d%% less damage; a Greater potion or a ward charm, %d%%. Trash packs aren't affected.",
    floor(TCF.WARD_CUT[1] * 100 + 0.5), floor(TCF.WARD_CUT[2] * 100 + 0.5)), 1, 1, 1, true)
  if (t.min or 1) < TCF.WARD_FULL_MIN then
    tt:AddLine(string.format("This zone is under level %d, so every ward works like a plain one here (%d%%).", TCF.WARD_FULL_MIN, floor(TCF.WARD_CUT[1] * 100 + 0.5)), 1, 0.6, 0.3, true)
  end
  local line = TCF:WardLine()
  tt:AddLine(line and ("Your ward: " .. line) or "Your cat has no ward up.", 0.6, 0.8, 1, true)
  tt:AddLine("The recipes come from your guild's Quartermaster. Wards have their own slot, so they never replace your potion or Well Fed. With the satchel's ward toggle on, your cat uses the right ward by itself before each boss.", 0.8, 0.8, 0.8, true)
end

---------------------------------------------------------------- the Adventure page
local build = TCF.UI.Builders.adventure
TCF.UI.Builders.adventure = function(page, win)
  local refresh = build(page, win)
  local U = TCF.UI
  local Text, Tip = U.Text, U.Tip

  -- the badge, in the fight panel's top-left corner (under the level-gap line when that shows)
  local scene = page.advGapBar and page.advGapBar:GetParent() or page
  local badge = CreateFrame("Frame", nil, scene)
  badge:SetSize(230, 20)
  if badge.SetFrameLevel and scene.GetFrameLevel and scene:GetFrameLevel() then badge:SetFrameLevel(scene:GetFrameLevel() + 24) end
  local bg = badge:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0, 0, 0, 0.55)
  badge.icons = {}
  for i = 1, 3 do   -- Dire Maul has three schools
    local ic = badge:CreateTexture(nil, "ARTWORK"); ic:SetSize(16, 16); ic:SetPoint("LEFT", 3 + (i - 1) * 17, 0)
    ic:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    badge.icons[i] = ic
  end
  badge.text = Text(badge, "GameFontNormalSmall", nil, "LEFT"); badge.text:SetPoint("LEFT", 40, 0); badge.text:SetWidth(186)
  if badge.text.SetWordWrap then badge.text:SetWordWrap(false) end
  badge:EnableMouse(true)
  Tip(badge, function(tt) threatTooltip(tt) end)
  badge:Hide()
  page.advThreat = badge

  -- the ward toggle, after the satchel's refill box
  local strip, refill = page.advSatchel, page.advSatchelRefill
  local toggle
  if strip then
    toggle = CreateFrame("Button", nil, strip)
    toggle:SetSize(22, 22)
    if refill then toggle:SetPoint("LEFT", refill, "RIGHT", 2, 0) else toggle:SetPoint("LEFT", strip, "RIGHT", 2, 0) end
    toggle.bg = toggle:CreateTexture(nil, "BACKGROUND"); toggle.bg:SetAllPoints(); toggle.bg:SetColorTexture(0, 0, 0, 0.6)
    toggle.icon = toggle:CreateTexture(nil, "ARTWORK"); toggle.icon:SetPoint("TOPLEFT", 1, -1); toggle.icon:SetPoint("BOTTOMRIGHT", -1, 1)
    toggle.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    toggle.icon:SetTexture(TCF.Icon("Spell_Holy_SealOfProtection"))
    if toggle.SetHighlightTexture then toggle:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD") end
    toggle:SetScript("OnClick", function()
      TCF:SetWardPocket(not TCF:WardPocketOn())
      TCF:PlaySound("click")
      win:Refresh()
    end)
    Tip(toggle, function(tt)
      tt:AddLine("Satchel: wards", 1, 0.82, 0)
      tt:AddLine("On: right before a boss with a threat (fire, frost, shadow, nature or arcane), your cat uses the best protection potion or ward charm it has for that school, if it isn't warded already.", 1, 1, 1, true)
      tt:AddLine("Against nature it uses only the Nature Ward Charm. The Nature Protection Potions are potions: put one in the potion pocket to ward with it.", 0.8, 0.8, 0.8, true)
      tt:AddLine("It picks the one that cuts the most damage in this zone, and the cheapest of those. Wards have their own slot, so your potion pocket keeps working as before.", 0.8, 0.8, 0.8, true)
      tt:AddLine(TCF:WardPocketOn() and "|cff20ff20On.|r Click to turn it off." or "|cffaaaaaaOff.|r Click to turn it on.", 1, 1, 1, true)
    end)
    page.advWardToggle = toggle
  end

  local function refreshBoss()
    if not TCF.db or not TCF.db.classData then return end
    local cd = TCF:CD()
    local adv = cd and cd.adv
    if not adv then return end
    local threats = TCF.ZoneThreats(adv.tier)
    if #threats == 0 then
      badge:Hide()
    else
      for i, ic in ipairs(badge.icons) do
        local e = threats[i]
        if e then ic:SetTexture(TCF.Icon(TCF.WARD_SCHOOLS[e.school].icon)); ic:Show() else ic:Hide() end
      end
      local textX = 4 + min(#badge.icons, #threats) * 17 + 2
      badge.text:ClearAllPoints(); badge.text:SetPoint("LEFT", textX, 0)
      badge:SetWidth(textX + 186 + 4)
      -- at a boss with a threat: only that boss's school and the status (the zone's full list, such
      -- as "Frost, Nature and Arcane", plus the status would be cut off); the tooltip lists them all
      local now = TCF:StageThreat(adv.tier, adv.stage)
      local txt
      if now then
        local cut = TCF:WardCut(now, adv.tier)
        txt = "Threat: " .. TCF.WARD_SCHOOLS[now].name
          .. (cut > 0 and string.format("  |cff20ff20Prepared (-%d%%)|r", floor(cut * 100 + 0.5)) or "  |cffaaaaaaNot prepared|r")
      else
        txt = "Threat: " .. (TCF.ZoneThreatText(adv.tier) or "")
      end
      badge.text:SetText(txt)
      badge:ClearAllPoints()
      local gap = page.advGapBar
      badge:SetPoint("TOPLEFT", page.advThreatX or 4, (page.advThreatY or 0) + ((gap and gap:IsShown()) and -42 or -4))   -- (look test: the Town Hub battle moves it)
      badge:Show()
    end
    if toggle then
      local open = TCF.SatchelPocketOpen and TCF:SatchelPocketOpen("potion")
      show(toggle, open)
      local on = TCF:WardPocketOn()
      toggle.icon:SetDesaturated(not on)
      toggle.icon:SetAlpha(on and 1 or 0.5)
    end
  end
  page.advThreatRefresh = refreshBoss

  local ticker = CreateFrame("Frame", nil, page)
  local acc = 0
  ticker:SetScript("OnUpdate", function(_, e)
    acc = acc + e
    if acc < 0.5 then return end
    acc = 0
    if page:IsVisible() then refreshBoss() end
  end)

  return function(...)
    refresh(...)
    refreshBoss()
  end
end

-- the test tools' boosts (TestTools.lua loads after BossPrep.lua)
if TCF.RegisterBossPrepTestBoosts then TCF.RegisterBossPrepTestBoosts() end

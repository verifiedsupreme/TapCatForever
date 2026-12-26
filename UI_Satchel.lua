-- TapCatForever: the Battle Satchel on the Adventure page (on top of UI_Adventure.lua and
-- UI_AdventureInfo.lua), and the supply rows of the Crafting list (UI_Professions.lua calls
-- TCF.UI.SupplyRecipeRow, so its page builder needs no new locals). Satchel.lua has the rules.
local ADDON, TCF = ...
local floor, max, min = math.floor, math.max, math.min

local function show(f, on) if on then f:Show() else f:Hide() end end

---------------------------------------------------------------- Crafting list: a supply's row
-- r: a recipe row of UI_Professions.lua (r.pot icon button, r.name, r.info, r.delta, r.cell, r.gearBtn)
function TCF.UI.SupplyRecipeRow(r, rec, it, s, lockedRow, skillTxt)
  show(r.cell, false); show(r.gearBtn, false)
  r.pot.tex:SetTexture(TCF.Icon(it.icon))
  r.pot.tex:SetDesaturated(lockedRow and true or false)
  r.pot.tex:SetAlpha(lockedRow and 0.55 or 1)
  local have = floor(s.mats[it.id] or 0)
  r.pot.count:SetText(have > 0 and have or "")
  local col = lockedRow and "|cff888888" or ("|c" .. TCF.RARITY[it.rarity].hex)
  r.name:SetText(col .. (rec.title or it.name) .. "|r" .. (skillTxt or "") .. ((rec.n or 1) > 1 and ("  |cffaaaaaa(makes " .. rec.n .. ")|r") or ""))
  r.info:SetText(string.format("|cff66ccffSatchel supply|r  |cffcccccc%s for %d packs|r", TCF.SupplyEffectText(it.id), TCF.SATCHEL_CHARGES))
  r.delta:SetText("")
end

---------------------------------------------------------------- Adventure page: the satchel strip
local POCKET_SIZE = 24

-- what a pocket holds and how many: name, icon, stock (charges for a supply too)
local function pocketContent(pocket)
  local b, s = TCF:SatchelState()
  local key = b[pocket]
  local it = TCF.SatchelItem(key)
  if not it then return nil end
  return key, it, floor(s.mats[key] or 0), b.charges[key] or 0
end

local function pocketTooltip(tt, pocket)
  local p = TCF.SATCHEL_POCKET_BY_KEY[pocket]
  tt:AddLine("Satchel: " .. p.name, 1, 0.82, 0)
  if not TCF:SatchelPocketOpen(pocket) then
    local cost = TCF:SatchelNextPocketCost() or 0
    if pocket == "dish" then tt:AddLine("Holds a dish. Your cat eats it on its own during fights whenever its Well Fed buff has run out.", 1, 1, 1, true)
    elseif pocket == "potion" then tt:AddLine("Holds a potion. Your cat drinks it on its own during fights whenever its potion buff has run out.", 1, 1, 1, true)
    else tt:AddLine("Holds a crafted supply: a sharpening stone, an armor kit or spellthread. Each one lasts for 25 packs of enemies.", 1, 1, 1, true) end
    if cost > 0 then
      tt:AddLine(string.format("Shift-click to open it for %s TapCoins. Pockets open once for all your cats.", TCF.Commas(cost)), 0.2, 1, 0.2, true)
    else
      tt:AddLine("Click to open it for free. Your first pocket costs nothing, the next ones cost TapCoins (for all your cats).", 0.2, 1, 0.2, true)
    end
    return
  end
  local key, it, have, charges = pocketContent(pocket)
  if not key then
    tt:AddLine("Empty. Click to pack something this cat has.", 1, 1, 1, true)
  elseif pocket == "dish" then
    local r = TCF.COOK_BY_KEY[key]
    tt:AddLine(string.format("%s: +%d%% %s for %d minutes.", it.name, floor(r[7] * 100 + 0.5), TCF.BUFF_TEXT[r[6]] or r[6], r[8]), 1, 1, 1, true)
    tt:AddLine(string.format("You have %s. Your cat eats one whenever its Well Fed buff runs out while it fights. A dish you ate yourself is never replaced early.", TCF.Commas(have)), 0.8, 0.8, 0.8, true)
  elseif pocket == "potion" then
    tt:AddLine(it.name .. ": " .. TCF.PotionEffectText(it, TCF:PotionMinutes(it)) .. ".", 1, 1, 1, true)
    tt:AddLine(string.format("You have %s. Your cat drinks one whenever its potion buff runs out while it fights. One potion at a time, as always.", TCF.Commas(have)), 0.8, 0.8, 0.8, true)
  else
    TCF:SupplyTooltip(tt, key, { noCount = true })
    tt:AddLine(string.format("Loaded: %d charges. In stock: %s. Every pack your cat meets uses one charge.", charges, TCF.Commas(have)), 1, 1, 1, true)
    local run = TCF.advRun
    if run and run.supply then
      local sp = TCF.SUPPLY_BY_KEY[run.supply.key]
      tt:AddLine(string.format("Now: %s, %s.", sp.name, TCF.SupplyEffectText(run.supply.key, run.supply.tier)), 0.2, 1, 0.2, true)
      if run.supply.tier < sp.tier then tt:AddLine("This zone or your cat's level holds it to a weaker tier.", 1, 0.6, 0.3, true) end
    end
    if have <= 0 and charges <= 0 then tt:AddLine("When it runs out your cat uses the best other supply it has.", 0.8, 0.8, 0.8, true) end
  end
  tt:AddLine("Click: next choice. Right-click: empty the pocket.", 0.6, 0.8, 1, true)
end

local build = TCF.UI.Builders.adventure
TCF.UI.Builders.adventure = function(page, win)
  local refresh = build(page, win)
  local U = TCF.UI
  local Text, Tip = U.Text, U.Tip

  local strip = CreateFrame("Frame", nil, page)
  strip:SetSize(150, POCKET_SIZE); strip:SetPoint("TOPLEFT", 216, -350)   -- (1.9.3: with the row of buttons, 10 higher under the switch row)
  local label = Text(strip, "GameFontHighlightSmall", "Satchel", "LEFT"); label:SetPoint("LEFT", 0, 0)
  local pockets = {}
  for i, p in ipairs(TCF.SATCHEL_POCKETS) do
    local b = CreateFrame("Button", nil, strip)
    b:SetSize(POCKET_SIZE, POCKET_SIZE); b:SetPoint("LEFT", 44 + (i - 1) * (POCKET_SIZE + 3), 0)
    b.bg = b:CreateTexture(nil, "BACKGROUND"); b.bg:SetAllPoints(); b.bg:SetColorTexture(0, 0, 0, 0.6)
    b.icon = b:CreateTexture(nil, "ARTWORK"); b.icon:SetPoint("TOPLEFT", 1, -1); b.icon:SetPoint("BOTTOMRIGHT", -1, 1)
    b.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    b.count = Text(b, "NumberFontNormalSmall", nil, "RIGHT"); b.count:SetPoint("BOTTOMRIGHT", 1, 0)
    b.lock = Text(b, "GameFontNormalSmall", "+", "CENTER"); b.lock:SetPoint("CENTER", 0, 0)
    if b.SetHighlightTexture then b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD") end
    if b.RegisterForClicks then b:RegisterForClicks("LeftButtonUp", "RightButtonUp") end
    b.pocket = p.key
    b:SetScript("OnClick", function(self, button)
      if not TCF:SatchelPocketOpen(self.pocket) then
        local cost = TCF:SatchelNextPocketCost() or 0
        if cost > 0 and not (IsShiftKeyDown and IsShiftKeyDown()) then
          TCF:Print(string.format("Shift-click to open the %s for %s TapCoins.", TCF.SATCHEL_POCKET_BY_KEY[self.pocket].name:lower(), TCF.Commas(cost)), true)
          return
        end
        local ok, why = TCF:OpenSatchelPocket(self.pocket)
        if not ok and why then TCF:Notice(why, "why") end
      elseif button == "RightButton" then
        TCF:SatchelSet(self.pocket, nil)
      else
        if #TCF:SatchelChoices(self.pocket) == 0 then
          TCF:Print(self.pocket == "dish" and "This cat has no dishes yet. Cook some first." or self.pocket == "potion" and "This cat has no potions yet. Brew some in Herbalism's Crafting list."
            or "This cat has no supplies yet. Craft them in its Crafting list.", true)
        end
        TCF:SatchelCycle(self.pocket, 1)
      end
      TCF:PlaySound("click")
      win:Refresh()
    end)
    Tip(b, function(tt) pocketTooltip(tt, b.pocket) end)
    pockets[i] = b
  end
  -- Quartermaster refill, next to the supply pocket
  local refill = CreateFrame("CheckButton", nil, strip, "UICheckButtonTemplate")
  refill:SetSize(20, 20); refill:SetPoint("LEFT", 44 + 3 * (POCKET_SIZE + 3), 0)
  refill:SetScript("OnClick", function(s) TCF:SatchelSetRefill(s:GetChecked()); win:Refresh() end)
  Tip(refill, function(tt)
    tt:AddLine("Quartermaster refill", 1, 0.82, 0)
    tt:AddLine(string.format("On: when the supply in your satchel runs out, the quartermaster crafts more from this cat's own materials for %d TapCoins each time (about %d supplies, or one batch of a daily-material supply). Nothing is paid when it can't make any.",
      TCF.SATCHEL_REFILL_COINS, TCF.SATCHEL_REFILL_MAKES), 1, 1, 1, true)
    tt:AddLine("It needs the recipe's skill and materials, like crafting by hand.", 0.8, 0.8, 0.8, true)
  end)
  page.advSatchel, page.advSatchelPockets, page.advSatchelRefill = strip, pockets, refill

  local function refreshSatchel()
    if not TCF.db or not TCF.db.classData then return end
    for _, b in ipairs(pockets) do
      local open = TCF:SatchelPocketOpen(b.pocket)
      local p = TCF.SATCHEL_POCKET_BY_KEY[b.pocket]
      local key, it, have, charges
      if open then key, it, have, charges = pocketContent(b.pocket) end
      b.icon:SetTexture(TCF.Icon(it and it.icon or p.icon))
      b.icon:SetDesaturated(not it)
      b.icon:SetAlpha(it and 1 or (open and 0.55 or 0.3))
      show(b.lock, not open)
      if it then
        if have > 0 then b.count:SetText(have < 1000 and have or "999+")
        elseif (charges or 0) > 0 then b.count:SetText("|cffffd100" .. charges .. "|r")   -- the last one, its charges left
        else b.count:SetText("|cffff50500|r") end
      else
        b.count:SetText("")
      end
    end
    show(refill, TCF:SatchelPocketOpen("supply"))
    refill:SetChecked(TCF:SatchelState().refill and true or false)
  end

  return function(...)
    refresh(...)
    refreshSatchel()
  end
end

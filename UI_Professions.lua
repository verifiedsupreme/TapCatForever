-- TapCatForever: Professions page. The tab row is { your class's main profession, Herbalism,
-- First Aid, Fishing, Cooking } (TCF:ProfList()). The main profession is one of three families
-- (Mining, Skinning, Tailoring; see TCF.FAMILIES in Professions.lua) and has three views: its
-- gathering spots (Veins / Hunting Grounds / Cloth Spots), Upgrades, and its crafting skill
-- (Blacksmithing / Leatherworking / Tailoring). Every name, verb and tool comes from
-- TCF.FAMILIES, never hard-coded. Herbalism (garden), First Aid (bandages), Fishing (the dock
-- scene with the bobber) and Cooking (pot) have their own main view plus Crafting and Renown.
--
-- Every class's cat has its own trade (Trade Gold, Renown, spots, skills, materials): the page
-- always shows the current class's, read fresh from TCF:ProfState() on every refresh.
--
-- Visibility rule: a view is shown or hidden only when the selected profession, view or
-- family changes (see refresh at the bottom). Re-showing views on every refresh tick made
-- buttons stop taking clicks before.
local ADDON, TCF = ...
local floor, max, min = math.floor, math.max, math.min

local function Bar(parent, w, h, r, g, b)
  local bar = CreateFrame("StatusBar", nil, parent)
  bar:SetSize(w, h); bar:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar"); bar:SetStatusBarColor(r, g, b)
  local bg = bar:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0, 0, 0, 0.6)
  bar.text = TCF.UI.Text(bar, "GameFontHighlightSmall"); bar.text:SetPoint("CENTER")
  -- a window look (Skin.lua) may draw progress bars its own way (a red or orange bar keeps its colour)
  local S = TCF:Skin()
  if S.Bar and g >= r then S.Bar(bar, "progress") end
  return bar
end

local function IconButton(parent, size)
  local b = CreateFrame("Button", nil, parent)
  b:SetSize(size, size)
  b.tex = b:CreateTexture(nil, "ARTWORK"); b.tex:SetAllPoints()
  b.count = TCF.UI.Text(b, "NumberFontNormal", nil, "RIGHT"); b.count:SetPoint("BOTTOMRIGHT", 2, -2)
  b.sel = b:CreateTexture(nil, "OVERLAY"); b.sel:SetPoint("TOPLEFT", -4, 4); b.sel:SetPoint("BOTTOMRIGHT", 4, -4)
  b.sel:SetTexture("Interface\\Buttons\\CheckButtonHilight"); b.sel:SetBlendMode("ADD"); b.sel:Hide(); TCF.UI.SkinSel(b.sel)
  b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
  return b
end

-- (1.9.2) cost(u): the upgrade's price now (it follows the cat's income); kept(): the state table its price is
-- counted in (Herbalism.lua TCF:KeptPrice), for "about 20 minutes of your cat's income"
local function UpgradeButton(parent, w, getUp, buy, owned, cost, kept)
  local U = TCF.UI
  local function price(u) return cost and cost(u) or u.cost end
  local b = U.Button(parent, "", w, 22, function() buy() end)
  U.Tip(b, function(tt)
    local u = getUp()
    tt:AddLine(u.name, 1, 0.82, 0); tt:AddLine(u.desc, 1, 1, 1, true)
    if owned() then tt:AddLine("Bought. It stays when you sell your business.", 0.4, 1, 0.4, true); return end
    local p = price(u)
    local about = kept and TCF:IncomeCostText(kept(), p)
    tt:AddLine("Cost: " .. TCF.GoldStr(p) .. (about and (" (" .. about .. ")") or ""), 1, 1, 1, true)
  end)
  function b:Update()
    local u = getUp()
    if owned() then self:SetText("|cff20ff20" .. u.name .. "|r"); self:SetEnabled(false)
    else
      local p = price(u)
      self:SetText(u.name .. "  " .. TCF.GoldStr(p, 10)); self:SetEnabled(TCF:ProfState().gold >= p)
    end
  end
  return b
end

-- change a region's visibility only when it really changes
local function vis(f, want)
  want = want and true or false
  if (f:IsShown() and true or false) ~= want then f:SetShown(want) end
end

-- the hand tool's icon per family (FAMILIES[fam].toolIcon wins when the engine sets one)
local TOOL_ICON = { mining = "INV_Pick_02", skinning = "INV_Weapon_ShortBlade_05", cloth = "Trade_Tailoring" }
local function toolIcon(fam) local f = TCF.FAMILIES[fam]; return (f and f.toolIcon) or TOOL_ICON[fam] or "INV_Pick_02" end

-- skill-up colour of a recipe, spot, seed or bandage, WoW style (TCF:ProfSkillUp's own bands)
local function skillColor(cur, need) return (TCF.SkillUpColor(cur, need)) end
-- (1.7.3) tooltips no longer say how likely a skill point is (the colours show it, and the skill bar
-- shows it going up)
local function addTeachLine(tt, cur, need) end
TCF.UI.AddTeachLine = addTeachLine

-- where the pole tip of the cartoon fishing pole sits on the cat's 512-unit canvas
-- (Art/v/k_wpn_fishpole_f, main hand, resting paw lifted by 44 units)
local POLE_TIP_X, POLE_TIP_Y, PAW_LIFT = 470, 108, 44

-- (1.7.13) an error while drawing must never freeze the page (and with it every button): it is caught,
-- reported once in chat so it can be fixed, and the rest of the window keeps working
function TCF.UI.GuardedRefresh(draw)
  local reported = false
  return function(...)
    local ok, err = pcall(draw, ...)
    if not ok and not reported then
      reported = true
      TCF:Chat("The Professions page hit a problem: " .. tostring(err) .. ". Please send this line to the developer (/tcf feedback).")
    end
  end
end

-- (1.9.2) the spots page's line while a glint combo runs, and the guild page's combo stat (the tests read them)
-- (a combo with no speed, e.g. another cat's page, says only what it does: never "0% faster")
-- (1.9.3) the combo also multiplies what clicks by hand gather: "x1.75" (two decimals at most, no trailing zeros),
-- from the gathering step and cap (TCF.GLINT_GATHER_STEP and TCF.GLINT_GATHER_MAX, Workshop.lua)
local function multText(m)
  local t = string.format("%.2f", m):gsub("0+$", ""):gsub("%.$", "")
  return t
end
TCF.UI.GlintMultText = multText
local function comboX(combo) return "x" .. multText(TCF.GlintGatherComboMult(combo)) end
TCF.UI.GlintComboX = comboX
function TCF.UI.GlintComboHint(combo, pct, toolNoun)
  local rare = floor(TCF.GlintComboMult(combo) * 100 - 100 + 0.5)
  if pct <= 0 then
    return string.format("|cffffd100Glint combo %s|r: %s gathered by hand, rare finds %d%% likelier. Click the next sparkling %s by hand in time to keep it going.",
      TCF.Commas(combo), comboX(combo), rare, toolNoun:lower())
  end
  return string.format("|cffffd100Glint combo %s|r: %s gathered by hand, rare finds %d%% likelier, clicks %d%% faster. Click the next sparkling %s in time to keep it going.",
    TCF.Commas(combo), comboX(combo), rare, pct, toolNoun:lower())
end
function TCF.UI.GlintComboStat(combo, pct, best)
  if combo > 0 and pct <= 0 then return string.format("Glint combo %s: gather %s. Best %s", TCF.Commas(combo), comboX(combo), TCF.Commas(best)) end
  if combo > 0 then return string.format("Glint combo %s: gather %s, clicks %d%% faster. Best %s", TCF.Commas(combo), comboX(combo), pct, TCF.Commas(best)) end
  return string.format("Best glint combo %s", TCF.Commas(best))
end

-- a share of a full cycle as a percent: a late spot's share can be under 1%, never "0%"
local function sharePct(share)
  local p = floor(share * 100 + 0.5)
  if p == 0 and share > 0 then return "under 1%" end
  return p .. "%"
end
-- what a click with the hand tool pays on spot i (the hand tool's Shift box and the Help guide)
local function handFacts(fam, i)
  local f = TCF.FAMILIES[fam]
  -- what a click really pays against a full cycle (the first spot's starter floor can beat the share)
  local cycle = TCF:OpRevenue(fam, i)
  local gold = TCF:ToolGold(fam, i)
  local share = cycle > 0 and gold / cycle or TCF:ToolCycleShare(fam, i)
  local rolls = TCF:ToolRolls(fam)
  return {
    tool = TCF:ToolName(fam),
    click = string.format("Click to %s %s by hand: %s per click (%s of a full cycle of all your %s here, at most %d seconds of their output) and a %d%% chance of %s%s.",
      f.verb:lower(), f.ops[i][1], TCF.GoldStr(gold), sharePct(share), f.spotNounPlural, TCF.PICK_MAX_SECONDS, TCF.PICK_ORE_CHANCE * 100,
      f.matNoun, rolls > 1 and (" (x" .. rolls .. " rolls)") or ""),
    -- (1.9.2) the real cooldown: a glint combo makes it a bit shorter
    cooldown = string.format("One click every %.2fs.", TCF:HandCooldown(fam)) ..
      (TCF:GlintSpeedPct(fam) > 0 and string.format(" Your glint combo makes it %d%% faster.", TCF:GlintSpeedPct(fam)) or "") ..
      -- (1.9.3) and multiplies what each click gathers
      (TCF:GlintGatherMult(fam) > 1 and string.format(" For now each click gathers %s.", TCF.UI.GlintComboX(TCF:WorkshopCombo())) or ""),
    upgrade = string.format("Upgrade your %s with the button below the %s.", f.toolNoun:lower(), f.spotNounPlural),
    spot = f.ops[i][1], gold = gold, share = share, rolls = rolls, cd = TCF:HandCooldown(fam),
  }
end

-- The Help guide's By hand parts: the controls clicked over and over show their box only with Shift,
-- so the guide says what they do. On a gathering page: what a click on the By hand button pays on
-- the newest spot this cat owns (the first spot when it owns none; its click has no "at most")
local function guideByHand(prof)
  local f = TCF.FAMILIES[prof]
  local ops = TCF:ProfState().ops[prof]
  local i, owned = 1, false
  for k = 1, #f.ops do if ops[k] and (ops[k].n or 0) > 0 then i, owned = k, true end end
  local h = handFacts(prof, i)
  return string.format("|cffffd100By hand|r with your %s: each click on the By hand button next to %s pays %s%s " ..
    "and has a %d%% chance of %s%s. One click every %.2fs. Hold Shift while pointing at a %s or its By hand button to see its details.",
    h.tool, h.spot, TCF.GoldStr(h.gold), owned and string.format(" (at most %d seconds of its output)", TCF.PICK_MAX_SECONDS) or "",
    TCF.PICK_ORE_CHANCE * 100, f.matNoun, h.rolls > 1 and (" (x" .. h.rolls .. " rolls)") or "", h.cd, f.spotNoun)
end
-- By hand in the garden: what a click, a right-click and a Shift-right-click on a plot do
local function gardenByHand()
  local w = TCF.WaterSeconds and TCF:WaterSeconds() or 2
  local ws = math.abs(w - floor(w + 0.5)) < 0.05 and string.format("%d", floor(w + 0.5)) or string.format("%.1f", w)
  return string.format("|cffffd100By hand|r: click an empty plot to plant the seed you picked, click a growing plot to water it " ..
    "(each click grows it %s %s), and click a ripe one to harvest it. Right-click a plot to grow the seed you picked there from its next harvest on. " ..
    "Shift-right-click digs a plot up and plants the seed you picked now (what grows there is lost). Hold Shift while pointing at a plot to see its details.",
    ws, ws == "1" and "second" or "seconds")
end
-- the guide's text fits its frame: when it would run past the bottom, it switches to the smaller font
-- (1.9.1 review) where the text can't be measured, its height worked out from its length (a little wide: 0.6 of the font's
-- size a letter), so the choice is the same as the game's or safer
local function estHeight(fs, px, gap)
  local t = tostring(fs.GetText and fs:GetText() or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
  if t == "" then return 0 end
  local per = math.max(1, floor(490 / (px * 0.6)))
  local n = 0
  for para in (t .. "\n"):gmatch("(.-)\n") do n = n + math.max(1, math.ceil(#para / per)) end
  return n * (px + gap)
end
local function fitGuide(guide)
  for _, small in ipairs({ false, true }) do
    guide.body:SetFontObject(small and "GameFontHighlightSmall" or "GameFontHighlight")
    if guide.body.SetSpacing then guide.body:SetSpacing(small and 2 or 3) end
    local h1 = guide.body.GetStringHeight and guide.body:GetStringHeight()
    local h2 = guide.rare.GetStringHeight and guide.rare:GetStringHeight()
    if type(h1) ~= "number" or h1 <= 0 then h1 = estHeight(guide.body, small and 10 or 12, small and 2 or 3) end
    if type(h2) ~= "number" or h2 <= 0 then h2 = estHeight(guide.rare, 10, 0) end
    local room = guide.GetHeight and guide:GetHeight()
    if type(room) ~= "number" or room <= 0 then room = guide.estRoom end
    if type(room) ~= "number" or room <= 0 then return end
    guide.small = small
    if 48 + h1 + 10 + h2 + 14 <= room then return end
  end
end

TCF.UI.Builders.professions = function(page, win)
  local U = TCF.UI
  local Text, Button, Tip, Panel = U.Text, U.Button, U.Tip, U.Panel
  win.profView = win.profView or "main"

  -- the current class's family key and table
  local function FAM() return TCF:MainProf() end
  local function FT() return TCF.FAMILIES[TCF:MainProf()] end
  local function className() return (TCF.CLASS_BY_KEY[TCF.db.class] or {}).name or "" end
  local PER_CLASS = "Each class has its own Trade Gold and professions."

  ------------------------------------------------ header
  local ptabs = {}
  for i = 1, 5 do
    local b = IconButton(page, 34)   -- (1.6.2) 34 (was 30): easier to hit in the small window
    b:SetPoint("TOPLEFT", 10 + (i - 1) * 36, -8)
    b:SetScript("OnClick", function(s)
      if not s.prof then return end
      win.profSel = s.prof.key; win.profView = "main"; TCF:PlaySound("click"); win:Refresh()
    end)
    Tip(b, function(tt, s)
      local p = (s or b).prof
      if not p then return end
      tt:AddLine(p.name, 1, 0.82, 0)
      local f = TCF.FAMILIES[p.key]
      if f then
        tt:AddLine(string.format("Your %s cat's profession: gather from %s and craft with %s.",
          (TCF.CLASS_BY_KEY[TCF.db.class] or {}).name or "", f.spotsTitle:lower(), f.craftName), 1, 1, 1, true)
      elseif (p.gold or 0) > 0 then
        local have, need, done = TCF:ProfUnlockProgress(p.key)
        if done then tt:AddLine("Learned", 1, 1, 1)
        else
          tt:AddLine(string.format("Opens when this cat has earned %s Trade Gold since its last sale.", TCF.GoldStr(need)), 1, 1, 1, true)
          tt:AddLine(string.format("This run: %s (%s%%)", TCF.GoldStr(have), TCF.BigInt(min(99, floor(100 * have / need)))), 0.8, 0.8, 0.8)
        end
      end
      tt:AddLine(PER_CLASS, 0.7, 0.7, 0.7, true)
    end)
    ptabs[i] = b
  end
  local profName = Text(page, "GameFontNormalLarge", nil, "LEFT"); profName:SetPoint("TOPLEFT", 200, -10)
  local skillBar = Bar(page, 160, 12, 0.2, 0.5, 0.95); skillBar:SetPoint("TOPLEFT", 200, -30)
  local goldText = Text(page, "GameFontHighlightLarge", nil, "RIGHT"); goldText:SetPoint("TOPRIGHT", -14, -10)
  local renownText = Text(page, "GameFontHighlightSmall", nil, "RIGHT"); renownText:SetPoint("TOPRIGHT", -14, -30)
  -- hover the gold and Renown for whose they are
  local goldHover = CreateFrame("Frame", nil, page); goldHover:SetSize(180, 36); goldHover:SetPoint("TOPRIGHT", -10, -6)
  goldHover:EnableMouse(true)
  page.goldHover = goldHover   -- (1.9.1, for the tests: the town bonus in its tooltip)
  Tip(goldHover, function(tt)
    local s = TCF:ProfState()
    tt:AddLine(string.format("Your %s cat's Trade Gold", className()), 1, 0.82, 0)
    tt:AddLine(string.format("%s Trade Gold, Renown %s (+%s%% Trade Gold and goods).", TCF.GoldStr(s.gold), TCF.BigInt(s.renown), TCF.BigInt(s.renown * 2)), 1, 1, 1, true)
    tt:AddLine(string.format("Trade Gold earned since your last sale: %s. Professions open as this grows (and close again when you sell).", TCF.GoldStr(s.runEarned or s.lifetime)), 1, 1, 1, true)
    -- (1.9.1) the mine's town bonus (MineStops.lua), for every cat
    local tb = TCF.MineTownBonus and TCF:MineTownBonus() or 0
    if tb > 0 then
      local t = TCF.MINE.TOWN[TCF.MINE.TownStage(TCF.db.mine)]
      tt:AddLine(string.format("Your mine's %s adds +%d%% to every cat's Trade Gold.", t.name, tb), 0.45, 1, 0.45, true)
    end
    tt:AddLine(PER_CLASS .. " Your other cats' helpers keep working while you play this one, and what they earn stays with them.", 0.7, 0.7, 0.7, true)
  end)

  local vbtns = {}
  -- (1.7.0) a fifth view for the main profession: Guild (ProfDepth.lua)
  for i, key in ipairs({ "main", "upg", "craft", "guild", "renown" }) do
    local b = Button(page, "", 86, 24, function() win.profView = key; TCF:PlaySound("click"); win:Refresh() end)
    b:SetPoint("TOPLEFT", 12 + (i - 1) * 88, -47)
    b.key = key
    vbtns[i] = b
  end
  vbtns[2]:SetText("Upgrades"); vbtns[4]:SetText("Guild"); vbtns[5]:SetText("Renown")
  win.profViewBtns = vbtns   -- (for the tests: tools/tests/test_prof_view_labels.py)
  local buyMode = Button(page, "Buy x1", 76, 22, function()
    local s = TCF:ProfState()
    local modes = { 1, 10, 100, "max" }
    local idx = 1
    for k, m in ipairs(modes) do if m == s.buy then idx = k end end
    s.buy = modes[idx % #modes + 1]
    win:Refresh()
  end)
  buyMode:SetPoint("TOPRIGHT", -14, -48)
  Tip(buyMode, function(tt)
    tt:AddLine("How many to buy", 1, 0.82, 0)
    tt:AddLine("Click to switch between buying 1, 10, 100 or as many as you can afford with each Buy button.", 1, 1, 1, true)
  end)

  -- a label that would run past its button (or set width) switches to the small font; measured in
  -- the client's own font, so nothing changes where it already fits
  -- the text's full width on one line (GetUnboundedStringWidth where the client has it)
  local function textWidth(fs)
    if not fs then return nil end
    local w = fs.GetUnboundedStringWidth and fs:GetUnboundedStringWidth()
    if type(w) ~= "number" then w = fs.GetStringWidth and fs:GetStringWidth() end
    return w
  end
  local function fitText(obj)
    local btn = obj.GetFontString and true or false
    local fs = btn and obj:GetFontString() or obj
    local w = textWidth(fs)
    local room = obj.GetWidth and obj:GetWidth()
    if type(w) ~= "number" or type(room) ~= "number" or room <= 0 then return end
    if obj.fitSmall then w = w * 1.2 end   -- the normal font is about 12/10 of the small one
    local small = w > room - (btn and 14 or 2)
    if small == (obj.fitSmall or false) then return end
    obj.fitSmall = small
    if btn then
      obj:SetNormalFontObject(small and "GameFontNormalSmall" or "GameFontNormal")
      obj:SetHighlightFontObject(small and "GameFontHighlightSmall" or "GameFontHighlight")
      obj:SetDisabledFontObject(small and "GameFontDisableSmall" or "GameFontDisable")
    else
      obj:SetFontObject(small and "GameFontNormalSmall" or "GameFontNormal")
    end
  end
  local function View() local f = CreateFrame("Frame", nil, page); f:SetPoint("TOPLEFT", 0, -76); f:SetPoint("BOTTOMRIGHT"); f:Hide(); return f end

  ------------------------------------------------ locked
  local locked = View()
  local lockText = Text(locked, "GameFontNormalLarge"); lockText:SetPoint("CENTER", 0, 40); lockText:SetWidth(480)

  ------------------------------------------------ main profession: gathering spots
  -- Veins (ore icon), Hunting Grounds and Cloth Spots (the creature's 3D model in its box)
  -- 1.6: up to 9 spots per family in 6 rows; the mouse wheel (or the arrows below) scrolls them.
  -- Each row shows spot r.spot (set in refreshSpots from win.spotScroll).
  local spotView = View()
  local rows = {}
  local BOX_W, BOX_H = 92, 54
  local BOX_INSET = 3   -- the box's border: the creature stays inside it
  local SPOT_ROWS = 6
  -- the picture is the material's own (veins, and a creature this client has no model for)
  local function spotMaterial(r)
    r.modelId = nil
    if r.fit then r.fit:Clear() end
    vis(r.mat, false)
    r.icon:SetTexture(r.matIcon or TCF.Icon("INV_Misc_QuestionMark")); r.icon:Show()
  end
  for i = 1, SPOT_ROWS do
    local r = Panel(spotView, 532, 58, 0.85); r:SetPoint("TOP", 0, -(i - 1) * 61)
    r.spot = i
    -- the picture box: click it to run one cycle
    r.box = CreateFrame("Button", nil, r, U.BT); r.box:SetSize(BOX_W, BOX_H); r.box:SetPoint("LEFT", 2, 0)
    if r.box.SetBackdrop then
      r.box:SetBackdrop(U.BACKDROP_PANEL); r.box:SetBackdropColor(0.10, 0.12, 0.16, 1); r.box:SetBackdropBorderColor(0.45, 0.40, 0.55, 1)
    end
    r.box:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    do local S = TCF:Skin(); if S.ModelBox then S.ModelBox(r.box) end end   -- (the window's look, Skin.lua)
    r.box:SetScript("OnClick", function()
      if TCF.WorkshopRowClick then TCF:WorkshopRowClick(FAM(), r.spot) end
      TCF:RunOp(FAM(), r.spot); TCF:PlaySound("click"); win:Refresh()
    end)
    r.icon = r.box:CreateTexture(nil, "ARTWORK"); r.icon:SetSize(44, 44); r.icon:SetPoint("CENTER")
    -- (1.9.2) the creature fills the box inside its border, fitted so all of it shows with a small margin
    -- (UI_ModelFit.lua; a PlayerModel with one fixed camera let a devilsaur fill the box and cut a
    -- strider's head off). A display with no model shows the material instead, like a vein.
    r.fit = TCF.ModelFit and TCF.ModelFit.NewBox(r.box, { w = BOX_W - 2 * BOX_INSET, h = BOX_H - 2 * BOX_INSET, margin = 2,
      facing = -0.6, label = "spot row " .. i, onMissing = function(_, id) if r.modelId == id then spotMaterial(r) end end })
    -- material icon, count and the "click me" glow sit above the model
    r.cover = CreateFrame("Frame", nil, r.box); r.cover:SetAllPoints(r.box)
    if r.cover.SetFrameLevel and r.box.GetFrameLevel then pcall(r.cover.SetFrameLevel, r.cover, (r.box:GetFrameLevel() or 1) + 5) end
    r.mat = r.cover:CreateTexture(nil, "OVERLAY"); r.mat:SetSize(18, 18); r.mat:SetPoint("BOTTOMLEFT", 4, 4); r.mat:Hide()
    r.count = Text(r.cover, "NumberFontNormal", nil, "RIGHT"); r.count:SetPoint("BOTTOMRIGHT", -4, 4)
    r.sel = r.cover:CreateTexture(nil, "OVERLAY"); r.sel:SetPoint("TOPLEFT", -4, 4); r.sel:SetPoint("BOTTOMRIGHT", 4, -4)
    r.sel:SetTexture("Interface\\Buttons\\CheckButtonHilight"); r.sel:SetBlendMode("ADD"); r.sel:Hide(); TCF.UI.SkinSel(r.sel)
    -- clicked over and over: the box shows with Shift, or by itself on a spot that's locked or not
    -- bought yet (nobody clicks those over and over)
    U.QuietTip(r.box, function(tt)
      local f = FT()
      local i = r.spot
      local o, st = f.ops[i], TCF:ProfState().ops[FAM()][i]
      tt:AddLine(o[1], 1, 0.82, 0)
      local open, why = TCF:SpotUnlocked(FAM(), i)
      if not open then tt:AddLine(why, 1, 0.5, 0.3, true); tt:AddLine("Gives " .. o[3] .. ".", 0.8, 0.8, 0.8); return end
      local g = TCF:Glitch()
      if g and g.fam == FAM() and g.i == i then
        tt:AddLine(string.format("Something is wrong with it. Work it by hand while it lasts (%ds).", TCF:GlitchLeft()), 0.8, 0.4, 1, true)
      end
      tt:AddLine(string.format("Gives %s. You own %d.", o[3], st.n), 1, 1, 1)
      if TCF.MatUsedInRecipe and not TCF.MatUsedInRecipe(o[2]) then tt:AddLine(o[3] .. " is not used in any recipe yet.", 0.7, 0.7, 0.7, true) end
      addTeachLine(tt, TCF:ProfSkill(FAM()), TCF.SpotDifficulty(i))
      if st.n > 0 and not st.mgr then tt:AddLine(string.format("Click to %s one cycle.", f.verb:lower()), 0, 1, 0) end
      if st.mgr then tt:AddLine(string.format("Your %s works it on its own.", f.hire:lower()), 0.6, 1, 0.6) end
    end, function()
      local i = r.spot
      if not i then return false end
      local st = TCF:ProfState().ops[FAM()][i]
      return not TCF:SpotUnlocked(FAM(), i) or not st or st.n == 0
    end)
    r.name = Text(r, "GameFontNormal", nil, "LEFT"); r.name:SetPoint("TOPLEFT", r.box, "TOPRIGHT", 8, -2); r.name:SetWidth(258)
    if r.name.SetWordWrap then r.name:SetWordWrap(false) end
    r.bar = Bar(r, 258, 16, 0.25, 0.75, 0.3); r.bar:SetPoint("LEFT", r.box, "RIGHT", 8, 0)
    r.bar:EnableMouse(true); r.bar:SetScript("OnMouseUp", function()
      if TCF.WorkshopRowClick then TCF:WorkshopRowClick(FAM(), r.spot) end
      TCF:RunOp(FAM(), r.spot); win:Refresh()
    end)
    r.info = Text(r, "GameFontDisableSmall", nil, "LEFT"); r.info:SetPoint("BOTTOMLEFT", r.box, "BOTTOMRIGHT", 8, 2); r.info:SetWidth(258)
    if r.info.SetWordWrap then r.info:SetWordWrap(false) end
    -- the hand tool: click to gather by hand
    r.pick = IconButton(r, 40); r.pick:SetPoint("RIGHT", -130, 0)
    -- a little "+gold +material" pop-up rises from the tool on every click
    r.pop = Text(r, "GameFontNormal"); r.pop:SetPoint("BOTTOM", r.pick, "TOP", 0, 0); r.pop:Hide()
    r.pickLabel = Text(r, "GameFontDisableSmall", "By hand"); r.pickLabel:SetPoint("TOP", r.pick, "BOTTOM", 0, -1)
    r.pick:SetScript("OnUpdate", function(b, e)
      if not r.popT then return end
      r.popT = r.popT - e
      if r.popT <= 0 then r.popT = nil; r.pop:Hide(); b.tex:ClearAllPoints(); b.tex:SetAllPoints(); return end
      local t = 1 - r.popT / 0.9
      r.pop:ClearAllPoints(); r.pop:SetPoint("BOTTOM", b, "TOP", 0, t * 22); r.pop:SetAlpha(t < 0.6 and 1 or (1 - t) / 0.4)
      local bump = t < 0.15 and 46 or 40
      b.tex:ClearAllPoints(); b.tex:SetPoint("CENTER"); b.tex:SetSize(bump, bump)
    end)
    r.pick.cd = CreateFrame("Cooldown", nil, r.pick, "CooldownFrameTemplate"); r.pick.cd:SetAllPoints()
    -- (1.7.0) a glint: the tool sparkles gold for a moment (Workshop.lua)
    r.glint = r:CreateTexture(nil, "OVERLAY", nil, 6); r.glint:SetSize(64, 64); r.glint:SetPoint("CENTER", r.pick, "CENTER")
    r.glint:SetTexture(TCF.ART_PATH .. "v\\t_sparkle"); r.glint:SetVertexColor(1, 0.85, 0.3); r.glint:SetBlendMode("ADD"); r.glint:Hide()
    r.pick:SetScript("OnClick", function()
      local fam, i = FAM(), r.spot
      if TCF.WorkshopRowClick then TCF:WorkshopRowClick(fam, i) end
      if TCF:GatherClick(fam, i) then
        -- one tool per family: every spot's button shows the same cooldown
        -- (1.9.2) the cooldown the click really set: a glint combo makes it a bit shorter
        local cdLen = TCF:ToolReadyIn(fam)
        for _, row in ipairs(rows) do if row.pick.cd.SetCooldown then row.pick.cd:SetCooldown(GetTime(), cdLen) end end
        local mf = TCF.FAMILIES[TCF.lastMineFamily or fam] or TCF.FAMILIES[fam]
        local got = TCF.lastMineOre or 0
        r.pop:SetText(string.format("|cffffd100+%s|r%s", TCF.GoldStr(TCF.lastMineGold or 0, 10),
          got > 0 and string.format("  |cffcccccc+%d %s|r", got, mf.ops[i][3]) or ""))
        r.pop:Show(); r.popT = 0.9
        TCF:PlaySound("click")
      end
    end)
    -- clicked over and over: the box only with Shift (the Help guide has the same numbers). Until it
    -- can be used (a spot after the first not bought yet, or locked) it shows by itself and says why.
    local function pickIdle()
      local i = r.spot
      local st = i and TCF:ProfState().ops[FAM()][i]
      return i ~= nil and i ~= 1 and not (st and st.n > 0)
    end
    U.QuietTip(r.pick, function(tt)
      local fam, f, i = FAM(), FT(), r.spot
      local h = handFacts(fam, i)
      tt:AddLine(h.tool, 1, 0.82, 0)
      if pickIdle() then
        local open, why = TCF:SpotUnlocked(fam, i)
        tt:AddLine(open and string.format("Buy %s first to work it by hand.", f.ops[i][1]) or why, 1, 0.5, 0.3, true)
        return
      end
      tt:AddLine(h.click, 1, 1, 1, true)
      tt:AddLine(h.cooldown, 0.7, 0.7, 0.7)
      addTeachLine(tt, TCF:ProfSkill(fam), TCF.SpotDifficulty(i))
      tt:AddLine(h.upgrade, 0.7, 0.7, 0.7, true)
    end, pickIdle)
    -- (1.6.2) both buttons as tall as the row allows, so they are easy to hit in the small window too
    r.buy = Button(r, "Buy", 116, 24, function() TCF:BuyOp(FAM(), r.spot, TCF:ProfState().buy); win:Refresh() end)
    r.buy:SetPoint("TOPRIGHT", -5, -4)
    Tip(r.buy, function(tt)
      local f = FT()
      tt:AddLine("Buy " .. f.ops[r.spot][1], 1, 0.82, 0)
      local open, why = TCF:SpotUnlocked(FAM(), r.spot)
      if not open then tt:AddLine(why, 1, 0.5, 0.3, true) end
      tt:AddLine("Each one you own adds to the gold of every cycle here. Owning 25, 50, 100 and more makes the cycle twice as fast each time.", 1, 1, 1, true)
    end)
    r.mgr = Button(r, "", 116, 24, function() TCF:HireForeman(FAM(), r.spot); win:Refresh() end)
    r.mgr:SetPoint("BOTTOMRIGHT", -5, 4)
    Tip(r.mgr, function(tt)
      local f = FT()
      local h = TCF.HelperInfo and TCF:HelperInfo(FAM(), r.spot)
      if h then
        -- (1.7.0) the helper: name, level, trait (Workshop.lua)
        tt:AddLine(string.format("%s, your %s (level %d)", h.name, f.hire:lower(), h.level), 1, 0.82, 0)
        tt:AddLine(string.format("%s: %s.", h.trait.name, h.trait.text), 0.4, 1, 0.4, true)
        tt:AddLine(string.format("Brings %d%% more goods from its level. Gets better as it works, up to level %d.", (h.level - 1) * 2, TCF.HELPER_MAX_LEVEL), 1, 1, 1, true)
        if h.level < TCF.HELPER_MAX_LEVEL then tt:AddLine(string.format("Next level: %s / %s cycles worked.", TCF.FormatBig(floor(h.xp)), TCF.FormatBig(h.next)), 0.7, 0.7, 0.7) end
        return
      end
      tt:AddLine("Hire a " .. f.hire:lower(), 1, 0.82, 0)
      tt:AddLine(f.hireDesc or "Works this spot automatically, forever, even offline (up to 24 hours).", 1, 1, 1, true)
    end)
    rows[i] = r
  end
  win.profSpotRows = rows
  -- one hand tool for every spot of the family, upgraded forever
  local toolBtn = Button(spotView, "", 196, 24, function() TCF:UpgradeTool(FAM()); win:Refresh() end)
  toolBtn:SetPoint("TOPLEFT", 14, -6 * 61 - 2)
  -- 1.6 Hand speed: its own upgrade, kept when the business is sold
  local speedBtn = Button(spotView, "", 180, 24, function() if TCF:UpgradeSpeed(FAM()) then TCF:PlaySound("buy") end; win:Refresh() end)
  speedBtn:SetPoint("LEFT", toolBtn, "RIGHT", 6, 0)
  speedBtn:Hide(); speedBtn.Show = function() end   -- Hand speed taken out in 1.6 testing
  Tip(speedBtn, function(tt)
    local fam, f = FAM(), FT()
    local lvl = TCF:SpeedLevel(fam)
    tt:AddLine(string.format("Hand speed (level %d of %d)", lvl, TCF.SPEED_MAX), 1, 0.82, 0)
    tt:AddLine(string.format("You work faster by hand on every %s: one click every %.2fs (%.1f a second).",
      f.spotNoun, TCF:ToolCooldown(fam), TCF:ClicksPerSecond(fam)), 1, 1, 1, true)
    local cost = TCF:SpeedCost(fam)
    if cost then
      tt:AddLine(string.format("Next level: one click every %.2fs (%.1f a second) for %s.", TCF:ToolCooldown(fam, nil, lvl + 1),
        TCF:ClicksPerSecond(fam, nil, lvl + 1), TCF.GoldStr(cost)), 0.2, 1, 0.2, true)
    else tt:AddLine("Fully upgraded.", 0.2, 1, 0.2) end
    tt:AddLine(string.format("Each level costs a lot more than the last. Upgrading your %s also shortens the click a little. With a well upgraded %s, clicks can get down to 0.25s.", f.toolNoun:lower(), f.toolNoun:lower()), 0.7, 0.7, 0.7, true)
    tt:AddLine("Kept when you sell the business.", 1, 0.82, 0, true)
  end)
  local spotHint = Text(spotView, "GameFontDisableSmall", nil, "LEFT")
  spotHint:SetPoint("TOPLEFT", toolBtn, "BOTTOMLEFT", 2, -4); spotHint:SetWidth(520)
  win.profToolBtn, win.profSpotHint = toolBtn, spotHint   -- (1.9.2, for the tests: the glint combo's speed)
  Tip(toolBtn, function(tt)
    local fam, f = FAM(), FT()
    tt:AddLine("Upgrade your " .. f.toolNoun:lower(), 1, 0.82, 0)
    -- (1.8.0) a click pays at most TCF.PICK_MAX_SECONDS of a spot's output, however high the tool.
    -- (1.9.3) every upgrade is one level, and every level makes clicks a little faster (TCF:ToolCooldown):
    -- say what it adds, and the click speed now and after it, close enough to see the step
    local secs, maxSecs = TCF:ToolSeconds(fam), TCF.PICK_MAX_SECONDS
    local to = TCF:ToolUpgrade(fam)
    if TCF:ToolSeconds(fam, to) > secs then
      tt:AddLine(string.format("%s -> Lv %d: each click is worth 15%% more of a %s's output, on every %s, up to %d seconds of its output (now %.1f seconds). It also %s.",
        TCF:ToolName(fam), to, f.spotNoun, f.spotNoun, maxSecs, secs, TCF:ToolUpgradeAdds(fam, true)), 1, 1, 1, true)
    else
      tt:AddLine(string.format("%s -> Lv %d: each click already pays the most it can, %d seconds of a %s's output. This level %s.",
        TCF:ToolName(fam), to, maxSecs, f.spotNoun, TCF:ToolUpgradeAdds(fam)), 1, 1, 1, true)
    end
    local cd, cdTo = TCF:ToolCooldown(fam), TCF:ToolCooldown(fam, to)
    -- two decimals, or as many more (up to four) as it takes to show the step
    local digits, rateDigits = "%.2f", "%.2f"
    for d = 3, 4 do if string.format(digits, cd) == string.format(digits, cdTo) then digits = "%." .. d .. "f" end end
    for d = 3, 4 do if string.format(rateDigits, 1 / cd) == string.format(rateDigits, 1 / cdTo) then rateDigits = "%." .. d .. "f" end end
    tt:AddLine(string.format("Clicks now: one every " .. digits .. "s (" .. rateDigits .. " a second). At level %d: one every " .. digits .. "s (" ..
      rateDigits .. " a second), %s faster.", cd, 1 / cd, to, cdTo, 1 / cdTo, TCF.ToolFasterPct(cd, cdTo)), 0.2, 1, 0.2, true)
    tt:AddLine(string.format("Every level makes clicks a little faster, a little less each time, and every 15 levels adds another roll for %s.",
      f.matNoun), 0.7, 0.7, 0.7, true)
    -- (1.9.2) while a glint combo runs, the click is shorter than the tool's: say so beside the tool's
    -- cooldown (only then)
    local pct = TCF:GlintSpeedPct(fam)
    if pct > 0 then
      tt:AddLine(string.format("Your glint combo makes clicks by hand %d%% faster for now: one click every %.2fs. It ends when you miss a glint.",
        pct, TCF:HandCooldown(fam)), 1, 0.82, 0, true)
    end
    -- (1.9.3) and multiplies what each click by hand gathers
    if TCF:GlintGatherMult(fam) > 1 then
      tt:AddLine(string.format("It also multiplies what each click by hand gathers: %s for now.", TCF.UI.GlintComboX(TCF:WorkshopCombo())), 1, 0.82, 0, true)
    end
  end)

  -- 3D creature models for Hunting Grounds and Cloth Spots (set when the view or family changes; a box
  -- keeps a creature it already shows, and sets it again itself if it comes back empty after being hidden)
  local function setSpotPicture(r, o)
    local id = o[5]
    r.matIcon = TCF.Icon(o[4])
    if id and id > 0 and r.fit and r.fit:SetDisplay(id) then
      r.modelId = id
      r.icon:Hide()
      r.mat:SetTexture(r.matIcon); r.mat:Show()
    else
      -- veins: the ore itself (and a creature with no model: its material)
      spotMaterial(r)
    end
  end
  -- which spots the rows show: rows start at spot win.spotScroll + 1
  local function spotTotal() return TCF:SpotCount() end
  local function placeRows(fam, force)
    local f = TCF.FAMILIES[fam]
    -- (1.7.4) whole pages (1-6, then 7-9), never overlapping; rows past the last spot are hidden
    local lastPage = floor((max(1, spotTotal()) - 1) / SPOT_ROWS) * SPOT_ROWS
    local off = min(max(0, floor((win.spotScroll or 0) / SPOT_ROWS + 0.5) * SPOT_ROWS), lastPage)
    win.spotScroll = off
    for k, r in ipairs(rows) do
      local i = off + k
      if i > spotTotal() then r.spot = nil; vis(r, false)
      elseif force or r.spot ~= i or r.spotFam ~= fam then
        vis(r, true)
        r.spot, r.spotFam = i, fam
        setSpotPicture(r, f.ops[i]); r.pick.tex:SetTexture(TCF.Icon(toolIcon(fam)))
        if TCF.HallToolLook then TCF:HallToolLook(r.pick.tex) end   -- (1.7.17) the Gilded Tool
        r.popT = nil; r.pop:Hide()
      end
    end
  end
  win.profSpotRows = rows   -- (for the tests: tools/tests/test_model_fit.py)
  local spotPage = Text(spotView, "GameFontHighlightSmall", nil, "CENTER")
  local spotUp = Button(spotView, "<", 26, 22, function() win.spotScroll = (win.spotScroll or 0) - SPOT_ROWS; TCF:PlaySound("click"); win:Refresh() end)
  local spotDown = Button(spotView, ">", 26, 22, function() win.spotScroll = (win.spotScroll or 0) + SPOT_ROWS; TCF:PlaySound("click"); win:Refresh() end)
  spotDown:SetPoint("TOPRIGHT", spotView, "TOPRIGHT", -14, -6 * 61 - 2)
  spotPage:SetPoint("RIGHT", spotDown, "LEFT", -4, 0); spotPage:SetWidth(64)
  spotUp:SetPoint("RIGHT", spotPage, "LEFT", -4, 0)
  for _, b in ipairs({ spotUp, spotDown }) do
    Tip(b, function(tt)
      tt:AddLine("More " .. FT().spotNounPlural, 1, 0.82, 0)
      tt:AddLine("Scroll with the mouse wheel too. The later ones open up as your business grows.", 1, 1, 1, true)
    end)
  end
  spotView:EnableMouseWheel(true)
  spotView:SetScript("OnMouseWheel", function(_, d) win.spotScroll = (win.spotScroll or 0) - d * SPOT_ROWS; win:Refresh() end)
  local function enterSpots(fam)
    local f = TCF.FAMILIES[fam]
    -- open on the newest spot this cat owns
    local s, top = TCF:ProfState(), 1
    for i = 1, spotTotal() do if s.ops[fam][i] and s.ops[fam][i].n > 0 then top = i end end
    if top < spotTotal() and TCF:SpotUnlocked(fam, top + 1) then top = top + 1 end
    win.spotScroll = floor((top - 1) / SPOT_ROWS) * SPOT_ROWS   -- the page with your newest spot
    placeRows(fam, true)
    spotView.clickHint = f.clickHint or ""
  end

  local function refreshSpots(fam)
    local f = TCF.FAMILIES[fam]
    local s = TCF:ProfState()
    -- the next upgrade: one level (1.9.3; 1.8.0 to 1.9.2 could jump to the next level that added something)
    local _, cost = TCF:ToolUpgrade(fam)
    -- the last word of the tool ("Knife" for the Skinning Knife) keeps the label inside the button
    toolBtn:SetText(string.format("Upgrade %s  %s", f.toolNoun:match("(%S+)$") or f.toolNoun, TCF.GoldStr(cost, 10)))
    fitText(toolBtn)
    toolBtn:SetEnabled(s.gold >= cost)
    local slvl, scost = TCF:SpeedLevel(fam), TCF:SpeedCost(fam)
    if scost then speedBtn:SetText(string.format("Hand speed %d  %s", slvl + 1, TCF.GoldStr(scost, 10))); speedBtn:SetEnabled(s.gold >= scost)
    else speedBtn:SetText("|cff20ff20Hand speed max|r"); speedBtn:SetEnabled(false) end
    fitText(speedBtn)
    -- a new cat sees how spots work; after that, how fast it clicks by hand
    local owned = false
    for i = 1, #s.ops[fam] do if s.ops[fam][i].n > 0 then owned = true; break end end
    if not owned then spotHint:SetText(spotView.clickHint or "")
    else
      -- (1.9.3) every tool level clicks faster, so there is no fastest tool to mention any more
      spotHint:SetText(string.format("By hand: %.1f clicks a second, faster with a better %s. Hold Shift for details.", TCF:HandClicksPerSecond(fam), f.toolNoun:lower()))
    end
    local lvl = TCF:ToolLevel(fam)
    local gskill = TCF:ProfSkill(fam)
    placeRows(fam)
    local total = spotTotal()
    vis(spotPage, total > SPOT_ROWS); vis(spotUp, total > SPOT_ROWS); vis(spotDown, total > SPOT_ROWS)
    spotPage:SetText(string.format("%d-%d of %d", win.spotScroll + 1, min(total, win.spotScroll + SPOT_ROWS), total))
    spotUp:SetEnabled(win.spotScroll > 0); spotDown:SetEnabled(win.spotScroll + SPOT_ROWS < total)
    local glitch = TCF:Glitch()
    -- (1.7.0) glints and spot events while the page is open (Workshop.lua)
    local shown = {}
    local live = {}
    for _, r in ipairs(rows) do if r.spot then shown[#shown + 1] = r.spot; live[#live + 1] = r end end
    if TCF.WorkshopTick then TCF:WorkshopTick(shown) end
    local gl = TCF.WorkshopGlint and TCF:WorkshopGlint()
    local ev = TCF.WorkshopEvent and TCF:WorkshopEvent()
    local combo = TCF.WorkshopCombo and TCF:WorkshopCombo() or 0
    if ev and ev.text then
      local left = max(0, floor(ev.ends - GetTime() + 0.5))
      local extra = ev.kind == "stash" and string.format("  |cffffffff%d / %d|r", ev.clicks, TCF.STASH_CLICKS) or ""
      spotHint:SetText(string.format("|cffffd100%s|r%s  |cff999999(%ds)|r", ev.text, extra, left))
    elseif combo > 0 then
      -- (1.9.2) and clicks by hand a bit faster (3% a point, 24% at most)
      spotHint:SetText(TCF.UI.GlintComboHint(combo, TCF:GlintSpeedPct(fam), f.toolNoun))
    end
    for _, r in ipairs(live) do
      local i = r.spot
      local glinting = gl and gl.fam == fam and gl.i == i and GetTime() < gl.ends
      if glinting then
        r.glint:Show(); r.glint:SetAlpha(0.6 + 0.4 * math.sin(GetTime() * 12))
        if r.glint.SetRotation then r.glint:SetRotation(GetTime() * 2) end
        r.pick.sel:Show(); r.pick.sel:SetVertexColor(1, 0.8, 0.2); r.pick.sel:SetAlpha(0.7 + 0.3 * math.sin(GetTime() * 14))
        r.pickLabel:SetText("|cffffd100Glint x5|r")
      else
        r.glint:Hide(); r.pick.sel:Hide()
        r.pickLabel:SetText("By hand")
      end
      local o, st = f.ops[i], s.ops[fam][i]
      local open, why, whyKind = TCF:SpotUnlocked(fam, i)
      -- the highest spot you own (the next one says "Next: buy one to start")
      local top = 0
      for k = 1, #s.ops[fam] do if (s.ops[fam][k].n or 0) > 0 then top = k end end
      if top == 0 then top = 1 end
      local glitched = glitch and glitch.fam == fam and glitch.i == i
      if r.icon:IsShown() then r.icon:SetDesaturated(st.n == 0) end
      if r.modelId and r.fit then r.fit:SetAlpha(st.n == 0 and 0.5 or 1) end
      r.count:SetText(st.n > 0 and st.n or "")
      if glitched then
        -- the patch secret: the row's name flickers while the spot is glitched
        r.name:SetText((math.sin(GetTime() * 18) > 0 and "|cffcc66ff" or "|cff66ffee") .. o[1] .. "?|r")
      elseif not open then r.name:SetText("|cff777777" .. o[1] .. "|r")
      elseif ev and ev.i == i and ev.kind == "rich" then r.name:SetText("|cffffd100x3|r " .. skillColor(gskill, TCF.SpotDifficulty(i)) .. o[1] .. "|r")
      elseif ev and ev.i == i and ev.kind == "stash" then r.name:SetText("|cffff8040Stash|r " .. skillColor(gskill, TCF.SpotDifficulty(i)) .. o[1] .. "|r")
      else r.name:SetText(skillColor(gskill, TCF.SpotDifficulty(i)) .. o[1] .. "|r") end
      local ct = TCF:OpCycleTime(fam, i)
      r.bar:SetMinMaxValues(0, 1)
      local idle = false
      if glitched then
        r.bar:SetValue(TCF:GlitchLeft() / TCF.GLITCH_SECONDS)
        r.bar.text:SetText(string.format("|cffcc66ffWork it by hand: %ds|r", TCF:GlitchLeft()))
      elseif not open then
        r.bar:SetValue(0)
        r.bar.text:SetText(whyKind == "ladder" and ("|cff999999" .. why .. "|r") or "|cff999999Opens later (hover for how)|r")
      elseif st.n > 0 then
        r.bar:SetValue(st.mgr and (ct < 0.3 and 1 or st.p) or (st.run and st.p or 0))
        idle = not st.mgr and not st.run
        if idle then
          -- an idle spot waits for you: say so, and make it pulse
          r.bar.text:SetText(string.format("|cffffd100Click to %s a cycle:|r %s", f.verb:lower(), TCF.GoldStr(TCF:OpRevenue(fam, i), 10)))
          r.sel:SetAlpha(0.45 + 0.4 * math.sin(GetTime() * 5))
        else
          r.bar.text:SetText(TCF.GoldStr(TCF:OpRevenue(fam, i), 10) .. " / " .. (ct >= 1 and string.format("%.1fs", ct) or string.format("%.2fs", ct)))
        end
      else
        r.bar:SetValue(0)
        r.bar.text:SetText(i == 1 and string.format("|cffffd100%s by hand with your %s ->|r", f.verb, f.toolNoun:lower())
          or i == top + 1 and "|cffffd100Next: buy one to start|r" or "|cff888888Buy one to start|r")
      end
      vis(r.sel, idle)
      local nextMs
      for _, ms in ipairs(TCF.MILESTONES) do if st.n < ms then nextMs = ms; break end end
      -- (1.7.0) the exact count below 10 million, so every click shows
      local have = floor(s.mats[o[2]] or 0)
      r.info:SetText(string.format("|cffcccccc%s %s|r   %s", have < 1e7 and TCF.Commas(have) or TCF.FormatBig(have), o[3],
        nextMs and string.format("Next speed boost at %d", nextMs) or "Max speed"))
      local canPick = i == 1 or st.n > 0
      r.pick:SetEnabled(canPick)
      if TCF.HallToolLook then TCF:HallToolLook(r.pick.tex, not canPick) else r.pick.tex:SetDesaturated(not canPick) end   -- (1.7.17) the Gilded Tool, grey when locked
      r.pick.count:SetText("")   -- (1.7.0) the tool's level shows on Upgrade, not on every button
      local count = s.buy == "max" and max(1, TCF:OpMaxBuy(fam, i)) or s.buy
      local bcost = TCF:OpCost(fam, i, count)
      if open then r.buy:SetText("x" .. count .. "  " .. TCF.GoldStr(bcost, 10)); r.buy:SetEnabled(s.gold >= bcost)
      else r.buy:SetText("|cff888888Locked|r"); r.buy:SetEnabled(false) end
      local fcost = TCF.PROF_OPS[i].foreman
      local h = st.mgr and TCF.HelperInfo and TCF:HelperInfo(fam, i)
      if h then r.mgr:SetText(string.format("|cff20ff20%s|r  Lv %d", h.name, h.level)); r.mgr:SetEnabled(false)
      elseif st.mgr then r.mgr:SetText("|cff20ff20Automated|r"); r.mgr:SetEnabled(false)
      -- (1.6.2) "Hire" and the price fit the button on one line; the tooltip names the helper
      else r.mgr:SetText("Hire " .. TCF.GoldStr(fcost, 10)); r.mgr:SetEnabled(st.n > 0 and s.gold >= fcost) end
    end
  end

  ------------------------------------------------ main profession: upgrades
  local upgView = View()
  local urows = {}
  for i = 1, 9 do
    local r = Panel(upgView, 532, 40, 0.85); r:SetPoint("TOP", 0, -(i - 1) * 43)
    r.icon = r:CreateTexture(nil, "ARTWORK"); r.icon:SetSize(30, 30); r.icon:SetPoint("LEFT", 6, 0)
    r.name = Text(r, "GameFontNormal", nil, "LEFT"); r.name:SetPoint("LEFT", r.icon, "RIGHT", 8, 0); r.name:SetWidth(360)
    r.buy = Button(r, "Buy", 130, 22, function() if r.u then TCF:BuyUpgrade(r.u.id); win:Refresh() end end)
    r.buy:SetPoint("RIGHT", -6, 0)
    urows[i] = r
  end
  local upgNote = Text(upgView, "GameFontDisableSmall", nil, "LEFT"); upgNote:SetPoint("TOPLEFT", 16, -9 * 43 - 4); upgNote:SetWidth(520)
  local function refreshUpgrades(fam)
    local s = TCF:ProfState()
    local list, total = {}, 0
    for _, u in ipairs(TCF.UPGRADES[fam] or {}) do
      total = total + 1
      if not s.upgrades[u.id] and (u.op == 0 or TCF:SpotUnlocked(fam, u.op)) then list[#list + 1] = u end
    end
    for i, r in ipairs(urows) do
      local u = list[i]; r.u = u
      vis(r, u)
      if u then
        r.icon:SetTexture(TCF.Icon(u.icon)); r.name:SetText(u.name)
        r.buy:SetText(TCF.GoldStr(u.cost, 10)); r.buy:SetEnabled(s.gold >= u.cost)
      end
    end
    local bought = 0
    for _, u in ipairs(TCF.UPGRADES[fam] or {}) do if s.upgrades[u.id] then bought = bought + 1 end end
    upgNote:SetText(bought >= total and "|cff20ff20Every upgrade bought.|r"
      or string.format("%d of %d upgrades bought.%s", bought, total, #list + bought < total and " More come with the later spots." or ""))
  end

  ------------------------------------------------ Herbalism: garden
  -- (1.6.7) 26 seeds in pages of 8, a seed per plot (right-click: grow the picked seed there next,
  -- shift-right-click: dig up and plant it now), and a button to grow it in every plot. The
  -- gardener and the garden upgrades have their own view (the second button: Gardener).
  local gardenView = View()
  win.seedSel = win.seedSel or "peacebloom"
  local SEED_PAGE = 8
  local seedBtns = {}
  local function seedPages() return math.ceil(#TCF.SEEDS / SEED_PAGE) end
  local function pageOf(key) local sd = TCF.SEED_BY_KEY[key]; return sd and floor((sd.index - 1) / SEED_PAGE) or 0 end
  local seedPrev = Button(gardenView, "<", 22, 32, function() win.seedPage = max(0, (win.seedPage or 0) - 1); win:Refresh() end)
  seedPrev:SetPoint("TOPLEFT", 6, -4)
  local seedNext = Button(gardenView, ">", 22, 32, function() win.seedPage = min(seedPages() - 1, (win.seedPage or 0) + 1); win:Refresh() end)
  seedNext:SetPoint("TOPRIGHT", -10, -4)
  gardenView:EnableMouseWheel(true)
  gardenView:SetScript("OnMouseWheel", function(_, d)
    win.seedPage = min(seedPages() - 1, max(0, (win.seedPage or 0) - d)); win:Refresh()
  end)
  for i = 1, SEED_PAGE do
    local b = IconButton(gardenView, 32); b:SetPoint("TOPLEFT", 40 + (i - 1) * 61, -4)
    b.price = Text(gardenView, "GameFontHighlightSmall"); b.price:SetPoint("TOP", b, "BOTTOM", 0, -2); b.price:SetWidth(62)
    b:SetScript("OnClick", function()
      local sd = b.seed
      if not sd then return end
      if TCF:ProfSkill("herbalism") >= sd[7] then win.seedSel = sd[1]; win.gardenMsg = nil
      else win.gardenMsg = { "|cffff5050" .. sd[2] .. " unlocks at Herbalism skill " .. sd[7] .. ". Harvest herbs (or brew potions) to raise your skill.|r", GetTime() + 4 } end
      win:Refresh()
    end)
    Tip(b, function(tt)
      local sd = b.seed
      if not sd then return end
      tt:AddLine(sd[2] .. " seeds", 1, 0.82, 0)
      tt:AddLine(string.format("Grows in %s. Seed: %s. A harvest pays %s per herb.", TCF.FormatDuration(sd[4]), TCF.GoldStr(TCF:SeedCost(sd)),
        TCF.GoldStr(TCF:HerbPay(sd) * TCF:ProfGoldMult())), 1, 1, 1, true)
      tt:AddLine("Seeds and harvests follow your cat's income.", 0.8, 0.8, 0.8, true)
      if sd.rare then
        local rh = TCF.RARE_BY_KEY[sd.rare[1]]
        tt:AddLine("Sometimes brings " .. (rh and rh.name or sd.rare[1]) .. " too.", 0.64, 0.4, 1, true)
      end
      if TCF:ProfSkill("herbalism") < sd[7] then tt:AddLine("Needs Herbalism " .. sd[7], 1, 0.3, 0.3)
      else addTeachLine(tt, TCF:ProfSkill("herbalism"), sd.teach or sd[7]) end
    end)
    seedBtns[i] = b
  end
  local seedHint = Text(gardenView, "GameFontHighlightSmall", nil, "LEFT")
  seedHint:SetPoint("TOPLEFT", 12, -56); seedHint:SetWidth(520)
  local plots = {}
  local function plotMsg(ok, why) win.gardenMsg = (not ok and why) and { "|cffff5050" .. why .. "|r", GetTime() + 4 } or nil end
  for i = 1, TCF.GARDEN_MAX_PLOTS do
    local p = CreateFrame("Button", nil, gardenView, U.BT)
    p:SetSize(126, 62); p:SetPoint("TOPLEFT", 12 + ((i - 1) % 4) * 131, -88 - floor((i - 1) / 4) * 66)
    if p.SetBackdrop then p:SetBackdrop(U.BACKDROP_PANEL); p:SetBackdropColor(0.20, 0.14, 0.08, 0.95) end
    p.icon = p:CreateTexture(nil, "ARTWORK"); p.icon:SetSize(28, 28); p.icon:SetPoint("TOPLEFT", 6, -6)
    p.name = Text(p, "GameFontNormalSmall", nil, "LEFT"); p.name:SetPoint("LEFT", p.icon, "RIGHT", 4, 0); p.name:SetWidth(70)
    -- the seed it grows next, when that's not what grows now
    p.nextIcon = p:CreateTexture(nil, "OVERLAY"); p.nextIcon:SetSize(16, 16); p.nextIcon:SetPoint("TOPRIGHT", -5, -5); p.nextIcon:Hide()
    p.bar = Bar(p, 112, 12, 0.3, 0.8, 0.3); p.bar:SetPoint("BOTTOM", 0, 8)
    p:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    if p.RegisterForClicks then p:RegisterForClicks("LeftButtonUp", "RightButtonUp") end
    p:SetScript("OnClick", function(_, button)
      local g = TCF:GardenState()
      local ok, why
      if i == g.n + 1 then
        ok = TCF:BuyPlot()
        if not ok then why = "Not enough Trade Gold for this plot (" .. TCF.GoldStr(TCF:PlotCost(g.n + 1)) .. ")." end
      elseif i > g.n + 1 then
        -- plots are bought in order: a locked plot further out does nothing
        ok, why = false, "Buy plot " .. (g.n + 1) .. " first."
      elseif button == "RightButton" then
        if IsShiftKeyDown and IsShiftKeyDown() then ok, why = TCF:PlotDig(i, win.seedSel)
        else ok, why = TCF:PlotSetNext(i, win.seedSel) end
      else
        local plot = g.plots[i]
        -- an empty plot plants the seed you picked (and remembers it)
        ok, why = TCF:PlotClick(i, (plot and plot.seed) and nil or win.seedSel)
      end
      plotMsg(ok, why)
      win:Refresh()
    end)
    -- clicked over and over to water: the box shows with Shift, or by itself on a plot to buy or a locked one
    U.QuietTip(p, function(tt)
      local g = TCF:GardenState()
      if i > g.n then
        tt:AddLine(i == g.n + 1 and "Buy this plot" or "Locked plot", 1, 0.82, 0)
        if i == g.n + 1 then
          local cost = TCF:PlotCost(i)
          local about = TCF:IncomeCostText(g, cost)
          tt:AddLine("Costs " .. TCF.GoldStr(cost) .. (about and (" (" .. about .. ")") or "") .. ". It stays when you sell your business.", 1, 1, 1, true)
        else tt:AddLine("Buy plot " .. (g.n + 1) .. " first.", 1, 1, 1, true) end
        return
      end
      local plot = g.plots[i]
      local sd = plot and TCF.SEED_BY_KEY[plot.seed]
      local want = TCF.SEED_BY_KEY[TCF:PlotWant(i) or ""]
      tt:AddLine(string.format("Plot %d%s", i, sd and (": " .. sd[2]) or ""), 1, 0.82, 0)
      if want and (not sd or want ~= sd) then
        tt:AddLine(string.format("Grows %s next%s.", want[2], TCF:GardenerLevel() >= 1 and " (Bramble plants it)" or ""), 0.4, 1, 0.4, true)
      end
      local sel = TCF.SEED_BY_KEY[win.seedSel]
      tt:AddLine(sd and (TCF:GardenerLevel() >= 1 and "Click: water it. The click that ripens it picks it by hand." or "Click: water it, or harvest it when it's ripe.") or ("Click: plant " .. (sel and sel[2] or "the seed you picked") .. "."), 1, 1, 1, true)
      if sel then
        tt:AddLine("Right-click: grow " .. sel[2] .. " here from the next harvest on.", 0.8, 0.8, 0.8, true)
        if sd then tt:AddLine("Shift-right-click: dig it up and plant " .. sel[2] .. " now (what grows is lost).", 0.8, 0.8, 0.8, true) end
      end
    end, function() return i > TCF:GardenState().n end)
    plots[i] = p
  end
  win.profPlots = plots
  -- grow the picked seed in every plot
  local plantAll = Button(gardenView, "Grow it in every plot", 258, 22, function()
    local ok, why = TCF:GardenPlantAll(win.seedSel)
    plotMsg(ok, why)
    win:Refresh()
  end)
  plantAll:SetPoint("TOPLEFT", 12, -292)
  Tip(plantAll, function(tt)
    local sel = TCF.SEED_BY_KEY[win.seedSel]
    tt:AddLine("Grow " .. (sel and sel[2] or "it") .. " in every plot", 1, 0.82, 0)
    tt:AddLine("Empty plots are planted now. Growing plots finish what they have, then grow this one from their next harvest on (Bramble the gardener replants them).", 1, 1, 1, true)
  end)
  local gardenerLine = Text(gardenView, "GameFontHighlightSmall", nil, "LEFT")
  gardenerLine:SetPoint("LEFT", plantAll, "RIGHT", 10, 0); gardenerLine:SetWidth(258)
  -- rare herbs and the potion you're under
  local rareLine = Text(gardenView, "GameFontHighlightSmall", nil, "LEFT"); rareLine:SetPoint("TOPLEFT", 12, -324); rareLine:SetWidth(520)
  local gardenNote = Text(gardenView, "GameFontHighlightSmall", nil, "LEFT"); gardenNote:SetPoint("TOPLEFT", 12, -344); gardenNote:SetWidth(520)
  local function refreshGarden()
    local g, s = TCF:GardenState()
    local skill = TCF:ProfSkill("herbalism")
    if win.seedPage == nil then win.seedPage = pageOf(win.seedSel) end
    win.seedPage = min(max(0, win.seedPage), seedPages() - 1)
    seedPrev:SetEnabled(win.seedPage > 0); seedNext:SetEnabled(win.seedPage < seedPages() - 1)
    for k, b in ipairs(seedBtns) do
      local sd = TCF.SEEDS[win.seedPage * SEED_PAGE + k]
      b.seed = sd
      vis(b, sd); vis(b.price, sd)
      if sd then
        b.tex:SetTexture(TCF.Icon(sd[3]))
        b.sel:SetShown(win.seedSel == sd[1]); b.tex:SetDesaturated(skill < sd[7])
        b.count:SetText((s.mats[sd[1]] or 0) > 0 and TCF.FormatBig(s.mats[sd[1]]) or "")
        local cost = TCF:SeedCost(sd)
        b.price:SetText(skill < sd[7] and ("|cff888888Skill " .. sd[7] .. "|r")
          or ((s.gold >= cost and "|cffffd100" or "|cffff5050") .. TCF.FormatBig(cost) .. "|r"))
      end
    end
    -- what clicking an empty plot will do (or why the last click didn't work)
    local sel = TCF.SEED_BY_KEY[win.seedSel]
    if win.gardenMsg and GetTime() < win.gardenMsg[2] then
      seedHint:SetText(win.gardenMsg[1])
    elseif sel then
      seedHint:SetText(string.format("Planting |cffffd100%s|r: seeds cost %s, grows in %s, pays %s a herb. Click a plot to plant or water it, right-click to grow it there next. Hold Shift over a plot for details.",
        sel[2], TCF.GoldStr(TCF:SeedCost(sel)), TCF.FormatDuration(sel[4]), TCF.GoldStr(TCF:HerbPay(sel) * TCF:ProfGoldMult())))
    end
    plantAll:SetText(sel and ("Grow " .. sel[2] .. " in every plot") or "Grow it in every plot")
    fitText(plantAll)
    for i, p in ipairs(plots) do
      local plot = g.plots[i]
      local want = i <= g.n and TCF.SEED_BY_KEY[TCF:PlotWant(i) or ""]
      if i > g.n then
        p.icon:SetTexture(TCF.Icon("INV_Misc_Bag_10")); p.icon:SetDesaturated(true)
        p.name:SetText(i == g.n + 1 and ("Buy plot\n" .. TCF.GoldStr(TCF:PlotCost(i), 10)) or "|cff666666Locked|r")
        p.bar:Hide(); p.nextIcon:Hide()
      elseif plot and plot.seed then
        local sd = TCF.SEED_BY_KEY[plot.seed]
        p.icon:SetTexture(TCF.Icon(sd[3])); p.icon:SetDesaturated(false)
        p.bar:Show(); p.bar:SetMinMaxValues(0, sd[4]); p.bar:SetValue(plot.grown)
        local left = (sd[4] - plot.grown) / TCF:GardenSpeed()
        p.name:SetText(sd[2]); p.bar.text:SetText(left <= 0 and "|cff20ff20Ready to harvest|r" or TCF.FormatDuration(left))
        if want and want ~= sd then p.nextIcon:SetTexture(TCF.Icon(want[3])); p.nextIcon:Show() else p.nextIcon:Hide() end
      else
        p.icon:SetTexture(TCF.Icon(want and want[3] or "INV_Misc_Flower_02")); p.icon:SetDesaturated(true)
        p.name:SetText(want and ("|cffaaaaaaEmpty|r\n|cff888888" .. want[2] .. "|r") or "|cffaaaaaaEmpty plot|r"); p.bar:Hide(); p.nextIcon:Hide()
      end
    end
    local gl = TCF:GardenerLevel()
    gardenerLine:SetText(gl >= 1 and string.format("|cff20ff20%s|r, %s Gardener, tends the garden.", TCF.GARDENER_NAME, TCF.GARDENER[gl].rank)
      or "|cffaaaaaaNo gardener yet: hire Bramble in Gardener.|r")
    local parts = {}
    for _, r in ipairs(TCF.RARE_HERBS) do
      parts[#parts + 1] = string.format("%s |cffa335ee%d|r", r.name, s.mats[r.key] or 0)
    end
    rareLine:SetText("Rare herbs:  " .. table.concat(parts, "   "))
    local pot = TCF:PotionLine()
    gardenNote:SetText(pot and ("|cff20ff20" .. pot .. "|r") or "|cff999999Brew potions from your herbs in Crafting.|r")
  end

  ------------------------------------------------ Herbalism: the gardener and the garden upgrades (1.6.7)
  local gardenerView = View()
  local gCard = Panel(gardenerView, 532, 150, 0.85); gCard:SetPoint("TOP", 0, -2)
  gCard.icon = gCard:CreateTexture(nil, "ARTWORK"); gCard.icon:SetSize(44, 44); gCard.icon:SetPoint("TOPLEFT", 10, -10)
  gCard.icon:SetTexture(TCF.Icon("Trade_Herbalism"))
  gCard.title = Text(gCard, "GameFontNormalLarge", nil, "LEFT"); gCard.title:SetPoint("TOPLEFT", 64, -10); gCard.title:SetWidth(280)
  gCard.sub = Text(gCard, "GameFontHighlightSmall", nil, "LEFT"); gCard.sub:SetPoint("TOPLEFT", 64, -34); gCard.sub:SetWidth(440)
  gCard.perks = {}
  for k = 1, #TCF.GARDENER do
    local fs = Text(gCard, "GameFontHighlightSmall", nil, "LEFT"); fs:SetPoint("TOPLEFT", 14, -58 - (k - 1) * 17); fs:SetWidth(504)
    if fs.SetWordWrap then fs:SetWordWrap(false) end
    gCard.perks[k] = fs
  end
  local trainBtn = Button(gCard, "Hire", 170, 24, function()
    local ok, why = TCF:TrainGardener()
    if not ok and why then win.gardenerMsg = { "|cffff5050" .. why .. "|r", GetTime() + 4 } else win.gardenerMsg = nil end
    TCF:PlaySound("click")
    win:Refresh()
  end)
  trainBtn:SetPoint("TOPRIGHT", -10, -12)
  Tip(trainBtn, function(tt)
    local gl = TCF:GardenerLevel()
    local nxt = TCF.GARDENER[gl + 1]
    if not nxt then tt:AddLine("Bramble is a Master Gardener", 1, 0.82, 0); return end
    tt:AddLine(gl == 0 and "Hire Bramble" or ("Train Bramble to " .. nxt.rank), 1, 0.82, 0)
    tt:AddLine(nxt.perk, 1, 1, 1, true)
    local cost = TCF:GardenerCost(gl + 1)
    local about = TCF:IncomeCostText(TCF:GardenState(), cost)
    tt:AddLine("Cost: " .. TCF.GoldStr(cost) .. (about and (" (" .. about .. ")") or ""), 1, 1, 1, true)
    tt:AddLine("Bramble's ranks stay when you sell your business.", 0.8, 0.8, 0.8, true)
  end)
  local upHead = Text(gardenerView, "GameFontNormal", nil, "LEFT"); upHead:SetPoint("TOPLEFT", 14, -162); upHead:SetText("Garden upgrades")
  local gUps = {}
  for i, u in ipairs(TCF.GARDEN_UPGRADES) do
    local b = UpgradeButton(gardenerView, 258, function() return u end, function() TCF:BuyGardenUpgrade(u.key); win:Refresh() end,
      function() return TCF:GardenState().up[u.key] end, function(x) return TCF:GardenUpgradeCost(x) end, function() return (TCF:GardenState()) end)
    b:SetPoint("TOPLEFT", 12 + ((i - 1) % 2) * 264, -182 - floor((i - 1) / 2) * 26)
    gUps[i] = b
  end
  local gStats = Text(gardenerView, "GameFontHighlightSmall", nil, "LEFT"); gStats:SetPoint("TOPLEFT", 14, -266); gStats:SetWidth(516)
  local gRare = Text(gardenerView, "GameFontHighlightSmall", nil, "LEFT"); gRare:SetPoint("TOPLEFT", 14, -290); gRare:SetWidth(516)
  local function refreshGardener()
    local g, s = TCF:GardenState()
    local gl = TCF:GardenerLevel()
    gCard.title:SetText(gl >= 1 and string.format("%s, %s Gardener", TCF.GARDENER_NAME, TCF.GARDENER[gl].rank) or "No gardener yet")
    fitText(gCard.title)
    gCard.icon:SetDesaturated(gl < 1)
    if win.gardenerMsg and GetTime() < win.gardenerMsg[2] then gCard.sub:SetText(win.gardenerMsg[1])
    else
      gCard.sub:SetText(gl >= 1 and "Tends your garden, even while you're offline."
        or "Hire Bramble to tend your garden, even offline.")
    end
    for k, fs in ipairs(gCard.perks) do
      local e = TCF.GARDENER[k]
      local col = k <= gl and "|cff20ff20" or (k == gl + 1 and "|cffffd100" or "|cff888888")
      fs:SetText(string.format("%s%s:|r %s%s|r", col, e.rank, k <= gl and "|cffffffff" or "|cff999999", e.perk))
    end
    local nxt = TCF.GARDENER[gl + 1]
    if nxt then
      local cost = TCF:GardenerCost(gl + 1)
      trainBtn:SetText((gl == 0 and "Hire  " or ("Train: " .. nxt.rank .. "  ")) .. TCF.GoldStr(cost, 10))
      trainBtn:SetEnabled(s.gold >= cost)
    else
      trainBtn:SetText("|cff20ff20Master Gardener|r"); trainBtn:SetEnabled(false)
    end
    fitText(trainBtn)
    for _, b in ipairs(gUps) do b:Update() end
    gStats:SetText(string.format("Harvests: |cffffffff%s|r   Rare herbs found: |cffa335ee%s|r   Seeds Bramble saved: |cffffffff%s|r   Growth speed: |cffffffff%d%%|r",
      TCF.FormatBig(g.harvests or 0), TCF.FormatBig(g.rares or 0), TCF.FormatBig(g.saved or 0), floor(TCF:GardenSpeed() * 100 + 0.5)))
    local parts = {}
    for _, r in ipairs(TCF.RARE_HERBS) do parts[#parts + 1] = string.format("|cffa335ee%s|r from %s", r.name, TCF.RareSources(r.key)) end
    gRare:SetText("Rare herbs come with some harvests: " .. table.concat(parts, "; ") .. ". They go into the best potions.")
  end

  ------------------------------------------------ First Aid: bandages
  local aidView = View()
  local clothBtns = {}
  for i, c in ipairs(TCF.CLOTH) do
    local b = IconButton(aidView, 30); b:SetPoint("TOPLEFT", 12 + (i - 1) * 104, -4)
    b.tex:SetTexture(TCF.Icon(c[3]))
    local buy = Button(aidView, "Buy 10", 62, 18, function() TCF:BuyCloth(c[1], 10); win:Refresh() end)
    buy:SetPoint("LEFT", b, "RIGHT", 4, 0)
    Tip(b, function(tt) tt:AddLine(c[2], 1, 1, 1); tt:AddLine("Drops from Adventure enemies around level " .. c[5] .. "+, or buy 10 for " .. TCF.GoldStr(c[4] * 10), 0.8, 0.8, 0.8, true) end)
    b.cloth = c; b.buyBtn = buy
    clothBtns[i] = b
  end
  local queueBar = Bar(aidView, 520, 16, 0.85, 0.2, 0.2); queueBar:SetPoint("TOPLEFT", 12, -42)
  local brows = {}
  for i, bd in ipairs(TCF.BANDAGES) do
    local r = CreateFrame("Frame", nil, aidView); r:SetSize(532, 24); r:SetPoint("TOPLEFT", 6, -64 - (i - 1) * 25)
    r.icon = r:CreateTexture(nil, "ARTWORK"); r.icon:SetSize(22, 22); r.icon:SetPoint("LEFT", 4, 0); r.icon:SetTexture(TCF.Icon(bd[3]))
    r.name = Text(r, "GameFontHighlightSmall", nil, "LEFT"); r.name:SetPoint("LEFT", r.icon, "RIGHT", 6, 0); r.name:SetWidth(270)
    r.stock = Text(r, "GameFontNormalSmall", nil, "RIGHT"); r.stock:SetPoint("RIGHT", -150, 0)
    r.m5 = Button(r, "Make 5", 66, 20, function() TCF:QueueBandages(bd[1], 5); win:Refresh() end); r.m5:SetPoint("RIGHT", -76, 0)
    r.m20 = Button(r, "Make 20", 68, 20, function() TCF:QueueBandages(bd[1], 20); win:Refresh() end); r.m20:SetPoint("RIGHT", -4, 0)
    r.bd = bd
    r:EnableMouse(true)
    Tip(r, function(tt)
      tt:AddLine(bd[2], 1, 0.82, 0)
      local sk = TCF:ProfSkill("firstaid")
      if sk < bd[7] then tt:AddLine("Needs First Aid " .. bd[7], 1, 0.3, 0.3) else addTeachLine(tt, sk, bd.teach or bd[7]) end
    end)
    brows[i] = r
  end
  local aUps = {}
  for i, u in ipairs(TCF.AID_UPGRADES) do
    local b = UpgradeButton(aidView, 172, function() return u end, function() TCF:BuyAidUpgrade(u.key); win:Refresh() end,
      function() return TCF:AidState().up[u.key] end, function(x) return TCF:AidUpgradeCost(x) end, function() return (TCF:AidState()) end)
    b:SetPoint("TOPLEFT", 12 + (i - 1) * 176, -320)
    aUps[i] = b
  end
  local aidNote = Text(aidView, "GameFontDisableSmall", "In Adventure your cat uses its best bandage when its health drops below 40% (every 20 seconds).", "LEFT")
  aidNote:SetPoint("TOPLEFT", 12, -350); aidNote:SetWidth(520)
  local function refreshAid()
    local a, s = TCF:AidState()
    local skill = TCF:ProfSkill("firstaid")
    for _, b in ipairs(clothBtns) do
      b.count:SetText(TCF.FormatBig(s.mats[b.cloth[1]] or 0)); b.buyBtn:SetEnabled(s.gold >= b.cloth[4] * 10)
    end
    if a.queue and a.queue.left > 0 then
      local bd = TCF.BANDAGE_BY_KEY[a.queue.key]
      queueBar:SetMinMaxValues(0, 1); queueBar:SetValue(a.queue.p)
      -- a manual queue waits when its cloth runs out and the contract can't buy more
      -- (not owned, or not enough Trade Gold): say so
      local cloth
      for _, c in ipairs(TCF.CLOTH) do if c[1] == bd[4] then cloth = c end end
      local short = (s.mats[bd[4]] or 0) < bd[5] and not (a.up.contract and cloth and s.gold >= cloth[4] * bd[5] * 10)
      queueBar.text:SetText("Making " .. bd[2] .. (a.queue.auto and " (field medic)" or ("  -  " .. a.queue.left .. " left"))
        .. (short and ("  |cffff5050(needs " .. TCF.MAT_BY_KEY[bd[4]].name .. ")|r") or ""))
    else
      queueBar:SetValue(0); queueBar.text:SetText("|cffaaaaaaNothing being made. Pick a bandage below.|r")
    end
    for _, r in ipairs(brows) do
      local bd = r.bd
      local can = skill >= bd[7]
      r.icon:SetDesaturated(not can)
      r.name:SetText(string.format("%s%s|r  |cff999999heals %d%%, %d %s%s|r", can and skillColor(skill, bd.teach or bd[7]) or "|cff777777", bd[2], bd[8] * 100, bd[5],
        TCF.MAT_BY_KEY[bd[4]].name, can and "" or (", skill " .. bd[7])))
      r.stock:SetText((s.mats[bd[1]] or 0) > 0 and ("x" .. (s.mats[bd[1]] or 0)) or "")
      r.m5:SetEnabled(can); r.m20:SetEnabled(can)
    end
    for _, b in ipairs(aUps) do b:Update() end
  end

  ------------------------------------------------ Fishing: the dock
  -- (1.9.1) A cartoon dock over a lake (Art/v/bg_dock, 512x256 like the Adventure backgrounds). Your cat
  -- sits on the dock with a fishing pole and fishes by itself (auto fishing); Pip the Fishing Buddy sits
  -- beside it once hired. Under the scene: the Auto fish switch and one big Cast / Reel in button, Pip's
  -- row, the spots, the catches (click to sell) and Riggle's Fishing Contest.
  --   view rows (y from the top): scene 2-222, buttons 228-258, a line 264, Pip 276-310, spots 316,
  --   catches 342-370, the contest 376-406 (the view is 418 tall; the compact layout scales it down)
  -- (its own block: the page builder is near Lua's 200 locals)
  local fishView, refreshFishing, enterFishing
  do
    fishView = View()
    local SCENE_W, SCENE_H = 528, 220
    local scene = Panel(fishView, SCENE_W, SCENE_H, 1); scene:SetPoint("TOP", 0, -2)
    if scene.SetClipsChildren then scene:SetClipsChildren(true) end
    local lake = scene:CreateTexture(nil, "BACKGROUND", nil, 0); lake:SetPoint("TOPLEFT", 4, -4); lake:SetPoint("BOTTOMRIGHT", -4, 4)
    lake:SetColorTexture(0.28, 0.52, 0.70, 1)
    local dockArt = scene:CreateTexture(nil, "BACKGROUND", nil, 1); dockArt:SetPoint("TOPLEFT", 4, -4); dockArt:SetPoint("BOTTOMRIGHT", -4, 4)
    -- the scene is 26 shorter than it was (246): the top of the sky is cut, so the dock keeps its place
    dockArt:SetTexture(TCF.ART_PATH .. "v\\bg_dock"); dockArt:SetTexCoord(0, 1, 1 - (SCENE_H - 8) / 238, 1)

    -- where things sit, in pixels from the scene's bottom-left corner. In bg_dock the dock runs
    -- from the left edge to x ~200 of 512 with its planks at y ~175 of 256 (about 77 px up here);
    -- open water is to the right of it, lily pads at x 220-270 and reeds from x 460.
    local DECK = 77
    -- the cartoon cat's body ends 46 units above the bottom of its 512-unit canvas
    local function seat(size) return DECK - floor(size * 46 / 512 + 0.5) end
    local CAT_SIZE, CAT_X = 112, 94           -- your cat, near the end of the dock
    local BUDDY_SIZE, BUDDY_X = 84, 28        -- Pip, beside it further back
    local BOB_X, BOB_Y = 350, 72              -- your bobber, out in the water
    local BBOB_X, BBOB_Y = 300, 50            -- Pip's bobber, closer in

    -- fishing lines are drawn on the scene itself, under the cats (they go behind your cat)
    local function MakeLine()
      local l = scene.CreateLine and scene:CreateLine(nil, "ARTWORK")
      if not l then return nil end
      if l.SetThickness then l:SetThickness(1.5) end
      l:SetColorTexture(0.95, 0.95, 0.90, 0.75)
      l:Hide()
      return l
    end
    local catLine, buddyLine = MakeLine(), MakeLine()
    local function placeLine(l, x1, y1, x2, y2)
      if not l then return end
      l:SetStartPoint("BOTTOMLEFT", scene, x1, y1); l:SetEndPoint("BOTTOMLEFT", scene, x2, y2)
    end
    local function poleTip(cat, x, size)
      local up = not (cat.pawState and cat.pawState.R)
      local y = POLE_TIP_Y - (up and PAW_LIFT or 0)
      return x + POLE_TIP_X / 512 * size, seat(size) + size - y / 512 * size
    end
    -- a small box on the scene: dark, with a coloured border
    local function SceneBox(parent, w, h, r, g, b)
      local f = CreateFrame("Frame", nil, parent, U.BT)
      f:SetSize(w, h)
      if f.SetBackdrop then
        f:SetBackdrop(U.BACKDROP_PANEL); f:SetBackdropColor(0.05, 0.06, 0.09, 0.82); f:SetBackdropBorderColor(r, g, b, 1)
      end
      return f
    end

    -- bobbers, splashes and catch text play above everything
    local fx = CreateFrame("Frame", nil, scene); fx:SetAllPoints(scene)
    if fx.SetFrameLevel and scene.GetFrameLevel then pcall(fx.SetFrameLevel, fx, (scene:GetFrameLevel() or 1) + 20) end
    local buddyHolder = CreateFrame("Button", nil, scene); buddyHolder:SetSize(BUDDY_SIZE, BUDDY_SIZE)
    buddyHolder:SetPoint("BOTTOMLEFT", BUDDY_X, seat(BUDDY_SIZE))
    local buddyCat = TCF.CreateCat(buddyHolder, BUDDY_SIZE, { preview = true })
    buddyCat.viewFrame = scene   -- (1.9.1) the scene they are laid out in (Cat:SetRoom)
    buddyCat.frame:SetPoint("CENTER")
    buddyHolder:Hide()
    -- his name and level, centred over him and kept short so it stays clear of your cat
    local buddyName = Text(fx, "GameFontNormalSmall"); buddyName:SetPoint("BOTTOM", buddyHolder, "TOP", 0, -8); buddyName:Hide()
    -- (1.9.1) the scene cuts at its edges (4 px border); the buddy's name sits over his hat
    Tip(buddyHolder, function(tt)
      local f = TCF:FishState()
      local lv = TCF.BUDDY_LEVELS[f.buddy]
      if not lv then return end
      tt:AddLine(TCF:BuddyTitle(), 1, 0.82, 0)
      tt:AddLine(string.format("Catches a fish at %s every %ds on his own line, also while you're away and while you fish by hand.", TCF.FISHING_SPOTS[f.spot].name, lv.every), 1, 1, 1, true)
      tt:AddLine(string.format("Next catch in %ds.", max(0, floor(lv.every - (f.bp or 0)))), 0.7, 0.7, 0.7)
    end)
    local catHolder = CreateFrame("Frame", nil, scene); catHolder:SetSize(CAT_SIZE, CAT_SIZE)
    catHolder:SetPoint("BOTTOMLEFT", CAT_X, seat(CAT_SIZE))
    local dockCat = TCF.CreateCat(catHolder, CAT_SIZE, { preview = true })
    dockCat.viewFrame = scene
    dockCat.frame:SetPoint("CENTER")
    dockCat:SetRoom("Fishing dock", nil, { left = CAT_X - 4, bottom = seat(CAT_SIZE) - 4, top = SCENE_H - seat(CAT_SIZE) - CAT_SIZE - 4,
      right = SCENE_W - CAT_X - CAT_SIZE - 4 })
    buddyCat.onLook = function(c)
      -- his name sits 8 px into the top of his square, or just over his hat when that reaches higher
      local y = math.max(-8, math.ceil(c:Reach(false, true)))
      buddyName:ClearAllPoints(); buddyName:SetPoint("BOTTOM", buddyHolder, "TOP", 0, y)
      c:SetRoom("Fishing buddy", { top = y }, { left = BUDDY_X - 4, bottom = seat(BUDDY_SIZE) - 4,
        top = SCENE_H - seat(BUDDY_SIZE) - BUDDY_SIZE - 4 })
    end

    -- the trophies on the dock post: the first Old Ironjaw and Old Crafty you reel in
    local trophies = {}
    for i, k in ipairs(TCF.FISH_TROPHIES) do
      local b = CreateFrame("Button", nil, fx, U.BT); b:SetSize(24, 24)
      b:SetPoint("BOTTOMLEFT", 188, DECK - 8 + (i - 1) * 26)   -- on the post at the end of the dock
      if b.SetBackdrop then b:SetBackdrop(U.BACKDROP_PANEL); b:SetBackdropColor(0.35, 0.22, 0.12, 1); b:SetBackdropBorderColor(0.85, 0.65, 0.30, 1) end
      b.tex = b:CreateTexture(nil, "ARTWORK"); b.tex:SetPoint("TOPLEFT", 3, -3); b.tex:SetPoint("BOTTOMRIGHT", -3, 3)
      b.tex:SetTexture(TCF.Icon(TCF.MAT_BY_KEY[k].icon))
      Tip(b, function(tt)
        tt:AddLine(TCF.MAT_BY_KEY[k].name, 0.64, 0.21, 0.93)
        tt:AddLine("Your first one, mounted on the dock post. A very rare catch by hand.", 1, 1, 1, true)
      end)
      b.key = k
      b:Hide()
      trophies[i] = b
    end

    local bobber = fx:CreateTexture(nil, "ARTWORK"); bobber:SetSize(36, 36)
    bobber:SetTexture(TCF.ART_PATH .. "ui_bobber", nil, nil, "NEAREST"); bobber:Hide()
    -- the Perfect ring: gold around the bobber for the first moment of the splash
    local ring = fx:CreateTexture(nil, "ARTWORK", nil, -1); ring:SetSize(76, 38)
    ring:SetTexture(TCF.ART_PATH .. "ui_ring"); ring:SetVertexColor(1, 0.82, 0.15, 0.95); ring:Hide()
    local buddyBobber = fx:CreateTexture(nil, "ARTWORK"); buddyBobber:SetSize(24, 24)
    buddyBobber:SetTexture(TCF.ART_PATH .. "ui_bobber", nil, nil, "NEAREST"); buddyBobber:Hide()
    local splash = Text(fx, "GameFontNormalLarge"); splash:SetPoint("BOTTOM", fx, "BOTTOMLEFT", BOB_X, BOB_Y + 22)
    -- a hand catch: "Perfect" (or "Big one"), the fish and the Trade Gold, floating up from the bobber
    local popBig = Text(fx, "GameFontNormalHuge"); popBig:Hide()
    local popFish = Text(fx, "GameFontHighlight"); popFish:Hide()
    local popGold = Text(fx, "GameFontHighlight"); popGold:Hide()
    local buddyPop = Text(fx, "GameFontNormalSmall"); buddyPop:Hide()
    local catPop = Text(fx, "GameFontNormalSmall"); catPop:Hide()

    -- bottom left, over the dock's legs: auto fishing today (your cat and Pip). Kept low so nothing on the
    -- scene ever covers your cat's or Pip's hat (a hat reaches the top of the cat's frame, y 179 here).
    local tallyBox = SceneBox(fx, 262, 46, 0.25, 0.85, 0.35); tallyBox:SetPoint("BOTTOMLEFT", 8, 6)
    local tallyDot = tallyBox:CreateTexture(nil, "ARTWORK"); tallyDot:SetSize(9, 9); tallyDot:SetPoint("TOPLEFT", 10, -10)
    local tallyHead = Text(tallyBox, "GameFontNormal", "Auto fishing", "LEFT"); tallyHead:SetPoint("TOPLEFT", 24, -7)
    local tallyState = Text(tallyBox, "GameFontHighlightSmall", nil, "LEFT"); tallyState:SetPoint("LEFT", tallyHead, "RIGHT", 6, 0); tallyState:SetWidth(140)
    local tallyLine = Text(tallyBox, "GameFontHighlightSmall", nil, "LEFT"); tallyLine:SetPoint("TOPLEFT", 10, -21); tallyLine:SetWidth(246)
    local tallyRare = Text(tallyBox, "GameFontHighlightSmall", nil, "LEFT"); tallyRare:SetPoint("TOPLEFT", 10, -33); tallyRare:SetWidth(246)
    Tip(tallyBox, function(tt)
      local t = TCF:FishAutoTally()
      tt:AddLine("Auto fishing", 1, 0.82, 0)
      tt:AddLine(string.format("Your cat catches a fish every %d seconds by itself, on any tab and while you're away (up to 24 hours).%s", TCF.FISH_AUTO_EVERY,
        TCF:FishState().buddy > 0 and " Pip fishes on his own line beside it." or ""), 1, 1, 1, true)
      tt:AddLine(string.format("Each auto catch pays %d%% of what the same fish pays when you reel it in by hand, and goes in your Bag.", TCF.FISH_AUTO_SHARE * 100), 0.8, 0.8, 0.8, true)
      tt:AddLine(string.format("Today: %s fish, %s Trade Gold.", TCF.Commas(t.n), TCF.FormatBig(t.gold)), 0.5, 1, 0.5)
    end)
    -- top right: the spot, and what you reeled in by hand today
    local sceneHint = Text(fx, "GameFontHighlightLarge"); sceneHint:SetPoint("TOPRIGHT", -14, -8); sceneHint:SetWidth(240); sceneHint:SetJustifyH("RIGHT")
    local handBox = SceneBox(fx, 168, 50, 0.95, 0.75, 0.20); handBox:SetPoint("TOPRIGHT", -8, -28)
    local handHead = Text(handBox, "GameFontNormal", "By hand today", "LEFT"); handHead:SetPoint("TOPLEFT", 10, -7)
    local handLine = Text(handBox, "GameFontHighlightSmall", nil, "LEFT"); handLine:SetPoint("TOPLEFT", 10, -22); handLine:SetWidth(152)
    local handStreak = Text(handBox, "GameFontHighlightSmall", nil, "LEFT"); handStreak:SetPoint("TOPLEFT", 10, -35); handStreak:SetWidth(152)
    handBox:Hide()

    ------------------------------------------------ under the scene: the switch and the big button
    local autoBtn = CreateFrame("Button", nil, fishView, U.BT); autoBtn:SetSize(192, 30); autoBtn:SetPoint("TOPLEFT", 12, -228)
    if autoBtn.SetBackdrop then autoBtn:SetBackdrop(U.BACKDROP_PANEL) end
    autoBtn:SetHighlightTexture("Interface\\Buttons\\UI-Panel-Button-Highlight", "ADD")
    local track = autoBtn:CreateTexture(nil, "ARTWORK"); track:SetSize(38, 18); track:SetPoint("LEFT", 10, 0)
    local knob = autoBtn:CreateTexture(nil, "OVERLAY"); knob:SetSize(16, 16)
    local autoText = Text(autoBtn, "GameFontNormalLarge", nil, "LEFT"); autoText:SetPoint("LEFT", track, "RIGHT", 10, 0)
    autoBtn:SetScript("OnClick", function()
      TCF:SetFishAuto(not TCF:FishAutoOn())
      TCF:PlaySound("click"); win:Refresh()
    end)
    Tip(autoBtn, function(tt)
      tt:AddLine("Auto fish", 1, 0.82, 0)
      tt:AddLine(string.format("On: your cat catches a fish every %d seconds by itself, on any tab and while you're away.", TCF.FISH_AUTO_EVERY), 1, 1, 1, true)
      tt:AddLine(string.format("Casting by hand turns it off while you fish. It turns back on by itself when you leave the dock or after %d seconds without a cast.", TCF.FISH_HAND_PAUSE), 0.8, 0.8, 0.8, true)
      if TCF:FishState().buddy > 0 then tt:AddLine("Pip always fishes, whatever you do.", 0.5, 1, 0.5, true) end
    end)

    local function setBigFont(b)
      if b.SetNormalFontObject then
        b:SetNormalFontObject("GameFontNormalLarge"); b:SetHighlightFontObject("GameFontHighlightLarge")
        if b.SetDisabledFontObject then b:SetDisabledFontObject("GameFontDisableLarge") end
      end
    end
    -- one big button: Cast, then Reel in
    local castBtn = Button(fishView, "Cast", 176, 30, function()
      local run = TCF.fishRun
      if run and (run.state == "waiting" or run.state == "bite") then
        TCF:FishReel(); dockCat:Tap("R")
        run = TCF.fishRun
        if run and run.state == "result" and run.kind ~= "miss" then dockCat:SetFaceFor(run.perfect and "sparkle" or "happy", 1.5) end
      else
        TCF:FishCast()
      end
      win:Refresh()
    end)
    castBtn:SetPoint("LEFT", autoBtn, "RIGHT", 10, 0)
    setBigFont(castBtn)
    local hintText = Text(fishView, "GameFontHighlightSmall", nil, "LEFT"); hintText:SetPoint("LEFT", castBtn, "RIGHT", 10, 0); hintText:SetWidth(158)
    local infoLine = Text(fishView, "GameFontHighlightSmall", nil, "LEFT"); infoLine:SetPoint("TOPLEFT", 14, -263); infoLine:SetWidth(532)
    infoLine:SetText("|cffaaaaaaAuto fishing runs on any tab and while you're away. Fishing by hand pays far more.|r")

    ------------------------------------------------ Pip's row
    local pipRow = Panel(fishView, 536, 34, 0.9); pipRow:SetPoint("TOPLEFT", 12, -276)
    local pipIcon = pipRow:CreateTexture(nil, "ARTWORK"); pipIcon:SetSize(26, 26); pipIcon:SetPoint("LEFT", 5, 0)
    pipIcon:SetTexture(TCF.Icon("Trade_Fishing"))
    -- (name and level on the left, the next level and its price in the middle, the button on the right)
    local pipName = Text(pipRow, "GameFontNormal", nil, "LEFT"); pipName:SetPoint("TOPLEFT", 38, -4); pipName:SetWidth(196)
    local pipSub = Text(pipRow, "GameFontHighlightSmall", nil, "LEFT"); pipSub:SetPoint("TOPLEFT", 38, -19); pipSub:SetWidth(196)
    local pipNext = Text(pipRow, "GameFontHighlightSmall", nil, "LEFT"); pipNext:SetPoint("TOPLEFT", 240, -5); pipNext:SetWidth(200)
    local pipCost = Text(pipRow, "GameFontHighlightSmall", nil, "LEFT"); pipCost:SetPoint("TOPLEFT", 240, -19); pipCost:SetWidth(200)
    -- short fish names for Pip's row
    local SHORT = { smallfish = "Smallfish", blackmouth = "Blackmouth", rockscale = "Rockscale Cod", sunscale = "Sunscale", whitescale = "Whitescale" }
    local pipBtn = Button(pipRow, "Upgrade", 86, 24, function()
      local ok, why = TCF:BuyBuddy()
      if not ok and why then TCF:Notice(why, "why") end
      win:Refresh()
    end)
    pipBtn:SetPoint("RIGHT", -5, 0)
    local function pipTip(tt)
      local nx = TCF:BuddyNext()
      tt:AddLine(TCF.BUDDY_NAME .. ", the Fishing Buddy", 1, 0.82, 0)
      tt:AddLine("He sits beside your cat on the dock and fishes at your chosen spot on his own line, also while you're away and while you fish by hand. He keeps his level when you sell your business.", 1, 1, 1, true)
      if nx then
        tt:AddLine(string.format("%s: a fish every %d seconds.", nx.name, nx.every), 0.5, 1, 0.5)
        tt:AddLine(string.format("Costs %s Trade Gold (%s of your income) and %s %s.", TCF.FormatBig(nx.gold), TCF.FishSecsWords(nx.secs),
          TCF.Commas(nx.n), TCF.MAT_BY_KEY[nx.fish].name), 1, 1, 1, true)
      end
    end
    Tip(pipBtn, pipTip); Tip(pipRow, pipTip)

    ------------------------------------------------ spots and catches
    local spotBtns = {}
    for i, sp in ipairs(TCF.FISHING_SPOTS) do
      local b = Button(fishView, sp.name, 104, 22, function() TCF:SetFishingSpot(i); win:Refresh() end)
      b:SetPoint("TOPLEFT", 12 + (i - 1) * 108, -314)
      Tip(b, function(tt)
        tt:AddLine(sp.name, 1, 0.82, 0)
        local names = {}
        for _, k in ipairs(sp.fish) do names[#names + 1] = TCF.MAT_BY_KEY[k].name end
        tt:AddLine(table.concat(names, ", "), 1, 1, 1, true)
        local finds = {}
        for _, a in ipairs(TCF.ANGLER_FINDS) do if i >= a.spot then finds[#finds + 1] = TCF.MAT_BY_KEY[a.key].name end end
        tt:AddLine("Angler's Finds by hand: " .. table.concat(finds, ", "), 0.64, 0.21, 0.93, true)
        if TCF:ProfSkill("fishing") < sp.skill then tt:AddLine("Needs Fishing " .. sp.skill, 1, 0.3, 0.3)
        else addTeachLine(tt, TCF:ProfSkill("fishing"), sp.teach or sp.skill) end
      end)
      b.spot = sp
      spotBtns[i] = b
    end
    for _, b in ipairs(spotBtns) do fitText(b) end
    local catchBtns = {}
    local CATCH_KEYS = { "smallfish", "longjaw", "bristle", "blackmouth", "trout", "rockscale", "nightfin", "sunscale", "eel", "whitescale", "pinchy", "boot",
      "tastyfish", "deviate", "wintersquid", "ironjaw", "crafty" }
    -- rare, or the only way to cook a dish or win the contest: never sold by a click here
    local KEEP_CLICK = { pinchy = true, ironjaw = true, crafty = true, deviate = true, wintersquid = true, tastyfish = true }
    local function about(g) return "about " .. TCF.FormatBig(g * TCF:FishGoldMult()) end
    -- a count that fits under a small icon: 388, 1.8K, 18K, 184K, 1.8M
    local function shortCount(n)
      n = floor(n)
      if n < 1000 then return tostring(n) end
      local e = floor(math.log10(n) / 3)
      local v = n / 10 ^ (e * 3)
      local suf = ({ "K", "M", "B", "T" })[e] or "T"
      return (v < 10 and string.format("%.1f", floor(v * 10) / 10) or tostring(floor(v))) .. suf
    end
    for i, k in ipairs(CATCH_KEYS) do
      local b = IconButton(fishView, 28); b:SetPoint("TOPLEFT", 12 + (i - 1) * 31.5, -342)
      b.count:SetFontObject("NumberFontNormalSmall")
      b.tex:SetTexture(TCF.Icon(TCF.MAT_BY_KEY[k].icon)); b.key = k
      b:SetScript("OnClick", function()
        if KEEP_CLICK[k] then return end
        TCF:SellMat(k, 10); win:Refresh()
      end)
      Tip(b, function(tt)
        local m = TCF.MAT_BY_KEY[k]
        local s = TCF:ProfState()
        tt:AddLine(m.name, 1, 1, 1)
        local src = TCF.MatSource and TCF:MatSource(k)
        if src then tt:AddLine(src, 0.6, 0.8, 1, true) end
        local secs = TCF.FISH_PAY[k]
        if k == "pinchy" then
          tt:AddLine("A rare catch: Mr. Pinchy grants a wish (a chest, TapCoins or Trade Gold).", 0.64, 0.21, 0.93, true)
        elseif secs then
          tt:AddLine(string.format("Reeled in by hand: %s (%s seconds of income)", about(TCF:FishPay(k)), secs), 1, 1, 1)
          tt:AddLine(string.format("Perfect: %s", about(TCF:FishPay(k, false, TCF.FISH_PERFECT_MULT))), 1, 0.82, 0)
          if TCF.FISH_HAND_ONLY[k] then tt:AddLine("Only ever caught by hand.", 0.64, 0.21, 0.93)
          else tt:AddLine(string.format("Caught by auto fishing: %s", about(TCF:FishPay(k, true))), 0.8, 0.8, 0.8) end
        end
        local n = floor(s.mats[k] or 0)
        if KEEP_CLICK[k] then tt:AddLine(string.format("You have %s. Kept for cooking and collecting: sell from the Bag if you like.", TCF.Commas(n)), 0.7, 0.7, 0.7, true)
        else tt:AddLine(string.format("Click: sell 10 for %s", about(TCF:MatSaleValue(k, 10))), 0, 1, 0) end
      end)
      catchBtns[i] = b
    end
    -- a thin bar between the fish every cast can bring and the ones only hands catch
    local catchSep = fishView:CreateTexture(nil, "ARTWORK"); catchSep:SetSize(2, 26)
    catchSep:SetColorTexture(0.85, 0.65, 0.25, 0.9); catchSep:SetPoint("TOPLEFT", 12 + 12 * 31.5 - 3, -343)

    ------------------------------------------------ Riggle's Fishing Contest
    local contestRow = CreateFrame("Frame", nil, fishView, U.BT); contestRow:SetSize(536, 32); contestRow:SetPoint("TOPLEFT", 12, -376)
    if contestRow.SetBackdrop then
      contestRow:SetBackdrop(U.BACKDROP_PANEL); contestRow:SetBackdropColor(0.12, 0.08, 0.04, 0.95); contestRow:SetBackdropBorderColor(0.95, 0.60, 0.15, 1)
    end
    local cIcon = contestRow:CreateTexture(nil, "ARTWORK"); cIcon:SetSize(24, 24); cIcon:SetPoint("LEFT", 5, 0)
    cIcon:SetTexture(TCF.Icon(TCF.MAT_BY_KEY.tastyfish.icon))
    local cName = Text(contestRow, "GameFontNormal", nil, "LEFT"); cName:SetPoint("TOPLEFT", 36, -4); cName:SetWidth(254)
    local cSub = Text(contestRow, "GameFontHighlightSmall", nil, "LEFT"); cSub:SetPoint("TOPLEFT", 36, -18); cSub:SetWidth(254)
    local cBar = CreateFrame("StatusBar", nil, contestRow); cBar:SetSize(128, 14); cBar:SetPoint("LEFT", 296, 0)
    cBar:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar"); cBar:SetStatusBarColor(0.95, 0.60, 0.15)
    local cBarBg = cBar:CreateTexture(nil, "BACKGROUND"); cBarBg:SetAllPoints(); cBarBg:SetColorTexture(0, 0, 0, 0.6)
    local cBarText = Text(cBar, "GameFontHighlightSmall"); cBarText:SetPoint("CENTER")
    local cPrize = Text(contestRow, "GameFontHighlight", nil, "RIGHT"); cPrize:SetPoint("RIGHT", -8, 0); cPrize:SetWidth(96)
    Tip(contestRow, function(tt)
      local c = TCF:FishContest()
      local def, sun = TCF.FISH_CONTEST, TCF.FISH_CONTEST.sunday
      tt:AddLine(c.name, 1, 0.82, 0)
      tt:AddLine(string.format("Once a day for your whole account: reel in %d Speckled Tastyfish by hand. While the goal is unmet, about 1 fish in 4 you reel in is one.", c.goal), 1, 1, 1, true)
      tt:AddLine(string.format("Prize: %d TapCoins and %d Prize Tickets. On Sundays it is the %s: %d fish for %d TapCoins and %d Prize Tickets.",
        def.coins, def.tickets, sun.name, sun.goal, sun.coins, sun.tickets), 0.8, 0.8, 0.8, true)
      tt:AddLine(string.format("Wins so far: %s. Riggle's gifts: the Weather-Beaten Fishing Hat (first win), a Tastyfish Bobber (5 wins) and the title \"the Angler\" (15 wins).", TCF.Commas(c.wins)), 0.5, 1, 0.5, true)
    end)

    ------------------------------------------------ dock looks and the animation
    -- your cat holds a fishing pole (your own fishing pole cosmetic if you wear one)
    local function dockLook()
      local look = TCF:GetAppearance()
      local m = look.main
      if not (m and not m.gear and m.art == "wpn_fishpole") then look.main = TCF.ITEMS.wpn_fishpole end
      look.off = nil
      return look
    end
    -- Pip: another fur than yours, a pole, and a hat once he's a Seasoned Angler
    local function buddyLook(level)
      local mine = TCF.db.look.fur
      local fur = TCF.ITEMS[mine == "fur_ginger" and "fur_snow" or "fur_ginger"]
      return { fur = fur, main = TCF.ITEMS[level >= 4 and "wpn_fishpole_a" or "wpn_fishpole"] or TCF.ITEMS.wpn_fishpole,
        head = level >= 2 and TCF.ITEMS.craft_fishing_hat or nil }
    end
    local lookT, buddyLevelShown, lastBp, lastAp, lastFish = 0, -1, nil, nil, nil   -- lastFish: whose fishing lastBp and lastAp are
    local function applyDockLooks(f)
      dockCat:ApplyAppearance(dockLook())
      if f.buddy > 0 then buddyCat:ApplyAppearance(buddyLook(f.buddy)) end
      lookT = 0
    end

    local fishT, buddyPopT, catPopT, popT, popRun = 0, 0, 0, 0, nil
    -- what the last frame set, so a frame only changes what changed (textures, texts, the switch)
    local shown = {}
    local function setOnce(key, value, apply)
      if shown[key] == value then return end
      shown[key] = value
      apply(value)
    end
    local function floatUp(fs, x, y, t, total)
      fs:ClearAllPoints(); fs:SetPoint("BOTTOM", fx, "BOTTOMLEFT", x, y + (total - t) * 8)
      fs:SetAlpha(min(1, t * 2))
    end
    -- one frame of the dock: positions, the switch, the big button and the hint (refreshFishing runs it too)
    local function step(e)
      fishT = fishT + e
      local f = TCF:FishState()
      local run = TCF.fishRun
      local st = run and run.state
      local cast = st == "waiting" or st == "bite"
      local auto = TCF:FishAutoOn()
      local bob = 0
      if st == "waiting" then bob = math.sin(fishT * 3) * 2
      elseif st == "bite" then bob = -6 + math.sin(fishT * (run.big and 45 or 30)) * (run.big and 8 or 5)
      elseif auto then bob = math.sin(fishT * 2) * 1.5 end
      -- your bobber: your cast, or auto fishing's line while it is on
      local showBob = cast or auto
      setOnce("bobber", TCF:FishTastyBobber() and "ui_bobber_fish" or "ui_bobber", function(v)
        bobber:SetTexture(TCF.ART_PATH .. v, nil, nil, "NEAREST")
        buddyBobber:SetTexture(TCF.ART_PATH .. v, nil, nil, "NEAREST")
      end)
      bobber:ClearAllPoints(); bobber:SetPoint("CENTER", fx, "BOTTOMLEFT", BOB_X, BOB_Y + bob)
      vis(bobber, showBob)
      if catLine then
        if showBob then
          local x, y = poleTip(dockCat, CAT_X, CAT_SIZE)
          placeLine(catLine, x, y, BOB_X, BOB_Y + bob + 10)
        end
        vis(catLine, showBob)
      end
      -- the gold ring: reel in while it shows for a Perfect
      local perfectNow = st == "bite" and not run.big and TCF:FishBiteAge(run) <= TCF.FISH_PERFECT
      ring:ClearAllPoints(); ring:SetPoint("CENTER", fx, "BOTTOMLEFT", BOB_X, BOB_Y + bob - 8)
      vis(ring, perfectNow)
      local splashKey = st == "bite" and (run.big and ("big" .. (run.clicks or 0)) or "splash") or ""
      setOnce("splash", splashKey, function()
        if st == "bite" then
          local left = max(1, TCF.FISH_BIG_CLICKS - (run.clicks or 0))
          splash:SetText(run.big and ((run.clicks or 0) == 0 and string.format("|cffff8040A big one. Click %d times.|r", left) or string.format("|cffff8040%d more.|r", left)) or "|cffffffffSplash|r")
        else splash:SetText("") end
      end)
      setOnce("cast", cast and "Reel in" or "Cast", function(v) castBtn:SetText(v) end)
      -- the result of a hand cast floats up from the bobber
      if st == "result" and run ~= nil and popRun ~= run.id then
        popRun = run.id
        if run.kind ~= "miss" and run.kind ~= "escape" then
          popT = 2.4
          popBig:SetText(run.big and "|cffff8040Big one|r" or run.perfect and "|cffffd100Perfect|r" or "")
          local col = run.kind == "pinchy" and "|cffa335ee" or (run.kind == "find" or run.kind == "treasure") and "|cffa335ee" or run.kind == "contest" and "|cffff9933" or "|cffffffff"
          popFish:SetText(col .. "+1 " .. (run.result or "") .. "|r")
          popGold:SetText((run.gold or 0) > 0 and ("|cff20ff20+" .. TCF.FormatBig(run.gold) .. " Trade Gold|r") or "")
        end
      elseif cast then popT = 0; popRun = nil end
      if popT > 0 then
        popT = popT - e
        floatUp(popBig, BOB_X, BOB_Y + 50, popT, 2.4)
        floatUp(popFish, BOB_X, BOB_Y + 32, popT, 2.4)
        floatUp(popGold, BOB_X, BOB_Y + 16, popT, 2.4)
      end
      vis(popBig, popT > 0); vis(popFish, popT > 0); vis(popGold, popT > 0)
      -- the hint beside the big button (a cast's result is set once)
      local hintKey = st == "result" and ("r" .. tostring(run.id) .. tostring(run.kind)) or st == "bite" and (run.big and "bigbite" or "bite") or st or "idle"
      setOnce("hint", hintKey, function()
        if st == "result" then
          local col = (run.kind == "miss" or run.kind == "escape") and "|cffff6060" or "|cffffffff"
          hintText:SetText(col .. (run.result or "") .. "|r" .. ((run.gold or 0) > 0 and ("\n|cff20ff20+" .. TCF.FormatBig(run.gold) .. " Trade Gold|r") or ""))
        elseif st == "waiting" then hintText:SetText("|cffaaaaaaWait for the splash...|r")
        elseif st == "bite" then hintText:SetText(run.big and "|cffff8040A big one is on the line. Click Reel in quickly.|r" or "|cffffd100A bite. Click Reel in.|r")
        else hintText:SetText("Reel in as the bobber splashes. A quick reel is Perfect.") end
      end)
      -- the switch
      setOnce("switch", auto, function(on)
        autoText:SetText(on and "Auto fish: |cff40ff40On|r" or "Auto fish: |cffaaaaaaOff|r")
        if autoBtn.SetBackdropBorderColor then
          autoBtn:SetBackdropColor(on and 0.06 or 0.08, on and 0.20 or 0.08, on and 0.08 or 0.10, 0.95)
          autoBtn:SetBackdropBorderColor(on and 0.25 or 0.45, on and 0.85 or 0.45, on and 0.35 or 0.50, 1)
        end
        track:SetColorTexture(on and 0.15 or 0.25, on and 0.65 or 0.25, on and 0.25 or 0.28, 1)
        knob:SetColorTexture(on and 0.95 or 0.65, on and 0.98 or 0.65, on and 0.95 or 0.68, 1)
        knob:ClearAllPoints(); knob:SetPoint(on and "RIGHT" or "LEFT", track, on and "RIGHT" or "LEFT", on and -1 or 1, 0)
      end)
      -- Pip's own bobber bobs gently; it dips and shows the fish when he catches one
      if f.buddy > 0 then
        local bb = math.sin(fishT * 2.2 + 1) * 1.5
        if buddyPopT > 0 then bb = bb - 4 end
        buddyBobber:ClearAllPoints(); buddyBobber:SetPoint("CENTER", fx, "BOTTOMLEFT", BBOB_X, BBOB_Y + bb)
        if buddyLine then
          local x, y = poleTip(buddyCat, BUDDY_X, BUDDY_SIZE)
          placeLine(buddyLine, x, y, BBOB_X, BBOB_Y + bb + 7)
        end
        -- a catch: the progress counter went back down
        if lastBp and lastFish == f and (f.bp or 0) + 0.001 < lastBp then
          buddyPopT = 1.2
          buddyCat:SetFaceFor("happy", 1.2)
          buddyPop:SetText("|cffffffff+1 fish|r")
        end
      end
      -- your cat's auto catch, the same way
      if lastAp and lastFish == f and (f.ap or 0) + 0.001 < lastAp and auto then
        catPopT = 1.2
        dockCat:SetFaceFor("happy", 1.2)
        catPop:SetText("|cffffffff+1 fish|r")
      end
      lastBp, lastAp, lastFish = f.bp or 0, f.ap or 0, f
      if buddyPopT > 0 then
        buddyPopT = buddyPopT - e
        buddyPop:ClearAllPoints(); buddyPop:SetPoint("BOTTOM", fx, "BOTTOMLEFT", BBOB_X, BBOB_Y + 14 + (1.2 - buddyPopT) * 16)
        buddyPop:SetAlpha(min(1, buddyPopT * 2))
      end
      vis(buddyPop, buddyPopT > 0)
      if catPopT > 0 then
        catPopT = catPopT - e
        catPop:ClearAllPoints(); catPop:SetPoint("BOTTOM", fx, "BOTTOMLEFT", BOB_X - 40, BOB_Y + 14 + (1.2 - catPopT) * 16)
        catPop:SetAlpha(min(1, catPopT * 2))
      end
      vis(catPop, catPopT > 0)
      lookT = lookT + e
      if lookT > 1 then applyDockLooks(f) end
    end
    fishView:SetScript("OnUpdate", function(_, e) step(e) end)
    -- leaving the dock: auto fishing goes back on (Fishing.lua TCF:FishLeaveDock)
    fishView:SetScript("OnHide", function() TCF:FishLeaveDock() end)
    enterFishing = function()
      applyDockLooks(TCF:FishState())
    end
    refreshFishing = function()
      local f, s = TCF:FishState()
      local skill = TCF:ProfSkill("fishing")
      for i, b in ipairs(spotBtns) do
        b:SetEnabled(skill >= b.spot.skill)
        if i == f.spot then b:LockHighlight() else b:UnlockHighlight() end
      end
      for _, b in ipairs(catchBtns) do
        local n = s.mats[b.key] or 0
        b.count:SetText(n > 0 and shortCount(n) or "")
        if b.tex.SetDesaturated then b.tex:SetDesaturated(n <= 0 and TCF.FISH_HAND_ONLY[b.key] and true or false) end
      end
      -- Pip appears on the dock once hired (and changes look as he levels up)
      if f.buddy ~= buddyLevelShown then
        buddyLevelShown = f.buddy
        local has = f.buddy > 0
        vis(buddyHolder, has); vis(buddyName, has); vis(buddyBobber, has)
        if buddyLine then vis(buddyLine, has) end
        if has then buddyCat:ApplyAppearance(buddyLook(f.buddy)) end
      end
      buddyName:SetText(f.buddy > 0 and string.format("%s, level %d", TCF.BUDDY_NAME, f.buddy) or "")
      sceneHint:SetText(TCF.FISHING_SPOTS[f.spot].name)
      for _, b in ipairs(trophies) do vis(b, type(f.trophies) == "table" and f.trophies[b.key]) end
      -- the tally: your cat and Pip today
      local t = TCF:FishAutoTally()
      local on, chosen = TCF:FishAutoOn(), TCF:FishAutoChosen()
      tallyDot:SetColorTexture(on and 0.25 or 0.6, on and 0.95 or 0.6, on and 0.35 or 0.6, 1)
      tallyState:SetText(on and "|cff40ff40on, also offline|r" or (chosen and "|cffaaaaaaoff while you fish|r") or "|cffaaaaaaoff|r")
      tallyLine:SetText(string.format("Today: %s fish, %s Trade Gold", TCF.Commas(t.n), TCF.FormatBig(t.gold)))
      local rare = {}
      if t.pinchy > 0 then rare[#rare + 1] = "Mr. Pinchy x" .. TCF.Commas(t.pinchy) end
      if t.bottles > 0 then rare[#rare + 1] = "Messages in a Bottle x" .. TCF.Commas(t.bottles) end
      tallyRare:SetText(#rare > 0 and ("|cffc080ff" .. table.concat(rare, ", ") .. "|r") or "")
      tallyBox:SetHeight(#rare > 0 and 46 or 34)
      -- by hand today, and the streak
      local h = TCF:FishHandTally()
      local streak = TCF:FishStreak()
      vis(handBox, h.n > 0 or streak > 0)
      handLine:SetText(string.format("%s fish, %s Perfect", TCF.Commas(h.n), TCF.Commas(h.perfect)))
      handStreak:SetText(streak > 0 and string.format("Streak %d: |cffffd100+%d%% a catch|r", streak, floor(TCF:FishStreakBonus() * 100 + 0.5))
        or "|cffaaaaaaNo streak yet|r")
      -- Pip's row
      local nx = TCF:BuddyNext()
      if f.buddy > 0 then
        pipName:SetText(TCF:BuddyTitle())
        -- (1.9.1 review) his level here too, as over his head ("Pip, level 3")
        pipSub:SetText(string.format("Level %d: a fish every %ds, also offline", f.buddy, TCF.BUDDY_LEVELS[f.buddy].every))
      else
        pipName:SetText(TCF.BUDDY_NAME .. ", the Fishing Buddy")
        pipSub:SetText("not hired yet")
      end
      if nx then
        local have = floor(s.mats[nx.fish] or 0)
        local ok = s.gold >= nx.gold and have >= nx.n
        pipNext:SetText(string.format("Next: %s (%ds)", nx.name, nx.every))
        pipCost:SetText(string.format("%s%s|r (%s), %s%s %s|r", s.gold >= nx.gold and "|cffffffff" or "|cffff6060", TCF.FormatBig(nx.gold), TCF.FishSecsWords(nx.secs),
          have >= nx.n and "|cffffffff" or "|cffff6060", TCF.Commas(nx.n), SHORT[nx.fish] or TCF.MAT_BY_KEY[nx.fish].name))
        pipBtn:SetText(f.buddy == 0 and "Hire" or "Upgrade")
        pipBtn:SetEnabled(ok)
        vis(pipBtn, true)
      else
        pipNext:SetText("|cff20ff20As quick as he gets|r")
        pipCost:SetText("")
        vis(pipBtn, false)
      end
      -- the contest
      local c = TCF:FishContest()
      cName:SetText(c.name)
      cSub:SetText(c.won and "|cff20ff20Won today. A new one starts tomorrow.|r" or string.format("Reel in %d Speckled Tastyfish by hand", c.goal))
      cBar:SetMinMaxValues(0, c.goal); cBar:SetValue(c.n)
      cBarText:SetText(string.format("%d / %d", c.n, c.goal))
      cPrize:SetText(string.format("|T%sui_coin:14:14|t %d  |T%s:14:14|t %d", TCF.ART_PATH, c.coins,
        TCF.Icon(TCF.FAIRE and TCF.FAIRE.TICKET_ICON or "INV_Misc_Ticket_Darkmoon_01"), c.tickets))
      step(0)
    end
  end

  ------------------------------------------------ Cooking: pot and recipe book
  local cookView = View()
  local ING = { "smallfish", "longjaw", "rockscale", "nightfin", "eel", "whitescale", "pinchy", "deviate", "wintersquid",   -- (1.9.1) the Angler's Finds
    "wolfmeat", "boarmeat", "raptor", "egg", "mystery", "peacebloom", "mageroyal", "kingsblood", "sungrass", "dreamfoil", "lotus",
    "mildspice", "hotspice", "mn_salt" }   -- (1.9.0) Rock Salt from the mine
  local ingBtns = {}
  for i, k in ipairs(ING) do
    -- (1.9.1) 12 to a row (23 ingredients with the Angler's Finds), a little smaller
    local b = IconButton(cookView, 26); b:SetPoint("TOPLEFT", 12 + ((i - 1) % 12) * 27, -4 - floor((i - 1) / 12) * 29)
    b.tex:SetTexture(TCF.Icon(TCF.MAT_BY_KEY[k].icon)); b.key = k
    b:SetScript("OnClick", function() TCF:PotAdd(k); win:Refresh() end)
    Tip(b, function(tt)
      tt:AddLine(TCF.MAT_BY_KEY[k].name, 1, 1, 1); tt:AddLine("Click to put it in the pot.", 0, 1, 0)
      local as = TCF.COOK_STANDS_IN and TCF.COOK_STANDS_IN[k]
      if as then tt:AddLine("Dug in the mine. It counts as " .. TCF.MAT_BY_KEY[as].name .. " in any dish you cook yourself (never the sous-chef's), and a few dishes ask for it.", 0.85, 0.7, 0.45, true) end
    end)
    ingBtns[i] = b
  end
  local spiceBtns = {}
  for i, sp in ipairs(TCF.SPICES) do
    local b = Button(cookView, "", 190, 20, function() TCF:BuySpice(sp[1], 10); win:Refresh() end)
    b:SetPoint("TOPLEFT", 340, -4 - (i - 1) * 24)
    b.sp = sp
    Tip(b, function(tt)
      local s = TCF:ProfState()
      tt:AddLine(sp[2], 1, 0.82, 0)
      tt:AddLine(string.format("Buy 10 for %s. You have %d.", TCF.GoldStr(sp[4] * 10), s.mats[sp[1]] or 0), 1, 1, 1)
      tt:AddLine("A cooking ingredient: put it in the pot with meat, fish or herbs to discover spiced dishes. "
        .. (i == 1 and "Mild Spices go into simpler dishes." or "Hot Spices go into fiery, high-level dishes."), 0.8, 0.8, 0.8, true)
      local c = TCF:CookState()
      local uses = {}
      for _, r in ipairs(TCF.COOK_RECIPES) do
        for _, ing in ipairs(r[4]) do if ing == sp[1] and c.known[r[1]] then uses[#uses + 1] = r[2]; break end end
      end
      tt:AddLine(#uses > 0 and ("Used in: " .. table.concat(uses, ", ")) or "Experiment in the pot to find out what uses it.", 0.5, 1, 0.5, true)
    end)
    spiceBtns[i] = b
  end
  local potSlots = {}
  for i = 1, 3 do
    local b = IconButton(cookView, 32); b:SetPoint("TOPLEFT", 12 + (i - 1) * 38, -64)
    if b.tex then b.tex:SetTexture(TCF.Icon("INV_Misc_Food_15")) end
    potSlots[i] = b
  end
  local cookBtn = Button(cookView, "Cook", 80, 26, function()
    local text = TCF:CookPot(); win.cookResult = text; win:Refresh()
  end)
  cookBtn:SetPoint("TOPLEFT", 140, -67)
  local clearBtn = Button(cookView, "Empty pot", 80, 26, function() TCF:PotClear(); win:Refresh() end); clearBtn:SetPoint("LEFT", cookBtn, "RIGHT", 6, 0)
  local cookResult = Text(cookView, "GameFontHighlight", nil, "LEFT"); cookResult:SetPoint("LEFT", clearBtn, "RIGHT", 10, 0); cookResult:SetWidth(220)
  local buffText = Text(cookView, "GameFontNormalSmall", nil, "LEFT"); buffText:SetPoint("TOPLEFT", 12, -100); buffText:SetWidth(520)
  local crows = {}
  for i, r in ipairs(TCF.COOK_RECIPES) do
    -- (1.9.1) 17 dishes: 14 apart from 114, 14 high, on one line each, so the list ends above the upgrades (at 384)
    local row = CreateFrame("Frame", nil, cookView); row:SetSize(532, 14); row:SetPoint("TOPLEFT", 6, -114 - (i - 1) * 14)
    row.icon = row:CreateTexture(nil, "ARTWORK"); row.icon:SetSize(14, 14); row.icon:SetPoint("LEFT", 4, 0)
    -- (1.9.0) the pick badge: a dish made with Rock Salt from the mine
    row.badge = row:CreateTexture(nil, "OVERLAY"); row.badge:SetSize(10, 10); row.badge:SetPoint("BOTTOMRIGHT", row.icon, "BOTTOMRIGHT", 3, -2)
    row.badge:SetTexture(TCF.Icon(TCF.MINE_BADGE_ICON or "INV_Pick_02")); row.badge:SetShown(TCF.DishUsesMine and TCF.DishUsesMine(r) or false)
    row.name = Text(row, "GameFontHighlightSmall", nil, "LEFT"); row.name:SetPoint("LEFT", row.icon, "RIGHT", 6, 0); row.name:SetWidth(312)
    if row.name.SetWordWrap then row.name:SetWordWrap(false) end
    row.count = Text(row, "GameFontNormalSmall", nil, "RIGHT"); row.count:SetPoint("RIGHT", -184, 0)
    row.eat = Button(row, "Eat", 44, 14, function() TCF:EatDish(r[1]); win:Refresh() end); row.eat:SetPoint("RIGHT", -132, 0)
    row.cook = Button(row, "Cook", 52, 14, function() TCF:CookKnown(r[1]); win:Refresh() end); row.cook:SetPoint("RIGHT", -74, 0)
    row.chef = Button(row, "Chef", 64, 14, function() TCF:CookState().chefRecipe = r[1]; win:Refresh() end); row.chef:SetPoint("RIGHT", -4, 0)
    Tip(row.chef, function(tt) tt:AddLine("Sous-chef recipe", 1, 0.82, 0); tt:AddLine("Your sous-chef keeps cooking this one (needs the Sous-Chef upgrade).", 1, 1, 1, true) end)
    row.r = r
    row:EnableMouse(true)
    Tip(row, function(tt)
      local sk = TCF:ProfSkill("cooking")
      tt:AddLine(TCF:CookState().known[r[1]] and r[2] or "Unknown recipe", 1, 0.82, 0)
      if sk < r[5] then tt:AddLine("Needs Cooking " .. r[5], 1, 0.3, 0.3) else addTeachLine(tt, sk, r.teach or r[5]) end
      if TCF.DishUsesMine and TCF.DishUsesMine(r) then tt:AddLine("The pick badge: it uses Rock Salt from the mine.", 0.85, 0.7, 0.45, true) end
    end)
    crows[i] = row
  end
  local cUps = {}
  for i, u in ipairs(TCF.COOK_UPGRADES) do
    local b = UpgradeButton(cookView, 258, function() return u end, function() TCF:BuyCookUpgrade(u.key); win:Refresh() end,
      function() return TCF:CookState().up[u.key] end, function(x) return TCF:CookUpgradeCost(x) end, function() return (TCF:CookState()) end)
    b:SetPoint("TOPLEFT", 12 + (i - 1) * 264, -384)
    cUps[i] = b
  end
  local function refreshCooking()
    local c, s = TCF:CookState()
    local skill = TCF:ProfSkill("cooking")
    local inPot = {}
    for _, k in ipairs(c.pot) do inPot[k] = (inPot[k] or 0) + 1 end
    for _, b in ipairs(ingBtns) do
      local have = (s.mats[b.key] or 0) - (inPot[b.key] or 0)
      b.count:SetText(have > 0 and TCF.FormatBig(have) or ""); b.tex:SetDesaturated(have <= 0)
    end
    for _, b in ipairs(spiceBtns) do
      local cost = b.sp[4] * 10
      b:SetText(string.format("Buy 10 %s  %s%s|r", b.sp[2], s.gold >= cost and "|cffffd100" or "|cffff5050", TCF.FormatBig(cost)))
      b:SetEnabled(s.gold >= cost)
    end
    for i, b in ipairs(potSlots) do
      local k = c.pot[i]
      b.tex:SetTexture(TCF.Icon(k and TCF.MAT_BY_KEY[k].icon or "INV_Misc_Food_15")); b.tex:SetDesaturated(not k); b.tex:SetAlpha(k and 1 or 0.3)
    end
    cookBtn:SetEnabled(#c.pot > 0)
    cookResult:SetText(win.cookResult or "|cffaaaaaaPut up to 3 ingredients in the pot and cook.|r")
    local b = c.buff
    if b and b["until"] > time() then
      buffText:SetText(string.format("|cff20ff20Well Fed:|r %s (+%d%% %s, %s left)", TCF.COOK_BY_KEY[b.key][2], b.value * 100, TCF.BUFF_TEXT[b.kind], TCF.FormatDuration(b["until"] - time())))
    else buffText:SetText("|cffaaaaaaNot Well Fed. Eat a dish for a buff (one at a time).|r") end
    for _, row in ipairs(crows) do
      local r = row.r
      local known = c.known[r[1]]
      row.icon:SetTexture(TCF.Icon(known and r[3] or "INV_Misc_QuestionMark")); row.icon:SetDesaturated(not known)
      if known then
        row.name:SetText(string.format("%s%s|r  |cff999999+%d%% %s, %dm|r", skill >= r[5] and skillColor(skill, r.teach or r[5]) or "|cff888888", r[2], r[7] * 100, TCF.BUFF_TEXT[r[6]], r[8]))
      else
        row.name:SetText(string.format("|cff888888??? (%d ingredients, skill %d): %s|r", #r[4], r[5], r[9]))
      end
      row.count:SetText((s.mats[r[1]] or 0) > 0 and ("x" .. s.mats[r[1]]) or "")
      row.eat:SetEnabled((s.mats[r[1]] or 0) > 0)
      row.cook:SetEnabled(known and skill >= r[5])
      row.chef:SetEnabled(known and true or false)
      row.chef:SetText(c.chefRecipe == r[1] and "|cff20ff20Chef|r" or "Chef")
    end
    for _, b2 in ipairs(cUps) do b2:Update() end
  end

  ------------------------------------------------ crafting (all professions)
  -- Every recipe of the profession: the ones you can make first (by skill), then the locked
  -- ones greyed out with the skill they need. Gear recipes show the real item and how it
  -- compares with what your cat wears; cosmetic recipes say "Cosmetic only (no stats)".
  -- Scroll with the mouse wheel or the arrow buttons.
  local craftView = View()
  local CROWS = 7
  local craftHead = Text(craftView, "GameFontNormal", nil, "LEFT"); craftHead:SetPoint("TOPLEFT", 14, -2); craftHead:SetWidth(282)
  if craftHead.SetWordWrap then craftHead:SetWordWrap(false) end
  local craftLegend = Text(craftView, "GameFontDisableSmall", nil, "RIGHT"); craftLegend:SetPoint("TOPRIGHT", -14, -4); craftLegend:SetWidth(240)
  if craftLegend.SetWordWrap then craftLegend:SetWordWrap(false) end
  local crafts = {}
  local craftList = {}
  local powerCache = {}
  local function powerDelta(it)
    local c = powerCache[it.id]
    local now = GetTime()
    if not c or now - c.t > 2 then
      c = { t = now, d = TCF.GearUpgrade and TCF:GearUpgrade(it) or nil }
      powerCache[it.id] = c
    end
    return c.d
  end
  local function recipeEnter(r, owner)
    local rec = r.recipe
    if not rec then return end
    local it = TCF:RecipeItem(rec)
    if not it then return end
    GameTooltip:SetOwner(owner, "ANCHOR_RIGHT")
    if rec.supply then
      TCF:SupplyTooltip(GameTooltip, rec.supply)   -- (1.7.17) a satchel supply (Satchel.lua)
    elseif rec.mineUse then
      TCF:MineUseTooltip(GameTooltip, rec)   -- (1.9.0) a use for mine goods (MineUses.lua)
    elseif rec.dye then
      TCF:DyeTooltip(GameTooltip, it)   -- (1.7.17) a dye (Dyes.lua)
    elseif rec.ward or it.ward then
      TCF:WardTooltip(GameTooltip, it.id)   -- (1.7.17) a protection potion or ward charm (BossPrep.lua)
    elseif rec.potion then
      -- (1.6.7) a potion: what it does, how long, and the one-at-a-time rule
      GameTooltip:AddLine("|c" .. TCF.RARITY[it.rarity].hex .. it.name .. "|r")
      GameTooltip:AddLine("Drink: " .. TCF.PotionEffectText(it, TCF:PotionMinutes(it)) .. ".", 0.2, 1, 0.2, true)
      GameTooltip:AddLine("One potion at a time: drinking another replaces it. It counts on top of a Well Fed dish.", 0.8, 0.8, 0.8, true)
      local have = TCF:ProfState().mats[it.id] or 0
      GameTooltip:AddLine(string.format("You have %d.", have), 1, 1, 1)
    elseif rec.gear then
      TCF:GearTooltip(GameTooltip, it)
    else
      TCF:ItemTooltip(GameTooltip, it, true)   -- already says "Cosmetic only (no stats)"
    end
    if not rec.potion and not rec.supply and not rec.dye and not rec.ward and not rec.mineUse then TCF.UI.ShowTryOn(win, it) end
    local p = TCF.PROF_BY_KEY[rec.prof]
    GameTooltip:AddLine(" ")
    GameTooltip:AddLine(string.format("Recipe: %s%s", p and p.name or rec.prof, rec.skill and (" " .. rec.skill) or ""), 1, 0.82, 0)
    -- (1.9.0) the pick badge: it takes goods dug in the mine or made at its camp
    if TCF.RecipeUsesMine and TCF.RecipeUsesMine(rec) then GameTooltip:AddLine("The pick badge: it uses goods from the mine.", 0.85, 0.7, 0.45, true) end
    local s = TCF:ProfState()
    for mk, need in pairs(rec.mats) do
      local m = TCF.MAT_BY_KEY[mk]
      local have = s.mats[mk] or 0
      GameTooltip:AddDoubleLine((m and m.name) or mk, TCF.FormatBig(have) .. " / " .. TCF.FormatBig(need),
        1, 1, 1, have >= need and 0.2 or 1, have >= need and 1 or 0.3, have >= need and 0.2 or 0.3)
      -- (1.7.3) short on it: where it comes from
      local src = have < need and TCF.MatSource and TCF:MatSource(mk)
      if src then GameTooltip:AddLine("   " .. src, 0.6, 0.8, 1, true) end
    end
    if rec.gear then GameTooltip:AddLine("Crafted gear goes straight into your bag.", 0.7, 0.7, 0.7, true) end
    if rec.gold then GameTooltip:AddLine(string.format("Also uses %s Trade Gold to fix the colour.", TCF.FormatBig(rec.gold)), 1, 0.82, 0, true) end
    if rec.potion or rec.dye then GameTooltip:AddLine("Brewing raises your Herbalism skill.", 0.7, 0.7, 0.7, true)
    elseif rec.supply then GameTooltip:AddLine(string.format("One craft makes %d. Supplies don't raise your skill.", rec.n or 1), 0.7, 0.7, 0.7, true)
    elseif rec.ward then GameTooltip:AddLine("Ward charms don't raise your skill.", 0.7, 0.7, 0.7, true)
    elseif rec.mineUse then GameTooltip:AddLine("It doesn't raise your skill.", 0.7, 0.7, 0.7, true)
    else TCF.UI.PreviewHint(GameTooltip, win, it) end
    if rec.starter then
      local done, total = TCF:StarterProgress(rec.prof)
      GameTooltip:AddLine(string.format("Starter set (%d/%d made): a cheap white piece for each slot, so a new cat can wear a full crafted set.", done, total), 0.88, 0.75, 0.5, true)
    end
    GameTooltip:Show()
  end
  local function recipeLeave()
    GameTooltip:Hide()
    TCF.UI.HideTryOn(win)
  end
  for i = 1, CROWS do
    local r = Panel(craftView, 532, 48, 0.85); r:SetPoint("TOP", 0, -22 - (i - 1) * 50)
    r.gearBtn = U.GearButton(r, 40); r.gearBtn:SetPoint("LEFT", 5, 0); r.gearBtn:Hide()
    r.cell = U.ItemCell(r, 40); r.cell:SetPoint("LEFT", 5, 0); r.cell:Hide()
    for _, b in ipairs({ r.gearBtn, r.cell }) do
      b:SetScript("OnEnter", function(s) recipeEnter(r, s) end)
      b:SetScript("OnLeave", recipeLeave)
      -- (1.6.3) shift-click the picture: try the item on the cat
      b:SetScript("OnClick", function(s)
        local it = r.recipe and TCF:RecipeItem(r.recipe)
        if it and TCF.UI.PreviewClick(win, it) then recipeEnter(r, s) end
      end)
    end
    r:SetScript("OnEnter", function(s) recipeEnter(r, s) end)
    r:SetScript("OnLeave", recipeLeave)
    r.name = Text(r, "GameFontNormal", nil, "LEFT"); r.name:SetPoint("TOPLEFT", 52, -4); r.name:SetWidth(350)
    r.info = Text(r, "GameFontHighlightSmall", nil, "LEFT"); r.info:SetPoint("LEFT", 52, -1); r.info:SetWidth(350)
    r.need = Text(r, "GameFontHighlightSmall", nil, "LEFT"); r.need:SetPoint("BOTTOMLEFT", 52, 4); r.need:SetWidth(350)
    for _, fs in ipairs({ r.name, r.info, r.need }) do if fs.SetWordWrap then fs:SetWordWrap(false) end end
    r.delta = Text(r, "GameFontNormal", nil, "RIGHT"); r.delta:SetPoint("RIGHT", -124, 0)
    -- (1.9.0) the pick badge on a recipe that uses mine goods, over the corner of its picture
    r.badge = CreateFrame("Frame", nil, r); r.badge:SetSize(17, 17); r.badge:SetPoint("TOPLEFT", 1, -1)
    if r.badge.SetFrameLevel and r.GetFrameLevel and r:GetFrameLevel() then r.badge:SetFrameLevel(r:GetFrameLevel() + 6) end
    r.badge.bg = r.badge:CreateTexture(nil, "ARTWORK"); r.badge.bg:SetAllPoints(); r.badge.bg:SetColorTexture(0, 0, 0, 0.75)
    r.badge.tex = r.badge:CreateTexture(nil, "OVERLAY"); r.badge.tex:SetPoint("TOPLEFT", 1, -1); r.badge.tex:SetPoint("BOTTOMRIGHT", -1, 1)
    r.badge.tex:SetTexture(TCF.Icon(TCF.MINE_BADGE_ICON or "INV_Pick_02")); r.badge.tex:SetTexCoord(0.08, 0.92, 0.08, 0.92)
    r.badge:Hide()
    -- (1.6.7) potions: their icon, and a Drink button left of Brew
    r.pot = CreateFrame("Button", nil, r); r.pot:SetSize(40, 40); r.pot:SetPoint("LEFT", 5, 0)
    r.pot.tex = r.pot:CreateTexture(nil, "ARTWORK"); r.pot.tex:SetAllPoints()
    r.pot.count = Text(r.pot, "NumberFontNormal", nil, "RIGHT"); r.pot.count:SetPoint("BOTTOMRIGHT", 2, -2)
    r.pot:SetScript("OnEnter", function(s) recipeEnter(r, s) end)
    r.pot:SetScript("OnLeave", recipeLeave)
    r.pot:Hide()
    r.drink = Button(r, "Drink", 58, 22, function()
      if r.recipe and (r.recipe.potion or r.recipe.ward) then
        local ok, why = TCF:DrinkPotion(r.recipe.potion or r.recipe.ward)
        if not ok and why then TCF:Notice(why, "why") end
        win:Refresh()
      end
    end)
    r.drink:SetPoint("RIGHT", -120, 0); r.drink:Hide()
    Tip(r.drink, function(tt)
      local it = r.recipe and TCF:RecipeItem(r.recipe)
      if not it then return end
      tt:AddLine((it.charm and "Use " or "Drink ") .. it.name, 1, 0.82, 0)
      tt:AddLine(TCF.PotionEffectText(it, TCF:PotionMinutes(it)) .. ".", 1, 1, 1, true)
      local cur
      if TCF.PotionReplaces then cur = TCF:PotionReplaces(it) else cur = TCF:PotionLine() end
      if cur then tt:AddLine("Replaces " .. cur .. ".", 1, 0.5, 0.3, true) end
    end)
    r.craft = Button(r, "Craft", 62, 22, function()
      if r.recipe and TCF:Craft(r.recipe) then TCF:PlaySound("click"); win:Refresh() end
    end)
    r.craft:SetPoint("RIGHT", -52, 0)
    r.all = Button(r, "All", 42, 22, function()
      if r.recipe and TCF:CraftAll(r.recipe) > 0 then TCF:PlaySound("click"); win:Refresh() end
    end)
    r.all:SetPoint("RIGHT", -6, 0)
    Tip(r.all, function(tt)
      local rec = r.recipe
      if not rec then return end
      local n = TCF:CraftCount(rec)
      tt:AddLine(n > 1 and string.format("Craft %d", n) or "Craft many", 1, 0.82, 0)
      if n > 0 then tt:AddLine(string.format("Makes %d with the materials you have (at most %d with one click).", n, TCF.CRAFT_ALL_MAX), 1, 1, 1, true)
      else tt:AddLine("You don't have enough materials yet.", 1, 0.3, 0.3, true) end
    end)
    Tip(r.craft, function(tt)
      local rec = r.recipe
      if not rec then return end
      local it = TCF:RecipeItem(rec)
      tt:AddLine("Craft " .. (it and it.name or ""), 1, 0.82, 0)
      local why = TCF:CraftBlocked(rec)
      if why then tt:AddLine(why, 1, 0.3, 0.3, true)
      elseif not TCF:CanCraft(rec) then tt:AddLine("You don't have enough materials yet.", 1, 0.3, 0.3, true)
      else tt:AddLine(rec.gear and "Uses the materials and puts the item in your bag." or rec.mineUse and "Uses the materials. " .. (TCF.MINE_USE_BY_KEY[rec.mineUse] and TCF.MINE_USE_BY_KEY[rec.mineUse].about or "") or rec.ward and "Uses the materials and puts the charm in your Profession Bag." or rec.supply and "Uses the materials and puts the supplies in your Profession Bag, ready for the satchel." or rec.dye and "Uses the materials and brews a batch of dyes." or "Uses the materials and adds it to your collection.", 1, 1, 1, true) end
      if TCF.CRAFT_FAMILY[rec.prof] then addTeachLine(tt, TCF:ProfSkill(rec.prof), rec.skill or 1) end
    end)
    crafts[i] = r
  end
  -- (1.9.3) the pages sit at the right end of the row, clear of the search box and the Sets button (centred, a
  -- bigger UI scale pushed "<" under the Sets button)
  local craftDown = Button(craftView, ">", 28, 20, function() win.craftScroll = (win.craftScroll or 0) + CROWS; win:Refresh() end)
  craftDown:SetPoint("TOPRIGHT", -22, -22 - CROWS * 50 - 6)
  local craftPage = Text(craftView, "GameFontHighlightSmall"); craftPage:SetPoint("RIGHT", craftDown, "LEFT", -10, 0)
  local craftUp = Button(craftView, "<", 28, 20, function() win.craftScroll = max(0, (win.craftScroll or 0) - CROWS); win:Refresh() end)
  craftUp:SetPoint("RIGHT", craftPage, "LEFT", -10, 0)
  -- (1.7.4) search the recipes by name
  local search = CreateFrame("EditBox", nil, craftView, "InputBoxTemplate")
  search:SetSize(150, 20); search:SetPoint("TOPLEFT", 22, -22 - CROWS * 50 - 6)
  if search.SetAutoFocus then search:SetAutoFocus(false) end
  if search.SetMaxLetters then search:SetMaxLetters(40) end
  local searchHint = Text(search, "GameFontDisableSmall", "Search recipes", "LEFT"); searchHint:SetPoint("LEFT", 2, 0)
  local searchClear = Button(craftView, "x", 20, 20, function() search:SetText(""); if search.ClearFocus then search:ClearFocus() end end)
  searchClear:SetPoint("LEFT", search, "RIGHT", 2, 0)
  search:SetScript("OnTextChanged", function(self)
    local t = self:GetText() or ""
    searchHint:SetShown(t == "")
    searchClear:SetShown(t ~= "")
    if t ~= (win.craftSearch or "") then win.craftSearch = t; win.craftScroll = 0; win:Refresh() end
  end)
  search:SetScript("OnEscapePressed", function(self) if self.ClearFocus then self:ClearFocus() end end)
  search:SetScript("OnEnterPressed", function(self) if self.ClearFocus then self:ClearFocus() end end)
  searchClear:Hide()
  win.craftSearchBox = search
  -- (1.7.3) only the set recipes (the long-chase legendary sets live at the end of the list)
  -- (kept on win, not a local: this builder is at Lua's limit of 200 locals)
  win.craftSetsButton = Button(craftView, "Sets", 54, 20, function()
    win.craftSetsOnly = not win.craftSetsOnly; win.craftScroll = 0; TCF:PlaySound("click"); win:Refresh()
  end)
  win.craftSetsButton:SetPoint("LEFT", search, "RIGHT", 26, 0)
  Tip(win.craftSetsButton, function(tt)
    tt:AddLine("Set recipes", 1, 0.82, 0)
    tt:AddLine("Show only the pieces of cosmetic sets, including the legendary sets. Click again for every recipe.", 1, 1, 1, true)
  end)
  craftView:EnableMouseWheel(true)
  craftView:SetScript("OnMouseWheel", function(_, d) win.craftScroll = max(0, (win.craftScroll or 0) - d * 2); win:Refresh() end)

  local function recipeLocked(rec)
    if rec.qm and TCF.WardRecipeKnown and not TCF:WardRecipeKnown(rec.qm) then return true end   -- (1.7.17) BossPrep.lua
    return rec.skill and TCF:ProfSkill(rec.prof) < rec.skill and true or false
  end
  -- the starter set sits at the top while the crafting skill is low
  local function starterFirst(key) return TCF.CRAFT_FAMILY[key] and TCF:ProfSkill(key) < TCF.STARTER_SET_SKILL end
  -- the sorted list: makeable first (by skill), then locked (by skill)
  local lastCraftSig
  local function buildCraftList(key)
    -- the page refreshes several times a second: only rebuild when the craft, skill or recipes change
    local q = (win.craftSearch or ""):lower():gsub("^%s+", ""):gsub("%s+$", "")
    local setsOnly = win.craftSetsOnly and true or false
    local sig = key .. ":" .. TCF:ProfSkill(key) .. ":" .. #(TCF.RECIPES[key] or {}) .. ":" .. q .. ":" .. tostring(setsOnly)
      .. ":" .. (TCF.DyeListSig and TCF:DyeListSig() or "")   -- (1.7.17) each cat sees its own dye recipes
      .. ":" .. (TCF.WardListSig and TCF:WardListSig() or "")   -- (1.7.17) and its own Boss Prep recipes
    if sig == lastCraftSig and #craftList > 0 then
      local open = 0
      for _, e in ipairs(craftList) do if not e.locked then open = open + 1 end end
      return open
    end
    lastCraftSig = sig
    wipe(craftList)
    for idx, rec in ipairs(TCF.RECIPES[key] or {}) do
      local it = TCF:RecipeItem(rec)
      -- (1.7.4) the search box: the item's name, or its set's
      local match = q == ""
      if it and not match then
        local def = rec.set and TCF.COSMETIC_SET_BY_KEY and TCF.COSMETIC_SET_BY_KEY[rec.set]
        match = (it.name or ""):lower():find(q, 1, true) or (rec.title and rec.title:lower():find(q, 1, true)) or (def and def.name:lower():find(q, 1, true)) and true or false
      end
      -- (1.7.3) the Sets button: only the recipes of sets (the legendary sets too)
      if setsOnly and not rec.set then match = false end
      if it and match then craftList[#craftList + 1] = { rec = rec, idx = idx, locked = recipeLocked(rec) } end
    end
    local first = starterFirst(key)
    table.sort(craftList, function(a, b)
      if first and (a.rec.starter and true or false) ~= (b.rec.starter and true or false) then return a.rec.starter and true or false end
      if a.locked ~= b.locked then return not a.locked end
      local sa, sb = a.rec.skill or 0, b.rec.skill or 0
      if sa ~= sb then return sa < sb end
      return a.idx < b.idx
    end)
    local open = 0
    for _, e in ipairs(craftList) do if not e.locked then open = open + 1 end end
    return open
  end
  -- opening the list scrolls to your newest recipes and the next ones to unlock
  local function enterCraft(key)
    local open = buildCraftList(key)
    win.craftScroll = starterFirst(key) and 0 or max(0, open - (CROWS - 2))
  end

  local function refreshCraft(key)
    local s = TCF:ProfState()
    buildCraftList(key)
    local p = TCF.PROF_BY_KEY[key]
    local isCraft = TCF.CRAFT_FAMILY[key] and true or false
    local skill = TCF:ProfSkill(key)
    if isCraft then
      local fam = TCF.CRAFT_FAMILY[key]
      local f = TCF.FAMILIES[fam]
      if starterFirst(key) then
        local done, total = TCF:StarterProgress(key)
        craftHead:SetText(string.format("%s |cffffffff%d / 300|r   %sStarter set %d/%d made|r", f.craftName, skill,
          done >= total and "|cff20ff20" or "|cffffd100", done, total))
      else
        craftHead:SetText(string.format("%s |cffffffff%d / 300|r    |cffaaaaaa%s %d / 300|r", f.craftName, skill, f.skillName or f.tab, TCF:ProfSkill(fam)))
      end
      craftLegend:SetText("")
    else
      craftHead:SetText(string.format("%s crafting  |cffffffff(skill %d / 300)|r", p and p.name or key, skill))
      if key == "herbalism" then
        -- (1.6.7) potions are here too: the one you're under, or how they work
        local b = TCF:PotionActive()
        local pit = b and TCF.POTION_BY_KEY[b.key]
        if pit then
          craftLegend:SetText(string.format("|cff20ff20%s|r (%s left)", pit.name, TCF.FormatDuration(b["until"] - time())))
          local lw = textWidth(craftLegend)
          if type(lw) == "number" and lw > 238 then craftLegend:SetText(string.format("|cff20ff20Potion:|r %s left", TCF.FormatDuration(b["until"] - time()))) end
        else
          craftLegend:SetText("Brew potions and dyes.")
        end
      else
        craftLegend:SetText("Cosmetics change your cat's look only.")
      end
    end
    fitText(craftHead)
    local maxScroll = max(0, #craftList - CROWS)
    win.craftScroll = min(max(0, win.craftScroll or 0), maxScroll)
    local off = win.craftScroll
    local level = TCF:CD().level
    for i, r in ipairs(crafts) do
      local e = craftList[off + i]
      local rec = e and e.rec
      r.recipe = rec
      vis(r, rec)
      if rec then
        local it = TCF:RecipeItem(rec)
        local lockedRow = e.locked
        local skillTxt = ""
        if rec.skill then
          skillTxt = "  " .. (lockedRow and "|cffff5050" or (isCraft and not rec.supply and not rec.ward and skillColor(skill, rec.skill) or "|cffaaaaaa")) .. "Skill " .. rec.skill .. "|r"
        end
        vis(r.pot, rec.potion or rec.dye or rec.supply or rec.ward or rec.mineUse); vis(r.drink, (rec.potion or rec.ward) and (s.mats[rec.potion or rec.ward] or 0) > 0)
        vis(r.badge, TCF.RecipeUsesMine and TCF.RecipeUsesMine(rec))
        r.drink:SetText(rec.ward and "Use" or "Drink")
        r.craft:SetText((rec.potion or rec.dye) and "Brew" or "Craft")
        if rec.potion or rec.dye then
          vis(r.cell, false); vis(r.gearBtn, false)
          r.pot.tex:SetTexture(TCF.Icon(it.icon)); r.pot.tex:SetDesaturated(lockedRow); r.pot.tex:SetAlpha(lockedRow and 0.55 or 1)
          local have = s.mats[it.id] or 0
          r.pot.count:SetText(have > 0 and have or "")
          local col = lockedRow and "|cff888888" or ("|c" .. TCF.RARITY[it.rarity].hex)
          r.name:SetText(col .. it.name .. "|r" .. skillTxt)
          if rec.dye then r.info:SetText(TCF.DyeInfoText(it))   -- (1.7.17) Dyes.lua
          else r.info:SetText("|cff66ccff" .. (it.ward and "Ward" or "Potion") .. "|r  |cffcccccc" .. TCF.PotionEffectText(it, TCF:PotionMinutes(it)) .. "|r") end
          r.delta:SetText("")
          r.drink:SetEnabled(have > 0)
        elseif rec.supply then
          TCF.UI.SupplyRecipeRow(r, rec, it, s, lockedRow, skillTxt)   -- (1.7.17) UI_Satchel.lua
        elseif rec.ward then
          TCF.UI.WardRecipeRow(r, rec, it, s, lockedRow, skillTxt)   -- (1.7.17) UI_BossPrep.lua
        elseif rec.mineUse then
          TCF.UI.MineUseRecipeRow(r, rec, it, s, lockedRow, skillTxt)   -- (1.9.0) UI_MineBag.lua
        elseif rec.gear then
          vis(r.cell, false); vis(r.gearBtn, true)
          r.gearBtn:SetGear(it)
          r.gearBtn.icon:SetDesaturated(lockedRow); r.gearBtn.icon:SetAlpha(lockedRow and 0.55 or 1)
          local n = TCF:Bag()[it.id] or 0
          r.gearBtn.count:SetText(n > 0 and n or "")
          local col = lockedRow and "|cff888888" or ("|c" .. TCF.RARITY[it.q].hex)
          local note = ""
          if not TCF:RecipeUsable(rec) then note = "  |cffff9933(your class can't wear this)|r"
          elseif n > 0 then note = "  |cff20ff20(you have " .. n .. ")|r" end
          r.name:SetText(col .. it.name .. "|r" .. skillTxt .. note)
          local summary = TCF.GearSummary and TCF.GearSummary(it) or ""
          r.info:SetText(string.format("%s|cffffd100%d|r  %s %s%s  |cff999999%s|r", rec.starter and "|cffe0c080Starter set|r  " or "", it.ilvl, TCF.ITEM_TYPE_NAMES[it.sub] or "",
            TCF.ITEM_SLOT_NAMES[it.slot] or "", (it.req or 0) > level and ("  |cffff9933level " .. it.req .. "|r") or "", summary))
          local d = (not lockedRow) and powerDelta(it) or nil
          if d then r.delta:SetText(d > 0 and ("|cff20ff20+" .. d .. "|r") or d < 0 and ("|cffff4040" .. d .. "|r") or "|cff999999=|r")
          else r.delta:SetText("") end
        else
          vis(r.gearBtn, false)
          r.cell:SetItem(it, TCF.db.owned[it.id] and true or false, false)
          if lockedRow then r.cell.pic:SetAlpha(0.3) end
          local col = lockedRow and "|cff888888" or ("|c" .. TCF.RARITY[it.rarity].hex)
          r.name:SetText(col .. it.name .. "|r" .. skillTxt .. (TCF.db.owned[it.id] and "  |cff20ff20(owned)|r" or ""))
          local slot = TCF.SLOT_BY_KEY[it.slot]
          r.info:SetText("|cffd38cffCosmetic only (no stats)|r  |cff999999" .. (it.slot == "skin" and "Cat skin" or (slot and slot.name or "")) .. "|r")
          r.delta:SetText("")
        end
        -- materials: have / need, then why it can't be made yet
        local keys, parts, plain = {}, {}, {}
        for mk in pairs(rec.mats) do keys[#keys + 1] = mk end
        -- (1.9.0) a recipe's mine goods first, so the end of a long line never hides them (MineUses.lua)
        table.sort(keys, TCF.MatOrderMineFirst)
        for _, mk in ipairs(keys) do
          local need, have = rec.mats[mk], s.mats[mk] or 0
          local m = TCF.MAT_BY_KEY[mk]
          local nm = m and m.name or mk
          parts[#parts + 1] = string.format("%s%s/%s|r %s", have >= need and "|cff20ff20" or "|cffff5050",
            TCF.FormatBig(min(have, need)), TCF.FormatBig(need), nm)
          plain[#plain + 1] = TCF.FormatBig(need) .. " " .. nm
        end
        local why = TCF:CraftBlocked(rec)
        if why then r.need:SetText("|cffff5050" .. why .. "|r  |cff888888Uses " .. table.concat(plain, ", ") .. "|r")
        else r.need:SetText(table.concat(parts, ",  ")) end
        r.craft:SetEnabled(TCF:CanCraft(rec))
        -- (1.6.7) the button says how many it makes ("x12", "x50"), so "All" never means 50
        local nAll = TCF:CraftCount(rec)
        r.all:SetText("x" .. nAll)
        r.all:SetEnabled(nAll > 1)
      end
    end
    if win.craftSetsButton then
      if win.craftSetsOnly then win.craftSetsButton:LockHighlight() else win.craftSetsButton:UnlockHighlight() end
    end
    if #craftList == 0 then craftPage:SetText((win.craftSearch or "") ~= "" and "|cff888888No recipe matches.|r" or "|cff888888No recipes yet.|r")
    else
      craftPage:SetText(string.format("Recipes %d-%d of %d", off + 1, min(#craftList, off + CROWS), #craftList))
    end
    craftUp:SetEnabled(off > 0); craftDown:SetEnabled(off < maxScroll)
  end

  ------------------------------------------------ renown
  local renView = View()
  local renInfo = Text(renView, "GameFontHighlightSmall", nil, "LEFT"); renInfo:SetPoint("TOPLEFT", 16, -8); renInfo:SetWidth(520); renInfo:SetSpacing(3)
  local renBtn = Button(renView, "Sell the business", 180, 26, function()
    if IsShiftKeyDown() then TCF:PrestigeTrade() else TCF:Print("Shift-click to sell everything you bought with Trade Gold for Renown.", true) end
  end)
  renBtn:SetPoint("TOPLEFT", 16, -234)
  if TCF.HallAttach then TCF:HallAttach(renView, renBtn, win) end   -- (1.7.17) the Hall of Renown button (UI_HallOfRenown.lua)
  local function refreshRenown()
    local s = TCF:ProfState()
    local gain = TCF:RenownOnReset()
    local unlocks = {}
    for _, p in ipairs(TCF:ProfList()) do
      if (p.gold or 0) > 0 then unlocks[#unlocks + 1] = string.format("%s%s at %s|r", TCF:ProfUnlocked(p.key) and "|cff20ff20" or "|cffaaaaaa", p.name, TCF.FormatBig(p.gold)) end
    end
    -- (1.7.0) what selling does to the money, in plain percentages
    local nowPct, afterPct = s.renown * 2, (s.renown + gain) * 2
    local more = floor(((1 + 0.02 * (s.renown + gain)) / (1 + 0.02 * s.renown) - 1) * 100 + 0.5)
    renInfo:SetText(string.format(
      "%s Your %s cat's business:\n\n" ..
      "|cffffd100Renown|r is permanent: each point adds 2%% to this cat's Trade Gold and to the goods its spots gather.\n\n" ..
      "Renown now: |cffffffff%s|r, so you earn |cffffffff+%s%%|r.\n" ..
      "Sell now: |cff20ff20+%s Renown|r (and %s TapCoins), and you'd earn |cff20ff20+%s%%|r: |cff20ff20%s%% more money|r than today.\n" ..
      "Trade Gold earned since your last sale: |cffffffff%s|r. The next Renown takes |cffffffff%s|r more.\n\n" ..
      "Professions open as this run's Trade Gold grows: %s. Selling closes them again until you earn it back, which goes faster with more Renown.\n\n" ..
      "Selling resets this cat's Trade Gold, %s, %s, gathering skill, %s, helpers and upgrades. " ..
      "You keep crafting skills, recipes, materials, crafted gear, potions, bandages, dishes, perks, guild ranks, the garden, Pip, the medic and the sous-chef.",
      PER_CLASS, className(), TCF.BigInt(s.renown), TCF.BigInt(nowPct), TCF.BigInt(gain), TCF.BigInt(min(1000, gain * 3)), TCF.BigInt(afterPct), TCF.BigInt(more), TCF.GoldStr(s.runEarned or s.lifetime, 12), TCF.GoldStr(TCF:RenownNextNeed(), 12), table.concat(unlocks, ", "),
      FT().spotsTitle:lower(), FT().toolNoun:lower(), FT().hirePlural:lower()))
    renBtn:SetEnabled(gain >= 5)
  end


  ------------------------------------------------ (1.7.0) Renown shop: perks bought with Renown points (ProfDepth.lua)
  local perkBtns = {}
  local perkHead = Text(renView, "GameFontNormal", nil, "LEFT"); perkHead:SetPoint("TOPLEFT", 16, -266); perkHead:SetWidth(520)
  for k, p in ipairs(TCF.RENOWN_PERKS) do
    local b = Button(renView, "", 258, 22, function()
      local ok, why = TCF:BuyRenownPerk(p.key)
      if not ok and why then TCF:Notice(why, "why") end
      win:Refresh()
    end)
    b:SetPoint("TOPLEFT", 12 + ((k - 1) % 2) * 264, -284 - floor((k - 1) / 2) * 25)
    Tip(b, function(tt)
      local rank = TCF:RenownPerk(p.key)
      tt:AddLine(string.format("%s (rank %d of %d)", p.name, rank, #p.costs), 1, 0.82, 0)
      tt:AddLine(p.text, 1, 1, 1, true)
      local cost = p.costs[rank + 1]
      if cost then tt:AddLine(string.format("Next rank: %s Renown points (you have %s).", TCF.BigInt(cost), TCF.BigInt(TCF:RenownPoints())), 0.4, 1, 0.4) end
      tt:AddLine("Perks stay when you sell the business.", 0.7, 0.7, 0.7, true)
    end)
    b.perk = p
    perkBtns[k] = b
  end
  local function refreshPerks()
    perkHead:SetText(string.format("Renown shop  |cffffffff%s points|r  |cff999999(each sale gives points too; perks stay forever)|r", TCF.BigInt(TCF:RenownPoints())))
    for _, b in ipairs(perkBtns) do
      local p = b.perk
      local rank = TCF:RenownPerk(p.key)
      local cost = p.costs[rank + 1]
      if cost then b:SetText(string.format("%s %d/%d  |cffffd100%s|r", p.name, rank, #p.costs, TCF.BigInt(cost))); b:SetEnabled(TCF:RenownPoints() >= cost)
      else b:SetText(string.format("|cff20ff20%s %d/%d|r", p.name, rank, #p.costs)); b:SetEnabled(false) end
      fitText(b)
    end
  end

  ------------------------------------------------ (1.7.0) Guild: rank, specialization, daily craft, work orders
  local guildView = View()
  local gHead = Panel(guildView, 532, 54, 0.85); gHead:SetPoint("TOP", 0, -2)
  gHead.icon = gHead:CreateTexture(nil, "ARTWORK"); gHead.icon:SetSize(40, 40); gHead.icon:SetPoint("LEFT", 8, 0)
  gHead.name = Text(gHead, "GameFontNormalLarge", nil, "LEFT"); gHead.name:SetPoint("TOPLEFT", 56, -5); gHead.name:SetWidth(460)
  if gHead.name.SetWordWrap then gHead.name:SetWordWrap(false) end
  gHead.bar = Bar(gHead, 300, 14, 0.3, 0.55, 0.95); gHead.bar:SetPoint("BOTTOMLEFT", 56, 7)
  gHead.note = Text(gHead, "GameFontHighlightSmall", nil, "RIGHT"); gHead.note:SetPoint("BOTTOMRIGHT", -10, 7); gHead.note:SetWidth(150)
  Tip(gHead, function(tt)
    local craft = TCF:CraftProf()
    local g = TCF.GUILDS[craft]
    tt:AddLine(g.name, 1, 0.82, 0)
    tt:AddLine("Fill work orders to earn reputation. Ranks: Initiate, Apprentice, Journeyman, Expert, Artisan, Master and Grand Master. The legendary recipes need a high rank, and Grand Master gives the title " .. g.master .. ".", 1, 1, 1, true)
    tt:AddLine("Every point of reputation also gives a Guild Mark to spend at the Quartermaster, past Grand Master too.", 1, 0.82, 0, true)
  end)
  if TCF.UI.QuartermasterAttach then TCF.UI.QuartermasterAttach(gHead, win) end   -- (1.7.17) UI_Quartermaster.lua
  -- specialization
  local gSpec = Panel(guildView, 532, 44, 0.85); gSpec:SetPoint("TOP", 0, -60)
  gSpec.text = Text(gSpec, "GameFontHighlightSmall", nil, "LEFT"); gSpec.text:SetPoint("LEFT", 10, 0); gSpec.text:SetWidth(512)
  gSpec.btns = {}
  for k = 1, 3 do
    local b = Button(gSpec, "", 168, 24, function()
      local sp = gSpec.btns[k].spec
      if not sp then return end
      local ok, why = TCF:ChooseSpec(sp.key)
      if not ok and why then TCF:Notice(why, "why") end
      win:Refresh()
    end)
    b:SetPoint("LEFT", 8 + (k - 1) * 174, 0)
    Tip(b, function(tt)
      local sp = b.spec
      if not sp then return end
      tt:AddLine(sp.name, 1, 0.82, 0)
      tt:AddLine(sp.perk, 1, 1, 1, true)
      tt:AddLine(string.format("Daily craft: %s. Long-chase set: %s.", TCF.DAILY_MATS[sp.daily].name,
        (TCF.COSMETIC_SET_BY_KEY[sp.set] and TCF.COSMETIC_SET_BY_KEY[sp.set].name) or "coming"), 0.4, 1, 0.4, true)
      if TCF:Spec(sp.craft) then tt:AddLine(string.format("Changing costs %d TapCoins.", TCF.SPEC_SWITCH_COINS), 1, 0.5, 0.3) end
    end)
    gSpec.btns[k] = b
  end
  -- the daily craft
  local gDaily = Panel(guildView, 532, 44, 0.85); gDaily:SetPoint("TOP", 0, -108)
  gDaily.icon = gDaily:CreateTexture(nil, "ARTWORK"); gDaily.icon:SetSize(32, 32); gDaily.icon:SetPoint("LEFT", 8, 0)
  gDaily.text = Text(gDaily, "GameFontHighlightSmall", nil, "LEFT"); gDaily.text:SetPoint("LEFT", 48, 0); gDaily.text:SetWidth(370)
  gDaily.btn = Button(gDaily, "Make", 96, 24, function()
    local ok, why = TCF:DailyCraft()
    if not ok and why then TCF:Notice(why, "why") end
    win:Refresh()
  end)
  gDaily.btn:SetPoint("RIGHT", -8, 0)
  -- work orders
  local gOrdHead = Text(guildView, "GameFontNormal", nil, "LEFT"); gOrdHead:SetPoint("TOPLEFT", 14, -158); gOrdHead:SetWidth(520)
  local orderRows = {}
  for k = 1, 6 do   -- (1.7.17) a sixth row for the Quartermaster's Standing Order
    local r = Panel(guildView, 532, 38, 0.85); r:SetPoint("TOP", 0, -176 - (k - 1) * 40)
    r.icon = r:CreateTexture(nil, "ARTWORK"); r.icon:SetSize(28, 28); r.icon:SetPoint("LEFT", 6, 0)
    -- (1.9.1) an order for goods from the mine wears the pick badge, and its icon's tooltip says where they are found
    r.pick = r:CreateTexture(nil, "OVERLAY"); r.pick:SetSize(14, 14); r.pick:SetPoint("BOTTOMRIGHT", r.icon, "BOTTOMRIGHT", 3, -3)
    r.pick:SetTexture(TCF.Icon(TCF.MINE_BADGE_ICON or "INV_Pick_02")); r.pick:SetTexCoord(0.08, 0.92, 0.08, 0.92); r.pick:Hide()
    r.iconTip = CreateFrame("Frame", nil, r); r.iconTip:SetAllPoints(r.icon); r.iconTip:EnableMouse(true)
    Tip(r.iconTip, function(tt)
      local o = r.order
      if not o then return end
      if o.kind == "gear" then local it = TCF.GEAR and TCF.GEAR[o.key]; tt:AddLine(it and it.name or "?", 1, 0.82, 0); return end
      local m = TCF.MAT_BY_KEY[o.key]
      tt:AddLine(m and m.name or o.key, 1, 0.82, 0)
      if o.mine and TCF.UI.MINE and TCF.UI.MINE.GoodTip then
        tt:AddLine("The pick badge: a good from your mine, the Fargodeep Claim (the camp sign on this page).", 0.85, 0.7, 0.45, true)
        TCF.UI.MINE.GoodTip(tt, o.key, true)
      end
    end)
    r.text = Text(r, "GameFontHighlightSmall", nil, "LEFT"); r.text:SetPoint("TOPLEFT", 42, -5); r.text:SetWidth(380)
    r.reward = Text(r, "GameFontDisableSmall", nil, "LEFT"); r.reward:SetPoint("BOTTOMLEFT", 42, 5); r.reward:SetWidth(380)
    for _, fs in ipairs({ r.text, r.reward }) do if fs.SetWordWrap then fs:SetWordWrap(false) end end
    r.btn = Button(r, "Deliver", 90, 24, function()
      if not r.order then return end
      local ok, why = TCF:FillOrder(r.order.id)
      if not ok and why then TCF:Notice(why, "why") end
      win:Refresh()
    end)
    r.btn:SetPoint("RIGHT", -6, 0)
    -- (1.7.4) make it here when you can: the order's gear, or today's daily material
    r.craft = Button(r, "Craft", 60, 24, function()
      if not r.order then return end
      local ok, why = TCF:CraftForOrder(r.order.id)
      if not ok and why then TCF:Notice(why, "why") end
      win:Refresh()
    end)
    r.craft:SetPoint("RIGHT", r.btn, "LEFT", -4, 0)
    Tip(r.craft, function(tt)
      local o = r.order
      if not o then return end
      local rec = TCF:OrderRecipe(o)
      tt:AddLine("Craft for this order", 1, 0.82, 0)
      if rec == "daily" then tt:AddLine("Makes today's daily material.", 1, 1, 1, true)
      elseif rec then
        local it = TCF.GEAR and TCF.GEAR[rec.gear]
        tt:AddLine("Makes one " .. (it and it.name or "piece") .. " from your materials. A Masterwork counts too.", 1, 1, 1, true)
      end
    end)
    orderRows[k] = r
  end
  page.orderRows = orderRows   -- (1.9.1, for the tests: a mine order's pick badge)
  local gRare = Text(guildView, "GameFontHighlightSmall", nil, "LEFT"); gRare:SetPoint("TOPLEFT", 14, -380); gRare:SetWidth(520)
  -- (1.7.1) hover: where each rare find comes from
  local gRareHover = CreateFrame("Frame", nil, guildView)
  gRareHover:SetPoint("TOPLEFT", gRare, "TOPLEFT", 0, 2); gRareHover:SetSize(520, 16)
  gRareHover:EnableMouse(true)
  win.profRareLine, win.profRareHover = gRare, gRareHover   -- (1.9.2, for the tests)
  Tip(gRareHover, function(tt)
    tt:AddLine("Where rare finds come from", 1, 0.82, 0)
    tt:AddLine(TCF:RareDropText(TCF:MainProf()) or "", 1, 1, 1, true)
    -- (1.9.2) the combo's other half
    tt:AddLine(string.format("Each glint in a row also makes clicks by hand %d%% faster, up to %d%% at a combo of %d. Missing a glint ends the combo.",
      floor(TCF.GLINT_SPEED * 100 + 0.5), floor(TCF.GLINT_SPEED * TCF.GLINT_SPEED_POINTS * 100 + 0.5), TCF.GLINT_SPEED_POINTS), 0.7, 0.7, 0.7, true)
    -- (1.9.3) and what they gather
    -- (TCF.GLINT_GATHER_STEP and TCF.GLINT_GATHER_MAX: "25% more a glint, up to 3 times as much at a combo of 8")
    tt:AddLine(string.format("It also multiplies what each click by hand gathers: %d%% more a glint, up to %s times as much at a combo of %d.",
      floor(TCF.GLINT_GATHER_STEP * 100 + 0.5), multText(TCF.GLINT_GATHER_MAX), TCF.GlintGatherCapCombo()), 0.7, 0.7, 0.7, true)
  end)
  local function refreshGuild()
    local craft = TCF:CraftProf()
    local fam = TCF:MainProf()
    local g = TCF.GUILDS[craft]
    local s = TCF:ProfState()
    local rank, rname, rep, nextRep = TCF:GuildRank(craft)
    gHead.icon:SetTexture(TCF.Icon(g.icon))
    gHead.name:SetText(string.format("%s  |cffffffff%s|r", g.name, rname))
    local lo = TCF.GUILD_RANKS[rank].rep
    gHead.bar:SetMinMaxValues(0, 1); gHead.bar:SetValue(nextRep and (rep - lo) / (nextRep - lo) or 1)
    gHead.bar.text:SetText(nextRep and string.format("%s / %s reputation", TCF.Commas(rep), TCF.Commas(nextRep)) or "Grand Master")
    gHead.note:SetText(string.format("|cff999999Orders filled: %d|r", (TCF:DepthState().filled or 0)))
    -- specialization
    local skill = TCF:ProfSkill(craft)
    local mine = TCF:Spec(craft)
    local list = TCF.SPECS[craft] or {}
    if skill < TCF.SPEC_SKILL then
      gSpec.text:SetText(string.format("|cffffd100Specializations|r open at %s %d (you have %d): %s. Each has its own daily craft, perk and legendary set.",
        TCF:CraftName(craft), TCF.SPEC_SKILL, skill, (function() local t = {} for _, sp in ipairs(list) do t[#t + 1] = sp.name end return table.concat(t, ", ") end)()))
      vis(gSpec.text, true)
      for _, b in ipairs(gSpec.btns) do vis(b, false) end
    elseif not mine or win.specPick then
      vis(gSpec.text, false)
      for k, b in ipairs(gSpec.btns) do
        local sp = list[k]
        b.spec = sp
        vis(b, sp)
        if sp then b:SetText((mine and mine.key == sp.key) and ("|cff20ff20" .. sp.name .. "|r") or sp.name); fitText(b) end
      end
    else
      gSpec.text:SetText(string.format("|cffffd100%s|r  %s  |cff999999(hover a recipe to see what it needs)|r", mine.name, mine.perk))
      vis(gSpec.text, true)
      for _, b in ipairs(gSpec.btns) do vis(b, false) end
    end
    -- daily craft
    if mine then
      local dm = TCF.DAILY_MATS[mine.daily]
      gDaily.icon:SetTexture(TCF.Icon(dm.icon)); gDaily.icon:SetDesaturated(false)
      local parts = {}
      for m, n in pairs(dm.mats) do
        local have = s.mats[m] or 0
        local mat = TCF.MAT_BY_KEY[m]
        parts[#parts + 1] = string.format("%s%s/%s|r %s", have >= n and "|cff20ff20" or "|cffff5050", TCF.FormatBig(min(have, n)), n, mat and mat.name or m)
      end
      table.sort(parts)
      local wait = TCF:DailyReadyIn(craft)
      gDaily.text:SetText(string.format("|cffffd100Daily craft: %s|r  (you have %d)\n%s", dm.name, s.mats[mine.daily] or 0, table.concat(parts, ",  ")))
      if wait > 0 then gDaily.btn:SetText(TCF.FormatDuration(wait)); gDaily.btn:SetEnabled(false)
      else gDaily.btn:SetText("Make"); gDaily.btn:SetEnabled(true) end
      vis(gDaily.btn, true)
    else
      gDaily.icon:SetTexture(TCF.Icon("INV_Misc_QuestionMark")); gDaily.icon:SetDesaturated(true)
      gDaily.text:SetText("|cff999999Daily craft: choose a specialization to make a special material once a day. The legendary sets need many of them.|r")
      vis(gDaily.btn, false)
    end
    -- orders
    local orders = TCF:WorkOrders(craft)
    local wait = TCF:NextOrderIn(craft)
    gOrdHead:SetText(string.format("Work orders  |cff999999%d of %d%s|r", #orders, TCF:OrderSlots(),
      (#orders < TCF:OrderSlots() and wait > 0) and string.format(", a new one in %s", TCF.FormatDuration(wait)) or ""))
    for k, r in ipairs(orderRows) do
      local o = orders[k]
      r.order = o
      vis(r, o)
      if o then
        local icon
        if o.kind == "gear" then local it = TCF.GEAR and TCF.GEAR[o.key]; icon = it and it.icon
        else local m = TCF.MAT_BY_KEY[o.key]; icon = m and m.icon end
        r.icon:SetTexture(TCF.Icon(icon or "INV_Misc_QuestionMark"))
        vis(r.pick, o.mine)
        -- (1.7.4) delivered so far plus what you have now; part of an order can be handed in
        local got = o.got or 0
        local have = TCF:OrderHave(o)
        local reach = got + min(have, o.n - got)
        r.text:SetText(TCF:OrderText(o) .. string.format("  %s(%s/%s)|r", reach >= o.n and "|cff20ff20" or "|cffff5050", TCF.Commas(reach), TCF.Commas(o.n)))
        r.reward:SetText(string.format("%s,  +%d reputation%s  |cff777777(leaves in %s)|r", TCF.GoldStr(o.gold, 10), o.rep,
          (o.coins or 0) > 0 and string.format(",  %d TapCoins", o.coins) or "", TCF.FormatDuration(max(0, o.expires - time()))))
        r.btn:SetEnabled(have > 0 and got < o.n)
        vis(r.craft, TCF:OrderCanCraft(o))
        r.btn:SetText(reach >= o.n and "Deliver" or "Deliver part")
      end
    end
    if TCF.UI.QuartermasterGuildRefresh then TCF.UI.QuartermasterGuildRefresh(gHead, orderRows, #orders) end
    -- rare finds
    local parts = {}
    for _, rf in ipairs(TCF.RARE_FINDS[fam] or {}) do parts[#parts + 1] = string.format("%s |cffa335ee%s|r", rf.name, TCF.Commas(s.mats[rf.key] or 0)) end
    local ws = TCF:WorkshopState()
    gRare:SetText(string.format("Rare finds (clicks by hand only):  %s   |cff999999%s|r", table.concat(parts, "   "), TCF.UI.GlintComboStat(TCF:WorkshopCombo(), TCF:GlintSpeedPct(fam), ws.best or 0)))
    -- (1.9.2) the hover covers every line: the combo's speed, which the hover explains, sits at the end,
    -- most often on the second line (two lines where the game can't measure the text)
    local rh = gRare.GetStringHeight and gRare:GetStringHeight()
    gRareHover:SetHeight(max(16, (type(rh) == "number" and rh > 0 and rh or 24) + 4))
  end

  ------------------------------------------------ refresh
  local MAIN = { herbalism = { gardenView, refreshGarden, "Garden" },
    firstaid = { aidView, refreshAid, "Bandages" }, fishing = { fishView, refreshFishing, "Fishing", enterFishing },
    cooking = { cookView, refreshCooking, "Kitchen" } }
  local allViews = { locked, spotView, upgView, gardenView, gardenerView, aidView, fishView, cookView, craftView, renView, guildView }

  local refresh
  local acc = 0
  page:SetScript("OnUpdate", function(_, e)
    acc = acc + e
    if acc > 0.15 and refresh then acc = 0; refresh() end
  end)

  -- the profession to show: a family tab always means the current class's family
  local function currentProf()
    local main = TCF:MainProf()
    local sel = win.profSel
    local p = sel and TCF.PROF_BY_KEY[sel]
    if not p or p.craft or TCF.FAMILIES[sel] then sel = main end
    win.profSel = sel
    return sel
  end

  ------------------------------------------------ "How it works" guide (opens by itself the first time)
  local GUIDE_OTHER = {
    herbalism = "|cffffd100Grow|r: pick a seed and plant it in your garden plots. Herbs grow in real time, even while you're offline, and each plot can grow something different.\n\n|cffffd100Gardener|r: hire Bramble to harvest and replant for you, then train it from Apprentice to Master for faster growth, free seeds, more herbs and more rare herbs. Plots, Bramble and the garden upgrades cost a stretch of your cat's income, and they stay when you sell your business.\n\n|cffffd100Use|r: every harvest pays seconds of your cat's income. Brew herbs into potions in Crafting and drink them for buffs, cook with them, or craft herbal cosmetics (cosmetic only, no stats).",
    firstaid = "|cffffd100Make bandages|r: turn cloth into bandages. Cloth drops from enemies in Adventure and can be bought from the cloth merchant.\n\n|cffffd100Use|r: in Adventure your cat uses its best bandage when it gets hurt. Crafting has First Aid cosmetics (cosmetic only, no stats).",
    fishing = "|cffffd100Auto fishing|r: your cat catches a fish every minute by itself, on any tab and while you're away. Hire Pip the Fishing Buddy to fish beside it on his own line, and upgrade him with Trade Gold and fish. He keeps his level when you sell your business.\n\n" ..
      "|cffffd100Fish by hand|r: click Cast, then Reel in as the bobber splashes. Every catch pays seconds of your income, far more than auto fishing. A quick reel (the gold ring) is Perfect: more pay, more skill and better rare odds. Catches in a row build a streak, and now and then a big one bites: click Reel in 3 times. Deviate Fish, Winter Squid, Old Ironjaw and Old Crafty only come by hand.\n\n" ..
      "|cffffd100Riggle's Fishing Contest|r: once a day, reel in Speckled Tastyfish by hand for TapCoins and Prize Tickets.\n\n" ..
      "|cffffd100Use|r: fish go into Cooking and companion treats, and rare catches unlock fishing cosmetics in Crafting (cosmetic only, no stats).",
    cooking = "|cffffd100Cook|r: combine ingredients (meat, fish, herbs, spices) to discover recipes. Dishes give your cat a Well Fed buff, such as more Adventure damage or more cat XP.\n\n|cffffd100Use|r: eat dishes for buffs, or craft chef cosmetics in Crafting (cosmetic only, no stats).",
  }
  local guide = CreateFrame("Frame", nil, page, U.BT)
  guide:SetPoint("TOPLEFT", 10, -74); guide:SetPoint("BOTTOMRIGHT", -10, 10)
  if guide.SetFrameLevel and page.GetFrameLevel and page:GetFrameLevel() then guide:SetFrameLevel(page:GetFrameLevel() + 30) end
  if guide.SetBackdrop then guide:SetBackdrop(U.BACKDROP_DIALOG) end
  guide:EnableMouse(true)
  guide.title = Text(guide, "GameFontNormalLarge", nil, "LEFT"); guide.title:SetPoint("TOPLEFT", 22, -20)
  guide.body = Text(guide, "GameFontHighlight", nil, "LEFT"); guide.body:SetPoint("TOPLEFT", 22, -48); guide.body:SetWidth(490)
  -- (1.7.1) rare drops: a smaller block under the text
  guide.rare = Text(guide, "GameFontHighlightSmall", nil, "LEFT"); guide.rare:SetPoint("TOPLEFT", guide.body, "BOTTOMLEFT", 0, -10); guide.rare:SetWidth(490)
  if guide.body.SetSpacing then guide.body:SetSpacing(3) end
  if guide.body.SetJustifyV then guide.body:SetJustifyV("TOP") end
  local gotIt = Button(guide, "Got it", 100, 24, function() guide:Hide() end); gotIt:SetPoint("TOPRIGHT", -18, -16)
  guide:Hide()
  guide.estRoom = 494 - 74 - 10   -- (the page's height under its header: fitGuide's room where the frame can't say)
  win.profGuide = guide
  -- (1.7.1) where this profession's rare drops come from (Workshop.lua TCF:RareDropText)
  local function rareSection(prof)
    local t = TCF.RareDropText and TCF:RareDropText(prof)
    return t and ("|cffffd100Rare drops|r: " .. t) or ""
  end
  local function showGuide(prof)
    guide.prof = prof
    local fam = TCF.FAMILIES[prof]
    local p = TCF.PROF_BY_KEY[prof]
    if fam then
      guide.title:SetText("How " .. fam.tab .. " works")
      guide.body:SetText(string.format(
        "|cffffd100Gather|r: buy %s, then hire %s so they keep working on their own, even while you're offline. Click a %s (or its bar) to %s one cycle. Every cycle earns Trade Gold and %s.\n\n" ..
        "%s\n\n" ..
        "|cffffd100Craft|r: open %s to turn your %s into |cff20ff20real gear with stats|r for this class (it goes to your Gear tab) or |cffcc88ffcosmetics|r for your cat's look only (they go to Appearance). Crafting raises your skill and unlocks recipes up to 300.\n\n" ..
        "|cffffd100Grow|r: spend Trade Gold on Upgrades. As this cat earns Trade Gold it unlocks Herbalism, First Aid, Fishing and Cooking. When your business is big, sell it for Renown: each point adds 2%% Trade Gold and goods. Selling starts a new run: the professions close until this run's Trade Gold reaches them again.",
        fam.spotNounPlural, fam.hirePlural:lower(), fam.spotNoun, fam.verb:lower(), fam.matNoun,
        guideByHand(prof), fam.craftName, fam.matNoun))
      guide.rare:SetText(rareSection(prof))
    else
      guide.title:SetText("How " .. (p and p.name or "this profession") .. " works")
      local text = GUIDE_OTHER[prof] or ""
      if prof == "herbalism" then text = text:gsub("\n\n", "\n\n" .. gardenByHand():gsub("%%", "%%%%") .. "\n\n", 1) end
      guide.body:SetText(text .. "\n\n|cff999999Each class has its own Trade Gold and professions.|r")
      guide.rare:SetText(rareSection(prof))
    end
    guide:Show()
    fitGuide(guide)
  end

  ------------------------------------------------ (1.7.0) the Profession Bag (Bag.lua): every material, by tab
  local bagFrame = CreateFrame("Frame", nil, page, U.BT)
  bagFrame:SetPoint("TOPLEFT", 10, -74); bagFrame:SetPoint("BOTTOMRIGHT", -10, 10)
  if bagFrame.SetFrameLevel and page.GetFrameLevel and page:GetFrameLevel() then bagFrame:SetFrameLevel(page:GetFrameLevel() + 25) end
  if bagFrame.SetBackdrop then bagFrame:SetBackdrop(U.BACKDROP_DIALOG) end
  bagFrame.bg = bagFrame:CreateTexture(nil, "BACKGROUND"); bagFrame.bg:SetPoint("TOPLEFT", 6, -6); bagFrame.bg:SetPoint("BOTTOMRIGHT", -6, 6)
  bagFrame.bg:SetColorTexture(0.06, 0.05, 0.09, 0.98)
  bagFrame:EnableMouse(true)
  bagFrame:Hide()
  bagFrame.title = Text(bagFrame, "GameFontNormalLarge", nil, "LEFT"); bagFrame.title:SetPoint("TOPLEFT", 20, -16); bagFrame.title:SetWidth(330)
  bagFrame.sub = Text(bagFrame, "GameFontHighlightSmall", nil, "LEFT"); bagFrame.sub:SetPoint("TOPLEFT", 20, -40); bagFrame.sub:SetWidth(500)
  local bagClose = Button(bagFrame, "Close", 70, 22, function() bagFrame:Hide() end); bagClose:SetPoint("TOPRIGHT", -14, -14)
  local bagUp = Button(bagFrame, "", 200, 22, function()
    local ok, why = TCF:BuyMatBag()
    if not ok and why then TCF:Notice(why, "why") end
    win:Refresh()
  end)
  bagUp:SetPoint("RIGHT", bagClose, "LEFT", -6, 0)
  Tip(bagUp, function(tt)
    local nxt = TCF.MAT_BAGS[TCF:MatBagLevel() + 1]
    if not nxt then tt:AddLine("The biggest bag", 1, 0.82, 0); return end
    tt:AddLine(nxt.name, 1, 0.82, 0)
    tt:AddLine(string.format("Stacks hold %s. Costs %s TapCoins (for all your cats).", nxt.cap == math.huge and "any amount" or TCF.Commas(nxt.cap), TCF.Commas(nxt.coins)), 1, 1, 1, true)
  end)
  win.bagTab = win.bagTab or "gathered"
  local bagTabs = {}
  for k, tb in ipairs(TCF.BAG_TABS) do
    -- (1.9.0) seven tabs with the Mine one: 72 wide, 74 apart
    local b = Button(bagFrame, tb.name, 72, 20, function() win.bagTab = tb.key; win.bagScroll = 0; win:Refresh() end)
    b:SetPoint("TOPLEFT", 16 + (k - 1) * 74, -66)
    b.key = tb.key
    bagTabs[k] = b
  end
  local BAG_COLS, BAG_ROWS = 10, 5
  local cells = {}
  for k = 1, BAG_COLS * BAG_ROWS do
    local c = IconButton(bagFrame, 40)
    c:SetPoint("TOPLEFT", 22 + ((k - 1) % BAG_COLS) * 50, -96 - floor((k - 1) / BAG_COLS) * 50)
    if c.RegisterForClicks then c:RegisterForClicks("LeftButtonUp", "RightButtonUp") end
    c:SetScript("OnClick", function()
      if c.key and IsShiftKeyDown and IsShiftKeyDown() then TCF:SellMatStack(c.key); win:Refresh() end
    end)
    Tip(c, function(tt)
      local key = c.key
      if not key then return end
      local m = TCF.MAT_BY_KEY[key]
      local s = TCF:ProfState()
      local n = floor(s.mats[key] or 0)
      tt:AddLine(m and m.name or key, 1, 0.82, 0)
      local cap = TCF:MatCapFor(key)
      tt:AddLine(string.format("%s%s", TCF.Commas(n), cap == math.huge and "" or (" / " .. TCF.Commas(cap))), 1, 1, 1)
      local src = TCF.MatSource and TCF:MatSource(key)
      if src then tt:AddLine(src, 0.6, 0.8, 1, true) end
      local uses = TCF:MatUses(key)
      if #uses == 0 then tt:AddLine("Not used by anything yet: sell it if you like.", 0.7, 0.7, 0.7, true)
      else
        local shown = {}
        for i = 1, min(5, #uses) do shown[i] = uses[i] end
        tt:AddLine("Used in: " .. table.concat(shown, ", ") .. (#uses > 5 and string.format(" and %d more", #uses - 5) or ""), 0.4, 1, 0.4, true)
      end
      -- (1.9.1) a fish sells for a share of its reel-in pay, which grows with your income (Fishing.lua)
      if m and m.prof == "fishing" and TCF.FISH_PAY[key] then
        tt:AddLine(string.format("Sells for about %s each, a share of what it pays when you reel it in (that grows with your income). Shift-click to sell the whole stack.",
          TCF.GoldStr(TCF:MatSaleValue(key, 1) * TCF:FishGoldMult())), 0.8, 0.8, 0.8, true)
      elseif m and m.prof == "herbalism" and TCF.ProfGoldMult then
        -- (1.9.2) herbs (and the potions and dyes made from them) are priced when they are picked (Herbalism.lua)
        tt:AddLine(string.format("Sells for about %s each. Herbs are priced when they are picked, so the price grows with your income. Shift-click to sell the whole stack.",
          TCF.GoldStr(TCF:MatSaleValue(key, 1) * TCF:ProfGoldMult())), 0.8, 0.8, 0.8, true)
      elseif (m and m.value or 0) > 0 then tt:AddLine(string.format("Sells for %s each. Shift-click to sell the whole stack.", TCF.GoldStr(m.value)), 0.8, 0.8, 0.8, true) end
    end)
    cells[k] = c
  end
  local bagPage = Text(bagFrame, "GameFontHighlightSmall", nil, "CENTER"); bagPage:SetPoint("BOTTOM", 0, 44)
  local bagPrev = Button(bagFrame, "<", 26, 20, function() win.bagScroll = max(0, (win.bagScroll or 0) - 1); win:Refresh() end)
  bagPrev:SetPoint("RIGHT", bagPage, "LEFT", -8, 0)
  local bagNext = Button(bagFrame, ">", 26, 20, function() win.bagScroll = (win.bagScroll or 0) + 1; win:Refresh() end)
  bagNext:SetPoint("LEFT", bagPage, "RIGHT", 8, 0)
  local bagNote = Text(bagFrame, "GameFontDisableSmall", nil, "LEFT"); bagNote:SetPoint("BOTTOMLEFT", 20, 18); bagNote:SetWidth(500)
  -- (1.9.0) the Mine section: its own rows, grouped, with Send to cat (UI_MineBag.lua)
  if TCF.UI.MineBagBuild then TCF.UI.MineBagBuild(bagFrame, win) end
  local function refreshBag()
    if not bagFrame:IsShown() then return end
    local s = TCF:ProfState()
    local bag = TCF:MatBag()
    bagFrame.title:SetText(string.format("%s's bag  |cffffffff%s|r", className(), bag.name))
    bagFrame.sub:SetText(string.format("Every kind of material always fits. Stacks hold %s; more than that is sold for Trade Gold right away.",
      bag.cap == math.huge and "any amount" or TCF.Commas(bag.cap)))
    local nxt = TCF.MAT_BAGS[TCF:MatBagLevel() + 1]
    if nxt then bagUp:SetText(string.format("%s  %s", nxt.name, TCF.Commas(nxt.coins))); bagUp:SetEnabled((TCF.db.coins or 0) >= nxt.coins)
    else bagUp:SetText("|cff20ff20Biggest bag|r"); bagUp:SetEnabled(false) end
    fitText(bagUp)
    for _, b in ipairs(bagTabs) do if b.key == win.bagTab then b:LockHighlight() else b:UnlockHighlight() end; fitText(b) end
    local list = TCF:BagList(win.bagTab)
    local per = BAG_COLS * BAG_ROWS
    local pages = math.max(1, math.ceil(#list / per))
    win.bagScroll = min(max(0, win.bagScroll or 0), pages - 1)
    for k, c in ipairs(cells) do
      local key = list[win.bagScroll * per + k]
      c.key = key
      vis(c, key)
      if key then
        local m = TCF.MAT_BY_KEY[key]
        c.tex:SetTexture(TCF.Icon(m and m.icon or "INV_Misc_QuestionMark"))
        -- short counts that fit under a 40px icon: 950, 12K, 3.4M
        local n = floor(s.mats[key] or 0)
        c.count:SetText(n < 1000 and tostring(n) or (n < 1e6 and (floor(n / 1000) .. "K") or (n < 1e9 and string.format("%.1fM", n / 1e6) or TCF.FormatBig(n))))
      end
    end
    vis(bagPage, pages > 1); vis(bagPrev, pages > 1); vis(bagNext, pages > 1)
    bagPage:SetText(string.format("%d / %d", win.bagScroll + 1, pages))
    if #list == 0 then bagNote:SetText("Nothing here yet.")
    else
      bagNote:SetText(string.format("Hover a material to see what it's for. Shift-click sells a stack.%s",
        (s.bagSold or 0) > 0 and string.format("  Extra sold so far: %s.", TCF.GoldStr(s.bagSold)) or ""))
    end
    if TCF.UI.MineBagRefresh then TCF.UI.MineBagRefresh(bagFrame, win, cells, bagPage, bagPrev, bagNext, bagNote) end
  end
  win.profBag = bagFrame

  -- a small Help button right after the profession's name (the header has no room for more)
  local helpBtn = Button(page, "Help", 54, 20, function() showGuide(win.profSel or TCF:MainProf()) end)
  helpBtn:SetPoint("LEFT", profName, "RIGHT", 8, 0)
  local bagBtn = Button(page, "Bag", 48, 20, function() bagFrame:SetShown(not bagFrame:IsShown()); TCF:PlaySound("click"); win:Refresh() end)
  bagBtn:SetPoint("LEFT", helpBtn, "RIGHT", 4, 0)
  Tip(bagBtn, function(tt)
    tt:AddLine("Profession Bag", 1, 0.82, 0)
    tt:AddLine("Every material this cat has, what it's for, and selling leftovers. Bigger bags (TapCoins) hold bigger stacks.", 1, 1, 1, true)
  end)
  Tip(helpBtn, function(tt)
    tt:AddLine("How it works", 1, 0.82, 0)
    -- the By hand part is only in the gathering and Herbalism guides
    local prof = win.profSel or TCF:MainProf()
    local fam = TCF.FAMILIES[prof]
    if fam or prof == "herbalism" then
      tt:AddLine("What this profession does, how it gets you gear and cosmetics, and what working it by hand gives.", 1, 1, 1, true)
      tt:AddLine(string.format("Hold Shift while pointing at a %s to see its details.", fam and fam.spotNoun or "plot"), 0.7, 0.7, 0.7, true)
    else
      tt:AddLine("What this profession does and how it gets you gear and cosmetics.", 1, 1, 1, true)
    end
  end)
  TCF.ShowProfessionGuide = function(_, prof) showGuide(prof or win.profSel or TCF:MainProf()) end
  -- (1.7.17) the Tycoon's Monument button and panel (UI_Monument.lua; no new locals here)
  if TCF.UI.MonumentHeader then TCF.UI.MonumentHeader(page, win, bagBtn) end
  -- (1.9.0) the Fargodeep Claim's sign after it (UI_MinePanel.lua)
  page.goldText, page.profName, page.helpBtn = goldText, profName, helpBtn
  if TCF.UI.MineHeader then TCF.UI.MineHeader(page, win, page.monumentBtn or bagBtn) end

  local shownKey
  refresh = function()
    refreshBag()
    local s = TCF:ProfState()
    local prof = currentProf()
    local fam = TCF.FAMILIES[prof]
    local p = TCF.PROF_BY_KEY[prof]
    local list = TCF:ProfList()
    for i, b in ipairs(ptabs) do
      local bp = list[i]
      if b.prof ~= bp then b.prof = bp; if bp then b.tex:SetTexture(TCF.Icon(bp.icon)) end end
      vis(b, bp)
      if bp then vis(b.sel, bp.key == prof); b.tex:SetDesaturated(not TCF:ProfUnlocked(bp.key)) end
    end
    -- the second view button: Upgrades for the main profession, Gardener for Herbalism (1.6.7)
    local hasSecond = fam or prof == "herbalism"
    if win.profView == "upg" and not hasSecond then win.profView = "main" end
    if win.profView == "guild" and not fam then win.profView = "main" end
    local view = win.profView
    local unlocked = TCF:ProfUnlocked(prof)
    -- the first time each profession is opened, its guide explains it (remembered per account)
    TCF.db.profGuides = TCF.db.profGuides or {}
    local gkey = fam and "family" or prof
    if unlocked and not TCF.db.profGuides[gkey] then TCF.db.profGuides[gkey] = true; showGuide(prof)
    elseif guide:IsShown() and guide.prof ~= prof then guide:Hide() end
    -- header
    profName:SetText(p.name)
    local skillKey = (fam and (view == "craft" or view == "guild")) and fam.craft or prof
    local skillProf = TCF.PROF_BY_KEY[skillKey] or p
    local skillName = skillProf.skillName or skillProf.name   -- "Cloth Scavenging", not a second "Tailoring"
    local skill = TCF:ProfSkill(skillKey)
    skillBar:SetMinMaxValues(0, 300); skillBar:SetValue(skill); skillBar.text:SetText(skillName .. " " .. skill .. " / 300")
    goldText:SetText(TCF.GoldStr(s.gold, 16))
    renownText:SetText(string.format("%s: Renown %s (+%s%%)", className(), TCF.BigInt(s.renown), TCF.BigInt(s.renown * 2)))
    buyMode:SetText(s.buy == "max" and "Buy Max" or ("Buy x" .. s.buy))
    if page.monumentRefresh then page.monumentRefresh() end
    if page.mineRefresh then page.mineRefresh() end
    vis(buyMode, fam and view == "main" and unlocked)
    vbtns[1]:SetText(fam and (fam.spotsTab or fam.spotsTitle) or MAIN[prof][3])   -- (1.9.2) a short label where the title is too long
    vbtns[3]:SetText(fam and fam.craftName or "Crafting")
    vbtns[2]:SetText(fam and "Upgrades" or "Gardener")
    vis(vbtns[2], hasSecond)
    vis(vbtns[4], fam)
    for _, b in ipairs(vbtns) do fitText(b) end
    for _, b in ipairs(vbtns) do if b.key == view then b:LockHighlight() else b:UnlockHighlight() end end

    -- which view, and change visibility only when it changes
    local target, enter
    if not unlocked and view ~= "renown" then target = locked
    elseif view == "main" then
      if fam then target, enter = spotView, function() enterSpots(prof) end
      else target, enter = MAIN[prof][1], MAIN[prof][4] end
    elseif view == "upg" then target = fam and upgView or gardenerView
    elseif view == "guild" then target = guildView
    elseif view == "craft" then target, enter = craftView, function() enterCraft(fam and fam.craft or prof) end
    else target = renView end
    local key = prof .. ":" .. view .. ":" .. (unlocked and "1" or "0")
    if key ~= shownKey then
      shownKey = key
      for _, v in ipairs(allViews) do if v ~= target then vis(v, false) end end
      vis(target, true)
      if enter then enter() end
    end

    if target == locked then
      local have, need = TCF:ProfUnlockProgress(prof)
      lockText:SetText(string.format("%s opens when your %s cat has earned |cffffd100%s|r Trade Gold since its last sale.\n\nThis run: %s (%d%%)\n\n" ..
        "Every bit of Trade Gold your professions earn counts. Selling your business for Renown closes it again until you earn it back, but each sale's Renown makes the gold come faster, so you get back sooner and can reach further.\n\n|cffaaaaaa%s|r",
        p.name, className(), TCF.GoldStr(need), TCF.GoldStr(have), min(99, floor(100 * have / max(1, need))), PER_CLASS))
    elseif target == spotView then refreshSpots(prof)
    elseif target == upgView then refreshUpgrades(prof)
    elseif target == gardenerView then refreshGardener()
    elseif target == craftView then refreshCraft(fam and fam.craft or prof)
    elseif target == renView then refreshRenown(); refreshPerks(); if TCF.HallRefreshButton then TCF:HallRefreshButton() end
    elseif target == guildView then refreshGuild()
    else MAIN[prof][2]() end
  end
  return TCF.UI.GuardedRefresh(refresh)
end

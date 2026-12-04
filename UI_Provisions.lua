-- TapCatForever: the supply crate picker and the field haul lines on the Expeditions tab (both the
-- Solo and the Party view). The rules are in Provisions.lua.
local ADDON, TCF = ...
local floor = math.floor

local function icon(p) return TCF.Icon(p.icon, p.fallback) end
local function inline(path, size) return "|T" .. path .. ":" .. (size or 14) .. ":" .. (size or 14) .. "|t" end

-- "20 bandages (Silk Bandage or better) and 5 dishes"
local function needsText(kind, dur, rec)
  local parts = {}
  for _, n in ipairs(TCF.ProvisionNeeds(kind, dur)) do parts[#parts + 1] = TCF.ProvisionGoodsName(n[1], n[2], rec) end
  if #parts <= 1 then return parts[1] or "" end
  return table.concat(parts, ", ", 1, #parts - 1) .. " and " .. parts[#parts]
end
TCF.ProvisionNeedsText = needsText

-- "Dark Iron Ore, Thick Leather or Runecloth"
local function matNames(keys)
  local names = {}
  for _, k in ipairs(keys) do
    local m = TCF.MAT_BY_KEY[k]
    if m then names[#names + 1] = inline(TCF.Icon(m.icon)) .. " " .. m.name end
  end
  if #names <= 1 then return names[1] or "" end
  return table.concat(names, ", ", 1, #names - 1) .. " or " .. names[#names]
end

-- the field haul lines for a place (cats: only their families; nil or empty: every family)
function TCF.UI.FieldHaulTip(tt, place, cats)
  local keys = TCF.FieldHaulMats(place, cats)
  if #keys == 0 then return end
  tt:AddLine("Field haul on success: " .. matNames(keys) .. ".", 0.55, 0.85, 1, true)
  tt:AddLine("Each cat brings home materials of its own gathering profession (ore, leather or cloth), more for longer trips, and sometimes a rare find. They go into that cat's Profession Bag.", 0.7, 0.7, 0.7, true)
end

-- the crate lines for one trip: what it takes and whether these cats can pack it
-- (chance: the trip's odds without it, for a solo Field Kit; nil for party trips)
function TCF.UI.ProvisionTripTip(tt, kind, members, dur, rec, chance)
  local p = kind and TCF.PROVISION_BY_KEY[kind]
  if not p then return end
  tt:AddLine(string.format("%s %s takes %s.", inline(icon(p)), p.name, needsText(kind, dur, rec)), 1, 0.82, 0, true)
  if not members or #members == 0 then return end
  local why = TCF:ProvisionUseless(kind, members, dur, chance)
  if why then tt:AddLine(why .. " Your cats go without it on this trip.", 1, 0.5, 0.3, true); return end
  local plan, missing = TCF:ProvisionPlan(kind, members, dur, rec)
  if not plan then tt:AddLine(missing, 1, 0.4, 0.4, true); return end
  tt:AddLine("Your cats have everything for it.", 0.3, 1, 0.3, true)
  if kind == "kit" and chance then
    tt:AddLine(string.format("With it: %d%% chance of success instead of %d%% (the * next to the chance).",
      floor(TCF.ProvisionKitChance(chance) * 100 + 0.5), floor(chance * 100 + 0.5)), 0.3, 1, 0.3, true)
  end
end

-- a row of three crate buttons with a label: click one to pack it on every trip you send, click it
-- again to send no supplies. mode: "solo" or "party". ctx(): members, dur, rec of the trip in view
-- (dur and rec may be nil on the Solo view, where the trip is picked by its Send button).
function TCF.UI.ProvisionPicker(page, win, mode, ctx)
  local U = TCF.UI
  local f = CreateFrame("Frame", nil, page)
  f:SetSize(124, 20)
  local label = U.Text(f, "GameFontNormalSmall", "Supplies:", "LEFT"); label:SetPoint("LEFT", 0, 0)
  f.label = label
  f.btns = {}
  for i, p in ipairs(TCF.PROVISIONS) do
    local b = CreateFrame("Button", nil, f)
    b:SetSize(20, 20); b:SetPoint("LEFT", 54 + (i - 1) * 24, 0)
    b.tex = b:CreateTexture(nil, "ARTWORK"); b.tex:SetAllPoints(); b.tex:SetTexture(icon(p))
    b.sel = b:CreateTexture(nil, "OVERLAY"); b.sel:SetPoint("TOPLEFT", -4, 4); b.sel:SetPoint("BOTTOMRIGHT", 4, -4)
    b.sel:SetTexture("Interface\\Buttons\\CheckButtonHilight"); b.sel:SetBlendMode("ADD")
    b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    b.kind = p.key
    b:SetScript("OnClick", function()
      TCF:SetProvisionPick(mode, TCF:ProvisionPick(mode) ~= p.key and p.key or nil)
      TCF:PlaySound("click")
      if win and win.Refresh then win:Refresh() end
    end)
    U.Tip(b, function(tt)
      tt:AddLine(p.name, 1, 0.82, 0)
      tt:AddLine(TCF.ProvisionEffect(p.key, mode), 1, 1, 1, true)
      local members, dur, rec = ctx()
      if dur then
        TCF.UI.ProvisionTripTip(tt, p.key, members, dur, rec)
      else
        tt:AddLine(string.format("On a 2 hour trip it takes %s. Longer trips take more, shorter ones less. Bandages must be of the trip's tier or better.",
          (needsText(p.key, 7200, nil):gsub(" %b()", ""))), 0.8, 0.8, 0.8, true)
      end
      if mode == "party" then
        tt:AddLine("The goods come from the bags of the cats that go. They are packed when your invite or answer goes out, go back into the bags if the party doesn't set out, and are used up once it does.", 0.7, 0.7, 0.7, true)
      else
        tt:AddLine("The goods come from the bags of the cats that go, and are used up when the party sets out, even if you call them back early.", 0.7, 0.7, 0.7, true)
      end
      if TCF:ProvisionPick(mode) == p.key then
        tt:AddLine("Packed for every trip you send, except one it can't help. Click again to send no supplies.", 0.3, 1, 0.3, true)
      else
        tt:AddLine(mode == "party" and "Click to pack it for the next party expedition you start or join."
          or "Click to pack it for the next trip you send. You see on each trip's tooltip what it takes.", 0.3, 1, 0.3, true)
      end
    end)
    f.btns[i] = b
  end
  function f:Refresh()
    local pick = TCF:ProvisionPick(mode)
    local members, dur, rec = ctx()
    for _, b in ipairs(self.btns) do
      b.sel:SetShown(pick == b.kind)
      -- dimmed when the cats in view couldn't pack it for this trip
      local can = true
      if dur and members and #members > 0 then
        can = TCF:ProvisionUseless(b.kind, members, dur) == nil and TCF:ProvisionPlan(b.kind, members, dur, rec) ~= nil
      end
      b.tex:SetDesaturated(not can)
      b.tex:SetAlpha(can and 1 or 0.6)
    end
  end
  return f
end

-- a small crate icon for a trip under way (hidden without a crate)
function TCF.UI.ProvisionBadge(parent)
  local b = CreateFrame("Button", nil, parent)
  b:SetSize(16, 16)
  b.tex = b:CreateTexture(nil, "ARTWORK"); b.tex:SetAllPoints()
  TCF.UI.Tip(b, function(tt)
    local p = b.kind and TCF.PROVISION_BY_KEY[b.kind]
    if not p then return end
    tt:AddLine(p.name, 1, 0.82, 0)
    tt:AddLine("Packed for this trip: " .. TCF.ProvisionEffect(b.kind, "solo"), 1, 1, 1, true)
  end)
  function b:Set(kind)
    local p = kind and TCF.PROVISION_BY_KEY[kind]
    self.kind = p and kind or nil
    if p then self.tex:SetTexture(icon(p)) end
    self:SetShown(p ~= nil)
  end
  b:Hide()
  return b
end

-- an invisible frame over a text that shows a place's field haul (the Party view's place name)
function TCF.UI.FieldHaulHover(parent, region, getPlace, getCats)
  local f = CreateFrame("Frame", nil, parent)
  f:SetPoint("TOPLEFT", region, "TOPLEFT", 0, 2); f:SetPoint("BOTTOMRIGHT", region, "BOTTOMRIGHT", 0, -2)
  if f.EnableMouse then f:EnableMouse(true) end
  TCF.UI.Tip(f, function(tt)
    local place = getPlace()
    local p = place and TCF.GroupExpPlace(place)
    tt:AddLine(p and p.name or "Field haul", 1, 0.82, 0)
    TCF.UI.FieldHaulTip(tt, place, getCats and getCats())
  end)
  return f
end

---------------------------------------------------------------- test boosts (TestTools.lua, loaded by now)
if TCF.RegisterTestBoost then
  -- every cat with a trade: 50 of each bandage, dish and potion, 5 of each rare find and daily material
  TCF.RegisterTestBoost("Expeditions", "provgoods", "Crate goods for every cat", function(self)
    local keys = {}
    for _, b in ipairs(TCF.BANDAGES or {}) do keys[b[1]] = 50 end
    for _, r in ipairs(TCF.COOK_RECIPES or {}) do keys[r[1]] = 50 end
    for _, p in ipairs(TCF.POTIONS or {}) do keys[p[1]] = 50 end
    for k in pairs(TCF.RARE_FIND_BY_KEY or {}) do keys[k] = 5 end
    for k in pairs(TCF.DAILY_MATS or {}) do keys[k] = 5 end
    local n = 0
    for _, cl in ipairs(TCF.CLASSES) do
      local cd = self.db.classData and self.db.classData[cl.key]
      if type(cd) == "table" then
        local s = self:ProfState(cl.key)
        for k, v in pairs(keys) do if TCF.MAT_BY_KEY[k] then s.mats[k] = (s.mats[k] or 0) + v end end
        n = n + 1
      end
    end
    return n > 0
  end, { all = true })
  -- every trip under way is home now, solo and party (the party one on this client only)
  TCF.RegisterTestBoost("Expeditions", "exphome", "Expeditions home now", function(self)
    local st = self.db.expeditions
    if type(st) ~= "table" then return false end
    local t, n = time(), 0
    for _, ex in ipairs(st.active or {}) do
      if ex.finish > t then ex.finish = t; ex.start = math.min(ex.start or t, t); n = n + 1 end
    end
    local g = st.group
    if g and g.finish then
      local now = TCF.GX and TCF.GX.ServerNow and TCF.GX.ServerNow() or t
      if g.finish > now then g.finish = now; n = n + 1 end
    end
    return n > 0
  end)
end

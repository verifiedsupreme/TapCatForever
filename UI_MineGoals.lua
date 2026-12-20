-- TapCatForever: the mine's goals on screen (1.9.1, the mine redesign M5; MineGoals.lua holds the rules). This file draws:
--   the goal card   at the top of the side panel, always on, in place of the 1.9.0 camp picture and NEXT: the goal (First
--                   steps for a new mine, then the next build or pick), its steps down to the ore with where each good is
--                   found and how far along it is, and Show me, All goals and the goal's own button (Build, Hand in, Go up)
--   Show me         marks the way to the chosen step: dots from the cat to the nearest ore of its kind the cat has seen, the
--                   burrow's chest, the top of the layer a good is found in, Gilly up top, or a glow on the button to press.
--                   It never moves the cat. A good made at the camp opens the Make list on For my goal instead.
--   All goals       a card over the playfield: the goal with every step (the goods that make its goods too) and the road of
--                   every goal, done, now and ahead. In the compact layout the HUD's goal line opens it.
--   How it works    one page over the playfield: dig, collect, make, Gilly, light, your other professions, your camp,
--                   diggers. It opens by itself once, on the first visit (sv.tips.how), and from the bar below at any time.
--   goods' tooltips UM.GoodTip: where a good is found, the professions that use it, what it is for and its price
-- Everything is made once and reused. The goal card is set only when the side panel is (a change it reads); Show me places
-- its dots each frame only while it is on, and makes no garbage.
local ADDON, TCF = ...
local floor, min, max, abs, sin, ceil, sqrt = math.floor, math.min, math.max, math.abs, math.sin, math.ceil, math.sqrt

local UM = TCF.UI.MINE
local MK = TCF.UI.MK
local MN = TCF.MINE
local ART = UM.ART
local CELL = 40

local function setText(fs, t)
  t = t or ""
  if fs:GetText() ~= t then fs:SetText(t) end
end
local function setShown(f, on)
  if on then f:Show() else f:Hide() end
end
local function bag() return TCF:ProfState().mats end
local function small(fs, size)
  if fs.SetFont then fs:SetFont(STANDARD_TEXT_FONT or "Fonts\\FRIZQT__.TTF", size, "") end
end
local function oneLine(fs) if fs.SetWordWrap then fs:SetWordWrap(false) end end
local function tc(t, q) t:SetTexCoord(q[1], q[2], q[3], q[4]) end
local function smallButton(b)
  if b.SetNormalFontObject then
    b:SetNormalFontObject("GameFontNormalSmall"); b:SetHighlightFontObject("GameFontHighlightSmall")
    if b.SetDisabledFontObject then b:SetDisabledFontObject("GameFontDisableSmall") end
  end
end
-- a thin frame of four lines round a frame (the goal card, a glow, the Show me ring)
local function edges(f, r, g, b, a, w, layer)
  local t = {}
  for i = 1, 4 do
    local e = f:CreateTexture(nil, layer or "BORDER")
    e:SetColorTexture(r, g, b, a)
    t[i] = e
  end
  w = w or 1
  t[1]:SetPoint("TOPLEFT"); t[1]:SetPoint("TOPRIGHT"); t[1]:SetHeight(w)
  t[2]:SetPoint("BOTTOMLEFT"); t[2]:SetPoint("BOTTOMRIGHT"); t[2]:SetHeight(w)
  t[3]:SetPoint("TOPLEFT"); t[3]:SetPoint("BOTTOMLEFT"); t[3]:SetWidth(w)
  t[4]:SetPoint("TOPRIGHT"); t[4]:SetPoint("BOTTOMRIGHT"); t[4]:SetWidth(w)
  return t
end
local function edgeAlpha(t, a) for i = 1, 4 do t[i]:SetAlpha(a) end end

UM.GOAL_W, UM.GOAL_H = 206, 210
UM.GOAL_ROWS, UM.GOAL_ROW_H = 6, 24
UM.GOAL_TEXT_W = 120      -- a step's line (the small font) beside the usual count (62 px, right-aligned: they never meet);
                          -- UM.RefreshGoal gives it the room its count leaves
UM.GOAL_WHERE_W = 182     -- a step's where line (8 px)
UM.GOAL_SUB_W = 160       -- the line under the goal's name (9 px), right of the picture (168 px, a little kept spare)

---------------------------------------------------------------- the goal card (side panel)
local function goalRow(f, i)
  local U = TCF.UI
  local r = CreateFrame("Button", nil, f)
  -- (1.9.1 review) the row's full height, its where line a px higher: the selected step's frame cut through that line
  r:SetSize(196, UM.GOAL_ROW_H)
  r:SetPoint("TOPLEFT", 5, -42 - (i - 1) * UM.GOAL_ROW_H)
  r.hl = r:CreateTexture(nil, "BACKGROUND"); r.hl:SetAllPoints(); r.hl:SetColorTexture(1, 0.82, 0.3, 0.13); r.hl:Hide()
  r.hlEdge = edges(r, 1, 0.82, 0.3, 0.7, 1, "BORDER")
  r.box = r:CreateTexture(nil, "ARTWORK"); r.box:SetSize(9, 9); r.box:SetPoint("TOPLEFT", 2, -2); r.box:SetColorTexture(0.85, 0.7, 0.35, 1)
  r.boxIn = r:CreateTexture(nil, "ARTWORK", nil, 1); r.boxIn:SetSize(7, 7); r.boxIn:SetPoint("CENTER", r.box, "CENTER", 0, 0)
  r.boxIn:SetColorTexture(0.08, 0.06, 0.04, 1)
  r.text = U.Text(r, "GameFontHighlightSmall", "", "LEFT"); r.text:SetPoint("TOPLEFT", 14, -1); r.text:SetWidth(UM.GOAL_TEXT_W); oneLine(r.text)
  r.count = U.Text(r, "GameFontHighlightSmall", "", "RIGHT"); r.count:SetPoint("TOPRIGHT", -2, -1); r.count:SetWidth(62); oneLine(r.count)
  r.barBg = r:CreateTexture(nil, "ARTWORK"); r.barBg:SetPoint("TOPLEFT", 14, -12); r.barBg:SetSize(180, 1); r.barBg:SetColorTexture(0, 0, 0, 0.7)
  r.bar = r:CreateTexture(nil, "ARTWORK", nil, 1); r.bar:SetPoint("TOPLEFT", 14, -12); r.bar:SetSize(1, 1); r.bar:SetColorTexture(0.85, 0.55, 0.2, 1)
  r.where = U.Text(r, "GameFontDisableSmall", "", "LEFT"); r.where:SetPoint("TOPLEFT", 14, -13); r.where:SetWidth(UM.GOAL_WHERE_W); oneLine(r.where)
  small(r.where, 8)
  r.i = i
  r:SetScript("OnClick", function() UM.GoalPick(r); TCF:PlaySound("click") end)
  U.Tip(r, function(tt) UM.GoalStepTip(tt, r.step) end)
  r:Hide()
  return r
end
function UM.BuildGoalCard(v)
  local U = TCF.UI
  local panel = v.panel
  local f = CreateFrame("Frame", nil, panel)
  f:SetSize(UM.GOAL_W, UM.GOAL_H); f:SetPoint("TOPLEFT", 4, -4); MK.Level(f, panel, 1)
  local bg = f:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.13, 0.095, 0.055, 0.96)
  edges(f, 0.78, 0.6, 0.25, 0.9)
  local G = { frame = f, rows = {} }
  G.icon = f:CreateTexture(nil, "ARTWORK"); G.icon:SetSize(26, 26); G.icon:SetPoint("TOPLEFT", 5, -5)
  G.label = U.Text(f, "GameFontNormalSmall", "YOUR GOAL", "LEFT"); G.label:SetPoint("TOPLEFT", 36, -4); small(G.label, 8)
  G.title = U.Text(f, "GameFontNormal", "", "LEFT"); G.title:SetPoint("TOPLEFT", 36, -13); G.title:SetWidth(166); oneLine(G.title)
  G.sub = U.Text(f, "GameFontHighlightSmall", "", "LEFT"); G.sub:SetPoint("TOPLEFT", 36, -28); G.sub:SetWidth(UM.GOAL_SUB_W); oneLine(G.sub)
  small(G.sub, 9)
  for i = 1, UM.GOAL_ROWS do G.rows[i] = goalRow(f, i) end
  G.show = U.Button(f, "Show me", 62, 18, function() UM.ShowMe(); TCF:PlaySound("click") end)
  G.show:SetPoint("BOTTOMLEFT", 5, 5); smallButton(G.show)
  G.all = U.Button(f, "All goals", 62, 18, function() UM.ToggleGoals(); TCF:PlaySound("click") end)
  G.all:SetPoint("LEFT", G.show, "RIGHT", 3, 0); smallButton(G.all)
  G.act = U.Button(f, "Build", 66, 18, function() UM.GoalAction(); TCF:PlaySound("click") end)
  G.act:SetPoint("BOTTOMRIGHT", -5, 5); smallButton(G.act)
  U.Tip(G.show, function(tt)
    tt:AddLine("Show me", 1, 0.82, 0)
    tt:AddLine("Marks the way to the step that is lit: the nearest ore of its kind you have seen, the layer it is found in, or the button to press. Click a step to choose another.", 1, 1, 1, true)
  end)
  U.Tip(G.all, function(tt)
    tt:AddLine("All goals", 1, 0.82, 0)
    tt:AddLine("Every step of this goal, and the whole road ahead: each building and pick, one after another.", 1, 1, 1, true)
  end)
  U.Tip(G.act, function(tt) UM.GoalActionTip(tt) end)
  U.Tip(f, function(tt) UM.GoalTip(tt) end)
  v.goal = G
  -- the step the player chose for Show me (its kind and good), and the mark
  G.selKind, G.selKey = nil, nil
end

-- which steps the card shows: the goods that make another good of the goal stay on All goals; past the rows, the done
-- steps go first, and then the last row says how many more there are
local VIS, NV = {}, 0
function UM.GoalVisible(steps, n, rows)
  NV = 0
  for i = 1, n do if not steps[i].inter then NV = NV + 1; VIS[NV] = steps[i] end end
  if NV > rows then
    local k = 0
    for i = 1, NV do
      local s = VIS[i]
      if not s.done then k = k + 1; VIS[k] = s end
    end
    local dropped = NV - k
    NV = k
    for i = NV + 1, #VIS do VIS[i] = nil end
    if NV > rows then return VIS, rows - 1, NV - (rows - 1) end
    return VIS, NV, 0, dropped
  end
  for i = NV + 1, #VIS do VIS[i] = nil end
  return VIS, NV, 0
end
-- the step lit on the card: the one the player clicked while it is not done, else the first not done
function UM.GoalCurrent(steps, n)
  local G = UM.v and UM.v.goal
  local first
  for i = 1, n do
    local s = steps[i]
    if not s.done and not s.inter then
      if not first then first = s end
      if G and s.kind == G.selKind and s.key == G.selKey then return s end
    end
  end
  return first
end
-- a where line that fits its room (px, at scale against GameFontNormal): the part before ", also" or ", from" when the
-- whole is too long ("In the Copper Seams", "At the Clay Furnace")
function UM.FitWhere(t, room, scale)
  t = t or ""
  if UM.EstW(t, scale) <= room then return t end
  local a = t:match("^(.-), also ") or t:match("^(.-), from ") or t:match("^(.-):")
  if a and UM.EstW(a, scale) <= room then return a end
  return a or t
end
-- "64 / 80", "1,234 / 4,040", "12.3K / 150K" (past five figures the short form, so it fits its 62 px)
local function countText(n)
  n = floor(tonumber(n) or 0)
  if n >= 100000 then return TCF.FormatBig(n) end
  return TCF.Commas(n)
end
local function stepCount(s)
  if not s.need then return "" end
  return string.format("%s / %s", countText(s.have or 0), countText(s.need))
end
UM.GoalCountText = stepCount
function UM.RefreshGoal()
  local v = UM.v
  local G = v and v.goal
  local m = v and v.m
  if not (G and m) then return end
  local sv = m.sv
  local name, sub, kind, pkey, steps, n = MN.GoalSteps(TCF, sv)
  G.kind, G.pkey, G.name = kind, pkey, name
  if not name then
    G.icon:SetTexture(TCF.Icon("INV_Pick_02")); G.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    setText(G.title, "Everything is built")
    setText(G.sub, "Your camp and picks are as far as they go.")
    for _, r in ipairs(G.rows) do r.step = nil; r:Hide() end
    G.act:Hide(); G.show:SetEnabled(false)
    G.cur = nil
    if UM.RefreshGoalsCard then UM.RefreshGoalsCard() end
    return
  end
  G.show:SetEnabled(true)
  -- the picture: the pick, the building at its new level, or a pick for First steps
  if kind == "build" then
    local def = MN.PROJECTS[pkey]
    G.icon:SetTexture(ART .. "camp_build"); tc(G.icon, UM.CAMP_TC[def.b.levels[def.lvl].art])
  else
    G.icon:SetTexture(TCF.Icon(kind == "first" and "Trade_Mining" or "INV_Pick_02")); G.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  end
  setText(G.label, kind == "first" and "A NEW MINE" or "YOUR GOAL")
  setText(G.title, name)
  setText(G.sub, UM.GoalSub(sub, kind, UM.GOAL_SUB_W, 9 / 12))
  local cur = UM.GoalCurrent(steps, n)
  G.cur = cur
  -- the Trade Gold it takes (the panel looks again when this cat comes to have it)
  v.goalGold = nil
  for i = 1, n do if steps[i].kind == "gold" then v.goalGold = steps[i].need end end
  local vis, nv, more = UM.GoalVisible(steps, n, UM.GOAL_ROWS)
  for i, r in ipairs(G.rows) do
    local s = i <= nv and vis[i] or nil
    r.step, r.more = s, nil
    if s then
      local cnt = s.done and (s.need and stepCount(s) or "done") or stepCount(s)
      -- (M5 review) a step with no count has the row's whole width for its line; one with a count has all but the
      -- count's room. A line too long for it drops its verb ("Crystalline Bars III"), and if that is still too long
      -- the line and its count are a size smaller (a Deep's goods: "2,070 / 2,070" beside a long name)
      local line, tw, size = s.text, 178, 10
      if s.need or s.done then
        local est = UM.EstW
        local cw = est(cnt, UM.SMALL)
        tw = 178 - cw - 10
        if est(line, UM.SMALL) > tw - 6 and s.short then line = s.short end
        if est(line, UM.SMALL) > tw - 6 then
          size = 9
          cw = est(cnt, 9 / 12)
          tw = 178 - cw - 10
        end
        r.count:SetWidth(max(62, ceil(cw) + 10))
      end
      if r.size ~= size then small(r.text, size); small(r.count, size); r.size = size end
      setText(r.text, line)
      setText(r.count, cnt)
      r.text:SetWidth(tw); r.textW = tw
      setText(r.where, UM.FitWhere(s.where, UM.GOAL_WHERE_W, 8 / 12))
      local frac = s.need and s.need > 0 and min(1, (s.have or 0) / s.need) or (s.done and 1 or 0)
      local showBar = s.need ~= nil
      setShown(r.barBg, showBar); setShown(r.bar, showBar and frac > 0)
      if showBar then
        r.bar:SetWidth(max(1, 180 * frac))
        if s.done then r.bar:SetColorTexture(0.3, 0.75, 0.3, 1) else r.bar:SetColorTexture(0.85, 0.55, 0.2, 1) end
      end
      if s.done then
        r.boxIn:SetColorTexture(0.3, 0.75, 0.3, 1)
        r.text:SetTextColor(0.55, 0.85, 0.55); r.count:SetTextColor(0.55, 0.85, 0.55)
      else
        r.boxIn:SetColorTexture(0.08, 0.06, 0.04, 1)
        r.text:SetTextColor(1, 1, 1); r.count:SetTextColor(1, 1, 1)
      end
      local lit = s == cur
      setShown(r.hl, lit); edgeAlpha(r.hlEdge, lit and 0.7 or 0)
      r:Show()
    elseif i == nv + 1 and more > 0 then
      r.more = true
      if r.size ~= 10 then small(r.text, 10); small(r.count, 10); r.size = 10 end
      r.text:SetWidth(178); r.textW = 178
      setText(r.text, string.format("%d more %s", more, more == 1 and "step" or "steps"))
      setText(r.count, "")
      setText(r.where, "All goals shows every step.")
      r.boxIn:SetColorTexture(0.08, 0.06, 0.04, 1)
      r.text:SetTextColor(0.8, 0.8, 0.8)
      r.barBg:Hide(); r.bar:Hide()
      r.hl:Hide(); edgeAlpha(r.hlEdge, 0)
      r:Show()
    else r:Hide() end
  end
  UM.GoalActionRefresh()
  -- a mark whose step is done or gone goes
  local mk = v.mark
  if mk and mk.step and (mk.step.done or mk.stepKind ~= (cur and cur.kind) or mk.stepKey ~= (cur and cur.key)) then
    if not (cur and mk.stepKind == cur.kind and mk.stepKey == cur.key) then UM.ClearMark() end
  end
  setText(v.hudNext, UM.HudGoalLine(name, cur))
  if UM.RefreshGoalsCard then UM.RefreshGoalsCard() end
end
-- the line under a goal's name when it fits its room (px, at scale), else a shorter one (the tooltip has it all)
function UM.GoalSub(sub, kind, room, scale)
  sub = sub or ""
  if UM.EstW(sub, scale) <= room then return sub end
  if kind == "build" then return "Your camp's next building." end
  return ""
end
-- the compact HUD's goal line (440 px, one line): "Goal: Miner's Pick. Dig 80 Tin Ore, 6 / 80"
UM.HUD_GOAL_CHARS = 72
function UM.HudGoalLine(name, cur)
  if not name then return "Everything is built." end
  local line = "Goal: " .. name
  if cur then
    local t = cur.text .. (cur.need and (", " .. stepCount(cur)) or "")
    if #line + 2 + #t <= UM.HUD_GOAL_CHARS then line = line .. ". " .. t
    elseif #line + 2 + #cur.text <= UM.HUD_GOAL_CHARS then line = line .. ". " .. cur.text end
  end
  return line
end
function UM.GoalPick(r)
  local v = UM.v
  local G = v.goal
  if r.more then UM.OpenGoals(); return end
  local s = r.step
  if not s then return end
  if s.done then return end
  G.selKind, G.selKey = s.kind, s.key
  UM.ClearMark()
  UM.RefreshGoal()
end

-- the goal's own button: Build or Hand in (it smelts and fires what it can first, as Gilly's Smelt and make does), Go up to
-- Gilly for a pick, Build the Clay Furnace in First steps once its goods are in hand
local function preview(sv, pkey)
  local def, why = MN.Project(sv, pkey)
  if not def or why then return nil, why end
  local made, could, left = MN.SmeltPreview(TCF, sv, pkey)
  local gold, _, canPay = TCF:MineGoldNow(sv, def)
  return def, nil, made, could, left, gold, canPay
end
function UM.GoalActionRefresh()
  local v = UM.v
  local G = v.goal
  local m = v.m
  local sv = m.sv
  local b = G.act
  G.actKind = nil
  local kind = G.kind
  if kind == "first" then
    local pk = MN.CAMP_BY_KEY.smelter.levels[1].pkey
    local def, why, made, could, left = preview(sv, pk)
    if def and left > 0 and could > 0 then
      G.actKind, G.actPkey = "build", pk
      b:SetText(could >= left and "Build" or "Hand in"); b:SetEnabled(true); b:Show()
    else b:Hide() end
    return
  end
  if kind == "pick" then
    G.actKind = "gilly"
    b:SetText(m.r > MN.SURFACE and "Go up" or "See Gilly"); b:SetEnabled(true); b:Show()
    return
  end
  if kind == "build" then
    local def, why, made, could, left, gold, canPay = preview(sv, G.pkey)
    G.actKind, G.actPkey = "build", G.pkey
    if not def then b:SetText("Build"); b:SetEnabled(false); b:Show(); return end
    b:SetText(could >= left and canPay and "Build" or "Hand in")
    b:SetEnabled(made > 0 or could > 0 or (left <= 0 and canPay))
    b:Show()
    return
  end
  b:Hide()
end
function UM.GoalAction()
  local v = UM.v
  local G = v and v.goal
  local m = v and v.m
  if not (G and m) then return end
  if G.actKind == "gilly" then
    UM.ClearMark()
    return UM.GoUp("picks")
  end
  if G.actKind == "build" then
    local pk = G.actPkey
    local def = MN.PROJECTS[pk]
    local made, handed, done, why = TCF:MineSmeltAndMake(pk)
    if done then UM.Float(def.name .. ": done", m.r - 1, m.c, UM.GOLDC, true); UM.Sound("ach")
    elseif why == "gold" then
      UM.Float(string.format("It takes %s Trade Gold to finish", TCF.FormatBig((TCF:MineProjectGold(m.sv, def)))), m.r - 1, m.c, UM.GREY)
      if handed > 0 or made > 0 then UM.Sound("loot") end
    elseif handed > 0 or made > 0 then
      UM.Float(handed > 0 and ("Handed in " .. handed) or ("Made " .. made), m.r - 1, m.c, UM.GOLDC); UM.Sound("loot")
    else
      local msg = (why == "none" or why == nil) and "Nothing in this cat's Bag for it yet." or why
      if msg ~= "done" then UM.Float(msg, m.r - 1, m.c, UM.GREY) end
    end
    TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
    v.panelDirty = true
  end
end
function UM.GoalActionTip(tt)
  local v = UM.v
  local G = v and v.goal
  if not G then return end
  if G.actKind == "gilly" then
    tt:AddLine(G.act:GetText() or "Go up", 1, 0.82, 0)
    tt:AddLine("Gilly, up top by the mine mouth, has your picks made from what you dig. Her Smelt and make does the smelting for you.", 1, 1, 1, true)
    return
  end
  tt:AddLine(G.act:GetText() or "Build", 1, 0.82, 0)
  tt:AddLine("Smelts, fires and cuts what the building still needs from this cat's Bag, then hands it all in. What one cat hands in stays: another of your cats can bring the rest.", 1, 1, 1, true)
  local def = G.actPkey and MN.PROJECTS[G.actPkey]
  local gold, secs = 0, 0
  if def then gold, secs = TCF:MineProjectGold(v.m.sv, def) end
  if gold > 0 then
    tt:AddLine(string.format("It also takes %s Trade Gold (%s), paid when the last goods are in.", TCF.FormatBig(gold), TCF:MineGoldSource(secs)), 1, 0.82, 0.3, true)
  end
end
function UM.GoalTip(tt)
  local v = UM.v
  local G = v and v.goal
  if not (G and v.m) then return end
  local sv = v.m.sv
  if G.kind == "first" then
    tt:AddLine("First steps", 1, 0.82, 0)
    tt:AddLine(string.format("Six things to try in your first few minutes in the mine. When all six are done, your account gets %s TapCoins, once.", TCF.Commas(MN.FIRST_COINS)), 1, 1, 1, true)
    return
  end
  tt:AddLine(G.name and ("Your goal: " .. G.name) or "Everything is built", 1, 0.82, 0)
  local def = G.pkey and MN.PROJECTS[G.pkey]
  if def and def.kind == "build" then
    tt:AddLine(def.b.levels[def.lvl].about or "", 1, 1, 1, true)
  elseif def and def.kind == "pick" then
    tt:AddLine("A better pick breaks rock in fewer swings, so each one opens the next layer down. Gilly has it made from what you dig.", 1, 1, 1, true)
  end
  tt:AddLine("The steps go down to the ore, each with where it is found. Click a step, then Show me marks the way.", 0.8, 0.8, 0.8, true)
end
function UM.GoalStepTip(tt, s)
  if not s then
    tt:AddLine("More steps", 1, 0.82, 0)
    tt:AddLine("Click to see every step on All goals.", 1, 1, 1, true)
    return
  end
  tt:AddLine(s.text, 1, 0.82, 0)
  if s.need then tt:AddLine(string.format("%s of %s", TCF.Commas(s.have or 0), TCF.Commas(s.need)), 1, 1, 1) end
  if s.kind == "dig" or s.kind == "make" then
    tt:AddLine(" ")
    UM.GoodTip(tt, s.key, true)
  elseif s.where ~= "" then
    tt:AddLine(s.where, 1, 1, 1, true)
  end
  if not s.done then tt:AddLine("Click to light this step, then Show me marks the way.", 0.6, 0.8, 1, true) end
end

---------------------------------------------------------------- a good's tooltip, everywhere a good shows
-- where it is found, the professions that use it, what it is for, and its price. brief: no name line
function UM.GoodTip(tt, key, brief)
  if not key then return end
  local m = TCF.MAT_BY_KEY[key]
  if not brief then
    tt:AddLine(m and m.name or key, 1, 0.82, 0)
    tt:AddLine(string.format("In this cat's Bag: %s", TCF.Commas(floor(tonumber(bag()[key]) or 0))), 1, 1, 1)
  end
  local where = MN.GoodWhere(key)
  if where ~= "" then tt:AddLine(where .. ".", 1, 1, 1, true) end
  local profs = MN.GoodProfs(key)
  -- (M5 review) every profession whose recipes use it, not only this cat's
  tt:AddLine(profs and ("Used in: " .. profs .. ".") or "No profession uses it.", 0.6, 0.85, 1, true)
  local use = TCF.UI.MineBagUseLine and TCF.UI.MineBagUseLine(key) or MN.UseLine(key)
  if use then tt:AddLine(use, 0.4, 1, 0.4, true) end
  if MN.SellSecs and TCF.UI.MineSellPreview and MN.SellSecs(key, TCF:MineSellPick()) > 0 then
    local deeper = not MN.RefineFor(key) and MN.GoodLayer and MN.GoodLayer(key)
    tt:AddLine(string.format("Gilly pays %s Trade Gold each.%s", UM.PriceText(TCF.UI.MineSellPreview(key, 1)),
      deeper and " Goods from deeper layers sell for more." or ""), 1, 0.82, 0.3, true)
    local waits = TCF.UI.MineSellWaitPick and TCF.UI.MineSellWaitPick(key)
    if waits then tt:AddLine(string.format("It sells for more once you make the %s.", waits.name), 1, 0.82, 0.3, true) end
  end
end

---------------------------------------------------------------- Show me
UM.MARK_DOTS = 60
local markDot
UM.MARK_SECS = 90    -- a mark goes after this long
function UM.BuildMark(v)
  local f = CreateFrame("Frame", nil, v.grid)
  f:SetAllPoints(v.grid); MK.Level(f, v.grid, 20)
  local M = { frame = f, dots = {} }
  for i = 1, UM.MARK_DOTS do
    local d = f:CreateTexture(nil, "OVERLAY"); d:SetSize(6, 6); d:SetColorTexture(0.35, 0.9, 1, 0.95); d:Hide()
    M.dots[i] = d
  end
  local ring = CreateFrame("Frame", nil, f); ring:SetSize(CELL + 6, CELL + 6); ring:Hide()
  M.ring, M.ringEdge = ring, edges(ring, 0.35, 0.9, 1, 1, 3, "OVERLAY")
  -- the label by the target (or at the playfield's edge toward it)
  local lab = CreateFrame("Frame", nil, v.field); lab:SetSize(220, 30); MK.Level(lab, v.field, 34); lab:Hide()
  local lbg = lab:CreateTexture(nil, "BACKGROUND"); lbg:SetAllPoints(); lbg:SetColorTexture(0.04, 0.1, 0.13, 0.92)
  edges(lab, 0.35, 0.9, 1, 0.9, 1)
  M.lab = lab
  M.lab1 = TCF.UI.Text(lab, "GameFontHighlightSmall", "", "CENTER"); M.lab1:SetPoint("TOP", 0, -3); M.lab1:SetWidth(212); oneLine(M.lab1)
  M.lab2 = TCF.UI.Text(lab, "GameFontHighlightSmall", "", "CENTER"); M.lab2:SetPoint("TOP", 0, -16); M.lab2:SetWidth(212); oneLine(M.lab2)
  small(M.lab2, 9)
  -- a glow round a button to press (the candle, Go up, the goal's own button)
  local glow = CreateFrame("Frame", nil, v.root); MK.Level(glow, v.root, 70); glow:Hide()
  M.glow, M.glowEdge = glow, edges(glow, 0.35, 0.9, 1, 1, 2, "OVERLAY")
  v.markUI = M
end
function UM.ClearMark()
  local v = UM.v
  if not (v and v.markUI) then return end
  v.mark = nil
  local M = v.markUI
  for i = 1, UM.MARK_DOTS do M.dots[i]:Hide() end
  M.ring:Hide(); M.lab:Hide(); M.glow:Hide()
  M.n = 0
end
-- does block id (in layer L) give good key
function UM.BlockGives(id, L, key)
  local d = MN.BLOCKS[id]
  if not d or not d.drop then return false end
  if d.kind == "ore" then return MN.DropKey(d, L) == key end
  if d.kind == "seam" or d.kind == "gem" or d.kind == "rare" then return d.drop[1] == key end
  return false
end
-- the nearest cell in view whose ore gives key and that the cat has seen (lit now, or remembered) -> r, c
function UM.FindSeenOre(key)
  local v = UM.v
  local m = v.m
  local best, br, bc
  local bR, bC = v.baseR, v.baseC
  if not bR then return nil end
  for _, s in ipairs(v.slots) do
    local r, c = bR + s.j, bC + s.i
    if s.id and (s.lit or s.known) and r >= 0 then
      if UM.BlockGives(s.id, m.claim:LayerAt(r, c), key) then
        local d = (r - m.r) ^ 2 + (c - m.c) ^ 2
        if not best or d < best then best, br, bc = d, r, c end
      end
    end
  end
  return br, bc
end
-- "4 rows down, 1 to the left", "right here"
function UM.WayText(dr, dc)
  local parts = {}
  if dr ~= 0 then parts[#parts + 1] = string.format("%s %s %s", UM.Count(abs(dr)), abs(dr) == 1 and "row" or "rows", dr > 0 and "down" or "up") end
  if dc ~= 0 then parts[#parts + 1] = string.format("%s to the %s", UM.Count(abs(dc)), dc > 0 and "right" or "left") end
  if #parts == 0 then return "right here" end
  return table.concat(parts, ", ")
end
local function markCell(r, c, line1, hint, s)
  local v = UM.v
  v.mark = { kind = "cell", r = r, c = c, line1 = line1, hint = hint, t = 0, step = s, stepKind = s and s.kind, stepKey = s and s.key }
  v.mark.id = v.m.claim:Cell(r, c)
end
local function markGlow(btn, hint, s)
  local v = UM.v
  v.mark = { kind = "glow", btn = btn, hint = hint, t = 0, step = s, stepKind = s and s.kind, stepKey = s and s.key }
end
local function markSay(hint, s)
  local v = UM.v
  v.mark = { kind = "say", hint = hint, t = 0, step = s, stepKind = s and s.kind, stepKey = s and s.key }
end
-- a dug good: the nearest one the cat has seen, else the layer it is found in (the nearest such layer), else this layer
local function showGood(key, s)
  local v = UM.v
  local m = v.m
  local name = MN.GoalName(key, 2)
  local r, c = UM.FindSeenOre(key)
  if r then
    markCell(r, c, name, string.format("Showing the way to the nearest %s you have seen. Dig along the dots.", name), s)
    return true
  end
  local list, n = MN.GoodLayers(key)
  if n == 0 then markSay(MN.GoodWhere(key) .. ".", s); return true end
  local L = m.r >= 0 and m.claim:LayerAt(m.r, m.c) or 0
  for i = 1, n do
    if list[i] == L then
      local lay = MN.Layer(L)
      local fromRock = lay and lay.stone == key
      for _, e in ipairs(lay and lay.rock or {}) do
        local d = MN.BLOCKS[MN.B[e[1]]]
        if d and ((d.drop and d.drop[1] == key) or (d.drop2 and d.drop2[1] == key)) then fromRock = true end
      end
      if fromRock then
        markSay(string.format("%s comes from the rock all round you here. Dig anywhere in this layer.", name), s)
      else
        markSay(string.format("%s is found in this layer. Dig sideways: your lamp shows the ore near you.", name), s)
      end
      return true
    end
  end
  -- the nearest layer it is found in: below the cat first, else above
  local target
  for i = 1, n do if list[i] > L then target = list[i]; break end end
  if not target then target = list[n] end
  local lay = MN.Layer(target)
  -- the row the layer really starts (or ends) at in the cat's column: its border is wavy
  local row = target > L and lay.top or lay.bottom
  local step = target > L and 1 or -1
  for r = row - 12 * step, row + 12 * step, step do
    if r >= 0 and m.claim:LayerAt(r, m.c) == target then row = r; break end
  end
  -- (M5 review) the label names the row the ring is on
  if target > L then
    markCell(row, m.c, string.format("%s starts at row %s", MN.LayerTitle(target), TCF.Commas(row)),
      string.format("%s is found in %s. Dig down along the dots.", name, MN.WhereName(target)), s)
  else
    markCell(row, m.c, string.format("%s ends at row %s", MN.LayerTitle(target), TCF.Commas(row)),
      string.format("%s is found in %s. Head up along the dots.", name, MN.WhereName(target)), s)
  end
  v.mark.layer = target
  return true
end
function UM.ShowMe(s)
  local v = UM.v
  local G = v and v.goal
  local m = v and v.m
  if not (G and m) then return false end
  s = s or G.cur
  -- a second press on the same step takes the mark away
  if v.mark and v.mark.step == s and s then UM.ClearMark(); return false end
  UM.ClearMark()
  if not s or s.done then return false end
  local k = s.kind
  if k == "first" then
    local key = s.key
    if key == "dig" then
      local c = m.r < 0 and m.c or MN.MOUTH_COL
      markCell(0, c, "The grass under your cat", "Click the grass under your cat to dig.", s)
    elseif key == "copper" then
      local r, c = UM.FindSeenOre("mn_copper")
      if r then markCell(r, c, "Copper Ore", "Showing the way to the nearest Copper Ore. Dig along the dots.", s)
      else markCell(4, MN.MOUTH_COL, "The copper streak", "Copper Ore lies just under the mine mouth. Dig down along the dots.", s) end
    elseif key == "chest" then
      local lm = MN.LANDMARK_BY_KEY.burrow
      markCell(lm.r + lm.chest[1], lm.c + lm.chest[2], "The burrow's chest", "Showing the way to the kobold burrow's chest. Dig along the dots.", s)
    elseif key == "candle" then
      local btn
      local list = v.compact and v.hudItems or v.items
      for _, b in ipairs(list) do if b.key == "candle" then btn = b end end
      if (tonumber(bag().mn_candle) or 0) < 1 then
        markSay("The kobold burrow's chest holds candles. Open it first.", s)
      else
        m:Select("candle"); v.panelDirty = true
        markGlow(btn, "Right-click near your cat to place a candle.", s)
      end
    elseif key == "gilly" then
      if m.r <= MN.SURFACE then markCell(MN.SURFACE, MN.GILLY_COL, "Gilly's stall", "Click Gilly to trade with her.", s)
      else markGlow(v.btnCamp, "Go up takes your cat to Gilly's stall, free and instant.", s) end
    elseif key == "furnace" then
      local lv = MN.CAMP_BY_KEY.smelter.levels[1]
      local mats = bag()
      local short
      for _, mat in ipairs({ "mn_clay", "mn_rough" }) do
        local need = lv.cost[mat] or 0
        if need > 0 and MN.Paid(m.sv, lv.pkey, mat) + floor(tonumber(mats[mat]) or 0) < need and not short then short = mat end
      end
      if short then showGood(short, s)
      else markGlow(v.goal.act, "Everything is in your Bag. Build the Clay Furnace.", s) end
    end
  elseif k == "dig" then showGood(s.key, s)
  elseif k == "make" then
    UM.OpenMake("goal")
    return true
  elseif k == "gold" then
    markSay("Trade Gold comes from your professions' spots, by hand and while you are away, and from Gilly's sales.", s)
  elseif k == "camp" then
    UM.OpenCamp("build")
    return true
  elseif k == "gilly" then
    if m.r <= MN.SURFACE then markCell(MN.SURFACE, MN.GILLY_COL, "Gilly's stall", "Click Gilly: her Picks and upgrades page has it made.", s)
    else markGlow(v.btnCamp, "Go up takes your cat to Gilly's stall, free and instant.", s) end
  elseif k == "build" then
    markGlow(v.goal.act, "Press Build when everything is in. It works from anywhere in the mine.", s)
  end
  v.hintT = 0
  return v.mark ~= nil
end
-- one dot of the way at (r, c) when it is in view -> the dots used (no closure a frame: no garbage)
markDot = function(v, M, n, r, c, camR, camC, rows, cols, pulse)
  if n >= UM.MARK_DOTS then return n end
  if r < camR - 1 or r > camR + rows + 0.5 or c < camC - 1 or c > camC + cols + 0.5 then return n end
  n = n + 1
  local d = M.dots[n]
  local x, y = UM.CellXY(r, c)
  d:ClearAllPoints(); d:SetPoint("CENTER", v.grid, "TOPLEFT", x, -y)
  d:SetAlpha(pulse)
  d:Show()
  return n
end
-- each frame while a mark is on: the dots from the cat (down or up first, then across), the ring, the label, the glow
function UM.PlaceMark(e)
  local v = UM.v
  local mk = v.mark
  local M = v.markUI
  if not (mk and M) then return end
  local m = v.m
  mk.t = mk.t + (e or 0)
  if mk.t > UM.MARK_SECS then UM.ClearMark(); return end
  local pulse = 0.65 + 0.35 * sin(mk.t * 5)
  if mk.kind == "glow" then
    local b = mk.btn
    if not (b and b.IsShown and b:IsShown()) then M.glow:Hide(); return end
    M.glow:ClearAllPoints(); M.glow:SetPoint("TOPLEFT", b, "TOPLEFT", -3, 3); M.glow:SetPoint("BOTTOMRIGHT", b, "BOTTOMRIGHT", 3, -3)
    edgeAlpha(M.glowEdge, pulse)
    M.glow:Show()
    return
  end
  if mk.kind ~= "cell" then return end
  -- reached: the cat is at the target (or the ore there was dug), or in the layer it pointed to
  if mk.layer then
    if m.r >= 0 and m.claim:LayerAt(m.r, m.c) == mk.layer then UM.ClearMark(); return end
  elseif (abs(m.r - mk.r) + abs(m.c - mk.c) <= 1 and mk.r >= 0 and m.claim:Cell(mk.r, mk.c) ~= mk.id) or (m.r == mk.r and m.c == mk.c) then
    UM.ClearMark(); return
  end
  local r0, c0 = m.r, m.c
  local camR, camC = v.camR or 0, v.camC or 0
  local rows, cols = UM.FIELD_H / CELL, UM.FIELD_W / CELL
  -- down (or up) the cat's column to the target's row, then across, a dot every half cell (only the ones in view)
  local n = 0
  local dr = mk.r > r0 and 1 or -1
  for k = 1, abs(mk.r - r0) * 2 do n = markDot(v, M, n, r0 + dr * k * 0.5, c0, camR, camC, rows, cols, pulse) end
  local dc = mk.c > c0 and 1 or -1
  for k = 1, abs(mk.c - c0) * 2 - 1 do n = markDot(v, M, n, mk.r, c0 + dc * k * 0.5, camR, camC, rows, cols, pulse) end
  for i = n + 1, (M.n or UM.MARK_DOTS) do M.dots[i]:Hide() end
  M.n = n
  -- the ring round the target, when it is in view
  local inView = mk.r >= camR - 1 and mk.r <= camR + rows and mk.c >= camC - 1 and mk.c <= camC + cols
  if inView then
    local x, y = UM.CellXY(mk.r, mk.c)
    M.ring:ClearAllPoints(); M.ring:SetPoint("CENTER", v.grid, "TOPLEFT", x, -y)
    edgeAlpha(M.ringEdge, pulse)
    M.ring:Show()
  else M.ring:Hide() end
  -- the label: by the target in view, else at the playfield's edge toward it
  if mk.r ~= mk.lr or mk.c ~= mk.lc or r0 ~= mk.lr0 or c0 ~= mk.lc0 then
    mk.lr, mk.lc, mk.lr0, mk.lc0 = mk.r, mk.c, r0, c0
    setText(M.lab1, mk.line1 or "")
    setText(M.lab2, UM.WayText(mk.r - r0, mk.c - c0))
  end
  local lx, ly
  if inView then
    lx = (mk.c - camC + 0.5) * CELL
    ly = (mk.r - camR + 1.1) * CELL
  else
    lx = (mk.c - camC + 0.5) * CELL
    ly = mk.r > camR + rows and (UM.FIELD_H - 34) or ((mk.r < camR) and 4 or (mk.r - camR + 1.1) * CELL)
  end
  lx = max(112, min(UM.FIELD_W - 112, lx))
  ly = max(4, min(UM.FIELD_H - 34, ly))
  M.lab:ClearAllPoints(); M.lab:SetPoint("TOP", v.field, "TOPLEFT", lx, -ly)
  M.lab:Show()
end

---------------------------------------------------------------- All goals (a card over the playfield)
UM.GOALS_STEPS = 10
UM.GOALS_ROAD = 12
UM.GOALS_ROAD_FOOT = 58 + 12 * 26   -- the road's rows end here (12 of one line)
UM.ROAD_NOTE_W = 272
-- how many lines a road row's note takes: measured where the game can, else from its length (5.6 px a letter of the 9 px
-- font, a little wide, so the estimate never says one line for two)
-- the furthest the road can scroll: the last rows fill the card (their notes may take two lines)
function UM.RoadMaxOff(A, road, nr)
  local y, k = 58, 0
  for i = nr, 1, -1 do
    local e = road[i]
    local note = e.state == "done" and (e.doneNote or "Done.") or e.note or ""
    local h = UM.RoadNoteLines(A.road[1] and A.road[1].note, note) > 1 and 34 or 25
    if y + h > UM.GOALS_ROAD_FOOT then break end
    y, k = y + h + 1, k + 1
  end
  return max(0, nr - max(1, k))
end
function UM.RoadNoteLines(fs, text)
  if text == "" then return 1 end
  local w
  if fs and fs.GetStringWidth then
    local old = fs:GetText()
    fs:SetText(text); w = tonumber((fs:GetStringWidth())); fs:SetText(old)
  end
  if not w or w <= 0 then w = #text * 5.6 end
  return w > UM.ROAD_NOTE_W and 2 or 1
end
local function roadRow(f, i)
  local U = TCF.UI
  local r = CreateFrame("Frame", nil, f)
  r:SetSize(296, 25); r:SetPoint("TOPLEFT", 334, -58 - (i - 1) * 26)
  r.bg = r:CreateTexture(nil, "BACKGROUND"); r.bg:SetAllPoints(); r.bg:SetColorTexture(1, 1, 1, i % 2 == 0 and 0.04 or 0.08)
  r.box = r:CreateTexture(nil, "ARTWORK"); r.box:SetSize(10, 10); r.box:SetPoint("TOPLEFT", 4, -4)
  r.name = U.Text(r, "GameFontHighlightSmall", "", "LEFT"); r.name:SetPoint("TOPLEFT", 20, -2); r.name:SetWidth(270); oneLine(r.name)
  r.note = U.Text(r, "GameFontDisableSmall", "", "LEFT"); r.note:SetPoint("TOPLEFT", 20, -13); r.note:SetWidth(272)
  if r.note.SetMaxLines then r.note:SetMaxLines(2) end
  if r.note.SetJustifyV then r.note:SetJustifyV("TOP") end
  small(r.note, 9)
  r:EnableMouse(true)
  U.Tip(r, function(tt) UM.RoadTip(tt, r) end)
  r:Hide()
  return r
end
local function stepRow(f, i)
  local U = TCF.UI
  local r = CreateFrame("Frame", nil, f)
  r:SetSize(306, 29); r:SetPoint("TOPLEFT", 12, -76 - (i - 1) * 29)
  r.box = r:CreateTexture(nil, "ARTWORK"); r.box:SetSize(10, 10); r.box:SetPoint("TOPLEFT", 2, -2)
  r.text = U.Text(r, "GameFontHighlightSmall", "", "LEFT"); r.text:SetPoint("TOPLEFT", 16, -1); r.text:SetWidth(210); oneLine(r.text)
  r.count = U.Text(r, "GameFontHighlightSmall", "", "RIGHT"); r.count:SetPoint("TOPRIGHT", -2, -1); r.count:SetWidth(90); oneLine(r.count)
  r.barBg = r:CreateTexture(nil, "ARTWORK"); r.barBg:SetPoint("TOPLEFT", 16, -13); r.barBg:SetSize(288, 3); r.barBg:SetColorTexture(0, 0, 0, 0.7)
  r.bar = r:CreateTexture(nil, "ARTWORK", nil, 1); r.bar:SetPoint("TOPLEFT", 16, -13); r.bar:SetSize(1, 3)
  r.where = U.Text(r, "GameFontDisableSmall", "", "LEFT"); r.where:SetPoint("TOPLEFT", 16, -17); r.where:SetWidth(288); oneLine(r.where)
  small(r.where, 9)
  r:EnableMouse(true)
  U.Tip(r, function(tt) UM.GoalStepTip(tt, r.step) end)
  r:Hide()
  return r
end
function UM.BuildGoals(v)
  local U = TCF.UI
  local f = CreateFrame("Frame", nil, v.field)
  f:SetAllPoints(v.field); MK.Level(f, v.field, 44)
  f:EnableMouse(true)
  if f.EnableMouseWheel then f:EnableMouseWheel(true) end
  f:SetScript("OnMouseWheel", function(_, delta) UM.GoalsScroll((tonumber(delta) or 0) > 0 and -1 or 1) end)
  f:Hide()
  local bg = f:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.06, 0.045, 0.04, 0.97)
  local A = { frame = f, steps = {}, road = {}, off = 0 }
  A.title = U.Text(f, "GameFontNormalLarge", "Your goals", "LEFT"); A.title:SetPoint("TOPLEFT", 12, -9)
  A.close = U.Button(f, "Close", 64, 20, function() UM.CloseGoals(); TCF:PlaySound("click") end); A.close:SetPoint("TOPRIGHT", -8, -8)
  A.goal = U.Text(f, "GameFontNormal", "", "LEFT"); A.goal:SetPoint("TOPLEFT", 12, -38); A.goal:SetWidth(306); oneLine(A.goal)
  A.sub = U.Text(f, "GameFontHighlightSmall", "", "LEFT"); A.sub:SetPoint("TOPLEFT", 12, -55); A.sub:SetWidth(306); oneLine(A.sub)
  for i = 1, UM.GOALS_STEPS do A.steps[i] = stepRow(f, i) end
  A.show = U.Button(f, "Show me", 96, 20, function() UM.CloseGoals(); UM.ShowMe(); TCF:PlaySound("click") end)
  A.show:SetPoint("BOTTOMLEFT", 12, 8)
  A.act = U.Button(f, "Build", 96, 20, function() UM.GoalAction(); UM.RefreshGoalsCard(); TCF:PlaySound("click") end)
  A.act:SetPoint("LEFT", A.show, "RIGHT", 6, 0)
  U.Tip(A.act, function(tt) UM.GoalActionTip(tt) end)
  A.roadHead = U.Text(f, "GameFontNormal", "The road ahead", "LEFT"); A.roadHead:SetPoint("TOPLEFT", 334, -38)
  A.roadNote = U.Text(f, "GameFontDisableSmall", "Scroll for more.", "RIGHT"); A.roadNote:SetPoint("TOPRIGHT", -12, -40)
  A.roadNote:SetWidth(170); oneLine(A.roadNote)
  for i = 1, UM.GOALS_ROAD do A.road[i] = roadRow(f, i) end
  v.goals = A
end
function UM.OpenGoals()
  local v = UM.v
  if not (v and v.goals and v.m) then return false end
  if v.tripPhase then return false end
  if UM.CloseCards then UM.CloseCards() end
  UM.Lift()
  v.goals.frame:Show()
  v.goalsShown = true
  v.hintT = 0
  -- the road starts with the goal now near its top
  local road, nr = MN.GoalRoad(TCF, v.m.sv)
  local now = 1
  for i = 1, nr do if road[i].state == "now" then now = i; break end end
  v.goals.off = max(0, min(UM.RoadMaxOff(v.goals, road, nr), now - 3))
  UM.RefreshGoal()
  UM.RefreshGoalsCard()
  if UM.PlateFollow then UM.PlateFollow() end
  return true
end
function UM.CloseGoals()
  local v = UM.v
  if not (v and v.goals) then return end
  v.goals.frame:Hide()
  v.goalsShown = false
  if UM.PlateFollow then UM.PlateFollow() end
end
function UM.ToggleGoals() if UM.v and UM.v.goalsShown then UM.CloseGoals() else UM.OpenGoals() end end
function UM.GoalsScroll(d)
  local v = UM.v
  local A = v and v.goals
  if not A then return end
  local road, nr = MN.GoalRoad(TCF, v.m.sv)
  A.off = max(0, min(UM.RoadMaxOff(A, road, nr), (A.off or 0) + d))
  UM.RefreshGoalsCard()
end
function UM.RefreshGoalsCard()
  local v = UM.v
  local A = v and v.goals
  if not (A and v.goalsShown and v.m) then return end
  local sv = v.m.sv
  local G = v.goal
  local name, sub, kind, pkey, steps, n = MN.GoalSteps(TCF, sv)
  setText(A.goal, name and ("Now: " .. name) or "Everything is built")
  setText(A.sub, UM.GoalSub(sub, kind, 306, 10 / 12))
  local cur = UM.GoalCurrent(steps, n)
  for i, r in ipairs(A.steps) do
    local s = i <= n and steps[i] or nil
    r.step = s
    if s and i == UM.GOALS_STEPS and n > UM.GOALS_STEPS then
      r.step = nil
      setText(r.text, string.format("%d more steps", n - UM.GOALS_STEPS + 1))
      setText(r.count, ""); setText(r.where, "")
      r.box:SetColorTexture(0.3, 0.3, 0.3, 1); r.barBg:Hide(); r.bar:Hide()
      r:Show()
    elseif s then
      setText(r.text, (s.inter and "   " or "") .. s.text)
      setText(r.count, s.need and stepCount(s) or (s.done and "done" or ""))
      -- a dug good's whole line (every layer it is found in) when it fits; a made good's short one
      local where = s.kind == "dig" and MN.GoodWhere(s.key) or s.where
      if UM.EstW(where, 9 / 12) > 288 then where = s.where end
      setText(r.where, (s.inter and "   " or "") .. where)
      local frac = s.need and s.need > 0 and min(1, (s.have or 0) / s.need) or (s.done and 1 or 0)
      setShown(r.barBg, s.need ~= nil); setShown(r.bar, s.need ~= nil and frac > 0)
      if s.need then
        r.bar:SetWidth(max(1, 288 * frac))
        if s.done then r.bar:SetColorTexture(0.3, 0.75, 0.3, 1) else r.bar:SetColorTexture(0.85, 0.55, 0.2, 1) end
      end
      if s.done then r.box:SetColorTexture(0.3, 0.75, 0.3, 1); r.text:SetTextColor(0.55, 0.85, 0.55)
      elseif s == cur then r.box:SetColorTexture(1, 0.82, 0.3, 1); r.text:SetTextColor(1, 0.82, 0.3)
      else r.box:SetColorTexture(0.35, 0.3, 0.25, 1); r.text:SetTextColor(1, 1, 1) end
      r:Show()
    else r:Hide() end
  end
  setShown(A.show, name ~= nil and cur ~= nil)
  -- the goal's button, as on the card
  if G and G.act:IsShown() then
    A.act:SetText(G.act:GetText() or ""); A.act:SetEnabled(G.act:IsEnabled()); A.act:Show()
  else A.act:Hide() end
  local road, nr = MN.GoalRoad(TCF, sv)
  A.off = max(0, min(UM.RoadMaxOff(A, road, nr), A.off or 0))
  -- (1.9.1 review) a note too long for its line takes a second one and its row grows; the rows go top down and stop at
  -- the card's foot (scroll for the rest)
  local y = 58
  for i, r in ipairs(A.road) do
    local e = road[A.off + i]
    local note = e and (e.state == "done" and (e.doneNote or "Done.") or e.note) or ""
    local two = e and UM.RoadNoteLines(r.note, note) > 1
    local h = two and 34 or 25
    if e and y + h > UM.GOALS_ROAD_FOOT then e = nil end
    r.e = e
    if e then
      r:SetHeight(h); r:ClearAllPoints(); r:SetPoint("TOPLEFT", 334, -y)
      y = y + h + 1
      setText(r.name, e.name)
      setText(r.note, note)
      if e.state == "done" then r.box:SetColorTexture(0.3, 0.75, 0.3, 1); r.name:SetTextColor(0.55, 0.85, 0.55)
      elseif e.state == "now" then r.box:SetColorTexture(1, 0.82, 0.3, 1); r.name:SetTextColor(1, 0.82, 0.3)
      else r.box:SetColorTexture(0.35, 0.3, 0.25, 1); r.name:SetTextColor(1, 1, 1) end
      r:Show()
    else r:Hide() end
  end
end
local TOWNX = {}
function UM.RoadTip(tt, r)
  local e = r.e
  if not e then return end
  tt:AddLine(e.name, 1, 0.82, 0)
  if e.about and e.about ~= "" then tt:AddLine(e.about, 1, 1, 1, true) end
  if e.note ~= "" and not e.town then tt:AddLine(e.note, 1, 1, 1, true) end
  -- (final review) the town stage this build makes: what it gives every cat's professions, and Deep City after Boomtown
  local t = e.town and MN.TOWN[e.town]
  if t then
    local sv0 = UM.v and UM.v.m and UM.v.m.sv
    if sv0 and MN.TownStage(sv0) >= e.town then
      tt:AddLine(string.format("Your camp grew into %s: every cat's professions earn %d%% more Trade Gold.", t.a, t.bonus), 0.25, 1, 0.25, true)
    else
      local parts = { "it" }
      local n = MN.TownExtras(e.town, TOWNX)
      for k = 1, n do parts[k + 1] = TOWNX[k] end
      tt:AddLine(string.format("With %s, your camp grows into %s: every cat's professions earn %d%% more Trade Gold.", MN.JoinAnd(parts, n + 1),
        t.a, t.bonus), 0.25, 1, 0.25, true)
    end
    local last = MN.TOWN[#MN.TOWN]
    if e.town == #MN.TOWN - 1 then
      local n = MN.TownExtras(#MN.TOWN, TOWNX)
      tt:AddLine(string.format("Then %s, +%d%%: %s.", last.name, last.bonus, MN.JoinAnd(TOWNX, n)), 0.85, 0.85, 0.85, true)
    end
  end
  local def = e.pkey and MN.PROJECTS[e.pkey]
  local sv = UM.v and UM.v.m and UM.v.m.sv
  if def and sv and e.state ~= "done" then
    local rows = {}
    local n = MN.CostRows(MN.ProjectCost(sv, def), rows)
    local parts = {}
    for i = 1, n do parts[i] = TCF.Commas(rows[i][2]) .. " " .. MN.MatName(rows[i][1], rows[i][2]) end
    tt:AddLine("Takes " .. MN.JoinAnd(parts, n) .. ".", 0.85, 0.85, 0.85, true)
    local gold, secs = TCF:MineProjectGold(sv, def)
    if gold > 0 then tt:AddLine(string.format("And %s Trade Gold, %s.", TCF.FormatBig(gold), TCF:MineGoldSource(secs)), 1, 0.82, 0.3, true) end
  end
  if e.state == "now" then tt:AddLine("This is your goal now.", 0.6, 0.8, 1, true) end
end

---------------------------------------------------------------- How it works (one page)
UM.HOW = {
  { "Dig", "INV_Pick_02", "Click a block next to your cat and hold to keep digging. Harder rock takes more swings, and a better pick takes fewer, so each pick opens the next layer down. Digging up hangs your ladders." },   -- ((1.9.1, M7) MineClimb.lua)
  { "Collect", "INV_Misc_Bag_10", "Every block drops goods into your cat's Bag: earth, stone, ore and gems. Each layer has its own. Point at a good to see where it is found and what it is for." },
  { "Make", "INV_Ingot_03", "Your camp's furnace, kiln and bench turn goods into bars, bricks and cut stone. Make on the bar below works from anywhere. Your goal card says what to make next." },
  { "Gilly", "INV_Misc_Coin_02", "Gilly, up top by the mine mouth, buys your goods for Trade Gold and has your next pick and its upgrades made. Go up takes you there, Back to the face brings you back." },
  { "Light", "INV_Misc_Candle_02", "Your helmet lamp lights the rock around your cat. Candles and lanterns you place stay lit and show the ore near them. Places you have seen stay on screen, dimmed." },
  { "Your other professions", "Trade_Tailoring", "" },   -- (the cat's own crafting profession, UM.HowText)
  { "Your camp", "INV_Misc_Wrench_01", "" },   -- ((1.9.1, M6) with the town bonus as it stands, UM.HowText)
  { "Diggers", "INV_Misc_Shovel_01", "Once your camp has its Clay Furnace, Gilly hires out diggers for Trade Gold. They dig while you play and while you are away, a cartload a day, into a cart by her stall." },
}
-- the professions line names this cat's own crafting profession and every tie with the professions (1.9.1, M6); the camp's
-- line says the town bonus it gives now
function UM.HowText(i)
  local h = UM.HOW[i]
  if h[1] == "Your camp" then
    local sv = UM.v and UM.v.m and UM.v.m.sv
    local st = sv and MN.TownStage(sv) or 1
    local t = MN.TOWN[st]
    local head = "All your cats share the camp and its builds. As it grows into a town, every cat's professions earn more Trade Gold, "
    if st <= 1 then return head .. string.format("from +%d%% for a Hamlet to +%d%% for a Deep City.", MN.TOWN[2].bonus, MN.TOWN[#MN.TOWN].bonus) end
    return head .. string.format("up to +%d%%. Your %s gives +%d%% now.", MN.TOWN[#MN.TOWN].bonus, t.name, t.bonus)
  end
  if h[1] ~= "Your other professions" then return h[3] end
  local craft = TCF.FAMILIES and TCF.MainProf and TCF.FAMILIES[TCF:MainProf()]
  local name = craft and craft.craftName or "crafting"
  -- (final review) and where the ladders come from: the cat's own crafting profession makes them (MineClimb.lua)
  return string.format("Your %s makes your ladders. It, Herbalism, Fishing, Cooking and dyes use mine goods (the pick badge), and quests and work orders ask for them. Warriors and Paladins dig 10%% faster.", name)
end
function UM.BuildHow(v)
  local U = TCF.UI
  local f = CreateFrame("Frame", nil, v.field)
  f:SetAllPoints(v.field); MK.Level(f, v.field, 48)
  f:EnableMouse(true)
  f:Hide()
  local bg = f:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.06, 0.045, 0.04, 0.98)
  local H = { frame = f, parts = {} }
  H.title = U.Text(f, "GameFontNormalLarge", "How the mine works", "LEFT"); H.title:SetPoint("TOPLEFT", 12, -9)
  H.close = U.Button(f, "Got it", 72, 20, function() UM.CloseHow(); TCF:PlaySound("click") end); H.close:SetPoint("TOPRIGHT", -8, -8)
  for i = 1, #UM.HOW do
    local col, row = (i - 1) % 2, floor((i - 1) / 2)
    local x, y = 12 + col * 314, -38 - row * 88
    local ic = f:CreateTexture(nil, "ARTWORK"); ic:SetSize(26, 26); ic:SetPoint("TOPLEFT", x, y)
    ic:SetTexture(TCF.Icon(UM.HOW[i][2])); ic:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    local t = U.Text(f, "GameFontNormal", UM.HOW[i][1], "LEFT"); t:SetPoint("TOPLEFT", x + 32, y - 1); t:SetWidth(270)
    local b = U.Text(f, "GameFontHighlightSmall", "", "LEFT"); b:SetPoint("TOPLEFT", x + 32, y - 17); b:SetWidth(266)
    if b.SetJustifyV then b:SetJustifyV("TOP") end
    H.parts[i] = { icon = ic, title = t, text = b }
  end
  -- Simple drops (1.9.0 had it on the bar below)
  local cb = CreateFrame("CheckButton", nil, f, "UICheckButtonTemplate")
  cb:SetSize(20, 20); cb:SetPoint("BOTTOMLEFT", 10, 6)
  cb:SetScript("OnClick", function(self)
    local ui = TCF.db.ui
    if self:GetChecked() then ui.mineSimpleDrops = true else ui.mineSimpleDrops = nil end
    TCF:PlaySound("click")
  end)
  U.Tip(cb, function(tt)
    tt:AddLine("Simple drops", 1, 0.82, 0)
    tt:AddLine("Drops go straight into the Bag without flying there. The haul bar still counts them up.", 1, 1, 1, true)
  end)
  v.simpleCheck = cb
  v.simpleLabel = U.Text(f, "GameFontHighlightSmall", "Simple drops: goods go straight into the Bag", "LEFT")
  v.simpleLabel:SetPoint("LEFT", cb, "RIGHT", 2, 0)
  v.how = H
end
function UM.OpenHow()
  local v = UM.v
  if not (v and v.how and v.m) then return false end
  if v.tripPhase then return false end
  if UM.CloseCards then UM.CloseCards() end
  UM.Lift()
  if v.hoverOn then UM.HoverOff() end
  for i, p in ipairs(v.how.parts) do setText(p.text, UM.HowText(i)) end
  v.simpleCheck:SetChecked(TCF.db.ui.mineSimpleDrops and true or false)
  v.how.frame:Show()
  v.howShown = true
  v.hintT = 0
  UM.Tip(v.m, "how")
  if UM.PlateFollow then UM.PlateFollow() end
  return true
end
function UM.CloseHow()
  local v = UM.v
  if not (v and v.how) then return end
  v.how.frame:Hide()
  v.howShown = false
  if UM.PlateFollow then UM.PlateFollow() end
end
function UM.ToggleHow() if UM.v and UM.v.howShown then UM.CloseHow() else UM.OpenHow() end end

---------------------------------------------------------------- the rest of the screen follows
local buildPanel0 = UM.BuildPanel
function UM.BuildPanel(v)
  buildPanel0(v)
  UM.BuildMark(v)
  UM.BuildGoals(v)
  UM.BuildHow(v)
end
local refreshPanel0 = UM.RefreshPanel
function UM.RefreshPanel()
  refreshPanel0()
  UM.RefreshGoal()
end
local render0 = UM.Render
function UM.Render(e)
  render0(e)
  local v = UM.v
  if v.mark then UM.PlaceMark(e) end
end
-- the cards: one at a time (the goals and How it works make way for any other, and the other way round)
local closeCards0 = UM.CloseCards
function UM.CloseCards()
  closeCards0()
  local v = UM.v
  if v and v.goalsShown then UM.CloseGoals() end
  if v and v.howShown then UM.CloseHow() end
end
for _, name in ipairs({ "OpenCamp", "OpenMap", "OpenJournal", "ShowWelcome", "OpenGilly", "ShowMoved" }) do
  local f0 = UM[name]
  if f0 then
    UM[name] = function(...)
      local v = UM.v
      if v and v.goalsShown then UM.CloseGoals() end
      if v and v.howShown then UM.CloseHow() end
      return f0(...)
    end
  end
end
-- the hint line: Show me's words while a mark is on; nothing while a card covers the playfield
local hintNow0 = UM.HintNow
function UM.HintNow(v, m)
  if v and (v.goalsShown or v.howShown) then return "" end
  if v and v.mark and v.mark.hint and not (v.campShown or v.gillyShown or v.mapShown or v.journalShown) then return v.mark.hint end
  return hintNow0(v, m)
end
local press0 = UM.Press
function UM.Press(button)
  local v = UM.v
  if v and (v.goalsShown or v.howShown) then return false end
  return press0(button)
end
local hover0 = UM.UpdateHover
function UM.UpdateHover(force)
  local v = UM.v
  if v.goalsShown or v.howShown then
    if v.hoverOn then UM.HoverOff() end
    return
  end
  return hover0(force)
end
local wheel0 = UM.Wheel
function UM.Wheel(delta)
  local v = UM.v
  if v and v.goalsShown then UM.GoalsScroll((tonumber(delta) or 0) > 0 and -1 or 1); return end
  if v and v.howShown then return end
  return wheel0(delta)
end
-- How it works opens by itself once, on the first visit (after the card that says Gilly is new, or the welcome back card,
-- the next time)
local opened0 = UM.OnOpened
function UM.OnOpened(view)
  opened0(view)
  local v = UM.v
  local sv = v.m and v.m.sv
  if sv and not (sv.tips and sv.tips.how) and not v.movedShown and not v.welcomeShown then UM.OpenHow() end
end
local closed0 = UM.OnClosed
function UM.OnClosed(view)
  closed0(view)
  UM.CloseGoals()
  UM.CloseHow()
  UM.ClearMark()
end
-- (1.9.1, M5) the side panel's Here and Below lines moved into the block readout: a block of a layer's rock says how many
-- swings the layer below takes, when the line has room ("Sandstone, 4 swings, drops 1 Rough Stone. Below, Deadmines: 6-8 swings.")
UM.READOUT_BELOW_CHARS = 104
local readout0 = UM.Readout
function UM.Readout(m, r, c, lit)
  local out = readout0(m, r, c, lit)
  if r < 0 or out == "" or out == UM.UNSEEN then return out end
  local id = m.claim:Cell(r, c)
  local d = MN.BLOCKS[id]
  if not (d and d.kind == "rock" and MN.Diggable(id)) then return out end
  local L = m.claim:LayerAt(r, c)
  local below = MN.Layer(L + 1)
  if not below then return out end
  local a, b = UM.LayerSwings(L + 1, m:Power(L + 1))
  local line = UM.BelowLine(below, a, b)
  if #out + 2 + #line > UM.READOUT_BELOW_CHARS then return out end
  return out .. ". " .. line
end
-- First steps done: a float and a sound
UM.ON.firstdone = function(v, m, ev)
  local paid = tonumber(ev.a) or 0
  UM.Float(paid > 0 and string.format("First steps done: +%s TapCoins", TCF.Commas(paid)) or "First steps done", m.r - 1, m.c, UM.GOLDC, true)
  UM.Sound("ach")
  v.panelDirty = true
end
-- Gilly's card counts as meeting her (a cat already on the grass walks over without Go up)
local openGilly0 = UM.OpenGilly
function UM.OpenGilly(tab, key)
  local ok = openGilly0(tab, key)
  if ok then TCF:MineFirstNote("gilly") end
  return ok
end

---------------------------------------------------------------- test mode boosts (TestTools.lua)
if TCF.RegisterTestBoost then
  TCF.RegisterTestBoost("Mine", "minehowagain", "Mine: How it works opens again next time the mine opens", function(self)
    local sv = self:MineState()
    if type(sv.tips) == "table" then sv.tips.how = nil end
    return true
  end)
  TCF.RegisterTestBoost("Mine", "minegoalsopen", "Mine: All goals", function(self)
    UM.Open()
    return UM.OpenGoals()
  end)
end

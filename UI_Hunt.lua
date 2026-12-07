-- TapCatForever: The Rare Hunt (1.8.0), the Skinning mini-game's screen. A takeover view (the shared
-- scene kit, UI_ProfGames.lua) with four tabs: Hunt (the field), Camp (upgrades and the scouts),
-- Journal (the nine beasts and their trophies) and Season (Stars, Lodge Mastery and Patronage). The
-- rules are Hunt.lua, the field HuntField.lua, the data HuntData.lua; the Camp, Journal and Season
-- tabs are drawn by UI_HuntCamp.lua. Every texture is made once (pools); nothing is created while a
-- hunt runs.
--
-- API (TCF.UI.HUNT, called UIH below)
--   UIH.Open(tab)       opens the view (tab: "hunt", "camp", "journal", "season")
--   UIH.view            the takeover, once built     UIH.S   the Hunt scene's state (tests)
--   UIH.Start(opts)     starts a hunt of the chosen beast (opts.elder)
--   UIH.StartTrail()    starts a Cold Trail
--   UIH.Press(button) / UIH.Lift() / UIH.Step(dt) / UIH.Render(e)   (the mouse and the loop)
--   UIH.CursorOverride  fn() -> x, y in field units (tests)
--   UIH.CARD           The Rare Hunt's card in the Hunting Grounds (UI_ProfGames.lua UPG.ProfCards)
local ADDON, TCF = ...
local floor, min, max, abs, sqrt = math.floor, math.min, math.max, math.abs, math.sqrt
local sin, cos, pi = math.sin, math.cos, math.pi

TCF.UI = TCF.UI or {}
local UIH = TCF.UI.HUNT or {}
TCF.UI.HUNT = UIH
local ART = TCF.ART_PATH .. "hunt\\"
UIH.ART = ART
local PGART = TCF.ART_PATH .. "profgames\\"

local GOLD, GREY, GREEN, RED, PALE = { 1, 0.82, 0.2 }, { 0.7, 0.7, 0.7 }, { 0.45, 1, 0.45 }, { 1, 0.35, 0.3 }, { 0.92, 0.95, 1 }
local SCENE_W, SCENE_H = 640, 448
local FX, FY = 20, 62                 -- the field (600 x 320 field units, 1:1) in the scene
local FW, FH = 600, 320
UIH.FX, UIH.FY = FX, FY

local function H() return TCF.HUNT end
local function U() return TCF.UI end
local function big(n) return TCF.BigInt and TCF.BigInt(floor(n or 0)) or tostring(floor(n or 0)) end
local function hex(c) return string.format("|cff%02x%02x%02x", floor(c[1] * 255), floor(c[2] * 255), floor(c[3] * 255)) end
local function spoorIcon(size) return "|T" .. ART .. "spoor:" .. (size or 14) .. ":" .. (size or 14) .. "|t" end
UIH.SpoorIcon = spoorIcon
UIH.big, UIH.hex = big, hex

---------------------------------------------------------------- small widgets
local function tex(parent, layer, path, w, h)
  local t = parent:CreateTexture(nil, layer or "ARTWORK")
  if path then t:SetTexture(path) end
  if w then t:SetSize(w, h or w) end
  return t
end
-- place a texture's centre at (x, y) from the top left of its parent (y down)
local function at(t, x, y, rel)
  t:ClearAllPoints(); t:SetPoint("CENTER", rel or t:GetParent(), "TOPLEFT", x, -y)
end
local function setShown(f, on) if on then f:Show() else f:Hide() end end
UIH.tex, UIH.at, UIH.setShown = tex, at, setShown

-- the prints atlas: 4 x 2 cells of 64 (256 x 128); prints are drawn toes up
local PRINT_CELL = { paw = 0, claw = 1, foot = 2, dino = 3, drop = 4, hound = 5, bug = 6, snow = 7 }
local function cellCoords(i)
  local c, r = i % 4, floor(i / 4)
  local h = 0.5 / 256
  return c * 0.25 + h, (c + 1) * 0.25 - h, r * 0.5 + h * 2, (r + 1) * 0.5 - h * 2
end
-- toes pointing right (along the trail) or left (back the way it came: a raptor's decoy)
local function printCoords(t, cell, back)
  local l, r, top, b = cellCoords(cell)
  if back then t:SetTexCoord(r, top, l, top, r, b, l, b)
  else t:SetTexCoord(l, b, r, b, l, top, r, top) end
end
-- what the prints look like on each ground: dark on snow and sand, ember red in the Molten Core
local PRINT_TINT = {
  { 0.42, 0.26, 0.12 }, { 0.22, 0.2, 0.12 }, { 0.18, 0.14, 0.08 }, { 0.28, 0.34, 0.42 }, { 0.3, 0.38, 0.52 },
  { 0.24, 0.18, 0.1 }, { 0.45, 0.12, 0.18 }, { 1, 0.45, 0.2 }, { 0.45, 0.3, 0.14 },
}
local COVER = { "bush_sand", "bush_leaf", "bush_leaf", "bush_snow", "bush_snow", "bush_leaf", "bush_rock", "bush_rock", "bush_sand" }
UIH.COVER, UIH.PRINT_TINT = COVER, PRINT_TINT

---------------------------------------------------------------- the view
local view, S = nil, nil
UIH.S = nil

local TABS = {
  { key = "hunt",    name = "Hunt",    tip = "Track, stalk and skin a rare beast, or follow Cold Trails for Spoor." },
  { key = "camp",    name = "Camp",    tip = "Spend Spoor on the Hunting Camp's upgrades and collect what your scouts bring back." },
  { key = "journal", name = "Journal", tip = "The Hunter's Journal: the nine rare beasts, your best grades and your trophies." },
  { key = "season",  name = "Season",  tip = "Close a Season for Stars, earn Lodge Mastery and dress up your camp." },
}

local function curBeast()
  if not TCF:HuntOpen() then return H().BEASTS[1] end
  local st = TCF:HuntState()
  local b = H().BEAST_BY_KEY[st.sel or ""]
  if not b or not TCF:HuntBeastOpen(b) then b = H().BestBeast(TCF) end
  return b
end
UIH.CurBeast = curBeast

local function cursor()
  if UIH.CursorOverride then return UIH.CursorOverride() end
  local x, y, inside = TCF.UI.PG.CursorIn(S.field)
  return x, y, inside
end

---------------------------------------------------------------- the beast's 3D model
-- a light on the model: the old long form first, then the table form newer clients take (each beast
-- sets its own light, so an Albino's white light never stays on the next beast)
local function setLight(m, x, y, z, amb, ar, ag, ab, dif, dr, dg, db)
  if pcall(m.SetLight, m, true, false, x, y, z, amb, ar, ag, ab, dif, dr, dg, db) then return end
  pcall(m.SetLight, m, true, { omnidirectional = false, point = { x = x, y = y, z = z }, ambientIntensity = amb,
    ambientColor = { r = ar, g = ag, b = ab }, diffuseIntensity = dif, diffuseColor = { r = dr, g = dg, b = db } })
end
local function modelLoad(b, albino)
  local m = S.model
  S.modelBeast, S.modelAlbino = b and b.key, albino
  if not b then m:Hide(); S.beastIcon:Hide(); return end
  if m.ClearModel then pcall(m.ClearModel, m) end
  m:Show(); S.beastIcon:Hide()
  local ok = pcall(m.SetDisplayInfo, m, b.display)
  pcall(m.SetPortraitZoom, m, 0)
  pcall(m.SetCamDistanceScale, m, 1.35)
  pcall(m.SetPosition, m, 0, 0, 0)
  pcall(m.SetAnimation, m, 0)
  S.anim = 0
  -- an Albino is pale: a white light on the model (and a glow behind it)
  if albino then setLight(m, 0, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1)
  else setLight(m, 0, 1, -1, 0.7, 1, 1, 1, 0.8, 1, 1, 1) end
  S.beastIcon:SetTexture(TCF.Icon(b.icon))
  S.beastIcon:SetDesaturated(albino and true or false)
  S.modelCheck = ok and 0.6 or 0
  S.facing = nil
end
-- a display that loads no model shows the beast's icon instead
local function modelVerify(e)
  if not S.modelCheck then return end
  S.modelCheck = S.modelCheck - e
  if S.modelCheck > 0 then return end
  S.modelCheck = nil
  local okFile, file = pcall(S.model.GetModelFileID, S.model)
  if not okFile or not file then S.model:Hide(); S.beastIcon:Show() end
end
local function placeBeast(x, y, w, h)
  w, h = w or 170, h or 140
  -- (only when it moved: a re-anchor makes the client lay the frames out again)
  if S.bx == x and S.by == y and S.bw == w and S.bh == h then return end
  S.bx, S.by, S.bw, S.bh = x, y, w, h
  S.model:ClearAllPoints(); S.model:SetPoint("BOTTOM", S.field, "TOPLEFT", x, -(y + 10)); S.model:SetSize(w or 170, h or 140)
  S.beastIcon:ClearAllPoints(); S.beastIcon:SetPoint("BOTTOM", S.field, "TOPLEFT", x, -(y + 4)); S.beastIcon:SetSize(64, 64)
  S.glow:ClearAllPoints(); S.glow:SetPoint("CENTER", S.field, "TOPLEFT", x, -(y - 40))
end
local function face(v)
  if S.facing == v then return end
  S.facing = v
  pcall(S.model.SetFacing, S.model, v)
end
local function anim(a)
  if S.anim == a then return end
  S.anim = a
  pcall(S.model.SetAnimation, S.model, a)
end

---------------------------------------------------------------- the scene: what shows in each phase
local function hideAll()
  for _, p in ipairs(S.prints) do p.t:Hide(); p.wisp:Hide(); p.snow:Hide(); p.x:Hide() end
  for _, t in ipairs(S.pathT) do t:Hide() end
  for _, b in ipairs(S.bushes) do b:Hide() end
  for _, d in ipairs(S.escape) do d:Hide() end
  for _, d in ipairs(S.dots) do d:Hide() end
  for _, n in ipairs(S.nicks) do n:Hide() end
  S.cat:Hide(); S.mark:Hide(); S.bubble:Hide(); S.ring:Hide(); S.wind:Hide(); S.windText:Hide(); S.snare:Hide()
  S.half:Hide(); S.halfEdge:Hide(); S.halfShown = nil; S.frame:Hide(); S.hide:Hide(); S.knife:Hide(); S.start:Hide(); S.glow:Hide()
  S.scent:Hide(); S.idle:Hide()
  S.model:Hide(); S.beastIcon:Hide()
end

local function setBackground(b)
  S.bg:SetTexture(ART .. "bg_" .. (b and b.ground or 1))
end

-- the field before a hunt: the chosen beast on its ground, its tip and the buttons
local function showIdle()
  hideAll()
  S.shownPhase = nil
  local b = curBeast()
  setBackground(b)
  S.idle:Show()
  -- (loaded again every time: a model can come back empty after its frame was hidden)
  modelLoad(b, false)
  placeBeast(440, 290, 240, 200)
  face(-0.7); anim(0)
  S.idle.name:SetText(b.name)
  S.idle.zone:SetText(b.zone .. "  " .. hex(GREY) .. "(hunting ground " .. b.ground .. ")|r")
  S.idle.tip:SetText(b.tip)
  UIH.RefreshIdleButtons()
end
UIH.ShowIdle = function() if S then showIdle() end end

function UIH.RefreshIdleButtons()
  if not S then return end
  local b = curBeast()
  local open = TCF:HuntOpen()
  local ok, why = TCF:HuntCanStart(b.key, { elder = S.elder })
  if not open then
    local st = TCF:HuntState()
    ok, why = not st.freeTry, "Your free practice hunt is used."
  end
  S.idle.go:SetEnabled(ok and true or false)
  S.idle.go:SetText(open and (S.elder and "Elder hunt" or "Start the hunt") or "Free practice hunt")
  S.idle.why:SetText(ok and "" or (why or ""))
  setShown(S.idle.trail, open)
  S.idle.trail:SetEnabled((TCF:HuntReady()) and true or false)
end

local function drawPathPrints(h, cell, tint)
  local tr = h.trail
  for i, t in ipairs(S.pathT) do
    local p = tr.path[i + 1]
    if p then
      printCoords(t, cell, p.flip)
      t:SetVertexColor(tint[1], tint[2], tint[3]); t:SetAlpha(0.55)
      at(t, p.x, p.y); t:Show()
    else t:Hide() end
  end
end

-- a new step of prints (or a new trail): textures and tints, once per step
local function layoutPrints(h)
  local tr = h.trail
  local b = h.beast
  local cell = PRINT_CELL[b.print] or 0
  local tint = PRINT_TINT[b.ground] or PRINT_TINT[1]
  for i, o in ipairs(S.prints) do
    local p = tr.prints[i]
    o.p = p
    if p then
      printCoords(o.t, cell, p.flip)
      o.t:SetVertexColor(tint[1], tint[2], tint[3]); o.t:SetAlpha(1)
      o.t:SetSize(40, 40)
      at(o.t, p.x, p.y); at(o.wisp, p.x, p.y - 28); at(o.snow, p.x, p.y); at(o.x, p.x, p.y)
      o.x:Hide()
    else o.t:Hide(); o.wisp:Hide(); o.snow:Hide(); o.x:Hide() end
  end
  drawPathPrints(h, cell, tint)
  S.stepShown = tr.step
end

local function showTrack(h)
  hideAll()
  setBackground(h.beast)
  layoutPrints(h)
end

-- the beast's escape path, faintly, so the snare can go across it. Drawn from where the beast
-- stands now (a walker like King Mosh moves, and he flees from where he is)
local function drawEscape(s)
  if not s.snareOn then return end
  S.escX, S.escY = s.beast.x, s.beast.y
  for i, d in ipairs(S.escape) do
    local u = i / (#S.escape + 1)
    at(d, s.beast.x + (s.exit.x - s.beast.x) * u, s.beast.y + (s.exit.y - s.beast.y) * u)
    d:Show()
  end
end

local function showStalk(h)
  hideAll()
  setBackground(h.beast)
  local s = h.stalk
  local cover = ART .. (COVER[h.beast.ground] or "bush_leaf")
  for i, o in ipairs(S.bushes) do
    local bu = s.bushes[i]
    if bu then
      o:SetTexture(cover); o:SetSize(bu.r * 2.3, bu.r * 2.3)
      at(o, bu.x, bu.y - bu.r * 0.2); o:Show()
    else o:Hide() end
  end
  modelLoad(h.beast, h.albino and true or false)   -- (again every time, as on the idle field)
  setShown(S.glow, h.albino)
  S.cat:Show(); S.mark:Show()
  drawEscape(s)
end

local function showSkin(h)
  hideAll()
  setBackground(h.beast)
  S.frame:Show()
  local c = h.beast.pelt
  if h.albino then c = PALE end
  S.hide:SetVertexColor(c[1], c[2], c[3]); S.hide:Show()
  local sk = h.skin
  -- the dotted cut line, one dot every 7 units
  local n, s = 0, 0
  while s <= sk.len and n < #S.dots do
    n = n + 1
    local d = S.dots[n]
    d.s = s
    local x, y = sk:PointAt(s)
    at(d, x, y); d:SetColorTexture(0.18, 0.1, 0.05, 0.85); d:SetSize(3, 3); d:Show()
    s = s + 7
  end
  S.ndots = n
  S.cutShown = -1
  S.slipSeen = sk.slips or 0
  S.knife:Show(); S.start:Show()
end

local function showPhase(h)
  if not h then showIdle(); return end
  if h.phase == "track" then showTrack(h)
  elseif h.phase == "stalk" then showStalk(h)
  elseif h.phase == "skin" then showSkin(h) end
  S.shownPhase = h.phase
end

---------------------------------------------------------------- starting and finishing
local function clearResult()
  S.result:Hide(); S.stamp:Hide(); S.res = nil; S.resultAt = nil
end

function UIH.Start(opts)
  if not S then return nil end
  opts = opts or {}
  if S.h and not S.h.done then return nil, "Finish this hunt first." end
  local practice = not TCF:HuntOpen()
  local b = curBeast()
  local h, why = TCF:HuntStart(b.key, { elder = (not practice) and (opts.elder or S.elder) or nil, practice = practice or nil,
    reach = 1 / (UIH.uiK or 1) })
  if not h then
    if why then S.floats:Add(why, FW / 2, FH / 2, GREY) end
    return nil, why
  end
  clearResult()
  S.h, S.cls, S.holding, S.trailRes = h, TCF.db and TCF.db.class, false, nil
  showPhase(h)
  local sub = h.practice and "A free practice hunt: nothing is paid" or (h.albino and "An Albino. Double Spoor, leather and gold" or "Follow the freshest prints")
  S.banner:Play(h.albino and ("Albino " .. h.beast.name) or h.beast.name, sub, h.albino and PALE or GOLD)
  if h.albino then S.parts:Emit(FW / 2, FH / 2, 18, "sparkle", { color = PALE }) end
  TCF:PGSound("click", 2)
  UIH.RefreshSide()
  return h
end

function UIH.StartTrail()
  if not S then return nil end
  if S.h and not S.h.done then return nil, "Finish this hunt first." end
  local ct, why = TCF:HuntTrailStart()
  if not ct then
    if why then S.floats:Add(why, FW / 2, FH / 2, GREY) end
    return nil, why
  end
  clearResult()
  S.h, S.cls, S.holding = ct, TCF.db and TCF.db.class, false
  showPhase(ct)
  UIH.RefreshSide()
  return ct
end

local OUTCOME = {
  fled = { "It got away", "The beast noticed you and fled." },
  time = { "It got away", "The hunt clock ran out." },
}

local function finish()
  local h = S.h
  S.holding = false
  if h.cold then
    local res = TCF:HuntTrailFinish(h)
    S.trailRes = res
    if res.lost then
      S.banner:Play("The trail went cold", "Click the field for the next Cold Trail", GREY)
    else
      local g = H().GRADE_BY_KEY[res.word] or H().GRADES[3]
      local last = h.trail.path[#h.trail.path]
      S.floats:Add("+" .. big(res.spoor) .. " Spoor", last.x, last.y - 20, GOLD, true)
      S.parts:Emit(last.x, last.y, 10, "sparkle", { size = 0.8 })
      local sub = res.streakOn and string.format("Streak %d. Click the field for the next Cold Trail", res.streakN or 0) or "Click the field for the next Cold Trail"
      S.banner:Play(g.name .. " trail", sub, g.color)
      TCF:PGSound("loot", 3)
    end
    UIH.RefreshSide()
    return
  end
  local res = TCF:HuntFinish(h)
  S.res = res
  if not res then return end
  if res.grade then
    S.stamp:Play(res.grade, S.parts)
    S.parts:Emit(FW / 2, FH / 2, 16, "coins", { power = 0.8 })
    if res.grade.key == "perfect" then S.parts:Emit(FW / 2, FH / 2, 24, "sparkle"); TCF:PGSound("level", 1) else TCF:PGSound("loot", 2) end
  else
    S.shake:Kick(5, 0.3)
    TCF:PGSound("click", 2)
  end
  -- (the card waits for the grade stamp and its burst, which play on the field under it)
  UIH.ShowResult(res, res.grade and 0.9 or 0.3)
  UIH.RefreshSide()
end
UIH.Finish = function() if S and S.h and not S.h.done then finish() end end

-- the result card after a hunt
function UIH.ShowResult(res, delay)
  local O = S.result
  local b = res.beast
  local name = (res.albino and "Albino " or "") .. b.name .. (res.elder and " (Elder)" or "")
  if res.grade then
    local g = res.grade
    O.grade:SetText(string.format("%s%s|r  %s", hex(g.color), g.name, name))
    O.stats:SetText(string.format("Trail %d%%, stalk %d%%, cut %d%%.%s  %s.",
      floor(min(1, (res.track or 0)) * 100 + 0.5), floor((res.stalk or 0) * 100 + 0.5), floor((res.cut or 0) * 100 + 0.5),
      res.outcome == "snared" and " Caught in your snare." or "", g.word))
  else
    local o = OUTCOME[res.outcome] or OUTCOME.time
    O.grade:SetText(string.format("%s%s|r  %s", hex(GREY), o[1], name))
    local taught = not res.practice and (res.spoor or 0) > 0
    O.stats:SetText(o[2] .. (taught and " The lead is spent, but the trail still taught you something." or (res.practice and "" or " The lead is spent.")))
  end
  local nl, slots = #res.lines, #O.lines
  for i, fs in ipairs(O.lines) do
    local l = res.lines[i]
    if i == slots and nl > slots then
      fs:SetText(string.format("...and %d more", nl - slots + 1)); fs:Show()
    elseif l then fs:SetText(l); fs:Show()
    else fs:SetText(""); fs:Hide() end
  end
  if nl == 0 then O.lines[1]:SetText(res.practice and "A practice hunt: nothing is paid for it." or "Nothing this time."); O.lines[1]:Show() end
  -- the second button: another hunt when one can start, else a Cold Trail (no lead or hunt needed)
  local can = TCF:HuntCanStart(curBeast().key, { elder = S.elder })
  if can then O.again.trail = nil; O.again:SetText("Hunt again"); O.again:Show()
  elseif TCF:HuntReady() then O.again.trail = true; O.again:SetText("Cold Trail"); O.again:Show()
  else O.again.trail = nil; O.again:Hide() end
  if delay and delay > 0 then S.resultAt = delay; O:Hide() else S.resultAt = nil; O:Open() end
end

---------------------------------------------------------------- the mouse
local function printAt(x, y)
  local tr = S.h and S.h.trail
  if not (tr and x) then return nil end
  local best, bd = nil, 26 / (UIH.uiK or 1)   -- (26 on the screen, also when the view is scaled down)
  for i, p in ipairs(tr.prints) do
    if p.seen and not p.wrong then
      local d = sqrt((p.x - x) ^ 2 + (p.y - y) ^ 2)
      if d < bd then best, bd = i, d end
    end
  end
  return best
end

function UIH.Press(button)
  if not S then return false end
  local h = S.h
  local x, y = cursor()
  if not h or h.done then
    -- after a Cold Trail, a click on the field follows the next one
    if S.trailRes and not S.result:IsShown() then return UIH.StartTrail() and true or false end
    return false
  end
  if not x then return false end
  if h.phase == "track" then
    local i = printAt(x, y)
    if not i then return false end
    local p = h.trail.prints[i]
    local r = h.trail:Click(i)
    if r == "right" then
      S.parts:Emit(p.x, p.y, 6, "dust", { color = { 0.8, 0.7, 0.5 } })
      if h.trail:Done() then S.floats:Add(h.cold and "Found it" or "The trail ends here", p.x, p.y - 20, GREEN)
      else S.floats:Add("On the trail", p.x, p.y - 20, GREEN) end
      TCF:PGSound("click", 6)
      layoutPrints(h)
    elseif r == "wrong" then
      S.shake:Kick(4, 0.2)
      S.floats:Add(string.format("Old trail  -%d s", H().WRONG_SECS), p.x, p.y - 20, RED)
      local o = S.prints[i]
      o.t:SetAlpha(0.35); o.x:Show()
    end
    return r ~= nil
  elseif h.phase == "stalk" then
    local s = h.stalk
    if button == "RightButton" then
      if s:SetSnare(x, y) then
        at(S.snare, s.snarePos.x, s.snarePos.y); S.snare:Show()
        S.floats:Add("Snare set", x, y - 16, GREEN)
        return true
      end
      return false
    end
    local r = s:Pounce(x, y)
    if r == "pounce" then
      S.parts:Emit(s.beast.x, s.beast.y - 30, 14, "dust", { color = { 0.85, 0.75, 0.55 } })
      S.shake:Kick(6, 0.3)
      TCF:PGSound("loot", 3)
      return true
    elseif r == "far" then
      S.floats:Add("Too far. Creep into the paw mark first", s.beast.x - 80, s.beast.y - 90, RED)
      return true
    end
    S.holding = true
    return true
  elseif h.phase == "skin" then
    if h.skin:Press(x, y) then S.holding = true; S.start:Hide(); return true end
    S.floats:Add("Start the cut where the knife waits", x, y - 14, GREY)
    return false
  end
  return false
end
function UIH.Lift()
  if not S then return end
  local h = S.h
  if h and not h.done and h.phase == "skin" and h.skin then h.skin:Release() end
  S.holding = false
end

---------------------------------------------------------------- the loop
function UIH.Step(dt)
  if not (S and S.h) or S.h.done then return end
  local h = S.h
  local x, y = cursor()
  if h.phase == "track" then
    local tr = h.trail
    if tr.style.dark and x then tr:Reveal(x, y) end
    tr:Hover(x and printAt(x, y) or nil, dt)
  elseif h.phase == "stalk" then
    local c, k = h.stalk.cat, UIH.uiK or 1
    -- (a view scaled down: the cursor's distance on the screen sets the pace, as at full size)
    if x and k < 1 then x, y = c.x + (x - c.x) * k, c.y + (y - c.y) * k end
    if S.holding and x then h.stalk:Lead(x, y, dt) else h.stalk:Lead(nil) end
  elseif h.phase == "skin" then
    local sk = h.skin
    if sk.holding and x then sk:Move(x, y) end
    if (sk.slips or 0) ~= (S.slipSeen or 0) then
      -- the knife slipped off the line: say so where the cut stopped
      S.slipSeen = sk.slips
      local px, py = sk:PointAt(sk.progress)
      S.floats:Add("The knife slipped. Press where you stopped", px, py - 26, RED)
      S.parts:Emit(px, py, 6, "dust", { color = { 0.9, 0.3, 0.25 } })
      S.shake:Kick(3, 0.2)
      TCF:PGSound("click", 3)
    end
    if not sk.holding then S.holding = false end
  end
  local before = h.phase
  local changed = H().Step(h, dt)
  if changed then
    if changed == "stalk" then
      S.banner:Play("Stalk", "Hold the mouse to creep. Keep the cursor close to move quietly", GOLD)
      S.holding = false
      showPhase(h)
    elseif changed == "skin" then
      S.banner:Play("Skin it", "Press on the knife and follow the dotted line", GOLD)
      S.holding = false
      showPhase(h)
    elseif changed == "over" then
      if before == "stalk" and h.outcome == "fled" then
        S.parts:Emit(h.stalk.beast.x, h.stalk.beast.y, 16, "dust", { color = { 0.8, 0.7, 0.5 } })
      end
      finish()
    end
  end
end

local function alertColor(a)
  if a < 0.5 then return 0.4 + a, 0.9, 0.35 end
  return 1, 0.9 - (a - 0.5) * 1.3, 0.3
end

local SCENT_BACK = {}   -- "Fresh, pointing back" and the others, built once
local function scentWord(word, back)
  if not back then return word end
  local w = SCENT_BACK[word]
  if not w then w = word .. ", pointing back"; SCENT_BACK[word] = w end
  return w
end

local function renderTrack(h, e)
  local tr = h.trail
  if S.stepShown ~= tr.step then layoutPrints(h) end
  local snow = tr.style.snow
  local tint = PRINT_TINT[h.beast.ground] or PRINT_TINT[1]
  local hoverRead, hoverP
  for i, o in ipairs(S.prints) do
    local p = o.p
    if p then
      setShown(o.t, p.seen)
      local rd = tr:Reading(i)
      if rd and not p.wrong then
        -- the scent: a wisp that rises higher and whiter the fresher the print smells
        local k = max(0, min(1, (rd - 0.1) / 0.9))
        o.wisp:SetAlpha(0.15 + 0.85 * k * (0.8 + 0.2 * sin(S.t * 6 + i)))
        o.wisp:SetSize(28, 26 + 34 * k)
        at(o.wisp, p.x, p.y - 18 - 17 * k)
        o.wisp:SetVertexColor(0.75 + 0.25 * k, 1, 0.75 + 0.25 * k)
        o.wisp:Show()
      else o.wisp:Hide() end
      if snow and p.seen then
        o.snow:SetAlpha(min(0.85, tr.stepT / 6)); o.snow:Show()
      else o.snow:Hide() end
      -- Tracker's Instinct: the freshest print shimmers after a while
      if tr.shimmer and p.correct and p.seen then
        local k = 0.5 + 0.5 * sin(S.t * 8)
        o.t:SetVertexColor(tint[1] + (1 - tint[1]) * k, tint[2] + (0.9 - tint[2]) * k, tint[3] + (0.4 - tint[3]) * k)
      elseif not p.wrong then o.t:SetVertexColor(tint[1], tint[2], tint[3]) end
      local hov = tr.hover == i
      o.t:SetSize(hov and 46 or 40, hov and 46 or 40)
      if hov then hoverRead, hoverP = rd, p end
    end
  end
  if hoverP then
    local word
    if not hoverRead then word = "Sniffing..."
    elseif hoverRead >= 0.85 then word = "Very fresh"
    elseif hoverRead >= 0.7 then word = "Fresh"
    elseif hoverRead >= 0.45 then word = "Old"
    else word = "Stale" end
    word = scentWord(word, hoverP.flip and hoverRead)
    if word ~= S.lastScent then S.scent:SetText(word); S.lastScent = word end
    at(S.scent, hoverP.x, hoverP.y + 30); S.scent:Show()
  else S.scent:Hide() end
end

local function renderStalk(h, e)
  local s = h.stalk
  local b = s.beast
  placeBeast(b.x, b.y, 170, 140)
  if s.snareOn and (S.escX ~= b.x or S.escY ~= b.y) then drawEscape(s) end   -- (it walks: the path moves with it)
  -- the beast turns toward the cat when it looks (or walks)
  local looking = s.state == "look" or s.state == "walk"
  face(looking and -1.1 or 0.9)
  anim(s.state == "walk" and 4 or 0)
  if h.albino then S.glow:SetAlpha(0.5 + 0.2 * sin(S.t * 3)) end
  -- the cat (two frames while it moves, mirrored when it creeps left)
  local moving = s.speed > H().STILL
  S.catFrame = moving and ((S.catFrame or 0) + e * 8) or 0
  local fr = floor(S.catFrame) % 2
  local left = s.target.x < s.cat.x - 0.5
  local l0, r0 = fr * 0.5, fr * 0.5 + 0.5
  if left then S.cat:SetTexCoord(r0, l0, 0, 1) else S.cat:SetTexCoord(l0, r0, 0, 1) end
  at(S.cat, s.cat.x, s.cat.y - 24)
  S.cat:SetAlpha(s:Hidden() and 0.55 or 1)
  -- the paw mark to pounce from
  local k = 0.85 + 0.15 * sin(S.t * 5)
  S.mark:SetSize(s.mark.r * 2 * k, s.mark.r * 2 * k)
  at(S.mark, s.mark.x, s.mark.y)
  if s:InMark() then S.mark:SetVertexColor(0.4, 1, 0.45) else S.mark:SetVertexColor(1, 0.9, 0.6) end
  -- "?" while it gets ready to look, "!" while it looks (or walks, or senses)
  if s.state == "warn" then
    S.bubble:SetTexCoord(0.5, 1, 0, 1); S.bubble:Show()
  elseif looking or s.state == "pulse" then
    S.bubble:SetTexCoord(0, 0.5, 0, 1); S.bubble:Show()
  else S.bubble:Hide() end
  at(S.bubble, b.x + 26, b.y - 128)
  -- two heads: the half they watch glows red, and during the warning the half they turn to next
  -- flashes, so you can cross over in time
  local heads = s.style.heads and (s.state == "look" or s.state == "warn")
  if heads then
    local half = s.watch
    if s.state == "warn" then half = (half == "top") and "bottom" or "top" end
    if half ~= S.halfShown then
      S.halfShown = half
      local top = half == "top" and (H().LANE_TOP - 10) or H().LANE_MID
      S.half:ClearAllPoints(); S.half:SetPoint("TOPLEFT", S.field, "TOPLEFT", 0, -top)
      S.half:SetSize(FW, H().LANE_MID - H().LANE_TOP + 10)
      S.halfEdge:ClearAllPoints()
      S.halfEdge:SetPoint("TOPLEFT", S.field, "TOPLEFT", 0, -(half == "top" and (H().LANE_MID - 2) or H().LANE_MID))
    end
    local a = s.state == "look" and 0.34 or (0.12 + 0.14 * (0.5 + 0.5 * sin(S.t * 18)))
    S.half:SetAlpha(a / 0.34); S.halfEdge:SetAlpha(s.state == "look" and 1 or 0.5 + 0.5 * sin(S.t * 18))
    S.half:Show(); S.halfEdge:Show()
  else S.half:Hide(); S.halfEdge:Hide(); S.halfShown = nil end
  -- the sensing ring
  if s.state == "pulse" and s.ring then
    local r = max(1, s.ring)
    S.ring:SetSize(r * 2, r * 2); at(S.ring, b.x, b.y)
    S.ring:SetAlpha(max(0, 0.8 - r / 900)); S.ring:Show()
  else S.ring:Hide() end
  -- the wind: the downwind half
  if s.windOn then
    local y = s.wind == "top" and (H().LANE_TOP + 14) or (H().LANE_BOT - 6)
    at(S.wind, 300, y); at(S.windText, 300, y + 18)
    S.wind:SetAlpha(0.6 + 0.3 * sin(S.t * 3)); S.wind:Show(); S.windText:Show()
  end
  local r1, g1, b1 = alertColor(s.alert)
  S.alertFill:SetWidth(max(1, 176 * s.alert)); S.alertFill:SetVertexColor(r1, g1, b1)
end

local function renderSkin(h, e)
  local sk = h.skin
  if S.cutShown ~= sk.progress then
    S.cutShown = sk.progress
    for i = 1, S.ndots or 0 do
      local d = S.dots[i]
      if d.s <= sk.progress then d:SetColorTexture(0.75, 0.15, 0.1, 1); d:SetSize(5, 5)
      else d:SetColorTexture(0.18, 0.1, 0.05, 0.85); d:SetSize(3, 3) end
    end
  end
  for i, n in ipairs(S.nicks) do
    local q = sk.nicks[i]
    if q then at(n, q.x, q.y); n:Show() else n:Hide() end
  end
  local x, y
  if sk.holding then x, y = sk.lx, sk.ly else x, y = sk:PointAt(sk.progress) end
  S.knife:ClearAllPoints(); S.knife:SetPoint("TOPLEFT", S.field, "TOPLEFT", x - 36, -(y - 4))
  if not sk.holding then
    local p = 0.5 + 0.5 * sin(S.t * 4)
    local px, py = sk:PointAt(sk.progress)
    S.start:SetSize(26 + 10 * p, 26 + 10 * p); S.start:SetAlpha(0.5 + 0.5 * p); at(S.start, px, py); S.start:Show()
  else S.start:Hide() end
end

function UIH.Render(e)
  if not S then return end
  S.parts:Update(e); S.floats:Update(e); S.banner:Update(e)
  local dx, dy = S.shake:Update(e)
  dx, dy = dx or 0, dy or 0
  if dx ~= S.fdx or dy ~= S.fdy then
    -- (only while it shakes: a re-anchor lays out everything on the field again)
    S.fdx, S.fdy = dx, dy
    S.field:ClearAllPoints(); S.field:SetPoint("TOPLEFT", S.scene, "TOPLEFT", FX + dx, -FY + dy)
  end
  S.t = (S.t or 0) + e
  if S.resultAt then
    S.resultAt = S.resultAt - e
    if S.resultAt <= 0 then S.resultAt = nil; S.result:Open() end
  end
  modelVerify(e)
  local h = S.h
  if h and not h.done then
    if S.shownPhase ~= h.phase then showPhase(h) end
    if h.phase == "track" then renderTrack(h, e)
    elseif h.phase == "stalk" then renderStalk(h, e)
    elseif h.phase == "skin" then renderSkin(h, e) end
  end
  UIH.RefreshHud()
end

local PHASE_HINT = {
  track = "Move over the prints: the cat sniffs each one and a wisp of scent rises, stronger the fresher it is. Click the freshest print that points ahead.",
  stalk = "Hold the mouse to creep toward the cursor, slow and close. Freeze when it looks. Reach the paw mark, then click the beast to pounce.",
  skin = "Press on the knife and drag along the dotted line to its end. Stray off the line and you nick the hide. Stray far and the knife slips: press again where the cut stopped, the clock keeps running.",
}

function UIH.RefreshHud()
  local h = S.h
  local live = h and not h.done
  setShown(S.hud, live)
  if not live then
    local hint = ""
    if S.trailRes and not S.result:IsShown() then
      hint = S.trailRes.streakOn and "Click the field for the next Cold Trail. Start it within a minute to keep your Trail Streak." or "Click the field for the next Cold Trail."
    end
    if hint ~= S.lastHint then S.hint:SetText(hint); S.lastHint = hint end
    return
  end
  if h ~= S.nameHunt then
    S.nameHunt = h
    S.hudName:SetText(h.cold and "Cold Trail" or ((h.albino and "Albino " or "") .. h.beast.name .. (h.elder and " (Elder)" or "") .. (h.practice and " (practice)" or "")))
  end
  -- (the strings are built only when the step, the percent or the whole second changes)
  local pk
  if h.phase == "track" then pk = min(h.trail.step, h.trail.steps)
  elseif h.phase == "skin" then pk = 1000 + floor(h.skin:Completion() * 100)
  else pk = h.phase end
  if pk ~= S.lastPhaseKey or h ~= S.lastHudHunt then
    S.lastPhaseKey, S.lastHudHunt = pk, h
    S.hudPhase:SetText(h.phase == "track" and string.format("Track  %d / %d", pk, h.trail.steps)
      or h.phase == "stalk" and "Stalk" or h.phase == "skin" and string.format("Skin  %d%%", pk - 1000) or "")
  end
  local left = H().Left(h)
  local frac = left / max(1, h.total)
  S.timeFill:SetWidth(max(1, 196 * frac))
  local warn = frac < 0.25
  S.timeFill:SetVertexColor(warn and 1 or 0.45, warn and 0.4 or 0.85, warn and 0.35 or 0.5)
  local secs = math.ceil(left)
  if secs ~= S.lastSecs then S.hudTime:SetText(string.format("%d s", secs)); S.lastSecs = secs end
  setShown(S.alertBox, h.phase == "stalk")
  -- the hint changes with the hunt, its phase and a snare still to set: built only then
  local snareDue = h.phase == "stalk" and h.stalk.snareOn and not h.stalk.snarePos and true or false
  if h == S.hintHunt and h.phase == S.hintPhase and snareDue == S.hintSnare then return end
  S.hintHunt, S.hintPhase, S.hintSnare = h, h.phase, snareDue
  local hint = PHASE_HINT[h.phase] or ""
  if h.phase == "track" then
    local st = h.trail.style
    if st.dark then hint = "Bats leave no prints: move over the ground and the cat sniffs out the hidden drops near the cursor. Click the freshest." end
    if st.snow then hint = hint .. " Snow fills the prints: choose quickly." end
    if st.decoy then hint = hint .. " Raptors leave decoys that point back." end
  elseif h.phase == "stalk" then
    local s = h.stalk
    if s.style.heads then hint = hint .. " Two heads: stay out of the red half. The other half flashes just before they switch."
    elseif s.style.walker then hint = hint .. " When he stomps toward you, be in a bush."
    elseif s.style.pulse then hint = hint .. " Hold still as the sensing ring passes." end
    if snareDue then hint = hint .. " Right-click to set your snare across the dotted escape path." end
  end
  if hint ~= S.lastHint then S.hint:SetText(hint); S.lastHint = hint end
end

---------------------------------------------------------------- the Hunt side panel
function UIH.RefreshSide()
  if not S then return end
  local st = TCF:HuntState()
  local open = TCF:HuntOpen()
  local side = S.side
  side.spoor:SetText(spoorIcon(16) .. " " .. big(st.spoor) .. " Spoor")
  setShown(side.pips, open); setShown(side.leadsT, open); setShown(side.left, open)
  if open then
    side.pips:Refresh()
    side.left:SetText(string.format("Hunts today: %d of %d left", TCF:HuntsLeft(), H().HUNTS_DAY))
  end
  local sel = curBeast()
  for i, r in ipairs(side.rows) do
    local b = H().BEASTS[i]
    local ok = (open and TCF:HuntBeastOpen(b)) or (not open and i == 1)
    r.icon:SetDesaturated(not ok)
    local j = st.journal[b.key]
    local g = j and j.best and H().GRADES[j.best]
    r.label:SetText((ok and "" or "|cff777777") .. b.name)
    r.grade:SetText(g and (hex(g.color) .. g.name .. "|r") or "")
    setShown(r.sel, sel.key == b.key)
  end
  local elderOk = open and st.mastery >= 10
  setShown(side.elder, elderOk)
  if not elderOk then S.elder = nil end
  side.elder:SetText(S.elder and "Elder Trail: on" or "Elder Trail: off")
  local busy = S.h and not S.h.done
  side.go:SetEnabled(not busy)
  side.go:SetText(open and (S.elder and "Start an Elder hunt" or "Start the hunt") or "Free practice hunt")
  setShown(side.trail, open)
  side.trail:SetEnabled(not busy and (TCF:HuntReady()) and true or false)
  local info
  if not open then
    info = st.freeTry and "Your free practice hunt is used." or "One free practice hunt of Humar the Pridelord. It pays nothing, it's to see how it feels."
  else
    info = string.format("Albino chance %d%%.  Perfect Pelts %d / %d.", floor(H().AlbinoChance(st) * 100 + 0.5), st.pelts, H().PELT_MAX)
    local pn = S.packNote or 0
    if pn > 0 then info = info .. string.format("\nYour pack hunted %d lead%s while you were away.", pn, pn == 1 and "" or "s") end
  end
  side.info:SetText(info)
  if S.idle:IsShown() then UIH.RefreshIdleButtons() end
end

local function buildSide(parent)
  local Ui = U()
  local side = Ui.Panel(parent, 222, SCENE_H, 0.92)
  side:SetPoint("TOPLEFT", SCENE_W + 8, 0)
  S.side = side
  side.spoor = Ui.Text(side, "GameFontHighlight", "", "LEFT"); side.spoor:SetPoint("TOPLEFT", 12, -10)
  local sp = CreateFrame("Frame", nil, side); sp:SetSize(200, 18); sp:SetPoint("TOPLEFT", 10, -8); sp:EnableMouse(true)
  Ui.Tip(sp, function(tt)
    local st = TCF:HuntState()
    tt:AddLine("Spoor", 1, 0.82, 0)
    tt:AddLine("The Hunting Camp's currency: tracks, tufts and droppings your cat learns to read. Hunts and Cold Trails bring it, your scouts too. Spend it on the Camp tab.", 1, 1, 1, true)
    tt:AddLine(string.format("This Season: %s. Spoor multiplier x%.2f.", big(st.season), H().Mult(TCF, st) * H().KN(st)), 0.8, 0.8, 0.8, true)
  end)
  side.leadsT = Ui.Text(side, "GameFontNormal", "Leads", "LEFT"); side.leadsT:SetPoint("TOPLEFT", 12, -36)
  local function leadsTip(tt)
    local n, mx, nextIn = TCF:HuntLeads()
    tt:AddLine("Leads", 1, 0.82, 0)
    tt:AddLine(string.format("%d of %d. A hunt needs a lead: with none left there is no hunt until the next one comes. A new lead comes every 3 hours, also while you're away, and a rare find you skin by hand brings one too.", n, mx), 1, 1, 1, true)
    if n > mx then tt:AddLine("You have more stored than you can hold now. They stay until you hunt them, but no new lead comes until you're under the limit.", 0.8, 0.8, 0.8, true) end
    tt:AddLine(string.format("You hunt %d times a day at most. Cold Trails need no lead and have no limit.", H().HUNTS_DAY), 0.8, 0.8, 0.8, true)
    if n < mx then tt:AddLine("Next lead in " .. TCF.PG.Clock(nextIn) .. ".", 0.6, 1, 0.6) end
  end
  local lt = CreateFrame("Frame", nil, side); lt:SetSize(200, 30); lt:SetPoint("TOPLEFT", 10, -32); lt:EnableMouse(true)
  Ui.Tip(lt, leadsTip)
  side.pips = TCF.UI.PG.ChargePips(side, function() return TCF:HuntLeads() end, { full = "All leads ready", tip = leadsTip })
  side.pips:SetPoint("TOPLEFT", 62, -34)
  side.left = Ui.Text(side, "GameFontHighlightSmall", "", "LEFT"); side.left:SetPoint("TOPLEFT", 12, -66)
  -- the nine beasts
  side.rows = {}
  for i, b in ipairs(H().BEASTS) do
    local r = CreateFrame("Button", nil, side)
    r:SetSize(198, 24); r:SetPoint("TOPLEFT", 12, -84 - (i - 1) * 25)
    local bg = tex(r, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(1, 1, 1, 0.05)
    r.sel = tex(r, "BORDER"); r.sel:SetAllPoints(); r.sel:SetColorTexture(1, 0.82, 0.2, 0.2)
    r.icon = tex(r, "ARTWORK", TCF.Icon(b.icon), 20, 20); r.icon:SetPoint("LEFT", 2, 0); r.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    r.label = Ui.Text(r, "GameFontHighlightSmall", "", "LEFT"); r.label:SetPoint("LEFT", 26, 0); r.label:SetWidth(118)
    if r.label.SetWordWrap then r.label:SetWordWrap(false) end
    r.grade = Ui.Text(r, "GameFontHighlightSmall", "", "RIGHT"); r.grade:SetPoint("RIGHT", -4, 0)
    r:SetHighlightTexture("Interface\\Buttons\\UI-Listbox-Highlight2", "ADD")
    r.b = b
    r:SetScript("OnClick", function(self)
      if S.h and not S.h.done then return end
      if not TCF:HuntOpen() then return end
      local ok, why = TCF:HuntBeastOpen(self.b)
      if not ok then TCF:Print(why); return end
      TCF:HuntState().sel = self.b.key
      TCF:PlaySound("click")
      S.trailRes = nil; S.h = nil
      clearResult()
      showIdle(); UIH.RefreshSide()
    end)
    Ui.Tip(r, function(tt, self)
      local x = self.b
      tt:AddLine(x.name, 1, 0.82, 0)
      tt:AddLine(x.zone .. ", hunting ground " .. x.ground, 0.8, 0.8, 0.8)
      tt:AddLine(x.lore, 1, 1, 1, true)
      tt:AddLine(x.tip, 0.6, 1, 0.6, true)
      local ok, why = TCF:HuntBeastOpen(x)
      if not ok and TCF:HuntOpen() then tt:AddLine(why, 1, 0.4, 0.4, true) end
      tt:AddLine(string.format("A Perfect hunt gives %s, once per account.", x.trophy.name), 0.75, 0.55, 1, true)
    end)
    side.rows[i] = r
  end
  local y = -84 - 9 * 25 - 6
  side.elder = Ui.Button(side, "Elder Trail: off", 196, 20, function()
    if S.h and not S.h.done then return end
    S.elder = not S.elder or nil
    TCF:PlaySound("click"); UIH.RefreshSide()
  end)
  side.elder:SetPoint("TOPLEFT", 12, y)
  Ui.Tip(side.elder, function(tt)
    tt:AddLine("Elder Trails", 1, 0.82, 0)
    tt:AddLine("An elder of the beast: a longer trail with one more print to choose from, quicker looks, a tighter cut line and three times the Spoor. Your Journal keeps a separate best grade for elders.", 1, 1, 1, true)
  end)
  side.go = Ui.Button(side, "Start the hunt", 196, 24, function() UIH.Start() end)
  side.go:SetPoint("TOPLEFT", 12, y - 24)
  Ui.Tip(side.go, function(tt)
    tt:AddLine("A hunt", 1, 0.82, 0)
    tt:AddLine("Three phases on one clock: Track the beast, Stalk it unseen, then Skin it along the cut line. The grade decides the pay.", 1, 1, 1, true)
    tt:AddLine("Pays Spoor, Trade Gold (seconds of your cat's own skinning income, 1,200 a day), leather of the beast's ground and Hide and Hunt Lodge reputation. A Pristine or Perfect hunt can find a rare hide, and a Perfect gives a Perfect Pelt and the beast's trophy.", 0.8, 0.8, 0.8, true)
    tt:AddLine("After you sell your business, a beast you reached stays open, but its leather is never better than one ground past the best you own again.", 0.6, 0.6, 0.6, true)
  end)
  side.trail = Ui.Button(side, "Follow a Cold Trail", 196, 22, function() UIH.StartTrail() end)
  side.trail:SetPoint("TOPLEFT", 12, y - 50)
  Ui.Tip(side.trail, function(tt)
    tt:AddLine("Cold Trails", 1, 0.82, 0)
    tt:AddLine("A quick trail of any beast you have reached: the Track phase only, 40 seconds. Pays Spoor only, as often as you like. Your best Cold Trail pace sets how much your Camp Scouts can bring back.", 1, 1, 1, true)
  end)
  side.info = Ui.Text(side, "GameFontHighlightSmall", "", "LEFT"); side.info:SetPoint("TOPLEFT", 12, y - 78); side.info:SetWidth(198)
  side.info:SetTextColor(0.9, 0.85, 0.7)
end

---------------------------------------------------------------- the Hunt scene
local function buildHunt(page)
  local Ui = U()
  S = { prints = {}, pathT = {}, bushes = {}, escape = {}, dots = {}, nicks = {} }
  UIH.S = S
  local scene = Ui.Panel(page, SCENE_W, SCENE_H, 0.95)
  scene:SetPoint("TOPLEFT", 0, 0)
  S.scene = scene
  local field = CreateFrame("Frame", nil, scene)
  field:SetSize(FW, FH); field:SetPoint("TOPLEFT", scene, "TOPLEFT", FX, -FY)
  TCF.UI.PG.Clip(field)
  S.field = field
  S.bg = tex(field, "BACKGROUND", ART .. "bg_1"); S.bg:SetAllPoints()
  S.bg:SetTexCoord(0, 1, 0.18, 1)   -- (the sky trimmed, so the ground starts near the top of the lane)
  -- the Skin phase: the drying frame and the hide
  local P = H().PELT
  S.frame = tex(field, "BORDER", ART .. "frame"); S.frame:SetSize(P.w + 120, P.h + 70); at(S.frame, P.x + P.w / 2, P.y + P.h / 2)
  S.hide = tex(field, "BORDER", ART .. "hide"); S.hide:SetSize(P.w + 20, P.h + 20); at(S.hide, P.x + P.w / 2, P.y + P.h / 2)
  -- cover, the escape path, the trail behind, the prints with their scent and snow
  for i = 1, 6 do S.bushes[i] = tex(field, "ARTWORK", ART .. "bush_leaf", 70, 70) end
  for i = 1, 8 do local d = tex(field, "BORDER", nil, 4, 4); d:SetColorTexture(1, 0.5, 0.35, 0.45); S.escape[i] = d end
  for i = 1, 8 do S.pathT[i] = tex(field, "BORDER", ART .. "prints", 34, 34) end
  for i = 1, 6 do
    local o = {}
    o.t = tex(field, "ARTWORK", ART .. "prints", 40, 40)
    o.snow = tex(field, "OVERLAY", ART .. "prints", 44, 44); printCoords(o.snow, PRINT_CELL.snow, false)
    o.wisp = tex(field, "OVERLAY", ART .. "wisp", 28, 40)
    if o.wisp.SetBlendMode then o.wisp:SetBlendMode("ADD") end
    o.x = tex(field, "OVERLAY", ART .. "cross", 24, 24)   -- a wrong print: a red cross
    S.prints[i] = o
  end
  -- the Stalk phase
  S.half = tex(field, "BORDER"); S.half:SetColorTexture(1, 0.12, 0.05, 0.34)
  S.halfEdge = tex(field, "ARTWORK"); S.halfEdge:SetColorTexture(1, 0.85, 0.3, 0.95); S.halfEdge:SetSize(FW, 2)
  S.glow = tex(field, "BORDER", PGART .. "glow", 220, 180); if S.glow.SetBlendMode then S.glow:SetBlendMode("ADD") end
  S.glow:SetVertexColor(0.85, 0.92, 1)
  S.model = CreateFrame("PlayerModel", nil, field)
  S.model:SetSize(170, 140)
  S.beastIcon = tex(field, "ARTWORK", nil, 64, 64)
  S.mark = tex(field, "ARTWORK", ART .. "mark", 60, 60)
  S.snare = tex(field, "ARTWORK", ART .. "snare", 36, 36)
  S.cat = tex(field, "OVERLAY", ART .. "stalkcat", 64, 64)
  S.bubble = tex(field, "OVERLAY", ART .. "bubbles", 34, 34)
  S.ring = tex(field, "OVERLAY", PGART .. "ring", 40, 40); if S.ring.SetBlendMode then S.ring:SetBlendMode("ADD") end
  S.ring:SetVertexColor(1, 0.85, 0.4)
  S.wind = tex(field, "OVERLAY", ART .. "wind", 40, 40)
  S.windText = Ui.Text(field, "GameFontHighlightSmall", "Downwind", "CENTER")
  -- the Skin phase's cut, nicks, knife and start ring
  for i = 1, 120 do S.dots[i] = tex(field, "ARTWORK", nil, 3, 3) end
  for i = 1, 30 do local n = tex(field, "OVERLAY", nil, 6, 6); n:SetColorTexture(0.9, 0.1, 0.1, 0.9); S.nicks[i] = n end
  S.start = tex(field, "OVERLAY", ART .. "mark", 30, 30); S.start:SetVertexColor(0.4, 1, 0.5)
  S.knife = tex(field, "OVERLAY", ART .. "knife", 40, 40)
  S.scent = Ui.Text(field, "GameFontNormalSmall", "", "CENTER"); S.scent:SetTextColor(1, 1, 0.85)
  S.parts = TCF.UI.PG.Particles(field, { max = 80, level = 30 })
  S.floats = TCF.UI.PG.Floats(field, { max = 10, level = 35 })
  S.banner = TCF.UI.PG.Banner(field, 420, 60); S.banner:SetPoint("TOP", 0, -14)
  S.shake = TCF.UI.PG.Shaker()
  S.stamp = TCF.UI.PG.GradeStamp(field, 110); S.stamp:SetPoint("CENTER", field, "CENTER", 0, 40)
  -- the field before a hunt
  local idle = CreateFrame("Frame", nil, field); idle:SetAllPoints()
  TCF.UI.PG.Level(idle, field, 8)
  local card = Ui.Panel(idle, 300, 150, 0.85); card:SetPoint("TOPLEFT", 16, -16)
  idle.name = Ui.Text(card, "GameFontNormalLarge", "", "LEFT"); idle.name:SetPoint("TOPLEFT", 12, -10); idle.name:SetWidth(276)
  idle.zone = Ui.Text(card, "GameFontHighlightSmall", "", "LEFT"); idle.zone:SetPoint("TOPLEFT", 12, -34); idle.zone:SetWidth(276)
  idle.tip = Ui.Text(card, "GameFontHighlightSmall", "", "LEFT"); idle.tip:SetPoint("TOPLEFT", 12, -54); idle.tip:SetWidth(276)
  idle.tip:SetTextColor(0.7, 1, 0.7)
  idle.go = Ui.Button(card, "Start the hunt", 136, 24, function() UIH.Start() end)
  idle.go:SetPoint("BOTTOMLEFT", 10, 10)
  idle.trail = Ui.Button(card, "Cold Trail", 136, 24, function() UIH.StartTrail() end)
  idle.trail:SetPoint("BOTTOMRIGHT", -10, 10)
  idle.why = Ui.Text(card, "GameFontHighlightSmall", "", "LEFT"); idle.why:SetPoint("BOTTOMLEFT", 12, 40); idle.why:SetWidth(276)
  idle.why:SetTextColor(1, 0.6, 0.5)
  S.idle = idle
  -- mouse: the whole field
  field:EnableMouse(true)
  field:SetScript("OnMouseDown", function(_, button) UIH.Press(button) end)
  field:SetScript("OnMouseUp", function() UIH.Lift() end)
  field:SetScript("OnHide", function() UIH.Lift(); UIH.ViewAway() end)
  field:SetScript("OnShow", function() UIH.ViewBack() end)
  -- the HUD over the field and the hint under it
  local hud = CreateFrame("Frame", nil, scene); hud:SetSize(SCENE_W, 50); hud:SetPoint("TOPLEFT", 0, 0)
  S.hud = hud
  S.hudName = Ui.Text(hud, "GameFontNormal", "", "LEFT"); S.hudName:SetPoint("TOPLEFT", 20, -12); S.hudName:SetWidth(210)
  if S.hudName.SetWordWrap then S.hudName:SetWordWrap(false) end
  S.hudPhase = Ui.Text(hud, "GameFontHighlightSmall", "", "LEFT"); S.hudPhase:SetPoint("TOPLEFT", 20, -32)
  local tb = tex(hud, "ARTWORK"); tb:SetSize(200, 14); tb:SetPoint("TOPLEFT", 236, -14); tb:SetColorTexture(0.1, 0.08, 0.06, 0.85)
  S.timeFill = tex(hud, "OVERLAY", "Interface\\Buttons\\WHITE8X8"); S.timeFill:SetSize(196, 10); S.timeFill:SetPoint("TOPLEFT", 238, -16)
  S.hudTime = Ui.Text(hud, "GameFontHighlightSmall", "", "CENTER"); S.hudTime:SetPoint("CENTER", tb, "CENTER", 0, 0)
  local clockT = Ui.Text(hud, "GameFontDisableSmall", "Hunt clock", "LEFT"); clockT:SetPoint("TOPLEFT", 236, -32)
  local ab = CreateFrame("Frame", nil, hud); ab:SetSize(180, 40); ab:SetPoint("TOPLEFT", 440, -6)
  S.alertBox = ab
  local abg = tex(ab, "ARTWORK"); abg:SetSize(180, 14); abg:SetPoint("TOPLEFT", 0, -8); abg:SetColorTexture(0.1, 0.08, 0.06, 0.85)
  S.alertFill = tex(ab, "OVERLAY", "Interface\\Buttons\\WHITE8X8"); S.alertFill:SetSize(1, 10); S.alertFill:SetPoint("TOPLEFT", 2, -10)
  local alT = Ui.Text(ab, "GameFontDisableSmall", "Alert", "LEFT"); alT:SetPoint("TOPLEFT", 0, -26)
  ab:EnableMouse(true)
  Ui.Tip(ab, function(tt)
    tt:AddLine("Alert", 1, 0.82, 0)
    tt:AddLine("How close the beast is to noticing you. It fills when you move fast, and much faster when you move while it looks your way. Cover, the downwind side and Soft Paws slow it. Holding still out of sight lets it settle. When it is full, the beast flees.", 1, 1, 1, true)
  end)
  S.hint = Ui.Text(scene, "GameFontHighlightSmall", "", "LEFT"); S.hint:SetPoint("TOPLEFT", FX, -(FY + FH + 8)); S.hint:SetWidth(FW)
  S.hint:SetTextColor(0.95, 0.88, 0.7)
  -- the result card: 12 reward lines (a Perfect Albino with two trophies gives 10), chained
  local O = TCF.UI.PG.Overlay(scene, { w = 520, h = 360, title = "The hunt is over", dim = 0.35 })
  S.result = O
  O.grade = Ui.Text(O.content, "GameFontNormalLarge", "", "CENTER"); O.grade:SetPoint("TOP", 0, -2); O.grade:SetWidth(490)
  O.stats = Ui.Text(O.content, "GameFontHighlightSmall", "", "CENTER"); O.stats:SetPoint("TOP", 0, -26); O.stats:SetWidth(490)
  O.lines = {}
  for i = 1, 12 do
    local fs = Ui.Text(O.content, "GameFontHighlightSmall", "", "LEFT"); fs:SetWidth(484)
    if i == 1 then fs:SetPoint("TOPLEFT", 14, -58) else fs:SetPoint("TOPLEFT", O.lines[i - 1], "BOTTOMLEFT", 0, -3) end
    if fs.SetWordWrap then fs:SetWordWrap(true) end
    O.lines[i] = fs
  end
  O.again = Ui.Button(O.content, "Hunt again", 130, 22, function()
    local trail = O.again.trail
    O:Close(); S.stamp:Hide(); S.res = nil; S.h = nil
    showIdle()
    if trail then UIH.StartTrail() else UIH.Start() end
  end)
  Ui.Tip(O.again, function(tt)
    if O.again.trail then
      tt:AddLine("Cold Trail", 1, 0.82, 0)
      tt:AddLine("No hunt can start now (no lead, or 5 hunts today). A Cold Trail needs neither and pays Spoor.", 1, 1, 1, true)
    else
      tt:AddLine("Hunt again", 1, 0.82, 0)
      tt:AddLine("Start another hunt of the same beast. It uses a lead.", 1, 1, 1, true)
    end
  end)
  O.again:SetPoint("BOTTOMRIGHT", O.content, "BOTTOM", -6, 4)
  O.done = Ui.Button(O.content, "Close", 130, 22, function()
    O:Close(); S.stamp:Hide(); S.res = nil; S.h = nil
    showIdle(); UIH.RefreshSide()
  end)
  O.done:SetPoint("BOTTOMLEFT", O.content, "BOTTOM", 6, 4)
  -- the locked card for cats whose trade is not skinning
  local L = TCF.UI.PG.Overlay(scene, { w = 440, h = 200, title = "The Rare Hunt", dim = 0.5 })
  S.locked = L
  L.text = Ui.Text(L.content, "GameFontHighlight", "", "CENTER"); L.text:SetPoint("TOP", 0, -6); L.text:SetWidth(410)
  L.try = Ui.Button(L.content, "Try a free practice hunt", 190, 22, function()
    L:Close(); S.tried = true; UIH.Start()
  end)
  L.try:SetPoint("BOTTOM", 0, 8)
  buildSide(page)
  TCF.UI.PG.Driver(page, { step = 1 / 60, max = 8, onStep = function(dt) UIH.Step(dt) end, onRender = function(e) UIH.Render(e) end })
end

-- the hunt clock keeps running while the field is hidden (another tab, or the window closed): the
-- field waits where it was, but the time away comes off the clock when you come back
local function realNow() return GetTime and GetTime() or time() end
function UIH.ViewAway()
  if S and S.h and not S.h.done and not S.awayAt then S.awayAt = realNow() end
end
function UIH.ViewBack()
  if not S then return end
  local h, t0 = S.h, S.awayAt
  S.awayAt = nil
  if t0 and h and not h.done and h.phase ~= "over" then h.t = h.t + max(0, realNow() - t0) end
end

function UIH.CheckLocked()
  if not S then return end
  local st = TCF:HuntState()
  if TCF:HuntOpen() then S.locked:Hide(); return end
  if view and view.help and view.help:IsShown() then return end   -- (after the help card)
  if S.tried and not st.freeTry then return end
  if S.h and not S.h.done then return end
  if S.result:IsShown() or S.resultAt then return end
  local L = S.locked
  local cl = TCF.CLASS_BY_KEY and TCF.db and TCF.CLASS_BY_KEY[TCF.db.class]
  L.text:SetText("The Rare Hunt is the Skinning game of Rogue, Druid, Hunter and Shaman cats, whose trade is hides and leather.\n\n" ..
    (st.freeTry and "Your free practice hunt is used. Play it with a skinning cat for Spoor, the Hunting Camp and Trade Gold."
      or string.format("Your %s cat can try one free practice hunt of Humar the Pridelord. It pays nothing, it's just to see how it feels.", cl and cl.name or "")))
  setShown(L.try, not st.freeTry)
  if not L:IsShown() then L:Open() end
end

-- the pack's "while you were away" line: what the pack hunted since the view last opened for this
-- cat. Read once (and cleared in the save) when the view opens or the cat changes.
function UIH.TakePackNote()
  if not S then return end
  S.packNote = nil
  local s = TCF.ProfState and TCF:ProfState()
  local st = type(s) == "table" and type(s.hunt) == "table" and s.hunt
  if st and (tonumber(st.packNew) or 0) > 0 then
    S.packNote = floor(tonumber(st.packNew))
    st.packNew = nil
  end
end

---------------------------------------------------------------- tabs and the view
function UIH.SelectTab(key)
  if not view then return end
  view.tabKey = key
  for _, b in ipairs(view.tabs) do
    if b.key == key then b:LockHighlight() else b:UnlockHighlight() end
  end
  for k, p in pairs(view.pages) do setShown(p, k == key) end
  UIH.Refresh()
end

function UIH.Refresh()
  if not (view and S) then return end
  -- another cat now: its own field (a hunt in progress stays with the cat that started it)
  if S.cls ~= (TCF.db and TCF.db.class) and not (S.h and not S.h.done) then
    clearResult(); S.locked:Hide(); S.tried = nil; S.h = nil; S.trailRes = nil; S.elder = nil
    S.cls = TCF.db and TCF.db.class
    UIH.TakePackNote()
    UIH.BankCache()
    showIdle()
  end
  local k = view.tabKey or "hunt"
  if k == "hunt" then
    UIH.RefreshSide(); UIH.CheckLocked()
  elseif UIH.RefreshTab then UIH.RefreshTab(k) end
  local st = TCF:HuntState()
  -- (the Spoor alone: the sign has room for about 130 pixels; the camp tier is on the Camp tab)
  view:SetSign(nil, string.format("%s %s Spoor", spoorIcon(12), st.spoor < 1e6 and big(st.spoor) or TCF.FormatBig(st.spoor)))
end

-- the view shows again (opened, or back from another main tab while a hunt runs): the model is
-- loaded again, as a model can come back empty after its frame was hidden
local function modelReload()
  if not S then return end
  local h = S.h
  if h and not h.done then
    if h.phase == "stalk" then modelLoad(h.beast, h.albino and true or false) end
  elseif S.idle:IsShown() then
    modelLoad(curBeast(), false); face(-0.7); anim(0)
  end
end
UIH.ModelReload = modelReload

-- the Camp Cache is banked into Spoor when you open the Hunt with a skinning cat (and when you
-- switch to another cat with the Hunt open), so each cat's scouts are paid on a visit
function UIH.BankCache()
  if not TCF:HuntOpen() then return 0 end
  local n = TCF:HuntCollect() or 0
  if n > 0 then
    TCF:Print(string.format("Your scouts brought back %s Spoor.", big(n)))
    if S and S.floats then S.floats:Add("+" .. big(n) .. " Spoor from the Camp Cache", FW / 2, 60, GOLD, true) end
  end
  return n
end

-- a hunt left half-way when the view closes ends as it stands: a cut you started is graded as it
-- is (a pelt never cut is Ragged), anything earlier counts as the beast getting away
local function finishOnClose()
  local h = S.h
  if not h or h.done then return end
  if h.cold then TCF:HuntTrailFinish(h)
  else
    if h.phase == "skin" then h.outcome = "skinned" else h.outcome = "time" end
    h.phase = "over"
    TCF:HuntFinish(h)
  end
end

local function build(win)
  local Ui = U()
  view = TCF.UI.PG.Takeover(win, { key = "hunt", title = "The Rare Hunt", sub = "Fresh Tracks", icon = "INV_Misc_Pelt_Wolf_01",
    backTip = "Back to the Professions page. A hunt still running ends as it stands: a pelt you started to cut is graded as it is (Ragged if you never started), anything earlier lets the beast get away.",
    onOpen = function(v)
      if TCF:HuntOpen() then TCF:HuntReach(); TCF:HuntLeads(); UIH.BankCache() end
      -- (another cat than last time: the refresh below starts its field and reads its note once)
      if S.cls == (TCF.db and TCF.db.class) then UIH.TakePackNote() end
      UIH.SelectTab(v.tabKey or "hunt")
    end,
    onClose = function(v)
      finishOnClose()
      clearResult(); S.locked:Hide(); S.trailRes = nil
      S.h = nil
      showIdle()
    end,
    -- compact: the view is scaled down to fit, so the field's reach is scaled up to match (prints,
    -- the knife and the cut line keep their size on the screen, the stalk its pace)
    onLayout = function(v, mode, k)
      UIH.uiK = (mode == "compact" and tonumber(k) and k > 0 and k < 1) and k or 1
    end })
  UIH.view = view
  view.tabs, view.pages = {}, {}
  for i, t in ipairs(TABS) do
    local b = Ui.Button(view.top, t.name, 130, 24, function() TCF:PlaySound("click"); UIH.SelectTab(t.key) end)
    b:SetPoint("TOPLEFT", (i - 1) * 134, 0)
    b.key = t.key
    Ui.Tip(b, function(tt) tt:AddLine(t.name, 1, 0.82, 0); tt:AddLine(t.tip, 1, 1, 1, true) end)
    view.tabs[i] = b
    local p = CreateFrame("Frame", nil, view.area); p:SetAllPoints(); p:Hide()
    view.pages[t.key] = p
  end
  local help = Ui.Button(view.top, "How it works", 120, 24, function() UIH.Help() end)
  help:SetPoint("TOPRIGHT", 0, 0)
  buildHunt(view.pages.hunt)
  -- (a watcher: its OnShow runs each time the view shows, also when you come back from another tab)
  local watch = CreateFrame("Frame", nil, view); watch:SetSize(1, 1); watch:SetPoint("TOPLEFT", 0, 0)
  watch:SetScript("OnShow", function() modelReload() end)
  if UIH.BuildTabs then UIH.BuildTabs(view.pages) end
  -- the help card
  local Hc = TCF.UI.PG.Overlay(view.area, { w = 600, h = 400, title = "The Rare Hunt", dim = 0.5,
    onClose = function() if view.tabKey == "hunt" or not view.tabKey then UIH.CheckLocked() end end })
  view.help = Hc
  Hc.text = Ui.Text(Hc.content, "GameFontHighlightSmall", "", "LEFT"); Hc.text:SetPoint("TOPLEFT", 12, -4); Hc.text:SetWidth(560)
  Hc.text:SetText(table.concat({
    "|cffffd100A hunt|r has three phases on one clock, and the clock keeps running while you look at another tab or close the window. |cffffd100Track:|r move over the prints and a wisp of scent rises from each, stronger the fresher it is. Click the freshest one that points ahead. |cffffd100Stalk:|r hold the mouse to creep toward the cursor, freeze when the beast looks your way (a question mark warns you first), use the bushes, reach the paw mark and click the beast to pounce. |cffffd100Skin:|r press on the knife and follow the dotted line to its end.",
    "|cffffd100Grades.|r Ragged, Rough, Clean, Pristine or Perfect. Better grades pay more Spoor, Trade Gold (seconds of your cat's own skinning income, 1,200 seconds a day), leather of the beast's ground (after a sale, no better than one ground past the best you own again) and Hide and Hunt Lodge reputation. Pristine and Perfect hunts can find a rare hide (2 a day per cat, 3 per account), and a Perfect gives a Perfect Pelt and the beast's trophy, once per account.",
    "|cffffd100Leads.|r Your cat starts hunting once it owns two hunting grounds. A hunt needs a lead: you store 3, one comes every 3 hours, and you hunt 5 times a day at most. |cffffd100Cold Trails|r are quick Track rounds for Spoor, any time.",
    "|cffffd100The Camp.|r Spoor buys upgrades and Camp Scouts, who bring Spoor back while you're away (a fifth of your best Cold Trail pace at most). |cffffd100Seasons|r give Stars: +5% Spoor each, for good, and Lodge Mastery.",
    "The Rare Hunt is the Skinning game of Rogue, Druid, Hunter and Shaman cats.",
  }, "\n\n"))
  local ok = Ui.Button(Hc.content, "Got it", 120, 22, function() Hc:Close() end); ok:SetPoint("BOTTOM", 0, 6)
  showIdle()
  return view
end

function UIH.Help()
  if view and view.help then view.help:Open() end
end

function UIH.Open(tab)
  if not TCF.window and TCF.CreateWindow then TCF:CreateWindow() end
  local win = TCF.window
  if not win then return false end
  if not win:IsShown() then win:Show() end
  if not view then build(win) end
  if tab then view.tabKey = tab end
  view:Open()
  -- the first time on this account, the help card explains the game
  local a = TCF:HuntAccount()
  if not a.helped then
    a.helped = true
    if S then S.locked:Hide() end   -- (the locked card waits until the help card is closed)
    UIH.Help()
  end
  return true
end
TCF.OpenRareHunt = function() return UIH.Open() end

-- refresh while open (a second at a time: leads, the Camp Cache, the timers)
do
  local acc = 0
  local f = CreateFrame and CreateFrame("Frame")
  if f and f.SetScript then
    f:SetScript("OnUpdate", function(_, e)
      acc = acc + (e or 0)
      if acc < 1 then return end
      acc = 0
      if view and view:IsOpen() and view:IsShown() then
        if view.tabKey ~= "hunt" then UIH.Refresh() elseif not (S.h and not S.h.done) then UIH.RefreshSide() end
      end
    end)
  end
end

---------------------------------------------------------------- the card in the Hunting Grounds
-- The Rare Hunt's card on the Professions page (UI_ProfGames.lua UPG.ProfCards): in a leather cat's
-- Hunting Grounds, in the sixth spot row's place. A cat of another family finds the free practice hunt
-- in the same place of its own spots (Veins, Cloth Spots) until it has tried it.
-- (every Professions page refresh: reads the cat's hunt table as it is, never makes one, so a cat that
-- never opened the game keeps no hunt save; a cat with no table has every lead and hunt ready)
local function huntTable()
  local s = TCF:ProfState()
  return s, type(s) == "table" and type(s.hunt) == "table" and s.hunt or nil
end
function UIH.CardState()
  local s, st = huntTable()
  local H_ = H()
  -- (Fresh Tracks: two hunting grounds owned once, read without making a save)
  local reach = math.max(H_.OwnedTop(s), tonumber(s.huntReach) or 0, st and tonumber(st.reach) or 0)
  if reach < H_.READY_GROUND then return { status = "Needs two hunting grounds" } end
  if not st then return { status = "|cff60ff60Leads ready|r", ready = true } end
  local n, mx, nextIn = TCF:HuntLeads()
  local left = TCF:HuntsLeft()
  local out = {}
  if left <= 0 then out.status = "No hunts left today"
  elseif n > 0 then out.status = string.format("|cff60ff60%d of %d leads ready|r", n, mx); out.ready = true
  else out.status = "Next lead in " .. TCF.PG.Clock(nextIn) end
  -- the Camp Scouts' Spoor, banked when you open the Hunt (a glow once their cache is full)
  if (st.up and st.up.scouts or 0) >= 1 then
    local cart = TCF:PGIdleCart("hunt")
    if cart.amt >= 1 then
      out.note = string.format("Scouts: %s Spoor waiting", big(cart.amt))
      if cart.full then out.ready = true end
    end
  end
  return out
end
TCF.UI.PROF_CARDS = TCF.UI.PROF_CARDS or {}
UIH.CARD = {
  key = "hunt", view = "spots", fam = "skinning",
  name = "The Rare Hunt", desc = "Track, stalk and skin rare beasts.",
  learn = "The Rare Hunt is the Skinning game of Rogue, Druid, Hunter and Shaman cats. You can try one practice hunt now.",
  icon = TCF.Icon("INV_Misc_Pelt_Wolf_01"), coords = { 0.07, 0.93, 0.07, 0.93 },
  practice = function()
    local _, st = huntTable()
    return not TCF:HuntOpen() and not (st and st.freeTry)
  end,
  state = function() return UIH.CardState() end,
  play = function() UIH.Open() end,
  tip = function(tt, mode)
    if mode == "practice" then
      tt:AddLine("The Skinning game of Rogue, Druid, Hunter and Shaman cats: track, stalk and skin a rare beast. Every other cat can try one free practice hunt.", 1, 1, 1, true)
      return
    end
    tt:AddLine("Track, stalk and skin the rarest beasts of Azeroth for Spoor, Trade Gold, leather and trophies.", 1, 1, 1, true)
    local ok, why = TCF:HuntReady()
    if ok then
      local n, mx = TCF:HuntLeads()
      tt:AddLine(string.format("%d of %d leads ready, %d hunts left today.", n, mx, TCF:HuntsLeft()), 0.6, 1, 0.6)
    else tt:AddLine(why, 1, 0.6, 0.5, true) end
  end,
}
do
  local have = false
  for i, c in ipairs(TCF.UI.PROF_CARDS) do if c.key == "hunt" then have = true; TCF.UI.PROF_CARDS[i] = UIH.CARD end end
  if not have then table.insert(TCF.UI.PROF_CARDS, UIH.CARD) end
end

---------------------------------------------------------------- test tools
if TCF.RegisterTestBoost then
  TCF.RegisterTestBoost("The Rare Hunt", "hunt_open", "Open The Rare Hunt", function() return UIH.Open() end)
end
if TCF.RegisterTestDayReset and TCF.HUNT and TCF.HUNT.TestDayReset then TCF.RegisterTestDayReset("hunt", TCF.HUNT.TestDayReset) end
if TCF.PG and TCF.PG.RegisterBoosts then TCF.PG.RegisterBoosts() end

-- TapCatForever: Pattern Stitch (1.8.0), the Tailoring mini-game's screen. A takeover view (the
-- shared scene kit, UI_ProfGames.lua) with four tabs: Sew (the cutting table), Workroom (upgrades,
-- the kittens, Bolts), Pattern Book (stars, records and the Tailor's Eye) and Season (Thimbles).
-- The rules are PatternStitch.lua, the patterns and the seam PatternStitchData.lua. Every texture
-- is made once (pools); nothing is created while a seam is being sewn.
--
-- API (TCF.UI.PS)
--   UIPS.Open(tab)      opens the view (tab: "sew", "room", "book", "season")
--   UIPS.view           the takeover, once built   UIPS.S   the Sew scene's state (tests)
--   UIPS.CARD           Pattern Stitch's card in the Tailoring view (UI_ProfGames.lua UPG.ProfCards)
local ADDON, TCF = ...
local floor, min, max, abs = math.floor, math.min, math.max, math.abs
local sin, cos, pi = math.sin, math.cos, math.pi

TCF.UI = TCF.UI or {}
local UIPS = TCF.UI.PS or {}
TCF.UI.PS = UIPS
local ART = TCF.ART_PATH .. "patternstitch\\"
UIPS.ART = ART

local COL = { g = { 0.35, 0.95, 0.45 }, y = { 1, 0.78, 0.22 }, r = { 1, 0.28, 0.28 } }
local GOLD, GREY, WHITE, GREEN, BLUE, PURPLE = { 1, 0.82, 0.2 }, { 0.7, 0.7, 0.7 }, { 1, 1, 1 }, { 0.45, 1, 0.45 }, { 0.55, 0.8, 1 }, { 0.78, 0.55, 1 }
local TABLE_W, TABLE_H = 640, 448
local FIELD_X, FIELD_Y = 40, 74      -- the cloth on the table (560 x 300, cloth units 1:1)
local CW, CH = 560, 300
UIPS.FIELD_X, UIPS.FIELD_Y = FIELD_X, FIELD_Y

local function PS() return TCF.PS end
local function U() return TCF.UI end
local function big(n) return TCF.BigInt and TCF.BigInt(floor(n or 0)) or tostring(floor(n or 0)) end
local function hex(c) return string.format("|cff%02x%02x%02x", floor(c[1] * 255), floor(c[2] * 255), floor(c[3] * 255)) end
local function tierOf(p) return PS().TIERS[p.tier] end
local function patternColor(p) return p.color or tierOf(p).color end
local function chalkColor(p) return p.chalk or tierOf(p).chalk end
local function stitchIcon(size) return "|T" .. ART .. "thimble:" .. (size or 14) .. ":" .. (size or 14) .. "|t" end
local function shortName(p) return p.short or p.name end
-- set a font string's text only when it changes (the HUD runs every frame)
local function setText(fs, txt)
  if fs.shownText ~= txt then fs.shownText = txt; fs:SetText(txt) end
end

---------------------------------------------------------------- small widgets
local function tex(parent, layer, path, w, h)
  local t = parent:CreateTexture(nil, layer or "ARTWORK")
  if path then t:SetTexture(path) end
  if w then t:SetSize(w, h or w) end
  return t
end
-- place a texture's centre at (x, y) from the top left of its parent (y down)
local function at(t, x, y)
  t:ClearAllPoints(); t:SetPoint("CENTER", t:GetParent(), "TOPLEFT", x, -y)
end
local function setShown(f, on) if on then f:Show() else f:Hide() end end
-- a pool of line segments: Line objects where the client has them, a stretched texture otherwise
local function linesOf(parent) return { list = {}, used = 0, parent = parent } end
local function segTake(pool)
  pool.used = pool.used + 1
  local s = pool.list[pool.used]
  if not s then
    local line = pool.parent.CreateLine and pool.parent:CreateLine(nil, "ARTWORK")
    if line and line.SetStartPoint then
      s = { line = line }
    else
      s = { dot = tex(pool.parent, "ARTWORK") }
    end
    pool.list[pool.used] = s
  end
  return s
end
local function segSet(s, x0, y0, x1, y1, thick, c, a)
  if s.line then
    local L = s.line
    L:SetStartPoint("TOPLEFT", x0, -y0); L:SetEndPoint("TOPLEFT", x1, -y1)
    if L.SetThickness then L:SetThickness(thick) end
    L:SetColorTexture(c[1], c[2], c[3], a or 1)
    L:Show()
  else
    local d = s.dot
    d:SetColorTexture(c[1], c[2], c[3], a or 1)
    d:SetSize(max(thick, abs(x1 - x0)), max(thick, abs(y1 - y0)))
    at(d, (x0 + x1) / 2, (y0 + y1) / 2)
    d:Show()
  end
end
local function segHideFrom(pool, from)
  for i = from, #pool.list do
    local s = pool.list[i]
    if s.line then s.line:Hide() else s.dot:Hide() end
  end
  pool.used = min(pool.used, from - 1)
end

---------------------------------------------------------------- the view
local view, S = nil, nil
UIPS.S = nil

local TABS = {
  { key = "sew",    name = "Sew",          tip = "Sew a pattern on the cutting table." },
  { key = "room",   name = "Workroom",     tip = "Spend Stitches on upgrades, hire Apprentice Kittens and sell Bolts." },
  { key = "book",   name = "Pattern Book", tip = "Your stars and records on every pattern, and the Tailor's Eye." },
  { key = "season", name = "Season",       tip = "Close a Season for Thimbles: more Stitches forever." },
}

local function curPattern()
  local st = TCF:PSState()
  return PS().PATTERN_BY_KEY[st.sel] or PS().PATTERNS[1]
end

---------------------------------------------------------------- the Sew scene
local function newRound(keep)
  if S.round and S.round.begun and not S.round.done then return end
  if S.resultIn then return end   -- the grade stamp is still showing; the result card comes next
  local st = TCF:PSState()
  local key = keep and S.round and S.round.key or st.sel
  local opts = { mirror = st.mirror }
  if S.wantMono then opts.mono = true end
  local r, why = TCF:PSNewRound(key, opts)
  S.wantMono = false
  if not r and opts.mono then r, why = TCF:PSNewRound(st.sel, { mirror = st.mirror }) end
  S.round, S.why = r, why
  S.cls = TCF.db and TCF.db.class
  S.res = nil
  S.drawn = 0
  S.glintGone = {}
  S.flash = 0
  S.holding = false
  UIPS.DrawPattern()
end
UIPS.NewRound = function(keep) if S then newRound(keep) end end

-- the chalk line, the pins, the glints and the start ring for S.round
function UIPS.DrawPattern()
  if not S then return end
  local r = S.round
  for _, d in ipairs(S.chalk) do d:Hide() end
  for _, p in ipairs(S.pins) do p:Hide() end
  for _, g in ipairs(S.glints) do g.t:Hide() end
  segHideFrom(S.stitchPool, 1)
  S.thread.used = 0; segHideFrom(S.thread, 1)
  if not r then
    S.start:Hide(); S.needle:Hide(); S.twin:Hide()
    return
  end
  local p = r.pattern
  local geo = r.seam.geo
  local cc = chalkColor(p)
  local cl = patternColor(p)
  S.cloth:SetVertexColor(cl[1], cl[2], cl[3])
  S.threadCol = { min(1, cl[1] * 0.8 + 0.2), min(1, cl[2] * 0.8 + 0.2), min(1, cl[3] * 0.8 + 0.2) }
  -- a Monogram: the class crest, faint under the chalk, like an embroidery transfer
  if r.mono then
    if not S.crestBg then S.crestBg = tex(S.field, "BACKGROUND", nil, 230, 230); S.crestBg:SetAlpha(0.28) end
    S.crestBg:SetTexture(ART .. (p.crest or "crest")); at(S.crestBg, CW / 2, 162); S.crestBg:Show()
  elseif S.crestBg then S.crestBg:Hide() end
  -- chalk dashes every 6 units (and the copy for the Twin Needle)
  local n = 0
  local function dash(x, y)
    n = n + 1
    local d = S.chalk[n]
    if not d then
      d = tex(S.field, "BORDER")
      S.chalk[n] = d
    end
    d:SetSize(3, 3)
    d:SetColorTexture(cc[1], cc[2], cc[3], 0.85)
    at(d, x, y); d:Show()
  end
  local s = 0
  local every = r.mirror and 4 or 6
  while s <= geo.len do
    local x, y = PS().PointAt(geo, s)
    dash(x, y)
    if r.mirror then dash(CW - x, y) end
    s = s + every
  end
  -- pins (tinted heads), glints, the start ring and the needle
  local heads = { { 1, 0.88, 0.3 }, { 0.35, 0.75, 1 }, { 1, 1, 1 }, { 0.5, 0.9, 0.4 }, { 0.75, 0.5, 1 }, { 1, 0.45, 0.55 } }
  local pc = 0
  local function pin(x, y, k)
    pc = pc + 1
    local t = S.pins[pc]
    if not t then t = tex(S.field, "OVERLAY", ART .. "pin", 22, 22); S.pins[pc] = t end
    local h = heads[(k - 1) % #heads + 1]
    t:SetVertexColor(h[1], h[2], h[3])
    t:ClearAllPoints(); t:SetPoint("TOPLEFT", S.field, "TOPLEFT", x - 8, -(y - 8)); t:Show()
  end
  for k, q in ipairs(geo.pins) do
    pin(q.x, q.y, k)
    if r.mirror then pin(CW - q.x, q.y, k) end
  end
  for k, g in ipairs(geo.glints) do
    local o = S.glints[k]
    if not o then
      o = { t = tex(S.field, "OVERLAY", ART .. "glint", 22, 22) }
      if o.t.SetBlendMode then o.t:SetBlendMode("ADD") end
      S.glints[k] = o
    end
    o.x, o.y = PS().PointAt(geo, g.s)
    o.state = "on"
    o.t:SetVertexColor(1, 1, 1); o.t:SetAlpha(1)
    at(o.t, o.x, o.y); o.t:Show()
  end
  S.startX, S.startY = geo.px[1], geo.py[1]
  at(S.start, S.startX, S.startY); S.start:Show()
  S.needleX, S.needleY = S.startX, S.startY
  UIPS.PlaceNeedle(true)
  local st = TCF:PSState()
  local silver = st.silver and not st.silverOff
  S.needle:SetTexture(ART .. (silver and "needle_silver" or "needle"))
  S.twin:SetTexture(ART .. (silver and "needle_silver" or "needle"))
  UIPS.RefreshHud()
end

function UIPS.PlaceNeedle(force)
  local x, y = S.needleX or 0, S.needleY or 0
  local mirror = S.round and S.round.mirror and true or false
  -- anchored again only when it moved
  if not force and x == S.placedX and y == S.placedY and mirror == S.placedMirror and S.needle:IsShown() then return end
  S.placedX, S.placedY, S.placedMirror = x, y, mirror
  S.needle:ClearAllPoints(); S.needle:SetPoint("BOTTOMLEFT", S.field, "TOPLEFT", x - 3, -(y + 3)); S.needle:Show()
  if mirror then
    S.twin:ClearAllPoints(); S.twin:SetPoint("BOTTOMRIGHT", S.field, "TOPLEFT", CW - x + 3, -(y + 3)); S.twin:Show()
  else S.twin:Hide() end
end

-- new stitches onto the cloth
local function drawStitches(list)
  local r = S.round
  for _, st in ipairs(list) do
    local c = COL[st.c] or COL.g
    -- a running stitch: the middle 70% of the step, so the gaps show
    local x0, y0 = st.px + (st.x - st.px) * 0.15, st.py + (st.y - st.py) * 0.15
    local x1, y1 = st.px + (st.x - st.px) * 0.85, st.py + (st.y - st.py) * 0.85
    segSet(segTake(S.stitchPool), x0, y0, x1, y1, r.mirror and 2.5 or 3.5, c)
    if r.mirror then segSet(segTake(S.stitchPool), CW - x0, y0, CW - x1, y1, 2.5, c) end
    if st.c == "g" and math.random() < 0.12 then S.parts:Emit(st.x, st.y, 1, "threads", { color = patternColor(r.pattern), size = 0.7 }) end
    if st.c == "r" then S.parts:Emit(st.x, st.y, 2, "dust", { color = { 1, 0.5, 0.5 }, size = 0.5 }) end
  end
end

local function glintAt(k)
  return S.glints[k]
end
local function events()
  local seam = S.round.seam
  local ev = seam.events
  for i = 1, #ev do
    local e = ev[i]
    if e.kind == "glint" then
      local g = glintAt(e.k)
      if g then g.state = "hit"; g.t:Hide() end
      S.parts:Emit(e.x, e.y, 10, "sparkle", { size = 0.8 })
      S.parts:Emit(e.x, e.y, 1, "ring", { size = 0.6 })
      local txt = "+" .. floor(e.val)
      if e.mult and e.mult > 1 then txt = txt .. string.format("  Chain x%s", e.mult == floor(e.mult) and tostring(floor(e.mult)) or string.format("%.1f", e.mult)) end
      S.floats:Add(txt, e.x, e.y - 14, GOLD, e.mult and e.mult > 1)
      TCF:PGSound("loot", 3)
    elseif e.kind == "miss" then
      local g = glintAt(e.k)
      if g and g.state == "on" then g.state = "miss"; g.t:SetVertexColor(0.5, 0.5, 0.5); g.t:SetAlpha(0.35) end
    elseif e.kind == "prick" then
      S.shake:Kick(5, 0.25)
      S.floats:Add("Ouch", e.x, e.y - 12, COL.r)
      S.parts:Emit(e.x, e.y, 4, "sparks", { color = { 1, 0.4, 0.4 }, size = 0.6 })
      TCF:PGSound("click", 2)
    elseif e.kind == "streak" then
      S.floats:Add("Streak " .. e.n, e.x, e.y - 12, GREEN)
    elseif e.kind == "lost" then
      S.lostT = 0.6
    end
  end
  for i = #ev, 1, -1 do ev[i] = nil end
end

local function cursor()
  if UIPS.CursorOverride then return UIPS.CursorOverride() end
  local x, y = TCF.UI.PG.CursorIn(S.field)
  return x, y
end

function UIPS.Press()
  if not (S and S.round) or S.round.done then return false end
  local x, y = cursor()
  if not x then return false end
  local seam = S.round.seam
  if seam:Grab(x, y) then
    if not S.round.begun then
      local fresh = TCF:PSBegin(S.round)
      if S.round.free then S.banner:Play("Free round", "Just to see how it feels", WHITE)
      else S.banner:Play(fresh and "Fresh round" or "Practice round", fresh and "Trade Gold, skill, reputation and finds on this one" or "Stitches, stars and skill", fresh and GOLD or WHITE) end
    end
    S.holding = true
    S.start:Hide()
    return true
  end
  S.floats:Add("Pick up the needle first", x, y - 10, GREY)
  return false
end
function UIPS.Lift()
  if not (S and S.round) then return end
  local was = S.holding
  if S.holding then S.round.seam:Release() end
  S.holding = false
  -- the ring marks where to pick the needle up again
  local r = S.round
  if was and r.begun and not r.done then at(S.start, r.seam.lx, r.seam.ly); S.start:Show() end
end

local function finish()
  local r = S.round
  S.holding = false
  local res = TCF:PSFinish(r)
  S.res = res
  if not res then return end
  local gx, gy = S.needleX or CW / 2, S.needleY or CH / 2
  S.parts:Emit(gx, gy, 14, "coins", { power = 0.8 })
  S.parts:Emit(CW / 2, CH / 2, 18, "threads", { color = patternColor(r.pattern) })
  S.stamp:Play(res.grade, S.parts)
  S.start:Hide()
  if res.grade.key == "S" then TCF:PGSound("level", 1) else TCF:PGSound("loot", 2) end
  -- the stamp and its burst first, then the result card over them
  S.resultIn = UIPS.RESULT_DELAY
  UIPS.RefreshSide()
end
UIPS.Finish = function() if S and S.round and S.round.begun and not S.round.done then finish() end end
UIPS.RESULT_DELAY = 1.2

function UIPS.Step(dt)
  if not (S and S.round) or S.round.done then return end
  local seam = S.round.seam
  if S.holding then
    local x, y = cursor()
    if x then
      local list = seam:Move(x, y)
      if #list > 0 then drawStitches(list) end
      S.needleX, S.needleY = seam.nx, seam.ny
    end
  else
    S.needleX, S.needleY = seam.lx, seam.ly
  end
  seam:Step(dt)
  if #seam.events > 0 then events() end
  if seam:Done() then finish() end
end

function UIPS.Render(e)
  if not S then return end
  S.parts:Update(e); S.floats:Update(e); S.banner:Update(e)
  local dx, dy = S.shake:Update(e)
  dx, dy = dx or 0, dy or 0
  -- the cloth shakes on a pin prick; anchored again only while it moves
  if dx ~= S.fdx or dy ~= S.fdy then
    S.fdx, S.fdy = dx, dy
    S.field:ClearAllPoints(); S.field:SetPoint("TOPLEFT", S.table, "TOPLEFT", FIELD_X + dx, -FIELD_Y + dy)
  end
  S.t = (S.t or 0) + e
  if S.resultIn then
    S.resultIn = S.resultIn - e
    if S.resultIn <= 0 then
      S.resultIn = nil
      if S.res then UIPS.ShowResult(S.res) end
    end
  end
  local r = S.round
  if not r then return end
  -- the glints breathe, the start ring pulses until the needle is picked up
  local k = 0.85 + 0.15 * sin(S.t * 5)
  for _, g in ipairs(S.glints) do
    if g.state == "on" and g.t:IsShown() then g.t:SetSize(22 * k, 22 * k) end
  end
  if S.start:IsShown() then
    local p = 0.5 + 0.5 * sin(S.t * 4)
    S.start:SetSize(26 + 10 * p, 26 + 10 * p); S.start:SetAlpha(0.5 + 0.5 * p)
  end
  UIPS.PlaceNeedle()
  -- the thread from the last stitch to the needle
  segHideFrom(S.thread, 1)
  local seam = r.seam
  if S.holding and not r.done then
    local c = S.threadCol or WHITE
    segSet(segTake(S.thread), seam.lx, seam.ly, S.needleX, S.needleY, 1.5, c, 0.9)
    if r.mirror then segSet(segTake(S.thread), CW - seam.lx, seam.ly, CW - S.needleX, S.needleY, 1.5, c, 0.9) end
  end
  if S.lostT and S.lostT > 0 then
    S.lostT = S.lostT - e
    if not S.warn:IsShown() then S.warn:SetText("Back to the chalk line"); S.warn:Show() end
  elseif S.warn:IsShown() then S.warn:Hide() end
  UIPS.RefreshHud()
end

local HEX_G, HEX_Y, HEX_R = hex(COL.g), hex(COL.y), hex(COL.r)
function UIPS.RefreshHud()
  local r = S.round
  if not r then
    -- no round to sew (the free round is used): the reason goes where there is room for it
    setText(S.hudName, ""); setText(S.hudMode, "")
    S.timeFill:SetWidth(1); S.hudTime:SetText(""); S.hudCount:SetText(""); S.hudStreak:SetText("")
    S.fillW, S.fillWarn, S.hudSecs, S.hudKey, S.streakKey = nil, nil, nil, nil, nil
    setText(S.hint, S.why or "")
    return
  end
  local seam = r.seam
  local p = r.pattern
  setText(S.hudName, shortName(p))
  setText(S.hudMode, r.mirror and "Twin Needle: 2 x Stitches" or (r.mono and "Monogram: 5 x Stitches") or "")
  local left = seam:Left()
  local frac = left / max(1, seam.secs)
  local fw = max(1, floor(236 * frac + 0.5))
  if fw ~= S.fillW then S.fillW = fw; S.timeFill:SetWidth(fw) end
  local warn = frac < 0.25
  if warn ~= S.fillWarn then
    S.fillWarn = warn
    S.timeFill:SetVertexColor(warn and 1 or 0.45, warn and 0.4 or 0.85, warn and 0.35 or 0.5)
  end
  local secs = math.ceil(left)
  if secs ~= S.hudSecs then S.hudSecs = secs; S.hudTime:SetText(string.format("%d s", secs)) end
  local done = seam.geo.len > 0 and floor(min(1, seam.s / seam.geo.len) * 100 + 0.5) or 0
  local ck = ((seam.G * 1000 + seam.Y) * 1000 + seam.R) * 1000 + done
  if ck ~= S.hudKey then
    S.hudKey = ck
    S.hudCount:SetText(string.format("%s%d|r  %s%d|r  %s%d|r   %d%%", HEX_G, seam.G, HEX_Y, seam.Y, HEX_R, seam.R, done))
  end
  local streak = (seam.streak or 0)
  local sk = streak >= 10 and streak or (seam.chain and seam.chain >= 2 and -seam.chain) or 0
  if sk ~= S.streakKey then
    S.streakKey = sk
    S.hudStreak:SetText(sk > 0 and string.format("Seam streak %d", sk) or (sk < 0 and string.format("Glint chain %d", -sk) or ""))
  end
  if r.done then setText(S.hint, "")
  elseif not r.begun then
    setText(S.hint, "Press and hold on the needle, then follow the chalk line to the end. Green on the line, gold a little off, red far off.")
  elseif not S.holding then
    setText(S.hint, "The clock is running. Press on the needle, by the ring, to pick it up again.")
  else
    setText(S.hint, "")
  end
end

-- the result card after a seam
function UIPS.ShowResult(res)
  local O = S.result
  local r = res.seam
  O.grade:SetText(string.format("%sGrade %s|r", hex(res.grade.color or WHITE), res.grade.name or res.grade.key))
  O.stats:SetText(string.format("%s%d green|r, %s%d gold|r, %s%d red|r.  Accuracy %d%%, %d of %d glints%s%s.",
    hex(COL.g), r.G, hex(COL.y), r.Y, hex(COL.r), r.R, floor(r.accuracy * 100 + 0.5), r.glintsHit, r.glints,
    r.pricks > 0 and string.format(", %d pin %s", r.pricks, r.pricks == 1 and "prick" or "pricks") or "",
    r.completion < 1 and string.format(", %d%% sewn", floor(r.completion * 100)) or ""))
  -- every reward line has a slot; should a round ever give more, the last slot says how many more
  local nl, slots = #res.lines, #O.lines
  for i, fs in ipairs(O.lines) do
    local l = res.lines[i]
    if i == slots and nl > slots then
      fs:SetText(string.format("...and %d more", nl - slots + 1)); fs:SetTextColor(0.75, 0.75, 0.75); fs:Show()
    elseif l then
      local c = l.color or WHITE
      fs:SetText(l.text); fs:SetTextColor(c[1], c[2], c[3]); fs:Show()
    else fs:SetText(""); fs:Hide() end
  end
  local st = TCF:PSState()
  O.again:SetText((st.mono or 0) > 0 and "Sew a Monogram" or "Sew again")
  -- after the free round there is nothing more to sew: Close only, then the locked card
  setShown(O.again, not res.free)
  O.done:ClearAllPoints()
  if res.free then O.done:SetPoint("BOTTOM", O.content, "BOTTOM", 0, 4) else O.done:SetPoint("BOTTOMLEFT", O.content, "BOTTOM", 6, 4) end
  O:Open()
end

---------------------------------------------------------------- the Sew side panel
local function skillOk(t) return TCF:ProfSkill("tailoring") >= t.skill end
function UIPS.RefreshSide()
  if not S then return end
  local st = TCF:PSState()
  local open = TCF:PSOpen()
  S.side.stitches:SetText(stitchIcon(16) .. " " .. big(st.stitches) .. " Stitches")
  setShown(S.side.pips, open)
  if open then S.side.pips:Refresh() end
  local keep = st.saveFresh and "Saving Fresh rounds" or "Using Fresh rounds"
  S.side.keep:SetText(keep)
  setShown(S.side.keep, open)
  -- the cloth tiers and their patterns
  local selP = curPattern()
  S.selTier = S.selTier or selP.tier
  for i, b in ipairs(S.side.tiers) do
    local t = PS().TIERS[i]
    local ok = open and skillOk(t)
    b.tex:SetDesaturated(not ok)
    if i == S.selTier then b:LockHighlight() else b:UnlockHighlight() end
    setShown(b.sel, i == S.selTier)
  end
  local list = PS().TierPatterns(S.selTier)
  for i, b in ipairs(S.side.pats) do
    local p = list[i]
    b.p = p
    if p then
      local ok, why = TCF:PSPatternOpen(p)
      local stars = TCF:PSStars(p.key)
      b.label:SetText((ok and "" or "|cff888888") .. shortName(p))
      b.stars:SetText(string.rep("|T" .. ART .. "glint:12:12|t", stars) .. string.rep("|T" .. ART .. "glint:12:12:0:0:32:32:0:32:0:32:90:90:90|t", 3 - stars))
      b.icon:SetTexture(TCF.Icon(p.icon)); b.icon:SetDesaturated(not ok)
      setShown(b.selTex, st.sel == p.key)
      b:Show()
    else b:Hide() end
  end
  -- the Twin Needle and the Monogram
  local twin = open and (st.up.twin or 0) >= 1 and PS().TierOf(TCF, st) >= 5
  setShown(S.side.mirror, twin)
  S.side.mirror:SetText(st.mirror and "Twin Needle: on" or "Twin Needle: off")
  setShown(S.side.mono, open and (st.mono or 0) > 0)
  S.side.mono:SetText(string.format("Sew a Monogram (%d)", st.mono or 0))
  -- what this round pays
  local n = open and TCF:PGCharges("ps") or 0
  local info
  if not open then
    info = st.freeTry and "Your free practice round is used." or "One free practice round on Brown Linen Vest."
  elseif st.saveFresh or n < 1 then
    info = "Next round: practice. Stitches, stars and Tailoring skill (5 points a day at most)."
  else
    info = "Next round: Fresh. Trade Gold, Tailoring skill, Silken Thread reputation, TapCoins and a chance at a rare find, on top of 3 times the Stitches."
  end
  S.side.info:SetText(info)
  S.side.spools:SetText(string.format("|T%sspool:16:16|t %d / %d spools   |T%sseam:16:16|t %d seams", ART, st.spools or 0, TCF:PSSpoolCap(st), ART, st.seams or 0))
end

local function buildSide(parent)
  local Ui = U()
  local side = Ui.Panel(parent, 222, TABLE_H, 0.92)
  side:SetPoint("TOPLEFT", TABLE_W + 8, 0)
  S.side = side
  local y = -10
  local title = Ui.Text(side, "GameFontNormal", "Fresh rounds", "LEFT"); title:SetPoint("TOPLEFT", 12, y)
  side.pips = TCF.UI.PG.ChargePips(side, "ps"); side.pips:SetPoint("TOPLEFT", 12, y - 18)
  side.keep = Ui.Button(side, "Using Fresh rounds", 196, 20, function()
    local st = TCF:PSState(); st.saveFresh = not st.saveFresh or nil
    TCF:PlaySound("click"); UIPS.RefreshSide()
  end)
  side.keep:SetPoint("TOPLEFT", 12, y - 52)
  Ui.Tip(side.keep, function(tt)
    tt:AddLine("Fresh rounds", 1, 0.82, 0)
    tt:AddLine("A Fresh round is used when you pick up the needle. Turn this to saving to practise a hard pattern first: practice rounds still give Stitches, stars and Tailoring skill.", 1, 1, 1, true)
  end)
  side.stitches = Ui.Text(side, "GameFontHighlight", "", "LEFT"); side.stitches:SetPoint("TOPLEFT", 12, y - 82)
  side.spools = Ui.Text(side, "GameFontHighlightSmall", "", "LEFT"); side.spools:SetPoint("TOPLEFT", 12, y - 102)
  local sp = CreateFrame("Frame", nil, side); sp:SetSize(200, 18); sp:SetPoint("TOPLEFT", 10, y - 98); sp:EnableMouse(true)
  Ui.Tip(sp, function(tt)
    local st = TCF:PSState()
    tt:AddLine("Spools of Gold Thread", 1, 0.82, 0)
    tt:AddLine(string.format("You hold %d of %d. Each one adds 15%% Masterwork chance to your next Tailoring gear craft, then it is used up.", st.spools or 0, TCF:PSSpoolCap(st)), 1, 1, 1, true)
    tt:AddLine("Earned with an S on a Fresh round.", 0.8, 0.8, 0.8, true)
    tt:AddLine("Finishing Seams", 1, 0.82, 0)
    tt:AddLine("With a Bolt Rack, an A or S on your best cloth gives one (2 a day, hold 2). A Bolt needs one.", 1, 1, 1, true)
  end)
  -- cloth tiers
  local lab = Ui.Text(side, "GameFontNormal", "Cloth", "LEFT"); lab:SetPoint("TOPLEFT", 12, y - 128)
  side.tiers = {}
  for i, t in ipairs(PS().TIERS) do
    local b = CreateFrame("Button", nil, side)
    b:SetSize(28, 28); b:SetPoint("TOPLEFT", 12 + (i - 1) * 33, y - 146)
    b.tex = tex(b, "ARTWORK", TCF.Icon(t.icon)); b.tex:SetAllPoints(); b.tex:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    b.sel = tex(b, "OVERLAY", "Interface\\Buttons\\CheckButtonHilight"); b.sel:SetPoint("TOPLEFT", -3, 3); b.sel:SetPoint("BOTTOMRIGHT", 3, -3)
    if b.sel.SetBlendMode then b.sel:SetBlendMode("ADD") end
    b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    b:SetScript("OnClick", function() S.selTier = i; TCF:PlaySound("click"); UIPS.RefreshSide() end)
    Ui.Tip(b, function(tt)
      tt:AddLine(t.name, 1, 0.82, 0)
      tt:AddLine(string.format("Patterns open at Tailoring %d. Stitches x%.2f.", t.skill, PS().TierMult(i)), 1, 1, 1, true)
      if i == 6 then tt:AddLine("Specialization patterns pay like Runecloth until your Workroom becomes an Atelier.", 0.8, 0.8, 0.8, true) end
      tt:AddLine(string.format("The line: green within %d, gold within %d. %d pins, %d glints.", t.green, t.green + t.gold, t.pins, t.glints), 0.8, 0.8, 0.8, true)
    end)
    side.tiers[i] = b
  end
  side.pats = {}
  for i = 1, 3 do
    local b = CreateFrame("Button", nil, side)
    b:SetSize(198, 34); b:SetPoint("TOPLEFT", 12, y - 182 - (i - 1) * 38)
    local bg = tex(b, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(1, 1, 1, 0.06)
    b.selTex = tex(b, "BORDER"); b.selTex:SetAllPoints(); b.selTex:SetColorTexture(1, 0.82, 0.2, 0.18)
    b.icon = tex(b, "ARTWORK", nil, 28, 28); b.icon:SetPoint("LEFT", 3, 0); b.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    b.label = U().Text(b, "GameFontHighlightSmall", "", "LEFT"); b.label:SetPoint("TOPLEFT", 36, -4); b.label:SetWidth(158)
    if b.label.SetWordWrap then b.label:SetWordWrap(false) end
    b.stars = U().Text(b, "GameFontHighlightSmall", "", "LEFT"); b.stars:SetPoint("BOTTOMLEFT", 36, 3)
    b:SetHighlightTexture("Interface\\Buttons\\UI-Listbox-Highlight2", "ADD")
    b:SetScript("OnClick", function(self)
      if not self.p then return end
      local ok, why = TCF:PSPatternOpen(self.p)
      if not ok then TCF:Print(why); return end
      if S.round and S.round.begun and not S.round.done then return end
      TCF:PSState().sel = self.p.key
      TCF:PlaySound("click")
      newRound(); UIPS.RefreshSide()
    end)
    U().Tip(b, function(tt, self)
      local p = self.p
      if not p then return end
      local t = tierOf(p)
      tt:AddLine(p.name, 1, 0.82, 0)
      tt:AddLine(p.about or "", 1, 1, 1, true)
      local ok, why = TCF:PSPatternOpen(p)
      if not ok then tt:AddLine(why, 1, 0.4, 0.4) end
      local best = TCF:PSState().best[p.key]
      tt:AddLine(string.format("Stars: %d of 3.%s", TCF:PSStars(p.key), best and string.format(" Best score %d%%.", floor(best * 100 + 0.5)) or ""), 0.8, 0.8, 0.8)
      tt:AddLine("B gives 1 star, A 2 and S 3. Three stars on every pattern of a cloth gives the Tailor's Eye.", 0.8, 0.8, 0.8, true)
      if p.spec then tt:AddLine("A " .. p.spec .. " pattern (Tailoring specialization).", 0.75, 0.55, 1, true) end
    end)
    side.pats[i] = b
  end
  side.mirror = Ui.Button(side, "Twin Needle: off", 196, 20, function()
    local st = TCF:PSState()
    if S.round and S.round.begun and not S.round.done then return end
    st.mirror = not st.mirror or nil
    TCF:PlaySound("click"); newRound(); UIPS.RefreshSide()
  end)
  side.mirror:SetPoint("TOPLEFT", 12, y - 302)
  Ui.Tip(side.mirror, function(tt)
    tt:AddLine("Twin Needle", 1, 0.82, 0)
    tt:AddLine("A second needle copies yours on the other half of the cloth. Twice the Stitches, on a smaller and tighter line.", 1, 1, 1, true)
  end)
  side.mono = Ui.Button(side, "Sew a Monogram", 196, 20, function()
    if S.round and S.round.begun and not S.round.done then return end
    S.wantMono = true; TCF:PlaySound("click"); newRound(); UIPS.RefreshSide()
  end)
  side.mono:SetPoint("TOPLEFT", 12, y - 326)
  Ui.Tip(side.mono, function(tt)
    tt:AddLine("Monogram", 1, 0.82, 0)
    tt:AddLine("A 20 second round over your class crest that pays 5 times the Stitches of a round on your best cloth. The Embroidery Hoop gives one after every 5th S grade (hold 3).", 1, 1, 1, true)
    local m = PS().MonogramFor(TCF.db and TCF.db.class)
    tt:AddLine(m.about, 0.8, 0.8, 0.8, true)
  end)
  side.info = Ui.Text(side, "GameFontHighlightSmall", "", "LEFT"); side.info:SetPoint("TOPLEFT", 12, y - 356); side.info:SetWidth(198)
  side.info:SetTextColor(0.9, 0.85, 0.7)
end

local function buildSew(page)
  local Ui = U()
  S = { chalk = {}, pins = {}, glints = {}, drawn = 0 }
  UIPS.S = S
  local tbl = CreateFrame("Frame", nil, page)
  tbl:SetSize(TABLE_W, TABLE_H); tbl:SetPoint("TOPLEFT", 0, 0)
  S.table = tbl
  local wood = tex(tbl, "BACKGROUND", ART .. "table"); wood:SetAllPoints()
  local field = CreateFrame("Frame", nil, tbl)
  field:SetSize(CW, CH); field:SetPoint("TOPLEFT", tbl, "TOPLEFT", FIELD_X, -FIELD_Y)
  TCF.UI.PG.Clip(field)
  S.field = field
  -- the cloth lies on the table under the field (its pinked edges show past the field's clip)
  S.cloth = tex(tbl, "BORDER", ART .. "cloth"); S.cloth:SetPoint("TOPLEFT", field, "TOPLEFT", -14, 12); S.cloth:SetPoint("BOTTOMRIGHT", field, "BOTTOMRIGHT", 14, -12)
  S.stitchPool = linesOf(field)
  S.thread = linesOf(field)
  S.start = tex(field, "OVERLAY", ART .. "start", 30, 30); S.start:SetVertexColor(0.4, 1, 0.5)
  S.needle = tex(field, "OVERLAY", ART .. "needle", 40, 40)
  S.twin = tex(field, "OVERLAY", ART .. "needle", 40, 40); S.twin:SetTexCoord(1, 0, 0, 1)
  S.parts = TCF.UI.PG.Particles(field, { max = 90, level = 30 })
  S.floats = TCF.UI.PG.Floats(field, { max = 10, level = 35 })
  S.banner = TCF.UI.PG.Banner(field, 360, 60); S.banner:ClearAllPoints(); S.banner:SetPoint("TOP", 0, -20)
  S.shake = TCF.UI.PG.Shaker()
  S.stamp = TCF.UI.PG.GradeStamp(field, 110); S.stamp:SetPoint("CENTER", field, "CENTER", 0, 30)
  S.warn = Ui.Text(field, "GameFontNormal", "", "CENTER"); S.warn:SetPoint("BOTTOM", 0, 8); S.warn:SetTextColor(1, 0.45, 0.4); S.warn:Hide()
  -- mouse: press on the needle, hold, follow the line
  field:EnableMouse(true)
  field:SetScript("OnMouseDown", function() UIPS.Press() end)
  field:SetScript("OnMouseUp", function() UIPS.Lift() end)
  field:SetScript("OnHide", function() UIPS.Lift() end)
  -- the HUD over the cloth (under the ruler) and the hint under it
  S.hudName = Ui.Text(tbl, "GameFontNormal", "", "LEFT"); S.hudName:SetPoint("TOPLEFT", 92, -46); S.hudName:SetWidth(150)
  if S.hudName.SetWordWrap then S.hudName:SetWordWrap(false) end
  local tb = tex(tbl, "ARTWORK"); tb:SetSize(240, 14); tb:SetPoint("TOPLEFT", 250, -47); tb:SetColorTexture(0.12, 0.08, 0.06, 0.8)
  S.timeFill = tex(tbl, "OVERLAY", "Interface\\Buttons\\WHITE8X8"); S.timeFill:SetSize(236, 10); S.timeFill:SetPoint("TOPLEFT", 252, -49)
  S.hudTime = Ui.Text(tbl, "GameFontHighlightSmall", "", "CENTER"); S.hudTime:SetPoint("CENTER", tb, "CENTER", 0, 0)
  S.hudCount = Ui.Text(tbl, "GameFontHighlightSmall", "", "RIGHT"); S.hudCount:SetPoint("TOPRIGHT", -44, -48)
  S.hudStreak = Ui.Text(tbl, "GameFontNormalSmall", "", "LEFT"); S.hudStreak:SetPoint("TOPLEFT", 112, -382)
  S.hudStreak:SetTextColor(0.5, 1, 0.5)
  S.hudMode = Ui.Text(tbl, "GameFontNormalSmall", "", "RIGHT"); S.hudMode:SetPoint("TOPRIGHT", -44, -382)
  S.hudMode:SetTextColor(0.78, 0.55, 1)
  S.hint = Ui.Text(tbl, "GameFontHighlightSmall", "", "LEFT"); S.hint:SetPoint("TOPLEFT", 112, -398); S.hint:SetWidth(300)
  S.hint:SetTextColor(0.25, 0.15, 0.08)
  -- the result card
  -- the result card: 13 reward lines (a Fresh S with a new record can give 12), each wrapping onto a
  -- second line when it must, chained so a wrapped line pushes the rest down
  local O = TCF.UI.PG.Overlay(tbl, { w = 520, h = 380, title = "Seam finished", dim = 0.35 })
  S.result = O
  O.grade = Ui.Text(O.content, "GameFontNormalLarge", "", "CENTER"); O.grade:SetPoint("TOP", 0, -2)
  O.stats = Ui.Text(O.content, "GameFontHighlightSmall", "", "CENTER"); O.stats:SetPoint("TOP", 0, -26); O.stats:SetWidth(490)
  O.lines = {}
  for i = 1, 13 do
    local fs = Ui.Text(O.content, "GameFontHighlightSmall", "", "LEFT"); fs:SetWidth(484)
    if i == 1 then fs:SetPoint("TOPLEFT", 14, -54) else fs:SetPoint("TOPLEFT", O.lines[i - 1], "BOTTOMLEFT", 0, -3) end
    if fs.SetWordWrap then fs:SetWordWrap(true) end
    O.lines[i] = fs
  end
  O.again = Ui.Button(O.content, "Sew again", 130, 22, function()
    O:Close(); S.stamp:Hide()
    if (TCF:PSState().mono or 0) > 0 then S.wantMono = true end
    newRound(); UIPS.RefreshSide(); UIPS.CheckLocked()
  end)
  O.again:SetPoint("BOTTOMRIGHT", O.content, "BOTTOM", -6, 4)
  O.done = Ui.Button(O.content, "Close", 130, 22, function()
    O:Close(); S.stamp:Hide(); S.wantMono = false; newRound(); UIPS.RefreshSide(); UIPS.CheckLocked()
  end)
  O.done:SetPoint("BOTTOMLEFT", O.content, "BOTTOM", 6, 4)
  -- the locked card for cats that are not cloth cats
  local L = TCF.UI.PG.Overlay(tbl, { w = 420, h = 190, title = "Pattern Stitch", dim = 0.5 })
  S.locked = L
  L.text = Ui.Text(L.content, "GameFontHighlight", "", "CENTER"); L.text:SetPoint("TOP", 0, -6); L.text:SetWidth(390)
  L.try = Ui.Button(L.content, "Try a free round", 150, 22, function()
    L:Close(); S.tried = true; newRound(); UIPS.RefreshSide()
  end)
  L.try:SetPoint("BOTTOM", 0, 8)
  UIPS.BuildSmallNote(tbl)
  buildSide(page)
  -- the loop: fixed steps for the seam, a render every frame
  TCF.UI.PG.Driver(page, { step = 1 / 60, max = 8, onStep = function(dt) UIPS.Step(dt) end, onRender = function(e) UIPS.Render(e) end })
end

-- the kittens' basket was collected: say what it held (on opening the view, or the Collect button)
function UIPS.Collected(whole, extra, opening)
  whole = tonumber(whole) or 0
  local spools = type(extra) == "table" and tonumber(extra.spool) or 0
  if whole < 1 and spools < 1 then return end
  local msg = whole >= 1 and string.format("Your kittens sewed %s Stitches", big(whole)) or "Your kittens"
  if spools >= 1 then
    msg = msg .. (whole >= 1 and " and wound " or " wound ") .. (spools == 1 and "a Spool of Gold Thread" or (spools .. " Spools of Gold Thread"))
  end
  msg = msg .. (opening and " while you were away." or ".")
  TCF:PGSound("loot", 2)
  TCF:Print(msg)
  -- a banner over whichever tab is showing (chat lines are off for many players)
  local b = view and view.welcome
  if b then
    local sub = whole >= 1 and string.format("%s %s Stitches from your kittens", stitchIcon(16), big(whole)) or "A Spool of Gold Thread from your kittens"
    if whole >= 1 and spools >= 1 then sub = sub .. ", and a spool" end
    b:Play(opening and "Welcome back" or "The kittens' basket", sub, GOLD)
  end
end

-- the compact window draws the cloth at half size: a card that says so, once per visit
function UIPS.BuildSmallNote(tbl)
  local Ui = U()
  local N = TCF.UI.PG.Overlay(tbl, { w = 460, h = 200, title = "A small window", dim = 0.5 })
  S.small = N
  N.text = Ui.Text(N.content, "GameFontNormalLarge", "", "CENTER"); N.text:SetPoint("TOP", 0, -6); N.text:SetWidth(430)
  N.text:SetText("Pattern Stitch needs a steady paw, and the compact window makes the cloth and its chalk line very small. It plays best in the full window.")
  N.full = Ui.Button(N.content, "Full window", 150, 24, function()
    N:Close(); S.smallOk = true
    local win = TCF.window
    if win and win.SetCompact then win:SetCompact(false) end
  end)
  N.full:SetPoint("BOTTOMRIGHT", N.content, "BOTTOM", -6, 8)
  N.here = Ui.Button(N.content, "Play here", 150, 24, function() N:Close(); S.smallOk = true end)
  N.here:SetPoint("BOTTOMLEFT", N.content, "BOTTOM", 6, 8)
  Ui.Tip(N.full, function(tt)
    tt:AddLine("Full window", 1, 0.82, 0)
    tt:AddLine("Turns off the compact view. The window's layout button turns it on again.", 1, 1, 1, true)
  end)
end
function UIPS.CheckSmall()
  if not (S and S.small) then return end
  local win = TCF.window
  local compact = win and win.IsCompact and win:IsCompact()
  if not compact then if S.small:IsShown() then S.small:Hide() end; return end
  if S.smallOk or (S.round and S.round.begun and not S.round.done) or S.locked:IsShown() then return end
  if not S.small:IsShown() then S.small:Open() end
end

function UIPS.CheckLocked()
  if not S then return end
  local st = TCF:PSState()
  if TCF:PSOpen() then S.locked:Hide(); return end
  local L = S.locked
  if S.tried and not st.freeTry then return end
  local cl = TCF.CLASS_BY_KEY and TCF.CLASS_BY_KEY[TCF.db.class]
  L.text:SetText("Pattern Stitch is the Tailoring game of Mage, Priest and Warlock cats, whose trade is cloth.\n\n" ..
    (st.freeTry and "Your free practice round is used. Play it with a cloth cat for Stitches, the Workroom and Trade Gold."
      or string.format("Your %s cat can sew one free practice round on Brown Linen Vest. It pays nothing, it's just to see how it feels.", cl and cl.name or "")))
  setShown(L.try, not st.freeTry)
  if not L:IsShown() then L:Open() end
end

---------------------------------------------------------------- the Workroom
local function buildRoom(page)
  local Ui = U()
  local R = {}
  S.room = R
  local back = tex(page, "BACKGROUND", ART .. "workroom"); back:SetPoint("TOPLEFT", 0, 0); back:SetSize(870, 150)
  back:SetTexCoord(0, 1, 0.1, 0.72)
  local shade = tex(page, "BORDER"); shade:SetPoint("TOPLEFT", 0, 0); shade:SetSize(870, 150); shade:SetColorTexture(0, 0, 0, 0.35)
  R.tier = Ui.Text(page, "GameFontNormalLarge", "", "LEFT"); R.tier:SetPoint("TOPLEFT", 16, -12)
  R.next = Ui.Text(page, "GameFontHighlightSmall", "", "LEFT"); R.next:SetPoint("TOPLEFT", 16, -36); R.next:SetWidth(420)
  R.stitches = Ui.Text(page, "GameFontHighlightLarge", "", "LEFT"); R.stitches:SetPoint("TOPLEFT", 16, -78)
  R.mult = Ui.Text(page, "GameFontHighlightSmall", "", "LEFT"); R.mult:SetPoint("TOPLEFT", 16, -102); R.mult:SetWidth(420)
  -- the kittens' basket
  local kb = Ui.Panel(page, 300, 130, 0.9); kb:SetPoint("TOPRIGHT", -10, -10)
  R.kb = kb
  local kic = tex(kb, "ARTWORK", ART .. "kitten", 48, 48); kic:SetPoint("TOPLEFT", 10, -10)
  R.kTitle = Ui.Text(kb, "GameFontNormal", "Apprentice Kittens", "LEFT"); R.kTitle:SetPoint("TOPLEFT", 66, -12)
  R.kRate = Ui.Text(kb, "GameFontHighlightSmall", "", "LEFT"); R.kRate:SetPoint("TOPLEFT", 66, -32); R.kRate:SetWidth(224)
  local bar = tex(kb, "ARTWORK"); bar:SetSize(276, 12); bar:SetPoint("TOPLEFT", 12, -74); bar:SetColorTexture(0.1, 0.08, 0.12, 0.9)
  R.kFill = tex(kb, "OVERLAY", "Interface\\Buttons\\WHITE8X8"); R.kFill:SetSize(1, 10); R.kFill:SetPoint("TOPLEFT", 13, -75); R.kFill:SetVertexColor(1, 0.8, 0.3)
  R.kAmt = Ui.Text(kb, "GameFontHighlightSmall", "", "LEFT"); R.kAmt:SetPoint("TOPLEFT", 12, -90)
  R.collect = Ui.Button(kb, "Collect", 90, 22, function()
    UIPS.Collected(TCF:PSCollect())
    UIPS.Refresh()
  end)
  R.collect:SetPoint("BOTTOMRIGHT", -10, 8)
  Ui.Tip(kb, function(tt)
    local st = TCF:PSState()
    tt:AddLine("Apprentice Kittens", 1, 0.82, 0)
    tt:AddLine("Each kitten sews Stitches by itself, also while you're away (at the Night Lamp's share, 24 hours at most). The basket holds a day of their work: collect it here.", 1, 1, 1, true)
    tt:AddLine(string.format("They never sew more than 8 of your reference rounds an hour. Your reference round is the average of your 5 best rounds this Season: %s.", big(TCF:PGRef("ps"))), 0.8, 0.8, 0.8, true)
    tt:AddLine("Kittens never earn gold, TapCoins, reputation, rare finds, stars or Finishing Seams.", 0.8, 0.8, 0.8, true)
  end)
  -- the upgrades: 3 columns of cards
  R.cards = {}
  for i, u in ipairs(PS().UPGRADES) do
    local col, row = (i - 1) % 3, floor((i - 1) / 3)
    local c = Ui.Panel(page, 284, 52, 0.9); c:SetPoint("TOPLEFT", col * 290, -158 - row * 56)
    c.u = u
    c.icon = tex(c, "ARTWORK", TCF.Icon(u.icon), 36, 36); c.icon:SetPoint("LEFT", 8, 0); c.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    c.name = Ui.Text(c, "GameFontNormalSmall", u.name, "LEFT"); c.name:SetPoint("TOPLEFT", 50, -8)
    c.lv = Ui.Text(c, "GameFontHighlightSmall", "", "LEFT"); c.lv:SetPoint("TOPLEFT", 50, -24); c.lv:SetWidth(124)
    c.buy = Ui.Button(c, "Buy", 96, 22, function()
      local ok, why = TCF:PSBuy(u.key)
      if ok then TCF:PlaySound("buy") elseif why then TCF:Print(why) end
      UIPS.Refresh()
    end)
    c.buy:SetPoint("RIGHT", -8, 0)
    Ui.Tip(c, function(tt)
      local st = TCF:PSState()
      tt:AddLine(u.name, 1, 0.82, 0)
      tt:AddLine(u.text, 1, 1, 1, true)
      tt:AddLine(string.format("Level %d of %d.", st.up[u.key] or 0, u.max), 0.8, 0.8, 0.8)
      if PS().TierOf(TCF, st) < u.tier then tt:AddLine(string.format("Opens with the %s.", PS().WORKROOM[u.tier].name), 1, 0.5, 0.4) end
      tt:AddLine("A Season close starts every upgrade over, except what your Thimbles keep.", 0.7, 0.7, 0.7, true)
    end)
    R.cards[i] = c
  end
  -- Bolts
  local bp = Ui.Panel(page, 870, 66, 0.9); bp:SetPoint("TOPLEFT", 0, -386)
  R.bp = bp
  local bic = tex(bp, "ARTWORK", ART .. "bolt", 44, 44); bic:SetPoint("LEFT", 10, 0)
  R.bTitle = Ui.Text(bp, "GameFontNormal", "Bolts for the Silken Thread", "LEFT"); R.bTitle:SetPoint("TOPLEFT", 62, -10)
  R.bText = Ui.Text(bp, "GameFontHighlightSmall", "", "LEFT"); R.bText:SetPoint("TOPLEFT", 62, -30); R.bText:SetWidth(520)
  R.make = Ui.Button(bp, "Make a Bolt", 120, 22, function()
    local ok, why = TCF:PSMakeBolt()
    if ok then TCF:PlaySound("click") elseif why then TCF:Print(why) end
    UIPS.Refresh()
  end)
  R.make:SetPoint("RIGHT", -140, 0)
  R.sell = Ui.Button(bp, "Sell a Bolt", 120, 22, function()
    local ok, gold, secs = TCF:PSSellBolt()
    if ok then
      TCF:PGSound("loot", 2)
      TCF:Print(string.format("The Silken Thread bought a Bolt for %s Trade Gold.", TCF.GoldStr(gold or 0)))
    elseif gold then TCF:Print(gold) end
    UIPS.Refresh()
  end)
  R.sell:SetPoint("RIGHT", -12, 0)
  Ui.Tip(bp, function(tt)
    local st = TCF:PSState()
    tt:AddLine("Bolts", 1, 0.82, 0)
    tt:AddLine("A Bolt takes Stitches and a Finishing Seam. The Silken Thread buys 2 a day, each for Trade Gold worth seconds of your cloth income (300, plus 100 a Bolt Rack level).", 1, 1, 1, true)
    tt:AddLine("Finishing Seams come from an A or S on your best cloth, by hand, so Bolt gold always needs some sewing.", 0.8, 0.8, 0.8, true)
  end)
end

local function refreshRoom()
  local R = S.room
  local st = TCF:PSState()
  local t, row = TCF:PSTier()
  local open = TCF:PSOpen()
  R.tier:SetText(string.format("%s  |cffbbbbbb(tier %d of 5)|r", row.name, t))
  local W = PS().WORKROOM
  local nxt = W[t + 1]
  if nxt then
    local need = { string.format("%s Stitches this Season", big(nxt.season)) }
    if nxt.skill then need[#need + 1] = "Tailoring " .. nxt.skill end
    if nxt.rank then need[#need + 1] = nxt.rank .. " with the Silken Thread" end
    if nxt.renownEver then need[#need + 1] = nxt.renownEver .. " Renown earned" end
    R.next:SetText(string.format("Next: %s. Needs %s. You have %s this Season.", nxt.name, table.concat(need, ", "), big(st.season)))
  else
    R.next:SetText("The finest workroom in Stormwind. Every upgrade is open.")
  end
  R.stitches:SetText(stitchIcon(20) .. " " .. big(st.stitches) .. " Stitches")
  R.mult:SetText(string.format("Your Stitches x%.2f (Sharper Needle, %d Thimbles%s%s)", TCF:PSMult(), st.thimbles,
    (TCF.RenownPerk and TCF:RenownPerk("nimble") or 0) > 0 and ", Nimble Needle" or "", (st.up.ledger or 0) > 0 and ", Tailor's Ledger" or ""))
  -- kittens
  local kits = st.up.kitten or 0
  local rate = TCF:PGIdleRate("ps")
  local cart = TCF:PGIdleCart("ps")
  local cap = TCF:PGIdleCap("ps")
  if kits <= 0 then
    R.kRate:SetText(t >= 2 and "Hire a kitten below to sew while you're away." or "Kittens join you at the Tailor's Stall.")
  elseif rate <= 0 then
    R.kRate:SetText(string.format("%d %s waiting for a pattern. Sew one round this Season.", kits, kits == 1 and "kitten" or "kittens"))
  else
    R.kRate:SetText(string.format("%d %s: %s Stitches a minute.", kits, kits == 1 and "kitten" or "kittens", big(rate * 60)))
  end
  R.kFill:SetWidth(max(1, 274 * (cap > 0 and min(1, cart.amt / cap) or 0)))
  R.kAmt:SetText(string.format("%s in the basket%s", big(cart.amt), cart.full and " (full)" or ""))
  R.collect:SetEnabled(open and cart.amt >= 1)
  for _, c in ipairs(R.cards) do
    local u = c.u
    local lv = st.up[u.key] or 0
    local cost = TCF:PSUpgradeCost(u.key)
    local lockedTier = t < u.tier
    c.lv:SetText(lockedTier and ("|cff999999Opens with the " .. W[u.tier].name .. "|r") or string.format("Level %d / %d", lv, u.max))
    c.icon:SetDesaturated(lockedTier)
    if not cost then c.buy:SetText("Max"); c.buy:SetEnabled(false)
    else
      c.buy:SetText(big(cost)); c.buy:SetEnabled(open and not lockedTier and st.stitches >= cost)
    end
  end
  local rack = (st.up.rack or 0) >= 1
  if rack then
    R.bText:SetText(string.format("%d of 2 on the rack. %d Finishing %s. A Bolt costs %s Stitches and a seam, and sells for %d seconds of cloth income (2 a day, %d sold today).",
      st.bolts, st.seams, st.seams == 1 and "Seam" or "Seams", big(TCF:PSBoltCost()), TCF:PSBoltSecs(), TCF:PGUsed("ps", "payouts_bolt", "day")))
  else
    R.bText:SetText("Buy a Bolt Rack (Workroom tier) to turn Stitches and Finishing Seams into Bolts the Silken Thread buys for Trade Gold.")
  end
  R.make:SetEnabled(open and rack and st.seams >= 1 and st.bolts < 2 and st.stitches >= TCF:PSBoltCost())
  R.sell:SetEnabled(open and st.bolts >= 1 and TCF:PGUsed("ps", "payouts_bolt", "day") < 2)
end

---------------------------------------------------------------- the Pattern Book
local function miniLine(parent, p, w, h)
  -- the pattern's line, small: 30 dots
  local geo = PS().Geometry(p.key)
  local c = chalkColor(p)
  for k = 0, 29 do
    local x, y = PS().PointAt(geo, geo.len * k / 29)
    local d = tex(parent, "ARTWORK", nil, 2, 2)
    d:SetColorTexture(c[1], c[2], c[3], 0.95)
    d:ClearAllPoints(); d:SetPoint("CENTER", parent, "TOPLEFT", x / CW * w, -y / CH * h)
  end
end

local function buildBook(page)
  local Ui = U()
  local B = { rows = {} }
  S.book = B
  B.title = Ui.Text(page, "GameFontNormalLarge", "", "LEFT"); B.title:SetPoint("TOPLEFT", 6, -4)
  B.sub = Ui.Text(page, "GameFontHighlightSmall", "", "LEFT"); B.sub:SetPoint("TOPLEFT", 6, -26); B.sub:SetWidth(850)
  for i, t in ipairs(PS().TIERS) do
    local row = { cards = {} }
    local y = -48 - (i - 1) * 68
    local ic = tex(page, "ARTWORK", TCF.Icon(t.icon), 30, 30); ic:SetPoint("TOPLEFT", 6, y - 6); ic:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    row.name = Ui.Text(page, "GameFontNormalSmall", t.name, "LEFT"); row.name:SetPoint("TOPLEFT", 42, y - 6)
    row.eye = Ui.Text(page, "GameFontHighlightSmall", "", "LEFT"); row.eye:SetPoint("TOPLEFT", 42, y - 22); row.eye:SetWidth(140)
    local eyeF = CreateFrame("Frame", nil, page); eyeF:SetSize(170, 40); eyeF:SetPoint("TOPLEFT", 4, y - 4); eyeF:EnableMouse(true)
    Ui.Tip(eyeF, function(tt)
      tt:AddLine("Tailor's Eye: " .. t.name, 1, 0.82, 0)
      tt:AddLine("Three stars on all three patterns of this cloth: +2% Masterwork chance on your Tailoring gear crafts whose finest cloth is this one or better.", 1, 1, 1, true)
      tt:AddLine("Each cloth's Eye adds up (all six: +12%). The Masterwork chance never goes past 50%.", 0.8, 0.8, 0.8, true)
    end)
    for k, p in ipairs(PS().TierPatterns(i)) do
      local c = Ui.Panel(page, 222, 62, 0.9); c:SetPoint("TOPLEFT", 180 + (k - 1) * 228, y)
      local pv = CreateFrame("Frame", nil, c); pv:SetSize(84, 46); pv:SetPoint("LEFT", 8, 0)
      local bg = tex(pv, "BACKGROUND"); bg:SetAllPoints()
      local pc = patternColor(p); bg:SetColorTexture(pc[1] * 0.9, pc[2] * 0.9, pc[3] * 0.9, 1)
      c.preview, c.p = pv, p
      c.name = Ui.Text(c, "GameFontNormalSmall", shortName(p), "LEFT"); c.name:SetPoint("TOPLEFT", 98, -8); c.name:SetWidth(118)
      if c.name.SetWordWrap then c.name:SetWordWrap(false) end
      c.stars = Ui.Text(c, "GameFontHighlightSmall", "", "LEFT"); c.stars:SetPoint("TOPLEFT", 98, -26)
      c.best = Ui.Text(c, "GameFontDisableSmall", "", "LEFT"); c.best:SetPoint("TOPLEFT", 98, -42)
      Ui.Tip(c, function(tt)
        tt:AddLine(p.name, 1, 0.82, 0)
        tt:AddLine(p.about or "", 1, 1, 1, true)
        local ok, why = TCF:PSPatternOpen(p)
        if not ok then tt:AddLine(why, 1, 0.4, 0.4) end
        tt:AddLine("Click to choose it on the Sew tab.", 0.6, 0.8, 1)
      end)
      c:EnableMouse(true)
      c:SetScript("OnMouseUp", function()
        local ok, why = TCF:PSPatternOpen(p)
        if not ok then TCF:Print(why); return end
        if S.round and S.round.begun and not S.round.done then return end
        TCF:PSState().sel = p.key; S.selTier = p.tier
        newRound(); UIPS.SelectTab("sew")
      end)
      row.cards[k] = c
    end
    B.rows[i] = row
  end
end

local function refreshBook()
  local B = S.book
  local st = TCF:PSState()
  local total = PS().BookStars(st)
  B.title:SetText(string.format("Pattern Book  |cffffd100%d / %d stars|r", total, 3 * #PS().PATTERNS))
  B.sub:SetText("B gives 1 star, A 2 and S 3. Three stars on all three patterns of a cloth give the Tailor's Eye. Every pattern at 3 stars: the title Seamstress of Stormwind.")
  for i, row in ipairs(B.rows) do
    local eye = PS().Eye(st, i)
    row.eye:SetText(eye and "|cffb98affTailor's Eye: +2% Masterwork|r" or "|cff888888Tailor's Eye: 9 stars|r")
    for _, c in ipairs(row.cards) do
      if not c.drawn then c.drawn = true; miniLine(c.preview, c.p, 84, 46) end
      local n = st.stars[c.p.key] or 0
      c.stars:SetText(string.rep("|T" .. ART .. "glint:14:14|t", n) .. string.rep("|T" .. ART .. "glint:14:14:0:0:32:32:0:32:0:32:90:90:90|t", 3 - n))
      local best = st.best[c.p.key]
      local ok = TCF:PSPatternOpen(c.p)
      c.best:SetText(not ok and string.format("Tailoring %d", tierOf(c.p).skill) or (best and string.format("Best %d%%", floor(best * 100 + 0.5)) or "Not sewn yet"))
    end
  end
end

---------------------------------------------------------------- the Season
local function buildSeason(page)
  local Ui = U()
  local Z = {}
  S.season = Z
  local top = Ui.Panel(page, 420, 210, 0.9); top:SetPoint("TOPLEFT", 0, 0)
  local th = tex(top, "ARTWORK", ART .. "thimble", 56, 56); th:SetPoint("TOPLEFT", 12, -12)
  Z.held = Ui.Text(top, "GameFontNormalLarge", "", "LEFT"); Z.held:SetPoint("TOPLEFT", 78, -16)
  Z.bonus = Ui.Text(top, "GameFontHighlightSmall", "", "LEFT"); Z.bonus:SetPoint("TOPLEFT", 78, -42); Z.bonus:SetWidth(330)
  Z.life = Ui.Text(top, "GameFontHighlightSmall", "", "LEFT"); Z.life:SetPoint("TOPLEFT", 14, -80); Z.life:SetWidth(396)
  Z.gain = Ui.Text(top, "GameFontNormal", "", "LEFT"); Z.gain:SetPoint("TOPLEFT", 14, -118); Z.gain:SetWidth(396)
  Z.close = Ui.Button(top, "Close the Season", 180, 24, function() Z.confirm:Open() end)
  Z.close:SetPoint("BOTTOMLEFT", 14, 14)
  Ui.Tip(Z.close, function(tt)
    tt:AddLine("Close the Season", 1, 0.82, 0)
    tt:AddLine("You get the Thimbles shown. Your Stitches, this Season's Stitches and your upgrades start over, except what your Thimbles keep. Kittens stay hired only as far as your Thimbles keep them.", 1, 1, 1, true)
    tt:AddLine("Stars, records, spools, Finishing Seams, Bolts, Fresh rounds and every daily limit stay as they are.", 0.8, 0.8, 0.8, true)
  end)
  -- the Silver Thimble look (50 Thimbles): the Shears on the spots page and the needle here
  Z.silver = Ui.Button(top, "Silver Thimble: on", 190, 24, function()
    local st = TCF:PSState()
    TCF:PSSetSilver(st.silverOff and true or false)
    TCF:PlaySound("click")
    UIPS.Refresh()
    if S.round then UIPS.DrawPattern() end
  end)
  Z.silver:SetPoint("BOTTOMRIGHT", -14, 14)
  Ui.Tip(Z.silver, function(tt)
    tt:AddLine("Silver Thimble", 1, 0.82, 0)
    tt:AddLine("Your 50 Thimble look: your Shears on the spots page shine silver and get the name Silver, and you sew with a silver needle. It is a look only. The Hall of Renown's Gilded Tool shows instead while it is on.", 1, 1, 1, true)
  end)
  local C = TCF.UI.PG.Overlay(page, { w = 420, h = 180, title = "Close the Season", dim = 0.5 })
  Z.confirm = C
  C.text = Ui.Text(C.content, "GameFontHighlight", "", "CENTER"); C.text:SetPoint("TOP", 0, -6); C.text:SetWidth(390)
  local yes = Ui.Button(C.content, "Close it", 130, 22, function()
    C:Close()
    local gain, why = TCF:PSCloseSeason()
    if gain then
      TCF:PGSound("level", 1)
      TCF:Print(string.format("Season closed: +%d Thimbles (%d in all).%s", gain, TCF:PSState().thimbles, PS().lastCloseSpool and " The kittens wound a Spool of Gold Thread for the new Season." or ""))
    elseif why == "gain" then TCF:Print("You need at least 3 new Thimbles to close a Season.")
    elseif why then TCF:Print(why) end
    UIPS.Refresh()
  end)
  yes:SetPoint("BOTTOMRIGHT", C.content, "BOTTOM", -6, 6); Z.yes = yes
  local no = Ui.Button(C.content, "Not yet", 130, 22, function() C:Close() end)
  no:SetPoint("BOTTOMLEFT", C.content, "BOTTOM", 6, 6)
  C:SetScript("OnShow", function()
    local gain = TCF:PSSeasonGain()
    C.text:SetText(string.format("Close this Season for %d Thimbles? Your Stitches and upgrades start over, except what your Thimbles keep. Every Thimble is +10%% Stitches for good.", gain))
  end)
  -- Thimble milestones, Workroom tiers and the wall
  local function list(x, y, w, title, n)
    local p = Ui.Panel(page, w, 14 + 16 * n + 22, 0.9); p:SetPoint("TOPLEFT", x, y)
    local t = Ui.Text(p, "GameFontNormal", title, "LEFT"); t:SetPoint("TOPLEFT", 10, -8)
    p.rows = {}
    for i = 1, n do
      local fs = Ui.Text(p, "GameFontHighlightSmall", "", "LEFT"); fs:SetPoint("TOPLEFT", 10, -26 - (i - 1) * 16); fs:SetWidth(w - 20)
      if fs.SetWordWrap then fs:SetWordWrap(false) end
      p.rows[i] = fs
    end
    return p
  end
  Z.keeps = list(430, 0, 440, "Thimble milestones (kept for good)", #PS().THIMBLE_KEEPS)
  Z.tiers = list(430, -150, 440, "Workroom tiers (earned again each Season)", #PS().WORKROOM)
  Z.wall = list(0, -220, 420, "The Workroom wall", #PS().WALL)
  local tipF = CreateFrame("Frame", nil, page); tipF:SetAllPoints(Z.keeps); tipF:EnableMouse(true)
  Ui.Tip(tipF, function(tt)
    tt:AddLine("Thimble milestones", 1, 0.82, 0)
    for _, k in ipairs(PS().THIMBLE_KEEPS) do tt:AddLine(string.format("%d: %s", k.n, k.text), 1, 1, 1, true) end
  end)
  local tipT = CreateFrame("Frame", nil, page); tipT:SetAllPoints(Z.tiers); tipT:EnableMouse(true)
  Ui.Tip(tipT, function(tt)
    tt:AddLine("Workroom tiers", 1, 0.82, 0)
    tt:AddLine("Each tier opens with Stitches sewn this Season, and the later ones also need your real Tailoring skill, your Silken Thread rank and Renown earned with this cat. Closing a Season starts the Stitches over, so you earn the tiers again (faster with every Thimble).", 1, 1, 1, true)
    for i, w in ipairs(PS().WORKROOM) do
      if i > 1 then
        local need = { string.format("%s Stitches this Season", big(w.season)) }
        if w.skill then need[#need + 1] = "Tailoring " .. w.skill end
        if w.rank then need[#need + 1] = w.rank .. " with the Silken Thread" end
        if w.renownEver then need[#need + 1] = w.renownEver .. " Renown" end
        tt:AddLine(w.name .. ": " .. table.concat(need, ", "), 0.85, 0.85, 0.85, true)
      end
    end
  end)
  local tipW = CreateFrame("Frame", nil, page); tipW:SetAllPoints(Z.wall); tipW:EnableMouse(true)
  Ui.Tip(tipW, function(tt)
    tt:AddLine("The Workroom wall", 1, 0.82, 0)
    tt:AddLine("Small goals that hang a framed keepsake on your wall. They give nothing else, just bragging rights.", 1, 1, 1, true)
    for _, w in ipairs(PS().WALL) do tt:AddLine(w.name .. ": " .. w.text, 0.85, 0.85, 0.85, true) end
  end)
  Z.titles = Ui.Text(page, "GameFontHighlightSmall", "", "LEFT"); Z.titles:SetPoint("TOPLEFT", 6, -330); Z.titles:SetWidth(420)
end

local function refreshSeason()
  local Z = S.season
  local st = TCF:PSState()
  Z.held:SetText(string.format("%d Thimbles", st.thimbles))
  Z.bonus:SetText(string.format("+%d%% Stitches for good. Season %d.", 10 * st.thimbles, (st.seasons or 0) + 1))
  local total = PS().SEASON_DIV * (st.thimbles + 1) ^ 2
  Z.life:SetText(string.format("Lifetime Stitches: %s. The next Thimble at %s lifetime Stitches.", big(st.life), big(total)))
  local gain = TCF:PSSeasonGain()
  Z.gain:SetText(gain >= PS().SEASON_MIN and string.format("Closing now gives |cffffd100%d Thimbles|r.", gain)
    or string.format("Closing needs at least %d new Thimbles (you would get %d).", PS().SEASON_MIN, gain))
  Z.close:SetEnabled(TCF:PSOpen() and gain >= PS().SEASON_MIN and not (S.round and S.round.begun and not S.round.done))
  setShown(Z.silver, PS().SilverOwned(TCF))
  Z.silver:SetText(st.silverOff and "Silver Thimble: off" or "Silver Thimble: on")
  for i, k in ipairs(PS().THIMBLE_KEEPS) do
    local ok = st.thimbles >= k.n
    Z.keeps.rows[i]:SetText(string.format("%s%d|r  %s", ok and "|cff66ff66" or "|cff888888", k.n, k.short or k.text))
  end
  local t = TCF:PSTier()
  for i, w in ipairs(PS().WORKROOM) do
    local ok = t >= i
    local need = { i == 1 and "where every tailor starts" or string.format("%s Stitches", big(w.season)) }
    if w.skill then need[#need + 1] = "Tailoring " .. w.skill end
    if w.rank then need[#need + 1] = w.rank end
    if w.renownEver then need[#need + 1] = w.renownEver .. " Renown" end
    Z.tiers.rows[i]:SetText(string.format("%s%s|r  %s", ok and "|cff66ff66" or "|cff888888", w.name, table.concat(need, ", ")))
  end
  for i, w in ipairs(PS().WALL) do
    local ok = st.wall[w.key]
    Z.wall.rows[i]:SetText(string.format("%s%s|r  %s", ok and "|cffffd100" or "|cff888888", w.name, ok and "on the wall" or (w.short or w.text)))
  end
  Z.titles:SetText("Titles: the Needleworker (25 Thimbles), the Couturier (100), Royal Tailor (250, with Bobbin the white cat), Seamstress of Stormwind (54 stars).")
end

---------------------------------------------------------------- tabs and the view
function UIPS.SelectTab(key)
  if not view then return end
  view.tabKey = key
  for _, b in ipairs(view.tabs) do
    if b.key == key then b:LockHighlight() else b:UnlockHighlight() end
  end
  for k, p in pairs(view.pages) do setShown(p, k == key) end
  UIPS.Refresh()
end

function UIPS.Refresh()
  if not (view and S) then return end
  -- another cat now: its own round (a seam in progress stays with the cat that started it)
  if S.cls ~= (TCF.db and TCF.db.class) and not (S.round and S.round.begun and not S.round.done) then
    S.result:Hide(); S.stamp:Hide(); S.locked:Hide(); S.tried = nil
    newRound()
  end
  local k = view.tabKey or "sew"
  if k == "sew" then UIPS.RefreshSide(); UIPS.CheckLocked(); UIPS.CheckSmall()
  elseif k == "room" then refreshRoom()
  elseif k == "book" then refreshBook()
  elseif k == "season" then refreshSeason() end
  local st = TCF:PSState()
  local t, row = TCF:PSTier()
  view:SetSign(nil, string.format("%s  %s %s", row.name, stitchIcon(12), big(st.stitches)))
end

local function build(win)
  local Ui = U()
  view = TCF.UI.PG.Takeover(win, { key = "ps", title = "Pattern Stitch", sub = "Cutting Table", icon = "Trade_Tailoring",
    backTip = "Back to the Professions page. An unfinished seam is finished as it stands.",
    onOpen = function(v)
      local whole, extra = TCF:PSCollect()
      if not S.round or S.round.done then S.resultIn = nil; newRound() end
      UIPS.SelectTab(v.tabKey or "sew")
      UIPS.Collected(whole, extra, true)
    end,
    onClose = function(v)
      S.resultIn = nil
      if S.round and S.round.begun and not S.round.done then
        PS().Abandon(TCF, S.round)
        S.result:Hide(); S.stamp:Hide()
      end
      S.locked:Hide()
      S.round = nil
      S.smallOk = nil
    end })
  UIPS.view = view
  -- shown again after a main tab (maybe on another cat): bring the scene up to date
  if view.HookScript then view:HookScript("OnShow", function() UIPS.Refresh() end) end
  view.tabs, view.pages = {}, {}
  for i, t in ipairs(TABS) do
    local b = Ui.Button(view.top, t.name, 130, 24, function() TCF:PlaySound("click"); UIPS.SelectTab(t.key) end)
    b:SetPoint("TOPLEFT", (i - 1) * 134, 0)
    b.key = t.key
    Ui.Tip(b, function(tt) tt:AddLine(t.name, 1, 0.82, 0); tt:AddLine(t.tip, 1, 1, 1, true) end)
    view.tabs[i] = b
    local p = CreateFrame("Frame", nil, view.area); p:SetAllPoints(); p:Hide()
    view.pages[t.key] = p
  end
  -- the kittens' basket banner, over every tab
  view.welcome = TCF.UI.PG.Banner(view.area, 420, 64)
  view.welcome:ClearAllPoints(); view.welcome:SetPoint("TOP", 0, -150)
  if view.welcome.SetFrameLevel and view.area.GetFrameLevel then view.welcome:SetFrameLevel((view.area:GetFrameLevel() or 1) + 90) end
  view.welcome:SetScript("OnUpdate", function(self, e) self:Update(e) end)
  local help = Ui.Button(view.top, "How it works", 120, 24, function() UIPS.Help() end)
  help:SetPoint("TOPRIGHT", 0, 0)
  buildSew(view.pages.sew)
  buildRoom(view.pages.room)
  buildBook(view.pages.book)
  buildSeason(view.pages.season)
  -- the help card
  local H = TCF.UI.PG.Overlay(view.area, { w = 560, h = 330, title = "Pattern Stitch", dim = 0.5 })
  view.help = H
  H.text = Ui.Text(H.content, "GameFontHighlightSmall", "", "LEFT"); H.text:SetPoint("TOPLEFT", 12, -4); H.text:SetWidth(520)
  H.text:SetText(table.concat({
    "|cffffd100Sew.|r Press and hold on the needle, then follow the chalk line to its end before the clock runs out. Stitches on the line are green, a little off gold, far off red. Pins prick your paw and break your streak. Sew through glints for extra Stitches.",
    "|cffffd100Grades.|r Accuracy, how much you sewed and the time left make a grade: C, B, A or S.",
    "|cffffd100Fresh rounds.|r You store 4, one comes back every 3 hours. A Fresh round pays Trade Gold (seconds of your cat's own cloth income), Silken Thread reputation, TapCoins, an S a Spool of Gold Thread, and an A or S a chance at a rare find (sure after 12 S seams without one). Every round you sew, Fresh or practice, gives Stitches, stars and Tailoring skill (5 points a day at most).",
    "|cffffd100The Workroom.|r Stitches buy upgrades and Apprentice Kittens, who keep sewing while you're away. Better workrooms open with more Stitches this Season and a better Tailoring trade.",
    "|cffffd100Seasons.|r Close one for Thimbles: +10% Stitches each, for good, and milestones that keep upgrades.",
    "Pattern Stitch is the Tailoring game of Mage, Priest and Warlock cats.",
  }, "\n\n"))
  local ok = Ui.Button(H.content, "Got it", 120, 22, function() H:Close() end); ok:SetPoint("BOTTOM", 0, 6)
  return view
end

function UIPS.Help()
  if view and view.help then view.help:Open() end
end

function UIPS.Open(tab)
  if not TCF.window and TCF.CreateWindow then TCF:CreateWindow() end
  local win = TCF.window
  if not win then return false end
  if not win:IsShown() then win:Show() end
  if not view then build(win) end
  if tab then view.tabKey = tab end
  view:Open()
  -- the first time on this account, the help card explains the game
  local a = TCF:PGAccount("ps")
  if not a.helped then a.helped = true; UIPS.Help() end
  return true
end
TCF.OpenPatternStitch = function() return UIPS.Open() end

-- refresh while open (a second at a time: the kittens' basket, the charges, the timers)
do
  local acc = 0
  local f = CreateFrame and CreateFrame("Frame")
  if f and f.SetScript then
    f:SetScript("OnUpdate", function(_, e)
      acc = acc + (e or 0)
      if acc < 1 then return end
      acc = 0
      if view and view:IsOpen() and view:IsShown() and view.tabKey ~= "sew" then UIPS.Refresh() end
    end)
  end
end

---------------------------------------------------------------- the card in the Tailoring view
-- Pattern Stitch's card on the Professions page (UI_ProfGames.lua UPG.ProfCards): in a cloth cat's
-- Tailoring view, in the seventh recipe row's place. A cat of another family finds the free practice
-- round in the same place of its own crafting view (Blacksmithing, Leatherworking) until it has tried it.
function UIPS.CardState()
  local st = TCF:PSState()
  local s = {}
  s.status, s.ready = TCF.UI.PG.CardCharges("ps", "rounds")
  -- the Apprentice Kittens' Stitches, waiting for you to open the Workroom (a glow once their basket is full)
  if (st.up.kitten or 0) >= 1 then
    local cart = TCF:PGIdleCart("ps")
    if cart.amt >= 1 then
      s.note = string.format("Kittens: %s Stitches waiting", big(cart.amt))
      if cart.full then s.ready = true end
    end
  end
  return s
end
TCF.UI.PROF_CARDS = TCF.UI.PROF_CARDS or {}
UIPS.CARD = {
  key = "ps", view = "craft", fam = "cloth",
  name = "Pattern Stitch", desc = "Sew along the chalk line for Stitches.",
  learn = "Pattern Stitch is the Tailoring game of Mage, Priest and Warlock cats. You can try one practice round now.",
  icon = TCF.Icon("Trade_Tailoring"), coords = { 0.07, 0.93, 0.07, 0.93 },
  practice = function() return not TCF:PSOpen() and not TCF:PSState().freeTry end,
  state = function() return UIPS.CardState() end,
  play = function() UIPS.Open() end,
  tip = function(tt, mode)
    if mode == "practice" then
      tt:AddLine("The Tailoring mini-game of Mage, Priest and Warlock cats: follow a chalk line across the cloth. Every other cat can try one free practice round.", 1, 1, 1, true)
      return
    end
    local n, mx = TCF:PGCharges("ps")
    tt:AddLine("Sew patterns along a chalk line for Stitches, Trade Gold and the Tailor's Workroom.", 1, 1, 1, true)
    tt:AddLine(string.format("%d of %d Fresh rounds ready.", n, mx), 0.6, 1, 0.6)
  end,
}
do
  local have = false
  for i, c in ipairs(TCF.UI.PROF_CARDS) do if c.key == "ps" then have = true; TCF.UI.PROF_CARDS[i] = UIPS.CARD end end
  if not have then table.insert(TCF.UI.PROF_CARDS, UIPS.CARD) end
end

---------------------------------------------------------------- the Workroom wall in the Guild view
-- UI_Professions.lua calls UIPS.GuildAttach(gHead) once when it builds the Guild view's header and
-- UIPS.GuildRefresh(gHead) on every refresh: a cloth cat's four wall keepsakes, framed, top right
-- (gold once earned, grey until then)
function UIPS.GuildAttach(gHead)
  if not gHead or gHead.psWall then return end
  local Ui = U()
  local wall = CreateFrame("Frame", nil, gHead)
  wall:SetSize(4 * 22, 20); wall:SetPoint("TOPRIGHT", -8, -5)
  wall.slots = {}
  for i, w in ipairs(PS().WALL) do
    local f = CreateFrame("Frame", nil, wall)
    f:SetSize(20, 20); f:SetPoint("LEFT", (i - 1) * 22, 0); f:EnableMouse(true)
    f.frame = tex(f, "BACKGROUND", "Interface\\Buttons\\WHITE8X8"); f.frame:SetAllPoints()
    f.icon = tex(f, "ARTWORK", TCF.Icon(w.icon)); f.icon:SetPoint("TOPLEFT", 2, -2); f.icon:SetPoint("BOTTOMRIGHT", -2, 2)
    f.w = w
    Ui.Tip(f, function(tt)
      local st = TCF:PSState()
      tt:AddLine("The Workroom wall: " .. w.name, 1, 0.82, 0)
      tt:AddLine(w.text, 1, 1, 1, true)
      tt:AddLine(st.wall[w.key] and "On your wall." or "Not on your wall yet. Wall goals give no reward, just a framed keepsake.", 0.7, 0.7, 0.7, true)
    end)
    wall.slots[i] = f
  end
  gHead.psWall = wall
  if gHead.name and gHead.name.SetWidth then gHead.name:SetWidth(370) end
  UIPS.GuildRefresh(gHead)
end
function UIPS.GuildRefresh(gHead)
  local wall = gHead and gHead.psWall
  if not wall then return end
  local show = TCF.db and TCF:PSOpen() and TCF.CraftProf and TCF:CraftProf() == "tailoring"
  setShown(wall, show)
  if not show then return end
  local st = TCF:PSState()
  for _, f in ipairs(wall.slots) do
    local on = st.wall[f.w.key] and true or false
    if on then f.frame:SetVertexColor(1, 0.82, 0.25) else f.frame:SetVertexColor(0.25, 0.22, 0.2) end
    f.icon:SetDesaturated(not on)
    f.icon:SetAlpha(on and 1 or 0.45)
  end
end
TCF.UI.PSGuildAttach, TCF.UI.PSGuildRefresh = UIPS.GuildAttach, UIPS.GuildRefresh

---------------------------------------------------------------- test tools
if TCF.RegisterTestBoost then
  TCF.RegisterTestBoost("Pattern Stitch", "ps_open", "Open Pattern Stitch", function() return UIPS.Open() end)
end
if TCF.RegisterTestDayReset and TCF.PS and TCF.PS.TestDayReset then TCF.RegisterTestDayReset("ps", TCF.PS.TestDayReset) end
if TCF.PG and TCF.PG.RegisterBoosts then TCF.PG.RegisterBoosts() end

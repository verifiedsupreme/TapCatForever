-- TapCatForever: Geode Seams on screen, relics found in a dive, and what they add to the Dive Report
-- (1.8.0, milestone M5, design 4.1, 4.3 and 6.4). DeepdelveGeode.lua decides every rule; this file
-- only draws the geode it is given (TCF.ddDive.geo) and reads the dive's events.
--   The overlay: 360 x 260 over the playfield, on a stone table with a lantern. The geode is drawn at
--   0.95 of its 200 x 200 space on the left; the lantern bar, the Stress pips, the seams left and a
--   hint line are on the right. In compact mode the box is drawn 1.5 times bigger, so the geode is
--   about as big on screen as in the full window. Hovering lights a glow under the cursor: brighter
--   near a hidden seam, gold right on one (with a "tink" when sounds are on, at most every 0.3 s), grey
--   while the pick is not ready. A click strikes. Cracked seams glow in the tier's colour; parts still
--   to crack show as a pulsing hairline (dark on a light shell, light on a dark one). A miss puffs,
--   shakes the stone and floats "+1 Stress"; a click too soon, on an open seam or while the lantern
--   lights says so. The right column counts seams open (not parts). Opened, the
--   shell slides apart and the crystal clusters glow until their time runs out; then the grade stamp
--   and the loot, and Back to digging (a click on the stone only closes it after 1.2 s, so the result
--   is seen; before that the button sparkles). The first geode on an account opens with a help card and
--   the lantern waits for it (seen once "Got it" is clicked; the card comes back with its geode).
--   Seam lines use the client's line widget when it has one, else a rotated texture.
local ADDON, TCF = ...
local floor, min, max, sqrt, sin, abs = math.floor, math.min, math.max, math.sqrt, math.sin, math.abs
local atan2 = math.atan2 or function(y, x) return math.atan(y, x) end

TCF.UI = TCF.UI or {}
local UD = TCF.UI.DD or {}
TCF.UI.DD = UD

local function fmt(n) return TCF.Commas(floor((n or 0) + 0.5)) end
local function setText(fs, t) if fs.cache ~= t then fs.cache = t; fs:SetText(t) end end

UD.GEO_W, UD.GEO_H = 360, 260         -- the overlay's game area
UD.GEO_S = 0.95                       -- geode space (200 x 200) to pixels
UD.GEO_X, UD.GEO_Y = 8, -50           -- the geode's top left in the game area
UD.GEO_COL = 214                      -- the right column
UD.GEO_TINK = 0.3                     -- the tink's throttle
UD.GEO_LINES, UD.GEO_CRYSTALS, UD.GEO_FAULTS = 32, 8, 6
UD.GEO_COMPACT_BOX = 1.5              -- the box's scale in compact mode (the playfield there is 0.67 of full size)
UD.GEO_RESULT_LOCK = 1.2              -- seconds the result shows before a click on the stone closes it
-- the right column's rows (y from the content's top): the lantern's label, its bar (10 px), the Perfect
-- clock on a line of its own, Stress and its pips (18 px), the seams open and the hint
UD.GEO_ROW = { lantern = -56, bar = -72, perfect = -86, stress = -102, pips = -118, seams = -144, hint = -164 }

local GOLDC, RED, GREY = { 1, 0.85, 0.3 }, { 1, 0.4, 0.35 }, { 0.8, 0.8, 0.8 }
local SOFT = { 0.92, 0.9, 0.85 }
-- what a click that does nothing says (no Stress for any of these)
local CLICK_SAY = { wait = "Too quick", cracked = "Already open", outside = "Strike the stone", intro = "The lantern is lighting" }
-- the listening sparkles' options, reused every emit (no tables a frame)
local DUST = { color = { 1, 0.95, 0.7 }, size = 0.6 }

-- one seam line: the client's line widget, or a texture turned to the segment's angle
local function newLine(parent)
  if parent.CreateLine then
    local ok, l = pcall(parent.CreateLine, parent, nil, "ARTWORK")
    if ok and type(l) == "table" and l.SetStartPoint then l.isLine = true; return l end
  end
  return parent:CreateTexture(nil, "ARTWORK")
end
local function setLine(l, area, x1, y1, x2, y2, thick, col, a)
  local S = UD.GEO_S
  x1, y1, x2, y2 = x1 * S, y1 * S, x2 * S, y2 * S
  if l.isLine then
    l:SetStartPoint("TOPLEFT", area, x1, -y1); l:SetEndPoint("TOPLEFT", area, x2, -y2)
    l:SetThickness(thick)
  else
    local dx, dy = x2 - x1, y2 - y1
    l:ClearAllPoints(); l:SetPoint("CENTER", area, "TOPLEFT", (x1 + x2) / 2, -(y1 + y2) / 2)
    l:SetSize(max(1, sqrt(dx * dx + dy * dy)), thick)
    if l.SetRotation then l:SetRotation(-atan2(dy, dx)) end
  end
  l:SetColorTexture(col[1], col[2], col[3], a or 1)
  l:Show()
end
UD.GeoSetLine = setLine

---------------------------------------------------------------- building the overlay (once, on the first geode)
function UD.BuildGeode(v)
  if v.geoO then return v.geoO end
  local U, UPG = TCF.UI, TCF.UI.PG
  local ART = UD.ART
  -- (its parent, the playfield holder, already carries the compact scale: the box stays at 1)
  local O = UPG.Overlay(v.fieldHolder, { w = UD.GEO_W + 12, h = UD.GEO_H + 12, dim = 0.55, level = 50 })
  O.boxScale = 1
  v.geoO = O
  local c = O.content
  local bg = c:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetTexture(ART .. "geode_table")
  bg:SetTexCoord(0, 1, 0.14, 0.86)
  O.title = U.Text(c, "GameFontNormalLarge", "", "LEFT"); O.title:SetPoint("TOPLEFT", 12, -8)
  O.title:SetTextColor(1, 0.86, 0.45)
  O.sub = U.Text(c, "GameFontHighlightSmall", "", "LEFT"); O.sub:SetPoint("TOPLEFT", 12, -28); O.sub:SetWidth(UD.GEO_W - 24)
  if O.sub.SetWordWrap then O.sub:SetWordWrap(false) end
  -- the geode: a button over its space, the cavity, the two shell halves, the seams, faults, crystals
  local D = 200 * UD.GEO_S
  local area = CreateFrame("Button", nil, c)
  area:SetSize(D, D); area:SetPoint("TOPLEFT", c, "TOPLEFT", UD.GEO_X, UD.GEO_Y)
  area:EnableMouse(true)
  area:SetScript("OnMouseDown", function() UD.GeodeClick() end)
  O.area = area
  local glow = area:CreateTexture(nil, "BACKGROUND"); glow:SetTexture(UPG.ART .. "glow"); glow:SetPoint("CENTER")
  glow:SetSize(D * 1.5, D * 1.5); if glow.SetBlendMode then glow:SetBlendMode("ADD") end; glow:SetAlpha(0.25)
  O.glow = glow
  local inside = area:CreateTexture(nil, "BORDER"); inside:SetTexture(ART .. "geode_inside"); inside:SetAllPoints(); inside:Hide()
  O.inside = inside
  O.halves = {}
  for k = 1, 2 do
    local h = area:CreateTexture(nil, "ARTWORK", nil, -1); h:SetTexture(ART .. "geode_shell")
    h:SetSize(D / 2, D)
    if k == 1 then h:SetTexCoord(0, 0.5, 0, 1) else h:SetTexCoord(0.5, 1, 0, 1) end
    O.halves[k] = h
  end
  O.lines = {}
  for i = 1, UD.GEO_LINES do O.lines[i] = newLine(area); O.lines[i]:Hide() end
  O.faults = {}
  for i = 1, UD.GEO_FAULTS do
    local t = area:CreateTexture(nil, "OVERLAY"); t:SetTexture(UPG.ART .. "glow"); t:SetSize(18, 18)
    t:SetVertexColor(1, 0.15, 0.1); if t.SetBlendMode then t:SetBlendMode("ADD") end; t:Hide()
    O.faults[i] = t
  end
  O.crystals = {}
  for i = 1, UD.GEO_CRYSTALS do
    local t = area:CreateTexture(nil, "OVERLAY", nil, 1); t:SetTexture(ART .. "crystal"); t:SetSize(30, 30); t:Hide()
    O.crystals[i] = t
  end
  local ear = area:CreateTexture(nil, "OVERLAY", nil, 2); ear:SetTexture(UPG.ART .. "glow"); ear:SetSize(34, 34)
  if ear.SetBlendMode then ear:SetBlendMode("ADD") end; ear:SetVertexColor(1, 0.95, 0.7); ear:Hide()
  O.ear = ear
  -- the right column: the lantern, Stress, seams left, a hint
  local X = UD.GEO_COL
  local CW = UD.GEO_W - X - 10
  local function label(text, y)
    local l = U.Text(c, "GameFontNormalSmall", text, "LEFT"); l:SetPoint("TOPLEFT", X, y); l:SetWidth(CW)
    return l
  end
  local ROW = UD.GEO_ROW
  O.lanternL = label("Lantern", ROW.lantern)
  local barBg = c:CreateTexture(nil, "ARTWORK"); barBg:SetPoint("TOPLEFT", X, ROW.bar); barBg:SetSize(CW - 4, 10)
  barBg:SetColorTexture(0.08, 0.06, 0.04, 0.85)
  local bar = c:CreateTexture(nil, "ARTWORK", nil, 1); bar:SetPoint("TOPLEFT", barBg, "TOPLEFT", 0, 0); bar:SetSize(CW - 4, 10)
  bar:SetColorTexture(1, 0.8, 0.3, 1)
  O.barBg, O.bar, O.barW = barBg, bar, CW - 4
  UD.BuildGeodePerfect(O, c, X, CW)
  O.stressL = label("Stress", ROW.stress)
  O.pips = {}
  for i = 1, 4 do
    local p = UD.HudTex(c, "skull", 18, "ARTWORK"); p:SetPoint("TOPLEFT", X + (i - 1) * 22, ROW.pips)
    O.pips[i] = p
  end
  O.seamsL = label("", ROW.seams)
  if O.seamsL.SetWordWrap then O.seamsL:SetWordWrap(false) end
  O.hint = U.Text(c, "GameFontHighlightSmall", "", "LEFT"); O.hint:SetPoint("TOPLEFT", X, ROW.hint); O.hint:SetWidth(CW)
  O.loot = U.Text(c, "GameFontHighlightSmall", "", "LEFT"); O.loot:SetPoint("TOPLEFT", X, -56); O.loot:SetWidth(CW)
  O.loot:Hide()
  O.done = U.Button(c, "Back to digging", CW, 24, function() UD.GeodeBack() end)
  O.done:SetPoint("BOTTOMLEFT", c, "BOTTOMLEFT", X, 10)
  O.done:Hide()
  U.Tip(O.done, function(tt)
    tt:AddLine("Back to digging", 1, 0.82, 0)
    tt:AddLine("The geode's loot is already in your Lockbox. The dive carries on where it stopped.", 1, 1, 1, true)
  end)
  U.Tip(O.pips[1], function(tt) UD.GeodeStressTip(tt) end)
  O.stamp = UPG.GradeStamp(c, 84); O.stamp:SetPoint("CENTER", area, "CENTER", 0, 0)
  O.P = UPG.Particles(c, { max = 48, level = 30 })
  O.F = UPG.Floats(c, { max = 6, level = 32 })
  O.pulse, O.pulseN = {}, 0
  UD.BuildGeodeHelp(O, c)
  return O
end

-- the first-time help card: three short lines over the game, and the lantern waits until "Got it"
function UD.BuildGeodeHelp(O, c)
  local U, UPG = TCF.UI, TCF.UI.PG
  local h = CreateFrame("Frame", nil, c)
  h:SetAllPoints(c)
  UPG.Level(h, c, 40)
  h:EnableMouse(true)
  local bg = h:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.04, 0.03, 0.02, 0.9)
  local W = UD.GEO_W - 40
  local title = U.Text(h, "GameFontNormalLarge", "How to crack a geode", "LEFT"); title:SetPoint("TOPLEFT", 20, -18)
  title:SetTextColor(1, 0.86, 0.45)
  h.lines = {}
  local y = -50
  for i = 1, 3 do
    local l = U.Text(h, "GameFontHighlight", "", "LEFT"); l:SetPoint("TOPLEFT", 20, y); l:SetWidth(W)
    h.lines[i] = l
    y = y - 52
  end
  h.ok = U.Button(h, "Got it", 120, 24, function() UD.GeodeHelpDone() end)
  h.ok:SetPoint("BOTTOM", h, "BOTTOM", 0, 14)
  h:Hide()
  O.help = h
end
function UD.GeodeHelpLines(g)
  return "1. Click the pulsing crack to strike it. Each strike shows where the crack runs next.",
    "2. No crack left to follow? Move over the stone. The glow turns gold over a hidden seam: strike there.",
    string.format("3. A miss adds 1 Stress and often shows a new crack. %d Stress, or the Lantern bar running out, shatters the geode.", g and g.stressMax or 3)
end
function UD.ShowGeodeHelp(O, g)
  local a, b, c = UD.GeodeHelpLines(g)
  setText(O.help.lines[1], a); setText(O.help.lines[2], b); setText(O.help.lines[3], c)
  g:Hold(true)
  O.help:Show()
end
function UD.GeodeHelpDone()
  local v = UD.v
  local O = v and v.geoO
  if not (O and O.help) then return false end
  -- (seen only now: a card closed any other way comes back)
  if TCF.DeepdelveGeodeHelpSeen then TCF:DeepdelveGeodeHelpSeen() end
  O.help:Hide()
  if O.g then O.g:Hold(false) end
  return true
end

-- the Perfect clock: this geode's own limit on its own line under the lantern bar, and a gold tick on the
-- lantern bar where it runs out (12 s, a little more for a geode that needs more than 12 strikes)
function UD.BuildGeodePerfect(O, c, X, CW)
  local U = TCF.UI
  local l = U.Text(c, "GameFontNormalSmall", "", "LEFT"); l:SetPoint("TOPLEFT", X, UD.GEO_ROW.perfect); l:SetWidth(CW)
  l:SetTextColor(1, 0.85, 0.3)
  if l.SetWordWrap then l:SetWordWrap(false) end
  O.perfL = l
  local tick = c:CreateTexture(nil, "ARTWORK", nil, 2); tick:SetSize(2, 14); tick:SetColorTexture(1, 0.9, 0.4, 1)
  tick:Hide()
  O.perfTick = tick
end

function UD.DrawGeodePerfect(O, g)
  local left = g.PerfectLeft and g:PerfectLeft()
  if not left then setText(O.perfL, ""); O.perfTick:Hide(); return end
  local secs
  if g.phase == "intro" then
    local p = g.perfectT or 12
    secs = (abs(p - floor(p + 0.5)) < 0.05) and string.format("%d", floor(p + 0.5)) or string.format("%.1f", p)
  else secs = tostring(math.ceil(left - 1e-6)) end
  setText(O.perfL, "Perfect: " .. secs .. " s")
  local f = max(0, min(1, ((g.timeMax or 1) - (g.perfectT or 0)) / max(1, g.timeMax or 1)))
  O.perfTick:ClearAllPoints(); O.perfTick:SetPoint("CENTER", O.barBg, "LEFT", O.barW * f, 0)
  O.perfTick:SetShown(f > 0)
end

function UD.GeodeStressTip(tt)
  local N = TCF.DD.N
  tt:AddLine("Stress", 1, 0.82, 0)
  tt:AddLine("A strike that misses every seam adds 1 Stress, a red fault point 2. Too much and the geode shatters.", 1, 1, 1, true)
  tt:AddLine("A miss often shows a new crack too.", 1, 1, 1, true)
  tt:AddLine(string.format("With no crack to follow for %d s, the stone shows one by itself. That costs no Stress, but it counts as a miss for the grade.", N.GEO_QUIET), 0.8, 0.8, 0.8, true)
  tt:AddLine(string.format("Geologist's Ear level %d adds a 4th pip.", N.GEO_EAR_PIP), 0.8, 0.8, 0.8, true)
end

-- geode space to the content's (x, y down) for particles and floats
local function toContent(gx, gy)
  return UD.GEO_X + gx * UD.GEO_S, -UD.GEO_Y + gy * UD.GEO_S
end
UD.GeoToContent = toContent

---------------------------------------------------------------- opening, drawing, closing
function UD.OpenGeode(v, d)
  local g = d and d.geo
  if not g then return end
  local O = UD.BuildGeode(v)
  O.g, O.d = g, d
  local T = g.def
  setText(O.title, T.name)
  local sh, gl = T.shell, T.glow
  for _, h in ipairs(O.halves) do h:SetVertexColor(sh[1], sh[2], sh[3]); h:SetAlpha(1); h:Show() end
  O.inside:SetVertexColor(gl[1] * 0.7 + 0.3, gl[2] * 0.7 + 0.3, gl[3] * 0.7 + 0.3); O.inside:Hide()
  O.glow:SetVertexColor(gl[1], gl[2], gl[3])
  for i, t in ipairs(O.faults) do
    local f = g.faults[i]
    if f then
      t:ClearAllPoints(); t:SetPoint("CENTER", O.area, "TOPLEFT", f.x * UD.GEO_S, -f.y * UD.GEO_S); t:Show()
    else t:Hide() end
  end
  for _, t in ipairs(O.crystals) do t:Hide() end
  for i, p in ipairs(O.pips) do p:SetShown(i <= g.stressMax) end
  O.stamp:Hide(); O.loot:Hide(); O.done:Hide()
  for _, l in ipairs({ O.lanternL, O.stressL, O.seamsL, O.hint }) do l:Show() end
  O.barBg:Show(); O.bar:Show()
  O.P:Clear(); O.F:Clear()
  O.shake, O.lastPhase, O.tinkAt, O.lanSecs, O.listenAcc = 0, nil, -1, nil, 0
  O.dirty = true
  O.boxScale = v.compact and UD.GEO_COMPACT_BOX or 1
  if O.box.SetScale then O.box:SetScale(O.boxScale) end
  -- the help card: again while it holds this geode (the overlay can open again over the same geode, from
  -- the hub's "Back to your dive" for one), else for the account's first geode
  O.help:Hide()
  if g.hold then UD.ShowGeodeHelp(O, g)
  elseif g.phase == "intro" and TCF.DeepdelveGeodeHelp and TCF:DeepdelveGeodeHelp() then UD.ShowGeodeHelp(O, g) end
  if not O:IsOpen() then O:Open() end
  UD.RenderGeode(0)
end

function UD.CloseGeode(v)
  local O = v and v.geoO
  if not O then return end
  O.g, O.d = nil, nil
  O.ear:Hide(); O.help:Hide()
  O:Close()
end

-- a hairline's colour: dark on a light shell, light on a dark one, so it shows on every tier
local HAIR_DARK, HAIR_LIGHT = { 0.14, 0.09, 0.05 }, { 1, 0.95, 0.85 }
function UD.GeoHairColor(def)
  local sh = def and def.shell or GREY
  return (0.3 * sh[1] + 0.59 * sh[2] + 0.11 * sh[3] >= 0.55) and HAIR_DARK or HAIR_LIGHT
end
-- the seams as they are now: cracked parts glow, parts to crack next show a pulsing hairline (thicker
-- once chipped), the rest are hidden. O.pulse lists the hairlines RenderGeode pulses.
function UD.DrawSeams(O)
  local g = O.g
  local col = g.def.glow
  local hair = UD.GeoHairColor(g.def)
  local n, np = 0, 0
  for _, s in ipairs(g.segs) do
    local hit = (s.hits or 0) > 0
    if s.cracked or s.hint or hit then
      n = n + 1
      local l = O.lines[n]
      if l then
        if s.cracked then setLine(l, O.area, s.x1, s.y1, s.x2, s.y2, 3, col, 1); l:SetAlpha(1)
        else
          setLine(l, O.area, s.x1, s.y1, s.x2, s.y2, hit and 3 or 2, hair, 1)
          np = np + 1; O.pulse[np] = l
        end
      end
    end
  end
  for i = n + 1, #O.lines do O.lines[i]:Hide() end
  for i = np + 1, #O.pulse do O.pulse[i] = nil end
  O.pulseN = np
  return n
end

-- the seams line in the right column (short: the column is 136 px). Seams, as every other text says, not parts
function UD.GeodeCrackedText(n, all) return string.format("Seams open %d of %d", n or 0, all or 0) end

local HINT = {
  intro = "The lantern flickers on.",
  play = "Click the pulsing crack to strike it.",
  listen = "Move over the stone. The glow turns gold over a hidden seam: strike there.",
  open = "The shell slides apart.",
  crystals = "Click the glowing crystals before they fade.",
}
UD.GEO_HINT = HINT
-- the right column's hint: in play it depends on whether a crack is there to follow
function UD.GeodeHint(g)
  local ph = g.phase
  if ph == "play" and not g:Following() then return HINT.listen end
  return HINT[ph] or ""
end

function UD.RenderGeode(e)
  local v = UD.v
  local O = v and v.geoO
  if not (O and O.g) then return end
  local g = O.g
  local DD = TCF.DD
  local D = 200 * UD.GEO_S
  e = e or 0
  O.P:Update(e); O.F:Update(e)
  local ph = g.phase
  local over = ph == "result" or ph == "gone"
  if ph ~= O.lastPhase then
    O.lastPhase = ph
    O.dirty = true
    if over then
      for _, l in ipairs({ O.lanternL, O.stressL, O.seamsL, O.hint, O.perfL }) do l:Hide() end
      O.barBg:Hide(); O.bar:Hide(); O.perfTick:Hide()
      O.loot:Show(); O.done:Show()
      for _, p in ipairs(O.pips) do p:Hide() end
    end
  end
  if O.dirty then
    O.dirty = false
    UD.DrawSeams(O)
    setText(O.hint, UD.GeodeHint(g))
    setText(O.seamsL, UD.GeodeCrackedText(g:SeamsOpen(), #g.seams))
    local sub = over and "" or
      (g.tier >= 6 and "Red points are faults: a strike there costs 2 Stress." or
       g.tier >= 5 and "One seam is tough: each of its parts needs two strikes." or
       g.tier >= 4 and "One seam splits in two like a Y." or "Crack every seam to open the geode.")
    setText(O.sub, sub)
    setText(O.stressL, string.format("Stress %d of %d", min(g.stress, g.stressMax), g.stressMax))
    if not over then
      for i, p in ipairs(O.pips) do
        p:SetShown(i <= g.stressMax)
        if i <= g.stress then p:SetVertexColor(1, 0.3, 0.25); p:SetAlpha(1) else p:SetVertexColor(1, 1, 1); p:SetAlpha(0.3) end
      end
    end
  end
  -- a miss shakes the stone a little
  local sx = 0
  if (O.shake or 0) > 0 then O.shake = max(0, O.shake - e); sx = sin(O.shake * 80) * 4 * O.shake / 0.25 end
  -- the shell: whole in play, sliding apart when it opens, gone after
  local open = 0
  if ph == "open" then open = min(1, g.pt / DD.N.GEO_OPEN)
  elseif ph == "crystals" or (over and g.openT) then open = 1 end
  local shattered = g.grade == #DD.GEODE_GRADES
  local L, R = O.halves[1], O.halves[2]
  local slide = 46 * TCF.UI.PG.Ease.out(open)
  L:ClearAllPoints(); L:SetPoint("TOPLEFT", O.area, "TOPLEFT", sx - slide, 0)
  R:ClearAllPoints(); R:SetPoint("TOPLEFT", O.area, "TOPLEFT", D / 2 + sx + slide, 0)
  local ha = shattered and 0.35 or (1 - 0.75 * open)
  L:SetAlpha(ha); R:SetAlpha(ha)
  O.inside:SetShown(open > 0)
  if open > 0 then O.inside:SetAlpha(open) end
  -- the lantern bar (then the crystals' glow)
  if ph == "intro" or ph == "play" then
    local p = (ph == "play") and max(0, g:Left() / g.timeMax) or 1
    O.bar:SetWidth(max(1, O.barW * p))
    O.bar:SetColorTexture(1, 0.45 + 0.4 * p, 0.2 + 0.1 * p, 1)
    -- (the label only changes once a second: no new string a frame)
    local secs = math.ceil(g:Left() - 1e-6)
    if secs ~= O.lanSecs then O.lanSecs = secs; setText(O.lanternL, string.format("Lantern %d s", secs)) end
    UD.DrawGeodePerfect(O, g)
  elseif ph == "crystals" then
    setText(O.perfL, ""); O.perfTick:Hide()
    local p = max(0, g:Left() / g.crystalT)
    O.bar:SetWidth(max(1, O.barW * p)); O.bar:SetColorTexture(0.6, 0.85, 1, 1)
    O.lanSecs = nil
    setText(O.lanternL, "Crystals glow")
  end
  -- the crystals while they glow
  local t = GetTime and GetTime() or 0
  for i, tx in ipairs(O.crystals) do
    local c = g.crystals[i]
    if c and not c.got and (ph == "crystals" or ph == "open") then
      local s = 30 * (c.size or 1)
      tx:SetSize(s, s)
      tx:ClearAllPoints(); tx:SetPoint("CENTER", O.area, "TOPLEFT", c.x * UD.GEO_S, -c.y * UD.GEO_S)
      local col = g.def.glow
      tx:SetVertexColor(col[1], col[2], col[3])
      local fade = (ph == "crystals") and min(1, g:Left() / 1.5) or 1
      tx:SetAlpha((0.75 + 0.25 * sin(t * 6 + i)) * fade)
      tx:Show()
    else tx:Hide() end
  end
  O.glow:SetAlpha(0.18 + 0.1 * sin(t * 2) + 0.4 * open)
  -- the hairlines still to crack pulse, so the eye finds them
  if ph == "play" or ph == "intro" then
    local pa = 0.55 + 0.4 * (0.5 + 0.5 * sin(t * 5))
    for i = 1, O.pulseN do O.pulse[i]:SetAlpha(pa) end
  end
  -- listening: the glow under the cursor brightens near a hidden seam and turns gold right on one (a
  -- tink with sounds on), grey while the pick is not ready (never while the dive is paused or the
  -- "Head up?" box is open: the lantern's clock is stopped then)
  local d = O.d
  local x, y, inside
  if ph == "play" and d and not d.paused and not d.done and not v.blocked then x, y, inside = TCF.UI.PG.CursorIn(O.area) end
  if x and inside then
    local loud, on = d:GeodeListen(x / UD.GEO_S, y / UD.GEO_S)
    local ready = g.t - (g.lastStrike or -99) >= DD.N.GEO_CD - 1e-6
    O.ear:ClearAllPoints(); O.ear:SetPoint("CENTER", O.area, "TOPLEFT", x, -y)
    local sz = on and 58 or (20 + 26 * loud)
    O.ear:SetSize(sz, sz)
    if not ready then O.ear:SetVertexColor(0.55, 0.55, 0.55); O.ear:SetAlpha(0.3)
    elseif on then O.ear:SetVertexColor(1, 0.78, 0.15); O.ear:SetAlpha(0.85 + 0.15 * sin(t * 14))
    else O.ear:SetVertexColor(0.8, 0.9, 1); O.ear:SetAlpha(0.1 + 0.6 * loud) end
    O.ear:Show()
    O.listenAcc = min(3, (O.listenAcc or 0) + e * (2 + 26 * loud))
    if O.listenAcc >= 1 then
      O.listenAcc = O.listenAcc - 1
      DUST.size = 0.6 + loud
      O.P:Emit(UD.GEO_X + x, -UD.GEO_Y + y, 1, "pollen", DUST)
    end
    if on and t - (O.tinkAt or -1) >= UD.GEO_TINK - 1e-6 then
      O.tinkAt = t
      O.tinks = (O.tinks or 0) + 1
      TCF:PlaySound("tink")
    end
    O.loud, O.onSeam, O.ready = loud, on, ready
  else
    O.ear:Hide()
    O.loud, O.onSeam = 0, false
  end
end

---------------------------------------------------------------- input
function UD.GeodeClick()
  local v = UD.v
  local O = v and v.geoO
  local d = v and v.d
  if not (O and O.g and d and d.geo == O.g) then return nil end
  local x, y, inside = TCF.UI.PG.CursorIn(O.area)
  if not (x and inside) then return nil end
  local gx, gy = x / UD.GEO_S, y / UD.GEO_S
  local ph = O.g.phase
  if ph == "play" then
    local res = d:GeodeStrike(gx, gy)
    local say = res and CLICK_SAY[res]
    if say then
      local cx, cy = toContent(gx, gy)
      O.F:Add(say, cx, cy - 8, SOFT)
    end
    return res
  end
  if ph == "crystals" or ph == "open" then return d:GeodeCollect(gx, gy) end
  -- (a click right after the geode shatters must not hide why: the result stays a moment first, and the
  -- button sparkles so the click still shows where to go)
  if ph == "result" then
    if (O.g.pt or 0) >= UD.GEO_RESULT_LOCK then return UD.GeodeBack() end
    O.P:Emit(UD.GEO_COL + (UD.GEO_W - UD.GEO_COL - 10) / 2, UD.GEO_H - 22, 8, "sparkle", { color = GOLDC })
    return nil
  end
  if ph == "intro" then
    local cx, cy = toContent(gx, gy)
    O.F:Add(CLICK_SAY.intro, cx, cy - 8, SOFT)
  end
  return nil
end
function UD.GeodeBack()
  local v = UD.v
  local d = v and v.d
  if d and d:GeodeDone() then
    TCF:PlaySound("click")
    return true
  end
  return false
end

---------------------------------------------------------------- the dive's events
local ON = UD.ON
local function geoO() local v = UD.v; return v and v.geoO end

ON.geode = function(v, d, ev)
  UD.OpenGeode(v, d)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 10, "sparkle")
  v.cat:SetFaceFor("sparkle", 2)
  UD.Sound("loot")
end
ON.geoPhase = function(v, d, ev) local O = geoO(); if O then O.dirty = true end end
ON.geoCrack = function(v, d, ev)
  local O = geoO()
  if not (O and O.g) then return end
  local s = ev.seg
  local x, y = toContent((s.x1 + s.x2) / 2, (s.y1 + s.y2) / 2)
  O.P:Emit(x, y, 6, "shards", { color = O.g.def.glow, size = 0.6 })
  O.P:Emit(x, y, 4, "sparks")
  local x1, y1 = toContent(s.x1, s.y1)
  local x2, y2 = toContent(s.x2, s.y2)
  O.P:Emit(x1, y1, 2, "sparkle", { color = O.g.def.glow }); O.P:Emit(x2, y2, 2, "sparkle", { color = O.g.def.glow })
  O.dirty = true
  UD.Sound("click")
end
-- a hidden seam shows (after a miss, or with nothing to follow for a while)
ON.geoReveal = function(v, d, ev)
  local O = geoO()
  if not (O and O.g) then return end
  local s = ev.seg
  local x, y = toContent((s.x1 + s.x2) / 2, (s.y1 + s.y2) / 2)
  O.P:Emit(x, y, 6, "sparkle", { color = SOFT })
  -- (higher than a miss's "+1 Stress", which is often close by)
  O.F:Add("New crack", x, y - 18, SOFT)
  O.dirty = true
end
ON.geoChip = function(v, d, ev)
  local O = geoO()
  if not (O and O.g) then return end
  local x, y = toContent(ev.x, ev.y)
  O.P:Emit(x, y, 4, "sparks")
  O.F:Add("Once more", x, y - 8, { 0.9, 0.9, 1 })
  O.dirty = true
  UD.Sound("click")
end
ON.geoMiss = function(v, d, ev)
  local O = geoO()
  if not (O and O.g) then return end
  local x, y = toContent(ev.x, ev.y)
  O.P:Emit(x, y, 6, "chips", { color = O.g.def.shell })
  O.P:Emit(x, y, 3, "dust", { color = O.g.def.shell })
  O.F:Add("+1 Stress", x, y - 8, RED)
  O.shake = 0.25
  O.dirty = true
  UD.Sound("miss")
end
ON.geoFault = function(v, d, ev)
  local O = geoO()
  if not (O and O.g) then return end
  local x, y = toContent(ev.x, ev.y)
  O.P:Emit(x, y, 8, "embers", { color = { 1, 0.3, 0.2 } })
  O.F:Add("A fault: +2 Stress", x, y - 8, RED, true)
  O.shake = 0.3
  O.dirty = true
end
ON.geoOpen = function(v, d, ev)
  local O = geoO()
  if not (O and O.g) then return end
  local x, y = toContent(100, 100)
  O.P:Emit(x, y, 1, "ring"); O.P:Emit(x, y, 14, "sparkle", { color = O.g.def.glow })
  O.dirty = true
  UD.Sound("loot")
end
ON.geoCrystal = function(v, d, ev)
  local O = geoO()
  if not (O and O.g) then return end
  local x, y = toContent(ev.x, ev.y)
  O.P:Emit(x, y, 8, "sparkle", { color = O.g.def.glow })
  O.F:Add("+" .. fmt(ev.glim), x, y - 10, GOLDC)
  UD.Sound("loot")
end
ON.geoShatter = function(v, d, ev)
  local O = geoO()
  if not (O and O.g) then return end
  local x, y = toContent(100, 100)
  O.P:Emit(x, y, 14, "shards", { color = O.g.def.shell })
  O.P:Emit(x, y, 6, "dust", { color = O.g.def.shell })
  O.shake = 0.3
  O.dirty = true
end

-- the loot of a graded geode, as the right column's lines
function UD.GeodeLootText(res)
  local DD = TCF.DD
  local gr = DD.GEODE_GRADES[res.grade] or DD.GEODE_GRADES[#DD.GEODE_GRADES]
  local out = {}
  if res.why == "time" then out[#out + 1] = "The lantern ran out: the geode shattered."
  elseif res.why == "stress" then out[#out + 1] = "Too much Stress: the geode shattered."
  elseif (res.shown or 0) > 0 then
    -- (why a geode opened without a miss can still be Rough)
    out[#out + 1] = (res.shown == 1) and "The stone showed you 1 crack. It counts as a miss for the grade."
      or string.format("The stone showed you %d cracks. Each counts as a miss for the grade.", res.shown)
  end
  out[#out + 1] = string.format("+%s Glimmer into the Lockbox", fmt(res.glim))
  if (res.oreN or 0) > 0 and res.ore then
    local m = TCF.MAT_BY_KEY and TCF.MAT_BY_KEY[res.ore]
    out[#out + 1] = string.format("%d %s for your Bag", res.oreN, m and m.name or res.ore)
  end
  out[#out + 1] = string.format("%s of your cat's income in Trade Gold when you head up", TCF.PG.Clock(res.secs))
  if res.find then
    local f = TCF.RARE_FIND_BY_KEY and TCF.RARE_FIND_BY_KEY[res.find]
    out[#out + 1] = "A rare find: " .. (f and f.name or "a rare stone")
  end
  if res.crystal then
    local c = DD.CRYSTAL_BY_KEY[res.crystal]
    out[#out + 1] = "For the Cabinet: " .. (c and c.name or "a crystal")
  end
  if res.grade == 1 and res.time then out[#out + 1] = string.format("Opened in %.1f s", res.time) end
  return table.concat(out, "\n"), gr
end

local WORDS = { "No Stress, and quick", "A clean break", "Cracked open at last", "In pieces" }
ON.geoGrade = function(v, d, ev)
  local O = geoO()
  if not (O and O.g) then return end
  local res = ev.result
  local text, gr = UD.GeodeLootText(res)
  setText(O.loot, text)
  O.stamp:Play({ name = gr.name, color = gr.color, word = WORDS[res.grade] or "" }, O.P)
  if res.grade == 1 then
    UD.Sound("rare")
    v.cat:SetFaceFor("sparkle", 2.5)
  elseif res.grade == #TCF.DD.GEODE_GRADES then
    v.cat:SetFaceFor("sad", 1.5)
  else
    UD.Sound("loot")
    v.cat:SetFaceFor("happy", 1.5)
  end
  O.dirty = true
end
ON.geoDone = function(v, d, ev)
  UD.CloseGeode(v)
  v.dirty = true
  if UD.Bounce then UD.Bounce("lockbox") end
end
ON.geoBlast = function(v, d, ev)
  UD.Float("The blast cracked a geode", ev.r, ev.c, GREY)
  v.dirty = true
end
ON.relic = function(v, d, ev)
  local rl = TCF.DD.RELIC_BY_KEY[ev.key]
  if not rl then return end
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 1, "ring"); v.P:Emit(x, y, 16, "sparkle", { color = { 1, 0.85, 0.4 } })
  UD.Float("+" .. fmt(ev.glim), ev.r, ev.c, GOLDC, true)
  local fx, fy = UD.FieldToRoot(x, y)
  local tx, ty = UD.LockboxTarget()
  UD.Fly(TCF.Icon(rl.icon), fx, fy, tx, ty, function() if UD.Bounce then UD.Bounce("lockbox") end end)
  v.B:Play(rl.name, "A relic for the Cabinet. It is safe in your Lockbox.", GOLDC)
  v.cat:SetFaceFor("sparkle", 2.5)
  UD.Sound("rare")
end
UD.ON = ON

---------------------------------------------------------------- hooks: a frame, a new dive, the panel
local renderDive = UD.RenderDive
function UD.RenderDive(e)
  renderDive(e)
  local v = UD.v
  local O = v and v.geoO
  if O and O.g then
    if v.d ~= O.d then UD.CloseGeode(v) else UD.RenderGeode(e) end
  end
end

-- compact mode draws the geode's box bigger (the playfield there is scaled down)
local layout = UD.Layout
function UD.Layout(view, mode, k)
  layout(view, mode, k)
  local v = UD.v
  local O = v and v.geoO
  if not O then return end
  O.boxScale = v.compact and UD.GEO_COMPACT_BOX or 1
  if O:IsShown() and O.box.SetScale then O.box:SetScale(O.boxScale) end
end

local attach = UD.Attach
function UD.Attach(d)
  attach(d)
  local v = UD.v
  if not v then return end
  if d and d.geo and not d.done then UD.OpenGeode(v, d)
  elseif v.geoO then
    v.geoO.g, v.geoO.d = nil, nil
    v.geoO:Hide()
  end
end

-- the Head Up button waits while a geode is open (its tooltip says why)
local headUpTip = UD.HeadUpTip
function UD.HeadUpTip(tt)
  local v = UD.v
  if v and v.d and v.d.geo and not v.d.done then
    tt:AddLine("Head Up", 1, 0.82, 0)
    tt:AddLine("Finish the geode first. Its loot goes into your Lockbox either way.", 1, 1, 1, true)
    return
  end
  return headUpTip(tt)
end

-- Head Up (the panel's, the compact HUD's and the "Head up?" box's) waits for the geode
local canHeadUp = UD.CanHeadUp
function UD.CanHeadUp(d)
  if d and d.geo and not d.done then return false end
  return canHeadUp(d)
end
local confirmUpTip = UD.ConfirmUpTip
function UD.ConfirmUpTip(tt)
  local v = UD.v
  if v and v.d and v.d.geo and not v.d.done then
    tt:AddLine("Head Up", 1, 0.82, 0)
    tt:AddLine("Finish the geode first. Its loot goes into your Lockbox either way, and Pause and leave keeps it waiting for you.", 1, 1, 1, true)
    return
  end
  return confirmUpTip(tt)
end

-- the status strip while a geode is open
local hintLine = UD.HintLine
function UD.HintLine(d)
  if d and not d.done and d.geo then return "Geode Seams: the dive waits while your cat works on the geode." end
  return hintLine(d)
end

---------------------------------------------------------------- the Dive Report
-- the report row's name, from what this dive really had: "Lockbox: a geode", "Sent up, Lockbox and a
-- relic", "Sent up, Lockbox, geodes and the hook", "Lockbox: a relic and the hook"
function UD.LockboxRowName(res, lead)
  local parts = {}
  local nG, nR = #(type(res.geodes) == "table" and res.geodes or {}), #(type(res.relics) == "table" and res.relics or {})
  if (res.geoGlim or 0) > 0 then parts[#parts + 1] = (nG == 1) and "a geode" or "geodes" end
  if (res.relicGlim or 0) > 0 then parts[#parts + 1] = (nR == 1) and "a relic" or "relics" end
  if (res.hookGlim or 0) > 0 then parts[#parts + 1] = "the hook" end
  local list
  if #parts <= 1 then list = parts[1] or ""
  else list = table.concat(parts, ", ", 1, #parts - 1) .. " and " .. parts[#parts] end
  if lead then
    return lead .. ((#parts == 1) and " and " or ", ") .. list
  end
  return "Lockbox: " .. list
end

-- geodes, relics and the Fishing Hook's casts are Lockbox Glimmer: they join the "Sent up and Lockbox" row
local showReport = UD.ShowReport
function UD.ShowReport(rep)
  showReport(rep)
  local v = UD.v
  local f = v and v.report
  local res = rep and rep.result
  if not (f and f.rows and res) then return end
  local geo, hook = (res.geoGlim or 0) + (res.relicGlim or 0), res.hookGlim or 0
  local extra = geo + hook
  if extra <= 0 then return end
  local rows = {}
  for _, r in ipairs(f.rows) do
    if (r.l.cache or "") ~= "" then rows[#rows + 1] = { r.l.cache, r.r.cache or "" } end
  end
  local merged = false
  for _, e in ipairs(rows) do
    if e[1] == "Sent up and Lockbox" then
      e[1] = UD.LockboxRowName(res, "Sent up, Lockbox")
      e[2] = fmt((res.safePart or 0) + extra)
      merged = true
    end
  end
  if not merged then
    local name = (geo > 0) and UD.LockboxRowName(res) or "Fishing Hook"
    table.insert(rows, min(2, #rows + 1), { name, fmt(extra) })
  end
  for i, r in ipairs(f.rows) do
    local e = rows[i]
    setText(r.l, e and e[1] or ""); setText(r.r, e and e[2] or "")
  end
end

-- the report's lines: the geodes graded and a count of what is new for the Cabinet. With a free line
-- it gets its own; when the Kit's lines fill all three it joins the shortest one that stays short enough
-- to fit (the lines don't wrap), and otherwise the geode count alone, so no line of the Kit's is lost.
function UD.GeodeHomeParts(rep)
  local DD = TCF.DD
  local g = rep.geodes or {}
  local graded = {}
  for i, gr in ipairs(DD.GEODE_GRADES) do
    if (g[i] or 0) > 0 then graded[#graded + 1] = string.format("%d %s", g[i], gr.name) end
  end
  local geo = (#graded > 0) and ("Geodes: " .. table.concat(graded, ", ")) or nil
  local n = 0
  for _, k in ipairs(rep.newRelics or {}) do if DD.RELIC_BY_KEY[k] then n = n + 1 end end
  for _, k in ipairs(rep.newCrystals or {}) do if DD.CRYSTAL_BY_KEY[k] then n = n + 1 end end
  local cab = (n > 0) and (n == 1 and "1 new for the Cabinet" or string.format("%d new for the Cabinet", n)) or nil
  return geo, cab
end
local homeLines = UD.HomeLines
function UD.HomeLines(rep)
  local out = homeLines(rep)
  if not rep then return out end
  local geo, cab = UD.GeodeHomeParts(rep)
  local line = (geo and cab) and (geo .. ". " .. cab) or geo or cab
  if not line then return out end
  if #out < UD.REPORT_LINES then out[#out + 1] = line; return out end
  for _, try in ipairs({ line, geo or false, cab or false }) do
    if try then
      local best
      for i, l in ipairs(out) do
        if UD.TextLen(l) + 2 + UD.TextLen(try) <= UD.REPORT_CHARS and (not best or UD.TextLen(l) < UD.TextLen(out[best])) then best = i end
      end
      if best then out[best] = out[best] .. ". " .. try; return out end
    end
  end
  return out
end

-- TapCatForever: the Town Hub look's Adventure fight (db.ui.skin = "town"; look test). A side-view battle
-- like a browser game: the zone's cartoon scene over the whole window, the cat and its companion on the
-- left on a ground line, the real 3D enemies on the right on stage glows, big outlined damage numbers
-- (crits bigger with a burst, heals green, misses grey), hit flashes and a small shake on big hits, a
-- party frame and enemy health bars, the pack counter, an Auto-fighting badge and a framed ability bar
-- with cooldown sweeps. The fight itself is the same (Adventure.lua, UI_Adventure.lua): this file only
-- sets the stage's size and draws the rest. The classic look never loads any of it.
local ADDON, TCF = ...
local S = TCF.SKINS.town
local ART = S.art
local floor, min, max, sin, cos, random, abs = math.floor, math.min, math.max, math.sin, math.cos, math.random, math.abs

local TB = {}
TCF.TownBattle = TB

-- the stage (window units): as big as the window's inside, the ground line and where the cat stands
local W, H = 888, 558
local GROUND = 122          -- the enemy slots' bottom (their feet stand 5 higher)
local STRIP = 58            -- the bottom bar's height
local CAT_K = 1.5           -- the cat is drawn this much bigger than on the classic panel
local CAT_X, CAT_Y = 104, GROUND + 1
TB.W, TB.H, TB.GROUND, TB.K = W, H, GROUND, CAT_K
TB.LOG_H = 62
TB.GAP_X, TB.GAP_Y = 10, -100
TB.STATUS_W = 296

local function own(k) return S.own[k] end
local function tex(parent, layer, file, sub)
  local t = parent:CreateTexture(nil, layer or "ARTWORK", nil, sub)
  if file then t:SetTexture(ART .. file) end
  return t
end
local function fs(parent, font, justify)
  local f = parent:CreateFontString(nil, "OVERLAY")
  f:SetFontObject(font)
  if justify then f:SetJustifyH(justify) end
  return f
end
local function try(o, m, ...) local fn = o and o[m]; if type(fn) == "function" then return pcall(fn, o, ...) end end
local function level(f, base, by) if f.SetFrameLevel and base and base.GetFrameLevel then f:SetFrameLevel((base:GetFrameLevel() or 1) + by) end end
local function short(n)
  n = floor(n + 0.5)
  if n >= 1e6 then return string.format("%.1fM", n / 1e6) end
  if n >= 1e4 then return string.format("%.1fK", n / 1e3) end
  return TCF.Commas(n)
end

-- each zone's light: the foreground's tint, the light shafts and the motes in the air
local THEME = {
  fire = { fg = { 0.62, 0.34, 0.22 }, beam = { 1, 0.55, 0.25 }, mote = { 1, 0.55, 0.18 }, sky = { 0.16, 0.07, 0.04 } },
  grave = { fg = { 0.36, 0.42, 0.44 }, beam = { 0.55, 0.9, 0.75 }, mote = { 0.6, 1, 0.7 }, sky = { 0.05, 0.09, 0.09 } },
  deep = { fg = { 0.28, 0.40, 0.50 }, beam = { 0.55, 0.8, 1 }, mote = { 0.6, 0.85, 1 }, sky = { 0.04, 0.07, 0.12 } },
  sand = { fg = { 0.62, 0.48, 0.30 }, beam = { 1, 0.85, 0.55 }, mote = { 1, 0.86, 0.55 }, sky = { 0.14, 0.10, 0.05 } },
  wild = { fg = { 0.36, 0.48, 0.30 }, beam = { 1, 0.92, 0.65 }, mote = { 1, 0.92, 0.6 }, sky = { 0.07, 0.10, 0.06 } },
}
local ZONE_THEME = {
  rfc = "fire", brd = "fire", brs = "fire", mc = "fire", bwl = "fire", ony = "fire", searing = "fire",
  sfk = "grave", rfd = "grave", scholo = "grave", strat = "grave", naxx = "grave", sm = "grave",
  wc = "deep", bfd = "deep", dock = "deep", gnomer = "deep", stocks = "deep", st = "deep",
  uld = "sand", zf = "sand", aq20 = "sand", aq40 = "sand", mara = "wild", dm = "wild", zg = "wild",
}

---------------------------------------------------------------- the page's geometry (UI_Adventure.lua asks)
function TB.Geometry(GEO, FIT)
  GEO.trashW, GEO.trashH, GEO.bossW, GEO.bossH = 176, 228, 272, 330
  GEO.step, GEO.trashX, GEO.bossX = 166, -56, -112
  FIT.TRASH_PX, FIT.BOSS_PX, FIT.CAT_EDGE = 184, 280, 300
  return W, H, GROUND
end

---------------------------------------------------------------- the stage
function TB.Stage(page, win)
  -- the battle covers the whole window's inside (a child of the page, so it shows with it)
  local root = CreateFrame("Frame", nil, page)
  root:SetSize(W, H)
  level(root, win, 40)
  if root.EnableMouse then root:EnableMouse(true) end
  TB.root, TB.page, TB.win = root, page, win
  local scene = CreateFrame("Frame", nil, root)
  scene:SetSize(W, H); scene:SetPoint("TOPLEFT")
  if scene.SetClipsChildren then scene:SetClipsChildren(true) end
  TB.scene = scene
  -- the zone's cartoon scene, a little wider than the stage so it can drift (the camera pans slowly)
  local sky = scene:CreateTexture(nil, "BACKGROUND", nil, -2); sky:SetAllPoints(); sky:SetColorTexture(0.08, 0.07, 0.10, 1)
  local bg = scene:CreateTexture(nil, "BACKGROUND", nil, -1); bg:SetAllPoints()
  TB.sky, TB.bg = sky, bg
  -- light shafts from above, added and tinted by the zone
  TB.beams = {}
  for i, b in ipairs({ { 0.62, 260, -0.22 }, { 0.80, 190, -0.30 }, { 0.30, 150, -0.16 } }) do
    local t = tex(scene, "BACKGROUND", "bt_beam", 2); t:SetBlendMode("ADD")
    t:SetSize(b[2], H * 1.15); t:SetPoint("TOP", scene, "TOPLEFT", W * b[1], 30)
    t:SetRotation(b[3]); t.base = 0.2 + 0.05 * i; t.phase = i * 1.7
    TB.beams[i] = t
  end
  -- the ground: a soft dark band where the fighters stand, rocks and grass in front
  local band = tex(scene, "BORDER", "bt_shade"); band:SetTexCoord(0, 1, 1, 0)
  band:SetPoint("BOTTOMLEFT"); band:SetPoint("BOTTOMRIGHT"); band:SetHeight(GROUND + 60); band:SetAlpha(0.4)
  local fg = tex(scene, "BORDER", nil, 2); fg:SetTexture(ART .. "bt_fg", "REPEAT", "CLAMP"); fg:SetPoint("BOTTOMLEFT", 0, STRIP - 30); fg:SetPoint("BOTTOMRIGHT", 0, STRIP - 30)
  fg:SetHeight(108)
  TB.fg = fg
  local vig = tex(scene, "ARTWORK", "bt_vignette", -2); vig:SetAllPoints(); vig:SetAlpha(0.6)
  -- the cat's spot: a warm stage glow and a ring on the ground
  local glow = tex(scene, "ARTWORK", "ui_stage", 1); glow:SetBlendMode("ADD"); glow:SetSize(250, 74)
  glow:SetPoint("CENTER", scene, "BOTTOMLEFT", CAT_X + 96, GROUND + 6)
  local ring = tex(scene, "ARTWORK", "bt_ring", 2); ring:SetBlendMode("ADD"); ring:SetSize(210, 64)
  ring:SetPoint("CENTER", scene, "BOTTOMLEFT", CAT_X + 96, GROUND + 6); ring:SetVertexColor(0.55, 0.85, 1); ring:SetAlpha(0.7)
  TB.catGlow, TB.catRing = glow, ring
  -- motes in the air (textures that drift up, in front of the fighters)
  local motes = CreateFrame("Frame", nil, scene); motes:SetAllPoints(); level(motes, scene, 15)
  if motes.EnableMouse then motes:EnableMouse(false) end
  TB.motes = {}
  for i = 1, 22 do
    local t = tex(motes, "OVERLAY", "ui_spark"); t:SetBlendMode("ADD")
    t.x0, t.sp, t.ph, t.sz = random() * W, 14 + random() * 26, random(), 5 + random() * 9
    TB.motes[i] = t
  end
  -- the damage numbers' layer (over the spell effects)
  local nums = CreateFrame("Frame", nil, scene); nums:SetAllPoints(); level(nums, scene, 23)
  if nums.EnableMouse then nums:EnableMouse(false) end
  TB.numLayer = nums
  TB.floats = {}
  TB.MakeFonts()
  root:SetScript("OnUpdate", function(_, e) TB.Update(e) end)
  TB.t = 0
  return scene
end

-- the damage numbers' fonts: Inter Display Extra Bold with a thick outline (Fonts/OFL.txt)
function TB.MakeFonts()
  if TB.fonts then return end
  local face = S.faces.title
  local function mk(name, size, r, g, b)
    local f = CreateFont(name)
    f:SetFont(face, size, "THICKOUTLINE")
    f:SetTextColor(r, g, b)
    f:SetShadowColor(0, 0, 0, 0.9); f:SetShadowOffset(2, -2)
    return f
  end
  TB.fonts = {
    hit = mk("TCFTownDmgHit", 34, 1, 0.93, 0.72), crit = mk("TCFTownDmgCrit", 54, 1, 0.66, 0.14),
    heal = mk("TCFTownDmgHeal", 26, 0.35, 1, 0.42), hurt = mk("TCFTownDmgHurt", 24, 1, 0.3, 0.24),
    miss = mk("TCFTownDmgMiss", 22, 0.72, 0.74, 0.78), dot = mk("TCFTownDmgDot", 22, 1, 0.78, 0.36),
    tap = mk("TCFTownDmgTap", 22, 0.6, 0.86, 1),
  }
  local ab = CreateFont("TCFTownAbility")
  ab:SetFont(face, 18, "OUTLINE"); ab:SetTextColor(1, 0.9, 0.6); ab:SetShadowColor(0, 0, 0, 0.9); ab:SetShadowOffset(1, -1)
  TB.fonts.ability = ab
end

---------------------------------------------------------------- the cat
function TB.CatPlace(holder, bar, cat)
  local scene = TB.scene
  holder:SetScale(CAT_K)
  holder:ClearAllPoints(); holder:SetPoint("BOTTOMLEFT", scene, "BOTTOMLEFT", CAT_X / CAT_K, CAT_Y / CAT_K)
  if bar then bar:ClearAllPoints(); bar:SetPoint("BOTTOM", holder, "TOP", 0, 6 / CAT_K) end
  TB.dx, TB.dy = CAT_X - 30, CAT_Y - 10
  return TB.dx, TB.dy, CAT_K
end
-- over the cat's head (stage units)
-- over the party's left side, beside the cat's bar (clear of the bar, the ability name and the first enemy)
local function catHead() return CAT_X + 8 + random(-10, 10), CAT_Y + 150 + random(0, 14) end

---------------------------------------------------------------- the enemy slots
function TB.Slot(f, i)
  -- under the model (the slot's own textures draw under its model): a soft shadow, the stage glow, the target ring
  f.tShadow = tex(f, "BACKGROUND", "ui_glow", -3); f.tShadow:SetVertexColor(0, 0, 0); f.tShadow:SetAlpha(0.7)
  f.tGlow = tex(f, "BACKGROUND", "ui_stage", -2); f.tGlow:SetBlendMode("ADD"); f.tGlow:SetVertexColor(1, 0.55, 0.35)
  f.tRing = tex(f, "BACKGROUND", "bt_ring", -1); f.tRing:SetBlendMode("ADD"); f.tRing:SetVertexColor(1, 0.45, 0.25); f.tRing:Hide()
  -- over it: the hit flash
  f.tFlash = tex(f.top, "OVERLAY", "ui_glow", 2); f.tFlash:SetBlendMode("ADD"); f.tFlash:SetVertexColor(1, 0.92, 0.75); f.tFlash:SetAlpha(0)
  f.flashA = 0
  -- the name and health bar in the town style
  local bar = f.bar
  S:StyleBar(bar, 0.86, 0.18, 0.16)
  bar:SetHeight(13)
  bar.frame = tex(bar, "BACKGROUND", "ui_barframe", -4); bar.frame:SetPoint("TOPLEFT", -3, 4); bar.frame:SetPoint("BOTTOMRIGHT", 3, -4)
  if bar.text then bar.text:SetFontObject(own("Badge")); bar.text:SetDrawLayer("OVERLAY", 2) end
  f.name:SetFontObject(own("Label"))
end

function TB.SlotFor(f, m, boss)
  local w = f.slotW or 176
  f.bar:SetWidth(boss and 210 or 140)
  f.name:SetWidth(boss and 280 or 190)
  f.tShadow:ClearAllPoints(); f.tShadow:SetSize(w * 0.95, 34); f.tShadow:SetPoint("CENTER", f, "BOTTOM", 0, 6)
  f.tGlow:ClearAllPoints(); f.tGlow:SetSize(w * 1.35, 66); f.tGlow:SetPoint("CENTER", f, "BOTTOM", 0, 8)
  f.tRing:ClearAllPoints(); f.tRing:SetSize(w * 1.1, 44); f.tRing:SetPoint("CENTER", f, "BOTTOM", 0, 6)
  f.tFlash:ClearAllPoints(); f.tFlash:SetSize(w * 1.2, (f.slotH or 228) * 0.9); f.tFlash:SetPoint("CENTER", f, "BOTTOM", 0, (f.slotH or 228) * 0.42)
  f.tGlow:SetVertexColor(boss and 1 or 1, boss and 0.4 or 0.6, boss and 0.2 or 0.4)
end

function TB.ChestY(f) return GROUND + 5 + (f.slotH or 228) * 0.45 end

-- a hit landed on enemy slot f: it flashes; a big one shakes the stage a little
function TB.Hit(f, t)
  if f and f.tFlash then f.flashA = max(f.flashA or 0, (t or 0.2) >= 0.3 and 1 or 0.75) end
  if (t or 0) >= 0.3 then TB.Shake(0.22, 4) end
end
function TB.Shake(secs, px) TB.shakeT, TB.shakePx = max(TB.shakeT or 0, secs), max(px, (TB.shakeT or 0) > 0 and TB.shakePx or 0) end

---------------------------------------------------------------- damage numbers (a pool of font strings)
local function floatKind(txt, r, g, b, big)
  txt = tostring(txt or "")
  if txt == "Miss" then return "miss" end
  local c = txt:sub(1, 1)
  if c == "+" then return "heal" end
  if c == "-" then return "hurt" end
  if big then return "crit" end
  if abs((r or 0) - 0.55) < 0.05 and abs((b or 0) - 1) < 0.05 then return "tap" end
  if abs((r or 0) - 0.9) < 0.05 and abs((g or 0) - 0.8) < 0.05 then return "dot" end
  return "hit"
end

local function newFloat()
  local h = CreateFrame("Frame", nil, TB.numLayer); h:SetSize(10, 10)
  h.burst = h:CreateTexture(nil, "ARTWORK"); h.burst:SetTexture(ART .. "bt_burst"); h.burst:SetPoint("CENTER")
  h.text = h:CreateFontString(nil, "OVERLAY"); h.text:SetPoint("CENTER")
  h:Hide()
  TB.floats[#TB.floats + 1] = h
  return h
end

-- the enemy slot nearest x (for where its head is)
local function slotNear(x)
  local best, bd
  for _, f in ipairs(TB.slots or {}) do
    if f:IsShown() and f.baseX then
      local cx = W + f.baseX - (f.slotW or 176) / 2 + (f.fitDX or 0)
      local d = abs(cx - x)
      if not bd or d < bd then best, bd = f, d end
    end
  end
  return best
end

function TB.Float(txt, x, y, r, g, b, big)
  local kind = floatKind(txt, r, g, b, big)
  local h
  for _, f in ipairs(TB.floats) do if not f.on then h = f; break end end
  if not h then
    if #TB.floats >= 28 then return end
    h = newFloat()
  end
  local px, py, top
  if kind == "heal" or kind == "hurt" then
    px, py = catHead()
    if kind == "hurt" then TB.catHurt = 0.25 end
  else
    -- over the enemy's body, under its name and health bar (they sit over the slot's top)
    local f = slotNear(x)
    local hh = f and (f.fitH or (f.slotH or 228) * 0.8) or 180
    px = (x or W * 0.7) + random(-26, 14)
    py = GROUND + 5 + hh * (kind == "crit" and 0.58 or 0.5) + random(-10, 22)
    -- never born over the enemy's name and health bar
    top = GROUND + (f and f.slotH or 228) - (kind == "crit" and 44 or 30)
  end
  -- numbers close together in time stack up instead of covering each other
  -- (numbers over the same fighter only: the cat's own never push an enemy's, and the other way round)
  local catSide = kind == "heal" or kind == "hurt"
  local gap = kind == "crit" and 50 or 34
  local y0 = py
  for _ = 1, 3 do
    local moved = false
    for _, o in ipairs(TB.floats) do
      local oSide = o.kind == "heal" or o.kind == "hurt"
      if o.on and o ~= h and oSide == catSide and abs(o.x0 + o.dx * o.age - px) < 70 then
        local oy = o.y0 + (o.kind == "crit" and 34 or 52) * o.age
        if abs(oy - py) < gap then py = oy + gap; moved = true end
      end
    end
    if not moved then break end
  end
  -- at most two rows up; past that, beside
  if py - y0 > 2 * gap or (top and py > top) then py = min(y0 + random(0, gap), top or 1e9); px = px + ((catSide or random() < 0.5) and -60 or 60) end
  h.kind, h.on, h.age, h.x0, h.y0 = kind, true, 0, px, py
  h.dx = (kind == "heal" or kind == "hurt") and random(-10, 10) or random(-34, 4)
  h.text:SetFontObject(TB.fonts[kind] or TB.fonts.hit)
  h.text:SetText(txt)
  if kind == "crit" then
    h.burst:SetSize(170, 170); h.burst:Show(); h.burst:SetAlpha(1); h.burst:SetRotation(random() * 6.28)
    TB.Shake(0.2, 4)
  else h.burst:Hide() end
  h:ClearAllPoints(); h:SetPoint("CENTER", TB.scene, "BOTTOMLEFT", px, py)
  h:SetScale(1.7); h:SetAlpha(1); h:Show()
end

local function updateFloats(e)
  for _, h in ipairs(TB.floats) do
    if h.on then
      h.age = h.age + e
      local life = h.kind == "crit" and 1.35 or 1.05
      local a = h.age
      if a >= life then h.on = false; h:Hide()
      else
        -- pop in (big, then settle), rise and drift, fade at the end
        local pop = h.kind == "crit" and 0.16 or 0.11
        local sc = a < pop and (1 + (h.kind == "crit" and 1.1 or 0.7) * (1 - a / pop)) or 1
        h:SetScale(sc)
        local rise = (h.kind == "crit" and 34 or 52) * a + (a < pop and 0 or 0)
        h:ClearAllPoints(); h:SetPoint("CENTER", TB.scene, "BOTTOMLEFT", (h.x0 + h.dx * a) / sc, (h.y0 + rise) / sc)
        h:SetAlpha(a < life - 0.35 and 1 or (life - a) / 0.35)
        if h.kind == "crit" then
          h.burst:SetAlpha(max(0, 1 - a / 0.8)); h.burst:SetRotation(h.burst:GetRotation() + e * 0.8)
        end
      end
    end
  end
end

---------------------------------------------------------------- the ability bar
local SLOT, STEP = 40, 46
function TB.AbilityButton(b)
  b:SetSize(SLOT, SLOT)
  b.townFrame = tex(b, "OVERLAY", "ui_iconframe", 3); b.townFrame:SetPoint("TOPLEFT", -6, 6); b.townFrame:SetPoint("BOTTOMRIGHT", 6, -6)
  local ok, cd = pcall(CreateFrame, "Cooldown", nil, b, "CooldownFrameTemplate")
  if ok and cd then
    cd:SetAllPoints(b.icon)
    try(cd, "SetDrawEdge", true); try(cd, "SetHideCountdownNumbers", true); try(cd, "SetSwipeColor", 0, 0, 0, 0.72)
    b.townCD = cd
  end
  -- the seconds left, over the sweep
  local top = CreateFrame("Frame", nil, b); top:SetAllPoints(); level(top, b, 6)
  b.townSecs = fs(top, own("Num")); b.townSecs:SetPoint("CENTER", 0, 0)
  b.townTop = top
  b.cover:SetAlpha(0); b.cd:SetText("")
end

function TB.AbilityStep(abar, n)
  -- the frame round the row: three slices of bt_abar (the ends 70 wide, the inside stretched)
  if not abar.townL then
    abar.townL = tex(abar, "BACKGROUND", "bt_abar"); abar.townM = tex(abar, "BACKGROUND", "bt_abar"); abar.townR = tex(abar, "BACKGROUND", "bt_abar")
    abar.townL:SetTexCoord(0, 112 / 512, 0, 1); abar.townM:SetTexCoord(112 / 512, 400 / 512, 0, 1); abar.townR:SetTexCoord(400 / 512, 1, 0, 1)
    abar.townL:SetPoint("TOPLEFT"); abar.townL:SetPoint("BOTTOMLEFT"); abar.townL:SetWidth(70)
    abar.townR:SetPoint("TOPRIGHT"); abar.townR:SetPoint("BOTTOMRIGHT"); abar.townR:SetWidth(70)
    abar.townM:SetPoint("TOPLEFT", abar.townL, "TOPRIGHT"); abar.townM:SetPoint("BOTTOMRIGHT", abar.townR, "BOTTOMLEFT")
  end
  local row = max(1, n) * STEP - (STEP - SLOT)
  abar:SetSize(row + 2 * 74, 80)
  abar:SetShown(n > 0)
  return STEP
end

function TB.AbilityCooldown(b, left, cd)
  if left > 0 and cd > 0 then
    -- a new cooldown (or one that jumped): start the sweep from where it is
    local started = GetTime() - (cd - left)
    if b.townCD and (not b.cdStart or abs(b.cdStart - started) > 0.25) then
      b.cdStart = started
      try(b.townCD, "SetCooldown", started, cd)
      b.townCD:Show()
    end
    b.townSecs:SetText(left >= 10 and floor(left) or string.format("%.1f", left))
    b.icon:SetDesaturated(not b.townCD)
    if not b.townCD then b.cover:SetAlpha(1); b.cover:SetHeight(max(1, SLOT * min(1, left / cd))); b.cover:Show() end
  else
    if b.cdStart then b.cdStart = nil; if b.townCD then try(b.townCD, "Clear"); b.townCD:Hide() end end
    b.townSecs:SetText(""); b.icon:SetDesaturated(false); b.cover:Hide()
  end
  if (b.flashA or 0) > 0 then b.flashA = max(0, b.flashA - 0.06); b.flash:SetAlpha(b.flashA) end
end

---------------------------------------------------------------- the HUD (after every part of the page is built)
local function pill(parent, w, h)
  local p = CreateFrame("Frame", nil, parent); p:SetSize(w, h)
  p.bg = tex(p, "BACKGROUND", "ui_plate"); p.bg:SetPoint("TOPLEFT", -4, 6); p.bg:SetPoint("BOTTOMRIGHT", 4, -6)
  p.text = fs(p, own("Label")); p.text:SetPoint("CENTER", 0, 0)
  return p
end

local function reparent(o, parent, by)
  if not o then return end
  if o.SetParent then o:SetParent(parent) end
  if by and o.SetFrameLevel then level(o, parent, by) end
end

function TB.Finish(page, win)
  local P, root, scene = page.adv, TB.root, TB.scene
  if not (P and root) then return end
  TB.P, TB.slots = P, P.slots
  local U = TCF.UI
  P.art:Hide(); P.fallbackSky:Hide(); P.shade:Hide()

  -- the companion beside the cat (a real 3D model), its party
  if TCF.CompanionPreview then
    local ok, cp = pcall(TCF.CompanionPreview, scene, 128, 128)
    if ok and cp then
      cp:ClearAllPoints(); cp:SetPoint("BOTTOMLEFT", scene, "BOTTOMLEFT", 6, GROUND - 2)
      TB.companion = cp
    end
  end
  local cat = P.advCat
  TB.CatPlace(P.catHolder, P.catBar, cat)
  if TCF.advFx then TCF.advFx:CatAt(TB.dx, TB.dy, CAT_K) end
  -- the cat's own small bar over its head, and the ability name over that
  S:StyleBar(P.catBar, 0.25, 0.85, 0.3); P.catBar:SetSize(120, 11)
  local cf = tex(P.catBar, "BACKGROUND", "ui_barframe", -4); cf:SetPoint("TOPLEFT", -3, 4); cf:SetPoint("BOTTOMRIGHT", 3, -4)
  if P.catBar.text then P.catBar.text:SetFontObject(own("Badge")); P.catBar.text:SetDrawLayer("OVERLAY", 2) end
  P.catBar:SetAlpha(0.95)
  local catHit = tex(scene, "ARTWORK", "ui_glow", 3); catHit:SetBlendMode("ADD"); catHit:SetVertexColor(1, 0.2, 0.15)
  catHit:SetSize(220, 220); catHit:SetPoint("CENTER", scene, "BOTTOMLEFT", CAT_X + 96, CAT_Y + 96); catHit:SetAlpha(0)
  TB.catHit = catHit
  P.abilityText:SetFontObject(TB.fonts.ability)
  P.abilityText:ClearAllPoints(); P.abilityText:SetPoint("BOTTOM", P.catBar, "TOP", 0, 8)

  -- HUD layer: over the fight and its effects
  local hud = CreateFrame("Frame", nil, root); hud:SetAllPoints(); level(hud, root, 30)
  TB.hud = hud
  local topShade = tex(hud, "BACKGROUND", "bt_shade"); topShade:SetPoint("TOPLEFT"); topShade:SetPoint("TOPRIGHT"); topShade:SetHeight(120)
  topShade:SetAlpha(0.75)
  -- the bottom bar: dark, a gold rail on top
  local strip = CreateFrame("Frame", nil, hud); strip:SetPoint("BOTTOMLEFT"); strip:SetPoint("BOTTOMRIGHT"); strip:SetHeight(STRIP)
  local sb = strip:CreateTexture(nil, "BACKGROUND"); sb:SetAllPoints(); sb:SetTexture(ART .. "ui_bg"); sb:SetVertexColor(0.8, 0.85, 1); sb:SetAlpha(0.96)
  local sr = tex(strip, "BORDER", "ui_gild_h"); sr:SetPoint("BOTTOMLEFT", strip, "TOPLEFT", 0, -8); sr:SetPoint("BOTTOMRIGHT", strip, "TOPRIGHT", 0, -8); sr:SetHeight(14)
  TB.strip = strip

  -- the party frame (top left): the class in a gold ring with the level, name, health, the numbers that matter
  local unit = CreateFrame("Frame", nil, hud); unit:SetSize(300, 70); unit:SetPoint("TOPLEFT", 8, -8)
  local plate = tex(unit, "BACKGROUND", "bt_unit"); plate:SetPoint("TOPLEFT", 14, 4); plate:SetSize(300, 75)
  local ic = unit:CreateTexture(nil, "ARTWORK"); ic:SetSize(38, 38); ic:SetPoint("CENTER", unit, "TOPLEFT", 38, -32)
  local ringF = CreateFrame("Frame", nil, unit); ringF:SetSize(80, 80); ringF:SetPoint("CENTER", unit, "TOPLEFT", 38, -36); level(ringF, unit, 3)
  local rt = tex(ringF, "ARTWORK", "ui_portrait"); rt:SetAllPoints()
  unit.lvl = fs(ringF, own("Badge")); unit.lvl:SetPoint("BOTTOM", 0, 4)
  unit.name = fs(unit, own("Banner"), "LEFT"); unit.name:SetPoint("TOPLEFT", 86, -8)
  unit.sub = fs(unit, own("Small"), "LEFT"); unit.sub:SetPoint("LEFT", unit.name, "RIGHT", 8, -1)
  local hpf = CreateFrame("Frame", nil, unit); hpf:SetSize(196, 18); hpf:SetPoint("TOPLEFT", 84, -31); level(hpf, unit, 2)
  local hp = CreateFrame("StatusBar", nil, hpf); hp:SetPoint("TOPLEFT", 3, -3); hp:SetPoint("BOTTOMRIGHT", -3, 3)
  S:StyleBar(hp, 0.25, 0.82, 0.3); hp:SetMinMaxValues(0, 1); hp:SetValue(1)
  local hpbg = hp:CreateTexture(nil, "BACKGROUND"); hpbg:SetAllPoints(); hpbg:SetColorTexture(0.03, 0.03, 0.06, 0.95)
  local hpfr = tex(hpf, "OVERLAY", "ui_barframe"); hpfr:SetPoint("TOPLEFT", -2, 3); hpfr:SetPoint("BOTTOMRIGHT", 2, -3)
  local hpTop = CreateFrame("Frame", nil, hpf); hpTop:SetAllPoints(); level(hpTop, hpf, 4)
  unit.hpText = fs(hpTop, own("Badge")); unit.hpText:SetPoint("CENTER", 0, 0)
  unit.hp, unit.icon = hp, ic
  unit.stats = fs(unit, own("Small"), "LEFT"); unit.stats:SetPoint("TOPLEFT", 86, -54)
  TB.unit = unit
  unit:EnableMouse(true)
  U.Tip(unit, function(tt)
    local st = TCF:CombatStats()
    tt:AddLine("Your cat", 1, 0.82, 0)
    tt:AddLine(string.format("DPS %s   Health %s   Armor %s", short(st.dps), short(st.hp), short(st.armor)), 1, 1, 1)
    tt:AddLine(string.format("Crit %.1f%%   Item level %d", st.crit, st.ilvl), 1, 1, 1)
  end)
  P.stats:Hide()

  -- the zone's ribbon (top middle), the pack counter and the Auto-fighting badge under it
  local rib = CreateFrame("Frame", nil, hud); rib:SetSize(340, 66); rib:SetPoint("TOP", 0, -2)
  local rbt = tex(rib, "BACKGROUND", "ui_banner"); rbt:SetAllPoints()
  rib.name = fs(rib, own("Banner")); rib.name:SetPoint("CENTER", 0, 6)
  rib.lv = fs(rib, own("Small")); rib.lv:SetPoint("TOP", rib.name, "BOTTOM", 0, -1)
  TB.ribbon = rib
  TB.packPill = pill(hud, 130, 24); TB.packPill:SetPoint("TOP", rib, "BOTTOM", 0, 2)
  local auto = CreateFrame("Frame", nil, hud); auto:SetSize(150, 26); auto:SetPoint("TOP", TB.packPill, "BOTTOM", 0, -8)
  auto.glow = tex(auto, "BACKGROUND", "ui_glow"); auto.glow:SetBlendMode("ADD"); auto.glow:SetVertexColor(0.45, 0.75, 1)
  auto.glow:SetPoint("TOPLEFT", -34, 22); auto.glow:SetPoint("BOTTOMRIGHT", 34, -22)
  auto.bg = tex(auto, "BORDER", "ui_plate"); auto.bg:SetPoint("TOPLEFT", -4, 6); auto.bg:SetPoint("BOTTOMRIGHT", 4, -6)
  auto.bg:SetVertexColor(0.75, 0.9, 1)
  auto.icon = auto:CreateTexture(nil, "ARTWORK"); auto.icon:SetSize(16, 16); auto.icon:SetPoint("LEFT", 12, 0)
  auto.icon:SetTexture(TCF.Icon("Ability_DualWield")); auto.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
  auto.text = fs(auto, own("Label")); auto.text:SetPoint("LEFT", auto.icon, "RIGHT", 6, 0)
  TB.auto = auto
  -- the zone name's tooltip area follows the ribbon
  if page.advZoneHover then reparent(page.advZoneHover, hud, 2); page.advZoneHover:ClearAllPoints(); page.advZoneHover:SetAllPoints(rib) end

  -- top right: Fight, Abilities, Expeditions; the zone arrows with what the next zone needs; Help, Bosses and loot
  local views = { { "Fight", win.TAB_ADVENTURE }, { "Abilities", win.TAB_ABILITIES }, { "Expeditions", win.TAB_EXPEDITIONS } }
  TB.viewBtns = {}
  local prev
  for k = #views, 1, -1 do
    local v = views[k]
    local b = U.Button(hud, v[1], k == 3 and 96 or 80, 20, function() win:ClickTab(v[2]); TCF:PlaySound("click") end)
    if prev then b:SetPoint("RIGHT", prev, "LEFT", -4, 0) else b:SetPoint("TOPRIGHT", -10, -10) end
    b.label = v[1]
    TB.viewBtns[k] = b; prev = b
  end
  TB.viewBtns[1]:LockHighlight()
  reparent(P.nextTier, hud, 3); reparent(P.prevTier, hud, 3); reparent(P.tierLabel, hud)
  P.nextTier:ClearAllPoints(); P.nextTier:SetPoint("TOPRIGHT", -10, -36)
  P.prevTier:ClearAllPoints(); P.prevTier:SetPoint("RIGHT", P.nextTier, "LEFT", -4, 0)
  P.tierLabel:ClearAllPoints(); P.tierLabel:SetPoint("TOPRIGHT", -10, -64); P.tierLabel:SetWidth(300)
  P.tierLabel:SetFontObject(own("Small")); P.tierLabel:SetJustifyH("RIGHT")
  local zl = fs(hud, own("Label"), "RIGHT"); zl:SetPoint("RIGHT", P.prevTier, "LEFT", -8, 0); zl:SetText("Zone")
  if page.advHelpBtn and page.advLootBtn then
    reparent(page.advLootBtn, hud, 3); reparent(page.advHelpBtn, hud, 3)
    page.advLootBtn:ClearAllPoints(); page.advLootBtn:SetPoint("RIGHT", zl, "LEFT", -10, 0); page.advLootBtn:SetSize(120, 20)
    page.advHelpBtn:ClearAllPoints(); page.advHelpBtn:SetPoint("RIGHT", page.advLootBtn, "LEFT", -4, 0); page.advHelpBtn:SetSize(54, 20)
  end
  P.zoneText:Hide(); P.zoneSub:Hide()

  -- top left, under the party frame: the level warning, the threat badge, the battle log
  page.advThreatX, page.advThreatY = 10, -94
  local logBox = CreateFrame("Frame", nil, hud); logBox:SetSize(300, TB.LOG_H + 10)
  local lbg = logBox:CreateTexture(nil, "BACKGROUND"); lbg:SetAllPoints(); lbg:SetTexture(ART .. "bt_shade"); lbg:SetTexCoord(1, 0, 0, 0, 1, 1, 0, 1)
  lbg:SetAlpha(0.45)
  TB.logBox = logBox
  reparent(P.logText, logBox)
  P.logText:ClearAllPoints(); P.logText:SetPoint("TOPLEFT", 8, -5); P.logText:SetWidth(284); P.logText:SetHeight(TB.LOG_H)
  P.logText:SetFontObject(own("Small")); if P.logText.SetSpacing then P.logText:SetSpacing(2) end

  -- the bottom bar: Auto-advance and Retreat, the satchel, the status line, the stage arrows
  reparent(P.autoCB, strip, 3); reparent(P.autoText, strip); reparent(P.retreat, strip, 3)
  reparent(P.prevStage, strip, 3); reparent(P.nextStage, strip, 3)
  P.autoCB:ClearAllPoints(); P.autoCB:SetPoint("LEFT", strip, "LEFT", 12, -2)
  P.autoText:ClearAllPoints(); P.autoText:SetPoint("LEFT", P.autoCB, "RIGHT", 2, 1); P.autoText:SetFontObject(own("Label"))
  P.retreat:ClearAllPoints(); P.retreat:SetPoint("LEFT", P.autoText, "RIGHT", 12, -1)
  P.nextStage:ClearAllPoints(); P.nextStage:SetPoint("RIGHT", strip, "RIGHT", -12, -2)
  P.prevStage:ClearAllPoints(); P.prevStage:SetPoint("RIGHT", P.nextStage, "LEFT", -6, 0)
  if page.advSatchel then
    reparent(page.advSatchel, strip, 3)
    page.advSatchel:ClearAllPoints(); page.advSatchel:SetPoint("LEFT", P.retreat, "RIGHT", 16, 0)
  end
  if page.advStatus then
    reparent(page.advStatus, strip)
    page.advStatusW = TB.STATUS_W
    page.advStatus:ClearAllPoints(); page.advStatus:SetPoint("RIGHT", P.prevStage, "LEFT", -14, 0)
    page.advStatus:SetWidth(TB.STATUS_W); page.advStatus:SetHeight(STRIP - 10)
    page.advStatus:SetFontObject(own("Small")); page.advStatus:SetJustifyH("RIGHT")
    if page.advStatus.SetMaxLines then page.advStatus:SetMaxLines(3) end
  end
  if page.advStopFarm then
    reparent(page.advStopFarm, hud, 3)
    page.advStopFarm:ClearAllPoints(); page.advStopFarm:SetPoint("BOTTOMRIGHT", hud, "BOTTOMRIGHT", -12, STRIP + 10)
  end
  -- the ability bar, framed, just over the bottom bar in the middle
  reparent(P.abar, hud, 4)
  P.abar:ClearAllPoints(); P.abar:SetPoint("BOTTOM", hud, "BOTTOM", 0, STRIP - 22)
  for _, b in ipairs(TCF.UI.advAbilityButtons or {}) do level(b, P.abar, 2); if b.townTop then level(b.townTop, b, 6) end end
  -- the panels that open over the fight (the guide, Bosses and loot): in the middle, over everything
  for _, k in ipairs({ "advGuide", "advLoot" }) do
    local f = page[k]
    if f then
      reparent(f, root, 80)
      f:ClearAllPoints(); f:SetPoint("CENTER", root, "CENTER", 0, 10); f:SetSize(560, 440)
    end
  end
  -- the level warning and the threat badge look like the pills
  if P.gapBar then reparent(P.gapBar, hud, 5) end
  if page.advThreat then
    reparent(page.advThreat, hud, 5)
    if page.advThreat.text then page.advThreat.text:SetFontObject(own("Label")) end
  end
  -- the start card (when resting) and the away line stay on the stage
  P.startText:SetFontObject(own("Banner"))

  -- where the battle sits: over the window's inside (full), or scaled into the page (compact, narrow)
  local onLayout = win.OnLayout
  function win:OnLayout(mode)
    if onLayout then onLayout(self, mode) end
    TB.Place(mode)
  end
  TB.Place(win.layoutMode or (win.LayoutMode and win:LayoutMode()) or "full")
end

function TB.Place(mode)
  local root, win, page = TB.root, TB.win, TB.page
  if not root then return end
  root:ClearAllPoints()
  local h = H
  if mode == "full" then
    root:SetScale(1)
    root:SetPoint("TOPLEFT", win, "TOPLEFT", 16, -46)
  else
    -- scaled to the page's width and as tall as the page (more of the zone's sky shows); the window's own
    -- Fight, Abilities, Expeditions row shows over the page, so the battle's own one hides
    local pw, ph = page:GetWidth(), page:GetHeight()
    if type(pw) ~= "number" or pw <= 0 then pw = 560 end
    local k = pw / W
    if type(ph) == "number" and ph > 0 then h = max(H, ph / k) end
    root:SetScale(k)
    root:SetPoint("TOPLEFT", page, "TOPLEFT", 0, 0)
  end
  root:SetSize(W, h); TB.scene:SetSize(W, h); TB.h = h
  local full = mode == "full"
  for _, b in ipairs(TB.viewBtns or {}) do b:SetShown(full) end
  local P = TB.P
  TB.mode = mode
end

---------------------------------------------------------------- keeping it current
function TB.Refresh(page)
  if not TB.hud then return end
  local cd = TCF:CD()
  local adv = cd.adv
  local t = TCF:AdvTier(adv.tier)
  -- the zone's scene, light and motes
  if t.key and TB.zoneKey ~= t.key then
    TB.zoneKey = t.key
    TB.bg:SetTexture(TCF.ART_PATH .. "v\\bg_" .. t.key)
    local th = THEME[ZONE_THEME[t.key] or "wild"]
    TB.theme = th
    TB.fg:SetVertexColor(th.fg[1], th.fg[2], th.fg[3])
    TB.sky:SetColorTexture(th.sky[1], th.sky[2], th.sky[3], 1)
    for _, b in ipairs(TB.beams) do b:SetVertexColor(th.beam[1], th.beam[2], th.beam[3]) end
    for _, m in ipairs(TB.motes) do m:SetVertexColor(th.mote[1], th.mote[2], th.mote[3]) end
  elseif not t.key and TB.zoneKey ~= "?" then
    TB.zoneKey = "?"
    if type(t.art) == "string" then TB.bg:SetTexture("Interface\\AddOns\\TapCatForever\\Art\\" .. t.art) else TB.bg:SetTexture(nil) end
    TB.theme = THEME.wild
  end
  -- the ribbon, the pack counter, the badge
  TB.ribbon.name:SetText(t.name .. (t.raid and "  |cffff8000Raid|r" or ""))
  TB.ribbon.lv:SetText(string.format("Levels %d-%d", t.min, t.max))
  local n = TCF:AdvStages(adv.tier)
  local txt
  if adv.stage % 2 == 0 then
    txt = string.format("Boss %d / %d  |cffff9a40%s|r", adv.stage / 2, floor(n / 2), t.bosses[adv.stage / 2][1])
  else
    txt = string.format("Pack %d / %d", (adv.stage + 1) / 2, math.ceil(n / 2))
  end
  local pp = TB.packPill
  pp.text:SetText(txt)
  local tw = pp.text:GetStringWidth() or 100
  pp:SetWidth(max(120, tw + 34))
  local run = TCF.advRun
  local away = TCF:IsOnExpedition(TCF.db.class)
  local fighting = adv.active and not away
  TB.auto:SetShown(fighting and true or false)
  TB.auto.text:SetText(adv.farm and "Auto-fighting: farming" or "Auto-fighting")
  TB.auto:SetWidth((TB.auto.text:GetStringWidth() or 90) + 48)
  -- the companion beside the cat
  if TB.companion and TB.companion.SetComp then
    local c = TCF.Companion and TCF:Companion()
    TB.companion:SetComp(c); TB.companion:SetShown(c ~= nil)
  end
  -- the party frame
  local unit = TB.unit
  local class = TCF.CLASS_BY_KEY[TCF.db.class]
  unit.name:SetText(UnitName and UnitName("player") or "Your cat")
  unit.sub:SetText(class and class.name or "")
  unit.lvl:SetText(cd.level or 1)
  if TB.iconClass ~= TCF.db.class and TCF.SetClassIcon then TB.iconClass = TCF.db.class; TCF.SetClassIcon(unit.icon, TCF.db.class) end
  local st = TCF:CombatStats()
  unit.stats:SetText(string.format("DPS |cffffffff%s|r   Crit |cffffffff%.1f%%|r   Item level |cffffffff%d|r", short(st.dps), st.crit, st.ilvl))
  -- Fight, Abilities, Expeditions with their counts
  local abil, exp = TCF:AdventureCounts()
  local vb = TB.viewBtns
  vb[2]:SetText(abil > 0 and ("Abilities |cff20ff20(" .. TCF.Commas(abil) .. ")|r") or "Abilities")
  vb[3]:SetText(exp > 0 and ("Expeditions |cff20ff20(" .. TCF.Commas(exp) .. ")|r") or "Expeditions")
  -- the log sits under whatever shows in the top-left corner
  local y = -96
  local P = TB.P
  if P.gapBar and P.gapBar:IsShown() then y = y - 40 end
  if page.advThreat and page.advThreat:IsShown() then y = y - 26 end
  TB.logBox:ClearAllPoints(); TB.logBox:SetPoint("TOPLEFT", TB.hud, "TOPLEFT", 6, y)
  local lt = P.logText and P.logText:GetText()
  TB.logBox:SetShown(lt ~= nil and lt ~= "")
  local lh = P.logText.GetStringHeight and P.logText:GetStringHeight() or TB.LOG_H
  if type(lh) ~= "number" or lh <= 0 then lh = TB.LOG_H end
  TB.logBox:SetHeight(min(TB.LOG_H, lh) + 12)
end

function TB.Update(e)
  TB.t = (TB.t or 0) + e
  local t = TB.t
  -- the camera pans slowly across the zone's scene (its picture is wider than the stage)
  local Hh = TB.h or H
  local span = 1 - (W / Hh) / 2
  if span > 0 then
    local u = span * (0.5 + 0.5 * sin(t * 0.05))
    TB.bg:SetTexCoord(u, u + (1 - span), 0, 1)
    local fu = (t * 0.012) % 1
    TB.fg:SetTexCoord(fu, fu + 0.87, 0, 1)
  end
  for _, b in ipairs(TB.beams) do b:SetAlpha(b.base + 0.06 * sin(t * 0.5 + b.phase)) end
  -- motes rise and sway, then start again at the bottom
  for _, m in ipairs(TB.motes) do
    local ph = (m.ph + t * m.sp / H) % 1
    local x = (m.x0 + sin(t * 0.7 + m.ph * 9) * 24) % W
    m:ClearAllPoints(); m:SetPoint("CENTER", TB.scene, "BOTTOMLEFT", x, STRIP + ph * (Hh - STRIP))
    m:SetSize(m.sz, m.sz)
    m:SetAlpha((ph < 0.15 and ph / 0.15 or (ph > 0.75 and (1 - ph) / 0.25 or 1)) * 0.55)
  end
  TB.catGlow:SetAlpha(0.7 + 0.15 * sin(t * 1.6))
  TB.catRing:SetAlpha(0.5 + 0.2 * sin(t * 2.2))
  if TB.auto and TB.auto:IsShown() then TB.auto.glow:SetAlpha(0.35 + 0.25 * sin(t * 3)) end
  -- the stage shakes on big hits
  if (TB.shakeT or 0) > 0 then
    TB.shakeT = TB.shakeT - e
    local k = max(0, TB.shakeT) / 0.22
    TB.scene:ClearAllPoints(); TB.scene:SetPoint("TOPLEFT", random(-1, 1) * TB.shakePx * k, random(-1, 1) * TB.shakePx * k)
    if TB.shakeT <= 0 then TB.scene:ClearAllPoints(); TB.scene:SetPoint("TOPLEFT") end
  end
  -- the cat flashes red when hit
  if (TB.catHurt or 0) > 0 then TB.catHurt = max(0, TB.catHurt - e); TB.catHit:SetAlpha(TB.catHurt * 2) end
  -- the enemies: hit flashes fade, the target's ring
  local run = TCF.advRun
  for i, f in ipairs(TB.slots or {}) do
    if f.flashA and f.flashA > 0 then f.flashA = max(0, f.flashA - e * 5); f.tFlash:SetAlpha(f.flashA * 0.8) end
    if f.tRing then
      local on = f:IsShown() and run and run.target == i and f.mob and f.mob.alive
      f.tRing:SetShown(on and true or false)
      if on then f.tRing:SetAlpha(0.55 + 0.3 * sin(t * 4)) end
    end
  end
  -- the party frame's health
  if run and TB.unit then
    local hp = TB.unit.hp
    hp:SetMinMaxValues(0, max(1, run.catMax or 1)); hp:SetValue(max(0, run.catHP or 0))
    TB.unit.hpText:SetText(short(max(0, run.catHP or 0)) .. " / " .. short(run.catMax or 0) .. ((run.shield or 0) > 0 and (" |cff99ccff+" .. short(run.shield) .. "|r") or ""))
  end
  updateFloats(e)
end

---------------------------------------------------------------- after every other part of the page
local build = TCF.UI.Builders.adventure
TCF.UI.Builders.adventure = function(page, win)
  local refresh = build(page, win)
  if not (TCF:IsSkin("town") and page.adv and TB.root and TB.page == page) then return refresh end
  TB.Finish(page, win)
  return function(...)
    refresh(...)
    TB.Refresh(page)
  end
end

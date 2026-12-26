-- TapCatForever: one way to fit a creature's 3D model inside a box (1.9.2)
-- The parts the Adventure page's enemies have used since 1.6 (a ModelScene actor, measured by the game,
-- with ModelBoundsData.lua as the fallback) live here now, shared, and TCF.ModelFit.NewBox puts a
-- creature inside a box: a clipping frame the size of the box, a scene that fills it, and the model
-- scaled and centred so all of it shows with a small margin, feet on the box's floor, at every turn of
-- its sway. Used by the Professions tab's Hunting Grounds and Cloth Spots and by the Darkmoon Faire's big
-- card. (Before 1.9.2 those were PlayerModel frames with one fixed camera, which the game resets when a
-- model loads: a devilsaur filled its whole box and was cut on every side, a panther was tiny.)
--
-- In game, if a creature still looks off:
--   /run TapCatForever:ModelFitDebug()          prints how each box's creature was fitted
--   /run TapCatForever:ModelFitDisplayScale(true) fits the boxes as if the game draws creatures with their
--                                               display scale (false: without it, the default), and refits
local ADDON, TCF = ...
local floor, max, min = math.floor, math.max, math.min

local M = {
  CAM_DIST = 50, FOV = 0.2,          -- far camera, narrow view: little perspective (the Adventure page's)
  TRUST_LO = 0.7, TRUST_HI = 1.4,    -- a measured box this far off the size table (after the display-scale check) isn't used
  TYPICAL_H = 2.46,                  -- a typical creature's height in yards (the box used with no size at all)
  -- Boxes only (the Adventure page keeps its own setting, UI_Adventure.lua FIT). The size table includes
  -- each creature's display scale (CreatureDisplayInfo.CreatureModelScale). Three in-game reports say a
  -- ModelScene actor is drawn WITHOUT it (1.7.11's companion previews: small cats huge, sabers tiny; the
  -- Earthborer "too big" in Adventure; both off by about 1 / display scale), so boxes fit the size
  -- without it. If that turns out wrong, /run TapCatForever:ModelFitDisplayScale(true) flips it.
  DRAWN_WITH_DISPLAY_SCALE = false,
  -- the box's timings (seconds)
  CHECK = 0.6,                       -- until the first model-file check
  RECHECK = 2,                       -- a model with no file yet is set again and checked once more this much later
  SETTLE = 0.5,                      -- to wait for the measured box after the model loads
  GIVEUP = 6,                        -- a model still loading by then is fitted from its size row and shown when it arrives
  WATCH = 60,                        -- how long a box fitted that way keeps watching for the model to arrive
}
TCF.ModelFit = M

-- known offenders, used when neither the measured bounds nor ModelBoundsData.lua are available:
-- { height, length, width, bottom, display scale } in yards; cam tunes the Adventure page's old PlayerModel fallback
M.MODEL_OVERRIDE = {
  [548] = { 4.40, 2.34, 3.82, -0.01, 1.30, cam = 2.6 }, -- Foe Reaper 4000: tall harvest golem
  [383] = { 2.02, 1.74, 1.68, 0.00, 1.15, cam = 2.1 },  -- Sergeant Brashclaw (gnoll)
  [384] = { 2.02, 1.74, 1.68, 0.00, 1.15, cam = 2.1 },  -- Hogger (the same gnoll model)
  [540] = { 1.71, 1.35, 1.32, -0.04, 1.30, cam = 2.1 }, -- Slark (murloc)
}
M.DEFAULT_BOX = { x1 = -0.75, x2 = 0.75, y1 = -0.6, y2 = 0.6, z1 = 0, z2 = M.TYPICAL_H }
local MODEL_OVERRIDE = M.MODEL_OVERRIDE

local function call(o, method, ...)
  local fn = o and o[method]
  if type(fn) ~= "function" then return false end
  return pcall(fn, o, ...)
end
M.call = call

local function boundsRow(id)
  return (TCF.MODEL_BOUNDS and TCF.MODEL_BOUNDS[id]) or MODEL_OVERRIDE[id]
end
M.boundsRow = boundsRow

local function displayScale(id)
  local d = boundsRow(id)
  local ds = d and tonumber(d[5])
  return ds and ds > 0 and ds or 1
end
M.displayScale = displayScale

local function tableBox(id)
  local d = boundsRow(id)
  if d and d[1] and d[1] > 0 then
    return { x1 = -d[2] / 2, x2 = d[2] / 2, y1 = -d[3] / 2, y2 = d[3] / 2, z1 = d[4], z2 = d[4] + d[1] },
      (TCF.MODEL_BOUNDS and TCF.MODEL_BOUNDS[id]) and "table" or "override"
  end
end
M.tableBox = tableBox

local function scaleBox(b, m)
  if m == 1 then return b end
  return { x1 = b.x1 * m, x2 = b.x2 * m, y1 = b.y1 * m, y2 = b.y2 * m, z1 = b.z1 * m, z2 = b.z2 * m }
end
M.scaleBox = scaleBox

-- the actor's bounding box at scale 1; both return shapes (6 numbers, or two vectors) are handled
local function measuredBox(a)
  for _, getter in ipairs({ "GetActiveBoundingBox", "GetMaxBoundingBox" }) do
    local r = { call(a, getter) }
    if r[1] then
      local p = { r[2], r[3], r[4], r[5], r[6], r[7] }
      if type(r[2]) == "table" and type(r[3]) == "table" then
        local lo, hi = r[2], r[3]
        if lo.GetXYZ and hi.GetXYZ then
          local ok1, ax, ay, az = pcall(lo.GetXYZ, lo)
          local ok2, bx, by, bz = pcall(hi.GetXYZ, hi)
          if ok1 and ok2 then p = { ax, ay, az, bx, by, bz } end
        else
          p = { lo.x, lo.y, lo.z, hi.x, hi.y, hi.z }
        end
      end
      local good = true
      for i = 1, 6 do if type(p[i]) ~= "number" or p[i] ~= p[i] or math.abs(p[i]) > 1e4 then good = false end end
      if good and p[6] - p[3] > 0.05 and p[4] >= p[1] and p[5] >= p[2] then
        return { x1 = p[1], y1 = p[2], z1 = p[3], x2 = p[4], y2 = p[5], z2 = p[6] }
      end
    end
  end
end
M.measuredBox = measuredBox

-- The box to fit: how big the model is drawn at actor scale 1. mb is the game's measured box (or nil);
-- drawn: whether the game draws the creature with its display scale (nil: the boxes' switch).
-- Returns the box, where it came from, and the measured/table height ratio (for the debug print).
-- With drawn true this is the Adventure page's choice exactly as it was before 1.9.2.
local function chooseBox(id, mb, drawn)
  if drawn == nil then drawn = M.DRAWN_WITH_DISPLAY_SCALE and true or false end
  local tb, tsrc = tableBox(id)
  if not tb then
    if mb then return mb, "measured (no table entry)" end
    return M.DEFAULT_BOX, "default"
  end
  local ds = displayScale(id)
  -- what a box without the display scale is multiplied by to match what is drawn
  local rawMul = drawn and ds or 1
  -- and a box with it (the size table's)
  local withMul = drawn and 1 or 1 / ds
  if mb then
    local r = (mb.z2 - mb.z1) / (tb.z2 - tb.z1)
    -- nearer the table divided by the display scale than the table itself: measured without it
    local raw = ds ~= 1 and math.abs(math.log(r * ds)) < math.abs(math.log(r))
    local rr = raw and r * ds or r
    if rr >= M.TRUST_LO and rr <= M.TRUST_HI then
      if raw then return scaleBox(mb, rawMul), "measured, no display scale", r end
      if withMul ~= 1 then return scaleBox(mb, withMul), "measured, display scale taken out", r end
      return mb, "measured", r
    end
    -- far off the creature's data (spell effects, odd bounds): use the data
    if not raw then return scaleBox(tb, withMul), tsrc .. " (measured box off)", r end
    return scaleBox(tb, rawMul / ds), tsrc .. " (measured box off, no display scale)", r
  end
  -- nothing measured: the table (without the display scale if the game draws without it)
  return scaleBox(tb, withMul), tsrc
end
M.chooseBox = chooseBox

local function project(sc, x, y, z)
  local ok, u, v = call(sc, "Project3DPointTo2D", x, y, z)
  if ok and type(u) == "number" and type(v) == "number" then return u, v end
end
M.project = project

-- pixels per yard at the camera's focus, where the scene's centre is, and which way is screen-right.
-- Measured by projecting test points a frame after the test camera is set (the projection may use
-- the last drawn frame's camera). Returns nil while that is pending; with final, it doesn't wait and
-- works it out from the field of view instead.
local function calibrate(sc, final)
  local W, H = sc:GetWidth() or 0, sc:GetHeight() or 0
  local es = sc.GetEffectiveScale and sc:GetEffectiveScale() or 1
  local key = string.format("%.1f:%.1f:%.4f", W, H, es or 1)
  if sc.cal and sc.cal.key == key and (sc.cal.how == "projected" or final) then return sc.cal end
  local D = M.CAM_DIST
  local u0, v0, v1, u1, _
  if sc.calArmed == key then
    u0, v0 = project(sc, 0, 0, 0)
    _, v1 = project(sc, 0, 0, 1)
    u1 = project(sc, 0, 1, 0)
  end
  local cal
  if u0 and v0 and v1 and u1 then
    -- Blizzard's code divides by the effective scale (physical pixels); accept plain UI units too.
    -- The test point (0,0,0) is on the camera's axis, so it must land on the scene's centre
    -- (if the projection still uses the last drawn frame's camera it won't, and we try again).
    local bestErr = 0.05
    for _, div in ipairs({ es, 1 }) do
      if type(div) == "number" and div > 0 then
        local cu, cv, k, ku = u0 / div, v0 / div, (v1 - v0) / div, (u1 - u0) / div
        local flip = k < 0
        if flip then cv, k = H - cv, -k end -- y measured from the top
        local err = max(math.abs(cu / W - 0.5), math.abs(cv / H - 0.5))
        if k > 0.5 and err < bestErr and math.abs(math.abs(ku) - k) <= k * 0.25 then
          bestErr = err
          cal = { k = k, u0 = cu, v0 = cv, side = ku < 0 and -1 or 1, div = div, flip = flip, how = "projected" }
        end
      end
    end
  end
  if not cal and not final then
    call(sc, "SetCameraPosition", -D, 0, 0)
    call(sc, "SetCameraOrientationByYawPitchRoll", 0, 0, 0)
    sc.calArmed = key
    return nil
  end
  if not cal then
    -- camera looks along +X with Z up, so screen-right is -Y. Whether the field of view spans the
    -- height or the width isn't known: assume the one that gives more pixels per yard, so models
    -- come out a little small rather than too big.
    cal = { k = max(W, H) / (2 * D * math.tan(M.FOV / 2)), u0 = W / 2, v0 = H / 2, side = -1, how = "estimated" }
  end
  cal.key, cal.W, cal.H = key, W, H
  -- light from the camera, a little from above and from the cat's side
  call(sc, "SetLightDirection", 0.75, 0.35 * cal.side, -0.55)
  sc.cal = cal
  return cal
end
M.calibrate = calibrate

-- a ModelScene on f with one actor, its camera and light set up. opts.keepParentAlpha: the scene fades
-- with its parents (a box); otherwise its transparency is driven only through the actor (Adventure).
-- Returns scene, actor, or nil, nil and why not.
local function newScene(f, opts)
  local ok, sc = pcall(CreateFrame, "ModelScene", nil, f)
  if not ok or type(sc) ~= "table" then return nil, nil, "no ModelScene" end
  for _, n in ipairs({ "CreateActor", "SetCameraPosition", "SetCameraOrientationByYawPitchRoll" }) do
    if type(sc[n]) ~= "function" then sc:Hide(); return nil, nil, "ModelScene has no " .. n end
  end
  local okA, a = pcall(sc.CreateActor, sc)
  if not okA or type(a) ~= "table" then sc:Hide(); return nil, nil, "CreateActor failed" end
  for _, n in ipairs({ "SetModelByCreatureDisplayID", "SetScale", "SetYaw", "SetAnimation" }) do
    if type(a[n]) ~= "function" then sc:Hide(); return nil, nil, "actor has no " .. n end
  end
  call(sc, "SetCameraFieldOfView", M.FOV)
  call(sc, "SetCameraNearClip", 1)
  call(sc, "SetCameraFarClip", 400)
  call(sc, "SetLightVisible", true)
  call(sc, "SetLightType", Enum and Enum.ModelLightType and Enum.ModelLightType.Directional or 0)
  call(sc, "SetLightAmbientColor", 0.7, 0.7, 0.7)
  call(sc, "SetLightDiffuseColor", 0.8, 0.8, 0.8)
  call(sc, "SetLightDirection", 0.75, -0.35, -0.55)
  if opts and opts.keepParentAlpha then
    call(sc, "SetIgnoreParentAlpha", false)
  else
    -- the model's transparency is driven only through the actor, so a fade isn't applied twice and
    -- "hidden until placed" works whatever the scene does with frame alpha
    sc.ownAlpha = (call(sc, "SetIgnoreParentAlpha", true))
  end
  -- clicks go through to what is under it
  call(sc, "EnableMouse", false)
  return sc, a
end
M.newScene = newScene

------------------------------------------------ a creature in a box
-- PlayerModel-style facing (0 looks at you, + turns it to its left) as the actor's yaw
local function yawFor(facing, side) return math.pi - facing * (side or -1) end

-- Where the corners of box (scaled by s, turned by every yaw in yaws) land on screen with the camera at
-- (camX, camY, camZ) looking along +X: u from the scene's left, v from its bottom (UI units).
local function extents(G, s, camY, camZ)
  local k, D, side = G.k, M.CAM_DIST, G.side
  local u1, u2, v1, v2 = math.huge, -math.huge, math.huge, -math.huge
  for _, p in ipairs(G.pts) do
    local d = D + (p[1] - G.xc) * s
    local f = k * D / max(D * 0.25, d)
    local u = G.u0 + side * (p[2] * s - camY) * f
    local v = G.v0 + (p[3] * s - camZ) * f
    if u < u1 then u1 = u end
    if u > u2 then u2 = u end
    if v < v1 then v1 = v end
    if v > v2 then v2 = v end
  end
  return u1, u2, v1, v2
end

-- the scale and camera that put the whole box, at every yaw, inside the scene less the margin: centred
-- across, its lowest point on the floor (margin up), as big as fits. Pure numbers (no game calls).
local function solve(box, cal, yaws, margin)
  local W, H = cal.W, cal.H
  local G = { k = cal.k, side = cal.side or -1, u0 = cal.u0 or W / 2, v0 = cal.v0 or H / 2, pts = {} }
  local dlo, dhi, alo, ahi = math.huge, -math.huge, math.huge, -math.huge
  for _, yaw in ipairs(yaws) do
    local c, sn = math.cos(yaw), math.sin(yaw)
    for _, x in ipairs({ box.x1, box.x2 }) do
      for _, y in ipairs({ box.y1, box.y2 }) do
        local rx, ry = x * c - y * sn, x * sn + y * c
        dlo, dhi, alo, ahi = min(dlo, rx), max(dhi, rx), min(alo, ry), max(ahi, ry)
        G.pts[#G.pts + 1] = { rx, ry, box.z1 }
        G.pts[#G.pts + 1] = { rx, ry, box.z2 }
      end
    end
  end
  G.xc = (dlo + dhi) / 2
  local aw, ah = max(1, W - 2 * margin), max(1, H - 2 * margin)
  local h, wide = max(0.05, box.z2 - box.z1), max(0.05, ahi - alo)
  local s = min(ah / (h * G.k), aw / (wide * G.k))
  local camY, camZ = (alo + ahi) / 2 * s, box.z1 * s - (margin - G.v0) / G.k
  for _ = 1, 12 do
    local u1, u2, v1, v2 = extents(G, s, camY, camZ)
    local q = min(aw / max(0.01, u2 - u1), ah / max(0.01, v2 - v1))
    -- move the camera so the drawing is centred across and stands on the floor, then rescale
    camY = camY + G.side * ((u1 + u2) / 2 - W / 2) / G.k
    camZ = camZ + (v1 - margin) / G.k
    if math.abs(q - 1) < 0.001 and math.abs((u1 + u2) / 2 - W / 2) < 0.05 and math.abs(v1 - margin) < 0.05 then break end
    camY, camZ, s = camY * q, camZ * q, s * q
  end
  -- never past the margin: a last small shrink for whatever the steps above left over
  local u1, u2, v1, v2 = extents(G, s, camY, camZ)
  local q = min(1, aw / max(0.01, u2 - u1), ah / max(0.01, v2 - v1))
  if q < 1 then
    s, camY, camZ = s * q * 0.995, camY * q * 0.995, camZ * q * 0.995
    u1, u2, v1, v2 = extents(G, s, camY, camZ)
    camY = camY + G.side * ((u1 + u2) / 2 - W / 2) / G.k
    camZ = camZ + (v1 - margin) / G.k
    u1, u2, v1, v2 = extents(G, s, camY, camZ)
  end
  return { s = s, camX = G.xc * s - M.CAM_DIST, camY = camY, camZ = camZ, u1 = u1, u2 = u2, v1 = v1, v2 = v2 }
end
M.solve = solve

-- the turns a box's fit must hold: its facing, and every turn of its sway
local function swayYaws(facing, sway, side)
  local yaws = {}
  if not sway or sway <= 0 then return { yawFor(facing, side) } end
  local n = 24
  for i = 0, n do yaws[#yaws + 1] = yawFor(facing - sway + 2 * sway * i / n, side) end
  return yaws
end

local FIT_CACHE = {}   -- display, box size, UI scale, turns, switch -> the finished fit (a reopened page doesn't re-measure)
local MEASURED = {}    -- display -> the game's measured box at scale 1 (measured once per session)
local BAD = {}         -- display IDs this client has no model for
M.boxes = setmetatable({}, { __mode = "k" })

local Box = {}
Box.__index = Box

local function fitKey(b)
  local sc = b.scene
  local es = sc.GetEffectiveScale and sc:GetEffectiveScale() or 1
  return string.format("%d:%.1f:%.1f:%.4f:%.3f:%.3f:%.1f:%s", b.id or 0, sc:GetWidth() or 0, sc:GetHeight() or 0, es or 1,
    b.facing, b.sway, b.margin, tostring(M.DRAWN_WITH_DISPLAY_SCALE and true or false))
end

local function running(b, on)
  if on then
    if not b.ticking then b.ticking = true; b.clip:SetScript("OnUpdate", function(_, e) b:Step(e) end) end
  elseif b.ticking then
    b.ticking = false; b.clip:SetScript("OnUpdate", nil)
  end
end

-- place the actor for a finished fit and show it
local function place(b, p, info)
  local sc, a = b.scene, b.actor
  call(a, "SetScale", p.s); call(a, "SetPosition", 0, 0, 0); call(a, "SetYaw", b.yaw or yawFor(b.facing, p.side))
  call(sc, "SetCameraPosition", p.camX, p.camY, p.camZ)
  call(sc, "SetCameraOrientationByYawPitchRoll", 0, 0, 0)
  sc.calArmed = nil
  b.pose, b.side, b.info, b.placed = p, p.side, info, true
  call(a, "SetAnimation", 0)
  call(a, "SetAlpha", b.alpha or 1)
end

-- fit the loaded (or still loading) model from box (how big it is drawn at scale 1)
local function fitFrom(b, box, src, ratio, final)
  local cal = calibrate(b.scene, final)
  if not cal then return false end
  local yaws = swayYaws(b.facing, b.sway, cal.side)
  local p = solve(box, cal, yaws, b.margin)
  p.side = cal.side
  local info = string.format("%s, h %.2f yd%s, scale %.3f, %.0fx%.0f px in %.0fx%.0f, %s camera (%.1f px/yd)", src or "?",
    box.z2 - box.z1, ratio and string.format(" (measured/table %.2f, display scale %.2f)", ratio, displayScale(b.id)) or "",
    p.s, p.u2 - p.u1, p.v2 - p.v1, cal.W, cal.H, cal.how, cal.k)
  -- (a fit from the estimated camera isn't kept if the scene can project: next time may measure)
  if cal.how == "projected" or type(b.scene.Project3DPointTo2D) ~= "function" then FIT_CACHE[b.key] = { p = p, info = info } end
  place(b, p, info)
  return true
end

-- no model for this display in this client: the box empties and the caller shows its own picture
-- (told through onMissing when it was found out while loading; SetDisplay returns false otherwise)
local function missing(b, quiet)
  local id = b.id
  if id then BAD[id] = true end
  b.id, b.placed, b.loading, b.watch, b.measuring = nil, false, nil, nil, nil
  running(b, false)
  call(b.actor, "ClearModel")
  b.clip:Hide()
  if not quiet and b.onMissing then b.onMissing(b, id) end
end

-- A new box on parent. opts: w, h (the model's area: the box less its border), x, y (its centre from
-- parent's centre), margin (px kept clear inside it, 2), facing (PlayerModel-style turn, -0.6),
-- sway (the fit holds for every turn facing +- sway; the caller turns it with SetFacing), onMissing(box, id)
-- (no model for that display, found out while it loaded: show your own picture; SetDisplay returns false
-- when it knows at once). Returns nil and why when this client has no 3D scene.
function M.NewBox(parent, opts)
  opts = opts or {}
  local clip = CreateFrame("Frame", nil, parent)
  clip:SetSize(opts.w or 80, opts.h or 48)
  clip:SetPoint("CENTER", parent, "CENTER", opts.x or 0, opts.y or 0)
  -- WoW draws a model only inside its own frame, and this frame cuts off its children at its edges too
  call(clip, "SetClipsChildren", true)
  call(clip, "EnableMouse", false)
  local okL, lvl = call(parent, "GetFrameLevel")
  lvl = okL and type(lvl) == "number" and lvl or 1
  call(clip, "SetFrameLevel", lvl + 1)
  local sc, a, why = newScene(clip, { keepParentAlpha = true })
  if not sc then clip:Hide(); return nil, why end
  sc:SetSize(opts.w or 80, opts.h or 48)
  sc:SetPoint("CENTER", clip, "CENTER", 0, 0)
  call(sc, "SetFrameLevel", lvl + 2)
  local b = setmetatable({ clip = clip, scene = sc, actor = a, w = opts.w or 80, h = opts.h or 48, margin = opts.margin or 2, facing = opts.facing or -0.6,
    sway = opts.sway or 0, onMissing = opts.onMissing, label = opts.label or "box", alpha = 1 }, Box)
  -- shown again: a model can come back empty after its frame was hidden; set it again unless it's placed
  -- and still there (loaded, with its model file)
  clip:SetScript("OnShow", function()
    if b.id and not b.loading then
      local okI, loaded = call(b.actor, "IsLoaded")
      local okF, file = call(b.actor, "GetModelFileID")
      local gone = (okI and not loaded) or (okF and (not file or file == 0))
      if not b.placed or (gone and not b.watch) then b:SetDisplay(b.id, true) end
    end
  end)
  clip:Hide()
  M.boxes[b] = true
  return b
end

function Box:SetSize(w, h)
  if w == self.w and h == self.h then return end
  self.w, self.h = w, h
  self.clip:SetSize(w, h); self.scene:SetSize(w, h)
  -- a creature already shown is fitted again for the new size
  if self.id and (self.placed or self.loading) then self:SetDisplay(self.id, true) end
end

function Box:SetPoint(...)
  self.clip:ClearAllPoints(); self.clip:SetPoint(...)
end

-- show display id (true), or false when there's nothing to show (no model for it in this client)
function Box:SetDisplay(id, force)
  if not id or id <= 0 then self:Clear(); return false end
  if BAD[id] then self:Clear(); return false end
  if id == self.id and not force and (self.placed or self.loading) then self.clip:Show(); return true end
  local a, sc = self.actor, self.scene
  -- (loading is set first: showing the frame runs its OnShow, which must not start this again)
  self.id, self.placed, self.pose, self.info, self.watch, self.yaw, self.measuring = id, false, nil, nil, nil, nil, nil
  self.loading = { t = 0 }
  self.clip:Show(); sc:Show()
  self.key = fitKey(self)
  call(a, "ClearModel")
  -- hidden until it's placed; measured unturned at scale 1
  call(a, "SetAlpha", 0); call(a, "SetScale", 1); call(a, "SetPosition", 0, 0, 0); call(a, "SetYaw", 0)
  local ok, res = pcall(a.SetModelByCreatureDisplayID, a, id)
  if not ok or res == false then missing(self, true); return false end
  call(a, "SetAlpha", 0); call(a, "SetAnimation", 0)
  running(self, true)
  return true
end

function Box:Clear()
  self.id, self.placed, self.loading, self.watch, self.pose, self.measuring = nil, false, nil, nil, nil, nil
  running(self, false)
  call(self.actor, "ClearModel")
  self.clip:Hide()
end

function Box:Hide() self.clip:Hide() end
function Box:IsShown() return self.clip:IsShown() and self.id ~= nil end

-- the model's transparency (the scene fades with its parents too)
function Box:SetAlpha(v)
  if v == self.alpha then return end
  self.alpha = v
  if self.placed then call(self.actor, "SetAlpha", v) end
end

-- turn it (PlayerModel-style facing): keep it within facing +- sway, which the fit holds for
function Box:SetFacing(f)
  if not self.placed then return end
  local yaw = yawFor(f, self.side)
  if yaw ~= self.yaw then self.yaw = yaw; call(self.actor, "SetYaw", yaw) end
end

-- runs every frame only while a model loads (and, fitted from its size row, until it arrives)
function Box:Step(e)
  e = min(e or 0, 0.1)
  local a = self.actor
  if self.watch then
    -- fitted from its size row before it loaded: when it arrives, measure it once and fit it again
    self.watch = self.watch + e
    if self.measuring then
      -- a frame after it arrived, unturned at scale 1 (as every box is measured): measure it and fit it
      -- again, or put it back as it was fitted from its size row
      self.watch, self.measuring = nil, nil
      local mb = MEASURED[self.id] or measuredBox(a)
      if mb then
        MEASURED[self.id] = mb
        local box, src, ratio = chooseBox(self.id, mb)
        self.key = fitKey(self)
        fitFrom(self, box, src, ratio, true)
      else
        place(self, self.pose, self.info)
      end
      running(self, false)
      return
    end
    local okL, loaded = call(a, "IsLoaded")
    if okL and loaded then
      -- it arrived (it drew nothing until now, so a frame hidden doesn't show): measure it the way every
      -- box measures, unturned at scale 1, a frame from now
      self.measuring, self.placed = true, false
      call(a, "SetAlpha", 0); call(a, "SetScale", 1); call(a, "SetPosition", 0, 0, 0); call(a, "SetYaw", 0)
    elseif self.watch > M.WATCH then
      self.watch = nil; running(self, false)
    end
    return
  end
  local st = self.loading
  if not st then running(self, false); return end
  st.t = st.t + e
  local okL, loaded = call(a, "IsLoaded")
  if okL then loaded = loaded and true or false else loaded = nil end -- nil: the client can't tell us
  if loaded ~= true then
    -- measure the camera while the model loads (the model is hidden and isn't needed for it), so a model
    -- fitted from its size row after GIVEUP gets the measured camera, not the estimate (which in a wide
    -- box could make it about half the size it should be, and keep it so when it arrived)
    calibrate(self.scene, false)
    if st.t < M.CHECK then return end
    if st.recheck == nil or st.t >= st.recheck then
      local okF, file = call(a, "GetModelFileID")
      if okF and (not file or file == 0) then
        if st.retried then return missing(self) end
        -- maybe still on its way: set it again and look once more a little later
        st.retried, st.recheck = true, st.t + M.RECHECK
        pcall(a.SetModelByCreatureDisplayID, a, self.id)
        call(a, "SetAlpha", 0)
        return
      end
      st.recheck = math.huge
    end
    -- (no model file at the first look: wait for the second look, even where the client can't say
    -- whether a model loaded, so a display with no model isn't fitted as an empty box)
    if st.recheck ~= math.huge then return end
    if loaded == false then
      if st.t < M.GIVEUP then return end
      -- still loading (a slow disk, a busy moment): fit it from its size row now; it shows when it arrives
      self.loading = nil
      local box, src = chooseBox(self.id, MEASURED[self.id])
      fitFrom(self, box, src .. ", before it loaded", nil, true)
      self.watch = 0
      return
    end
  end
  local hit = FIT_CACHE[self.key]
  if hit then
    self.loading = nil
    place(self, hit.p, hit.info .. ", reused")
    running(self, false)
    return
  end
  st.lt = (st.lt or 0) + e
  local mb = MEASURED[self.id] or measuredBox(a)
  if not mb and st.lt < M.SETTLE then return end
  if mb then MEASURED[self.id] = mb end
  -- the scene may need a frame or two before it can project points: wait a moment for it
  local box, src, ratio = chooseBox(self.id, mb)
  if not fitFrom(self, box, src, ratio, (st.ct or 0) >= 0.3) then st.ct = (st.ct or 0) + e; return end
  self.loading = nil
  running(self, false)
end

-- for the tests
M.lab = {
  clear = function() for k in pairs(FIT_CACHE) do FIT_CACHE[k] = nil end; for k in pairs(MEASURED) do MEASURED[k] = nil end
    for k in pairs(BAD) do BAD[k] = nil end end,
  yawFor = yawFor, swayYaws = swayYaws,
}

-- /run TapCatForever:ModelFitDebug()  how each box's creature was fitted
function TCF:ModelFitDebug()
  local n = 0
  for b in pairs(M.boxes) do
    if b.id and b.clip:IsShown() then
      n = n + 1
      local state = b.info or (b.loading and string.format("loading (%.1fs)", b.loading.t)) or "-"
      self:Chat(string.format("TapCat model box %s, display %d: %s%s", b.label, b.id, state, b.watch and ", waiting for the model" or ""))
    end
  end
  self:Chat(string.format("TapCat model boxes: %d shown; fitted as drawn %s the display scale (/run TapCatForever:ModelFitDisplayScale(%s) to try the other way).",
    n, M.DRAWN_WITH_DISPLAY_SCALE and "with" or "without", M.DRAWN_WITH_DISPLAY_SCALE and "false" or "true"))
end

-- /run TapCatForever:ModelFitDisplayScale(true)  fit boxes as if creatures are drawn with their display scale
function TCF:ModelFitDisplayScale(on)
  M.DRAWN_WITH_DISPLAY_SCALE = on and true or false
  for k in pairs(FIT_CACHE) do FIT_CACHE[k] = nil end
  for b in pairs(M.boxes) do
    -- fitted again the usual way (its measured box is kept, the camera is measured again if the window
    -- changed size since); a hidden box is fitted again when it is next shown
    if b.id and (b.placed or b.watch) then
      if b.clip:IsShown() then b:SetDisplay(b.id, true)
      else b.placed, b.watch, b.measuring = false, nil, nil; running(b, false) end
    end
  end
  self:Chat("TapCat model boxes now fitted as drawn " .. (M.DRAWN_WITH_DISPLAY_SCALE and "with" or "without") .. " the display scale.")
end

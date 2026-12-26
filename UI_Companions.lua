-- TapCatForever: companion cats on screen and in their window (1.7.4, Companions.lua has the data).
--  * the walker: with Companion Stroll, your cat's companion (a real WoW cat model) walks back and forth
--    close beside your cat, a little bigger than a party cat, on the other side from the party cats
--  * the Companion Cats window: every companion as its real model, bought or chosen from here
local ADDON, TCF = ...
local floor, max, min, random = math.floor, math.max, math.min, math.random

-- PlayerModel facing in radians: 0 looks at you; FACE_RIGHT turns the model to walk toward the
-- right of the screen
TCF.COMPANION_FACE_RIGHT = math.pi / 2
local ANIM_STAND = 0
-- WoW animation ids (AnimationData): a model without one plays its stand instead
TCF.COMPANION_ANIM = { stand = 0, walk = 4, sit = 97, sleep = 100 }
TCF.COMPANION_CURIOUS = 6        -- tapping face level (1-10) that makes it curious: a long fast streak, never a single tap
-- (1.7.6) the companion's size and place. It's drawn in a 3D scene like the Adventure enemies
-- (UI_Adventure.lua's measured fit): the game measures the model, it's scaled to stand VIS tall, its feet
-- go on the scene's middle row, and the scene is far bigger than any cat, so nothing is ever cut off by
-- a box (1.7.5's PlayerModel frame was: WoW reset its camera when the model loaded, and big cats are
-- about 2.7 times as long as they are tall). Without the 3D scene API it falls back to a PlayerModel.
local VIS = 52                               -- how tall it stands: a little bigger than a party cat (40)
local SPAN = 32                              -- how far it walks back and forth: never far from your cat
-- your cat's drawing stands FEET above the bottom of its frame and is INSET from each side (the
-- 120-pixel cat); the companion's feet go level with your cat's, its nose GAP from your cat's side
local FEET, INSET, GAP = 11, 18, 4
local MINI_INSET = 6                         -- a party cat's drawing inside its 40-pixel frame
local SCENE_W, SCENE_H = VIS * 9, VIS * 5    -- the scene, centred on the ground under the companion
local MAX_LEN = VIS * 3.2                    -- a very long model is drawn smaller to stay this long at most
local HALF_GUESS = VIS * 1.35                -- half its side-on length until the model is measured
-- (1.7.15) the game's model frame (the walker today): seen this far back the cat looks shorter, so it
-- walks closer to your cat (VIS * 1.35 left a gap in game)
local CLASSIC_HALF = VIS * 1.05
-- the PlayerModel fallback: ROOM times taller than the cat, the camera ROOM times further back (set
-- again once the model has loaded), wide enough for a long cat side-on. (1.7.14) 7 (1.7.12: 3.5, before: 1.6):
-- glowing companions' effects reach far above them and were cut off at the top with a big cat; tried in
-- game. At this distance the model sits a little high, so NUDGE lowers it to stand level with your cat.
local ROOM = 7
local NUDGE = -10
local MODEL_H = floor(VIS * ROOM + 0.5)
local MODEL_W = floor(VIS * 8 + 0.5)
local BASE_Y = FEET - (MODEL_H - VIS) / 2 + NUDGE   -- the model frame's bottom: the cat in it stands at FEET
-- (1.7.13) try another room around the walking companion without a reload:
--   /run TapCatForever:CompanionRoom(7)          height and camera distance (7 by default)
--   /run TapCatForever:CompanionRoom(2, 5, -4)   also the width (times its height) and a nudge up or down
function TCF:CompanionRoom(room, width, nudge)
  room = tonumber(room) or ROOM
  local w = TCF.companionWalker
  local m = w and w.model
  if not m then self:Chat("No walking companion right now."); return end
  MODEL_H = floor(VIS * room + 0.5)
  MODEL_W = floor(VIS * (tonumber(width) or 8) + 0.5)
  BASE_Y = FEET - (MODEL_H - VIS) / 2 + (tonumber(nudge) or NUDGE)
  -- (1.7.17) every model frame the walker keeps (TCF.CompanionWalkerReload: set again, a new starting camera)
  for _, f in ipairs(w.models or { m }) do
    f:SetSize(MODEL_W, MODEL_H)
    f.camScale = room
    pcall(f.SetCamDistanceScale, f, room)
  end
  if w.comp and TCF.CompanionWalkerReload then TCF.CompanionWalkerReload() end
  self:Chat(string.format("Companion room %.2f, width %.1f, nudge %d.", room, tonumber(width) or 8, tonumber(nudge) or NUDGE))
end
TCF.COMPANION_SPAN, TCF.COMPANION_VIS, TCF.COMPANION_ROOM, TCF.COMPANION_NUDGE = SPAN, VIS, ROOM, NUDGE
TCF.COMPANION_GEOM = { feet = FEET, inset = INSET, gap = GAP, miniInset = MINI_INSET, sceneW = SCENE_W, sceneH = SCENE_H,
  maxLen = MAX_LEN, modelW = MODEL_W, modelH = MODEL_H, baseY = BASE_Y }
local SPEED = 13                             -- pixels a second
local CHECK_AFTER = 0.6                      -- seconds before asking whether the model loaded

-- the camera this addon wants on a companion's model frame (the game resets it when a model loads)
local function applyCam(m)
  pcall(m.SetPortraitZoom, m, 0)
  pcall(m.SetCamDistanceScale, m, m.camScale or 1)
  pcall(m.SetFacing, m, m.camFacing or 0)
end
TCF.CompanionApplyCam = applyCam

-- show a companion's model in a PlayerModel frame; remembers it so it can be checked and set again
local function setModel(m, c, facing, anim)
  if m.settingModel then return end      -- Show() below can run the frame's OnShow, which sets it again
  m.comp = c
  if m.ClearModel then pcall(m.ClearModel, m) end
  if not c then m:Hide(); return end
  -- (1.7.6) the game resets the camera when the model finishes loading: set it again then. (1.7.16) Hooked
  -- BEFORE asking for the model: a model already in memory (a later login) finishes loading at once, and
  -- the camera was left at the game's default, so the companion stood in a different spot each login.
  m.camFacing = facing or 0
  if not m.camHooked and m.SetScript then
    m.camHooked = true
    -- (1.7.17) onCamSet: the walker notes where the camera stands once it's set (the drift check)
    pcall(m.SetScript, m, "OnModelLoaded", function(self) applyCam(self); if self.onCamSet then self.onCamSet(self) end end)
  end
  m.settingModel = true
  m:Show()
  m.settingModel = nil
  -- (1.9.2) its pose and turn before the model is asked for: a model in memory loads inside
  -- SetDisplayInfo, and the game fits its camera to the pose the model is in as it loads
  pcall(m.SetFacing, m, m.camFacing)
  pcall(m.SetAnimation, m, anim or ANIM_STAND)
  pcall(m.SetDisplayInfo, m, c.display)
  applyCam(m)
  pcall(m.SetAnimation, m, anim or ANIM_STAND)
  applyCam(m)
  m.check, m.retried = CHECK_AFTER, nil
end
TCF.CompanionSetModel = setModel

-- 0.6 s after showing it: a model the game can't load is remembered and hidden (true: it was missing)
local function checkModel(m, e)
  if not m.check then return false end
  m.check = m.check - e
  if m.check > 0 then return false end
  m.check = nil
  if not m.GetModelFileID or not m.comp then return false end
  local ok, file = pcall(m.GetModelFileID, m)
  if ok and not file and not m.retried then
    -- maybe still loading: set it again and look once more a little later
    m.retried = true
    pcall(m.SetDisplayInfo, m, m.comp.display)
    pcall(m.SetCamDistanceScale, m, m.camScale or 1)
    m.check = 2
    return false
  end
  if ok and not file then
    TCF:CompanionModelMissing(m.comp.key)
    m:Hide()
    return true
  end
  return false
end
TCF.CompanionCheckModel = checkModel

---------------------------------------------------------------- previews (window cells, panel slot)
-- (1.7.6) A companion shown in a box: measured by the game and scaled so its whole body fits inside the
-- box whatever way it turns, centred, turned three-quarters toward you with a gentle sway (1.7.4's
-- PlayerModel framing let big cats hang out of the box and swung them round to look away). Without the
-- 3D scene API it falls back to a PlayerModel with a small sway.
local PREVIEW_TURN, PREVIEW_SWAY = 0.55, 0.22
TCF.COMPANION_PREVIEW = { turn = 0.55, sway = 0.22, room = 1.15 }   -- the three-quarter turn and the sway, in radians
local PREVIEW_FILL_H, PREVIEW_FILL_W = 0.82, 0.92

local function previewFit(p, e)
  local st, a, sc = p.fit, p.actor, p.scene
  local M = TCF.UI and TCF.UI.ModelFit
  local call = M.call
  e = min(e, 0.1)
  st.t = st.t + e
  local okL, loaded = call(a, "IsLoaded")
  if okL then loaded = loaded and true or false else loaded = nil end
  if loaded == nil then
    if st.t < 0.6 then return end
    if not st.checked then
      st.checked = true
      local okF, file = call(a, "GetModelFileID")
      if okF and (not file or file == 0) then p.fit = nil; return "missing" end
    end
  elseif not loaded then
    if st.t > 6 then
      local okF, file = call(a, "GetModelFileID")
      if okF and (not file or file == 0) then p.fit = nil; return "missing" end
      st.t = 0
    end
    return
  end
  st.lt = (st.lt or 0) + e
  local mb = M.measuredBox(a)
  if not mb and st.lt < 0.5 then return end
  local cal = M.calibrate(sc, (st.ct or 0) >= 0.3)
  if not cal then st.ct = (st.ct or 0) + e; return end
  local box = M.chooseBox(p.comp.display, mb)
  local h = max(0.05, box.z2 - box.z1)
  -- across the screen over the turns it makes (three-quarters, plus or minus the sway): the camera looks
  -- along +X with Z up, so a corner (x, y) turned by yaw lands at x sin(yaw) + y cos(yaw) across the screen
  local side = cal.side or -1
  local lo, hi, deep = math.huge, -math.huge, 0
  for k = 0, 4 do
    local yaw = math.pi - (PREVIEW_TURN - PREVIEW_SWAY + PREVIEW_SWAY * k / 2) * side
    local sn, cs = math.sin(yaw), math.cos(yaw)
    for _, x in ipairs({ box.x1, box.x2 }) do
      for _, y in ipairs({ box.y1, box.y2 }) do
        local across = x * sn + y * cs
        lo, hi = min(lo, across), max(hi, across)
        deep = max(deep, math.abs(x * cs - y * sn))
      end
    end
  end
  local wide = max(0.05, hi - lo)
  local D = M.FIT.CAM_DIST
  local s = min(cal.H * PREVIEW_FILL_H / (h * cal.k), cal.W * PREVIEW_FILL_W / (wide * cal.k))
  -- its nearest point is a little closer to the camera and looks a little bigger
  s = s * max(0.5, (D - deep * s) / D)
  call(a, "SetScale", s); call(a, "SetPosition", 0, 0, 0)
  -- the camera level with its middle and centred on the span it sways over (screen-right is side * Y)
  local midAcross = (lo + hi) / 2 * s
  call(sc, "SetCameraPosition", -D, midAcross, (box.z1 + box.z2) / 2 * s - (cal.H / 2 - cal.v0) / cal.k)
  call(sc, "SetCameraOrientationByYawPitchRoll", 0, 0, 0)
  sc.calArmed = nil
  p.cal, p.fit = cal, nil
  call(a, "SetAnimation", ANIM_STAND)
  call(a, "SetAlpha", 1)
end

-- a preview box (w x h) on parent: p:SetComp(c) shows companion c (nil: none); onMissing(c) is told
-- when the game has no model for it
function TCF.CompanionPreview(parent, w, h, onMissing)
  local p = CreateFrame("Frame", nil, parent)
  p:SetSize(w, h)
  p.spin = random() * 6
  -- (1.7.11) the game's own model frame: it sizes every cat to the box itself. The 3D scene fit (1.7.6)
  -- got WoW: Forever's model scales wrong in the game (small cats huge, sabers tiny, off centre).
  local M = TCF.UI and TCF.UI.ModelFit
  local sc, a = nil, nil
  if M and TCF.COMPANION_PREVIEW_SCENE then sc, a = M.newScene(p) end
  if sc then
    sc:SetSize(w, h); sc:SetAllPoints(p)
    M.call(sc, "SetIgnoreParentAlpha", false); sc.ownAlpha = nil
    p.scene, p.actor, p.mode = sc, a, "scene"
  else
    p.mode = "classic"
    p.model = CreateFrame("PlayerModel", nil, p)
    p.model:SetAllPoints(p)
    p.model.camScale = TCF.COMPANION_PREVIEW.room   -- a little room round it (set again once the model loads)
  end
  local function missing()
    local c = p.comp
    if c and onMissing then onMissing(c) end
  end
  function p:SetComp(c)
    if c == self.comp and self.loadedComp == c then return end
    self.comp, self.loadedComp = c, c
    if not c then
      if self.mode == "scene" then M.call(self.actor, "ClearModel"); self.fit = nil
      else self.model.comp = nil; pcall(self.model.ClearModel, self.model) end
      return
    end
    if self.mode == "classic" then setModel(self.model, c, PREVIEW_TURN); return end
    local call = M.call
    call(a, "ClearModel")
    call(a, "SetAlpha", 0); call(a, "SetScale", 1); call(a, "SetPosition", 0, 0, 0); call(a, "SetYaw", 0)
    local ok, res = pcall(a.SetModelByCreatureDisplayID, a, c.display)
    if not ok or res == false then missing(); return end
    call(a, "SetAlpha", 0); call(a, "SetAnimation", ANIM_STAND); call(a, "SetYaw", 0)
    self.fit = { t = 0 }
  end
  -- shown again: a hidden model can come back empty, so set it again
  p:SetScript("OnShow", function(self) local c = self.comp; self.loadedComp = nil; self.comp = nil; if c then self:SetComp(c) end end)
  p:SetScript("OnUpdate", function(self, e)
    if not self.comp then return end
    self.spin = self.spin + e * 0.6
    local sway = math.sin(self.spin) * PREVIEW_SWAY
    if self.mode == "scene" then
      if self.fit then
        if previewFit(self, e) == "missing" then missing() end
        return
      end
      local side = self.cal and self.cal.side or -1
      M.call(self.actor, "SetYaw", math.pi - (PREVIEW_TURN + sway) * side)
    else
      if checkModel(self.model, e) then missing(); return end
      self.model.camFacing = PREVIEW_TURN + sway
      pcall(self.model.SetFacing, self.model, self.model.camFacing)
    end
  end)
  return p
end

---------------------------------------------------------------- the walker
local walker
local MF = function() return TCF.UI and TCF.UI.ModelFit end
local FIT_CHECK, FIT_SETTLE, FIT_GIVEUP = 0.6, 0.5, 6

-- how far out the companion's middle is from the edge it walks beside: its nose GAP from that edge
local function outward()
  return walker.right and walker.x or (SPAN - walker.x)
end
local function centreOffset()
  return GAP + (walker.halfLen or HALF_GUESS) + outward()
end

-- put the drawing where the companion is now (lift: a hop)
local function placeBody(lift)
  local d, y = centreOffset(), FEET + (lift or 0)
  local corner = walker.right and "BOTTOMLEFT" or "BOTTOMRIGHT"
  local dx = walker.right and d or -d
  if walker.mode == "scene" then
    walker.scene:ClearAllPoints()
    walker.scene:SetPoint("CENTER", walker, corner, dx, y)
  elseif walker.model then
    -- (1.7.17) the walker's model frames all stand in the same spot (a fresh one takes over without a jump)
    for _, m in ipairs(walker.models) do
      m:ClearAllPoints()
      m:SetPoint("BOTTOM", walker, corner, dx, BASE_Y + (lift or 0))
    end
  end
  -- (1.7.17) its name tag, happy glow and nap bed sit at its feet (UI_CompanionTreats.lua)
  if TCF.CompanionDecorate then TCF:CompanionDecorate(walker, corner, dx, y) end
end

local function placeWalker()
  local cat = TCF.cat
  if not walker or not cat or not cat.frame then return end
  -- the opposite side from the party cats (Settings: Party cats side, right unless set to left; where
  -- the row really is when it's showing), unless that side is off the screen: then the other side
  -- (just past the party cats really shown, if they're there)
  local row = TCF.PartyRowFrame and TCF.PartyRowFrame()
  local rowShown = row and row:IsShown()
  local ui = TCF.db and TCF.db.ui
  local partyLeft
  if rowShown then partyLeft = row.left and true or false else partyLeft = ui and ui.partySide == "left" or false end
  local right = partyLeft
  local hud = TCF.hud
  local l, r = hud and hud.GetLeft and hud:GetLeft(), hud and hud.GetRight and hud:GetRight()
  local sw = UIParent and UIParent.GetWidth and UIParent:GetWidth()
  local hs = hud and hud.GetEffectiveScale and hud:GetEffectiveScale()
  local us = UIParent and UIParent.GetEffectiveScale and UIParent:GetEffectiveScale()
  local function beyondOn(sideRight)
    if rowShown and (row.left and true or false) == (not sideRight) then return row.usedW or row:GetWidth() or 0 end
    return 0
  end
  -- the edge it walks beside, out from your cat's frame: your cat's drawing, or the last party cat's
  -- (1.9.1) or past a wide cape or a long axe your cat wears on that side (Cat:Reach: how far its drawing
  -- reaches past its frame, less than 0 inside it). Its whiskers' tips reach a pixel past INSET: the
  -- companion's nose may touch them, as it always did.
  local _, rL, rR = cat:Reach(false, true)
  local function edgeOn(sideRight)
    local b = beyondOn(sideRight)
    return b > 0 and (b - MINI_INSET) or math.max(-INSET, math.ceil(sideRight and rR or rL) - 1)
  end
  -- the room a side needs, from your cat's frame out to the far end of the companion
  local function needOn(sideRight)
    return edgeOn(sideRight) + GAP + 2 * (walker.halfLen or HALF_GUESS) + SPAN
  end
  if type(l) == "number" and type(r) == "number" and type(sw) == "number" and type(hs) == "number" and type(us) == "number" and us > 0 then
    local k = hs / us
    local roomL, roomR = l * k, sw - r * k
    local function fits(sideRight) return (sideRight and roomR or roomL) >= needOn(sideRight) * k end
    if not fits(right) and fits(not right) then right = not right end
  end
  local beyond = beyondOn(right)
  local edge = edgeOn(right)
  if walker.right == right and walker.beyond == beyond and walker.edge == edge and walker.placed then return end
  walker.beyond = beyond
  walker.right, walker.placed = right, true
  walker.edge = edge
  walker:ClearAllPoints()
  if right then walker:SetPoint("BOTTOMLEFT", cat.frame, "BOTTOMRIGHT", edge, 0)
  else walker:SetPoint("BOTTOMRIGHT", cat.frame, "BOTTOMLEFT", -edge, 0) end
  placeBody(walker.lift)
end

local function face(dir)
  walker.faceDir = dir
  if walker.mode == "scene" and walker.fit then return end   -- measured unturned: turned once it's placed
  if walker.mode == "scene" then
    -- the scene's camera looks at the model's front; a quarter turn shows its side, toward screen-right
    -- or screen-left (cal.side: which way screen-right is in the scene)
    local side = walker.cal and walker.cal.side or -1
    pcall(walker.actor.SetYaw, walker.actor, math.pi - dir * (math.pi / 2) * side)
  elseif walker.model then
    local f = dir * TCF.COMPANION_FACE_RIGHT
    for _, m in ipairs(walker.models) do
      -- (1.9.2) a frame whose model is still loading stays facing you: it turns once loaded
      if m.held then m.wantFacing = f
      else
        m.camFacing = f              -- kept when the model reloads
        pcall(m.SetFacing, m, f)
      end
    end
  end
end
local function anim(id)
  if walker.anim == id then return end
  walker.anim = id
  if walker.mode == "scene" and walker.fit then return end   -- measured standing: its pose once it's placed
  if walker.mode == "scene" then pcall(walker.actor.SetAnimation, walker.actor, id)
  elseif walker.model then
    -- (1.9.2) a frame whose model is still loading stays standing: it takes the pose once loaded
    for _, m in ipairs(walker.models) do if m:IsShown() and not m.held then pcall(m.SetAnimation, m, id) end end
  end
end

-- the end of its walk next to your cat, and which way your cat is from the companion
local function catEnd() return walker.right and 0 or SPAN end
local function towardCat() return walker.right and -1 or 1 end

-- resting: stand, sit or (now and then, for longer) lie down for a nap
local function startIdle()
  walker.walking = false
  local r = random()
  -- (1.7.17) Companion Treats: a well-loved companion knows tricks, and a bed makes naps likelier
  local trick, hold
  if TCF.CompanionIdlePick then trick, hold = TCF:CompanionIdlePick(walker.comp, r) end
  if trick then
    walker.wait = hold or 2; anim(trick)
  elseif r < 0.18 then
    walker.wait = 8 + random() * 8; anim(TCF.COMPANION_ANIM.sleep)
  elseif r < 0.55 then
    walker.wait = 4 + random() * 6; anim(TCF.COMPANION_ANIM.sit)
  else
    walker.wait = 2 + random() * 4; anim(TCF.COMPANION_ANIM.stand)
  end
  face(towardCat() * 0.35)          -- a little turn toward your cat while it rests
end

local function startWalk(target)
  local span = SPAN
  if not target then
    target = random() * span
    if math.abs(target - walker.x) < 10 then target = (walker.x < span / 2) and span or 0 end
  end
  walker.target = target
  walker.walking = true
  anim(TCF.COMPANION_ANIM.walk)
  face(target > walker.x and 1 or -1)
end

-- what your cat is doing: being petted (Purr.lua), or a long fast tapping streak (the tapping faces,
-- Core.lua). Single taps and short bursts never reach it.
local function mood()
  local now = GetTime and GetTime() or 0
  local pet = TCF.PurrFaceLevel and TCF:PurrFaceLevel() or 0
  if pet > 0 then return "pet", pet end
  local tap = TCF.TapFaceLevel and TCF:TapFaceLevel(now) or 0
  if tap >= TCF.COMPANION_CURIOUS then return "curious", tap end
  return "calm", 0
end

local function hop(self, e, height)
  self.hopT = (self.hopT or 0) + e
  return math.abs(math.sin(self.hopT * 9)) * height
end

-- go to a spot, then sit there watching your cat (petting: right beside it; curious: a few steps closer)
local function goSitWatch(self, spot, sway, e)
  if self.walking and math.abs(self.target - spot) > 1 then self.walking = false end
  if not self.walking and math.abs(self.x - spot) > 1 then startWalk(spot); return end
  if not self.walking then
    anim(TCF.COMPANION_ANIM.sit)
    self.lookT = (self.lookT or 0) + e
    -- its eyes on your cat; curious: a little head-turn now and then
    face(towardCat() * (0.85 + (sway and math.sin(self.lookT * 1.3) * 0.25 or 0)))
    self.wait = 1.5 + random() * 2     -- when the mood passes, it rests a moment before wandering
  end
end

---------------------------------------------------------------- (1.7.17) the walker's model, kept fresh
-- In game the companion slowly grew and sank over half an hour or so, whatever its pose, and a reload
-- put it right. Its camera isn't set over and over any more (1.7.16 did it every second). Once a
-- model has loaded and its camera is set, what the game reports about that camera is written down;
-- every few seconds it's read again, and if anything has moved the companion is moved to a fresh model
-- frame, as a reload would: the walker keeps two, and the new one is set up unseen over the old
-- one, shown once its model has loaded, then the old one fades out under it. Every 5 minutes it gets a
-- fresh frame anyway, while it isn't walking. /tcf compcam prints the numbers.
local DRIFT_EVERY = 3        -- seconds between camera checks
local LOAD_SETTLE = 0.5      -- the camera is noted this long after the model loaded (the game may report the
                             -- camera it just set only once it has drawn it)
local DRIFT_SETTLE = 2       -- no word from the game that the model loaded: the camera is noted this long after
local SWAP_WAIT = 1.5        -- no word that a fresh frame's model loaded: shown after this long, if it has its model
local SWAP_GIVEUP = 10       -- its model still not there: the change is called off, the old frame stays
local SWAP_OVERLAP = 0.15    -- the old frame fades out under the fresh one over this long
local DRIFT_HOLD = 20        -- a camera that moved while the companion walks waits (this long at most) for it to stop
local FRESH_EVERY = 300      -- a fresh frame every 5 minutes, while it isn't walking
local EARLY = 30             -- a reading that moves this soon after it was noted, twice, moves by itself: not watched
local TOL_ABS, TOL_REL = 0.005, 0.01
local CAM_READS = { "GetCameraPosition", "GetCameraTarget", "GetCameraDistance", "GetCamDistanceScale", "GetPortraitZoom",
  "GetModelScale", "GetPosition", "GetWidth", "GetHeight", "GetEffectiveScale" }
TCF.COMPANION_FRESH = { every = DRIFT_EVERY, loadSettle = LOAD_SETTLE, settle = DRIFT_SETTLE, wait = SWAP_WAIT,
  giveUp = SWAP_GIVEUP, overlap = SWAP_OVERLAP, hold = DRIFT_HOLD, fresh = FRESH_EVERY, early = EARLY, tolAbs = TOL_ABS, tolRel = TOL_REL, reads = CAM_READS }

-- what the game says about a model frame's camera, size and place: name -> number (each call guarded,
-- a method this client doesn't have is skipped)
local function camReadings(m)
  local out = {}
  if not m then return out end
  local function keep(name, ok, ...)
    if not ok then return end
    local n = select("#", ...)
    for i = 1, n do
      local v = select(i, ...)
      if type(v) == "number" and v == v and v ~= math.huge and v ~= -math.huge then
        out[n > 1 and (name .. "." .. i) or name] = v
      end
    end
  end
  for _, name in ipairs(CAM_READS) do
    local okF, fn = pcall(function() return m[name] end)
    if okF and type(fn) == "function" then keep(name, pcall(fn, m)) end
  end
  return out
end
TCF.CompanionCamReadings = camReadings

-- the readings that moved past the tolerance (nil: none), skipping ones known to move by themselves
local function driftOf(base, now)
  local moved
  for k, b in pairs(base) do
    local v = now[k]
    if v and not (walker.noisy and walker.noisy[k]) and math.abs(v - b) > TOL_ABS + TOL_REL * math.abs(b) then
      moved = moved or {}
      moved[#moved + 1] = k
    end
  end
  if moved then table.sort(moved) end
  return moved
end

local function setBase(snap)
  walker.base, walker.baseAge, walker.driftT, walker.baseWait = snap, 0, DRIFT_EVERY, nil
  walker.driftHeld, walker.driftSeen = nil, nil
end

---------------------------------------------------------------- (1.9.2) the camera it was fitted with
-- When a model finishes loading, the game fits the frame's camera to it as things are at that moment:
-- the frame's size on screen (its effective scale, the screen's size) and the model's pose and turn. A
-- camera fitted to something that has changed since stays wrong until the frame is given its model
-- again (Blizzard's own model frames refresh their camera on UI_SCALE_CHANGED and DISPLAY_SIZE_CHANGED).
-- At login both changed after the walker's model had loaded:
--  * the walker asks for its model at PLAYER_LOGIN. Nothing is in memory yet, so it loads during the
--    loading screen, and the screen's size and the UI scale can still change after that (the UI scale
--    from the saved settings, as the world comes up). The drift check (above) compares with readings noted
--    half a second after the load counted in frames, and no frames are drawn in a loading screen, so
--    its first readings were taken already at the new scale: nothing ever looked moved, and the camera
--    fitted for the old scale stayed, the companion standing lower than your cat until a reload (at a
--    reload the model is in memory and loads at once, with the scale already set).
--  * startIdle, right after the model is asked for, sits it down, curls it up or turns it toward your
--    cat. A loaded model takes that at once (a reload), but at login the load came after it, and a
--    camera fitted to a sitting cat (a smaller box, a lower middle) is closer and aimed lower.
-- So what the frame looked like on screen when its model loaded is noted (fitAt); if it differs now,
-- and has stopped changing (a Cat size wheel turn), the companion moves to a fresh frame, as a reload
-- would. A walker frame stays standing and facing you until its model has loaded (held), and takes the
-- companion's pose and turn only then. A model the game loads again unasked (a loading screen into an
-- instance) was fitted to whatever the companion was doing: a fresh frame too.
local RELOAD_GAP = 5         -- a second load word this soon after the last one is the same load, not a new one
local RELOAD_EVERY = 30      -- a fresh frame for a model the game loaded again by itself at most this often
local STALE_SETTLE = 0.3     -- a changed size must rest this long (frame time) before the fresh frame
local STALE_EVERY = 0.1      -- how often (frame time) its size on screen is compared with its fit
local FIT_KEYS = { "scale", "w", "h", "screenW", "screenH", "pixelsW", "pixelsH" }
TCF.COMPANION_STALE = { gap = RELOAD_GAP, reloadEvery = RELOAD_EVERY, settle = STALE_SETTLE, every = STALE_EVERY, keys = FIT_KEYS }

-- a number a guarded call gave (nil: none, or not a number)
local function num(ok, v)
  if ok and type(v) == "number" and v == v and v ~= math.huge and v ~= -math.huge then return v end
end
local function read(obj, fn)
  local f = obj and obj[fn]
  if type(f) ~= "function" then return nil end
  return num(pcall(f, obj))
end

-- the frame's size on screen: its effective scale and size, the screen's size (UI units and pixels).
-- Filled into out (a new table if none): read every few frames, so nothing new is made each time
local function fitReadings(m, out)
  out = out or {}
  out.scale, out.w, out.h = read(m, "GetEffectiveScale"), read(m, "GetWidth"), read(m, "GetHeight")
  out.screenW, out.screenH = read(UIParent, "GetWidth"), read(UIParent, "GetHeight")
  out.pixelsW, out.pixelsH = nil, nil
  if type(GetPhysicalScreenSize) == "function" then
    local ok, pw, ph = pcall(GetPhysicalScreenSize)
    if ok then out.pixelsW, out.pixelsH = num(true, pw), num(true, ph) end
  end
  return out
end
TCF.CompanionFitReadings = fitReadings

local function near(a, b) return math.abs(a - b) <= TOL_ABS + TOL_REL * math.abs(b) end

-- what changed since its camera was fitted (nil: nothing); the readings now are left in nowR
local nowR = {}
local function staleOf(m)
  local at = m.fitAt
  if not at then return nil end
  fitReadings(m, nowR)
  local moved
  for _, k in ipairs(FIT_KEYS) do
    local b, v = at[k], nowR[k]
    if b and v and not near(v, b) then moved = (moved and (moved .. ", ") or "") .. k end
  end
  return moved
end

-- the readings now are the same as the ones kept in t (copy: and t takes the readings now)
local function sameAs(t, copy)
  local same = true
  for _, k in ipairs(FIT_KEYS) do
    local a, b = t[k], nowR[k]
    if a ~= b and not (a and b and math.abs(a - b) <= 1e-6) then same = false end
    if copy then t[k] = b end
  end
  return same
end

-- the companion's pose and turn on a frame whose model has loaded
local function release(m)
  m.held, m.heldT = nil, nil
  m.camFacing = m.wantFacing or m.camFacing or 0
  m.wantFacing = nil
  pcall(m.SetFacing, m, m.camFacing)
  if m:IsShown() then pcall(m.SetAnimation, m, walker.anim or ANIM_STAND) end
  m.fitAt = m.fitAt or fitReadings(m)     -- (no word that it loaded: as it is now)
end

-- a model frame's camera has just been set after its model loaded (OnModelLoaded): the first time
-- after the addon set its model, that's where it should stay. It's read a moment later, once drawn.
-- (A load that comes late, after the camera was noted without it, notes it again.)
local function camSet(m)
  if not walker then return end
  local asked = m.held or m.wantBase
  m.fitAt = fitReadings(m)               -- (1.9.2) what its camera was fitted to
  if m.held then release(m) end
  local now = GetTime and GetTime() or 0
  local last = m.loadedAt
  m.loadedAt = now
  if not m.wantBase then
    -- (1.9.2) loaded again without being asked: its camera was fitted to whatever it was doing then
    if not asked and walker.model == m and m.comp and m:IsShown() and (not last or now - last > RELOAD_GAP or now < last) then
      walker.reloaded = true
    end
    return
  end
  m.wantBase = nil
  local sw = walker.swap
  if sw and sw.m == m then sw.loaded = true
  elseif walker.model == m then walker.base, walker.baseWait = nil, LOAD_SETTLE end
end

local function newModel()
  local m = CreateFrame("PlayerModel", nil, walker)
  m:SetSize(MODEL_W, MODEL_H)
  m.camScale = walker.model and walker.model.camScale or ROOM
  m.onCamSet = camSet
  walker.models[#walker.models + 1] = m
  return m
end

-- set a walker model frame's companion; its camera is noted once its model has loaded. (1.9.2) It is
-- asked for standing and facing you, and takes the companion's pose and turn facing once loaded (at
-- once when the model was in memory and loaded inside SetDisplayInfo).
local function walkerSetModel(m, c, facing)
  m.wantBase = true
  m.held, m.heldT, m.wantFacing, m.fitAt, m.staleDone = true, 0, facing or 0, nil, nil
  m.camFacing = 0
  setModel(m, c, 0, ANIM_STAND)
  if not m.held then release(m) end      -- loaded already: setModel stood it up again after the load
end

-- stop a change to a fresh frame half way: only the current frame stays
local function cancelSwap()
  local cur = walker.model
  for _, m in ipairs(walker.models) do
    if m ~= cur and m:IsShown() then m:Hide(); m.comp = nil; pcall(m.ClearModel, m); pcall(m.SetAlpha, m, 1) end
  end
  if cur then pcall(cur.SetAlpha, cur, 1) end
  walker.swap = nil
end

-- the current frame shows companion c from the start (a new companion, or shown again)
local function walkerFresh(c)
  cancelSwap()
  walker.base, walker.baseWait, walker.freshT = nil, DRIFT_SETTLE, 0
  walkerSetModel(walker.model, c, walker.model.wantFacing or walker.model.camFacing)
end

-- move the companion to a fresh model frame (what a reload does), unseen until its model has loaded
local function refreshModel(why, drifted)
  local w, old = walker, walker.model
  if w.swap or not w.comp or not old or not old:IsShown() then return false end
  if drifted then old.drifts = (old.drifts or 0) + 1 end
  -- the other frame, unless it has drifted twice itself: then a new one
  local m
  for _, f in ipairs(w.models) do if f ~= old and (f.drifts or 0) < 2 then m = f; break end end
  if not m then m = newModel() end
  m:SetSize(MODEL_W, MODEL_H)
  m.camScale = old.camScale
  pcall(m.SetAlpha, m, 0)
  local lvl = w.GetFrameLevel and w:GetFrameLevel() or 1
  pcall(old.SetFrameLevel, old, lvl + 1); pcall(m.SetFrameLevel, m, lvl + 2)
  w.swap = { m = m, old = old, t = 0, oldBase = w.base, oldAge = w.baseAge }
  w.base, w.baseWait = nil, nil
  w.refreshes = (w.refreshes or 0) + 1
  if drifted then w.driftRefreshes = (w.driftRefreshes or 0) + 1 end
  w.lastWhy, w.freshT = why, 0
  placeBody(w.lift)      -- in its spot before its model is asked for (a model in memory loads at once)
  walkerSetModel(m, w.comp, old.wantFacing or old.camFacing)
  m.check = nil          -- this companion's model loaded already: no missing-model check on the fresh frame
  return true
end
TCF.CompanionRefreshModel = function(why) return walker and walker.mode == "classic" and refreshModel(why or "asked") end

-- every frame (the PlayerModel walker): finish a change to a fresh frame, check the camera now and then
local function keepFresh(e)
  local w = walker
  local sw = w.swap
  if sw then
    sw.t = sw.t + e
    local m = sw.m
    if not sw.shown then
      local ready = sw.loaded
      if not ready and sw.t >= SWAP_WAIT then
        -- no word from the game: shown if the frame has its model by now (one still loading, say just
        -- after a loading screen, would be an empty frame: then the old one stays a while longer)
        local file = true
        if m.GetModelFileID then
          local ok, id = pcall(m.GetModelFileID, m)
          if ok then file = id end
        end
        ready = file ~= nil
      end
      if ready then
        -- its model is in and its camera set: drawn over the old one, which fades out under it
        if m.held then release(m) end      -- (no word that it loaded: its pose and turn now)
        sw.shown, sw.t = true, 0
        pcall(m.SetAlpha, m, 1)
        w.model = m
        w.base, w.baseWait = nil, sw.loaded and LOAD_SETTLE or DRIFT_SETTLE
      elseif sw.t >= SWAP_GIVEUP then
        -- its model never came: the change is called off and the old frame stays (tried again later)
        cancelSwap()
        w.base, w.baseWait, w.driftSeen, w.driftHeld = sw.oldBase, DRIFT_SETTLE, nil, nil
        if sw.oldBase then w.baseAge, w.driftT = sw.oldAge or EARLY, DRIFT_EVERY end
      end
    else
      local old, a = sw.old, 1 - sw.t / SWAP_OVERLAP
      if a > 0 then pcall(old.SetAlpha, old, a)
      else
        old:Hide(); old.comp = nil; pcall(old.ClearModel, old); pcall(old.SetAlpha, old, 1)
        w.swap = nil
      end
    end
    return
  end
  local m = w.model
  if not m or not m:IsShown() then return end
  if m.held then
    -- (1.9.2) no word from the game that its model loaded: its pose and turn after a while anyway
    m.heldT = (m.heldT or 0) + min(e, 0.1)
    if m.heldT >= SWAP_GIVEUP then release(m) end
  end
  if w.reloaded then
    -- (1.9.2) the game loaded its model again by itself: a fresh frame, asked for standing (as a reload
    -- does). Not again and again, should the game ever send that word for something else.
    w.reloaded = nil
    local now = GetTime and GetTime() or 0
    if not w.reloadAt or now - w.reloadAt >= RELOAD_EVERY or now < w.reloadAt then
      w.reloadAt = now
      if refreshModel("its model loaded again") then return end
    end
  end
  if not m.held then
    -- (1.9.2) its size on screen changed since its camera was fitted (the UI scale set after a login's
    -- loading screen, the screen's size, Cat size): a fresh frame once it has stopped changing. Compared
    -- every STALE_EVERY of frame time (a long frame, such as a loading screen's, counts as one step).
    w.staleEvery = (w.staleEvery or 0) + min(e, STALE_EVERY)
    if w.staleEvery >= STALE_EVERY then
      local dt = w.staleEvery
      w.staleEvery = 0
      local moved = staleOf(m)
      w.staleLast = w.staleLast or {}
      if not sameAs(w.staleLast, true) then w.staleT = 0 end     -- still changing: it waits for it to rest
      if moved and m.staleDone and sameAs(m.staleDone) then
        -- a fresh frame for this very size, and its fit still disagrees: the game's readings when a model
        -- loads aren't the ones it gives later. Left as it is: no fresh frame after fresh frame.
        w.staleT = nil
      elseif moved then
        w.staleT = (w.staleT or 0) + dt
        if w.staleT >= STALE_SETTLE then
          w.staleT, w.lastStale = nil, moved
          if refreshModel("its size on screen changed (" .. moved .. ")") then
            -- the fresh frame is for this size (if its fit disagrees at this very size, it's left as it is)
            local nm = w.swap and w.swap.m
            if nm then nm.staleDone = {}; sameAs(nm.staleDone, true) end
            return
          end
        end
      else
        w.staleT, m.staleDone = nil, nil
      end
    end
  end
  w.freshT = (w.freshT or 0) + e
  if not w.base then
    -- its camera is noted a moment after its model loaded (or, with no word that it did, a moment after it was set)
    w.baseWait = (w.baseWait or DRIFT_SETTLE) - e
    if w.baseWait <= 0 then setBase(camReadings(m)) end
    return
  end
  w.baseAge = w.baseAge + e
  w.driftT = w.driftT - e
  if w.driftT <= 0 then
    w.driftT = DRIFT_EVERY
    local moved = driftOf(w.base, camReadings(m))
    w.driftSeen = moved and (w.driftSeen or w.baseAge) or nil
    if moved and w.walking and (w.driftHeld or 0) < DRIFT_HOLD then
      -- it's walking: the change of frame (its walk starts its step again) waits for it to stop, a little while at most
      w.driftHeld = (w.driftHeld or 0) + DRIFT_EVERY
    elseif moved then
      w.early, w.noisy = w.early or {}, w.noisy or {}
      if w.driftSeen < EARLY then
        for _, k in ipairs(moved) do
          w.early[k] = (w.early[k] or 0) + 1
          if w.early[k] >= 2 then w.noisy[k] = true end
        end
      end
      w.lastDrift = table.concat(moved, ", ")
      refreshModel("its camera moved (" .. w.lastDrift .. ")", true)
      return
    end
  end
  if w.freshT >= FRESH_EVERY and not w.walking then refreshModel("the 5 minute refresh") end
end

-- /tcf compcam: the camera readings now and when the model was set, and how often it was refreshed
function TCF:CompanionCamReport()
  local w = walker
  if not (w and w:IsShown() and w.mode == "classic" and w.model) then self:Chat("No walking companion right now."); return end
  local now, base = camReadings(w.model), w.base or {}
  self:Chat(string.format("Companion camera: %d fresh model frames so far (%d because the camera moved). Last one: %s.",
    w.refreshes or 0, w.driftRefreshes or 0, w.lastWhy or "none yet"))
  local keys, seen = {}, {}
  for k in pairs(now) do keys[#keys + 1] = k; seen[k] = true end
  for k in pairs(base) do if not seen[k] then keys[#keys + 1] = k end end
  table.sort(keys)
  if #keys == 0 then self:Chat("This game doesn't report anything about the companion's camera.") end
  local function num(v) return v and string.format("%.4f", v) or "none" end
  for _, k in ipairs(keys) do
    self:Chat(string.format("  %s: now %s, when set %s%s", k, num(now[k]), num(base[k]),
      (w.noisy and w.noisy[k]) and " (moves by itself, not watched)" or ""))
  end
  if not w.base then self:Chat("  (the starting camera isn't noted yet: the model is still loading)") end
end

---------------------------------------------------------------- the 3D scene: load, measure, fit
local function useClassic(why)
  walker.mode, walker.classicWhy = "classic", why
  if walker.scene then walker.scene:Hide() end
  if not walker.model then walker.model = newModel() end
  walker.halfLen = CLASSIC_HALF
  if walker.comp then walkerFresh(walker.comp) end
  walker.anim = nil
  placeBody(walker.lift)
end

-- start showing companion c (the scene, or the fallback)
local function loadComp(c)
  walker.halfLen, walker.fit = nil, nil
  if walker.mode == "classic" then
    walker.halfLen = CLASSIC_HALF
    walkerFresh(c); walker.anim = nil
    return
  end
  local a, sc = walker.actor, walker.scene
  local call = MF().call
  call(a, "ClearModel")
  -- hidden until it has been measured and placed; measured unturned at scale 1
  call(a, "SetAlpha", 0); call(a, "SetScale", 1); call(a, "SetPosition", 0, 0, 0); call(a, "SetYaw", 0)
  local ok, res = pcall(a.SetModelByCreatureDisplayID, a, c.display)
  if not ok then useClassic("SetModelByCreatureDisplayID failed: " .. tostring(res)); return end
  if res == false then TCF:CompanionModelMissing(c.key); walker:Hide(); return end
  -- measured standing and unturned (its idle pose and turn wait until it's placed), hidden till then
  call(a, "SetAlpha", 0); call(a, "SetAnimation", ANIM_STAND); call(a, "SetYaw", 0)
  sc:Show()
  walker.fit = { t = 0 }
  walker.anim = nil
end

-- every frame while the model is loading: measure it, then scale it and aim the camera
local function fitStep(e)
  local st, a, sc = walker.fit, walker.actor, walker.scene
  local M = MF()
  local call = M.call
  e = min(e, 0.1)              -- a long frame (loading screen) doesn't count as waiting
  st.t = st.t + e
  local okL, loaded = call(a, "IsLoaded")
  if okL then loaded = loaded and true or false else loaded = nil end
  if loaded == nil then
    if st.t < FIT_CHECK then return end
    if not st.checked then
      st.checked = true
      local okF, file = call(a, "GetModelFileID")
      if okF and (not file or file == 0) then TCF:CompanionModelMissing(walker.comp.key); walker:Hide(); return end
    end
  elseif not loaded then
    if st.t > FIT_GIVEUP then
      -- still loading after a while: missing only if the game has no model file for it, else keep waiting
      local okF, file = call(a, "GetModelFileID")
      if okF and (not file or file == 0) then TCF:CompanionModelMissing(walker.comp.key); walker:Hide()
      else st.t = 0 end
    end
    return
  end
  st.lt = (st.lt or 0) + e
  local mb = M.measuredBox(a)
  if not mb and st.lt < FIT_SETTLE then return end
  -- the scene may need a frame before it can project points: wait a moment for it
  local cal = M.calibrate(sc, (st.ct or 0) >= 0.3)
  if not cal then st.ct = (st.ct or 0) + e; return end
  local box = M.chooseBox(walker.comp.display, mb)
  local h = box.z2 - box.z1
  if h <= 0 then h = 1 end
  local s = VIS / (h * cal.k)
  -- turned toward the camera, its near end is closer and looks a little bigger: never taller than VIS
  local D = M.FIT.CAM_DIST
  local depth = math.max(math.abs(box.x1), math.abs(box.x2), math.abs(box.y1), math.abs(box.y2)) * s
  s = s * math.max(0.5, (D - depth) / D)
  -- side-on: its length across the screen, its near corners a little bigger (its width is the depth).
  -- The camera aims at the model's origin, and a box isn't always centred on it (a long tail): the
  -- length counts its farthest end from the origin on both sides, so its nose never comes closer
  local L = 2 * math.max(math.abs(box.x1), math.abs(box.x2), math.abs(box.y1), math.abs(box.y2))
  local Wd = math.min(box.x2 - box.x1, box.y2 - box.y1)
  local function sideLen(sc_) return L * sc_ * cal.k * D / math.max(D * 0.5, D - Wd / 2 * sc_) end
  local len = sideLen(s)
  if len > MAX_LEN then s = s * MAX_LEN / len; len = sideLen(s) end
  walker.cal, walker.fitScale = cal, s
  walker.halfLen = len / 2
  call(a, "SetScale", s); call(a, "SetPosition", 0, 0, 0)
  -- camera level with the ground, its feet on the scene's middle row, its middle at the scene's centre
  call(sc, "SetCameraPosition", -M.FIT.CAM_DIST, 0, box.z1 * s - (cal.H / 2 - cal.v0) / cal.k)
  call(sc, "SetCameraOrientationByYawPitchRoll", 0, 0, 0)
  sc.calArmed = nil
  walker.fit = nil
  walker.placed = false; placeWalker(); placeBody(walker.lift)
  face(walker.faceDir or towardCat() * 0.35)
  local id = walker.anim; walker.anim = nil; anim(id or TCF.COMPANION_ANIM.stand)
  call(a, "SetAlpha", 1)
end

local function walkerUpdate(self, e)
  if self.mode == "scene" then
    if self.fit then fitStep(e); if self.fit or not self:IsShown() then return end end
  elseif self.model and checkModel(self.model, e) then self:Hide(); return end
  -- (1.7.17) its camera is no longer set again every second (1.7.16): keepFresh watches it instead
  if self.mode == "classic" and self.model then keepFresh(e) end
  self.placeT = (self.placeT or 0) - e
  if self.placeT <= 0 then self.placeT = 1; placeWalker() end
  local m, level = mood()
  local was = self.mood
  self.mood = m
  local lift = 0
  local span = SPAN
  if m == "pet" then
    goSitWatch(self, catEnd(), false, e)
    -- (1.7.16) no hop: the companion keeps one height and only walks left and right
  elseif m == "curious" then
    -- a few steps closer to your cat (never further away), then sits and looks
    if was ~= "curious" then
      local toward = towardCat()
      local spot = self.x + toward * span * 0.35
      if toward > 0 then spot = min(span, spot) else spot = max(0, spot) end
      self.curiousSpot = spot
    end
    goSitWatch(self, self.curiousSpot or self.x, true, e)
  elseif was == "pet" or was == "curious" then
    startIdle()       -- the moment passed: a fresh rest, then wandering again
  end
  if self.walking then
    local d = self.target - self.x
    local step = SPEED * e
    if math.abs(d) <= step then
      self.x = self.target
      if m == "calm" then startIdle() else self.walking = false end
    else
      self.x = self.x + (d > 0 and step or -step)
    end
  elseif m == "calm" then
    self.wait = (self.wait or 0) - e
    if self.wait <= 0 then startWalk() end
  end
  if lift == 0 then self.hopT = 0 end
  self.lift = lift
  placeBody(lift)
end

local function createWalker()
  local hud = TCF.hud
  if not hud or not TCF.cat then return nil end
  local f = CreateFrame("Frame", "TapCatForeverCompanion", hud)
  f:SetSize(SPAN + 2 * HALF_GUESS + GAP, VIS)
  f.x = SPAN / 2
  f.models = {}                 -- (1.7.17) its PlayerModel frames: the one showing, and a fresh one when needed
  walker = f
  TCF.companionWalker = f
  -- (1.7.11) the game's own model frame, which sizes every cat the same way; the 3D scene fit (1.7.6) got
  -- WoW: Forever's model scales wrong (small cats huge, sabers small). TCF.COMPANION_WALKER_SCENE turns it back on.
  local M = MF()
  local sc, a, why
  if M and TCF.COMPANION_WALKER_SCENE then sc, a, why = M.newScene(f) else why = "the game's model frame" end
  if sc then
    sc:SetSize(SCENE_W, SCENE_H)
    -- it follows your cat's transparency (Settings), like the PlayerModel did
    M.call(sc, "SetIgnoreParentAlpha", false); sc.ownAlpha = nil
    f.scene, f.actor, f.mode = sc, a, "scene"
  else
    useClassic(why)
  end
  f:SetScript("OnUpdate", walkerUpdate)
  -- set the model again whenever it comes back (a hidden model can come back empty)
  f:SetScript("OnShow", function(self) if self.comp then loadComp(self.comp); startIdle() end end)
  f:Hide()
  return f
end

-- shows, hides or changes the walker for the cat you're playing (called on every change)
function TCF:CompanionRefresh()
  local c = self.db and self:Companion()
  local want = c and self:CompanionWalkOn() and not self:CompanionMissing(c.key) and self.hud ~= nil
  if not want then
    if walker then walker.comp = nil; walker:Hide() end
    return
  end
  if not walker then if not createWalker() then return end end
  local changed = walker.comp ~= c
  walker.comp = c
  walker.placed = false
  placeWalker()
  if changed or not walker:IsShown() then
    local wasShown = walker:IsShown()
    walker:Show()
    -- (a hidden walker loads its model in OnShow)
    if wasShown then loadComp(c); startIdle() end
    placeBody(walker.lift)
  end
end
TCF.CompanionWalkerFrame = function() return walker end
-- set the walking companion's model again from the start (TCF:CompanionRoom)
TCF.CompanionWalkerReload = function()
  if walker and walker.mode == "classic" and walker.comp and walker.model then walkerFresh(walker.comp) end
end

---------------------------------------------------------------- the Companion Cats window
local PER_PAGE, COLS = 8, 4
local CELL_W, CELL_H = 128, 150

function TCF:CreateCompanionWindow()
  local U = TCF.UI
  local Text, Button, Panel, Tip = U.Text, U.Button, U.Panel, U.Tip
  local f = CreateFrame("Frame", "TapCatForeverCompanions", UIParent, U.BT)
  f:SetSize(COLS * (CELL_W + 8) + 40, 2 * (CELL_H + 8) + 204)
  f:SetPoint("CENTER", 0, 30)
  f:SetFrameStrata("DIALOG"); f:SetToplevel(true)
  f:EnableMouse(true); f:SetMovable(true); f:RegisterForDrag("LeftButton")
  f:SetScript("OnDragStart", f.StartMoving); f:SetScript("OnDragStop", f.StopMovingOrSizing)
  if f.SetBackdrop then f:SetBackdrop(U.BACKDROP_DIALOG) end
  f:Hide()
  if UISpecialFrames then tinsert(UISpecialFrames, "TapCatForeverCompanions") end
  f.title = Text(f, "GameFontNormalLarge", "Companion Cats"); f.title:SetPoint("TOP", 0, -18)
  local close = CreateFrame("Button", nil, f, "UIPanelCloseButton"); close:SetPoint("TOPRIGHT", -6, -6)
  f.sub = Text(f, "GameFontHighlightSmall", nil, "CENTER"); f.sub:SetPoint("TOP", f.title, "BOTTOM", 0, -6)
  f.sub:SetWidth(COLS * (CELL_W + 8) - 20)
  f.page = 1
  f.cells = {}
  for i = 1, PER_PAGE do
    local col, row = (i - 1) % COLS, floor((i - 1) / COLS)
    local cell = Panel(f, CELL_W, CELL_H, 0.9)
    cell:SetPoint("TOPLEFT", 20 + col * (CELL_W + 8), -78 - row * (CELL_H + 8))
    cell.model = TCF.CompanionPreview(cell, CELL_W - 8, 88, function(c) TCF:CompanionModelMissing(c.key); f:Refresh() end)
    cell.model:SetPoint("TOP", 0, -4)
    cell.name = Text(cell, "GameFontNormalSmall", nil, "CENTER"); cell.name:SetPoint("TOP", cell.model, "BOTTOM", 0, -2)
    cell.name:SetWidth(CELL_W - 8)
    if cell.name.SetWordWrap then cell.name:SetWordWrap(false) end
    cell.info = Text(cell, "GameFontHighlightSmall", nil, "CENTER"); cell.info:SetPoint("TOP", cell.name, "BOTTOM", 0, -2)
    cell.info:SetWidth(CELL_W - 8)
    if cell.info.SetWordWrap then cell.info:SetWordWrap(false) end
    cell.btn = Button(cell, "Buy", CELL_W - 16, 20, function()
      local c = cell.comp
      if not c then return end
      if TCF:CompanionOwned(c.key) then
        if TCF:Companion() == c then TCF:SetCompanion(nil) else TCF:SetCompanion(c.key) end
        TCF:PlaySound("click")
      else
        local ok, why = TCF:BuyCompanion(c.key)
        if not ok and why then TCF:Notice(why, "why") end
      end
      f:Refresh()
    end)
    cell.btn:SetPoint("BOTTOM", 0, 6)
    cell.hover = CreateFrame("Frame", nil, cell)
    cell.hover:SetAllPoints(cell.model)
    cell.hover:EnableMouse(true)
    Tip(cell.hover, function(tt) if cell.comp then TCF:CompanionTooltip(tt, cell.comp) end end)
    Tip(cell.btn, function(tt) if cell.comp then TCF:CompanionTooltip(tt, cell.comp) end end)
    f.cells[i] = cell
  end
  local prev = Button(f, "<", 28, 22, function() f.page = max(1, f.page - 1); f:Refresh() end)
  local nextB = Button(f, ">", 28, 22, function() f.page = f.page + 1; f:Refresh() end)
  f.pageText = Text(f, "GameFontHighlightSmall", nil, "CENTER")
  f.pageText:SetPoint("TOP", 0, -78 - 2 * (CELL_H + 8) - 4)
  prev:SetPoint("RIGHT", f.pageText, "LEFT", -10, 0)
  nextB:SetPoint("LEFT", f.pageText, "RIGHT", 10, 0)
  f:EnableMouseWheel(true)
  f:SetScript("OnMouseWheel", function(_, d) f.page = max(1, f.page - d); f:Refresh() end)

  -- Companion Stroll: buy it, then turn it on or off
  local stroll = Panel(f, COLS * (CELL_W + 8) - 8, 76, 0.9)
  stroll:SetPoint("BOTTOM", 0, 18)
  stroll.title = Text(stroll, "GameFontNormal", "Companion Stroll", "LEFT"); stroll.title:SetPoint("TOPLEFT", 12, -10)
  stroll.text = Text(stroll, "GameFontHighlightSmall", nil, "LEFT"); stroll.text:SetPoint("TOPLEFT", stroll.title, "BOTTOMLEFT", 0, -4)
  stroll.text:SetWidth(COLS * (CELL_W + 8) - 8 - 200)
  stroll.buy = Button(stroll, "", 160, 22, function()
    if TCF:CompanionWalkOwned() then
      TCF:SetCompanionWalkShown(not TCF:CompanionWalkOn())
    else
      local ok, why = TCF:BuyCompanionWalk()
      if not ok and why then TCF:Notice(why, "why") end
    end
    TCF:PlaySound("click")
    f:Refresh()
  end)
  stroll.buy:SetPoint("RIGHT", -12, 0)
  f.stroll = stroll

  -- (each cell's preview turns, fits and checks its own model: TCF.CompanionPreview)
  f:SetScript("OnShow", function(self)
    for _, cell in ipairs(self.cells) do cell.comp = nil end   -- a hidden model can come back empty: set them all again
    self:Refresh()
  end)

  -- TapCoins change while it's open: the Buy buttons follow (Core.lua's ticker calls this)
  function f:RefreshLight()
    if TCF:ShownCoins() ~= self.lastCoins then self.lastCoins = TCF:ShownCoins(); self:Refresh() end
  end

  function f:Refresh()
    local cl = TCF.CLASS_BY_KEY and TCF.CLASS_BY_KEY[TCF.db.class]
    local mine = TCF:Companion()
    self.sub:SetText(string.format("Your %s cat's companion: %s\nEach of your cats chooses its own. Companions you own are for all of them.",
      cl and cl.name or "", mine and ("|cffffd100" .. mine.name .. "|r") or "none yet"))
    local list = TCF:CompanionList()
    local pages = max(1, math.ceil(#list / PER_PAGE))
    self.page = min(self.page, pages)
    self.pageText:SetText(string.format("%d / %d", self.page, pages))
    for i, cell in ipairs(self.cells) do
      local c = list[(self.page - 1) * PER_PAGE + i]
      if c then
        cell:Show()
        if cell.comp ~= c then cell.model:Show(); cell.model:SetComp(c) end
        cell.comp = c
        local col = TCF.RARITY and TCF.RARITY[c.rarity] and TCF.RARITY[c.rarity].color or { 1, 1, 1 }
        cell.name:SetText(c.name); cell.name:SetTextColor(col[1], col[2], col[3])
        local owned = TCF:CompanionOwned(c.key)
        local missing = TCF:CompanionMissing(c.key)
        if missing then cell.model:Hide() end
        if owned then
          cell.info:SetText(mine == c and "|cff66ff66With your cat|r" or "|cff66ff66Owned|r")
          cell.btn:SetText(mine == c and "Unchoose" or "Choose"); cell.btn:Enable()
        elseif c.price > 0 then
          cell.info:SetText(missing and "|cffff5555Not in your game|r" or string.format("|cffffa040%s TapCoins|r", TCF.Commas(c.price)))
          cell.btn:SetText("Buy")
          if missing or TCF:ShownCoins() < c.price then cell.btn:Disable() else cell.btn:Enable() end
        elseif c.seals then   -- (1.7.17) the Weekly Commissions board's Seal shop
          cell.info:SetText(string.format("|cffffd100%d Commission Seals|r", c.seals))
          cell.btn:SetText("Seal shop"); cell.btn:Disable()
        elseif c.guild then   -- (1.7.17) a guild's companion (GuildMarks.lua)
          cell.info:SetText("|cffffd100" .. ((TCF.GUILDS[c.guild] or {}).name or "Guild") .. "|r")
          cell.btn:SetText("Guild Quartermaster"); cell.btn:Disable()
        elseif c.earnInfo then   -- (1.7.17) earned another way (the Hall of Renown)
          cell.info:SetText(c.earnInfo); cell.btn:SetText(c.earnBtn or "Earned"); cell.btn:Disable()
        else
          local _, t = TCF.CompanionTier(c)
          local real = t and not t.raid
          -- (1.7.17 hotfix) a real dungeon's companion comes from its last boss (the tooltip names it;
          -- "Beat" keeps the line short enough for the cell)
          cell.info:SetText("|cffffd100" .. (real and "Beat " or "Clear ") .. (t and t.name or "a dungeon") .. "|r")
          cell.btn:SetText(real and "Real dungeon" or "Earned in Adventure"); cell.btn:Disable()
        end
      else
        cell.comp = nil; cell:Hide()
      end
    end
    local st = self.stroll
    if TCF:CompanionWalkOwned() then
      st.text:SetText("Your companion walks beside your cat on screen, on the other side from the party cats. Turn it off any time.")
      st.buy:SetText(TCF:CompanionWalkOn() and "Turn off" or "Turn on"); st.buy:Enable()
    else
      st.text:SetText(string.format("Your companion walks back and forth beside your cat on screen. A huge investment: %s TapCoins, for your whole account.",
        TCF.Commas(TCF.COMPANION_WALK_PRICE)))
      st.buy:SetText(string.format("Buy: %s", TCF.Commas(TCF.COMPANION_WALK_PRICE)))
      if TCF:ShownCoins() < TCF.COMPANION_WALK_PRICE then st.buy:Disable() else st.buy:Enable() end
    end
  end
  return f
end

function TCF:ToggleCompanions()
  local f = self.companionWin or self:CreateCompanionWindow()
  self.companionWin = f
  if f:IsShown() then f:Hide() else f:Show() end
end

---------------------------------------------------------------- Compendium: Companions (1.7.10)
-- Every companion cat in the Compendium, as its real model (TCF.CompanionPreview): owned or not, its price
-- or the dungeon that earns it. Hover for how to get it; click one you own to choose it for your cat.
local CC_COLS, CC_ROWS, CC_W, CC_H = 5, 2, 148, 214

function TCF:RefreshCompendiumCompanions(f, ctx)
  local view = f.compView
  if not view then
    local UI = TCF.UI
    view = CreateFrame("Frame", nil, f)
    view:SetPoint("TOPLEFT", 18, ctx.top); view:SetSize(ctx.width, CC_ROWS * CC_H)
    view.cells = {}
    local colW = floor(ctx.width / CC_COLS)
    for i = 1, CC_COLS * CC_ROWS do
      local col, row = (i - 1) % CC_COLS, floor((i - 1) / CC_COLS)
      local c = UI.Panel(view, CC_W, CC_H - 8, 0.85)
      c:SetPoint("TOPLEFT", col * colW + floor((colW - CC_W) / 2), -row * CC_H)
      c.model = TCF.CompanionPreview(c, CC_W - 8, 128, function(comp) TCF:CompanionModelMissing(comp.key); f:Refresh() end)
      c.model:SetPoint("TOP", 0, -4)
      c.name = UI.Text(c, "GameFontNormalSmall", nil, "CENTER"); c.name:SetPoint("TOP", c.model, "BOTTOM", 0, -4)
      c.name:SetWidth(CC_W - 8)
      c.info = UI.Text(c, "GameFontHighlightSmall", nil, "CENTER"); c.info:SetPoint("TOP", c.name, "BOTTOM", 0, -4)
      c.info:SetWidth(CC_W - 8)
      for _, fs in ipairs({ c.name, c.info }) do if fs.SetWordWrap then fs:SetWordWrap(true) end end
      c.hit = CreateFrame("Button", nil, c)
      c.hit:SetAllPoints(c)
      c.hit:SetScript("OnEnter", function(s)
        if not c.comp then return end
        GameTooltip:SetOwner(s, "ANCHOR_RIGHT")
        TCF:CompanionTooltip(GameTooltip, c.comp)
        if TCF:CompanionOwned(c.comp.key) then GameTooltip:AddLine("Click: choose it for your cat (click again to unchoose)", 0, 1, 0, true) end
        GameTooltip:Show()
      end)
      c.hit:SetScript("OnLeave", function() GameTooltip:Hide() end)
      c.hit:SetScript("OnClick", function()
        local comp = c.comp
        if not (comp and TCF:CompanionOwned(comp.key)) then return end
        if TCF:Companion() == comp then TCF:SetCompanion(nil) else TCF:SetCompanion(comp.key) end
        TCF:PlaySound("click")
        f:Refresh()
      end)
      c:Hide()
      view.cells[i] = c
    end
    f.compView = view
  end
  view:Show()
  local mine = self:Companion()
  local all, have, list = self:CompanionList(), 0, {}
  for _, comp in ipairs(all) do
    local owned = self:CompanionOwned(comp.key)
    if owned then have = have + 1 end
    if ctx.passes(owned) then list[#list + 1] = comp end
  end
  ctx.collected(have, #all)
  local first = ctx.setPages(#list, CC_COLS * CC_ROWS)
  for i, c in ipairs(view.cells) do
    local comp = list[first + i]
    if comp then
      c:Show()
      c.comp = comp
      local missing = self:CompanionMissing(comp.key)
      if missing then c.model:Hide() else c.model:Show(); c.model:SetComp(comp) end
      local col = TCF.RARITY and TCF.RARITY[comp.rarity] and TCF.RARITY[comp.rarity].color or { 1, 1, 1 }
      c.name:SetText(comp.name); c.name:SetTextColor(col[1], col[2], col[3])
      if self:CompanionOwned(comp.key) then
        c.info:SetText(mine == comp and "|cff66ff66With your cat|r" or "|cff66ff66Owned|r")
      elseif comp.price > 0 then
        c.info:SetText(string.format("|cffffa040%s TapCoins|r", TCF.Commas(comp.price)))
      elseif comp.seals then
        c.info:SetText(string.format("|cffffd100%d Commission Seals|r", comp.seals))
      elseif comp.guild then
        c.info:SetText("|cffffd100" .. ((TCF.GUILDS[comp.guild] or {}).name or "Guild") .. " Quartermaster|r")
      elseif comp.earnInfo then
        c.info:SetText(comp.earnInfo)
      else
        local _, t = TCF.CompanionTier(comp)
        -- (1.7.17 hotfix) a real dungeon's companion comes from its last boss (the tooltip names it)
        c.info:SetText("|cffffd100" .. ((t and not t.raid) and "Defeat the last boss of " or "Clear ") .. (t and t.name or "a dungeon") .. (t and not t.raid and " in WoW" or "") .. "|r")
      end
    else
      c.comp = nil; c.model:SetComp(nil); c:Hide()
    end
  end
  return #list
end

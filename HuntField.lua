-- TapCatForever: The Rare Hunt (1.8.0), the field. Frame-free: the trail (Track), the stalk (Stalk)
-- and the cut (Skin) as plain objects the screen (UI_Hunt.lua) feeds with the cursor and the clock,
-- so the harness can play a whole hunt without a frame. Field units: 600 x 320, y down, (0, 0) top left.
--
-- API (TCF.HUNT)
--   HUNT.NewTrail(beast, opts) -> trail     opts: seed, elder, instinct (Lodge Mastery 5)
--     trail.prints (this step's prints: x, y, fresh, decoy, flip, wrong, sniff, seen), trail.path (the
--     prints followed so far), trail.step, trail.steps, trail.wrong, trail.penalty, trail.t
--     trail:Hover(i, dt)        the cat sniffs print i (nil: none) for dt seconds
--     trail:Reveal(x, y)        (bats) the cat sniffs the ground near x, y: hidden drops show
--     trail:Reading(i) -> 0-1   what the cat smells on print i (snow blurs it as time goes by)
--     trail:Click(i) -> "right" | "wrong" | nil     trail:Step(dt)    trail:Done()
--     trail:Grade() -> 0.5-1.5  (wrong prints and time)   HUNT.TrailWord(g) -> grade key
--   HUNT.NewStalk(beast, opts) -> stalk     opts: seed, elder, paws (level), wind (bool), snare (bool)
--     stalk.cat, stalk.beast, stalk.mark, stalk.bushes, stalk.alert (0-1), stalk.state ("idle", "warn",
--     "look", "walk"), stalk.watch ("top" | "bottom" for two heads), stalk.ring (sensing ring radius),
--     stalk.wind ("top" | "bottom": the downwind half), stalk.exit, stalk.snarePos, stalk.result
--     stalk:Move(x, y)  the cursor     stalk:Lead(x, y, dt)  (the screen's leash)     stalk:Step(dt)     stalk:SetSnare(x, y) -> ok
--     stalk:Pounce(x, y) -> "pounce" | "far" | nil (a press on the paw mark is never a pounce try)
--     stalk:Hidden()  stalk:Watched() (only while it looks)  stalk:OnMark(x, y)
--     stalk:Score() -> 0-1    stalk.result: nil, "pounce", "fled", "snared"
--   HUNT.NewSkin(beast, opts) -> skin       opts: seed, tol (width multiplier), elder
--     skin.path {x, y}, skin.len, skin.progress, skin.nicks (list of {x, y}), skin.holding
--     skin:Press(x, y) -> ok   skin:Move(x, y)   skin:Release()   skin:Done()   skin:Score() -> 0-1
--     skin:PointAt(s) -> x, y  (along the cut)
local ADDON, TCF = ...
local floor, min, max, abs, sqrt = math.floor, math.min, math.max, math.abs, math.sqrt
local sin, cos, pi = math.sin, math.cos, math.pi

local HUNT = TCF.HUNT or {}
TCF.HUNT = HUNT
HUNT.FW, HUNT.FH = 600, 320
HUNT.LANE_TOP, HUNT.LANE_BOT, HUNT.LANE_MID = 140, 300, 220

local function rngOf(seed) return TCF.PG.NewRNG(seed or 1) end
local function dist(ax, ay, bx, by) local dx, dy = ax - bx, ay - by; return sqrt(dx * dx + dy * dy) end
local function clamp(v, a, b) if v < a then return a elseif v > b then return b end return v end

---------------------------------------------------------------- Track
HUNT.SNIFF = 0.3          -- seconds over a print before the cat can tell its scent
HUNT.WRONG_SECS = 4       -- a wrong print costs this many seconds
HUNT.STEP_PAR = 3.5       -- seconds a step at a good pace
HUNT.INSTINCT = 2         -- Tracker's Instinct: seconds of sniffing in a step before the freshest shimmers
HUNT.DARK_REACH = 85      -- (bats) how near the paw a hidden drop shows
HUNT.PRINT_COL = 20       -- four prints or more: the two columns stand this far either side of the step
HUNT.PRINT_GAP = 40       -- how far apart (centre to centre) prints of one step always are

local Trail = {}
Trail.__index = Trail

function HUNT.NewTrail(beast, opts)
  opts = opts or {}
  local st = beast.style or {}
  local rng = rngOf(opts.seed)
  local lo, hi = (st.steps or { 4, 4 })[1], (st.steps or { 4, 4 })[2]
  local steps = rng:Int(lo, hi)
  if opts.elder then steps = min(7, steps + 1) end
  local t = setmetatable({ beast = beast, style = st, rng = rng, steps = steps, step = 1, wrong = 0, penalty = 0, t = 0,
    path = { { x = 34, y = HUNT.LANE_MID } }, elder = opts.elder and true or false, instinct = opts.instinct and true or false,
    choices = min(6, (st.choices or 3) + (opts.elder and 1 or 0)) }, Trail)
  t:NewStep()
  return t
end

function Trail:NewStep()
  local rng, st = self.rng, self.style
  local last = self.path[#self.path]
  local span = (HUNT.FW - 90) / self.steps
  local cx = min(HUNT.FW - 40, last.x + span)
  local n = self.choices
  local prints = {}
  -- spread over the lane, never two on top of each other (a print is drawn 40 wide, 46 on hover):
  -- the whole lane, little jitter, and from four prints on two staggered columns, so prints of one
  -- step are always HUNT.PRINT_GAP apart
  local slots = {}
  for k = 1, n do slots[k] = k end
  for k = n, 2, -1 do local j = rng:Int(1, k); slots[k], slots[j] = slots[j], slots[k] end
  local cols = n >= 4
  local laneH = HUNT.LANE_BOT - HUNT.LANE_TOP - 10
  local fresh = 0.86 + 0.12 * rng:Next()
  for k = 1, n do
    local y = HUNT.LANE_TOP + 5 + (slots[k] - 0.5) * laneH / n + (rng:Next() - 0.5) * (cols and 4 or 8)
    local x
    if cols then x = cx + (slots[k] % 2 == 0 and 1 or -1) * HUNT.PRINT_COL + (rng:Next() - 0.5) * 4
    else x = cx + (rng:Next() - 0.5) * span * 0.45 end
    prints[k] = { x = x, y = y, sniff = 0, seen = not st.dark, rot = (rng:Next() - 0.5) * 0.5 }
  end
  -- one is the beast's fresh print; the rest are older (well apart, so a careful nose can tell)
  local right = rng:Int(1, n)
  prints[right].fresh, prints[right].correct = fresh, true
  local others = {}
  for k = 1, n do if k ~= right then others[#others + 1] = k end end
  local decoy
  if st.decoy and #others > 0 then
    -- raptors double back: a print as fresh as the real one (fresher), pointing back the way it came
    decoy = others[rng:Int(1, #others)]
    prints[decoy].fresh, prints[decoy].decoy, prints[decoy].flip = min(1, fresh + 0.04), true, true
  end
  local top = fresh - 0.16
  for _, k in ipairs(others) do
    if k ~= decoy then
      prints[k].fresh = 0.12 + (top - 0.12) * rng:Next()
      if rng:Chance(0.2) then prints[k].flip = true end   -- (an old print may point anywhere)
    end
  end
  self.prints, self.right, self.stepT, self.stepSniff, self.shimmer = prints, right, 0, 0, false
end

function Trail:Hover(i, dt)
  dt = max(0, dt or 0)
  self.hover = i
  local p = i and self.prints[i]
  if not p or not p.seen then return end
  p.sniff = p.sniff + dt
  self.stepSniff = self.stepSniff + dt
  if self.instinct and self.stepSniff >= HUNT.INSTINCT then self.shimmer = true end
end

function Trail:Reveal(x, y)
  if not self.style.dark or not x then return 0 end
  local n = 0
  for _, p in ipairs(self.prints) do
    if not p.seen and dist(x, y, p.x, p.y) <= HUNT.DARK_REACH then p.seen = true; n = n + 1 end
  end
  return n
end

-- what the cat smells: the scent itself, but snow blurs every print toward the same faint smell
function Trail:Reading(i)
  local p = self.prints[i]
  if not p or not p.seen or p.sniff < HUNT.SNIFF then return nil end
  if self.style.snow then
    local k = max(0.12, 1 - self.stepT / 6)
    return 0.45 + (p.fresh - 0.45) * k
  end
  return p.fresh
end

function Trail:Click(i)
  if self:Done() then return nil end
  local p = self.prints[i]
  if not p or not p.seen or p.wrong then return nil end
  if p.correct then
    self.path[#self.path + 1] = { x = p.x, y = p.y, flip = p.flip }
    self.step = self.step + 1
    if self.step <= self.steps then self:NewStep() else self.prints = {} end
    return "right"
  end
  p.wrong = true
  self.wrong = self.wrong + 1
  self.penalty = self.penalty + HUNT.WRONG_SECS
  return "wrong"
end

function Trail:Step(dt)
  dt = max(0, dt or 0)
  if self:Done() then return end
  self.t = self.t + dt
  self.stepT = self.stepT + dt
end
function Trail:Done() return self.step > self.steps end

-- 0.5 to 1.5: 1.5 for a clean, quick trail; wrong prints and a slow pace bring it down
function Trail:Grade()
  local par = HUNT.STEP_PAR * self.steps
  local slow = max(0, (self.t + self.penalty - par) / par)
  return clamp(1.5 - 0.3 * self.wrong - 0.5 * slow, 0.5, 1.5)
end
-- a trail's grade in words (for the Cold Trail and the Trail Streak: Clean or better is 1.0)
function HUNT.TrailWord(g)
  if g >= 1.4 then return "perfect" elseif g >= 1.2 then return "pristine" elseif g >= 1.0 then return "clean"
  elseif g >= 0.75 then return "rough" end
  return "ragged"
end

---------------------------------------------------------------- Stalk
HUNT.CALM = 45            -- units a second the cat can creep without a sound
HUNT.MAX_SPEED = 140      -- the cat's top speed
HUNT.MOVE_GAIN = 0.0075   -- Alert a second per unit a second over CALM
HUNT.LOOK_GAIN = 0.25     -- Alert a second for moving at all while watched ...
HUNT.LOOK_SPEED = 0.012   -- ... plus this per unit a second
HUNT.STILL = 6            -- slower than this counts as holding still
HUNT.DECAY = 0.08         -- Alert lost a second while still and unwatched
HUNT.BUSH_HIDE = 0.15     -- Alert gain inside a bush
HUNT.WIND_HIDE = 0.6      -- Alert gain on the downwind side (Wind Reading)
HUNT.PAW_HIDE = 0.92      -- per Soft Paws level
HUNT.WALK_SEEN = 0.45     -- (devilsaur) Alert a second while he walks toward you and you're in the open
HUNT.RING_HIT = 0.30      -- (silithid) Alert when the sensing ring finds you moving
HUNT.RING_SPEED = 240
HUNT.MARK_R, HUNT.MARK_GAP = 30, 82
HUNT.MARK_PAD = 10        -- a press this near the mark's edge still counts as on the mark
HUNT.SNARE_R = 36
HUNT.FAR_ALERT = 0.12     -- clicking the beast from too far away

local Stalk = {}
Stalk.__index = Stalk

function HUNT.NewStalk(beast, opts)
  opts = opts or {}
  local st = beast.style or {}
  local rng = rngOf(opts.seed)
  local s = setmetatable({ beast = { x = 515, y = HUNT.LANE_MID + (rng:Next() - 0.5) * 50, home = 515 }, style = st, rng = rng,
    cat = { x = 40, y = HUNT.LANE_MID + 30 }, alert = 0, state = "idle", t = 0, speed = 0,
    elder = opts.elder and true or false, paws = max(0, opts.paws or 0), windOn = opts.wind and true or false,
    snareOn = opts.snare and true or false, bushes = {}, looks = 0, caught = 0 }, Stalk)
  s.target = { x = s.cat.x, y = s.cat.y }
  -- cover: five or six bushes between the cat and the beast
  local nb = 5 + rng:Int(0, 1)
  for k = 1, nb do
    local x = 105 + (k - 0.5) * 320 / nb + (rng:Next() - 0.5) * 30
    local y = HUNT.LANE_TOP + 20 + rng:Next() * (HUNT.LANE_BOT - HUNT.LANE_TOP - 40)
    s.bushes[k] = { x = x, y = y, r = 30 + rng:Int(0, 6) }
  end
  s.exit = { x = HUNT.FW + 30, y = rng:Chance(0.5) and HUNT.LANE_TOP - 10 or HUNT.LANE_BOT + 10 }
  s.wind = rng:Chance(0.5) and "top" or "bottom"
  s.windT = 8 + rng:Next() * 4
  s.watch = rng:Chance(0.5) and "top" or "bottom"
  s:PlaceMark()
  s:NextLook()
  return s
end

function Stalk:PlaceMark()
  self.mark = { x = self.beast.x - HUNT.MARK_GAP, y = self.beast.y + 8, r = HUNT.MARK_R }
end

local function gap(self)
  local g = self.style.lookGap or { 5, 8 }
  local v = g[1] + (g[2] - g[1]) * self.rng:Next()
  if self.elder then v = v * 0.75 end
  return v
end
function Stalk:NextLook()
  self.state, self.timer = "idle", gap(self)
  if self.style.heads then self.timer = (self.style.lookDur or { 3, 4 })[1] end
end

function Stalk:Move(x, y)
  if not x then return end
  self.target.x = clamp(x, 10, HUNT.FW - 10)
  self.target.y = clamp(y, HUNT.LANE_TOP, HUNT.LANE_BOT)
end

-- the screen's leash: the cat creeps toward the cursor at a speed that grows with the distance
-- (LEASH units a second for each unit away), so a cursor kept close is a quiet creep and a cursor far
-- ahead is a noisy dash. x nil: the cat holds still.
HUNT.LEASH = 1.6
function Stalk:Lead(x, y, dt)
  local c = self.cat
  if not x or not dt or dt <= 0 then self.target.x, self.target.y = c.x, c.y; return end
  x, y = clamp(x, 10, HUNT.FW - 10), clamp(y, HUNT.LANE_TOP, HUNT.LANE_BOT)
  local d = dist(c.x, c.y, x, y)
  if d < 1 then self.target.x, self.target.y = c.x, c.y; return end
  local v = min(HUNT.MAX_SPEED, d * HUNT.LEASH)
  local k = min(d, v * dt) / d
  self.target.x, self.target.y = c.x + (x - c.x) * k, c.y + (y - c.y) * k
end

function Stalk:Hidden()
  for _, b in ipairs(self.bushes) do
    if dist(self.cat.x, self.cat.y, b.x, b.y) <= b.r then return true end
  end
  return false
end
function Stalk:Half(y) return (y or self.cat.y) < HUNT.LANE_MID and "top" or "bottom" end
-- is the beast watching the cat's spot right now? (two heads: only while they look, which is also
-- the only time the screen tints the watched half)
function Stalk:Watched()
  if self.state ~= "look" then return false end
  if self.style.heads then return self:Half() == self.watch end
  return true
end

function Stalk:SetSnare(x, y)
  if not self.snareOn or self.snarePos or self.result then return false end
  self.snarePos = { x = clamp(x, 10, HUNT.FW - 10), y = clamp(y, HUNT.LANE_TOP - 20, HUNT.LANE_BOT + 10) }
  return true
end

local function segDist(px, py, ax, ay, bx, by)
  local vx, vy = bx - ax, by - ay
  local l2 = vx * vx + vy * vy
  local u = l2 > 0 and clamp(((px - ax) * vx + (py - ay) * vy) / l2, 0, 1) or 0
  return dist(px, py, ax + u * vx, ay + u * vy)
end

function Stalk:Flee()
  if self.result then return end
  self.fleeFrom = { x = self.beast.x, y = self.beast.y }
  local sp = self.snarePos
  if sp and segDist(sp.x, sp.y, self.beast.x, self.beast.y, self.exit.x, self.exit.y) <= HUNT.SNARE_R then
    self.result = "snared"
  else
    self.result = "fled"
  end
end

function Stalk:Gain(base)
  local k = 1
  if self:Hidden() then k = k * HUNT.BUSH_HIDE end
  if self.windOn and self:Half() == self.wind then k = k * HUNT.WIND_HIDE end
  k = k * HUNT.PAW_HIDE ^ self.paws
  return base * k
end

function Stalk:Step(dt)
  dt = max(0, dt or 0)
  if self.result or dt <= 0 then return end
  self.t = self.t + dt
  -- the cat creeps toward the paw
  local c, tg = self.cat, self.target
  local d = dist(c.x, c.y, tg.x, tg.y)
  local move = min(d, HUNT.MAX_SPEED * dt)
  if d > 0 then c.x, c.y = c.x + (tg.x - c.x) / d * move, c.y + (tg.y - c.y) / d * move end
  local spd = move / dt
  self.speed = spd
  local st = self.style
  -- the beast's watch
  self.timer = self.timer - dt
  if self.timer <= 0 then
    if self.state == "idle" then
      self.state, self.timer = "warn", (st.warn or 0.6) * (self.elder and 0.8 or 1)
    elseif self.state == "warn" then
      local ld = st.lookDur or { 1.2, 1.6 }
      if st.heads then
        self.watch = (self.watch == "top") and "bottom" or "top"
        self.state, self.timer = "look", ld[1] + (ld[2] - ld[1]) * self.rng:Next()
      elseif st.walker then
        self.state, self.timer = "walk", 2.2 + self.rng:Next() * 0.8
      elseif st.pulse then
        self.state, self.timer, self.ring, self.ringHit = "pulse", 3, 0, false
      else
        self.state, self.timer = "look", ld[1] + (ld[2] - ld[1]) * self.rng:Next()
      end
      self.looks = self.looks + 1
    else
      if st.heads then self.state, self.timer = "warn", st.warn or 0.6
      else self:NextLook() end
    end
  end
  if self.windOn then
    self.windT = self.windT - dt
    if self.windT <= 0 then self.wind = (self.wind == "top") and "bottom" or "top"; self.windT = 8 + self.rng:Next() * 4 end
  end
  local gain = 0
  if spd > HUNT.CALM then gain = gain + (spd - HUNT.CALM) * HUNT.MOVE_GAIN end
  local watched = self:Watched()
  if watched and spd > HUNT.STILL then
    gain = gain + HUNT.LOOK_GAIN + spd * HUNT.LOOK_SPEED
    self.caught = self.caught + dt
  end
  if self.state == "walk" then
    -- the devilsaur stomps toward the cat: be in cover before he starts
    self.beast.x = max(330, self.beast.x - 28 * dt)
    self:PlaceMark()
    if not self:Hidden() then gain = gain + HUNT.WALK_SEEN end
  end
  if self.state == "pulse" then
    self.ring = self.ring + HUNT.RING_SPEED * dt
    local dc = dist(c.x, c.y, self.beast.x, self.beast.y)
    if not self.ringHit and abs(dc - self.ring) < 20 then
      self.ringHit = true
      if spd > HUNT.STILL then self.alert = min(1, self.alert + self:Gain(HUNT.RING_HIT)) end
    end
  end
  if gain > 0 then
    self.alert = min(1, self.alert + self:Gain(gain) * dt)
  elseif spd <= HUNT.STILL and not watched then
    self.alert = max(0, self.alert - HUNT.DECAY * dt)
  end
  if self.alert >= 1 then self:Flee() end
end

function Stalk:InMark()
  return dist(self.cat.x, self.cat.y, self.mark.x, self.mark.y) <= self.mark.r
end
-- a press on (or right by) the paw mark is the player leading the cat into it, never a pounce try
function Stalk:OnMark(x, y)
  return dist(x, y, self.mark.x, self.mark.y) <= self.mark.r + HUNT.MARK_PAD
end
function Stalk:Pounce(x, y)
  if self.result or not x then return nil end
  if dist(x, y, self.beast.x, self.beast.y - 30) > 80 or self:OnMark(x, y) then return nil end
  if self:InMark() then self.result = "pounce"; return "pounce" end
  self.alert = min(1, self.alert + HUNT.FAR_ALERT)
  if self.alert >= 1 then self:Flee() end
  return "far"
end
-- 1 for a pounce the beast never noticed; less the more it grew alert
function Stalk:Score()
  if self.result == "snared" then return 0 end
  return clamp(1 - self.alert * 1.1, 0, 1)
end

---------------------------------------------------------------- Skin
HUNT.TOL = 10             -- half the cut line's width (units) before Steady Knife and Mastery
HUNT.GRAB = 24            -- how near the start (or where you stopped) a press must be
HUNT.SLIP = 3.5           -- straying this many widths away drops the knife
HUNT.NICK_EVERY = 14      -- a red nick for every this many units cut off the line
HUNT.NICK_COST = 0.035
HUNT.PELT = { x = 90, y = 50, w = 420, h = 240 }

local Skin = {}
Skin.__index = Skin

local function cutShape(kind, rng)
  local P = HUNT.PELT
  local pts = {}
  local n = 48
  local amp = 22 + rng:Next() * 14
  local ph = rng:Next() * pi
  for k = 0, n do
    local u = k / n
    local x = P.x + 40 + u * (P.w - 80)
    local y
    if kind == "spine" then y = P.y + P.h / 2 + sin(u * 2 * pi + ph) * amp
    elseif kind == "wing" then y = P.y + P.h / 2 + sin(u * 3 * pi + ph) * amp * 0.9 + (u - 0.5) * 20
    else y = P.y + P.h / 2 + 10 - sin(u * pi) * amp * 1.4 + sin(u * 5 * pi + ph) * 5 end
    pts[#pts + 1] = { x = x, y = y }
  end
  return pts
end

function HUNT.NewSkin(beast, opts)
  opts = opts or {}
  local rng = rngOf(opts.seed)
  local path = cutShape(beast.cut or "belly", rng)
  local cum = { 0 }
  for k = 2, #path do cum[k] = cum[k - 1] + dist(path[k].x, path[k].y, path[k - 1].x, path[k - 1].y) end
  local tol = HUNT.TOL * max(0.3, opts.tol or 1) * (opts.elder and 0.8 or 1)
  local grab = HUNT.GRAB * max(1, min(2.2, tonumber(opts.grab) or 1))
  return setmetatable({ beast = beast, path = path, cum = cum, len = cum[#cum], progress = 0, tol = tol, grab = grab,
    nicks = {}, holding = false, onLen = 0, offLen = 0, offRun = 0, presses = 0 }, Skin)
end

function Skin:PointAt(s)
  s = clamp(s, 0, self.len)
  local p, cum = self.path, self.cum
  for k = 2, #p do
    if cum[k] >= s then
      local seg = cum[k] - cum[k - 1]
      local u = seg > 0 and (s - cum[k - 1]) / seg or 0
      return p[k - 1].x + (p[k].x - p[k - 1].x) * u, p[k - 1].y + (p[k].y - p[k - 1].y) * u
    end
  end
  return p[#p].x, p[#p].y
end

-- the nearest point of the cut between arc lengths a and b: distance, arc length
function Skin:Nearest(x, y, a, b)
  local p, cum = self.path, self.cum
  local bestD, bestS = math.huge, a
  for k = 2, #p do
    if cum[k] >= a and cum[k - 1] <= b then
      local ax, ay, bx, by = p[k - 1].x, p[k - 1].y, p[k].x, p[k].y
      local vx, vy = bx - ax, by - ay
      local l2 = vx * vx + vy * vy
      local u = l2 > 0 and clamp(((x - ax) * vx + (y - ay) * vy) / l2, 0, 1) or 0
      local s = clamp(cum[k - 1] + u * (cum[k] - cum[k - 1]), a, b)
      local qx, qy = self:PointAt(s)
      local d = dist(x, y, qx, qy)
      if d < bestD then bestD, bestS = d, s end
    end
  end
  return bestD, bestS
end

function Skin:Press(x, y)
  if self:Done() or not x then return false end
  local px, py = self:PointAt(self.progress)
  if dist(x, y, px, py) > (self.grab or HUNT.GRAB) then return false end
  self.holding, self.lx, self.ly = true, x, y
  self.presses = self.presses + 1
  return true
end
function Skin:Release() self.holding = false end

function Skin:Move(x, y)
  if not self.holding or self:Done() or not x then return end
  local mv = dist(x, y, self.lx, self.ly)
  -- long moves are walked in small steps, so a quick stroke is judged all along its way
  local n = max(1, floor(mv / 4 + 0.5))
  local sx, sy = self.lx, self.ly
  for k = 1, n do
    local qx, qy = sx + (x - sx) * k / n, sy + (y - sy) * k / n
    local d, s = self:Nearest(qx, qy, max(0, self.progress - 12), min(self.len, self.progress + 40))
    local seg = mv / n
    if d <= self.tol then
      -- only new length of the cut counts as on the line: going back and forth over a finished part
      -- never makes up for straying
      if s > self.progress then self.onLen = self.onLen + (s - self.progress); self.progress = s end
      self.offRun = 0
    else
      self.offLen = self.offLen + seg
      self.offRun = self.offRun + seg
      if self.offRun >= HUNT.NICK_EVERY then
        self.offRun = 0
        self.nicks[#self.nicks + 1] = { x = qx, y = qy }
      end
      if d > self.tol * HUNT.SLIP then
        self.holding = false   -- the knife slipped: press again where you stopped
        self.slips = (self.slips or 0) + 1   -- (the screen tells the player)
        break
      end
    end
    if self:Done() then break end
  end
  self.lx, self.ly = x, y
end
function Skin:Done() return self.progress >= self.len - 3 end
function Skin:Completion() return self:Done() and 1 or clamp(self.progress / self.len, 0, 1) end
function Skin:Score()
  local tot = self.onLen + self.offLen
  local acc = tot > 0 and self.onLen / tot or 1
  return clamp(self:Completion() * (acc - HUNT.NICK_COST * #self.nicks), 0, 1)
end

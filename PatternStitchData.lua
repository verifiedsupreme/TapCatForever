-- TapCatForever: Pattern Stitch patterns and seam geometry (1.8.0). Frame-free, so the lupa harness
-- can sew a whole seam without a frame. PatternStitch.lua holds the rules and rewards,
-- UI_PatternStitch.lua draws.
--
-- A pattern is one chalk line on a bolt of cloth (CW x CH = 560 x 300 cloth units, y down). Every
-- pattern's line, pins and glints are fixed: the same pattern is the same seam every time, so a
-- better grade only ever comes from a steadier hand.
--
-- API (TCF.PS is the namespace)
--   PS.TIERS[i]            cloth tiers 1-6: key, name, skill (Tailoring to open), mat, color, green and
--                          gold band half-widths, pins, speed (cloth units a second the clock is set for)
--   PS.PATTERNS[i]         18 patterns (3 a tier): key, name, short (for small labels), tier, gear, about
--   PS.PATTERN_BY_KEY[key] PS.MONOGRAM (the Embroidery Hoop's crest), PS.MONOGRAMS[class] (each cloth
--                          class's own crest), PS.MonogramFor(class) -> the Monogram pattern to sew
--   PS.Geometry(key, mirror) -> geo   the seam, cached: px, py, ps (points 3 units apart and the
--                          length along the line to each), len, pins {x, y}, glints {s}, secs,
--                          step (units between stitches), mirror (true: the left half, with a twin)
--   PS.Project(geo, x, y, s0, back, ahead) -> s, d   the nearest point of the line to (x, y) whose
--                          length is within s0 - back .. s0 + ahead; d is the distance to it
--   PS.PointAt(geo, s) -> x, y
--   PS.NewSeam(key, opts) -> seam  one round's sewing (see "the seam" below)
local ADDON, TCF = ...
local floor, min, max, sqrt, abs = math.floor, math.min, math.max, math.sqrt, math.abs
local sin, cos, pi, atan2 = math.sin, math.cos, math.pi, math.atan2 or math.atan

local PS = TCF.PS or {}
TCF.PS = PS
PS.CW, PS.CH = 560, 300
PS.STEP = 10          -- a stitch every 10 units of forward progress
PS.LOST = 40          -- further than this from the chalk line, the needle lays nothing
PS.BACK, PS.AHEAD = 24, 54   -- the window along the line a needle can be matched to
PS.PIN_R = 7          -- a pin pricks when the needle's point comes this close
PS.GLINT_R = 10       -- a stitch this close (along the line) to a glint sews through it

-- green: half-width of the clean band; gold: how much further a near miss reaches
PS.TIERS = {
  { key = "linen",     name = "Linen",          skill = 1,   mat = "linen",     green = 10, gold = 10, pins = 0, speed = 36, glints = 3,
    color = { 0.90, 0.80, 0.62 }, chalk = { 0.25, 0.45, 0.85 }, icon = "INV_Fabric_Linen_01" },
  { key = "wool",      name = "Wool",           skill = 75,  mat = "wool",      green = 9,  gold = 9,  pins = 2, speed = 40, glints = 4,
    color = { 0.74, 0.72, 0.70 }, chalk = { 0.20, 0.38, 0.80 }, icon = "INV_Fabric_Wool_01" },
  { key = "silk",      name = "Silk",           skill = 125, mat = "silk",      green = 8,  gold = 8,  pins = 3, speed = 44, glints = 5,
    color = { 0.94, 0.95, 0.99 }, chalk = { 0.85, 0.30, 0.45 }, icon = "INV_Fabric_Silk_01" },
  { key = "mageweave", name = "Mageweave",      skill = 175, mat = "mageweave", green = 7,  gold = 8,  pins = 4, speed = 48, glints = 6,
    color = { 0.62, 0.46, 0.82 }, chalk = { 1, 1, 1 }, icon = "INV_Fabric_Mageweave_01" },
  { key = "runecloth", name = "Runecloth",      skill = 250, mat = "runecloth", green = 6,  gold = 7,  pins = 5, speed = 50, glints = 7,
    color = { 0.36, 0.56, 0.62 }, chalk = { 1, 0.95, 0.75 }, icon = "INV_Fabric_PurpleFire_01" },
  { key = "special",   name = "Specialization", skill = 225, mat = "felcloth",  green = 6,  gold = 7,  pins = 6, speed = 52, glints = 8,
    color = { 0.30, 0.28, 0.46 }, chalk = { 1, 1, 1 }, icon = "INV_Fabric_MoonRag_01" },
}
PS.TIER_BY_KEY = {}
for i, t in ipairs(PS.TIERS) do t.index = i; PS.TIER_BY_KEY[t.key] = t end

---------------------------------------------------------------- a small path builder
local Path = {}
Path.__index = Path
local function newPath() return setmetatable({ pts = {}, x = 0, y = 0 }, Path) end
function Path:M(x, y) self.pts[#self.pts + 1] = { x, y }; self.x, self.y = x, y; return self end
function Path:L(x, y) self.pts[#self.pts + 1] = { x, y }; self.x, self.y = x, y; return self end
function Path:Q(cx, cy, x, y, n)
  n = n or 18
  local x0, y0 = self.x, self.y
  for i = 1, n do
    local t = i / n
    local a, b, c = (1 - t) ^ 2, 2 * (1 - t) * t, t * t
    self.pts[#self.pts + 1] = { a * x0 + b * cx + c * x, a * y0 + b * cy + c * y }
  end
  self.x, self.y = x, y
  return self
end
function Path:C(ax, ay, bx, by, x, y, n)
  n = n or 24
  local x0, y0 = self.x, self.y
  for i = 1, n do
    local t = i / n
    local u = 1 - t
    local a, b, c, d = u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t
    self.pts[#self.pts + 1] = { a * x0 + b * ax + c * bx + d * x, a * y0 + b * ay + c * by + d * y }
  end
  self.x, self.y = x, y
  return self
end
-- an arc around (cx, cy), degrees a0 to a1 (0 = right, 90 = down: y grows downwards)
function Path:A(cx, cy, rx, ry, a0, a1, n)
  n = n or max(8, floor(abs(a1 - a0) / 6))
  for i = 0, n do
    local a = math.rad(a0 + (a1 - a0) * i / n)
    local x, y = cx + rx * cos(a), cy + ry * sin(a)
    if i > 0 or #self.pts == 0 or abs(x - self.x) + abs(y - self.y) > 0.5 then self.pts[#self.pts + 1] = { x, y } end
    self.x, self.y = x, y
  end
  return self
end
-- a curve x(t), y(t) for t from t0 to t1
function Path:F(fx, fy, t0, t1, n)
  n = n or 120
  for i = 0, n do
    local t = t0 + (t1 - t0) * i / n
    local x, y = fx(t), fy(t)
    if i > 0 or #self.pts == 0 or abs(x - self.x) + abs(y - self.y) > 0.5 then self.pts[#self.pts + 1] = { x, y } end
    self.x, self.y = x, y
  end
  return self
end
PS.NewPath = newPath

---------------------------------------------------------------- the patterns
-- draw(P) traces the chalk line once, start to end, in cloth units. gear: the item whose icon the
-- Pattern Book shows (a real Classic Tailoring recipe); icon: used when that item isn't loaded
local function wave(x0, x1, y0, amp, periods)
  return function(t) return x0 + (x1 - x0) * t end, function(t) return y0 + amp * sin(t * periods * 2 * pi) end
end
PS.PATTERNS = {
  -- Linen: straight seams
  { key = "linenvest", name = "Brown Linen Vest", tier = 1, gear = 2568, icon = "INV_Shirt_05",
    about = "Straight seams around a simple vest. A good first pattern.",
    draw = function(P) P:M(140, 275):L(140, 125):L(195, 60):L(245, 60):L(280, 140):L(315, 60):L(365, 60):L(420, 125):L(420, 275):L(190, 275) end },
  { key = "linencloak", name = "Linen Cloak", tier = 1, gear = 2570, icon = "INV_Misc_Cape_14",
    about = "A short collar, two long sides and one gentle curve along the hem.",
    draw = function(P) P:M(235, 40):L(325, 40):L(450, 255):Q(280, 305, 110, 255, 30):L(222, 58) end },
  { key = "linenpants", name = "Handstitched Linen Britches", short = "Linen Britches", tier = 1, gear = 4309, icon = "INV_Pants_11",
    about = "Two legs and a sharp turn at the seat.",
    draw = function(P) P:M(190, 40):L(370, 40):L(398, 280):L(312, 280):L(280, 150):L(248, 280):L(162, 280):L(186, 62) end },
  -- Wool: the first curves, and the first pins
  { key = "woolboots", name = "Woolen Boots", tier = 2, gear = 2583, icon = "INV_Boots_05",
    about = "Down the shaft, round the heel and the toe, and back up the instep.",
    draw = function(P) P:M(200, 28):L(200, 175):C(200, 252, 262, 266, 400, 264):C(482, 262, 494, 212, 440, 198):C(380, 182, 312, 170, 302, 128):L(302, 28):L(240, 28) end },
  { key = "pearlcloak", name = "Pearl-clasped Cloak", tier = 2, gear = 5542, icon = "INV_Misc_Cape_02",
    about = "A scalloped hem. Each scallop holds a pearl of a glint.",
    draw = function(P)
      P:M(150, 38):L(410, 38):L(470, 222)
      local x = 470
      for _ = 1, 6 do P:Q(x - 31.5, 292, x - 63, 222, 16); x = x - 63 end
      P:L(146, 56)
    end },
  { key = "woolshoulders", name = "Double-stitched Woolen Shoulders", short = "Woolen Shoulders", tier = 2, gear = 4314, icon = "INV_Shoulder_09",
    about = "Two shoulders, each stitched twice: out along the top and back along the lining.",
    draw = function(P)
      P:M(50, 252):C(50, 60, 250, 60, 250, 252):L(310, 252):C(310, 60, 510, 60, 510, 252)
      P:L(470, 252):C(470, 112, 350, 112, 350, 252):L(210, 252):C(210, 112, 90, 112, 90, 252)
    end },
  -- Silk: tighter curves and glove fingers
  { key = "silkhood", name = "Azure Silk Hood", tier = 3, gear = 7048, icon = "INV_Helmet_29",
    about = "The hood's long curve, then the opening around the face.",
    draw = function(P) P:M(340, 285):L(340, 210):C(345, 78, 230, 22, 150, 90):C(92, 140, 108, 232, 175, 268):C(215, 292, 282, 290, 302, 250):C(322, 212, 300, 162, 250, 150) end },
  { key = "silkband", name = "Silk Headband", tier = 3, gear = 7050, icon = "INV_Misc_Bandana_03",
    about = "Waves along the top edge, a turn, and waves back along the bottom.",
    draw = function(P)
      local fx, fy = wave(40, 510, 112, 34, 2.5)
      P:F(fx, fy, 0, 1, 140)
      P:Q(552, 150, 510, 188, 16)
      local gx, gy = wave(510, 40, 188, 34, 2.5)
      P:F(gx, function(t) return 188 - 34 * sin(t * 2.5 * 2 * pi) end, 0, 1, 140)
    end },
  { key = "silkgloves", name = "Azure Silk Gloves", tier = 3, gear = 4307, icon = "INV_Gauntlets_04",
    about = "A thumb and four fingers. Mind the pins between them.",
    draw = function(P)
      P:M(185, 285):L(185, 178):Q(118, 162, 118, 120):Q(130, 92, 168, 118):L(192, 140)
      P:L(196, 78):Q(216, 44, 236, 78):L(238, 128):Q(242, 140, 247, 128)
      P:L(249, 58):Q(271, 22, 293, 58):L(294, 126):Q(298, 138, 303, 126)
      P:L(304, 64):Q(326, 30, 348, 64):L(349, 130):Q(353, 142, 358, 130)
      P:L(359, 96):Q(377, 68, 395, 96):L(395, 285)
    end },
  -- Mageweave: sharp corners and more pins
  { key = "mageweavevest", name = "Black Mageweave Vest", tier = 4, gear = 9998, icon = "INV_Chest_Cloth_31",
    about = "A deep V at the neck and a pointed hem.",
    draw = function(P) P:M(130, 280):L(130, 120):L(190, 48):L(240, 48):L(280, 172):L(320, 48):L(370, 48):L(430, 120):L(430, 280):L(355, 248):L(280, 290):L(205, 248):L(148, 274) end },
  { key = "icycloak", name = "Icy Cloak", tier = 4, gear = 4327, icon = "INV_Misc_Cape_18",
    about = "A hem of icicles, long and short. Sharp points, sharp pins.",
    draw = function(P)
      P:M(150, 38):L(410, 38):L(470, 192)
      local x = 470
      for k = 1, 8 do
        P:L(x - 23.75, (k % 2 == 1) and 282 or 252):L(x - 47.5, 192)
        x = x - 47.5
      end
      P:L(146, 52)
    end },
  { key = "robeofpower", name = "Robe of Power", tier = 4, gear = 7054, icon = "INV_Chest_Cloth_21",
    about = "A long robe with wide sleeves. The longest of the Mageweave patterns.",
    draw = function(P) P:M(240, 30):L(320, 30):C(360, 40, 400, 62, 458, 120):L(500, 182):L(452, 202):L(402, 152):L(420, 285):L(140, 285):L(158, 152):L(108, 202):L(60, 182):L(102, 120):C(160, 62, 200, 40, 232, 32) end },
  -- Runecloth: loops and knots
  { key = "runeband", name = "Runecloth Headband", tier = 5, gear = 13866, icon = "INV_Misc_Bandana_01",
    about = "A band of looping spirals. Keep the loops round.",
    draw = function(P)
      local a, b, loops = 470 / (4 * 2 * pi), 44, 4
      P:F(function(t) return 45 + a * t - b * sin(t) end, function(t) return 150 + b * cos(t) end, 0, loops * 2 * pi, 220)
    end },
  { key = "runecloak", name = "Runecloth Cloak", tier = 5, gear = 13860, icon = "INV_Misc_Cape_17",
    about = "A rune knot that crosses itself. Stay on your own thread.",
    draw = function(P)
      P:F(function(t) return 280 + 150 * sin(3 * t) end, function(t) return 150 + 100 * sin(2 * t) end, 0, 2 * pi, 260)
    end },
  { key = "frostweave", name = "Frostweave Robe", tier = 5, gear = 13868, icon = "INV_Chest_Cloth_42",
    about = "A five-pointed frost star sewn in one line.",
    draw = function(P)
      for k = 0, 5 do
        local a = math.rad(-90 + k * 144)
        local x, y = 280 + 128 * cos(a), 156 + 128 * sin(a)
        if k == 0 then P:M(x, y) else P:L(x, y) end
      end
    end },
  -- specialization patterns (Tailoring 225)
  { key = "moonvest", name = "Mooncloth Vest", tier = 6, gear = 14138, icon = "INV_Fabric_MoonRag_01", spec = "mooncloth",
    color = { 0.72, 0.78, 0.92 }, chalk = { 0.22, 0.30, 0.62 },
    about = "Three crescent moons, Mooncloth Tailoring's mark.",
    draw = function(P)
      for i = 0, 2 do
        local cx = 110 + i * 170
        local tx, ty = cx + 55 * cos(math.rad(-60)), 150 + 55 * sin(math.rad(-60))
        if i == 0 then P:M(tx, ty) else P:L(tx, ty) end
        P:A(cx, 150, 55, 55, -60, -300, 40)
        P:A(cx + 26, 150, 44, 44, 103, 257, 32)
      end
    end },
  { key = "shadowmask", name = "Shadoweave Mask", tier = 6, gear = 10025, icon = "INV_Misc_Bandana_02", spec = "shadoweave",
    color = { 0.26, 0.18, 0.36 }, chalk = { 0.85, 0.65, 1 },
    about = "Sharp shadow runes in one line, Shadoweave Tailoring's mark.",
    draw = function(P) P:M(50, 226):L(96, 82):L(138, 226):L(178, 82):L(214, 150):L(252, 82):L(292, 226):L(330, 150):L(372, 226):L(418, 82):L(458, 226):L(508, 82) end },
  { key = "cindervest", name = "Cindercloth Vest", tier = 6, gear = 14042, icon = "INV_Chest_Cloth_25", spec = "spellfire",
    color = { 0.42, 0.14, 0.10 }, chalk = { 1, 0.80, 0.35 },
    about = "Tongues of flame, Spellfire Tailoring's mark.",
    draw = function(P)
      P:M(40, 262)
      local peaks = { { 95, 78 }, { 185, 40 }, { 280, 24 }, { 375, 52 }, { 465, 86 } }
      local x0 = 40
      for _, pk in ipairs(peaks) do
        local x, top = pk[1], pk[2]
        P:C(x0 + 10, 190, x - 34, top + 70, x, top)
        P:C(x + 12, top + 46, x + 2, 210, x + 46, 236)
        x0 = x + 46
      end
      P:L(520, 262)
    end },
}
PS.PATTERN_BY_KEY = {}
for i, p in ipairs(PS.PATTERNS) do p.index = i; PS.PATTERN_BY_KEY[p.key] = p end
function PS.TierPatterns(tier)
  local out = {}
  for _, p in ipairs(PS.PATTERNS) do if p.tier == tier then out[#out + 1] = p end end
  return out
end

-- the Embroidery Hoop's Monogram: your class crest, a shield and a chevron, sewn freehand in 20 s
PS.MONOGRAM = { key = "monogram", name = "Monogram", tier = 1, secs = 20, icon = "INV_Shield_06", monogram = true,
  color = { 0.36, 0.16, 0.20 }, chalk = { 1, 0.85, 0.40 },
  about = "Your class crest, sewn freehand over a velvet hoop.",
  draw = function(P) P:M(180, 40):L(380, 40):L(380, 150):C(380, 222, 322, 260, 280, 285):C(238, 260, 180, 222, 180, 150):L(180, 60):L(280, 170):L(372, 66) end }
PS.PATTERN_BY_KEY.monogram = PS.MONOGRAM
-- each cloth class sews its own crest: the same shield, then the class's mark inside it
local function shield(P) P:M(180, 40):L(380, 40):L(380, 150):C(380, 222, 322, 260, 280, 285):C(238, 260, 180, 222, 180, 150):L(180, 60) end
local function monogram(key, class, icon, crest, color, chalk, about, inner)
  local m = { key = key, name = "Monogram", tier = 1, secs = 20, icon = icon, monogram = true, class = class, crest = crest,
    color = color, chalk = chalk, about = about, draw = function(P) shield(P); inner(P) end }
  PS.PATTERN_BY_KEY[key] = m
  return m
end
PS.MONOGRAMS = {
  -- the Mage: a four-pointed arcane star, as on Arcane Intellect
  MAGE = monogram("monogram_mage", "MAGE", "Spell_Holy_MagicalSentry", "crest_mage", { 0.16, 0.20, 0.42 }, { 0.70, 0.90, 1 },
    "The Mage crest: an arcane star inside the shield, sewn freehand over a velvet hoop.",
    function(P) P:L(280, 98):L(293, 137):L(332, 150):L(293, 163):L(280, 202):L(267, 163):L(228, 150):L(267, 137):L(280, 104) end),
  -- the Priest: a halo and a ray of holy light
  PRIEST = monogram("monogram_priest", "PRIEST", "Spell_Holy_WordFortitude", "crest_priest", { 0.40, 0.34, 0.20 }, { 1, 0.96, 0.75 },
    "The Priest crest: a halo with a ray of holy light, sewn freehand over a velvet hoop.",
    function(P) P:L(280, 110):A(280, 148, 38, 38, -90, 270, 40):L(280, 232) end),
  -- the Warlock: fel horns over a shadow crown
  WARLOCK = monogram("monogram_warlock", "WARLOCK", "Spell_Shadow_ShadowBolt", "crest_warlock", { 0.22, 0.12, 0.28 }, { 0.65, 1, 0.45 },
    "The Warlock crest: fel horns over a shadow crown, sewn freehand over a velvet hoop.",
    function(P) P:L(212, 84):C(220, 172, 340, 172, 348, 84):L(318, 150):L(280, 118):L(242, 150) end),
}
PS.MONOGRAM.crest = "crest"
-- the Monogram of a class (a class without its own crest gets the shield and chevron)
function PS.MonogramFor(class)
  return PS.MONOGRAMS[type(class) == "string" and class:upper() or ""] or PS.MONOGRAM
end

---------------------------------------------------------------- geometry
local function resample(pts, step)
  local px, py, ps = {}, {}, {}
  if #pts == 0 then return px, py, ps end
  px[1], py[1], ps[1] = pts[1][1], pts[1][2], 0
  local acc, total = 0, 0
  local lx, ly = pts[1][1], pts[1][2]
  for i = 2, #pts do
    local x1, y1 = pts[i][1], pts[i][2]
    local dx, dy = x1 - lx, y1 - ly
    local len = sqrt(dx * dx + dy * dy)
    local pos = 0
    while len - pos >= step - acc do
      pos = pos + (step - acc)
      acc = 0
      local t = pos / len
      total = total + step
      px[#px + 1], py[#py + 1], ps[#ps + 1] = lx + dx * t, ly + dy * t, total
    end
    acc = acc + (len - pos)
    -- the segment's end becomes the next start (whatever was left of it counts on)
    lx, ly = x1, y1
    if i == #pts and acc > 0.01 then
      total = total + acc
      px[#px + 1], py[#py + 1], ps[#ps + 1] = x1, y1, total
    end
  end
  return px, py, ps
end

local function segDist(x, y, ax, ay, bx, by)
  local dx, dy = bx - ax, by - ay
  local l2 = dx * dx + dy * dy
  local t = 0
  if l2 > 0 then t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / l2)) end
  local qx, qy = ax + dx * t, ay + dy * t
  return sqrt((x - qx) ^ 2 + (y - qy) ^ 2), t
end

-- the smallest distance from (x, y) to the line, leaving out the stretch within `skip` of s0
local function minDistTo(geo, x, y, s0, skip)
  local best = math.huge
  local px, py, ps = geo.px, geo.py, geo.ps
  for i = 1, #px - 1 do
    if not (s0 and abs(ps[i] - s0) < skip) then
      local d = segDist(x, y, px[i], py[i], px[i + 1], py[i + 1])
      if d < best then best = d end
    end
  end
  return best
end
PS.MinDist = minDistTo

local function indexAt(ps, s)
  -- the last index whose length is <= s (binary search)
  local lo, hi = 1, #ps
  if s <= ps[1] then return 1 end
  if s >= ps[hi] then return hi end
  while hi - lo > 1 do
    local mid = floor((lo + hi) / 2)
    if ps[mid] <= s then lo = mid else hi = mid end
  end
  return lo
end
PS.IndexAt = indexAt

function PS.PointAt(geo, s)
  local ps = geo.ps
  local i = indexAt(ps, s)
  if i >= #ps then return geo.px[#ps], geo.py[#ps] end
  local t = (s - ps[i]) / max(1e-6, ps[i + 1] - ps[i])
  return geo.px[i] + (geo.px[i + 1] - geo.px[i]) * t, geo.py[i] + (geo.py[i + 1] - geo.py[i]) * t
end

-- the nearest point of the line within the length window [s0 - back, s0 + ahead]
function PS.Project(geo, x, y, s0, back, ahead)
  local ps, px, py = geo.ps, geo.px, geo.py
  local i0 = indexAt(ps, max(0, s0 - (back or PS.BACK)))
  local i1 = min(#ps - 1, indexAt(ps, s0 + (ahead or PS.AHEAD)) + 1)
  local bestD, bestS = math.huge, s0
  for i = i0, i1 do
    local d, t = segDist(x, y, px[i], py[i], px[i + 1], py[i + 1])
    if d < bestD - 1e-9 then bestD, bestS = d, ps[i] + (ps[i + 1] - ps[i]) * t end
  end
  return bestS, bestD
end

-- the turn at index i over k points either side: angle (radians) and side (+1 / -1)
local function turnAt(px, py, i, k)
  local a, b = max(1, i - k), min(#px, i + k)
  local ax, ay = px[i] - px[a], py[i] - py[a]
  local bx, by = px[b] - px[i], py[b] - py[i]
  local la, lb = sqrt(ax * ax + ay * ay), sqrt(bx * bx + by * by)
  if la < 1e-6 or lb < 1e-6 then return 0, 1, 0, 0 end
  local dot = (ax * bx + ay * by) / (la * lb)
  local cross = ax * by - ay * bx
  local ang = math.acos(max(-1, min(1, dot)))
  -- the inside of the turn: the bisector of the two directions, pointing into the bend
  local ix, iy = -ax / la + bx / lb, -ay / la + by / lb
  local il = sqrt(ix * ix + iy * iy)
  if il < 1e-6 then ix, iy, il = -ay, ax, la end
  return ang, cross >= 0 and 1 or -1, ix / il, iy / il
end

local GEO = {}
PS.GEO_CACHE = GEO
-- mirror: the pattern shrunk into the left half of the cloth (the twin needle sews the right half)
function PS.Geometry(key, mirror)
  local ck = key .. (mirror and "|m" or "")
  if GEO[ck] then return GEO[ck] end
  local p = PS.PATTERN_BY_KEY[key]
  if not p then return nil end
  local tier = PS.TIERS[p.tier] or PS.TIERS[1]
  local P = newPath()
  p.draw(P)
  local pts = P.pts
  local scale = 1
  if mirror then
    scale = 0.5
    local out = {}
    for i, q in ipairs(pts) do out[i] = { 16 + q[1] * 0.46, 75 + q[2] * scale } end
    pts = out
  end
  local px, py, ps = resample(pts, 3)
  local geo = { key = key, px = px, py = py, ps = ps, len = ps[#ps] or 0, mirror = mirror and true or false,
    step = PS.STEP * scale, scale = scale, tier = p.tier, pins = {}, glints = {} }
  -- the clock: the line's length at the tier's pace, 25 to 40 seconds (a Monogram: 20)
  local full = geo.len / scale
  geo.secs = p.secs or max(25, min(40, floor(full / tier.speed + 0.5)))
  -- glints: fixed spots along the line, spread evenly with a little fixed jitter
  local ng = tier.glints + (p.monogram and 2 or 0)
  for k = 1, ng do
    local h = TCF.PG and TCF.PG.Hash and TCF.PG.Hash(key, k) or (k * 7919)
    local jitter = ((h % 1000) / 1000 - 0.5) * 0.4
    local s = geo.len * (k - 0.5 + jitter) / ng
    geo.glints[k] = { s = max(geo.len * 0.04, min(geo.len * 0.97, s)), k = k }
  end
  -- pins: inside the sharpest bends, far enough from every part of the line that only a
  -- shortcut touches them
  local want = (p.monogram and 0) or tier.pins
  if want > 0 then
    local cands = {}
    local k = 4
    for i = 1 + k, #px - k do
      local ang, _, ix, iy = turnAt(px, py, i, k)
      if ang > math.rad(40) then cands[#cands + 1] = { i = i, ang = ang, ix = ix, iy = iy } end
    end
    table.sort(cands, function(a, b) if abs(a.ang - b.ang) > 1e-6 then return a.ang > b.ang end return a.i < b.i end)
    local clear = (tier.green + 5) * scale
    for _, c in ipairs(cands) do
      if #geo.pins >= want then break end
      local s = ps[c.i]
      local ok = s > 30 * scale and s < geo.len - 20 * scale
      for _, q in ipairs(geo.pins) do if abs(q.s - s) < 70 * scale then ok = false end end
      if ok then
        -- walk into the bend until the pin is clear of every part of the line
        local placed
        local d = (tier.green + 7) * scale
        while d <= 60 * scale do
          local x, y = px[c.i] + c.ix * d, py[c.i] + c.iy * d
          if x > 8 and y > 8 and x < PS.CW - 8 and y < PS.CH - 8 and minDistTo(geo, x, y) >= clear then placed = { x = x, y = y, s = s }; break end
          d = d + 2 * scale
        end
        if placed then geo.pins[#geo.pins + 1] = placed end
      end
    end
    -- a smooth line has few sharp bends: the rest go beside it, spread along its length
    local tries = 0
    while #geo.pins < want and tries < 24 do
      tries = tries + 1
      local h = TCF.PG and TCF.PG.Hash and TCF.PG.Hash(key, "pin", tries) or (tries * 7919)
      local s = geo.len * (0.1 + 0.8 * ((tries * 0.618 + (h % 100) / 1000) % 1))
      local i = indexAt(ps, s)
      local j = min(#px, i + 2)
      local i0 = max(1, i - 2)
      local tx, ty = px[j] - px[i0], py[j] - py[i0]
      local tl = sqrt(tx * tx + ty * ty)
      local ok = tl > 1e-6 and s > 30 * scale and s < geo.len - 20 * scale
      for _, q in ipairs(geo.pins) do if abs(q.s - s) < 70 * scale then ok = false end end
      if ok then
        local nx, ny = -ty / tl, tx / tl
        local side = (h % 2 == 0) and 1 or -1
        local placed
        for _, sd in ipairs({ side, -side }) do
          local d = (tier.green + 9) * scale
          while not placed and d <= 40 * scale do
            local x, y = px[i] + nx * d * sd, py[i] + ny * d * sd
            if x > 8 and y > 8 and x < PS.CW - 8 and y < PS.CH - 8 and minDistTo(geo, x, y) >= clear then placed = { x = x, y = y, s = s } end
            d = d + 2 * scale
          end
          if placed then break end
        end
        if placed then geo.pins[#geo.pins + 1] = placed end
      end
    end
  end
  GEO[ck] = geo
  return geo
end

---------------------------------------------------------------- the seam (one round's sewing)
-- PS.NewSeam(key, opts) -> seam. opts: green, gold (band half-widths, cloth units, before the mirror
-- scale), mirror (true: the Twin Needle, both halves), lens (Glint Lens level), chains (true: glints
-- back to back pay more), secs (the clock).
--   seam:Grab(x, y) -> ok   press on the needle (the start, or the last stitch) to pick it up
--   seam:Move(x, y) -> list of new stitches { x, y, d, c ("g" green, "y" gold, "r" red), glint }
--   seam:Release()           let go: the needle stays at the last stitch
--   seam:Step(dt) -> "time" when the clock runs out
--   seam:Done() -> bool      the whole line is sewn, or the clock ran out
--   seam:Result() -> r       counts and the score (0-1); see below
--   seam.events              a list the UI empties: { kind = "prick" | "glint" | "miss" | "lost" | "streak", ... }
local Seam = {}
Seam.__index = Seam
PS.Seam = Seam
function PS.NewSeam(key, opts)
  opts = opts or {}
  local geo = PS.Geometry(key, opts.mirror)
  if not geo then return nil end
  local sc = geo.scale
  local tier = PS.TIERS[geo.tier]
  local green = (opts.green or tier.green) * sc
  local gold = green + (opts.gold or tier.gold) * sc
  local sx, sy = geo.px[1], geo.py[1]
  local seam = setmetatable({
    key = key, geo = geo, green = green, gold = gold, lost = PS.LOST * sc,
    secs = opts.secs or geo.secs, t = 0, started = false, holding = false, over = false,
    s = 0, nx = sx, ny = sy, lx = sx, ly = sy,   -- progress, needle, last stitch
    G = 0, Y = 0, R = 0, pricks = 0, glintsHit = 0, glintVal = 0, chain = 0, chainBest = 0,
    streak = 0, streakBest = 0, stitches = {}, events = {},
    gi = 1, lens = opts.lens or 0, chains = opts.chains and true or false,
    pinCool = {}, lostT = 0,
  }, Seam)
  return seam
end

-- the needle as drawn (UI_PatternStitch.lua): its tip on the last stitch, its eye up and to the right
PS.NEEDLE_REACH, PS.NEEDLE_GRAB = 32, 12
local function nearNeedle(x, y, tx, ty)
  -- distance from (x, y) to the needle's shaft, from the tip (tx, ty) to the eye (y down)
  local ex, ey = tx + PS.NEEDLE_REACH, ty - PS.NEEDLE_REACH
  local vx, vy = ex - tx, ey - ty
  local t = ((x - tx) * vx + (y - ty) * vy) / (vx * vx + vy * vy)
  t = max(0, min(1, t))
  local dx, dy = x - (tx + vx * t), y - (ty + vy * t)
  return dx * dx + dy * dy <= PS.NEEDLE_GRAB * PS.NEEDLE_GRAB
end
function Seam:Grab(x, y)
  if self.over then return false end
  local r = 22 * max(0.7, self.geo.scale)
  if (x - self.lx) ^ 2 + (y - self.ly) ^ 2 <= r * r or nearNeedle(x, y, self.lx, self.ly) then
    self.holding, self.started = true, true
    self.nx, self.ny = x, y
    return true
  end
  return false
end
function Seam:Release() self.holding = false; self.nx, self.ny = self.lx, self.ly end
function Seam:Left() return max(0, self.secs - self.t) end
function Seam:Done() return self.over end

function Seam:Step(dt)
  if self.over or not self.started then return nil end
  self.t = self.t + max(0, dt or 0)
  for k, v in pairs(self.pinCool) do self.pinCool[k] = v - dt; if self.pinCool[k] <= 0 then self.pinCool[k] = nil end end
  if self.t >= self.secs then self.over, self.why = true, "time"; return "time" end
  return nil
end

local function chainMult(c)
  if c <= 1 then return 1 elseif c == 2 then return 1.5 elseif c == 3 then return 2 end
  return 3
end
PS.ChainMult = chainMult

-- one stitch at (x, y) with distance d to the line, at length s
function Seam:lay(x, y, d, s, out)
  local c
  if d <= self.green then c = "g"; self.G = self.G + 1; self.streak = self.streak + 1
    if self.streak % 10 == 0 then self.events[#self.events + 1] = { kind = "streak", n = self.streak, x = x, y = y } end
  elseif d <= self.gold then c = "y"; self.Y = self.Y + 1
  else c = "r"; self.R = self.R + 1; self.streak = 0 end
  if self.streak > self.streakBest then self.streakBest = self.streak end
  local st = { x = x, y = y, d = d, c = c, s = s, px = self.lx, py = self.ly }
  -- glints: a green or gold stitch sews through one close by along the line; passing it misses it
  local gl = self.geo.glints
  while self.gi <= #gl do
    local g = gl[self.gi]
    local gr = PS.GLINT_R * self.geo.scale
    if s >= g.s - gr and s <= g.s + gr and c ~= "r" then
      self.chain = self.chain + 1
      local mult = self.chains and chainMult(self.chain) or 1
      local val = (5 + 5 * self.lens) * mult
      self.glintVal = self.glintVal + val
      self.glintsHit = self.glintsHit + 1
      if self.chain > self.chainBest then self.chainBest = self.chain end
      st.glint = g.k
      self.events[#self.events + 1] = { kind = "glint", k = g.k, chain = self.chain, mult = mult, val = val, x = x, y = y }
      self.gi = self.gi + 1
      break
    elseif s > g.s + gr then
      self.chain = 0
      self.events[#self.events + 1] = { kind = "miss", k = g.k }
      self.gi = self.gi + 1
    else break end
  end
  self.stitches[#self.stitches + 1] = st
  out[#out + 1] = st
  self.lx, self.ly = x, y
  return st
end

function Seam:Move(x, y)
  local out = {}
  if self.over or not self.holding then return out end
  self.nx, self.ny = x, y
  -- pins prick the cat's paw: the streak breaks (each pin at most once a second)
  for i, pin in ipairs(self.geo.pins) do
    if not self.pinCool[i] and (x - pin.x) ^ 2 + (y - pin.y) ^ 2 <= (PS.PIN_R * max(0.7, self.geo.scale)) ^ 2 then
      self.pinCool[i] = 1.0
      self.pricks = self.pricks + 1
      self.streak = 0
      self.events[#self.events + 1] = { kind = "prick", x = pin.x, y = pin.y, pin = i }
    end
  end
  local s, d = PS.Project(self.geo, x, y, self.s, PS.BACK * self.geo.scale, PS.AHEAD * self.geo.scale)
  if d > self.lost then
    self.events[#self.events + 1] = { kind = "lost" }
    return out
  end
  local step = self.geo.step
  local finish = s >= self.geo.len - step * 0.6
  if s >= self.s + step or (finish and s > self.s + step * 0.3) then
    -- moved forward: a stitch for every step, spread between the last stitch and the needle
    local n = max(1, floor((s - self.s) / step + (finish and 0.7 or 0)))
    local x0, y0, s0 = self.lx, self.ly, self.s
    local per = (s - s0) / n
    for k = 1, n do
      local t = k / n
      local qx, qy = x0 + (x - x0) * t, y0 + (y - y0) * t
      local qs = finish and (s0 + per * k) or (s0 + step * k)
      local _, qd = PS.Project(self.geo, qx, qy, qs, step, step)
      self:lay(qx, qy, qd, qs, out)
    end
    self.s = finish and s or (s0 + step * n)
    if finish then
      self.over, self.why = true, "done"
      -- glints left at the very end count as missed
      while self.gi <= #self.geo.glints do self.events[#self.events + 1] = { kind = "miss", k = self.geo.glints[self.gi].k }; self.gi = self.gi + 1; self.chain = 0 end
    end
  end
  return out
end

-- counts and the score: completion (0-1), accuracy (green 1, gold 0.6, red 0), the time bonus,
-- pin pricks. score = completion^2 x (0.85 accuracy + 0.15 time bonus) - 0.03 a prick
function Seam:Result()
  local total = self.G + self.Y + self.R
  local acc = total > 0 and (self.G + 0.6 * self.Y) / total or 0
  local done = self.geo.len > 0 and min(1, self.s / max(1, self.geo.len - self.geo.step * 0.6)) or 0
  local tleft = self:Left() / max(1, self.secs)
  local tb = min(1, tleft * 2.5)
  if done < 1 then tb = 0 end
  local score = done * done * (0.85 * acc + 0.15 * tb) - 0.03 * self.pricks
  score = max(0, min(1, score))
  return { G = self.G, Y = self.Y, R = self.R, total = total, accuracy = acc, completion = done, timeLeft = self:Left(),
    timeBonus = tb, pricks = self.pricks, glintsHit = self.glintsHit, glints = #self.geo.glints, glintVal = self.glintVal,
    chainBest = self.chainBest, streakBest = self.streakBest, score = score, key = self.key, mirror = self.geo.mirror }
end

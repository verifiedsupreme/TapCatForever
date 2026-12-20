-- TapCatForever: the Fargodeep Claim's screen (1.9.0, milestone M2). Mine.lua holds every rule; this file
-- only draws the mine and reads the miner's events (M:PopEvents()), it never decides one.
-- UI_MinePanel.lua adds the side panel, the haul bar, the compact HUD, the Map, the first-time cards and
-- hints, the Professions header sign and /tcf mine.
--
-- The view is a takeover (UI_MineKit.lua) that covers the window like the Casino. Inside it, the root
-- (870 x 482): the playfield (640 x 400, 16 columns x 10 rows of 40 px, clipped) with the hover readout
-- under it (640 x 18), the side panel (214 x 418) on the right and the haul bar (870 x 60) along the
-- bottom. In the compact window the side panel folds into a HUD row over the playfield, which is
-- scaled to the width.
-- Drawing: 17 x 11 cell slots of pooled textures (decor, block, crack, glint, ore sight and (1.9.1) the dark in four
-- half-cell squares), anchored ONCE to one
-- `grid` frame. Looking around moves only that frame (one SetPoint a frame); a new top-left cell
-- re-skins the slots (cached, so only changed textures are touched), and so does the cat stepping into
-- a new cell or the mine changing. Only the visible window of the mine is ever looked at. The cat,
-- its pick, the light, the glints, particles, floats and flying drops are the only things updated every
-- frame ((1.9.1) the helmet lamp's light too, UM.Light), and none of it makes a table, a string or a frame.
local ADDON, TCF = ...
local floor, ceil, min, max, abs, sqrt = math.floor, math.ceil, math.min, math.max, math.abs, math.sqrt
local sin, pi, rad, random = math.sin, math.pi, math.rad, math.random

TCF.UI = TCF.UI or {}
local UM = TCF.UI.MINE or {}
TCF.UI.MINE = UM
local MK = TCF.UI.MK
local MN = TCF.MINE
local ART = TCF.ART_PATH .. "mine\\"
UM.ART = ART

local CELL, COLS, ROWS = 40, 16, 10
local SC, SR = COLS + 1, ROWS + 1
-- (1.9.1) the dark is drawn in half cells: HW x HH of them over the slots
local HALF, HW, HH = CELL / 2, 2 * SC, 2 * SR
local FIELD_W, FIELD_H, STATUS_H = 640, 400, 18
local CAM_MIN = -4
UM.CELL, UM.COLS, UM.ROWS, UM.SC, UM.SR, UM.CAM_MIN = CELL, COLS, ROWS, SC, SR, CAM_MIN
UM.FIELD_W, UM.FIELD_H, UM.STATUS_H = FIELD_W, FIELD_H, STATUS_H
UM.ROOT_W, UM.ROOT_H = 870, 482
UM.PANEL = { x = 656, y = 0, w = 214, h = FIELD_H + STATUS_H }
UM.HAUL = { y = FIELD_H + STATUS_H + 4, h = 60 }
UM.HUD_H = 40
UM.COMPACT_SCALE = 870 / FIELD_W
UM.SIGN_COL = MN.MOUTH_COL - 1   -- the claim's signpost beside the mouth
-- (v2, step 4) the Firelord's Seal (the Molten Core's landmark, MN.LANDMARKS: seal = true): the sleeping Firelord
-- is FIRELORD_CELLS cells square, centred FIRELORD_COL cells into the room, over its still lava pool
for _, lm in ipairs(MN.LANDMARKS) do if lm.seal then UM.sealRoom = lm end end
UM.FIRELORD_CELLS, UM.FIRELORD_COL = 5.5, 8

---------------------------------------------------------------- art layout (tools/make_mine_art.py)
-- tiles_<layer>.tga: 8 x 8 cells of 64 px in this order (block key, variants)
UM.ATLAS = {
  [1] = { { "dirt", 4 }, { "clay", 2 }, { "gravel", 2 }, { "roots", 2 }, { "grass", 2 }, { "o_copper", 2 }, { "g_malachite", 1 },
          { "chest", 1 }, { "fill", 2 } },
  [2] = { { "sandstone", 4 }, { "clay", 2 }, { "gravel", 2 }, { "o_copper", 2 }, { "o_tin", 2 }, { "g_malachite", 1 }, { "g_tigerseye", 1 },
          { "chest", 1 }, { "s_coal", 2 } },
  [3] = { { "stone", 4 }, { "o_tin", 2 }, { "o_silver", 2 }, { "o_copper", 2 }, { "g_shadowgem", 1 }, { "g_mossagate", 1 }, { "g_moonstone", 1 },
          { "chest", 1 }, { "s_coal", 2 }, { "s_salt", 2 } },
  [4] = { { "granite", 4 }, { "o_iron", 2 }, { "o_gold", 2 }, { "o_tin", 2 }, { "g_jade", 1 }, { "g_citrine", 1 }, { "g_moonstone", 1 },
          { "r_blackdiamond", 1 }, { "chest", 1 }, { "s_coal", 2 } },
  [5] = { { "slate", 4 }, { "o_mithril", 2 }, { "o_truesilver", 2 }, { "o_gold", 2 }, { "g_aquamarine", 1 }, { "g_citrine", 1 },
          { "r_blackdiamond", 1 }, { "r_starruby", 1 }, { "chest", 1 }, { "s_coal", 2 } },
  [6] = { { "basalt", 4 }, { "o_thorium", 2 }, { "o_truesilver", 2 }, { "o_arcane", 2 }, { "g_opal", 1 }, { "g_emerald", 1 },
          { "g_sapphire", 1 }, { "g_diamond", 1 }, { "r_blackdiamond", 1 }, { "r_starruby", 1 }, { "chest", 1 }, { "s_brimstone", 2 } },
  [7] = { { "blackrock", 4 }, { "o_darkiron", 2 }, { "o_thorium", 2 }, { "g_diamond", 1 }, { "g_emerald", 1 }, { "g_sapphire", 1 },
          { "r_blackdiamond", 1 }, { "r_starruby", 1 }, { "r_bloodmountain", 1 }, { "chest", 1 }, { "s_brimstone", 2 } },
  -- (v2, step 4) the Magma Halls and the Molten Core (the old Deepdelve tiles_8 and tiles_9)
  [8] = { { "magmarock", 4 }, { "o_sulfuron", 2 }, { "o_darkiron", 2 }, { "g_fierycore", 1 }, { "chest", 1 }, { "s_brimstone", 2 } },
  [9] = { { "corerock", 4 }, { "o_elementium", 2 }, { "o_sulfuron", 2 }, { "g_lavacore", 1 }, { "chest", 1 }, { "s_coal", 2 } },
}
-- (v2, step 5) the Deeps' five themes: tiles_d1..d5 (recoloured, tools/make_mine_art.py --deeps), atlases 10..14 (a Deep
-- layer's tiles field); from the second time round a theme's cells and wall take the layer's deeper tint
for t, T in ipairs(MN.DEEP_THEMES) do
  UM.ATLAS[9 + t] = { { "d_" .. T.key, 4 }, { "o_" .. T.key, 2 }, { T.carry, 2 }, { "g_" .. T.key, 1 }, { "chest", 1 }, { "s_coal", 2 } }
end
-- props.tga: 4 x 4 cells of 64 px
UM.PROPS = { "ladder", "bedrock", "hover", "dot", "glint", "candle", "lantern", "tent", "signpost", "dash", "lampglow", "pin", "marker",
             -- (v2, steps 8 and 10) the cart track, a Cart Stop, Claim Town's cobbled street (UI_MineTown.lua)
             "rail", "cartstop", "street" }
-- liquid.tga: 8 x 2 cells of 64 px (two frames each: water, the water's top, lava, the lava's top)
UM.LIQUID = { water = 0, waterTop = 2, lava = 4, lavaTop = 6 }
UM.TEXTURES = { "tiles_1", "tiles_2", "tiles_3", "tiles_4", "tiles_5", "tiles_6", "tiles_7", "tiles_8", "tiles_9", "wall_1", "wall_2",
                "wall_3", "wall_4", "wall_5", "wall_6", "wall_7", "wall_8", "wall_9", "wall_10", "firelord", "props", "cracks", "liquid",
                "sky", "camp_build", "decor", "cat_helm", "pick_handle", "pick_head", "glow", "ring", "particles", "dig_ring",
                "tiles_d1", "tiles_d2", "tiles_d3", "tiles_d4", "tiles_d5", "wall_d1", "wall_d2", "wall_d3", "wall_d4", "wall_d5",
                "pick_edge", "pick_runes", "pick_stars",
                -- (1.9.1) the scrolling background (tools/mine_backdrop_art.py)
                "far_1", "far_2", "far_3", "far_4", "far_5", "far_6", "far_7", "far_8", "far_9",
                "far_d1", "far_d2", "far_d3", "far_d4", "far_d5", "sky_far", "sky_near", "backdeco",
                -- (1.9.1, M7) the ladder each crafting profession makes (tools/mine_ladder_art.py)
                "ladders" }

local cellCoords = MK.CellCoords
local TILE_TC, PROP_TC, PROP_I, LIQ_TC = {}, {}, {}, {}
for i = 0, 63 do TILE_TC[i] = cellCoords(i, 8, 8, 64) end
for i, name in ipairs(UM.PROPS) do PROP_TC[name] = cellCoords(i - 1, 4, 4, 64); PROP_I[name] = i - 1 end
for i = 0, 15 do LIQ_TC[i] = cellCoords(i, 8, 2, 64) end
-- (1.9.1, M7) ladders.tga: 4 x 1 cells of 64 px (MN.LADDER_KINDS' cell)
local LADDER_TC = {}
for i = 0, 3 do LADDER_TC[i] = cellCoords(i, 4, 1, 64) end
UM.LADDER_TC = LADDER_TC
local CRACK_TC = { cellCoords(0, 4, 1, 64), cellCoords(1, 4, 1, 64), cellCoords(2, 4, 1, 64) }
-- (v2) dig_ring.tga: 4 x 4 frames of 64 px, frame k the ring filled k / 15 (tools/make_mine_art.py)
local RING_TC = {}
for k = 0, 15 do RING_TC[k] = cellCoords(k, 4, 4, 64) end
UM.PROP_TC, UM.TILE_TC, UM.LIQ_TC, UM.CRACK_TC, UM.RING_TC, UM.PROP_I = PROP_TC, TILE_TC, LIQ_TC, CRACK_TC, RING_TC, PROP_I

-- block id -> { [layer] = list of cells }; HOME[id] = the first layer whose atlas has it
local TILE, HOME = {}, {}
UM.TILE, UM.HOME = TILE, HOME
local function buildTiles()
  for L, list in pairs(UM.ATLAS) do
    local i = 0
    for _, e in ipairs(list) do
      local id = MN.B[e[1]]
      local cells = {}
      for _ = 1, e[2] do cells[#cells + 1] = i; i = i + 1 end
      if id then
        TILE[id] = TILE[id] or {}
        TILE[id][L] = cells
        if not HOME[id] or L < HOME[id] then HOME[id] = L end
      end
    end
  end
end
buildTiles()

-- the files a slot's look comes from (an index, so a slot compares numbers)
-- (v2, step 5) the Deeps' atlases are files 10..14 (a Deep layer's tiles), then the props and the liquids
-- (1.9.1, M7) then the ladders
local FILES = { "tiles_1", "tiles_2", "tiles_3", "tiles_4", "tiles_5", "tiles_6", "tiles_7", "tiles_8", "tiles_9",
                "tiles_d1", "tiles_d2", "tiles_d3", "tiles_d4", "tiles_d5", "props", "liquid", "ladders" }
local F_PROPS, F_LIQ, F_LADDERS = 15, 16, 17
UM.FILES, UM.F_PROPS, UM.F_LIQ, UM.F_LADDERS = FILES, F_PROPS, F_LIQ, F_LADDERS
local WALL_FILE = {}
for i = 1, #MN.LAYERS do WALL_FILE[i] = "wall_" .. i end
local LAYER_ROCK = {}
for i, L in ipairs(MN.LAYERS) do LAYER_ROCK[i] = MN.B[L.rock[1][1]] end
local NAMED = MN.NAMED
-- (v2, step 5) a layer's atlas (its tiles: the named layers their own, a Deep its theme's), wall file, plain rock
-- and tint (nil: none; a Deep from the second time round)
local function atlasOf(L) if L <= NAMED then return L end local lay = MN.Layer(L); return lay and lay.tiles or 1 end
local function wallOf(L)
  if L <= NAMED then return WALL_FILE[L] or "wall_1" end
  local lay = MN.Layer(L)
  return lay and ("wall_d" .. lay.theme) or "wall_1"
end
-- (1.9.1) a layer's far layer (the picture behind its wall's openings) and its decor theme (1..9 the named layers,
-- 10..14 the Deep themes: tools/mine_backdrop_art.py's THEMES)
local function farOf(L)
  if L <= NAMED then return "far_" .. L end
  local lay = MN.Layer(L)
  return lay and ("far_d" .. lay.theme) or "far_1"
end
local function themeOf(L)
  if L <= NAMED then return L end
  local lay = MN.Layer(L)
  return lay and (NAMED + lay.theme) or 1
end
UM.FarOf, UM.ThemeOf = farOf, themeOf
local function rockOf(L)
  if L <= NAMED then return LAYER_ROCK[L] end
  local lay = MN.Layer(L)
  return lay and MN.DEEP_THEMES[lay.theme].rockId
end
local function tintOf(L)
  if L <= NAMED then return nil end
  local lay = MN.Layer(L)
  return lay and lay.round > 1 and lay.tint or nil
end
UM.AtlasOf, UM.WallOf, UM.TintOf = atlasOf, wallOf, tintOf
local SHOWS_LIT = { ore = true, gem = true, rare = true, chest = true }
UM.SHOWS_LIT = SHOWS_LIT

local function level(f, parent, plus) MK.Level(f, parent, plus) end
local function variant(r, c, n)
  if n <= 1 then return 1 end
  return (r * 7919 + c * 104729 + floor(r / 3) * 31) % n + 1
end

---------------------------------------------------------------- what a cell shows
-- -> key (a number: the file x 1000 + the cell), file index, coords, alpha, liquid cell; nil: nothing
-- (open tunnel: the back wall shows). lit: ore, gems, rare nodes and chests show only in the light;
-- in the dark they look like the layer's rock.
function UM.Look(cl, r, c, id, lit, L)
  if id == 0 then
    if r == MN.SURFACE then
      -- (the camp's buildings and decor are drawn over the surface by UI_MineCamp.lua)
      if c == UM.SIGN_COL then return F_PROPS * 1000 + PROP_I.signpost, F_PROPS, PROP_TC.signpost end
      return nil
    end
    if r < 0 then return nil end
    local code = cl:Item(r, c)
    if code == "c" then return F_PROPS * 1000 + PROP_I.candle, F_PROPS, PROP_TC.candle end
    if code == "n" then return F_PROPS * 1000 + PROP_I.lantern, F_PROPS, PROP_TC.lantern end
    -- (v2, step 8) a Cart Stop: the ore cart on its rail and its sign
    if code == "s" then return F_PROPS * 1000 + PROP_I.cartstop, F_PROPS, PROP_TC.cartstop end
    -- (1.9.1, M7) a ladder: the one the cat in the mine makes (rope, rawhide or copper rungs)
    if cl:Ladder(r, c) then
      local k = MN.LadderKind(TCF).cell
      return F_LADDERS * 1000 + k, F_LADDERS, LADDER_TC[k]
    end
    -- (1.9.1) a candle the kobolds left burning in their burrow
    if UM.FIXED_LAMP[r * 2097152 + (c + 1048576)] then return F_PROPS * 1000 + PROP_I.candle, F_PROPS, PROP_TC.candle end
    return nil
  end
  local d = MN.BLOCKS[id]
  if not d then return nil end
  local kind = d.kind
  if kind == "bedrock" then return F_PROPS * 1000 + PROP_I.bedrock, F_PROPS, PROP_TC.bedrock end
  if kind == "water" or kind == "lava" then
    local top = cl:Cell(r - 1, c) ~= id
    local cell = UM.LIQUID[kind .. (top and "Top" or "")]
    return F_LIQ * 1000 + cell, F_LIQ, LIQ_TC[cell], kind == "water" and 0.78 or 1, cell
  end
  if not lit and SHOWS_LIT[kind] then id = rockOf(L) or id end
  local tiles = TILE[id]
  if not tiles then return F_PROPS * 1000 + PROP_I.bedrock, F_PROPS, PROP_TC.bedrock end
  local f = atlasOf(L)
  local cells = tiles[f]
  if not cells then f = HOME[id]; cells = tiles[f] end
  local k = cells[variant(r, c, #cells)]
  -- (v2, step 5) a Deep's tiles take its tint from the second time its theme comes round
  return f * 1000 + k, f, TILE_TC[k], nil, nil, f >= 10 and f <= 14 and tintOf(L) or nil
end

---------------------------------------------------------------- sounds (throttled: held digging never machine-guns)
UM.SOUND_GAP = { click = 0.12, loot = 0.2, rare = 0.5, ach = 1 }
UM.soundAt = {}
function UM.Sound(kind)
  local now = GetTime and GetTime() or 0
  local last = UM.soundAt[kind]
  if last and now - last < (UM.SOUND_GAP[kind] or 0.1) - 1e-6 then return false end
  UM.soundAt[kind] = now
  TCF:PlaySound(kind)
  return true
end

---------------------------------------------------------------- the playfield (made once)
function UM.BuildField(v)
  local root = CreateFrame("Frame", nil, v)
  root:SetSize(UM.ROOT_W, UM.ROOT_H); root:SetPoint("TOPLEFT", 9, -6)
  v.root = root
  -- the playfield and the readout under it (scaled together in the compact window)
  local holder = CreateFrame("Frame", nil, root)
  holder:SetSize(FIELD_W, FIELD_H + STATUS_H); holder:SetPoint("TOPLEFT", 0, 0)
  v.holder = holder
  local field = CreateFrame("Frame", nil, holder)
  field:SetSize(FIELD_W, FIELD_H); field:SetPoint("TOPLEFT", holder, "TOPLEFT", 0, 0)
  v.field = field
  v.clips = MK.Clip(field)
  local bg = field:CreateTexture(nil, "BACKGROUND", nil, -2); bg:SetAllPoints(); bg:SetColorTexture(0.05, 0.035, 0.03, 1)
  -- (1.9.1) the far layer: the cave behind the wall's openings, at half the camera's speed (UM.PlaceBackdrop)
  local far = field:CreateTexture(nil, "BACKGROUND", nil, -1); far:SetAllPoints()
  far:SetTexture(ART .. "far_1", "REPEAT", "REPEAT"); far:SetVertexColor(UM.FAR_DIM, UM.FAR_DIM, UM.FAR_DIM)
  v.far, v.farFile = far, "far_1"
  -- the back wall: one repeat-wrapped texture over the playfield, locked to the cells (UM.PlaceBackdrop)
  local wall = field:CreateTexture(nil, "BACKGROUND", nil, 0); wall:SetAllPoints()
  wall:SetTexture(ART .. "wall_1", "REPEAT", "REPEAT"); wall:SetVertexColor(UM.WALL_DIM[1], UM.WALL_DIM[2], UM.WALL_DIM[3])
  v.wall, v.wallFile = wall, "wall_1"
  -- (1.9.1) the sky over the grass: its colour, then the far hills (a quarter of the camera's speed) and the near
  -- hills (half), on the grass line, placed from the camera every frame (UM.PlaceBackdrop)
  local skyFill = field:CreateTexture(nil, "BACKGROUND", nil, 1)
  skyFill:SetColorTexture(UM.SKY_TOP[1], UM.SKY_TOP[2], UM.SKY_TOP[3], 1); skyFill:Hide()
  local skyFar = field:CreateTexture(nil, "BACKGROUND", nil, 2); skyFar:SetTexture(ART .. "sky_far", "REPEAT", "CLAMP"); skyFar:Hide()
  local skyNear = field:CreateTexture(nil, "BACKGROUND", nil, 3); skyNear:SetTexture(ART .. "sky_near", "REPEAT", "CLAMP"); skyNear:Hide()
  v.skyFill, v.skyFar, v.skyNear = skyFill, skyFar, skyNear
  -- the grid every cell rides on, and behind its cells the next layer's wall
  local grid = CreateFrame("Frame", nil, field)
  grid:SetSize(SC * CELL, SR * CELL); grid:SetPoint("TOPLEFT", field, "TOPLEFT", 0, 0)
  level(grid, field, 2)
  v.grid = grid
  local back = CreateFrame("Frame", nil, field)
  back:SetAllPoints(grid); level(back, field, 1)
  v.backLayer = back
  -- (1.9.1) the next layer's far layer behind its wall (placed from the camera every frame)
  local far2 = back:CreateTexture(nil, "BACKGROUND", nil, 0); far2:SetVertexColor(UM.FAR_DIM, UM.FAR_DIM, UM.FAR_DIM); far2:Hide()
  v.far2 = far2
  local wall2 = back:CreateTexture(nil, "BACKGROUND", nil, 1); wall2:SetVertexColor(UM.WALL_DIM[1], UM.WALL_DIM[2], UM.WALL_DIM[3]); wall2:Hide()
  v.wall2 = wall2
  -- (v2, step 4) the Firelord's Seal: its room's lavafall wall (the old wall_10) and the Firelord asleep over the
  -- pool (the old ragnaros.tga with his eyes shut, tools/make_mine_art.py), behind the cells so the lava hides
  -- his waist. Made once, shown only while the room is in view
  local sealWall = back:CreateTexture(nil, "BACKGROUND", nil, 3); sealWall:SetTexture(ART .. "wall_10", "REPEAT", "REPEAT")
  sealWall:SetVertexColor(0.75, 0.72, 0.72); sealWall:Hide()
  local firelord = back:CreateTexture(nil, "ARTWORK", nil, 0); firelord:SetTexture(ART .. "firelord"); firelord:Hide()
  v.sealWall, v.firelord = sealWall, firelord
  -- the cell slots: 17 x 11 x 7 textures, made once, anchored once
  local slots = {}
  local fogT, fogQ = {}, {}
  v.fogT, v.fogQ = fogT, fogQ
  for j = 0, SR - 1 do
    for i = 0, SC - 1 do
      -- (final review) every field a slot ever gets is set here, so its table never grows while the cat walks (a slot
      -- whose first ore glint added its 17th field grew from 16 to 32 nodes: 0.6 KB a slot, a little at each new column)
      local s = { j = j, i = i, x = i * CELL, y = -j * CELL, key = -1, fa = -1, id = 0, tint = false, file = false, alpha = false,
        lf = 0, liq = false, ck = false, gl = false, phase = 0, sightOn = false, base = false, crack = false, glint = false, fog = false,
        sight = false, deco = false, dk = false, lit = false, known = false, dark = false }
      -- (1.9.1) the decor of a dug cell (backdeco.tga), under the cell's own picture
      local t = grid:CreateTexture(nil, "ARTWORK", nil, -2); t:SetSize(CELL, CELL); t:SetPoint("TOPLEFT", grid, "TOPLEFT", s.x, s.y)
      t:SetTexture(ART .. "backdeco"); t:Hide()
      s.deco = t
      t = grid:CreateTexture(nil, "ARTWORK", nil, 0); t:SetSize(CELL, CELL); t:SetPoint("TOPLEFT", grid, "TOPLEFT", s.x, s.y); t:Hide()
      s.base = t
      t = grid:CreateTexture(nil, "ARTWORK", nil, 2); t:SetSize(CELL, CELL); t:SetPoint("TOPLEFT", grid, "TOPLEFT", s.x, s.y)
      t:SetTexture(ART .. "cracks"); t:Hide()
      s.crack = t
      t = grid:CreateTexture(nil, "ARTWORK", nil, 4); t:SetSize(CELL, CELL); t:SetPoint("TOPLEFT", grid, "TOPLEFT", s.x, s.y)
      t:SetTexture(ART .. "props"); local tc = PROP_TC.glint; t:SetTexCoord(tc[1], tc[2], tc[3], tc[4])
      if t.SetBlendMode then t:SetBlendMode("ADD") end
      t:Hide()
      s.glint = t
      -- (1.9.1) the dark over the cell: four half-cell squares (UM.Light), so the light's edge is soft and moves with the cat
      for k = 0, 3 do
        local dj, di = floor(k / 2), k % 2
        t = grid:CreateTexture(nil, "OVERLAY", nil, 0); t:SetSize(HALF, HALF)
        t:SetPoint("TOPLEFT", grid, "TOPLEFT", s.x + di * HALF, s.y - dj * HALF)
        t:SetColorTexture(0, 0, 0, 1); t:SetAlpha(1)
        fogT[(2 * j + dj) * HW + 2 * i + di + 1] = t
        fogQ[(2 * j + dj) * HW + 2 * i + di + 1] = 20
      end
      s.fog = fogT[2 * j * HW + 2 * i + 1]
      -- (v2, step 6) ore sight (the Assay Office): ore past the lamp's light glints through the dark, over the fog
      t = grid:CreateTexture(nil, "OVERLAY", nil, 2); t:SetSize(CELL, CELL); t:SetPoint("TOPLEFT", grid, "TOPLEFT", s.x, s.y)
      t:SetTexture(ART .. "props"); t:SetTexCoord(tc[1], tc[2], tc[3], tc[4]); t:SetVertexColor(1, 0.9, 0.55)
      if t.SetBlendMode then t:SetBlendMode("ADD") end
      t:Hide()
      s.sight = t
      slots[j * SC + i + 1] = s
    end
  end
  v.slots = slots
  v.glints, v.nGlints, v.liqs, v.nLiqs = {}, 0, {}, 0
  v.drips, v.nDrips, v.dripT = {}, 0, 0
  v.sights, v.nSights = {}, 0
  -- things that ride with the grid over the cells: the lamps' light, the hover frame, particles, floats
  local fx = CreateFrame("Frame", nil, field)
  fx:SetAllPoints(grid); level(fx, field, 3)
  v.gridFx = fx
  local glow = fx:CreateTexture(nil, "BACKGROUND"); glow:SetTexture(ART .. "glow")
  if glow.SetBlendMode then glow:SetBlendMode("ADD") end
  glow:SetVertexColor(1, 0.72, 0.35); glow:SetAlpha(0.3)
  v.lightGlow = glow
  v.lampGlows = {}
  for k = 1, UM.LAMPS_MAX do
    local g = fx:CreateTexture(nil, "BACKGROUND"); g:SetTexture(ART .. "glow")
    if g.SetBlendMode then g:SetBlendMode("ADD") end
    g:SetVertexColor(1, 0.75, 0.4); g:SetAlpha(UM.LAMP_GLOW); g:Hide()
    v.lampGlows[k] = g
  end
  local hover = fx:CreateTexture(nil, "OVERLAY", nil, 1); hover:SetTexture(ART .. "props")
  local tc = PROP_TC.hover; hover:SetTexCoord(tc[1], tc[2], tc[3], tc[4]); hover:SetSize(CELL + 4, CELL + 4); hover:Hide()
  v.hover = hover
  -- (v2) a block of more than N.RING swings: a ring round it that fills, and a count ("31 / 96")
  local ring = fx:CreateTexture(nil, "OVERLAY", nil, 2); ring:SetTexture(ART .. "dig_ring"); ring:SetSize(CELL + 18, CELL + 18); ring:Hide()
  v.ring, v.ringFrame = ring, -1
  local countPlate = fx:CreateTexture(nil, "OVERLAY", nil, 3); countPlate:SetColorTexture(0, 0, 0, 0.62); countPlate:SetSize(CELL + 22, 13); countPlate:Hide()
  local count = TCF.UI.Text(fx, "GameFontHighlightSmall", "", "CENTER"); count:SetWidth(CELL + 40); count:Hide()
  if count.SetWordWrap then count:SetWordWrap(false) end
  if count.SetDrawLayer then count:SetDrawLayer("OVERLAY", 4) end
  v.count, v.countPlate, v.countText = count, countPlate, ""
  -- the cat, its candle helmet and its pick
  local catHolder = CreateFrame("Frame", nil, field)
  catHolder:SetSize(48, 48); level(catHolder, field, 5)
  v.catHolder = catHolder
  local cat = TCF.CreateCat(catHolder, 48, { preview = true })
  cat.viewFrame = catHolder   -- (1.9.1) it walks over the field: only the field's edges are near it (Cat:SetRoom)
  cat.frame:SetPoint("CENTER")
  -- (1.9.1) the field cuts at its edges; the camera keeps the cat 4 rows from the top (3 at the grass) and
  -- centred across, with its hat and weapons off (UM.MINE_BARE), so a look never reaches an edge
  -- unless you look around on purpose
  cat:SetRoom("Mine", nil, { top = 3 * CELL, left = (COLS - 1) / 2 * CELL - 24, right = (COLS - 1) / 2 * CELL - 24,
    bottom = (ROWS - 5) * CELL })
  v.cat = cat
  local over = CreateFrame("Frame", nil, catHolder); over:SetAllPoints(catHolder); level(over, catHolder, 8)
  local helm = over:CreateTexture(nil, "ARTWORK"); helm:SetTexture(ART .. "cat_helm"); helm:SetAllPoints(cat.frame)
  v.helm = helm
  local flame = over:CreateTexture(nil, "OVERLAY"); flame:SetTexture(ART .. "glow"); flame:SetSize(20, 20)
  if flame.SetBlendMode then flame:SetBlendMode("ADD") end
  flame:SetVertexColor(1, 0.75, 0.3); flame:SetPoint("CENTER", cat.frame, "TOP", 0, -1)
  v.flame = flame
  local handle = over:CreateTexture(nil, "ARTWORK", nil, 3); handle:SetTexture(ART .. "pick_handle"); handle:SetSize(34, 34)
  local head = over:CreateTexture(nil, "ARTWORK", nil, 4); head:SetTexture(ART .. "pick_head"); head:SetSize(34, 34)
  v.pick = { handle, head }
  v.pickOver = over   -- (v2, step 6) a pick finish's textures go over the head (UI_MineLadder.lua)
  v.pickA, v.pickFace, v.face = 22, nil, 1
  -- particles and floats live in the mine (they ride with the grid)
  v.P = MK.Particles(fx, { max = 72, level = 6 })
  v.F = MK.Floats(fx, { max = 8, level = 7 })
  v.S = MK.Shaker()
  -- the layer under this one, top left of the playfield
  local plate = CreateFrame("Frame", nil, field); plate:SetSize(370, 20); plate:SetPoint("TOPLEFT", 6, -6); level(plate, field, 9)
  local pbg = plate:CreateTexture(nil, "BACKGROUND"); pbg:SetAllPoints(); pbg:SetColorTexture(0, 0, 0, 0.55)
  v.where = TCF.UI.Text(plate, "GameFontHighlightSmall", "", "LEFT"); v.where:SetPoint("LEFT", 6, 0); v.where:SetWidth(360)
  if v.where.SetWordWrap then v.where:SetWordWrap(false) end
  v.wherePlate = plate
  -- input: one mouse frame over the playfield
  local hit = CreateFrame("Frame", nil, field)
  hit:SetAllPoints(field); level(hit, field, 12)
  hit:EnableMouse(true)
  if hit.EnableMouseWheel then hit:EnableMouseWheel(true) end
  hit:SetScript("OnMouseDown", function(_, button) UM.Press(button == "RightButton" and "right" or "left") end)
  hit:SetScript("OnMouseUp", function(_, button) if button ~= "RightButton" then UM.Lift() end end)
  hit:SetScript("OnMouseWheel", function(_, delta) UM.Wheel(delta) end)
  hit:SetScript("OnLeave", function() UM.HoverOff() end)
  v.hit = hit
  -- the readout under the playfield (its own frame over the playfield's, so a client that can't clip
  -- draws the spare row behind it)
  local stripF = CreateFrame("Frame", nil, holder)
  stripF:SetSize(FIELD_W, STATUS_H); stripF:SetPoint("TOPLEFT", holder, "TOPLEFT", 0, -FIELD_H); level(stripF, field, 30)
  local strip = stripF:CreateTexture(nil, "BACKGROUND"); strip:SetColorTexture(0.07, 0.055, 0.045, 1); strip:SetAllPoints()
  local status = TCF.UI.Text(stripF, "GameFontHighlightSmall", "", "LEFT")
  status:SetPoint("LEFT", stripF, "LEFT", 6, 0); status:SetWidth(FIELD_W - 12)
  if status.SetWordWrap then status:SetWordWrap(false) end
  local hint = TCF.UI.Text(stripF, "GameFontNormalSmall", "", "RIGHT")
  hint:SetPoint("RIGHT", stripF, "RIGHT", -6, 0); hint:SetWidth(1)
  if hint.SetWordWrap then hint:SetWordWrap(false) end
  v.status, v.statusText, v.hintText, v.hint, v.statusFrame = status, "", "", hint, stripF
  if not v.clips then
    -- no clipping: a plate over the strip above the playfield hides the row the camera half shows
    local mask = CreateFrame("Frame", nil, holder)
    mask:SetSize(FIELD_W, CELL); mask:SetPoint("BOTTOMLEFT", holder, "TOPLEFT", 0, 0); level(mask, field, 30)
    local mt = mask:CreateTexture(nil, "BACKGROUND"); mt:SetAllPoints(); mt:SetColorTexture(0.06, 0.05, 0.09, 1)
    v.topMask = mask
  end
  v.camR, v.camC, v.lookR, v.lookC = CAM_MIN, 0, 0, 0
  return root
end

---------------------------------------------------------------- re-skinning the slots
UM.DRIP_GAP = 0.5     -- (1.9.1) a drop from one of the Deadmines' dripping ceilings in view this often (seconds)
UM.LAMPS_MAX = 32     -- lamp glows drawn at once (the light itself has no cap)
UM.LAMP_GLOW = 0.36   -- a lamp's warm glow (1.9.0: 0.28; the helmet lamp's is 0.3)
-- (1.9.1) the light. A light (the helmet lamp, a placed lamp, lava, a Power Crystal) is full out to its radius less
-- LIGHT_SOFT, then fades to nothing over LIGHT_FADE cells (EMIT_FADE for the things that glow by themselves), and the
-- ore within its radius shows. The tunnels and the rock faces touching them take all of a light, rock further in
-- ROCK_LIGHT of it. A place the cat has seen keeps MEM_OPEN (its tunnels and their faces) or MEM_ROCK (the rock further
-- in), and its ore stays drawn as ore: seen means within MEM_RADIUS (the first helmet lamp's radius, so a better lamp
-- never shows ore along old tunnels that no lamp lit) of a dug cell, a cave next to the cat's tunnels or one of its walls
-- (worked out from the dug cells, never saved, so it is the same after a /reload), or lit by the helmet lamp this session.
-- Daylight comes down open shafts, full at the grass and DAY_DROP less a row, onto their walls and floor (DAY_SPILL of
-- it) and a little way into the tunnels that open off them (DAY_SIDE less a cell); row 1 gets a little dusk (DUSK). The
-- kobolds' burrow is lit by its own candles (their light stays in the room: its open cells and walls), the Firelord's
-- Seal by its lavafalls (SEAL_LIGHT).
-- The helmet lamp is worked out every frame from where the cat is (UM.Light), the rest when the view or the mine changes.
UM.LIGHT_SOFT, UM.LIGHT_FADE, UM.EMIT_FADE = 0.5, 2, 1
UM.ROCK_LIGHT = 0.58
UM.MEM_OPEN, UM.MEM_ROCK = 0.5, 0.3
UM.DAY_DROP, UM.DAY_SPILL, UM.DUSK = 0.65 / 12, 0.85, 0.25
UM.DAY_SIDE, UM.DAY_SIDE_CELLS = 0.6, 3   -- daylight into a tunnel off a shaft: this much less each cell, so far
UM.MEM_RADIUS = MN.N.LIGHT[1]
UM.LIT_DAY = 0.5      -- daylight this bright shows ore
UM.SEAL_LIGHT = 0.9
UM.LAMP_REACH = 7     -- the largest lamp radius plus its fade: the lamps this near the view light it
UM.MEM_REACH = 7      -- the dug cells this far round the view count for what was seen (and the caves they open into)
-- the things that glow: { radius, brightness }
UM.EMIT = {
  [MN.B.lava] = { 1.6, 1 },
  [MN.B.g_crystal] = { 1.2, 0.85 },
  [MN.B.g_fierycore] = { 1.2, 0.85 },
  [MN.B.g_lavacore] = { 1.2, 0.85 },
}
-- the colour of the dark in each theme (UM.ThemeOf: 1..9 the named layers, 10..14 the Deeps' themes)
UM.DARK = {
  { 0.05, 0.034, 0.022 },  { 0.06, 0.042, 0.024 }, { 0.016, 0.045, 0.05 }, { 0.03, 0.035, 0.05 },  { 0.05, 0.042, 0.03 },
  { 0.07, 0.03, 0.02 },    { 0.06, 0.025, 0.02 },  { 0.09, 0.018, 0.008 }, { 0.1, 0.025, 0.004 },
  { 0.045, 0.025, 0.07 },  { 0.02, 0.035, 0.11 },  { 0.04, 0.05, 0.06 },   { 0.05, 0.04, 0.028 },  { 0.06, 0.02, 0.08 },
}
-- the view's cells one wider each way: block ids and whether they were dug (made once, reused)
local W2 = SC + 2
local VID, VDUG = {}, {}
-- (1.9.1) per cell of the view (j * SC + i + 1): the light it keeps without the helmet lamp (0..1), the share of a light
-- it takes (1 or ROCK_LIGHT), whether a light other than the helmet lamp shows its ore, whether it was seen, its daylight
local CB, CK, CLIT, CKNOWN, CDAY = {}, {}, {}, {}, {}
-- per half cell of the view (hj * HW + hi + 1): the light it keeps without the helmet lamp, the share of a light it takes
local HB, HK = {}, {}
for k = 1, HW * HH do HB[k], HK[k] = 0, 1 end
for k = 1, SR * SC do CB[k], CK[k], CLIT[k], CKNOWN[k], CDAY[k] = 0, 1, false, false, 0 end
-- the cells one wider each way that let light in (open, a lamp, a thing that glows)
local VOPEN = {}
-- the dug cells round the view (MEM_REACH wider each way) and each cell's distance to the nearest one
local MREACH = UM.MEM_REACH
local MW, MH = SC + 2 * MREACH, SR + 2 * MREACH
local MD = {}
-- (the caves the dug cells open into: a queue of window cells and which cells were looked at, by pass)
local MQ, MV, mPass = {}, {}, 0
for k = 1, MW * MH do MV[k] = 0 end
-- every lamp near the view (and the burrow's candles); the first UM.LAMPS_MAX of them, the ones in view first, get a glow
local lampR, lampC, lampRad, nLamps = {}, {}, {}, 0
local glowK, nGlow = {}, 0
-- (v2) the remembered cracks in view: slot index -> swings taken (cleared and refilled each re-skin)
local WEAR_AT, wearUsed, nWearUsed = {}, {}, 0
UM.seen = {}   -- cells lit this session (they stay drawn); dug cells and the cells beside them always are
-- (v2) at most UM.SEEN_MAX cells are remembered: past that the session's seen cells start again (the 1.9.0
-- world has about 313,000 cells; an endless mine would grow the table without end)
UM.SEEN_MAX = 200000
UM.nSeen = 0
-- (v2) the save's own cell key: any cell of an endless mine (the sky rows too: r * 2^21 stays exact)
local function seenKey(r, c) return r * 2097152 + (c + 1048576) end
UM.SeenKey = seenKey

-- (1.9.1) the decor of a dug cell (backdeco.tga, tools/mine_backdrop_art.py): theme t (UM.ThemeOf) has cells 4 (t - 1)
-- to 4 (t - 1) + 3, two that hang from a rock ceiling and two that stand on a rock floor; then the shared cells. Chosen by
-- the cell's place (a hash) and the rock round it, so a tunnel always looks the same and never repeats in a pattern:
-- timber frames every 6th column in the Topsoil and the Copper Seams (on a floor, or on posts down to a floor 2 cells
-- under; none in a taller cave), the flooded Deadmines' barnacled beams every 7th, cobwebs in their corners near the top,
-- and drips from the Deadmines' ceilings that fall now and then (UM.Render; their stalactite is the Deadmines' own cell 8).
UM.BACKDECO_SHARED = { "timber_frame", "timber_posts", "wet_frame", "wet_posts", "web" }
UM.DECO_THEMES = 14
local DECO = {}
for i, name in ipairs(UM.BACKDECO_SHARED) do DECO[name] = UM.DECO_THEMES * 4 + i - 1 end
UM.DECO = DECO
local DECO_TC = {}
for k = 0, 63 do DECO_TC[k] = cellCoords(k, 8, 8, 64) end
UM.DECO_TC = DECO_TC
UM.DECO_CEIL, UM.DECO_FLOOR = 0.42, 0.36     -- the share of ceilings and floors that get a piece
UM.TIMBER_EVERY = { [1] = 6, [2] = 6, [3] = 7 }  -- the layers with timbers, and every how many columns
local TIMBER_EVERY = UM.TIMBER_EVERY
local SOLID = {}
local function solid(id)
  local s = SOLID[id]
  if s == nil then s = MN.Solid(id) and not (MN.BLOCKS[id] and MN.BLOCKS[id].kind == "lava"); SOLID[id] = s end
  return s
end
-- a cell's hash in [0, 1) (numbers only)
local function cellHash(r, c, salt)
  local h = (r * 73856093 + c * 19349663 + salt * 83492791) % 2147483647
  h = (h * 16807) % 2147483647
  return h / 2147483647
end
UM.CellHash = cellHash
-- the block dj rows from the cell at slot row j (VID row index row): from the window's blocks while they reach, else
-- from the claim (so a cell's decor is the same wherever it is in the view)
local function cellOff(cl, r, c, row, j, dj)
  local jj = j + dj
  if jj >= -1 and jj <= SR then return VID[row + dj * W2] end
  return cl:Cell(r + dj, c)
end
-- the decor cell of the open cell at slot (j, i) (r, c) in layer L, or nil (VID: the window's blocks, one wider)
local function decoAt(cl, r, c, j, i, L)
  if r < 1 then return nil end
  local row = (j + 1) * W2 + i + 2
  local up, down = VID[row - W2], VID[row + W2]
  local sUp, sDown = solid(up), solid(down)
  if not sUp and not sDown and up ~= 0 and down ~= 0 then return nil end
  local t = themeOf(L)
  local every = TIMBER_EVERY[t]
  if every and c % every == 0 then
    local wet = t == 3
    if sUp then
      -- a frame stands on a floor: its own (a tunnel one cell high), or the posts' under it (two high); in a taller
      -- cave it would hang in the air, so the ceiling gets its usual piece
      if sDown or (down == 0 and solid(cellOff(cl, r, c, row, j, 2)) and not cl:Item(r, c) and not cl:Ladder(r, c)) then
        return DECO[wet and "wet_frame" or "timber_frame"]
      end
    -- posts under a frame: the cell above is open, with nothing in it, and has rock over it, and this cell stands on
    -- rock (a tunnel two cells high)
    elseif sDown and up == 0 and solid(cellOff(cl, r, c, row, j, -2)) and not cl:Item(r - 1, c) and not cl:Ladder(r - 1, c) then
      return DECO[wet and "wet_posts" or "timber_posts"]
    end
  end
  local h = cellHash(r, c, 1)
  if sUp then
    if t <= 2 and h < 0.1 and solid(VID[row - 1]) then return DECO.web end
    if h < UM.DECO_CEIL then return (t - 1) * 4 + (h < UM.DECO_CEIL / 2 and 0 or 1) end
  end
  if sDown then
    local h2 = cellHash(r, c, 2)
    if h2 < UM.DECO_FLOOR then return (t - 1) * 4 + (h2 < UM.DECO_FLOOR / 2 and 2 or 3) end
  end
  return nil
end
UM.DecoAt = decoAt
-- the Deadmines' dripping ceilings (their first ceiling piece, the stalactite with its drop)
local function drips(dk) return dk == 8 end

-- (1.9.1) the candles the kobolds left burning in their burrow (MN.LANDMARKS: candles), lit like a Kobold Candle and
-- drawn as one; they are not the cat's to pick up. Their light stays in their room and its walls (FIXED_ROOM: the room's
-- rows and columns, one wider each way)
UM.FIXED_LAMP, UM.FIXED_ROOM = {}, {}
for _, lm in ipairs(MN.LANDMARKS) do
  for _, o in ipairs(lm.candles or {}) do
    local k = seenKey(lm.r + o[1], lm.c + o[2])
    UM.FIXED_LAMP[k] = "c"
    UM.FIXED_ROOM[k] = { lm.r - 1, lm.r + lm.h, lm.c - 1, lm.c + lm.w }
  end
end
local FIXED_LAMP, FIXED_ROOM = UM.FIXED_LAMP, UM.FIXED_ROOM

-- a light at cell (lr, lc) of radius rad and brightness b, fading over fade cells: into the half cells' light (HB, taken
-- by each half cell's share HK) and the cells' lit flags (CLIT: ore shows within the radius). room: { r0, r1, c0, c1 },
-- the cells it stays inside (the burrow's candles light their room, not the rock round it)
local function stamp(lr, lc, rad, b, fade, bR, bC, room)
  local soft = UM.LIGHT_SOFT
  local inner, outer = (rad - soft) * 2, (rad - soft + fade) * 2     -- in half cells
  local cy, cx = (lr - bR) * 2 + 1, (lc - bC) * 2 + 1                -- the cell's middle, in half cells
  local i2, o2, inv = inner * inner, outer * outer, b / (outer - inner)
  -- (the cells it may light, in slots: the view, or the room's part of it)
  local ja, jb, ia, ib = 0, SR - 1, 0, SC - 1
  if room then
    ja, jb, ia, ib = max(0, room[1] - bR), min(SR - 1, room[2] - bR), max(0, room[3] - bC), min(SC - 1, room[4] - bC)
  end
  for hj = max(2 * ja, floor(cy - outer)), min(2 * jb + 1, ceil(cy + outer)) do
    local dy = hj + 0.5 - cy
    local dy2 = dy * dy
    local row = hj * HW + 1
    for hi = max(2 * ia, floor(cx - outer)), min(2 * ib + 1, ceil(cx + outer)) do
      local dx = hi + 0.5 - cx
      local d2 = dx * dx + dy2
      if d2 < o2 then
        local h = row + hi
        local l = (d2 <= i2 and b or (outer - sqrt(d2)) * inv) * HK[h]
        if l > HB[h] then HB[h] = l end
      end
    end
  end
  local cr = ceil(rad)
  local rr = rad * rad + 1e-9
  for j = max(ja, lr - bR - cr), min(jb, lr - bR + cr) do
    local er = bR + j - lr
    for i = max(ia, lc - bC - cr), min(ib, lc - bC + cr) do
      local ec = bC + i - lc
      if er * er + ec * ec <= rr then CLIT[j * SC + i + 1] = true end
    end
  end
end
UM.Stamp = stamp

-- the lamps near the view: the cat's own (m.sv.items) and the burrow's candles (while their cell shows one: nothing
-- placed there, no ladder)
local lampFixed = {}   -- (a burrow candle's room, else false)
local function findLamps(m, bR, bC)
  nLamps = 0
  local items = m.sv.items
  local reach = UM.LAMP_REACH
  local r0, r1 = max(0, bR - reach), bR + SR - 1 + reach
  local c0, c1 = bC - reach, bC + SC - 1 + reach
  for r = r0, r1 do
    local base = r * 2097152 + 1048576
    for c = c0, c1 do
      local code = items[base + c]
      local fixed = false
      if not code and FIXED_LAMP[base + c] and not m.claim:Ladder(r, c) then code, fixed = "c", FIXED_ROOM[base + c] end
      if code == "c" or code == "n" then
        nLamps = nLamps + 1
        lampR[nLamps], lampC[nLamps], lampFixed[nLamps] = r, c, fixed
        lampRad[nLamps] = MN.PLACE_BY_CODE[code].lamp
      end
    end
  end
  -- the glows: the lamps in view first, then the ones just outside it
  nGlow = 0
  local cap = UM.LAMPS_MAX
  for pass = 1, 2 do
    for k = 1, nLamps do
      if nGlow >= cap then break end
      local r, c = lampR[k], lampC[k]
      local inView = r >= bR and r < bR + SR and c >= bC and c < bC + SC
      if inView == (pass == 1) then nGlow = nGlow + 1; glowK[nGlow] = k end
    end
  end
  UM.nLamps, UM.nLampGlows = nLamps, nGlow
end

-- the block at (r, c): from the window's blocks (VID) while they reach, else from the claim
local function blockAt(cl, r, c, bR, bC)
  local j, i = r - bR, c - bC
  if j >= -1 and j <= SR and i >= -1 and i <= SC then return VID[(j + 1) * W2 + i + 2] end
  return cl:Cell(r, c)
end

-- what was seen: each cell's distance (in cells, a chamfer: 1 along, 1.41 across) to the nearest dug cell, over the view
-- and MEM_REACH round it (MD; a cell within MEM_RADIUS of a dug cell was seen). The open cells of a cave the dug cells
-- open into (within the window) were walked through: they and the rock faces touching them (corners too) count as seen,
-- the rock further in does not (the cave's cells start at MEM_RADIUS less 1.5).
local S2 = sqrt(2)
local FAR = 1e9
local WATER_ID = MN.B.water
local function memory(cl, bR, bC)
  local r0, c0 = bR - MREACH, bC - MREACH
  local any = false
  for y = 0, MH - 1 do
    local r = r0 + y
    local row = y * MW + 1
    if cl:DugRun(r, c0, MW, MD, row, 0, FAR) then any = true end
  end
  if not any then return false end
  -- the caves: out from every dug cell through the open cells next to it
  mPass = mPass + 1
  local pass = mPass
  local qn = 0
  for k = 1, MW * MH do
    if MD[k] == 0 then qn = qn + 1; MQ[qn] = k end
  end
  local caveD = UM.MEM_RADIUS - 1.5
  local qh = 1
  while qh <= qn do
    local k = MQ[qh]
    qh = qh + 1
    local y = floor((k - 1) / MW)
    local x = k - 1 - y * MW
    for d = 1, 4 do
      local nx, ny = x, y
      if d == 1 then nx = x - 1 elseif d == 2 then nx = x + 1 elseif d == 3 then ny = y - 1 else ny = y + 1 end
      if nx >= 0 and nx < MW and ny >= 0 and ny < MH then
        local nk = ny * MW + nx + 1
        if MD[nk] == FAR and MV[nk] ~= pass then
          MV[nk] = pass
          local r = r0 + ny
          if r >= 0 then
            local id = blockAt(cl, r, c0 + nx, bR, bC)
            if id == 0 or id == WATER_ID then
              MD[nk] = caveD
              qn = qn + 1
              MQ[qn] = nk
            end
          end
        end
      end
    end
  end
  for y = 0, MH - 1 do
    local row = y * MW + 1
    for x = 0, MW - 1 do
      local k = row + x
      local d = MD[k]
      if d > 0 then
        if x > 0 then local e = MD[k - 1] + 1; if e < d then d = e end end
        if y > 0 then
          local u = k - MW
          local e = MD[u] + 1; if e < d then d = e end
          if x > 0 then e = MD[u - 1] + S2; if e < d then d = e end end
          if x < MW - 1 then e = MD[u + 1] + S2; if e < d then d = e end end
        end
        MD[k] = d
      end
    end
  end
  for y = MH - 1, 0, -1 do
    local row = y * MW + 1
    for x = MW - 1, 0, -1 do
      local k = row + x
      local d = MD[k]
      if d > 0 then
        if x < MW - 1 then local e = MD[k + 1] + 1; if e < d then d = e end end
        if y < MH - 1 then
          local u = k + MW
          local e = MD[u] + 1; if e < d then d = e end
          if x > 0 then e = MD[u - 1] + S2; if e < d then d = e end end
          if x < MW - 1 then e = MD[u + 1] + S2; if e < d then d = e end end
        end
        MD[k] = d
      end
    end
  end
  return true
end

-- daylight: down each open shaft from the grass, onto its walls and floor (CDAY), along the tunnels that open off it
-- (and their walls), and a little dusk in row 1
local function dayPut(j, i, l)
  if j >= 0 and j < SR and i >= 0 and i < SC then
    local idx = j * SC + i + 1
    if l > CDAY[idx] then CDAY[idx] = l end
  end
end
local function daylight(cl, bR, bC)
  local drop, spill = UM.DAY_DROP, UM.DAY_SPILL
  local sideF, side = UM.DAY_SIDE, UM.DAY_SIDE_CELLS
  if bR > 1 / drop + 1 then return end
  for i = -1, SC do
    local c = bC + i
    local r = 0
    while true do
      local l = 1 - r * drop
      if l <= 0 or r > bR + SR then break end
      local j = r - bR
      if solid(blockAt(cl, r, c, bR, bC)) then
        dayPut(j, i, r == 0 and 1 or l * spill)    -- the grass in the sun, or the shaft's floor
        break
      end
      dayPut(j, i, l)
      if r > 0 then
        for dir = -1, 1, 2 do
          -- sideways: the shaft's wall, or a tunnel that opens off it (its mouth as bright as the shaft, then less a
          -- cell, its walls a little less than it, and the rock where it ends)
          local s = l
          for k = 1, side do
            local cc = c + dir * k
            if solid(blockAt(cl, r, cc, bR, bC)) then dayPut(j, i + dir * k, (k == 1 and l or s) * spill); break end
            if k > 1 then s = s * sideF end
            dayPut(j, i + dir * k, s)
            dayPut(j - 1, i + dir * k, s * spill)
            dayPut(j + 1, i + dir * k, s * spill)
          end
        end
      end
      r = r + 1
    end
  end
  local j = 1 - bR
  if j >= 0 and j < SR then
    for i = 0, SC - 1 do dayPut(j, i, UM.DUSK) end
  end
end

-- the light that does not move with the cat, over the view: worked out again only when the view moves a cell, the mine
-- changes (claim.rev) or the helmet lamp's radius does
local lb = { r = false, c = false, lr = false, cl = false, rev = false, seen = false }
UM.lightBase = lb
local function lightBase(m, cl, bR, bC)
  local lr = UM.lr
  local rev = cl.rev or 0
  if lb.r == bR and lb.c == bC and lb.lr == lr and lb.cl == cl and lb.rev == rev and lb.seen == UM.seen then return false end
  lb.r, lb.c, lb.lr, lb.cl, lb.rev, lb.seen = bR, bC, lr, cl, rev, UM.seen
  findLamps(m, bR, bC)
  local items = m.sv.items
  -- the cells that let light in: open cells, lamps and the things that glow
  for j = -1, SR do
    local r = bR + j
    for i = -1, SC do
      local k = (j + 1) * W2 + i + 2
      local id = VID[k]
      local open = r < 0 or not solid(id) or UM.EMIT[id] ~= nil
      if not open then
        local code = items[r * 2097152 + (bC + i + 1048576)]
        open = code == "c" or code == "n"
      end
      VOPEN[k] = open
    end
  end
  local mem = memory(cl, bR, bC)
  local seen = UM.seen
  local rockL, memO, memR = UM.ROCK_LIGHT, UM.MEM_OPEN, UM.MEM_ROCK
  local memRad = UM.MEM_RADIUS + 1e-6
  for idx = 1, SR * SC do CDAY[idx] = 0 end
  daylight(cl, bR, bC)
  local seal = UM.sealRoom
  local sealOn = seal and seal.lit and seal.r + seal.h >= bR - 1 and seal.r <= bR + SR and seal.c + seal.w >= bC - 1 and seal.c <= bC + SC
  for j = 0, SR - 1 do
    local r = bR + j
    for i = 0, SC - 1 do
      local c = bC + i
      local idx = j * SC + i + 1
      local k = (j + 1) * W2 + i + 2
      -- a cell touching one that lets light in takes all of a light
      local exposed = VOPEN[k]
      if not exposed then
        for dj = -W2, W2, W2 do
          if VOPEN[k + dj - 1] or VOPEN[k + dj] or VOPEN[k + dj + 1] then exposed = true; break end
        end
      end
      local kf = exposed and 1 or rockL
      local b, lit, known = 0, false, false
      if r < 0 then b, lit, known = 1, true, true
      else
        known = (mem and MD[(j + MREACH) * MW + i + MREACH + 1] <= memRad) or seen[r * 2097152 + (c + 1048576)] or false
        if known then b = exposed and memO or memR end
        local day = CDAY[idx]
        if day > b then b = day end
        if day >= UM.LIT_DAY then lit = true end
        if sealOn and r >= seal.r - 1 and r <= seal.r + seal.h and c >= seal.c - 1 and c <= seal.c + seal.w then
          if UM.SEAL_LIGHT > b then b = UM.SEAL_LIGHT end
          lit = true
        end
      end
      CB[idx], CK[idx], CLIT[idx], CKNOWN[idx] = b, kf, lit, known
      -- its four half cells
      local h = 2 * j * HW + 2 * i + 1
      HB[h], HB[h + 1], HB[h + HW], HB[h + HW + 1] = b, b, b, b
      HK[h], HK[h + 1], HK[h + HW], HK[h + HW + 1] = kf, kf, kf, kf
    end
  end
  -- the lamps, and the things that glow (two cells round the view)
  local fade = UM.LIGHT_FADE
  for k = 1, nLamps do stamp(lampR[k], lampC[k], lampRad[k], 1, fade, bR, bC, lampFixed[k]) end
  local efade = UM.EMIT_FADE
  for r = bR - 2, bR + SR + 1 do
    if r >= 0 then
      for c = bC - 2, bC + SC + 1 do
        local e = UM.EMIT[blockAt(cl, r, c, bR, bC)]
        if e then stamp(r, c, e[1], e[2], efade, bR, bC) end
      end
    end
  end
  return true
end

-- the light over cell (r, c) (slot j, i) when the cat is in its own cell: the dark's alpha (0 clear, 1 black, in steps
-- of 0.05), whether its ore shows, and whether it was seen. A cell the helmet lamp shows is remembered for the session.
local function fogAt(m, r, c, j, i)
  if r < 0 then return 0, true, true end
  local idx = j * SC + i + 1
  local lr = UM.lr
  local dr, dc = r - m.r, c - m.c
  local d2 = dr * dr + dc * dc
  local inLamp = d2 <= lr * lr + 1e-9
  local lit = inLamp or CLIT[idx] or r == 0
  -- the cell's light: the brightest of its half cells' and the helmet lamp's at its middle
  local h = 2 * j * HW + 2 * i + 1
  local b = max(HB[h] or 0, HB[h + 1] or 0, HB[h + HW] or 0, HB[h + HW + 1] or 0)
  local d = sqrt(d2)
  local soft = UM.LIGHT_SOFT
  local l = (d <= lr - soft and 1) or (d < lr - soft + UM.LIGHT_FADE and (lr - soft + UM.LIGHT_FADE - d) / UM.LIGHT_FADE) or 0
  l = l * (CK[idx] or 1)
  if b > l then l = b end
  local known = CKNOWN[idx] or false
  if inLamp or r == 0 then
    local k = seenKey(r, c)
    if not UM.seen[k] then
      local n = UM.nSeen + 1
      if n > UM.SEEN_MAX then UM.seen, n = {}, 1; lb.seen = UM.seen end
      UM.seen[k], UM.nSeen = true, n
    end
    if not known and inLamp then
      -- seen now: it keeps the memory's light once the cat walks off
      known = true
      CKNOWN[idx] = true
      local mb = CK[idx] == 1 and UM.MEM_OPEN or UM.MEM_ROCK
      if mb > CB[idx] then
        CB[idx] = mb
        if mb > HB[h] then HB[h] = mb end
        if mb > HB[h + 1] then HB[h + 1] = mb end
        if mb > HB[h + HW] then HB[h + HW] = mb end
        if mb > HB[h + HW + 1] then HB[h + HW + 1] = mb end
      end
    end
  end
  return floor((1 - l) * 20 + 0.5) / 20, lit, known
end
UM.FogAt = fogAt

-- (1.9.1) the helmet lamp, every frame the cat moves: the half cells round it (and round where it was last frame) get
-- the brighter of their own light and the lamp's; a half cell's dark is touched only when its step of 0.05 changes.
-- all: every half cell of the view (after a re-skin). -> how many half cells it looked at
local box = { j0 = 0, j1 = -1, i0 = 0, i1 = -1 }
function UM.Light(v, rowF, colF, all)
  local cy, cx = (rowF - v.baseR) * 2 + 1, (colF - v.baseC) * 2 + 1
  if not all and cy == v.lightY and cx == v.lightX then return 0 end
  v.lightY, v.lightX = cy, cx
  local lr = UM.lr or 3
  local soft = UM.LIGHT_SOFT
  local inner, outer = (lr - soft) * 2, (lr - soft + UM.LIGHT_FADE) * 2
  local i2, o2, inv = inner * inner, outer * outer, 1 / (outer - inner)
  local j0, j1 = max(0, floor(cy - outer)), min(HH - 1, ceil(cy + outer))
  local i0, i1 = max(0, floor(cx - outer)), min(HW - 1, ceil(cx + outer))
  local a0, a1, b0, b1 = j0, j1, i0, i1
  if all then a0, a1, b0, b1 = 0, HH - 1, 0, HW - 1
  else
    if box.j0 < a0 then a0 = box.j0 end
    if box.j1 > a1 then a1 = box.j1 end
    if box.i0 < b0 then b0 = box.i0 end
    if box.i1 > b1 then b1 = box.i1 end
  end
  box.j0, box.j1, box.i0, box.i1 = j0, j1, i0, i1
  local T, Q = v.fogT, v.fogQ
  local n = 0
  for hj = a0, a1 do
    local dy = hj + 0.5 - cy
    local dy2 = dy * dy
    local row = hj * HW + 1
    for hi = b0, b1 do
      local h = row + hi
      local dx = hi + 0.5 - cx
      local d2 = dx * dx + dy2
      local l = 0
      if d2 < o2 then l = (d2 <= i2 and 1 or (outer - sqrt(d2)) * inv) * HK[h] end
      local b = HB[h]
      if b > l then l = b end
      local q = floor((1 - l) * 20 + 0.5)
      local q0 = Q[h]
      if q ~= q0 then
        Q[h] = q
        local t = T[h]
        if q <= 0 then t:Hide()
        else
          t:SetAlpha(q * 0.05)
          if q0 <= 0 then t:Show() end
        end
      end
    end
    n = n + b1 - b0 + 1
  end
  UM.lightN = n
  return n
end

function UM.Reskin()
  local v = UM.v
  local m = v.m
  if not m then return 0 end
  local cl = m.claim
  local bR, bC = v.baseR, v.baseC
  UM.lr = m:LightRadius()
  -- (v2, step 6) ore sight: ore glints this far past the lamp's light (0: no Assay Office)
  local sight = m.SightRadius and (m:SightRadius() - UM.lr) or 0
  local ns = 0
  local sights = v.sights
  -- the window's blocks and dug cells, one wider each way
  for j = -1, SR do
    for i = -1, SC do
      local r, c = bR + j, bC + i
      local k = (j + 1) * W2 + i + 2
      VID[k] = cl:Cell(r, c)
      VDUG[k] = r >= 0 and cl:Dug(r, c) or false
    end
  end
  -- (1.9.1) the light that does not move with the cat (when the view or the mine changed); the helmet lamp is laid over
  -- it in UM.Light, for every half cell after a re-skin
  lightBase(m, cl, bR, bC)
  v.lightAll = true
  local cj, ci = m.r - bR, m.c - bC
  v.catDay = (m.r < 0 and 1) or (cj >= 0 and cj < SR and ci >= 0 and ci < SC and CDAY[cj * SC + ci + 1]) or 0
  local n, ng, nl, nd = 0, 0, 0, 0
  local glints, liqs, dripL = v.glints, v.liqs, v.drips
  -- (v2) the remembered cracks in view, by slot
  for k = 1, nWearUsed do WEAR_AT[wearUsed[k]] = nil end
  nWearUsed = 0
  for k = 1, m.nWear or 0 do
    local wr, wc, wn = m:Wear(k)
    local j, i = wr - bR, wc - bC
    if j >= 0 and j < SR and i >= 0 and i < SC then
      local idx = j * SC + i + 1
      WEAR_AT[idx] = wn
      nWearUsed = nWearUsed + 1
      wearUsed[nWearUsed] = idx
    end
  end
  for _, s in ipairs(v.slots) do
    local r, c = bR + s.j, bC + s.i
    local id = VID[(s.j + 1) * W2 + s.i + 2]
    local changed = false
    s.id = id
    local fa, lit, known = fogAt(m, r, c, s.j, s.i)
    s.lit, s.known = lit, known
    local L = r >= 0 and cl:LayerAt(r, c) or 1
    -- (1.9.1) the dark takes the layer's colour
    local dark = r >= 0 and themeOf(L) or 1
    if dark ~= s.dark then
      s.dark = dark
      local col = UM.DARK[dark] or UM.DARK[1]
      local h = 2 * s.j * HW + 2 * s.i + 1
      local T = v.fogT
      T[h]:SetColorTexture(col[1], col[2], col[3], 1); T[h + 1]:SetColorTexture(col[1], col[2], col[3], 1)
      T[h + HW]:SetColorTexture(col[1], col[2], col[3], 1); T[h + HW + 1]:SetColorTexture(col[1], col[2], col[3], 1)
    end
    -- (1.9.1) ore the cat has seen stays drawn as ore
    local key, file, tc, alpha, liq, tint = UM.Look(cl, r, c, id, lit or known, L)
    if tint ~= s.tint then
      s.tint = tint
      if tint then s.base:SetVertexColor(tint[1], tint[2], tint[3]) else s.base:SetVertexColor(1, 1, 1) end
      changed = true
    end
    if key ~= s.key then
      s.key = key
      changed = true
      if key then
        local t = s.base
        if s.file ~= file then t:SetTexture(ART .. FILES[file]); s.file = file end
        t:SetTexCoord(tc[1], tc[2], tc[3], tc[4])
        if (alpha or 1) ~= (s.alpha or 1) then s.alpha = alpha; t:SetAlpha(alpha or 1) end
        s.lf = 0
        t:Show()
      else s.base:Hide() end
    end
    s.liq = liq
    if liq then nl = nl + 1; liqs[nl] = s end
    -- (1.9.1) the decor of an open cell with nothing of its own in it
    local dk = (id == 0 and not key and r >= 1) and decoAt(cl, r, c, s.j, s.i, L) or false
    if dk ~= s.dk then
      s.dk = dk
      changed = true
      if dk then local q = DECO_TC[dk]; s.deco:SetTexCoord(q[1], q[2], q[3], q[4]); s.deco:Show() else s.deco:Hide() end
    end
    if dk and drips(dk) then nd = nd + 1; dripL[nd] = s end
    -- the crack stage of a block the cat has worked on: the three stages spread over its swings
    local ck
    local dmg = WEAR_AT[s.j * SC + s.i + 1]
    if dmg and MN.Diggable(id) then
      local hits = MN.Hits(MN.BlockH(id, r, L), m:Power(L))
      ck = min(3, max(1, ceil(3 * dmg / hits)))
    end
    if ck ~= s.ck then
      s.ck = ck
      changed = true
      if ck then local q = CRACK_TC[ck]; s.crack:SetTexCoord(q[1], q[2], q[3], q[4]); s.crack:Show() else s.crack:Hide() end
    end
    -- ore, gems, rare nodes and chests glint in the light
    local d = id ~= 0 and MN.BLOCKS[id]
    local gl = (lit and d and SHOWS_LIT[d.kind]) and true or false
    if gl ~= s.gl then
      s.gl = gl
      changed = true
      s.glint:SetShown(gl)
      if gl then s.phase = (r * 1.7 + c * 2.3) % 6.28 end
    end
    if gl then ng = ng + 1; glints[ng] = s end
    -- (v2, step 6) ore out of the light but within the Assay Office's reach glints through the dark
    local so = false
    if sight > 0 and not lit and d and d.kind == "ore" then
      local dr, dc = r - m.r, c - m.c
      so = sqrt(dr * dr + dc * dc) <= UM.lr + sight
    end
    if so ~= (s.sightOn or false) then
      s.sightOn = so
      changed = true
      s.sight:SetShown(so)
      if so then s.phase = (r * 1.7 + c * 2.3) % 6.28 end
    end
    if so then ns = ns + 1; sights[ns] = s end
    if fa ~= s.fa then s.fa = fa; changed = true end
    if changed then n = n + 1 end
  end
  for k = ng + 1, v.nGlints do glints[k] = nil end
  for k = ns + 1, v.nSights do sights[k] = nil end
  v.nSights = ns
  for k = nl + 1, v.nLiqs do liqs[k] = nil end
  for k = nd + 1, v.nDrips do dripL[k] = nil end
  v.nGlints, v.nLiqs, v.nDrips = ng, nl, nd
  v.reskins = (v.reskins or 0) + 1
  v.lastReskin = n
  UM.AnchorWorld()
  return n
end

-- (v2, step 5) a back wall's colour: the walls' own dimming, times a Deep's tint from the second time round (set
-- only when it changes)
function UM.TintWall(tex, L, field)
  local v = UM.v
  local tint = tintOf(L)
  if v[field] == (tint or false) then return end
  v[field] = tint or false
  local d = UM.WALL_DIM
  if tint then tex:SetVertexColor(d[1] * tint[1], d[2] * tint[2], d[3] * tint[3]) else tex:SetVertexColor(d[1], d[2], d[3]) end
end
-- (1.9.1) the backdrop, from the camera, each frame it moves (no garbage: numbers only). Underground: the far layer at
-- half the camera's speed, and the back wall locked to the cells (1:1: the texel under a cell never changes) with
-- openings that show the far layer; at a layer border the next layer's far layer and wall from its top row down. On
-- the surface: the sky's colour, the far hills at a quarter of the camera's speed and the near hills at half, both on
-- the grass line (they move up and down with the rows). (1.9.0 slid the wall at 0.85 of the camera, and pinned the
-- sky to the grid, re-pinned only when a new cell came into view: it slid up to 40 px with the cells and snapped back.)
UM.WALL_PX = 512                  -- a wall file's size: its picture repeats every WALL_PX / CELL cells (12.8)
UM.FAR_W, UM.FAR_H = 512, 256     -- a far layer's size
UM.FAR_K = 0.5                    -- the far layer's speed (of the camera's)
UM.FAR_DIM = 0.85                 -- the far layer's colour
UM.WALL_DIM = { 0.72, 0.7, 0.72 } -- the back wall's colour (1.9.0: 0.62, 0.6, 0.62, with lighter art)
UM.SKY_W, UM.SKY_H = 1024, 128    -- a surface strip's size
UM.SKY_K = { 0.25, 0.5 }          -- the far hills' and the near hills' speeds
UM.SKY_TOP = { 110 / 255, 168 / 255, 224 / 255 }   -- the sky's colour above the far strip (its own top colour)
UM.SKY_ROWS = 4                   -- the rows over the grass the camera can show (CAM_MIN)
function UM.TintFar(tex, L, field)
  local v = UM.v
  local tint = tintOf(L)
  if v[field] == (tint or false) then return end
  v[field] = tint or false
  local d = UM.FAR_DIM
  if tint then tex:SetVertexColor(d * tint[1], d * tint[2], d * tint[3]) else tex:SetVertexColor(d, d, d) end
end
function UM.PlaceBackdrop()
  local v = UM.v
  local camR, camC = v.camR, v.camC
  -- the layer of the view's top row: a layer border lower in the view shows the next layer's wall and far layer from
  -- its top row down (wall2, far2), so every row shows its own layer's (1.9.0 took the middle row's layer, so the rows
  -- above a border showed the lower layer's wall, and the whole view switched at once)
  local L = MN.LayerOfRow(max(0, floor(camR)))
  local file = wallOf(L)
  if file ~= v.wallFile then v.wall:SetTexture(ART .. file, "REPEAT", "REPEAT"); v.wallFile = file end
  UM.TintWall(v.wall, L, "wallTint")
  local W = UM.WALL_PX
  local u0, v0 = (camC * CELL / W) % 1, (camR * CELL / W) % 1
  v.wall:SetTexCoord(u0, u0 + FIELD_W / W, v0, v0 + FIELD_H / W)
  -- the far layer: the texel under a point of the field moves at FAR_K of the camera
  local FW, FH, K = UM.FAR_W, UM.FAR_H, UM.FAR_K
  file = farOf(L)
  if file ~= v.farFile then v.far:SetTexture(ART .. file, "REPEAT", "REPEAT"); v.farFile = file end
  UM.TintFar(v.far, L, "farTint")
  local fu, fv = (camC * CELL * K / FW) % 1, (camR * CELL * K / FH) % 1
  v.far:SetTexCoord(fu, fu + FIELD_W / FW, fv, fv + FIELD_H / FH)
  -- the next layer's far layer, from its top row down (UM.AnchorWorld found the border, v.nbTop)
  local top = v.nbTop
  if top then
    local y = (top - camR) * CELL
    if y < 0 then y = 0 end
    if y < FIELD_H then
      local h = FIELD_H - y
      local f2 = v.far2
      f2:ClearAllPoints(); f2:SetPoint("TOPLEFT", v.field, "TOPLEFT", 0, -y); f2:SetSize(FIELD_W, h)
      local gu, gv = (camC * CELL * K / FW) % 1, ((camR * CELL * K + y) / FH) % 1
      f2:SetTexCoord(gu, gu + FIELD_W / FW, gv, gv + h / FH)
      if not v.far2On then v.far2On = true; f2:Show() end
    elseif v.far2On then v.far2On = false; v.far2:Hide() end
  elseif v.far2On then v.far2On = false; v.far2:Hide() end
  -- the sky: down to the grass line (row 0's top), the strips' bottoms on it, the sky's colour above them
  local h = -camR * CELL
  if h > 0 then
    local SW, SH = UM.SKY_W, UM.SKY_H
    local gy = camR * CELL
    for k = 1, 2 do
      local t = k == 1 and v.skyFar or v.skyNear
      local su = (camC * CELL * UM.SKY_K[k] / SW) % 1
      t:ClearAllPoints(); t:SetPoint("BOTTOMLEFT", v.field, "TOPLEFT", 0, gy); t:SetSize(FIELD_W, SH)
      t:SetTexCoord(su, su + FIELD_W / SW, 0, 1)
    end
    if h > SH then
      v.skyFill:ClearAllPoints(); v.skyFill:SetPoint("TOPLEFT", v.field, "TOPLEFT", 0, 0); v.skyFill:SetSize(FIELD_W, h - SH + 1)
    end
    local fill = h > SH
    if not v.skyOn then v.skyOn = true; v.skyFar:Show(); v.skyNear:Show() end
    if fill ~= v.skyFillOn then v.skyFillOn = fill; v.skyFill:SetShown(fill) end
  elseif v.skyOn then
    v.skyOn, v.skyFillOn = false, false
    v.skyFar:Hide(); v.skyNear:Hide(); v.skyFill:Hide()
  end
end
-- after the view moved a whole cell, or the mine changed: what rides with the grid but is placed by cell
function UM.AnchorWorld()
  local v = UM.v
  local bR, bC = v.baseR, v.baseC
  local grid = v.grid
  -- the next layer's wall, from its top row down
  -- (v2, step 4) the Firelord's Seal, while its room is in view
  local seal = UM.sealRoom
  if seal and seal.r + seal.h > bR and seal.r < bR + SR and seal.c + seal.w > bC and seal.c < bC + SC then
    local w, h = seal.w * CELL, seal.h * CELL
    v.sealWall:ClearAllPoints(); v.sealWall:SetPoint("TOPLEFT", grid, "TOPLEFT", (seal.c - bC) * CELL, -(seal.r - bR) * CELL)
    v.sealWall:SetSize(w, h); v.sealWall:SetTexCoord(0, w / 256, 0, h / 256); v.sealWall:Show()
    local s = UM.FIRELORD_CELLS * CELL
    v.firelord:ClearAllPoints()
    v.firelord:SetPoint("BOTTOM", grid, "TOPLEFT", (seal.c + UM.FIRELORD_COL - bC) * CELL, -(seal.r + seal.h - 1 - bR + 0.45) * CELL)
    v.firelord:SetSize(s, s); v.firelord:Show()
  else
    v.sealWall:Hide(); v.firelord:Hide()
  end
  local mid = MN.LayerOfRow(max(0, bR))   -- (the view's top row's layer, as UM.PlaceBackdrop)
  local nb = MN.Layer(mid + 1)
  local top = nb and nb.top - bR
  local nbTop
  if nb and top > 0 and top < SR then
    local h = (SR - top) * CELL
    local file = wallOf(mid + 1)
    if v.wall2File ~= file then v.wall2:SetTexture(ART .. file, "REPEAT", "REPEAT"); v.wall2File = file end
    UM.TintWall(v.wall2, mid + 1, "wall2Tint")
    file = farOf(mid + 1)
    if v.far2File ~= file then v.far2:SetTexture(ART .. file, "REPEAT", "REPEAT"); v.far2File = file end
    UM.TintFar(v.far2, mid + 1, "far2Tint")
    nbTop = nb.top
    -- (1.9.1) its texture position comes from the world (the grid's first column, the layer's top row), so it
    -- stays locked to the cells as the grid moves, like the wall above it (it slid and snapped back a cell)
    local W = UM.WALL_PX
    local u0, v0 = (bC * CELL / W) % 1, (nb.top * CELL / W) % 1
    v.wall2:ClearAllPoints(); v.wall2:SetPoint("TOPLEFT", grid, "TOPLEFT", 0, -top * CELL); v.wall2:SetSize(SC * CELL, h)
    v.wall2:SetTexCoord(u0, u0 + SC * CELL / W, v0, v0 + h / W); v.wall2:Show()
  else v.wall2:Hide() end
  if nbTop ~= v.nbTop then v.nbTop = nbTop; v.wallR = nil end   -- (the backdrop is placed again this frame)
  -- the lamps' light
  for n = 1, UM.LAMPS_MAX do
    local g = v.lampGlows[n]
    if n <= nGlow then
      local k = glowK[n]
      local sz = (lampRad[k] * 2 + 1.5) * CELL
      g:ClearAllPoints(); g:SetPoint("CENTER", grid, "TOPLEFT", (lampC[k] - bC + 0.5) * CELL, -(lampR[k] - bR + 0.5) * CELL)
      g:SetSize(sz, sz); g:Show()
    else g:Hide() end
  end
  if UM.PlaceCamp then UM.PlaceCamp() end
  if UM.PlaceMarkers then UM.PlaceMarkers() end
  UM.PlaceHover()
  UM.PlaceRing()
end

-- (v2) the ring and the count over the block the cat is working on, when it takes more than N.RING swings
function UM.PlaceRing()
  local v = UM.v
  local m = v.m
  local r, c, dmg = m.dmgR, m.dmgC, m.dmg or 0
  local show = false
  if r and dmg > 0 and r - v.baseR >= 0 and r - v.baseR < SR and c - v.baseC >= 0 and c - v.baseC < SC then
    local id = m.claim:Cell(r, c)
    if MN.Diggable(id) then
      local L = m.claim:LayerAt(r, c)
      local hits = MN.Hits(MN.BlockH(id, r, L), m:Power(L))
      if hits > MN.N.RING and dmg < hits then
        show = true
        local k = max(1, min(15, floor(15 * dmg / hits)))
        if k ~= v.ringFrame then
          v.ringFrame = k
          local q = RING_TC[k]
          v.ring:SetTexCoord(q[1], q[2], q[3], q[4])
        end
        local x, y = (c - v.baseC + 0.5) * CELL, -(r - v.baseR + 0.5) * CELL
        v.ring:ClearAllPoints(); v.ring:SetPoint("CENTER", v.grid, "TOPLEFT", x, y)
        v.countPlate:ClearAllPoints(); v.countPlate:SetPoint("CENTER", v.grid, "TOPLEFT", x, y - CELL / 2 + 7)
        v.count:ClearAllPoints(); v.count:SetPoint("CENTER", v.grid, "TOPLEFT", x, y - CELL / 2 + 7)
        -- the text only changes with the swings (made then, never a frame)
        if v.countDmg ~= dmg or v.countHits ~= hits then
          v.countDmg, v.countHits = dmg, hits
          v.countText = UM.Count(dmg) .. " / " .. UM.Count(hits)
          v.count:SetText(v.countText)
        end
      end
    end
  end
  if show ~= v.ringShown then
    v.ringShown = show
    v.ring:SetShown(show); v.count:SetShown(show); v.countPlate:SetShown(show)
  end
end

---------------------------------------------------------------- hover and the readout
function UM.PlaceHover()
  local v = UM.v
  local h = v.hoverOn
  if h and v.hoverR - v.baseR >= 0 and v.hoverR - v.baseR < SR and v.hoverC - v.baseC >= 0 and v.hoverC - v.baseC < SC then
    v.hover:ClearAllPoints()
    v.hover:SetPoint("CENTER", v.grid, "TOPLEFT", (v.hoverC - v.baseC + 0.5) * CELL, -(v.hoverR - v.baseR + 0.5) * CELL)
    v.hover:Show()
  else v.hover:Hide() end
end
function UM.SetStatus(text)
  local v = UM.v
  text = text or ""
  if text ~= v.statusText then v.statusText = text; v.status:SetText(text) end
end
-- the hint takes the width its text needs (up to UM.HINT_MAX) and the readout the rest, so they never meet
UM.HINT_MAX = 340
function UM.SetHint(text)
  local v = UM.v
  text = text or ""
  if text == v.hintText then return end
  v.hintText = text
  local hint = v.hint
  hint:SetWidth(0)   -- (unbounded while it is measured)
  hint:SetText(text)
  local w = 0
  if text ~= "" then
    w = tonumber(hint.GetUnboundedStringWidth and hint:GetUnboundedStringWidth())
      or tonumber(hint.GetStringWidth and hint:GetStringWidth()) or #text * 5.4
    w = min(ceil(w) + 4, UM.HINT_MAX)
  end
  hint:SetWidth(max(1, w))
  v.hintW = w
  v.statusW = FIELD_W - 12 - (w > 0 and w + 14 or 0)
  v.status:SetWidth(v.statusW)
end
function UM.HoverOff()
  local v = UM.v
  if not v or not v.hoverOn then return end
  v.hoverOn = false
  UM.PlaceHover()
  UM.SetStatus("")
end

-- the cell under the cursor (nil when the cursor is off the playfield)
function UM.CursorCell()
  local v = UM.v
  local x, y, inside = MK.CursorIn(v.field)
  if not x then return nil end
  return floor(y / CELL + v.camR), floor(x / CELL + v.camC), inside
end
-- a point of the playfield (its own units, y down) as a cell
function UM.PointCell(x, y)
  local v = UM.v
  return floor(y / CELL + v.camR), floor(x / CELL + v.camC)
end

local function short(name) return (name:gsub(" %(dug%)$", "")) end
UM.Short = short
local function matName(key) local m = TCF.MAT_BY_KEY[key]; return m and short(m.name) or key end
-- (v2) a count for the player: "96", "6,017", "2.1 million"
-- (V3 review) past the millions: billion to decillion, then "4.2 x 10^45" (a Deep pick's power far down)
UM.COUNT_NAMES = { "million", "billion", "trillion", "quadrillion", "quintillion", "sextillion", "septillion",
  "octillion", "nonillion", "decillion" }
function UM.Count(n)
  n = floor(tonumber(n) or 0)
  if n ~= n or n < 1e6 then return TCF.Commas(n ~= n and 0 or n) end
  if n == math.huge then n = 1.7e308 end
  local names = UM.COUNT_NAMES
  local u = 1e6
  for i = 1, #names do
    if n < u * 999.95 or i == #names and n < u * 1e3 then
      return (string.format("%.1f", n / u):gsub("%.0$", "")) .. " " .. names[i]
    end
    u = u * 1e3
  end
  local e = floor(math.log10(n))
  local mant = n / 10 ^ e
  if mant >= 9.95 then mant, e = mant / 10, e + 1 end
  return (string.format("%.1f", mant):gsub("%.0$", "")) .. " x 10^" .. e
end
-- a pick's power: "1.25", "65", "12,331", "4.2 trillion"
function UM.PowerText(p)
  p = tonumber(p) or 0
  if p >= 1000 then return UM.Count(floor(p + 0.5)) end
  return (string.format("%.2f", p):gsub("0+$", ""):gsub("%.$", ""))
end
-- "1 swing", "104 swings", "2.1 million swings"
function UM.SwingsText(n) return UM.Count(n) .. (n == 1 and " swing" or " swings") end
-- about how long t seconds is: "about 40 s", "about 3 minutes", "about 7 hours", "about 3 days"
function UM.TimeText(t)
  t = tonumber(t) or 0
  if t < 57.5 then return "about " .. max(5, floor(t / 5 + 0.5) * 5) .. " s" end
  local mins = t / 60
  if mins < 59.5 then local k = max(1, floor(mins + 0.5)); return "about " .. k .. (k == 1 and " minute" or " minutes") end
  local h = t / 3600
  if h < 47.5 then local k = max(1, floor(h + 0.5)); return "about " .. k .. (k == 1 and " hour" or " hours") end
  return "about " .. UM.Count(floor(h / 24 + 0.5)) .. " days"
end
-- what the readout says about a cell: "Iron vein, 5 swings (2 left), drops 1-2 Iron Ore, 25% Heavy Stone".
-- (v2) A block takes its real swings however many; over N.RING the readout adds about how long the swings
-- still to go take: "Blackrock, 104 swings (31 left), about 10 s, drops 1 Blackrock Chunk".
function UM.Readout(m, r, c, lit)
  local cl = m.claim
  local id = cl:Cell(r, c)
  local d = MN.BLOCKS[id]
  if not d then return "" end
  local L = r >= 0 and cl:LayerAt(r, c) or 1
  if r >= 0 and not lit and SHOWS_LIT[d.kind] then id = rockOf(L) or id; d = MN.BLOCKS[id] end
  if not MN.Diggable(id) then
    local name, _ = m:Describe(r, c)
    if r < 0 then
      local camp = UM.CampReadout and UM.CampReadout(r, c)
      if camp then return camp end
      if c == MN.CAMP_COL then return "Your camp, by the mine mouth." end
      if c == UM.SIGN_COL then return "The Fargodeep Claim's signpost, by the mine mouth." end
      if c == MN.MOUTH_COL or c == MN.MOUTH_COL + 1 then return "The mine mouth. Your cat's tunnels start below it." end
      return "The grass above the mine."
    end
    if d.kind == "air" and not cl:Ladder(r, c) and not cl:Item(r, c) then
      if UM.FIXED_LAMP[r * 2097152 + (c + 1048576)] then return "A candle the kobolds left burning. Click to walk here." end
      return "Open tunnel. Click to walk here."
    end
    return name or d.name
  end
  local hits = MN.Hits(MN.BlockH(id, r, L), m:Power(L))
  local out = d.name .. ", " .. UM.SwingsText(hits)
  local dmg = m:DamageAt(r, c)
  local left = max(0, hits - dmg)
  if dmg > 0 then out = out .. " (" .. UM.Count(left) .. " left)" end
  if hits > MN.N.RING then out = out .. ", " .. UM.TimeText(left * m:SwingTime()) end
  local kind = d.kind
  if kind == "ore" then
    out = out .. ", drops 1-2 " .. matName(MN.DropKey(d, L)) .. ", " .. floor(MN.ORE_STONE * 100 + 0.5) .. "% " .. matName(MN.Layer(L).stone)
  elseif kind == "seam" then
    out = out .. ", drops 1-2 " .. matName(d.drop[1])
  elseif kind == "rare" then
    out = out .. ", holds a rare find for your cat's profession"
  elseif kind == "chest" then
    out = out .. ", holds a handful of this layer's goods"
  elseif kind == "fill" then
    out = out .. ", gives its Dirt back"
  elseif d.drop then
    out = out .. ", drops " .. d.drop[2] .. " " .. matName(MN.DropKey(d, L))
    if d.drop2 then out = out .. " and " .. d.drop2[2] .. " " .. matName(d.drop2[1]) end
    if d.extra then out = out .. ", " .. floor(d.extra[2] * 100 + 0.5) .. "% " .. matName(d.extra[1]) end
    if d.worm then out = out .. ", sometimes an Earthworm" end
  end
  return out
end

local function slotAt(v, r, c)
  local j, i = r - v.baseR, c - v.baseC
  if j < 0 or j >= SR or i < 0 or i >= SC then return nil end
  return v.slots[j * SC + i + 1]
end
UM.UNSEEN = "Not seen yet. Your helmet lamp lights the rock near you, and lamps you place stay lit."
function UM.UpdateHover(force)
  local v = UM.v
  local m = v.m
  -- (M5 review) the Map and the camp card cover the playfield: no readout of the cells under them ((v2, step 7) nor the
  -- Journal, nor while the welcome back card is up)
  if v.mapShown or v.campShown or v.journalShown or v.welcomeShown then
    if v.hoverOn then UM.HoverOff() end
    return
  end
  local r, c, inside = UM.CursorCell()
  if not (r and inside) then
    if v.hoverOn then UM.HoverOff() end
    return
  end
  local moved = not v.hoverOn or v.hoverR ~= r or v.hoverC ~= c
  if moved then
    v.hoverOn, v.hoverR, v.hoverC = true, r, c
    UM.PlaceHover()
  end
  -- the readout changes with the cell, its damage and its light (worked out again only then)
  local s = slotAt(v, r, c)
  local fa = s and s.fa or 1
  -- (v2, step 6) ore that glints by ore sight reads as it is; (1.9.1) so does ore the cat has seen
  local lit = (s and (s.lit or s.known or s.sightOn)) or false
  local dmg = m:DamageAt(r, c)
  if moved or force or dmg ~= v.hoverDmg or lit ~= v.hoverLit or fa ~= v.hoverFa then
    v.hoverDmg, v.hoverLit, v.hoverFa = dmg, lit, fa
    -- a part of the mine nobody has seen tells nothing yet
    UM.SetStatus((fa >= 1 and not (s and s.sightOn)) and UM.UNSEEN or UM.Readout(m, r, c, lit))
  end
end

---------------------------------------------------------------- input
function UM.Press(button)
  local v = UM.v
  local m = v and v.m
  if not m or v.mapShown or v.campShown or v.journalShown or v.welcomeShown then return false end
  local r, c, inside = UM.CursorCell()
  if not (r and inside) then return false end
  -- a click on a camp building opens it
  if r < 0 and UM.CampClick and UM.CampClick(r, c, button) then return true end
  if button == "right" then return m:Press(r, c, "right") end
  v.pressed = true
  return m:Press(r, c, "left")
end
function UM.Lift()
  local v = UM.v
  if not v then return end
  v.pressed = false
  if v.m then v.m:Release() end
end
-- the mouse wheel looks around (shift: sideways); the view drifts back to the cat once it moves
UM.LOOK_MAX_R, UM.LOOK_MAX_C, UM.LOOK_STEP = 40, 24, 2
function UM.Wheel(delta)
  local v = UM.v
  if not v then return end
  if v.mapShown then if UM.MapWheel then UM.MapWheel(delta) end; return end
  if v.campShown then if UM.CampScroll then UM.CampScroll((tonumber(delta) or 0) > 0 and -1 or 1) end; return end
  if v.journalShown then if UM.JournalScroll then UM.JournalScroll((tonumber(delta) or 0) > 0 and -1 or 1) end; return end
  local d = (tonumber(delta) or 0) > 0 and -1 or 1
  if IsShiftKeyDown and IsShiftKeyDown() then
    v.lookC = max(-UM.LOOK_MAX_C, min(UM.LOOK_MAX_C, v.lookC + d * UM.LOOK_STEP))
  else
    v.lookR = max(-UM.LOOK_MAX_R, min(UM.LOOK_MAX_R, v.lookR + d * UM.LOOK_STEP))
  end
  v.lookCell = v.m and seenKey(v.m.r, v.m.c) or nil
end

---------------------------------------------------------------- the camera
-- (v2) only the sky bounds the camera: the mine has no other edge
function UM.CamTarget(v, rowF, colF)
  local tr = rowF - 4 + v.lookR
  local tc = colF - (COLS - 1) / 2 + v.lookC
  tr = max(CAM_MIN, tr)
  return tr, tc
end

---------------------------------------------------------------- one frame
function UM.Render(e)
  local v = UM.v
  local m = v.m
  local rowF, colF = m:CatPos()
  -- looking around eases back once the cat walks off
  local cellNow = seenKey(m.r, m.c)
  if (v.lookR ~= 0 or v.lookC ~= 0) and v.lookCell and cellNow ~= v.lookCell then
    local k = max(0, 1 - e * 3)
    v.lookR, v.lookC = v.lookR * k, v.lookC * k
    if abs(v.lookR) < 0.05 then v.lookR = 0 end
    if abs(v.lookC) < 0.05 then v.lookC = 0 end
  end
  local tr, tc = UM.CamTarget(v, rowF, colF)
  local k = min(1, e * 8)
  if abs(tr - v.camR) > 20 or abs(tc - v.camC) > 20 or v.snap then v.camR, v.camC, v.snap = tr, tc, nil
  else v.camR, v.camC = v.camR + (tr - v.camR) * k, v.camC + (tc - v.camC) * k end
  if abs(tr - v.camR) < 0.002 then v.camR = tr end
  if abs(tc - v.camC) < 0.002 then v.camC = tc end
  local bR, bC = floor(v.camR), floor(v.camC)
  local fR, fC = v.camR - bR, v.camC - bC
  local lrq = m:LightRadius()
  if bR ~= v.baseR or bC ~= v.baseC then
    local dr, dc = v.baseR and (bR - v.baseR) or 0, v.baseC and (bC - v.baseC) or 0
    v.baseR, v.baseC = bR, bC
    -- particles and floats keep their place in the mine
    if dr ~= 0 or dc ~= 0 then v.P:Shift(-dc * CELL, -dr * CELL); v.F:Shift(-dc * CELL, -dr * CELL) end
    UM.Reskin()
  elseif cellNow ~= v.catCell or lrq ~= v.lightQ or v.dirty then
    UM.Reskin()
  end
  local hoverStale = cellNow ~= v.catCell or v.dirty
  v.catCell, v.lightQ, v.dirty = cellNow, lrq, nil
  -- one SetPoint a frame for every cell
  if fR ~= v.fR or fC ~= v.fC then
    v.fR, v.fC = fR, fC
    v.grid:SetPoint("TOPLEFT", v.field, "TOPLEFT", -fC * CELL, fR * CELL)
  end
  if v.camR ~= v.wallR or v.camC ~= v.wallC then
    v.wallR, v.wallC = v.camR, v.camC
    UM.PlaceBackdrop()
  end
  -- (1.9.1) the helmet lamp's light, where the cat is now (no lag behind it mid-step)
  UM.Light(v, rowF, colF, v.lightAll)
  v.lightAll = nil
  v.t = (v.t or 0) + e
  local t = v.t
  UM.RenderCat(m, e, rowF, colF)
  -- glints breathe
  for i = 1, v.nGlints do
    local s = v.glints[i]
    s.glint:SetAlpha(0.25 + 0.3 * (0.5 + 0.5 * sin(t * 2.2 + (s.phase or 0))))
  end
  for i = 1, v.nSights do
    local s = v.sights[i]
    s.sight:SetAlpha(0.35 + 0.4 * (0.5 + 0.5 * sin(t * 2.6 + (s.phase or 0))))
  end
  -- the liquids' two frames
  v.liqT = (v.liqT or 0) + e
  if v.liqT >= 0.4 then
    v.liqT = v.liqT - 0.4
    v.liqF = 1 - (v.liqF or 0)
    for i = 1, v.nLiqs do
      local s = v.liqs[i]
      local q = LIQ_TC[s.liq + v.liqF]
      s.base:SetTexCoord(q[1], q[2], q[3], q[4])
    end
  end
  -- (1.9.1) now and then a drop falls from a dripping ceiling of the Deadmines in the light
  if v.nDrips > 0 then
    v.dripT = v.dripT + e
    if v.dripT >= UM.DRIP_GAP then
      v.dripT = 0
      local s = v.drips[random(1, v.nDrips)]
      if s.fa <= 0.45 then v.P:Emit(s.x + 8 + random() * 24, -s.y + 24, 1, "drip") end
    end
  end
  -- the struck block's little shake
  local sh = v.struck
  if sh then
    sh.t = sh.t - e
    local s = sh.slot
    local dx = sh.t > 0 and ((sh.t * 100) % 2 < 1 and 1 or -1) or 0
    s.base:SetPoint("TOPLEFT", v.grid, "TOPLEFT", s.x + dx, s.y)
    s.crack:SetPoint("TOPLEFT", v.grid, "TOPLEFT", s.x + dx, s.y)
    if sh.t <= 0 then v.struck = nil end
  end
  v.P:Update(e); v.F:Update(e)
  -- the screen bump moves the whole playfield
  local dx, dy = v.S:Update(e)
  if dx ~= 0 or dy ~= 0 or v.shaking then
    v.shaking = (dx ~= 0 or dy ~= 0)
    v.field:ClearAllPoints(); v.field:SetPoint("TOPLEFT", v.holder, "TOPLEFT", dx, dy)
  end
  if UM.RenderHaul then UM.RenderHaul(e) end
  if UM.CampFrame then UM.CampFrame(e) end
  if UM.RenderFinish then UM.RenderFinish(e) end
  -- (v2, step 7) the curios' sparkles, the Journal button (UI_MineJournal.lua)
  if UM.RenderJournal then UM.RenderJournal(e) end
  UM.UpdateHover(hoverStale)
end

-- the struck block's shake ends: its textures back on their own spot
local STRUCK = { slot = nil, t = 0 }
function UM.Strike(s)
  local v = UM.v
  UM.Unshake()
  STRUCK.slot, STRUCK.t = s, 0.08
  v.struck = STRUCK
end
function UM.Unshake()
  local v = UM.v
  local sh = v.struck
  if not sh then return end
  v.struck = nil
  local s = sh.slot
  s.base:SetPoint("TOPLEFT", v.grid, "TOPLEFT", s.x, s.y)
  s.crack:SetPoint("TOPLEFT", v.grid, "TOPLEFT", s.x, s.y)
end

-- world cell (r, c) centre in grid coordinates (y down)
function UM.CellXY(r, c)
  local v = UM.v
  return (c - (v.baseC or 0) + 0.5) * CELL, (r - (v.baseR or 0) + 0.5) * CELL
end
-- a point of the grid (x, y down) in the root's units (where the flying drops are)
function UM.GridToRoot(x, y)
  local v = UM.v
  local fs = v.fs or 1
  local oy = v.compact and UM.HUD_H or 0
  return (x - (v.fC or 0) * CELL) * fs, (oy + y - (v.fR or 0) * CELL) * fs
end

---------------------------------------------------------------- the cat, its light and its pick
function UM.RenderCat(m, e, rowF, colF)
  local v = UM.v
  local x = (colF - v.baseC + 0.5) * CELL
  local yb = (rowF - v.baseR + 1) * CELL
  v.catHolder:ClearAllPoints()
  v.catHolder:SetPoint("BOTTOM", v.grid, "TOPLEFT", x, -yb + 2)
  -- the helmet lamp's warm light follows the cat
  local lr = UM.lr or m:LightRadius()
  local gs = (lr * 2 + 2.2) * CELL
  local t = v.t or 0
  -- (1.9.1) it fades out in daylight
  local flick = (0.3 + 0.04 * sin(t * 13) * sin(t * 5.3)) * (1 - (v.catDay or 0))
  v.lightGlow:ClearAllPoints(); v.lightGlow:SetPoint("CENTER", v.grid, "TOPLEFT", x, -(yb - CELL / 2))
  if gs ~= v.glowSize then v.glowSize = gs; v.lightGlow:SetSize(gs, gs) end
  v.lightGlow:SetAlpha(flick)
  v.flame:SetAlpha(0.55 + 0.35 * sin(t * 17) * sin(t * 7))
  UM.RenderPick(m, e)
end

-- the pick swings around the cat's paw: a wind-up, then the strike over the rest of the swing (an arc
-- down for a dig below, up for one above), then it springs back to rest. Every swing winds up from
-- wherever the pick is (held digging: from the end of the last strike), never from a snap to rest.
UM.PICK_REST = 22
function UM.RenderPick(m, e)
  local v = UM.v
  local face = v.face or 1
  local cat = v.cat.frame
  if face ~= v.pickFace then
    v.pickFace = face
    for _, tx in ipairs(v.pick) do
      tx:ClearAllPoints()
      tx:SetPoint("CENTER", cat, "TOPLEFT", face > 0 and 32 or 16, -37)
      if face > 0 then tx:SetTexCoord(0, 1, 0, 1) else tx:SetTexCoord(1, 0, 0, 1) end
    end
  end
  local a
  if m.swinging and not m.moving then
    local p = min(1, m.swingT / max(0.05, m.swingDur))
    local A0, A1 = -40, 70
    local dr = m.sr - m.r
    if dr == 1 then A0, A1 = -35, 125 elseif dr == -1 then A0, A1 = 60, -20 end
    local from = v.pickFrom or UM.PICK_REST
    if p < 0.4 then
      local q = p / 0.4
      a = from + (A0 - from) * (1 - (1 - q) * (1 - q))
    else
      local q = (p - 0.4) / 0.6
      a = A0 + (A1 - A0) * q * q
    end
    v.pickP = p
  else
    v.pickP = nil
    a = v.pickA + (UM.PICK_REST - v.pickA) * min(1, e * 12)
  end
  v.pickA = a
  local r = (face > 0 and -1 or 1) * rad(a)
  for _, tx in ipairs(v.pick) do if tx.SetRotation then tx:SetRotation(r) end end
end

-- the pick head's colour by pick (Old Kobold to Shadowforge)
UM.PICK_TINT = { { 0.95, 0.6, 0.35 }, { 0.85, 0.62, 0.35 }, { 0.72, 0.74, 0.8 }, { 0.6, 0.9, 0.85 },
                 { 0.55, 0.85, 0.55 }, { 0.6, 0.32, 0.3 } }

---------------------------------------------------------------- the miner's events
-- option tables made once (Emit only reads them; colours are set just before each use)
local O_CHIPS = { color = nil, angle = 0, spread = 1.6 }
local O_BURST = { color = nil, spread = 2.6 }
local O_DUST = { color = nil }
local O_GOLD = { color = { 1, 0.85, 0.35 } }
local GOLDC, GREY, WHITE, GREEN = { 1, 0.85, 0.3 }, { 0.82, 0.8, 0.78 }, { 1, 1, 1 }, { 0.55, 1, 0.55 }
UM.GOLDC, UM.GREY = GOLDC, GREY
local function tintOf(id) local d = MN.BLOCKS[id]; return d and d.tint or GREY end
function UM.Float(text, r, c, col, big)
  local v = UM.v
  local x, y = UM.CellXY(r, c)
  v.F:Add(text, x, y - 10, col, big)
end

local CANT_PLACE = {
  outside = "Your cat can't place that there.",
  far = "Too far. Your cat places things within 2 cells.",
  blocked = "Only in an open cell.",
  taken = "Something is already there.",
  cat = "Not where your cat stands.",
  none = "None in your Bag.",
  nothing = "Pick something to place first.",
}
UM.CANT_PLACE = CANT_PLACE

local ON = {}
UM.ON = ON
ON.swing = function(v, m, ev)
  v.pickFrom = v.pickA
  if ev.c ~= m.c then v.face = ev.c > m.c and 1 or -1 end
end
ON.hit = function(v, m, ev)
  local id = m.claim:Cell(ev.r, ev.c)
  local x, y = UM.CellXY(ev.r, ev.c)
  local dr, dc = m.r - ev.r, m.c - ev.c
  O_CHIPS.color = tintOf(id)
  O_CHIPS.angle = (dr < 0 and pi / 2) or (dr > 0 and -pi / 2) or (dc > 0 and 0.4) or (pi - 0.4)
  v.P:Emit(x + dc * 16, y + dr * 16, 3 + random(0, 2), "chips", O_CHIPS)
  local d = MN.BLOCKS[id]
  if d and SHOWS_LIT[d.kind] then v.P:Emit(x + dc * 14, y + dr * 14, 3, "sparks") end
  local s = slotAt(v, ev.r, ev.c)
  if s then UM.Strike(s) end
  v.dirty = true
  v.cat:Tap(v.face > 0 and "R" or "L")
  v.cat:SetFaceFor("focus", 0.5)
  UM.Sound("click")
end
ON["break"] = function(v, m, ev)
  local d = MN.BLOCKS[ev.a] or {}
  local x, y = UM.CellXY(ev.r, ev.c)
  O_DUST.color = d.tint or GREY
  O_BURST.color = d.tint or GREY
  v.P:Emit(x, y, 6, "dust", O_DUST)
  v.P:Emit(x, y, 6, "chips", O_BURST)
  -- a small screen bump when ore (or a gem, a rare node) breaks
  if SHOWS_LIT[d.kind] and d.kind ~= "chest" then v.S:Kick(2.5, 0.16) end
  v.dirty = true
  v.panelDirty = true
  UM.brokeAt = v.t
  if UM.OnBreak then UM.OnBreak(v, m, ev, d) end
end
ON.drop = function(v, m, ev) if UM.OnDrop then UM.OnDrop(v, m, ev) end end
ON.chest = function(v, m, ev)
  local x, y = UM.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 1, "ring"); v.P:Emit(x, y, 14, "sparkle", O_GOLD)
  local lm = MN.LandmarkByKey(ev.a)
  UM.Float(lm and lm.name or "Old chest", ev.r, ev.c, GOLDC, true)
  v.cat:SetFaceFor("sparkle", 2.5)
  UM.Sound("rare")
  if UM.OnChest then UM.OnChest(v, m, ev) end
end
ON.rare = function(v, m, ev)
  local x, y = UM.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 1, "ring"); v.P:Emit(x, y, 18, "sparkle", O_GOLD)
  local mat = TCF.MAT_BY_KEY[ev.a]
  UM.Float("Rare find: " .. (mat and mat.name or ""), ev.r, ev.c, { 0.85, 0.55, 1 }, true)
  v.cat:SetFaceFor("sparkle", 3)
  v.S:Kick(3, 0.2)
end
ON.layer = function(v, m, ev)
  local L = MN.Layer(ev.a)
  if not L then return end
  local x, y = UM.CellXY(m.r, m.c)
  v.P:Emit(x, y, 1, "ring"); v.P:Emit(x, y, 16, "sparkle", O_GOLD)
  UM.Float(L.deep and MN.LayerTitle(ev.a) or L.name, m.r - 1, m.c, GOLDC, true)
  if (ev.b or 0) > 0 then UM.Float("+" .. TCF.Commas(ev.b) .. " TapCoins", m.r, m.c, GREEN)
  elseif (ev.x or 0) > 0 then
    -- (v2) its TapCoins wait for the pick one layer behind it
    local _, pick = MN.LayerCoinsPick(ev.a)
    UM.Float(TCF.Commas(ev.x) .. " TapCoins with the " .. pick.name, m.r, m.c, GREY)
  end
  v.cat:SetFaceFor("sparkle", 2.5)
  UM.Sound("ach")
  v.panelDirty = true
end
-- (v2) a pick made at the camp pays a layer's waiting TapCoins
ON.layercoins = function(v, m, ev)
  UM.Float("+" .. TCF.Commas(ev.b or 0) .. " TapCoins", m.r, m.c, GREEN)
  v.panelDirty = true
end
ON.fall = function(v, m, ev) v.dirty = true end
ON.place = function(v, m, ev)
  local x, y = UM.CellXY(ev.r, ev.c)
  O_DUST.color = GREY
  v.P:Emit(x, y + 10, 4, "dust", O_DUST)
  v.dirty = true
  v.panelDirty = true
  if UM.OnPlace then UM.OnPlace(v, m, ev) end
end
ON.pickup = function(v, m, ev) v.dirty = true; v.panelDirty = true end
ON.cant = function(v, m, ev) UM.Float("Your cat can't dig that.", ev.r, ev.c, GREY) end
ON.cantplace = function(v, m, ev)
  if ev.a == "noladders" then UM.Float(UM.NoLaddersText(), ev.r, ev.c, WHITE); return end
  UM.Float(CANT_PLACE[ev.a] or CANT_PLACE.outside, ev.r, ev.c, GREY)
end
-- (1.9.1, M7) the cat made ladders by itself (MineClimb.lua), or has none and nothing to make them from
ON.laddermade = function(v, m, ev)
  local k = MN.LadderKind(TCF)
  UM.Float(string.format("+%s %s (%s %s)", TCF.Commas(ev.a or 0), k.plural, TCF.Commas(ev.b or 0), k.matName), m.r - 1, m.c, GREEN)
  v.panelDirty = true
end
ON.noladders = function(v, m, ev) UM.Float(UM.NoLaddersText(), m.r - 1, m.c, WHITE); v.panelDirty = true end
-- (short: a float is one line for a second; the hint line under the playfield says what to do, UI_MineClimb.lua)
function UM.NoLaddersText()
  return "Out of ladders and " .. MN.LadderKind(TCF).noun
end
ON.far = function(v, m, ev) UM.Float(CANT_PLACE.far, ev.r, ev.c, GREY) end
ON.nopath = function(v, m, ev) UM.Float("Your cat can't get there yet.", ev.r, ev.c, GREY) end
ON.holdmax = function(v, m, ev) UM.Float("12 blocks a press. Press again to go on.", m.r, m.c, WHITE) end
ON.travel = function(v, m, ev) v.dirty = true; if UM.OnTravel then UM.OnTravel(v, m, ev) end end

function UM.HandleEvents(m)
  local v = UM.v
  local list, n = m:PopEvents()
  for i = 1, n do
    local ev = list[i]
    local h = ON[ev.kind]
    if h then h(v, m, ev) end
  end
end

---------------------------------------------------------------- the view: open, close, frames
function UM.Attach(m)
  local v = UM.v
  v.m = m
  v.P:Clear(); v.F:Clear()
  UM.Unshake()
  for _, s in ipairs(v.slots) do s.key = -1; s.fa = -1; s.gl = nil; s.ck = nil end
  v.baseR, v.baseC, v.catCell, v.fR, v.fC, v.wallR, v.wallC = nil, nil, nil, nil, nil, nil, nil
  v.skyOn, v.skyFillOn, v.far2On, v.nbTop = nil, nil, nil, nil
  v.skyFar:Hide(); v.skyNear:Hide(); v.skyFill:Hide(); v.far2:Hide()
  v.lookR, v.lookC, v.snap = 0, 0, true
  v.face, v.pickFace = 1, nil
  if m then
    local rowF, colF = m:CatPos()
    v.camR, v.camC = UM.CamTarget(v, rowF, colF)
    UM.ApplyLook()
    UM.TintPick()
  end
  v.panelDirty = true
  if UM.OnAttach then UM.OnAttach(v, m) end
end
-- the cat wears this cat's looks, with the candle helmet in place of a hat and the pick in place of
-- its weapons (again when another cat is picked while the mine is open, and each time the view shows)
UM.MINE_BARE = { "head", "main", "off" }
function UM.ApplyLook()
  local v = UM.v
  if not v then return end
  v.lookClass = TCF.db and TCF.db.class
  local ok, look = pcall(TCF.GetAppearance, TCF)
  if ok and type(look) == "table" then
    local l = {}
    for k, x in pairs(look) do l[k] = x end
    for _, k in ipairs(UM.MINE_BARE) do l[k] = nil end
    pcall(v.cat.ApplyAppearance, v.cat, l)
  end
end
function UM.TintPick()
  local v = UM.v
  local m = v and v.m
  if not m then return end
  -- (v2, step 6) a pick finish (MineLadder.lua): its head colour, if it has one, and its edge and marks (UI_MineLadder.lua)
  local fin = MN.WornFinish and MN.WornFinish(m.sv)
  -- a star finish is known by its number, a Journal finish by its key ("j:3"): each one a new look
  local id = fin and (fin.journal and fin.key or fin.n) or 0
  local pick = m.sv.up.pick
  if v.pickTint ~= pick or v.pickFin ~= id then
    v.pickTint, v.pickFin = pick, id
    local col = (fin and fin.head) or UM.PICK_TINT[m.sv.up.pick] or UM.PICK_TINT[1]
    v.pick[2]:SetVertexColor(col[1], col[2], col[3])
    if UM.ApplyFinish then UM.ApplyFinish(fin) end
  end
end

UM.MAX_STEP = 0.25   -- a long frame (a hitch, the window coming back) never runs more than this at once
function UM.OnUpdate(view, e)
  local v = UM.v
  e = tonumber(e) or 0
  if e < 0 then e = 0 elseif e > UM.MAX_STEP then e = UM.MAX_STEP end
  local m = TCF:Miner()
  if m ~= v.m then UM.Attach(m)
  elseif v.lookClass ~= TCF.db.class then UM.ApplyLook(); v.panelDirty = true; v.dirty = true end   -- ((1.9.1, M7) and its ladders)
  -- a release missed outside the playfield never leaves the cat swinging
  if v.pressed and IsMouseButtonDown and not IsMouseButtonDown("LeftButton") then UM.Lift() end
  m:Step(e)
  UM.HandleEvents(m)
  UM.Render(e)
  -- the panel: at once after an event that changes it, and once a second when anything it shows has changed
  -- (a number made from what it reads: the once-a-second look makes no garbage)
  v.panelT = (v.panelT or 0) - e
  if v.panelDirty or (v.panelT <= 0 and UM.PanelChanged and UM.PanelChanged(v, m)) then
    v.panelT, v.panelDirty = 1, nil
    if UM.RefreshPanel then UM.RefreshPanel() end
  elseif v.panelT <= 0 then
    v.panelT = 1
  end
end

function UM.OnOpened(view)
  local v = UM.v
  v.trip = 0
  if UM.ClearHaul then UM.ClearHaul() end
  UM.Attach(TCF:Miner())
end
function UM.OnClosed(view)
  local v = UM.v
  UM.Lift()
  UM.HoverOff()
  if UM.CloseMap then UM.CloseMap() end
  if UM.CloseCamp then UM.CloseCamp() end
end

function UM.Build(win)
  local v = MK.Takeover(win, {
    key = "mine", title = "The Fargodeep Claim", sub = "", wideSub = true, titleSize = 14,
    backTip = "Back to the Professions page. Your cat stays right where it is, and you can come back at any time.",
    onOpen = function(view) UM.OnOpened(view) end,
    onClose = function(view) UM.OnClosed(view) end,
    onLayout = function(view, mode, k) UM.Layout(view, mode, k) end,
  })
  UM.v = v
  TCF.mineView = v
  UM.BuildField(v)
  if UM.BuildPanel then UM.BuildPanel(v) end
  v:SetScript("OnUpdate", function(self, e) UM.OnUpdate(self, e) end)
  v:SetScript("OnHide", function() UM.Lift() end)
  v:SetScript("OnShow", function() if UM.v and UM.v.m then UM.ApplyLook(); UM.v.panelDirty = true end end)
  return v
end

-- opens the mine screen (builds it the first time)
function UM.Open()
  if not TCF.window and TCF.CreateWindow then TCF:CreateWindow() end
  local win = TCF.window
  if not win then return false end
  if not win:IsShown() then win:Show() end
  if not UM.v then UM.Build(win) end
  return UM.v:Open()
end
function TCF:OpenMine() return UM.Open() end

---------------------------------------------------------------- layouts: full and narrow, or compact
-- full: the playfield at 1:1 with the side panel; compact: a HUD row over a playfield scaled to the
-- width, the view made taller and set at the top of the page area
UM.VIEW_H = 494
UM.COMPACT_ROOT_H = floor((UM.HUD_H + FIELD_H + STATUS_H + 4 + UM.HAUL.h) * UM.COMPACT_SCALE + 0.5)
UM.COMPACT_VIEW_H = 6 + UM.COMPACT_ROOT_H + 8
function UM.Layout(view, mode, k)
  local v = UM.v
  if not v then return end
  local compact = mode == "compact"
  v.compact = compact
  local fs = compact and UM.COMPACT_SCALE or 1
  v.fs = fs
  v.holder:SetScale(fs)
  v.holder:ClearAllPoints()
  v.holder:SetPoint("TOPLEFT", v.root, "TOPLEFT", 0, compact and -UM.HUD_H or 0)
  view:SetHeight(compact and UM.COMPACT_VIEW_H or UM.VIEW_H)
  v.root:SetHeight(compact and UM.COMPACT_ROOT_H or UM.ROOT_H)
  if compact and TCF.window and TCF.WIN_COMPACT then
    -- at the top of the page area (the mine is taller than the Casino's table)
    local C, win = TCF.WIN_COMPACT, TCF.window
    local top = -C.PAGE_Y
    view:ClearAllPoints(); view:SetPoint("TOPLEFT", win, "TOPLEFT", C.X / k, -(top + 60 * k) / k)
    if view.sign then view.sign:ClearAllPoints(); view.sign:SetPoint("TOPLEFT", win, "TOPLEFT", C.X / k, -top / k) end
  end
  if UM.LayoutPanel then UM.LayoutPanel(compact) end
  v.panelDirty = true
end

---------------------------------------------------------------- test mode boosts (TestTools.lua)
-- (1.9.1) the light's memory as a /reload leaves it: only what the dug cells and the lamps work out
if TCF.RegisterTestBoost then
  TCF.RegisterTestBoost("Mine", "mineseenforget", "Mine: forget what was seen this session (as after a reload)", function(self)
    UM.seen, UM.nSeen = {}, 0
    if UM.v then UM.v.dirty = true end
  end)
end

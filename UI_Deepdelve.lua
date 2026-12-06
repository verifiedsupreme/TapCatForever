-- TapCatForever: Deepdelve's scene (1.8.0). Deepdelve.lua holds every rule; this file only draws a
-- dive and reads its events (TCF.ddDive:PopEvents()), it never decides one. UI_DeepdelvePanel.lua
-- adds the side panel, the compact HUD, the Dive Report and the "Head up?" question;
-- UI_DeepdelveHub.lua the Hub (the mine entrance between dives), the Professions header button,
-- the Mining card and the test boosts.
--
-- The takeover (UI_ProfGames.lua) covers the window like the Casino. Inside its 870 x 456 area:
--   the playfield (640 x 440, 16 columns x 11 rows of 40 px, clipped), the status strip under it
--   (640 x 16, hover text) and the side panel (214 x 440) on the right. In the compact window the
--   side panel folds into two HUD rows above the playfield, and the playfield is scaled to the width.
-- Drawing (design 1.4): 16 x 12 cell slots of 4 pooled textures each (base, crack, glint, fog),
--   anchored ONCE to one `grid` frame; scrolling moves only that frame (one SetPoint a frame) and a
--   new top row re-skins the slots (cached, so only changed textures are touched). Fog is worked out
--   when the cat changes cell, the light changes or the top row changes, never every frame. The
--   cat, loot, the record line, hover and path dots ride on frames anchored to the grid.
--   Particles, floats and the cat's tween are the only things updated every frame.
-- Logic runs at a fixed 20 Hz through dive:Advance (at most 4 steps a frame).
local ADDON, TCF = ...
local floor, ceil, min, max, abs, sqrt = math.floor, math.ceil, math.min, math.max, math.abs, math.sqrt
local sin, cos, pi, rad = math.sin, math.cos, math.pi, math.rad

TCF.UI = TCF.UI or {}
local UD = TCF.UI.DD or {}
TCF.UI.DD = UD
local ART = TCF.ART_PATH .. "deepdelve\\"
UD.ART = ART

local CELL, COLS, VROWS, SROWS = 40, 16, 11, 12
local FIELD_W, FIELD_H = 640, 440
local CAM_MIN = -4            -- the sky over the grass line shows when the cat starts at the surface
UD.CELL, UD.COLS, UD.VROWS, UD.SROWS, UD.CAM_MIN = CELL, COLS, VROWS, SROWS, CAM_MIN
UD.FIELD = { x = 0, y = 0, w = FIELD_W, h = FIELD_H }
UD.STATUS = { x = 0, y = FIELD_H, w = FIELD_W, h = 16 }
UD.PANEL = { x = 656, y = 0, w = 214, h = 440 }
UD.HUD_H = 42                 -- the compact HUD rows (in playfield units)
UD.COMPACT_SCALE = 870 / 640  -- the compact playfield fills the width

---------------------------------------------------------------- art layout (tools/make_deepdelve_art.py)
-- tiles_<biome>.tga: 8 x 8 cells of 64 px in this order (block key, variants)
UD.ATLAS = {
  [1] = { { "dirt", 4 }, { "clay", 2 }, { "gravel", 2 }, { "roots", 2 }, { "grass", 2 }, { "o_copper", 2 }, { "g_malachite", 1 },
          { "geode_topsoil", 1 }, { "chest", 1 }, { "oldcart", 1 } },
  [2] = { { "sandstone", 4 }, { "clay", 2 }, { "gravel", 2 }, { "o_copper", 2 }, { "o_tin", 2 }, { "g_malachite", 1 }, { "g_tigerseye", 1 },
          { "geode_copper", 1 }, { "relic_candle", 1 }, { "cache_tattered", 1 }, { "chest", 1 }, { "oldcart", 1 } },
  [3] = { { "stone", 4 }, { "o_tin", 2 }, { "o_silver", 2 }, { "o_copper", 2 }, { "g_shadowgem", 1 }, { "g_mossagate", 1 }, { "g_moonstone", 1 },
          { "loose_stone", 2 }, { "water_stone", 1 }, { "gas_stone", 1 }, { "hot_stone", 1 }, { "r_blackdiamond", 1 },
          { "geode_deadmines", 1 }, { "relic_lamp", 1 }, { "cache_tattered", 1 }, { "chest", 1 }, { "oldcart", 1 } },
  [4] = { { "granite", 4 }, { "o_iron", 2 }, { "o_gold", 2 }, { "o_tin", 2 }, { "g_jade", 1 }, { "g_citrine", 1 }, { "g_moonstone", 1 },
          { "loose_granite", 2 }, { "water_granite", 1 }, { "gas_granite", 1 }, { "hot_granite", 1 }, { "r_blackdiamond", 1 },
          { "geode_silverstream", 1 }, { "relic_compass", 1 }, { "cache_old", 1 }, { "chest", 1 }, { "oldcart", 1 } },
  [5] = { { "slate", 4 }, { "o_mithril", 2 }, { "o_truesilver", 2 }, { "o_gold", 2 }, { "g_aquamarine", 1 }, { "g_citrine", 1 },
          { "loose_slate", 2 }, { "water_slate", 1 }, { "gas_slate", 1 }, { "hot_slate", 1 }, { "r_blackdiamond", 1 },
          { "r_starruby", 1 }, { "geode_uldaman", 1 }, { "relic_idol", 1 }, { "cache_old", 1 }, { "chest", 1 }, { "oldcart", 1 } },
  [6] = { { "basalt", 4 }, { "o_thorium", 2 }, { "o_truesilver", 2 }, { "o_arcane", 2 }, { "g_opal", 1 }, { "g_emerald", 1 },
          { "g_sapphire", 1 }, { "g_diamond", 1 }, { "loose_basalt", 2 }, { "water_basalt", 1 }, { "gas_basalt", 1 },
          { "hot_basalt", 1 }, { "magma", 2 }, { "o_obsidian", 2 }, { "r_blackdiamond", 1 }, { "r_starruby", 1 },
          { "geode_cauldron", 1 }, { "relic_seal", 1 }, { "cache_ancient", 1 }, { "chest", 1 }, { "oldcart", 1 } },
  -- (M7) the deep halls
  [7] = { { "blackrock", 4 }, { "o_darkiron", 2 }, { "o_thorium", 2 }, { "g_diamond", 1 }, { "g_emerald", 1 }, { "g_sapphire", 1 },
          { "loose_blackrock", 2 }, { "water_blackrock", 1 }, { "gas_blackrock", 1 }, { "hot_blackrock", 1 }, { "magma", 2 }, { "o_obsidian", 2 },
          { "r_blackdiamond", 1 }, { "r_starruby", 1 }, { "r_bloodmountain", 1 }, { "geode_brd", 1 }, { "relic_key", 1 }, { "relic_mug", 1 },
          { "keg", 1 }, { "cache_ancient", 1 }, { "cache_pirate", 1 }, { "chest", 1 }, { "oldcart", 1 }, { "smuggler", 1 } },
  [8] = { { "magma", 4 }, { "o_obsidian", 2 }, { "o_darkiron", 2 }, { "loose_magma", 2 }, { "water_magma", 1 }, { "gas_magma", 1 },
          { "hot_magma", 1 }, { "r_blackdiamond", 1 }, { "r_starruby", 1 }, { "r_bloodmountain", 1 }, { "geode_magma", 1 },
          { "geode_magma_low", 1 }, { "relic_fiery", 1 }, { "cache_pirate", 1 }, { "chest", 1 }, { "oldcart", 1 } },
  [9] = { { "corerock", 4 }, { "o_elementium", 2 }, { "o_sulfuron", 2 }, { "o_obsidian", 2 }, { "loose_corerock", 2 }, { "water_corerock", 1 },
          { "gas_corerock", 1 }, { "hot_corerock", 1 }, { "magma", 2 }, { "r_blackdiamond", 1 }, { "r_starruby", 1 }, { "r_bloodmountain", 1 },
          { "geode_mc", 1 }, { "relic_lavacore", 1 }, { "relic_ingot", 1 }, { "relic_rune", 1 }, { "rune", 1 }, { "cache_pirate", 1 }, { "chest", 1 }, { "oldcart", 1 } },
}
-- liquid.tga: 8 x 2 cells of 64 px (two frames each: water, the water's top, lava, the lava's top, then gas)
UD.LIQUID = { water = 0, waterTop = 2, lava = 4, lavaTop = 6, gas = 8 }
-- props.tga: 4 x 4 cells of 64 px
UD.PROPS = { "ladder", "cart", "cage", "shaft", "bedrock", "rock", "ore", "gem",
             "sulfuron", "rail", "hover", "dot", "glint", "dash", "warn", "loot" }
-- hud.tga: 8 x 2 cells of 32 px
UD.HUD = { "paw", "pawEmpty", "lantern", "ladder", "cart", "lockbox", "glimmer", "pouch",
           "cat", "record", "rope", "clock", "skull", "star", "arrow", "lift" }
UD.TEXTURES = { "tiles_1", "tiles_2", "tiles_3", "tiles_4", "tiles_5", "tiles_6", "tiles_7", "tiles_8", "tiles_9",
                "wall_1", "wall_2", "wall_3", "wall_4", "wall_5", "wall_6", "wall_7", "wall_8", "wall_9", "liquid", "creatures", "props", "cracks", "drill",
                "hud", "cat_helm", "pick_handle", "pick_head", "panel", "gauge", "sign", "sky", "surface",
                "geode_table", "geode_shell", "geode_inside", "crystal", "map", "xmark" }

-- texture coordinates of cell i (0-based) in an atlas of n x m cells, inset half a texel so
-- neighbouring tiles never bleed
local function cellCoords(i, n, m, px)
  local cx, cy = i % n, floor(i / n)
  local hu, hv = 0.5 / (px * n), 0.5 / (px * m)
  return { cx / n + hu, (cx + 1) / n - hu, cy / m + hv, (cy + 1) / m - hv }
end
UD.CellCoords = cellCoords
local TILE_TC, PROP_TC, HUD_TC = {}, {}, {}
for i = 0, 63 do TILE_TC[i] = cellCoords(i, 8, 8, 64) end
for i, name in ipairs(UD.PROPS) do PROP_TC[name] = cellCoords(i - 1, 4, 4, 64) end
for i, name in ipairs(UD.HUD) do HUD_TC[name] = cellCoords(i - 1, 8, 2, 32) end
local LIQ_TC = {}
for i = 0, 15 do LIQ_TC[i] = cellCoords(i, 8, 2, 64) end
UD.PROP_TC, UD.HUD_TC, UD.LIQ_TC = PROP_TC, HUD_TC, LIQ_TC

-- block id -> { [biome] = list of cells }; HOME[id] = the first biome whose atlas has it
local TILE, HOME = {}, {}
local function buildTiles()
  local DD = TCF.DD
  for b, list in pairs(UD.ATLAS) do
    local i = 0
    for _, e in ipairs(list) do
      local id = DD.B[e[1]]
      local cells = {}
      for _ = 1, e[2] do cells[#cells + 1] = i; i = i + 1 end
      if id then
        TILE[id] = TILE[id] or {}
        TILE[id][b] = cells
        if not HOME[id] or b < HOME[id] then HOME[id] = b end
      end
    end
  end
end
UD.TILE, UD.HOME = TILE, HOME

local function hudTex(parent, name, size, layer)
  local t = parent:CreateTexture(nil, layer or "ARTWORK")
  t:SetTexture(ART .. "hud")
  local tc = HUD_TC[name] or HUD_TC.star
  t:SetTexCoord(tc[1], tc[2], tc[3], tc[4])
  t:SetSize(size, size)
  return t
end
UD.HudTex = hudTex
function UD.SetHud(t, name)
  local tc = HUD_TC[name] or HUD_TC.star
  t:SetTexCoord(tc[1], tc[2], tc[3], tc[4])
end

local function level(f, parent, plus)
  if f.SetFrameLevel and parent and parent.GetFrameLevel then pcall(f.SetFrameLevel, f, (parent:GetFrameLevel() or 1) + plus) end
end
UD.Level = level

local function fmt(n) return TCF.Commas(floor((n or 0) + 0.5)) end
UD.Fmt = fmt

-- the pickaxe head's colour by tier (Copper, Bronze, Iron, Mithril, Thorium, Arcanite, Dark Iron, Elementium)
UD.PICK_TINT = { { 0.95, 0.6, 0.35 }, { 0.85, 0.62, 0.35 }, { 0.72, 0.74, 0.8 }, { 0.6, 0.9, 0.85 },
                 { 0.55, 0.85, 0.55 }, { 0.75, 0.55, 1 }, { 0.6, 0.32, 0.3 }, { 0.5, 0.88, 1 } }

---------------------------------------------------------------- sounds (throttled; held digging never machine-guns)
UD.SOUND_GAP = { click = 0.12, loot = 0.25 }
UD.soundAt = {}
function UD.Sound(kind)
  local now = GetTime and GetTime() or 0
  local gap = UD.SOUND_GAP[kind]
  if gap then
    local last = UD.soundAt[kind]
    if last and now - last < gap - 1e-6 then return false end
  end
  if not TCF:PGSound(kind, 9) then return false end
  UD.soundAt[kind] = now
  return true
end

---------------------------------------------------------------- screen shake
-- three strengths (design 1.8): small (creaks, a block breaking next to loose rock), medium (a fall
-- that hurts, a cave-in, a bomb), large (a gas blast, Ragnaros). There is no "reduce screen shake"
-- setting yet, so every shake is capped at small; db.ui.ddShake = true lets it through in full.
UD.SHAKE = { small = 2, medium = 4, large = 7 }
function UD.Kick(amount, secs)
  local v = UD.v
  if not v then return end
  local ui = TCF.db and TCF.db.ui
  local cap = (ui and ui.ddShake == true) and UD.SHAKE.large or UD.SHAKE.small
  v.S:Kick(min(amount or UD.SHAKE.small, cap), secs)
end

---------------------------------------------------------------- what a cell shows
-- the base texture's key and look for cell (r, c) holding id, at this light; nil key: hidden
local BIOME_ROCK = {}
local function rockOf(r)
  local DD = TCF.DD
  local bi = DD.BiomeIndex(r)
  local id = BIOME_ROCK[bi]
  if not id then id = DD.B[DD.BIOMES[bi].rock[1][1]]; BIOME_ROCK[bi] = id end
  return id
end
local function variant(r, c, n)
  if n <= 1 then return 1 end
  return (r * 7919 + c * 104729 + floor(r / 3) * 31) % n + 1
end
-- -> key, file, coords, tint, alpha (liquids: the kind, its first frame)
function UD.BaseLook(d, r, c, id, light)
  local DD = TCF.DD
  local B = DD.B
  if r < 0 then return nil end
  local i = r * COLS + c
  if id == 0 then
    if d.ladder[i] then return "ladder", "props", PROP_TC.ladder end
    if d.cages[i] then return "cage", "props", PROP_TC.cage end
    if d.carts[i] then return "cart", "props", PROP_TC.cart end
    -- water, lava or gas in an open cell (M3): drawn from liquid.tga, animated by UI_DeepdelveWorld.lua
    local l = d.liq and d.liq[i]
    if l and light ~= "dark" then
      local up = d.liq[i - COLS]
      local cell = UD.LIQUID[(up and up.k == l.k) and l.k or (l.k .. "Top")]
      return "liq" .. cell, "liquid", LIQ_TC[cell], nil, l.k == "water" and 0.78 or 1, cell
    end
    if d.gas and d.gas[i] and light ~= "dark" then return "liq8", "liquid", LIQ_TC[8], nil, 0.7, 8 end
    return nil
  end
  local def = DD.BLOCKS[id]
  if not def then return nil end
  if def.kind == "bedrock" then
    if c == 0 then return "shaft", "props", PROP_TC.shaft end
    return "bedrock", "props", PROP_TC.bedrock
  end
  if def.sealed and not def.tile then return "sulfuron", "props", PROP_TC.sulfuron end
  -- out of the light an ore or gem shows only its rock, and a hazard block its plain rock
  if (def.kind == "ore" or def.kind == "gem" or def.kind == "geode" or def.kind == "relic" or def.kind == "cache" or def.kind == "chest")
    and light ~= "lit" then id = rockOf(r); def = DD.BLOCKS[id]
  elseif def.base and light ~= "lit" then id = B[def.base] or id; def = DD.BLOCKS[id] end
  local tiles = TILE[id]
  if tiles then
    local b = DD.BiomeIndex(r)
    local cells = tiles[b]
    if not cells then b = HOME[id]; cells = tiles[b] end
    local k = cells[variant(r, c, #cells)]
    return b * 100 + k, "tiles_" .. b, TILE_TC[k]
  end
  -- the deeper biomes until their own art: a plain tile tinted by the block
  local kind = def.kind == "ore" and "ore" or (def.kind == "gem" or def.kind == "geode") and "gem" or (def.kind == "relic" or def.kind == "cache" or def.kind == "chest") and "loot" or "rock"
  return 10000 + id, "props", PROP_TC[kind], def.tint
end

local DIM = 1.5
-- the fog over a cell (0 clear, 1 black), in steps of 0.05
function UD.FogAt(d, r, c, lr)
  if r <= 0 then return 0 end
  local dr, dc = r - d.cat.r, c - d.cat.c
  local dist = sqrt(dr * dr + dc * dc)
  local a
  if dist <= lr - 0.75 then a = 0
  elseif dist <= lr then a = (dist - (lr - 0.75)) / 0.75 * 0.25
  elseif dist <= lr + DIM then a = 0.4 + 0.3 * (dist - lr) / DIM
  elseif d.seen[r * COLS + c] then a = 0.65
  else a = 1 end
  -- daylight reaches the first rows under the grass
  if r == 1 then a = min(a, 0.3) elseif r == 2 then a = min(a, 0.6) end
  return floor(a * 20 + 0.5) / 20
end

---------------------------------------------------------------- the playfield
function UD.BuildField(v)
  local DD = TCF.DD
  if not next(TILE) then buildTiles() end
  local root = CreateFrame("Frame", nil, v.area)
  root:SetSize(870, 456); root:SetPoint("TOPLEFT", 0, 0)
  v.diveRoot = root
  -- the playfield and the status strip (scaled together in the compact window)
  local holder = CreateFrame("Frame", nil, root)
  holder:SetSize(FIELD_W, FIELD_H + 16); holder:SetPoint("TOPLEFT", 0, 0)
  v.fieldHolder = holder
  local field = CreateFrame("Frame", nil, holder)
  field:SetSize(FIELD_W, FIELD_H); field:SetPoint("TOPLEFT", holder, "TOPLEFT", 0, 0)
  v.field = field
  v.clips = TCF.UI.PG.Clip(field)
  local bg = field:CreateTexture(nil, "BACKGROUND", nil, -2); bg:SetAllPoints(); bg:SetColorTexture(0.05, 0.035, 0.03, 1)
  -- the back wall: one repeat-wrapped texture over the playfield, slid for parallax
  local wall = field:CreateTexture(nil, "BACKGROUND", nil, 0); wall:SetAllPoints()
  wall:SetTexture(ART .. "wall_1", "REPEAT", "REPEAT"); wall:SetVertexColor(0.62, 0.6, 0.62)
  v.wall, v.wallFile = wall, "wall_1"
  -- behind the cells, riding with the grid: the next biome's wall and the sky over the grass line
  local grid = CreateFrame("Frame", nil, field)
  grid:SetSize(FIELD_W, SROWS * CELL); grid:SetPoint("TOPLEFT", field, "TOPLEFT", 0, 0)
  level(grid, field, 2)
  v.grid = grid
  local back = CreateFrame("Frame", nil, field)
  back:SetAllPoints(grid); level(back, field, 1)
  v.gridBack = back
  local wall2 = back:CreateTexture(nil, "BACKGROUND", nil, 1); wall2:SetVertexColor(0.62, 0.6, 0.62); wall2:Hide()
  v.wall2 = wall2
  local sky = back:CreateTexture(nil, "BACKGROUND", nil, 2); sky:SetTexture(ART .. "sky"); sky:Hide()
  v.sky = sky
  -- the cell slots: 16 x 12 x 4 textures, made once, anchored once
  local slots = {}
  for j = 0, SROWS - 1 do
    for c = 0, COLS - 1 do
      local s = { j = j, c = c, x = c * CELL, y = -j * CELL }
      local t = grid:CreateTexture(nil, "ARTWORK", nil, 0); t:SetSize(CELL, CELL); t:SetPoint("TOPLEFT", grid, "TOPLEFT", s.x, s.y); t:Hide()
      s.base = t
      t = grid:CreateTexture(nil, "ARTWORK", nil, 2); t:SetSize(CELL, CELL); t:SetPoint("TOPLEFT", grid, "TOPLEFT", s.x, s.y)
      t:SetTexture(ART .. "cracks"); t:Hide()
      s.crack = t
      t = grid:CreateTexture(nil, "ARTWORK", nil, 4); t:SetSize(CELL, CELL); t:SetPoint("TOPLEFT", grid, "TOPLEFT", s.x, s.y)
      t:SetTexture(ART .. "props"); local tc = PROP_TC.glint; t:SetTexCoord(tc[1], tc[2], tc[3], tc[4])
      if t.SetBlendMode then t:SetBlendMode("ADD") end
      t:Hide()
      s.glint = t
      t = grid:CreateTexture(nil, "OVERLAY", nil, 0); t:SetSize(CELL, CELL); t:SetPoint("TOPLEFT", grid, "TOPLEFT", s.x, s.y)
      t:SetColorTexture(0, 0, 0, 1); t:SetAlpha(1)
      s.fog, s.fa = t, 1
      slots[j * COLS + c + 1] = s
    end
  end
  v.slots = slots
  -- things in the mine that ride with the grid, over the cells
  local fx = CreateFrame("Frame", nil, field)
  fx:SetAllPoints(grid); level(fx, field, 3)
  v.gridFx = fx
  local glow = fx:CreateTexture(nil, "BACKGROUND"); glow:SetTexture(TCF.UI.PG.ART .. "glow")
  if glow.SetBlendMode then glow:SetBlendMode("ADD") end
  glow:SetVertexColor(1, 0.72, 0.35); glow:SetAlpha(0.32)
  v.lanternGlow = glow
  v.dashes = {}
  for c = 0, COLS - 1 do
    local t = fx:CreateTexture(nil, "ARTWORK"); t:SetTexture(ART .. "props")
    local tc = PROP_TC.dash; t:SetTexCoord(tc[1], tc[2], tc[3], tc[4]); t:SetSize(CELL, CELL); t:Hide()
    v.dashes[c + 1] = t
  end
  v.loot = {}
  for i = 1, 12 do
    local t = fx:CreateTexture(nil, "ARTWORK", nil, 1); t:SetTexture(ART .. "props")
    local tc = PROP_TC.loot; t:SetTexCoord(tc[1], tc[2], tc[3], tc[4]); t:SetSize(30, 30); t:Hide()
    v.loot[i] = t
  end
  v.dots = {}
  for i = 1, 24 do
    local t = fx:CreateTexture(nil, "OVERLAY"); t:SetTexture(ART .. "props")
    local tc = PROP_TC.dot; t:SetTexCoord(tc[1], tc[2], tc[3], tc[4]); t:SetSize(14, 14); t:Hide()
    v.dots[i] = t
  end
  local hover = fx:CreateTexture(nil, "OVERLAY", nil, 1); hover:SetTexture(ART .. "props")
  local tc = PROP_TC.hover; hover:SetTexCoord(tc[1], tc[2], tc[3], tc[4]); hover:SetSize(CELL + 4, CELL + 4); hover:Hide()
  v.hover = hover
  -- the cat, its candle helmet and its pickaxe
  local catHolder = CreateFrame("Frame", nil, field)
  catHolder:SetSize(48, 48); level(catHolder, field, 5)
  v.catHolder = catHolder
  local cat = TCF.CreateCat(catHolder, 48, { preview = true })
  cat.frame:SetPoint("CENTER")
  v.cat = cat
  local over = CreateFrame("Frame", nil, catHolder); over:SetAllPoints(catHolder); level(over, catHolder, 8)
  v.catOver = over
  local helm = over:CreateTexture(nil, "ARTWORK"); helm:SetTexture(ART .. "cat_helm"); helm:SetAllPoints(cat.frame)
  v.helm = helm
  local flame = over:CreateTexture(nil, "OVERLAY"); flame:SetTexture(TCF.UI.PG.ART .. "glow"); flame:SetSize(20, 20)
  if flame.SetBlendMode then flame:SetBlendMode("ADD") end
  flame:SetVertexColor(1, 0.75, 0.3); flame:SetPoint("CENTER", cat.frame, "TOP", 0, -1)
  v.flame = flame
  local hurt = over:CreateTexture(nil, "OVERLAY", nil, 2); hurt:SetTexture(TCF.UI.PG.ART .. "glow"); hurt:SetSize(70, 70)
  if hurt.SetBlendMode then hurt:SetBlendMode("ADD") end
  hurt:SetVertexColor(1, 0.15, 0.1); hurt:SetPoint("CENTER", cat.frame, "CENTER", 0, 0); hurt:SetAlpha(0); hurt:Hide()
  v.hurtGlow = hurt
  local handle = over:CreateTexture(nil, "ARTWORK", nil, 3); handle:SetTexture(ART .. "pick_handle"); handle:SetSize(34, 34)
  local head = over:CreateTexture(nil, "ARTWORK", nil, 4); head:SetTexture(ART .. "pick_head"); head:SetSize(34, 34)
  v.pick = { handle, head }
  v.pickA, v.pickFace = 20, nil
  -- the rope that pulls the cat up when the dive ends
  local rope = field:CreateTexture(nil, "OVERLAY", nil, 5); rope:SetColorTexture(0.84, 0.66, 0.4, 1); rope:SetWidth(3); rope:Hide()
  local ropeInk = field:CreateTexture(nil, "OVERLAY", nil, 4); ropeInk:SetColorTexture(0.23, 0.15, 0.12, 1); ropeInk:SetWidth(6); ropeInk:Hide()
  v.rope, v.ropeInk = rope, ropeInk
  v.ropes = { ropeInk, rope }  -- the pair, built once so the ending never makes a table per frame
  -- particles and floats live in the mine (they ride with the grid); the banner is on the screen
  v.P = TCF.UI.PG.Particles(fx, { max = 64, level = 6 })
  v.F = TCF.UI.PG.Floats(fx, { max = 8, level = 7 })
  v.B = TCF.UI.PG.Banner(field, 420, 74)
  v.S = TCF.UI.PG.Shaker()
  -- input: one mouse frame over the playfield
  local hit = CreateFrame("Frame", nil, field)
  hit:SetAllPoints(field); level(hit, field, 12)
  hit:EnableMouse(true)
  hit:SetScript("OnMouseDown", function(_, button) if button == nil or button == "LeftButton" then UD.Press() end end)
  hit:SetScript("OnMouseUp", function(_, button) if button == nil or button == "LeftButton" then UD.Lift() end end)
  hit:SetScript("OnLeave", function() UD.HoverOff() end)
  v.hit = hit
  -- the status strip under the playfield: its own frame over the playfield's, so that on a client
  -- that can't clip, the spare row under the playfield draws behind it (design 1.4)
  local stripF = CreateFrame("Frame", nil, holder)
  stripF:SetSize(FIELD_W, 16); stripF:SetPoint("TOPLEFT", holder, "TOPLEFT", 0, -FIELD_H); level(stripF, field, 30)
  local strip = stripF:CreateTexture(nil, "BACKGROUND"); strip:SetColorTexture(0.05, 0.04, 0.035, 1); strip:SetAllPoints()
  local status = TCF.UI.Text(stripF, "GameFontHighlightSmall", "", "LEFT")
  status:SetPoint("LEFT", stripF, "LEFT", 6, 0); status:SetWidth(FIELD_W - 12)
  if status.SetWordWrap then status:SetWordWrap(false) end
  v.status, v.statusText, v.statusFrame = status, "", stripF
  if not v.clips then
    -- no clipping: a plate over the strip above the playfield hides the row the camera half shows
    local mask = CreateFrame("Frame", nil, holder)
    mask:SetSize(FIELD_W, 32); mask:SetPoint("BOTTOMLEFT", holder, "TOPLEFT", 0, 0); level(mask, field, 30)
    local mt = mask:CreateTexture(nil, "BACKGROUND"); mt:SetAllPoints(); mt:SetColorTexture(0.06, 0.05, 0.09, 1)
    v.topMask = mask
  end
  -- the right-hand bedrock edge (in the 16 px gap between the playfield and the side panel)
  local edge = root:CreateTexture(nil, "ARTWORK"); edge:SetTexture(ART .. "props")
  tc = PROP_TC.bedrock; edge:SetTexCoord(tc[1], tc[2], tc[3], tc[4]); edge:SetPoint("TOPLEFT", root, "TOPLEFT", FIELD_W, 0); edge:SetSize(6, FIELD_H)
  v.edge = edge
  v.camY, v.baseRow = CAM_MIN, nil
  if UD.BuildWorld then UD.BuildWorld(v) end
  return root
end

---------------------------------------------------------------- re-skinning the slots
-- every slot, cached: only the textures whose look changed are touched. Returns the slots re-skinned.
function UD.Reskin()
  local v = UD.v
  local d = v and v.d
  if not d then return 0 end
  local base = v.baseRow or 0
  local lr = d:LightRadius()
  local n = 0
  local glints = v.glints or {}
  for k = #glints, 1, -1 do glints[k] = nil end
  v.glints = glints
  local liqs = v.liqSlots or {}
  for k = #liqs, 1, -1 do liqs[k] = nil end
  v.liqSlots = liqs
  local cracks = UD.CRACK_TC
  for _, s in ipairs(v.slots) do
    local r = base + s.j
    local c = s.c
    local changed = false
    if r < 0 or r >= TCF.DD.ROWS then
      if s.key ~= false then s.key = false; s.base:Hide(); s.liq = nil; changed = true end
      if s.ck then s.ck = nil; s.crack:Hide() end
      if s.gl then s.gl = nil; s.glint:Hide() end
      if s.fa ~= 0 then s.fa = 0; s.fog:SetAlpha(0); s.fog:Hide() end
    else
      local id = d:Cell(r, c)
      local light = d:LightAt(r, c)
      if r <= 0 then light = "lit" end
      local key, file, tc, tint, alpha, liq = UD.BaseLook(d, r, c, id, light)
      if key ~= s.key then
        s.key = key
        changed = true
        if key then
          local t = s.base
          if s.file ~= file then t:SetTexture(ART .. file); s.file = file end
          t:SetTexCoord(tc[1], tc[2], tc[3], tc[4])
          if tint then t:SetVertexColor(tint[1], tint[2], tint[3]) else t:SetVertexColor(1, 1, 1) end
          if (alpha or 1) ~= (s.alpha or 1) then s.alpha = alpha; t:SetAlpha(alpha or 1) end
          s.liq, s.lf = liq, 0
          t:Show()
        else s.base:Hide(); s.liq = nil end
      end
      if s.liq then liqs[#liqs + 1] = s end
      -- cracks: the stage of a damaged block, or the fine cracks of loose rock in the light
      local ck
      if id ~= 0 then
        local done = d.hp[r * COLS + c]
        if done and done > 0 then
          local hits = d:HitsFor(id)
          ck = min(3, max(1, ceil(3 * done / hits)))
        elseif light == "lit" and TCF.DD.BLOCKS[id] and TCF.DD.BLOCKS[id].loose then
          ck = 4
        end
      end
      if ck ~= s.ck then
        s.ck = ck
        changed = true
        if ck then local q = cracks[ck]; s.crack:SetTexCoord(q[1], q[2], q[3], q[4]); s.crack:Show() else s.crack:Hide() end
      end
      -- the ore glint, or a hazard block's tell (M3: blue for water, green for gas, orange for hot
      -- rock), in the light only
      local def = id ~= 0 and TCF.DD.BLOCKS[id]
      local gl = (light == "lit" and def and ((def.kind == "ore" or def.kind == "gem") and "ore" or def.glint or def.hazard)) or nil
      if gl ~= s.gl then
        s.gl = gl
        changed = true
        if gl then
          local col = UD.TELL[gl] or UD.TELL.ore
          s.glint:SetVertexColor(col[1], col[2], col[3]); s.gs = col[4]
          s.glint:Show()
        else s.glint:Hide() end
      end
      if gl then glints[#glints + 1] = s; s.phase = (r * 1.7 + c * 2.3) % 6.28; s.gr = r end
      local fa = UD.FogAt(d, r, c, lr)
      if fa ~= s.fa then
        s.fa = fa
        changed = true
        if fa <= 0 then s.fog:Hide() else s.fog:SetAlpha(fa); s.fog:Show() end
      end
    end
    if changed then n = n + 1 end
  end
  v.reskins = (v.reskins or 0) + 1
  v.lastReskin = n
  UD.AnchorWorld()
  return n
end
-- the glint's colour and breathing speed (radians a second): ore, and the hazard tells
UD.TELL = { ore = { 1, 1, 1, 2.2 }, water = { 0.35, 0.65, 1, 2.2 }, gas = { 0.45, 1, 0.35, 1.6 }, lava = { 1, 0.45, 0.1, 6 * pi },
            geode = { 1, 0.75, 1, 3 }, relic = { 1, 0.85, 0.35, 4 }, cache = { 1, 0.8, 0.3, 5 }, chest = { 1, 0.9, 0.6, 3 } }
UD.CRACK_TC = { cellCoords(0, 4, 1, 64), cellCoords(1, 4, 1, 64), cellCoords(2, 4, 1, 64), cellCoords(3, 4, 1, 64) }

-- after the top row moved: what rides with the grid but is placed by row (sky, next wall, record
-- line, loot, hover, path dots)
function UD.AnchorWorld()
  local v = UD.v
  local d = v.d
  local base = v.baseRow or 0
  local grid = v.grid
  local DD = TCF.DD
  -- the sky over the grass line
  if base < 0 then
    local rows = -base
    v.sky:ClearAllPoints(); v.sky:SetPoint("TOPLEFT", grid, "TOPLEFT", 0, 0); v.sky:SetSize(FIELD_W, rows * CELL)
    v.sky:SetTexCoord(0, 1, 1 - rows / 4, 1); v.sky:Show()
  else v.sky:Hide() end
  -- the next biome's wall, from its top row down
  local mid = DD.BiomeIndex(base + 6)
  local nb = DD.BIOMES[mid + 1]
  local top = nb and nb.top - base
  if nb and top and top > 0 and top < SROWS and UD.WallFile(mid + 1) ~= v.wallFile then
    local h = (SROWS - top) * CELL
    local w2 = v.wall2
    local file = UD.WallFile(mid + 1)
    if v.wall2File ~= file then w2:SetTexture(ART .. file, "REPEAT", "REPEAT"); v.wall2File = file end
    w2:ClearAllPoints(); w2:SetPoint("TOPLEFT", grid, "TOPLEFT", 0, -top * CELL); w2:SetSize(FIELD_W, h)
    w2:SetTexCoord(0, FIELD_W / 256, 0, h / 256); w2:Show()
  else v.wall2:Hide() end
  -- the record line under the deepest row ever
  local rec = d and d.lo.rec or 0
  local ry = rec + 1 - base
  local showRec = rec > 0 and ry >= 0 and ry <= SROWS
  for c = 0, COLS - 1 do
    local t = v.dashes[c + 1]
    if showRec then t:ClearAllPoints(); t:SetPoint("CENTER", grid, "TOPLEFT", c * CELL + CELL / 2, -ry * CELL); t:Show()
    else t:Hide() end
  end
  -- ore lying on the floor
  local k = 0
  if d then
    for r = max(0, base), min(DD.ROWS - 1, base + SROWS - 1) do
      for c = 0, COLS - 1 do
        local l = d.loot[r * COLS + c]
        if l and #l > 0 and k < #v.loot and d:LightAt(r, c) ~= "dark" then
          k = k + 1
          local t = v.loot[k]
          t:ClearAllPoints(); t:SetPoint("BOTTOM", grid, "TOPLEFT", c * CELL + CELL / 2, -(r - base + 1) * CELL + 2); t:Show()
        end
      end
    end
  end
  for i = k + 1, #v.loot do v.loot[i]:Hide() end
  UD.PlaceHover()
end

function UD.WallFile(b)
  if b > 9 then b = 9 end
  if b < 1 then b = 1 end
  return "wall_" .. b
end

---------------------------------------------------------------- hover, the status strip and the path preview
function UD.PlaceHover()
  local v = UD.v
  local h = v.hoverCell
  local base = v.baseRow or 0
  if h and h.r - base >= 0 and h.r - base < SROWS then
    v.hover:ClearAllPoints(); v.hover:SetPoint("CENTER", v.grid, "TOPLEFT", h.c * CELL + CELL / 2, -(h.r - base) * CELL - CELL / 2)
    v.hover:Show()
  else v.hover:Hide() end
  local path = v.path
  local n = 0
  if path then
    for _, st in ipairs(path) do
      if n >= #v.dots then break end
      local y = st.r - base
      if y >= 0 and y < SROWS then
        n = n + 1
        local t = v.dots[n]
        t:ClearAllPoints(); t:SetPoint("CENTER", v.grid, "TOPLEFT", st.c * CELL + CELL / 2, -y * CELL - CELL * 0.7); t:Show()
      end
    end
  end
  for i = n + 1, #v.dots do v.dots[i]:Hide() end
end

function UD.SetStatus(text)
  local v = UD.v
  text = text or ""
  if text ~= v.statusText then v.statusText = text; v.status:SetText(text) end
end

-- the cells the cat would walk through for a click on (r, c) (the same choices as dive:Click)
function UD.PreviewPath(d, r, c)
  if not d or d.done or d.act then return nil end
  local DD = TCF.DD
  local cat = d.cat
  if r < 0 or r >= DD.ROWS or c < 0 or c >= COLS then return nil end
  if abs(r - cat.r) + abs(c - cat.c) <= 1 then return nil end
  if r < cat.r - VROWS or r > cat.r + VROWS + 4 then return nil end
  local id = d:Cell(r, c)
  local path
  if id ~= 0 then
    if not DD.Diggable(id) then return nil end
    path = d:FindPath(function(nr, nc)
      if abs(nr - r) + abs(nc - c) ~= 1 then return false end
      return not (nr == r - 1 and d.ladder[nr * COLS + nc])
    end)
  else
    local tr = r
    while tr < DD.ROWS - 1 and not d:Supported(tr, c) and d:Open(tr + 1, c) do tr = tr + 1 end
    path = d:FindPath(function(nr, nc) return nr == tr and nc == c end)
  end
  if path and #path > 0 then return path end
  return nil
end

function UD.HoverOff()
  local v = UD.v
  if not v then return end
  v.hoverCell, v.path = nil, nil
  UD.PlaceHover()
end

function UD.UpdateHover(force)
  local v = UD.v
  local d = v.d
  if not d or v.ending then return end
  local c, r, inside = TCF.UI.PG.CursorCell(v.field, CELL, CELL, 0, v.camY)
  if not (c and inside) then
    if v.hoverCell then UD.HoverOff() end
    UD.SetStatus(UD.HintLine(d))
    return
  end
  local h = v.hoverCell
  local moved = not h or h.r ~= r or h.c ~= c
  if moved or force then
    v.hoverCell = { r = r, c = c }
    v.path = UD.PreviewPath(d, r, c)
    UD.PlaceHover()
  end
  if moved or force or (v.statusT or 0) <= 0 then
    v.statusT = 0.1
    UD.SetStatus(d:Describe(r, c))
  end
end

-- the strip's line when the cursor is not over the mine
function UD.HintLine(d)
  if d.done then return "" end
  if d.intro > 0 then return d.ride and "The lift cage rattles down the shaft..." or "Your cat lights its candle." end
  if d.blocks == 0 then return "Click the block below your cat to dig. Hold the button to keep digging." end
  return "Click a block next to your cat to dig, further away to walk there, or the open cell above to climb."
end

---------------------------------------------------------------- input
function UD.Press()
  local v = UD.v
  local d = v and v.d
  if not d or d.done or v.ending or v.blocked then return false end
  local c, r, inside = TCF.UI.PG.CursorCell(v.field, CELL, CELL, 0, v.camY)
  if not (c and inside) then return false end
  v.pressed = true
  return d:Click(c, r, true)
end
function UD.Lift()
  local v = UD.v
  local d = v and v.d
  v.pressed = false
  if d then d:Release() end
end

---------------------------------------------------------------- the cat's place and the camera
-- the cat's drawn cell (fractional while it moves), from the dive's move and the clock's leftover time
function UD.CatPos(d)
  local cat, a = d.cat, d.act
  if not a then return cat.r, cat.c end
  local acc = d.stepper and d.stepper.acc or 0
  if d.paused or d.done then acc = 0 end
  local p = min(1, (a.t + acc) / max(1e-3, a.dur))
  return a.fr + (a.r - a.fr) * p, a.fc + (a.c - a.fc) * p
end

function UD.CamTarget(d, rowF)
  local t = rowF - 4
  if d.act and d.act.kind == "fall" then t = t + 1 end
  return max(CAM_MIN, min(TCF.DD.ROWS - VROWS, t))
end

---------------------------------------------------------------- one rendered frame of a dive
function UD.RenderDive(e)
  local v = UD.v
  local d = v.d
  if not d then return end
  local rowF, colF = UD.CatPos(d)
  -- the lift ride: the camera and the cage ride down together
  if d.intro > 0 and d.ride then
    local p = 1 - d.intro / TCF.DD.N.RIDE
    p = p < 0.5 and 2 * p * p or 1 - (-2 * p + 2) ^ 2 / 2
    rowF = d.cat.r * p
  end
  -- camera
  local target = UD.CamTarget(d, rowF)
  if d.intro > 0 and d.ride then v.camY = target
  elseif abs(target - v.camY) > 20 then v.camY = target
  else v.camY = v.camY + (target - v.camY) * min(1, e * 8) end
  if abs(target - v.camY) < 0.002 then v.camY = target end
  local camY = v.camY
  local base = floor(camY)
  local frac = camY - base
  local lr = d:LightRadius()
  local lrq = floor(lr * 20 + 0.5)
  local cellKey = d.cat.r * COLS + d.cat.c
  -- the mine changed under the camera (cave-ins, liquids, gas, a blast): re-skin
  if d.wver and d.wver ~= v.wver then v.wver = d.wver; v.dirty = true end
  if base ~= v.baseRow then
    local shift = v.baseRow and (base - v.baseRow) or 0
    v.baseRow = base
    if shift ~= 0 and abs(shift) < SROWS then UD.ShiftWorld(shift * CELL) end
    UD.Reskin()
  elseif cellKey ~= v.catCell or lrq ~= v.lightQ or v.dirty then
    UD.Reskin()
  end
  -- the path preview is worked out again when the cat moves, starts or ends a move, or the mine changes
  local busy = d.act and true or false
  local hoverStale = cellKey ~= v.catCell or v.dirty or busy ~= v.hoverBusy
  v.hoverBusy = busy
  v.catCell, v.lightQ, v.dirty = cellKey, lrq, nil
  -- one SetPoint a frame for every cell
  if frac ~= v.frac then
    v.frac = frac
    v.grid:SetPoint("TOPLEFT", v.field, "TOPLEFT", 0, frac * CELL)
  end
  -- the back wall slides at 0.85 of the camera
  if camY ~= v.wallCam then
    v.wallCam = camY
    local file = UD.WallFile(TCF.DD.BiomeIndex(floor(camY + 5)))
    if file ~= v.wallFile then v.wall:SetTexture(ART .. file, "REPEAT", "REPEAT"); v.wallFile = file end
    local v0 = (camY * CELL * 0.85 / 256) % 1
    v.wall:SetTexCoord(0, FIELD_W / 256, v0, v0 + FIELD_H / 256)
  end
  UD.RenderCat(d, e, rowF, colF, base)
  -- the ore glints breathe (hot rock pulses at 3 Hz)
  v.t = (v.t or 0) + e
  local t = v.t
  for _, s in ipairs(v.glints or {}) do
    s.glint:SetAlpha(0.25 + 0.3 * (0.5 + 0.5 * sin(t * (s.gs or 2.2) + s.phase)))
  end
  -- creatures, hammers, falling rock, liquids and tells (UI_DeepdelveWorld.lua)
  if UD.RenderWorld then UD.RenderWorld(d, e, base) end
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
  v.P:Update(e); v.F:Update(e); v.B:Update(e)
  -- screen shake moves the whole playfield
  local dx, dy = v.S:Update(e)
  if dx ~= 0 or dy ~= 0 or v.shaking then
    v.shaking = (dx ~= 0 or dy ~= 0)
    v.field:ClearAllPoints(); v.field:SetPoint("TOPLEFT", v.fieldHolder, "TOPLEFT", dx, dy)
  end
  UD.RenderFly(e)
  if v.choiceShown then UD.PlaceChoice(rowF, colF, base) end
  if v.ending then UD.RenderEnding(e) end
  -- hover and the side panel
  v.statusT = (v.statusT or 0) - e
  if not v.ending then UD.UpdateHover(hoverStale) end
  v.panelT = (v.panelT or 0) - e
  if v.panelT <= 0 then v.panelT = 0.1; UD.RefreshPanel() end
end

-- the struck block's shake ends: its textures back on their own spot
function UD.Unshake()
  local v = UD.v
  local sh = v.struck
  if not sh then return end
  v.struck = nil
  local s = sh.slot
  s.base:SetPoint("TOPLEFT", v.grid, "TOPLEFT", s.x, s.y)
  s.crack:SetPoint("TOPLEFT", v.grid, "TOPLEFT", s.x, s.y)
end

-- the world moved by dy px against the grid (a new top row): what rides with it keeps its place
function UD.ShiftWorld(dy)
  local v = UD.v
  for _, p in ipairs(v.P.live) do p.y = p.y - dy end
  for _, f in ipairs(v.F.list) do if f.active then f.y = f.y - dy end end
end

-- world cell (r, c) centre in grid coordinates (y down)
function UD.CellXY(r, c)
  local v = UD.v
  return c * CELL + CELL / 2, (r - (v.baseRow or 0)) * CELL + CELL / 2
end

UD.HURT_T = 0.6
-- whether the red flash is on, k seconds after the hurt
function UD.HurtFlash(k) return (k >= 0 and k < 0.15) or (k >= 0.3 and k < 0.45) end

function UD.RenderCat(d, e, rowF, colF, base)
  local v = UD.v
  local holder = v.catHolder
  local x = colF * CELL + CELL / 2
  local yb = (rowF + 1 - base) * CELL + 4 - (v.liftY or 0)
  holder:ClearAllPoints()
  holder:SetPoint("BOTTOM", v.grid, "TOPLEFT", x, -yb)
  -- the lantern's warm light follows the cat
  local lr = d:LightRadius()
  local gs = (lr * 2 + 2.2) * CELL
  local flick = 0.3 + 0.04 * sin((v.t or 0) * 13) * sin((v.t or 0) * 5.3)
  v.lanternGlow:ClearAllPoints(); v.lanternGlow:SetPoint("CENTER", v.grid, "TOPLEFT", x, -(rowF - base) * CELL - CELL / 2)
  v.lanternGlow:SetSize(gs, gs); v.lanternGlow:SetAlpha(d.oil < TCF.DD.N.LOW_OIL and flick * 0.7 or flick)
  v.flame:SetAlpha(0.55 + 0.35 * sin((v.t or 0) * 17) * sin((v.t or 0) * 7))
  -- hurt: a red flash twice (0.15 s each, 0.15 s apart), then a blink while the cat can't be hurt
  local hurt = v.hurtT
  if hurt then
    hurt = hurt - e
    v.hurtT = hurt > 0 and hurt or nil
    local k = UD.HURT_T - hurt
    v.hurtGlow:SetShown(hurt > 0)
    v.hurtGlow:SetAlpha(UD.HurtFlash(k) and 0.9 or 0)
  end
  holder:SetAlpha((d.invuln > 0 and not d.done) and (0.65 + 0.35 * ((floor(d.invuln * 10) % 2 == 0) and 1 or 0)) or 1)
  UD.RenderPick(d, e)
end

-- the pickaxe swings around the cat's paw: wind-up 40 degrees back, then the strike 70 degrees
-- forward over 60% of the swing (more for a dig down), then it springs back. Every swing winds up
-- from wherever the pick is (held digging: from the end of the last strike), never from a snap to rest.
function UD.RenderPick(d, e)
  local v = UD.v
  local face = d.cat.face or 1
  local cat = v.cat.frame
  if face ~= v.pickFace then
    v.pickFace = face
    for _, t in ipairs(v.pick) do
      t:ClearAllPoints()
      t:SetPoint("CENTER", cat, "TOPLEFT", face > 0 and 32 or 16, -37)
      if face > 0 then t:SetTexCoord(0, 1, 0, 1) else t:SetTexCoord(1, 0, 0, 1) end
    end
  end
  local REST = 22
  local dg = d.dig or d.bonk
  local a
  if dg and not d.act and not d.done then
    local acc = (d.stepper and not d.paused) and d.stepper.acc or 0
    local p = min(1, (dg.t + acc) / max(0.05, d:Swing()))
    local A0, A1 = -40, 70
    if dg.dr == 1 then A0, A1 = -35, 125 elseif dg.dr == -1 then A0, A1 = 60, -20 end
    -- a new swing: a new dig, or the same dig's clock started again
    -- (a pause drops the clock's leftover time, a small step back that is not a new swing)
    if dg ~= v.pickDig or p < (v.pickP or 0) - 0.5 then v.pickFrom = v.pickA end
    v.pickDig, v.pickP = dg, p
    local from = v.pickFrom or REST
    if p < 0.4 then
      local q = p / 0.4
      a = from + (A0 - from) * (1 - (1 - q) * (1 - q))
    else
      local q = (p - 0.4) / 0.6
      a = A0 + (A1 - A0) * q * q
    end
  else
    v.pickFrom, v.pickDig, v.pickP = nil, nil, nil
    a = v.pickA + (REST - v.pickA) * min(1, e * 12)
  end
  v.pickA = a
  local r = (face > 0 and -1 or 1) * rad(a)
  for _, t in ipairs(v.pick) do if t.SetRotation then t:SetRotation(r) end end
end

---------------------------------------------------------------- the ore that flies into the pouch
function UD.BuildFly(v)
  local layer = CreateFrame("Frame", nil, v.diveRoot)
  layer:SetAllPoints(v.diveRoot); level(layer, v.diveRoot, 40)
  v.flyLayer = layer
  v.fly = {}
  for i = 1, 10 do
    local t = layer:CreateTexture(nil, "OVERLAY"); t:SetSize(22, 22); t:Hide()
    v.fly[i] = { tex = t, on = false, age = 0, dur = 0.35 }
  end
end

-- a point of the playfield (grid x, y down) in the dive root's units
function UD.FieldToRoot(x, y)
  local v = UD.v
  local fs = v.fs or 1
  local fy = (v.compact and UD.HUD_H or 0)
  return x * fs, (fy + y - (v.frac or 0) * CELL) * fs
end

-- an icon flies in a 0.35 s arc (root units, y down) and calls onLand when it gets there
function UD.Fly(icon, fromX, fromY, toX, toY, onLand)
  local v = UD.v
  local f, oldest
  for _, it in ipairs(v.fly) do
    if not it.on then f = it; break end
    if not oldest or it.age > oldest.age then oldest = it end
  end
  if not f then
    f = oldest
    if f.onLand then f.onLand() end   -- the oldest lands at once to make room
  end
  f.on, f.age, f.dur = true, 0, 0.35
  f.x0, f.y0, f.x1, f.y1, f.onLand = fromX, fromY, toX, toY, onLand
  f.tex:SetTexture(icon); f.tex:SetTexCoord(0.08, 0.92, 0.08, 0.92); f.tex:Show()
  f.tex:ClearAllPoints(); f.tex:SetPoint("CENTER", v.flyLayer, "TOPLEFT", fromX, -fromY)
  return f
end

function UD.RenderFly(e)
  local v = UD.v
  for _, f in ipairs(v.fly) do
    if f.on then
      f.age = f.age + e
      local p = min(1, f.age / f.dur)
      local q = TCF.UI.PG.Ease.inOut(p)
      local x = f.x0 + (f.x1 - f.x0) * q
      local y = f.y0 + (f.y1 - f.y0) * q - sin(p * pi) * 60
      local tx = f.tex
      tx:ClearAllPoints(); tx:SetPoint("CENTER", v.flyLayer, "TOPLEFT", x, -y)
      local z = 22 + 8 * sin(p * pi)
      tx:SetSize(z, z)
      if p >= 1 then
        f.on = false; tx:Hide()
        local land = f.onLand
        f.onLand = nil
        if land then land() end
      end
    end
  end
end
function UD.ClearFly()
  local v = UD.v
  for _, f in ipairs(v.fly) do f.on, f.onLand = false, nil; f.tex:Hide() end
end

---------------------------------------------------------------- the events of a dive
local function ICON(id)
  local def = TCF.DD.BLOCKS[id]
  return TCF.Icon(def and def.icon or "INV_Ore_Copper_01")
end
UD.BlockIcon = ICON

function UD.Float(text, r, c, col, big)
  local v = UD.v
  local x, y = UD.CellXY(r, c)
  v.F:Add(text, x, y - 10, col, big)
end

function UD.HandleEvents(list)
  local v = UD.v
  local d = v.d
  for _, ev in ipairs(list) do
    local h = UD.ON[ev.kind]
    if h then h(v, d, ev) end
  end
end

local GOLDC, WHITE, RED, GREY = { 1, 0.85, 0.3 }, { 1, 1, 1 }, { 1, 0.4, 0.35 }, { 0.8, 0.8, 0.8 }
UD.ON = {
  hit = function(v, d, ev)
    local def = TCF.DD.BLOCKS[ev.block] or {}
    local x, y = UD.CellXY(ev.r, ev.c)
    local dr, dc = d.cat.r - ev.r, d.cat.c - ev.c
    local ang = (dr < 0 and pi / 2) or (dr > 0 and -pi / 2) or (dc > 0 and 0.4) or (pi - 0.4)
    local tint = def.tint or GREY
    v.P:Emit(x + dc * 16, y + dr * 16, 3 + floor((v.t or 0) * 10) % 3, "chips", { color = tint, angle = ang, spread = 1.6 })
    if def.kind == "ore" or def.kind == "gem" then v.P:Emit(x + dc * 14, y + dr * 14, 3, "sparks") end
    local s = v.slots[(ev.r - (v.baseRow or 0)) * COLS + ev.c + 1]
    if s then UD.Unshake(); v.struck = { slot = s, t = 0.08 } end
    v.dirty = true
    v.cat:Tap((d.cat.face or 1) > 0 and "R" or "L")
    v.cat:SetFaceFor("focus", 0.5)
    UD.Sound("click")
  end,
  ["break"] = function(v, d, ev)
    local def = TCF.DD.BLOCKS[ev.block] or {}
    local x, y = UD.CellXY(ev.r, ev.c)
    v.P:Emit(x, y, 6, "dust", { color = def.tint or GREY })
    v.P:Emit(x, y, 5, "chips", { color = def.tint or GREY, spread = 2.6 })
    v.dirty = true
    v.cat:Tap((d.cat.face or 1) > 0 and "R" or "L")
    UD.Sound("click")
  end,
  ore = function(v, d, ev)
    local def = TCF.DD.BLOCKS[ev.block] or {}
    local x, y = UD.CellXY(ev.r, ev.c)
    local fx, fy = UD.FieldToRoot(x, y)
    local tx, ty = UD.PouchTarget(def.ore)
    UD.Fly(ICON(ev.block), fx, fy, tx, ty, function() UD.Bounce(def.ore); UD.Sound("loot") end)
    if def.glim then UD.Float("+" .. def.glim, ev.r, ev.c, GOLDC) end
    v.cat:SetFaceFor("happy", 1.2)
  end,
  pickup = function(v, d, ev)
    local def = TCF.DD.BLOCKS[ev.block] or {}
    local x, y = UD.CellXY(ev.r, ev.c)
    local fx, fy = UD.FieldToRoot(x, y)
    local tx, ty = UD.PouchTarget(def.ore)
    UD.Fly(ICON(ev.block), fx, fy, tx, ty, function() UD.Bounce(def.ore); UD.Sound("loot") end)
    v.dirty = true
  end,
  swap = function(v, d, ev) v.dirty = true; UD.ON.pickup(v, d, ev) end,
  gem = function(v, d, ev)
    local x, y = UD.CellXY(ev.r, ev.c)
    v.P:Emit(x, y, 14, "sparkle"); v.P:Emit(x, y, 1, "ring")
    UD.Float("+" .. (ev.glim or 0), ev.r, ev.c, { 0.6, 1, 0.8 }, true)
    local fx, fy = UD.FieldToRoot(x, y)
    local tx, ty = UD.LockboxTarget()
    UD.Fly(ICON(ev.block), fx, fy, tx, ty, function() UD.Bounce("lockbox") end)
    v.cat:SetFaceFor("sparkle", 2.5)
    UD.Sound("rare")
  end,
  worm = function(v, d, ev)
    UD.Float("+1  A worm", ev.r, ev.c, { 1, 0.7, 0.8 })
    v.cat:SetFaceFor("happy", 1.2)
  end,
  full = function(v, d, ev) UD.ShowChoice(ev) end,
  left = function(v, d, ev) UD.Float("Left on the floor", ev.r, ev.c, GREY); v.dirty = true end,
  ladder = function(v, d, ev)
    local x, y = UD.CellXY(ev.r, ev.c)
    v.P:Emit(x, y + 10, 4, "dust", { color = { 0.8, 0.6, 0.4 } })
    v.dirty = true
  end,
  noLadders = function(v, d, ev) UD.Float("No ladders left", d.cat.r, d.cat.c, RED); UD.Kick(2, 0.15); UD.Nudge("ladder") end,
  cart = function(v, d, ev)
    local x, y = UD.CellXY(ev.r, ev.c)
    v.P:Emit(x, y, 8, "dust", { color = { 0.7, 0.6, 0.5 } })
    UD.Float(string.format("%d ore sent up", ev.n or 0), ev.r, ev.c, GOLDC, true)
    v.dirty = true
    UD.Sound("loot")
  end,
  noCart = function(v, d, ev) UD.Float(d.lo.cart > 0 and "No cart trips left" or "No Mine Cart yet", ev.r, ev.c, GREY) end,
  cartEmpty = function(v, d, ev) UD.Float("Your pouch is empty", ev.r, ev.c, GREY) end,
  far = function(v, d, ev) UD.Float("Stand next to the cart", ev.r, ev.c, GREY) end,
  hard = function(v, d, ev)
    local def = TCF.DD.BLOCKS[ev.block] or {}
    UD.Float(def.kind == "bedrock" and "Bedrock" or "It won't break", ev.r, ev.c, GREY)
    UD.Kick(1.5, 0.1)
  end,
  onLadder = function(v, d, ev) UD.Float("Not from a ladder", d.cat.r, d.cat.c, GREY) end,
  noPath = function(v, d, ev) UD.Float("Your cat can't get there", ev.r, ev.c, GREY) end,
  hurt = function(v, d, ev)
    v.hurtT = UD.HURT_T
    UD.Kick(4, 0.25)
    UD.Float("-1 paw", d.cat.r, d.cat.c, RED, true)
    v.cat:SetFaceFor("focus", 1.0)
  end,
  ninth = function(v, d, ev) v.B:Play("Ninth Life", "Your cat shakes it off and keeps digging.", { 1, 0.7, 0.9 }) end,
  land = function(v, d, ev)
    if (ev.rows or 0) >= 2 then
      local x, y = UD.CellXY(d.cat.r, d.cat.c)
      v.P:Emit(x, y + 18, 5, "dust", { color = { 0.75, 0.65, 0.55 } })
      if ev.rows >= d.lo.fallAt then UD.Kick(3, 0.2) end
    end
  end,
  biome = function(v, d, ev)
    local b = TCF.DD.BIOMES[ev.biome]
    if not b then return end
    v.B:Play(b.name, b.place, { b.color[1] * 0.5 + 0.5, b.color[2] * 0.5 + 0.5, b.color[3] * 0.5 + 0.5 })
    if v.SetSign then v:SetSign(nil, b.name) end
    if ev.first then UD.Sound("ach") end
  end,
  record = function(v, d, ev)
    v.B:Play(string.format("New record: %d yd", ev.row or d.deep), "Deeper than your cat has ever been.", GOLDC)
    local x, y = UD.CellXY(d.cat.r, d.cat.c)
    v.P:Emit(x, y, 1, "ring"); v.P:Emit(x, y, 16, "sparkle")
    v.cat:SetFaceFor("sparkle", 2.5)
    UD.Sound("ach")
  end,
  lowOil = function(v, d, ev)
    UD.Float("Your lantern is low", d.cat.r, d.cat.c, { 1, 0.7, 0.3 }, true)
    v.cat:SetFaceFor("focus", 3)
  end,
  go = function(v, d, ev)
    local x, y = UD.CellXY(d.cat.r, d.cat.c)
    v.P:Emit(x, y - 20, 6, "embers")
  end,
  ["end"] = function(v, d, ev) UD.BeginEnding(ev.result) end,
}

-- a pouch slot (or the pouch line) bounces when ore lands in it
function UD.Bounce(key)
  local v = UD.v
  v.bounce = v.bounce or {}
  v.bounce[key or "pouch"] = 0.25
  v.panelT = 0
end
function UD.Nudge(what) UD.Bounce(what) end

---------------------------------------------------------------- Swap or Leave it
function UD.BuildChoice(v)
  local f = CreateFrame("Frame", nil, v.field)
  f:SetSize(150, 52); level(f, v.field, 20)
  local bg = TCF.UI.Panel(f, 150, 52, 0.92); bg:SetPoint("CENTER")
  f.label = TCF.UI.Text(f, "GameFontNormalSmall", "Your pouch is full"); f.label:SetPoint("TOP", 0, -6)
  f.swap = TCF.UI.Button(f, "Swap", 66, 20, function() UD.Choose("swap") end); f.swap:SetPoint("BOTTOMLEFT", 6, 6)
  f.leave = TCF.UI.Button(f, "Leave it", 66, 20, function() UD.Choose("leave") end); f.leave:SetPoint("BOTTOMRIGHT", -6, 6)
  TCF.UI.Tip(f.swap, function(tt)
    tt:AddLine("Swap", 1, 0.82, 0)
    tt:AddLine("Your cat drops its cheapest ore here and takes the new one. It keeps doing this for the rest of the dive when the new ore is worth more.", 1, 1, 1, true)
  end)
  TCF.UI.Tip(f.leave, function(tt)
    tt:AddLine("Leave it", 1, 0.82, 0)
    tt:AddLine("The new ore stays on the floor, and so does any more ore this dive while the pouch is full. Walk over it later to pick it up.", 1, 1, 1, true)
  end)
  f:Hide()
  v.choice = f
end
function UD.ShowChoice(ev)
  local v = UD.v
  local f = v.choice
  f.ev = ev
  if ev.default == "swap" then f.swap:LockHighlight(); f.leave:UnlockHighlight() else f.leave:LockHighlight(); f.swap:UnlockHighlight() end
  v.choiceShown = true
  f:Show()
end
function UD.Choose(choice)
  local v = UD.v
  if v.d then v.d:Choose(choice) end
  v.choiceShown = false
  v.choice:Hide()
  v.dirty = true
  TCF:PlaySound("click")
end
function UD.PlaceChoice(rowF, colF, base)
  local v = UD.v
  if v.d and not v.d.pending then v.choiceShown = false; v.choice:Hide(); return end
  local x = max(80, min(FIELD_W - 80, colF * CELL + CELL / 2))
  local y = (rowF - base) * CELL - 34 + (v.frac or 0) * -CELL
  if y < 30 then y = (rowF - base) * CELL + CELL + 40 - (v.frac or 0) * CELL end
  v.choice:ClearAllPoints(); v.choice:SetPoint("CENTER", v.field, "TOPLEFT", x, -y)
end

---------------------------------------------------------------- the end of a dive: the rope pulls the cat up
function UD.BeginEnding(res)
  local v = UD.v
  v.ending = { t = 0, res = res }
  v.liftY = 0
  v.choiceShown = false; v.choice:Hide()
  UD.HoverOff()
  if res and res.ko then v.hurtT = UD.HURT_T; UD.Kick(4, 0.3) end
  if res and res.kind == "out" then v.cat:SetFaceFor("focus", 2) end
end
function UD.RenderEnding(e)
  local v = UD.v
  local en = v.ending
  en.t = en.t + e
  local t = en.t
  local hold = (en.res and en.res.ko) and 0.5 or 0.25
  local p = max(0, t - hold) / 1.1
  v.liftY = (p * p) * 520
  -- the rope from the top of the playfield down to the cat
  local hx = v.catHolder:GetCenter()
  local _, hy = UD.CellXY(v.d.cat.r, v.d.cat.c)
  local bottom = hy - (v.frac or 0) * CELL - 20 - v.liftY
  if bottom > 0 then
    local x = (v.d.cat.c * CELL + CELL / 2)
    local ropes = v.ropes
    for i = 1, #ropes do
      local r = ropes[i]
      r:ClearAllPoints(); r:SetPoint("TOP", v.field, "TOPLEFT", x, 0); r:SetHeight(bottom); r:Show()
    end
  else v.rope:Hide(); v.ropeInk:Hide() end
  if t > hold + 1.1 and not en.shown then
    en.shown = true
    v.rope:Hide(); v.ropeInk:Hide()
    if UD.ShowReport then UD.ShowReport(TCF.ddReport) end
  end
end

---------------------------------------------------------------- the view: open, close, pause
function UD.Attach(d)
  local v = UD.v
  v.d = d
  -- a release missed outside the playfield never leaves the cat swinging (checked on every tick)
  if d then d.holdCheck = function() if not IsMouseButtonDown then return true end return IsMouseButtonDown("LeftButton") and true or false end end
  v.ending, v.liftY, v.hurtT, v.struck = nil, 0, nil, nil
  v.rope:Hide(); v.ropeInk:Hide()
  v.P:Clear(); v.F:Clear()
  UD.ClearFly()
  for _, s in ipairs(v.slots) do s.key = -1 end
  v.baseRow, v.catCell, v.frac, v.wallCam, v.wver, v.hoverBusy = nil, nil, nil, nil, nil, nil
  if UD.ClearWorld then UD.ClearWorld(v) end
  v.choiceShown = false; v.choice:Hide()
  if v.report then v.report:Hide() end
  if d then
    local rowF = d.ride and 0 or d.cat.r
    v.camY = UD.CamTarget(d, rowF)
    -- the cat wears its looks, with the candle helmet in place of a hat
    local ok, look = pcall(TCF.GetAppearance, TCF)
    if ok and type(look) == "table" then
      local l = {}
      for k, x in pairs(look) do l[k] = x end
      l.head = nil
      pcall(v.cat.ApplyAppearance, v.cat, l)
    end
    local st = TCF:DeepdelveState()
    local tier = 1
    for i, tt in ipairs(TCF.DD.UPGRADE_BY_KEY.pick.tiers) do if (st.up.pick or 0) >= tt[1] then tier = i end end
    local col = UD.PICK_TINT[tier] or UD.PICK_TINT[1]
    v.pick[2]:SetVertexColor(col[1], col[2], col[3])
    v.pickFace = nil
    if v.SetSign then v:SetSign(nil, TCF.DD.BiomeAt(d.cat.r).name) end
    v.catHolder:SetAlpha(1)
  end
  v.panelT = 0
end

-- whether a dive is under way (not finished)
function UD.Running()
  local d = TCF.ddDive
  return (d and not d.done) and d or nil
end

function UD.SetMode(mode)
  local v = UD.v
  v.mode = mode
  v.diveRoot:SetShown(mode == "dive")
  if v.hubScroll then v.hubScroll:SetShown(mode == "hub") end
  if v.hub then v.hub:SetShown(mode == "hub") end
  if v.hubTabs then v.hubTabs:SetShown(mode == "hub") end
  if mode == "hub" and UD.RefreshHub then UD.RefreshHub() end
end

function UD.OnUpdate(view, e)
  local v = UD.v
  -- a dive started somewhere else while the view is open (a test boost, /tcf ddseed): show it
  local run = UD.Running()
  if run and run ~= v.d then UD.Attach(run); UD.SetMode("dive") end
  if v.mode == "dive" then
    local d = v.d
    if d and not d.done and not d.paused and not v.blocked then d:Advance(e) end
    if d and d.events and #d.events > 0 then UD.HandleEvents(d:PopEvents()) end
    UD.RenderDive(e)
    if v.report and v.report:IsShown() and UD.RenderReport then UD.RenderReport(e) end
  elseif UD.RenderHub then
    UD.RenderHub(e)
  end
end

-- the takeover shows: back to a running dive, or the mine entrance
function UD.OnOpened(view)
  local v = UD.v
  local d = UD.Running()
  if d then
    if v.d ~= d then UD.Attach(d) end
    UD.SetMode("dive")
    d:Pause(false)
  elseif v.mode ~= "dive" or not v.d or not v.ending then
    UD.SetMode("hub")
  end
end
function UD.OnShown()
  local v = UD.v
  if v and v.mode == "dive" and v.d and not v.d.done and not v.blocked then v.d:Pause(false) end
end
function UD.OnHidden()
  local v = UD.v
  if v and v.d and not v.d.done then v.d:Pause(true) end
  if v then v.pressed = false end
end
function UD.OnClosed(view)
  local v = UD.v
  if v.d and not v.d.done then v.d:Pause(true) end
  if v.confirm then v.confirm:Hide() end
  if UD.DropReader then UD.DropReader() end
  v.blocked = nil
end
-- Back to Professions while a dive runs asks first
function UD.CanClose(view)
  local v = UD.v
  local d = UD.Running()
  if not d or v.mode ~= "dive" then return true end
  if UD.AskClose then UD.AskClose(); return false end
  return true
end

function UD.Build(win)
  local U = TCF.UI
  local v = U.PG.Takeover(win, {
    key = "deepdelve", title = "Deepdelve", sub = "Fargodeep Mine, Elwynn Forest", icon = "Trade_Mining",
    backTip = "Back to the Professions page. A dive that is still running waits, paused, until you come back.",
    canClose = function(view) return UD.CanClose(view) end,
    onOpen = function(view) UD.OnOpened(view) end,
    onClose = function(view) UD.OnClosed(view) end,
    onLayout = function(view, mode, k) UD.Layout(view, mode, k) end,
  })
  UD.v = v
  TCF.deepdelveView = v
  -- the Deepdelve sign over the kit's plank
  local plate = v.sign:CreateTexture(nil, "ARTWORK", nil, 2); plate:SetTexture(ART .. "sign")
  plate:SetSize(306, 58); plate:SetPoint("CENTER", 0, 0); plate:SetTexCoord(0, 1, 0.05, 0.95)
  v.signPlate = plate
  if v.sign.icon then v.sign.icon:Hide() end   -- the plate's own lantern stands where the icon was
  UD.BuildField(v)
  UD.BuildFly(v)
  UD.BuildChoice(v)
  if UD.BuildPanel then UD.BuildPanel(v) end
  if UD.BuildHUD then UD.BuildHUD(v) end
  if UD.BuildReport then UD.BuildReport(v) end
  if UD.BuildConfirm then UD.BuildConfirm(v) end
  if UD.BuildHub then UD.BuildHub(v) end
  v:SetScript("OnUpdate", function(self, e) UD.OnUpdate(self, e) end)
  v:SetScript("OnShow", function() UD.OnShown() end)
  v:SetScript("OnHide", function() UD.OnHidden() end)
  v.mode = nil
  UD.SetMode("hub")
  return v
end

-- opens Deepdelve (builds it the first time)
function UD.Open()
  if not TCF.window and TCF.CreateWindow then TCF:CreateWindow() end
  local win = TCF.window
  if not win then return false end
  if not win:IsShown() then win:Show() end
  if not UD.v then UD.Build(win) end
  UD.v:Open()
  return true
end
TCF.UI.DeepdelveOpen = UD.Open

---------------------------------------------------------------- layouts: full and narrow, or compact
-- full and narrow: the playfield at 1:1 with the side panel; compact: two HUD rows over a playfield
-- scaled to the width, the view made taller and set at the top of the page area
UD.VIEW_H = 494
UD.COMPACT_VIEW_H = 32 + floor((UD.HUD_H + FIELD_H + 16) * UD.COMPACT_SCALE + 0.5) + 8
UD.COMPACT_ROOT_H = UD.COMPACT_VIEW_H - 40   -- the dive root (and the Hub) under the tab row
function UD.Layout(view, mode, k)
  local v = UD.v
  if not v then return end
  local compact = mode == "compact"
  v.compact = compact
  local fs = compact and UD.COMPACT_SCALE or 1
  v.fs = fs
  v.fieldHolder:SetScale(fs)
  v.fieldHolder:ClearAllPoints()
  v.fieldHolder:SetPoint("TOPLEFT", v.diveRoot, "TOPLEFT", 0, compact and -UD.HUD_H or 0)
  if v.panel then v.panel:SetShown(not compact) end
  if v.hudBar then v.hudBar:SetScale(fs); v.hudBar:SetShown(compact) end
  v.edge:SetShown(not compact)
  view:SetHeight(compact and UD.COMPACT_VIEW_H or UD.VIEW_H)
  v.diveRoot:SetHeight(compact and UD.COMPACT_ROOT_H or 456)
  -- the Dive Report's card and the "Head up?" box show at the playfield's scale too
  if v.confirm then
    v.confirm.boxScale = fs
    if v.confirm:IsShown() and v.confirm.box.SetScale then v.confirm.box:SetScale(fs) end
  end
  if v.report and v.report.card.SetScale then v.report.card:SetScale(fs) end
  if compact and TCF.window and TCF.WIN_COMPACT then
    -- at the top of the page area (the dive is taller than the Casino's table)
    local C, win = TCF.WIN_COMPACT, TCF.window
    local top = -C.PAGE_Y
    view:ClearAllPoints(); view:SetPoint("TOPLEFT", win, "TOPLEFT", C.X / k, -(top + 60 * k) / k)
    if view.sign then view.sign:ClearAllPoints(); view.sign:SetPoint("TOPLEFT", win, "TOPLEFT", C.X / k, -top / k) end
  end
  if UD.LayoutHub then UD.LayoutHub(compact) end
  v.panelT = 0
end

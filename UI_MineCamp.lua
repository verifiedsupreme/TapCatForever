-- TapCatForever: the Fargodeep Claim's camp on screen (1.9.0, milestone M3). MineCamp.lua holds the rules;
-- this file draws the camp and lets the player work it:
--   the surface   the four buildings (their look by level, an empty plot until built), the campfire and
--                 the decor in the Home's slots, on the grass by the mine mouth; the Miner's Statue is the
--                 vector cat, gilded, with this cat's look. Click a building to open it. A cat left idle
--                 by the fire naps.
--   the picture   UM.NewCampPicture(parent, w, h): the camp drawn small over the old sky (the side panel,
--                 and the Bag's Mine section on the Professions page)
--   the camp card over the playfield: Build, Smelter, Kiln, Mason's Bench and Decor tabs ((1.9.1) the picks, the upgrades
--                 and the Pick Ladder are on Gilly's card now, UI_MineGilly.lua);
--                 projects show a bar per material (gold: handed in, orange: in this cat's Bag) and a Hand
--                 in button; refining shows Make and Make all; decor shows its slots and Place
--   the NEXT card's Hand in button on the side panel
-- Everything is made once and pooled; the surface is placed only when the view moves a cell or the camp
-- changes, and a frame of a standing cat makes no garbage.
local ADDON, TCF = ...
local floor, min, max, abs = math.floor, math.min, math.max, math.abs

TCF.UI = TCF.UI or {}
local UM = TCF.UI.MINE
local MK = TCF.UI.MK
local MN = TCF.MINE
local ART = UM.ART

---------------------------------------------------------------- art (tools/make_mine_art.py CAMP_ART, DECOR_ART)
UM.CAMP_ART = { "tent", "cabin", "lodge", "furnace_clay", "furnace_brick", "forge", "kiln", "kiln2",
                "bench", "bench2", "plot", "campfire", "mouth", "deep_anvil", "assay", "assay2", "assay3", "cabinet",
                -- (v2, step 10) the town's pieces (UI_MineTown.lua, tools/mine_town_art.py)
                "well", "cabin2", "stall", "chapel", "lift", "saloon", "halls", "banner",
                -- (1.9.1) Gilly's stall and her purse bubble (UI_MineGilly.lua, tools/mine_gilly_art.py)
                "gilly", "purse",
                -- (1.9.1, M4) the diggers' cart beside her stall and the heap of their haul (tools/mine_gilly_art.py)
                "digcart", "dighaul" }
-- (v2, step 6) camp_build.tga is 4 x 8 cells since the Deep Anvil and the Assay Office
UM.CAMP_ART_ROWS = 8
UM.DECOR_ART = { "lamp_post", "brick_path", "flagstone_path", "cart_planter", "anvil", "kobold_statue", "titan_pillar",
                 "flower_bed", "fish_pond", "plinth", "slot", "ember_brazier", "firelord_sigil",
                 -- (v2, step 7) the Claim Journal: display cases of Old Curios, and the stand a Curio Stand's curio sits on
                 "display_case", "grand_case", "curio_stand" }
local CAMP_TC, DECOR_TC = {}, {}
for i, k in ipairs(UM.CAMP_ART) do CAMP_TC[k] = MK.CellCoords(i - 1, 4, UM.CAMP_ART_ROWS, 128) end
for i, k in ipairs(UM.DECOR_ART) do DECOR_TC[k] = MK.CellCoords(i - 1, 4, 4, 64) end
UM.CAMP_TC, UM.DECOR_TC = CAMP_TC, DECOR_TC
local function tc(t, q) t:SetTexCoord(q[1], q[2], q[3], q[4]) end

-- where the camp stands on the surface (row -1): the buildings' middle columns, the campfire, and the
-- decor slots east of the mine mouth and Gilly's stall (slot i in column UM.SlotCol(i); (1.9.1, M4) UI_MineDiggers.lua moves
-- them two columns east, past the diggers' cart)
UM.CAMP_SPOTS = {
  { key = "home", c = MN.CAMP_COL, size = 92 },
  { key = "smelter", c = -7, size = 84 },
  { key = "kiln", c = -10, size = 80 },
  { key = "mason", c = -13, size = 80 },
  -- (v2, step 6) west of the Mason's Bench: the Deep Anvil and the Assay Office (a plot each until built)
  { key = "anvil", c = -16, size = 80 },
  { key = "assay", c = -19, size = 84 },
}
UM.CAMPFIRE_COL = -5
UM.MOUTH_SIZE = 136     -- the mine mouth at MN.MOUTH_COL (camp_build's "mouth"), about three cells wide
-- (1.9.1) east of Gilly's stall (MN.GILLY_COL); 1.9.0 had slot i in column 1 + i, right beside the mouth
function UM.SlotCol(i) return MN.GILLY_COL + 1 + i end
UM.NAP_AFTER = 6   -- seconds idle by the fire before the cat naps

-- the art of a building at the level the camp has
function UM.BuildingArt(sv, key)
  local b = MN.CAMP_BY_KEY[key]
  local lv = MN.CampLevel(sv, key)
  local l = b.levels[lv]
  return (lv > 0 and l and l.art) or "plot", lv
end

local function setText(fs, t)
  t = t or ""
  if fs.shown ~= t then fs.shown = t; fs:SetText(t) end
end
local function setShown(f, on)
  on = on and true or false
  if (f:IsShown() and true or false) ~= on then f:SetShown(on) end
end
local function matOf(key) return TCF.MAT_BY_KEY[key] end
-- a good's name in the camp: dug ore keeps its "(dug)" (a Mining cat's Bag holds vein ore of the same
-- name), and goods take the plural after a number above 1 (n nil: the plural, for a label)
local function nameOf(key, n) return MN.MatName(key, n) end
-- (M5 review) about how wide a text is in GameFontNormal (the same estimate as the tests' est_width): the
-- camp's one-line texts fit their width with it. scale: the font against GameFontNormal (10/12 for the small
-- fonts). Only when a row or the status line is set, never per frame.
local EST_NARROW, EST_SLIM = {}, {}
for ch in ("il.,'|"):gmatch(".") do EST_NARROW[ch:byte()] = true end
for ch in ("fjrt "):gmatch(".") do EST_SLIM[ch:byte()] = true end
local function estW(text, scale)
  local w = 0
  for i = 1, #text do
    local b = text:byte(i)
    if EST_NARROW[b] then w = w + 3.5
    elseif EST_SLIM[b] then w = w + 4.5
    elseif b == 109 or b == 119 then w = w + 10          -- m w
    elseif b == 77 or b == 87 then w = w + 11.5          -- M W
    elseif b >= 65 and b <= 90 then w = w + 8.5
    elseif b >= 48 and b <= 57 then w = w + 7
    else w = w + 6.8 end
  end
  return w * (scale or 1)
end
UM.EstW = estW
UM.SMALL = 10 / 12
-- "40 Bronze Bars and 30 Rough Stone" from cost rows (Coal last: "1 Iron Bar, 1 Glass and 1 Coal"). room:
-- the width (px, the small font) the list may take; a longer list names what fits, then "and 2 more"
local PARTS = {}
local function countList(rows, n, room)
  local k = 0
  for pass = 1, 2 do
    for i = 1, n do
      local row = rows[i]
      if (row[1] == "mn_coal") == (pass == 2) then k = k + 1; PARTS[k] = TCF.Commas(row[2]) .. " " .. nameOf(row[1], row[2]) end
    end
  end
  local out = MN.JoinAnd(PARTS, k)
  if room and k > 1 and estW(out, UM.SMALL) > room then
    for keep = k - 1, 1, -1 do
      out = table.concat(PARTS, ", ", 1, keep) .. string.format(" and %d more", k - keep)
      if estW(out, UM.SMALL) <= room then break end
    end
  end
  for i = 1, k do PARTS[i] = nil end
  return out
end
UM.CampCountList = countList
local function iconOf(key) local m = matOf(key); return TCF.Icon(m and m.icon or "INV_Misc_QuestionMark") end
local function bag() return TCF:ProfState().mats end

---------------------------------------------------------------- the Miner's Statue: the vector cat, gilded
-- every texture of the cat takes the gold, after its look is put on (so the statue copies the cat's look:
-- its fur pattern, outfit, hat and what it holds, all in gold)
function UM.Gild(cat)
  for _, list in ipairs({ cat.tex or {}, cat.vt or {} }) do
    for _, t in pairs(list) do
      if type(t) == "table" and t.SetVertexColor then
        if t.SetDesaturated then t:SetDesaturated(true) end
        t:SetVertexColor(1, 0.8, 0.35)
      end
    end
  end
end
function UM.StatueLook(cat)
  local ok, look = pcall(TCF.GetAppearance, TCF)
  if ok and type(look) == "table" then pcall(cat.ApplyAppearance, cat, look) end
  if cat.SetFace then pcall(cat.SetFace, cat, "normal") end
  UM.Gild(cat)
end
-- the cat's look changes through TCF:RefreshAll (gear, cosmetics, dyes, another cat): count those, so a
-- statue already standing takes the new look the next time its camp is drawn
do
  local refresh = TCF.RefreshAll
  if refresh then
    function TCF:RefreshAll(...)
      TCF.mineLookRev = (TCF.mineLookRev or 0) + 1
      return refresh(self, ...)
    end
  end
end
local function newStatue(parent, size)
  local cat = TCF.CreateCat(parent, size, { preview = true, static = true })
  cat.frame:Hide()
  return cat
end

---------------------------------------------------------------- the camp picture (made once per place)
local Pic = {}
Pic.__index = Pic
-- the buildings left to right, as parts of the width: { key, x, size (x the height) }
local PIC_SPOTS = { { "mason", 0.11, 0.5 }, { "kiln", 0.3, 0.52 }, { "smelter", 0.5, 0.56 }, { "home", 0.75, 0.62 } }
function UM.NewCampPicture(parent, w, h, decorN)
  local f = CreateFrame("Button", nil, parent)
  f:SetSize(w, h)
  local p = setmetatable({ frame = f, w = w, h = h, b = {}, d = {}, rev = -1 }, Pic)
  local sky = f:CreateTexture(nil, "BACKGROUND", nil, 0); sky:SetAllPoints(); sky:SetTexture(ART .. "sky"); sky:SetTexCoord(0, 0.5, 0, 1)
  local g = floor(h * 0.18)
  local grass = f:CreateTexture(nil, "BACKGROUND", nil, 1); grass:SetColorTexture(0.38, 0.64, 0.24, 1)
  grass:SetPoint("BOTTOMLEFT"); grass:SetPoint("BOTTOMRIGHT"); grass:SetHeight(g)
  local edge = f:CreateTexture(nil, "BACKGROUND", nil, 2); edge:SetColorTexture(0.27, 0.5, 0.17, 1)
  edge:SetPoint("BOTTOMLEFT", 0, g - 2); edge:SetPoint("BOTTOMRIGHT", 0, g - 2); edge:SetHeight(2)
  local base = h - floor(g * 0.45)
  p.base = base
  local mouth = f:CreateTexture(nil, "ARTWORK", nil, 0); mouth:SetTexture(ART .. "camp_build"); tc(mouth, CAMP_TC.mouth)
  local ms = floor(h * 0.5)
  mouth:SetSize(ms, ms); mouth:SetPoint("BOTTOM", f, "TOPLEFT", w * 0.9, -base)
  local fire = f:CreateTexture(nil, "ARTWORK", nil, 1); fire:SetTexture(ART .. "camp_build"); tc(fire, CAMP_TC.campfire)
  local fs = floor(h * 0.3)
  fire:SetSize(fs, fs); fire:SetPoint("BOTTOM", f, "TOPLEFT", w * 0.615, -base)
  for i, s in ipairs(PIC_SPOTS) do
    local t = f:CreateTexture(nil, "ARTWORK", nil, 2); t:SetTexture(ART .. "camp_build")
    local sz = floor(h * s[3])
    t:SetSize(sz, sz); t:SetPoint("BOTTOM", f, "TOPLEFT", w * s[2], -base)
    p.b[i] = t
  end
  -- the first few placed decor pieces, in a row along the front
  p.decorN = decorN or 6
  local ds = floor(h * 0.24)
  for i = 1, p.decorN do
    local t = f:CreateTexture(nil, "ARTWORK", nil, 4); t:SetTexture(ART .. "decor"); t:SetSize(ds, ds)
    t:SetPoint("BOTTOM", f, "TOPLEFT", w * (0.08 + (i - 1) * 0.84 / max(1, p.decorN - 1)), -(h - 1))
    t:Hide()
    p.d[i] = t
  end
  p.ds = ds
  -- (the statue's cat is made the first time a Miner's Statue shows, then kept)
  return p
end
-- puts the camp as it is now into the picture (only when it changed)
function Pic:Refresh(sv, force)
  local rev, look = TCF.mineCampRev or 0, TCF.mineLookRev or 0
  local cls = TCF.db and TCF.db.class
  if not force and rev == self.rev and cls == self.cls and look == self.look then return end
  self.rev, self.cls, self.look = rev, cls, look
  for i, s in ipairs(PIC_SPOTS) do
    local art, lv = UM.BuildingArt(sv, s[1])
    tc(self.b[i], CAMP_TC[art])
    self.b[i]:SetAlpha(lv > 0 and 1 or 0.85)
  end
  local k, statueAt = 0, nil
  local slots = type(sv.slots) == "table" and sv.slots or {}
  for i = 1, MN.SLOTS_MAX do
    local key = slots[i]
    if key and k < self.decorN then
      k = k + 1
      local d = MN.DECOR_BY_KEY[key]
      local t = self.d[k]
      if UM.DecorLook then UM.DecorLook(t, d) else tc(t, DECOR_TC[d and d.art or "slot"]) end
      t:Show()
      if key == "miner_statue" then statueAt = t end
    end
  end
  for i = k + 1, self.decorN do self.d[i]:Hide() end
  local st = self.statue
  if statueAt then
    if not st then
      local f = self.frame
      st = newStatue(f, max(10, floor(self.ds * 0.6)))
      if st.frame.SetFrameLevel and f.GetFrameLevel then pcall(st.frame.SetFrameLevel, st.frame, (f:GetFrameLevel() or 1) + 2) end
      self.statue = st
    end
    st.frame:ClearAllPoints(); st.frame:SetPoint("BOTTOM", statueAt, "BOTTOM", 0, floor(self.ds * 0.28))
    UM.StatueLook(st)
    st.frame:Show()
  elseif st then st.frame:Hide() end
end

---------------------------------------------------------------- the camp on the surface (made once)
function UM.BuildCampSurface(v)
  local fx = v.gridFx
  local s = { b = {}, d = {}, rev = -1 }
  for i, spot in ipairs(UM.CAMP_SPOTS) do
    local t = fx:CreateTexture(nil, "ARTWORK", nil, 0); t:SetTexture(ART .. "camp_build"); t:SetSize(spot.size, spot.size); t:Hide()
    s.b[i] = t
  end
  local fire = fx:CreateTexture(nil, "ARTWORK", nil, 1); fire:SetTexture(ART .. "camp_build"); tc(fire, CAMP_TC.campfire)
  fire:SetSize(UM.CELL * 1.1, UM.CELL * 1.1); fire:Hide()
  s.fire = fire
  for i = 1, MN.SLOTS_MAX do
    local t = fx:CreateTexture(nil, "ARTWORK", nil, 2); t:SetTexture(ART .. "decor"); t:SetSize(UM.CELL, UM.CELL); t:Hide()
    s.d[i] = t
  end
  s.statue = newStatue(fx, 30)
  if s.statue.frame.SetFrameLevel and fx.GetFrameLevel then pcall(s.statue.frame.SetFrameLevel, s.statue.frame, (fx:GetFrameLevel() or 1) + 1) end
  -- (v2, steps 8 and 10 review) the mine mouth, once, at its own column and behind the cells (the sky no longer has one
  -- painted at the screen's centre, so it scrolls with the ground like the camp)
  local mouth = (v.backLayer or fx):CreateTexture(nil, "ARTWORK", nil, 0); mouth:SetTexture(ART .. "camp_build"); tc(mouth, CAMP_TC.mouth)
  mouth:SetSize(UM.MOUTH_SIZE, UM.MOUTH_SIZE); mouth:Hide()
  s.mouth = mouth
  v.campSurf = s
end

-- one piece of the camp on the grid, when its column is in view (PUT: the view, set once a placing)
local PUT = { show = false, y = 0, bC = 0, grid = nil }
local function put(t, c, look)
  local x = (c - PUT.bC + 0.5) * UM.CELL
  if PUT.show and x > -2 * UM.CELL and x < (UM.SC + 2) * UM.CELL then
    if look then tc(t, look) end
    t:ClearAllPoints(); t:SetPoint("BOTTOM", PUT.grid, "TOPLEFT", x, PUT.y)
    t:Show()
    return true
  end
  t:Hide()
  return false
end
-- after the view moved a cell or the camp changed (UM.AnchorWorld calls it): place what shows
function UM.PlaceCamp()
  local v = UM.v
  local s = v and v.campSurf
  if not (s and v.m) then return end
  local sv = v.m.sv
  local bR, bC = v.baseR, v.baseC
  local CELL = UM.CELL
  local show = bR <= MN.SURFACE
  PUT.show, PUT.y, PUT.bC, PUT.grid = show, -(MN.SURFACE - bR + 1) * CELL + 2, bC, v.grid
  for i, spot in ipairs(UM.CAMP_SPOTS) do
    if MN.CampOpen(sv, spot.key) then
      local art, lv = UM.BuildingArt(sv, spot.key)
      put(s.b[i], spot.c, CAMP_TC[art])
      s.b[i]:SetAlpha(lv > 0 and 1 or 0.9)
    else s.b[i]:Hide() end
  end
  put(s.fire, UM.CAMPFIRE_COL)
  put(s.mouth, MN.MOUTH_COL)
  local open = MN.CampSlots(sv)
  local slots = sv.slots or {}
  local statueSlot
  for i = 1, MN.SLOTS_MAX do
    local t = s.d[i]
    local key = slots[i]
    if i > open then t:Hide()
    else
      local d = key and MN.DECOR_BY_KEY[key]
      -- (v2, step 7) the Journal's pieces have pictures of their own (UI_MineJournal.lua)
      if UM.PlaceDecorSlot then UM.PlaceDecorSlot(s, i, t, d) end
      local on = put(t, UM.SlotCol(i), not UM.PlaceDecorSlot and DECOR_TC[d and d.art or "slot"] or nil)
      t:SetAlpha(d and 1 or 0.6)
      if on and key == "miner_statue" then statueSlot = t end
    end
  end
  local st = s.statue
  if statueSlot then
    st.frame:ClearAllPoints(); st.frame:SetPoint("BOTTOM", statueSlot, "BOTTOM", 0, 12)
    if s.lookRev ~= TCF.mineCampRev or s.lookCls ~= TCF.db.class or s.lookOf ~= TCF.mineLookRev or not st.frame:IsShown() then
      s.lookRev, s.lookCls, s.lookOf = TCF.mineCampRev, TCF.db.class, TCF.mineLookRev
      UM.StatueLook(st)
    end
    st.frame:Show()
  else st.frame:Hide() end
end

-- the building under a cell of the surface (its picture, rows -3 to -1), or nil
function UM.CampAt(r, c)
  if r > MN.SURFACE or r < MN.SURFACE - 2 then return nil end
  local v = UM.v
  local sv = v and v.m and v.m.sv
  for _, spot in ipairs(UM.CAMP_SPOTS) do
    local half = spot.size / UM.CELL / 2
    local x = c + 0.5
    if x >= spot.c + 0.5 - half and x <= spot.c + 0.5 + half and (r == MN.SURFACE or MN.SURFACE - r < spot.size / UM.CELL - 0.3)
      and (not sv or MN.CampOpen(sv, spot.key)) then
      return spot.key
    end
  end
  return nil
end
-- what the readout says over the camp
function UM.CampReadout(r, c)
  local key = UM.CampAt(r, c)
  local v = UM.v
  if key and v and v.m then
    local b = MN.CAMP_BY_KEY[key]
    local lv = MN.CampLevel(v.m.sv, key)
    if lv <= 0 then return string.format("A plot for the %s. Click to see what it takes.", b.levels[1].name) end
    local name = b.levels[lv].name
    return string.format("%s%s. Click to open it.", key == "home" and "Your home: " or "", name)
  end
  if r == MN.SURFACE and c == UM.CAMPFIRE_COL then return "The campfire. A cat left by it for a while takes a nap." end
  if r == MN.SURFACE and v and v.m then
    for i = 1, MN.CampSlots(v.m.sv) do
      if c == UM.SlotCol(i) then
        local key = (v.m.sv.slots or {})[i]
        local d = key and MN.DECOR_BY_KEY[key]
        return d and (d.name .. ". Decor, for looks.") or "An empty decor slot. Make decor at the camp to fill it."
      end
    end
  end
  return nil
end
-- a click on a building opens it (and the cat walks over); (1.9.1) the Deep Anvil's Forge Stars are on Gilly's card
local TAB_OF = { home = "build", smelter = "smelter", kiln = "kiln", mason = "mason", anvil = "build", assay = "build" }   -- (1.9.1, M5) a station opens the Make list on its filter
function UM.CampClick(r, c, button)
  local key = UM.CampAt(r, c)
  if not key then return false end
  local v = UM.v
  if button ~= "right" and v and v.m and v.m.r == MN.SURFACE then v.m:Press(MN.SURFACE, c, "left"); v.m:Release() end
  local lv = MN.CampLevel(v.m.sv, key)
  if key == "anvil" and lv > 0 and UM.OpenLadder then UM.OpenLadder(); return true end
  UM.OpenCamp(lv > 0 and TAB_OF[key] or "build")
  return true
end

-- every frame: the camp changed (repaint), and a cat idle by the fire naps
function UM.CampFrame(e)
  local v = UM.v
  local m = v.m
  if not m then return end
  if (TCF.mineCampRev or 0) ~= v.campRev then
    v.campRev = TCF.mineCampRev or 0
    v.dirty, v.panelDirty = true, true
    if v.campShown then UM.RefreshCamp() end
  end
  local byFire = m.r == MN.SURFACE and abs(m.c - MN.CAMP_COL) <= 2 and not m.moving and not m.swinging
  if byFire then
    v.napT = (v.napT or 0) + e
    if v.napT >= UM.NAP_AFTER then
      v.napZ = (v.napZ or 0) - e
      if v.napZ <= 0 then
        v.napZ = 2.4
        v.cat:SetFaceFor("blink", 2.5)
        UM.Float("z", m.r - 0.4, m.c + 0.2, UM.GREY)
      end
    end
  elseif v.napT then
    v.napT, v.napZ = nil, nil
  end
end

---------------------------------------------------------------- the camp card (over the playfield)
-- (1.9.1, M5) two cards share this frame: the Camp board (Build and Decor) and the Make list (the furnace, kiln and bench in
-- one list, with filters). Picks, Upgrades and the Pick Ladder are on Gilly's card (UI_MineGilly.lua).
UM.CAMP_TABS = { { key = "build", name = "Build" }, { key = "decor", name = "Decor" } }
-- the Make list's filters (the furnace's button takes the name of the level the camp has: no "Smelter" is shown)
UM.MAKE_FILTERS = {
  { key = "all", name = "Everything" }, { key = "smelter", name = "Clay Furnace" }, { key = "kiln", name = "Kiln" },
  { key = "mason", name = "Mason's Bench" }, { key = "goal", name = "For my goal" },
}
UM.MAKE_TAB_OF = { smelter = true, kiln = true, mason = true, all = true, goal = true }
UM.CAMP_ROWS, UM.CAMP_ROW_H = 6, 54
-- (M5 review) a row's two small lines: from x 50 to just short of the buttons (504 - 6 - 96 - 6)
UM.CAMP_LINE_W = 346
local ROW_W = 504
local BAR_W = 146
-- the rows of every tab, made once: { kind, the thing }
local function tabEntries()
  local t = {}
  t.build = {}
  -- (step 6 review) the late buildings join the list once they open (UM.CampDeepEntries)
  t.late = {}
  for _, b in ipairs(MN.CAMP) do
    if b.late then t.late[#t.late + 1] = { kind = "build", b = b } else t.build[#t.build + 1] = { kind = "build", b = b } end
  end
  for _, st in ipairs({ "smelter", "kiln", "mason" }) do t[st] = {} end
  for _, r in ipairs(MN.REFINE) do
    local list = t[r.station]
    -- "2 Clay and 1 Coal make 4 Bricks", "1 Copper Ore (dug) makes 1 Copper Bar", made once
    local rows = {}
    local n = MN.CostRows(r.ins, rows)
    local one = n == 1 and rows[1][2] == 1
    r.how = countList(rows, n) .. (one and " makes " or " make ") .. r.n .. " " .. nameOf(r.out, r.n)
    list[#list + 1] = { kind = "refine", r = r }
  end
  t.picks = {}
  for i = 2, #MN.PICKS do t.picks[#t.picks + 1] = { kind = "pick", i = i } end
  t.nFixed = { picks = #t.picks, smelter = #t.smelter, mason = #t.mason, build = #t.build }
  t.upgrades = {}
  for _, u in ipairs(MN.UPGRADES) do t.upgrades[#t.upgrades + 1] = { kind = "upgrade", u = u } end
  t.decor = {}
  for _, d in ipairs(MN.DECOR) do t.decor[#t.decor + 1] = { kind = "decor", d = d } end
  return t
end

-- (v2, step 5) the Deeps' entries, after the fixed ones: the Deep picks from two before yours to the next one, and
-- the bars and Cut Stone of the Deeps near your pick's home (and of any Deep whose ore or stone this cat holds), at
-- most UM.CAMP_DEEP_MAX of them
UM.CAMP_DEEP_MAX = 8
local function howOf(r)
  if r.how then return end
  local rows = {}
  local n = MN.CostRows(r.ins, rows)
  local one = n == 1 and rows[1][2] == 1
  r.how = countList(rows, n) .. (one and " makes " or " make ") .. r.n .. " " .. nameOf(r.out, r.n)
end
local DEEPS = {}
function UM.CampDeepEntries(t, sv)
  local _, cur = MN.PickOf(sv)
  local function setTail(list, nFixed, n)
    for i = nFixed + n + 1, #list do list[i] = nil end
  end
  -- the picks
  local n = 0
  for i = max(MN.NAMED_PICKS + 1, cur - 2), min(MN.PICK_MAX, max(MN.NAMED_PICKS + 1, cur + 1)) do
    n = n + 1
    local e = t.picks[t.nFixed.picks + n] or {}
    e.kind, e.i = "pick", i
    t.picks[t.nFixed.picks + n] = e
  end
  setTail(t.picks, t.nFixed.picks, n)
  -- the late buildings, once open
  local nb = 0
  for _, e in ipairs(t.late) do
    if MN.CampOpen(sv, e.b.key) then nb = nb + 1; t.build[t.nFixed.build + nb] = e end
  end
  setTail(t.build, t.nFixed.build, nb)
  -- the Deeps whose bars and stone the camp offers
  local home = (MN.Pick(cur) or MN.PICKS[1]).home - MN.NAMED
  local nd = 0
  local seen = {}
  local function add(k)
    if k >= 1 and k <= MN.DEEP_LAST and not seen[k] and nd < UM.CAMP_DEEP_MAX then seen[k] = true; nd = nd + 1; DEEPS[nd] = k end
  end
  if home >= 0 then for k = home - 1, home + 1 do add(k) end end
  local keys, nk = TCF:MineDeepKeys()
  for i = 1, nk do
    local k, kind = MN.DeepOf(keys[i])
    if kind ~= "bar" then add(k) end
  end
  table.sort(DEEPS)
  for i = nd + 1, #DEEPS do DEEPS[i] = nil end
  local ns, nm = 0, 0
  for i = 1, nd do
    local bar, cut = MN.DeepRefines(DEEPS[i])
    howOf(bar); howOf(cut)
    ns = ns + 1
    local e = t.smelter[t.nFixed.smelter + ns] or {}
    e.kind, e.r = "refine", bar
    t.smelter[t.nFixed.smelter + ns] = e
    nm = nm + 1
    e = t.mason[t.nFixed.mason + nm] or {}
    e.kind, e.r = "refine", cut
    t.mason[t.nFixed.mason + nm] = e
  end
  setTail(t.smelter, t.nFixed.smelter, ns)
  setTail(t.mason, t.nFixed.mason, nm)
end

local function costBar(parent)
  local bar = CreateFrame("StatusBar", nil, parent)
  bar:SetSize(BAR_W - 6, 12)
  bar:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar"); bar:SetStatusBarColor(0.85, 0.55, 0.2)
  bar:SetMinMaxValues(0, 1)
  local bg = bar:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0, 0, 0, 0.6)
  local paid = bar:CreateTexture(nil, "ARTWORK", nil, 2); paid:SetColorTexture(1, 0.82, 0.3, 0.95)
  paid:SetPoint("TOPLEFT"); paid:SetPoint("BOTTOMLEFT"); paid:SetWidth(1); paid:Hide()
  bar.paid = paid
  bar.text = TCF.UI.Text(bar, "GameFontHighlightSmall", "", "LEFT"); bar.text:SetPoint("LEFT", 3, 0)
  if bar.text.SetFont then bar.text:SetFont(STANDARD_TEXT_FONT or "Fonts\\FRIZQT__.TTF", 9, "OUTLINE") end
  bar.text:SetWidth(BAR_W - 10)
  if bar.text.SetWordWrap then bar.text:SetWordWrap(false) end
  return bar
end
-- a cost bar's line (the tests measure it). A long line, "Dark Iron Ore (dug) 1300/1300", leaves " in" out
-- to fit: the bar is green then.
function UM.CampBarLine(key, toward, need, done)
  local line = string.format("%s %s/%s", nameOf(key, need), TCF.Commas(toward), TCF.Commas(need))
  if done and #line <= 25 then line = line .. " in" end
  return line
end
-- a cost bar: handed in (gold) and in this cat's Bag (orange), out of what it takes
local function fillBar(bar, key, need, paid, have)
  local toward = min(need, paid + have)
  bar:SetMinMaxValues(0, need); bar:SetValue(toward)
  local done = paid >= need
  bar:SetStatusBarColor(done and 0.3 or 0.85, done and 0.75 or 0.55, done and 0.3 or 0.2)
  if paid > 0 and not done then
    bar.paid:SetWidth(max(1, (BAR_W - 6) * paid / need)); bar.paid:Show()
  else bar.paid:Hide() end
  setText(bar.text, UM.CampBarLine(key, toward, need, done))
  setShown(bar, true)
end

local function rowFrame(parent, i)
  local U = TCF.UI
  local r = CreateFrame("Frame", nil, parent)
  r:SetSize(ROW_W, UM.CAMP_ROW_H - 2)
  local bg = r:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(1, 1, 1, i % 2 == 0 and 0.05 or 0.09)
  r.icon = r:CreateTexture(nil, "ARTWORK"); r.icon:SetSize(36, 36); r.icon:SetPoint("TOPLEFT", 6, -8)
  r.name = U.Text(r, "GameFontNormal", "", "LEFT"); r.name:SetPoint("TOPLEFT", 50, -5); r.name:SetWidth(300)
  -- (1.9.1, M5) a Make row's building, right of its name
  r.station = U.Text(r, "GameFontDisableSmall", "", "RIGHT"); r.station:SetPoint("TOPRIGHT", -108, -7); r.station:SetWidth(120)
  r.station:Hide()
  r.sub = U.Text(r, "GameFontHighlightSmall", "", "LEFT"); r.sub:SetPoint("TOPLEFT", 50, -22); r.sub:SetWidth(UM.CAMP_LINE_W)
  r.line = U.Text(r, "GameFontDisableSmall", "", "LEFT"); r.line:SetPoint("TOPLEFT", 50, -36); r.line:SetWidth(UM.CAMP_LINE_W)
  for _, fs in ipairs({ r.name, r.sub, r.line, r.station }) do if fs.SetWordWrap then fs:SetWordWrap(false) end end
  r.bars = {}
  for k = 1, 4 do
    local b = costBar(r)
    b:SetPoint("TOPLEFT", 50 + ((k - 1) % 2) * BAR_W, -21 - floor((k - 1) / 2) * 15)
    b:Hide()
    r.bars[k] = b
  end
  r.btnA = U.Button(r, "Hand in", 96, 22, function() UM.CampButton(r, "a") end); r.btnA:SetPoint("TOPRIGHT", -6, -4)
  r.btnB = U.Button(r, "Make all", 96, 20, function() UM.CampButton(r, "b") end); r.btnB:SetPoint("TOPRIGHT", -6, -28)
  -- (1.9.1, M4) the Trade Gold a build or upgrade takes, under its button
  r.gold = U.Text(r, "GameFontHighlightSmall", "", "RIGHT"); r.gold:SetPoint("TOPRIGHT", -8, -31); r.gold:SetWidth(120)
  if r.gold.SetWordWrap then r.gold:SetWordWrap(false) end
  r.gold:Hide()
  r:EnableMouse(true)
  U.Tip(r, function(tt) UM.CampRowTip(tt, r) end)
  r:Hide()
  return r
end

function UM.BuildCampCard(v)
  local U = TCF.UI
  local f = CreateFrame("Frame", nil, v.field)
  f:SetAllPoints(v.field); MK.Level(f, v.field, 42)
  f:EnableMouse(true)
  if f.EnableMouseWheel then f:EnableMouseWheel(true) end
  f:SetScript("OnMouseWheel", function(_, delta) UM.CampScroll((tonumber(delta) or 0) > 0 and -1 or 1) end)
  f:Hide()
  local bg = f:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.06, 0.045, 0.04, 0.97)
  local c = { frame = f, mode = "camp", tab = "build", filter = "all", page = {}, entries = tabEntries(), rows = {}, tabs = {}, slots = {}, makeList = {} }
  c.title = U.Text(f, "GameFontNormalLarge", "Your camp", "LEFT"); c.title:SetPoint("TOPLEFT", 12, -9)
  c.sub = U.Text(f, "GameFontHighlightSmall", "", "LEFT"); c.sub:SetPoint("TOPLEFT", 128, -13); c.sub:SetWidth(430)
  if c.sub.SetWordWrap then c.sub:SetWordWrap(false) end
  local close = U.Button(f, "Close", 64, 20, function() UM.CloseCamp(); TCF:PlaySound("click") end)
  close:SetPoint("TOPRIGHT", -8, -8)
  -- the left column's buttons: Build and Decor on the Camp board, the filters on the Make list (set by UM.RefreshCamp)
  for i = 1, #UM.MAKE_FILTERS do
    local b
    b = U.Button(f, "", 112, 22, function() UM.CampTab(b.key); TCF:PlaySound("click") end)
    b:SetPoint("TOPLEFT", 8, -36 - (i - 1) * 25)
    U.Tip(b, function(tt) UM.CampTabTip(tt, b.key) end)
    c.tabs[i] = b
  end
  -- from one card to the other
  c.swap = U.Button(f, "Make", 112, 22, function() UM.CampSwap(); TCF:PlaySound("click") end)
  c.swap:SetPoint("TOPLEFT", 8, -322)
  U.Tip(c.swap, function(tt)
    local make = c.mode ~= "make"
    tt:AddLine(make and "Make" or "Your camp", 1, 0.82, 0)
    tt:AddLine(make and "Your camp's furnace, kiln and bench in one list." or "Build your camp's buildings and set out decor.", 1, 1, 1, true)
  end)
  c.who = U.Text(f, "GameFontDisableSmall", "", "LEFT"); c.who:SetPoint("TOPLEFT", 10, -36 - #UM.CAMP_TABS * 25 - 7); c.who:SetWidth(112)
  c.head = U.Text(f, "GameFontHighlightSmall", "", "LEFT"); c.head:SetPoint("TOPLEFT", 130, -38); c.head:SetWidth(ROW_W)
  if c.head.SetWordWrap then c.head:SetWordWrap(false) end
  -- the decor slots (the Decor tab): click a placed piece to take it down
  for i = 1, MN.SLOTS_MAX do
    local s = CreateFrame("Button", nil, f)
    s:SetSize(28, 28); s:SetPoint("TOPLEFT", 128 + (i - 1) * 31, -54)
    local sbg = s:CreateTexture(nil, "BACKGROUND"); sbg:SetAllPoints(); sbg:SetColorTexture(0.14, 0.11, 0.1, 0.95)
    s.icon = s:CreateTexture(nil, "ARTWORK"); s.icon:SetAllPoints(); s.icon:SetTexture(ART .. "decor")
    s.lock = s:CreateTexture(nil, "OVERLAY"); s.lock:SetAllPoints(); s.lock:SetColorTexture(0, 0, 0, 0.6)
    s:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    s.i = i
    s:SetScript("OnClick", function() UM.CampSlotClick(i); TCF:PlaySound("click") end)
    U.Tip(s, function(tt) UM.CampSlotTip(tt, i) end)
    s:Hide()
    c.slots[i] = s
  end
  for i = 1, UM.CAMP_ROWS do c.rows[i] = rowFrame(f, i) end
  c.prev = U.Button(f, "<", 26, 20, function() UM.CampScroll(-1); TCF:PlaySound("click") end); c.prev:SetPoint("TOPLEFT", 10, -356)
  c.next = U.Button(f, ">", 26, 20, function() UM.CampScroll(1); TCF:PlaySound("click") end); c.next:SetPoint("TOPLEFT", 92, -356)
  c.pageText = U.Text(f, "GameFontHighlightSmall", "", "CENTER"); c.pageText:SetPoint("TOPLEFT", 36, -360); c.pageText:SetWidth(56)
  c.status = U.Text(f, "GameFontNormalSmall", "", "LEFT"); c.status:SetPoint("BOTTOMLEFT", 130, 6); c.status:SetWidth(ROW_W)
  -- (1.9.1, M5) For my goal with nothing to make
  c.empty = U.Text(f, "GameFontHighlightSmall", "Nothing to make for your goal right now: its goods are dug, not made, or already in your Bag. Everything lists every recipe.", "LEFT")
  c.empty:SetPoint("TOPLEFT", 134, -62); c.empty:SetWidth(ROW_W - 12); c.empty:Hide()
  if c.status.SetWordWrap then c.status:SetWordWrap(false) end
  v.camp = c
end

-- tab: "build" or "decor" (the Camp board), "make", "all", "smelter", "kiln", "mason" or "goal" (the Make list and its
-- filter); nil: the Camp board as it was
function UM.OpenCamp(tab)
  local v = UM.v
  if not (v and v.camp and v.m) then return false end
  UM.Lift()
  -- (v2, step 7 review) one card at a time: the Map, the Journal and the welcome back card make way
  if v.mapShown and UM.CloseMap then UM.CloseMap() end
  if v.journalShown and UM.CloseJournal then UM.CloseJournal() end
  if v.welcomeShown and UM.HideWelcome then UM.HideWelcome() end
  local c = v.camp
  if tab == "make" then
    c.mode = "make"
    if not c.filterSet then c.filter = UM.MakeDefaultFilter() end
  elseif UM.MAKE_TAB_OF[tab] then c.mode, c.filter, c.filterSet = "make", tab, true
  elseif tab == "decor" then c.mode, c.tab = "camp", "decor"
  elseif tab or c.mode ~= "camp" then c.mode, c.tab = "camp", "build" end
  c.frame:Show()
  v.campShown = true
  v.hintT = 0   -- (the hint clears on the next frame)
  setText(c.status, "")
  UM.RefreshCamp()
  return true
end
-- the Make list (filter: as UM.OpenCamp's)
function UM.OpenMake(filter) return UM.OpenCamp(filter or "make") end
function UM.CloseCamp()
  local v = UM.v
  if not (v and v.camp) then return end
  v.camp.frame:Hide()
  v.campShown = false
end
function UM.ToggleCamp()
  local v = UM.v
  if v and v.campShown and v.camp.mode == "camp" then UM.CloseCamp() else UM.OpenCamp("build") end
end
function UM.ToggleMake()
  local v = UM.v
  if v and v.campShown and v.camp.mode == "make" then UM.CloseCamp() else UM.OpenMake() end
end
function UM.CampSwap()
  local c = UM.v.camp
  if c.mode == "make" then UM.OpenCamp("build") else UM.OpenMake() end
end
-- the Make list opens on For my goal while the goal needs anything made, else on Everything
function UM.MakeDefaultFilter()
  local v = UM.v
  local GN = MN.GoalNeeds(TCF, v.m.sv)
  for _, r in ipairs(MN.REFINE) do if (GN[r.out] or 0) > 0 then return "goal" end end
  return "all"
end
function UM.CampTab(key)
  local c = UM.v.camp
  if c.mode == "make" then c.filter, c.filterSet = key, true else c.tab = key end
  setText(c.status, "")
  UM.RefreshCamp()
end
function UM.CampScroll(d)
  local c = UM.v.camp
  local k = c.mode == "make" and ("make:" .. c.filter) or c.tab
  c.page[k] = max(0, (c.page[k] or 0) + d)
  UM.RefreshCamp()
end
function UM.CampTabTip(tt, key)
  if key == "build" then
    tt:AddLine("Build", 1, 0.82, 0)
    tt:AddLine("Each building goes up a level at a time and opens new things to make. As you build, the camp grows into a town on the grass.", 1, 1, 1, true)
  elseif key == "decor" then
    tt:AddLine("Decor", 1, 0.82, 0)
    tt:AddLine("Pieces for looks, set out in your home's slots on the grass.", 1, 1, 1, true)
  elseif key == "all" then
    tt:AddLine("Everything", 1, 0.82, 0)
    tt:AddLine("Every recipe of your camp, what you can make now first.", 1, 1, 1, true)
  elseif key == "goal" then
    tt:AddLine("For my goal", 1, 0.82, 0)
    tt:AddLine("Only what your goal card still needs you to make, down to the bars.", 1, 1, 1, true)
  else
    local b = MN.CAMP_BY_KEY[key]
    tt:AddLine(UM.StationName(key), 1, 0.82, 0)
    local lv = MN.CampLevel(UM.v.m.sv, key)
    tt:AddLine(b and (lv > 0 and b.levels[lv].about or ("Not built yet. " .. (b.levels[1].about or ""))) or "", 1, 1, 1, true)
  end
end
-- a building's name as it stands ("Clay Furnace", "Brick Furnace", "Kiln", "Mason's Bench"; the first level until it is built)
function UM.StationName(key)
  local b = MN.CAMP_BY_KEY[key]
  if not b then return "" end
  local lv = UM.v and UM.v.m and MN.CampLevel(UM.v.m.sv, key) or 0
  local l = b.levels[max(1, lv)]
  return ((l.name or b.name):gsub(", level %d+$", ""))
end
local function rowsOn(c) return (c.mode == "camp" and c.tab == "decor") and UM.CAMP_ROWS - 1 or UM.CAMP_ROWS end

-- the header line of each tab
local function headLine(sv, c, m)
  if c.mode == "make" then
    local f = c.filter
    if f == "all" then return "Every recipe of your camp. What you can make now comes first." end
    if f == "goal" then
      local _, def = MN.GoalNeeds(TCF, sv)
      if not def then return "Your goal needs nothing made." end
      return string.format("What to make for your goal, the %s.", def.name)
    end
    local lv = MN.CampLevel(sv, f)
    local b = MN.CAMP_BY_KEY[f]
    if not b then return "" end
    if lv <= 0 then return string.format("Build the %s first, on the Camp board.", b.levels[1].name) end
    return string.format("%s. %s", b.levels[lv].name, b.levels[lv].about or "")
  end
  if c.tab == "build" then
    -- (v2, step 10) the town the camp grows into (MineStops.lua)
    if MN.TownLine then return MN.TownLine(sv) end
    return "Each building goes up a level at a time and opens new things to make."
  end
  return string.format("Decor grows your town. Your home has %d slots; click a placed piece to take it down.", MN.CampSlots(sv))
end

local costRows = {}
UM.UPGRADE_ICON = { whet = "INV_Stone_SharpeningStone_01", lamp = "INV_Misc_Candle_02", haft = "INV_Pick_03" }
-- a project row: its bars and its button
local function projectRow(r, sv, def, why, doneText, lockedLine)
  local mats = bag()
  local cost = MN.ProjectCost(sv, def)
  local n = MN.CostRows(cost, costRows)
  local workable = why == nil
  for k, b in ipairs(r.bars) do
    local row = costRows[k]
    if workable and row and k <= n then
      local paid = MN.Paid(sv, def.pkey, row[1])
      fillBar(b, row[1], row[2], paid, max(0, min(floor(mats[row[1]] or 0), row[2] - paid)))
    else b:Hide() end
  end
  setShown(r.sub, not workable); setShown(r.line, not workable)
  if not workable then
    setText(r.sub, why == "done" and doneText or why)
    if why ~= "done" and lockedLine then setText(r.line, lockedLine)
    else
      setText(r.line, why == "done" and "" or ("Takes " .. countList(costRows, n, UM.CAMP_LINE_W - estW("Takes .", UM.SMALL)) .. "."))
    end
  end
  local left, could = MN.ProjectLeft(TCF, sv, def)
  -- (1.9.1, M4) its Trade Gold, paid with the last goods: white when this cat has it. Build and Make it only when the
  -- goods and the gold are both there (M4 review); short of the gold the button hands in the goods
  local gold, _, canPay = TCF:MineGoldNow(sv, def)
  r.btnA:SetText(could >= left and canPay and "Make it" or "Hand in")
  if def.kind == "build" and could >= left and canPay then r.btnA:SetText("Build") end
  r.btnA:SetEnabled(workable and (could > 0 or (left <= 0 and canPay)))
  setShown(r.btnA, why ~= "done")
  if gold > 0 and why ~= "done" then
    -- (1.9.1 review) the Trade Gold coin instead of the words, so a long amount stays on its line
    setText(r.gold, (canPay and "|cffffffff" or "|cffff7a5a") .. "+ " .. TCF.GoldStr(gold, 11) .. "|r")
    r.gold:Show()
  else r.gold:Hide() end
end

function UM.RefreshCampRow(r, e, sv, m)
  r.entry = e
  r.def, r.recipe, r.jdecor = nil, nil, nil
  r.icon:SetVertexColor(1, 1, 1); r.icon.jfile = nil
  local mats = bag()
  setShown(r.btnB, false)
  r.icon:SetDesaturated(false)
  r.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  r.gold:Hide()
  setShown(r.station, false)
  r.locked = nil
  r.line:SetTextColor(0.5, 0.5, 0.5)
  if e.kind == "refine" then
    -- (1.9.1, M5) a row of the Make list: its building, what it makes from what, what it is for, and Make (one batch) and
    -- Make all, each with how many it makes; a recipe whose building is not built yet names it and what it takes
    local rc = e.r
    r.recipe = rc
    r.icon:SetTexture(iconOf(rc.out))
    setText(r.name, rc.name)
    setText(r.station, ((MN.LevelName(rc.station, rc.lvl) or ""):gsub("^the ", "")))
    setShown(r.station, true)
    for _, b in ipairs(r.bars) do b:Hide() end
    setShown(r.sub, true); setShown(r.line, true)
    setText(r.sub, rc.how .. ".")
    local why = MN.RefineReady(sv, rc)
    local can = MN.RefineMax(mats, rc)
    local have = floor(tonumber(mats[rc.out]) or 0)
    r.locked = why ~= nil
    if why then
      r.icon:SetDesaturated(true)
      setText(r.line, UM.MakeLockedLine(sv, rc))
      r.line:SetTextColor(1, 0.6, 0.4)
      r.btnA:SetText("Build it"); r.btnA:SetEnabled(true); setShown(r.btnA, true)
      setShown(r.btnB, false)
    else
      local GN, gdef = MN.GoalNeeds(TCF, sv)
      local want = GN[rc.out] or 0
      local line
      if want > 0 and gdef then
        line = string.format("For your goal: the %s needs %s. In your Bag: %s.", gdef.name, TCF.Commas(want), TCF.Commas(have))
        if estW(line, UM.SMALL) > UM.CAMP_LINE_W then line = string.format("For your goal: %s more. In your Bag: %s.", TCF.Commas(want), TCF.Commas(have)) end
        r.line:SetTextColor(0.55, 1, 0.55)
      else
        local short = MN.USES_SHORT[rc.out]
        local tail = string.format(" In your Bag: %s.", TCF.Commas(have))
        line = short and ("Used for " .. short .. ".") or ""
        if line ~= "" and estW(line .. tail, UM.SMALL) > UM.CAMP_LINE_W then line = "" end
        line = (line .. tail):gsub("^ ", "")
        r.line:SetTextColor(0.7, 0.7, 0.7)
      end
      setText(r.line, line)
      local all = MN.RefineAll(sv, mats, rc)
      r.btnA:SetText(can > 0 and ("Make " .. TCF.Commas(rc.n)) or "Make"); r.btnA:SetEnabled(can > 0); setShown(r.btnA, true)
      r.btnB:SetText(all > 0 and ("Make " .. TCF.Commas(all * rc.n)) or "Make all"); r.btnB:SetEnabled(can > 0); setShown(r.btnB, true)
    end
  elseif e.kind == "build" then
    local b = e.b
    local lv = MN.CampLevel(sv, b.key)
    local nextLv = b.levels[lv + 1]
    r.icon:SetTexture(ART .. "camp_build")
    local art = nextLv and nextLv.art or b.levels[lv].art
    tc(r.icon, CAMP_TC[art])
    if nextLv then
      local def, why = MN.Project(sv, nextLv.pkey)
      r.def = def
      setText(r.name, string.format("%s%s", nextLv.name, lv > 0 and (" (now: " .. b.levels[lv].name .. ")") or ""))
      projectRow(r, sv, def, why, "Built.", nextLv.about)
      if why == nil then r.icon:SetDesaturated(false) else r.icon:SetDesaturated(true) end
    else
      setText(r.name, b.levels[lv].name)
      for _, bar in ipairs(r.bars) do bar:Hide() end
      setShown(r.sub, true); setShown(r.line, true)
      setText(r.sub, "Built, as far as it goes."); setText(r.line, b.levels[lv].about or "")
      setShown(r.btnA, false)
    end
  elseif e.kind == "pick" then
    local p = MN.Pick(e.i)
    local def, why = MN.Project(sv, p.pkey)
    r.def = def
    r.icon:SetTexture(TCF.Icon("INV_Pick_02"))
    local using = sv.up.pick == e.i
    setText(r.name, string.format("%s (power %s)%s", p.name, UM.PowerText(p.power), using and ", in use" or ""))
    projectRow(r, sv, def, why, using and "Made, and in your cat's paws." or "Made. You have a better one now.",
      string.format("Made for %s.", MN.LayerInText(p.home)))
    r.icon:SetDesaturated(why ~= nil and why ~= "done")
  elseif e.kind == "upgrade" then
    local u = e.u
    local rank = MN.RankOf(sv, u.key)
    local nr = min(u.ranks, rank + 1)
    local def, why = MN.Project(sv, u.pkeys[nr])
    if rank >= u.ranks then why = "done" end
    r.def = def
    r.icon:SetTexture(TCF.Icon(UM.UPGRADE_ICON[u.key]))
    local what
    if u.key == "whet" then what = string.format("+5%% pick power a rank (%d of %d)", rank, u.ranks)
    elseif u.key == "lamp" then what = string.format("light radius %d (%d of %d)", MN.N.LIGHT[rank + 1], rank, u.ranks)
    else what = string.format("a swing takes %.2f s (%d of %d)", MN.N.HAFT[rank + 1], rank, u.ranks) end
    setText(r.name, u.name .. ": " .. what)
    projectRow(r, sv, def, why, "Every rank is made.", nil)
    r.icon:SetDesaturated(why ~= nil and why ~= "done")
  elseif e.kind == "jdecor" then
    -- (v2, step 7) a piece from the Claim Journal: never made at a station, one of a kind; Place sets it out
    local d = MN.DECOR_BY_KEY[e.key]
    r.jdecor = e.key
    if UM.DecorLook then UM.DecorLook(r.icon, d) end
    local placed = MN.DecorPlaced(sv, e.key)
    setText(r.name, string.format("%s (%s)", d.name, placed > 0 and "set out" or "not set out"))
    for _, b in ipairs(r.bars) do b:Hide() end
    setShown(r.sub, true); setShown(r.line, true)
    setText(r.sub, d.wonder and "A Wonder from your Claim Journal. One of a kind." or "From your Claim Journal: a page's second full set. One of a kind.")
    setText(r.line, "Decor, for looks only.")
    setShown(r.btnA, false)
    r.btnB:SetText("Place")
    local free = false
    for i = 1, MN.CampSlots(sv) do if not sv.slots[i] then free = true; break end end
    r.btnB:SetEnabled(placed < 1 and free)
    setShown(r.btnB, true)
  elseif e.kind == "decor" then
    local d = e.d
    local def, why = MN.Project(sv, d.pkey)
    r.def = def
    r.icon:SetTexture(ART .. "decor"); r.icon.jfile = "decor"; tc(r.icon, DECOR_TC[d.art])
    local owned, placed = MN.DecorOwned(sv, d.key), MN.DecorPlaced(sv, d.key)
    setText(r.name, owned > 0 and string.format("%s (%d made, %d set out)", d.name, owned, placed) or d.name)
    projectRow(r, sv, def, why, d.key == "miner_statue" and "Made: it takes your cat's look." or "Made.", nil)
    r.icon:SetDesaturated(why ~= nil and why ~= "done")
    r.btnB:SetText("Place")
    local free = false
    for i = 1, MN.CampSlots(sv) do if not sv.slots[i] then free = true; break end end
    r.btnB:SetEnabled(owned > placed and free)
    setShown(r.btnB, owned > 0)
    if owned > 0 and r.btnA:IsShown() and r.btnA:GetText() == "Make it" then r.btnA:SetText("Make another") end
  end
  r:Show()
end

-- (1.9.1, M5) a Make row whose building is not built: "Build the Kiln first: 80 Clay and 40 Rough Stone."
function UM.MakeLockedLine(sv, rc)
  local b = MN.CAMP_BY_KEY[rc.station]
  local lv = b and b.levels[rc.lvl]
  if not lv then return MN.RefineReady(sv, rc) or "" end
  local def, why = MN.Project(sv, lv.pkey)
  if why and why ~= "done" then
    -- an earlier level comes first
    return string.format("Needs the %s. %s", lv.name, why)
  end
  local n = MN.CostRows(MN.ProjectCost(sv, def), costRows)
  local head = string.format("Build the %s first: ", lv.name)
  return head .. countList(costRows, n, UM.CAMP_LINE_W - estW(head .. ".", UM.SMALL)) .. "."
end
-- the Make list's rows for a filter (a reused list): Everything puts what this cat can make now first, then what its
-- buildings can make, then what waits for a building; For my goal keeps only what the goal still needs you to make
local MAKEORDER = { smelter = 1, kiln = 2, mason = 3 }
local function makeRank(sv, mats, rc)
  if MN.RefineReady(sv, rc) then return 3 end
  return MN.RefineMax(mats, rc) > 0 and 1 or 2
end
function UM.MakeEntries(c, sv)
  local t = c.entries
  local list = c.makeList
  local n = 0
  local f = c.filter
  local mats = bag()
  local GN = f == "goal" and MN.GoalNeeds(TCF, sv) or nil
  local function add(e) n = n + 1; list[n] = e end
  if f == "smelter" or f == "kiln" or f == "mason" then
    for _, e in ipairs(t[f]) do add(e) end
  else
    for pass = 1, 3 do
      for _, st in ipairs({ "smelter", "kiln", "mason" }) do
        for _, e in ipairs(t[st]) do
          local rc = e.r
          if (f ~= "goal" or (GN[rc.out] or 0) > 0) and makeRank(sv, mats, rc) == pass then add(e) end
        end
      end
    end
  end
  for i = n + 1, #list do list[i] = nil end
  return list
end
function UM.RefreshCamp()
  local v = UM.v
  local c = v and v.camp
  if not (c and v.campShown and v.m) then return end
  local m = v.m
  local sv = m.sv
  local make = c.mode == "make"
  -- the left column: Build and Decor, or the Make list's filters
  local defs = make and UM.MAKE_FILTERS or UM.CAMP_TABS
  local sel = make and c.filter or c.tab
  for i, b in ipairs(c.tabs) do
    local d = defs[i]
    if d then
      b.key = d.key
      b:SetText(d.key == "smelter" and UM.StationName("smelter") or d.name)
      if d.key == sel then b:LockHighlight() else b:UnlockHighlight() end
      b:Show()
    else b.key = nil; b:Hide() end
  end
  c.who:ClearAllPoints(); c.who:SetPoint("TOPLEFT", 10, -36 - #defs * 25 - 7)
  c.swap:SetText(make and "Your camp" or "Make")
  setText(c.title, make and "Make" or "Your camp")
  local cl = TCF.CLASS_BY_KEY and TCF.CLASS_BY_KEY[TCF.db.class]
  -- (final review) the Camp board says what the town gives the professions; sharing and handing in parts moved to the left
  setText(c.sub, make and "Bars, bricks and cut stone from your goods, from anywhere in the mine."
    or (MN.TownSubLine and MN.TownSubLine(sv)) or "All your cats share the camp. Hand in a part now, the rest later from any cat.")
  local whose = cl and string.format("What you hand in or make comes from your %s's Bag.", cl.name) or "What you hand in or make comes from this cat's Bag."
  setText(c.who, make and whose or ("All your cats share the camp. Hand in a part now, the rest later from any cat. " .. whose))
  setText(c.head, headLine(sv, c, m))
  UM.CampDeepEntries(c.entries, sv)
  local list = make and UM.MakeEntries(c, sv) or (c.entries[c.tab] or {})
  local pk = make and ("make:" .. c.filter) or c.tab
  local per = rowsOn(c)
  local pages = max(1, math.ceil(#list / per))
  local page = min(c.page[pk] or 0, pages - 1)
  c.page[pk] = page
  local decor = not make and c.tab == "decor"
  local y0 = decor and -86 or -56
  for i, r in ipairs(c.rows) do
    local e = i <= per and list[page * per + i]
    r:ClearAllPoints(); r:SetPoint("TOPLEFT", c.frame, "TOPLEFT", 128, y0 - (i - 1) * UM.CAMP_ROW_H)
    if e then UM.RefreshCampRow(r, e, sv, m) else r.entry = nil; r:Hide() end
  end
  setShown(c.prev, pages > 1); setShown(c.next, pages > 1); setShown(c.pageText, pages > 1)
  setText(c.pageText, string.format("%d / %d", page + 1, pages))
  setShown(c.empty, make and #list == 0)
  local open = MN.CampSlots(sv)
  for i, s in ipairs(c.slots) do
    if decor then
      local key = sv.slots[i]
      local d = key and MN.DECOR_BY_KEY[key]
      if UM.DecorLook then UM.DecorLook(s.icon, d) else tc(s.icon, DECOR_TC[d and d.art or "slot"]) end
      setShown(s.lock, i > open)
      s:Show()
    else s:Hide() end
  end
end

-- the buttons of a row
local LEFT = {}
local function listOut(cost, paidKey, sv, room)
  local n = MN.CostRows(cost, costRows)
  local k = 0
  for i = 1, n do
    local row = costRows[i]
    local left = row[2] - MN.Paid(sv, paidKey, row[1])
    if left > 0 then
      k = k + 1
      local out = LEFT[k] or {}
      LEFT[k] = out
      out[1], out[2] = row[1], left
    end
  end
  return countList(LEFT, k, room)
end
-- the status line after a part was handed in (504 px, one line: a long list names what fits, "and 2 more")
function UM.HandedText(handed, def, sv)
  local head = string.format("Handed in %s goods. Still to come: ", TCF.Commas(handed))
  return head .. listOut(MN.ProjectCost(sv, def), def.pkey, sv, ROW_W - 6 - estW(head .. ".", UM.SMALL)) .. "."
end
function UM.CampButton(r, which)
  local v = UM.v
  local c = v.camp
  local sv = v.m.sv
  local msg
  if r.recipe and r.locked then
    -- (1.9.1, M5) Build it: the Camp board, where the building is
    return UM.OpenCamp("build")
  elseif r.recipe then
    local n, why = TCF:MineRefine(r.recipe.key, which == "b" and "all" or 1)
    if n > 0 then
      msg = string.format("Made %s %s.", TCF.Commas(n * r.recipe.n), nameOf(r.recipe.out, n * r.recipe.n))
      UM.Sound("loot")
    elseif why == "kept" then msg = "Make all keeps what your next build or pick still needs. Make still makes one batch."
    else msg = why == "none" and "This cat's Bag doesn't have enough for that." or why end
  elseif r.jdecor and which == "b" then
    local slot = TCF:MinePlaceDecor(r.jdecor)
    local d = MN.DECOR_BY_KEY[r.jdecor]
    msg = slot and string.format("%s set out in slot %d.", d.name, slot) or "No free slot. Take a piece down first, or build a bigger home."
  elseif r.def and which == "b" then
    local slot, why = TCF:MinePlaceDecor(r.def.decor.key)
    msg = slot and string.format("%s set out in slot %d.", r.def.name, slot) or "No free slot. Take a piece down first, or build a bigger home."
  elseif r.def then
    local def = r.def
    local handed, done, why = TCF:MineHandIn(def.pkey)
    if done then msg = string.format("%s: done.", def.name)
    elseif why == "gold" then msg = TCF:MineGoldWhy(sv, def)
    elseif handed > 0 then msg = UM.HandedText(handed, def, sv)
    else msg = why == "none" and "This cat's Bag has none of what it still needs." or why end
    if handed > 0 then UM.Sound("loot") end
  end
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  v.panelDirty = true
  UM.RefreshCamp()
  setText(c.status, msg or "")
end

function UM.CampRowTip(tt, r)
  local v = UM.v
  local sv = v and v.m and v.m.sv
  if not sv or not r.entry then return end
  if r.recipe then
    local rc = r.recipe
    tt:AddLine(rc.name, 1, 0.82, 0)
    tt:AddLine(string.format("At %s: %s.", (MN.LevelName(rc.station, rc.lvl)), rc.how), 1, 1, 1, true)
    if r.locked then
      tt:AddLine(UM.MakeLockedLine(sv, rc) .. " Build it opens the Camp board.", 1, 0.6, 0.4, true)
    else
      tt:AddLine("The first button makes one batch. The second makes as many as this cat's Bag allows, but keeps what your goal still needs.", 0.8, 0.8, 0.8, true)
    end
    tt:AddLine(" ")
    UM.GoodTip(tt, rc.out)
    return
  end
  local def = r.def
  if not def then return end
  tt:AddLine(def.name, 1, 0.82, 0)
  if def.kind == "build" and def.b.levels[def.lvl].about then tt:AddLine(def.b.levels[def.lvl].about, 1, 1, 1, true) end
  if def.kind == "decor" then tt:AddLine("Decor, for looks only. It goes in a free slot of your home.", 1, 1, 1, true) end
  local mats = bag()
  local cost = MN.ProjectCost(sv, def)
  MN.CostRows(cost, costRows)
  for _, row in ipairs(costRows) do
    local paid = MN.Paid(sv, def.pkey, row[1])
    tt:AddLine(string.format("%s: %s handed in, %s in this cat's Bag, %s needed", nameOf(row[1], row[2]), TCF.Commas(paid),
      TCF.Commas(floor(mats[row[1]] or 0)), TCF.Commas(row[2])), 0.85, 0.85, 0.85)
  end
  local gold, secs = TCF:MineProjectGold(sv, def)
  if gold > 0 then
    local have = TCF.FormatBig(floor(tonumber(TCF:ProfState().gold) or 0))
    if TCF:MineEarnsGold() then
      tt:AddLine(string.format("Trade Gold: %s, about %s of this cat's income. Paid when the last goods are in. This cat has %s.",
        TCF.FormatBig(gold), MN.DurText(secs), have), 1, 0.82, 0.3, true)
    else   -- (1.9.1, M8) a cat with no income of its own yet: where the gold comes from
      tt:AddLine(string.format("Trade Gold: %s. Paid when the last goods are in. This cat has %s. %s", TCF.FormatBig(gold), have, MN.GOLD_FROM),
        1, 0.82, 0.3, true)
    end
  end
  tt:AddLine("Hand in gives what this cat has now; the rest can come later from any of your cats.", 0.6, 0.8, 1, true)
end

function UM.CampSlotClick(i)
  local v = UM.v
  local c = v.camp
  local sv = v.m.sv
  if sv.slots[i] then
    local d = MN.DECOR_BY_KEY[sv.slots[i]]
    TCF:MineTakeDown(i)
    setText(c.status, string.format("%s taken down. Place it again from its row.", d and d.name or "The piece"))
  else
    setText(c.status, i > MN.CampSlots(sv) and "A bigger home opens this slot." or "An empty slot. Use Place on a decor row.")
  end
  UM.RefreshCamp()
end
function UM.CampSlotTip(tt, i)
  local v = UM.v
  local sv = v.m.sv
  local key = sv.slots[i]
  local d = key and MN.DECOR_BY_KEY[key]
  tt:AddLine(d and d.name or string.format("Slot %d", i), 1, 0.82, 0)
  if d then tt:AddLine("Click to take it down.", 1, 1, 1, true)
  elseif i > MN.CampSlots(sv) then tt:AddLine("Opens with a bigger home: 10 slots with the Timber Cabin, 16 with the Stone Lodge.", 1, 1, 1, true)
  else tt:AddLine("Empty. Use Place on a decor row to set a piece out here.", 1, 1, 1, true) end
end

---------------------------------------------------------------- built with the side panel
function UM.BuildCamp(v)
  local U = TCF.UI
  UM.BuildCampSurface(v)
  UM.BuildCampCard(v)
  -- (1.9.1, M5) the compact HUD's goal line opens All goals (UI_MineGoals.lua), with Show me and the goal's button
  local hb = CreateFrame("Button", nil, v.hud); hb:SetPoint("TOPLEFT", 0, 0); hb:SetSize(450, 20)
  hb:SetScript("OnClick", function() UM.ToggleGoals(); TCF:PlaySound("click") end)
  U.Tip(hb, function(tt)
    tt:AddLine("Your goal", 1, 0.82, 0)
    tt:AddLine("Click to see every step, where each good is found, Show me and the road ahead.", 1, 1, 1, true)
  end)
  v.hudNextBtn = hb
end

---------------------------------------------------------------- test mode boosts (TestTools.lua)
if TCF.RegisterTestBoost then
  TCF.RegisterTestBoost("Mine", "minecampopen", "Mine: open the camp", function(self)
    UM.Open()
    return UM.OpenCamp("build")
  end)
  TCF.RegisterTestBoost("Mine", "minemakeopen", "Mine: open the Make list", function(self)
    UM.Open()
    return UM.OpenMake("all")
  end)
end

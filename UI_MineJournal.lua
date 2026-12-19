-- TapCatForever: the Claim Journal on screen (1.9.0, the endless mine, build steps 7 and 9; MineJournal.lua holds the rules;
-- notes/1.9.0/mine_v2_proposal.md sections 4.1 and 4.3). This file draws:
--   in the mine     a sparkle on a buried curio in your light, a gold glint on a Wonder's cells, and the Wonder itself in
--                   the back wall of the cells you dug out of it; the readout's "Something is buried in this rock"
--   the haul bar    the Journal button every curio flies into, the way goods fly into the Bag
--   the Journal     a card over the playfield: Curios (a page a place, three sets of 4 in the Compendium's item cells, a
--                   silhouette and a hint for each piece not found yet, "Collected X / Y"), Wonders, Lore pages, the Curio
--                   Cabinet's shelves and the Claim Log
--   the camp        the Curio Cabinet on the surface (once a set is full), the Journal's decor (a Curio Stand with its
--                   place's rare Relic, a Wonder), the Pick Ladder's Journal line
--   welcome back    after 7 or more server days away, a card with where the cat is and what is next
-- Everything is made once and pooled. The sparkles and the Wonder's cells are placed when the view crosses a cell or the
-- mine changes (only what is in view); a frame only breathes the sparkles, with no garbage.
local ADDON, TCF = ...
local floor, min, max, abs, sin, pi = math.floor, math.min, math.max, math.abs, math.sin, math.pi

TCF.UI = TCF.UI or {}
local UM = TCF.UI.MINE
local MK = TCF.UI.MK
local MN = TCF.MINE
local ART = UM.ART
local CH = MN.CHUNK

local function setText(fs, t)
  t = t or ""
  if fs.shown ~= t then fs.shown = t; fs:SetText(t) end
end
local function setShown(f, on)
  on = on and true or false
  if (f:IsShown() and true or false) ~= on then f:SetShown(on) end
end
local function tc(t, q) t:SetTexCoord(q[1], q[2], q[3], q[4]) end

---------------------------------------------------------------- art (tools/make_mine_art.py --journal)
-- curios.tga: 16 x 16 cells of 64 px: the 168 curios (place by place, set by set), then the Journal's own pieces and a
-- square picture of each place's Wonder; wonders.tga: 512 x 512, a box of 160 x 96 px a place (3 to a row), the Wonder
-- drawn from its top left at 32 px a cell
UM.CURIO_TC = {}
for i = 0, 255 do UM.CURIO_TC[i] = MK.CellCoords(i, 16, 16, 64) end
local CURIO_TC = UM.CURIO_TC
local EXTRA = MN.CURIO_ICON_EXTRA
UM.WONDER_PX, UM.WONDER_BOX_W, UM.WONDER_BOX_H, UM.WONDER_ATLAS = 32, 160, 96, 512
-- texcoords of cell (dr, dc) of place p's Wonder (dr, dc nil: the whole Wonder)
function UM.WonderTC(p, w, h, dr, dc)
  local A, px = UM.WONDER_ATLAS, UM.WONDER_PX
  local x0 = ((p - 1) % 3) * UM.WONDER_BOX_W
  local y0 = floor((p - 1) / 3) * UM.WONDER_BOX_H
  local e = 0.5 / A
  if dr then
    return (x0 + dc * px) / A + e, (x0 + (dc + 1) * px) / A - e, (y0 + dr * px) / A + e, (y0 + (dr + 1) * px) / A - e
  end
  return x0 / A + e, (x0 + w * px) / A - e, y0 / A + e, (y0 + h * px) / A - e
end
for _, f in ipairs({ "curios", "wonders", "old_curio" }) do UM.TEXTURES[#UM.TEXTURES + 1] = f end
local GOLD, GREY, LAV = { 1, 0.82, 0.3 }, { 0.75, 0.72, 0.7 }, { 0.75, 0.6, 1 }
local SPARK = { 0.75, 0.95, 1 }

-- a curio's icon on a texture (tinted by its finish); silhouette: drawn dark, as a shadow
function UM.CurioLook(t, icon, tint, silhouette)
  if t.jfile ~= "curios" then t:SetTexture(ART .. "curios"); t.jfile = "curios" end
  tc(t, CURIO_TC[icon] or CURIO_TC[0])
  if silhouette then t:SetVertexColor(0, 0, 0); t:SetAlpha(0.6)
  else
    if tint then t:SetVertexColor(tint[1], tint[2], tint[3]) else t:SetVertexColor(1, 1, 1) end
    t:SetAlpha(1)
  end
end
-- (v2, step 7) a decor piece's picture: the decor atlas, or for the Journal's pieces the curio (a stand) or the Wonder's
-- square picture. UI_MineCamp.lua's slots, picture and rows ask here
function UM.DecorLook(t, d)
  if d and d.journal then
    UM.CurioLook(t, d.icon, d.tint)
  elseif d and d.wonder then
    UM.CurioLook(t, EXTRA.wonder0 + d.wonder - 1, d.tint)
  else
    if t.jfile ~= "decor" then t:SetTexture(ART .. "decor"); t.jfile = "decor" end
    tc(t, UM.DECOR_TC[d and d.art or "slot"] or UM.DECOR_TC.slot)
    t:SetVertexColor(1, 1, 1); t:SetAlpha(1)
  end
end

---------------------------------------------------------------- in the mine: sparkles and the Wonder's cells (pools)
UM.SPARK_N, UM.WONDER_N = 8, 16
local buildField0 = UM.BuildField
function UM.BuildField(v)
  buildField0(v)
  local grid = v.grid
  v.jSpark, v.jWonder, v.jGlint = {}, {}, {}
  for k = 1, UM.SPARK_N do
    local t = grid:CreateTexture(nil, "ARTWORK", nil, 5); t:SetSize(UM.CELL, UM.CELL)
    t:SetTexture(ART .. "props"); tc(t, UM.PROP_TC.glint); t:SetVertexColor(SPARK[1], SPARK[2], SPARK[3])
    if t.SetBlendMode then t:SetBlendMode("ADD") end
    t:Hide()
    t.phase = 0
    v.jSpark[k] = t
  end
  for k = 1, UM.WONDER_N do
    local t = grid:CreateTexture(nil, "ARTWORK", nil, 1); t:SetSize(UM.CELL, UM.CELL); t:SetTexture(ART .. "wonders"); t:Hide()
    v.jWonder[k] = t
    local g = grid:CreateTexture(nil, "ARTWORK", nil, 5); g:SetSize(UM.CELL, UM.CELL)
    g:SetTexture(ART .. "props"); tc(g, UM.PROP_TC.glint); g:SetVertexColor(1, 0.85, 0.4)
    if g.SetBlendMode then g:SetBlendMode("ADD") end
    g:Hide()
    g.phase = 0
    v.jGlint[k] = g
  end
  v.nSpark, v.nWonder, v.nGlint = 0, 0, 0
end
local function slotAt(v, r, c)
  local j, i = r - v.baseR, c - v.baseC
  if j < 0 or j >= UM.SR or i < 0 or i >= UM.SC then return nil end
  return v.slots[j * UM.SC + i + 1]
end
local function lit(s) return s and s.lit or false end
local function at(t, s, r, c)
  t:ClearAllPoints(); t:SetPoint("TOPLEFT", UM.v.grid, "TOPLEFT", s.x, s.y)
  t.phase = (r * 1.7 + c * 2.3) % 6.28
  t:Show()
end
-- the view crossed a cell or the mine changed: the curios and Wonder cells in view (the chunks and layers the view touches)
function UM.ReskinJournal()
  local v = UM.v
  local m = v and v.m
  if not (m and v.jSpark and v.baseR) then return end
  local cl = m.claim
  local world = cl.world
  local bR, bC = v.baseR, v.baseC
  local ns, nw, ng = 0, 0, 0
  if bR + UM.SR >= 1 then
    -- the curios: one a chunk at most
    for cy = floor(max(0, bR) / CH), floor((bR + UM.SR - 1) / CH) do
      for cx = floor(bC / CH), floor((bC + UM.SC - 1) / CH) do
        local i = MN.ChunkCurio(world, cx, cy)
        if i >= 0 and ns < UM.SPARK_N then
          local r, c = cy * CH + floor(i / CH), cx * CH + i % CH
          local s = slotAt(v, r, c)
          if s and lit(s) and not cl:Dug(r, c) then ns = ns + 1; at(v.jSpark[ns], s, r, c) end
        end
      end
    end
    -- the Wonders of the layers in view, not found yet: a glint on their cells in the rock, their picture in the cells dug
    local found = m.sv.journal and m.sv.journal.wonders or {}
    for L = MN.LayerOfRow(max(1, bR)), MN.LayerOfRow(max(1, bR + UM.SR - 1)) do
      local W = MN.Wonder(world, L)
      if W and not found[W.L] and W.r <= bR + UM.SR - 1 and W.r + W.h - 1 >= bR and W.c <= bC + UM.SC - 1 and W.c + W.w - 1 >= bC then
        local tint = W.f > 0 and select(2, MN.JournalFinish(W.f)) or nil
        for k = 1, W.n do
          local r, c = W.cr[k], W.cc[k]
          local s = slotAt(v, r, c)
          if s then
            if cl:Dug(r, c) then
              if nw < UM.WONDER_N and s.fa and s.fa < 1 then
                nw = nw + 1
                local t = v.jWonder[nw]
                t:SetTexCoord(UM.WonderTC(W.p, W.w, W.h, r - W.r, c - W.c))
                if tint then t:SetVertexColor(tint[1], tint[2], tint[3]) else t:SetVertexColor(1, 1, 1) end
                at(t, s, r, c)
              end
            elseif lit(s) and ng < UM.WONDER_N then
              ng = ng + 1; at(v.jGlint[ng], s, r, c)
            end
          end
        end
      end
    end
  end
  for k = ns + 1, v.nSpark do v.jSpark[k]:Hide() end
  for k = nw + 1, v.nWonder do v.jWonder[k]:Hide() end
  for k = ng + 1, v.nGlint do v.jGlint[k]:Hide() end
  v.nSpark, v.nWonder, v.nGlint = ns, nw, ng
end
local reskin0 = UM.Reskin
function UM.Reskin()
  local n = reskin0()
  UM.ReskinJournal()
  return n
end
-- every frame: the sparkles breathe, the Journal button bumps when a curio lands
function UM.RenderJournal(e)
  local v = UM.v
  local t = v.t or 0
  for k = 1, v.nSpark or 0 do
    local s = v.jSpark[k]
    s:SetAlpha(0.45 + 0.55 * (0.5 + 0.5 * sin(t * 4 + s.phase)))
  end
  for k = 1, v.nGlint or 0 do
    local g = v.jGlint[k]
    g:SetAlpha(0.2 + 0.3 * (0.5 + 0.5 * sin(t * 1.8 + g.phase)))
  end
  if (v.jBump or 0) > 0 and v.jBtn then
    v.jBump = max(0, v.jBump - e)
    local z = 32 * (1 + 0.25 * sin((1 - v.jBump / 0.25) * pi))
    v.jBtn.icon:SetSize(z, z)
  end
end

-- the readout says what lies buried in a lit cell. (v2, step 7 review) It comes first: the status line does not wrap, and
-- a long block readout beside a hint would cut a line at its end off
UM.BURIED = "Something is buried in this rock."
UM.BURIED_DIRT = "Something is buried in this dirt."
UM.BURIED_WONDER = "Part of something big is buried here."
local readout0 = UM.Readout
function UM.Readout(m, r, c, isLit)
  local out = readout0(m, r, c, isLit)
  if isLit and r >= 1 and MN.Diggable(m.claim:Cell(r, c)) and not m.claim:Dug(r, c) then
    local world = m.claim.world
    if MN.CurioAt(world, r, c) then
      out = (m.claim:LayerAt(r, c) == 1 and UM.BURIED_DIRT or UM.BURIED) .. " " .. out
    else
      local W = MN.WonderAt(world, r, c)
      if W and not (m.sv.journal and m.sv.journal.wonders[W.L]) then out = UM.BURIED_WONDER .. " " .. out end
    end
  end
  return out
end

---------------------------------------------------------------- the haul bar: the Journal button, curios flying into it
local buildHaul0 = UM.BuildHaul
function UM.BuildHaul(v)
  buildHaul0(v)
  local U = TCF.UI
  local b = CreateFrame("Button", nil, v.haulBar)
  b:SetSize(36, 36)
  b.icon = b:CreateTexture(nil, "ARTWORK"); b.icon:SetPoint("CENTER"); b.icon:SetSize(32, 32)
  UM.CurioLook(b.icon, EXTRA.journal)
  b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
  b:SetScript("OnClick", function() UM.ToggleJournal(); TCF:PlaySound("click") end)
  b.label = U.Text(v.haulBar, "GameFontHighlightSmall", "Journal", "CENTER"); b.label:SetPoint("TOP", b, "BOTTOM", 0, 1); b.label:SetWidth(56)
  if b.label.SetFont then b.label:SetFont(STANDARD_TEXT_FONT or "Fonts\\FRIZQT__.TTF", 9, "") end
  U.Tip(b, function(tt)
    local sv = v.m and v.m.sv
    tt:AddLine("Claim Journal", 1, 0.82, 0)
    tt:AddLine("Curios, Wonders and Lore pages your cats found in the mine. Every curio you dig up flies in here.", 1, 1, 1, true)
    if sv and sv.journal then
      local n, all = MN.JournalCount(sv)
      tt:AddLine(string.format("Curios: %d of %d", n, all), 0.8, 0.8, 0.8)
    end
  end)
  v.jBtn, v.jBump = b, 0
end
UM.JBTN_X, UM.JBTN_X_COMPACT = 144, 600
local layout0 = UM.LayoutPanel
function UM.LayoutPanel(compact)
  layout0(compact)
  local v = UM.v
  local b = v.jBtn
  if not b then return end
  local fs = v.fs or 1
  local x = compact and UM.JBTN_X_COMPACT or UM.JBTN_X
  b:ClearAllPoints(); b:SetPoint("TOPLEFT", v.haulBar, "TOPLEFT", x, -4)
  -- the trip line shares the space left of it
  if v.tripText then v.tripText:SetWidth(compact and 120 or 80) end
  local hy = v.haulY and v.haulY / fs or UM.HAUL.y
  v.jX, v.jY = (x + 18) * fs, (hy + 22) * fs
end
-- a curio (or a Wonder, or a Lore page) flies from cell (r, c) into the Journal button
function UM.FlyJournal(icon, tint, r, c)
  local v = UM.v
  if not (v.fly and v.jBtn) then return end
  if TCF.db.ui.mineSimpleDrops then UM.JournalLanded(); return end
  local f, oldest
  for _, it in ipairs(v.fly) do
    if not it.on then f = it; break end
    if not oldest or it.age > oldest.age then oldest = it end
  end
  if not f then
    f = oldest
    if f.journal then UM.JournalLanded(f) else UM.Landed(f.key, f.n) end
  end
  local gx, gy = UM.CellXY(r, c)
  f.x0, f.y0 = UM.GridToRoot(gx, gy)
  f.x1, f.y1 = v.jX or 162, v.jY or 452
  f.on, f.age, f.delay, f.key, f.n, f.gem, f.trailT, f.journal = true, 0, 0, nil, 0, true, 0, true
  UM.CurioLook(f.tex, icon, tint)
  f.tex:ClearAllPoints(); f.tex:SetPoint("CENTER", v.flyLayer, "TOPLEFT", f.x0, -f.y0)
  f.tex:SetSize(28, 28)
  f.tex:Show()
end
-- (UI_MinePanel.lua's flights) a curio landed in the Journal
function UM.JournalLanded(f)
  local v = UM.v
  v.jBump = 0.25
  UM.Sound("loot")
  if f then f.journal = nil; f.tex:SetVertexColor(1, 1, 1); f.tex:SetAlpha(1) end
  if v.journalShown then v.journalDirty = true end
end

---------------------------------------------------------------- the miner's events
do
  local ON = UM.ON
  local O_SPARK = { color = { 0.75, 0.95, 1 } }
  local O_GOLD = { color = { 1, 0.85, 0.35 } }
  ON.curio = function(v, m, ev)
    local p, s, n, f = MN.CurioOfKey(ev.a)
    if not p then return end
    local cur = MN.Curio(p, s, n, f)
    local x, y = UM.CellXY(ev.r, ev.c)
    if ev.b then
      UM.Float("An Old Curio: your Journal has this one", ev.r - 0.6, ev.c, GREY)
    else
      UM.Float(cur.name, ev.r - 0.6, ev.c, n == 4 and GOLD or SPARK, n == 4)
      v.P:Emit(x, y, 10, "sparkle", n == 4 and O_GOLD or O_SPARK)
      UM.FlyJournal(cur.icon, cur.tint, ev.r, ev.c)
      v.cat:SetFaceFor("sparkle", 2.5)
      if n == 4 then UM.Sound("ach") end
    end
    v.dirty, v.panelDirty = true, true
  end
  ON.jset = function(v, m, ev)
    local p, f = MN.PageOfKey(ev.a)
    if not p then return end
    local x, y = UM.CellXY(m.r, m.c)
    UM.Float(string.format("%s %s complete", MN.PageTitle(p, f), MN.JOURNAL_SETS[ev.b] or ""), m.r - 1.4, m.c, GOLD, true)
    v.P:Emit(x, y, 1, "ring"); v.P:Emit(x, y, 14, "sparkle", O_GOLD)
    UM.Sound("ach")
  end
  ON.wonder = function(v, m, ev)
    local W = MN.Wonder(m.claim.world, ev.a)
    if not W then return end
    UM.Float("A Wonder: " .. W.name, ev.r - 0.6, ev.c, GOLD, true)
    local x, y = UM.CellXY(ev.r, ev.c)
    v.P:Emit(x, y, 1, "ring"); v.P:Emit(x, y, 18, "sparkle", O_GOLD)
    UM.FlyJournal(EXTRA.wonder0 + W.p - 1, W.f > 0 and select(2, MN.JournalFinish(W.f)) or nil, ev.r, ev.c)
    UM.Sound("ach")
    v.dirty = true
  end
  ON.lore = function(v, m, ev)
    local p, i = tostring(ev.a):match("^(%d+)%.(%d)$")
    local lo = MN.LoreOf(tonumber(p), tonumber(i))
    if lo then UM.Float("Lore page: " .. lo.title, ev.r - 1, ev.c, LAV) end
    UM.FlyJournal(EXTRA.page, nil, ev.r, ev.c)
  end
end

---------------------------------------------------------------- the Journal card (over the playfield)
UM.JOURNAL_TABS = {
  { key = "curios", name = "Curios" }, { key = "wonders", name = "Wonders" }, { key = "pages", name = "Lore pages" },
  { key = "cabinet", name = "Curio Cabinet" }, { key = "log", name = "Claim Log" },
}
UM.J_X, UM.J_W = 128, 504
UM.J_CELL = 58
UM.J_WONDERS, UM.J_PAGES, UM.J_SHELVES, UM.J_LOG = 8, 6, 5, 20
local function curioCell(parent)
  local c = TCF.UI.ItemCell(parent, UM.J_CELL)
  c.pic:Hide()
  c.cur = c:CreateTexture(nil, "ARTWORK"); c.cur:SetSize(UM.J_CELL - 8, UM.J_CELL - 8); c.cur:SetPoint("CENTER")
  c.q = TCF.UI.Text(c.over, "GameFontNormalLarge", "?", "CENTER"); c.q:SetPoint("CENTER", 0, 0)
  c:SetScript("OnEnter", function(s) UM.JournalCellTip(s) end)
  c:SetScript("OnLeave", function() if GameTooltip then GameTooltip:Hide() end end)
  c:Hide()
  return c
end
-- a cell shows a curio (or a Wonder's picture, or a Lore page): found or as a silhouette, its border in its rarity's colour
local RAR = { common = 1, uncommon = 2, rare = 3 }
local function showCell(c, icon, tint, found, rarity)
  local col = TCF.RARITY[RAR[rarity] or 1].color
  if c.SetBackdrop then
    c:SetBackdropColor(0.05, 0.05, 0.08, found and 0.95 or 0.6)
    c:SetBackdropBorderColor(col[1], col[2], col[3], found and 1 or 0.45)
  end
  UM.CurioLook(c.cur, icon, tint, not found)
  setShown(c.q, not found)
  c.check:Hide()
  c.count:SetText("")
  c:Show()
end
function UM.BuildJournal(v)
  local U = TCF.UI
  local f = CreateFrame("Frame", nil, v.field)
  f:SetAllPoints(v.field); MK.Level(f, v.field, 44)
  f:EnableMouse(true)
  if f.EnableMouseWheel then f:EnableMouseWheel(true) end
  f:SetScript("OnMouseWheel", function(_, delta) UM.JournalScroll((tonumber(delta) or 0) > 0 and -1 or 1) end)
  f:Hide()
  local bg = f:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.08, 0.06, 0.045, 0.97)
  local J = { frame = f, tab = "curios", page = {}, tabs = {} }
  J.title = U.Text(f, "GameFontNormalLarge", "Claim Journal", "LEFT"); J.title:SetPoint("TOPLEFT", 12, -9)
  J.sub = U.Text(f, "GameFontHighlightSmall", "", "LEFT"); J.sub:SetPoint("TOPLEFT", 140, -13); J.sub:SetWidth(420)
  if J.sub.SetWordWrap then J.sub:SetWordWrap(false) end
  local close = U.Button(f, "Close", 64, 20, function() UM.CloseJournal(); TCF:PlaySound("click") end)
  close:SetPoint("TOPRIGHT", -8, -8)
  for i, t in ipairs(UM.JOURNAL_TABS) do
    local b = U.Button(f, t.name, 112, 22, function() UM.JournalTab(t.key); TCF:PlaySound("click") end)
    b:SetPoint("TOPLEFT", 8, -36 - (i - 1) * 25)
    b.key = t.key
    J.tabs[i] = b
  end
  J.side = U.Text(f, "GameFontDisableSmall", "", "LEFT"); J.side:SetPoint("TOPLEFT", 10, -36 - #UM.JOURNAL_TABS * 25 - 7); J.side:SetWidth(112)
  -- the head of a tab: < > and its title, and "Collected X / Y" (the Compendium's line)
  J.prev = U.Button(f, "<", 24, 20, function() UM.JournalScroll(-1); TCF:PlaySound("click") end); J.prev:SetPoint("TOPLEFT", UM.J_X, -36)
  J.next = U.Button(f, ">", 24, 20, function() UM.JournalScroll(1); TCF:PlaySound("click") end); J.next:SetPoint("TOPLEFT", UM.J_X + 28, -36)
  J.head = U.Text(f, "GameFontNormal", "", "LEFT"); J.head:SetPoint("TOPLEFT", UM.J_X + 58, -39); J.head:SetWidth(280)
  J.count = U.Text(f, "GameFontHighlight", "", "RIGHT"); J.count:SetPoint("TOPRIGHT", -12, -39); J.count:SetWidth(160)
  for _, fs in ipairs({ J.head, J.count }) do if fs.SetWordWrap then fs:SetWordWrap(false) end end
  -- Curios: three sets of four cells, each piece's name beside them
  J.sets = {}
  for s = 1, 3 do
    local y = -62 - (s - 1) * 104
    local S = { cells = {}, names = {} }
    S.title = U.Text(f, "GameFontNormal", "", "LEFT"); S.title:SetPoint("TOPLEFT", UM.J_X, y); S.title:SetWidth(180)
    S.note = U.Text(f, "GameFontDisableSmall", "", "RIGHT"); S.note:SetPoint("TOPRIGHT", -12, y - 2); S.note:SetWidth(310)
    for _, fs in ipairs({ S.title, S.note }) do if fs.SetWordWrap then fs:SetWordWrap(false) end end
    for n = 1, 4 do
      local c = curioCell(f)
      c:SetPoint("TOPLEFT", UM.J_X + (n - 1) * (UM.J_CELL + 6), y - 17)
      S.cells[n] = c
      local nm = U.Text(f, "GameFontHighlightSmall", "", "LEFT"); nm:SetPoint("TOPLEFT", UM.J_X + 4 * (UM.J_CELL + 6) + 4, y - 19 - (n - 1) * 14)
      nm:SetWidth(UM.J_W - 4 * (UM.J_CELL + 6) - 4)
      if nm.SetWordWrap then nm:SetWordWrap(false) end
      S.names[n] = nm
    end
    J.sets[s] = S
  end
  -- Wonders: two columns of four
  J.wonders = {}
  for k = 1, UM.J_WONDERS do
    local x, y = UM.J_X + ((k - 1) % 2) * 254, -64 - floor((k - 1) / 2) * 80
    local c = curioCell(f); c:SetPoint("TOPLEFT", x, y)
    local nm = U.Text(f, "GameFontNormal", "", "LEFT"); nm:SetPoint("TOPLEFT", x + 64, y - 2); nm:SetWidth(186)
    local ln = U.Text(f, "GameFontHighlightSmall", "", "LEFT"); ln:SetPoint("TOPLEFT", x + 64, y - 18); ln:SetWidth(186)
    if nm.SetWordWrap then nm:SetWordWrap(false) end
    if ln.SetMaxLines then ln:SetMaxLines(4) end
    J.wonders[k] = { cell = c, name = nm, line = ln }
  end
  -- Lore pages: a list
  J.pages = {}
  for k = 1, UM.J_PAGES do
    local y = -64 - (k - 1) * 54
    local c = curioCell(f); c:SetPoint("TOPLEFT", UM.J_X, y); c:SetSize(44, 44); c.cur:SetSize(38, 38)
    local nm = U.Text(f, "GameFontNormal", "", "LEFT"); nm:SetPoint("TOPLEFT", UM.J_X + 52, y); nm:SetWidth(UM.J_W - 52)
    local ln = U.Text(f, "GameFontHighlightSmall", "", "LEFT"); ln:SetPoint("TOPLEFT", UM.J_X + 52, y - 15); ln:SetWidth(UM.J_W - 52)
    if nm.SetWordWrap then nm:SetWordWrap(false) end
    if ln.SetMaxLines then ln:SetMaxLines(3) end
    J.pages[k] = { cell = c, name = nm, line = ln }
  end
  -- the Curio Cabinet: shelves of four
  J.shelves = {}
  for k = 1, UM.J_SHELVES do
    local y = -64 - (k - 1) * 62
    local wood = f:CreateTexture(nil, "ARTWORK"); wood:SetColorTexture(0.42, 0.27, 0.15, 1); wood:SetSize(4 * 46 + 12, 6)
    wood:SetPoint("TOPLEFT", UM.J_X, y - 46); wood:Hide()
    local S = { wood = wood, icons = {} }
    for n = 1, 4 do
      local t = f:CreateTexture(nil, "ARTWORK", nil, 1); t:SetSize(42, 42); t:SetPoint("TOPLEFT", UM.J_X + 6 + (n - 1) * 46, y - 4); t:Hide()
      S.icons[n] = t
    end
    S.name = U.Text(f, "GameFontNormal", "", "LEFT"); S.name:SetPoint("TOPLEFT", UM.J_X + 206, y - 8); S.name:SetWidth(UM.J_W - 206)
    S.line = U.Text(f, "GameFontHighlightSmall", "", "LEFT"); S.line:SetPoint("TOPLEFT", UM.J_X + 206, y - 26); S.line:SetWidth(UM.J_W - 206)
    for _, fs in ipairs({ S.name, S.line }) do if fs.SetWordWrap then fs:SetWordWrap(false) end end
    J.shelves[k] = S
  end
  -- the Claim Log
  J.log = {}
  for k = 1, UM.J_LOG do
    local fs = U.Text(f, "GameFontHighlightSmall", "", "LEFT"); fs:SetPoint("TOPLEFT", UM.J_X, -64 - (k - 1) * 15); fs:SetWidth(UM.J_W)
    if fs.SetWordWrap then fs:SetWordWrap(false) end
    J.log[k] = fs
  end
  J.empty = U.Text(f, "GameFontHighlight", "", "CENTER"); J.empty:SetPoint("TOPLEFT", UM.J_X, -150); J.empty:SetWidth(UM.J_W)
  J.status = U.Text(f, "GameFontNormalSmall", "", "LEFT"); J.status:SetPoint("BOTTOMLEFT", UM.J_X, 6); J.status:SetWidth(UM.J_W)
  if J.status.SetWordWrap then J.status:SetWordWrap(false) end
  v.journal = J
end

function UM.OpenJournal(tab)
  local v = UM.v
  if not (v and v.journal and v.m) then return false end
  UM.Lift()
  if v.mapShown and UM.CloseMap then UM.CloseMap() end
  if v.campShown and UM.CloseCamp then UM.CloseCamp() end
  if v.welcomeShown then UM.HideWelcome() end
  local J = v.journal
  if tab then J.tab = tab end
  -- the first time: the page of the layer the cat is in
  if not J.opened then
    J.opened = true
    local p = v.m.r >= 0 and MN.JournalPlaceOf(v.m.claim:LayerAt(v.m.r, v.m.c)) or 1
    J.page.curios = (p or 1) - 1
  end
  J.frame:Show()
  v.journalShown = true
  v.hintT = 0
  if v.hoverOn then UM.HoverOff() end
  setText(J.status, "")
  UM.RefreshJournal()
  return true
end
function UM.CloseJournal()
  local v = UM.v
  if not (v and v.journal) then return end
  v.journal.frame:Hide()
  v.journalShown = false
end
function UM.ToggleJournal() if UM.v and UM.v.journalShown then UM.CloseJournal() else UM.OpenJournal() end end
function UM.JournalTab(key)
  local J = UM.v.journal
  J.tab = key
  setText(J.status, "")
  UM.RefreshJournal()
end
function UM.JournalScroll(d)
  local J = UM.v.journal
  J.page[J.tab] = max(0, (J.page[J.tab] or 0) + d)
  UM.RefreshJournal()
end

-- the Curios tab's pages: the 14 places, then the finish pages the account can find
local PAGES, FIN = {}, {}
function UM.JournalPages(sv)
  local n = 0
  for p = 1, #MN.JOURNAL_PLACES do n = n + 1; PAGES[n] = tostring(p) end
  local nf = MN.FinishPages(sv, FIN)
  for i = 1, nf do n = n + 1; PAGES[n] = FIN[i] end
  for i = #PAGES, n + 1, -1 do PAGES[i] = nil end
  return n, PAGES
end
-- the Wonders listed: the named layers' nine, then every Deep reached, by layer
local WL, DEEPL = {}, {}
function UM.JournalWonders(sv)
  local n, nd = 0, 0
  for L = 1, MN.NAMED do n = n + 1; WL[n] = L end
  for L, on in pairs(sv.reached) do if on and type(L) == "number" and L > MN.NAMED then nd = nd + 1; DEEPL[nd] = L end end
  for L in pairs(sv.journal.wonders) do if L > MN.NAMED and not sv.reached[L] then nd = nd + 1; DEEPL[nd] = L end end
  for i = #DEEPL, nd + 1, -1 do DEEPL[i] = nil end
  table.sort(DEEPL)
  for i = 1, nd do n = n + 1; WL[n] = DEEPL[i] end
  for i = #WL, n + 1, -1 do WL[i] = nil end
  return n, WL
end

local function hideAll(J)
  for _, S in ipairs(J.sets) do
    S.title:Hide(); S.note:Hide()
    for n = 1, 4 do S.cells[n]:Hide(); S.names[n]:Hide() end
  end
  for _, w in ipairs(J.wonders) do w.cell:Hide(); w.name:Hide(); w.line:Hide() end
  for _, w in ipairs(J.pages) do w.cell:Hide(); w.name:Hide(); w.line:Hide() end
  for _, S in ipairs(J.shelves) do S.wood:Hide(); S.name:Hide(); S.line:Hide(); for n = 1, 4 do S.icons[n]:Hide() end end
  for _, fs in ipairs(J.log) do fs:Hide() end
end
local function paging(J, pages)
  pages = max(1, pages)
  local page = min(J.page[J.tab] or 0, pages - 1)
  J.page[J.tab] = page
  setShown(J.prev, pages > 1); setShown(J.next, pages > 1)
  if pages > 1 then J.prev:SetEnabled(page > 0); J.next:SetEnabled(page < pages - 1) end
  return page
end
UM.J_REWARD = { "a shelf in the Curio Cabinet", "a Curio Stand for your camp", "a pick finish" }
local SHELF = {}
function UM.RefreshJournal()
  local v = UM.v
  local J = v and v.journal
  if not (J and v.journalShown and v.m) then return end
  v.journalDirty = nil
  local sv = v.m.sv
  local Jn = sv.journal
  for _, b in ipairs(J.tabs) do if b.key == J.tab then b:LockHighlight() else b:UnlockHighlight() end end
  local nc, allc = MN.JournalCount(sv)
  local nw, allw = MN.WonderCount(sv)
  local np, allp = MN.LorePageCount(sv)
  setText(J.sub, string.format("Curios %d / %d.  Wonders %d / %d.  Lore pages %d / %d.", nc, allc, nw, allw, np, allp))
  setText(J.side, "Your whole account's. Each find keeps the cat that found it and where.")
  hideAll(J)
  J.empty:Hide()
  local tab = J.tab
  if tab == "curios" then
    local n, list = UM.JournalPages(sv)
    local page = paging(J, n)
    local p, f = MN.PageOfKey(list[page + 1])
    J.cp, J.cf = p, f
    setText(J.head, MN.PageTitle(p, f))
    setText(J.count, string.format("Collected |cffffffff%d / %d|r", MN.CuriosFound(sv, p, f), 12))
    local done = MN.PageDone(sv, p, f)
    for s = 1, 3 do
      local S = J.sets[s]
      local have = MN.SetFound(sv, p, s, f)
      setText(S.title, string.format("%s  %d / 4", MN.JOURNAL_SETS[s], have))
      local pos = done:find(tostring(s), 1, true)
      if pos then setText(S.note, "Full: " .. UM.J_REWARD[pos] .. ".")
      else setText(S.note, string.format("The next full set here gives %s.", UM.J_REWARD[min(3, #done + 1)])) end
      S.title:Show(); S.note:Show()
      for k = 1, 4 do
        local cur = MN.Curio(p, s, k, f)
        local got = Jn.found[cur.key] ~= nil
        local c = S.cells[k]
        c.jkind, c.jkey, c.jcur = "curio", cur.key, cur
        showCell(c, cur.icon, cur.tint, got, cur.rarity)
        local nm = S.names[k]
        if got then setText(nm, cur.name); nm:SetTextColor(1, 1, 1)
        else setText(nm, "Not found yet (" .. cur.rarity .. ")"); nm:SetTextColor(0.55, 0.55, 0.55) end
        nm:Show()
      end
    end
  elseif tab == "wonders" then
    local n, list = UM.JournalWonders(sv)
    local page = paging(J, math.ceil(n / UM.J_WONDERS))
    setText(J.head, "Wonders")
    setText(J.count, string.format("Collected |cffffffff%d / %d|r", nw, allw))
    local world = v.m.claim.world
    for k = 1, UM.J_WONDERS do
      local L = list[page * UM.J_WONDERS + k]
      local w = J.wonders[k]
      local W = L and MN.Wonder(world, L)
      if W then
        local got = Jn.wonders[L]
        local tint = W.f > 0 and select(2, MN.JournalFinish(W.f)) or nil
        w.cell.jkind, w.cell.jkey, w.cell.jW = "wonder", L, W
        showCell(w.cell, EXTRA.wonder0 + W.p - 1, tint, got ~= nil, "rare")
        setText(w.name, got and W.name or "Not found yet")
        if got then setText(w.line, MN.FoundLine(got) or "")
        elseif sv.reached[L] then
          setText(w.line, string.format("Buried in %s around row %s, within %d columns of the mine mouth. Its cells glint gold in your light.",
            MN.LayerInText(L), TCF.Commas(W.r), MN.WONDER_COLS))
        else setText(w.line, string.format("Buried somewhere in %s.", MN.LayerInText(L))) end
        w.cell:Show(); w.name:Show(); w.line:Show()
      end
    end
  elseif tab == "pages" then
    local all = #MN.JOURNAL_PLACES * 3
    local page = paging(J, math.ceil(all / UM.J_PAGES))
    setText(J.head, "Lore pages of the sideways landmarks")
    setText(J.count, string.format("Collected |cffffffff%d / %d|r", np, allp))
    for k = 1, UM.J_PAGES do
      local idx = page * UM.J_PAGES + k
      local w = J.pages[k]
      if idx <= all then
        local p, i = floor((idx - 1) / 3) + 1, (idx - 1) % 3 + 1
        local lo = MN.LoreOf(p, i)
        local got = Jn.pages[p .. "." .. i]
        w.cell.jkind, w.cell.jkey, w.cell.jlore = "page", p .. "." .. i, lo
        showCell(w.cell, EXTRA.page, nil, got ~= nil, "common")
        if got then
          setText(w.name, lo.title)
          setText(w.line, lo.text)
        else
          setText(w.name, "Not found yet")
          setText(w.line, string.format("Its chest stands %s, one of the landmarks every 512 columns out to the sides in %s.", lo.at, MN.PlaceInText(p)))
        end
        w.cell:Show(); w.name:Show(); w.line:Show()
      end
    end
  elseif tab == "cabinet" then
    local n = MN.CabinetShelves(sv, SHELF)
    local page = paging(J, math.ceil(n / UM.J_SHELVES))
    setText(J.head, "Your camp's Curio Cabinet")
    setText(J.count, string.format("Shelves |cffffffff%d|r", n))
    for k = 1, UM.J_SHELVES do
      local pk = SHELF[page * UM.J_SHELVES + k]
      local S = J.shelves[k]
      if pk then
        local p, f = MN.PageOfKey(pk)
        local s = tonumber(Jn.done[pk]:sub(1, 1))
        for i = 1, 4 do
          local cur = MN.Curio(p, s, i, f)
          UM.CurioLook(S.icons[i], cur.icon, cur.tint)
          S.icons[i]:Show()
        end
        setText(S.name, MN.PageTitle(p, f) .. " " .. MN.JOURNAL_SETS[s])
        setText(S.line, string.format("Full sets on this page: %d of 3.", #Jn.done[pk]))
        S.wood:Show(); S.name:Show(); S.line:Show()
      end
    end
    local old = floor(TCF:ProfState().mats.mn_oldcurio or 0)
    if n == 0 then
      setText(J.empty, "The Curio Cabinet stands in your camp once you have a full set of four. Each place's first full set fills a shelf.")
      J.empty:Show()
    end
    setText(J.status, old > 0 and string.format("Old Curios in this cat's Bag: %d. The Mason's Bench makes display cases from them.", old) or "")
  else
    local log = Jn.log
    local nl = #log
    local page = paging(J, math.ceil(nl / UM.J_LOG))
    setText(J.head, "Claim Log")
    setText(J.count, string.format("Day |cffffffff%d|r", MN.ClaimDay(sv)))
    for k = 1, UM.J_LOG do
      local e = log[nl - page * UM.J_LOG - k + 1]
      if e then setText(J.log[k], MN.LogLine(e)); J.log[k]:Show() end
    end
    if nl == 0 then setText(J.empty, "Your finds are written here as you dig."); J.empty:Show() end
  end
end

-- a Journal cell's tooltip: what it is, who found it and where, or the hint
function UM.JournalCellTip(c)
  if not GameTooltip then return end
  local v = UM.v
  local sv = v and v.m and v.m.sv
  if not sv then return end
  GameTooltip:SetOwner(c, "ANCHOR_RIGHT")
  if c.jkind == "curio" then
    local cur = c.jcur
    local got = sv.journal.found[cur.key]
    local col = TCF.RARITY[RAR[cur.rarity]].color
    if got then
      GameTooltip:AddLine(cur.name, col[1], col[2], col[3])
      GameTooltip:AddLine(cur.line, 1, 1, 1, true)
      GameTooltip:AddLine(MN.FoundLine(got) or "", 0.75, 0.75, 0.75, true)
    else
      GameTooltip:AddLine("A " .. cur.rarity .. " " .. MN.JOURNAL_SET_ONE[cur.s]:lower(), col[1], col[2], col[3])
      GameTooltip:AddLine(MN.CurioHint(cur.p, cur.s, cur.n, cur.f), 1, 1, 1, true)
    end
  elseif c.jkind == "wonder" then
    local W = c.jW
    local got = sv.journal.wonders[W.L]
    GameTooltip:AddLine(got and W.name or "A Wonder", 1, 0.82, 0)
    GameTooltip:AddLine(got and W.line or ("One big find, " .. W.w .. " cells wide, buried in " .. MN.LayerInText(W.L) .. ". Dig out every cell of it."), 1, 1, 1, true)
    if got then GameTooltip:AddLine(MN.FoundLine(got) or "", 0.75, 0.75, 0.75, true) end
  elseif c.jkind == "page" then
    local lo = c.jlore
    local got = sv.journal.pages[c.jkey]
    GameTooltip:AddLine(got and lo.title or "A Lore page", 1, 0.82, 0)
    GameTooltip:AddLine(got and lo.text or ("In the chest " .. lo.at .. "."), 1, 1, 1, true)
    if got then GameTooltip:AddLine(MN.FoundLine(got) or "", 0.75, 0.75, 0.75, true) end
  end
  GameTooltip:Show()
end

---------------------------------------------------------------- the camp: the Curio Cabinet, the Journal's decor
UM.CABINET_COL, UM.CABINET_SIZE = -22, 84
local buildSurf0 = UM.BuildCampSurface
function UM.BuildCampSurface(v)
  buildSurf0(v)
  local s = v.campSurf
  local t = v.gridFx:CreateTexture(nil, "ARTWORK", nil, 0); t:SetTexture(ART .. "camp_build"); tc(t, UM.CAMP_TC.cabinet)
  t:SetSize(UM.CABINET_SIZE, UM.CABINET_SIZE); t:Hide()
  s.cabinet = t
  -- a Curio Stand's curio, over its stand in the slot
  s.d2 = {}
  for i = 1, MN.SLOTS_MAX do
    local c = v.gridFx:CreateTexture(nil, "ARTWORK", nil, 3); c:SetSize(UM.CELL * 0.62, UM.CELL * 0.62); c:Hide()
    s.d2[i] = c
  end
end
local SHELF2 = {}
function UM.CabinetShown(sv) return sv.journal ~= nil and MN.CabinetShelves(sv, SHELF2) > 0 end
-- the surface's decor slot i (UI_MineCamp.lua's UM.PlaceCamp): a piece's picture (a Wonder fits the slot's cell, a Curio
-- Stand carries its curio)
function UM.PlaceDecorSlot(s, i, t, d)
  local c = s.d2 and s.d2[i]
  if d and d.journal then
    if t.jfile ~= "decor" then t:SetTexture(ART .. "decor"); t.jfile = "decor" end
    tc(t, UM.DECOR_TC.curio_stand); t:SetVertexColor(1, 1, 1); t:SetAlpha(1)
    t:SetSize(UM.CELL, UM.CELL)
    if c then
      UM.CurioLook(c, d.icon, d.tint)
      c:ClearAllPoints(); c:SetPoint("BOTTOM", t, "BOTTOM", 0, UM.CELL * 0.4)
      c:Show()
    end
    return
  end
  if c then c:Hide() end
  if d and d.wonder then
    if t.jfile ~= "wonders" then t:SetTexture(ART .. "wonders"); t.jfile = "wonders" end
    t:SetTexCoord(UM.WonderTC(d.wonder, d.w, d.h))
    if d.tint then t:SetVertexColor(d.tint[1], d.tint[2], d.tint[3]) else t:SetVertexColor(1, 1, 1) end
    -- (v2, step 7 review) the slots are one column apart: a Wonder fits its own cell, its long side the cell's width
    local big = max(d.w, d.h)
    t:SetSize(UM.CELL * d.w / big, UM.CELL * d.h / big)
  else
    UM.DecorLook(t, d)
    t:SetSize(UM.CELL, UM.CELL)
  end
end
local placeCamp0 = UM.PlaceCamp
function UM.PlaceCamp()
  placeCamp0()
  local v = UM.v
  local s = v and v.campSurf
  if not (s and s.cabinet and v.m) then return end
  local sv = v.m.sv
  local bR, bC = v.baseR, v.baseC
  local x = (UM.CABINET_COL - bC + 0.5) * UM.CELL
  if bR <= MN.SURFACE and UM.CabinetShown(sv) and x > -2 * UM.CELL and x < (UM.SC + 2) * UM.CELL then
    s.cabinet:ClearAllPoints(); s.cabinet:SetPoint("BOTTOM", v.grid, "TOPLEFT", x, -(MN.SURFACE - bR + 1) * UM.CELL + 2)
    s.cabinet:Show()
  else s.cabinet:Hide() end
  -- a slot that holds no Curio Stand any more (or is out of view): its curio goes
  for i = 1, MN.SLOTS_MAX do
    local d = sv.slots[i] and MN.DECOR_BY_KEY[sv.slots[i]]
    if not (d and d.journal and s.d[i]:IsShown()) then s.d2[i]:Hide() end
  end
end
local function onCabinet(r, c)
  local v = UM.v
  return v and v.m and r <= MN.SURFACE and r >= MN.SURFACE - 2 and abs(c - UM.CABINET_COL) <= 1 and UM.CabinetShown(v.m.sv)
end
local campReadout0 = UM.CampReadout
function UM.CampReadout(r, c)
  if onCabinet(r, c) then
    local n = MN.CabinetShelves(UM.v.m.sv, SHELF2)
    return string.format("Your Curio Cabinet: %d %s of curios. Click to see it.", n, n == 1 and "shelf" or "shelves")
  end
  return campReadout0(r, c)
end
local campClick0 = UM.CampClick
function UM.CampClick(r, c, button)
  if onCabinet(r, c) then UM.OpenJournal("cabinet"); return true end
  return campClick0(r, c, button)
end

-- the Decor tab lists the Journal's pieces the camp has after the ones made at stations (Place sets them out)
local deepEntries0 = UM.CampDeepEntries
local JD = {}
function UM.CampDeepEntries(t, sv)
  deepEntries0(t, sv)
  if not t.nFixed.decor then t.nFixed.decor = #t.decor end
  local n = sv.journal and MN.JournalDecorOwned(sv, JD) or 0
  for i = 1, n do
    local e = t.decor[t.nFixed.decor + i] or {}
    e.kind, e.key = "jdecor", JD[i]
    t.decor[t.nFixed.decor + i] = e
  end
  for i = #t.decor, t.nFixed.decor + n + 1, -1 do t.decor[i] = nil end
end

---------------------------------------------------------------- the Pick Ladder's Journal line
local ladderPage0 = UM.BuildLadderPage
function UM.BuildLadderPage(v)
  local L = ladderPage0(v)
  L.jOpen = TCF.UI.Button(L.frame, "Open the Journal", 120, 16, function() UM.OpenJournal(); TCF:PlaySound("click") end)
  L.jOpen:SetPoint("TOPRIGHT", 0, -229)
  L.journalLine:SetWidth(UM.LADDER_W - 128)
  return L
end
function UM.LadderJournal(L, sv, m)
  local n, all = MN.JournalCount(sv)
  setText(L.journal.title, "Claim Journal")
  setText(L.journal.note, string.format("curios %d / %d", n, all))
  local here = m and m.r >= 0 and MN.JournalPlaceOf(m.claim:LayerAt(m.r, m.c)) or nil
  local p, s, f, have = MN.NearestSet(sv, here)
  if p then
    setText(L.journalLine, string.format("Nearest set: %s %s, %d of 4.", f > 0 and MN.PageTitle(p, f) or MN.PlaceShort(p), MN.JOURNAL_SETS[s], have))
  else
    setText(L.journalLine, "Curios lie buried in the rock. Look for a sparkle in your light.")
  end
end

---------------------------------------------------------------- welcome back (proposal 4.3)
function UM.BuildWelcome(v)
  local U = TCF.UI
  local f = CreateFrame("Frame", nil, v.field)
  f:SetSize(440, 164); f:SetPoint("CENTER", v.field, "CENTER", 0, 10); MK.Level(f, v.field, 46)
  f:EnableMouse(true)
  f:Hide()
  local bg = f:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.07, 0.05, 0.04, 0.96)
  local edge = f:CreateTexture(nil, "BORDER"); edge:SetPoint("TOPLEFT", 0, 0); edge:SetPoint("TOPRIGHT", 0, 0); edge:SetHeight(2)
  edge:SetColorTexture(1, 0.82, 0.3, 0.8)
  local W = { frame = f, lines = {} }
  for k = 1, 3 do
    local fs = U.Text(f, k == 1 and "GameFontNormal" or "GameFontHighlight", "", "LEFT")
    -- (final review) each line under the one before: line 1 often takes two lines and ran into line 2
    if k == 1 then fs:SetPoint("TOPLEFT", 14, -14) else fs:SetPoint("TOPLEFT", W.lines[k - 1], "BOTTOMLEFT", 0, -6) end
    fs:SetWidth(412)
    if fs.SetMaxLines then fs:SetMaxLines(2) end
    W.lines[k] = fs
  end
  W.face = U.Button(f, "Back to the face", 140, 22, function() UM.WelcomeButton("face") end)
  W.face:SetPoint("BOTTOMLEFT", 14, 12)
  W.ladder = U.Button(f, "Open the Pick Ladder", 160, 22, function() UM.WelcomeButton("ladder") end)
  W.ladder:SetPoint("LEFT", W.face, "RIGHT", 8, 0)
  W.close = U.Button(f, "Close", 64, 22, function() UM.WelcomeButton("close") end)
  W.close:SetPoint("BOTTOMRIGHT", -14, 12)
  v.welcome = W
end
function UM.ShowWelcome()
  local v = UM.v
  if not (v and v.welcome and v.m) then return false end
  local l1, l2, l3 = MN.WelcomeLines(TCF, v.m.sv, v.m)
  local W = v.welcome
  setText(W.lines[1], l1); setText(W.lines[2], l2 or ""); setText(W.lines[3], l3 or "")
  W.face:SetEnabled(v.m.sv.face ~= nil)
  -- one card at a time
  if v.mapShown and UM.CloseMap then UM.CloseMap() end
  if v.campShown and UM.CloseCamp then UM.CloseCamp() end
  if v.journalShown then UM.CloseJournal() end
  UM.Lift()
  if v.hoverOn then UM.HoverOff() end
  W.frame:Show()
  v.welcomeShown = true
  return true
end
function UM.HideWelcome()
  local v = UM.v
  if not (v and v.welcome) then return end
  v.welcome.frame:Hide()
  v.welcomeShown = false
end
function UM.WelcomeButton(which)
  local v = UM.v
  local W = v and v.welcome
  if not W then return end
  UM.HideWelcome()
  -- (1.9.1) the same fade as the haul bar's Back to the face (UI_MineGilly.lua)
  if which == "face" and v.m then if UM.GoFace then UM.GoFace() else v.m:BackToFace() end
  elseif which == "ladder" and UM.OpenLadder then UM.OpenLadder() end
  TCF:PlaySound("click")
end
local opened0 = UM.OnOpened
function UM.OnOpened(view)
  opened0(view)
  local v = UM.v
  UM.HideWelcome()
  local sv = v.m and v.m.sv
  if sv and sv.journal and MN.WelcomeDue(sv) then UM.ShowWelcome() end
end
local closed0 = UM.OnClosed
function UM.OnClosed(view)
  closed0(view)
  UM.CloseJournal()
end

-- the mine screen takes a cat: the Wonders of the layers around it are placed now (a Wonder is placed once a world, from
-- the rock near the mouth), so walking about later makes no garbage for them
local attach0 = UM.OnAttach
function UM.OnAttach(v, m)
  if attach0 then attach0(v, m) end
  if not m then return end
  local L = m.r >= 0 and m.claim:LayerAt(m.r, m.c) or 1
  for k = max(1, L - 1), L + 2 do MN.Wonder(m.claim.world, k) end
end

---------------------------------------------------------------- built once with the mine screen
local buildPanel0 = UM.BuildPanel
function UM.BuildPanel(v)
  buildPanel0(v)
  UM.BuildJournal(v)
  UM.BuildWelcome(v)
end
-- the camp changed (a curio, a set, a Wonder): the open Journal follows
local campFrame0 = UM.CampFrame
function UM.CampFrame(e)
  local v = UM.v
  local rev = v.campRev
  campFrame0(e)
  if (v.journalDirty or rev ~= v.campRev) and v.journalShown then UM.RefreshJournal() end
end

---------------------------------------------------------------- test mode boosts (TestTools.lua)
if TCF.RegisterTestBoost then
  TCF.RegisterTestBoost("Mine", "minejournalopen", "Mine: open the Claim Journal", function(self)
    UM.Open()
    return UM.OpenJournal()
  end)
  TCF.RegisterTestBoost("Mine", "minewelcomenow", "Mine: show the welcome back card now", function(self)
    UM.Open()
    return UM.ShowWelcome()
  end)
end

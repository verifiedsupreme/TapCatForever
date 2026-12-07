-- TapCatForever: Deepdelve's Cabinet tab on the Hub (1.8.0, milestone M5, design 4.1, 4.3 and 6.4).
--   the crystal shelf: 18 crystals in 3 rows of 6 (Rough to Heavy, Solid to Dark Iron, Obsidian to the
--     Obsidian Egg), each row's cosmetic at its end; a crystal the cat hasn't found is a dim outline
--   the relic shelf: 12 relics in 2 rows of 6, the cosmetics at 4 and 8 relics
--   geodes: graded geodes, the Perfect streak and best streak, Geologist's Ear, the best time a tier
--   the title line: "the Geode Whisperer" for all 18 crystals
-- DeepdelveGeode.lua keeps the numbers; this file only shows them.
--   full window: the two shelves side by side, the geode box under them; compact: all stacked
local ADDON, TCF = ...
local floor, min, max = math.floor, math.min, math.max

TCF.UI = TCF.UI or {}
local UD = TCF.UI.DD or {}
TCF.UI.DD = UD

local function fmt(n) return TCF.Commas(floor((n or 0) + 0.5)) end
local function setText(fs, t) if fs.cache ~= t then fs.cache = t; fs:SetText(t) end end

UD.CAB_TOP = 30
UD.CAB_SLOT, UD.CAB_GAP = 38, 6
UD.CAB_BOX_H, UD.CAB_LINES = 189, 9
UD.CAB_GAPS = 7

local function slotTip(tt, kind, key)
  local DD = TCF.DD
  local st = TCF:DeepdelveState()
  if kind == "crystal" then
    local c = DD.CRYSTAL_BY_KEY[key]
    local T = DD.GEODE_TIERS[c.tier]
    tt:AddLine(c.name, 1, 0.82, 0)
    if st.cab[key] then
      tt:AddLine(c.lore, 1, 1, 1, true)
      tt:AddLine("In your cat's Cabinet.", 0.6, 1, 0.6)
    else
      tt:AddLine(string.format("Not found yet. A Perfect %s has a 1 in 8 chance of holding a crystal of its kind that your cat hasn't found.", T.name), 1, 1, 1, true)
    end
  else
    local rl = DD.RELIC_BY_KEY[key]
    local bio = DD.BIOMES[rl.biome]
    tt:AddLine(rl.name, 1, 0.82, 0)
    if st.relics[key] then
      tt:AddLine(rl.lore, 1, 1, 1, true)
      tt:AddLine("On your cat's Relic shelf.", 0.6, 1, 0.6)
    else
      local where = bio and TCF.DD.BiomeInText(bio) or "the deep"
      tt:AddLine(string.format("Lost somewhere in %s. About one dive in 25, a relic your cat hasn't found glints in the rock of a biome it can reach.", where), 1, 1, 1, true)
      if bio and bio.later then tt:AddLine("That part of the mine opens in a later update.", 0.8, 0.6, 0.4, true) end
    end
  end
end

local function buildSlot(parent, kind, key, icon)
  local U = TCF.UI
  local s = CreateFrame("Frame", nil, parent)
  s:SetSize(UD.CAB_SLOT, UD.CAB_SLOT)
  local back = s:CreateTexture(nil, "BACKGROUND"); back:SetAllPoints(); back:SetColorTexture(0.05, 0.04, 0.03, 0.85)
  local ic = s:CreateTexture(nil, "ARTWORK"); ic:SetPoint("TOPLEFT", 2, -2); ic:SetPoint("BOTTOMRIGHT", -2, 2)
  ic:SetTexture(TCF.Icon(icon)); ic:SetTexCoord(0.08, 0.92, 0.08, 0.92)
  local q = U.Text(s, "GameFontNormalLarge", "?", "CENTER"); q:SetPoint("CENTER", 0, 0); q:SetTextColor(0.6, 0.6, 0.6)
  s.icon, s.q, s.kind, s.key = ic, q, kind, key
  s:EnableMouse(true)
  U.Tip(s, function(tt) slotTip(tt, kind, key) end)
  return s
end

local function rewardTip(tt, r)
  tt:AddLine(r.name, 1, 0.82, 0)
  tt:AddLine(string.format("A cosmetic for your cat's %s, for %s.", r.slot, r.how), 1, 1, 1, true)
  if r.owned then tt:AddLine("Your cat has it.", 0.6, 1, 0.6)
  elseif r.earned and not r.ready then tt:AddLine("Earned. Your cat gets it after its next dive or when you open this Cabinet.", 1, 0.85, 0.3, true)
  elseif r.earned then tt:AddLine("Earned.", 0.6, 1, 0.6)
  else tt:AddLine("Not earned yet.", 0.8, 0.8, 0.8) end
end
-- a reward's status word
function UD.CabRewardWord(r)
  if r.owned then return "Owned", { 0.6, 1, 0.6 } end
  if r.earned and not r.ready then return "Earned, coming soon", { 1, 0.85, 0.3 } end
  if r.earned then return "Earned", { 0.6, 1, 0.6 } end
  return "", { 0.7, 0.7, 0.7 }
end

local function buildReward(parent, key)
  local U = TCF.UI
  local f = CreateFrame("Frame", nil, parent)
  f:SetSize(150, 34)
  f.name = U.Text(f, "GameFontNormalSmall", "", "LEFT"); f.name:SetPoint("TOPLEFT", 0, -2); f.name:SetWidth(150)
  f.state = U.Text(f, "GameFontDisableSmall", "", "LEFT"); f.state:SetPoint("TOPLEFT", 0, -17); f.state:SetWidth(150)
  if f.name.SetWordWrap then f.name:SetWordWrap(false); f.state:SetWordWrap(false) end
  f.key = key
  f:EnableMouse(true)
  U.Tip(f, function(tt)
    for _, r in ipairs(TCF:DeepdelveCabinetRewards()) do if r.key == key then rewardTip(tt, r) end end
  end)
  return f
end

local function buildShelf(page, title)
  local U = TCF.UI
  local box = U.Panel(page, 420, 192, 0.9)
  box.title = U.Text(box, "GameFontNormal", title, "LEFT"); box.title:SetPoint("TOPLEFT", 12, -10)
  box.title:SetTextColor(1, 0.86, 0.45)
  box.count = U.Text(box, "GameFontNormalSmall", "", "RIGHT"); box.count:SetPoint("TOPRIGHT", -12, -12)
  return box
end

local function buildCabinet(v, page)
  local U = TCF.UI
  local DD = TCF.DD
  page.title = U.Text(page, "GameFontNormalLarge", "Cabinet", "LEFT"); page.title:SetPoint("TOPLEFT", page, "TOPLEFT", 4, -6)
  page.title:SetTextColor(1, 0.86, 0.45)
  page.sub = U.Text(page, "GameFontDisableSmall", "The crystals from Perfect geodes and the relics your cat has dug up.", "LEFT")
  page.sub:SetPoint("TOPLEFT", page, "TOPLEFT", 110, -10); page.sub:SetWidth(520)
  if page.sub.SetWordWrap then page.sub:SetWordWrap(false) end
  -- crystals
  local cs = buildShelf(page, "Crystal shelf")
  cs.rows = {}
  for k = 1, #DD.CABINET_ROWS do
    local row = { slots = {} }
    for _, c in ipairs(DD.CabinetRow(k)) do row.slots[#row.slots + 1] = buildSlot(cs, "crystal", c.key, c.icon) end
    row.reward = buildReward(cs, DD.CABINET_ROWS[k].key)
    cs.rows[k] = row
  end
  page.crystals = cs
  -- relics
  local rs = buildShelf(page, "Relic shelf")
  rs.slots = {}
  for _, rl in ipairs(DD.RELICS) do rs.slots[#rs.slots + 1] = buildSlot(rs, "relic", rl.key, rl.icon) end
  rs.rewards = {}
  for i, r in ipairs(DD.RELIC_REWARDS) do rs.rewards[i] = buildReward(rs, r.key) end
  page.relics = rs
  -- geodes
  local gb = U.Panel(page, UD.HUB_W, UD.CAB_BOX_H, 0.9)
  gb.title = U.Text(gb, "GameFontNormal", "Geodes", "LEFT"); gb.title:SetPoint("TOPLEFT", 12, -10)
  gb.title:SetTextColor(1, 0.86, 0.45)
  gb.left, gb.right = {}, {}
  for i = 1, UD.CAB_LINES do
    local function pair()
      local l = U.Text(gb, "GameFontHighlightSmall", "", "LEFT")
      local r = U.Text(gb, "GameFontNormalSmall", "", "RIGHT")
      if l.SetWordWrap then l:SetWordWrap(false); r:SetWordWrap(false) end
      return { l = l, r = r }
    end
    gb.left[i], gb.right[i] = pair(), pair()
  end
  gb:EnableMouse(true)
  U.Tip(gb, function(tt) UD.GeodeBoxTip(tt) end)
  page.geodes = gb
  page.whisper = U.Text(page, "GameFontNormal", "", "CENTER")
end

function UD.GeodeBoxTip(tt)
  local N = TCF.DD.N
  tt:AddLine("Geode Seams", 1, 0.82, 0)
  tt:AddLine("Geodes are round speckled stones in the rock, about one in every 70 blocks (Mining cats find half as many again). Break one and the dive waits while you crack it.", 1, 1, 1, true)
  tt:AddLine("Hover to listen for the seams, then strike along them. A miss adds Stress, and too much shatters the geode.", 0.8, 0.8, 0.8, true)
  tt:AddLine(string.format("Perfect: no Stress and open in under %d s, a little longer for a geode with many seams. The geode shows its own time under the lantern bar. Clean: 1 Stress at most. Rough: more. For the grade, a crack the stone shows you after a wait counts like a miss. Shattered: out of Stress or lantern.", N.GEO_PERFECT_T), 0.8, 0.8, 0.8, true)
  tt:AddLine(string.format("Your account's first Perfect geode of the day earns %d TapCoins.", N.COIN_PERFECT), 1, 0.85, 0.3, true)
end

-- the geode box's two columns: { left, right } pairs
function UD.CabinetLines()
  local DD = TCF.DD
  local st = TCF:DeepdelveState()
  local g, geo = st.stats.geodes, st.geo
  local L, R = {}, {}
  local total = 0
  for i = 1, 4 do total = total + (g[i] or 0) end
  L[#L + 1] = { "Geodes opened", fmt(total) }
  for i, gr in ipairs(DD.GEODE_GRADES) do L[#L + 1] = { gr.name, fmt(g[i] or 0) } end
  L[#L + 1] = { "Perfect streak", fmt(geo.streak) }
  L[#L + 1] = { "Best Perfect streak", fmt(geo.bestStreak) }
  local ear = st.up.ear or 0
  L[#L + 1] = { "Geologist's Ear", ear > 0 and ("level " .. ear) or "not yet" }
  for _, T in ipairs(DD.GEODE_TIERS) do
    local b = geo.best[T.key]
    R[#R + 1] = { T.name, b and string.format("best %.1f s", b) or "not opened yet" }
  end
  return L, R
end

function UD.RefreshCabinet()
  local v = UD.v
  local page = v and v.hubPages and v.hubPages.cabinet
  if not (page and page.crystals) then return end
  local DD = TCF.DD
  local st = TCF:DeepdelveState()
  local cab = TCF:DeepdelveCabinet()
  local rewards, late = {}, false
  for _, r in ipairs(TCF:DeepdelveCabinetRewards()) do rewards[r.key] = r; late = late or (r.earned and r.ready and not r.owned) end
  -- a cosmetic earned before its item came to the game is given the first time the Cabinet is looked at
  if late then
    TCF:DeepdelveCabinetGrant()
    for _, r in ipairs(TCF:DeepdelveCabinetRewards()) do rewards[r.key] = r end
  end
  local function paint(s, got)
    if s.got == got then return end
    s.got = got
    if s.icon.SetDesaturated then s.icon:SetDesaturated(not got) end
    s.icon:SetAlpha(got and 1 or 0.25)
    s.q:SetShown(not got)
  end
  local function reward(f)
    local r = rewards[f.key]
    if not r then return end
    setText(f.name, r.name)
    local word, col = UD.CabRewardWord(r)
    setText(f.state, word ~= "" and word or ("For " .. r.how))
    f.state:SetTextColor(col[1], col[2], col[3])
  end
  setText(page.crystals.count, string.format("%d of %d", cab.crystals, cab.crystalsAll))
  for _, row in ipairs(page.crystals.rows) do
    for _, s in ipairs(row.slots) do paint(s, st.cab[s.key] == true) end
    reward(row.reward)
  end
  setText(page.relics.count, string.format("%d of %d", cab.relics, cab.relicsAll))
  for _, s in ipairs(page.relics.slots) do paint(s, st.relics[s.key] == true) end
  for _, f in ipairs(page.relics.rewards) do reward(f) end
  local L, R = UD.CabinetLines()
  local gb = page.geodes
  for i = 1, UD.CAB_LINES do
    local a, b = L[i], R[i]
    setText(gb.left[i].l, a and a[1] or ""); setText(gb.left[i].r, a and a[2] or "")
    setText(gb.right[i].l, b and b[1] or ""); setText(gb.right[i].r, b and b[2] or "")
  end
  if cab.crystals >= cab.crystalsAll then
    setText(page.whisper, string.format("Your cat is %s.", DD.GEODE_TITLE))
    page.whisper:SetTextColor(1, 0.85, 0.3)
  else
    setText(page.whisper, string.format("All %d crystals earn the title \"%s\".", cab.crystalsAll, DD.GEODE_TITLE))
    page.whisper:SetTextColor(0.7, 0.7, 0.7)
  end
end

local function layoutCabinet(v, page, compact, colW)
  local gap = UD.CAB_GAPS
  local S, G = UD.CAB_SLOT, UD.CAB_GAP
  local shelfW = compact and colW or floor((UD.HUB_W - gap) / 2)
  page.sub:SetShown(not compact)
  -- the crystal shelf: 3 rows of 6, the row's cosmetic on the right (under the row when compact)
  local cs = page.crystals
  local rowsW = 6 * S + 5 * G
  local rewardRight = shelfW - 24 - rowsW >= 120
  local rowH = rewardRight and (S + 14) or (S + 40)
  local csH = 36 + #cs.rows * rowH
  for k, row in ipairs(cs.rows) do
    local y = -(34 + (k - 1) * rowH)
    for i, s in ipairs(row.slots) do s:ClearAllPoints(); s:SetPoint("TOPLEFT", cs, "TOPLEFT", 12 + (i - 1) * (S + G), y) end
    local w = rewardRight and (shelfW - 24 - rowsW - 10) or (shelfW - 24)
    row.reward:SetSize(w, 34); row.reward.name:SetWidth(w); row.reward.state:SetWidth(w)
    row.reward:ClearAllPoints()
    if rewardRight then row.reward:SetPoint("TOPLEFT", cs, "TOPLEFT", 12 + rowsW + 10, y - 2)
    else row.reward:SetPoint("TOPLEFT", cs, "TOPLEFT", 12, y - S - 2) end
  end
  -- the relic shelf: 2 rows of 6, the cosmetics under them
  local rs = page.relics
  for i, s in ipairs(rs.slots) do
    local col, row = (i - 1) % 6, floor((i - 1) / 6)
    s:ClearAllPoints(); s:SetPoint("TOPLEFT", rs, "TOPLEFT", 12 + col * (S + G), -(34 + row * (S + G)))
  end
  local ry = 34 + 2 * (S + G) + 6
  local rw = floor((shelfW - 24 - 10) / 2)
  for i, f in ipairs(rs.rewards) do
    f:SetSize(rw, 34); f.name:SetWidth(rw); f.state:SetWidth(rw)
    f:ClearAllPoints(); f:SetPoint("TOPLEFT", rs, "TOPLEFT", 12 + (i - 1) * (rw + 10), -ry)
  end
  local rsH = ry + 40
  if not compact then csH = max(csH, rsH); rsH = csH end
  cs:SetSize(shelfW, csH); rs:SetSize(shelfW, rsH)
  page.csH, page.rsH = csH, rsH
  cs:ClearAllPoints(); cs:SetPoint("TOPLEFT", page, "TOPLEFT", 0, -UD.CAB_TOP)
  rs:ClearAllPoints()
  local y
  if compact then
    rs:SetPoint("TOPLEFT", page, "TOPLEFT", 0, -(UD.CAB_TOP + csH + gap))
    y = UD.CAB_TOP + csH + gap + rsH + gap
  else
    rs:SetPoint("TOPLEFT", page, "TOPLEFT", shelfW + gap, -UD.CAB_TOP)
    y = UD.CAB_TOP + csH + gap
  end
  -- the geode box: two columns side by side (one under the other when compact)
  local gb = page.geodes
  local bw = compact and colW or UD.HUB_W
  local colsW = compact and (bw - 24) or floor((bw - 24 - 20) / 2)
  local lineH = 17
  for i = 1, UD.CAB_LINES do
    local yy = -(32 + (i - 1) * lineH)
    for side, list in ipairs({ gb.left, gb.right }) do
      local p = list[i]
      local x0 = 12
      local y0 = yy
      if side == 2 then
        if compact then y0 = yy - UD.CAB_LINES * lineH - 8 else x0 = 12 + colsW + 20 end
      end
      p.l:ClearAllPoints(); p.l:SetPoint("TOPLEFT", gb, "TOPLEFT", x0, y0); p.l:SetWidth(floor(colsW * 0.55))
      p.r:ClearAllPoints(); p.r:SetPoint("TOPRIGHT", gb, "TOPLEFT", x0 + colsW, y0); p.r:SetWidth(floor(colsW * 0.45))
    end
  end
  local gh = compact and (36 + 2 * UD.CAB_LINES * lineH + 8) or (36 + UD.CAB_LINES * lineH)
  page.gbH = gh
  gb:SetSize(bw, gh)
  gb:ClearAllPoints(); gb:SetPoint("TOPLEFT", page, "TOPLEFT", 0, -y)
  y = y + gh + gap
  page.whisper:ClearAllPoints(); page.whisper:SetPoint("TOP", page, "TOPLEFT", bw / 2, -(y + 2)); page.whisper:SetWidth(bw - 20)
  y = y + 22
  if compact then return y end
  return max(UD.HUB_H, y)
end

UD.AddHubTab({ key = "cabinet", name = "Cabinet", order = 40,
  tip = "Your cat's crystals from Perfect geodes, the relics it has dug up, and its geode records.",
  build = buildCabinet, refresh = function() UD.RefreshCabinet() end, layout = layoutCabinet })

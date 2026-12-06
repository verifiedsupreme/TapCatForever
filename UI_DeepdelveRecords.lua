-- TapCatForever: Deepdelve's Records tab on the Hub (1.8.0, milestone M4, design 5.3, 5.8 and 6).
--   the biome cards: one a biome, top to bottom. A biome this cat has reached shows its back wall, its
--     depth, the day this cat first got there and its lore in the tooltip; one it hasn't is a dark card
--   your records: the deepest dive ever and this run's, the best rate, the fastest dive from the
--     surface to Uldaman (the speed-run line), the Mine Lift stops
--   stats: dives, blocks dug, ore brought home, kobolds bonked, knockouts, time underground, geodes by
--     grade (M5) and the best Perfect streak
--   today: what is left of the day's limits (Trade Gold, ore into the Bag, rare finds and pity,
--     TapCoins) and when they reset
-- Deepdelve.lua and DeepdelveRewards.lua keep the numbers; this file only shows them.
-- In a dive, the side panel's depth gauge shows the bands this cat has reached in colour and the rest
-- dimmed; a band colours in (a short fade) when the cat first gets there.
--   full window: 2 rows of 5 cards, then 3 boxes side by side; compact: 2 cards a row, boxes stacked
local ADDON, TCF = ...
local floor, min, max = math.floor, math.min, math.max

TCF.UI = TCF.UI or {}
local UD = TCF.UI.DD or {}
TCF.UI.DD = UD

local function fmt(n) return TCF.Commas(floor((n or 0) + 0.5)) end
local function setText(fs, t) if fs.cache ~= t then fs.cache = t; fs:SetText(t) end end

UD.REC_TOP = 30                                   -- under the title row
UD.REC_CARD_W, UD.REC_CARD_H, UD.REC_GAP = 168, 92, 7
UD.REC_BOX_H, UD.REC_LINES, UD.REC_LINE_H = 196, 8, 20
UD.REC_BOXES = { "records", "stats", "today" }
UD.REC_BOX_NAME = { records = "Your records", stats = "Stats", today = "Today" }

-- a realm day number (TCF.PG.Day, a UTC day) as a date; date's UTC prefix keeps it in UTC, so players
-- west of UTC don't see the day before
local UTC_FORMAT = "!"
function UD.DayText(day)
  day = tonumber(day)
  if not day then return "" end
  local ok, s = pcall(date, UTC_FORMAT .. "%d %b %Y", day * 86400)
  if ok and type(s) == "string" and s ~= "" then return (s:gsub("^0", "")) end
  return "day " .. day
end

-- "1 h 05 min" of time underground
local function clock(secs) return TCF.PG.Clock(secs) end
-- "2:14" for the speed-run line
function UD.RunTime(secs)
  local t = floor((tonumber(secs) or 0) + 0.5)
  return string.format("%d:%02d", floor(t / 60), t % 60)
end

-- the lines of each box: { left, right } pairs
function UD.RecordLines(box)
  local DD, PG = TCF.DD, TCF.PG
  local st = TCF:DeepdelveState()
  local out = {}
  local function add(l, r) out[#out + 1] = { l, r } end
  if box == "records" then
    local bRec = DD.BIOMES[DD.BiomeIndex(st.rec)]
    add("Deepest ever", string.format("%d yd", st.rec))
    add("", bRec and bRec.name or "")
    add("This run's record", string.format("%d yd", st.runRec))
    add("Best rate", st.bestRate > 0 and (fmt(st.bestRate) .. " a min") or "none yet")
    add("Surface to Uldaman", (tonumber(st.uldBest) or 0) > 0 and UD.RunTime(st.uldBest) or "not yet")
    local n, all = UD.LiftCount()
    add("Mine Lift stops", string.format("%d of %d", n, all))
    add("Glimmer earned", fmt(st.lifeGlim))
    -- (M7) Deep Strata
    add("Stratum", st.strata.n > 0 and string.format("%s, %d %s", DD.Roman and DD.Roman(st.strata.n) or tostring(st.strata.n),
      st.strata.stones, st.strata.stones == 1 and "Stone" or "Stones") or "the first")
  elseif box == "stats" then
    local s = st.stats
    add("Dives", fmt(s.dives))
    add("Blocks dug", fmt(s.blocks))
    add("Ore brought home", fmt(s.ore))
    add("Kobolds bonked", fmt(s.kobolds))
    add("Knockouts", fmt(s.ko))
    add("Time underground", clock(s.secs))
    -- (M5) geodes by grade, best first, and the best Perfect streak
    local gd = type(s.geodes) == "table" and s.geodes or {}
    local n = {}
    for i = 1, #DD.GEODE_GRADES do n[i] = fmt(tonumber(gd[i]) or 0) end
    add("Geodes by grade", table.concat(n, " / "))
    add("Best Perfect streak", fmt(type(st.geo) == "table" and tonumber(st.geo.bestStreak) or 0))
  else
    local t = TCF:DeepdelveToday()
    local pay = DD.GAME.pay
    local paid, most = PG.CapSeconds(0, t.goldUsed, pay), PG.CapSeconds(0, pay.hard, pay)
    add("Trade Gold paid", string.format("%s of %s", clock(paid), clock(most)))
    add("Ore into the Bag", string.format("%s of %s", fmt(min(t.ore, t.oreCap)), fmt(t.oreCap)))
    add("Rare finds left", tostring(t.rareLeft))
    add("Rare node sure in", t.rareLeft > 0 and string.format("%d %s", max(1, t.pityAt - t.pity), (t.pityAt - t.pity) == 1 and "dive" or "dives") or "tomorrow")
    add("TapCoins left", string.format("%d of %d", t.coinsLeft, t.coinsCap))
    add("First dive bonus", t.firstBank and "taken" or "waiting")
    if TCF:DeepdelvePassive("hook") then add("Hooked fish", string.format("%d of %d", min(t.fish, t.fishCap), t.fishCap)) end
    add("New day in", clock(t.resetIn))
  end
  return out
end

---------------------------------------------------------------- the tab
local function buildCard(page, b)
  local U = TCF.UI
  local DD = TCF.DD
  local bio = DD.BIOMES[b]
  local card = CreateFrame("Frame", nil, page)
  card:SetSize(UD.REC_CARD_W, UD.REC_CARD_H)
  local bg = card:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints()
  if b <= 6 then
    bg:SetTexture(UD.ART .. "wall_" .. b)
    bg:SetTexCoord(0, 0.66, 0.2, 0.56)
  else
    bg:SetColorTexture(bio.color[1] * 0.6, bio.color[2] * 0.6, bio.color[3] * 0.6, 1)
  end
  local shade = card:CreateTexture(nil, "BORDER"); shade:SetAllPoints(); shade:SetColorTexture(0, 0, 0, 0.45)
  local band = card:CreateTexture(nil, "ARTWORK"); band:SetPoint("TOPLEFT"); band:SetPoint("TOPRIGHT"); band:SetHeight(4)
  band:SetColorTexture(bio.color[1], bio.color[2], bio.color[3], 1)
  local edge = card:CreateTexture(nil, "ARTWORK", nil, 1); edge:SetPoint("BOTTOMLEFT"); edge:SetPoint("BOTTOMRIGHT"); edge:SetHeight(2)
  edge:SetColorTexture(1, 0.82, 0.3, 0.9)
  local name = U.Text(card, "GameFontNormal", bio.name, "LEFT"); name:SetPoint("TOPLEFT", 7, -10); name:SetWidth(UD.REC_CARD_W - 14)
  if name.SetWordWrap then name:SetWordWrap(false) end
  local depth = U.Text(card, "GameFontHighlightSmall", string.format("%d to %d yd", bio.top, bio.bottom), "LEFT")
  depth:SetPoint("TOPLEFT", 7, -28); depth:SetWidth(UD.REC_CARD_W - 14)
  local place = U.Text(card, "GameFontDisableSmall", bio.place or "", "LEFT"); place:SetPoint("TOPLEFT", 7, -43)
  place:SetWidth(UD.REC_CARD_W - 14)
  if place.SetWordWrap then place:SetWordWrap(false) end
  local first = U.Text(card, "GameFontNormalSmall", "", "LEFT"); first:SetPoint("BOTTOMLEFT", 7, 9); first:SetWidth(UD.REC_CARD_W - 14)
  local star = UD.HudTex(card, "record", 18, "OVERLAY"); star:SetPoint("TOPRIGHT", -5, -8)
  card.bg, card.shade, card.edge, card.name, card.depth, card.place, card.first, card.star, card.b =
    bg, shade, edge, name, depth, place, first, star, b
  card:EnableMouse(true)
  U.Tip(card, function(tt) UD.BiomeCardTip(tt, b) end)
  return card
end

local function buildBox(page, key)
  local U = TCF.UI
  local box = U.Panel(page, 286, UD.REC_BOX_H, 0.9)
  local title = U.Text(box, "GameFontNormal", UD.REC_BOX_NAME[key], "LEFT"); title:SetPoint("TOPLEFT", 12, -10)
  title:SetTextColor(1, 0.86, 0.45)
  box.title, box.key, box.rows = title, key, {}
  for i = 1, UD.REC_LINES do
    local y = -32 - (i - 1) * UD.REC_LINE_H
    local l = U.Text(box, "GameFontHighlightSmall", "", "LEFT"); l:SetPoint("TOPLEFT", 12, y); l:SetWidth(150)
    local r = U.Text(box, "GameFontNormalSmall", "", "RIGHT"); r:SetPoint("TOPRIGHT", box, "TOPRIGHT", -12, y)
    r:SetWidth(150)
    if l.SetWordWrap then l:SetWordWrap(false) end
    if r.SetWordWrap then r:SetWordWrap(false) end
    box.rows[i] = { l = l, r = r }
  end
  box:EnableMouse(true)
  U.Tip(box, function(tt) UD.RecordBoxTip(tt, key) end)
  return box
end

local function buildRecords(v, page)
  local U = TCF.UI
  page.title = U.Text(page, "GameFontNormalLarge", "Records", "LEFT"); page.title:SetPoint("TOPLEFT", page, "TOPLEFT", 4, -6)
  page.title:SetTextColor(1, 0.86, 0.45)
  page.sub = U.Text(page, "GameFontDisableSmall", "Every biome your cat has reached, and how far it has come.", "LEFT")
  page.sub:SetPoint("TOPLEFT", page, "TOPLEFT", 110, -10); page.sub:SetWidth(420)
  if page.sub.SetWordWrap then page.sub:SetWordWrap(false) end
  page.cards = {}
  for b = 1, #TCF.DD.BIOMES do page.cards[b] = buildCard(page, b) end
  page.boxes = {}
  for i, key in ipairs(UD.REC_BOXES) do page.boxes[i] = buildBox(page, key) end
end

function UD.RefreshRecords()
  local v = UD.v
  local page = v and v.hubPages and v.hubPages.records
  if not (page and page.cards) then return end
  local st = TCF:DeepdelveState()
  local a = TCF:DeepdelveAccount()
  for b, card in ipairs(page.cards) do
    local day = st.firsts[b]
    local got = day ~= nil
    if card.got ~= got then
      card.got = got
      if card.bg.SetDesaturated then card.bg:SetDesaturated(not got) end
      card.shade:SetColorTexture(0, 0, 0, got and 0.4 or 0.78)
      card.edge:SetShown(got)
      if got then card.name:SetTextColor(1, 0.86, 0.45) else card.name:SetTextColor(0.55, 0.55, 0.55) end
    end
    card.star:SetShown(got and TCF.DD.BiomeIndex(st.rec) == b)
    if got then setText(card.first, "First reached " .. UD.DayText(day))
    elseif a.biomeFirst[b] then setText(card.first, "Another of your cats got here")
    else setText(card.first, "Not reached yet") end
    if got then card.first:SetTextColor(0.6, 1, 0.6) else card.first:SetTextColor(0.6, 0.6, 0.6) end
  end
  for _, box in ipairs(page.boxes) do
    local lines = UD.RecordLines(box.key)
    for i, row in ipairs(box.rows) do
      local e = lines[i]
      setText(row.l, e and e[1] or ""); setText(row.r, e and e[2] or "")
    end
  end
end

function UD.BiomeCardTip(tt, b)
  local DD = TCF.DD
  local bio = DD.BIOMES[b]
  local st = TCF:DeepdelveState()
  local a = TCF:DeepdelveAccount()
  tt:AddLine(bio.name, 1, 0.82, 0)
  tt:AddLine(string.format("%s, %d to %d yd.", bio.place or "", bio.top, bio.bottom), 0.8, 0.8, 0.8, true)
  tt:AddLine(bio.lore or "", 1, 1, 1, true)
  if st.firsts[b] then
    tt:AddLine("Your cat first got here on " .. UD.DayText(st.firsts[b]) .. ".", 0.6, 1, 0.6, true)
  else
    tt:AddLine("Dig down to it, or take the Mine Lift once you can, to put it in your records.", 1, 0.6, 0.35, true)
  end
  if bio.later then
    tt:AddLine("The Thorium Brotherhood is still shoring up these halls: no ore, lift stop or first-reach TapCoins here yet.", 0.8, 0.6, 0.4, true)
  end
  local coins = DD.BiomeCoins and DD.BiomeCoins(b)
  if coins then
    if a.biomeFirst[b] then tt:AddLine(string.format("The %d TapCoins for the first cat on your account to get here are paid.", coins), 0.7, 0.7, 0.7, true)
    else tt:AddLine(string.format("The first cat on your account to get here earns %d TapCoins, once.", coins), 1, 0.85, 0.3, true) end
  end
end

function UD.RecordBoxTip(tt, key)
  local DD = TCF.DD
  local N = DD.N
  tt:AddLine(UD.REC_BOX_NAME[key], 1, 0.82, 0)
  if key == "records" then
    tt:AddLine("Your deepest dive ever never resets. This run's record opens the upgrades and the Mine Lift stops, and Deep Strata will start it again.", 1, 1, 1, true)
    tt:AddLine(string.format("Every dive that beats your deepest ever earns %d TapCoins, up to %d such dives a day on your account.", N.COIN_RECORD, N.COIN_RECORDS), 0.8, 0.8, 0.8, true)
    tt:AddLine("Best rate: the average Glimmer a minute of your 3 best dives of 90 seconds or more this run.", 0.8, 0.8, 0.8, true)
    tt:AddLine("Surface to Uldaman: your fastest dive from the Elwynn grass down to the Uldaman Excavation, timed from when your cat sets off. Dives that start from a lift stop don't count.", 0.8, 0.8, 0.8, true)
  elseif key == "stats" then
    tt:AddLine("Everything this cat has done in Deepdelve.", 1, 1, 1, true)
    tt:AddLine("Geodes by grade counts them Perfect / Clean / Rough / Shattered. A Perfect streak is Perfect geodes in a row, and any other grade starts it again.", 0.8, 0.8, 0.8, true)
  else
    tt:AddLine("A dive pays Trade Gold in seconds of your cat's own income: 20 seconds, more for depth and ore, and more for Silver, Gold and Truesilver.", 1, 1, 1, true)
    tt:AddLine(string.format("The depth part is paid in full when your cat digs %d rows or more below where it started, in a dive of %d seconds or more. Less is paid for less.", N.GOLD_DIG_ROWS, N.GOLD_FULL_SECS), 0.8, 0.8, 0.8, true)
    tt:AddLine("Each day the first 2 hours of income are paid in full, the next hour at a quarter, and then nothing until tomorrow.", 0.8, 0.8, 0.8, true)
    tt:AddLine(string.format("Up to %d ore blocks a day reach the Bag. Past that, ore is smelted into Glimmer at half its value.", N.ORE_DAY), 0.8, 0.8, 0.8, true)
    tt:AddLine("2 rare finds a day. Each dive of 30 seconds or more that digs down into the Flooded Deadmines or deeper without one makes the next rare node more certain.", 0.8, 0.8, 0.8, true)
    tt:AddLine(string.format("TapCoins: %d for the first dive of the day, within %d a day for your whole account.", N.COIN_FIRST, (DD.GAME.coins or {}).day or 0), 0.8, 0.8, 0.8, true)
  end
end

local function layoutRecords(v, page, compact, colW)
  local gap = UD.REC_GAP
  local cols = compact and 2 or 5
  local W = compact and floor((colW - gap) / 2) or UD.REC_CARD_W
  local H = UD.REC_CARD_H
  page.sub:SetShown(not compact)
  for i, card in ipairs(page.cards) do
    local col, row = (i - 1) % cols, floor((i - 1) / cols)
    card:SetSize(W, H)
    for _, fs in ipairs({ card.name, card.depth, card.place, card.first }) do fs:SetWidth(W - 14) end
    card:ClearAllPoints()
    card:SetPoint("TOPLEFT", page, "TOPLEFT", col * (W + gap), -(UD.REC_TOP + row * (H + gap)))
  end
  local rows = floor((#page.cards + cols - 1) / cols)
  local y = UD.REC_TOP + rows * (H + gap)
  local bw = compact and colW or floor((UD.HUB_W - 2 * gap) / 3)
  for i, box in ipairs(page.boxes) do
    box:SetSize(bw, UD.REC_BOX_H)
    box:ClearAllPoints()
    if compact then
      box:SetPoint("TOPLEFT", page, "TOPLEFT", 0, -(y + (i - 1) * (UD.REC_BOX_H + gap)))
    else
      box:SetPoint("TOPLEFT", page, "TOPLEFT", (i - 1) * (bw + gap), -y)
    end
    for _, row in ipairs(box.rows) do row.l:SetWidth(floor(bw / 2) - 6); row.r:SetWidth(floor(bw / 2) - 18) end
  end
  if compact then return y + #page.boxes * (UD.REC_BOX_H + gap) end
  return max(UD.HUB_H, y + UD.REC_BOX_H)
end

UD.AddHubTab({ key = "records", name = "Records", order = 90,
  tip = "Your cat's depth records, the biomes it has reached, its stats and what is left of today's rewards.",
  build = buildRecords, refresh = function() UD.RefreshRecords() end, layout = layoutRecords })

---------------------------------------------------------------- the depth gauge in a dive (design 5.3)
-- one veil a biome over the side panel's gauge, shown while the cat hasn't reached that band
UD.GAUGE_Y, UD.GAUGE_H, UD.GAUGE_FADE = 24, 392, 0.8
local function bandReached(st, d, b)
  if st.firsts[b] then return true end
  local bio = TCF.DD.BIOMES[b]
  return d ~= nil and bio ~= nil and (d.deep or 0) >= bio.top
end

function UD.BuildGaugeBands(v)
  local p = v and v.panel
  if not p or p.bands then return end
  local DD = TCF.DD
  p.bands = {}
  for b, bio in ipairs(DD.BIOMES) do
    local y0 = UD.GAUGE_Y + UD.GAUGE_H * (bio.top / DD.ROWS)
    local y1 = UD.GAUGE_Y + UD.GAUGE_H * ((bio.bottom + 1) / DD.ROWS)
    local t = p:CreateTexture(nil, "ARTWORK", nil, 2)
    t:SetColorTexture(0.06, 0.05, 0.05, 0.78)
    t:SetPoint("TOPLEFT", p, "TOPLEFT", 22, -y0)
    t:SetSize(14, max(1, y1 - y0))
    t.reached = nil
    p.bands[b] = t
  end
end

-- which bands show in colour (on a new dive at once; a band reached in the dive fades in)
function UD.RefreshGaugeBands(v, d)
  local p = v and v.panel
  if not (p and p.bands) then return end
  local st = TCF:DeepdelveState()
  local fresh = v.bandDive ~= d
  v.bandDive = d
  for b, t in ipairs(p.bands) do
    local got = bandReached(st, d, b)
    if t.reached ~= got then
      local fade = got and not fresh and t.reached == false
      t.reached = got
      if fade then t.fadeT = UD.GAUGE_FADE; t:SetAlpha(1); t:Show()
      else t.fadeT = nil; t:SetAlpha(1); t:SetShown(not got) end
    end
  end
end

function UD.RenderGaugeBands(e)
  local v = UD.v
  local p = v and v.panel
  if not (p and p.bands) then return end
  for _, t in ipairs(p.bands) do
    if t.fadeT then
      t.fadeT = t.fadeT - (e or 0)
      if t.fadeT <= 0 then t.fadeT = nil; t:Hide()
      else t:SetAlpha(t.fadeT / UD.GAUGE_FADE) end
    end
  end
end

local buildPanelG = UD.BuildPanel
function UD.BuildPanel(v)
  local p = buildPanelG(v)
  UD.BuildGaugeBands(v)
  return p
end
local refreshSideG = UD.RefreshSide
function UD.RefreshSide(v, d, info, t, bounce)
  refreshSideG(v, d, info, t, bounce)
  UD.RefreshGaugeBands(v, d)
end
local renderWorldG = UD.RenderWorld
function UD.RenderWorld(d, e, base)
  if renderWorldG then renderWorldG(d, e, base) end
  UD.RenderGaugeBands(e)
end

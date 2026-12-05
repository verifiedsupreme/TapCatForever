-- TapCatForever: Deepdelve's Deep Strata tab on the Hub (1.8.0, milestone M7, design 5.7 and 5.10).
--   the Stratum: its number in a slow purple shimmer, the Strata Stones (+5% Glimmer each), the Points
--     to spend, the Glimmer earned in all and how far to the next Stone, what Deep Strata would give now
--     and the button (it asks first, saying what resets and what stays; a burst of shards when it is done)
--   the perks: a card each, its rank, what it does now and at the next rank, its cost in Points, Buy
--   the Stratum rewards: the next Stratum's Guild Marks, the titles at 5 and 10, the Deep Strata Glow
-- The Hub's sign shows the Stratum ("Stratum IV"). DeepdelveStrata.lua decides everything.
--   full window: the Stratum on the left (300 px), the perks in 2 columns on the right; compact: one column
local ADDON, TCF = ...
local floor, min, max, sin = math.floor, math.min, math.max, math.sin

TCF.UI = TCF.UI or {}
local UD = TCF.UI.DD or {}
TCF.UI.DD = UD

local function fmt(n) return TCF.Commas(floor((n or 0) + 0.5)) end
local function setText(fs, t) if fs.cache ~= t then fs.cache = t; fs:SetText(t) end end

UD.STRATA_LEFT_W = 300
UD.PERK_W, UD.PERK_H, UD.PERK_GAP = 270, 66, 6
UD.STRATA_WHY = {
  record = "Reach Uldaman (145 yd) on this run first.",
  gain = "Earn more Glimmer for your next Strata Stone.",
  dive = "Finish your dive first.",
}

-- the Hub's sign: the Stratum after the place once there is one
function UD.HubPlace()
  local ok, st = pcall(TCF.DeepdelveState, TCF)
  local n = ok and st and st.strata and st.strata.n or 0
  if n > 0 then return string.format("Fargodeep Mine, Stratum %s", TCF.DD.Roman(n)) end
  return "Fargodeep Mine, Elwynn Forest"
end

local function perkCard(page, p)
  local U = TCF.UI
  local c = CreateFrame("Frame", nil, page)
  c:SetSize(UD.PERK_W, UD.PERK_H)
  local bg = c:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.1, 0.08, 0.13, 0.92)
  local edge = c:CreateTexture(nil, "BORDER"); edge:SetPoint("TOPLEFT"); edge:SetPoint("TOPRIGHT"); edge:SetHeight(2)
  edge:SetColorTexture(0.5, 0.35, 0.75, 1)
  local glow = c:CreateTexture(nil, "OVERLAY"); glow:SetAllPoints(); glow:SetColorTexture(0.8, 0.6, 1, 0.35); glow:Hide()
  c.glow = glow
  c.name = U.Text(c, "GameFontNormal", p.name, "LEFT"); c.name:SetPoint("TOPLEFT", 8, -6); c.name:SetWidth(UD.PERK_W - 70)
  c.rank = U.Text(c, "GameFontHighlightSmall", "", "RIGHT"); c.rank:SetPoint("TOPRIGHT", -8, -8)
  c.eff = U.Text(c, "GameFontHighlightSmall", "", "LEFT"); c.eff:SetPoint("TOPLEFT", 8, -24); c.eff:SetWidth(UD.PERK_W - 16)
  c.cost = U.Text(c, "GameFontNormalSmall", "", "LEFT"); c.cost:SetPoint("BOTTOMLEFT", 8, 7); c.cost:SetWidth(UD.PERK_W - 90)
  for _, fs in ipairs({ c.name, c.eff, c.cost }) do if fs.SetWordWrap then fs:SetWordWrap(false) end end
  c.buy = U.Button(c, "Buy", 64, 20, function() UD.BuyPerk(p.key) end)
  c.buy:SetPoint("BOTTOMRIGHT", -6, 5)
  c:EnableMouse(true)
  U.Tip(c, function(tt) UD.PerkTip(tt, p.key) end)
  U.Tip(c.buy, function(tt) UD.PerkTip(tt, p.key) end)
  c.key = p.key
  return c
end

function UD.BuyPerk(key)
  local ok = TCF:DeepdelveBuyPerk(key)
  if ok then
    TCF:PlaySound("buy")
    local page = UD.v and UD.v.hubPages and UD.v.hubPages.strata
    local c = page and page.cardBy and page.cardBy[key]
    if c then c.glowT = 0.8 end
  end
  UD.RefreshHub()
  return ok
end

function UD.PerkTip(tt, key)
  local DD = TCF.DD
  local p = DD.PERK_BY_KEY[key]
  local st = TCF:DeepdelveState()
  local rank = st.strata.perks[key] or 0
  tt:AddLine(p.name, 1, 0.82, 0)
  tt:AddLine(DD.PerkHow(key), 1, 1, 1, true)
  if rank > 0 then tt:AddLine(string.format("Rank %d of %d: %s.", rank, #p.costs, DD.PerkText(key, rank)), 0.8, 0.8, 0.8, true) end
  local cost = DD.PerkCost(key, rank)
  if p.later then tt:AddLine("For Ragnaros's chamber, which opens in a later update.", 0.8, 0.6, 0.4, true)
  elseif cost then tt:AddLine(string.format("Next rank: %s, for %d Strata %s.", DD.PerkText(key, rank + 1), cost, cost == 1 and "Point" or "Points"), 0.8, 0.65, 1, true)
  else tt:AddLine("Every rank is yours.", 0.6, 1, 0.6) end
  tt:AddLine("Perks stay through every Deep Strata.", 0.7, 0.7, 0.7, true)
end

local function buildStrata(v, page)
  local U = TCF.UI
  local DD = TCF.DD
  local left = U.Panel(page, UD.STRATA_LEFT_W, UD.HUB_H - 4, 0.9)
  page.left = left
  local sh = left:CreateTexture(nil, "ARTWORK"); sh:SetTexture(TCF.UI.PG.ART .. "glow"); sh:SetSize(260, 120)
  if sh.SetBlendMode then sh:SetBlendMode("ADD") end
  sh:SetVertexColor(0.65, 0.4, 1); sh:SetPoint("TOP", left, "TOP", 0, 0)
  page.shimmer = sh
  page.stratum = U.Text(left, "GameFontNormalHuge", "", "CENTER"); page.stratum:SetPoint("TOP", left, "TOP", 0, -20); page.stratum:SetWidth(280)
  page.stratum:SetTextColor(0.85, 0.75, 1)
  page.stones = U.Text(left, "GameFontNormal", "", "CENTER"); page.stones:SetPoint("TOP", left, "TOP", 0, -56); page.stones:SetWidth(280)
  page.pts = U.Text(left, "GameFontHighlightSmall", "", "CENTER"); page.pts:SetPoint("TOP", left, "TOP", 0, -76); page.pts:SetWidth(280)
  local sHover = CreateFrame("Frame", nil, left); sHover:SetSize(280, 80); sHover:SetPoint("TOP", 0, -14); sHover:EnableMouse(true)
  U.Tip(sHover, function(tt) UD.StrataTip(tt) end)
  -- the next Stone: a bar from this Stone's Glimmer to the next's
  page.lifeLine = U.Text(left, "GameFontHighlightSmall", "", "LEFT"); page.lifeLine:SetPoint("TOPLEFT", 14, -104); page.lifeLine:SetWidth(272)
  local barBg = left:CreateTexture(nil, "ARTWORK"); barBg:SetPoint("TOPLEFT", 14, -122); barBg:SetSize(272, 10); barBg:SetColorTexture(0.08, 0.06, 0.1, 1)
  local bar = left:CreateTexture(nil, "ARTWORK", nil, 1); bar:SetPoint("TOPLEFT", barBg, "TOPLEFT"); bar:SetSize(1, 10); bar:SetColorTexture(0.7, 0.5, 1, 1)
  page.bar, page.barW = bar, 272
  page.nextLine = U.Text(left, "GameFontDisableSmall", "", "LEFT"); page.nextLine:SetPoint("TOPLEFT", 14, -138); page.nextLine:SetWidth(272)
  -- what Deep Strata gives now, and the button
  page.gainLine = U.Text(left, "GameFontNormal", "", "LEFT"); page.gainLine:SetPoint("TOPLEFT", 14, -170); page.gainLine:SetWidth(272)
  page.whyLine = U.Text(left, "GameFontHighlightSmall", "", "LEFT"); page.whyLine:SetPoint("TOPLEFT", 14, -192); page.whyLine:SetWidth(272)
  page.go = U.Button(left, "Deep Strata", 272, 32, function() UD.AskStrata(page) end)
  page.go:SetPoint("TOPLEFT", 14, -232)
  U.Tip(page.go, function(tt) UD.StrataTip(tt) end)
  -- the Stratum rewards
  page.rewTitle = U.Text(left, "GameFontNormal", "Stratum rewards", "LEFT"); page.rewTitle:SetPoint("TOPLEFT", 14, -282)
  page.rew = {}
  for i = 1, 4 do
    local fs = U.Text(left, "GameFontHighlightSmall", "", "LEFT"); fs:SetPoint("TOPLEFT", 14, -282 - i * 20); fs:SetWidth(272)
    if fs.SetWordWrap then fs:SetWordWrap(false) end
    page.rew[i] = fs
  end
  -- the question before Deep Strata
  local ask = CreateFrame("Frame", nil, page); ask:SetSize(UD.STRATA_LEFT_W - 8, 214)
  local abg = ask:CreateTexture(nil, "BACKGROUND"); abg:SetAllPoints(); abg:SetColorTexture(0.07, 0.05, 0.1, 0.97)
  local aedge = ask:CreateTexture(nil, "BORDER"); aedge:SetPoint("TOPLEFT"); aedge:SetPoint("TOPRIGHT"); aedge:SetHeight(2); aedge:SetColorTexture(0.7, 0.5, 1, 1)
  if UD.Level then UD.Level(ask, left, 20) end
  ask.title = U.Text(ask, "GameFontNormal", "Go down to the next Stratum?", "LEFT"); ask.title:SetPoint("TOPLEFT", 10, -10); ask.title:SetWidth(270)
  ask.text = U.Text(ask, "GameFontHighlightSmall", "", "LEFT"); ask.text:SetPoint("TOPLEFT", 10, -32); ask.text:SetWidth(270)
  ask.yes = U.Button(ask, "Go deeper", 128, 24, function() UD.DoStrata(page) end); ask.yes:SetPoint("BOTTOMLEFT", 10, 10)
  ask.no = U.Button(ask, "Not yet", 128, 24, function() ask:Hide() end); ask.no:SetPoint("BOTTOMRIGHT", -10, 10)
  ask:Hide()
  page.ask = ask
  -- the perks
  page.perkTitle = U.Text(page, "GameFontNormalLarge", "Strata perks", "LEFT"); page.perkTitle:SetTextColor(0.85, 0.75, 1)
  page.perkSub = U.Text(page, "GameFontDisableSmall", "Spend Strata Points here. Perks stay for good.", "LEFT"); page.perkSub:SetWidth(320)
  page.cards, page.cardBy = {}, {}
  for _, p in ipairs(DD.PERKS) do
    local c = perkCard(page, p)
    page.cards[#page.cards + 1] = c
    page.cardBy[p.key] = c
  end
  page.P = TCF.UI.PG.Particles(page, { max = 40, level = 30 })
  page.B = TCF.UI.PG.Banner(page, 420, 74)
end

function UD.StrataTip(tt)
  local N = TCF.DD.N
  tt:AddLine("Deep Strata", 1, 0.82, 0)
  tt:AddLine(string.format("Start your mine again from the surface, deeper in spirit. Strata Stones come from all the Glimmer your cat has ever earned: the first at %s, the second at %s, then more and more.",
    fmt(N.STONE_DIV), fmt(N.STONE_DIV * 4)), 1, 1, 1, true)
  tt:AddLine(string.format("Each Stone gives +%d%% Glimmer for good and 1 Strata Point for the perks.", floor(N.STONE * 100 + 0.5)), 0.8, 0.65, 1, true)
  tt:AddLine("Resets: Glimmer, every upgrade, the Mine Lift stops, this run's record and your best rate (the drills wait for your next dive of 90 seconds).", 1, 0.6, 0.5, true)
  tt:AddLine("Stays: your deepest dive ever, Stones, perks, the Cabinet, relics, maps, fragments, cosmetics, titles, stats and a drill cart waiting to be collected.", 0.6, 1, 0.6, true)
  tt:AddLine("It never touches Renown, your business or Trade Gold.", 0.8, 0.8, 0.8, true)
end

-- the question, with what resets and what stays
function UD.AskStrata(page)
  local info = TCF:DeepdelveStrata()
  if not info.can then UD.RefreshHub(); return false end
  setText(page.ask.text, string.format("Your cat gains %d Strata %s (+%d%% Glimmer each) and starts again at the surface. Glimmer, upgrades, lift stops, this run's record and your best rate reset. Stones, perks, the Cabinet, maps, records and cosmetics stay.",
    info.gain, info.gain == 1 and "Stone" or "Stones", floor(TCF.DD.N.STONE * 100 + 0.5)))
  page.ask:Show()
  TCF:PlaySound("click")
  return true
end

function UD.DoStrata(page)
  page.ask:Hide()
  local gain, got = TCF:DeepdelveDescend()
  if not gain then UD.RefreshHub(); return false end
  TCF:PlaySound("level")
  local st = TCF:DeepdelveState()
  local x, y = UD.STRATA_LEFT_W / 2, 40
  page.P:Emit(x, y, 16, "shards", { color = { 0.75, 0.55, 1 } })
  page.P:Emit(x, y, 1, "ring", { color = { 0.7, 0.5, 1 } })
  local sub = string.format("+%d Strata %s", gain, gain == 1 and "Stone" or "Stones")
  if got and (got.marks or 0) > 0 then sub = sub .. string.format(", +%d Guild Marks", got.marks) end
  page.B:Play("Stratum " .. TCF.DD.Roman(st.strata.n), sub, { 0.85, 0.7, 1 })
  page.shimT = 2
  UD.RefreshHub()
  return true
end

local function refreshStrata(v, page)
  local DD = TCF.DD
  local info = TCF:DeepdelveStrata()
  setText(page.stratum, info.n > 0 and ("Stratum " .. DD.Roman(info.n)) or "The first Stratum")
  setText(page.stones, string.format("%d Strata %s: +%d%% Glimmer", info.stones, info.stones == 1 and "Stone" or "Stones",
    floor(DD.N.STONE * 100 * info.stones + 0.5)))
  setText(page.pts, string.format("%d Strata %s to spend", info.pts, info.pts == 1 and "Point" or "Points"))
  setText(page.lifeLine, string.format("Glimmer earned in all: %s", fmt(info.life)))
  local lo, hi = DD.N.STONE_DIV * info.ever ^ 2, info.nextAt
  local f = (hi > lo) and max(0, min(1, (info.life - lo) / (hi - lo))) or 0
  page.bar:SetWidth(max(1, page.barW * f))
  setText(page.nextLine, string.format("Next Stone at %s Glimmer", fmt(info.nextAt)))
  if info.gain > 0 then setText(page.gainLine, string.format("Deep Strata now: +%d %s", info.gain, info.gain == 1 and "Stone" or "Stones"))
  else setText(page.gainLine, "Deep Strata now: no new Stone yet") end
  setText(page.whyLine, info.can and "Your cat is ready to go deeper." or (UD.STRATA_WHY[info.why] or ""))
  if info.can then page.whyLine:SetTextColor(0.6, 1, 0.6) else page.whyLine:SetTextColor(1, 0.6, 0.45) end
  page.go:SetEnabled(info.can)
  if not info.can and page.ask:IsShown() then page.ask:Hide() end
  -- the Stratum rewards
  local guild = TCF.GUILDS and TCF.GUILDS[TCF:CraftProf()]
  local gname = type(guild) == "table" and (guild.name or guild[1]) or nil
  local r = {
    -- the next Stratum's Marks (no "Next Stratum:" label, so the longest guild name fits the line)
    string.format("+%d Guild Marks%s", info.nextMarks, gname and (" for " .. gname) or " next Stratum"),
    string.format("Stratum V: the title \"%s\"%s", DD.STRATA_TITLES[5], info.n >= 5 and " (yours)" or ""),
    string.format("Stratum X: \"%s\"%s", DD.STRATA_TITLES[10], info.n >= 10 and " (yours)" or ""),
    string.format("Stratum X: the %s%s", DD.STRATA_GLOW.name, (TCF.ITEMS and TCF.ITEMS[DD.STRATA_GLOW.id]) and "" or ", in a later update"),
  }
  for i, fs in ipairs(page.rew) do setText(fs, r[i] or "") end
  -- the perk cards
  for _, c in ipairs(page.cards) do
    local p = DD.PERK_BY_KEY[c.key]
    local rank = info.perks[c.key] or 0
    local cost = DD.PerkCost(c.key, rank)
    setText(c.rank, string.format("%d/%d", rank, #p.costs))
    setText(c.eff, rank > 0 and DD.PerkText(c.key, rank) or DD.PerkText(c.key, 0))
    if p.later then setText(c.cost, "Ragnaros's chamber, later")
    elseif cost then setText(c.cost, string.format("Next: %d %s", cost, cost == 1 and "Point" or "Points"))
    else setText(c.cost, "Every rank is yours") end
    c.buy:SetShown(cost ~= nil and not p.later)
    c.buy:SetEnabled(cost ~= nil and not p.later and info.pts >= cost)
  end
end

local function renderStrata(v, page, e)
  page.t = (page.t or 0) + e
  local boost = 0
  if page.shimT then page.shimT = page.shimT - e; if page.shimT <= 0 then page.shimT = nil else boost = page.shimT / 2 end end
  page.shimmer:SetAlpha(0.25 + 0.15 * sin(page.t * 1.3) + 0.5 * boost)
  for _, c in ipairs(page.cards) do
    if c.glowT then
      c.glowT = c.glowT - e
      if c.glowT <= 0 then c.glowT = nil; c.glow:Hide() else c.glow:SetAlpha(min(1, c.glowT / 0.8)); c.glow:Show() end
    end
  end
  page.P:Update(e); page.B:Update(e)
end

local function layoutStrata(v, page, compact, colW)
  local LW = UD.STRATA_LEFT_W
  local W, H, gap = UD.PERK_W, UD.PERK_H, UD.PERK_GAP
  page.left:ClearAllPoints(); page.ask:ClearAllPoints(); page.perkTitle:ClearAllPoints(); page.perkSub:ClearAllPoints()
  local x0, y0, cols, cw
  if compact then
    local x = max(0, floor((colW - LW) / 2))
    page.left:SetPoint("TOPLEFT", page, "TOPLEFT", x, 0)
    page.ask:SetPoint("TOPLEFT", page, "TOPLEFT", x + 4, -150)
    x0, y0, cols = 0, UD.HUB_H + 8, 2
    cw = floor((colW - gap) / 2)
  else
    page.left:SetPoint("TOPLEFT", page, "TOPLEFT", 0, 0)
    page.ask:SetPoint("TOPLEFT", page, "TOPLEFT", 4, -150)
    x0, y0, cols, cw = LW + 16, 6, 2, W
  end
  page.perkTitle:SetPoint("TOPLEFT", page, "TOPLEFT", x0, -y0)
  page.perkSub:SetPoint("TOPLEFT", page, "TOPLEFT", x0 + 140, -(y0 + 4))
  page.perkSub:SetShown(not compact)
  local top = y0 + 30
  for i, c in ipairs(page.cards) do
    local col, row = (i - 1) % cols, floor((i - 1) / cols)
    c:SetSize(cw, H)
    c.eff:SetWidth(cw - 16); c.name:SetWidth(cw - 70); c.cost:SetWidth(cw - 90)
    c:ClearAllPoints(); c:SetPoint("TOPLEFT", page, "TOPLEFT", x0 + col * (cw + gap), -(top + row * (H + gap)))
  end
  local rows = floor((#page.cards + cols - 1) / cols)
  local h = top + rows * (H + gap)
  if compact then return h end
  return max(UD.HUB_H, h)
end

UD.AddHubTab({ key = "strata", name = "Deep Strata", order = 60,
  tip = "Start the mine again for Strata Stones: more Glimmer for good, and perks that stay.",
  build = buildStrata, refresh = refreshStrata, render = renderStrata, layout = layoutStrata })

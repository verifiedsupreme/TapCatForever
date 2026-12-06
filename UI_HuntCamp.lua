-- TapCatForever: The Rare Hunt (1.8.0), the Camp, Journal and Season tabs of its screen (UI_Hunt.lua
-- builds the view and calls UIH.BuildTabs once, then UIH.RefreshTab(key) on every refresh).
--   Camp     the Hunting Camp: its tier, the Camp Cache (scouts), the sixteen upgrades and the
--            Lodge Patronage pieces standing in the camp
--   Journal  the Hunter's Journal: the nine beasts, best grades (normal and Elder) and trophies
--   Season   Stars, closing a Season, Lodge Mastery and its perks, the camp tiers, Patronage
local ADDON, TCF = ...
local floor, min, max, sqrt = math.floor, math.min, math.max, math.sqrt

TCF.UI = TCF.UI or {}
local UIH = TCF.UI.HUNT or {}
TCF.UI.HUNT = UIH
local ART = TCF.ART_PATH .. "hunt\\"

local function H() return TCF.HUNT end
local function U() return TCF.UI end
local function big(n) return TCF.BigInt and TCF.BigInt(floor(n or 0)) or tostring(floor(n or 0)) end
local function hex(c) return string.format("|cff%02x%02x%02x", floor(c[1] * 255), floor(c[2] * 255), floor(c[3] * 255)) end
local function spoorIcon(size) return "|T" .. ART .. "spoor:" .. (size or 14) .. ":" .. (size or 14) .. "|t" end
local function tex(parent, layer, path, w, h)
  local t = parent:CreateTexture(nil, layer or "ARTWORK")
  if path then t:SetTexture(path) end
  if w then t:SetSize(w, h or w) end
  return t
end
local function setShown(f, on) if on then f:Show() else f:Hide() end end
local function stars(n) return n == 1 and "1 Star" or (big(n) .. " Stars") end
local T = {}   -- the tabs' widgets
UIH.T = T

---------------------------------------------------------------- the Camp
local function buildCamp(page)
  local Ui = U()
  local C = {}
  T.camp = C
  -- (1024 x 256, rows 40-216 at 0.85: the aspect kept. The plain tent stands under the tier text's
  -- shade, the kennel under the Camp Cache, the campfire at x 545 with open grass on its left)
  local back = tex(page, "BACKGROUND", ART .. "camp"); back:SetPoint("TOPLEFT", 0, 0); back:SetSize(870, 150)
  back:SetTexCoord(0, 1, 40 / 256, 216 / 256)
  -- Lodge Patronage pieces in the camp (looks only), on the grass left of the fire
  C.tent = tex(page, "BORDER", ART .. "tent", 120, 120); C.tent:SetPoint("BOTTOMLEFT", page, "TOPLEFT", 324, -142)
  C.pav = tex(page, "BORDER", ART .. "pavilion", 140, 140); C.pav:SetPoint("BOTTOMLEFT", page, "TOPLEFT", 314, -144)
  C.banner = tex(page, "BORDER", ART .. "banner", 64, 90); C.banner:SetPoint("BOTTOMLEFT", page, "TOPLEFT", 254, -146)
  C.plinths = {}
  for i = 1, 9 do
    local p = tex(page, "BORDER", ART .. "plinth", 26, 26); p:SetPoint("BOTTOMLEFT", page, "TOPLEFT", 296 + (i - 1) * 22, -152)
    local ic = tex(page, "ARTWORK", nil, 16, 16); ic:SetPoint("BOTTOM", p, "TOP", 0, -6); ic:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    C.plinths[i] = { p = p, ic = ic }
  end
  local shade = tex(page, "BORDER"); shade:SetPoint("TOPLEFT", 0, 0); shade:SetSize(250, 150); shade:SetColorTexture(0, 0, 0, 0.45)
  C.tier = Ui.Text(page, "GameFontNormalLarge", "", "LEFT"); C.tier:SetPoint("TOPLEFT", 12, -10); C.tier:SetWidth(232)
  C.next = Ui.Text(page, "GameFontHighlightSmall", "", "LEFT"); C.next:SetPoint("TOPLEFT", 12, -34); C.next:SetWidth(232)
  C.spoor = Ui.Text(page, "GameFontHighlightLarge", "", "LEFT"); C.spoor:SetPoint("TOPLEFT", 12, -92)
  C.mult = Ui.Text(page, "GameFontHighlightSmall", "", "LEFT"); C.mult:SetPoint("TOPLEFT", 12, -116); C.mult:SetWidth(232)
  -- the Camp Cache
  local kb = Ui.Panel(page, 270, 136, 0.9); kb:SetPoint("TOPRIGHT", -6, -6)
  C.kb = kb
  local kic = tex(kb, "ARTWORK", TCF.Icon("Ability_Hunter_EagleEye"), 36, 36); kic:SetPoint("TOPLEFT", 10, -10)
  C.kTitle = Ui.Text(kb, "GameFontNormal", "Camp Cache", "LEFT"); C.kTitle:SetPoint("TOPLEFT", 54, -10)
  C.kRate = Ui.Text(kb, "GameFontHighlightSmall", "", "LEFT"); C.kRate:SetPoint("TOPLEFT", 54, -28); C.kRate:SetWidth(206)
  local bar = tex(kb, "ARTWORK"); bar:SetSize(248, 12); bar:SetPoint("TOPLEFT", 11, -78); bar:SetColorTexture(0.1, 0.08, 0.06, 0.9)
  C.kFill = tex(kb, "OVERLAY", "Interface\\Buttons\\WHITE8X8"); C.kFill:SetSize(1, 10); C.kFill:SetPoint("TOPLEFT", 12, -79)
  C.kFill:SetVertexColor(0.95, 0.75, 0.35)
  C.kAmt = Ui.Text(kb, "GameFontHighlightSmall", "", "LEFT"); C.kAmt:SetPoint("TOPLEFT", 12, -94); C.kAmt:SetWidth(170)
  C.collect = Ui.Button(kb, "Collect", 80, 22, function()
    local n = TCF:HuntCollect()
    if n and n > 0 then TCF:PGSound("loot", 2); TCF:Print(string.format("Your scouts brought back %s Spoor.", big(n))) end
    UIH.Refresh()
  end)
  C.collect:SetPoint("BOTTOMRIGHT", -10, 8)
  Ui.Tip(kb, function(tt)
    local st = TCF:HuntState()
    tt:AddLine("Camp Cache", 1, 0.82, 0)
    tt:AddLine("Your Camp Scouts bring Spoor back into the cache, also while you're away. A full cache waits for you. It is banked into Spoor each time you open The Rare Hunt with this cat, or press Collect.", 1, 1, 1, true)
    tt:AddLine(string.format("They never bring more than a fifth of your best Cold Trail pace, so follow a few quick, clean Cold Trails to raise it. The cache holds %d hours.", H().CACHE_HOURS + (st.up.larder or 0)), 0.8, 0.8, 0.8, true)
    tt:AddLine("Scouts bring Spoor only, never gold, leather or finds.", 0.8, 0.8, 0.8, true)
  end)
  -- the upgrades: 4 x 4 cards
  C.cards = {}
  for i, u in ipairs(H().UPGRADES) do
    local c = CreateFrame("Frame", nil, page)
    c:SetSize(212, 68)
    c:SetPoint("TOPLEFT", ((i - 1) % 4) * 218, -158 - floor((i - 1) / 4) * 74)
    local bg = tex(c, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.08, 0.06, 0.05, 0.8)
    local edge = tex(c, "BORDER"); edge:SetPoint("TOPLEFT", 0, 0); edge:SetSize(212, 2); edge:SetColorTexture(0.85, 0.65, 0.3, 0.5)
    c.icon = tex(c, "ARTWORK", TCF.Icon(u.icon), 32, 32); c.icon:SetPoint("TOPLEFT", 6, -6); c.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    c.name = Ui.Text(c, "GameFontNormalSmall", u.name, "LEFT"); c.name:SetPoint("TOPLEFT", 44, -6); c.name:SetWidth(162)
    c.lvl = Ui.Text(c, "GameFontHighlightSmall", "", "LEFT"); c.lvl:SetPoint("TOPLEFT", 44, -22); c.lvl:SetWidth(162)
    c.cost = Ui.Text(c, "GameFontHighlightSmall", "", "LEFT"); c.cost:SetPoint("BOTTOMLEFT", 8, 8); c.cost:SetWidth(130)
    if c.cost.SetWordWrap then c.cost:SetWordWrap(false) end
    c.buy = Ui.Button(c, "Buy", 60, 20, function()
      local ok, why = TCF:HuntBuy(u.key)
      if ok then TCF:PGSound("loot", 4) elseif why then TCF:Print(why) end
      UIH.Refresh()
    end)
    c.buy:SetPoint("BOTTOMRIGHT", -6, 6)
    c.u = u
    c:EnableMouse(true)
    Ui.Tip(c, function(tt)
      local st = TCF:HuntState()
      local lv = st.up[u.key] or 0
      tt:AddLine(u.name, 1, 0.82, 0)
      tt:AddLine(u.text, 1, 1, 1, true)
      tt:AddLine(string.format("Level %d of %d.", lv, u.max), 0.8, 0.8, 0.8)
      if u.keep then tt:AddLine("From Lodge Mastery 2 it stays when you close a Season.", 0.6, 1, 0.6, true) end
      local ok, why = TCF:HuntUpgradeOpen(u.key)
      if not ok then tt:AddLine(why, 1, 0.4, 0.4, true) end
    end)
    C.cards[i] = c
  end
end

local function refreshCamp()
  local C = T.camp
  local st = TCF:HuntState()
  local t, row = TCF:HuntTier()
  C.tier:SetText(row.name)
  -- the next tier still closed (Elder Trails opens on Mastery alone, so it can be open already)
  local nxt
  for i = t + 1, #H().TIERS do
    if not H().TierOpen(TCF, st, i) then nxt = H().TIERS[i]; break end
  end
  C.next:SetText(nxt and ("Next: " .. nxt.name .. ". " .. nxt.text) or "Every tier of the camp is open.")
  C.spoor:SetText(spoorIcon(18) .. " " .. big(st.spoor) .. " Spoor")
  C.mult:SetText(string.format("Spoor x%.2f from Trail Lore, Stars and trophies. Keen Nose x%.2f more on hunts and Cold Trails.", H().Mult(TCF, st), H().KN(st)))
  -- Patronage
  setShown(C.tent, st.patron.tent and not st.patron.pavilion)
  setShown(C.pav, st.patron.pavilion)
  setShown(C.banner, st.patron.banner)
  local a = TCF:HuntAccount()
  for i, p in ipairs(C.plinths) do
    local b = H().BEASTS[i]
    local on = st.patron.plinths and a.trophies[b.key]
    setShown(p.p, st.patron.plinths); setShown(p.ic, on)
    if on then local it = H().TrophyItem(b, a.trophies[b.key .. "_w"]); p.ic:SetTexture(TCF.Icon(it and it.icon or b.icon)) end
  end
  -- the Camp Cache
  local open = TCF:HuntOpen()
  local scouts = st.up.scouts or 0
  local rate = open and TCF:PGIdleRate("hunt") or 0
  local cart = TCF:PGIdleCart("hunt")
  local cap = TCF:PGIdleCap("hunt")
  if scouts < 1 then
    C.kRate:SetText(H().TierOpen(TCF, st, 2) and "No scouts yet. Hire Camp Scouts below." or "Opens with The Camp: finish your first hunt.")
  elseif TCF:PGRef("hunt") <= 0 then
    C.kRate:SetText(string.format("%d scouts. Follow a Cold Trail first: they go where you have tracked.", scouts))
  else
    local full = scouts * H().SCOUT_RATE * 2 ^ (st.up.hounds or 0) * H().Mult(TCF, st)
    C.kRate:SetText(string.format("%d scouts: %s Spoor an hour%s.", scouts, big(rate * 3600), rate * 3600 < full - 1 and " (held back by your Cold Trail pace)" or ""))
  end
  local frac = cap > 0 and min(1, cart.amt / cap) or 0
  C.kFill:SetWidth(max(1, 246 * frac))
  C.kAmt:SetText(cap > 0 and string.format("%s of %s%s", big(cart.amt), big(cap), cart.full and "  Full" or "") or "")
  C.collect:SetEnabled(open and cart.amt >= 1)
  for _, c in ipairs(C.cards) do
    local u = c.u
    local lv = st.up[u.key] or 0
    local ok, why = TCF:HuntUpgradeOpen(u.key)
    local cost = TCF:HuntUpgradeCost(u.key)
    c.icon:SetDesaturated(not ok)
    c.lvl:SetText(u.max > 1 and string.format("Level %d / %d", lv, u.max) or (lv >= 1 and "Owned" or "Not owned"))
    if not ok then c.cost:SetText("|cff888888" .. (why or "") .. "|r")
    elseif not cost then c.cost:SetText("|cff66ff66Done|r")
    else c.cost:SetText(spoorIcon(12) .. " " .. (st.spoor >= cost and "" or "|cffff6655") .. big(cost) .. "|r") end
    setShown(c.buy, open and ok and cost ~= nil)
    c.cost:SetWidth((open and ok and cost ~= nil) and 130 or 196)   -- (no Buy button: the line may use the card's width)
    c.buy:SetEnabled(cost ~= nil and st.spoor >= cost)
  end
end

---------------------------------------------------------------- the Journal
local function buildJournal(page)
  local Ui = U()
  local J = { cards = {} }
  T.journal = J
  for i, b in ipairs(H().BEASTS) do
    local c = CreateFrame("Frame", nil, page)
    c:SetSize(286, 146)
    c:SetPoint("TOPLEFT", ((i - 1) % 3) * 292, -floor((i - 1) / 3) * 152)
    local bg = tex(c, "BACKGROUND", ART .. "bg_" .. b.ground); bg:SetAllPoints(); bg:SetTexCoord(0, 1, 0.25, 0.75)
    local shade = tex(c, "BORDER"); shade:SetAllPoints(); shade:SetColorTexture(0, 0, 0, 0.55)
    c.icon = tex(c, "ARTWORK", TCF.Icon(b.icon), 36, 36); c.icon:SetPoint("TOPLEFT", 8, -8); c.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    c.name = Ui.Text(c, "GameFontNormal", b.name, "LEFT"); c.name:SetPoint("TOPLEFT", 52, -8); c.name:SetWidth(226)
    c.zone = Ui.Text(c, "GameFontHighlightSmall", b.zone, "LEFT"); c.zone:SetPoint("TOPLEFT", 52, -26); c.zone:SetWidth(226)
    c.best = Ui.Text(c, "GameFontHighlightSmall", "", "LEFT"); c.best:SetPoint("TOPLEFT", 10, -52); c.best:SetWidth(180)
    c.counts = Ui.Text(c, "GameFontHighlightSmall", "", "LEFT"); c.counts:SetPoint("TOPLEFT", 10, -70); c.counts:SetWidth(180)
    c.tip = Ui.Text(c, "GameFontHighlightSmall", "", "LEFT"); c.tip:SetPoint("TOPLEFT", 10, -90); c.tip:SetWidth(180)
    c.tip:SetTextColor(0.7, 1, 0.7)
    -- the trophy wall: the trophy and its Albino version, each on a plaque
    c.plaques = {}
    for k = 1, 2 do
      local f = CreateFrame("Frame", nil, c)
      f:SetSize(42, 42); f:SetPoint("TOPRIGHT", -8 - (k - 1) * 46, -54)
      f.plaque = tex(f, "BACKGROUND", ART .. "plaque"); f.plaque:SetAllPoints()
      f.icon = tex(f, "ARTWORK", nil, 24, 24); f.icon:SetPoint("CENTER", 0, 1); f.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
      f.albino = k == 2
      f:EnableMouse(true)
      Ui.Tip(f, function(tt, self)
        local it = H().TrophyItem(b, self.albino)
        local a = TCF:HuntAccount()
        tt:AddLine(it and it.name or b.trophy.name, 1, 0.82, 0)
        tt:AddLine(self.albino and string.format("A Perfect hunt of an Albino %s. A rarer, pale version of the trophy.", b.name)
          or string.format("A Perfect hunt of %s.", b.name), 1, 1, 1, true)
        tt:AddLine(a.trophies[b.key .. (self.albino and "_w" or "")] and "On your trophy wall (once per account)." or "Not on your wall yet.", 0.7, 0.7, 0.7, true)
        tt:AddLine("With the Taxidermist, every trophy on the wall is x1.15 Spoor.", 0.6, 1, 0.6, true)
      end)
      c.plaques[k] = f
    end
    c:EnableMouse(true)
    Ui.Tip(c, function(tt)
      tt:AddLine(b.name, 1, 0.82, 0)
      tt:AddLine(b.zone .. ", hunting ground " .. b.ground, 0.8, 0.8, 0.8)
      tt:AddLine(b.lore, 1, 1, 1, true)
      tt:AddLine(b.tip, 0.6, 1, 0.6, true)
    end)
    c.b = b
    J.cards[i] = c
  end
end

local function gradeText(gi)
  local g = gi and gi > 0 and H().GRADES[gi]
  return g and (hex(g.color) .. g.name .. "|r") or "|cff888888none yet|r"
end

local function refreshJournal()
  local J = T.journal
  local st = TCF:HuntState()
  local a = TCF:HuntAccount()
  local open = TCF:HuntOpen()
  for _, c in ipairs(J.cards) do
    local b = c.b
    local j = st.journal[b.key] or {}
    local ok, why = TCF:HuntBeastOpen(b)
    c.icon:SetDesaturated(not ok)
    c.best:SetText("Best: " .. gradeText(j.best) .. ((st.mastery >= 10 or (j.elder or 0) > 0) and ("   Elder: " .. gradeText(j.elder)) or ""))
    c.counts:SetText(string.format("%d hunts, %d Perfect, %d Albino", j.hunts or 0, j.perfects or 0, j.albinos or 0))
    c.tip:SetText((ok or not open) and b.tip or ("|cffff7766" .. (why or "") .. "|r"))
    for _, f in ipairs(c.plaques) do
      local it = H().TrophyItem(b, f.albino)
      local on = a.trophies[b.key .. (f.albino and "_w" or "")] and true or false
      f.icon:SetTexture(TCF.Icon(it and it.icon or b.icon))
      f.icon:SetDesaturated(not on); f.icon:SetAlpha(on and 1 or 0.4)
      if f.albino and on then f.icon:SetVertexColor(0.9, 0.95, 1) else f.icon:SetVertexColor(1, 1, 1) end
    end
  end
end

---------------------------------------------------------------- the Season
-- { level, the whole text (tooltip), the one-line row }
local PERKS = {
  { 1, "Every level: the cut line 2% wider and 20 x the level in TapCoins, the first time on your account.",
    "A 2% wider cut, and TapCoins once per account." },
  { 2, "One-time upgrades (Trail Streak, Wind Reading, Snare Line, Taxidermist, Pack Hunt) stay when you close a Season.",
    "One-time upgrades stay when you close a Season." },
  { 3, "The Pack Hunt can be bought (with The Pack tier).", "The Pack Hunt (with The Pack tier)." },
  { 5, "Tracker's Instinct: the freshest print shimmers after 2 seconds of sniffing.", "Tracker's Instinct: the freshest print shimmers." },
  { 10, "Elder Trails and a 5th stored lead. The Lodge Frieze on your Tycoon's Monument.", "Elder Trails, a 5th lead, a Monument frieze." },
  { 15, "The Lodge Huntmaster's Tabard.", "The Lodge Huntmaster's Tabard." },
  { 20, "The title Master of the Hunt, Elder Stars start counting, and the Huntmaster's Frieze on your Monument.", "Master of the Hunt and Elder Stars." },
}

local function buildSeason(page)
  local Ui = U()
  local Z = {}
  T.season = Z
  local top = Ui.Panel(page, 420, 220, 0.9); top:SetPoint("TOPLEFT", 0, 0)
  local th = tex(top, "ARTWORK", ART .. "spoor", 52, 52); th:SetPoint("TOPLEFT", 12, -12)
  Z.held = Ui.Text(top, "GameFontNormalLarge", "", "LEFT"); Z.held:SetPoint("TOPLEFT", 74, -14)
  Z.bonus = Ui.Text(top, "GameFontHighlightSmall", "", "LEFT"); Z.bonus:SetPoint("TOPLEFT", 74, -38); Z.bonus:SetWidth(334)
  Z.mastery = Ui.Text(top, "GameFontNormal", "", "LEFT"); Z.mastery:SetPoint("TOPLEFT", 14, -74); Z.mastery:SetWidth(396)
  Z.next = Ui.Text(top, "GameFontHighlightSmall", "", "LEFT"); Z.next:SetPoint("TOPLEFT", 14, -94); Z.next:SetWidth(396)
  Z.gain = Ui.Text(top, "GameFontNormal", "", "LEFT"); Z.gain:SetPoint("TOPLEFT", 14, -136); Z.gain:SetWidth(396)
  Z.close = Ui.Button(top, "Close the Season", 180, 24, function() Z.confirm:Open() end)
  Z.close:SetPoint("BOTTOMLEFT", 14, 12)
  Ui.Tip(Z.close, function(tt)
    tt:AddLine("Close the Season", 1, 0.82, 0)
    tt:AddLine("You get the Stars shown. Your Spoor, this Season's Spoor and your upgrades start over (from Lodge Mastery 2 the one-time upgrades stay). The Camp Cache is collected first.", 1, 1, 1, true)
    tt:AddLine("Stars, Lodge Mastery, the Journal, trophies, Patronage, leads and every daily limit stay as they are.", 0.8, 0.8, 0.8, true)
  end)
  local C = TCF.UI.PG.Overlay(page, { w = 420, h = 180, title = "Close the Season", dim = 0.5 })
  Z.confirm = C
  C.text = Ui.Text(C.content, "GameFontHighlight", "", "CENTER"); C.text:SetPoint("TOP", 0, -6); C.text:SetWidth(390)
  Z.yes = Ui.Button(C.content, "Close it", 130, 22, function()
    C:Close()
    local gain, why = TCF:HuntCloseSeason()
    if gain then
      TCF:PGSound("level", 1)
      local st = TCF:HuntState()
      TCF:Print(string.format("Season closed: +%s (%d in all). Lodge Mastery %d.", stars(gain), st.stars, st.mastery))
    elseif why == "gain" then TCF:Print("You need at least 1 new Star to close a Season.")
    elseif why then TCF:Print(why) end
    UIH.Refresh()
  end)
  Z.yes:SetPoint("BOTTOMRIGHT", C.content, "BOTTOM", -6, 6)
  local no = Ui.Button(C.content, "Not yet", 130, 22, function() C:Close() end)
  no:SetPoint("BOTTOMLEFT", C.content, "BOTTOM", 6, 6)
  C:SetScript("OnShow", function()
    local gain = H().SeasonGain(TCF)
    C.text:SetText(string.format("Close this Season for %s? Your Spoor and upgrades start over. Every Star is +5%% Spoor for good, and Stars raise your Lodge Mastery.", stars(gain)))
  end)
  -- the lists
  local function list(x, y, w, title, n)
    local p = Ui.Panel(page, w, 16 + 16 * n + 22, 0.9); p:SetPoint("TOPLEFT", x, y)
    local t = Ui.Text(p, "GameFontNormal", title, "LEFT"); t:SetPoint("TOPLEFT", 10, -8)
    p.rows = {}
    for i = 1, n do
      local fs = Ui.Text(p, "GameFontHighlightSmall", "", "LEFT"); fs:SetPoint("TOPLEFT", 10, -26 - (i - 1) * 16); fs:SetWidth(w - 20)
      if fs.SetWordWrap then fs:SetWordWrap(false) end
      p.rows[i] = fs
    end
    return p
  end
  Z.perks = list(0, -228, 420, "Lodge Mastery (kept for good)", #PERKS)
  Z.tiers = list(430, 0, 440, "Hunting Camp tiers (earned again each Season)", #H().TIERS)
  local tipP = CreateFrame("Frame", nil, page); tipP:SetAllPoints(Z.perks); tipP:EnableMouse(true)
  Ui.Tip(tipP, function(tt)
    tt:AddLine("Lodge Mastery", 1, 0.82, 0)
    tt:AddLine("Level L needs 3 x L x L Stars. From level 5 it also needs your rank with the Hide and Hunt Lodge: Journeyman for 5, Expert for 10, Artisan for 15 and Grand Master for 20. Hunts give that reputation.", 1, 1, 1, true)
    for _, p in ipairs(PERKS) do tt:AddLine(string.format("%d: %s", p[1], p[2]), 0.85, 0.85, 0.85, true) end
  end)
  local tipT = CreateFrame("Frame", nil, page); tipT:SetAllPoints(Z.tiers); tipT:EnableMouse(true)
  Ui.Tip(tipT, function(tt)
    tt:AddLine("Hunting Camp tiers", 1, 0.82, 0)
    tt:AddLine("Each tier opens more upgrades. Closing a Season starts the Spoor over, so the middle tiers are earned again (faster with every Star). The Pack and Elder Trails stand on Lodge Mastery.", 1, 1, 1, true)
    for _, t in ipairs(H().TIERS) do tt:AddLine(t.name .. ": " .. t.text, 0.85, 0.85, 0.85, true) end
  end)
  -- Lodge Patronage
  local pp = Ui.Panel(page, 440, 200, 0.9); pp:SetPoint("TOPLEFT", 430, -150)
  local pt = Ui.Text(pp, "GameFontNormal", "Lodge Patronage", "LEFT"); pt:SetPoint("TOPLEFT", 10, -8)
  Z.rp = Ui.Text(pp, "GameFontHighlightSmall", "", "RIGHT"); Z.rp:SetPoint("TOPRIGHT", -10, -10)
  Z.patrons = {}
  for i, p in ipairs(H().PATRONAGE) do
    local r = CreateFrame("Frame", nil, pp)
    r:SetSize(420, 38); r:SetPoint("TOPLEFT", 10, -28 - (i - 1) * 40)
    r.icon = tex(r, "ARTWORK", TCF.Icon(p.icon), 28, 28); r.icon:SetPoint("LEFT", 0, 0); r.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    r.name = Ui.Text(r, "GameFontHighlightSmall", p.name, "LEFT"); r.name:SetPoint("TOPLEFT", 36, -2); r.name:SetWidth(250)
    r.cost = Ui.Text(r, "GameFontDisableSmall", "", "LEFT"); r.cost:SetPoint("TOPLEFT", 36, -18); r.cost:SetWidth(250)
    r.buy = Ui.Button(r, "Buy", 90, 20, function()
      local ok, why = TCF:HuntBuyPatron(p.key)
      if ok then TCF:PGSound("loot", 2); TCF:Print(p.name .. " now stands in your Hunting Camp.") elseif why then TCF:Print(why) end
      UIH.Refresh()
    end)
    r.buy:SetPoint("RIGHT", -4, 0)
    r.p = p
    r:EnableMouse(true)
    Ui.Tip(r, function(tt)
      tt:AddLine(p.name, 1, 0.82, 0)
      tt:AddLine(p.text, 1, 1, 1, true)
      tt:AddLine(string.format("%s Renown points, from the Hall of Renown. A look for your camp only: it gives no power.", big(p.cost)), 0.8, 0.8, 0.8, true)
    end)
    Z.patrons[i] = r
  end
  Z.titles = Ui.Text(page, "GameFontHighlightSmall", "", "LEFT"); Z.titles:SetPoint("TOPLEFT", 430, -360); Z.titles:SetWidth(440)
end

local function refreshSeason()
  local Z = T.season
  local st = TCF:HuntState()
  local open = TCF:HuntOpen()
  Z.held:SetText(stars(st.stars))
  Z.bonus:SetText(string.format("+%d%% Spoor for good. Season %d.%s", floor(H().STAR_BONUS * 100 * st.stars + 0.5), st.seasons + 1,
    st.elderStars > 0 and string.format(" Elder Stars: %s.", big(st.elderStars)) or ""))
  Z.mastery:SetText(string.format("Lodge Mastery %d of %d", st.mastery, H().MASTERY_MAX))
  if st.mastery >= H().MASTERY_MAX then
    Z.next:SetText("The top of the Lodge. Every Star from here on is also an Elder Star.")
  else
    local L = st.mastery + 1
    local need = 3 * L * L
    local rankNeed
    for _, g in ipairs(H().MASTERY_RANK) do if L >= g[1] then rankNeed = g[2] end end
    local txt = "Next: " .. stars(need)
    if rankNeed then
      local r = TCF.GUILD_RANKS and TCF.GUILD_RANKS[rankNeed]
      local have = TCF.GuildRank and TCF:GuildRank("leatherworking") or 1
      txt = txt .. string.format(" and %s with the Hide and Hunt Lodge%s", r and r.name or ("rank " .. rankNeed), have >= rankNeed and " (you have it)" or "")
    end
    Z.next:SetText(txt .. ".")
  end
  local gain = H().SeasonGain(TCF)
  Z.gain:SetText(gain >= 1 and string.format("Closing now gives |cffffd100%s|r (from %s Spoor this Season).", stars(gain), big(st.season))
    or string.format("The first Star comes at %s Spoor this Season (you have %s).", big(H().SEASON_DIV), big(st.season)))
  local busy = H().active and not H().active.done
  Z.close:SetEnabled(open and gain >= 1 and not busy)
  for i, p in ipairs(PERKS) do
    local ok = st.mastery >= p[1]
    Z.perks.rows[i]:SetText(string.format("%s%d|r  %s", ok and "|cff66ff66" or "|cff888888", p[1], p[3] or p[2]))
  end
  for i, t in ipairs(H().TIERS) do
    local ok = H().TierOpen(TCF, st, i)
    Z.tiers.rows[i]:SetText(string.format("%s%s|r  %s", ok and "|cff66ff66" or "|cff888888", t.name, t.short or t.text))
  end
  local rp = TCF.RenownPoints and TCF:RenownPoints() or 0
  Z.rp:SetText(string.format("You have %s Renown points", big(rp)))
  for _, r in ipairs(Z.patrons) do
    local have = st.patron[r.p.key]
    r.cost:SetText(have and "|cff66ff66In your camp|r" or string.format("%s Renown points", big(r.p.cost)))
    setShown(r.buy, open and not have)
    r.buy:SetEnabled(rp >= r.p.cost)
  end
  Z.titles:SetText("Titles: Master of the Hunt (Lodge Mastery 20), the Huntmaster (all nine trophies, with 500 TapCoins), the Pale Stalker (all nine Albino trophies).")
end

---------------------------------------------------------------- hooks for UI_Hunt.lua
function UIH.BuildTabs(pages)
  buildCamp(pages.camp)
  buildJournal(pages.journal)
  buildSeason(pages.season)
end
function UIH.RefreshTab(key)
  if key == "camp" and T.camp then refreshCamp()
  elseif key == "journal" and T.journal then refreshJournal()
  elseif key == "season" and T.season then refreshSeason() end
end

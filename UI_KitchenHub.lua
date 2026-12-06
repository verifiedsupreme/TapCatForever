-- TapCatForever: Rush Hour at the Lion's Pride (1.8.0), the three tabs beside the shift: Upgrades
-- (Kitchen Stars upgrades and Signature Dishes), Regulars (the Regulars book and your Chef's Specials)
-- and Apron (the rank ladder, Hang Up the Apron and the Toque perks, the Night Crew, the kitchen's
-- look and your records). UI_Kitchen.lua builds the view and calls UIK.Hub.Build / UIK.Hub.Refresh.
local ADDON, TCF = ...
local floor, min, max = math.floor, math.min, math.max

local UIK = TCF.UI.KITCHEN
local Hub = {}
UIK.Hub = Hub
local function KD() return TCF.KITCHEN end
local function U() return TCF.UI end
local tex, setShown, add = UIK.tex, UIK.setShown, UIK.add
local big = UIK.Big
local GOLD, GREY, GREEN, PURPLE, RED = UIK.COLORS.gold, UIK.COLORS.grey, UIK.COLORS.green, UIK.COLORS.purple, UIK.COLORS.red

local P = {}   -- the pages' widgets
Hub.P = P

local function refreshAll()
  if UIK.view and UIK.view.tabKey then Hub.Refresh(UIK.view.tabKey) end
  if TCF.window and TCF.window.Refresh and TCF.window:IsShown() then TCF.window:Refresh() end
end

---------------------------------------------------------------- Upgrades
local function upgradeEffect(u, lvl, st)
  local k = u.key
  if k == "knives" then return string.format("x%.1f Kitchen Stars", 1.12 ^ lvl)
  elseif k == "benches" then return string.format("Customers wait %d%% longer", floor((1 / max(0.36, 1 - 0.08 * lvl) - 1) * 100 + 0.5))
  elseif k == "pot" then return string.format("Glow %.1f s, Perfect +%d%%", KD().GLOW + KD().GLOW_PER * lvl, lvl * 5)
  elseif k == "larder" then return ({ [0] = "Decoys look like the rest", "Pointed-at decoys turn red", "One decoy left", "No decoys, sorted shelf" })[min(3, lvl)]
  elseif k == "tipjar" then return string.format("x%.1f Kitchen Stars", 1.25 ^ lvl)
  elseif k == "bell" then return string.format("Combo cap %d", 10 + 2 * lvl)
  elseif k == "blanket" then return lvl >= 3 and "Fires: 3 clicks, then a Flambe" or string.format("Fires take %d clicks", max(3, 5 - lvl))
  elseif k == "burner" then return string.format("%d %s", 1 + min(2, lvl), lvl >= 1 and "pots" or "pot")
  elseif k == "crew" then
    if lvl < 1 then return "No crew yet" end
    return string.format("Every %d min, %d%% of a shift", floor(KD().CrewEvery(lvl) / 60 + 0.5), floor(KD().CrewQ(lvl) * 100 + 0.5))
  elseif k == "cellar" then return string.format("The crew works %d h while away", floor(KD().CellarSecs({ up = { cellar = lvl } }) / 3600 + 0.5))
  elseif k == "chalk" then return string.format("VIPs %d%%, x%.1f Kitchen Stars", floor((KD().VIP_CHANCE + KD().VIP_PER * lvl) * 100 + 0.5), 2 + 0.1 * lvl)
  elseif k == "grill" then return lvl < 1 and "No grill yet" or string.format("Grilled x%.1f Kitchen Stars", 3 + 0.5 * (lvl - 1))
  elseif k == "corner" then return string.format("Regulars %d%%, favourites x%.2f", floor((KD().REG_SHARE + KD().REG_PER * lvl) * 100 + 0.5), 1 + 0.03 * lvl)
  elseif k == "twodish" then return lvl >= 1 and "Two-dish tickets come" or "One dish a ticket"
  elseif k == "gilded" then return string.format("+%d%% Kitchen Stars", 2 * lvl) end
  return ""
end
Hub.UpgradeEffect = upgradeEffect

local function buildCard(parent, u)
  local Ui = U()
  local c = Ui.Panel(parent, 196, 86, 0.85)
  c.u = u
  c.icon = tex(c, "ARTWORK", TCF.Icon(u.icon), 32, 32); c.icon:SetPoint("TOPLEFT", 8, -8); c.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  c.name = Ui.Text(c, "GameFontNormal", u.name, "LEFT"); c.name:SetPoint("TOPLEFT", 46, -8); c.name:SetWidth(144)
  if c.name.SetWordWrap then c.name:SetWordWrap(false) end
  c.lvl = Ui.Text(c, "GameFontHighlightSmall", "", "LEFT"); c.lvl:SetPoint("TOPLEFT", 46, -26); c.lvl:SetWidth(144)
  c.eff = Ui.Text(c, "GameFontHighlightSmall", "", "LEFT"); c.eff:SetPoint("TOPLEFT", 8, -44); c.eff:SetWidth(182)
  c.eff:SetTextColor(0.85, 0.8, 0.65)
  if c.eff.SetWordWrap then c.eff:SetWordWrap(false) end
  c.buy = Ui.Button(c, "", 182, 20, function()
    local ok, why = TCF:KitchenBuy(u.key)
    if ok then TCF:PlaySound("buy") elseif why then TCF:Print(why) end
    refreshAll()
  end)
  c.buy:SetPoint("BOTTOMLEFT", 7, 6)
  Ui.Tip(c.buy, function(tt) Hub.UpgradeTip(tt, u) end)
  c:EnableMouse(true)
  Ui.Tip(c, function(tt) Hub.UpgradeTip(tt, u) end)
  return c
end
function Hub.UpgradeTip(tt, u)
  local st = TCF:KitchenState()
  local lvl = st.up[u.key] or 0
  tt:AddLine(u.name, 1, 0.82, 0)
  tt:AddLine(u.text, 1, 1, 1, true)
  tt:AddLine(string.format("Level %d of %s. Now: %s.", lvl, u.max >= 999 and "no limit" or tostring(u.max), upgradeEffect(u, lvl, st)), 0.8, 0.8, 0.8, true)
  local cost, why = TCF:KitchenUpCost(u.key, st)
  if cost then
    if lvl < u.max then tt:AddLine(string.format("Next level: %s.", upgradeEffect(u, lvl + 1, st)), 0.6, 1, 0.6, true) end
    tt:AddLine(string.format("Costs %s Kitchen Stars.", big(cost)), 1, 0.82, 0)
  end
  if why then tt:AddLine(why, 1, 0.4, 0.4, true) end
  if u.key == "crew" or u.key == "cellar" then tt:AddLine("Hang Up the Apron keeps half the crew and the cellar from 3 Toques.", 0.75, 0.75, 0.75, true)
  elseif u.key == "larder" or u.key == "burner" then tt:AddLine("Kept when you hang up the apron, from your first Toque.", 0.75, 0.75, 0.75, true) end
end

local function buildSigRow(parent, i, r)
  local Ui = U()
  local row = CreateFrame("Frame", nil, parent)
  row:SetSize(246, 28); row:SetPoint("TOPLEFT", 8, -46 - (i - 1) * 30)
  row.r = r
  row.icon = tex(row, "ARTWORK", TCF.Icon(r[3]), 22, 22); row.icon:SetPoint("LEFT", 0, 0); row.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  row.wall = tex(row, "OVERLAY", UIK.ART .. "star", 12, 12); row.wall:SetPoint("BOTTOMRIGHT", row.icon, "BOTTOMRIGHT", 3, -3)
  row.name = Ui.Text(row, "GameFontHighlightSmall", "", "LEFT"); row.name:SetPoint("LEFT", 28, 0); row.name:SetWidth(120)
  if row.name.SetWordWrap then row.name:SetWordWrap(false) end
  row.buy = Ui.Button(row, "", 92, 20, function()
    local ok, why = TCF:KitchenBuySig(r[1])
    if ok then TCF:PlaySound("buy") elseif why then TCF:Print(why) end
    refreshAll()
  end)
  row.buy:SetPoint("RIGHT", 0, 0)
  row:EnableMouse(true)
  local function tip(tt)
    local st = TCF:KitchenState()
    local lvl = st.sig[r[1]] or 0
    tt:AddLine("Signature: " .. r[2], 1, 0.82, 0)
    tt:AddLine("Each level makes this dish worth 5% more Kitchen Stars. From level 5 it comes up on tickets a quarter more often. At level 20 its plate goes up on the Signature Wall for good.", 1, 1, 1, true)
    tt:AddLine(string.format("Level %d of %d: x%.2f Kitchen Stars.", lvl, KD().SIG_MAX, 1.05 ^ lvl), 0.8, 0.8, 0.8)
    local cost, why = TCF:KitchenSigCost(r[1], st)
    if cost then tt:AddLine(string.format("Next level costs %s Kitchen Stars.", big(cost)), 1, 0.82, 0) end
    if why then tt:AddLine(why, 1, 0.4, 0.4, true) end
    tt:AddLine("Signatures start over when you hang up the apron. Plates on the wall stay.", 0.75, 0.75, 0.75, true)
  end
  U().Tip(row, tip); U().Tip(row.buy, tip)
  return row
end

local function buildUpgrades(page)
  local Ui = U()
  local W = {}
  P.upgrades = W
  W.cards = {}
  for i, u in ipairs(KD().UPGRADES) do
    local c = buildCard(page, u)
    c:SetPoint("TOPLEFT", ((i - 1) % 3) * 200, -floor((i - 1) / 3) * 90)
    W.cards[i] = c
  end
  local sig = Ui.Panel(page, 266, 456, 0.9)
  sig:SetPoint("TOPLEFT", 604, 0)
  W.sig = sig
  sig.title = Ui.Text(sig, "GameFontNormal", "Signature Dishes", "LEFT"); sig.title:SetPoint("TOPLEFT", 10, -8)
  sig.sub = Ui.Text(sig, "GameFontHighlightSmall", "", "LEFT"); sig.sub:SetPoint("TOPLEFT", 10, -26); sig.sub:SetWidth(246)
  sig.sub:SetTextColor(0.8, 0.8, 0.8)
  W.rows = {}
  for i, r in ipairs(TCF.COOK_RECIPES) do W.rows[i] = buildSigRow(sig, i, r) end
end

local function refreshUpgrades()
  local W = P.upgrades
  local st = TCF:KitchenState()
  for _, c in ipairs(W.cards) do
    local u = c.u
    local lvl = st.up[u.key] or 0
    local cost, why = TCF:KitchenUpCost(u.key, st)
    c.lvl:SetText(u.max >= 999 and string.format("Level %d", lvl) or string.format("Level %d / %d", lvl, u.max))
    c.eff:SetText(upgradeEffect(u, lvl, st))
    if not cost then
      c.buy:SetText("|cff20ff20Maxed|r"); c.buy:SetEnabled(false)
    elseif why then
      local need = u.rankAt and u.rankAt[lvl + 1] or u.rank
      c.buy:SetText(string.format("|cffaaaaaaRank %d (%s)|r", need, KD().RANKS[need].name)); c.buy:SetEnabled(false)
    else
      local can = st.stars >= cost
      c.buy:SetText(string.format("%s %s%s|r", UIK.StarIcon(12), can and "|cffffd100" or "|cffff5050", big(cost)))
      c.buy:SetEnabled(can)
    end
    local lockedRank = why and lvl == 0
    c.icon:SetDesaturated(lockedRank and true or false)
    c:SetAlpha(lockedRank and 0.7 or 1)
  end
  local rank = KD().RankOf(st.pts)
  W.sig.sub:SetText(rank >= KD().SIG_RANK and string.format("+5%% Kitchen Stars a level. On the wall: %d of %d.", KD().WallCount(st), #TCF.COOK_RECIPES)
    or "Open at kitchen rank 3 (Prep Cook).")
  local menu = {}
  for _, m in ipairs(TCF:KitchenMenu(st)) do menu[m.key] = true end
  local c = TCF:CookState()
  for _, row in ipairs(W.rows) do
    local r = row.r
    local known = menu[r[1]]
    local lvl = st.sig[r[1]] or 0
    row.icon:SetTexture(TCF.Icon((known or c.known[r[1]]) and r[3] or "INV_Misc_QuestionMark"))
    row.icon:SetDesaturated(not known)
    setShown(row.wall, st.wall[r[1]] and true or false)
    row.name:SetText(known and string.format("%s |cffaaaaaa%d|r", r[2], lvl) or (c.known[r[1]] and ("|cff888888" .. r[2] .. "|r") or "|cff888888???|r"))
    local cost, why = TCF:KitchenSigCost(r[1], st)
    if not cost then row.buy:SetText("|cff20ff20On the wall|r"); row.buy:SetEnabled(false)
    elseif why then
      local label = "Rank 3"
      if not known then
        local tier = KD().Tier(r)
        if not c.known[r[1]] then label = "Not learned"
        elseif tier >= 5 then label = string.format("At %d recipes", KD().FEAST)
        else label = string.format("At %d recipes", KD().DINNER) end
      end
      row.buy:SetText("|cffaaaaaa" .. label .. "|r"); row.buy:SetEnabled(false)
    else
      local can = st.stars >= cost
      row.buy:SetText(string.format("%s%s|r", can and "|cffffd100" or "|cffff5050", big(cost)))
      row.buy:SetEnabled(can)
    end
  end
end

---------------------------------------------------------------- Regulars
local function buildRegulars(page)
  local Ui = U()
  local W = { cards = {} }
  P.regulars = W
  for i, reg in ipairs(KD().REGULARS) do
    local c = Ui.Panel(page, 212, 112, 0.85)
    c:SetPoint("TOPLEFT", ((i - 1) % 4) * 216, -floor((i - 1) / 4) * 116)
    c.reg = reg
    c.face = tex(c, "ARTWORK", UIK.ART .. "faces", 40, 40); c.face:SetPoint("TOPLEFT", 8, -8); UIK.FaceCoords(c.face, reg.face)
    c.name = Ui.Text(c, "GameFontNormal", reg.name, "LEFT"); c.name:SetPoint("TOPLEFT", 54, -10); c.name:SetWidth(152)
    if c.name.SetWordWrap then c.name:SetWordWrap(false) end
    c.from = Ui.Text(c, "GameFontHighlightSmall", reg.from, "LEFT"); c.from:SetPoint("TOPLEFT", 54, -28); c.from:SetWidth(152)
    c.from:SetTextColor(0.75, 0.75, 0.75)
    if c.from.SetWordWrap then c.from:SetWordWrap(false) end
    c.dish = tex(c, "ARTWORK", nil, 22, 22); c.dish:SetPoint("TOPLEFT", 10, -56); c.dish:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    c.fav = Ui.Text(c, "GameFontHighlightSmall", "", "LEFT"); c.fav:SetPoint("TOPLEFT", 38, -60); c.fav:SetWidth(168)
    local pb = tex(c, "ARTWORK"); pb:SetSize(196, 10); pb:SetPoint("TOPLEFT", 8, -84); pb:SetColorTexture(0.1, 0.08, 0.06, 0.85)
    c.bar = tex(c, "OVERLAY", "Interface\\Buttons\\WHITE8X8"); c.bar:SetSize(192, 6); c.bar:SetPoint("LEFT", pb, "LEFT", 2, 0)
    c.prog = Ui.Text(c, "GameFontHighlightSmall", "", "CENTER"); c.prog:SetPoint("TOP", pb, "BOTTOM", 0, -2)
    c:EnableMouse(true)
    Ui.Tip(c, function(tt)
      local st = TCF:KitchenState()
      local n = st.regs[reg.key] or 0
      tt:AddLine(reg.name, 0.78, 0.55, 1)
      tt:AddLine(reg.from, 0.8, 0.8, 0.8)
      tt:AddLine(reg.line, 1, 1, 1, true)
      tt:AddLine(string.format("Favourite: %s. Served %d of %d.", UIK.DishName(reg.fav), min(n, KD().REG_GOAL), KD().REG_GOAL), 1, 0.82, 0, true)
      local off = KD().MenuWhy(TCF, reg.fav, st)
      if off then tt:AddLine("Not on your menu yet. " .. off, 1, 0.5, 0.4, true) end
      if st.gifts[reg.key] then tt:AddLine("Their gift is given. They still come back for more.", 0.45, 1, 0.45, true)
      else
        local _, long = KD().GiftPreview(TCF, reg)
        tt:AddLine("After 10 favourites they leave a gift: " .. long .. ".", 0.6, 1, 0.6, true)
      end
      tt:AddLine("Regulars come for 10% of tickets (more with Regulars' Corner) and mostly order their favourite when it's on your menu.", 0.75, 0.75, 0.75, true)
    end)
    W.cards[i] = c
  end
  -- Chef's Specials and recipe hints along the bottom
  local sp = Ui.Panel(page, 864, 80, 0.9)
  sp:SetPoint("TOPLEFT", 0, -352)
  W.sp = sp
  sp.title = Ui.Text(sp, "GameFontNormal", "Chef's Specials", "LEFT"); sp.title:SetPoint("TOPLEFT", 10, -8)
  sp.sub = Ui.Text(sp, "GameFontHighlightSmall", "", "LEFT"); sp.sub:SetPoint("TOPLEFT", 130, -10); sp.sub:SetWidth(720)
  sp.sub:SetTextColor(0.8, 0.8, 0.8)
  if sp.sub.SetWordWrap then sp.sub:SetWordWrap(false) end
  W.spBtns = {}
  for i = 1, 10 do
    local b = CreateFrame("Button", nil, sp)
    b:SetSize(34, 34); b:SetPoint("TOPLEFT", 10 + (i - 1) * 40, -32)
    b.tex = tex(b, "ARTWORK"); b.tex:SetAllPoints(); b.tex:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    b.glow = tex(b, "OVERLAY", UIK.KIT .. "ring"); b.glow:SetPoint("TOPLEFT", -8, 8); b.glow:SetPoint("BOTTOMRIGHT", 8, -8); b.glow:SetVertexColor(0.78, 0.55, 1); add(b.glow)
    b.count = Ui.Text(b, "NumberFontNormal", "", "RIGHT"); b.count:SetPoint("BOTTOMRIGHT", -1, 1)
    b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    b:SetScript("OnClick", function(self)
      if self.key and TCF:KitchenEatSpecial(self.key) then refreshAll() end
    end)
    Ui.Tip(b, function(tt, self)
      local r = self.key and TCF.COOK_BY_KEY[self.key]
      if not r then return end
      tt:AddLine("Chef's Special: " .. r[2], 0.78, 0.55, 1)
      tt:AddLine(string.format("+%d%% %s for %d minutes. Click to eat it.", floor(r[7] * 100 + 0.5), TCF.BUFF_TEXT[r[6]], r[8]), 1, 1, 1, true)
      tt:AddLine("Eating it replaces the dish you're under now (one Well Fed at a time). It costs no ingredients and sells for nothing.", 0.75, 0.75, 0.75, true)
    end)
    b:Hide()
    W.spBtns[i] = b
  end
  sp.none = Ui.Text(sp, "GameFontDisableSmall", "No Chef's Specials yet. A Perfect plate of a combat or XP dish in a Fresh shift sometimes becomes one, 3 a day.", "LEFT")
  sp.none:SetPoint("TOPLEFT", 10, -42); sp.none:SetWidth(420)
  sp.hints = Ui.Text(sp, "GameFontHighlightSmall", "", "LEFT"); sp.hints:SetPoint("TOPLEFT", 440, -32); sp.hints:SetWidth(414)
  sp.hints:SetTextColor(0.9, 0.85, 0.7)
  local hh = CreateFrame("Frame", nil, sp); hh:SetSize(414, 40); hh:SetPoint("TOPLEFT", 440, -30); hh:EnableMouse(true)
  Ui.Tip(hh, function(tt)
    local st = TCF:KitchenState()
    tt:AddLine("Recipe hints", 1, 0.82, 0)
    tt:AddLine("Some regulars tell you a recipe you don't know yet. Cook it in the Kitchen view of Cooking to learn it.", 1, 1, 1, true)
    local c = TCF:CookState()
    for _, r in ipairs(TCF.COOK_RECIPES) do
      if st.hints[r[1]] then
        local parts = {}
        for _, ing in ipairs(r[4]) do parts[#parts + 1] = UIK.MatName(ing) end
        tt:AddLine(string.format("%s: %s%s", r[2], table.concat(parts, " + "), c.known[r[1]] and " (learned)" or ""), c.known[r[1]] and 0.6 or 1, 1, c.known[r[1]] and 0.6 or 1, true)
      end
    end
  end)
end

local function refreshRegulars()
  local W = P.regulars
  local st = TCF:KitchenState()
  local menu = {}
  for _, m in ipairs(TCF:KitchenMenu(st)) do menu[m.key] = true end
  for _, c in ipairs(W.cards) do
    local reg = c.reg
    local n = st.regs[reg.key] or 0
    local done = st.gifts[reg.key]
    c.dish:SetTexture(UIK.DishIcon(reg.fav))
    c.dish:SetDesaturated(not menu[reg.fav])
    c.fav:SetText(string.format("%s%s|r", menu[reg.fav] and "|cffffffff" or "|cff888888", UIK.DishName(reg.fav)) .. (menu[reg.fav] and "" or " |cff888888(not on menu)|r"))
    c.bar:SetWidth(max(1, 192 * min(1, n / KD().REG_GOAL)))
    if done then c.bar:SetVertexColor(0.45, 1, 0.45) else c.bar:SetVertexColor(0.78, 0.55, 1) end
    c.prog:SetText(done and "|cff20ff20Gift given|r" or string.format("%d / %d, then %s", min(n, KD().REG_GOAL), KD().REG_GOAL, (KD().GiftPreview(TCF, reg))))
    c.face:SetDesaturated(n == 0)
  end
  local list = KD().Specials(TCF)
  local total = 0
  for i, b in ipairs(W.spBtns) do
    local s = list[i]
    if s then
      b.key = s.key; b.tex:SetTexture(UIK.DishIcon(s.key)); b.count:SetText(s.n > 1 and tostring(s.n) or ""); b:Show()
      total = total + s.n
    else b.key = nil; b:Hide() end
  end
  setShown(W.sp.none, #list == 0)
  W.sp.sub:SetText(string.format("Free dishes with their normal Well Fed. Today: %d of %d.", TCF:PGUsed(KD().KEY, "special", "day"), KD().SPECIAL_DAY))
  local nh = 0
  for _ in pairs(st.hints) do nh = nh + 1 end
  W.sp.hints:SetText(nh > 0 and string.format("Recipe hints from regulars: %d. Point here to read them.", nh)
    or string.format("Regulars book: %d of %d gifts. Some regulars leave recipe hints.", KD().BookCount(st), #KD().REGULARS))
end

---------------------------------------------------------------- Apron
local function toqueNextAt(st)
  local T = KD().Toques(st.lifeStars)
  return KD().TOQUE_DIV * 2 ^ ((T + 1) / KD().TOQUE_K)
end
Hub.ToqueNextAt = toqueNextAt

local function buildApron(page)
  local Ui = U()
  local W = {}
  P.apron = W
  -- the rank ladder
  local ladder = Ui.Panel(page, 284, 456, 0.9); ladder:SetPoint("TOPLEFT", 0, 0)
  local t1 = Ui.Text(ladder, "GameFontNormal", "Kitchen ranks", "LEFT"); t1:SetPoint("TOPLEFT", 10, -8)
  W.rankSub = Ui.Text(ladder, "GameFontHighlightSmall", "", "LEFT"); W.rankSub:SetPoint("TOPLEFT", 10, -26); W.rankSub:SetWidth(264)
  W.rankSub:SetTextColor(0.8, 0.8, 0.8)
  W.ranks = {}
  for i, row in ipairs(KD().RANKS) do
    local r = CreateFrame("Frame", nil, ladder); r:SetSize(264, 38); r:SetPoint("TOPLEFT", 10, -44 - (i - 1) * 40)
    r.hl = tex(r, "BACKGROUND"); r.hl:SetAllPoints(); r.hl:SetColorTexture(1, 0.82, 0.2, 0.12)
    r.name = Ui.Text(r, "GameFontNormalSmall", string.format("%d. %s", i, row.name), "LEFT"); r.name:SetPoint("TOPLEFT", 4, -3); r.name:SetWidth(180)
    r.pts = Ui.Text(r, "GameFontHighlightSmall", string.format("%d points", row.pts), "RIGHT"); r.pts:SetPoint("TOPRIGHT", -4, -3)
    r.opens = Ui.Text(r, "GameFontHighlightSmall", row.opens and ("Opens " .. (row.short or row.opens)) or "Where every chef starts", "LEFT")
    r.opens:SetPoint("TOPLEFT", 4, -18); r.opens:SetWidth(256); r.opens:SetTextColor(0.75, 0.75, 0.75)
    if r.opens.SetWordWrap then r.opens:SetWordWrap(false) end
    r:EnableMouse(true)
    Ui.Tip(r, function(tt)
      tt:AddLine(string.format("Rank %d: %s", i, row.name), 1, 0.82, 0)
      tt:AddLine(string.format("At %d rank points.", row.pts), 1, 1, 1)
      if row.opens then tt:AddLine("Opens " .. row.opens .. ".", 0.6, 1, 0.6, true) end
      if row.coins then tt:AddLine(string.format("%d TapCoins, once for the account.", row.coins), 1, 0.62, 0.25) end
      if row.cos then tt:AddLine("The " .. KD().COSMETICS[row.cos].name .. ", once for the account.", 0.78, 0.55, 1) end
      if row.title then tt:AddLine("The title " .. row.title .. ".", 0.78, 0.55, 1) end
    end)
    W.ranks[i] = r
  end
  -- Hang Up the Apron and the Toque perks
  local mid = Ui.Panel(page, 300, 456, 0.9); mid:SetPoint("TOPLEFT", 288, 0)
  local t2 = Ui.Text(mid, "GameFontNormal", "Hang Up the Apron", "LEFT"); t2:SetPoint("TOPLEFT", 10, -8)
  W.toques = Ui.Text(mid, "GameFontNormalLarge", "", "LEFT"); W.toques:SetPoint("TOPLEFT", 10, -28); W.toques:SetWidth(280)
  W.apronText = Ui.Text(mid, "GameFontHighlightSmall", "", "LEFT"); W.apronText:SetPoint("TOPLEFT", 10, -52); W.apronText:SetWidth(280)
  W.apron = Ui.Button(mid, "Hang Up the Apron", 280, 24, function()
    local ok, why = TCF:KitchenApronCan()
    if not ok then TCF:Print(why); return end
    W.confirmOpen()
  end)
  W.apron:SetPoint("TOPLEFT", 10, -110)
  Ui.Tip(W.apron, function(tt)
    local st = TCF:KitchenState()
    tt:AddLine("Hang Up the Apron", 1, 0.82, 0)
    tt:AddLine("Start a new run of your kitchen for Toques. Each Toque is +10% Kitchen Stars for good and opens perks.", 1, 1, 1, true)
    tt:AddLine("You lose: your Kitchen Stars, upgrades and Signature levels (perks keep some).", 1, 0.5, 0.4, true)
    tt:AddLine("You keep: your rank, medals, regulars, the Signature Wall, your kitchen's look and every reward.", 0.6, 1, 0.6, true)
    tt:AddLine(string.format("Toques = 6 x log2(lifetime Kitchen Stars / 1 million). Your lifetime: %s.", big(st.lifeStars)), 0.8, 0.8, 0.8, true)
    local ok, why = TCF:KitchenApronCan(st)
    if not ok then tt:AddLine(why, 1, 0.4, 0.4, true) end
  end)
  local t3 = Ui.Text(mid, "GameFontNormal", "Toque perks", "LEFT"); t3:SetPoint("TOPLEFT", 10, -144)
  W.perks = {}
  for i, pk in ipairs(KD().TOQUE_PERKS) do
    local r = CreateFrame("Frame", nil, mid); r:SetSize(280, 28); r:SetPoint("TOPLEFT", 10, -162 - (i - 1) * 29)
    r.icon = tex(r, "ARTWORK", UIK.ART .. "toque", 20, 20); r.icon:SetPoint("LEFT", 0, 0)
    r.name = Ui.Text(r, "GameFontNormalSmall", string.format("%d: %s", pk.n, pk.name), "LEFT"); r.name:SetPoint("TOPLEFT", 26, -1); r.name:SetWidth(250)
    r.text = Ui.Text(r, "GameFontHighlightSmall", pk.short or pk.text, "LEFT"); r.text:SetPoint("TOPLEFT", 26, -14); r.text:SetWidth(250)
    if r.text.SetWordWrap then r.text:SetWordWrap(false) end
    r:EnableMouse(true)
    Ui.Tip(r, function(tt)
      tt:AddLine(string.format("%s (%d Toques)", pk.name, pk.n), 1, 0.82, 0)
      tt:AddLine(pk.text, 1, 1, 1, true)
    end)
    W.perks[i] = { row = r, pk = pk }
  end
  -- the crew, the kitchen's look and the records
  local right = Ui.Panel(page, 278, 456, 0.9); right:SetPoint("TOPLEFT", 592, 0)
  local t4 = Ui.Text(right, "GameFontNormal", "The Night Crew", "LEFT"); t4:SetPoint("TOPLEFT", 10, -8)
  W.crew = Ui.Text(right, "GameFontHighlightSmall", "", "LEFT"); W.crew:SetPoint("TOPLEFT", 10, -26); W.crew:SetWidth(258)
  W.collect = Ui.Button(right, "Collect", 120, 20, function()
    local stars, shifts, gold = TCF:KitchenCollect()
    if stars > 0 then
      TCF:PlaySound("loot")
      TCF:Print(string.format("Your Night Crew made %s Kitchen Stars%s.", big(stars), (gold or 0) > 0 and string.format(" and %s Trade Gold in tips", TCF.GoldStr(gold)) or ""))
    end
    refreshAll()
  end)
  W.collect:SetPoint("TOPLEFT", 10, -84)
  Ui.Tip(W.collect, function(tt)
    tt:AddLine("Collect", 1, 0.82, 0)
    tt:AddLine("Take what the Night Crew made. They also hand it over whenever you open Rush Hour. When the cellar is full they wait for you.", 1, 1, 1, true)
    tt:AddLine(string.format("Each crew shift also tips %d seconds of your income, %d a day at most, inside the kitchen's daily tips.", KD().CREW_TIP, KD().CREW_TIP_DAY), 0.6, 1, 0.6, true)
  end)
  local t5 = Ui.Text(right, "GameFontNormal", "The kitchen's look", "LEFT"); t5:SetPoint("TOPLEFT", 10, -116)
  W.decor = {}
  for i, d in ipairs(KD().DECOR) do
    local r = CreateFrame("Frame", nil, right); r:SetSize(258, 18); r:SetPoint("TOPLEFT", 10, -134 - (i - 1) * 19)
    r.tick = tex(r, "ARTWORK", "Interface\\RaidFrame\\ReadyCheck-Ready", 14, 14); r.tick:SetPoint("LEFT", 0, 0)
    r.name = Ui.Text(r, "GameFontHighlightSmall", "", "LEFT"); r.name:SetPoint("LEFT", 18, 0); r.name:SetWidth(238)
    r:EnableMouse(true)
    Ui.Tip(r, function(tt)
      tt:AddLine(d.name, 1, 0.82, 0)
      tt:AddLine(d.text, 1, 1, 1, true)
      tt:AddLine(string.format("At %s Kitchen Stars ever%s. Your kitchen keeps it for good.", big(d.life), d.toques and string.format(" or %d Toques", d.toques) or ""), 0.8, 0.8, 0.8, true)
    end)
    W.decor[i] = { row = r, d = d }
  end
  local t6 = Ui.Text(right, "GameFontNormal", "Records", "LEFT"); t6:SetPoint("TOPLEFT", 10, -258)
  W.stats = Ui.Text(right, "GameFontHighlightSmall", "", "LEFT"); W.stats:SetPoint("TOPLEFT", 10, -276); W.stats:SetWidth(258)
  if W.stats.SetSpacing then W.stats:SetSpacing(2) end
  -- the confirm card
  local O = TCF.UI.PG.Overlay(page, { w = 440, h = 230, title = "Hang Up the Apron?", dim = 0.55 })
  W.confirm = O
  O.text = Ui.Text(O.content, "GameFontHighlight", "", "CENTER"); O.text:SetPoint("TOP", 0, -4); O.text:SetWidth(410)
  O.yes = Ui.Button(O.content, "Hang it up", 130, 22, function()
    local gain, why = TCF:KitchenApron()
    O:Close()
    if gain then
      TCF:PlaySound("level")
      TCF:Print(string.format("You hung up your apron at the Lion's Pride: +%d %s. You now have %d.", gain, gain == 1 and "Toque" or "Toques", TCF:KitchenState().toques))
      -- what the new Toques reached (the first Toque's TapCoins, titles)
      for _, l in ipairs(type(why) == "table" and why or {}) do
        local c = l.color or GOLD
        TCF:Print(string.format("  |cff%02x%02x%02x%s|r", floor(c[1] * 255), floor(c[2] * 255), floor(c[3] * 255), tostring(l.text)), true)
      end
      if UIK.NewShift then UIK.NewShift() end
    elseif why then TCF:Print(why) end
    refreshAll()
  end)
  O.yes:SetPoint("BOTTOMRIGHT", O.content, "BOTTOM", -6, 6)
  O.no = Ui.Button(O.content, "Not yet", 130, 22, function() O:Close() end)
  O.no:SetPoint("BOTTOMLEFT", O.content, "BOTTOM", 6, 6)
  W.confirmOpen = function()
    local st = TCF:KitchenState()
    local gain = TCF:KitchenToquesGain(st)
    local T = st.toques + gain
    local keep = {}
    if T >= 1 then keep[#keep + 1] = "the Labelled Larder and the Second Burner" end
    if T >= 3 then keep[#keep + 1] = "half the Night Crew and the Walk-in Cellar" end
    local start = T >= 6 and string.format(" The new run starts with %s Kitchen Stars.", big(min(1e6, 1000 * T))) or ""
    O.text:SetText(string.format("You get |cffffd100%d %s|r (%d in all, +%d%% Kitchen Stars).\n\nYour Kitchen Stars, upgrades and Signature levels start over%s.%s\n\nYour rank, medals, regulars and rewards stay.",
      gain, gain == 1 and "Toque" or "Toques", T, T * 10, #keep > 0 and (", but you keep " .. table.concat(keep, " and ")) or "", start))
    O:Open()
  end
end

local function refreshApron()
  local W = P.apron
  local st = TCF:KitchenState()
  local rank = KD().RankOf(st.pts)
  W.rankSub:SetText(string.format("You have %d rank points. Today: %d of %d.", st.pts, TCF:PGUsed(KD().KEY, "medal", "day"), KD().MEDAL_DAY))
  for i, r in ipairs(W.ranks) do
    setShown(r.hl, i == rank)
    local got = i <= rank
    r.name:SetTextColor(got and 1 or 0.6, got and 0.82 or 0.6, got and 0 or 0.6)
  end
  local gain = TCF:KitchenToquesGain(st)
  W.toques:SetText(string.format("%s %d %s", UIK.ToqueIcon(20), st.toques, st.toques == 1 and "Toque" or "Toques"))
  local nextAt = toqueNextAt(st)
  W.apronText:SetText(string.format("+%d%% Kitchen Stars for good. Hanging up now: |cffffd100+%d|r.\nNext Toque at %s Kitchen Stars ever (you have %s).%s",
    st.toques * 10, gain, big(nextAt), big(st.lifeStars), st.aprons > 0 and string.format("\nAprons hung up: %d.", st.aprons) or ""))
  local ok = TCF:KitchenApronCan(st)
  W.apron:SetEnabled(ok and true or false)
  for _, p in ipairs(W.perks) do
    local got = st.toques >= p.pk.n
    p.row.icon:SetDesaturated(not got)
    p.row.name:SetTextColor(got and 1 or 0.6, got and 0.82 or 0.6, got and 0 or 0.6)
    p.row.text:SetTextColor(got and 1 or 0.55, got and 1 or 0.55, got and 1 or 0.55)
  end
  -- the crew
  local lvl = st.up.crew or 0
  if lvl < 1 then
    W.crew:SetText(rank >= 4 and "Hire the Night Crew in the Upgrades tab. They work shifts while you're away." or "The Night Crew can be hired from kitchen rank 4 (Line Cook).")
    W.collect:Hide()
  else
    local cart = TCF:PGIdleCart(KD().KEY)
    local per = KD().CrewShiftStars(TCF, st)
    local rate = TCF:PGIdleRate(KD().KEY)
    local lines = {
      string.format("Level %d: a shift every %d minutes, %s Kitchen Stars each.", lvl, floor(KD().CrewEvery(lvl) / 60 + 0.5), big(per)),
      string.format("Waiting: %s of %s%s.", big(cart.amt), big(rate * KD().CellarSecs(st)), cart.full and " |cffff8040(the cellar is full)|r" or ""),
    }
    if per <= 0 then lines[2] = "They learn from your best shifts: work a shift first." end
    W.crew:SetText(table.concat(lines, "\n"))
    W.collect:Show(); W.collect:SetEnabled(cart.amt >= 1)
  end
  for _, p in ipairs(W.decor) do
    local on = KD().DecorOn(st, p.d)
    setShown(p.row.tick, on)
    p.row.name:SetText(on and p.d.name or string.format("|cff888888%s (%s Stars ever)|r", p.d.name, big(p.d.life)))
  end
  local m = st.medals
  W.stats:SetText(table.concat({
    string.format("Shifts worked: %s", big(st.shifts)),
    string.format("Dishes served: %s, %s Perfect", big(st.served), big(st.perfects)),
    string.format("Best score: %d. Best combo: %d.", st.bestScore, st.bestCombo),
    string.format("Medals: |cffffd100%d Gold|r, |cffd1e0f5%d Silver|r, |cffeb9952%d Bronze|r", m.gold or 0, m.silver or 0, m.bronze or 0),
    string.format("Regulars book: %d of %d. Signature Wall: %d of %d.", KD().BookCount(st), #KD().REGULARS, KD().WallCount(st), #TCF.COOK_RECIPES),
    string.format("Kitchen Stars ever: %s", big(st.lifeStars)),
  }, "\n"))
end

---------------------------------------------------------------- hooks
function Hub.Build(view)
  buildUpgrades(view.pages.upgrades)
  buildRegulars(view.pages.regulars)
  buildApron(view.pages.apron)
end
function Hub.Refresh(k)
  if k == "upgrades" and P.upgrades then refreshUpgrades()
  elseif k == "regulars" and P.regulars then refreshRegulars()
  elseif k == "apron" and P.apron then refreshApron() end
end

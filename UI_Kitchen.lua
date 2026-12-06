-- TapCatForever: Rush Hour at the Lion's Pride (1.8.0), the Cooking mini-game's screen. A takeover view
-- (the shared scene kit, UI_ProfGames.lua) with four tabs: Kitchen (the shift), Upgrades, Regulars and
-- Apron. This file draws the shift, the side panel and the Professions page buttons; UI_KitchenHub.lua
-- draws the other three tabs. The rules are Kitchen.lua, the numbers KitchenData.lua. Every texture is
-- made once (pools); nothing is created while a shift runs.
--
-- The kitchen (640 x 456): the ticket rail along the top (4 tickets), the stove in the middle (1 to 3
-- pots and, from rank 5, the grill), the larder shelf along the bottom (10 crates) and the pass on the
-- right (the plate in your paw and 2 more waiting).
--
-- API (TCF.UI.KITCHEN, called UIK)
--   UIK.Open(tab)      opens the view (tab: "play", "upgrades", "regulars", "apron")
--   UIK.view           the takeover, once built   UIK.S   the Kitchen scene's state (tests)
--   UIK.Step(dt)       one logic step of the shift on screen (the Driver calls it 60 times a second)
--   UIK.Begin()        rings the bell (the shift on screen starts)
--   UIK.HeaderButton(page, win, anchor) -> button   (the Professions page header)
--   TCF.UI.KitchenCookAttach(cookView, win) / TCF.UI.KitchenCookRefresh()   (the Cooking view's button)
local ADDON, TCF = ...
local floor, min, max, abs = math.floor, math.min, math.max, math.abs
local sin, cos, pi = math.sin, math.cos, math.pi
local random = math.random

TCF.UI = TCF.UI or {}
local UIK = TCF.UI.KITCHEN or {}
TCF.UI.KITCHEN = UIK
local ART = TCF.ART_PATH .. "kitchen\\"
UIK.ART = ART
local KIT = TCF.ART_PATH .. "profgames\\"
UIK.KIT = KIT

local GOLD, GREY, WHITE, GREEN, BLUE, PURPLE, RED, ORANGE = { 1, 0.82, 0.2 }, { 0.7, 0.7, 0.7 }, { 1, 1, 1 }, { 0.45, 1, 0.45 },
  { 0.55, 0.8, 1 }, { 0.78, 0.55, 1 }, { 1, 0.4, 0.35 }, { 1, 0.62, 0.25 }
local INK = { 0.27, 0.17, 0.1 }
local FW, FH = 640, 456          -- the kitchen field
local SIDE_W = 222
local TICKET_W, TICKET_H = 150, 136
local POT_Y = 246
local POT_X = { { 210 }, { 140, 300 }, { 92, 230, 368 } }
local GRILL_X, GRILL_Y = 560, 232
local PASS_X, PASS_Y = { 540, 596 }, 328
local PAW_X, PAW_Y = 568, 398
local SHELF_Y = 382
local BAR_W = 96
UIK.TABS = {
  { key = "play", name = "Kitchen", tip = "Run a 75 second shift: cook what the tickets ask for and serve it while it's hot. Fresh shifts also pay Trade Gold tips." },
  { key = "upgrades", name = "Upgrades", tip = "Spend Kitchen Stars on upgrades and Signature Dishes." },
  { key = "regulars", name = "Regulars", tip = "The 12 regulars of the Lion's Pride, their favourite dishes and their gifts, and your Chef's Specials." },
  { key = "apron", name = "Apron", tip = "Your kitchen rank, the Night Crew, Hang Up the Apron for Toques, and your kitchen's look." },
}

local function KD() return TCF.KITCHEN end
local function U() return TCF.UI end
local function big(n) return TCF.FormatBig and TCF.FormatBig(floor(n or 0)) or tostring(floor(n or 0)) end
local function hex(c) return string.format("|cff%02x%02x%02x", floor(c[1] * 255), floor(c[2] * 255), floor(c[3] * 255)) end
local function icon(path, size) return "|T" .. path .. ":" .. (size or 14) .. ":" .. (size or 14) .. "|t" end
UIK.StarIcon = function(size) return icon(ART .. "star", size) end
UIK.ToqueIcon = function(size) return icon(ART .. "toque", size) end
UIK.Big, UIK.Hex = big, hex
UIK.COLORS = { gold = GOLD, grey = GREY, white = WHITE, green = GREEN, blue = BLUE, purple = PURPLE, red = RED, orange = ORANGE }
local HEX_GOLD, HEX_GREY = hex(GOLD), hex(GREY)
-- made once for the per-frame drawing (no tables built while a shift runs)
local FX_PERFECT = { color = { 1, 0.9, 0.4 } }
local FX_SMOKE = { color = { 0.35, 0.33, 0.32 }, power = 0.6 }
local FX_STEAM = { power = 0.5, size = 0.8 }
local FX_CHIPS = { color = { 0.85, 0.7, 0.45 }, power = 0.6, size = 0.7 }
local FX_COINS = { power = 0.7 }
local FX_FAV = { color = PURPLE }
local FX_FIREOUT = { color = { 0.7, 0.85, 1 } }

---------------------------------------------------------------- small widgets
local function tex(parent, layer, path, w, h)
  local t = parent:CreateTexture(nil, layer or "ARTWORK")
  if path then t:SetTexture(path) end
  if w then t:SetSize(w, h or w) end
  return t
end
-- a frame's or texture's centre at (x, y) from the top left of a frame (y down)
local function at(t, x, y, rel)
  t:ClearAllPoints(); t:SetPoint("CENTER", rel or t:GetParent(), "TOPLEFT", x, -y)
end
local function setShown(f, on) if on then f:Show() else f:Hide() end end
local function add(t) if t.SetBlendMode then t:SetBlendMode("ADD") end end
local function level(f, parent, plus)
  if f.SetFrameLevel and parent.GetFrameLevel and parent:GetFrameLevel() then f:SetFrameLevel(parent:GetFrameLevel() + plus) end
end
UIK.tex, UIK.at, UIK.setShown, UIK.add, UIK.level = tex, at, setShown, add, level

local function matName(k) local m = TCF.MAT_BY_KEY[k]; return m and m.name or tostring(k) end
local function matIcon(k) local m = TCF.MAT_BY_KEY[k]; return TCF.Icon(m and m.icon or "INV_Misc_QuestionMark") end
local function dishName(k) local r = TCF.COOK_BY_KEY[k]; return r and r[2] or tostring(k) end
local function dishIcon(k) local r = TCF.COOK_BY_KEY[k]; return TCF.Icon(r and r[3] or "INV_Misc_Food_15") end
UIK.DishName, UIK.DishIcon, UIK.MatName, UIK.MatIcon = dishName, dishIcon, matName, matIcon
-- the face sheet: 16 cat faces across, 2 rows (1-8 walk-ins, 9-20 the regulars)
local function faceCoords(t, f)
  f = max(1, min(32, floor(f or 1))) - 1
  local c, r = f % 16, floor(f / 16)
  t:SetTexCoord(c / 16, (c + 1) / 16, r / 2, (r + 1) / 2)
end
UIK.FaceCoords = faceCoords

local S
local view

local function locked() return S and S.sh and S.sh.begun and not S.sh.done end
UIK.LockedShift = locked

---------------------------------------------------------------- a new shift
-- what a shift not begun yet was made from: when it changes (an upgrade, a Signature, a rank, the
-- Dragonbreath switch) the next shift is made again, so it always has everything you own
local function makeKey()
  local st = TCF:KitchenState()
  local parts = { tostring(KD().Cls(TCF)), tostring(TCF:KitchenOpen()), tostring(KD().RankOf(st.pts)), tostring(st.hard), tostring(KD().KnownCount(TCF)) }
  for _, u in ipairs(KD().UPGRADES) do parts[#parts + 1] = tostring(st.up[u.key] or 0) end
  local sig = 0
  for _, v in pairs(st.sig) do sig = sig + v end
  parts[#parts + 1] = tostring(sig)
  return table.concat(parts, ",")
end

local refreshStart
local function newShift()
  if not S then return end
  if locked() then return end
  local st = TCF:KitchenState()
  local sh, why = TCF:KitchenNewShift({ hard = st.hard })
  S.sh, S.why, S.res = sh, why, nil
  S.cls = KD().Cls(TCF)
  S.key = sh and makeKey() or nil
  S.tx, S.flash, S.pop = {}, {}, {}
  S.parts:Clear(); S.floats:Clear()
  S.result:Hide(); S.stamp:Hide()
  for _, f in ipairs(S.tk) do f.id = nil; f:Hide() end
  for _, s in ipairs(S.shelf) do s.key = nil end
  UIK.DrawStove()
  UIK.RefreshSide()
  refreshStart()
end
UIK.NewShift = function() newShift() end
local function stale()
  local sh = S and S.sh
  if not sh then return TCF:KitchenOpen() end
  if sh.done then return true end
  if sh.begun or sh.free then return false end
  return makeKey() ~= S.key
end
UIK.ShiftStale = stale

-- the stove's still parts: how many pots, the grill, the kitchen's look (decor)
function UIK.DrawStove()
  local sh = S.sh
  local n = sh and #sh.pots or 1
  local xs = POT_X[max(1, min(3, n))]
  for i, p in ipairs(S.pots) do
    setShown(p.root, sh and i <= n)
    if xs[i] then at(p.root, xs[i], POT_Y, S.field) end
  end
  setShown(S.grill.root, sh and sh.cfg.grill)
  local st = TCF:KitchenState()
  for _, d in ipairs(KD().DECOR) do
    local t = S.decor[d.key]
    if t then setShown(t, KD().DecorOn(st, d)) end
  end
  -- Dragonbreath Hour: the kitchen runs hot
  local hard = sh and sh.cfg.hard
  if hard then S.bg:SetVertexColor(1, 0.78, 0.62) else S.bg:SetVertexColor(1, 1, 1) end
  setShown(S.heat, hard)
end

---------------------------------------------------------------- events of the shift
local function ticketXY(slot) return 6 + (slot - 1) * 158 + TICKET_W / 2, 6 + TICKET_H / 2 end
local function potXY(i)
  local sh = S.sh
  local xs = POT_X[max(1, min(3, sh and #sh.pots or 1))]
  return xs[i] or 200, POT_Y
end
local function float(text, x, y, col, bigText) S.floats:Add(text, x, y, col, bigText) end

local function finish()
  local sh = S.sh
  local res = TCF:KitchenFinish(sh)
  S.res = res
  if not res then return end
  local m = res.medal
  S.parts:Emit(FW / 2, 200, 22, "sparkle", { color = m.color })
  if (res.gold or 0) > 0 then S.parts:Emit(PAW_X, PAW_Y, 16, "coins", FX_COINS) end
  if m.pts > 0 then
    S.stamp:Play({ key = m.key, name = m.name, word = res.free and "practice" or "medal", color = m.color }, S.resParts)
    if m.key == "gold" then TCF:PGSound("level", 1) else TCF:PGSound("loot", 2) end
  else TCF:PGSound("click", 2) end
  UIK.ShowResult(res)
  UIK.RefreshSide()
end
UIK.Finish = function() if S and S.sh and S.sh.begun and not S.sh.paid then S.sh.done = true; finish() end end

local function events()
  local sh = S.sh
  local ev = sh.ev
  for i = 1, #ev do
    local e = ev[i]
    local k = e.kind
    if k == "ticket" then
      S.tx[e.ticket.id] = FW + 40
      TCF:PGSound("click", 3)
    elseif k == "walkout" then
      local x, y = ticketXY(e.slot)
      float("Walked out", x, y + 30, RED)
      S.parts:Emit(x, y + 40, 8, "dust", FX_SMOKE)
      S.shake:Kick(3, 0.2)
    elseif k == "add" then
      local x, y = potXY(e.pot)
      S.parts:Emit(x, y - 30, 5, "drops", FX_STEAM)
      S.pop[e.pot] = 0.18
      TCF:PGSound("click", 6)
    elseif k == "remove" then
      local x, y = potXY(e.pot)
      S.parts:Emit(x, y - 40, 4, "chips", FX_CHIPS)
    elseif k == "full" then
      local many = (e.pots or 1) > 1
      local text = many and "Every pot is full" or "The pot is full"
      if e.busy then text = many and "Every pot is cooking a dish" or "The pot is cooking a dish" end
      float(text, FW / 2 - 70, SHELF_Y - 30, GREY)
    elseif k == "glow" then
      local x, y = potXY(e.pot)
      S.parts:Emit(x, y - 10, 10, "sparkle", FX_PERFECT)
    elseif k == "burn" then
      local x, y = potXY(e.pot)
      S.parts:Emit(x, y - 20, 14, "dust", FX_SMOKE)
      float("Burnt", x, y - 50, ORANGE)
      S.shake:Kick(2, 0.15)
    elseif k == "fire" then
      local x, y = potXY(e.pot)
      S.parts:Emit(x, y - 20, 16, "embers")
      float("Fire, click it out", x, y - 60, RED, true)
      S.shake:Kick(5, 0.3)
      TCF:PGSound("rare", 1)
    elseif k == "firehit" then
      local x, y = potXY(e.pot)
      S.parts:Emit(x, y - 20, 6, "steam", FX_STEAM)
    elseif k == "fireout" then
      local x, y = potXY(e.pot)
      S.parts:Emit(x, y - 10, 1, "ring", FX_FIREOUT)
      S.parts:Emit(x, y - 20, 14, "steam")
      float(e.flambe and "Fire out: a Flambe plate" or "Fire out", x, y - 60, e.flambe and GOLD or BLUE)
      TCF:PGSound("click", 3)
    elseif k == "scorch" then
      local x, y = potXY(e.pot)
      float("The pot is scorched", x, y - 40, RED)
      S.parts:Emit(x, y - 10, 12, "dust", FX_SMOKE)
    elseif k == "plate" then
      local x, y = potXY(e.pot)
      if e.perfect then
        S.parts:Emit(x, y - 20, 1, "ring", FX_PERFECT)
        S.parts:Emit(x, y - 20, 16, "sparkle", FX_PERFECT)
        float("Perfect", x, y - 70, GOLD, true)
        TCF:PGSound("loot", 3)
      else
        S.parts:Emit(x, y - 20, 6, "sparkle")
        TCF:PGSound("click", 6)
      end
      S.pawPop = 0.2
    elseif k == "drop" then
      float("A plate slid off the pass", PASS_X[2], PASS_Y - 30, RED)
      S.parts:Emit(PASS_X[2], PASS_Y, 8, "chips", FX_CHIPS)
    elseif k == "swap" then
      S.pawPop = 0.15
      TCF:PGSound("click", 6)
    elseif k == "ongrill" then
      S.parts:Emit(GRILL_X, GRILL_Y, 8, "embers")
      TCF:PGSound("click", 6)
    elseif k == "flip" then
      S.parts:Emit(GRILL_X, GRILL_Y, 12, "sparks")
      float("Grilled", GRILL_X, GRILL_Y - 50, GOLD)
      S.pawPop = 0.2
    elseif k == "scorched" then
      S.parts:Emit(GRILL_X, GRILL_Y, 8, "dust", FX_SMOKE)
      float("Grilled, not Perfect", GRILL_X, GRILL_Y - 50, ORANGE)
    elseif k == "charred" then
      S.parts:Emit(GRILL_X, GRILL_Y, 14, "dust", FX_SMOKE)
      float("Charred", GRILL_X, GRILL_Y - 50, RED)
    elseif k == "wrong" then
      local x, y = ticketXY(e.slot)
      S.flash[e.ticket.id] = 0.45
      float(e.grill and "They wanted it grilled" or "Not what they ordered", x, y + 20, RED)
      S.parts:Emit(PAW_X, PAW_Y, 8, "chips", FX_CHIPS)
      S.shake:Kick(4, 0.25)
    elseif k == "serve" then
      local x, y = ticketXY(e.slot)
      S.parts:Emit(x, y, 1, "ring", e.perfect and FX_PERFECT or nil)
      S.parts:Emit(x, y, e.whole and 14 or 6, "coins", FX_COINS)
      if e.fav then S.parts:Emit(x, y - 30, 8, "sparkle", FX_FAV) end
      float(string.format("+%d", floor(e.pts + 0.5)), x, y - 10, e.perfect and GOLD or WHITE, e.perfect)
      float(string.format("+%s Stars", big(e.stars)), x, y + 14, GOLD)
      if e.flambe then float("Flambe", x, y + 36, ORANGE, true) end
      if sh.combo >= 5 and sh.combo % 5 == 0 then S.banner:Play(string.format("Combo %d", sh.combo), "Keep the plates coming", GOLD) end
      TCF:PGSound(e.perfect and "loot" or "buy", 3)
    elseif k == "begin" then
      local title = sh.free and "Free practice shift" or (sh.fresh and "Fresh shift" or "Practice shift")
      local sub = sh.free and "Nothing is paid, it's just to see how it feels"
        or (sh.cfg.hard and "Dragonbreath Hour: twice the fires, half the patience"
        or (sh.fresh and "Tips in Trade Gold, Kitchen Stars and medals" or "Kitchen Stars and medals, 10% tips"))
      S.banner:Play(title, sub, sh.fresh and GOLD or WHITE)
    end
  end
  for i = #ev, 1, -1 do ev[i] = nil end
end

function UIK.Step(dt)
  if not (S and S.sh) then return end
  local sh = S.sh
  if sh.paid then return end
  if sh.begun and not sh.done then sh:Step(dt) end
  if #sh.ev > 0 then events() end
  if sh.done and not sh.paid then finish() end
end

local function begin()
  local sh = S and S.sh
  if not sh or sh.begun or sh.done then return end
  -- a shift waiting for the bell was made for the cat played then: another cat (or new upgrades)
  -- gets a shift of its own first
  if sh.cls ~= KD().Cls(TCF) or stale() then
    UIK.Refresh()
    sh = S.sh
    if not sh or sh.begun or sh.done or sh.cls ~= KD().Cls(TCF) or S.locked:IsOpen() then return end
  end
  if not TCF:KitchenBegin(sh) and not sh.begun then return end
  S.start:Hide()
  S.parts:Emit(FW / 2, POT_Y, 1, "ring")
  TCF:PGSound("click", 2)
  if #sh.ev > 0 then events() end
  UIK.RefreshSide()
end
UIK.Begin = begin

---------------------------------------------------------------- drawing, every frame
local function needsDish(t, d)
  if not (t and d) then return false end
  for j, k in ipairs(t.parts) do
    if not t.done[j] and k == d.key then return true end
  end
  return false
end

local function drawTicketContent(f, t)
  f.id = t.id
  f.doneKey = nil
  faceCoords(f.face, t.face)
  local reg = t.reg and KD().REGULAR_BY_KEY[t.reg]
  f.who:SetText(reg and reg.name or t.who)
  if reg then f.who:SetTextColor(0.5, 0.2, 0.7) else f.who:SetTextColor(INK[1], INK[2], INK[3]) end
  setShown(f.vip, t.vip)
  setShown(f.grillMark, t.grilled)
  setShown(f.grillText, t.grilled)
  setShown(f.heart, reg ~= nil)
  for j = 1, 2 do
    local row = f.rows[j]
    local k = t.parts[j]
    setShown(row.root, k ~= nil)
    if k then
      local r = TCF.COOK_BY_KEY[k]
      row.icon:SetTexture(dishIcon(k))
      row.name:SetText(KD().TICKET_NAME[k] or dishName(k))
      for n = 1, 3 do
        local ing = r and r[4][n]
        setShown(row.ings[n], ing ~= nil)
        if ing then row.ings[n]:SetTexture(matIcon(ing)) end
      end
    end
  end
end

local function renderTickets(e)
  local sh = S.sh
  local paw = sh and sh.paw
  for i, f in ipairs(S.tk) do
    local t = sh and sh.begun and sh.tickets[i]
    if t then
      if f.id ~= t.id then drawTicketContent(f, t) end
      local tx = 6 + (i - 1) * 158
      local x = S.tx[t.id] or tx
      if x ~= tx then
        x = x + (tx - x) * min(1, e * 12)
        if abs(x - tx) < 0.5 then x = tx end
        S.tx[t.id] = x
      end
      local fl = S.flash[t.id]
      local dx = 0
      if fl then
        fl = fl - e
        if fl <= 0 then S.flash[t.id] = nil; f.paper:SetVertexColor(1, 1, 1)
        else S.flash[t.id] = fl; dx = sin(fl * 60) * 4; f.paper:SetVertexColor(1, 0.6, 0.55) end
      end
      f:ClearAllPoints(); f:SetPoint("TOPLEFT", S.rail, "TOPLEFT", x + dx, -6)
      -- the served parts get a tick
      local dk = (t.done[1] and 1 or 0) + (t.done[2] and 2 or 0)
      if f.doneKey ~= dk then
        f.doneKey = dk
        for j = 1, 2 do
          local row = f.rows[j]
          setShown(row.tick, t.done[j] and true or false)
          row.root:SetAlpha(t.done[j] and 0.45 or 1)
        end
      end
      -- patience
      local frac = max(0, min(1, t.pat / t.patMax))
      f.pat:SetWidth(max(1, (TICKET_W - 20) * frac))
      if frac > 0.5 then f.pat:SetVertexColor(0.45, 0.85, 0.35) elseif frac > 0.25 then f.pat:SetVertexColor(0.95, 0.8, 0.25)
      else f.pat:SetVertexColor(0.95, 0.35, 0.25) end
      -- the plate in your paw: the tickets that want it glow (orange: it wants the grill first)
      if needsDish(t, paw) then
        f.glow:Show()
        if t.grilled and not paw.grilled then f.glow:SetVertexColor(1, 0.55, 0.2) else f.glow:SetVertexColor(0.45, 1, 0.45) end
        f.glow:SetAlpha(0.55 + 0.25 * sin(S.clock * 6))
      else f.glow:Hide() end
      if not f:IsShown() then f:Show() end
    elseif f:IsShown() then f:Hide(); f.id = nil end
  end
end

local function renderPots(e)
  local sh = S.sh
  if not sh then return end
  local clock = S.clock
  local live = sh.begun and not sh.done
  -- the ring sits on the pot the next ingredient goes into: the hovered shelf item's pot, else the picked one
  local target = sh.sel
  local hv = live and S.hover and S.shelf[S.hover]
  if hv and hv.key and sh.HoverTarget then target = sh:HoverTarget(hv.key) end
  for i, p in ipairs(sh.pots) do
    local v = S.pots[i]
    if not v then break end
    -- the ingredients above the pot
    for n = 1, 3 do
      local k = p.ing[n]
      local b = v.ing[n]
      if b.key ~= k then
        b.key = k
        if k then b.tex:SetTexture(matIcon(k)) end
        setShown(b, k ~= nil)
      end
    end
    local ph = p.phase
    local fire = p.fire
    -- the pot the next ingredient goes into: a soft ring (only worth showing with more than one pot)
    setShown(v.sel, live and #sh.pots > 1 and target == i and not fire)
    -- the dish it will be
    if p.r and (ph == "cook" or ph == "glow") then
      if v.dishKey ~= p.r[1] then v.dishKey = p.r[1]; v.dish:SetTexture(dishIcon(p.r[1])) end
      v.dish:Show(); v.q:Hide()
      v.dish:SetAlpha(ph == "glow" and 1 or 0.55)
      local bob = ph == "glow" and sin(clock * 8) * 3 or 0
      v.dish:ClearAllPoints(); v.dish:SetPoint("CENTER", v.root, "CENTER", 0, 10 + bob)
    else
      v.dish:Hide()
      setShown(v.q, ph == "fill")
    end
    -- the ring of dots: cooking progress
    local lit = 0
    if ph == "cook" then lit = floor(16 * min(1, p.t / p.cookT)) elseif ph == "glow" then lit = 16 end
    if v.lit ~= lit or v.litPh ~= ph then
      v.lit, v.litPh = lit, ph
      for d = 1, 16 do
        local dot = v.dots[d]
        if ph == "cook" or ph == "glow" then
          dot:Show()
          if d <= lit then
            if ph == "glow" then dot:SetVertexColor(1, 0.86, 0.3) else dot:SetVertexColor(1, 0.55, 0.2) end
            dot:SetAlpha(1)
          else dot:SetVertexColor(0.3, 0.3, 0.3); dot:SetAlpha(0.6) end
        else dot:Hide() end
      end
    end
    -- the timing bar: cooking fills it, the glow shows the Perfect zone and a needle
    if ph == "cook" then
      v.bar:Show(); v.zone:Hide(); v.needle:Hide()
      v.fill:Show(); v.fill:SetWidth(max(1, BAR_W * min(1, p.t / p.cookT))); v.fill:SetVertexColor(1, 0.55, 0.2)
    elseif ph == "glow" then
      v.bar:Show(); v.fill:Show(); v.fill:SetWidth(BAR_W); v.fill:SetVertexColor(0.55, 0.42, 0.12)
      v.zone:Show(); v.zone:SetWidth(max(2, BAR_W * min(1, sh.cfg.perfectW / p.glowT)))
      v.needle:Show()
      v.needle:ClearAllPoints(); v.needle:SetPoint("CENTER", v.bar, "LEFT", 2 + BAR_W * min(1, p.t / p.glowT), 0)
    else v.bar:Hide(); v.fill:Hide(); v.zone:Hide(); v.needle:Hide() end
    -- the golden glow, brightest in the Perfect zone
    if ph == "glow" then
      v.glow:Show()
      local mid = abs(p.t - p.glowT / 2) <= sh.cfg.perfectW / 2
      v.glow:SetAlpha(mid and 0.95 or (0.45 + 0.2 * sin(clock * 10)))
      v.glow:SetVertexColor(1, mid and 0.9 or 0.75, mid and 0.45 or 0.25)
    else v.glow:Hide() end
    -- the pot itself: a little hop when something drops in, dark while it smokes
    local pop = S.pop[i]
    local sc = 1
    if pop then
      pop = pop - e
      if pop <= 0 then S.pop[i] = nil else S.pop[i] = pop; sc = 1 + pop * 0.6 end
    end
    v.pot:SetSize(104 * sc, 104 * sc)
    if ph == "smoke" then v.pot:SetVertexColor(0.45, 0.42, 0.4) else v.pot:SetVertexColor(1, 1, 1) end
    -- steam while it cooks, smoke while it's burnt, embers while it burns
    v.puff = (v.puff or 0) - e
    if v.puff <= 0 then
      local x, y = potXY(i)
      if fire then S.parts:Emit(x + random(-20, 20), y - 30, 2, "embers"); v.puff = 0.08
      elseif ph == "cook" or ph == "glow" then S.parts:Emit(x + random(-14, 14), y - 40, 1, "steam", FX_STEAM); v.puff = ph == "glow" and 0.12 or 0.3
      elseif ph == "smoke" then S.parts:Emit(x, y - 30, 2, "dust", FX_SMOKE); v.puff = 0.1
      else v.puff = 0.5 end
    end
    -- fire
    if fire then
      v.fire:Show()
      local frame = (floor(clock * 9) % 2 == 0) and 1 or 2
      if v.fireFrame ~= frame then v.fireFrame = frame; v.fire:SetTexture(ART .. (frame == 1 and "fire1" or "fire2")) end
      local s = 1 + 0.06 * sin(clock * 13)
      v.fire:SetSize(120 * s, 120 * s)
      v.fireText:Show()
      local left = fire.need - fire.clicks
      if v.fireLeft ~= left then v.fireLeft = left; v.fireText:SetText(string.format("Click %d", left)) end
    elseif v.fire:IsShown() then v.fire:Hide(); v.fireText:Hide(); v.fireLeft = nil end
    -- the burner's flame
    v.flame:SetAlpha(live and (0.65 + 0.25 * sin(clock * 11 + i)) or 0.3)
  end
end

local function renderGrill(e)
  local sh = S.sh
  local G = S.grill
  if not (sh and sh.cfg.grill) then return end
  local g = sh.grill
  if g then
    if G.dishKey ~= g.dish.key then G.dishKey = g.dish.key; G.dish:SetTexture(dishIcon(g.dish.key)) end
    G.dish:Show()
    G.bar:Show(); G.zone:Show(); G.needle:Show()
    local p = min(1, g.t / KD().GRILL_SWEEP)
    G.needle:ClearAllPoints(); G.needle:SetPoint("CENTER", G.bar, "LEFT", 2 + BAR_W * p, 0)
    local good = p >= KD().GRILL_LO and p <= KD().GRILL_HI
    G.glow:Show(); G.glow:SetAlpha(good and 0.9 or 0.35); G.glow:SetVertexColor(1, good and 0.85 or 0.45, 0.25)
    G.puff = (G.puff or 0) - e
    if G.puff <= 0 then G.puff = 0.15; S.parts:Emit(GRILL_X + random(-20, 20), GRILL_Y - 10, 1, "embers") end
  else
    G.dish:Hide(); G.bar:Hide(); G.zone:Hide(); G.needle:Hide(); G.glow:Hide()
  end
  -- a plate in your paw that isn't grilled yet: the grill calls for it
  if sh.paw and not sh.paw.grilled and not g and sh.begun and not sh.done then
    G.hint:Show(); G.hint:SetAlpha(0.35 + 0.25 * sin(S.clock * 5))
  else G.hint:Hide() end
end

local function plate(v, d)
  if d then
    if v.key ~= d then v.key = d; v.dish:SetTexture(dishIcon(d.key)) end
    v.dish:Show()
    setShown(v.star, d.perfect)
    setShown(v.grilled, d.grilled)
  elseif v.key then
    v.key = nil
    v.dish:Hide(); v.star:Hide(); v.grilled:Hide()
  end
end
local function renderPass(e)
  local sh = S.sh
  plate(S.paw, sh and sh.paw)
  local sc = 1
  if S.pawPop then
    S.pawPop = S.pawPop - e
    if S.pawPop <= 0 then S.pawPop = nil else sc = 1 + S.pawPop end
  end
  S.paw.dish:SetSize(42 * sc, 42 * sc)
  for i = 1, 2 do plate(S.pass[i], sh and sh.pass[i]) end
end

local function renderShelf()
  local sh = S.sh
  local show = sh and sh.begun
  for i, v in ipairs(S.shelf) do
    local s = show and sh.shelf[i]
    local k = s and s.key or false
    if v.key ~= k then
      v.key = k
      if k then v.tex:SetTexture(matIcon(k)); v.tex:Show() else v.tex:Hide() end
    end
    v.decoy = s and s.decoy or false
    -- the Labelled Larder: a decoy turns red when you point at it
    local red = v.decoy and S.hover == i and sh.cfg.larder >= 1
    if v.red ~= red then
      v.red = red
      if red then v.tex:SetVertexColor(1, 0.35, 0.3) else v.tex:SetVertexColor(1, 1, 1) end
      setShown(v.cross, red)
    end
  end
end

-- the HUD on the side panel (the timer, the score, the combo), every frame but only what changed
local MEDAL_COL = {}
local function renderHud()
  local H = S.side
  local sh = S.sh
  if not sh then return end
  local left = sh.begun and sh:Left() or sh.dur
  local frac = left / sh.dur
  H.timeFill:SetWidth(max(1, 194 * frac))
  local warn = frac < 0.2
  H.timeFill:SetVertexColor(warn and 1 or 0.45, warn and 0.45 or 0.85, warn and 0.35 or 0.4)
  local secs = math.ceil(left)
  if H.kSecs ~= secs then H.kSecs = secs; H.time:SetText(string.format("%d s", secs)) end
  local par = sh.cfg.par
  H.scoreFill:SetWidth(max(1, 194 * min(1, sh.score / (par * 1.25))))
  local ratio = sh.score / par
  local col = MEDAL_COL.none
  for _, m in ipairs(KD().MEDALS) do if m.pts > 0 and ratio >= m.min then col = m.color; break end end
  if col then H.scoreFill:SetVertexColor(col[1], col[2], col[3]) else H.scoreFill:SetVertexColor(0.5, 0.5, 0.55) end
  local sc = floor(sh.score + 0.5)
  if H.kScore ~= sc or H.kPar ~= par then H.kScore, H.kPar = sc, par; H.score:SetText(string.format("%d / %d", sc, floor(par + 0.5))) end
  local stars = floor(sh.stars)
  if H.kCombo ~= sh.combo or H.kStars ~= stars or H.kFlambe ~= sh.flambe then
    H.kCombo, H.kStars, H.kFlambe = sh.combo, stars, sh.flambe
    H.combo:SetText(string.format("Combo %s%d|r   %s +%s%s", sh.combo >= 3 and HEX_GOLD or "|cffffffff", sh.combo, UIK.StarIcon(12), big(stars),
      sh.flambe and "   |cffff9f40Flambe ready|r" or ""))
  end
end

local function setHint(text)
  if S.hintShown ~= text then S.hintShown = text; S.hint:SetText(text) end
end
local function renderHint()
  local sh = S.sh
  if not sh then setHint(S.why or ""); return end
  if S.hover and sh.begun and not sh.done then
    local v = S.shelf[S.hover]
    if v and v.key then
      local _, why = sh:HoverTarget(v.key)
      if v.hintKey ~= v.key or v.hintRed ~= v.red or v.hintWhy ~= why then
        v.hintKey, v.hintRed, v.hintWhy = v.key, v.red, why
        if v.red then v.hintText = matName(v.key) .. ": no ticket wants this one."
        elseif why == "busy" then
          v.hintText = matName(v.key) .. ": " .. (#sh.pots > 1 and "every pot is cooking" or "the pot is cooking") .. ". Plate the dish first, or click an ingredient in a pot to take it out."
        elseif why == "full" then v.hintText = matName(v.key) .. ": no pot has room right now."
        else v.hintText = matName(v.key) .. ": click to drop it in the pot." end
      end
      setHint(v.hintText)
      return
    end
  end
  local hint
  if sh.done then hint = ""
  elseif not sh.begun then hint = "Ring the bell to open the kitchen. Each ticket shows a dish and its ingredients."
  elseif sh.paw then
    if S.hintPaw ~= sh.paw then
      S.hintPaw = sh.paw
      local d = sh.paw
      if sh.cfg.grill and not d.grilled then
        S.hintPawText = string.format("You hold %s. Click the ticket that ordered it. A ticket with a flame wants it grilled first.", dishName(d.key))
      else S.hintPawText = string.format("You hold %s. Click the ticket that ordered it.", dishName(d.key)) end
    end
    hint = S.hintPawText
  else
    local glow = false
    for _, p in ipairs(sh.pots) do if p.phase == "glow" then glow = true end end
    if glow then hint = "A pot glows gold: click it to plate the dish. The bright middle of the glow is a Perfect plate."
    elseif #sh.tickets == 0 then hint = "The first customers are on their way."
    else hint = "Click the ingredients on the shelf to drop them in the pot. Click one in the pot to take it out." end
  end
  setHint(hint)
end

function UIK.Render(e)
  if not S then return end
  S.clock = (S.clock or 0) + e
  local dx, dy = S.shake:Update(e)
  S.field:ClearAllPoints(); S.field:SetPoint("TOPLEFT", S.page, "TOPLEFT", dx, dy)
  S.parts:Update(e); S.floats:Update(e); S.banner:Update(e)
  if S.result:IsShown() then S.resParts:Update(e) end
  renderTickets(e)
  renderPots(e)
  renderGrill(e)
  renderPass(e)
  renderShelf()
  renderHud()
  renderHint()
  -- the bell breathes; the lanterns sway
  if S.start:IsShown() then S.startRing:SetAlpha(0.5 + 0.35 * sin(S.clock * 4)) end
  if S.decor.lanterns:IsShown() then S.decor.lanterns:SetAlpha(0.85 + 0.15 * sin(S.clock * 2)) end
end

---------------------------------------------------------------- the result card
function UIK.ShowResult(res)
  local O = S.result
  local r = res.shift
  local m = res.medal
  O.medal:SetText(string.format("%s%s|r  %sscore %d, par %d|r", hex(m.color or WHITE), m.pts > 0 and (m.name .. " medal") or "No medal",
    HEX_GREY, floor(r.score + 0.5), floor(r.par + 0.5)))
  local bits = { string.format("%d served", r.served) }
  if r.perfects > 0 then bits[#bits + 1] = string.format("%d Perfect", r.perfects) end
  if r.bestCombo >= 3 then bits[#bits + 1] = string.format("best combo %d", r.bestCombo) end
  if r.walkouts > 0 then bits[#bits + 1] = string.format("%d walked out", r.walkouts) end
  if r.wrong > 0 then bits[#bits + 1] = string.format("%d wrong", r.wrong) end
  if r.burnt > 0 then bits[#bits + 1] = string.format("%d burnt", r.burnt) end
  if r.fires > 0 then bits[#bits + 1] = string.format("%d of %d fires put out", r.firesOut, r.fires) end
  O.stats:SetText(table.concat(bits, ", ") .. ".")
  local nl, slots = #res.lines, #O.lines
  for i, fs in ipairs(O.lines) do
    local l = res.lines[i]
    if i == slots and nl > slots then
      fs:SetText(string.format("...and %d more", nl - slots + 1)); fs:SetTextColor(0.75, 0.75, 0.75); fs:Show()
    elseif l then
      local c = l.color or WHITE
      fs:SetText(l.text); fs:SetTextColor(c[1], c[2], c[3]); fs:Show()
    else fs:SetText(""); fs:Hide() end
  end
  O.again:SetText(res.free and "Close" or "Next shift")
  setShown(O.hub, not res.free)
  O:Open()
end

---------------------------------------------------------------- the side panel
function UIK.RefreshSide()
  if not S then return end
  local H = S.side
  local st = TCF:KitchenState()
  local open = TCF:KitchenOpen()
  local rank, row = TCF:KitchenRank(st)
  H.stars:SetText(string.format("%s %s", UIK.StarIcon(18), big(st.stars)))
  local nextRow = TCF:KitchenNextRank(st)
  if open then
    H.rank:SetText(nextRow and string.format("Rank %d, %s  |cffaaaaaa%d / %d|r", rank, row.name, st.pts, nextRow.pts)
      or string.format("Rank %d, %s", rank, row.name))
    local lo, hi = row.pts, nextRow and nextRow.pts or row.pts
    H.rankFill:SetWidth(max(1, 194 * (nextRow and min(1, (st.pts - lo) / max(1, hi - lo)) or 1)))
  else
    H.rank:SetText("|cffaaaaaaRush Hour opens with Cooking|r"); H.rankFill:SetWidth(1)
  end
  H.pips:Refresh()
  setShown(H.pips, open); setShown(H.freshLabel, open); setShown(H.fresh, open)
  H.fresh:SetText(st.saveFresh and "Saving Fresh shifts" or "Using Fresh shifts")
  -- Dragonbreath Hour (rank 9)
  setShown(H.hard, open and rank >= KD().HARD_RANK)
  H.hard:SetText(st.hard and "|cffff8040Dragonbreath Hour: on|r" or "Dragonbreath Hour: off")
  -- the menu, today's tips, the crew, the specials
  local lines = {}
  local _, menuName = KD().MenuTier(KD().KnownCount(TCF))
  local menu = S.sh and S.sh.cfg.menu or TCF:KitchenMenu(st)
  lines[#lines + 1] = string.format("|cffffd100%s|r: %d %s on the menu", menuName, #menu, #menu == 1 and "dish" or "dishes")
  if open then
    local used = TCF:PGUsed(KD().KEY, "sec", "day") or 0
    lines[#lines + 1] = string.format("Tips today: %s of %s seconds of income", big(min(used, KD().DAY_CAP)), big(KD().DAY_CAP))
    lines[#lines + 1] = string.format("Rank points today: %d of %d", TCF:PGUsed(KD().KEY, "medal", "day"), KD().MEDAL_DAY)
    if (st.up.crew or 0) >= 1 then
      local cart = TCF:PGIdleCart(KD().KEY)
      -- (the crew pauses during your own shift, so its cap reads 0 then: not really full)
      local tag = locked() and " |cffaaaaaa(paused while you cook)|r" or (cart.full and " |cffff8040(full)|r" or "")
      lines[#lines + 1] = string.format("Night Crew: %s Stars waiting%s", big(cart.amt), tag)
    end
    local n = 0
    for _, s in ipairs(KD().Specials(TCF)) do n = n + s.n end
    if n > 0 then lines[#lines + 1] = string.format("|cffc78cffChef's Specials: %d (Regulars tab)|r", n) end
  end
  H.info:SetText(table.concat(lines, "\n"))
end

local function buildSide(parent)
  local Ui = U()
  local side = Ui.Panel(parent, SIDE_W, 456, 0.92)
  side:SetPoint("TOPLEFT", FW + 8, 0)
  S.side = side
  side.stars = Ui.Text(side, "GameFontNormalLarge", "", "LEFT"); side.stars:SetPoint("TOPLEFT", 12, -10); side.stars:SetWidth(198)
  side.rank = Ui.Text(side, "GameFontHighlightSmall", "", "LEFT"); side.rank:SetPoint("TOPLEFT", 12, -34); side.rank:SetWidth(198)
  local rb = tex(side, "ARTWORK"); rb:SetSize(198, 6); rb:SetPoint("TOPLEFT", 12, -50); rb:SetColorTexture(0.1, 0.08, 0.06, 0.85)
  side.rankFill = tex(side, "OVERLAY", "Interface\\Buttons\\WHITE8X8"); side.rankFill:SetSize(194, 2); side.rankFill:SetPoint("LEFT", rb, "LEFT", 2, 0)
  side.rankFill:SetVertexColor(1, 0.8, 0.3)
  local sh = CreateFrame("Frame", nil, side); sh:SetSize(198, 52); sh:SetPoint("TOPLEFT", 10, -6); sh:EnableMouse(true)
  Ui.Tip(sh, function(tt)
    local st = TCF:KitchenState()
    local rank, row = TCF:KitchenRank(st)
    tt:AddLine("Kitchen Stars", 1, 0.82, 0)
    tt:AddLine("Every dish you serve earns Kitchen Stars. Spend them on kitchen upgrades in the Upgrades tab. They buy nothing else.", 1, 1, 1, true)
    tt:AddLine(string.format("This run: %s. Ever: %s.", big(st.runStars), big(st.lifeStars)), 0.8, 0.8, 0.8)
    tt:AddLine(" ")
    tt:AddLine(string.format("Kitchen rank %d: %s", rank, row.name), 1, 0.82, 0)
    tt:AddLine(string.format("Medals raise your rank: Bronze 1 point, Silver 2, Gold 3, up to %d points a day.", KD().MEDAL_DAY), 1, 1, 1, true)
    local nextRow = TCF:KitchenNextRank(st)
    if nextRow then tt:AddLine(string.format("Rank %d (%s) at %d points opens %s.", rank + 1, nextRow.name, nextRow.pts, nextRow.opens or "more"), 0.6, 1, 0.6, true) end
    if (st.toques or 0) > 0 then tt:AddLine(string.format("Toques: %d (+%d%% Kitchen Stars).", st.toques, st.toques * 10), 0.8, 0.8, 0.8) end
  end)
  -- the shift: timer and score
  local lab = Ui.Text(side, "GameFontNormal", "This shift", "LEFT"); lab:SetPoint("TOPLEFT", 12, -64)
  local tb = tex(side, "ARTWORK"); tb:SetSize(198, 16); tb:SetPoint("TOPLEFT", 12, -82); tb:SetColorTexture(0.1, 0.08, 0.06, 0.85)
  side.timeFill = tex(side, "OVERLAY", "Interface\\Buttons\\WHITE8X8"); side.timeFill:SetSize(194, 12); side.timeFill:SetPoint("LEFT", tb, "LEFT", 2, 0)
  side.time = Ui.Text(side, "GameFontHighlightSmall", "", "CENTER"); side.time:SetPoint("CENTER", tb, "CENTER", 0, 0)
  local sb = tex(side, "ARTWORK"); sb:SetSize(198, 16); sb:SetPoint("TOPLEFT", 12, -102); sb:SetColorTexture(0.1, 0.08, 0.06, 0.85)
  side.scoreFill = tex(side, "OVERLAY", "Interface\\Buttons\\WHITE8X8"); side.scoreFill:SetSize(194, 12); side.scoreFill:SetPoint("LEFT", sb, "LEFT", 2, 0)
  -- the medal marks: Bronze, Silver and Gold under the score bar (the bar ends at 125% of par)
  for _, m in ipairs(KD().MEDALS) do
    if m.pts > 0 then
      local mk = tex(side, "OVERLAY", ART .. "medal", 12, 12); mk:SetVertexColor(m.color[1], m.color[2], m.color[3])
      mk:SetPoint("CENTER", sb, "LEFT", 2 + 194 * m.min / 1.25, -10)
    end
  end
  side.score = Ui.Text(side, "GameFontHighlightSmall", "", "CENTER"); side.score:SetPoint("CENTER", sb, "CENTER", 0, 0)
  side.combo = Ui.Text(side, "GameFontHighlightSmall", "", "LEFT"); side.combo:SetPoint("TOPLEFT", 12, -128); side.combo:SetWidth(198)
  local th = CreateFrame("Frame", nil, side); th:SetSize(198, 62); th:SetPoint("TOPLEFT", 10, -80); th:EnableMouse(true)
  Ui.Tip(th, function(tt)
    local st = TCF:KitchenState()
    local sht = S.sh
    tt:AddLine("Score and par", 1, 0.82, 0)
    tt:AddLine("Each dish scores 10 points, +20% for each dish tier above the first, so the finer dishes you learn score more. A Perfect plate is x1.5, a VIP x2, and a quick serve and your combo add more. Putting out a fire scores 2.", 1, 1, 1, true)
    tt:AddLine("Reach half of par for Bronze, three quarters for Silver and par for Gold. Par grows a little with your kitchen rank.", 1, 1, 1, true)
    if sht and sht.cfg.hard then tt:AddLine("Dragonbreath Hour: par is twice as far, and every dish scores only x1.5, so a Gold needs a much better shift.", 1, 0.5, 0.25, true) end
    tt:AddLine(string.format("Trade Gold tips: a Fresh shift pays up to %d seconds of your cat's own income, in step with your score up to par. Practice shifts pay 10%%.", KD().TipCap(st)), 0.6, 1, 0.6, true)
    tt:AddLine("Combo: dishes served in a row without a mistake. Each step adds 3% Kitchen Stars, up to the Combo Bell's cap.", 0.8, 0.8, 0.8, true)
  end)
  -- Fresh shifts
  side.freshLabel = Ui.Text(side, "GameFontNormal", "Fresh shifts", "LEFT"); side.freshLabel:SetPoint("TOPLEFT", 12, -152)
  side.pips = TCF.UI.PG.ChargePips(side, KD().KEY); side.pips:SetPoint("TOPLEFT", 12, -170)
  side.fresh = Ui.Button(side, "Using Fresh shifts", 198, 20, function()
    if locked() then return end
    local st = TCF:KitchenState(); st.saveFresh = (not st.saveFresh) or nil
    TCF:PlaySound("click"); UIK.RefreshSide(); refreshStart()
  end)
  side.fresh:SetPoint("TOPLEFT", 12, -204)
  Ui.Tip(side.fresh, function(tt)
    tt:AddLine("Fresh shifts", 1, 0.82, 0)
    tt:AddLine(string.format("A Fresh shift is used when you ring the bell. It pays Trade Gold tips, teaches Cooking, can make Chef's Specials and gives TapCoins for the first Gold of the day. You store %d, and one comes back every 8 hours.", KD().FRESH_MAX), 1, 1, 1, true)
    tt:AddLine("Click to save them and practise first: practice shifts still give Kitchen Stars, medals and 10% tips.", 0.8, 0.8, 0.8, true)
  end)
  side.hard = Ui.Button(side, "Dragonbreath Hour: off", 198, 20, function()
    if locked() then return end
    local st = TCF:KitchenState(); st.hard = (not st.hard) or nil
    TCF:PlaySound("click"); newShift()
  end)
  side.hard:SetPoint("TOPLEFT", 12, -228)
  Ui.Tip(side.hard, function(tt)
    tt:AddLine("Dragonbreath Hour", 1, 0.5, 0.25)
    tt:AddLine("The hottest hour of the night. Customers have half the patience, fires come twice as often, and par is twice as far while each dish scores only x1.5. A Gold here takes a much better shift than a normal one.", 1, 1, 1, true)
    tt:AddLine("A Gold medal in Dragonbreath Hour brings a rare find from your best spot: 1 a day per cat, 3 a day for the account.", 0.78, 0.55, 1, true)
  end)
  side.info = Ui.Text(side, "GameFontHighlightSmall", "", "LEFT"); side.info:SetPoint("TOPLEFT", 12, -258); side.info:SetWidth(198)
  -- the menu line (the first line of the info): how the menu grows
  local mt = CreateFrame("Frame", nil, side); mt:SetSize(198, 16); mt:SetPoint("TOPLEFT", 10, -256); mt:EnableMouse(true)
  Ui.Tip(mt, function(tt)
    local n = KD().KnownCount(TCF)
    local _, name = KD().MenuTier(n)
    tt:AddLine("The menu: " .. name, 1, 0.82, 0)
    for i, l in ipairs(KD().MenuTiersText()) do tt:AddLine(l, i == 1 and 1 or 0.8, i == 1 and 1 or 0.8, i == 1 and 1 or 0.8, true) end
    local nxt = n < KD().LUNCH and KD().LUNCH or n < KD().DINNER and KD().DINNER or n < KD().FEAST and KD().FEAST or nil
    if nxt then
      local _, nn = KD().MenuTier(nxt)
      tt:AddLine(string.format("Your cat knows %d of %d recipes. %d more for the %s. Learn recipes in the Kitchen view of Cooking.", n, #TCF.COOK_RECIPES, nxt - n, nn), 0.6, 1, 0.6, true)
    else tt:AddLine(string.format("Your cat knows all %d recipes.", n), 0.6, 1, 0.6, true) end
  end)
  side.info:SetTextColor(0.9, 0.85, 0.7)
  if side.info.SetSpacing then side.info:SetSpacing(3) end
end

---------------------------------------------------------------- building the kitchen
local function ticketTip(tt, f)
  local sh = S.sh
  local t
  for _, q in ipairs(sh and sh.tickets or {}) do if q.id == f.id then t = q end end
  if not t then return end
  local reg = t.reg and KD().REGULAR_BY_KEY[t.reg]
  if reg then
    tt:AddLine(reg.name, 0.78, 0.55, 1)
    tt:AddLine(reg.from, 0.8, 0.8, 0.8)
    tt:AddLine(reg.line, 1, 1, 1, true)
    tt:AddLine(string.format("A regular. Favourite: %s (%d of %d served).", dishName(reg.fav), TCF:KitchenState().regs[reg.key] or 0, KD().REG_GOAL), 0.78, 0.55, 1, true)
  else
    tt:AddLine("Ordered by " .. t.who, 1, 0.82, 0)
  end
  for j, k in ipairs(t.parts) do
    local r = TCF.COOK_BY_KEY[k]
    local ing = {}
    for _, m in ipairs(r and r[4] or {}) do ing[#ing + 1] = matName(m) end
    tt:AddLine(string.format("%s%s: %s", t.done[j] and "(served) " or "", dishName(k), table.concat(ing, " + ")), 1, 1, 1, true)
  end
  if t.vip then tt:AddLine("VIP: scores double and pays more Kitchen Stars, but waits only half as long.", 1, 0.82, 0, true) end
  if t.grilled then tt:AddLine("Grilled: put the plate on the grill and flip it in the gold part of the bar before you serve it.", 1, 0.6, 0.25, true) end
  if t.two then tt:AddLine("Two dishes: serve both. Each is worth x2.5 Kitchen Stars.", 0.6, 1, 0.6, true) end
  tt:AddLine("Click with the right dish in your paw to serve it.", 0.6, 0.8, 1, true)
end

local function buildTickets(field)
  local Ui = U()
  local rail = CreateFrame("Frame", nil, field); rail:SetSize(FW, TICKET_H + 12); rail:SetPoint("TOPLEFT")
  level(rail, field, 8)
  TCF.UI.PG.Clip(rail)
  S.rail = rail
  S.tk = {}
  for i = 1, KD().TICKETS do
    local f = CreateFrame("Button", nil, rail)
    f:SetSize(TICKET_W, TICKET_H)
    f:SetPoint("TOPLEFT", 6 + (i - 1) * 158, -6)
    f.glow = tex(f, "BACKGROUND", KIT .. "glow"); f.glow:SetPoint("TOPLEFT", -22, 22); f.glow:SetPoint("BOTTOMRIGHT", 22, -22); add(f.glow); f.glow:Hide()
    f.paper = tex(f, "BORDER", ART .. "ticket"); f.paper:SetAllPoints()
    f.face = tex(f, "ARTWORK", ART .. "faces", 34, 34); f.face:SetPoint("TOPLEFT", 8, -12)
    f.who = Ui.Text(f, "GameFontNormalSmall", "", "LEFT"); f.who:SetPoint("TOPLEFT", 46, -14); f.who:SetWidth(92)
    if f.who.SetMaxLines then f.who:SetMaxLines(2) end
    if f.who.SetShadowOffset then f.who:SetShadowOffset(0, 0) end
    f.vip = Ui.Text(f, "GameFontNormalSmall", "VIP", "RIGHT"); f.vip:SetPoint("TOPRIGHT", -10, -2); f.vip:SetTextColor(0.85, 0.5, 0.02)
    f.heart = tex(f, "OVERLAY", ART .. "heart", 16, 16); f.heart:SetPoint("TOPLEFT", 32, -6)
    -- the grill mark sits where a second dish would be (a grilled ticket never has two), clear of the name
    f.grillMark = tex(f, "OVERLAY", ART .. "grillmark", 22, 22); f.grillMark:SetPoint("BOTTOMRIGHT", -10, 20)
    f.grillText = Ui.Text(f, "GameFontNormalSmall", "Grilled", "RIGHT"); f.grillText:SetPoint("RIGHT", f.grillMark, "LEFT", -3, 0)
    f.grillText:SetTextColor(0.8, 0.36, 0.06)
    if f.grillText.SetShadowOffset then f.grillText:SetShadowOffset(0, 0) end
    f.rows = {}
    for j = 1, 2 do
      local row = {}
      row.root = CreateFrame("Frame", nil, f); row.root:SetSize(TICKET_W - 12, 40); row.root:SetPoint("TOPLEFT", 6, -48 - (j - 1) * 38)
      row.icon = tex(row.root, "ARTWORK", nil, 26, 26); row.icon:SetPoint("TOPLEFT", 4, -2); row.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
      row.name = Ui.Text(row.root, "GameFontHighlightSmall", "", "LEFT"); row.name:SetPoint("TOPLEFT", 34, 0); row.name:SetWidth(104)
      row.name:SetTextColor(INK[1], INK[2], INK[3])
      if row.name.SetWordWrap then row.name:SetWordWrap(false) end
      if row.name.SetShadowOffset then row.name:SetShadowOffset(0, 0) end
      row.ings = {}
      for n = 1, 3 do
        local it = tex(row.root, "ARTWORK", nil, 16, 16); it:SetPoint("TOPLEFT", 34 + (n - 1) * 19, -14); it:SetTexCoord(0.07, 0.93, 0.07, 0.93)
        row.ings[n] = it
      end
      row.tick = tex(row.root, "OVERLAY", "Interface\\RaidFrame\\ReadyCheck-Ready", 24, 24); row.tick:SetPoint("LEFT", 5, 4); row.tick:Hide()
      f.rows[j] = row
    end
    local pb = tex(f, "ARTWORK"); pb:SetSize(TICKET_W - 16, 8); pb:SetPoint("BOTTOMLEFT", 8, 10); pb:SetColorTexture(0.25, 0.2, 0.15, 0.5)
    f.pat = tex(f, "OVERLAY", "Interface\\Buttons\\WHITE8X8"); f.pat:SetSize(TICKET_W - 20, 4); f.pat:SetPoint("LEFT", pb, "LEFT", 2, 0)
    f:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    f:SetScript("OnMouseDown", function(self)
      local sh = S.sh
      if not (sh and sh.begun and not sh.done) then return end
      for idx, t in ipairs(sh.tickets) do
        if t.id == self.id then sh:ClickTicket(idx); break end
      end
    end)
    Ui.Tip(f, function(tt, self) ticketTip(tt, self) end)
    f:Hide()
    S.tk[i] = f
  end
end

local function buildStove(field)
  local Ui = U()
  S.pots = {}
  for i = 1, 3 do
    local v = {}
    local root = CreateFrame("Button", nil, field)
    root:SetSize(130, 130)
    level(root, field, 4)
    v.root = root
    v.glow = tex(root, "BACKGROUND", KIT .. "glow", 210, 210); v.glow:SetPoint("CENTER", 0, 4); add(v.glow); v.glow:Hide()
    v.burner = tex(root, "BORDER", ART .. "burner", 124, 62); v.burner:SetPoint("CENTER", 0, -40)
    v.flame = tex(root, "BORDER", ART .. "flame", 100, 28); v.flame:SetPoint("CENTER", 0, -36); add(v.flame)
    v.sel = tex(root, "BORDER", KIT .. "ring", 150, 150); v.sel:SetPoint("CENTER", 0, 4); v.sel:SetAlpha(0.35); add(v.sel); v.sel:Hide()
    v.pot = tex(root, "ARTWORK", ART .. "pot", 104, 104); v.pot:SetPoint("CENTER", 0, 2)
    v.dish = tex(root, "OVERLAY", nil, 36, 36); v.dish:SetPoint("CENTER", 0, 10); v.dish:SetTexCoord(0.07, 0.93, 0.07, 0.93); v.dish:Hide()
    v.q = Ui.Text(root, "GameFontNormalLarge", "?", "CENTER"); v.q:SetPoint("CENTER", 0, 10); v.q:SetTextColor(1, 0.9, 0.7); v.q:Hide()
    v.dots = {}
    for d = 1, 16 do
      local a = pi / 2 - (d - 1) * 2 * pi / 16   -- clockwise from the top
      local dot = tex(root, "OVERLAY", ART .. "dot", 9, 9)
      dot:SetPoint("CENTER", root, "CENTER", cos(a) * 58, sin(a) * 52 + 4)
      dot:Hide()
      v.dots[d] = dot
    end
    v.bar = tex(root, "OVERLAY"); v.bar:SetSize(BAR_W + 4, 12); v.bar:SetPoint("CENTER", 0, -64); v.bar:SetColorTexture(0.1, 0.07, 0.05, 0.9); v.bar:Hide()
    v.fill = tex(root, "OVERLAY", "Interface\\Buttons\\WHITE8X8"); v.fill:SetSize(BAR_W, 8); v.fill:SetPoint("LEFT", v.bar, "LEFT", 2, 0); v.fill:Hide()
    v.zone = tex(root, "OVERLAY", "Interface\\Buttons\\WHITE8X8"); v.zone:SetSize(20, 8); v.zone:SetPoint("CENTER", v.bar, "CENTER", 0, 0)
    v.zone:SetVertexColor(1, 0.92, 0.45); v.zone:Hide()
    v.needle = tex(root, "OVERLAY", "Interface\\Buttons\\WHITE8X8"); v.needle:SetSize(3, 16); v.needle:SetVertexColor(1, 1, 1); v.needle:Hide()
    -- the ingredients in the pot: click one to take it out
    v.ing = {}
    for n = 1, 3 do
      local b = CreateFrame("Button", nil, root)
      b:SetSize(26, 26)
      b:SetPoint("CENTER", root, "CENTER", (n - 2) * 30, n == 2 and 66 or 60)
      level(b, root, 3)
      b.ring = tex(b, "BACKGROUND", ART .. "plate"); b.ring:SetPoint("TOPLEFT", -4, 4); b.ring:SetPoint("BOTTOMRIGHT", 4, -4)
      b.tex = tex(b, "ARTWORK"); b.tex:SetAllPoints(); b.tex:SetTexCoord(0.07, 0.93, 0.07, 0.93)
      b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
      b:SetScript("OnMouseDown", function()
        local sh = S.sh
        if sh and sh.begun and not sh.done then sh:RemoveIng(i, n) end
      end)
      b:Hide()
      v.ing[n] = b
    end
    v.fire = tex(root, "OVERLAY", ART .. "fire1", 120, 120); v.fire:SetPoint("CENTER", 0, 18); v.fire:Hide()
    v.fireText = Ui.Text(root, "GameFontNormalLarge", "", "CENTER"); v.fireText:SetPoint("CENTER", 0, -6); v.fireText:SetTextColor(1, 1, 1); v.fireText:Hide()
    root:SetScript("OnMouseDown", function()
      local sh = S.sh
      if sh and sh.begun and not sh.done then sh:ClickPot(i) end
    end)
    Ui.Tip(root, function(tt)
      local sh = S.sh
      local p = sh and sh.pots[i]
      tt:AddLine(string.format("Pot %d", i), 1, 0.82, 0)
      if p and p.fire then tt:AddLine(string.format("On fire. Click %d more times to put it out before it spoils the pot.", p.fire.need - p.fire.clicks), 1, 0.4, 0.3, true)
      elseif p and p.r and p.phase ~= "smoke" then tt:AddLine("Cooking " .. dishName(p.r[1]) .. ".", 1, 1, 1, true)
      elseif p and #p.ing > 0 then tt:AddLine("These ingredients make no dish yet.", 1, 1, 1, true) end
      tt:AddLine("When the ring is full the pot glows gold: click it to plate the dish. Click in the bright middle of the glow for a Perfect plate. Wait too long and it burns.", 0.8, 0.8, 0.8, true)
      if sh and #sh.pots > 1 then tt:AddLine("Click a pot to pick it: the shelf fills the pot you picked first. Once a pot is cooking, the next ingredient goes to a free pot instead, unless it turns the dish into a bigger one (Spiced Wolf Meat and Boar Ribs make Westfall Stew).", 0.6, 0.8, 1, true) end
    end)
    root:Hide()
    S.pots[i] = v
  end
  -- the grill (Grill Station, rank 5)
  local G = {}
  local groot = CreateFrame("Button", nil, field)
  groot:SetSize(124, 110); level(groot, field, 4)
  at(groot, GRILL_X, GRILL_Y, field)
  G.root = groot
  G.glow = tex(groot, "BACKGROUND", KIT .. "glow", 170, 150); G.glow:SetPoint("CENTER"); add(G.glow); G.glow:Hide()
  G.tex = tex(groot, "ARTWORK", ART .. "grill", 116, 88); G.tex:SetPoint("CENTER", 0, 4)
  G.dish = tex(groot, "OVERLAY", nil, 36, 36); G.dish:SetPoint("CENTER", 0, 8); G.dish:SetTexCoord(0.07, 0.93, 0.07, 0.93); G.dish:Hide()
  G.label = Ui.Text(groot, "GameFontNormalSmall", "Grill", "CENTER"); G.label:SetPoint("CENTER", 0, 52)
  G.bar = tex(groot, "OVERLAY"); G.bar:SetSize(BAR_W + 4, 12); G.bar:SetPoint("CENTER", 0, -48); G.bar:SetColorTexture(0.1, 0.07, 0.05, 0.9); G.bar:Hide()
  G.zone = tex(groot, "OVERLAY", "Interface\\Buttons\\WHITE8X8"); G.zone:SetSize(BAR_W * (KD().GRILL_HI - KD().GRILL_LO), 8)
  G.zone:SetPoint("LEFT", G.bar, "LEFT", 2 + BAR_W * KD().GRILL_LO, 0); G.zone:SetVertexColor(1, 0.85, 0.3); G.zone:Hide()
  G.needle = tex(groot, "OVERLAY", "Interface\\Buttons\\WHITE8X8"); G.needle:SetSize(3, 16); G.needle:Hide()
  G.hint = tex(groot, "OVERLAY", KIT .. "ring", 120, 120); G.hint:SetPoint("CENTER", 0, 4); G.hint:SetVertexColor(1, 0.6, 0.25); add(G.hint); G.hint:Hide()
  groot:SetScript("OnMouseDown", function()
    local sh = S.sh
    if sh and sh.begun and not sh.done then sh:ClickGrill() end
  end)
  Ui.Tip(groot, function(tt)
    tt:AddLine("The grill", 1, 0.82, 0)
    tt:AddLine("A quarter of tickets want their dish grilled (a flame on the ticket). Click the grill to put the plate in your paw on it, then click again to flip it while the marker is in the gold part of the bar.", 1, 1, 1, true)
    tt:AddLine("Flip it too early or too late and it loses its Perfect. Leave it and it chars.", 0.8, 0.8, 0.8, true)
  end)
  groot:Hide()
  S.grill = G
end

local function buildPass(field)
  local Ui = U()
  local function plateFrame(x, y, size, onClick)
    local b = CreateFrame("Button", nil, field)
    b:SetSize(size, size); level(b, field, 4)
    at(b, x, y, field)
    local v = { root = b }
    v.plate = tex(b, "BORDER", ART .. "plate"); v.plate:SetAllPoints()
    v.dish = tex(b, "ARTWORK", nil, size * 0.66, size * 0.66); v.dish:SetPoint("CENTER"); v.dish:SetTexCoord(0.07, 0.93, 0.07, 0.93); v.dish:Hide()
    v.star = tex(b, "OVERLAY", ART .. "star", size * 0.4, size * 0.4); v.star:SetPoint("TOPRIGHT", 4, 4); v.star:Hide()
    v.grilled = tex(b, "OVERLAY", ART .. "grillmark", size * 0.4, size * 0.4); v.grilled:SetPoint("BOTTOMRIGHT", 4, -4); v.grilled:Hide()
    b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    if onClick then b:SetScript("OnMouseDown", onClick) end
    return v
  end
  S.paw = plateFrame(PAW_X, PAW_Y, 62, function()
    -- a click on the plate in your paw puts it on the grill (when there is one)
    local sh = S.sh
    if sh and sh.begun and not sh.done and sh.cfg.grill and not sh.grill then sh:ClickGrill() end
  end)
  S.paw.label = Ui.Text(field, "GameFontNormalSmall", "Your paw", "CENTER"); S.paw.label:SetPoint("TOP", S.paw.root, "BOTTOM", 0, -1)
  Ui.Tip(S.paw.root, function(tt)
    local sh = S.sh
    tt:AddLine("Your paw", 1, 0.82, 0)
    if sh and sh.paw then
      tt:AddLine(string.format("%s%s%s.", dishName(sh.paw.key), sh.paw.perfect and ", Perfect" or "", sh.paw.grilled and ", grilled" or ""), 1, 1, 1)
    end
    tt:AddLine("A dish you plate lands here. Click the ticket that ordered it to serve it. Plating another dish moves this one to the pass, which holds 2.", 1, 1, 1, true)
    if sh and sh.cfg.grill then tt:AddLine("Click this plate or the grill to put the dish on the grill.", 1, 0.6, 0.25, true) end
  end)
  S.pass = {}
  for i = 1, 2 do
    S.pass[i] = plateFrame(PASS_X[i], PASS_Y, 46, function()
      local sh = S.sh
      if sh and sh.begun and not sh.done then sh:ClickPass(i) end
    end)
    Ui.Tip(S.pass[i].root, function(tt)
      tt:AddLine("The pass", 1, 0.82, 0)
      tt:AddLine("Plates waiting to be served. Click one to swap it with the plate in your paw. A third plate pushes the oldest off.", 1, 1, 1, true)
    end)
  end
  local lab = Ui.Text(field, "GameFontNormalSmall", "The pass", "CENTER"); lab:SetPoint("CENTER", field, "TOPLEFT", (PASS_X[1] + PASS_X[2]) / 2, -(PASS_Y - 34))
end

local function buildShelf(field)
  local Ui = U()
  S.shelf = {}
  local board = tex(field, "BORDER", ART .. "shelf", 512, 64); board:SetPoint("TOPLEFT", 2, -(SHELF_Y - 26))
  for i = 1, KD().SHELF do
    local b = CreateFrame("Button", nil, field)
    b:SetSize(46, 46); level(b, field, 4)
    at(b, 30 + (i - 1) * 50, SHELF_Y, field)
    local v = { root = b, key = false }
    v.crate = tex(b, "BORDER", ART .. "crate"); v.crate:SetAllPoints()
    v.tex = tex(b, "ARTWORK", nil, 32, 32); v.tex:SetPoint("CENTER", 0, 2); v.tex:SetTexCoord(0.07, 0.93, 0.07, 0.93); v.tex:Hide()
    v.cross = tex(b, "OVERLAY", "Interface\\Buttons\\UI-GroupLoot-Pass-Up", 18, 18); v.cross:SetPoint("TOPRIGHT", 2, 2); v.cross:Hide()
    b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    b:SetScript("OnMouseDown", function()
      local sh = S.sh
      if sh and sh.begun and not sh.done then sh:ClickShelf(i) end
    end)
    b:SetScript("OnEnter", function() S.hover = i end)
    b:SetScript("OnLeave", function() if S.hover == i then S.hover = nil end end)
    S.shelf[i] = v
  end
  S.hint = Ui.Text(field, "GameFontHighlightSmall", "", "LEFT"); S.hint:SetPoint("TOPLEFT", 10, -(SHELF_Y + 32)); S.hint:SetWidth(500)
  S.hint:SetTextColor(1, 0.95, 0.82)
  if S.hint.SetShadowOffset then S.hint:SetShadowOffset(1, -1) end
end

local function buildPlay(page)
  local Ui = U()
  S = { tx = {}, flash = {}, pop = {}, decor = {}, clock = 0 }
  UIK.S = S
  S.page = page
  local field = CreateFrame("Frame", nil, page)
  field:SetSize(FW, FH); field:SetPoint("TOPLEFT")
  TCF.UI.PG.Clip(field)
  S.field = field
  S.bg = tex(field, "BACKGROUND", ART .. "backdrop"); S.bg:SetAllPoints(); S.bg:SetTexCoord(0, FW / 1024, 0, FH / 512)
  -- the kitchen's look (lifetime Kitchen Stars, Apron tab): drawn over the backdrop
  S.decor.floor = tex(field, "BACKGROUND", ART .. "floor", FW, 112); S.decor.floor:SetPoint("BOTTOMLEFT"); S.decor.floor:SetTexCoord(0, FW / 1024, 0, 112 / 128)
  S.decor.pans = tex(field, "BORDER", ART .. "pans", 256, 128); S.decor.pans:SetPoint("TOPLEFT", 6, -136)
  S.decor.lanterns = tex(field, "BORDER", ART .. "lanterns", FW, 64); S.decor.lanterns:SetPoint("TOPLEFT", 0, -138); S.decor.lanterns:SetTexCoord(0, FW / 1024, 0, 1)
  S.decor.chandelier = tex(field, "BORDER", ART .. "chandelier", 84, 84); S.decor.chandelier:SetPoint("TOPLEFT", 334, -138)
  S.decor.lion = tex(field, "BORDER", ART .. "lion", 76, 76); S.decor.lion:SetPoint("TOPLEFT", 424, -150)
  S.decor.ladle = tex(field, "BORDER", ART .. "ladle", 64, 128); S.decor.ladle:SetPoint("TOPLEFT", 264, -140)
  for _, t in pairs(S.decor) do t:Hide() end
  S.heat = tex(field, "BORDER", KIT .. "glow"); S.heat:SetPoint("TOPLEFT", -100, -180); S.heat:SetPoint("BOTTOMRIGHT", 100, -100)
  S.heat:SetVertexColor(1, 0.35, 0.1); S.heat:SetAlpha(0.4); add(S.heat); S.heat:Hide()
  buildStove(field)
  buildShelf(field)
  buildPass(field)
  buildTickets(field)
  S.parts = TCF.UI.PG.Particles(field, { max = 120, level = 30 })
  S.floats = TCF.UI.PG.Floats(field, { max = 12, level = 35 })
  S.banner = TCF.UI.PG.Banner(field, 440, 60); S.banner:SetPoint("TOP", 0, -150)
  S.shake = TCF.UI.PG.Shaker()
  -- the bell that opens the kitchen
  local start = CreateFrame("Button", nil, field)
  start:SetSize(250, 70); level(start, field, 40)
  at(start, 250, POT_Y - 6, field)
  S.startRing = tex(start, "BACKGROUND", KIT .. "glow"); S.startRing:SetPoint("TOPLEFT", -60, 50); S.startRing:SetPoint("BOTTOMRIGHT", 60, -50)
  S.startRing:SetVertexColor(1, 0.85, 0.4); add(S.startRing)
  local plateBg = tex(start, "BORDER", KIT .. "sign"); plateBg:SetAllPoints()
  local bell = tex(start, "ARTWORK", ART .. "bell", 48, 48); bell:SetPoint("LEFT", 12, 0)
  S.startText = Ui.Text(start, "GameFontNormalLarge", "Ring the bell", "LEFT"); S.startText:SetPoint("TOPLEFT", 68, -14); S.startText:SetTextColor(1, 0.9, 0.55)
  S.startSub = Ui.Text(start, "GameFontHighlightSmall", "", "LEFT"); S.startSub:SetPoint("TOPLEFT", 68, -38); S.startSub:SetWidth(170)
  start:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
  start:SetScript("OnClick", function() begin() end)
  Ui.Tip(start, function(tt)
    local sh = S.sh
    tt:AddLine("Open the kitchen", 1, 0.82, 0)
    tt:AddLine("The shift lasts 75 seconds. Customers pin tickets on the rail; cook what they ask for and serve it before they lose patience.", 1, 1, 1, true)
    if sh and not sh.free then
      local st = TCF:KitchenState()
      if st.saveFresh or TCF:PGCharges(KD().KEY) < 1 then tt:AddLine("A practice shift: Kitchen Stars, medals and 10% tips.", 0.8, 0.8, 0.8, true)
      else tt:AddLine("This uses a Fresh shift: tips in Trade Gold, Cooking skill and more.", 0.6, 1, 0.6, true) end
    end
  end)
  start:Hide()
  S.start = start
  -- the result card
  local O = TCF.UI.PG.Overlay(field, { w = 500, h = 330, title = "The shift is over", dim = 0.35 })
  S.result = O
  -- the medal stamp lands on the card's top right corner (above the card, clear of its lines), with
  -- sparkles of its own
  S.stamp = TCF.UI.PG.GradeStamp(O.box, 88); S.stamp:SetPoint("CENTER", O.box, "TOPRIGHT", -34, -22)
  S.resParts = TCF.UI.PG.Particles(O.box, { max = 40, level = 60 })
  O.medal = Ui.Text(O.content, "GameFontNormalLarge", "", "CENTER"); O.medal:SetPoint("TOP", 0, -2)
  O.stats = Ui.Text(O.content, "GameFontHighlightSmall", "", "CENTER"); O.stats:SetPoint("TOP", 0, -26); O.stats:SetWidth(470)
  O.lines = {}
  for i = 1, 11 do
    local fs = Ui.Text(O.content, "GameFontHighlightSmall", "", "LEFT"); fs:SetWidth(464)
    if i == 1 then fs:SetPoint("TOPLEFT", 14, -50) else fs:SetPoint("TOPLEFT", O.lines[i - 1], "BOTTOMLEFT", 0, -3) end
    if fs.SetWordWrap then fs:SetWordWrap(true) end
    O.lines[i] = fs
  end
  O.again = Ui.Button(O.content, "Next shift", 130, 22, function()
    O:Close(); S.stamp:Hide(); newShift(); UIK.CheckLocked()
  end)
  O.again:SetPoint("BOTTOMRIGHT", O.content, "BOTTOM", -6, 4)
  O.hub = Ui.Button(O.content, "Upgrades", 130, 22, function()
    O:Close(); S.stamp:Hide(); newShift(); UIK.SelectTab("upgrades")
  end)
  O.hub:SetPoint("BOTTOMLEFT", O.content, "BOTTOM", 6, 4)
  -- the locked card for cats without Cooking
  local L = TCF.UI.PG.Overlay(field, { w = 440, h = 200, title = "Rush Hour at the Lion's Pride", dim = 0.5 })
  S.locked = L
  L.text = Ui.Text(L.content, "GameFontHighlight", "", "CENTER"); L.text:SetPoint("TOP", 0, -6); L.text:SetWidth(410)
  L.try = Ui.Button(L.content, "Try a free shift", 150, 22, function()
    L:Close(); S.tried = true
    if not S.sh then newShift() end
  end)
  L.try:SetPoint("BOTTOM", 0, 8)
  buildSide(page)
  -- the shift runs on real time: a slow frame catches up in 1/60 s steps (up to 4 seconds a frame, which
  -- only a stall could pass), so a low frame rate never slows the clock, the patience or the glow
  TCF.UI.PG.Driver(page, { step = 1 / 60, max = 240, onStep = function(dt) UIK.Step(dt) end, onRender = function(e) UIK.Render(e) end })
end

function UIK.CheckLocked()
  if not S then return end
  local st = TCF:KitchenState()
  if TCF:KitchenOpen() then S.locked:Hide(); return end
  local L = S.locked
  if S.tried and not st.freeTry then return end
  if locked() or (S.result and S.result:IsOpen()) then return end
  L.text:SetText("Rush Hour is the Cooking game. Cooking opens as your business grows.\n\n" ..
    (st.freeTry and "Your free practice shift is used. Come back when your cat has learned Cooking."
      or "You can work one free practice shift in the Lion's Pride now. It pays nothing, it's just to see how it feels."))
  setShown(L.try, not st.freeTry)
  if not L:IsOpen() then L:Open() end
end

-- the bell shows whenever a shift waits to start
refreshStart = function()
  local sh = S.sh
  local show = sh and not sh.begun and not sh.done
  setShown(S.start, show)
  if show then
    local st = TCF:KitchenState()
    local n = TCF:PGCharges(KD().KEY)
    local sub
    if sh.free then sub = "A free practice shift"
    elseif st.saveFresh or n < 1 then sub = "A practice shift"
    else sub = string.format("A Fresh shift (%d ready)", n) end
    if sh.cfg.hard then sub = sub .. ", Dragonbreath Hour" end
    if S.startShown ~= sub then S.startShown = sub; S.startSub:SetText(sub) end
  end
end
UIK.RefreshStart = function() if S then refreshStart() end end

---------------------------------------------------------------- the view
function UIK.SelectTab(key)
  if not view then return end
  if key == "play" and stale() and not (S.result and S.result:IsOpen()) then newShift() end
  view.tabKey = key
  for _, b in ipairs(view.tabs) do
    if b.key == key then b:LockHighlight() else b:UnlockHighlight() end
  end
  for k, p in pairs(view.pages) do setShown(p, k == key) end
  UIK.Refresh()
end

function UIK.Refresh()
  if not (view and S) then return end
  -- another cat now: its own shift (one in progress stays with the cat that started it)
  if S.cls ~= KD().Cls(TCF) and not locked() then
    S.result:Hide(); S.stamp:Hide(); S.locked:Hide(); S.tried = nil
    newShift()
  end
  local k = view.tabKey or "play"
  if k == "play" then
    if stale() and not (S.result and S.result:IsOpen()) then newShift() end
    UIK.DrawStove(); UIK.RefreshSide(); refreshStart(); UIK.CheckLocked()
  elseif UIK.Hub and UIK.Hub.Refresh then UIK.Hub.Refresh(k) end
  -- (the sign's sub line is 134 px: the Kitchen Stars alone; the rank is on the side panel)
  local st = TCF:KitchenState()
  local sub = TCF:KitchenOpen() and string.format("%s %s Kitchen Stars", UIK.StarIcon(12), big(st.stars)) or "The Lion's Pride, Goldshire"
  if view.signSub ~= sub then view.signSub = sub; view:SetSign(nil, sub) end
end

-- a shift's result card as chat lines (a shift ended by Back has no card to show)
function UIK.PrintResult(res)
  if not (res and res.lines) then return end
  local n = #res.lines
  TCF:Print(n > 0 and "You left the kitchen mid-shift, so Rush Hour ended as it stood. The shift paid:"
    or "You left the kitchen mid-shift, so Rush Hour ended as it stood. Nothing was earned this time.", true)
  for i = 1, n do
    local l = res.lines[i]
    local c = l.color or { 1, 1, 1 }
    TCF:Print(string.format("  |cff%02x%02x%02x%s|r", floor((c[1] or 1) * 255), floor((c[2] or 1) * 255), floor((c[3] or 1) * 255), tostring(l.text or "")), true)
  end
end

local function build(win)
  local Ui = U()
  view = TCF.UI.PG.Takeover(win, { key = "kitchen", title = "Rush Hour", sub = "The Lion's Pride, Goldshire", icon = "INV_Misc_Food_15",
    backTip = "Back to the Professions page. A shift in progress is finished as it stands, and what it paid is listed in chat. One you leave for another tab is finished too, and its result card waits for you here.",
    onOpen = function(v)
      if TCF:KitchenOpen() then
        local stars, shifts, gold = TCF:KitchenCollect()
        if stars > 0 then
          local msg = string.format("Your Night Crew worked %d %s and made %s Kitchen Stars while you were away", shifts, shifts == 1 and "shift" or "shifts", big(stars))
          if (gold or 0) > 0 then msg = msg .. string.format(", and %s Trade Gold in tips", TCF.GoldStr and TCF.GoldStr(gold) or big(gold)) end
          TCF:Print(msg .. ".")
        end
      end
      if not S.sh or S.sh.done then newShift() end
      UIK.SelectTab(v.tabKey or "play")
    end,
    -- shown again (back from another main tab, or the window reopened): the cat, its upgrades and
    -- recipes may have changed meanwhile, so a shift not begun yet is made again
    onShow = function(v) if not locked() then UIK.Refresh() end end,
    onClose = function(v)
      if locked() then
        -- Back mid-shift: the view is gone, so what the shift paid goes to chat instead of the card
        UIK.PrintResult(KD().Abandon(TCF, S.sh))
        S.result:Hide(); S.stamp:Hide()
      end
      S.locked:Hide()
      S.sh = nil
    end })
  UIK.view = view
  -- hidden while still open (another main tab, or the window closed): a shift in progress is finished
  -- as it stands, as with Back, so it never sits frozen (no free pause, and the Night Crew and the
  -- upgrades don't wait on it). Its result card is there when you come back.
  if view.HookScript then
    view:HookScript("OnHide", function(v) if v.open and locked() then UIK.Finish() end end)
  end
  view.tabs, view.pages = {}, {}
  for i, t in ipairs(UIK.TABS) do
    local b = Ui.Button(view.top, t.name, 130, 24, function()
      TCF:PlaySound("click")
      if t.key ~= "play" and locked() then TCF:Print("Finish your shift first."); return end
      UIK.SelectTab(t.key)
    end)
    b:SetPoint("TOPLEFT", (i - 1) * 134, 0)
    b.key = t.key
    Ui.Tip(b, function(tt) tt:AddLine(t.name, 1, 0.82, 0); tt:AddLine(t.tip, 1, 1, 1, true) end)
    view.tabs[i] = b
    local p = CreateFrame("Frame", nil, view.area); p:SetAllPoints(); p:Hide()
    view.pages[t.key] = p
  end
  local help = Ui.Button(view.top, "How it works", 120, 24, function() UIK.Help() end)
  help:SetPoint("TOPRIGHT", 0, 0)
  buildPlay(view.pages.play)
  if UIK.Hub and UIK.Hub.Build then UIK.Hub.Build(view) end
  -- the help card
  -- (above every card of the kitchen and the tabs: the locked card, the result card, the Apron confirm)
  local H = TCF.UI.PG.Overlay(view.area, { w = 640, h = 420, title = "Rush Hour at the Lion's Pride", dim = 0.5, level = 150 })
  view.help = H
  H.text = Ui.Text(H.content, "GameFontHighlightSmall", "", "LEFT"); H.text:SetPoint("TOPLEFT", 12, -4); H.text:SetWidth(604)
  UIK.HelpText()
  local ok = Ui.Button(H.content, "Got it", 120, 22, function() H:Close() end); ok:SetPoint("BOTTOM", 0, 6)
  return view
end

-- the help card, with this cat's own numbers
function UIK.HelpText()
  if not (view and view.help) then return end
  local st = TCF:KitchenState()
  local open = TCF:KitchenOpen()
  view.help.text:SetText(table.concat({
    "|cffffd100Cook.|r Innkeeper Farley lends you the kitchen of the Lion's Pride for a 75 second shift. Ring the bell and customers pin tickets on the rail. Each ticket shows a dish and its ingredients. Click the ingredients on the larder shelf to drop them in the pot (click one in the pot to take it out). A pot that is cooking keeps its dish: start the next one in a free pot.",
    "|cffffd100Plate.|r A pot with the right ingredients fills its ring and then glows gold. Click it while it glows to plate the dish: the bright middle of the glow is a Perfect plate, worth more. Wait too long and it burns, and a burnt pot can catch fire. Click a fire a few times to put it out.",
    "|cffffd100Serve.|r The dish lands in your paw. Click the ticket that ordered it. Serve quickly, keep a combo going and look out for VIPs (double score, half the patience). A wrong dish breaks your combo. Plating another dish moves the one in your paw to the pass. Leaving the kitchen mid-shift ends the shift as it stands.",
    string.format("|cffffd100The menu.|r Tickets ask for the dishes your cat knows, plus two house dishes. Finer dishes score more, and the menu grows with your recipes: Lunch Rush at %d, Dinner Rush at %d (tier 4 dishes join, par is 10%% higher) and Feast Service at all %d (Pinchy's Luxury Feast joins).", KD().LUNCH, KD().DINNER, KD().FEAST),
    string.format("|cffffd100Medals and tips.|r Reach par for Gold, three quarters of it for Silver, half for Bronze. Medals raise your kitchen rank, which opens new stations. A Fresh shift (you store %d, one comes back every 8 hours%s) pays Trade Gold tips, up to %d seconds of your cat's own income at par. It also teaches Cooking, and a Perfect plate can become a Chef's Special.", KD().FRESH_MAX, open and "" or " once Cooking is open", KD().TipCap(st)),
    "|cffffd100Kitchen Stars.|r Every dish earns Kitchen Stars. They buy upgrades: sharper knives, a second burner, the grill, the Night Crew who cook while you're away, and more. From rank 6 you can Hang Up the Apron to start a new run for Toques, which raise your Kitchen Stars for good.",
    "|cffffd100Regulars.|r Twelve familiar faces from all over Azeroth eat at the Lion's Pride. Serve a regular their favourite dish 10 times and they leave you a gift.",
  }, "\n\n"))
end
function UIK.Help()
  if view and view.help then UIK.HelpText(); view.help:Open() end
end

function UIK.Open(tab)
  if not TCF.window and TCF.CreateWindow then TCF:CreateWindow() end
  local win = TCF.window
  if not win then return false end
  if not win:IsShown() then win:Show() end
  if not view then build(win) end
  if tab then view.tabKey = tab end
  view:Open()
  -- the first time on this account, the help card explains the game
  local a = TCF:PGAccount(KD().KEY)
  if not a.helped then a.helped = true; UIK.Help() end
  return true
end
TCF.OpenRushHour = function(tab) return UIK.Open(tab) end

-- refresh while open, a second at a time (the charges, the crew, the timers)
do
  local acc = 0
  local f = CreateFrame and CreateFrame("Frame")
  if f and f.SetScript then
    f:SetScript("OnUpdate", function(_, e)
      acc = acc + (e or 0)
      if acc < 1 then return end
      acc = 0
      if view and view:IsOpen() and view:IsShown() then
        -- (the play tab makes a new shift only when the cat changed: Refresh would redraw it all)
        if view.tabKey ~= "play" or (S and S.cls ~= KD().Cls(TCF) and not locked()) then UIK.Refresh()
        else UIK.RefreshSide(); refreshStart() end
      end
    end)
  end
end

---------------------------------------------------------------- the Professions page header button
function UIK.HeaderButton(page, win, anchor)
  local Ui = U()
  local btn = CreateFrame("Button", nil, page)
  btn:SetSize(24, 24)
  btn:SetPoint("LEFT", anchor, "RIGHT", 6, 0)
  level(btn, page, 6)
  btn.tex = tex(btn, "ARTWORK", TCF.Icon("INV_Misc_Food_15")); btn.tex:SetAllPoints(); btn.tex:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  btn.ring = tex(btn, "OVERLAY", KIT .. "ring"); btn.ring:SetPoint("TOPLEFT", -9, 9); btn.ring:SetPoint("BOTTOMRIGHT", 9, -9)
  btn.ring:SetVertexColor(1, 0.75, 0.3); add(btn.ring)
  btn:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
  btn:SetScript("OnClick", function() TCF:PlaySound("click"); UIK.Open() end)
  Ui.Tip(btn, function(tt)
    tt:AddLine("Rush Hour at the Lion's Pride", 1, 0.82, 0)
    if TCF:KitchenOpen() then
      local n, mx = TCF:PGCharges(KD().KEY)
      tt:AddLine("Run the busiest kitchen in Goldshire for Kitchen Stars, Trade Gold tips, Cooking skill and Chef's Specials.", 1, 1, 1, true)
      tt:AddLine(string.format("%d of %d Fresh shifts ready.", n, mx), 0.6, 1, 0.6)
      local st = TCF:KitchenState()
      if st.shifts > 0 or st.toques > 0 then
        local rank, row = TCF:KitchenRank(st)
        tt:AddLine(string.format("Kitchen rank %d (%s), %s Kitchen Stars.", rank, row.name, big(st.stars)), 0.8, 0.8, 0.8)
      end
    else
      tt:AddLine("The Cooking mini-game. It opens with Cooking, and every cat can try one free practice shift first.", 1, 1, 1, true)
    end
  end)
  page.kitchenBtn = btn
  return btn
end
function UIK.HeaderRefresh(page)
  local b = page and page.kitchenBtn
  if not b then return end
  local st = TCF:KitchenState()
  local open = TCF:KitchenOpen()
  local show = open or not st.freeTry
  setShown(b, show)
  if show and open then setShown(b.ring, TCF:PGCharges(KD().KEY) > 0) else b.ring:Hide() end
end
TCF.UI.PROF_HEADER = TCF.UI.PROF_HEADER or {}
do
  local have = false
  for _, h in ipairs(TCF.UI.PROF_HEADER) do if h.key == "kitchen" then have = true end end
  if not have then
    table.insert(TCF.UI.PROF_HEADER, { key = "kitchen", build = UIK.HeaderButton, refresh = UIK.HeaderRefresh })
  end
end

---------------------------------------------------------------- the Cooking view's button (UI_Professions.lua hook)
function TCF.UI.KitchenCookAttach(cookView, win)
  local Ui = U()
  local b = Ui.Button(cookView, "Rush Hour", 190, 22, function() TCF:PlaySound("click"); UIK.Open() end)
  b:SetPoint("TOPLEFT", 340, -50)
  b.ring = tex(b, "BACKGROUND", KIT .. "glow"); b.ring:SetPoint("TOPLEFT", -12, 10); b.ring:SetPoint("BOTTOMRIGHT", 12, -10)
  b.ring:SetVertexColor(1, 0.7, 0.3); add(b.ring); b.ring:SetAlpha(0.6); b.ring:Hide()
  Ui.Tip(b, function(tt)
    tt:AddLine("Rush Hour at the Lion's Pride", 1, 0.82, 0)
    tt:AddLine("The Cooking mini-game: run the Lion's Pride kitchen in Goldshire for a 75 second shift. Dishes you serve there teach Cooking without using your ingredients.", 1, 1, 1, true)
    if TCF:KitchenOpen() then
      local n, mx = TCF:PGCharges(KD().KEY)
      tt:AddLine(string.format("%d of %d Fresh shifts ready.", n, mx), 0.6, 1, 0.6)
    end
  end)
  UIK.cookBtn = b
end
function TCF.UI.KitchenCookRefresh()
  local b = UIK.cookBtn
  if not b then return end
  local open = TCF:KitchenOpen()
  local n = open and TCF:PGCharges(KD().KEY) or 0
  b:SetText(open and string.format("Rush Hour  (%d Fresh)", n) or "Rush Hour")
  setShown(b.ring, n > 0)
end

---------------------------------------------------------------- test tools
if TCF.RegisterTestBoost then
  TCF.RegisterTestBoost("Rush Hour", "kitchen_open", "Open Rush Hour", function() return UIK.Open() end, { all = true })
end
if TCF.RegisterTestDayReset and KD() and KD().TestDayReset then TCF.RegisterTestDayReset("kitchen", KD().TestDayReset) end
if TCF.PG and TCF.PG.RegisterBoosts then TCF.PG.RegisterBoosts() end

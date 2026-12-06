-- TapCatForever: Cross-Pollination (1.8.0), the Herbalism mini-game's screen. A takeover view (the
-- shared scene kit, UI_ProfGames.lua) with four tabs: Play (the flower bed), Grove (upgrades and the
-- hive), Journal (the Hybrid Journal) and Swarm (Royal Jelly and Grove Mastery). This file draws the
-- bed and the side panel; UI_GroveHub.lua draws the other three tabs and the garden's Bless button.
-- The rules are Grove.lua, the bed GroveBed.lua, the data GroveData.lua. Every texture is made once
-- (pools); nothing is created while a round runs.
--
-- API (TCF.UI.GV)
--   UIG.Open(tab)      opens the view (tab: "play", "grove", "journal", "swarm")
--   UIG.view           the takeover, once built   UIG.S   the Play scene's state (tests)
--   UIG.CursorOverride a test hook: fn() -> x, y in bed units
--   UIG.HeaderButton(page, win, anchor) -> button   (the Professions page header)
local ADDON, TCF = ...
local floor, min, max, abs = math.floor, math.min, math.max, math.abs
local sin, cos, pi = math.sin, math.cos, math.pi
local random = math.random

TCF.UI = TCF.UI or {}
local UIG = TCF.UI.GV or {}
TCF.UI.GV = UIG
local ART = TCF.ART_PATH .. "grove\\"
UIG.ART = ART
local KIT = TCF.ART_PATH .. "profgames\\"
UIG.KIT = KIT

local GOLD, GREY, WHITE, GREEN, BLUE, PURPLE, RED = { 1, 0.82, 0.2 }, { 0.7, 0.7, 0.7 }, { 1, 1, 1 }, { 0.45, 1, 0.45 }, { 0.55, 0.8, 1 }, { 0.78, 0.55, 1 }, { 1, 0.4, 0.35 }
local FIELD_X, FIELD_Y = 0, 0
local SIDE_W = 238
UIG.TABS = {
  { key = "play", name = "Play", tip = "Fly your bumblebee between flowers for Nectar. Fresh rounds also pay Trade Gold, Blessed Seeds and rare herbs." },
  { key = "grove", name = "Grove", tip = "Spend Nectar on upgrades, and build the Bee Hive that makes Nectar while you're away." },
  { key = "journal", name = "Hybrid Journal", tip = "The 12 crosses you can find. Every 3 grow your garden faster, for good." },
  { key = "swarm", name = "Swarm", tip = "Start a new run for Royal Jelly: more Nectar for good, and Grove Mastery perks." },
}

local function GV() return TCF.GV end
local function U() return TCF.UI end
local function big(n) return TCF.FormatBig and TCF.FormatBig(floor(n or 0)) or tostring(floor(n or 0)) end
local function hex(c) return string.format("|cff%02x%02x%02x", floor(c[1] * 255), floor(c[2] * 255), floor(c[3] * 255)) end
local function icon(path, size) return "|T" .. path .. ":" .. (size or 14) .. ":" .. (size or 14) .. "|t" end
UIG.NectarIcon = function(size) return icon(ART .. "honey", size) end
UIG.JellyIcon = function(size) return icon(ART .. "jelly", size) end
UIG.SeedIcon = function(size) return icon(ART .. "seed", size) end
UIG.Big, UIG.Hex = big, hex
UIG.COLORS = { gold = GOLD, grey = GREY, white = WHITE, green = GREEN, blue = BLUE, purple = PURPLE, red = RED }
-- made once for the per-frame drawing (no strings or tables built while a round runs)
local HEX_GREEN, HEX_PURPLE, HEX_GOLD = hex(GREEN), hex(PURPLE), hex(GOLD)
local TEX_BEE = { ART .. "bee1", ART .. "bee2" }
local TEX_WASP = { ART .. "wasp1", ART .. "wasp2" }
local TEX_HORNET = { ART .. "hornet1", ART .. "hornet2" }
local FX_GOLD_SPARK, FX_CALM, FX_PLAGUE = { size = 0.5 }, { size = 0.5 }, { color = { 0.6, 0.85, 0.35 }, size = 0.6 }

---------------------------------------------------------------- small widgets
local function tex(parent, layer, path, w, h)
  local t = parent:CreateTexture(nil, layer or "ARTWORK")
  if path then t:SetTexture(path) end
  if w then t:SetSize(w, h or w) end
  return t
end
-- place a texture's centre at (x, y) from the top left of its parent (y down)
local function at(t, x, y)
  t:ClearAllPoints(); t:SetPoint("CENTER", t:GetParent(), "TOPLEFT", x, -y)
end
local function setShown(f, on) if on then f:Show() else f:Hide() end end
local function add(t) if t.SetBlendMode then t:SetBlendMode("ADD") end end
local function rot(t, a) if t.SetRotation then pcall(t.SetRotation, t, a) end end
UIG.tex, UIG.at, UIG.setShown, UIG.add = tex, at, setShown, add

local function seedName(k) local sd = TCF.SEED_BY_KEY and TCF.SEED_BY_KEY[k]; return sd and sd[2] or tostring(k) end
local function seedIcon(k) local sd = TCF.SEED_BY_KEY and TCF.SEED_BY_KEY[k]; return TCF.Icon(sd and sd[3] or "INV_Misc_Flower_02") end
UIG.SeedName, UIG.SeedIconPath = seedName, seedIcon
local function spColor(i) return GV().SPECIES_COLORS[i] or WHITE end

local S
local view

---------------------------------------------------------------- the Play scene
local MAXF, MAXW, MAXL = 8, 4, 6
local TIMER_W = 180   -- the round timer bar in the HUD
local COMBO_W = 36    -- the Waggle Dance meter over the bee
local INFO_X = 368    -- the Professions header readout: just past the skill bar (x 200-360)

local function newRound()
  if not S then return end
  if S.round and S.round.begun and not S.round.done then return end
  local st = TCF:GroveState()
  local r, why = TCF:GroveNewRound({ bed = st.bed })
  S.round, S.why = r, why
  S.unseen = nil
  S.cls = TCF.db and TCF.db.class
  S.res, S.gustT, S.gustWarn, S.newFound = nil, 0, 0, {}
  S.parts:Clear(); S.floats:Clear()
  if S.combo then S.combo.k = nil end
  if S.result then S.result:Hide() end
  S.stamp:Hide()
  UIG.DrawBed()
end
UIG.NewRound = function() newRound() end

-- the bed's still parts: the background, the plague, the smoke pot, the hive
function UIG.DrawBed()
  local r = S.round
  if not r then
    for _, f in ipairs(S.fl) do f.root:Hide() end
    for _, w in ipairs(S.wasp) do w.t:Hide() end
    S.bee:Hide(); S.startTex:Hide(); S.startText:Hide(); S.startRing:Hide(); S.hiveTex:Hide(); S.helper:Hide(); S.smoke:Hide()
    for _, q in ipairs(S.plague) do q:Hide() end
    for _, d in ipairs(S.dots) do d:Hide() end
    return
  end
  S.bg:SetTexture(ART .. "bed_" .. r.bed.key)
  local bed = r.bedObj
  for i, f in ipairs(S.fl) do
    local fl = bed.flowers[i]
    setShown(f.root, fl ~= nil)
    if fl then local c = spColor(fl.sp); f.petals:SetVertexColor(c[1], c[2], c[3]) end
  end
  for i, w in ipairs(S.wasp) do setShown(w.t, bed.wasps[i] ~= nil) end
  for i, q in ipairs(S.plague) do
    local d = bed.plague[i]
    setShown(q, d ~= nil)
    if d then at(q, d.x, d.y) end
  end
  setShown(S.smoke, bed.smoke ~= nil)
  if bed.smoke then at(S.smoke, bed.smoke.x, bed.smoke.y); S.smoke:SetAlpha(1); S.smoke:SetDesaturated(false) end
  setShown(S.hiveTex, bed.helper ~= nil)
  setShown(S.helper, bed.helper ~= nil)
  S.bee:Show()
  S.startTex:Show(); S.startText:Show()
  at(S.startTex, GV().START_X, GV().START_Y)
  S.startText:ClearAllPoints(); S.startText:SetPoint("TOP", S.field, "TOPLEFT", GV().START_X, -(GV().START_Y + 50))
  UIG.Render(0)
end

local function cursor()
  if UIG.CursorOverride then return UIG.CursorOverride() end
  local x, y, inside = TCF.UI.PG.CursorIn(S.field)
  if not inside then return nil end
  return x, y
end

local function hybridName(key)
  local h = key and GV().HYBRID_BY_KEY[key]
  return h and h.name
end

local function events()
  local bed = S.round.bedObj
  local ev = bed.events
  local st = TCF:GroveState()
  for i = 1, #ev do
    local e = ev[i]
    local k = e.kind
    local col = type(e.a) == "number" and spColor(e.a) or WHITE
    if k == "collect" or k == "collect_hybrid" then
      S.parts:Emit(e.x, e.y, 6, "pollen", { color = k == "collect_hybrid" and GV().CROSS_COLOR or col })
      TCF:PGSound("click", 3)
    elseif k == "collect_gold" then
      S.parts:Emit(e.x, e.y, 10, "sparkle", { color = GV().GOLD_COLOR, size = 0.8 })
      S.floats:Add("Golden pollen", e.x, e.y - 30, GOLD)
      TCF:PGSound("loot", 2)
    elseif k == "pol" then
      S.parts:Emit(e.x, e.y, 7, "petals", { color = col })
      S.parts:Emit(e.x, e.y, 1, "ring", { size = 0.5, color = col })
      -- chains only count with Waggle Dance (a combo bonus); without it every pollination is a plain +1
      local chain = (bed.comboCap or 0) > 0 and (bed.stats.chain or 1) or 1
      S.floats:Add(chain >= 2 and string.format("+1  Chain %d", chain) or "+1", e.x, e.y - 28, chain >= 3 and GOLD or GREEN, chain >= 5)
      TCF:PGSound("loot", 4)
    elseif k == "cross" or k == "triple" then
      S.parts:Emit(e.x, e.y, 14, "sparkle", { color = GV().CROSS_COLOR })
      S.parts:Emit(e.x, e.y, 1, "ring", { size = 0.9, color = GV().CROSS_COLOR })
      local name = hybridName(e.b)
      if name and not st.journal[e.b] and not S.newFound[e.b] and not (S.round and S.round.free) then
        S.newFound[e.b] = true
        S.banner:Play("New hybrid: " .. name, "It goes into your Hybrid Journal when the round ends", PURPLE)
        TCF:PGSound("level", 1)
      else
        S.floats:Add(name or (k == "triple" and "Triple cross" or "Cross"), e.x, e.y - 30, PURPLE, name ~= nil)
        TCF:PGSound("loot", 3)
      end
    elseif k == "gold" then
      S.parts:Emit(e.x, e.y, 12, "coins", { power = 0.6, size = 0.8 })
      S.parts:Emit(e.x, e.y, 10, "sparkle", { color = GV().GOLD_COLOR })
      S.floats:Add(S.round.bed.golden2x and "Golden flower +50" or "Golden flower +25", e.x, e.y - 30, GOLD, true)
      TCF:PGSound("loot", 3)
    elseif k == "knock" then
      S.shake:Kick(6, 0.25)
      S.parts:Emit(e.x, e.y, 6, "pollen", { color = col, power = 3 })
      S.floats:Add(e.b and "Stung by a hornet" or "A wasp knocked off your pollen", e.x, e.y - 26, RED)
      TCF:PGSound("click", 2)
    elseif k == "bump" then
      S.shake:Kick(3, 0.15)
    elseif k == "dodge" then
      S.floats:Add("Dodged", e.x, e.y - 26, GREEN)
    elseif k == "spoil" then
      S.parts:Emit(e.x, e.y, 8, "steam", { color = { 0.6, 0.85, 0.35 } })
      S.floats:Add("The Plaguebloom spoiled your pollen", e.x, e.y - 34, { 0.7, 0.9, 0.4 })
      TCF:PGSound("click", 2)
    elseif k == "fade" then
      S.floats:Add("Pollen faded", e.x, e.y - 26, GREY)
    elseif k == "gustwarn" then
      S.gustWarn, S.gustDir = 0.9, e.a
    elseif k == "gust" then
      S.gustT, S.gustDir = 1.3, e.a
      S.shake:Kick(3, 0.3)
      for j = 1, 3 do
        S.parts:Emit(e.a > 0 and 10 or GV().BW - 10, 80 + j * 90, 4, "leaves", { angle = e.a > 0 and 0 or pi, spread = 0.4, power = 3 })
      end
      TCF:PGSound("click", 2)
    elseif k == "calm" then
      S.parts:Emit(e.x, e.y, 14, "steam")
      S.banner:Play("Smoke pot", "The wasps are calm for 5 seconds", WHITE)
    elseif k == "golden" then
      S.parts:Emit(e.x, e.y, 14, "sparkle", { color = GV().GOLD_COLOR })
      S.floats:Add("A golden flower", e.x, e.y - 34, GOLD, true)
      TCF:PGSound("loot", 2)
    elseif k == "helper" then
      S.parts:Emit(e.x, e.y, 5, "petals", { color = col })
      S.floats:Add("+1 helper", e.x, e.y - 26, { 1, 0.9, 0.5 })
    end
  end
  for i = #ev, 1, -1 do ev[i] = nil end
end

-- quiet: the round is finished off screen (the window hid or the game is logging out), so no
-- sound, particles or stamp, only the result card waiting for the player's return
local function finish(quiet)
  local r = S.round
  local res = TCF:GroveFinish(r)
  S.res = res
  if not res then return end
  if not quiet then
    local bee = r.bedObj.bee
    S.parts:Emit(bee.x, bee.y, 18, "petals", { color = { 1, 0.85, 0.5 } })
    if (res.gold or 0) > 0 then S.parts:Emit(GV().BW / 2, GV().BH / 2, 16, "coins", { power = 0.8 }) end
    S.stamp:Play(res.grade, S.parts)
    if res.grade.key == "S" then TCF:PGSound("level", 1) else TCF:PGSound("loot", 2) end
  end
  UIG.ShowResult(res)
  UIG.RefreshSide()
end
UIG.Finish = function() if S and S.round and S.round.begun and not S.round.done then finish() end end

-- the play page hid with a round in flight: another main-window tab, the TapCat window closed, or the
-- view closed with Back. The round can't go on unseen (its clock stops with the page, and a reload would
-- lose it with its Fresh charge), so it is finished as it stands and paid to the cat that began it. Its
-- result card waits on the Play tab (S.unseen keeps it past Back), and `tell` says what it paid in chat.
function UIG.FinishHidden(tell)
  if not (S and S.round and S.round.begun and not S.round.done) then return false end
  local r = S.round
  local other = r.cls and r.cls ~= (TCF.db and TCF.db.class)
  local res
  if other then res = TCF:GroveFinish(r) else finish(true); res = S.res; S.unseen = res and true or nil end
  if tell then
    local msg = "Your Cross-Pollination round was finished as it stood when you left it"
    if res and res.grade and not res.free then
      msg = msg .. string.format(": Grade %s, +%s Nectar", res.grade.name or res.grade.key, big(res.nectar))
      if (res.gold or 0) > 0 and TCF.GoldStr then msg = msg .. ", +" .. TCF.GoldStr(res.gold) .. " Trade Gold" end
    end
    msg = msg .. (other and "." or ". Its results wait on the Play tab.")
    TCF:Print(msg)
  end
  return true
end
local function onPlayHidden() UIG.FinishHidden(true) end

-- the player switched cats with the view open: a round belongs to the cat it was made for, so a round
-- not begun is made again for this cat, and a begun one is finished as it stands for the cat that began
-- it (GroveFinish pays that cat). Returns true when the round changed.
function UIG.CheckCat()
  if not (S and S.round) then return false end
  local cls = TCF.db and TCF.db.class
  local own = S.round.cls or S.cls
  if own == cls then return false end
  local r = S.round
  if r.begun and not r.done then
    TCF:GroveFinish(r)
    local cl = TCF.CLASS_BY_KEY and TCF.CLASS_BY_KEY[own]
    TCF:Print(string.format("Your %s cat's Cross-Pollination round was finished as it stood when you switched cats. Its rewards went to that cat.", cl and cl.name or "other"))
  end
  if S.result then S.result:Hide() end
  if S.stamp then S.stamp:Hide() end
  if S.locked then S.locked:Hide() end
  S.tried = nil
  S.round = nil
  newRound()
  if view and view.tabKey == "play" then UIG.RefreshSide(); UIG.CheckLocked() end
  return true
end

function UIG.Step(dt)
  if not (S and S.round) then return end
  if UIG.CheckCat() then return end
  if S.round.done then return end
  local r = S.round
  local bed = r.bedObj
  local x, y = cursor()
  if x then bed:SetCursor(x, y) end
  bed:Step(dt)
  if not r.begun and bed.hover == "start" and bed.hoverFrac >= 1 then
    local fresh = TCF:GroveBegin(r)
    if not r.begun then return end
    S.banner:Play(r.free and "Free practice round" or (fresh and "Fresh round" or "Practice round"),
      r.free and "Nothing is paid, it's just to see how it feels"
      or (fresh and "Trade Gold, Blessed Seeds, rare herbs and double Nectar" or "Nectar and a little Herbalism skill"),
      fresh and GOLD or WHITE)
    S.parts:Emit(GV().START_X, GV().START_Y, 20, "petals", { color = { 1, 1, 1 } })
    TCF:PGSound("click", 2)
    UIG.RefreshSide()
  end
  if #bed.events > 0 then events() end
  if bed:Done() then finish() end
end

local ACTION_COL = { collect = WHITE, collect_hybrid = PURPLE, collect_gold = GOLD, pol = GREEN, cross = PURPLE, triple = PURPLE, gold = GOLD }

local function renderFlowers(bed, r, t, e)
  local GVt = GV()
  local carrying = #bed.loads > 0
  for i, f in ipairs(S.fl) do
    local fl = bed.flowers[i]
    if fl then
      at(f.root, fl.x, fl.y)
      local c = fl.golden and GVt.GOLD_COLOR or spColor(fl.sp)
      local glow = fl.state == "glow"
      local bob = glow and (1 + 0.05 * sin(t * 3 + fl.phase)) or 1
      local size = (glow and 50 or (fl.state == "bloom" and 46 or 42)) * bob
      f.petals:SetSize(size, size); f.center:SetSize(size * 0.42, size * 0.42); f.leaves:SetSize(size * 1.1, size * 1.1)
      if glow then
        f.petals:SetVertexColor(c[1], c[2], c[3]); f.petals:SetAlpha(1); f.center:SetVertexColor(1, 1, 1)
        local gc = fl.golden and GVt.GOLD_COLOR or (fl.hybrid and GVt.CROSS_COLOR or c)
        f.glow:SetVertexColor(gc[1], gc[2], gc[3]); f.glow:SetAlpha((fl.golden and 0.75 or 0.45) + 0.2 * sin(t * 4 + fl.phase))
        local gs = (fl.golden and 120 or 92) * bob
        f.glow:SetSize(gs, gs); f.glow:Show()
      elseif fl.state == "bloom" then
        f.petals:SetVertexColor(c[1], c[2], c[3]); f.petals:SetAlpha(0.95); f.center:SetVertexColor(1, 1, 1); f.glow:Hide()
      else
        f.petals:SetVertexColor(c[1] * 0.5 + 0.15, c[2] * 0.5 + 0.15, c[3] * 0.5 + 0.15); f.petals:SetAlpha(0.8)
        f.center:SetVertexColor(0.6, 0.55, 0.45); f.glow:Hide()
      end
      -- a purple star where carried pollen would make a cross
      local kind = glow and r.begun and bed:Action(fl) or nil
      local star = (kind == "cross" or kind == "triple") and carrying
      setShown(f.badge, star)
      if star then local s = 18 + 3 * sin(t * 6); f.badge:SetSize(s, s) end
      -- the hover ring: big and faint to small and bright as it fills
      if bed.hover == i and bed.hoverFrac > 0 and kind then
        local p = bed.hoverFrac
        local ac = ACTION_COL[kind] or WHITE
        f.ring:SetVertexColor(ac[1], ac[2], ac[3]); f.ring:SetSize(110 - 50 * p, 110 - 50 * p); f.ring:SetAlpha(0.35 + 0.65 * p); f.ring:Show()
      else f.ring:Hide() end
      if fl.golden and random() < e * 6 then
        FX_GOLD_SPARK.color = GVt.GOLD_COLOR
        S.parts:Emit(fl.x + random(-20, 20), fl.y + random(-20, 20), 1, "sparkle", FX_GOLD_SPARK)
      end
    end
  end
end

-- the Waggle Dance meter: shown while a chain of 2 or more can still grow (1.5 seconds a link)
local function renderCombo(bed, b)
  local C = S.combo
  local stt = bed.stats
  local cap = bed.comboCap or 0
  local left = cap > 0 and bed.started and not bed.over and (stt.chain or 0) >= 2 and 1.5 - (bed.t - (stt.lastPol or -9)) or 0
  if left <= 0 then
    if C.on then C.on = false; C.bg:Hide(); C.fill:Hide(); C.text:Hide() end
    return
  end
  if not C.on then C.on = true; C.bg:Show(); C.fill:Show(); C.text:Show() end
  local bonus = min(cap, 0.05 * (stt.chain - 1))
  local k = bonus / cap
  at(C.bg, b.x, b.y - 34)
  C.fill:ClearAllPoints(); C.fill:SetPoint("LEFT", C.bg, "LEFT", 2, 0)
  C.fill:SetWidth(max(1, COMBO_W * min(1, left / 1.5)))
  C.fill:SetVertexColor(0.45 + 0.55 * k, 0.95 - 0.13 * k, 0.4 - 0.2 * k)
  if C.k ~= stt.chain then
    C.k = stt.chain
    C.text:SetText(string.format("%s+%d%%|r", k >= 1 and HEX_GOLD or HEX_GREEN, floor(bonus * 100 + 0.5)))
  end
  C.text:ClearAllPoints(); C.text:SetPoint("BOTTOM", C.bg, "TOP", 0, 1)
end

local function renderBugs(bed, t, e)
  local GVt = GV()
  local b = bed.bee
  at(S.bee, b.x, b.y)
  renderCombo(bed, b)
  local frame = floor(t * 24) % 2
  S.bee:SetTexture(TEX_BEE[frame + 1])
  if b.face < 0 then S.bee:SetTexCoord(1, 0, 0, 1) else S.bee:SetTexCoord(0, 1, 0, 1) end
  rot(S.bee, max(-0.35, min(0.35, -b.vy / 900)) * b.face)
  S.bee:SetAlpha(b.inv > 0 and (floor(t * 16) % 2 == 0 and 0.35 or 1) or 1)
  -- the pollen it carries, in a little cluster behind it
  for i, d in ipairs(S.dots) do
    local l = bed.loads[i]
    if l then
      local a = (i - (#bed.loads + 1) / 2) * 0.55
      at(d, b.x - cos(a) * 20 * b.face, b.y + 8 + sin(a) * 12)
      local c = l.golden and GVt.GOLD_COLOR or (l.hybrid and GVt.CROSS_COLOR or spColor(l.sp))
      d:SetVertexColor(c[1], c[2], c[3])
      d:SetAlpha(l.golden and 1 or (1 - 0.6 * min(1, l.age / l.life)))
      d:Show()
    else d:Hide() end
  end
  -- wasps and hornets
  local calm = (bed.calm or 0) > 0
  for i, w in ipairs(S.wasp) do
    local d = bed.wasps[i]
    if d then
      at(w.t, d.x, d.y)
      local fr = floor(t * 22 + i) % 2
      w.t:SetTexture((d.hornet and TEX_HORNET or TEX_WASP)[fr + 1])
      local vx = d.hornet and (b.x - d.x) or (d.vx or 0)
      if vx < 0 then w.t:SetTexCoord(1, 0, 0, 1) else w.t:SetTexCoord(0, 1, 0, 1) end
      w.t:SetAlpha(calm and 0.55 or 1)
    end
  end
  if calm and #bed.wasps > 0 and random() < e * 8 then
    local w = bed.wasps[random(1, #bed.wasps)]
    S.parts:Emit(w.x, w.y, 1, "steam", FX_CALM)
  end
  -- the helper bee and its hive
  local h = bed.helper
  if h then
    at(S.hiveTex, GVt.BW - 34, GVt.BH - 22)
    at(S.helper, h.x, h.y)
    S.helper:SetTexture(TEX_BEE[frame + 1])
    local hx = -1
    if h.state == "fly" and h.a and h.b then hx = (h.t / 1.6 < 0.5) and (h.a.x - h.sx) or (h.b.x - h.a.x) end
    if hx < 0 then S.helper:SetTexCoord(1, 0, 0, 1) else S.helper:SetTexCoord(0, 1, 0, 1) end
  end
end

function UIG.Render(e)
  if not S then return end
  e = e or 0
  S.parts:Update(e); S.floats:Update(e); S.banner:Update(e)
  local dx, dy = S.shake:Update(e)
  S.field:ClearAllPoints(); S.field:SetPoint("TOPLEFT", S.page, "TOPLEFT", FIELD_X + (dx or 0), -FIELD_Y + (dy or 0))
  S.t = (S.t or 0) + e
  local r = S.round
  if not r then UIG.RefreshHud(); return end
  local bed = r.bedObj
  local t = S.t
  local GVt = GV()
  renderFlowers(bed, r, t, e)
  -- the start daisy
  if not r.begun then
    local p = bed.hover == "start" and bed.hoverFrac or 0
    local k = 1 + 0.06 * sin(t * 4)
    S.startTex:SetSize(86 * k, 86 * k)
    S.startRing:Show(); at(S.startRing, GVt.START_X, GVt.START_Y)
    S.startRing:SetSize(150 - 70 * p, 150 - 70 * p); S.startRing:SetAlpha(0.3 + 0.7 * p)
    S.startText:SetText(r.free and "Fly your bee onto the daisy to start your free round" or "Fly your bee onto the daisy to start")
  else
    S.startTex:Hide(); S.startText:Hide(); S.startRing:Hide()
  end
  renderBugs(bed, t, e)
  -- plague breathes, the smoke pot after use
  for i, q in ipairs(S.plague) do
    local d = bed.plague[i]
    if d then
      local k = 1 + 0.08 * sin(t * 2 + d.phase)
      q:SetSize(96 * k, 96 * k)
      if random() < e * 2 then S.parts:Emit(d.x, d.y - 10, 1, "steam", FX_PLAGUE) end
    end
  end
  if bed.smoke and bed.smoke.used then S.smoke:SetAlpha(0.45); S.smoke:SetDesaturated(true) end
  -- gusts: a warning streak at the edge, then streaks across the bed
  if S.gustWarn and S.gustWarn > 0 then S.gustWarn = S.gustWarn - e end
  if S.gustT and S.gustT > 0 then S.gustT = S.gustT - e end
  local dir = S.gustDir or 1
  for j, g in ipairs(S.gusts) do
    if S.gustT and S.gustT > 0 then
      local p = 1 - S.gustT / 1.3
      local x = dir > 0 and (-80 + p * (GVt.BW + 160)) or (GVt.BW + 80 - p * (GVt.BW + 160))
      at(g, x + (j - 2) * 60, 90 + j * 85)
      if dir > 0 then g:SetTexCoord(0, 1, 0, 1) else g:SetTexCoord(1, 0, 0, 1) end
      g:SetAlpha(0.85); g:Show()
    elseif S.gustWarn and S.gustWarn > 0 and j == 2 then
      at(g, dir > 0 and 50 or GVt.BW - 50, GVt.BH / 2)
      if dir > 0 then g:SetTexCoord(0, 1, 0, 1) else g:SetTexCoord(1, 0, 0, 1) end
      g:SetAlpha(0.4 + 0.4 * sin(t * 20)); g:Show()
    else g:Hide() end
  end
  UIG.RefreshHud()
end

-- the HUD runs every frame: a text is only made and set when what it shows has changed
local function setHint(text)
  if S.hintShown ~= text then S.hintShown = text; S.hint:SetText(text) end
end
function UIG.RefreshHud()
  local H = S.hud
  local r = S.round
  if not r then
    H.time:SetText(""); H.fill:SetWidth(1); H.right:SetText("")
    H.kRound, H.kSecs = nil, nil
    for _, d in ipairs(H.loads) do d:Hide() end
    setHint(S.why or "")
    return
  end
  local bed = r.bedObj
  local GVt = GV()
  for i, d in ipairs(H.loads) do
    local l = bed.loads[i]
    setShown(d, i <= bed.cap)
    if i <= bed.cap then
      if l then
        local c = l.golden and GVt.GOLD_COLOR or (l.hybrid and GVt.CROSS_COLOR or spColor(l.sp))
        d:SetVertexColor(c[1], c[2], c[3]); d:SetAlpha(l.golden and 1 or (1 - 0.6 * min(1, l.age / l.life)))
      else d:SetVertexColor(0.25, 0.25, 0.25); d:SetAlpha(0.6) end
    end
  end
  local left = r.begun and bed:Left() or GVt.ROUND_SECS
  local frac = left / GVt.ROUND_SECS
  H.fill:SetWidth(max(1, (TIMER_W - 4) * frac))
  local warn = frac < 0.2
  H.fill:SetVertexColor(warn and 1 or 0.45, warn and 0.45 or 0.85, warn and 0.35 or 0.4)
  local secs = math.ceil(left)
  if H.kRound ~= r or H.kSecs ~= secs then H.kSecs = secs; H.time:SetText(string.format("%d s", secs)) end
  local stt = bed.stats
  local pol = stt.pol + stt.helper
  local calm = (bed.calm or 0) > 0 and math.ceil(bed.calm) or 0
  local chain = ((bed.comboCap or 0) > 0 and (stt.chain or 0) >= 2 and bed.t - (stt.lastPol or -9) <= 1.5) and stt.chain or 0
  if H.kRound ~= r or H.kPol ~= pol or H.kCross ~= bed.crossLeft or H.kCalm ~= calm or H.kChain ~= chain then
    H.kRound, H.kPol, H.kCross, H.kCalm, H.kChain = r, pol, bed.crossLeft, calm, chain
    local text = string.format("%s%d|r pollinated  %s%d|r %s left", HEX_GREEN, pol, HEX_PURPLE, bed.crossLeft, bed.crossLeft == 1 and "cross" or "crosses")
    if calm > 0 then text = text .. string.format("  calm %d s", calm) end
    if chain > 0 then text = text .. string.format("  %schain %d|r", HEX_GOLD, chain) end
    H.right:SetText(text)
  end
  -- the hint under the bed
  local hint
  if r.done then hint = ""
  elseif not r.begun then
    hint = "Your bee follows the mouse, no clicking. Hover a glowing flower to collect its pollen, then a glowing flower of the same colour to pollinate it."
  elseif S.gustWarn and S.gustWarn > 0 then hint = "A gust is coming. Hold on to your bee."
  elseif #bed.loads == 0 then hint = "Collect pollen from a glowing flower."
  elseif bed.crossLeft > 0 then hint = "Same colour: pollinate. Another colour (purple star): a cross for your Hybrid Journal."
  else hint = "Pollinate glowing flowers of the same colour. Pollen fades, so keep moving." end
  setHint(hint)
end

-- the result card after a round
function UIG.ShowResult(res)
  local O = S.result
  local r = res.bed
  O.grade:SetText(string.format("%sGrade %s|r  %s%s|r", hex(res.grade.color or WHITE), res.grade.name or res.grade.key, hex(GREY), res.grade.word or ""))
  local bits = { string.format("%d pollinated", r.pol) }
  if (r.helper or 0) > 0 then bits[#bits + 1] = string.format("%d by your helper bee", r.helper) end
  bits[#bits + 1] = string.format("%d %s", r.crossN, r.crossN == 1 and "cross" or "crosses")
  if (r.golden or 0) > 0 then bits[#bits + 1] = string.format("%d golden", r.golden) end
  if (r.lost or 0) > 0 then bits[#bits + 1] = string.format("%d lost", r.lost) end
  if (r.comboCap or 0) > 0 and (r.chainBest or 0) >= 3 then bits[#bits + 1] = string.format("best chain %d", r.chainBest) end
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
  O.again:SetText(res.free and "Close" or "Play again")
  setShown(O.journal, not res.free)
  O:Open()
end

---------------------------------------------------------------- the side panel
local function curBed() return TCF:GroveState().bed end
-- a Swarm could be made right now (the Play tab nudges the player to the Swarm tab)
function UIG.SwarmReady(st)
  local GVt = GV()
  st = st or TCF:GroveState()
  if not TCF:GroveOpen() or (st.run or 0) < GVt.SWARM_RUN then return false end
  if GVt.SwarmSkillWhy and GVt.SwarmSkillWhy(TCF) then return false end
  return (TCF:GroveSwarmGain() or 0) >= GVt.SWARM_MIN
end
local function lockedRound() return S and S.round and S.round.begun and not S.round.done end
UIG.LockedRound = lockedRound

local function pairHints(species, st)
  local out = {}
  local function try(a, b, c)
    local h = GV().HybridFor(a, b, c)
    if not h then return end
    if h.known or st.journal[h.key] then
      out[#out + 1] = string.format("%s%s|r: %s + %s%s", hex(st.journal[h.key] and PURPLE or GOLD), h.name, seedName(a), seedName(b), c and (" + " .. seedName(c)) or "")
    end
  end
  for i = 1, #species do for j = i + 1, #species do try(species[i], species[j]) end end
  if #species >= 3 and (st.up.meadow or 0) >= 2 then try(species[1], species[2], species[3]) end
  -- Hybrid Lore: a flower here is part of a secret pairing (one line a flower)
  local here, told = {}, {}
  for _, s in ipairs(species) do here[s] = true end
  for k, herb in pairs(st.lore) do
    if not st.journal[k] and here[herb] then told[herb] = (told[herb] or 0) + 1 end
  end
  for _, s in ipairs(species) do
    local n = told[s]
    if n then
      out[#out + 1] = string.format("%sHybrid Lore:|r %s is part of %s.", hex(BLUE), seedName(s), n == 1 and "a secret pairing" or (n .. " secret pairings"))
      told[s] = nil
    end
  end
  return out
end

function UIG.RefreshSide()
  if not S then return end
  local side = S.side
  local st = TCF:GroveState()
  local open = TCF:GroveOpen()
  local GVt = GV()
  -- the picked bed closed again (a Swarm): the best open one is picked for you
  if open and not lockedRound() and not TCF:GroveBedOpen(st.bed, st) then
    st.bed = TCF:GroveBestBed(st)
    if S.round and not S.round.begun and not S.round.done and S.round.bedIdx ~= st.bed then newRound() end
  end
  side.nectar:SetText(UIG.NectarIcon(18) .. " " .. big(st.nectar) .. " Nectar")
  side.run:SetText(st.rj > 0 and string.format("%s this run   %s %d (+%d%%)", big(st.run), UIG.JellyIcon(12), st.rj, floor(st.rj * GVt.RJ_BONUS * 100 + 0.5))
    or string.format("%s Nectar this run", big(st.run)))
  setShown(side.pips, open); setShown(side.fresh, open); setShown(side.freshLabel, open)
  if open then side.pips:Refresh() end
  side.fresh:SetText(st.useFresh and "Using Fresh rounds" or "Saving Fresh rounds")
  -- beds
  local bi = open and curBed() or 1
  for i, b in ipairs(side.beds) do
    local ok = (open and TCF:GroveBedOpen(i, st)) or (not open and i == 1)
    b.tex:SetDesaturated(not ok); b.tex:SetAlpha(ok and 1 or 0.5)
    setShown(b.sel, i == bi)
    setShown(b.lock, not ok)
  end
  local row = GVt.BEDS[bi]
  side.bedName:SetText(string.format("%s  %sx%d Nectar|r", row.name, hex(GOLD), row.mult))
  side.bedAbout:SetText(row.about)
  -- the flowers
  local species = (S.round and S.round.species) or TCF:GroveSpecies(bi, st)
  local n = open and TCF:GroveSpeciesCount(st) or 2
  for i, b in ipairs(side.sp) do
    local k = species[i]
    setShown(b, i <= n)
    if k then
      b.tex:SetTexture(seedIcon(k)); b.tex:SetDesaturated(false)
      local c = spColor(i); b.ring:SetVertexColor(c[1], c[2], c[3]); b.ring:Show()
      b.key = k
    else
      b.tex:SetTexture(TCF.Icon("INV_Misc_QuestionMark")); b.tex:SetDesaturated(true); b.ring:Hide(); b.key = nil
    end
  end
  side.shuffle:SetEnabled(open and not lockedRound())
  setShown(side.shuffle, open)
  local hints = open and pairHints(species, st) or {}
  side.pairs:SetText(#hints > 0 and table.concat(hints, "\n") or "|cff999999No known hybrid in this pairing. Every cross makes Nectar, and some pairings hide a secret.|r")
  -- seeds and the hive
  side.seeds:SetText(open and string.format("%s %d / %d Blessed Seeds", UIG.SeedIcon(16), st.pouch, TCF:GroveSeedHold()) or "")
  if open and (st.up.hive or 0) >= 1 then
    side.hive:SetText(string.format("|T%shive:16:16|t Hive: %s Nectar waiting", ART, big(st.honey)))
  else side.hive:SetText((open and st.hiveSeen) and "|cff999999Build the Bee Hive in the Grove tab.|r" or "") end
  -- what this round pays
  local nch = open and TCF:PGCharges("grove") or 0
  local info
  if not open then
    info = st.freeTry and "Your free practice round is used. Cross-Pollination opens with Herbalism." or "One free practice round in Elwynn Meadow. It pays nothing."
  elseif lockedRound() then
    info = S.round.fresh and "This is a Fresh round: Trade Gold, Blessed Seeds, rare herbs and double Nectar." or "This is a practice round: Nectar and a little Herbalism skill."
  elseif not st.useFresh or nch < 1 then
    info = "Next round: practice. Nectar and a little Herbalism skill."
  else
    info = "Next round: Fresh. Trade Gold, Blessed Seeds, rare herbs, reputation and double Nectar."
  end
  if open and not lockedRound() and UIG.SwarmReady(st) then info = info .. " |cffffd100You can Swarm now (Swarm tab).|r" end
  side.info:SetText(info)
end

local function buildSide(parent)
  local Ui = U()
  local side = Ui.Panel(parent, SIDE_W, 456, 0.92)
  side:SetPoint("TOPLEFT", GV().BW + 10, 0)
  S.side = side
  side.nectar = Ui.Text(side, "GameFontNormalLarge", "", "LEFT"); side.nectar:SetPoint("TOPLEFT", 12, -10); side.nectar:SetWidth(214)
  side.run = Ui.Text(side, "GameFontHighlightSmall", "", "LEFT"); side.run:SetPoint("TOPLEFT", 12, -34); side.run:SetWidth(214)
  local nh = CreateFrame("Frame", nil, side); nh:SetSize(214, 40); nh:SetPoint("TOPLEFT", 10, -6); nh:EnableMouse(true)
  Ui.Tip(nh, function(tt)
    local st = TCF:GroveState()
    tt:AddLine("Nectar", 1, 0.82, 0)
    tt:AddLine("Every pollination, cross and golden flower makes Nectar. Spend it on Grove upgrades. Fresh rounds give twice as much.", 1, 1, 1, true)
    tt:AddLine(string.format("This run: %s. Ever: %s.", big(st.run), big(st.ever)), 0.8, 0.8, 0.8)
    if st.rj > 0 then tt:AddLine(string.format("Royal Jelly %d: +%d%% Nectar, for good.", st.rj, floor(st.rj * GV().RJ_BONUS * 100 + 0.5)), 0.8, 0.8, 0.8) end
  end)
  side.freshLabel = Ui.Text(side, "GameFontNormal", "Fresh rounds", "LEFT"); side.freshLabel:SetPoint("TOPLEFT", 12, -56)
  side.pips = TCF.UI.PG.ChargePips(side, "grove"); side.pips:SetPoint("TOPLEFT", 12, -74)
  side.fresh = Ui.Button(side, "Using Fresh rounds", 210, 20, function()
    if lockedRound() then return end
    local st = TCF:GroveState(); st.useFresh = not st.useFresh
    TCF:PlaySound("click"); UIG.RefreshSide()
  end)
  side.fresh:SetPoint("TOPLEFT", 12, -106)
  Ui.Tip(side.fresh, function(tt)
    tt:AddLine("Fresh rounds", 1, 0.82, 0)
    tt:AddLine("A Fresh round is used when your bee lands on the start daisy. It pays Trade Gold (seconds of your cat's own income), Blessed Seeds, rare herbs, reputation and double Nectar.", 1, 1, 1, true)
    tt:AddLine("Save them to practise a new bed first: practice rounds still give Nectar.", 0.8, 0.8, 0.8, true)
    if (TCF:GroveState().up.hive or 0) >= 1 then tt:AddLine("While every Fresh round is stored, your Bee Hive uses each new one for a small round of its own, so none go to waste.", 0.6, 1, 0.6, true) end
  end)
  -- beds
  local lab = Ui.Text(side, "GameFontNormal", "Flower bed", "LEFT"); lab:SetPoint("TOPLEFT", 12, -136)
  side.beds = {}
  for i, row in ipairs(GV().BEDS) do
    local b = CreateFrame("Button", nil, side)
    b:SetSize(38, 26); b:SetPoint("TOPLEFT", 12 + (i - 1) * 43, -154)
    b.tex = tex(b, "ARTWORK", ART .. "bed_" .. row.key); b.tex:SetAllPoints(); b.tex:SetTexCoord(0.2, 0.8, 0.25, 0.75)
    b.sel = tex(b, "OVERLAY", "Interface\\Buttons\\CheckButtonHilight"); b.sel:SetPoint("TOPLEFT", -4, 4); b.sel:SetPoint("BOTTOMRIGHT", 4, -4); add(b.sel)
    b.lock = tex(b, "OVERLAY", "Interface\\Buttons\\LockButton-Locked-Up", 16, 16); b.lock:SetPoint("BOTTOMRIGHT", 3, -3)
    b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    b:SetScript("OnClick", function()
      if lockedRound() or not TCF:GroveOpen() then return end
      local ok, why = TCF:GroveBedOpen(i)
      if not ok then TCF:Print(why); return end
      TCF:GroveState().bed = i
      TCF:PlaySound("click"); newRound(); UIG.Refresh()
    end)
    Ui.Tip(b, function(tt)
      tt:AddLine(row.name, 1, 0.82, 0)
      tt:AddLine(row.about, 1, 1, 1, true)
      tt:AddLine(string.format("x%d Nectar%s.", row.mult, row.gold > 0 and string.format(", Fresh rounds pay %d more seconds of income", row.gold) or ""), 0.6, 1, 0.6, true)
      local ok, why = TCF:GroveBedOpen(i)
      if not ok then tt:AddLine(why, 1, 0.4, 0.4, true) end
      if row.keep and row.keep > 0 then tt:AddLine(string.format("Grove Mastery %d keeps it open after a Swarm.", row.keep), 0.75, 0.75, 0.75, true) end
    end)
    side.beds[i] = b
  end
  side.bedName = Ui.Text(side, "GameFontNormalSmall", "", "LEFT"); side.bedName:SetPoint("TOPLEFT", 12, -188); side.bedName:SetWidth(214)
  side.bedAbout = Ui.Text(side, "GameFontHighlightSmall", "", "LEFT"); side.bedAbout:SetPoint("TOPLEFT", 12, -204); side.bedAbout:SetWidth(214)
  if side.bedAbout.SetMaxLines then side.bedAbout:SetMaxLines(3) end   -- Felwood and Un'Goro need all 3
  -- the flowers in the bed: click to change (right-click: back), the colour behind is its pollen colour
  local fl = Ui.Text(side, "GameFontNormal", "Flowers", "LEFT"); fl:SetPoint("TOPLEFT", 12, -242)
  side.sp = {}
  for i = 1, 3 do
    local b = CreateFrame("Button", nil, side)
    b:SetSize(34, 34); b:SetPoint("TOPLEFT", 16 + (i - 1) * 44, -259)
    b.ring = tex(b, "BACKGROUND", KIT .. "glow"); b.ring:SetPoint("TOPLEFT", -10, 10); b.ring:SetPoint("BOTTOMRIGHT", 10, -10)
    b.tex = tex(b, "ARTWORK"); b.tex:SetAllPoints(); b.tex:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    if b.RegisterForClicks then b:RegisterForClicks("LeftButtonUp", "RightButtonUp") end
    b:SetScript("OnClick", function(_, button)
      if lockedRound() or not TCF:GroveOpen() then return end
      local bi = curBed()
      local can = TCF:GroveGrowable(bi)
      if #can < 2 then return end
      local cur = TCF:GroveSpecies(bi)
      local pos = 1
      for j, k in ipairs(can) do if k == cur[i] then pos = j end end
      local step = button == "RightButton" and -1 or 1
      for _ = 1, #can do
        pos = (pos - 1 + step) % #can + 1
        local k = can[pos]
        local used = false
        for j, c in ipairs(cur) do if j ~= i and c == k then used = true end end
        if not used then TCF:GroveSetSpecies(bi, i, k); break end
      end
      TCF:PlaySound("click"); newRound(); UIG.RefreshSide()
    end)
    Ui.Tip(b, function(tt, self)
      tt:AddLine(self.key and seedName(self.key) or "Flower", 1, 0.82, 0)
      local can = TCF:GroveGrowable(curBed())
      tt:AddLine("Click for the next flower this bed can grow, right-click for the one before.", 1, 1, 1, true)
      tt:AddLine(string.format("This bed grows %d kinds at your Herbalism skill. Higher skill opens more.", #can), 0.8, 0.8, 0.8, true)
      tt:AddLine("Carry its pollen to another colour for a cross. Some pairs make a hybrid.", 0.78, 0.55, 1, true)
    end)
    side.sp[i] = b
  end
  side.shuffle = Ui.Button(side, "Shuffle", 70, 20, function()
    if lockedRound() or not TCF:GroveOpen() then return end
    TCF:GroveShuffle(curBed()); TCF:PlaySound("click"); newRound(); UIG.RefreshSide()
  end)
  side.shuffle:SetPoint("TOPLEFT", 154, -266)
  Ui.Tip(side.shuffle, function(tt)
    tt:AddLine("Shuffle", 1, 0.82, 0)
    tt:AddLine("Pick this bed's flowers at random. A quick way to try new pairings.", 1, 1, 1, true)
  end)
  side.pairs = Ui.Text(side, "GameFontHighlightSmall", "", "LEFT"); side.pairs:SetPoint("TOPLEFT", 12, -298); side.pairs:SetWidth(214)
  if side.pairs.SetMaxLines then side.pairs:SetMaxLines(4) end
  side.seeds = Ui.Text(side, "GameFontHighlightSmall", "", "LEFT"); side.seeds:SetPoint("TOPLEFT", 12, -358); side.seeds:SetWidth(214)
  local sh = CreateFrame("Frame", nil, side); sh:SetSize(214, 18); sh:SetPoint("TOPLEFT", 10, -356); sh:EnableMouse(true)
  Ui.Tip(sh, function(tt)
    tt:AddLine("Blessed Seeds", 1, 0.82, 0)
    tt:AddLine("Fresh rounds give 1 to 3, up to 12 a day. Bless a plot in your Herbalism garden: its next harvest gives one more herb and 5 points more chance of its rare herb.", 1, 1, 1, true)
    tt:AddLine(string.format("Your pouch holds one for each garden plot you own: %d now, 12 at most.", TCF:GroveSeedHold()), 0.8, 0.8, 0.8, true)
    tt:AddLine("Use the Bless a plot button under your garden.", 0.6, 1, 0.6, true)
  end)
  side.hive = Ui.Text(side, "GameFontHighlightSmall", "", "LEFT"); side.hive:SetPoint("TOPLEFT", 12, -378); side.hive:SetWidth(214)
  side.info = Ui.Text(side, "GameFontHighlightSmall", "", "LEFT"); side.info:SetPoint("TOPLEFT", 12, -400); side.info:SetWidth(214)
  side.info:SetTextColor(0.9, 0.85, 0.7)
end

local function buildPlay(page)
  local Ui = U()
  local GVt = GV()
  S = { fl = {}, wasp = {}, plague = {}, dots = {}, gusts = {}, newFound = {} }
  UIG.S = S
  S.page = page
  local field = CreateFrame("Frame", nil, page)
  field:SetSize(GVt.BW, GVt.BH); field:SetPoint("TOPLEFT", FIELD_X, -FIELD_Y)
  TCF.UI.PG.Clip(field)
  S.field = field
  S.bg = tex(field, "BACKGROUND", ART .. "bed_elwynn"); S.bg:SetAllPoints()
  -- the plague, the smoke pot and the hive lie on the ground
  for i = 1, 2 do local q = tex(field, "BORDER", ART .. "plague", 96, 96); q:Hide(); S.plague[i] = q end
  S.smoke = tex(field, "BORDER", ART .. "smokepot", 40, 40); S.smoke:Hide()
  S.hiveTex = tex(field, "BORDER", ART .. "hive", 44, 44); S.hiveTex:Hide()
  S.startRing = tex(field, "BORDER", KIT .. "ring", 120, 120); S.startRing:SetVertexColor(1, 0.95, 0.6); add(S.startRing)
  S.startTex = tex(field, "ARTWORK", ART .. "startflower", 86, 86)
  S.startText = Ui.Text(field, "GameFontNormal", "", "CENTER"); S.startText:SetWidth(360)
  if S.startText.SetShadowOffset then S.startText:SetShadowOffset(1, -1) end
  -- the flowers: one small frame each so their layers stack (glow, leaves, petals, centre, ring, star)
  for i = 1, MAXF do
    local root = CreateFrame("Frame", nil, field)
    root:SetSize(2, 2)
    local f = { root = root }
    f.glow = tex(root, "BACKGROUND", KIT .. "glow", 92, 92); f.glow:SetPoint("CENTER"); add(f.glow)
    f.leaves = tex(root, "BORDER", ART .. "leaves", 52, 52); f.leaves:SetPoint("CENTER", 0, -12)
    f.petals = tex(root, "ARTWORK", ART .. "petals", 50, 50); f.petals:SetPoint("CENTER")
    f.center = tex(root, "OVERLAY", ART .. "center", 22, 22); f.center:SetPoint("CENTER")
    f.ring = tex(root, "OVERLAY", KIT .. "ring", 90, 90); f.ring:SetPoint("CENTER"); add(f.ring); f.ring:Hide()
    f.badge = tex(root, "OVERLAY", KIT .. "particles", 18, 18); f.badge:SetPoint("CENTER", 20, 20)
    f.badge:SetTexCoord(TCF.UI.PG.AtlasCoords("star")); f.badge:SetVertexColor(0.8, 0.5, 1); add(f.badge); f.badge:Hide()
    root:Hide()
    S.fl[i] = f
  end
  -- the bugs fly over the flowers
  local bugs = CreateFrame("Frame", nil, field); bugs:SetAllPoints()
  TCF.UI.PG.Level(bugs, field, 20)
  for i = 1, MAXW do local w = { t = tex(bugs, "ARTWORK", ART .. "wasp1", 40, 40) }; w.t:Hide(); S.wasp[i] = w end
  S.helper = tex(bugs, "ARTWORK", ART .. "bee1", 26, 26); S.helper:Hide()
  for i = 1, MAXL do local d = tex(bugs, "ARTWORK", ART .. "load", 12, 12); d:Hide(); S.dots[i] = d end
  S.bee = tex(bugs, "OVERLAY", ART .. "bee1", 46, 46)
  -- the Waggle Dance meter over the bee: how long the chain has left, and its bonus so far
  S.combo = { bg = tex(bugs, "OVERLAY"), fill = tex(bugs, "OVERLAY", "Interface\\Buttons\\WHITE8X8") }
  S.combo.bg:SetSize(COMBO_W + 4, 7); S.combo.bg:SetColorTexture(0.08, 0.06, 0.02, 0.75)
  S.combo.fill:SetSize(COMBO_W, 3)
  S.combo.text = Ui.Text(bugs, "GameFontHighlightSmall", "", "CENTER")
  if S.combo.text.SetShadowOffset then S.combo.text:SetShadowOffset(1, -1) end
  S.combo.bg:Hide(); S.combo.fill:Hide(); S.combo.text:Hide()
  for i = 1, 3 do local g = tex(bugs, "OVERLAY", ART .. "gust", 128, 64); g:Hide(); S.gusts[i] = g end
  S.parts = TCF.UI.PG.Particles(field, { max = 110, level = 30 })
  S.floats = TCF.UI.PG.Floats(field, { max = 10, level = 35 })
  S.banner = TCF.UI.PG.Banner(field, 420, 60); S.banner:SetPoint("TOP", 0, -48)
  S.shake = TCF.UI.PG.Shaker()
  S.stamp = TCF.UI.PG.GradeStamp(field, 110); S.stamp:SetPoint("CENTER", field, "CENTER", 0, 30)
  -- the HUD strip along the top of the bed
  local hud = CreateFrame("Frame", nil, field); hud:SetSize(GVt.BW, 30); hud:SetPoint("TOPLEFT")
  TCF.UI.PG.Level(hud, field, 25)
  local hb = tex(hud, "BACKGROUND"); hb:SetAllPoints(); hb:SetColorTexture(0.05, 0.08, 0.04, 0.55)
  local H = { loads = {} }
  S.hud = H
  for i = 1, MAXL do
    local d = tex(hud, "ARTWORK", ART .. "load", 20, 20); d:SetPoint("LEFT", 8 + (i - 1) * 22, 0); d:Hide(); H.loads[i] = d
  end
  local lh = CreateFrame("Frame", nil, hud); lh:SetSize(140, 26); lh:SetPoint("LEFT", 4, 0); lh:EnableMouse(true)
  Ui.Tip(lh, function(tt)
    tt:AddLine("Pollen loads", 1, 0.82, 0)
    tt:AddLine("Your bee carries this many loads (Bigger Bumblebee adds more). Each fades in a few seconds, and a faded load is worth less. Golden pollen never fades.", 1, 1, 1, true)
  end)
  -- the round timer sits just past the pollen loads (6 at most: x 8-138); the counters get the rest
  local tb = tex(hud, "ARTWORK"); tb:SetSize(TIMER_W, 14); tb:SetPoint("LEFT", 146, 0); tb:SetColorTexture(0.1, 0.08, 0.06, 0.85)
  H.fill = tex(hud, "OVERLAY", "Interface\\Buttons\\WHITE8X8"); H.fill:SetSize(TIMER_W - 4, 10); H.fill:SetPoint("LEFT", tb, "LEFT", 2, 0)
  H.time = Ui.Text(hud, "GameFontHighlightSmall", "", "CENTER"); H.time:SetPoint("CENTER", tb, "CENTER", 0, 0)
  local rightW = GVt.BW - 8 - (146 + TIMER_W + 8)
  H.right = Ui.Text(hud, "GameFontHighlightSmall", "", "RIGHT"); H.right:SetPoint("RIGHT", -8, 0); H.right:SetWidth(rightW)
  if H.right.SetWordWrap then H.right:SetWordWrap(false) end
  local rh = CreateFrame("Frame", nil, hud); rh:SetSize(rightW, 26); rh:SetPoint("RIGHT", -8, 0); rh:EnableMouse(true)
  Ui.Tip(rh, function(tt)
    tt:AddLine("This round", 1, 0.82, 0)
    tt:AddLine("Flowers pollinated so far, by you and your helper bee.", 1, 1, 1, true)
    tt:AddLine("Crosses: how many more cross-pollinations this bed allows in one round. A new pairing goes into your Hybrid Journal.", 1, 1, 1, true)
    tt:AddLine("Calm: seconds left of the Smoke Pot's smoke (level 2), which calms every wasp and hornet.", 1, 1, 1, true)
    tt:AddLine("Chain (with Waggle Dance): pollinations within 1.5 seconds of each other. Each link adds 5% Nectar, up to your Waggle Dance limit.", 1, 1, 1, true)
  end)
  -- the hint under the bed
  S.hint = Ui.Text(page, "GameFontHighlightSmall", "", "LEFT"); S.hint:SetPoint("TOPLEFT", 6, -(GVt.BH + 10)); S.hint:SetWidth(GVt.BW - 12)
  S.hint:SetTextColor(0.9, 0.88, 0.75)
  -- the result card
  local O = TCF.UI.PG.Overlay(field, { w = 500, h = 340, title = "The bed is pollinated", dim = 0.35 })
  S.result = O
  O.grade = Ui.Text(O.content, "GameFontNormalLarge", "", "CENTER"); O.grade:SetPoint("TOP", 0, -2)
  O.stats = Ui.Text(O.content, "GameFontHighlightSmall", "", "CENTER"); O.stats:SetPoint("TOP", 0, -26); O.stats:SetWidth(470)
  O.lines = {}
  for i = 1, 11 do
    local fs = Ui.Text(O.content, "GameFontHighlightSmall", "", "LEFT"); fs:SetWidth(464)
    if i == 1 then fs:SetPoint("TOPLEFT", 14, -50) else fs:SetPoint("TOPLEFT", O.lines[i - 1], "BOTTOMLEFT", 0, -3) end
    if fs.SetWordWrap then fs:SetWordWrap(true) end
    O.lines[i] = fs
  end
  O.again = Ui.Button(O.content, "Play again", 130, 22, function()
    O:Close(); S.stamp:Hide(); newRound(); UIG.RefreshSide(); UIG.CheckLocked()
  end)
  O.again:SetPoint("BOTTOMRIGHT", O.content, "BOTTOM", -6, 4)
  O.journal = Ui.Button(O.content, "Hybrid Journal", 130, 22, function()
    O:Close(); S.stamp:Hide(); newRound(); UIG.SelectTab("journal")
  end)
  O.journal:SetPoint("BOTTOMLEFT", O.content, "BOTTOM", 6, 4)
  -- the locked card for cats without Herbalism
  local L = TCF.UI.PG.Overlay(field, { w = 440, h = 200, title = "Cross-Pollination", dim = 0.5 })
  S.locked = L
  L.text = Ui.Text(L.content, "GameFontHighlight", "", "CENTER"); L.text:SetPoint("TOP", 0, -6); L.text:SetWidth(410)
  L.try = Ui.Button(L.content, "Try a free round", 150, 22, function()
    L:Close(); S.tried = true; newRound(); UIG.RefreshSide()
  end)
  L.try:SetPoint("BOTTOM", 0, 8)
  buildSide(page)
  TCF.UI.PG.Driver(page, { step = 1 / 60, max = 8, onStep = function(dt) UIG.Step(dt) end, onRender = function(e) UIG.Render(e) end })
  page:SetScript("OnHide", onPlayHidden)
end

function UIG.CheckLocked()
  if not S then return end
  local st = TCF:GroveState()
  if TCF:GroveOpen() then S.locked:Hide(); return end
  local L = S.locked
  if S.tried and not st.freeTry then return end
  L.text:SetText("Cross-Pollination is the Herbalism game. Herbalism opens as your business grows, together with the garden.\n\n" ..
    (st.freeTry and "Your free practice round is used. Come back when your cat has learned Herbalism."
      or "You can fly one free practice round in Elwynn Meadow now. It pays nothing, it's just to see how it feels."))
  setShown(L.try, not st.freeTry)
  if not L:IsShown() then L:Open() end
end

---------------------------------------------------------------- the view
-- a round not begun yet is made again when what it was made from has changed since (an upgrade
-- bought in the Grove tab, a Swarm, a test boost): the next round always has everything you own
local function stale(r)
  if not (r and not r.begun and not r.done) or r.free or not TCF:GroveOpen() then return false end
  local st = TCF:GroveState()
  if r.bedIdx ~= st.bed and TCF:GroveBedOpen(st.bed, st) then return true end
  local have = r.bedObj and r.bedObj.up or {}
  for k, v in pairs(st.up) do if (have[k] or 0) ~= v then return true end end
  for k, v in pairs(have) do if (st.up[k] or 0) ~= v then return true end end
  return false
end
UIG.RoundStale = stale

function UIG.SelectTab(key)
  if not view then return end
  if key == "play" and S and stale(S.round) then newRound() end
  view.tabKey = key
  for _, b in ipairs(view.tabs) do
    if b.key == key then b:LockHighlight() else b:UnlockHighlight() end
  end
  for k, p in pairs(view.pages) do setShown(p, k == key) end
  UIG.Refresh()
end

function UIG.Refresh()
  if not (view and S) then return end
  -- another cat now: its own round (UIG.CheckCat finishes a begun one for the cat that began it)
  if not UIG.CheckCat() and S.cls ~= (TCF.db and TCF.db.class) and not lockedRound() then
    S.result:Hide(); S.stamp:Hide(); S.locked:Hide(); S.tried = nil
    newRound()
  end
  local k = view.tabKey or "play"
  if k == "play" then UIG.RefreshSide(); UIG.CheckLocked()
  elseif UIG.Hub and UIG.Hub.Refresh then UIG.Hub.Refresh(k) end
  local st = TCF:GroveState()
  -- (the Nectar alone: with a bed's name too the sign's narrow line cut it off; the bed is on the right)
  view:SetSign(nil, string.format("%s %s Nectar", UIG.NectarIcon(12), big(st.nectar)))
end

local function build(win)
  local Ui = U()
  view = TCF.UI.PG.Takeover(win, { key = "grove", title = "Cross-Pollination", sub = "Elwynn Meadow", icon = "Trade_Herbalism",
    backTip = "Back to the Professions page. A round in progress is finished as it stands.",
    onOpen = function(v)
      TCF:GroveTouch()
      local n = TCF:GroveOpen() and TCF:GroveCollect() or 0
      if n > 0 then TCF:Print(string.format("Your Bee Hive made %s Nectar while you were away.", big(n))) end
      -- a round finished when the player left with Back keeps its card up until it has been seen
      if S.unseen and S.round and S.round.done and S.res then
        S.unseen = nil
        UIG.ShowResult(S.res)
      elseif not S.round or S.round.done then newRound() end
      S.unseen = nil
      UIG.SelectTab(v.tabKey or "play")
    end,
    onClose = function(v)
      -- (the play page's OnHide has usually finished it already; this is for when it hasn't)
      if lockedRound() then UIG.FinishHidden(true) end
      S.locked:Hide()
      if not (S.unseen and S.round and S.round.done) then S.round = nil end
    end })
  UIG.view = view
  -- a round in play counts as a visit to the hive only while the player can see it
  GV().Watching = function() return view:IsOpen() and view:IsVisible() and S and S.page and S.page:IsVisible() and true or false end
  view.tabs, view.pages = {}, {}
  for i, t in ipairs(UIG.TABS) do
    local b = Ui.Button(view.top, t.name, 130, 24, function()
      TCF:PlaySound("click")
      if t.key ~= "play" and lockedRound() then TCF:Print("Finish your round first."); return end
      UIG.SelectTab(t.key)
    end)
    b:SetPoint("TOPLEFT", (i - 1) * 134, 0)
    b.key = t.key
    Ui.Tip(b, function(tt) tt:AddLine(t.name, 1, 0.82, 0); tt:AddLine(t.tip, 1, 1, 1, true) end)
    view.tabs[i] = b
    local p = CreateFrame("Frame", nil, view.area); p:SetAllPoints(); p:Hide()
    view.pages[t.key] = p
  end
  local help = Ui.Button(view.top, "How it works", 120, 24, function()
    -- (the round's clock and wasps would carry on under the card)
    if lockedRound() then TCF:Print("Finish your round first."); return end
    UIG.Help()
  end)
  help:SetPoint("TOPRIGHT", 0, 0)
  buildPlay(view.pages.play)
  if UIG.Hub and UIG.Hub.Build then UIG.Hub.Build(view) end
  -- the help card
  local H = TCF.UI.PG.Overlay(view.area, { w = 600, h = 390, title = "Cross-Pollination", dim = 0.5 })
  view.help = H
  H.text = Ui.Text(H.content, "GameFontHighlightSmall", "", "LEFT"); H.text:SetPoint("TOPLEFT", 12, -4); H.text:SetWidth(566)
  UIG.HelpText()
  local ok = Ui.Button(H.content, "Got it", 120, 22, function() H:Close() end); ok:SetPoint("BOTTOM", 0, 6)
  return view
end

-- the help card, with this cat's own numbers (upgrades, Grove Mastery and the Apiarist change them)
local function hours(secs)
  local h, m = floor(secs / 3600), floor(secs % 3600 / 60 + 0.5)
  local out = string.format("%d %s", h, h == 1 and "hour" or "hours")
  if m > 0 then out = out .. string.format(" %d minutes", m) end
  return out
end
function UIG.HelpText()
  if not (view and view.help) then return end
  local open = TCF:GroveOpen()
  local st = TCF:GroveState()
  local L = open and st.up or {}
  local loads, crosses = 3 + (L.bigger or 0), 2 + min(2, L.meadow or 0)
  local store, every = 4, 3 * 3600
  if open then
    local _, mx = TCF:PGCharges("grove")
    store, every = mx, TCF.PG.ChargeEvery(TCF, "grove")
  end
  local more = open and "" or " at first"
  view.help.text:SetText(table.concat({
    "|cffffd100Fly.|r Your bumblebee follows the mouse with a little lag. There is no clicking. Fly onto the daisy to start a 45 second round.",
    string.format("|cffffd100Pollinate.|r Hover a glowing flower to collect its pollen, then hover another glowing flower of the same colour to pollinate it. Your bee carries %d loads%s (Bigger Bumblebee adds more), and each fades in a few seconds.", loads, more),
    string.format("|cffffd100Cross.|r Carry pollen to a flower of another colour (it shows a purple star) for a cross, %d a round%s (the Wildflower Meadow adds more). Some pairs make hybrids for your Hybrid Journal, and a few bring Swiftthistle, Wildvine or even a Black Lotus on Fresh rounds. Pick the bed's flowers on the right.", crosses, more),
    "|cffffd100Look out.|r Wasps knock pollen off your bee, gusts push it aside, Felwood Hornets chase it and rotting Plaguebloom spoils its pollen.",
    string.format("|cffffd100Fresh rounds.|r You store %d, and one comes back every %s%s. They pay Trade Gold (seconds of your cat's own income), Blessed Seeds for your garden, rare herbs, reputation and double Nectar. Practice rounds give Nectar.", store, hours(every), more),
    "|cffffd100The Grove.|r Nectar buys upgrades and the Bee Hive, which makes Nectar while you're away. Once Felwood is open (Herbalism 250), 1M Nectar in a run lets you Swarm for Royal Jelly: more Nectar for good and Grove Mastery perks.",
  }, "\n\n"))
end
function UIG.Help()
  if view and view.help then UIG.HelpText(); view.help:Open() end
end

function UIG.Open(tab)
  if not TCF.window and TCF.CreateWindow then TCF:CreateWindow() end
  local win = TCF.window
  if not win then return false end
  if not win:IsShown() then win:Show() end
  if not view then build(win) end
  if tab then view.tabKey = tab end
  view:Open()
  -- the first time on this account, the help card explains the game
  local a = TCF:PGAccount("grove")
  if not a.helped then a.helped = true; UIG.Help() end
  return true
end
TCF.OpenCrossPollination = function(tab) return UIG.Open(tab) end

-- refresh while open, a second at a time (the hive, the charges, the timers)
do
  local acc = 0
  local f = CreateFrame and CreateFrame("Frame")
  if f and f.SetScript then
    f:SetScript("OnUpdate", function(_, e)
      acc = acc + (e or 0)
      if acc < 1 then return end
      acc = 0
      if view and view:IsOpen() and view:IsShown() then
        TCF:GroveTouch()
        if view.tabKey ~= "play" then UIG.Refresh()
        elseif not UIG.CheckCat() then UIG.RefreshSide() end
      end
    end)
  end
end

-- logging out or reloading with a round in flight: it is finished and paid before the save is written
do
  local f = CreateFrame and CreateFrame("Frame")
  if f and f.RegisterEvent and f.SetScript then
    pcall(f.RegisterEvent, f, "PLAYER_LOGOUT")   -- pcall: the test mock doesn't list this event
    f:SetScript("OnEvent", function() pcall(UIG.FinishHidden) end)
  end
end

---------------------------------------------------------------- the Professions page header button
function UIG.HeaderButton(page, win, anchor)
  local Ui = U()
  local btn = CreateFrame("Button", nil, page)
  btn:SetSize(24, 24)
  btn:SetPoint("LEFT", anchor, "RIGHT", 6, 0)
  if btn.SetFrameLevel and page.GetFrameLevel and page:GetFrameLevel() then btn:SetFrameLevel(page:GetFrameLevel() + 6) end
  -- the grove's own bumblebee on a meadow-green plate, so it never reads as a second Herbalism tab
  btn.bg = tex(btn, "BACKGROUND"); btn.bg:SetAllPoints(); btn.bg:SetColorTexture(0.16, 0.26, 0.1, 0.95)
  btn.tex = tex(btn, "ARTWORK", ART .. "bee1"); btn.tex:SetPoint("TOPLEFT", -2, 2); btn.tex:SetPoint("BOTTOMRIGHT", 2, -2)
  btn.ring = tex(btn, "OVERLAY", KIT .. "ring"); btn.ring:SetPoint("TOPLEFT", -9, 9); btn.ring:SetPoint("BOTTOMRIGHT", 9, -9)
  btn.ring:SetVertexColor(1, 0.9, 0.35); add(btn.ring)
  btn:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
  -- the short form that always fits: Nectar as a count on the icon (like a bag stack), Grove Mastery
  -- as a Royal Jelly pip in the corner
  btn.count = Ui.Text(btn, "NumberFontNormalSmall", "", "RIGHT"); btn.count:SetPoint("BOTTOMRIGHT", 3, -2)
  btn.jelly = CreateFrame("Frame", nil, btn); btn.jelly:SetSize(12, 12); btn.jelly:SetPoint("TOPRIGHT", 6, 5)
  btn.jelly.tex = tex(btn.jelly, "OVERLAY", ART .. "jelly"); btn.jelly.tex:SetAllPoints()
  btn.jelly.text = Ui.Text(btn.jelly, "NumberFontNormalSmall", "", "LEFT"); btn.jelly.text:SetPoint("LEFT", btn.jelly, "RIGHT", 0, 0)
  btn.count:Hide(); btn.jelly:Hide()
  btn:SetScript("OnClick", function() TCF:PlaySound("click"); UIG.Open() end)
  Ui.Tip(btn, function(tt)
    tt:AddLine("Cross-Pollination", 1, 0.82, 0)
    if TCF:GroveOpen() then
      local n, mx = TCF:PGCharges("grove")
      tt:AddLine("Fly a bumblebee between flowers for Nectar, Trade Gold, Blessed Seeds and hybrid herbs.", 1, 1, 1, true)
      tt:AddLine(string.format("%d of %d Fresh rounds ready.", n, mx), 0.6, 1, 0.6)
      local st = TCF:GroveState()
      if st.ever > 0 or st.rj > 0 then
        tt:AddLine(string.format("Nectar %s, Grove Mastery %d.", big(st.nectar), TCF:GroveMastery(st)), 0.8, 0.8, 0.8)
        tt:AddLine("The number on the icon is your Nectar, and the Royal Jelly in the corner is your Grove Mastery.", 0.7, 0.7, 0.7, true)
      end
    else
      tt:AddLine("The Herbalism mini-game. It opens with Herbalism, and every cat can try one free practice round first.", 1, 1, 1, true)
    end
  end)
  page.groveBtn = btn
  -- the Grove beside the Renown line: Nectar and Grove Mastery (click: the Grove tab). It sits in the
  -- gap between the skill bar (x 200-360) and the Renown text, and shows only as much as fits there
  -- (UIG.HeaderRefresh); the Herbalism button always has the short form (a Nectar count and a Mastery pip).
  if page.renownText then
    local info = CreateFrame("Button", nil, page)
    info:SetSize(150, 14)
    info:SetPoint("TOPLEFT", page, "TOPLEFT", INFO_X, -29)
    if info.SetFrameLevel and page.GetFrameLevel and page:GetFrameLevel() then info:SetFrameLevel(page:GetFrameLevel() + 6) end
    info.text = Ui.Text(info, "GameFontHighlightSmall", "", "LEFT"); info.text:SetPoint("LEFT", 0, 0)
    info:SetScript("OnClick", function() TCF:PlaySound("click"); UIG.Open("grove") end)
    Ui.Tip(info, function(tt)
      local st = TCF:GroveState()
      tt:AddLine("The Grove", 1, 0.82, 0)
      tt:AddLine("Nectar from Cross-Pollination buys Grove upgrades. From Felwood (Herbalism 250), 1M Nectar in a run lets you Swarm for Royal Jelly, which raises your Grove Mastery.", 1, 1, 1, true)
      tt:AddLine(string.format("Nectar %s, Royal Jelly %d (+%d%% Nectar), Grove Mastery %d.", big(st.nectar), st.rj, floor(st.rj * GV().RJ_BONUS * 100 + 0.5), TCF:GroveMastery(st)), 0.8, 0.8, 0.8, true)
      if (st.up.hive or 0) >= 1 then tt:AddLine(string.format("Your Bee Hive has %s Nectar waiting.", big(st.honey)), 0.6, 1, 0.6) end
      tt:AddLine("Click to open the Grove.", 0.6, 0.8, 1)
    end)
    info:Hide()
    page.groveInfo = info
  end
  return btn
end
-- the width free between the skill bar and the Renown text on the Professions header (nil: unknown,
-- the client could not measure the text). Renown is right-aligned 14 from the page's edge (560 wide
-- unless the page says otherwise).
function UIG.HeaderRoom(page)
  local rt = page and page.renownText
  local rw = rt and rt.GetStringWidth and tonumber((rt:GetStringWidth()))
  if not rw or rw <= 0 then return nil end
  local pw = page.GetWidth and tonumber((page:GetWidth())) or nil
  if not pw or pw < 400 then pw = 560 end
  return (pw - 14 - rw - 10) - INFO_X
end
-- a count short enough for a 24 px icon: 950, 12K, 3.4M, 1.2B
function UIG.ShortCount(n)
  n = floor(tonumber(n) or 0)
  if n < 1000 then return tostring(max(0, n)) end
  if n < 1e4 then return string.format("%.1fK", floor(n / 100) / 10) end
  if n < 1e6 then return floor(n / 1000) .. "K" end
  if n < 1e9 then return string.format("%.1fM", floor(n / 1e5) / 10) end
  if n < 1e12 then return string.format("%.1fB", floor(n / 1e8) / 10) end
  return big(n)
end
function UIG.HeaderRefresh(page)
  local b = page and page.groveBtn
  if not b then return end
  local st = TCF:GroveState()
  local open = TCF:GroveOpen()
  local show = open or not st.freeTry
  setShown(b, show)
  if show and open then setShown(b.ring, TCF:PGCharges("grove") > 0) else b.ring:Hide() end
  local have = show and open and (st.ever > 0 or st.rj > 0)
  if b.count then
    setShown(b.count, have)
    if have then b.count:SetText(UIG.ShortCount(st.nectar)) end
  end
  if b.jelly then
    local rank = have and TCF:GroveMastery(st) or 0
    setShown(b.jelly, rank > 0)
    if rank > 0 then b.jelly.text:SetText(tostring(rank)) end
  end
  local info = page.groveInfo
  if info then
    local on = open and (st.ever > 0 or st.rj > 0)
    setShown(info, on)
    if on then
      -- the longest text that fits in the gap; nothing when even the Nectar alone would touch Renown
      local nectar = string.format("%s %s", UIG.NectarIcon(12), big(st.nectar))
      local rank = TCF:GroveMastery(st)
      local tries = { nectar }
      if rank > 0 then
        tries = { nectar .. string.format("  %s Mastery %d", UIG.JellyIcon(12), rank),
                  nectar .. string.format("  %s %d", UIG.JellyIcon(12), rank), nectar }
      end
      local room = UIG.HeaderRoom(page)
      local key = table.concat(tries, "|") .. "|" .. tostring(room)
      if info.shown ~= key then
        info.shown = key
        local fit
        for _, t in ipairs(tries) do
          info.text:SetText(t)
          local w = tonumber((info.text.GetStringWidth and info.text:GetStringWidth())) or nil
          if not room or not w or w <= room then fit = w or 140; break end
        end
        info.fits = fit ~= nil
        if fit then info:SetWidth(max(40, fit + 4)) else info.text:SetText("") end
      end
      setShown(info, info.fits)
    end
  end
end
TCF.UI.PROF_HEADER = TCF.UI.PROF_HEADER or {}
do
  local have = false
  for _, h in ipairs(TCF.UI.PROF_HEADER) do if h.key == "grove" then have = true end end
  if not have then
    table.insert(TCF.UI.PROF_HEADER, { key = "grove", build = UIG.HeaderButton, refresh = UIG.HeaderRefresh })
  end
end

---------------------------------------------------------------- test tools
if TCF.RegisterTestBoost then
  TCF.RegisterTestBoost("Cross-Pollination", "grove_open", "Open Cross-Pollination", function() return UIG.Open() end, { all = true })
end
if TCF.RegisterTestDayReset and TCF.GV and TCF.GV.TestDayReset then TCF.RegisterTestDayReset("grove", TCF.GV.TestDayReset) end
if TCF.PG and TCF.PG.RegisterBoosts then TCF.PG.RegisterBoosts() end

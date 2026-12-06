-- TapCatForever: Deepdelve's set pieces on screen (1.8.0, milestone M7). DeepdelveSetPieces.lua decides
-- everything; this file draws the smuggler's offer (a small panel over him with one button for each trade)
-- and reads the events: the old cart tipping its ore out, the smuggler waving when the light finds him,
-- the trade itself and why one can't happen. The offer panel is made once with the playfield.
local ADDON, TCF = ...
local floor, min, max = math.floor, math.min, math.max

TCF.UI = TCF.UI or {}
local UD = TCF.UI.DD or {}
TCF.UI.DD = UD

local CELL, COLS = 40, 16
local OFFER_W, OFFER_H = 214, 74
local GOLDC, ORE_C, WARN_C = { 1, 0.85, 0.3 }, { 0.5, 0.85, 1 }, { 1, 0.55, 0.4 }
local function sound(kind) if UD.Sound then UD.Sound(kind) end end

---------------------------------------------------------------- the offer
function UD.BuildOffer(v)
  local U, N = TCF.UI, TCF.DD.N
  local f = CreateFrame("Frame", nil, v.field)
  f:SetSize(OFFER_W, OFFER_H)
  if UD.Level then UD.Level(f, v.field, 21) end
  local bg = U.Panel(f, OFFER_W, OFFER_H, 0.94); bg:SetPoint("CENTER")
  f.title = U.Text(f, "GameFontNormalSmall", TCF.DD.SMUG_NAME, "CENTER"); f.title:SetPoint("TOP", 0, -6)
  f.sub = U.Text(f, "GameFontHighlightSmall", "", "CENTER"); f.sub:SetPoint("TOP", 0, -22); f.sub:SetWidth(OFFER_W - 12)
  if f.sub.SetWordWrap then f.sub:SetWordWrap(false) end
  f.oil = U.Button(f, string.format("%d s of oil", N.SMUG_OIL), 98, 22, function() UD.Trade("oil") end)
  f.oil:SetPoint("BOTTOMLEFT", 6, 6)
  f.bombs = U.Button(f, string.format("%d bombs", N.SMUG_BOMBS), 98, 22, function() UD.Trade("bombs") end)
  f.bombs:SetPoint("BOTTOMRIGHT", -6, 6)
  U.Tip(f.oil, function(tt)
    tt:AddLine("Lantern oil", 1, 0.82, 0)
    tt:AddLine(string.format("%d Dark Iron ore from your pouch for %d more seconds of lantern oil this dive.", N.SMUG_ORE, N.SMUG_OIL), 1, 1, 1, true)
    tt:AddLine("He makes one trade a dive and then slips off into Shadowforge City.", 0.8, 0.8, 0.8, true)
  end)
  U.Tip(f.bombs, function(tt)
    tt:AddLine("Bombs", 1, 0.82, 0)
    tt:AddLine(string.format("%d Dark Iron ore from your pouch for %d bombs of Dense Blasting Powder, for this dive. Click the bomb button in the kit row, then a cell.",
      N.SMUG_ORE, N.SMUG_BOMBS), 1, 1, 1, true)
    tt:AddLine("He makes one trade a dive and then slips off into Shadowforge City.", 0.8, 0.8, 0.8, true)
  end)
  f:EnableMouse(true)
  U.Tip(f, function(tt)
    tt:AddLine(TCF.DD.SMUG_NAME, 1, 0.82, 0)
    tt:AddLine("Lokhtos Darkbargainer of the Thorium Brotherhood sends his runners for Dark Iron ore. Walk away to say no.", 1, 1, 1, true)
  end)
  f:Hide()
  v.offer = f
end

-- the offer's text and buttons for the ore the cat has now (set again only when it changes)
local function syncOffer(f, d)
  local N = TCF.DD.N
  local have = d:DarkIronInPouch()
  if f.have == have then return end
  f.have = have
  local ok = have >= N.SMUG_ORE
  f.sub:SetText(string.format("%d Dark Iron ore (you have %d) for:", N.SMUG_ORE, have))
  if ok then f.sub:SetTextColor(1, 1, 1) else f.sub:SetTextColor(WARN_C[1], WARN_C[2], WARN_C[3]) end
  f.oil:SetEnabled(ok); f.bombs:SetEnabled(ok)
end

function UD.ShowOffer(v, d)
  local f = v.offer
  if not f then return end
  f.have = nil
  syncOffer(f, d)
  v.offerShown = true
  f:Show()
end
function UD.HideOffer(v)
  if not (v and v.offer) then return end
  v.offerShown = false
  v.offer:Hide()
end
function UD.Trade(choice)
  local v = UD.v
  local d = v and v.d
  if not d or d.done or v.ending then return false end
  local ok = d:Trade(choice)
  if d.events and #d.events > 0 then UD.HandleEvents(d:PopEvents()) end
  TCF:PlaySound("click")
  v.dirty = true
  return ok
end

-- over the smuggler, inside the playfield (under him near the top edge)
local function placeOffer(v, d, base)
  local s = d.offer
  if not s or d.done or v.ending then UD.HideOffer(v); return end
  if not v.offerShown then UD.ShowOffer(v, d) end
  syncOffer(v.offer, d)
  local x = max(OFFER_W / 2 + 4, min(COLS * CELL - OFFER_W / 2 - 4, s.c * CELL + CELL / 2))
  local frac = v.frac or 0
  local y = (s.r - base) * CELL - OFFER_H / 2 - 6 - frac * CELL
  if y < OFFER_H / 2 + 4 then y = (s.r - base + 1) * CELL + OFFER_H / 2 + 6 - frac * CELL end
  v.offer:ClearAllPoints(); v.offer:SetPoint("CENTER", v.field, "TOPLEFT", x, -y)
end

---------------------------------------------------------------- hooks into the scene
local buildWorld = UD.BuildWorld
function UD.BuildWorld(v)
  if buildWorld then buildWorld(v) end
  UD.BuildOffer(v)
end
local clearWorld = UD.ClearWorld
function UD.ClearWorld(v)
  if clearWorld then clearWorld(v) end
  UD.HideOffer(v)
end
local renderWorld = UD.RenderWorld
function UD.RenderWorld(d, e, base)
  if renderWorld then renderWorld(d, e, base) end
  local v = UD.v
  if v.offer and (d.offer or v.offerShown) then placeOffer(v, d, base) end
end

---------------------------------------------------------------- events
local ON = UD.ON or {}
UD.ON = ON
ON.oldcart = function(v, d, ev)
  local x, y = UD.CellXY(ev.r, ev.c)
  local def = TCF.DD.BLOCKS[ev.block] or {}
  v.P:Emit(x, y, 12, "chips", { color = { 0.55, 0.38, 0.22 }, spread = 2 * math.pi })
  v.P:Emit(x, y + 10, 8, "dust", { color = { 0.6, 0.5, 0.4 } })
  UD.Float(string.format("The old cart tips over: %d %s", ev.n or 0, def.name or "ore"), ev.r, ev.c, ORE_C, true)
  if UD.Kick then UD.Kick(UD.SHAKE.small, 0.2) end
  v.cat:SetFaceFor("happy", 1.5)
  sound("loot")
  v.dirty = true
end
ON.smugglerFound = function(v, d, ev)
  UD.Float("A Thorium Brotherhood runner waves you over", ev.r, ev.c, GOLDC)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y - 12, 4, "sparkle")
end
ON.smugglerOffer = function(v, d, ev)
  UD.ShowOffer(v, d)
  sound("click")
end
ON.smugglerBye = function(v, d, ev) UD.HideOffer(v) end
ON.smugglerTrade = function(v, d, ev)
  UD.HideOffer(v)
  local x, y = UD.CellXY(ev.r, ev.c)
  v.P:Emit(x, y, 10, "coins")
  v.P:Emit(x, y, 8, "dust", { color = { 0.45, 0.35, 0.3 } })
  local txt = ev.choice == "oil" and string.format("+%d s of oil", ev.oil or 40) or string.format("+%d bombs", ev.bombs or 2)
  UD.Float(txt, d.cat.r, d.cat.c, GOLDC, true)
  UD.Float("Pleasure doing business", ev.r, ev.c, { 0.85, 0.8, 0.7 })
  v.cat:SetFaceFor("happy", 2)
  sound("loot")
  if ev.choice == "bombs" then v.kitDive = false end   -- the kit row gets the bomb button
  if UD.RefreshKit then UD.RefreshKit(v) end
  v.dirty = true
end
ON.noTrade = function(v, d, ev)
  local N = TCF.DD.N
  local txt = ev.why == "ore" and string.format("He wants %d Dark Iron ore. You have %d", ev.need or N.SMUG_ORE, ev.have or 0)
    or "Stand next to him to trade"
  UD.Float(txt, d.cat.r, d.cat.c, WARN_C)
end

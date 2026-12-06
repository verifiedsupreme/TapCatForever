-- TapCatForever: Deepdelve's first-time hints and the Regalia on screen (1.8.0, milestone M8, design 6.4 and 7).
-- DeepdelveRegalia.lua decides which hint a moment calls for (each once per account); this file shows it:
--   a hint plate at the bottom of the playfield (a lantern, the hint, a soft glow), which slides up, holds
--   for a few seconds and fades. It never takes a click, so digging carries on under it.
--   The Regalia: when the Deepdelve window opens, the cat gets every Deepdelver's Regalia piece it has
--   earned and doesn't own yet (earned before an update brought the item, or on another computer).
local ADDON, TCF = ...
local floor, min, max, sin = math.floor, math.min, math.max, math.sin

TCF.UI = TCF.UI or {}
local UD = TCF.UI.DD or {}
TCF.UI.DD = UD

UD.HINT_SECS = 7
local function setText(fs, t) if fs.cache ~= t then fs.cache = t; fs:SetText(t) end end

---------------------------------------------------------------- the hint plate
function UD.BuildHint(v)
  local U = TCF.UI
  local field = v.field
  local f = CreateFrame("Frame", nil, field)
  f:SetSize(460, 40); f:SetPoint("BOTTOM", field, "BOTTOM", 0, 12); UD.Level(f, field, 22)
  local glow = f:CreateTexture(nil, "BACKGROUND", nil, -1); glow:SetTexture(TCF.UI.PG.ART .. "glow")
  if glow.SetBlendMode then glow:SetBlendMode("ADD") end
  glow:SetVertexColor(1, 0.75, 0.35); glow:SetPoint("CENTER"); glow:SetSize(540, 90); glow:SetAlpha(0.35)
  local bg = f:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.1, 0.07, 0.04, 0.88)
  local edge = f:CreateTexture(nil, "BORDER"); edge:SetPoint("TOPLEFT"); edge:SetPoint("TOPRIGHT"); edge:SetHeight(2)
  edge:SetColorTexture(1, 0.78, 0.35, 0.9)
  local ic = UD.HudTex(f, "lantern", 26); ic:SetPoint("LEFT", 8, 0)
  f.text = U.Text(f, "GameFontHighlight", "", "LEFT"); f.text:SetPoint("LEFT", ic, "RIGHT", 8, 0); f.text:SetWidth(416)
  -- (two lines fit on the plate: a longer hint wraps instead of being cut off)
  if f.text.SetWordWrap then f.text:SetWordWrap(true) end
  if f.text.SetMaxLines then f.text:SetMaxLines(2) end
  if f.EnableMouse then f:EnableMouse(false) end
  f:Hide()
  v.hint = f
end

function UD.ShowHint(text)
  local v = UD.v
  if not (v and v.hint and text) then return end
  setText(v.hint.text, text)
  v.hintT = 0
  v.hint:SetAlpha(0); v.hint:Show()
end

function UD.RenderHint(e)
  local v = UD.v
  local f = v and v.hint
  if not (f and v.hintT) then return end
  v.hintT = v.hintT + e
  local t = v.hintT
  local a = t < 0.3 and t / 0.3 or (t > UD.HINT_SECS - 0.6 and max(0, (UD.HINT_SECS - t) / 0.6) or 1)
  f:SetAlpha(a)
  local rise = t < 0.3 and (1 - t / 0.3) * 14 or 0
  f:ClearAllPoints(); f:SetPoint("BOTTOM", v.field, "BOTTOM", 0, 12 - rise + sin(t * 2) * 1.5)
  if t >= UD.HINT_SECS then v.hintT = nil; f:Hide() end
end

---------------------------------------------------------------- hooks
local buildWorld = UD.BuildWorld
function UD.BuildWorld(v)
  if buildWorld then buildWorld(v) end
  UD.BuildHint(v)
end
local clearWorld = UD.ClearWorld
function UD.ClearWorld(v)
  if clearWorld then clearWorld(v) end
  if v.hint then v.hint:Hide(); v.hintT = nil end
end
-- the events of a dive: the hint a moment calls for, once per account. While a hint is on screen nothing
-- is asked (so nothing is marked seen): a hint is never cut off, and the next one comes with its moment's
-- next event (the next ore, the next creak)
local handle = UD.HandleEvents
function UD.HandleEvents(list)
  handle(list)
  local v = UD.v
  local d = v and v.d
  if not d then return end
  for _, ev in ipairs(list) do
    if v.hintT then return end
    local key, text = TCF:DeepdelveTutorial(d, ev)
    if key then UD.ShowHint(text) end
  end
end
-- once a second: the hint about heading up, when the lantern is half gone
local renderDive = UD.RenderDive
function UD.RenderDive(e)
  renderDive(e)
  local v = UD.v
  if not v then return end
  UD.RenderHint(e)
  v.hintCheck = (v.hintCheck or 0) - e
  if v.hintCheck <= 0 then
    v.hintCheck = 1
    local d = v.d
    if d and not d.done and not d.paused and not v.hintT then
      local key, text = TCF:DeepdelveTutorial(d, nil)
      if key then UD.ShowHint(text) end
    end
  end
end
-- opening Deepdelve: the Regalia pieces the cat has earned and doesn't own yet
local onOpened = UD.OnOpened
function UD.OnOpened(view)
  pcall(TCF.DeepdelveRegaliaGrant, TCF)
  return onOpened(view)
end

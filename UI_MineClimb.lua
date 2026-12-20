-- TapCatForever: the ladders on screen (1.9.1, the mine redesign M7; MineClimb.lua holds the rules, notes/1.9.1/mine_redesign.md).
--   the cells        a ladder is drawn as the one the cat in the mine makes (UM.Look, UI_Mine.lua: ladders.tga)
--   the tool row     the ladder button shows this cat's ladder, its count and a tooltip that says who makes them (UI_MinePanel.lua)
--   the floats       "+25 Rope Ladders (5 Linen Cloth)" when the cat makes them by itself; "Out of ladders" (UI_Mine.lua)
--   the hint line    with no ladders and nothing to make them from: what to do (here)
--   Gilly's Sell     a strip under Sell all leftovers: this cat's ladders, Make 25 from its own material, and her trade of
--                    5 ladders for 20 Dirt (here)
local ADDON, TCF = ...
local UM = TCF.UI.MINE
local MN = TCF.MINE
local floor, min, max = math.floor, math.min, math.max
local ART = UM.ART

local function setText(fs, t)
  t = t or ""
  if fs.shown ~= t then fs.shown = t; fs:SetText(t) end
end
local function oneLine(fs) if fs.SetWordWrap then fs:SetWordWrap(false) end end
local function small(fs, size)
  if fs.SetFont then fs:SetFont(STANDARD_TEXT_FONT or "Fonts\\FRIZQT__.TTF", size or 9, "") end
end

---------------------------------------------------------------- the hint line
-- out of ladders and of the material that makes them (in the mine, with no card over the playfield)
function UM.NoLaddersHint()
  local k = MN.LadderKind(TCF)
  return string.format("Out of ladders and %s. Gilly trades %d for %d Dirt.", k.noun, MN.LADDER_TRADE_N, MN.LADDER_TRADE_DIRT)
end
function UM.LaddersOut()
  return TCF:MineLadders() < 1 and TCF:MineLadderMakeable() < 1
end
local hintNow0 = UM.HintNow
function UM.HintNow(v, m)
  local h = hintNow0(v, m)
  if h ~= "" or not m or not v then return h end
  if v.campShown or v.gillyShown or v.mapShown or v.journalShown or v.goalsShown or v.howShown or v.welcomeShown then return h end
  if m.r >= 0 and UM.LaddersOut() then return UM.NoLaddersHint() end
  return h
end

---------------------------------------------------------------- Gilly's Sell page: the ladders strip
UM.LADDER_STRIP_H = 30
UM.LADDER_MAKE_W, UM.LADDER_TRADE_W = 84, 104
local build0 = UM.BuildGilly
function UM.BuildGilly(v)
  local g = build0(v)
  local U = TCF.UI
  local sp = g.sellPage
  local y = -18 - UM.SELL_ROWS * UM.SELL_ROW_H - 4 - 40 - 4
  local s = CreateFrame("Frame", nil, sp); s:SetSize(UM.GILLY_W, UM.LADDER_STRIP_H); s:SetPoint("TOPLEFT", 0, y)
  local bg = s:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0.11, 0.085, 0.06, 0.95)
  local ib = s:CreateTexture(nil, "BORDER"); ib:SetSize(26, 26); ib:SetPoint("LEFT", 2, 0); ib:SetColorTexture(0.05, 0.035, 0.03, 1)
  s.icon = s:CreateTexture(nil, "ARTWORK"); s.icon:SetSize(24, 24); s.icon:SetPoint("LEFT", 3, 0)
  s.icon:SetTexture(ART .. "ladders")
  s.name = U.Text(s, "GameFontNormal", "", "LEFT"); s.name:SetPoint("TOPLEFT", 32, -2); s.name:SetWidth(UM.GILLY_W - 32 - UM.LADDER_MAKE_W - UM.LADDER_TRADE_W - 14)
  oneLine(s.name)
  s.sub = U.Text(s, "GameFontDisableSmall", "", "LEFT"); s.sub:SetPoint("TOPLEFT", 32, -16); s.sub:SetWidth(UM.GILLY_W - 32 - UM.LADDER_MAKE_W - UM.LADDER_TRADE_W - 14)
  oneLine(s.sub); small(s.sub, 9)
  s.trade = U.Button(s, "", UM.LADDER_TRADE_W, 20, function() UM.GillyLadderTrade() end); s.trade:SetPoint("RIGHT", -4, 0)
  s.make = U.Button(s, "", UM.LADDER_MAKE_W, 20, function() UM.GillyLadderMake() end); s.make:SetPoint("RIGHT", s.trade, "LEFT", -4, 0)
  U.Tip(s.make, function(tt)
    local k = MN.LadderKind(TCF)
    local _, have = TCF:MineLadderMakeable()
    tt:AddLine("Make ladders", 1, 0.82, 0)
    tt:AddLine(string.format("Your %s makes %d %s from 1 %s. This makes up to %d from %d %s.", k.craft, MN.LADDER_PER_MAT, k.plural,
      k.matName, MN.LADDER_AUTO_MAT * MN.LADDER_PER_MAT, MN.LADDER_AUTO_MAT, k.matName), 1, 1, 1, true)
    tt:AddLine(string.format("%s in your Bag: %s.", k.matName, TCF.Commas(have)), 0.8, 0.8, 0.8, true)
    if k.fam == "mining" then
      tt:AddLine(string.format("This is the %s your Mining veins bring in. %s (dug) from the mine doesn't make ladders.", k.matName, k.matName), 0.8, 0.8, 0.8, true)
    end
  end)
  U.Tip(s.trade, function(tt)
    local k = MN.LadderKind(TCF)
    tt:AddLine("Gilly's trade", 1, 0.82, 0)
    tt:AddLine(string.format("Gilly gives you %d %s for %d Dirt, for when your cat has no %s to make them from.", MN.LADDER_TRADE_N, k.plural,
      MN.LADDER_TRADE_DIRT, k.matName), 1, 1, 1, true)
    tt:AddLine(string.format("Dirt in your Bag: %s.", TCF.Commas(floor(tonumber(TCF:ProfState().mats.mn_dirt) or 0))), 0.8, 0.8, 0.8, true)
  end)
  s:EnableMouse(true)
  U.Tip(s, function(tt) if UM.LadderTip then UM.LadderTip(tt) end end)
  g.ladders = s
  return g
end
function UM.RefreshLadderStrip(g)
  local s = g and g.ladders
  if not s then return end
  local k = MN.LadderKind(TCF)
  local n = TCF:MineLadders()
  local can, have = TCF:MineLadderMakeable()
  local tcq = UM.LADDER_TC[k.cell]
  s.icon:SetTexCoord(tcq[1], tcq[2], tcq[3], tcq[4])
  setText(s.name, string.format("%s: %s", k.plural, TCF.Commas(n)))
  -- (1.9.1 review) Blacksmithing's ladders take the Copper Ore your Mining veins bring in, not the mine's "Copper Ore (dug)"
  setText(s.sub, string.format("Your %s makes them. %s%s: %s", k.craft, k.fam == "mining" and "Vein " or "", k.matName, TCF.Commas(have)))
  local use = min(have, MN.LADDER_AUTO_MAT)
  s.make:SetText("Make " .. TCF.Commas((use > 0 and use or MN.LADDER_AUTO_MAT) * MN.LADDER_PER_MAT))
  s.make:SetEnabled(use > 0)
  s.trade:SetText(string.format("%d for %d Dirt", MN.LADDER_TRADE_N, MN.LADDER_TRADE_DIRT))
  s.trade:SetEnabled((tonumber(TCF:ProfState().mats.mn_dirt) or 0) >= MN.LADDER_TRADE_DIRT)
end
local refreshSell0 = UM.RefreshGillySell
function UM.RefreshGillySell(g, sv)
  refreshSell0(g, sv)
  UM.RefreshLadderStrip(g)
end
local function say(msg)
  local v = UM.v
  if v and v.gilly then setText(v.gilly.status, msg or "") end
end
function UM.GillyLadderMake()
  local k = MN.LadderKind(TCF)
  local made, used = TCF:MineLadderMake(MN.LADDER_AUTO_MAT)
  if made > 0 then say(string.format("Your cat made %s %s from %s %s.", TCF.Commas(made), k.plural, TCF.Commas(used), k.matName))
  else say(string.format("No %s in this cat's Bag.", k.matName)) end
  TCF:PlaySound("click")
  if UM.v then UM.v.panelDirty = true end
  UM.RefreshGilly()
end
function UM.GillyLadderTrade()
  local k = MN.LadderKind(TCF)
  if TCF:MineLadderTrade() then
    say(string.format("Gilly gives you %d %s for %d Dirt.", MN.LADDER_TRADE_N, k.plural, MN.LADDER_TRADE_DIRT))
  else
    say(string.format("Gilly wants %d Dirt for %d ladders.", MN.LADDER_TRADE_DIRT, MN.LADDER_TRADE_N))
  end
  TCF:PlaySound("click")
  if UM.v then UM.v.panelDirty = true end
  UM.RefreshGilly()
end

---------------------------------------------------------------- the side panel follows the ladders (a boost, a trade)
local sig0 = UM.PanelSig
function UM.PanelSig(m)
  local s = sig0(m)
  local can = TCF:MineLadderMakeable()
  -- (only whether the cat could make more, for the grey icon: the material comes in all the time while its profession
  -- gathers, and the tooltip reads the numbers when it shows, so the panel is not rebuilt for each one)
  return s + TCF:MineLadders() * 0.00731 + (can < 1 and 0.000293 or 0)
end

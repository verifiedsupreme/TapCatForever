-- TapCatForever: the Fargodeep Claim's Pick Ladder on screen (1.9.0, the endless mine, build step 6; MineLadder.lua holds
-- the rules; notes/1.9.0/mine_v2_proposal.md section 3 and its mockup's right side). This file draws:
--   the Pick Ladder   (1.9.1) the Your pick page of Gilly's card (UI_MineGilly.lua; the camp card's tab before): your pick, the
--                     Whetstone, this layer's Mastery, the Forge
--                     Stars (the next star to reforge, with Hand in, and the pick finish worn), the Claim Journal (a short
--                     line until the Journal comes) and the next milestones
--   depth markers     a sign on the wall at each marker row in view (its row on it), and on the Map (UI_MinePanel.lua)
--   a pick finish     an edge glow and marks drawn over the pick head, in the finish's colours
--   the floats        a Mastery rank and a depth marker
-- Everything is made once and pooled. The page is set only when the camp card shows it or the camp changes; the signs are
-- placed when the view crosses a cell; the finish's glow is the only thing touched a frame, and it makes no garbage.
local ADDON, TCF = ...
local floor, min, max, sin = math.floor, math.min, math.max, math.sin

TCF.UI = TCF.UI or {}
local UM = TCF.UI.MINE
local MK = TCF.UI.MK
local MN = TCF.MINE
local ART = UM.ART

local function setText(fs, t)
  t = t or ""
  if fs.shown ~= t then fs.shown = t; fs:SetText(t) end
end
local function setShown(f, on)
  on = on and true or false
  if (f:IsShown() and true or false) ~= on then f:SetShown(on) end
end
local function bag() return TCF:ProfState().mats end
local function pct(x) return (string.format("%.2f", x * 100):gsub("0+$", ""):gsub("%.$", "")) end

---------------------------------------------------------------- the page (made once, inside the camp card)
UM.LADDER_X, UM.LADDER_W = 128, 504
UM.FIN_BTN_W, UM.FIN_BTN_CHARS = 190, 32   -- the finish button: 176 px of the small font, about 5.4 px a letter
-- the finish button's text: "Finish: Runed", or the finish's name alone when that would not fit ("Frosted Obsidian Sheen II")
function UM.FinishButtonText(name)
  local t = "Finish: " .. (name or "none")
  if #t <= UM.FIN_BTN_CHARS or not name then return t end
  return name
end
UM.LADDER_BAR_W = 248
UM.LADDER_STARS = 10      -- stars drawn in the row (past that: "+13")
UM.LADDER_MILESTONES = 3
local PURPLE, GOLD, GREEN, ORANGE = { 0.6, 0.45, 0.95 }, { 1, 0.82, 0.3 }, { 0.3, 0.75, 0.3 }, { 0.85, 0.55, 0.2 }
local function newBar(parent, w)
  local U = TCF.UI
  local bar = CreateFrame("StatusBar", nil, parent)
  bar:SetSize(w, 13)
  bar:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar"); bar:SetStatusBarColor(ORANGE[1], ORANGE[2], ORANGE[3])
  bar:SetMinMaxValues(0, 1)
  local bg = bar:CreateTexture(nil, "BACKGROUND"); bg:SetAllPoints(); bg:SetColorTexture(0, 0, 0, 0.6)
  bar.text = U.Text(bar, "GameFontHighlightSmall", "", "LEFT"); bar.text:SetPoint("LEFT", 4, 0); bar.text:SetWidth(w - 8)
  if bar.text.SetFont then bar.text:SetFont(STANDARD_TEXT_FONT or "Fonts\\FRIZQT__.TTF", 9, "OUTLINE") end
  if bar.text.SetWordWrap then bar.text:SetWordWrap(false) end
  bar:Hide()
  return bar
end
local function fill(bar, have, need, text, col)
  need = max(1, need)
  bar:SetMinMaxValues(0, need); bar:SetValue(min(have, need))
  local c = col or (have >= need and GREEN or ORANGE)
  bar:SetStatusBarColor(c[1], c[2], c[3])
  setText(bar.text, text)
  setShown(bar, true)
end
-- a section: a gold title on the left, a small grey note on the right
local function section(L, y, key)
  local U = TCF.UI
  local s = {}
  s.title = U.Text(L.frame, "GameFontNormal", "", "LEFT"); s.title:SetPoint("TOPLEFT", 0, y); s.title:SetWidth(330)
  s.note = U.Text(L.frame, "GameFontDisableSmall", "", "RIGHT"); s.note:SetPoint("TOPRIGHT", 0, y - 2); s.note:SetWidth(170)
  for _, fs in ipairs({ s.title, s.note }) do if fs.SetWordWrap then fs:SetWordWrap(false) end end
  local line = L.frame:CreateTexture(nil, "BACKGROUND"); line:SetColorTexture(1, 0.82, 0.3, 0.18)
  line:SetPoint("TOPLEFT", 0, y + 4); line:SetSize(UM.LADDER_W, 1)
  s.line, s.y = line, y
  L[key] = s
  return s
end
local function lineText(L, y, font)
  local fs = TCF.UI.Text(L.frame, font or "GameFontHighlightSmall", "", "LEFT"); fs:SetPoint("TOPLEFT", 0, y); fs:SetWidth(UM.LADDER_W)
  if fs.SetWordWrap then fs:SetWordWrap(false) end
  return fs
end

function UM.BuildLadderPage(v)
  local U = TCF.UI
  local c = v.gilly or v.camp
  local f = CreateFrame("Frame", nil, c.frame)
  f:SetSize(UM.LADDER_W, 318); f:SetPoint("TOPLEFT", c.frame, "TOPLEFT", UM.LADDER_X, -58)
  f:Hide()
  local L = { frame = f, bars = {}, starT = {}, ms = {} }
  -- the next pick and its bars (two columns)
  local a = section(L, 0, "pick")
  for k = 1, 4 do
    local b = newBar(f, UM.LADDER_BAR_W - 4)
    b:SetPoint("TOPLEFT", ((k - 1) % 2) * UM.LADDER_BAR_W, -17 - floor((k - 1) / 2) * 15)
    L.bars[k] = b
  end
  L.pickHand = U.Button(f, "Hand in", 70, 16, function() UM.LadderHandIn("pick"); TCF:PlaySound("click") end)
  L.pickHand:SetPoint("TOPRIGHT", -176, 1)
  -- (1.9.1) your pick in two lines (the next pick and its bars are on the Picks and upgrades page)
  L.pickLine1 = lineText(L, -18)
  L.pickLine2 = lineText(L, -32, "GameFontDisableSmall")
  -- the Whetstone
  section(L, -50, "whet")
  L.whetBar = newBar(f, UM.LADDER_BAR_W - 4); L.whetBar:SetPoint("TOPLEFT", 0, -67)
  L.whetHand = U.Button(f, "Hand in", 70, 16, function() UM.LadderHandIn("whet"); TCF:PlaySound("click") end)
  L.whetHand:SetPoint("TOPLEFT", UM.LADDER_BAR_W, -66)
  -- (1.9.1, M4 review) its Trade Gold beside the button, white when this cat has it, red when short
  L.whetGold = U.Text(f, "GameFontHighlightSmall", "", "LEFT"); L.whetGold:SetPoint("LEFT", L.whetHand, "RIGHT", 6, 0)
  L.whetGold:SetWidth(UM.LADDER_W - UM.LADDER_BAR_W - 76); if L.whetGold.SetWordWrap then L.whetGold:SetWordWrap(false) end
  U.Tip(L.whetHand, function(tt) UM.LadderWhetTip(tt) end)
  -- this layer's Mastery
  section(L, -88, "mastery")
  L.mBar = newBar(f, UM.LADDER_W - 4); L.mBar:SetPoint("TOPLEFT", 0, -105)
  -- the Forge Stars: a row of stars, the next star to reforge with its bars, the finish
  section(L, -126, "stars")
  for k = 1, UM.LADDER_STARS do
    local t = f:CreateTexture(nil, "ARTWORK"); t:SetTexture("Interface\\TargetingFrame\\UI-RaidTargetingIcon_1")
    t:SetSize(14, 14); t:SetPoint("TOPLEFT", (k - 1) * 15, -142)
    L.starT[k] = t
  end
  L.starMore = U.Text(f, "GameFontNormal", "", "LEFT"); L.starMore:SetPoint("TOPLEFT", UM.LADDER_STARS * 15 + 4, -142)
  L.starLine = lineText(L, -160)
  L.starLine:SetWidth(UM.LADDER_W - 150)
  L.starPrev = U.Button(f, "<", 22, 16, function() UM.LadderStarPick(-1); TCF:PlaySound("click") end)
  L.starPrev:SetPoint("TOPRIGHT", -98, -158)
  L.starNext = U.Button(f, ">", 22, 16, function() UM.LadderStarPick(1); TCF:PlaySound("click") end)
  L.starNext:SetPoint("TOPRIGHT", -74, -158)
  L.starHand = U.Button(f, "Hand in", 70, 16, function() UM.LadderHandIn("star"); TCF:PlaySound("click") end)
  L.starHand:SetPoint("TOPRIGHT", 0, -158)
  L.starBars = {}
  for k = 1, 2 do
    local b = newBar(f, UM.LADDER_BAR_W - 4)
    b:SetPoint("TOPLEFT", (k - 1) * UM.LADDER_BAR_W, -176)
    L.starBars[k] = b
  end
  L.finLine = lineText(L, -194, "GameFontDisableSmall")
  L.finLine:SetWidth(UM.LADDER_W - UM.FIN_BTN_W - 6)
  -- (final review) the small font and 190 px: a Journal page's finish ("Frosted Obsidian Sheen II") spilled past 144
  L.finBtn = U.Button(f, "Finish: none", UM.FIN_BTN_W, 16, function() UM.LadderFinish(); TCF:PlaySound("click") end)
  if L.finBtn.SetNormalFontObject then
    L.finBtn:SetNormalFontObject("GameFontNormalSmall"); L.finBtn:SetHighlightFontObject("GameFontHighlightSmall")
    if L.finBtn.SetDisabledFontObject then L.finBtn:SetDisabledFontObject("GameFontDisableSmall") end
  end
  L.finBtn:SetPoint("TOPRIGHT", 0, -192)
  U.Tip(L.finBtn, function(tt)
    tt:AddLine("Pick finish", 1, 0.82, 0)
    local worn = UM.v and UM.v.m and MN.WornFinish(UM.v.m.sv)
    if worn then tt:AddLine("Wearing: " .. worn.name .. ".", 0.8, 0.8, 0.8, true) end
    tt:AddLine("A look for your pick, drawn on it while your cat digs. Every 3 Forge Stars past 20 bring a new one, and so does the third full curio set of a Claim Journal page. Click to wear the next one you have.", 1, 1, 1, true)
  end)
  -- the Claim Journal (a short line until the Journal comes)
  section(L, -214, "journal")
  L.journalLine = lineText(L, -231, "GameFontDisableSmall")
  -- the next milestones
  section(L, -250, "next")
  for k = 1, UM.LADDER_MILESTONES do L.ms[k] = lineText(L, -267 - (k - 1) * 14) end
  c.ladder = L
  return L
end

---------------------------------------------------------------- filling the page
local costRows = {}
-- the pick the page shows the stars of (the player can step through the old picks with stars left)
UM.ladderStarFrom = nil
-- -> the pick index and star the page offers, or nil
function UM.LadderStar(sv)
  local i, j = MN.NextStar(sv, UM.ladderStarFrom or 1)
  return i, j
end
-- (1.9.1 review) the layer the page talks about: the cat's own, or with the cat up top (her card only opens there) the
-- layer of the face it went up from, so a deep player still sees the Mastery it works on. -> L, whether the cat is in it
function UM.WorkLayer(m)
  if m.r >= 0 then return m.claim:LayerAt(m.r, m.c), true end
  local f = m.sv.face
  if type(f) == "table" and tonumber(f[1]) and tonumber(f[2]) and f[1] >= 0 then return m.claim:LayerAt(f[1], f[2]), false end
  return 1, false
end
local function nextPickIndex(sv)
  local _, cur = MN.PickOf(sv)
  return min(MN.PICK_MAX, cur + 1), cur
end
-- the milestones in reach, in order: the next marker, the next layer's TapCoins (or the ones waiting for a pick), this
-- layer's next Map medal, the Assay Office's next level, the next pick finish
local MS = {}
function UM.LadderMilestones(T, sv, m)
  local n = 0
  local row, togo = MN.NextMarker(sv)
  n = n + 1; MS[n] = string.format("The row %s sign: %d %s below your deepest.", TCF.Commas(row), togo, togo == 1 and "row" or "rows")
  local wL, wCoins, wPick = T:MineLayerCoinsWaiting()
  if wL then
    n = n + 1; MS[n] = string.format("Make the %s: %s TapCoins for %s.", wPick.name, TCF.Commas(wCoins), MN.LayerInText(wL))
  else
    local L = MN.ReachedMax(sv) + 1
    local lay = MN.Layer(L)
    local coins = lay and TCF.MineLayerCoinsDue(T, L) or 0
    if coins > 0 then
      -- (step 6 review) a layer's TapCoins wait for a pick at most one layer behind: the line names it when this one is not
      local where = lay.deep and ("Deep " .. lay.deep) or lay.name
      if MN.LayerCoinsReady(sv, L) then
        n = n + 1; MS[n] = string.format("Reach %s (row %s): %s TapCoins, once.", where, TCF.Commas(lay.top), TCF.Commas(coins))
      else
        local _, need = MN.LayerCoinsPick(L)
        n = n + 1; MS[n] = string.format("Reach %s (row %s) with the %s or better: %s TapCoins, once.", where, TCF.Commas(lay.top),
          need.name, TCF.Commas(coins))
      end
    end
  end
  local Lh = UM.WorkLayer(m)
  local rank = MN.LayerMastery(sv, Lh)
  local medal = MN.MasteryMedal(rank)
  if medal < #MN.MASTERY_MEDAL_AT then
    local at = MN.MASTERY_MEDAL_AT[medal + 1]
    n = n + 1; MS[n] = string.format("%s Mastery %d turns its band on the Map %s.", MN.MasteryName(Lh), at, MN.MASTERY_MEDAL_NAMES[medal + 1])
  end
  local assay = MN.SightRank(sv)
  if MN.CampLevel(sv, "anvil") >= 1 and assay < 3 then
    n = n + 1; MS[n] = string.format("Assay Office%s: ore glints %d %s past your lamp.", assay > 0 and (", level " .. (assay + 1)) or "",
      assay + 1, assay == 0 and "cell" or "cells")
  end
  for k = n + 1, #MS do MS[k] = nil end
  return MS, n
end

function UM.RefreshLadder(on)
  local v = UM.v
  local c = v and (v.gilly or v.camp)
  local L = c and c.ladder
  if not L then return end
  setShown(L.frame, on)
  if not on or not v.m then return end
  local m = v.m
  local sv = m.sv
  local mats = bag()
  -- (1.9.1) your pick: its power here and what makes it, the light and the swing
  local ni, cur = nextPickIndex(sv)
  local np = MN.Pick(ni)
  local cp = MN.Pick(cur) or MN.PICKS[1]
  local Lw, inIt = UM.WorkLayer(m)
  local Lp = max(1, Lw)
  local here = inIt and "here" or (m.sv.face and "at the face" or ("in " .. MN.WhereName(Lp)))
  setText(L.pick.title, "Your pick: " .. cp.name)
  local hl = MN.Layer(cp.home)
  setText(L.pick.note, hl and (hl.deep and ("made for Deep " .. UM.Count(hl.deep)) or ("made for " .. (hl.short or hl.name))) or "")
  for _, b in ipairs(L.bars) do setShown(b, false) end
  L.pickDef = nil
  setShown(L.pickHand, false)
  -- (1.9.1 review) "(84.5 on its own)" only when it differs, so the line keeps its last words
  local pw, own = UM.PowerText(m:Power(Lp)), UM.PowerText(cp.power)
  setText(L.pickLine1, string.format("Power %s %s%s. Light reaches %d cells, and a swing takes %.2f s.",
    pw, here, pw ~= own and string.format(" (%s on its own)", own) or "", m:LightRadius(), m:SwingTime()))
  setText(L.pickLine2, ni > cur and string.format("Next: the %s, power %s. Gilly has it made: see Picks and upgrades.", np.name, UM.PowerText(np.power))
    or "There is no pick past this one.")
  -- the Whetstone
  local p = MN.Pick(cur) or MN.PICKS[1]
  local whet = sv.up.whet or 0
  setText(L.whet.title, string.format("%s: Whetstone %d of %d", p.name, whet, MN.N.WHET_MAX))
  setText(L.whet.note, string.format("+%d%% pick power", floor(MN.N.WHET * 100 * whet + 0.5)))
  local u = MN.UPGRADE_BY_KEY.whet
  L.whetDef = nil
  if whet < MN.N.WHET_MAX then
    local wdef, wwhy = MN.Project(sv, u.pkeys[whet + 1])
    L.whetDef = wdef
    local cost = MN.ProjectCost(sv, wdef)
    MN.CostRows(cost, costRows)
    local row = costRows[1]
    local have = MN.Paid(sv, wdef.pkey, row[1]) + floor(mats[row[1]] or 0)
    fill(L.whetBar, have, row[2], string.format("Rank %d: %s %s / %s", whet + 1, MN.MatName(row[1], row[2]), TCF.Commas(min(have, row[2])), TCF.Commas(row[2])))
    local wl, wc = MN.ProjectLeft(TCF, sv, wdef)
    -- (1.9.1, M4 review) each rank takes Trade Gold too, paid with the last goods: the button finishes it once the goods
    -- are in and this cat has the gold, and says Make only when the goods and the gold are both there
    local gold, _, canPay = TCF:MineGoldNow(sv, wdef)
    L.whetHand:SetEnabled(wwhy == nil and (wc > 0 or (wl <= 0 and canPay)))
    L.whetHand:SetText(wc >= wl and canPay and "Make" or "Hand in")
    setShown(L.whetHand, true)
    setText(L.whetGold, gold > 0 and ((canPay and "|cffffffff" or "|cffff7a5a") .. "+ " .. TCF.GoldStr(gold, 11) .. "|r") or "")
    setShown(L.whetGold, gold > 0)
    L.whetWhy = wwhy
  else
    fill(L.whetBar, 1, 1, "Every rank is made. A new pick starts again at 0.", GREEN)
    setShown(L.whetHand, false)
    setShown(L.whetGold, false)
  end
  -- this layer's Mastery
  local Lh = UM.WorkLayer(m)
  local rank, blocks, into, need = MN.LayerMastery(sv, Lh)
  setText(L.mastery.title, string.format("%s Mastery %d of %d", MN.MasteryName(Lh), rank, MN.MASTERY_RANKS))
  setText(L.mastery.note, string.format("+%s%% power in this layer", pct(MN.MASTERY_POWER * rank)))
  if rank < MN.MASTERY_RANKS then
    fill(L.mBar, into, need, string.format("Rank %d: %s / %s blocks dug in this layer", rank + 1, TCF.Commas(into), TCF.Commas(need)), PURPLE)
  else
    fill(L.mBar, 1, 1, string.format("Mastery %d: %s blocks dug here, and its band on the Map glows.", rank, TCF.Commas(blocks)), PURPLE)
  end
  -- the Forge Stars
  local total = MN.StarTotal(sv)
  setText(L.stars.title, string.format("Forge Stars %s", TCF.Commas(total)))
  setText(L.stars.note, total >= MN.STAR_CAP and string.format("power +%d%% (full)", MN.STAR_CAP) or string.format("power +%d%%", total))
  for k, t in ipairs(L.starT) do
    local lit = k <= total
    t:SetDesaturated(not lit)
    t:SetAlpha(lit and 1 or 0.3)
  end
  setText(L.starMore, total > UM.LADDER_STARS and ("+" .. TCF.Commas(total - UM.LADDER_STARS)) or "")
  local si, sj = UM.LadderStar(sv)
  L.starDef = nil
  local anvil = MN.CampLevel(sv, "anvil") >= 1
  for _, b in ipairs(L.starBars) do setShown(b, false) end
  if not anvil then
    setText(L.starLine, MN.CampOpen(sv, "anvil") and "Build the Deep Anvil to reforge your old picks."
      or "A Deep Anvil comes later and reforges your old picks.")
  elseif cur <= 1 then
    setText(L.starLine, "Your first old pick is reforged once you make a better one.")
  elseif not si then
    setText(L.starLine, "Every old pick has its 3 stars. Your next pick brings 3 more.")
  else
    local def = MN.StarDef(si, sj)
    L.starDef = def
    setText(L.starLine, string.format("Reforge the %s: star %d of %d", def.pickName, sj, MN.STARS_PER_PICK))
    local k = MN.CostRows(def.cost, costRows)
    for q = 1, min(k, #L.starBars) do
      local row = costRows[q]
      local have = MN.Paid(sv, def.pkey, row[1]) + floor(mats[row[1]] or 0)
      fill(L.starBars[q], have, row[2], UM.CampBarLine(row[1], min(have, row[2]), row[2], have >= row[2]))
    end
  end
  local sl, sc = 0, 0
  local swhy = "none"
  if L.starDef then sl, sc = MN.ProjectLeft(TCF, sv, L.starDef); local _; _, swhy = MN.Project(sv, L.starDef.pkey) end
  setShown(L.starHand, L.starDef ~= nil)
  L.starHand:SetEnabled(L.starDef ~= nil and swhy == nil and sc > 0)
  L.starHand:SetText(sc >= sl and sl > 0 and "Reforge" or "Hand in")
  local many = anvil and MN.StarsLeft(sv) > 0 and cur > 2
  setShown(L.starPrev, many); setShown(L.starNext, many)
  local unlocked = MN.FinishesUnlocked(total)
  local nextAt = MN.NextFinishAt(total)
  local nf = MN.Finish(unlocked + 1)
  if total < MN.STAR_CAP then
    setText(L.finLine, string.format("Each star +1%% power, to +%d%%; a finish every 3.", MN.STAR_CAP))
  else
    setText(L.finLine, string.format("Next finish at %s stars: %s.", TCF.Commas(nextAt), nf.name))
  end
  local worn = MN.WornFinish(sv)
  L.finBtn:SetText(UM.FinishButtonText(worn and worn.name))
  local _, nj = MN.FinishesAll(sv)
  L.finBtn:SetEnabled(unlocked + nj > 0)
  -- the Claim Journal (v2, step 7: UI_MineJournal.lua fills it, with its Open button)
  if UM.LadderJournal then UM.LadderJournal(L, sv, m) end
  -- the next milestones
  setText(L.next.title, "Next milestones")
  setText(L.next.note, "")
  local list, nm = UM.LadderMilestones(TCF, sv, m)
  for k, fs in ipairs(L.ms) do
    if k <= nm then setText(fs, "- " .. list[k]); setShown(fs, true) else setShown(fs, false) end
  end
  UM.LadderRelayout(L, sv, m)
end

---------------------------------------------------------------- (1.9.1, M5) the extras only once they apply
-- Mastery once the account made the Miner's Pick or this layer has a rank; the Forge Stars and the finish once the Deep Anvil
-- can be built (or a star or finish is had); the Claim Journal once a curio is found. The sections under a hidden one move
-- up into its room.
UM.LADDER_GROUP_H = { mastery = 38, stars = 88, journal = 36 }
local function groupList(L)
  if L.groups then return L.groups end
  local G = {}
  local function sec(t, s) t[#t + 1] = { s.title, "TOPLEFT", 0, s.y, true }; t[#t + 1] = { s.note, "TOPRIGHT", 0, s.y - 2, true }; t[#t + 1] = { s.line, "TOPLEFT", 0, s.y + 4, true } end
  G.mastery = {}; sec(G.mastery, L.mastery); G.mastery[#G.mastery + 1] = { L.mBar, "TOPLEFT", 0, -105 }
  local st = {}
  sec(st, L.stars)
  for k, t in ipairs(L.starT) do st[#st + 1] = { t, "TOPLEFT", (k - 1) * 15, -142, true } end
  st[#st + 1] = { L.starMore, "TOPLEFT", UM.LADDER_STARS * 15 + 4, -142, true }
  st[#st + 1] = { L.starLine, "TOPLEFT", 0, -160, true }
  st[#st + 1] = { L.starPrev, "TOPRIGHT", -98, -158 }
  st[#st + 1] = { L.starNext, "TOPRIGHT", -74, -158 }
  st[#st + 1] = { L.starHand, "TOPRIGHT", 0, -158 }
  for k, b in ipairs(L.starBars) do st[#st + 1] = { b, "TOPLEFT", (k - 1) * UM.LADDER_BAR_W, -176 } end
  st[#st + 1] = { L.finLine, "TOPLEFT", 0, -194, true }
  st[#st + 1] = { L.finBtn, "TOPRIGHT", 0, -192, true }
  G.stars = st
  local j = {}
  sec(j, L.journal)
  j[#j + 1] = { L.journalLine, "TOPLEFT", 0, -231, true }
  if L.jOpen then j[#j + 1] = { L.jOpen, "TOPRIGHT", 0, -229, true } end
  G.journal = j
  local nx = {}
  sec(nx, L.next)
  for k, fs in ipairs(L.ms) do nx[#nx + 1] = { fs, "TOPLEFT", 0, -267 - (k - 1) * 14 } end
  G.next = nx
  L.groups = G
  return G
end
function UM.LadderOpen(sv, m)
  local _, cur = MN.PickOf(sv)
  local Lh = m and UM.WorkLayer(m) or 1
  local mastery = cur >= 2 or MN.LayerMastery(sv, Lh) >= 1
  local stars = MN.CampOpen(sv, "anvil") or MN.StarTotal(sv) > 0 or select(2, MN.FinishesAll(sv)) > 0
  local journal = (MN.JournalCount and MN.JournalCount(sv) or 0) > 0
  return mastery, stars, journal
end
function UM.LadderRelayout(L, sv, m)
  local G = groupList(L)
  local mastery, stars, journal = UM.LadderOpen(sv, m)
  L.open = L.open or {}
  L.open.mastery, L.open.stars, L.open.journal = mastery, stars, journal
  local dy = 0
  for _, key in ipairs({ "mastery", "stars", "journal", "next" }) do
    local on = key == "next" or L.open[key]
    for _, e in ipairs(G[key]) do
      local el = e[1]
      if on then
        el:ClearAllPoints(); el:SetPoint(e[2], e[3], e[4] + dy)
        if e[5] then setShown(el, true) end
      else setShown(el, false) end
    end
    if not on then dy = dy + UM.LADDER_GROUP_H[key] end
  end
end

---------------------------------------------------------------- the page's buttons
function UM.LadderHandIn(which)
  local v = UM.v
  local c = v and (v.gilly or v.camp)
  local L = c and c.ladder
  if not (L and v.m) then return end
  local sv = v.m.sv
  local def = (which == "pick" and L.pickDef) or (which == "whet" and L.whetDef) or (which == "star" and L.starDef) or nil
  local msg
  if def then
    local handed, done, why = TCF:MineHandIn(def.pkey)
    if done then msg = string.format("%s: done.", def.name); UM.Sound("ach")
    elseif why == "gold" then
      -- (1.9.1, M4 review) everything is in but the Trade Gold
      msg = TCF:MineGoldWhy(sv, def)
      if handed > 0 then UM.Sound("loot") end
    elseif handed > 0 then msg = UM.HandedText(handed, def, sv); UM.Sound("loot")
    else msg = why == "none" and "This cat's Bag has none of what it still needs." or why end
  end
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  v.panelDirty = true
  if UM.RefreshGilly then UM.RefreshGilly() else UM.RefreshCamp() end
  setText(c.status, msg or "")
end
function UM.LadderWhetTip(tt)
  local v = UM.v
  local c = v and (v.gilly or v.camp)
  local L = c and c.ladder
  local def = L and L.whetDef
  tt:AddLine("Whetstone", 1, 0.82, 0)
  tt:AddLine(string.format("Hands in what this cat's Bag has toward the next rank. Once everything is in, the rank is made and your pick is %d%% stronger.", floor(MN.N.WHET * 100 + 0.5)), 1, 1, 1, true)
  if def and v.m then
    local gold, secs = TCF:MineProjectGold(v.m.sv, def)
    if gold > 0 then
      tt:AddLine(string.format("This rank also takes %s Trade Gold, %s, paid with the last goods.", TCF.FormatBig(gold), TCF:MineGoldSource(secs)), 1, 0.82, 0.3, true)
    end
  end
end
-- steps the Forge Stars line to the next (or the last) old pick with a star still to reforge
function UM.LadderStarPick(d)
  local v = UM.v
  if not (v and v.m) then return end
  local sv = v.m.sv
  local _, cur = MN.PickOf(sv)
  if cur <= 1 then return end
  local i = UM.LadderStar(sv) or 1
  local tries = 0
  repeat
    i = (i - 1 + d) % (cur - 1) + 1
    tries = tries + 1
  until MN.Stars(sv, i) < MN.STARS_PER_PICK or tries >= cur
  UM.ladderStarFrom = i
  if UM.RefreshGilly then UM.RefreshGilly() else UM.RefreshCamp() end
end
function UM.LadderFinish()
  local v = UM.v
  local f = TCF:MineNextFinish()
  local c = v and (v.gilly or v.camp)
  if c then setText(c.status, f and ("Your pick wears " .. f.name .. " now.") or "Your pick wears no finish now.") end
  if v then v.panelDirty = true end
  UM.TintPick()
  if UM.RefreshGilly then UM.RefreshGilly() else UM.RefreshCamp() end
end
-- (1.9.1) on Gilly's card now: UI_MineGilly.lua takes the cat up to her
function UM.OpenLadder() return UM.OpenCamp("ladder") end

---------------------------------------------------------------- depth markers on the wall
UM.MARK_SIGNS = 3   -- a view is 11 rows: at most two marker rows show at once
local MARK_TEXT, nMarkText = {}, 0
local function markText(r)
  local t = MARK_TEXT[r]
  if not t then
    if nMarkText >= 256 then MARK_TEXT, nMarkText = {}, 0 end
    t = UM.Count(r); MARK_TEXT[r] = t; nMarkText = nMarkText + 1
  end
  return t
end
function UM.BuildMarkers(v)
  local fx = v.gridFx
  v.signs = {}
  local tc = UM.PROP_TC.marker
  for k = 1, UM.MARK_SIGNS do
    local t = fx:CreateTexture(nil, "ARTWORK", nil, 3); t:SetTexture(ART .. "props"); t:SetTexCoord(tc[1], tc[2], tc[3], tc[4])
    t:SetSize(28, 28); t:Hide()
    local fs = TCF.UI.Text(fx, "GameFontHighlightSmall", "", "CENTER"); fs:SetWidth(30)
    if fs.SetFont then fs:SetFont(STANDARD_TEXT_FONT or "Fonts\\FRIZQT__.TTF", 7, "OUTLINE") end
    if fs.SetWordWrap then fs:SetWordWrap(false) end
    fs:SetPoint("CENTER", t, "CENTER", 0, 4); fs:Hide()
    v.signs[k] = { tex = t, text = fs, row = nil }
  end
end
-- after the view moved a cell or the mine changed (UM.AnchorWorld): a sign at each marker row in view, in the column
-- where the cat first got there
function UM.PlaceMarkers()
  local v = UM.v
  if not (v and v.signs and v.m) then return end
  local sv = v.m.sv
  local bR, bC = v.baseR, v.baseC
  local n = 0
  local step = MN.MARK_ROWS
  local r = max(step, (floor(bR / step) + (bR % step == 0 and 0 or 1)) * step)
  while r <= bR + UM.SR - 1 and n < UM.MARK_SIGNS do
    local c = MN.MarkerAt(sv, r)
    if c and c >= bC and c < bC + UM.SC then
      n = n + 1
      local s = v.signs[n]
      s.tex:ClearAllPoints(); s.tex:SetPoint("BOTTOMLEFT", v.grid, "TOPLEFT", (c - bC) * UM.CELL + 1, -(r - bR + 1) * UM.CELL + 1)
      s.tex:Show()
      if s.row ~= r then s.row = r; s.text:SetText(markText(r)) end
      s.text:Show()
    end
    r = r + step
  end
  for k = n + 1, UM.MARK_SIGNS do v.signs[k].tex:Hide(); v.signs[k].text:Hide() end
  v.nSigns = n
end

---------------------------------------------------------------- a pick finish, drawn on the pick
-- the edge (pick_edge.tga) and the marks (pick_runes.tga or pick_stars.tga) ride with the pick: they join v.pick, so the
-- swing turns them with it
function UM.ApplyFinish(fin)
  local v = UM.v
  if not v then return end
  if not v.finEdge and fin and v.pickOver then
    local over = v.pickOver
    local e = over:CreateTexture(nil, "ARTWORK", nil, 5); e:SetTexture(ART .. "pick_edge"); e:SetSize(34, 34)
    if e.SetBlendMode then e:SetBlendMode("ADD") end
    local mk = over:CreateTexture(nil, "ARTWORK", nil, 6); mk:SetSize(34, 34)
    if mk.SetBlendMode then mk:SetBlendMode("ADD") end
    v.finEdge, v.finMark = e, mk
    v.pick[#v.pick + 1] = e
    v.pick[#v.pick + 1] = mk
    v.pickFace = nil   -- (RenderPick places them with the pick on the next frame)
  end
  v.finWorn = fin
  if not v.finEdge then return end
  if fin then
    v.finEdge:SetVertexColor(fin.edge[1], fin.edge[2], fin.edge[3])
    v.finEdge:Show()
    if fin.mark then
      if v.finMarkFile ~= fin.mark then v.finMarkFile = fin.mark; v.finMark:SetTexture(ART .. "pick_" .. fin.mark) end
      local mc = fin.markCol or fin.edge
      v.finMark:SetVertexColor(mc[1], mc[2], mc[3])
      v.finMark:Show()
    else v.finMark:Hide() end
  else
    v.finEdge:Hide(); v.finMark:Hide()
  end
end
-- every frame: the finish's edge breathes (a Prismatic one goes round the colours)
function UM.RenderFinish(e)
  local v = UM.v
  local fin = v.finWorn
  if not (fin and v.finEdge) then return end
  local t = v.t or 0
  v.finEdge:SetAlpha(fin.glow * (0.7 + 0.3 * sin(t * 3)))
  if fin.mark then v.finMark:SetAlpha(fin.glow * (0.6 + 0.4 * sin(t * 2.2 + 1))) end
  if fin.cycle then
    v.finEdge:SetVertexColor(0.55 + 0.45 * sin(t * 1.3), 0.55 + 0.45 * sin(t * 1.3 + 2.1), 0.55 + 0.45 * sin(t * 1.3 + 4.2))
  end
end

---------------------------------------------------------------- the floats
do
  local ON = UM.ON
  local LAV, MEDAL = { 0.75, 0.6, 1 }, { 1, 0.85, 0.35 }
  local O_SPARK = { color = { 0.8, 0.65, 1 } }
  ON.mastery = function(v, m, ev)
    local rank = ev.b or 0
    local medal = MN.MASTERY_MEDAL_AT[MN.MasteryMedal(rank)] == rank
    UM.Float(string.format("%s Mastery %d", MN.MasteryName(ev.a), rank), m.r - 1, m.c, medal and MEDAL or LAV, medal)
    if medal then
      local x, y = UM.CellXY(m.r, m.c)
      v.P:Emit(x, y, 1, "ring"); v.P:Emit(x, y, 12, "sparkle", O_SPARK)
      UM.Sound("ach")
    end
    v.panelDirty = true
  end
  ON.marker = function(v, m, ev)
    UM.Float(string.format("Row %s: deepest yet.", TCF.Commas(ev.a or 0)), m.r - 0.4, m.c, LAV)
    v.dirty = true
  end
end

---------------------------------------------------------------- built once with the mine screen (UI_MinePanel.lua's BuildPanel)
function UM.BuildLadder(v)
  UM.BuildLadderPage(v)
  UM.BuildMarkers(v)
  -- the side panel's pick opens the Pick Ladder
  local U = TCF.UI
  local b = CreateFrame("Button", nil, v.panel)
  b:SetPoint("TOPLEFT", v.panel, "TOPLEFT", 6, -(UM.PICK_Y or 192) + 2); b:SetSize(202, 36)
  b:SetScript("OnClick", function() UM.OpenLadder(); TCF:PlaySound("click") end)
  -- (1.9.1, M5) the swings here and in the layer below, and what a click does (UI_MinePanel.lua)
  U.Tip(b, function(tt) UM.PickTip(tt) end)
  v.ladderBtn = b
end

---------------------------------------------------------------- test mode boosts (TestTools.lua)
if TCF.RegisterTestBoost then
  TCF.RegisterTestBoost("Mine", "mineladderopen", "Mine: open the Pick Ladder", function(self)
    UM.Open()
    return UM.OpenLadder()
  end)
end

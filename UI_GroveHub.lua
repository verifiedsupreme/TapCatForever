-- TapCatForever: Cross-Pollination's other tabs (1.8.0): the Grove (Nectar upgrades and the Bee
-- Hive), the Hybrid Journal and the Swarm (Royal Jelly and Grove Mastery), and the Bless a plot
-- button under the Herbalism garden. The Play tab and the view itself are UI_Grove.lua.
--
-- API (TCF.UI.GV.Hub, called by UI_Grove.lua)
--   Hub.Build(view)     builds the three pages into view.pages.grove / journal / swarm
--   Hub.Refresh(key)    redraws one of them
-- The garden hooks UI_Professions.lua calls (each one only when it exists):
--   TCF.UI.GroveGardenAttach(gardenView, plots, win)   once, when the garden view is built
--   TCF.UI.GroveGardenRefresh(plots)                    on every garden refresh
--   TCF.UI.GroveBlessClick(i, button) -> true           a plot click while blessing (it takes the click)
--   TCF.UI.GrovePlotTip(tt, i)                          a line on a blessed plot's tooltip
local ADDON, TCF = ...
local floor, min, max = math.floor, math.min, math.max

TCF.UI = TCF.UI or {}
local UIG = TCF.UI.GV or {}
TCF.UI.GV = UIG
local Hub = UIG.Hub or {}
UIG.Hub = Hub

local function GV() return TCF.GV end
local function U() return TCF.UI end
local function C() return UIG.COLORS end
local function big(n) return UIG.Big(n) end
local function hex(c) return UIG.Hex(c) end
local function setShown(f, on) if on then f:Show() else f:Hide() end end
local function tex(parent, layer, path, w, h)
  local t = parent:CreateTexture(nil, layer or "ARTWORK")
  if path then t:SetTexture(path) end
  if w then t:SetSize(w, h or w) end
  return t
end

local P = {}   -- the pages' widgets
Hub.P = P

---------------------------------------------------------------- the Grove: upgrades and the hive
local function buildGrove(page)
  local Ui = U()
  local G = {}
  P.grove = G
  local top = Ui.Panel(page, 870, 58, 0.9); top:SetPoint("TOPLEFT", 0, 0)
  G.nectar = Ui.Text(top, "GameFontNormalLarge", "", "LEFT"); G.nectar:SetPoint("TOPLEFT", 14, -10)
  G.sub = Ui.Text(top, "GameFontHighlightSmall", "", "LEFT"); G.sub:SetPoint("TOPLEFT", 14, -34); G.sub:SetWidth(560)
  G.rate = Ui.Text(top, "GameFontHighlightSmall", "", "RIGHT"); G.rate:SetPoint("TOPRIGHT", -14, -12); G.rate:SetWidth(280)
  G.rate2 = Ui.Text(top, "GameFontHighlightSmall", "", "RIGHT"); G.rate2:SetPoint("TOPRIGHT", -14, -32); G.rate2:SetWidth(280)
  local rh = CreateFrame("Frame", nil, top); rh:SetSize(300, 50); rh:SetPoint("TOPRIGHT", -8, -4); rh:EnableMouse(true)
  Ui.Tip(rh, function(tt)
    tt:AddLine("Your hand rate", 1, 0.82, 0)
    tt:AddLine("The middle of your last 10 full rounds, in Nectar a minute. The Bee Hive works at a share of it, never faster than your upgrades would make at grade B.", 1, 1, 1, true)
  end)
  G.cards = {}
  for i, u in ipairs(GV().UPGRADES) do
    local col, row = (i - 1) % 3, floor((i - 1) / 3)
    local c = Ui.Panel(page, 286, 50, 0.9); c:SetPoint("TOPLEFT", col * 292, -64 - row * 54)
    c.u = u
    c.icon = tex(c, "ARTWORK", TCF.Icon(u.icon), 34, 34); c.icon:SetPoint("LEFT", 8, 0); c.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    c.name = Ui.Text(c, "GameFontNormalSmall", u.name, "LEFT"); c.name:SetPoint("TOPLEFT", 50, -8); c.name:SetWidth(130)
    c.lv = Ui.Text(c, "GameFontHighlightSmall", "", "LEFT"); c.lv:SetPoint("TOPLEFT", 50, -26); c.lv:SetWidth(130)
    c.buy = Ui.Button(c, "Buy", 92, 22, function()
      local ok, why = TCF:GroveBuy(u.key)
      if ok then
        TCF:PlaySound("buy")
        if u.key == "lore" and why then
          local herb = TCF:GroveState().lore[why.key] or why.herbs[1]
          local bed = GV().BEDS[why.bed or 1]
          TCF:Print(string.format("Hybrid Lore: %s is part of a secret %s in %s.", UIG.SeedName(herb), why.triple and "three-flower pairing" or "pairing", bed and bed.name or "the Grove"))
        end
      elseif why then TCF:Print(why) end
      Hub.Refresh("grove")
    end)
    c.buy:SetPoint("RIGHT", -8, 0)
    Ui.Tip(c, function(tt)
      local st = TCF:GroveState()
      tt:AddLine(u.name, 1, 0.82, 0)
      if not TCF:GroveUpgradeShown(u.key, st) then
        tt:AddLine(u.needHive and "Build the Bee Hive first." or "Earn 100 Nectar to find the blueprint.", 1, 0.5, 0.4, true)
        return
      end
      tt:AddLine(u.text, 1, 1, 1, true)
      tt:AddLine(u.max and string.format("Level %d of %d.", st.up[u.key] or 0, u.max) or string.format("Level %d.", st.up[u.key] or 0), 0.8, 0.8, 0.8)
      tt:AddLine(u.keep and "Kept through a Swarm." or "A Swarm starts it over (Grove Mastery keeps some).", 0.7, 0.7, 0.7, true)
    end)
    G.cards[i] = c
  end
  -- the hive
  local hp = Ui.Panel(page, 870, 108, 0.9); hp:SetPoint("TOPLEFT", 0, -348)
  G.hp = hp
  G.hiveIcon = tex(hp, "ARTWORK", UIG.ART .. "hive", 64, 64); G.hiveIcon:SetPoint("LEFT", 12, 0)
  G.hTitle = Ui.Text(hp, "GameFontNormal", "Bee Hive", "LEFT"); G.hTitle:SetPoint("TOPLEFT", 88, -12)
  G.hText = Ui.Text(hp, "GameFontHighlightSmall", "", "LEFT"); G.hText:SetPoint("TOPLEFT", 88, -32); G.hText:SetWidth(520)
  local bar = tex(hp, "ARTWORK"); bar:SetSize(520, 12); bar:SetPoint("TOPLEFT", 88, -74); bar:SetColorTexture(0.1, 0.08, 0.04, 0.9)
  G.hFill = tex(hp, "OVERLAY", "Interface\\Buttons\\WHITE8X8"); G.hFill:SetSize(1, 10); G.hFill:SetPoint("TOPLEFT", 89, -75); G.hFill:SetVertexColor(1, 0.78, 0.25)
  G.hAmt = Ui.Text(hp, "GameFontHighlightSmall", "", "LEFT"); G.hAmt:SetPoint("TOPLEFT", 88, -90); G.hAmt:SetWidth(520)
  G.collect = Ui.Button(hp, "Collect", 110, 22, function()
    local n = TCF:GroveCollect()
    if n > 0 then TCF:PGSound("loot", 2); TCF:Print(string.format("Your Bee Hive made %s Nectar.", big(n))) end
    Hub.Refresh("grove")
  end)
  G.collect:SetPoint("RIGHT", -16, 10)
  G.auto = Ui.Text(hp, "GameFontHighlightSmall", "", "RIGHT"); G.auto:SetPoint("TOPRIGHT", -16, -76); G.auto:SetWidth(230)
  Ui.Tip(hp, function(tt)
    local st = TCF:GroveState()
    tt:AddLine("Bee Hive", 1, 0.82, 0)
    tt:AddLine("The hive makes Nectar by itself, also while you're away: a share of your hand rate (Worker Bees and Queen's Favor raise it, Grove Mastery raises its cap).", 1, 1, 1, true)
    tt:AddLine("It works fully for 6 hours after your last whole round by hand (played to the end), then at 15%. It stops once the Nectar Cellar is full of time (8 hours after your last visit, more with Cellar levels).", 0.8, 0.8, 0.8, true)
    tt:AddLine("While you have every Fresh round stored, the hive uses each new one for a small round of its own: 60 seconds of your income in Trade Gold and maybe a Blessed Seed. No Nectar, herbs, coins or reputation.", 0.6, 1, 0.6, true)
  end)
end

local function refreshGrove()
  local G = P.grove
  local st = TCF:GroveState()
  local open = TCF:GroveOpen()
  local GVt = GV()
  G.nectar:SetText(UIG.NectarIcon(20) .. " " .. big(st.nectar) .. " Nectar")
  local wings = 1.10 ^ (st.up.wings or 0)
  G.sub:SetText(string.format("This run %s, ever %s.  Pollinations x%.2f, crosses x%.2f%s.", big(st.run), big(st.ever), wings,
    1.2 ^ (st.up.comb or 0), st.rj > 0 and string.format(", Royal Jelly +%d%%", floor(st.rj * GVt.RJ_BONUS * 100 + 0.5)) or ""))
  local hand = GVt.HandRate(st)
  G.rate:SetText(string.format("Hand rate: %s Nectar a minute", big(hand * 60)))
  G.rate2:SetText(string.format("Best bed: %s", GVt.BEDS[TCF:GroveBestBed(st)].name))
  for _, c in ipairs(G.cards) do
    local u = c.u
    local shown = TCF:GroveUpgradeShown(u.key, st)
    local lv = st.up[u.key] or 0
    local cost = TCF:GroveCost(u.key, st)
    c.icon:SetDesaturated(not shown)
    c.name:SetText(shown and u.name or "|cff888888" .. u.name .. "|r")
    if not shown then
      c.lv:SetText("|cff999999" .. (u.needHive and "Needs the Bee Hive" or "Earn 100 Nectar") .. "|r")
      c.buy:SetText("Locked"); c.buy:SetEnabled(false)
    else
      c.lv:SetText(u.max and string.format("Level %d / %d", lv, u.max) or string.format("Level %d", lv))
      if not cost then c.buy:SetText("Max"); c.buy:SetEnabled(false)
      elseif u.key == "lore" and not GVt.LoreNext(st) then c.buy:SetText("All shown"); c.buy:SetEnabled(false)
      else
        c.buy:SetText(big(cost)); c.buy:SetEnabled(open and st.nectar >= cost)
      end
    end
  end
  -- the hive
  local hive = (st.up.hive or 0) >= 1
  -- the hive: a faint outline until the blueprint is found, grey until it is built
  if G.hiveIcon.SetDesaturated then G.hiveIcon:SetDesaturated(not hive) end
  G.hiveIcon:SetAlpha(hive and 1 or (st.hiveSeen and 0.75 or 0.3))
  if not hive then
    G.hText:SetText(st.hiveSeen and "Buy the Bee Hive above: a helper bee joins your rounds, and the hive makes Nectar while you're away."
      or "Earn 100 Nectar to find the Bee Hive blueprint.")
    G.hFill:SetWidth(1); G.hAmt:SetText(""); G.auto:SetText(""); G.collect:SetEnabled(false)
    return
  end
  local rate = TCF:GroveHiveRate(st)
  local eff = TCF:GroveHiveEff(st)
  local cellar = TCF:GroveCellar(st)
  local warm = st.lastHand and (GVt and TCF.PG.Now() - st.lastHand) < GVt.WARM_SECS
  if rate <= 0 then
    G.hText:SetText("The hive learns from you: play one full round by hand and it starts making Nectar.")
  else
    G.hText:SetText(string.format("%s Nectar a minute (%.1f%% of your hand rate). %s Cellar: %d hours.",
      big(rate * 60), eff * 100, warm and "|cff60ff60Warm: working fully.|r" or "|cffaaaaaaCold: 15% until you play a whole round by hand.|r", floor(cellar / 3600 + 0.5)))
  end
  local cap = max(1, rate * cellar)
  G.hFill:SetWidth(max(1, 518 * min(1, st.honey / cap)))
  G.hAmt:SetText(string.format("%s Nectar waiting", big(st.honey)))
  G.collect:SetEnabled(open and st.honey >= 1)
  G.auto:SetText(string.format("Hive rounds: %d (%s Trade Gold)", st.autoRounds or 0, TCF.GoldStr and TCF.GoldStr(st.autoGold or 0) or big(st.autoGold)))
end

---------------------------------------------------------------- the Hybrid Journal
local function buildJournal(page)
  local Ui = U()
  local J = {}
  P.journal = J
  local top = Ui.Panel(page, 870, 54, 0.9); top:SetPoint("TOPLEFT", 0, 0)
  tex(top, "ARTWORK", UIG.ART .. "seal", 40, 40):SetPoint("LEFT", 10, 0)
  J.title = Ui.Text(top, "GameFontNormalLarge", "", "LEFT"); J.title:SetPoint("TOPLEFT", 58, -8)
  J.sub = Ui.Text(top, "GameFontHighlightSmall", "", "LEFT"); J.sub:SetPoint("TOPLEFT", 58, -32); J.sub:SetWidth(800)
  J.cards = {}
  for i, h in ipairs(GV().HYBRIDS) do
    local col, row = (i - 1) % 4, floor((i - 1) / 4)
    local c = Ui.Panel(page, 213, 128, 0.9); c:SetPoint("TOPLEFT", col * 219, -60 - row * 132)
    c.h = h
    c.icon = tex(c, "ARTWORK", nil, 36, 36); c.icon:SetPoint("TOPLEFT", 8, -8); c.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    c.name = Ui.Text(c, "GameFontNormalSmall", "", "LEFT"); c.name:SetPoint("TOPLEFT", 50, -8); c.name:SetWidth(156)
    c.herbs = Ui.Text(c, "GameFontHighlightSmall", "", "LEFT"); c.herbs:SetPoint("TOPLEFT", 50, -26); c.herbs:SetWidth(156)
    c.text = Ui.Text(c, "GameFontHighlightSmall", "", "LEFT"); c.text:SetPoint("TOPLEFT", 8, -52); c.text:SetWidth(198)
    if c.text.SetMaxLines then c.text:SetMaxLines(5) end
    c:EnableMouse(true)
    Ui.Tip(c, function(tt)
      local st = TCF:GroveState()
      local found = st.journal[h.key]
      tt:AddLine((found or h.known) and h.name or "A secret pairing", 1, 0.82, 0)
      if found or h.known then
        local list = {}
        for _, k in ipairs(h.herbs) do list[#list + 1] = UIG.SeedName(k) end
        tt:AddLine(table.concat(list, " + ") .. (h.triple and " (a triple cross)" or ""), 0.78, 0.55, 1, true)
        tt:AddLine(h.text, 1, 1, 1, true)
      else
        tt:AddLine(string.format("Two flowers of %s cross into something new%s.", GV().BEDS[h.bed or 1].name, h.triple and ", and a third one on top (a triple cross)" or ""), 1, 1, 1, true)
        tt:AddLine("Hybrid Lore in the Grove shows one flower of a secret pairing.", 0.8, 0.8, 0.8, true)
      end
      tt:AddLine(found and "In your journal." or "Not found yet.", found and 0.4 or 0.7, found and 1 or 0.7, found and 0.4 or 0.7)
    end)
    J.cards[i] = c
  end
end

local function refreshJournal()
  local J = P.journal
  local st = TCF:GroveState()
  local GVt = GV()
  local n, total = TCF:GroveJournal(st)
  J.title:SetText(string.format("Hybrid Journal: %d of %d", n, total))
  local nextStep
  for _, s in ipairs(GVt.JOURNAL_STEPS) do if n < s.n then nextStep = s; break end end
  J.sub:SetText(string.format("Your garden grows %d%% faster.%s", floor((GVt.Growth(TCF) - 1) * 100 + 0.5),
    nextStep and string.format(" At %d: %s.", nextStep.n, nextStep.text) or " The journal is full. You are a Keeper of the Grove."))
  for _, c in ipairs(J.cards) do
    local h = c.h
    local found = st.journal[h.key]
    local shown = found or h.known
    c.icon:SetTexture(TCF.Icon(shown and h.icon or "INV_Misc_QuestionMark"))
    c.icon:SetDesaturated(not found)
    c.name:SetText(shown and ((found and hex(C().purple) or hex(C().gold)) .. h.name .. "|r") or "|cff999999A secret pairing|r")
    local herbs
    if shown then
      local list = {}
      for _, k in ipairs(h.herbs) do list[#list + 1] = UIG.SeedName(k) end
      herbs = table.concat(list, " + ")
    elseif st.lore[h.key] then
      herbs = hex(C().blue) .. UIG.SeedName(st.lore[h.key]) .. " + ?" .. (h.triple and " + ?" or "") .. "|r"
    else
      herbs = "|cff888888? + ?" .. (h.triple and " + ?" or "") .. "|r"
    end
    c.herbs:SetText(herbs)
    if shown then c.text:SetText(h.text)
    else c.text:SetText(string.format("|cff999999Somewhere in %s.%s|r", GVt.BEDS[h.bed or 1].name, h.triple and " A triple cross: needs the Wildflower Meadow at level 2." or "")) end
  end
end

---------------------------------------------------------------- the Swarm
local function buildSwarm(page)
  local Ui = U()
  local W = {}
  P.swarm = W
  local left = Ui.Panel(page, 430, 456, 0.9); left:SetPoint("TOPLEFT", 0, 0)
  tex(left, "ARTWORK", UIG.ART .. "jelly", 56, 56):SetPoint("TOPLEFT", 12, -10)
  W.rj = Ui.Text(left, "GameFontNormalLarge", "", "LEFT"); W.rj:SetPoint("TOPLEFT", 78, -14); W.rj:SetWidth(340)
  W.rjSub = Ui.Text(left, "GameFontHighlightSmall", "", "LEFT"); W.rjSub:SetPoint("TOPLEFT", 78, -40); W.rjSub:SetWidth(340)
  W.rank = Ui.Text(left, "GameFontNormal", "", "LEFT"); W.rank:SetPoint("TOPLEFT", 14, -84); W.rank:SetWidth(400)
  local bar = tex(left, "ARTWORK"); bar:SetSize(400, 12); bar:SetPoint("TOPLEFT", 14, -106); bar:SetColorTexture(0.1, 0.08, 0.04, 0.9)
  W.fill = tex(left, "OVERLAY", "Interface\\Buttons\\WHITE8X8"); W.fill:SetSize(1, 10); W.fill:SetPoint("TOPLEFT", 15, -107); W.fill:SetVertexColor(1, 0.82, 0.3)
  W.rankSub = Ui.Text(left, "GameFontHighlightSmall", "", "LEFT"); W.rankSub:SetPoint("TOPLEFT", 14, -122); W.rankSub:SetWidth(400)
  W.gain = Ui.Text(left, "GameFontHighlight", "", "LEFT"); W.gain:SetPoint("TOPLEFT", 14, -160); W.gain:SetWidth(400)
  W.why = Ui.Text(left, "GameFontHighlightSmall", "", "LEFT"); W.why:SetPoint("TOPLEFT", 14, -204); W.why:SetWidth(400)
  W.btn = Ui.Button(left, "Swarm", 160, 26, function() if W.confirm then W.confirm:Open() end end)
  W.btn:SetPoint("TOPLEFT", 14, -244)
  W.rules = Ui.Text(left, "GameFontHighlightSmall", "", "LEFT"); W.rules:SetPoint("TOPLEFT", 14, -284); W.rules:SetWidth(400)
  W.rules:SetText(table.concat({
    "|cffffd100A Swarm|r opens with Felwood (Herbalism 250) and needs 1M Nectar this run. It starts a new run: your Nectar, upgrades, hive honey and beds start over.",
    "|cffffd100You keep|r your Royal Jelly, the Hybrid Journal, Hybrid Lore, Blessed Seeds, Fresh rounds and everything already paid out.",
    "|cffffd100Royal Jelly|r gives +2% Nectar each, for good, and raises your Grove Mastery.",
  }, "\n\n"))
  local right = Ui.Panel(page, 432, 456, 0.9); right:SetPoint("TOPLEFT", 438, 0)
  local rt = Ui.Text(right, "GameFontNormal", "Grove Mastery perks", "LEFT"); rt:SetPoint("TOPLEFT", 14, -12)
  W.perks = {}
  for i, m in ipairs(GV().MASTERY) do
    local fs = Ui.Text(right, "GameFontHighlightSmall", "", "LEFT"); fs:SetPoint("TOPLEFT", 14, -36 - (i - 1) * 20); fs:SetWidth(404)
    fs.m = m
    W.perks[i] = fs
  end
  W.ms = Ui.Text(right, "GameFontHighlightSmall", "", "LEFT"); W.ms:SetPoint("TOPLEFT", 14, -36 - #GV().MASTERY * 20 - 14); W.ms:SetWidth(404)
  -- the confirm card
  local O = TCF.UI.PG.Overlay(page, { w = 420, h = 190, title = "Swarm", dim = 0.5 })
  W.confirm = O
  O.text = Ui.Text(O.content, "GameFontHighlight", "", "CENTER"); O.text:SetPoint("TOP", 0, -6); O.text:SetWidth(390)
  local yes = Ui.Button(O.content, "Swarm", 130, 22, function()
    O:Close()
    local gain, why = TCF:GroveSwarm()
    if gain then
      TCF:PGSound("level", 1)
      TCF:Print(string.format("Your bees swarm to a new grove. +%d Royal Jelly (Grove Mastery %d).", gain, TCF:GroveMastery()))
      if UIG.NewRound then UIG.NewRound() end
    elseif why then TCF:Print(why) end
    Hub.Refresh("swarm")
  end)
  yes:SetPoint("BOTTOMRIGHT", O.content, "BOTTOM", -6, 6)
  O.yes = yes
  local no = Ui.Button(O.content, "Not now", 130, 22, function() O:Close() end)
  no:SetPoint("BOTTOMLEFT", O.content, "BOTTOM", 6, 6)
  O:SetScript("OnShow", function()
    O.text:SetText(string.format("Start a new run for %s+%d Royal Jelly|r?\n\nYour Nectar, upgrades and beds start over. Your journal, Royal Jelly and Blessed Seeds stay.",
      hex(C().gold), TCF:GroveSwarmGain() or 0))
  end)
end

local function refreshSwarm()
  local W = P.swarm
  local st = TCF:GroveState()
  local GVt = GV()
  local rank = TCF:GroveMastery(st)
  W.rj:SetText(string.format("%d Royal Jelly", st.rj))
  W.rjSub:SetText(string.format("+%d%% Nectar from every round. %d %s so far.", floor(st.rj * GVt.RJ_BONUS * 100 + 0.5), st.swarms, st.swarms == 1 and "Swarm" or "Swarms"))
  W.rank:SetText(string.format("Grove Mastery %d of %d", rank, GVt.MASTERY_MAX))
  if rank >= GVt.MASTERY_MAX then
    W.fill:SetWidth(398); W.rankSub:SetText("The highest rank.")
  else
    local a, b = GVt.MasteryNeed(rank), GVt.MasteryNeed(rank + 1)
    W.fill:SetWidth(max(1, 398 * min(1, (st.rj - a) / max(1, b - a))))
    W.rankSub:SetText(string.format("Rank %d at %d Royal Jelly.", rank + 1, b))
  end
  local gain = TCF:GroveSwarmGain() or 0
  local nextAt = TCF:GroveSwarmNext(st)
  local can, why = true, nil
  local skillWhy = GVt.SwarmSkillWhy and GVt.SwarmSkillWhy(TCF)
  if not TCF:GroveOpen() then can, why = false, "Cross-Pollination opens with Herbalism."
  elseif skillWhy then can, why = false, skillWhy
  elseif st.run < GVt.SWARM_RUN then can, why = false, string.format("A Swarm needs %s Nectar this run (you have %s).", big(GVt.SWARM_RUN), big(st.run))
  elseif gain < GVt.SWARM_MIN then
    can, why = false, string.format("A Swarm gives at least %d Royal Jelly. Make more Nectar: the next %d come at %s Nectar ever (you have %s).",
      GVt.SWARM_MIN, GVt.SWARM_MIN, big(nextAt), big(st.ever))
  end
  if can then W.gain:SetText(string.format("A Swarm now: %s+%d Royal Jelly|r", hex(C().gold), gain))
  elseif gain >= GVt.SWARM_MIN then W.gain:SetText(string.format("A Swarm now: |cff999999not yet|r  (+%d Royal Jelly waiting)", gain))
  else W.gain:SetText(string.format("A Swarm now: |cff999999not yet|r  (next +%d at %s Nectar ever)", GVt.SWARM_MIN, big(nextAt))) end
  W.why:SetText(why and ("|cffff7060" .. why .. "|r") or string.format("Each Royal Jelly past this needs more Nectar ever: one more at %s.", big(nextAt)))
  W.btn:SetEnabled(can and not (UIG.LockedRound and UIG.LockedRound()))
  for _, fs in ipairs(W.perks) do
    local m = fs.m
    local on = rank >= m.rank
    fs:SetText(string.format("%s%2d|r  %s%s|r", on and hex(C().green) or "|cff888888", m.rank, on and "|cffffffff" or "|cff999999", m.text))
  end
  W.ms:SetText(string.format("Each new highest rank on the account also pays 10 TapCoins a rank, once.\nAccount best: rank %d.", TCF:PGAccount("grove").rankPaid or 0))
end

---------------------------------------------------------------- the hub
function Hub.Build(view)
  buildGrove(view.pages.grove)
  buildJournal(view.pages.journal)
  buildSwarm(view.pages.swarm)
end
function Hub.Refresh(key)
  if key == "grove" and P.grove then refreshGrove()
  elseif key == "journal" and P.journal then refreshJournal()
  elseif key == "swarm" and P.swarm then refreshSwarm() end
end

---------------------------------------------------------------- the garden: Bless a plot
-- a button under the garden turns Bless mode on; the next click on a growing plot puts a Blessed
-- Seed on it (its next harvest: +1 herb and 5 points more rare chance)
local garden
function TCF.UI.GroveGardenAttach(gardenView, plots, win)
  if not gardenView or garden then return end
  local Ui = U()
  garden = { view = gardenView, plots = plots, win = win, mode = false }
  UIG.garden = garden
  garden.btn = Ui.Button(gardenView, "Bless a plot", 150, 20, function()
    garden.mode = not garden.mode
    TCF:PlaySound("click")
    if win and win.Refresh then win:Refresh() end
  end)
  garden.btn:SetPoint("TOPLEFT", 12, -386)
  garden.text = Ui.Text(gardenView, "GameFontHighlightSmall", "", "LEFT"); garden.text:SetPoint("LEFT", garden.btn, "RIGHT", 10, 0); garden.text:SetWidth(360)
  Ui.Tip(garden.btn, function(tt)
    local st = TCF:GroveState()
    tt:AddLine("Blessed Seeds", 1, 0.82, 0)
    tt:AddLine("Fresh rounds of Cross-Pollination give Blessed Seeds. Bless a plot: its next harvest gives one more herb and 5 points more chance of its rare herb (never Black Lotus).", 1, 1, 1, true)
    tt:AddLine(string.format("You have %d.", st.pouch), 0.6, 1, 0.6)
    tt:AddLine("Click this, then click a plot.", 0.8, 0.8, 0.8)
  end)
  for _, p in ipairs(plots) do
    p.groveMark = tex(p, "OVERLAY", UIG.ART .. "seed", 18, 18); p.groveMark:SetPoint("TOPRIGHT", -24, -4); p.groveMark:Hide()
    p.groveGlow = tex(p, "OVERLAY", "Interface\\Buttons\\CheckButtonHilight"); p.groveGlow:SetAllPoints(); UIG.add(p.groveGlow); p.groveGlow:Hide()
  end
end

function TCF.UI.GroveGardenRefresh(plots)
  if not garden then return end
  local open = TCF:GroveOpen()
  local st = GV().Peek(TCF)
  local pouch = st and st.pouch or 0
  local any = false
  local g = TCF:GardenState()
  for i, p in ipairs(plots or garden.plots) do
    local blessed = open and TCF:GroveBlessed(i)
    if blessed then any = true end
    if p.groveMark then setShown(p.groveMark, blessed) end
    if p.groveGlow then setShown(p.groveGlow, garden.mode and i <= (g.n or 0) and not blessed) end
  end
  if garden.mode and pouch < 1 then garden.mode = false end
  local show = open and (pouch > 0 or any)
  setShown(garden.btn, show); setShown(garden.text, show)
  if not show then garden.mode = false; return end
  garden.btn:SetText(garden.mode and "Cancel blessing" or string.format("Bless a plot (%d)", pouch))
  garden.text:SetText(garden.mode and "|cff60ff60Click a plot to bless its next harvest.|r"
    or string.format("%s %d Blessed %s from Cross-Pollination.", UIG.SeedIcon(14), pouch, pouch == 1 and "Seed" or "Seeds"))
end

function TCF.UI.GroveBlessClick(i, button)
  if not (garden and garden.mode) then return false end
  if button == "RightButton" then garden.mode = false; return true end
  local ok, why = TCF:GroveBless(i)
  if ok then
    TCF:PGSound("loot", 2)
    local st = TCF:GroveState()
    if st.pouch < 1 then garden.mode = false end
  elseif why then TCF:Print(why) end
  return true
end

function TCF.UI.GrovePlotTip(tt, i)
  if TCF:GroveOpen() and TCF:GroveBlessed(i) then
    -- a blessing never touches Black Lotus: the plot growing a Lotus herb only gets the extra herb
    local g = TCF.GardenState and TCF:GardenState()
    local p = g and g.plots and g.plots[i]
    local sd = p and p.seed and TCF.SEED_BY_KEY[p.seed]
    local rare = sd and sd.rare and sd.rare[1]
    if rare and rare ~= "lotus" then
      tt:AddLine("Blessed: its next harvest gives one more herb and 5 points more chance of its rare herb.", 0.4, 1, 0.6, true)
    elseif rare == "lotus" then
      tt:AddLine("Blessed: its next harvest gives one more herb. A blessing never changes the Black Lotus chance.", 0.4, 1, 0.6, true)
    else
      tt:AddLine("Blessed: its next harvest gives one more herb (and 5 points more rare chance for a herb that has a rare one).", 0.4, 1, 0.6, true)
    end
  end
end

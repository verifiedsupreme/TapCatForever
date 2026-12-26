-- TapCatForever: Abilities page (learn class abilities with TapCoins, and (1.9.1) train their ranks)
-- (1.9.3) It is a page of the Adventure tab now, not a tab of its own: the Abilities button on the
-- Adventure page opens it, and Back to the fight (left of Train all) or the Adventure tab goes back.
-- UI.lua still numbers it (win.TAB_ABILITIES): SelectTab(win.TAB_ABILITIES) opens it, and TCF:OpenAbilities.
--
-- Each row: the ability's name and rank, the numbers of the rank the cat has, the kind and cooldown at
-- the top right, what the next rank needs at the bottom right, and one button: the price to learn or
-- train now, "Level N" when the cat must level first, "Max rank" or "Known". Train all (top right)
-- learns and trains everything the TapCoins allow now, cheapest first, after a Yes / No box.
-- The compact view scales this same 560 x 494 page, so everything fits the full layout.
local ADDON, TCF = ...

local KIND_TEXT = {
  nuke = "Attack", aoe = "Hits all enemies", dot = "Damage over time", heal = "Heal", shield = "Absorb shield",
  buff = "Damage buff", defense = "Defensive", stun = "Crowd control", execute = "Finisher", drain = "Drain",
  passive = "Passive", ward = "Passive defense",
}
TCF.ABILITY_KIND_TEXT = KIND_TEXT

local GREY, GREEN = "|cff888888", "|cff40ff40"

-- what a row shows: name line, numbers line, kind line, next-rank line, button text and state
function TCF.UI.AbilityRowState(class, ab)
  local T = TCF
  local rank = T:AbilityRank(class, ab.key)
  local n = #ab.ranks
  local st = { rank = rank, ranks = n }
  local row = ab.ranks[math.max(1, rank)]
  -- (1.9.1 review) the name, and its rank in the small grey font after it (st.title, st.rankText); st.name has both
  if rank == 0 then
    st.title, st.rankText = "|cffaaaaaa" .. ab.name .. "|r", GREY .. "(level " .. ab.level .. ")|r"
  elseif n > 1 then
    st.title, st.rankText = "|cffffd100" .. ab.name .. "|r", GREY .. "Rank " .. rank .. " of " .. n .. "|r"
  else
    st.title, st.rankText = "|cffffd100" .. ab.name .. "|r", ""
  end
  st.name = st.title .. (st.rankText ~= "" and ("  " .. st.rankText) or "")
  st.desc = T.AbilityText(ab, row)
  local cdText = T.AbilityCooldownText(ab)
  st.kind = (KIND_TEXT[ab.kind] or "") .. (cdText and (", " .. cdText) or "")
  local r, nrow, cost, levelOk = T:AbilityNextRank(class, ab.key)
  st.next = ""
  if rank == 0 then
    if levelOk then st.button, st.cost = "cost", cost else st.button = "Level " .. ab.level end
  elseif not r then
    st.button = n > 1 and "Max rank" or "Known"
    st.next = n > 1 and (GREY .. "Highest rank|r") or ""
  elseif levelOk then
    st.button, st.cost = "cost", cost
    st.next = GREEN .. "Rank " .. r .. " ready|r"
  else
    st.button = "Level " .. nrow.level
    st.next = GREY .. "Rank " .. r .. " at level " .. nrow.level .. "|r"
  end
  return st
end

-- the row's tooltip lines: { text, r, g, b, wrap }
function TCF.UI.AbilityTipLines(class, ab)
  local T = TCF
  local out = {}
  local function add(t, r, g, b, wrap) out[#out + 1] = { t, r or 1, g or 1, b or 1, wrap } end
  local rank = T:AbilityRank(class, ab.key)
  local n = #ab.ranks
  add(ab.name, 1, 0.82, 0)
  if rank > 0 and n > 1 then add(string.format("Rank %d of %d", rank, n), 0.6, 0.6, 0.6)
  elseif rank == 0 then add(n > 1 and string.format("Not learned yet (%d ranks)", n) or "Not learned yet", 0.6, 0.6, 0.6) end
  local flavour = T.AbilityFlavour(ab)
  if flavour then add(flavour, 1, 1, 1, true) end
  if rank > 0 then add("Now: " .. T.AbilityText(ab, ab.ranks[rank]), 0.4, 1, 0.4, true) end
  local r, row, cost = T:AbilityNextRank(class, ab.key)
  if r == 1 then
    add(string.format("Learn it at level %d: %s %s TapCoins.", row.level, T.AbilityText(ab, row), T.Commas(cost)), 1, 0.82, 0, true)
  elseif r then
    add(string.format("Next: Rank %d at level %d: %s %s TapCoins.", r, row.level, T.AbilityText(ab, row), T.Commas(cost)), 1, 0.82, 0, true)
  elseif n > 1 then
    add("This is its highest rank.", 0.6, 0.6, 0.6)
  end
  local cdText = T.AbilityCooldownText(ab)
  if cdText then add(cdText, 0.7, 0.7, 0.7) end
  return out
end

-- Train all: the button's label, whether it can be clicked, its tooltip and its Yes / No question
function TCF.UI.AbilityTrainAllState(class)
  local T = TCF
  local steps = T:AbilitySteps(class)
  local plan, total, learns, ranks = T:AbilityTrainPlan(class, T.db.coins or 0)
  local st = { count = #steps, label = "Train all (" .. #steps .. ")", enabled = #plan > 0, total = total, learns = learns, ranks = ranks }
  if #steps == 0 then
    -- nothing more at any level (always true at level 60): no promise of more to come
    local more = false
    for _, ab in ipairs(T.ABILITIES[class] or {}) do
      if T:AbilityNextRank(class, ab.key) then more = true; break end
    end
    st.tip = more and "Nothing new to learn or train at this level. New ranks come as your cat levels up."
      or "Every ability is at its highest rank."
  elseif #plan == 0 then
    -- only an ability's next step can come first: the cheapest of those
    local first
    for _, ab in ipairs(T.ABILITIES[class] or {}) do
      local r, _, cost, ok = T:AbilityNextRank(class, ab.key)
      if r and ok and (not first or cost < first) then first = cost end
    end
    st.tip = string.format("You need %s TapCoins for the cheapest step.", T.Commas(first or 0))
  else
    st.tip = string.format("Learns and trains everything your TapCoins allow right now, cheapest first: %s for %s TapCoins.",
      T.AbilityPlanText(learns, ranks), T.Commas(total))
    st.question = string.format("%s for %s TapCoins?", T.AbilityPlanText(learns, ranks, true), T.Commas(total))
  end
  return st
end

TCF.UI.Builders.abilities = function(page, win)
  local U = TCF.UI
  local Text, Button, Panel = U.Text, U.Button, U.Panel
  local title = Text(page, "GameFontNormalLarge", nil, "LEFT"); title:SetPoint("TOPLEFT", 16, -14)
  -- (1.9.1 review) short enough for one line beside Train all
  local sub = Text(page, "GameFontDisableSmall", "Your cat uses these in Adventure, at the highest rank you trained.", "LEFT")
  sub:SetPoint("TOPLEFT", 16, -34); sub:SetWidth(400)
  local trainAll = Button(page, "Train all", 120, 22, function()
    local class = TCF.db.class
    local st = U.AbilityTrainAllState(class)
    if not st.enabled or not st.question then return end
    -- Yes buys at most what the question named, even if TapCoins came in while the box was open
    local total = st.total
    U.FaireConfirm(st.question, function() TCF:TrainAllAbilities(class, total) end)
  end)
  trainAll:SetPoint("TOPRIGHT", -16, -12)
  U.Tip(trainAll, function(tt)
    local st = U.AbilityTrainAllState(TCF.db.class)
    tt:AddLine("Train all", 1, 0.82, 0)
    tt:AddLine(st.tip, 1, 1, 1, true)
  end)
  -- (1.9.3) back to the Adventure tab's fight, left of Train all
  local back = Button(page, "Back to the fight", 130, 22, function()
    win:SelectTab(win.TAB_ADVENTURE or 2); TCF:PlaySound("click")
  end)
  back:SetPoint("RIGHT", trainAll, "LEFT", -6, 0)
  U.Tip(back, function(tt)
    tt:AddLine("Back to the fight", 1, 0.82, 0)
    tt:AddLine("Back to Adventure, where your cat fights with these abilities.", 1, 1, 1, true)
  end)
  local rows = {}
  for i = 1, 10 do
    local r = Panel(page, 528, 40, 0.85); r:SetPoint("TOP", 0, -56 - (i - 1) * 43)
    r.icon = r:CreateTexture(nil, "ARTWORK"); r.icon:SetSize(32, 32); r.icon:SetPoint("LEFT", 6, 0)
    r.name = Text(r, "GameFontNormal", nil, "LEFT"); r.name:SetPoint("TOPLEFT", r.icon, "TOPRIGHT", 8, -1)
    if r.name.SetWordWrap then r.name:SetWordWrap(false) end   -- one line, kept clear of the kind (see below)
    -- (1.9.1 review) the rank in the small font right after the name, and the kind and cooldown in 9 px, with a narrower
    -- button: "Arcane Explosion  Rank 1 of 5" ran into "Hits all enemies, 5 sec cooldown"
    r.rank = Text(r, "GameFontDisableSmall", nil, "LEFT"); r.rank:SetPoint("BOTTOMLEFT", r.name, "BOTTOMRIGHT", 6, 1)
    if r.rank.SetWordWrap then r.rank:SetWordWrap(false) end
    r.desc = Text(r, "GameFontHighlightSmall", nil, "LEFT"); r.desc:SetPoint("BOTTOMLEFT", r.icon, "BOTTOMRIGHT", 8, 1); r.desc:SetWidth(270)
    r.kind = Text(r, "GameFontDisableSmall", nil, "RIGHT"); r.kind:SetPoint("TOPRIGHT", -100, -6)
    if r.kind.SetFont then r.kind:SetFont(STANDARD_TEXT_FONT or "Fonts\\FRIZQT__.TTF", 9, "") end
    r.next = Text(r, "GameFontHighlightSmall", nil, "RIGHT"); r.next:SetPoint("BOTTOMRIGHT", -100, 6); r.next:SetWidth(112)
    r.learn = Button(r, "Learn", 84, 22, function()
      local ab, class = r.ab, TCF.db.class
      if not ab then return end
      if TCF:AbilityRank(class, ab.key) == 0 then TCF:LearnAbility(class, ab.key) else TCF:TrainAbility(class, ab.key) end
    end)
    r.learn:SetPoint("RIGHT", -8, 0)
    r:EnableMouse(true)
    U.Tip(r, function(tt)
      if not r.ab then return end
      for _, l in ipairs(U.AbilityTipLines(TCF.db.class, r.ab)) do tt:AddLine(l[1], l[2], l[3], l[4], l[5]) end
    end)
    rows[i] = r
  end
  page.abil = { title = title, sub = sub, trainAll = trainAll, back = back, rows = rows }
  TCF.UI.abilitiesPage = page   -- (tests)
  return function(full)
    local class = TCF.db.class
    local cl = TCF.CLASS_BY_KEY[class]
    title:SetText(cl.name .. " abilities")
    local st = U.AbilityTrainAllState(class)
    trainAll:SetText(st.label); trainAll:SetEnabled(st.enabled)
    local list = TCF.ABILITIES[class]
    for i, r in ipairs(rows) do
      local a = list[i]
      r.ab = a
      if a then
        r:Show()
        local rs = U.AbilityRowState(class, a)
        r.icon:SetTexture(TCF.Icon(a.icon)); r.icon:SetDesaturated(rs.rank == 0)
        r.desc:SetText(rs.desc)
        r.kind:SetText(rs.kind)
        -- the name and its rank end before the kind and cooldown start (the row is 528 wide: the name starts at 46,
        -- the kind ends at 428); a name that would still run into it ends in "..." (the tooltip has it all). Widths are
        -- measured where the game can, else worked out a little wide (the names 7.8 px a letter, the small fonts 6.3 and 5.6)
        local function plain(t) return (tostring(t or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")) end
        local kindW = tonumber((r.kind.GetStringWidth and r.kind:GetStringWidth())) or #plain(rs.kind) * 5.6
        r.rank:SetText(rs.rankText)
        local rankW = rs.rankText == "" and 0 or ((tonumber((r.rank.GetStringWidth and r.rank:GetStringWidth())) or #plain(rs.rankText) * 6.3) + 6)
        r.name:SetText(rs.title)
        local nameW = tonumber((r.name.GetStringWidth and r.name:GetStringWidth())) or #plain(rs.title) * 7.8
        r.name:SetWidth(math.max(60, math.min(nameW + 1, 428 - 46 - 8 - kindW - rankW)))
        r.next:SetText(rs.next)
        if rs.button == "cost" then
          r.learn:SetText(U.coinStr(rs.cost, 12)); r.learn:SetEnabled(TCF.db.coins >= rs.cost)
        else
          r.learn:SetText(rs.button); r.learn:SetEnabled(false)
        end
      else
        r:Hide()
      end
    end
  end
end

-- TapCatForever: a slim banner inside the main window while you are in a real WoW dungeon or
-- raid. It is part of the window (not a pop-up): a child of the character column at its bottom,
-- under the stats, so it never covers the tabs, the page or the What's new strip. Three short
-- lines: where you are, which boss finishes the run and what that gives (1.7.12: the dungeon's set
-- and companion; 1.7.17 hotfix: only the last boss finishes it), the bosses killed this run and a
-- hint when real bosses there have rewards; the details are in its tooltip. (1.9.1) In a raid it also
-- says every boss gives a Raider's Hoard once a week, and how many this raid has left for this character
-- this week (Dungeons.lua). It updates while the window is open and hides outside instances.
local ADDON, TCF = ...

-- (1.7.12) what finishing this place gives: its cosmetic set and companion cat (RealDungeons.lua)
function TCF:DungeonBannerGives(here)
  local t = TCF.RealDungeonTier and TCF.RealDungeonTier(here)
  local r = t and self.RealDungeonRewards and self:RealDungeonRewards(t.key)
  local gives, new = {}, {}
  if r and r.set then
    local have, total = self:CosmeticSetProgress(r.set.key)
    -- "the Deadmines set", not "the The Deadmines set"
    local s = "the " .. r.set.name:gsub("^The ", "") .. " set"
    gives[#gives + 1] = s .. (have >= total and " (you have it)" or "")
    if have < total then new[#new + 1] = s end
  end
  for _, c in ipairs(r and r.companions or {}) do
    local owned = self.CompanionOwned and self:CompanionOwned(c.key)
    gives[#gives + 1] = c.name .. (owned and " (you have it)" or ", a companion cat")
    if not owned then new[#new + 1] = c.name end
  end
  return gives, new
end

-- The banner's lines: { headline, line, ... } or nil outside a dungeon or raid.
function TCF:DungeonBannerLines()
  local here = TCF.CurrentInstance and TCF.CurrentInstance()
  if not here or not self.db then return nil end
  local raid = here.type == "raid"
  local coins = TCF.DUNGEON_BOSS_COINS and TCF.DUNGEON_BOSS_COINS[here.type] or (raid and 30 or 15)
  local name = here.name or (raid and "a raid" or "a dungeon")
  local gives = self:DungeonBannerGives(here)
  -- (1.7.17 hotfix) the run is finished by its last boss
  local t = TCF.RealDungeonTier and TCF.RealDungeonTier(here)
  -- (1.8.x) a WoW: Forever dungeon (RealDungeons.lua TCF.FOREVER_DUNGEONS) is a place with a last boss too
  local finish = t and TCF.DungeonFinishText and TCF.DungeonFinishText(t.key)
  local line2
  if finish and #gives > 0 then
    line2 = string.format("Defeat %s for %s. Each boss gives %d TapCoins.", finish, table.concat(gives, " and "), coins)
  elseif finish then
    line2 = string.format("The run is finished when you defeat %s. Each boss gives %d TapCoins.", finish, coins)
  else
    line2 = string.format("Each boss gives %d TapCoins.", coins)
  end
  local lines = { string.format("You're in %s.", name), line2 }
  local run = self.db.dungeonRun
  local progress
  if run and run.id == here.id and not run.leftAt then
    progress = string.format("Bosses this run: %d.", run.bosses or 0)
    if run.rewarded then progress = progress .. " Finished." end
  end
  if progress then lines[#lines + 1] = progress end
  -- (1.9.1) a raid: every boss gives this character a Raider's Hoard once a week (Dungeons.lua)
  if raid then
    lines[#lines + 1] = "Every boss here gives you a Raider's Hoard, once a week for each boss on each character."
    local h = self.RaidHoardsHere and self:RaidHoardsHere(here)
    if h and #h.left > 0 then
      lines[#lines + 1] = "Raider's Hoards still waiting this week: " .. table.concat(h.left, ", ") .. "."
    elseif h then
      lines[#lines + 1] = "You have this week's Raider's Hoard from every boss here. More after the weekly reset."
    end
  end
  -- real boss rewards here that this character doesn't have yet
  local parts = {}
  for _, b in ipairs(self.RealBossesIn and self:RealBossesIn(here.name) or {}) do
    for _, r in ipairs(b.rewards) do
      local it = TCF.ITEMS[r.id]
      if it and not self.db.owned[r.id] then
        parts[#parts + 1] = string.format("%s (%s, %s)", b.name, it.name,
          (r.chance or 0) >= 1 and "first kill" or (math.floor(r.chance * 100 + 0.5) .. "% each kill"))
      end
    end
  end
  if #parts > 0 then lines[#lines + 1] = "Real boss rewards here: " .. table.concat(parts, "; ") .. "." end
  return lines, #parts
end

-- The three short lines shown in the banner itself (the full lines are in its tooltip):
-- where you are; what finishing gives (or the coins); bosses this run and the real boss
-- rewards hint. Each stays under about 50 characters so it fits the character column.
function TCF:DungeonBannerShort()
  local here = TCF.CurrentInstance and TCF.CurrentInstance()
  if not here or not self.db then return nil end
  local raid = here.type == "raid"
  local coins = TCF.DUNGEON_BOSS_COINS and TCF.DUNGEON_BOSS_COINS[here.type] or (raid and 30 or 15)
  local name = here.name or (raid and "a raid" or "a dungeon")
  local l1 = "|cffffd100" .. string.format("You're in %s.", name) .. "|r"
  -- which boss finishes the run, and the first thing still to earn here (short: the full lists are in
  -- the tooltip). The first of these that fits the column.
  local _, new = self:DungeonBannerGives(here)
  local t = TCF.RealDungeonTier and TCF.RealDungeonTier(here)
  -- (1.8.0) an unreleased Forever dungeon's last boss is only a guess, so it isn't named
  local list = t and not t.unreleased and TCF.DUNGEON_FINAL_BOSSES and TCF.DUNGEON_FINAL_BOSSES[t.key]
  local boss = list and (#list == 1 and list[1].name or "a wing's last boss")
  -- what it gives, short: a Forever dungeon has a set and no companion
  local r = t and self.RealDungeonRewards and self:RealDungeonRewards(t.key)
  local what = (r and r.set and #r.companions == 0) and "its set" or (r and not r.set and #r.companions > 0) and "its companion"
    or "its set and companion"
  local tries = {}
  if boss and #new > 0 then
    tries = { string.format("Defeat %s for %s.", boss, new[1]), string.format("Defeat %s for %s.", boss, what) }
  elseif #new > 0 then
    tries = { string.format("Finish it for %s.", new[1]), string.format("Finish it for %s.", what) }
  end
  if list and #list > 1 then tries[#tries + 1] = "A wing's last boss finishes the run."
  elseif boss then tries[#tries + 1] = string.format("Last boss: %s. %d TapCoins a boss.", boss, coins); tries[#tries + 1] = string.format("Last boss: %s.", boss) end
  tries[#tries + 1] = string.format("%d TapCoins a boss.", coins)
  local l2
  for _, s in ipairs(tries) do if #s <= 52 then l2 = s; break end end
  l2 = l2 or tries[#tries]
  local l3
  local run = self.db.dungeonRun
  if run and run.id == here.id and not run.leftAt then
    if run.rewarded then l2 = "Finished. Well done." end
    l3 = string.format("Bosses this run: %d.", run.bosses or 0)
  end
  -- (1.9.1) the Raider's Hoards this raid has left for you this week
  local h = raid and self.RaidHoardsHere and self:RaidHoardsHere(here)
  if h then
    local total = #h.left + #h.got
    local s = string.format("Raider's Hoards this week: %d/%d.", #h.got, total)
    if l3 and #l3 + 1 + #s > 52 then s = string.format("Hoards this week: %d/%d.", #h.got, total) end
    l3 = (l3 and (l3 .. " ") or "") .. s
  end
  local _, nRewards = self:DungeonBannerLines()
  if (nRewards or 0) > 0 then
    l3 = (l3 and (l3 .. " ") or "") .. "|cff99ccffReal boss rewards: hover.|r"
  end
  return { l1, l2, l3 }
end

local function leftColumn(win)
  -- the character column: the profile cat's stage sits in it (UI.lua)
  local ok, col = pcall(function() return win.preview.frame:GetParent():GetParent() end)
  if ok and type(col) == "table" and col.GetWidth then return col end
end

TCF.DUNGEON_BANNER_H = 48   -- three short lines; the stats above end about 55 px over the column's bottom

local function createBanner(win)
  local U = TCF.UI
  -- a child of the character column: it shows and hides with it, and never reaches the tabs,
  -- the page or the What's new strip (which sits outside the window)
  local col = leftColumn(win)
  local f = CreateFrame("Frame", "TapCatForeverDungeonBanner", col or win, U.BT)
  if f.SetBackdrop then
    f:SetBackdrop(U.BACKDROP_PANEL)
    f:SetBackdropColor(0.10, 0.08, 0.02, 0.92)
    f:SetBackdropBorderColor(1, 0.82, 0.2, 1)
  end
  if col then
    f:SetPoint("BOTTOMLEFT", col, "BOTTOMLEFT", 6, 4); f:SetPoint("BOTTOMRIGHT", col, "BOTTOMRIGHT", -6, 4)
  else
    f:SetPoint("BOTTOMLEFT", win, "BOTTOMLEFT", 22, 24); f:SetSize(304, TCF.DUNGEON_BANNER_H)
  end
  f:SetHeight(TCF.DUNGEON_BANNER_H)
  local base = col or win
  if f.SetFrameLevel and base.GetFrameLevel then pcall(f.SetFrameLevel, f, (base:GetFrameLevel() or 1) + 20) end
  if f.SetClipsChildren then f:SetClipsChildren(true) end
  f.text = U.Text(f, "GameFontHighlightSmall", nil, "LEFT")
  f.text:SetPoint("TOPLEFT", 8, -5); f.text:SetPoint("BOTTOMRIGHT", -8, 5)
  if f.text.SetJustifyV then f.text:SetJustifyV("TOP") end
  if f.text.SetWordWrap then f.text:SetWordWrap(false) end   -- a too-long line ends in "..." instead of wrapping
  if f.text.SetMaxLines then f.text:SetMaxLines(3) end
  f:EnableMouse(true)
  U.Tip(f, function(tt)
    local lines = TCF:DungeonBannerLines()
    if not lines then return end
    tt:AddLine(lines[1], 1, 0.82, 0)
    for i = 2, #lines do tt:AddLine(lines[i], 1, 1, 1, true) end
    if TCF.DUNGEON_CHEST_TEXT then tt:AddLine(TCF.DUNGEON_CHEST_TEXT, 0.7, 0.7, 0.7, true) end
  end)
  local acc = 0
  f:SetScript("OnUpdate", function(_, e)
    acc = acc + e
    if acc < 1 then return end
    acc = 0
    TCF:RefreshDungeonBanner()
  end)
  f:Hide()
  return f
end

-- shows, updates or hides the banner (called when the window opens, on dungeon events and
-- every second while it is up)
function TCF:RefreshDungeonBanner()
  local win = self.window
  if not win then return end
  local short
  if win:IsShown() then short = self:DungeonBannerShort() end
  local f = self.dungeonBanner
  if not short then
    if f then f:Hide() end
    return
  end
  f = f or createBanner(win)
  self.dungeonBanner = f
  local shown = {}
  for i = 1, 3 do if short[i] then shown[#shown + 1] = short[i] end end
  f.text:SetText(table.concat(shown, "\n"))
  f:Show()
end

-- watch the window: a hidden child gets OnShow whenever the window is shown
do
  local create = TCF.CreateWindow
  function TCF:CreateWindow(...)
    local r = create(self, ...)
    local win = self.window
    if win and not win.dungeonWatch then
      win.dungeonWatch = CreateFrame("Frame", nil, win)
      win.dungeonWatch:SetScript("OnShow", function() TCF:RefreshDungeonBanner() end)
      if win.IsShown and win:IsShown() then TCF:RefreshDungeonBanner() end
    end
    return r
  end
end

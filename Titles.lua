-- TapCatForever: the title picker's rules (1.9.1). Every title a cat can show, grouped by where it comes from,
-- with how to earn it, and the one the player chose.
--
-- Earned titles are the account's (db.titles, TCF:EarnTitle in ProfDepth.lua), and so is the choice: db.titleSel,
-- the title every cat shows (nil: each cat shows the level title of its own level, the default). This is how
-- 1.7.0 stored it, and it stays so. A level title can be chosen too once any of the account's cats has reached
-- its level. The window (UI.lua), the compact strip (UI_Window.lua), the class buttons' tooltips and the party
-- message (Party.lua) all read TCF:GetTitle / TCF:ShownTitle, so the choice shows everywhere a title shows.
--
--   TCF:TitleCatalog()        { { key, name, titles = { { title, how, earned, level } } }, ... } in the picker's order
--   TCF:TitleEarned(t)        can t be chosen now?
--   TCF:SetTitle(t)           choose t (nil or "": the level title); returns true, or false and why
--   TCF:ShownTitle(class)     the title class's cat shows (the chosen one, else its level title)
--   TCF.TitleFromWire(s)      a title as the party message carries it (letters and spaces) back to its own spelling
local ADDON, TCF = ...

-- the highest level of any of the account's cats
local function bestLevel(self)
  local n = 1
  for _, cd in pairs(self.db and self.db.classData or {}) do
    local l = type(cd) == "table" and tonumber(cd.level)
    if l and l > n then n = l end
  end
  return n
end

-- the level a level title needs, or nil when t isn't one
function TCF.LevelTitleLevel(t)
  for _, e in ipairs(TCF.TITLES or {}) do if e[2] == t then return e[1] end end
  return nil
end

-- can t be chosen now: an earned title (not a hidden one), or a level title some cat has reached
function TCF:TitleEarned(t)
  if type(t) ~= "string" or t == "" or not self.db then return false end
  local db = self.db
  if type(db.titles) == "table" and db.titles[t] and not (self.TitleHidden and self:TitleHidden(t)) then return true end
  local lv = TCF.LevelTitleLevel(t)
  return lv ~= nil and bestLevel(self) >= lv
end

-- the title class's cat shows: the chosen one while it can be chosen, else the level title of its level
function TCF:ShownTitle(class)
  local db = self.db
  if db and db.titleSel and self:TitleEarned(db.titleSel) then return db.titleSel end
  local cd = self:CD(class)
  return self:GetTitle(cd and cd.level or 1)
end

-- choose the title every cat shows (nil or "": the level title)
function TCF:SetTitle(t)
  local db = self.db
  if not db then return false end
  if t == nil or t == "" then
    db.titleSel = nil
  elseif self:TitleEarned(t) then
    db.titleSel = t
  else
    return false, "That title isn't earned yet."
  end
  self:MarkDirty()
  if self.PartyRefresh then pcall(self.PartyRefresh) end
  if self.RefreshAll then self:RefreshAll() end
  return true
end

-- every title, grouped, in the picker's order. how: how to earn it, in a short sentence.
function TCF:TitleCatalog()
  local groups, seen = {}, {}
  local function group(key, name)
    local g = { key = key, name = name, titles = {} }
    groups[#groups + 1] = g
    return g
  end
  local function add(g, t, how, level)
    if type(t) ~= "string" or t == "" or seen[t] or (TCF.RETIRED_TITLES and TCF.RETIRED_TITLES[t]) then return end
    seen[t] = true
    g.titles[#g.titles + 1] = { title = t, how = how, level = level }
  end
  -- the level titles
  local g = group("level", "Level titles")
  for _, e in ipairs(TCF.TITLES or {}) do add(g, e[2], string.format("Reach level %d with any cat.", e[1]), e[1]) end
  -- the Darkmoon Faire: Professor Paleo's decks, their Gilded titles (or the Eternal one that takes a Gilded
  -- title's place, FaireLevels.lua), all four, the Carnival set, the Collector Level titles
  local F = TCF.FAIRE
  if F and F.DECKS then
    g = group("faire", "Darkmoon Faire")
    for _, d in ipairs(F.DECKS) do add(g, d.title, string.format("Turn in a whole %s deck to Professor Paleo.", d.name)) end
    if F.ALL_DECKS_TITLE then add(g, F.ALL_DECKS_TITLE, "Turn in all four decks.") end
    local titles = self.db and type(self.db.titles) == "table" and self.db.titles or {}
    for _, d in ipairs(F.DECKS) do
      local gilded = (F.GILDED_PREFIX or "Gilded ") .. d.title
      local eternal = F.ETERNAL_PREFIX and (F.ETERNAL_PREFIX .. d.title)
      -- (once the Eternal title is earned the Gilded one is hidden: the Eternal one is listed in its place)
      if not (eternal and titles[eternal]) then
        add(g, gilded, string.format("Fill a Gilded %s deck, two of every card.", d.name))
      end
    end
    if F.ETERNAL_PREFIX then
      for _, d in ipairs(F.DECKS) do
        add(g, F.ETERNAL_PREFIX .. d.title, string.format("Raise your %s deck to Level %d.", d.name, F.LEVEL_MAX or 100))
      end
    end
    if F.CARNIVAL_TITLE then add(g, F.CARNIVAL_TITLE, "Collect every Darkmoon Carnival prize.") end
    for _, t in ipairs(F.COLLECTOR_TITLES or {}) do
      add(g, t.title, string.format("Reach Collector Level %s, your four decks' levels added up.", TCF.Commas(t.at)))
    end
  end
  -- profession sets: owning every piece
  g = group("sets", "Profession sets")
  for _, def in ipairs(TCF.COSMETIC_SETS or {}) do
    if def.title then add(g, def.title, string.format("Own every piece of the %s set.", def.name or def.key or "")) end
  end
  -- crafting guilds: Grand Master
  g = group("guilds", "Crafting guilds")
  local crafts = {}
  for craft in pairs(TCF.GUILDS or {}) do crafts[#crafts + 1] = craft end
  table.sort(crafts)
  local top = TCF.GUILD_RANKS and TCF.GUILD_RANKS[#TCF.GUILD_RANKS]
  for _, craft in ipairs(crafts) do
    local gd = TCF.GUILDS[craft]
    if gd.master then add(g, gd.master, string.format("Reach %s with %s.", top and top.name or "the top rank", gd.name)) end
  end
  -- Riggle's Fishing Contest (Fishing.lua)
  g = group("fishing", "Fishing")
  local fc = TCF.FISH_CONTEST
  for _, r in ipairs(fc and fc.rewards or {}) do
    if r.title then add(g, r.title, string.format("Win %s %d times.", fc.name or "the fishing contest", r.wins or 1)) end
  end
  -- (1.9.2) the Casino's Solitaire (SolitaireBacks.lua): Solitaire levels and the Daily Deal
  g = group("solitaire", "Solitaire")
  for _, t in ipairs(TCF.SOL_TITLES or {}) do add(g, t.title, t.how) end
  -- (1.10.0) chess (ChessPlay.lua): the chess rating against other players
  g = group("chess", "Chess")
  for _, t in ipairs(TCF.CHESS_TITLES or {}) do add(g, t.title, t.how) end
  -- the Cat family (Referrals.lua): confirmed invites
  g = group("family", "Cat family")
  for _, t in ipairs(TCF.REF_TITLES or {}) do add(g, t.title, t.how) end
  -- the Hall of Renown, the Monument and the Commission Seal shop
  g = group("renown", "Hall of Renown")
  for _, m in ipairs(TCF.HALL_MILESTONES or {}) do
    if m.title then add(g, m.title, string.format("Reach %s Renown with one cat.", TCF.Commas(m.goal))) end
  end
  g = group("monument", "Monument")
  for _, m in ipairs(TCF.MONUMENT_TITLES or {}) do add(g, m.title, string.format("Raise your Monument to tier %d.", m.tier)) end
  g = group("commissions", "Weekly Commissions")
  for _, e in ipairs(TCF.COMMISSION_SHOP or {}) do
    if e.kind == "title" then add(g, e.title, string.format("Buy it for %d Commission Seals in the Seal shop.", e.seals or 0)) end
  end
  -- anything else the account has earned (a title from an older version, or one added without a place here)
  g = group("other", "Other titles")
  local extra = {}
  for t in pairs(self.db and type(self.db.titles) == "table" and self.db.titles or {}) do
    if not seen[t] and not (self.TitleHidden and self:TitleHidden(t)) then extra[#extra + 1] = t end
  end
  table.sort(extra)
  for _, t in ipairs(extra) do add(g, t, "Earned.") end
  -- what this account has, and groups with nothing in them left out
  local out = {}
  for _, gr in ipairs(groups) do
    for _, e in ipairs(gr.titles) do e.earned = self:TitleEarned(e.title) end
    if #gr.titles > 0 then out[#out + 1] = gr end
  end
  return out
end

-- (Party.lua) the party message carries a title as letters, digits and spaces: "the Fortune-Teller" comes as
-- "the Fortune Teller". Back to its own spelling when it is one of ours, else as it came.
-- (the spellings are read once: party messages come often)
local wire
local function norm(x) return (x:gsub("[^%w]+", ""):lower()) end
function TCF.TitleFromWire(s)
  if type(s) ~= "string" then return s end
  local want = norm(s)
  if want == "" then return s end
  if not wire then
    local ok, cat = pcall(TCF.TitleCatalog, TCF)
    if not (ok and type(cat) == "table") then return s end
    wire = {}
    for _, gr in ipairs(cat) do
      if gr.key ~= "other" then for _, e in ipairs(gr.titles) do wire[norm(e.title)] = e.title end end
    end
  end
  return wire[want] or s
end

---------------------------------------------------------------- test boosts (TestTools.lua, test mode only)
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  -- every title in the picker is earned (the level titles still need a cat at their level)
  R("Titles", "titlesall", "Every title", function(self)
    self.db.titles = type(self.db.titles) == "table" and self.db.titles or {}
    for _, gr in ipairs(self:TitleCatalog()) do
      if gr.key ~= "level" then for _, e in ipairs(gr.titles) do self.db.titles[e.title] = true end end
    end
  end)
  -- back to the level title
  R("Titles", "titlelevel", "Level title again", function(self)
    if not self.db.titleSel then return false end
    self.db.titleSel = nil
  end)
end

-- TapCatForever: Solitaire's collection (1.9.2). The card backs, table felts and card fronts the Casino's Solitaire
-- table can use, and how each one is earned. Solitaire.lua unlocks them (TCF:SolCheckUnlocks) and reads the
-- counters they name (TCF:SolCount); UI_Solitaire.lua draws them in the Collection panel.
--
-- A back is the top 128 x 180 of a 128 x 256 picture, like the Casino's card_back.tga (Lucky Paw is that very
-- picture, which the Darkmoon Faire's cards use too, so it is never repainted). The others are drawn by
-- tools/make_solitaire_art.py into Art\casino\backs\<key>.tga.
--   start = true           yours from the start
--   level = n              Solitaire level n
--   stat = name, n = goal  TCF:SolCount(name) reaches n ("games" in the text means Classic or Hard games)
--   all = true             every other back
--   anim = { ... }         (a showpiece) a second layer that slowly drifts or glows over the back
local ADDON, TCF = ...

local BACK_PATH = TCF.ART_PATH .. "casino\\backs\\"
TCF.SOL_BACK_PATH = BACK_PATH

TCF.SOL_BACKS = {
  { key = "luckypaw", name = "Lucky Paw", start = true, art = TCF.ART_PATH .. "casino\\card_back" },
  { key = "baize", name = "Green Baize", start = true },
  -- Solitaire levels
  { key = "yarn", name = "Yarn Ball", level = 2 },
  { key = "fishbone", name = "Fishbone", level = 4 },
  { key = "catnip", name = "Catnip", level = 6 },
  { key = "sleepy", name = "Sleepy Cat", level = 8 },
  { key = "tabby", name = "Tabby Stripes", level = 10 },
  { key = "calico", name = "Calico", level = 14 },
  { key = "tuxedo", name = "Tuxedo", level = 18 },
  { key = "tent", name = "Darkmoon Tent", level = 20 },
  { key = "siamese", name = "Siamese", level = 22 },
  { key = "burglar", name = "Cat Burglar", level = 26 },
  { key = "moonlit", name = "Moonlit Whiskers", level = 30 },
  { key = "box", name = "Cardboard Box", level = 35 },
  { key = "golden", name = "Golden Tabby", level = 40, anim = { kind = "shine" } },
  { key = "cosmic", name = "Cosmic Cat", level = 50, anim = { kind = "drift" } },
  -- goals
  { key = "firstwin", name = "First Win", stat = "wins", n = 1, how = "Win a game of Solitaire, any mode." },
  { key = "laser", name = "Laser Dot", stat = "noUndo", n = 1, how = "Win a game of Classic or Hard without Undo." },
  { key = "quick", name = "Quick Paws", stat = "under180", n = 1, how = "Win a game of Classic or Hard in under 3 minutes." },
  { key = "lightning", name = "Lightning Paws", stat = "under90", n = 1, how = "Win a game of Classic or Hard in under 90 seconds." },
  { key = "ninelives", name = "Nine Lives", stat = "bestRun", n = 9, how = "Win 9 games of Classic or Hard in a row.", have = "Your best run so far: %s" },
  { key = "threecard", name = "Three Card Tabby", stat = "hardWins", n = 1, how = "Win a game of Hard (Draw 3)." },
  { key = "hallofpaws", name = "Hall of Paws", stat = "gameWins", n = 250, how = "Win 250 games of Classic or Hard.", have = "Wins so far: %s" },
  { key = "regular", name = "Daily Regular", stat = "dailyBestStreak", n = 7, how = "Win the Daily Deal 7 days in a row.", have = "Your best streak so far: %s days" },
  { key = "bloodfang", name = "Bloodfang Tiger", stat = "expertWins", n = 1, how = "Win a Sunday Daily Deal (Expert, Draw 3)." },
  { key = "lion", name = "Stormwind Lion", stat = "classicWins", n = 100, how = "Win 100 games of Classic.", have = "Classic wins so far: %s" },
  { key = "wolf", name = "Orgrimmar Wolf", stat = "hardWins", n = 50, how = "Win 50 games of Hard.", have = "Hard wins so far: %s" },
  { key = "bootybay", name = "Booty Bay Bank", stat = "bestDay", n = 5, how = "Win 5 games of Classic or Hard in one day.", have = "Your best day so far: %s wins" },
  { key = "mrgl", name = "Mrglglgl", stat = "fewPasses", n = 1, how = "Win a game of Hard going through the stock no more than 3 times." },
  { key = "hearth", name = "Hearthstone", stat = "dailyDays", n = 50, how = "Play the Daily Deal on 50 different days.", have = "Days so far: %s" },
  { key = "gears", name = "Gnomish Gears", stat = "finishes", n = 100, how = "Use Finish 100 times.", have = "Finishes so far: %s" },
  { key = "elune", name = "Light of Elune", stat = "night", n = 1, how = "Win a game between midnight and 4 in the morning, realm time.", anim = { kind = "glow" } },
  { key = "molten", name = "Molten Core", stat = "dailyWins", n = 30, how = "Win the Daily Deal 30 times.", have = "Daily Deals won so far: %s" },
  { key = "onyxia", name = "Onyxia's Scale", stat = "trickyWins", n = 3, how = "Win 3 Tricky Daily Deals (Fridays and Saturdays).", have = "Tricky Daily Deals won so far: %s" },
  { key = "frostwyrm", name = "Frostwyrm", stat = "dailyWins", n = 100, how = "Win the Daily Deal 100 times.", have = "Daily Deals won so far: %s" },
  { key = "thunderfury", name = "Thunderfury", stat = "hardBestRun", n = 5, how = "Win 5 games of Hard in a row.", have = "Your best Hard run so far: %s" },
  { key = "ashbringer", name = "Ashbringer", stat = "gameWins", n = 1000, how = "Win 1,000 games of Classic or Hard.", have = "Wins so far: %s" },
  { key = "scarab", name = "Scarab Lord", stat = "fullWeeks", n = 1, how = "Win all 7 Daily Deals of one week, Monday to Sunday.", have = "Your best week so far: %s of 7" },
  { key = "emerald", name = "Emerald Dream", all = true, how = "Collect every other card back.", anim = { kind = "glow" } },
}

-- Table felts: a grey cloth (sol_cloth) tinted over the table's felt
TCF.SOL_FELTS = {
  { key = "green", name = "Casino Green", start = true, tint = { 0.18, 0.55, 0.36 } },
  { key = "midnight", name = "Midnight Blue", level = 5, tint = { 0.16, 0.24, 0.52 } },
  { key = "darkmoon", name = "Darkmoon Purple", level = 15, tint = { 0.36, 0.18, 0.50 } },
  { key = "orgrimmar", name = "Orgrimmar Red", level = 25, tint = { 0.56, 0.14, 0.14 } },
  { key = "moonglade", name = "Moonglade Teal", level = 32, tint = { 0.10, 0.46, 0.48 } },
  { key = "winterspring", name = "Winterspring Frost", level = 45, tint = { 0.52, 0.66, 0.78 } },
  { key = "goldrush", name = "Gold Rush", stat = "dailyWins", n = 50, how = "Win the Daily Deal 50 times.", have = "Daily Deals won so far: %s", tint = { 0.66, 0.50, 0.14 } },
  { key = "emerald", name = "Emerald", stat = "achievements", n = 10, how = "Earn every Solitaire achievement.", have = "Achievements so far: %s of 10", tint = { 0.06, 0.48, 0.24 } },
}

-- Card fronts: free, as reading the cards should never be locked away
TCF.SOL_FRONTS = {
  { key = "classic", name = "Classic", desc = "The Casino's cards." },
  { key = "big", name = "Big Print", desc = "Bigger ranks, easier to read." },
  { key = "four", name = "Four Colour", desc = "Spades black, hearts red, clubs green, diamonds blue." },
}

local function index(list)
  local by = {}
  for i, e in ipairs(list) do e.index = i; by[e.key] = e end
  return by
end
TCF.SOL_BACK_BY_KEY = index(TCF.SOL_BACKS)
TCF.SOL_FELT_BY_KEY = index(TCF.SOL_FELTS)
TCF.SOL_FRONT_BY_KEY = index(TCF.SOL_FRONTS)

for _, b in ipairs(TCF.SOL_BACKS) do
  b.art = b.art or (BACK_PATH .. b.key)
  if b.start then b.how = "Yours from the start."
  elseif b.level then b.how = string.format("Reach Solitaire level %d.", b.level) end
end
for _, f in ipairs(TCF.SOL_FELTS) do
  if f.start then f.how = "Yours from the start."
  elseif f.level then f.how = string.format("Reach Solitaire level %d.", f.level) end
end

-- the texture path of a back by key (an unknown key is Lucky Paw)
function TCF.SolBackArt(key)
  local b = TCF.SOL_BACK_BY_KEY[key or ""] or TCF.SOL_BACKS[1]
  return b.art
end

-- (Solitaire's titles: the title picker lists them under Solitaire, Titles.lua)
TCF.SOL_TITLES = {
  { title = "Card Shark", level = 10 },
  { title = "Deck Whisperer", level = 25 },
  { title = "Solitaire Grandmaster", level = 50 },
  { title = "Daily Dealer", stat = "dailyWins", n = 100, how = "Win the Daily Deal 100 times." },
}
for _, t in ipairs(TCF.SOL_TITLES) do
  if t.level then t.how = string.format("Reach Solitaire level %d.", t.level) end
end

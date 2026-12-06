-- TapCatForever: Rush Hour at the Lion's Pride (1.8.0), the Cooking mini-game: its numbers and its
-- people. Kitchen.lua holds the rules, UI_Kitchen.lua and UI_KitchenHub.lua the drawing.
-- Nothing here touches saved data.
local ADDON, TCF = ...

local K = TCF.KITCHEN or {}
TCF.KITCHEN = K
K.KEY = "kitchen"

---------------------------------------------------------------- the shift
K.SHIFT_SECS = 75
K.QUEST_SECS = 60        -- a shift counts for the daily Trade Quest after a minute (or its full time)
K.TICKETS = 4             -- tickets on the rail at once
K.PASS = 2                -- plates waiting on the pass
K.SHELF = 10              -- larder shelf slots
K.DISHES = { 12, 16, 20 } -- reference dishes a shift for 1, 2 or 3 pots (SV, the arrival pace)
K.COOK_BASE, K.COOK_PER = 2.2, 0.4      -- the ring fills in 2.2 s + 0.4 s an ingredient
K.GLOW, K.GLOW_PER = 1.2, 0.1           -- the golden glow, +0.1 s a Thick-Bottomed Pot level
K.PERFECT, K.PERFECT_PER = 0.36, 0.05   -- the Perfect zone in the middle of the glow, 5% wider a level
K.SMOKE = 0.8                           -- a burnt pot smokes this long before it is empty again
K.FIRE_FROM_BURN = 0.35                 -- a burnt dish starts a fire this often
K.FIRE_EVERY = 30                       -- one kitchen fire about every 30 s (rank 2 up)
K.FIRE_SCORCH = 6                       -- a fire left burning this long spoils the pot
K.PATIENCE, K.PATIENCE_TIER = 25, 1.2   -- seconds of patience, minus 1.2 s a dish tier
K.TWO_PATIENCE = 1.8                    -- two-dish tickets wait this much longer
K.VIP_CHANCE, K.VIP_PER = 0.10, 0.02
K.GRILL_SHARE, K.TWO_SHARE = 0.25, 0.15
K.GRILL_SWEEP, K.GRILL_LO, K.GRILL_HI = 1.6, 0.55, 0.80   -- the flip marker and its gold window
K.REG_SHARE, K.REG_PER, K.REG_FAV = 0.10, 0.05, 0.6
K.DECOYS = 2

-- score: 10 a dish, +TIER_PTS a dish tier above 1, x1.5 Perfect, x2 VIP, x(0.6 + 0.4 x patience left),
-- +2% a combo step (10 at most). The tier term pays for the harder, less patient orders that every new
-- recipe brings, so learning recipes makes a medal easier, never harder.
K.DISH_PTS, K.PERFECT_PTS, K.VIP_PTS = 10, 1.5, 2
K.TIER_PTS = 0.2
function K.TierPts(tier) return 1 + K.TIER_PTS * (math.max(1, tonumber(tier) or 1) - 1) end
K.COMBO_PTS, K.COMBO_PTS_CAP = 0.02, 10
K.FIRE_PTS = 2
-- par: what a Gold medal needs, by kitchen rank
K.PAR_BASE, K.PAR_RANK = 140, 0.06
K.MEDALS = {   -- best first (the kit's grade rows: min is score / par)
  { key = "gold",   name = "Gold",   min = 1.00, pts = 3, secs = 0, color = { 1, 0.82, 0.25 } },
  { key = "silver", name = "Silver", min = 0.75, pts = 2, secs = 0, color = { 0.82, 0.88, 0.96 } },
  { key = "bronze", name = "Bronze", min = 0.50, pts = 1, secs = 0, color = { 0.92, 0.6, 0.32 } },
  { key = "none",   name = "No medal", min = 0, pts = 0, secs = 0, color = { 0.6, 0.6, 0.6 } },
}

---------------------------------------------------------------- pay (seconds of the cat's own steady income)
K.TIP_CAP = 300            -- a Fresh shift at par or better (330 at 10 Toques, 360 at 40)
K.PRACTICE_SHARE = 0.10
K.DAY_CAP = 1500           -- every kitchen tip a realm day per cat, crew tips included
K.CREW_TIP, K.CREW_TIP_DAY = 15, 180
K.FRESH_MAX, K.FRESH_EVERY = 3, 8 * 3600
K.SKILL_PRACTICE = 5       -- practice shifts a day that still teach Cooking
K.SPECIAL_DAY, K.SPECIAL_ODDS = 3, 15
K.SPECIAL_KINDS = { dmg = true, hp = true, xp = true, all = true }   -- never an economy dish
K.MEDAL_DAY = 15           -- medal points a realm day per cat
K.COINS_GOLD = 5           -- the first Gold medal of the realm day on the account
K.GARDEN_SECS, K.GARDEN_DAY = 120, 3
K.REP_GOLD = 50

---------------------------------------------------------------- kitchen ranks
-- (short: what the rank ladder has room for, when opens is too long; the tooltip shows opens)
K.RANKS = {
  { name = "Dishwasher",     pts = 0 },
  { name = "Pot Scrubber",   pts = 3,   opens = "the Copper Tip Jar, the Combo Bell and the Fire Blanket", short = "the Tip Jar, Combo Bell, Fire Blanket" },
  { name = "Prep Cook",      pts = 9,   opens = "the Second Burner and Signature Dishes", short = "a Second Burner, Signature Dishes" },
  { name = "Line Cook",      pts = 18,  opens = "the Night Crew, the Walk-in Cellar and the Specials Chalkboard", short = "the Night Crew, Cellar, Chalkboard" },
  { name = "Grill Cook",     pts = 30,  opens = "the Grill Station", coins = 50 },
  { name = "Saucier",        pts = 48,  opens = "Regulars' Corner and Hang Up the Apron", short = "Regulars' Corner, Hang Up the Apron", cos = "kitchen_apron" },
  { name = "Sous-Chef",      pts = 72,  opens = "Two-Dish Tickets" },
  { name = "Chef",           pts = 105, opens = "a third pot and the Gilded Menu" },
  { name = "Kitchen Master", pts = 150, opens = "Dragonbreath Hour" },
  { name = "Head Chef",      pts = 210, opens = "the title Master Chef", coins = 200, cos = "kitchen_skillet", title = "Master Chef" },
}

---------------------------------------------------------------- upgrades (bought with Kitchen Stars)
-- cost = base x growth ^ level; rank: the kitchen rank that sells it; max levels
K.UPGRADES = {
  { key = "knives", name = "Sharp Knives", icon = "INV_Weapon_ShortBlade_05", rank = 1, max = 50, base = 25, growth = 1.6,
    text = "x1.12 Kitchen Stars a level, compounding." },
  { key = "benches", name = "Comfy Benches", icon = "INV_Misc_Wood_01", rank = 1, max = 8, base = 60, growth = 1.9,
    text = "Customers wait 8% longer a level before they lose patience. A good shift gets easier, but the tip cap stays the same." },
  { key = "pot", name = "Thick-Bottomed Pot", icon = "INV_Misc_Food_15", rank = 1, max = 6, base = 150, growth = 2,
    text = "The golden glow lasts 0.1 s longer a level, and the Perfect zone in its middle is 5% wider." },
  { key = "larder", name = "Labelled Larder", icon = "INV_Box_01", rank = 1, max = 3, base = 500, growth = 10, mechanic = true,
    text = "Level 1: decoy ingredients turn red when you point at them. Level 2: one decoy leaves the shelf. Level 3: both decoys are gone and the shelf sorts itself by ticket." },
  { key = "tipjar", name = "Copper Tip Jar", icon = "INV_Misc_Coin_02", rank = 2, max = 25, base = 400, growth = 2.2,
    text = "x1.25 Kitchen Stars a level, compounding. Stars only: it never changes Trade Gold tips." },
  { key = "bell", name = "Combo Bell", icon = "INV_Misc_Bell_01", rank = 2, max = 8, base = 1000, growth = 2.5,
    text = "+2 to the combo cap a level (10 up to 26). Each combo step is +3% Kitchen Stars." },
  { key = "blanket", name = "Fire Blanket", icon = "Spell_Fire_Fire", rank = 2, max = 3, base = 800, growth = 3, mechanic = true,
    text = "A kitchen fire takes 5 clicks to put out: 4 at level 1, 3 at level 2. At level 3 a fire you put out leaves a Flambe plate, and the next dish you serve is worth x3 Kitchen Stars." },
  { key = "burner", name = "Second Burner", icon = "INV_Misc_Food_59", rank = 3, max = 2, base = 2000, growth = 1000, mechanic = true,
    rankAt = { 3, 8 },
    text = "Level 1 adds a second pot (needs rank 3). Level 2 adds a third pot (needs rank 8, Chef)." },
  { key = "crew", name = "Night Crew", icon = "INV_Misc_Food_11", rank = 4, max = 10, base = 2000, growth = 3, idle = true,
    text = "A crew works shifts while you're away: one every 30 min at level 1, faster each level (about 5 min at level 10). Each pays a share of a plain shift's Kitchen Stars, never more than your best shifts." },
  { key = "cellar", name = "Walk-in Cellar", icon = "INV_Box_02", rank = 4, max = 10, base = 1500, growth = 2.4,
    text = "The Night Crew keeps working for 4 hours while you're away, +2 hours a level (24 hours at level 10)." },
  { key = "chalk", name = "Specials Chalkboard", icon = "INV_Misc_Note_02", rank = 4, max = 10, base = 3000, growth = 2.3,
    text = "VIP tickets come 10% of the time, +2% a level, and pay x(2 + 0.1 a level) Kitchen Stars. VIPs only wait half as long." },
  { key = "grill", name = "Grill Station", icon = "INV_Misc_Food_14", rank = 5, max = 5, base = 50000, growth = 4, mechanic = true,
    text = "Level 1 opens the grill: a quarter of tickets want their dish grilled, worth x3 Kitchen Stars. Each further level adds +0.5." },
  { key = "corner", name = "Regulars' Corner", icon = "INV_Drink_04", rank = 6, max = 5, base = 20000, growth = 2,
    text = "Regulars come for 10% of tickets, +5% a level, and their favourite dish pays x(1 + 0.03 a level) Kitchen Stars. From level 3 a favourite served Perfect counts twice in the Regulars book." },
  { key = "twodish", name = "Two-Dish Tickets", icon = "INV_Misc_Food_64", rank = 7, max = 1, base = 500000, growth = 1, mechanic = true,
    text = "Some tickets ask for two dishes at once. Each dish on them is worth x2.5 Kitchen Stars, and the ticket scores double." },
  { key = "gilded", name = "Gilded Menu", icon = "INV_Misc_Book_08", rank = 8, max = 999, base = 1e8, growth = 4,
    text = "+2% Kitchen Stars a level. Each level costs 4 times the last." },
}
K.UPGRADE_BY_KEY = {}
for i, u in ipairs(K.UPGRADES) do u.index = i; K.UPGRADE_BY_KEY[u.key] = u end
K.SIG_MAX, K.SIG_BASE, K.SIG_GROWTH, K.SIG_RANK = 20, 5000, 2.5, 3

-- the crew: interval 30 min x 0.82^(L-1), crewQ = 0.30 + 0.03 x (L-1)
K.CREW_EVERY, K.CREW_SPEED, K.CREW_Q, K.CREW_Q_PER = 1800, 0.82, 0.30, 0.03
K.CELLAR_BASE, K.CELLAR_PER = 4 * 3600, 2 * 3600

---------------------------------------------------------------- Hang Up the Apron (Toques)
K.APRON_RANK, K.APRON_RUN, K.APRON_WAIT = 6, 1e6, 20 * 3600
K.TOQUE_DIV, K.TOQUE_K = 1e6, 6
-- (short: the one line the Apron tab has room for; the tooltip shows text)
K.TOQUE_PERKS = {
  { n = 1,   name = "Muscle Memory", short = "Keep the Larder and the Burners", text = "The Labelled Larder and the Second Burner are kept when you hang up the apron." },
  { n = 3,   name = "Loyal Crew",    short = "Crew and Cellar keep half their levels", text = "The Night Crew and the Walk-in Cellar keep half their levels." },
  { n = 6,   name = "Head Start",    short = "Start with 1,000 Stars a Toque", text = "Each run starts with 1,000 Kitchen Stars a Toque (1 million at most)." },
  { n = 10,  name = "Seasoned",      short = "Fresh shifts tip up to 330 seconds", text = "A Fresh shift tips up to 330 seconds of income instead of 300." },
  { n = 15,  name = "Keen Palate",   short = "Specials from 1 in 10 Perfect plates", text = "A Chef's Special comes from 1 in 10 Perfect plates instead of 1 in 15 (still 3 a day)." },
  { n = 25,  name = "The Toque",     short = "A title and the first plaque", text = "The title the Toque, and the first plaque on your Monument." },
  { n = 40,  name = "Silver Service", short = "Fresh shifts tip up to 360 seconds", text = "A Fresh shift tips up to 360 seconds of income." },
  { n = 60,  name = "Gilded Lion",   short = "The second plaque and a gilded lion", text = "The second Monument plaque and a gilded lion statue in your kitchen." },
  { n = 100, name = "Head of House", short = "A title and the third plaque", text = "The title Head Chef of the Lion's Pride, and the third Monument plaque." },
  { n = 150, name = "Grand Gourmet", short = "A title for a full book and Wall", text = "With a full Regulars book and every plate on the Signature Wall: the title Grand Gourmet." },
}
K.PLAQUES = { 25, 60, 100 }
K.PLAQUE_SECS = 1800

---------------------------------------------------------------- the menu
-- menu tiers by recipes known: 5 Lunch Rush, 9 Dinner Rush (tier-4 dishes, +10% par), 13 Feast Service
K.LUNCH, K.DINNER, K.FEAST = 5, 9, 13
K.DINNER_PAR = 1.10
-- the house dishes Innkeeper Farley keeps on the menu for a cook who knows none yet
K.HOUSE = { "d_wolf", "d_smallfish" }
-- shorter names for the ticket's one line of text (the tooltip has the full name)
K.TICKET_NAME = { d_feast = "Pinchy's Feast", d_snapper = "Mud Snapper" }
function K.Tier(r)
  local skill = r and (r[5] or 1) or 1
  return math.max(1, math.min(5, 1 + math.floor(skill / 75)))
end

---------------------------------------------------------------- Dragonbreath Hour (kitchen rank 9)
K.HARD_RANK, K.HARD_PATIENCE, K.HARD_FIRES, K.HARD_PAR, K.HARD_PTS = 9, 0.5, 2, 2, 1.5
-- (par is twice as far but a dish scores only x1.5, so a Dragonbreath Gold takes a clearly better shift:
-- the test bot needs an action about every 0.45 s for it, against about 0.6 s for a normal Gold)

---------------------------------------------------------------- customers and the regulars
-- the cat faces on tickets (Art/kitchen/faces.tga, 16 across, 2 rows): walk-ins 1-6 always, 7-8 from the
-- Lunch Rush; 9-20 are the regulars' own faces (tools/make_kitchen_art.py)
K.FACES, K.FACES_EARLY = 8, 6
-- the 12 regulars of the Lion's Pride: who they are, where they come from, their favourite dish
-- and the gift they give after 10 favourites (hint: a recipe hint, special: a Chef's Special,
-- cos: a cosmetic, once per account)
K.REGULARS = {
  { key = "farley",  name = "Innkeeper Farley",   from = "the Lion's Pride Inn, Goldshire", fav = "d_wolf",     face = 9, gift = "cos",
    line = "Runs the Lion's Pride and lends you the kitchen. Knows good wolf meat when he smells it." },
  { key = "remy",    name = "Remy \"Two Times\"", from = "Goldshire",                        fav = "d_smallfish", face = 10, gift = "hint",
    line = "Says everything twice. Orders the smallfish twice too." },
  { key = "dughan",  name = "Marshal Dughan",     from = "Goldshire",                        fav = "d_snapper",  face = 11, gift = "special",
    line = "Keeps the peace in Goldshire and likes his snapper with a little mud." },
  { key = "salma",   name = "Salma Saldean",      from = "Saldean's Farm, Westfall",         fav = "d_stew",     face = 12, gift = "hint",
    line = "Makes the best Westfall Stew in the kingdom and checks that yours is close." },
  { key = "tharynn", name = "Tharynn Bouden",     from = "Elwynn Forest",                    fav = "d_egg",      face = 13, gift = "hint",
    line = "Sells trade goods by the road and swears by an egg baked with Peacebloom." },
  { key = "kelsey",  name = "Kelsey Yance",       from = "Booty Bay",                        fav = "d_raptor",   face = 14, gift = "special",
    line = "Booty Bay's cook. Sends her own raptors back if they come out cold." },
  { key = "heming",  name = "Old Man Heming",     from = "Booty Bay",                        fav = "d_cod",      face = 15, gift = "hint",
    line = "Fishes the docks of Booty Bay and tells you about the one that got away." },
  { key = "dirge",   name = "Dirge Quikcleave",   from = "Gadgetzan, Tanaris",               fav = "d_chili",    face = 16, gift = "hint",
    line = "Cooks for all of Gadgetzan and likes his chili hot enough to melt goggles." },
  { key = "nat",     name = "Nat Pagle",          from = "Dustwallow Marsh",                 fav = "d_soup",     face = 17, gift = "special",
    line = "The finest angler there is. Has opinions about how long a Nightfin should simmer." },
  { key = "daryl",   name = "Daryl Riknussun",    from = "Ironforge",                        fav = "d_omelet",   face = 18, gift = "hint",
    line = "Teaches cooking in Ironforge and judges an omelet by its size." },
  { key = "gubber",  name = "Gubber Blump",       from = "Auberdine, Darkshore",             fav = "d_salmon",   face = 19, gift = "special",
    line = "Fishes the coast of Darkshore and never says no to Smoked Sagefish." },
  { key = "kah",     name = "Kah Mistrunner",     from = "Thunder Bluff",                    fav = "d_mightfish", face = 20, gift = "hint",
    line = "A fishing master from Thunder Bluff who came a long way for a Mightfish Steak." },
}
K.REGULAR_BY_KEY = {}
for i, r in ipairs(K.REGULARS) do r.index = i; K.REGULAR_BY_KEY[r.key] = r end
K.REG_GOAL = 10
-- what every other customer is called on their ticket (a cat from somewhere in Azeroth)
K.WALKINS = { "a hungry miner", "a Stormwind guard", "a Westfall farmhand", "a tired traveller", "a gnome tinker",
  "a night elf sentinel", "a dwarf mountaineer", "a Redridge fisher", "a Darkshire watchman", "a Lakeshire mason" }

---------------------------------------------------------------- the kitchen's look (lifetime Kitchen Stars, never reset)
K.DECOR = {
  { key = "floor",      life = 1e3,  name = "Checkered Floor",       text = "A black and white checkered floor." },
  { key = "pans",       life = 1e5,  name = "Copper Pan Wall",       text = "A wall of shining copper pans." },
  { key = "lanterns",   life = 1e7,  name = "String Lanterns",       text = "Little lanterns strung over the stoves." },
  { key = "ladle",      life = 1e9,  name = "Golden Ladle",          text = "The Golden Ladle, a cosmetic for your cat, once for the account.", cos = "kitchen_ladle" },
  { key = "chandelier", life = 1e11, name = "Stormwind Chandelier",  text = "A great iron chandelier in the colours of Stormwind." },
  { key = "lion",       life = 1e13, toques = 60, name = "Gilded Lion Statue", text = "A gilded lion by the door of the Lion's Pride." },
}

---------------------------------------------------------------- cosmetics (account-wide flags, db.kitchen.cos)
K.COSMETICS = {
  kitchen_apron   = { name = "Lion's Pride Apron", how = "Reach kitchen rank 6 (Saucier) in Rush Hour at the Lion's Pride. Once for the account." },
  kitchen_skillet = { name = "Flaming Skillet",    how = "Reach kitchen rank 10 (Head Chef) in Rush Hour at the Lion's Pride. Once for the account." },
  kitchen_ladle   = { name = "Golden Ladle",       how = "Earn 1 billion Kitchen Stars in Rush Hour at the Lion's Pride. Once for the account." },
  kitchen_spice   = { name = "Pinch of Spice",     how = "Serve Innkeeper Farley his favourite dish 10 times in Rush Hour at the Lion's Pride. Once for the account." },
}


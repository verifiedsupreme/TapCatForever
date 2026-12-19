-- TapCatForever: the Darkmoon Faire's data (1.8.0). Sayge's Darkmoon Deck: 32 real Classic Darkmoon
-- cards in 4 decks, the odds and pity (Sayge's Promise), the Faire Prize table, the fortnightly featured
-- prizes, Lhara's prices and the card backs. The rules that use them are in Faire.lua.
local ADDON, TCF = ...

local F = {}
TCF.FAIRE = F

---------------------------------------------------------------- tickets, tokens, draws
F.TICKETS_PER_DRAW = 10     -- one draw from Sayge's deck
F.SPREAD = 5                -- a Spread of Five is exactly five single draws
F.DEAL_MAX = 100            -- "Deal everything" deals at most 100 cards a click
F.TOKENS_PER_DRAW = 1       -- every draw also gives a Faire Token
F.JAR_CAP = 30              -- idle and per-cat ticket sources share this many tickets a day (the Ticket Jar)
F.JAR_OVERFLOW_COINS = 20   -- what a Jar source pays instead once the Jar is full for the day (1.9.0, was 10)
F.HISTORY = 100             -- the last results kept in History

---------------------------------------------------------------- odds and pity (Sayge's Promise)
-- Base chance of each rarity (1 Common .. 5 Legendary); the roll reads TCF:FaireOdds, which starts from these.
F.BASE = { 0.55, 0.30, 0.115, 0.03, 0.005 }
F.LEG_SOFT = 70             -- from the 70th draw since the last Legendary its chance rises...
F.LEG_STEP = 0.05           -- ...5 points a draw (70: 5.5%, 75: 30.5%, 85: 80.5%)
F.LEG_HARD = 89             -- ...so the 89th is certain
F.EPIC_HARD = 30            -- Epic or better by the 30th draw since the last one
F.RARE_EVERY = 10           -- Rare or better on every 10th draw without one (Rare to Epic at the base 11.5 : 3)
F.FEATURED_CHANCE = 0.5     -- a Legendary is the featured prize half the time, and surely after a miss
-- Long-run rates with pity (a 3 million draw simulation, checked by tools/tests/test_faire.py)
F.LONGRUN = { 51.7, 28.2, 13.6, 4.8, 1.61 }
F.LONGRUN_LEG_EVERY = 62    -- one Legendary per 62 draws on average
F.LONGRUN_EPIC_EVERY = 16   -- Epic or better once per 16 draws on average

---------------------------------------------------------------- the decks and cards
-- key, name, emblem (the deck's real Darkmoon Card icon, already in GearData.lua), frame colour,
-- Paleo's title, the deck's Darkmoon Card cosmetic (given to every cat on the first turn-in) and its look,
-- the Tarot Halo (a full Gilded deck) and the Gilded title.
F.DECKS = {
  { key = "beasts", name = "Beasts", emblem = "inv_misc_ticket_tarot_bluedragon_01", color = { 0.30, 0.58, 1.00 },
    card = "Darkmoon Card: Blue Dragon", cosmetic = "faire_card_bluedragon", look = "tiny blue whelps flutter up when you pet your cat",
    title = "Keeper of Beasts", halo = "faire_halo_beasts" },
  { key = "elementals", name = "Elementals", emblem = "inv_misc_ticket_tarot_maelstrom_01", color = { 0.25, 0.85, 0.75 },
    card = "Darkmoon Card: Maelstrom", cosmetic = "faire_card_maelstrom", look = "storm clouds and lightning turn round your cat",
    title = "Stormcaller", halo = "faire_halo_elementals" },
  { key = "portals", name = "Portals", emblem = "inv_misc_ticket_tarot_twistingnether_01", color = { 0.72, 0.38, 1.00 },
    card = "Darkmoon Card: Twisting Nether", cosmetic = "faire_card_nether", look = "a purple swirl of the Twisting Nether turns behind your cat",
    title = "Walker of the Nether", halo = "faire_halo_portals" },
  { key = "warlords", name = "Warlords", emblem = "inv_misc_ticket_tarot_heroism_01", color = { 1.00, 0.72, 0.22 },
    card = "Darkmoon Card: Heroism", cosmetic = "faire_card_heroism", look = "a golden burst of Heroism flies from the paw on every tap",
    title = "Warlord of the Faire", halo = "faire_halo_warlords" },
}
F.ALL_DECKS_TITLE = "the Fortune-Teller"
F.GILDED_PREFIX = "Gilded "          -- the Gilded title variant: "Gilded Keeper of Beasts"
F.DECK_BY_KEY = {}
for i, d in ipairs(F.DECKS) do d.index = i; F.DECK_BY_KEY[d.key] = d end

-- Two to Four are Uncommon, Five to Seven Rare, the Eight Epic and the Ace Legendary
F.RANKS = {
  { key = "2", name = "Two", rarity = 2 }, { key = "3", name = "Three", rarity = 2 }, { key = "4", name = "Four", rarity = 2 },
  { key = "5", name = "Five", rarity = 3 }, { key = "6", name = "Six", rarity = 3 }, { key = "7", name = "Seven", rarity = 3 },
  { key = "8", name = "Eight", rarity = 4 }, { key = "a", name = "Ace", rarity = 5 },
}
F.CARDS, F.CARD_BY_ID, F.CARDS_BY_RARITY = {}, {}, { {}, {}, {}, {}, {} }
for _, d in ipairs(F.DECKS) do
  d.cards = {}
  for ri, rk in ipairs(F.RANKS) do
    local c = { id = d.key .. "_" .. rk.key, deck = d.key, rank = ri, numeral = rk.key == "a" and "A" or rk.key,
      name = rk.name .. " of " .. d.name, rarity = rk.rarity, icon = d.emblem }
    F.CARDS[#F.CARDS + 1] = c
    F.CARD_BY_ID[c.id] = c
    d.cards[#d.cards + 1] = c
    local list = F.CARDS_BY_RARITY[c.rarity]
    list[#list + 1] = c
  end
end
F.CARD_UNOWNED_WEIGHT = 2   -- a card you don't have yet is twice as likely
F.FIRST_COPY_COINS = { [2] = 150, [3] = 400 }   -- the first copy of an Uncommon or Rare card also pays TapCoins (1.9.1, was 25 and 75)

---------------------------------------------------------------- what each rarity holds
-- Common: a Faire Prize (weights out of 100)
F.COMMON = {
  { kind = "coins",   weight = 35 },  -- 60 to 120 TapCoins
  { kind = "gear",    weight = 25 },  -- a gear piece for the receiving cat's level, preferring one it doesn't have
  { kind = "fortune", weight = 15 },  -- Sayge's Dark Fortune for that cat
  { kind = "gold",    weight = 15 },  -- 15 minutes of that cat's Trade Gold income
  { kind = "tickets", weight = 10 },  -- 10 Prize Tickets, a whole draw's worth (a free next draw)
}
-- (1.9.1) a TapCoin prize pays at least about what a draw's 10 tickets are worth (a full Jar pays 20 TapCoins
-- for 3 tickets, so 10 tickets are about 67); was 20 to 50, and 3 tickets back
F.COIN_PRIZE = { 60, 120 }
F.GEAR_RARE_CHANCE = 0.20   -- the gear prize is Rare (blue) 20% of the time, else Uncommon (green)
F.GOLD_SECONDS = 900        -- the Trade Gold prize: 15 minutes of income
F.TICKETS_BACK = 10
-- Sayge's Dark Fortunes: 2 hours each for the receiving cat, banked up to 8 hours of each kind. A banked
-- Fortune never runs out; the player starts it when they like (TCF:FaireUseFortune) and it runs 2 hours.
F.FORTUNE_SECONDS = 7200
F.FORTUNE_BANK = 28800
F.FORTUNE_BONUS = 0.10
F.FORTUNES = {
  { key = "dmg",   name = "Sayge's Dark Fortune of Damage",  effect = "+10% damage",       icon = "INV_Misc_Orb_02" },
  { key = "hp",    name = "Sayge's Dark Fortune of Stamina", effect = "+10% Health",       icon = "INV_Misc_Orb_02" },
  { key = "speed", name = "Sayge's Dark Fortune of Agility", effect = "+10% attack speed", icon = "INV_Misc_Orb_02" },
}
F.FORTUNE_BY_KEY = {}
for _, fo in ipairs(F.FORTUNES) do F.FORTUNE_BY_KEY[fo.key] = fo end
-- Epic: one of the fortnight's two featured Epics, an Eight, or a Darkmoon Prize Chest (a Heroic Cache)
F.EPIC_SPLIT = { featured = 0.50, eight = 0.40, chest = 0.10 }
F.PRIZE_CHEST = "heroic"
-- what a duplicate pays
F.DUP_FEATURED_TOKENS = 150   -- a featured Legendary you already have
F.DUP_EPIC_TOKENS = 25        -- a featured Epic you already have
-- A Legendary that isn't the featured prize: an Ace you're missing, then a past featured Legendary you
-- missed, then another copy of an Ace (Gilded, then Spares)

---------------------------------------------------------------- Professor Paleo and Lhara
-- (1.9.1) a deck's first copies pay 3 x 150 + 3 x 400 = 1,650 TapCoins, so the turn-in that crowns them pays
-- more (was 1,000), and a re-deal (8 Spares, the Ace too) pays more than a first Rare (was 300)
F.TURNIN_COINS = 2000         -- first turn-in of a full deck: a Heroic Cache, 2,000 TapCoins, a title and its card
-- (1.9.1) the re-deal is Professor Paleo's raise now (deck levels, below): raising to Level 2 pays what a re-deal paid
F.REDEAL_COINS = 750
-- Lhara takes spares for tokens, by rarity
F.SPARE_TOKENS = { [2] = 3, [3] = 8, [4] = 25, [5] = 80 }
-- and sells a missing card by rarity, past featured prizes and card backs. Lhara never sells tickets.
F.CARD_PRICE = { [2] = 40, [3] = 100, [4] = 300, [5] = 600 }
F.PAST_LEGENDARY_PRICE = 400
F.PAST_EPIC_PRICE = 150
F.BACK_PRICE = 150
F.BACKS = {
  { key = "darkmoon", name = "Darkmoon",         color = { 0.45, 0.20, 0.65 }, free = true },
  { key = "alliance", name = "Alliance",         color = { 0.20, 0.35, 0.80 } },
  { key = "horde",    name = "Horde",            color = { 0.75, 0.15, 0.10 } },
  { key = "gnomish",  name = "Gnomish Gearwork", color = { 0.55, 0.60, 0.65 } },
  { key = "goblin",   name = "Goblin Gold",      color = { 0.95, 0.75, 0.20 } },
}
F.BACK_BY_KEY = {}
for _, b in ipairs(F.BACKS) do F.BACK_BY_KEY[b.key] = b end

---------------------------------------------------------------- (1.9.1) deck levels: Professor Paleo's raise
-- A turned-in deck is Level 1. A raise takes one Spare of each of the deck's 8 cards (what a re-deal took) and
-- moves it up a level, with no cap until Level 100, its final edition, Eternal. The rules are FaireLevels.lua.
-- Raising to Level L pays a Heroic Cache, min(1,250, 700 + 25 x L) TapCoins and 40 + 10 x L Faire Tokens.
-- Day-one guard: a deck's raise pays its TapCoins once a server day (a veteran's big Spare pile can raise many
-- levels at once); the Heroic Cache and the tokens are paid on every raise.
F.LEVEL_COINS_BASE, F.LEVEL_COINS_STEP, F.LEVEL_COINS_CAP = 700, 25, 1250
F.LEVEL_TOKENS_BASE, F.LEVEL_TOKENS_STEP = 40, 10
F.LEVEL_MAX = 100                  -- a deck at Level 100 is Eternal, the final edition: nothing past it
-- Lhara's Wild Cards stand in for a missing Spare in a raise, by rarity, plus a tenth for each level the deck
-- has past 1 (the Ace is 780 for a Level 4 deck). A Wild Card is used up by its raise and never becomes a Spare.
F.WILD_PRICE = { [2] = 30, [3] = 80, [4] = 250, [5] = 600 }
F.WILD_STEP = 0.1
-- Collector Level: the four decks' levels added up. A Darkmoon Deck Box every 5, a title at these levels, and
-- every 50 after 100. 400 is every deck Eternal.
F.COLLECTOR_BOX_EVERY = 5
F.COLLECTOR_TITLES = {
  { at = 10,  title = "the Card Collector" },
  { at = 25,  title = "Darkmoon Collector" },
  { at = 40,  title = "Sayge's Favourite" },
  { at = 60,  title = "Paleo's Prized Pupil" },
  { at = 80,  title = "Keeper of the Album" },
  { at = 100, title = "Grand Collector of the Faire" },
  { at = 150, title = "Master of the Darkmoon Deck" },
  { at = 200, title = "the Faire's Own" },
  { at = 250, title = "Silas's Honoured Guest" },
  { at = 300, title = "Legend of the Darkmoon Faire" },
  { at = 350, title = "Dealer of Destinies" },
  { at = 400, title = "the Eternal Collector" },
}
F.ETERNAL_PREFIX = "Eternal "        -- a deck at Level 100: "Eternal Keeper of Beasts", in place of the Gilded one
F.ETERNAL_TITLE = "the Eternal Collector"   -- all four decks Eternal (Collector Level 400)
-- The editions a deck's level reaches. 1.9.1 shows Gilded (every raised deck's frames) and Eternal; the ones
-- marked later come in 2.0 with their own frames and looks, and are never shown or named until then. After
-- Eclipse the cycle comes round every EDITION_CYCLE levels with a numeral (2.0).
F.EDITIONS = {
  { key = "gilded",    name = "Gilded",    from = 2 },
  { key = "prismatic", name = "Prismatic", from = 3,  later = true },
  { key = "starlit",   name = "Starlit",   from = 5,  later = true },
  { key = "moonlit",   name = "Moonlit",   from = 8,  later = true },
  { key = "nightmare", name = "Nightmare", from = 12, later = true },
  { key = "eclipse",   name = "Eclipse",   from = 16, later = true },
  { key = "eternal",   name = "Eternal",   from = 100, final = true },
}
F.EDITION_CYCLE = 4

---------------------------------------------------------------- the featured banner
-- The banner changes every second Tuesday (the quest week, TCF.QuestWeekKey). Fortnight 0 starts on EPOCH.
-- Each fortnight features one Legendary and two Epics of the Darkmoon Carnival set. Entries marked
-- later = true come in a later patch and are skipped by the rotation until then.
F.EPOCH = "20261229"
-- kind: companion (key in TCF.COMPANIONS), or a cosmetic (id in TCF.ITEMS) of that slot
F.FEATURED = {
  { id = "faire_prowler",   name = "Darkmoon Prowler",       kind = "companion", companion = "dmprowler",  icon = "Ability_Mount_BlackPanther" },
  { id = "faire_tiger",     name = "Darkmoon Tiger",         kind = "skin",      item = "faire_skin_tiger",   icon = "Ability_Mount_WhiteTiger" },
  { id = "faire_veil",      name = "Twisting Nether Veil",   kind = "effect",    item = "faire_fx_veil",      icon = "Spell_Shadow_Twilight" },
  { id = "faire_saber",     name = "Silas's Midnight Saber", kind = "companion", companion = "silassaber", icon = "Ability_Mount_JungleTiger" },
  { id = "faire_fortune",   name = "Fortune's Favour",       kind = "skin",      item = "faire_skin_fortune", icon = "INV_Misc_Coin_01",            later = true },
  { id = "faire_fireworks", name = "Darkmoon Fireworks",     kind = "effect",    item = "faire_fx_fireworks", icon = "INV_Misc_MissileSmall_Red",   later = true },
  { id = "faire_whelp",     name = "Blue Whelp Perch",       kind = "shoulder",  item = "faire_whelp",        icon = "INV_Misc_Head_Dragon_Blue",   later = true },
  { id = "faire_banner",    name = "Big Top Banner",         kind = "effect",    item = "faire_fx_banner",    icon = "INV_BannerPVP_02",            later = true },
}
-- the Darkmoon Carnival set: 8 Epic cosmetics, two featured each fortnight. Never in chests. The pieces are
-- Sets/DarkmoonFaire.lua (tools/sets/darkmoon_faire.py); the Legendaries' looks and companions FaireContent.lua.
F.CARNIVAL = {
  { id = "faire_tophat",   name = "Ringmaster's Top Hat", kind = "head",   item = "set_dmf_tophat",   icon = "INV_Helmet_17" },
  { id = "faire_coat",     name = "Carnival Coat",        kind = "chest",  item = "set_dmf_coat",     icon = "INV_Chest_Cloth_07" },
  { id = "faire_cape",     name = "Silas's Cape",         kind = "back",   item = "set_dmf_cape",     icon = "INV_Misc_Cape_18" },
  { id = "faire_pins",     name = "Juggler's Pins",       kind = "main",   item = "set_dmf_pins",     icon = "INV_Misc_Bone_04" },
  { id = "faire_ball",     name = "Sayge's Crystal Ball", kind = "off",    item = "set_dmf_ball",     icon = "INV_Misc_Orb_02" },
  { id = "faire_confetti", name = "Ticket Confetti",      kind = "effect", item = "set_dmf_aura",     icon = "INV_Misc_Ticket_Darkmoon_01" },
  { id = "faire_flurry",   name = "Tarot Flurry",         kind = "tap",    item = "set_dmf_flurry",   icon = "inv_misc_ticket_tarot_maelstrom_01" },
  { id = "faire_ticketpop", name = "Prize Ticket Pop",    kind = "tap",    item = "set_dmf_ticketpop", icon = "INV_Misc_Ticket_Darkmoon_01" },
}
F.CARNIVAL_TITLE = "of the Darkmoon"
F.PRIZE_BY_ID = {}
for _, p in ipairs(F.FEATURED) do p.rarity = 5; F.PRIZE_BY_ID[p.id] = p end
for _, p in ipairs(F.CARNIVAL) do p.rarity = 4; F.PRIZE_BY_ID[p.id] = p end

F.TICKET_ICON = "INV_Misc_Ticket_Darkmoon_01"

---------------------------------------------------------------- Prize Tickets instead of the Cat Treat Pouch
-- The Cat Treat Pouch no longer drops or sells (FairePouches.lua). Every source that gave one pays Prize
-- Tickets instead. n: tickets; jar: an idle or per-cat source, paid into the Ticket Jar (30 a day for the
-- account, then 20 TapCoins each instead); daily: paid in full this many times a day for the account,
-- then as the "after" source.
F.SOURCES = {
  clock      = { n = 3,  jar = true, name = "Adventure boss kills" },    -- Adventure's chest clock (zones and dungeons)
  firstkill  = { n = 5,  name = "first boss kills" },                    -- AdventureRewards.lua, once per cat and boss
  expedition = { n = 3,  jar = true, name = "expeditions" },             -- solo expedition chest and bonus rolls
  party      = { n = 3,  jar = true, name = "party expeditions" },
  classach   = { n = 10, name = "class achievements" },                  -- 8 per class, so at most 72 for the account
  milestone  = { n = 10, name = "profession milestones" },               -- a spot's 25th
  -- reeled in by hand: past the 2 a day they go to the Jar, and once it is full they pay nothing more (1.9.1:
  -- hand fishing is worth hours now, so its bottles no longer turn into TapCoins without end)
  bottle     = { n = 10, daily = 2, after = "buddy", afterNoCoins = true, name = "Messages in a Bottle" },
  buddy      = { n = 3,  jar = true, name = "auto fishing and Pip" },   -- (1.9.1) your cat's auto fishing and Pip the Fishing Buddy
  present    = { n = 3,  jar = true, name = "companion presents" },
  quest      = { n = 8,  name = "daily quests" },                        -- a daily quest saved with a pouch
  other      = { n = 3,  jar = true, name = "other rewards" },
}
F.QUEST_TICKETS = { 6, 8, 10 }   -- a daily quest's tickets by its goal tier
F.CLOCK_STRONGBOX_EVERY = 5      -- every 5th Adventure clock drop for a cat is an Adventurer's Strongbox

-- Old pouches (still in the cats' bags): Silas Darkmoon trades them for tickets, up to an allowance for the
-- whole account that never refills, or bundles 4 of the same level into an Adventurer's Strongbox.
F.TRADE_TICKETS = 3          -- tickets for each old pouch traded
F.TRADE_ALLOWANCE = 900      -- tickets the account can get from trading, ever (300 pouches)
F.BUNDLE_SIZE = 4            -- pouches of one level stamp that make one Adventurer's Strongbox
F.BUNDLE_CHEST = "strong"
F.WELCOME_TICKETS = 100      -- every account, once, on its first login with the Faire

---------------------------------------------------------------- Faire Bounties (the daily and weekly quests)
-- Daily quests are Faire Bounties: their TapCoins x3 (1.9.0, was x2; no level factor), Prize Tickets by goal
-- tier (QUEST_TICKETS above), one free reroll a day then 100, 250 and 500 TapCoins, and the weekly quest (picked; 1.9.0: a flat 50,000 with 50 tickets on top; 1.9.1: three tiers, Quests.lua TCF.WEEKLY_TIERS)
-- The rules are in Quests.lua and FaireBounties.lua.
F.BOUNTY_COIN_MULT = 3
F.WEEKLY_TICKETS = 50   -- (1.9.0's weekly; since 1.9.1 a weekly carried over from 1.9.0 keeps it as its tier 1)
-- TapCoins for the paid rerolls of a day after the free one (a sink): 100, 250, then 500 each (1.9.0, was 100 each)
F.REROLL_COSTS = { 100, 250, 500 }
F.REROLL_COST = F.REROLL_COSTS[1]   -- the first paid one
-- Silas's Purse: all three of the day's bounties claimed
F.PURSE_COINS, F.PURSE_TICKETS = 150, 20   -- (1.9.0: 150 TapCoins, was 100)
F.PURSE_ICON = "Interface\\AddOns\\TapCatForever\\Art\\faire\\purse"
-- Yebb Neblegear's Time-Lock Coffer: one at a time, ripening on the clock (offline too)
F.COFFER_RIPE = 4 * 3600
F.COFFER_GOLDEN = 8 * 3600
F.COFFER_GRADES = {
  -- (1.9.0: 75 / 100 / 100 TapCoins, was 50 / 75 / 75)
  { key = "unripe", name = "Unripe", coins = 75,  tickets = 0 },
  { key = "ripe",   name = "Ripe",   coins = 100, tickets = 5 },
  { key = "golden", name = "Golden", coins = 100, tickets = 10 },
}
F.COFFER_ICON = "Interface\\AddOns\\TapCatForever\\Art\\faire\\coffer"
F.COFFER_GOLD_ICON = "Interface\\AddOns\\TapCatForever\\Art\\faire\\coffer_gold"
-- the Faire Week punch card: one stamp a day for the Purse, starting over each Tuesday (the quest week).
-- Days need not be in a row.
F.PUNCH_SLOTS = 7
F.PUNCH = {
  [2] = { tickets = 25 },
  [4] = { chest = "strong", tickets = 25 },
  [6] = { deckBox = 1 },
  [7] = { tickets = 40 },
}
F.DECK_BOX_ICON = "Interface\\AddOns\\TapCatForever\\Art\\faire\\deckbox"

---------------------------------------------------------------- ties to the 1.7.17 features (FaireTies.lua)
-- Weekly Commissions (Commissions.lua): Prize Tickets on top of the reward, by tier (Journeyman, Master,
-- Grand), paid in full. The board is the account's, one commission per tier a week, so alts can't farm it.
F.COMMISSION_TICKETS = { 20, 40, 60 }
-- the Guild Marks Quartermasters (GuildMarks.lua) sell one Darkmoon Deck Box a week for the whole account,
-- for marks only (marks never buy Prize Tickets)
F.QM_DECKBOX_MARKS = 800
F.QM_DECKBOX_RANK = 2        -- Apprentice, with the weekly Heroic Cache

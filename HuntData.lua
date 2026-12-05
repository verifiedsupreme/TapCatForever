-- TapCatForever: The Rare Hunt (1.8.0), the Skinning mini-game: its data. The nine rare beasts (one
-- for each hunting ground of the skinning family), how each one plays, the grades, the Hunting Camp's
-- upgrades and tiers, the Lodge Patronage and the trophies. Rules: Hunt.lua. The field (trail, stalk
-- and skin, frame-free): HuntField.lua. Drawing: UI_Hunt.lua and UI_HuntCamp.lua.
local ADDON, TCF = ...

local HUNT = TCF.HUNT or {}
TCF.HUNT = HUNT
HUNT.KEY = "hunt"

---------------------------------------------------------------- grades (best first)
-- secs: Trade Gold seconds of the cat's own skinning income; mult: Spoor; leather: share of 30 clicks
HUNT.GRADES = {
  { key = "perfect",  name = "Perfect",  min = 0.92, secs = 240, mult = 4,   leather = 1.5,  color = { 1, 0.82, 0.2 },   word = "A flawless pelt" },
  { key = "pristine", name = "Pristine", min = 0.80, secs = 180, mult = 2.5, leather = 1.25, color = { 0.74, 0.44, 1 },  word = "Barely a mark on it" },
  { key = "clean",    name = "Clean",    min = 0.62, secs = 120, mult = 1.5, leather = 1.0,  color = { 0.3, 0.65, 1 },   word = "A good, clean cut" },
  { key = "rough",    name = "Rough",    min = 0.42, secs = 80,  mult = 1,   leather = 0.7,  color = { 0.55, 0.9, 0.55 }, word = "A few nicks" },
  { key = "ragged",   name = "Ragged",   min = 0,    secs = 40,  mult = 0.5, leather = 0.4,  color = { 0.75, 0.6, 0.45 }, word = "Torn, but usable" },
}
HUNT.GRADE_BY_KEY, HUNT.GRADE_INDEX = {}, {}
for i, g in ipairs(HUNT.GRADES) do HUNT.GRADE_BY_KEY[g.key] = g; HUNT.GRADE_INDEX[g.key] = i end

-- the score of each phase in the hunt's grade
HUNT.W_TRACK, HUNT.W_STALK, HUNT.W_SKIN = 0.25, 0.30, 0.45

---------------------------------------------------------------- the nine beasts
-- ground: the hunting ground (1-9) the beast lives on; display: its creature display ID (3D model);
-- print: the footprint drawn on the trail (a cell of Art/hunt/prints); style: how it plays
--   steps {lo, hi} prints to follow; choices: prints a step; lookGap {lo, hi} seconds between looks;
--   lookDur {lo, hi}; warn: seconds of warning before a look
--   decoy (raptors), snow (yetis: the scent fades in the snow), dark (bats: no prints until you sniff
--   near them), walker (devilsaur: walks toward you), heads (core hound: two heads watch a half each),
--   pulse (silithid: a sensing ring)
-- pelt: the hide's colours in the Skin phase (r, g, b), cut: the cut line's shape
HUNT.BEASTS = {
  { key = "humar", name = "Humar the Pridelord", ground = 1, zone = "The Barrens", display = 4424,
    icon = "Ability_Hunter_Pet_Cat", print = "paw", pelt = { 0.86, 0.64, 0.34 }, cut = "belly",
    style = { steps = { 4, 4 }, choices = 3, lookGap = { 6, 9 }, lookDur = { 1.2, 1.6 }, warn = 0.7 },
    trophy = { id = "acc_hunt_humar", art = "hunt_mane", name = "Pridelord's Mane", slot = "acc", icon = "INV_Misc_Pelt_Wolf_02" },
    lore = "The pride lord of the Barrens grasslands, a great golden lion who stalks the Crossroads' plainstrider herds. Old hunters swear he can smell a bowstring.",
    tip = "A patient lion. He looks up now and then: hold still when he does." },
  { key = "razormaw", name = "Razormaw Matriarch", ground = 2, zone = "Wetlands", display = 11316,
    icon = "Ability_Hunter_Pet_Raptor", print = "claw", pelt = { 0.56, 0.62, 0.38 }, cut = "spine",
    style = { steps = { 4, 5 }, choices = 4, lookGap = { 5, 8 }, lookDur = { 1.2, 1.6 }, warn = 0.6, decoy = true },
    trophy = { id = "acc_hunt_razormaw", art = "hunt_claws", name = "Matriarch's Claw Necklace", slot = "acc", icon = "INV_Misc_Bone_08" },
    lore = "Mother of the Wetlands raptors, nesting in the hills above Menethil Harbor. Raptors double back on their own trail to throw off anything that follows.",
    tip = "Raptors leave decoy prints that point back the way they came. Follow the freshest print that points ahead." },
  { key = "sindall", name = "Sin'Dall", ground = 3, zone = "Stranglethorn Vale", display = 471,
    icon = "Ability_Hunter_Pet_Cat", print = "paw", pelt = { 0.9, 0.56, 0.22 }, cut = "belly",
    style = { steps = { 4, 5 }, choices = 4, lookGap = { 3, 5 }, lookDur = { 1.0, 1.4 }, warn = 0.6 },
    trophy = { id = "back_hunt_sindall", art = "hunt_tigercape", name = "Sin'Dall's Pelt", slot = "back", icon = "INV_Misc_Pelt_Bear_03" },
    lore = "The great striped hunter of Hemet Nesingwary's last tiger trial. Sin'Dall prowls the jungle with the panthers and trusts nothing behind her.",
    tip = "She looks back often. Creep from bush to bush and wait out each glance." },
  { key = "grizzlegut", name = "Old Grizzlegut", ground = 4, zone = "Feralas", display = 706,
    icon = "Ability_Hunter_Pet_Gorilla", print = "foot", pelt = { 0.9, 0.9, 0.95 }, cut = "spine",
    style = { steps = { 5, 5 }, choices = 4, lookGap = { 5, 8 }, lookDur = { 1.2, 1.8 }, warn = 0.7, snow = true },
    trophy = { id = "head_hunt_grizzlegut", art = "hunt_yetihood", name = "Old Grizzlegut's Hood", slot = "head", icon = "INV_Helmet_04" },
    lore = "A scarred old yeti of the Feralas highlands, grey to the roots of his fur. Fresh snow drifts into his tracks almost as fast as he makes them.",
    tip = "Snow fills the prints: the scent fades the longer you wait. Sniff quickly and choose." },
  { key = "sianrotam", name = "Sian-Rotam", ground = 5, zone = "Winterspring", display = 10114,
    icon = "Ability_Mount_WhiteTiger", print = "paw", pelt = { 0.82, 0.88, 0.96 }, cut = "belly",
    style = { steps = { 5, 5 }, choices = 4, lookGap = { 4, 6 }, lookDur = { 0.9, 1.3 }, warn = 0.4 },
    trophy = { id = "back_hunt_sianrotam", art = "hunt_frostmantle", name = "Sian-Rotam's Mantle", slot = "back", icon = "INV_Misc_Pelt_Wolf_01" },
    lore = "The frostsaber matriarch of Winterspring, hunted by the Night Elves of Starfall Village for her flawless coat. Her ears turn before her head does.",
    tip = "Her warning is short: the moment you see her ears twitch, stop." },
  { key = "kingmosh", name = "King Mosh", ground = 6, zone = "Un'Goro Crater", display = 5305,
    icon = "Ability_Hunter_Pet_Raptor", print = "dino", pelt = { 0.5, 0.42, 0.36 }, cut = "spine",
    style = { steps = { 5, 6 }, choices = 4, lookGap = { 6, 9 }, lookDur = { 1.2, 1.6 }, warn = 0.7, walker = true },
    trophy = { id = "acc_hunt_kingmosh", art = "hunt_tooth", name = "King Mosh's Tooth", slot = "acc", icon = "INV_Misc_Bone_09" },
    lore = "The tyrant of Un'Goro Crater, the greatest devilsaur of them all. When King Mosh walks, the crater shakes, and he walks wherever he likes.",
    tip = "He stomps toward you now and then. Be inside a bush before he starts walking." },
  { key = "duskwing", name = "Duskwing", ground = 7, zone = "Zul'Gurub", display = 11829,
    icon = "Ability_Hunter_Pet_Bat", print = "drop", pelt = { 0.46, 0.34, 0.4 }, cut = "wing",
    style = { steps = { 5, 6 }, choices = 4, lookGap = { 2, 7 }, lookDur = { 0.9, 1.5 }, warn = 0.6, dark = true },
    trophy = { id = "head_hunt_duskwing", art = "hunt_batears", name = "Duskwing's Ears", slot = "head", icon = "Ability_Hunter_Pet_Bat" },
    lore = "A huge old bat that roosts in the Gurubashi ruins with the Bloodseekers. Bats leave no prints, only drops on the stones beneath their flight.",
    tip = "No prints to see: move your paw over the ground and the cat sniffs out the hidden drops near it. Bats glance about at random." },
  { key = "magmadar", name = "Magmadar", ground = 8, zone = "Molten Core", display = 10193,
    icon = "INV_Ammo_FireTar", print = "hound", pelt = { 0.5, 0.36, 0.3 }, cut = "spine",
    style = { steps = { 6, 6 }, choices = 4, lookGap = { 3, 4 }, lookDur = { 3, 4 }, warn = 0.6, heads = true },
    trophy = { id = "acc_hunt_magmadar", art = "hunt_collar", name = "Magmadar's Ember Collar", slot = "acc", icon = "INV_Jewelry_Necklace_13" },
    lore = "The great core hound of the Firelord, curled by the lava of Molten Core. Its two heads never sleep at the same time.",
    tip = "Two heads, each watching half the ground. Move only in the half that is not watched, or hide in a bush." },
  { key = "huhuran", name = "Princess Huhuran", ground = 9, zone = "Ahn'Qiraj", display = 15739,
    icon = "INV_Misc_AhnQirajTrinket_01", print = "bug", pelt = { 0.82, 0.68, 0.34 }, cut = "wing",
    style = { steps = { 6, 6 }, choices = 5, lookGap = { 5, 7 }, lookDur = { 1.0, 1.4 }, warn = 0.6, pulse = true },
    trophy = { id = "head_hunt_huhuran", art = "hunt_crest", name = "Huhuran's Carapace Crest", slot = "head", icon = "INV_Misc_AhnQirajTrinket_02" },
    lore = "The silithid princess of the Temple of Ahn'Qiraj, whose carapace is prized above gold. She feels the ground tremble long before she sees anything.",
    tip = "She sends a sensing ring through the sand. Keep still as it passes over you." },
}
HUNT.BEAST_BY_KEY = {}
for i, b in ipairs(HUNT.BEASTS) do b.index = i; HUNT.BEAST_BY_KEY[b.key] = b end

-- the Lodge's Huntmaster's tabard (Lodge Mastery 15)
HUNT.TABARD = { id = "chest_hunt_tabard", art = "hunt_tabard", name = "Lodge Huntmaster's Tabard", slot = "chest", icon = "INV_Shirt_GuildTabard_01" }

---------------------------------------------------------------- the Hunting Camp's tiers
-- reached by Spoor this Season (Stars and Lodge Mastery stay); `test` is in Hunt.lua. short: the
-- one-line row on the Season tab (the whole text is in its tooltip)
HUNT.TIERS = {
  { key = "tracks", name = "Fresh Tracks",    short = "Own two hunting grounds. Hunts and Cold Trails.", text = "Own two hunting grounds (buy the Wetlands Raptors on the Professions page). Opens hunts, Cold Trails and the first upgrades." },
  { key = "camp",   name = "The Camp",        short = "Your first hunt. Camp Scouts and the Larder.", text = "Finish your first hunt. Opens Camp Scouts and the Camp Larder." },
  { key = "kennel", name = "The Kennel",      short = "10,000 Spoor or any Star. Four new upgrades.", text = "10,000 Spoor this Season, or any Star. Opens Bloodhounds, Lead Sense, the Snare Line and Field Dressing." },
  { key = "lodge",  name = "The Trophy Lodge", short = "A Perfect and 250,000 Spoor. Three upgrades.", text = "A Perfect hunt and 250,000 Spoor this Season. Opens the Taxidermist, Albino Lure and Second Wind." },
  { key = "pack",   name = "The Pack",        short = "5,000,000 Spoor and Mastery 3. The Pack Hunt.", text = "5,000,000 Spoor this Season and Lodge Mastery 3. Opens the Pack Hunt." },
  { key = "elder",  name = "Elder Trails",    short = "Lodge Mastery 10. Elder beasts, x3 Spoor.", text = "Lodge Mastery 10 (Expert with the Hide and Hunt Lodge). Elder beasts: harder trails, faster looks, a tighter cut, three times the Spoor." },
}

---------------------------------------------------------------- upgrades (all paid in Spoor)
-- cost = base x growth ^ level; tier = the camp tier that sells it; keep = a one-time mechanic that
-- stays through Season closes from Lodge Mastery 2; mastery = Lodge Mastery needed too
HUNT.UPGRADES = {
  { key = "nose",     name = "Keen Nose",      icon = "Ability_Hunter_BeastTracking", tier = 1, max = 25, base = 20, growth = 1.6,
    text = "Spoor from Cold Trails and hunts x1.25 per level, compounding. Scouts and the Pack don't get it." },
  { key = "streak",   name = "Trail Streak",   icon = "Ability_Hunter_Pathfinding", tier = 1, max = 1, base = 2500, growth = 1, keep = true,
    text = "Cold Trails in a row at Clean or better add +5% Spoor each, up to +50%. A Rough trail, or a minute without starting one, ends the streak." },
  { key = "lore",     name = "Trail Lore",     icon = "INV_Misc_Book_09", tier = 1, max = 10, base = 1000, growth = 6,
    text = "All Spoor x1.5 per level, compounding." },
  { key = "paws",     name = "Soft Paws",      icon = "Ability_Rogue_Sprint", tier = 1, max = 8, base = 150, growth = 2.2,
    text = "In the Stalk phase the Alert meter fills 8% slower per level." },
  { key = "knife",    name = "Steady Knife",   icon = "INV_Weapon_ShortBlade_01", tier = 1, max = 8, base = 200, growth = 2.3,
    text = "The cut line in the Skin phase is 5% wider per level (with Lodge Mastery, +60% at most)." },
  { key = "wind",     name = "Wind Reading",   icon = "Spell_Nature_Cyclone", tier = 1, max = 1, base = 1200, growth = 1, keep = true,
    text = "A wind arrow shows in the Stalk phase. Creep on the downwind side of the beast and Alert fills 40% slower." },
  { key = "scouts",   name = "Camp Scouts",    icon = "Ability_Hunter_EagleEye", tier = 2, max = 100, base = 100, growth = 1.12,
    text = "Each scout brings back 0.5 Spoor a minute into the Camp Cache, also while you're away. Scouts never bring more than a fifth of your best Cold Trail pace." },
  { key = "larder",   name = "Camp Larder",    icon = "INV_Misc_Food_14", tier = 2, max = 4, base = 5000, growth = 4,
    text = "The Camp Cache holds 1 more hour of scouting per level (4 hours, up to 8). A full cache waits for you to collect it." },
  { key = "hounds",   name = "Bloodhounds",    icon = "Ability_Hunter_Pet_Wolf", tier = 3, max = 5, base = 2500, growth = 9,
    text = "Scouts bring back twice as much per level, still never more than a fifth of your best Cold Trail pace." },
  { key = "sense",    name = "Lead Sense",     icon = "INV_Misc_Map_01", tier = 3, max = 1, base = 4000, growth = 1,
    text = "Store 1 more lead (4, or 5 with Lodge Mastery 10). You still hunt 5 times a day at most." },
  { key = "snare",    name = "Snare Line",     icon = "INV_Misc_Rope_01", tier = 3, max = 1, base = 6000, growth = 1, keep = true,
    text = "Set one snare in the Stalk phase. A beast that flees into it is caught at Ragged grade, so the hunt isn't lost." },
  { key = "dressing", name = "Field Dressing", icon = "INV_Misc_LeatherScrap_02", tier = 3, max = 5, base = 3000, growth = 5,
    text = "Hunts give 10% more leather per level." },
  { key = "second",   name = "Second Wind",    icon = "Spell_Nature_Rejuvenation", tier = 4, max = 3, base = 10000, growth = 7,
    text = "5 more seconds on the hunt clock per level." },
  { key = "lure",     name = "Albino Lure",    icon = "INV_Misc_Food_22", tier = 4, max = 5, base = 20000, growth = 4,
    text = "Albino beasts are 1% likelier per level (5% up to 10%). An Albino gives double Spoor, leather and gold, and a pale trophy." },
  { key = "taxi",     name = "Taxidermist",    icon = "INV_Misc_Head_Tiger_01", tier = 4, max = 1, base = 50000, growth = 1, keep = true,
    text = "Opens the Trophy Lodge wall: each trophy your account holds gives x1.15 Spoor (18 at most)." },
  { key = "pack",     name = "Pack Hunt",      icon = "Ability_Hunter_Pet_Hyena", tier = 5, max = 1, base = 250000, growth = 1, keep = true, mastery = 3,
    text = "When your leads are full, the pack hunts the lead that would be lost, at Rough grade: 2 a day, its own small gold and reputation, never a rare find or trophy." },
}
HUNT.UPGRADE_BY_KEY = {}
for _, u in ipairs(HUNT.UPGRADES) do HUNT.UPGRADE_BY_KEY[u.key] = u end

---------------------------------------------------------------- Lodge Patronage (Renown points, looks only)
HUNT.PATRONAGE = {
  { key = "tent",     name = "Striped Lodge Tent",          cost = 500,  icon = "INV_Misc_Bag_11",
    text = "A striped canvas tent for your Hunting Camp." },
  { key = "plinths",  name = "Trophy Plinths",              cost = 1000, icon = "INV_Misc_Statue_02",
    text = "Carved plinths that show your trophies around the camp fire." },
  { key = "banner",   name = "Hide and Hunt Lodge Banner",  cost = 2000, icon = "INV_Banner_01",
    text = "The Lodge's banner flies over your camp, and two Lodge banners can stand behind your cat (a back effect for this cat)." },
  { key = "pavilion", name = "Huntmaster's Pavilion",       cost = 4000, icon = "INV_BannerPVP_02",
    text = "A grand pavilion with gold trim, for a camp fit for the Lodge's best." },
}
HUNT.PATRON_BY_KEY = {}
for _, p in ipairs(HUNT.PATRONAGE) do HUNT.PATRON_BY_KEY[p.key] = p end

---------------------------------------------------------------- numbers
HUNT.LEAD_EVERY = 3 * 3600         -- a lead every 3 hours (realm clock)
HUNT.LEAD_MAX = 3                   -- +1 Lead Sense, +1 Lodge Mastery 10
HUNT.HUNTS_DAY = 5                  -- active hunts a day per cat
HUNT.CLOCK = 75                     -- seconds for the three phases (+5 a Second Wind level)
HUNT.TRAIL_CLOCK = 40               -- a Cold Trail's clock
HUNT.TRAIL_BASE, HUNT.HUNT_BASE = 10, 60
HUNT.GROUND_MULT = 1.3              -- Spoor x1.3 per hunting ground
HUNT.RARE = { perfect = 0.40, pristine = 0.15 }
HUNT.RARE_DAY, HUNT.RARE_ACCOUNT = 2, 3
HUNT.REP, HUNT.REP_DAY = 60, 600
HUNT.PACK_REP, HUNT.PACK_REP_DAY = 30, 60
HUNT.PACK_DAY, HUNT.PACK_SECS = 2, 80
HUNT.GOLD_HUNT_MAX, HUNT.GOLD_DAY, HUNT.PACK_GOLD_DAY = 480, 1200, 160
HUNT.PELT_MAX, HUNT.PELT_BONUS = 3, 0.10
HUNT.ALBINO, HUNT.ALBINO_LURE = 0.05, 0.01
HUNT.ELDER_MULT = 3
HUNT.LEATHER_BASE = 7.5             -- 30 hand clicks x the 1 in 4 material chance
HUNT.SCOUT_RATE = 30                -- Spoor an hour a scout
HUNT.SCOUT_SHARE = 0.20             -- of the Clean-pace Cold Trail rate, at most
HUNT.CLEAN_PACE = 144 * 10          -- Cold Trails an hour x base Spoor (multipliers apart)
HUNT.CACHE_HOURS = 4                -- +1 a Camp Larder level
HUNT.SEASON_DIV, HUNT.SEASON_EXP = 1e5, 0.4
HUNT.STAR_BONUS = 0.05
HUNT.TAXI_MULT = 1.15
HUNT.MASTERY_MAX = 20
-- Lodge Mastery L needs 3 x L^2 Stars and this rank with the Hide and Hunt Lodge (TCF.GUILD_RANKS)
HUNT.MASTERY_RANK = { { 5, 3 }, { 10, 4 }, { 15, 5 }, { 20, 7 } }
HUNT.TOLERANCE_CAP = 0.60           -- the cut line's extra width, Steady Knife and Mastery together
HUNT.HUGE = 1e300

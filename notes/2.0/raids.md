# 2.0: the raids past Naxxramas, engine chunk (feat/raids-tbc)

The approved plan is notes from the 2.0 planning session (raids past Naxxramas, the class pass, staged: the
Burning Crusade first, the class pass ships with 2.0). This chunk is the engine: the data generator and its data,
the tier ladder and enemy scaling, the gate, the loot rules (Classic raids too), the Raider's Hoard clock, the
Heroic Cache and Strongbox rule, the class pass, the Equip best fix for hybrids, saves, test tools and tests. No
new UI: the new zones play through the Adventure page as it is (the raid view, backgrounds and the new raid sets
with their animations are other chunks).

## 1. What's in

| | |
|---|---|
| Raids | Karazhan, Gruul's Lair, Magtheridon's Lair (Tier 4), Serpentshrine Cavern, Tempest Keep: The Eye (Tier 5), The Battle for Mount Hyjal, Black Temple (Tier 6), Sunwell Plateau (Tier 6.5) |
| Adventure zones | 10, appended to `TCF.TIERS` after Naxxramas (tiers 29 to 38): Karazhan and Black Temple are cut into two wings (Karazhan: Lower Halls, 6 bosses; Karazhan: Upper Tower, 6; Black Temple: Outer Halls, 5; Black Temple: Summit, 4) |
| Bosses | 45: the live journal's 44 (its two "Chess Event" rows are one boss) plus Nightbane, whom the journal moved to Return to Karazhan (his Burning Crusade loot is listed by hand in the tool). Three journal encounters are named for the boss they show: Servant's Quarters is Rokad the Ravager, Opera Hall The Big Bad Wolf, Chess Event Echo of Medivh |
| Loot | 440 pieces (at most 11 a boss, a spread over armour types and weapons), real names, icons, slots, types and stat types; 54 tier tokens; 198 tier set pieces in 33 sets |
| Files | `RaidData.lua` (98 KB, generated; short item rows, see section 2), `Raids.lua` (the rules), `tools/make_raid_gear.py` (the generator), `tools/raid_walls.py` (the walls), `tools/make_raid_backgrounds.py` (the 8 raid scenes), `tools/add_vector_items.py` (the 15 new shoulder drawings) |

Boss and zone keys for the other chunks: zone keys `kara1`, `kara2`, `gruul`, `mag`, `ssc`, `tk`, `hyjal`, `bt1`,
`bt2`, `swp`; raid keys `kara`, `gruul`, `mag`, `ssc`, `tk`, `hyjal`, `bt`, `swp` (`TCF.RAIDS`); boss names as in
`RaidData.lua` (the keys of `TCF.BOSS_COSMETICS`, `BossEffects.lua` and the like).

## 2. The data generator (`tools/make_raid_gear.py`)

Re-runnable for later expansions: add the raids to `LADDER` (with wings, renames, stand-ins and trash) and point
the stat build at that expansion's own client (Wrath: a `wow_classic` 3.4.x build on wago.tools). New zones are
always appended, so shipped tier numbers never move. Its inputs are wago.tools CSV exports kept out of the repo
(like `make_gear.py`'s): the live journal (which raid drops what, boss creature displays), the Burning Crusade
client 2.5.6.71321 (`ItemSparse`, `Item`, `ItemEffect`, `SpellEffect`, `Spell`, `ItemSet`, `ItemSetSpell`: the
real stat types and amounts, equip effects for spell power, healing, attack power and mana per 5, the sets and
their bonus text), and WoW: Forever's client 1.60.1.71139 (which creature displays and icons it has). The
docstring lists the URLs. `tools/make_model_bounds.py` now also reads `RaidData.lua`, so every new boss and trash
display has its fallback size row (73 rows added, none changed).

**The ladder** (`TCF.RAID_LADDER`):

| Tier | Raids | Zones | Enemy level | Item level | Stat budget |
|---|---|---|---|---|---|
| 4 | Karazhan, Gruul's Lair, Magtheridon's Lair | 4 | 80 | 100 | x1.26 |
| 5 | Serpentshrine Cavern, The Eye | 2 | 83 | 108 | x1.59 |
| 6 | Mount Hyjal, Black Temple | 3 | 85 | 116 | x2.00 |
| 6.5 | Sunwell Plateau | 1 | 88 | 124 | x2.52 |

Enemy levels go +2 and +3 in turn from Naxxramas's 78 (2.5 a tier). `TCF.AdvMobBase` grows raid enemies by
1.085 health and 1.065 damage a level past 60, so a tier is about x1.23 health and x1.17 damage. From Tier 5 on
enemies also hit harder by tier (`Raids.lua` `TCF.RAID.STEP_DMG` = 1, 1.10, 1.25, 1.25 for Tier 4, 5, 6, 6.5,
applied in `Adventure.lua` `TCF:AdvPack`), so each tier needs the tier before's gear (section 6): a boss's damage
from tier to tier is x1.33, x1.29 and x1.21 (Karazhan 608.9, Serpentshrine 809.1, Hyjal 1,042.8, Sunwell 1,259.6 at
stage 2; Tier 4 against Naxxramas x1.13, unchanged). The armour formula is unchanged for
2.0 (the walls below stay well under its 75% cap; it needs its fix before 2.1).

**Item stats.** Each piece keeps its real name, icon, slot, armour or weapon type and stat types. Amounts come from
one budget: Naxxramas's epic budget, measured from GearData.lua's Naxxramas loot (a slot worth 1: casters 85.4
points, fighters 60.7; weapons by kind: one-hander 74, caster main hand 111, two-hander 181, caster staff 226,
ranged 18, wand 24, held 49, shield 21; weapon DPS 65 one-hand, 42 caster, 83 two-hand, 61 staff, 63 ranged, 114
wand; armour plate 941, mail 535, leather 265, cloth 133 a slot worth 1, shield 3,570), times 1.26 a tier, times
the slot's share (head, chest, legs 1; shoulders, hands, waist, feet 0.75; wrist, neck, back, finger, trinket
0.56). Points: Strength, Agility, Stamina, Intellect, Spirit 1; attack power 0.5; ranged attack power 0.4; spell
power 0.86; healing 0.45; mana per 5 2.5. Percent stats keep Naxxramas's amounts (crit 14 or 28 rating, hit 10 or
16, defence and dodge 12, a shield's block value 80) and each costs a tenth of the budget; haste, expertise,
resilience and armour penetration turn into attack or spell power by the piece's main stat. Two readings of the
real data matter: "damage and healing done by spells" is one spell power (healing only for what is above the
damage), and "attack power" (both of its auras) counts once. A trinket whose real power was an effect the cat
doesn't have (on use, on a hit) puts its budget into its main stat. A tier's pieces come out at x1.26 a tier over
the top tenth of Naxxramas's loot (the data test checks the medians against that, casters and fighters apart).

**The budget's base (review fix).** The first build grew Tier 4 from Naxxramas's *median* piece. A cat that cleared
Naxxramas wears its best pieces, not its median ones, and each percent stat on a piece takes a tenth of its
budget, so Tier 4 came out about level with Naxxramas's best: Power +1 to +5% for the four physical classes
(Rogue and Hunter even lost health), +6 to +13% for the rest, and x1.7 to x1.9 from Naxxramas to Tier 6.5. The
budget now grows from the top tenth of Naxxramas's loot (`NAXX_Q = 0.9`: casters 122 points a slot worth 1,
fighters 87; two-hander 333, caster staff 230; weapon DPS 73 one-hand, 92 two-hand). Power with the best of
everything before, then with each tier added (the review's `power.py`):

| Class | Tier 4 | Tier 5 | Tier 6 | Tier 6.5 |
|---|---|---|---|---|
| Warrior | x1.20 | x1.45 | x1.82 | x2.27 |
| Paladin | x1.17 | x1.37 | x1.73 | x2.05 |
| Hunter | x1.17 | x1.49 | x1.95 | x2.34 |
| Rogue | x1.22 | x1.58 | x2.00 | x2.46 |
| Priest | x1.30 | x1.57 | x2.02 | x2.27 |
| Shaman | x1.24 | x1.38 | x1.87 | x2.23 |
| Mage | x1.30 | x1.57 | x2.04 | x2.32 |
| Warlock | x1.33 | x1.59 | x2.05 | x2.36 |
| Druid | x1.24 | x1.48 | x1.97 | x2.27 |

About x1.2 to x1.3 a tier, x2.05 to x2.46 in all (the plan's x1.235 a tier is about x2.3).

**File size.** Every piece is Epic, of its zone's item level, for level 60, so the item rows leave those out (and
"inv_" from the icon): a small wrapper in `RaidData.lua` puts them back. 98 KB instead of 109.

**Tier tokens and sets.** A token (`Helm of the Fallen Champion`) becomes the cat's class's real set piece of that
slot and tier. The token groups are hand written like WoW's: Tier 4 and 5, Hero = Hunter, Mage, Warlock; Champion
= Paladin, Rogue, Shaman; Defender = Warrior, Priest, Druid; Tier 6, Conqueror = Paladin, Priest, Warlock;
Protector = Warrior, Hunter, Shaman; Vanquisher = Rogue, Mage, Druid. Sunwell's bracer, belt and boot tokens give
Tier 6 pieces at Sunwell's item level. The sets come from the Burning Crusade client's `ItemSet` (PvP sets and
resilience pieces left out). Each class keeps its fighting set; a hybrid both (Shaman Regalia and Harness, Druid
Regalia and Harness); healing and tanking sets are left out where the class has a fighting set (the cat fights).
A token gives the piece of those that gives the cat the most Power, of the ones it doesn't have. Set bonuses are
the real text (spell tokens filled in from `SpellEffect`); every one of them is a class spell tweak, so they all
show as "(no effect on your cat)", the way Classic's are shown.

**Boss models.** The client has the displays of only three of the 45 bosses (Terestian Illhoof, Netherspite,
Archimonde), so every other boss uses a look-alike display the client has (`BOSS_STAND_IN`, each checked against
the client's `CreatureDisplayInfo` by the tool). The trash uses Classic creatures the client has. List for the
developer to check in game (Test tools, Boosts, "Raids: open Tier N", then the Adventure page and
`/run TapCatForever:AdvModelDebug()`; the shared fitter's fallback sizes are in ModelBoundsData.lua):

| Zone | Boss | Stand-in display |
|---|---|---|
| Karazhan: Lower Halls | Rokad the Ravager | 7893 Dreadbeast (a big darkhound) |
| | Attumen the Huntsman | 14591 Death Knight Darkreaver (a mounted death knight) |
| | Moroes | 1562 Stalvan Mistmantle (an undead noble) |
| | Maiden of Virtue | 1165 Myzrael (a titan woman) |
| | The Big Bad Wolf | 523 Eviscerator (a big worgen) |
| | The Curator | 130116 an arcane golem |
| Karazhan: Upper Tower | Shade of Aran | 5266 Arcanist Doan (a human mage) |
| | Terestian Illhoof | 11343 his own |
| | Netherspite | 15363 his own |
| | Echo of Medivh | 126717 Medivh |
| | Nightbane | 8574 a black dragon (Hemathion) |
| | Prince Malchezaar | 116167 an eredar brute |
| Gruul's Lair | High King Maulgar | 11583 King Gordok (an ogre lord) |
| | Gruul the Dragonkiller | 142346 a crystal-grown mountain giant (Gruul's lair grows his crystals) |
| Magtheridon's Lair | Magtheridon | 123516 a pit lord |
| Serpentshrine Cavern | Hydross the Unstable | 5489 Hydrospawn (a water elemental) |
| | The Lurker Below | 995 Deep Sea Threshadon |
| | Leotheras the Blind | 467 Aligar the Tormentor (a satyr: Leotheras's demon side) |
| | Fathom-Lord Karathress | 6763 Prince Nazjak (a naga lord) |
| | Morogrim Tidewalker | 170 Lord Arkkoroc (a sea giant) |
| | Lady Vashj | 4979 Lady Sarevess (a naga sea witch) |
| Tempest Keep: The Eye | Al'ar | 7348 Fire Roc (a fiery bird) |
| | Void Reaver | 15346 Obsidian Eradicator (an arcane construct) |
| | High Astromancer Solarian | 11161 a high elf mage |
| | Kael'thas Sunstrider | 19744 Archmage Lan'dalock (a blood elf mage) |
| The Battle for Mount Hyjal | Rage Winterchill | 7971 Amnennar the Coldbringer (a frost lich) |
| | Anetheron | 8611 Lord Banehollow (a dreadlord) |
| | Kaz'rogal | 12449 Lord Kazzak (a doom lord) |
| | Azgalor | 123512 a pit lord |
| | Archimonde | 20939 his own |
| Black Temple: Outer Halls | High Warlord Naj'entus | 141192 a naga lord |
| | Supremus | 14520 Giant Infernal |
| | Shade of Akama | 17576 a broken draenei |
| | Teron Gorefiend | 10771 Avenging Spirit (a ghost: Teron is a shade in the Black Temple) |
| | Gurtogg Bloodboil | 16981 a fel orc |
| Black Temple: Summit | Reliquary of Souls | 10703 Aspect of Corruption (a tormented spirit) |
| | Mother Shahraz | 148895 a shivarra |
| | The Illidari Council | 28156 Archmage Tenaj (a blood elf) |
| | Illidan Stormrage | 16164 a demon hunter, big |
| Sunwell Plateau | Kalecgos | 11460 Azuregos (a blue dragon) |
| | Brutallus | 124018 a pit lord, big |
| | Felmyst | 139378 a frost wyrm |
| | The Eredar Twins | 10927 Sister of Torment (a succubus) |
| | M'uru | 145226 a void god |
| | Kil'jaeden | 20939 Archimonde's eredar model, huge (Kil'jaeden is his master) |

(Review, 2.0: Kil'jaeden no longer shares Kaz'rogal's Kazzak model, Teron no longer the mounted death knight of
Attumen and the Hand of Gorefiend trash, Leotheras no longer Illidan's demon hunter, Gruul is the crystal giant
rather than a plain rock one, and Mount Hyjal's Gargoyle trash is a gargoyle (7533) instead of a wind serpent.
Kael'thas and the Illidari Council stay blood elf NPCs: the client has no closer model.)

The ones most worth a look: the modern displays with no Classic creature on them (130116, 116167, 123516,
123512, 124018, 141192, 148895, 139378, 145226, 142346, 17576, 16981, 126717), and the new picks (20939 at
Kil'jaeden's size, 10771, 467, 142346); if one shows nothing, the safe
swaps are a named Classic display of the same family (a pit lord: Lord Kazzak's family 12449; a void god: Mad
Voidwalker 14428; a frost wyrm: Sapphiron 16033). A boss swaps to its real display the day the client has it
(the tool uses a boss's own display whenever the client lists it).

## 3. The rules (`Raids.lua`, with the edits it needs in Adventure.lua, AdventureRewards.lua and Core.lua)

- **The gate.** A tier opens when the tier before it is cleared (Tier 4 with Naxxramas's clear), the same path rule
  as every zone: a tier's first zone opens with the clear of the zone before it on the path, and the zones of a
  tier follow each other (Karazhan's two wings, Gruul's Lair, Magtheridon's Lair). `TCF:RaidStepOpen(class)` says
  which tier a cat is in. Auto-advance goes on at level 60 like every raid. The item level is a guide only (the
  zone tooltip's last line: "Tier 4 gear guide: item level 100 (your cat: 84).").
- **First kills, every raid (Classic's too), from 2.0 on.** Only a raid's last boss gives gear on its first kill:
  one piece of smart loot; clearing the raid gives its Raider's Hoard. Every other boss: a 20% chance of a
  Raider's Hoard, else 5 Prize Tickets. A wing's last boss is not the raid's last: Karazhan's first wing pays its
  TapCoins and no Hoard, the second wing the Hoard. First kills taken before 2.0 stay taken. A wing's last boss
  isn't the raid's last for health either (review fix): only the raid's own last boss has the final boss's x1.3
  health, so the Curator and Gurtogg Bloodboil are ordinary raid bosses.
- **Weekly loot, every raid.** Each boss's first kill of the realm week (`TCF.QuestWeekKey`) rolls 25%, plus 15% for
  each miss in a row (a sure piece after 5 misses), for a piece of its loot. A hit resets the misses; the misses
  carry over the reset (it is bad luck protection, not a weekly counter). A boss with nothing left for the class
  doesn't roll, counts as no miss and isn't marked rolled (the Raids view says Onyxia has nothing for the cat
  rather than "rolled"). A piece made for another class (still one the cat can wear) doesn't end the misses in a
  row (review fix). Saved per class in `cd.raidWeek = { week, rolled = { [stage code] = true },
  misses }`. The Adventure log says each roll's result; the zone tooltip says the chance and how many bosses have
  rolled this week.
- **Smart loot.** Raid loot for a class: usable, its own armour type (cloaks for everyone), never a piece it has.
  A token becomes the class's set piece. Used by first kills, weekly rolls, repeat kills and Raider's Hoards in
  the new tiers. (Review fixes.) A token boss's tokens together weigh as much as all its other pieces, so its set
  piece is half of what it gives the class (it was 13 to 36%, about 10 weeks a slot): in the Burning Crusade such
  a boss dropped two or three tokens a kill. A token gives the set piece of the way the cat fights now; a hybrid
  that has its caster helm isn't handed the melee one (the roll goes to the boss's other loot).
- **Raider's Hoard.** The clock in the new tiers is 8 hours of raid fighting, then a growing chance over 2 more
  (Classic raids keep 3 + 1). A Hoard holds an epic of the tier it came from (review fix: it used to be the cat's
  current tier whatever the source, so a cat with Tier 5 open parked in Molten Core got item level 108 pieces at
  2.5 times the new raids' Hoard rate, and unopened pre-2.0 Hoards opened as tier gear). `TCF:AwardRaidHoard`
  counts a Hoard from a zone past Naxxramas in `classData[class].raidHoards = { [ladder step] = n }` (new, empty
  on old saves); opening a Hoard (`TCF:OpenChest`) uses one recorded step if there is one, else it is a Classic
  Hoard (the Classic raids the cat has reached, as before 2.0). Achievements, commissions, expeditions and real
  WoW raids give Classic Hoards. The record never holds more than the Hoards in the bag.
- **Heroic Cache and Strongbox at 60.** Their epics (and a Legendary roll's raid epic) come from the tier before the
  cat's current one: Classic raids while it is in Tier 4, Tier 4 in Tier 5, and so on.
- **Repeat kills** in the new tiers: a kill drops a piece 1 time in 5,000, shared by the boss's pieces by their
  loot weight (review fix: each piece was 1 in 5,000, so a kill gave something 1 in 870 to 1 in 1,066, about five
  times the plan). Classic bosses keep their table and its 1 in 5,000 floor a piece.
- **TapCoins.** A new raid zone's first clear pays a flat 1,000 TapCoins (another class 250; `db.raidsCleared`),
  not the growing zone bonus. New raid gear sells as if it were item level 92 (184 TapCoins an epic, Naxxramas's
  price); honing will use it later. Budget: 10 zones, 10,000 TapCoins for the account's first cat over the whole
  2.0 ladder (casual about 12 weeks: about 1.5% of a casual week each week), and weekly pieces and Hoards sold at
  184 (about 4 to 6 a week: about 1.5 to 2%), so about 3 to 3.5% of a casual week, inside the 5%.
- **Raid sets.** Each raid's last zone has `raidSet = "<raid key>"` (written by the generator), so a cat's first
  clear of it gives that raid's cosmetic set (section 13).
- **Class achievements.** "Clear every Adventure raid" keeps the Classic raids (earned ones stay earned; new raid
  achievements come with the raid view).

## 4. The class pass

The plan's CP5 (14 changes), with three more found by the tier walls (Hunter, Rogue, Shaman: the classes that
fell behind past Naxxramas) and a Druid one approved after the review (Tier 4, below). All in `Abilities.lua`
`TCF.CLASS_PASS`, `Gear.lua` `TCF.CLASS_DAMAGE` and `Raids.lua` `TCF.RAID.ARMOR_THROUGH`.

| Class | Change | Before | After |
|---|---|---|---|
| Warrior | damage at 60 (ramping in from 40) | x1 | x1.30 |
| Warrior | Mortal Strike | a nuke | also heals 10% of max health |
| Rogue | damage at 60 | x1 | x1.45 |
| Rogue | Evasion | every 60 sec for 10 sec | every 30 sec for 15 sec, and 10% less damage all the time (CP5: every 45 sec) |
| Hunter | damage at 60 | x1 | x1.45 |
| Hunter | Call Pet | +25% damage | also takes 35% of the hits (CP5: 20%) |
| Hunter | Feign Death | 25% every 60 sec | 35% every 30 sec (CP5: every 45 sec) |
| Paladin | damage at 60 | x1 | x1.25 |
| Paladin | Holy Light, Devotion Aura | 35 to 41%, 10 to 12% | 65% of that (22.8 to 26.7%), half (5 to 6%) |
| Shaman | Healing Wave, Lightning Shield | 35 to 41%, 10 to 12% | 80% (28 to 32.8%), 85% (8.5 to 10.2%) (CP5: two thirds) |
| Warlock | Voidwalker, Drain Life, Death Coil | 15%, heals 15%, heals 10% | 30%, 25%, 15% |
| Mage | Ice Barrier, Frost Armor | 40 to 43% every 30 sec, 10 to 12% | 30% bigger every 25 sec, x1.5 (15 to 18%) |
| Priest | Inner Fire, Power Word: Shield, Renew | 10 to 12%, 30 to 35%, 25 to 29% | x1.35, x1.3, x1.25 |
| Druid | Barkskin (level 44) | 30% every 60 sec for 12 sec | every 30 sec for 15 sec, and 10% less damage all the time (like Evasion) |
| All | raid enemies | hit the whole armour | hit through 30% of it (raids only) |

Naxxramas with Temple of Ahn'Qiraj gear, best of the pool, through the real code (`tools/raid_walls.py naxx
--seeds 1,2,3`, medians; before = the 1.9.2 code at b599ffb, `--root` on a copy): first clear, boss kills in 20
minutes of farming, defeats in those 20 minutes, DPS.

| Class | Before | After |
|---|---|---|
| Warrior | 12.4 min (3/3); 13 kills; 39 defeats; 295 DPS | 2.1 min (3/3); 45 kills; 13 defeats; 384 DPS |
| Paladin | 3.6 min (3/3); 33 kills; 0 defeats; 251 DPS | 3.0 min (3/3); 36 kills; 4 defeats; 314 DPS |
| Hunter | not cleared (0/3); 5 kills; 45 defeats; 250 DPS | 2.2 min (3/3); 54 kills; 0 defeats; 363 DPS |
| Rogue | 4.8 min (3/3); 23 kills; 24 defeats; 284 DPS | 2.1 min (3/3); 54 kills; 1 defeat; 409 DPS |
| Priest | 2.4 min (3/3); 45 kills; 16 defeats; 450 DPS | 2.2 min (3/3); 55 kills; 1 defeat; 450 DPS |
| Shaman | 1.8 min (3/3); 66 kills; 0 defeats; 424 DPS | 1.7 min (3/3); 71 kills; 0 defeats; 461 DPS |
| Mage | 4.0 min (3/3); 36 kills; 33 defeats; 444 DPS | 2.6 min (3/3); 44 kills; 24 defeats; 444 DPS |
| Warlock | 3.4 min (3/3); 29 kills; 29 defeats; 442 DPS | 2.3 min (3/3); 52 kills; 0 defeats; 442 DPS |
| Druid | 2.7 min (3/3); 47 kills; 3 defeats; 402 DPS | 2.4 min (3/3); 49 kills; 0 defeats; 415 DPS (with Barkskin; 2.6 min, 46 kills, 5 defeats before it) |
| **Spread** | **boss kills 5 to 66 (13x); the Hunter never clears** | **36 to 71 (2.0x); all clear** |

The "before" column matches the plan's table to the decimal (the same code and method). Shaman stays the strongest
with full gear (a watch item from the plan); its DPS also rose because Equip best now finds its melee set
(section 5).

**The Druid at Tier 4 (approved after the review).** With Naxxramas gear the Druid took 11 to 14 minutes to clear
Tier 4 (median of seeds 1 to 5: 10.9, seed 2 24.8), the Shaman 4.6. Why, from the walls and the fight log
(`raid_walls.py tiers --steps 1`, deaths by stage): not its damage alone (434 DPS, the lowest of the nine, but
Warlock 473 and Priest 481 clear in 7 to 10) and not Equip best's choice: it fights with spells (Power 5,841;
its best melee set is 5,108, and forced into melee, 343 DPS and 2,320 armour, it is still slow: 8 to 11 minutes).
It is survival. A caster in leather has 1,053 armour (the Shaman in mail with a shield 5,710) and no ward (the
Shaman's Lightning Shield, the Warlock's Voidwalker, the Mage's and Priest's shields): it took about 1.5 times the Shaman's damage
with about the same heals, and died again and again to the big bosses, Prince Malchezaar (5 to 10 defeats a
clear), Magtheridon (up to 26), Gruul and the Curator. Barkskin now works like the Rogue's Evasion: every 30
seconds for 15 (was every 60 for 12), and 10% less damage all the time. A ward doesn't change Power, so Equip
best, expeditions and the leaderboard are unchanged.

Druid, medians of seeds 1 to 5 (full pool; half pool in brackets): Tier 4 10.9 (11.3) to 6.8 (7.1) minutes, with
0 or 1 defeats a zone instead of up to 26; Tier 5 4.7, Tier 6 6.6, Tier 6.5 2.7 (seeds 1 to 12; it is the fastest class nowhere;
Tier 5 to 6.5 also have 2.0's enemy damage a tier, section 6). Naxxramas with Temple gear 46 to 49 boss kills
(Shaman 71). Barkskin is learned at 44, so levelling sees it from there: a Druid at each zone's Auto-advance level
from 40 to 56 with typical gear (`tools/balance.py`'s fixed check, every rank, seeds 1 to 3) has no defeats before
or after and the same kills (5,051 in all); the 20-hour Auto-advance run from level 1 (`balance.py --levels 20
--ranks DRUID`) gives the same numbers (it ends at level 35, before Barkskin).

## 5. Equip best for hybrids

A Shaman or Druid fights with spells or in melee, whichever its gear makes stronger. Equip best changed one piece
at a time, and one melee piece among caster gear raises nothing (the cat still casts), so a hybrid stayed in the
way it started as the numbers grew. Now, for a hybrid, Equip best first builds both whole sets from the bag (the
best caster set and the best melee set, each grown piece by piece with that way of fighting forced, `Gear.lua`
`bestRoleSet`), starts from whichever gives more Power, then goes on piece by piece as before. "Sell junk" waits
for it too (`TCF:EquipBestWaiting`).

Speed (review fix): with 400 to 575 raid epics in the bag Equip best took 1.6 to 2.2 seconds in the harness's
Lua, and the check Sell junk uses about 1 second for a Druid, because every step tried every piece in the bag
(and every pair when a one-hander could replace a two-hander). Now one whole-bag try is followed by tries of only
each slot's best four of it; when none of those helps, one more whole-bag try makes sure, so the end is the same
(nothing in the bag raises Power). Shaman (497 epics) 0.95 to 0.15 seconds, Druid (388) 1.38 to 0.28, Paladin
(575) 1.54 to 0.24; Sell junk's check for a Druid 0.93 to 0.21. Same Power as before for all three.

## 6. Tier walls (`tools/raid_walls.py tiers`)

A level 60 cat with the best of the gear of the raids before the tier (Tier 4: every Classic raid's epics up to
Naxxramas; Tier 5: those and Tier 4's; ...; smart loot's armour types for the new tiers; Uncommon and Rare gear
50 to 60; the tier set pieces of the tokens of those raids), every ability at its level 60 rank, runs each zone of
the tier by hand. Minutes to clear the whole tier (each zone's first clear added up). Options: `--frac 0.5` keeps
a random half of the pool (an unlucky cat), `--steps 1,2` only those tiers, `--behind 1` leaves out the gear of
the tier just before.

**2.0 tuning: the Druid, and each tier needing the tier before** (approved after the review; enemy damage retuned
after an independent check). Before: the code after the review fixes (below); after: the Druid's Barkskin
(section 4) and enemy damage a tier from Tier 5 on (`TCF.RAID.STEP_DMG` 1.10, 1.25, 1.25, section 2). Medians of
seeds 1 to 12 (`raid_walls.py tiers --seeds 1,...,12`), minutes to clear the whole tier, the worst seed in
brackets; "(n/12)" when not every seed clears (each zone within 45 minutes). Tier 4 and everything before it are
unchanged but for the Druid.

Full pool (the best of the raids before the tier):

| Class | Tier 4 | Tier 5 | Tier 6 | Tier 6.5 |
|---|---|---|---|---|
| Warrior | 6.6 [7.9] | 3.9 [4.6] | 5.0 [6.2] | 2.0 [2.5] |
| Paladin | 6.4 [7.2] | 6.1 [8.4] | 6.5 [6.8] | 2.8 [2.9] |
| Hunter | 5.0 [5.4] | 3.7 [4.1] | 5.6 [6.1] | 2.2 [2.5] |
| Rogue | 5.0 [5.7] | 3.9 [4.7] | 4.5 [5.1] | 1.9 [2.4] |
| Priest | 7.1 [9.0] | 3.9 [3.9] | 5.2 [5.3] | 2.4 [2.5] |
| Shaman | 4.8 [5.1] | 3.3 [3.4] | 4.8 [4.9] | 2.0 [2.0] |
| Mage | 8.7 [10.0] | 4.3 [4.5] | 5.7 [6.2] | 3.0 [5.2] |
| Warlock | 8.4 [10.5] | 4.1 [4.4] | 5.6 [5.8] | 2.3 [3.1] |
| Druid | 6.8 [8.4] | 4.7 [4.8] | 6.6 [6.7] | 2.7 [3.1] |
| **Spread of the medians** | 1.82x | 1.87x | 1.44x | 1.57x |

Every class clears every tier on all 12 seeds, in 1.9 to 10.5 minutes.

Half the pool (a random half of every piece):

| Class | Tier 4 | Tier 5 | Tier 6 | Tier 6.5 |
|---|---|---|---|---|
| Warrior | 8.3 [15.6] | 6.1 [11.0] | 6.8 [15.2] | 2.6 [6.3] |
| Paladin | 7.8 [15.4] | 6.1 [12.0] | 7.5 [10.6] | 3.0 [3.4] |
| Hunter | 5.7 [7.5] | 5.4 [9.6] | 7.0 [15.2] | 2.5 [3.2] |
| Rogue | 6.0 [8.9] | 4.3 [8.4] | 5.4 [8.8] | 2.1 [3.3] |
| Priest | 9.0 (10/12) | 4.2 [4.8] | 5.9 [6.4] | 2.5 [4.0] |
| Shaman | 6.6 (11/12) | 3.8 [7.9] | 5.8 [22.2] | 2.4 [2.9] |
| Mage | 12.6 [32.5] | 5.2 [7.5] | 8.2 [15.0] | 4.2 [7.6] |
| Warlock | 8.8 (11/12) | 4.5 [7.3] | 6.0 [21.6] | 2.6 [3.5] |
| Druid | 7.0 [13.5] | 5.3 [6.1] | 7.3 [14.5] | 3.3 [4.5] |
| **Spread of the medians** | 2.20x | 1.60x | 1.51x | 1.96x |

Tier 5 to 6.5: all 324 runs clear, the slowest in 22.2 minutes. Tier 4 (no step factor, unchanged): 4 of 108 miss,
all at Prince Malchezaar, the seed 2 casters' bad draw below and the Priest on seed 11.

Two tiers back (`--behind 1`: Tier 5 with Naxxramas's gear, Tier 6 with Tier 4's, Sunwell with Tier 5's; "x" is
no clear on most seeds):

| Class | Tier 5 | Tier 6 | Tier 6.5 |
|---|---|---|---|
| Warrior | x (2/12) | x (4/12) | 19.6 |
| Paladin | x (4/12) | x (1/12) | 5.0 |
| Hunter | 20.3 (11/12) | 21.4 (11/12) | x (6/12) |
| Rogue | 16.4 | 15.3 | 4.4 |
| Priest | x (0/12) | 7.1 | 3.1 |
| Shaman | x (0/12) | 6.3 | 2.9 |
| Mage | x (0/12) | 11.2 | 6.3 |
| Warlock | x (0/12) | 7.5 | 3.4 |
| Druid | x (0/12) | 8.2 | 3.5 |
| **Classes clearing within 45 minutes, per seed** | 2 or 3 | 6 to 8 | 8 or 9 |

On seeds 1 to 6, against the first tuning (1.25, 1.55, 1.6) and no step factor at all:

| | No factor | First tuning | Now |
|---|---|---|---|
| Full pool, spread of the medians (Tier 5 / 6 / 6.5) | 1.61x / 1.49x / 1.45x | 2.76x / 2.17x / 3.64x | 1.68x / 1.40x / 1.58x |
| Half pool, runs not cleared (Tier 5 / 6 / 6.5, of 54 each) | 0 / 0 / 0 | 1 / 7 / 6 | 0 / 0 / 0 |
| Two tiers back, classes clearing per seed (Tier 5 / 6 / 6.5) | 3-4 / 9 / 9 | 0-1 / 1-3 / 2-4 | 2-3 / 7-8 / 8-9 |

- The Druid: Tier 4 10.9 to 6.8 minutes, in the pack (the Shaman 4.8, the Mage 8.7 and the Warlock 8.4 the
  slowest). Tier 4's spread is 1.8x with the full pool and 2.2x with half, not changed by the step factors.
- Why the first tuning was too much: an independent check on new seeds (4 to 6) found the half pool failing 9 of
  108 runs (Druid, Shaman and Warlock at Sunwell, Shaman, Hunter and Druid at Tier 6, Warrior at Tier 5, 100 to 200
  defeats each) and the full pool's spread at 3.7x, 2.2x and 4.0x: with the tier before's best gear, several
  classes sat right on the wall, so combat luck alone moved a clear from 5 to 15 minutes. The numbers in the first
  notes held on seeds 1 to 5 only.
- How it was retuned: each step factor touches only its own tier's zones, so each was scanned alone (Tier 5 x1.0
  to 1.25, Tier 6 x1.0 to 1.55, Sunwell x1.0 to 1.6, seeds 1 to 6, then the candidates on seeds 7 to 12). The rule
  taken: half the pool clears on every seed with room to spare, and the full pool's spread stays under 2.5x; then
  as much wall as that leaves. Tier 5 x1.15 already let a half-pool Shaman need 40.9 minutes (seed 8), Tier 6 x1.3
  a Warlock 29.9 and x1.4 a miss, Sunwell x1.4 a miss.
- Tier 5 is walled: with Naxxramas gear only the Hunter and Rogue (and on some seeds the Warrior or Paladin) clear
  it, in 16 to 30 minutes against 3 to 6 with Tier 4's gear.
- Tier 6 and Sunwell can't be walled for most classes without stopping the unlucky cats, because for several
  classes half the tier before's pool is no stronger than the whole pool of two tiers back. Equip best's Power
  and health, seed 1 to 6 half pools against the whole older pool: Tier 6, the Shaman 7,573 to 8,678 Power
  against 8,532 with all of Tier 4 (health 5,480 to 6,410 against 5,510), a Warlock on seed 2 7,606 against 8,553.
  Sunwell, half of Tier 6 has more Power than all of Tier 5 (Shaman 10,495 to 11,949 against 9,501) but less
  health (casters' Tier 6 pieces trade Stamina for spell power: Mage 5,490 to 6,370 against 6,890), and a damage
  wall is a survival wall. A wall that stops the older gear stops these draws first. So Tier 6 and Sunwell take a
  smaller step: with two tiers back's gear the Warrior and Paladin don't clear Tier 6 and the Hunter not Sunwell,
  and every class is slower (Tier 6 casters 6 to 11 minutes against 5 to 6, Sunwell 3 to 20 against 2 to 3).
  Walling them properly needs a bigger gear step a tier for casters (health in their Tier 6 pieces, section 2's
  budget), not more enemy damage.
- Health was no help (the first tuning tried x1.1 to 1.8): the cat's heals scale with its own health, so a longer
  fight mostly makes every class slower, and Sunwell with more health stopped the casters with full Tier 6 gear
  first.
- Sunwell is the one zone of its tier, so its clear is short: 1.9 to 3.0 minutes with the tier before's gear (the
  Mage up to 5.2 on a bad seed), under the 3-minute aim for all but the Mage. Every Sunwell wall is Kil'jaeden (the
  final boss's x1.3 health).
- The walls tool now keeps a cat that loses three times on a zone's first stage in that zone (in the game it
  drops back to the zone before); two tiers back, that used to end the run with an error.

**After the review fixes**, for the record (the stronger budget, section 2, and wing finals without the final
boss's health, section 3). Full pool, best of seeds 1 and 2, then half the pool, seed 1:

| Class | Tier 4 | Tier 5 | Tier 6 | Tier 6.5 | Half: Tier 4 | Tier 5 | Tier 6 | Tier 6.5 |
|---|---|---|---|---|---|---|---|---|
| Warrior | 6.1 | 3.3 | 4.5 | 2.0 | 21.2 | 4.4 | 5.9 | 2.1 |
| Paladin | 6.5 | 5.2 | 6.4 | 2.7 | 8.3 | 4.8 | 6.7 | 2.9 |
| Hunter | 5.0 | 3.4 | 4.8 | 1.9 | 6.4 | 4.5 | 5.5 | 2.2 |
| Rogue | 4.7 | 3.2 | 4.4 | 1.9 | 6.8 | 3.6 | 4.8 | 2.0 |
| Priest | 6.8 | 3.9 | 5.1 | 2.0 | 7.5 | 4.2 | 5.7 | 2.3 |
| Shaman | 4.5 | 3.2 | 4.8 | 1.9 | 7.9 | 3.9 | 5.6 | 2.3 |
| Mage | 7.7 | 3.8 | 4.9 | 2.5 | 15.7 | 4.5 | 6.0 | 2.7 |
| Warlock | 7.3 | 4.0 | 5.7 | 2.3 | 8.5 | 4.4 | 5.7 | 2.4 |
| Druid | 14.2 | 4.5 | 6.4 | 2.7 | 8.9 | 6.5 | 7.1 | 3.3 |

- Spread with the full pool: Tier 5 1.4x, Tier 6 1.5x, Tier 6.5 1.4x (the critique's exit rule is 2.5x or less;
  before: 3.4x, 3.2x, 6.9x). Tier 4 is 2.4x to 3.2x (seed 3517: Druid 10.9 minutes, seed 11 above: 14.2): the
  Druid is the slowest class into Karazhan with Naxxramas gear (11 to 14 minutes, the lowest Power of the nine at Naxxramas, 5,841), Shaman the fastest (4.5). It clears every
  time; closing it needed a Druid change in the class pass (approved and done: Barkskin, section 4 and above).
- Half the pool: with seeds 1 and 2 (the review's check) 16 of 72 runs didn't clear; now Tiers 5 to 6.5 clear for
  every class on both seeds, in 2 to 7 minutes a tier. Tier 4 with half of the Naxxramas pool, seeds 1 to 3: 24
  of 27 clear (5 to 33 minutes). Seed 2 is a bad draw for casters (Priest Power 4,805 against 6,457 with the full
  pool, Shaman 4,996 against 6,900): Priest, Shaman and Warlock stop at Prince Malchezaar. That is a gear wall the
  weekly loot gets them over: the same cats with half of the Lower Halls' loot added (a couple of weeks of rolls on
  the bosses they can kill) clear all of Tier 4 in 6 to 7 minutes with no defeat (Priest 404 DPS, Shaman 354,
  Warlock 416).
- `test_raid_walls` now also runs half the pool (seed 1): every class clears every tier, each zone within 45
  minutes and the tier within 45.
- Without the tier just before's gear (`--behind 1`), Tier 5 with Naxxramas gear didn't clear for 5 of 9 classes
  (the rest in 13 to 65 minutes), but Tier 6 with Tier 4 gear cleared in 5 to 19 minutes and Sunwell with Tier 5
  gear in 2 to 5: the cat's health and armour grew faster than enemy damage. 2.0's tuning above closes it.

**Before the review fixes**, for the record (medians of seeds 1 to 3, full pool): Tier 4 4.6 to 13.5 minutes, Tier
5 3.6 to 12.1, Tier 6 5.7 to 18.5, Tier 6.5 3.0 to 20.6 (spreads 2.9x, 3.4x, 3.2x, 6.9x). Before the Hunter,
Rogue and Shaman additions to CP5, Hunter and Rogue didn't clear Tier 5 and 6 (100 to 160 defeats a zone), and
Shaman not Tier 6.5.

How the walls changed the design: casters' and fighters' budgets apart (one budget made Tier 4 caster gear weaker
than Naxxramas's); "damage and healing" counted once (it split caster budgets in two); Stamina read at full cost
(at two thirds, the low-armour fighters lost health with every tier); trinkets with effects only get their budget
as a main stat; the budget from the top of Naxxramas's loot, not its median (review). `tools/tests/test_raid_walls.py`
(about a minute alone) runs fixed seeds, seed 1 and seed 2 when seed 1 misses, so it reads the same every run: the
full pool (each tier within 20 minutes, each zone within 45), the Druid within 2x of the fastest class at Tier 4
and the fastest class at no tier, half the pool (each tier within 45), Tier 5 with Naxxramas's gear (seed 1: at
most 4 classes clear it within 45 minutes; seeds 1 to 12 give 2 or 3, no step factor 3 or 4) and the class pass at
Naxxramas (all clear, boss kills within 3x). Every limit has room against seeds 1 to 12 (the first tuning's test
sat exactly on seed 1's results in two places). Tier 6 and Sunwell with two tiers back's gear are printed, not
checked (above); `test_class_pass` checks the four step factors, that a boss of each Burning Crusade tier hits that
much harder with the same health, and that Classic raids are untouched.

## 6b. For the developer to decide (from the review)

- The three class changes beyond CP5 (Hunter, Rogue, Shaman, section 4) need your OK.
- Some class pass values apply at every rank, so levelling changes too: Feign Death 35%, the Voidwalker 30%, the
  Rogue's always-on 10% less damage, the Paladin and Shaman heal cuts, and now the Druid's Barkskin (learned at
  44; measured, section 4: no change in levelling kills or defeats).
- Physical classes get 25 to 45% more Power at 60 (`TCF.CLASS_DAMAGE`), which also moves expeditions and the
  leaderboard. (The Druid's Barkskin ward doesn't change Power.)
- Done after the review (approved): the Druid at Tier 4 (Barkskin, section 4: 10.9 to 6.8 minutes) and enemy
  damage a tier from Tier 5 on (section 6), retuned after an independent check to 1.10, 1.25, 1.25: a cat with
  half the tier before's gear clears every tier on every seed, and with Naxxramas gear Tier 5 doesn't clear for 6
  or 7 of 9 classes.
- For you to decide: Tier 6 with Tier 4's gear and Sunwell with Tier 5's still clear for most classes (6 to 8 and 8
  or 9 of 9), only slower. More enemy damage there stops the cats with half the tier before's pool first (section
  6: for the Shaman and some Warlock draws half of Tier 5's pool is no stronger than all of Tier 4's, and casters'
  Tier 6 pieces lose health). A real wall there needs casters' Tier 6 gear to keep its Stamina (a RaidData.lua
  regeneration), or a weaker half-pool rule (most seeds, not every seed). Tier 4's spread is 1.8x (the Shaman 4.8,
  the Mage 8.7 and the Warlock 8.4), with half the pool 2.2x, and seed 2's casters still stop at Prince Malchezaar
  with half the pool (weekly loot gets them over).

## 7. Saves

- New tiers are tiers 29 to 38, after Naxxramas (28): stage codes and saves keep their meaning.
- New fields, empty on old saves: `cd.raidWeek` (made on the first raid boss kill), `db.raidsCleared` (on the first
  new raid zone's clear), `cd.raidHoards` (on the first Hoard from a new raid; every Hoard already in a bag is a
  Classic one and holds Classic gear), `cd.raidSets` (the raid sets a cat has earned).
- A cat that has cleared Naxxramas walks into Karazhan the day 2.0 lands; Auto-advance takes it there.
- First kills taken before 2.0 stay taken.

## 8. Test tools

Boosts, group "Raids": open Tier 4 / 5 / 6 / 6.5 (the cat at that tier's first zone, every zone before it
cleared), gear of the tier before (its epics in the bag, then Equip best), weekly rolls again, next weekly roll
100%, Raider's Hoard clock full. "New week" starts every class's weekly rolls over (their misses stay).

## 9. Tests

`tools/tests/test_raids_data.py` (the data), `test_raids_loot.py` (the rules), `test_raids_saves.py` (old saves),
`test_class_pass.py` (the class pass, raid armour, Equip best for hybrids), `test_raid_walls.py` (the walls), plus
the existing tests updated for the new first-kill rule and the class pass numbers.

## 10. What the existing pages show

No new page, but the existing ones had to take the new zones:
- Adventure page: each raid has its cartoon scene (the 2.0 plan's samples, `tools/make_raid_backgrounds.py`;
  a raid's wings share it, the zone row's `bg` field); the "Next: ..." line says less when it would run into a
  long zone name. Looked at in Karazhan, Magtheridon's Lair, Black Temple and Sunwell. Review fixes, redrawn:
  Gruul's Lair (a firelit cave with the dragon bones of Gruul's kills, torches, spikes and chains, warmer and
  lighter), The Eye (the naaru keep adrift in the twisting nether: violet spires with blue crystals, floating
  stones, Kael's window), Sunwell Plateau (the shining well in a white and gold elven court with red-roofed
  spires and Eversong's golden trees; it read as the Ruins of Ahn'Qiraj before) and Black Temple (lighter fel
  green, so its thumbnail isn't black in the raid list).
- Zone tooltip: the first-kill rule, the raid's last boss, the weekly roll's chance and count, the tier's gear
  guide, and a first wing's clear without a Hoard.
- Compendium: each boss's tier set pieces are a list of their own ("Prince Malchezaar tokens"), and the zone
  list scrolls with the mouse wheel ("Scroll for more zones"): 40 rows no longer fit in its 31.
- The cat: 15 new shoulder icons have cartoon drawings (for the "icon armour" look; the outfit look is as
  before). Raid wands have their real damage schools for the bolt's colour.

## 11. Not in this chunk

Wrath of the Lich King, Stars, honing, Endless Assault, the armour formula's fix (before 2.1), What's new and
patch notes. (The plan's "14 backgrounds" were for TBC and Wrath together; the Burning Crusade's 8 are in, above.)

## 12. The Raids view (UI chunk, `UI_Raids.lua`)

A fourth view on the Adventure tab's switch row, after the fight: **Fight, Raids, Abilities, Expeditions** (UI.lua;
the four buttons share the 532 px row, 128.5 each, and the longest label with a count still fits). It is tab 13
(`win.TAB_RAIDS`), folded into the Adventure tab like Abilities and Expeditions, so tab numbers and saves keep their
meaning. Ways in: the switch row, `/tcf raids` (and `/tcf raid`), `TCF:OpenRaids(key)` (a raid's page). It opens on
the expansion the cat fights in (the Burning Crusade once it is past Naxxramas); another class starts on its own.
The compact window scales the same 560 x 475 page, as the other views.

**The overview** (the mockup `mock_overview.png`, built as drawn):
- Down the left, the 12 expansions (the one shown in gold with a glow and an arrow, the other open one in white:
  review fix, both were gold). Classic and The Burning Crusade can be picked, with "Raids cleared 4/8" (or
  "Opens after Naxxramas" before Tier 4); Wrath of the Lich King says "Comes in 2.1", the rest "Comes later" (the
  plan leaves the later drops open; `TCF.RAID_EXPANSIONS` has a `drop` field to fill in).
- Each raid a row: its background as a thumbnail (grey while locked), name, tier and item level at the top right,
  a status line, and a bar of bosses beaten with "3 / 4 bosses" on it. Status: "Cleared. Weekly loot: 4 of 12 left",
  "Your cat is here. Next: Kael'thas" (a gold border), "Next: Malchezaar. Weekly loot: 10 left", "Open. First boss:
  Hydross", "Opens after The Eye". Karazhan and Black Temple are one row each (their wings together).
- The gate is the clear of the zone before (Raids.lua), so a locked row says "Opens after <raid>", not an item
  level; the item level is the row's guide. The line under the title: "Your cat: item level 103. Next to open:
  Battle for Mount Hyjal, after The Eye."
- At the bottom: "Weekly loot: every boss's first kill each week rolls for a piece of gear. New week in 2 days
  7 hours." (the realm week, `TCF.QuestWeekKey`).
- Classic's rows: Molten Core (Tier 1), Onyxia (Tier 2), Ruins of Ahn'Qiraj (Tier 2.5, review fix: it had none),
  Blackwing Lair (Tier 2), Temple of Ahn'Qiraj (Tier 2.5), Naxxramas (Tier 3); item level is the median of each
  raid's epics (Onyxia has no gear in our data, so her row shows her enemies' level and "No weekly loot here",
  and her kill isn't marked rolled: review fix, it said "0 of 1 left"). Zul'Gurub stays hidden.

**A raid** (click its row; the mockup `mock_detail.png`):
- Title, "Fight here" (the next boss's stage, or a cleared raid's start; the cat starts fighting and the fight shows)
  and "Back to raids". The line under it: tier, item level, bosses and wings, enemy level, the cat's item level.
- The raid's scene with this week's loot over it: "This week: 3 of 4 bosses still have a loot roll", a bar of rolls
  used, the next roll's chance ("Next roll: 55%, up from 25% after 2 rolls with no piece." or "Each roll is 25%,
  and 15% more after each roll with no piece."), and the first-kill rule ("First kill of Kael'thas: a piece of gear
  and a Raider's Hoard."; review fix: it said "its loot" of named bosses) or, once cleared, the Hoard clock (8 to 10 hours; Classic 3 to 4).
- The bosses in order: a mark (rolled, roll ready, nothing left for the class, on its way, not beaten, locked), the
  name, this week's state ("Rolled this week: Phoenix-Ring of Rebirth", the piece named), and its loot for the class:
  smart loot first (what the weekly roll can give, tokens shown as the class's own set piece), then pieces the cat has
  (ticked, dimmed). Up to 7 pieces a boss when the list has 6 bosses or fewer, else 5. A boss row sends the cat to
  that boss. Tooltips: the boss's first-kill reward and weekly chance; each piece's full tooltip, its token, and
  shift-click to try it on.
- More than 9 bosses (Karazhan's 12): one wing at a time, with a button for each wing ("Lower Halls 6/6"), opening on
  the wing of the next boss. Black Temple's 9 fit in one list, its wings marked by a gold line.
- To show which piece a weekly roll gave, `TCF:RaidWeeklyRoll` now keeps it in `cd.raidWeek.got` (stage code to item
  id, emptied with the week; an old save gets an empty table).

**The raid set panel.** Every Burning Crusade raid has its cosmetic set (`TCF:RaidSetFor(raidKey)`, merged from
feat/raid-sets): a box at the scene's right shows its name, how many pieces you have, the pieces, and "Try on" (the
whole set on the cat in the character column, moving as it does: `TCF:CompendiumPreviewSet`); its tooltip says
whether this cat has earned it ("This cat has earned it." or "This cat earns it with its first clear."). A Classic
raid has no box and the lines use the full width.

**Also changed:** the Adventure guide (Help) names the four views and has the 2.0 first-kill rule for raids (it
still said "two pieces"); `/tcf` help lines name raids; the round Adventure button's tooltip says raids.

**Looked at** (rendered with promo/renderer, full and compact): the Burning Crusade overview with a cat in The Eye,
Classic part way and before Molten Core, The Eye, Karazhan (both wings), Black Temple locked with and without the raid
set, Karazhan compact, the overview compact, the fight page's four buttons.

**Tests:** `tools/tests/test_raids_view.py` (the data for a fresh cat and one in The Eye, weekly rolls and the named
piece, wings, a locked raid, Fight here and boss rows, tooltips, the set hook, every raid's page inside the page,
486 texts inside their boxes, `/tcf raids`, compact, a class switch, an old save); `test_exped_adventure.py` now
expects four views, and the harness's leaderboard section and `test_casino.py` 13 tab names (Raids is tab 13, after
Settings). The full harness exits 0 with seed 7 (185 sections, no missing textures).

## 13. Raid sets (cosmetic): one animated set per Burning Crusade raid

Branch `feat/raid-sets`. Eight cosmetic sets, one per Burning Crusade raid, in the cartoon style of the dungeon
sets, each with a big animated showpiece the way Onyxia's Brood has its flying whelps. Pieces are cosmetic only
(no stats, no gear, nothing to sell for TapCoins beyond any cosmetic).

### How a cat earns one
- The whole set at once, the first time **that cat** clears the raid's last boss in Adventure (like the dungeon
  sets: given once per class cat). `TCF:GrantRaidSet(key)` in `CosmeticSets.lua`, `key` the raid's key
  (`kara`, `gruul`, `mag`, `ssc`, `tk`, `hyjal`, `bt`, `swp`) or the set's own key.
- **Hook for the raid engine:** a zone in `TCF.TIERS` with `raidSet = "<raid key>"` gives the set when its final
  boss dies for the first time on that cat (`Adventure.lua TCF:AdvMobKilled`, next to the first-clear coins).
  A big raid split into wings: put `raidSet` only on the wing that holds the raid's last boss
  (Karazhan's Prince Malchezaar, Black Temple's Illidan, ...). The engine can also call
  `TCF:GrantRaidSet(key)` itself; a second call does nothing.
- Once per cat: each class cat notes it in `classData[class].raidSets[key]` (a new field, empty in old saves,
  created on first use). Later clears, or a piece the cat lost, never give it again; its pieces also go in the
  cat's kept set pieces (`setKeep`, `Core.lua TCF:InitOwned`), so an older version can't take them away.
- The moment: chat "You cleared Karazhan: <pieces>" (`TCF:Print(msg, true)`), the big notice over the cat
  ("You unlocked the Medivh's Haunt set") with the aura behind it, the reward box ("You cleared Karazhan", the cat
  wearing the set, "Wear the set"), the achievement sound. `opts.quiet` skips the box.
- Never from anything else: not an Adventure boss drop (`TCF.BOSS_COSMETICS` doesn't list them), not chests, the
  shop, the Faire or a real WoW kill.

### Where players see it
- Compendium and the Appearance try-on tooltip (`TCF:HowToGet` > `TCF:CosmeticSetLines`):
  "Clear Karazhan in Adventure: each cat gets the whole set on its first clear" and
  "Medivh's Haunt set (0/5), cosmetic only: crown, shoulders, curtains, staff, aura" (owned pieces in green).
- Item Sets list: tagged with the raid ("Kara", "Gruul", "Mag", "SSC", "Eye", "Hyjal", "BT", "Sunwell") and labelled
  "Raid"; its tooltip says "Clear Karazhan in Adventure and the whole set is yours at once. Each cat earns its own
  with its first clear."
- Before the raid engine merges, the sets already show in the Compendium with that line.

### The sets
| Raid (key) | Set | Pieces | Showpiece animation |
|---|---|---|---|
| Karazhan (`kara`) | Medivh's Haunt | Crown of the King's Gambit (chess-piece crown), Rook Tower Pauldrons, Opera Hall Curtains, Staff of the Last Guardian, Medivh's Floating Library | four spellbooks flap round the cat (front and behind), two tower ghosts drift the other way, ghostly wisps rise; the crown's gems breathe, the curtains' tassels sway, wisps curl round the staff's orb |
| Gruul's Lair (`gruul`) | Dragonkiller's Might | Crown of the Dragonkiller (ogre bone crown, tusks, a dragon skull), Maulgar's Spiked Spaulders, Gronn-Hide Mantle, Fist of the Dragonkiller, Ground Slam | a huge stone fist on a bone haft swings over the right paw (speed lines on the big swing); the floor cracks with an ember glow, stone and crystal spikes burst up in turn, pebbles fall from the roof, dust drifts |
| Magtheridon's Lair (`mag`) | Pit Lord's Shackles | Horns of the Pit Lord, Shackled Pauldrons, Chains of Hellfire, Manticron Cube, Manticron Circle | four Manticron cubes circle the cat low (in front of its paws, behind its body) turning over and trailing fel sparks, over a ring of green fel fire; fel fire licks up the chains, fel lightning crackles over the held cube |
| Serpentshrine Cavern (`ssc`) | Vashj's Tide | Crown of the Naga Queen, Coilfang Scale Spaulders, Coils of the Serpent Queen, Trident of the Tidal Queen, The Lurker Below | a little Lurker swims round the cat, tail swishing, now and then blowing a water spout; water rings ripple out from the feet, bubbles rise; the naga coils sway, sea water spins round the trident |
| Tempest Keep (`tk`) | Sun King's Phoenix | Crown of the Sun King, Mantle of the Sunstrider, Wings of Al'ar, Blade of the Sun King, Al'ar's Flight | Al'ar circles the cat trailing embers and bursting into flame now and then, in a sun-gold halo; Kael'thas' three verdant spheres circle the crown; the phoenix-fire wings beat; the blade burns |
| Mount Hyjal (`hyjal`) | Nordrassil's Vigil | Crown of Nordrassil, Ancient Bark Pauldrons, Cloak of the World Tree, Doomfire Brand, Embrace of the World Tree | six World Tree leaves whirl round the cat, tumbling (gold on one side, green on the other), wisps rise, Archimonde's green doomfire flickers at the feet; leaves drift down from the cloak |
| Black Temple (`bt`) | The Betrayer's Wings | Horns of the Betrayer, Illidari Spiked Pauldrons, Wings of the Betrayer, Warglaive of Azzinoth, Warglaive of Azzinoth (off hand), Flames of Azzinoth | Illidan's demon wings beat slowly behind the cat, black and violet with glowing fel-green edges and veins; fel fire licks the twin warglaives; green fel fire round the feet |
| Sunwell Plateau (`swp`) | Light of the Sunwell | Crown of the Sunwell, Naaru Crystal Spaulders, Halo of M'uru, Thori'dal, the Stars' Fury, Kalecgos' Flight | Kalecgos, a little blue dragon, circles the cat trailing arcane sparkles and breathing puffs of frost, while the Sunwell's golden light rises; the halo's crystals catch the light |

Every piece names one of its raid's real bosses (the helm the last boss) as flavour, from the Dungeon Journal
list kept in each set (`raidBosses`).

### Art pipeline
- One file per set in `tools/sets/` (`karazhan.py`, `gruuls_lair.py`, `magtheridons_lair.py`,
  `serpentshrine_cavern.py`, `tempest_keep.py`, `mount_hyjal.py`, `black_temple.py`, `sunwell_plateau.py`),
  shared helpers in `tools/raidsetlib.py` (glows, gradients, flames, chains, orbit maths). Run a file to rebuild
  its `Art/v/k_<key>_*.tga`, `Art/<art>.tga` and `Sets/<Name>.lua`; the global art build reruns them too.
  `tools/setlib.py` learned `advRaid`, `raidName`, `short` and `raidBosses`.
- Contact sheet per set: `python3 tools/raidset_sheet.py tools/sets/<set>.py <out>` (ten frames of the
  showpiece's lap, every class's fur, 64/90/120 px cats, animations off, each piece alone).
- Textures are powers of two (catcanvas pads them); drawings stay in the canvas or at most 64 units past it
  (like Molten Core's crown flames, the cat's views fit such a look), orbit fliers at most 32 past it on big
  and small cats; at most 6 layers a piece, 8 particles a layer, 4 flipbook frames, a whole set at most
  60 animated textures and 24 layers.

### Tests
`tools/tests/test_raid_sets.py`: the 8 sets and their raids, 5 or 6 cosmetic pieces with a helm and an aura and a
showpiece, every drawing, animation frame and sprite present, power-of-two textures, the canvas, the budget, a
lap of every orbit on a 300 px and a 64 px cat, each whole set worn (and on a 64 px cat, and with animations off),
the source lines in the Compendium (every piece listed), the Appearance tooltip, the Item Sets tag and tooltip,
never a drop, chest or shop roll, the grant once per cat (box, chat, notice, kept pieces), another cat's own grant,
the Adventure hook on a zone marked `raidSet`, kept pieces coming back after an older version, and the test boosts
("Raid sets" group: every one, the next one with the box, take them all away). `test_art.py`, `test_art_sets.py`
and `test_art_review.py` know the new kind of set.

### Review fixes (art)
- The fliers (the Lurker, Al'ar, Kalecgos, Magtheridon's cubes) crossed the cat's belly or cheek in several frames.
  They now fly low round the cat: in front of its paws and feet on the near half, behind its body on the far
  half (orbit centres 372 to 404 of the 512 canvas, inside it on 300 px and 64 px cats: `test_raid_sets` flies a
  lap). Al'ar is drawn a little smaller (0.62) so it fits that low.
- Magtheridon's cubes were small and dark: four bigger ones (21 instead of 16), in lighter, fel-lit iron with a
  stronger glow.
- Black Temple's wing beat was barely visible: it beats deeper (down past the rest pose, then fully up) and a
  little faster (5 frames a second).
- At 64 px every set read as a blob of glow: a raid set's additive glows show at 30% (the glow behind the whole
  cat) or 45% (the rest) on cats under 90 px (`CatAnim.lua` `smallA`, set by `tools/setlib.py` for every advRaid
  set), and its aura's base glow at half (`Cat.lua`).
- Not changed: the art's size. The sets add 3.3 MB on disk (the test checks 185 textures; 144 of them are the drawings
  and frames), about 250 to 675 KB a set against Molten Core's 293 KB; only the worn set's textures are
  loaded, and its animated layers mostly reuse a few small shared sprites (embers, sparks, glows). Magtheridon's
  circle went from five cubes to four.
- Looked at: every set's contact sheet (`tools/raidset_sheet.py`), the laps of the four flier sets frame by frame.

### For the developer to check in game
- The reward box and the notice the first time a zone marked `raidSet` is cleared (after the engine merges).
- The orbiting showpieces at the window's small and large sizes and in the compact window.
- Icons used (all present in the client's icon list): INV_Crown_01, INV_Crown_02, INV_Shoulder_22,
  INV_Shoulder_23, INV_Shoulder_29, INV_Misc_Cape_11, INV_Misc_Cape_18, INV_Misc_Cape_20, INV_Staff_13,
  INV_Staff_53, INV_Misc_Book_09, INV_Helmet_58, INV_Gauntlets_29, Ability_Warrior_Shockwave,
  Spell_Shadow_Metamorphosis, Spell_Fire_FelFire, INV_Misc_Orb_05, Spell_Shadow_SealOfKings,
  INV_Misc_Gem_Pearl_04, Ability_Hunter_Pet_Dragonhawk, INV_Spear_04, INV_Misc_Fish_35, Spell_Fire_Burnout,
  INV_Sword_62, Ability_Mount_Drake_Red, INV_Misc_Branch_01, Spell_Nature_Tranquility, Ability_Rogue_ShadowDance,
  INV_Weapon_Glave_01, Spell_Holy_Divinespirit, INV_Weapon_Shortblade_25, Ability_Mount_Drake_Blue.

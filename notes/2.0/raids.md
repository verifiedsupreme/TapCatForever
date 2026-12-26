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
| Files | `RaidData.lua` (109 KB, generated), `Raids.lua` (the rules), `tools/make_raid_gear.py` (the generator), `tools/raid_walls.py` (the walls), `tools/make_raid_backgrounds.py` (the 8 raid scenes), `tools/add_vector_items.py` (the 15 new shoulder drawings) |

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
1.085 health and 1.065 damage a level past 60, so a tier is about x1.23 health and x1.17 damage. The armour
formula is unchanged for 2.0 (the walls below stay well under its 75% cap; it needs its fix before 2.1).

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
Naxxramas's (the data test checks the medians, casters and fighters apart).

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
| | Gruul the Dragonkiller | 1918 Fozruk (a mountain giant) |
| Magtheridon's Lair | Magtheridon | 123516 a pit lord |
| Serpentshrine Cavern | Hydross the Unstable | 5489 Hydrospawn (a water elemental) |
| | The Lurker Below | 995 Deep Sea Threshadon |
| | Leotheras the Blind | 7570 a demon hunter |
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
| | Teron Gorefiend | 10729 Baron Rivendare (a mounted death knight) |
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
| | Kil'jaeden | 122332 a doom lord, huge |

The ones most worth a look: the modern displays with no Classic creature on them (130116, 116167, 123516,
123512, 124018, 141192, 148895, 139378, 145226, 122332, 17576, 16981, 126717); if one shows nothing, the safe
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
  TapCoins and no Hoard, the second wing the Hoard. First kills taken before 2.0 stay taken.
- **Weekly loot, every raid.** Each boss's first kill of the realm week (`TCF.QuestWeekKey`) rolls 25%, plus 15% for
  each miss in a row (a sure piece after 5 misses), for a piece of its loot. A hit resets the misses; the misses
  carry over the reset (it is bad luck protection, not a weekly counter). A boss with nothing left for the class
  doesn't roll and counts as no miss. Saved per class in `cd.raidWeek = { week, rolled = { [stage code] = true },
  misses }`. The Adventure log says each roll's result; the zone tooltip says the chance and how many bosses have
  rolled this week.
- **Smart loot.** Raid loot for a class: usable, its own armour type (cloaks for everyone), never a piece it has.
  A token becomes the class's set piece. Used by first kills, weekly rolls, repeat kills and Raider's Hoards in
  the new tiers.
- **Raider's Hoard.** The clock in the new tiers is 8 hours of raid fighting, then a growing chance over 2 more
  (Classic raids keep 3 + 1). A Hoard holds an epic of the cat's current tier (once Tier 4 is open; before that
  the Classic raids it has reached, as before).
- **Heroic Cache and Strongbox at 60.** Their epics (and a Legendary roll's raid epic) come from the tier before the
  cat's current one: Classic raids while it is in Tier 4, Tier 4 in Tier 5, and so on.
- **Repeat kills** in the new tiers: each piece 1 in 5,000 (Classic bosses keep their table).
- **TapCoins.** A new raid zone's first clear pays a flat 1,000 TapCoins (another class 250; `db.raidsCleared`),
  not the growing zone bonus. New raid gear sells as if it were item level 92 (184 TapCoins an epic, Naxxramas's
  price); honing will use it later. Budget: 10 zones, 10,000 TapCoins for the account's first cat over the whole
  2.0 ladder (casual about 12 weeks: about 1.5% of a casual week each week), and weekly pieces and Hoards sold at
  184 (about 4 to 6 a week: about 1.5 to 2%), so about 3 to 3.5% of a casual week, inside the 5%.
- **Class achievements.** "Clear every Adventure raid" keeps the Classic raids (earned ones stay earned; new raid
  achievements come with the raid view).

## 4. The class pass

The plan's CP5 (14 changes), with three more found by the tier walls (Hunter, Rogue, Shaman: the classes that
fell behind past Naxxramas). All in `Abilities.lua` `TCF.CLASS_PASS`, `Gear.lua` `TCF.CLASS_DAMAGE` and
`Raids.lua` `TCF.RAID.ARMOR_THROUGH`.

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
| Druid | 2.7 min (3/3); 47 kills; 3 defeats; 402 DPS | 2.6 min (3/3); 46 kills; 5 defeats; 415 DPS |
| **Spread** | **boss kills 5 to 66 (13x); the Hunter never clears** | **36 to 71 (2.0x); all clear** |

The "before" column matches the plan's table to the decimal (the same code and method). Shaman stays the strongest
with full gear (a watch item from the plan); its DPS also rose because Equip best now finds its melee set
(section 5).

## 5. Equip best for hybrids

A Shaman or Druid fights with spells or in melee, whichever its gear makes stronger. Equip best changed one piece
at a time, and one melee piece among caster gear raises nothing (the cat still casts), so a hybrid stayed in the
way it started as the numbers grew. Now, for a hybrid, Equip best first builds both whole sets from the bag (the
best caster set and the best melee set, each grown piece by piece with that way of fighting forced, `Gear.lua`
`bestRoleSet`), starts from whichever gives more Power, then goes on piece by piece as before. "Sell junk" waits
for it too (`TCF:EquipBestWaiting`).

## 6. Tier walls (`tools/raid_walls.py tiers`)

A level 60 cat with the best of the gear of the raids before the tier (Tier 4: every Classic raid's epics up to
Naxxramas; Tier 5: those and Tier 4's; ...; smart loot's armour types for the new tiers; Uncommon and Rare gear
50 to 60; the tier set pieces of the tokens of those raids), every ability at its level 60 rank, runs each zone of
the tier by hand. Minutes to clear the whole tier (each zone's first clear added up), medians of seeds 1 to 3,
how many seeds cleared, then each seed:

| Class | Tier 4 | Tier 5 | Tier 6 | Tier 6.5 |
|---|---|---|---|---|
| Warrior | 7.8 (3/3) 8/7/8 | 11.3 (3/3) 18/11/10 | 10.6 (3/3) 16/11/8 | 3.9 (3/3) 4/4/4 |
| Paladin | 6.8 (3/3) 7/7/7 | 12.1 (3/3) 12/12/9 | 8.5 (3/3) 9/10/8 | 3.3 (3/3) 3/3/3 |
| Hunter | 5.1 (3/3) 6/5/5 | 9.5 (3/3) 9/7/14 | 18.5 (3/3) 14/19/18 | 3.3 (3/3) 3/3/4 |
| Rogue | 5.2 (3/3) 5/6/5 | 11.8 (3/3) 12/6/12 | 8.0 (3/3) 8/7/10 | 4.6 (3/3) 5/5/4 |
| Priest | 7.6 (3/3) 8/7/8 | 4.4 (3/3) 4/4/4 | 6.1 (3/3) 6/6/6 | 3.0 (3/3) 3/3/3 |
| Shaman | 4.6 (3/3) 5/5/6 | 3.6 (3/3) 4/4/4 | 5.7 (3/3) 5/6/6 | 14.2 (2/3) 14/11/x |
| Mage | 11.1 (3/3) 11/11/13 | 8.6 (3/3) 9/7/9 | 6.8 (3/3) 6/7/7 | 5.2 (3/3) 5/7/5 |
| Warlock | 8.0 (3/3) 7/10/8 | 4.8 (3/3) 5/5/5 | 6.7 (3/3) 7/6/7 | 3.1 (3/3) 4/3/3 |
| Druid | 13.5 (3/3) 13/11/16 | 8.3 (3/3) 8/15/7 | 8.0 (3/3) 7/8/8 | 20.6 (3/3) 21/32/11 |

Every class clears every tier with the gear before it, mostly in 3 to 20 minutes (the Tier 4 column is four zones
and 15 bosses). Spread of the medians: Tier 4 2.9x, Tier 5 3.4x, Tier 6 3.2x, Tier 6.5 6.9x. Watch items: Sunwell
with Tier 6 gear is hardest for the two hybrids (Kil'jaeden, the ladder's last boss, at level 90 with the final
boss's extra health; one Shaman seed doesn't clear in 45 minutes), which is fine for the end of the ladder (the
first five Sunwell bosses give weekly loot first). Before the Hunter, Rogue and Shaman additions to CP5, Hunter
and Rogue didn't clear Tier 5 and 6 (100 to 160 defeats a zone), and Shaman not Tier 6.5.

How the walls changed the design: casters' and fighters' budgets apart (one budget made Tier 4 caster gear weaker
than Naxxramas's); "damage and healing" counted once (it split caster budgets in two); Stamina read at full cost
(at two thirds, the low-armour fighters lost health with every tier); trinkets with effects only get their budget
as a main stat. `tools/tests/test_raid_walls.py` runs the best of seeds 1 and 2 (each tier within 30 minutes, each
zone within 45) and the class pass at Naxxramas (all clear, boss kills within 3x).

## 7. Saves

- New tiers are tiers 29 to 38, after Naxxramas (28): stage codes and saves keep their meaning.
- New fields, empty on old saves: `cd.raidWeek` (made on the first raid boss kill), `db.raidsCleared` (on the first
  new raid zone's clear).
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
  long zone name. Looked at in Karazhan, Magtheridon's Lair, Black Temple and Sunwell.
- Zone tooltip: the first-kill rule, the raid's last boss, the weekly roll's chance and count, the tier's gear
  guide, and a first wing's clear without a Hoard.
- Compendium: each boss's tier set pieces are a list of their own ("Prince Malchezaar tokens"), and the zone
  list scrolls with the mouse wheel ("Scroll for more zones"): 40 rows no longer fit in its 31.
- The cat: 15 new shoulder icons have cartoon drawings (for the "icon armour" look; the outfit look is as
  before). Raid wands have their real damage schools for the bolt's colour.

## 11. Not in this chunk

The new raid sets with their animations (feat/raid-sets: the Raids view already shows them once merged, section
12), Wrath of the Lich King, Stars, honing, Endless Assault, the armour formula's fix (before 2.1), What's new and
patch notes. (The plan's "14 backgrounds" were for TBC and Wrath together; the Burning Crusade's 8 are in, above.)

## 12. The Raids view (UI chunk, `UI_Raids.lua`)

A fourth view on the Adventure tab's switch row, after the fight: **Fight, Raids, Abilities, Expeditions** (UI.lua;
the four buttons share the 532 px row, 128.5 each, and the longest label with a count still fits). It is tab 13
(`win.TAB_RAIDS`), folded into the Adventure tab like Abilities and Expeditions, so tab numbers and saves keep their
meaning. Ways in: the switch row, `/tcf raids` (and `/tcf raid`), `TCF:OpenRaids(key)` (a raid's page). It opens on
the expansion the cat fights in (the Burning Crusade once it is past Naxxramas); another class starts on its own.
The compact window scales the same 560 x 475 page, as the other views.

**The overview** (the mockup `mock_overview.png`, built as drawn):
- Down the left, the 12 expansions. Classic and The Burning Crusade can be picked, with "Raids cleared 4/8" (or
  "Opens after Naxxramas" before Tier 4); Wrath of the Lich King says "Comes in 2.1", the rest "Comes later" (the
  plan leaves the later drops open; `TCF.RAID_EXPANSIONS` has a `drop` field to fill in).
- Each raid a row: its background as a thumbnail (grey while locked), name, tier and item level at the top right,
  a status line, and a bar of bosses beaten with "3 / 4 bosses" on it. Status: "Cleared. Weekly loot: 4 of 12 left",
  "Your cat is here. Next: Kael'thas" (a gold border), "Next: Malchezaar. Weekly loot: 10 left", "Open. First boss:
  Hydross", "Opens after The Eye". Karazhan and Black Temple are one row each (their wings together).
- The gate is the clear of the zone before (Raids.lua), so a locked row says "Opens after <raid>", not an item
  level; the item level is the row's guide. The line under the title: "Your cat: item level 103. Next to open:
  Battle for Mount Hyjal, after The Eye."
- At the bottom: "Weekly loot: every boss's first kill each week rolls for a piece of its loot. New week in 2 days
  7 hours." (the realm week, `TCF.QuestWeekKey`).
- Classic's rows: Molten Core (Tier 1), Onyxia (Tier 2), Ruins of Ahn'Qiraj (no tier), Blackwing Lair (Tier 2),
  Temple of Ahn'Qiraj (Tier 2.5), Naxxramas (Tier 3); item level is the median of each raid's epics (Onyxia has no
  gear in our data, so her row shows her enemies' level). Zul'Gurub stays hidden.

**A raid** (click its row; the mockup `mock_detail.png`):
- Title, "Fight here" (the next boss's stage, or a cleared raid's start; the cat starts fighting and the fight shows)
  and "Back to raids". The line under it: tier, item level, bosses and wings, enemy level, the cat's item level.
- The raid's scene with this week's loot over it: "This week: 3 of 4 bosses still have a loot roll", a bar of rolls
  used, the next roll's chance ("Next roll: 55%, up from 25% after 2 rolls with no piece." or "Each roll is 25%,
  and 15% more after each roll with no piece."), and the first-kill rule ("First kill: Kael'thas gives a piece of its
  loot and a Raider's Hoard.") or, once cleared, the Hoard clock (8 to 10 hours; Classic 3 to 4).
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

**The raid set hook.** When the raid has a cosmetic set (`TCF:RaidSetFor(raidKey)`, from feat/raid-sets), a box at
the scene's right shows its name, how many pieces the cat has, the six pieces, and "Try on" (the whole set on the
cat in the character column, moving as it does: `TCF:CompendiumPreviewSet`). Without it (this branch alone) there is
no box and the lines use the full width. Checked with feat/raid-sets applied to a scratch copy: The Betrayer's Wings
on Black Temple and Sun King's Phoenix on The Eye show.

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
| Magtheridon's Lair (`mag`) | Pit Lord's Shackles | Horns of the Pit Lord, Shackled Pauldrons, Chains of Hellfire, Manticron Cube, Manticron Circle | five Manticron cubes circle the cat turning over and trailing fel sparks, over a ring of green fel fire; fel fire licks up the chains, fel lightning crackles over the held cube |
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

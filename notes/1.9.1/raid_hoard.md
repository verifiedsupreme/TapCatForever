# 1.9.1: a Raider's Hoard for every real raid boss

You asked: "also make sure we're getting raider horde when we kill raid boss like we're supoosed to. raid
bosses should drop those always". You chose real WoW kills only: every real raid boss kill gives a Raider's Hoard,
once per boss per weekly lockout per character. Adventure is unchanged.

## What was wrong

Since 1.7.12 a real raid gave no chest at all: finishing a run gave looks only (Dungeons.lua, the comment
above `DUNGEON_CHEST_TEXT`), and the Raider's Hoard came only from Adventure raids and raid expeditions.
Killing Onyxia (live in WoW: Forever now) gave Onyxia's Brood and 30 TapCoins, but no Hoard.

## What it does now

- `ENCOUNTER_END` with success 1, inside a raid instance (`IsInInstance` type "raid"), calls
  `TCF:RaidHoardKill` (Dungeons.lua), right after the boss's TapCoins and Onyxia's Brood.
- Any boss counts, not only a raid's last one, and a raid boss this version doesn't list (WoW: Forever's
  own raids, when they come) counts too.
- The boss is told by its encounter ID, else the NPC ID of its boss unit (any language), else its
  English name. All three find the same entry in `TCF.RAID_HOARD_BOSSES` (every Classic raid boss:
  Onyxia, Molten Core, Blackwing Lair, Zul'Gurub, both Ahn'Qirajs, Naxxramas, with their encounter IDs
  and boss NPC IDs; the raids' last bosses are also in `TCF.DUNGEON_FINAL_BOSSES`, Onyxia is 10184).
  Please check the IDs: the encounter IDs of Onyxia, Ragnaros, Hakkar, Ossirian, Nefarian, C'Thun and
  Kel'Thuzad, and the NPC IDs of those last bosses, match what the code already had; the rest were
  written from memory. A wrong encounter ID only mislabels the boss in chat. A wrong NPC ID only matters
  when the encounter ID is hidden, and then at worst two bosses share one Hoard that week.
- An unlisted boss is saved under its encounter ID and its name. The name key keeps letters of any
  alphabet (Russian, Chinese and so on), so two unlisted bosses never share one key; a name with no
  letters at all is treated as hidden. With the ID and name hidden it is saved under the NPC seen in the
  fight; with everything hidden, under the raid plus a number, so each hidden boss that week still pays
  its own (a kill within 2 minutes of any Hoard is taken as the same kill seen again).
- If this character has had no Hoard from that boss since the realm's weekly reset (`lastWeeklyReset`,
  the helper the raids' rare skins already use, read on the realm's clock), it gets one:
  `AwardChest("raid", <boss name>, true)`. Chat: "Onyxia: you earned a Raider's Hoard (level 60). Open it
  from your Treasure Bag." It is said even with chat messages off, like Onyxia's Brood.
- Saved per character in `chars[name].raidHoards = { [boss key] = time paid }` (keys like "e1084").
  Entries older than 8 days, dated more than a day ahead (a clock that was wrong), or that aren't a
  time, are dropped whenever it is read.
- A second kill of the same boss that week pays nothing and says: "You already got a Raider's Hoard from
  Onyxia this week on this character. The next one comes after the weekly reset."

Guards: a wipe (success 0) is no kill; a boss in a dungeon (party instance) pays nothing, even a raid
boss's encounter ID; a second `ENCOUNTER_END` for the same kill, or one seen again after a /reload, pays
nothing and says nothing (within 2 minutes of the payment, even when the weekly reset falls in between);
a /reload mid-fight still pays the kill; with the ID, name and NPC all hidden, a second event within 2
minutes is the same kill. The group finder's
completion (`LFG_COMPLETION_REWARD`) is not a boss kill and pays no Hoard. Classic raids have no group
finder anyway.

Known limit: the game sends `ENCOUNTER_END` only to raid members inside the instance. Someone who died,
released and ran out before the kill gets no event, so no Hoard, the same as with the boss's loot. Dead
players who stay inside (the usual way, waiting for a res) are paid.

## Player text changed

- Dungeons.lua `TCF.DUNGEON_CHEST_TEXT` (banner tooltip): adds "Every boss you defeat in a real raid gives
  a Raider's Hoard, once a week for each boss on each character."
- UI_DungeonBanner.lua, in a raid. Tooltip: "Every boss here gives you a Raider's Hoard, once a week for
  each boss on each character." then "Raider's Hoards still waiting this week: Lucifron, Gehennas, ..." or
  "You have this week's Raider's Hoard from every boss here. More after the weekly reset." Banner, third
  line: "Raider's Hoards this week: 1/1." (after "Bosses this run: N." it shortens to "Hoards this week: 1/1."
  when the line would be too long).
- UI.lua, Treasure Bag "Comes from:" (`CHEST_BAG_TEXT.raid`): "Real WoW raid bosses (each one once a
  week), Adventure raids, raid expeditions".
- UI.lua, the Shop's Bag tooltip (`CHEST_SOURCES`): "Raider's Hoard: every raid boss you defeat in real
  WoW (once a week for each boss, on each character), raid bosses and first raid clears in Adventure,
  raid expeditions. Never sold."
- UI_Shop.lua, Free chests: "Real WoW dungeons give looks instead: their cosmetic set and companion cat."
  is now "Real WoW dungeons give looks: their cosmetic set and companion cat. Real raid bosses give a
  Raider's Hoard once a week."
- Compendium.lua, a Legendary's sources: "Raider's Hoards come from raids: real raid bosses in WoW (each
  one once a week), raid bosses and first clears in Adventure, and raid expeditions".
- Compendium.lua, Real Dungeons page hint: "Each real boss has its own drops: last bosses a set and
  companion, raid bosses a Raider's Hoard." RealDungeons.lua, a raid row's tooltip adds "Every boss here also
  gives a Raider's Hoard, once a week for each boss on each character."
- UI_AdventureInfo.lua, Help (rewards page), last line adds: "Outside Adventure, every raid boss you
  defeat in real WoW gives a Raider's Hoard once a week."
- Comments: RealBosses.lua (no more "WoW: Forever has no raids yet"), Dungeons.lua, Data.lua.

## Test mode

- "Onyxia's Brood and Raider's Hoard: a real Onyxia kill" (`onyxiakill`) now pays this week's Hoard too.
- New: "Raider's Hoards: every raid boss gives one again this week" (`raidhoardreset`).
- "New week" clears the lockouts too (`RegisterTestWeekReset("raidhoards")`).

## Tests

tools/tests/test_raid_hoard.py: Onyxia pays one; a wipe nothing; a double `ENCOUNTER_END` once; the same
week nothing (by ID, NPC ID or name); a second before the reset nothing, after it again; Lucifron,
Ragnaros (NPC ID alone), an unlisted boss, a hidden boss each their own; two unlisted bosses with
Russian names each their own; two fully hidden bosses each their own; Lucifron by NPC ID with a hidden ID
and later by ID is one boss; a double event across the weekly reset pays once; a lockout dated in the
future is dropped; dungeons, outside instances and
the group finder nothing; another character its own; a /reload after the kill nothing new, mid-fight
pays; old saves (no lockouts, a broken lockout table, the 1.8.0 test build's save); the boosts; the texts.

## For players

Every boss you defeat in a real WoW raid, Onyxia included, now gives a Raider's Hoard, once a week for each
boss on each character.

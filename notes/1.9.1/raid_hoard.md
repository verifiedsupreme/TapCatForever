# 1.9.1 every raid boss drops a Raider's Hoard

The developer's note: "make sure we're getting raider horde when we kill raid boss like we're supposed to. raid
bosses should drop those always". Until now they did not: only a raid's first clear always gave a Hoard. A raid
boss's first kill gave one 20% of the time, and every other raid boss kill only dropped one on the fighting-time
clock (nothing for the first 3 hours of raid fighting, then a chance that grew over the next hour), so most raid
boss kills dropped nothing.

## For players
**Every raid boss drops a Raider's Hoard.** In Adventure, every kill of a raid boss now gives a Raider's Hoard:
the first kill, every kill after it, and while farming. A raid's first clear still gives its Hoard too (one for
that kill, not two). Zones and dungeons are unchanged: their bosses still drop Prize Tickets on the fighting
clock.

(Short What's new line: "Every raid boss in Adventure now drops a Raider's Hoard, every time.")

## What changed
- Adventure.lua `TCF:AdvMobKilled`: a raid boss kill that is not a first clear awards a Raider's Hoard every time
  and resets the fighting clock (`adv.chestClock`), so walking from a raid into a zone starts that zone's ticket
  clock fresh, as a Hoard drop always did. `ADV.RAID_CHEST_MIN` and `ADV.RAID_CHEST_RAMP` are gone. Exactly one
  Hoard a kill: a first clear's Hoard is that kill's one.
- AdventureRewards.lua: `TCF.ADV_FIRST.raid` has no chest of its own any more (the kill gives the Hoard), and its
  text reads "two pieces of its loot and a Raider's Hoard". The raid zone tooltip says "Raider's Hoard from boss
  kills: every raid boss drops one, every time." `TCF:AdvChestChances` gives 100% for a raid.
- UI_AdventureInfo.lua, the rewards guide: the Raids line says every raid boss kill drops a Hoard; the fighting
  time paragraph is about bosses outside raids.
- Not changed: real WoW raid kills (Dungeons.lua) give looks, not chests, since 1.7.12, and WoW: Forever has no
  raids yet; raid expeditions keep their own Hoard chance; what a Hoard holds is unchanged.

## How many Hoards this is
Measured in the harness with a level 60 Warrior in raid Epics farming Molten Core's first boss: 21 boss kills in
10 minutes (about 125 an hour), so about 125 Hoards an hour, against about one every 3 to 4 hours before. A Hoard
is Epic raid loot, and 1 in 100 holds a Legendary, so a cat that can beat a raid boss quickly can now get about one
Legendary an hour. Weaker cats lose more fights and kill fewer bosses. If that is more than wanted, the place to
tune is the raid branch in `TCF:AdvMobKilled`.

## Tests
- tools/tests/test_raid_hoard.py (new): every boss of every raid, first kill and repeat kills with an empty, half
  and full clock, gives exactly one Hoard and resets the clock; zone and dungeon bosses still drop nothing on an
  empty clock and Prize Tickets on a full one; a 10 minute Molten Core fight gives one Hoard for every boss kill;
  the zone tooltip, the first-kill text and the guide say so.
- test_adv_rewards.py: a raid boss's first kill gives a Hoard every time (was about 20%).
- tools/test_harness.py: "raid bosses always drop a Raider's Hoard" now kills with an empty clock (it used to set
  the clock full first, which hid that most kills dropped nothing).

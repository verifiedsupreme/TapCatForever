# 2.0 raids

## Raid sets (cosmetic): one animated set per Burning Crusade raid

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

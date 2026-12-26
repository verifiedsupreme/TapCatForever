# Cosmetic sets: one file per set

Each themed cosmetic set (Molten Core, and the later dungeons) is one Python file here. It draws its
own pieces, builds its own textures and writes its own Lua data, so several artists can work on
different sets at the same time without the global art build (`tools/build_vector_art.py`) and
without editing shared files, except one line in the TOC when a new set ships.

Reference set: `molten_core.py` (Molten Core, animated fire).

## What a set is in the game
- 6 pieces, all cosmetic only: a statement helm or crown (`head`), shoulders (`shoulder`), chest
  (`chest`), cape (`back`, side drapes), weapon (`main`) and an aura (`effect`).
- Each piece is guaranteed from one Adventure boss of the set's zone until the player owns it
  (`TCF.BOSS_COSMETICS[boss] = { item ids }`, which Adventure.lua reads). One piece per boss.
- The Compendium and the tooltip say where each piece comes from and show the set's progress:
  "Molten Core set (2/6), cosmetic only: crown from Ragnaros, shoulders from Golemagg the Incinerator, ...".
- Pieces are animated with the layer system in `CatAnim.lua` (flipbooks, pulses, scrolling
  textures clipped inside a shape, particles, glints, colour cycling).

## Add a set in 6 steps
1. Copy `molten_core.py` to `tools/sets/<set>.py` (lowercase, e.g. `scholomance.py`).
2. Fill in `SET`:
   - `key`: short and unique (`scholo`). Item ids are `set_<key>_<piece>`, art names `<key>_<piece>`
     (textures become `Art/v/k_<art>_<layer>.tga`), so nothing collides with another set.
   - `name` ("Scholomance"), `zone` (the Adventure tier key from `TCF.TIERS` in GearData.lua, e.g.
     `scholo`), `lua` (the Lua file name, `Scholomance` gives `Sets/Scholomance.lua`), `file`
     (this file's name without `.py`), `about` (one line), `preview_fur` or `preview_skin`.
   - `pieces`: one dict per piece: `id`, `slot`, `kind` (head, shoulder, chest, back, weapon,
     effect), `art`, `name` (plain English, no exclamation marks), `rarity` (4 Epic, 5 Legendary),
     `icon` (a WoW icon name for the Appearance tab), `boss` (exact Adventure boss name), `word`
     (what the Compendium calls it: crown, shoulders, chest, cape, sword, aura...), `svg` (the
     drawing), `layers` (extra drawings for the animation: flipbook frames, glows, masks) and `anim`
     (the animated layers, see below). An `effect` piece has no `svg`; give it `glow` (an r, g, b
     colour for the old pixel cat's aura texture) and `fx` (`{"layer": "back", "anim": "flicker"}`).
     Its base texture (`Art/<art>.tga`, drawn behind the cat at 1.25 times its size, and all that is left
     of it with animations off) is a soft ring of that colour; with `"glow_draw": fn` the set draws its
     own instead (`fn(path)` writes the TGA; Onyxia's Brood draws a still pool of fire).
3. Draw. Everything is SVG in the 256-unit cosmetics canvas of `tools/vector_items.py`, in the
   flat sticker style with thick dark outlines (`INK`): use `P`, `LN`, `CI`, `EL`, `RC`, `GEM`, `GLOW`
   from `tools/setlib.py` (which re-exports them). Where things sit:
   - helm: head space, wrap it in `HEAD(...)`. The head is about x 45-211, y 28-168 in head space
     (ears at x 58 and 198, y 28); a crown band sits around y 60-90.
   - shoulders: body space, draw the left pauldron around `SH_C` (64, 131) and wrap in `BOTH(...)`
     for both shoulders (mirrored). The head covers their inner part.
   - chest: body space, inside `BODY_OUT`.
   - cape: the side drapes `DRAPE_OUT` / `DRAPE_IN` (they hang down both sides and tuck behind the body);
     `DRAPE_EDGE` and `qpts` give points along the outer edges for flames, fur and studs.
   - weapon: right paw, wrap in `RHAND(...)`; grip at 0, blade up (negative y), like `draw_mace`.
   - main drawings get the cel shading automatically; `layers` don't unless given as `(svg, True)`.
     A piece with `"cel": False` skips it (for black pieces that light their own edges, like Onyxia's Brood).
4. Animate. Layers in `anim` (CatAnim.lua has the full list):
   - `{"kind": "flip", "keys": [K(art, "fl1"), ...], "fps": 9}`: a flipbook of `layers` drawings
     (flickering flames). At most 4 frames.
   - `{"kind": "pulse", "key": K(art, "veins"), "a": [0.2, 1.0], "speed": 3, "blend": "ADD"}`: a glow that
     breathes; or `"sprite": "a_catglow", "rect": [0, 0, 512, 512]` for a glow behind the whole cat.
   - `{"kind": "scroll", "sprite": "a_lava", "mask": K(art, "seam"), "scale": 150, "vx": 6, "vy": -26}`: a tile
     drifting inside a shape (the mask is a white drawing in `layers`). Tiles: a_stars, a_nebula,
     a_lava, a_firetile, a_frost, a_swirl, a_shine.
   - `{"kind": "particles", "sprite": "a_ember", "n": 6, "box": [x0, y0, x1, y1], "vy": [-80, -45], ...}`: rising
     or falling sprites (box in the 512 canvas). Sprites: a_ember, a_spark, a_flame, a_wisp, a_glow, and
     the ink-outlined t_leaf, t_snow, t_bubble, t_coin, t_star, t_sparkle, t_flame, t_skull.
     `"fade": [0.15, 0.9]` keeps a particle opaque longer (fade-in end, fade-out start; default
     [0.15, 0.6]) and `"ease": 0.6` makes `color` reach `color2` by that part of its life.
     A plain number, `"fade": 0.3`, fades a particle over that last part of its life (the same as
     `[0.15, 0.7]`).
   - `{"kind": "glint", "spots": [[x0, y0, x1, y1]], ...}`: sparkles popping up in place.
   - `{"kind": "orbit", "keys": [K(art, "wh1"), ...], "n": 3, "center": [x, y], "radius": [rx, ry], "period": 7.5, ...}`:
     (1.9.0) little fliers circling the piece on a tilted loop, a flipbook each (drawn facing right round
     `anchor`, shrunk by `scale`): in front (`front`) on the near half of the loop and behind (`back`, e.g.
     `"hat_back"`: behind the helm, over the cat) on the far half, smaller (`depth`) and darker (`dim`) there,
     turned the way they fly (they narrow to a sliver and widen again as they turn at the ends of the loop).
     `"dip"` moves the front of the near half down (negative: up), eased in so the turn stays smooth. Keep the
     whole flight inside the canvas, wings up on the far side and on small cats too (a puff only starts away
     from the loop's ends); test_onyxia_set flies a lap and checks. On cats of 90 px and up a `trail` of glowing sprites follows each one and now and
     then it shows `puff` (another drawing round the same anchor); `smallScale` makes them bigger on small cats.
     Onyxia's Brood: three whelps round the helm.
   - `{"kind": "swap", "key": K(art, "core")}`: (1.9.0) while animations play the piece shows this drawing
     instead of its own, so its own drawing (all that shows with animations off) can hold a still pose of what
     the other layers move (Onyxia's helm: the whelps sit round it).
   - `"at": "front"` or `"behind"` draws a layer in front of everything or behind the whole cat.
   Keep it cheap: at most 6 layers a piece, 8 particles a layer, 4 flipbook frames (the art test checks).
5. Preview (does not touch Art/v or the addon):

       python3 tools/set_preview.py tools/sets/<set>.py <out_dir>

   writes `sets_<key>.gif` (animated, paws tapping), `sets_<key>.png` and `sets_<key>_pieces.png`
   (each piece alone, which boss drops it, and the full set). It uses the real CatVector and
   CatAnim code (`tools/catrender.py`), so what you see is what the game draws.
6. Ship:

       python3 tools/sets/<set>.py

   writes only this set's files: `Art/v/k_<art>_*.tga`, `Art/<art>.tga` (a small texture for the old
   pixel cat) and `Sets/<Lua>.lua`. Add one line `Sets\<Lua>.lua` to `TapCatForever.toc` after the
   other `Sets\` lines, run `python3 tools/test_harness.py` (the art section checks every set: zone,
   bosses, one piece per boss, drawings, animation budget) and list the set in your notes.
   The global build runs every `tools/sets/*.py` again at its end, so sets survive a full rebuild.
   `tools/tests/test_art_sets.py` fails while a `Sets/*.lua` file is missing from the TOC, and it
   checks each set's final boss gives the helm (add the new set's key to its `SETS` table).
7. Previews for approval: `python3 tools/sets_overview.py <out_dir>` (every set in the TOC worn in
   full, after the global build) and `python3 tools/preview_index.py <out_dir>` (index.html with
   every preview in the folder, sets in TOC order with their bosses).

## Later dungeons in Adventure and their bosses (GearData.lua, TCF.TIERS)
| Zone key | Dungeon | Bosses (the last one is the final boss) |
|---|---|---|
| sm | Scarlet Monastery | Azshir the Sleepless, Fallen Champion, Arcanist Doan, High Inquisitor Fairbanks, Herod, High Inquisitor Whitemane |
| rfd | Razorfen Downs | Mordresh Fire Eye, Lady Falther'ess, Glutton, Ragglesnout, Tuten'kash, Amnennar the Coldbringer |
| uld | Uldaman | Revelosh, Ironaya, Ancient Stone Keeper, Galgann Firehammer, Grimlok, Archaedas |
| zf | Zul'Farrak | Witch Doctor Zum'rah, Dustwraith, Gahz'rilla, Antu'sul, Shadowpriest Sezz'ziz, Chief Ukorz Sandscalp |
| mara | Maraudon | Lord Vyletongue, Razorlash, Meshlok the Harvester, Celebras the Cursed, Landslide, Princess Theradras |
| st | Sunken Temple | Atal'alarion, Spawn of Hakkar, Ogom the Wretched, Jammal'an the Prophet, Shade of Hakkar, Shade of Eranikus |
| brd | Blackrock Depths | Anub'shiah, Lord Incendius, Bael'Gar, General Angerforge, Ambassador Flamelash, Emperor Dagran Thaurissan |
| brs | Blackrock Spire (one zone, no Lower/Upper split) | War Master Voone, Overlord Wyrmthalak, The Beast, Warchief Rend Blackhand, Lord Valthalak, General Drakkisath |
| dim | Dire Maul | Hydrospawn, Alzzin the Wildshaper, Mizzle the Crafty, Prince Tortheldrin, King Gordok, Immol'thar |
| scholo | Scholomance | Kirtonos the Herald, Rattlegore, Jandice Barov, Ras Frostwhisper, Kormok, Darkmaster Gandling |
| strat | Stratholme | Baroness Anastari, Ramstein the Gorger, Nerub'enkan, Cannon Master Willey, Maleki the Pallid, Baron Rivendare |
| mc | Molten Core (raid, done) | Lucifron, Magmadar, Baron Geddon, Garr, Golemagg the Incinerator, Ragnaros |

Every dungeon has exactly 6 bosses, one per piece. Majordomo Executus is not in Adventure's Molten
Core, so Lucifron drops the hammer.

## A set for a WoW: Forever dungeon
WoW: Forever's own dungeons (The Hall of Thanes, Krol'dok Stronghold and the rest) have no Adventure
zone, but each can have a set. It works like the Classic dungeons' sets: the whole set is given at
once, in the reward box, the first time each cat finishes that dungeon in WoW (its last boss, or the
group finder's completion), and the Compendium's Real Dungeons page lists it with its last boss.
The dungeons are `TCF.FOREVER_DUNGEONS` in `RealDungeons.lua` (key, name, map IDs, levels, zone,
bosses, last boss with its encounter and NPC IDs).

What changes in `SET`:
- No `zone`. Put `"foreverDungeon": "<key>"` instead (a key from the table below). A set with both
  is refused by `tools/setlib.py`.
- Each piece's `boss` is one of that dungeon's bosses, spelled exactly as in the table. They are
  flavour only (nothing drops in Adventure), but the art tests check them:
  - the helm (`head`) names the last boss;
  - the pieces use as many different bosses as the dungeon has, up to 6. A dungeon with fewer than
    6 bosses (Thanes, Excavation Site, Alcaz, Half-Pint) repeats some.
- Everything else is the same: `key`, `name`, `lua`, `file`, `about`, `preview_fur` or
  `preview_skin`, 6 pieces in the 6 slots, the animation budget, plain names with no exclamation
  marks, one `Sets\<Lua>.lua` line in the TOC.

```python
SET = {
    "key": "kroldok", "name": "Krol'dok Warlord", "foreverDungeon": "kroldok",
    "lua": "KroldokWarlord", "file": "kroldok_warlord", "about": "...",
    "pieces": [
        {"id": "set_kroldok_helm", "slot": "head", "kind": "head", "boss": "Overlord Mugg", ...},
        {"id": "set_kroldok_shoulder", "slot": "shoulder", "kind": "shoulder", "boss": "Slavecrusher Grox", ...},
        ...
    ],
}
```

Players then read "In WoW: defeat the last boss of Krol'dok Stronghold (Overlord Mugg) with
TapCatForever on to get the whole set at once", and the Item Sets list tags it "WoW: Krol'dok".
`tools/tests/test_art_sets.py` checks every `foreverDungeon` set by itself (do not add it to its
`SETS` table, which is for the Classic dungeons).

| Key | Dungeon (levels, zone) | Bosses a piece can name | Last boss (the helm) |
|---|---|---|---|
| thanes | The Hall of Thanes (13-18, Dun Morogh) | Faldrim Anvilmar, Magmatus, Plunder | Durgen Dirgehammer |
| lordaeron | Ruins of Lordaeron (15-20, Tirisfal Glades) | Witherfang, The Baron, Viktor the Vile, The Abandoned, Bjork | Rath'mael |
| excav | Excavation Site: Wetlands (24-29, Wetlands) | Saltspine, Shadetooth, Highland Horror | Relic Guardian |
| dalaran | City of Dalaran (28-33, Alterac Mountains) | Atrexis the Grave Knight, Arcane Anomaly, Arcanic Enigma, Unstable Sentinel, Fel Ancient, Mana Devourer, Lyn the Ignored | Shade of the Archmage |
| drowned | The Drowned City (35-40, Stranglethorn Vale) | Zul'Alai, Var'Taka, Primeval Elemental, Captain Dreadrise, Deathless Marrow | Min'loth the Serpent |
| kroldok | Krol'dok Stronghold (40-45, Riverglades) | Slavecrusher Grox, Twilight Commander Zarmok, War Handler Ashka, Nar'gurk, Bossman Toof | Overlord Mugg |
| alcaz | Alcaz Prison (48-53, Dustwallow Marsh) | Tidemistress Ca'zass, Overseer Wrex, The Questioner, Katerina the Cleaner | Blazeroar (Zarla Ober's dragon form; "Zarla Ober" is also accepted) |
| blackmaw | Blackmaw Hold (55-60, Azshara) | Impaan the Imprisoner, Bonesnout the Unbroken, Withermaw, Elder Shaman Bloodmane, Clawbert, Blackmaw Behemoth, Unbound Spirit | Varrox Bleakhoof |
| shapers | The Shaper's Terrace (58-60, Un'Goro Crater) | Titanosaur, Izha'Rel, Tor'Rel, Thunderhoof, Venomridge, Direhorn Matriarch, Cinder, Snowtalon, Bolt, Vitrix | Nanaya |
| halfpint | Half-Pint Tavern (not out yet, unreleased) | Deathulus | Crushfist Bloodbreaker |

Krol'dok's last boss is also matched as "Overseer Mugg" (the encounter table's name); use
"Overlord Mugg" in a set. Half-Pint Tavern is datamined only, so its last boss is a guess from the
encounter order; hold its set until it ships. Its row is marked `unreleased = true`: it gets no
Real Dungeons row and the banner and chat don't name its last boss. Its set is kept on the
`fset/halfpint` branch, not in 1.8.0.

## A set for a real raid boss (1.9.0, Onyxia's Brood)
`onyxias_brood.py` is the one so far: a set given whole only for killing a raid's last boss in WoW
(Onyxia in Onyxia's Lair), never from Adventure's raid of the same name, chests, the shop or the Faire.
What changes in `SET`:
- No `zone`. Put `"realRaid": "<tier key>"` instead (`"ony"`, a raid in `TCF.TIERS` with its last boss in
  `TCF.DUNGEON_FINAL_BOSSES`). `tools/setlib.py` refuses a set with `realRaid` and a `zone` or `foreverDungeon`.
- Every piece's `boss` is that last boss (flavour only: nothing drops in Adventure).
The kill is matched like a dungeon's last boss (RealDungeons.lua: encounter ID, then the boss units' NPC
IDs in any language, then the English name; a wipe or a fight still going on doesn't count), and only the
kill itself gives the set, not the group finder's completion. Each cat gets it once, in the reward box,
with a chat line ("You defeated Onyxia: ...") and the notice over the cat. Players read "In WoW: defeat
Onyxia in Onyxia's Lair with TapCatForever on to get the whole set at once"; the Item Sets list tags it
"WoW: Onyxia". Test mode's Boosts page has "Onyxia's Brood: a real Onyxia kill" and "... take the set
away". `tools/tests/test_onyxia_set.py` checks it (it is not in `test_art_sets.py`'s `SETS` table).

## A raid set (2.0, the Burning Crusade raids)
`karazhan.py`, `gruuls_lair.py`, `magtheridons_lair.py`, `serpentshrine_cavern.py`, `tempest_keep.py`,
`mount_hyjal.py`, `black_temple.py` and `sunwell_plateau.py`: one set per raid, given whole the first time each
cat clears that raid's last boss in Adventure (`CosmeticSets.lua TCF:GrantRaidSet`; a zone marked
`raidSet = "<raid key>"` in `TCF.TIERS` calls it from `Adventure.lua`). What changes in `SET`:
- No `zone`. Put `"advRaid": "<raid key>"`, `"raidName"` (the raid as players read it: "Clear Karazhan in
  Adventure"), `"short"` (the Item Sets tag) and `"raidBosses"` (the raid's bosses, Dungeon Journal names).
  `tools/setlib.py` refuses `advRaid` with a `zone`, `foreverDungeon` or `realRaid`.
- 5 or 6 pieces (a helm and an aura at least), each naming one of `raidBosses` (flavour only), the helm the last
  boss. At least one big animated showpiece: an `orbit` of fliers (books, cubes, a phoenix, a dragon) or a
  flipbook of 3 or 4 frames (wings, a swinging fist).
- Shared drawing helpers are in `tools/raidsetlib.py` (outside this folder: every file here is one set).
- `python3 tools/raidset_sheet.py tools/sets/<set>.py <out>` draws a contact sheet: the showpiece's lap frame by
  frame, every class's fur, small cats, animations off, each piece alone.
- `tools/tests/test_raid_sets.py` checks them (not `test_art_sets.py`'s `SETS` table).

## A giveaway set (2.0, the TapCat Discord Party set)
`tapcat_discord.py` is the one: a set only a TapCat Discord giveaway gives (Gifts.lua, giveaways/winners.json,
`tools/make_gifts.py`), never Adventure, chests, the shop or the Faire. What changes in `SET`:
- No `zone`, `foreverDungeon` or `realRaid`. Put `"gift": True` instead. Pieces have no `boss`.
- The prize key the bot writes (`set_discord`) points at the set's key in `Gifts.lua` (`TCF.GIFT_SETS`).
The whole set goes to every cat of the winner's account at once. Players read "Win a TapCat Discord giveaway"
in the Compendium and the tooltips, and the Item Sets list tags it "Giveaway" / "Discord". Test mode's Boosts
page has "Gift: the TapCat Discord Party set" and "Gift: take the titles and set away". `tools/tests/test_gifts.py`
checks it (it is not in `test_art_sets.py`'s `SETS` table).


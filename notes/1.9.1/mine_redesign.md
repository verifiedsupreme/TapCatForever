# The mine redesign (1.9.1)

The developer's decisions and their words are in `mine_redesign_decisions.md`. This file says what was built,
milestone by milestone, and ends with the text for players (the 1.9.1 What's new).

## M1: the background and the water

### The scrolling bug
"when we mine left to right the background tries to move and then stays the same".

- **What was wrong.** The sky was pinned to the grid's left edge and only re-pinned when a new cell came into view.
  The grid slides every frame, so the sky (with its hills and trees) slid up to 40 px with the cells, then snapped
  back. The next layer's wall at a layer border did the same. The back wall slid at 0.85 of the camera, so it
  drifted against the tunnel's own edges.
- **The fix** (`UI_Mine.lua`, `UM.PlaceBackdrop`, called each frame the camera moves). Every backdrop texture takes
  its texture position from the camera:
  - The back wall is locked 1:1 to the cells, so the texel under a cell never changes.
  - The next layer's wall takes its position from the world (the grid's first column and the layer's top row).
  - The wall and far layer of the view are the view's top row's layer's, and a border lower in the view shows the
    next layer's from its top row down. 1.9.0 took the middle row's layer, so the rows above a border showed the lower
    layer's wall, and the whole view switched at once when the middle row crossed it. Now each row shows its own
    layer's wall, and when the border passes the top of the view the lower wall carries on where it was.
- **Cost.** Numbers only: about 5 `SetTexCoord` calls and 4 `SetPoint` calls a frame while the camera moves, and none
  while it is still.

### The detailed scrolling background
| Where | What | Speed |
|---|---|---|
| Surface | the sky's colour, then `sky_far`: the sky's gradient, clouds, far hills and Stormwind | 1/4 of the camera |
| Surface | `sky_near`: near hills with Elwynn trees, a fence and a haystack | 1/2 |
| Surface | the camp and the town, as before | 1:1 |
| Underground | the far layer of the layer in view (`far_<layer>`, `far_d<theme>`) | 1/2, both ways |
| Underground | the back wall (`wall_<layer>`, `wall_d<theme>`), with openings (alpha 0) that show the far layer | 1:1 |
| At a border | the next layer's far layer and wall, from its top row down | 1/2 and 1:1 |
| Dug cells | decor | 1:1 (part of the grid) |

More detail:
- Both surface strips sit on the grass line, so they move up and down with the rows.
- The far layer is tinted like the wall from a Deep's second time round.

The far layers:

| Layer or Deep | Far layer |
|---|---|
| Topsoil | a timbered gallery with roots |
| Copper Seams | sandstone strata with old props and kobold candles |
| Flooded Deadmines | a ship's ribs, flooded beams with weed, drips in a teal gloom |
| Silver Stream | dwarven arches, a rail, lanterns |
| Uldaman | titan ruins: pillars, an arch, a seated keeper |
| Cauldron | chains, slag glow, smoke |
| Blackrock Depths | Dark Iron halls with pipes, banners and forge glow |
| Magma Halls | lavafalls and pillars in a red glow |
| Molten Core | a lava river and rune stones |
| Deeps | obsidian spires, crystal spires, vault arches, earthen statues, floating rift rocks |

**Decor in dug cells** (`UM.DecoAt`, one texture per slot):
- Only in an open cell with nothing of its own in it: no ladder, lamp or Cart Stop.
- It is chosen by the cell's place (a hash) and the rock around it. A tunnel looks the same every time, and the decor never repeats in a pattern.
- Each layer and Deep theme has two pieces that hang from a ceiling and two that stand on a floor. Some examples:
  - roots and mushrooms in the Topsoil;
  - candles and crates in the Copper Seams;
  - dripping stalactites, weed and half-sunk barrels in the Deadmines;
  - chains and slag pots in the Cauldron;
  - lava-tipped stalactites and embers deep down;
  - crystals in the Crystal Hollows.
- Timber frames stand every 6th column in the Topsoil and the Copper Seams. A frame stands on a floor: its own in a
  tunnel one cell high, or posts down to the floor of a tunnel two cells high. In a taller cave there is no frame
  (it would hang in the air), and the ceiling gets its usual piece.
- The Deadmines have barnacled beams every 7th column, by the same rule.
- There are cobwebs in ceiling corners near the top.
- In the Deadmines, a drop falls from one of the dripping ceilings in view every 0.5 s. It only falls when that ceiling is in the light (the `drip` particle).

**The art** (`tools/mine_backdrop_art.py`, written by `python3 tools/make_mine_art.py --backdrop`):
- All files are 32-bit RLE TGA with 8-bit alpha, a top-left origin and power-of-two sides, about 4.7 MB in all:

  | Files | Size each |
  |---|---|
  | 14 walls | 512 x 512 |
  | 14 far layers | 512 x 256 |
  | 2 sky strips | 1024 x 128 |
  | `backdeco` | 512 x 512 |

- The new walls replace the 256 px ones. The old Deepdelve wall is kept only for the Firelord's Seal (`wall_10`).
- `sky.tga` stays for the camp picture in the side panel.
- Only the current layer's wall and far layer are in use at once, plus the next layer's at a border.
- The walls and far layers repeat without seams. A glow is blurred as the repeating picture it is, so it fades out
  across an edge instead of ending in a straight line, and bricks fit a whole number of times across and down
  (`test_mine_backdrop.py` measures every far layer's edges against its inside).
- `backdeco` holds 61 cells: 4 for each of the 14 themes, then 5 shared ones (the timber frame and posts, the
  barnacled frame and posts, a cobweb). The Deadmines' dripping stalactite is their own first cell.

**Texture budget and garbage.**
- Opening the mine makes 4,981 textures, up from 4,790 in 1.9.0: a decor texture in each of the 187 slots, the far layer, the next layer's far layer, and the sky's 3 pieces in place of its 1.
- The backdrop makes no garbage, measured alone (0.00 KB over 200 moving frames and 20 looks at every slot's decor).
- A whole walk makes the same garbage as in 1.9.0 (the panel, the readout, the depth markers' text and new chunks).

### Water only in the Flooded Deadmines
The developer said: "it doesnt make sense to have water in the mine". The choice was water only in the Flooded Deadmines.

- **The generator** (`MineGen.lua`, `MN.Dry`). The frozen recipe stays as it was: its dice, its tables, and the
  layers' water shares, which the lava's share is counted after. One last step then turns the still water outside a
  layer with `wet = true` into open air. Only the Deadmines has `wet = true`.
  - A pool dries or stays whole. Its water cells, touching (corners too), dry together when any of them is outside
    the Deadmines, so a pool across the Deadmines' wavy border never ends in a block of water beside empty air. The
    recipe's caves never reach a chunk's edge, so each chunk holds its pools whole. Such pools are rare: none in the
    1.9.0 box of seed 424242, and before this rule one cell in rows 0 to 495 of seed 31337.
  - So the Copper Seams, Silver Stream, Uldaman, the Crystal Hollows, the Titan Vaults, the Earthen Halls and the
    Elemental Rift lose their pools.
  - The Deadmines' pools and the Defias hull's water stay.
- **The digest rules.** The tests digest the recipe itself, in a raw world (`MN.NewWorld(seed, nil, true)`,
  `MN.GenChunk(..., raw)`), so the pinned digests did not move. A new check proves that the dried world is the
  raw world with water turned into air, none left outside the Deadmines, no pool left half dry, and nothing else
  changed. No cell changes between open and shut or diggable.
  - In the 1.9.0 box of seed 424242, 502 water cells were made: 277 stay in the Deadmines and 225 dry (72 in the
    Copper Seams, 83 in Silver Stream, 70 in Uldaman).
- **Existing saves.** Water and open air are both open, can't be dug, and count as dug when a chunk is written
  (`MineSave.lua`). So:
  - No tunnel moves.
  - A 1.9.0 save reads the same dug cells, ladders and open cells.
  - Writing it again gives the same chunk strings.
  - A cat that stood in water stands in the same open cell.
  - The only difference a player can see is that an old pool outside the Deadmines is now a dry cave floor. Anything
    can be placed there now, as in any open cell (`Miner:CantPlace` refuses a cell that is not open air, so nothing
    could go in water): a ladder, a lamp, a Dirt fill, and a Cart Stop where there is a floor under it.
- **Balance.** The pools were open cells, so nothing that drops, costs or takes time changes.

### Tests and tools
- `tools/tests/test_mine_backdrop.py` checks:
  - the wall locked to the cells and the far layer at half speed, measured from where the grid really puts the cells,
    walking along the grass and with the camera easing 16 rows down (the far layer wraps down more than once);
  - the hills at a quarter and a half on the grass line, and no sky underground;
  - the next layer's wall and far layer at a border, the rows above it showing their own layer's wall, and the lower
    wall alone once the border passes the top of the view;
  - 14 walls and 14 far layers;
  - timber frames and their posts, no frame or posts over a cave three cells high, a frame in a tunnel one cell high,
    decor only in open cells, the same decor when the view comes back;
  - drips in the Deadmines and none elsewhere;
  - the texture budget, and no garbage from the backdrop;
  - no water in the Deeps, and a 1.9.0 save written over old water that reads and writes the same, with the cat
    standing where the water was;
  - the art files' format and sizes, no seams where the far layers repeat, and the decor atlas's order.
- `test_mine_world.py` and `test_mine_deeps.py` digest a raw world. `test_mine_world.py` also checks the dry step
  over the whole 1.9.0 box.
- `tools/mine_render.py` has `FIELD_RECORD`, `FIELD_DUMP` and `paint_field`, which paint the whole playfield as the
  screen draws it: the backdrop, cells, decor, glows, particles and the cat. `tools/make_mine_showcase.py` uses them.

## For players (1.9.1 What's new)

- **The mine's background moves with you now.** Walk left or right and the far hills over Elwynn drift slowly behind
  the camp, with Stormwind in the distance. Underground, every layer has a cave behind its walls that moves at its own
  pace: timbered galleries near the top, a sunken ship in the Flooded Deadmines, titan ruins in Uldaman, lavafalls
  deep down, and a look of its own for each Deep. The background no longer jumps back as you walk.
- **Tunnels have more to see.** Roots and mushrooms, old timbers and candles, chains, crystals and embers now fill the
  tunnels you dig, different in every layer.
- **Water only where it belongs.** The Flooded Deadmines still drip and keep their pools. Every other layer and the
  Deeps are dry now: old pools there are dry cave floors, and you can put ladders, lamps and the rest there. Your tunnels and
  everything you dug stay exactly as they were.

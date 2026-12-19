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

## M2: the light

The developer said: "the light doesnt rly make a lot of sense". The audit found seven reasons: light went through solid
rock, it lagged a cell behind the cat, it had square edges, seen ore turned back into rock, daylight lit rows 0 to 2
through the ground but never came down a shaft, lava and crystals gave no light, and a candle lit no more than the first
helmet lamp. The burrow was lit with no light to be seen, and everything explored went black after a /reload.

### The model (`UI_Mine.lua`, the constants under `UM.LAMPS_MAX`)
| Light | How far | Notes |
|---|---|---|
| Helmet lamp | full to its radius less 0.5, then fades to nothing over 2 cells | Radius 3 to 6 from the Helmet Lamp ranks, as before. Worked out every frame from where the cat is, so it never lags mid-step. The glow over it fades out in daylight. |
| Kobold Candle | radius 4 (3 in 1.9.0) | So placing one always lights more than the first helmet lamp. |
| Iron Lantern | radius 5 | As before. Lamps light a pool the same way as the helmet lamp, with a warmer glow (0.36, was 0.28). |
| Lava | radius 1.6, full | Fades over 1 cell. Lava pools show from far away in the dark. |
| Power Crystal, Fiery Core, Lava Core | radius 1.2, 0.85 | The gem shows itself and the rock round it. |
| Daylight | full at the grass, 0.054 less each row down an open shaft (about 35% by row 12, nothing past row 18) | It falls on the shaft's walls and floor at 0.85 of that. A tunnel or cave that opens off the shaft takes it too: its mouth as bright as the shaft at that row, then 0.6 of that a cell, for 3 cells, its walls and its end 0.85 of the cell beside them (`UM.DAY_SIDE`, `UM.DAY_SIDE_CELLS`). The grass row is always in the sun. Row 1 gets a little dusk (0.25, ore not shown). Row 2 and below get nothing through solid ground. |
| The kobold burrow | two candles the kobolds left burning, drawn as candles | Lit like a Kobold Candle, but their light stays in the room and its walls (the room one cell wider each way, `UM.FIXED_ROOM`): nothing between the grass and the burrow is lit, so no ore shows through the rock over it. A candle lights only while its cell shows it: a ladder hung there is drawn over it and the candle goes out until the ladder comes down (a lamp or a filled cell already took its place). Not the cat's to pick up. The readout says "A candle the kobolds left burning." |
| The Firelord's Seal | the room at 0.9 | It keeps its glow, which now comes from the lavafalls drawn in its wall. |

**What takes the light.**
- Open cells and the rock faces touching them (corners too) take all of a light.
- Rock further in takes 0.58 of it.
- A lamp and a thing that glows count as open, so a lamp hung in rock lights the rock round it.
- Ore shows within a light's radius, whatever its brightness, so finding ore plays as it did.

**What was seen.**
- A cell is seen when it lies within 3 cells (`UM.MEM_RADIUS`, the first Helmet Lamp's radius) of a dug cell, when it
  is an open cell of a natural cave that a dug cell opens into, or one of that cave's rock faces (corners too), or when
  the helmet lamp lit it this session.
- The first two parts are worked out from the dug cells every time the view moves (a chamfer distance over the view and 7
  cells round it; the caves by a flood from the dug cells through the open cells next to them, inside the same window,
  starting at 1.5 so only their faces count and not the rock further in), so they are never saved and are the same after
  a /reload. The third part is the old session memory: what a better lamp lit past 3 cells, and the rock round caves.
- The memory's radius is the first lamp's on purpose: buying Helmet Lamp ranks must not show ore along old tunnels that
  no lamp ever lit (it did in the first M2 build). After a /reload, rock that a better lamp lit between 3 and 6 cells
  from a tunnel goes back to unseen until the cat walks past it again.
- A cave whose only link to the cat's tunnels lies more than 7 cells outside the view is not linked inside the window,
  so it shows as unseen until the view comes nearer. Caves are only joined through open cells (air and the Deadmines'
  water), never through lava.
- A seen cell out of the light keeps 0.5 of the light if it is open or a face, and 0.3 if it is rock further in. So a dug
  tunnel is never darker than the rock beside it, and nothing seen goes black.
- Seen ore stays drawn as ore (no glint), and the readout names it.
- A cell nobody has seen is dark, and pointing at it says: "Not seen yet. Your helmet lamp lights the rock near you, and
  lamps you place stay lit." This is the one line about light in the UI for now. How it works (M5) explains it in full.

**Drawing it.**
- The dark over each cell is four half-cell squares (748 in all, 187 in 1.9.0), so a light's edge steps in 20 px.
  (The review asked about these steps: a smoother edge needs more squares or a soft-edged texture over them, which
  costs textures and frame time again, so it is left as the design chose.)
- The dark takes each layer's colour: near-black brown in the Topsoil, teal in the Deadmines, deep red in the Magma Halls
  and the Molten Core, navy in the Crystal Hollows, violet in the Elemental Rift (`UM.DARK`, by `UM.ThemeOf`).
- Everything but the helmet lamp is worked out when the view moves a cell, the mine changes (`claim.rev`, new in
  `MineSave.lua`, counts every change to the dug cells, ladders and items) or the lamp's radius changes. The light it
  keeps is per half cell (`HB`), with each half cell's share (`HK`).
- Each frame the cat moves, `UM.Light` lays the helmet lamp over the half cells round it and round where it was the frame
  before. A square is touched only when its step of 0.05 changes.

### Performance
Measured in the test harness's Lua 5.1 with the mocked WoW API (`perf.py` from the audit, extended), the cat walking 4 x 8
cells along a tunnel with a candle and a lantern, 160 frames each:

| | Before (M1) | After (M2) |
|---|---|---|
| Textures made when the mine opens | 4,981 | 5,542 (+561 half-cell squares) |
| A walking frame | 0.19 ms | 0.34 to 0.37 ms |
| `SetAlpha` calls a walking frame | 19 | 61 |
| Garbage walking | 44.2 KB over 160 frames (0.28 KB a frame) | the same |
| A standing frame | 0.012 ms, no garbage | 0.013 ms, no garbage (the lamp does no work while the cat stands) |
| `UM.Light` a moving frame | | 0.055 ms at radius 3 (380 half cells), 0.085 to 0.12 ms at radius 6 (682) |
| `UM.Reskin` | 0.64 ms | 0.6 ms when the light is kept, 1.2 to 1.6 ms when it is worked out again |

- The critique estimated about 1,100 half-cell distance checks a frame at radius 6. The view clamps it: at most 704 in
  the test, 682 in the walk.
- Working the light out again costs about 0.6 to 0.9 ms more, once each time the view crosses a cell or a block breaks. Of
  that, reading the dug cells round the view takes 0.23 ms (775 cells, `Claim:DugRun`, a chunk at a time). A swing that
  does not break its block keeps the light as it was.
- The review fixes (the caves' flood, daylight into side tunnels, the candles' room) add about 0.06 to 0.08 ms to a
  re-skin that works the light out again: 0.995 to 1.058 ms on the walk above, 0.934 to 1.017 ms in the stretch of seed
  4242 with the most natural caves near a long tunnel. The flood looks at each window cell at most once and makes no
  garbage (its queue and marks are kept between passes). A walking frame stayed at 0.28 to 0.30 ms, 44.2 KB of garbage
  over the walk, a standing frame 0.011 ms with no light work.

### Tests and tools
- `tools/tests/test_mine_light.py` (new) checks:
  - the data: the candle's radius 4, the burrow's candles, the Seal's glow;
  - the helmet lamp: the cat's cell clear, the tunnel and its faces fully lit, rock further in at its share, the soft
    edge along a tunnel, dark past it;
  - no lag: mid-step, the half cells under the cat and up to its radius less 1 ahead are clear;
  - what was seen: ore drawn as ore without a glint, dim and never black, the readout naming it, and the same after the
    session's memory is forgotten (the new `mineseenforget` boost does what a /reload does), reaching exactly the
    lamp's radius from a dug cell;
  - a seen tunnel never darker than the rock beside it;
  - daylight fading down a shaft, on its walls, the grass in the sun, a little dusk in row 1, row 2 dark away from any
    shaft, the helmet glow fading in the sun and back underground;
  - the burrow's candle drawn and lit, its glow, its readout, rock past its reach dark;
  - lava lighting itself and the rock over its pool while unseen, a Power Crystal showing itself, the dark's colour per
    layer;
  - the cost: at most 1,100 half cells a moving frame at radius 6, no work standing still, no garbage, nothing about the
    light in the save;
  - plain text.
- After the M2 review the test checks more, and builds its scenes so that no world can upset them (it failed on about
  1 seed in 4 before):
  - every scene is dug in rock packed solid first (natural caves, lava or water in the box filled with Dirt), the lava
    and the Power Crystal are searched for with rock round them and no tunnel near, and the tunnel-versus-rock check
    leaves out the helmet lamp's fade ring, where a face nearer the cat rightly takes more light;
  - a natural cave the cat's tunnel opens into: still drawn after a reload, with its faces, and the rock two cells past
    it still unseen;
  - daylight into a tunnel off a shaft: its mouth lit, and no cell of it darker than its rock;
  - the burrow from the grass: its ceiling lit by its candle, the rock over it dark, no ore shown between the grass and
    the room; a ladder over a candle hides it and its light, a filled cell too, and it is back when the cell is clear;
  - a better lamp: after a reload the rock 3 cells from an old tunnel is seen, 5 cells is not.
  - It passes on seeds 1000 to 1240 (241 worlds), and every new check fails on the first M2 build.
- `test_mine_backdrop.py`: the texture budget grows by the 561 half-cell squares.
- `tools/mine_sim.py`: the bot still sees the burrow's chest from further away (its candles light it now, the room's
  `lit` flag is gone).
- The test boost `mineseenforget` ("Mine: forget what was seen this session (as after a reload)") is registered in
  TestTools.
- The audit's situations were rendered before and after with `tools/mine_render.py`'s `paint_field` (a fresh tunnel,
  walked back, after a reload, lamps, a dug cave, the surface edge, the burrow, the Magma Halls, the Seal, the Crystal
  Hollows, mid-step) and in the window, normal and compact, and looked at.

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
- **The light makes sense now.** Your helmet lamp lights a soft circle that moves with your cat, and your tunnels and
  the rock walls along them are lit brightest. Places you have seen stay on screen, dimmed, and so does the ore you saw,
  even after a reload: your tunnels, the rock beside them and the caves you broke into. Daylight comes down your shafts
  from the grass and a little way into the tunnels off them. Lava and Power Crystals glow in the dark, each
  layer's darkness has its own colour, and the kobolds left candles burning in their burrow.
- **Kobold Candles light 4 cells now** (3 before), more than your first helmet lamp.

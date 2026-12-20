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

## M3: Gilly, the Claim Trader, and the trip

The developer said: "i like being able to go back up to the top maybe the selling thing is there up top theres a person to sell
ur stuff to and buy new pickaxe and upgrades", and later: "make it just do it instantly instead of having them go all the way
up. like have it fade to black or something as a load and then they're at the top".

### Her stall (`UI_MineGilly.lua`, `MineData.lua`)
- Gilly stands at her stall on the grass just east of the mine mouth from the first minute: `MN.GILLY_COL` 4, and the cell a cat
  stands on to trade with her, `MN.GILLY_STAND` 3. The stall is the town's market stall with Gilly, a silver cat in a flat cap,
  in front of its right half (camp_build.tga's new "gilly" cell, drawn 104 px on the grass).
- The art (`tools/mine_gilly_art.py`, `python3 tools/make_mine_art.py --gilly`): the stall from `mine_town_art.b_stall`, the
  cartoon cat as the addon draws it (`tools/catrender.py`, Silver fur) and a flat cap in the camp's sticker style. Her cap stays
  well inside its cell (the art step asserts it, and `test_mine_gilly.py` checks both cells keep inside their 128 px).
- A purse bubble (camp_build's "purse") bobs over her head while the cat carries goods she would buy (anything Sell all
  leftovers would sell). It is worked out again only when the camp changes (`TCF.mineCampRev`) or a drop lands in the Bag, and
  only while the surface is in view, so a walk underground never pays for it.
- The decor slots moved east of her stall: slot i is in column `MN.GILLY_COL + 1 + i` (1.9.0: `1 + i`, right beside the
  mouth). Decor is looks only, so nothing else moves.
- Pointing at her: "Gilly, the Claim Trader. She buys your goods and makes your picks and upgrades. Click to trade." (or "She
  would buy goods you carry."). A click on her: the cat walks over and her card opens.

### The trip (`Mine.lua`, `MineStops.lua`, `UI_MineGilly.lua`)
- `Miner:Travel` is instant now: the cat is simply there, with no path search. So a cat walled in or far from its tunnels is never
  stuck. 1.9.0 hurried it along its tunnels in 2 seconds at most (`N.TRAVEL` stays for the record).
- New `Miner:GoUp()` notes the face and puts the cat at her stand. `Miner:Ride("up")` does the same for the Go to list.
- On screen every trip is behind a fade to black and back, `UM.FADE` = 0.3 s each way: Go up, Back to the face (the haul bar and
  the welcome back card), a Cart Stop ride and every row of Go to.... The cat moves at full black, the camera snaps to it, and
  the panel refreshes. No clicks, wheel or readout go through the fade. Go up opens her card once the screen is back.
- From the grass, Go up just walks the cat to her and opens the card.
- Closing the mine mid-trip finishes it: the cat is where it was going and the fade is gone.
- The haul bar's Go to camp is now "Go up" (still "Go to..." once Cart Stops open). The Go to list's first row is "Up top:
  Gilly's stall by the mine mouth" (the camp row before), with her picture, and its note says "Free and instant."

### Her card (`UI_MineGilly.lua`)
Over the playfield like the camp card, only with the cat up top. The left column: Gilly at her stall over a strip of sky and grass,
her name and four tabs. The camp card keeps Build, the Smelter, the Kiln, the Mason's Bench and Decor; its Picks, Upgrades and
Pick Ladder tabs moved here.

| Page | What it has |
|---|---|
| Sell | Every mine good in the Bag (9 rows a page, the Bag's order): icon, name, what its Keep is for, In Bag, Keep with - and +, the price each, Sell N (or All kept). Under them Sell all leftovers with the goods and the Trade Gold it would bring. |
| Picks and upgrades | The next pick: power (and yours), the layer it is made for and the furnace that makes it. Its cost, then every good that makes what is short (the bars before their ore, the ones still short first, a Deep's ore too), each with where it is found: 6 rows, and a longer list (the Dwarven Pick has 9) scrolls, its last row naming the rest. Smelt and make (Open the camp while the furnace is not built), a line on what it would do now, and every good still to dig. Then the Whetstone, the Helmet Lamp and the Strong Haft with their next rank and Make, and the pick after the next one. |
| Your pick | The Pick Ladder's page (`UI_MineLadder.lua`), moved here: your pick's power here, its light and swing, the next pick, the Whetstone, this layer's Mastery, the Forge Stars and finish, the Claim Journal line and the next milestones. |
| What the mine gives | Better picks, TapCoins (the next layer's, or those waiting for a pick), Trade Gold, your professions (the pick badge on recipes, Mining cats swing 10% faster), quests and orders, your camp and town. |

- **Keep.** Until the player sets one, a row's Keep is what the next pick and each upgrade line's next rank still need, down to
  the ore for their bars (`TCF:MineKeepNeeds`, from `MN.ProjectNeeds`), plus 20 Dirt to fill holes. The row says what it is kept
  for ("kept for the Miner's Pick", "20 kept to fill holes"). - and + step through 0, 5, 10, 20, 50 ... 50,000 and save the
  player's own Keep (0 is a Keep of its own); a click on the number goes back to Gilly's. Prices are as in 1.9.0.
- **Sell all leftovers** sells what nothing in the game asks for (1.9.0's rule), never below a good's Keep, so it never sells
  what the next pick and upgrades need.
- **Smelt and make** (`TCF:MineSmeltAndMake`, `MineCamp.lua`): the goods a project still needs are worked out down to the ore
  (`MN.ProjectNeeds`, the old NEXT rule for any project); a Deep's bars are smelted first, then the camp's recipes in their order,
  so Iron Bars are made before the Steel that takes them; each only as far as the buildings and the Bag allow; then everything is
  handed in. A part goes in and stays in, and another cat can bring the rest. `MN.SmeltPreview` counts the same on a copy of the
  Bag, for the button's text ("Smelt and make" when it can finish, "Smelt and hand in" while short) and the line beside it.
  The upgrades' Make does the same.
- **Where each good is found** (`MN.GoodWhere`, `MineGilly.lua`): a made good names its furnace and recipe ("Made at the Clay
  Furnace: 1 Copper Bar and 1 Tin Bar make 2 Bronze Bars"); a dug good names the layers that give at least a quarter of the best
  layer's share (`MN.GOOD_SCORE`, kept with `MN.GOOD_LAYER` in `MineTrade.lua`): "Dug mostly in the Deadmines, also in the
  Copper Seams and the Silver Stream".
- The status line after a button names what is still to come in one line ("Made 82 goods, handed in 57. Still to come: 75 Rough
  Stone and 148 Bronze Bars.").

### What moved, and where the old ways lead
- The Bag's Mine tab keeps its list and Send. Its Sell leftovers became **Sell at Gilly's**, and a click on a row does the same:
  the mine opens with the cat at her stall (the face noted first) and her Sell page, the good marked. The Bag's sale card is gone.
- The side panel's pick (and the welcome back card's Open the Pick Ladder) opens Your pick, going up first. The Deep Anvil on the
  surface does too.
- NEXT's button for a pick says Go up while the cat is below, and takes it to her Picks page. Up top it hands in as before.
  Buildings still work from any depth (the camp picture opens the camp card).

### The one-time card
- A mine made in 1.9.1 starts with `tips.gilly` set. A 1.9.0 mine that has dug a block or made a pick sees one card when the mine
  next opens: "Gilly, the Claim Trader, has a stall up top. Picks, upgrades and selling moved to her, by the mine mouth. Go up is
  free and instant, and Back to the face brings your cat right back here. Your camp's buildings still work from anywhere: click
  the camp picture." (in compact: "press Open the camp in the Bag.") with Go up and Later. It is seen once it shows. A mine that never dug is marked seen quietly.
- A 1.9.0 save loads with everything kept: only `tips.gilly` is added (a tip like the others), and the decor slots, the camp, the
  hand-ins and the Keep amounts are read as they were.

### Numbers
| | |
|---|---|
| Textures made when the mine opens | 5,606 (M2: 5,542): her stall and purse, her card, the fade and the moved card |
| Her card refreshing (on a click or a camp change, never a frame) | Sell 0.39 ms, Picks and upgrades 0.16 ms, Your pick 0.04 ms, What the mine gives 0.01 ms |
| The purse's check (a camp change or a drop, near the surface) | 0.22 ms |
| The worst frame of a trip (the jump, a re-skin, her card) | 1.7 ms |
| A cat standing by her stall with the purse bobbing | no garbage |
| The trip | 0.3 s to black, 0.3 s back |

### Tests and tools
- `tools/tests/test_mine_gilly.py` (new) checks: the art cells; Go up, Back to the face and rides instant, the face noted, a
  walled-in cat 3,000 columns out going up; where every good and the Deeps' goods are found; the Keep amounts and Sell all never
  selling one; Smelt and make (no Clay Furnace, the bars from ore in one click, Iron Bars before Steel, in parts across two cats,
  an upgrade); her stall, the purse coming and going, the readout and the click; the fade (no clicks through it, the cat moved at
  black, her card after it, closing mid-trip); NEXT's Go up; every page's rows and buttons, Sell, + and -, Sell all; the camp
  card's five tabs; the moved card once and never for a new mine; compact; every text measured in fourteen states from a new
  player to the last Deep pick; no frames once built and no garbage by the stall; the boosts; plain text.
- The other mine tests follow the move: `test_mine_camp.py` (Go up opens her card, the pick made from her card, the power on Your
  pick), `test_mine_ladder.py` (the Pick Ladder on her card), `test_mine_stops.py` (the list's first row, the fade on a ride),
  `test_mine_trade.py` (Sell at Gilly's from the Bag), `test_mine_journal.py`, `test_mine_ftue.py`, and `test_mine_backdrop.py`'s
  texture budget (+64).
- Test boosts (TestTools): "Mine: Gilly's card (the cat goes up)", "Mine: show the card that says picks and selling moved to
  Gilly", "Mine: the card that says picks and selling moved to Gilly, again next time the mine opens". Nothing here has a day or
  week reset.
- `tools/mine_sim.py` needs no change: its Go to camp, Back to the face and rides are instant now, and its own overhead per camp
  visit stays as it was.
- Screens rendered with the harness renderers and looked at, normal and compact: the surface (a new player, a Boomtown), her
  Sell, Picks and upgrades (early and late), Your pick and What the mine gives pages, the moved card, the camp card and the
  Bag's Mine tab.

### Finishing M3 (after the first pass was cut off)
- Checked against the milestone: every part was in (her stall and purse, the card's four pages, the Bag's Sell at Gilly's, the
  instant trip behind the fade for Go up, Back to the face, the rides and Go to..., buildings from any depth, the moved card,
  compact layouts, the boosts). What was added:
- **A real 1.9.0 save.** `tools/tests/fixtures/mine_190_save.lua` is a mine saved by the released 1.9.0 code (made with
  `tools/tests/make_mine_190_save.py` from `git archive v1.7.17`): a shaft with ladders, a tunnel at row 26 with a Kobold Candle
  and an Iron Lantern, the Clay Furnace and the Kiln built, part of the Mason's Bench and of the Miner's Pick handed in, the
  Whetstone at rank 1, a Lamp Post set out, a Keep of 50 Clay, the face noted by Go to camp. `test_mine_gilly.py` loads it
  into today's code: everything is kept, the moved card shows once (the other tips kept), Go up on it opens her Picks page
  counting the 120 Rough Stone and 37 Bronze Bars 1.9.0 handed in, her Sell page keeps the 50 Clay, the Lamp Post stands past
  her stall, and Back to the face goes to where 1.9.0 left the cat.
- **The layer's plate and the hint step aside under a card.** The plate top left of the playfield ("The camp. Below: Elwynn
  Topsoil (row 0)") showed faintly through her card and the camp card, behind the card's title. It hides while either card is
  open (`UM.PlateFollow`), and the hint under the playfield says nothing while her card is open, as for the camp card.
- **A seed-proof backdrop test.** The full harness failed on seed 223713850 in `test_mine_backdrop.py` (M1): the decor check
  counted a timber frame in a natural cave beside its test tunnel. The tunnel is now dug in rock packed solid first, as the
  light tests do. The game was right; only the test depended on the world.
- Looked at again, normal and compact: every page of her card, the moved card, the camp card, the surface, the fade and the
  Bag's Mine tab. Lines that wrap in the pictures (the header's "The Fargodeep Claim", the Bag's long Used for lines, the Forge
  Stars line) are the renderer's wider stand-in font; they were the same in 1.9.0 and measure inside their room.

### The M3 review
- **A shaft under her stand.** Go up put the cat on the grass at `MN.GILLY_STAND` (column 3, two cells from the mouth) without
  asking what held it up. With a shaft dug under that cell the cat fell down it after the fade, and her card never opened. New
  `Miner:SurfaceSpot(c)` finds the held-up grass nearest the column (east first, then west, 60 columns either way). Go up, Go to
  camp, a broken save's cat put back by the camp, and the walk to her from the grass all use it. The test digs the shaft and
  checks Go up, the walk and her card.
- **Your pick shows the face's layer.** Her card only opens up top, so the page used to give the Topsoil's Mastery and power.
  `UM.WorkLayer` gives the layer the cat is in, or up top the layer of the face it went up from (the Topsoil with none). The power
  line says "at the face" then, and the Mastery note "+X% power in this layer".
- **A Deep pick's ore.** The Picks page left out the goods of the Deeps (`MN.MAT` builds them when asked, so `not MN.MAT[key]`
  was never true). They are found with `MN.DeepOf` now, in the Bag's order: the Crystal Pick lists "Crystalline Ore (dug) to make
  them", and Still to dig names it.
- **Every good, down to the ore.** The rows were cut at 6 and Still to dig named the first good only. Now every good is listed;
  past 6 the list scrolls (the wheel, or a click on its last row, which says "4 more below: Iron Ore (dug), Gold Ore (dug), ...").
  Still to dig names every good still to dig, with counts when they fit ("75 Rough Stone, 16 Copper Ore and 74 Tin Ore"; the
  line says dug, so the names drop "(dug)"), else on both lines beside the button. The button is 130 px now (150 before) and
  the lines beside it 350 px.
- **The compact layout.** The HUD's NEXT line took a pick to the camp card, which no longer makes picks: a pick goes up to her
  Picks page now (`UM.HudNextClick`), a build still opens the camp. The moved card's last line names what each layout has: "click
  the camp picture", or in compact "press Open the camp in the Bag". When the next pick waits for a building, her Picks button is
  Open the camp, and its line says "Needs the Brick Furnace. Build it at your camp first." in both layouts.
- **What Sell all keeps.** A row whose Keep is under what Sell all leftovers keeps (a camp build, a quest, an order, a recipe)
  says so: "Sell all keeps 32: still needed", and its tooltip explains. The Keep column still starts from the next pick and
  upgrades plus 20 Dirt, as the milestone asks.
- **The purse after a Keep change.** The - and + and the Keep number make the purse look again.
- **Small ones.** The Bag's "Go to the camp" button is "Open the camp" (it only opens the card), and its camp picture's tooltip
  says so. The Gilly tabs are 4 px wider, so "What the mine gives" fits in compact. The Forge Stars line is shorter ("Each star
  +1% power, to +20%; a finish every 3.") and no longer runs into the Claim Journal. The stops and dig tests say rides are
  instant.

## M4: Trade Gold costs and hired diggers

The developer's choice 2 ("Gold + goods, plus diggers") and 6 (the incremental feel): the camp and the pick upgrades now cost Trade
Gold as well as dug goods, and Gilly hires out diggers who dig and haul while you are away.

### Trade Gold costs (`MineCamp.lua`)
- **What takes it.** Every camp building and level but the Clay Furnace (`MN.GOLD_SECS`), and every rank of the Whetstone, the
  Helmet Lamp and the Strong Haft. Picks, Forge Stars and decor take goods only, as before; the goods of everything are
  unchanged, so the pace to each pick did not move (below).
- **Sized in seconds of the paying cat's own income.** `TCF:MineIncomeNow()` is the cat's spots' Trade Gold a second with
  Renown, the Monument and the Hall's Prosperity (`TCF:MineSellIncome() * TCF:MineSellMult()`, never under `MN.SELL_FLOOR`), so a
  cost is the same share of time at every stage, as Gilly's prices and the by-hand clicks are. An hour of income is about seven
  minutes of clicking by hand (8.4 x), so nothing is out of reach, and a rich late cat still has to dig the goods: the gold
  never stands in for them.
- **The seconds:** the Kiln and the Mason's Bench 120 (2 minutes), the Timber Cabin 300, the Brick Furnace 600, the Kiln level 2
  900, the Mason's Bench level 2 1,200, the Dwarven Forge 1,800, the Stone Lodge 2,400, the Deep Anvil 3,600, the Assay Office
  3,600, 5,400 and 7,200 (2 hours). The Helmet Lamp 300, 900, 2,400; the Strong Haft 300, 1,200, 3,000. A Whetstone rank
  `MN.WhetGoldSecs(pick, rank)` = 20 x rank x pick number ^ 1.5, tidied to 10 s, at most 2 hours (the Old Kobold Pick's first
  rank 20 s, the Dwarven Pick's fifth 800 s, the Shadowforge Pick's fifth about 25 minutes, Deep picks to the 2-hour cap).
- **Paid with the last goods** (`TCF:MineHandIn`): the goods go in as before, in parts, from any cat; when the last ones are in,
  the cat that finishes it pays the gold (`TCF:MineProjectGold`, worked out from that cat's income then). Short of it, the goods
  stay handed in, nothing is lost, and the hand-in answers `"gold"`: "Everything is in but the Trade Gold: 1.2K (about 10
  minutes of this cat's income). This cat has 800." (`TCF:MineGoldWhy`). `sv.stats.goldPaid` counts what was paid.
- **Shown clearly.** The camp card's row has "+ 240 Trade Gold" under its button (white when this cat has it, red when short) and
  its tooltip says how long that is; Gilly's upgrade rows have it at the right of their name line ("Helmet Lamp 1 of 3, next:
  light reaches 5 cells ... 600 Trade Gold"), so the goods keep the whole "Takes ..." line; Your pick's Whetstone row has
  "+ 40 Trade Gold" beside its button; the side panel's NEXT has "and 600 Trade Gold" beside Hand in, and the button's tooltip
  says it too. A button says Build, Make it or Make only when the goods and the gold are both there; short of the gold it says
  Hand in (it hands in the goods), and once the goods are in it is off until the cat has the gold.
- **The first minutes.** The Clay Furnace takes none, so a new cat with no income yet never waits on gold for its first goal.
  The others are cheap early (2 to 10 minutes of income).

### Hired diggers (`MineDiggers.lua`, `UI_MineDiggers.lua`)
- **Where.** Gilly hires them out from the first Clay Furnace (`MN.DigOpen`). They belong to the whole account (`db.mine.dig`)
  and work old faces of their own in a layer the account has reached (the world grid never changes: the player's tunnels stay as
  they are, and the page says so): the deepest their Deeper rank allows (from the Copper Seams, one
  layer a rank, on into the Deeps, never past `MN.ReachedMax`), or one the player picks with < and > on their page.
- **What they bring up.** A layer's own mix (`MN.DigYield`, made from the layer's recipe: its rock by weight with its drop,
  second good and extra, its ore veins with the doubles and the stone they carry, its seams and gems), the same goods the cat
  digs there, a Deep's own goods too. Worked out as averages with the parts carried over (`frac`), so it is the same every time.
- **How fast.** A quarter of the pick's power (`MN.DIG.SHARE`, the pick with its Whetstone): each digger swings
  `ceil(H / power)` times at 2.5 s (rock and ore weighed by their share), then carries the goods to the cart, 90 s a trip
  (`MN.DIG.CARRY`), both divided by the Faster rank's speed (1, 1.2, 1.35, 1.5; M8: 1, 1.1, 1.2, 1.3). So the crew digs a few blocks a minute
  whatever the rock: 8 diggers with every upgrade at most 7.8 blocks a minute (M8: 6.75) (soft old rock the most), against the cat's 20
  to 120.
- **When.** By the clock (`TCF.ProfNow`, like the profession spots): while you play, while you play another cat and while you
  are away, at most 24 hours at once (`MN.DIG.AWAY_MAX`), **one cartload a day**: their cart holds 1, 2, 3 or 4 hours (M8: 30 minutes, 1, 1.5 or 2 hours) of their
  work (the Bigger cart rank), they stop when it is full, and in each of their days they dig at most that much however often the
  haul is taken (`d.dayT`, `d.dayW`; `MN.DigDayLeft`). Their day starts when they first work after the last one ended and lasts
  24 hours (`MN.DIG.DAY`); a stretch away that runs past its end starts the next day there. A clock that went back counts nothing
  until it passes the time already counted. They are counted
  every 5 seconds from the professions tick, once a second near the surface or with her card open, and before every change
  (a purchase, a new layer, Take the haul).
- **Take the haul** empties the cart into the Bag of the cat you play (the Bag's stack limit applies as for any good).
- **The upgrades**, for Trade Gold in seconds of the paying cat's income (`MN.DigUpgradeSecs`), sized against a real day (a cat
  whose spots run around the clock earns about 86,400 s of income a day): the n-th digger 900 x 2 ^ (n - 1) (15 minutes to 32
  hours, 8 diggers, 229,500 s in all); Faster 7,200, 28,800, 86,400 (2 hours, 8 hours, a day); Bigger cart 3,600, 21,600, 64,800;
  Deeper rank r 900 x 1.5 ^ (r - 1) (tidied), at most 12 hours a rank (about 29,000 s down to the Molten Core). Hire, Faster and
  Bigger cart come to about 442,000 s, about five days of a cat's income.
- **The tally** (`blocks`, `goods`, `taken`) and, on login after more than a minute away, one chat line: "While you were away
  your diggers dug 1,234 blocks in the Silver Stream and hauled 1,520 goods to their cart at Gilly's stall." and, when it is
  full, "Their cart is full: take the haul at Gilly's and they dig on.", or when the day's cartload is dug, "That is today's
  cartload: they dig again in about 5 hours." (`MN.DigAwayText`, from a wrap of `TCF:ProfessionsTick`).
- **The save.** `db.mine.dig` is made only when something needs it (a hire, the boosts), so a 1.9.0 save loads with none and
  nothing else changes; `MN.DigRepair` (run from `MN.SaveRepair`) clamps junk. `sv.stats.goldPaid` is repaired too.

### On screen
- **Their cart** stands on the grass just east of Gilly's stall once she has diggers for hire (camp_build's `digcart`: a mine
  cart with a ginger digger kitten in a miner's helmet, `tools/mine_gilly_art.py`), with a heap of goods in it (`dighaul`)
  while it holds any. Pointing at it says what is in it; a click opens their page. The decor slots start two columns further
  east (`UM.SlotCol`), past the cart; a placed piece keeps its slot.
- **Gilly's card has a fifth page, Your diggers**, after Picks and upgrades: their picture, "3 diggers in the Copper Seams",
  their blocks a minute, the cart's bar ("Cart: 96 goods, 67% full"), how long until it is full or how much of the day's
  cartload is left ("One cartload a day: they dig about 1 hour more today.", "They dug today's cartload and dig again in about
  19 hours."), Take the haul, the layer
  they dig with < and >, the four upgrades (each with what it does next and its Trade Gold on its name line, white or red), the
  tally and a line on what they are. Before the Clay Furnace the page says when she has diggers. Refreshed once a second while
  it shows.
- What the mine gives' Trade Gold line now says what Trade Gold buys in the mine.

### Numbers (`tools/mine_sim.py`, a Mage, the typical player 0.85, seeds 1 to 3, 46 active hours)
The bot earns the cat's income (the floor, 2 a second, for its new cat) while it plays and while it is away, pays the Trade Gold
costs (it goes up to hand in only when it has the gold), and with diggers buys digger upgrades with whatever is over the next
goal's and the upgrades' next ranks' gold (cheapest first), sends them to the layer where they dig the most of what its goal is
short of, and takes their haul on each visit to Gilly. `--nodiggers`; `--away H --session S` for H hours away after every S
active hours. (After the M4 review: one cartload a day, the 1 to 4 hour cart, the 90 s trip, Faster to 1.5 and the costs sized
against a day of income.) (M8: this bot looked at its diggers only when it handed in a goal, so it bought Deeper ranks late and its
crew stayed in shallow layers. A bot that looks on every visit to Gilly, as a player does, measured much more: see M8, which
changed the cart and Faster.)

| Active hours to | no diggers | play only | 2 h a day | 1 h a day | 40 min a day | 30 min a day | 4 x 30 min a day |
|---|---|---|---|---|---|---|---|
| Miner's Pick | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 |
| Tunneler's Pick | 5.3 | 5.3 | 5.3 | 5.2 | 5.2 | 5.2 | 5.2 |
| Dwarven Pick | 12.4 | 12.3 | 12.3 | 12.3 | 12.4 | 11.8 (6%) | 12.0 (4%) |
| Titan-Forged Pick | 20.2 | 20.1 | 19.9 | 19.0 (6%) | 18.8 (7%) | 18.0 (12%) | 18.2 (11%) |
| Shadowforge Pick | 30.3 | 30.2 | 28.8 (5%) | 27.7 (10%) | 28.0 (9%) | 27.1 (12%) | 26.9 (13%) |
| Magmaforged Pick | 42.8 | 42.6 | 39.4 (9%) | 37.3 (15%) | 37.3 (15%) | 36.2 (18%) | 36.9 (16%) |

The flags: 2 h a day `--away 22 --session 2`, 1 h `--away 23 --session 1`, 40 minutes (the 1.9.0 notes' typical player)
`--away 23.3333 --session 0.6667`, 30 minutes `--away 23.5 --session 0.5`, four 30-minute check-ins 6 hours apart `--away 5.5
--session 0.5`. "(n%)": how much sooner than with no diggers (its hours / these hours - 1). The no-diggers column is the
builder's runs (the gold costs, no diggers).

- **The gold costs do not slow anything**: 30.3 hours to the Shadowforge Pick against 30.6 in the 1.9.0 notes (the bot pays
  every cost from its income without waiting on it).
- **The diggers** add 1% to the blocks the cat digs for a bot that only plays (46 hours in two days of the clock: two
  cartloads), 11 to 13% for 2 hours a day, 18 to 21% for 1 hour, 21 to 26% for 40 minutes, 28 to 30% for 30 minutes and 15 to
  21% for four check-ins a day. Most of it is old, soft rock: the first three picks come no sooner, the Magmaforged Pick 9 to
  18% sooner, so every pattern is well under the asked 20 to 30%. Before the review (only the cart's 6 hours as a limit) the
  same patterns gave up to 37%, and with the day's cartload but a 6-hour cart the 30-minute player still got 30% (seed 1).
- **The climb**: the 1-hour-a-day bot (at the floor income) hires its first digger at 28 active minutes, four more with the
  first Faster and two Bigger cart ranks on day 2, the sixth and seventh with the rest of Faster and Bigger cart on day 6 and
  the eighth on day 12 (the 30-minutes-a-day bot: days 2, 3 and 11); a bot that only plays has 6 diggers after 42 hours. Before
  the review everything but Deeper was bought on day 1 or 2.
- **Selling.** Their haul sells for 0.04 to 0.05 x income per active second for the 2-hours-a-day player and 0.05 to 0.13 x
  for the shorter daily players (that is offline work, like the profession spots'). The most a minute of their haul can pay,
  every digger and upgrade, any layer down to one under any pick's home (picks 1 to 60), smelted where it can be: 0.234 x income
  (`MN.DIG.CARRY` 90, Faster 1.5; it was 0.32). The 1.9.0 notes' worst minute for the cat itself is 8.14 x (a Warrior with
  everything in a one-swing Deep), so the two together come to at most 8.37 x, under by-hand gathering (8.4 x).
  `test_mine_diggers.py` holds the crew's minute under 0.25 x and the sum under 8.4 x, and the crew under 8 blocks a minute
  (7.8 at most).

### Tests and tools
- `tools/tests/test_mine_diggers.py` (new): the cart art cells; the gold costs (every build but the Clay Furnace, every upgrade
  rank, none on picks and decor, the seconds times the income with Renown, the Whetstone's curve, durations said plainly); paid
  with the last goods, short of it the goods stay in and a Warrior can finish what a Mage handed in; Smelt and make waits for the
  gold; the diggers closed before the Clay Furnace (no save table), the hire's cost, a hire with no gold refused; Deeper never past
  reached, the layer the player picks; a block's seconds; each layer's goods and a Deep's; ten minutes of work, the cart filling
  and waiting, a clock that went back, Take the haul, at most the cart; the selling ceiling and the crew's top rate over picks 1 to
  30; the login line and none when no time passed; junk repaired; on screen the cart and heap, the readout, a click to their page,
  the page (crew, cart, Take the haul, Hire, the cost in red when short, the layer arrows, everything hired, the closed line); the
  camp card's gold; the boosts; every line measured; plain text; a 1.9.0 save (no diggers, the Mason's Bench's 1.9.0 Rough Stone
  kept, finished with its Copper Bars and gold, a digger hired).
- Changed: `test_mine_camp`, `test_mine_gilly`, `test_mine_ftue`, `test_mine_ladder`, `test_mine_stops` give their cats Trade
  Gold (builds and upgrades take it now); `test_mine_gilly`'s width check counts a texture as two letters and colour codes as
  none; `test_mine_backdrop`'s texture budget counts the cart, its heap and their page (18 more); `tools/mine_sim.py` (above).
  The full harness exits 0.
- Test boosts (group "Mine"): "Mine: every digger and digger upgrade", "Mine: the diggers work 8 hours (as if you were away)",
  "Mine: no diggers (none hired, an empty cart, no tally)", "Mine: Gilly's diggers page (the cat goes up)". Test New day
  (`TCF.RegisterTestDayReset("minediggers")`) starts their day's cartload again; they have no week reset.
- Renders (normal and compact): the diggers page early, late and before the Clay Furnace, the cart by the stall, the camp card's
  gold, Gilly's upgrades with gold, What the mine gives.

### The M4 review
- **The pace for short daily players.** Only the cart limited their offline work, so it refilled every time the haul was
  taken: at 40 or 30 minutes a day, or with several check-ins a day, the Magmaforged Pick came 34 to 37% sooner. Now they dig
  one cartload a day (above), the cart holds 1 to 4 hours (was 6), the trip to the cart is 90 s (was 70) and Faster tops out at
  1.5 (was 1.6). Measured on the five daily patterns: 9 to 18% sooner at the Magmaforged Pick (none for a bot that only plays).
- **Your pick's Whetstone row** showed no Trade Gold, gave "Still to come: ." when only the gold was missing, said the bare word
  "gold" when pressed again, and could not finish a rank whose goods were in. It shows "+ 40 Trade Gold" beside its button (white
  or red), its button finishes the rank once the goods are in and the cat has the gold (the rule of Gilly's rows), its tooltip
  says the gold, and a hand-in short of the gold says "Everything is in but the Trade Gold ..." (`TCF:MineGoldWhy`).
- **The digger upgrades were used up on day 1 or 2.** Their costs were small next to a day of offline income (86,400 s). They
  are sized against a day now (above): about five days of income for Hire, Faster and Bigger cart, the eighth digger alone a
  day and a third. The camp's and the pick upgrades' gold stays as it was: their goods pace them, the gold rides along.
- **Labels and layout.** Build, Make it and Make show only when the goods and the gold are both there (the camp card, NEXT,
  Gilly's upgrade rows, Your pick); short of the gold the button says Hand in. Gilly's upgrade rows have the gold at the right of
  the name line (the name line is shorter: "Helmet Lamp 1 of 3, next: light reaches 5 cells"), so no line runs into the row
  below; `test_mine_gilly`'s name width is 276 px.
- **Selling** (above): the crew's top minute is 0.234 x, and with the cat's worst minute 8.37 x, under 8.4 x (the old notes
  compared it with the old 3 x cap).
- **Wording.** The page and the player notes say the diggers "work old faces of their own in a layer you have reached, so your
  tunnels stay as they are" (nothing in the world grid changes).
- Tests: `test_mine_diggers` checks the day's cartload (an empty cart does not give more today, a new day does, several hauls a
  day add up to one cartload, a stretch away into the next day, New day), the cart's line through the day and the cart's
  readout while they rest, the selling ceiling with the cat's worst minute, the Kiln row's and NEXT's Hand in and Build, Gilly's
  Whetstone row's gold and label, and Your pick's Whetstone from Hand in short of the gold to Make. Renders (normal and compact)
  of the diggers page working, with an hour left today, resting and full, Gilly's upgrades with gold, Your pick's Whetstone
  short of gold, NEXT with gold, the camp card and the cart on the grass.

### Needs your OK
- **The diggers' pace** (M8 measured it again with a bot that buys Deeper as soon as it can, and changed it: see M8): one cartload a day, a 1 to 4 hour cart; the Magmaforged Pick 9 to 18% sooner. Knobs if you want more:
  `MN.DIG.CART_HOURS` (a 6-hour top rank gave 30% for the 30-minute player) and `MN.DIG.CARRY`.
- **A bot that only plays** gets almost nothing from them (two cartloads in two days of the clock): they are for time away.
- **The goods of builds and upgrades did not shrink** with the gold added ("Trade Gold plus some dug goods"): smaller goods would
  move the pace, which you asked to keep. Say if you want them lighter.
- **Forge Stars and decor take no gold**: the milestone names buildings, levels and the pick upgrades.

## M5: clarity

The developer said: "the mine is confusing. there's a lot of tabs and not really much explanation on how to get things. like how
do you even get the upgraded pickaxe?" and "people loved the professions game cause it's like an incremental game". M5 answers
"what do I do next and where is it" on one card that is always on screen, puts the camp's tabs into two cards, and explains the
mine on one page.

### The goal card (`UI_MineGoals.lua`, `MineGoals.lua`)
- It takes the side panel's top (206 x 210 px) in place of the 1.9.0 camp picture and NEXT. It shows one goal: First steps for a
  new mine, then the next build or pick (`MN.NextGoal`, the 1.9.0 order), then the Deep picks without end.
- Its head: the goal's picture (the pick, or the building at its new level from `camp_build.tga`), "YOUR GOAL" (or "A NEW MINE"),
  the name, and a short line ("Power 1.8, for the Deadmines", or the building's line when it fits, else "Your camp's next
  building.").
- Its steps (`MN.GoalSteps`), down to the ore: every dug good first ("Dig Tin Ore", with where it is found under it: "In the
  Deadmines, also the Copper Seams"), then what is smelted, fired or cut ("Smelt Bronze Bars", "At the Clay Furnace"), the Trade
  Gold when the goal takes any ("From your professions' spots and Gilly's sales"), then where it is finished ("Have it made at
  Gilly's, up top by the mine mouth", or "Build it, from this card or your camp, from anywhere"). Each has a tick box, a count
  ("6 / 80", "12.3K / 150K" past five figures) and a thin bar; a done step turns green.
  - The counts are what was handed in plus this cat's Bag (`MN.Paid`), down to the ore: `MN.ProjectNeeds` (1.9.0's NEXT rule).
  - The goods that make another good of the goal (the Copper and Tin Bars of the Bronze) stay on All goals; the card has six
    rows, and past six the done steps go first, then the last row says "3 more steps" and opens All goals.
  - Where lines fit their 182 px: past that they keep the part before ", also" or ", from" (`UM.FitWhere`).
- The lit step is the first one not done; a click on a step lights it (for Show me). Its tooltip has the good's own tooltip.
- Three buttons: Show me, All goals, and the goal's own:
  - a build: Build when the goods and the Trade Gold are there, else Hand in; it smelts and fires what it can first
    (`TCF:MineSmeltAndMake`, Gilly's Smelt and make), from anywhere;
  - a pick: Go up (See Gilly when the cat is on the grass), to her Picks page;
  - First steps: Build once the Clay Furnace's goods are in hand.
- The panel looks again when anything it reads changes (`UM.PanelSig`: now also First steps and whether the cat has the goal's
  Trade Gold), never a frame.
- The rest of the side panel moved down: the pick at 220, the layers at 262 (their line can take two), the tool row at 312 with its names under it.

### First steps (`MineGoals.lua`)
| Check | Ticked by |
|---|---|
| Dig through the grass | the first block broken (or a mine that dug before) |
| Dig Copper Ore, 5 | Copper Ore dropped (the miner's "drop" events) |
| Open the burrow's chest | the kobold burrow's chest ("chest" event, the burrow), or its cell already dug (`MN.BurrowChestDug`) |
| Place a candle | a candle or lantern placed |
| Go up and meet Gilly | Go up, or her card opening |
| Build the Clay Furnace | the camp (its count: the 100 goods it takes, handed in or in the Bag) |

- The miner's events are read by wrapping `Miner:Emit`, `Miner:GoUp` and `TCF:MineHandIn`, so the rules count them without the
  screen, as the bot or a test does.
- When all six are done the account gets **1,000 TapCoins once** (`db.mineFirstPaid`, beside `db.mineLayerCoins`, outside the
  mine's save, so a mine started over never pays them again), a chat line and a float "First steps done: +1,000 TapCoins".
- The save: `sv.first` (`dig`, `copper` 0 to 5, `chest`, `candle`, `gilly`, `done`, `old`). A new mine starts with an empty one.
  A save without it (1.9.0) gets one when read: past the Clay Furnace it is done and `old` (no First steps, no TapCoins); before
  it, First steps start, with what that mine already did ticked as it happens next. The burrow's chest is once per world, so a
  mine that opened it already (1.9.0, or First steps started again) has it ticked: `sv.stats.chests` above 0 when the save gets
  its `sv.first`, or the chest's cell dug in the save (read from its one chunk string, again only when that string changes). A broken one is repaired (`MN.SaveRepair`).
- About 15 minutes: the bot (`tools/mine_sim.py`, seeds 1 to 3) builds the Clay Furnace at 11.7, 12.9 and 12.0 minutes; a
  candle and one Go up add about a minute. The bot places no candle and never presses Go up, so it never finishes them (and gets
  no TapCoins); its pace is unchanged.

### Show me (`UI_MineGoals.lua`)
- It marks the way to the lit step and never moves the cat. The dots go from the cat down (or up) its column to the target's row,
  then across, a dot every half cell, only those in view (60 at most), with a ring round the target when it is in view and a label
  ("The burrow's chest", "4 rows down, 1 to the left") by it or at the playfield's edge toward it. The hint line says what to do
  ("Showing the way to the kobold burrow's chest. Dig along the dots.").
- What it points to:
  - a dug good: the nearest cell in view whose ore gives it and that the cat has seen (lit now or remembered, `s.lit`/`s.known`):
    never ore it has not seen. None in view: in its layer it says so ("Rough Stone comes from the rock all round you here. Dig
    anywhere in this layer."), else the dots go to the top of the nearest layer it is found in (below first), and the mark
    goes once the cat is in that layer;
  - First steps: the grass under the cat, the nearest Copper Ore seen (else the streak under the mouth), the burrow's chest, the
    candle button (glowing, the candle chosen; with no candles, a line that the burrow's chest has them), Go up glowing (on the
    grass, Gilly's stall), the Clay Furnace's goods;
  - a made good: opens the Make list on For my goal; a building the goal waits for: the Camp board;
  - Gilly: Go up glows (on the grass, her stall is marked); Build: the goal's button glows; Trade Gold: a line on where it comes
    from.
- A second press, the step done, the goal changed, or 90 seconds take the mark away.

### All goals (`UI_MineGoals.lua`)
- A card over the playfield. Left: the goal with every step (the goods that make its goods too, indented), the long where line
  (`MN.GoodWhere`) when it fits, Show me and the goal's button. Right: the road ahead (`MN.GoalRoad`), every goal from First
  steps to three Deep picks past the named ones, done (green), now (gold) or ahead, each with its line and, in its tooltip, what
  it takes and its Trade Gold. Twelve rows, the wheel scrolls, and it opens with the goal now third from the top.
- **Compact**: the HUD's first line is the goal ("Goal: Brick Furnace. Dig Clay, 32 / 150"), and a click on it opens All goals,
  which has Show me and the goal's button.

### Fewer tabs: the Make list and the Camp board (`UI_MineCamp.lua`)
- The camp card's five tabs (Build, Smelter, Kiln, Mason's Bench, Decor) are two cards in one frame:
  - **Make**: every recipe of the furnace, kiln and bench in one list, with filters on the left: Everything (what this cat can
    make now first, then what the camp can make, then what waits for a building), the furnace (named for its level: Clay Furnace,
    Brick Furnace, Dwarven Forge), Kiln, Mason's Bench, For my goal (only what the goal still needs you to make, down to the bars). It
    opens on For my goal while the goal needs anything made.
  - Each row: its building at the right of its name, what it makes from what, what it is for ("For your goal: the Miner's Pick
    needs 160. In your Bag: 12." in green, or its use), and Make 2 / Make 64 (one batch, and all the Bag allows while keeping
    what the goal needs: `MN.RefineAll`). A locked row names its building and cost ("Build the Brick Furnace first: 150 Coarse
    Stone and 2 more.") and its button, Build it, opens the Camp board.
  - **Your camp** (the Camp board): Build and Decor as before.
  - A button at the bottom of the left column goes from one to the other; Make and Camp on the bar below open them from anywhere.
- No "Smelter" is shown: the camp building's name is "Furnace" (`MN.CAMP`, the key stays `smelter`), the plot says "A plot for
  the Clay Furnace", the pick message says "Gilly had your ... made.", the daily Smelter's Shift is Furnace Shift (a saved one is
  renamed on load, `TCF.QUEST_RENAMED`, Quests.lua `replaceGone`), the Strong Haft's tooltip too.
- A click on the furnace, kiln or bench on the grass opens the Make list on its filter; the home and the late buildings open
  the Camp board.

### How it works (`UI_MineGoals.lua`)
- One page over the playfield, eight parts with their icons: Dig, Collect, Make, Gilly, Light, Your other professions (naming
  this cat's own crafting profession: Tailoring for a Mage, Blacksmithing for a Warrior), Your camp, Diggers.
- It opens by itself once, on the first visit (`sv.tips.how`). An account that dug before 1.9.1 sees the card that says Gilly is
  new first, and How it works the next time the mine opens; so does a player whose welcome back card is up. How it works on the bar below opens it at any time.
- Simple drops moved onto it (1.9.0 had it on the bar below).

### The bar below, the tool row, the readout
- The haul bar's buttons: Go up, Back to the face, Make / Map, Camp, How it works. Bag: Mine goods went (the Bag button on the
  left opens the same tab).
- The tool row has its names under it: Ladders, Candles, Lanterns, Fill hole (and Stops), in the side panel and, smaller (26 px
  buttons, 8 pt names), in the compact HUD.
- Here and Below left the side panel: the pick's tooltip has both ("The rock of this layer, top to bottom: Here: 3-4 swings.
  Below, Deadmines: 6-8 swings."), and a rock block's readout ends with the layer below's when it has room ("Sandstone, 2
  swings, drops 1 Sand, 35% Rough Stone. Below, Deadmines: 4-5 swings.").

### The Pick Ladder's extras only once they apply (`UI_MineLadder.lua`)
- Your pick (on Gilly's card) shows this layer's Mastery once the account made the Miner's Pick (or the layer has a rank), the
  Forge Stars and the finish once the Deep Anvil can be built (or a star or finish is had), and the Claim Journal once a curio
  is found. The sections under a hidden one move up into its room (`UM.LadderRelayout`).

### Every good's tooltip (`UM.GoodTip`)
- Wherever a good shows (the haul bar, the Bag's Mine tab, Gilly's Sell rows, the Make list, the goal card), its tooltip says
  where it is found (`MN.GoodWhere`), which professions use it ("Used in: Cooking and Leatherworking.", every profession whose
  recipes, dyes, dishes or bandages take it, not only the cat's own: `MN.GoodProfs`), what it is for, and what Gilly pays ("Gilly pays
  0.094 Trade Gold each. Goods from deeper layers sell for more.").

### Numbers
| | |
|---|---|
| Textures made when the mine opens | 5,794 (M4: 5,624): the goal card, Show me's 60 dots, ring, label and glow, All goals and How it works, less the camp picture and NEXT |
| The goal card set again (the Brick Furnace's 11 steps) | 0.15 ms (the whole side panel 0.20 ms), on a change only |
| All goals set | 0.19 ms; the Make list 0.25 ms (Everything), 0.18 ms (For my goal) |
| A frame with Show me on | 0.11 ms, no garbage (0.00 KB over 60 frames) |
| A cat standing with the goal card | no garbage |
| First steps | 1,000 TapCoins once per account, about 15 minutes |

### Tests and tools
- `tools/tests/test_mine_goals.py` (new): First steps in the rules (each check by its event, the furnace by the camp, 1,000
  TapCoins once and not again, the boosts, a 1.9.0 mine past or before the Clay Furnace, a broken and a junk `first`); the goal
  as steps (their order, lines, counts and where, the Kiln's gold step, the road and its Deep picks, every good's where and the
  professions); How it works (once, the moved card first for an older mine, eight parts, the cat's own profession, Simple drops,
  no clicks through it); the goal card (First steps, the lit step, a click on a step, Build); Show me (the burrow's chest, the
  grass, the candle and Go up glowing, the nearest seen Copper Ore with its ring, unseen ore never shown, the layer below and the
  mark gone once there, a made good to the Make list, never moving the cat, no garbage); the Brick Furnace's "more" row to All
  goals, its inner steps, the road's now, the wheel; compact (the goal line, All goals, the HUD's names); the tool row's names;
  Below in a rock's readout; every good's tooltip; the Pick Ladder's extras; no frames once built, no garbage standing; no
  Smelter on the Make list; every line measured (names, lines, steps, where lines, the HUD line, the road, How it works); plain
  text, no "Workshop" and no "Smelter" in the new files' strings.
- Rewritten: `test_mine_ftue` (How it works on the first visit, First steps ticked as the player goes, the goal card's Build,
  meeting Gilly paying 1,000 TapCoins, her Picks page making the pick, the Bag button for the badge hint) and `test_mine_camp`'s
  screen part (the Camp board and the Make list: the filters, no Smelter, the rows' building, lines and Make 1 / Make 5, a
  locked row's Build it, For my goal, Everything's order, the goal card's counts and Build; every row of both cards measured).
- The others follow: `test_mine_screen` and `test_mine_swings` (the hit lines from `U.HitLines`), `test_mine_balance` (the goal
  card's lines in place of NEXT's), `test_mine_gilly` (the goal card's Go up, the compact goal line, the moved card's words, the
  camp card's keys), `test_mine_diggers` (the goal card's gold step and Build), `test_mine_stops` (a camp picture of its own),
  `test_mine_price` (the tooltip's where and deeper lines), `test_mine_backdrop` (the texture budget, +170).
- Test boosts (group "Mine"): "Mine: First steps again, with their TapCoins", "Mine: finish First steps", "Mine: How it works
  opens again next time the mine opens", "Mine: All goals", "Mine: open the Make list"; "Mine: start over as a new player" also
  clears `db.mineFirstPaid`. Nothing here has a day or week reset.
- Renders, normal and compact (harness renderer, with SetFont sizes and one-line strings honoured in a copy,
  `scratchpad/m5/wrender5.py`): a new player with How it works open and closed, First steps with Show me on the burrow's chest,
  the Miner's Pick with Show me, All goals (the Miner's Pick and the Brick Furnace), the Brick Furnace on the card, the Make list
  (For my goal and Everything), the Camp board, a late cat in Blackrock Depths with five tools.

### Finishing M5
- **Show me and the wavy borders.** A layer's top row is not where it starts in every column (the borders wave), so pointing at
  `lay.top` could stop short. Show me now points at the first row of that layer in the cat's own column (12 rows either way),
  and the mark goes once the cat stands in that layer.
- **Seed-proof tests.** The full harness found three seeds the new tests depended on: the FTUE test tops the shaft's Copper Ore
  up to five (some streaks give fewer), the goals test accepts a nearer seen ore the seed put beside the cat and checks only that
  the unseen one is never shown, and the FTUE test opens the burrow's chest from a ladder beside it when the burrow's floor has
  holes (seed 55555 failed there on the M4 code too). Checked on 14 seeds.
- **The welcome back card first.** A player back after a week sees the welcome back card, and How it works the next time.

### The M5 review
- **First steps could never finish on a 1.9.0 mine that had opened the burrow's chest but had no Clay Furnace.** The chest step
  was ticked only by a new "chest" event, and the burrow's chest never comes back, so the card stayed at 5 of 6, the next goal
  never showed and the 1,000 TapCoins never came. The chest step now counts a chest the mine already opened (above). Test: a
  save made by the released 1.9.0 code, the chest opened and no furnace (`tools/tests/fixtures/mine_190_chest_save.lua`, made
  by `tools/tests/make_mine_190_chest_save.py` from `git archive v1.7.17`), loads with the chest ticked (2 of 6), finishes with
  the Clay Furnace, pays the 1,000 TapCoins and moves on to the Miner's Pick; First steps again keep the chest ticked.
- **Who makes the pick.** The Clay Furnace's line said it "makes the Miner's Pick" and the pick's chat line "Your camp's
  furnace made the ...". Gilly has your pick made, so they say "Smelts Copper, Tin and Bronze Bars." and "Gilly had your ...
  made. Its rock breaks in fewer swings now."
- **No Smelter shown.** The daily Smelter's Shift is Furnace Shift (above). The 1.9.0 news and patch notes keep the old name.
- **All goals' road notes fit.** Three building lines were wider than the 272 px note: "Cuts stone. Makes Mortar, Potting Soil
  and Iron Lanterns.", "Carves the Kobold Statue, Titan Pillar and Miner's Statue." and "Smelts Thorium, Sulfuron, Elementium
  and the Deeps' bars." The test measures every note the road can show (each building level and each pick, to 266 px).
- **For my goal's heading** reads "What to make for your goal, the Miner's Pick." (was "still needs made").
- **Show me's layer label** names the row the ring is on ("The Silver Stream Mine starts at row 98"), and "ends at row" with
  "Head up along the dots." when the layer is above the cat.
- **The goal card's step lines.** A step's line had a fixed 120 px. It now has the room its count leaves (178 px less the
  count and 10 px), so "Dig Copper Ore" beside "0 / 5" has 143 px. A Deep's long names beside four-figure counts ("Smelt
  Crystalline Bars III" and "2,070 / 2,070") did not fit at all: such a line drops its verb ("Crystalline Bars III", the where
  line says where it is made), and if it still does not fit, the line and its count are a size smaller (9 pt). The test walks
  every goal from the Miner's Pick through the Deeps with commas in the numbers and checks each row's line and count fit side
  by side (134 rows, 3 a size smaller).
- **A good's tooltip** says "Used in: Herbalism and Tailoring." (every profession whose recipes use it), not "Your
  professions", which named professions the cat may not have.
- Renders (normal and compact): a Deep goal on the card and on All goals, and a 1.9.0 mine with the chest opened
  (`scratchpad/m5fix/out/`).

## M6: the town bonus and the ties with the professions

The developer asked: "Does the camp give us buffs on our other professions or something? is there any benefit? if so it doesnt say
in the game." and chose the town bonus (decision 3). 1.9.0's rule "the camp gives no power" is gone: the code comments
(`MineCamp.lua`, `MineStops.lua`) and the 1.9.0 notes (`notes/1.9.0/mine.md`, `mine_design.md`) say 1.9.1 changed it.

### The bonus (`MineStops.lua`, `Professions.lua`)
| Stage | Needs (as in 1.9.0) | Every cat's profession Trade Gold |
|---|---|---|
| Camp | | +0% |
| Hamlet | Clay Furnace, Kiln, Mason's Bench, Timber Cabin | +1% |
| Claim Town | Stone Lodge, Dwarven Forge, 6 decor | +2% |
| Boomtown | Deep Anvil, 3 Cart Stops, 12 decor | +3% |
| Deep City | Deep 5, 20 decor | +5% |

- `MN.TOWN[i].bonus`. `TCF:MineTownBonus()` reads the account's `db.mine.town` as it is (no repair: `TCF:EarnGold` calls it),
  so a missing, broken or junk stage is a plain camp and a stage past the last is Deep City. `TCF:MineTownMult()`.
- `TCF:EarnGold` multiplies by it after Renown and the Monument, like the Monument: every cat's spots, hand clicks, orders, plain
  sales of materials and crafted gear, Faire, Workshop, the lot. Another cat on the account has it too (the mine is the account's).
- **The mine's own sales are left out**, so it never feeds itself: `MineTrade.lua`'s sale sets `self.mineSale` around its one
  `EarnGold` (in a pcall, so the mark is always cleared). Renown, the Monument and the Hall of Renown count on them as before,
  and `TCF:MineSellMult` (the price shown, the gold costs' "seconds of income") has no town in it. So the Trade Gold costs, sized
  in seconds of income, are a little cheaper in real time for a cat with the bonus.
- The Goldsmith's Exchange prices a coin in seconds of "income as EarnGold pays it" (`TCF:ExchangeIncome`): the town is in it
  now, so it stays the same number of seconds.
- **Renown at a sale stays sane.** Renown is the square root of the run's Trade Gold below the knee (25,000) and its fourth root
  past it, so Deep City's +5% Trade Gold is +2.47% Renown below the knee and +1.23% past it (the test: 2,000 becomes 2,049, and
  70,710 becomes 71,578). Professions open about 5% sooner in a run. The Monument gives 1% a tier on the same scale, up to tier 300.
- Growing says it: the chat line ends "Every cat's professions now earn 1% more Trade Gold.", the float says "Your camp is a
  Hamlet now: +1% Trade Gold".
- 1.9.0 saves: the stage is what the save had, raised (silently, as in 1.9.0) to what its camp has met, and the bonus follows it
  at once. Nothing else is stored.
- Cost: none measurable (about 4 microseconds an `EarnGold` call either way), no garbage.

### Where it shows
- **The Professions page.** The camp sign (the header's small camp picture) has "+1%" to "+5%" in green on its corner once the
  camp is a Hamlet (the Renown line had no room: it already reaches under the sign in compact). Its tooltip says "Town bonus:
  your Claim Town gives every cat's professions +2% Trade Gold. Next, Boomtown: +3%." (a plain camp: from +1% for a Hamlet up
  to +5% for a Deep City), then the ties: "Its goods go into recipes with the pick badge, daily quests, the weekly Claim
  Foreman, Weekly Commissions and guild work orders. Warriors and Paladins dig 10% faster there." The Trade Gold tooltip (the
  gold and Renown at the top right) adds "Your mine's Claim Town adds +2% to every cat's Trade Gold."
- **Gilly's What the mine gives**, seven sections now, each two lines (a plain camp's town bonus three): Better picks; Town
  bonus (its title "Town bonus: +2% Trade Gold", the stage's bonus, "not your sales to Gilly", and the next stage with its bonus
  and what it still needs, `MN.TownNextLine`); Your professions; Quests and orders; Trade Gold; TapCoins; For looks.
- **How it works**: Your camp says the bonus by stage ("... up to +5%. Your Claim Town gives +2% now."), and Your other
  professions every tie.

### Every tie between the mine and the professions, and where the game says it
| Tie | Where it shows |
|---|---|
| The town bonus | the camp sign and its tooltip, the Trade Gold tooltip, What the mine gives, How it works, the growth line and float |
| Mine goods in recipes (Sharpening Stones, kits, spellthread, vials, Potting Soil, bait, dyes) | the pick badge in the crafting lists (1.9.0), each good's "Used in:" tooltip (M5), What the mine gives, How it works, the sign's tooltip |
| Rock Salt in cooking | the pick badge on the salted dishes and its tooltip line (1.9.0), What the mine gives ("Rock Salt counts as Mild Spices") |
| Daily quests and the weekly Claim Foreman | the Quests page (1.9.0), What the mine gives, How it works, the sign's tooltip |
| Weekly Commissions' Building materials | the Commissions page and its tooltip (1.9.0), What the mine gives, How it works, the sign's tooltip |
| Guild work orders for mine goods | new: the order's icon wears the pick badge, and its tooltip says it is a good from your mine, where it is found, the professions that use it and Gilly's price; What the mine gives, How it works, the sign's tooltip |
| Warriors and Paladins swing 10% faster (`MN.N.FAMILY`) | new: the pick's tooltip for a Warrior or Paladin ("Your Warrior swings 10% faster here, as Warriors and Paladins do: a swing takes 0.36 s."); What the mine gives (a Warrior reads "Your Warrior swings 10% faster here."), How it works, the sign's tooltip |

### Numbers
| | |
|---|---|
| The bonus | Hamlet +1%, Claim Town +2%, Boomtown +3%, Deep City +5% |
| Renown at a sale with +5% | +2.47% below the knee, +1.23% past it |
| The mine's pace (`tools/mine_sim.py`, a Mage, 0.85, seeds 1 to 3, 46 h; the sim's income now has the town in it) | unchanged: play only 5.3 / 12.3 / 20.1 / 30.2 / 42.6 h to the Tunneler's, Dwarven, Titan-Forged, Shadowforge and Magmaforged Picks, 1 h a day 5.2 / 12.3 / 19.0 / 27.7 / 37.3 h, as in M4 (the bot never waits on gold) |
| Textures | the Professions page has 7 more (the sign's backing and six order badges), built with the window; the mine screen's own are as in M5 |

### Tests and tools
- `tools/tests/test_mine_town_bonus.py` (new): the bonus by stage and from junk stages; `EarnGold` with it (plain sales, Renown,
  another cat); a mine sale without it and the next `EarnGold` with it again; Sell all leftovers clears its mark; the
  Exchange's income; Renown at a sale; the chat line and the float; the boosts; What the mine gives at every stage for a Mage
  and a Warrior (the town section, the next stage, every tie) and How it works, each measured; her page's seven sections; the
  pick's tooltip for a Warrior and a Mage; the camp sign's +N% and tooltip, the Trade Gold tooltip, a mine work order's badge
  and tooltip; a 1.9.0 save (a plain camp, then a Hamlet; a Claim Town from 1.9.0 gets +2% at once); plain text.
- Changed: `test_mine_gilly` (her seven sections), `test_mine_goals` (the professions line's new words), `test_mine_stops`
  (its notes: the town gives the pick no power), `test_mine_backdrop` (the budget counts the Professions page's 7).
- `tools/mine_sim.py`: the bot's income has the town bonus in it (the costs are sized without it).
- Test boosts: "Mine: the camp's next town stage (and its town bonus)", "Mine: the camp as Deep City (+5% Trade Gold)", "Mine:
  the camp back to a plain camp" (as before, renamed). No day or week reset.
- Renders, normal and compact (`scratchpad/mm6/win.py`, the harness renderer with SetFont sizes honoured, and the tooltips
  drawn from their lines): What the mine gives for a new camp, a Hamlet (a Warrior) and a Deep City (a Paladin); the
  Professions page with a Claim Town (the sign's +2%); the guild page with a mine work order; How it works with a Claim Town;
  the tooltips of the sign, the Trade Gold, the order's icon and a Warrior's pick.

### The M6 review
- What the mine gives named a "building crate" in Weekly Commissions, but the game calls that part Building materials. Quests
  and orders now reads "Daily quests, the weekly Claim Foreman, Commissions' Building materials and guild work orders ask for
  mine goods." ("Weekly" is dropped so it still fits two lines in compact.)
- The town section said "(not Gilly's own sales)", which reads as what Gilly sells. It now says "(not your sales to Gilly)".
- `MN.TownBonusShort` was used nowhere and is gone, and `MN.TownBonusLine` lost its plain-camp branch: its one caller,
  `UM.TownBonusTip`, words a plain camp itself, as Gilly's town section does.
- `test_mine_stops` printed "looks only" for the town in its summary; it now says the town gives its Trade Gold bonus.
  `test_mine_town_bonus` looks for "Commissions' Building materials" in Quests and orders.
- Left as it is, for you to decide: the sign's "+N%" has no label and sits just above the Renown line, so it can read as
  part of Renown until you hover it. Its tooltip and the Trade Gold tooltip explain it.
- Renders, normal and compact: What the mine gives for a Warrior with a Hamlet and a Mage with a Boomtown
  (`scratchpad/fx6r/out`).

## M7: ladders made by the cat's profession

The developer asked: "why does it list ladders there, and then say they're free? maybe they need to be crafted somehow from another
profession" and chose option (a), decision 4. 1.9.0's ladders were free and unlimited; now each cat makes its own.

### The rules (`MineClimb.lua`, frame-free; `Mine.lua` calls it)
| Family (Professions.lua `TCF.FAMILIES`) | Classes | Ladder | From | Cell in `ladders.tga` |
|---|---|---|---|---|
| Tailoring (`cloth`) | Mage, Priest, Warlock | Rope Ladder | Linen Cloth (`linen`) | 0 |
| Leatherworking (`skinning`) | Rogue, Druid, Hunter, Shaman | Rawhide Ladder | Light Leather (`lightleather`) | 1 |
| Blacksmithing (`mining`) | Warrior, Paladin | Copper-Rung Ladder | Copper Ore (`copper`) | 2 |

- The material is the family's first spot's (`ops[1]`), read from `TCF.FAMILIES`, so the names and keys are the game's own.
  **Which Copper Ore:** the Blacksmithing cat's profession Copper Ore (`copper`, from its Copper Vein), never the mine's dug Copper
  Ore (`mn_copper`, shown as "Copper Ore (dug)"). The test checks it.
- 1 material makes 5 (`MN.LADDER_PER_MAT`). Every cat starts with 50 (`MN.LADDER_START`), each its own count.
- Hanging one (right-click) takes one; digging up (holding on the block above) takes one for each cell it hangs, as before a ladder
  in the cell the cat stands in and in the one it climbs into (`Miner:HangClimb`). Picking one up gives it back to the cat in the
  mine, whichever cat hung it.
- **Out:** when a cat has fewer than it needs, it makes 25 from 5 of its material by itself (`MN.LADDER_AUTO_MAT`; fewer from less:
  3 Linen Cloth make 15) and the screen floats "+25 Rope Ladders (5 Linen Cloth)". With no material either, a ladder can't go up
  ("Out of ladders and cloth"), and a climb stops where it is: the block above breaks and the cat stays on its floor or ladder.
  Once it has ladders again (Gilly's trade, Make, picking one up), pressing that open cell, or holding on the block over it,
  hangs them and climbs in (`Miner:ClimbOpen`, the M7 review).
- **Gilly trades 5 ladders for 20 Dirt** (`TCF:MineLadderTrade`), any time, for the cat with no material.
- **Nobody gets stuck:** Go up needs no path (M3), so a cat with no ladders in a pit is one click from the top.
- The world's ladders are one bit a cell (`MineSave.lua`, unchanged), so a ladder is drawn as the ladder of the cat in the mine,
  not of the cat that hung it. Switching cats redraws them.
- The readout names it: "Rope Ladder".

### The save
- `sv.ladders[class]` = the cat's ladders; nil means it has not been to the mine since 1.9.1 and starts with 50 then.
  `sv.stats.ladMade` counts the ladders made. A broken table is repaired (numbers clamped to 0 to 1e9, non-string keys dropped).
- **A 1.9.0 save** (no `ladders` table): `MN.LadderCountHung` counts every ladder bit in its chunks once, and every cat the
  account has played (a trade table, `TCF.TradeClasses`, plus the cat logged in) gets 50 plus one for each ladder already hung.
  Any other cat gets 50 when it first comes. (Every class has a `classData` entry from the first login, so "existing cats" is
  read as the cats with a trade.) Nothing already in the mine costs anyone a ladder, and the hung ladders stay where they are.
  The fixture `tools/tests/fixtures/mine_190_save.lua` has 27 hung: its Mage gets 77.
- A new mine (`MN.SaveDefaults`) starts with an empty table: every cat 50. The test boosts that start the mine over do the same.

### On screen
- **The cells** (`UM.Look`, `UI_Mine.lua`): a ladder is drawn from `ladders.tga` (file 17 of `UM.FILES`, `UM.F_LADDERS`) in the
  style of the cat in the mine. The light rules are as before (a ladder over a kobold candle hides it).
- **The art** (`tools/mine_ladder_art.py`, `python3 tools/make_mine_art.py --ladders`): 256 x 64, four cells of 64 px (the
  fourth empty), drawn with PIL at 4 x in the mine's sticker style, each running off its top and bottom so a column stacks
  without a seam (rungs every 16 px at 8, 24, 40 and 56, as the old one). Rope: two twisted ropes, wooden slats tied on with a
  knot each side. Rawhide: two dark knobby poles, pale stick rungs lashed crosswise with tan hide (the Rope Ladder the other
  way round, so the two read apart at play size). Copper-Rung: dark timber rails, round
  copper rungs, a brass rivet each end. 26 KB.
- **The tool row** (side panel and compact HUD): the ladder button shows this cat's ladder and its count (1.9.0 said "free");
  grey with none and nothing to make them from. The tooltip: "Rope Ladders: 38", "Made by your Tailoring: 1 Linen Cloth makes
  5.", "Your cat hangs one in each cell it climbs. Right-click a ladder to take it back. When you run out, your cat makes 25
  more from 5 Linen Cloth by itself.", the material in the Bag, "Out of cloth too? Gilly trades 5 ladders for 20 Dirt."
  (Leather: "leather". Blacksmithing says "Copper Ore", not "ore": a Warrior's Bag holds the mine's dug ore too.)
- **The floats:** "+25 Rope Ladders (5 Linen Cloth)" (green), "Out of ladders and cloth" (white).
- **The hint line** under the playfield, while the cat is out of both underground: "Out of ladders and cloth. Gilly trades 5 for
  20 Dirt."
- **Gilly's Sell page** has 8 rows a page now (9 before) and, under Sell all leftovers, a ladders strip: the ladder, "Rope
  Ladders: 38", "Your Tailoring makes them. Linen Cloth: 23", Make 25 (Make 10 from 2; grey with none) and 5 for 20 Dirt.
- **The climbing hint:** "Hold on the block above you. Your cat hangs a ladder." (1.9.0: "Ladders are free.")
- **How it works**, Dig: "... Digging up hangs your ladders." (Short, so Dig keeps its five lines in compact.)
- **The material's tooltip** (Professions page, Compendium, the Bag): Linen Cloth's "Used in:" starts with "Rope Ladders for
  the mine" (Light Leather: Rawhide Ladders, Copper Ore: Copper-Rung Ladders).
- What the mine gives is unchanged: its Your professions section had no room for a third line, and it is about what the mine
  gives the professions; the ladders are the other way round and are said where they are used.

### Numbers (`tools/mine_sim.py`, a Mage, the typical player 0.85, seeds 1 to 3, 30 active hours)
| | seed 1 | seed 2 | seed 3 |
|---|---|---|---|
| Rope Ladders hung at the end | 11,185 | 11,499 | 11,501 |
| Made (from Linen Cloth) | 11,150 (2,230) | 11,450 (2,290) | 11,475 (2,295) |
| Linen Cloth an active hour | 74 | 76 | 77 |

- The bot strip-mines and never picks a ladder up, so a player hangs fewer. Even so, 75 Linen Cloth an active hour is about a
  tenth of what one first cloth spot with its helper makes (a 5 s cycle, 720 an hour, offline too), and Linen Cloth sells for 1
  Trade Gold. The cost is close to nothing; the cat's profession is simply in the mine.
- The mine's pace is unchanged: the Tunneler's, Dwarven and Titan-Forged Picks at 5.2 / 12.3 / 20.1 h on average, the
  Shadowforge Pick at 30.0 and 29.9 h (seed 2 had not quite made it when the 30 h run ended). M6: 5.3 / 12.3 / 20.1 / 30.2.
- Textures: one more file (`ladders`); the slots that drew a ladder from `props.tga` draw it from `ladders.tga`, so the count
  of texture objects is unchanged.

### Tests and tools
- `tools/tests/test_mine_ladders.py` (new): the kinds by the real families and the profession's Copper Ore; 50 each, hung and
  given back, picked up by another cat; climbing one a cell, 5 on hand then 15 made from 3 Linen Cloth; 25 from 5 when out; none
  and nothing to make them from (no ladder, the climb stops, the events); Go up with none; one on hand and two needed; Gilly's
  trade and Make; the save, a broken table; the material's "Used in:"; the boosts; the tool row's count and picture (never
  "free"), the cells for a Mage, a Warrior and a Druid, the tooltip, the floats, the hint line, Gilly's strip and its buttons;
  a 1.9.0 save (27 hung: 77 for the cats played, 50 for the rest, a reload keeps them); the art (stacks, the fourth cell
  empty); plain text.
- Changed: `test_mine_dig` (a ladder takes one, climbing 12 cells takes 12, picked up they come back), `test_mine_save` (each
  cat's ladders come back after a reload), `test_mine_light` (a ladder over a candle is drawn from `ladders.tga`).
- `tools/mine_sim.py`: the bot hangs its own ladders; when it has none and nothing to make them from, 5 of its profession's
  material come in, as its spot would have brought them. The run prints the ladders hung, made and the material.
- Test boosts: "Mine: +100 ladders for this cat", "Mine: this cat has no ladders and none of its ladder material". No day or
  week reset.
- The first full harness run failed in `test_party_expeditions` on seed 266794178 ("Alice: a few TapCoins (41)", the test
  allows 1 to 40). It fails the same way on the commit before M7, so it is an old bound that a rare seed crosses, not the
  ladders. The next run (seed 267536842) passed and exited 0. The M7 review fixed the test (below).
- Renders, normal and compact (`scratchpad/mm7/win.py`): the playfield with ladders for a Mage, a Druid and a Warrior; the
  ladder tooltip; out of ladders (the float and the hint line); the float when the cat makes them; Gilly's Sell page with the
  strip for a Mage and a Paladin with no ore; How it works.

### The M7 review
- **A climb that ran out could not go on.** Holding up with no ladders and nothing to make them from breaks the block above and
  stops, leaving an open cell with no ladder. After Gilly's trade, pressing that cell did nothing and holding on the block over
  it said "Your cat can't get there yet." Now `Miner:ClimbOpen` (`MineClimb.lua`, called from `Miner:Act`): pressing the open
  cell straight above, with no ladder up into it, hangs the ladders and climbs in (or says it is out again), and holding on a
  block higher up the same column climbs in and digs on. The same goes for a block above dug with a single click.
  `test_mine_ladders` checks both after ladders come back.
- **The side panel rebuilt every second while the profession gathered.** Its signature counted the ladder material itself, so
  every Linen Cloth coming in rebuilt the panel (about 17 KB of garbage a minute). It now counts only whether the cat could make
  more (the grey icon); the tooltip reads the numbers when it shows. `test_mine_ladders` checks: Linen Cloth coming in for 10 s,
  no rebuilds and no garbage.
- **"Out of ladders and ore"** read as wrong for a Warrior whose Bag is full of dug ore. Blacksmithing's says "Copper Ore" now
  (float, hint line, tooltip). Cloth and leather are unchanged; the hint stays short enough for its line.
- **How it works, compact:** the longer Dig text ran into the Make heading. It is "Digging up hangs your ladders." now.
- **`test_party_expeditions`:** the "a few TapCoins" check failed on some seeds (41 against a cap of 40). The cause was not the
  roll: the expedition's XP can level the cat up, and the level pays its own TapCoins (35 on that seed, with 6 from the
  expedition). The test now counts the level's TapCoins apart and checks the expedition's pay against its real most, 1.2 times
  its TapCoins (`TCF.GroupExpRewards`). The game is unchanged.
- **Rope and Rawhide Ladders looked alike** at play size (both pale rails). The Rawhide Ladder has dark poles and pale rungs now.

## M8: the balance and integration pass

`tools/mine_sim.py` with everything in: the Trade Gold costs, the diggers, the cat's own ladders and the town bonus. A Mage, the
typical player (0.85), 150 active hours a run. (M8 review) The numbers below are over more seeds than the first M8 pass had:
playing only seeds 1 to 5, 40 minutes a day seeds 1 to 6, 30 minutes a day seeds 1 to 3, all on the built numbers.

### What the bot does now (`tools/mine_sim.py`)
- **First steps**: it places a candle once it has one (the burrow's chest gives ten) and goes up with Go up (Gilly's stall)
  instead of the old Go to camp, so all six steps finish. The log has each step and "first steps done".
- **The town**: at each visit to Gilly it makes decor for the next stage that asks for it, the cheapest piece the Bag pays for
  over the next goal, from mine goods only (no herbs or fish), so the bot's town grows as a player's would (it made Display
  Cases from its Old Curios). `--notown` turns it off. The log has each stage; the run prints when each came and what the
  bonus added to the spots' Trade Gold.
- **The diggers on every visit**: it takes the haul and buys upgrades whenever it is at Gilly's, not only when it hands in a goal
  (her page is right there on every visit). Every purchase is in the log ("digger hire 3") and counts as something finished.
- **Waits on Trade Gold**: the time a goal's goods were all there but its gold was not (none in any run: the bot's income
  runs while it plays and its spending keeps a reserve for the next goal).
- New report parts: the first hour (everything that finished, the Mastery ranks, the waits), the mine against by-hand
  gathering with the diggers' share, and the town bonus with Renown.
- A pace check while tuning: `MINE_SIM_PRE="TapCatForever.MINE.DIG.CART_HOURS = {...}"` runs the bot on other numbers without
  editing the game.
- (M8 review) **The waits count moments**: things that finish less than a minute apart (the Clay Furnace with its two First
  steps and "first steps done", or a burst of digger upgrades at one visit) are one moment, not zero-minute waits. The first
  pass counted each, which put the first hour's median at 0.6 to 1.4 minutes.
- (M8 review) **`--income G`**: the cat's spots earn G Trade Gold a second before Renown (the default is the floor, 2 a second,
  what about ten first spots earn: one earns 0.2). Below the floor its costs stay priced at the floor, as in the game, and while
  a goal waits on its Trade Gold the bot sells its leftovers to Gilly (at most every 5 minutes, a visit's overhead each). A wait
  on Trade Gold still open at the end of a run is counted.

### The diggers were much too strong (changed)
With the bot looking at its diggers on every visit, it buys each Deeper rank as soon as it reaches a layer (cheap, and on the
page), so the crew digs the next pick's own goods in the deepest layer. With the M4 numbers (a 1 to 4 hour cart, Faster to
1.5) the 40-minutes-a-day player dug 61% more blocks with its crew than by itself and got the Magmaforged Pick 54% sooner
(the Deep picks 58 to 69%), against the 9 to 18% M4 measured with a bot that bought late. Capping the crew at the pick's home
layer did not help (they dug the home stone the picks also take: the Magmaforged Pick still 50% sooner). What was built (`MN.DIG`):
- **The cart holds 30 minutes, 1, 1.5 or 2 hours** of their digging (was 1, 2, 3, 4), one cartload a day as before.
- **Faster: 1.1, 1.2, 1.3** times (was 1.2, 1.35, 1.5).
- The costs, the 8 diggers, the 90 s trip, a quarter of the pick's power and Deeper are unchanged. Gilly's page and the
  tooltips read the numbers ("It holds 30 minutes of their digging", "Their day's cartload: 1 hour of digging (now 30
  minutes)", "1.1 times as fast"); the Bigger cart's tooltip says "more of their digging" (it said "more hours").
- Tried on the way (40 minutes a day, seed 1, to 50 to 60 hours, the Shadowforge Pick to the Crystal Pick): the half cart
  alone 25 to 33% sooner (30 minutes a day 30 to 36%), the half cart with Faster to 1.3 16 to 23% (built), a 30 minute to 1.5
  hour cart with the old Faster 11 to 17%.
- A crew's best minute now sells for 0.203 x income (was 0.234; every digger and upgrade in a one-swing old Deep with a late
  Deep pick), so with the
  cat's own worst minute (8.14 x) a minute stays under by-hand gathering: 8.34 x against 8.4. At most 6.75 blocks a minute
  (was 7.8).

### The pace to each pick
Active hours, the mean of the seeds; in brackets how much sooner than playing only (its hours / these hours - 1), and for the
built numbers the lowest and highest seed (each seed against the playing-only mean).

| Active hours to | play only (5 seeds) | 40 min a day, M7's crew (3) | 40 min a day, built (6) | 30 min a day, built (3) |
|---|---|---|---|---|
| First steps done | 0.2 (14 min) | 0.2 | 0.2 | 0.2 |
| Miner's Pick | 0.5 (32 min) | 0.5 | 0.5 | 0.5 |
| Tunneler's Pick | 5.4 | 4.9 (8%) | 5.2 (4%: 2 to 7) | 5.1 (6%: 1 to 11) |
| Dwarven Pick | 12.5 | 10.2 (21%) | 10.9 (15%: 12 to 17) | 10.8 (16%: 14 to 18) |
| Titan-Forged Pick | 20.5 | 15.0 (34%) | 16.9 (22%: 15 to 25) | 16.5 (24%: 22 to 28) |
| Shadowforge Pick | 30.6 | 19.7 (52%) | 25.0 (23%: 19 to 29) | 24.2 (26%: 23 to 33) |
| Magmaforged Pick | 42.7 | 27.5 (54%) | 34.6 (23%: 18 to 30) | 33.8 (26%: 22 to 32) |
| Core Splitter | 54.0 | 34.9 (54%) | 43.1 (25%: 21 to 31) | 42.3 (28%: 23 to 32) |
| Crystal Pick (Deep 2) | 65.6 | 41.4 (58%) | 51.2 (28%: 24 to 34) | 49.7 (32%: 28 to 36) |
| Rift Pick (Deep 5) | 84.3 | 51.0 (65%) | 64.6 (30%: 27 to 34) | 62.5 (35%: 33 to 36) |
| Earthen Pick III (Deep 14) | 144.4 | 86.3 (67%) | 111.0 (30%: 28 to 33) | 108.1 (34%: 33 to 35) |

(M7's crew: the first pass's three runs, against the playing-only runs of the time, which still had M7's crew: 29.9 hours to the
Shadowforge Pick. The playing-only runs here are on the built crew, which adds less while the cat plays.)

- Playing only, the pace is as in 1.9.0 and M4 to M7 (the Shadowforge Pick at 30.6 h, day 46 at 40 minutes a day): the gold
  costs, ladders, decor and town change nothing, and the crew adds under 1% (one cartload a day of the clock).
- 40 minutes a day (the 1.9.0 notes' typical player): the Shadowforge Pick on day 38, the Magmaforged Pick on day 52, a Deep
  pick every 4 to 6 active hours (6 to 9 days) instead of 6 to 7 hours. The diggers dig 24 to 28% as many blocks as the cat.
  They are 15 to 25% sooner to the Core Splitter, then 26 to 31% in the Deeps, where Deeper keeps them on the pick's own goods:
  **over 30% on half the seeds** (3 of 6), up to 34 to 35% on two (seeds 4 and 5). The first pass's 18 to 29% was three seeds
  against a slower playing-only base.
- 30 minutes a day: 26% sooner at the Shadowforge and Magmaforged Picks (22 to 33% by seed), 30 to 36% in the Deeps. Both are
  over the asked 20 to 30% in the Deeps (see Needs your OK).
- The 40-minute player's crew: the first digger at 28 to 37 active minutes; at the start of day 2's session four more diggers,
  two Bigger cart ranks and the first Faster at once (a day of the cat's income); the sixth to eighth and the rest by day 8 (5
  active hours). From then on a Deeper rank every time the account reaches a new layer: 28 or 29 in 150 hours, the last ones 12
  hours of income each. In all the crew took about 1.33 million seconds of income (about 15 days), the camp and the upgrades
  about 450,000.

### The waits between things finishing
Builds, picks, upgrade ranks, Forge Stars, new layers, Mastery ranks, decor and digger purchases. (M8 review) Things that finish
less than a minute apart are one moment; the first pass counted each and so reported medians of 5 to 6 minutes before the
Shadowforge Pick.

| | to the Shadowforge Pick: median, 9 in 10 under, longest | after it |
|---|---|---|
| play only (5 seeds) | 10 to 13 min, 28 to 29, 57 to 78 | 10 to 11 min, 27 to 28, 51 to 59 |
| 40 min a day, built (6) | 8 to 10 min, 27 to 30, 41 to 64 | 9 to 10 min, 22 to 25, 42 to 59 |
| 30 min a day, built (3) | 7 to 10 min, 26 to 30, 39 to 55 | 9 to 10 min, 21 to 24, 41 to 45 |

- Something finishes about every 10 minutes, all the way through, and 9 waits in 10 are under half an hour.
- The longest waits are where they were in 1.9.0: the end of the Titan-Forged Pick's stretch in Blackrock Depths (Mastery ranks
  about an hour apart there) and the Molten Core before the Core Splitter. Playing only, one seed waited 78 minutes there; with
  the crew the longest is 64.
- No run at the floor income or above ever waited on Trade Gold: the goods are what pace every build and upgrade, the gold
  rides along. A cat that earns less does wait (below).

### The first hour (a new mine)
(Final review: the first pass measured this on seeds 1 to 3. On seeds 4 to 6 the bot found the burrow's chest only when it came
within 12 cells of it, at 26 to 49 minutes, and First steps were done at 26 to 49 minutes. The bot now heads for the chest once
First steps' Copper Ore is in, as a player following the goal card and Show me does; see the final review below for the new
numbers over 10 seeds: chest and candle in the first 2 minutes and First steps done at 9 to 12 minutes on every seed.)
Seeds 1 to 3: First steps' dig, Copper Ore, the burrow's chest and a candle in the first 2 minutes; the Clay Furnace and so First
steps done (1,000 TapCoins) at 10 to 15 minutes; the Miner's Pick at 28 to 38 minutes; the Kiln at 35 to 42, the Mason's Bench
at 39 to 46, the first Strong Haft or Helmet Lamp rank at 42 to 60, the Timber Cabin and with it a Hamlet (+1%) at 57 to 62
minutes. 7 to 10 Mastery ranks, about one every 7 minutes, and a curio about every 3 minutes on top. Counting things less than a
minute apart as one, 12 to 17 moments in the hour, a median of 3 to 5 minutes apart; the longest gap is 7 to 13 minutes
(digging the Clay Furnace's goods, curios and a Mastery rank in between). With income from the cat's spots, the first digger
comes at 28 to 37 minutes.

**A cat whose spots earn little or nothing.** Gold costs are priced at the cat's income, never under the floor (`MN.SELL_FLOOR`,
2 Trade Gold a second). One first-tier spot earns 0.2 a second, so it takes about ten for a cat's income to reach the floor; the
bot's cat earns the floor from minute 0. Below it, a cat's costs are priced at the floor but its spots earn less, so it can
wait on Trade Gold. Measured with `--income` (playing only, seeds 1 to 3, 3 active hours; the cat's income held fixed, and the
bot sells its leftovers to Gilly while it waits, about 500 Trade Gold over the 3 hours):

| the cat's spots earn | Kiln (240) | Mason's Bench (240) | Timber Cabin (600) | Brick Furnace (1,200) | waited on Trade Gold |
|---|---|---|---|---|---|
| nothing (a cat that has only dug) | 102 to 108 min | about 3 hours | not in 3 hours | | 2.3 to 2.4 hours |
| 0.2 a second (one spot) | 35 to 42 | 40 to 46 | 78 | not in 3 hours | 1.8 hours, the longest 85 to 90 min |
| 0.4 a second (two spots) | 35 to 42 | 39 to 46 | 66 | 130 to 132 | about 56 min, the longest about 50 |
| 1 a second (five spots) | 35 to 42 | 39 to 46 | 57 to 61 | 74 to 77 | none |
| the floor, 2 a second (ten spots; 5 seeds, 150 hours) | 35 to 42 | 39 to 46 | 57 to 62 | 74 to 77 | none |

So a cat with five first spots or more never waits; with one or two it waits up to an hour and a half at the Brick Furnace;
with none, its goods' sales pay the Kiln at about 100 minutes. A real player's spots grow meanwhile (they are cheap early), so
these are the longest such waits, not the typical ones. The first pass said "a gathering spot or two" earns the floor; it takes
ten.

The goal card's Trade Gold step already said "From your professions' spots and Gilly's sales", but the hand-in's line and the
tooltips said "about 2 minutes of this cat's income", which was not true for such a cat (240 Trade Gold is 20 minutes of one
spot's income). Now, while the cat's spots earn under the floor (`TCF:MineEarnsGold`; the first pass checked only for none at
all, the M8 review made it the floor):
- the hand-in's line: "Everything is in but the Trade Gold: 240. This cat has 37. Your professions' spots earn it." (one line,
  under the 504 px status strip);
- the camp card's tooltip: "Trade Gold: 240. Paid when the last goods are in. This cat has 37. Your professions' gathering spots
  earn it, and Gilly buys your goods." and a digger's: "1.80K Trade Gold. Your professions' gathering spots earn it, and Gilly
  buys your goods.";
- the NEXT tooltip, Gilly's and Your pick's upgrade rows and the goal card's say "from your professions' gathering spots" where
  they said "about 2 minutes of this cat's income" (`TCF:MineGoldSource`);
- (M8 review) Gilly's sell tooltip says "Its price grows as your professions' gathering spots earn more." where it said "That is
  about 0.05 seconds of this cat's income." (a good's price is set at the floor then).
A cat whose spots earn the floor or more reads exactly what it did.

### Selling against by-hand gathering
- What the cat digs sells for 0.03 x income an active second with the first picks, 0.07 to 0.3 with the Tunneler's to the
  Titan-Forged Pick, 0.56 with the Shadowforge Pick, 0.9 with the Magmaforged Pick and 1.2 to 1.4 in the Deeps: 0.93 to 0.96 x
  over a 150-hour run playing only (11% of by-hand gathering's 8.4 x), 1.04 to 1.06 x for the 40-minute player and 1.05 to 1.07
  x for the 30-minute player (their picks come sooner).
- The diggers' haul: 0.004 x an active second playing only (under 1% of the mine's goods), 0.135 to 0.156 x at 40 minutes a day
  (11 to 13%), 0.159 to 0.165 x at 30 minutes (13%) (offline work, like the profession spots'). A day's cartload at the top is about 2 hours of
  crew work, so about 1,500 seconds of income a day at the very most: under 2% of what a cat's spots earn in a day.
- The ceiling: the cat's own worst minute 8.14 x (1.9.0, a Warrior with everything in a one-swing Deep) plus the crew's best
  0.203 x is 8.34 x, under 8.4 x. Gilly's prices did not change.

### The town bonus
| | Hamlet (+1%) | Claim Town (+2%) | Boomtown (+3%) | Deep City (+5%) |
|---|---|---|---|---|
| play only (5 seeds) | 57 to 61 min | 13.3 to 13.8 h | 32.2 to 33.1 h | 72 to 80 h |
| 40 min a day (6) | 57 to 61 min | 11.6 to 12.2 h | 25.9 to 27.6 h | 56 to 62 h |

- What waits: the Claim Town for the Stone Lodge and the Dwarven Forge (its 6 decor come along), the Boomtown for the Deep Anvil
  and 12 decor, the Deep City for Deep 5. At 40 minutes a day that is day 2, days 18 to 19, days 39 to 42 and days 85 to 93.
- Over a 150-hour run the bonus added 3.6 to 3.7% to the spots' Trade Gold playing only and 3.9 to 4.0% at 30 and 40 minutes
  a day. Renown at a sale grows with the square root of the run's Trade Gold below the knee and its fourth root past it: +1.8 to 2.0%
  and +0.9 to 1.0% over such a run, +2.47% and +1.23% at the full +5%. The Monument gives 1% a tier on the same scale, and the
  mine's own sales never have the bonus, so nothing feeds itself.

### Tuned, and left alone
- **Changed**: the diggers' cart and Faster (above); the gold wording for a cat whose spots earn under the floor (above).
- **Left alone, measured fine**: the gold costs of the camp and the upgrades (never waited on at the floor income or above; a
  cat with fewer than five first spots does wait, see Needs your OK); the digger costs (the climb is over by day 8 at 40
  minutes a day, then a Deeper rank per new layer: something to buy whenever the cat goes deeper); First steps and the first
  hour (something every 3 to 5 minutes, nothing longer than 13 minutes); the ladders (about 105 Linen Cloth
  an active hour); the town stages and the bonus; Gilly's prices.

### Tests and tools
- `test_mine_diggers`: the hand-in's line and `TCF:MineGoldSource` for a cat whose spots earn nothing (where the gold comes
  from, no "income"), (M8 review) for one with one first spot (0.2 a second: the same), at the floor and with income (how long);
  Gilly's sell tooltip under the floor and at it; the diggers' numbers pinned; the cart's line through the day uses a cart of an hour (the first now
  holds 30 minutes). The selling ceiling check (under 0.25 x, and 8.14 x plus the crew under 8.4 x) holds at 0.203.
- `tools/mine_sim.py` (above).
- No new system, so no new boosts or day resets; the diggers' boosts and New day are as in M4.
- Renders, normal and compact (`scratchpad/mm8/win.py`, `scratchpad/mm8/out/`): a new cat short of the Kiln's gold (the camp
  card, the status line, the tooltip), a cat with income (the tooltip as before), the diggers' page for a new cat (the Hire
  tooltip), with two diggers (the 30-minute cart, Faster's 1.1, the Bigger cart's tooltip) and with every upgrade (2 hours,
  1.3 times).
- (M8 review) Renders, normal and compact (`scratchpad/m8fix/win.py`, `scratchpad/m8fix/out/`): Gilly's Sell page with a cat of
  one first spot (the copper tooltip says its price grows with the spots, the status line fits on one line) and of ten (the
  seconds line as before), and the camp card with the one-spot cat short of the Kiln's gold.
- The full harness exits 0 (seed 274096060, about 25 minutes); (M8 review) and again after the review's fixes (seed 278236358).
  Before the ladder test's fix it failed on seed 277415450 (below).

### Needs your OK
- **The diggers' share is over the 20 to 30% you asked for in the Deeps, for both players** (M8 review: the first pass, on three
  seeds, had only the 30-minute player over). At 40 minutes a day they are 23% sooner at the Shadowforge and Magmaforged Picks
  and 26 to 31% in the Deeps, over 30% on half the seeds and up to 35% on one; at 30 minutes a day 26% and 30 to 36%. The knob
  is the cart, the one thing that holds their day. The built row is the 6 and 3 seeds above; the other was measured on seeds
  1 and 2 of each (`MINE_SIM_PRE`), against the same playing-only runs:

  | cart (hours, by Bigger cart rank) | 40 min a day: Shadowforge, Magmaforged, the Deeps | 30 min a day: the same |
  |---|---|---|
  | 0.5, 1, 1.5, 2 (built) | 23%, 23%, 26 to 31% (seeds 18 to 35) | 26%, 26%, 30 to 36% (seeds 22 to 37) |
  | 0.5, 1, 1.25, 1.5 | 18%, 18%, 21 to 25% (seeds 16 to 26) | 20%, 21%, 23 to 27% (seeds 19 to 28) |

  0.5, 1, 1.25, 1.5 keeps both players in the 20 to 30% in the Deeps and the crew a little under 20% before them, and every
  Bigger cart rank still adds something (the first pass's "`CART_HOURS[4]` to 1.5" would leave the last rank adding nothing).
  Taking it is `MN.DIG.CART_HOURS` and its pinned test; Gilly's page and tooltips read the hours, the For players text names
  none, and the selling ceiling (a minute of their digging) does not change.
- **The digger climb is short for a player who puts all of a cat's income into it**: the eighth digger by day 8 at 40 minutes a
  day, then only Deeper. A player who also spends on professions takes longer. `MN.DIG.HIRE_GROW` 2.5 (from 2) would put the
  eighth digger around day 20.
- **A cat whose spots earn under the floor waits on Trade Gold early** (measured above with `--income`): with no spots its Kiln
  comes at about 100 minutes instead of 35 to 42, with one spot its Timber Cabin at 78 minutes and its Brick Furnace past 3
  hours, with two spots the Brick Furnace at about 130 minutes instead of 75. Five first spots (1 Trade Gold a second) is
  enough never to wait. It is told its professions' spots earn the gold. This follows your "unlock the smelter ... with
  profession gold", and a real player's spots grow meanwhile. If you would rather a mine-only new player never waits in the
  first hour, the Kiln and the Mason's Bench could take no gold, like the Clay Furnace (the Timber Cabin and the Brick Furnace
  would still ask for 600 and 1,200).

### The M8 review
- **The gold wording checked for income above 0, not the floor**: a cat with 1 to 9 first spots (0.2 to 1.8 a second) was still
  told "about 2 minutes of this cat's income" for 240 Trade Gold that is 20 minutes of one spot's income. `TCF:MineEarnsGold` is
  now the spots' income at the floor (`MN.SELL_FLOOR`) or more, so every line that used it (the hand-in, the camp card, the
  digger rows, NEXT, Gilly's and Your pick's rows, the goal card) reads right for such a cat. The notes' "a gathering spot or
  two earns the floor" was wrong (it takes ten) and the For players line "always a few minutes to a couple of hours of it" was
  not true for such a cat; both are corrected, and the first hour of such a cat is measured above.
- **Gilly's sell tooltip** still said "That is about N seconds of this cat's income." for a cat under the floor; it says "Its
  price grows as your professions' gathering spots earn more." then.
- **The diggers' speed-up was understated**: three more seeds at 40 minutes a day, two at 30, and the playing-only runs redone
  on the built crew (the first pass's had M7's crew). The 40-minute player is also over 30% in the Deeps; the table, the text
  and Needs your OK give the full range, with a measured cart that keeps both players inside it.
- **The waits' medians counted things that finish together as zero-minute waits**: the sim now counts them as one moment, and
  the numbers above are from it (the first hour a median of 3 to 5 minutes, not 0.6 to 1.4; before the Shadowforge Pick 7 to 13,
  not 5 to 6).
- **No test pinned the tuned digger numbers**: `test_mine_diggers` now checks the cart, Faster, the trip, the swing, the share,
  the crew size and every cost exactly, with a note that a change needs a new sim run.
- **A harness seed failed in `test_mine_ladders`** (seed 277415450, there since M7, not from M8): its held climb used column 20,
  which on that seed has a natural open cave at rows 5 and 6, and a held climb stops under an open cell (as in the game: the
  player clicks the open cell to climb in). The test now picks a column solid from the grass down, as its later climbs already
  did; 90 more seeds pass.

## The final review

The last review before 1.9.1 played a new, a mid and a deep account and rendered every screen, normal and compact. It found no
crashes or logic bugs; what it found, and what changed:

- **The Camp board never said the camp boosts the professions** (the developer's question, "Does the camp give us buffs on our
  other professions? if so it doesnt say in the game"). The Camp board's top line now says it, where the player builds: "A camp
  for now. As it grows, every cat's professions earn more Trade Gold." and from a Hamlet on "Your Hamlet gives every cat's
  professions +1% Trade Gold." (`MN.TownSubLine`). The line under it names the next stage with its bonus: "Next, Claim Town
  (+2%): the Stone Lodge, Dwarven Forge and 6 more decor." (`MN.TownLine`; the stage the camp is now moved up to the top line,
  so the longest, "Next, Boomtown (+3%): the Deep Anvil, 3 more Cart Stops and 6 more decor.", is about 400 of its 504 px).
  "All your cats share the camp. Hand in a part now, the rest later from any cat." moved to the left column, over whose Bag
  it comes from. The Decor tab's line says "Decor grows your town." where it said "Decor is for looks.", since decor counts
  for Claim Town, Boomtown and Deep City.
- **Gilly's card never showed the cat's Trade Gold.** Under her tabs, on every page: "Your Trade Gold" and the number, with
  commas ("45,678"; "2.50B" past a billion, as her costs are written). It follows the income once a second, written only when
  the whole number changes, and at once after a sale or a purchase.
- **What the mine gives said each good sells for a few seconds of the cat's income**, which is true only of deep ores (Dirt is
  0.004 seconds at the floor). It says "Gilly pays more for deeper goods, and her prices grow with your professions' income."
  The Sell page's line, "Prices follow your Mage's income.", says "Her prices grow with your professions' income." the same way.
- **Pick power had no commas on What the mine gives and disagreed with the other screens.** It uses `MN.PowerShort` (commas
  past 1,000, as the goal card and the Picks page) and says "power 896.08 on its own"; the Picks page says "(yours alone:
  896.08)". Both are the picks' own powers: the Whetstone starts again at 0 on a new pick, and the side panel's power has the
  Whetstone, the Forge Stars and the layer's Mastery on top. The Picks page line reads "For Deep 11, made at the Dwarven
  Forge." so it is no longer than before.
- **How it works no longer said where ladders come from.** Your other professions starts "Your Tailoring makes your ladders."
  (the cat's own crafting profession) and is no longer than before (it names quests and work orders; the Claim Foreman and
  Commissions are on What the mine gives).
- **Two goal-card where lines sat at the edge of their 182 px**: "From your professions and Gilly's sales" (about 154) and
  "From this card or the camp, anywhere" (about 148).
- **All goals never showed the town stages.** The build that finishes a stage's buildings says so on the road: the Timber Cabin
  "Your camp becomes a Hamlet: +1% Trade Gold.", the Stone Lodge "With 6 decor, a Claim Town: +2% Trade Gold.", the Deep Anvil
  "With 3 stops and 12 decor, a Boomtown: +3% Trade Gold." Once built the row says "Done. A Hamlet: +1% Trade Gold." when the
  camp has grown into it, and keeps the stage's note while it still needs its decor or stops. Its tooltip has the build's own
  line, "With it, 3 Cart Stops and 12 decor, your camp grows into a Boomtown: every cat's professions earn 3% more Trade Gold."
  and, on the Deep Anvil, "Then Deep City, +5%: 20 decor and Deep 5." (`MN.TownOfRoad`, `MN.TownRoadNote`, `UM.RoadTip`).
- **The shared renderer cut off textures that repeat** (the sky, the hills and the back walls in every surface render since
  M3). Tooling only, outside the repo: the scratchpad's `mm7/wrender6.py` now tiles them (the old copy is
  `mm7/wrender6.py.notile`).
- **`test_mine_backdrop` failed on some seeds**, both times the test, not the game:
  - the Deadmines drip check counted drops over 6 seconds (about 11 picks of a dripping ceiling, and only a lit one drips);
    with half of them dark, fewer than 3 drops came on about 3% of seeds (876219304 in a full harness run). It now counts over
    30 seconds (about 55 picks) and checks some of the dripping ceilings in view are lit.
  - "no frame or texture made while walking" counted from before the three walks; on about 2.5% of seeds (1006, 1038) the cat's
    own look (Cat.lua's floaters, a pool that grows once) needed three more textures during the border walk's warm-up. It now
    counts from the end of each walk's warm-up, the part the garbage check measures.
  301 seeds (1000 to 1300) pass, and so do 876219304, 1006 and 1038.
- **The notes overstated the first hour**: First steps were done at 26 to 49 minutes on seeds 4 to 6. The bot went for the
  burrow's chest only when it came within 12 cells of it; it now heads there once First steps' Copper Ore is in, as the goal
  card's next step and Show me send a player. `tools/mine_sim.py --seeds 1,...,10 --hours 1` (a Mage, player 1.0):

  | | seeds 1 to 10 |
  |---|---|
  | dig, Copper Ore, the chest, a candle | all in the first 2 minutes |
  | the Clay Furnace, First steps done | 9 to 12 min |
  | the Miner's Pick | 23 to 31 min |
  | the Kiln, the Mason's Bench | 29 to 38, 34 to 43 min |
  | the Timber Cabin and a Hamlet | 48 to 57 min |
  | moments in the hour (less than a minute apart is one) | 15 to 19, a median of 3.0 to 4.4 min apart, the longest 5.8 to 8.8 |

  Seeds 1 to 3 finish First steps within a minute of before (12, 12 and 12 minutes against 12, 13 and 12); seeds 4 to 6
  now match them (9, 10 and 10 against 35, 26 and 49). The longer runs (the pace to each
  pick, the waits) were measured before this change; it moves only a new mine's first minutes.
- **The Your diggers page rebuilt every line once a second** (4 KB of garbage in 200 frames). It looks once a second and
  rebuilds only when a number on it changed: the crew, the cart's goods and percent, its day, a block dug, the layer, whether
  the cat has each upgrade's Trade Gold (the costs themselves, which follow the income, every 10 seconds). With nothing moving
  it makes no garbage; while they dig it rebuilds now and then (`UM.DiggersChanged`; `test_mine_diggers` checks both).
- **`sv.dig.frac` kept a part for every good the crew ever dug.** A part under 1e-9 is dropped, and once the crew digs in
  another layer the parts of the old layer's goods go (a fraction of one good at most, each). `test_mine_diggers` checks it.

- **Two more seed-dependent checks, found while running the harness for this review** (both in `test_mine_ladder`, both there
  before this review: the same seeds fail on the M8 commit):
  - seed 281998347 failed "Mastery 5 turns the band bronze": the block that gave the rank also held a curio, and the test read
    only the last chat line. It now looks through every line the block gave.
  - seeds 9, 10 and 119 of 120 failed "a standing cat with ore sight and a finish makes no garbage: 1.00 KB": something makes
    1 KB once in the first frames standing there and never again (four more stretches of 100 frames made 0.00 each). The
    check now stands there 100 frames before measuring. 300 seeds pass.
- **A sweep of the mine tests over 25 more seeds** (3000 to 3024; 17 of the 27 files, `test_mine_backdrop` to `test_mine_price`
  in name order, before the run was stopped for time) found one more, a real one though only in test mode:
  `test_mine_endless` failed on seed 3021 with "the shaft ends in an open cell at column -39727: 43" (also on the M8 commit).
  The shaft boosts (Down to the Magma Halls, the Molten Core, Blackrock Depths, the next layer, the Deeps) looked for a clear
  column by checking the rows down to the layer's top in the cat's own column, then dug down to the top of the column they
  chose; the top is wavy, so the chosen column's last rows were never checked, and on that seed they were the still lava of
  the deep caves. Each column is now checked down to its own top (`clearColumn` in `Mine.lua`). No player path uses it.
- **The full harness** (`tools/test_harness.py`, scratch copies with `.git` removed) on the last commit: seed 285220041 and seed
  285241501, both exit 0. Earlier in this pass: 281988097 exit 0; 281998347 exit 1 in `test_mine_ladder` (the Mastery 5 line
  above, fixed); 282849485 and 282846522 exit 0 before the shaft boost fix.
- **Not changed**: the Picks page's line at the Deeps' six-figure powers ("Power 287,807 (yours alone: 221,390). For Deep 32,
  made at the Dwarven Forge.") is inside its 450 px by the tests' measure, but the harness renderer's wider font wraps it.

## Merged into 1.9.1 (int-191)

feat/mine-redesign (7965188) went into int-191 as one merge (no text conflicts: MineTrade.lua, Professions.lua, Quests.lua,
the .toc, UI_Mine.lua, UI_Professions.lua, test_mine_balance.py and test_mine_trade.py merged on their own, both sides kept).
Then it was wired into the other 1.9.1 parts:
- **The diggers on the welcome back card** (notes/1.9.1/qol.md, "As merged in int-191: the mine redesign"). Their login
  result was a chat line (log only by then, under the quieter chat's rule); it is a "Your diggers" row on the card now, shown
  the first time the window opens: "Your diggers brought up 478 Dirt, 120 Clay and 212 other goods. They dug 711 blocks in the
  Topsoil, and their cart is full." With the window already open it is one notice (`MN.DigAwayText`, as before).
- **The mine's own welcome back card** lost "Welcome back." from its first line (the window's card says it).
- **Chat.** The branch's new lines ("First steps done", the town growing) are notices for a real moment; the diggers say
  nothing at login but the card. test_chat_diet's normal hour has every digger working and no chat line.
- **The town bonus on fishing.** `TCF:EarnGold` pays it on fishing by hand, auto fishing, Pip, Mr. Pinchy's wish and fish sold,
  as on every profession path; `TCF:FishGoldMult` (the dock's prices, the Bag price, Pip's prices) counts it now too. The weekly
  tiers and ability ranks pay no Trade Gold. tools/tests/test_town_bonus_191.py: every path pays 1.05 times at Deep City, a
  sale at Gilly's the same; by-hand gathering is the same share of income at any stage; at Deep City, with every digger, Pip
  at his top level and auto fishing, the mine's worst minute and the diggers' best are 7.75 x + 0.19 x = 7.95 x of the real
  income (under 8.4 x; their sales leave the town out, so they shrink against an income that has it), and auto fishing with
  Pip at Goldshire Pond is about 0.08 x of its own.
- **test_mine_backdrop's texture budget** counted the whole window, which the other 1.9.1 branches grew by 788 textures; the
  window is built first now and the budget is the mine screen's own (3,027, as on the branch).
- **Seed-dependent tests, found and fixed** (the sweeps are in "Seed sweeps" below):
  - `test_mine_uses`, "reeling in by hand uses the bait" and "the fishing buddy never uses bait": the hand catch ran while
    Riggle's Fishing Contest (fishing 1.9.1) was open, and while it is open a quarter of the fish reeled in by hand are contest
    Speckled Tastyfish, which never use bait (as the game means). The second check only failed with the first. The contest is
    won for those checks. Proved by the same seeds passing with the contest's share set to 0 in a copy.
  - `test_mine_journal`, "no second copy of the curio found to dig": it dug the first curio it met and then looked for another
    copy of it, but the first was sometimes a rare 3 or 4 of its set with no copy in reach (seed 249414454: set 3's fourth,
    one copy in the whole search). It digs a curio that has a pair now. The sweep found a second cause in the same file: the
    on-screen part put the cat beside a Copper Seams curio, and where the layers' border (not a straight row) ran beside it the
    cat stood in the Topsoil, so the Journal opened on the Topsoil's page (seeds 1663395378, 976635408). The curio picked has a
    cell beside it in its own layer.
  - The main harness's "small-find gap clock": the clock runs only while a fight is on (Adventure.lua), and a find on a
    pack's last kill in the hour's last seconds left it at 0 before the next pack came. The harness's hour run alone fails
    so on 2 of 1,200 seeds (1185, 1448: the last find at 4,500.00 and 4,499.25 s of 4,500). The fight goes on now until some
    fighting has passed since the last find (at most 2 minutes, inside the 15-second gap, so no find comes in between). The
    game is right.
  - `test_mine_keys` timing: the read and dig time of the 1,000-hour save was the difference of two passes of about six
    seconds each under load, timed apart, so it swung with the load between them (2 of 49 runs failed even with CPU time).
    Both are timed a row of chunks at a time in the same Lua call, and the check is the save's own work against the world's
    (0.26 to 0.36 measured; at most 1). Write, load and the Map use this process's CPU time.

- **Two more seed-dependent checks the sweeps found:** `test_chat_diet`'s new "the diggers said nothing" looked for "digger"
  in every notice, and on seed 1460335034 the cat found loot on a Defias Digger: it looks for "your diggers". The main harness's
  "caught a fish" reeled once, and one hand cast in 30 is a big one that takes three clicks (seeds 1448 and 1630316313 in the
  gap clock sweep): the cast is made a plain one.

### Seed sweeps
Each test file alone with `check(seed, load_addon)`, as the harness runs it, on a copy of the tree
(scratchpad/m191: sweep.sh, sweepv.sh, mainsweep.py, findprobe.py, the seed lists and the sw_*.txt and mainsweep_*.log results).
| Test | Seeds | Before the fix | After |
|---|---|---|---|
| test_mine_uses | 64: 242378577, 249996729, 250704191, 260542283 and 60 more | 13 failed (those four and nine more) | 64 pass |
| test_mine_journal | 121: 249414454 and 120 more | 3 of the first 61 failed (249414454, 1663395378, 976635408) | 121 pass |
| test_mine_keys | 60, two at a time beside two to four other test runs | with CPU time alone, 2 of 49 failed (read and dig 4.1 s) | 60 pass; the save's share of the work 0.24 to 0.39 (limit 1) |
| the small-find gap clock (the harness's hour run alone, `findprobe.py`) | 1,200 (1000 to 2199) | 2 failed (1185, 1448) | 1,200 pass |
| the main harness section to the end of the small-find checks (`mainsweep.py`) | 60: 248141427, 1185, 1448 and 57 more | | 60 pass (1448 and 1630316313 first stopped earlier, at "caught a fish": a big one; with that fixed both pass) |
| test_chat_diet (diggers in the hour) | 80 | 1 failed (1460335034, the Defias Digger) | 80 pass |
| test_town_bonus_191, test_mine_diggers | 40 each | | 40 pass each |

### Left open after the merge
- (Fixed after the 1.9.1 review, qol.md "After the 1.9.1 review") A logout shorter than the card's 5 minutes
  (TCF.AWAY_MIN) brings no card; the rows that login added (the diggers', auto fishing's) now go in the log, as the diggers'
  login line did before the merge. The diggers' work while you play with the window closed 2 hours or more is on the card too.
- The ceilings: at a plain camp the M4 sum (the mine's worst minute 8.14 x and the diggers' best 0.234 x) with auto fishing
  and Pip on top (about 0.06 to 0.15 x, fishing.md) would come to about 8.4 to 8.5 x. Those two are income that runs whatever
  the cat does, by-hand gathering included, so they do not make digging beat gathering; the test holds the M4 sum and
  reports fishing's share beside it.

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
- **Meet Gilly, the Claim Trader.** She has a stall on the grass by the mine mouth, and a purse over her head means she would buy
  something you carry. Her card has five pages: Sell, Picks and upgrades, Your diggers, Your pick and What the mine gives.
- **Selling is at Gilly's now.** Every good shows its price and a Keep amount, and Keep starts at what your next pick and upgrades
  still need, plus 20 Dirt for filling holes, so Sell all leftovers never sells what you are saving. The Bag's Mine tab keeps your
  goods and Send, and Sell at Gilly's takes your cat straight to her.
- **Picks and upgrades are made with Gilly.** She shows your next pick with everything it takes, down to the ore for its bars,
  how much you have and where each good is found. Smelt and make smelts the bars from your ore and makes the pick in one click,
  and the Whetstone, the Helmet Lamp and the Strong Haft are made the same way. Your pick's page has the Pick Ladder: Mastery,
  Forge Stars, finishes and what comes next.
- **What the mine gives** sums up why to dig: better picks, your town bonus, your professions' recipes, quests and orders,
  Trade Gold, TapCoins and what is just for looks.
- **Go up is instant.** Go to camp is now Go up: a quick fade and your cat is at Gilly's stall, with her card open. Back to the
  face, Cart Stop rides and Go to... are instant too. Your camp's buildings still work from anywhere in the mine.
- **Hire diggers at Gilly's.** Once your camp has its Clay Furnace, Gilly hires out diggers for Trade Gold. They work old faces
  of their own in a layer you have reached and carry what they dig to their cart by her stall, while you play and while you are
  away, one cartload a day. Take the haul puts it all in your Bag. Hire up to 8, and make them faster, give them a bigger
  cart for a bigger cartload each day and send them deeper. When you come back, the Welcome back card says what they brought
  up while you were away.
- **Camp buildings and upgrades take Trade Gold too.** Every building and level after the Clay Furnace, and each rank of the
  Whetstone, the Helmet Lamp and the Strong Haft, now take some Trade Gold as well as their goods. The price follows your cat's
  income, so once its gathering spots are running (about ten of the first kind) it is a few minutes to a couple of hours of
  it, and it is paid when the last goods are in. Picks and decor still take goods only. The price shows on every button's row,
  and a button says Build or Make only when you have the goods and the Trade Gold. While your cat's spots earn less than that,
  the price says that its gathering spots earn it, and Gilly buys your goods too.
- **A goal card, always on.** The side panel's top shows your goal and its steps, down to the ore: what to dig, where each good
  is found, what to smelt and where to finish it, with how far along you are. Click a step, then Show me marks the way on the
  playfield: the nearest ore of its kind you have seen, the layer it is found in, or the button to press. It never moves your
  cat. All goals shows every step and the whole road ahead, every building and pick one after another.
- **First steps for a new mine.** Six things to try first: dig through the grass, dig some Copper Ore,
  open the kobold burrow's chest, place a candle, meet Gilly and build the Clay Furnace. When all six are done your account gets
  1,000 TapCoins, once. If your mine already has its Clay Furnace you are past them, and if you opened the burrow's chest before
  the update, it counts.
- **Fewer tabs.** Your camp's furnace, kiln and bench are in one Make list, with For my goal to show just what your goal needs.
  Every row says what it is for, and a recipe whose building is not built yet says which building and what it takes. Build and
  Decor are on the Camp board. Make and Camp are on the bar below and work from anywhere in the mine.
- **How it works.** One page on digging, your goods, making things, Gilly, the light, your other professions, your camp and
  diggers. It opens by itself on your first visit, and How it works on the bar below opens it any time.
- **Ladders are made by your cat's profession.** A Mage, Priest or Warlock hangs Rope Ladders made from Linen Cloth, a Rogue,
  Druid, Hunter or Shaman Rawhide Ladders from Light Leather, and a Warrior or Paladin Copper-Rung Ladders from Copper Ore.
  1 makes 5. Every cat starts with 50, and if your cats dug before the update, each gets one more for every ladder already in
  your mine. Pick a ladder up and you get it back. When you run out, your cat makes 25 more by itself, and if it has nothing to
  make them from, Gilly trades 5 for 20 Dirt. Go up always takes you to the top, ladders or not. How it works says which of
  your professions makes them.
- **Your camp now helps every cat.** As your camp grows into a town, every cat on your account earns more Trade Gold from its
  professions: 1% for a Hamlet, 2% for a Claim Town, 3% for a Boomtown and 5% for a Deep City. If your camp grew before the
  update, its bonus starts right away. The Camp board shows it where you build, with the next stage and what it needs, and so
  do the camp sign on the Professions page, Gilly's What the mine gives and All goals, where the buildings that grow your camp
  into the next stage say so. Selling your goods to Gilly is the one thing it leaves out.
- **Your Trade Gold at Gilly's.** Her card shows how much Trade Gold your cat has, on every page, and it goes up as your
  professions earn.
- **The mine and your professions, side by side.** Guild work orders that ask for mine goods wear the pick badge, and their
  tooltip says where the good is found. Warriors and Paladins see in their pick's tooltip that they swing 10% faster in the
  mine. What the mine gives, How it works and the camp sign's tooltip list every way the mine helps your professions.
- **Every good tells you more.** Point at a good anywhere and its tooltip says where it is found, which professions use it
  and what Gilly pays for it.
- **Smaller things.** The tools under your pick have their names. The swings here and in the layer below are in your pick's
  tooltip, and pointing at a block of rock says how hard the layer below is. Your pick's page shows Mastery, Forge Stars and the
  Claim Journal once they apply to you. Simple drops is on How it works. The daily quest Smelter's Shift is now called Furnace
  Shift.

## After the 1.9.1 review (int-191)

- **The sign:** "The Fargodeep Claim" is 14 px (`opts.titleSize` in `MK.Takeover`), so it stays on its line beside Back to
  Professions. (The where line under it is one line with no wrap, and keeps `UM.SIGN_SUB_CHARS` at 50: the review's render
  wrapped it because its stand-in font is wider than the game's and it drew one-line text as wrapping.)
- **All goals' road:** a note too long for its line takes two and its row grows (34 px); the rows go top down to the card's
  foot and the scroll stops when the last ones fill it (`UM.RoadNoteLines`, `UM.RoadMaxOff`).
- **The goal card:** a step's row is its full 24 px and its where line a px higher, so the selected step's frame no longer
  cuts through that line.
- **Keep:** Gilly's Keep also holds what the goal card's goal still needs (a camp building, or the Clay Furnace during First
  steps), kept "for the Kiln"; a Keep the player sets still wins. A row's own Sell no longer sells the goods the goal card is
  counting. The line under a row whose goods later builds still ask for says "24 still needed later" (it said "Sell all keeps
  24: still needed", a second Keep number on the row).
- **Ladders:** a Warrior's ladder strip says "Vein Copper Ore: 0", and Make's tooltip says the mine's Copper Ore (dug) doesn't
  make ladders.
- **Floating lines:** lines that come up together (a new layer, its TapCoins, a deepest row, First steps done) stack under
  each other instead of drawing over each other, and they go when a card covers the playfield.
- **Gilly's diggers:** "the deepest for now" (it said "as deep as they go") while a Deeper rank would take them further; "Hire a digger (3 of 8
  hired)".
- **Trade Gold on the camp board, Gilly's upgrades and the Pick Ladder's Whetstone:** the amount with the gold coin instead of
  the words, so a long amount stays on its line. Your pick's line leaves out "(84.5 on its own)" when it is the same power,
  the Picks page says "(yours: 221,390)" (was "yours alone", the "Not changed" line above: a little room now in any font),
  and the side panel's pick line says "Whetstone 0/5".


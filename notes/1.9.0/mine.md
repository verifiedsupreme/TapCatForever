# The Fargodeep Claim (1.9.0, mine branch)

## For players

- Your account gets a mine of its own under Elwynn Forest. It goes from the grass down through the Copper Seams, the Flooded Deadmines, the Silver Stream Mine, Uldaman and the Cauldron to Blackrock Depths.
- Every cat on your account digs the same mine, and every tunnel stays dug. Nothing in it resets, not even when a cat sells its business.
- Click a block next to your cat to swing at it. Hold to keep digging: down sinks a shaft, sideways drives a tunnel, and up hangs a ladder in every cell. One press digs up to 12 blocks.
- Click a block or an open spot further away and your cat walks there through your tunnels first. It climbs ladders, hops over small gaps and can never get hurt, even in a long fall.
- Right-click near your cat to place a ladder (free, as many as you like), a lamp, or Fill with Dirt to undo a dig. Right-click it again to pick it up and get back everything it cost.
- Every block drops something into the Bag of the cat that is digging: Dirt, Clay, Sand, Gravel, stone, Coal, Rock Salt, ore and gems. Ore from the mine says "(dug)" so it stays apart from the ore your veins bring in.
- Deeper rock is harder, and that is the only thing that slows you down. Better picks are made from what you dig.
- Each layer has a landmark with an old chest, starting with a kobold burrow just under the mouth. Deep down there are rare nodes that hold a rare find for your cat's profession.
- The first time your account reaches each new layer, you get TapCoins.
- Open the mine from the Fargodeep Claim sign on the Professions page, or type /tcf mine. Back to Professions leaves your cat right where it is.
- Your cat wears a candle helmet. Its light, and the lamps you place, show the ore around them. Tunnels you dug stay on screen when you walk away.
- Roll the mouse wheel to look around (hold Shift to look sideways). Hover a block to see how many hits it takes and what it drops.
- Every drop flies into the Bag on the bar under the mine, and the bar shows the last six kinds you found. The first time you find something, a card says what it is for. Simple drops, on the same bar, skips the flying.
- The panel on the right shows your camp, the next thing to build or make and what it needs, your pick and how hard the rock is here and below, how deep you are, and what you can place.
- The Map shows the whole mine with every tunnel you dug. The mouse wheel zooms in.

## For the developer

Milestone M1: the world and the digging rules, logic only (no mine screen yet). Spec: `mine_design.md`, `approved.md`.

### Files (TOC, after `Bag.lua`)

- `MineData.lua` (`TCF.MINE`, `MN`): the numbers (`MN.N`), the mine goods (`MN.MATS`, registered with `TCF.AddMat(..., "mine")`, each with `group`, `secs`, `source`; the dug ores are `mn_copper` ... named "Copper Ore (dug)" with `dug = "copper"`), the blocks (`MN.BLOCKS`, `MN.B`) with hardness and drops, the 7 layers, picks, upgrade lines, things to place, landmarks and the copper streak. `MN.BlockH`, `MN.Hits`, `MN.Power`, `MN.UpgradeCost`.
- `MineGen.lua`: `MN.Hash`, `MN.NewRNG`, `MN.CellRoll` (the old `PG.Hash` / `PG.NewRNG` from tag `pre-removal-180`, with a stronger finish so neighbouring chunks don't start alike), `MN.Tops` (wavy borders), `MN.GenChunk(seed, cx, cy, gen)`, `MN.NewWorld(seed)`.
- `MineSave.lua`: `db.mine` defaults and repair, the cell encoding, `MN.NewClaim(sv)` (the world plus what was dug: `Cell`, `Dug`, `SetDug`, `Ladder`, `SetLadder`, `Item`, `SetItem`, `LayerAt`, and `Way`, the path search's quick look: 0 shut, 1 open, 2 open with a ladder), `MN.SaveSize`.
- `Mine.lua`: `TCF:MineState()`, `TCF:MineClaim()`, `TCF:Miner()`, `TCF:MineForget()`, the miner object (input, clock, paths, swings, drops, placing, travel) and the Mine test boosts.
- `MatLibrary.lua`: one line, a material with its own `source` text says where it comes from.
- `Professions.lua` / `Bag.lua`: `TCF.MatSellable(m)` is false for mine goods; `TCF:SellMat`, `TCF:SellMatStack` and the stack trim (`TCF:MatBagTrim`) leave them alone.

### The world

- Rows 0..305, columns -512..511, 16 x 16 chunks (64 x 20). Row -1 is the surface; row 306 down and past the columns is bedrock. A chunk depends only on (seed, cx, cy, generator version), so the build order never matters.
- Generator version 1 is frozen. `test_mine_world.py` checks a digest of the whole mine of seed 424242; if it ever changes, dug tunnels would move. New layers (1.9.1) must come as a new chunk version for rows 306 and below only. New blocks may go anywhere in `MN.BLOCKS` (the save keeps no block ids and the digest uses block keys). The digest changed once more inside M1 (the Blackrock Depths node weights), before any release; from 1.9.0 on it is fixed.
- Per chunk: rock (layers blended over 3 rows at wavy borders of -2..+2 rows), 0-2 small caves (half rimmed with the layer's first ore, some with still water or lava in their floor, only where the floor's own layer has that liquid), ore veins of 3-12 (arcane crystal 1-3, seams 3-8) with rich middles, gem pockets, a rare node in about 1 chunk in 6 of layers 4-7, the odd 2 x 2 bedrock lump in layers 5-7, then the fixed stamps (copper streak rows 3-5 under the mouth, 7 landmark rooms with chests).
- Measured on one seed: about 1 rare node per 5.5 deep chunks, caves under 2% of cells, whole-mine generation 0.2 s in the test harness.

### Saving (`TapCatForeverDB.mine`, account-wide, made the first time something asks for it)

- `seed`, `gen`, `v`, `dug` and `lad` per chunk index, `items` (cell key -> "c" candle, "n" lantern, "d" filled), `pos`, `face`, `up` (pick, whet, lamp, haft), `stats` (blocks, deepest, chests, rare), `reached`, `bp` (blueprints).
- A chunk is written as "*" (all), "~"/"=" column/row runs (3 letters a run) or a 43-letter bitmask, whichever is shortest. Cells that can't be dug count as dug when written, so a dug-out chunk is "*".
- Measured: normal play (a laddered shaft to the bottom and a 160-cell tunnel every 6 rows, with lamps) about 10 KB; the whole mine dug, with a ladder column every 8 columns, a lantern in every chunk and 500 filled cells, about 83 KB.
- Old saves have no `db.mine` and are left alone until the mine is used. A broken `db.mine` is repaired and keeps its seed.

### Rules (`Mine.lua`)

- `M:Press(r, c, "left")`: a block next to the cat (4 ways) starts one swing; while held, it keeps swinging, and each broken block lets the cat step in and go on the same way (up: a ladder in the cell it leaves and the one it enters). 12 blocks a press at most (`holdmax` event). A press on a block further away paths to a cell beside it, then digs. A press on an open cell walks there (or as close as it can get). A click during a swing gives one more swing; a press elsewhere switches after the swing lands.
- `M:Press(r, c, "right")`: within 2 cells (Chebyshev), picks up a placed thing (full refund) or places `M.selected` ("ladder", "candle", "lantern", "fill"). Fill never goes on the cat's cell. Digging a filled cell gives the Dirt back too, and it does not count in `stats.blocks` (so filling and digging the same cell can't pad the later "blocks dug" Leaderboard field).
- Paths: breadth-first over open cells (and still water), with walking, ladders up and down, a hop up one cell, a hop across a one-cell hole, and falling. At most `PATH_MAX` (12,000) cells taken in: about 35 ms at the cap in the test harness's Lua 5.1 (each cell is looked up once a search through `claim:Way`). A press on a block with no open, standing cell beside it (deep in the rock) is turned down before any search. The search tables are emptied after every search, and dropped for new ones after a big one (over 4,096 cells: garbage once a click, never a frame), so they never hold more than one search's cells. A cell that can be reached but lies beyond the cap gets the nearest cell found (a walk) or `nopath` (a dig); clicking again from there goes on.
- Holding down: when a block breaks under a cat that a ladder still holds, it steps into the hole (then falls as far as it would); otherwise it falls in. So holding down from the bottom of a laddered column, or anywhere in a laddered shaft, sinks a shaft too.
- `M:Step(dt)` runs moves and swings off the time it is given (no per-frame garbage: checked in the test). `M:CatPos()` gives the fractional place for drawing. `M:PopEvents()` gives a pooled event list: swing, hit (dmg, hits), break, drop (mat, n), chest, rare, layer (index, coins), fall, travel, place, pickup, cant, cantplace, far, nopath, holdmax.
- Swing time 0.40 s (`HAFT` ranks 0.373, 0.347, 0.32), times 0.9 for a Mining-family cat. Power = pick power x (1 + 0.05 x Whetstone). Hits = ceil(H / power).
- Drops: into `TCF:ProfState().mats` of the cat being played. Extras roll from `MN.CellRoll(seed, r, c, salt)`, so a reload never rerolls them. Ore: 1, two with 30% (50% in a vein's middle), plus 25% the layer's stone. Earthworms 8% at the grass to 15% at the bottom of the Topsoil.
- Rare node: the digging cat's own family rare find of the node's tier (`TCF.RARE_FINDS[fam]`, spot 2 / 4 / 7), counted in `WorkshopState().found`. The node is dug once and never comes back.
- Chests: the landmark's goods into the Bag and its blueprint into `db.mine.bp`. Chat lines use `lm.at` ("in the kobold burrow", "by the Titan wall") and `MN.LayerInText` ("the Fargodeep Copper Seams", "Blackrock Depths"; layers with `the = true` get "the").
- First time a layer is reached: `MN.LAYER_COINS` (2k, 4k, 6k, 8k, 12k, 18k), once per account.
- Go to camp / Back to the face: free, along the tunnels at a speed that fits 2 seconds; if there is no path (walled in, or too far to search) the cat is simply there after 2 seconds.

### Test boosts (group "Mine")

+500 of every mine good, every pick and upgrade, next pick, next layer down (then back to the camp), dig a room around the cat, reset the mine (same world, nothing dug).

### Tests

`tools/tests/test_mine_world.py`, `test_mine_dig.py`, `test_mine_save.py`.

### Where M1 differs from the design, and why

- Ore is 1.25 times as hard as its rock, not 1.2: with 1.2 the design's "5-6 hits" came out 4-5 in four of the six layers. Now ore at home takes 5-6 hits (4-5 in the Copper Seams).
- "Too hard for your pick" starts at 10 hits: two layers too deep is 11-15 hits in the design table, one layer too deep at most 8.
- The cat can hop up a one-cell step and across a one-cell hole. Without it, the first shaft cut the surface in two.
- The camp is 3 columns west of the mouth, so "Go to camp" doesn't drop the cat back into the first hole it dug.
- The design names six landmarks for seven layers; the Copper Seams get the Jasperlode cart stop.
- Rare nodes: Black Diamond from layer 4, Star Ruby from 5, Blood of the Mountain in Blackrock Depths only. Weights 60/30 in layers 4 to 6 and 45/30/25 in Blackrock Depths: with 10% Blood everywhere, about 1 seed in 60 had no Blood of the Mountain node at all. Every mine now holds several (tested: at least 3 Blood and 5 Star Ruby).
- Lamps: a Kobold Candle lights 3 cells, an Iron Lantern 5 (the design gives no radius). The light itself is drawn by the screen (M2).
- The mine goods sit in the Bag's Gathered tab until the Bag gets its Mine section; their `value` is 0 and `TCF.MatSellable` keeps them out of the Bag's flat-price selling and its stack trim until selling in seconds of income (design 7.3) comes in. That selling must also decide what the stack trim does with them; until then a mine good can grow past the bag's stack size. Bars and goods are registered now because pick and upgrade costs name them; nothing makes them yet except the test boost.

### Milestone M2: the mine screen

Spec: `mine_design.md` sections 2, 4, 9 and the mockup `mine_mockup.png`.

#### Files (TOC, after `UI_Monument.lua`)

- `UI_MineKit.lua` (`TCF.UI.MK`): the takeover view (`MK.Takeover`, from the removed `UI_ProfGames.lua`), the cursor (`MK.CursorIn`), clipping, and particles, floats and the screen bump. Particles make all their textures up front and never allocate while emitting (the old kit used `table.remove` pools and option tables made per call).
- `UI_Mine.lua` (`TCF.UI.MINE`, `UM`): the playfield (the old Deepdelve renderer: 17 x 11 slots of block, crack, glint and fog textures on one grid frame), the light, the camera and the wheel, the cat with the candle helmet and the arcing pick, the readout, input, the miner's events, open and close, and the two layouts.
- `UI_MinePanel.lua`: the side panel, the haul bar and the flying drops, the compact HUD, first-time cards, the first-five-minutes hints, the Map, the Professions header sign (`TCF.UI.MineHeader`) and the screen's test boosts.
- `UI_Window.lua` / `UI.lua`: the takeover plumbing came back (`win:Takeover()`, `win:SyncTakeovers()`, `win:IsWideView()`, the placement and `OnPlaced`); the page under a takeover is hidden and not refreshed.
- `UI_Professions.lua`: `page.goldText` and the call to `TCF.UI.MineHeader` after the Monument button; `page.mineRefresh()` gives the gold the smaller font where the sign would meet it.
- `Core.lua`, `Compendium.lua`: `/tcf mine` (the Compendium's command filter lets it through; the usage lines name it).
- `MineData.lua`: `MN.USES`, `MN.ABOUT` (a sentence of its own for the candle, the lantern and Flint) and `MN.UseLine(key)` (the cards' lines; the camp's bars and goods have them too), `MN.CAMP` (the camp's buildings and costs from design 7.5), `MN.GOALS`, `MN.CampLevel`, `MN.NextGoal(sv)` (the NEXT card: the Clay Furnace, then the Miner's Pick, design 9.6) and `MN.CostRows`. Each layer has a `short` name for the panel's hit lines ("Uldaman below: 7-8 hits").
- `MineSave.lua`: `sv.tips` (hints done) and `sv.seenMats` (goods whose card was shown) are repaired when present.
- Art: `Art/mine/` from `tools/make_mine_art.py`. The old Deepdelve tiles are copied cell by cell from the tag `pre-removal-180` into one atlas per layer (`UM.ATLAS` mirrors the script's `ATLAS`; the test checks they match); new cells in the same style: coal, rock salt and brimstone seams in each layer's rock, packed dirt, and the props a candle, a lantern, the tent, the signpost, a lamp glow and a map pin. Walls, cracks, helmet, pick, liquids, sky, glow, ring and particles are copied as they are. `camp.tga` (the old Hub's mine mouth) stands in for the camp picture until the camp is built.

#### How it is drawn

- The view is a takeover over the Professions tab, like the Casino: the sign (title, where the cat is, Back) over the character column, the root (870 x 482) under it: playfield 640 x 400 with the readout line (18) under it, side panel 214 x 418, haul bar 870 x 60.
- Only the visible window of the mine is looked at: a re-skin reads the 19 x 13 cells around the view once (`claim:Cell`, `claim:Dug`) and the lamps within 6 cells of it (`UM.LAMP_REACH`, the lantern's 5 plus its dim ring), and touches only the slot textures whose look changed. Every one of those lamps bakes its light into a value per visible cell, so there is no cap on lamps; only the glow textures are a pool (`UM.LAMPS_MAX`, 32), given to the lamps in view first. It runs when the view crosses a cell, the cat enters a cell, the light changes or an event marks the mine dirty; between those, one `SetPoint` moves the grid.
- Light: the helmet lamp (`M:LightRadius()`, 3 to 6) with a dim ring 1.5 cells wide, each Kobold Candle (3) and Iron Lantern (5), the lit kobold burrow, and daylight in rows 0 to 2. Ore, gems, rare nodes and chests show (and glint) only in the light; out of it they look like the layer's rock. A cell out of the light is drawn dim if it was seen, black if not. Seen: lit this session, or a dug cell or one beside a dug cell (saved, since the dug cells are). Lit cells are not saved, to keep the save small.
- The camera keeps the cat in the middle column, 4 rows from the top; the wheel adds a look offset (Shift: sideways) that eases back once the cat walks off its cell.
- The cat: the vector cat at 48 px with the candle helmet and a flickering flame, the pick head tinted by pick. It wears the cat's looks without its hat, weapons and shield (`UM.MINE_BARE`); the look is put on again when another cat is picked while the mine is open, and each time the view shows.
- The sign: the title beside the Back button on the top line, and the line under them ("Silver Stream Mine, row 110. Deepest: row 131") gets the sign's whole width (`wideSub` in `MK.Takeover`). The side panel's hit lines use the layers' short names, and "Too hard for your pick here / below" has a line of its own. The haul bar's slots are 36 px, 56 apart, with the name under each in 9 px on up to two lines. A swing winds up from wherever the pick is, then strikes in an arc (down for a dig below, up for one above).
- Events: a hit throws chips in the block's tint and shakes the block; a break throws dust and chips, and ore, gems and rare nodes give a small screen bump; the cat's face: focus while swinging, happy on ore, sparkle on gems, chests, rare finds and a new layer. Floats for placing problems, "can't get there", 12 blocks a press, chests, rare finds and new layers.
- Drops: each drop's icon arcs (0.45 s) from its block into the Bag button (pool of 12; drops from one block leave 0.07 s apart; gems and rare finds leave a gold trail); landing bumps the Bag, moves the kind to the front of the haul bar (6 kinds, the Bag's count, a "+n" badge) and counts "Last finds this trip". `db.ui.mineSimpleDrops` (the check on the haul bar) lands them at once.
- First-time cards: the first time the account gets a good, a 2 s card "New: Coal. Used for: ..." (queued, 8 at most). "Sells for Trade Gold." is added once `TCF.MatSellable` allows the good.
- The readout and the hint share the line under the playfield: the hint takes the width its text needs (up to 340) and the readout the rest, so they never overlap.
- Hints (right end of the readout line): "Click the grass under your cat." until the first block; "Hold to keep digging." until a held dig goes 2 blocks on (or 20 blocks); "Copper Ore comes in veins. Follow it." while copper glints in view until the first copper; "Hold on the block above you. Ladders are free." from row 3 until the cat digs upward, uses Go to camp or Back to the face, or has dug 150 blocks; "Right-click to place a candle. Lamps stay lit and show ore." after the burrow chest until a lamp is placed (the chest also chooses the candle).
- The Map: the whole mine (1024 x 310 cells with the sky) scaled to fit the playfield, the layers as bands, the dug cells as rectangles: each row's runs go across chunks, and a run with the same ends as one in the row above makes that rectangle a row taller (a shaft is one piece). Built when the map opens after more digging. A 40,000-cell random-walk dig (a player following ore) takes about 1,700 pieces (the old per-chunk runs took 4,200). Past `UM.MAP_MAX` (6,000) the map is made again from 2 x 2 cells, then 4 x 4 and so on, each drawn when any of its cells was dug, so no tunnel is ever left out (at the Map's own size a cell is under a pixel). pins for the cat, the camp and the landmarks whose chests were opened. The wheel zooms (1x to 16x) around the cat; a click closes it.
- Compact window: the takeover is scaled like the Casino and set at the top of the page area; the side panel folds into a HUD row (NEXT, the pick, the things to place) over the playfield, and the playfield, readout and a shorter haul bar (4 kinds, no trip line) are scaled to the width.
- The panel refreshes at once after an event that changes it, and otherwise looks once a second at a number made from what it reads (the cat's place, the deepest row, the pick and upgrades, the camp, the mine goods in the Bag) and refreshes only when that changed, so a standing cat's frames make no garbage at all.
- Nothing is created while the screen runs: particles, floats, flights, cards, lamp glows and map pieces are pools (the map pool only grows when the mine does). A standing cat's frames allocate nothing; walking allocates only when the hovered cell's readout changes.

#### Test boosts (group "Mine")

Open the mine screen; first-time hints and cards again; Simple drops on or off (with M1's goods, picks, depth, room and reset).

#### Tests

`tools/tests/test_mine_screen.py`.

#### Where M2 differs from the design and the mockup, and why

- A takeover of the main window, not a window of its own: the addon's big views (the Casino, the old Deepdelve) cover the window the same way, so the tabs stay at hand and the compact window works. The mockup's title bar and close button are the sign (title, where the cat is, Back to Professions).
- Seen cells: dug cells and the cells beside them stay drawn for good; other cells lit in a session stay drawn until a reload. Saving every lit cell would add up to about 60 KB to a save meant to stay under 100 KB.
- The readout names the block ("Iron vein, 5 hits (2 left), drops 1-2 Iron Ore, 25% Heavy Stone"), and a cell nobody has seen says so instead of telling what is in it.
- The location tag reads "Silver Stream Mine. Below: Uldaman Excavation (row 156)" and the hint has no arrow: the game font has no arrow glyphs.
- The camp picture is the old Hub's mine mouth until the camp exists (M3). The NEXT card counts the digging cat's own Bag; handing goods in to the camp comes with the camp.
- Hint 6 of design section 9 ("look for the pick badge on recipes") waits for the pick badge.
- Simple drops is a check on the haul bar, not on the Settings page, so it is where the drops are.
- The compact haul bar shows 4 kinds, not 6, so it fits the phone-width window.

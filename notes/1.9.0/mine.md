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
- Lamps: a Kobold Candle lights 3 cells, an Iron Lantern 5 (the design gives no radius). The light itself is drawn by the screen (later).
- The mine goods sit in the Bag's Gathered tab until the Bag gets its Mine section; their `value` is 0 and `TCF.MatSellable` keeps them out of the Bag's flat-price selling and its stack trim until selling in seconds of income (design 7.3) comes in. That selling must also decide what the stack trim does with them; until then a mine good can grow past the bag's stack size. Bars and goods are registered now because pick and upgrade costs name them; nothing makes them yet except the test boost.

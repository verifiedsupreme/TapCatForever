# The Fargodeep Claim, v2: an endless mine that keeps you digging

A proposal for you to approve. It answers your last message:

> "idk about a too hard for your pick message? idk i feel like it should just take a ridiculous amount of swings. we also need to figure out mechanics for keeping them engaged and upgrading. also can we not make the mine stretch out like infinitely basically?"

It is built from three designs (a pick ladder, a discovery journal and a growing camp) and a judge's review of them. The mockup is `mine_v2_mockup.png` (path at the end). Nothing in the game has changed yet.

**One thing to check first.** I read "can we not make the mine stretch out like infinitely" as "can't we make it endless". Everything below assumes that. If you meant the opposite (keep it a fixed size), say so: then the endless width and the endless Deeps go, and the rest still works with two more layers (the Magma Halls and the Molten Core) and a bottom under them. This is choice 1 in "Your calls".

## The short version

1. **No "Too hard" label.** A block takes the swings it takes, `ceil(hardness / power)`, however many. A big number gets a ring and a count, and the cracks are remembered.
2. **The mine never ends.** It goes on forever to the sides, and downward past Blackrock Depths into the Magma Halls, the Molten Core and then an endless run of **Deeps**, each 40 rows, 30% harder and richer than the one above, like Adventure's Heroic tiers. Nothing ever runs out.
3. **Upgrades never run out.** A new pick for every Deep (about every 6 to 9 hours of play, forever), with smaller wins in between: Layer Mastery, depth markers, Whetstone ranks and Forge Stars. In the pace model something finishes every **14 minutes** at the median, and the longest wait is under about an hour (today: up to 3.7 hours).
4. **Finding things.** A **Claim Journal** fills in as you dig: curios (fossils, relics, lore pages) about every 3 to 5 minutes, sets of 4 that turn into camp decor, and big buried Wonders. Your camp grows into a town you can see.
5. **Money stays sane.** TapCoins from the endless part are about 500 a week for a casual player (they earn about 56,000). Trade Gold stays about a third of income while digging, and this fixes a leak where old layers sell for a whole income.
6. **Ship timing:** my recommendation is to ship 1.9.0 now with the mine switched off, and bring the endless mine as the next update's headline. Details and the other options are in "Ship now or later".

---

## 1. No "Too hard for your pick"

**The rule:** a block takes `ceil(H / power)` swings. No label, no judgement. The only things you can't dig stay as they are: the bedrock lumps and landmark walls.

**What you see** (the readout under the mine and the panel's hit lines):

| Situation | Today | New |
|---|---|---|
| Your own pick at home | "Blackrock, 6 hits" | "Blackrock, 6 swings (4 left). Drops 1 Blackrock Chunk." |
| Old Kobold Pick in Blackrock Depths | "... Too hard for your pick" | "Blackrock, 104 swings, about 40 s" |
| Shadowforge Pick in the Molten Core | n/a | "Core Rock, 16 to 20 swings" |
| Old Kobold Pick in Deep 1 | n/a | "Obsidian Rock, 415 swings, about 3 minutes" |
| Deep 3 pick in Deep 13 | n/a | "Vault Rock, 68 to 85 swings, about 30 s" |
| Old Kobold Pick in Deep 20 | n/a | "Rift Rock, 60,670 swings, about 7 hours" |
| Panel hit lines | "Too hard for your pick below" | "Here: 5-7 swings. Below, Deep 4: 7-8 swings." |

- **Big numbers look like progress, not a wall.** Over 12 swings, a ring fills round the block and a count ticks ("31 / 96"). The three crack stages spread over the block's swings. Counts read "6,017" and "2.1 million", times "about 35 minutes".
- **Cracks are remembered.** Today the damage resets the moment you hit another block (`Mine.lua:466`). New: the last 16 blocks you hit keep their damage for the session, and the one you were on is saved (`sv.wear`). Step aside for a gem and your 80 swings are still there.
- **Holding is unchanged.** One press still digs at most 12 blocks (`HOLD_MAX`). A weighted mouse on a 400-swing block does one block of work. No new cap.
- **The bot** (`tools/mine_sim.py`) keeps its own "skip blocks over 2.5x the home pick's swings" rule inside the sim, so the measured 31.4 hours to the Shadowforge Pick does not move.

How hard "ridiculous" gets, by how far ahead of your pick you dig:

| Deeps ahead of your pick | 1 | 2 | 5 | 10 | 20 |
|---|---|---|---|---|---|
| Swings, times your home swings | 1.3x | 1.7x | 3.7x | 14x | 190x |
| A rock block (home is 6) | 8 | 10 | 22 | 83 | 1,140 |

So a peek one or two Deeps down is easy, ten Deeps down is a long slog, and twenty is "a ridiculous amount of swings".

---

## 2. The endless mine

### 2.1 Its shape

| # | Layer | Rows | Rock hardness | Home pick (power) | Swings at home |
|---|---|---|---|---|---|
| 1-7 | Topsoil to Blackrock Depths (as in 1.9.0) | 0-305 | 1 to 130 | Old Kobold to Shadowforge (1 to 20) | 4 to 7 |
| 8 | **Magma Halls** | 306-355 | 182-228 | Magmaforged Pick (36) | 6-7 |
| 9 | **Molten Core** | 356-405 | 319-399 | Core Splitter (65) | 5-7 |
| 9+k | **Deep k** | 406 + 40(k-1), 40 rows | 415 x 1.3^(k-1), +25% top to bottom | Deep k pick (65 x 1.3^k) | 5-7, every Deep |

- **Every Deep is 30% harder than the one above, and its pick 30% stronger**, so a fresh pick always takes 5 to 7 swings at home. Within a Deep the rock gets 25% harder top to bottom, so the step between Deeps is a smooth 4%.
- **Endless to the sides.** Every layer goes on left and right with the same rock, ore, seams and gems. Clay is in the Topsoil at column -40,000 just as at column 0. (The keys allow about a million columns each way: 44 hours of walking. In practice there is no edge.)
- **The Magma Halls and the Molten Core** use the old Deepdelve art you kept (tag `pre-removal-180`: `tiles_8`, `tiles_9`, `wall_8` to `wall_10`). The Molten Core's landmark is the **Firelord's Seal**: the old `ragnaros.tga`, asleep, a place to visit and never a fight.
- **The Deeps cycle through five themes.** From the second time round each gets a numeral and a deeper tint: Deep 6 is "Obsidian Deeps II", Deep 11 "Obsidian Deeps III". Art is recoloured from the existing tiles.

| Theme | Rock / stone | Ore, then bar | Gem | Art from |
|---|---|---|---|---|
| Obsidian Deeps | Obsidian Rock / Obsidian Rubble | Obsidian Ore (dug), Obsidian Bar | Night Glass | `tiles_6`, darkened |
| Crystal Hollows | Crystal Rock / Hollow Stone | Crystalline Ore, Crystalline Bar | Power Crystal | `tiles_5`, old `crystal.tga` |
| Titan Vaults | Vault Rock / Vault Stone | Runed Ore, Runed Bar | Titan Shard | `tiles_4`, the Titan wall |
| Earthen Halls | Earthen Rock / Earthen Stone | Earthen Iron, Earthen Bar | Jade Heart | `tiles_3`, recoloured |
| Elemental Rift | Rift Rock / Riftstone | Elemental Ore, Elemental Bar | Storm Pearl | `tiles_7`, recoloured |

- **Magma Halls goods:** Scorched Stone, Sulfuron Ore (dug), Dark Iron carried over, Fiery Core gems. **Molten Core goods:** Core Stone, Elementium Ore (dug), Lava Core gems. Names that match a Mining-vein material keep the 1.9.0 "(dug)" rule and their own key, as Copper Ore (dug) does today. No deep gem reuses a profession rare find (Black Diamond, Star Ruby stay rare).
- **Every Deep has the same mix:** its own ore (6.5% of cells), a Thorium or Dark Iron carry-over (1.5%), a Coal seam (2%, so Coal never runs out deep), gems (0.8%), 0 to 2 still caves, one landmark room with a chest, and one big buried Wonder (section 4).
- **Each Deep's ore, bar and stone are their own items** (keys like `mn_d6_ore`, registered on first drop with `TCF.AddMat(..., "mine")`). This has to be per Deep: if Deep 6 shared goods with Deep 1, you could pay Deep 6's pick from rock that breaks in one swing. Gems are per theme.
- **The Bag stays readable.** The Mine tab folds each Deep under one heading ("Deep 6: Obsidian Deeps II"). Once that Deep's pick and stars are done, "Sell leftovers" clears its goods. A year of play reaches about Deep 16 to 23, so about 50 to 70 Deep items, most of them folded away.
- **Rare profession nodes** (Black Diamond, Star Ruby, Blood of the Mountain) stay inside the 1.9.0 box only, so the rare-find supply is as tuned today. Outside the box the same kind of spot holds a Journal curio instead.

### 2.2 How the code handles a world with no edges

| Part | Today | New |
|---|---|---|
| Generation | `MN.GenChunk` v1, frozen digest for rows 0-305, columns -512..511 | v1 stays for that box. **Generator 2** builds every other chunk (sideways at any depth, and below row 305) with the same recipe code and a layer table from `MN.Layer(i)`: fixed for layers 1 to 9, worked out and remembered for Deeps |
| Wavy borders (`MN.Tops`) | worked out once for 1,024 columns | worked out per column on demand (it is already a pure function of seed, layer and column), cached per 64 columns. Same values inside the old box |
| Which layer a cell is in (`layerAt`, MineGen.lua:111) | loops over the 7 layers, clamps the column | picks the candidate layer by row, then checks the wavy border; no clamp |
| Chunk cache | keeps all 1,280 chunks forever | an LRU of 512 chunks (a chunk builds in about 0.16 ms) |
| Save keys | chunk `cy*64 + (cx+32)`, cell `r*1024 + (c+512)` | chunk `cy*131072 + (cx+65536)`, cell `r*2097152 + (c+1048576)`. All exact in Lua 5.1 doubles |
| Path search keys (`Mine.lua:150`) | `(r+2)*1100 + col` | relative to where the search starts: `(dr+16384)*32768 + (dc+16384)`, the cell below is `k+32768`. The 12,000-cell cap stays, so a search can never leave that box |
| Seen cells (`UI_Mine.lua:307`) | `r*1100 + c` | the new cell key |
| Clamps | `MineSave.lua:88-103` on `pos`, `face`, `deepest`; `inside()`; `World:Base`'s column test; the camera (`UI_Mine.lua:694-695`) | all gone, except the sky above the grass |
| Far trips | Go to camp / Back to the face (2 s) | the same, plus your Cart Stops (section 3.6) |
| Map | the whole mine scaled to fit | the box you have explored (built from the dug-chunk keys) plus a margin, with pan, zoom and a depth ruler down the side; built in pieces of 32 x 32 chunks, and only pieces you dug in are rebuilt |

**The seam at row 305.** The 1.9.0 world is frozen so dug tunnels never move. Two details matter at the old bottom: the Magma Halls' wavy top must not reach up into rows 304 and 305, and changing what lies in rows 306 to 319 must not move the veins in rows 304 and 305 of the same chunk row. If the mine has not shipped yet (my recommendation), the simple fix is to **re-freeze the digest once** with the Magma Halls in the layer list. If it has shipped, keep that one border flat and build chunk row 19 cell by cell. Either way, no save migration is needed if the new keys go in before the mine reaches players.

**Hardness never overflows in practice.** 1.3 to the power of the Deep number stays a normal number for about 2,700 Deeps (about 19,000 hours of play). The game clamps at Deep 2,000.

### 2.3 How the save grows

Only dug cells are saved. Measured on the bot's 1.9.0 run: 64.5 KB at 31 hours, about 2 KB per active hour. A new chunk format (the ladders written as a mask over the dug cells only, which the M5 notes measured as about 10 KB of 60) keeps it near that.

| Play | Active hours | Save |
|---|---|---|
| The Shadowforge Pick | 31 | about 55 to 65 KB |
| A year at 40 minutes, 5 days a week | 173 | about 0.4 MB |
| A year at 40 minutes a day | 243 | about 0.5 to 0.6 MB |
| A year at 2 hours a day | 730 | about 1.5 to 1.8 MB |

Harmless for WoW's saved variables. A guard test builds a 1,000-hour save and checks it loads and writes in time.

### 2.4 The world stops running out

Today the world is finite, so the M5 review had to shrink the weekly asks to make Clay, Coal, Thorium and Emeralds last "a year and more". With endless width and a Coal seam in every Deep:

- Nothing runs out. Clay, Coal, Rock Salt and Arcane Crystal are always a walk sideways away, and Cart Stops make that walk short.
- The year check in `test_mine_balance.py` becomes a distance check: after three years of every mine ask, the nearest untouched Clay, Coal and Thorium are still within a short walk of a stop.
- The Claim Foreman's crate and the Commission part follow you down: the crate asks for your deepest bar and gem, Deeps included.
- Whether to put back the amounts the M5 review cut is your call (choice 6).

---

## 3. Upgrades that never run out: the Pick Ladder

All the upgrades sit on one new tab of the camp card, **the Pick Ladder** (right side of the mockup). It shows the next pick, the Whetstone, this layer's Mastery, the Forge Stars, the Journal and the next milestones, each with its bar. The NEXT card on the side panel still shows just the one next thing.

### 3.1 Five time scales, no top rung

| Upgrade | How often | What it does | Paid with |
|---|---|---|---|
| **Layer Mastery** (new) | every 6 to 25 min, about 50 at the top ranks | 20 ranks in every layer, each +0.75% pick power in that layer (+15% at rank 20). Ranks 5, 10, 15 and 20 turn that layer's band on the Map bronze, silver, gold and glowing | blocks dug in that layer: rank n needs 150 x 1.12^(n-1) (rank 1: 150 blocks, rank 20: 1,290) |
| **Depth markers** (new) | every 10 new rows | "Row 480: deepest yet." A marker sign on the wall and the Map, and your Leaderboard depth moves | nothing, just getting there |
| **Whetstone** (as today) | about once an hour | 5 ranks per pick, +5% each, back to 0 on a new pick | 100 to 500 of the next layer's stone |
| **Forge Stars** (new) | a burst after each pick | 3 stars per retired pick, reforged at the new **Deep Anvil**. Each star is +1% power, up to +20%. After that every 3 stars unlock a **pick finish** (a look for your pick: Ember Edge, Frost Edge, Runed, Gilded, Starlit and more), and the star count shows on your pick and the Leaderboard | goods of that old pick's home layer, about 10, 20 and 30 minutes of digging there (old layers break in 1 to 3 swings, so this is a quick romp back up) |
| **A new pick** | every 6 to 9.5 h | made for the next Deep, 30% stronger | that Deep's bars and gems, and your home stone |

- **Stars stay bounded on purpose.** If they kept adding power, the rock would have to keep chasing them. Capped at +20%, a fresh pick with all its stars still takes 5 or 6 swings at home after fifty picks.
- **The Helmet Lamp and Strong Haft** stay as they are (3 ranks each). One more short line comes with the Magma Halls: the **Assay Office**, 3 ranks of "ore sight" (ore glints 1, 2, then 3 cells past your lamp's light), paid in Magma Halls and Molten Core goods.

### 3.2 The pace (a model, then the bot)

The numbers before the Shadowforge Pick are the bot's (mine.md). After it they are a pace model fitted to the bot's own measurements (seconds per block = 0.39 x swings + 0.28; the typical player at 0.87 of the careful bot). The bot has to confirm them once the Deeps exist.

| Pick | Made for | Power | Stretch | Active hours in all | Day at 40 min a day |
|---|---|---|---|---|---|
| Shadowforge (measured) | Blackrock Depths | 20 | 10.7 h | 31.4 | 47 |
| Magmaforged | Magma Halls | 36 | 11.5 h | 43 | 64 |
| Core Splitter | Molten Core | 65 | 11.9 h | 55 | 82 |
| Obsidian Pick | Deep 1 | 84.5 | 6.1 h | 61 | 91 |
| Crystal Pick | Deep 2 | 110 | 6.3 h | 67 | 101 |
| Deep 5 pick | Deep 5 | 241 | 6.8 h | 87 | 131 |
| Deep 10 pick | Deep 10 | 896 | 7.6 h | 123 | 185 |
| Deep 20 pick | Deep 20 | 12,353 | 9.5 h | 211 | 316 |
| every pick after | | x1.3 | 9.5 h | | every 14 play days |

- **The Magmaforged Pick and the Core Splitter take about 12 hours each**, a step longer than the Shadowforge Pick's 10.7 h, as you asked for later picks. They include the Deep Anvil's first burst: the six picks you have retired by then give 18 stars, about 6 hours of quick digging in old layers, half in each stretch.
- **Then the Deeps come quicker and smaller** (6 hours at first), because each Deep is 40 rows and the long game is about how many you have done. Pick costs grow 3% a Deep, so the stretches grow slowly to 9.5 hours by Deep 20 and then stay there. If you would rather they stay at about 6.5 to 7 hours forever, or keep growing, that is choice 3.
- **How deep a year gets you** (after a Shadowforge Pick at 31 hours): 40 minutes, 5 days a week: about Deep 16. 40 minutes every day: about Deep 23. 2 hours a day: about Deep 74.
- **How often something finishes** (model, after the Shadowforge Pick, a pick, a Whetstone rank, a Mastery rank or a star): **median 14 minutes, 9 in 10 under 33 to 41 minutes, longest 48 to 67 minutes.** Today's 1.9.0 has waits of 2.9 to 3.7 hours. Curios (section 4) come on top of that, every 3 to 5 minutes.
- **Mastery reaches layers 1 to 7 too**, so it would bring the Shadowforge Pick a little sooner. Re-run the bot and nudge the three deep hardness numbers to keep it at about 31 hours.

### 3.3 Costs, with examples

| Thing | Example cost |
|---|---|
| Magmaforged Pick | 1,960 Sulfuron Bars, 3,920 Blackrock Chunks, 12 Fiery Cores |
| Core Splitter | 2,020 Elementium Bars, 4,040 Scorched Stone, 12 Lava Cores |
| Crystal Pick (Deep 2) | 1,530 Crystalline Bars, 3,060 Obsidian Rubble, 8 Power Crystals |
| Deep k pick | 1,400 x 1.03^(k+1) of Deep k's bars, twice that of your home stone, 8 of the theme's gem (the 3% stops growing at about Deep 20) |
| Whetstone rank n of a Deep pick | 100 x n of the next Deep's stone |
| Forge Star 1 of the Dwarven Pick | 800 Solid Stone and 120 Mithril Bars (about 10 minutes in Uldaman with a Deep pick) |
| Deep Anvil | built with Magma Halls goods (opens the stars) |

### 3.4 What a returning player sees on the Pick Ladder

"NEXT PICK: Crystal Pick. Crystalline Bars 640 / 1,530." "Obsidian Pick: Whetstone 3 / 5." "Crystal Hollows Mastery 7 / 20." "Forge Stars 23 (power +20%, full). Next finish at 26 stars." "Row 480 marker: 2 rows past your deepest." Always three or four things within reach.

### 3.5 The camp grows into a town

The camp builds you already make (`MN.PROJECTS`) now also grow the place you can see, west of the mine mouth. It adds no new mechanic and no power, just a picture that changes.

| Stage | When | What appears |
|---|---|---|
| Camp | from the start | the tent and the campfire (as today) |
| Hamlet | Clay Furnace, Kiln, Mason's Bench and the Timber Cabin | a well, a second cabin, a cart track |
| Claim Town | the Stone Lodge, the Dwarven Forge, 6 decor | a market stall, lamp-lit street, a chapel |
| Boomtown | the Deep Anvil, 3 Cart Stops, 12 decor | a lift tower over the mouth, a saloon |
| Deep City | reach Deep 5, 20 decor | stone halls, a big forge glow, banners |

### 3.6 Cart Stops

With the Deep Anvil you can place **Cart Stops** in your tunnels (up to 12; each 60 Cut Stone and 30 Thorium Bars; right-click to pick one up and get it all back). "Go to camp" becomes a short list: the camp, the face, and your stops, 2 seconds a ride, as now. The bot measured faster travel at about 11% off a long stretch; because the stops open after the Shadowforge Pick, the 1.9.0 pace is untouched.

---

## 4. Keeping players engaged

### 4.1 The Claim Journal (account-wide)

- **Curios are buried in the rock.** About one per chunk, fixed per cell from the seed, so they can't be rerolled or farmed. In your light a curio's cell sparkles and the readout says "Something is buried in this rock". You dig the block as usual; the curio flies into the Journal button the way goods fly into the Bag. There is no opening step, no timer and no mini-game.
- **About one every 3 to 5 minutes.** An estimate (you dig into about 21 chunks an hour); the bot will measure it.
- **Sets of 4.** Each layer and each Deep theme has three sets: **Fossils, Relics and Lore** (12 curios). Each set is 2 common, 1 uncommon and 1 rare curio (found 75%, 20% and 5% of the time), so a set takes about 4 to 5 hours of digging in its layer. 14 places x 12 is **168 curios**.
- **A full set gives a look, never TapCoins.** The first set of a layer puts a shelf in your camp's **Curio Cabinet** with the four pieces on it, the second gives a decor piece, the third a pick finish.
- **Duplicates** go to the Bag as Old Curios, which the Mason's Bench makes into display cases (decor).
- **The Journal never ends either.** When a theme comes back (Deep 6 is Obsidian Deeps II), its curios come again in a new finish (Gilded, then Frosted, then Ember), each a new page.
- **Wonders.** Every Deep and every named layer hides one big multi-cell fossil or relic (a wyrm skull 5 cells wide, a Titan hand, a sunken bell). Dig its last cell and it goes into the Journal and stands in your camp as decor. Out to the sides, each layer has a landmark every 512 columns (the Deadmines: another wreck, a goblin workshop, a smugglers' cove), each with a chest and a Lore page.
- **Silhouettes and hints.** Pieces you haven't found show as shadows with a hint: "Found near still water in the Deadmines."
- **Who found it.** Each entry keeps the cat that found it and where ("found by Whiskers the Mage, row 470, Crystal Hollows"). The **Claim Log** on the Journal's last page writes plain lines from your own finds: "Day 47. Whiskers broke into the Magma Halls."
- **Built on what exists:** the Compendium's grid and its "Collected X / Y" line.

### 4.2 What pulls you along, by time scale

| Time scale | What happens |
|---|---|
| Minute | Every block drops something and it flies into the Bag. A curio every 3 to 5 minutes. A count ticking down on a hard block. |
| Session (40 min) | 2 to 4 Mastery ranks, depth markers when you go down, about one Whetstone rank, Journal pieces, a step on NEXT. |
| Week | The Claim Foreman weekly (the existing 50,000 TapCoin pick) and the Commission building part, now with endless supply. The daily delivery quests. About one Deep pick a fortnight at 40 minutes a day. |
| Long term | A pick per Deep forever, Forge Stars and pick finishes, Journal pages and sets, Wonders, the camp growing from a tent to Deep City, your depth on the Leaderboard. |

### 4.3 Coming back after a break

Nothing piles up while you are away: no timers, no energy, nothing to lose. When the mine opens after 7 or more server days away, a **welcome back card** says where you were and what is next:

> Welcome back. Whiskers is in Deep 4, the Earthen Halls, at row 541.
> Next: the Deep 5 pick. 140 Elemental Bars to go.
> 3 Fossils left in the Crystal Hollows set.
> [Back to the face]  [Open the Pick Ladder]

"Back to the face" and your Cart Stops put you straight back to work.

### 4.4 Account or per cat

As in 1.9.0: the mine, the picks and upgrades, Mastery, Forge Stars, the Journal and the camp belong to the account. Goods land in the digging cat's own Bag, with free Send to cat. Journal entries remember which cat found them. Mining-family cats still swing 10% faster.

---

## 5. The economy: endless digging, not endless money

### 5.1 TapCoins

| Source | Amount | How often |
|---|---|---|
| First time the account reaches layers 2 to 7 (as today) | 2,000 to 18,000, 50,000 in all | once ever |
| First time it reaches the Magma Halls / the Molten Core | 20,000 / 24,000 | once ever |
| First time it reaches each Deep | 1,000 | about every 6 to 9.5 hours of play |
| Claim Foreman, Commission part, daily deliveries (as today) | as today | already in the 56,000 a week |
| Blocks, sales, Mastery, markers, stars, curios, sets | nothing | |

- **Endless part, casual player** (40 minutes, 5 days a week, about 3.3 hours): about one Deep a fortnight, so **about 500 TapCoins a week**, under 1% of the 56,000 a casual player earns now. A heavy player (2 hours a day) gets about 2,000 a week against their 71,000.
- **A guard you need anyway: first-reach TapCoins wait for the pick.** With no "Too hard" label (and today too, since the label never blocked anything), a new player can hold down with the Old Kobold Pick and sink a shaft. By my count of the hardness table that reaches the top of Blackrock Depths in about 6,400 swings, **about 45 minutes, for all 50,000 layer TapCoins on day one**, and the top of the Molten Core in about 2.5 hours for 94,000. This is arithmetic from the table, not a bot run. Fix: a layer's TapCoins pay when you reach it with a pick no more than one layer behind; if you get there early, the panel says "Reach the Magma Halls with a Shadowforge Pick or better for 20,000 TapCoins" and it pays the moment you make that pick. Digging down for a look stays free.

### 5.2 Trade Gold

- **Prices stay in seconds of the selling cat's income** (as 1.9.0). Each Deep's goods sell for the same seconds as Blackrock Depths' (stone 0.25 s, ore 0.8 s, bars 1.25x what went in). Blocks a minute at home are the same in every Deep, so digging and selling stays at **about 0.20 to 0.30 x income** while you play, at any depth.
- **The leak this fixes.** Measured with the bot (Shadowforge Pick, full Whetstone, Lamp and Haft, 10 minutes each): old layers break in one swing, so the bot digs 110 to 116 blocks a minute there, and the goods sell for **0.98 to 1.16 x income** (Copper Seams, Deadmines, Silver Stream; Blackrock Depths 0.52). That is about three times the design's "a third", and an endless world would make it last forever.
- **The fix: a good's price follows its swings.** A good sells for its seconds times (the time a block of its layer takes now / the time it took with that layer's own pick), at most 1. With one swing where the layer's own pick took 4 to 5, that is about a third, so the old layers sell for about 0.35 x income (worked out, the bot has to confirm). The sale card says why: "Your pick breaks this layer in 1 swing, so it sells for a third."
- **Still open from 1.9.0:** mine sales count toward Renown through `EarnGold`. At about 0.3 x income while digging this stays small, endless or not.

### 5.3 Other supplies

- Rare profession finds stay inside the 1.9.0 box (1 node per about 6 chunks in layers 4 to 7, once each), so `RARE_FIND_CHANCE` and the Workshop are untouched.
- The Smelter still makes no Arcanite.
- Satchel supplies from mine goods still don't sell.

---

## 6. A player's-eye walkthrough

**The first hour.** As today: the grass breaks, Dirt flies into the Bag, the copper streak, the kobold burrow and its candles. At about 5 minutes the cat's lamp catches a sparkle: "Something is buried in this dirt." It is a Kobold Candle Stub, the first Journal piece ("Topsoil Relics, 1 of 4"). At about 7 minutes: "Elwynn Topsoil Mastery 1." The Clay Furnace comes at about 13 minutes and the Miner's Pick at about 30. A curious player who holds down with the Old Kobold Pick reaches the Deadmines and reads "Stone, 7 swings" and then Silver Stream, "Granite, 13 swings", slow but never told no. (Silver Stream's TapCoins wait for the Miner's Pick, section 5.1.) By the end of the hour: 3 or 4 Mastery ranks, about a dozen curios, the Topsoil set one rare piece short.

**A week in** (about 4 to 5 hours). The Copper Seams, the Deadmines and Silver Stream are reached (12,000 TapCoins). The Tunneler's Pick is a session away, its Whetstone ranks coming one by one. The first full set has put a shelf in the Curio Cabinet. The camp is a Hamlet. The weekly picker offers Claim Foreman.

**After the Shadowforge Pick** (about 31 hours, day 47). Blackrock Depths has no floor any more. Row 306 reads "The Magma Halls. Deepest yet." and pays 20,000 TapCoins. The NEXT card asks for the Deep Anvil. Once it stands, the Pick Ladder lists six old picks to reforge: a quick run back up through layers that break in one swing, a star every 10 to 30 minutes. Cart Stops open, so the trip is a 2-second ride. The Magmaforged Pick comes about 12 hours later (day 64).

**A month after that** (about 20 more hours, around day 77). The Core Splitter is close. The cat has visited the sleeping Firelord's Seal and found its Wonder. Stars are at about 20 (+20% power, full), the first pick finish is on the pick. The camp is a Boomtown with a lift tower. Next comes Deep 1, the Obsidian Deeps, and from there a new pick about every 10 play days.

**Coming back after a month away.** The welcome back card says where the cat is, what the next pick needs and which set is nearly done. Nothing was lost and nothing timed out. "Back to the face" and the cat is swinging again.

---

## 7. What changes in what already exists

| File or system | Change |
|---|---|
| `MineData.lua` | `MN.TooHard` and `MN.N.TOO_HARD` go. `MN.Layer(i)` gives any layer (fixed for 1 to 9, built for Deeps). Picks, goods and `LAYER_COINS` for layers 8, 9 and the Deep rule |
| `MineGen.lua` | per-column `MN.Tops`, `layerAt` by row, `GenChunk` for any chunk, generator 2, the curio and Wonder overlay, chunk LRU |
| `MineSave.lua` | the new keys, the clamps gone, the new chunk string, `sv.wear`, `sv.journal`, `sv.mastery`, `sv.stars`, `sv.stops`; repair for each |
| `Mine.lua` | relative path keys, damage memory, `Describe` without "too hard", layer TapCoins wait for the pick, rides between stops |
| `UI_Mine.lua` | `seenKey`, camera clamps, the readout's counts and times, the ring, curio sparkle and flight, the welcome back card |
| `UI_MinePanel.lua` | the hit lines (lines 728-745), the explored-box Map with a depth ruler |
| `MineCamp.lua`, `UI_MineCamp.lua` | the Deep Anvil, the Assay Office, Cart Stops, the Curio Cabinet, camp stages, the Pick Ladder tab; Deep picks made from data |
| `MineTrade.lua`, `UI_MineBag.lua` | the price follows the swings; folding Deep headings; Sell leftovers clears finished Deeps; the crate and Commission part ask for Deep goods |
| `Compendium.lua` | its grid and count line reused for the Journal |
| `Leaderboard.lua` | the depth field already holds any row; Forge Stars can be added as a later field |
| `tools/mine_sim.py` | its own "skip over 2.5x" rule, Deeps, stars, Mastery, stops |
| Tests | `test_mine_world.py` (swing table for the TooHard bands, the re-frozen digest), the save guard on a 1,000-hour save, the year check becomes a distance check, the "two uses outside the mine" check counts a Deep's goods while it is your deepest |
| Art (`tools/make_mine_art.py`) | `tiles_8`, `tiles_9`, `wall_8` to `wall_10`, `ragnaros.tga` and `crystal.tga` from `pre-removal-180`; recoloured tiles for the five themes; about 170 small curio icons; the Deep Anvil, Assay Office, stop and cabinet; camp stage pieces |

---

## 8. What it costs to build, and in what order

| # | Part | Size (rough) | Reuses |
|---|---|---|---|
| 0 | (only if the mine waits) a switch that hides the mine and everything tied to it in 1.9.0: the sign, `/tcf mine`, the Bag tab, pick-badge recipes and mineral dyes, Claim Foreman, the Commission part, deliveries, work orders, the two boards | about 200 lines and a test | existing gates (`QUEST_COUNTER_OPEN`, camp checks) |
| 1 | No "Too hard": remove it (Mine.lua:129, UI_Mine.lua:615, UI_MinePanel.lua:728-745, mine_sim.py, the test bands), damage memory, counts and times, the ring | about 150 lines and tests | the crack art |
| 2 | Endless keys, relative path key, `seenKey`, the clamps gone, the new chunk string | about 250 lines and save tests | the chunk writer |
| 3 | Sale price follows the swings; layer TapCoins wait for the pick | about 100 lines and a balance test | `MN.SellSecs`, `Reach` |
| 4 | Generator 2 (per-column borders, `layerAt` by row, any chunk, LRU) and the seam; the Magma Halls and the Molten Core with their 2 picks, goods and the Firelord's Seal | about 900 lines and art | old Deepdelve art, the recipe code |
| 5 | The Deeps: layer function, per-Deep goods and Bag headings, Deep picks, Sell leftovers for old Deeps, the explored-box Map | about 800 lines and recoloured art | the Bag, `MN.PROJECTS` |
| 6 | The Pick Ladder: Mastery, markers, Forge Stars and the Deep Anvil, the Assay Office, the tab, the Deep TapCoins | about 600 lines | the camp card |
| 7 | The Journal: curios, sets, Wonders, sideways landmarks, the Curio Cabinet, the Claim Log | about 1,000 lines and about 170 icons | the Compendium grid, the drop flight, landmark stamps |
| 8 | Cart Stops | about 300 lines | placing and picking up, Go to camp |
| 9 | The welcome back card | about 100 lines | the first-time card |
| 10 | Camp stages art | little code, a lot of art | the camp picture |

About 4,400 lines of code in all, plus the art. Re-run `mine_sim.py` after steps 4, 5, 6 and 7 to check the model's hours and the curio rate.

**Suggested order:** 1, 2, 3 first (small, and they settle the save and the money), then 4, 5, 6 (the endless mine and the ladder), then 7 and 9 (the Journal and the welcome back), then 8 and 10.

---

## 9. Ship now or later

The rest of 1.9.0 is ready: the economy pass, the Casino fixes, the hover tips, the Onyxia set and Zul'Gurub. The mine is the part you are still reshaping.

| Option | What ships when | For | Against |
|---|---|---|---|
| **A. 1.9.0 without the mine; the endless mine is the next update** (recommended) | 1.9.0 now with step 0. Next update: steps 1 to 7 and 9; 8 and 10 after | The mine launches once, as the thing you want. No seam work, no migration, the digest can be re-frozen. 1.9.0 is not held up | Players wait for the mine. Step 0 is about 200 lines, and the weekly picker has 4 choices until then |
| B. The 1.9.0 mine now, endless later | 1.9.0 with steps 1 to 3. Next update: 4 to 9 | Players dig sooner, and real players show how careful they are (the 0.85 "typical player" is a guess) | It ships finite, without the Journal or the ladder. A keen player (2 hours a day) hits the bottom in about 2 weeks, a casual one in about 7. The seam must be built cell by cell |
| C. Hold all of 1.9.0 until the mine is endless | everything later | one big release | holds finished work hostage to the biggest job |

I recommend **A**. If you would rather players get the mine sooner, B works, but then steps 1 to 3 (and the new keys) must be in 1.9.0, and the next update has to land within about 7 weeks.

---

## 10. Your calls

Each has my recommendation first.

1. **What "stretch out like infinitely" meant.**
   - (a) Make it endless, down and sideways. **Recommended, and what this proposal is.**
   - (b) Endless down only; the width stays 1,024 columns.
   - (c) Keep it bounded: add the Magma Halls and the Molten Core and a floor under them.
2. **When the mine ships.** (a) Next update, 1.9.0 ships without it (**recommended**). (b) The 1.9.0 mine now, endless later. (c) Hold 1.9.0. See section 9.
3. **How long a Deep pick takes.**
   - (a) About 6 hours at first, growing slowly to 9.5 by Deep 20, then steady. **Recommended:** later picks take longer, as you asked, but never so long that nothing finishes.
   - (b) A steady 6.5 to 7 hours forever.
   - (c) Keep growing 3% a Deep without a cap (about 12.5 hours by Deep 30, 17 by Deep 40).
4. **What Forge Stars do.**
   - (a) +1% power each up to +20%, then pick finishes. **Recommended.**
   - (b) Looks only, no power.
   - (c) Power without a cap. Not recommended: the rock would have to keep chasing them.
5. **The old-layer sale leak.**
   - (a) The price follows the swings, so old layers sell for about a third. **Recommended.**
   - (b) A flat rule: goods from layers above your pick's home sell for a third.
   - (c) Leave it: old layers then sell for about a whole income per active minute, forever.
6. **The weekly asks the M5 review cut for the finite world** (Kiln Day halved, 10 Flint and 10 Rock Salt orders, 25 salt in the Salted Armor Kit, the crate's bars and gems).
   - (a) Keep them as they are now. **Recommended:** they read well and nobody asked for more.
   - (b) Put the earlier amounts back, now that nothing runs out.
7. **Camp stages art.** (a) After the rest (**recommended**). (b) Skip it.

---

## Notes on the numbers

- The mockup: `/tmp/claude-0/-home-user-tapcatforever/698bae0f-78dc-58a7-8d06-da2ec75e148f/scratchpad/minev2/mine_v2_mockup.png` (drawn with PIL from the real mine tiles by `scratchpad/minev2/mockup.py`). Left: the depth ruler with no bottom. Middle: Deep 2 with an ordinary 7-swing block, a curio sparkle, and an inset of a 96-swing block far ahead with its ring and count. Right: the Pick Ladder tab.
- Measured (bot, `tools/mine_sim.py`, mine.md): the 1.9.0 pace (Shadowforge Pick 31.4 h typical, 27.4 h careful), the longest wait today (2.9 to 3.7 h), about 1,140 blocks and 21 chunks an hour, 2 KB of save per active hour, selling at 0.20 x income typical. Re-measured for this proposal: the old-layer sale leak (0.98, 1.10, 1.16 and 0.52 x income in layers 2, 3, 4 and 7, careful bot, seed 1).
- Modelled (fitted to the bot, not played): every pace number after the Shadowforge Pick, the finish gaps, how deep a year gets you. The model: `scratchpad/minev2/pace6.py` (from the ladder design's `ladder5.py`, with Mastery at 0.75% a rank and stars capped at +20%).
- Worked out by hand: the swing tables, the shaft-dive TapCoin count, the fixed sale price in old layers, the curio rate.

# The Fargodeep Claim (1.9.0)

The mining design for you to approve. It is built on Design A, "The Fargodeep Claim", which the judges picked. It takes the best ideas from Design B and cuts A down to a size that fits one release. The mockup of the mine screen is `mockup.png`, in the same folder as this file.

## What it is

- **One big mine that stays dug.** Every cat on the account digs the same mine. It runs from the Elwynn grass down to Blackrock Depths. Every tunnel you dig is still there next week, and it never resets, not even when a cat sells its business.
- **You click a block to swing at it, and hold to keep digging.** There is no timer, no energy, no oil, no stamina and no banking. There are no geodes and no mini-games. You can close the window at any time, and your cat is standing in the same spot when you come back.
- **Every block drops something:** dirt, sand, clay, gravel, stone, coal, salt, ore or gems. Each drop flies as its icon into the Bag, and it lands in the Bag of the cat that is digging.
- **What you dig is useful outside the mine.** You can smelt, fire and cut it at a camp by the mine mouth, use it in new recipes for every profession, sell it, hand it in for quests and Commissions, and build the camp itself with it.
- **Deeper rock is harder.** The only thing that slows you down is how many hits a block takes. Better picks are made from the bars and stone you dug.

## 1. The world

- **One mine per account** (`TapCatForeverDB.mine`). It has a seed and a frozen generator, built in 16 x 16 chunks. Only the cells you have dug are saved: about 25 KB for normal play and under 100 KB with the whole mine dug.
- **Size in 1.9.0:** rows 0 to 305 (7 layers) and columns -512 to 511. Row 0 is the grass line, and the camp sits on the surface above it. Row 306 is bedrock for now. **In 1.9.1** two more layers open below it (the Magma Halls and the Molten Core). They are generated as a new chunk version, so no tunnel that already exists ever moves.
- **The layers** reuse the biomes, tiles (`tiles_1`-`tiles_7`) and back walls (`wall_1`-`wall_7`) of the old Deepdelve:

| # | Layer | Rows | Rock | Ore (veins) | Gems |
|---|---|---|---|---|---|
| 1 | Elwynn Topsoil | 0-15 | dirt, roots, clay, gravel | copper | Malachite |
| 2 | Fargodeep Copper Seams | 16-55 | sandstone, clay, gravel | copper, tin, coal seams | Malachite, Tigerseye |
| 3 | The Flooded Deadmines | 56-105 | stone | tin, silver, copper, coal, rock salt seams | Shadowgem, Moss Agate, Lesser Moonstone |
| 4 | Silver Stream Mine | 106-155 | granite | iron, gold, tin, coal | Jade, Citrine, Moonstone |
| 5 | Uldaman Excavation | 156-205 | slate | mithril, truesilver, gold, coal | Aquamarine, Citrine |
| 6 | The Cauldron | 206-255 | basalt | thorium, truesilver, arcane crystal, brimstone | Opal, Emerald, Sapphire, Diamond |
| 7 | Blackrock Depths | 256-305 | blackrock | dark iron, thorium, brimstone | Diamond, Emerald, Sapphire |

- **Making it look designed, not like random noise:** the borders between layers are wavy and blend over 3 rows. Ore comes in veins of 3 to 12 cells, and a vein's middle gives double ore more often. Each chunk has 0 to 2 small caves, and half are rimmed with ore. Every account has the same **landmark in each layer** (the kobold burrow at row 6, a sunken Defias hull, a dwarven gallery, a Titan wall, slag pits, the Grim Guzzler cellar), each with a chest of that layer's goods and a decor blueprint. A guaranteed copper streak lies 3 to 5 rows under the mouth.
- **Scenery** you can't dig: still water (your cat wades through it), still lava (your cat walks around it) and bedrock. None of it moves or hurts.

## 2. Digging

| Input | What happens |
|---|---|
| Left-click a block next to the cat (left, right, above or below) | One swing |
| **Hold** on it | Keeps swinging. When the block breaks, the cat steps in and keeps going the same way: hold down to sink a shaft, hold sideways to drive a tunnel. Holding upward hangs a ladder in every cell. One press digs at most 12 blocks in a row, so a weighted mouse can't dig for you while you are away |
| Left-click a block further away | The cat walks there along your tunnels and starts digging |
| Left-click an open cell | The cat walks there |
| Right-click an open cell within 2 cells | Places the selected item: a ladder (free, unlimited), a lamp, or **Fill with Dirt** (uses 1 Dirt and undoes a careless dig) |
| Right-click something you placed | Picks it up again and gives back everything it cost |
| **Go to camp** / **Back to the face** | Free. The cat travels along your own tunnels, sped up to at most 2 seconds |
| Mouse wheel | Looks around. The view drifts back to the cat once it moves |

- **The feel:** three crack stages, chips in the rock's colour, an arcing pick swing, the cat's face reacting to ore and gems, and a small screen bump when ore breaks.
- **The cat can't get hurt.** Falls are free and do no harm, and there are no creatures and no hazards.
- **Light:** the helmet lamp lights 3 cells around the cat. Lamps you place stay lit forever and show the ore near them. Tunnels you have seen stay drawn on screen and on the **Map** (the whole mine scaled to fit, which players will want to screenshot).

## 3. Drops: every block gives something

Hits are for the pick made for that layer (section 5). Rock gets 25% harder from the top of a layer to its bottom (the Topsoil stays flat). Ore takes 20% more hits than the rock around it. Extras are fixed per cell from the seed, so reloading never rerolls a block.

| Block | Where | Hits | Drops |
|---|---|---|---|
| Grass, Dirt | row 0, Topsoil | 1 | 1 Dirt; 8-15% Earthworm |
| Roots | Topsoil | 1 | 1 Dirt + 1 Root Fibre |
| Clay | Topsoil, Copper Seams | 2 | 1 Clay |
| Gravel | Topsoil, Copper Seams | 2 | 1 Gravel; 15% Flint |
| Sandstone | Copper Seams | 3-4 | 1 Sand; 35% Rough Stone |
| Stone | Deadmines | 4-5 | 1 Coarse Stone |
| Granite | Silver Stream | 4-5 | 1 Heavy Stone |
| Slate | Uldaman | 4-5 | 1 Solid Stone |
| Basalt | Cauldron | 4-5 | 1 Dense Stone |
| Blackrock | Blackrock Depths | 4-5 | 1 Blackrock Chunk |
| Coal / Rock Salt / Brimstone seam | layers 2-7 / Deadmines / Cauldron, BRD | as its rock | 1-2 Coal / Rock Salt / Brimstone |
| Ore (copper ... dark iron) | its layers | 5-6 | 1 ore (30% chance of 2, 50% in the middle of a vein) + 25% the layer's stone |
| Gem pocket | every layer | as its rock | 1 gem of that layer |
| Rare node (Black Diamond, Star Ruby, Blood of the Mountain) | layers 4-7, about 1 per 6 chunks | as its rock | 1 rare find for the digging cat's profession family (the old `PGRareGive`). The nodes are a fixed part of the world, so they never come back, and no daily cap is needed |
| Landmark chest | one per layer | 1 | a handful of that layer's goods + a decor blueprint |

- **Stone names are real Classic names:** Rough, Coarse, Heavy, Solid and Dense Stone. Blackrock Chunk is new and follows the same pattern.
- **How much you get:** at your own layer with the right pick, about 25 to 30 blocks a minute. That is 25 to 30 stone, plus 2 to 4 ore a minute when you follow a vein, and a gem every few minutes.

## 4. The Bag: watching drops fly in

- **Where the goods go:** drops land in the **digging cat's own Bag** (`s.mats`) as new materials with `prof = "mine"`. The Bag gets a **Mine** section grouped as Earth, Stone, Ore, Bars and goods, and Gems. Because the goods are ordinary `s.mats` entries, the existing crafting, Bag and sale code already works with them.
- **The flight:** the material's icon pops out of the broken block with the chips and arcs for 0.45 s into the **Bag button** in the haul bar under the mine. The button bumps, and the haul bar shows the last 6 kinds you picked up, counting up ("+1 Heavy Stone"). Gems leave a gold trail. A "Simple drops" setting turns the arcs off.
- **The first time a material drops,** a 2-second card says what it is for, for example "New: Coal. Used for: Steel Bars, Bricks, Glass, candles. Sells for Trade Gold." Every Mine row in the Bag lists its "Used for" lines (`Bag.lua` already does this for other materials).
- **A pick badge** marks every recipe in any profession that uses mine goods.
- **Send to cat:** a button on Mine rows moves mine goods (only those) to another of your cats for free. Your Warrior can then smelt what your Mage dug.
- **Camp builds and picks belong to the whole account.** Any cat hands in toward them from its own Bag, in parts, the way Weekly Commissions work now.

## 5. Upgrades

**Picks.** They are not called "Pickaxe", because `Professions.lua` already has Copper to Titanium Pickaxe hand tools. They are made at the camp Smelter, and only from mine goods.

| Pick | Power | Made for | Cost |
|---|---|---|---|
| Old Kobold Pick | 1 | Topsoil, Copper Seams | you start with it |
| Miner's Pick | 1.8 | Deadmines | 40 Bronze Bars, 30 Rough Stone |
| Tunneler's Pick | 3.2 | Silver Stream | 120 Iron Bars, 20 Steel Bars, 80 Coarse Stone |
| Dwarven Pick | 6 | Uldaman | 240 Mithril Bars, 40 Steel Bars, 10 Gold Bars, 120 Heavy Stone |
| Titan-Forged Pick | 11 | Cauldron | 320 Thorium Bars, 20 Truesilver Bars, 160 Solid Stone |
| Shadowforge Pick | 20 | Blackrock Depths | 12 Arcane Crystals, 200 Thorium Bars, 200 Dense Stone |
| (1.9.1) Magmaforged Pick, Core Splitter | 36, 65 | Magma Halls, Molten Core | dark iron and elementium bars |

**The other upgrade lines** (on the camp's Upgrades card, paid in mine goods):

| Upgrade | Ranks | Effect | Cost per rank |
|---|---|---|---|
| Whetstone | 5 per pick (back to 0 on a new pick) | +5% pick power each | 40/80/120/160/200 of that pick's home stone (this is what keeps stone useful) |
| Helmet Lamp | 3 | Light radius 3, then 4, 5 and 6 | Glass and Coal, plus a Moonstone, Citrine or Diamond |
| Strong Haft | 3 | Swing time from 0.40 s down to 0.32 s | bars of rising tiers |

Mining-family cats (Warrior, Paladin) swing 10% faster in the mine. That ties the mine to the profession without adding any power outside it.

## 6. What slows you down

Only hardness. Hits per block = `ceil(H / power)`, and one swing takes 0.40 s.

| Layer | Hardness (top to bottom) | Old Kobold | Miner's | Tunneler's | Dwarven | Titan-Forged | Shadowforge |
|---|---|---|---|---|---|---|---|
| Copper Seams | 3-3.75 | **3-4** | 2-3 | 1-2 | 1 | 1 | 1 |
| Deadmines | 6-7.5 | 6-8 | **4-5** | 2-3 | 1-2 | 1 | 1 |
| Silver Stream | 11-14 | 11-14 | 7-8 | **4-5** | 2-3 | 1-2 | 1 |
| Uldaman | 20-25 | 20-25 | 12-14 | 7-8 | **4-5** | 2-3 | 1-2 |
| Cauldron | 36-45 | - | 20-25 | 12-15 | 6-8 | **4-5** | 2-3 |
| Blackrock Depths | 65-81 | - | - | 21-26 | 11-14 | 6-8 | **4-5** |

- **What the hits mean:** in your pick's home layer a block takes 4-5 hits (3-4 with a full Whetstone). One layer too deep takes 7-8, which is slow but fine for the ore you need. Two layers too deep takes 12 or more, and the panel says "Too hard for your pick". No rock is ever completely blocked. Old layers take one hit, so you fly through them.
- **No other brakes:** there is no energy, no timer, no daily dig cap and no idle or offline digging.
- **Pace** (a rough model, `scratchpad/claim/pace2.py`, with an allowance for walking and building): the Shadowforge Pick takes about **20 to 25 active hours, or 5 to 6 weeks at about 40 minutes a day**. A new layer comes about once a week, and the Miner's Pick in the first session. A bot simulation (`tools/mine_sim.py`) has to confirm these figures before release.

## 7. Uses outside the mine

### 7.1 The camp: refining (any cat, one click, "Make all", no skill and no cooldown)

| Station | Makes |
|---|---|
| Smelter | Copper, Tin, Bronze (Copper + Tin makes 2), Silver, Iron, Steel (Iron Bar + Coal), Gold, Mithril, Truesilver and Thorium Bars. **No Arcanite**, so the Blacksmithing daily material stays as scarce as it is now |
| Kiln | Brick (2 Clay + 1 Coal makes 4), Glass (3 Sand + 1 Coal makes 2), Kobold Candle (Clay + Coal makes 2) |
| Mason's Bench | Cut Stone (3 Rough, 2 Coarse or 1 of any deeper stone), Mortar (Sand + Gravel + Clay), Potting Soil (6 Dirt + 2 Clay + 2 Root Fibre), Iron Lantern (Iron Bar + Glass + Coal) |

### 7.2 New recipes in the existing professions

Each one is skill-gated, has the pick badge, and appears in that profession's Crafting list.

| Profession | Recipe | Takes | Does |
|---|---|---|---|
| Blacksmithing | Heavy Sharpening Stone (mine version) | 150 Heavy Stone, 20 Iron Bars | The same Satchel supply (`Satchel.lua`), about 15 minutes of digging |
| Blacksmithing | Solid Sharpening Stone (mine version) | 200 Solid Stone, 20 Mithril Bars | The same, tier 2 |
| Blacksmithing | Miner's Lamp Helm (cosmetic) | 20 Steel Bars, 4 Glass, 1 Citrine | A head cosmetic with a small glowing lamp |
| Leatherworking | Salted Armor Kit | the Heavy Armor Kit recipe, with 100 Rock Salt in place of a third of the leather | The same supply |
| Tailoring | Moonstone Spellthread | Silken Spellthread, with 2 Lesser Moonstone in place of 100 silk | The same supply |
| Tailoring | Gem-Studded Hat (cosmetic) | Silk, 6 gems | A head cosmetic |
| Alchemy | Crystal Vials | 2 Glass | The next 10 brews each make 1 extra potion |
| Alchemy | Transmute: Iron to Gold (real Classic) | 1 Iron Bar + a herb | A Gold Bar |
| Herbalism | Potting Soil (on a plot) | 1 Potting Soil | That plot's next 5 harvests each give 1 extra herb |
| Dye Vats (`Dyes.lua`) | Mineral pigments: Ochre, Coal Black, Malachite Green, Sapphire Blue, Gold Leaf | Clay, Coal, gems, a Gold Bar | 5 new dyes |
| Fishing | Earthworm bait; Shiny Bauble (Tin Bar + Malachite, real Classic) | | A small chance of better fish for a number of casts |
| Cooking | Rock Salt | | Counts as Mild Spices 1:1, plus two salted dishes |

### 7.3 Selling (in the Bag's Mine section)

Prices are in **seconds of the selling cat's own income** (`TCF:GatherIncome`, before Renown), paid through one `EarnGold`, so Renown counts once. A fixed price would be worth nothing late in the game and far too much early on. A cat with no income yet gets a small floor price.

| Goods | Seconds each |
|---|---|
| Dirt, Sand, Gravel, Clay | 0.1 |
| Root Fibre, Flint, Rough Stone | 0.2 |
| Coarse / Heavy / Solid / Dense Stone / Blackrock Chunk | 0.3 / 0.5 / 0.8 / 1.3 / 2 |
| Coal, Rock Salt / Brimstone | 0.5 / 2 |
| Copper 0.5, Tin 1, Silver and Iron 2, Gold and Mithril 4, Truesilver and Thorium 7, Dark Iron 12, Arcane Crystal 60 | as listed |
| Gems | 3 (Malachite) up to 100 (Diamond) |
| Bars, Bricks, Glass, Cut Stone | 1.25 x what went into them |

- **How much selling earns:** digging and selling everything earns about **a third of your normal income per active minute**. It is a bonus for playing, not a job, so there is no daily window or cap.
- **"Sell leftovers"** sells everything that nothing in the game currently asks for. "Keep N" per row sells everything except the amount you choose.

### 7.4 Quests, Commissions and work orders

| Where | New ask | Pays |
|---|---|---|
| Daily Trade Quests (`TradeQuests.lua`), a new **delivery** kind: progress shows what you hold, and claiming takes the goods | Stonemason's Order (N Cut Stone), Kiln Day (N Bricks or Glass), Smelter's Shift (N bars of a tier you have reached), Deep Haul (N of your deepest layer's stone) | The 1.9.0 daily amount. Offered only once the account has the station or tier (`TCF:QuestCounterOpen`) |
| Weekly quest pool | **Claim Foreman**: a crate of bricks, bars and gems at your tier | The 1.9.0 weekly amount (50k) |
| Weekly Commissions (`Commissions.lua`) | An optional **Building materials** part (Cut Stone, Bricks, Glass and bars of the Commission's tier) | +1 Seal and 25% more TapCoins, the same shape as the provisions crate |
| Guild work orders (`ProfDepth.lua`) | Thorium Brotherhood: bars and grinding stones. Hide and Hunt Lodge: Rock Salt. Silken Thread: Glass beads and gems | As orders pay now |

### 7.5 The camp: what you build and can see

The camp sits at the mine mouth, under the old `sky.tga`. A small picture of it also shows on the Professions page.

| Building | Levels | Cost |
|---|---|---|
| Home | Tent (free), Timber Cabin, Stone Lodge: 4, 10 and 16 decor slots. The cat naps by the fire when it is idle at camp | 120 Rough Stone + 40 Bricks / 300 Bricks + 150 Cut Stone + 40 Glass + 30 Iron Bars |
| Smelter | Clay Furnace (copper, tin, bronze), Brick Furnace (up to truesilver), Dwarven Forge (thorium) | 30 Rough Stone + 20 Clay / 120 Bricks + 60 Coarse Stone + 10 Bronze Bars / 250 Bricks + 120 Solid Stone + 40 Mithril Bars |
| Kiln | Bricks, Glass and candles; level 2 makes Glazed Tile decor | 40 Clay + 20 Rough Stone / 80 Bricks + 40 Coarse Stone |
| Mason's Bench | Cut Stone, Mortar, Soil and lanterns; level 2 makes statues | 20 Rough Stone + 4 Copper Bars / 120 Cut Stone + 20 Steel Bars |
| Decor (10 at launch, for looks only) | Lamp post, brick and flagstone paths, ore-cart planter, anvil, Kobold statue, Titan pillar, flower bed (Potting Soil + herbs), fish pond (Clay, Glass, fish), and the **Miner's Statue** (Gold Bars + a Diamond), which copies your cat's look | |

- **The next build is always on screen.** The mine's side panel always shows the next camp build or pick with its material bars ("NEXT: Brick Furnace, Bricks 72/120"), so every session has a goal you can see.
- **The camp gives no power.** It unlocks stations and that is all. (1.9.1 changed this: as the camp grows into a town, every cat's professions earn up to 5% more Trade Gold, the town bonus; notes/1.9.1/mine_redesign.md, M6.)

## 8. How it fits the economy

| Currency | What the mine pays | Guardrail |
|---|---|---|
| Trade Gold | Sales, in seconds of the selling cat's income | Scales with the cat. Renown counts once. About 0.3x income per active minute |
| TapCoins | **Fixed sources only:** the first time the account reaches each layer from 2 to 7 (2k, 4k, 6k, 8k, 12k and 18k, so 50k once ever, about one weekly quest), the new daily and weekly quests, and the Commission building part | No coins per block, per sale or per ore, so the most a week can pay is known. The numbers move with the 1.9.0 economy pass |
| Renown | Nothing. Selling the business never touches the mine | Renown doesn't multiply drops, so prestiging never speeds up the mine, and the mine never speeds up prestige |
| Renown points | None | Keeps "TapCoins never buy Renown perks" true |
| Rare finds | About 1 node per 6 chunks in layers 4-7, each only once in the world | The world is finite, so there is no daily cap to show |
| Adventure power | Only through the existing Satchel supplies (a new recipe for the same effect) | Priced at a similar real effort. No new buffs |
| Mining-family economy | Mine goods are their own items, so a Mining cat's idle vein ore never pays for picks or camp builds | `tools/trade_sim.py` is unchanged |

## 9. The first five minutes

1. A "Fargodeep Claim" sign appears on the Professions header (and `/tcf mine` opens the mine). Every cat can use it from the start.
2. Your cat stands at the mine mouth in a candle helmet, next to a tent. The hint says "Click the grass under your cat."
3. The grass breaks in one hit, Dirt arcs into the Bag ("+1 Dirt"), and the first-material card says what Dirt is for. The hint changes to "Hold to keep digging."
4. About 4 rows down is the copper streak: "Copper Ore comes in veins. Follow it." The hint for climbing back up: "Hold on the block above you. Ladders are free."
5. Row 6 is the kobold burrow: a lit cave holding a chest of 10 Kobold Candles. The hint: "Right-click to place a candle. Lamps stay lit and show ore."
6. The panel's NEXT card reads **Clay Furnace: Rough Stone 0/30, Clay 0/20**. The furnace takes about 15 minutes, and the Miner's Pick follows in the first session. After that the card points outside the mine: "Your mine goods are in the Bag. Look for the pick badge on recipes."

## 10. Scope

**1.9.0 ships:** 7 layers and 7 landmarks; saving, controls, ladders, lamps, Fill with Dirt and the Map; the full drop table, the Bag's Mine section, Send to cat and the flying drops; 6 picks and 3 upgrade lines; 4 camp buildings, 10 decor pieces and the 3 refining stations; about 15 profession recipes, selling, 4 daily delivery quests and 1 weekly, the Commission building part and the work-order pools; two Leaderboard fields (deepest row, blocks dug) and one achievement per layer.

**If 1.9.0 runs late, cut in this order:** the Map, the Strong Haft, the Miner's Statue, the cosmetic recipes, then the Kiln's level 2.

**1.9.1 and later:** the Magma Halls and the Molten Core with two more picks; the Firelord's Seal (the old `ragnaros.tga` asleep under the mine, a place to visit, not a fight); curios and fossils with a cabinet; a lift and rails; placing brick and stone walls; the camp as an optional backdrop behind the cat on the main screen; more decor.

**Build notes:** new `MineData`, `MineGen`, `MineSave`, `Mine`, `MineCamp`, `UI_Mine` and `UI_MineCamp` files, reusing the old hash, chunk and pooled-renderer code. Tests cover: chunks built in any order come out the same, every block has a drop, the hit bands hold, every material has at least two uses outside the mine, TapCoins come only from the listed sources, and a save with the whole mine dug stays under 100 KB.

## 11. Questions for you (my recommendation first)

1. **Where do drops go?** I recommend **the digging cat's own Bag**, with Send to cat for moving goods, because it matches "you see it go into the inventory" and the existing Bag, crafting and sale code works unchanged. The other choice is one shared pile for all your cats, which is easier for players with alts but needs new code everywhere a recipe reads materials.
2. **Should a Mining cat's idle vein ore count in the mine?** I recommend **no: mine ore is its own item.** A Mining cat's veins pile up ore while it idles, often thousands of each kind, so if that ore counted, a Warrior or Paladin would get the first picks for nothing. The catch is that a Warrior's Bag shows two kinds of Copper Ore, so the Bag labels the mine one "dug".
3. **Seven layers now, two in 1.9.1?** I recommend **yes.** It keeps 1.9.0 shippable, and new layers go below old ones without moving anything that has been dug.
4. **Selling: low prices with no daily limit, or higher prices with a daily window?** I recommend **low prices with no limit.** A limit is a clock again, and you said no clocks.
5. **The look.** I recommend **reusing the old tiles and walls**, which are the best part of the old Deepdelve, together with a new side panel, the haul bar and the camp. Please check the mockup and say if the rock art itself should change.

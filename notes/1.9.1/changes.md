# 1.9.1: everything in it so far

The running list of what 1.9.1 brings, written for players. The 1.9.1 CHANGELOG, What's new and patch
notes are written from this list at release (the CHANGELOG entry needs a highlight, or 1.9.1 gets no update
line in chat: notes/1.9.1/qol.md). Each part's design and numbers are in its own notes in this folder:
raid_hoard.md, ability_ranks.md, faire_sides.md, faire_levels.md, faire_night.md, weekly_titles.md, fishing.md,
qol.md, deathroll_text.md, casino_odds.md and mine_redesign.md (with mine_redesign_decisions.md) (the cat clip
work is in fix/clip-191's commits and tools/tests/test_cat_clip.py); the Faire prizes are in
notes/1.9.0/economy.md.

Merged so far in int-191: the Faire prizes (from int-190), fix/raid-hoard, feat/ability-ranks,
feat/faire-sides, feat/fishing-191, feat/qol-191, fix/clip-191, fix/deathroll-text, fix/casino-odds,
feat/faire-levels (with the Cozy Night Fair), feat/weekly-tiers (with the title picker) and feat/mine-redesign
(the Fargodeep Claim's redesign, with Gilly, the diggers and the town bonus).

## A quieter chat and a Welcome back card

- TapCatForever is much quieter in your chat now. What it used to tell you there shows as a short line under the window, or just above your cat while the window is closed, and fades after a few seconds. A chest you earn also makes the Treasure Bag glow until you look inside.
- Chat only answers the slash commands you type, plus one line when a new version is out. If you liked the old way, turn on "Notices in chat" in Settings, and type /tcf log to see the last few notices again.
- When you come back after a while, the first time you open the window a Welcome back card shows everything your cats did while you were away: Trade Gold and goods from every cat's professions, what your cat and Pip caught at the dock, what your diggers brought up in the mine, expeditions that came home, presents, your Prize Tickets and new chests, each with a button to go there. It also shows after the window has been closed for two hours or more while you play. When there is more than fits, anything waiting to be claimed stays on the card.

## Expeditions: Send again and Repeat

- On the Expeditions page, a party that is home can go again with one click (Again), and a free slot offers your last trip again (Send again).
- Repeat sends a trip out again by itself every time it comes home, even while you're logged out.

## Train your abilities

- As your cat levels up, its abilities get new ranks, like at a class trainer. Each rank hits harder, heals more or lasts longer. Learn an ability as before, then train its next rank on the Abilities page for TapCoins once your cat reaches that rank's level.
- The Abilities page shows each ability's rank (Rank 3 of 8), the numbers of that rank, its cooldown, and what comes next: "Rank 4 at level 24", "Rank 4 ready" or "Highest rank". Point at a row to see the rank you have now and the next one with its price.
- Train all (top right) learns and trains everything your TapCoins allow right now, cheapest first. It tells you what it will buy and asks first, and never spends more than it said.
- When your cat levels up, which new ranks and abilities it can train goes in /tcf log (and in chat with "Notices in chat" on), and the Abilities page shows them as ready.
- In Adventure your cat always fights with the highest rank you trained.
- Nothing changes until you train. Every ability you already learned starts at Rank 1, exactly as strong as before.
- A new class achievement: Trained to the Whiskers, for training every ability of a class to its highest rank. It gives 5 TapCoins and a Heroic Cache. The achievement for learning every ability is now called Every Trick in the Book (it was Fully Trained). Anyone who earned it keeps it.

## Fishing

- Auto fishing. Once your cat has learned Fishing it fishes by itself: a catch every minute, on any tab and while you're away (up to 24 hours, like the other professions). It is on from the start, with a big switch under the dock. Each catch pays Trade Gold right away (a share of what the fish pays by hand, so it grows with your business) and the fish goes in your Bag. When you come back, the Welcome back card says what your cat and Pip caught and found.
- Pip, the Fishing Buddy. The fishing buddy is now Pip, and he fishes on his own line beside your cat. Hiring and upgrading him costs a few minutes to a few hours of your cat's income plus some fish, and at Nat Pagle's Apprentice he catches a fish every 30 seconds. He now keeps his level when you sell your business. If you hired him before, he keeps his level.
- Fishing by hand pays far more. Click the big Cast button, then Reel in as the bobber splashes. Every catch pays seconds of your cat's income, and bites come quicker (1.5 to 4 seconds). Reel in while the gold ring shows for a Perfect: half again the pay, twice the skill and better odds of rare catches. Catches in a row build a streak, up to +30% a catch. Now and then a big one bites: click Reel in 3 times for 5 times the pay. While you fish by hand, auto fishing rests, and it turns back on when you leave the dock or after 30 seconds without a cast.
- Catches that only come by hand: Deviate Fish (anywhere), Winter Squid (Feralas and Azshara), and the very rare Old Ironjaw (Stranglethorn Vale, Feralas and Azshara) and Old Crafty (Azshara). Your first Old Ironjaw and Old Crafty are mounted on the dock post, and two of each with 400 Stonescale Eel make Nat Pagle's Extreme Angler FC-5000, a fishing pole cosmetic at Fishing 300.
- Two new dishes: Savory Deviate Delight (Cooking 85, rare catches +50% for an hour) and Grilled Squid (Cooking 240, Adventure damage +12% for an hour). All the new fish are companion treats.
- Riggle's Fishing Contest. Once a day for your account: reel in 20 Speckled Tastyfish by hand (about 1 fish in 4 is one while the contest is on, so about 6 minutes) for 60 TapCoins and 10 Prize Tickets. On Sundays it is the Stranglethorn Fishing Extravaganza: 40 fish for 150 TapCoins and 25 Prize Tickets. Your first win brings the Weather-Beaten Fishing Hat, your 5th a Tastyfish Bobber, and your 15th the title "the Angler".
- Fish in the Bag sell for a small share of what they pay by hand, and each fish's price is set when you catch it. Fish you caught before 1.9.1 sell at their old price.
- Messages in a Bottle you reel in still pay 10 Prize Tickets twice a day. After that they go to your Ticket Jar, and once the Jar is full for the day they pay nothing more (auto fishing's and Pip's still pay 20 TapCoins, like every idle reward). Mr. Pinchy bites 1 in 400 casts by hand (was 1 in 250), because casts are quicker now: an hour at the dock finds about as many as before.

## The Fargodeep Claim: a clearer, deeper mine

- Meet Gilly, the Claim Trader. She has a stall on the grass by the mine mouth. Her card has five pages: Sell, Picks and upgrades, Your diggers, Your pick and What the mine gives. A purse over her head means she would buy something you carry, and her card always shows your cat's Trade Gold.
- Go up is instant. Go up takes your cat to Gilly's stall behind a quick fade, with her card open. Back to the face, Cart Stop rides and Go to... are instant too, and your camp's buildings still work from anywhere in the mine.
- Selling is at Gilly's now. Every good shows its price and a Keep amount. Keep starts at what your next pick, your upgrades and your goal card still need, plus 20 Dirt for filling holes, so neither a good's own Sell nor Sell all leftovers sells what you are saving. The Bag's Mine tab keeps your goods and Send, and Sell at Gilly's takes your cat straight to her.
- Picks and upgrades are made with Gilly. She shows your next pick with everything it takes, down to the ore for its bars, and where each good is found. Smelt and make smelts the bars and makes the pick in one click, and the Whetstone, the Helmet Lamp and the Strong Haft are made the same way.
- Camp buildings and upgrades take Trade Gold too. Every building and level after the Clay Furnace, and each rank of the Whetstone, the Helmet Lamp and the Strong Haft, take some Trade Gold as well as their goods. The price follows your cat's income, a few minutes to a couple of hours of it, and is paid when the last goods are in. Picks and decor still take goods only, and a button says Build or Make only when you have both.
- Hire diggers at Gilly's. Once your camp has its Clay Furnace, Gilly hires out diggers for Trade Gold. They work old faces of their own in a layer you have reached, so your own tunnels stay as they are, and carry what they dig to their cart by her stall, while you play and while you are away, one cartload a day. Take the haul puts it all in your Bag. Hire up to 8, make them faster, give them a bigger cart and send them deeper. When you come back, the Welcome back card says what they brought up.
- Your camp now helps every cat. As your camp grows into a town, every cat on your account earns more Trade Gold from its professions: 1% for a Hamlet, 2% for a Claim Town, 3% for a Boomtown and 5% for a Deep City. That counts everywhere your professions earn, fishing and Pip included; selling your goods to Gilly is the one thing it leaves out. If your camp grew before the update, its bonus starts right away. The Camp board, the camp sign on the Professions page and Gilly's What the mine gives show it, with the next stage and what it needs.
- Ladders are made by your cat's profession. A Mage, Priest or Warlock hangs Rope Ladders made from Linen Cloth, a Rogue, Druid, Hunter or Shaman Rawhide Ladders from Light Leather, and a Warrior or Paladin Copper-Rung Ladders from Copper Ore. 1 makes 5. Every cat starts with 50, and if your cats dug before the update, each gets one more for every ladder already in your mine. Pick a ladder up and you get it back. When you run out, your cat makes 25 more by itself, and if it has nothing to make them from, Gilly trades 5 for 20 Dirt. Go up always takes you to the top, ladders or not.
- A goal card, always on. The side panel's top shows your goal and its steps, down to the ore: what to dig, where it is found, what to smelt and where to finish it. Click a step and Show me marks the way on the playfield, without moving your cat. All goals shows the whole road ahead.
- First steps for a new mine. Six things to try first: dig through the grass, dig some Copper Ore, open the kobold burrow's chest, place a candle, meet Gilly and build the Clay Furnace. All six done pays your account 1,000 TapCoins, once. A mine that already has its Clay Furnace is past them.
- Fewer tabs. Your camp's furnace, kiln and bench are in one Make list, with For my goal to show just what your goal needs. Build and Decor are on the Camp board. Make and Camp are on the bar below and work from anywhere in the mine.
- How it works. One page on digging, your goods, making things, Gilly, the light, your other professions, your camp and your diggers. It opens by itself on your first visit, and How it works on the bar below opens it any time.
- What the mine gives sums up why to dig: better picks, your town bonus, your professions' recipes, quests and orders, Trade Gold, TapCoins and what is just for looks.
- The background moves with you. Walk left or right and the hills over Elwynn drift slowly behind the camp, with Stormwind in the distance. Underground, every layer has a cave behind its walls that moves at its own pace: timbered galleries near the top, a sunken ship in the Flooded Deadmines, titan ruins in Uldaman, lavafalls deep down, and a look of its own for each Deep. Your tunnels fill with roots, mushrooms, old timbers, candles, chains, crystals and embers, different in every layer.
- Water only where it belongs. The Flooded Deadmines still drip and keep their pools. Every other layer and the Deeps are dry now, and old pools there are dry cave floors you can build on. Everything you dug stays as it was.
- The light makes sense now. Your helmet lamp lights a soft circle that moves with your cat, and your tunnels are lit brightest. Places you have seen stay on screen, dimmed, with the ore you saw, even after a reload. Daylight comes down your shafts from the grass, lava and Power Crystals glow in the dark, and Kobold Candles light 4 cells (3 before).
- The mine and your professions, side by side. Guild work orders that ask for mine goods wear the pick badge, and every good's tooltip says where it is found, which professions use it and what Gilly pays for it. Warriors and Paladins see in their pick's tooltip that they swing 10% faster in the mine.
- Smaller things. The tools under your pick have their names, your pick's tooltip shows the swings here and in the layer below, and your pick's page shows Mastery, Forge Stars and the Claim Journal once they apply to you. The daily quest Smelter's Shift is now called Furnace Shift.

## The Quests tab and the Darkmoon Faire

- The Quests tab has two sides. A switch at the top of the Quests tab shows "Quests" (with how many are ready to hand in) and "Darkmoon Faire" (with your Prize Tickets), and it stays there on both sides, so the way back is always where you clicked to get in.
- The Faire half glows when something waits for you there: a Deck Box, a Ripe or Golden coffer, Sayge's free Reading, 50 tickets or more, or a new banner. Clicking the Quests tab always brings you back to your quests, and the ticket in the window's header opens the Faire and, clicked again, goes back.
- Faire Bounties are called Daily Quests again: the same quests, the same TapCoins and Prize Tickets and the same reroll.
- Silas's Purse, Yebb's Time-Lock Coffer, the Faire Week punch card, the Ticket Jar and Silas's old pouches moved to the Faire's new first page, the Ticket Booth, and one line under your daily quests shows how far the Purse is and takes you there.
- On the Professions tab, clicking the tab again while the Fargodeep Claim is open takes you back to the Professions page, like its Back button.

## Weekly quests with three tiers

- Every weekly quest now has three goals, and each one pays when you reach it and claim it: 40,000 TapCoins, 25 Prize Tickets and an Adventurer's Strongbox for tier 1, then 10,000 TapCoins, 25 tickets and another Strongbox for tier 2, then 20,000 TapCoins, 50 tickets and a Heroic Cache for tier 3. That is up to 70,000 TapCoins and 100 Prize Tickets in a week. Tier 1 is a good week for anyone, and tier 3 is a real stretch.
- The goals: Tireless Tapper 50,000, 100,000 and 160,000 taps; Adventurer's Week 7, 14 and 36 hours of fighting (up to 6 hours a day count); Faire Regular Silas's Purse on 4, 6 and 7 days; Master Artisan 20, 40 and 75 work orders (up to 12 a day count); Claim Foreman a crate, then two half crates. Every quest asks about as much of your week, so pick the one you enjoy.
- The picker shows all three tiers of every quest with what each pays. The quest row says which tier you are on ("Tier 2 of 3: 61,240 / 100,000 taps") over a bar marked at each tier, and Claim pays every tier that waits. Every quest row has a little more room between its description and its bar.
- A tier you reach but don't claim is paid for you at the weekly reset (Claim Foreman's crates still need you to hand them over).
- If you picked your weekly before the update, it keeps its progress, and its old goal and pay become tier 1. If you already claimed it, tiers 2 and 3 are still open this week.

## Choose your cat's title

- Click Change next to your cat's title in the window (or the title itself) to see every title in the game, grouped by where it comes from: level titles, the Darkmoon Faire, profession sets, crafting guilds, fishing, the Hall of Renown, the Monument and the Weekly Commissions.
- Pick any title you have earned and all your cats show it. Titles you haven't earned yet are grey and say how to get them. Your level title is the first choice and stays the default, and any level title one of your cats has reached can be picked too.
- Your party sees the title you choose.

## Darkmoon Faire prizes

- Sayge's Darkmoon Deck pays more, in a draw and in the free Reading alike: a TapCoin prize is 60 to 120 (was 20 to 50), a tickets prize is 10 Prize Tickets, enough for another draw (was 3), and the first copy of an Uncommon card pays 150 TapCoins and of a Rare card 400 (was 25 and 75).
- Professor Paleo pays 2,000 TapCoins for a deck's first turn-in (was 1,000) and 750 for a re-deal (was 300), which is now a raise to Level 2 (Darkmoon Faire deck levels, below).

## A cozy night at the Darkmoon Faire

- The Darkmoon Faire is a warm night at the fair now, with fewer buttons. String lights glow along the top, and your grey cat plays Sayge in a turban, in a curtained tent with a lantern and a crystal ball.
- One big Deal button replaces Draw a card, Spread of Five and Deal everything. It says how many cards your tickets cover ("Deal 13 cards", up to 100 at a time) with what it costs under it, and with more tickets than one deal takes it says so ("1,000 of 54,321 tickets").
- Sayge's free Reading is a glowing gift beside the Deal button while it is ready, and a Deck Box shows as a round teal button with its count while one waits.
- Sayge's Promise is a row of 10 little lanterns that light up as you get closer to a sure Epic or Legendary. The "?" beside them has all three counts and the odds.
- The Faire has three pages in a bar along the bottom (Sayge's Table, the Ticket Booth and the Album), each with a badge when something waits there. The odds open from the "?", Lhara's Curios from her stall at the Ticket Booth (or your Faire Tokens at the top), and your last cards sit in the Album's "Lately" strip, with See all for the full list.
- The Ticket Booth's stalls (Silas's Purse, the Time-Lock Coffer, the Faire Week punch card and the Ticket Jar) are plush stalls with wooden signs. The punch card shows a pink star for each stamp and a little dot over each prize.
- The cat you deal for and its Dark Fortunes are in the little class bubble in Sayge's tent.
- Cards are turned over inside the tent: the best card large at the top with its name and rarity, the rest in an arc (or in rows of small cards for a big deal), and what you got written underneath where no card covers it. "Full reveals" off in Settings still shows everything at once.

## Darkmoon Faire deck levels

- Your Darkmoon decks keep going. A deck you turned in is now Level 1, and Professor Paleo's re-deal is a raise: one Spare of each of its 8 cards raises it a level, all the way to Level 100, Eternal, its final edition.
- Each raise pays a Heroic Cache, TapCoins (750 at Level 2 and 25 more each level, up to 1,250) and Faire Tokens (60 at Level 2 and 10 more each level). Paleo pays the TapCoins for one raise of each deck a day; the Heroic Cache and the tokens come with every raise.
- Lhara's Wild Cards stand in for a card with no Spare, for Faire Tokens, right in the raise, and are used up by it. Lhara's "keep one of each" is now "keep what raises use": it keeps one of each card and every full set a deck has, so a raise that is ready is never traded away.
- Every raised deck has Gilded frames. The Album shows each deck's level, a green dot under each card whose Spare is ready, and a button right on the deck's row: "Raise to 8" glows when the deck is ready, and "Fill for 780" uses Lhara's Wild Cards for the Spares you're missing. "Raise all" raises everything your Spares allow.
- Your four decks' levels added up are your Collector Level: a Darkmoon Deck Box every 5 levels, titles along the way, and a board on the Leaderboard (if you joined the leaderboard, your Collector Level is shared with it too). The Ticket Booth and the Darkmoon Faire switch tell you when Paleo can raise a deck.
- Your tickets and tokens at the top of the Faire have commas now, and big numbers no longer run into "Deal for".

## Real raids

- Every boss you defeat in a real WoW raid, Onyxia included, now gives a Raider's Hoard, once a week for each boss on each character.

## Your cat's look, never cut off

- Hats, weapons, shields and auras that reach past your cat's picture are no longer cut off flat at its edges: the wizard hat's curled tip, the party hat's pompom, the chef hat, crown flames, long axe and halberd blades, staff tops, shield rims and the Blackfathom Deeps tentacles now show whole.
- Every place that shows your cat makes room for what it wears. The text over your cat on screen moves up for a tall hat at any Cat size and Text size, and where a page has little room (the window's picture, Dyes, your party's cats, a friend's profile, a dungeon reward, the Casino) a look that needs more room is drawn a little smaller instead of being cut. Your cat at the fishing dock, in Adventure and at the death roll table keeps clear of its neighbours too.
- The note over your cat's picture the first time you open the window no longer sits on a staff held up or a tall hat: only then is your cat drawn just small enough to fit under it, and it eases back to its size as the note fades.

## The Casino's death roll arena

- The How to play box in the middle of the death roll and rock paper scissors arena now shows only until you have played your first round of that game (or click Got it), and never while a game or an invite is on the table. After that, hover the little gold cat "?" in the top right corner of the arena for the rules at any time, or click it between games to show the box again. The rules and the games themselves are unchanged.

## Commas in your cat's stats

- The stats beside your cat in the window (Power, DPS, Health, Gear owned, Cosmetics and the rest) have commas in big numbers now, like Power 1,158.

## Better Casino odds

- The Casino pays more. Death roll and rock paper scissors against the house cat pay 1.94 times your bet on a win (was 1.9). In the Lucky Paws slots three paws pay 4x (was 3x) and three yarn balls 7x (was 5x), so the machine pays back 97.0% (was 95.5%). Blackjack keeps its rules: with good play it already pays back about 99.4%, the most of any game.
- Lucky play is 2,500 TapCoins a day (was 1,000). The part of a bet that fits in it still plays at lucky odds, and those pay as before.
- Every game still keeps a small house edge, so over many games the house wins a little. Games with friends are unchanged.

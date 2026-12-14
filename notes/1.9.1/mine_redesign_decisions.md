# The mine redesign (1.9.1): the developer's decisions

The design, audits and mockups: the workflow journal
/root/.claude/projects/-home-user-tapcatforever/698bae0f-78dc-58a7-8d06-da2ec75e148f/subagents/workflows/wf_29236048-61a/journal.jsonl
(two audits, the design, the critique) and the images in
/tmp/claude-0/-home-user-tapcatforever/698bae0f-78dc-58a7-8d06-da2ec75e148f/scratchpad/mineux/ (crit_*.png are the corrected mockups).

## What the developer said (their words)
- "the mine is confusing. there's a lot of tabs and not really much explanation on how to get things. like how do you even get the upgraded pickaxe? how does any of this tie into the other professions stuff? Does the camp give us buffs on our other professions or something? is there any benefit? if so it doesnt say in the game."
- "when we mine left to right the background tries to move and then stays the same. there should be a detailed background that moves as you move left and right"
- "why does it list ladders there, and then say they're free? maybe they need to be crafted somehow from another profession"
- "i like being able to go back up to the top maybe the selling thing is there up top theres a person to sell ur stuff to and buy new pickaxe and upgrades"; "there should be a separate shop at the top of the mine that you sell stuff to"
- "the light doesnt rly make a lot of sense"
- "we should have to like unlock the smelter or something and the different levels of it with profession gold maybe"
- "it doesnt make sense to have water in the mine" -> chose: water only in the Flooded Deadmines (with drips, an old flooded section); every other layer and all Deeps lose their water.
- "remember people loved the professions game cause it's like an incremental game"; "we need to add in those obvious things that people love in more of the game and integrate it all"

## Choices made (asked and answered)
1. The shop up top (Gilly, the Claim Trader, by the mine mouth; the name can change if it clashes): Sell moves there (the Bag's sell button becomes Sell at Gilly's), plus Picks and upgrades and What the mine gives. Going up is a visible ride (Go up / Back to the face).
2. Trade Gold: "Gold + goods, plus diggers". Camp buildings, their levels and the pick upgrades (Whetstone, Helmet Lamp, Strong Haft and the like) cost Trade Gold plus some dug goods. Hire mine helpers with Trade Gold who dig and haul while you're away (offline too), upgradeable like profession spots (incremental: more helpers, faster, deeper, better haul). Picks themselves still need dug goods. Size all gold costs in seconds of the cat's income so they stay reachable at every stage and a late cat cannot skip the mine.
3. Town bonus: yes. As the camp grows, every cat's profession Trade Gold: Hamlet +1%, Claim Town +2%, Boomtown +3%, Deep City +5% (in EarnGold; the mine's own sales excluded so it doesn't feed itself). Shown on the Professions page, the camp sign and What the mine gives. This replaces the 1.9.0 rule "the camp gives no power".
4. Ladders: crafted by the cat's own profession family (Tailoring: Rope Ladder from Linen Cloth; Leatherworking: Rawhide Ladder from Light Leather; Blacksmithing: Copper-Rung Ladder from Copper Ore; check the real families in Professions.lua). 1 material makes 5, every cat starts with 50 (existing cats: 50 plus one per ladder already hung), picking one up gives it back, auto-make 25 from 5 material when out, Gilly trades 5 for 20 Dirt as a last resort, Go up needs no path so nobody gets stuck.
5. Scope: the full redesign ships in 1.9.1 (hold 1.9.1 for it): Gilly with the ride, the always-on goal card with Show me, fewer tabs (one Make list for furnace/kiln/bench, a Camp board), How it works, First steps, the full light model, the new scrolling background art for every layer, water only in the Deadmines, plus the background bug fix.
6. Incremental feel (the developer's emphasis): numbers going up, upgrades to buy, automation, offline progress, and clear "next thing" goals; integrate the mine with the professions (Trade Gold costs, the town bonus, profession-made ladders, goods' tooltips naming the professions that use them).

Not decided yet: whether Send between cats stays (the lead suggested one shared storehouse at Gilly's). Keep Send as it is for now.

## Later answer: the trip up
"i like the return to top button, but make it just do it instantly instead of having them go all the way up. like have it fade to black or something as a load and then they're at the top". So Go up (and Back to the face, Cart Stop rides, Go to...) is instant behind a short fade to black and back (about 0.3 s out, 0.3 s in), not a visible rope-and-bucket ride. Gilly's card opens after the fade in.

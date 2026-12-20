# 1.9.1 quality of life: one welcome back card, a quiet chat, the update line, Send again

Branch feat/qol-191 (from v1.7.17, the released 1.9.0 plus the CurseForge commits).

## The developer's decisions

1. "One welcome back card", and "make sure the welcome back card only shows when they actually open the window".
2. "i dont like that so much shit shows in the chat channel": audit every chat line, keep only what truly needs chat, move the rest to the window or drop it, default chat near silent.
3. "when theres a major update maybe it could say in the chat channel when people log in": one chat line per new version.
4. "Expedition Send again": one click to send the same cats again, plus an optional Repeat.

Calls made here where the brief left a choice:

- **Which versions get the update line:** any version, x.y or x.y.z alike, whose own entry in NewsData.lua (made from CHANGELOG.md by tools/make_news.py) has a highlight. A small fix without a highlight stays quiet. So 1.9.1 gets its line only if its changelog entry is given a highlight at release.
- **The mine's own welcome back card:** kept inside the mine with its per-mine details (where the cat is, the next goal, the set nearest done), because those are directions for the mine screen, not a summary of what happened. What the mine *made* while away (the 1.9.1 diggers) goes on the one welcome back card through `TCF:AwayAdd`. See "Merging" below for the one line tc-mine2 should change in its card.
- **Send again for party expeditions:** no. A party trip needs every other player to answer an invite again, so it can't be sent by one click or by itself. Solo only.
- **Repeat while logged out:** a Repeat trip that came home while you were away is claimed and sent again at login (not back-dated: a logout of 10 hours does not chain trips through the night).
- **Where a notice goes:** under the window while it is open; over the cat while it is closed ("Popups on cat" on); at the top of the screen when the cat is hidden or "Popups on cat" is off (so a chest earned or a party home always shows somewhere; every notice is also in /tcf log, and in chat with "Notices in chat" on).

## 1. Notices instead of chat (Core.lua, Notices.lua)

- `TCF:Chat(msg)` is now the only thing that writes into the chat window (the one `DEFAULT_CHAT_FRAME:AddMessage` in the addon). It is used for: replies to a slash command the player typed (`/tcf stats`, `lock`, `unlock`, `reset`, the usage line, `/tcf log`, `/tcf name`, the debug commands `lbdebug`, `compcam`, `players`, `devkey` and the `/run` helpers), real errors (a page that failed to build: Leaderboard, Monument, Professions), and the update line.
- `TCF:Notice(msg, how)`: `"show"` puts a slim line on screen, `"why"` the same with an orange edge (a click that didn't work), `"quiet"` only logs it. `TCF:Print(msg, force)` keeps all of its 230 callers: `force = true` is `"show"`, no force is `"quiet"`. All 44 "why not" replies (`if not ok and why then TCF:Print(why, true)`) are `TCF:Notice(why, "why")`; seven of them in UI_Professions.lua (drink, Renown perk, deliver, craft for an order) had no force and were hidden with chat off, a bug: they show now.
- Notices.lua: at most three lines, newest on top, 360 wide, one or two lines of text; each stays 4 seconds plus a little per word (up to 9), the mouse over one keeps it, a click puts it away, the same line again counts up ("x2") instead of stacking. Under the window they sit below the loot lines (LootToast.lua, `TCF.LootToastStack`). Over the cat the stack grows upward.
- `/tcf log` (also `/tcf notices`) writes the last 15 notices of this session into chat, for anything that went by too fast.
- Settings: "Chat messages" is now "Notices in chat" (same saved setting, `ui.chat`, still off by default): with it on every notice, shown or quiet, is also written into chat, as before. "Popups on cat" now also covers notices over the cat.
- Chests: `TCF:AwardChest` always shows its notice (whatever its caller's force said) and sets `db.chestGlow`; the Treasure Bag button in the window glows until the bag is opened. Nothing about a chest is lost when chat is quiet.
- The field haul was one chat line per cat; it is one notice per trip now ("Field haul (Scout Elwynn Forest): Mage 4 Linen Cloth; Warrior 3 Copper Ore; Rogue 2 Light Leather.").
- A party coming home while you play was a chat line only with chat messages on (most players never saw it); it is a notice now, solo and party.

### A normal hour, measured

tools/tests/test_chat_diet.py plays one: a Mage in its 20s, Adventure on Auto-advance with about 1.8 key presses a second, mining helpers on two spots, two 15-minute expeditions sent and claimed with the window open, junk sold and a chest opened. The same hour was played on the 1.9.0 code (every OnUpdate driven, seed 11):

| | 1.9.0, chat setting off (the default) | 1.9.0, chat setting on | 1.9.1, default |
|---|---|---|---|
| Lines in chat | 10 | 69 | **0** |
| Notices on screen | (none) | (none) | 12 |
| Notices only in the log | | | 53 |

What fired in that hour, per kind (1.9.0 with chat on, which is everything the addon had to say):

| Kind | Per hour | 1.9.0 default | 1.9.1 |
|---|---|---|---|
| Helper reached level N (Workshop.lua:316) | 9 | hidden | log |
| Achievement earned (account and class, Core.lua:2058, ClassAchievements.lua:282) | 19 | hidden | log (the cat celebrates over itself) |
| First kill rewards, "Found on" gear, Lucky find, chest contents (AdventureRewards, Gear.lua:645, Core.lua:969) | 21 | hidden | log (the loot lines and loot box show them) |
| Level up (Core.lua:657) | 1 | hidden | log (the cat celebrates) |
| Zone or level chest earned (Core.lua:1185) | 4 | hidden | **notice** and the Treasure Bag glow |
| Your party set out (Expeditions.lua) | 2 | chat | notice (a reply to Send) |
| Your party is back (Expeditions.lua) | 2 | hidden | **notice** |
| Expedition succeeded or failed (Expeditions.lua) | 2 | chat | notice (a reply to Claim) |
| Field haul (Provisions.lua) | 6 | chat | 2 notices (one per trip) |

So by default chat goes from about 10 lines an hour to none; the only lines left are the ones the player asks for (slash commands), an error, and one line per new version.

### Every chat line: kept, moved or dropped

Kept in chat (36 call sites, all replies to something the player typed, real errors, or the update line):

- Core.lua: `TCF:Chat` itself; `/tcf lock`, `unlock`, `reset`, `stats`, `name`, `log` and the usage line (Core.lua and Compendium.lua); the test mode switch (developer only).
- News.lua: the update line.
- Leaderboard.lua `/tcf lbdebug` (3 lines), DevView.lua `/tcf players` too soon and `/tcf devkey`, UI_Companions.lua `/tcf compcam` and `/run TapCatForever:CompanionRoom()` (7 lines), AdventureFX.lua `/run TapCatForever:AdvFxDebug()` (2), RealBosses.lua `/run TapCatForever:RealBossDebug()` (2), UI_Adventure.lua's enemy camera debug (1). The last three used `print()`; they go through `TCF:Chat` now.
- Errors: UI_Leaderboard.lua "Leaderboard error", UI_Monument.lua "Monument error", UI_Professions.lua "The Professions page hit a problem" (asks the player to send it in).

Moved to an on-screen notice: 185 sites that were chat lines by default (replies to clicks: buy, sell, craft, enchant, dye, equip, claim, send, feed, open, learn; and passive news worth a look: a chest earned, a party home, a commission ready, a Renown milestone, a companion joining, a rare find, the auto-clicker pause, party expedition answers). 44 "why not" replies are orange notices.

Moved to the welcome back card: "While you were away your professions earned" (Professions.lua:1368), "While you were away your fishing buddy found" (Fishing.lua:195), the daily treat at login (Core.lua), parties home while away (Expeditions.lua, PartyExpeditions.lua), and any notice raised during the login catch-up (a weekly quest, a care package, a Faire welcome) when the card is due.

Only in the log (and in chat with "Notices in chat" on): the 27 sites that were already hidden by default (achievements, level ups, found gear, helper level ups, real boss kills, "Brewed" and "Made" lines, Workshop combo and stash lines, the expired invite).

Dropped: the per-cat field haul lines (one per trip now), the duplicate usage lines (one `TCF.SLASH_HELP`), and the batch-open alias in TreasureBag.lua that shadowed `print`.

The full list of every call site with what it did before and what it does now is at the end of this file.

## 2. The welcome back card (WelcomeBack.lua)

- **When:** the first time the window opens after a login 5 minutes or more after the game last ran (`db.awaySeen`, noted every 15 seconds and at logout), or after the window has been closed 2 hours or more while playing. Never on its own at login, never while the welcome tour is up, never twice for the same stretch: whatever opens the window ends the stretch (`db.away = nil`), card or not. A /reload or a short logout makes no card. A card not seen yet (logged out again without opening the window) adds up with the next login.
- **What:** rows, each with an icon, a name, one to four lines and a button to the place it belongs: Daily treat; Professions (every cat's Trade Gold, the cat named when there is one, the three best when there are more); Goods (what helpers gathered and made, the four biggest and how many more kinds); Garden (plots ready to pick, for a cat without the gardener); Fishing buddy; Expeditions (home, or Repeat ones sent again with how they went); Party expedition; Companions (a present waiting); Ticket Jar (Prize Tickets, and TapCoins if it was full); Chests (new in the Treasure Bags, every cat, right after Goods); Other news (notices from the login catch-up). Up to 8 rows (6 in the compact window); the ones left off are named on one line ("More: Ticket Jar and Other news."). The card is a little bigger in the wide window (1.15) but never taller than the window: it shrinks to fit (down to 0.9) and then leaves off rows from the end.
- **Other popups:** while What's new or the Discord invite is up the card waits and shows when it is closed; a What's new popup that comes up after it makes it step aside and come back (`TCF:AwayYield`). A card that waited and never showed (the window closed first) is kept for the next opening. The Discord popup already waits for the card.
- **How it counts:** `TCF:AwayLoginBegin` (Core.lua's login code, before the daily treat and the professions catch-up) snapshots every cat's Trade Gold, goods and chests and the Ticket Jar, and holds notices; `TCF:AwayLoginEnd` (WelcomeBack.lua's own PLAYER_LOGIN, which runs after every other file's) claims Repeat trips, notes parties home, and turns the differences into rows. Notices held during the catch-up join the card when it is due (except a chest's or Prize Tickets' notice: those rows say it), or show on screen as soon as the catch-up ends when it isn't; the daily treat too, when the login brings no card (a /reload over midnight). The heartbeat (`db.awaySeen`) and the expedition timers wait until the catch-up has run (`TCF.awayReady`), and an error in its sums still ends it.
- **One call for other parts:** `TCF:AwayAdd(key, row, what)`. `row = { title, icon, order, open, button, lead }`; `what` is a part `{ n, one, many, gold, color, key }`, a plain sentence, or a list of both. The same key again adds to its row (amounts are summed by name); a later call with `button = "Claim"` turns the row's button into Claim (a row of Repeat trips that went again has nothing to claim, so it says Open). A part's `key` keeps that amount out of the snapshot rows (`TCF:AwayTake`, see the table below), so nothing is counted twice. Returns false while the window is open, so the caller can show a notice instead. `TCF.AWAY_ORDER` has the built-in places: daily 10, professions 20, goods 22, chests 24, garden 26, autofish 32, minediggers 37, expeditions 40, party 45, companion 50, tickets 60, news 90 (fishing 30, the old fishing buddy's row, went with the auto fishing merge, and mine 36, never used, with the mine's). `open` takes a tab name (`professions`, `expeditions`, `quests`, ...) or `bag`, `mine`, `companions`, `partyexp`.
- Test boosts (group "Welcome back"): the card on the next opening, the card now.

### Merging the other 1.9.1 branches

The rule for any row another part adds: the card's Professions, Goods, Chests and Ticket Jar rows are worked out from a snapshot (before the login catch-up, or when the window closed), so they already count every cat's Trade Gold, every good in a cat's mats, every chest in a Treasure Bag and every Prize Ticket and Jar TapCoin, wherever it came from. A row that names any of those must give each such part a `key`, or call `TCF:AwayTake(key, n, cat)` for an amount it sums up without listing it, and the snapshot rows then leave it out:

| What the row names | key |
|---|---|
| a good that lands in a cat's mats | the material key (`"copper"`, a fish key) |
| Trade Gold | `"gold"` (with `cat = "<CLASS>"` when it isn't the cat being played) |
| a chest put in a Treasure Bag | `"chest:<chest key>"` (`"chest:strong"`) |
| Prize Tickets into the Ticket Jar | `"tickets"` |
| TapCoins a full Jar paid instead | `"jarcoins"` |

Anything else (fish caught as a count, Mr. Pinchy, bottles, ore that goes into the mine's own bag and not into mats) needs no key. A chest or Prize Tickets notice raised during the login catch-up (`TCF:AwardChest`, `TCF:FairePouch`) is not copied onto the card's "Other news" row, since the Chests and Ticket Jar rows say it. `TCF:AwayAdd` and `TCF:AwayTake` both return false while the window is open: show a notice then (`self:Print(text, true)`).

- **Auto fishing (tc-fish):** take tc-fish's Fishing.lua (it replaces this branch's fishing buddy line, which already uses keys). In its `summary(self, bag)`, before the `local text = ...` line, add:

  ```lua
  -- (1.9.1) on the welcome back card (WelcomeBack.lua); each part keyed so no other row counts it again
  if self.AwayAdd then
    for k, n in pairs(bag.fish or {}) do self:AwayTake(k, n) end   -- the fish are in the cat's mats
    local parts = { { n = bag.n, one = "fish", many = "fish" } }
    if (bag.gold or 0) > 0 then parts[#parts + 1] = { n = bag.gold, one = "Trade Gold", gold = true, key = "gold" } end
    if (bag.pinchy or 0) > 0 then parts[#parts + 1] = { n = bag.pinchy, one = "visit from Mr. Pinchy", many = "visits from Mr. Pinchy" } end
    if (bag.bottles or 0) > 0 then parts[#parts + 1] = { n = bag.bottles, one = "Message in a Bottle", many = "Messages in a Bottle" } end
    for _, ch in ipairs(TCF.CHESTS or {}) do
      if bag[ch.key] then
        local col = TCF.RARITY[TCF.ChestQuality(ch)]
        parts[#parts + 1] = { n = bag[ch.key], one = ch.name, many = ch.plural or ch.name, color = ch.color or (col and col.hex), key = "chest:" .. ch.key }
      end
    end
    if (bag.tickets or 0) > 0 then parts[#parts + 1] = { n = bag.tickets, one = "Prize Ticket for your Ticket Jar", many = "Prize Tickets for your Ticket Jar", key = "tickets" } end
    if (bag.coins or 0) > 0 then parts[#parts + 1] = { n = bag.coins, one = "TapCoin (your Ticket Jar was full)", many = "TapCoins (your Ticket Jar was full)", key = "jarcoins" } end
    local chests = (bag.chests or 0) > 0
    if self:AwayAdd("autofish", { title = "Fishing", icon = "Trade_Fishing", open = chests and "bag" or "professions",
        button = chests and "Bag" or nil, lead = who:gsub("^%l", string.upper) .. " caught " }, parts) then return end
  end
  ```

  and change its last lines from `self:Print(text)` and `self.fishAwaySaid = true` to `self:Print(text, true)` (a notice; nothing reads `fishAwaySaid` here, since this branch's Professions.lua no longer prints its own "While you were away" line). Its "Your Ticket Jar was full, so %d TapCoins instead." should use `TCF.Commas(bag.coins)`. Test: in tools/tests/test_welcome_back.py section 1 the "Fishing buddy" row becomes "Fishing" (the tickets add-up check already reads both rows).
- **The mine diggers (tc-mine2):** where the diggers' offline haul is worked out at login (anywhere between Core.lua's `TCF:AwayLoginBegin()` and WelcomeBack.lua's PLAYER_LOGIN, which is the last file in the TOC; the mine's own PLAYER_LOGIN or a `TCF.PROF_MODULES` advance both work), call

  ```lua
  if not TCF:AwayAdd("minediggers", { title = "Your diggers", icon = "Trade_Mining", open = "mine", lead = "Your diggers brought up " },
      { { n = ore, one = "Copper Ore", many = "Copper Ore" }, ... }) then TCF:Print(line, true) end
  ```

  Dug goods go into the mine's own bag tab, not a cat's mats, so they need no key; give `key` to anything the diggers put into mats (`key = "<mat key>"`), into Trade Gold (`key = "gold"`), into a Treasure Bag (`key = "chest:<key>"`) or into the Ticket Jar. The mine's own welcome back card (UI_MineJournal.lua, after 7 or more server days) stays inside the mine with its directions; drop the "Welcome back." that starts its first line (MineJournal.lua `MN.WelcomeLines`, both lines 732 and 735 there), since the window has already welcomed the player by then.
- Both branches: any new `self:Print(...)` is routed by the rules above automatically; use `TCF:Chat` only for a slash command reply.

### As merged in int-191 (with the raid Hoard, ability ranks, the Faire's two sides and fishing)

- **Auto fishing:** done as written above. Fishing.lua's `summary` puts one "Fishing" row on the card (key `autofish`, order 32): the fish as a count, the Trade Gold (`key = "gold"`), Mr. Pinchy, bottles, chests (`key = "chest:<key>"`), Prize Tickets (`key = "tickets"`) and Jar TapCoins (`key = "jarcoins"`), and `AwayTake` for every fish (they are in the cat's mats). With the window open it is one notice instead ("While you were away ... caught ..."), the Jar TapCoins with commas. Professions.lua prints no total of its own any more, so `fishAwaySaid` is gone. The old "Fishing buddy" row (key `fishing`) has no caller now, so its place is gone from `TCF.AWAY_ORDER` (a row keeps the order it was made with, so an unseen card from an earlier test build still sorts). A row's detail can now take five lines (`TCF.AWAY_MAX_LINES`, was four): a full Fishing row after a day away (fish, Trade Gold, Mr. Pinchy, bottles, chests, tickets and the TapCoins of a full Jar) needs them, and its Jar TapCoins part ("TapCoins from your full Ticket Jar") is said nowhere else. tools/tests/test_welcome_back.py reads the "Fishing" row; tools/tests/test_fishing_191.py checks the row, no notice with the window closed, one notice with it open, and nothing for a cat you aren't playing.
- **The other branches' new lines**, by the rules above:

| Site | Line (start) | In its branch | Now |
|---|---|---|---|
| Dungeons.lua `RaidHoardKill` | You already got a Raider's Hoard from %s this week | chat (setting on) | log (`Notice(..., "quiet")`) |
| Dungeons.lua `RaidHoardKill` (`AwardChest`) | %s: you earned a Raider's Hoard | chat (forced) | notice and the Treasure Bag glow |
| Abilities.lua `LearnAbility` | You need %s TapCoins to learn %s. / Your %s cat learned %s. | chat (forced) | notice |
| Abilities.lua `TrainAbility` | You need %s TapCoins to train %s. / Your %s cat trained %s. | chat (forced) | notice |
| Abilities.lua `TrainAllAbilities` | Your %s cat learned ... and trained ... for %s TapCoins. | chat (forced) | notice |
| Abilities.lua `AbilityLevelNotice` | Your %s cat can now train ... | chat (setting on) | log (`Notice(text, "quiet")`; the Abilities page says "Rank N ready") |
| FaireBounties.lua `RerollBounty` | Quest rerolled (%s): %s is now %s. | chat | notice |
| Faire.lua `FaireRedeal` | Professor Paleo re-deals your %s deck (750 with commas) | chat | notice |
| Fishing.lua `CatchFish` | You caught / Your cat caught / Pip caught Mr. Pinchy. His wish gives you | chat | notice |
| Fishing.lua `CatchFish` | You caught %s. Your cat mounts it on the dock post. | chat | notice |
| Fishing.lua `BuyBuddy` | %s now catches a fish every %d seconds | chat | notice |
| UI_Professions.lua Pip's Upgrade | (why not) | chat | notice (why) |
| Fishing.lua `FishContestWin` | You won %s: %d TapCoins and %d Prize Tickets. / Riggle gives you a Tastyfish Bobber | chat | notice |
| Fishing.lua `summary` | While you were away %s caught %s fish | chat (setting on) | welcome back card, a notice with the window open |
| Professions.lua `ProfessionsTick` | While you were away your professions earned ... fishing included | chat (setting on) | dropped (the card's Professions row) |

The new branches' tests read `_notes` and `_shown` where they read chat lines (test_raid_hoard, test_ability_ranks, test_fishing_191).

### As merged in int-191: the mine redesign (feat/mine-redesign)

- **The diggers:** MineDiggers.lua's login wrap of `TCF:ProfessionsTick(true)` (inside the login catch-up, between `TCF:AwayLoginBegin` and `TCF:AwayLoginEnd`) copies the cart's haul before it counts their work and hands the difference to `TCF:MineDigAwayAdd`: one "Your diggers" row (key `minediggers`, order 37, icon Trade_Mining, Open goes to the mine). Its lead and parts name the goods they brought up, the most first (three kinds, or two and "N other goods" when there are more): "Your diggers brought up 478 Dirt, 120 Clay and 212 other goods." Its one line is rebuilt on each login of the stretch, the blocks added up, the layer and the cart as they stand now: "They dug 711 blocks in the Topsoil, and their cart is full." or "... and rest for about 21 hours." (the day's cartload dug). Their goods go into their own cart at Gilly's stall, not into a cat's mats, so no part has a key. The row stays to three lines (`TCF.AwayDetailLines`). With the window open it is the one notice it was in the branch, now forced (`MN.DigAwayText`); with the window closed nothing is said at login. The boost "the diggers work 8 hours" still answers with a notice (a reply to a click).
- **The mine's own welcome back card** (after 7 or more server days, inside the mine) no longer starts with "Welcome back.": `MN.WelcomeLines` begins "Your Mage cat is at the camp by the mine mouth." or "... is in the Copper Seams, at row 120."
- **The branch's other new lines** follow the rule as they were: "First steps done: +1,000 TapCoins. Your goal card shows what comes next." (a notice, the moment it happens) and "Your camp has grown into a Hamlet: ... Every cat's professions now earn 1% more Trade Gold." (a notice). Every older mine line is in the table above.
- **`TCF.AWAY_ORDER`** has no `fishing` entry: the old fishing buddy's row went when auto fishing merged (above), and fishing's away output is the `autofish` row. Its `mine` place (36) had no row either (the diggers' row is the mine's only one, and the mine's own card stays inside the mine), so it is gone too. The list is daily 10, professions 20, goods 22, chests 24, garden 26, autofish 32, minediggers 37, expeditions 40, party 45, companion 50, tickets 60, news 90.
- tools/tests/test_chat_diet.py's normal hour has every digger hired and working on the hour's own clock (about 350 blocks): no chat lines at all (it allowed three) and no notice about them. tools/tests/test_mine_diggers.py checks the card's row (title, icon, Open, its goods adding up to the haul, three lines), nothing on screen at login, a second login adding to the row, the day's cartload line, and one notice with the window open.

### After the 1.9.1 review

- **The diggers while you play:** a long stretch in play (the window closed 2 hours or more) fills the card from the snapshot taken when the window closed. That snapshot now keeps the diggers' tally too (`TCF:MineDigAwaySnap`: their blocks, goods and cart), and the card adds what they dug since (`TCF:MineDigAwaySince`, the same "Your diggers" row). The login snapshot leaves them out, since their login code puts that work on the card itself.
- **A login with no card** (a logout shorter than `TCF.AWAY_MIN`): the rows other parts added at that login (the diggers, auto fishing, a party home) are written to the log (`TCF:Print` without force, so `/tcf log`), as the diggers' login line was before the merge. The snapshot rows (Professions, Goods, Chests, Prize Tickets), the daily treat and Other news are not.
- **Rows to claim stay:** when rows are left off (6 in the compact card, or a window too short), a row whose button says Claim stays and the last row that only tells is left off instead (`TCF.AwayDropRow`). The card keeps its order; "More:" names the rows left off.
- **Prize Tickets:** the row that was "Ticket Jar" is "Prize Tickets" ("You got 120 Prize Tickets and 40 TapCoins from your full Ticket Jar."). It counts tickets from anywhere, far more than the Jar's 30 a day, so calling it the Jar made the Ticket Booth's Jar look wrong. The Fishing row's "Prize Tickets for your Ticket Jar" stays: those do go to the Jar.
- **Row sizes:** each row is as tall as its measured text (`GetStringHeight`) where the game can measure it, else the old estimate (`TCF.AwayDetailLines`); the icon and the name sit at the row's top.
- **The diggers' words:** "... and now rest for about 21 hours." and dug ore without "(dug)" ("brought up" says they dug it).

## 3. The update line (News.lua)

`TCF:CheckUpdateLine()` at login: "TapCatForever: Version 1.9.1 is out. <the highlight> Type /tcf news or open the window to see what's new." (the addon's name is the chat prefix, so it is said once) Four seconds after login, once per version for the account (`db.updateTold`), never for a brand-new player (they get the welcome tour), quiet for a version without a highlight. The What's new strip over the window is unchanged. Test boost: say it again at the next login.

Release checklist: 1.9.1's CHANGELOG.md entry needs a highlight (the line tools/make_news.py turns into `highlight` in NewsData.lua), or 1.9.1 prints no update line at all. The same goes for every later version that should get one.

## 4. Send again and Repeat (Expeditions.lua, UI_Expeditions.lua)

- A trip that is home: **Again** beside Claim claims it and sends the same three cats to the same place with the same crate (`TCF:ClaimAndSendAgain`). If the crate can't be packed it goes without one.
- A claimed trip waits on a free row: "Free slot. Last time: Westfall Bounty Hunt", its three cats' icons and **Send again** (`TCF:SendExpeditionAgain`, the last two trips are kept in `db.expeditions.again`). Disabled, with the reason in its tooltip, when a cat is away, both slots are in use, or the expedition isn't open any more (`TCF:ExpeditionLocked`, a tier WoW: Forever hasn't added yet).
- A trip under way: a **Repeat** box (its chance moved to the top line to make room). When the party is home it is claimed and sent again by itself: while you play (the result and "Sent again" as notices), and at login for one that came home while you were away (quietly; the card says "Raid the Deadmines came home (a success) and set out again."). If it can't go again it says why and waits on a free row.
- `TCF:ExpeditionsTick(atLogin)` replaces the old notifier. Test boost: every trip home now.

## Tests

- tools/tests/test_chat_diet.py: a normal hour prints no chat lines (at most a handful allowed), says what matters on screen, the setting copies notices to chat, slash replies and `/tcf log` stay in chat, a "why" click is a notice, where notices go, three at a time, a chest's notice and the bag glow, and no file writes to chat except `TCF:Chat`.
- tools/tests/test_welcome_back.py: a login 8 hours later (two cats with helpers, a fishing buddy, two expeditions, one on Repeat): nothing in chat or on screen at login, the card when the window opens with its rows in order and plain words with commas, never twice, nothing for a short stretch or a /reload, a long while with the window closed, `TCF:AwayAdd` (refused while the window is open, amounts adding up, the diggers' button opening the mine, goods not counted twice), the compact card, login notices waiting, no card for a new player, the boosts. After the review also the fishing buddy's Prize Tickets and Jar TapCoins added up once across its row and the Ticket Jar row, the buddy's chests and a weekly quest's chest from the catch-up counted once, Trade Gold another row reports (`key = "gold"`) left out of Professions, a card of ten tall rows fitting the window with the rest named, the card waiting for the Discord invite and stepping aside for What's new, a card that never showed kept for the next opening, the heartbeat waiting for the login, an error in the sums still ending the catch-up, the daily treat on screen at a login with no card, and a Repeat-only Expeditions row without a Claim button.
- tools/tests/test_update_line.py: once per version with a highlight, x.y and x.y.z alike, quiet without one, the exact words, `/tcf news`, not for a brand-new player, the longest real line.
- tools/tests/test_expedition_again.py: Again, Send again, the refusals, Repeat while playing and at login, the page's buttons, the boost.
- Updated: the harness keeps every notice in `_notes` and the ones put on screen in `_shown`; tests that read chat lines for click replies read those (account cats, companions, companion treats, Faire pouches, Hall of Renown, loot care package, mine uses, Monument, professions, provisions, satchel, the leaderboard's sign-up chest). The harness also checks every notice for exclamation marks and em dashes.

## For players

TapCatForever is much quieter in your chat now. What it used to tell you there shows as a short line under the window, or just above your cat while the window is closed, and fades after a few seconds; a chest you earn also makes the Treasure Bag glow until you look inside. Chat only answers the slash commands you type, plus one line when a new version is out. If you liked the old way, turn on "Notices in chat" in Settings, and type /tcf log to see the last few notices again. When you come back after a while, the first time you open the window a Welcome back card shows everything your cats did while you were away: Trade Gold and goods from every cat's professions, the fishing buddy's catch, expeditions that came home, presents, your Ticket Jar and new chests, each with a button to go there. And on the Expeditions page, a party that is home can go again with one click (Again), a free slot offers your last trip again (Send again), and Repeat sends a trip out again by itself every time it comes home, even while you're logged out.

## Every call site, before and after

Before: "chat" was a chat line by default, "chat (setting on)" only with the chat setting on, "chat (debug)" a `print()`. Now: "CHAT" stays in chat, "notice" shows on screen, "notice (why)" shows with an orange edge, "log" is kept for /tcf log (and chat with "Notices in chat" on), "notice or log" depends on the caller. "new" is a line that did not exist before. TestTools.lua (test mode only) is left out: its replies are notices.

| Site | Line (start) | Before | Now |
|---|---|---|---|
| Abilities.lua:131 | You need %d TapCoins to learn %s. | chat | notice |
| Abilities.lua:136 | Your %s cat learned %s. | chat | notice |
| AccountCats.lua:365 | Your cats are now shared by all your characters: each class has one cat, with ev | chat | notice |
| AdventureFX.lua:500 | TapCat fight visuals: open the Adventure tab first. | chat (debug) | CHAT |
| AdventureFX.lua:508 | TapCat fight visuals: game spell visuals %s (API: %s), %d played; basic attack:  | chat (debug) | CHAT |
| AdventureRewards.lua:297 | why | chat | notice |
| Alchemy.lua:85 | %s: %s. | chat | notice |
| Bag.lua:33 | New bag: %s. Stacks hold %s now. | chat | notice |
| Bag.lua:153 | Sold %s %s for %s. | chat | notice |
| BossPrep.lua:305 | %s: %s for %s. | chat | notice |
| BossPrep.lua:445 | You learned %s. The recipes are in your Crafting list. | chat | notice |
| BossPrep.lua:483 | Made %s (you have %s). Use it before a boss, or let the satchel do it. | chat (setting on) | log |
| BossPrep.lua:504 | Crafted %d x %s (in your Profession Bag's Combat Kit). | chat | notice |
| CarePackage.lua:110 | A care package for playing before this update: | chat | notice |
| Casino.lua:152 | Lucky Respin is yours: while lucky odds last, a losing spin sometimes spins agai | chat | notice |
| ClassAchievements.lua:282 | %s achievement earned: %s. Reward: %d TapCoins%s.%s | chat (setting on) | log |
| ClassAchievements.lua:333 | Your cats earned %d class achievement%s for what they have already done. See the | chat (setting on) | log |
| Commissions.lua:465 | %s: your %s cat %s the %s part. +%d %s reputation%s. | chat | notice |
| Commissions.lua:470 | %s is ready. Claim it on the commission board (Quests tab). | chat | notice |
| Commissions.lua:507 | %s: %s %s delivered. | chat | notice |
| Commissions.lua:554 | Commission complete: %s. +%s TapCoins and %d Commission Seal%s. | chat | notice |
| Commissions.lua:587 | New companion: %s. Every one of your cats can choose it. | chat | notice |
| CompanionTreats.lua:213 | %s loves %s. A favourite treat gives double fondness. Favourites found: %d of %d | chat | notice |
| CompanionTreats.lua:221 | %s and your cats are Best Friends now: 10 hearts. | chat | notice |
| CompanionTreats.lua:225 | %s now has %d %s.%s | chat | notice |
| CompanionTreats.lua:302 | %s: %s brings you a rare find, %s. | chat | notice |
| CompanionTreats.lua:309 | %s: %s brings you %s from somebody's garden. | chat | notice |
| CompanionTreats.lua:389 | New companion bed: %s. Your companion naps in it on Companion Stroll. | chat | notice |
| Companions.lua:160 | text | chat | notice |
| Companions.lua:160 | text | chat | notice |
| Companions.lua:237 | New companion: %s. Every one of your cats can choose it. | chat | notice |
| Companions.lua:257 | Companion Stroll: your companion now walks beside your cat. Turn it off any time | chat | notice |
| Companions.lua:290 | You %s %s: %s joins you as a companion. Every one of your cats can choose it. | chat | notice |
| Compendium.lua:1018 | /tapcat - open window / bag / mine / companions / compendium / news / log / top  | new | CHAT |
| Cooking.lua:152 | New recipe discovered:  | chat | notice |
| Cooking.lua:200 | Well Fed: +%d%% %s for %d minutes. | chat | notice |
| Core.lua:69 | TCF:Chat itself (the only DEFAULT_CHAT_FRAME:AddMessage) | chat | CHAT |
| Core.lua:77 | msg | chat (if forced) / setting | notice or log |
| Core.lua:88 | every notice, copied to chat only with "Notices in chat" on | chat (if forced) / setting | setting only |
| Core.lua:93 | msg | chat (if forced) / setting | notice or log |
| Core.lua:94 | msg | chat (if forced) / setting | notice or log |
| Core.lua:657 | Your %s cat reached level %d: +%d TapCoins.%s | chat (setting on) | log |
| Core.lua:661 | Your %s cat reached level %d.%s (Your account already got this level's rewards f | chat (setting on) | log |
| Core.lua:800 | That key is being pressed at a perfectly steady rhythm, like an auto-clicker, so | chat | notice |
| Core.lua:969 | msg | chat (if forced) / setting | log |
| Core.lua:1133 | %s: your %s cat earned %s /c%s%s%s. It waits in that cat's Treasure Bag. | chat (if forced) / setting | notice |
| Core.lua:1135 | %s: you earned %s /c%s%s%s. Open it from your Treasure Bag. | chat (if forced) / setting | notice |
| Core.lua:1167 | Your cat is now a | chat | notice |
| Core.lua:1185 | : the | chat (if forced) / setting | notice or log |
| Core.lua:1263 | Also in the %s: %d TapCoins. | chat (setting on) | log |
| Core.lua:1810 | Purchased | chat | notice |
| Core.lua:1844 | Your cat shows its %s pride: %s. | chat | notice |
| Core.lua:1893 | line | new | log |
| Core.lua:1897 | line | new | notice |
| Core.lua:2058 | Achievement earned: %s. Reward: %d TapCoins%s. | chat (setting on) | log |
| Core.lua:2060 | Achievement earned: %s. | chat (setting on) | log |
| Core.lua:2201 | All professions unlocked. | chat | notice |
| Core.lua:2212 | Test: every companion cat and Companion Stroll unlocked. | chat | notice |
| Core.lua:2230 | Skipped one hour of Adventure and professions. | chat | notice |
| Core.lua:2240 | Nothing to show yet. Notices from this session show here. | new | CHAT |
| Core.lua:2242 | The last %d notices: | new | CHAT |
| Core.lua:2243 | log[i] | new | CHAT |
| Core.lua:2255 | Cat locked. | chat | CHAT |
| Core.lua:2256 | Cat unlocked. Drag it to move it. | new | CHAT |
| Core.lua:2257 | Position reset. | chat | CHAT |
| Core.lua:2270 | TCF.SLASH_HELP | new | CHAT |
| Core.lua:2275 | Test mode ON: shortcuts are in Settings. | chat | CHAT |
| Core.lua:2281 | The game %s addons read your name. Name learned from your own messages: %s. Save | chat | CHAT |
| Core.lua:2286 | Level %d (%s), %s lifetime taps, %s TapCoins, %s/%s cosmetics. | new | CHAT |
| Core.lua:2292 | TCF.SLASH_HELP | new | CHAT |
| DevView.lua:395 | You asked %d seconds ago. You can ask again in %d seconds. | chat | CHAT |
| DevView.lua:538 | Developer key for this character: | chat | CHAT |
| Discord.lua:25 | Thanks for joining the TapCat Discord. %d Heroic Caches are in your Treasure Bag | chat | notice |
| Dungeons.lua:97 | Bosses still give TapCoins. | chat | notice |
| Dungeons.lua:175 | Boss defeated: +%d TapCoins. This run is finished. | chat (setting on) | log |
| Dungeons.lua:177 | %s defeated: +%d TapCoins. That was the last boss, so this run is finished. | chat (setting on) | log |
| Dungeons.lua:183 | Boss defeated: +%d TapCoins (%d boss%s this run).%s | chat (setting on) | log |
| Dyes.lua:248 | Brewed %d %s (you have %d). Apply dyes from the Appearance tab with the Dyes but | chat (setting on) | log |
| Dyes.lua:273 | New: %s. %s | chat | notice |
| Dyes.lua:355 | Dyed %s: %s%s. | chat | notice |
| Dyes.lua:366 | Washed the dye out of %s. | chat | notice |
| Enchanting.lua:351 | You learned the rank %d enchanting formulas. Open the Forge from the Gear page t | chat | notice |
| Enchanting.lua:506 | Enchanted your %s: %s (%s). | chat | notice |
| Enchanting.lua:616 | Disenchanted %s: %s. | chat | notice |
| Enchanting.lua:648 | Disenchanted %d %s of junk: %s. | chat | notice |
| Enchanting.lua:789 | %s reforged your item: %s. | chat | notice |
| Expeditions.lua:109 | Sent again: %s (back in %s). | new | notice |
| Expeditions.lua:111 | Your party set out: %s (back in %s). | chat | notice |
| Expeditions.lua:150 | %s failed. Your cats limped home with %d TapCoins%s. Stronger gear raises the od | chat | notice |
| Expeditions.lua:158 | %s succeeded. +%d TapCoins%s. | chat | notice |
| Expeditions.lua:210 | You called your party back from %s. Your cats came home with %d XP each. | chat | notice |
| Expeditions.lua:212 | You called your party back from %s. Your cats are home. | chat | notice |
| Expeditions.lua:339 | line | new | notice |
| Expeditions.lua:348 | Your party is back from %s. Open the Expeditions tab to claim the rewards. | chat (setting on) | notice |
| Faire.lua:860 | self:FaireSummary(out) | chat | notice |
| Faire.lua:983 | Sayge's Reading: | chat | notice |
| Faire.lua:1007 | Professor Paleo takes a look at your %s deck: a Heroic Cache, %s TapCoins, the t | chat | notice |
| Faire.lua:1031 | Professor Paleo re-deals your %s deck: a Heroic Cache, %d TapCoins and %d Faire  | chat | notice |
| Faire.lua:1109 | m | chat | notice |
| Faire.lua:1222 | self:FaireMilestoneText(res) | chat | notice |
| FaireBounties.lua:154 | A new Time-Lock Coffer arrived, so your waiting one opened itself (%s): +%s. | chat | notice |
| FaireBounties.lua:156 | Yebb Neblegear's Time-Lock Coffer (%s): +%s. | chat | notice |
| FaireBounties.lua:269 | Silas's Purse comes once a day, and today's was already given. Your computer's c | chat | notice |
| FaireBounties.lua:281 | Silas's Purse: +%s, %s, Yebb Neblegear's Time-Lock Coffer and a stamp on your Fa | chat | notice |
| FaireBounties.lua:313 | %s lapsed at the reset: a delivery is paid only when you claim it and hand the g | chat | notice |
| FaireBounties.lua:331 | %s: %s. +%s. | chat | notice |
| FaireBounties.lua:424 | Bounty rerolled (%s): %s is now %s. %s | chat | notice |
| FairePouches.lua:127 | %s: %s. | chat (if forced) / setting | notice or log |
| FairePouches.lua:246 | Silas Darkmoon traded %s old %s for %s.%s | chat | notice |
| FairePouches.lua:273 | Silas Darkmoon bundled %s old pouches into %s %s. They wait in your cats' Treasu | chat | notice |
| FairePouches.lua:314 | The Darkmoon Faire is in town. Silas Darkmoon gives you %s to welcome you: %d dr | chat | notice |
| FaireReveal.lua:884 | TCF:FaireSummary(list) | chat (setting on) | log |
| FaireTies.lua:30 | %s also pays %s for Sayge's Darkmoon Deck. | chat | notice |
| FaireTies.lua:49 | A Darkmoon Deck Box is waiting at Sayge's Table (Quests, Darkmoon Faire). It hol | chat | notice |
| Fishing.lua:107 | You caught Mr. Pinchy. His wish gives you | chat | notice |
| Fishing.lua:199 | Open the chests from your Treasure Bag. | new | notice |
| Gear.lua:411 | why | chat | notice |
| Gear.lua:413 | You need another copy of | chat | notice |
| Gear.lua:495 | Equipped your best gear: %d %s changed, +%d Power. | chat | notice |
| Gear.lua:498 | You're already wearing your best gear. | chat | notice |
| Gear.lua:615 | Sold %s%s for %s. | chat | notice |
| Gear.lua:633 | Sold %d %s of junk for %s. | chat | notice |
| Gear.lua:645 | : | chat (setting on) | log |
| Gear.lua:1442 | %d leftover test %s with no stats %s taken off your cats. You got %d TapCoins fo | chat (setting on) | log |
| GuildMarks.lua:399 | New companion: %s joins you from your guild. Every one of your cats can choose i | chat | notice |
| GuildMarks.lua:453 | Guild Supply Crate: | chat | notice |
| GuildMarks.lua:477 | Standing Order: your guild's board now holds one more work order. | chat | notice |
| HallOfRenown.lua:95 | %s, rank %d: %s | chat | notice |
| HallOfRenown.lua:238 | Gilded Tool: your hand tool shines gold on the spots page. Turn it off or on in  | chat | notice |
| HallOfRenown.lua:380 | Your %s cat reached %s Renown: %s joins you as a companion. Every one of your ca | chat | notice |
| HallOfRenown.lua:387 | Hall of Renown: your %s cat reached %s Renown and earned %s. | chat | notice |
| HallOfRenown.lua:432 | Hall of Renown: your cats reached %d Renown milestone%s already. See them in Pro | chat | notice |
| Leaderboard.lua:1292 | Leaderboard check: joined %s, realm %s (game says %s), you are %s | chat | CHAT |
| Leaderboard.lua:1294 | Sending to: %s. Players saved: %d. Heard %d leaderboard messages, kept %d. Last  | chat | CHAT |
| Leaderboard.lua:1300 | Rows from party messages: %d. Dropped: %s. | chat | CHAT |
| Mine.lua:465 | Your cat reached %s for the first time. Its %s TapCoins come when you make the % | chat | notice |
| Mine.lua:468 | Your cat reached %s for the first time%s. | chat | notice |
| Mine.lua:533 | Your %s pays the TapCoins for %s: +%s TapCoins. | chat | notice |
| Mine.lua:731 | Your cat opens the old chest %s. | chat | notice |
| Mine.lua:751 | Rare find in the mine: %s. It goes into your profession's best recipes and work  | chat | notice |
| MineCamp.lua:320 | say | chat | notice |
| MineCamp.lua:510 | Sent %s %s to your %s cat. | chat | notice |
| MineJournal.lua:578 | say | chat | notice |
| MineJournal.lua:593 | Your cat dug up a %s again. Your Journal has one, so it goes into the Bag as an  | chat (setting on) | log |
| MineJournal.lua:601 | Claim Journal: %s (%s %s, %d of 4). | chat (if forced) / setting | notice or log |
| MineJournal.lua:620 | A Wonder: the %s. It goes into your Claim Journal and stands in your camp%s. | chat | notice |
| MineJournal.lua:654 | A Lore page for your Claim Journal: %s. | chat | notice |
| MineLadder.lua:350 | %s Mastery %d: pick power +%s%% there.%s | chat (if forced) / setting | notice or log |
| MineStops.lua:189 | Your camp has grown into %s: %s. | chat | notice |
| MineTrade.lua:482 | Sold %s %s for %s Trade Gold. | chat | notice |
| MineTrade.lua:536 | Sold %s leftover mine goods for %s Trade Gold. | chat | notice |
| MineTrade.lua:777 | %s: building materials delivered. | chat | notice |
| MineUses.lua:120 | Your %s came from Crystal Vials, so they don't sell. Drink them instead. | chat | notice |
| MineUses.lua:124 | Your %s were made from mine goods, so they don't sell. Pack them in the satchel  | chat | notice |
| MineUses.lua:230 | line | chat (setting on) | log |
| Monument.lua:173 | The Monument rises to tier %d%s. Every cat now earns %d%% more Trade Gold.%s | chat | notice |
| Monument.lua:177 | Your cat's statue is now a %s. | chat | notice |
| Monument.lua:218 | Poured %s Trade Gold into the Monument. | chat | notice |
| News.lua:298 | Version <version> is out. <highlight> Type /tcf news ... (once per version) | new | CHAT |
| PartyExpeditions.lua:382 | You invited your group: %s. Waiting for answers. | chat | notice |
| PartyExpeditions.lua:392 | You called off the party expedition invite. | chat | notice |
| PartyExpeditions.lua:457 | Your party expedition set out: %s with %s (back in %s, %d%% chance). | chat | notice |
| PartyExpeditions.lua:494 | You joined %s's party expedition with your %s cat%s. It starts when %s sends it  | chat | notice |
| PartyExpeditions.lua:627 | %s's party expedition set out without you (it takes %d players at most). | chat | notice |
| PartyExpeditions.lua:639 | %s's party expedition set out late, and your cats had already gone elsewhere. | chat | notice |
| PartyExpeditions.lua:649 | Your party expedition set out: %s with %s (back in %s, %d%% chance). | chat | notice |
| PartyExpeditions.lua:658 | %s called off the party expedition. | chat | notice |
| PartyExpeditions.lua:732 | Your party expedition to %s failed. Your cats came home with %d TapCoins%s. More | chat | notice |
| PartyExpeditions.lua:741 | Your party expedition to %s succeeded. +%d TapCoins%s. | chat | notice |
| PartyExpeditions.lua:797 | You called your cats back from the party expedition to %s. They came home%s. The | chat | notice |
| PartyExpeditions.lua:824 | err | chat | notice (why) |
| PartyExpeditions.lua:918 | Your party expedition is back from %s. Open the Expeditions tab to claim the rew | chat (setting on) | notice |
| PartyExpeditions.lua:937 | The party expedition invite from %s ran out. | chat (setting on) | log |
| PartyExpeditions.lua:941 | %s's party expedition didn't start. | chat | notice |
| PartyExpeditions.lua:976 | Your group couldn't get your messages for a few minutes, so the party expedition | chat | notice |
| PartyExpeditions.lua:982 | err | chat | notice (why) |
| PartyExpeditions.lua:989 | Nobody joined your party expedition. Group members need the newest TapCatForever | chat | notice |
| PartyExpeditions.lua:991 | Nobody joined your party expedition. | chat | notice |
| ProfDepth.lua:86 | You got %s Renown points back for shop perks that are no longer in the game. | chat | notice |
| ProfDepth.lua:112 | You are now a %s specialist. %s | chat | notice |
| ProfDepth.lua:156 | You made %d %s. Next one in %d hours. | chat | notice |
| ProfDepth.lua:190 | %s: you are now %s. | chat | notice |
| ProfDepth.lua:382 | Delivered %s. %s more to finish the order. | chat | notice |
| ProfDepth.lua:394 | Order filled: %s, +%d reputation%s. | chat | notice |
| ProfDepth.lua:475 | %s, rank %d: %s | chat | notice |
| ProfDepth.lua:496 | New title: %s. Click your cat's title in the window to show it. | chat | notice |
| Professions.lua:705 | Your %s cat%s can now learn %s in the Professions tab. | chat | notice |
| Professions.lua:1140 | Something is wrong at your %s spot. It is giving far too much. Better be quick. | chat | notice |
| Professions.lua:1153 | Your %s spot is back to normal. While it lasted it paid %s Trade Gold and %d %s. | chat (if forced) / setting | notice or log |
| Professions.lua:1156 | Your %s spot is back to normal. | chat (if forced) / setting | notice or log |
| Professions.lua:1245 | %s the %s (%s: %s) now works %s for you. | chat | notice |
| Professions.lua:1247 | A %s now works %s for you. | chat | notice |
| Professions.lua:1382 | n | chat | notice |
| Professions.lua:1477 | Your %s sold its business for %s Renown (+%s%% profits forever) and %d TapCoins. | chat | notice |
| Professions.lua:1750 | . | chat | notice |
| Professions.lua:1753 | Brewed %d %s (%d %s, in your bag's Herbs tab)%s. | chat | notice |
| Professions.lua:1757 | Crafted %d x %s (in %s)%s. | chat | notice |
| Professions.lua:1785 | Brewed %s (you have %d). Drink it from Crafting. | chat (setting on) | log |
| Professions.lua:1801 | Masterwork. You made %s. | chat | notice |
| Professions.lua:1808 | Wear your new | chat | notice |
| Provisions.lua:247 | Your cats go without a %s this time. %s | chat | notice |
| Provisions.lua:407 | Field haul (%s): %s. | new | notice |
| Provisions.lua:422 | Your Hearty Picnic kept the party cheerful: +%d XP for each cat. | chat | notice |
| Provisions.lua:432 | Your Lucky Charm Sack's extra chest roll came up empty this time. | chat | notice |
| Provisions.lua:459 | Your cats will go without a %s. %s | chat | notice |
| Provisions.lua:491 | The party expedition didn't set out, so the %s went back into your cats' bags. | chat | notice |
| Provisions.lua:538 | Your Hearty Picnic kept the party cheerful: +%d XP for each cat. | chat | notice |
| Provisions.lua:551 | Your Lucky Charm Sack's extra chest roll came up empty this time. | chat | notice |
| Quests.lua:448 | This week's quest: %s. %s It pays %s TapCoins, an Adventurer's Strongbox and %s  | chat | notice |
| Quests.lua:598 | Quest complete: %s. +%s TapCoins%s. | chat | notice |
| RealBosses.lua:248 | TapCat real boss kills this session (newest first): | chat (debug) | CHAT |
| RealBosses.lua:249 | (variable) | chat (debug) | CHAT |
| RealDungeons.lua:331 | You completed %s. This cat already has the whole %s set. | chat | notice |
| RealDungeons.lua:340 | You defeated %s: %s | chat | notice |
| RealDungeons.lua:347 | You completed %s: %s | chat | notice |
| Satchel.lua:183 | Your satchel has a new %s, for all your cats. | chat | notice |
| Satchel.lua:251 | Made %d %s (you have %s). Pack it in the satchel on the Adventure page. | chat (setting on) | log |
| TreasureBag.lua:217 | msg | chat (setting on) | log |
| TreasureBag.lua:219 | Opened %d chests. Everything is already yours: the Haul shows it all and the bes | chat | notice |
| UI.lua:414 | You need | chat | notice |
| UI.lua:1101 | : | chat | notice |
| UI_Adventure.lua:531 | TapCat enemy %d: %s (display %s) %s: %s | chat (debug) | CHAT |
| UI_AdventureInfo.lua:126 | why | chat | notice (why) |
| UI_AdventureInfo.lua:146 | why | chat | notice (why) |
| UI_Casino.lua:298 | why | chat | notice (why) |
| UI_Commissions.lua:87 | why | chat | notice (why) |
| UI_Commissions.lua:141 | why | chat | notice (why) |
| UI_Commissions.lua:181 | why | chat | notice (why) |
| UI_Commissions.lua:219 | why | chat | notice (why) |
| UI_Commissions.lua:256 | why | chat | notice (why) |
| UI_CompanionTreats.lua:122 | why | chat | notice (why) |
| UI_CompanionTreats.lua:218 | why | chat | notice (why) |
| UI_CompanionTreats.lua:238 | what | chat | notice (why) |
| UI_CompanionTreats.lua:284 | why | chat | notice (why) |
| UI_CompanionTreats.lua:302 | why | chat | notice (why) |
| UI_Companions.lua:48 | No walking companion right now. | chat | CHAT |
| UI_Companions.lua:59 | Companion room %.2f, width %.1f, nudge %d. | chat | CHAT |
| UI_Companions.lua:643 | No walking companion right now. | chat | CHAT |
| UI_Companions.lua:645 | Companion camera: %d fresh model frames so far (%d because the camera moved). La | chat | CHAT |
| UI_Companions.lua:651 | This game doesn't report anything about the companion's camera. | chat | CHAT |
| UI_Companions.lua:654 | %s: now %s, when set %s%s | chat | CHAT |
| UI_Companions.lua:657 | (the starting camera isn't noted yet: the model is still loading) | chat | CHAT |
| UI_Companions.lua:899 | why | chat | notice (why) |
| UI_Companions.lua:931 | why | chat | notice (why) |
| UI_DeathRoll.lua:81 | err | chat | notice (why) |
| UI_Dyes.lua:136 | why | chat | notice (why) |
| UI_Dyes.lua:148 | why | chat | notice (why) |
| UI_Dyes.lua:172 | why | chat | notice (why) |
| UI_Enchanting.lua:53 | text | chat | notice |
| UI_Enchanting.lua:137 | why | chat | notice (why) |
| UI_Enchanting.lua:171 | why | chat | notice (why) |
| UI_Enchanting.lua:179 | why | chat | notice (why) |
| UI_Enchanting.lua:214 | No junk to disenchant right now. | chat | notice |
| UI_Expeditions.lua:48 | why | chat | notice (why) |
| UI_Expeditions.lua:67 | why | chat | notice (why) |
| UI_Expeditions.lua:95 | why | chat | notice (why) |
| UI_Expeditions.lua:175 | why | chat | notice (why) |
| UI_Faire.lua:425 | That costs %s. You have %s. | chat | notice |
| UI_Faire.lua:443 | Sayge reads your cards once a day. Come back tomorrow. | chat | notice |
| UI_Faire.lua:447 | You have no Darkmoon Deck Box to open. The punch card's 6th stamp gives one, and | chat | notice |
| UI_Faire.lua:596 | %s started for your %s cat: %s for %s. | chat | notice |
| UI_Faire.lua:598 | That Fortune is already running 8 hours ahead. Start it again later. | chat | notice |
| UI_Faire.lua:600 | Nothing banked of that Fortune for this cat yet. Common cards from Sayge's deck  | chat | notice |
| UI_Faire.lua:872 | %s costs %d Faire Tokens. You have %s. | chat | notice |
| UI_Faire.lua:903 | %s costs %d Faire Tokens. You have %s. | chat | notice |
| UI_Faire.lua:938 | The %s card back costs %d Faire Tokens. You have %s. | chat | notice |
| UI_FaireBounties.lua:63 | WHY[why] | chat | notice (why) |
| UI_FaireBounties.lua:239 | You have no Darkmoon Deck Box to open. | chat | notice |
| UI_FaireBounties.lua:463 | why | chat | notice (why) |
| UI_FairePouches.lua:170 | A draw costs %d Prize Tickets. | chat | notice |
| UI_Gear.lua:306 | No junk to sell right now. | chat | notice |
| UI_HallOfRenown.lua:59 | why | chat | notice (why) |
| UI_Leaderboard.lua:269 | Leaderboard error: | chat | CHAT |
| UI_Monument.lua:101 | msg | chat | notice (why) |
| UI_Monument.lua:244 | Monument error: | chat | CHAT |
| UI_PartyExpeditions.lua:42 | why | chat | notice (why) |
| UI_PartyExpeditions.lua:86 | err | chat | notice (why) |
| UI_PartyExpeditions.lua:185 | err | chat | notice (why) |
| UI_Professions.lua:82 | The Professions page hit a problem: | chat | CHAT |
| UI_Professions.lua:1485 | why | chat (setting on) | notice (why) |
| UI_Professions.lua:1752 | Shift-click to sell everything you bought with Trade Gold for Renown. | chat | notice |
| UI_Professions.lua:1787 | why | chat (setting on) | notice (why) |
| UI_Professions.lua:1839 | why | chat (setting on) | notice (why) |
| UI_Professions.lua:1860 | why | chat (setting on) | notice (why) |
| UI_Professions.lua:1876 | why | chat (setting on) | notice (why) |
| UI_Professions.lua:1884 | why | chat (setting on) | notice (why) |
| UI_Professions.lua:2087 | why | chat (setting on) | notice (why) |
| UI_Quartermaster.lua:110 | %s costs %s. Click Buy again to buy it. | chat | notice |
| UI_Quartermaster.lua:115 | why | chat | notice (why) |
| UI_Satchel.lua:100 | Shift-click to open the %s for %s TapCoins. | chat | notice |
| UI_Satchel.lua:104 | why | chat | notice (why) |
| UI_Satchel.lua:109 | dish | chat | notice |
| Workshop.lua:96 | Rare find: %s. It goes into your profession's best recipes and work orders. | chat | notice |
| Workshop.lua:151 | Your combo ended at %d. | chat (setting on) | log |
| Workshop.lua:165 | The stash got away this time. | chat (setting on) | log |
| Workshop.lua:169 | You stayed hidden. Your %s work twice as fast for a minute. | chat | notice |
| Workshop.lua:197 | txt | chat | notice |
| Workshop.lua:224 | You grabbed the stash: %s and %d %s. | chat | notice |
| Workshop.lua:231 | The patrol spotted you. Maybe next time. | chat (setting on) | log |
| Workshop.lua:316 | %s, your %s at %s, reached level %d. | chat (setting on) | log |

Gone or rewritten:
- Compendium.lua:1017 (chat): /tapcat - open window / bag / mine / companions / compendium / news / top / feed
- Core.lua:1857 (chat (setting on)): Daily treat: +%d TapCoins (streak: %d day%s).
- Core.lua:2204 (chat): Cat unlocked - drag to move.
- Core.lua:2218 (chat): /tapcat - open window / bag / mine / companions / welcome / show / hide / toggle
- Core.lua:2234 (chat): Level %d (%s), %s lifetime taps, %s TapCoins, %d/%d cosmetics.
- Core.lua:2237 (chat): /tapcat - open window / bag / mine / companions / welcome / show / hide / toggle
- Fishing.lua:195 (chat (setting on)): While you were away your fishing buddy found
- Professions.lua:1368 (chat (setting on)): While you were away your professions earned %s Trade Gold.
- Provisions.lua:402 (chat): Field haul for your %s (%s): %s.
- TreasureBag.lua:183 (chat (debug)): s, msg

# 2.0: TapCat Discord giveaways

> "make the bot more active on discord. host giveaways that we can like honor next patch with an item set or some
> shit, or like a special title or something idk, or tapcat coins to their wow character name i feel like we could
> do that automatically and have it tracked right?"

Yes. The addon has no internet, so a prize is honored in the next patch, automatically and tracked:

1. **The bot** (the Claude session that posts to the TapCat Discord) runs a giveaway, asks the winner for their
   character name and realm and whether they may be listed publicly, and adds one line to
   `giveaways/winners.json` on a branch it pushes (format and rules: `giveaways/README.md`).
2. **The release** merges that branch and runs `python3 tools/make_gifts.py`. It checks the file and fails loudly
   on anything wrong (an unknown prize or key, a duplicate id, an empty name or realm, a name with anything but
   letters and one space, a date not written YYYY-MM-DD, TapCoins outside 1 to 100,000, an unknown field, a note
   with an exclamation mark, a long dash, an emoji, punctuation at its end or the winner's name in it), then writes
   `GiftsData.lua` with hashes only. The release workflow runs `make_gifts.py --check` and stops if
   `GiftsData.lua` is out of date, and `tools/tests/test_gifts.py` checks the same.
3. **The addon** (`Gifts.lua`) gives each prize once, the first time that character logs in with the new version.

## The prizes

| prize key | what it gives |
|---|---|
| `coins` + `amount` | 1 to 100,000 TapCoins |
| `title_luckypaw` | the title "the Lucky Paw" |
| `title_discordchampion` | the title "Discord Champion" |
| `set_discord` | the TapCat Discord Party set, all six pieces, for every cat on the account |

- **TapCoins** go through `TCF:AddCoins`, so they count in "TapCoins earned" (the Pocket Change / Fat Coin Purse /
  Goblin Tycoon achievements); nothing that scales reads that number (checked: only the achievements, the stats
  line and the Faire's payout summary do). They are also kept apart in `db.giftCoins`, and `TCF.giftPaying` is
  true while a gift pays, for anything later that needs to leave them out.
- **The titles** are in the title picker in their own group, "TapCat Discord", shown greyed with "Win a TapCat
  Discord giveaway." until earned (`Titles.lua`, `TCF.GIFT_TITLE_LIST`).
- **The set** is the TapCat Discord Party set (`tools/sets/tapcat_discord.py`, `Sets/TapCatDiscord.lua`): Discord
  blurple with party pink, yellow and mint. Paw Party Hat (a tilted cone with paw prints, a frilly collar and a pink
  pom-pom shedding confetti), Party Host's Vest (pink bow tie, a round paw badge that glows), Streamer Cape
  (confetti print, curly streamers on the hem), Paw Party Popper (streamers keep popping out, confetti flies),
  Kitty Balloon (a cat-head balloon bobbing on its string) and Discord Confetti (an aura of falling confetti and
  little paw chat bubbles). Same pipeline as the other animated sets (`tools/setlib.py`),
  inside the animation budget (32 power-of-two TGAs: 26 drawings and 6 small fallbacks for the old pixel cat). It is only ever given by a giveaway: no Adventure boss, chest, shop or Faire
  holds it. The Compendium says "Win a TapCat Discord giveaway" (`CosmeticSets.lua`), the Item Sets list tags it
  "Giveaway" / "Discord" (`ItemSets.lua`), and setlib passes `gift = true` through.
  Like a hidden tier's skins, its pieces count toward a cat's collection only once that cat has them (Core.lua
  `CountOwned`, the Compendium's item list), so Completionist ("Own every cosmetic on one cat") stays in reach
  for players who never win a giveaway.

## What the player sees

- One notice on screen: "A gift from the TapCat Discord: Weekly paw giveaway. 25,000 TapCoins." (two or more:
  "2 gifts from the TapCat Discord: 25,000 TapCoins and New title: the Lucky Paw.")
- A line on the Welcome back card when that card is due at this login ("A gift from the TapCat Discord: ...").
- A small card over the window, in the window's look (a child of the window like the Welcome back card, scaled
  for the full and compact window, a blurple band under the title): "A gift from the TapCat Discord", the
  giveaway's name, one row per prize, and the cat wearing the set for a set prize. Buttons: "Wear the set" or
  "Show this title", and OK. It shows at once if the window is open, else the next time it opens, after the
  Welcome back card, What's new, the Discord invite or the welcome tour. Closed once, it doesn't come back.
- `/tcf giftname` says the name and realm the addon looks for ("For TapCat Discord giveaways this character is
  Pawsley on Whisker Vale."), so a winner can tell the bot exactly what to write.

## How a winner is matched (and tracked)

- `GiftsData.lua` holds, per winner, `k` = keyHash("name-realm") and `n` = keyHash("name"): the name in lower case
  with its spaces removed, the realm in lower case without spaces, hyphens or apostrophes. keyHash is Core.lua's
  32-bit djb2 (the developer check uses the same). Both sides lower A-Z and Latin-1's accented capitals byte for
  byte (not with the locale's own rules), so "Élodie", "élodie" and "ÉLODIE" are one name in Python and in the
  game; the tool also composes a decomposed accent (NFC) and drops typographic apostrophes from a
  realm ("Kel’Thuzad"). No name is written into the addon.
- The addon reads the realm from GetNormalizedRealmName, GetRealmName and the realm on our own messages. It
  matches by exactly one name: the name the game puts on our own messages when it has come in (Party.lua
  `TCF.LearnSelf`; it checks again then, and 20 and 90 seconds after login), else UnitName, joined with the second
  part UnitFullName gives when that isn't a realm (WoW: Forever gives the first word of a two-word name in
  UnitName and the second where the realm goes). One name, so "Sir Whiskers" can never also take the gift of a
  character called Sir.
- With a realm, only `k` counts: the same name on another realm gets nothing. **When the game won't tell the
  addon any realm** (WoW: Forever can answer ""), it falls back to `n`, the name alone; then a character with
  the same name on another realm could get that gift too. That is the price of working at all on such a client.
- Given once: `db.giftsGiven[id]` (the account, so no other character, not even one with the same name on another
  realm, can take it again) and `charData.gifts[id]` (the character's own). "Reset everything" keeps
  `giftsGiven` (Core.lua). A title or set the account was given comes back quietly if it goes missing (an older
  version dropping unknown cosmetics, or "Reset your cats").

## Privacy

- In the addon: hashes only. They hide a name from a casual look, not from someone who wants to guess it (names
  are short, and a 32-bit hash can be guessed by trying names).
- **`giveaways/winners.json` is in the public repository and holds the names in clear.** Anyone can read who won.
  So the bot should only record a winner who agreed to have their character name and realm posted (ask when
  they claim: "Your character name and realm will be listed in the TapCat repository so the next patch can give
  you the prize. OK?"), and never put a name in an `id` or `note` (the tool refuses that, since those show in game).
- The packaged addon leaves `giveaways/` out (`.pkgmeta`), so the names don't ship to every player either.

## What the bot must do

See `giveaways/README.md`. In short: one object per winner at the end of the list, a new unique `id`, the
character and realm as shown in game, `prize` with `amount` or `key`, a plain `note`; run
`python3 tools/make_gifts.py --winners giveaways/winners.json --out /tmp/GiftsData.lua` before pushing; push only
`winners.json` on a branch; never edit or remove a winner that already shipped.

## Release steps

`python3 tools/make_gifts.py` with `make_news.py` and `make_patch_notes.py` (README.md's release line). The
release workflow's first step is `python3 tools/make_gifts.py --check`.

## For the developer

- Files: `Gifts.lua`, `GiftsData.lua` (generated, last in the TOC after WelcomeBack.lua so its login runs after
  the Welcome back catch-up), `tools/make_gifts.py`, `giveaways/winners.json` (starts as `[]`),
  `giveaways/README.md`, `tools/sets/tapcat_discord.py` and its art, `Sets/TapCatDiscord.lua`.
  Small changes: `CosmeticSets.lua` and `ItemSets.lua` (the giveaway set's lines, tag and tooltip), `Titles.lua`
  (the group), `Core.lua` (a reset keeps `giftsGiven`), `tools/setlib.py` (`gift`), `.pkgmeta`, the release workflow.
- Test boosts ("TapCat Discord"): a gift of 25,000 TapCoins, of each title and of the set for the character you
  play (made on the spot from its own name and realm), forget given gifts, take the titles and set away.
- Tests: `tools/tests/test_gifts.py` (the tool's hash and every refusal, no names written, the real file empty and
  up to date; giving once, a relog, another realm, the wrong realm, no realm, the character's own record, a
  reset; two-word and hidden names; the set on all nine cats and its restore; the Compendium and Item Sets; the
  titles' group; the card after the Welcome back card, its text and buttons, the Welcome back line; the boosts).
  The example winners are made up and live only in `tools/tests/fixtures/winners_example.json`.
  `test_title_picker.py` lists the new group, `test_art_sets.py` leaves the giveaway set out of its dungeon count.

## Player line for the 2.0 notes

- TapCat Discord giveaways: win one on the TapCat Discord and the next update gives your prize the first time you
  log in on that character, with a little card to say so. Prizes are TapCoins, two new titles (the Lucky Paw and
  Discord Champion) or the animated TapCat Discord Party set for all your cats. Type /tcf giftname to see the name
  and realm to give when you win.

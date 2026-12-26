# TapCat Discord giveaways: winners.json

The addon has no internet, so a giveaway won on the TapCat Discord is honored in the next patch:

1. The TapCat Discord bot adds the winner to `giveaways/winners.json` (this folder) and pushes it on a branch.
2. At release, `python3 tools/make_gifts.py` checks the file and writes `GiftsData.lua`, with only hashes
   of the winners' names, never the names.
3. The next time that character logs in with the new version, the addon gives the prize once, with a
   notice, a line on the Welcome back card and a small card in the window.

`notes/2.0/giveaways.md` has the whole story. This page is what the bot needs.

## The file

A JSON list. Each winner is one object, added at the end. Never change or remove a winner that has
shipped in a release: the addon keeps what it gave by `id`.

```json
[
  {
    "id": "2026-12-27-weekly",
    "date": "2026-12-27",
    "character": "Pawsley",
    "realm": "Whisker Vale",
    "prize": "coins",
    "amount": 25000,
    "note": "Weekly paw giveaway"
  },
  {
    "id": "2027-01-01-newyear",
    "date": "2027-01-01",
    "character": "Pawsley",
    "realm": "Whisker Vale",
    "prize": "title",
    "key": "title_luckypaw",
    "note": "New year raffle"
  },
  {
    "id": "2027-01-03-birthday",
    "date": "2027-01-03",
    "character": "Sir Whiskers",
    "realm": "Whisker Vale",
    "prize": "set",
    "key": "set_discord",
    "note": "Server birthday giveaway"
  }
]
```

(Those winners are made up. The real file starts as `[]`.)

| Field | What to write |
|---|---|
| `id` | Unique for every winner, forever: the date and the giveaway, like `2026-12-27-weekly`. Letters, digits, `.`, `_` and `-` only, at most 64. Two winners of one giveaway get two ids (`2026-12-27-weekly-1`, `-2`). Never put the winner's name in it. |
| `date` | The day the giveaway was drawn, written `YYYY-MM-DD` (`2026-12-27`). |
| `character` | The winner's character name exactly as it shows in game, accents and the space of a two-word name included (`Sir Whiskers`, `Élodie`). Letters and that one space only. Capitals don't matter. No realm here. |
| `realm` | The realm exactly as it shows in game (`Whisker Vale`). Spaces, hyphens and apostrophes don't matter. |
| `prize` | `coins`, `title` or `set`. |
| `amount` | For `coins` only: a whole number of TapCoins from 1 to 100,000. |
| `key` | For `title` and `set` only: one of the prize keys below. A character gets each title and the set once: don't give the same one to the same character again. |
| `note` | The giveaway's name as players see it on the card: `Weekly paw giveaway`. At most 48 letters, plain and friendly, no exclamation marks, no long dashes, no emoji, no `|`, `\` or `"`, no full stop or other punctuation at the end (the addon adds one), and not the winner's name. |

Prize keys:

| prize | key | What the winner gets |
|---|---|---|
| `coins` | (none, use `amount`) | That many TapCoins, up to 100,000 |
| `title` | `title_luckypaw` | The title "the Lucky Paw" |
| `title` | `title_discordchampion` | The title "Discord Champion" |
| `set` | `set_discord` | The TapCat Discord Party set (6 animated cosmetic pieces) for all of the winner's cats |

Nothing else is accepted: an unknown field, prize or key, a duplicate id, an empty name or realm, a name
with a digit or symbol, a bad date or a bad amount stops `tools/make_gifts.py` with a list of every problem,
so the release can't ship a broken file.
Check your change before you push it:

    python3 tools/make_gifts.py --winners giveaways/winners.json --out /tmp/GiftsData.lua

## Names and privacy

This repository is public, and so is this file: anyone can read the character names in it. The addon
itself only ever holds hashes of them. Only record a winner whose player agreed to have their character
name posted (ask when they claim the prize, for example "Your character name and realm will be listed in
the TapCat repository so the next patch can give you the prize. OK?"). A winner who says no can still get
the prize another way, or not at all; don't add them here.

The prize goes to one character on one realm. Best: ask the winner to type `/tcf giftname` in game and
copy the name and realm it shows ("For TapCat Discord giveaways this character is Pawsley on Whisker Vale."):
that is exactly what the addon looks for. On a client that doesn't tell addons the realm, it says so; then
write the realm they see in game, and the addon matches that character by name alone.

## What the bot does, step by step

1. Draw the winner on Discord and ask them for their character name and realm, and whether it may be
   listed in the public repository.
2. Add one object at the end of `giveaways/winners.json` with a new `id`.
3. Run the check above. Fix anything it lists.
4. Commit only that file on a branch (for example `giveaways/2026-12-27-weekly`) and push it. Don't
   change `GiftsData.lua` yourself: the release makes it.
5. Tell the winner it comes with the next TapCatForever update, the next time they log in on that character.

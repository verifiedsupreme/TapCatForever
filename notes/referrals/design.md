# Cat family (invite your friends)

Code: `Referrals.lua` (rules, messages, saved data, test boosts), `UI_Referrals.lua` (banner, Cat family view,
the one-time TapCoins card). Hooks: `Core.lua` TCF:Tap (XP and TapCoin multipliers), `UI.lua` HUD cat tooltip,
`Party.lua` party cat tooltip, `UI_Leaderboard.lua` (Cat family button and the view over the page),
`UI_DeathRoll.lua` (the banner), `Titles.lua` (the "Cat family" title group). Tests: `tools/tests/test_referrals.py`.

## How a player uses it

1. Ask a friend to install TapCat and type /reload.
2. The friend opens Cat family (the banner at the top of the party games, or the Cat family button on the
   Leaderboard tab) and types your name in "Who invited you". Add -Realm for another realm.
3. Group up once (party, raid or instance group), both with TapCat running. Both clients save the link with the
   realm time, both get the one-time TapCoins and a small card says so.

A name can be changed while it is still waiting (a typo). Once confirmed it stays. A name typed without a realm
also matches a player of that name from another (connected) realm in the group; the real realm is saved when
confirmed. Names with spaces work (keys drop spaces and case).

## Numbers (all in `TCF.REF` at the top of Referrals.lua)

| Key | Value | What |
|---|---|---|
| GRANT_MINUTES | 30 | one-time TapCoins = this many minutes of the player's own TapCoin income |
| GRANT_FLOOR | 500 | never less (new players, or under INCOME_MIN_MINUTES measured) |
| GRANT_CAP | 10,000 | never more |
| XP_BONUS | 0.10 | +10% cat XP from tapping while grouped with family (addon running) |
| L1 | 0.01 | +1% own tap TapCoins per confirmed invite |
| L2 | 0.0025 | +0.25% per invite of your invites |
| L3 | 0.0005 | +0.05% per invite one level further |
| BONUS_CAP | 0.10 | the whole bonus at most +10% |
| L2_PER_MAX | 40 | one invite counts at most 40 of their invites |
| L3_PER_MAX | 400 | and at most 400 at level 3 |
| UPLINE | 5 | levels shown above you |
| ACH | 1 (100 coins), 5 (500 coins) | First Invite, Five Invites |
| TITLE, TITLE_AT | Head of the Family, 10 | title for 10 confirmed invites |
| INCOME_HOURS | 6 | the income meter keeps 6 hours of play (10-minute buckets) |
| INCOME_MIN_MINUTES | 20 | minutes measured before the meter counts |
| INCOME_MINUTE_CAP | 2,000 | one minute adds at most this to the meter |
| MAX_DOWN | 500 | invites kept per account |
| MAX_LINKS, MAX_COUNTS | 5,000 each | the passed-on tree per realm |
| ASK_GAP | 20 s | F1 while the one named is in the group (120 s after 15 tries) |
| HELLO_GAP, HELLO_AGAIN | 20 s, 300 s | family hello (F3) |
| SEND_GAP, SEND_BUDGET, SEND_WINDOW | 3 s, 20, 600 s | the tree's own sends |
| RELAY_GAP, RELAY_JITTER, RELAY_BATCH, FIRST_DELAY | 600 s, 120 s, 3, 60 s | relay rhythm |
| READ_BUDGET | 300 / min | tree messages read |
| SENDER_MSGS, SENDER_WINDOW | 30 / 600 s | tree messages read from one sender |
| SENDER_ADDS, SENDER_ADD_WINDOW | 30 / 3600 s | new second-hand links from one sender |
| SKEW | 600 s | times this far in the future are refused |

Example: 4 invites who have 4 invites between them, who have 2: 4% + 1% + 0.1% = +5.1%.

## Where the bonuses apply

- Cat family bonus: `Core.lua` TCF:Tap, `db.coinFrac += COINS_PER_TAP * partyMult * TCF:RefCoinMult()`. Only TapCoins
  from tapping, the player's own; nothing moves between players. The TapCoins-per-second tap cap still applies.
  Shown in the HUD cat's tooltip and in the Cat family view with the breakdown.
- More XP together: `Core.lua` TCF:Tap cat XP `* TCF:RefXPMult()` (1.10 while a confirmed family member, or one of
  their characters recognised by account id, is in the group with the addon running). Shown in the HUD tooltip
  next to the party bonus, the party cat tooltip, and the Cat family view ("Now, with ...").
- One-time TapCoins: AddCoins (counts toward TapCoins earned).

## Messages (prefix TapCatFvr)

Group only (PARTY, RAID, INSTANCE_CHAT), no opt-in needed:

- `F1;1;<referrer Name-Realm>;<acct>` the referred names the referrer. Sent only while the named player is a
  known addon user in the group.
- `F2;1;<referred Name-Realm>;<time>;<acct>` the referrer agrees. Re-sent (no new grant) when asked again.
- `F3;1;<acct>;<d1>;<d2>;<Name-Realm>,...` family hello: account id, confirmed invites, level 2 count, up to 4
  names above. Updates the counts of a direct invite and the chain above the one who invited you.

Relayed on the leaderboard's routes (hidden channel, guild, group), only with the leaderboard opt-in:

- `F5;<referrer>;<referred>;<time>` a link (time 0: named, not confirmed, accepted only from the referred).
- `F6;<Name-Realm>;<d1>;<d2>;<time>` a player's counts.

Stored in `TapCatForeverDB.catFamily[realm] = { l = links, c = counts }`, no time-based expiry. Direct news (from
one of the two players, or the player whose counts they are) beats second-hand news; the first confirmed time
stands. A full store keeps what it has; a direct link only takes the place of a waiting claim.

Older versions read only their own message letters (Party H1/U1/K1/N1, Leaderboard L1/L2/R1/X1, DevView Q1/A1,
DeathRoll D0-D4, RPS R1-R7, party expeditions G1-G5), so the F letters are skipped there.

Saved (account-wide): `TapCatForeverDB.ref = { acct, up, down, own, card, bannerDay, inc }` (see the header of
Referrals.lua).

## Cheating limits

- Yourself or your alts: refused when typed (every character in the account's save, the leaderboard's shared
  characters, the names the account learned), and the confirmation needs two clients online in one group at once.
- Loops: a player can't name anyone below them (a confirmed invite, or anyone below one in the tree they know),
  and a referrer refuses an F1 from anyone in their own upline.
- One referrer per account; the same account (account id) on another character gets the first answer, no new grant.
- Level 1 (the biggest part) is only what this client confirmed itself in a group. Levels 2 and 3 are counts the
  invites report (F3 in a group, F6 relayed), each bounded per invite (40, 400) and the whole bonus capped at +10%.
- Spoofed agrees: F2 is only accepted from the player we named, naming us, in a group channel. F1 must name us.
- Floods: per-sender read limits on both kinds; per-sender limit on new second-hand links; a send budget.

## What can't be stopped

- Two real accounts (or two machines) grouped together can confirm each other. That is how a real invite looks.
  The reward is bounded: one grant (max 10,000), +10% XP while grouped, and at most +1% per account invited.
- A modified client can report made-up level 2 and 3 counts. Each invite's report is capped (40 / 400) and the
  whole bonus is capped at +10%, so the most a fake tree adds is the cap.
- A modified client can say anything about itself; account ids are random and self-reported (they only stop
  honest double grants). Someone who copies a family member's account id from a group message is taken for that
  member's other character: they get no TapCoins from it, only the +10% XP while grouped with you.
- Relayed links and counts can't be checked by a third player; they only feed views and the capped counts.

## Banner for other games

One line adds the banner to a game's view (shows and hides itself, x hides it until tomorrow):

    TCF.UI.InviteBanner(view):SetPoint("TOP", view, "TOP", 0, -4)

Set `banner.onSync = function(shown) ... end` to move what sits under it, or hide the holder while something
else uses the spot. Death roll and Rock paper scissors have it now (UI_DeathRoll.lua): it sits in the How to play
box's place and shows between games while that box is closed, so nothing moves over the cats.

## Test boosts (test mode, "Cat family" group)

A family (an upline of 5, 4 invites with their own, 2 waiting), confirm the waiting invite now, one more confirmed
invite, a family member in your group (more XP), start the Cat family over.

## Player line for the patch notes

Cat family: invite your friends. Have a friend install TapCat, open Cat family and type your name, then group up
once. You both get TapCoins, you get 10% more cat XP while you play together, and every invite adds a little to
your own TapCoins from tapping (up to 10%). See everyone you invited, and who invited you, on the Leaderboard tab.

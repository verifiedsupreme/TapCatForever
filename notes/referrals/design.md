# Cat family (invite your friends)

Code: `Referrals.lua` (rules, messages, saved data, test boosts), `UI_Referrals.lua` (banner, Cat family view,
the one-time TapCoins card). Hooks: `Core.lua` TCF:Tap (XP and TapCoin multipliers), `UI.lua` HUD cat tooltip,
`Party.lua` party cat tooltip, `UI_Leaderboard.lua` (Cat family button and the view over the page),
`UI_Casino.lua` (the Party Games strip, from feat/party-games) and `UI_PartyExpeditions.lua` (the banner), `Titles.lua` (the "Cat family" title group). Tests: `tools/tests/test_referrals.py`.

## How a player uses it

1. Ask a friend to install TapCat and type /reload.
2. The friend opens Cat family (the banner at the top of the party games, or the Cat family button on the
   Leaderboard tab) and types your name in "Who invited you". Add -Realm for another realm.
3. Group up once (party, raid or instance group), both with TapCat running. Both clients save the link with the
   realm time, both get the one-time TapCoins and a small card says so.

A name can be changed while it is still waiting (a typo). Once confirmed it stays. Only an exact match asks: a
name typed without a realm that matches a player of that name from another (connected) realm in the group shows
"That's them" in the view, and the player picks it (TCF:RefPickCandidate). Names with spaces work (keys drop spaces
and case).

What the view says while waiting: no answer after NO_ANSWER asks ("They need the newest TapCat, then /reload."),
"loop" when the one named is below you, "full" when they have MAX_DOWN invites (both from F4, with Change). If two
players name each other, whoever named first is the invite and the other side's name is cleared with a notice.

Pay days: the one who invited gets TapCoins and the invite starts counting for at most PAY_PER_DAY new invites a
realm day; more are confirmed at once but show "counts tomorrow" or "counts in N days" and pay on that day (checked
on login and once a minute). Only the first PAY_MAX invites pay TapCoins to the one who invited; later ones still
count for the bonus and XP. The invited friend always gets their TapCoins at once.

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
| DEEP_CAP | 0.03 | levels 2 and 3 together at most +3% |
| BONUS_CAP | 0.10 | the whole bonus at most +10% |
| L2_PER_MAX | 10 | one invite counts at most 10 of their invites |
| L3_PER_MAX | 60 | and at most 60 at level 3 |
| PAY_PER_DAY | 3 | new invites a realm day that pay the one who invited and start counting |
| PAY_MAX | 25 | invites that ever pay the one who invited |
| UPLINE | 5 | levels shown above you |
| ACH | 1 (100 coins), 5 (500 coins) | First Invite, Five Invites |
| TITLE, TITLE_AT | Head of the Family, 10 | title for 10 confirmed invites |
| INCOME_HOURS | 6 | the income meter keeps 6 hours of play (10-minute buckets) |
| INCOME_MIN_MINUTES | 20 | minutes measured before the meter counts |
| INCOME_MINUTE_CAP | 2,000 | one minute adds at most this to the meter |
| MAX_DOWN | 500 | invites kept per account |
| MAX_LINKS, MAX_COUNTS | 2,000 each | the passed-on tree per realm |
| MIN_TS | 1 Nov 2026 | confirmed times before this are made up and refused |
| NO_ANSWER | 6 | asks without an answer before the view says they may need the newest TapCat |
| ASK_GAP | 20 s | F1 while the one named is in the group (120 s after 15 tries) |
| HELLO_GAP, HELLO_AGAIN | 20 s, 300 s | family hello (F3) |
| SEND_GAP, SEND_BUDGET, SEND_WINDOW | 3 s, 20, 600 s | the tree's own sends |
| RELAY_GAP, RELAY_JITTER, RELAY_BATCH, FIRST_DELAY | 600 s, 120 s, 3, 60 s | relay rhythm |
| READ_BUDGET | 300 / min | tree messages read |
| SENDER_MSGS, SENDER_WINDOW | 30 / 600 s | tree messages read from one sender |
| SENDER_ADDS, SENDER_ADD_WINDOW | 30 / 3600 s | new second-hand links from one sender |
| SKEW | 600 s | times this far in the future are refused |

Example: 4 invites who have 4 invites between them, who have 2: 4% + min(3%, 1% + 0.1%) = +5.1%. The most is 10
invites that count (+10%), or 7 plus a deep tree (7% + 3%).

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

- `F1;1;<referrer Name-Realm>;<acct>;<at>` the referred names the referrer (at: when typed, for two players who
  name each other). Sent only while the named player (exact key) is a known addon user in the group.
- `F2;1;<referred Name-Realm>;<time>;<acct>;<ctoks>` the referrer agrees; ctoks are the accounts above the
  referrer, hashed (`hash("cf:"..acct)`), so nobody above can be invited by anyone below, alts included. Re-sent
  (no new grant) when asked again.
- `F3;1;<tok>;<d1>;<d2>;<Name-Realm>,...;<ctoks>` family hello. tok = `hash(acct..":"..key)`: only family, who know
  the account id, can tell which account it is. The counts, names and ctoks go only when a family member is in the
  group; to anyone else it is just `F3;1;<tok>;;;;`. Updates the counts of a direct invite and the chain above.
- `F4;1;<asker Name-Realm>;loop|full` I can't be the one who invited you.

F1 and F2 still carry the plain account id, but only to a group the named friend is in.

Relayed on the leaderboard's routes (hidden channel, guild, group), only with the leaderboard opt-in:

- `F5;<referrer>;<referred>;<time>` a link (time 0: named, not confirmed, accepted only from the referred).
- `F6;<Name-Realm>;<d1>;<d2>;<time>` a player's counts.

Stored in `TapCatForeverDB.catFamily[realm] = { l = links, c = counts }`, no time-based expiry. Each entry has
d (2 from the referred, 1 from the referrer, 0 passed on) and h (when last heard). Direct news beats second-hand
news and can't be rewritten by it; a link the referred sent can't be changed by anyone else; the first confirmed
time stands; times under MIN_TS or SKEW in the future are refused. A full store makes room by dropping the lowest d,
then the one heard longest ago, and never drops your own family. The per-sender add limit covers everything but the
referred's own link and a player's own counts.

Older versions read only their own message letters (Party H1/U1/K1/N1, Leaderboard L1/L2/R1/X1, DevView Q1/A1,
DeathRoll D0-D4, RPS R1-R7, party expeditions G1-G5), so the F letters are skipped there.

Saved (account-wide): `TapCatForeverDB.ref = { acct, up, down, own, card, bannerDay, inc }` (see the header of
Referrals.lua). "Reset all progress" keeps acct, up, down, own and the passed-on tree, so the family isn't lost and
a reset can't be used to be invited again. bannerDay is the player's local date.

## Cheating limits

- Yourself or your alts: refused when typed (every character in the account's save, the leaderboard's shared
  characters, the names the account learned), and the confirmation needs two clients online in one group at once.
- Loops: a referrer refuses (F4 "loop") an F1 from anyone above them, by key, by account id (alts) or by ctoks
  (two levels and more up). The referred refuses an F2 from an account they invited. Ctoks are as fresh as the last
  F2 or F3 heard, so a loop through an order of confirmations nobody has heard about yet can slip by; each account
  is still invited only once.
- One referrer per account; the same account (account id) on another character gets the first answer, no new grant.
- Level 1 (the biggest part) is only what this client confirmed itself in a group, at most PAY_PER_DAY new ones a
  day. Levels 2 and 3 are only what each invite says about itself (F3 in a group, or its own F6), bounded per invite
  (10, 60) and together at most +3%. What others pass on never counts. The whole bonus is capped at +10%.
- Farming TapCoins with alts or friends: PAY_PER_DAY a day and PAY_MAX in all.
- Spoofed agrees: F2 is only accepted from the player we named, naming us, in a group channel. F1 must name us.
- Floods: per-sender read limits on both kinds; per-sender limit on new second-hand links; a send budget.

## What can't be stopped

- Two real accounts (or two machines) grouped together can confirm each other. That is how a real invite looks.
  The reward is bounded: one grant (max 10,000), +10% XP while grouped, and at most +1% per account invited.
- A modified client can report made-up level 2 and 3 counts about itself. Each invite's report is capped (10 / 60)
  and levels 2 and 3 together at +3%.
- A modified client can say anything about itself; account ids are random and self-reported (they only stop
  honest double grants). The hashes are short (8 hex digits) and can be brute-forced by someone set on it. Someone
  in a group with a friend who is being confirmed sees the plain account id in F1/F2 and could pass for that
  account's other character: no TapCoins from it, only the +10% XP while grouped.
- A renamed referrer looks like a new character (no server to ask); their alts are still known by account.
- Relayed links and counts can't be checked by a third player; they only feed views and the capped counts.

## Banner for other games

One line adds the banner to a game's view (shows and hides itself, x hides it until tomorrow):

    TCF.UI.InviteBanner(view):SetPoint("TOP", view, "TOP", 0, -4)

Set `banner.onSync = function(shown) ... end` to move what sits under it, or hide the holder while something
else uses the spot. Death roll and Rock paper scissors show it once, in the Party Games strip above the arena
(UI_Casino.lua, cv.bannerSlot, 870 wide; merged in 1.9.3, so the arena no longer has a banner of its own). Party expeditions
has it under "Invite my group" (UI_PartyExpeditions.lua):

    page.inviteBanner = TCF.UI.InviteBanner(page, 528)
    page.inviteBanner:SetPoint("TOPLEFT", page, "TOPLEFT", 16, -446)

## Test boosts (test mode, "Cat family" group)

A family (an upline of 5, 4 invites with their own, 2 waiting), confirm the waiting invite now, one more confirmed
invite, a family member in your group (more XP), start the Cat family over. The one-more-invite boost pays at once,
whatever the day.

## Player line for the patch notes

Cat family: invite your friends. Have a friend install TapCat, open Cat family and type your name, then group up
once. You both get TapCoins, you get 10% more cat XP while you play together, and every invite adds a little to
your own TapCoins from tapping (up to 10%). See everyone you invited, and who invited you, on the Leaderboard tab.

(The leaderboard's own line, players kept with no 30-day limit and up to 3,000 a realm, is fix/sol-ranks' and is in
notes/1.9.3/leaderboard.md. This branch's own no-expiry change, with a cap of 1,000, was left out when 1.9.3 was merged.)

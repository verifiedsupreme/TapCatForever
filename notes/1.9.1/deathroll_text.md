# 1.9.1 the death roll arena: How to play only when it helps

The developer's note: "the text on the player death rolls is hard to read and theres a lot of it. clean that up",
then: "oh i was wrong abt the death roll stuff the text looks fine but either way i dont think it always needs to be
there in the middle for the help text". So every line of text stays as it was; only the How to play box in the
middle of the arena changes when it shows. The arena is shared by the death roll and rock paper scissors, against
the house cat and against a friend, so all four get it.

## For players

**How to play gets out of the way.** The rules box in the middle of the death roll and rock paper scissors arena
shows until you have played your first round of that game (or click Got it), and never while a game or an invite is
on the table. After that, a little gold cat badge with a "?" in the top right corner of the arena brings the rules
back: hover it for the rules at any time, or click it between games to show or hide the box.

## What changed (UI_DeathRoll.lua, tools/make_duel_art.py, Art/casino/dr_help.tga)

- The box (`v.how`, the same text from `Scene:HowTo()`, which UI_RPS.lua's `Scene:HowToRPS()` fills for rock paper
  scissors) is shown by `Scene:RefreshHowTo()` only when nothing blocks it (`Scene:HowBlocked()`: a game of either
  kind running, an invite waiting, rock paper scissors still showing its signs, or the last roll still landing) and
  either the player opened it from the badge or it is still the first time (`Scene:HowFirstTime()`).
- First time: the Casino's own stats for that game (`TCF:CasinoData().deathroll.played` or `.rps.played`, which
  count games with the house cat and with friends) are still 0, and Got it hasn't been clicked for that game. An
  existing player who has played before never sees it pop up again. The death roll and rock paper scissors each get
  their own first time.
- Got it (and clicking the badge to put the box away) is saved in `db.deathRoll.howSeen = { dr = true, rps = true }`.
  A box opened from the badge closes when a game starts and stays closed after it.
- The "?" badge (`v.help`, 30 x 30, `Art/casino/dr_help.tga`, drawn by tools/make_duel_art.py in the arena's sticker
  style: a round gold cat head with ears and an ink "?") sits under the top bar in the top right corner. Its tooltip
  is "How to play" and every rule line (with the lucky odds line), plus "Click to show these on the table." or
  "Click to put these away." between games. The friend's "Ready to play" line moved left of it.
- The box itself: the same title and lines, a Got it button in its corner and a gold edge. Its body leaves out the
  lucky odds line (it stays in the badge's and the box's tooltips and in the arena's bottom right corner, as before),
  so the house cat's rules fit between the top bar and the plate instead of running over the plate. The numbered
  rules are word for word as before. For the developer: this is the one place where the box shows less than
  before. With lucky play left, the full lucky line is five more lines; put back in the box it covers the whole
  plate and reaches the cats (rendered to check), so it stays in the tooltips and the corner. Say if you want it
  back in the box anyway.
- The box is as tall as its text. With lucky play left, the house cat's step 4 gets the "(2.1 times ...)" clause
  and needs a line more than the room above the plate, so the box reaches a few pixels over the plate's top edge
  (it only shows between games) instead of its last line running out of the box, as it did with the old 104 cap.
- New player-facing strings: "Got it", "Click to show these on the table.", "Click to put these away." Nothing else
  was reworded.
- Not changed: the rules, the payouts, every status line, the invite and the prompt above the screen cat, and the
  party messages (DeathRoll.lua and RPS.lua are untouched), so 1.9.0 and 1.9.1 players still play each other.

## Pictures

Rendered with the window renderer (scratch copies of cb4c9af and of this branch), every stage vs a friend (idle,
asking, invite, accepted, six rolls, the end on both sides, a stalled turn, called off, a turn that ran out,
declined, an invite that ran out), vs the house cat (idle, start, rolls, the house's roll, the end, the box opened
from the badge) and rock paper scissors (idle, invite, picking, locked in, the end, the house cat), in the normal
and the compact window: before_*.png and after_*.png, plus a new player's first box for each game and opponent
with lucky play left (before_fresh_*.png and after_fresh_*.png). Before, the box sat over the middle in every one
of them, behind the roll bubbles; after, it shows only on the first idle screen of each game and from the badge.

## Tests

- tools/tests/test_deathroll.py: the box shows before the first round, never during a game (even clicked open from
  the badge), is put away after the first round, the badge opens and closes it with the rules for the opponent on
  screen, its tooltip has the rules during a game too, Got it is remembered for the death roll only, and a duel on
  the table hides a box opened from the badge, and the box is as tall as its text (no cap that cuts off the house
  cat's last line).
- tools/tests/test_rps.py: rock paper scissors has its own first How to play, whatever the death roll's did.

# 1.9.1 the Cozy Night Fair

The developer's note: "fix the buttons... theres no reason for so many, i cant see a reason anyone would ever draw
less than max" and "make it look more like a mobile game...like more fun and cute". Of the two mockups, Direction 2,
Cozy Night Fair, was chosen. This is that design as built, with the same simplification both mockups shared.

## For players
**The Darkmoon Faire is a warm night at the fair, with fewer buttons.** String lights glow along the top, and your
grey cat plays Sayge in a turban, in a curtained tent with a lantern and a crystal ball. There is one big Deal
button now: it reads "Deal 13 cards" (all your tickets cover, up to 100 at a time) with the tickets it costs under
it, so Draw a card, Spread of Five and Deal everything are gone. With more tickets than one deal takes, it reads
"1,000 of 54,321 tickets", so you know it is spending part of them. Sayge's free Reading is a glowing gift beside it
while it is ready, and a Deck Box shows up as a round teal button with its count while one waits. Sayge's Promise is
a row of 10 little lanterns that light up as you get closer to a sure Epic or Legendary; the "?" beside them has all
three counts and the odds. The Faire has three pages in a bar along the bottom (Sayge's Table, the Ticket Booth and
the Album), each with a badge when something waits there. The odds open from the "?", Lhara's Curios from her stall
at the Ticket Booth (or your Faire Tokens at the top), and your last cards sit in the Album's "Lately" strip with
See all for the full list. Professor Paleo's raises are right on each Album row: "Raise to 8" glows when a deck is
ready, and "Fill for 780" uses Lhara's Wild Cards for the Spares you're missing. The cat you deal for and its Dark
Fortunes are in the little class bubble in Sayge's tent. Cards are turned over inside the tent now: the best card
large at the top with its name and rarity under it, the rest in an arc (or in rows of small cards for a big deal),
what you got written underneath where no card covers it, and Sayge watching. "Full reveals" off in Settings still
shows everything at once.

(Short What's new line: "The Darkmoon Faire is a cozy night at the fair: one Deal button, three pages, Sayge's
tent and a lantern for every step toward your next Epic.")

## What changed
### Where everything went
| Before (1.9.1 build) | Now |
| --- | --- |
| Draw a card, Spread of Five, Deal everything | One Deal button: "Deal N cards", N = tickets / 10, at most `F.DEAL_MAX` (100) a click, the cost under it ("1,000 of 54,321 tickets" when the tickets cover more than one deal); under 10 tickets it is grey and reads "10 tickets for a card". No confirmation: the button says exactly what it spends. A click while a deal is still turning over shows that deal to the end instead of starting another. |
| Sayge's Reading button | A rose orb with a gift, shown only while the Reading is ready |
| Open a Deck Box button | A teal orb with a count badge, shown only while a Deck Box waits (the punch card keeps its "Open one" too) |
| Six sub tabs | Three pages in a bottom bar: Sayge's Table (the default, first), Ticket Booth, Album, with badges (`TCF:FaireBadges()`) |
| Odds tab | The "?" on Sayge's Promise: its tooltip has the next card's odds; a click opens the Odds as a popup over the Table |
| History tab | The Album's "Lately" strip (the last 12 results); See all opens the History as a popup |
| Lhara's Curios tab | A stall on the Ticket Booth with a Shop button, and a click on the token counter: the Curios as a popup |
| Professor Paleo's card on the Booth | Gone: "Raise to N" / "Fill for N" / "Turn in" on each Album row open Paleo's raise dialog |
| "Deal for" with 9 class icons | One class bubble in the tent; it opens a picker with your cats and that cat's Dark Fortunes (their start buttons too) |
| Sayge's Promise, 3 bars | 10 lanterns for the nearest of the Epic and Legendary guarantees; the tooltip keeps all three counts and the "since your last" words |
| The featured banner | The star prize: the Legendary big, the two Epics as chips, "New prizes in N days"; the next banner in its tooltip |
| The ticket and token strip | Two counter pills by the switch; the ticket's "+" goes to the Ticket Booth |
| The Quests / Darkmoon Faire switch | Kept, as a toggle pill at the top left (238 x 26, at y 15 under the string lights) on both sides; the Quests half has a badge for quests ready to hand in |
| The Shop's "Draw a card" | "Sayge's Table" (the Shop's Faire card leads to the one Deal button) |

### The look (UI_FaireNight.lua, new; tools/make_faire_night_art.py, new)
- `TCF.UI.Night` is the kit every Faire page uses: `N.Sky`, `N.Lights` (the 512 x 32 strip of 8 bulbs on a wire
  that sags between hooks, repeated along the panel: twice over the page at 16 high, so a bulb is about 8 x 11 px
  and hangs just over the pills, and 3 times over the reveal at 13 high, over its title; `strip:Layout(w)` fits it
  when the reveal changes its width, and its `top` can sit higher than its sides are inset), `N.Plush` (a nine-slice velvet panel with
  16 px corners; the stitching along its edges is a 512 x 4 and a 4 x 512 strip cropped to the edge, so the dashes
  never stretch), `N.Sign` (a wooden sign with the title in Morpheus), `N.Button` (amber or plum lantern buttons,
  3-slice from 128 x 64), `N.Orb`, `N.Pill` (drawn on its parent, so the parent's words sit over it), `N.Badge` (a
  round dot for one digit that grows into a pill for two, "99+" past 99),
  `N.Icon` (a 4 x 4 atlas of 64 px icons) and `N.Font`. Only the client's fonts: Friz Quadrata (with OUTLINE on
  labels) and Morpheus for titles and the Deal button.
- 16 new textures in Art/faire, all power-of-two TGA, about 1.6 MB in memory: n_sky 256, n_lights 512 x 32,
  n_plush 64, n_stitch, n_stitchv, n_sign 256 x 64, n_btn_amber and n_btn_plum 128 x 64, n_orbs 256 x 128,
  n_pill 64, n_icons 256 (ticket, token, gift, deck box, crystal ball, album, moon, badge, two small lanterns,
  the hanging lantern, "?", star, dot, close, ring), n_turban 128, n_tent_back 256 x 128, n_tent_front 512 x 256
  n_curios 128 x 64 and n_tile 64 (a rounded tile, white so it takes any colour: the Album's Lately tiles and the
  star prize's frames). Glows reuse the casino's glow and sparkle and fx_rays. `ONLY=n_lights,n_tile` remakes just
  those.
- Sayge is the real cat drawing (`TCF.CreateCat`, preview and static, silver fur with silver tabby stripes, the
  normal face) with the turban on its own frame over it (`TCF.UI.FaireSayge`, `TCF.FaireWearTurban`). The turban is
  placed from the cat's head drawing (`TCF.VEC["cat:head_t"]`), its brim in the upper part of the head, so the eyes
  and face stay clear. The tent's front (curtains, valance, the table and two cards) is a frame above the cat.

### The pages (UI_Faire.lua)
- The view now fills the Quests page (560 x 494) and the switch sits over its top left; the pages start at y 44
  and end over the bottom bar (52 high). Popups cover the page and the bar, with a wooden sign and a close button.
- `TCF.FAIRE_TABS` is the three pages, `TCF.FAIRE_VIEWS` all six (pages and popups). `v.view` is what shows, `v.tab`
  the page under it; only a page is stored in `db.ui.faireView`, never a popup. An older build's stored "odds",
  "curios" or "history" opens the page the popup belongs to (the Table, the Booth, the Album).
- What moves, in the view's one OnUpdate: the lights' twinkle, the star prize's rays and glow, the lantern's and
  the crystal ball's glow, the lit lanterns, the gift's rays, the Deal button's glow and spark, the Album's glows
  and raise moment, and the Gilded foil. No garbage (test_faire_night.py, test_faire_view.py).
- Compact (the page scaled to 0.78): the same layout, with the bottom bar's short names (Table, Booth, Album).
- The star prize's Legendary and Epics sit in rounded frames (n_tile) with the rays behind, clear of the title and
  centred in the tile. The Reading's and the Deck Box's orbs are both 76 px, at the same height.
- The Album: the rows are 66 apart so they and Lately fill the page; a card's rank sits inside its corner; a Spare
  shows as the soft glow behind its card (the count is in the tooltip) instead of "+1"; a card not found yet is the
  card shape in soft grey; Lately's tiles are rounded tiles in the rarity's colour with the rank under the picture;
  the Collector bar sits in a dark pill; a level's moon grows with two and three digits.
- The Odds and Lhara's Curios: the rarity names in lighter colours with an outline, and the small notes in lavender
  instead of grey; Lhara's Spares box and Wild Card rows are plush rows; "Keep what raises use" is "Keep for raises".
- Professor Paleo's raise dialog: his name on a wooden sign, his words in lavender, Morpheus headings, a glow behind
  the Ace, and the footnote right under what the raise brings (394 high, so five lines and a two-line footnote fit
  over the buttons).

### The Ticket Booth (UI_FaireBounties.lua)
- The same stalls as plush panels with wooden signs: Silas's Purse ("20 tickets, 150 TapCoins, coffer, stamp" on
  one line), the Time-Lock Coffer (an amber Open only while a coffer waits; under it "Golden pays 10 tickets", or
  when it ripens with none waiting), Faire Week (the punch card at 236 x 48: seven round slots, a pink star in each
  stamped one and a little dot over each prize slot, gold for tickets, purple for the Deck Box, orange for a chest;
  under it the stamps and the next prize, or the Deck Boxes waiting with "Open one"), the Ticket Jar (its bar in a
  dark pill), then Lhara's Curios (her tent, what she has for you and Shop) and Silas's old pouches (or the
  footnote once they are gone). The purse and the coffer keep their colour when nothing waits.
- The Booth reads the coffer once a second but writes its words ("Golden in 3h 00m") and its picture only when
  they change, so the page makes no garbage at all (test_faire_night.py checks 0.5 KB over 200 frames on every
  page, the Booth included).

### The reveal (FaireReveal.lua)
- Every Faire deal plays inside the tent: the sky, the string lights, the curtains from the tent's art at both
  sides, 18 motes of light drifting up, Sayge with the crystal ball in the bottom left corner, the title in Morpheus
  ("Sayge turns your cards", "13 cards dealt"), and at the end chips for the new cards, the Spares and the best
  rarity beside a Collect lantern. A Haul from the Treasure Bag keeps the plain dialog.
- A deal of 2 to 15 cards (it was 10): the best card, turned over last, is the big card at 0.82 at the top, with
  its deck on its scroll (or what it is: Faire Prize, Gear, TapCoins) and its full name (Morpheus) and rarity under
  it; the rest are small and quiet (no words, a green or gold strip for a new or Gilded card, the name in the
  tooltip) in an arc under those (`TCF.FaireNightFanSlot`).
- A deal of 16 to 100 cards: the same best card at the top (0.66), then the rest in rows of up to 15 small cards,
  the last row centred, in the grid's diagonal wave; other Legendaries get their own flip after the wave, and the
  best card gets the full tell (and a Legendary's hold) last, in place.
- The panel at night is 720 wide and as tall as its cards and words need: the words (a finished deck, the summary,
  the odds) sit between Sayge and Collect, from y 60 up, measured by the client (`GetStringHeight`; a generous guess
  from their length without one), and the cards stay over them and over Sayge's head. 100 cards make a 723 high
  panel, which fits a 768 screen without scaling. The chips ("3 new", "10 spares", "1 Epic", in lighter colours)
  are centred between the crystal ball and Collect, their gaps shrinking before they would touch it.
- The names on cards are dark on a light scroll and white on a coloured one; a long name takes the small letters.
- The single draw and the Reading keep their table panel. The timings, the honest tell, the Legendary's hold and
  quick reveals are unchanged: with "Full reveals" off everything still turns over at once.

### Differences from the mockups
- The switch keeps its place at the top left of the Quests tab on both sides, so the string lights have 16 px over
  the pills: the bulbs are a little smaller and closer than the mockup's taller sky band.
- The Promise shows the nearest of the Epic and Legendary guarantees only: a Rare comes every 10 cards anyway, so
  it lives in the tooltip.
- The star prize shows "Featured Epics" beside the two chips rather than "+2 Epics".
- Cards in the reveal's arc are not tilted: a WoW frame with words on it can't rotate.
- The Booth keeps its own art (purse, coffer, gauges, punch card, jar) rather than night-coloured redraws.
- The Deal button deals at most 100 cards a click (`F.DEAL_MAX`, the reveal's 100 cards and the saved deal
  records are built for it), so a very large pile of tickets takes several clicks; the button and its tooltip say
  so.

## Tests
- tools/tests/test_faire_night.py (new): one Deal button deals all (the counts from 0 to 54,321 tickets, the cost
  with commas, a grey button does nothing, no old words anywhere), the three pages and their badges, where
  everything moved, the orbs, the lanterns and their tooltip, Sayge's turban above the eyes, the reveal in the tent
  (chips, Collect, quick reveals, the Haul's plain dialog), no garbage, every page and popup inside the page in the
  full, narrow and compact layouts with no night panels overlapping, the art and the notes.
- After the review it also checks: the reveal's words never under a card and the cards over Sayge's head for 13, 16
  and 100 cards, the small cards without words, the best card's name and rarity, chips clear of Collect, a 100 card
  panel that fits a 768 screen, the badge's "12" pill and "99+", the old saved pages, and the Booth's Open only
  with a coffer.
- Updated for the new layout: test_faire_view.py (a click during a deal finishes it), test_faire_sides.py,
  test_faire_levels.py, test_faire_promise.py, test_faire_fairplay.py (100 cards fit a 768 screen),
  test_faire_reveal.py (the best card of a night grid waits for the last moment).

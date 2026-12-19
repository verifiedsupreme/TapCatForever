# 1.9.1 the Cozy Night Fair

The developer's note: "fix the buttons... theres no reason for so many, i cant see a reason anyone would ever draw
less than max" and "make it look more like a mobile game...like more fun and cute". Of the two mockups, Direction 2,
Cozy Night Fair, was chosen. This is that design as built, with the same simplification both mockups shared.

## For players
**The Darkmoon Faire is a warm night at the fair, with fewer buttons.** String lights glow along the top, and your
grey cat plays Sayge in a turban, in a curtained tent with a lantern and a crystal ball. There is one big Deal
button now: it reads "Deal 13 cards" (all your tickets cover, up to 100 at a time) with the tickets it costs under
it, so Draw a card, Spread of Five and Deal everything are gone. Sayge's free Reading is a glowing gift beside it
while it is ready, and a Deck Box shows up as a round teal button with its count while one waits. Sayge's Promise is
a row of 10 little lanterns that light up as you get closer to a sure Epic or Legendary; the "?" beside them has all
three counts and the odds. The Faire has three pages in a bar along the bottom (Sayge's Table, the Ticket Booth and
the Album), each with a badge when something waits there. The odds open from the "?", Lhara's Curios from her stall
at the Ticket Booth (or your Faire Tokens at the top), and your last cards sit in the Album's "Lately" strip with
See all for the full list. Professor Paleo's raises are right on each Album row: "Raise to 8" glows when a deck is
ready, and "Fill for 780" uses Lhara's Wild Cards for the Spares you're missing. The cat you deal for and its Dark
Fortunes are in the little class bubble in Sayge's tent. Cards are turned over inside the tent now, with the best
card large in the middle and the rest in an arc, and Sayge watching. "Full reveals" off in Settings still shows
everything at once.

(Short What's new line: "The Darkmoon Faire is a cozy night at the fair: one Deal button, three pages, Sayge's
tent and a lantern for every step toward your next Epic.")

## What changed
### Where everything went
| Before (1.9.1 build) | Now |
| --- | --- |
| Draw a card, Spread of Five, Deal everything | One Deal button: "Deal N cards", N = tickets / 10, at most `F.DEAL_MAX` (100) a click, the cost under it; under 10 tickets it is grey and reads "10 tickets for a card". No confirmation: the button says exactly what it spends. |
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
| The Quests / Darkmoon Faire switch | Kept, as a toggle pill at the top left (238 x 28) on both sides; the Quests half has a badge for quests ready to hand in |
| The Shop's "Draw a card" | "Sayge's Table" (the Shop's Faire card leads to the one Deal button) |

### The look (UI_FaireNight.lua, new; tools/make_faire_night_art.py, new)
- `TCF.UI.Night` is the kit every Faire page uses: `N.Sky`, `N.Lights` (the 512 x 32 strip repeated along the
  panel, 3 times over the page at 12 high and twice over the reveal at 18, so the bulbs keep their round shape;
  `strip:Layout(w)` fits it when the reveal changes its width), `N.Plush` (a nine-slice velvet panel with
  16 px corners; the stitching along its edges is a 512 x 4 and a 4 x 512 strip cropped to the edge, so the dashes
  never stretch), `N.Sign` (a wooden sign with the title in Morpheus), `N.Button` (amber or plum lantern buttons,
  3-slice from 128 x 64), `N.Orb`, `N.Pill` (drawn on its parent, so the parent's words sit over it), `N.Badge`,
  `N.Icon` (a 4 x 4 atlas of 64 px icons) and `N.Font`. Only the client's fonts: Friz Quadrata (with OUTLINE on
  labels) and Morpheus for titles and the Deal button.
- 15 new textures in Art/faire, all power-of-two TGA, about 1.6 MB in memory: n_sky 256, n_lights 512 x 32,
  n_plush 64, n_stitch, n_stitchv, n_sign 256 x 64, n_btn_amber and n_btn_plum 128 x 64, n_orbs 256 x 128,
  n_pill 64, n_icons 256 (ticket, token, gift, deck box, crystal ball, album, moon, badge, two small lanterns,
  the hanging lantern, "?", star, dot, close, ring), n_turban 128, n_tent_back 256 x 128, n_tent_front 512 x 256
  and n_curios 128 x 64. Glows reuse the casino's glow and sparkle and fx_rays.
- Sayge is the real cat drawing (`TCF.CreateCat`, preview and static, silver fur with silver tabby stripes, the
  normal face) with the turban on its own frame over it (`TCF.UI.FaireSayge`, `TCF.FaireWearTurban`). The turban is
  placed from the cat's head drawing (`TCF.VEC["cat:head_t"]`), its brim in the upper part of the head, so the eyes
  and face stay clear. The tent's front (curtains, valance, the table and two cards) is a frame above the cat.

### The pages (UI_Faire.lua)
- The view now fills the Quests page (560 x 494) and the switch sits over its top left; the pages start at y 44
  and end over the bottom bar (52 high). Popups cover the page and the bar, with a wooden sign and a close button.
- `TCF.FAIRE_TABS` is the three pages, `TCF.FAIRE_VIEWS` all six (pages and popups). `v.view` is what shows, `v.tab`
  the page under it; only a page is stored in `db.ui.faireView`, never a popup. An older build's stored "odds",
  "curios" or "history" opens the Table.
- What moves, in the view's one OnUpdate: the lights' twinkle, the star prize's rays and glow, the lantern's and
  the crystal ball's glow, the lit lanterns, the gift's rays, the Deal button's glow and spark, the Album's glows
  and raise moment, and the Gilded foil. No garbage (test_faire_night.py, test_faire_view.py).
- Compact (the page scaled to 0.78): the same layout, with the bottom bar's short names (Table, Booth, Album).

### The Ticket Booth (UI_FaireBounties.lua)
- The same stalls as plush panels with wooden signs: Silas's Purse, the Time-Lock Coffer (an amber Open), Faire Week
  (the punch card, now just its seven stamps between its two stars since the sign says Faire Week, "Open one" while
  a Deck Box waits), the Ticket Jar (its bar in a dark pill), then Lhara's Curios (her tent, what she has for you
  and Shop) and Silas's old pouches (or the footnote once they are gone).
- The Booth reads the coffer once a second but writes its words ("Golden in 3h 00m") and its picture only when
  they change, so the page makes no garbage at all (test_faire_night.py checks 0.5 KB over 200 frames on every
  page, the Booth included).

### The reveal (FaireReveal.lua)
- Every Faire deal plays inside the tent: the sky, the string lights, the curtains from the tent's art at both
  sides, 18 motes of light drifting up, Sayge with the crystal ball in the bottom left corner, the title in Morpheus
  ("Sayge turns your cards", "13 cards dealt"), and at the end chips for the new cards, the Spares and the best
  rarity beside a Collect lantern. A Haul from the Treasure Bag keeps the plain dialog.
- A deal of 2 to 15 cards (it was 10) uses the big cards: the best one, turned over last, large in the middle, and
  the rest in an arc under it (`TCF.FaireFanSlot`). 16 to 100 cards use the grid wave as before, in a 600 wide
  panel at night. The timings, the honest tell, the Legendary's hold and quick reveals are unchanged: with "Full
  reveals" off everything still turns over at once.

### Differences from the mockups
- The switch keeps its place at the top left of the Quests tab on both sides, so the page's top row is 38 high and
  the string lights run in the 10 px above the pills: smaller bulbs, more of them, than the mockup's taller sky band.
- The Promise shows the nearest of the Epic and Legendary guarantees only: a Rare comes every 10 cards anyway, so
  it lives in the tooltip.
- The star prize shows "Featured Epics" beside the two chips rather than "+2 Epics".
- Cards in the reveal's arc are not tilted: a WoW frame can't rotate, and the faces carry their words.
- The Booth keeps its own art (purse, coffer, gauges, punch card, jar) rather than night-coloured redraws.

## Tests
- tools/tests/test_faire_night.py (new): one Deal button deals all (the counts from 0 to 54,321 tickets, the cost
  with commas, a grey button does nothing, no old words anywhere), the three pages and their badges, where
  everything moved, the orbs, the lanterns and their tooltip, Sayge's turban above the eyes, the reveal in the tent
  (chips, Collect, quick reveals, the Haul's plain dialog), no garbage, every page and popup inside the page in the
  full, narrow and compact layouts with no night panels overlapping, the art and the notes.
- Updated for the new layout: test_faire_view.py, test_faire_sides.py, test_faire_levels.py, test_faire_promise.py,
  test_faire_fairplay.py.

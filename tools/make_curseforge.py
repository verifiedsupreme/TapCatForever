#!/usr/bin/env python3
"""Writes the CurseForge page text in three forms from one source, so they never drift apart:
CURSEFORGE.md (Markdown, starting with the logo, ready to paste), CURSEFORGE.html (for the HTML editor) and
CURSEFORGE.txt (plain text to paste into the WYSIWYG editor).

usage: python3 tools/make_curseforge.py
"""
import html, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
LOGO = "https://raw.githubusercontent.com/verifiedsupreme/TapCatForever/main/media/logo.png"
LOGO_SMALL = "https://raw.githubusercontent.com/verifiedsupreme/TapCatForever/main/media/logo_small.png"   # the page header
ISSUES = "https://github.com/verifiedsupreme/TapCatForever/issues"

SUMMARY = ("A cartoon cat taps along with every key you press. Level a cat for each class to 60, dress it in real "
           "WoW gear and animated dungeon sets, fight through dungeons and raids, craft gear, send party expeditions and try the cat Casino. "
           "Made for WoW: Forever.")

TITLE = "TapCatForever"
INTRO_BOLD = "A little cartoon cat lives on your screen and taps its paws every time you press a key."
INTRO = (" Every keystroke you already make in World of Warcraft earns your cat XP and TapCoins, and behind it "
         "is a whole collection game: real WoW gear, class abilities, an idle Adventure through Azeroth's dungeons "
         "and raids, class professions that craft real gear, loot chests and hundreds of things to collect.")
PERSONAL = ("This is my first addon, and I'm so glad you're here. I update it often, so keep it up to date for the "
            "newest features and fixes. If you have an idea or find a bug, I'd love to hear it: type /tcf feedback in "
            "game or use the link at the bottom of this page.")
INTRO2 = "It never touches your gameplay. It just watches your key presses and makes them a little more fun."

MEDIA = "https://raw.githubusercontent.com/verifiedsupreme/TapCatForever/main/media/"

# The fun part first: what your cat gets up to, one card each (picture, title, a few lines)
CARDS = [
    ("art_cat.png", "A cat that taps with you",
     "Every key you press, every click and every spell you cast, your cat taps along: left paw on A, right paw on D. "
     "It pulls faces, bursts hearts and stars from its paws, and earns XP and TapCoins while you play the real game."),
    ("art_adventure.png", "Nine cats, one adventure",
     "Level a cat for every class from 1 to 60 in an idle Adventure through 28 real zones, dungeons and raids, from Elwynn Forest "
     "to Naxxramas. Real bosses, real loot tables, and bosses you can farm, all while you play."),
    ("art2_gear.png", "Real gear, real abilities",
     "Find, craft and enchant real Classic gear with its real stats, from your first green to Thunderfury, and see it on your cat. "
     "Learn your class's real abilities with TapCoins and train their ranks as you level, and your cat uses them in every fight."),
    ("art2_sets.png", "Dress it up",
     "Hundreds of hats, capes, skins and tap effects, and an animated set for every real dungeon, from the Deadmines' cannons to Onyxia's Brood. "
     "Finish a dungeon in WoW to earn its set, and shift-click anything to try it on first."),
    ("art2_professions.png", "Run a business",
     "Mine, skin or tailor for your class, with spots and helpers that work even while you're offline. Craft real gear and fill work orders "
     "for your guild, then sell up for Renown and build a Tycoon's Monument with your Trade Gold."),
    ("art2_mine.png", "Dig your own mine",
     "The Fargodeep Claim is a mine under Elwynn Forest that every cat on your account digs, and it never ends, sideways or down. "
     "Trade with Gilly, hire diggers, make better picks, grow your camp into a town and dig past the sleeping Firelord into the endless Deeps."),
    ("art2_garden.png", "Grow, brew, fish and cook",
     "Grow 26 real herbs with Bramble the gardener and brew 17 classic elixirs and flasks. "
     "Your cat fishes by itself with Pip beside it, or cast by hand for far more, then cook what you catch for Well Fed buffs."),
    ("art2_casino.png", "The cat Casino",
     "Spin the Lucky Paws slots or play a hand of blackjack, betting the TapCoins your cat has earned. "
     "Blackjack pays 3 to 2, and the dealer stands on soft 17."),
    ("art2_duels.png", "Death roll and rock paper scissors",
     "Death roll in a cosy tavern, or play rock paper scissors (best of 1, 3 or 5) on a snowy mountaintop. "
     "Take on the house cat, or challenge a friend in your party for TapCoins."),
    ("art2_faire.png", "The Darkmoon Faire",
     "Spend Prize Tickets to draw from Sayge's Darkmoon Deck: 32 real Darkmoon cards in four decks, Faire prizes and a featured Legendary. "
     "You can always see the odds, every full deck gives your cats a new look and a title, and decks level up all the way to 100."),
    ("art2_expeditions.png", "Send out expeditions",
     "Send a party of three cats away for real time, from a quick scout of Elwynn Forest to a whole day in Naxxramas. "
     "They keep going while you're offline and come back with XP, TapCoins and chests, and friends in your group can join in."),
    ("art2_friends.png", "Better with friends",
     "Group up with friends who have the addon: their cats sit beside yours and your taps count up to 50% more. "
     "Check out each other's cats, and climb the realm leaderboard if you choose to share."),
    ("art2_chests.png", "Chests and the Treasure Bag",
     "Chests come from Adventure, dungeons, raids, quests and level-ups, and wait in your Treasure Bag. "
     "Open one and the loot reel spins and lands on your prize, now and then a real Legendary, or open a whole pile at once."),
    ("art2_window.png", "Your window, your way",
     "A big window with your cat and its gear, or a phone-sized view with big round buttons. "
     "Quests, achievements and a Compendium of every item and how to get it are a click away."),
]

# the newest update: its version and a few highlights
LATEST = ("1.9.1 and 1.9.2", [
    "The Fargodeep Claim, clearer and deeper: meet Gilly, the Claim Trader, hire diggers who work while you are away, follow a goal card down to the ore, and watch your town give every cat more Trade Gold.",
    "A cozy night at the Darkmoon Faire with one big Deal button, decks that level up to 100, and weekly quests with three tiers worth up to 70,000 TapCoins. Pick any title you have earned for your cats.",
    "Auto fishing with Pip, ability ranks to train, a Raider's Hoard from every real raid boss, better Casino odds, a Welcome back card and a much quieter chat.",
    "1.9.2 fixes dungeon sets that popped up again after a repeat clear and creatures that spilled out of their boxes on the Professions page, and your friends now see your cat's title.",
])

# pictures for the newest update (from its patch notes), each with a line under it
PATCH_MEDIA = "https://raw.githubusercontent.com/verifiedsupreme/TapCatForever/main/patch-notes/media/"
LATEST_PICS = [
    ("1.9.1_mine_gilly.png", "Meet Gilly, the Claim Trader",
     "Her stall stands by the mine mouth. Sell your goods with a Keep for what you still need, make picks in one click and hire up to 8 diggers."),
    ("1.9.1_mine_goal.png", "A goal card, always on",
     "Your next build or pick, step by step down to the ore, with where each good is found. Show me marks the way."),
    ("1.9.1_mine_caves.png", "A cave behind every layer",
     "A sunken ship in the Flooded Deadmines, titan ruins in Uldaman, lavafalls deep down, and a look of its own for each Deep."),
    ("1.9.1_night_fair.png", "A cozy night at the Darkmoon Faire",
     "Sayge's tent, one big Deal button, a row of lanterns for Sayge's Promise, and decks you raise a level at a time."),
    ("1.9.1_weekly_titles.png", "Weekly quests with three tiers",
     "Every weekly quest pays at three goals, up to 70,000 TapCoins and 100 Prize Tickets a week. Choose the title all your cats show."),
    ("1.9.1_fishing.png", "Auto fishing and Pip",
     "A catch every minute, also while you are away, with Pip on his own line. Fishing by hand pays far more."),
    ("1.9.1_ability_ranks.png", "Train your abilities",
     "New ranks as your cat levels up, like at a class trainer. Train all buys everything your TapCoins allow."),
    ("1.9.1_welcome_back.png", "Welcome back",
     "Everything your cats did while you were away on one card, each with a button to go there, and a much quieter chat."),
]

# big moments from earlier updates, one line each
HISTORY = [
    ("1.9", "The Fargodeep Claim, a mine of your own that never ends, with a camp that grows into a town, a new pick for every Deep, the Claim Journal, a weekly quest you pick, and Onyxia's Brood."),
    ("1.8", "The Darkmoon Faire with real Darkmoon cards, the Tycoon's Monument, a cosmetic set for every real dungeon, Trade Quests and Weekly Commissions, the Battle Satchel, enchanting, dyes, companion treats and the Hall of Renown."),
    ("1.7", "Professions 2.0: rare finds when you work by hand, named helpers, specializations, guilds with work orders, Masterwork gear, a Renown shop, a Profession Bag and 11 legendary crafted sets."),
    ("1.6", "The cat Casino with death rolls and rock paper scissors against friends, animated cosmetic sets, tapping and petting faces, a deep Herbalism with potions, and your cats shared by every character on your account."),
    ("1.5", "Class professions that craft real gear, real legendaries, party cats with a tap bonus, a fishing dock, 33 new skins, the Compendium, party expeditions and the realm leaderboard."),
    ("1.4", "Every zone filled with its real Classic creatures and bosses, death animations and floating damage numbers."),
    ("1.3", "Hand-drawn Adventure backgrounds for all 28 zones, the chest opening reel and spell effects in fights."),
    ("1.2", "The cartoon cat, a drawing for every visible item, real WoW gear with real stats, Adventure through Azeroth, expeditions, professions and cat skins."),
]

GETTING_STARTED = ("Install, log in, and the welcome tour shows you around. Right-click the cat to open the main window. "
                   "Start in the Adventure tab, and check the Treasure Bag whenever you earn a chest. After a big update, "
                   "a short What's new note appears at the top of the window.")

COMMANDS = [
    ("/tcf or /tapcat", "open the main window"),
    ("/tcf compendium", "every item and how to get it"),
    ("/tcf news", "patch notes"),
    ("/tcf top", "the Leaderboard tab"),
    ("/tcf feedback", "report a bug or suggest an idea"),
    ("/tcf welcome", "show the welcome tour again"),
    ("/tcf bag", "open the Treasure Bag"),
    ("/tcf log", "see the last few notices again"),
    ("/tcf mine", "open your mine, the Fargodeep Claim"),
    ("/tcf show, /tcf hide, /tcf toggle", "show or hide the cat"),
    ("/tcf lock, /tcf unlock", "lock the cat in place"),
    ("/tcf reset", "move the cat back to the bottom middle of the screen"),
    ("/tcf scale 0.3-3", "resize the cat"),
    ("/tcf stats", "your totals"),
]

FAQ = [
    ("Does it change how I play?", "No. It only listens to your key presses and mouse clicks and never presses anything for you."),
    ("What counts as a tap?", "Every key press (movement, abilities, everything except typing in chat), every mouse click, and your spell casts."),
    ("Can I turn off the sounds, chat messages or chest and card animations?", "Yes, all of them are in Settings (right-click the cat, then the Settings tab). Sounds and chat messages start off."),
    ("Where are the patch notes?", "In Settings > Patch notes, or type /tcf news."),
    ("Does it send anything about me?", "Only if you turn on Share my cat's progress in Settings > Help and info, which is off by default. Then your character's name and realm, cat class, cat level, the level of each of your class cats, total taps, achievements earned, Adventure zones cleared, Trade Gold earned, your best profession skills, your Monument tier, best Renown, Masterworks crafted, best guild rank, profession sets finished, the deepest row in your mine, blocks dug in your mine, your Darkmoon Faire Collector Level and addon version are sent to other TapCatForever players who turned it on when you are in a party, raid or guild with them (and on an addon channel where the game allows it), and they see them on the leaderboard, passed between players inside the game. Other addons in your group or guild could read what is shared. The option is for your whole account, and since taps and achievements are shared between your characters, other players may be able to tell your characters on the same realm belong together. When you group with players who have the addon, your cat's class, level and look (gear, cosmetics and dye colours), title, Monument tier, total taps, achievements, zones cleared, addon version and whether you are on the leaderboard go to your party or raid so their cats can sit beside yours. When you play death roll or rock paper scissors with a friend, your addon sends the challenge, the bet, the rolls or the locked-in picks to your party or raid. When you invite your group on a party expedition or answer an invite, it sends the invite or your answer, the cats you picked and their Power to your party or raid. When the developer asks, it also answers with your addon version, cat class, cat level, zones cleared and TapCoins. Nothing else is sent, and nothing goes over the internet."),
    ("Can I start over?", "Settings has \"Reset this character\" and \"Reset ALL progress\"."),
]

FEEDBACK = ("Found a bug or have an idea? Type /tcf feedback in game, leave a comment here, or open an issue on GitHub "
            "({}). If you can, include the error text (type /console scriptErrors 1 to see errors).")


def txt():
    o = [TITLE.upper(), "", INTRO_BOLD + INTRO, "", INTRO2, "", PERSONAL, "", "WHAT YOUR CAT GETS UP TO", ""]
    for img, head, text in CARDS:
        o += [head, text, ""]
    o += ["WHAT'S NEW IN {}".format(LATEST[0]), ""]
    o += ["• " + i for i in LATEST[1]]
    for img, head, text in LATEST_PICS:
        o += ["", head, text]
    o += ["", "EARLIER HIGHLIGHTS", ""]
    o += ["• {}: {}".format(v, t) for v, t in HISTORY]
    o += ["", "Getting started", "", GETTING_STARTED, "", "Slash commands", ""]
    o += ["• {}: {}".format(c, d) for c, d in COMMANDS]
    o += ["", "FAQ", ""]
    for q, a in FAQ:
        o += [q, a, ""]
    o += ["Feedback and bugs", "", FEEDBACK.format(ISSUES)]
    return "\n".join(o) + "\n"


def md():
    # starts with the logo: the whole file is pasted into CurseForge's Markdown editor as it is
    o = ["![TapCatForever]({})".format(LOGO_SMALL), "",
         "### " + INTRO_BOLD, "", INTRO.strip() + " " + INTRO2, "", "*" + PERSONAL + "*", "",
         "---", "", "## What your cat gets up to", ""]
    # cards: a picture beside each (420x260, cut from the game's own screens), in a table so it reads like a web page
    o += ["| | |", "|:---:|:---|"]
    for img, head, text in CARDS:
        pic = "![{0}]({1}{2})".format(head, MEDIA, img) if img else ""
        o.append("| {} | **{}**<br>{} |".format(pic, head, text))
    o += ["", "---", "", "## What's new in {}".format(LATEST[0]), ""]
    o += ["- " + i for i in LATEST[1]]
    for img, head, text in LATEST_PICS:
        o += ["", "**{}**".format(head), "", "![{0}]({1}{2})".format(head, PATCH_MEDIA, img), "", text]
    o += ["", "Full patch notes are in the game: Settings > Patch notes, or type `/tcf news`.", "",
          "### Earlier highlights", ""]
    o += ["- **{}**: {}".format(v, t) for v, t in HISTORY]
    o += ["", "---", "", "## Getting started", "", GETTING_STARTED, "", "## Slash commands", ""]
    o += ["- `{}`: {}".format(c, d) for c, d in COMMANDS]
    o += ["", "## FAQ", ""]
    for q, a in FAQ:
        o += ["**{}**".format(q), a, ""]
    o += ["## Feedback and bugs", "", FEEDBACK.format("[{0}]({0})".format(ISSUES))]
    return "\n".join(o) + "\n"


def h(s):
    return html.escape(s, quote=False)


def htm():
    o = ['<p style="text-align:center"><img src="{}" alt="TapCatForever" width="320" /></p>'.format(LOGO_SMALL),
         "<h3>{}</h3>".format(h(INTRO_BOLD)), "<p>{} {}</p>".format(h(INTRO.strip()), h(INTRO2)),
         "<p><em>{}</em></p>".format(h(PERSONAL)), "<hr />", "<h2>What your cat gets up to</h2>", "<table>"]
    for img, head, text in CARDS:
        pic = '<img src="{}{}" alt="{}" width="420" />'.format(MEDIA, img, h(head)) if img else ""
        o.append('<tr><td style="text-align:center">{}</td><td><strong>{}</strong><br />{}</td></tr>'.format(pic, h(head), h(text)))
    o += ["</table>", "<hr />", "<h2>What's new in {}</h2>".format(h(LATEST[0])), "<ul>"]
    o += ["<li>{}</li>".format(h(i)) for i in LATEST[1]]
    o += ["</ul>"]
    for img, head, text in LATEST_PICS:
        o += ["<h3>{}</h3>".format(h(head)), '<p style="text-align:center"><img src="{}{}" alt="{}" width="800" /></p>'.format(PATCH_MEDIA, img, h(head)), "<p>{}</p>".format(h(text))]
    o += ["<p>Full patch notes are in the game: Settings &gt; Patch notes, or type <code>/tcf news</code>.</p>",
          "<h3>Earlier highlights</h3>", "<ul>"]
    o += ["<li><strong>{}</strong>: {}</li>".format(h(v), h(t)) for v, t in HISTORY]
    o += ["</ul>", "<hr />", "<h2>Getting started</h2>", "<p>{}</p>".format(h(GETTING_STARTED)), "<h2>Slash commands</h2>", "<ul>"]
    o += ["<li><code>{}</code>: {}</li>".format(h(c), h(d)) for c, d in COMMANDS]
    o += ["</ul>", "<h2>FAQ</h2>"]
    for q, a in FAQ:
        o += ["<p><strong>{}</strong><br />{}</p>".format(h(q), h(a))]
    o += ["<h2>Feedback and bugs</h2>",
          "<p>{}</p>".format(h(FEEDBACK).format('<a href="{0}">{0}</a>'.format(ISSUES)))]
    return "\n".join(o) + "\n"


if __name__ == "__main__":
    assert len(SUMMARY) < 256, len(SUMMARY)
    for name, fn in (("CURSEFORGE.txt", txt), ("CURSEFORGE.md", md), ("CURSEFORGE.html", htm)):
        open(os.path.join(ROOT, name), "w", encoding="utf-8").write(fn())
    print("summary:", len(SUMMARY), "characters")

#!/usr/bin/env python3
"""Patch notes ready to post on Discord, made from CHANGELOG.md (run it after writing a version's
CHANGELOG section, with make_news.py):

  patch-notes/<version>.md   one file per version, already split into Discord messages
  patch-notes/latest.md      the newest version
  patch-notes/index.json     every version, newest first, with its file, headline and message count

Each file is one or more messages separated by a line that says only MESSAGE_BREAK (below), every
message under Discord's 2000-character limit. Headings and bullets are Discord markdown."""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "patch-notes")
MESSAGE_BREAK = "<!-- message break -->"
IMAGE_LINE = "<!-- image: %s -->"     # attach this picture (path from patch-notes/) to the message it's in

# pictures for a version (tools/make_set_showcase.py, tools/make_mine_showcase.py, tools/make_191_pictures.py): file in
# patch-notes/, caption, and text of the section it goes with (a heading, or a bullet's first words for a long section
# split over messages; None: the first message)
IMAGES = {
    "1.9.3": [
        ("media/1.9.3_chess.png", "Chess in Party Games", "**Chess**"),
        ("media/1.9.3_chess_leaderboard.png", "The chess Leaderboard: a board for each computer level", "- The chess Leaderboard ranks"),
        ("media/1.9.3_cat_family.png", "Cat family: invite your friends", "**Cat family: invite your friends**"),
        ("media/1.9.3_solitaire_board.png", "Solitaire's own leaderboard", "**Solitaire**"),
    ],
    "1.9.2": [
        ("media/1.9.2_solitaire.png", "Solitaire in the Casino", "**Solitaire**"),
        ("media/1.9.2_adventure_tab.png", "Abilities and Expeditions inside the Adventure tab", "**The Adventure tab: Abilities and Expeditions inside it**"),
        ("media/1.9.2_welcome_back.png", "A simpler Welcome back card", "**A simpler Welcome back card**"),
        ("media/1.9.2_slots.png", "Slots that win more often", "**Casino**"),
    ],
    "1.9.1": [
        ("media/1.9.1_mine_gilly.png", "Meet Gilly, the Claim Trader", "**The Fargodeep Claim: a clearer, deeper mine**"),
        ("media/1.9.1_mine_goal.png", "A goal card, always on", "- A goal card, always on."),
        ("media/1.9.1_mine_caves.png", "A cave behind every layer", "- The background moves with you."),
        ("media/1.9.1_night_fair.png", "A cozy night at the Darkmoon Faire", "**A cozy night at the Darkmoon Faire**"),
        ("media/1.9.1_weekly_titles.png", "Weekly quests with three tiers, and your cat's title", "**Weekly quests with three tiers**"),
        ("media/1.9.1_fishing.png", "Auto fishing and Pip", "**Fishing: auto fishing and Pip**"),
        ("media/1.9.1_ability_ranks.png", "Train your abilities", "**Train your abilities**"),
        ("media/1.9.1_welcome_back.png", "The Welcome back card", "**A Welcome back card and a quieter chat**"),
    ],
    "1.9.0": [
        ("media/1.9.0_endless_mine.png", "The Fargodeep Claim, from the grass down to the Deeps", "**The Fargodeep Claim: a mine of your own**"),
        ("media/1.9.0_mine_town.png", "Your camp grows from a Camp to a Deep City", "**The camp and the town**"),
        ("media/1.9.0_onyxia_set.png", "Onyxia's Brood", "**Onyxia's Brood**"),
    ],
    "1.8.0": [
        ("media/1.8.0_dungeon_sets.png", "The nine new Classic dungeon sets", "Dungeon sets"),
        ("media/1.8.0_forever_sets.png", "The nine sets for WoW: Forever's own dungeons", "Dungeon sets"),
    ],
    "1.7.0": [
        ("media/1.7.0_new_sets.png", "11 new legendary sets", None),
        ("media/1.7.0_sets_tailoring.png", "Tailoring sets", "Legendary profession sets"),
        ("media/1.7.0_sets_smithing_leather.png", "Blacksmithing and Leatherworking sets", "Legendary profession sets"),
        ("media/1.7.0_sets_gathering.png", "Herbalism, Fishing, Cooking and First Aid sets", "Legendary profession sets"),
    ],
    "1.7.12": [
        ("media/1.7.12_chest_sets.png", "The new chest sets: Lucky Prospector, Corsair's Plunder, Dragon's Hoard and Vaultkeeper", None),
    ],
    "1.7.9": [
        ("media/1.7.9_mullet.png", "Iverson's Legendary Mullet", None),
    ],
    "1.7.7": [
        ("media/1.7.7_legendaries.png", "5 new Legendaries", None),
    ],
    "1.7.4": [
        ("media/1.7.4_gear.png", "Better looking gear: before and after", "Better looking gear"),
    ],
}
LIMIT = 1900          # a little room under Discord's 2000


def sections():
    md = open(os.path.join(ROOT, "CHANGELOG.md"), encoding="utf-8").read()
    parts = re.split(r"^## (\S+)\s*$", md, flags=re.M)
    for i in range(1, len(parts), 2):
        ver, body = parts[i], parts[i + 1].strip()
        if re.match(r"^\d+\.\d+\.\d+(\.\d+)?$", ver):
            yield ver, body


def blocks(body):
    """the body's paragraphs, each heading kept with what follows it"""
    out, cur = [], []
    for line in body.splitlines():
        if re.match(r"^\*\*.+\*\*$", line.strip()) and cur:
            out.append("\n".join(cur).strip()); cur = []
        cur.append(line)
    if cur: out.append("\n".join(cur).strip())
    return [b for b in out if b]


def split_long(text):
    """a block longer than one message, cut between lines (or sentences, for one very long line)"""
    msgs, cur = [], ""
    for line in text.splitlines():
        # a very long line goes in sentence by sentence (each piece keeps its trailing space)
        pieces = re.split(r"(?<=\. )", line) if len(line) > LIMIT else [line]
        for k, p in enumerate(pieces):
            sep = "" if k > 0 or not cur else "\n"
            if cur and len(cur) + len(sep) + len(p) > LIMIT:
                msgs.append(cur.rstrip()); cur, sep = "", ""
            cur += sep + p
    if cur.strip(): msgs.append(cur.rstrip())
    return msgs


def messages(ver, body, headline):
    head = "# TapCatForever %s" % ver
    if headline: head += "\n" + headline
    msgs, cur = [], head
    for b in blocks(body):
        add = "\n\n" + b
        if len(cur) + len(add) <= LIMIT:
            cur += add
        else:
            msgs.append(cur)
            if len(b) <= LIMIT: cur = b
            else:
                parts = split_long(b)
                msgs.extend(parts[:-1]); cur = parts[-1]
    msgs.append(cur)
    return msgs


def main():
    import importlib.util
    spec = importlib.util.spec_from_file_location("make_news", os.path.join(HERE, "make_news.py"))
    news = importlib.util.module_from_spec(spec); spec.loader.exec_module(news)
    os.makedirs(OUT, exist_ok=True)
    index = []
    for n, (ver, body) in enumerate(sections()):
        hl = news.HIGHLIGHTS.get(ver)
        msgs = messages(ver, body, hl)
        assert all(len(m) <= 2000 for m in msgs), ver
        imgs = []
        for f, cap, anchor in IMAGES.get(ver, []):
            assert os.path.exists(os.path.join(OUT, f)), f
            k = 0
            if anchor:
                k = next((i for i, m in enumerate(msgs) if anchor in m), 0)
            msgs[k] += "\n" + IMAGE_LINE % f
            imgs.append({"file": f, "caption": cap, "message": k + 1})
        text = ("\n\n" + MESSAGE_BREAK + "\n\n").join(msgs) + "\n"
        open(os.path.join(OUT, ver + ".md"), "w", encoding="utf-8").write(text)
        if n == 0:
            open(os.path.join(OUT, "latest.md"), "w", encoding="utf-8").write(text)
        index.append({"version": ver, "file": ver + ".md", "headline": hl, "messages": len(msgs), "images": imgs})
    json.dump({"latest": index[0]["version"], "message_break": MESSAGE_BREAK, "image_line": IMAGE_LINE % "<file>", "versions": index},
              open(os.path.join(OUT, "index.json"), "w", encoding="utf-8"), indent=2)
    print("patch-notes: %d versions, latest %s (%d messages)" % (len(index), index[0]["version"], index[0]["messages"]))


if __name__ == "__main__":
    main()

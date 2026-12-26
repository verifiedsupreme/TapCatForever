#!/usr/bin/env python3
"""Builds GiftsData.lua (the TapCat Discord giveaway prizes the addon gives at login) from
giveaways/winners.json, which the TapCat Discord bot keeps (giveaways/README.md has its format).

Every winner is written as two 32-bit hashes, never as a name: k, the hash of "name-realm" (the name in
lower case without spaces, "-", the realm in lower case without spaces, hyphens or apostrophes) and n, the
hash of the name alone (the addon uses it only while the game won't tell it the character's realm).
The hash is Core.lua's keyHash (djb2: x = x * 33 + byte, mod 2^32, from 5381) over the UTF-8 bytes, and
only the letters A-Z are lowered, as the addon does (Gifts.lua).

The file is checked first and the tool stops with every problem it found: a missing or unknown field, an
empty name or realm, a duplicate id, an unknown prize or prize key, TapCoins outside 1 to 100,000, a note
with an exclamation mark or a name in it.

usage:
  python3 tools/make_gifts.py                 check giveaways/winners.json, write GiftsData.lua
  python3 tools/make_gifts.py --check         exit 1 when GiftsData.lua is not what winners.json makes (release check)
  python3 tools/make_gifts.py --winners F --out G   another winners file and output (the tests use these)
Run with every release, next to tools/make_news.py and tools/make_patch_notes.py.
"""
import argparse, datetime, json, os, re, sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
WINNERS = os.path.join(ROOT, "giveaways", "winners.json")
OUT = os.path.join(ROOT, "GiftsData.lua")

MAX_COINS = 100000
# prize -> the keys the bot may use with it (Gifts.lua TCF.GIFT_TITLES and TCF.GIFT_SETS)
PRIZE_KEYS = {
    "title": {"title_luckypaw": "the Lucky Paw", "title_discordchampion": "Discord Champion"},
    "set": {"set_discord": "TapCat Discord Party"},
}
FIELDS = {"id", "date", "character", "realm", "prize", "note", "amount", "key"}
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


class WinnersError(Exception):
    pass


def key_hash(s):
    """Core.lua's keyHash over the UTF-8 bytes of s"""
    x = 5381
    for b in s.encode("utf-8"):
        x = (x * 33 + b) % 4294967296
    return x


def lower_az(s):
    """only A-Z lowered, as Lua's %u does in the game (a name with an accent hashes the same in both)"""
    return "".join(chr(ord(c) + 32) if "A" <= c <= "Z" else c for c in s)


def norm_name(name):
    return lower_az(re.sub(r"\s", "", name))


def norm_realm(realm):
    return lower_az(re.sub(r"[\s\-']", "", realm))


def char_key(name, realm):
    return norm_name(name) + "-" + norm_realm(realm)


def plain_text_problem(s):
    if "!" in s: return "has an exclamation mark"
    if "\u2014" in s or "\u2013" in s: return "has a long dash"
    if "|" in s or "\\" in s or '"' in s: return 'has a |, \\ or " in it'
    if any(ord(c) < 32 for c in s): return "has a line break or control character"
    return None


def validate(entries):
    """checks a winners list; returns the clean entries or raises WinnersError with every problem"""
    probs = []
    if not isinstance(entries, list):
        raise WinnersError("winners.json must be a JSON list of winners (got %s)" % type(entries).__name__)
    seen = {}
    out = []
    for i, e in enumerate(entries):
        where = "winner %d" % (i + 1)
        if not isinstance(e, dict):
            probs.append("%s: must be an object with id, date, character, realm, prize and note" % where); continue
        if isinstance(e.get("id"), str) and e["id"]: where += " (%s)" % e["id"]
        bad = []
        for k in sorted(set(e) - FIELDS):
            bad.append("unknown field %r" % k)
        for k in ("id", "date", "character", "realm", "prize", "note"):
            v = e.get(k)
            if not isinstance(v, str) or not v.strip():
                bad.append("%s is missing or empty" % k)
        if bad:
            probs.append("%s: %s" % (where, "; ".join(bad))); continue
        gid, name, realm, note = e["id"], e["character"], e["realm"], e["note"]
        if not ID_RE.match(gid):
            bad.append("id %r: use letters, digits, '.', '_' and '-' only, at most 64" % gid)
        if gid in seen:
            bad.append("duplicate id %r (also winner %d)" % (gid, seen[gid]))
        seen.setdefault(gid, i + 1)
        try:
            datetime.date.fromisoformat(e["date"])
        except ValueError:
            bad.append("date %r is not YYYY-MM-DD" % e["date"])
        if name != name.strip() or "  " in name:
            bad.append("character %r has spaces at its ends or two in a row" % name)
        if re.search(r"[-\d|\\\"]", name) or any(ord(c) < 32 for c in name):
            bad.append("character %r: a name has no digits, '-' or symbols (write the realm in realm)" % name)
        if len(name) > 40:
            bad.append("character %r is too long" % name)
        if not norm_realm(realm) or len(realm) > 64 or any(ord(c) < 32 for c in realm):
            bad.append("realm %r is not a realm name" % realm)
        p = plain_text_problem(note)
        if p: bad.append("note %r %s" % (note, p))
        if len(note) > 48: bad.append("note %r is longer than 48 letters" % note)
        nk = norm_name(name)
        if nk and (nk in norm_name(note) or nk in norm_name(gid)):
            bad.append("the winner's name is in the id or note (they are shown in the addon)")
        prize = e["prize"]
        if prize == "coins":
            a = e.get("amount")
            if "key" in e: bad.append("a coins prize has an amount, not a key")
            if not isinstance(a, int) or isinstance(a, bool) or not (1 <= a <= MAX_COINS):
                bad.append("amount %r: coins are a whole number from 1 to %s" % (a, "{:,}".format(MAX_COINS)))
        elif prize in PRIZE_KEYS:
            k = e.get("key")
            if "amount" in e: bad.append("a %s prize has a key, not an amount" % prize)
            if k not in PRIZE_KEYS[prize]:
                bad.append("unknown %s key %r (use %s)" % (prize, k, ", ".join(sorted(PRIZE_KEYS[prize]))))
        else:
            bad.append("unknown prize %r (use coins, title or set)" % prize)
        if bad:
            probs.append("%s: %s" % (where, "; ".join(bad))); continue
        out.append(e)
    if probs:
        raise WinnersError("giveaways/winners.json has %d problem%s:\n  - %s" % (len(probs), "" if len(probs) == 1 else "s", "\n  - ".join(probs)))
    return out


def lua_str(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def render(entries):
    """GiftsData.lua's text for a checked winners list"""
    lines = [
        "-- Generated by tools/make_gifts.py from giveaways/winners.json. Do not edit by hand: change winners.json and run it again.",
        "-- The TapCat Discord's giveaway prizes (Gifts.lua gives each once, at login). A winner is only a hash of",
        "-- \"name-realm\" (k) and of the name alone (n), never the name itself.",
        "local ADDON, TCF = ...",
    ]
    if not entries:
        lines.append("TCF.GIFTS = {}")
    else:
        lines.append("TCF.GIFTS = {")
        for e in entries:
            parts = ["id = %s" % lua_str(e["id"]),
                     "k = %d" % key_hash(char_key(e["character"], e["realm"])),
                     "n = %d" % key_hash(norm_name(e["character"])),
                     "prize = %s" % lua_str(e["prize"])]
            if e["prize"] == "coins": parts.append("amount = %d" % e["amount"])
            else: parts.append("key = %s" % lua_str(e["key"]))
            parts.append("note = %s" % lua_str(e["note"]))
            lines.append("  { %s }," % ", ".join(parts))
        lines.append("}")
    return "\n".join(lines) + "\n"


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as err:
        raise WinnersError("%s is not valid JSON: %s" % (path, err))


def build(winners=WINNERS):
    return render(validate(load(winners)))


def main(argv=None):
    ap = argparse.ArgumentParser(description="GiftsData.lua from giveaways/winners.json")
    ap.add_argument("--winners", default=WINNERS)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--check", action="store_true", help="only check that the output is up to date")
    a = ap.parse_args(argv)
    try:
        text = build(a.winners)
    except WinnersError as err:
        print("make_gifts: " + str(err), file=sys.stderr)
        return 2
    n = text.count("\n  { ")
    if a.check:
        have = open(a.out, encoding="utf-8").read() if os.path.exists(a.out) else None
        if have != text:
            print("make_gifts: %s is not up to date with %s: run python3 tools/make_gifts.py" % (a.out, a.winners), file=sys.stderr)
            return 1
        print("make_gifts: %s is up to date (%d gift%s)" % (os.path.relpath(a.out, ROOT), n, "" if n == 1 else "s"))
        return 0
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("make_gifts: wrote %s (%d gift%s)" % (os.path.relpath(a.out, ROOT) if a.out.startswith(ROOT) else a.out, n, "" if n == 1 else "s"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

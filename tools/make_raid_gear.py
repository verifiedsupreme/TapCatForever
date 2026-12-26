#!/usr/bin/env python3
"""Raids past Naxxramas (2.0): the raid ladder, its Adventure zones (big raids cut into wings of up to 6
bosses), each boss's real loot with our own stat budget, the tier tokens and tier sets, icons, boss
models and trash, all into RaidData.lua.

Re-run it for a later expansion: add the expansion's raids to LADDER (and its wings, renames, stand-ins
and trash below), point TBC_BUILD style constants at that expansion's own client build, and run it again.
Rows already shipped keep their tier numbers: new zones are always appended after the last one.

Sources (CSV exports from wago.tools, kept out of the repo like make_gear.py's inputs):
  <data>/retail/   the live game's journal: what each raid's bosses drop and their creature displays
                   JournalTier, JournalTierXInstance, JournalInstance, JournalEncounter,
                   JournalEncounterCreature, JournalEncounterItem (https://wago.tools/db2/<Table>/csv)
  <data>/tbc/      the Burning Crusade client (build TBC_BUILD): the items' real stat types and amounts,
                   equip effects (spell power, healing, attack power, mana per 5), item sets and set bonuses
                   ItemSparse, Item, ItemEffect, SpellEffect, Spell, ItemSet, ItemSetSpell
                   (https://wago.tools/db2/<Table>/csv?build=2.5.6.71321)
  <data>/client/   WoW: Forever's own client (build 1.60.1.71139, like make_model_bounds.py): which creature
                   displays and icons it can show
                   CreatureDisplayInfo, CreatureModelData, ManifestInterfaceData
  tools/creature_displays.json (in the repo): creature name -> display, for the trash

usage: python3 tools/make_raid_gear.py <data dir>   -> RaidData.lua (and a short report)

Numbers (notes/2.0/raids.md):
  * enemy level: Naxxramas 78, then +2 and +3 in turn (Tier 4 80, Tier 5 83, Tier 6 85, Tier 6.5 88)
  * item level: Tier 4 100, +8 a tier
  * stat budget: Naxxramas's epic budget (measured from GearData.lua's Naxxramas loot, per slot) x 1.26 a
    tier, for the stats that are amounts (Strength, Stamina, attack power, spell power, armour, weapon
    damage...). Percent stats (crit, hit, dodge, defence, block) keep Naxxramas's amounts. Stats the cat
    doesn't have (haste, expertise, resilience, armour penetration) turn into attack or spell power by
    the item's main stat. The stat types and their shares are the item's real ones.
"""
import collections, csv, json, math, os, re, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
OUT = os.path.join(ROOT, "RaidData.lua")
TBC_BUILD = "2.5.6.71321"
CLIENT_BUILD = "1.60.1.71139"

# ------------------------------------------------------------------ the ladder
NAXX_DIFF, ILVL0, ILVL_STEP, BUDGET_STEP = 78, 100, 8, 1.26
NAXX_Q = 0.9   # the quantile of Naxxramas's loot the budget grows from (its best tenth: what a cat that cleared it wears)
DIFF_STEPS = (2, 3)            # enemy levels a tier: +2, +3, +2, ... (2.5 on average)
# (key, label, expansion, drop, [raid keys])
LADDER = [
    ("t4", "Tier 4", "The Burning Crusade", "2.0", ["kara", "gruul", "mag"]),
    ("t5", "Tier 5", "The Burning Crusade", "2.0", ["ssc", "tk"]),
    ("t6", "Tier 6", "The Burning Crusade", "2.0", ["hyjal", "bt"]),
    ("t65", "Tier 6.5", "The Burning Crusade", "2.0", ["swp"]),
]
# raid key -> (journal name, name in the addon, journal background, lore background, wings)
# (the Adventure page's scene of each raid, shared by its wings: Art/v/<bg>.tga, tools/make_raid_backgrounds.py)
RAID_BG = {"kara": "bg_kara", "gruul": "bg_gruul", "mag": "bg_mag", "ssc": "bg_ssc", "tk": "bg_eye", "hyjal": "bg_hyjal",
           "bt": "bg_bt", "swp": "bg_sunwell"}
# wings: (zone key suffix, zone name, number of bosses); None = the whole raid is one zone
RAIDS = {
    "kara": ("Karazhan", "Karazhan", 1396458, 1396503,
             [("1", "Karazhan: Lower Halls", 6), ("2", "Karazhan: Upper Tower", 6)]),
    "gruul": ("Gruul's Lair", "Gruul's Lair", 1396456, 1396501, None),
    "mag": ("Magtheridon's Lair", "Magtheridon's Lair", 1396459, 1396504, None),
    "ssc": ("Serpentshrine Cavern", "Serpentshrine Cavern", 608160, 608238, None),
    "tk": ("The Eye", "Tempest Keep: The Eye", 608179, 608257, None),
    "hyjal": ("The Battle for Mount Hyjal", "The Battle for Mount Hyjal", 608159, 608237, None),
    "bt": ("Black Temple", "Black Temple", 1396453, 1396498,
           [("1", "Black Temple: Outer Halls", 5), ("2", "Black Temple: Summit", 4)]),
    "swp": ("Sunwell Plateau", "Sunwell Plateau", 1396466, 1396511, None),
}
# journal encounter names that aren't a boss's name: the boss the encounter shows
BOSS_RENAME = {
    "Servant's Quarters": "Rokad the Ravager",
    "Opera Hall": "The Big Bad Wolf",
    "Chess Event": "Echo of Medivh",
}
# bosses the live journal no longer lists: (raid, insert before, name, display, [loot item ids])
# Nightbane: Karazhan's dragon (2.0's journal moved him to Return to Karazhan). His Burning Crusade loot:
EXTRA_BOSSES = [
    ("kara", "Prince Malchezaar", "Nightbane", None,
     [28599, 28600, 28601, 28602, 28603, 28604, 28606, 28608, 28609, 28610, 28611]),
]
# Bosses whose own creature display isn't in WoW: Forever's client: a look-alike the client has
# (checked against its CreatureDisplayInfo below). Swap one for the real display the day the client
# gets it (the tool prints which bosses use a stand-in). Check them in game with
# /run TapCatForever:ModelFitDebug() on the Adventure page (UI_ModelFit.lua).
BOSS_STAND_IN = {
    # Karazhan
    "Rokad the Ravager": (7893, "Dreadbeast (a big darkhound)"),
    "Attumen the Huntsman": (14591, "Death Knight Darkreaver (a mounted death knight)"),
    "Moroes": (1562, "Stalvan Mistmantle (an undead noble)"),
    "Maiden of Virtue": (1165, "Myzrael (a titan woman)"),
    "The Big Bad Wolf": (523, "Eviscerator (a big worgen)"),
    "The Curator": (130116, "an arcane golem"),
    "Shade of Aran": (5266, "Arcanist Doan (a human mage)"),
    "Echo of Medivh": (126717, "Medivh"),
    "Nightbane": (8574, "a black dragon (Hemathion)"),
    "Prince Malchezaar": (116167, "an eredar brute"),
    # Gruul's Lair, Magtheridon's Lair
    "High King Maulgar": (11583, "King Gordok (an ogre lord)"),
    "Gruul the Dragonkiller": (142346, "a crystal-grown mountain giant (Gruul's lair grows his crystals)"),
    "Magtheridon": (123516, "a pit lord"),
    # Serpentshrine Cavern
    "Hydross the Unstable": (5489, "Hydrospawn (a water elemental)"),
    "The Lurker Below": (995, "Deep Sea Threshadon"),
    "Leotheras the Blind": (467, "Aligar the Tormentor (a satyr: Leotheras's demon side)"),
    "Fathom-Lord Karathress": (6763, "Prince Nazjak (a naga lord)"),
    "Morogrim Tidewalker": (170, "Lord Arkkoroc (a sea giant)"),
    "Lady Vashj": (4979, "Lady Sarevess (a naga sea witch)"),
    # Tempest Keep: The Eye
    "Al'ar": (7348, "Fire Roc (a fiery bird)"),
    "Void Reaver": (15346, "Obsidian Eradicator (an arcane construct)"),
    "High Astromancer Solarian": (11161, "a high elf mage"),
    "Kael'thas Sunstrider": (19744, "Archmage Lan'dalock (a blood elf mage)"),
    # The Battle for Mount Hyjal (Archimonde has his own)
    "Rage Winterchill": (7971, "Amnennar the Coldbringer (a frost lich)"),
    "Anetheron": (8611, "Lord Banehollow (a dreadlord)"),
    "Kaz'rogal": (12449, "Lord Kazzak (a doom lord)"),
    "Azgalor": (123512, "a pit lord"),
    # Black Temple
    "High Warlord Naj'entus": (141192, "a naga lord"),
    "Supremus": (14520, "Giant Infernal"),
    "Shade of Akama": (17576, "a broken draenei"),
    "Teron Gorefiend": (10771, "Avenging Spirit (a ghost: Teron is a shade in the Black Temple)"),
    "Gurtogg Bloodboil": (16981, "a fel orc"),
    "Reliquary of Souls": (10703, "Aspect of Corruption (a tormented spirit)"),
    "Mother Shahraz": (148895, "a shivarra"),
    "The Illidari Council": (28156, "Archmage Tenaj (a blood elf)"),
    "Illidan Stormrage": (16164, "a demon hunter, big"),
    # Sunwell Plateau
    "Kalecgos": (11460, "Azuregos (a blue dragon)"),
    "Brutallus": (124018, "a pit lord, big"),
    "Felmyst": (139378, "a frost wyrm"),
    "The Eredar Twins": (10927, "Sister of Torment (a succubus)"),
    "M'uru": (145226, "a void god"),
    "Kil'jaeden": (20939, "Archimonde's eredar model, huge (Kil'jaeden is his master)"),
}
# trash for each zone: (name, client display) - real Burning Crusade trash names; the displays are ones
# WoW: Forever's client has (the real ones mostly aren't in it)
TRASH = {
    "kara1": [("Spectral Servant", 3942), ("Phantom Guest", 10771), ("Shadowbat", 1954), ("Coldmist Widow", 15938),
              ("Spectral Charger", 2830), ("Skeletal Usher", 9784), ("Phantom Valet", 5430)],
    "kara2": [("Arcane Watchman", 130116), ("Mana Warp", 14272), ("Arcane Anomaly", 14253), ("Syphoner", 5490),
              ("Shadow Pillager", 10070), ("Fleshbeast", 9014), ("Homunculus", 911), ("Spell Shade", 14702)],
    "gruul": [("Lair Brute", 12473), ("Gronn-Priest", 12472), ("Kiggler the Crazed", 12472), ("Blindeye the Seer", 11537),
              ("Krosh Firehand", 14423), ("Olm the Summoner", 11573)],
    "mag": [("Hellfire Channeler", 11438), ("Hellfire Warder", 10691), ("Burning Abyssal", 10906), ("Felguard", 1912)],
    "ssc": [("Coilfang Guardian", 6748), ("Coilfang Serpentguard", 4922), ("Underbog Colossus", 2079), ("Greyheart Tidecaller", 4981),
            ("Vashj'ir Honor Guard", 4910), ("Tidewalker Warrior", 791), ("Coilfang Hate-Screamer", 4979), ("Serpentshrine Sporebat", 12346)],
    "tk": [("Crimson Hand Centurion", 25604), ("Tempest-Smith", 6915), ("Bloodwarder Legionnaire", 27772), ("Phoenix-Hawk", 7348),
           ("Crystalcore Devastator", 15343), ("Star Scryer", 11157), ("Novice Astromancer", 11164), ("Apprentice Star Scryer", 11161)],
    "hyjal": [("Ghoul", 519), ("Crypt Fiend", 15937), ("Abomination", 9760), ("Banshee", 10255), ("Gargoyle", 7533),
              ("Frost Wyrm", 16033), ("Fel Stalker", 12168), ("Giant Infernal", 14520)],
    "bt1": [("Ashtongue Mystic", 17576), ("Coilskar General", 6748), ("Bonechewer Taskmaster", 9617), ("Shadowmoon Deathshaper", 9670),
            ("Dragonmaw Wyrmcaller", 9664), ("Illidari Fearbringer", 7950), ("Aqueous Spawn", 5492), ("Mutant War Hound", 12189)],
    "bt2": [("Shadowmoon Reaver", 9734), ("Hand of Gorefiend", 6380), ("Enslaved Soul", 146), ("Angered Soul Fragment", 10701),
            ("Illidari Archon", 28174), ("Priestess of Dementia", 10925), ("Temple Concubine", 10924), ("Illidari Blood Lord", 6686)],
    "swp": [("Sunblade Protector", 15346), ("Sunblade Arch Mage", 26443), ("Shadowsword Assassin", 7010), ("Shadowsword Commander", 14394),
            ("Volatile Fiend", 12129), ("Hand of the Deceiver", 8610), ("Priestess of Torment", 10927), ("Apocalypse Guard", 2727)],
}
# tier tokens: the token's word -> its group, then the group's classes (hand-written, like WoW's)
TOKEN_RE = re.compile(r"^(Helm|Pauldrons|Chestguard|Gloves|Leggings|Bracers|Belt|Boots) of the (Fallen|Vanquished|Forgotten) (Hero|Champion|Defender|Conqueror|Protector|Vanquisher)$")
TOKEN_SLOT = {"Helm": "HEAD", "Pauldrons": "SHOULDER", "Chestguard": "CHEST", "Gloves": "HANDS", "Leggings": "LEGS",
              "Bracers": "WRIST", "Belt": "WAIST", "Boots": "FEET"}
TOKEN_TIER = {"Fallen": 4, "Vanquished": 5, "Forgotten": 6}   # the real tier set the token gives
TOKEN_GROUPS = {
    "hero": ["HUNTER", "MAGE", "WARLOCK"], "champion": ["PALADIN", "ROGUE", "SHAMAN"], "defender": ["WARRIOR", "PRIEST", "DRUID"],
    "conqueror": ["PALADIN", "PRIEST", "WARLOCK"], "protector": ["WARRIOR", "HUNTER", "SHAMAN"], "vanquisher": ["ROGUE", "MAGE", "DRUID"],
}
TIER_SET_ILVL = {4: 120, 5: 133, 6: (146, 154)}   # the real item levels of each tier set's pieces
MAX_LOOT = 11                                     # pieces kept per boss (a spread over armour types and weapons)

CLASS_BITS = [(1, "WARRIOR"), (2, "PALADIN"), (4, "HUNTER"), (8, "ROGUE"), (16, "PRIEST"), (64, "SHAMAN"),
              (128, "MAGE"), (256, "WARLOCK"), (1024, "DRUID")]
ALL_CLASSES = [c for _, c in CLASS_BITS]

# ------------------------------------------------------------------ item rules
INV_SLOT = {1: "HEAD", 2: "NECK", 3: "SHOULDER", 5: "CHEST", 20: "CHEST", 6: "WAIST", 7: "LEGS", 8: "FEET", 9: "WRIST",
            10: "HANDS", 11: "FINGER", 12: "TRINKET", 13: "1H", 14: "OH", 15: "RANGED", 16: "BACK", 17: "2H", 21: "MH",
            22: "OH", 23: "HOLD", 25: "RANGED", 26: "RANGED"}
WEAPON_SUB = {0: "axe", 1: "axe", 2: "bow", 3: "gun", 4: "mace", 5: "mace", 6: "polearm", 7: "sword", 8: "sword",
              10: "staff", 13: "fist", 15: "dagger", 16: "thrown", 18: "xbow", 19: "wand"}
ARMOR_SUB = {0: "misc", 1: "cloth", 2: "leather", 3: "mail", 4: "plate", 6: "shield"}
SHARE = {"HEAD": 1, "CHEST": 1, "LEGS": 1, "SHOULDER": 0.75, "HANDS": 0.75, "WAIST": 0.75, "FEET": 0.75,
         "WRIST": 0.56, "NECK": 0.56, "BACK": 0.56, "FINGER": 0.56, "TRINKET": 0.56}
# budget points per unit of each stat (ours, the scalable ones)
W = {"str": 1, "agi": 1, "sta": 1, "int": 1, "spi": 1, "ap": 0.5, "rap": 0.4, "sp": 0.86, "heal": 0.45, "mp5": 2.5}
PERCENT = ("critr", "hitr", "def", "dodger", "blk")
# Burning Crusade item stat types -> ours ("conv": turned into attack or spell power; "pct:<key>": a percent stat)
TBC_STAT = {3: "agi", 4: "str", 5: "int", 6: "spi", 7: "sta", 12: "pct:def", 13: "pct:dodger", 14: "pct:dodger",
            15: "pct:def", 16: "pct:hitr", 17: "pct:hitr", 18: "pct:hitr", 19: "pct:critr", 20: "pct:critr",
            21: "pct:critr", 31: "pct:hitr", 32: "pct:critr", 28: "conv", 29: "conv", 30: "conv", 35: "conv",
            36: "conv", 37: "conv", 38: "ap", 39: "rap", 41: "heal", 42: "sp", 43: "mp5", 44: "conv", 45: "sp",
            47: "conv", 48: "pct:blk"}
# budget points per unit of the real (Burning Crusade) stats, to read their shares
# (Stamina cost two thirds of a point in the Burning Crusade's item budget, so a piece's share of it is read so)
TBC_W = {"agi": 1, "str": 1, "int": 1, "spi": 1, "sta": 1, "ap": 0.5, "rap": 0.4, "sp": 0.86, "heal": 0.45, "mp5": 2.5, "conv": 1}
# equip effects (aura -> stat) for spell power, healing, attack power, mana per 5 and ratings
AURA_STAT = {13: "sp", 135: "heal", 85: "mp5", 99: "ap", 124: "rap"}
PCT_AMOUNT = {"critr": (14, 28), "hitr": (10, 16), "def": (12, 12), "dodger": (12, 12), "blk": (80, 80)}


def rd(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def lua_str(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def clean_text(s):
    # player text rules: no exclamation marks or long dashes
    s = s.replace("!", ".").replace("\u2014", ", ").replace("\u2013", "-").replace("\r", " ").replace("\n", " ")
    return re.sub(r"\s+", " ", s).strip()


def ladder_numbers():
    out, d = [], NAXX_DIFF
    for k, row in enumerate(LADDER):
        d += DIFF_STEPS[k % 2]
        out.append(dict(key=row[0], label=row[1], exp=row[2], drop=row[3], raids=row[4], step=k + 1,
                        diff=d, ilvl=ILVL0 + ILVL_STEP * k, mult=BUDGET_STEP ** (k + 1)))
    return out


# ------------------------------------------------------------------ Naxxramas's budget (from GearData.lua)
def naxx_budget():
    gear = open(os.path.join(ROOT, "GearData.lua"), encoding="utf-8").read()
    tiers = gear[gear.index("TCF.TIERS"):gear.index("-- Items:")]
    keys = re.findall(r'\{ key = "(\w+)"', tiers)
    naxx = keys.index("naxx") + 1
    rows = re.findall(r'^G\(\d+,"[^"]*","[^"]*",4,\d+,\d+,"(\w+)","(\w+)","([^"]*)",(\d+),', gear, re.M)
    arm_pts, wpn_pts, wpn_dps, arm_val = collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list)
    for slot, sub, st, tier in rows:
        if int(tier) != naxx:
            continue
        s = {k: float(v) for k, v in re.findall(r"(\w+)=([\d.]+)", st)}
        pts = sum(s.get(k, 0) * w for k, w in W.items())
        caster = (s.get("int", 0) + s.get("sp", 0) + s.get("heal", 0) + s.get("spi", 0) + s.get("mp5", 0)) > (s.get("str", 0) + s.get("agi", 0) + s.get("ap", 0) * 0.5)
        if slot in SHARE:
            tank = ("def" in s or "dodger" in s) and not ("critr" in s or "hitr" in s)
            if pts > 0 and not tank:
                arm_pts["caster" if caster else "phys"].append(pts / SHARE[slot])
            if "arm" in s and sub in ("cloth", "leather", "mail", "plate"):
                arm_val[sub].append(s["arm"] / SHARE[slot])
        else:
            kind = weapon_kind(slot, sub, caster)
            wpn_pts[kind].append(pts)
            if "dps" in s:
                wpn_dps[kind].append(s["dps"])
            if sub == "shield" and "arm" in s:
                arm_val["shield"].append(s["arm"])
    med = lambda v, d: statistics.median(v) if v else d
    # the budget a tier grows from: the top of Naxxramas's loot (NAXX_Q, a quantile), not its median, so Tier 4
    # beats the Naxxramas pieces a cat actually wears (its best) and not only an average one
    def top(v, d):
        if not v:
            return d
        v = sorted(v)
        x = NAXX_Q * (len(v) - 1)
        i = int(x)
        return v[i] + (v[min(i + 1, len(v) - 1)] - v[i]) * (x - i)
    # armour slots: Naxxramas's median for a slot worth 1 (head, chest, legs), casters' and fighters' apart
    # (tanking pieces left out: the cat doesn't tank)
    B = {"armor_c": top(arm_pts["caster"], 85), "armor_p": top(arm_pts["phys"], 62)}
    for kind, d in (("1h", 50), ("1h_c", 110), ("2h", 90), ("2h_c", 200), ("ranged", 24), ("wand", 25), ("hold", 49), ("shield", 35)):
        B[kind] = top(wpn_pts.get(kind, []), d)
    DPS = {}
    for kind, d in (("1h", 65), ("1h_c", 42), ("2h", 82), ("2h_c", 61), ("ranged", 60), ("wand", 114)):
        DPS[kind] = top(wpn_dps.get(kind, []), d)
    ARM = {k: med(arm_val.get(k, []), d) for k, d in (("cloth", 120), ("leather", 230), ("mail", 500), ("plate", 900), ("shield", 3600))}
    return naxx, B, DPS, ARM


def weapon_kind(slot, sub, caster):
    if sub == "shield":
        return "shield"
    if slot == "HOLD":
        return "hold"
    if sub == "wand":
        return "wand"
    if slot == "RANGED":
        return "ranged"
    if slot == "2H":
        return "2h_c" if caster else "2h"
    return "1h_c" if caster else "1h"


# ------------------------------------------------------------------ main
def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    data = sys.argv[1]
    R, TB, CL = (os.path.join(data, d) for d in ("retail", "tbc", "client"))
    ladder = ladder_numbers()
    naxx_tier, B, DPS, ARM = naxx_budget()

    # the client: displays and icons it has
    cdi = {r["ID"]: r for r in rd(os.path.join(CL, "CreatureDisplayInfo.csv"))}
    icons = {r["ID"]: r["FileName"] for r in rd(os.path.join(CL, "ManifestInterfaceData.csv")) if "icons" in r["FilePath"].lower()}

    # the live journal: raids, bosses, displays, loot
    inst = {r["Name_lang"]: r for r in rd(os.path.join(R, "JournalInstance.csv"))}
    enc = collections.defaultdict(list)
    for e in rd(os.path.join(R, "JournalEncounter.csv")):
        enc[e["JournalInstanceID"]].append(e)
    ecr = collections.defaultdict(list)
    for c in rd(os.path.join(R, "JournalEncounterCreature.csv")):
        ecr[c["JournalEncounterID"]].append(c)
    eit = collections.defaultdict(list)
    for i in rd(os.path.join(R, "JournalEncounterItem.csv")):
        eit[i["JournalEncounterID"]].append(i["ItemID"])

    # the Burning Crusade client: items, equip effects, sets, spells
    sp = {r["ID"]: r for r in rd(os.path.join(TB, "ItemSparse.csv"))}
    item = {r["ID"]: r for r in rd(os.path.join(TB, "Item.csv"))}
    effects, all_effects = collections.defaultdict(list), collections.defaultdict(list)
    for r in rd(os.path.join(TB, "ItemEffect.csv")):
        all_effects[r["ParentItemID"]].append(r["SpellID"])
        if r["TriggerType"] == "1":   # on equip
            effects[r["ParentItemID"]].append(r["SpellID"])
    speff = collections.defaultdict(list)
    for r in rd(os.path.join(TB, "SpellEffect.csv")):
        speff[r["SpellID"]].append(r)
    spells = {r["ID"]: r for r in rd(os.path.join(TB, "Spell.csv"))}
    sets = {r["ID"]: r for r in rd(os.path.join(TB, "ItemSet.csv"))}
    setspells = collections.defaultdict(list)
    for r in rd(os.path.join(TB, "ItemSetSpell.csv")):
        setspells[r["ItemSetID"]].append(r)
    names_disp = json.load(open(os.path.join(HERE, "creature_displays.json")))

    def real_stats(iid):
        """the item's real stats: {our stat or "conv" or "pct:<key>": amount}"""
        s = sp[iid]
        out = collections.Counter()
        for k in range(10):
            t = int(s.get("StatModifier_bonusStat_%d" % k) or -1)
            a = int(s.get("StatModifier_bonusAmount_%d" % k) or 0)
            if t >= 0 and a > 0 and t in TBC_STAT:
                out[TBC_STAT[t]] += a
        for spid in effects.get(iid, []):
            auras = set(int(e["EffectAura"] or 0) for e in speff.get(spid, []))
            # "damage and healing done by magical spells by up to X" is both auras (13 and 135): our spell power
            # counts for both, so only the healing above the damage is healing
            dmg = max([int(float(e["EffectBasePoints"] or 0)) + int(e["EffectDieSides"] or 0) for e in speff.get(spid, [])
                       if int(e["EffectAura"] or 0) == 13 and int(e["EffectMiscValue_0"] or 0) & 126] or [0])
            for e in speff.get(spid, []):
                if int(e["EffectAura"] or 0) == 124 and 99 in auras:
                    continue   # "attack power" is both auras: once
                if int(e["EffectAura"] or 0) == 135 and dmg > 0:
                    extra = int(float(e["EffectBasePoints"] or 0)) + int(e["EffectDieSides"] or 0) - dmg
                    if extra > 0:
                        out["heal"] += extra
                    continue
                aura = int(e["EffectAura"] or 0)
                amt = int(float(e["EffectBasePoints"] or 0)) + int(e["EffectDieSides"] or 0)
                if amt <= 0:
                    continue
                if aura in AURA_STAT:
                    if aura == 13 and int(e["EffectMiscValue_0"] or 0) & 126 == 0:
                        continue   # physical damage done: not a spell
                    out[AURA_STAT[aura]] += amt
                elif aura == 189:  # a rating through a spell
                    out["conv"] += amt
        return out

    def classes_of(iid):
        m = int(sp[iid]["AllowableClass"] or -1)
        if m in (-1, 0) or all(m & b for b, _ in CLASS_BITS):
            return None
        return [c for b, c in CLASS_BITS if m & b]

    def icon_of(iid):
        f = icons.get(item[iid]["IconFileDataID"])
        return f.lower().replace(".blp", "") if f else "inv_misc_questionmark"

    def slot_sub(iid):
        it = item[iid]
        cid, scid, inv = int(it["ClassID"]), int(it["SubclassID"]), int(sp[iid]["InventoryType"])
        slot = INV_SLOT.get(inv)
        if not slot:
            return None
        if cid == 2:
            sub = WEAPON_SUB.get(scid)
        elif cid == 4:
            sub = ARMOR_SUB.get(scid)
        else:
            return None
        if not sub:
            return None
        if slot == "BACK":
            sub = "cloth"
        return slot, sub

    def item_is_caster(iid):
        """a piece's main stat is spells: spell power or healing in any effect, spell ratings, or Intellect"""
        auras = set()
        for r in all_effects.get(iid, []):
            for e in speff.get(r, []):
                auras.add(int(e["EffectAura"] or 0))
        if auras & {13, 135, 85}:
            return True
        if auras & {99, 124}:
            return False
        s = sp[iid]
        types = set(int(s.get("StatModifier_bonusStat_%d" % k) or -1) for k in range(10))
        if types & {18, 21, 5, 6}:
            return True
        return False

    def set_role(ids):
        """a tier set's role from its pieces' real stats: "heal", "tank" or "dps" """
        tot = collections.Counter()
        for i in ids:
            tot.update(real_stats(i))
        if tot["heal"] > 1.5 * max(1, tot["sp"]) and tot["heal"] > tot["ap"]:
            return "heal"
        if tot["pct:def"] + tot["pct:dodger"] > 0.5 * (tot["pct:critr"] + tot["pct:hitr"] + tot["agi"] + tot["str"] * 0.5 + tot["sp"] + 1) \
                and tot["pct:def"] > 0:
            return "tank"
        return "dps"

    def our_stats(iid, step):
        """our stats string for a real item at a ladder step"""
        real = real_stats(iid)
        slot, sub = slot_sub(iid)
        mult = BUDGET_STEP ** step
        caster = (real["int"] + real["spi"] + real["sp"] + real["heal"] + real["mp5"] * 2) > (real["str"] + real["agi"] + real["ap"] * 0.5 + real["rap"] * 0.5)
        if slot in SHARE:
            budget = B["armor_c" if caster else "armor_p"] * SHARE[slot]
        else:
            budget = B[weapon_kind(slot, sub, caster)]
        pcts = [k[4:] for k in real if k.startswith("pct:")]
        budget *= mult * max(0.6, 1 - 0.1 * len([p for p in pcts if p != "blk"]))
        scal = {k: v for k, v in real.items() if not k.startswith("pct:")}
        pts = {k: v * TBC_W[k] for k, v in scal.items()}
        total = sum(pts.values())
        st = collections.OrderedDict()
        # weapons: damage first
        if sub in WEAPON_SUB.values() and slot != "HOLD":
            kind = weapon_kind(slot, sub, caster)
            dps = DPS.get(kind, DPS["1h"]) * mult
            spd = max(1.2, int(sp[iid]["ItemDelay"] or 2000) / 1000)
            st["min"] = round(dps * spd * 0.8)
            st["max"] = round(dps * spd * 1.2)
            st["spd"] = round(spd, 2)
            st["dps"] = round(dps, 2)
        if sub in ARM:
            st["arm"] = round(ARM[sub] * (SHARE.get(slot, 1) if sub != "shield" else 1) * mult)
        elif slot == "BACK":
            st["arm"] = round(ARM["cloth"] * 0.6 * mult)
        if total <= 0 or (slot == "TRINKET" and total < budget * 0.5):
            # a trinket whose real power was an effect we don't have (on use, on a hit): its budget goes to its
            # main stat, read from its effects and ratings
            key = "sp" if item_is_caster(iid) else "ap"
            pts = dict(pts)
            pts[key] = pts.get(key, 0) + max(budget - total, budget * 0.5)
            total = sum(pts.values())
        if total > 0:
            for k, p in sorted(pts.items(), key=lambda kv: -kv[1]):
                key = k if k != "conv" else ("sp" if caster else "ap")
                amt = budget * p / total / W[key]
                if amt >= 1:
                    st[key] = st.get(key, 0) + round(amt)
        for p in ("critr", "hitr", "def", "dodger", "blk"):
            if p in pcts:
                if p == "blk" and sub != "shield":
                    continue
                big = slot == "2H" or SHARE.get(slot, 0) >= 1
                st[p] = PCT_AMOUNT[p][1 if big else 0]
        return ",".join("%s=%s" % (k, ("%g" % v)) for k, v in st.items())

    # ---------------------------------------------------------------- zones and bosses
    base_tier = naxx_tier   # new zones go after Naxxramas (and after any zone a later drop appended)
    tiers_out, gear_out, token_rows, boss_tokens, report = [], [], {}, collections.defaultdict(list), []
    zone_index = base_tier
    used_items = set()
    for L in ladder:
        for rk in L["raids"]:
            jname, name, bg, lore, wings = RAIDS[rk]
            ji = inst[jname]
            es = sorted(enc[ji["ID"]], key=lambda e: int(e["OrderIndex"]))
            bosses, seen = [], set()
            for e in es:
                bname = BOSS_RENAME.get(e["Name_lang"], e["Name_lang"])
                if bname in seen:
                    continue
                seen.add(bname)
                crs = sorted(ecr[e["ID"]], key=lambda c: int(c["OrderIndex"]))
                disp = crs[0]["CreatureDisplayInfoID"] if crs else None
                bosses.append(dict(name=bname, display=disp, items=sorted(set(eit[e["ID"]]), key=int)))
            for (erk, before, bname, disp, loot) in EXTRA_BOSSES:
                if erk == rk:
                    at = next(i for i, b in enumerate(bosses) if b["name"] == before)
                    bosses.insert(at, dict(name=bname, display=disp, items=[str(i) for i in loot]))
            # a boss's display: its own when the client has it, else the stand-in
            for b in bosses:
                if b["display"] and b["display"] in cdi:
                    b["shown"], b["how"] = int(b["display"]), "own"
                else:
                    if b["name"] not in BOSS_STAND_IN:
                        sys.exit("no stand-in for " + b["name"])
                    d, what = BOSS_STAND_IN[b["name"]]
                    if str(d) not in cdi:
                        sys.exit("stand-in display %d for %s isn't in the client" % (d, b["name"]))
                    b["shown"], b["how"] = d, what
            # split into wings
            parts = []
            if wings:
                i = 0
                for suffix, zname, n in wings:
                    parts.append((rk + suffix, zname, bosses[i:i + n]))
                    i += n
                assert i == len(bosses), (rk, i, len(bosses))
            else:
                parts.append((rk, name, bosses))
            for wi, (zkey, zname, zb) in enumerate(parts):
                zone_index += 1
                mobs = []
                for mname, mdisp in TRASH[zkey]:
                    real = names_disp.get(mname)
                    d = real if real and str(real) in cdi else mdisp
                    if str(d) not in cdi:
                        sys.exit("trash display %d for %s isn't in the client" % (d, mname))
                    mobs.append((mname, d))
                tiers_out.append(dict(index=zone_index, key=zkey, name=zname, diff=L["diff"], art=bg, lore=lore, step=L["step"],
                                      raidKey=rk, raidName=name, wing=wi + 1, wings=len(parts), ilvl=L["ilvl"],
                                      bosses=[(b["name"], b["shown"]) for b in zb], mobs=mobs))
                for bi, b in enumerate(zb, start=1):
                    report.append((zname, b["name"], b["shown"], b["how"]))
                    kept = pick_loot(b["items"], sp, item, slot_sub)
                    for iid in b["items"]:
                        nm = sp.get(iid, {}).get("Display_lang", "")
                        m = TOKEN_RE.match(nm)
                        if m:
                            word, tierword, group = m.groups()
                            token_rows[int(iid)] = (nm, TOKEN_SLOT[word], group.lower(), TOKEN_TIER[tierword], L["step"])
                            boss_tokens[(zone_index, bi)].append(int(iid))
                    for iid in kept:
                        if iid in used_items:
                            continue   # an item two bosses list: the first keeps it
                        used_items.add(iid)
                        s = sp[iid]
                        slot, sub = slot_sub(iid)
                        q = min(4, int(s["OverallQualityID"]))
                        gear_out.append((int(iid), s["Display_lang"], icon_of(iid), q, L["ilvl"], slot, sub,
                                         our_stats(iid, L["step"]), zone_index, bi, classes_of(iid)))

    # ---------------------------------------------------------------- tier sets (what the tokens give)
    set_rows, piece_rows, token_pieces = [], [], collections.defaultdict(list)
    tokens_by_tier = collections.defaultdict(set)   # real tier -> {(slot, step)}
    for tid, (nm, slot, group, tier, step) in token_rows.items():
        tokens_by_tier[tier].add((slot, step))
    for sid, srow in sets.items():
        ids = [srow["ItemID_%d" % k] for k in range(17) if srow.get("ItemID_%d" % k, "0") not in ("0", "")]
        ids = [i for i in ids if i in sp and i in item]
        if not ids or "Gladiator" in srow["Name_lang"]:
            continue
        lv = set(int(sp[i]["ItemLevel"]) for i in ids)
        tier = None
        for t, want in TIER_SET_ILVL.items():
            want = want if isinstance(want, tuple) else (want,)
            if lv & set(want) and lv <= set(want) | {154, 146}:
                tier = t
        if not tier:
            continue
        if any(35 in [int(sp[i].get("StatModifier_bonusStat_%d" % k) or -1) for k in range(10)] for i in ids):
            continue   # resilience: a PvP set
        cls = classes_of(ids[0])
        if not cls or len(cls) != 1:
            continue
        cls = cls[0]
        role = set_role(ids)
        if role != "dps" and any(set_role(o) == "dps" and classes_of(o[0]) == [cls] for o in candidate_sets(sets, sp, item, tier, TIER_SET_ILVL)):
            continue   # a healing or tanking set: the cat fights, so its class's fighting set is the one
        members = []
        for i in ids:
            ss = slot_sub(i)
            if not ss:
                continue
            slot = ss[0]
            step = next((st for (sl, st) in tokens_by_tier[tier] if sl == slot), None)
            if step is None:
                continue
            members.append(i)
            group = next(g for g, cl in TOKEN_GROUPS.items() if cls in cl and ((tier < 6) == (g in ("hero", "champion", "defender"))))
            token_pieces[(step, slot, group)].append((cls, int(i)))
            if int(i) not in used_items:
                used_items.add(int(i))
                s = sp[i]
                ilvl = ladder[step - 1]["ilvl"]
                first_zone = min(t["index"] for t in tiers_out if t["step"] == step)
                piece_rows.append((int(i), s["Display_lang"], icon_of(i), 4, ilvl, slot, ss[1], our_stats(i, step), first_zone, -1, [cls]))
        if len(members) < 2:
            continue
        # the bonuses: their real text; plain stats are modelled (scaled like the pieces), the rest marked
        bonuses = []
        for r in sorted(setspells.get(sid, []), key=lambda r: int(r["Threshold"])):
            txt = spell_text(r["SpellID"], spells, speff)
            if txt:
                bonuses.append((int(r["Threshold"]), txt))
        set_rows.append((srow["Name_lang"], len(ids), [int(i) for i in members], bonuses, tier))

    # ---------------------------------------------------------------- write
    lines = []
    w = lines.append
    w("-- Generated by tools/make_raid_gear.py from wago.tools exports (the live journal, the Burning Crusade client")
    w("-- %s for item stats and sets, WoW: Forever's client %s for displays and icons). Do not edit by hand." % (TBC_BUILD, CLIENT_BUILD))
    w("-- The raids past Naxxramas (2.0): the ladder, its Adventure zones (TCF.TIERS rows after Naxxramas, so stage codes")
    w("-- and saves keep their meaning), each boss's real loot with our stat budget, tier tokens and tier sets.")
    w("-- Raids.lua has the rules; notes/2.0/raids.md the design.")
    w("local _, TCF = ...")
    w("")
    w("-- the ladder: step, key, label, expansion, drop, enemy level (difficulty), item level, stat budget (x Naxxramas), raids")
    w("TCF.RAID_LADDER = {")
    for L in ladder:
        w('  { step = %d, key = %s, name = %s, exp = %s, drop = %s, diff = %d, ilvl = %d, budget = %.4f, raids = { %s } },' % (
            L["step"], lua_str(L["key"]), lua_str(L["label"]), lua_str(L["exp"]), lua_str(L["drop"]), L["diff"], L["ilvl"], L["mult"],
            ", ".join(lua_str(r) for r in L["raids"])))
    w("}")
    w("-- raid key -> its name and its zones (wings), in order")
    w("TCF.RAIDS = {")
    for L in ladder:
        for rk in L["raids"]:
            zs = [t["key"] for t in tiers_out if t["raidKey"] == rk]
            w('  %s = { name = %s, step = %d, zones = { %s } },' % (rk, lua_str(RAIDS[rk][1]), L["step"], ", ".join(lua_str(z) for z in zs)))
    w("}")
    w("")
    w("-- the zones, appended to TCF.TIERS (GearData.lua) at fixed places after Naxxramas")
    w("local T = TCF.TIERS")
    w("assert(#T == %d, \"RaidData.lua: TCF.TIERS should end with Naxxramas (tier %d)\")" % (base_tier, base_tier))
    for t in tiers_out:
        w('T[%d] = { key = %s, name = %s, min = 60, max = 60, diff = %d, raid = true, art = %d, lore = %d, bg = %s, step = %d, raidKey = %s, wing = %d, wings = %d, ilvl = %d,' % (
            t["index"], lua_str(t["key"]), lua_str(t["name"]), t["diff"], t["art"], t["lore"], lua_str(RAID_BG[t["raidKey"]]), t["step"],
            lua_str(t["raidKey"]), t["wing"], t["wings"], t["ilvl"]))
        if t["wing"] == t["wings"]:
            # the zone holding the raid's last boss: its first clear gives each cat the raid's cosmetic set
            # (Adventure.lua calls TCF:GrantRaidSet(t.raidSet), CosmeticSets.lua)
            w("  raidSet = %s," % lua_str(t["raidKey"]))
        w("  bosses = { %s }," % ", ".join("{%s, %d}" % (lua_str(n), d) for n, d in t["bosses"]))
        w("  mobs = { %s } }" % ", ".join("{%s, %d}" % (lua_str(n), d) for n, d in t["mobs"]))
    w("")
    w("-- tier tokens: id = { name, slot, group, real tier, ladder step }; RAID_TOKEN_GROUPS: a group's classes")
    w("TCF.RAID_TOKEN_GROUPS = { %s }" % ", ".join('%s = "%s"' % (g, ",".join(c)) for g, c in TOKEN_GROUPS.items()))
    w("TCF.RAID_TOKENS = {")
    for tid in sorted(token_rows):
        nm, slot, group, tier, step = token_rows[tid]
        w('  [%d] = { %s, %s, %s, %d, %d },' % (tid, lua_str(nm), lua_str(slot), lua_str(group), tier, step))
    w("}")
    w("-- the tokens each boss drops: [tier][boss] = { token ids }")
    w("TCF.RAID_BOSS_TOKENS = {")
    by_t = collections.defaultdict(dict)
    for (ti, bi), lst in boss_tokens.items():
        by_t[ti][bi] = lst
    for ti in sorted(by_t):
        w("  [%d] = { %s }," % (ti, ", ".join("[%d] = { %s }" % (bi, ", ".join(str(x) for x in sorted(set(l)))) for bi, l in sorted(by_t[ti].items()))))
    w("}")
    w("-- the set piece a token gives each class: [step][slot][group] = { CLASS = { item ids (one a set) } }")
    w("TCF.RAID_TOKEN_PIECES = {")
    by_step = collections.defaultdict(lambda: collections.defaultdict(dict))
    for (step, slot, group), lst in token_pieces.items():
        cl = collections.defaultdict(list)
        for c, i in lst:
            if i not in cl[c]:
                cl[c].append(i)
        by_step[step][slot][group] = cl
    for step in sorted(by_step):
        w("  [%d] = {" % step)
        for slot in sorted(by_step[step]):
            w("    %s = { %s }," % (slot, ", ".join("%s = { %s }" % (g, ", ".join("%s = { %s }" % (c, ", ".join(str(i) for i in sorted(v))) for c, v in sorted(cl.items())))
                                                   for g, cl in sorted(by_step[step][slot].items()))))
        w("  },")
    w("}")
    w("")
    w("-- the raid wands' damage schools (Raids.lua adds them to TCF.WAND_SCHOOL)")
    SCHOOL = {1: "holy", 2: "fire", 3: "nature", 4: "frost", 5: "shadow", 6: "arcane"}
    wands = []
    for row in sorted(gear_out + piece_rows):
        if row[6] == "wand":
            dt = int(sp[str(row[0])].get("DamageType") or 0)
            school = SCHOOL.get(dt) or ("holy" if re.search(r"Naaru|Light|Holy", row[1]) else "arcane")
            wands.append("[%d]=%s" % (row[0], lua_str(school)))
    w("TCF.RAID_WAND_SCHOOL = { %s }" % ", ".join(wands))
    w("")
    w("-- Items: id, name, icon (\"inv_\" left out; \"!\" first: the whole name), slot, type, stats, tier, boss (-1: a tier set")
    w("-- piece, only from its token; its tier is the first zone of its ladder step), classes. Every piece is Epic, of its")
    w("-- zone's item level, for level 60 (written once here to keep the file small)")
    w("local A = TCF.AddRaidGear")
    w("local function G(id, name, icon, slot, sub, stats, tier, boss, cls)")
    w("  if icon:sub(1, 1) == \"!\" then icon = icon:sub(2) else icon = \"inv_\" .. icon end")
    w("  return A(id, name, icon, 4, TCF.TIERS[tier].ilvl, 60, slot, sub, stats, tier, boss, 0, cls)")
    w("end")
    zone_ilvl = {t["index"]: t["ilvl"] for t in tiers_out}
    for row in sorted(gear_out + piece_rows):
        iid, nm, icon, q, ilvl, slot, sub, st, ti, bi, cls = row
        assert q == 4 and ilvl == zone_ilvl[ti], (iid, q, ilvl, ti)
        icon = icon[4:] if icon.startswith("inv_") else "!" + icon
        w("G(%d,%s,%s,%s,%s,%s,%d,%d%s)" % (iid, lua_str(nm), lua_str(icon), lua_str(slot), lua_str(sub), lua_str(st),
                                          ti, bi, ("," + lua_str(",".join(cls))) if cls else ""))
    w("")
    w("-- tier sets: name, pieces in the set, member ids, bonuses { pieces, text, stat, amount } (no stat: no effect on the cat)")
    w("local S = TCF.AddRaidSet")
    for nm, total, members, bonuses, tier in set_rows:
        bl = []
        for n, txt in bonuses:
            bl.append("{%d,%s}" % (n, lua_str(txt)))
        w("S({ name = %s, total = %d, items = {%s}, bonuses = {%s} })" % (lua_str(nm), total, ",".join(str(i) for i in members), ", ".join(bl)))
    open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")

    # ---------------------------------------------------------------- report
    print("ladder:", [(L["label"], L["diff"], L["ilvl"], round(L["mult"], 3)) for L in ladder])
    print("Naxxramas budget:", {k: round(v, 1) for k, v in B.items()}, "dps:", {k: round(v, 1) for k, v in DPS.items()}, "armour:", {k: round(v) for k, v in ARM.items()})
    print("zones:", len(tiers_out), "bosses:", sum(len(t["bosses"]) for t in tiers_out), "items:", len(gear_out), "set pieces:", len(piece_rows),
          "tokens:", len(token_rows), "sets:", len(set_rows))
    print("bosses with a stand-in model:")
    for zn, bn, d, how in report:
        print("  %-30s %-28s %7d  %s" % (zn, bn, d, how))
    print("size KB:", os.path.getsize(OUT) // 1024)


def candidate_sets(sets, sp, item, tier, levels):
    """the member id lists of the sets of one real tier (any class)"""
    want = levels[tier] if isinstance(levels[tier], tuple) else (levels[tier],)
    out = []
    for srow in sets.values():
        ids = [srow["ItemID_%d" % k] for k in range(17) if srow.get("ItemID_%d" % k, "0") not in ("0", "")]
        ids = [i for i in ids if i in sp and i in item]
        if ids and "Gladiator" not in srow["Name_lang"] and set(int(sp[i]["ItemLevel"]) for i in ids) & set(want):
            out.append(ids)
    return out


def pick_loot(ids, sp, item, slot_sub):
    """the pieces kept for a boss: equippable gear of Rare or better, at most MAX_LOOT, spread over groups"""
    cands = []
    for iid in ids:
        if iid not in sp or iid not in item:
            continue
        if int(sp[iid]["OverallQualityID"]) < 3:
            continue
        if TOKEN_RE.match(sp[iid]["Display_lang"]):
            continue
        ss = slot_sub(iid)
        if not ss:
            continue
        cands.append((iid, ss))
    if len(cands) <= MAX_LOOT:
        return [c[0] for c in cands]
    groups = collections.OrderedDict()
    for iid, (slot, sub) in cands:
        g = sub if sub in ("cloth", "leather", "mail", "plate") and slot != "BACK" else ("weapon" if slot in ("1H", "2H", "MH", "OH", "RANGED") else "misc")
        groups.setdefault(g, []).append(iid)
    out = []
    while len(out) < MAX_LOOT:
        for g in list(groups):
            if groups[g] and len(out) < MAX_LOOT:
                out.append(groups[g].pop(0))
        if not any(groups.values()):
            break
    return sorted(out, key=int)


TOK = re.compile(r"\$(\d*)([smdtoa])(\d)")
def spell_text(spid, spells, speff):
    s = spells.get(spid)
    if not s or not s["Description_lang"]:
        return None
    txt = s["Description_lang"]

    def val(sid, kind, n):
        sid = sid or spid
        for e in speff.get(sid, []):
            if int(e["EffectIndex"]) == int(n) - 1:
                v = int(float(e["EffectBasePoints"] or 0)) + int(e["EffectDieSides"] or 0)
                if kind == "o":
                    return abs(v)
                return abs(v)
        return None
    # ${expr}: $m1/-10 style arithmetic
    def expr(m):
        e = m.group(1)
        e2 = re.sub(r"\$(\d*)[sm](\d)", lambda x: str(val(x.group(1), "s", x.group(2)) or 0), e)
        try:
            v = abs(eval(e2, {"__builtins__": {}}))
            return ("%g" % round(v, 1))
        except Exception:
            return "some"
    def expr_dec(m):
        v = expr(m)
        try:
            return ("%." + m.group(2) + "f") % float(v)
        except ValueError:
            return v
    txt = re.sub(r"\$\{([^}]*)\}\.(\d)", expr_dec, txt)
    txt = re.sub(r"\$\{([^}]*)\}", expr, txt)
    txt = re.sub(r"\$/(\d+);(\d*)[sm](\d)", lambda m: "%g" % ((val(m.group(2), "s", m.group(3)) or 0) / int(m.group(1))), txt)
    txt = re.sub(r"\$\?[a-z]+\[([^\]]*)\]\[([^\]]*)\]", lambda m: m.group(1), txt)
    txt = re.sub(r"\$\?[a-z0-9]+\[([^\]]*)\]\[([^\]]*)\]", lambda m: m.group(1), txt)
    txt = re.sub(r"\$(\d*)d", "a short time", txt)
    txt = re.sub(r"\$(\d*)[sm](\d)", lambda m: str(val(m.group(1), "s", m.group(2)) or "some"), txt)
    txt = re.sub(r"\$(\d*)o(\d)", lambda m: str(val(m.group(1), "o", m.group(2)) or "some"), txt)
    txt = re.sub(r"\$[lL]([^:;]*):([^;]*);", lambda m: m.group(2), txt)
    txt = re.sub(r"\$\w+", "", txt)
    txt = re.sub(r"\b(a|an) % chance", "a chance", txt)
    return clean_text(txt)


if __name__ == "__main__":
    main()

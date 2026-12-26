#!/usr/bin/env python3
"""Solitaire (Klondike) for the Casino: the reference deal, the plain player and the solver, and the Daily Deal
lists in SolitaireDeals.lua.

The deal is the addon's (Solitaire.lua TCF.SolDeal): Park-Miller as Core.lua's seededRandom (TCF.SeededRandom),
then a Fisher-Yates shuffle over the blackjack card codes 1-52 (rank = (c - 1) % 13 + 1, suit = (c - 1) // 13 + 1:
spades, hearts, clubs, diamonds), dealt the standard way: row by row, column 1 gets 1 card ... column 7 gets 7,
the last card of each column face up, the other 24 in the stock (the last one is the top).

The plain player (greedy) never looks under a face-down card: each turn it takes the first move, in a fixed
order, that leads somewhere it has not been. Solitaire.lua's TCF.SolGreedy is the same player, move for move
(tools/tests/test_solitaire.py checks they agree), and Easy games are deals it wins.

The solver sees every card (face-down ones too) and searches depth first with the plain player's move order;
it proves a deal can be won. The Daily Deal lists hold only deals that are proven, graded by how hard they were:
  easy    Draw 1, the plain player wins it
  medium  Draw 1, the plain player fails, the solver needs fewer than MEDIUM_STEPS steps
  tricky  Draw 1, the solver needs MEDIUM_STEPS to LIMIT steps
  expert  Draw 3, the plain player fails, the solver wins within LIMIT steps
Each entry is { seed, par } (par: the solver's number of moves, draws included). The lists only ever grow and are
never reordered, so every version of the addon deals the same Daily Deal on the same day. Daily seeds are below
2^30; practice games (Easy, Classic, Hard) use seeds from 2^30 up, so no practice game is a Daily Deal.

usage:
  solitaire_deals.py build [--workers N] [--easy N] [--medium N] [--tricky N] [--expert N]
      grow the lists in SolitaireDeals.lua to these sizes (default 105 / 105 / 105 / 53, one year), keeping
      every entry already there; candidates are tried in order after the last one used
  solitaire_deals.py check [count]   re-solve the first entries of each list (they must still win)
  solitaire_deals.py deal <seed>     print a deal
"""
import os, sys, time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "SolitaireDeals.lua")
PARK = 2147483647
LIMIT, MEDIUM_STEPS, GREEDY_STEPS = 60000, 8000, 4000
SEED_SPACE = 2 ** 30 - 1      # Daily seeds are 1 .. 2^30 - 1
MULT = 2654435761             # candidate k's seed: 1 + (k * MULT + offset) % SEED_SPACE (MULT is prime, so no repeats)
OFFSET = {1: 0, 3: 777777}


def candidate_seed(k, draw):
    return 1 + (k * MULT + OFFSET[draw]) % SEED_SPACE


def rng(seed):
    s = seed % PARK
    if s <= 0:
        s += PARK - 1

    def r(n):
        nonlocal s
        s = (s * 16807) % PARK
        return s % n + 1
    return r


def rank(c): return (c - 1) % 13 + 1
def suit(c): return (c - 1) // 13 + 1
def red(c): return suit(c) in (2, 4)
def fits(c, onto): return rank(c) == rank(onto) - 1 and red(c) != red(onto)


def shuffled(seed):
    r = rng(seed)
    d = list(range(1, 53))
    for i in range(52, 1, -1):
        j = r(i)
        d[i - 1], d[j - 1] = d[j - 1], d[i - 1]
    return d


def deal(seed):
    """down[7], up[7] (tuples, the last is the top) and the stock (the last is the top)"""
    d = shuffled(seed)
    tab = [[] for _ in range(7)]
    k = 0
    for row in range(7):
        for col in range(row, 7):
            tab[col].append(d[k]); k += 1
    return [tuple(t[:-1]) for t in tab], [(t[-1],) for t in tab], tuple(d[k:])


class Klondike:
    """state: (tab, stock, waste, found, passes); tab = 7 x (down, up)"""

    def __init__(self, draw, passes=None):
        self.draw, self.passes = draw, passes

    def start(self, seed):
        down, up, stock = deal(seed)
        return (tuple((down[i], up[i]) for i in range(7)), stock, (), (0, 0, 0, 0), 0)

    @staticmethod
    def key(st):
        tab, stock, waste, f, p = st
        return (tuple(sorted(tab)), stock, waste, f)

    def moves(self, st):
        """every move worth trying, best first: (priority, kind, ...). The order is Solitaire.lua's too."""
        tab, stock, waste, f, p = st
        out = [[] for _ in range(9)]
        if waste:
            c = waste[-1]
            if f[suit(c) - 1] == rank(c) - 1:
                out[0].append(("wf",))
        for i, (dn, u) in enumerate(tab):
            if u:
                c = u[-1]
                if f[suit(c) - 1] == rank(c) - 1:
                    out[1 if len(u) == 1 and dn else 0].append(("tf", i))
        # tableau to tableau: a whole face-up run, or part of one that frees a card for its foundation
        for i, (dn, u) in enumerate(tab):
            for k in range(len(u)):
                c = u[k]
                whole = k == 0
                if not whole:
                    under = u[k - 1]
                    if f[suit(under) - 1] != rank(under) - 1:
                        continue
                for j, (dn2, u2) in enumerate(tab):
                    if j == i:
                        continue
                    if u2:
                        if fits(c, u2[-1]):
                            out[2 if (whole and dn) else 4].append(("tt", i, k, j))
                    elif not dn2 and rank(c) == 13 and not (whole and not dn):
                        out[3].append(("tt", i, k, j))
                        break   # one empty column is as good as another
        if waste:
            c = waste[-1]
            for j, (dn2, u2) in enumerate(tab):
                if u2 and fits(c, u2[-1]):
                    out[5].append(("wt", j))
                elif not u2 and not dn2 and rank(c) == 13:
                    out[5].append(("wt", j)); break
        if stock:
            out[6].append(("draw",))
        elif waste and (self.passes is None or p + 1 < self.passes):
            out[7].append(("redeal",))
        for s in range(4):
            if f[s] >= 3:
                c = s * 13 + f[s]
                for j, (dn2, u2) in enumerate(tab):
                    if u2 and fits(c, u2[-1]):
                        out[8].append(("ft", s, j))
        return [(pr,) + m for pr in range(9) for m in out[pr]]

    def apply(self, st, m):
        tab, stock, waste, f, p = st
        tab = list(tab); f = list(f)
        kind = m[1]

        def flip(i):
            dn, u = tab[i]
            if not u and dn:
                tab[i] = (dn[:-1], (dn[-1],))
        if kind == "wf":
            c = waste[-1]; waste = waste[:-1]; f[suit(c) - 1] += 1
        elif kind == "tf":
            i = m[2]; dn, u = tab[i]; c = u[-1]; tab[i] = (dn, u[:-1]); f[suit(c) - 1] += 1; flip(i)
        elif kind == "tt":
            i, k, j = m[2], m[3], m[4]
            dn, u = tab[i]; run = u[k:]; tab[i] = (dn, u[:k])
            dn2, u2 = tab[j]; tab[j] = (dn2, u2 + run); flip(i)
        elif kind == "wt":
            j = m[2]; c = waste[-1]; waste = waste[:-1]; dn2, u2 = tab[j]; tab[j] = (dn2, u2 + (c,))
        elif kind == "draw":
            n = min(self.draw, len(stock))
            take = stock[-n:]
            waste = waste + tuple(reversed(take)); stock = stock[:-n]
        elif kind == "redeal":
            stock = tuple(reversed(waste)); waste = (); p += 1
        elif kind == "ft":
            s, j = m[2], m[3]; c = s * 13 + f[s]; f[s] -= 1
            dn2, u2 = tab[j]; tab[j] = (dn2, u2 + (c,))
        return (tuple(tab), stock, waste, tuple(f), p)


def greedy(seed, draw, passes=None, steps=GREEDY_STEPS):
    """the plain player: (won, cards home, moves made). It never plays a foundation card back to the tableau."""
    K = Klondike(draw, passes)
    st = K.start(seed)
    seen = set()
    n = 0
    for _ in range(steps):
        if sum(st[3]) == 52:
            break
        nxt = None
        for m in K.moves(st):
            if m[0] == 8:
                continue
            ns = K.apply(st, m)
            if K.key(ns) not in seen:
                nxt = ns; break
        if not nxt:
            break
        seen.add(K.key(st))
        st = nxt; n += 1
    return sum(st[3]) == 52, sum(st[3]), n


def solve(seed, draw, limit=LIMIT):
    """(won, par moves, steps) by depth-first search over every card, face-down ones too"""
    K = Klondike(draw)
    st = K.start(seed)
    seen = {K.key(st)}
    its, states, path = [iter(K.moves(st))], [st], 0
    steps = 0
    while its:
        if sum(states[-1][3]) == 52:
            return True, path, steps
        if steps > limit:
            return False, None, steps
        m = next(its[-1], None)
        if m is None:
            its.pop(); states.pop(); path -= 1
            continue
        ns = K.apply(states[-1], m)
        k = K.key(ns)
        if k in seen:
            continue
        seen.add(k)
        steps += 1
        path += 1
        states.append(ns)
        its.append(iter(K.moves(ns)))
    return False, None, steps


def grade(job):
    """job (k, draw) -> (k, draw, seed, tier or None, par)"""
    k, draw = job
    seed = candidate_seed(k, draw)
    g = greedy(seed, draw)[0]
    if draw == 1 and g:
        # the plain player's win proves it; par is the solver's when it is quick, else the player's moves
        ok, par, steps = solve(seed, 1, MEDIUM_STEPS)
        return k, draw, seed, "easy", par if ok else greedy(seed, 1)[2]
    if g:
        return k, draw, seed, None, None      # a Draw 3 deal the plain player wins is not Expert
    ok, par, steps = solve(seed, draw)
    if not ok:
        return k, draw, seed, None, None
    if draw == 3:
        return k, draw, seed, "expert", par
    return k, draw, seed, ("medium" if steps < MEDIUM_STEPS else "tricky"), par


TIERS = ("easy", "medium", "tricky", "expert")


def read_lists():
    lists = {t: [] for t in TIERS}
    nxt = {1: 1, 3: 1}
    if not os.path.exists(OUT):
        return lists, nxt
    import re
    src = open(OUT, encoding="utf-8").read()
    for draw in (1, 3):
        m = re.search(r"next%d = (\d+)" % draw, src)
        if m:
            nxt[draw] = int(m.group(1))
    for t in TIERS:
        m = re.search(r"\b%s = \{(.*?)\n  \}" % t, src, re.S)
        if m:
            lists[t] = [(int(a), int(b)) for a, b in re.findall(r"\{ (\d+), (\d+) \}", m.group(1))]
    return lists, nxt


def write_lists(lists, nxt):
    o = ["-- TapCatForever: the Solitaire Daily Deals (generated by tools/solitaire_deals.py build: do not edit by hand).",
         "-- Each list is { seed, par }: a deal the solver has won (par: its number of moves, draws included). Lists only",
         "-- grow, never reorder, so every version deals the same Daily Deal on the same day (Solitaire.lua TCF.Sol.DailyDeal).",
         "--   easy    Draw 1, the plain player (TCF.SolGreedy) wins it",
         "--   medium  Draw 1, the solver needs fewer than %s steps" % format(MEDIUM_STEPS, ","),
         "--   tricky  Draw 1, harder than that (the solver needs at most %s)" % format(LIMIT, ","),
         "--   expert  Draw 3, the plain player fails and the solver wins",
         "-- next1, next3: the next candidate the generator tries for Draw 1 and Draw 3.",
         "local ADDON, TCF = ...",
         "TCF.SOL_DEALS = {",
         "  next1 = %d, next3 = %d," % (nxt[1], nxt[3])]
    for t in TIERS:
        o.append("  %s = {" % t)
        row = []
        for i, (s, p) in enumerate(lists[t]):
            row.append("{ %d, %d }," % (s, p))
            if len(row) == 6:
                o.append("    " + " ".join(row)); row = []
        if row:
            o.append("    " + " ".join(row))
        o.append("  },")
    o.append("}")
    open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(o) + "\n")


def build(want, workers):
    from multiprocessing import Pool
    lists, nxt = read_lists()
    t0 = time.time()
    need1 = lambda: any(len(lists[t]) < want[t] for t in ("easy", "medium", "tricky"))
    need3 = lambda: len(lists["expert"]) < want["expert"]
    with Pool(workers) as pool:
        for draw, need in ((1, need1), (3, need3)):
            while need():
                batch = [(k, draw) for k in range(nxt[draw], nxt[draw] + workers * 8)]
                # results in candidate order, so the lists never depend on which worker was faster
                for k, d, seed, tier, par in pool.map(grade, batch):
                    if tier and len(lists[tier]) < want[tier]:
                        lists[tier].append((seed, par))
                    nxt[draw] = k + 1
                    if not need():
                        break
                write_lists(lists, nxt)
                print("draw %d: candidate %d, %s  (%.0fs)" % (draw, nxt[draw], " ".join("%s %d" % (t, len(lists[t])) for t in TIERS), time.time() - t0), flush=True)
    write_lists(lists, nxt)


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); return 0
    if a[0] == "deal":
        down, up, stock = deal(int(a[1]))
        for i in range(7):
            print(i + 1, down[i], up[i])
        print("stock", stock)
        return 0
    if a[0] == "check":
        n = int(a[1]) if len(a) > 1 else 5
        lists, _ = read_lists()
        bad = 0
        for t in TIERS:
            for seed, par in lists[t][:n]:
                draw = 3 if t == "expert" else 1
                ok = (t == "easy" and greedy(seed, 1)[0]) or solve(seed, draw)[0]
                print(t, seed, par, "ok" if ok else "NOT WON")
                bad += not ok
        return 1 if bad else 0
    if a[0] == "build":
        want = {"easy": 105, "medium": 105, "tricky": 105, "expert": 53}
        workers = 2
        i = 1
        while i < len(a):
            if a[i] == "--workers":
                workers = int(a[i + 1]); i += 2
            elif a[i].lstrip("-") in want:
                want[a[i].lstrip("-")] = int(a[i + 1]); i += 2
            else:
                print("unknown option", a[i]); return 2
        build(want, workers)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())

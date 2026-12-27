# fits Elo ratings for the levels: logistic model, Stockfish anchors fixed at their UCI_Elo,
# one virtual draw added per pairing (keeps 12-0 results finite)
import json, math, collections, sys
games = [json.loads(l) for l in open(sys.argv[1] if len(sys.argv) > 1 else __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "..", "..", "notes", "chess", "calibration_games.jsonl"))]
pair = collections.defaultdict(lambda: [0.0, 0])
for g in games:
    pair[(g["a"], g["b"])][0] += g["score"]; pair[(g["a"], g["b"])][1] += 1
players = sorted({p for k in pair for p in k})
R = {p: (int(p[2:]) if p.startswith("SF") else 1000.0) for p in players}
fixed = {p for p in players if p.startswith("SF")}
if not fixed:  # no anchor: pin L4 at 1200
    fixed = {"L4"}; R["L4"] = 1200.0
def E(a, b): return 1 / (1 + 10 ** ((R[b] - R[a]) / 400))
for it in range(20000):
    grad = collections.defaultdict(float)
    for (a, b), (s, n) in pair.items():
        s2, n2 = s + 0.5, n + 1
        e = E(a, b)
        grad[a] += s2 - n2 * e; grad[b] -= s2 - n2 * e
    for p in players:
        if p not in fixed: R[p] += 4 * grad[p]
for (a, b), (s, n) in sorted(pair.items()):
    print("%-7s vs %-7s %4.1f / %2d  (expected by fit %4.1f)" % (a, b, s, n, n * E(a, b)))
# standard errors from the Fisher information (diagonal approximation)
info = collections.defaultdict(float)
for (a, b), (s, n) in pair.items():
    e = E(a, b); w = (n + 1) * e * (1 - e) * (math.log(10) / 400) ** 2
    info[a] += w; info[b] += w
for p in sorted(players, key=lambda p: R[p]):
    se = "" if p in fixed else "+- %d" % round(1 / math.sqrt(info[p])) if info[p] > 0 else ""
    print("%-7s %5d %s" % (p, round(R[p]), se))

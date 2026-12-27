# plays games: our levels against each other or against Stockfish (UCI_LimitStrength), simulated 60 fps
# usage: match.py <A> <B> <games> <outfile> [seed] ; A/B = "L<n>" or "SF<elo>"
import sys, subprocess, random, json, time, os, shutil
STOCKFISH = os.environ.get("STOCKFISH") or shutil.which("stockfish") or "/usr/games/stockfish"
from eng import load
A, B, NG, OUT = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
SEED = int(sys.argv[5]) if len(sys.argv) > 5 else os.getpid()
L, T = load()
L.execute("math.randomseed(%d)" % SEED)
start = L.eval("function(g, l, s) return T.ChessAI.Start(g, l, { searcher = s }) end")
newS = L.eval("function() return T.ChessAI.NewSearcher() end")
newGame = L.eval("function() return T.Chess.NewGame() end")
run = L.globals()._runJob

class SF:
    def __init__(self, elo):
        self.p = subprocess.Popen([STOCKFISH], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self.send("uci"); self.wait("uciok")
        self.send("setoption name Threads value 1"); self.send("setoption name Hash value 16")
        self.send("setoption name UCI_LimitStrength value true"); self.send("setoption name UCI_Elo value %d" % elo)
        self.send("isready"); self.wait("readyok")
    def send(self, s): self.p.stdin.write(s + "\n")
    def wait(self, tok):
        while True:
            l = self.p.stdout.readline()
            if l.startswith(tok): return l
    def move(self, moves):
        self.send("position startpos moves " + " ".join(moves) if moves else "position startpos")
        self.send("go movetime 200")
        return self.wait("bestmove").split()[1]
    def new(self): self.send("ucinewgame"); self.send("isready"); self.wait("readyok")

def player(spec):
    if spec.startswith("SF"):
        sf = SF(int(spec[2:]))
        return ("sf", sf)
    lvl, _, repo = spec[1:].partition("@")
    if repo:
        os.environ["REPO"] = repo
        L2, T2 = load(); L2.execute("math.randomseed(%d)" % (SEED + 7))
        os.environ.pop("REPO")
    else:
        L2 = L
    st = L2.eval("function(f, mv, l) local t = {} for w in mv:gmatch('%S+') do t[#t+1] = w end return T.ChessAI.Start({ fen = f, moves = t }, l, { searcher = _S%d }) end" % id(L2) if False else "function(f, mv, l, s) local t = {} for w in mv:gmatch('%S+') do t[#t+1] = w end return T.ChessAI.Start({ fen = f, moves = t }, l, { searcher = s }) end")
    srch = L2.eval("T.ChessAI.NewSearcher()")
    return ("ai", (int(lvl), srch, st, L2.globals()._runJob))

class Judge(SF):
    def __init__(self):
        self.p = subprocess.Popen([STOCKFISH], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self.send("uci"); self.wait("uciok"); self.send("setoption name Threads value 1"); self.send("isready"); self.wait("readyok")
    def eval(self, moves):
        # white's view, in centipawns (mate = +-10000)
        self.send("position startpos moves " + " ".join(moves) if moves else "position startpos")
        self.send("go depth 9")
        sc = 0
        while True:
            l = self.p.stdout.readline()
            if " score " in l:
                t = l.split(); i = t.index("score")
                sc = int(t[i+2]) if t[i+1] == "cp" else (10000 if int(t[i+2]) > 0 else -10000)
            if l.startswith("bestmove"): break
        return sc if len(moves) % 2 == 0 else -sc
judge = Judge()
PA, PB = player(A), player(B)
res = []
for g in range(NG):
    white, black = (PA, PB) if g % 2 == 0 else (PB, PA)
    game = newGame(); moves = []
    for p in (white, black):
        if p[0] == "sf": p[1].new()
    status = "play"; streak = 0; lastsign = True; adjudicated = None
    while True:
        st = game.Status(game)
        status = st[0] if isinstance(st, tuple) else st
        if status != "play" or len(moves) >= 240: break
        p = white if len(moves) % 2 == 0 else black
        if p[0] == "sf": mv = p[1].move(moves)
        else:
            lvl, srch, st, rj = p[1]
            job = st(game.StartFEN(game), " ".join(moves), lvl, srch); mv = rj(job, 60)
        rec = game.Move(game, mv)
        if not rec: raise SystemExit("illegal move %s by %s after %s" % (mv, p, moves))
        moves.append(mv)
        # adjudication: a side 7 pawns up (full-strength Stockfish, depth 9) for 6 plies in a row wins
        if len(moves) >= 20:
            e = judge.eval(moves)
            streak = (streak + 1) if abs(e) >= 700 and (streak == 0 or (e > 0) == lastsign) else (1 if abs(e) >= 700 else 0)
            lastsign = e > 0
            if streak >= 6:
                adjudicated = "w" if e > 0 else "b"
                break
    st = game.Status(game)
    winner = st[1] if isinstance(st, tuple) else None
    if adjudicated: winner, status = adjudicated, "adjudicated"
    elif winner is None and status == "play": status = "cap"
    # score for A
    aw = (g % 2 == 0)
    sa = 0.5 if winner is None else (1.0 if (winner == "w") == aw else 0.0)
    res.append({"a": A, "b": B, "score": sa, "status": status, "plies": len(moves), "moves": " ".join(moves)})
    with open(OUT, "a") as f: f.write(json.dumps(res[-1]) + "\n")
    print(A, B, g, status, sa, len(moves), flush=True)

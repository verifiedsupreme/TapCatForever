# Chess against another player (ChessPlay.lua): two (or three) simulated clients pass addon messages, on the
# group channel or as whispers. Challenge, decline, accept, moves with their numbers and position hashes, both
# boards the same after every move, draw offered and declined then agreed, resign, the 5-minute claim when the
# other player goes away (a win, or an abort before 2 moves), a /reload in the middle of a game that resumes and
# catches up, a timed game whose clock runs out, bad and spoofed messages (never a crash, never a wrong move, a
# resync instead), a challenge to an old client that never answers, and the same rating changes on both screens.
# Also the rating maths (CP.Change, K 40 then 20, provisional) and the realm board's chess block (L3).
# Run on its own:  python3 /path/to/run_one.py <repo> <seed> test_chess_pvp
import os, re, random

CLIENT = r'''
_out = {}
C_ChatInfo.SendAddonMessage = function(p, msg, ch, target)
  if _sendResult == 0 then table.insert(_out, { p, msg, ch, target or "" }) end
  return _sendResult
end
function _takeOut() local o = _out; _out = {}; return o end
function _deliver(p, msg, sender, chan) _fire("CHAT_MSG_ADDON", p, msg, chan, sender, "", 0, 0, "", 0) end
function _ser(v)
  local t = type(v)
  if t == "string" then return string.format("%q", v) end
  if t == "number" or t == "boolean" then return tostring(v) end
  if t ~= "table" then return "nil" end
  local parts = {}
  for k, x in pairs(v) do
    local tk = type(k)
    if (tk == "string" or tk == "number") and type(x) ~= "function" then parts[#parts + 1] = "[" .. _ser(k) .. "]=" .. _ser(x) end
  end
  return "{" .. table.concat(parts, ",") .. "}"
end
function _dbString() setmetatable(TapCatForeverDB, nil); return _ser(TapCatForeverDB) end
local CP = TapCatForever.ChessPlay
function _n(k) local d = CP.net; if not d then return nil end; return d[k] end
function _fen() local d = CP.net; return d and d.g and d.g:FEN() or "" end
function _ply() local d = CP.net; return d and d.g and d.g:Ply() or -1 end
function _turnMine() local d = CP.net; return d and d.g and d.g:Turn() == d.color end
function _chg(k) local d = CP.net; return d and d.change and d.change[k] end
function _pvp(k) return TapCatForever:ChessData().pvp[k] end
'''

def ck(c, m):
    if not c: raise AssertionError(m)

def _client(load_addon, name, seed, db=None):
    lua = load_addon(login=False)
    lua.execute(CLIENT)
    lua.execute('_charName = "%s"; math.randomseed(%d)' % (name, (seed + sum(map(ord, name)) * 7919) % 2147483647))
    if db: lua.execute("TapCatForeverDB = loadstring(%r)()" % ("return " + db))
    lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    return lua

class Net:
    def __init__(self, load_addon, seed):
        self.load_addon, self.seed = load_addon, seed
        self.c, self.log = {}, []
        self.mute = set()      # these clients' messages are lost (gone away)
        self.deaf = set()      # these clients hear nothing
    def add(self, name, db=None):
        self.c[name] = _client(self.load_addon, name, self.seed, db)
        return self.c[name]
    def group(self, names):
        for n in self.c:
            if n not in names and self.grouped(n): self.c[n].execute('_group = nil; _fire("GROUP_ROSTER_UPDATE")')
        for n in names:
            others = [o for o in names if o != n]
            units = ", ".join('party%d = { "%s", "Forever" }' % (i + 1, o) for i, o in enumerate(others))
            self.c[n].execute("_group = { %s }; _raid = false" % units)
        for n in names: self.c[n].execute('_fire("GROUP_ROSTER_UPDATE")')
        self.pump(12)
    def grouped(self, n): return self.c[n].eval("_group ~= nil")
    def deliver(self):
        moved = True
        while moved:
            moved = False
            for name, lua in list(self.c.items()):
                out = lua.eval("_takeOut()")
                for i in range(1, len(out) + 1):
                    p, msg, ch, target = out[i][1], out[i][2], out[i][3], out[i][4]
                    moved = True
                    ck(p == "TapCatFvr" and len(msg) <= 255, "prefix and length: %r" % msg)
                    if msg[:1] == "C": self.log.append((name, msg, ch, target))
                    if name in self.mute: continue
                    if ch == "WHISPER":
                        to = target.split("-")[0]
                        if to in self.c and to not in self.deaf: self.c[to].globals()._deliver(p, msg, name + "-Forever", ch)
                        continue
                    for other, olua in self.c.items():
                        if other in self.deaf: continue
                        if self.grouped(other) and self.grouped(name): olua.globals()._deliver(p, msg, name + "-Forever", ch)
    def pump(self, seconds=1, dt=0.25):
        for _ in range(int(seconds / dt)):
            for lua in self.c.values(): lua.execute("_update(%f)" % dt)
            self.deliver()
    def ex(self, n, code): return self.c[n].execute(code)
    def ev(self, n, code): return self.c[n].eval(code)
    def chess(self, n):  # C messages sent by n since the log was cleared
        return [m for (who, m, ch, t) in self.log if who == n]

def check(seed, load_addon):
    rnd = random.Random(seed)
    _maths(load_addon)
    _games(seed, load_addon, rnd)
    _review(seed, load_addon)
    _board(load_addon)

# ---------------------------------------------------------------------------- the rating maths
def _maths(load_addon):
    lua = load_addon()
    ev = lua.eval
    CP = "TapCatForever.ChessPlay"
    ck(ev("%s.Change(1200, 0, 1200, 1)" % CP) == 20, "equal ratings, new player wins: +20 (K 40)")
    ck(ev("%s.Change(1200, 25, 1200, 1)" % CP) == 10, "settled player wins: +10 (K 20)")
    ck(ev("%s.Change(1200, 0, 1200, 0.5)" % CP) == 0, "a draw between equals changes nothing")
    ck(ev("%s.Change(1500, 30, 1300, 0)" % CP) == -15, "the favourite losing (1,500 vs 1,300) loses 15")
    ck(ev("%s.Change(1300, 30, 1500, 1)" % CP) == 15, "the underdog winning gains 15")
    ck(ev("%s.KFactor(19)" % CP) == 40 and ev("%s.KFactor(20)" % CP) == 20, "K 40 under 20 games, then 20")
    ck(ev("%s.Change(1200, 30, 3500, 1)" % CP) == ev("%s.Change(1200, 30, 1600, 1)" % CP), "a rating gap counts as at most 400 points")
    c1234 = ev("TapCatForever.Commas(1234)")
    ck(ev("%s.RatingText(1234, 19)" % CP) == c1234 + "?" and ev("%s.RatingText(1234, 20)" % CP) == c1234, "a ? under 20 games")
    ck(ev("%s.RatingOK(1600, 10)" % CP) and not ev("%s.RatingOK(1700, 10)" % CP), "a rating at most 40 a game from 1,200")
    ck(not ev("%s.RatingOK(1200.5, 3)" % CP) and not ev("%s.RatingOK(1200, -1)" % CP), "whole numbers only")
    h = ev('%s.Hash("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1")' % CP)
    ck(re.match(r"^[0-9a-f]{8}$", h), "the position hash is 8 hex digits: %r" % h)
    # a rated game against the computer: K 40 against the level's rating, recorded, best and streak
    lua.execute('''local T = TapCatForever; local CP = T.ChessPlay
      assert(T:ChessNewCpu(4, "w", true))
      T.ChessAI.Cancel(); CP.cur.thinking = false
      T:ChessMove("e2e4"); T.ChessAI.Cancel(); CP.cur.thinking = false
      local g = CP.cur.g; g:Move("e7e5"); CP.CpuSave()
      assert(T:ChessResign())''')
    ck(ev("TapCatForever:ChessData().cpu.n") == 1 and ev("TapCatForever:ChessData().cpu.l") == 1, "the rated loss counts")
    exp = ev("%s.Change(1200, 0, 1300, 0)" % CP)
    ck(ev("TapCatForever:ChessData().cpu.r") == 1200 + exp, "Vs computer rating moved by %d" % exp)
    ck(ev("TapCatForever:ChessData().levels[4].l") == 1, "the level's record")
    ck(ev("TapCatForever:ChessData().pvp.n") == 0, "the Chess rating (players) is apart")

# ---------------------------------------------------------------------------- games between two clients
def _start(net, a, b, tc=0, col="w", whom=None, expect=True):
    net.log = []
    ok = net.ev(a, 'TapCatForever:ChessChallenge(%r, %d, %r)' % (whom or b, tc, col))
    ck(ok, "%s challenges %s" % (a, b))
    net.pump(1)
    if not expect: return
    ck(net.ev(b, '_n("state")') == "invited", "%s sees the challenge" % b)
    ck(net.ev(b, 'TapCatForever.ChessPlay.InviteText(TapCatForever.ChessPlay.net)').startswith(a), "the invite names %s" % a)
    ck(net.ev(b, 'TapCatForever:ChessAnswer(true)'), "%s accepts" % b)
    net.pump(1)
    ck(net.ev(a, '_n("state")') == "play" and net.ev(b, '_n("state")') == "play", "both play")
    ca, cb = net.ev(a, '_n("color")'), net.ev(b, '_n("color")')
    ck({ca, cb} == {"w", "b"}, "one white, one black (%s %s)" % (ca, cb))
    if col != "r": ck(ca == col, "%s got the colour they asked for" % a)
    ck(net.ev(a, '_n("id")') == net.ev(b, '_n("id")'), "the same game id")

def _mover(net, a, b):
    return a if net.ev(a, "_turnMine()") else b

def _play(net, a, b, moves, check=True):
    for u in moves:
        m = _mover(net, a, b)
        net.log = []
        rec = net.ev(m, 'TapCatForever:ChessMove(%r)' % u)
        ck(rec, "%s plays %s" % (m, u))
        net.pump(0.5)
        if check:
            c3 = [x for x in net.chess(m) if x.startswith("C3;")]
            ck(c3, "the move went out")
            f = c3[0].split(";")
            ck(f[1] == "1" and f[4] == u and re.match(r"^[0-9a-f]{8}$", f[5]), "C3;v;id;ply;uci;hash;clk: %r" % c3[0])
            ck(int(f[3]) == net.ev(m, "_ply()"), "the move carries its number")
            ck(net.ev(a, "_fen()") == net.ev(b, "_fen()"), "both boards the same after %s" % u)

def _equal_changes(net, a, b, what):
    ma, oa = net.ev(a, '_chg("me")'), net.ev(a, '_chg("opp")')
    mb, ob = net.ev(b, '_chg("me")'), net.ev(b, '_chg("opp")')
    ck(ma is not None and mb is not None, "%s: both worked out the changes" % what)
    ck(ma == ob and mb == oa, "%s: both screens show the same changes (%s %s / %s %s)" % (what, ma, oa, mb, ob))

def _games(seed, load_addon, rnd):
    net = Net(load_addon, seed)
    for n in ("Alice", "Bob", "Cara"): net.add(n)
    net.group(["Alice", "Bob", "Cara"])
    # a decline, and the challenge comes back to the challenger
    _start(net, "Alice", "Bob", expect=False)
    ck(net.ev("Bob", '_n("state")') == "invited", "Bob is invited")
    ck(net.ev("Cara", "TapCatForever.ChessPlay.net == nil"), "Cara (not challenged) sees nothing")
    c1 = [m for m in net.chess("Alice") if m.startswith("C1;")]
    ck(c1 and re.match(r"^C1;1;[0-9a-f]{6};Bob[^;]*;0;w;1200;0$", c1[0]), "C1;v;id;target;tc;col;r;n: %r" % c1)
    net.ex("Bob", "TapCatForever:ChessAnswer(false)")
    net.pump(1)
    ck(net.ev("Alice", '_n("result")') == "declined", "Alice hears no")
    # busy: Bob challenges Alice twice over; Alice is asked while asking Cara
    _start(net, "Alice", "Cara", expect=False)
    net.ex("Bob", 'TapCatForever:ChessChallenge("Alice", 0, "r")'); net.pump(1)
    ck(net.ev("Bob", '_n("result")') == "busy", "Alice is busy (asking Cara): Bob hears it")
    net.ex("Alice", "TapCatForever:ChessWithdraw()"); net.pump(1)
    ck(net.ev("Cara", '_n("state")') == "over", "the withdrawn challenge is gone for Cara")

    # ---- a full game: moves, a draw offer declined, one agreed
    net.pump(30)   # (the decline mute and the challenge gap)
    _start(net, "Alice", "Bob", tc=0, col="w")
    _play(net, "Alice", "Bob", ["e2e4", "e7e5", "g1f3", "b8c6", "f1b5", "a7a6"])
    ck(net.ev("Bob", "TapCatForever:ChessOfferDraw()"), "Bob offers a draw (not his turn: allowed)")
    net.pump(1)
    ck(net.ev("Alice", '_n("drawOffer")') == "opp", "Alice sees the offer")
    net.ex("Alice", "TapCatForever:ChessAnswerDraw(false)"); net.pump(1)
    ck(net.ev("Bob", '_n("drawOffer")') is None, "Bob hears no")
    _play(net, "Alice", "Bob", ["b5a4", "g8f6"])
    net.ex("Alice", "TapCatForever:ChessOfferDraw()"); net.pump(1)
    net.ex("Bob", "TapCatForever:ChessAnswerDraw(true)"); net.pump(1)
    ck(net.ev("Alice", '_n("result")') == "draw" and net.ev("Bob", '_n("result")') == "draw", "a draw by agreement on both")
    _equal_changes(net, "Alice", "Bob", "draw")
    ck(net.ev("Alice", '_pvp("n")') == 1 and net.ev("Bob", '_pvp("n")') == 1 and net.ev("Alice", '_pvp("d")') == 1, "one game, drawn")

    # ---- resign (timed, colours at random)
    net.pump(5)
    _start(net, "Bob", "Alice", tc=15, col="r")
    _play(net, "Alice", "Bob", ["d2d4", "d7d5", "c2c4"])
    loser = "Bob" if net.ev("Bob", '_n("color")') == "b" else "Alice"
    winner = "Alice" if loser == "Bob" else "Bob"
    net.ex(loser, "TapCatForever:ChessResign()"); net.pump(1)
    ck(net.ev(loser, '_n("result")') == "loss" and net.ev(winner, '_n("result")') == "win", "resign: a loss and a win")
    _equal_changes(net, "Alice", "Bob", "resign")
    ra, rb = net.ev("Alice", '_pvp("r")'), net.ev("Bob", '_pvp("r")')
    ck(ra + rb == 2400 or abs(ra + rb - 2400) <= 1, "with the same K both sides move by the same amount (%d %d)" % (ra, rb))
    ck(not [m for m in net.chess("Alice") if m.startswith("C4;") and ";r;" in m] or loser == "Alice", "only the loser sends r")

    # ---- the other player goes away: an abort before 2 moves, then a claimed win
    net.pump(5)
    _start(net, "Alice", "Bob", tc=0, col="w")
    _play(net, "Alice", "Bob", ["e2e4"])
    net.mute.add("Bob"); net.deaf.add("Bob")
    net.pump(200, dt=1)
    ck(not net.ev("Alice", "TapCatForever.ChessPlay.CanClaim()"), "not yet after 200 seconds")
    net.pump(110, dt=1)
    ok, how = net.ev("Alice", "TapCatForever.ChessPlay.CanClaim()")
    ck(ok and how == "abort", "5 minutes away after 1 move: abort (%r)" % how)
    before = net.ev("Alice", '_pvp("r")')
    net.ex("Alice", "TapCatForever:ChessClaim()")
    ck(net.ev("Alice", '_n("result")') == "abort" and net.ev("Alice", '_pvp("r")') == before, "aborted: no rating change")
    net.mute.clear(); net.deaf.clear()
    net.pump(20)
    ck(net.ev("Bob", '_n("result")') == "abort", "Bob hears the abort when he is back")

    net.pump(5)
    _start(net, "Alice", "Bob", tc=0, col="w")
    _play(net, "Alice", "Bob", ["e2e4", "c7c5", "g1f3"])
    net.mute.add("Bob"); net.deaf.add("Bob")
    net.pump(305, dt=1)
    ok, how = net.ev("Alice", "TapCatForever.ChessPlay.CanClaim()")
    ck(ok and how == "gone", "5 minutes away on his turn: a win to claim (%r)" % how)
    net.ex("Alice", "TapCatForever:ChessClaim()")
    ck(net.ev("Alice", '_n("result")') == "win", "Alice claims the win")
    net.mute.clear(); net.deaf.clear()
    net.pump(20)
    ck(net.ev("Bob", '_n("result")') == "loss" and net.ev("Bob", '_n("reason")') == "gone", "Bob hears he lost (away)")
    _equal_changes(net, "Alice", "Bob", "claim")
    # a late message about the game Alice finished: she says how it ended
    net.log = []
    gid = net.ev("Alice", '_n("id")')
    net.ex("Alice", 'TapCatForever.ChessPlay.net = nil')
    net.ex("Alice", '_deliver("TapCatFvr", "C5;1;%s;3;00000000;0;0", "Bob-Forever", "WHISPER")' % gid)
    net.deliver()
    ck([m for m in net.chess("Alice") if m.startswith("C4;1;%s;w;" % gid)], "a late resync hears the game was claimed")

    # ---- a /reload in the middle (Bob), Alice moves while he is away; he catches up
    net.pump(5)
    _start(net, "Alice", "Bob", tc=15, col="w")
    _play(net, "Alice", "Bob", ["e2e4", "e7e6", "d2d4", "d7d5"])
    net.mute.add("Bob"); net.deaf.add("Bob")
    _play(net, "Alice", "Bob", ["b1c3"], check=False)
    db = net.ev("Bob", "_dbString()")   # (Bob's save as it was: he heard nothing since)
    del net.c["Bob"]
    net.mute.clear(); net.deaf.clear()
    net.add("Bob", db)
    net.c["Bob"].execute("_group = { party1 = { 'Alice', 'Forever' }, party2 = { 'Cara', 'Forever' } }; _fire('GROUP_ROSTER_UPDATE')")
    net.pump(1)
    ck(net.ev("Bob", '_n("state")') == "play" and net.ev("Bob", '_n("id")') == net.ev("Alice", '_n("id")'), "Bob's game is back after the /reload")
    net.pump(20)
    ck(net.ev("Bob", "_fen()") == net.ev("Alice", "_fen()"), "Bob caught up with the move he missed")
    ck(net.ev("Bob", "_ply()") == 5 and net.ev("Bob", "_turnMine()"), "and it is his move")
    _play(net, "Alice", "Bob", ["f8b4", "e4e5"])

    # ---- bad messages: never a crash, never a wrong move, a resync instead
    net.pump(4)   # (resyncs are at most one every 3 seconds)
    gid = net.ev("Alice", '_n("id")')
    fen = net.ev("Alice", "_fen()")
    ply = net.ev("Alice", "_ply()")
    bad = [
        "C3;1;%s;%d;zz99;00000000;0" % (gid, ply + 1),
        "C3;1;%s;%d;c7c5;deadbeef;0" % (gid, ply + 1),          # a legal move, wrong hash
        "C3;1;%s;%d;a2a4;deadbeef;0" % (gid, ply + 5),          # skips ahead
        "C3;1;%s;-1;e2e4;deadbeef;0" % gid,
        "C3;2;%s;%d;c7c5;deadbeef;0" % (gid, ply + 1),          # another version
        "C3;1;nothex;%d;c7c5;deadbeef;0" % (ply + 1),
        "C3;1;%s;%d;c7c5;deadbeef;0;extra;fields;here;and;more" % (gid, ply + 1),
        "C3;1;%s;%d;c7c5;deadbeef;99999999999" % (gid, ply + 1),
        "C6;1;%s;1;1;3;e2e4.zz.e7e5" % gid,
        "C6;1;%s;9;2;3;e2e4" % gid,
        "C5;1;%s;abc;00000000;0;0" % gid,
        "C4;1;%s;q;3" % gid,
        "C4;1;%s;r;99999" % gid,
        "C2;1;%s;y;w;1200;0" % gid,
        "C1;1;%s;Alice;7;w;1200;0" % gid,
        "C1;1;123456;Alice;5;w;9999;1" ,
        "C" + "x" * 300,
        "C3;1;%s;%d;c7c5;" % (gid, ply + 1),
        "",
    ]
    net.log = []
    for m in bad:
        net.ex("Alice", '_deliver("TapCatFvr", %r, "Bob-Forever", "PARTY")' % m)
        net.ex("Alice", '_deliver("TapCatFvr", %r, "Mallory-Forever", "WHISPER")' % m)
    net.deliver()
    ck(net.ev("Alice", "_fen()") == fen and net.ev("Alice", '_n("state")') == "play", "bad messages change nothing")
    ck(net.ev("Alice", '_n("drawOffer")') is None, "no draw offer out of nowhere")
    ck(any(m.startswith("C5;") for m in net.chess("Alice")), "a wrong hash asks where Bob is (resync)")
    net.pump(10)
    ck(net.ev("Bob", "_fen()") == net.ev("Alice", "_fen()"), "still in step after the bad messages")
    # a move from a stranger who isn't in the game is ignored
    net.ex("Alice", '_deliver("TapCatFvr", "C3;1;%s;%d;c7c5;00000000;0", "Mallory-Forever", "WHISPER")' % (gid, ply + 1))
    ck(net.ev("Alice", "_fen()") == fen, "a stranger can't move for Bob")
    # Bob's clock runs out: his own addon calls it, Alice hears it
    net.log = []
    net.pump(15 * 60 + 5, dt=2)
    ck(net.ev("Bob", '_n("result")') == "loss" and net.ev("Bob", '_n("reason")') == "time", "Bob's clock ran out")
    ck(net.ev("Alice", '_n("result")') == "win", "Alice wins on time")
    _equal_changes(net, "Alice", "Bob", "time")

    # ---- whispers: a challenge by name to someone not in the group
    net.group(["Alice"])
    net.c["Bob"].execute('_group = nil; _fire("GROUP_ROSTER_UPDATE")')
    net.pump(40)
    _start(net, "Alice", "Bob", tc=5, col="b", whom="Bob-Forever")
    ck(all(ch == "WHISPER" for (who, m, ch, t) in net.log), "not in a group: whispers only")
    _play(net, "Alice", "Bob", ["e2e4", "e7e5", "d1h5", "b8c6", "f1c4", "g8f6", "h5f7"])
    ck(net.ev("Alice", '_n("result")') == "loss" and net.ev("Bob", '_n("result")') == "win", "the board's checkmate on both (Alice was black)")
    _equal_changes(net, "Alice", "Bob", "checkmate")

    # ---- an old client never answers: the challenge runs out
    net.add("Olde")
    net.c["Olde"].execute("TapCatForever.ChessPlay.OnAddon = function() end")   # (an addon from before chess)
    net.c["Olde"].execute("TapCatForever.ChessPlay.frame:SetScript('OnEvent', nil)")
    net.pump(40)
    net.log = []
    ck(net.ev("Alice", 'TapCatForever:ChessChallenge("Olde", 0, "r")'), "Alice challenges an old client")
    net.pump(62, dt=1)
    ck(net.ev("Alice", '_n("result")') == "noanswer", "no answer in a minute: the challenge ran out")
    ck(net.ev("Olde", "TapCatForever.ChessPlay.net == nil"), "the old client never saw a game")
    # nobody at all by that name
    ck(net.ev("Alice", 'TapCatForever:ChessChallenge("Nobody", 0, "r")'), "a name nobody has")
    net.pump(62, dt=1)
    ck(net.ev("Alice", '_n("result")') == "noanswer", "nobody answers")
    ok, err = net.ev("Alice", 'TapCatForever:ChessChallenge("Al;ice", 0, "r")')
    ck(not ok and err, "a bad name is refused")
    ok, err = net.ev("Alice", 'TapCatForever:ChessChallenge("Alice", 0, "r")')
    ck(not ok, "not yourself")

    # ---- the stats: per account (another character on Alice's account sees the same rating)
    st = net.ev("Alice", 'TapCatForever:ChessData().pvp.n')
    ck(st >= 5, "Alice's games counted (%d)" % st)
    db = net.ev("Alice", "_dbString()")
    alt = _client(load_addon, "Altalice", seed, db)
    ck(alt.eval('TapCatForever:ChessData().pvp.n') == st and alt.eval('TapCatForever:ChessData().pvp.r') == net.ev("Alice", '_pvp("r")'),
       "the chess rating is the account's")

# ---------------------------------------------------------------------------- what the other side says is checked
def _raw(net, to, frm, msg, ch="WHISPER"):
    net.c[to].globals()._deliver("TapCatFvr", msg, frm + "-Forever", ch)

def _pair(seed, load_addon, names=("Alice", "Bob")):
    net = Net(load_addon, seed)
    for n in names: net.add(n)
    net.group(list(names))
    return net

def _review(seed, load_addon):
    ev = lambda n, c: net.ev(n, c)
    # a win claimed, an abort and "no such game" out of nowhere change nothing in a running game
    net = _pair(seed + 11, load_addon)
    _start(net, "Alice", "Bob", tc=0, col="w")
    _play(net, "Alice", "Bob", ["e2e4", "e7e5", "g1f3", "b8c6"])
    gid = ev("Bob", '_n("id")')
    _raw(net, "Bob", "Alice", "C4;1;%s;w;4" % gid)                 # (on Alice's own move)
    ck(ev("Bob", '_n("state")') == "play" and ev("Bob", "_pvp('l')") == 0, "a claim on the claimer's own move is refused")
    _play(net, "Alice", "Bob", ["f1c4"])
    _raw(net, "Bob", "Alice", "C4;1;%s;w;5" % gid)                 # (Bob's move, but he is right here)
    ck(ev("Bob", '_n("state")') == "play", "a claim while we are here and moving is refused")
    for k in ("x", "o"):
        _raw(net, "Bob", "Alice", "C4;1;%s;%s;5" % (gid, k))
        ck(ev("Bob", '_n("state")') == "play", "%s after move 2 doesn't end the game" % k)
    # a move list that takes back an old move, or makes a move for us, is never taken
    fen = ev("Bob", "_fen()")
    net.pump(4)
    _raw(net, "Bob", "Alice", "C6;1;%s;1;1;1;d2d4" % gid)
    _raw(net, "Bob", "Alice", "C6;1;%s;1;1;7;e2e4.e7e5.g1f3.b8c6.f1c4.a7a6.c4f7" % gid)
    ck(ev("Bob", "_fen()") == fen, "a list rewriting move 1, or making Bob's move for him, changes nothing")
    # numbers that aren't whole numbers in their range never get in (nan, inf, 1e999, too big)
    for clk in ("nan", "inf", "1e999", "-5", "36001", "0x10", "1.5"):
        _raw(net, "Bob", "Alice", "C3;1;%s;6;g8f6;00000000;%s" % (gid, clk))
        _raw(net, "Bob", "Alice", "C5;1;%s;5;00000000;%s;0" % (gid, clk))
    ck(ev("Bob", "_fen()") == fen and ev("Bob", "_ply()") == 5, "bad numbers: no move")
    net.pump(10)
    ck(ev("Alice", "_fen()") == ev("Bob", "_fen()"), "still in step")
    # a draw offer and a move that cross: the offer stands through the offerer's own move, both screens agree
    net.ex("Bob", "TapCatForever:ChessMove('g8f6')"); net.pump(1)
    net.ex("Alice", "TapCatForever:ChessOfferDraw()"); net.pump(0.5)
    net.mute.add("Alice"); net.ex("Alice", "TapCatForever:ChessMove('d2d3')"); net.pump(0.25); net.mute.discard("Alice")
    ck(ev("Alice", '_n("drawOffer")') == "me", "Alice's offer stands after her own move")
    net.ex("Bob", "TapCatForever:ChessAnswerDraw(true)"); net.pump(20)
    ck(ev("Alice", '_n("result")') == "draw" and ev("Bob", '_n("result")') == "draw", "a draw on both screens (the move and the yes crossed)")
    _equal_changes(net, "Alice", "Bob", "crossed draw")

    # the stalemating move lost: the other player gets the moves later and sees the same stalemate
    net = _pair(seed + 12, load_addon)
    _start(net, "Alice", "Bob", tc=0, col="w")
    line = ["e2e3","a7a5","d1h5","a8a6","h5a5","h7h5","h2h4","a6h6","a5c7","f7f6","c7d7","e8f7","d7b7","d8d3","b7b8","d3h7","b8c8","f7g6","c8e6"]
    _play(net, "Alice", "Bob", line[:-1])
    net.mute.add("Alice"); net.deaf.add("Bob")
    net.ex("Alice", "TapCatForever:ChessMove('c8e6')")
    net.pump(80)
    net.mute.discard("Alice"); net.deaf.discard("Bob")
    db = net.ev("Bob", "_dbString()")
    net.add("Bob", db); net.group(["Alice", "Bob"]); net.pump(30)
    ck(ev("Bob", '_n("result")') == "draw" and ev("Bob", '_n("reason")') == "stalemate", "Bob caught up: a draw by stalemate (%s %s)" % (ev("Bob", '_n("result")'), ev("Bob", '_n("reason")')))
    # and the same after Alice's own /reload (her finished game is only in her save's list of endings)
    net = _pair(seed + 13, load_addon)
    _start(net, "Alice", "Bob", tc=0, col="w")
    _play(net, "Alice", "Bob", line[:-1])
    net.mute.add("Alice"); net.deaf.add("Bob")
    net.ex("Alice", "TapCatForever:ChessMove('c8e6')")
    net.pump(80)
    adb, bdb = net.ev("Alice", "_dbString()"), net.ev("Bob", "_dbString()")
    net.mute.discard("Alice"); net.deaf.discard("Bob")
    net.add("Alice", adb); net.add("Bob", bdb); net.group(["Alice", "Bob"]); net.pump(40)
    ck(ev("Bob", '_n("result")') == "draw" and ev("Bob", '_n("reason")') == "stalemate", "from Alice's saved ending: stalemate (%s %s)" % (ev("Bob", '_n("result")'), ev("Bob", '_n("reason")')))

    # an untimed game: a player who is there but doesn't move can be claimed after 10 minutes (not before), and a
    # player thinking for 6 minutes with the other one around can't be claimed at all
    net = _pair(seed + 14, load_addon)
    _start(net, "Alice", "Bob", tc=0, col="w")
    _play(net, "Alice", "Bob", ["e2e4", "e7e5", "g1f3"])
    net.pump(6 * 60, dt=1)
    ck(not net.ev("Alice", "TapCatForever.ChessPlay.CanClaim()"), "6 minutes of thinking with both around: nothing to claim")
    net.pump(4 * 60 + 5, dt=1)
    ok, how = net.ev("Alice", "TapCatForever.ChessPlay.CanClaim()")
    ck(ok and how == "slow", "10 minutes over one move: a win to claim (%r)" % how)
    net.ex("Alice", "TapCatForever:ChessClaim()"); net.pump(2)
    ck(ev("Bob", '_n("result")') == "loss" and ev("Bob", '_n("reason")') == "slow", "Bob's side agrees (%s %s)" % (ev("Bob", '_n("result")'), ev("Bob", '_n("reason")')))
    _equal_changes(net, "Alice", "Bob", "move limit")

    # a lost yes is sent again; a timed game's clock can't go up by what the other side says
    net = _pair(seed + 15, load_addon)
    net.log = []
    net.ex("Alice", 'TapCatForever:ChessChallenge("Bob", 5, "w")'); net.pump(1)
    net.mute.add("Bob"); net.ex("Bob", "TapCatForever:ChessAnswer(true)"); net.pump(1); net.mute.discard("Bob")
    ck(ev("Alice", '_n("state")') == "asking", "Alice didn't hear the yes")
    net.pump(10)
    ck(ev("Alice", '_n("state")') == "play" and ev("Bob", '_n("state")') == "play", "the yes came again: both play")
    _play(net, "Alice", "Bob", ["e2e4", "e7e5", "g1f3"])
    gid, h = ev("Bob", '_n("id")'), ev("Alice", "TapCatForever.ChessPlay.PosHash(TapCatForever.ChessPlay.net.g)")
    before = ev("Alice", "TapCatForever.ChessPlay.net.clock.b")
    net.pump(20)
    _raw(net, "Alice", "Bob", "C5;1;%s;3;%s;3000;3000" % (gid, h))
    after = ev("Alice", "(select(4, TapCatForever.ChessPlay.Clocks()))")
    ck(after <= before - 19, "Bob's clock as Alice counts it didn't go up (%s -> %s)" % (before, after))

    # running out of time against a lone king is a draw (the test game against yourself)
    lua = load_addon()
    lua.execute("""local T = TapCatForever; local CP = T.ChessPlay
      T:ChessSelfGame(5)
      local d = CP.net
      d.g = T.Chess.NewGame("7Q/8/8/8/8/8/8/K1k5 w - - 0 1")
      d.g:Move("h8h7"); d.g:Move("c1d2"); d.g:Move("h7h6")
      d.clock.w = 0.1; d.g:Move("d2e2"); d.turnAt = GetTime() - 1""")
    for _ in range(10): lua.execute("_update(0.25)")
    ck(lua.eval("TapCatForever.ChessPlay.net.result") == "draw" and lua.eval("TapCatForever.ChessPlay.net.reason") == "timedraw",
       "White (king and queen) ran out against a bare king: a draw")

    # a challenge while the computer thinks doesn't stop it
    lua = load_addon()
    lua.execute("""local T = TapCatForever
      assert(T:ChessNewCpu(3, "w", true)); T:ChessMove("e2e4")
      T:ChessChallenge("Nobodyhere", 0, "r")""")
    for _ in range(40): lua.execute("_update(0.25)")
    ck(lua.eval("TapCatForever.ChessPlay.cur.g:Ply()") == 2, "the computer answered while the challenge waited")

    # one rating, one game: another character of the account can't start one while it runs, but can resign it
    net = _pair(seed + 16, load_addon, ("Alice", "Bob", "Cara"))
    _start(net, "Alice", "Bob", tc=0, col="w")
    _play(net, "Alice", "Bob", ["e2e4", "e7e5", "d1h5", "b8c6"])
    db = net.ev("Bob", "_dbString()")
    net.c.pop("Bob")
    alt = _client(load_addon, "Bobalt", seed, db)
    net.c["Bobalt"] = alt
    net.group(["Alice", "Bobalt", "Cara"])
    ck(alt.eval("TapCatForever.ChessPlay.Busy()"), "Bobalt: the account's game is on Bob")
    ok, err = alt.eval('TapCatForever:ChessChallenge("Cara", 0, "w")')
    ck(not ok and "Bob" in (err or ""), "Bobalt can't challenge: %r" % err)
    net.ex("Cara", 'TapCatForever:ChessChallenge("Bobalt", 0, "w")'); net.pump(1)
    ck(ev("Cara", '_n("result")') == "busy", "a challenge to Bobalt hears busy")
    r0 = alt.eval("TapCatForever:ChessData().pvp.r")
    ok, ch = alt.eval("TapCatForever:ChessResignElsewhere()")
    ck(ok and ch < 0 and alt.eval("TapCatForever:ChessData().pvp.r") == r0 + ch and alt.eval("TapCatForeverDB.chess.net == nil"), "Bobalt resigned Bob's game: a loss")
    ck(not alt.eval("TapCatForever.ChessPlay.Busy()"), "and is free to play")

    # who may challenge you: nobody, or only your group, friends and guild; your ignore list never
    net = _pair(seed + 17, load_addon)
    net.ex("Bob", 'TapCatForever:ChessData().opts.invites = "off"')
    net.ex("Alice", 'TapCatForever:ChessChallenge("Bob", 0, "w")'); net.pump(1)
    ck(ev("Alice", '_n("result")') == "closed" and ev("Bob", "TapCatForever.ChessPlay.net == nil"), "Bob takes no challenges: Alice hears it")
    net.ex("Bob", 'TapCatForever:ChessData().opts.invites = "known"')
    net.pump(5)
    net.ex("Alice", 'TapCatForever:ChessChallenge("Bob", 0, "w")'); net.pump(1)
    ck(ev("Bob", '_n("state")') == "invited", "a group member may challenge with friends and guild only")
    net.ex("Bob", "TapCatForever:ChessAnswer(false)"); net.pump(1)
    net.ex("Bob", 'TapCatForever:ChessData().opts.invites = "all"; C_FriendList = C_FriendList or {}; C_FriendList.IsIgnored = function(n) return n:find("Alice") ~= nil end')
    net.pump(30)
    net.ex("Alice", 'TapCatForever:ChessChallenge("Bob", 0, "w")'); net.pump(1)
    ck(ev("Bob", '_n("state")') != "invited", "an ignored player's challenge never shows")

    # a game reaching the move limit is a draw on both screens
    net = _pair(seed + 18, load_addon)
    for n in ("Alice", "Bob"): net.ex(n, "TapCatForever.ChessPlay.MAX_PLIES = 6")
    _start(net, "Alice", "Bob", tc=0, col="w")
    _play(net, "Alice", "Bob", ["g1f3", "g8f6", "f3g1", "f6g8", "g1f3", "g8f6"])
    ck(ev("Alice", '_n("reason")') == "length" and ev("Bob", '_n("reason")') == "length", "the move limit: a draw on both")
    print("chess review checks: claims, aborts and lists from the other side checked; bad numbers refused; crossed draw; late stalemate; "
          "10-minute move limit; lost yes; clocks; flag against a bare king; challenge while the computer thinks; one game per account; "
          "who may challenge; move limit draw")

# ---------------------------------------------------------------------------- the realm board (L3)
def _board(load_addon):
    lua = load_addon()
    ev = lua.eval
    lua.execute('''local T = TapCatForever
      local c = T:ChessData()
      c.pvp.r, c.pvp.n, c.pvp.best = 1380, 12, 1400
      c.cpu.r, c.cpu.n = 1290, 5
      c.levels[3].clean, c.levels[3].fewest = 2, 33''')
    ch = 'TapCatForever:ChessLeaderStats()'
    ck(ev(ch + ".pr") == 1380 and ev(ch + ".pn") == 12 and ev(ch + ".w[3]") == 2 and ev(ch + ".f[3]") == 33, "the account's chess numbers")
    txt = ev('TapCatForever.LeaderboardChessText("Kittyhawk-Forever", %s, 1000)' % ch)
    ck(txt == "L3;Kittyhawk-Forever;1000;1380.12.1400;1290.5;0.0.2.0.0.0.0.0;0.0.33.0.0.0.0.0", "the L3 text: %r" % txt)
    n, ts, c = ev('TapCatForever.LeaderboardParseChess(%r)' % txt)
    ck(n == "Kittyhawk-Forever" and ts == 1000 and c.pr == 1380 and c.w[3] == 2, "it reads back")
    ck(ev('TapCatForever.LeaderboardParseChess(%r)' % (txt + ";9.9.9")) is not None, "a later field is skipped")
    for badtxt in [txt.replace("1380.12", "1900.12"),           # 700 above 1,200 after 12 games
                   txt.replace("1380.12.1400", "1380.12.1300"),  # best below the rating
                   txt.replace(";0.0.2.", ";0.0.-2."), txt.replace("1290.5", "1290"),
                   txt.replace("0.0.33.0", "0.5.33.0").replace("0.0.2.0", "0.0.2.0"),
                   "L3;Kitty|hawk-Forever;1000;1380.12.1400;1290.5;0.0.2.0.0.0.0.0;0.0.33.0.0.0.0.0"]:
        ck(ev('TapCatForever.LeaderboardParseChess(%r)' % badtxt) is None, "out of bounds: refused (%s)" % badtxt)
    # the test boosts never reach the board
    lua.execute('TapCatForever:ChessData().pvp.boost = true')
    ck(ev(ch) is None, "a boosted rating is never shared")
    lua.execute('TapCatForever:ChessData().pvp.boost = nil')
    # merged into a row, kept across a newer L1, shown on the boards, the account's others left out
    lua.execute('''local T = TapCatForever
      T.db.ui.shareDev = true
      local b = T.LeaderboardBoard(true)
      local st = T.LeaderboardServerNow()
      for i, nm in ipairs({ "Ann", "Ben", "Cid" }) do
        local n = nm .. "-Forever"
        b.e[n:lower()] = { n = n, c = "MAGE", l = 10, t = 100, a = 1, z = 1, v = "1.10.0", ts = st - 60, d = true }
      end
      local function ch(pr, pn, w3) return { pr = pr, pn = pn, pb = pr, cr = 1200, cn = 0, w = { 0, 0, w3, 0, 0, 0, 0, 0 }, f = { 0, 0, w3 > 0 and 40 or 0, 0, 0, 0, 0, 0 } } end
      assert(T.LeaderboardMergeChess(b, "ann-forever", ch(1500, 20, 3), st - 50, st))
      assert(T.LeaderboardMergeChess(b, "ben-forever", ch(1300, 9, 0), st - 50, st))
      assert(T.LeaderboardMergeChess(b, "cid-forever", ch(1620, 30, 1), st - 50, st))
      assert(not T.LeaderboardMergeChess(b, "ann-forever", ch(1200, 1, 0), st - 70, st), "older: kept")
      assert(not T.LeaderboardMergeChess(b, "zed-forever", ch(1200, 1, 0), st - 40, st), "never adds a player")
      T.db.ui.lbShared = { ["cid-forever"] = true }   -- Cid is another character of this account
      -- a newer L1 for Ann keeps her chess numbers
      T.LeaderboardMerge(b, { n = "Ann-Forever", c = "MAGE", l = 11, t = 200, a = 1, z = 1, v = "1.10.0", ts = st - 10 }, st, nil, true)
    ''')
    ck(ev('TapCatForever.LeaderboardBoard(false).e["ann-forever"].ch.pr') == 1500, "a newer L1 keeps the row's chess numbers")
    rows, own, heard, joined = ev('TapCatForever:LeaderboardChess("pvp")')
    names = [rows[i].name for i in range(1, len(rows) + 1)]
    ck(names[0] == "Ann" and "Cid" not in names and "Ben" in names, "the Chess rating board: %r" % names)
    ck(own and own.self and own.val == 1380 and own.rank == 2, "your own row and rank")
    ck(heard == 2 and joined, "heard from 2 players (the account's other left out)")
    rows, own, heard, joined = ev('TapCatForever:LeaderboardChess(3)')
    names = [rows[i].name for i in range(1, len(rows) + 1)]
    ck(names[0] == "Ann" and own.rank == 2 and "Ben" not in names, "level 3: most clean wins (%r)" % names)
    rows, own, heard, joined = ev('TapCatForever:LeaderboardChess("cpu")')
    ck(len(rows) == 1 and rows[1].self, "Vs computer: only players with rated computer games")
    # received as a message: an L3 after the player's L1
    lua.execute('''local T = TapCatForever
      local st = T.LeaderboardServerNow()
      _fire("CHAT_MSG_ADDON", "TapCatFvr", "L1;Dot-Forever;MAGE;12;500;2;3;1.10.0;" .. st, "PARTY", "Dot-Forever")
      _fire("CHAT_MSG_ADDON", "TapCatFvr", "L3;Dot-Forever;" .. st .. ";1440.15.1450;1200.0;0.0.0.0.0.0.0.0;0.0.0.0.0.0.0.0", "PARTY", "Dot-Forever")
      _fire("CHAT_MSG_ADDON", "TapCatFvr", "L3;Dot-Forever;" .. (st + 1) .. ";3400.15.3400;1200.0;0.0.0.0.0.0.0.0;0.0.0.0.0.0.0.0", "PARTY", "Dot-Forever")''')
    ck(ev('TapCatForever.LeaderboardBoard(false).e["dot-forever"].ch.pr') == 1440, "an L3 from the channel, a made-up one refused")
    # our own summary sends an L3 after the L2 (old clients skip it: they read only L1 and L2)
    lua.execute('TapCatForever:ChessData().who = nil')
    own3 = ev('TapCatForever:LeaderboardOwnChess(TapCatForever:LeaderboardOwnEntry())')
    ck(own3 and own3.startswith("L3;") and ";1380.12.1400;" in own3, "our own L3: %r" % own3)

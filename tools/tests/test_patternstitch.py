# 1.8.0 Pattern Stitch (PatternStitchData.lua, PatternStitch.lua, UI_PatternStitch.lua).
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")


def check(seed, load_addon):
    _smoke(seed, load_addon)
    print("pattern stitch: all checks passed")


PRELUDE = r'''
  local T = TapCatForever
  local PG, PS = T.PG, T.PS
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  _now = 1900000000 - 1900000000 % 86400 + 3600
  time = function() return _now end
  GetServerTime = function() return _now end
  T:SetClass("MAGE")
  -- sews a seam along its own line: perfect, or `off` units away (gold or red stitches)
  function SEW(round, off, pace, maxT)
    local seam = round.seam
    local g = seam.geo
    T:PSBegin(round)
    seam:Grab(g.px[1], g.py[1])
    local speed = g.len / g.secs * 1.3 * (pace or 1)
    local s, dt, t = 0, 0.05, 0
    while not seam:Done() and t < (maxT or 1000) do
      s = s + speed * dt
      local x, y = PS.PointAt(g, math.min(s, g.len))
      seam:Step(dt); seam:Move(x, y + (off or 0))
      t = t + dt
    end
    return T:PSFinish(round)
  end
'''


def _run(lua, body, what):
    r = lua.execute(PRELUDE + body + "\n  return table.concat(fails, '; ')")
    if r:
        raise AssertionError("pattern stitch %s: %s" % (what, r))


def _smoke(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  ck(T:PSOpen(), "mage open")
  local r = T:PSNewRound("linenvest")
  ck(r, "round")
  local res = SEW(r)
  ck(res and res.grade.key == "S", "S: " .. tostring(res and res.grade.key))
  print(table.concat((function() local t = {} for _, l in ipairs(res.lines) do t[#t+1] = l.text end return t end)(), " | "))
''', "smoke")

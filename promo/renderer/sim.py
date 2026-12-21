#!/usr/bin/env python3
"""Plays a believable save for the renders: tools/trade_sim.py's Renown player (the real addon code, the
game's own offline catch-up) on one class's cat for some days, then writes TapCatForeverDB and the clock.

usage: sim.py <repo> <out.lua> [--class WARRIOR] [--days 100] [--casual|--good] [--hours H] [--click C] [--monument S] [--fish]
"""
import os, sys, time
repo, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
argv = sys.argv[3:]
def opt(name, default, conv=float):
    return conv(argv[argv.index(name) + 1]) if name in argv else default
sys.path.insert(0, os.path.join(repo, "tools"))
os.chdir(repo)
import test_harness as H
import trade_sim as TS

cls = opt("--class", "WARRIOR", str)
casual = "--casual" in argv
hours = opt("--hours", 2.0 if casual else 3.0)
days = opt("--days", 100, int)
click = opt("--click", 0.3 if casual else 1.0)
mon = opt("--monument", 0.25)
lua = H.load_addon()
lua.execute('UnitClass = function() return "%s", "%s" end' % (cls.title(), cls))
lua.execute(TS.PLAYER)
src = TS.RENOWN.replace('P.start("MAGE", 12345)', 'P.start("%s", 12345)' % cls)
assert src != TS.RENOWN
f = lua.execute("return function(...) local f = assert(loadstring([==[" + src + "]==])); return f(...) end")
t0 = time.time()
print(f(hours, days, 1.0, click, opt("--step", 0.5), False, mon, False, "--fish" in argv))
print("simulated in %.0f s" % (time.time() - t0))
DUMP = r'''
local seen = {}
local out = {}
local function key(k)
  if type(k) == "string" and k:match("^[%a_][%w_]*$") then return k end
  if type(k) == "string" then return string.format("[%q]", k) end
  if type(k) == "number" then return "[" .. string.format("%.17g", k) .. "]" end
  if type(k) == "boolean" then return "[" .. tostring(k) .. "]" end
end
local function val(v, ind)
  local t = type(v)
  if t == "string" then return string.format("%q", v) end
  if t == "number" then
    if v ~= v then return "0" end
    if v == math.huge then return "math.huge" elseif v == -math.huge then return "-math.huge" end
    return string.format("%.17g", v)
  end
  if t == "boolean" then return tostring(v) end
  if t == "table" then
    if seen[v] then return "nil" end
    seen[v] = true
    local parts = {}
    for k, x in next, v do
      local ks = key(k)
      local xs = ks and val(x, ind .. " ")
      if ks and xs and xs ~= "nil" then parts[#parts + 1] = ind .. " " .. ks .. " = " .. xs end
    end
    seen[v] = nil
    if #parts == 0 then return "{}" end
    return "{\n" .. table.concat(parts, ",\n") .. "\n" .. ind .. "}"
  end
  return "nil"
end
return "return " .. val(TapCatForeverDB, "")
'''
db = lua.execute(DUMP)
clock = lua.eval("_clock")
with open(out, "w", encoding="utf-8") as fh:
    fh.write("-- TapCatForeverDB after %d days (%s player, %s), clock %r\n" % (days, "casual" if casual else "good", cls, clock))
    fh.write("_SIM_CLOCK = %r\n_SIM_T0 = 1700000000\n_SIM_CLASS = %r\n" % (clock, cls))
    fh.write("TapCatForeverDB = (function() " + db + " end)()\n")
print("wrote", out, os.path.getsize(out))

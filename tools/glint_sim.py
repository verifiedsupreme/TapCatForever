#!/usr/bin/env python3
"""(1.9.3) How long glint combos get, and what the combo's hand speed adds, on the real addon code (the
test harness's mocked WoW API). notes/1.9.3/glint_speed.md has the numbers.

  python3 tools/glint_sim.py [sessions] [minutes] [per_point] [points]
      Four players watch their spots page for `sessions` sessions of `minutes` minutes (default 20 of 30)
      with a Warrior's mining spots 1-6 and a level 46 pickaxe (0.75 s a click). Glints come as in the
      game (TCF:WorkshopTick every 0.05 s). A player notices a glint with some chance, clicks it after a
      reaction time when the tool is ready, and otherwise clicks the best spot whenever the tool is ready
      while clicking. per_point and points override TCF.GLINT_SPEED and TCF.GLINT_SPEED_POINTS (0 for the
      game before 1.9.3). Prints clicks a minute, glints hit, combo lengths, the best combo a session and
      the share of clicks made at each combo size. About 25 seconds for the defaults.
"""
import sys, os, importlib.util
repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sessions = int(sys.argv[1]) if len(sys.argv) > 1 else 20
minutes = float(sys.argv[2]) if len(sys.argv) > 2 else 30
per = float(sys.argv[3]) if len(sys.argv) > 3 else None; cap = int(sys.argv[4]) if len(sys.argv) > 4 else None
sys.path.insert(0, os.path.join(repo, "tools")); os.chdir(repo)
spec = importlib.util.spec_from_file_location("th", os.path.join(repo, "tools", "test_harness.py"))
H = importlib.util.module_from_spec(spec); spec.loader.exec_module(H)
PROFILES = [
  # name, share of the time clicking, attention while clicking, attention while not clicking, reaction lo, hi, Glint Seeker level
  ("casual (clicks 30% of the time, notices 75%)", 0.30, 0.75, 0.15, 0.6, 1.6, 0),
  ("regular (clicks all the time, notices 85%)",  1.00, 0.85, 0.0, 0.5, 1.3, 0),
  ("heavy (clicks all the time, notices 95%)",    1.00, 0.95, 0.0, 0.4, 1.0, 1),
  ("grinder (notices 99%, Glint Seeker 3)",       1.00, 0.99, 0.0, 0.3, 0.8, 3),
]
for name, share, att, att2, rlo, rhi, seek in PROFILES:
    lua = H.load_addon()
    r = lua.execute(r'''
      local share, att, att2, rlo, rhi, seek, sessions, minutes, per, cap = ...
      local T = TapCatForever
      if per then T.GLINT_SPEED = per end
      if cap then T.GLINT_SPEED_POINTS = cap end
      math.randomseed(12345)
      T:SetClass("WARRIOR")
      local s = T:ProfState(); s.gold, s.lifetime = 1e12, 1e15
      local fam = T:MainProf()
      for i = 1, 6 do T:BuyOp(fam, i, 10) end
      s.tools[fam] = 46   -- 0.75 s, a well upgraded tool
      local perks = T.DepthState and T.DepthState(T).perks
      if perks then perks.glints = seek end
      T.Print = function() end; T.PlaySound = function() end
      local vis = { 1, 2, 3, 4, 5, 6 }
      local st = { glints = 0, hits = 0, runs = {}, best = 0, clicks = 0, at = {}, bonus = 0, sessions = 0 }
      for k = 0, 30 do st.at[k] = 0 end
      for sess = 1, sessions do
        T.WorkshopTest.reset(); T:WorkshopState().combo = 0
        T.toolNext = {}
        local t0 = _clock
        local tEnd = t0 + minutes * 60
        local clicking, flip = true, t0
        local plan, seenGlint = nil, nil
        local best = 0
        while _clock < tEnd do
          _clock = _clock + 0.05
          if share < 1 and _clock >= flip then
            clicking = not clicking
            flip = _clock + (clicking and 30 * share / 0.3 or 70) * (0.5 + math.random())
          end
          local before = T:WorkshopCombo()
          T:WorkshopTick(vis)
          if before > 0 and T:WorkshopCombo() == 0 then st.runs[#st.runs + 1] = before end
          local gl = T:WorkshopGlint()
          if gl and gl ~= seenGlint then
            seenGlint = gl; st.glints = st.glints + 1
            local a = clicking and att or att2
            if math.random() < a then plan = { i = gl.i, at = _clock + rlo + math.random() * (rhi - rlo), g = gl } else plan = nil end
          end
          local target
          if plan and gl == plan.g and _clock >= plan.at then target = plan.i
          elseif clicking then target = 6 end
          if target and T:ToolReadyIn(fam) <= 0 then
            local c = T:WorkshopCombo()
            local pts = math.min(T.GLINT_SPEED_POINTS, c)
            st.at[math.min(30, c)] = st.at[math.min(30, c)] + 1
            st.bonus = st.bonus + T.GLINT_SPEED * pts
            st.clicks = st.clicks + 1
            T:GatherClick(fam, target)
            if T:WorkshopCombo() > c then st.hits = st.hits + 1; plan = nil end
            if T:WorkshopCombo() > best then best = T:WorkshopCombo() end
          end
        end
        if T:WorkshopCombo() > 0 then st.runs[#st.runs + 1] = T:WorkshopCombo() end
        st.best = st.best + best
      end
      local n, sum, long = 0, 0, 0
      table.sort(st.runs)
      for _, v in ipairs(st.runs) do n = n + 1; sum = sum + v end
      local med = n > 0 and st.runs[math.floor((n + 1) / 2)] or 0
      local p90 = n > 0 and st.runs[math.max(1, math.floor(n * 0.9))] or 0
      local function share(lo) local c = 0; for k = lo, 30 do c = c + st.at[k] end; return 100 * c / math.max(1, st.clicks) end
      return string.format("clicks a minute %.1f; glints %d, hit %.0f%%; combos: %d, mean %.1f, median %d, 90th pct %d, longest %d; best per %d-min session (mean) %.1f\n    clicks at combo 0: %.0f%%, >=1: %.0f%%, >=5: %.0f%%, >=8: %.0f%%, >=10: %.0f%%, >=20: %.0f%%; average speed bonus per click %.1f%%",
        st.clicks / (sessions * minutes), st.glints, 100 * st.hits / math.max(1, st.glints), n, n > 0 and sum / n or 0, med, p90, st.runs[n] or 0, minutes, st.best / sessions,
        share(0) - share(1), share(1), share(5), share(8), share(10), share(20), 100 * st.bonus / math.max(1, st.clicks))
    ''', share, att, att2, rlo, rhi, seek, sessions, minutes, per, cap)
    print(name + ":\n    " + r)

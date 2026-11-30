# 1.6.8 Tapping and petting faces: the cat's face climbs through ten tapping faces the longer and faster
# you tap (heat from a run of taps AND the speed right now, the lower one wins, one step at a time up),
# holds while you keep tapping and (1.7.11) resets straight to calm a few seconds after the last tap, and shows ten petting faces as a petting run heads toward Happy Purrs
# (the last one when the purring starts). The setting turns both off. Every face has its art.
import os

def check(seed, load_addon):
    lua = load_addon()
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      T.TapFaceTest.reset(); T.PurrTest.reset()
      T.db.ui.mouse = true
      local cat = T.cat
      local function tapFor(sec, tps)
        local n = math.floor(sec * tps + 0.5)
        local maxLv = 0
        for i = 1, n do
          _clock = _clock + 1 / tps
          T:Tap(i % 2 == 0 and "L" or "R")
          local lv = T:TapFaceLevel(_clock)
          if lv > maxLv then maxLv = lv end
        end
        return maxLv
      end
      local function idle(sec) for i = 1, sec * 10 do _clock = _clock + 0.1; T:TapFaceLevel(_clock) end end
      -- a quick burst never reaches the top faces
      local burst = tapFor(3, 12)
      ck(burst <= 3, "3 seconds of fast tapping: at most face 3 (" .. burst .. ")")
      idle(60)
      ck(T:TapFaceLevel(_clock) == 0, "after a minute's pause: the calm face again")
      -- (1.7.11) a steady 5 taps a second reaches Legendary in under a minute, not in a few seconds
      T.TapFaceTest.reset()
      local reached
      for k = 1, 120 do
        tapFor(1, 5)
        if T:TapFaceLevel(_clock) >= 10 then reached = k; break end
      end
      ck(reached and reached >= 30 and reached <= 60, "Legendary after 30 to 60 seconds at 5 taps a second (" .. tostring(reached) .. " s)")
      -- 3 taps a second gets the middle faces, never the top
      T.TapFaceTest.reset()
      local mid = tapFor(120, 3)
      ck(mid >= 5 and mid <= 7, "3 taps a second for 2 minutes: a middle face (" .. mid .. ")")
      T.TapFaceTest.reset()
      for k = 1, 60 do tapFor(1, 5) end
      -- the cat on screen shows it
      cat:OnUpdate(0.05)
      ck(cat.faceKind == "tap10", "the cat shows face_tap10: " .. tostring(cat.faceKind))
      -- (1.7.11) slowing down doesn't bring it down a step at a time: it holds while you tap
      local seen = {}
      for i = 1, 40 do _clock = _clock + 1 / 4; T:Tap("L"); seen[#seen + 1] = T:TapFaceLevel(_clock) end
      local held = true
      for i = 1, #seen do if seen[i] ~= 10 then held = false end end
      ck(held, "4 taps a second after Legendary: it holds (" .. table.concat(seen, ",") .. ")")
      -- and a few seconds after the last tap it goes straight back to calm
      idle(2)
      ck(T:TapFaceLevel(_clock) == 10, "2 seconds after the last tap: still Legendary")
      local after = {}
      for i = 1, 15 do _clock = _clock + 0.1; after[#after + 1] = T:TapFaceLevel(_clock) end
      ck(after[#after] == 0, "3 seconds after the last tap: calm again")
      local jump = true
      for i = 2, #after do if after[i] ~= after[i - 1] and not (after[i - 1] == 10 and after[i] == 0) then jump = false end end
      ck(jump, "it resets in one go, not step by step (" .. table.concat(after, ",") .. ")")
      -- slow tapping for a long time never climbs high (needs speed)
      T.TapFaceTest.reset()
      local slow = tapFor(300, 2)
      ck(slow <= 4, "slow steady tapping for 5 minutes: face 4 at most (" .. slow .. ")")
      -- a short pause keeps the face and the heat; a longer one resets both
      T.TapFaceTest.reset()
      tapFor(60, 10)
      local before = T:TapFaceLevel(_clock)
      idle(2)
      local lv2, heat2 = T:TapFaceLevel(_clock)
      ck(lv2 == before and heat2 > 200, "a 2 second pause keeps the face and the heat (" .. lv2 .. ", " .. math.floor(heat2) .. ")")
      idle(2)
      ck(select(2, T:TapFaceLevel(_clock)) == 0 and T:TapFaceLevel(_clock) == 0, "4 seconds: reset")
      -- petting faces: they follow the run toward Happy Purrs
      T.TapFaceTest.reset()
      for i = 1, 34 do _clock = _clock + 0.3; T:PurrPet() end
      local p34 = T:PurrFaceLevel(_clock)
      ck(p34 >= 3 and p34 <= 4, "34 pets: face 3 or 4 (" .. p34 .. ")")
      cat:OnUpdate(0.05)
      ck(cat.faceKind == "pet" .. p34, "petting shows the petting face: " .. tostring(cat.faceKind))
      for i = 1, 65 do _clock = _clock + 0.3; T:PurrPet() end
      ck(T:PurrFaceLevel(_clock) == 9, "99 pets: face 9")
      _clock = _clock + 0.3; T:PurrPet()
      ck(T:PurrActive() and T:PurrFaceLevel(_clock) == 10, "Happy Purrs: Pure love")
      _clock = _clock + 3.5
      ck(T:PurrFaceLevel(_clock) == 0, "a moment later, and no more petting: back to normal")
      -- the setting
      T.db.ui.tapFaces = false
      T.TapFaceTest.reset()
      tapFor(120, 10)
      cat:OnUpdate(0.05)
      ck(not tostring(cat.faceKind):find("tap", 1, true), "faces off: no tapping face (" .. tostring(cat.faceKind) .. ")")
      T.db.ui.tapFaces = true
      -- art for every face
      for i = 1, 10 do
        ck(T.VEC["cat:face_tap" .. i] and T.VEC["cat:face_pet" .. i], "art for face " .. i)
      end
      ck(#T.TAP_FACE_NAMES == 10 and #T.PET_FACE_NAMES == 10, "names")
      return table.concat(fails, "; ")
    ''')
    if r:
        raise AssertionError("faces: " + r)
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    missing = [n for n in ["c_face_tap%d" % i for i in range(1, 11)] + ["c_face_pet%d" % i for i in range(1, 11)]
               if not os.path.exists(os.path.join(root, "Art", "v", n + ".tga"))]
    if missing: raise AssertionError("faces: missing art %r" % missing)
    print("tapping and petting faces section (a quick burst stays low, Legendary in under a minute at 5 taps a second, 3 a second gets the middle faces, it holds while tapping, "
          "resets in one go 3 seconds after the last tap, slow tapping stays low, petting faces follow the run to Happy Purrs, the setting, 20 faces drawn): all checks passed")

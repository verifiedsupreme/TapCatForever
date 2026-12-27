# standalone loader for Chess.lua + ChessAI.lua (calibration and quick checks)
import time, os
from lupa import lua51
REPO = os.environ.get("REPO", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
def load(real_time=True, fps=60.0):
    L = lua51.LuaRuntime(unpack_returned_tuples=True)
    L.execute("""
      _clock = 0
      function GetTime() return _clock end
      debugprofilestop = function() return os.clock() * 1000 end
      function CreateFrame() return { SetScript = function() end, Show = function() end, Hide = function() end } end
    """)
    T = L.eval("{}")
    for fn in ("Chess.lua", "ChessAI.lua"):
        src = open(os.path.join(REPO, fn)).read()
        f = L.execute("return function(s,n) return assert(loadstring(s,n)) end")(src, "@" + fn)
        f("TapCatForever", T)
    L.globals().T = T
    L.execute("""
      -- plays a job with simulated frames: each Step uses the CPU budget, then the clock moves on one frame
      function _runJob(job, fps)
        local dt = 1 / fps
        while not job.done do
          local t0 = os.clock()
          job:Step()
          local used = os.clock() - t0
          _clock = _clock + math.max(dt, used)
        end
        return job.move
      end
    """)
    return L, T

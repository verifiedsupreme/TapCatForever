# 1.9.2 the walking companion stands level with your cat right after login. In game (1.9.1) it stood
# too low after logging in, and a reload put it right. The game fits a model frame's camera when its
# model finishes loading, to the frame's size on screen and the model's pose and turn at that moment, and
# a camera fitted to something that has changed since stays wrong. At login the walker asks for its model
# at PLAYER_LOGIN; nothing is in memory, so it loads during the loading screen, after startIdle had sat
# it down or turned it, and the UI scale is set after that, as the world comes up. The drift check's first
# readings were taken in the first frames after the loading screen, already at the new scale, so nothing
# ever looked moved. At a reload the model is in memory and loads at once, standing, with the scale set.
# The mock's model frames: a model not in memory loads when the test says (the loading screen), one in
# memory loads inside SetDisplayInfo; on load the camera is reset and fitted to the frame's effective
# scale and the model's pose and turn (a sitting cat is a smaller box with a lower middle: a closer camera
# aimed lower), and its standing feet are drawn where that camera puts them. A standing, unturned fit at
# the frame's own scale puts them on the line the walker's BASE_Y and NUDGE were tuned to in game.

MOCK = r'''
  _uiScale = 1
  _inMemory = {}
  _models = {}
  local T = TapCatForever
  local POSE = { [0] = { 1, 1 }, [4] = { 1, 1 }, [97] = { 0.8, 0.55 }, [100] = { 0.45, 1.0 } }
  local TRICK = { 0.75, 0.6 }
  local realCreate = CreateFrame
  CreateFrame = function(kind, name, parent, ...)
    local f = realCreate(kind, name, parent, ...)
    if kind == "PlayerModel" then
      _models[#_models + 1] = f
      f.mw, f.mh, f.anim, f.facing, f.dscale = 100, 100, 0, 0, 1
      f.SetSize = function(self, w, h) self.mw, self.mh = w, h end
      f.GetWidth = function(self) return self.mw end
      f.GetHeight = function(self) return self.mh end
      f.GetEffectiveScale = function(self) return _uiScale * (T.db and T.db.ui.scale or 1) end
      f.SetPoint = function(self, p, rel, rp, x, y) self.pt = { p, rel, rp, x or 0, y or 0 } end
      f.SetAnimation = function(self, id) self.anim = id end
      f.SetFacing = function(self, v) self.facing = v end
      f.SetCamDistanceScale = function(self, s) self.dscale = s end
      f.SetPortraitZoom = function(self, z) self.zoom = z end
      f.SetAlpha = function(self, a) self.alpha = a end
      f.GetModelFileID = function(self) return self.display and 123456 or nil end
      f.ClearModel = function(self) self.display, self.loaded, self.pending, self.fit, self.anim = nil, false, nil, nil, 0 end
      -- loaded: the camera reset and fitted to the frame and the model as they are now
      f._load = function(self)
        self.pending, self.loaded = nil, true
        _inMemory[self.display] = true
        self.fit = { pose = self.anim, facing = self.facing, scale = self:GetEffectiveScale() }
        self.dscale, self.zoom = 1, nil
        self.loads = (self.loads or 0) + 1
        if self.scripts.OnModelLoaded then self.scripts.OnModelLoaded(self) end
      end
      f.SetDisplayInfo = function(self, id)
        self.display, self.loaded, self.fit = id, false, nil
        if _inMemory[id] then self:_load() else self.pending = true end
      end
    elseif name == "TapCatForeverCompanion" then
      f.SetPoint = function(self, p, rel, rp, x, y) self.pt = { p, rel, rp, x or 0, y or 0 } end
    end
    return f
  end
  -- the loading screen ends: every model asked for has loaded
  function _loadPending() for _, m in ipairs(_models) do if m.pending then m:_load() end end end
  -- where a walker model frame draws the companion's standing feet, from the frame's bottom (frame units),
  -- and how tall it draws it standing
  function _drawn(m)
    local f = m.fit
    if not (m.loaded and f) then return nil end
    local b = T.MODEL_BOUNDS and T.MODEL_BOUNDS[m.display] or { 1.25, 1.9, 1.0 }
    local h, L, W = b[1], b[2], b[3]
    local function box(pose, facing)
      local k = POSE[pose] or TRICK
      local bh, bl = h * k[1], L * k[2]
      local sn, cs = math.abs(math.sin(facing)), math.abs(math.cos(facing))
      local across, depth = bl * sn + W * cs, bl * cs + W * sn
      return 0.5 * math.sqrt(bh * bh + across * across + depth * depth), bh / 2
    end
    local r0 = box(0, 0)
    local r, aim = box(f.pose, f.facing)
    local G = T.COMPANION_GEOM
    -- px per yard: VIS tall standing at the room's distance; a closer fit draws it bigger; a frame
    -- now at another size on screen than when fitted still draws it at the fitted size
    local p = (T.COMPANION_VIS / h) * (r0 / r) * (T.COMPANION_ROOM / m.dscale) * (f.scale / m:GetEffectiveScale())
    return m.mh / 2 - aim * p - T.COMPANION_NUDGE, h * p
  end
  -- the companion's feet against your cat's: 0 when level (nil: nothing drawn yet)
  function _feetOff()
    local w = T.CompanionWalkerFrame()
    local m = w and w.model
    if not (m and m:IsShown() and m.pt and w.pt) then return nil, "no model" end
    local feet, tall = _drawn(m)
    if not feet then return nil, "not loaded" end
    if w.pt[2] ~= T.cat.frame or w.pt[5] ~= 0 then return nil, "the walker isn't on your cat's frame's bottom" end
    if m.pt[2] ~= w then return nil, "the model isn't on the walker" end
    return m.pt[5] + feet - T.COMPANION_GEOM.feet, tall
  end
  function _run(sec, first)
    local w = T.CompanionWalkerFrame()
    if first then _update(first) end
    for _ = 1, math.floor(sec / 0.05 + 0.5) do _update(0.05) end
  end
  -- every idle is the pose the test asks for (a trick, so the walker's own random draw doesn't decide)
  T.CompanionIdlePick = function(self, c, r) return _pose, 30 end
'''

SAVE = ('TapCatForeverDB = { coins = 100, companions = { v175 = true, owned = { orange = 1 }, walk = true, walkShown = true }, '
        'cats = { classData = { MAGE = { companion = "orange" } } } }')


def session(load_addon, seed, pose, in_memory=False, scale_at_login=1.25):
    L = load_addon(login=False)
    L.execute("math.randomseed(%d)" % seed)
    L.execute(MOCK)
    L.execute(SAVE)
    L.execute("_pose = %s" % pose)
    if in_memory:
        L.execute("_inMemory[TapCatForever.COMPANION_BY_KEY.orange.display] = true")
    # the UI scale before the game sets the saved one (a reload: already set)
    L.execute("_uiScale = %s" % (1 if in_memory else scale_at_login))
    L.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    return L


def check(seed, load_addon):
    fails = []

    def ck(c, m):
        if not c and len(fails) < 20:
            fails.append(m)

    poses = [("97", "sitting"), ("100", "curled up asleep"), ("0", "standing, turned toward your cat"),
             ("TapCatForever.COMPANION_ANIM.sit", "a sitting trick")]
    for pose, what in poses:
        # (a) a login: the model loads during the loading screen, after it sat down or turned; the UI scale
        # is set after that; the first frame after the loading screen is a long one
        L = session(load_addon, seed, pose)
        r = L.execute(r'''
          local T = TapCatForever
          local w = T.CompanionWalkerFrame()
          if not (w and w:IsShown() and w.mode == "classic" and w.model) then return "no PlayerModel walker at login" end
          local m = w.model
          if not m.pending then return "the model is in memory at a login?" end
          local out = {}
          out[#out + 1] = string.format("asked standing:%s facing:%.2f", tostring(m.anim == 0), m.facing)
          _loadPending()
          _uiScale = 1
          _fire("PLAYER_ENTERING_WORLD")
          _run(3, 15)
          local off, tall = _feetOff()
          out[#out + 1] = string.format("off:%s tall:%s", off and string.format("%.2f", off) or tostring(tall), tall and string.format("%.1f", tall) or "-")
          out[#out + 1] = "refreshes:" .. (w.refreshes or 0)
          -- a minute on: it stays level, no fresh frame after fresh frame
          local n = w.refreshes or 0
          _run(60)
          local off2 = _feetOff()
          out[#out + 1] = string.format("later:%s more:%d", off2 and string.format("%.2f", off2) or "nil", (w.refreshes or 0) - n)
          return table.concat(out, " ")
        ''')
        import re
        mm = re.search(r"off:([-\d.]+) tall:([-\d.]+)", r)
        later = re.search(r"later:([-\d.]+) more:(\d+)", r)
        ck(mm and abs(float(mm.group(1))) <= 1, "login, %s: its feet level with your cat's (%s)" % (what, r))
        ck(mm and abs(float(mm.group(2)) - L.eval("TapCatForever.COMPANION_VIS")) <= 1, "login, %s: its size (%s)" % (what, r))
        ck(later and abs(float(later.group(1))) <= 1 and int(later.group(2)) <= 1, "login, %s: a minute later still level, no refresh loop (%s)" % (what, r))

    # (b) the 1.9.1 order, pinned: the camera fitted at login is what was wrong. Without the fresh frame
    # (refreshes turned off) a login stands it off the line, so the mock does reproduce the bug
    L = session(load_addon, seed, "97")
    r = L.execute(r'''
      local T = TapCatForever
      local w = T.CompanionWalkerFrame()
      local m = w.model
      -- what 1.9.1 did: asked for its model, then sat it down before the model had loaded
      m:SetAnimation(97); m:SetFacing(0.55)
      _loadPending()
      _uiScale = 1
      local off = _feetOff()
      return off and string.format("%.2f", off) or "nil"
    ''')
    ck(r != "nil" and abs(float(r)) > 3, "the mock reproduces 1.9.1's login: fitted sitting at the old scale it stands off the line (%s)" % r)

    # (c) a reload: the model is in memory and loads at once, standing, with the scale already set
    L = session(load_addon, seed, "97", in_memory=True)
    r = L.execute(r'''
      local T = TapCatForever
      local w = T.CompanionWalkerFrame()
      _fire("PLAYER_ENTERING_WORLD")
      _run(3, 2)
      local off, tall = _feetOff()
      return string.format("%s %s %d", off and string.format("%.2f", off) or "nil", tall and string.format("%.1f", tall) or "-", w.refreshes or 0)
    ''')
    p = r.split()
    ck(p[0] != "nil" and abs(float(p[0])) <= 1, "reload: level with your cat (%s)" % r)
    ck(p[2] == "0", "reload: no fresh frame needed (%s)" % r)

    # (e) what it costs and what can't loop: its size on screen is read a few times a second, not every
    # frame; a game whose readings as a model loads disagree with the ones it gives later gets one fresh
    # frame, not one after another; a model the game keeps loading again by itself gets a fresh frame
    # at most every half minute
    L = session(load_addon, seed, "97")
    r = L.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c and #fails < 20 then fails[#fails + 1] = m end end
      local w = T.CompanionWalkerFrame()
      _loadPending(); _uiScale = 1; _fire("PLAYER_ENTERING_WORLD"); _run(3, 15)
      local m = w.model
      local reads, real = 0, m.GetEffectiveScale
      m.GetEffectiveScale = function(self) reads = reads + 1; return real(self) end
      for _ = 1, 60 do _update(1 / 60) end
      m.GetEffectiveScale = real
      ck(reads <= 12, "its size on screen read a few times a second, not every frame: " .. reads .. " reads in 60 frames")
      -- readings as a model loads that never match the later ones
      local n = w.refreshes or 0
      local lie = true
      for _, f in ipairs(_models) do
        local g = f.GetEffectiveScale
        f.GetEffectiveScale = function(self) if self._inLoad and lie then return g(self) * 1.3 end return g(self) end
        local ld = f._load
        f._load = function(self) self._inLoad = true; ld(self); self._inLoad = nil end
      end
      T.db.ui.scale = 1.2; T.hud:ApplySettings(); _run(20)
      ck((w.refreshes or 0) - n <= 2, "no fresh frame after fresh frame when the game's readings disagree: " .. ((w.refreshes or 0) - n))
      ck(w.model:IsShown() and not w.swap, "a companion still showing")
      lie = false
      T.db.ui.scale = 1; T.hud:ApplySettings(); _run(3)
      local n2 = w.refreshes or 0
      _run(10)
      ck((w.refreshes or 0) == n2, "settled again once the readings agree: " .. ((w.refreshes or 0) - n2))
      -- the game loading its model again by itself every few seconds
      n = w.refreshes or 0
      for _ = 1, 10 do
        w.model:_load()
        _run(6)
      end
      local more = (w.refreshes or 0) - n
      ck(more >= 1 and more <= 3, "a model loaded again by itself: a fresh frame at most every half minute: " .. more .. " in 60 s")
      return table.concat(fails, "; ")
    ''')
    ck(not r, "costs and loops: " + str(r))

    # (d) the login session goes on: Cat size, a size still changing, combat and a loading screen into an
    # instance, every companion, CompanionRoom
    L = session(load_addon, seed, "97")
    r = L.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c and #fails < 20 then fails[#fails + 1] = m end end
      local function level(tag)
        local off, tall = _feetOff()
        ck(off and math.abs(off) <= 1, tag .. ": feet level with your cat's (" .. tostring(off) .. ", " .. tostring(tall) .. ")")
        ck(tall and math.abs(tall - T.COMPANION_VIS) <= 1, tag .. ": its size (" .. tostring(tall) .. ")")
      end
      local w = T.CompanionWalkerFrame()
      _loadPending(); _uiScale = 1; _fire("PLAYER_ENTERING_WORLD"); _run(3, 15)
      level("login")
      ck(w.lastStale and w.lastStale:find("scale", 1, true), "a fresh frame because the scale changed: " .. tostring(w.lastStale))
      ck(not w.model.held and w.model.anim == w.anim, "it takes its pose once loaded: " .. tostring(w.model.anim) .. " " .. tostring(w.anim))
      -- Cat size (Settings slider or /tcf scale): one fresh frame once it rests
      T.db.ui.scale = 1.6; T.hud:ApplySettings(); _run(2)
      level("Cat size 1.6")
      -- a size still changing (Ctrl+wheel): no fresh frame until it stops
      local n = w.refreshes or 0
      for i = 1, 20 do T.db.ui.scale = 1.6 - i * 0.03; T.hud:ApplySettings(); _update(0.05) end
      ck((w.refreshes or 0) == n, "no fresh frame while the size is still changing: " .. ((w.refreshes or 0) - n))
      _run(2)
      ck((w.refreshes or 0) == n + 1, "one once it rests: " .. ((w.refreshes or 0) - n))
      level("Cat size 1.0")
      T.db.ui.scale = 0.6; T.hud:ApplySettings(); _run(2)
      level("Cat size 0.6")
      -- in combat, then a loading screen into an instance: the game loads its model again by itself while it sits
      _combat = true
      _run(6)
      for _ = 1, 120 do if w.anim == 97 and not w.walking then break end; _run(1) end
      _inInstance = "party"
      local m = w.model
      ck(m.anim == 97, "sitting before the loading screen: " .. tostring(m.anim))
      m:_load()
      _fire("PLAYER_ENTERING_WORLD")
      _run(3, 12)
      level("in combat, after a loading screen into an instance")
      ck(w.lastWhy == "its model loaded again", "a fresh frame because its model loaded again: " .. tostring(w.lastWhy))
      _combat = false
      T.db.ui.scale = 1; T.hud:ApplySettings(); _run(2)
      -- every companion, small and big: chosen when its model isn't in memory, sat down before it loads
      local db = T.db
      for _, c in ipairs(T.COMPANIONS) do db.companions.owned[c.key] = 1 end
      local done = 0
      for i, c in ipairs(T.COMPANIONS) do
        _inMemory[c.display] = nil
        _pose = (i % 3 == 0) and 100 or (i % 3 == 1) and 97 or 0
        ck(T:SetCompanion(c.key), c.key .. ": chosen")
        _run(0.5)
        -- (half of them see the UI scale change while their model loads)
        if i % 2 == 0 then _uiScale = 0.9 end
        _loadPending()
        if i % 2 == 0 then _uiScale = 1 end
        _run(2, 8)
        ck(w.comp == c, c.key .. ": walking")
        level(c.key)
        done = done + 1
      end
      _pose = 97
      -- /run TapCatForever:CompanionRoom(...) still works: a nudge moves its feet by that much
      T.db.ui.chat = true
      local chat0 = #_chat
      T:CompanionRoom(7, 8, -4)
      _run(2)
      local off = _feetOff()
      ck(off and math.abs(off - (-4 - T.COMPANION_NUDGE)) <= 1, "CompanionRoom nudge -4: " .. tostring(off))
      ck(#_chat > chat0 and _chat[#_chat]:find("Companion room 7.00, width 8.0, nudge -4.", 1, true), "CompanionRoom says so: " .. tostring(_chat[#_chat]))
      T:CompanionRoom()
      _run(2)
      level("CompanionRoom back to the defaults")
      return table.concat(fails, "; ") .. "|" .. done
    ''')
    msg, done = r.split("|")
    if msg:
        fails.append(msg)
    assert not fails, "companion at login: " + "; ".join(fails)
    print("companion at login section (a login in every pose with the UI scale set after the loading screen, "
          "the 1.9.1 order reproduced, a reload, Cat size and a size still changing, combat and a loading screen "
          "into an instance, all %s companions, CompanionRoom, its size read a few times a second, no refresh loop when the game's readings disagree or it keeps loading its model again): all checks passed" % done)

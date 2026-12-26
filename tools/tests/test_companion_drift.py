# 1.7.17 the walking companion no longer grows and sinks over a long session. In game (the PlayerModel
# walker) the cat slowly got bigger and lower over about half an hour, whatever its pose, and a reload
# fixed it. Its camera isn't set again every second any more (1.7.16 did); once a model has loaded the
# camera readings are noted, checked every few seconds, and if anything moved the companion moves to a
# fresh model frame (two are kept): set up unseen, in its spot before its model is asked for, shown once
# its model has loaded, then the old one fades out under it. A frame still loading is never shown empty
# (the change waits, or is called off). A drift found mid-walk waits a little for the walk to end. A
# fresh frame every 5 minutes too, only while it isn't walking. /tcf compcam prints the numbers.
# The mock's model frames get camera readings here (some clients lack some of them: those are skipped).
# Like the game may, the mock reports a just-set camera only after the next frame is drawn, so the
# camera is noted a moment after the load, not inside it.

def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c and #fails < 15 then fails[#fails + 1] = m end end
      local F = T.COMPANION_FRESH
      -- model frames that report a camera; a load finishes when the test says so (loadAll)
      local models, camCalls = {}, 0
      local realCreate = CreateFrame
      CreateFrame = function(kind, name, parent, ...)
        local f = realCreate(kind, name, parent, ...)
        if kind == "PlayerModel" then
          models[#models + 1] = f
          f.dist, f.z, f.alpha = 7, -1.5, 1
          f.GetCameraDistance = function(self) return self.dist end
          f.GetCameraPosition = function(self) return 3.5, 0, self.z end
          f.GetCamDistanceScale = false           -- a client without this one: skipped
          f.GetPortraitZoom = function(self) return _jitter and math.random() or 0 end
          f.GetModelFileID = function(self) return self.display and not (_slowFile and self.pending) and 123456 or nil end
          -- a model set: its camera where the addon puts it (7 away, 1.5 down) once it has loaded
          f.SetDisplayInfo = function(self, id) self.display, self.pending, self.ptAtLoad, self.dist, self.z = id, true, self.pt, 7, -1.5 end
          f.ClearModel = function(self) self.display, self.pending = nil, nil end
          f.SetAlpha = function(self, a) self.alpha = a end
          f.SetAnimation = function(self, id) self.animNow = id end
          f.SetFacing = function(self, v) self.facingNow = v end
          f.SetCamDistanceScale = function(self) camCalls = camCalls + 1 end
          f.SetPortraitZoom = function(self) camCalls = camCalls + 1 end
          f.SetPoint = function(self, p, rel, rp, x, y) self.pt = string.format("%s %s %.2f %.2f", p, tostring(rp), x or 0, y or 0) end
        end
        return f
      end
      -- a load: the camera the game reports is its default (9) until the next frame is drawn
      local function loadAll()
        for _, m in ipairs(models) do
          if m.pending then
            m.pending = nil
            m.settleTo, m.dist = m.settleTo or m.dist, 9
            if m.scripts.OnModelLoaded then m.scripts.OnModelLoaded(m) end
          end
        end
      end
      local function drawn()
        for _, m in ipairs(models) do if m.settleTo then m.dist, m.settleTo = m.settleTo, nil end end
      end
      local db = T.db
      db.coins = 1e7
      T:BuyCompanion("orange"); T:SetCompanion("orange"); T:BuyCompanionWalk()
      T:CompanionRefresh()
      local w = T.CompanionWalkerFrame()
      ck(w and w:IsShown() and w.mode == "classic", "the PlayerModel walker")
      local m1 = w.model
      ck(m1 and m1.display == T.COMPANION_BY_KEY.orange.display, "its model is set")
      local fn = w.scripts.OnUpdate
      local function run(sec, dt)
        dt = dt or 0.1
        for _ = 1, math.floor(sec / dt + 0.5) do drawn(); _clock = _clock + dt; fn(w, dt) end
      end
      -- wait for a change to a fresh frame (a drift found mid-walk waits for the walk to end, a while at most)
      local function waitSwap()
        local t, walking = 0, false
        while t < F.hold + 3 * F.every and not w.swap do walking = w.walking; run(0.1); t = t + 0.1 end
        return w.swap, walking, t
      end
      loadAll()
      ck(not w.base, "the camera isn't noted inside the load (the game may not report it yet)")
      run(F.loadSettle + 0.1)
      ck(w.base and w.base.GetCameraDistance == 7 and w.base["GetCameraPosition.3"] == -1.5, "the camera is noted once the model has loaded: "
        .. tostring(w.base and w.base.GetCameraDistance))
      ck(w.base and w.base.GetCamDistanceScale == nil, "a reading the client doesn't have is skipped")
      -- (a) its camera isn't set again and again
      camCalls = 0
      run(60)
      ck(camCalls == 0, "no camera calls while nothing moves (1.7.16 set it every second): " .. camCalls)
      ck((w.refreshes or 0) == 0 and w.model == m1, "nothing moved: no fresh frame")
      -- (b, c) the camera creeps closer and lower: one fresh frame, set up unseen
      m1.dist, m1.z = 6.6, -1.7
      local sw, walking, took = waitSwap()
      ck(w.refreshes == 1 and sw, "the camera moved: a fresh frame (" .. tostring(w.refreshes) .. ")")
      ck(not walking or took >= F.hold, "it waits for a walk to end (a while at most): " .. took)
      local m2 = sw and sw.m
      ck(m2 and m2 ~= m1 and #models == 2, "the second model frame")
      if m2 then
        ck(m2.display == T.COMPANION_BY_KEY.orange.display and m2.comp == w.comp, "the same companion")
        -- (1.9.2) asked for standing and facing you: the game fits its camera to the pose a model loads in
        ck(m2.held and m2.facingNow == 0 and m2.wantFacing == m1.camFacing, "facing you while it loads, then the same facing: "
          .. tostring(m2.facingNow) .. " " .. tostring(m2.wantFacing) .. " " .. tostring(m1.camFacing))
        ck(m2.animNow == 0, "standing while it loads: " .. tostring(m2.animNow) .. " " .. tostring(w.anim))
        ck(m2:IsShown() and m2.alpha == 0, "unseen until its model has loaded")
        ck(m1:IsShown() and m1.alpha == 1 and w.model == m1, "the old one still showing")
        ck(m2.pt == m1.pt and m2.pt ~= nil, "in the same spot: " .. tostring(m2.pt) .. " / " .. tostring(m1.pt))
        ck(m2.ptAtLoad == m1.pt, "in its spot before its model was asked for: " .. tostring(m2.ptAtLoad))
        ck(w.lastDrift and w.lastDrift:find("GetCameraDistance", 1, true) and w.lastDrift:find("GetCameraPosition.3", 1, true),
          "what moved: " .. tostring(w.lastDrift))
        run(0.5)
        ck(m1:IsShown() and w.model == m1 and m2.alpha == 0, "still loading: the old one stays")
        loadAll()
        ck(not m2.held and m2.camFacing == m1.camFacing and m2.facingNow == m1.camFacing, "loaded: the same facing: "
          .. tostring(m2.facingNow) .. " " .. tostring(m1.camFacing))
        ck(m2.animNow == (w.anim or 0) and m1.animNow == m2.animNow, "loaded: the same animation: " .. tostring(m2.animNow) .. " " .. tostring(w.anim))
        run(0.05, 0.05)
        ck(w.model == m2 and m2.alpha == 1 and m1:IsShown() and m1.alpha == 1, "loaded: the fresh one shows, over the old one for a moment")
        run(0.05, 0.05)
        ck(m1:IsShown() and m1.alpha > 0 and m1.alpha < 1, "the old one fades out under it: " .. tostring(m1.alpha))
        run(0.3)
        ck(not m1:IsShown() and m1.alpha == 1 and m2:IsShown() and not w.swap, "then the old one goes")
        run(F.loadSettle)
        ck(w.base and w.base.GetCameraDistance == 7, "the fresh frame's camera is noted")
        -- facing and pose follow the frame showing now
        local x = w.x
        run(20)
        ck(m2.facingNow == m2.camFacing and m2.animNow == w.anim, "the fresh frame walks and turns")
        ck(w.refreshes == 1, "and nothing else moved: still one fresh frame (" .. tostring(w.refreshes) .. ")")
        ck(camCalls <= 6, "camera calls only when a model was set: " .. camCalls)
      end
      -- a fresh frame whose game never says its model loaded: shown after a short wait anyway
      local cur = w.model
      cur.dist = 6.5
      waitSwap()
      local m3 = w.swap and w.swap.m
      ck(w.refreshes == 2 and m3 == m1, "the other frame again (double buffer): " .. tostring(w.refreshes) .. " " .. tostring(m3 == m1) .. " " .. #models .. " " .. tostring(w.lastWhy))
      run(F.wait + 0.3)
      ck(w.model == m1 and m1.alpha == 1 and not cur:IsShown(), "no load event: it takes over after " .. F.wait .. " s")
      run(F.settle + 0.2)
      ck(w.base and w.base.GetCameraDistance == 7, "its camera noted after a wait")
      -- the load comes after all, with the game's camera: noted again, no false drift
      local r0 = w.refreshes
      loadAll(); run(F.loadSettle + 0.2)
      ck(w.base and w.base.GetCameraDistance == 7, "a late load notes the camera again")
      run(2 * F.every)
      ck(w.refreshes == r0, "and no false drift after it")
      -- a fresh frame whose model is still loading (just after a loading screen, say): the old one stays
      _slowFile = true
      run(F.early)      -- (a camera that moves this soon after it was noted could be one that moves by itself)
      cur = w.model
      cur.dist = 6.4
      waitSwap()
      local m4 = w.swap and w.swap.m
      run(F.wait + 0.5)
      ck(m4 and w.model == cur and cur:IsShown() and cur.alpha == 1 and m4.alpha == 0, "still loading after " .. F.wait .. " s: the old one stays")
      loadAll(); run(0.1)
      ck(m4 and w.model == m4 and m4.alpha == 1, "then loaded: the fresh one shows")
      run(F.loadSettle + 0.5)
      -- and one that never loads: the change is called off, the old one stays as it was
      run(F.early)      -- (a camera that moves this soon after it was noted could be one that moves by itself)
      cur = w.model
      cur.dist = 6.3
      waitSwap()
      local m5 = w.swap and w.swap.m
      run(F.giveUp + 0.5)
      ck(m5 and not w.swap and w.model == cur and cur:IsShown() and cur.alpha == 1 and not m5:IsShown(),
        "a model that never loads: the change is called off, the old one stays")
      ck(w.base and w.base.GetCameraDistance == 7, "and it is still watched (tried again later)")
      _slowFile = false
      cur.dist = 7
      run(F.every + 0.2)
      loadAll()
      -- (c) every 5 minutes a fresh frame anyway, only while it isn't walking
      local n0, bad, done = w.refreshes, 0, false
      for _ = 1, 3300 do
        local walking = w.walking
        _clock = _clock + 0.1; fn(w, 0.1)
        if w.refreshes > n0 and not done then
          done = true
          if walking then bad = bad + 1 end
        end
        loadAll()
      end
      ck(done and bad == 0 and w.lastWhy:find("5 minute", 1, true), "the 5 minute refresh, never mid-walk: " .. tostring(w.lastWhy))
      ck(w.refreshes == n0 + 1, "only one in 5 and a half minutes: " .. (w.refreshes - n0))
      -- a reading that moves by itself is soon left out, so it doesn't refresh over and over
      _jitter = true
      local n1 = w.refreshes
      run(90); loadAll(); run(30)
      local n2 = w.refreshes
      run(60)
      ck(w.noisy and w.noisy.GetPortraitZoom and w.refreshes == n2 and n2 - n1 <= 3, "a reading that never sits still stops counting: "
        .. (n2 - n1) .. " then " .. (w.refreshes - n2))
      _jitter = false
      -- (d) /tcf compcam
      local c0 = #_chat
      SlashCmdList.TAPCATFOREVER("compcam")
      local text = table.concat(_chat, "\n", c0 + 1)
      ck(text:find("Companion camera", 1, true) and text:find("GetCameraDistance: now 7.0000, when set 7.0000", 1, true), "/tcf compcam prints: " .. text)
      ck(not text:find("!", 1, true), "no exclamation marks")
      -- hidden and shown again: one frame showing, the camera noted afresh
      run(F.every + 0.2)
      w.model.dist = 5
      waitSwap()
      ck(w.swap, "a change under way")
      T:SetCompanionWalkShown(false); T:SetCompanionWalkShown(true)
      w.model.dist = 5
      local shown = 0
      for _, m in ipairs(models) do if m:IsShown() and m.display then shown = shown + 1 end end
      ck(not w.swap and shown == 1 and w.model.alpha == 1, "shown again: only the current frame (" .. shown .. ")")
      loadAll(); run(F.loadSettle + 0.1)
      ck(w.base and w.base.GetCameraDistance == 5, "and its camera noted afresh")
      -- try another room (TCF:CompanionRoom): every frame follows
      T:CompanionRoom(6)
      for _, m in ipairs(models) do ck(m.camScale == 6, "CompanionRoom: every frame") end
      T:CompanionRoom(T.COMPANION_ROOM)
      -- a plain frame (no readings at all) doesn't break anything
      local plain = realCreate("Frame")
      local rd = T.CompanionCamReadings(plain)
      ck(rd.GetWidth == 140 and rd.GetCameraDistance == nil, "a frame without the camera methods")
      CreateFrame = realCreate
      SlashCmdList.TAPCATFOREVER("compcam")
      T:SetCompanionWalkShown(false)
      c0 = #_chat
      SlashCmdList.TAPCATFOREVER("compcam")
      ck(_chat[#_chat]:find("No walking companion", 1, true), "/tcf compcam with no companion out")
      return table.concat(fails, "; ")
    ''')
    assert r == "", "companion drift: " + r
    print("companion drift section (no camera calls every second, camera noted a moment after the model loads, a drift moves it to a fresh "
          "frame placed before its model is asked for and shown only once loaded, the old one fading out, same companion, pose, facing "
          "and spot, double buffer, load timeout, a late load, a frame still loading or never loading, a drift mid-walk waits, "
          "the 5 minute refresh never mid-walk, "
          "noisy readings left out, /tcf compcam, hide and show, CompanionRoom, missing methods): all checks passed")

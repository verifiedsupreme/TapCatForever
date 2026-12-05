# 1.7.17 the walking companion no longer grows and sinks over a long session. In game (the PlayerModel
# walker) the cat slowly got bigger and lower over about half an hour, whatever its pose, and a reload
# fixed it. Its camera isn't set again every second any more (1.7.16 did); once a model has loaded the
# camera readings are noted, checked every few seconds, and if anything moved the companion moves to a
# fresh model frame (two are kept): set up unseen, shown once its model has loaded, then the old one goes.
# A fresh frame every 5 minutes too, only while it isn't walking. /tcf compcam prints the numbers.
# The mock's model frames get camera readings here (some clients lack some of them: those are skipped).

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
          f.GetModelFileID = function(self) return self.display and 123456 or nil end
          f.SetDisplayInfo = function(self, id) self.display, self.pending = id, true end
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
      local function loadAll()
        for _, m in ipairs(models) do
          if m.pending then m.pending = nil; if m.scripts.OnModelLoaded then m.scripts.OnModelLoaded(m) end end
        end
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
        for _ = 1, math.floor(sec / dt + 0.5) do _clock = _clock + dt; fn(w, dt) end
      end
      loadAll()
      ck(w.base and w.base.GetCameraDistance == 7 and w.base["GetCameraPosition.3"] == -1.5, "the camera is noted once the model has loaded")
      ck(w.base and w.base.GetCamDistanceScale == nil, "a reading the client doesn't have is skipped")
      -- (a) its camera isn't set again and again
      camCalls = 0
      run(60)
      ck(camCalls == 0, "no camera calls while nothing moves (1.7.16 set it every second): " .. camCalls)
      ck((w.refreshes or 0) == 0 and w.model == m1, "nothing moved: no fresh frame")
      -- (b, c) the camera creeps closer and lower: one fresh frame, set up unseen
      m1.dist, m1.z = 6.6, -1.7
      for _ = 1, 40 do if w.swap then break end; run(0.1) end
      local sw = w.swap
      ck(w.refreshes == 1 and sw, "the camera moved: a fresh frame (" .. tostring(w.refreshes) .. ")")
      local m2 = sw and sw.m
      ck(m2 and m2 ~= m1 and #models == 2, "the second model frame")
      if m2 then
        ck(m2.display == T.COMPANION_BY_KEY.orange.display and m2.comp == w.comp, "the same companion")
        ck(m2.camFacing == m1.camFacing and m2.facingNow == m1.camFacing, "the same facing: " .. tostring(m2.camFacing) .. " " .. tostring(m1.camFacing))
        ck(m2.animNow == (w.anim or 0) and m1.animNow == m2.animNow, "the same animation: " .. tostring(m2.animNow) .. " " .. tostring(w.anim))
        ck(m2:IsShown() and m2.alpha == 0, "unseen until its model has loaded")
        ck(m1:IsShown() and m1.alpha == 1 and w.model == m1, "the old one still showing")
        ck(m2.pt == m1.pt and m2.pt ~= nil, "in the same spot: " .. tostring(m2.pt) .. " / " .. tostring(m1.pt))
        ck(w.lastDrift and w.lastDrift:find("GetCameraDistance", 1, true) and w.lastDrift:find("GetCameraPosition.3", 1, true),
          "what moved: " .. tostring(w.lastDrift))
        run(0.5)
        ck(m1:IsShown() and w.model == m1 and m2.alpha == 0, "still loading: the old one stays")
        loadAll()
        run(0.05, 0.05)
        ck(w.model == m2 and m2.alpha == 1 and m1:IsShown(), "loaded: the fresh one shows, over the old one for a moment")
        run(0.3)
        ck(not m1:IsShown() and m2:IsShown() and not w.swap, "then the old one goes")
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
      for _ = 1, 40 do if w.swap then break end; run(0.1) end
      local m3 = w.swap and w.swap.m
      ck(w.refreshes == 2 and m3 == m1, "the other frame again (double buffer): " .. tostring(w.refreshes) .. " " .. tostring(m3 == m1) .. " " .. #models .. " " .. tostring(w.lastWhy))
      run(F.wait + 0.3)
      ck(w.model == m1 and m1.alpha == 1 and not cur:IsShown(), "no load event: it takes over after " .. F.wait .. " s")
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
      for _ = 1, 40 do if w.swap then break end; run(0.1) end
      ck(w.swap, "a change under way")
      T:SetCompanionWalkShown(false); T:SetCompanionWalkShown(true)
      local shown = 0
      for _, m in ipairs(models) do if m:IsShown() and m.display then shown = shown + 1 end end
      ck(not w.swap and shown == 1 and w.model.alpha == 1, "shown again: only the current frame (" .. shown .. ")")
      loadAll()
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
    print("companion drift section (no camera calls every second, camera noted after the model loads, a drift moves it to a fresh frame "
          "shown only once loaded, same companion, pose, facing and spot, double buffer, load timeout, the 5 minute refresh never mid-walk, "
          "noisy readings left out, /tcf compcam, hide and show, CompanionRoom, missing methods): all checks passed")

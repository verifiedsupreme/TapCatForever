# 1.7.17 the cat's face changes smoothly. Each face is its own file, and one shown for the first time
# could draw nothing for a frame while it loaded: a flash. Every face and eye file is kept loaded from the
# start (1x1 textures you can't see), and a face change keeps the old face drawn faintly just under the
# new one, fading out over a few frames (a backstop: it starts faint, and old coloured eyes are kept only
# when the new face has open eyes too, so no bright eyes over closed ones). The frame a change happens on
# always draws the old face, even a long one. A blink stays instant, and never shows for a single frame
# (1.8.0: not even when a pet or a tap face comes in just as it starts)
# when the face comes back to normal. The cat on screen, the window's preview cats, and a static cat.

def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c and #fails < 15 then fails[#fails + 1] = m end end
      local ART = T.ART_PATH .. "v\\"
      -- textures that remember their alpha, size and colour
      local realCreate = CreateFrame
      CreateFrame = function(...)
        local f = realCreate(...)
        local ct = f.CreateTexture
        f.CreateTexture = function(self, name, layer, inh, sub)
          local t = ct(self, name, layer, inh, sub)
          t.layer, t.sub, t.alpha, t.parent = layer, sub, 1, self
          t.SetAlpha = function(s, a) s.alpha = a end
          t.SetSize = function(s, w, h) s.w, s.h = w, h end
          t.SetVertexColor = function(s, r, g, b) s.col = { r, g, b } end
          return t
        end
        return f
      end
      -- a skin with coloured eyes
      local skin
      for _, it in pairs(T.ITEMS) do if it.source == "skin" and it.eyes and not skin then skin = it end end
      ck(skin, "a skin with coloured eyes")
      local look = T:GetAppearance()
      look.skin = skin
      local function faceOf(cat) return cat.vt.face.tex end
      local function fadeOut(cat) for _ = 1, 10 do cat:FaceFadeStep(0.05) end end
      local function test(cat, tag)
        cat:ApplyAppearance(look)
        -- (a) every face and eye drawing kept loaded, unseen
        local n, want = 0, 0
        for key, e in pairs(T.VEC) do
          if key:match("^cat:face_") or key:match("^cat:iris_") then
            want = want + 1
            local t = cat.vpre and cat.vpre[key]
            if t and t.tex == ART .. e[1] and t:IsShown() and t.alpha <= 0.02 and t.w == 1 and t.h == 1 then n = n + 1 end
          end
        end
        ck(want >= 27 and n == want, tag .. ": every face preloaded (" .. n .. " of " .. want .. ")")
        -- under the new face: the old face and eyes
        ck(cat.vt.face_old.sub < cat.vt.face.sub and cat.vt.iris_old.sub < cat.vt.face.sub and cat.vt.face_old.layer == cat.vt.face.layer,
          tag .. ": the old face draws just under the new one")
        cat:SetFace("normal"); cat.faceFade = nil; cat:VecFaceFade(0)
        ck(cat.vt.iris:IsShown() and cat.vt.iris.col and cat.vt.iris.col[1] == skin.eyes[1], tag .. ": coloured eyes")
        -- (b) a face change: the old face stays faintly under the new one and fades out
        local A0 = T.CAT_FACE_OLD_ALPHA
        ck(A0 and A0 > 0.2 and A0 <= 0.6, "the old face starts faint: " .. tostring(A0))
        cat:SetFace("tap5")
        local fo, io = cat.vt.face_old, cat.vt.iris_old
        ck(faceOf(cat) == ART .. "c_face_tap5", tag .. ": the new face")
        ck(fo:IsShown() and fo.tex == ART .. "c_face_normal" and fo.alpha == A0, tag .. ": the old face still drawn under it")
        ck(not cat.vt.iris:IsShown(), tag .. ": the new face has no eyes of its own here")
        ck(not io:IsShown(), tag .. ": so the old coloured eyes aren't kept either (no bright eyes over closed ones)")
        ck(cat.vplace.face_old and cat.vplace.face_old.w == T.VEC["cat:face_normal"][4], tag .. ": placed like the face it was")
        cat:SetSize(cat.size * 1.5)
        ck(fo.w and math.abs(fo.w - T.VEC["cat:face_normal"][4] * cat.size / 512) < 0.01, tag .. ": follows a size change")
        cat:FaceFadeStep(0.03)
        ck(fo:IsShown() and fo.alpha > 0.1 and fo.alpha < A0 - 0.05, tag .. ": fading: " .. tostring(fo.alpha))
        cat:FaceFadeStep(0.03); cat:FaceFadeStep(0.03)
        ck(not fo:IsShown() and not io:IsShown() and not cat.faceFade, tag .. ": then gone")
        ck(T.CAT_FACE_FADE >= 0.05 and T.CAT_FACE_FADE <= 0.12, "a few frames: " .. T.CAT_FACE_FADE)
        -- a long frame counts as a short one: the fade isn't skipped
        cat:SetFace("normal"); fadeOut(cat)
        cat:SetFace("focus")
        cat:FaceFadeStep(0.5)
        ck(fo:IsShown() and fo.alpha > 0, tag .. ": a long frame doesn't skip the fade")
        -- open eyes to open eyes: the old coloured eyes are kept, as faint as the old face
        ck(cat.vt.iris:IsShown() and io:IsShown() and io.tex == ART .. "c_iris_normal" and io.col and io.col[2] == skin.eyes[2]
          and math.abs(io.alpha - fo.alpha) < 1e-6, tag .. ": open eyes to open eyes: the old coloured eyes too")
        for _ = 1, 5 do cat:FaceFadeStep(0.03) end
        ck(not fo:IsShown() and not io:IsShown(), tag .. ": and they go")
        -- a blink stays instant
        cat:SetFace("normal"); fadeOut(cat)
        cat:SetFace("blink")
        ck(faceOf(cat) == ART .. "c_face_blink" and not fo:IsShown() and not cat.faceFade, tag .. ": blink, instant")
        cat:SetFace("normal")
        ck(faceOf(cat) == ART .. "c_face_normal" and not fo:IsShown() and cat.vt.iris:IsShown(), tag .. ": and back, instant")
        -- the old pixel face fades the same way
        cat:SetFace("happy")
        ck(cat.tex.faceOld:IsShown() and cat.tex.faceOld.tex == T.ART_PATH .. "face_normal", tag .. ": the pixel face too")
        for _ = 1, 5 do cat:FaceFadeStep(0.03) end
        ck(not cat.tex.faceOld:IsShown(), tag .. ": and it fades out")
        -- the same pixel picture (tap1 and tap2 are both the normal face): an older face isn't brought back
        cat:SetFace("tap1")
        ck(cat.tex.faceOld:IsShown() and cat.tex.faceOld.tex == T.ART_PATH .. "face_happy", tag .. ": pixel happy to normal")
        cat:FaceFadeStep(0.03)
        local aWas = cat.tex.faceOld.alpha
        cat:SetFace("tap2")
        ck(not cat.tex.faceOld:IsShown() or cat.tex.faceOld.alpha <= aWas, tag .. ": tap1 to tap2 doesn't bring the happy face back")
        for _ = 1, 5 do cat:FaceFadeStep(0.03) end
        cat:SetFace("normal"); for _ = 1, 5 do cat:FaceFadeStep(0.03) end
      end
      local hud = T.CreateCat(UIParent, 120)
      test(hud, "the cat on screen")
      local prev = T.CreateCat(UIParent, 200, { preview = true })
      test(prev, "a window preview cat")
      -- a static cat (no OnUpdate to fade with): it just changes
      local st = T.CreateCat(UIParent, 64, { preview = true, static = true })
      st:ApplyAppearance(look)
      st:SetFace("tap3")
      ck(faceOf(st) == ART .. "c_face_tap3" and not st.vt.face_old:IsShown() and not st.faceFade, "a static cat changes straight away")
      -- hidden with the cat: the old face is on the cat's own drawing frame, with the face
      hud:SetFace("tap8")
      ck(hud.vt.face_old:IsShown() and hud.vt.face_old.parent == hud.vec and hud.vt.face.parent == hud.vec
        and hud.vt.iris_old.parent == hud.vec, "the old face is drawn on the cat's own frame")
      CreateFrame = realCreate

      -- the whole face cycle on the real cat on screen, frame by frame: no errors, a face always drawn,
      -- and a blink never lasts a single frame (it did when the face came back to normal)
      T.TapFaceTest.reset(); T.PurrTest.reset()
      T.db.ui.mouse = true
      local cat = T.cat
      local runs, cur, len, kinds = {}, nil, 0, {}
      local A0 = T.CAT_FACE_OLD_ALPHA
      -- (its textures were made at load: they remember their alpha from here on)
      for _, n in ipairs({ "face_old", "iris_old" }) do
        local t = cat.vt[n]
        t.alpha = t:IsShown() and 1 or 0
        t.SetAlpha = function(s, a) s.alpha = a end
      end
      local function frame(dt)
        _clock = _clock + dt
        local was = cat.faceKind
        local wasFile = cat.vt.face:IsShown() and cat.vt.face.tex
        local ok, err = pcall(cat.OnUpdate, cat, dt)
        ck(ok, "OnUpdate: " .. tostring(err))
        local k = cat.faceKind
        kinds[k] = true
        ck(cat.vt.face:IsShown(), "a face is always drawn (" .. tostring(k) .. ")")
        local fo, io = cat.vt.face_old, cat.vt.iris_old
        if k ~= was and was and k ~= "blink" and was ~= "blink" then
          -- the frame a face changes on draws the old face too, faintly, however long the frame was
          ck(fo:IsShown() and fo.tex == wasFile and math.abs(fo.alpha - A0) < 1e-6,
            "the change " .. tostring(was) .. " > " .. k .. " (a " .. dt .. " s frame) draws the old face under the new one")
        end
        ck(not fo:IsShown() or fo.alpha <= A0 + 1e-6, "the old face is never drawn strongly")
        ck(not io:IsShown() or cat.vt.iris:IsShown(), "no old coloured eyes over closed ones (" .. k .. ")")
        -- a face drawn on one frame stays on screen until the next frame is drawn, so a blink is on
        -- screen for the frames after its first one plus the frame that ends it (a blink followed by a
        -- long hitch frame is on screen that whole time, not a flash)
        if k == cur then len = len + dt else
          if cur == "blink" then runs[#runs + 1] = len + dt end
          cur, len = k, 0
        end
      end
      for round = 1, 4 do
        for i = 1, 400 do
          if i % 2 == 0 then T:Tap(i % 4 == 0 and "L" or "R") end
          frame(0.03)
        end
        for i = 1, 300 do frame(0.03) end
        for i = 1, 60 do if i % 6 == 0 then T:PurrPet() end; frame(0.03) end
        for i = 1, 300 do frame(0.03) end
      end
      -- slow and hitchy frames: a face change still draws the old face on its own frame
      for _, dt in ipairs({ 0.2, 0.5, 1.0 }) do
        frame(0.03); cat:SetFaceFor("happy", 3); frame(dt)
        ck(cat.faceKind == "happy", "the happy face (" .. dt .. ")")
        for _ = 1, 120 do frame(0.03) end
      end
      local short = 0
      for _, l in ipairs(runs) do if l < 0.05 then short = short + 1 end end
      ck(#runs >= 3 and short == 0, "blinks stay on screen at least 0.05 s: " .. #runs .. " blinks, " .. short .. " shorter (a flicker)")
      local tapSeen = false
      for k in pairs(kinds) do if k:match("^tap") then tapSeen = true end end
      local petSeen = false
      for k in pairs(kinds) do if k:match("^pet") then petSeen = true end end
      ck(tapSeen and petSeen and kinds.normal and kinds.blink and kinds.happy,
        "the cycle went through tapping faces, petting faces, happy, normal and blinks")
      return table.concat(fails, "; ")
    ''')
    assert r == "", "face fade: " + r
    print("face fade section (every face and eye preloaded, the old face faintly under the new one fading out in a few frames, "
          "no old coloured eyes over closed ones, long frames, size changes, blink instant and never one frame, pixel face, "
          "preview and static cats, the face cycle through tapping, petting and happy): all checks passed")

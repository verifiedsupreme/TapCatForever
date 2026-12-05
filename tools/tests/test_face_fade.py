# 1.7.17 the cat's face changes smoothly. Each face is its own file, and one shown for the first time
# could draw nothing for a frame while it loaded: a flash. Every face and eye file is kept loaded from the
# start (1x1 textures you can't see), and a face change keeps the old face (and coloured eyes) drawn just
# under the new one, fading out over about 0.12 s. A blink stays instant, and never shows for a single
# frame when the face comes back to normal. The cat on screen, the window's preview cats, and a static cat.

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
          t.layer, t.sub, t.alpha = layer, sub, 1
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
        -- (b) a face change: the old face stays under the new one and fades out
        cat:SetFace("tap5")
        local fo, io = cat.vt.face_old, cat.vt.iris_old
        ck(faceOf(cat) == ART .. "c_face_tap5", tag .. ": the new face")
        ck(fo:IsShown() and fo.tex == ART .. "c_face_normal" and fo.alpha == 1, tag .. ": the old face still drawn under it")
        ck(io:IsShown() and io.tex == ART .. "c_iris_normal" and io.col and io.col[2] == skin.eyes[2], tag .. ": and its coloured eyes")
        ck(not cat.vt.iris:IsShown(), tag .. ": the new face has no eyes of its own here")
        ck(cat.vplace.face_old and cat.vplace.face_old.w == T.VEC["cat:face_normal"][4], tag .. ": placed like the face it was")
        cat:SetSize(cat.size * 1.5)
        ck(fo.w and math.abs(fo.w - T.VEC["cat:face_normal"][4] * cat.size / 512) < 0.01, tag .. ": follows a size change")
        cat:FaceFadeStep(0.06)
        ck(fo:IsShown() and fo.alpha > 0.3 and fo.alpha < 0.7 and math.abs(io.alpha - fo.alpha) < 1e-6, tag .. ": half way: " .. tostring(fo.alpha))
        cat:FaceFadeStep(0.07)
        ck(not fo:IsShown() and not io:IsShown() and not cat.faceFade, tag .. ": then gone")
        ck(T.CAT_FACE_FADE >= 0.08 and T.CAT_FACE_FADE <= 0.2, "about 0.12 s")
        -- a blink stays instant
        cat:SetFace("normal"); cat:FaceFadeStep(1)
        cat:SetFace("blink")
        ck(faceOf(cat) == ART .. "c_face_blink" and not fo:IsShown() and not cat.faceFade, tag .. ": blink, instant")
        cat:SetFace("normal")
        ck(faceOf(cat) == ART .. "c_face_normal" and not fo:IsShown() and cat.vt.iris:IsShown(), tag .. ": and back, instant")
        -- the old pixel face fades the same way
        cat:SetFace("happy")
        ck(cat.tex.faceOld:IsShown() and cat.tex.faceOld.tex == T.ART_PATH .. "face_normal", tag .. ": the pixel face too")
        cat:FaceFadeStep(1)
        ck(not cat.tex.faceOld:IsShown(), tag .. ": and it fades out")
        cat:SetFace("normal"); cat:FaceFadeStep(1)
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
      -- hidden with the cat: the old face is on the cat's own drawing frame
      hud:SetFace("tap8")
      ck(hud.vt.face_old:IsShown(), "fading")
      CreateFrame = realCreate

      -- the whole face cycle on the real cat on screen, frame by frame: no errors, a face always drawn,
      -- and a blink never lasts a single frame (it did when the face came back to normal)
      T.TapFaceTest.reset(); T.PurrTest.reset()
      T.db.ui.mouse = true
      local cat = T.cat
      local runs, cur, len, kinds = {}, nil, 0, {}
      local function frame(dt)
        _clock = _clock + dt
        local ok, err = pcall(cat.OnUpdate, cat, dt)
        ck(ok, "OnUpdate: " .. tostring(err))
        local k = cat.faceKind
        kinds[k] = true
        ck(cat.vt.face:IsShown(), "a face is always drawn (" .. tostring(k) .. ")")
        if k == cur then len = len + 1 else
          if cur == "blink" then runs[#runs + 1] = len end
          cur, len = k, 1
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
      local short = 0
      for _, l in ipairs(runs) do if l < 2 then short = short + 1 end end
      ck(#runs >= 3 and short == 0, "blinks last more than one frame: " .. #runs .. " blinks, " .. short .. " single-frame")
      local tapSeen = false
      for k in pairs(kinds) do if k:match("^tap") then tapSeen = true end end
      ck(tapSeen and kinds.normal and kinds.blink, "the cycle went through tapping faces, normal and blinks")
      return table.concat(fails, "; ")
    ''')
    assert r == "", "face fade: " + r
    print("face fade section (every face and eye preloaded, the old face under the new one fading out in about 0.12 s, coloured eyes, "
          "size changes, blink instant and never one frame, pixel face, preview and static cats, the face cycle): all checks passed")

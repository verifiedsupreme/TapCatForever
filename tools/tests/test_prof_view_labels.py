# 1.9.2 hotfix: the Skinning view button's "Hunting Grounds" ran out of its 86 px button (the developer:
# "prob change to another word"). It says "Beasts" now (Professions.lua spotsTab; the page's titles and
# tooltips still say Hunting Grounds). This drives the real Professions page for a mining, a leather and a
# cloth cat and for every other profession, in every view, and checks that every view button label shown
# fits its button in the normal font or the small one (UI_Professions.lua fitText switches to the small font
# when the normal one doesn't fit: a button keeps 14 px for its edges). The mock can't measure text, so this
# uses the width model the repo's other text checks use: about 6.3 px a letter in the normal font and 5.0 in
# the small one.
# Run on its own:  python3 <scratch runner> <repo> <seed> prof_view_labels

NORMAL, SMALL, EDGES = 6.3, 5.0, 14


def check(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local out, fails = {}, {}
      -- the buttons' widths as set (the mock's frames don't keep their size)
      local origCreate = CreateFrame
      CreateFrame = function(...)
        local f = origCreate(...)
        f.SetSize = function(self, w, h) self._w, self._h = w, h end
        f.SetWidth = function(self, w) self._w = w end
        return f
      end
      T:ProfState().runEarned = 1e17
      T.db.ui.testMode = true
      T:CreateWindow()
      local win = T.window
      win:Show(); win:SelectTab(win.TAB_PROFESSIONS)
      local btns = win.profViewBtns
      if not btns or #btns ~= 5 then return "no view buttons: " .. tostring(btns and #btns) end
      local views = { "main", "upg", "craft", "guild", "renown" }
      local function look(who)
        for _, view in ipairs(views) do
          win.profView = view; win:Refresh()
          for i, b in ipairs(btns) do
            if b:IsShown() and type(b.text) == "string" and b.text ~= "" then
              out[#out + 1] = { who = who, view = view, i = i, text = b.text, w = b._w or -1 }
            end
          end
        end
      end
      for _, cls in ipairs({ "WARRIOR", "DRUID", "MAGE" }) do
        T.db.class = cls; T.tradeClass = nil
        win.profSel, win.spotScroll = nil, 0
        look(cls)
      end
      for _, p in ipairs({ "herbalism", "firstaid", "fishing", "cooking" }) do
        win.profSel = p
        look(p)
      end
      CreateFrame = origCreate
      _labels = out
      return ""
    ''')
    assert r == "", "view labels: " + r
    labels = lua.eval("_labels")
    seen, fails = {}, []
    for k in sorted(labels.keys()):
        e = labels[k]
        text, w = e["text"], e["w"]
        if w != 86:
            fails.append("%s %s button %d (%s) is %s px, not 86" % (e["who"], e["view"], e["i"], text, w))
        room = w - EDGES
        n = len(text)
        fits = n * NORMAL <= room or n * SMALL <= room
        seen[text] = "normal" if n * NORMAL <= room else "small"
        if not fits:
            fails.append("%s: \"%s\" is about %.0f px in the small font, its %d px button has %d" % (e["who"], text, n * SMALL, w, room))
    assert "Beasts" in seen and "Hunting Grounds" not in seen, "the Skinning view button says Beasts: %s" % sorted(seen)
    for need in ("Veins", "Cloth Spots", "Upgrades", "Guild", "Renown", "Blacksmithing", "Leatherworking", "Tailoring",
                 "Garden", "Gardener", "Bandages", "Fishing", "Kitchen", "Crafting"):
        if need not in seen:
            fails.append("the view button \"%s\" was not seen" % need)
    assert not fails, "view labels: " + "; ".join(fails[:12])
    print("profession view labels section (%d labels in %d buttons, every one fits its 86 px button: %s): all checks passed"
          % (len(seen), len(labels), ", ".join("%s (%s)" % (t, f) for t, f in sorted(seen.items()))))

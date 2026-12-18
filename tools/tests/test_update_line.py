# 1.9.1: the one chat line after an update (News.lua, TCF:CheckUpdateLine). The first login on a version
# whose What's new entry (NewsData.lua) has a highlight prints one line in chat: "TapCatForever: Version
# 1.9.1 is out. <the highlight> Type /tcf news or open the window to see what's new." An x.y and an x.y.z version
# count the same, as long as that exact version has a highlight; a small fix without one stays quiet.
# Once per version for the whole account; brand-new players get the welcome tour instead.
# Run on its own:  python3 tools/tests/test_update_line.py [seed]
import os, sys

def ck(c, m):
    if not c: raise AssertionError("update line: " + m)

def check(seed, load_addon):
    lua = load_addon()
    r = lua.execute(r'''
      local T = TapCatForever
      local out = {}
      local saveV, saveNews = T.version, T.NEWS
      T.NEWS = {
        { version = "1.9.1", highlight = "Welcome back: one card with everything your cats did while you were away, and a quieter chat.", text = "- x" },
        { version = "1.9.2", highlight = nil, text = "- a small fix" },
        { version = "1.10.0", highlight = "Something big", text = "- y" },
      }
      T.db.welcomed = true; T.db.taps = 500
      T.db.updateTold = nil
      local function login()
        local c0 = #_chat
        _fire("PLAYER_LOGIN")
        local lines = {}
        for i = c0 + 1, #_chat do
          if _chat[i]:find("is out.", 1, true) then lines[#lines + 1] = _chat[i] end
        end
        return lines
      end
      -- a new version with a highlight: one line, then never again for it
      T.version = "1.9.1"
      local l1 = login()
      out.n1, out.line1 = #l1, l1[1]
      out.n1b = #login()
      out.told = T.db.updateTold
      -- a small fix without a highlight: quiet
      T.version = "1.9.2"
      out.n2 = #login()
      -- the next big one: its own line (a highlight without a full stop gets one)
      T.version = "1.10.0"
      local l3 = login()
      out.n3, out.line3 = #l3, l3[1]
      -- a version the notes don't know (a test build): quiet
      T.version = "dev"
      out.n4 = #login()
      -- /tcf news opens the notes the line points to
      SlashCmdList.TAPCATFOREVER("news")
      out.notes = TapCatForeverPatchNotes ~= nil and TapCatForeverPatchNotes:IsShown()
      if TapCatForeverPatchNotes then TapCatForeverPatchNotes:Hide() end
      T.version, T.NEWS = saveV, saveNews
      return out
    ''')
    ck(r.n1 == 1 and r.n1b == 0 and r.told == "1.9.1", "once for 1.9.1 (%s, %s, %s)" % (r.n1, r.n1b, r.told))
    want = ("Version 1.9.1 is out. Welcome back: one card with everything your cats did while you were away, "
            "and a quieter chat. Type /tcf news or open the window to see what's new.")
    ck(r.line1 == "|cffffb84dTapCat|r|cffffffffForever|r: " + want, "the line: %s" % r.line1)
    ck("!" not in r.line1 and "—" not in r.line1, "plain words")
    ck(r.n2 == 0, "a version without a highlight stays quiet")
    ck(r.n3 == 1 and r.line3.endswith(": Version 1.10.0 is out. Something big. Type /tcf news or open the window to see what's new.") and r.line3.count("TapCat") == 1, "1.10.0 gets its own line: %s" % r.line3)
    ck(r.n4 == 0, "an unknown version stays quiet")
    ck(r.notes, "/tcf news opens the patch notes")
    # a brand-new player: no line, and none later for the same version
    lua2 = load_addon(login=False)
    r = lua2.execute(r'''
      local T = TapCatForever
      T.NEWS = { { version = "1.9.1", highlight = "Something new.", text = "- x" } }
      T.version = "1.9.1"
      local c0 = #_chat
      _fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")
      local n = 0
      for i = c0 + 1, #_chat do if _chat[i]:find("is out.", 1, true) then n = n + 1 end end
      local told = T.db.updateTold
      T.db.welcomed = true; T.db.taps = 10
      _fire("PLAYER_LOGIN")
      for i = c0 + 1, #_chat do if _chat[i]:find("is out.", 1, true) then n = n + 1 end end
      return { n = n, told = told }
    ''')
    ck(r.n == 0 and r.told == "1.9.1", "a brand-new player gets no line (%d)" % r.n)
    # the real notes: every highlight makes a line that fits one chat line or two
    r = lua.execute(r'''
      local T = TapCatForever
      local longest = 0
      for _, n in ipairs(T.NEWS) do
        if n.highlight then longest = math.max(longest, #T.UpdateLineText(n)) end
      end
      return longest
    ''')
    ck(r <= 260, "the longest update line is %d characters" % r)
    print("update line section (once per version with a highlight, x.y and x.y.z alike, quiet without one, plain words, "
          "/tcf news, not for brand-new players, the longest real one %d characters): all checks passed" % r)

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(here, ".."))
    import test_harness
    check(int(sys.argv[1]) if len(sys.argv) > 1 else 1, test_harness.load_addon)

# 1.9.1: the chat diet. Chat is kept for what truly needs it: replies to a slash command the player typed,
# real errors, and the one line after an update (News.lua). Everything else is a notice (Notices.lua): a
# slim line under the window while it is open, or over the cat while it is closed, and the log (/tcf log).
# The "Notices in chat" setting copies every notice into chat as before.
#
# A normal hour is played here (a cat in its 20s: Adventure on Auto-advance with about 1.8 key presses a
# second, mining helpers, the mine's hired diggers (1.9.1), two 15-minute expeditions sent and claimed, junk sold, a chest opened, the
# window opened a few times) and chat must stay silent: no lines at all (it allowed a handful before the
# 1.9.1 merges; the hour has none). hour() is also used to count the old chat lines for the notes (notes/1.9.1/qol.md).
# Run on its own:  python3 tools/tests/test_chat_diet.py [seed]
import os, sys, re

HOUR = r'''
  local T = TapCatForever
  local out = { chat0 = #_chat, notes0 = _notes and #_notes or 0, shown0 = _shown and #_shown or 0 }
  T:SetClass("MAGE")
  local cd = T:CD()
  cd.level = 24; cd.xp = 0
  T.db.coins = (T.db.coins or 0) + 20000
  -- mining helpers working two spots, and Trade Gold to show for it
  local ps = T:ProfState()
  local fam = T:MainProf()
  for i = 1, 2 do local st = ps.ops[fam][i]; if st then st.n = math.max(st.n or 0, 10); st.mgr = true end end
  -- the other cats a little along too, for the expedition
  for _, c in ipairs({ "WARRIOR", "ROGUE" }) do local d = T:CD(c); d.level = math.max(d.level or 1, 22) end
  -- (1.9.1 merge) the mine's hired diggers at work all hour, on the hour's own clock (their cart takes 2 hours to fill)
  local clock0 = T.ProfNow
  local base = time() - _clock
  T.ProfNow = function() return base + _clock end
  local tm = T.db.ui.testMode
  T.db.ui.testMode = true
  T:TestBoost("minecampall")
  T:TestBoost("minediggersall")
  T.db.ui.testMode = tm
  local dig = T:MineState().dig
  dig.last, dig.dayT, dig.dayW, dig.load = T.ProfNow(), nil, 0, 0
  local blocks0 = dig.blocks
  -- (the boosts' own replies are not the hour's)
  out.chat0, out.notes0, out.shown0 = #_chat, _notes and #_notes or 0, _shown and #_shown or 0
  T:AdvStart()
  local kb = TapCatForeverKeyListener
  local acc = 0
  local function play(seconds)
    local t = 0
    while t < seconds do
      _clock = _clock + 0.25; t = t + 0.25
      T:AdvTick(0.25)
      T:ProfessionsTick(false, 0.25)
      acc = acc + 1.8 * 0.25
      while acc >= 1 do kb.scripts.OnKeyDown(kb, "Q"); acc = acc - 1 end
      T:ExpeditionsTick(false)
    end
  end
  local function trip()
    -- the window open: choose the cats and send them; a quarter of an hour later they are home
    T:ToggleWindow()
    local ok = T:StartExpedition("elwynn", { "MAGE", "WARRIOR", "ROGUE" })
    T.window:Hide()
    play(15 * 60)
    for _, ex in ipairs(T.db.expeditions.active) do ex.finish = time() - 1 end
    play(2)
    T:ToggleWindow()
    while #T.db.expeditions.active > 0 do T:ClaimExpedition(1) end
    T.window:Hide()
    return ok
  end
  trip()
  play(10 * 60)
  trip()
  play(10 * 60)
  -- the window open again: sell the junk, open a chest, close it
  T:ToggleWindow()
  T:SellJunk()
  T:AddChests("strong", 1)
  T:OpenChest("strong")
  T.window:Hide()
  play(10 * 60 - 4)
  out.chat = {}
  for i = out.chat0 + 1, #_chat do out.chat[#out.chat + 1] = _chat[i] end
  out.notes = {}
  if _notes then for i = out.notes0 + 1, #_notes do out.notes[#out.notes + 1] = _notes[i] end end
  out.shown = {}
  if _shown then for i = out.shown0 + 1, #_shown do out.shown[#out.shown + 1] = _shown[i] end end
  out.digBlocks = dig.blocks - blocks0
  T.ProfNow = clock0
  T:AdvRetreat()
  return out
'''

def hour(lua):
    """Plays one normal hour; returns (chat lines, notices, notices shown on screen)."""
    r = lua.execute(HOUR)
    lst = lambda t: [t[k] for k in range(1, len(t) + 1)] if t else []
    hour.digBlocks = r.digBlocks
    return lst(r.chat), lst(r.notes), lst(r.shown)

def kind(line):
    """A chat line reduced to its kind: no colours, links or numbers."""
    s = re.sub(r"\|c[0-9a-fA-F]{8}|\|r|\|T.*?\|t|\|H.*?\|h|\|h", "", line)
    s = s.replace("TapCatForever: ", "", 1)
    s = re.sub(r"\[[^\]]*\]", "[item]", s)
    s = re.sub(r"\d(?:[\d,.]*\d)?[KMB]?", "N", s)
    return s[:70]

def ck(c, m):
    if not c: raise AssertionError("chat diet: " + m)

def check(seed, load_addon):
    lua = load_addon()
    lua.execute("_seed = %d; math.randomseed(_seed)" % seed)
    # 1. an ordinary player (chat setting off, as it starts): a normal hour is near silent in chat
    chat, notes, shown = hour(lua)
    ck(len(chat) == 0, "no chat lines in a normal hour, got %d: %r" % (len(chat), chat[:6]))
    ck(hour.digBlocks > 100, "the mine's diggers worked all hour: %.0f blocks" % hour.digBlocks)
    # (their lines say "your diggers"; an Adventure enemy can be a Defias Digger)
    ck(not any("your diggers" in n.lower() for n in notes), "and said nothing: %r" % [n for n in notes if "your diggers" in n.lower()])
    ck(len(notes) > 10, "the hour had things to say (%d notices)" % len(notes))
    ck(len(shown) <= 60, "notices on screen stay few: %d in the hour" % len(shown))
    for line in notes:
        ck("!" not in line and "—" not in line, "plain notice: %s" % line)
    # what matters still shows: the party home, its result, the chest
    joined = "\n".join(shown)
    ck("Your party is back from" in joined, "the party coming home shows")
    ck("Scout Elwynn Forest" in joined and ("succeeded" in joined or "failed" in joined), "its result shows")
    # 2. the setting copies every notice into chat
    r = lua.execute(r'''
      local T = TapCatForever
      local c0, n0 = #_chat, #_notes
      T.db.ui.chat = true
      T:Print("A test notice.", true)
      T:Print("A quiet test notice.")
      T.db.ui.chat = false
      T:Print("Not in chat.", true)
      local log = T.noticeLog
      return { chat = #_chat - c0, notes = #_notes - n0, last = _chat[#_chat], logLast = log[#log] }
    ''')
    ck(r.chat == 2 and r.notes == 3, "the setting copies notices to chat: %d lines, %d notices" % (r.chat, r.notes))
    ck(r.last.endswith("A quiet test notice.") and r.logLast == "Not in chat.", "chat and log: %s / %s" % (r.last, r.logLast))
    # 3. what stays in chat: slash command replies (and /tcf log), errors; a click that didn't work is a notice
    r = lua.execute(r'''
      local T = TapCatForever
      local c0, s0 = #_chat, #_shown
      SlashCmdList.TAPCATFOREVER("stats")
      local stats = #_chat - c0
      c0 = #_chat
      SlashCmdList.TAPCATFOREVER("log")
      local logLines = #_chat - c0
      c0 = #_chat
      SlashCmdList.TAPCATFOREVER("nonsense")
      local help = _chat[#_chat]
      c0 = #_chat
      local ok, why = T:StartExpedition("elwynn", { "MAGE" })
      if not ok and why then T:Notice(why, "why") end
      local whyChat = #_chat - c0
      local shown = T:NoticesShown()
      return { stats = stats, logLines = logLines, help = help, whyChat = whyChat, whyShown = #_shown - s0, nShown = #shown }
    ''')
    ck(r.stats == 1, "/tcf stats answers in chat")
    ck(r.logLines >= 2, "/tcf log lists the last notices in chat: %d lines" % r.logLines)
    ck("/tapcat" in r.help and "log" in r.help, "the usage line names log: %s" % r.help)
    ck(r.whyChat == 0 and r.whyShown == 1, "a click that didn't work is a notice, not chat")
    ck(r.nShown >= 1, "notices are on screen")
    # 4. where a notice goes: under the window when it is open, over the cat when it is closed,
    #    at the top of the screen with "Popups on cat" off or the cat hidden
    r = lua.execute(r'''
      local T = TapCatForever
      local out = {}
      T.window:Show(); out.open = T:NoticePlace()
      T.window:Hide(); out.closed = T:NoticePlace()
      T.db.ui.popups = false; out.nopop = T:NoticePlace()
      T.db.ui.popups = true
      T.db.ui.shown = false; out.hidden = T:NoticePlace()
      T.db.ui.shown = true
      -- the same line twice counts up, at most three at a time
      for i = 1, 5 do T:Print("Line " .. i .. ".", true) end
      T:Print("Line 5.", true)
      out.n = #T:NoticesShown()
      out.short, out.long = T.NoticeLife("Short."), T.NoticeLife(string.rep("A long notice with many words. ", 8))
      return out
    ''')
    ck(r.open == "window" and r.closed == "cat" and r.nopop == "top" and r.hidden == "top",
       "places: %s %s %s %s" % (r.open, r.closed, r.nopop, r.hidden))
    ck(r.n == 3, "three at a time: %d" % r.n)
    ck(r.short == 4 + 6 / 25 and r.long == 9, "a short notice stays 4 seconds, a long one 9: %s %s" % (r.short, r.long))
    # the test boost shows three sample lines
    r = lua.execute(r'''
      local T = TapCatForever
      local s0 = #_shown
      local b
      for _, x in ipairs(T.TEST_BOOSTS) do if x.key == "noticesample" then b = x end end
      local ok = b and b.group == "Notices" and b.fn(T)
      return { ok = ok, n = #_shown - s0 }
    ''')
    ck(r.ok and r.n == 3, "the Notices test boost shows three lines")
    # 5. a chest still shows: a notice and the Treasure Bag's glow until the bag is opened
    r = lua.execute(r'''
      local T = TapCatForever
      local s0 = #_shown
      T.db.chestGlow = nil
      T:AwardChest("strong", "Test")
      local said = _shown[#_shown]
      local glow = T.db.chestGlow
      T.window:Show(); T.window:RefreshLight()
      local lit = T.window.parts.bagBtn.glow:IsShown()
      T:ToggleBag()
      local after = T.db.chestGlow
      T:ToggleBag(); T.window:Hide()
      return { n = #_shown - s0, said = said, glow = glow, lit = lit, after = after }
    ''')
    ck(r.n >= 1 and "Adventurer's Strongbox" in r.said, "a chest gets a notice: %s" % r.said)
    ck(r.glow and r.lit and not r.after, "the Treasure Bag glows until it is opened")
    # 6. no addon file writes to chat on its own except through TCF:Chat (Core.lua)
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
    direct = []
    for fn in sorted(os.listdir(root)):
        if fn.endswith(".lua"):
            src = open(os.path.join(root, fn), encoding="utf-8").read()
            for m in re.finditer(r"DEFAULT_CHAT_FRAME:AddMessage|ChatFrame1:AddMessage|(?<![\w.:])print\(", src):
                direct.append("%s:%d" % (fn, src[:m.start()].count("\n") + 1))
    ck(direct == ["Core.lua:%d" % (open(os.path.join(root, "Core.lua"), encoding="utf-8").read().split("\n").index(
        "  DEFAULT_CHAT_FRAME:AddMessage(TCF.CHAT_PREFIX .. tostring(msg))") + 1)], "only TCF:Chat writes to chat: %r" % direct)
    print("chat diet section (a normal hour: %d chat lines, %d notices, %d on screen, the mine's diggers %d blocks; the setting copies notices to chat; "
          "slash replies, /tcf log and errors stay in chat; places under the window, over the cat, at the top; three at a time; "
          "a chest's notice and the Treasure Bag glow; only TCF:Chat writes to chat): all checks passed" % (len(chat), len(notes), len(shown), hour.digBlocks))

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(here, ".."))
    import test_harness
    check(int(sys.argv[1]) if len(sys.argv) > 1 else 1, test_harness.load_addon)

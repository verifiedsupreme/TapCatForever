# 1.9.1: the title picker (Titles.lua, UI_Titles.lua). "we need a way to change the cats title right now its just
# static based on its level or something": 1.7.0's click on the title cycled the earned titles and few players knew.
# - TCF:TitleCatalog lists every title by where it comes from (level titles, the Darkmoon Faire, profession sets,
#   crafting guilds, the Hall of Renown, the Monument, the Commission Seal shop, anything else earned), each with
#   how to earn it; every title the code can give (TCF:EarnTitle's callers' data) is in it once, retired ones never.
# - The choice is the account's (db.titleSel, as 1.7.0 stored it): every cat shows it; the level title is the default
#   and a level title any cat has reached can be chosen; an unearned or hidden title can't.
# - It shows everywhere a title shows: the window's level line, the compact strip, the class buttons' tooltips and the
#   party message (its spelling restored on the other side: "the Fortune-Teller" travels as letters and spaces).
# - The window has a small pencil after the title (1.9.2; 1.9.1 had a Change button) and the title itself, both open the
#   picker (tools/tests/test_title_ui.py checks the pencil's size and place); earned titles have a
#   round button, locked ones are grey with how to earn them; it fits the compact window; texts are plain.
import os

HEAD = r'''
  local T = TapCatForever
  local db = T.db
  local F = T.FAIRE
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function clean(s, what)
    s = tostring(s or "")
    ck(not s:find("!", 1, true), what .. ": no exclamation marks: " .. s)
    ck(not s:find("\226\128\148", 1, true), what .. ": no em dashes: " .. s)
    ck(not s:lower():find("test mode", 1, true), what .. ": never mentions test mode: " .. s)
  end
  local realBreak = BreakUpLargeNumbers
  BreakUpLargeNumbers = nil   -- (the game's own puts in commas; the mock's doesn't)
  local function find(t)
    for _, gr in ipairs(T:TitleCatalog()) do for _, e in ipairs(gr.titles) do if e.title == t then return e, gr end end end
  end
'''
TAIL = r'''
  BreakUpLargeNumbers = realBreak
  return table.concat(fails, "\n")'''


def check(seed, load_addon):
    fails = []

    def run(lua, code):
        r = lua.execute(HEAD + code + TAIL)
        if r:
            fails.extend(r.split("\n"))

    lua = load_addon()
    lua.execute("math.randomseed(%d)" % (seed % 2147483647))
    lua.execute("TapCatForever:SetClass('MAGE'); TapCatForever.db.ui.chat = true")

    # ---------------------------------------------------------------- the catalog: every title once, grouped
    run(lua, r'''
      local cat = T:TitleCatalog()
      local keys, seen, n = {}, {}, 0
      for _, gr in ipairs(cat) do
        keys[#keys + 1] = gr.key
        ck(#gr.titles > 0 and type(gr.name) == "string", "group " .. gr.key .. " has a name and titles")
        for _, e in ipairs(gr.titles) do
          ck(not seen[e.title], "listed once: " .. e.title)
          seen[e.title] = true; n = n + 1
          ck(type(e.how) == "string" and #e.how > 5 and e.how:sub(-1) == ".", "how to earn " .. e.title .. ": " .. tostring(e.how))
          clean(e.how, "how to earn"); clean(e.title, "title")
          ck(not T.RETIRED_TITLES[e.title], "no retired title: " .. e.title)
        end
      end
      ck(table.concat(keys, ",") == "level,faire,sets,guilds,fishing,solitaire,chess,family,renown,monument,commissions", "the groups in order (chess after solitaire, then the Cat family): " .. table.concat(keys, ","))
      -- every title the game can give is there
      local want = {}
      for _, e in ipairs(T.TITLES) do want[#want + 1] = e[2] end
      for _, d in ipairs(F.DECKS) do want[#want + 1] = d.title; want[#want + 1] = F.GILDED_PREFIX .. d.title end
      want[#want + 1] = F.ALL_DECKS_TITLE; want[#want + 1] = F.CARNIVAL_TITLE
      for _, t in ipairs(T.REF_TITLES) do want[#want + 1] = t.title end   -- (the Cat family, Referrals.lua)
      -- (Faire levels) the Eternal deck titles and the Collector Level titles; (fishing) Riggle's contest title
      for _, d in ipairs(F.DECKS) do want[#want + 1] = F.ETERNAL_PREFIX .. d.title end
      for _, t in ipairs(F.COLLECTOR_TITLES) do want[#want + 1] = t.title end
      want[#want + 1] = F.ETERNAL_TITLE
      for _, r in ipairs(T.FISH_CONTEST.rewards) do if r.title then want[#want + 1] = r.title end end
      for _, def in ipairs(T.COSMETIC_SETS) do if def.title then want[#want + 1] = def.title end end
      for _, g in pairs(T.GUILDS) do want[#want + 1] = g.master end
      for _, m in ipairs(T.HALL_MILESTONES) do if m.title then want[#want + 1] = m.title end end
      for _, m in ipairs(T.MONUMENT_TITLES) do want[#want + 1] = m.title end
      for _, e in ipairs(T.COMMISSION_SHOP) do if e.kind == "title" then want[#want + 1] = e.title end end
      for _, t in ipairs(want) do ck(seen[t], "in the picker: " .. tostring(t)) end
      ck(n >= 35, "about 40 titles: " .. n)
      -- how each group reads
      local e = find("Purrlord"); ck(e and e.how == "Reach level 50 with any cat." and e.level == 50, "a level title: " .. tostring(e and e.how))
      e = find("the Fortune-Teller"); ck(e and e.how == "Turn in all four decks.", "the Fortune-Teller: " .. tostring(e and e.how))
      e = find("Grand Master Tailor"); ck(e and e.how:find("Grand Master with The Silken Thread", 1, true), "a guild title: " .. tostring(e and e.how))
      e = find("Tradesman"); ck(e and e.how:find("1,000 Renown", 1, true), "a Hall title: " .. tostring(e and e.how))
      e = find("Magnate"); ck(e and e.how:find("tier 30", 1, true), "a Monument title: " .. tostring(e and e.how))
      e = find("Grand Artisan"); ck(e and e.how:find("10 Commission Seals", 1, true), "the Seal shop's title: " .. tostring(e and e.how))
      e = find("Sayge's Favourite"); ck(e and e.how == "Reach Collector Level 40, your four decks' levels added up.", "a Collector title: " .. tostring(e and e.how))
      e = find("Eternal Stormcaller"); ck(e and e.how == "Raise your Elementals deck to Level 100.", "an Eternal title: " .. tostring(e and e.how))
      e = find("the Angler"); ck(e and e.how == "Win Riggle's Fishing Contest 15 times.", "the Angler: " .. tostring(e and e.how))
      e = find("of the Darkmoon"); local _, gr = find("of the Darkmoon")
      ck(e and gr.key == "faire", "of the Darkmoon is the Faire's (the Carnival set gives the same title)")
      -- an earned title from nowhere in the list (an older version's) shows under Other titles; a retired one never
      db.titles = { ["Sir Purrsalot"] = true, ["the Beekeeper"] = true }
      e, gr = find("Sir Purrsalot")
      ck(e and gr.key == "other" and e.earned, "an unknown earned title: Other titles")
      ck(not find("the Beekeeper"), "a retired title is never listed")
      -- an earned Collector title is the Faire's, not Other titles; an Eternal title takes its Gilded one's place
      db.titles = { ["Sayge's Favourite"] = true, ["Gilded Stormcaller"] = true }
      e, gr = find("Sayge's Favourite")
      ck(e and gr.key == "faire" and e.earned, "an earned Collector title is under the Darkmoon Faire")
      e = find("Gilded Stormcaller"); ck(e and e.earned, "a Gilded title is listed and earned")
      db.titles["Eternal Stormcaller"] = true
      ck(not find("Gilded Stormcaller") and find("Eternal Stormcaller").earned, "once Eternal, the Gilded title is not listed")
      e = find("Gilded Keeper of Beasts"); ck(e and not e.earned, "the other Gilded titles still are")
      db.titles = {}
    ''')

    # ---------------------------------------------------------------- earned, chosen, shown
    run(lua, r'''
      db.titles, db.titleSel = {}, nil
      for k, cd in pairs(db.classData) do cd.level = 1 end
      T:CD("MAGE").level = 23
      ck(T:GetTitle() == "Whisker Knight", "the level title by default: " .. T:GetTitle())
      ck(T:TitleEarned("Whisker Knight") and T:TitleEarned("Kitten") and not T:TitleEarned("Claw Champion"), "level titles: earned once any cat reaches the level")
      T:CD("WARRIOR").level = 31
      ck(T:TitleEarned("Claw Champion"), "another cat's level counts")
      ck(not T:TitleEarned("Keeper of Beasts") and not T:SetTitle("Keeper of Beasts"), "an unearned title can't be chosen")
      ck(db.titleSel == nil, "and nothing changed")
      local ok, why = T:SetTitle("Keeper of Beasts")
      ck(not ok and why == "That title isn't earned yet.", "why: " .. tostring(why))
      T:EarnTitle("Keeper of Beasts", true)
      ck(T:SetTitle("Keeper of Beasts") and db.titleSel == "Keeper of Beasts", "an earned title is chosen")
      ck(T:GetTitle() == "Keeper of Beasts", "and shown")
      -- every cat shows it (the choice is the account's)
      for _, cl in ipairs(T.CLASSES) do ck(T:ShownTitle(cl.key) == "Keeper of Beasts", cl.key .. " shows it") end
      T:SetClass("WARRIOR")
      ck(T:GetTitle() == "Keeper of Beasts", "on another cat too")
      T:SetClass("MAGE")
      -- a level title can be chosen: Claw Champion on the level 23 Mage, because the Warrior reached 30
      ck(T:SetTitle("Claw Champion") and T:GetTitle() == "Claw Champion", "a level title another cat reached")
      -- back to the level title: each cat its own
      ck(T:SetTitle(nil) and db.titleSel == nil and T:GetTitle() == "Whisker Knight" and T:ShownTitle("WARRIOR") == "Claw Champion", "the level title again: each cat's own")
      ck(T:SetTitle("") and db.titleSel == nil, "an empty choice is the level title")
      -- GetTitle(level) is still the level title of that level
      T:SetTitle("Keeper of Beasts")
      ck(T:GetTitle(50) == "Purrlord", "GetTitle(level) reads the level")
      -- 1.7.0's saved choice keeps working; a hidden one isn't shown
      db.titles["Master Chef"] = true
      db.titleSel = "Master Chef"
      local have, total = T:CosmeticSetProgress("feast")
      if have < total then ck(T:GetTitle() == "Whisker Knight" and not T:SetTitle("Master Chef"), "Master Chef without the whole Feast set is hidden") end
      db.titleSel = "the Beekeeper"; db.titles["the Beekeeper"] = true
      ck(T:GetTitle() == "Whisker Knight", "a retired title is never shown")
      db.titleSel = "Keeper of Beasts"
      ck(T:GetTitle() == "Keeper of Beasts", "a 1.7.0 choice of an earned title still shows")
      -- CycleTitle (1.7.0) still works for older callers
      ck(T.CycleTitle ~= nil, "CycleTitle is kept")
      -- the new-title line points at the picker
      local said
      local realPrint = T.Print
      T.Print = function(_, m) said = m end
      T:EarnTitle("Stormcaller")
      T.Print = realPrint
      ck(said and said:find("clicking your cat's title", 1, true), "a new title says where to choose it: " .. tostring(said))
      clean(said, "new title line")
    ''')

    # ---------------------------------------------------------------- everywhere it shows
    run(lua, r'''
      db.titles = { ["the Fortune-Teller"] = true }
      T:SetTitle("the Fortune-Teller")
      T:ToggleWindow()
      local win = T.window
      win:Refresh()
      local lvl
      for _, f in ipairs(_frames) do
        if f.kind == "FontString" and type(f.text) == "string" and f.text:find("^Level %d+  ") and f.text:find("the Fortune-Teller", 1, true) then lvl = f end
      end
      ck(lvl, "the window's level line shows the chosen title")
      -- the compact strip
      win:SetCompact(true)
      win:RefreshCompact()
      local strip = win.compactStrip
      ck(strip and tostring(strip.lvl.text):find("the Fortune-Teller", 1, true), "the compact strip: " .. tostring(strip and strip.lvl.text))
      win:SetCompact(false)
      -- the party message: sent as letters, read back with its own spelling
      local payload = T:PartyPayload()
      ck(payload:find(",k=the_Fortune_Teller", 1, true), "sent in the party message: " .. payload)
      ck(T.TitleFromWire("the Fortune Teller") == "the Fortune-Teller", "read back as the Fortune-Teller")
      ck(T.TitleFromWire("Some Other Title") == "Some Other Title", "an unknown one as it came")
      ck(T.TitleFromWire("Sayges Favourite") == "Sayge's Favourite" and T.TitleFromWire("the Faires Own") == "the Faire's Own"
        and T.TitleFromWire("Silass Honoured Guest") == "Silas's Honoured Guest", "the Collector titles read back with their apostrophes")
      _group = { party1 = { "Alice", nil } }
      _fire("GROUP_ROSTER_UPDATE")
      _fire("CHAT_MSG_ADDON", "TapCatFvr", "U1;WARRIOR;23;;;;t=5,u=1,d=0,l=0,v=1_9_1,k=the_Fortune_Teller", "PARTY", "Alice-Forever")
      local row = TapCatForeverPartyCats
      if row and row.cells[1] then
        row.cells[1].scripts.OnClick(row.cells[1], "LeftButton")
        local f = TapCatForeverPartyProfile
        ck(f and tostring(f.titleLine.text):find("the Fortune-Teller", 1, true), "a party cat's profile: " .. tostring(f and f.titleLine.text))
      else
        ck(false, "the party row")
      end
      _group = nil; _fire("GROUP_ROSTER_UPDATE")
      T:ToggleWindow()
      T:SetTitle(nil)
    ''')

    # ---------------------------------------------------------------- the picker
    run(lua, r'''
      db.titles = { ["Keeper of Beasts"] = true, ["Tradesman"] = true }
      db.titleSel = nil
      T:ToggleWindow()
      local win = T.window
      ck(win.titleChange and win.titleChange.text == nil and win.titleChange.icon and win.titleChange.icon.tex:find("ui_edit$"), "a pencil by the title, no Change button")
      ck(win.titleButton and win.titleButton.scripts.OnClick, "the title itself opens it too")
      local lines = {}
      local addLine = GameTooltip.AddLine
      GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
      win.titleChange.scripts.OnEnter(win.titleChange)
      GameTooltip.AddLine = addLine
      ck(table.concat(lines, " "):find("choose the title", 1, true), "its tooltip: " .. table.concat(lines, " "))
      win.titleChange.scripts.OnClick(win.titleChange)
      local p = win.titlePicker
      ck(p and p:IsShown(), "the pencil opens the picker")
      if p then
        clean(p.sub.text, "picker text")
        ck(p.sub.text:find("Whisker Knight", 1, true) or p.sub.text:find("Kitten", 1, true), "it says what your cats show: " .. p.sub.text)
        -- the first line is the level title, chosen
        local function rowsShown()
          local out = {}
          for _, f in ipairs(_frames) do if f.entry and f.shown and f.radio then out[#out + 1] = f end end
          return out
        end
        local first
        for _, r in ipairs(rowsShown()) do if r.entry.pick == "" then first = r end end
        ck(first and first.entry.chosen and first.hl.shown, "the level title is the default choice")
        -- scroll to an earned title and click it
        local target, locked
        for s = 0, 60 do
          p.scroll = s; p:Refresh()
          for _, r in ipairs(rowsShown()) do
            if r.entry.title == "Keeper of Beasts" then target = r end
            if r.entry.title == "Stormcaller" then locked = r end
            if r.entry.pick and r.entry.pick ~= "" then clean(r.how.text, "row how"); clean(r.name.text, "row name") end
          end
          if target and locked then break end
        end
        ck(target and target.entry.earned and target.how.text:find("Professor Paleo", 1, true), "an earned title shows how it was earned")
        ck(locked and not locked.entry.earned and locked.name.text:find("|cff777777", 1, true) and locked.radio.alpha ~= 1, "a locked one is grey")
        if locked then locked.scripts.OnClick(locked) end
        ck(db.titleSel == nil, "clicking a locked title changes nothing")
        if target then
          lines = {}
          GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
          locked.scripts.OnEnter(locked)
          GameTooltip.AddLine = addLine
          ck(table.concat(lines, " "):find("Not earned yet", 1, true), "a locked title's tooltip: " .. table.concat(lines, " "))
          target.scripts.OnClick(target)
        end
        ck(db.titleSel == "Keeper of Beasts" and T:GetTitle() == "Keeper of Beasts", "clicking an earned title chooses it")
        ck(p.sub.text:find("Keeper of Beasts", 1, true), "the picker says so: " .. p.sub.text)
        -- the level title again from the top line
        p.scroll = 0; p:Refresh()
        for _, r in ipairs(rowsShown()) do if r.entry.pick == "" then r.scripts.OnClick(r) end end
        ck(db.titleSel == nil, "the level title line puts it back")
        -- the wheel scrolls
        p.scroll = 0
        p.list.scripts.OnMouseWheel(p.list, -1)
        ck(p.scroll == 3, "the wheel scrolls: " .. p.scroll)
        p.list.scripts.OnMouseWheel(p.list, 10)
        ck(p.scroll == 0, "and stops at the top")
        -- every group's heading says how many of its titles are earned
        local heads = 0
        for s = 0, 60, 4 do
          p.scroll = s; p:Refresh()
          for _, r in ipairs(rowsShown()) do if r.entry.head then heads = heads + 1; clean(r.head.text, "heading") end end
        end
        ck(heads >= 7, "group headings: " .. heads)
        -- it fits the window: the compact window too
        win:SetCompact(true)
        p:Open()
        ck(p:IsShown(), "it opens in the compact layout")
        -- it opens with the chosen title in view, a long way down the list too
        db.titleSel = "Keeper of Beasts"
        p:Open()
        local inView = false
        for _, r in ipairs(rowsShown()) do if r.entry.title == "Keeper of Beasts" and r.entry.chosen then inView = true end end
        ck(p.scroll > 0 and inView, "it opens at the chosen title: scroll " .. p.scroll)
        db.titleSel = nil
        p:Open()
        ck(p.scroll == 0, "and at the top for the level title")
        win:SetCompact(false)
        p:Hide()
      end
      -- the class buttons' tooltips name the shown title
      T:SetTitle("Tradesman")
      ck(T:ShownTitle("WARRIOR") == "Tradesman", "the Warrior's button names it")
      T:OpenTitlePicker()
      ck(win.titlePicker:IsShown(), "TCF:OpenTitlePicker opens it")
      win.titlePicker:Hide()
      T:ToggleWindow()
      T:SetTitle(nil)
    ''')

    # ---------------------------------------------------------------- boosts
    run(lua, r'''
      db.ui.testMode = true
      db.titles = {}
      ck(T:TestBoost("titlesall"), "Every title boost")
      ck(db.titles["Magnate"] and db.titles["the Fortune-Teller"] and db.titles["Grand Master Tailor"] and not db.titles["Purrlord"], "every title but the level ones")
      T:SetTitle("Magnate")
      ck(T:TestBoost("titlelevel") and db.titleSel == nil, "Level title again boost")
      db.ui.testMode = false
    ''')

    if fails:
        raise AssertionError("title picker:\n  " + "\n  ".join(fails))
    print("title picker section (every title grouped with how to earn it; the account's choice, the level title by default, "
          "level titles any cat reached; shown in the window, the compact strip, the class buttons and the party message with its "
          "spelling; the pencil opens the picker, radio for earned, grey for locked, scroll, opens at the chosen title, compact; boosts): all checks passed")

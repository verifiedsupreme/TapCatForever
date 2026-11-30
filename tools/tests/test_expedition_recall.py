# 1.7.11 Calling cats back from expeditions. Solo: the row's button says Call back while the party is
# away and Claim once it's home; calling back asks first, brings the cats home now with half the XP for
# the time away (no TapCoins, chests or expedition counts), frees the cats and the slot, and works on
# the right trip even after the rows move. Party: the same for your side of a party expedition; the
# next queued one takes the slot. A trip that is already home is claimed, not called back.
def check(seed, load_addon):
    lua = load_addon()
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      -- a popup we can see and answer
      local shown
      StaticPopupDialogs = {}
      function StaticPopup_Show(which, a, b, data) shown = { which = which, text = a, data = data }; return {} end
      local function accept() local d = StaticPopupDialogs[shown.which]; d.OnAccept(nil, shown.data); shown = nil end
      local _t = 1900000000
      time = function() return _t end
      GetServerTime = function() return _t end
      local st = T.db.expeditions or { active = {} }
      T.db.expeditions = st; st.active = {}; st.group = nil
      for _, c in ipairs({ "MAGE", "ROGUE", "PRIEST", "HUNTER", "DRUID", "SHAMAN" }) do T:CD(c).level = 30 end
      assert(T:StartExpedition("naxx", { "MAGE", "ROGUE", "PRIEST" }))
      assert(T:StartExpedition("dm", { "HUNTER", "DRUID", "SHAMAN" }))
      if not T.window then T:CreateWindow() end
      local win = T.window
      win:Show()
      -- find the Expeditions page rows: the Call back buttons
      _t = _t + 2 * 3600
      local coins0 = T.db.coins
      local xp0 = T:CD("MAGE").xp
      local lv0 = T:CD("MAGE").level
      local sent = T.db.stats.expeditions or 0
      -- Call back the long trip, found by the expedition itself
      local naxx = st.active[1]
      local xp = T.RecallXP(2 * 3600)
      ck(xp == 300, "2 hours away: 300 XP each (" .. xp .. ")")
      ck(T:RecallExpedition(naxx) == true, "called back")
      ck(#st.active == 1 and st.active[1].key == "dm", "the other trip is still there")
      ck(not T:IsOnExpedition("MAGE") and not T:IsOnExpedition("PRIEST"), "the cats are home")
      ck(T:CD("MAGE").level > lv0 or T:CD("MAGE").xp > xp0, "they got XP")
      ck(T.db.coins == coins0, "no TapCoins")
      ck((T.db.stats.expeditions or 0) == sent, "it doesn't count as a finished expedition")
      ck(T.db.stats.expeditionsRecalled == 1, "counted as called back")
      -- a trip that's already home is claimed, not called back
      local ok, why = T:RecallExpedition(1)
      ck(ok == false and why and why:find("Claim", 1, true), "already home: claim it (" .. tostring(why) .. ")")
      ck(#st.active == 1, "still there to claim")
      ck(T:ClaimExpedition(1) ~= nil and #st.active == 0, "claimed")
      ck(T:RecallExpedition(1) == false, "nothing to call back")
      -- straight away: no XP, still fine
      assert(T:StartExpedition("elwynn", { "MAGE", "ROGUE", "PRIEST" }))
      ck(T.RecallXP(0) == 0 and T:RecallExpedition(1) == true and #st.active == 0, "called back at once")
      -- the page: Call back while away, Claim when home; it asks first
      assert(T:StartExpedition("bwl", { "MAGE", "ROGUE", "PRIEST" }))
      _t = _t + 600
      T.UI.ConfirmRecall("Siege Blackwing Lair", T.RecallXP(600), false, function() T:RecallExpedition(st.active[1]) end)
      ck(shown and shown.which == "TAPCATFOREVER_RECALL", "it asks first")
      ck(shown and shown.text:find("Siege Blackwing Lair", 1, true) and shown.text:find("25 XP each", 1, true)
        and not shown.text:find("!", 1, true) and not shown.text:find("\226\128\148", 1, true), "the question: " .. tostring(shown and shown.text))
      ck(#st.active == 1, "nothing happens until you answer")
      accept()
      ck(#st.active == 0, "Call back answered: home")
      -- cats at the highest level: the question doesn't promise XP
      for _, c in ipairs({ "MAGE", "ROGUE", "PRIEST" }) do T:CD(c).level = T.MAX_LEVEL or 60 end
      ck(not T:AnyCanLevel({ "MAGE", "ROGUE", "PRIEST" }), "all at the top")
      assert(T:StartExpedition("bwl", { "MAGE", "ROGUE", "PRIEST" }))
      _t = _t + 600
      if not T.window then T:CreateWindow() end
      T.window:Show(); T.window:SelectTab(4); T.window:Refresh()
      local row = T.window.expRows and T.window.expRows[1]
      if row then row.claim:GetScript("OnClick")(row.claim) end
      ck(shown and not shown.text:find("XP", 1, true), "max level: no XP in the question (" .. tostring(shown and shown.text) .. ")")
      if shown then accept() end
      ck(#st.active == 0, "max level: home")
      for _, c in ipairs({ "MAGE", "ROGUE", "PRIEST" }) do T:CD(c).level = 30 end
      -- the row's button on the Expeditions page
      -- the button on the first row (or the party slot) when it says txt
      local function click(b) b:GetScript("OnClick")(b) end
      local function findBtn(page, txt)
        local list = page == "party" and { win.expPartySlot } or win.expRows or {}
        for _, r in ipairs(list) do
          if r.claim:IsShown() and r.claim:GetText() == txt then return r.claim end
        end
      end
      assert(T:StartExpedition("strat", { "MAGE", "ROGUE", "PRIEST" }))
      win:SelectTab(4); win:Refresh()
      local sw = win.expSwitch
      ck(sw ~= nil, "Expeditions page built")
      if sw then
        click(sw.solo)
        win:Refresh()
        local b = findBtn("solo", "Call back")
        ck(b ~= nil, "a Call back button while they're away")
        if b then
          click(b)
          ck(shown ~= nil and #st.active == 1, "clicking it asks first")
          if shown then accept() end
          ck(#st.active == 0, "then they come home")
        end
        assert(T:StartExpedition("elwynn", { "MAGE", "ROGUE", "PRIEST" }))
        _t = _t + 3600
        win:Refresh()
        ck(findBtn("solo", "Claim") ~= nil and not findBtn("solo", "Call back"), "home: the button says Claim")
        T:ClaimExpedition(1)
      end
      -- party expeditions: your side only
      local function party(id, mine, start)
        return { id = id, place = "dm", len = 3, diff = 1, start = start, finish = start + 3600, seed = 5, power = 900, need = 1000, chance = 500,
          players = { { name = "Me", power = 450, cats = mine }, { name = "Friend", power = 450, cats = { "WARRIOR" } } }, mine = mine }
      end
      st.group = party("aaaaaa", { "MAGE", "ROGUE" }, _t)
      st.groupQueue = { party("bbbbbb", { "HUNTER" }, _t) }
      _t = _t + 1200
      ck(T:IsOnExpedition("MAGE"), "on the party expedition")
      ck(T:GroupExpRecall() == true, "party: called back")
      ck(not T:IsOnExpedition("MAGE") and not T:IsOnExpedition("ROGUE"), "party: the cats are home")
      ck(st.group and st.group.id == "bbbbbb" and st.groupQueue == nil, "party: the next queued one takes the slot")
      ck(T.db.stats.groupExpeditionsRecalled == 1 and not T.db.stats.groupExpeditions, "party: counted as called back, not finished")
      if sw then
        click(sw.party); win:Refresh()
        ck(findBtn("party", "Call back") ~= nil, "party: Call back button")
        local b = findBtn("party", "Call back")
        if b then click(b); ck(shown and shown.text:find("rest of the party keeps going", 1, true), "party: asks, and says the others keep going") end
        if shown then accept() end
        ck(st.group == nil, "party: answered, home")
      end
      st.group = party("cccccc", { "MAGE" }, _t - 7200)
      local ok2, why2 = T:GroupExpRecall()
      ck(ok2 == false and why2 and why2:find("Claim", 1, true) and st.group ~= nil, "party: already home: claim it")
      T:GroupExpClaim()
      ck(T:GroupExpRecall() == false, "party: nothing to call back")
      return table.concat(fails, "; ")
    ''')
    if r:
        raise AssertionError("expedition recall: " + r)
    print("calling back expeditions section (solo and party, Call back while away and Claim when home, asks first, half the XP for the time away and nothing else, "
          "the right trip after rows move, the next queued party trip takes the slot): all checks passed")

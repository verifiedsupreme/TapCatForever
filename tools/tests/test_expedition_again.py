# 1.9.1: Send again (Expeditions.lua, UI_Expeditions.lua). A solo trip that is home can be claimed and sent
# again in one click (Again); a claimed trip waits on a free row as "Send again" (the same three cats, the
# same place, the same crate when it can be packed); Repeat on a trip under way claims it and sends it again
# by itself when the party is home, while you play and at login (quietly: the welcome back card says it).
# It needs the cats free, a free slot and the expedition still open. Party expeditions have none of this:
# they wait for other players' answers.
# Run on its own:  python3 tools/tests/test_expedition_again.py [seed]
import os, sys

def ck(c, m):
    if not c: raise AssertionError("expedition again: " + m)

def check(seed, load_addon):
    lua = load_addon()
    lua.execute("_seed = %d; math.randomseed(_seed)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local out = { fails = {} }
      local function ckl(c, m) if not c then out.fails[#out.fails + 1] = m end end
      T.db.welcomed = true
      if T.welcome then T.welcome:Hide() end
      T:SetClass("MAGE")
      for _, c in ipairs({ "WARRIOR", "ROGUE", "MAGE", "PRIEST", "HUNTER", "DRUID" }) do local d = T:CD(c); d.level = math.max(d.level or 1, 20) end
      T.db.expeditions = { active = {} }
      local st = T.db.expeditions
      local A = { "WARRIOR", "ROGUE", "MAGE" }
      local function home(ex) ex.start = time() - 1000; ex.finish = time() - 1 end
      -- 1. Again: claim and send the same cats at once
      ckl(T:StartExpedition("elwynn", A), "sent")
      home(st.active[1])
      local coins0 = T.db.coins
      local ok, why = T:ClaimAndSendAgain(1)
      ckl(ok and #st.active == 1 and st.active[1].key == "elwynn" and st.active[1].finish > time() and T.db.coins > coins0,
        "Again claims and sends: " .. tostring(why))
      local m = st.active[1].members
      ckl(m[1] == "WARRIOR" and m[2] == "ROGUE" and m[3] == "MAGE", "the same three cats")
      ckl(#T:ExpeditionAgainList() == 0, "a trip under way again doesn't wait on a free row")
      -- 2. Claim alone: the trip waits as Send again; refused while a cat is away or the slots are full
      home(st.active[1])
      T:ClaimExpedition(1)
      local list = T:ExpeditionAgainList()
      ckl(#list == 1 and list[1].key == "elwynn", "the claimed trip waits to go again")
      ckl(T:StartExpedition("westfall", { "WARRIOR", "PRIEST", "HUNTER" }), "the Warrior goes elsewhere")
      local _, busy = T:SendExpeditionAgain(list[1])
      ckl(busy == "Your Warrior cat is away on another expedition.", "a cat away: " .. tostring(busy))
      T:RecallExpedition(st.active[1])
      ckl(T:StartExpedition("westfall", { "PRIEST", "HUNTER", "DRUID" }), "slot 1")
      ckl(T:StartExpedition("elwynn", { "WARRIOR", "MAGE", "ROGUE" }), "slot 2")
      local _, full = T:SendExpeditionAgain({ key = "dm", members = { "PRIEST", "HUNTER", "DRUID" } })
      ckl(full == "Both expedition slots are in use.", "slots full: " .. tostring(full))
      while #st.active > 0 do T:RecallExpedition(st.active[1]) end
      -- an expedition that is no longer open
      T.EXPEDITION_BY_KEY.elwynn.hidden = true
      local _, closed = T:SendExpeditionAgain(T:ExpeditionAgainList()[1])
      T.EXPEDITION_BY_KEY.elwynn.hidden = nil
      ckl(closed == "Scout Elwynn Forest isn't open right now.", "closed: " .. tostring(closed))
      ok = T:SendExpeditionAgain(T:ExpeditionAgainList()[1])
      ckl(ok and #st.active == 1, "Send again sends it")
      -- 3. Repeat while you play: claimed and sent again when home, with a notice for each
      T:SetExpeditionRepeat(st.active[1], true)
      home(st.active[1])
      local s0 = #_shown
      T:ExpeditionsTick(false)
      ckl(#st.active == 1 and st.active[1].rep and st.active[1].finish > time(), "Repeat sent it again and stays on")
      local said = table.concat(_shown, "\n", s0 + 1)
      ckl(said:find("Scout Elwynn Forest succeeded", 1, true) or said:find("Scout Elwynn Forest failed", 1, true), "its result shows")
      ckl(said:find("Sent again: ", 1, true), "and that it went again: " .. said)
      -- Repeat can't go again (one of its cats is on another trip by then): it says so
      home(st.active[1])
      local ex = st.active[1]
      ex.members = { "PRIEST", "ROGUE", "MAGE" }   -- (so the Warrior is free to go elsewhere first)
      ckl(T:StartExpedition("westfall", { "WARRIOR", "HUNTER", "DRUID" }), "the Warrior goes elsewhere")
      ex.members = { "WARRIOR", "ROGUE", "MAGE" }  -- the repeat trip wants the Warrior back
      s0 = #_shown
      T:ExpeditionsTick(false)
      said = table.concat(_shown, "\n", s0 + 1)
      ckl(said:find("couldn't go again", 1, true), "said when it can't go again: " .. said)
      while #st.active > 0 do T:RecallExpedition(st.active[1]) end
      -- 4. Repeat at login: the claim and the new trip are quiet; the card says what happened
      ckl(T:StartExpedition("elwynn", A), "sent for the login check")
      st.active[1].rep = true
      home(st.active[1])
      T.db.awaySeen = time() - 2 * 3600
      s0 = #_shown
      _fire("PLAYER_LOGIN")
      ckl(#_shown == s0, "nothing on screen at login: " .. tostring(_shown[#_shown]))
      ckl(#st.active == 1 and st.active[1].rep and st.active[1].finish > time(), "sent again at login")
      local row = T.db.away and T.db.away.rows.expeditions
      ckl(row and row.lines[1] and row.lines[1]:find("came home", 1, true) and row.lines[1]:find("set out again", 1, true),
        "on the card: " .. tostring(row and row.lines[1]))
      -- 5. the page: a row under way has Repeat and its chance; a row home has Again and Claim; a free row Send again
      T:ToggleWindow()
      local win = T.window
      win.expView = "solo"
      win:SelectTab(4); win:Refresh()
      local rows = win.expRows
      local r1, r2 = rows[1], rows[2]
      local under = r1.index and st.active[r1.index] and r1 or r2
      ckl(under.rep:IsShown() and under.repText:GetText() == "Repeat" and under.rep:GetChecked() and not under.again:IsShown()
        and under.chance:IsShown() and under.claim:GetText() == "Call back", "a trip under way: Repeat (on) and Call back")
      under.rep.checked = false; under.rep.scripts.OnClick(under.rep)
      ckl(not st.active[1].rep, "unticking Repeat turns it off")
      home(st.active[1]); win:Refresh()
      ckl(under.again:IsShown() and under.claim:GetText() == "Claim" and not under.rep:IsShown() and not under.chance:IsShown(),
        "home: Again and Claim")
      under.again.scripts.OnClick(under.again)
      ckl(#st.active == 1 and st.active[1].finish > time(), "the Again button claims and sends")
      home(st.active[1]); win:Refresh()
      under.claim.scripts.OnClick(under.claim); win:Refresh()
      local free = rows[1]
      ckl(free.empty:IsShown() and free.sendAgain:IsShown() and free.empty:GetText():find("Scout Elwynn Forest", 1, true)
        and free.againIcons[1]:IsShown(), "a free row offers the trip again: " .. tostring(free.empty:GetText()))
      ckl(not rows[2].sendAgain:IsShown() and rows[2].empty:GetText() == "Free expedition slot", "one offer per trip")
      free.sendAgain.scripts.OnClick(free.sendAgain); win:Refresh()
      ckl(#st.active == 1 and not rows[2].sendAgain:IsShown(), "the Send again button sends it")
      -- every word plain
      for _, f in ipairs(_frames) do
        local t = f.GetText and f:GetText()
        if type(t) == "string" and (t:find("Send again", 1, true) or t:find("Repeat", 1, true) or t:find("Again", 1, true)) then
          ckl(not t:find("!", 1, true), "plain: " .. t)
        end
      end
      -- 6. the test boost brings every trip home; party expeditions have no Repeat
      local b
      for _, x in ipairs(T.TEST_BOOSTS) do if x.key == "expdone" then b = x end end
      ckl(b and b.group == "Expeditions", "the expdone boost")
      b.fn(T)
      ckl(time() >= st.active[1].finish, "the boost brings it home")
      ckl(T.SetGroupExpRepeat == nil, "no Repeat for party expeditions")
      out.n = #out.fails
      return out
    ''')
    fails = [r.fails[k] for k in range(1, len(r.fails) + 1)]
    ck(not fails, "; ".join(fails))
    print("expedition again section (Again claims and sends the same cats; a claimed trip waits as Send again; refused for a cat away, "
          "full slots or a closed expedition; Repeat while playing and at login, quiet at login with a line on the card; the page's "
          "Repeat, Again, Claim and Send again; the boost; solo only): all checks passed")

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(here, ".."))
    import test_harness
    check(int(sys.argv[1]) if len(sys.argv) > 1 else 1, test_harness.load_addon)

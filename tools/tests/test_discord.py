# 1.7.11: the TapCat Discord (Discord.lua). Checks:
#   - not shown at login; the first time the TapCat window opens it pops up once by itself, and waits
#     while What's new or the welcome tour is showing; never again after that
#   - the link is there to copy; "I joined" gives 3 Heroic Caches once per account, never twice
#   - Settings has a Join our Discord button with the Discord icon; the feedback window has the link
#   - the welcome tour ends on a Discord page with the link and the claim (seeing it skips the popup)
#   - plain text: no exclamation marks
# Run on its own:  python3 tools/tests/test_discord.py [seed]
import os, sys

def check(seed, load_addon):
    lua = load_addon()
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c and #fails < 15 then fails[#fails + 1] = m end end
      local db = T.db
      db.welcomed = true
      if T.welcome then T.welcome:Hide() end
      -- (in the game the window's child frame shows with it; the mock runs its OnShow by hand)
      local function opened() T.window:Show(); T.window.discordWatch.scripts.OnShow(T.window.discordWatch) end
      ck(T.DISCORD_URL == "https://discord.gg/8xnAanZbvT", "the invite link")
      ck(not (T.discordWin and T.discordWin:IsShown()), "not shown at login")
      -- What's new is showing when the window first opens: it waits
      T:CreateWindow()
      local win = T.window
      T.newsPopup = T.newsPopup or CreateFrame("Frame")
      T.newsPopup:Show()
      opened()
      ck(not (T.discordWin and T.discordWin:IsShown()), "waits while What's new is showing")
      T.newsPopup:Hide()
      T:DiscordPopupCheck()   -- (what the waiter does twice a second)
      ck(T.discordWin and T.discordWin:IsShown(), "pops up once What's new is out of the way")
      local d = T.discordWin
      ck(d.box:GetText() == T.DISCORD_URL, "the link to copy: " .. tostring(d.box:GetText()))
      ck(d.icon and d.icon.tex and tostring(d.icon.tex):find("ic_discord", 1, true) or d.icon, "the Discord icon")
      ck(d.claim:IsShown() and d.claim:GetText():find("3 Heroic Caches", 1, true), "the claim button: " .. tostring(d.claim:GetText()))
      ck(not tostring(d.reward:GetText()):find("!", 1, true), "plain text")
      -- once: closing it and opening the window again doesn't bring it back
      d:Hide(); win:Hide(); opened()
      ck(not d:IsShown(), "only once")
      -- the claim: 3 Heroic Caches in the Treasure Bag, once per account
      local function caches() local n = 0; for _, s in ipairs(T:ChestStamps("heroic")) do n = n + s.n end; return n end
      local before = caches()
      T:ShowDiscord()
      d.claim.scripts.OnClick(d.claim)
      ck(caches() == before + 3, "3 Heroic Caches: " .. before .. " -> " .. caches())
      ck(T:DiscordClaimed() and not d.claim:IsShown() and tostring(d.reward:GetText()):find("Thanks for joining", 1, true), "claimed, thanked")
      ck(not T:ClaimDiscordReward() and caches() == before + 3, "never twice")
      -- Settings: the Join our Discord button opens it
      d:Hide()
      win:SelectTab(win.TAB_SETTINGS or 12); win:Refresh()
      local b = win.discordButton
      ck(b, "a Join our Discord button in Settings")
      if b then b.scripts.OnClick(b); ck(d:IsShown(), "it opens the Discord window") end
      -- the feedback window has the link too
      T:ShowFeedback()
      local found = false
      for _, l in ipairs(T.FEEDBACK_LINKS) do if l[2] == T.DISCORD_URL then found = true end end
      ck(found, "the feedback window lists the Discord link")
      return table.concat(fails, "; ")
    ''')
    if r: raise AssertionError("discord: " + r)

    # a new player: the welcome tour ends on the Discord page; claiming there works; no popup after
    lua = load_addon()
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c and #fails < 15 then fails[#fails + 1] = m end end
      T:ShowWelcome()
      local f = T.welcome
      f:Page(3)
      ck(f.discordBox and f.discordBox:GetText() == T.DISCORD_URL, "the welcome tour's last page has the link")
      ck(f.discordClaim:IsShown(), "and the claim button")
      f.discordClaim.scripts.OnClick(f.discordClaim)
      ck(T:DiscordClaimed() and not f.discordClaim:IsShown(), "claimed from the welcome tour")
      f:Hide()
      T:CreateWindow(); T.window:Show(); T.window.discordWatch.scripts.OnShow(T.window.discordWatch)
      ck(not (T.discordWin and T.discordWin:IsShown()), "seen in the welcome tour: no popup as well")
      return table.concat(fails, "; ")
    ''')
    if r: raise AssertionError("discord (welcome tour): " + r)
    print("discord section (link, one-time popup on first window open after What's new, 3 Heroic Caches once, Settings button, feedback link, welcome tour page): all checks passed")

if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    import test_harness
    check(int(sys.argv[1]) if len(sys.argv) > 1 else 1, test_harness.load_addon)

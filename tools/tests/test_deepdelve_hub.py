# Deepdelve's Hub tabs and dive tools on screen (1.8.0), milestone M4, smoke tests in the frame mock:
# - the Hub's tab row is Dive, Upgrades, Drills, Cabinet, Maps, Deep Strata, Records
# - Upgrades: one card an upgrade (18 with the Mine Lift, all under the tab row in the full window);
#   locked cards show their gate; Buy spends Glimmer and makes the card glow; Buy best buys the cheapest
#   upgrade again and again and leaves the lift alone; the lift card buys the next stop once the record
#   reaches it; every card fits the page in the full window and the compact column
# - Records: one card a biome, dark until this cat reaches it, then its first day; the record, stats and
#   today boxes fill in; everything fits in full and compact
# - the Dive Kit bar on the Dive tab packs and unpacks tools, right-click sets the bandage to auto, and
#   "Sell spare ore" shows only for a cat that isn't a miner
# - in a dive: the kit buttons show the dive's tools (charges, lamps, bandages, lunch) in the side panel
#   and the compact HUD; the lamp and charges arm, the next click on the mine places them; the fuse,
#   lamp and Ore Sense pools are made once; the Dive Report lists Trade Gold, TapCoins and the Bag
# - player-facing text in the new files is plain (no "!" or em dashes)
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")


def check(seed, load_addon):
    _hub(seed, load_addon)
    print("deepdelve hub section (tab order, Upgrades cards, gates, Buy and Buy best, the lift card, Records cards and "
          "boxes, fit in full and compact, the Dive Kit bar, kit buttons in a dive, lamp and charge placing, report "
          "rewards lines): all checks passed")


PRELUDE = r'''
  local T = TapCatForever
  local DD, N = T.DD, T.DD.N
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function near(a, b, eps) return math.abs((a or 0) - (b or 0)) <= (eps or 1e-6) end
  T.Print = function() end
'''


def _run(lua, body, what):
    r = lua.execute(PRELUDE + body + "\n  return table.concat(fails, '; ')")
    if r:
        raise AssertionError("deepdelve hub %s: %s" % (what, r))


def _hub(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  -- geometry: every frame made from here on records its size, scale and points, so the fit and
  -- compact checks measure the frames that were built (the mock itself keeps none of it)
  local geo = {}
  local function record(f, parent)
    local g = { parent = parent, pts = {}, s = 1 }
    geo[f] = g
    f.SetSize = function(self, w, h) g.w, g.h = w, h end
    f.SetWidth = function(self, w) g.w = w end
    f.SetHeight = function(self, h) g.h = h end
    f.SetScale = function(self, sc) g.s = sc end
    f.GetScale = function(self) return g.s end
    f.ClearAllPoints = function(self) g.pts = {}; g.all = nil end
    f.SetAllPoints = function(self, rel) g.pts = {}; g.all = rel or g.parent end
    f.SetPoint = function(self, pt, rel, rp, x, y)
      if rel == nil or type(rel) == "number" then rel, rp, x, y = g.parent, pt, rel, rp
      elseif type(rp) == "number" then rp, x, y = pt, rp, x end
      g.all = nil
      g.pts[pt] = { rel = rel, rp = rp or pt, x = x or 0, y = y or 0 }
    end
  end
  local POS = { TOPLEFT = { 0, 0 }, TOP = { 0.5, 0 }, TOPRIGHT = { 1, 0 }, LEFT = { 0, 0.5 }, CENTER = { 0.5, 0.5 },
                RIGHT = { 1, 0.5 }, BOTTOMLEFT = { 0, 1 }, BOTTOM = { 0.5, 1 }, BOTTOMRIGHT = { 1, 1 } }
  local root, rootRect
  local function scaleOf(f)   -- relative to the view (the takeover); the screen adds the window's k
    if f == root then return 1 end
    local g = geo[f]
    if not g then return nil end
    local ps = scaleOf(g.parent)
    return ps and ps * (g.s or 1)
  end
  local rectOf
  local function at(f, pt)
    local r = rectOf(f)
    if not r then return nil end
    local q = POS[pt]
    return r[1] + (r[3] - r[1]) * q[1], r[2] + (r[4] - r[2]) * q[2]
  end
  -- { left, top, right, bottom } in view units, y down
  rectOf = function(f)
    if f == root then return rootRect end
    local g = geo[f]
    if not g then return nil end
    local sc = scaleOf(f)
    if not sc then return nil end
    if g.all then return rectOf(g.all) end
    local tl, br = g.pts.TOPLEFT, g.pts.BOTTOMRIGHT
    if tl and br then
      local x1, y1 = at(tl.rel, tl.rp)
      local x2, y2 = at(br.rel, br.rp)
      if not (x1 and x2) then return nil end
      return { x1 + tl.x * sc, y1 - tl.y * sc, x2 + br.x * sc, y2 - br.y * sc }
    end
    local pt, a = next(g.pts)
    local w, h = (g.w or 0) * sc, (g.h or 0) * sc
    if not pt then   -- no points: a scroll child, at its scroll frame's top left
      local pr = rectOf(g.parent)
      return pr and { pr[1], pr[2], pr[1] + w, pr[2] + h }
    end
    local ax, ay = at(a.rel, a.rp)
    if not ax then return nil end
    ax, ay = ax + a.x * sc, ay - a.y * sc
    local q = POS[pt]
    local l, t = ax - w * q[1], ay - h * q[2]
    return { l, t, l + w, t + h }
  end
  local function inside(a, b, eps)
    eps = eps or 0.5
    return a and b and a[1] >= b[1] - eps and a[2] >= b[2] - eps and a[3] <= b[3] + eps and a[4] <= b[4] + eps
  end
  local function under(f, anc)
    local g = geo[f]
    while g do
      if g.parent == anc then return true end
      g = geo[g.parent]
    end
    return false
  end
  local function rs(r) return r and string.format("%.0f,%.0f,%.0f,%.0f", r[1], r[2], r[3], r[4]) or "nil" end
  -- every frame on a page, measured, lies inside the page (the cat's own drawing aside)
  local function pageFits(page, skip, what, minN)
    local pr = rectOf(page)
    local n, bad, lost = 0, {}, 0
    for f in pairs(geo) do
      if under(f, page) and not (skip and (f == skip or under(f, skip))) then
        local r = rectOf(f)
        if r then
          n = n + 1
          if not inside(r, pr) then bad[#bad + 1] = rs(r) end
        else lost = lost + 1 end
      end
    end
    ck(pr and n >= (minN or 15) and lost == 0 and #bad == 0, what .. ": " .. n .. " frames measured (" .. lost .. " not) in " .. rs(pr) .. ", outside: " .. table.concat(bad, " "))
    return n
  end
  local made = {}
  local realCF = CreateFrame
  CreateFrame = function(kind, name, parent, ...)
    local f = realCF(kind, name, parent, ...)
    record(f, parent)
    local ct = f.CreateTexture
    f.CreateTexture = function(self, ...) made[self] = (made[self] or 0) + 1; return ct(self, ...) end
    return f
  end
  T.db.class = "WARRIOR"
  T:CreateWindow()
  local win = T.window
  win:Show()
  win:SelectTab(win.TAB_PROFESSIONS)
  local ppage = win.parts.pages[win.TAB_PROFESSIONS]
  ppage.deepdelveBtn.scripts.OnClick(ppage.deepdelveBtn)
  local U = T.UI.DD
  local v = U.v
  ck(v and v.mode == "hub", "the Hub opens")
  root = v
  rootRect = { 0, 0, 888, 494 }
  local function frame(e) _clock = _clock + e; v.scripts.OnUpdate(v, e) end

  -- the tab row: Dive, Upgrades, Cabinet (M5), Maps (M6), Records, left to right
  local order = {}
  for _, t in ipairs(U.HUB_TABS) do order[#order + 1] = t.key end
  ck(table.concat(order, ",") == "dive,upgrades,drills,cabinet,maps,strata,records", "tab order: " .. table.concat(order, ","))
  local x1, x2, x3 = rectOf(v.hubTabBtns.dive)[1], rectOf(v.hubTabBtns.upgrades)[1], rectOf(v.hubTabBtns.records)[1]
  ck(x1 < x2 and x2 < x3, "tab buttons left to right")
  for _, b in pairs(v.hubTabBtns) do ck(inside(rectOf(b), rectOf(v.top)), "a tab in the top strip: " .. rs(rectOf(b))) end

  ---------------------------------------------------------------- Upgrades
  ck(U.SelectHubTab("upgrades"), "select Upgrades")
  local up = v.hubPages.upgrades
  ck(up:IsShown() and not v.hubPages.dive:IsShown(), "the Upgrades page shows")
  ck(up.cardBy.pick and up.cardBy.gauge and up.cardBy.powder and up.cardBy.lift, "the cards")
  ck(up.cardBy.ward and up.cardBy.drill and up.cardBy.track, "(M7) the Fire Ward, the drills and the track")
  ck(#up.cards == 18, "17 upgrades and the lift: " .. #up.cards)
  pageFits(up, nil, "full Upgrades", 18)
  -- every card line fits its one line (no wrap) at an estimated 5.6 px a character of the small font
  do
    -- (the text's width as the layout sets it: the card less its icon column and margin)
    local CW, lineW = 5.6, U.UP_CARD_W - 54
    local lines = {}
    for _, u in ipairs(U.UpgradeList()) do
      for L = 0, u.max + 1 do
        lines[#lines + 1] = "Now: " .. U.UpgradeEffect(u.key, L)
        lines[#lines + 1] = "Next: " .. U.UpgradeEffect(u.key, L)
      end
      lines[#lines + 1] = U.GateText(u)
    end
    for b = DD.LIFT_FIRST, DD.LIFT_LAST + 1 do
      for _, open in ipairs({ true, false }) do
        local a, c = U.LiftLines(b <= DD.LIFT_LAST and b or nil, open)
        lines[#lines + 1] = a; lines[#lines + 1] = c
      end
    end
    for _, t in ipairs(lines) do
      ck(lineW and #t * CW <= lineW, string.format("a card line fits (%s px): %s", tostring(lineW), t))
    end
    ck(math.floor((v.hubColW - U.UP_GAP) / 2) - 54 >= lineW, "the compact cards' lines are no narrower")
  end
  local st = T:DeepdelveState()
  st.glim, st.runRec = 0, 0
  U.RefreshUpgrades()
  ck(up.cardBy.cart.next.text:find("Fargodeep Copper Seams", 1, true), "a locked card shows its gate: " .. tostring(up.cardBy.cart.next.text))
  ck(up.cardBy.pick.lvl.text == "Lv 0/60" and up.cardBy.pick.cost.text == "40", "level and cost")
  ck(up.glim.text == "0", "Glimmer at the top right")
  -- the total grows to the left: Buy best and the hover move with it, never under it
  local b0, h0 = rectOf(up.best), rectOf(up.glHover)
  st.glim = 123456789012
  U.RefreshUpgrades()
  local b1, h1, pr = rectOf(up.best), rectOf(up.glHover), rectOf(up)
  local tw = #up.glim.text * U.GLIM_CHAR_W
  ck(b0 and b1 and h1 and b1[3] <= pr[3] - 6 - tw - 4 - 22 and b1[3] < b0[3] and h1[1] >= b1[3] and h1[1] < h0[1] and b1[1] > pr[1] + 100,
    "a 15-character total clears Buy best: " .. rs(b0) .. " " .. rs(b1) .. " " .. rs(h1))
  st.glim = 0
  U.RefreshUpgrades()
  st.glim = 100
  up.cardBy.pick.buy.scripts.OnClick(up.cardBy.pick.buy)
  ck(st.up.pick == 1 and st.glim == 60 and up.cardBy.pick.glowT, "Buy spends and glows")
  ck(up.cardBy.pick.lvl.text == "Lv 1/60", "the card refreshes")
  for _ = 1, 20 do frame(0.05) end
  ck(up.cardBy.pick.glowT == nil and not up.cardBy.pick.glow:IsShown(), "the glow fades")
  st.glim = 3000
  local n = U.BuyBest()
  local left = false
  for _, u in ipairs(U.UpgradeList()) do
    local c = T:DeepdelveUpgradeCost(u.key)
    if c and c <= st.glim and T:DeepdelveUpgradeOpen(u.key) then left = true end
  end
  ck(n >= 5 and not left and next(st.lifts) == nil, "Buy best spends down to nothing affordable, lift untouched: " .. n)
  ck(st.up.cart == 0 and st.up.sense == 0, "Buy best keeps to open upgrades")
  -- the lift card buys the next stop once the record reaches it
  st.glim = 2000
  up.cardBy.lift.buy.scripts.OnClick(up.cardBy.lift.buy)
  ck(next(st.lifts) == nil and st.glim == 2000, "no lift before the record")
  st.runRec = 20
  U.RefreshUpgrades()
  up.cardBy.lift.buy.scripts.OnClick(up.cardBy.lift.buy)
  ck(st.lifts[2] and st.glim == 2000 - 1250, "the Copper Seams stop bought")
  ck(up.cardBy.lift.eff.text:find("Flooded Deadmines", 1, true) and up.cardBy.lift.lvl.text == "1/8", "the next stop: " .. tostring(up.cardBy.lift.eff.text) .. " " .. tostring(up.cardBy.lift.lvl.text))
  ck(up.cardBy.cart.next.text:find("Next", 1, true), "the Copper record opens the Mine Cart")
  -- tooltips run
  local tips = {}
  local tt = { AddLine = function(_, t) tips[#tips + 1] = t end }
  for _, c in ipairs(up.cards) do U.UpgradeTip(tt, c.key) end
  ck(#tips >= 45, "every card has a tooltip")

  ---------------------------------------------------------------- Records
  T:DeepdelveBank({ kind = "headup", ko = false, koFactor = 1, deep = 60, biome = 3, glim = 10, ore = {}, oreBlocks = 0,
                    gems = {}, blocks = 5, runSecs = 120, rate = 0, kobolds = 2, finds = {}, fish = {}, used = {} })
  ck(U.SelectHubTab("records"), "select Records")
  local rp = v.hubPages.records
  ck(rp:IsShown() and #rp.cards == #DD.BIOMES and #rp.boxes == 3, "a card a biome and 3 boxes")
  ck(rp.cards[3].got and not rp.cards[4].got, "reached biomes light up")
  ck(rp.cards[3].first.text:find("First reached", 1, true) and rp.cards[4].first.text == "Not reached yet", "first reach lines")
  ck(rp.boxes[1].rows[1].r.text == "60 yd", "the record: " .. tostring(rp.boxes[1].rows[1].r.text))
  local stats = {}
  for _, row in ipairs(rp.boxes[2].rows) do stats[row.l.text or ""] = row.r.text end
  ck(stats["Kobolds bonked"] == "2" and stats["Blocks dug"] == "5" and stats["Dives"] == "1", "stats")
  local today = {}
  for _, row in ipairs(rp.boxes[3].rows) do today[row.l.text or ""] = row.r.text end
  ck(today["Ore into the Bag"] == "0 of " .. N.ORE_DAY and today["Rare finds left"] == "2" and today["First dive bonus"] == "taken", "today: " ..
    tostring(today["Ore into the Bag"]) .. " " .. tostring(today["First dive bonus"]))
  pageFits(rp, nil, "full Records", 13)
  tips = {}
  for b = 1, #DD.BIOMES do U.BiomeCardTip(tt, b) end
  for _, k in ipairs(U.REC_BOXES) do U.RecordBoxTip(tt, k) end
  ck(#tips >= 40, "card and box tooltips")

  ---------------------------------------------------------------- the Dive Kit bar
  ck(U.SelectHubTab("dive"), "back to Dive")
  local dp = v.hubPages.dive
  local bar = dp.kitBar
  ck(bar and #bar.tools == #DD.KIT_TOOLS and #bar.passives == #DD.KIT_PASSIVES, "the kit bar")
  ck(not bar.sell:IsShown(), "a Mining cat never sells its ore")
  local realUnlocked = T.ProfUnlocked
  T.ProfUnlocked = function() return true end
  local s = T:ProfState()
  s.mats.ghostshroom, s.mats.b_wool, s.mats.d_stew = 5, 6, 2
  st.kit = {}
  local by = {}
  for _, b in ipairs(bar.tools) do by[b.key] = b end
  by.lamp.scripts.OnClick(by.lamp, "LeftButton")
  by.bandage.scripts.OnClick(by.bandage, "LeftButton")
  ck(table.concat(T:DeepdelvePacked(), ",") == "lamp,bandage", "packed from the bar: " .. table.concat(T:DeepdelvePacked(), ","))
  ck(by.lamp.n.text == "3" and by.bandage.auto.text == "A", "counts and auto on the slots")
  by.bandage.scripts.OnClick(by.bandage, "RightButton")
  ck(st.kitAuto.bandage == false and by.bandage.auto.text == "", "right-click turns auto off")
  by.bandage.scripts.OnClick(by.bandage, "RightButton")
  by.lunch.scripts.OnClick(by.lunch, "LeftButton")
  ck(table.concat(T:DeepdelvePacked(), ",") == "lamp,bandage,lunch", "a Mining cat's third slot")
  T.db.class = "MAGE"
  U.RefreshKitBar(v, dp)
  ck(bar.sell:IsShown(), "Sell spare ore for a Tailoring cat")
  bar.sell.scripts.OnClick(bar.sell)
  ck(not T:DeepdelveSellsOre() and not bar.sell.tick:IsShown(), "the toggle")
  T.db.class = "WARRIOR"
  U.RefreshKitBar(v, dp)
  pageFits(dp, dp.cat.frame, "the Dive tab with the kit bar")

  ---------------------------------------------------------------- in a dive
  st.up.powder, st.up.sense, st.up.gauge = 2, 1, 1
  st.firsts = { [1] = 1 }
  T.GatherIncome = function() return 5 end
  local fxBefore = made[v.gridFx] or 0
  U.HubDive()
  local d = v.d
  ck(d and v.mode == "dive", "a dive")
  for _ = 1, 30 do frame(0.05) end
  local keys = {}
  for _, b in ipairs(v.panel.kit) do if b.key then keys[#keys + 1] = b.key end end
  ck(table.concat(keys, ",") == "bomb,lamp,bandage,lunch,hook", "the side panel's kit buttons: " .. table.concat(keys, ","))
  ck(v.panel.kit[1]:IsShown() and v.panel.kit[5]:IsShown() and v.panel.kit[1].n.text == "2" and v.panel.kit[5].n.text == "3", "shown with counts")
  ck(U.UseTool("hook") and d.tool == "hook" and v.panel.kit[5].on and U.HintLine(d):find("water", 1, true), "the Fishing Hook arms")
  U.UseTool("hook")
  ck(d.tool == nil and not v.panel.kit[5].on, "and puts away")
  -- the depth gauge: reached bands in colour, the rest dimmed; a new band fades in
  ck(v.panel.bands and #v.panel.bands == #DD.BIOMES, "a veil a band")
  ck(not v.panel.bands[1]:IsShown() and v.panel.bands[2]:IsShown() and v.panel.bands[10]:IsShown(), "only Elwynn in colour")
  local deep0 = d.deep
  d.deep = DD.BIOMES[2].top
  for _ = 1, 3 do frame(0.05) end
  ck(v.panel.bands[2].fadeT and v.panel.bands[2]:IsShown(), "the Copper Seams band fades in")
  for _ = 1, 20 do frame(0.05) end
  ck(not v.panel.bands[2]:IsShown() and v.panel.bands[3]:IsShown(), "and stays in colour")
  d.deep = deep0
  -- the Depth Gauge: a red "!" on a loose block under the cursor
  do
    local lr, lc = d.cat.r + 1, d.cat.c
    local was = d:Cell(lr, lc)
    d:SetCell(lr, lc, DD.B.loose_stone)
    v.hoverCell = { r = lr, c = lc }
    U.RenderKitWorld(d, 0.01, v.baseRow or 0)
    ck(v.looseWarn:IsShown(), "the gauge marks loose rock under the cursor")
    d:SetCell(lr, lc, was)
    U.RenderKitWorld(d, 0.01, v.baseRow or 0)
    ck(not v.looseWarn:IsShown(), "and only loose rock")
    v.hoverCell = nil
  end
  ck(#v.lampTex == 6 and #v.fuseTex == 6 and #v.blipTex == 16, "the kit's pools")
  local r, c = d.cat.r, d.cat.c
  d:SetCell(r + 1, c, 0); d:SetCell(r + 1, c + 1, 0)
  ck(U.UseTool("lamp") and d.tool == "lamp" and v.panel.kit[2].on, "the lamp arms")
  d:Click(c + 1, r + 1, false)
  ck(#d.lamps == 1 and d.tool == nil and s.mats.ghostshroom == 4, "a click places it")
  for _ = 1, 3 do frame(0.05) end
  ck(v.lampTex[1].g:IsShown() and v.lampTex[1].m:IsShown() and not v.lampTex[2].g:IsShown(), "the lamp glows")
  ck(U.UseTool("bomb") and d.tool == "bomb", "a charge arms")
  d:Click(c, r + 2, false)
  ck(#d.fuses == 1 and d.bombs == 1, "a click lights the fuse")
  frame(0.05)
  ck(v.fuseTex[1]:IsShown(), "the fuse shows")
  for _ = 1, 40 do frame(0.05) end
  ck(#d.fuses == 0 and not v.fuseTex[1]:IsShown(), "the blast")
  for _ = 1, 100 do frame(0.05) end
  ck(d.blipAt ~= nil, "Ore Sense pulses")
  ck((made[v.gridFx] or 0) == fxBefore, "nothing new made for the kit in a dive")
  d.paws = 1
  ck(U.UseTool("bandage") and d.paws == 2, "a bandage from the panel")
  -- the report lists what came home
  d:HeadUp()
  for _ = 1, 60 do frame(0.05) end
  local rep = T.ddReport
  ck(v.report:IsShown() and rep, "the report")
  local lines = U.HomeLines(rep)
  ck(#lines >= 1 and v.report.home[1].text == lines[1] and lines[1]:find("Trade Gold", 1, true), "the rewards lines: " .. tostring(lines[1]))
  -- the Bag line: ore and the Fishing Hook's fish, each with its icon, named while the line has room
  local function bagLine(rep2)
    for _, l in ipairs(U.HomeLines(rep2)) do if l:find("Into your Bag", 1, true) then return l end end
  end
  local bl = bagLine({ gold = 100, bag = { { mat = "copper", n = 12 }, { mat = "tin", n = 3 } }, fish = { rockscale = 1 } })
  ck(bl and bl:find("Rockscale Cod", 1, true) and bl:find("Copper", 1, true) and select(2, bl:gsub("|T", "")) == 3,
    "ore and fish with icons: " .. tostring(bl))
  local many = {}
  for _, k in ipairs({ "copper", "tin", "iron", "mithril", "thorium", "silver", "gold", "truesilver" }) do
    if T.MAT_BY_KEY[k] then many[#many + 1] = { mat = k, n = 20 } end
  end
  bl = bagLine({ bag = many, fish = { rockscale = 1, trout = 2 } })
  ck(bl and U.TextLen(bl) <= U.REPORT_CHARS, "a long Bag line fits: " .. tostring(bl))
  U.ToHub()
  T.ProfUnlocked = realUnlocked

  ---------------------------------------------------------------- compact
  win:SetCompact(true)
  rootRect = { 0, 0, 888, U.COMPACT_VIEW_H }
  ck(v.hubCompact, "the compact Hub")
  ck(U.SelectHubTab("upgrades"), "compact Upgrades")
  pageFits(up, nil, "compact Upgrades", 15)
  local a1, a2, a3 = rectOf(up.cards[1]), rectOf(up.cards[2]), rectOf(up.cards[3])
  ck(near(a1[2], a2[2]) and a3[2] > a1[2], "2 cards a row: " .. rs(a1) .. " " .. rs(a2) .. " " .. rs(a3))
  ck(v.hubRange > 0, "the cards scroll")
  ck(U.SelectHubTab("records"), "compact Records")
  pageFits(rp, nil, "compact Records", 13)
  local b1, b2 = rectOf(rp.boxes[1]), rectOf(rp.boxes[2])
  ck(b2[2] >= b1[4], "the boxes stack: " .. rs(b1) .. " " .. rs(b2))
  ck(v.hubRange > 0, "the records scroll")
  win:SetCompact(false)
  ck(not v.hubCompact and U.SelectHubTab("dive"), "back to full")
''', "hub")

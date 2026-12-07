# 1.8.0 Rush Hour at the Lion's Pride, the Cooking mini-game, and Kitchen Stars, its incremental layer
# (KitchenData.lua, Kitchen.lua, KitchenArt.lua, UI_Kitchen.lua, UI_KitchenHub.lua) and its hooks (the
# Professions page card under Cooking's Kitchen, the Compendium's source lines).
# Data: 10 ranks, 15 upgrades plus Signature Dishes, 12 regulars, the Toque perks, decor, cosmetics, art.
# The shift: a bot that plays like a decent player earns a medal at every stage, a lazy one does not,
# the same seed gives the same orders, fires, the grill, two-dish tickets, decoys, VIPs.
# Rules: who plays (Cooking) and the one free practice shift; Fresh shifts pay seconds of the cat's own
# steady income through ONE EarnGold, 10% for practice, at most 1,500 seconds a day per cat; medal points
# (15 a day), Cooking skill (Fresh and 5 practice shifts a day), Chef's Specials (3 a day, never an
# economy dish), TapCoins and reputation once a day, rare finds in Dragonbreath Hour (per cat and per
# account), the garden (3 a day), the Trade Quest counter.
# The layer: upgrades and their rank gates, Signature Dishes and the Wall, the regulars' gifts, the Night
# Crew (one clock, capped by your best shifts, the Cellar, tips inside the daily cap), Hang Up the Apron
# (Toques, perks, what is kept), milestones and cosmetics once per account, merge, repair, test boosts.
# UI: the card under the Kitchen (Fresh shifts, the crew's Stars, the glow), the takeover and its tabs, a played shift with the mouse, the result card, no
# new textures in a second shift, buying, the apron card, the locked card and the free shift, closing
# mid-shift, the practice offer on Cooking's locked card. Plain text: no exclamation marks or em dashes, and the notes.
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")


def check(seed, load_addon):
    _data(seed, load_addon)
    _shift(seed, load_addon)
    _rules(seed, load_addon)
    _balance(seed, load_addon)
    _layer(seed, load_addon)
    _ui(seed, load_addon)
    _fixes(seed, load_addon)
    _sharedrep(seed, load_addon)
    _text()
    print("rush hour section (ranks, upgrades, regulars, art; a bot earns medals at every stage, the same seed "
          "gives the same shift; who plays and the free shift, tips in income seconds with Renown once and the "
          "1,500 a day cap, practice, medals, skill, Specials, coins, reputation, rare finds, garden, quests; "
          "upgrades, Signatures, gifts, Night Crew, Toques, milestones, cosmetics, merge, repair, boosts; the "
          "Kitchen's card, takeover, a played shift, tabs, apron card, locked card, the practice offer; a waiting shift after a cat "
          "switch, logout mid-shift, Specials never sold, the hide buff out of tips, milestone lines, menu tiers, "
          "gift previews, real-time clock; plain text): all checks passed")


PRELUDE = r'''
  local T = TapCatForever
  local PG, K = T.PG, T.KITCHEN
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function near(a, b, eps) return math.abs((a or 0) - (b or 0)) <= (eps or 1e-6) * math.max(1, math.abs(b or 0)) end
  _now = 1900000000 - 1900000000 % 86400 + 3600
  time = function() return _now end
  GetServerTime = function() return _now end
  T:SetClass("WARRIOR")
  local function cook(on) T:ProfState().runEarned = on and 1e17 or 0 end
  local function knowAll(n)
    local c = T:CookState(); c.known = {}
    local i = 0
    for _, r in ipairs(T.COOK_RECIPES) do if i < (n or 99) then c.known[r[1]] = true; i = i + 1 end end
  end
  -- a shift that ends with this score / par (stars, dishes, Perfect specials as given)
  local function FAKE(ratio, o)
    o = o or {}
    local sh = T:KitchenNewShift({ seed = o.seed or 1, hard = o.hard })
    if not sh then return nil end
    T:KitchenBegin(sh)
    sh.score = ratio * sh.cfg.par
    sh.stars = o.stars or 100
    sh.served = o.served or 10
    sh.dishes = o.dishes or { "d_wolf", "d_wolf", "d_smallfish" }
    sh.specials = o.specials or {}
    sh.regs = o.regs or {}
    sh.t = sh.dur; sh.done = true
    return T:KitchenFinish(sh), sh
  end
  -- a player: one action every `skill` seconds, plating `err` seconds off the middle of the glow
  local clicks = { pot = 0, shelf = 0 }
  local function BOT(sh, skill, err, rng)
    local cool, dt, plan = 0, 0.05, {}
    while not sh.done do
      sh:Step(dt)
      cool = cool - dt
      if cool <= 0 then
        local acted = false
        for i, p in ipairs(sh.pots) do if not acted and p.fire then sh:ClickFire(i); acted = true end end
        if not acted and sh.grill and sh.grill.t / K.GRILL_SWEEP >= 0.62 then sh:ClickGrill(); acted = true end
        if not acted then
          for i, p in ipairs(sh.pots) do
            if not acted and p.phase == "glow" and p.t >= p.glowT / 2 + (rng() * 2 - 1) * err - 0.02 then sh:ClickPot(i); acted = true end
          end
        end
        if not acted and sh.paw then
          local d, target, needGrill = sh.paw
          for ti, t in ipairs(sh.tickets) do
            for j, k in ipairs(t.parts) do
              if not t.done[j] and k == d.key and not target then
                if t.grilled and not d.grilled then needGrill = true else target = ti end
              end
            end
          end
          if target then sh:ClickTicket(target); acted = true
          elseif needGrill and not sh.grill then sh:ClickGrill(); acted = true end
        end
        if not acted then
          local cooking = {}
          for i, p in ipairs(sh.pots) do
            if p.r then cooking[p.r[1]] = (cooking[p.r[1]] or 0) + 1 end
            if plan[i] and #p.ing > 0 then cooking[plan[i]] = (cooking[plan[i]] or 0) + 1 end
          end
          if sh.paw then cooking[sh.paw.key] = (cooking[sh.paw.key] or 0) + 1 end
          for _, d in ipairs(sh.pass) do cooking[d.key] = (cooking[d.key] or 0) + 1 end
          -- the picked pot first (a player finishes the dish in hand), then the others
          local order = { sh.sel }
          for i = 1, #sh.pots do if i ~= sh.sel then order[#order + 1] = i end end
          for _, i in ipairs(order) do
            local p = sh.pots[i]
            if not acted and not p.fire and p.phase ~= "smoke" and p.phase ~= "cook" and p.phase ~= "glow" then
              local want = plan[i]
              if not want or #p.ing == 0 then
                want = nil
                for _, t in ipairs(sh.tickets) do
                  for j, k in ipairs(t.parts) do if not want and not t.done[j] and (cooking[k] or 0) == 0 then want = k end end
                end
                plan[i] = want
              end
              if want then
                local have = {}
                for _, k in ipairs(p.ing) do have[k] = (have[k] or 0) + 1 end
                for _, k in ipairs(T.COOK_BY_KEY[want][4]) do
                  if not acted then
                    if (have[k] or 0) > 0 then have[k] = have[k] - 1
                    else
                      -- like a player: click the pot first if the shelf would drop it elsewhere, then the shelf slot
                      local slot
                      for j, sl in ipairs(sh:Shelf()) do if sl and sl.key == k and not slot then slot = j end end
                      local to = sh:TargetPot(k)
                      -- a new dish can start in whichever empty pot the shelf sends it to
                      if to and to ~= i and #p.ing == 0 and #sh.pots[to].ing == 0 then plan[to], plan[i] = plan[i], nil; i = to end
                      if to ~= i then sh:ClickPot(i); acted = true; clicks.pot = clicks.pot + 1
                      elseif slot then
                        local empty, was = false, {}
                        for q, pq in ipairs(sh.pots) do
                          was[q] = pq.r and true or false
                          if #pq.ing == 0 and not pq.fire and pq.phase ~= "smoke" then empty = true end
                        end
                        local ok, into = sh:ClickShelf(slot)
                        ck(ok or sh.done, "the shelf slot drops " .. k)
                        ck(not (ok and was[into] and empty and not sh.pots[into].r),
                           "an ingredient never spoils a cooking pot while another pot is empty")
                        acted = true; clicks.shelf = clicks.shelf + 1
                      end
                    end
                  end
                end
              end
            end
          end
        end
        if acted then cool = skill * (0.7 + 0.6 * rng()) end
      end
    end
    return sh:Result()
  end
  local function setup(st, rank, o)
    o = o or {}
    st.pts = K.RANKS[rank].pts
    for k, v in pairs(o) do st.up[k] = v end
  end
'''


def _run(lua, body, what):
    r = lua.execute(PRELUDE + body + "\n  return table.concat(fails, '; ')")
    if r:
        raise AssertionError("rush hour %s: %s" % (what, r))


def _data(seed, load_addon):
    lua = load_addon()
    _run(lua, r'''
  ck(#K.RANKS == 10, "10 ranks")
  local prev = -1
  for i, r in ipairs(K.RANKS) do ck(r.pts > prev and r.name, "ranks grow " .. i); prev = r.pts end
  ck(K.RANKS[1].pts == 0, "rank 1 from the start")
  ck(#K.UPGRADES == 15, "15 upgrades (and Signature Dishes): " .. #K.UPGRADES)
  for _, u in ipairs(K.UPGRADES) do
    ck(u.name and u.icon and u.max >= 1 and u.base > 0 and u.growth >= 1 and u.rank >= 1 and u.rank <= 10, "upgrade fields " .. u.key)
    ck(K.UPGRADE_BY_KEY[u.key] == u, "upgrade by key " .. u.key)
    ck(not u.name:find("!") and u.text and not u.text:find("!"), "plain upgrade text " .. u.key)
  end
  ck(#K.REGULARS == 12, "12 regulars")
  local favs, faces = {}, {}
  for _, r in ipairs(K.REGULARS) do
    ck(T.COOK_BY_KEY[r.fav], "a real favourite dish " .. r.key)
    ck(r.face > K.FACES and r.face <= 32 and not faces[r.face] and r.from and r.name, "regular fields and a face of their own " .. r.key)
    faces[r.face] = true
    ck(r.gift == "cos" or r.gift == "hint" or r.gift == "special", "a gift " .. r.key)
    favs[r.fav] = true
  end
  for _, k in ipairs(K.HOUSE) do ck(T.COOK_BY_KEY[k], "a house dish " .. k) end
  ck(#K.MEDALS == 4 and K.MEDALS[1].key == "gold" and K.MEDALS[4].pts == 0, "Gold, Silver, Bronze and no medal")
  ck(PG.Grade("kitchen", 1.0).key == "gold" and PG.Grade("kitchen", 0.8).key == "silver" and PG.Grade("kitchen", 0.5).key == "bronze"
     and PG.Grade("kitchen", 0.2).key == "none", "medals by score / par")
  for _, id in ipairs({ "kitchen_apron", "kitchen_skillet", "kitchen_ladle", "kitchen_spice" }) do
    local it = T.ITEMS[id]
    ck(it and it.source == "kitchen" and K.COSMETICS[id], "cosmetic " .. id)
    ck(T.ITEM_SOURCE_LINES.kitchen(T, it)[1], "a source line " .. id)
  end
  for _, id in ipairs({ "kitchen_apron", "kitchen_skillet", "kitchen_ladle" }) do
    local v = T.VEC and T.VEC["cos:" .. id .. ":f"]
    ck(type(v) == "table" and v[1] == "k_" .. id .. "_f" and (v[8] == "chest" or v[8] == "held" or v[8] == "weapon"), "vector " .. id)
  end
  -- the Apron tab's one-line texts fit (the long text is in the tooltip)
  for _, pk in ipairs(K.TOQUE_PERKS) do ck(#(pk.short or pk.text) <= 42 and pk.text, "a short perk line " .. pk.name) end
  for _, row in ipairs(K.RANKS) do ck(not row.opens or #("Opens " .. (row.short or row.opens)) <= 44, "a short rank line " .. row.name) end
  -- Toques: floor(6 x log2(lifetime / 1e6))
  ck(K.Toques(999999) == 0 and K.Toques(1e6) == 0 and K.Toques(2e6) == 6 and K.Toques(1e9) == math.floor(6 * math.log(1000) / math.log(2)),
     "Toques formula")
  -- the Night Crew's numbers
  ck(K.CrewEvery(1) == K.CREW_EVERY and K.CrewEvery(5) < K.CrewEvery(1), "the crew gets faster")
  ck(K.CellarSecs({ up = {} }) == K.CELLAR_BASE and K.CellarSecs({ up = { cellar = 99 } }) == 86400, "the Cellar: 24 h at most")
''', "data")
    for p in ("backdrop", "floor", "lanterns", "pans", "chandelier", "lion", "pot", "fire1", "fire2", "grill", "ticket",
              "ladle", "burner", "flame", "shelf", "crate", "plate", "toque", "bell", "star", "medal", "heart",
              "grillmark", "dot", "faces"):
        f = os.path.join(ROOT, "Art", "kitchen", p + ".tga")
        assert os.path.exists(f), "rush hour art: " + p
        with open(f, "rb") as fh:
            h = fh.read(18)
        w, hh = h[12] | (h[13] << 8), h[14] | (h[15] << 8)
        assert w & (w - 1) == 0 and hh & (hh - 1) == 0, "rush hour art is a power of two: " + p
    for p in ("v/k_kitchen_apron_f", "v/k_kitchen_skillet_f", "v/k_kitchen_ladle_f", "v/t_kitchen_spice",
              "kitchen_apron", "kitchen_skillet", "kitchen_ladle"):
        assert os.path.exists(os.path.join(ROOT, "Art", p + ".tga")), "rush hour cosmetic art: " + p
    toc = open(os.path.join(ROOT, "TapCatForever.toc"), encoding="utf-8").read()
    for fn in ("KitchenArt.lua", "KitchenData.lua", "Kitchen.lua", "UI_Kitchen.lua", "UI_KitchenHub.lua"):
        assert fn in toc, "rush hour toc: " + fn


def _shift(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  cook(true)
  local st = T:KitchenState()
  local rng = PG.NewRNG(7)
  local r01 = function() return rng:Next() end
  -- stages of a kitchen: a decent player earns a medal on average at each, a lazy one doesn't
  local stages = {
    { rank = 1, known = 0, up = {} },
    { rank = 3, known = 5, up = { burner = 1, benches = 4, pot = 3, larder = 1 } },
    { rank = 5, known = 9, up = { burner = 1, grill = 1, benches = 6, pot = 5, larder = 2, chalk = 2 } },
    { rank = 8, known = 13, up = { burner = 2, grill = 3, twodish = 1, larder = 3, benches = 8, pot = 6, chalk = 10, bell = 8 } },
  }
  for si, sg in ipairs(stages) do
    st.up = {}
    setup(st, sg.rank, sg.up)
    knowAll(sg.known)
    local good, lazy, n = 0, 0, 8
    for k = 1, n do
      local sh = K.NewShift(K.Config(T, st, { seed = k * 31 + si }))
      sh:RebuildShelf(true); sh:Begin()
      good = good + BOT(sh, 0.6, 0.15, r01).ratio
      local sh2 = K.NewShift(K.Config(T, st, { seed = k * 31 + si }))
      sh2:RebuildShelf(true); sh2:Begin()
      lazy = lazy + BOT(sh2, 2.5, 0.4, r01).ratio
    end
    good, lazy = good / n, lazy / n
    ck(good >= 0.6, string.format("stage %d: a decent player earns a medal (%.2f)", si, good))
    ck(lazy < 0.5, string.format("stage %d: a lazy player doesn't (%.2f)", si, lazy))
    ck(good < 2.5, string.format("stage %d: par isn't trivial (%.2f)", si, good))
  end
  ck(clicks.pot > 0 and clicks.shelf > 0, "the bot played through pot and shelf clicks")
  -- two pots: a cooking pot passes the next ingredient on to the empty pot, unless it makes a bigger dish
  st.up = {}; setup(st, 3, { burner = 1 })
  local sp = K.NewShift(K.Config(T, st, { seed = 3 }))
  sp:RebuildShelf(true); sp:Begin()
  ck(#sp.pots == 2, "two pots with the second burner")
  sp:AddIng("mildspice"); sp:AddIng("wolfmeat")
  ck(sp.pots[1].phase == "cook" and sp.sel == 1, "Spiced Wolf Meat cooks in pot 1")
  ck(sp:TargetPot("smallfish") == 2 and sp:TargetPot("boarmeat") == 1, "the target pot for the next ingredient")
  local ok, into = sp:AddIng("smallfish")
  ck(ok and into == 2 and sp.pots[1].phase == "cook" and #sp.pots[1].ing == 2 and sp.pots[2].ing[1] == "smallfish",
     "the next ingredient goes to the empty pot, the dish keeps cooking")
  sp:ClickPot(1); ok, into = sp:AddIng("boarmeat")
  ck(ok and into == 1 and sp.pots[1].r and sp.pots[1].r[1] == "d_stew", "Spiced Wolf Meat and Boar Ribs make Westfall Stew")
  ok, into = sp:AddIng("smallfish")
  ck(ok and into == 2 and sp.pots[2].r and sp.pots[2].r[1] == "d_smallfish", "a full stew pot passes on to pot 2")
  local idx, why = sp:TargetPot("egg")
  ok, into = sp:AddIng("egg")
  ck(not ok and not idx and why == "busy" and sp.pots[2].phase == "cook" and #sp.pots[2].ing == 2,
     "with every pot cooking, an ingredient that makes no bigger dish waits (it never spoils a dish)")
  local fullEv = sp.ev[#sp.ev]
  ck(fullEv and fullEv.kind == "full" and fullEv.busy, "the pot is busy: the kitchen says so")
  ck(sp:HoverTarget("egg") == nil and select(2, sp:HoverTarget("egg")) == "busy", "the hover target agrees")
  sp:RemoveIng(2, 1)
  ck(sp:HoverTarget("egg") == 2, "the hover target follows a pot that changed")
  ok, into = sp:AddIng("egg")
  ck(ok and into == 2 and sp.pots[2].phase == "fill", "taken out, the pot is free for the egg")
  -- the same seed gives the same orders
  local function orders(seedv)
    local sh = K.NewShift(K.Config(T, st, { seed = seedv }))
    sh:RebuildShelf(true); sh:Begin()
    for _ = 1, 400 do sh:Step(0.05) end
    local out = {}
    for _, t in ipairs(sh.tickets) do out[#out + 1] = table.concat(t.parts, "+") end
    return table.concat(out, ","), sh.fires
  end
  local a, fa = orders(99)
  local b, fb = orders(99)
  ck(a == b and fa == fb and a ~= "", "the same seed gives the same shift")
  -- mechanics: a pot cooks, glows, plates, the paw serves a ticket
  st.up = {}; setup(st, 1); knowAll(0)
  local sh = K.NewShift(K.Config(T, st, { seed = 5 }))
  sh:RebuildShelf(true); sh:Begin()
  while #sh.tickets == 0 do sh:Step(0.05) end
  local t = sh.tickets[1]
  local r = T.COOK_BY_KEY[t.parts[1]]
  ck(r and K.HOUSE[1] and (t.parts[1] == "d_wolf" or t.parts[1] == "d_smallfish"), "Breakfast: the house dishes only")
  local onShelf = {}
  for _, sl in ipairs(sh.shelf) do if sl then onShelf[sl.key] = true end end
  for _, k in ipairs(r[4]) do ck(onShelf[k], "the shelf holds what the rail needs: " .. k) end
  local decoys = 0
  for _, sl in ipairs(sh.shelf) do if sl and sl.decoy then decoys = decoys + 1 end end
  ck(decoys >= 1, "decoys on the shelf without the Labelled Larder")
  for _, k in ipairs(r[4]) do sh:AddIng(k) end
  ck(sh.pots[1].phase == "cook", "a full recipe cooks")
  local guard = 0
  while sh.pots[1].phase ~= "glow" and guard < 400 do sh:Step(0.05); guard = guard + 1 end
  ck(sh.pots[1].phase == "glow", "the pot glows")
  sh:Step(sh.pots[1].glowT / 2 - sh.pots[1].t)
  sh:ClickPot(1)
  ck(sh.paw and sh.paw.key == r[1] and sh.paw.perfect, "a Perfect plate in the paw")
  local served0 = sh.served
  sh:ClickTicket(1)
  ck(sh.served == served0 + 1 and sh.score > 0 and sh.stars > 0, "a served ticket scores")
  ck(sh.perfects == 1, "a Perfect counted")
  -- a wrong recipe never cooks into a dish
  sh:AddIng("bogus_ing")
  ck(#sh.pots[1].ing == 0 or sh.pots[1].phase ~= "cook", "a bogus ingredient")
  -- a burnt pot smokes; fires need clicks
  sh:StartFire(1)
  local need = sh.pots[1].fire.need
  for _ = 1, need do sh:ClickFire(1) end
  ck(not sh.pots[1].fire and sh.firesOut == 1, "a fire is put out with clicks: " .. need)
  -- the Fire Blanket: fewer clicks; 3 levels: flambe
  st.up.blanket = 3; setup(st, 2)
  local cfg = K.Config(T, st, { seed = 1 })
  ck(cfg.fireClicks == 3 and cfg.flambe, "Fire Blanket 3")
  ck(K.Config(T, st, { seed = 1 }).fireRate > 0, "fires from rank 2")
  -- rank gates for the grill and two-dish tickets
  st.up.grill, st.up.twodish = 1, 1
  setup(st, 4); ck(not K.Config(T, st, {}).grill, "no grill below rank 5")
  setup(st, 5); ck(K.Config(T, st, {}).grill and not K.Config(T, st, {}).two, "the grill at rank 5")
  setup(st, 7); ck(K.Config(T, st, {}).two, "two-dish tickets at rank 7")
  -- Dragonbreath Hour only at rank 9
  setup(st, 8); ck(not K.Config(T, st, { hard = true }).hard, "no Dragonbreath below rank 9")
  setup(st, 9); ck(K.Config(T, st, { hard = true }).hard, "Dragonbreath at rank 9")
  ck(K.Config(T, st, { hard = true }).par > K.Config(T, st, {}).par, "Dragonbreath has a higher par")
  -- the menu: tier 4 from 9 known, the Feast at 13
  knowAll(8)
  local hi = 0
  for _, m in ipairs(T:KitchenMenu()) do hi = math.max(hi, m.tier) end
  ck(hi <= 3, "no tier 4 before the Dinner Rush " .. hi)
  knowAll(99)
  hi = 0
  for _, m in ipairs(T:KitchenMenu()) do hi = math.max(hi, m.tier) end
  ck(hi >= 4, "the whole menu with every recipe")
  -- Kitchen Stars grow with Sharp Knives (12% a level) and Toques (10% each)
  st.up = {}; st.toques = 0
  local m0 = K.Mult(st)
  st.up.knives = 2; st.toques = 3
  ck(near(K.Mult(st), m0 * 1.12 ^ 2 * 1.3), "the multiplier")
  st.up = {}; st.toques = 0
''', "shift")


def _rules(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local inc = 1000
  local realFoodBuff = T.FoodBuff
  T.GatherIncome = function() return inc end
  T.FoodBuff = function() return 1 end
  local calls = {}
  local realEarn = T.EarnGold
  T.EarnGold = function(self, n, plain) calls[#calls + 1] = n; return realEarn(self, n, plain) end
  -- a cat without Cooking: one free practice shift, nothing paid
  cook(false)
  ck(not T:KitchenOpen(), "closed without Cooking")
  local res, sh = FAKE(1.2)
  ck(res and res.free and res.gold == 0 and res.stars == 0 and #calls == 0, "the free shift pays nothing")
  ck(sh.cfg.pots == 1 and sh.cfg.rank == 1, "the free shift is a plain kitchen")
  ck(T:KitchenState().freeTry and T:KitchenState().stars == 0, "the free shift is used")
  ck(not T:KitchenNewShift(), "only one free shift")
  ck(not T:KitchenBuy("knives"), "buys nothing")
  -- Cooking open: Fresh shifts pay seconds of the steady income, one EarnGold each
  cook(true)
  local st = T:KitchenState()
  local n, mx = T:PGCharges("kitchen")
  ck(n == 3 and mx == 3, "3 Fresh shifts " .. tostring(n))
  local craft = T:CraftProf()
  local rep0 = T:GuildRep(craft)
  local coins0 = T.db.coins
  local shifts0 = T.db.stats and T.db.stats.kitchenShifts or 0
  res = FAKE(1.0, { stars = 250 })
  ck(res.fresh and res.medal.key == "gold", "a Fresh Gold")
  ck(#calls == 1 and near(calls[1], 300 * inc), "one EarnGold of 300 s of steady income: " .. tostring(calls[1]))
  ck(res.gold > 0, "tips paid")
  ck(st.stars == 250 and st.lifeStars == 250 and st.runStars == 250, "Kitchen Stars")
  ck(st.pts == 3, "3 rank points for a Gold")
  ck(T.db.coins - coins0 == 5 and res.coins == 5, "5 TapCoins for the day's first Gold: " .. (T.db.coins - coins0))
  ck(T:GuildRep(craft) - rep0 == 50, "50 reputation once a day")
  ck(T:PGUsed(nil, "rep", "day", "catshared") == 50, "out of the mini-games' shared daily reputation cap")
  ck(T.QUEST_COUNTERS.kitchenShifts(T.db) == shifts0 + 1, "the Trade Quest counter")
  local found = false
  for _, q in ipairs(T.QUEST_TEMPLATES.daily) do if q[3] == "kitchenShifts" then found = true; ck(not q[2]:find("!"), "plain quest") end end
  ck(found, "a daily Trade Quest")
  ck(T.QUEST_COUNTER_OPEN.kitchenShifts(T), "offered to a cat with Cooking")
  -- a second Gold: no coins, no reputation
  calls = {}
  coins0 = T.db.coins; rep0 = T:GuildRep(craft)
  res = FAKE(0.8)
  ck(res.medal.key == "silver" and near(calls[1], 300 * 0.8 * inc), "a Silver pays 80%: " .. tostring(calls[1]))
  res = FAKE(1.4)
  ck(T.db.coins == coins0 and T:GuildRep(craft) == rep0, "coins and reputation once a day")
  ck(near(calls[2], 300 * inc), "a shift past par pays the cap, not more: " .. tostring(calls[2]))
  ck(T:PGCharges("kitchen") == 0, "the 3 Fresh shifts are used")
  -- practice: 10%
  calls = {}
  res = FAKE(1.0)
  ck(not res.fresh and #calls == 1 and near(calls[1], 30 * inc), "practice pays 10%: " .. tostring(calls[1]))
  -- the steady income: a dish buff never inflates tips, the start of the shift caps it. And Renown
  -- applies once, end to end: with Renown 10 and a real mining Well Fed (+50%) the shift pays
  -- (1 + 2% x 10) x the steady income (the buff taken out) x 300 s, the Monument's bonus on top
  do
    T.FoodBuff = realFoodBuff
    local cookSt = T:CookState()
    local buff0 = cookSt.buff
    cookSt.buff = { key = "d_test", kind = "mining", value = 0.5, ["until"] = time() + 3600 }
    local fb = T:FoodBuff("mining")
    ck(fb > 1.49, "a real mining Well Fed: " .. tostring(fb))
    T.GatherIncome = function(self) return inc * self:FoodBuff("mining") end
    local ps = T:ProfState()
    local renown0 = ps.renown
    ps.renown = 10
    calls = {}
    T:PGAddCharges("kitchen", 1)
    res = FAKE(1.0)
    ck(near(calls[1], 300 * inc), "the dish buff is taken out of the income, and Renown is not in the seconds: " .. tostring(calls[1]))
    local wantGold = (1 + 0.02 * 10) * (T:GatherIncome() / T:FoodBuff("mining")) * 300 * (T.MonumentMult and T:MonumentMult() or 1)
    ck(near(res.gold, wantGold), "Renown applies once: " .. tostring(res.gold) .. " for " .. tostring(wantGold))
    ps.renown = renown0
    cookSt.buff = buff0
    T.GatherIncome = function() return inc end
    T.FoodBuff = function() return 1 end
  end
  -- the snapshot: income rising during the shift pays the start's income
  T:PGAddCharges("kitchen", 1)
  calls = {}
  local sh2 = T:KitchenNewShift({ seed = 3 }); T:KitchenBegin(sh2)
  inc = 5000
  sh2.score = sh2.cfg.par; sh2.t = sh2.dur; sh2.done = true
  T:KitchenFinish(sh2)
  ck(near(calls[1], 300 * 1000), "income that rose mid-shift pays the start's: " .. tostring(calls[1]))
  inc = 1000
  ck(T:PGUsed("kitchen", "sec", "day") > 0, "the day's seconds are counted")
  -- the daily cap: 1,500 seconds a day per cat
  T:PGAddCharges("kitchen", 20)
  calls = {}
  for _ = 1, 10 do FAKE(1.0) end
  local paidSecs = 0
  for _, c in ipairs(calls) do paidSecs = paidSecs + c / inc end
  local used = 300 + 240 + 300 + 30 + 300 + 300   -- (the buffed shift counts its 300 seconds)
  ck(near(paidSecs, 1500 - used, 1e-3), "1,500 seconds a day: " .. paidSecs .. " after " .. used)
  res = FAKE(1.0)
  local last = res.lines
  local capLine = false
  for _, l in ipairs(last) do if l.text:find("No more tips today") then capLine = true end end
  ck(capLine, "a line says the tips are full")
  -- medal points: 15 a day
  ck(st.pts == 15, "15 rank points a day: " .. st.pts)
  -- skill: Fresh shifts teach; practice teaches 5 shifts a day
  ck(T:PGUsed("kitchen", "practice", "day") <= K.SKILL_PRACTICE + 1, "practice skill pool")
  -- Chef's Specials: Perfect combat and XP dishes, 3 a day, never an economy dish
  local s = T:ProfState()
  for k in pairs(s.mats) do if k:sub(1, 3) == "sp_" then s.mats[k] = nil end end
  local eco
  for _, r in ipairs(T.COOK_RECIPES) do if not K.SPECIAL_KINDS[r[6]] then eco = r[1] end end
  ck(eco and not K.GiveSpecial(T, eco), "never an economy dish")
  local got = 0
  for _ = 1, 5 do if K.GiveSpecial(T, "d_raptor") then got = got + 1 end end
  ck(got == 3 and s.mats.sp_d_raptor == 3, "3 Specials a day: " .. got)
  ck(T.MAT_BY_KEY.sp_d_raptor and T.MAT_BY_KEY.sp_d_raptor.value == 0, "a Special is worth no gold")
  ck(T:KitchenEatSpecial("d_raptor") and s.mats.sp_d_raptor == 2 and T:CookState().buff.key == "d_raptor", "eat a Special: its Well Fed")
  ck(not T:KitchenEatSpecial("d_wolf"), "only Specials you hold")
  -- the garden: the Fresh shifts fed it, 3 a day
  ck(T:ProfUnlocked("herbalism") and T:PGUsed("kitchen", "garden", "day") == 3 and not K.GardenTick(T), "the garden: 3 a day")
  -- rare finds: a Gold in Dragonbreath Hour, 1 a day per cat, 3 per account
  setup(st, 9)
  T:ProfState().ops[T:MainProf()][2].n = 1
  T:PGAddCharges("kitchen", 5)
  res = FAKE(1.2, { hard = true })
  ck(res.hard and res.find, "a rare find for a Gold in Dragonbreath Hour")
  res = FAKE(1.2, { hard = true })
  ck(not res.find, "one rare find a day per cat")
  for _, cl in ipairs({ "MAGE", "PRIEST", "ROGUE" }) do
    T:SetClass(cl); cook(true)
    T:ProfState().ops[T:MainProf()][2].n = 1
    setup(T:KitchenState(), 9)
    local r3 = FAKE(1.2, { hard = true })
    if cl == "ROGUE" then ck(not r3.find, "3 rare finds a day per account") else ck(r3.find, "another cat's find " .. cl) end
  end
  -- another cat: its own tips, the account's coins already given today
  T:SetClass("DRUID"); cook(true)
  coins0 = T.db.coins
  calls = {}
  res = FAKE(1.0)
  ck(res.fresh and #calls == 1 and T.db.coins == coins0, "another cat: tips, no more coins today")
  -- a new day: caps start over; finishing twice pays once
  _now = _now + 86400
  T:SetClass("WARRIOR")
  T:PGAddCharges("kitchen", 1)
  local sh3 = T:KitchenNewShift({ seed = 1 }); T:KitchenBegin(sh3)
  sh3.score = sh3.cfg.par; sh3.t = sh3.dur; sh3.done = true
  calls = {}
  local a = T:KitchenFinish(sh3)
  local b = T:KitchenFinish(sh3)
  ck(a == b and #calls == 1, "finishing twice pays once")
  ck(near(calls[1], 300 * inc), "a new day: full tips again")
  -- an unbegun shift abandoned pays nothing and uses no charge
  local c0 = T:PGCharges("kitchen")
  local sh4 = T:KitchenNewShift({ seed = 2 })
  ck(K.Abandon(T, sh4) == nil and T:PGCharges("kitchen") == c0, "an unbegun shift costs nothing")
  -- Save Fresh: practice on purpose, the charge stays
  T:PGAddCharges("kitchen", 1)
  c0 = T:PGCharges("kitchen")
  T:KitchenState().saveFresh = true
  res = FAKE(1.0)
  ck(not res.fresh and T:PGCharges("kitchen") == c0, "Save Fresh keeps the charge")
  T:KitchenState().saveFresh = nil
  -- an abandoned shift (the bell rung and Back pressed) doesn't count for the Trade Quest
  local q0 = T.QUEST_COUNTERS.kitchenShifts(T.db)
  local sh5 = T:KitchenNewShift({ seed = 4 }); T:KitchenBegin(sh5); sh5:Step(0.5)
  K.Abandon(T, sh5)
  ck(sh5.paid and T.QUEST_COUNTERS.kitchenShifts(T.db) == q0, "an abandoned shift isn't a quest shift")
  sh5 = T:KitchenNewShift({ seed = 4 }); T:KitchenBegin(sh5)
  sh5.t = sh5.dur; sh5.done = true; T:KitchenFinish(sh5)
  ck(T.QUEST_COUNTERS.kitchenShifts(T.db) == q0 + 1, "a shift that ran its time is a quest shift")
  -- one quick dish and Back isn't a quest shift (a free practice shift would clear the quest in seconds); a minute is
  sh5 = T:KitchenNewShift({ seed = 6 }); T:KitchenBegin(sh5); sh5:Step(5); sh5.served = 1
  K.Abandon(T, sh5)
  ck(T.QUEST_COUNTERS.kitchenShifts(T.db) == q0 + 1, "one dish served and left isn't a quest shift")
  sh5 = T:KitchenNewShift({ seed = 6 }); T:KitchenBegin(sh5); sh5.t = K.QUEST_SECS
  K.Abandon(T, sh5)
  ck(T.QUEST_COUNTERS.kitchenShifts(T.db) == q0 + 2, "a minute in the kitchen is a quest shift")
  -- practice teaches Cooking for the first 5 practice shifts a day that served a dish, then not
  T:SetClass("HUNTER"); cook(true)
  T:KitchenState().saveFresh = true
  local rolls = 0
  local realUp = T.ProfSkillUp
  T.ProfSkillUp = function(self, prof, d) if prof == "cooking" then rolls = rolls + 1 end return realUp(self, prof, d) end
  local ps = T:ProfState()
  res = FAKE(0.6, { served = 0, dishes = {} })
  ck(rolls == 0 and T:PGUsed("kitchen", "practice", "day") == 0, "a practice shift with no dish uses no skill-up shift")
  ps.skill.cooking = 1
  for i = 1, K.SKILL_PRACTICE do
    rolls = 0
    res = FAKE(0.6, { dishes = { "d_wolf", "d_wolf", "d_wolf", "d_wolf" } })
    ck(not res.fresh and rolls == 4, "practice shift " .. i .. " rolls Cooking skill-ups: " .. rolls)
  end
  ck(T:ProfSkill("cooking") > 1, "5 practice shifts raised Cooking: " .. T:ProfSkill("cooking"))
  local sk = T:ProfSkill("cooking")
  rolls = 0
  res = FAKE(0.6, { dishes = { "d_wolf", "d_wolf", "d_wolf", "d_wolf" } })
  ck(rolls == 0 and T:ProfSkill("cooking") == sk, "the 6th practice shift of the day teaches nothing")
  T.ProfSkillUp = realUp
  T:KitchenState().saveFresh = nil
  T:SetClass("WARRIOR")
  T.EarnGold = realEarn
  T.GatherIncome = nil; T.FoodBuff = nil
''', "rules")


def _balance(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  cook(true)
  local st = T:KitchenState()
  -- the larder shelf always holds every ingredient the open tickets need, even at the Feast Service
  -- with 3 pots, two-dish tickets and the decoys
  for _, lar in ipairs({ 0, 1, 3 }) do
    st.up = {}; setup(st, 8, { burner = 2, grill = 3, twodish = 1, larder = lar }); knowAll(99)
    local miss, most, tickets = 0, 0, 0
    for k = 1, 16 do
      local sh = K.NewShift(K.Config(T, st, { seed = k * 7 + lar }))
      sh:RebuildShelf(true); sh:Begin()
      while not sh.done do
        sh:Step(0.05)
        local on, n = {}, 0
        for _, sl in ipairs(sh.shelf) do if sl then on[sl.key] = true; n = n + 1 end end
        most = math.max(most, n)
        for _, t in ipairs(sh.tickets) do
          for j, key in ipairs(t.parts) do
            if not t.done[j] then for _, ing in ipairs(T.COOK_BY_KEY[key][4]) do if not on[ing] then miss = miss + 1 end end end
          end
        end
      end
      tickets = tickets + sh.nextId
    end
    ck(miss == 0, string.format("larder %d: every open ticket's ingredients are on the shelf (%d missing)", lar, miss))
    ck(most <= K.SHELF and tickets >= 16 * 12, string.format("larder %d: the shelf fits, the rail stays busy (%d tickets)", lar, tickets))
  end
  -- finer dishes score more
  ck(K.TierPts(1) == 1 and K.TierPts(4) > K.TierPts(3) and K.TierPts(nil) == 1, "the tier term")
  local rng = PG.NewRNG(11)
  local r01 = function() return rng:Next() end
  local function avg(rank, known, up, hard, skill, n)
    st.up = {}; setup(st, rank, up); knowAll(known)
    local sum = 0
    for k = 1, n do
      local sh = K.NewShift(K.Config(T, st, { seed = k * 17, hard = hard }))
      sh:RebuildShelf(true); sh:Begin()
      sum = sum + BOT(sh, skill, 0.12, r01).ratio
    end
    return sum / n
  end
  -- learning recipes never makes a medal harder (their tiers pay for the shorter patience and the
  -- Dinner Rush's par)
  local k0 = avg(3, 0, { benches = 2 }, false, 0.6, 8)
  local k9 = avg(3, 9, { benches = 2 }, false, 0.6, 8)
  local k13 = avg(3, 13, { benches = 2 }, false, 0.6, 8)
  ck(k9 >= k0 * 0.97 and k13 >= k0 * 0.97, string.format("more recipes, no lower medals: %.2f, %.2f, %.2f", k0, k9, k13))
  -- Dragonbreath Hour: a Gold needs a clearly better shift than a normal Gold, and is still in reach
  local full = { burner = 2, grill = 3, twodish = 1, larder = 3, benches = 8, pot = 6, chalk = 10, bell = 8, blanket = 3 }
  local n6 = avg(9, 13, full, false, 0.6, 8)
  local h6 = avg(9, 13, full, true, 0.6, 8)
  local h4 = avg(9, 13, full, true, 0.4, 8)
  ck(n6 >= 1 and h6 < 1 and h6 < 0.75 * n6, string.format("a player who golds a normal shift doesn't gold Dragonbreath: %.2f vs %.2f", n6, h6))
  ck(h4 >= 1, string.format("a quick player golds Dragonbreath: %.2f", h4))
''', "balance")


def _layer(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  cook(true)
  local coinsStart = T.db.coins
  local st = T:KitchenState()
  -- upgrades: costs, rank gates, maxes
  st.stars = 1e15
  ck(near(T:KitchenUpCost("knives"), 25), "Sharp Knives costs 25")
  ck(T:KitchenBuy("knives") and st.up.knives == 1 and near(st.stars, 1e15 - 25), "bought")
  ck(near(T:KitchenUpCost("knives"), 25 * 1.6), "the next level costs more")
  local ok, why = T:KitchenBuy("tipjar")
  ck(not ok and why:find("rank 2"), "the Tip Jar needs rank 2: " .. tostring(why))
  setup(st, 2)
  ck(T:KitchenBuy("tipjar"), "rank 2: the Tip Jar")
  setup(st, 10)
  for _ = 1, 5 do T:KitchenBuy("burner") end
  ck(st.up.burner == 2 and K.Pots(st) == 3, "2 Second Burners: 3 pots")
  ok, why = T:KitchenBuy("burner")
  ck(not ok and why == "Maxed.", "maxed")
  ck(not T:KitchenBuy("bogus"), "an unknown upgrade")
  st.stars = 1
  ok, why = T:KitchenBuy("knives")
  ck(not ok and why:find("Not enough"), "not enough Stars")
  -- a shift in progress: no buying
  st.stars = 1e15
  local sh = T:KitchenNewShift({ seed = 1 }); T:KitchenBegin(sh)
  ok, why = T:KitchenBuy("knives")
  ck(not ok and why:find("Finish"), "no buying mid-shift")
  sh.t = sh.dur; sh.done = true; T:KitchenFinish(sh)
  -- Signature Dishes: rank 3, on the menu, 20 levels, the Wall
  knowAll(99)
  setup(st, 2)
  ok, why = T:KitchenBuySig("d_wolf")
  ck(not ok and why:find("rank 3"), "Signatures from rank 3")
  setup(st, 10)
  for _ = 1, 25 do T:KitchenBuySig("d_wolf") end
  ck(st.sig.d_wolf == K.SIG_MAX and st.wall.d_wolf and K.WallCount(st) == 1, "Signature 20 and the Wall")
  local menuW
  for _, m in ipairs(T:KitchenMenu()) do if m.key == "d_wolf" then menuW = m.w end end
  ck(menuW == 1.25, "a Signature 5 dish is ordered more")
  knowAll(0)
  ok, why = T:KitchenBuySig("d_chili")
  ck(not ok and why:find("menu"), "a dish off the menu")
  knowAll(99)
  -- the regulars: 10 dishes, a gift once
  local reg = K.REGULAR_BY_KEY.farley
  st.regs.farley = K.REG_GOAL - 1
  T:PGAddCharges("kitchen", 1)
  local res = FAKE(0.6, { regs = { farley = 1 } })
  ck(st.gifts.farley and st.regs.farley == K.REG_GOAL, "Innkeeper Farley's gift")
  ck(T:PGAccount("kitchen").cos.kitchen_spice, "the Pinch of Spice, once for the account")
  local giftLine = false
  for _, l in ipairs(res.lines) do if l.text:find("left a gift") then giftLine = true end end
  ck(giftLine, "the gift is on the result card")
  st.regs.remy = K.REG_GOAL - 1
  FAKE(0.6, { regs = { remy = 1 } })
  local hints = 0
  for _ in pairs(st.hints) do hints = hints + 1 end
  ck(st.gifts.remy, "Remy's gift")
  -- the Night Crew: one clock, capped by the best shifts, the Cellar, tips in the daily cap
  st.up.crew = 1
  st.pg.best = {}
  ck(T:PGIdleRate("kitchen") == 0, "no crew pay without a best shift")
  T:PGRecordRun("kitchen", 300, 75); T:PGRecordRun("kitchen", 300, 75); T:PGRecordRun("kitchen", 300, 75)
  local per = K.CrewShiftStars(T, st)
  ck(per > 0 and per <= K.CrewQ(1) * 300 + 1e-9, "a crew shift is a share of your best: " .. per)
  st.pg.idle.amt = 0; st.pg.idle.extra = {}
  local rate = T:PGIdleRate("kitchen")
  ck(near(rate, per / K.CrewEvery(1)), "the crew's rate")
  PG.MODULE.advance(T, 3600, true)
  local cart = T:PGIdleCart("kitchen")
  ck(cart.amt > 0, "the crew fills the cart")
  PG.MODULE.advance(T, 86400 * 3, true)
  cart = T:PGIdleCart("kitchen")
  ck(near(cart.amt, rate * K.CellarSecs(st), 1e-6) and cart.full, "the Cellar holds at most its hours")
  local inc = 1000
  T.GatherIncome = function() return inc end
  T.FoodBuff = function() return 1 end
  local calls = {}
  local realEarn = T.EarnGold
  T.EarnGold = function(self, n, plain) calls[#calls + 1] = n; return realEarn(self, n, plain) end
  local s0 = st.stars
  local whole, shifts, gold = T:KitchenCollect()
  ck(whole > 0 and near(st.stars, s0 + whole), "collected Kitchen Stars")
  ck(shifts > 0 and #calls == 1 and calls[1] <= K.CREW_TIP_DAY * inc + 1e-6, "crew tips: 180 s a day at most")
  ck(T:PGUsed("kitchen", "crewsec", "day") <= K.CREW_TIP_DAY, "the crew's tip counter")
  -- a shift in progress pauses the crew
  local sh5 = T:KitchenNewShift({ seed = 1 }); T:KitchenBegin(sh5)
  ck(T:PGIdleRate("kitchen") == 0, "the crew pauses while you cook")
  sh5.t = sh5.dur; sh5.done = true; T:KitchenFinish(sh5)
  T.EarnGold = realEarn
  -- Hang Up the Apron: rank 6, a million this run, the formula, what is kept
  setup(st, 5)
  ok, why = T:KitchenApronCan()
  ck(not ok and why:find("rank 6"), "the apron at rank 6")
  setup(st, 6)
  st.runStars = 5e5; st.lifeStars = 5e5
  ok, why = T:KitchenApronCan()
  ck(not ok and why:find("million"), "a million this run")
  st.runStars = 8e6; st.lifeStars = 8e6
  st.up = { knives = 10, larder = 2, burner = 2, crew = 5, cellar = 4, tipjar = 3 }
  st.sig = { d_wolf = 7 }
  st.toques = 0; st.lastApron = nil
  ck(T:KitchenToquesGain() == 18, "6 x log2(8) = 18 Toques: " .. T:KitchenToquesGain())
  local gain = T:KitchenApron()
  ck(gain == 18 and st.toques == 18, "Hang Up the Apron: 18 Toques")
  ck(st.up.larder == 2 and st.up.burner == 2 and st.up.crew == 2 and st.up.cellar == 2 and not st.up.knives and not st.up.tipjar,
     "kept: the larder and burners, half the crew and cellar")
  ck(st.sig.d_wolf == nil and st.wall.d_wolf, "Signatures start over, the Wall stays")
  ck(st.stars == 18000 and st.runStars == 0 and st.lifeStars == 8e6, "a head start at 6 Toques")
  ck(K.RankOf(st.pts) == 6, "the rank stays")
  ck(near(K.Mult(st), 2.8), "+10% a Toque")
  ck(K.TipCap(st) == 330, "330 s tips at 10 Toques")
  ck(K.SpecialOdds(st) == 10, "1 in 10 Specials at 15 Toques")
  ok, why = T:KitchenApronCan()
  ck(not ok, "not again right away")
  -- milestones: rank TapCoins once per account
  st.pts = K.RANKS[10].pts
  T:PGCheckMilestones("kitchen")
  ck(T:PGHasOnce("kitchen", "coins_rank5", "account") and T:PGHasOnce("kitchen", "coins_rank10", "account"), "rank milestones paid their TapCoins")
  ck(st.pg.ms.rank10, "the rank 10 milestone")
  ck(T.db.coins - coinsStart >= 50 + 200 + 100, "50 at rank 5, 200 at rank 10, 100 for the first Toque: " .. (T.db.coins - coinsStart))
  local coins0
  ck(T:PGAccount("kitchen").cos.kitchen_apron or T:PGAccount("kitchen").cos.kitchen_skillet, "a rank cosmetic")
  -- another cat reaching the same ranks: no coins again
  T:SetClass("MAGE"); cook(true)
  local st2 = T:KitchenState()
  coins0 = T.db.coins
  st2.pts = K.RANKS[10].pts
  T:PGCheckMilestones("kitchen")
  ck(T.db.coins == coins0, "rank TapCoins once per account")
  ck(not K.GrantCos(T, "kitchen_spice"), "a cosmetic once per account")
  T:SetClass("WARRIOR")
  -- the Golden Ladle at a billion lifetime Stars
  st.lifeStars = 2e9
  T:PGCheckMilestones("kitchen")
  ck(T:PGAccount("kitchen").cos.kitchen_ladle, "the Golden Ladle")
  -- a Monument plaque: the account's flag is used only by a pour that worked
  do
    local realInc, mon0 = T.GatherIncome, T.db.monument
    local ps = T:ProfState()
    local g0 = ps.gold
    T.GatherIncome = function() return 0 end
    ck(K.Plaque(T, 999) == 0 and not T:PGHasOnce("kitchen", "plaque999", "account"), "no income: the plaque waits")
    T.GatherIncome = function() return 1000 end
    T.db.monument = { tier = T.MONUMENT_MAX_TIER }
    ck(K.Plaque(T, 999) == 0 and not T:PGHasOnce("kitchen", "plaque999", "account") and T.db.monument.poured == 0 and ps.gold == g0,
      "a finished Monument: nothing poured, the plaque kept")
    T.db.monument = { tier = 0 }
    local want = K.Steady(T) * K.PLAQUE_SECS
    local got = K.Plaque(T, 999)
    ck(want > 0 and near(got, want) and near(T.db.monument.poured, want) and ps.gold == g0, "a plaque pours the cat's income as a gift: " .. tostring(got))
    ck(T:PGHasOnce("kitchen", "plaque999", "account") and K.Plaque(T, 999) == 0, "one plaque per account")
    T.GatherIncome, T.db.monument = realInc, mon0
  end
  -- decor
  local on = 0
  for _, d in ipairs(K.DECOR) do if K.DecorOn(st, d) then on = on + 1 end end
  ck(on >= 4, "decor opens with lifetime Stars " .. on)
  -- repair: broken values
  local s = T:ProfState()
  s.kitchen = { stars = "x", runStars = -5, lifeStars = 0/0, pts = 1/0, toques = 3.7, up = { knives = 999, bogus = 2, larder = -1 },
                sig = { d_wolf = 99, nope = 1 }, regs = { farley = "3", zz = 2 }, gifts = { farley = 1, [3] = true }, wall = "x",
                medals = { gold = 2, tin = 4 }, saveFresh = 1, hard = true, freeTry = "yes" }
  local rs = T:KitchenState()
  ck(rs.stars == 0 and rs.runStars == 0 and rs.lifeStars == 0 and rs.toques == 3, "repaired numbers")
  ck(rs.up.knives == 50 and rs.up.bogus == nil and rs.up.larder == nil, "repaired upgrades")
  ck(rs.sig.d_wolf == K.SIG_MAX and rs.sig.nope == nil, "repaired Signatures")
  ck(rs.regs.farley == 3 and rs.regs.zz == nil and rs.gifts.farley == true and rs.gifts[3] == nil, "repaired regulars")
  ck(type(rs.wall) == "table" and rs.medals.gold == 2 and rs.medals.tin == nil, "repaired wall and medals")
  ck(rs.saveFresh == true and rs.hard == true and rs.freeTry == true, "flags kept")
  ck(T:KitchenNewShift(), "plays after a repair")
  -- an old save without a kitchen
  s.kitchen = nil
  ck(T:KitchenState().stars == 0 and T:KitchenNewShift(), "an old save")
  -- merge (two cats of one class in an old save)
  local a = { lifeStars = 100, pts = 30, toques = 4, up = { knives = 5 }, gifts = { farley = true }, wall = { d_wolf = true } }
  local b = { lifeStars = 50, pts = 40, toques = 2, up = { knives = 2, pot = 3 }, gifts = {}, wall = {} }
  K.def.merge(a, b)
  ck(b.lifeStars == 100 and b.pts == 40 and b.toques == 4 and b.up.knives == 5 and b.up.pot == 3 and b.gifts.farley and b.wall.d_wolf,
     "merge keeps the best of both")
  -- selling the business never touches the kitchen
  local st3 = T:KitchenState(); st3.stars = 77
  if T.PrestigeTrade then pcall(T.PrestigeTrade, T) end
  ck(T:KitchenState().stars == 77, "selling the business keeps the kitchen")
  -- test boosts, prefixed, and the day reset
  local keys = {}
  for _, bo in ipairs(T.TEST_BOOSTS or {}) do keys[bo.key] = bo end
  for _, k in ipairs({ "kitchen_open", "kitchen_stars", "kitchen_rank", "kitchen_maxup", "kitchen_recipes", "kitchen_toques", "kitchen_free" }) do
    ck(keys[k], "a test boost " .. k)
  end
  for k in pairs(keys) do ck(k:sub(1, 3) ~= "kit" or k:sub(1, 8) == "kitchen_", "prefixed " .. k) end
  ck(T.TEST_DAY_RESETS and T.TEST_DAY_RESETS.kitchen, "a day reset")
  keys.kitchen_stars.fn(T)
  ck(T:KitchenState().stars >= 1e6, "the Stars boost")
  keys.kitchen_maxup.fn(T)
  ck(T:KitchenState().up.knives == 50, "the max boost")
  T:PGAddCount("kitchen", "sec", 500, "day")
  T.TEST_DAY_RESETS.kitchen(T)
  ck(T:PGUsed("kitchen", "sec", "day") == 0, "the day reset clears the tips")
''', "layer")


def _ui(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  cook(true)
  T:CreateWindow()
  local win = T.window
  win:Show(); win:SelectTab(win.TAB_PROFESSIONS); win:Refresh()
  local page = win.parts.pages[win.TAB_PROFESSIONS]
  ck(not page.kitchenBtn and not page.gamesBtn, "no header button")
  -- the card under Cooking's Kitchen
  win.profSel, win.profView = "cooking", "main"
  win:Refresh()
  local card = page.gameCards and page.gameCards.kitchen
  ck(card and card:IsShown() and page.gameCard == card and card.mode == "play", "the card in the Kitchen")
  ck(card and card.name:GetText() == "Rush Hour at the Lion's Pride" and card.play:GetText() == "Play", "its name and Play")
  ck(card and card.status:GetText():find("3 of 3 Fresh shifts ready", 1, true) and card.glow:IsShown() and card.ring:IsShown(), "Fresh shifts ready, glowing: " .. tostring(card and card.status:GetText()))
  T:PGState("kitchen").pg.ch.n = 0
  win:Refresh()
  ck(card.status:GetText():find("Next Fresh shift in", 1, true) and not card.glow:IsShown(), "none ready: when the next comes, no glow: " .. tostring(card.status:GetText()))
  T:PGRefill("kitchen")
  -- the Night Crew's Stars waiting: a note, and a glow once their cart is full
  local kst = T:KitchenState()
  kst.up.crew = 1
  local cart = T:PGIdleCart("kitchen")
  cart.amt = 340
  win:Refresh()
  ck(card.note:GetText() == "Night Crew: 340 Stars waiting", "the crew's Stars: " .. tostring(card.note:GetText()))
  kst.up.crew, cart.amt = 0, 0
  win:Refresh()
  ck(card.note:GetText() == "", "no crew, no note")
  card.play.scripts.OnClick(card.play)
  local UI = T.UI.KITCHEN
  local S = UI.S
  ck(UI.view and UI.view:IsShown() and win:Takeover() == UI.view, "the takeover")
  ck(UI.view.help and UI.view.help:IsShown(), "the first visit shows How it works")
  ck(T:PGAccount("kitchen").helped, "once per account")
  UI.view.help:Hide()
  ck(S.sh and not S.sh.begun and S.start:IsShown(), "a shift waits for the bell")
  -- play with the mouse: shelf, pots, tickets
  S.start.scripts.OnClick(S.start)
  local sh = S.sh
  ck(sh.begun and sh.fresh and not S.start:IsShown(), "the bell starts a Fresh shift")
  local n = 0
  while not sh.done and n < 60 * 90 do
    n = n + 1
    UI.Step(1 / 60); UI.Render(1 / 60)
    if n % 24 == 0 then
      for i, p in ipairs(sh.pots) do if p.fire then S.pots[i].root.scripts.OnMouseDown(S.pots[i].root) end end
      for i, p in ipairs(sh.pots) do if p.phase == "glow" and p.t >= p.glowT / 2 - 0.15 then S.pots[i].root.scripts.OnMouseDown(S.pots[i].root) end end
      if sh.paw then
        for ti, t in ipairs(sh.tickets) do
          local hit = false
          for j, k in ipairs(t.parts) do if not t.done[j] and k == sh.paw.key then hit = true end end
          if hit then S.tk[ti].scripts.OnMouseDown(S.tk[ti]); break end
        end
      end
      local p = sh.pots[1]
      if p.phase == "empty" and #p.ing == 0 and sh.tickets[1] then
        for _, k in ipairs(T.COOK_BY_KEY[sh.tickets[1].parts[1]][4]) do
          for i, sl in ipairs(sh.shelf) do if sl and sl.key == k then S.shelf[i].root.scripts.OnMouseDown(S.shelf[i].root); break end end
        end
      end
    end
  end
  ck(sh.done and sh.paid, "the shift ends and pays")
  ck(sh.served >= 5, "dishes served with the mouse: " .. sh.served)
  ck(S.result:IsOpen() and S.res and #S.res.lines >= 2, "the result card")
  ck(S.result.lines[1]:GetText() ~= "", "result lines")
  -- a second shift: no new textures once warm
  S.result.again.scripts.OnClick(S.result.again)
  ck(not S.result:IsOpen() and S.sh ~= sh and not S.sh.begun, "Next shift")
  local made = 0
  local realCT = {}
  for _, f in ipairs(_frames) do
    if f.CreateTexture and not realCT[f] and f ~= S.parts.layer then   -- (the particle pool is capped at its max)
      local orig = f.CreateTexture
      realCT[f] = orig
      f.CreateTexture = function(...) made = made + 1; return orig(...) end
    end
  end
  UI.Begin()
  for _ = 1, 60 * 40 do UI.Step(1 / 60); UI.Render(1 / 60) end
  ck(made == 0 and S.parts.made <= S.parts.max, "no new textures in a second shift: " .. made .. " " .. S.parts.made)
  for f, orig in pairs(realCT) do f.CreateTexture = orig end
  -- another main tab mid-shift: the takeover hides and the shift is finished as it stands, its result
  -- card waiting when you come back (the test frames don't run OnHide on Hide)
  local shH = S.sh
  ck(shH.begun and not shH.done, "mid-shift before another tab")
  for t = 1, 12 do if t ~= win.TAB_PROFESSIONS and win.parts.pages[t] then win:SelectTab(t); break end end
  ck(not UI.view:IsShown() and UI.view.open, "the takeover hides under another tab")
  if UI.view.scripts.OnHide then UI.view.scripts.OnHide(UI.view) end
  ck(shH.done and shH.paid and K.active ~= shH, "another tab finishes the shift")
  win:SelectTab(win.TAB_PROFESSIONS)
  ck(UI.view:IsShown() and S.result:IsOpen(), "its result card is there when you come back")
  S.result.again.scripts.OnClick(S.result.again)
  UI.Begin()
  for _ = 1, 60 * 5 do UI.Step(1 / 60); UI.Render(1 / 60) end
  -- closing mid-shift: finished as it stands
  local sh2 = S.sh
  ck(sh2.begun and not sh2.done, "mid-shift")
  -- the Night Crew pauses during a shift: the side panel says so, never "(full)"
  do
    local stc = T:KitchenState()
    local crew0 = stc.up.crew
    stc.up.crew = 1
    UI.RefreshSide()
    local info = S.side.info:GetText() or ""
    ck(info:find("paused while you cook") and not info:find("%(full%)"), "the crew is paused, not full, during a shift: " .. info)
    stc.up.crew = crew0
  end
  local chat0 = #_chat
  UI.view:Close()
  ck(sh2.done and sh2.paid, "closing mid-shift finishes it")
  -- Back has no result card to show, so what the shift paid goes to chat
  do
    local said = table.concat(_chat, "\n", chat0 + 1)
    ck(said:find("Rush Hour ended as it stood") ~= nil, "Back mid-shift says so in chat: " .. said)
    ck(#_chat - chat0 >= 1 + #(sh2.res and sh2.res.lines or {}), "every line of the result in chat")
  end
  -- tabs
  UI.Open()
  for _, k in ipairs({ "upgrades", "regulars", "apron", "play" }) do
    UI.SelectTab(k)
    ck(UI.view.pages[k]:IsShown(), "tab " .. k)
  end
  -- buying from the Upgrades tab
  local st = T:KitchenState()
  st.stars = 1e6
  UI.SelectTab("upgrades")
  local W = UI.Hub.P.upgrades
  local card = W.cards[1]
  ck(card.u.key == "knives", "the first card")
  local lvl0 = st.up.knives or 0
  card.buy.scripts.OnClick(card.buy)
  ck((st.up.knives or 0) == lvl0 + 1, "bought from the card")
  -- the apron card
  setup(st, 6); st.runStars = 4e6; st.lifeStars = 4e6; st.lastApron = nil
  UI.SelectTab("apron")
  local A = UI.Hub.P.apron
  A.apron.scripts.OnClick(A.apron)
  ck(A.confirm:IsOpen(), "the apron asks first")
  A.confirm.no.scripts.OnClick(A.confirm.no)
  ck(st.toques == 0, "Not yet changes nothing")
  A.apron.scripts.OnClick(A.apron)
  A.confirm.yes.scripts.OnClick(A.confirm.yes)
  ck(st.toques == 12, "hung up: 12 Toques " .. st.toques)
  UI.SelectTab("play")
  UI.view:Close()
  -- a cat without Cooking: the locked card and the free shift
  T:SetClass("MAGE"); cook(false)
  UI.Open()
  ck(S.locked:IsOpen(), "the locked card")
  S.locked.try.scripts.OnClick(S.locked.try)
  ck(not S.locked:IsOpen() and S.sh and S.sh.free, "the free shift")
  UI.Begin()
  for _ = 1, 60 * 80 do UI.Step(1 / 60); UI.Render(1 / 60) end
  ck(S.sh.paid and S.res and S.res.free, "the free shift ends")
  S.result.again.scripts.OnClick(S.result.again)
  ck(S.locked:IsOpen() and not S.locked.try:IsShown(), "locked again after the free shift, no second try")
  ck(not T:KitchenNewShift(), "no second free shift")
  UI.view:Close()
  -- the free practice shift on Cooking's locked card, gone once it is used
  T:SetClass("WARRIOR"); cook(false)
  win.profSel, win.profView = "cooking", "main"
  win:Refresh()
  local card = page.gameCards.kitchen
  ck(card:IsShown() and card.mode == "practice" and page.gameCard == card, "the practice offer on the locked card")
  ck(card.desc:GetText() == "Learn Cooking to play Rush Hour every day. You can try one practice round now.", "its line: " .. tostring(card.desc:GetText()))
  ck(card.play:GetText() == "Try it" and not card.status:IsShown() and not card.glow:IsShown(), "Try it, no Fresh count")
  card.play.scripts.OnClick(card.play)
  ck(UI.view:IsShown() and win:Takeover() == UI.view, "it opens the kitchen")
  UI.view:Close()
  T:KitchenState().freeTry = true
  win:Refresh()
  ck(not card:IsShown() and not page.gameCard, "no offer once the free shift is used")
  win.profSel, win.profView = nil, "main"
''', "ui")


def _fixes(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  cook(true)
  local function starsOf(cls) return T:WithTradeClass(cls, function() return T:KitchenState().stars end) end
  -- a shift is begun and paid only for the cat it was made for
  T:SetClass("MAGE"); cook(true); T:SetClass("WARRIOR")
  local shW = T:KitchenNewShift({ seed = 5 })
  ck(shW.cls == "WARRIOR", "made for the Warrior")
  T:SetClass("MAGE")
  local mageCharges = T:PGCharges("kitchen")
  local fr, why = T:KitchenBegin(shW)
  ck(not shW.begun and fr == nil and why and T:PGCharges("kitchen") == mageCharges, "another cat never begins it")
  T:SetClass("WARRIOR")
  T:KitchenBegin(shW)
  ck(shW.begun, "its own cat begins it")
  shW.stars = 1e9; shW.t = shW.dur; shW.done = true
  T:SetClass("MAGE")
  local w0, m0 = starsOf("WARRIOR"), starsOf("MAGE")
  T:KitchenFinish(shW)
  ck(starsOf("WARRIOR") >= w0 + 1e9 and starsOf("MAGE") == m0, "finished while the Mage plays, the Warrior is paid")
  T:SetClass("WARRIOR")
  -- the view: a shift waiting for the bell is made again for the cat played now
  T:CreateWindow()
  local win = T.window
  win:Show(); win:SelectTab(win.TAB_PROFESSIONS); win:Refresh()
  local UI = T.UI.KITCHEN
  UI.Open()
  local S = UI.S
  UI.view.help:Hide()
  ck(S.sh and S.sh.cls == "WARRIOR" and not S.sh.begun, "the Warrior's shift waits")
  for t = 1, 12 do if t ~= win.TAB_PROFESSIONS and win.parts.pages[t] then win:SelectTab(t); break end end
  T:SetClass("MAGE")
  win:SelectTab(win.TAB_PROFESSIONS)
  ck(S.sh and S.sh.cls == "MAGE" and not S.sh.begun, "back on the tab, the Mage has a shift of its own")
  T:SetClass("WARRIOR")
  local c0 = T:PGCharges("kitchen")
  UI.Begin()
  ck(S.sh.cls == "WARRIOR" and S.sh.begun and T:PGCharges("kitchen") == c0 - 1, "the bell rebuilds a shift made for another cat, then starts it")
  -- the clock runs on real time at a low frame rate
  local stepper = S.page.stepper
  local n = stepper:Advance(0.5, function() end)
  ck(n >= 29, "half a second in one frame runs every step: " .. n)
  -- a /reload or logout mid-shift: finished as it stands, the Fresh charge pays
  local shL = S.sh
  for _ = 1, 60 * 5 do UI.Step(1 / 60) end
  ck(shL.begun and not shL.done and shL.fresh, "a Fresh shift mid-way")
  K.OnLogout(T)
  ck(shL.paid and shL.res and shL.res.fresh and K.active == nil, "logout finishes and pays it")
  -- the sign shows the Kitchen Stars in full
  UI.Refresh()
  local sub = UI.view.sign.sub:GetText() or ""
  ck(sub:find("Kitchen Stars") and not sub:find("Goldshire,"), "the sign's Kitchen Stars: " .. sub)
  -- the ticket's short name for the Feast
  ck(K.TICKET_NAME.d_feast and #K.TICKET_NAME.d_feast < #T.COOK_BY_KEY.d_feast[2], "the Feast's ticket name")
  UI.view:Close()
  -- Chef's Specials are never sold
  local key
  for k, m in pairs(T.MAT_BY_KEY) do if k:sub(1, 3) == "sp_" then key = k; ck(m.noSell, "never sold: " .. k) end end
  local s = T:ProfState()
  s.mats[key] = 2
  ck(T:SellMatStack(key) == 0 and s.mats[key] == 2, "shift-click doesn't sell Specials")
  ck(T:SellMat(key, 1) == 0 and s.mats[key] == 2, "nor does selling one")
  local uses = table.concat(T:MatUses(key), ",")
  ck(uses:find("eating"), "the bag says what it's for: " .. uses)
  s.bagKeep = {}; s.mats[key] = T:MatStackCap() + 50
  T:MatBagTrim()
  ck(s.mats[key] == T:MatStackCap() + 50, "the bag never trims Specials")
  s.mats[key] = nil
  -- the patrol-hide x2 is taken out of the steady income
  do
    local gi, ws, fb = T.GatherIncome, T.WorkshopSpeedMult, T.FoodBuff
    T.GatherIncome = function(self, f) if f == nil then return 300 end return f == "mining" and 200 or 50 end
    T.WorkshopSpeedMult = function(self, f) return f == "mining" and 2 or 1 end
    T.FoodBuff = function() return 1 end
    ck(near(K.Steady(T), 200), "x2 hide buff out of the steady income: " .. K.Steady(T))
    T.WorkshopSpeedMult = function() return 1 end
    ck(near(K.Steady(T), 300), "no buff, the whole income")
    T.GatherIncome, T.WorkshopSpeedMult, T.FoodBuff = gi, ws, fb
  end
  -- milestone lines: what a rank opens and the TapCoins, said once
  local st = T:KitchenState()
  st.pts = K.RANKS[5].pts
  local lines = K.MilestoneLines(T)
  local all = {}
  for _, l in ipairs(lines) do all[#all + 1] = l.text end
  all = table.concat(all, " | ")
  ck(all:find("Grill Station") and all:find("%+50 TapCoins"), "rank 5's lines: " .. all)
  ck(#K.MilestoneLines(T) == 0, "said once")
  T:SetClass("MAGE"); cook(true)
  T:KitchenState().pts = K.RANKS[5].pts
  local ml = {}
  for _, l in ipairs(K.MilestoneLines(T)) do ml[#ml + 1] = l.text end
  ml = table.concat(ml, " | ")
  ck(ml:find("Grill Station") and not ml:find("TapCoins"), "another cat: the rank's line, no coins again: " .. ml)
  T:SetClass("WARRIOR")
  -- menu tiers are explained
  local c = T:CookState(); c.known = { d_soup = true, d_feast = true }
  local w1 = K.MenuWhy(T, "d_soup") or ""
  ck(w1:find("Dinner Rush") and w1:find("9"), "why Nightfin Soup isn't on the menu: " .. w1)
  local w2 = K.MenuWhy(T, "d_feast") or ""
  ck(w2:find("Feast Service") and w2:find("13"), "why the Feast isn't: " .. w2)
  ck(K.MenuWhy(T, "d_wolf") == nil, "a house dish is on the menu")
  local _, sigWhy = T:KitchenSigCost("d_soup")
  ck(sigWhy and sigWhy:find("Dinner Rush"), "the Signature says why: " .. tostring(sigWhy))
  ck(#K.MenuTiersText() >= 4, "the menu tiers text")
  -- gift previews say what K.Gift would give
  local farley, remy = K.REGULAR_BY_KEY.farley, K.REGULAR_BY_KEY.remy
  ck(K.GiftPreview(T, farley):find("Pinch of Spice"), "Farley's Pinch of Spice")
  T:PGAccount("kitchen").cos.kitchen_spice = true
  ck(K.GiftPreview(T, farley) == "a Chef's Special", "already given on the account: a Chef's Special")
  ck(K.GiftPreview(T, remy) == "a recipe hint", "a recipe hint while there are recipes to learn")
  knowAll()
  ck(K.GiftPreview(T, remy) == "a Chef's Special", "every recipe known: no hint promised")
  -- upgrade cards fit their line
  for _, u in ipairs(K.UPGRADES) do
    for lvl = 0, math.min(u.max, 30) do
      local e = T.UI.KITCHEN.Hub.UpgradeEffect(u, lvl, st)
      ck(#e <= 32, "short upgrade line: " .. e)
    end
  end
''', "fixes")


# the Gold medal's reputation comes out of the mini-games' shared daily cap (TCF:PGRep): what is left of
# it, nothing once Pattern Stitch or Cross-Pollination have paid the day's 250, and the once-a-day
# Gold reputation waits for a day with room
def _sharedrep(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  T.GatherIncome = function() return 1000 end
  cook(true)
  local craft = T:CraftProf()
  local rep0 = T:GuildRep(craft)
  ck(T:PGRep(250) == 250 and T:PGRepLeft() == 0, "another mini-game paid the day's 250")
  local res = FAKE(1.0, { stars = 250 })
  ck(res and res.fresh and res.medal.key == "gold", "a Fresh Gold")
  ck(T:GuildRep(craft) == rep0, "no reputation past the shared cap: " .. (T:GuildRep(craft) - rep0))
  ck(T:PGUsed("kitchen", "rep", "day") == 0, "the once-a-day Gold reputation is still unused")
  for _, l in ipairs(res.lines or {}) do ck(not tostring(l.text):find("reputation", 1, true), "no reputation line: " .. tostring(l.text)) end
  -- a new day with 30 left of the cap: a Gold pays those 30, once
  _now = _now + 86400
  T:PGRefill("kitchen")
  ck(T:PGRep(220) == 220, "220 paid by another game")
  res = FAKE(1.0, { stars = 250 })
  ck(res and res.medal.key == "gold" and T:GuildRep(craft) - rep0 == 30, "the 30 left: " .. (T:GuildRep(craft) - rep0))
  ck(T:PGUsed("kitchen", "rep", "day") == 1 and T:PGRepLeft() == 0, "used once, the cap full")
''', "shared reputation")


def _text():
    bad = []
    for fn in ("KitchenData.lua", "Kitchen.lua", "UI_Kitchen.lua", "UI_KitchenHub.lua"):
        src = open(os.path.join(ROOT, fn), encoding="utf-8").read()
        for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', src):
            s = m.group(1)
            if "—" in s or ("!" in s and " " in s and not s.startswith("^")):
                bad.append("%s: %s" % (fn, s))
        if "—" in src:
            bad.append(fn + ": an em dash")
    notes = open(os.path.join(ROOT, "notes", "1.7.17", "rushhour.md"), encoding="utf-8").read()
    if "!" in notes or "—" in notes:
        bad.append("notes")
    lines = [l for l in notes.splitlines() if l.strip()]
    if not (lines[0].startswith("**") and 2 <= len(lines) - 1 <= 6 and all(l.startswith("- ") for l in lines[1:])):
        bad.append("notes: a bold heading and 2 to 6 bullets")
    if bad:
        raise AssertionError("rush hour text: " + "; ".join(bad))

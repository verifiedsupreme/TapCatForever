# Deepdelve's set pieces of design 4.3 (1.8.0 flagship mini-game), milestone M7:
# - the collapsed tunnel with an old mine cart: about 1 dive in 8, in any biome, laid on plain rock; one swing
#   (or a blast) tips 10 to 25 blocks of the biome's ore out on its cell, which the cat picks up as it walks in;
#   that ore never moves the best rate (set pieces never inflate the drills, design 5.1)
# - Lokhtos's runner, the Thorium Brotherhood smuggler: about 1 dive in 15, in the lower half of Blackrock
#   Depths; it can't be dug or blasted; a click next to him (or after the cat walks over) brings his offer;
#   10 Dark Iron ore from the pouch for 40 s of oil or 2 bombs, one trade and he is gone; too little ore or
#   standing off says why; walking away closes the offer; the status strip; test boosts
# - on screen: the offer panel over him (its buttons off without the ore), every event's handler, the new
#   tiles in the art script and UD.ATLAS; plain text
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")


def check(seed, load_addon):
    _plan(seed, load_addon)
    _cart(seed, load_addon)
    _smuggler(seed, load_addon)
    _screen(seed, load_addon)
    _text()
    print("deepdelve set pieces section (the old cart and its spilled ore, the best rate, Lokhtos's runner and his "
          "trade, the offer on screen, boosts, art, plain text): all checks passed")


PRELUDE = r'''
  local T = TapCatForever
  local DD, PG, N = T.DD, T.PG, T.DD.N
  local B, BLOCKS = DD.B, DD.BLOCKS
  local fails = {}
  local function ck(c, m) if not c then fails[#fails + 1] = m end end
  local function near(a, b, eps) return math.abs((a or 0) - (b or 0)) <= (eps or 1e-6) end
  local function idx(r, c) return r * 16 + c end
  local function steps(d, n) for _ = 1, n do d:Step(0.05) end end
  T.Print = function() end
  T.db.ui = T.db.ui or {}; T.db.ui.testMode = true
  table.insert(DD.INIT_HOOKS, function(d) d.SpawnMob = function() end end)
  local function dive(seed, lo)
    lo = lo or {}
    lo.oil = lo.oil or 1e4
    lo.pouch = lo.pouch or 40
    local d = DD.NewDive(seed or 4242, lo)
    steps(d, 20)
    d.mobs, d.arriveT = {}, -1e9
    return d
  end
  local function box(d, r0, r1, c0, c1, id)
    for r = r0, r1 do for c = c0, c1 do d:SetCell(r, c, id) end end
  end
  -- an open room (r0..r1, c0..c1) in solid rock, with a floor under it
  local function room(d, r0, r1, c0, c1, rock)
    for r = math.max(0, r0 - 12), math.min(404, r1 + 12) do d:Cell(r, 1) end
    box(d, r0 - 3, r1 + 3, 1, 15, rock)
    box(d, r0, r1, c0, c1, 0)
    for r = r0 - 3, r1 + 3 do for c = 1, 15 do d.carts[idx(r, c)], d.cages[idx(r, c)], d.ladder[idx(r, c)] = nil, nil, nil end end
    for i in pairs(d.liq) do d.liq[i] = nil end
    for i in pairs(d.gas) do d.gas[i] = nil end
    d.liqN, d.pockets = 0, {}
  end
  local function evs(d, n)
    local out = {}
    for _ = 1, n do
      d:Step(0.05)
      for _, e in ipairs(d:PopEvents()) do e.at = d.t; out[#out + 1] = e end
      if d.done then break end
    end
    return out
  end
  local function find(list, kind)
    local r = {}
    for _, e in ipairs(list) do if e.kind == kind then r[#r + 1] = e end end
    return r
  end
  local function darkIron(d)
    local n = 0
    for _, id in ipairs(d.pouch) do if id == B.o_darkiron then n = n + 1 end end
    return n
  end
'''


def _run(lua, body, what):
    r = lua.execute(PRELUDE + body + "\n  return table.concat(fails, '; ')")
    if r:
        raise AssertionError("deepdelve set pieces %s: %s" % (what, r))


def _plan(seed, load_addon):
    lua = load_addon()
    _run(lua, r'''
  -- how often they come, and where
  local carts, smugs, n = 0, 0, 400
  local bios = {}
  for s = 1, n do
    local d = DD.NewDive(9000 + s, { oil = 100 })
    if d.oldcart then
      carts = carts + 1
      local b = DD.BiomeIndex(d.oldcart.r)
      bios[b] = true
      ck(b >= 1 and b <= 9, "an old cart in an open biome: " .. b)
    end
    if d.smuggler then
      smugs = smugs + 1
      local brd = DD.BIOMES[DD.BRD]
      ck(d.smuggler.r >= math.floor((brd.top + brd.bottom) / 2) and d.smuggler.r <= brd.bottom, "the runner in the lower half of Blackrock Depths")
    end
  end
  ck(carts >= n * 0.08 and carts <= n * 0.18, "about 1 dive in 8 has an old cart: " .. carts)
  ck(smugs >= n * 0.03 and smugs <= n * 0.11, "about 1 dive in 15 has the runner: " .. smugs)
  local nb = 0
  for _ in pairs(bios) do nb = nb + 1 end
  ck(nb >= 5, "old carts in many biomes: " .. nb)
  -- laid on plain rock when the mine is made
  local found = { cart = false, smug = false }
  for s = 1, 600 do
    local d = DD.NewDive(9000 + s, { oil = 100 })
    for key, p in pairs({ cart = d.oldcart, smug = d.smuggler }) do
      if p and not found[key] then
        for r = math.max(0, p.r - 12), p.r + 12 do d:Cell(r, 1) end
        ck(p.placed and d:Cell(p.r, p.c) == p.id, key .. " laid in the rock")
        found[key] = true
      end
    end
    if found.cart and found.smug then break end
  end
  ck(found.cart and found.smug, "both were laid")
  -- the ore an old cart holds, by biome
  ck(DD.CartOre(1).key == "o_copper" and DD.CartOre(7).key == "o_darkiron" and DD.CartOre(9).key == "o_elementium", "the biome's ore")
''', "plan")


def _cart(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local base = BASESEED
  -- one swing tips it over: 10 to 25 of the biome's ore on its cell
  local d = dive(base)
  room(d, 120, 120, 2, 12, B.granite)
  box(d, 121, 121, 2, 12, B.granite)
  d:Teleport(120, 4)
  d:SetCell(120, 5, B.oldcart)
  d:Click(5, 120, false)
  local l = evs(d, 30)
  local e = find(l, "oldcart")[1]
  ck(e and e.n >= 10 and e.n <= 25 and e.block == DD.CartOre(4).id, "the cart tips out Iron: " .. tostring(e and e.n))
  local lt = d.loot[idx(120, 5)] or {}
  ck(e and #lt == e.n, "the ore lies on its cell")
  -- the cat walks in and picks it up
  local p0 = #d.pouch
  d:Click(5, 120, false)
  evs(d, 30)
  ck(#d.pouch == p0 + (e and e.n or 0) and not d.loot[idx(120, 5)], "picked up: " .. (#d.pouch - p0))
  -- the cart's ore never moves the drills: the best rate leaves it out
  local res = d:Result()
  local iron = BLOCKS[DD.CartOre(4).id].glim
  ck(res.haulBase <= res.pouchPart + res.safePart - (e and e.n or 0) * iron + 1e-6, "the haul the drills follow leaves the cart's ore out")
  ck(near(res.rate, res.haulBase * d.lo.mult / math.max(2, d.t / 60), 1e-6), "the rate follows that haul")
  ck(res.glim >= (e and e.n or 0) * iron, "the Glimmer still counts it")
  ck(res.carts == 1, "one cart tipped")
  -- a blast tips one too, once
  local d2 = dive(base + 1)
  room(d2, 120, 120, 2, 12, B.granite)
  box(d2, 121, 121, 2, 12, B.granite)
  d2:Teleport(120, 2)
  d2:SetCell(120, 9, B.oldcart)
  d2:Blast(120, 9, 1, "bomb")
  local l2 = {}
  for _, ev in ipairs(d2:PopEvents()) do l2[#l2 + 1] = ev end
  ck(#find(l2, "oldcart") == 1 and #(d2.loot[idx(120, 9)] or {}) >= 10, "a blast tips it over")
  d2:Opened(120, 9, B.oldcart)
  ck(#find(d2:PopEvents(), "oldcart") == 0, "only once")
  -- the status strip names it
  d:SetCell(120, 6, B.oldcart)
  local s = d:Describe(120, 6) or ""
  ck(s:find("Old mine cart", 1, true) and s:find("tips out its ore", 1, true), "the strip: " .. s)
  -- the boost
  T.ddDive = d
  ck(T:TestBoost("dd_oldcart"), "boost dd_oldcart")
  ck(d:Cell(d.cat.r, d.cat.c + 1) == B.oldcart or d:Cell(d.cat.r, d.cat.c - 1) == B.oldcart, "the boost lays a cart")
'''.replace("BASESEED", str(seed % 100000 + 41)), "cart")


def _smuggler(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, r'''
  local base = BASESEED
  local function setup(seedOff, catC)
    local d = dive(base + seedOff)
    room(d, 280, 280, 2, 13, B.blackrock)
    box(d, 281, 281, 2, 13, B.blackrock)
    d:Teleport(280, catC or 4)
    d:SetCell(280, 14, B.smuggler)
    d.smuggler = { r = 280, c = 14, id = B.smuggler, placed = true }
    d.pouch = {}
    d:PopEvents()
    return d
  end
  -- next to him: a click brings his offer, never a dig
  local d = setup(0, 13)
  ck(d:Click(14, 280, false) == true and d.offer == d.smuggler and not d.dig, "a click next to him: the offer")
  local l = d:PopEvents()
  local o = find(l, "smugglerOffer")[1]
  ck(o and o.have == 0 and o.need == 10, "the offer says what he wants")
  -- too little Dark Iron
  for _ = 1, 7 do d.pouch[#d.pouch + 1] = B.o_darkiron end
  ck(not d:Trade("oil") and d.cell[idx(280, 14)] == B.smuggler, "7 is not enough")
  local nt = find(d:PopEvents(), "noTrade")[1]
  ck(nt and nt.why == "ore" and nt.have == 7, "and he says so")
  -- 10 Dark Iron for 40 s of oil; he goes
  for _ = 1, 4 do d.pouch[#d.pouch + 1] = B.o_darkiron end
  d.pouch[#d.pouch + 1] = B.o_thorium
  local oil0 = d.oil
  ck(d:Trade("oil"), "the oil trade")
  ck(near(d.oil, oil0 + 40, 1e-6) and darkIron(d) == 1 and #d.pouch == 2, "40 s of oil for 10 Dark Iron: " .. darkIron(d))
  ck(d.cell[idx(280, 14)] == 0 and d.smuggler.gone == "oil" and not d.offer, "one trade, and he is gone")
  ck(find(d:PopEvents(), "smugglerTrade")[1].choice == "oil", "the trade event")
  ck(not d:Trade("bombs") and not d:SmugglerAt(280, 14), "no second trade")
  ck(d:Result().smuggled == "oil", "the dive remembers it")
  -- 2 bombs
  local d2 = setup(1, 13)
  for _ = 1, 10 do d2.pouch[#d2.pouch + 1] = B.o_darkiron end
  local b0 = d2.bombs or 0
  d2:Click(14, 280, false)
  ck(d2:Trade("bombs") and d2.bombs == b0 + 2 and darkIron(d2) == 0, "2 bombs for 10 Dark Iron")
  ck(not d2:Trade("gold"), "only oil or bombs")
  -- further off: the cat walks over, then he offers
  local d3 = setup(2, 6)
  for _ = 1, 10 do d3.pouch[#d3.pouch + 1] = B.o_darkiron end
  ck(d3:Click(14, 280, false) and d3.goal and d3.goal.kind == "smuggler", "a click from afar: the cat walks over")
  local l3 = evs(d3, 120)
  ck(#find(l3, "smugglerOffer") == 1 and d3.cat.c == 13 and d3.offer, "next to him: the offer")
  -- walking away closes it
  d3:Click(8, 280, false)
  local l4 = evs(d3, 120)
  ck(#find(l4, "smugglerBye") == 1 and not d3.offer, "walking away says no")
  ck(not d3:Trade("oil") and darkIron(d3) == 10, "no trade once closed")
  -- standing off when the trade is asked for
  d3.offer = d3.smuggler
  ck(not d3:Trade("oil") and find(d3:PopEvents(), "noTrade")[1].why == "far", "too far to trade")
  d3.offer = nil
  -- he can't be dug or blasted
  d3:Blast(280, 13, 2, "bomb")
  ck(d3:Cell(280, 14) == B.smuggler, "a blast leaves him be")
  ck(not DD.Diggable(B.smuggler), "he can't be dug")
  -- the light finds him
  local d4 = setup(3, 12)
  d4.smuggler.seen = nil
  local l5 = evs(d4, 10)
  ck(#find(l5, "smugglerFound") == 1, "he waves when the light finds him")
  -- the status strip
  local s = d4:Describe(280, 14) or ""
  ck(s:find("Lokhtos's runner", 1, true) and s:find("10 Dark Iron ore", 1, true) and s:find("you have 0", 1, true), "the strip: " .. s)
  -- the boost: him and the ore next to the cat
  T.ddDive = d4
  ck(T:TestBoost("dd_smuggler"), "boost dd_smuggler")
  ck(darkIron(d4) >= 10, "the boost brings the ore")
'''.replace("BASESEED", str(seed % 100000 + 51)), "smuggler")


def _screen(seed, load_addon):
    # the offer panel and the events, on the dive screen the M7 UI test builds
    hub = open(os.path.join(HERE, "test_deepdelve_hub.py"), encoding="utf-8").read()
    ha = hub.index("  -- geometry: every frame made from here on")
    hb = hub.index("  local function frame(e) _clock = _clock + e; v.scripts.OnUpdate(v, e) end")
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    _run(lua, hub[ha:hb] + r'''
  local function frame(e) _clock = _clock + e; v.scripts.OnUpdate(v, e) end
  ck(U.SelectHubTab("dive"), "select Dive")
  U.HubDive()
  for _ = 1, 40 do frame(0.05) end
  local d = v.d
  ck(d ~= nil, "a dive runs")
  if d then
    local vv = v
    ck(vv.offer ~= nil and not vv.offer:IsShown(), "the offer panel is made with the playfield, hidden")
    for _, b in ipairs({ vv.offer.oil, vv.offer.bombs }) do b.SetEnabled = function(self, on) self.on = on end end
    d.oil, d.oilMax = 1e4, 1e4
    T.ddDive = d
    ck(T:TestBoost("dd_smuggler"), "the boost")
    local c = (d.cat.c <= 14) and d.cat.c + 1 or d.cat.c - 1
    for k = 1, 10 do d.pouch[k] = nil end
    d.pouch = {}
    d:Click(c, d.cat.r, false)
    U.HandleEvents(d:PopEvents())
    for _ = 1, 4 do frame(0.05) end
    ck(vv.offer:IsShown(), "the offer shows")
    ck(vv.offer.oil.on == false and vv.offer.bombs.on == false, "no ore: its buttons are off")
    for _ = 1, 10 do d.pouch[#d.pouch + 1] = B.o_darkiron end
    for _ = 1, 4 do frame(0.05) end
    ck(vv.offer.oil.on == true and vv.offer.bombs.on == true, "with the ore: on")
    ck(vv.offer.sub.text and vv.offer.sub.text:find("you have 10", 1, true), "the line: " .. tostring(vv.offer.sub.text))
    local oil0 = d.oil
    vv.offer.oil.scripts.OnClick(vv.offer.oil)
    for _ = 1, 4 do frame(0.05) end
    ck(d.oil > oil0 + 30 and not vv.offer:IsShown(), "the button trades, and the panel goes")
    -- every event has a handler that runs
    local list = {
      { kind = "oldcart", r = d.cat.r, c = d.cat.c, n = 12, block = B.o_iron }, { kind = "smugglerFound", r = d.cat.r, c = c },
      { kind = "smugglerOffer", r = d.cat.r, c = c, have = 3, need = 10 }, { kind = "smugglerBye", r = d.cat.r, c = c },
      { kind = "smugglerTrade", r = d.cat.r, c = c, choice = "bombs", bombs = 2, oil = 40 }, { kind = "noTrade", why = "ore", have = 3, need = 10 },
      { kind = "noTrade", why = "far" },
    }
    for _, e in ipairs(list) do
      ck(type(U.ON[e.kind]) == "function", "a handler for " .. e.kind)
      local ok, err = pcall(U.HandleEvents, { e })
      ck(ok, e.kind .. ": " .. tostring(err))
    end
    for _ = 1, 10 do frame(0.05) end
    T:TestBoost("dd_oldcart")
    for _ = 1, 10 do frame(0.05) end
  end
''', "screen")
    # the art script and UD.ATLAS list the new tiles in every biome
    art = open(os.path.join(ROOT, "tools", "make_deepdelve_art.py"), encoding="utf-8").read()
    ui = open(os.path.join(ROOT, "UI_Deepdelve.lua"), encoding="utf-8").read()
    for b in range(1, 10):
        m = re.search(r"\n    %d: \[(.*?)\],\n" % b, art, re.S)
        assert m and '("oldcart", 1)' in m.group(1), "the art script's atlas %d has the old cart" % b
        m2 = re.search(r"\[%d\] = \{(.*?)\n(?:  \[|\})" % b, ui, re.S)
        assert m2 and '{ "oldcart", 1 }' in m2.group(1), "UD.ATLAS[%d] has the old cart" % b
        assert ('{ "smuggler", 1 }' in m2.group(1)) == (b == 7), "the runner only in Blackrock Depths' atlas"


def _text():
    for fn in ("DeepdelveSetPieces.lua", "UI_DeepdelveSetPieces.lua"):
        src = open(os.path.join(ROOT, fn), encoding="utf-8").read()
        assert "—" not in src, fn + ": an em dash"
        for s in re.findall(r'"((?:[^"\\]|\\.)*)"', src):
            assert "!" not in s, fn + ": an exclamation mark in " + s

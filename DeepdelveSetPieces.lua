-- TapCatForever: Deepdelve's set pieces of design 4.3 (1.8.0, milestone M7). Frame-free rules added to the
-- dive object, like DeepdelveDeep.lua; UI_DeepdelveSetPieces.lua draws the offer and the events.
--   a collapsed tunnel with an old mine cart (any biome, 1 dive in 8): one swing tips the cart over, and
--     10 to 25 blocks of the biome's ore spill out on its cell, free pouch filler. Like every set piece it
--     never moves the drills: the ore the cat picks up from it is left out of the dive's best rate.
--   a Thorium Brotherhood smuggler, Lokhtos's runner (Blackrock Depths, 1 dive in 15): a friendly Dark Iron
--     dwarf in a rock alcove. Click him (your cat walks over first) and he offers one trade for 10 Dark Iron
--     ore from the pouch: 40 s of lantern oil, or 2 bombs. One click picks, and then he is gone. He can't be
--     dug or blasted.
--   D:SmugglerAt(r, c) -> the smuggler there or nil     D:OfferSmuggler(s)     D:Trade("oil" | "bombs")
--   D:DeclineTrade()     D:DarkIronInPouch() -> n     DD.CartOre(b) -> the ore an old cart holds in biome b
local ADDON, TCF = ...
local floor, min, max, abs = math.floor, math.min, math.max, math.abs

local DD, PG = TCF.DD, TCF.PG
local N = DD.N
local Dive = DD.Dive
local W = DD.W
local B, BLOCKS = DD.B, DD.BLOCKS
local AIR = 0
local function idx(r, c) return r * W + c end
local function num(v, d) v = tonumber(v); if not v or v ~= v or v == math.huge or v == -math.huge then return d end return v end

---------------------------------------------------------------- numbers
N.CART_CHANCE, N.CART_MIN, N.CART_MAX = 0.125, 10, 25
N.SMUG_CHANCE, N.SMUG_ORE, N.SMUG_OIL, N.SMUG_BOMBS = 1 / 15, 10, 40, 2
DD.SMUG_BIOME = DD.BRD
DD.SMUG_NAME = "Lokhtos's runner"

---------------------------------------------------------------- the blocks
DD.Block({ key = "oldcart", name = "Old mine cart", kind = "oldcart", H = 1, glint = "relic", tint = { 0.55, 0.38, 0.22 }, biome = 1,
           tell = "A cart left in a collapsed tunnel. One swing tips out its ore" })
DD.Block({ key = "smuggler", name = DD.SMUG_NAME, kind = "smuggler", H = 1, sealed = true, tile = true, glint = "relic",
           tint = { 0.55, 0.35, 0.3 }, biome = DD.SMUG_BIOME,
           hint = string.format("A Thorium Brotherhood smuggler. Click him for one trade: %d Dark Iron ore for %d s of oil or %d bombs.",
             N.SMUG_ORE, N.SMUG_OIL, N.SMUG_BOMBS) })

-- the ore an old cart holds in biome b: the biome's first common ore with a real material (Copper on top)
function DD.CartOre(b)
  local bio = DD.BIOMES[b] or DD.BIOMES[1]
  for _, o in ipairs(bio.ores or {}) do
    local def = BLOCKS[B[o[1]]]
    if def and def.kind == "ore" and def.mat and not def.rare then return def end
  end
  return BLOCKS[B.o_copper]
end

---------------------------------------------------------------- a new dive: where they go
table.insert(DD.INIT_HOOKS, function(d)
  d.cartSpill, d.cartOre = {}, {}
  local rng = PG.NewRNG(PG.Hash(d.seed, "setpieces"))
  if rng:Next() < N.CART_CHANCE then
    local last = 1
    for b, bio in ipairs(DD.BIOMES) do if not bio.chamber and not bio.later then last = b end end
    local b = rng:Int(1, last)
    local bio = DD.BIOMES[b]
    d.oldcart = { r = rng:Int(bio.top + 3, max(bio.top + 3, bio.bottom - 3)), c = rng:Int(2, W - 2), id = B.oldcart }
  end
  if rng:Next() < N.SMUG_CHANCE then
    local bio = DD.BIOMES[DD.SMUG_BIOME]
    -- the lower half of Blackrock Depths, so the cat has had the chance to dig some Dark Iron first
    local mid = floor((bio.top + bio.bottom) / 2)
    d.smuggler = { r = rng:Int(mid, bio.bottom - 3), c = rng:Int(2, W - 2), id = B.smuggler }
  end
end)

table.insert(DD.GEN_HOOKS, function(d, k, r0, r1)
  for _, p in ipairs({ d.oldcart or false, d.smuggler or false }) do
    if p and not p.placed and p.r >= r0 and p.r <= r1 then DD.LayPiece(d, p) end
  end
end)

---------------------------------------------------------------- the old cart: its ore spills out
local function spill(d, r, c)
  local i = idx(r, c)
  if d.cartSpill[i] then return end
  local ore = DD.CartOre(DD.BiomeIndex(r))
  local n = d.rng:Int(N.CART_MIN, N.CART_MAX)
  d.cartSpill[i] = n
  d.cartOre[ore.id] = (d.cartOre[ore.id] or 0) + n
  for _ = 1, n do d:Drop(r, c, ore.id) end
  d.cartsTipped = (d.cartsTipped or 0) + 1
  d.wver = d.wver + 1
  d:Emit("oldcart", { r = r, c = c, n = n, block = ore.id })
  -- the cat standing there already picks up what fits
  if d.cat.r == r and d.cat.c == c then d:Pickup() end
end

-- Break and Blast both end in Opened, so a blasted cart spills too
local opened = Dive.Opened
function Dive:Opened(r, c, id)
  local def = BLOCKS[id]
  if def and def.kind == "oldcart" and not self.done then spill(self, r, c) end
  if opened then return opened(self, r, c, id) end
end

---------------------------------------------------------------- the smuggler
function Dive:SmugglerAt(r, c)
  local s = self.smuggler
  if s and s.placed and not s.gone and s.r == r and s.c == c and self.cell[idx(r, c)] == s.id then return s end
  return nil
end
function Dive:DarkIronInPouch()
  local n = 0
  for _, id in ipairs(self.pouch) do if id == B.o_darkiron then n = n + 1 end end
  return n
end
local function nextTo(d, s) return abs(s.r - d.cat.r) + abs(s.c - d.cat.c) == 1 end

function Dive:OfferSmuggler(s)
  if self.done or not s or s.gone then return false end
  self.offer = s
  self:Emit("smugglerOffer", { r = s.r, c = s.c, have = self:DarkIronInPouch(), need = N.SMUG_ORE })
  return true
end
function Dive:DeclineTrade()
  if not self.offer then return false end
  local s = self.offer
  self.offer = nil
  self:Emit("smugglerBye", { r = s.r, c = s.c })
  return true
end

-- one trade: 10 Dark Iron ore from the pouch for 40 s of oil, or for 2 bombs; then he goes
function Dive:Trade(choice)
  local s = self.offer
  if self.done or not s or s.gone or (choice ~= "oil" and choice ~= "bombs") then return false end
  if not nextTo(self, s) then self:Emit("noTrade", { why = "far" }); return false end
  local have = self:DarkIronInPouch()
  if have < N.SMUG_ORE then self:Emit("noTrade", { why = "ore", have = have, need = N.SMUG_ORE }); return false end
  local left = N.SMUG_ORE
  for k = #self.pouch, 1, -1 do
    if left <= 0 then break end
    if self.pouch[k] == B.o_darkiron then table.remove(self.pouch, k); left = left - 1 end
  end
  if choice == "oil" then
    self.oil = self.oil + N.SMUG_OIL
    if self.oil > self.oilMax then self.oilMax = self.oil end
  else
    self.bombs = (self.bombs or 0) + N.SMUG_BOMBS
  end
  s.gone, self.offer, self.smuggled = choice, nil, choice
  local i = idx(s.r, s.c)
  self.cell[i] = AIR
  self.hp[i] = nil
  self.wver = self.wver + 1
  self:Emit("smugglerTrade", { r = s.r, c = s.c, choice = choice, oil = N.SMUG_OIL, bombs = N.SMUG_BOMBS, ore = N.SMUG_ORE })
  if self.Opened then self:Opened(s.r, s.c, s.id) end
  return true
end

-- a click on the smuggler: next to him, his offer; further off, the cat walks over first
DD.GOALS = DD.GOALS or {}
DD.GOALS.smuggler = function(d, g)
  local s = d:SmugglerAt(g.r, g.c)
  if s and nextTo(d, s) then d:OfferSmuggler(s) end
  return false
end
local click = Dive.Click
function Dive:Click(c, r, held, queued)
  if not self.done and not self.paused and self.intro <= 0 and not self.act then
    local cc, rr = floor(num(c, -1)), floor(num(r, -1))
    local s = self:SmugglerAt(rr, cc)
    if s then
      if not queued then self.holding = false end
      self.bonk, self.dig = nil, nil
      if nextTo(self, s) then
        self.path, self.goal = nil, nil
        return self:OfferSmuggler(s)
      end
      local path = self:FindPath(function(nr, nc) return abs(nr - rr) + abs(nc - cc) == 1 end)
      if not path then self:Emit("noPath", { r = rr, c = cc }); return false end
      self.path = (#path > 0) and path or nil
      self.goal = { kind = "smuggler", r = rr, c = cc }
      return true
    end
  end
  return click(self, c, r, held, queued)
end

---------------------------------------------------------------- one tick: the light finds him, the cat walks off
local world = Dive.World
function Dive:World(dt)
  world(self, dt)
  if self.done then return end
  local s = self.smuggler
  if s and s.placed and not s.gone and not s.seen and DD.Near(self, s.r) and self:LightAt(s.r, s.c) == "lit" then
    s.seen = true
    self:Emit("smugglerFound", { r = s.r, c = s.c })
  end
  if self.offer and (self.offer.gone or not nextTo(self, self.offer)) then self:DeclineTrade() end
end

---------------------------------------------------------------- the status strip
local describeWorld = Dive.DescribeWorld
function Dive:DescribeWorld(r, c, id, light)
  if light == "lit" and self:SmugglerAt(r, c) then
    return string.format("%s, of the Thorium Brotherhood: %d Dark Iron ore for %d s of oil or %d bombs. Click him (you have %d).",
      DD.SMUG_NAME, N.SMUG_ORE, N.SMUG_OIL, N.SMUG_BOMBS, self:DarkIronInPouch())
  end
  return describeWorld(self, r, c, id, light)
end

---------------------------------------------------------------- what a dive brings home
-- set pieces never move the drills: the cart's ore the cat carried home comes out of the best rate
local result = Dive.Result
function Dive:Result()
  local res = result(self)
  res.smuggled = self.smuggled
  res.carts = self.cartsTipped or 0
  local adj = 0
  if next(self.cartOre or {}) then
    local have = {}
    for _, id in ipairs(self.pouch) do have[id] = (have[id] or 0) + (res.koFactor or 1) end
    for _, id in ipairs(self.sent) do have[id] = (have[id] or 0) + 1 end
    for id, n in pairs(self.cartOre) do adj = adj + min(n, have[id] or 0) * (BLOCKS[id].glim or 0) end
  end
  if adj > 0 then
    res.haulBase = max(0, res.haulBase - adj)
    res.rate = res.haulBase * self.lo.mult / max(2, self.t / 60)
  end
  return res
end

---------------------------------------------------------------- test boosts
local function running() local d = TCF.ddDive; return (d and not d.done) and d or nil end
local function besideCat(d)
  local cat = d.cat
  return cat.r, (cat.c <= W - 2) and cat.c + 1 or cat.c - 1
end
DD.SETPIECE_BOOSTS = {
  { "dd_oldcart", "Dive: an old mine cart next to your cat", function(self)
      local d = running()
      if not d then return false end
      local r, c = besideCat(d)
      d:SetCell(r, c, B.oldcart)
      d.wver = d.wver + 1
    end },
  { "dd_smuggler", "Dive: Lokhtos's runner next to your cat, and 10 Dark Iron ore in the pouch", function(self)
      local d = running()
      if not d then return false end
      local r, c = besideCat(d)
      d:SetCell(r, c, B.smuggler)
      d.smuggler = { r = r, c = c, id = B.smuggler, placed = true }
      for _ = 1, N.SMUG_ORE do d.pouch[#d.pouch + 1] = B.o_darkiron end
      d.lo.pouch = max(d.lo.pouch, #d.pouch)
      d.wver = d.wver + 1
    end },
}
if TCF.RegisterTestBoost then
  for _, b in ipairs(DD.SETPIECE_BOOSTS) do TCF.RegisterTestBoost("Deepdelve", b[1], b[2], b[3], b[4] and { all = true } or nil) end
end

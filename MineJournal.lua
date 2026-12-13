-- TapCatForever: the Claim Journal (1.9.0, the endless mine, build steps 7 and 9; notes/1.9.0/mine_v2_proposal.md sections
-- 4.1 and 4.3, approved_v2.md). Frame-free, like Mine.lua: UI_MineJournal.lua draws what this file decides.
--   Curios     one in 4 chunks of 5 (MN.CURIO_CHUNKS), in a cell fixed by the seed (so nothing can be rerolled or farmed): its set and
--              piece come from the chunk's hash, the cell from its rock (a Relic lies beside ore or a seam when the chunk
--              has such a cell, a Lore piece beside a cave). The curio belongs to the place of the layer its cell is in
--              (MN.JOURNAL_PLACES: the nine named layers and the five Deep themes); a Deep from the second time round
--              gives its theme's curios in a finish (Gilded, Frosted, Ember, then again with a numeral), each a page of
--              its own. Dig the block as usual: the curio goes into the Journal. One the Journal has already is an Old
--              Curio in the digging cat's Bag (the Mason's Bench makes display cases of them). No opening step, timer or
--              mini-game, and no TapCoins anywhere here.
--   Sets       three sets of 4 a page (Fossils, Relics, Lore: 2 common, 1 uncommon, 1 rare, found 75%, 20% and 5% of the
--              time). A page's first full set puts a shelf in the camp's Curio Cabinet, its second a decor piece (the
--              place's Curio Stand), its third a pick finish.
--   Wonders    one big find a layer (the named ones and every Deep), w x h cells of rock near the mouth's columns, fixed
--              by the seed. Dig its last cell and it goes into the Journal and stands in the camp as decor.
--   Lore pages every sideways landmark (MN.SideLandmark, every 512 columns of every layer) is one of its place's three
--              kinds, and its chest holds that kind's Lore page the first time one is opened.
--   Claim Log  plain lines from your own finds ("Day 47. Your Mage cat broke into the Magma Halls."), the last 300.
--   Welcome    after 7 or more server days away, the mine screen opens with a card: where the cat is, what is next.
-- Saved in db.mine.journal (account-wide, like the mine): found[curio key], wonders[layer], pages[lore key] (each
-- "class|row|layer|day": who found it and where), done[page] (its full sets in the order they were finished), log,
-- dups, day0 (the claim's first day), seen (the last day the mine was opened).
--   MN.JournalPlaceOf(L) -> place, finish    MN.Curio(p, s, n, f)    MN.CurioAt(world, r, c) -> set, piece
--   MN.Wonder(world, L)    MN.WonderAt(world, r, c)    MN.SetFound(sv, p, s, f)    MN.WelcomeLines(T, sv, m)
local ADDON, TCF = ...
local MN = TCF.MINE
local floor, min, max = math.floor, math.min, math.max
local CH = MN.CHUNK
local BLOCKS, B = MN.BLOCKS, MN.B
local PLACES = MN.JOURNAL_PLACES
local NP = #PLACES
local NAMED = MN.NAMED
MN.CURIO_COUNT = NP * 12          -- 168
MN.CURIO_ODDS = { 0.75, 0.95 }    -- a curio is common under 0.75, uncommon under 0.95, else rare
-- (V7 balance) the share of chunks that hold a curio: with one in every chunk the bot dug one every 2.5 minutes after the
-- Shadowforge Pick (quick digging in old layers for the Forge Stars), over the proposal's 3 to 5; 4 in 5 chunks give
-- about one every 3 to 5 minutes all the way (tools/mine_sim.py)
MN.CURIO_CHUNKS = 0.8
MN.LOG_MAX = 300
MN.WELCOME_DAYS = 7
MN.WONDER_COLS = 96               -- a Wonder lies within this many columns of the mouth
MN.WONDER_TRIES = 32

---------------------------------------------------------------- places, pages and curios
-- the place of layer L and the finish its curios come in (0: none, 1 Gilded, 2 Frosted, 3 Ember, 4 Gilded again ...)
function MN.JournalPlaceOf(L)
  L = tonumber(L)
  if not L then return nil end
  if L <= NAMED then return max(1, floor(L)), 0 end
  local lay = MN.Layer(L)
  if not (lay and lay.theme) then return nil end
  return NAMED + lay.theme, lay.round - 1
end
-- finish f: its name ("Gilded", from the fourth on "Gilded" with a numeral after the curio's name) and tint
function MN.JournalFinish(f)
  f = floor(tonumber(f) or 0)
  if f < 1 then return nil end
  local base = MN.JOURNAL_FINISHES[(f - 1) % #MN.JOURNAL_FINISHES + 1]
  return base.name, base.tint, MN.Numeral(floor((f - 1) / #MN.JOURNAL_FINISHES) + 1)
end
function MN.CurioKey(p, s, n, f)
  if f and f > 0 then return p .. "." .. s .. "." .. n .. "." .. f end
  return p .. "." .. s .. "." .. n
end
function MN.PageKey(p, f)
  if f and f > 0 then return p .. "." .. f end
  return tostring(p)
end
-- (key) -> p, s, n, f
function MN.CurioOfKey(key)
  if type(key) ~= "string" then return nil end
  local p, s, n, f = key:match("^(%d+)%.(%d)%.(%d)%.?(%d*)$")
  p, s, n, f = tonumber(p), tonumber(s), tonumber(n), tonumber(f) or 0
  if not p or p < 1 or p > NP or s < 1 or s > 3 or n < 1 or n > 4 or f < 0 or (f > 0 and p <= NAMED) then return nil end
  return p, s, n, f
end
function MN.PageOfKey(key)
  if type(key) ~= "string" then return nil end
  local p, f = key:match("^(%d+)%.?(%d*)$")
  p, f = tonumber(p), tonumber(f) or 0
  if not p or p < 1 or p > NP or (f > 0 and p <= NAMED) then return nil end
  return p, f
end
-- a place's name ("the Flooded Deadmines" in a sentence is MN.PlaceInText)
function MN.PlaceName(p)
  local pl = PLACES[p]
  if not pl then return "" end
  if pl.layer then return MN.LAYERS[pl.layer].name end
  return MN.DEEP_THEMES[pl.theme].name
end
function MN.PlaceShort(p)
  local pl = PLACES[p]
  if not pl then return "" end
  if pl.layer then return MN.LAYERS[pl.layer].short end
  return MN.DEEP_THEMES[pl.theme].name
end
function MN.PlaceInText(p)
  local pl = PLACES[p]
  if not pl then return "" end
  if pl.layer then return MN.LayerInText(pl.layer) end
  return "the " .. MN.DEEP_THEMES[pl.theme].name
end
-- a page's title: "Silver Stream Mine", "Obsidian Deeps", "Obsidian Deeps II, Gilded"
function MN.PageTitle(p, f)
  if not f or f < 1 then return MN.PlaceName(p) end
  local fname = MN.JournalFinish(f)
  return MN.PlaceName(p) .. MN.Numeral(f + 1) .. ", " .. fname
end
local curioCache, curioN = {}, 0
-- curio n of set s of place p, in finish f: { key, name, line, rarity, icon, p, s, n, f, tint }
function MN.Curio(p, s, n, f)
  f = f or 0
  local pl = PLACES[p]
  if not pl or s < 1 or s > 3 or n < 1 or n > 4 then return nil end
  local key = MN.CurioKey(p, s, n, f)
  local c = curioCache[key]
  if c then return c end
  if curioN >= 1024 then curioCache, curioN = {}, 0 end
  local row = pl.curios[(s - 1) * 4 + n]
  local name, tint = row[1], nil
  if f > 0 then
    local fname, ftint, num = MN.JournalFinish(f)
    name, tint = fname .. " " .. row[1] .. num, ftint
  end
  c = { key = key, name = name, base = row[1], line = row[6], rarity = MN.JOURNAL_RARITY[n], icon = (p - 1) * 12 + (s - 1) * 4 + n - 1,
    p = p, s = s, n = n, f = f, tint = tint }
  curioCache[key] = c
  curioN = curioN + 1
  return c
end
-- where an unfound curio turns up (true of how they are placed: MN.ChunkCurio)
function MN.CurioHint(p, s, n, f)
  local where = MN.PlaceInText(p)
  if f and f > 0 then where = where .. MN.Numeral(f + 1) end
  local how = s == 1 and "Fossils turn up anywhere in the rock of %s." or s == 2 and "Relics are often found beside ore and seams in %s."
    or "Lore pieces are often found beside caves in %s."
  local odds = n <= 2 and "A common find." or n == 3 and "An uncommon find: about 1 curio in 5 is uncommon." or "A rare find: about 1 curio in 20 is rare."
  return string.format(how, where) .. " " .. odds
end

---------------------------------------------------------------- the curio in a chunk (fixed by the seed)
local function plain(id) local d = BLOCKS[id]; return d ~= nil and d.kind == "rock" and id ~= B.grass end
local NEAR_ORE = { ore = true, seam = true, gem = true }
local function near(cells, i, s)
  if s == 1 then return true end
  local x = i % CH
  for d = 1, 4 do
    local j = (d == 1 and i - CH) or (d == 2 and i + CH) or (d == 3 and x > 0 and i - 1) or (d == 4 and x < CH - 1 and i + 1) or -1
    if j >= 0 and j < CH * CH then
      local id = cells[j]
      if s == 2 then
        local dd = BLOCKS[id]
        if dd and NEAR_ORE[dd.kind] then return true end
      elseif id == 0 or id == B.water or id == B.lava then return true end
    end
  end
  return false
end
-- the Wonders whose cells the chunk's rows can hold (filled for a chunk at a time, reused)
local WL = {}
-- chunk (cx, cy)'s curio: its cell index (-1: none), set and piece. Worked out once a chunk table and kept on it (MineGen's
-- World:Chunk clears it when the table is made again for another chunk).
function MN.ChunkCurio(world, cx, cy)
  local ch = world:Chunk(cx, cy)
  local cur = ch.curio
  if cur then return cur, ch.curioS, ch.curioN end
  local r0, c0 = cy * CH, cx * CH
  if r0 + CH - 1 < 1 then ch.curio = -1; return -1 end
  local h = MN.Hash(world.seed, "curio", cx, cy)
  if (floor(h / 1536000) % 100) >= MN.CURIO_CHUNKS * 100 then ch.curio = -1; return -1 end
  local s = h % 3 + 1
  local roll = (floor(h / 3) % 1000) / 1000
  local n = roll < MN.CURIO_ODDS[1] and (1 + floor(h / 3000) % 2) or roll < MN.CURIO_ODDS[2] and 3 or 4
  local start = floor(h / 6000) % (CH * CH)
  local nw = 0
  for L = MN.LayerOfRow(max(0, r0)) - 1, MN.LayerOfRow(r0 + CH - 1) + 1 do
    local W = L >= 1 and MN.Wonder(world, L)
    if W and W.r <= r0 + CH - 1 and W.r + W.h - 1 >= r0 and W.c <= c0 + CH - 1 and W.c + W.w - 1 >= c0 then nw = nw + 1; WL[nw] = W end
  end
  ch = world:Chunk(cx, cy)
  local cells = ch.cells
  local pick = -1
  for pass = 1, 2 do
    for k = 0, CH * CH - 1 do
      local i = (start + k) % (CH * CH)
      local r = r0 + floor(i / CH)
      if r >= 1 and plain(cells[i]) and (pass == 2 or near(cells, i, s)) then
        local c = c0 + i % CH
        local inW = false
        for w = 1, nw do
          local W = WL[w]
          if r >= W.r and r < W.r + W.h and c >= W.c and c < W.c + W.w then inW = true end
        end
        if not inW then pick = i; break end
      end
    end
    if pick >= 0 then break end
  end
  for w = 1, nw do WL[w] = nil end
  ch.curio, ch.curioS, ch.curioN = pick, s, n
  return pick, s, n
end
-- the curio buried in cell (r, c) of the world (nothing dug counts here): set, piece; nil for none
function MN.CurioAt(world, r, c)
  if r < 1 then return nil end
  local cx, cy = floor(c / CH), floor(r / CH)
  local i, s, n = MN.ChunkCurio(world, cx, cy)
  if i >= 0 and i == (r - cy * CH) * CH + (c - cx * CH) then return s, n end
  return nil
end

---------------------------------------------------------------- Wonders (one a layer, fixed by the seed)
local WONDER_KINDS = { rock = true, ore = true, seam = true, gem = true }
-- layer L's Wonder in this world: { L, p, f, r, c, w, h, name, n, cr = {}, cc = {} (its cells) } (kept on the world)
function MN.Wonder(world, L)
  L = floor(tonumber(L) or 0)
  local cache = world.wonders
  if not cache then cache = {}; world.wonders = cache; world.nWonders = 0 end
  local W = cache[L]
  if W ~= nil then return W or nil end
  local p, f = MN.JournalPlaceOf(L)
  local lay = MN.Layer(L)
  if not p or not lay then cache[L] = false; return nil end
  if world.nWonders >= 256 then cache = {}; world.wonders = cache; world.nWonders = 0 end
  local def = PLACES[p].wonder
  local w, h = def[2], def[3]
  local top = lay.top + (lay.waveDown and 7 or 6)
  local bottom = max(top, lay.bottom - 6 - h + 1)
  local r, c
  local cols = 2 * MN.WONDER_COLS - w
  for t = 0, MN.WONDER_TRIES - 1 do
    local hh = MN.Hash(world.seed, "wonder", L, t)
    r = top + hh % (bottom - top + 1)
    c = -MN.WONDER_COLS + floor(hh / 97) % cols
    local ok = true
    for dr = -1, h do
      for dc = -1, w do
        local rr, cc = r + dr, c + dc
        if MN.LandmarkAt(rr, cc) then ok = false
        elseif dr >= 0 and dr < h and dc >= 0 and dc < w then
          local id = world:Base(rr, cc)
          local d = BLOCKS[id]
          if not (d and WONDER_KINDS[d.kind]) or id == B.grass then ok = false end
        end
        if not ok then break end
      end
      if not ok then break end
    end
    if ok then break end
  end
  local name = def[1]
  if f > 0 then
    local fname, _, num = MN.JournalFinish(f)
    name = fname .. " " .. def[1] .. num
  end
  W = { L = L, p = p, f = f, r = r, c = c, w = w, h = h, name = name, base = def[1], line = def[4], cr = {}, cc = {}, n = 0 }
  for dr = 0, h - 1 do
    for dc = 0, w - 1 do
      local d = BLOCKS[world:Base(r + dr, c + dc)]
      if d and WONDER_KINDS[d.kind] then W.n = W.n + 1; W.cr[W.n], W.cc[W.n] = r + dr, c + dc end
    end
  end
  cache[L] = W
  world.nWonders = world.nWonders + 1
  return W
end
-- the Wonder whose cells hold (r, c), if any
function MN.WonderAt(world, r, c)
  if r < 1 then return nil end
  local L = MN.LayerOfRow(r)
  local W = MN.Wonder(world, L)
  if W and r >= W.r and r < W.r + W.h and c >= W.c and c < W.c + W.w then return W end
  return nil
end
-- how many of a Wonder's cells are still to dig in this claim
function MN.WonderLeft(claim, W)
  local n = 0
  for k = 1, W.n do if not claim:Dug(W.cr[k], W.cc[k]) then n = n + 1 end end
  return n
end

---------------------------------------------------------------- the save
function MN.ServerDay()
  local t = (GetServerTime and GetServerTime()) or (time and time()) or 0
  return floor(t / 86400)
end
function MN.JournalDefaults(sv)
  sv.journal = { found = {}, wonders = {}, pages = {}, done = {}, log = {}, dups = 0, day0 = MN.ServerDay() }
end
local function stampOk(v) return type(v) == "string" and v:match("^%u+|%-?%d+|%d+|%-?%d+$") ~= nil end
function MN.JournalRepair(sv)
  local J = type(sv.journal) == "table" and sv.journal or {}
  sv.journal = J
  for _, k in ipairs({ "found", "wonders", "pages", "done", "log" }) do if type(J[k]) ~= "table" then J[k] = {} end end
  for key, v in pairs(J.found) do if not MN.CurioOfKey(key) or not stampOk(v) then J.found[key] = nil end end
  for L, v in pairs(J.wonders) do
    if type(L) ~= "number" or L ~= floor(L) or not MN.Layer(L) or not stampOk(v) then J.wonders[L] = nil end
  end
  for key, v in pairs(J.pages) do
    local p, i
    if type(key) == "string" then p, i = key:match("^(%d+)%.(%d)$") end
    p, i = tonumber(p), tonumber(i)
    if not p or p < 1 or p > NP or i < 1 or i > 3 or not stampOk(v) then J.pages[key] = nil end
  end
  for key, v in pairs(J.done) do
    local ok = MN.PageOfKey(key) and type(v) == "string" and v:match("^[123]+$") and #v <= 3
    if ok then
      local seen = {}
      for k = 1, #v do local ch = v:sub(k, k); if seen[ch] then ok = false end; seen[ch] = true end
    end
    if not ok then J.done[key] = nil end
  end
  local log, n = J.log, 0
  for i = 1, #log do
    if type(log[i]) == "string" and log[i]:match("^%d+|.+$") then n = n + 1; log[n] = log[i] end
  end
  for i = #log, n + 1, -1 do log[i] = nil end
  for k in pairs(log) do if type(k) ~= "number" or k > n then log[k] = nil end end
  -- (v2, step 7 review) an over-long log keeps its last lines, moved down in one pass
  if n > MN.LOG_MAX then
    local cut = n - MN.LOG_MAX
    for i = 1, MN.LOG_MAX do log[i] = log[i + cut] end
    for i = n, MN.LOG_MAX + 1, -1 do log[i] = nil end
  end
  J.dups = max(0, floor(tonumber(J.dups) or 0))
  local d0 = tonumber(J.day0)
  J.day0 = (d0 and d0 == d0) and floor(d0) or MN.ServerDay()
  local seen = tonumber(J.seen)
  J.seen = (seen and seen == seen) and floor(seen) or nil
  if type(sv.finish) == "string" and not MN.JournalFinishOk(sv, sv.finish) then sv.finish = nil end
end
local function J(sv) return sv.journal end
-- the claim's day (1 the first day the Journal was kept)
function MN.ClaimDay(sv)
  local d0 = sv.journal and sv.journal.day0 or MN.ServerDay()
  return max(1, MN.ServerDay() - d0 + 1)
end
local function catName(cls)
  local cl = TCF.CLASS_BY_KEY and TCF.CLASS_BY_KEY[cls]
  return "Your " .. (cl and cl.name or "") .. " cat"
end
MN.CatName = catName
-- "class|row|layer|day"
local function stamp(T, sv, r, L)
  return string.format("%s|%d|%d|%d", tostring(T.db and T.db.class or "CAT"):upper():gsub("[^%u]", ""), floor(r), floor(L), MN.ClaimDay(sv))
end
-- (stamp) -> who ("Your Mage cat"), row, layer, day
function MN.StampParts(v)
  if type(v) ~= "string" then return nil end
  local cls, r, L, d = v:match("^(%u+)|(%-?%d+)|(%d+)|(%-?%d+)$")
  if not cls then return nil end
  return catName(cls), tonumber(r), tonumber(L), tonumber(d), cls
end
-- "found by your Mage cat, row 470, in the Crystal Hollows, on day 12"
function MN.FoundLine(v)
  local who, r, L, d = MN.StampParts(v)
  if not who then return nil end
  return string.format("Found by %s, row %s, in %s, on day %d.", who:gsub("^Your", "your"), TCF.Commas(r), MN.LayerInText(L), d)
end
-- a line in the Claim Log ("Day 47. Your Mage cat broke into the Magma Halls.")
function MN.JournalLog(sv, text)
  local log = J(sv).log
  log[#log + 1] = MN.ClaimDay(sv) .. "|" .. text
  while #log > MN.LOG_MAX do table.remove(log, 1) end
end
function MN.LogLine(entry)
  local d, text = tostring(entry):match("^(%d+)|(.+)$")
  return d and ("Day " .. d .. ". " .. text) or tostring(entry)
end

---------------------------------------------------------------- counting
function MN.CuriosFound(sv, p, f)
  local found = J(sv).found
  local n = 0
  for s = 1, 3 do for k = 1, 4 do if found[MN.CurioKey(p, s, k, f)] then n = n + 1 end end end
  return n
end
function MN.SetFound(sv, p, s, f)
  local found = J(sv).found
  local n = 0
  for k = 1, 4 do if found[MN.CurioKey(p, s, k, f)] then n = n + 1 end end
  return n
end
-- the base Journal's curios (the 14 places, no finish): found, of 168
function MN.JournalCount(sv)
  local n = 0
  for key in pairs(J(sv).found) do if not key:find("^%d+%.%d%.%d%.") then n = n + 1 end end
  return n, MN.CURIO_COUNT
end
-- the finish pages the account can find curios for: one for each time round a theme the account has reached
function MN.FinishPages(sv, out)
  local n = 0
  local seen = {}
  for L, on in pairs(sv.reached) do
    if on and type(L) == "number" and L > NAMED then
      local p, f = MN.JournalPlaceOf(L)
      if p and f > 0 then
        local k = p * 4096 + f
        if not seen[k] then seen[k] = true; n = n + 1; out[n] = MN.PageKey(p, f) end
      end
    end
  end
  for key in pairs(J(sv).done) do
    local p, f = MN.PageOfKey(key)
    if p and f > 0 and not seen[p * 4096 + f] then seen[p * 4096 + f] = true; n = n + 1; out[n] = key end
  end
  for i = #out, n + 1, -1 do out[i] = nil end
  table.sort(out, function(a, b)
    local pa, fa = MN.PageOfKey(a)
    local pb, fb = MN.PageOfKey(b)
    if fa ~= fb then return fa < fb end
    return pa < pb
  end)
  return n
end
-- the Wonders: found, of the named layers' 9 and the Deeps reached
function MN.WonderCount(sv)
  local n, deeps = 0, 0
  for _ in pairs(J(sv).wonders) do n = n + 1 end
  for L, on in pairs(sv.reached) do if on and type(L) == "number" and L > NAMED then deeps = deeps + 1 end end
  return n, NAMED + deeps
end
function MN.LorePageCount(sv)
  local n = 0
  for _ in pairs(J(sv).pages) do n = n + 1 end
  return n, NP * 3
end
-- a page's full sets in order ("213": Lore, then Fossils, then Relics)
function MN.PageDone(sv, p, f) return J(sv).done[MN.PageKey(p, f)] or "" end
-- the Curio Cabinet's shelves: pages with a full set (fills out with page keys, in the order of the places)
local PAGE_KEY = {}
for p = 1, NP do PAGE_KEY[p] = tostring(p) end
local EXTRA_PAGES = {}
function MN.CabinetShelves(sv, out)
  local n = 0
  local done = J(sv).done
  for p = 1, NP do
    if done[PAGE_KEY[p]] then n = n + 1; out[n] = PAGE_KEY[p] end
  end
  -- (the finish pages, sorted; the camp asks this as the view moves, so nothing new is made)
  local ne = 0
  for key in pairs(done) do if key:find(".", 1, true) then ne = ne + 1; EXTRA_PAGES[ne] = key end end
  for i = #EXTRA_PAGES, ne + 1, -1 do EXTRA_PAGES[i] = nil end
  if ne > 1 then table.sort(EXTRA_PAGES) end
  for i = 1, ne do n = n + 1; out[n] = EXTRA_PAGES[i] end
  for i = #out, n + 1, -1 do out[i] = nil end
  return n
end

---------------------------------------------------------------- decor from the Journal (a page's stand, a Wonder)
-- "jd:<page>": the place's Curio Stand, with its rare Relic on it (a page's second full set); "wd:<layer>": a Wonder.
-- Made the first time anything asks (MN.DECOR_BY_KEY), one of a kind, never made at a station.
local jdecor, jdecorN = {}, 0
local function journalDecor(key)
  if type(key) ~= "string" then return nil end
  local d = jdecor[key]
  if d then return d end
  local pk = key:match("^jd:(.+)$")
  local L = tonumber(key:match("^wd:(%d+)$") or "")
  if pk then
    local p, f = MN.PageOfKey(pk)
    if not p then return nil end
    local name = PLACES[p].decor
    local tint
    if f > 0 then
      local fname, ftint, num = MN.JournalFinish(f)
      name, tint = fname .. " " .. name .. num, ftint
    end
    d = { key = key, name = name, journal = true, page = pk, icon = (p - 1) * 12 + 7, tint = tint, max = 1, art = "slot" }
  elseif L then
    local p, f = MN.JournalPlaceOf(L)
    if not p or not MN.Layer(L) then return nil end
    local def = PLACES[p].wonder
    local name, tint = def[1], nil
    if f > 0 then
      local fname, ftint, num = MN.JournalFinish(f)
      name, tint = fname .. " " .. def[1] .. num, ftint
    end
    d = { key = key, name = name, wonder = p, layer = L, w = def[2], h = def[3], tint = tint, max = 1, art = "slot" }
  else
    return nil
  end
  if jdecorN >= 512 then jdecor, jdecorN = {}, 0 end
  jdecor[key] = d
  jdecorN = jdecorN + 1
  return d
end
MN.JournalDecor = journalDecor
setmetatable(MN.DECOR_BY_KEY, { __index = function(_, key) return journalDecor(key) end })
-- the Journal decor this camp has, in a fixed order (fills out, returns the count)
function MN.JournalDecorOwned(sv, out)
  local n = 0
  for key, have in pairs(type(sv.decor) == "table" and sv.decor or {}) do
    if have and have > 0 and journalDecor(key) then n = n + 1; out[n] = key end
  end
  for i = #out, n + 1, -1 do out[i] = nil end
  table.sort(out)
  return n
end

---------------------------------------------------------------- pick finishes from the Journal (a page's third full set)
local jfin = {}
function MN.JournalFinishDef(key)
  local d = jfin[key]
  if d then return d end
  local pk = type(key) == "string" and key:match("^j:(.+)$")
  local p, f = MN.PageOfKey(pk)
  if not p then return nil end
  local fin = PLACES[p].finish
  local name, edge, head, glow = fin[1], fin[2], fin[4], 0.7
  if f > 0 then
    -- a Gilded, Frosted or Ember page's finish: the place's look in the round's tint (the head in it, the edge halfway)
    local fname, tint, num = MN.JournalFinish(f)
    name = fname .. " " .. fin[1] .. num
    edge = { (edge[1] + tint[1]) / 2, (edge[2] + tint[2]) / 2, (edge[3] + tint[3]) / 2 }
    head = head and { (head[1] + tint[1] * 2) / 3, (head[2] + tint[2] * 2) / 3, (head[3] + tint[3] * 2) / 3 } or tint
    glow = min(1, 0.7 + 0.1 * floor((f - 1) / #MN.JOURNAL_FINISHES + 1))
  end
  d = { key = key, page = pk, name = name, edge = edge, mark = fin[3], markCol = edge, head = head, round = 1, glow = glow, journal = true }
  jfin[key] = d
  return d
end
-- the page's finish key is unlocked in this save
function MN.JournalFinishOk(sv, key)
  local pk = type(key) == "string" and key:match("^j:(.+)$")
  if not pk or not MN.PageOfKey(pk) then return false end
  local done = type(sv.journal) == "table" and type(sv.journal.done) == "table" and sv.journal.done[pk]
  return type(done) == "string" and #done >= 3
end
-- the Journal finishes unlocked, in order of the places (fills out)
function MN.JournalFinishes(sv, out)
  local n = 0
  local done = type(sv.journal) == "table" and sv.journal.done or {}
  local keys = {}
  for pk, v in pairs(done) do if type(v) == "string" and #v >= 3 then keys[#keys + 1] = pk end end
  table.sort(keys, function(a, b)
    local pa, fa = MN.PageOfKey(a)
    local pb, fb = MN.PageOfKey(b)
    if fa ~= fb then return fa < fb end
    return pa < pb
  end)
  for _, pk in ipairs(keys) do n = n + 1; out[n] = "j:" .. pk end
  for i = #out, n + 1, -1 do out[i] = nil end
  return n
end

---------------------------------------------------------------- finding things (the miner)
local Miner = MN.Miner
-- a page's set just came full: its reward, in the order the page's sets were finished
function MN.SetComplete(T, sv, p, s, f, m)
  local pk = MN.PageKey(p, f)
  local done = J(sv).done
  local cur = done[pk] or ""
  if cur:find(tostring(s), 1, true) then return nil end
  cur = cur .. s
  done[pk] = cur
  local order = #cur
  -- (final review) "Lore pieces", so the third set reads "The Titan Vaults Lore pieces are complete."
  local setName = MN.PageTitle(p, f) .. " " .. MN.JOURNAL_SET_MANY[s]
  local say
  if order == 1 then
    say = string.format("The %s are complete. A shelf goes up in your camp's Curio Cabinet with all four on it.", setName)
  elseif order == 2 then
    local key = "jd:" .. pk
    local d = journalDecor(key)
    sv.decor[key] = 1
    local slot = T.MinePlaceDecor and T:MinePlaceDecor(key)
    say = string.format("The %s are complete. Your camp gets the %s%s.", setName, d.name,
      slot and ", set out by the tent" or ". Place it from the Decor tab when a slot is free")
  else
    local fk = "j:" .. pk
    local fd = MN.JournalFinishDef(fk)
    if not sv.finish then sv.finish = fk end
    say = string.format("The %s are complete. Your pick can wear a new finish: %s. Choose it on the Pick Ladder.", setName, fd.name)
  end
  MN.JournalLog(sv, "The " .. setName .. " are complete.")
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
  if T.Print then T:Print(say, true) end
  if m then m:Emit("jset", m.r, m.c, pk, s, order) end
  return order
end
function Miner:CurioFound(r, c, s, n)
  local sv, T = self.sv, self.T
  local L = self.claim:LayerAt(r, c)
  local p, f = MN.JournalPlaceOf(L)
  if not p then return end
  local cur = MN.Curio(p, s, n, f)
  local Jn = J(sv)
  if Jn.found[cur.key] then
    Jn.dups = Jn.dups + 1
    self:Emit("curio", r, c, cur.key, true)
    self:Give("mn_oldcurio", 1, r, c)
    if T.Print then T:Print(string.format("Your cat dug up a %s again. Your Journal has one, so it goes into the Bag as an Old Curio.", cur.name)) end
    return
  end
  local first = next(Jn.found) == nil
  Jn.found[cur.key] = stamp(T, sv, r, L)
  self:Emit("curio", r, c, cur.key, false)
  local have = MN.SetFound(sv, p, s, f)
  if T.Print then
    T:Print(string.format("Claim Journal: %s (%s %s, %d of 4).", cur.name, MN.PageTitle(p, f), MN.JOURNAL_SETS[s], have), n == 4 or nil)
  end
  if first then MN.JournalLog(sv, string.format("%s dug up the first curio of the claim: the %s.", catName(T.db.class), cur.name)) end
  if n == 4 then MN.JournalLog(sv, string.format("%s dug up a rare curio: the %s.", catName(T.db.class), cur.name)) end
  if have >= 4 then MN.SetComplete(T, sv, p, s, f, self) end
  if T.PlaySound then T:PlaySound(n == 4 and "rare" or "loot") end
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
end
function Miner:WonderFound(W)
  local sv, T = self.sv, self.T
  local Jn = J(sv)
  if Jn.wonders[W.L] then return end
  Jn.wonders[W.L] = stamp(T, sv, W.r, W.L)
  local key = "wd:" .. W.L
  sv.decor[key] = 1
  local slot = T.MinePlaceDecor and T:MinePlaceDecor(key)
  self:Emit("wonder", W.r, W.c, W.L)
  MN.JournalLog(sv, string.format("%s uncovered the %s in %s.", catName(T.db.class), W.name, MN.LayerInText(W.L)))
  if T.Print then
    T:Print(string.format("A Wonder: the %s. It goes into your Claim Journal and stands in your camp%s.", W.name,
      slot and "" or " once a decor slot is free"), true)
  end
  if T.PlaySound then T:PlaySound("rare") end
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
end
-- a block was dug (not a filled cell): its curio, and the Wonder it is part of
function Miner:JournalDig(r, c)
  if type(self.sv.journal) ~= "table" then MN.JournalDefaults(self.sv) end
  local world = self.claim.world
  local s, n = MN.CurioAt(world, r, c)
  if s then self:CurioFound(r, c, s, n) end
  local W = MN.WonderAt(world, r, c)
  if W and not J(self.sv).wonders[W.L] and MN.WonderLeft(self.claim, W) == 0 then self:WonderFound(W) end
  local Jn = J(self.sv)
  local today = MN.ServerDay()
  if Jn.seen ~= today then Jn.seen = today end
end
local break0 = Miner.Break
function Miner:Break(r, c, id)
  local d = BLOCKS[id]
  break0(self, r, c, id)
  if d and d.kind ~= "fill" then self:JournalDig(r, c) end
end
-- a sideways landmark's chest: its kind's Lore page, the first time
function Miner:LorePage(lm, r, c)
  if type(self.sv.journal) ~= "table" then MN.JournalDefaults(self.sv) end
  local lo = lm.lore
  local Jn = J(self.sv)
  local key = lo.p .. "." .. lo.i
  if Jn.pages[key] then return end
  Jn.pages[key] = stamp(self.T, self.sv, r, lm.layer)
  self:Emit("lore", r, c, key)
  MN.JournalLog(self.sv, string.format("%s found a Lore page %s: %s.", catName(self.T.db.class), lm.at, lo.title))
  if self.T.Print then self.T:Print(string.format("A Lore page for your Claim Journal: %s.", lo.title), true) end
  TCF.mineCampRev = (TCF.mineCampRev or 0) + 1
end
local open0 = Miner.OpenChest
function Miner:OpenChest(r, c)
  local lm = MN.ChestAt(r, c)
  open0(self, r, c)
  if lm and lm.lore then self:LorePage(lm, r, c) end
end
-- the Claim Log: the first time the account reaches a layer
local reach0 = Miner.Reach
function Miner:Reach(L)
  reach0(self, L)
  if type(self.sv.journal) ~= "table" then MN.JournalDefaults(self.sv) end
  MN.JournalLog(self.sv, string.format("%s broke into %s.", catName(self.T.db.class), MN.LayerInText(L)))
end
-- (MineCamp.lua's finish calls it) a pick made goes in the Claim Log
function MN.OnProjectDone(T, sv, def)
  if def.kind == "pick" and sv.journal then MN.JournalLog(sv, string.format("Your camp made the %s.", def.name)) end
end

---------------------------------------------------------------- the sideways landmarks' kinds and Lore pages
-- MN.SIDE_CONTENT[layer key] (named layers) and MN.SIDE_CONTENT["theme" .. t] (every Deep of theme t): three kinds each.
-- Only the name, the place in a sentence and the Lore page change: the room's size and loot stay the same.
for p, pl in ipairs(PLACES) do
  local list = {}
  for i, sd in ipairs(pl.side) do
    list[i] = { name = sd[1], at = sd[2], lore = { p = p, i = i, title = sd[3], text = sd[4] } }
  end
  if pl.layer then MN.SIDE_CONTENT[MN.LAYERS[pl.layer].key] = list else MN.SIDE_CONTENT["theme" .. pl.theme] = list end
end
function MN.LoreOf(p, i)
  local pl = PLACES[p]
  local sd = pl and pl.side[i]
  return sd and { p = p, i = i, name = sd[1], at = sd[2], title = sd[3], text = sd[4] } or nil
end

---------------------------------------------------------------- the welcome back card (proposal 4.3)
-- the mine screen opened: true when the last time was MN.WELCOME_DAYS or more server days ago (and notes today)
function MN.WelcomeDue(sv)
  local Jn = J(sv)
  local today = MN.ServerDay()
  local last = Jn.seen
  Jn.seen = today
  return last ~= nil and today - last >= MN.WELCOME_DAYS
end
-- the set nearest done: place, set, finish, found (1 to 3 of 4), or nil when none is started
function MN.NearestSet(sv, prefer)
  local bestP, bestS, bestF, bestN, bestScore, bestOrd
  local found = J(sv).found
  local seen = {}
  for key in pairs(found) do
    local p, s, _, f = MN.CurioOfKey(key)
    if p then
      local k = (p * 4 + s) * 4096 + f
      if not seen[k] then
        seen[k] = true
        local n = MN.SetFound(sv, p, s, f)
        if n < 4 then
          local score = n * 2 + (p == prefer and 1 or 0)
          local ord = (f * 64 + p) * 4 + s
          if not bestScore or score > bestScore or (score == bestScore and ord < bestOrd) then
            bestP, bestS, bestF, bestN, bestScore, bestOrd = p, s, f, n, score, ord
          end
        end
      end
    end
  end
  return bestP, bestS, bestF, bestN
end
-- the card's lines: where the cat is, what is next, the set nearest done
local WELCOME_GROUP = { bars = 4, ore = 3, stone = 2, gems = 1 }
function MN.WelcomeLines(T, sv, m)
  local who = catName(T.db and T.db.class)
  local r = m and m.r or (sv.pos and sv.pos[1]) or -1
  local c = m and m.c or (sv.pos and sv.pos[2]) or 0
  local l1
  if r < 0 then
    l1 = string.format("Welcome back. %s is at the camp by the mine mouth.", who)
  else
    local L = m and m.claim:LayerAt(r, c) or MN.LayerOfRow(r)
    l1 = string.format("Welcome back. %s is in %s, at row %s.", who, MN.LayerInText(L), TCF.Commas(r))
  end
  local l2
  local name, cost, kind, _, pkey = MN.NextGoal(sv)
  if name then
    -- the good furthest from done (the share still to find), bars before ore, stone and gems on a tie
    local mats = T.ProfState and T:ProfState().mats or {}
    local bestK, bestLeft, bestScore = nil, 0, -1
    for k, need in pairs(cost or {}) do
      local left = need - MN.Paid(sv, pkey, k) - floor(mats[k] or 0)
      if left > 0 then
        local m2 = MN.MAT[k]
        local score = floor(1000 * left / need) * 8 + (WELCOME_GROUP[m2 and m2.group or ""] or 0)
        if score > bestScore or (score == bestScore and k < bestK) then bestK, bestLeft, bestScore = k, left, score end
      end
    end
    if bestK then
      l2 = string.format("Next: the %s. %s %s to go.", name, TCF.Commas(bestLeft), MN.MatName(bestK, bestLeft))
    else
      l2 = string.format("Next: the %s. You have everything for it: hand it in at the camp.", name)
    end
  end
  local here = (r >= 0) and MN.JournalPlaceOf(m and m.claim:LayerAt(r, c) or MN.LayerOfRow(r)) or nil
  local p, s, f, n = MN.NearestSet(sv, here)
  local l3
  if p then
    local left = 4 - n
    l3 = string.format("%d %s left in the %s set.", left, left == 1 and MN.JOURNAL_SET_ONE[s] or MN.JOURNAL_SET_MANY[s],
      f > 0 and MN.PageTitle(p, f) or MN.PlaceName(p))
  else
    l3 = "Curios lie buried all through the rock. Look for a sparkle in your light."
  end
  return l1, l2, l3
end

---------------------------------------------------------------- test mode boosts (TestTools.lua)
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  local function bump() TCF.mineCampRev = (TCF.mineCampRev or 0) + 1 end
  local function stampNow(self, sv, r, L) return stamp(self, sv, r, L) end
  -- the nearest curio to the cat that is still in the rock (in the chunks around it), dug as the cat would
  R("Mine", "minecurio", "Mine: dig up the nearest curio", function(self)
    local m = self:Miner()
    local world, cl = m.claim.world, m.claim
    local best, br, bc
    local cx0, cy0 = floor(m.c / CH), floor(max(0, m.r) / CH)
    for dy = -2, 2 do
      for dx = -3, 3 do
        local cx, cy = cx0 + dx, cy0 + dy
        if cy >= 0 then
          local i = MN.ChunkCurio(world, cx, cy)
          if i >= 0 then
            local r, c = cy * CH + floor(i / CH), cx * CH + i % CH
            if not cl:Dug(r, c) then
              local d = (r - m.r) ^ 2 + (c - m.c) ^ 2
              if not best or d < best then best, br, bc = d, r, c end
            end
          end
        end
      end
    end
    if not best then return false end
    m:Break(br, bc, cl:Cell(br, bc))
    bump()
  end)
  -- the next set of this layer's page still short, made full (its reward comes as in play)
  R("Mine", "minecurioset", "Mine: finish a curio set of this layer", function(self)
    local m = self:Miner()
    local sv = self:MineState()
    local L = m.r >= 0 and m.claim:LayerAt(m.r, m.c) or 1
    local p, f = MN.JournalPlaceOf(L)
    for s = 1, 3 do
      if MN.SetFound(sv, p, s, f) < 4 then
        for n = 1, 4 do
          local key = MN.CurioKey(p, s, n, f)
          if not sv.journal.found[key] then sv.journal.found[key] = stampNow(self, sv, max(0, m.r), L) end
        end
        MN.SetComplete(self, sv, p, s, f, m)
        bump()
        return
      end
    end
    return false
  end)
  R("Mine", "minejournalall", "Mine: every curio of the 14 places (and their rewards)", function(self)
    local sv = self:MineState()
    local m = self:Miner()
    for p = 1, NP do
      for s = 1, 3 do
        for n = 1, 4 do
          local key = MN.CurioKey(p, s, n, 0)
          if not sv.journal.found[key] then sv.journal.found[key] = stampNow(self, sv, max(0, m.r), PLACES[p].layer or (NAMED + 1)) end
        end
        MN.SetComplete(self, sv, p, s, 0, nil)
      end
    end
    bump()
  end)
  R("Mine", "minewonder", "Mine: find this layer's Wonder", function(self)
    local m = self:Miner()
    local L = m.r >= 0 and m.claim:LayerAt(m.r, m.c) or 1
    local W = MN.Wonder(m.claim.world, L)
    if not W or self:MineState().journal.wonders[L] then return false end
    m:WonderFound(W)
  end)
  R("Mine", "minewonderto", "Mine: to this layer's Wonder", function(self)
    local m = self:Miner()
    local L = m.r >= 0 and m.claim:LayerAt(m.r, m.c) or 1
    local W = MN.Wonder(m.claim.world, L)
    if not W then return false end
    -- a small room beside it, its floor under the cat (the Wonder's own cells stay to dig)
    local r, c = W.r + W.h - 1, W.c - 2
    for dr = -2, 0 do for dc = 0, 1 do
      local rr, cc = r + dr, c + dc
      if MN.Diggable(m.claim:Cell(rr, cc)) then m.claim:SetDug(rr, cc, true); m.claim:SetItem(rr, cc, nil) end
    end end
    m:Teleport(r, c + 1)
  end)
  R("Mine", "minelore", "Mine: every Lore page of the sideways landmarks", function(self)
    local sv = self:MineState()
    for p = 1, NP do for i = 1, 3 do
      local key = p .. "." .. i
      if not sv.journal.pages[key] then sv.journal.pages[key] = stampNow(self, sv, 0, PLACES[p].layer or (NAMED + 1)) end
    end end
    bump()
  end)
  R("Mine", "minejournalreset", "Mine: reset the Claim Journal (curios, Wonders, pages, cabinet, log)", function(self)
    local sv = self:MineState()
    for key in pairs(sv.decor) do if journalDecor(key) then sv.decor[key] = nil end end
    for i = 1, MN.SLOTS_MAX do if sv.slots[i] and journalDecor(sv.slots[i]) then sv.slots[i] = nil end end
    if type(sv.finish) == "string" then sv.finish = nil end
    local seen = sv.journal and sv.journal.seen
    MN.JournalDefaults(sv)
    sv.journal.seen = seen
    bump()
  end)
  -- the next time the mine screen opens, it is as if the account had been away for 8 server days
  R("Mine", "minewelcome", "Mine: the welcome back card on the next opening", function(self)
    local sv = self:MineState()
    sv.journal.seen = MN.ServerDay() - MN.WELCOME_DAYS - 1
  end)
end

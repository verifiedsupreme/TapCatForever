-- TapCatForever: the Darkmoon Faire's prizes (1.8.0). What Professor Paleo's deck turn-ins give (each
-- deck's Darkmoon Card look and, for a full Gilded deck, its Tarot Halo), the first four featured
-- Legendaries (the Darkmoon Prowler and Silas's Midnight Saber, companions; the Darkmoon Tiger, a skin;
-- the Twisting Nether Veil, an effect) and the lines that say where each of them and the Darkmoon
-- Carnival set (Sets/DarkmoonFaire.lua) come from. Everything here is a look only: no combat power.
-- Art: tools/make_faire_content_art.py and tools/sets/darkmoon_faire.py. Faire.lua gives them out.
local ADDON, TCF = ...

local F = TCF.FAIRE
local min = math.min
local A = TCF.ITEM_ANIM

-- an item made after Data.lua built the item table (the same fields as its add())
local function addItem(it)
  if TCF.ITEMS[it.id] then return TCF.ITEMS[it.id] end
  it.price = TCF.RARITY[it.rarity].price
  if it.slot == "effect" then
    local fx = TCF.FX[it.art]
    it.fxLayer, it.fxAnim = fx.layer, fx.anim
  end
  TCF.ITEMS[it.id] = it
  TCF.ITEM_LIST[#TCF.ITEM_LIST + 1] = it
  return it
end

-- the effects' own textures (Art/fx_faire_*.tga): drawn behind the cat
TCF.FX.fx_faire_maelstrom = { layer = "back", anim = "spinslow" }
TCF.FX.fx_faire_nether = { layer = "back", anim = "spin" }
TCF.FX.fx_faire_halo = { layer = "back", anim = "spinslow" }
TCF.FX.fx_faire_veil = { layer = "back", anim = "pulse" }

-- animated layers (CatAnim.lua), in the 512-unit canvas of CatVector.lua
local function glow(col, lo, hi, speed) return { kind = "pulse", sprite = "a_catglow", rect = { 0, 0, 512, 512 }, color = col, a = { lo, hi }, speed = speed or 1.6, blend = "ADD", at = "behind" } end
local function ring(col, n) return { kind = "glint", sprite = "a_spark", n = n or 3, spots = { { 20, 30, 492, 120 }, { 10, 120, 80, 470 }, { 432, 120, 502, 470 } }, size = { 16, 26 }, life = 0.7, gap = { 0.3, 1.2 }, color = col, blend = "ADD", at = "front" } end
local function rise(sprite, col, n, size, at) return { kind = "particles", sprite = sprite, n = n, box = { 40, 330, 472, 460 }, vx = { -12, 12 }, vy = { -70, -40 }, life = { 1.4, 2.4 }, size = size, sway = 10, color = col, blend = "ADD", at = at or "front" } end

---------------------------------------------------------------- Professor Paleo: each deck's Darkmoon Card
-- key = the deck; the item ids are FaireData.lua's d.cosmetic and d.halo
local CARD_LOOKS = {
  beasts = { slot = "pet", art = "faire_whelp", icon = "inv_misc_ticket_tarot_bluedragon_01",
    desc = "Tiny blue whelps flutter up when you pet your cat." },
  elementals = { slot = "effect", art = "fx_faire_maelstrom", icon = "inv_misc_ticket_tarot_maelstrom_01",
    desc = "Storm clouds and lightning turn round your cat.",
    anim = { glow({ 0.25, 0.85, 0.75 }, 0.12, 0.35, 2.2), rise("a_spark", { 0.55, 1, 0.92 }, 5, { 10, 16 }),
      { kind = "glint", sprite = "a_spark", n = 2, spots = { { 20, 40, 492, 470 } }, size = { 22, 34 }, life = 0.25, gap = { 0.6, 1.8 }, color = { 0.85, 1, 1 }, blend = "ADD", at = "front" } } },
  portals = { slot = "effect", art = "fx_faire_nether", icon = "inv_misc_ticket_tarot_twistingnether_01",
    desc = "A purple swirl of the Twisting Nether turns behind your cat.",
    anim = { glow({ 0.62, 0.3, 1 }, 0.15, 0.4, 1.4),
      { kind = "particles", sprite = "a_wisp", n = 4, box = { 40, 120, 472, 460 }, vx = { -10, 10 }, vy = { -40, -20 }, life = { 1.8, 2.8 }, size = { 30, 44 }, sway = 12, color = { 0.75, 0.45, 1 }, alpha = 0.6, blend = "ADD", at = "behind" } } },
  warlords = { slot = "tap", art = "faire_heroism", icon = "inv_misc_ticket_tarot_heroism_01",
    desc = "A golden burst of Heroism flies from the paw on every tap." },
}
for _, d in ipairs(F.DECKS) do
  local L = CARD_LOOKS[d.key]
  local it = addItem({ id = d.cosmetic, slot = L.slot, art = L.art, name = d.card, rarity = 4, c1 = { 1, 1, 1 },
    icon = L.icon, source = "faire", faireDeck = d.key, faireKind = "card", desc = L.desc })
  if L.anim then A[it.id] = L.anim end
  -- the Tarot Halo: a ring of tarot cards behind the cat in the deck's colour (a full Gilded deck)
  local col = d.color
  local halo = addItem({ id = d.halo, slot = "effect", art = "fx_faire_halo", name = "Tarot Halo of " .. d.name, rarity = 5,
    c1 = { col[1], col[2], col[3] }, icon = d.emblem, source = "faire", faireDeck = d.key, faireKind = "halo",
    desc = string.format("A ring of tarot cards turns behind your cat in the %s deck's colour.", d.name) })
  A[halo.id] = { glow(col, 0.15, 0.42, 1.3), ring({ min(1, col[1] + 0.3), min(1, col[2] + 0.3), min(1, col[3] + 0.3) }, 3),
    { kind = "particles", sprite = "t_star", n = 3, box = { 40, 20, 472, 120 }, vx = { -8, 8 }, vy = { 14, 30 }, life = { 2.4, 3.4 }, size = { 10, 15 }, spin = { -1.2, 1.2 }, sway = 8, color = col, at = "front" } }
end
-- d.look (what the Album says the card does) follows the real item
for _, d in ipairs(F.DECKS) do
  local it = TCF.ITEMS[d.cosmetic]
  if it then d.look = it.desc:gsub("%.$", ""):gsub("^%u", string.lower) end
end

---------------------------------------------------------------- the featured Legendaries
-- the Darkmoon Tiger: midnight-purple fur with gold stripes, gold eyes, stars drifting in its coat
addItem({ id = "faire_skin_tiger", slot = "skin", art = "cat_fur", name = "Darkmoon Tiger", rarity = 5, c1 = { 0.30, 0.20, 0.42 }, alpha = 1,
  overlay = { "skin_stripes", { 0.98, 0.76, 0.28 } }, eyes = { 1.00, 0.82, 0.30 }, icon = "Ability_Mount_WhiteTiger",
  source = "skin", display3d = 321, get = { kind = "faire", prize = "faire_tiger" },
  desc = "Midnight purple with Darkmoon gold stripes, and stars drifting in its coat." })
A.faire_skin_tiger = {
  { kind = "scroll", sprite = "a_stars", regions = { "body", "head", "paws" }, scale = 210, vx = 8, vy = -5, color = { 1, 0.92, 0.7 }, alpha = 0.85, blend = "ADD" },
  { kind = "scroll", sprite = "a_shine", regions = { "body", "head" }, scale = 300, vx = 90, vy = 0, color = { 1, 0.85, 0.5 }, alpha = 0.45, blend = "ADD" },
  { kind = "glint", sprite = "a_spark", n = 3, spots = { { 170, 300, 340, 440 }, { 160, 110, 350, 260 } }, size = { 22, 34 }, life = 0.7, gap = { 0.3, 1.4 }, color = { 1, 0.88, 0.5 }, blend = "ADD" },
  glow({ 0.6, 0.3, 0.95 }, 0.1, 0.3, 1.2),
}

-- the Twisting Nether Veil: an arch of nether ribbons and a portal's glow behind the cat
addItem({ id = "faire_fx_veil", slot = "effect", art = "fx_faire_veil", name = "Twisting Nether Veil", rarity = 5, c1 = { 1, 1, 1 },
  icon = "Spell_Shadow_Twilight", source = "faire", faireKind = "featured", faire = "faire_veil",
  desc = "An arch of the Twisting Nether opens behind your cat, violet and green, with stars caught in it." })
A.faire_fx_veil = {
  glow({ 0.55, 0.3, 1 }, 0.18, 0.45, 1.1),
  { kind = "particles", sprite = "a_wisp", n = 5, box = { 30, 150, 482, 470 }, vx = { -8, 8 }, vy = { -50, -26 }, life = { 2.0, 3.0 }, size = { 30, 46 }, sway = 12, color = { 0.45, 1, 0.65 }, alpha = 0.55, blend = "ADD", at = "behind" },
  { kind = "particles", sprite = "t_star", n = 5, box = { 20, 30, 492, 300 }, vx = { -6, 6 }, vy = { 8, 22 }, life = { 2.2, 3.2 }, size = { 9, 14 }, spin = { -1.2, 1.2 }, sway = 8, color = { 0.85, 0.7, 1 }, at = "front" },
  ring({ 0.8, 1, 0.85 }, 4),
}

-- the two companions: cats in WoW: Forever's own data (tools/forever_cat_displays.txt), each a look no
-- other companion has; tools/make_model_bounds.py reads these rows for their sizes
local COMPANIONS = {
  { "dmprowler",  "Darkmoon Prowler",       140643, 5, "A sleek black prowler that slips between the Faire's tents after dark." },
  { "silassaber", "Silas's Midnight Saber", 144997, 5, "Silas Darkmoon's own cat, who walks the Faire grounds at midnight." },
}
local EARN = "A featured Legendary from Sayge's Darkmoon Deck at the Darkmoon Faire. Once its fortnight has passed, Lhara's Curios sells it for Faire Tokens."
if TCF.COMPANIONS and TCF.COMPANION_BY_KEY then
  for _, c in ipairs(COMPANIONS) do
    if not TCF.COMPANION_BY_KEY[c[1]] then
      local e = { key = c[1], name = c[2], display = c[3], price = 0, rarity = c[4], desc = c[5], index = #TCF.COMPANIONS + 1,
        faire = true, earnText = EARN, earnInfo = "|cffffd100Sayge's Deck|r", earnBtn = "Darkmoon Faire" }
      TCF.COMPANIONS[#TCF.COMPANIONS + 1] = e
      TCF.COMPANION_BY_KEY[e.key] = e
    end
  end
end

---------------------------------------------------------------- where they come from (Compendium, tooltips)
local function days(n) return n == 1 and "1 day" or (n .. " days") end

-- when a featured prize is (or will next be) on the banner: "featured now, 9 days left",
-- "featured in 23 days", or nil when the rotation never shows it (a later patch's prize)
function TCF:FaireWhenFeatured(id)
  if not (self.db and self.FaireFortnight) then return nil end
  local cur = self:FaireFortnight()
  local left = self:FaireBannerDaysLeft()
  local n = #F.FEATURED + #F.CARNIVAL
  for i = 0, n do
    local b = TCF.FaireBannerOf(cur + i)
    local hit = b.legendary.id == id or b.epics[1].id == id or b.epics[2].id == id
    if hit then
      if i == 0 then return string.format("featured now, %s left", days(left)) end
      return string.format("featured in %s", days(left + 14 * (i - 1)))
    end
  end
  return nil
end

local function prizeOf(it)
  if it.faire then return F.PRIZE_BY_ID[it.faire] end
  for _, p in pairs(F.PRIZE_BY_ID) do if p.item == it.id then return p end end
end

-- the lines for a featured prize (a Legendary, or a piece of the Darkmoon Carnival set)
function TCF:FairePrizeLines(p)
  local out = {}
  local when = self:FaireWhenFeatured(p.id)
  if p.rarity == 5 then
    out[1] = string.format("Sayge's Darkmoon Deck: a featured Legendary%s. Each Legendary draw has a 50%% chance to be the featured prize, and if it misses, your next Legendary is the featured one",
      when and (" (" .. when .. ")") or "")
    out[2] = string.format("Once its fortnight has passed, Lhara's Curios sells it for %d Faire Tokens", F.PAST_LEGENDARY_PRICE)
  else
    out[1] = string.format("Sayge's Darkmoon Deck: a featured Epic%s. Half of all Epic draws are one of that fortnight's two featured Epics",
      when and (" (" .. when .. ")") or "")
    out[2] = string.format("Once its fortnight has passed, Lhara's Curios sells it for %d Faire Tokens", F.PAST_EPIC_PRICE)
  end
  if p.later then out[1] = "Sayge's Darkmoon Deck: a featured Legendary in a later patch" end
  return out
end

-- Compendium: a Faire item (source "faire")
function TCF:FaireHowToGet(it)
  local out = {}
  local d = it.faireDeck and F.DECK_BY_KEY[it.faireDeck]
  if it.faireKind == "card" and d then
    out[1] = string.format("Professor Paleo: turn in a full %s deck (all 8 cards) in the Darkmoon Faire's Album", d.name)
    out[2] = string.format("Every cat on your account gets it, with the title %s. Your cards stay in the Album", d.title)
  elseif it.faireKind == "halo" and d then
    out[1] = string.format("Sayge's Darkmoon Deck: make the %s deck Gilded (a second copy of all 8 cards)", d.name)
    out[2] = string.format("Every cat on your account gets it, with the title %s%s", F.GILDED_PREFIX, d.title)
  else
    local p = prizeOf(it)
    if p then out = self:FairePrizeLines(p) end
  end
  if #out > 0 then out[#out + 1] = "A look only: it never changes your cat's power" end
  return out
end

-- Compendium: a skin's get = { kind = "faire", prize = id } (two lines at most)
function TCF.FaireGetLine(g)
  local p = g and F.PRIZE_BY_ID[g.prize]
  if not p then return "Sayge's Darkmoon Deck at the Darkmoon Faire" end
  local lines = TCF:FairePrizeLines(p)
  return lines[1], lines[2]
end

-- the Darkmoon Carnival set (Sets/DarkmoonFaire.lua, CosmeticSets.lua asks for these)
function TCF:FaireSetLines(it, def)
  local out = {}
  local p = prizeOf(it)
  if p then out = self:FairePrizeLines(p) end
  local have, total = self:CosmeticSetProgress(def.key)
  local words = {}
  for _, x in ipairs(def.items) do
    local own = self.db and self.db.owned[x.id]
    words[#words + 1] = (own and "|cff40ff40" or "") .. x.word .. (own and "|r" or "")
  end
  out[#out + 1] = string.format("%s set (%d/%d), cosmetic only: %s. Every cat on your account gets each piece, and the whole set gives the title %s",
    def.name, have, total, table.concat(words, ", "), F.CARNIVAL_TITLE)
  return out
end

-- the Sets list (ItemSets.lua TCF:CosmeticSetTooltip): where the Darkmoon Carnival set comes from
function TCF:FaireSetSourceLines(def)
  local out = {}
  out[1] = "Sayge's Darkmoon Deck: two pieces of this set are featured each fortnight. Half of all Epic draws are one of that fortnight's two featured Epics"
  if self.db and self.FaireBanner and self.FaireBannerDaysLeft then
    local mine = {}
    for _, x in ipairs(def.items) do mine[x.id] = true end
    local now = {}
    for _, p in ipairs(self:FaireBanner().epics) do if mine[p.item] then now[#now + 1] = p.name end end
    if #now > 0 then
      out[#out + 1] = string.format("Featured now: %s, %s left", table.concat(now, " and "), days(self:FaireBannerDaysLeft()))
    end
  end
  out[#out + 1] = string.format("Once a piece's fortnight has passed, Lhara's Curios sells it for %d Faire Tokens", F.PAST_EPIC_PRICE)
  out[#out + 1] = "Every cat on your account gets each piece. Pieces never come from chests"
  return out
end

---------------------------------------------------------------- test mode
if TCF.RegisterTestBoost then
  -- every look the Faire gives: the live featured prizes, the whole Carnival set, each deck's card and halo
  TCF.RegisterTestBoost("Faire", "faireprizes", "Every Faire prize, card look and halo", function(self)
    local f = self:FaireState()
    local t = time()
    for _, p in ipairs(F.FEATURED) do if not p.later then f.prizes[p.id] = f.prizes[p.id] or t end end
    for _, p in ipairs(F.CARNIVAL) do f.prizes[p.id] = f.prizes[p.id] or t end
    for _, d in ipairs(F.DECKS) do
      f.decks[d.key] = f.decks[d.key] or t
      f.gilded[d.key] = f.gilded[d.key] or t
      self:EarnTitle(d.title, true)
      self:EarnTitle(F.GILDED_PREFIX .. d.title, true)
    end
    self:EarnTitle(F.ALL_DECKS_TITLE, true)
    self:EarnTitle(F.CARNIVAL_TITLE, true)
    self:FaireSyncPrizes()
  end, { all = true })
end

# 1.8.0: the Darkmoon Faire's prizes (FaireContent.lua, Sets/DarkmoonFaire.lua). The Darkmoon Carnival set
# (8 Epic pieces, Sayge's Darkmoon Deck only, never chests), each deck's Darkmoon Card look from Professor
# Paleo and its Tarot Halo from a Gilded deck, the first four featured Legendaries (two companions with
# real WoW: Forever cat displays, a skin and an effect), where each comes from (Compendium lines in plain
# English, honest odds), every cat on the account getting them (older saves too), drawing a whole set
# within the animation budget, the art files and the test boost.
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

SER = r'''
  local function ser(v)
    local t = type(v)
    if t == "number" then return string.format("%.17g", v) elseif t == "boolean" then return tostring(v)
    elseif t == "string" then return string.format("%q", v) elseif t ~= "table" then return "nil" end
    local out = {}
    for k, x in pairs(v) do out[#out + 1] = "[" .. ser(k) .. "]=" .. ser(x) end
    return "{" .. table.concat(out, ",") .. "}"
  end
  local mt = getmetatable(TapCatForeverDB); setmetatable(TapCatForeverDB, nil)
  local s = ser(TapCatForeverDB)
  setmetatable(TapCatForeverDB, mt)
  return s'''


def tga_size(path):
    with open(path, "rb") as fh:
        h = fh.read(18)
    return h[12] | (h[13] << 8), h[14] | (h[15] << 8), h[2]


def pow2(n):
    return n > 0 and (n & (n - 1)) == 0


def check(seed, load_addon):
    fails = []

    def ck(c, m):
        if not c:
            fails.append(m)

    # ---------------------------------------------------------------- files, TOC, plain English
    toc = open(os.path.join(ROOT, "TapCatForever.toc")).read().split()
    ck("FaireContent.lua" in toc and toc.index("Faire.lua") < toc.index("FaireContent.lua"), "FaireContent.lua after Faire.lua")
    ck("Sets\\DarkmoonFaire.lua" in toc and toc.index("CosmeticSets.lua") < toc.index("Sets\\DarkmoonFaire.lua") < toc.index("FaireData.lua"),
       "the Darkmoon Carnival set loads with the other sets")
    src = open(os.path.join(ROOT, "FaireContent.lua"), encoding="utf-8").read()
    ck("!" not in src.replace("~=", "") and "—" not in src, "FaireContent.lua: no exclamation marks or em dashes")
    ck("Co-Authored" not in src, "plain source")
    # the two companions are real WoW: Forever cats with a look no other companion has, and have sizes
    displays = set(int(x) for x in re.findall(r"^\s*(\d+)", open(os.path.join(ROOT, "tools", "forever_cat_displays.txt")).read(), re.M))
    rows = re.findall(r'^  \{ "(\w+)",\s*"[^"]+",\s*(\d+),', src, re.M)
    ck(len(rows) == 2, "two Faire companions: %r" % rows)
    bounds = open(os.path.join(ROOT, "ModelBoundsData.lua"), encoding="utf-8").read()
    for key, d in rows:
        d = int(d)
        ck(d in displays, "%s: display %d is a WoW: Forever cat" % (key, d))
        ck(d not in (14332, 15290), "%s: not a display the design rules out" % key)
        ck("[%d] = {" % d in bounds, "%s: ModelBoundsData.lua has display %d (tools/make_model_bounds.py)" % (key, d))
    # the art: power-of-two TGAs
    arts = ["fx_faire_maelstrom", "fx_faire_nether", "fx_faire_halo", "fx_faire_veil"]
    for a in arts:
        p = os.path.join(ROOT, "Art", a + ".tga")
        ck(os.path.exists(p), "Art/%s.tga" % a)
    for sub in ("Art", os.path.join("Art", "v")):
        for fn in os.listdir(os.path.join(ROOT, sub)):
            if fn.endswith(".tga") and (fn.startswith("dmf_") or "_dmf_" in fn or "faire_" in fn):
                w, h, kind = tga_size(os.path.join(ROOT, sub, fn))
                ck(pow2(w) and pow2(h) and kind in (2, 10), "%s/%s: a power-of-two TGA (%dx%d, type %d)" % (sub, fn, w, h, kind))

    # ---------------------------------------------------------------- the items
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % (seed % 2147483647))
    lua.execute("TapCatForever:SetClass('MAGE')")
    r = lua.execute(r'''
      local T = TapCatForever
      local F = T.FAIRE
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local files = {}   -- art files the Python side checks
      local function want(path) files[#files + 1] = path end
      local function plain(s) return type(s) == "string" and not s:find("!", 1, true) and not s:find("\226\128\148", 1, true) end

      -- the live featured Legendaries are real: companions in the list, a skin and an effect
      local live = 0
      for _, p in ipairs(F.FEATURED) do
        if not p.later then
          live = live + 1
          if p.kind == "companion" then
            local c = T.COMPANION_BY_KEY[p.companion]
            ck(c and c.faire and c.price == 0 and c.rarity == 5 and c.name == p.name and plain(c.desc) and plain(c.earnText), "companion " .. p.id)
            ck(c and T.MODEL_BOUNDS[c.display], "model bounds for " .. p.companion)
          else
            local it = T.ITEMS[p.item]
            ck(it and it.slot == p.kind and it.rarity == 5 and it.name == p.name and plain(it.desc), "featured item " .. p.id .. " in its slot")
            ck(it and it.source ~= "loot" and not it.skinPrice and not it.chestSet, p.id .. ": never in chests or the Shop")
            ck(it and T.AnimOf(it) and #T.AnimOf(it) <= 6, p.id .. ": a few animated layers")
            if it and it.slot == "effect" then want("Art/" .. it.art .. ".tga") end
          end
        end
      end
      ck(live == 4, "the first 4 featured Legendaries are live: " .. live)
      local tiger = T.ITEMS.faire_skin_tiger
      ck(tiger and tiger.get and tiger.get.kind == "faire" and tiger.display3d, "the Darkmoon Tiger is a Faire skin with a 3D look")
      ck(T.SkinSourceTag(tiger) == "faire", "the skin grid tags it faire: " .. tostring(T.SkinSourceTag(tiger)))

      -- the Darkmoon Carnival set: 8 Epic pieces, one per prize, the set's title
      local def = T.COSMETIC_SET_BY_KEY.dmf
      ck(def and def.faire and #def.items == 8 and def.name == "Darkmoon Carnival" and def.title == F.CARNIVAL_TITLE, "the Darkmoon Carnival set")
      ck(def and not def.chest and not def.prof and not def.zone and not def.bonus, "no chest, profession, zone or set bonus: a look only")
      local seen = {}
      for _, p in ipairs(F.CARNIVAL) do
        local it = T.ITEMS[p.item]
        ck(it and it.set == "dmf" and it.faireSet and it.source == "set" and it.slot == p.kind and it.rarity == 4 and it.name == p.name,
          "Carnival piece " .. p.id .. " -> " .. tostring(p.item))
        ck(it and not it.chestSet and not it.bossName and not it.realDungeon, p.id .. ": never in chests, bosses or dungeons")
        ck(it and it.icon == p.icon, p.id .. ": the set piece and the prize share an icon: " .. tostring(it and it.icon) .. " / " .. tostring(p.icon))
        if it then
          seen[it.id] = true
          if it.slot == "tap" or it.slot == "pet" then for _, a in ipairs(it.arts or { it.art }) do want("Art/v/t_" .. a .. ".tga") end end
          if it.slot == "effect" then want("Art/" .. it.art .. ".tga") end
        end
      end
      for _, it in ipairs(def and def.items or {}) do ck(seen[it.id], "every set piece is a Carnival prize: " .. it.id) end
      ck(#(T.ITEMS.set_dmf_flurry.arts or {}) == 4 and #(T.ITEMS.set_dmf_ticketpop.arts or {}) == 3, "four tarot cards and three tickets")

      -- each deck's Darkmoon Card and Tarot Halo
      local SLOT = { beasts = "pet", elementals = "effect", portals = "effect", warlords = "tap" }
      for _, d in ipairs(F.DECKS) do
        local it, h = T.ITEMS[d.cosmetic], T.ITEMS[d.halo]
        ck(it and it.slot == SLOT[d.key] and it.name == d.card and it.source == "faire" and it.faireKind == "card" and plain(it.desc), "card look " .. d.key)
        ck(h and h.slot == "effect" and h.rarity == 5 and h.faireKind == "halo" and h.c1[1] == d.color[1] and plain(h.desc), "halo " .. d.key)
        ck(it and plain(d.look) and d.look:sub(1, 1) == d.look:sub(1, 1):lower() and not d.look:find("%.$"), "the Album says what the card does: " .. tostring(d.look))
        if it and (it.slot == "tap" or it.slot == "pet") then want("Art/v/t_" .. it.art .. ".tga") end
        if it and it.slot == "effect" then want("Art/" .. it.art .. ".tga"); ck(T.FX[it.art] and it.fxLayer, d.key .. ": effect layer") end
        if h then want("Art/" .. h.art .. ".tga") end
      end

      -- nothing the Faire gives drops from chests, lucky finds or the Daily Wares (all roll source "loot")
      local bad = 0
      for _, it in ipairs(T.ITEM_LIST) do
        if (it.source == "faire" or it.faireSet or (it.get and it.get.kind == "faire")) and (it.source == "loot" or it.chestSet or it.skinPrice) then bad = bad + 1 end
      end
      ck(bad == 0, "no Faire item can drop from a chest: " .. bad)
      for i = 1, 400 do
        local it = T:RollItem(4 + (i % 2), true)
        if it and (it.source == "faire" or it.faireSet) then bad = bad + 1 end
        local c = T:RollChestSetPiece(4)
        if c and c.faireSet then bad = bad + 1 end
      end
      ck(bad == 0, "400 Epic and Legendary rolls: never a Faire item")

      -- where they come from: plain English, honest odds, never "Not available"
      local all = {}
      for _, p in ipairs(F.FEATURED) do if not p.later and p.item then all[#all + 1] = T.ITEMS[p.item] end end
      for _, p in ipairs(F.CARNIVAL) do all[#all + 1] = T.ITEMS[p.item] end
      for _, d in ipairs(F.DECKS) do all[#all + 1] = T.ITEMS[d.cosmetic]; all[#all + 1] = T.ITEMS[d.halo] end
      local nLines = 0
      for _, it in ipairs(all) do
        local lines = T:HowToGet(it)
        local how = table.concat(lines, " | ")
        nLines = nLines + #lines
        ck(#lines >= 2 and #lines <= 4 and not how:find("Not available", 1, true), it.id .. ": how to get it: " .. how)
        for _, l in ipairs(lines) do ck(plain(l), it.id .. ": plain line: " .. l) end
        if it.faireKind == "card" then
          ck(how:find("Professor Paleo", 1, true) and how:find(F.DECK_BY_KEY[it.faireDeck].title, 1, true) and how:find("A look only", 1, true), it.id .. ": the turn-in and title: " .. how)
        elseif it.faireKind == "halo" then
          ck(how:find("Gilded", 1, true) and how:find(F.GILDED_PREFIX .. F.DECK_BY_KEY[it.faireDeck].title, 1, true), it.id .. ": the Gilded deck: " .. how)
        elseif it.faireSet then
          ck(how:find("featured Epic", 1, true) and how:find("Half of all Epic draws", 1, true) and how:find("150 Faire Tokens", 1, true)
            and how:find("Darkmoon Carnival set (", 1, true) and how:find("of the Darkmoon", 1, true), it.id .. ": the set's lines: " .. how)
        else
          ck(how:find("featured Legendary", 1, true) and how:find("50%", 1, true) and how:find("400 Faire Tokens", 1, true), it.id .. ": the Legendary's odds: " .. how)
        end
      end
      -- the Collection's Sets list: the Faire tag and the Faire's own where-to-get-it lines, never the Adventure boss line
      ck(T.CosmeticSetTag(def) == "Faire", "the Sets list tags the set Faire: [" .. tostring(T.CosmeticSetTag(def)) .. "]")
      local tl = {}
      local tt = { AddLine = function(_, s) tl[#tl + 1] = s end }
      T:CosmeticSetTooltip(tt, def)
      local tip = table.concat(tl, " | ")
      ck(not tip:find("Adventure", 1, true) and not tip:find("from a boss", 1, true), "the set tooltip is not an Adventure set: " .. tip)
      ck(tip:find("Sayge's Darkmoon Deck", 1, true) and tip:find("two pieces of this set are featured each fortnight", 1, true)
        and tip:find("Lhara's Curios", 1, true) and tip:find("150 Faire Tokens", 1, true) and tip:find("title of the Darkmoon", 1, true),
        "the set tooltip says where the pieces come from: " .. tip)
      for _, l in ipairs(tl) do ck(plain(l), "set tooltip plain line: " .. l) end
      local srcLines = T:FaireSetSourceLines(def)
      ck(#srcLines >= 3 and #srcLines <= 4, "three or four source lines: " .. #srcLines)
      for _, other in ipairs(T.COSMETIC_SETS or {}) do
        if other ~= def and not other.faire then ck(T.CosmeticSetTag(other) ~= "Faire", "only the Faire set is tagged Faire: " .. tostring(other.key)) end
      end

      -- the banner: each live prize is featured now or on a later fortnight; a later patch's never
      local realQWK = T.QuestWeekKey
      T.QuestWeekKey = function() return F.EPOCH end
      for _, p in ipairs(F.FEATURED) do
        local w = T:FaireWhenFeatured(p.id)
        if p.later then ck(w == nil, p.id .. ": not on the banner yet") else ck(w and (w:find("^featured now") or w:find("^featured in")), p.id .. ": " .. tostring(w)) end
      end
      for _, p in ipairs(F.CARNIVAL) do ck(T:FaireWhenFeatured(p.id), p.id .. " is on a banner") end
      local b = T:FaireBanner()
      ck(T:FaireWhenFeatured(b.legendary.id):find("featured now", 1, true), "this fortnight's Legendary is featured now")
      T.QuestWeekKey = realQWK

      -- Professor Paleo: a deck turn-in gives its card look to every cat; a Gilded deck its halo
      T.db.faire = nil
      local f = T:FaireState()
      T.db.titles = {}
      local d = F.DECK_BY_KEY.warlords
      for _, c in ipairs(d.cards) do f.album[c.id] = 1 end
      ck(T:FaireTurnIn("warlords"), "turn in the Warlords")
      for _, cl in ipairs(T.CLASSES) do ck(T:Owned(cl.key)[d.cosmetic], "Heroism for the " .. cl.key) end
      ck(T.db.titles["Warlord of the Faire"], "the Warlords title")
      ck(T:Equip(T.ITEMS[d.cosmetic]) ~= false and T:GetAppearance().tap == T.ITEMS[d.cosmetic], "wear Heroism as a tap effect")
      local res = {}
      for _, c in ipairs(d.cards) do f.album[c.id] = 2 end
      f.album[d.cards[1].id] = 1
      T:FaireBuy("card", d.cards[1].id)   -- owned already: Lhara only sells missing cards, nothing happens
      ck(not f.gilded.warlords, "not Gilded yet")
      f.tokens = 0
      f.tickets = 1e6
      local tries = 0
      while not f.gilded.warlords and tries < 400 do T:FaireDraw(10); tries = tries + 1 end
      ck(f.gilded.warlords and T.db.titles["Gilded Warlord of the Faire"], "the last copy makes a Gilded deck (" .. tries .. " deals)")
      for _, cl in ipairs(T.CLASSES) do ck(T:Owned(cl.key)[d.halo], "the Tarot Halo for the " .. cl.key) end

      -- a featured prize: the companion for the account, a look for every cat, the set's title
      T.db.faire = nil
      f = T:FaireState()
      T.db.titles = {}
      f.tokens = 1e6
      -- far ahead, two fortnights in a row: every prize but this fortnight's is a past one
      local bought = 0
      for _, wk in ipairs({ "20990106", "20990120" }) do
        T.QuestWeekKey = function() return wk end
        local legs, epics = T:FairePastPrizes()
        for _, p in ipairs(legs) do if T:FaireBuy("prize", p.id) then bought = bought + 1 end end
        for _, p in ipairs(epics) do if T:FaireBuy("prize", p.id) then bought = bought + 1 end end
      end
      T.QuestWeekKey = realQWK
      ck(bought == 12, "Lhara sells the 4 past Legendaries and 8 past Epics: " .. bought)
      local cs = T:CompanionState()
      ck(cs.owned.dmprowler and cs.owned.silassaber, "the Darkmoon Prowler and Silas's Midnight Saber join the account")
      for _, cl in ipairs(T.CLASSES) do
        local o = T:Owned(cl.key)
        ck(o.faire_skin_tiger and o.faire_fx_veil and o.set_dmf_tophat and o.set_dmf_ticketpop, "the looks for the " .. cl.key)
      end
      ck(T.db.titles["of the Darkmoon"], "the whole Carnival set gives the title of the Darkmoon")
      local have, total = T:CosmeticSetProgress("dmf")
      ck(have == 8 and total == 8, "set progress 8/8: " .. have)

      -- the whole set worn: every layer draws, the paws tap, a pet, and it stays within the budget
      local cat = T.cat
      for _, fr in ipairs(cat.vframes or {}) do
        fr.CreateMaskTexture = function(self, ...) local m = self:CreateTexture(...); m.isMask = true; return m end
      end
      local function shownAnimTex(c)
        local n = 0
        for _, list in pairs(c.anim and c.anim.tex or {}) do for _, t in ipairs(list) do if t:IsShown() then n = n + 1 end end end
        return n
      end
      local function wearAndDraw(items, label)
        for _, it in ipairs(items) do T:Equip(it) end
        local ok, err = pcall(function()
          cat:ApplyAppearance(T:GetAppearance())
          for i = 1, 30 do _update(0.05) end
          for i = 1, 6 do cat:Tap(i % 2 == 0 and "L" or "R"); _update(0.05) end
          cat:Pet(); _update(0.05)
          for i = 1, 30 do _update(0.05) end
        end)
        ck(ok, label .. ": draws without errors: " .. tostring(err))
        local n = shownAnimTex(cat)
        ck(n <= 60, label .. ": at most 60 animated textures: " .. n)
        ck(not cat.anim or #cat.anim.layers <= 24, label .. ": at most 24 layers: " .. (cat.anim and #cat.anim.layers or 0))
        return n
      end
      local set = {}
      for _, it in ipairs(def.items) do if it.id ~= "set_dmf_ticketpop" then set[#set + 1] = it end end
      wearAndDraw(set, "the Darkmoon Carnival set")
      local look = T:GetAppearance()
      ck(look.head == T.ITEMS.set_dmf_tophat and look.effect == T.ITEMS.set_dmf_aura and look.tap == T.ITEMS.set_dmf_flurry, "the whole set worn")
      -- the Tarot Flurry throws all four cards
      local texs = {}
      for i = 1, 40 do cat:VecBurst(i % 2 == 0 and "L" or "R"); for _, p in ipairs(cat.parts or {}) do if p.on and p.tex.tex then texs[p.tex.tex] = true end end; _update(0.5) end
      local nTex = 0
      for t in pairs(texs) do if t:find("t_dmf_flurry", 1, true) then nTex = nTex + 1 end end
      ck(nTex == 4, "the Tarot Flurry throws its four cards: " .. nTex)
      for _, dd in ipairs(F.DECKS) do T:Owned("MAGE")[dd.cosmetic] = 1; T:Owned("MAGE")[dd.halo] = 1 end
      wearAndDraw({ T.ITEMS.faire_skin_tiger, T.ITEMS.faire_fx_veil, T.ITEMS.set_dmf_ticketpop, T.ITEMS.faire_card_bluedragon }, "the Tiger, the Veil, Prize Ticket Pop and Blue Dragon")
      for _, dd in ipairs(F.DECKS) do
        wearAndDraw({ T.ITEMS[dd.halo] }, dd.halo)
        if T.ITEMS[dd.cosmetic].slot == "effect" then wearAndDraw({ T.ITEMS[dd.cosmetic] }, dd.cosmetic) end
      end
      -- Blue Dragon: whelps when you pet the cat
      T:Equip(T.ITEMS.faire_card_bluedragon)
      cat:ApplyAppearance(T:GetAppearance())
      ck(cat.look.pet == T.ITEMS.faire_card_bluedragon, "Blue Dragon is worn as the pet effect")

      -- the test boost: every Faire look and title
      T.db.faire = nil
      f = T:FaireState()
      T.db.titles = {}
      local boost
      for _, bb in ipairs(T.TEST_BOOSTS) do if bb.key == "faireprizes" then boost = bb end end
      ck(boost and boost.group == "Faire" and boost.all, "the Faire prizes boost")
      if boost then
        boost.fn(T)
        local missing = 0
        for _, it in ipairs(all) do if not T:Owned("WARRIOR")[it.id] then missing = missing + 1 end end
        ck(missing == 0 and T:CompanionState().owned.silassaber, "the boost gives every Faire look: " .. missing .. " missing")
        ck(T.db.titles["the Fortune-Teller"] and T.db.titles["Gilded Stormcaller"] and T.db.titles["of the Darkmoon"], "and every title")
      end
      return table.concat(fails, "\n  ") .. "\n@@" .. table.concat(files, ";") .. "@@" .. nLines
    ''')
    body, files, nlines = r.split("\n@@")[0], r.split("@@")[1], r.split("@@")[2]
    if body.strip():
        fails.append(body.strip())
    for p in files.split(";"):
        if p:
            full = os.path.join(ROOT, p)
            ck(os.path.exists(full), "art file %s" % p)
            if os.path.exists(full):
                w, h, _ = tga_size(full)
                ck(pow2(w) and pow2(h), "%s is power of two (%dx%d)" % (p, w, h))

    # ---------------------------------------------------------------- an older save: what it earned reaches every cat
    lua.execute('''
      local T = TapCatForever
      T.db.faire = nil
      local f = T:FaireState()
      f.prizes = { faire_tiger = 1700000000, faire_tophat = 1700000000, faire_prowler = 1700000000, faire_nope = 5 }
      f.decks = { elementals = 1700000000 }
      f.gilded = { portals = 1700000000, junk = 1 }
      for _, cl in ipairs(T.CLASSES) do
        local o = T:Owned(cl.key)
        for _, id in ipairs({ "faire_skin_tiger", "set_dmf_tophat", "faire_card_maelstrom", "faire_halo_portals" }) do o[id] = nil end
      end
      T:CompanionState().owned.dmprowler = nil
    ''')
    save = lua.execute(SER)
    l2 = load_addon(login=False)
    l2.execute("TapCatForeverDB = " + save)
    l2.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
    r2 = l2.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local f = T:FaireState()
      ck(f.prizes.faire_nope == nil and f.gilded.junk == nil, "junk prizes cleaned")
      for _, cl in ipairs(T.CLASSES) do
        local o = T:Owned(cl.key)
        ck(o.faire_skin_tiger and o.set_dmf_tophat and o.faire_card_maelstrom and o.faire_halo_portals, "an older save's prizes reach the " .. cl.key)
      end
      ck(T:CompanionState().owned.dmprowler, "an older save's companion")
      return table.concat(fails, "\n  ")
    ''')
    if r2:
        fails.append(r2)
    assert not fails, "faire content section:\n  " + "\n  ".join(fails)
    print("faire content section (the Darkmoon Carnival set: 8 Epic pieces, never in chests; 4 Darkmoon Card looks and 4 Tarot Halos "
          "for every cat; the first 4 featured Legendaries, companions with real cat displays and sizes; %s Compendium lines in plain "
          "English with honest odds; whole set drawn within budget; older saves; the test boost; art files): all checks passed" % nlines)

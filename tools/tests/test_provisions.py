# 1.7.17 Expedition Provisions and Field Hauls (Provisions.lua, UI_Provisions.lua, hooks in Expeditions.lua,
# PartyExpeditions.lua, UI_Expeditions.lua, UI_PartyExpeditions.lua and Bag.lua).
# Solo: a supply crate packed from the sending cats' own bags (Field Kit: bandages of the trip's tier or
# better and dishes, +6% success, never past 97%; Hearty Picnic: dishes and potions, +25% XP; Lucky Charm
# Sack: rare finds and daily materials, one extra chest roll on trips of 2 hours or more). Its size grows
# with the trip; a crate the cats can't pack, or one that can't help, refuses the trip and takes nothing.
# Field hauls: on success each cat brings home its own family's materials from the place (tier 7-9 from
# the raids), more for longer trips, into its own bag; nothing on a failure. Old saves load.
# Party: a Field Kit adds 5% to the Power that is sent with the invite and the answer, so every client
# stores the same Power and chance; the goods are packed when it sets out; picnic, sack and haul at claim.
# The page: the picker on both views, the row and slot tooltips, plain text.
# Run on its own (from tools/):  see tools/tests/README.md
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, HERE)


def ck(c, m):
    if not c: raise AssertionError("provisions: " + m)


def check(seed, load_addon):
    _solo(seed, load_addon)
    _party(seed, load_addon)
    _boosts(seed, load_addon)
    _text()
    print("provisions section (solo crates: kit, picnic, sack, sizes, tiers, refusals, a picked crate that can't help stays home; "
          "field hauls by family; old saves; party Power x1.05 sent before the invite, the same on both clients, its goods held "
          "from the invite and given back when it doesn't set out; test boosts; the page; plain text): all checks passed")


def _solo(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local _t = 1900000000
      time = function() return _t end
      GetServerTime = function() return _t end
      local st = T.db.expeditions or { active = {} }
      T.db.expeditions = st; st.active = {}; st.group = nil
      for _, cl in ipairs(T.CLASSES) do T:CD(cl.key).level = 40 end
      local function S(c) return T:ProfState(c) end
      local function clear(c) local s = S(c); for k in pairs(s.mats) do s.mats[k] = nil end end
      for _, cl in ipairs(T.CLASSES) do clear(cl.key) end
      local party = { "MAGE", "ROGUE", "WARRIOR" }   -- cloth, skinning, mining

      -- sizes and tiers
      local function need(kind, dur, what)
        for _, n in ipairs(T.ProvisionNeeds(kind, dur)) do if n[1] == what then return n[2] end end
      end
      ck(need("kit", 7200, "bandage") == 20 and need("kit", 7200, "dish") == 5, "a 2 hour Field Kit: 20 bandages and 5 dishes")
      ck(need("kit", 900, "bandage") == 8 and need("kit", 24 * 3600, "bandage") == 70, "smaller for short trips, bigger for long ones: "
        .. need("kit", 900, "bandage") .. " " .. need("kit", 24 * 3600, "bandage"))
      ck(need("picnic", 7200, "dish") == 10 and need("picnic", 7200, "potion") == 2, "a 2 hour picnic: 10 dishes and 2 potions")
      ck(need("sack", 7200, "rare") == 1 and need("sack", 7200, "daily") == 1 and need("sack", 24 * 3600, "rare") == 3, "the sack")
      ck(T.ProvisionBandageTier(700) == 1 and T.ProvisionBandageTier(3400) == 5 and T.ProvisionBandageTier(12500) == 9, "bandage tiers by the Power a trip needs")

      -- nothing picked: as before
      ck(T:ProvisionPick("solo") == nil and T:ProvisionPick("party") == nil, "no crate picked on an old save")
      assert(T:StartExpedition("sm", party))
      ck(st.active[1].crate == nil, "no crate")
      ck(T:RecallExpedition(1), "called back")

      -- Field Kit: missing goods refuse the trip and take nothing
      S("MAGE").mats.b_linen = 500             -- below Silk: Scarlet Monastery won't take it
      S("ROGUE").mats.d_wolf = 3
      local ok, why = T:StartExpedition("sm", party, "kit")
      ck(not ok and why and why:find("20 bandages", 1, true) and why:find("Silk Bandage or better", 1, true) and why:find("2 dishes", 1, true),
        "missing goods: " .. tostring(why))
      ck(#st.active == 0 and S("MAGE").mats.b_linen == 500 and S("ROGUE").mats.d_wolf == 3, "nothing taken, nothing sent")
      -- with enough, from several cats, the lowest fitting tier and the cheapest dishes first
      S("MAGE").mats.b_silk = 12; S("WARRIOR").mats.b_runecloth = 30
      S("WARRIOR").mats.d_feast = 4; S("ROGUE").mats.d_stew = 5
      local base = T:ExpeditionChance(T:PartyPower(party), T.EXPEDITION_BY_KEY.sm.rec)
      local shown, kit = T:ProvisionSoloChance(T.EXPEDITION_BY_KEY.sm, party, base)
      ck(not kit and shown == base, "the page shows no kit bonus without a kit picked")
      T:SetProvisionPick("solo", "kit")
      shown, kit = T:ProvisionSoloChance(T.EXPEDITION_BY_KEY.sm, party, base)
      ck(base >= 0.97 or (kit and math.abs(shown - math.min(0.97, base + 0.06)) < 1e-9), "the page shows the kit's chance")
      if base >= 0.97 then T:CD("MAGE").level = 1; T:CD("ROGUE").level = 1; T:CD("WARRIOR").level = 1
        base = T:ExpeditionChance(T:PartyPower(party), T.EXPEDITION_BY_KEY.sm.rec) end
      ok, why = T:StartExpedition("sm", party, "kit")
      ck(ok, "the kit is packed: " .. tostring(why))
      local ex = st.active[1]
      ck(ex and ex.crate == "kit" and math.abs(ex.chance - math.min(0.97, base + 0.06)) < 1e-9, "+6% chance: " .. tostring(ex and ex.chance) .. " from " .. base)
      ck(S("MAGE").mats.b_silk == 0 and S("WARRIOR").mats.b_runecloth == 22 and S("MAGE").mats.b_linen == 500, "Silk first, then Runecloth; Linen stays")
      ck(S("ROGUE").mats.d_wolf == 0 and S("ROGUE").mats.d_stew == 3 and S("WARRIOR").mats.d_feast == 4, "the cheapest dishes first: "
        .. S("ROGUE").mats.d_wolf .. " " .. S("ROGUE").mats.d_stew .. " " .. S("WARRIOR").mats.d_feast)
      ck(T.db.stats.provisionsPacked == 1, "counted")
      ck(T:RecallExpedition(1), "called back: the kit is used up")
      ck(S("WARRIOR").mats.b_runecloth == 22, "not given back")
      for _, cl in ipairs(T.CLASSES) do T:CD(cl.key).level = 40 end

      -- the cap: a kit can't help a party that is already at 97%
      local real = T.ExpeditionChance
      T.ExpeditionChance = function() return 0.97 end
      ok, why = T:StartExpedition("sm", party, "kit")
      ck(not ok and why:find("as high as they go", 1, true) and #st.active == 0, "already at the top: " .. tostring(why))
      T.ExpeditionChance = function() return 0.95 end
      S("MAGE").mats.b_silk = 100; S("MAGE").mats.d_wolf = 100
      ok = T:StartExpedition("sm", party, "kit")
      ck(ok and st.active[1].chance == 0.97, "never past 97%: " .. tostring(st.active[1] and st.active[1].chance))
      T:RecallExpedition(1)
      T.ExpeditionChance = real

      -- the kit picked for every trip: a trip already at 97% goes without it, says so, and takes nothing
      T.ExpeditionChance = function() return 0.97 end
      local silkKeep = S("MAGE").mats.b_silk
      local chat0 = #_notes
      ok, why = T:StartExpedition("sm", party, "kit", true)
      ck(ok and st.active[1] and st.active[1].crate == nil and S("MAGE").mats.b_silk == silkKeep, "the picked kit stays home at 97%: " .. tostring(why))
      local line = table.concat(_notes, "\n", chat0 + 1)
      ck(line:find("Your cats go without a Field Kit this time", 1, true) and line:find("as high as they go", 1, true), "and says so: " .. line)
      T:RecallExpedition(1)
      T.ExpeditionChance = real

      -- Lucky Charm Sack: 2 hours or more; rare finds and daily materials from the biggest pile
      S("MAGE").mats.essundeath = 2; S("ROGUE").mats.warbear = 5; S("WARRIOR").mats.arcanite = 1
      ok, why = T:StartExpedition("dm", party, "sack")
      ck(not ok and why:find("2 hours", 1, true) and #st.active == 0, "no sack on a 1 hour trip: " .. tostring(why))
      -- picked for every trip, the sack stays home on the Deadmines and the trip goes
      chat0 = #_notes
      ok, why = T:StartExpedition("dm", party, "sack", true)
      ck(ok and st.active[1].crate == nil and S("ROGUE").mats.warbear == 5, "the picked sack stays home on a 1 hour trip: " .. tostring(why))
      line = table.concat(_notes, "\n", chat0 + 1)
      ck(line:find("Your cats go without a Lucky Charm Sack this time", 1, true), "and says so: " .. line)
      T:RecallExpedition(1)
      -- missing goods still refuse a picked crate
      ok, why = T:StartExpedition("brd", { "PRIEST", "DRUID", "HUNTER" }, "sack", true)
      ck(not ok and why:find("rare find", 1, true) and #st.active == 0, "missing goods refuse the trip: " .. tostring(why))
      ok, why = T:StartExpedition("sm", party, "sack")
      ck(ok and st.active[1].crate == "sack", "a sack on Scarlet Monastery: " .. tostring(why))
      ck(S("ROGUE").mats.warbear == 4 and S("MAGE").mats.essundeath == 2 and S("WARRIOR").mats.arcanite == 0, "the biggest pile of finds")
      ok, why = T:StartExpedition("brd", { "PRIEST", "DRUID", "HUNTER" }, "sack")
      ck(not ok and why:find("rare find", 1, true), "no finds, no sack: " .. tostring(why))
      -- claimed: one more chest roll on a win, and the haul
      _t = _t + 3 * 3600
      local chests0 = T:ChestCount()
      st.active[1].chance = 1
      local real2 = T.ExpeditionBonusChance
      T.ExpeditionBonusChance = function() return 1 end
      local e = T.EXPEDITION_BY_KEY.sm
      local realChest = e.chest; e.chest = { "strong", 0 }
      local realD = e.dchest; e.dchest = nil
      T.RollSkinSource = T.RollSkinSource and function() end
      local silk0, mw0, hl0, iron0 = S("MAGE").mats.silk or 0, S("MAGE").mats.mageweave or 0, S("ROGUE").mats.heavyleather or 0, S("WARRIOR").mats.iron or 0
      -- (1.8.0) a roll that used to be a Cat Treat Pouch pays Prize Tickets for the Ticket Jar
      local tix, AT = 0, T.AwardChestOrTickets
      T.AwardChestOrTickets = function(self, key, ...) if key == "pouch" then tix = tix + 1 end; return AT(self, key, ...) end
      ck(T:ClaimExpedition(1) == true, "a win")
      T.AwardChestOrTickets = AT
      ck(T:ChestCount() + tix == chests0 + e.rolls + 1, "the sack's extra roll: " .. (T:ChestCount() - chests0) .. " chests, " .. tix .. " tickets")
      e.chest, e.dchest = realChest, realD
      T.ExpeditionBonusChance = real2
      -- field hauls: each cat its own family's goods, within the 0.8 to 1.2 roll of the real rate
      -- (each material rounds on its own: at least floor(0.8 x), at most floor(1.2 x) + 1)
      local function bounds(fam)
        local lo, hi = 0, 0
        for _, x in ipairs(T.FieldHaulFor("sm", fam, 2)) do
          lo = lo + math.floor(x[2] * 0.8); hi = hi + math.floor(x[2] * 1.2) + 1
        end
        return lo, hi
      end
      local clo, chi = bounds("cloth")
      ck(clo >= 24 and chi <= 41, "Scarlet Monastery's cloth runs at the Mageweave rate (16 an hour): " .. clo .. " to " .. chi)
      local cloth = (S("MAGE").mats.silk or 0) - silk0 + (S("MAGE").mats.mageweave or 0) - mw0
      ck(cloth >= clo and cloth <= chi, "the Mage's cloth from Scarlet Monastery: " .. cloth .. " (" .. clo .. " to " .. chi .. ")")
      local hl = (S("ROGUE").mats.heavyleather or 0) - hl0
      local llo, lhi = bounds("skinning")
      ck(hl >= llo and hl <= lhi, "the Rogue's leather: " .. hl .. " (" .. llo .. " to " .. lhi .. ")")
      local iron = (S("WARRIOR").mats.iron or 0) - iron0
      local mlo, mhi = bounds("mining")
      ck(iron >= mlo and iron <= mhi, "the Warrior's ore: " .. iron .. " (" .. mlo .. " to " .. mhi .. ")")
      ck((S("MAGE").mats.iron or 0) == 0 and (S("WARRIOR").mats.silk or 0) == 0, "no other family's goods")
      ck((T.db.stats.haulMats or 0) >= hl + iron, "counted")

      -- a raid: top-tier goods for cats without the top spots; a failure brings none
      T:SetProvisionPick("solo", nil)
      for _, c in ipairs(party) do clear(c) end
      assert(T:StartExpedition("naxx", party))
      _t = _t + 25 * 3600
      st.active[1].chance = 1
      ck(T:ClaimExpedition(1) == true, "Naxxramas won")
      local m = S("MAGE").mats
      ck((m.wartorn or 0) >= 15 and (m.ironweb or 0) >= 15, "Wartorn Cloth and Ironweb Silk: " .. tostring(m.wartorn) .. " " .. tostring(m.ironweb))
      ck((S("WARRIOR").mats.elementium or 0) >= 15 and (S("WARRIOR").mats.obsidian or 0) >= 15, "Elementium and Obsidian")
      ck((S("ROGUE").mats.silithid or 0) >= 30, "Silithid Carapace: " .. tostring(S("ROGUE").mats.silithid))
      for _, c in ipairs(party) do clear(c) end
      assert(T:StartExpedition("naxx", party))
      _t = _t + 25 * 3600
      st.active[1].chance = 0
      ck(T:ClaimExpedition(1) == false, "Naxxramas failed")
      ck(next(S("MAGE").mats) == nil and next(S("WARRIOR").mats) == nil, "no haul on a failure")
      -- the rare find from Blackwing Lair is the Black Dragonscale
      local list, chance, rare = T.FieldHaulFor("bwl", "skinning", 12)
      ck(#rare == 1 and rare[1].key == "blackscale" and chance > 0 and chance <= 0.25, "Blackwing Lair's rare find")
      -- party places map to a haul
      ck(T.FieldHaulKey("aq40") == "aq40" and T.FieldHaulKey("scholo") ~= nil and T.FieldHaulKey("rfc") == "westfall" and T.FieldHaulKey("scholo") == "brd", "party places: " .. tostring(T.FieldHaulKey("scholo")))
      for _, p in ipairs(T:GroupExpPlaces()) do
        for _, f in ipairs(T.FAMILY_KEYS) do
          local l = T.FieldHaulFor(p.key, f, 1)
          if #l == 0 then ck(false, "a haul for " .. p.key .. " " .. f) end
          for _, x in ipairs(l) do if not T.MAT_BY_KEY[x[1]] then ck(false, "a real material: " .. x[1]) end end
        end
      end

      -- Hearty Picnic: +25% XP, also on a failure
      T:SetProvisionPick("solo", "picnic")
      for _, c in ipairs(party) do T:CD(c).level = 10; T:CD(c).xp = 0 end
      S("MAGE").mats.d_wolf = 50; S("MAGE").mats.p_lion = 10
      ok, why = T:StartExpedition("elwynn", party, "picnic")
      ck(ok and S("MAGE").mats.d_wolf == 50 - 4 and S("MAGE").mats.p_lion == 9, "a small picnic for 15 minutes: " .. tostring(why) .. " " .. S("MAGE").mats.d_wolf)
      _t = _t + 3600
      st.active[1].chance = 0
      local function xpOf(c) return T:CD(c).level * 1e6 + T:CD(c).xp end
      local x0 = xpOf("MAGE")
      T.PurrMult = nil
      T:ClaimExpedition(1)
      local gained = T:CD("MAGE").level == 10 and (T:CD("MAGE").xp) or nil
      local base = math.floor(15 * 5 * 0.5)
      ck(gained == nil or gained == base + math.floor(base * 0.25), "picnic XP on a failure: " .. tostring(gained))
      local said = false
      for _, l in ipairs(_notes or {}) do if tostring(l):find("Hearty Picnic kept the party cheerful: +" .. math.floor(base * 0.25) .. " XP", 1, true) then said = true end end
      ck(said, "the picnic says what it gave")
      for _, c in ipairs(party) do T:CD(c).level = T.MAX_LEVEL end
      ok, why = T:StartExpedition("elwynn", party, "picnic")
      ck(not ok and why:find("highest level", 1, true), "no picnic for cats at the top: " .. tostring(why))
      local dish0 = S("MAGE").mats.d_wolf
      ok, why = T:StartExpedition("elwynn", party, "picnic", true)
      ck(ok and st.active[1].crate == nil and S("MAGE").mats.d_wolf == dish0, "the picked picnic stays home for cats at the top: " .. tostring(why))
      st.active = {}

      -- an old save: a trip from before 1.7.17 is claimed as before
      for _, c in ipairs(party) do T:CD(c).level = 40 end
      st.active = { { key = "sm", members = { "MAGE", "ROGUE", "WARRIOR" }, start = _t - 7200, finish = _t - 1, power = 100, chance = 1 } }
      st.crateSolo = "nonsense"
      ck(T:ProvisionPick("solo") == nil, "an unknown crate reads as none")
      ck(T:ClaimExpedition(1) == true, "an old trip claims and hauls")
      ck(T:MatUses("b_silk")[1] ~= nil, "bandages: used for")
      local uses = table.concat(T:MatUses("warbear"), ",")
      ck(uses:find("Lucky Charm Sack", 1, true), "rare finds go in a sack: " .. uses)

      -- the page
      st.crateSolo = nil
      for _, cl in ipairs(T.CLASSES) do T:CD(cl.key).level = 40 end
      if not T.window then T:CreateWindow() end
      local win = T.window
      win:Show(); win:SelectTab(4); win:Refresh()
      local prov = win.expProvisions
      ck(prov and #prov.btns == 3, "the crate picker on the Solo view")
      prov.btns[1]:GetScript("OnClick")(prov.btns[1])
      ck(T:ProvisionPick("solo") == "kit", "click: the Field Kit is picked")
      prov.btns[1]:GetScript("OnClick")(prov.btns[1])
      ck(T:ProvisionPick("solo") == nil, "click again: none")
      prov.btns[3]:GetScript("OnClick")(prov.btns[3])
      ck(T:ProvisionPick("solo") == "sack", "the sack")
      local lines = {}
      local oldAdd, oldDouble = GameTooltip.AddLine, GameTooltip.AddDoubleLine
      GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
      GameTooltip.AddDoubleLine = function(_, a, b) lines[#lines + 1] = tostring(a) .. " " .. tostring(b) end
      for _, b in ipairs(prov.btns) do b:GetScript("OnEnter")(b) end
      win.party = { MAGE = true, ROGUE = true, WARRIOR = true }
      win:Refresh()
      T.UI.FieldHaulTip(GameTooltip, "naxx", { "MAGE" })
      T.UI.ProvisionTripTip(GameTooltip, "kit", { "MAGE", "ROGUE", "WARRIOR" }, 7200, 3400, 0.5)
      T.UI.ProvisionTripTip(GameTooltip, "sack", { "MAGE", "ROGUE", "WARRIOR" }, 900, 700)
      GameTooltip.AddLine, GameTooltip.AddDoubleLine = oldAdd, oldDouble
      local all = table.concat(lines, "\n")
      ck(all:find("Field haul on success", 1, true) and all:find("Wartorn Cloth Scrap", 1, true), "the haul line")
      ck(not all:find("Elementium", 1, true), "only the Mage's family on the haul line")
      ck(all:find("Silk Bandage or better", 1, true) and all:find("2 hours", 1, true), "the trip lines")
      ck(not all:find("!", 1, true) and not all:find("\226\128\148", 1, true), "plain text: " .. all)
      -- Send with the sack picked on Elwynn Forest (15 minutes): the trip goes, without the sack
      T:SetProvisionPick("solo", "sack")
      st.active = {}
      win.party = { MAGE = true, ROGUE = true, WARRIOR = true }
      win:Refresh()
      local erow
      for _, r in ipairs(win.expTripRows or {}) do if r.exp and r.exp.key == "elwynn" then erow = r end end
      if erow and erow.go then
        erow.go:GetScript("OnClick")(erow.go)
        ck(#st.active == 1 and st.active[1].key == "elwynn" and st.active[1].crate == nil, "Send works with the sack picked on a short trip")
        ck(T:ProvisionPick("solo") == "sack", "and the pick stays")
      else
        ck(false, "the Elwynn Forest row and its Send button")
      end
      -- the solo picker shows the solo effect only
      lines = {}
      GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
      prov.btns[1]:GetScript("OnEnter")(prov.btns[1])
      GameTooltip.AddLine = oldAdd
      all = table.concat(lines, "\n")
      ck(all:find("+6% chance", 1, true) and not all:find("Power", 1, true), "the solo picker's Field Kit: " .. all)
      -- a trip under way shows its crate
      T:SetProvisionPick("solo", nil)
      S("MAGE").mats.b_silk = 100; S("MAGE").mats.d_wolf = 100
      st.active = {}
      local real3 = T.ExpeditionChance; T.ExpeditionChance = function() return 0.5 end
      assert(T:StartExpedition("sm", party, "kit"))
      T.ExpeditionChance = real3
      win:Refresh()
      ck(win.expRows[1].crate:IsShown() and win.expRows[1].crate.kind == "kit", "the row shows the crate")
      return table.concat(fails, "; ")
    ''')
    if r: raise AssertionError("provisions (solo): " + r)


def _party(seed, load_addon):
    import test_party_expeditions as P
    net = P.Net(load_addon, seed)
    net.add("Alice", cls="MAGE", level=40)
    net.add("Bob", cls="WARRIOR", level=40)
    net.group(["Alice", "Bob"])
    plain = net.ex("Alice", "return TapCatForever:GroupExpPower({ 'MAGE' })")
    # Alice packs a Field Kit for Blackrock Depths (Mageweave bandages or better), Bob takes nothing
    net.ex("Alice", '''local T = TapCatForever; local s = T:ProfState("MAGE")
      s.mats.b_mageweave = 100; s.mats.b_linen = 100; s.mats.d_wolf = 50; s.mats.p_lion = 10
      T:SetProvisionPick("party", "kit")''')
    boosted = net.ex("Alice", "return TapCatForever:GroupExpPower({ 'MAGE' }, 'brd', 5)")
    ck(boosted == int(plain * 1.05), "a Field Kit adds 5%% Power: %s -> %s" % (plain, boosted))
    ck(net.ex("Alice", "return TapCatForever:GroupExpPower({ 'MAGE' }, 'brd', 5)") == boosted, "the same every time")
    ok = net.ex("Alice", 'return (TapCatForever:GroupExpInvite("brd", 5, 1, { "MAGE" }))')
    ck(ok, "Alice invites")
    net.pump(1)
    g1 = net.gmsgs("G1")
    ck(len(g1) == 1 and g1[0].endswith(";%d;M" % boosted), "the invite carries the boosted Power: %s" % g1)
    # the goods are packed and held as the invite goes out, so they can't be sold and the boost kept
    bw = "TapCatForever:ProfState('MAGE').mats.b_mageweave"
    ck(net.ev("Alice", bw) == 100 - 29 and net.ev("Alice", "TapCatForever:ProfState('MAGE').mats.b_linen") == 100,
       "a 4 hour kit: 29 Mageweave bandages held at the invite, Linen stays (%s)" % net.ev("Alice", bw))
    ck(net.ev("Alice", "TapCatForever:ProvisionHold().kind") == "kit", "held for the invite")
    ck(net.ex("Alice", "return TapCatForever:GroupExpPower({ 'MAGE' }, 'brd', 5)") == boosted, "the Power shown while it waits is still boosted")
    ck(net.ev("Alice", "TapCatForever.db.stats.provisionsPacked or 0") == 0, "not counted before it sets out")
    ck(net.ex("Bob", "return (TapCatForever:GroupExpAnswer(true))"), "Bob accepts")
    net.pump(3)
    for k in ("id", "power", "chance", "seed"):
        ck(net.ev("Alice", "_g(%r)" % k) == net.ev("Bob", "_g(%r)" % k), "same %s on both" % k)
    ck(net.ev("Alice", "_g('crate')") == "kit" and net.ev("Bob", "_g('crate')") is None, "Alice's crate is hers only")
    ck(net.ev("Alice", bw) == 100 - 29, "taken once, not again at the start (%s)" % net.ev("Alice", bw))
    ck(net.ev("Alice", "TapCatForever:ProvisionHold()") is None and net.ev("Alice", "TapCatForever.db.stats.provisionsPacked") == 1,
       "used up and counted when it set out")
    # it comes home: both win (forced), each gets its own haul
    net.pump(4 * 3600, dt=600)
    for n, cls, mat in (("Alice", "MAGE", "runecloth"), ("Bob", "WARRIOR", "darkiron")):
        net.ex(n, "TapCatForever.db.expeditions.group.chance = 1000")
        before = net.ev(n, "TapCatForever:ProfState('%s').mats.%s or 0" % (cls, mat))
        ck(net.ex(n, "return TapCatForever:GroupExpClaim()") is True, "%s wins" % n)
        got = net.ev(n, "TapCatForever:ProfState('%s').mats.%s or 0" % (cls, mat)) - before
        ck(got > 0, "%s's cat brings home %s: %d" % (n, mat, got))
    # called off: the held goods go back into the bags
    net.ex("Alice", "TapCatForever.db.expeditions.group = nil")
    net.ex("Bob", "TapCatForever.db.expeditions.group = nil")
    net.ex("Alice", 'TapCatForever:SetProvisionPick("party", "kit")')
    have = net.ev("Alice", bw)
    ck(net.ex("Alice", 'return (TapCatForever:GroupExpInvite("brd", 5, 1, { "MAGE" }))'), "Alice invites again")
    net.pump(1)
    ck(net.ev("Alice", bw) == have - 29, "held again")
    chat0 = net.ev("Alice", "#_notes")
    ck(net.ex("Alice", "return TapCatForever:GroupExpWithdraw()"), "Alice calls it off")
    net.pump(2)
    ck(net.ev("Alice", bw) == have and net.ev("Alice", "TapCatForever:ProvisionHold()") is None, "the kit's goods are back (%s)" % net.ev("Alice", bw))
    said = net.ex("Alice", "return table.concat(_notes, ' | ', %d + 1)" % chat0)
    ck("Field Kit went back into your cats' bags" in said, "and says so: %s" % said)
    net.pump(40)
    # Bob packs a picnic with his answer; Alice calls it off and Bob's goods come back
    net.ex("Bob", """local T = TapCatForever; local s = T:ProfState("WARRIOR")
      s.mats.d_wolf = 30; s.mats.p_lion = 10; T:SetProvisionPick("party", "picnic")""")
    net.ex("Alice", 'TapCatForever:SetProvisionPick("party", nil)')
    ck(net.ex("Alice", 'return (TapCatForever:GroupExpInvite("brd", 5, 1, { "MAGE" }))'), "Alice invites a third time")
    net.pump(1)
    ck(net.ex("Bob", "return (TapCatForever:GroupExpAnswer(true))"), "Bob accepts with a picnic")
    ck(net.ev("Bob", "TapCatForever:ProfState('WARRIOR').mats.d_wolf") == 30 - 15 and net.ev("Bob", "_inv('crate')") == "picnic",
       "Bob's picnic is held as he answers: %s" % net.ev("Bob", "TapCatForever:ProfState('WARRIOR').mats.d_wolf"))
    ck(net.ex("Bob", "return (TapCatForever:GroupExpAnswer(true))"), "Bob answers again (new cats)")
    ck(net.ev("Bob", "TapCatForever:ProfState('WARRIOR').mats.d_wolf") == 15, "held once, not twice (15 dishes for 4 hours)")
    net.ex("Alice", "TapCatForever:GroupExpWithdraw()")
    net.pump(2)
    ck(net.ev("Bob", "TapCatForever:ProfState('WARRIOR').mats.d_wolf") == 30 and net.ev("Bob", "TapCatForever:ProvisionHold()") is None,
       "called off: Bob's dishes are back")
    # a hold left over from before a reload goes back too
    net.ex("Bob", """local T = TapCatForever; T:ProfState("WARRIOR").mats.d_wolf = 25
      T.db.expeditions.provHold = { id = "abcdef", kind = "picnic", place = "brd", len = 5, takes = { { "WARRIOR", "d_wolf", 5 } } }""")
    net.pump(1)
    ck(net.ev("Bob", "TapCatForever:ProfState('WARRIOR').mats.d_wolf") == 30, "a stale hold goes back")
    net.pump(40)
    # a party sack on a short trip: the cats will go without it, and say so before anyone goes
    net.ex("Alice", 'TapCatForever:SetProvisionPick("party", "sack")')
    ck(net.ex("Alice", "return TapCatForever:ProvisionPartyCrate({ 'MAGE' }, 'brd', 1)") is None, "no sack on 15 minutes")
    ck(net.ex("Alice", "return TapCatForever:GroupExpPower({ 'MAGE' }, 'brd', 1)") == plain, "and no extra Power")
    chat0 = net.ev("Alice", "#_notes")
    ck(net.ex("Alice", 'return (TapCatForever:GroupExpInvite("brd", 1, 1, { "MAGE" }))'), "Alice invites for 15 minutes")
    said = net.ex("Alice", "return table.concat(_notes, ' | ', %d + 1)" % chat0)
    ck("Your cats will go without a Lucky Charm Sack." in said and "went without" not in said, "future tense at the invite: %s" % said)
    ck(net.ev("Alice", "TapCatForever:ProvisionHold()") is None, "nothing held")
    net.ex("Alice", "TapCatForever:GroupExpWithdraw()")
    net.pump(2)
    # the Party view: the picker and the slot
    net.ex("Alice", "TapCatForever:ToggleWindow(); local w = TapCatForever.window; w:SelectTab(4); w.expView = 'party'; w:Refresh()")
    ck(net.ev("Alice", "TapCatForever.window.expPartyProvisions ~= nil and #TapCatForever.window.expPartyProvisions.btns == 3"), "the picker on the Party view")
    net.ex("Alice", "local b = TapCatForever.window.expPartyProvisions.btns[2]; b:GetScript('OnClick')(b)")
    ck(net.ev("Alice", "TapCatForever:ProvisionPick('party')") == "picnic", "picked on the Party view")
    ck(net.ev("Alice", "TapCatForever:ProvisionPick('solo')") is None, "the Solo pick is its own")
    # the party slot's tooltip shows the party effect only
    tip = net.ex("Alice", """local lines = {}
      local old = GameTooltip.AddLine
      GameTooltip.AddLine = function(_, t) lines[#lines + 1] = tostring(t) end
      local b = TapCatForever.window.expPartyProvisions.btns[1]; b:GetScript("OnEnter")(b)
      GameTooltip.AddLine = old
      return table.concat(lines, " | ")""")
    ck("+5% to your Power" in tip and "+6% chance" not in tip, "the party Field Kit tooltip: %s" % tip)


def _boosts(seed, load_addon):
    lua = load_addon()
    lua.execute("math.randomseed(%d)" % seed)
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      T.db.ui.testMode = true
      local keys = {}
      for _, b in ipairs(T.TEST_BOOSTS) do if b.group == "Expeditions" then keys[b.key] = b end end
      ck(keys.provgoods and keys.provgoods.all and keys.exphome, "the Expeditions boosts are registered")
      for _, cl in ipairs(T.CLASSES) do T:CD(cl.key).level = 40 end
      local party = { "MAGE", "ROGUE", "WARRIOR" }
      for _, c in ipairs(party) do local s = T:ProfState(c); for k in pairs(s.mats) do s.mats[k] = nil end end
      ck(T:TestBoost("provgoods"), "crate goods boost runs")
      local m = T:ProfState("ROGUE").mats
      ck((m.b_runecloth or 0) >= 50 and (m.d_wolf or 0) >= 50 and (m.p_lion or 0) >= 50, "bandages, dishes and potions")
      local rare, daily = 0, 0
      for k in pairs(T.RARE_FIND_BY_KEY) do rare = rare + (m[k] or 0) end
      for k in pairs(T.DAILY_MATS) do daily = daily + (m[k] or 0) end
      ck(rare > 0 and daily > 0, "rare finds and daily materials")
      -- every crate packs on a long trip after the boost
      for _, kind in ipairs({ "kit", "picnic", "sack" }) do
        ck(T:ProvisionPlan(kind, party, 24 * 3600, 12500) ~= nil, "a day-long " .. kind .. " packs after the boost")
      end
      local st = T.db.expeditions or { active = {} }
      T.db.expeditions = st; st.active = {}
      ck(not T:TestBoost("exphome"), "nothing under way: the boost says it didn't apply")
      assert(T:StartExpedition("naxx", party, "sack"))
      ck(T:TestBoost("exphome") and time() >= st.active[1].finish, "a trip under way is home")
      ck(T:ClaimExpedition(1) ~= nil, "and can be claimed")
      return table.concat(fails, "; ")
    ''')
    if r: raise AssertionError("provisions (boosts): " + r)


def _text():
    for fn in ("Provisions.lua", "UI_Provisions.lua"):
        src = open(os.path.join(ROOT, fn), encoding="utf-8").read()
        ck("—" not in src, "no em dashes in " + fn)
        for line in src.splitlines():
            code = line.split("--")[0]
            ck("!" not in code.replace("~=", ""), "no exclamation marks in %s: %s" % (fn, line.strip()))
    note = os.path.join(ROOT, "notes", "1.7.17", "provisions.md")
    ck(os.path.exists(note), "patch notes written")
    txt = open(note, encoding="utf-8").read()
    ck(txt.startswith("**") and "!" not in txt and "—" not in txt, "patch notes are plain")


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import test_harness
    check(int(sys.argv[1]) if len(sys.argv) > 1 else 1, test_harness.load_addon)

# 1.7.13 Renown counts once. A click by hand boosted by Sharp Tools, a glint or a rich spot used to add
# its extra gold through Renown a second time, so income grew with Renown squared and a cat could reach
# millions of Renown in about a week. Now every click pays ToolGold x (1 + 2% x Renown) x boost, at any
# Renown. Also: the computer's clock moved back and forward again no longer pays the other cats a
# second day of offline work, and Buy Max never runs away with huge Trade Gold.
def check(seed, load_addon):
    lua = load_addon()
    r = lua.execute(r'''
      local T = TapCatForever
      local fails = {}
      local function ck(c, m) if not c then fails[#fails + 1] = m end end
      local f = T:MainProf()
      local s = T:ProfState()
      local function click(R, sharp, glintOn)
        s.renown = R
        local perks = T.DepthState and T.DepthState(T).perks
        if perks then perks.sharptools = sharp end
        T.glitchForce = false
        T.WorkshopTest.reset()
        if glintOn then T.WorkshopTest.setGlint({ fam = f, i = 1, ends = GetTime() + 10 }) end
        T.toolNext = T.toolNext or {}; T.toolNext[f] = 0
        local base = T:ToolGold(f, 1)
        local before = s.lifetime
        ck(T:GatherClick(f, 1), "the click works")
        -- (1.9.3) the glint combo multiplies what the click gathers too, counting a glint just hit (the combo
        -- carries on from one glint click here to the next)
        local mult = (1 + 0.25 * sharp) * (glintOn and T.GLINT_MULT or 1) * T.GlintGatherComboMult(T:WorkshopCombo())   -- (the gathering step and cap)
        local want = base * (1 + 0.02 * R) * mult
        local got = s.lifetime - before
        return got / want
      end
      for _, R in ipairs({ 0, 1000, 1e6 }) do
        for _, case in ipairs({ { 0, false }, { 4, false }, { 0, true }, { 4, true } }) do
          local ratio = click(R, case[1], case[2])
          ck(math.abs(ratio - 1) < 1e-6, string.format("Renown %d, Sharp Tools %d, glint %s: pays %.4f times what it should", R, case[1], tostring(case[2]), ratio))
        end
      end
      s.renown = 0
      -- the clock trick: another cat's last moment ahead of the clock (it went back): no catch-up until real time passes it
      local other = T.db.class == "MAGE" and "WARRIOR" or "MAGE"
      local o = T:ProfState(other)
      local serverNow = T.ProfNow()
      o.last = serverNow + 86400
      local g0 = o.gold
      T:ProfCatchUp()
      ck(o.last == serverNow + 86400 and o.gold == g0, "a clock that went back pays nothing and keeps the counted time")
      -- Buy Max with enormous Trade Gold stays a sane count
      s.gold = 1e300
      ck(T:OpMaxBuy(f, 1) <= 1e6, "Buy Max stays bounded: " .. tostring(T:OpMaxBuy(f, 1)))
      s.gold = 0
      return table.concat(fails, "; ")
    ''')
    if r:
        raise AssertionError("renown once: " + r)
    print("renown once section (clicks with Sharp Tools and glints pay Renown once at Renown 0, 1,000 and 1,000,000; a clock moved back pays nothing twice; Buy Max bounded): all checks passed")

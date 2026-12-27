-- TapCatForever: class abilities the cat learns with TapCoins and uses in Adventure.
--
-- type: nuke (x DPS to target), aoe (x DPS to every enemy), dot (x DPS over dur),
--       heal (% max HP), shield (absorb % max HP), buff (+% damage for dur),
--       defense (-% damage taken for dur), stun (enemies can't attack for dur),
--       execute (x DPS when target is below 20%), drain (x DPS and heal % max HP),
--       passive (+% damage always), ward (-% damage taken always)
local ADDON, TCF = ...
local floor, max, min = math.floor, math.max, math.min

local function A(key, name, icon, level, kind, value, cd, dur, desc, extra)
  local a = { key = key, name = name, icon = icon, level = level, kind = kind, value = value, cd = cd or 0, dur = dur or 0, desc = desc }
  for k, v in pairs(extra or {}) do a[k] = v end
  return a
end

-- TapCoin price to learn an ability, by required level
function TCF.AbilityCost(level)
  if level <= 1 then return 15 end
  return math.floor(10 + level * level * 0.5)
end

TCF.ABILITIES = {
  WARRIOR = {
    A("hs", "Heroic Strike", "Ability_Rogue_Ambush", 1, "nuke", 1.6, 6, 0, "A strong attack."),
    A("bs", "Battle Shout", "Ability_Warrior_BattleShout", 4, "buff", 0.15, 30, 20, "+{pct}% damage for {dur} sec."),
    A("rend", "Rend", "Ability_Gouge", 6, "dot", 1.5, 12, 9, "Bleeds the target."),
    A("tc", "Thunder Clap", "Spell_Nature_ThunderClap", 8, "aoe", 0.9, 10, 0, "Hits every enemy."),
    A("exe", "Execute", "INV_Sword_48", 24, "execute", 3.5, 5, 0, "Huge hit on an enemy below 20% health."),
    A("sw", "Shield Wall", "Ability_Warrior_ShieldWall", 28, "defense", 0.6, 60, 8, "-{pct}% damage taken for {dur} sec."),
    A("ww", "Whirlwind", "Ability_Whirlwind", 36, "aoe", 1.6, 10, 0, "Strikes every enemy."),
    A("ms", "Mortal Strike", "Ability_Warrior_SavageBlow", 40, "nuke", 2.5, 8, 0, "A vicious strike."),
    A("reck", "Recklessness", "Ability_CriticalStrike", 50, "buff", 0.5, 90, 12, "+{pct}% damage for {dur} sec."),
  },
  PALADIN = {
    A("sor", "Seal of Righteousness", "Ability_ThunderBolt", 1, "passive", 0.1, 0, 0, "+{pct}% damage."),
    A("hl", "Holy Light", "Spell_Holy_HolyBolt", 4, "heal", 0.35, 12, 0, "Heals {pct}% of max health."),
    A("judge", "Judgement", "Spell_Holy_RighteousFury", 6, "nuke", 1.8, 8, 0, "Unleashes your seal."),
    A("hoj", "Hammer of Justice", "Spell_Holy_SealOfMight", 8, "stun", 0, 30, 3, "Stuns enemies for {dur} sec."),
    A("dev", "Devotion Aura", "Spell_Holy_DevotionAura", 10, "ward", 0.1, 0, 0, "-{pct}% damage taken."),
    A("cons", "Consecration", "Spell_Holy_InnerFire", 20, "aoe", 1.2, 8, 0, "Holy damage to every enemy."),
    A("ds", "Divine Shield", "Spell_Holy_DivineIntervention", 34, "defense", 1.0, 120, 6, "Immune to damage for {dur} sec."),
    A("bom", "Blessing of Might", "Spell_Holy_FistOfJustice", 40, "passive", 0.15, 0, 0, "+{pct}% damage."),
    A("hs", "Holy Shock", "Spell_Holy_SearingLight", 48, "nuke", 2.4, 10, 0, "A burst of holy energy."),
  },
  HUNTER = {
    A("as", "Arcane Shot", "Ability_ImpalingBolt", 1, "nuke", 1.5, 6, 0, "An instant arcane shot."),
    A("ss", "Serpent Sting", "Ability_Hunter_Quickshot", 4, "dot", 1.8, 15, 15, "Poisons the target."),
    A("cs", "Concussive Shot", "Spell_Frost_Stun", 8, "stun", 0, 12, 2, "Dazes enemies for {dur} sec."),
    A("pet", "Call Pet", "Ability_Hunter_BeastCall", 10, "passive", 0.25, 0, 0, "Your pet fights too: +{pct}% damage."),
    A("ms", "Multi-Shot", "Ability_UpgradeMoonGlaive", 18, "aoe", 1.2, 10, 0, "Hits every enemy."),
    A("aim", "Aimed Shot", "INV_Spear_07", 20, "nuke", 2.8, 10, 0, "A carefully aimed shot."),
    A("rf", "Rapid Fire", "Ability_Hunter_RunningShot", 26, "buff", 0.4, 120, 15, "+{pct}% damage for {dur} sec."),
    A("fd", "Feign Death", "Ability_Rogue_FeignDeath", 30, "heal", 0.25, 60, 0, "Play dead and recover {pct}% health."),
    A("ts", "Trueshot Aura", "Ability_TrueShot", 40, "passive", 0.1, 0, 0, "+{pct}% damage."),
  },
  ROGUE = {
    A("ss", "Sinister Strike", "Spell_Shadow_RitualOfSacrifice", 1, "nuke", 1.5, 4, 0, "A quick strike."),
    A("evis", "Eviscerate", "Ability_Rogue_Eviscerate", 4, "nuke", 2.4, 10, 0, "A finishing move."),
    A("gouge", "Gouge", "Ability_Gouge", 6, "stun", 0, 15, 3, "Incapacitates enemies for {dur} sec."),
    A("evas", "Evasion", "Spell_Shadow_ShadowWard", 8, "defense", 0.5, 60, 10, "-{pct}% damage taken for {dur} sec."),
    A("snd", "Slice and Dice", "Ability_Rogue_SliceDice", 10, "buff", 0.2, 25, 20, "+{pct}% damage for {dur} sec."),
    A("rupt", "Rupture", "Ability_Rogue_Rupture", 20, "dot", 2.5, 15, 12, "The target bleeds."),
    A("ks", "Kidney Shot", "Ability_Rogue_KidneyShot", 30, "stun", 0, 20, 4, "Stuns enemies for {dur} sec."),
    A("bf", "Blade Flurry", "Ability_Warrior_PunishingBlow", 30, "aoe", 1.2, 12, 0, "Hits every enemy."),
    A("ar", "Adrenaline Rush", "Spell_Shadow_ShadowWordDominate", 40, "buff", 0.6, 120, 12, "+{pct}% damage for {dur} sec."),
  },
  PRIEST = {
    A("smite", "Smite", "Spell_Holy_HolySmite", 1, "nuke", 1.4, 4, 0, "Holy damage."),
    A("swp", "Shadow Word: Pain", "Spell_Shadow_ShadowWordPain", 4, "dot", 2.0, 18, 18, "Shadow damage over time."),
    A("pws", "Power Word: Shield", "Spell_Holy_PowerWordShield", 6, "shield", 0.3, 15, 0, "Absorbs damage ({pct}% of max health)."),
    A("renew", "Renew", "Spell_Holy_Renew", 8, "heal", 0.25, 15, 0, "Heals {pct}% of max health."),
    A("mb", "Mind Blast", "Spell_Shadow_UnholyFrenzy", 10, "nuke", 2.0, 8, 0, "Blasts the target's mind."),
    A("if", "Inner Fire", "Spell_Holy_InnerFire", 12, "ward", 0.1, 0, 0, "-{pct}% damage taken."),
    A("scream", "Psychic Scream", "Spell_Shadow_PsychicScream", 14, "stun", 0, 30, 3, "Enemies flee for {dur} sec."),
    A("nova", "Holy Nova", "Spell_Holy_HolyNova", 20, "aoe", 1.0, 8, 0, "Holy damage to every enemy."),
    A("sf", "Shadowform", "Spell_Shadow_Shadowform", 40, "passive", 0.2, 0, 0, "+{pct}% damage."),
  },
  SHAMAN = {
    A("lb", "Lightning Bolt", "Spell_Nature_Lightning", 1, "nuke", 1.6, 5, 0, "A bolt of lightning."),
    A("es", "Earth Shock", "Spell_Nature_EarthShock", 4, "nuke", 1.4, 6, 0, "Instant nature damage."),
    A("hw", "Healing Wave", "Spell_Nature_MagicImmunity", 6, "heal", 0.35, 12, 0, "Heals {pct}% of max health."),
    A("ls", "Lightning Shield", "Spell_Nature_LightningShield", 8, "ward", 0.1, 0, 0, "-{pct}% damage taken."),
    A("fs", "Flame Shock", "Spell_Fire_FlameShock", 10, "dot", 1.8, 12, 12, "Fire damage over time."),
    A("st", "Searing Totem", "Spell_Fire_SearingTotem", 12, "passive", 0.15, 0, 0, "A totem joins the fight: +{pct}% damage."),
    A("wf", "Windfury Weapon", "Spell_Nature_Cyclone", 30, "buff", 0.3, 30, 20, "+{pct}% damage for {dur} sec."),
    A("cl", "Chain Lightning", "Spell_Nature_ChainLightning", 32, "aoe", 1.5, 8, 0, "Lightning jumps between every enemy."),
    A("storm", "Stormstrike", "Spell_Holy_SealOfMight", 40, "nuke", 2.4, 10, 0, "A crackling strike."),
  },
  MAGE = {
    A("fb", "Fireball", "Spell_Fire_FlameBolt", 1, "nuke", 1.7, 5, 0, "Hurls a ball of fire."),
    A("fa", "Frost Armor", "Spell_Frost_FrostArmor02", 1, "ward", 0.1, 0, 0, "-{pct}% damage taken."),
    A("blast", "Fire Blast", "Spell_Fire_Fireball", 6, "nuke", 1.3, 4, 0, "Instant fire damage."),
    A("nova", "Frost Nova", "Spell_Frost_FrostNova", 10, "stun", 0, 25, 4, "Freezes enemies for {dur} sec."),
    A("ae", "Arcane Explosion", "Spell_Nature_WispSplode", 14, "aoe", 1.0, 5, 0, "Arcane damage to every enemy."),
    A("bliz", "Blizzard", "Spell_Frost_IceStorm", 20, "aoe", 2.0, 12, 0, "Ice shards strike every enemy."),
    A("pyro", "Pyroblast", "Spell_Fire_Fireball02", 24, "nuke", 3.5, 20, 0, "A massive fireball."),
    A("block", "Ice Block", "Spell_Frost_Frost", 30, "defense", 1.0, 120, 6, "Immune to damage for {dur} sec."),
    A("barrier", "Ice Barrier", "Spell_Ice_Lament", 40, "shield", 0.4, 30, 0, "Absorbs damage ({pct}% of max health)."),
    A("ap", "Arcane Power", "Spell_Nature_Lightning", 44, "buff", 0.3, 90, 15, "+{pct}% damage for {dur} sec."),
  },
  WARLOCK = {
    A("sb", "Shadow Bolt", "Spell_Shadow_ShadowBolt", 1, "nuke", 1.7, 5, 0, "A bolt of shadow."),
    A("immo", "Immolate", "Spell_Fire_Immolation", 1, "dot", 1.5, 15, 15, "Burns the target."),
    A("corr", "Corruption", "Spell_Shadow_AbominationExplosion", 4, "dot", 2.0, 18, 18, "Shadow damage over time."),
    A("fear", "Fear", "Spell_Shadow_Possession", 8, "stun", 0, 25, 3, "Enemies flee for {dur} sec."),
    A("vw", "Summon Voidwalker", "Spell_Shadow_SummonVoidWalker", 10, "ward", 0.15, 0, 0, "A Voidwalker takes hits: -{pct}% damage taken."),
    A("dl", "Drain Life", "Spell_Shadow_LifeDrain02", 14, "drain", 1.0, 10, 0, "Steals the target's life.", { heal = 0.15 }),
    A("rof", "Rain of Fire", "Spell_Shadow_RainOfFire", 20, "aoe", 1.8, 12, 0, "Fire rains on every enemy."),
    A("burn", "Shadowburn", "Spell_Shadow_ScourgeBuild", 24, "execute", 3.0, 8, 0, "Big hit on an enemy below 20% health."),
    A("coil", "Death Coil", "Spell_Shadow_DeathCoil", 42, "drain", 2.0, 20, 0, "Shadow damage that heals you.", { heal = 0.10 }),
  },
  DRUID = {
    A("wrath", "Wrath", "Spell_Nature_AbolishMagic", 1, "nuke", 1.5, 4, 0, "Nature damage."),
    A("ht", "Healing Touch", "Spell_Nature_HealingTouch", 1, "heal", 0.35, 12, 0, "Heals {pct}% of max health."),
    A("mf", "Moonfire", "Spell_Nature_StarFall", 4, "dot", 1.6, 12, 12, "Arcane damage over time."),
    A("roots", "Entangling Roots", "Spell_Nature_StrangleVines", 8, "stun", 0, 25, 3, "Roots enemies for {dur} sec."),
    A("rejuv", "Rejuvenation", "Spell_Nature_Rejuvenation", 10, "heal", 0.2, 10, 0, "Heals {pct}% of max health."),
    A("cat", "Cat Form", "Ability_Druid_CatForm", 20, "passive", 0.15, 0, 0, "Become a cat (very fitting): +{pct}% damage."),
    A("fb", "Ferocious Bite", "Ability_Druid_FerociousBite", 32, "nuke", 2.4, 10, 0, "A savage bite."),
    A("hurr", "Hurricane", "Spell_Nature_Cyclone", 40, "aoe", 2.0, 15, 0, "A storm hits every enemy."),
    A("bark", "Barkskin", "Spell_Nature_StoneClawTotem", 44, "defense", 0.3, 60, 12, "-{pct}% damage taken for {dur} sec."),
  },
}

---------------------------------------------------------------- ranks (1.9.1)
-- Like a class trainer: every few levels an ability gets a new rank with stronger numbers, bought
-- with TapCoins once the cat reaches that level. Rank 1 is the ability above, learned at its own
-- level for TCF.AbilityCost (unchanged). RANKS lists ranks 2 and up: { level, value, dur }.
-- The levels follow the classic trainer ranks (book-only ranks left out, ranks closer than 3 levels
-- merged). Damage and buff values grow with the levels past rank 1: v1 x (1 + 0.40 x (level - learn
-- level) / 59), to 0.05 (damage) or a whole percent (buffs). Heals, shields, wards and passives
-- grow by one point a rank. Durations change only where classic changed them (half its step), and
-- cooldowns never change. Paladin Judgement follows the classic Seal of Righteousness ranks.
-- Abilities with one rank here have none in the table. notes/1.9.1/ability_ranks.md has the design.
local RANKS = {
  WARRIOR = {
    hs = { { 8, 1.7, 0 }, { 16, 1.75, 0 }, { 24, 1.85, 0 }, { 32, 1.95, 0 }, { 40, 2, 0 }, { 48, 2.1, 0 }, { 56, 2.2, 0 } },
    bs = { { 12, 0.16, 20 }, { 22, 0.17, 20 }, { 32, 0.18, 20 }, { 42, 0.19, 20 }, { 52, 0.2, 20 } },
    rend = { { 10, 1.55, 9 }, { 20, 1.65, 9 }, { 30, 1.75, 9 }, { 40, 1.85, 9 }, { 50, 1.95, 9 }, { 60, 2.05, 9 } },
    tc = { { 18, 0.95, 0 }, { 28, 1, 0 }, { 38, 1.1, 0 }, { 48, 1.15, 0 }, { 58, 1.2, 0 } },
    exe = { { 32, 3.7, 0 }, { 40, 3.9, 0 }, { 48, 4.05, 0 }, { 56, 4.25, 0 } },
    ms = { { 48, 2.65, 0 }, { 54, 2.75, 0 }, { 60, 2.85, 0 } },
  },
  PALADIN = {
    sor = { { 18, 0.11, 0 }, { 34, 0.12, 0 }, { 50, 0.13, 0 } },
    hl = { { 14, 0.36, 0 }, { 22, 0.37, 0 }, { 30, 0.38, 0 }, { 38, 0.39, 0 }, { 46, 0.4, 0 }, { 54, 0.41, 0 } },
    judge = { { 10, 1.85, 0 }, { 18, 1.95, 0 }, { 26, 2.05, 0 }, { 34, 2.15, 0 }, { 42, 2.25, 0 }, { 50, 2.35, 0 }, { 58, 2.45, 0 } },
    hoj = { { 24, 0, 3.5 }, { 40, 0, 4 }, { 54, 0, 4.5 } },
    dev = { { 30, 0.11, 0 }, { 50, 0.12, 0 } },
    cons = { { 30, 1.3, 0 }, { 40, 1.35, 0 }, { 50, 1.45, 0 }, { 60, 1.55, 0 } },
    ds = { { 50, 1, 7 } },
    bom = { { 52, 0.16, 0 } },
    hs = { { 56, 2.55, 0 } },
  },
  HUNTER = {
    as = { { 12, 1.6, 0 }, { 20, 1.7, 0 }, { 28, 1.75, 0 }, { 36, 1.85, 0 }, { 44, 1.95, 0 }, { 52, 2, 0 }, { 60, 2.1, 0 } },
    ss = { { 10, 1.85, 15 }, { 18, 1.95, 15 }, { 26, 2.05, 15 }, { 34, 2.15, 15 }, { 42, 2.25, 15 }, { 50, 2.35, 15 }, { 58, 2.45, 15 } },
    ms = { { 30, 1.3, 0 }, { 42, 1.4, 0 }, { 54, 1.5, 0 } },
    aim = { { 28, 2.95, 0 }, { 36, 3.1, 0 }, { 44, 3.25, 0 }, { 52, 3.4, 0 }, { 60, 3.55, 0 } },
    ts = { { 50, 0.11, 0 }, { 60, 0.12, 0 } },
  },
  ROGUE = {
    ss = { { 6, 1.55, 0 }, { 14, 1.65, 0 }, { 22, 1.7, 0 }, { 30, 1.8, 0 }, { 38, 1.9, 0 }, { 46, 1.95, 0 }, { 54, 2.05, 0 } },
    evis = { { 8, 2.45, 0 }, { 16, 2.6, 0 }, { 24, 2.75, 0 }, { 32, 2.85, 0 }, { 40, 3, 0 }, { 48, 3.1, 0 }, { 56, 3.25, 0 } },
    snd = { { 42, 0.2, 24 } },
    rupt = { { 28, 2.65, 12 }, { 36, 2.75, 12 }, { 44, 2.9, 12 }, { 52, 3.05, 12 }, { 60, 3.2, 12 } },
    ks = { { 50, 0, 4.5 } },
  },
  PRIEST = {
    smite = { { 6, 1.45, 0 }, { 14, 1.5, 0 }, { 22, 1.6, 0 }, { 30, 1.7, 0 }, { 38, 1.75, 0 }, { 46, 1.85, 0 }, { 54, 1.9, 0 } },
    swp = { { 10, 2.1, 18 }, { 18, 2.2, 18 }, { 26, 2.3, 18 }, { 34, 2.4, 18 }, { 42, 2.5, 18 }, { 50, 2.6, 18 }, { 58, 2.75, 18 } },
    pws = { { 12, 0.31, 0 }, { 24, 0.32, 0 }, { 36, 0.33, 0 }, { 48, 0.34, 0 }, { 60, 0.35, 0 } },
    renew = { { 20, 0.26, 0 }, { 32, 0.27, 0 }, { 44, 0.28, 0 }, { 56, 0.29, 0 } },
    mb = { { 16, 2.1, 0 }, { 22, 2.15, 0 }, { 28, 2.25, 0 }, { 34, 2.35, 0 }, { 40, 2.4, 0 }, { 46, 2.5, 0 }, { 52, 2.55, 0 }, { 58, 2.65, 0 } },
    ["if"] = { { 30, 0.11, 0 }, { 50, 0.12, 0 } },
    nova = { { 28, 1.05, 0 }, { 36, 1.1, 0 }, { 44, 1.15, 0 }, { 52, 1.2, 0 }, { 60, 1.25, 0 } },
  },
  SHAMAN = {
    lb = { { 8, 1.7, 0 }, { 14, 1.75, 0 }, { 20, 1.8, 0 }, { 26, 1.85, 0 }, { 32, 1.95, 0 }, { 38, 2, 0 }, { 44, 2.05, 0 }, { 50, 2.15, 0 }, { 56, 2.2, 0 } },
    es = { { 8, 1.45, 0 }, { 14, 1.5, 0 }, { 24, 1.6, 0 }, { 36, 1.7, 0 }, { 48, 1.8, 0 }, { 60, 1.95, 0 } },
    hw = { { 12, 0.36, 0 }, { 24, 0.37, 0 }, { 32, 0.38, 0 }, { 40, 0.39, 0 }, { 48, 0.4, 0 }, { 56, 0.41, 0 } },
    ls = { { 32, 0.11, 0 }, { 56, 0.12, 0 } },
    fs = { { 18, 1.9, 12 }, { 28, 2, 12 }, { 40, 2.15, 12 }, { 52, 2.3, 12 } },
    st = { { 30, 0.16, 0 }, { 50, 0.17, 0 } },
    wf = { { 40, 0.32, 20 }, { 50, 0.34, 20 }, { 60, 0.36, 20 } },
    cl = { { 40, 1.6, 0 }, { 48, 1.65, 0 }, { 56, 1.75, 0 } },
  },
  MAGE = {
    fb = { { 6, 1.75, 0 }, { 12, 1.85, 0 }, { 18, 1.9, 0 }, { 24, 1.95, 0 }, { 30, 2.05, 0 }, { 36, 2.1, 0 }, { 42, 2.15, 0 }, { 48, 2.25, 0 }, { 54, 2.3, 0 }, { 60, 2.4, 0 } },
    fa = { { 10, 0.11, 0 }, { 20, 0.12, 0 } },
    blast = { { 14, 1.35, 0 }, { 22, 1.45, 0 }, { 30, 1.5, 0 }, { 38, 1.6, 0 }, { 46, 1.65, 0 }, { 54, 1.7, 0 } },
    ae = { { 22, 1.05, 0 }, { 30, 1.1, 0 }, { 38, 1.15, 0 }, { 46, 1.2, 0 }, { 54, 1.25, 0 } },
    bliz = { { 28, 2.1, 0 }, { 36, 2.2, 0 }, { 44, 2.35, 0 }, { 52, 2.45, 0 }, { 60, 2.55, 0 } },
    pyro = { { 30, 3.65, 0 }, { 36, 3.8, 0 }, { 42, 3.95, 0 }, { 48, 4.05, 0 }, { 54, 4.2, 0 }, { 60, 4.35, 0 } },
    barrier = { { 46, 0.41, 0 }, { 52, 0.42, 0 }, { 58, 0.43, 0 } },
  },
  WARLOCK = {
    sb = { { 6, 1.75, 0 }, { 12, 1.85, 0 }, { 20, 1.9, 0 }, { 28, 2, 0 }, { 36, 2.1, 0 }, { 44, 2.2, 0 }, { 52, 2.3, 0 }, { 60, 2.4, 0 } },
    immo = { { 10, 1.6, 15 }, { 20, 1.7, 15 }, { 30, 1.8, 15 }, { 40, 1.9, 15 }, { 50, 2, 15 }, { 60, 2.1, 15 } },
    corr = { { 14, 2.15, 18 }, { 24, 2.25, 18 }, { 34, 2.4, 18 }, { 44, 2.55, 18 }, { 54, 2.7, 18 } },
    fear = { { 32, 0, 3.5 }, { 56, 0, 4 } },
    dl = { { 22, 1.05, 0 }, { 30, 1.1, 0 }, { 38, 1.15, 0 }, { 46, 1.2, 0 }, { 54, 1.25, 0 } },
    rof = { { 34, 1.95, 0 }, { 46, 2.1, 0 }, { 58, 2.25, 0 } },
    burn = { { 32, 3.15, 0 }, { 40, 3.35, 0 }, { 48, 3.5, 0 }, { 56, 3.65, 0 } },
    coil = { { 50, 2.1, 0 }, { 58, 2.2, 0 } },
  },
  DRUID = {
    wrath = { { 6, 1.55, 0 }, { 14, 1.65, 0 }, { 22, 1.7, 0 }, { 30, 1.8, 0 }, { 38, 1.9, 0 }, { 46, 1.95, 0 }, { 54, 2.05, 0 } },
    ht = { { 8, 0.36, 0 }, { 14, 0.37, 0 }, { 26, 0.38, 0 }, { 38, 0.39, 0 }, { 50, 0.4, 0 }, { 60, 0.41, 0 } },
    mf = { { 10, 1.65, 12 }, { 16, 1.75, 12 }, { 22, 1.8, 12 }, { 28, 1.85, 12 }, { 34, 1.95, 12 }, { 40, 2, 12 }, { 46, 2.05, 12 }, { 52, 2.1, 12 }, { 58, 2.2, 12 } },
    roots = { { 28, 0, 3.5 }, { 48, 0, 4 } },
    rejuv = { { 22, 0.21, 0 }, { 40, 0.22, 0 }, { 58, 0.23, 0 } },
    fb = { { 40, 2.55, 0 }, { 48, 2.65, 0 }, { 56, 2.8, 0 } },
    hurr = { { 50, 2.15, 0 }, { 60, 2.25, 0 } },
  },
}
TCF.ABILITY_RANK_TABLE = RANKS

-- each ability's ranks: ab.ranks[r] = { level, value, dur, cd, heal } (rank 1 from the ability itself)
local BY_KEY = {}
for class, list in pairs(TCF.ABILITIES) do
  BY_KEY[class] = {}
  for _, ab in ipairs(list) do
    BY_KEY[class][ab.key] = ab
    local prev = { level = ab.level, value = ab.value, dur = ab.dur, cd = ab.cd, heal = ab.heal }
    ab.ranks = { prev }
    for _, e in ipairs(RANKS[class] and RANKS[class][ab.key] or {}) do
      local row = { level = e[1], value = e[2] or prev.value, dur = e[3] or prev.dur, cd = prev.cd, heal = prev.heal }
      ab.ranks[#ab.ranks + 1] = row
      prev = row
    end
  end
end

-- (2.0) The class pass (notes/2.0/raids.md "Class pass"): measured with the raid walls so every class clears
-- Naxxramas in a similar time and the low-armour classes keep up past it. Rank 1 and every rank change alike:
-- vmul multiplies the value, value/heal/cd replace it, kind changes the ability's kind, ward adds damage
-- taken off while it is learned (Adventure.lua takenMult). The physical classes' extra damage at 60 is
-- Gear.lua TCF.CLASS_DAMAGE, and raid enemies hitting through 30% of armour is Raids.lua TCF.RAID.ARMOR_THROUGH.
TCF.CLASS_PASS = {
  WARRIOR = { ms = { kind = "drain", heal = 0.10, desc = "A vicious strike that heals you." } },
  PALADIN = { hl = { vmul = 0.65 }, dev = { vmul = 0.5 } },
  -- (Hunter and Rogue: CP5's numbers were pet 20%, Feign Death every 45 sec and Evasion every 45 sec; the tier
  -- walls past Naxxramas showed these two lowest on health, so 2.0 gives them more, notes/2.0/raids.md)
  HUNTER = { fd = { value = 0.35, cd = 30 },
             pet = { ward = 0.35, desc = "Your pet fights too: +{pct}% damage, takes 35% of hits." } },
  ROGUE = { evas = { cd = 30, dur = 15, ward = 0.10, desc = "-{pct}% damage taken for {dur} sec, 10% less always." } },
  PRIEST = { ["if"] = { vmul = 1.35 }, pws = { vmul = 1.3 }, renew = { vmul = 1.25 } },
  -- (Shaman: CP5's Lightning Shield was two thirds; Sunwell's walls with Tier 6 gear asked for a little more)
  SHAMAN = { hw = { vmul = 0.8 }, ls = { vmul = 0.85 } },
  MAGE = { barrier = { vmul = 1.3, cd = 25 }, fa = { vmul = 1.5 } },
  WARLOCK = { vw = { value = 0.30 }, dl = { heal = 0.25 }, coil = { heal = 0.15 } },
  -- (Druid, 2.0: the slowest class into Tier 4 with Naxxramas gear, 11 to 14 minutes against 4.5 to 7: a caster in
  -- leather with no ward, it died to the big bosses, Prince Malchezaar, Magtheridon, Gruul and the Curator. Barkskin
  -- now works like the Rogue's Evasion; learned at 44, so levelling sees it from there, notes/2.0/raids.md)
  DRUID = { bark = { cd = 30, dur = 15, ward = 0.10, desc = "-{pct}% damage taken for {dur} sec, 10% less always." } },
}
for class, list in pairs(TCF.CLASS_PASS) do
  for key, ch in pairs(list) do
    local ab = BY_KEY[class] and BY_KEY[class][key]
    if ab then
      for _, row in ipairs(ab.ranks) do
        if ch.vmul then row.value = row.value * ch.vmul end
        if ch.value then row.value = ch.value end
        if ch.heal then row.heal = ch.heal end
        if ch.cd then row.cd = ch.cd end
        if ch.dur then row.dur = ch.dur end
      end
      local r1 = ab.ranks[1]
      ab.value, ab.heal, ab.cd, ab.dur = r1.value, r1.heal, r1.cd, r1.dur
      if ch.kind then ab.kind = ch.kind end
      if ch.ward then ab.ward = ch.ward end
      if ch.desc then ab.desc = ch.desc end
    end
  end
end

function TCF.AbilityByKey(class, key)
  local c = BY_KEY[class]
  return c and c[key]
end

function TCF:AbilityKnown(class, key) return self:CD(class).abilities[key] == true end

-- the rank a class's cat has of an ability: 0 when it isn't learned. cd.abilities[key] = true means
-- learned (rank 1, as in 1.9.0); cd.abilityRanks[key] holds 2 and up. Anything else stored there
-- (a string, a fraction, a rank above the data) reads as a rank the data has.
function TCF:AbilityRank(class, key)
  class = class or self.db.class
  local ab = TCF.AbilityByKey(class, key)
  local cd = ab and self.db.classData[class]
  if not cd or type(cd.abilities) ~= "table" or cd.abilities[key] ~= true then return 0 end
  local stored = type(cd.abilityRanks) == "table" and cd.abilityRanks[key] or nil
  local r = floor(tonumber(stored) or 1)
  if r ~= r then r = 1 end
  return max(1, min(#ab.ranks, r))
end

-- the numbers of a rank (the cat's current rank when r is left out; rank 1 when it isn't learned)
function TCF:AbilityRankRow(class, key, r)
  local ab = TCF.AbilityByKey(class or self.db.class, key)
  if not ab then return nil end
  r = r or max(1, self:AbilityRank(class, key))
  return ab.ranks[r]
end

local function nice(x)
  if x < 100 then return floor(x / 5 + 0.5) * 5 end
  if x < 1000 then return floor(x / 10 + 0.5) * 10 end
  return floor(x / 50 + 0.5) * 50
end
-- TapCoins for rank r: rank 1 is learning it (TCF.AbilityCost). A higher rank costs a third of what
-- learning an ability of its level costs, for each level since the rank before (10 at most), at
-- least 25, rounded to 5 under 100, to 10 under 1,000, else to 50.
function TCF.AbilityRankCost(ab, r)
  if not ab or not ab.ranks or not ab.ranks[r] then return nil end
  if r <= 1 then return TCF.AbilityCost(ab.level) end
  local L, prev = ab.ranks[r].level, ab.ranks[r - 1].level
  return nice(max(25, TCF.AbilityCost(L) * min(L - prev, 10) / 3))
end

-- the next step for an ability: rank, its numbers, its price, and whether the cat's level allows it
-- (rank 1 when it isn't learned yet); nil at the highest rank
function TCF:AbilityNextRank(class, key)
  class = class or self.db.class
  local ab = TCF.AbilityByKey(class, key)
  if not ab then return nil end
  local r = self:AbilityRank(class, key) + 1
  local row = ab.ranks[r]
  if not row then return nil end
  return r, row, TCF.AbilityRankCost(ab, r), (self:CD(class).level or 1) >= row.level
end

function TCF:LearnAbility(class, key)
  local ab = TCF.AbilityByKey(class, key)
  if not ab or self:AbilityKnown(class, key) then return false end
  if self:CD(class).level < ab.level then return false end
  if not self:SpendCoins(TCF.AbilityCost(ab.level)) then
    self:Print(string.format("You need %s TapCoins to learn %s.", TCF.Commas(TCF.AbilityCost(ab.level)), ab.name), true)
    return false
  end
  self:CD(class).abilities[key] = true
  -- a reply to the player's own click, so its notice shows
  self:Print(string.format("Your %s cat learned |cffffd100%s|r.", TCF.CLASS_BY_KEY[class].name, ab.name), true)
  self:PlaySound("ach")
  self:MarkDirty(); self:RefreshAll()
  return true
end

local function setRank(self, class, key, r)
  local cd = self:CD(class)
  if type(cd.abilityRanks) ~= "table" then cd.abilityRanks = {} end
  cd.abilityRanks[key] = r >= 2 and r or nil
end

-- trains the next rank of a learned ability (one rank at a time)
function TCF:TrainAbility(class, key)
  class = class or self.db.class
  local ab = TCF.AbilityByKey(class, key)
  if not ab or self:AbilityRank(class, key) < 1 then return false end
  local r, row, cost, levelOk = self:AbilityNextRank(class, key)
  if not r or not levelOk then return false end
  local label = string.format("%s (Rank %d)", ab.name, r)
  if not self:SpendCoins(cost) then
    self:Print(string.format("You need %s TapCoins to train %s.", TCF.Commas(cost), label), true)
    return false
  end
  setRank(self, class, key, r)
  self:Print(string.format("Your %s cat trained |cffffd100%s|r.", TCF.CLASS_BY_KEY[class].name, label), true)
  self:PlaySound("ach")
  self:MarkDirty(); self:RefreshAll()
  return true
end

-- every step the cat's level allows now, learning included: { ab, rank, cost, learn }
function TCF:AbilitySteps(class)
  class = class or self.db.class
  local level = self:CD(class).level or 1
  local out = {}
  for _, ab in ipairs(TCF.ABILITIES[class] or {}) do
    for r = self:AbilityRank(class, ab.key) + 1, #ab.ranks do
      if ab.ranks[r].level > level then break end
      out[#out + 1] = { ab = ab, rank = r, cost = TCF.AbilityRankCost(ab, r), learn = r == 1 }
    end
  end
  return out
end

-- (1.9.2) how many steps are ready now (Train all's count): the count on the Adventure tab's Abilities
-- button, and in the Adventure tab's own count
function TCF:AbilityReadyCount(class)
  class = class or (self.db and self.db.class)
  if not (class and TCF.ABILITIES and TCF.ABILITIES[class]) then return 0 end
  return #self:AbilitySteps(class)
end

-- (1.9.2) the abilities page is inside the Adventure tab: every way in opens the window there
function TCF:OpenAbilities()
  if not self.window and self.CreateWindow then self:CreateWindow() end
  local win = self.window
  if not win then return end
  if not win:IsShown() then win:Show() end
  win.menuOpen = nil
  if win.compactChar then win.compactChar = nil end
  win:SelectTab(win.TAB_ABILITIES or 3)
  return win
end

-- what Train all buys with coins: the cheapest next step each time (an ability's ranks in order),
-- until none is affordable. Returns the steps, the TapCoins, abilities learned and ranks trained.
function TCF:AbilityTrainPlan(class, coins)
  class = class or self.db.class
  local level = self:CD(class).level or 1
  local list = TCF.ABILITIES[class] or {}
  local at = {}
  for _, ab in ipairs(list) do at[ab.key] = self:AbilityRank(class, ab.key) end
  local steps, total, learns, ranks = {}, 0, 0, 0
  while true do
    local best
    for _, ab in ipairs(list) do
      local r = at[ab.key] + 1
      local row = ab.ranks[r]
      if row and row.level <= level then
        local cost = TCF.AbilityRankCost(ab, r)
        if total + cost <= coins and (not best or cost < best.cost) then best = { ab = ab, rank = r, cost = cost, learn = r == 1 } end
      end
    end
    if not best then break end
    steps[#steps + 1] = best
    at[best.ab.key] = best.rank
    total = total + best.cost
    if best.learn then learns = learns + 1 else ranks = ranks + 1 end
  end
  return steps, total, learns, ranks
end

local function plural(n, one, many) return string.format("%s %s", TCF.Commas(n), n == 1 and one or many) end
-- "3 ranks and 1 ability", "2 abilities", "1 rank"
function TCF.AbilityPlanText(learns, ranks, verbs)
  local a = learns > 0 and plural(learns, "ability", "abilities") or nil
  local b = ranks > 0 and plural(ranks, "rank", "ranks") or nil
  if verbs then
    -- "Train 3 ranks and learn 1 ability", "Learn 2 abilities"
    if a and b then return "Train " .. b .. " and learn " .. a end
    return a and ("Learn " .. a) or ("Train " .. (b or "0 ranks"))
  end
  if a and b then return b .. " and " .. a end
  return a or b or "nothing"
end

-- Train all: learns and trains everything the TapCoins allow now, cheapest first, with one notice.
-- maxCoins caps the spend: the page passes the total its Yes / No box named, so TapCoins that come in
-- while the box is open (taps, Adventure) never buy more than the player agreed to.
-- Returns abilities learned, ranks trained and the TapCoins spent.
function TCF:TrainAllAbilities(class, maxCoins)
  class = class or self.db.class
  local budget = self.db.coins or 0
  if tonumber(maxCoins) then budget = min(budget, max(0, tonumber(maxCoins))) end
  local steps, total, learns, ranks = self:AbilityTrainPlan(class, budget)
  if #steps == 0 then return 0, 0, 0 end
  local cd = self:CD(class)
  local spent = 0
  for _, st in ipairs(steps) do
    if not self:SpendCoins(st.cost) then break end
    spent = spent + st.cost
    if st.learn then cd.abilities[st.ab.key] = true else setRank(self, class, st.ab.key, st.rank) end
  end
  local cl = TCF.CLASS_BY_KEY[class].name
  local parts = {}
  if learns > 0 then parts[#parts + 1] = "learned " .. plural(learns, "ability", "abilities") end
  if ranks > 0 then parts[#parts + 1] = "trained " .. plural(ranks, "rank", "ranks") end
  self:Print(string.format("Your %s cat %s for %s TapCoins.", cl, table.concat(parts, " and "), TCF.Commas(spent)), true)
  self:PlaySound("ach")
  self:MarkDirty(); self:RefreshAll()
  return learns, ranks, spent
end

-- learns every ability the cat's level allows and trains each to the highest rank its level allows,
-- for free (test tools and tools/balance.py --ranks). A rank already higher stays.
function TCF:AbilityTrainForLevel(class)
  class = class or self.db.class
  local cd = self:CD(class)
  if not cd then return false end
  local level = cd.level or 1
  for _, ab in ipairs(TCF.ABILITIES[class] or {}) do
    if ab.level <= level then
      local top = 1
      for r, row in ipairs(ab.ranks) do if row.level <= level then top = r end end
      local cur = self:AbilityRank(class, ab.key)
      cd.abilities[ab.key] = true
      if top > cur then setRank(self, class, ab.key, top) end
    end
  end
  return true
end

-- The class's abilities as Adventure uses them: a copy of each with the cat's rank's value, dur, cd
-- and heal, and .rank (0: not learned, with rank 1's numbers). The copies are made once per class;
-- every call checks each one's rank against the save, so a rank written straight into the save is
-- picked up at once.
local live = {}
local function applyRank(e, ab, r)
  local row = ab.ranks[max(1, r)]
  e.value, e.dur, e.cd, e.heal, e.rank = row.value, row.dur, row.cd, row.heal, r
end
function TCF:AbilityLive(class)
  class = class or self.db.class
  local base = TCF.ABILITIES[class]
  if not base then return {} end
  local c = live[class]
  if not c then
    c = {}
    for i, ab in ipairs(base) do
      local e = {}
      for k, v in pairs(ab) do e[k] = v end
      e.rank = -1
      c[i] = e
    end
    live[class] = c
  end
  for i, ab in ipairs(base) do
    local r = self:AbilityRank(class, ab.key)
    if c[i].rank ~= r then applyRank(c[i], ab, r) end
  end
  return c
end

---------------------------------------------------------------- the numbers, in words
local function pct(v)
  local p = (v or 0) * 100
  local n = floor(p + 0.5)
  if math.abs(p - n) < 1e-6 then return TCF.Commas(n) end
  return string.format("%.1f", p)
end
local function secs(d)
  d = d or 0
  if math.abs(d - floor(d + 0.5)) < 1e-6 then return TCF.Commas(floor(d + 0.5)) end
  return string.format("%.1f", d)
end
TCF.AbilitySecs = secs

-- whether an ability's desc is a template ("+{pct}% damage for {dur} sec."): its words are its numbers
function TCF.AbilityDescIsNumbers(ab) return ab and ab.desc and ab.desc:find("{", 1, true) ~= nil end

-- the numbers line of a rank: "Deals 190% of your DPS.", "+16% damage for 20 sec."
function TCF.AbilityText(ab, row)
  row = row or ab.ranks[1]
  local k = ab.kind
  if k == "nuke" then return string.format("Deals %s%% of your DPS.", pct(row.value))
  elseif k == "aoe" then return string.format("Deals %s%% of your DPS to every enemy.", pct(row.value))
  elseif k == "dot" then return string.format("Deals %s%% of your DPS over %s sec.", pct(row.value), secs(row.dur))
  elseif k == "execute" then return string.format("Deals %s%% of your DPS to an enemy below 20%% health.", pct(row.value))
  elseif k == "drain" then return string.format("Deals %s%% of your DPS and heals %s%% of max health.", pct(row.value), pct(row.heal or 0.15))
  end
  local d = ab.desc or ""
  d = d:gsub("{pct}", pct(row.value)):gsub("{dur}", secs(row.dur))
  return d
end

-- the flavour line ("A strong attack."), or nil when the desc is the numbers line itself
function TCF.AbilityFlavour(ab)
  if not ab or not ab.desc or TCF.AbilityDescIsNumbers(ab) then return nil end
  return ab.desc
end

-- "6 sec cooldown" (nil when it has none)
function TCF.AbilityCooldownText(ab)
  if not ab or (ab.cd or 0) <= 0 then return nil end
  return secs(ab.cd) .. " sec cooldown"
end

-- (1.9.1) the line after a level-up: what opened at exactly this level (TCF:LevelUp, Core.lua)
local function joinAnd(list)
  if #list <= 1 then return list[1] or "" end
  return table.concat(list, ", ", 1, #list - 1) .. " and " .. list[#list]
end
-- A rank that opens with earlier ranks still untrained reads "Heroic Strike (up to Rank 3)": ranks are
-- trained one at a time, so the page offers Rank 2 first. A cat you aren't playing (an expedition
-- levelled it) is told to switch to it, since the page shows the cat you play.
function TCF:AbilityLevelText(class, level)
  local trains, learns = {}, {}
  for _, ab in ipairs(TCF.ABILITIES[class] or {}) do
    local cur = self:AbilityRank(class, ab.key)
    if cur == 0 then
      if ab.level == level then learns[#learns + 1] = ab.name end
    else
      for r = cur + 1, #ab.ranks do
        if ab.ranks[r].level == level then
          trains[#trains + 1] = string.format(r == cur + 1 and "%s (Rank %d)" or "%s (up to Rank %d)", ab.name, r)
        end
      end
    end
  end
  if #trains == 0 and #learns == 0 then return nil end
  local cl = TCF.CLASS_BY_KEY[class].name
  local what
  if #trains > 0 and #learns > 0 then what = "train " .. joinAnd(trains) .. (#trains > 1 and ", and learn " or " and learn ") .. joinAnd(learns)
  elseif #trains > 0 then what = "train " .. joinAnd(trains)
  else what = "learn " .. joinAnd(learns) end
  local them = (#trains + #learns) == 1 and "it" or "them"
  local verb = (#trains > 0 and #learns > 0) and "train and learn" or (#trains > 0 and "train" or "learn")
  -- (1.9.2) the abilities page is inside the Adventure tab now
  local open = class == self.db.class and "Click Abilities at the top of the Adventure tab"
    or string.format("Switch to your %s cat and click Abilities at the top of the Adventure tab", cl)
  return string.format("Your %s cat can now %s. %s to %s %s.", cl, what, open, verb, them)
end
function TCF:AbilityLevelNotice(class, level)
  local text = self:AbilityLevelText(class, level)
  -- (1.9.1) a quiet notice: in /tcf log, and in chat with "Notices in chat" on (it was a chat line only
  -- with chat messages on); the Abilities page (in the Adventure tab, 1.9.2) shows "Rank N ready" (notes/1.9.1/qol.md)
  if text then self:Notice(text, "quiet") end
  return text
end

---------------------------------------------------------------- test tools (TestTools.lua)
-- Nothing here is daily or weekly, so there is no New day or New week reset to register.
if TCF.RegisterTestBoost then
  local R = TCF.RegisterTestBoost
  R("Abilities", "abilranksnow", "Abilities: every rank for this level", function(self) return self:AbilityTrainForLevel(self.db.class) end, { all = true })
  R("Abilities", "abilranks1", "Abilities: back to rank 1", function(self) self:CD().abilityRanks = {} end)
  R("Abilities", "abilforget", "Abilities: forget all", function(self) local cd = self:CD(); cd.abilities = {}; cd.abilityRanks = {} end)
end

-- How each ability looks in Adventure fights: { sprite, mode [, tint] }
-- modes: proj (fly to the target), multi (fly to every enemy), drain (fly back to the cat),
--        hit (pop on the target), each (pop on every enemy), rain (fall on every enemy),
--        stun (stars over enemies), self (rise on the cat), bubble (surround the cat),
--        nova (a ring bursts out from the cat, then pops on every enemy: Arcane Explosion)
local SPELL = {
  WARRIOR = { hs = { "slash", "hit" }, bs = { "buff", "self" }, rend = { "slash", "hit" }, tc = { "lightning", "each" },
              exe = { "slash", "hit" }, sw = { "shield", "bubble", { 1, 0.85, 0.4 } }, ww = { "slash", "each" }, ms = { "slash", "hit" }, reck = { "buff", "self" } },
  PALADIN = { hl = { "heal", "self" }, judge = { "holy", "proj" }, hoj = { "holy", "stun" }, cons = { "holy", "each" },
              ds = { "shield", "bubble", { 1, 0.9, 0.5 } }, hs = { "holy", "proj" } },
  HUNTER = { as = { "arcane", "proj" }, ss = { "poison", "proj" }, cs = { "frost", "stun" }, ms = { "arrow", "multi" },
             aim = { "arrow", "proj" }, rf = { "buff", "self" }, fd = { "heal", "self" } },
  ROGUE = { ss = { "slash", "hit" }, evis = { "slash", "hit" }, gouge = { "slash", "stun" }, evas = { "shield", "bubble", { 0.8, 0.8, 0.8 } },
            snd = { "buff", "self" }, rupt = { "slash", "hit" }, ks = { "slash", "stun" }, bf = { "slash", "each" }, ar = { "buff", "self" } },
  PRIEST = { smite = { "holy", "proj" }, swp = { "shadow", "proj" }, pws = { "shield", "bubble" }, renew = { "heal", "self" },
             mb = { "shadow", "proj" }, scream = { "shadow", "stun" }, nova = { "holy", "each" } },
  SHAMAN = { lb = { "lightning", "proj" }, es = { "rock", "proj" }, hw = { "heal", "self" }, fs = { "fire", "proj" },
             wf = { "buff", "self" }, cl = { "lightning", "multi" }, storm = { "lightning", "hit" } },
  MAGE = { fb = { "fire", "proj" }, blast = { "fire", "hit" }, nova = { "frost", "stun" }, ae = { "arcane", "nova" },
           bliz = { "frost", "rain" }, pyro = { "fire", "proj" }, block = { "shield", "bubble", { 0.7, 0.9, 1 } },
           barrier = { "shield", "bubble", { 0.6, 0.85, 1 } }, ap = { "arcane", "self" } },
  WARLOCK = { sb = { "shadow", "proj" }, immo = { "fire", "hit" }, corr = { "shadow", "proj" }, fear = { "shadow", "stun" },
              dl = { "shadow", "drain" }, rof = { "fire", "rain" }, burn = { "shadow", "proj" }, coil = { "shadow", "proj" } },
  DRUID = { wrath = { "nature", "proj" }, ht = { "heal", "self" }, mf = { "moon", "rain" }, roots = { "nature", "stun" },
            rejuv = { "heal", "self" }, fb = { "slash", "hit" }, hurr = { "nature", "rain" }, bark = { "shield", "bubble", { 0.6, 0.45, 0.3 } } },
}
-- fallback by kind for anything not listed above
local BY_KIND = { nuke = { "impact", "hit" }, execute = { "slash", "hit" }, drain = { "shadow", "drain" }, dot = { "poison", "proj" },
                  aoe = { "impact", "each" }, heal = { "heal", "self" }, shield = { "shield", "bubble" }, buff = { "buff", "self" },
                  defense = { "shield", "bubble" }, stun = { "stun", "stun" } }
TCF.SPELL_FX = {
  For = function(class, key, kind)
    local c = SPELL[class]
    return (c and c[key]) or BY_KIND[kind]
  end,
  -- colour of the impact burst after a projectile lands
  TINT = { fire = { 1, 0.6, 0.2 }, frost = { 0.6, 0.9, 1 }, shadow = { 0.75, 0.45, 1 }, arcane = { 1, 0.6, 0.95 }, holy = { 1, 0.95, 0.5 },
           nature = { 0.5, 1, 0.4 }, lightning = { 0.7, 0.9, 1 }, arrow = { 1, 1, 1 }, poison = { 0.55, 1, 0.3 }, moon = { 0.8, 0.85, 1 },
           rock = { 0.85, 0.7, 0.5 }, impact = { 1, 1, 1 }, slash = { 1, 1, 1 } },
}

-- Passive abilities and auras (never cast, always on) still show in fights (AdventureFX.lua):
--   aura  (a ring at the cat's feet when a pack appears), form (a sparkle burst on the cat when a pack
--   appears), proc (a sparkle on the target with every basic hit), pet (claws strike the target every
--   few seconds), totem (a totem stands by the cat and throws small fire bolts), orbs (orbs circle the
--   cat when a pack appears), guard (a shadow shield flashes on the cat when it is hit, now and then)
-- { sprite, mode, tint }
local PASSIVE = {
  PALADIN = { sor = { "sparkle", "proc", { 1, 0.9, 0.45 } }, dev = { "aura", "aura", { 1, 0.85, 0.35 } },
              bom = { "aura", "aura", { 1, 0.6, 0.25 } } },
  HUNTER = { pet = { "claw", "pet", { 1, 0.92, 0.8 } }, ts = { "aura", "aura", { 0.6, 1, 0.55 } } },
  PRIEST = { ["if"] = { "aura", "aura", { 1, 0.65, 0.3 } }, sf = { "aura", "aura", { 0.7, 0.4, 1 } } },
  SHAMAN = { ls = { "orb", "orbs", { 0.7, 0.88, 1 } }, st = { "totem", "totem" } },
  MAGE = { fa = { "aura", "aura", { 0.65, 0.9, 1 } } },
  WARLOCK = { vw = { "shield", "guard", { 0.7, 0.45, 1 } } },
  DRUID = { cat = { "sparkle", "form", { 1, 0.85, 0.5 } } },
}
TCF.SPELL_FX.Passive = function(class, key)
  local c = PASSIVE[class]
  return c and c[key]
end
-- the damage school a sprite stands for (picks the game's impact visual when an ability has none)
TCF.SPELL_FX.SCHOOL = { fire = "fire", frost = "frost", shadow = "shadow", arcane = "arcane", holy = "holy", nature = "nature",
  lightning = "nature", poison = "nature", moon = "arcane", rock = "nature", arrow = "physical", slash = "physical", impact = "physical",
  stun = "physical" }

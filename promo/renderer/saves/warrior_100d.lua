-- TapCatForeverDB after 100 days (casual player, WARRIOR), clock 8641000
_SIM_CLOCK = 8641000
_SIM_T0 = 1700000000
_SIM_CLASS = 'WARRIOR'
TapCatForeverDB = (function() return {
 stats = {
  pets = 0,
  frenzies = 0,
  chests = 0,
  drops = 0,
  classesPlayed = {
   MAGE = true,
   WARRIOR = true
  },
  fishAuto = 323237,
  peakTPS = 0,
  glints = 20354
 },
 careCoins = true,
 coins = 14216,
 achievements = {},
 daily = {
  streak = 1,
  last = "20261221",
  best = 1
 },
 classProgress = {
  HUNTER = {},
  WARRIOR = {},
  ROGUE = {},
  MAGE = {},
  PRIEST = {},
  WARLOCK = {},
  DRUID = {},
  PALADIN = {},
  SHAMAN = {}
 },
 coinFrac = 0,
 companions = {
  owned = {
   skyledger = 1702506600
  },
  v175 = true
 },
 quests = {
  wk = 1797346800,
  week = 1797346800,
  rday = "20261221",
  day = "20261221",
  id = 1,
  daily = {
   [1] = {
    reward = 90,
    base = 0,
    goal = 3,
    claimed = false,
    tickets = 6,
    desc = "Clear 3 new Adventure stage(s).",
    name = "Into the Unknown",
    tier = 1,
    kind = "daily",
    icon = "INV_Misc_Map_01",
    counter = "stages"
   },
   [2] = {
    reward = 90,
    base = 0,
    goal = 1,
    claimed = false,
    tickets = 6,
    desc = "Send 1 expedition(s).",
    name = "Send Them Off",
    tier = 1,
    kind = "daily",
    icon = "INV_Misc_Map_01",
    counter = "expeditions"
   },
   [3] = {
    reward = 270,
    base = 0,
    goal = 12,
    claimed = false,
    tickets = 8,
    desc = "Defeat 12 Adventure bosses.",
    name = "Boss Bounty",
    tier = 2,
    kind = "daily",
    icon = "INV_Misc_Head_Dragon_01",
    counter = "bosses"
   }
  },
  weekly = {},
  v = 2
 },
 monument = {
  exTotal = 0,
  ex = {
   bought = 0,
   week = 0
  },
  byClass = {
   WARRIOR = 1.0620775012804788e+19
  },
  tier = 13,
  progress = 6.2143699147738726e+18,
  poured = 1.0620775012804788e+19,
  best = {
   WARRIOR = 8624885544427.2305
  },
  paid = 13
 },
 chars = {
  ["Kittyhawk-Forever"] = {
   shop = {
    bought = {},
    stock = {
     [1] = "MAGE:head_wizard:1",
     [2] = "MAGE:fx_runes:5",
     [3] = "fx_bubbles_soft"
    },
    day = "20261221",
    featuredDay = "20261221",
    rerolls = 0,
    featured = {
     MAGE = "skin_snowshoe"
    }
   },
   keys = {},
   started = true,
   gear = {},
   class = "WARRIOR",
   carePackage = true,
   migrated = true
  }
 },
 awaySeen = 1797885504,
 away = {
  rows = {
   tickets = {
    lines = {},
    order = 60,
    open = "quests",
    lead = "You got ",
    key = "tickets",
    title = "Prize Tickets",
    icon = "INV_Misc_Ticket_Darkmoon_01",
    parts = {
     [1] = {
      one = "Prize Ticket",
      many = "Prize Tickets",
      n = 100
     }
    }
   },
   autofish = {
    lines = {},
    order = 32,
    open = "bag",
    lead = "Your cat and Pip caught ",
    key = "autofish",
    button = "Bag",
    title = "Fishing",
    icon = "Trade_Fishing",
    parts = {
     [1] = {
      one = "fish",
      many = "fish",
      n = 297000
     },
     [2] = {
      gold = true,
      one = "Trade Gold",
      n = 9.8763059053610988e+18
     },
     [3] = {
      one = "visit from Mr. Pinchy",
      many = "visits from Mr. Pinchy",
      n = 117
     },
     [4] = {
      one = "Message in a Bottle",
      many = "Messages in a Bottle",
      n = 319
     },
     [5] = {
      one = "Adventurer's Strongbox",
      color = "ff1eff00",
      many = "Adventurer's Strongboxes",
      n = 39
     },
     [6] = {
      one = "Prize Ticket for your Ticket Jar",
      many = "Prize Tickets for your Ticket Jar",
      n = 954
     },
     [7] = {
      one = "TapCoin from your full Ticket Jar",
      many = "TapCoins from your full Ticket Jar",
      n = 20
     }
    }
   }
  },
  login = 1797885504,
  from = 1797885504
 },
 deathRoll = {},
 classAchPending = {},
 ui = {
  partyCats = true,
  point = {
   [1] = "BOTTOM",
   [2] = "BOTTOM",
   [3] = 0,
   [4] = 200
  },
  scale = 1,
  textScale = 1,
  minimap = {
   angle = 215,
   hide = false
  },
  hudLayout = {
   [1] = 166,
   [2] = true
  },
  showTaps = true,
  clickThrough = false,
  locked = false,
  partySide = "right",
  sound = false,
  chat = false,
  show3dWeapons = true,
  popups = true,
  tapFaces = true,
  showXP = true,
  textAbove = true,
  cat3d = true,
  alpha = 1,
  chestAnim = true,
  textAboveSet = true,
  showCoins = true,
  catOnly = false,
  shown = true,
  racial = true,
  mouse = true,
  cartoon = true,
  showLevel = true
 },
 casino = {
  blackjack = {
   wagered = 0,
   played = 0,
   won = 0,
   biggest = 0
  },
  total = {
   wagered = 0,
   played = 0,
   won = 0,
   biggest = 0
  },
  deathroll = {
   wagered = 0,
   played = 0,
   won = 0,
   biggest = 0
  },
  pending = {},
  slots = {
   wagered = 0,
   played = 0,
   won = 0,
   biggest = 0
  },
  rps = {
   wagered = 0,
   played = 0,
   won = 0,
   biggest = 0
  }
 },
 coinsSpent = 0,
 coinsEarned = 14216,
 titles = {
  Tradesman = true,
  ["Master Trader"] = true,
  Tycoon = true,
  ["Merchant Baron"] = true
 },
 taps = 0,
 version = 3,
 levelPaid = {},
 classAch = {
  HUNTER = {},
  WARRIOR = {},
  ROGUE = {},
  MAGE = {},
  PRIEST = {},
  WARLOCK = {},
  DRUID = {},
  PALADIN = {},
  SHAMAN = {}
 },
 charsMigrated = true,
 cats = {
  loadouts = {
   HUNTER = {},
   WARRIOR = {},
   ROGUE = {},
   MAGE = {},
   PRIEST = {},
   WARLOCK = {},
   DRUID = {},
   PALADIN = {},
   SHAMAN = {}
  },
  classData = {
   HUNTER = {
    adv = {
     best = 0,
     kills = 0,
     auto = true,
     tier = 1,
     newStages = 0,
     bossKills = 0,
     stage = 1,
     cleared = {}
    },
    bag = {
     [8180] = 1
    },
    itemSources = {
     fur_cream = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PRIEST:wpn_wand:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["DRUID:wpn_staff:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["HUNTER:chest_furmantle:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     skin_orange = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARLOCK:chest_robe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["SHAMAN:wpn_totem:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["SHAMAN:chest_furmantle:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["MAGE:wpn_staff:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARRIOR:chest_plate:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["DRUID:chest_leaves:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARLOCK:wpn_scythe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PALADIN:wpn_hammer:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["MAGE:chest_robe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PRIEST:chest_vestment:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_silver = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["ROGUE:wpn_dagger:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     tap_puff = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARRIOR:wpn_sword:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["HUNTER:wpn_bow:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_snow = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["ROGUE:chest_leather:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_ginger = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PALADIN:chest_plate:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_peach = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     }
    },
    xpCurve2 = true,
    placeholderFixed = true,
    abilityRanks = {},
    starterFixed2 = true,
    hunterBow = true,
    bagChecked = true,
    abilities = {},
    starterFixed = true,
    gear = {
     RANGED = 8180
    },
    level = 1,
    owned = {
     fur_cream = 1,
     ["PRIEST:wpn_wand:1"] = 1,
     ["DRUID:wpn_staff:1"] = 1,
     ["HUNTER:chest_furmantle:1"] = 1,
     skin_orange = 1,
     ["WARLOCK:chest_robe:1"] = 1,
     ["SHAMAN:wpn_totem:1"] = 1,
     ["SHAMAN:chest_furmantle:1"] = 1,
     ["MAGE:wpn_staff:1"] = 1,
     ["WARRIOR:chest_plate:1"] = 1,
     ["DRUID:chest_leaves:1"] = 1,
     ["WARLOCK:wpn_scythe:1"] = 1,
     ["PALADIN:wpn_hammer:1"] = 1,
     ["MAGE:chest_robe:1"] = 1,
     ["PRIEST:chest_vestment:1"] = 1,
     fur_silver = 1,
     ["ROGUE:wpn_dagger:1"] = 1,
     tap_puff = 1,
     ["WARRIOR:wpn_sword:1"] = 1,
     ["HUNTER:wpn_bow:1"] = 1,
     fur_snow = 1,
     ["ROGUE:chest_leather:1"] = 1,
     fur_ginger = 1,
     ["PALADIN:chest_plate:1"] = 1,
     fur_peach = 1
    },
    xp = 0
   },
   WARRIOR = {
    bag = {
     [18957] = 1
    },
    owned = {
     fur_cream = 1,
     ["PRIEST:wpn_wand:1"] = 1,
     skin_tycoon = 1,
     ["DRUID:wpn_staff:1"] = 1,
     ["HUNTER:chest_furmantle:1"] = 1,
     skin_orange = 1,
     ["WARLOCK:chest_robe:1"] = 1,
     ["SHAMAN:wpn_totem:1"] = 1,
     ["SHAMAN:chest_furmantle:1"] = 1,
     ["MAGE:wpn_staff:1"] = 1,
     ["WARRIOR:chest_plate:1"] = 1,
     ["DRUID:chest_leaves:1"] = 1,
     ["WARLOCK:wpn_scythe:1"] = 1,
     ["PALADIN:wpn_hammer:1"] = 1,
     ["MAGE:chest_robe:1"] = 1,
     ["PRIEST:chest_vestment:1"] = 1,
     fur_silver = 1,
     ["ROGUE:wpn_dagger:1"] = 1,
     tap_puff = 1,
     ["WARRIOR:wpn_sword:1"] = 1,
     ["HUNTER:wpn_bow:1"] = 1,
     fur_snow = 1,
     ["ROGUE:chest_leather:1"] = 1,
     fur_ginger = 1,
     ["PALADIN:chest_plate:1"] = 1,
     fur_peach = 1
    },
    companion = "skyledger",
    gear = {
     MAINHAND = 18957
    },
    level = 1,
    adv = {
     best = 0,
     kills = 0,
     auto = true,
     tier = 1,
     newStages = 0,
     bossKills = 0,
     stage = 1,
     cleared = {}
    },
    chests = {
     strong = {
      [1] = 39
     }
    },
    xpCurve2 = true,
    xp = 0,
    itemSources = {
     fur_cream = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PRIEST:wpn_wand:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     skin_tycoon = {
      last = {
       [1] = "Hall of Renown (10000 Renown)",
       [2] = 1702161000
      },
      first = {
       [1] = "Hall of Renown (10000 Renown)",
       [2] = 1702161000
      }
     },
     ["DRUID:wpn_staff:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["HUNTER:chest_furmantle:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     skin_orange = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARLOCK:chest_robe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["SHAMAN:wpn_totem:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["SHAMAN:chest_furmantle:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["MAGE:wpn_staff:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARRIOR:chest_plate:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["DRUID:chest_leaves:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARLOCK:wpn_scythe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PALADIN:wpn_hammer:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["MAGE:chest_robe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PRIEST:chest_vestment:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_silver = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["ROGUE:wpn_dagger:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     tap_puff = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARRIOR:wpn_sword:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["HUNTER:wpn_bow:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_snow = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["ROGUE:chest_leather:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_ginger = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PALADIN:chest_plate:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_peach = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     }
    },
    bagChecked = true,
    abilities = {},
    starterFixed = true,
    trade = {
     last = 1708641000,
     renown = 102196,
     soldSince170 = true,
     prestiges = 13,
     mats = {
      tin = 20000,
      pinchy = 127,
      iron = 20000,
      boot = 20000,
      obsidian = 20000,
      darkiron = 20000,
      arcane = 20000,
      blackmouth = 0,
      thorium = 20000,
      smallfish = 0,
      copper = 20000,
      eel = 1818,
      whitescale = 1788,
      sunscale = 0,
      bristle = 0,
      trout = 0,
      rockscale = 0,
      starruby = 1377,
      nightfin = 0,
      mithril = 20000,
      elementium = 20000,
      blackdiamond = 3110,
      longjaw = 0,
      bloodmountain = 143
     },
     milestones = {
      mining9_100 = true,
      mining3_100 = true,
      mining4_100 = true,
      mining8_25 = true,
      mining5_100 = true,
      mining1_300 = true,
      mining6_100 = true,
      mining1_25 = true,
      mining5_25 = true,
      mining9_25 = true,
      mining3_25 = true,
      mining8_100 = true,
      mining7_100 = true,
      mining2_25 = true,
      mining6_25 = true,
      mining2_100 = true,
      mining1_100 = true,
      mining4_25 = true,
      mining7_25 = true
     },
     speed = {},
     aid = {
      up = {}
     },
     announced = {
      herbalism = true,
      cooking = true,
      fishing = true,
      firstaid = true
     },
     matBank = {
      boot = {
       v = 2828646711365.1885,
       n = 20000
      },
      eel = {
       v = 16110957960887.182,
       n = 1818
      },
      pinchy = {
       v = 6818971577582.5,
       n = 127
      },
      whitescale = {
       v = 19953089605147.824,
       n = 1788
      }
     },
     renownFix1713 = true,
     hall = {
      legacy = {
       prosperity = 42
      },
      miles = {
       [5000] = 1701901800,
       [20000] = 1702506600,
       [2500] = 1701644100,
       [10000] = 1702161000,
       [1000] = 1701383400
      },
      crest = 0
     },
     cook = {
      up = {},
      known = {},
      cp = 0,
      pot = {}
     },
     matCarry = {
      tin = 0.4075927734375,
      copper = 0.53125,
      iron = 0.3638916015625,
      elementium = 0.17927896976470947,
      obsidian = 0.87977689504623413,
      darkiron = 0.67090606689453125,
      mithril = 0.97540283203125,
      thorium = 0.278656005859375,
      arcane = 0.27909088134765625
     },
     famMoved = true,
     renownCurve180 = true,
     skillBest = {
      cloth = 1,
      mining = 300,
      skinning = 1
     },
     renownEver = 102196,
     runEarned = 1.1909261356854947e+20,
     lifetime = 1.3654557255658352e+20,
     tools = {
      cloth = 0,
      mining = 75,
      skinning = 0
     },
     garden = {
      want = {},
      plots = {},
      up = {},
      n = 3
     },
     ws = {
      found = 4630,
      best = 21,
      combo = 0
     },
     fish = {
      spot = 5,
      day = {
       pinchy = 1,
       gold = 3.6581293546387411e+17,
       d = "20240222",
       bottles = 10,
       n = 4050
      },
      v191 = true,
      ap = 33.5,
      bp = 13.5,
      bestInc = 86158239983881.047,
      buddy = 5
     },
     spotsOpen = {
      [8] = true,
      [7] = true,
      [9] = true
     },
     skill = {
      fishing = 300,
      mining = 300
     },
     upgrades = {
      mining5_1 = true,
      mining8_1 = true,
      mining5_2 = true,
      mining7_2 = true,
      mining6_0 = true,
      mining3_2 = true,
      mining5_0 = true,
      mining7_1 = true,
      mining2_1 = true,
      mining1_1 = true,
      mining2_0 = true,
      mining_all2 = true,
      mining6_2 = true,
      mining8_0 = true,
      mining1_0 = true,
      mining9_0 = true,
      mining4_2 = true,
      mining6_1 = true,
      mining3_1 = true,
      mining3_0 = true,
      mining1_2 = true,
      mining2_2 = true,
      mining_all1 = true,
      mining_all0 = true,
      mining4_0 = true,
      mining7_0 = true,
      mining4_1 = true
     },
     bagKeep = {},
     ops = {
      cloth = {
       [1] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [2] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [3] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [4] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [5] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [6] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [7] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [8] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [9] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       }
      },
      mining = {
       [1] = {
        hxp = 37889537,
        p = 0.59999999997671694,
        htrait = "lucky",
        hname = "Brannik",
        mgr = true,
        run = true,
        n = 457
       },
       [2] = {
        hxp = 3948655,
        p = 0.83333333332848269,
        htrait = "strong",
        hname = "Gorm",
        mgr = true,
        run = true,
        n = 234
       },
       [3] = {
        hxp = 1972948,
        p = 0.16666666666424135,
        htrait = "lucky",
        hname = "Dagna",
        mgr = true,
        run = true,
        n = 231
       },
       [4] = {
        hxp = 971948,
        p = 0.83333333333212067,
        htrait = "lucky",
        hname = "Durgan",
        mgr = true,
        run = true,
        n = 227
       },
       [5] = {
        hxp = 471438,
        p = 0.375,
        htrait = "lucky",
        hname = "Muradin Jr.",
        mgr = true,
        run = true,
        n = 224
       },
       [6] = {
        hxp = 110652,
        p = 0.35416666666515084,
        htrait = "lucky",
        hname = "Kragg",
        mgr = true,
        run = true,
        n = 223
       },
       [7] = {
        hxp = 35386,
        p = 0.080729166671289931,
        htrait = "strong",
        hname = "Rokk",
        mgr = true,
        run = true,
        n = 200
       },
       [8] = {
        hxp = 20620.599999999435,
        p = 0.026041666661114959,
        htrait = "steady",
        hname = "Rokk",
        mgr = true,
        run = true,
        n = 177
       },
       [9] = {
        hxp = 9878.7000000000044,
        p = 0.96712239583820292,
        htrait = "steady",
        hname = "Tova",
        mgr = true,
        run = true,
        n = 148
       }
      },
      skinning = {
       [1] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [2] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [3] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [4] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [5] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [6] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [7] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [8] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [9] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       }
      }
     },
     gold = 3.8502902469291494e+18,
     commReach = 9,
     gatherCut170 = true,
     bagSold = 14671479296561372,
     depth = {
      perks = {
       keeneye = 5,
       masterwork = 3,
       sharptools = 4,
       rested = 1,
       orders = 2,
       helpers = 5,
       glints = 3
      },
      orders = {},
      rp = 3911,
      spec = {},
      rep = {},
      cds = {}
     },
     bagSoldN = 535844684375640,
     buy = 1
    },
    abilityRanks = {},
    placeholderFixed = true,
    starterFixed2 = true
   },
   ROGUE = {
    adv = {
     best = 0,
     kills = 0,
     auto = true,
     tier = 1,
     newStages = 0,
     bossKills = 0,
     stage = 1,
     cleared = {}
    },
    bag = {
     [4947] = 1
    },
    itemSources = {
     fur_cream = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PRIEST:wpn_wand:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["DRUID:wpn_staff:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["HUNTER:chest_furmantle:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     skin_orange = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARLOCK:chest_robe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["SHAMAN:wpn_totem:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["SHAMAN:chest_furmantle:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["MAGE:wpn_staff:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARRIOR:chest_plate:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["DRUID:chest_leaves:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARLOCK:wpn_scythe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PALADIN:wpn_hammer:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["MAGE:chest_robe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PRIEST:chest_vestment:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_silver = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["ROGUE:wpn_dagger:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     tap_puff = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARRIOR:wpn_sword:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["HUNTER:wpn_bow:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_snow = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["ROGUE:chest_leather:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_ginger = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PALADIN:chest_plate:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_peach = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     }
    },
    xpCurve2 = true,
    abilityRanks = {},
    placeholderFixed = true,
    starterFixed2 = true,
    bagChecked = true,
    abilities = {},
    starterFixed = true,
    gear = {
     MAINHAND = 4947
    },
    level = 1,
    owned = {
     fur_cream = 1,
     ["PRIEST:wpn_wand:1"] = 1,
     ["DRUID:wpn_staff:1"] = 1,
     ["HUNTER:chest_furmantle:1"] = 1,
     skin_orange = 1,
     ["WARLOCK:chest_robe:1"] = 1,
     ["SHAMAN:wpn_totem:1"] = 1,
     ["SHAMAN:chest_furmantle:1"] = 1,
     ["MAGE:wpn_staff:1"] = 1,
     ["WARRIOR:chest_plate:1"] = 1,
     ["DRUID:chest_leaves:1"] = 1,
     ["WARLOCK:wpn_scythe:1"] = 1,
     ["PALADIN:wpn_hammer:1"] = 1,
     ["MAGE:chest_robe:1"] = 1,
     ["PRIEST:chest_vestment:1"] = 1,
     fur_silver = 1,
     ["ROGUE:wpn_dagger:1"] = 1,
     tap_puff = 1,
     ["WARRIOR:wpn_sword:1"] = 1,
     ["HUNTER:wpn_bow:1"] = 1,
     fur_snow = 1,
     ["ROGUE:chest_leather:1"] = 1,
     fur_ginger = 1,
     ["PALADIN:chest_plate:1"] = 1,
     fur_peach = 1
    },
    xp = 0
   },
   MAGE = {
    bag = {
     [9514] = 1
    },
    owned = {
     fur_cream = 1,
     ["PRIEST:wpn_wand:1"] = 1,
     ["DRUID:wpn_staff:1"] = 1,
     ["HUNTER:chest_furmantle:1"] = 1,
     skin_orange = 1,
     ["WARLOCK:chest_robe:1"] = 1,
     ["SHAMAN:wpn_totem:1"] = 1,
     ["SHAMAN:chest_furmantle:1"] = 1,
     ["MAGE:wpn_staff:1"] = 1,
     ["WARRIOR:chest_plate:1"] = 1,
     ["DRUID:chest_leaves:1"] = 1,
     ["WARLOCK:wpn_scythe:1"] = 1,
     ["PALADIN:wpn_hammer:1"] = 1,
     ["MAGE:chest_robe:1"] = 1,
     ["PRIEST:chest_vestment:1"] = 1,
     fur_silver = 1,
     ["ROGUE:wpn_dagger:1"] = 1,
     tap_puff = 1,
     ["WARRIOR:wpn_sword:1"] = 1,
     ["HUNTER:wpn_bow:1"] = 1,
     fur_snow = 1,
     ["ROGUE:chest_leather:1"] = 1,
     fur_ginger = 1,
     ["PALADIN:chest_plate:1"] = 1,
     fur_peach = 1
    },
    gear = {
     MAINHAND = 9514
    },
    level = 1,
    adv = {
     best = 0,
     kills = 0,
     auto = true,
     tier = 1,
     newStages = 0,
     bossKills = 0,
     stage = 1,
     cleared = {}
    },
    purr = {
     best = 0,
     days = 0,
     run = 0
    },
    itemSources = {
     fur_cream = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PRIEST:wpn_wand:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["DRUID:wpn_staff:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["HUNTER:chest_furmantle:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     skin_orange = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARLOCK:chest_robe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["SHAMAN:wpn_totem:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["SHAMAN:chest_furmantle:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["MAGE:wpn_staff:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARRIOR:chest_plate:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["DRUID:chest_leaves:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARLOCK:wpn_scythe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PALADIN:wpn_hammer:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["MAGE:chest_robe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PRIEST:chest_vestment:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_silver = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["ROGUE:wpn_dagger:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     tap_puff = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARRIOR:wpn_sword:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["HUNTER:wpn_bow:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_snow = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["ROGUE:chest_leather:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_ginger = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PALADIN:chest_plate:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_peach = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     }
    },
    xpCurve2 = true,
    xp = 0,
    starterFixed2 = true,
    gearEnchant = {},
    bagChecked = true,
    abilities = {},
    starterFixed = true,
    trade = {
     last = 1797885504,
     upgrades = {},
     soldSince170 = true,
     prestiges = 0,
     renownEver = 0,
     mats = {},
     runEarned = 0,
     milestones = {},
     tools = {
      cloth = 0,
      mining = 0,
      skinning = 0
     },
     announced = {},
     renownFix1713 = true,
     gatherCut170 = true,
     speed = {},
     ops = {
      cloth = {
       [1] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [2] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [3] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [4] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [5] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [6] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [7] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [8] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [9] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       }
      },
      mining = {
       [1] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [2] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [3] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [4] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [5] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [6] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [7] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [8] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [9] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       }
      },
      skinning = {
       [1] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [2] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [3] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [4] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [5] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [6] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [7] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [8] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       },
       [9] = {
        mgr = false,
        p = 0,
        run = false,
        n = 0
       }
      }
     },
     lifetime = 0,
     skill = {},
     famMoved = true,
     renown = 0,
     renownCurve180 = true,
     gold = 0,
     buy = 1
    },
    abilityRanks = {},
    placeholderFixed = true,
    dyes = {}
   },
   PRIEST = {
    adv = {
     best = 0,
     kills = 0,
     auto = true,
     tier = 1,
     newStages = 0,
     bossKills = 0,
     stage = 1,
     cleared = {}
    },
    bag = {
     [9603] = 1
    },
    itemSources = {
     fur_cream = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PRIEST:wpn_wand:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["DRUID:wpn_staff:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["HUNTER:chest_furmantle:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     skin_orange = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARLOCK:chest_robe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["SHAMAN:wpn_totem:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["SHAMAN:chest_furmantle:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["MAGE:wpn_staff:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARRIOR:chest_plate:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["DRUID:chest_leaves:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARLOCK:wpn_scythe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PALADIN:wpn_hammer:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["MAGE:chest_robe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PRIEST:chest_vestment:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_silver = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["ROGUE:wpn_dagger:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     tap_puff = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARRIOR:wpn_sword:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["HUNTER:wpn_bow:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_snow = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["ROGUE:chest_leather:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_ginger = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PALADIN:chest_plate:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_peach = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     }
    },
    xpCurve2 = true,
    abilityRanks = {},
    placeholderFixed = true,
    starterFixed2 = true,
    bagChecked = true,
    abilities = {},
    starterFixed = true,
    gear = {
     MAINHAND = 9603
    },
    level = 1,
    owned = {
     fur_cream = 1,
     ["PRIEST:wpn_wand:1"] = 1,
     ["DRUID:wpn_staff:1"] = 1,
     ["HUNTER:chest_furmantle:1"] = 1,
     skin_orange = 1,
     ["WARLOCK:chest_robe:1"] = 1,
     ["SHAMAN:wpn_totem:1"] = 1,
     ["SHAMAN:chest_furmantle:1"] = 1,
     ["MAGE:wpn_staff:1"] = 1,
     ["WARRIOR:chest_plate:1"] = 1,
     ["DRUID:chest_leaves:1"] = 1,
     ["WARLOCK:wpn_scythe:1"] = 1,
     ["PALADIN:wpn_hammer:1"] = 1,
     ["MAGE:chest_robe:1"] = 1,
     ["PRIEST:chest_vestment:1"] = 1,
     fur_silver = 1,
     ["ROGUE:wpn_dagger:1"] = 1,
     tap_puff = 1,
     ["WARRIOR:wpn_sword:1"] = 1,
     ["HUNTER:wpn_bow:1"] = 1,
     fur_snow = 1,
     ["ROGUE:chest_leather:1"] = 1,
     fur_ginger = 1,
     ["PALADIN:chest_plate:1"] = 1,
     fur_peach = 1
    },
    xp = 0
   },
   WARLOCK = {
    adv = {
     best = 0,
     kills = 0,
     auto = true,
     tier = 1,
     newStages = 0,
     bossKills = 0,
     stage = 1,
     cleared = {}
    },
    bag = {
     [4974] = 1
    },
    itemSources = {
     fur_cream = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PRIEST:wpn_wand:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["DRUID:wpn_staff:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["HUNTER:chest_furmantle:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     skin_orange = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARLOCK:chest_robe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["SHAMAN:wpn_totem:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["SHAMAN:chest_furmantle:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["MAGE:wpn_staff:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARRIOR:chest_plate:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["DRUID:chest_leaves:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARLOCK:wpn_scythe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PALADIN:wpn_hammer:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["MAGE:chest_robe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PRIEST:chest_vestment:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_silver = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["ROGUE:wpn_dagger:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     tap_puff = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARRIOR:wpn_sword:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["HUNTER:wpn_bow:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_snow = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["ROGUE:chest_leather:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_ginger = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PALADIN:chest_plate:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_peach = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     }
    },
    xpCurve2 = true,
    abilityRanks = {},
    placeholderFixed = true,
    starterFixed2 = true,
    bagChecked = true,
    abilities = {},
    starterFixed = true,
    gear = {
     MAINHAND = 4974
    },
    level = 1,
    owned = {
     fur_cream = 1,
     ["PRIEST:wpn_wand:1"] = 1,
     ["DRUID:wpn_staff:1"] = 1,
     ["HUNTER:chest_furmantle:1"] = 1,
     skin_orange = 1,
     ["WARLOCK:chest_robe:1"] = 1,
     ["SHAMAN:wpn_totem:1"] = 1,
     ["SHAMAN:chest_furmantle:1"] = 1,
     ["MAGE:wpn_staff:1"] = 1,
     ["WARRIOR:chest_plate:1"] = 1,
     ["DRUID:chest_leaves:1"] = 1,
     ["WARLOCK:wpn_scythe:1"] = 1,
     ["PALADIN:wpn_hammer:1"] = 1,
     ["MAGE:chest_robe:1"] = 1,
     ["PRIEST:chest_vestment:1"] = 1,
     fur_silver = 1,
     ["ROGUE:wpn_dagger:1"] = 1,
     tap_puff = 1,
     ["WARRIOR:wpn_sword:1"] = 1,
     ["HUNTER:wpn_bow:1"] = 1,
     fur_snow = 1,
     ["ROGUE:chest_leather:1"] = 1,
     fur_ginger = 1,
     ["PALADIN:chest_plate:1"] = 1,
     fur_peach = 1
    },
    xp = 0
   },
   DRUID = {
    adv = {
     best = 0,
     kills = 0,
     auto = true,
     tier = 1,
     newStages = 0,
     bossKills = 0,
     stage = 1,
     cleared = {}
    },
    bag = {
     [3446] = 1
    },
    itemSources = {
     fur_cream = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PRIEST:wpn_wand:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["DRUID:wpn_staff:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["HUNTER:chest_furmantle:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     skin_orange = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARLOCK:chest_robe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["SHAMAN:wpn_totem:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["SHAMAN:chest_furmantle:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["MAGE:wpn_staff:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARRIOR:chest_plate:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["DRUID:chest_leaves:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARLOCK:wpn_scythe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PALADIN:wpn_hammer:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["MAGE:chest_robe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PRIEST:chest_vestment:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_silver = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["ROGUE:wpn_dagger:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     tap_puff = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARRIOR:wpn_sword:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["HUNTER:wpn_bow:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_snow = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["ROGUE:chest_leather:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_ginger = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PALADIN:chest_plate:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_peach = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     }
    },
    xpCurve2 = true,
    abilityRanks = {},
    placeholderFixed = true,
    starterFixed2 = true,
    bagChecked = true,
    abilities = {},
    starterFixed = true,
    gear = {
     MAINHAND = 3446
    },
    level = 1,
    owned = {
     fur_cream = 1,
     ["PRIEST:wpn_wand:1"] = 1,
     ["DRUID:wpn_staff:1"] = 1,
     ["HUNTER:chest_furmantle:1"] = 1,
     skin_orange = 1,
     ["WARLOCK:chest_robe:1"] = 1,
     ["SHAMAN:wpn_totem:1"] = 1,
     ["SHAMAN:chest_furmantle:1"] = 1,
     ["MAGE:wpn_staff:1"] = 1,
     ["WARRIOR:chest_plate:1"] = 1,
     ["DRUID:chest_leaves:1"] = 1,
     ["WARLOCK:wpn_scythe:1"] = 1,
     ["PALADIN:wpn_hammer:1"] = 1,
     ["MAGE:chest_robe:1"] = 1,
     ["PRIEST:chest_vestment:1"] = 1,
     fur_silver = 1,
     ["ROGUE:wpn_dagger:1"] = 1,
     tap_puff = 1,
     ["WARRIOR:wpn_sword:1"] = 1,
     ["HUNTER:wpn_bow:1"] = 1,
     fur_snow = 1,
     ["ROGUE:chest_leather:1"] = 1,
     fur_ginger = 1,
     ["PALADIN:chest_plate:1"] = 1,
     fur_peach = 1
    },
    xp = 0
   },
   PALADIN = {
    adv = {
     best = 0,
     kills = 0,
     auto = true,
     tier = 1,
     newStages = 0,
     bossKills = 0,
     stage = 1,
     cleared = {}
    },
    bag = {
     [3223] = 1
    },
    itemSources = {
     fur_cream = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PRIEST:wpn_wand:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["DRUID:wpn_staff:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["HUNTER:chest_furmantle:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     skin_orange = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARLOCK:chest_robe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["SHAMAN:wpn_totem:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["SHAMAN:chest_furmantle:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["MAGE:wpn_staff:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARRIOR:chest_plate:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["DRUID:chest_leaves:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARLOCK:wpn_scythe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PALADIN:wpn_hammer:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["MAGE:chest_robe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PRIEST:chest_vestment:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_silver = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["ROGUE:wpn_dagger:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     tap_puff = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARRIOR:wpn_sword:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["HUNTER:wpn_bow:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_snow = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["ROGUE:chest_leather:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_ginger = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PALADIN:chest_plate:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_peach = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     }
    },
    xpCurve2 = true,
    abilityRanks = {},
    placeholderFixed = true,
    starterFixed2 = true,
    bagChecked = true,
    abilities = {},
    starterFixed = true,
    gear = {
     MAINHAND = 3223
    },
    level = 1,
    owned = {
     fur_cream = 1,
     ["PRIEST:wpn_wand:1"] = 1,
     ["DRUID:wpn_staff:1"] = 1,
     ["HUNTER:chest_furmantle:1"] = 1,
     skin_orange = 1,
     ["WARLOCK:chest_robe:1"] = 1,
     ["SHAMAN:wpn_totem:1"] = 1,
     ["SHAMAN:chest_furmantle:1"] = 1,
     ["MAGE:wpn_staff:1"] = 1,
     ["WARRIOR:chest_plate:1"] = 1,
     ["DRUID:chest_leaves:1"] = 1,
     ["WARLOCK:wpn_scythe:1"] = 1,
     ["PALADIN:wpn_hammer:1"] = 1,
     ["MAGE:chest_robe:1"] = 1,
     ["PRIEST:chest_vestment:1"] = 1,
     fur_silver = 1,
     ["ROGUE:wpn_dagger:1"] = 1,
     tap_puff = 1,
     ["WARRIOR:wpn_sword:1"] = 1,
     ["HUNTER:wpn_bow:1"] = 1,
     fur_snow = 1,
     ["ROGUE:chest_leather:1"] = 1,
     fur_ginger = 1,
     ["PALADIN:chest_plate:1"] = 1,
     fur_peach = 1
    },
    xp = 0
   },
   SHAMAN = {
    adv = {
     best = 0,
     kills = 0,
     auto = true,
     tier = 1,
     newStages = 0,
     bossKills = 0,
     stage = 1,
     cleared = {}
    },
    bag = {
     [2281] = 1
    },
    itemSources = {
     fur_cream = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PRIEST:wpn_wand:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["DRUID:wpn_staff:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["HUNTER:chest_furmantle:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     skin_orange = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARLOCK:chest_robe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["SHAMAN:wpn_totem:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["SHAMAN:chest_furmantle:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["MAGE:wpn_staff:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARRIOR:chest_plate:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["DRUID:chest_leaves:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARLOCK:wpn_scythe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PALADIN:wpn_hammer:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["MAGE:chest_robe:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PRIEST:chest_vestment:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_silver = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["ROGUE:wpn_dagger:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     tap_puff = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["WARRIOR:wpn_sword:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["HUNTER:wpn_bow:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_snow = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["ROGUE:chest_leather:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_ginger = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     ["PALADIN:chest_plate:1"] = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     },
     fur_peach = {
      last = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      },
      first = {
       [1] = "Starter cosmetic",
       [2] = 1797885504
      }
     }
    },
    xpCurve2 = true,
    abilityRanks = {},
    placeholderFixed = true,
    starterFixed2 = true,
    bagChecked = true,
    abilities = {},
    starterFixed = true,
    gear = {
     MAINHAND = 2281
    },
    level = 1,
    owned = {
     fur_cream = 1,
     ["PRIEST:wpn_wand:1"] = 1,
     ["DRUID:wpn_staff:1"] = 1,
     ["HUNTER:chest_furmantle:1"] = 1,
     skin_orange = 1,
     ["WARLOCK:chest_robe:1"] = 1,
     ["SHAMAN:wpn_totem:1"] = 1,
     ["SHAMAN:chest_furmantle:1"] = 1,
     ["MAGE:wpn_staff:1"] = 1,
     ["WARRIOR:chest_plate:1"] = 1,
     ["DRUID:chest_leaves:1"] = 1,
     ["WARLOCK:wpn_scythe:1"] = 1,
     ["PALADIN:wpn_hammer:1"] = 1,
     ["MAGE:chest_robe:1"] = 1,
     ["PRIEST:chest_vestment:1"] = 1,
     fur_silver = 1,
     ["ROGUE:wpn_dagger:1"] = 1,
     tap_puff = 1,
     ["WARRIOR:wpn_sword:1"] = 1,
     ["HUNTER:wpn_bow:1"] = 1,
     fur_snow = 1,
     ["ROGUE:chest_leather:1"] = 1,
     fur_ginger = 1,
     ["PALADIN:chest_plate:1"] = 1,
     fur_peach = 1
    },
    xp = 0
   }
  },
  started = true,
  looks = {
   HUNTER = {
    fur = "fur_ginger",
    tap = "tap_puff",
    tapSet = true,
    skin = "fur_peach"
   },
   WARRIOR = {
    fur = "fur_ginger",
    tapSet = true,
    tap = "tap_puff"
   },
   ROGUE = {
    fur = "fur_ginger",
    tap = "tap_puff",
    tapSet = true,
    skin = "fur_midnight"
   },
   MAGE = {
    fur = "fur_ginger",
    tap = "tap_puff",
    tapSet = true,
    skin = "fur_silver"
   },
   PRIEST = {
    fur = "fur_ginger",
    tap = "tap_puff",
    tapSet = true,
    skin = "fur_snow"
   },
   WARLOCK = {
    fur = "fur_ginger",
    tap = "tap_puff",
    tapSet = true,
    skin = "fur_shadow"
   },
   DRUID = {
    fur = "fur_ginger",
    tap = "tap_puff",
    tapSet = true,
    skin = "fur_chocolate"
   },
   PALADIN = {
    fur = "fur_ginger",
    tap = "tap_puff",
    tapSet = true,
    skin = "fur_cream"
   },
   SHAMAN = {
    fur = "fur_ginger",
    tap = "tap_puff",
    tapSet = true,
    skin = "fur_bluesmoke"
   }
  },
  expeditions = {
   active = {}
  }
 },
 faire = {
  pouchMigrated = true,
  stats = {
   raises = 0,
   draws = 0,
   wilds = 0,
   spent = 0,
   earned = 1216,
   jarCoins = 20,
   legendaries = 0,
   featured = 0
  },
  readingDay = "",
  collectorPaid = 0,
  raiseDay = {},
  coffers = 0,
  tickets = 1216,
  back = "darkmoon",
  prizes = {},
  levels = {},
  decks = {},
  spares = {},
  traded = 0,
  bundled = 0,
  bottles = {
   day = "",
   n = 0
  },
  backs = {
   darkmoon = true
  },
  bounty = {
   rerolls = 0,
   purseFor = "",
   purses = 0,
   paidN = 0,
   paidOut = 0,
   paidDay = "",
   purseDay = "",
   freeDay = ""
  },
  gilded = {},
  seedBox = 1150954987,
  jar = {
   day = "20240222",
   n = 30
  },
  tokens = 0,
  oldPouches = 0,
  deckBoxes = 0,
  album = {},
  pity = {
   e = 0,
   l = 0,
   r = 0
  },
  history = {},
  seed = 1185733443,
  tradeLeft = 900,
  punch = {
   week = "",
   n = 0
  },
  earnedBy = {
   milestone = 90,
   welcome = 100,
   buddy = 1026
  },
  seedRead = 1043424599
 }
} end)()

-- TapCatForever: the Darkmoon Faire's ties to the 1.7.17 features (1.8.0).
--   Weekly Commissions   Prize Tickets on top of the reward: 20 for a Journeyman, 40 for a Master and 60 for
--                        a Grand Commission (FaireData.lua F.COMMISSION_TICKETS), paid in full. The board is
--                        the account's, one commission of each tier a week, so alts can't farm it.
--                        Commissions.lua asks TCF.FaireCommissionTickets in TCF:CommissionReward and pays
--                        through TCF:FaireCommissionPay in TCF:CommissionClaim.
--   Guild Quartermasters a Darkmoon Deck Box (one card, always Epic or better) once a week for the whole
--                        account, for Guild Marks only (GuildMarks.lua TCF.RegisterQuartermasterGood).
-- The other features tie in where they are: Trade Quests' Master Artisan shares the weekly quest list
-- (Quests.lua: x2 TapCoins and 50 tickets), the Hall of Renown's Tradesman milestone is a class achievement
-- whose old pouch is 10 tickets (ClassAchievements.lua), Companion Treats presents and the Lucky Charm Sack
-- (Provisions.lua) pay into the Ticket Jar (FairePouches.lua), and the Trade Gold prize is paid through
-- TCF:EarnGold, so Renown, Prosperity and the Monument count once.
local ADDON, TCF = ...

local floor, min, max = math.floor, math.min, math.max
local F = TCF.FAIRE

---------------------------------------------------------------- Weekly Commissions
-- the Prize Tickets a commission pays on top of its reward (by its tier)
function TCF.FaireCommissionTickets(cm)
  local tier = type(cm) == "table" and tonumber(cm.tier) or 1
  if not tier or tier ~= tier then tier = 1 end
  tier = min(#F.COMMISSION_TICKETS, max(1, floor(tier)))
  return F.COMMISSION_TICKETS[tier] or 0
end

-- pays them when the commission is claimed, with one chat line
function TCF:FaireCommissionPay(n, name)
  local got = self:AddTickets(n, "commission")
  if got > 0 then
    self:Print(string.format("%s also pays %s for Sayge's Darkmoon Deck.", name or "The commission", TCF.FaireTicketsWord(got)), true)
  end
  return got
end

-- "|T ticket |t 40" for a reward line (like the Seals next to it)
function TCF.FaireTicketStr(n, size)
  size = size or 12
  return string.format("|T%s:%d:%d|t |c%s%d|r", TCF.Icon(F.TICKET_ICON), size, size, TCF.FAIRE_TICKET_HEX or "ffffffff", n)
end

---------------------------------------------------------------- the Guild Marks Quartermasters
if TCF.RegisterQuartermasterGood then
  TCF.RegisterQuartermasterGood({
    key = "gm_deckbox", name = "Darkmoon Deck Box", icon = F.DECK_BOX_ICON, kind = "chest", limit = "weekly",
    rank = F.QM_DECKBOX_RANK, marks = F.QM_DECKBOX_MARKS,
    desc = "One sealed box from Sayge's Darkmoon Deck: a single card that is always Epic or better, and it counts toward Sayge's Promise. Open it at Sayge's Table in the Darkmoon Faire. One a week for your whole account, whichever cat buys it. The week starts on Tuesday.",
    onBuy = function(self)
      self:FaireAddDeckBox(1)
      self:Print("A Darkmoon Deck Box is waiting at Sayge's Table (Quests, Darkmoon Faire). It holds one card, always Epic or better.", true)
    end,
  })
end

---------------------------------------------------------------- test mode
if TCF.RegisterTestBoost then
  -- the Quartermasters' weekly Deck Box on sale again, without waiting for Tuesday
  TCF.RegisterTestBoost("Faire", "fairedeckqm", "Quartermaster Deck Box on sale again", function(self)
    local a = self.db.guildQM
    if type(a) ~= "table" or type(a.weekly) ~= "table" then return false end
    a.weekly.gm_deckbox = nil
  end)
end

--!strict
-- Gold bought in the Dragon Shop (AUD-sklep 2026-12-15, Roblox PolicyService IsPaidItemTradingAllowed). A gold pack
-- adds its gold to `character.paidGold` as well; while the player's policy does not allow trading paid items, that
-- much of the purse may not leave the character to another player (trade, mail to someone else, buying on the
-- auction house). NPC spending takes it like any gold: whenever the purse drops below the counter, the counter drops
-- with it (PlayerStateService), so the lock never outlives the bought gold. Pure.

local PaidGold = {}

-- A whole, non-negative number (anything else 0).
local function whole(value: any): number
	return if type(value) == "number" and value == value and value > 0 then math.floor(value) else 0
end

-- The bought gold still in the purse: the counter, never more than the purse.
function PaidGold.locked(gold: number?, paidGold: number?): number
	return math.min(whole(paidGold), whole(gold))
end

-- Gold the character may give to another player: all of it when paid trading is allowed, else the purse minus the
-- bought gold.
function PaidGold.transferable(gold: number?, paidGold: number?, tradingAllowed: boolean): number
	local purse = whole(gold)
	if tradingAllowed then
		return purse
	end
	return purse - PaidGold.locked(purse, paidGold)
end

-- Whether `amount` may go to another player. Returns (ok, errorKey?) with `key` the caller's refusal.
function PaidGold.canGive(
	amount: number,
	gold: number?,
	paidGold: number?,
	tradingAllowed: boolean,
	key: string
): (boolean, string?)
	if amount <= 0 then
		return true, nil
	end
	if amount > PaidGold.transferable(gold, paidGold, tradingAllowed) then
		return false, key
	end
	return true, nil
end

-- The counter after the purse changed to `gold` (it never exceeds the purse; nil when nothing is locked any more).
function PaidGold.afterPurse(gold: number?, paidGold: number?): number?
	local locked = PaidGold.locked(gold, paidGold)
	return if locked > 0 then locked else nil
end

-- The counter after a gold pack of `amount`.
function PaidGold.add(paidGold: number?, amount: number): number
	return whole(paidGold) + whole(amount)
end

return PaidGold

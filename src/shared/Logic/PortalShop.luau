--!strict
-- S160k (owner 2026-10-21): the Portal Master's purchase rule (Data/PortalShop), pure. The server (PortalShopService),
-- the window and tests/portalshop.spec use the same functions. Owner 2026-12-08 (POPRAWKI1 #6): three ways to buy,
-- no free copy any more:
--   gold   `n` ordinary stones (1..MAX_PIECES) for n x gold, paid from the character's gold
--   piece  `n` ordinary stones (1..MAX_PIECES) for n x piece Dragon Shards
--   perm   one everlasting stone for `perm` shards, as many times as wanted, each its own item of this character

local Data = require("../Data/PortalShop")

local PortalShop = {}

export type Mode = "gold" | "piece" | "perm"
-- What the rule reads: the account's shards and the character's gold (the server passes them from the saves, the
-- window from its replicated branches).
export type Wallet = { dragonShards: number?, gold: number? }

-- Whether a purchase takes an amount the player types.
function PortalShop.counted(mode: string): boolean
	return mode == "gold" or mode == "piece"
end

-- The currency a mode is paid in: "gold" | "shards" (nil for a bad mode).
function PortalShop.currency(mode: string): string?
	if mode == "gold" then
		return "gold"
	elseif mode == "piece" or mode == "perm" then
		return "shards"
	end
	return nil
end

-- The amount a typed text asks for: a whole number clamped to 1..MAX_PIECES (1 for junk or nothing).
function PortalShop.amount(text: string?): number
	local n = tonumber(text and string.match(text, "%d+") or nil) or 1
	return math.clamp(math.floor(n), 1, Data.MAX_PIECES)
end

-- What a purchase costs in its currency (nil for a bad mode).
function PortalShop.price(entry: Data.Entry, mode: string, n: number): number?
	if mode == "gold" then
		return entry.gold * n
	elseif mode == "piece" then
		return entry.piece * n
	elseif mode == "perm" then
		return entry.perm
	end
	return nil
end

-- The one purchase rule: "error.badRequest" (no entry, a bad mode or amount) | "shop.error.gold" |
-- "premium.error.shards".
function PortalShop.canBuy(entry: Data.Entry?, mode: string, n: number, wallet: Wallet): (boolean, string?)
	if entry == nil then
		return false, "error.badRequest"
	end
	if PortalShop.counted(mode) then
		if type(n) ~= "number" or n ~= math.floor(n) or n < 1 or n > Data.MAX_PIECES then
			return false, "error.badRequest"
		end
	elseif mode ~= "perm" then
		return false, "error.badRequest"
	end
	local price = PortalShop.price(entry, mode, n) :: number
	if mode == "gold" then
		if (wallet.gold or 0) < price then
			return false, "shop.error.gold"
		end
	elseif (wallet.dragonShards or 0) < price then
		return false, "premium.error.shards"
	end
	return true, nil
end

return PortalShop

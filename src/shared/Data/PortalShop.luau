--!strict
-- S160k (owner 2026-10-21, docs/DESIGN.md §13a): the Portal Master's shop in the capital. Every teleport stone of the
-- game. Owner 2026-12-08 (POPRAWKI1 #6, "three options, no free copy"): by the piece for gold (`gold`) or for Dragon
-- Shards (`piece`), the player typing how many (1..MAX_PIECES), and the everlasting stone (`permId`, never used up,
-- Data/Items/Consumables) for `perm` shards, bought one by one for each character (the old once-per-account purchase
-- with a free copy for every character is gone; account.portalStones stays only in old saves). Everything bought here
-- binds on pickup (Data/Binding "premium"): it goes through the account deposit to another character, never through a
-- trade, the mail, the auction house or the guild vault. Rules: Logic/PortalShop.

export type Entry = {
	itemId: string, -- the consumable stone sold by the piece
	permId: string, -- its everlasting copy
	gold: number, -- gold for one stone
	piece: number, -- Dragon Shards for one stone
	-- Dragon Shards for one everlasting stone. Owner 2026-12-08 ("set a fitting price"): about 40-50 single stones,
	-- since one everlasting stone now serves every character of the account through the deposit (one at a time)
	perm: number,
}

-- Owner 2026-12-11 ("teleport stones too cheap"): gold x4-5 (return 20 -> 100, map 200 -> 800); the items' buyPrice
-- (Data/Items/Consumables) follows. Owner 2026-12-15 (audit R01 teleporty P2): two stones and their everlasting copies
-- (the dungeon stones are places of the Stone of Travel now); no new stone dearer than the cheapest old one it replaces:
-- the Everlasting Stone of Travel 400 shards (the old everlasting stone of one dungeon; the Map Stone's was 500, the
-- any-dungeon one 700), the Stone of Travel 800 gold / 10 shards as the Map Stone (the audit's price).
local LIST: { Entry } = {
	{ itemId = "stone_return", permId = "stone_return_perm", gold = 100, piece = 5, perm = 250 },
	{ itemId = "stone_map", permId = "stone_map_perm", gold = 800, piece = 10, perm = 400 },
}

local byItem: { [string]: Entry } = {}
for _, entry in LIST do
	byItem[entry.itemId] = entry
end

return table.freeze({
	list = LIST,
	byItem = byItem,
	get = function(itemId: string): Entry?
		return byItem[itemId]
	end,
	NPC = "portalmaster", -- the Portal Master (Data/Npcs, service "portalshop")
	MAX_PIECES = 50, -- stones in one purchase by the piece (the amount the player types is clamped to it)
	COOLDOWN = 30 * 60, -- owner 2026-11-01: seconds an everlasting stone rests after a use, each its own
})

--!strict
-- S160k (owner 2026-10-21): the Portal Master (Data/PortalShop, Logic/PortalShop). Every teleport stone of the game is
-- sold by the piece and forever; the everlasting copy keeps its stone's target and is never used up. Owner 2026-12-08
-- (POPRAWKI1 #6): by the piece for gold or shards (a typed amount), forever for shards as often as wanted; no free
-- copy ("claim" is gone); everything he sells binds on pickup (deposit yes, trade no).

local Data = require("../src/shared/Data/PortalShop")
local Items = require("../src/shared/Data/Items")
local ItemRoll = require("../src/shared/Logic/ItemRoll")
local ItemValue = require("../src/shared/Logic/ItemValue")
local Npcs = require("../src/shared/Data/Npcs")
local PortalShop = require("../src/shared/Logic/PortalShop")
local T = require("./Test")

local function account(shards: number, gold: number?): PortalShop.Wallet
	return { dragonShards = shards, gold = gold or 0 }
end

T.describe("Portal Master (S160k)", function()
	T.it("sells every teleport stone of the game, each with an everlasting copy of the same target", function()
		local sold: { [string]: boolean } = {}
		for _, entry in Data.list do
			sold[entry.itemId] = true
			local stone = Items.get(entry.itemId) :: any
			local perm = Items.get(entry.permId) :: any
			T.expect({ entry.itemId, stone.use.kind, perm.use.kind }).toEqual({ entry.itemId, "teleport", "teleport" })
			T.expect({ entry.itemId, perm.use.target }).toEqual({ entry.itemId, stone.use.target })
			T.expect({ entry.permId, perm.use.keep, stone.use.keep }).toEqual({ entry.permId, true, nil })
			T.expect({ entry.permId, perm.bind, perm.noSell }).toEqual({ entry.permId, "pickup", true })
			T.expect(ItemRoll.makeStack(entry.permId, 1, "p").bound).toBe(true)
			T.expect(ItemValue.canSell(ItemRoll.makeStack(entry.permId, 1, "p"), perm)).toBe(false)
			T.expect(entry.piece > 0 and entry.gold > 0 and entry.perm > entry.piece).toBe(true)
			-- owner 2026-12-08 ("a fitting price"): an everlasting stone costs 25-60 single stones of shards
			T.expect({ entry.itemId, entry.perm >= 25 * entry.piece and entry.perm <= 60 * entry.piece }).toEqual({
				entry.itemId,
				true,
			})
		end
		for id, def in Items.byId do
			local use = (def :: any).use
			if use and use.kind == "teleport" and not use.keep then
				T.expect({ id, sold[id] }).toEqual({ id, true })
			end
		end
	end)

	T.it("stands in the capital and offers the shop", function()
		local npc = Npcs.get(Data.NPC) :: any
		T.expect(npc ~= nil).toBe(true)
		T.expect(npc.map).toBe("city")
		T.expect(table.find(npc.services, "portalshop") ~= nil).toBe(true)
	end)

	T.it("checks amounts, ownership and shards", function()
		local entry = Data.list[1]
		T.expect({ PortalShop.canBuy(nil, "piece", 1, account(1000)) }).toEqual({ false, "error.badRequest" })
		T.expect({ PortalShop.canBuy(entry, "piece", 0, account(1000)) }).toEqual({ false, "error.badRequest" })
		T.expect({ PortalShop.canBuy(entry, "piece", 1.5, account(1000)) }).toEqual({ false, "error.badRequest" })
		T.expect({ PortalShop.canBuy(entry, "piece", Data.MAX_PIECES + 1, account(100000)) }).toEqual({
			false,
			"error.badRequest",
		})
		T.expect({ PortalShop.canBuy(entry, "gift", 1, account(1000)) }).toEqual({ false, "error.badRequest" })
		T.expect({ PortalShop.canBuy(entry, "piece", 10, account(entry.piece * 10)) }).toEqual({ true, nil })
		T.expect({ PortalShop.canBuy(entry, "piece", 10, account(entry.piece * 10 - 1)) }).toEqual({
			false,
			"premium.error.shards",
		})
		T.expect({ PortalShop.canBuy(entry, "perm", 1, account(entry.perm)) }).toEqual({ true, nil })
		T.expect({ PortalShop.canBuy(entry, "perm", 1, account(entry.perm - 1)) }).toEqual({
			false,
			"premium.error.shards",
		})
		-- gold by the piece, from the character's gold
		T.expect({ PortalShop.canBuy(entry, "gold", 3, account(0, entry.gold * 3)) }).toEqual({ true, nil })
		T.expect({ PortalShop.canBuy(entry, "gold", 3, account(100000, entry.gold * 3 - 1)) }).toEqual({
			false,
			"shop.error.gold",
		})
		T.expect({ PortalShop.canBuy(entry, "gold", 0, account(0, 100000)) }).toEqual({ false, "error.badRequest" })
		T.expect({ PortalShop.canBuy(entry, "gold", Data.MAX_PIECES + 1, account(0, 10 ^ 9)) }).toEqual({
			false,
			"error.badRequest",
		})
		-- forever as often as wanted, no free copy
		T.expect({ PortalShop.canBuy(entry, "claim", 1, account(100000)) }).toEqual({ false, "error.badRequest" })
		T.expect(PortalShop.price(entry, "piece", 3)).toBe(entry.piece * 3)
		T.expect(PortalShop.price(entry, "gold", 3)).toBe(entry.gold * 3)
		T.expect(PortalShop.price(entry, "perm", 7)).toBe(entry.perm)
		T.expect(PortalShop.price(entry, "claim", 1)).toBe(nil)
		T.expect({ PortalShop.currency("gold"), PortalShop.currency("piece"), PortalShop.currency("perm") }).toEqual({
			"gold",
			"shards",
			"shards",
		})
	end)

	T.it("reads the amount the player types, clamped to 1..MAX_PIECES", function()
		T.expect(PortalShop.amount("7")).toBe(7)
		T.expect(PortalShop.amount(" 12 ")).toBe(12)
		T.expect(PortalShop.amount("")).toBe(1)
		T.expect(PortalShop.amount(nil)).toBe(1)
		T.expect(PortalShop.amount("abc")).toBe(1)
		T.expect(PortalShop.amount("0")).toBe(1)
		T.expect(PortalShop.amount("999")).toBe(Data.MAX_PIECES)
		T.expect(PortalShop.counted("gold") and PortalShop.counted("piece")).toBe(true)
		T.expect(PortalShop.counted("perm")).toBe(false)
	end)
end)

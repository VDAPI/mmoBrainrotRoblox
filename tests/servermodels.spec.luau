--!strict
-- 2026-12-25 (lagi): the kit models kept from the players (Logic/ServerModels, server World/ServerOnly).

local ServerModels = require("../src/shared/Logic/ServerModels")
local Test = require("./Test")
local TownModels = require("../src/shared/Data/Town")
local WorldModels = require("../src/shared/Data/WorldModels")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("Models only the server copies", function()
	it("holds the world's places and the city's buildings, nothing a client copies itself", function()
		local names, clients = ServerModels.names(), ServerModels.clients()
		local has: { [string]: boolean } = {}
		for _, name in names do
			has[name] = true
			expect(`{name} {clients[name] == true}`).toBe(`{name} false`)
		end
		for id in WorldModels.geo :: any do
			expect(`{id} {has[id] or clients[id]}`).toBe(`{id} true`)
		end
		for _, model in TownModels.models do
			expect(`{model.id} {has[model.geo.model] or clients[model.geo.model]}`).toBe(`{model.id} true`)
		end
		expect(#names > 60).toBe(true)
	end)

	it("leaves the clients their statues, horizon and cave packs", function()
		local clients = ServerModels.clients()
		for _, name in { "city_arenawarrior_01", "city_arenawarrior_lt_01", "city_massif_01", "cave_pack_mine_01" } do
			expect(`{name} {clients[name]}`).toBe(`{name} true`)
		end
	end)
end)

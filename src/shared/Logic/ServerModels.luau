--!strict
-- 2026-12-25 (lagi): which kit models (ReplicatedStorage.Assets.Kit) only the server copies into the world: the whole
-- buildings and bridges of the city and the open world's places. A client only asks whether one is there
-- (Util/TownModels.present); its finished copy streams in. World/ServerOnly keeps their originals from the players.
-- Everything a client copies by itself stays: the slots' models (Data/Kit), the horizon, the statues, the cave packs.

local CaveModels = require("../Data/CaveModels")
local Horizons = require("../Data/Horizons")
local Kit = require("../Data/Kit")
local Town = require("../Data/Town")
local WorldModels = require("../Data/WorldModels")

local ServerModels = {}

-- The models clients copy, by name.
function ServerModels.clients(): { [string]: boolean }
	local out: { [string]: boolean } = {}
	for _, entry in Kit.slots do
		for biome, list in entry :: any do
			if biome == "fit" or biome == "size" then
				continue
			end
			for _, variant in list do
				local v: any = variant
				while v do
					out[v.model] = true
					v = v.fallback
				end
			end
		end
	end
	for _, horizon in Horizons.byMap :: any do
		for _, mark in horizon.landmarks do
			out[mark.model] = true
		end
	end
	for _, model in Town.models do
		for _, kind in (model.geo.statueModels or {}) :: any do
			out[kind.model] = true
			if kind.small then
				out[kind.small.model] = true
			end
		end
	end
	for _, map in CaveModels.maps :: any do
		for _, pack in map.packs do
			out[pack] = true
		end
	end
	return out
end

-- The models only the server copies, sorted.
function ServerModels.names(): { string }
	local clients = ServerModels.clients()
	local set: { [string]: boolean } = {}
	local function add(name: string?)
		if name and not clients[name] then
			set[name] = true
		end
	end
	for _, model in Town.models do
		add(model.geo.model)
		add(model.geo.lighter)
	end
	for _, bridge in Town.bridgeModels do
		add(bridge.model)
	end
	for _, geo in WorldModels.geo :: any do
		add(geo.model)
	end
	local out: { string } = {}
	for name in set do
		table.insert(out, name)
	end
	table.sort(out)
	return out
end

return ServerModels

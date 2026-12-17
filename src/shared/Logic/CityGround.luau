--!strict
-- The city's ground as the open world writes it (city-relative studs in, y out), for the neighbours that blend into the
-- city's edge: the lands (Logic/LandTerrain) and the Meadows' west seam (Logic/MeadowsTerrain, owner 2026-12-17
-- "Szepczące Łąki all round the city"). The walked ways' cuttings (Logic/TownWays) are in TownTerrain.heightAt only in
-- a place with the open world on; elsewhere (Lune: tests, tools) they are applied here, so both read the same numbers.
-- Pure; built once.

local TownTerrain = require("./TownTerrain")
local TownWays = require("./TownWays")
local WorldLayout = require("../Data/WorldLayout")

local CityGround = {}

local fn: ((x: number, z: number) -> number)? = nil

-- The open world's city ground (its passes, its open edges, the ways' cuttings) whatever the place's switch.
function CityGround.open(): (x: number, z: number) -> number
	local built = fn
	if built then
		return built
	end
	local cuts: { TownWays.Cut } = if WorldLayout.proto then {} else TownWays.cuts(true)
	local ground: (x: number, z: number) -> number = if WorldLayout.proto
		then function(x: number, z: number): number
			return TownTerrain.heightAt(x, z)
		end
		else TownTerrain.openHeight
	local f = function(x: number, z: number): number
		local h = ground(x, z)
		for _, cut in cuts do
			h = TownWays.apply(cut, x, z, h, math.huge, 0)
		end
		return h
	end
	fn = f
	return f
end

return CityGround

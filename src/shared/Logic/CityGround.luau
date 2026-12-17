--!strict
-- The city's ground as the open world writes it (city-relative studs in, y out), for the neighbours that blend into the
-- city's edge: the lands (Logic/LandTerrain) and the Meadows' west seam (Logic/MeadowsTerrain, owner 2026-12-17
-- "Szepczące Łąki all round the city"). The walked ways' cuttings (Logic/TownWays) are baked into TownTerrain.heightAt
-- (the one world is the only layout since 2026-12-17), so this is that ground. Pure.

local TownTerrain = require("./TownTerrain")

local CityGround = {}

local function ground(x: number, z: number): number
	return TownTerrain.heightAt(x, z)
end

-- The open world's city ground (its passes, its open edges, the ways' cuttings).
function CityGround.open(): (x: number, z: number) -> number
	return ground
end

return CityGround

--!strict
-- The fall rescue (Logic/FallRescue): nobody who walks the open world counts as fallen, wherever the map changes.

local Test = require("./Test")

local FallRescue = require("../src/shared/Logic/FallRescue")
local Lands = require("../src/shared/Data/Lands")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local Maps = require("../src/shared/Data/Maps")
local WorldRegions = require("../src/shared/Logic/WorldRegions")

local describe, it, expect = Test.describe, Test.it, Test.expect

local function groundOn(mapId: string, x: number, z: number): number
	local at = Maps.origin(mapId) :: any
	return MapTerrain.height(mapId, x - at.x, z - at.z) or 0
end

describe("FallRescue", function()
	it("reads the coast's road at its first steps, where the character is still on the Meadows", function()
		local x, z = 180, 2220
		expect(WorldRegions.mapAt(x, z, "meadows")).toBe("meadows")
		local road = groundOn("coast", x, z)
		-- the old measure: the Meadows' closing mountains, over DEPTH studs higher
		expect(FallRescue.fell(road + 3, groundOn("meadows", x, z))).toBe(true)
		expect(FallRescue.fell(road + 3, FallRescue.ground("meadows", x, z))).toBe(false)
		expect(FallRescue.stands(road + 3, FallRescue.ground("meadows", x, z))).toBe(true)
	end)

	it("never takes a walker on any square or land for a fallen one, whatever map they are still on", function()
		local wrong, checked = {}, 0
		for _, sq in WorldRegions.squares() do
			for x = sq.cx - sq.hx + 8, sq.cx + sq.hx - 8, 48 do
				for _, z in { sq.cz - sq.hz + 8, sq.cz + sq.hz - 8 } do
					local land = Lands.at(x, z)
					local own = if land then land.map else sq.id
					local y = groundOn(own, x, z) + 3
					for _, other in WorldRegions.squares() do
						if WorldRegions.mapAt(x, z, other.id) == other.id then
							checked += 1
							if FallRescue.fell(y, FallRescue.ground(other.id, x, z)) then
								table.insert(wrong, `{other.id} at {x},{z}`)
							end
						end
					end
				end
			end
		end
		expect(checked > 300).toBe(true)
		expect(table.concat(wrong, "; ")).toBe("")
	end)

	it("still catches a fall, underground maps too", function()
		local ground = FallRescue.ground("meadows", 1608, 0)
		expect(FallRescue.fell(ground - 46, ground)).toBe(true)
		expect(FallRescue.fell(ground - 30, ground)).toBe(false)
		local cave = Maps.get("meadows_cave") :: any
		local floor = FallRescue.ground("meadows_cave", cave.offset.x + cave.spawn.x, cave.offset.z + cave.spawn.z)
		expect(FallRescue.stands(floor + 3, floor)).toBe(true)
	end)

	it("leaves the dead and the ones on their way to another map alone", function()
		-- a body in Grimrok's chamber while the city is already written as its map
		expect(FallRescue.fell(0.5, FallRescue.ground("city", 4313.9, 3999.3))).toBe(true)
		local walking = { anchored = false, placing = false, moving = false, dead = false }
		expect(FallRescue.watches(walking)).toBe(true)
		for key in walking do
			local body = table.clone(walking);
			(body :: any)[key] = true
			expect(FallRescue.watches(body)).toBe(false)
		end
	end)

	it("brings the character back to where it stood, not to the map's spawn", function()
		expect(FallRescue.back(20, 0)).toBe("stood")
		expect(FallRescue.back(20, 1)).toBe("stood")
		expect(FallRescue.back(20, 2)).toBe("spawn")
		expect(FallRescue.back(nil, 0)).toBe("ground")
		expect(FallRescue.back(900, 0)).toBe("ground")
	end)
end)

--!strict
-- The ground a placed world model stands on as the server draws it (World/WorldModelWriter, tools/world_audit): the
-- map's own relief with the model's pads, the relief of its own grass and its holes, for the specs.

local MapTerrain = require("../src/shared/Logic/MapTerrain")
local TerrainLayers = require("../src/shared/Logic/TerrainLayers")
local WorldModels = require("../src/shared/Logic/WorldModels")

local DrawnGround = {}

local LIFT = TerrainLayers.LIFT

-- The base the model stands on and its drawn ground over the base at a Blender point, on its map (`ox`, `oz` the map's
-- place in the world); `place`: where it stands (default its own).
function DrawnGround.of(entry: any, ox: number, oz: number, place: any?): (number, (bx: number, by: number) -> number)
	local p, at = entry.placement, place or entry.place
	local function old(bx: number, by: number): number
		local x, z = WorldModels.point(at, bx, by)
		return (assert(MapTerrain.height(p.map, x - ox, z - oz), `{p.id} off its map`))
	end
	local base = p.ground.y
	if not base then
		local low = math.huge
		for _, s in p.ground.samples or { { 0, 0 } } do
			low = math.min(low, old(s[1], s[2]))
		end
		base = low - (p.ground.sink or 0)
	end
	local relief = entry.geo.relief
	return base :: number,
		function(bx: number, by: number): number
			local h = old(bx, by)
			local function pads(over: boolean)
				for _, pad in WorldModels.padsOf(p, over) do
					local r = math.sqrt((bx - pad.x) ^ 2 + (by - pad.y) ^ 2)
					if r <= pad.rOut then
						h = WorldModels.padFill(pad, r, base :: number, h - LIFT) + LIFT
					end
				end
			end
			pads(false)
			local own = if relief then WorldModels.reliefHeight(relief, bx, by) else nil
			h = if own then (base :: number) + own else h
			pads(true)
			for _, hole in p.holes or {} do
				local fill = WorldModels.holeFill(hole, bx, by, base :: number)
				h = if fill then math.min(h, fill + LIFT) else h
			end
			return h - (base :: number)
		end
end

return DrawnGround

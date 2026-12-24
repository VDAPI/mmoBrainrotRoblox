--!strict
-- Audit "Jaskinie" P1 and P4 (owner 2026-12-15): the rooms of a cave as the player sees them. Every room of the plan
-- (Logic/CavePlan, as drawn) with its role (Data/CaveShapes rooms[i].role), its name (locale key) and whether one of
-- the cave's two Elite IIs stands in it (Logic/AreaSpawns.elite2Rooms: a fixed place from the data, never whether it
-- lives). Read by the world map and the minimap (names, ★★), the room banner under the minimap (AreaController) and
-- the cave card. `shortcut` is the way back from the deepest room to the entrance (World/Layouts/CaveTemplate and the
-- boss caves build it, TravelService checks the distance). Pure (Lune).

local AreaSpawns = require("./AreaSpawns")
local AreaTypes = require("../Data/Areas/Types")
local CaveModels = require("./CaveModels")
local CavePlan = require("./CavePlan")
local CaveShapes = require("../Data/CaveShapes")
local MapTerrain = require("./MapTerrain")

local CaveRooms = {}

export type Room = {
	index: number, -- in CavePlan.rooms (1 = the entrance)
	x: number,
	z: number,
	r: number,
	role: string,
	nameKey: string,
	elite2: boolean, -- an Elite II's fixed room (★★)
}

-- Names shared by every cave (the entrance and the boss antechamber); the others are the cave's own
-- (`caveroom.<cave>.<role>`, Data/Localization).
local SHARED = { entrance = true, antechamber = true }

function CaveRooms.nameKey(caveId: string, role: string): string
	return if SHARED[role] then `caveroom.{role}` else `caveroom.{caveId}.{role}`
end

local cache: { [string]: { Room } } = {}

-- Every room of a cave in plan order (cached; never modify the result). Empty for a map that is not a cave.
function CaveRooms.list(cave: AreaTypes.Cave): { Room }
	local cached = cache[cave.id]
	if cached then
		return cached
	end
	local shape = CaveShapes.byMap[cave.id]
	local a, b = AreaSpawns.elite2Rooms(cave)
	local out: { Room } = {}
	for i, room in CavePlan.rooms(cave) do
		local role = if shape and shape.rooms and shape.rooms[i] then shape.rooms[i].role else "entrance"
		table.insert(out, {
			index = i,
			x = room.x,
			z = room.z,
			r = room.r,
			role = role,
			nameKey = CaveRooms.nameKey(cave.id, role),
			elite2 = room == a or room == b,
		})
	end
	cache[cave.id] = out
	return out
end

-- The room a point stands in (inside `margin` studs past its radius; the nearest centre wins), or nil (a corridor).
function CaveRooms.at(cave: AreaTypes.Cave, x: number, z: number, margin: number?): Room?
	local best: Room? = nil
	local bestD = math.huge
	for _, room in CaveRooms.list(cave) do
		local d = math.sqrt((room.x - x) ^ 2 + (room.z - z) ^ 2)
		if d <= room.r + (margin or 0) and d < bestD then
			best, bestD = room, d
		end
	end
	return best
end

-- Does the player still stand in `room` (inside `margin` studs past its radius)? Its own circle only: a teleport or the
-- way back's rope goes from one room straight into another.
function CaveRooms.within(room: Room, x: number, z: number, margin: number): boolean
	return math.sqrt((room.x - x) ^ 2 + (room.z - z) ^ 2) <= room.r + margin
end

-- P4: the way back. A rope in the deepest fighting room (the one of Elite II A), by its wall beside the axis from
-- the entrance (SHORTCUT_OUT of its radius), where the floor is open; it takes the player to the cave's respawn point
-- by the entrance (one way). nil when no open floor was found.
CaveRooms.SHORTCUT_OUT = 0.78
CaveRooms.SHORTCUT_RANGE = 12 -- studs from the rope the server accepts

local shortcuts: { [string]: { x: number, z: number } } = {}
local noShortcut: { [string]: boolean } = {}

local ASIDE = { 2, 3, 4, 1, 5, 6, 0 } -- steps of 30 degrees off the axis, the best first
local ROPE_KEEP = 3 -- studs between the rope and the collision of the cave's Blender models

local function clearOfModels(mapId: string, x: number, z: number): boolean
	for _, box in CaveModels.solids(mapId) do
		if CaveModels.distance(box, x, z) < ROPE_KEEP then
			return false
		end
	end
	return true
end

function CaveRooms.shortcut(cave: AreaTypes.Cave): { x: number, z: number }?
	if noShortcut[cave.id] then
		return nil
	end
	local cached = shortcuts[cave.id]
	if cached then
		return cached
	end
	local deepest = AreaSpawns.elite2Rooms(cave)
	local entrance = CavePlan.rooms(cave)[1]
	local away = math.atan2(deepest.z - entrance.z, deepest.x - entrance.x)
	local found: { x: number, z: number }? = nil
	-- 2026-12-24: to the side of the axis from the entrance, where the room's main piece stands (the rope crossed the
	-- wolf, the king's head and the boss gate); on the axis only when nothing else is open
	for _, step in ASIDE do
		for _, sign in { 1, -1 } do
			local angle = away + sign * math.rad(30 * step)
			local x = deepest.x + math.cos(angle) * deepest.r * CaveRooms.SHORTCUT_OUT
			local z = deepest.z + math.sin(angle) * deepest.r * CaveRooms.SHORTCUT_OUT
			x, z = math.floor(x + 0.5), math.floor(z + 0.5)
			if
				MapTerrain.height(cave.id, x, z) ~= nil
				and MapTerrain.walkable(cave.id, x, z, 4)
				and clearOfModels(cave.id, x, z)
			then
				found = { x = x, z = z }
				break
			end
		end
		if found then
			break
		end
	end
	if found then
		shortcuts[cave.id] = found
	else
		noShortcut[cave.id] = true
	end
	return found
end

return CaveRooms

--!strict
-- 2026-12-16: the frame of a whole Blender building placed in the city (Data/Town/models.luau, Logic/TownModels).
-- Its data is in Blender units and axes (x right, y back, z up; the front faces -Y); the placement is the map point
-- of the Blender origin (`x`, `z`, map-relative studs, `y` = the height of Blender z = 0) and the building's `rot`
-- (degrees, the city convention: the front faces (-sin rot, -cos rot), Data/Town/Types).
--
-- Import 3D keeps the GLB's axes (Blender (x, y, z) = Roblox model (x, z, -y)), so in the building's frame (local
-- -Z = front) a Blender point is (-x, z, y): the model stands turned half round in that frame (Util/TownModels).
-- Pure (Data/Town requires it for the NPC spots, so it requires nothing).

local ModelFrame = {}

export type Place = { x: number, z: number, y: number, rot: number }

-- R06 (2026-12-16): the place of a plan bridge's Blender model (Data/Town/BridgeModels): its x points along the
-- bridge to the plan's local +Z end, so the frame turns a quarter more than the bridge.
function ModelFrame.bridge(bridge: { x: number, z: number, rot: number }): Place
	return { x = bridge.x, z = bridge.z, y = 0, rot = bridge.rot + 90 }
end

-- The map point (x, z) of the Blender point (bx, by).
function ModelFrame.point(place: Place, bx: number, by: number): (number, number)
	local r = math.rad(place.rot)
	local c, s = math.cos(r), math.sin(r)
	local lx, lz = -bx, by
	return place.x + lx * c + lz * s, place.z - lx * s + lz * c
end

-- The Blender point (bx, by) of the map point (x, z).
function ModelFrame.toLocal(place: Place, x: number, z: number): (number, number)
	local r = math.rad(place.rot)
	local c, s = math.cos(r), math.sin(r)
	local dx, dz = x - place.x, z - place.z
	local lx = dx * c - dz * s
	local lz = dx * s + dz * c
	return -lx, lz
end

-- The city facing (degrees) of a figure at the Blender point `from` looking at the Blender point `to`.
function ModelFrame.facing(place: Place, fx: number, fy: number, tx: number, ty: number): number
	local ax, az = ModelFrame.point(place, fx, fy)
	local bx, bz = ModelFrame.point(place, tx, ty)
	local deg = math.deg(math.atan2(-(bx - ax), -(bz - az)))
	return (math.floor(deg * 10 + 0.5) / 10) % 360
end

return ModelFrame

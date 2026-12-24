--!strict
-- 2026-12-24 (perf/budowa): nobody walks onto ground that is not there yet. The regions stand next to each other with no
-- portal between them and most are built in the background, so for the first minutes of a server a player could leave
-- the city by its north, west or south gate and fall past the terrain's edge. While the background build runs,
-- invisible walls (Workspace.World.Unbuilt.<part>, "Boundary" parts like every map edge) stand on the outlines of
-- Logic/BuiltEdge:
--   * STANDING: round the ground of the startup build (the city and the Meadows); down once the filler mountains, the
--     passes and the lands round the city stand with their own walls,
--   * one per map built late: down when that map is built (its own rim walls hold the player from then on).
-- Services/RegionWatcherService tells a player who comes to one that the land is not open yet.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local BuiltEdge = require(ReplicatedStorage.Shared.Logic.BuiltEdge)

local BuildGuard = {}

BuildGuard.STANDING = "standing"
local BOTTOM, TOP = -60, 440 -- under the lowest ground, over the highest a player stands on by an edge

local walls: { [string]: { folder: Folder, segments: { { number } } } } = {}

local function stand(parent: Instance, key: string, segments: { { number } })
	local folder = Instance.new("Folder")
	folder.Name = key
	for _, seg in segments do
		local ax, az, bx, bz = seg[1], seg[2], seg[3], seg[4]
		local p = Instance.new("Part")
		p.Name = "Boundary" -- an intended invisible wall (WorldBuilder.auditInvisible)
		p.Anchored = true
		p.Transparency = 1
		p.CanQuery = false
		p.CanTouch = false
		p.Size = Vector3.new(math.abs(bx - ax) + 4, TOP - BOTTOM, math.abs(bz - az) + 4)
		p.CFrame = CFrame.new((ax + bx) / 2, (TOP + BOTTOM) / 2, (az + bz) / 2)
		p.Parent = folder
	end
	folder.Parent = parent
	walls[key] = { folder = folder, segments = segments }
end

-- Stands every wall: `standing` = the open maps already built, `coming` = the maps left for the background build.
function BuildGuard.raise(root: Instance, standing: { string }, coming: { string }, pace: () -> ())
	BuildGuard.clear()
	local holder = Instance.new("Folder")
	holder.Name = "Unbuilt"
	holder.Parent = root
	stand(holder, BuildGuard.STANDING, BuiltEdge.standing(standing))
	pace()
	for _, id in coming do
		stand(holder, id, BuiltEdge.coming(id))
		pace()
	end
end

-- Takes the walls of one part down.
function BuildGuard.open(key: string)
	local wall = walls[key]
	if wall then
		walls[key] = nil
		wall.folder:Destroy()
	end
end

function BuildGuard.clear()
	for key in table.clone(walls) do
		BuildGuard.open(key)
	end
end

-- Whether a wall still standing is within `reach` studs of a world point.
function BuildGuard.near(x: number, z: number, reach: number): boolean
	for _, wall in walls do
		for _, s in wall.segments do
			local dx = math.max(math.min(s[1], s[3]) - x, 0, x - math.max(s[1], s[3]))
			local dz = math.max(math.min(s[2], s[4]) - z, 0, z - math.max(s[2], s[4]))
			if dx * dx + dz * dz <= reach * reach then
				return true
			end
		end
	end
	return false
end

return BuildGuard

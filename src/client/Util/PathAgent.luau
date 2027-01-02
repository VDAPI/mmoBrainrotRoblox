--!strict
-- Owner 2026-12-07 ("auto walks block on trees and objects"): the pathfinding of the client's automatic walks (the
-- guide's "Walk" in NavController, the run to a clicked enemy in TargetController), with one agent for both:
-- Config.Nav.agentRadius / agentHeight, jumps allowed, water expensive. The navmesh is built from colliding parts, the
-- same ones that stop the character: a tree's trunk (its crown never collides) and the invisible collision a kit model
-- keeps (Util/BlueprintBuild), so a path goes round them. Also a "is the way clear" test with the same view
-- (RespectCanCollide: that collision does not take queries) and the spot for a step aside when a walk is stuck.

local PathfindingService = game:GetService("PathfindingService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local NavPath = require(ReplicatedStorage.Shared.Logic.NavPath)
local NavSeams = require(ReplicatedStorage.Shared.Logic.NavSeams)

local PathAgent = {}

local NAV = Config.Nav
local OWN_JUMP = 0.25 -- seconds after a walk's jump in which a JumpRequest is its own
-- Folders that never block a walk: other living models (they move away) and the client's own looks.
local SKIP = {
	"Monsters",
	"VaelthornNav",
	"Vaelthorn_Effects",
	"Vaelthorn_CombatFx",
	"Vaelthorn_TownDetail",
	"Vaelthorn_ClientDecor",
}

local params = RaycastParams.new()
params.FilterType = Enum.RaycastFilterType.Exclude
params.RespectCanCollide = true
params.IgnoreWater = true
local overlap = OverlapParams.new()
overlap.FilterType = Enum.RaycastFilterType.Exclude
overlap.RespectCanCollide = true
overlap.MaxParts = 1

local function exclude(extra: Instance?)
	local list: { Instance } = {}
	local player = Players.LocalPlayer
	if player.Character then
		table.insert(list, player.Character)
	end
	for _, name in SKIP do
		local folder = Workspace:FindFirstChild(name)
		if folder then
			table.insert(list, folder)
		end
	end
	if extra then
		table.insert(list, extra)
	end
	params.FilterDescendantsInstances = list
	overlap.FilterDescendantsInstances = list
end

local BODY = Vector3.new(0, 3, 0) -- from the feet to the middle of the body
local START_RINGS = { 3, 5 }
local GOAL_RINGS = { 4, 8, 12, 18 }

-- Whether a body `radius` wide around `at` (its middle) touches something solid.
local function crowded(at: Vector3, radius: number?): boolean
	local width = (radius or NAV.agentRadius) * 2
	return #Workspace:GetPartBoundsInBox(CFrame.new(at), Vector3.new(width, 3, width), overlap) > 0
end

-- The nearest spot with room for the agent on the rings round `at` (the middle of a body), nil when `at` has room itself
-- or none has.
local function freeSpot(at: Vector3, rings: { number }): Vector3?
	exclude(nil)
	if not crowded(at) then
		return nil
	end
	for _, radius in rings do
		for i = 0, 7 do
			local angle = i * math.pi / 4
			local side = at + Vector3.new(math.cos(angle) * radius, 0, math.sin(angle) * radius)
			local hit = Workspace:Raycast(side + Vector3.new(0, 4, 0), Vector3.new(0, -16, 0), params)
			if hit and hit.Material ~= Enum.Material.Water and not crowded(hit.Position + BODY) then
				-- the walker gets there in a straight line; a goal's spot only has to be near
				if rings ~= START_RINGS or Workspace:Raycast(at, side - at, params) == nil then
					return hit.Position + BODY
				end
			end
		end
	end
	return nil
end

local ROOM_RINGS = { 4, 8 }
local ROOM_TRIES = 3
local OVER_COUNTER = Vector3.new(0, 4.6, 0)
local find: (from: Vector3, to: Vector3, radius: number, jumps: boolean) -> { NavPath.Point }?

-- A way through narrow doors to a spot in the goal's own room (seen from above the goal, on its floor), for a goal that
-- stands inside a counter: without it the way ended outside the wall of the inn, out of the keeper's reach.
local function intoRoom(from: Vector3, to: Vector3): ({ NavPath.Point }?, Vector3?)
	exclude(nil)
	if not crowded(to + BODY, NAV.doorRadius) then
		return nil, nil
	end
	local eye = to + OVER_COUNTER
	local tries = 0
	for _, radius in ROOM_RINGS do
		for i = 0, 7 do
			local angle = i * math.pi / 4
			local side = to + BODY + Vector3.new(math.cos(angle) * radius, 0, math.sin(angle) * radius)
			local hit = Workspace:Raycast(side + Vector3.new(0, 1, 0), Vector3.new(0, -8, 0), params)
			if
				hit
				and math.abs(hit.Position.Y - to.Y) < 2.5
				and not crowded(hit.Position + BODY, NAV.doorRadius)
				and Workspace:Raycast(eye, Vector3.new(side.X - eye.X, 0, side.Z - eye.Z), params) == nil
			then
				local way = find(from, hit.Position, NAV.doorRadius, false)
				if way then
					return way, hit.Position + BODY
				end
				tries += 1
				if tries >= ROOM_TRIES then
					return nil, nil
				end
				exclude(nil) -- find yields
			end
		end
	end
	return nil, nil
end

function find(from: Vector3, to: Vector3, radius: number, jumps: boolean): { NavPath.Point }?
	local path = PathfindingService:CreatePath({
		AgentRadius = radius,
		AgentHeight = NAV.agentHeight,
		AgentCanJump = jumps,
		AgentCanClimb = false,
		WaypointSpacing = 4,
		Costs = { Water = NAV.waterCost },
	})
	local ok = pcall(function()
		path:ComputeAsync(from, to)
	end)
	if not ok or path.Status ~= Enum.PathStatus.Success then
		return nil
	end
	local out: { NavPath.Point } = {}
	for _, waypoint in path:GetWaypoints() do
		local p = waypoint.Position
		local point: NavPath.Point = { x = p.X, y = p.Y, z = p.Z }
		if waypoint.Action == Enum.PathWaypointAction.Jump then
			point.jump = true
		end
		table.insert(out, point)
	end
	return if #out >= 2 then out else nil
end

-- (bug 215) A way over a known break of the navmesh, on the caves that have one.
local function overSeam(from: Vector3, to: Vector3): { NavPath.Point }?
	for mapId in NavSeams.byMap do
		local map = Maps.get(mapId)
		if not map then
			continue
		end
		local origin = Vector3.new(map.offset.x, map.offset.y, map.offset.z)
		local a, b = from - origin, to - origin
		local onMap = math.max(math.abs(a.X), math.abs(b.X)) <= map.size.x / 2
			and math.max(math.abs(a.Z), math.abs(b.Z)) <= map.size.z / 2
		if not onMap then
			continue
		end
		local way = NavSeams.cross(
			mapId,
			{ x = a.X, y = a.Y, z = a.Z },
			{ x = b.X, y = b.Y, z = b.Z },
			function(p: NavPath.Point, q: NavPath.Point): { NavPath.Point }?
				local part = find(
					origin + Vector3.new(p.x, p.y, p.z),
					origin + Vector3.new(q.x, q.y, q.z),
					NAV.agentRadius,
					false
				)
				if not part then
					return nil
				end
				for _, point in part do
					point.x -= origin.X
					point.y -= origin.Y
					point.z -= origin.Z
				end
				return part
			end
		)
		if not way then
			return nil
		end
		for _, point in way do
			point.x += origin.X
			point.y += origin.Y
			point.z += origin.Z
		end
		return way
	end
	return nil
end

-- Waypoints (with jumps) from `from` to `to`, or nil when no path was found. Yields. 2026-12-28: a way on foot first
-- (a path with jumps goes straight over the low walls of the city and the walk hung on them), then one through narrow
-- doors, and one with jumps only where no other leads there or the way round is far longer (Logic/NavPath.detour).
-- A walker right at a fence and a goal inside a rock have no way at all in the navmesh: then the way starts and ends at
-- the free spot next to them, and the second result is that end when the goal had to move.
function PathAgent.compute(from: Vector3, to: Vector3): ({ NavPath.Point }?, Vector3?)
	local foot = find(from, to, NAV.agentRadius, false)
	if foot and not NavPath.detour(foot, NAV.detourRatio, NAV.detourMin) then
		return foot, nil
	end
	if not foot then
		-- 2026-12-29: narrow doors before the free spot (the inn's keeper had one on the porch, outside the wall)
		foot = find(from, to, NAV.doorRadius, false)
		if foot and not NavPath.detour(foot, NAV.detourRatio, NAV.detourMin) then
			return foot, nil
		end
	end
	if not foot then
		local way, room = intoRoom(from, to)
		if way then
			return way, room
		end
		local start = freeSpot(from, START_RINGS)
		local goal = freeSpot(to + BODY, GOAL_RINGS)
		if start or goal then
			local beside = find(start or from, if goal then goal - BODY else to, NAV.agentRadius, false)
			if beside then
				if start then
					table.insert(beside, 1, { x = from.X, y = from.Y, z = from.Z })
				end
				return beside, goal
			end
		end
	end
	return find(from, to, NAV.agentRadius, true) or foot or overSeam(from, to), nil
end

local ownJump = -math.huge

-- A jump of an automatic walk. `h.Jump = true` fires UserInputService.JumpRequest like the player's own jump does;
-- PathAgent.jumpedItself tells them apart.
function PathAgent.jump(humanoid: Humanoid)
	ownJump = os.clock()
	humanoid.Jump = true
end

-- Whether a JumpRequest now comes from the walk itself: it jumped a moment ago and no jump key is held.
function PathAgent.jumpedItself(): boolean
	return os.clock() - ownJump < OWN_JUMP
		and not UserInputService:IsKeyDown(Enum.KeyCode.Space)
		and not UserInputService:IsGamepadButtonDown(Enum.UserInputType.Gamepad1, Enum.KeyCode.ButtonA)
end

-- The player's own jump from a button on the screen (Hud/JumpButton).
function PathAgent.playerJumped()
	ownJump = -math.huge
end

-- Whether a body as wide as the agent gets from `from` to `to` in a straight line at `from`'s height (the root's: a
-- small bump of the ground does not count). `ignore`: the model walked to.
function PathAgent.clear(from: Vector3, to: Vector3, ignore: Instance?): boolean
	local direction = Vector3.new(to.X - from.X, 0, to.Z - from.Z)
	if direction.Magnitude < 1 then
		return true
	end
	exclude(ignore)
	local ok, hit = pcall(function()
		return Workspace:Spherecast(from, NAV.agentRadius * 0.6, direction, params)
	end)
	return ok and hit == nil
end

-- A point `Config.Nav.sidestep` studs to one side of the way from `from` to `toward` (the free side first; `flip`
-- tries the other side first), or nil when both sides are blocked.
function PathAgent.sidestep(from: Vector3, toward: Vector3, flip: boolean): Vector3?
	local forward = Vector3.new(toward.X - from.X, 0, toward.Z - from.Z)
	if forward.Magnitude < 0.1 then
		return nil
	end
	local side = Vector3.new(-forward.Z, 0, forward.X).Unit * NAV.sidestep
	if flip then
		side = -side
	end
	exclude(nil)
	for _, offset in { side, -side } do
		local ok, hit = pcall(function()
			return Workspace:Raycast(from, offset, params)
		end)
		if ok and hit == nil then
			return from + offset - forward.Unit * 1.5
		end
	end
	return nil
end

return PathAgent

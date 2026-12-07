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
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local NavPath = require(ReplicatedStorage.Shared.Logic.NavPath)

local PathAgent = {}

local NAV = Config.Nav
-- Folders that never block a walk: other living models (they move away) and the client's own looks.
local SKIP = {
	"Monsters",
	"VaelthornNav",
	"Vaelthorn_Effects",
	"Vaelthorn_CombatFx",
	"Vaelthorn_TownDetail",
	"Vaelthorn_ClientDecor",
}

-- Waypoints (with jumps) from `from` to `to`, or nil when no path was found. Yields.
function PathAgent.compute(from: Vector3, to: Vector3): { NavPath.Point }?
	local path = PathfindingService:CreatePath({
		AgentRadius = NAV.agentRadius,
		AgentHeight = NAV.agentHeight,
		AgentCanJump = true,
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

local params = RaycastParams.new()
params.FilterType = Enum.RaycastFilterType.Exclude
params.RespectCanCollide = true
params.IgnoreWater = true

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

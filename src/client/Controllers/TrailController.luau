--!strict
-- The trails with a shape of their own (Data/CosmeticStyles `walk`, 2026-12-23): on every client, what the characters near
-- the camera leave behind as they run (Vfx/TrailFx, Logic/TrailWalk). The server only marks the character
-- (CosmeticLook.applyTrail: a part with WALK_TAG); the trail's plain particles are ordinary emitters
-- (Controllers/CosmeticFxController lets them out while it runs). Past the nearest characters nothing but those is seen.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local CosmeticLook = require(ReplicatedStorage.Shared.Util.CosmeticLook)
local CosmeticStyles = require(ReplicatedStorage.Shared.Data.CosmeticStyles)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local Pool = require(script.Parent.Parent.Vfx.Pool)
local RibbonLook = require(ReplicatedStorage.Shared.Util.RibbonLook)
local State = require(script.Parent.Parent.UI.State)
local TextureLoad = require(script.Parent.Parent.Vfx.TextureLoad)
local TrailFx = require(script.Parent.Parent.Vfx.TrailFx)

local TrailController = {
	Name = "TrailController",
	Deps = {},
}

local RADIUS = 90 -- studs from the camera
local MOST, MOST_LOW = 8, 3 -- characters; on a phone or at low quality
local CHECK = 0.5 -- seconds between the choices of the nearest
local IDLE = 3 -- seconds of standing after which a character's pieces are put away
local ABOVE, DOWN = 1, 12 -- studs: where the look for the ground starts and how far it goes (a rider sits high)

type Runner = { fx: TrailFx.Trail_, root: BasePart, humanoid: Humanoid?, still: number, low: boolean? }

local params = RaycastParams.new()
params.FilterType = Enum.RaycastFilterType.Exclude
params.RespectCanCollide = true
params.IgnoreWater = false

-- What is no ground: the characters, the monsters, the pieces drawn here.
local function refresh()
	local skip: { Instance } = { TrailFx.folder(), Pool.folder() }
	for _, player in Players:GetPlayers() do
		if player.Character then
			table.insert(skip, player.Character)
		end
	end
	local monsters = Workspace:FindFirstChild("Monsters")
	if monsters then
		table.insert(skip, monsters)
	end
	params.FilterDescendantsInstances = skip
end

local function ground(at: Vector3): (Vector3?, Vector3?)
	local hit = Workspace:Raycast(at + Vector3.new(0, ABOVE, 0), Vector3.new(0, -DOWN, 0), params)
	if not hit or hit.Material == Enum.Material.Water then
		return nil, nil
	end
	return hit.Position, hit.Normal
end

function TrailController.Init(_registry) end

function TrailController.Start()
	-- its textures are asked for when it is put on, not at the first step
	local function prepare(marker: Instance)
		local id = marker:GetAttribute(CosmeticLook.WALK_OF)
		local walk = if type(id) == "string" then CosmeticLook.walkOf(id) else nil
		if walk then
			TextureLoad.ensureKeys(walk.needs)
		end
	end
	CollectionService:GetInstanceAddedSignal(CosmeticLook.WALK_TAG):Connect(prepare)
	for _, marker in CollectionService:GetTagged(CosmeticLook.WALK_TAG) do
		prepare(marker)
	end

	local runners: { [Instance]: Runner } = {}
	local untilCheck = 0

	local function drop(marker: Instance)
		local runner = runners[marker]
		if runner then
			runners[marker] = nil
			runner.fx.stop()
		end
	end

	local function start(marker: Instance, root: BasePart): Runner?
		local id = marker:GetAttribute(CosmeticLook.WALK_OF)
		local def = if type(id) == "string" then Cosmetics.get(id) else nil
		local walk = if def then CosmeticLook.walkOf(def.id) else nil
		if not def or not walk then
			return nil
		end
		local c1 = Color3.fromHex(def.color)
		local c2 = Color3.fromHex(def.color2 or def.color)
		local player = Players:GetPlayerFromCharacter(root.Parent :: Instance)
		local seed = if player then player.UserId % 9973 + 1 else 1
		return {
			fx = TrailFx.new(walk, c1, c2, seed, ground),
			root = root,
			humanoid = (root.Parent :: Instance):FindFirstChildOfClass("Humanoid"),
			still = 0,
			low = nil,
		}
	end

	local function isRunning(root: BasePart): boolean
		local v = root.AssemblyLinearVelocity
		return Vector3.new(v.X, 0, v.Z).Magnitude > CosmeticStyles.RUN_SPEED
	end

	local function choose()
		local markers = CollectionService:GetTagged(CosmeticLook.WALK_TAG)
		if #markers == 0 and next(runners) == nil then
			return
		end
		local camera = Workspace.CurrentCamera
		local eye = if camera then camera.CFrame.Position else Vector3.zero
		local near: { { marker: Instance, root: BasePart, far: number } } = {}
		for _, marker in markers do
			local model = marker.Parent
			local root = model and model:FindFirstChild("HumanoidRootPart")
			if root and root:IsA("BasePart") and marker:IsDescendantOf(Workspace) then
				local far = (root.Position - eye).Magnitude
				-- one that stands needs nothing until it runs
				if far <= RADIUS and (runners[marker] or isRunning(root)) then
					table.insert(near, { marker = marker, root = root, far = far })
				end
			end
		end
		if #near > 0 then
			refresh() -- (nobody runs: nothing looks for the ground)
		end
		table.sort(near, function(a, b)
			return a.far < b.far
		end)
		local low = Pool.isTouch() or State.Get({ "account", "settings", "quality" }) == "low"
		local kept: { [Instance]: boolean } = {}
		for i = 1, math.min(#near, if low then MOST_LOW else MOST) do
			local entry = near[i]
			local runner = runners[entry.marker] or start(entry.marker, entry.root)
			if runner and runner.still <= IDLE then
				kept[entry.marker] = true
				runners[entry.marker] = runner
				if runner.low ~= low then
					runner.low = low
					runner.fx.low(low)
				end
			end
		end
		for marker in runners do
			if not kept[marker] then
				drop(marker)
			end
		end
	end

	RunService.RenderStepped:Connect(function(dt: number)
		untilCheck -= dt
		if untilCheck <= 0 then
			untilCheck = CHECK
			choose()
		end
		for marker, runner in runners do
			local root = runner.root
			if not marker.Parent or not root.Parent then
				drop(marker)
				continue
			end
			local running = isRunning(root)
			runner.still = if running then 0 else runner.still + dt
			local feet = root.Position.Y + RibbonLook.ground(root, runner.humanoid)
			runner.fx.update(dt, root, feet, running)
		end
	end)
end

return TrailController

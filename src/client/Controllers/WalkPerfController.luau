--!strict
-- Open world S1 measurement (docs/zespol/swiat/S1-POMIAR.md): the walk sampler. Admin `/walkperf start|stop`
-- (Admin/Perf, admins only) sends "walkperf" through AdminClient. While on: every frame's time (spikes over
-- Logic/WorldPerf.SPIKE_MS with the character's position) and once a second FPS, client memory, the parts streamed in
-- and the position. On stop the summary (FPS p50/p5, spikes, memory, parts) goes to the console (F9), every line
-- starting with "[S1 pomiar]". Off: one event listener, nothing per frame.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Stats = game:GetService("Stats")
local Workspace = game:GetService("Workspace")

local Net = require(ReplicatedStorage.Shared.Net)
local WorldLayout = require(ReplicatedStorage.Shared.Data.WorldLayout)
local WorldPerf = require(ReplicatedStorage.Shared.Logic.WorldPerf)

local WalkPerfController = {
	Name = "WalkPerfController",
	Deps = {},
}

local player = Players.LocalPlayer

local walk: WorldPerf.Walk? = nil
local connections: { RBXScriptConnection } = {}
local parts = 0 -- BaseParts in Workspace (streamed in), kept by the descendant events while on

local function position(): Vector3
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root.Position else Vector3.zero
end

local function memory(): number
	local ok, mb = pcall(function(): number
		return Stats:GetTotalMemoryUsageMb()
	end)
	return if ok then mb else 0
end

local function instances(): number
	local ok, n = pcall(function(): number
		return (Stats :: any).InstanceCount
	end)
	return if ok and type(n) == "number" then n else 0
end

local function stop()
	for _, c in connections do
		c:Disconnect()
	end
	table.clear(connections)
	local w = walk
	walk = nil
	if not w then
		print(`{WorldPerf.PREFIX} walk sampler was not running`)
		return
	end
	for _, line in WorldPerf.summary(w, WorldLayout.proto) do
		print(line)
	end
end

local function start()
	if walk then
		stop()
	end
	local w = WorldPerf.newWalk()
	walk = w
	-- one count at the start, then the events keep it (no walk over Workspace every second)
	parts = 0
	for _, d in Workspace:GetDescendants() do
		if d:IsA("BasePart") then
			parts += 1
		end
	end
	table.insert(
		connections,
		Workspace.DescendantAdded:Connect(function(d)
			if d:IsA("BasePart") then
				parts += 1
			end
		end)
	)
	table.insert(
		connections,
		Workspace.DescendantRemoving:Connect(function(d)
			if d:IsA("BasePart") then
				parts -= 1
			end
		end)
	)
	local started = os.clock()
	local secondFrames, secondTime, nextRow = 0, 0, 1
	table.insert(
		connections,
		RunService.RenderStepped:Connect(function(dt: number)
			local t = os.clock() - started
			local p = position()
			WorldPerf.frame(w, dt, t, p.X, p.Y, p.Z)
			secondFrames += 1
			secondTime += dt
			if t >= nextRow then
				nextRow += 1
				WorldPerf.row(w, {
					t = t,
					fps = if secondTime > 0 then secondFrames / secondTime else 0,
					memory = memory(),
					parts = parts,
					instances = instances(),
					x = p.X,
					z = p.Z,
				})
				secondFrames, secondTime = 0, 0
			end
		end)
	)
	print(
		`{WorldPerf.PREFIX} walk sampler on (proto={if WorldLayout.proto then "on" else "off"}, streaming={tostring(
			Workspace.StreamingEnabled
		)}, {parts} parts in Workspace); /walkperf stop prints the summary`
	)
end

function WalkPerfController.Init() end

function WalkPerfController.Start()
	Net.On("AdminClient", function(action: any, arg: any)
		if action ~= "walkperf" then
			return
		end
		if arg == "start" then
			start()
		elseif arg == "stop" then
			stop()
		end
	end)
end

return WalkPerfController

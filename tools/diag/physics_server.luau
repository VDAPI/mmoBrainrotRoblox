-- The server's side of the physics step, SERVER datamodel of a running Play (Studio MCP execute_luau): in Studio the
-- server shares the machine with the client, in the published game it does not. Averages Stats.PhysicsStepTimeMs as it
-- is, then with every monster's root anchored for SECONDS (undone right after), then as it is again. Test mode only:
-- the monsters stand still for that time. Prints "[physics server]" lines.
local RunService = game:GetService("RunService")
local Stats = game:GetService("Stats")
local SECONDS = 4

local function measure(name: string)
	task.wait(0.5)
	local sum, n, t = 0, 0, 0
	while t < SECONDS do
		t += RunService.Heartbeat:Wait()
		sum += Stats.PhysicsStepTimeMs
		n += 1
	end
	print(
		string.format(
			"[physics server] %-24s avg %6.2f ms | %d frames, moving %d, contacts %d, monsters %d",
			name,
			sum / n,
			n,
			Stats.MovingPrimitivesCount,
			Stats.ContactsCount,
			#workspace.Monsters:GetChildren()
		)
	)
end

measure("base")
local stopped: { BasePart } = {}
for _, model in workspace.Monsters:GetChildren() do
	local root = model:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") and not root.Anchored then
		root.Anchored = true
		table.insert(stopped, root)
	end
end
local ok, err = pcall(measure, "monsters anchored")
for _, root in stopped do
	if root.Parent then
		root.Anchored = false
		root:SetNetworkOwner(nil)
	end
end
if not ok then
	print(`[physics server] {err}`)
end
measure("back to base")

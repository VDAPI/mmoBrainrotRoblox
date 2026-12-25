-- What ServerStorage.RBX_ANIMSAVES (the animation editor's saves; the game reads none of it) costs a server. SERVER
-- datamodel of a RUNNING Play only (Studio MCP execute_luau): lists it, takes it out of the running copy and compares the
-- memory. The place itself keeps the folder: Play runs on a copy that ends with Stop. Never run it in edit mode (it
-- refuses). Prints "[animsaves]" lines.
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")
local Stats = game:GetService("Stats")
assert(RunService:IsRunning() and RunService:IsServer(), "only on the server of a running Play")

local folder = ServerStorage:FindFirstChild("RBX_ANIMSAVES")
assert(folder, "no RBX_ANIMSAVES")

local function memory(): { [string]: number }
	local out = { TOTAL = Stats:GetTotalMemoryUsageMb() }
	for _, tag in Enum.DeveloperMemoryTag:GetEnumItems() do
		out[tag.Name] = Stats:GetMemoryUsageMbForTag(tag)
	end
	return out
end

for _, rig in folder:GetChildren() do
	local clips = {}
	for _, item in rig:GetDescendants() do
		if item:IsA("KeyframeSequence") or item:IsA("CurveAnimation") then
			table.insert(clips, item.Name)
		end
	end
	print(
		`[animsaves] {rig.Name}: {#rig:GetDescendants()} instances, clips: {table.concat(
			clips,
			", ",
			1,
			math.min(#clips, 12)
		)}`
	)
end

-- the drift of the memory by itself first, the same time as after the removal
local WAIT = 20
local first = memory()
task.wait(WAIT)
local before = memory()
folder:Destroy()
folder = nil :: any
task.wait(WAIT)
local after = memory()
for name, mb in before do
	local drift, change = mb - first[name], after[name] - mb
	if math.abs(change) >= 1 or name == "TOTAL" then
		print(
			string.format(
				"[animsaves] %-24s %8.1f -> %8.1f MB (%+.1f), drift before it %+.1f",
				name,
				mb,
				after[name],
				change,
				drift
			)
		)
	end
end

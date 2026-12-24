-- What the physics step pays for beside a group of monsters, CLIENT datamodel of a running Play (Studio MCP
-- execute_luau), the character standing by the group. Changes one thing at a time on this client only,
-- averages Stats.PhysicsStepTimeMs over SECONDS, puts it back and measures the untouched state again. Prints "[physics]"
-- lines. Nothing in the place changes: every change is local to the running client and undone.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Stats = game:GetService("Stats")
-- (fizyka-1: nothing within 150 studs stood out, so every monster streamed in now)
local RANGE, SECONDS = math.huge, 3

local character = Players.LocalPlayer.Character :: any
local own = character and character:FindFirstChild("HumanoidRootPart") :: BasePart
assert(own, "no character")
local here = own.Position

local function measure(name: string)
	task.wait(0.5)
	local list, t = {}, 0
	while t < SECONDS do
		t += RunService.Heartbeat:Wait()
		table.insert(list, Stats.PhysicsStepTimeMs)
	end
	table.sort(list)
	local sum = 0
	for _, v in list do
		sum += v
	end
	print(
		string.format(
			"[physics] %-34s avg %6.2f p50 %6.2f p95 %6.2f ms | %d frames, moving %d, contacts %d",
			name,
			sum / #list,
			list[math.ceil(#list / 2)],
			list[math.ceil(#list * 0.95)],
			#list,
			Stats.MovingPrimitivesCount,
			Stats.ContactsCount
		)
	)
end

local monsters: { Model } = {}
for _, model in workspace.Monsters:GetChildren() do
	local root = model:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") and (root.Position - here).Magnitude < RANGE then
		table.insert(monsters, model :: Model)
	end
end
print(`[physics] {#monsters} monsters within {RANGE} studs, {#workspace.Monsters:GetChildren()} streamed in`)

-- sets `property` of the parts `pick` accepts to `value` and returns the undo
local function set(roots: { Instance }, property: string, value: any, pick: (any) -> boolean): () -> ()
	local was: { [Instance]: any } = {}
	for _, root in roots do
		for _, item in root:GetDescendants() do
			if pick(item) and (item :: any)[property] ~= value then
				was[item] = (item :: any)[property];
				(item :: any)[property] = value
			end
		end
	end
	return function()
		for item, value2 in was do
			if item.Parent then
				(item :: any)[property] = value2
			end
		end
	end
end

local function inLook(item: Instance): boolean
	return item:IsA("BasePart") and item:FindFirstAncestor("Look") ~= nil
end
local all: { Instance } = monsters :: any

measure("base")
local tests: { { name: string, run: () -> () -> () } } = {
	{
		name = "blockers do not collide",
		run = function()
			return set(all, "CanCollide", false, function(item)
				return item.Name == "Blocker" and item:IsA("BasePart")
			end)
		end,
	},
	{
		name = "looks out of queries",
		run = function()
			return set(all, "CanQuery", false, inLook)
		end,
	},
	{
		name = "monster roots do not collide",
		run = function()
			return set(all, "CanCollide", false, function(item)
				return item.Name == "HumanoidRootPart" and item:IsA("BasePart")
			end)
		end,
	},
	{
		name = "monster roots anchored",
		run = function()
			return set(all, "Anchored", true, function(item)
				return item.Name == "HumanoidRootPart" and item:IsA("BasePart") and not inLook(item)
			end)
		end,
	},
	{
		name = "monster humanoids do not evaluate",
		run = function()
			return set(all, "EvaluateStateMachine", false, function(item)
				return item:IsA("Humanoid")
			end)
		end,
	},
	{
		name = "looks out of the world",
		run = function()
			local was: { { look: Instance, parent: Instance } } = {}
			for _, model in monsters do
				for _, name in { "Look", "LookFar" } do
					local look = model:FindFirstChild(name)
					if look then
						table.insert(was, { look = look, parent = model })
						look.Parent = nil
					end
				end
			end
			return function()
				for _, row in was do
					if row.parent.Parent then
						row.look.Parent = row.parent
					end
				end
			end
		end,
	},
	{
		name = "own character anchored",
		run = function()
			own.Anchored = true
			return function()
				own.Anchored = false
			end
		end,
	},
	{
		name = "own parts do not collide",
		run = function()
			return set({ character }, "CanCollide", false, function(item)
				return item:IsA("BasePart")
			end)
		end,
	},
}
for _, test in tests do
	local undo = test.run()
	local ok, err = pcall(measure, test.name)
	undo()
	if not ok then
		print(`[physics] {test.name}: {err}`)
	end
	measure("  back to base")
end

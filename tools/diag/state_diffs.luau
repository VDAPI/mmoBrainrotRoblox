-- Which parts of the player's state the server sends and how often, CLIENT datamodel of a running Play (Studio MCP
-- execute_luau), best in the middle of a fight: 15 s of StateDiff messages by path. Prints "[diffs]" lines, the most
-- frequent first. UI.State.ApplyDiffs' cost in the profile comes from these. Only listens.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SECONDS = 15

local remote: RemoteEvent? = nil
for _, d in ReplicatedStorage:GetDescendants() do
	if d.Name == "StateDiff" and d:IsA("RemoteEvent") then
		remote = d
	end
end
if not remote then
	print("[diffs] no StateDiff remote")
	return
end

local counts: { [string]: number } = {}
local batches, total = 0, 0
local connection = remote.OnClientEvent:Connect(function(diffs: any)
	batches += 1
	for _, diff in diffs do
		total += 1
		local parts = {}
		for i = 1, math.min(3, #diff.path) do
			parts[i] = tostring(diff.path[i])
		end
		local key = `{table.concat(parts, ".")} ({diff.op}, {typeof(diff.value)})`
		counts[key] = (counts[key] or 0) + 1
	end
end)
task.wait(SECONDS)
connection:Disconnect()

local names = {}
for name in counts do
	table.insert(names, name)
end
table.sort(names, function(a, b)
	return counts[a] > counts[b]
end)
print(string.format("[diffs] %.1f messages/s, %.1f changes/s", batches / SECONDS, total / SECONDS))
for i = 1, math.min(25, #names) do
	print(string.format("[diffs] %6.1f/s %s", counts[names[i]] / SECONDS, names[i]))
end

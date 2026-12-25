-- What every player downloads with ReplicatedStorage.Assets: instances per folder (Kit: per subfolder), biggest first,
-- and the client's memory. Run on the CLIENT datamodel (Studio MCP execute_luau) of a running Play. Reads only.
local Stats = game:GetService("Stats")
local rows, total = {}, 0
local function row(name: string, folder: Instance)
	local all, meshes, values = folder:GetDescendants(), 0, 0
	for _, d in all do
		if d:IsA("MeshPart") then
			meshes += 1
		elseif d:IsA("ValueBase") then
			values += 1
		end
	end
	total += #all
	table.insert(
		rows,
		{ n = #all, text = `{name}: {#all} ({#folder:GetChildren()} children, MeshPart {meshes}, values {values})` }
	)
end
for _, child in game:GetService("ReplicatedStorage").Assets:GetChildren() do
	if child.Name == "Kit" then
		for _, sub in child:GetChildren() do
			row(`Kit.{sub.Name}`, sub)
		end
	else
		row(child.Name, child)
	end
end
table.sort(rows, function(a, b)
	return a.n > b.n
end)
for _, r in rows do
	print(`[assets] {r.text}`)
end
print(`[assets] all {total}, RuchDoPublikacji in Workspace: {workspace:FindFirstChild("RuchDoPublikacji") ~= nil}`)
print(
	`[assets] game {game:GetService("Stats").InstanceCount} instances, {math.floor(Stats:GetTotalMemoryUsageMb())} MB`
)

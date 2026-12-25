-- What the picture of the place you stand in is made of, CLIENT datamodel of a running Play (Studio MCP
-- execute_luau), the character and the camera still: takes one group at a time out of this client's scene (its parent
-- nil, so nothing of it is drawn; render_ab's transparency split the batches and read more than before), reads draw
-- calls, triangles and the frame, puts it back. Prints "[split]" lines, the biggest saving first. Local and undone.
local RunService = game:GetService("RunService")
local Stats = game:GetService("Stats") :: any
local SECONDS, TOP = 2, 25

local function measure(): { number }
	task.wait(0.7)
	local frames, gpu, draw, tris, t = {}, 0, 0, 0, 0
	while t < SECONDS do
		local dt = RunService.RenderStepped:Wait()
		t += dt
		table.insert(frames, dt * 1000)
		gpu += Stats.RenderGPUFrameTime * 1000
		draw += Stats.SceneDrawcallCount
		tris += Stats.SceneTriangleCount
	end
	table.sort(frames)
	return { draw / #frames, tris / #frames, gpu / #frames, frames[math.ceil(#frames / 2)] }
end

-- the groups: each child of Workspace's own folders, the map's and the detail's children gathered by kind of name
local groups: { [string]: { Instance } } = {}
local function add(name: string, item: Instance)
	groups[name] = groups[name] or {}
	table.insert(groups[name], item)
end
local function kind(name: string): string
	return (string.gsub(string.gsub(name, "_?%d+$", ""), "%d+", "#"))
end
local world = workspace:FindFirstChild("World")
for _, child in workspace:GetChildren() do
	if child ~= world and child:IsA("Folder") then
		add(child.Name, child)
	end
end
for _, map in if world then world:GetChildren() else {} do
	if map.Name == "Npcs" then
		add("World.Npcs", map)
	else
		for _, child in map:GetChildren() do
			add(`{map.Name}.{kind(child.Name)}`, child)
		end
	end
end

local fidelity: { [string]: number } = {}
for _, d in workspace:GetDescendants() do
	if d:IsA("MeshPart") then
		local f = d.RenderFidelity.Name
		fidelity[f] = (fidelity[f] or 0) + 1
	end
end
for f, n in fidelity do
	print(`[split] MeshParts with RenderFidelity {f}: {n}`)
end

local rows = {}
local before = measure()
print(string.format("[split] all: draw %.0f, tris %.0f, GPU %.1f ms, p50 %.1f ms", table.unpack(before)))
for name, items in groups do
	local parents: { [Instance]: Instance? } = {}
	for _, item in items do
		parents[item] = item.Parent
		item.Parent = nil
	end
	local now = measure()
	for item, parent in parents do
		item.Parent = parent
	end
	table.insert(
		rows,
		{
			name = name,
			n = #items,
			d = { before[1] - now[1], before[2] - now[2], before[3] - now[3], before[4] - now[4] },
		}
	)
	task.wait(0.5)
end
table.sort(rows, function(a, b)
	return a.d[2] > b.d[2]
end)
for i = 1, math.min(TOP, #rows) do
	local r = rows[i]
	print(
		string.format(
			"[split] -%-34s x%-4d draw %6.0f tris %8.0f GPU %5.1f ms p50 %5.1f ms",
			r.name,
			r.n,
			table.unpack(r.d)
		)
	)
end
local after = measure()
print(string.format("[split] all again: draw %.0f, tris %.0f, GPU %.1f ms, p50 %.1f ms", table.unpack(after)))

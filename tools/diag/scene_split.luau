-- What the picture of the place you stand in is made of, CLIENT datamodel of a running Play (Studio MCP
-- execute_luau), the character and the camera still: takes one group at a time out of this client's scene (its parent
-- nil, so nothing of it is drawn; render_ab's transparency split the batches and read more than before), reads draw
-- calls, triangles and the frame, puts it back. Prints a "[split]" line for each group as it goes (a stopped run keeps
-- what it had), then the same sorted, the biggest saving first. At most GROUPS groups (the most drawn parts first, the
-- small ones of a folder together), so about 2 minutes and never more than LIMIT seconds. Local and undone.
local RunService = game:GetService("RunService")
local Stats = game:GetService("Stats") :: any
local SECONDS, SETTLE, GROUPS, LIMIT = 1.5, 0.6, 32, 240

local function measure(): { number }
	task.wait(SETTLE)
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
-- "city_garden_beds_01" and "city_garden_hedge_02" are one kind: the first two words, no numbers
local function kind(name: string): string
	local words = string.split((string.gsub(name, "%d+", "")), "_")
	return if words[2] and words[2] ~= "" then `{words[1]}_{words[2]}` else words[1]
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
local function drawn(items: { Instance }): number
	local n = 0
	local function look(d: Instance)
		if d:IsA("BasePart") and d.Transparency < 1 then
			n += 1
		end
		if d:IsA("MeshPart") then
			local f = d.RenderFidelity.Name
			fidelity[f] = (fidelity[f] or 0) + 1
		end
	end
	for _, item in items do
		look(item)
		for _, d in item:GetDescendants() do
			look(d)
		end
	end
	return n
end
local list = {}
for name, items in groups do
	table.insert(list, { name = name, items = items, parts = drawn(items) })
end
table.sort(list, function(a, b)
	return a.parts > b.parts
end)
for f, n in fidelity do
	print(`[split] MeshParts with RenderFidelity {f}: {n}`)
end
-- the small groups of one folder together
local kept, rest = {}, {}
for i, group in list do
	if i <= GROUPS - 4 then
		table.insert(kept, group)
	elseif group.parts > 0 then
		local folder = string.split(group.name, ".")[1]
		local other = rest[folder]
		if not other then
			other = { name = `{folder}.(small)`, items = {}, parts = 0 }
			rest[folder] = other
		end
		other.parts += group.parts
		table.move(group.items, 1, #group.items, #other.items + 1, other.items)
	end
end
for _, group in rest do
	table.insert(kept, group)
end

local function line(r: any): string
	return string.format(
		"[split] -%-34s parts %-6d draw %6.0f tris %8.0f GPU %5.1f ms p50 %5.1f ms",
		r.name,
		r.parts,
		table.unpack(r.d)
	)
end
local rows = {}
local startedAt = os.clock()
local first = measure()
print(string.format("[split] all: draw %.0f, tris %.0f, GPU %.1f ms, p50 %.1f ms", table.unpack(first)))
local before = first
for i, group in kept do
	if os.clock() - startedAt > LIMIT then
		print(`[split] stopped at the time limit, {#kept - i + 1} groups not measured`)
		break
	end
	-- the whole picture again every eighth group: the world's own drift must not land on the groups
	if i % 8 == 0 then
		before = measure()
	end
	local parents: { [Instance]: Instance } = {}
	for _, item in group.items do
		local parent = item.Parent
		if parent then
			parents[item] = parent
			item.Parent = nil
		end
	end
	local ok, now = pcall(measure)
	for item, parent in parents do
		pcall(function()
			item.Parent = parent
		end)
	end
	if ok then
		local row = {
			name = group.name,
			parts = group.parts,
			d = { before[1] - now[1], before[2] - now[2], before[3] - now[3], before[4] - now[4] },
		}
		table.insert(rows, row)
		print(line(row))
	end
	task.wait(0.3)
end
table.sort(rows, function(a, b)
	return a.d[2] > b.d[2]
end)
print("[split] sorted by triangles:")
for _, r in rows do
	print(line(r))
end
local after = measure()
print(string.format("[split] all again: draw %.0f, tris %.0f, GPU %.1f ms, p50 %.1f ms", table.unpack(after)))

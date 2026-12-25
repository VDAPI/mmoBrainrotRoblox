-- Which parts of the city are dear to draw into the shadows, CLIENT datamodel of a running Play (Studio MCP
-- execute_luau): turns CastShadow off for one group at a time, measures, puts it back. Set the quality to a level that
-- draws shadows (12) first; character and camera still, no window open. Prints "[shadow]" lines: shadow triangles,
-- frame, GPU. The groups: by place, by the material at the end of the art's mesh names, by the longest side.
local RunService = game:GetService("RunService")
local Stats = game:GetService("Stats") :: any
local SECONDS = 2.5
local RADIUS = 600 -- studs from the camera
local NAMES = 14 -- the most common mesh materials

local function measure(name: string, count: number)
	task.wait(1)
	local frames, gpu, shadow, t = {}, 0, 0, 0
	while t < SECONDS do
		local dt = RunService.RenderStepped:Wait()
		t += dt
		table.insert(frames, dt * 1000)
		gpu += Stats.RenderGPUFrameTime * 1000
		shadow += Stats.ShadowsTriangleCount
	end
	table.sort(frames)
	local n = #frames
	print(
		string.format(
			"[shadow] %-34s %6d parts | shadow %8.0f tris | p50 %5.1f ms | GPU %5.1f ms",
			name,
			count,
			shadow / n,
			frames[math.ceil(n / 2)],
			gpu / n
		)
	)
end

local eye = workspace.CurrentCamera.CFrame.Position
local groups: { [string]: { BasePart } } = {}
local function add(name: string, part: BasePart)
	local list = groups[name] or {}
	groups[name] = list
	table.insert(list, part)
end
local characters: { [Instance]: boolean } = {}
for _, item in workspace:GetDescendants() do
	if item:IsA("Humanoid") and item.Parent then
		characters[item.Parent] = true
	end
end
local materials: { [string]: number } = {}
for _, item in workspace:GetDescendants() do
	if not item:IsA("BasePart") or not item.CastShadow or item.Transparency >= 1 or item:IsA("Terrain") then
		continue
	elseif (item.Position - eye).Magnitude > RADIUS then
		continue
	end
	local figure, top: Instance = false, item
	while top.Parent and top.Parent ~= workspace do
		figure = figure or characters[top] == true
		top = top.Parent
	end
	if figure or characters[top] then
		add("place: characters", item)
		continue
	end
	add(`place: {top.Name}`, item)
	local side = math.max(item.Size.X, item.Size.Y, item.Size.Z)
	add(
		if side < 3
			then "side: under 3"
			elseif side < 6 then "side: 3-6"
			elseif side < 12 then "side: 6-12"
			else "side: 12 up",
		item
	)
	local name = item.Name
	if not string.find(name, "__", 1, true) and item.Parent then
		name = item.Parent.Name
	end
	local base = string.match(name, "^(.-)__%a+")
	if base then
		-- the last word of the piece's name, digits off: what it is ("dach", "okno")
		local word = string.gsub(string.match(base, "([^_]+)$") or base, "%d+$", "")
		materials[word] = (materials[word] or 0) + 1
		add(`piece: {word}`, item)
	end
end
local common = {}
for word, count in materials do
	table.insert(common, { word = word, count = count })
end
table.sort(common, function(a, b)
	return a.count > b.count
end)
local order: { string } = {}
for name in groups do
	if string.sub(name, 1, 6) ~= "piece:" then
		table.insert(order, name)
	end
end
table.sort(order)
for i = 1, math.min(NAMES, #common) do
	table.insert(order, `piece: {common[i].word}`)
end

for i, name in order do
	if i % 5 == 1 then
		measure("base", 0)
	end
	local list = groups[name]
	for _, part in list do
		part.CastShadow = false
	end
	pcall(measure, name, #list)
	for _, part in list do
		part.CastShadow = true
	end
end
measure("back to base", 0)

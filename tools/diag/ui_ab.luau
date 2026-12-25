-- What the interface costs, piece by piece, CLIENT datamodel of a running Play (Studio MCP execute_luau): hides one part
-- at a time on this client, measures SECONDS, puts it back. render_ab's "interface off" says how much there is to win;
-- this says where. The character and the camera standing still, no window open. Prints "[ui]" lines: frame, GPU, UI draw
-- calls (screen and world), how many instances the part holds. The base is measured again every fourth part (the picture drifts).
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Stats = game:GetService("Stats") :: any
local SECONDS = 3
local BIGGEST = 10 -- parts of the HUD measured one by one, by their instances

local function measure(name: string, count: number)
	task.wait(0.7)
	local frames, gpu, draw, t = {}, 0, 0, 0
	while t < SECONDS do
		local dt = RunService.RenderStepped:Wait()
		t += dt
		table.insert(frames, dt * 1000)
		gpu += Stats.RenderGPUFrameTime * 1000
		local ok, calls = pcall(function()
			return Stats.UI2DDrawcallCount + Stats.UI3DDrawcallCount
		end)
		draw += if ok then calls else 0
	end
	table.sort(frames)
	local n = #frames
	print(
		string.format(
			"[ui] %-34s %5d inst | p50 %5.1f p95 %5.1f ms | GPU %5.1f ms | UI draw %5.0f",
			name,
			count,
			frames[math.ceil(n * 0.5)],
			frames[math.ceil(n * 0.95)],
			gpu / n,
			draw / n
		)
	)
end

type Part = { name: string, objects: { Instance }, property: string, count: number }
local parts: { Part } = {}
local function add(name: string, objects: { Instance }, property: string)
	local count = 0
	for _, object in objects do
		count += #object:GetDescendants()
	end
	table.insert(parts, { name = name, objects = objects, property = property, count = count })
end

-- the labels in the world (render_ab does not touch them)
local plates, others = {}, {}
for _, item in workspace:GetDescendants() do
	if (item:IsA("BillboardGui") or item:IsA("SurfaceGui")) and item.Enabled then
		table.insert(if item.Name == "VaelthornPlate" then plates else others, item)
	end
end
add(`NPC plates x{#plates}`, plates, "Enabled")
add(`other world labels x{#others}`, others, "Enabled")

local playerGui = (Players.LocalPlayer :: any).PlayerGui
local hud: Instance? = nil
for _, gui in playerGui:GetChildren() do
	if gui:IsA("LayerCollector") and gui.Enabled and #gui:GetDescendants() > 0 then
		add(`gui {gui.Name}`, { gui }, "Enabled")
		if gui.Name == "Vaelthorn_Screens" then
			hud = gui
		end
	end
end
-- down to the frame that holds the HUD's parts
while hud do
	local best: Instance? = nil
	local objects = 0
	for _, child in hud:GetChildren() do
		if child:IsA("GuiObject") then
			objects += 1
			if not best or #child:GetDescendants() > #best:GetDescendants() then
				best = child
			end
		end
	end
	if objects >= 5 or not best then
		break
	end
	hud = best
end
if hud then
	local children = {}
	for _, child in hud:GetChildren() do
		if child:IsA("GuiObject") and child.Visible then
			table.insert(children, { object = child, count = #child:GetDescendants() })
		end
	end
	table.sort(children, function(a, b)
		return a.count > b.count
	end)
	for i = 1, math.min(BIGGEST, #children) do
		add(`hud {children[i].object.Name}`, { children[i].object }, "Visible")
	end
end
local disc = playerGui:FindFirstChild("Disc", true)
if disc then
	add("minimap disc only", { disc }, "Visible")
end

for i, part in parts do
	if i % 4 == 1 then
		measure("base", 0)
	end
	local was: { [Instance]: boolean } = {}
	for _, object in part.objects do
		was[object] = (object :: any)[part.property];
		(object :: any)[part.property] = false
	end
	pcall(measure, part.name, part.count)
	for object, old in was do
		pcall(function()
			(object :: any)[part.property] = old
		end)
	end
end
measure("back to base", 0)

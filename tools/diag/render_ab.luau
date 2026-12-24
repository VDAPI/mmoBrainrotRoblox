-- What the picture costs, CLIENT datamodel of a running Play (Studio MCP execute_luau): turns one thing off at a time on
-- this client, measures SECONDS, puts it back. For the city square and a hunting ground, the character standing still.
-- Prints "[render]" lines (frame, GPU, draw calls, triangles). Every change is local to the running client and undone.
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Stats = game:GetService("Stats") :: any
local SECONDS = 4

local function measure(name: string)
	task.wait(1)
	local frames, gpu, draw, tris, shadow, t = {}, 0, 0, 0, 0, 0
	while t < SECONDS do
		local dt = RunService.RenderStepped:Wait()
		t += dt
		table.insert(frames, dt * 1000)
		gpu += Stats.RenderGPUFrameTime * 1000
		draw += Stats.SceneDrawcallCount
		tris += Stats.SceneTriangleCount
		shadow += Stats.ShadowsTriangleCount
	end
	table.sort(frames)
	local n = #frames
	print(
		string.format(
			"[render] %-22s p50 %6.1f p95 %6.1f ms | GPU %5.1f ms | draw %5.0f | tris %8.0f (shadow %8.0f)",
			name,
			frames[math.ceil(n * 0.5)],
			frames[math.ceil(n * 0.95)],
			gpu / n,
			draw / n,
			tris / n,
			shadow / n
		)
	)
end

type Undo = () -> ()
-- sets `property` on every item `pick` accepts, gives the undo
local function set(items: { Instance }, property: string, value: any, pick: (any) -> boolean): Undo
	local was: { [Instance]: any } = {}
	for _, item in items do
		if pick(item) then
			was[item] = (item :: any)[property];
			(item :: any)[property] = value
		end
	end
	return function()
		for item, old in was do
			pcall(function()
				(item :: any)[property] = old
			end)
		end
	end
end
local function hidden(list: () -> { Instance }): () -> Undo
	return function()
		return set(list(), "LocalTransparencyModifier", 1, function(item)
			return item:IsA("BasePart")
		end)
	end
end
local function under(name: string): () -> { Instance }
	return function()
		local folder = workspace:FindFirstChild(name)
		return if folder then folder:GetDescendants() else {}
	end
end

local tests: { { name: string, run: () -> Undo } } = {
	{
		name = "shadows off",
		run = function()
			return set({ Lighting }, "GlobalShadows", false, function()
				return true
			end)
		end,
	},
	{
		name = "light effects off",
		run = function()
			return set(Lighting:GetDescendants(), "Enabled", false, function(item)
				return item:IsA("PostEffect")
			end)
		end,
	},
	{
		name = "point lights off",
		run = function()
			return set(workspace:GetDescendants(), "Enabled", false, function(item)
				return item:IsA("Light")
			end)
		end,
	},
	{
		name = "particles off",
		run = function()
			return set(workspace:GetDescendants(), "Enabled", false, function(item)
				return item:IsA("ParticleEmitter") or item:IsA("Beam") or item:IsA("Trail")
			end)
		end,
	},
	{
		name = "grass decoration off",
		run = function()
			return set({ workspace.Terrain }, "Decoration", false, function()
				return pcall(function()
					workspace.Terrain.Decoration = workspace.Terrain.Decoration
				end)
			end)
		end,
	},
	{
		name = "interface off",
		run = function()
			return set((Players.LocalPlayer :: any).PlayerGui:GetChildren(), "Enabled", false, function(item)
				return item:IsA("ScreenGui")
			end)
		end,
	},
	{ name = "building detail hidden", run = hidden(under("Vaelthorn_TownDetail")) },
	{ name = "horizon hidden", run = hidden(under("Vaelthorn_Horizon")) },
	{ name = "small decor hidden", run = hidden(under("Vaelthorn_ClientDecor")) },
	{ name = "monsters hidden", run = hidden(under("Monsters")) },
	{ name = "world parts hidden", run = hidden(under("World")) },
}

measure("base")
for _, test in tests do
	local ok, undo = pcall(test.run)
	if ok then
		pcall(measure, test.name)
		undo()
	else
		print(`[render] {test.name}: {undo}`)
	end
end
measure("back to base")

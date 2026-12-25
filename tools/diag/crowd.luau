-- The picture of a crowded city, CLIENT datamodel of a running Play (Studio MCP execute_luau): COUNTS copies of the
-- player's own character (dress it first: an outfit in layers, a weapon, an aura) in a ring round it, on this client
-- only, removed at the end. It measures drawing the figures, not other players' scripts and network: those need a
-- second real client. Prints "[crowd]" lines.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Stats = game:GetService("Stats") :: any
local COUNTS, SECONDS = { 0, 10, 20, 40, 0 }, 5

local character = Players.LocalPlayer.Character :: any
assert(character and character:FindFirstChild("HumanoidRootPart"), "no character")
local centre = character.HumanoidRootPart.CFrame
local folder = Instance.new("Folder")
folder.Name = "VaelCrowdProbe"
folder.Parent = workspace

local function fill(count: number)
	folder:ClearAllChildren()
	character.Archivable = true
	for i = 1, count do
		local copy = character:Clone()
		copy.Name = `Probe{i}`
		for name in copy:GetAttributes() do
			copy:SetAttribute(name, nil) -- no nameplate, no game logic takes it for a player
		end
		for _, item in copy:GetDescendants() do
			if item:IsA("LuaSourceContainer") then
				item:Destroy()
			elseif item:IsA("BasePart") then
				item.CanCollide = false
				item.CanQuery = false
				item.Anchored = item.Name == "HumanoidRootPart"
			end
		end
		local ring = 1 + (i - 1) // 10
		local yaw = i / 10 * math.pi * 2 + ring
		copy:PivotTo(centre * CFrame.Angles(0, yaw, 0) * CFrame.new(0, 0, -5 - ring * 5))
		copy.Parent = folder
		task.wait()
	end
end

local ok, err = pcall(function()
	for _, count in COUNTS do
		fill(count)
		task.wait(2)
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
		local n = #frames
		print(
			string.format(
				"[crowd] %2d figures: p50 %.1f p95 %.1f ms | GPU %.1f ms | draw %.0f | tris %.0f | memory %.0f MB",
				count,
				frames[math.ceil(n * 0.5)],
				frames[math.ceil(n * 0.95)],
				gpu / n,
				draw / n,
				tris / n,
				Stats:GetTotalMemoryUsageMb()
			)
		)
	end
end)
folder:Destroy()
if not ok then
	print(`[crowd] {err}`)
end

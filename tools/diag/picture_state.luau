-- What could make the picture dearer the longer a Play runs, CLIENT datamodel (Studio MCP execute_luau): run it fresh,
-- after the creator, after a boss and after an hour, at the same spot with the same camera, and compare the "[state]"
-- lines. Reads only, but for the interface being off three times for SECONDS (put back each time).
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Stats = game:GetService("Stats") :: any
local LABEL = "fresh"
local SECONDS = 3

local playerGui = (Players.LocalPlayer :: any).PlayerGui

local function measure(): (number, number, number)
	task.wait(0.7)
	local frames, gpu, draw, t = {}, 0, 0, 0
	while t < SECONDS do
		local dt = RunService.RenderStepped:Wait()
		t += dt
		table.insert(frames, dt * 1000)
		gpu += Stats.RenderGPUFrameTime * 1000
		draw += Stats.UI2DDrawcallCount
	end
	table.sort(frames)
	return frames[math.ceil(#frames / 2)], gpu / #frames, draw / #frames
end

pcall(function()
	local settings = UserSettings():GetService("UserGameSettings") :: any
	print(`[state] {LABEL}: quality {settings.SavedQualityLevel}, screen {workspace.CurrentCamera.ViewportSize}`)
end)
for _, item in Lighting:GetDescendants() do
	if item:IsA("PostEffect") and item.Enabled then
		print(`[state] {LABEL}: light effect on: {item.Name} ({item.ClassName})`)
	end
end

-- a gui object that is really on the screen
local function onScreen(item: any): boolean
	while item and item ~= playerGui do
		if item:IsA("GuiObject") and not item.Visible then
			return false
		elseif item:IsA("LayerCollector") and not item.Enabled then
			return false
		end
		item = item.Parent
	end
	return item ~= nil
end
local screen = workspace.CurrentCamera.ViewportSize
for _, gui in playerGui:GetChildren() do
	local all, shown = 0, 0
	for _, item in gui:GetDescendants() do
		all += 1
		if item:IsA("GuiObject") and onScreen(item) then
			shown += 1
			local size = item.AbsoluteSize
			if item:IsA("ViewportFrame") or item:IsA("CanvasGroup") then
				print(`[state] {LABEL}: {item.ClassName} on: {item:GetFullName()} {size.X}x{size.Y}`)
			elseif size.X * size.Y > screen.X * screen.Y / 2 and item.BackgroundTransparency < 1 then
				print(`[state] {LABEL}: covers the screen: {item:GetFullName()}`)
			end
		end
	end
	if all > 0 then
		print(`[state] {LABEL}: gui {gui.Name}: {all} instances, {shown} shown`)
	end
end

local counts: { [string]: number } = {}
for _, item in workspace:GetDescendants() do
	local on = (item:IsA("Highlight") or item:IsA("ParticleEmitter") or item:IsA("Beam") or item:IsA("Light"))
		and (item :: any).Enabled
	if on or item:IsA("WorldModel") or item:IsA("Humanoid") then
		counts[item.ClassName] = (counts[item.ClassName] or 0) + 1
	end
end
for class, count in counts do
	print(`[state] {LABEL}: {class} {count}`)
end

for i = 1, 3 do
	local p50, gpu, draw = measure()
	local was: { [Instance]: boolean } = {}
	for _, gui in playerGui:GetChildren() do
		if gui:IsA("ScreenGui") then
			was[gui] = gui.Enabled
			gui.Enabled = false
		end
	end
	local ok, offP50, offGpu = pcall(measure)
	for gui, old in was do
		(gui :: any).Enabled = old
	end
	if ok then
		print(
			string.format(
				"[state] %s: round %d p50 %.1f ms, GPU %.1f ms, UI draw %.0f | interface off p50 %.1f ms, GPU %.1f ms",
				LABEL,
				i,
				p50,
				gpu,
				draw,
				offP50 :: any,
				offGpu
			)
		)
	end
end

-- Frame cost of a running Play, CLIENT datamodel (Studio MCP execute_luau, or the command bar in client view).
-- Three parts of SECONDS each: standing still, the camera turning, walking. Prints one "[perf]" line per part.
-- Read only: nothing in the place changes (the camera is put back). Frames over SPIKE ms are counted with their gaps.
local RunService = game:GetService("RunService")
local Stats = game:GetService("Stats")
local Players = game:GetService("Players")
local SECONDS, SPIKE = 10, 50

local function sample(name: string, each: ((t: number) -> ())?)
	local frames, spikes, worst = {}, {}, 0
	local cpu, gpu, beat, phys, n = 0, 0, 0, 0, 0
	local t = 0
	while t < SECONDS do
		local dt = RunService.RenderStepped:Wait()
		t += dt
		if each then
			each(t)
		end
		local ms = dt * 1000
		table.insert(frames, ms)
		worst = math.max(worst, ms)
		if ms > SPIKE then
			table.insert(spikes, string.format("%.2f", t))
		end
		cpu += Stats.RenderCPUFrameTime
		gpu += Stats.RenderGPUFrameTime
		beat += Stats.HeartbeatTimeMs
		phys += Stats.PhysicsStepTimeMs
		n += 1
	end
	table.sort(frames)
	local function p(q: number): number
		return frames[math.clamp(math.ceil(#frames * q), 1, #frames)]
	end
	print(
		string.format(
			"[perf] %s: %d frames, p50 %.1f p95 %.1f max %.1f ms | renderCPU %.2f GPU %.2f heartbeat %.2f physics %.2f | "
				.. "draw %d (shadow %d, ui2d %d, ui3d %d) tris %d | instances %d primitives %d moving %d | mem %d MB",
			name,
			n,
			p(0.5),
			p(0.95),
			worst,
			cpu / n,
			gpu / n,
			beat / n,
			phys / n,
			Stats.SceneDrawcallCount,
			Stats.ShadowsDrawcallCount,
			Stats.UI2DDrawcallCount,
			Stats.UI3DDrawcallCount,
			Stats.SceneTriangleCount,
			Stats.InstanceCount,
			Stats.PrimitivesCount,
			Stats.MovingPrimitivesCount,
			math.floor(Stats:GetTotalMemoryUsageMb())
		)
	)
	print(`[perf] {name}: {#spikes} frames over {SPIKE} ms at s: {table.concat(spikes, " ", 1, math.min(#spikes, 40))}`)
end

local camera = workspace.CurrentCamera
sample("still")
local kind, cf = camera.CameraType, camera.CFrame
camera.CameraType = Enum.CameraType.Scriptable
sample("camera", function(t)
	camera.CFrame = CFrame.new(cf.Position) * CFrame.Angles(0, t * 1.2, 0) * CFrame.new(0, 0, 0)
end)
camera.CameraType = kind
local character = Players.LocalPlayer.Character
local humanoid = character and character:FindFirstChildOfClass("Humanoid")
if humanoid then
	sample("walk", function(t)
		humanoid:Move(Vector3.new(math.cos(t * 0.6), 0, math.sin(t * 0.6)))
	end)
	humanoid:Move(Vector3.zero)
end

-- Frame cost while something happens in a running Play, CLIENT datamodel (Studio MCP execute_luau). Moves nothing: set
-- NAME and SECONDS, start it, and do the scene meanwhile (a fight, a boss, a walk). Prints "[watch]" lines: frames,
-- physics, drawing, network, memory. Read only.
local RunService = game:GetService("RunService")
local Stats = game:GetService("Stats") :: any
local NAME, SECONDS = "scene", 30

local function read(key: string): number
	local ok, value = pcall(function()
		return Stats[key]
	end)
	return if ok and type(value) == "number" then value else 0
end

local KEYS = {
	"HeartbeatTimeMs",
	"PhysicsStepTimeMs",
	"RenderCPUFrameTime",
	"RenderGPUFrameTime",
	"SceneDrawcallCount",
	"SceneTriangleCount",
	"ShadowsTriangleCount",
	"UI2DDrawcallCount",
	"DataReceiveKbps",
	"DataSendKbps",
	"PhysicsReceiveKbps",
	"PhysicsSendKbps",
	"MovingPrimitivesCount",
	"ContactsCount",
}
local sums: { [string]: number }, tops: { [string]: number } = {}, {}
local frames, t = {}, 0
local instances, memory = read("InstanceCount"), Stats:GetTotalMemoryUsageMb()
while t < SECONDS do
	local dt = RunService.RenderStepped:Wait()
	t += dt
	table.insert(frames, dt * 1000)
	for _, key in KEYS do
		local v = read(key)
		sums[key] = (sums[key] or 0) + v
		tops[key] = math.max(tops[key] or 0, v)
	end
end
table.sort(frames)
local n = #frames
local over50, over100 = 0, 0
for _, ms in frames do
	over50 += if ms > 50 then 1 else 0
	over100 += if ms > 100 then 1 else 0
end
local function p(q: number): number
	return frames[math.clamp(math.ceil(n * q), 1, n)]
end
print(
	string.format(
		"[watch] %s: %.0f s, %d frames, p50 %.1f p95 %.1f p99 %.1f max %.1f ms, over 50 ms %d, over 100 ms %d",
		NAME,
		t,
		n,
		p(0.5),
		p(0.95),
		p(0.99),
		frames[n],
		over50,
		over100
	)
)
for _, key in KEYS do
	print(string.format("[watch] %s:   %-22s avg %.3f  top %.3f", NAME, key, sums[key] / n, tops[key]))
end
print(
	string.format(
		"[watch] %s:   instances %d -> %d, memory %.0f -> %.0f MB",
		NAME,
		instances,
		read("InstanceCount"),
		memory,
		Stats:GetTotalMemoryUsageMb()
	)
)

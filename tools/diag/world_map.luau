-- The world map without mouse or keyboard, CLIENT datamodel of a running Play as an admin (Studio MCP execute_luau): opens
-- it through Players.LocalPlayer.UiCall at each of VIEWS (a screenshot fits in HOLD seconds), prints which pictures are
-- loaded and the frame times, then drags the view over the Meadows. PHONE = the touch layout. "[worldmap]" lines.
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local PHONE = false
local HOLD = 6
-- name, world x, world z, zoom step (0 the whole world, 1 far - 4 near)
local VIEWS: { { any } } = {
	{ "world", 650, -770, 0 },
	{ "far", 650, -770, 1 },
	{ "city", 0, 0, 2 },
	{ "city near", 0, 0, 4 },
	{ "meadows", 1608, 0, 3 },
	{ "duskwood", -400, -1952, 3 },
	{ "ashen", 1700, -2100, 3 },
	{ "frostpeak", 600, -4252, 3 },
	{ "coast", -200, 2952, 3 },
}

local player = Players.LocalPlayer
local gui = (player :: any).PlayerGui
local call = player:FindFirstChild("UiCall") :: BindableFunction
assert(call, "no UiCall: the player is not an admin")
local function ui(line: string): any
	local result = HttpService:JSONDecode(call:Invoke(line))
	assert(result.ok, `{line}: {result.error}`)
	return result
end
local function sample(seconds: number, each: ((t: number) -> ())?): string
	local worst, sum, n, t = 0, 0, 0, 0
	while t < seconds do
		local dt = RunService.RenderStepped:Wait()
		t += dt
		worst = math.max(worst, dt * 1000)
		sum += dt * 1000
		n += 1
		if each then
			each(t)
		end
	end
	return string.format("%.1f ms a frame, worst %.0f", sum / n, worst)
end
local function pictures(): string
	local out = {}
	for _, entry in gui:GetDescendants() do
		local name = entry.Name
		if
			entry:IsA("ImageLabel")
			and entry.Visible
			and (name == "Overview" or name == "City" or name:match("^Tile%d+$"))
		then
			table.insert(out, name .. (if entry.IsLoaded then "" else " NOT LOADED"))
		end
	end
	return if #out > 0 then table.concat(out, ", ") else "NONE (the drawn fallback?)"
end

ui("close")
ui(if PHONE then "touch on" else "touch off")
print("[worldmap] closed:", sample(3))
for _, v in VIEWS do
	ui(`map {v[2]},{v[3]} {v[4]}`)
	local first = sample(1)
	print(`[worldmap] {v[1]}: opening {first}; standing {sample(HOLD)}; {pictures()}`)
end
print(
	"[worldmap] dragged:",
	sample(5, function(t)
		ui(`map {math.floor(400 + t * 400)},0 3`)
	end)
)
ui("close")
ui("touch off")
print("[worldmap] done")

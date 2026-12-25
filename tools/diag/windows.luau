-- What each window costs, CLIENT datamodel of a running Play as an admin (Studio MCP execute_luau): opens every window
-- WindowManager knows (or ONLY these) through Players.LocalPlayer.UiCall, measures the opening and a second of it standing
-- open, closes it, and counts the interface instances left behind. Opens it TWICE, so what is kept once on purpose (a
-- cache) shows apart from a leak. Prints "[window]" lines. Presses nothing in the windows.
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ONLY: { string } = {}

local player = Players.LocalPlayer
local gui = (player :: any).PlayerGui
local call = player:FindFirstChild("UiCall") :: BindableFunction
assert(call, "no UiCall: the player is not an admin")
local function ui(line: string): any
	return HttpService:JSONDecode(call:Invoke(line))
end
local function sample(seconds: number): (number, number)
	local worst, sum, n, t = 0, 0, 0, 0
	while t < seconds do
		local dt = RunService.RenderStepped:Wait()
		t += dt
		worst = math.max(worst, dt * 1000)
		sum += dt * 1000
		n += 1
	end
	return sum / n, worst
end

local base = sample(3)
print(string.format("[window] no window: %.1f ms a frame, %d interface instances", base, #gui:GetDescendants()))
local ids = if #ONLY > 0 then ONLY else ui("list").windows
table.sort(ids)
for _, id in ids do
	local out = {}
	for round = 1, 2 do
		local before = #gui:GetDescendants()
		local started = os.clock()
		local result = ui(`open {id}`)
		local build = (os.clock() - started) * 1000
		if not result.ok then
			table.insert(out, `round {round}: {result.error}`)
			break
		end
		local _, worst = sample(0.7)
		local open = #gui:GetDescendants() - before
		local steady = sample(1)
		ui(`close {id}`)
		sample(0.7)
		table.insert(
			out,
			string.format(
				"open %.0f ms, worst frame %.0f, then %.1f ms, +%d instances, left %d",
				build,
				worst,
				steady,
				open,
				#gui:GetDescendants() - before
			)
		)
	end
	print(string.format("[window] %-18s %s", id, table.concat(out, " || ")))
end

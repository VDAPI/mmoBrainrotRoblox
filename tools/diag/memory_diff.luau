-- What grows while playing: memory per category and instances per class and per container, in a running Play. Run it on
-- the CLIENT and on the SERVER datamodel (Studio MCP execute_luau), first with LABEL = "start", then after each step.
-- Every run prints "[memory]" lines with the change since "start"; "start" is kept in an attribute of Workspace of the
-- running Play and goes with it. Nothing else changes.
local HttpService = game:GetService("HttpService")
local RunService = game:GetService("RunService")
local Stats = game:GetService("Stats")
local LABEL, SHOWN = "start", 15
assert(RunService:IsRunning(), "only in a running Play")

local side = if RunService:IsServer() then "server" else "client"
local key = `VaelMemory_{side}`
local ROOTS = { "Workspace", "ReplicatedStorage", "ServerStorage", "Players", "Lighting", "SoundService", "StarterGui" }

local now: { [string]: { [string]: number } } = { mb = {}, class = {}, place = {} }
now.mb.TOTAL = Stats:GetTotalMemoryUsageMb()
for _, tag in Enum.DeveloperMemoryTag:GetEnumItems() do
	now.mb[tag.Name] = Stats:GetMemoryUsageMbForTag(tag)
end
now.mb.LuaThisContext = gcinfo() / 1024
local seen = 0
for _, name in ROOTS do
	local root = game:FindFirstChild(name)
	if not root then
		continue
	end
	for _, child in root:GetChildren() do
		local n = 0
		-- one level deeper for Workspace and Players: a leak shows as one folder growing
		local list = child:GetDescendants()
		for _, d in list do
			now.class[d.ClassName] = (now.class[d.ClassName] or 0) + 1
			n += 1
			seen += 1
			if seen % 20000 == 0 then
				task.wait()
			end
		end
		local place = `{name}.{child.Name}`
		now.place[place] = (now.place[place] or 0) + n + 1
	end
end
now.class.ALL = seen

local old = workspace:GetAttribute(key)
local start = if LABEL ~= "start" and type(old) == "string" then HttpService:JSONDecode(old) else nil
if not start then
	-- only what is worth comparing (an attribute holds a limited text)
	local keep = { mb = now.mb, class = {}, place = {} }
	for _, group in { "class", "place" } do
		for name, n in now[group] do
			if n >= 20 then
				keep[group][name] = n
			end
		end
	end
	workspace:SetAttribute(key, HttpService:JSONEncode(keep))
end
for _, group in { "mb", "class", "place" } do
	local rows = {}
	for name, n in now[group] do
		local was = if start then start[group][name] or 0 else 0
		table.insert(rows, { name = name, n = n, d = n - was })
	end
	table.sort(rows, function(a, b)
		return a.d > b.d
	end)
	for i = 1, math.min(SHOWN, #rows) do
		local row = rows[i]
		print(
			string.format(
				"[memory] %s %s %-5s %-44s %10.1f  %s",
				side,
				LABEL,
				group,
				row.name,
				row.n,
				if start then string.format("%+.1f since start", row.d) else ""
			)
		)
	end
end

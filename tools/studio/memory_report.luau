--!strict
-- Studio helper (2026-12-24): where the memory goes. Run in Play, once in the client's and once in the server's data
-- model, with the character standing in the city for a minute. Prints the total, the categories over 20 MB and the
-- instances by class.

local Stats = game:GetService("Stats")
local Workspace = game:GetService("Workspace")

local rows: { { name: string, mb: number } } = {}
for _, tag in Enum.DeveloperMemoryTag:GetEnumItems() do
	local mb = Stats:GetMemoryUsageMbForTag(tag :: Enum.DeveloperMemoryTag)
	if mb >= 20 then
		table.insert(rows, { name = tag.Name, mb = mb })
	end
end
table.sort(rows, function(a, b)
	return a.mb > b.mb
end)
local out = { string.format("total %.0f MB", Stats:GetTotalMemoryUsageMb()) }
for _, row in rows do
	table.insert(out, string.format("%-24s %6.0f", row.name, row.mb))
end
local classes: { [string]: number } = {}
for _, d in Workspace:GetDescendants() do
	classes[d.ClassName] = (classes[d.ClassName] or 0) + 1
end
local list: { { name: string, n: number } } = {}
for name, n in classes do
	table.insert(list, { name = name, n = n })
end
table.sort(list, function(a, b)
	return a.n > b.n
end)
for i = 1, math.min(12, #list) do
	table.insert(out, string.format("%-24s %6d", list[i].name, list[i].n))
end
print(table.concat(out, "\n"))

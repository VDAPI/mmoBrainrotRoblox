-- Living monsters by hunting ground and kind, SERVER datamodel in Play (Studio MCP execute_luau). Read only.
-- Groups live only within Config.MonsterBudget.wakeRadius (300 studs) of a player, so stand in the ground's middle and
-- wait about half a minute first. "(none)" = the loose herds between the grounds (Data/Wilds), which have no AreaId.
local folder = workspace:FindFirstChild("Monsters")
local counts = {}
for _, model in if folder then folder:GetChildren() else {} do
	if model:GetAttribute("MonsterId") then
		local area = model:GetAttribute("AreaId") or "(none)"
		local kind = `{model:GetAttribute("MonsterId")} {model:GetAttribute("Variant")}`
		counts[area] = counts[area] or {}
		counts[area][kind] = (counts[area][kind] or 0) + 1
	end
end
local lines = {}
for area, kinds in counts do
	local list = {}
	for kind, n in kinds do
		table.insert(list, `{kind} {n}`)
	end
	table.sort(list)
	table.insert(lines, `[ground] {area}: {table.concat(list, ", ")}`)
end
table.sort(lines)
print(table.concat(lines, "\n"))

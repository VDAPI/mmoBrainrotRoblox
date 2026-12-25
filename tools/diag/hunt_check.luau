-- Whether Auto Hunt really kills, SERVER datamodel (Studio MCP execute_luau): start the hunt by its button, run this at
-- once. /testmode credits a kill to nobody (CombatService.ResolveKillCredit), so the hunt's own counter stays at 0 and
-- it stops as "stuck" after Config.AutoGrind.stuckSeconds; this counts the hits and deaths themselves. Reads only.
local SECONDS, RANGE = 50, 100
local player = game:GetService("Players"):GetPlayers()[1]
local folder = workspace:WaitForChild("Monsters")
local last: { [Instance]: number } = {}
local dead: { [Instance]: boolean } = {}
local hits, kills, walked = 0, 0, 0
local root = player.Character.HumanoidRootPart
local from = root.Position
local untilAt = os.clock() + SECONDS
while os.clock() < untilAt and root.Parent do
	walked += (root.Position - from).Magnitude
	from = root.Position
	for _, m in folder:GetChildren() do
		local hp = m:GetAttribute("Hp")
		if hp and (m:GetPivot().Position - from).Magnitude < RANGE then
			if last[m] and hp < last[m] then
				hits += 1
			end
			last[m] = hp
			if not dead[m] and (hp <= 0 or m:GetAttribute("Dead")) then
				dead[m] = true
				kills += 1
			end
		end
	end
	task.wait(0.1)
end
print(`[hunt] {SECONDS} s: hits {hits}, dead monsters {kills}, walked {math.floor(walked)} studs`)

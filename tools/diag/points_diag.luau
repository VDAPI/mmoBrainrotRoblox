--!strict
-- Points diag (2026-12-07, owner: "too many skill points, too few passives"): `lune run tools/diag/points_diag.luau`.
-- For every class and weapon pool at levels 10..100 prints the skill points owned (Logic/SkillPoints.pointsAt) against
-- the ranks a player may buy at that level (sum of SkillPoints.cap over the pool's base members, then with the path
-- skills of every direction, actives and passives apart), and the talent points (Logic/Paths.pointsAt) against the
-- node ranks open at that level (normal rows whole, a choice row one node, one capstone and its upgrade per class).
-- "fill" = points / available: the share of what is open that a player can fill (target 0.55-0.65 at 100, < 1
-- everywhere).

local Paths = require("../../src/shared/Logic/Paths")
local PathsData = require("../../src/shared/Data/Paths")
local SkillData = require("../../src/shared/Data/Skills")
local SkillPoints = require("../../src/shared/Logic/SkillPoints")
local SkillPools = require("../../src/shared/Logic/SkillPools")

local CLASSES = { "Warrior", "Hunter", "Mage", "Cleric" }
local LEVELS = { 10, 20, 30, 40, 50, 60, 70, 80, 90, 100 }

local function fmt(n: number): string
	return string.format("%.2f", n)
end

local function poolAvail(classId: string, poolId: string, L: number): (number, number, number, number)
	local active, passive, pathActive, pathPassive = 0, 0, 0, 0
	for _, id in SkillPools.members(classId, poolId) do
		local def = SkillData.get(id) :: any
		local cap = SkillPoints.cap(def, L)
		if def.path ~= nil then
			if def.type == "passive" then
				pathPassive += cap
			else
				pathActive += cap
			end
		elseif def.type == "passive" then
			passive += cap
		else
			active += cap
		end
	end
	return active, passive, pathActive, pathPassive
end

local function talentAvail(classId: string, L: number): number
	local rows = Paths.rowsFor(classId)
	local total, bestCap = 0, 0
	for _, path in PathsData.byClass[classId] or {} do
		local cap = 0
		for i, row in path.rows do
			local info = rows[i]
			if info.level <= L then
				if info.kind == "choice" then
					local best = 0
					for _, node in row.nodes do
						best = math.max(best, node.maxRank)
					end
					total += best
				elseif info.kind == "capstone" or info.kind == "upgrade" then
					for _, node in row.nodes do
						cap += node.maxRank
					end
				else
					for _, node in row.nodes do
						total += node.maxRank
					end
				end
			end
		end
		bestCap = math.max(bestCap, cap)
	end
	return total + bestCap
end

print("Skill points per pool: pts | base act+pas = avail (fill) | + path skills = avail (fill)")
for _, classId in CLASSES do
	for _, poolId in SkillPools.ids(classId) do
		print(`\n{classId} / {poolId}`)
		print("  L   pts | act pas base fill | pathAct pathPas all fill")
		for _, L in LEVELS do
			local pts = SkillPoints.pointsAt(L)
			local a, p, pa, pp = poolAvail(classId, poolId, L)
			local base = a + p
			local all = base + pa + pp
			print(
				string.format(
					"  %3d %3d | %3d %3d %4d %s | %3d %3d %4d %s",
					L,
					pts,
					a,
					p,
					base,
					fmt(pts / math.max(1, base)),
					pa,
					pp,
					all,
					fmt(pts / math.max(1, all))
				)
			)
		end
	end
end

print("\nTalent points (directions): pts / node ranks open (fill)")
for _, classId in CLASSES do
	local line = `{classId}:`
	for _, L in LEVELS do
		local pts = Paths.pointsAt(L)
		local avail = talentAvail(classId, L)
		line ..= ` {L}:{pts}/{avail}={fmt(pts / math.max(1, avail))}`
	end
	print(line)
end

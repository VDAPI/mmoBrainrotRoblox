--!strict
-- S6 density (PLAN §11): what the monster budget costs and needs, measured in Lune (no Roblox). `lune run
-- tools/diag/monster_budget.luau`: the groups the server runs (Logic/SpawnerPlan), the monsters they can hold, the
-- monsters within the wake radius of N players spread over the hunting grounds (the cap's demand), and the time of one
-- budget pass (Logic/MonsterBudget.plan) per player count. Notes in docs/DECYZJE.md (S6 budżet potworów).

local AreaProfiles = require("../../src/shared/Data/AreaProfiles")
local AreaSpawns = require("../../src/shared/Logic/AreaSpawns")
local Combat = require("../../src/shared/Data/Combat")
local Config = require("../../src/shared/Config")
local MonsterBudget = require("../../src/shared/Logic/MonsterBudget")
local Rng = require("../../src/shared/Logic/Rng")
local SpawnerPlan = require("../../src/shared/Logic/SpawnerPlan")
local Spawns = require("../../src/shared/Data/Spawns")

local rules = Config.MonsterBudget :: any
local t0 = os.clock()
local plan = SpawnerPlan.all(Spawns.byMap)
print(string.format("plan: %d groups in %.2f s", #plan, os.clock() - t0))

-- the members one spawn brings on average (the same branches as SpawnerPlan's maxSize)
local function mean(weights: { [number]: number }): number
	local s, w = 0, 0
	for k, v in weights do
		s += k * v
		w += v
	end
	return if w > 0 then s / w else 1
end
local function meanSize(e: SpawnerPlan.Entry): number
	local data = e.data
	local n = data.count
	if data.variant == "normal" and data.lair == nil then
		if data.herd and e.herdRoute then
			n = (data.herd.size[1] + (data.herd.size[2] or data.herd.size[1])) / 2
		elseif e.patrol and e.area and e.area.packs then
			n = (e.area.packs.size[1] + e.area.packs.size[2]) / 2
		elseif e.pack then
			n = (e.pack.size.min + e.pack.size.max) / 2
		elseif e.area then
			local profile = AreaProfiles.get(e.area.profile)
			n = mean(data.sizes or if profile then profile.sizeWeights else AreaSpawns.GROUP_SIZE_WEIGHTS)
		elseif e.cave then
			n = mean(AreaSpawns.GROUP_SIZE_WEIGHTS)
		end
	end
	if e.leader then
		n = math.max(n, Combat.packLeader.followers) + 1
	end
	return n
end

local total, average, fields = 0, 0, {}
for _, e in plan do
	total += e.maxSize
	average += meanSize(e)
	if e.variant == "normal" then
		table.insert(fields, e)
	end
end
print(
	string.format(
		"all groups full: most %d, on average %d monsters (cap %d)",
		total,
		math.floor(average),
		Config.MaxActiveMonsters
	)
)

-- the monsters (most per group) within wakeRadius of a player at each normal group, p50 / p90 / max
local function ring(R: number)
	local sums = {}
	for _, a in fields do
		local s = 0
		for _, b in plan do
			local dx, dz = a.origin.x - b.origin.x, a.origin.z - b.origin.z
			if dx * dx + dz * dz <= R * R and math.abs(a.origin.y - b.origin.y) < rules.maxRise then
				s += b.maxSize
			end
		end
		table.insert(sums, s)
	end
	table.sort(sums)
	return sums[#sums // 2], sums[math.floor(#sums * 0.9)], sums[#sums]
end
for _, R in { 160, 200, rules.wakeRadius, rules.keepRadius } do
	local p50, p90, top = ring(R)
	print(string.format("one player, ring %d: p50 %d  p90 %d  max %d monsters", R, p50, p90, top))
end

-- N players at random normal groups (spread over every map and cave): the monsters the awake rings want
local rng = Rng.new(6)
for _, n in { 5, 10, 15, 20, 30, 50 } do
	local demands, means = {}, {}
	for _ = 1, 40 do
		local players = {}
		for _ = 1, n do
			local e = fields[rng:int(1, #fields)]
			table.insert(
				players,
				{ x = e.origin.x + rng:float(-40, 40), y = e.origin.y, z = e.origin.z + rng:float(-40, 40) }
			)
		end
		local s, m = 0, 0
		for _, e in plan do
			local d = MonsterBudget.nearest(e.origin.x, e.origin.y, e.origin.z, players, rules.maxRise)
			if d <= rules.wakeRadius then
				s += e.maxSize
				m += meanSize(e)
			end
		end
		table.insert(demands, s)
		table.insert(means, m)
	end
	table.sort(demands)
	table.sort(means)
	print(
		string.format(
			"%2d players spread: rings want p50 %d (on average %d)  p90 %d (on average %d) monsters",
			n,
			demands[20],
			math.floor(means[20]),
			demands[36],
			math.floor(means[36])
		)
	)
end

-- one budget pass (every group, N players), averaged over 50 passes
for _, n in { 1, 10, 25, 50 } do
	local players = {}
	for _ = 1, n do
		local e = fields[rng:int(1, #fields)]
		table.insert(players, { x = e.origin.x, y = e.origin.y, z = e.origin.z })
	end
	local groups = {}
	for _, e in plan do
		table.insert(groups, {
			x = e.origin.x,
			y = e.origin.y,
			z = e.origin.z,
			cost = e.maxSize,
			alive = 0,
			busy = false,
			awake = false,
			asleep = 0,
		})
	end
	local began = os.clock()
	for _ = 1, 50 do
		MonsterBudget.plan(groups, players, rules, Config.MaxActiveMonsters, 0)
	end
	print(string.format("budget pass, %2d players: %.3f ms", n, (os.clock() - began) / 50 * 1000))
end

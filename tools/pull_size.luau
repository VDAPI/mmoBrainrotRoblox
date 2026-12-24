--!strict
-- How many monsters one hit brings on every hunting ground: `lune run tools/pull_size.luau [map] [rounds]`. The groups
-- the server runs (Logic/SpawnerPlan) take their places the server's way (Logic/SpawnPlaces: seats, crowds, `apart`)
-- `rounds` times, then every standing group is hit once with the player on its ground (SpawnPlaces.pull). A line per
-- ground: groups, members (mean), the largest single group, the largest and the mean pull, and what walks there and may
-- meet a standing group on its way (its size alone). `*`: the group that stays larger than Combat.pullLimit.

local process = require("@lune/process")

local Areas = require("../src/shared/Data/Areas")
local PullModel = require("./PullModel")
local SpawnerPlan = require("../src/shared/Logic/SpawnerPlan")

local rounds = tonumber(process.args[2] or process.args[1]) or 10
local only = if process.args[1] and not tonumber(process.args[1]) then process.args[1] else nil

print("ground | levels limit | groups members | largest group | pull max mean | walking packs")
for mapId, def in Areas.byMap do
	if only and only ~= mapId then
		continue
	end
	local result = PullModel.run(mapId, rounds)
	for _, area in (def :: any).areas do
		local r = result[area.id]
		local limit = SpawnerPlan.limit(area)
		print(
			string.format(
				"%-24s %3d-%-3d %d | %2d %5.1f | %d%s | %d %.1f | %s%s",
				area.id,
				area.lv[1],
				area.lv[2],
				limit,
				r.groups,
				r.members,
				r.largest,
				if r.largest > limit then "*" else "",
				r.most,
				r.sum / math.max(1, r.hits),
				if #r.walking > 0 then table.concat(r.walking, ",") else "-",
				if r.failed > 0 then ` | no place {r.failed}` else ""
			)
		)
	end
	local others = {}
	for _, e in PullModel.plan(mapId) do
		if not e.area and e.variant == "normal" and not e.data.lair and e.maxSize > 4 and not e.data.herd then
			table.insert(others, `{e.data.id} {e.maxSize} (level {e.data.level.min}-{e.data.level.max})`)
		end
	end
	if #others > 0 then
		print(`  whole outside the grounds: {table.concat(others, ", ")}`)
	end
end

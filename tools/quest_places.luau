--!strict
-- Q-otwarty-swiat (2026-12-16): the named quest places (Data/QuestPlaces, Logic/QuestPlace) before the open world
-- (docs/zespol/swiat/PLAN.md). `lune run tools/quest_places.luau`:
--   1. every quest point of the story, side and boss quests still on bare x / z (a reach / escort / encounter
--      objective, an escort's `via`, a dialogue hint, a companion's `from`, a side quest's `where`) — each should have
--      a place in Data/QuestPlaces and an `at` / `route` / `fromAt` in the data;
--   2. every `at` / `route` / `fromAt` that does not resolve, and places nobody uses;
--   3. the quest anchors of Data/Areas standing on bare x / z (not built from a site): the open-world thread moves
--      them in each land's rebuild (audit questy/R01/otwarty-swiat.md, proposal 2), so they are listed, not failed.
-- Exit code 1 when (1) or (2) finds anything. `lune run tools/quest_places.luau list` prints every place resolved.

local fs = require("@lune/fs")
local process = require("@lune/process")

local Areas = require("../src/shared/Data/Areas")
local QuestPlace = require("../src/shared/Logic/QuestPlace")
local QuestPlaces = require("../src/shared/Data/QuestPlaces")
local Quests = require("../src/shared/Data/Quests")

local function fmt(n: number?): string
	return if n then string.format("%.1f", n) else "-"
end

if process.args[1] == "list" then
	for _, id in QuestPlace.ids() do
		local place = QuestPlaces[id]
		if place.path then
			print(string.format("%-34s %-10s route, %d points", id, place.map, #place.path))
		else
			local p = QuestPlace.get(id)
			local base = place.site or place.spot or place.town or place.anchor or place.cave or "x/z"
			print(string.format("%-34s %-10s %8s %8s  (%s)", id, place.map, fmt(p and p.x), fmt(p and p.z), base))
		end
	end
	process.exit(0)
end

local bare: { string } = {}
local broken: { string } = {}
local used: { [string]: boolean } = {}

local function useId(questId: string, what: string, id: string?, isRoute: boolean)
	if not id then
		return
	end
	used[id] = true
	local ok = if isRoute then QuestPlace.path(id) ~= nil else QuestPlace.get(id) ~= nil
	if not ok then
		table.insert(broken, `{questId} {what}: {id}`)
	end
end

local function walk(quest: any)
	for i, o in quest.objectives do
		useId(quest.id, `objective {i}`, o.at, false)
		useId(quest.id, `objective {i} route`, o.route, true)
		if o.x and o.z and not o.at then
			table.insert(bare, `{quest.id} objective {i} ({o.type}) {o.map} {fmt(o.x)} {fmt(o.z)}`)
		end
		if o.via and not o.route then
			table.insert(bare, `{quest.id} objective {i} via ({#o.via} points)`)
		end
	end
	local page = quest.choices
	for _, option in (if page then page.options else {}) do
		local e = option.effect
		if e and e.kind == "hint" then
			useId(quest.id, `hint {option.id}`, e.at, false)
			if not e.at then
				table.insert(bare, `{quest.id} hint {option.id} {e.map} {fmt(e.x)} {fmt(e.z)}`)
			end
		end
	end
	local companion = quest.companion
	if companion then
		useId(quest.id, "companion from", companion.fromAt, false)
		if companion.from and not companion.fromAt then
			table.insert(
				bare,
				`{quest.id} companion from {companion.map} {fmt(companion.from.x)} {fmt(companion.from.z)}`
			)
		end
	end
	local where = quest.where
	if where then
		useId(quest.id, "where", where.at, false)
		if where.x and not where.at then
			table.insert(bare, `{quest.id} where {where.map} {fmt(where.x)} {fmt(where.z)}`)
		end
	end
end

for _, quest in Quests.Main.list do
	walk(quest)
end
for _, quest in Quests.npcList do
	walk(quest)
end

-- Anchors of Data/Areas on bare x / z: the source line of the anchor builds it from a site (anchor(...), atSite,
-- SITES.<name>) or not.
local looseAnchors: { string } = {}
local anchorCount = 0
for mapId, data in Areas.byMap do
	local source = fs.readFile(`src/shared/Data/Areas/{mapId}.luau`)
	local lines = string.split(source, "\n")
	for _, anchor in data.questAnchors or {} do
		anchorCount += 1
		local line = ""
		for _, l in lines do
			if string.find(l, `"{anchor.id}"`, 1, true) then
				line = l
				break
			end
		end
		local fromSite = string.find(line, "anchor(", 1, true)
			or string.find(line, "SITES", 1, true)
			or string.find(line, "atSite", 1, true)
		if not fromSite then
			table.insert(looseAnchors, `{mapId}.{anchor.id} {fmt(anchor.x)} {fmt(anchor.z)}`)
		end
	end
end
table.sort(looseAnchors)

local unused: { string } = {}
for _, id in QuestPlace.ids() do
	if not used[id] then
		table.insert(unused, id)
	end
end

print(`Quest places: {#QuestPlace.ids()} in Data/QuestPlaces`)
print(`\nQuest points on bare x/z (need a place): {#bare}`)
for _, line in bare do
	print("  " .. line)
end
print(`\nUnresolved place ids: {#broken}`)
for _, line in broken do
	print("  " .. line)
end
print(`\nPlaces nobody uses: {#unused}`)
for _, id in unused do
	print("  " .. id)
end
print(`\nQuest anchors on bare x/z in Data/Areas (moved by the open-world thread): {#looseAnchors} of {anchorCount}`)
for _, line in looseAnchors do
	print("  " .. line)
end

if #bare > 0 or #broken > 0 then
	process.exit(1)
end

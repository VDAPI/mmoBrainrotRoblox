--!strict
-- 2026-12-24 (owner: the built places must be real seats of quests, with room to move and to fight): how much room every
-- quest place of the five open maps has (the city and the caves left out).
--   lune run tools/quest_room.luau [map ...] [only=<place id part>] [all] [md] [draw] [at=<map>,<x>,<z> ...]
-- The places, map-relative: every quest anchor (Data/Areas), every named place (Data/QuestPlaces), every NPC a quest is
-- taken from, handed in to or carried to, the points of the encounters (a mini-boss at an area's landmark, the ambushes
-- of the escorts). The geometry is measured by tools/world_audit.luau `rooms=` (its ground, solids and standing floors,
-- one stud), a process a map:
--   r      the largest free circle (its rim blocks nothing: floors joined by steps of at most 1.6) whose middle lies
--          within 20 studs of the place, on the floor joined to it; measured up to 24,
--   close  the same with the middle within 8 studs: how it feels at the thing itself,
--   road   how a player gets there from the nearest road: walked, wade (deep water on the way), jump, none,
--   camp   the place lies in the plaza or the elite's circle of a monster camp (Data/WorldModels): never for an NPC.
-- Targets: 8 where the player talks, uses or picks up something; 16 where something fights (packLeader, defend, track's
-- last trace, mechanic, miniboss, an ambush). Prints the places below target (`all`: every one), `md` as the table of
-- docs/zespol/swiat/MIEJSCA-MISJI.md, `draw` adds the surroundings of each printed place (north up, a sign every 2 studs:
-- `.` the measured floor, a number its height over the place in twos of studs, `-` below it, `,` a floor not joined, `#`
-- solid, `~` water, `+` the place, `o` the circle's middle). `at=` measures bare points instead, to try a new place. For one place's surroundings: tools/world_audit.luau <map> at=<world x>,<z>.

local process = require("@lune/process")
local fs = require("@lune/fs")
local serde = require("@lune/serde")

local Areas = require("../src/shared/Data/Areas")
local Npcs = require("../src/shared/Data/Npcs")
local QuestPlace = require("../src/shared/Logic/QuestPlace")
local QuestPlaces = require("../src/shared/Data/QuestPlaces")
local QuestSpawns = require("../src/shared/Logic/QuestSpawns")
local Quests = require("../src/shared/Data/Quests")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldModels = require("../src/shared/Logic/WorldModels")

local TALK, FIGHT = 8, 16
local MAPS = { "meadows", "duskwood", "ashen", "frostpeak", "coast" }

local only: string? = nil
local all, md, draw = false, false, false
local tried: { { map: string, x: number, z: number } } = {}
local maps: { string } = {}
for _, arg in process.args do
	only = string.match(arg, "^only=(.+)$") or only
	all = all or arg == "all"
	md = md or arg == "md"
	draw = draw or arg == "draw"
	local atMap, atX, atZ = string.match(arg, "^at=(%a+),([%-%d%.]+),([%-%d%.]+)$")
	if atMap and atX and atZ then
		all = true
		table.insert(tried, { map = atMap, x = tonumber(atX) :: number, z = tonumber(atZ) :: number })
	end
	if table.find(MAPS, arg) then
		table.insert(maps, arg)
	end
end
if #maps == 0 then
	maps = MAPS
end

type Place = { id: string, kind: string, map: string, x: number, z: number, fight: boolean, quests: { string } }
type Found = {
	r: number,
	close: number,
	x: number,
	z: number,
	road: string,
	inside: string?,
	walls: { string },
	drawn: { string },
}
local places: { Place } = {}
local byKey: { [string]: Place } = {}

local function add(kind: string, id: string, map: string, x: number, z: number): Place
	local key = `{map}/{kind}/{id}`
	local place = byKey[key]
	if not place then
		place = { id = id, kind = kind, map = map, x = x, z = z, fight = false, quests = {} }
		byKey[key] = place
		table.insert(places, place)
	end
	return place
end
local function used(place: Place?, quest: string, fight: boolean?)
	if place then
		place.fight = place.fight or fight == true
		if not table.find(place.quests, quest) then
			table.insert(place.quests, quest)
		end
	end
end

for _, map in MAPS do
	for _, a in Areas.byMap[map].questAnchors or {} do
		add("anchor", a.id, map, a.x, a.z)
	end
end
for _, id in QuestPlace.ids() do
	local p = if QuestPlaces[id].path then nil else QuestPlace.get(id)
	if p and table.find(MAPS, p.map) then
		add("place", id, p.map, p.x, p.z)
	end
end
local function anchorPlace(id: string?): Place?
	local a, map = Areas.anchorById(id or "")
	return if a and map then byKey[`{map}/anchor/{id}`] else nil
end
local function namedPlace(id: string?): Place?
	local def = QuestPlaces[id or ""]
	return if def then byKey[`{def.map}/place/{id}`] else nil
end
local function npcPlace(id: string?, quest: string)
	for _, npc in Npcs.list do
		if npc.id == id and npc.position and table.find(MAPS, npc.map) then
			used(add("npc", npc.id, npc.map, npc.position.x, npc.position.z), quest)
		end
	end
end
local function walk(quest: any)
	npcPlace(quest.giver, quest.id)
	npcPlace(quest.turnIn, quest.id)
	for _, o in quest.objectives do
		npcPlace(o.npc, quest.id)
		used(namedPlace(o.at), quest.id, QuestSpawns.isEncounter(o))
		used(anchorPlace(o.anchor), quest.id, QuestSpawns.isEncounter(o))
		for i, id in o.anchors or {} do
			used(anchorPlace(id), quest.id, o.type == "mechanic" or (o.type == "track" and i == #o.anchors))
		end
		-- a pack comes out ahead of the player, wherever they walk into its area; a mini-boss stands at the landmark
		if QuestSpawns.isEncounter(o) and o.area and not o.at and not QuestSpawns.areaTriggered(o) then
			local p = QuestSpawns.point(o)
			if p and table.find(MAPS, p.map) then
				used(add("landmark", o.area, p.map, p.x, p.z), quest.id, true)
			end
		end
		for _, ambush in o.ambush or {} do
			local at = (o.via or {})[ambush.at]
			if at and o.map then
				used(add("ambush", `{quest.id}_{ambush.at}`, o.map, at.x, at.z), quest.id, true)
			end
		end
	end
	for _, option in if quest.choices then quest.choices.options else {} do
		used(namedPlace(option.effect and option.effect.at), quest.id)
	end
	used(namedPlace(quest.companion and quest.companion.fromAt), quest.id)
	used(namedPlace(quest.where and quest.where.at), quest.id)
end
for _, quest in Quests.Main.list do
	walk(quest)
end
for _, quest in Quests.npcList do
	walk(quest)
end

if #tried > 0 then
	table.clear(places)
	table.clear(byKey)
	for _, p in tried do
		add("point", `{p.x},{p.z}`, p.map, p.x, p.z).fight = true
	end
end

local function campAt(p: Place): string?
	for _, area in Areas.byMap[p.map].areas do
		local camp = WorldModels.camp(area.id)
		for _, q in if camp then camp.plazas else {} do
			if (p.x - q[1]) ^ 2 + (p.z - q[2]) ^ 2 < q[3] * q[3] then
				return area.id
			end
		end
	end
	for _, e in WorldModels.elites(p.map) do
		if (p.x - e.x) ^ 2 + (p.z - e.z) ^ 2 < e.r * e.r then
			return e.area
		end
	end
	return nil
end

local KINDS = { anchor = "kotwica", place = "miejsce", npc = "NPC", landmark = "środek obszaru", ambush = "zasadzka" }
local ROADS = { walk = "pieszo", wade = "w bród / wpław", jump = "skok", none = "brak" }
local total, low, noRoad, inCamp = 0, 0, 0, 0
for _, map in maps do
	local offset = assert(WorldLayout.offset(map, true), map)
	local list: { Place } = {}
	local points = {}
	for _, p in places do
		if p.map == map and (not only or string.find(p.id, only, 1, true)) then
			table.insert(list, p)
			table.insert(points, { x = offset.x + p.x, z = offset.z + p.z })
		end
	end
	if #list == 0 then
		continue
	end
	local file = `{process.env.TMPDIR or "/tmp"}/quest_room_{map}.json`
	fs.writeFile(file, serde.encode("json", points))
	local run =
		process.exec("lune", { "run", "tools/world_audit.luau", map, `rooms={file}`, if draw then "draw" else "" })
	assert(run.ok, run.stderr)
	local results: { Found } = serde.decode("json", fs.readFile(file))
	fs.removeFile(file)
	local rows: { { any } } = {}
	local mapLow = 0
	for i, p in list do
		local f = results[i]
		local target = if p.fight then FIGHT else TALK
		local camp = campAt(p)
		local npcInCamp = p.kind == "npc" and camp ~= nil
		local short = f.r < target
		total += 1
		low += if short then 1 else 0
		mapLow += if short then 1 else 0
		noRoad += if f.road ~= "walk" then 1 else 0
		inCamp += if npcInCamp then 1 else 0
		if all or short or npcInCamp or f.road ~= "walk" or f.inside then
			table.insert(rows, { p, f, target, camp or "", f.r / target })
		end
	end
	table.sort(rows, function(a, b)
		return a[5] < b[5]
	end)
	print(
		if md
			then `\n### {map}: {#list} miejsc, {mapLow} poniżej celu\n`
			else `== {map}: {#list} places, {mapLow} below target`
	)
	if md and #rows > 0 then
		print("| miejsce | co | x, z | cel | r | r przy rzeczy | dojście od drogi | uwagi |")
		print("| --- | --- | --- | --- | --- | --- | --- | --- |")
	end
	for _, row in rows do
		local p: Place, f: Found = row[1], row[2]
		local notes: { string } = {}
		if f.inside then
			table.insert(notes, if md then `w bryle: {f.inside}` else `INSIDE {f.inside}`)
		end
		if row[4] ~= "" then
			table.insert(notes, if md then `plac obozu {row[4]}` else `camp {row[4]}`)
		end
		if f.r < row[3] and #f.walls > 0 then
			table.insert(notes, (if md then "ogranicza: " else "by ") .. table.concat(f.walls, ", "))
		end
		if #p.quests == 0 then
			table.insert(notes, if md then "bez zadania" else "no quest")
		end
		if md then
			print(
				string.format(
					"| `%s` | %s%s | %.0f, %.0f | %d | %.1f | %.1f | %s | %s |",
					p.id,
					(KINDS :: any)[p.kind],
					if p.fight then ", walka" else "",
					p.x,
					p.z,
					row[3],
					f.r,
					f.close,
					(ROADS :: any)[f.road],
					table.concat(notes, "; ")
				)
			)
		else
			print(
				string.format(
					"  %-8s %-34s (%6.1f, %6.1f) target %2d  r %4.1f at (%.0f, %.0f)  close %4.1f  %-4s  %s",
					p.kind,
					p.id,
					p.x,
					p.z,
					row[3],
					f.r,
					f.x - offset.x,
					f.z - offset.z,
					f.close,
					f.road,
					table.concat(notes, "; ")
				)
			)
		end
		for _, line in f.drawn do
			print("    " .. line)
		end
	end
end
if md then
	print(`\nRazem {total} miejsc: {low} poniżej celu, {noRoad} bez suchej drogi pieszo, {inCamp} NPC na placu obozu.`)
else
	print(`{total} places: {low} below target, {noRoad} not walked to from a road, {inCamp} NPCs in a camp's plaza`)
end

--!strict
-- 2026-12-28 (test of levels 1-20): the places a quest step points at that no data names: the nearest free node of a
-- herb, an ore or a fishing spot, the nearest group of an Elite inside its cave, and the pack leader that already came
-- out (it walks off its place). UI/QuestText asks here; Controllers/QuestController looks again once a second while the
-- led step is one of these (QuestAim.moves). 2026-12-29: and every hunt: a living monster of the kind (Logic/HuntSpot).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local AreaAdvice = require(ReplicatedStorage.Shared.Logic.AreaAdvice)
local Areas = require(ReplicatedStorage.Shared.Data.Areas)
local GatherNodes = require(ReplicatedStorage.Shared.Data.GatherNodes)
local GatherSpot = require(ReplicatedStorage.Shared.Logic.GatherSpot)
local HuntSpot = require(ReplicatedStorage.Shared.Logic.HuntSpot)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local QuestPlace = require(ReplicatedStorage.Shared.Logic.QuestPlace)
local QuestSpawns = require(ReplicatedStorage.Shared.Logic.QuestSpawns)
local Quests = require(ReplicatedStorage.Shared.Data.Quests)
local Spawns = require(ReplicatedStorage.Shared.Data.Spawns)
local State = require(script.Parent.State)

type Objective = Quests.Objective
export type Spot = {
	map: string,
	x: number?,
	z: number?,
	npc: string?,
	place: string?,
	live: boolean?,
	via: { { x: number, z: number } }?,
} -- UI/QuestTrack.Target

local QuestAim = {}

local NEAR = 70 -- studs: a group this near without a living monster is dead, the next one leads

-- The character's place on `mapId` (map-relative; far from it on another map).
local function placeOn(mapId: string): (number?, number?)
	local character = Players.LocalPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	local map = Maps.get(mapId)
	if not root or not map then
		return nil, nil
	end
	return root.Position.X - map.offset.x, root.Position.Z - map.offset.z
end

local decoded: { [string]: { text: string, places: { GatherSpot.Place } } } = {}
local function placesOf(kindId: string): { GatherSpot.Place }
	local world = Workspace:FindFirstChild("World")
	local folder = world and world:FindFirstChild("GatherNodes")
	local text = folder and folder:GetAttribute(`Places_{kindId}`)
	if type(text) ~= "string" then
		return {}
	end
	local known = decoded[kindId]
	if known and known.text == text then
		return known.places
	end
	local places = GatherSpot.decode(text)
	decoded[kindId] = { text = text, places = places }
	return places
end

-- The nearest node of a gather / fish step the player did not empty a moment ago.
local function nodeSpot(objective: Objective): Spot?
	local spent = State.Get({ "gatherSpent" })
	local best: Spot?, bestD = nil, math.huge
	for _, kind in GatherNodes.list do
		local wanted = if objective.type == "fish"
			then kind.category == "fishing"
			elseif objective.node then kind.id == objective.node
			else objective.category == nil or kind.category == objective.category
		if wanted then
			for _, place in placesOf(kind.id) do
				local x, z = placeOn(place.map)
				local taken = type(spent) == "table"
					and spent[GatherSpot.key(place.map, kind.id, place.x, place.z)] ~= nil
				if x and z and not taken then
					local d = (place.x - x) ^ 2 + (place.z - z) ^ 2
					if d < bestD then
						best, bestD = { map = place.map, x = place.x, z = place.z }, d
					end
				end
			end
		end
	end
	return best
end

-- Whether `variant` counts for the objective (as Logic/QuestLogic.amount).
local function counts(objective: Objective, variant: string): boolean
	local wanted = objective.variant
	if wanted == "elite" then
		return variant ~= "normal"
	end
	return wanted == nil or wanted == variant
end

-- The living monsters `test` takes: the nearest one's model.
local function living(test: (model: Instance) -> boolean): Model?
	local folder = Workspace:FindFirstChild("Monsters")
	local character = Players.LocalPlayer.Character
	if not folder or not character then
		return nil
	end
	local from = character:GetPivot().Position
	local best: Model?, bestD = nil, math.huge
	for _, model in folder:GetChildren() do
		if model:IsA("Model") and model:GetAttribute("Dead") ~= true and test(model) then
			local d = (model:GetPivot().Position - from).Magnitude
			if d < bestD then
				best, bestD = model, d
			end
		end
	end
	return best
end

local function spotOf(model: Model, mapId: string): Spot?
	local map = Maps.get(mapId)
	local at = model:GetPivot().Position
	return if map then { map = map.id, x = at.X - map.offset.x, z = at.Z - map.offset.z } else nil
end

-- A hunt on the ground `area` of `mapId`: a living monster of the kind (any kind when nil) near enough to be streamed in,
-- kept until another is much nearer; else where the kind is at home there, else the ground's middle.
local hunted: { [string]: string } = {} -- per ground and kind: the monster led to
local huntIds: { [Instance]: string } = setmetatable({}, { __mode = "k" }) :: any
local huntCount = 0
function QuestAim.hunt(area: Areas.Area, mapId: string, kind: string?): Spot
	local key = `{area.id}|{kind or ""}`
	local folder = Workspace:FindFirstChild("Monsters")
	local character = Players.LocalPlayer.Character
	if folder and character and State.Get({ "character", "location", "map" }) == mapId then
		local from = character:GetPivot().Position
		local candidates: { HuntSpot.Candidate } = {}
		local byId: { [string]: Model } = {}
		for _, model in folder:GetChildren() do
			if
				model:IsA("Model")
				and model:GetAttribute("Dead") ~= true
				and model:GetAttribute("AreaId") == area.id
				and (kind == nil or model:GetAttribute("MonsterId") == kind)
			then
				local id = huntIds[model]
				if not id then
					huntCount += 1
					id = tostring(huntCount)
					huntIds[model] = id
				end
				byId[id] = model
				table.insert(candidates, { id = id, distance = (model:GetPivot().Position - from).Magnitude })
			end
		end
		local id = HuntSpot.pick(candidates, hunted[key])
		hunted[key] = id :: string
		local spot = if id then spotOf(byId[id], mapId) else nil
		if spot then
			spot.live = true
			return spot
		end
	end
	local x, z = nil :: number?, nil :: number?
	if kind then
		x, z = HuntSpot.seat(mapId, area.id, kind)
	end
	if not x or not z then
		x, z = AreaAdvice.centre(area)
	end
	return { map = mapId, x = x, z = z }
end

-- A step to kill `objective.monster` in the cave `caveId`: its portal from outside, inside the nearest group of it.
function QuestAim.cave(caveId: string, objective: Objective): Spot?
	if State.Get({ "character", "location", "map" }) ~= caveId then
		local door = QuestPlace.door(caveId)
		return if door then { map = door.map, x = door.x, z = door.z } else nil
	end
	local x, z = placeOn(caveId)
	local best: Spot?, bestD = nil, math.huge
	local spawners: { Spawns.Spawner } = Spawns.byMap[caveId] or {}
	for _, spawner in spawners do
		local members: { string } = spawner.members or { spawner.monster }
		local fits = objective.monster == nil or table.find(members, objective.monster) ~= nil
		if fits and counts(objective, spawner.variant) and x and z then
			local d = math.sqrt((spawner.position.x - x) ^ 2 + (spawner.position.z - z) ^ 2)
			if
				d < NEAR
				and not living(function(model: Instance): boolean
					return model:GetAttribute("GroupId") == spawner.id
				end)
			then
				d += 10000 -- cleared: the others first
			end
			if d < bestD then
				best, bestD = { map = caveId, x = spawner.position.x, z = spawner.position.z }, d
			end
		end
	end
	return best or { map = caveId }
end

-- An Elite without a named place: the cave the player is in when it lives there, else the first cave with it.
function QuestAim.elite(objective: Objective): Spot?
	local kind = objective.monster
	if not kind then
		return nil
	end
	local here = Areas.caves.get(State.Get({ "character", "location", "map" }) or "")
	if here and (table.find(here.elites, kind) or table.find(here.elite2, kind)) then
		return QuestAim.cave(here.id, objective)
	end
	local cave = AreaAdvice.caveFor(kind)
	return if cave then QuestAim.cave(cave.id, objective) else nil
end

-- Where a step leads that finds its place in the world now (nil: the data's own rules).
function QuestAim.of(objective: Objective): Spot?
	local t = objective.type
	if t == "gather" or t == "fish" then
		return nodeSpot(objective)
	elseif t == "packLeader" or t == "miniboss" then
		local point = QuestSpawns.point(objective)
		local leader = if point
			then living(function(model: Instance): boolean
				return model:GetAttribute("QuestSpawn") == true
					and model:GetAttribute("MonsterId") == objective.monster
					and model:GetAttribute("Variant") == "elite"
			end)
			else nil
		return if point and leader then spotOf(leader, point.map) else nil
	end
	return nil
end

-- Whether the place of a quest's steps can change while its counts stay (QuestController looks again each second).
function QuestAim.moves(objectives: { Objective }): boolean
	for _, o in objectives do
		local t = o.type
		if t == "gather" or t == "fish" or t == "packLeader" or t == "miniboss" then
			return true
		elseif (t == "kill" or t == "collect") and (o.variant ~= nil or o.monster ~= nil or o.area ~= nil) then
			return true
		end
	end
	return false
end

return QuestAim

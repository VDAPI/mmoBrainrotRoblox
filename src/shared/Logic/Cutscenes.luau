--!strict
-- Story cutscene rules (S102, FABULA §2.1). Pure (Lune tests). Which scenes a quest event triggers (QuestService
-- queues them in character.quests.scenes: false = queued, true = watched or skipped), which queued ones to play and in
-- what order (CutsceneController), how long a line stays, who speaks and where the camera is at a moment of the shot.

local Areas = require("../Data/Areas")
local Bosses = require("../Data/Bosses")
local Config = require("../Config")
local Data = require("../Data/Cutscenes")
local Locale = require("../Util/Locale")
local Maps = require("../Data/Maps")
local Npcs = require("../Data/Npcs")
local Quests = require("../Data/Quests")

type Scene = Data.Scene
type Shot = Data.Shot
type Line = Data.Line

export type Vec = { x: number, y: number, z: number }

local Cutscenes = {}

Cutscenes.MAX_LINES = 4 -- "scene": 2-4 lines (FABULA §2.1)
Cutscenes.ORBIT = 10 -- default degrees the eye turns over a shot
Cutscenes.PUSH = 4 -- default studs the eye moves in over a shot
-- S105: the figure fades and the story props the client knows (Vfx/CutsceneFigure, Util/StoryProps)
Cutscenes.FADES = table.freeze({ frost = true, freeze = true, none = true })
Cutscenes.PROPS = table.freeze({ thorn = true, lantern = true })

-- Ids of the scenes a quest event triggers, in list order (`index` matters only for "objective").
function Cutscenes.triggered(questId: string, on: string, index: number?): { string }
	local out: { string } = {}
	local scenes: { Scene } = Data.byQuest[questId] or {}
	for _, scene in scenes do
		if scene.on == on and (on ~= "objective" or scene.index == index) then
			table.insert(out, scene.id)
		end
	end
	return out
end

-- Queued scene ids (value false) in list order; unknown ids are skipped (a scene removed from the data never blocks
-- the queue).
function Cutscenes.pending(scenes: any): { string }
	local out: { string } = {}
	if type(scenes) ~= "table" then
		return out
	end
	for _, scene in Data.list do
		if scenes[scene.id] == false then
			table.insert(out, scene.id)
		end
	end
	return out
end

-- Owner 2026-12-29 ("a cutscene started while I fought the rabbits"): a story scene waits until the player has been
-- out of a fight for Config.Cutscene.calm seconds. `lastFight`: when a fight was seen last (nil = never).
function Cutscenes.calm(now: number, lastFight: number?): boolean
	return lastFight == nil or now - lastFight >= Config.Cutscene.calm
end

-- Whether a scene that ended this way counts as watched. One cut by damage, death or a map change stays queued and
-- plays again once it is calm; an error or a lost camera counts, so a broken scene never plays in a loop.
function Cutscenes.watched(reason: string): boolean
	return reason ~= "interrupted"
end

-- Whether a scene id exists in the data (admin /scene play).
function Cutscenes.isKnown(sceneId: string): boolean
	return Data.byId[sceneId] ~= nil
end

-- Scene ids of a quest in list order (the journal's replay).
function Cutscenes.ofQuest(questId: string): { string }
	local out: { string } = {}
	local scenes: { Scene } = Data.byQuest[questId] or {}
	for _, scene in scenes do
		table.insert(out, scene.id)
	end
	return out
end

-- Seconds a line stays: its UTF-8 characters at Config.Cutscene.lineCharsPerSecond, within lineMin..lineMax.
function Cutscenes.lineSeconds(text: string): number
	local c = Config.Cutscene
	local length = utf8.len(text) or #text
	return math.clamp(length / c.lineCharsPerSecond, c.lineMin, c.lineMax)
end

-- Locale key of a line's speaker name: nil for narration, a boss's name for "boss:<id>", a WHO key, else the NPC's
-- name (nil for an unknown one: Cutscenes.validate reports it).
function Cutscenes.speakerKey(line: Line): string?
	local who = line.who
	if who == nil then
		return nil
	end
	local bossId = string.match(who, "^boss:(.+)$")
	if bossId then
		local boss = Bosses.get(bossId)
		return if boss then boss.nameKey else nil
	end
	if Data.WHO[who] then
		return Data.WHO[who]
	end
	local npc = Npcs.get(who)
	return if npc then npc.nameKey else nil
end

-- Direction of a yaw in degrees (the city plan's convention: yaw 0 looks to -Z).
local function direction(yaw: number): (number, number)
	local r = math.rad(yaw)
	return -math.sin(r), -math.cos(r)
end

-- The eye and the point it looks at at moment `t` (0..1) of a shot around `focus`: the eye starts `dist` studs from
-- the focus towards `yaw` (default: `facing` for "npc" / "self", else 0) and `height` over it, turns `orbit` degrees
-- and moves `push` studs in over the whole shot. Plain tables (Lune tests); "city" shots do not use it.
function Cutscenes.frame(shot: Shot, focus: Vec, facing: number?, t: number): (Vec, Vec)
	local c = Config.Cutscene
	local k = math.clamp(t, 0, 1)
	local base = shot.yaw or (if shot.kind == "npc" or shot.kind == "self" then facing or 0 else 0)
	local yaw = base + (shot.orbit or Cutscenes.ORBIT) * k
	local dist = (shot.dist or c.dist) - (shot.push or Cutscenes.PUSH) * k
	local dx, dz = direction(yaw)
	local eye = { x = focus.x + dx * dist, y = focus.y + (shot.height or c.height), z = focus.z + dz * dist }
	return eye, { x = focus.x, y = focus.y, z = focus.z }
end

-- start-R02: the intro moments (Data/Cutscenes.INTRO; IntroService, IntroController) ---------------------------------

Cutscenes.FLIGHT_EVENTS = table.freeze({ title = true, gust = true, dragon = true, bell = true, snow = true })

-- Whether a character has not played yet (IntroService on entry: such a character owes the arrival and the first
-- moments; any other one has them marked as seen): level 1, no experience, no story quest handed in.
function Cutscenes.isFresh(character: any): boolean
	if type(character) ~= "table" then
		return false
	end
	local quests = character.quests
	if type(quests) ~= "table" then
		return false
	end
	return character.level == 1 and character.exp == 0 and (quests.mainDone or 0) == 0 and quests.mainLast == nil
end

-- Seconds of a whole flight.
function Cutscenes.flightSeconds(flight: Data.Flight): number
	local total = 0
	for _, leg in flight.legs do
		total += leg.seconds
	end
	return total
end

-- Soft start and stop of a leg (smoothstep).
function Cutscenes.ease(u: number): number
	local k = math.clamp(u, 0, 1)
	return k * k * (3 - 2 * k)
end

local function lerp(a: Vec, b: Vec, k: number): Vec
	return { x = a.x + (b.x - a.x) * k, y = a.y + (b.y - a.y) * k, z = a.z + (b.z - a.z) * k }
end

-- A point of the Catmull-Rom path through `points` at their moments `times` (ascending, 0..1) at moment `u`: the ends
-- hold, a segment's outer neighbours are mirrored at the path's ends (no overshoot past the first or last key).
function Cutscenes.path(points: { Vec }, times: { number }, u: number): Vec
	local n = #points
	assert(n > 0 and #times == n, "Cutscenes.path: points and times")
	if n == 1 or u <= times[1] then
		return points[1]
	end
	if u >= times[n] then
		return points[n]
	end
	local i = 1
	while i < n - 1 and u > times[i + 1] do
		i += 1
	end
	local p1, p2 = points[i], points[i + 1]
	local span = math.max(times[i + 1] - times[i], 1e-6)
	local s = (u - times[i]) / span
	local p0 = points[i - 1] or lerp(p2, p1, 2) -- p1 + (p1 - p2)
	local p3 = points[i + 2] or lerp(p1, p2, 2) -- p2 + (p2 - p1)
	local s2, s3 = s * s, s * s * s
	local function axis(a: number, b: number, c: number, d: number): number
		return 0.5 * ((2 * b) + (-a + c) * s + (2 * a - 5 * b + 4 * c - d) * s2 + (-a + 3 * b - 3 * c + d) * s3)
	end
	return {
		x = axis(p0.x, p1.x, p2.x, p3.x),
		y = axis(p0.y, p1.y, p2.y, p3.y),
		z = axis(p0.z, p1.z, p2.z, p3.z),
	}
end

-- The leg playing `seconds` into a flight and the seconds into that leg (the last leg holds its end).
function Cutscenes.legAt(flight: Data.Flight, seconds: number): (number, number)
	local start = 0
	for i, leg in flight.legs do
		if seconds < start + leg.seconds or i == #flight.legs then
			return i, math.clamp(seconds - start, 0, leg.seconds)
		end
		start += leg.seconds
	end
	return 1, 0
end

export type OmenSpot = { height: number, distance: number, angle: number, visible: boolean }

-- The omen's figure stands on the highest visible spot ahead (a hill); ties go to the one nearest straight ahead.
-- nil: no visible spot (the omen waits for a better place).
function Cutscenes.omenPick(spots: { OmenSpot }): number?
	local best: number? = nil
	local bestScore = -math.huge
	for i, spot in spots do
		if spot.visible then
			local score = spot.height - math.abs(spot.angle) * 0.02
			if score > bestScore then
				best, bestScore = i, score
			end
		end
	end
	return best
end

-- Problems of the intro data (part of Cutscenes.validate).
local function validateIntro(problems: { string })
	local intro = Data.INTRO
	local function bad(text: string)
		table.insert(problems, `intro: {text}`)
	end
	local function needText(key: string)
		if not (Locale.has(key, "pl") and Locale.has(key, "en")) then
			bad(`no text {key}`)
		end
	end
	local flight = intro.arrival
	needText(flight.title)
	needText(flight.epithet)
	if Data.get(flight.music) == nil then
		bad(`music scene {flight.music} unknown`)
	end
	if #flight.legs == 0 then
		bad("a flight without legs")
	end
	for i, leg in flight.legs do
		if not Maps.get(leg.map) then
			bad(`leg {i}: unknown map {leg.map}`)
		end
		if leg.seconds <= intro.cut * 2 then
			bad(`leg {i}: shorter than its cuts`)
		end
		if #leg.keys == 0 then
			bad(`leg {i}: no keys`)
		end
		local last = -1
		for _, k in leg.keys do
			if k.t < 0 or k.t > 1 or k.t <= last then
				bad(`leg {i}: key times must rise within 0..1`)
			end
			last = k.t
		end
		if leg.toPlayer and i ~= #flight.legs then
			bad(`leg {i}: only the last leg may end at the player`)
		end
		for _, event in (leg.events or {}) :: { Data.FlightEvent } do
			if not Cutscenes.FLIGHT_EVENTS[event.kind] then
				bad(`leg {i}: unknown event {tostring(event.kind)}`)
			end
			if event.at < 0 or event.at > leg.seconds then
				bad(`leg {i}: event {event.kind} outside the leg`)
			end
		end
	end
	local omen = intro.omen
	if not Maps.get(omen.map) then
		bad(`omen: unknown map {omen.map}`)
	end
	if not Data.FIGURES[omen.look] then
		bad(`omen: unknown look {omen.look}`)
	end
	if not Npcs.get(omen.speaker) then
		bad(`omen: unknown speaker {omen.speaker}`)
	end
	if Data.get(omen.music) == nil then
		bad(`omen: music scene {omen.music} unknown`)
	end
	needText(omen.line)
	needText(intro.firstSkill.epithet)
end

-- Problems of the cutscene data (for the test); empty = fine.
function Cutscenes.validate(): { string }
	local problems: { string } = {}
	validateIntro(problems)
	local seen: { [string]: boolean } = {}
	for _, scene in Data.list do
		local function bad(text: string)
			table.insert(problems, `{scene.id}: {text}`)
		end
		if seen[scene.id] then
			bad("id twice")
		end
		seen[scene.id] = true
		local quest = Quests.Main.get(scene.quest)
		if not quest then
			bad(`unknown quest {scene.quest}`)
		end
		if scene.on == "objective" then
			local index = scene.index
			if type(index) ~= "number" then
				bad("objective without an index")
			elseif quest and (index < 1 or index > #quest.objectives or index ~= math.floor(index)) then
				bad(`objective {index} out of the quest's objectives`)
			end
		end
		local shot = scene.shot
		if shot.kind == "npc" and not Npcs.get(shot.npc or "") then
			bad(`unknown NPC {tostring(shot.npc)}`)
		end
		if shot.kind == "anchor" and not Areas.anchorById(shot.anchor or "") then
			bad(`unknown anchor {tostring(shot.anchor)}`)
		end
		if shot.kind == "point" then
			if not Maps.get(shot.map or "") then
				bad(`unknown map {tostring(shot.map)}`)
			end
			if type(shot.x) ~= "number" or type(shot.z) ~= "number" then
				bad("point without x / z")
			end
		end
		if #scene.lines == 0 then
			bad("no lines")
		end
		if scene.kind == "scene" and #scene.lines > Cutscenes.MAX_LINES then
			bad(`{#scene.lines} lines (at most {Cutscenes.MAX_LINES})`)
		end
		if scene.kind == "chapter" and scene.title == nil then
			bad("chapter without a title")
		end
		local function needText(key: string?)
			if key and not (Locale.has(key, "pl") and Locale.has(key, "en")) then
				bad(`no text {key}`)
			end
		end
		needText(scene.title)
		needText(scene.subtitle)
		for _, item in scene.lines do
			if item.who ~= nil and Cutscenes.speakerKey(item) == nil then
				bad(`speaker {item.who} has no name`)
			end
			if not (Locale.has(item.key, "pl") and Locale.has(item.key, "en")) then
				bad(`no text {item.key}`)
			end
		end
		local figures: { Data.Figure } = scene.figures or {}
		for _, figure in figures do
			if not Data.FIGURES[figure.look] then
				bad(`unknown figure look {figure.look}`)
			end
			if figure.fade ~= nil and not Cutscenes.FADES[figure.fade] then
				bad(`unknown fade {tostring(figure.fade)}`)
			end
		end
		-- S105: story props (Util/StoryProps on the client)
		local props: { Data.Prop } = scene.props or {}
		for _, item in props do
			if not Cutscenes.PROPS[item.kind] then
				bad(`unknown prop {tostring(item.kind)}`)
			end
			if type(item.x) ~= "number" or type(item.z) ~= "number" then
				bad("prop without x / z")
			end
		end
	end
	return problems
end

return Cutscenes

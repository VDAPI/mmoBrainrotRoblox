--!strict
-- S101b (DESIGN-15 §3.5): typed constructors of the dialogue fields of quests (Data/Quests/Types: choices, barks,
-- companion, the escort objective). luau-lsp does not narrow table literals to the members of a union in data, so
-- Main.luau and Side.luau (and S102-S108) build them here. Rules: Logic/Dialogue, Logic/Barks, Logic/Companion.

local QuestPlace = require("../../Logic/QuestPlace")
local Types = require("./Types")

type ChoiceEffect = Types.ChoiceEffect
type DialogueChoice = Types.DialogueChoice
type ChoicePage = Types.ChoicePage
type CompanionDef = Types.CompanionDef
type Objective = Types.Objective

export type Lines = {
	join: number?,
	wait: number?,
	arrive: number?,
	back: number?,
	ambush: number?, -- Q-zasadzki
	cleared: number?,
	retreat: number?,
}
type QuestAmbush = Types.QuestAmbush

local Talk = {}

-- An extra point for the tracker and the world map (`place` = locale key of its name).
function Talk.hint(map: string, x: number, z: number, place: string): ChoiceEffect
	return { kind = "hint", map = map, x = x, z = z, place = place }
end

-- Q-otwarty-swiat: a hint at the named place `at` (Data/QuestPlaces); map / x / z resolved at load.
function Talk.hintAt(at: string, place: string): ChoiceEffect
	local p = QuestPlace.must(at)
	return { kind = "hint", map = p.map, x = p.x, z = p.z, place = place, at = at }
end

-- The tracker leads to objective `index` first.
function Talk.focus(index: number): ChoiceEffect
	return { kind = "focus", index = index }
end

-- A small consumable (Config.Dialogue.gifts), once per character.
function Talk.gift(id: string, n: number): ChoiceEffect
	return { kind = "item", id = id, n = n }
end

-- One answer of the player (texts quest.<id>.say.<choiceId> and .reply); `effect` nil = flavour only.
function Talk.answer(id: string, effect: ChoiceEffect?): DialogueChoice
	return { id = id, effect = effect }
end

-- Answers under offer page `page` (p1..pN).
function Talk.onPage(page: number, options: { DialogueChoice }): ChoicePage
	return { page = page, options = options }
end

-- Answers on the single offer page of a story quest without pages (quest.<id>.text).
function Talk.onText(options: { DialogueChoice }): ChoicePage
	return { page = "text", options = options }
end

-- Answers on the hand-in page (quest.<id>.done); only `item` effects make sense there.
function Talk.onDone(options: { DialogueChoice }): ChoicePage
	return { page = "done", options = options }
end

-- A companion who walks with the player while an objective of `during` is the current one.
function Talk.follow(
	npc: string,
	map: string,
	during: { number },
	lines: Lines?,
	from: { x: number, z: number }?
): CompanionDef
	return { npc = npc, mode = "follow", during = during, map = map, lines = lines, from = from }
end

-- A companion who leads the player along the route of the quest's `escort` objective (one of `during`).
function Talk.lead(
	npc: string,
	map: string,
	during: { number },
	lines: Lines?,
	from: { x: number, z: number }?
): CompanionDef
	return { npc = npc, mode = "lead", during = during, map = map, lines = lines, from = from }
end

-- The escort objective: walk with the leading companion `npc` to x/z on `map` (`via` waypoints on the way).
function Talk.escort(
	npc: string,
	map: string,
	x: number,
	z: number,
	radius: number,
	place: string,
	via: { { x: number, z: number } }?
): Objective
	return { type = "escort", n = 1, npc = npc, map = map, x = x, z = z, radius = radius, place = place, via = via }
end

-- Q-otwarty-swiat: the escort objective to the named place `at`, along the named route `route` (Data/QuestPlaces);
-- map / x / z / via resolved at load, so every reader of the objective sees the same numbers as before.
function Talk.escortAt(npc: string, at: string, radius: number, place: string, route: string?): Objective
	local p = QuestPlace.must(at)
	local via: { { x: number, z: number } }? = nil
	if route then
		via = QuestPlace.path(route)
		assert(via, `Talk.escortAt: unknown route {route}`)
	end
	local o = Talk.escort(npc, p.map, p.x, p.z, radius, place, via)
	o.at = at
	o.route = route
	return o
end

-- Q-otwarty-swiat: a companion def (Talk.follow / Talk.lead) joining at the named place `at` instead of bare x / z.
function Talk.joinAt(def: CompanionDef, at: string): CompanionDef
	local p = QuestPlace.must(at)
	def.from = { x = p.x, z = p.z }
	def.fromAt = at
	return def
end

-- Owner 2026-12-27: a follower who walks with the player all the way to where the NPC itself stands (another map).
function Talk.toMeet(def: CompanionDef): CompanionDef
	def.meet = true
	return def
end

-- Q-zasadzki (2026-12-16): an escort with ambushes on the way (`wagon`: a covered wagon rolls behind the companion).
function Talk.ambushed(escort: Objective, ambush: { QuestAmbush }, wagon: boolean?): Objective
	local out = table.clone(escort)
	out.ambush = ambush
	out.wagon = wagon
	return out
end

-- Q-zasadzki: one ambush point (`at` = index into the escort's via) of `waves` waves of `monster`.
function Talk.ambush(
	at: number,
	waves: number,
	monster: string,
	cover: ("bush" | "sand" | "rock")?,
	cry: string?,
	scout: { x: number, z: number }?
): QuestAmbush
	return { at = at, waves = waves, monster = monster, cover = cover, cry = cry, scout = scout }
end

return table.freeze(Talk)

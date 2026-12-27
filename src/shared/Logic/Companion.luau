--!strict
-- Quest companions (S101b, DESIGN-15 §3.5). Pure (Lune tests); CompanionService runs it on the server. A quest with
-- `companion` has an NPC walk with the player while one of the objectives of `during` is the current one: `follow`
-- (stays next to the player, hurries after them, never fights) or `lead` (walks the route of the quest's `escort`
-- objective ahead of the player, waits facing them when they fall behind and counts the objective when both arrive;
-- with more objectives of `during` left it then stays with the player like a follower). At most one companion at a
-- time (the story before side quests); one map. Failing (the player dead or lost while led) sends it back to its start; it
-- never dies. Positions are map-relative flat points (y = 0).
-- Q-zasadzki (2026-12-16): a leader keeps the plain route's nodes (start, via, goal) and the last one it passed is its
-- checkpoint: failing sends it back there, not to its start (only when the escort has ambushes: the other escorts keep
-- going back to their start, their `back` lines name it). An escort with `ambush` (Logic/Ambush) stops at the
-- next ambush node not yet won (action "ambush"; CompanionService then holds it with `hold` while AmbushService runs the
-- fight) and never passes it before. A leader slows down in turns (Logic/Ambush.turnFactor); `smooth` (a wagon behind it)
-- never jumps in front of a player who runs ahead.

local Ambush = require("./Ambush")
local CavePlan = require("./CavePlan")
local Config = require("../Config")
local Locale = require("../Util/Locale")
local Maps = require("../Data/Maps")
local NavPath = require("./NavPath")
local Npcs = require("../Data/Npcs")
local QuestPlace = require("./QuestPlace")
local Quests = require("../Data/Quests")
local SideQuests = require("./SideQuests")

type CompanionDef = Quests.CompanionDef
type Objective = Quests.Objective

export type Point = NavPath.Point
export type Flat = { x: number, z: number }
export type Kind = "main" | "side"
export type Want = { quest: string, kind: Kind, def: CompanionDef, objective: number }
export type Phase = "join" | "follow" | "lead" | "wait" | "meet" | "arrived" | "back"

export type State = {
	mode: "follow" | "lead",
	phase: Phase,
	from: Flat, -- where it joins and goes back to
	route: { Point }, -- lead: the way to the goal (start, via, goal; CompanionService swaps in the pathfound one)
	goal: { x: number, z: number, radius: number }?, -- lead: the escort objective's place
	segment: number, -- lead: route segment reached (NavPath.progress)
	walking: boolean,
	stillFor: number, -- seconds walking without moving
	stuck: number, -- lead: stuck spells in a row (the first one finds a new path, the next ones teleport forward)
	farFor: number, -- lead: seconds with the player past failDist
	arrivedAt: number?,
	waitingDead: boolean, -- follow: the player died, show up next to them after the respawn
	lastNow: number?,
	-- lead (owner 2026-12-08): joining again (relog, back on the map) it may pick the walk up next to the player on
	-- its route (Companion.resumeAt); false once failing sent it back to its start (the walk starts again there)
	resume: boolean?,
	-- lead (Studio Play 2026-12-08: a leader pressed against a wall slid to and fro and never counted as stuck):
	-- the farthest it got along its route and the seconds since it got farther
	bestAlong: number?,
	sinceBest: number?,
	-- Q-zasadzki: lead: the plain route (start, via, goal; kept when the route is swapped for the pathfound one), the
	-- last node passed and its point (the checkpoint failing sends it back to when `checkpoints`)
	nodes: { Point }?,
	node: number?,
	checkpoint: Flat?,
	checkpoints: boolean?,
}

export type Input = {
	figure: Flat?, -- nil = no figure (gone back, or none could be built)
	player: Flat,
	alive: boolean,
	sameMap: boolean,
	moved: number, -- studs the figure moved since the last step
	inCombat: boolean,
	now: number,
	finished: boolean?, -- every objective of `during` is done while the quest is still active (the follow end)
	meet: Flat?, -- follow, owner 2026-12-27: the NPC's own place on this map: with the player near it, it goes there
	more: boolean?, -- lead: an objective of `during` after the escort is still open (it stays on as a follower)
	-- Q-zasadzki (lead): `hold` = an ambush fight runs (it stands, never fails or arrives on its own); `ambushNode` =
	-- the route node of the next ambush not won (it stops there: action "ambush"); `smooth` = no jumps in front of a
	-- player ahead (a wagon rolls behind it)
	hold: boolean?,
	ambushNode: number?,
	smooth: boolean?,
}

export type ActionKind = "walk" | "stand" | "teleport" | "arrived" | "reset" | "despawn" | "spawn" | "ambush"
-- `face`: stand turned towards the point (a leader waiting for the player); `repath`: walk there along a fresh path
-- (a leader got stuck on the pathfound route).
-- `hurry`: walk at the follower's speed (a leader whose player went ahead along the route).
-- `speed`: a leader's walk speed (Companion.leadSpeed: it keeps leadGap studs in front of the player).
export type Action = {
	kind: ActionKind,
	to: Point?,
	face: Point?,
	repath: boolean?,
	hurry: boolean?,
	speed: number?,
}

local Companion = {}

local STILL = 0.3 -- studs per step under which a walking figure counts as not moving

local function flat(x: number, z: number): Point
	return { x = x, y = 0, z = z }
end

local function distance(a: Flat, b: Flat): number
	local dx, dz = a.x - b.x, a.z - b.z
	return math.sqrt(dx * dx + dz * dz)
end

-- A point `dist` studs from `centre` towards `other` (straight east when they coincide).
function Companion.toward(centre: Flat, other: Flat, dist: number): Point
	local dx, dz = other.x - centre.x, other.z - centre.z
	local length = math.sqrt(dx * dx + dz * dz)
	if length < 1e-6 then
		return flat(centre.x + dist, centre.z)
	end
	return flat(centre.x + dx / length * dist, centre.z + dz / length * dist)
end

-- The first open objective of `during`, while every earlier objective outside `during` is done; nil otherwise
-- (also when the quest is complete). With `focus` the player may work on a later objective of `during` first.
function Companion.openIn(def: CompanionDef, objectives: { Objective }, progress: { number }?): number?
	for i, objective in objectives do
		local open = ((progress or {})[i] or 0) < objective.n
		if open then
			if table.find(def.during, i) then
				return i
			end
			return nil
		end
	end
	return nil
end

-- Whether every objective of `during` is done.
function Companion.duringDone(def: CompanionDef, objectives: { Objective }, progress: { number }?): boolean
	for _, i in def.during do
		local objective = objectives[i]
		if objective and ((progress or {})[i] or 0) < objective.n then
			return false
		end
	end
	return true
end

-- Quest lists `want` looks in (tests pass their own).
export type Source = { main: (id: string) -> any, side: { any } }

local DATA: Source = {
	main = function(id: string): any
		return Quests.Main.get(id)
	end,
	side = Quests.npcList :: { any },
}

-- Where the player is for Companion.want: map, map-relative x / z and the quest of the companion they have now.
export type Where = { map: string, x: number, z: number, current: string? }

-- Every companion the character's quests want now, story first, then side quests in Quests.npcList order.
local function candidates(quests: any, lists: Source): { { want: Want, quest: any, progress: { number }? } }
	local out = {}
	local main = quests.main
	if type(main) == "table" and type(main.id) == "string" then
		local quest = lists.main(main.id)
		local def = quest and quest.companion
		if quest and def then
			local index = Companion.openIn(def, quest.objectives, main.progress)
			if index then
				table.insert(out, {
					want = { quest = quest.id, kind = "main" :: Kind, def = def, objective = index },
					quest = quest,
					progress = main.progress,
				})
			end
		end
	end
	local active = SideQuests.activeOf(quests)
	for _, quest in lists.side do
		local entry = active[quest.id]
		local def = quest.companion
		if def and type(entry) == "table" then
			local index = Companion.openIn(def, quest.objectives, entry.progress)
			if index then
				table.insert(out, {
					want = { quest = quest.id, kind = "side" :: Kind, def = def, objective = index },
					quest = quest,
					progress = entry.progress,
				})
			end
		end
	end
	return out
end

-- Whether a wanted companion can walk with a player standing at `where` now: on its map, and a leader whose escort is
-- still ahead only with the player within `radius` of its start or (not `startOnly`) within resumeRoute of its route.
local function reachable(
	c: { want: Want, quest: any, progress: { number }? },
	where: Where,
	radius: number,
	startOnly: boolean?
): boolean
	local def = c.want.def
	if def.map ~= where.map then
		return false
	end
	if def.mode ~= "lead" or Companion.escortDone(c.quest, c.progress) then
		return true
	end
	local from = Companion.fromOf(def)
	if not from then
		return false
	end
	local player = { x = where.x, z = where.z }
	if distance(from, player) <= radius then
		return true
	end
	if startOnly then
		return false
	end
	local route = Companion.route(def, Companion.escortOf(c.quest), from)
	return #route >= 2 and NavPath.progress(route, flat(where.x, where.z), 1).distance <= Config.Companion.resumeRoute
end

-- The companion the character's quests want now (story first, then side quests in Quests.npcList order), or nil.
-- With `where` (owner 2026-12-08, Studio Play: Borys never joined side_den while the story's leader waited for the
-- player on another map): the one walking with the player stays while it can; else the first that can walk with
-- them where they stand (a story leader whose start they reach within `rejoin` takes over from a side companion);
-- when none can, the first one (it waits for them: phase "back").
function Companion.want(quests: any, _level: number?, source: Source?, where: Where?): Want?
	if type(quests) ~= "table" then
		return nil
	end
	local list = candidates(quests, source or DATA)
	if #list == 0 then
		return nil
	end
	if not where then
		return list[1].want
	end
	local c = Config.Companion
	local first: Want? = nil
	for _, candidate in list do
		if reachable(candidate, where, c.catchUp) then
			first = candidate.want
			break
		end
	end
	for _, candidate in list do
		if candidate.want.quest == where.current and reachable(candidate, where, c.catchUp) then
			-- the one with the player stays, unless the story's leader is right at its start
			local story = list[1]
			if
				first
				and first ~= candidate.want
				and story.want == first
				and first.kind == "main"
				and reachable(story, where, c.rejoin, true)
			then
				return first
			end
			return candidate.want
		end
	end
	return first or list[1].want
end

-- The escort objective of a leading companion's quest (one of `during`) and its index.
function Companion.escortOf(quest: any): (Objective?, number?)
	local def = quest.companion
	if not def then
		return nil, nil
	end
	for _, i in def.during do
		local objective = quest.objectives[i]
		if objective and objective.type == "escort" then
			return objective, i
		end
	end
	return nil, nil
end

-- Whether the leading companion's escort objective is done (it then only stays with the player as a follower).
function Companion.escortDone(quest: any, progress: { number }?): boolean
	local objective, index = Companion.escortOf(quest)
	return objective ~= nil and index ~= nil and ((progress or {})[index] or 0) >= objective.n
end

-- Whether an objective of `during` other than the escort is still open (a leader stays on after the arrival).
function Companion.moreAfterEscort(quest: any, progress: { number }?): boolean
	local def = quest.companion
	if not def then
		return false
	end
	local _, escort = Companion.escortOf(quest)
	for _, i in def.during do
		local objective = quest.objectives[i]
		if i ~= escort and objective and ((progress or {})[i] or 0) < objective.n then
			return true
		end
	end
	return false
end

-- Where the companion joins: `from`, else the NPC's own place when it stands on the companion's map.
function Companion.fromOf(def: CompanionDef): Flat?
	local from = QuestPlace.fromOf(def) -- Q-otwarty-swiat: a named place (`fromAt`) first
	if from then
		-- S134h: authored in plan units; a cave map is drawn scaled (Logic/CavePlan)
		local x, z = CavePlan.point(def.map, from.x, from.z)
		return { x = x, z = z }
	end
	local npc = Npcs.get(def.npc)
	if npc and npc.map == def.map then
		return { x = npc.position.x, z = npc.position.z }
	end
	return nil
end

-- Whether the companion walks on map `mapId`: its own one, with `meet` also the one its NPC stands on.
function Companion.walksOn(def: CompanionDef, mapId: string): boolean
	if def.map == mapId then
		return true
	end
	local npc = if def.meet then Npcs.get(def.npc) else nil
	return npc ~= nil and npc.map == mapId
end

-- The NPC's own place on map `mapId`, where a companion with `meet` ends its walk; nil elsewhere.
function Companion.meetOf(def: CompanionDef, mapId: string): Flat?
	local npc = if def.meet then Npcs.get(def.npc) else nil
	if npc and npc.map == mapId then
		return { x = npc.position.x, z = npc.position.z }
	end
	return nil
end

-- The way a leading companion walks: start, the escort's `via`, the goal (flat points); empty for `follow`.
function Companion.route(def: CompanionDef, objective: Objective?, start: Flat): { Point }
	if def.mode ~= "lead" or not objective then
		return {}
	end
	-- Q-otwarty-swiat: the goal and the waypoints from the named place / route when the escort has them
	local _, gx, gz = QuestPlace.point(objective)
	if not gx or not gz then
		return {}
	end
	local out: { Point } = { flat(start.x, start.z) }
	local via: { { x: number, z: number } } = QuestPlace.route(objective) or {}
	for _, point in via do
		table.insert(out, flat(point.x, point.z))
	end
	table.insert(out, flat(gx, gz))
	return out
end

-- A fresh state at the join (phase "join"). `escortDone`: a leader whose escort is already done joins as a follower
-- (the player came back for the objectives after it).
function Companion.newState(def: CompanionDef, from: Flat, objective: Objective?, escortDone: boolean?): State
	local mode: "follow" | "lead" = if escortDone then "follow" else def.mode
	local goal: { x: number, z: number, radius: number }? = nil
	if mode == "lead" and objective then
		local _, gx, gz = QuestPlace.point(objective) -- Q-otwarty-swiat: the named place first
		if gx and gz then
			goal = { x = gx, z = gz, radius = objective.radius or 20 }
		end
	end
	return {
		mode = mode,
		phase = "join",
		from = { x = from.x, z = from.z },
		route = if mode == "lead" then Companion.route(def, objective, from) else {},
		goal = goal,
		segment = 1,
		walking = false,
		stillFor = 0,
		stuck = 0,
		farFor = 0,
		arrivedAt = nil,
		waitingDead = false,
		lastNow = nil,
		resume = mode == "lead",
		nodes = if mode == "lead" then Companion.route(def, objective, from) else nil,
		node = 1,
		checkpoint = nil,
		checkpoints = objective ~= nil and objective.ambush ~= nil,
	}
end

-- Q-zasadzki: the studs along `nodes` of each node.
local function nodeAlongs(nodes: { Point }): { number }
	local out = { 0 }
	for i = 2, #nodes do
		local a, b = nodes[i - 1], nodes[i]
		out[i] = out[i - 1] + math.sqrt((b.x - a.x) ^ 2 + (b.z - a.z) ^ 2)
	end
	return out
end

-- Q-zasadzki: the nodes a leader at `figure` has passed since node `from` (it is within nodeReach of each along the
-- plain route), stopping before `ambushNode`. Returns the last node passed and whether it stands at the ambush node.
function Companion.passNodes(nodes: { Point }, figure: Flat, from: number, ambushNode: number?): (number, boolean)
	if #nodes < 2 then
		return from, false
	end
	local reach = Config.Companion.nodeReach
	local along = NavPath.progress(nodes, flat(figure.x, figure.z), 1).along
	local alongs = nodeAlongs(nodes)
	local node = from
	for k = from + 1, #nodes - 1 do
		if along < alongs[k] - reach then
			break
		end
		if ambushNode and k >= ambushNode then
			return node, k == ambushNode
		end
		node = k
	end
	return node, false
end

-- Lead (owner 2026-12-08, relog mid-escort): where a leader joining again picks up its walk when the player stands
-- within resumeRoute of its route past its start: next to them (at most `followDist`), towards the route a little
-- ahead of them; nil otherwise (it joins at its start). Next to the player, never on the plain route's straight
-- line, which may cut through a wall the pathfound walk goes around.
function Companion.resumeAt(state: State, player: Flat): Point?
	if state.mode ~= "lead" or not state.resume or #state.route < 2 then
		return nil
	end
	local c = Config.Companion
	local here: Point = flat(player.x, player.z)
	local progress = NavPath.progress(state.route, here, 1)
	if progress.distance > c.resumeRoute or progress.along <= c.rejoin or progress.remaining < 1 then
		return nil
	end
	local ahead = NavPath.at(state.route, math.min(progress.along + c.followDist, NavPath.length(state.route)))
	return Companion.toward(player, ahead, math.min(c.followDist, distance(player, ahead)))
end

-- Whether a fresh companion appears at once (Studio Play 2026-12-08: a story leader appeared 1384 studs away at its
-- start and stood there): a follower always, a leader with the player within catchUp of its start or on its route
-- (resumeAt); else it waits unseen for them (phase "back").
function Companion.spawnNow(state: State, player: Flat): boolean
	return state.mode == "follow"
		or distance(state.from, player) <= Config.Companion.catchUp
		or Companion.resumeAt(state, player) ~= nil
end

-- Where the figure appears: a leading companion at its start (or, joining again, next to a player on its route:
-- resumeAt); a following one at its start when the player is within `catchUp` of it, else next to the player.
function Companion.spawnPoint(state: State, player: Flat): Point
	local resumed = Companion.resumeAt(state, player)
	if resumed then
		return resumed
	end
	if state.mode == "lead" or distance(state.from, player) <= Config.Companion.catchUp then
		return flat(state.from.x, state.from.z)
	end
	return Companion.toward(player, state.from, Config.Companion.followDist)
end

local function copy(state: State): State
	local out = table.clone(state)
	out.from = table.clone(state.from)
	return out
end

local function act(kind: ActionKind, to: Point?): Action
	return { kind = kind, to = to }
end

-- Stands turned towards `toward`.
local function face(toward: Flat): Action
	return { kind = "stand", face = flat(toward.x, toward.z) }
end

-- Back to the start (gone): the route starts again when the player comes back within `rejoin` of it.
local function goBack(s: State): (State, Action)
	s.phase = "back"
	s.resume = false
	-- Q-zasadzki: an escort with ambushes goes back to its last checkpoint, not its start
	local checkpoint = s.checkpoint
	if s.checkpoints and checkpoint and s.mode == "lead" then
		s.from = { x = checkpoint.x, z = checkpoint.z }
	end
	s.walking = false
	s.stillFor = 0
	s.stuck = 0
	s.farFor = 0
	s.segment = 1
	s.waitingDead = false
	return s, act("reset")
end

-- Q-zasadzki: an ambush fight lost (the body fell, the player away too long): back to the last checkpoint (with
-- `checkpoints`, else the start); the figure goes (action "reset") and comes back when the player does.
function Companion.fail(state: State): (State, Action)
	return goBack(copy(state))
end

-- Owner 2026-12-27 ("let her vanish at the place where the real one stands"): the player came near the NPC's own place
-- (`meet`): the companion walks up to it and goes there (at the latest after meetSeconds). The placed NPC is hidden for
-- this player while the figure is there (NpcController), so the two are never seen at once.
local function stepMeet(s: State, input: Input, meet: Flat, figure: Flat?): (State, Action)
	local c = Config.Companion
	if s.phase ~= "meet" then
		s.phase = "meet"
		s.arrivedAt = input.now
	end
	if
		not figure
		or distance(figure, meet) <= c.meetReach
		or input.now - (s.arrivedAt or input.now) >= c.meetSeconds
	then
		s.phase = "arrived"
		s.walking = false
		return s, act("despawn")
	end
	s.walking = true
	-- a step before the spot: the placed NPC's body stands on it
	return s, act("walk", Companion.toward(meet, figure, c.meetReach / 2))
end

local function stepFollow(s: State, input: Input, figure: Flat, dt: number): (State, Action)
	local c = Config.Companion
	if not input.alive then
		s.waitingDead = true
		s.walking = false
		return s, act("stand")
	end
	if s.waitingDead then
		s.waitingDead = false
		s.walking = false
		s.stillFor = 0
		return s, act("teleport", Companion.toward(input.player, figure, c.followDist))
	end
	local d = distance(figure, input.player)
	if d > c.waitDist then
		s.phase = "wait" -- hurrying after the player
	elseif d < c.resumeDist then
		s.phase = "follow"
	end
	if d > c.catchUp then
		s.walking = false
		s.stillFor = 0
		s.phase = "follow"
		return s, act("teleport", Companion.toward(input.player, figure, c.followDist))
	end
	if input.inCombat then
		s.walking = false
		s.stillFor = 0
		return s, act("stand")
	end
	if s.walking and d <= c.followDist then
		s.walking = false
	elseif not s.walking and d > c.walkFrom then
		s.walking = true
		s.stillFor = 0
	end
	if not s.walking then
		s.stillFor = 0
		return s, act("stand")
	end
	if input.moved < STILL then
		s.stillFor += dt
		if s.stillFor >= c.stuckSeconds then
			s.stillFor = 0
			s.walking = false
			return s, act("teleport", Companion.toward(input.player, figure, c.followDist))
		end
	else
		s.stillFor = 0
	end
	return s, act("walk", Companion.toward(input.player, figure, c.followDist))
end

-- Lead (owner 2026-12-11): the leader's walk speed for a player `lag` studs behind it along the route (negative:
-- ahead of it). At leadGap it walks at the player's own speed, closer (or behind them) faster, up to speedLeadMax (it
-- overtakes a walking player and runs out in front), farther slower, down to speedLead (they catch up).
function Companion.leadSpeed(lag: number): number
	local c = Config.Companion
	local speed = c.speedMatch + (c.leadGap - lag) * c.leadPull
	return math.clamp(speed, c.speedLead, c.speedLeadMax)
end

local function stepLead(s: State, input: Input, figure: Flat?, dt: number): (State, Action)
	local c = Config.Companion
	if not input.alive then
		return goBack(s)
	end
	local goal = s.goal
	if not figure then
		-- no figure could be built: the escort counts when the player reaches the goal alone (CompanionService)
		if goal and distance(input.player, goal) <= goal.radius then
			s.phase = "arrived"
			s.arrivedAt = input.now
			return s, act("arrived")
		end
		return s, act("stand")
	end
	local d = distance(figure, input.player)
	-- Studio Play 2026-12-08: a player who knows the way walks ahead (faster than the leader); the leader never
	-- waits for them then, it hurries after them along its route, and being far ahead is not getting lost.
	-- Owner 2026-12-11 ("niech bedzie bardziej przed toba biegał"): `lag` = how far the player is behind it along the
	-- route (negative: ahead of it); it keeps ~leadGap studs in front of them (Companion.leadSpeed) and, with the
	-- player more than leadLeap studs ahead, jumps back in front of them.
	local ahead = false
	local lag = d
	local theirsAlong: number? = nil
	if #s.route >= 2 then
		local mine = NavPath.progress(s.route, flat(figure.x, figure.z), 1)
		local theirs = NavPath.progress(s.route, flat(input.player.x, input.player.z), 1)
		if theirs.distance <= c.resumeRoute then
			ahead = theirs.along > mine.along + 2
			lag = mine.along - theirs.along
			theirsAlong = theirs.along
		end
	end
	if ahead and theirsAlong and (d > c.catchUp or (-lag > c.leadLeap and not input.smooth)) then
		s.phase = "lead"
		s.walking = false
		s.stillFor = 0
		s.farFor = 0
		s.bestAlong, s.sinceBest = nil, 0
		local total = NavPath.length(s.route)
		local spot = NavPath.at(s.route, math.min(theirsAlong + c.leadGap, total))
		return s, act("teleport", flat(spot.x, spot.z))
	end
	if d > c.failDist and not ahead then
		s.farFor += dt
		if s.farFor >= c.failSeconds then
			return goBack(s)
		end
	else
		s.farFor = 0
	end
	-- Q-zasadzki: the nodes it passed (its checkpoint) and the ambush ahead
	local nodes = s.nodes
	if nodes and #nodes >= 2 then
		local node, atAmbush = Companion.passNodes(nodes, figure, s.node or 1, input.ambushNode)
		if node ~= (s.node or 1) then
			s.node = node
			s.checkpoint = { x = nodes[node].x, z = nodes[node].z }
		end
		if atAmbush then
			s.phase = "lead"
			s.walking = false
			s.stillFor = 0
			s.farFor = 0
			s.sinceBest = 0
			return s, act("ambush")
		end
	end
	if goal and distance(figure, goal) <= goal.radius and d <= c.leadWait then
		s.phase = "arrived"
		s.arrivedAt = input.now
		s.walking = false
		return s, act("arrived")
	end
	-- the leader keeps ahead: past leadWait it stops, turns to the player (the wait line) and goes on once they are
	-- within leadResume
	if ahead or (s.phase == "wait" and lag < c.leadResume) then
		s.phase = "lead"
	elseif s.phase ~= "wait" and lag > c.leadWait then
		s.phase = "wait"
	end
	if s.phase == "wait" then
		s.walking = false
		s.stillFor = 0
		s.sinceBest = 0
		return s, face(input.player)
	end
	if input.inCombat or #s.route == 0 then
		s.walking = false
		s.stillFor = 0
		return s, act("stand")
	end
	local here: Point = flat(figure.x, figure.z)
	local progress = NavPath.progress(s.route, here, s.segment)
	s.segment = progress.segment
	if progress.remaining < 1 then
		s.walking = false
		return s, act("stand")
	end
	s.walking = true
	local point = NavPath.at(s.route, progress.along + c.lookAhead)
	-- stuck: standing still for stuckSeconds, or (Studio Play 2026-12-08: pressed against a wall it slid to and fro)
	-- not one stud farther along the route for twice that
	local best = s.bestAlong
	if best == nil or progress.along > best + 1 then
		s.bestAlong = progress.along
		s.sinceBest = 0
		s.stuck = 0 -- getting on along the route clears it
	else
		s.sinceBest = (s.sinceBest or 0) + dt
	end
	if input.moved < STILL then
		s.stillFor += dt
	else
		s.stillFor = 0
	end
	if s.stillFor >= c.stuckSeconds or (s.sinceBest or 0) >= 2 * c.stuckSeconds then
		s.stillFor = 0
		s.sinceBest = 0
		s.stuck += 1
		-- first a fresh path around whatever blocks the route; still stuck: a short hop forward along the route,
		-- out of the player's sight when they lag a little (right next to them only as the last resort)
		if s.stuck >= 2 and (d > c.leadResume or s.stuck >= 3) then
			local hop = NavPath.at(s.route, progress.along + c.stuckHop)
			return s, act("teleport", flat(hop.x, hop.z))
		end
	end
	return s,
		{
			kind = "walk",
			to = flat(point.x, point.z),
			repath = s.stuck > 0,
			hurry = ahead,
			-- owner 2026-12-16: slower in the turns (a wagon does not take a bend at full speed)
			speed = Companion.leadSpeed(lag) * Ambush.turnFactor(s.route, progress.along, c),
		}
end

-- One step of the companion. Phases: join (the first step), follow, lead, wait (lead: waiting for the player;
-- follow: hurrying after them), arrived (staying `arriveLinger` seconds, a follower walks back to its start), back
-- (gone; follow: the player left the map; lead: the player died or got lost). Actions: walk / teleport (point), stand,
-- arrived (fire the escort event), reset (back to the start: remove the figure), despawn (remove the figure), spawn
-- (the figure appears at the point).
function Companion.step(state: State, input: Input): (State, Action)
	local s = copy(state)
	local dt = if s.lastNow then math.max(0, input.now - s.lastNow) else 0
	s.lastNow = input.now
	local c = Config.Companion
	if s.phase == "arrived" then
		if not s.arrivedAt then
			s.arrivedAt = input.now
		end
		if s.mode == "lead" and input.more and input.sameMap then
			-- objectives of `during` left after the escort: a moment at the goal, then it stays with the player
			if input.now - (s.arrivedAt :: number) >= c.arriveLinger then
				s.mode = "follow"
				s.phase = "follow"
				s.route = {}
				s.goal = nil
				s.arrivedAt = nil
				s.walking = false
				s.stillFor = 0
				s.stuck = 0
				return s, act("stand")
			end
			if input.figure then
				return s, face(input.player)
			end
			return s, act("stand")
		end
		if input.now - (s.arrivedAt :: number) >= c.arriveLinger or not input.sameMap then
			return s, act("despawn")
		end
		if s.mode == "follow" and input.figure and distance(input.figure, s.from) > c.followDist then
			return s, act("walk", flat(s.from.x, s.from.z))
		end
		return s, act("stand")
	end
	if not input.sameMap then
		if s.phase == "back" then
			return s, act("stand")
		end
		s.phase = "back"
		s.walking = false
		s.segment = 1
		s.farFor = 0
		s.waitingDead = false
		return s, act("despawn")
	end
	if s.phase == "back" then
		local ready = if s.mode == "follow"
			then input.alive
			else input.alive
				and (distance(input.player, s.from) <= c.rejoin or Companion.resumeAt(s, input.player) ~= nil)
		if ready then
			s.phase = "join"
			s.segment = 1
			s.stillFor = 0
			s.stuck = 0
			s.farFor = 0
			return s, act("spawn", Companion.spawnPoint(s, input.player))
		end
		return s, act("stand")
	end
	if input.finished and s.mode == "follow" then
		s.phase = "arrived"
		s.arrivedAt = input.now
		s.walking = false
		return s, act("stand")
	end
	if s.phase == "join" then
		s.phase = if s.mode == "lead" then "lead" else "follow"
		return s, act("stand")
	end
	if s.mode == "lead" and input.hold then
		-- Q-zasadzki: an ambush fight runs; AmbushService / CompanionService decide how it ends
		s.phase = "lead"
		s.walking = false
		s.stillFor = 0
		s.farFor = 0
		s.sinceBest = 0
		if input.figure then
			return s, face(input.player)
		end
		return s, act("stand")
	end
	if s.mode == "lead" then
		return stepLead(s, input, input.figure, dt)
	end
	local meet = input.meet
	if meet and input.alive and (s.phase == "meet" or distance(input.player, meet) <= c.meetDist) then
		return stepMeet(s, input, meet, input.figure)
	end
	if not input.figure then
		return s, act("stand")
	end
	return stepFollow(s, input, input.figure, dt)
end

-- Validation -----------------------------------------------------------------------------------------------------------

-- Problems of the companion data ("<questId>: <problem>"); empty = fine. `list` defaults to every quest.
function Companion.validate(list: { any }?): { string }
	local problems: { string } = {}
	local quests: { any } = list or {}
	if not list then
		for _, quest in Quests.Main.list do
			table.insert(quests, quest)
		end
		for _, quest in Quests.npcList do
			table.insert(quests, quest)
		end
	end
	for _, quest in quests do
		local function bad(text: string)
			table.insert(problems, `{quest.id}: {text}`)
		end
		local def = quest.companion
		local escorts: { number } = {}
		for i, objective in quest.objectives do
			if objective.type == "escort" then
				table.insert(escorts, i)
			end
		end
		if def == nil then
			if #escorts > 0 then
				bad("escort objective without a leading companion")
			end
			continue
		end
		if not Npcs.get(def.npc) then
			bad(`unknown companion NPC {tostring(def.npc)}`)
		end
		if not Maps.get(def.map) then
			bad(`unknown map {tostring(def.map)}`)
		end
		if def.mode ~= "follow" and def.mode ~= "lead" then
			bad(`unknown mode {tostring(def.mode)}`)
		end
		if type(def.during) ~= "table" or #def.during == 0 then
			bad("empty during")
		else
			local seen: { [number]: boolean } = {}
			for _, i in def.during do
				if type(i) ~= "number" or i ~= math.floor(i) or i < 1 or i > #quest.objectives then
					bad(`during {tostring(i)} out of the objectives`)
				elseif seen[i] then
					bad(`during {i} twice`)
				end
				seen[i] = true
			end
		end
		if def.mode == "lead" then
			local inDuring = 0
			for _, i in escorts do
				if table.find(def.during or {}, i) then
					inDuring += 1
				end
			end
			if #escorts ~= 1 or inDuring ~= 1 then
				bad("lead needs exactly one escort objective, in during")
			end
			local objective = Companion.escortOf(quest)
			if objective then
				if objective.npc ~= def.npc then
					bad(`escort NPC {tostring(objective.npc)} is not the companion {def.npc}`)
				end
				if objective.map ~= def.map then
					bad(`escort on map {tostring(objective.map)}, companion on {def.map}`)
				end
				if type(objective.x) ~= "number" or type(objective.z) ~= "number" then
					bad("escort without x / z")
				end
				if type(objective.radius) ~= "number" or objective.radius <= 0 then
					bad("escort without a radius")
				end
				if not (Locale.has(objective.place or "", "pl") and Locale.has(objective.place or "", "en")) then
					bad(`escort place {tostring(objective.place)} has no text`)
				end
				-- Q-zasadzki: the ambushes on the way
				local ambush = Ambush.validate(objective)
				if ambush ~= "" then
					bad(ambush)
				end
				-- CompanionService finds a path for every leg of the route: none longer than legMax
				local start = Companion.fromOf(def)
				local route = if start then Companion.route(def, objective, start) else {}
				for i = 1, #route - 1 do
					if distance(route[i], route[i + 1]) > Config.Companion.legMax then
						bad(`route leg {i} longer than {Config.Companion.legMax} studs`)
					end
				end
			end
		elseif #escorts > 0 then
			bad("follow with an escort objective")
		end
		if def.meet and (def.mode ~= "follow" or (Npcs.get(def.npc) and (Npcs.get(def.npc) :: any).map == def.map)) then
			bad("meet is for a follower whose NPC stands on another map")
		end
		if Companion.fromOf(def) == nil then
			bad(`no start: {def.npc} does not stand on {def.map} and there is no from`)
		end
		if def.lines ~= nil then
			for event, n in def.lines :: any do
				if not table.find({ "join", "wait", "arrive", "back", "ambush", "cleared", "retreat" }, event) then
					bad(`unknown companion line {tostring(event)}`)
				elseif type(n) ~= "number" or n ~= math.floor(n) or n < 1 or n > 4 then
					bad(`{event}: {tostring(n)} variants (1..4)`)
				end
			end
		end
	end
	return problems
end

return Companion

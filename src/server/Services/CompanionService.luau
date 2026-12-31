--!strict
-- Quest companions (S101b, DESIGN-15 §3.5; rules in Logic/Companion). While an objective of a quest's `companion`
-- `during` is the current one, a clone of the NPC's figure (NpcService.Figure; the NPC itself keeps standing for
-- everyone else) walks with the player on the companion's map: `follow` stays next to them, `lead` walks the route of
-- the `escort` objective and fires QuestEvents "escort" when both arrive. At most one per player (the story first).
-- The figure is server-driven (Humanoid:MoveTo, PathfindingService on the legs of the route and towards the player,
-- NavPath.simplify, Logic/Steer around obstacles), never an entity (no combat, no targeting, cannot die) and never
-- collides with players or monsters (collision group "Companions", Data/BodyGroups). State only in the runtime branch
-- { "companion" } = { npc, quest, mode, phase } (never saved). QuestService and SideQuestService call Refresh after
-- every change of the active quests; the loop also reconciles once a second. Without a figure (Roblox could not build
-- one) the quest goes on: the escort counts when the player reaches the goal alone.
-- Q-zasadzki (2026-12-16, Logic/Ambush, AmbushService, World/QuestWagon): an escort `wagon` has a covered wagon roll
-- behind the leader along the trail it walked (no jumps, turned the way it goes, a little sway); an escort with
-- `ambush` stops at its next ambush point not won (the wagon overturns in a cloud of dust, a health bar over the body)
-- and joins its player to AmbushService's fight there. A won fight sets the wagon back on its wheels and the walk goes
-- on (the ambush counts as won for this walk only: runtime, never saved); a lost one (the body at 0, the player more
-- than AmbushRules.fail.far studs away for fail.farSeconds) sends it back to its last checkpoint (Companion.fail). The
-- runtime branch { "companion" } then also has `ambush = { wave, waves, hp, wagon }` (the tracker) and `from` (the
-- checkpoint it waits at, the tracker's arrow).

local PathfindingService = game:GetService("PathfindingService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Ambush = require(Shared.Logic.Ambush)
local BodyGroups = require(Shared.Data.BodyGroups)
local BodyLooks = require(Shared.Data.BodyLooks)
local Combat = require(Shared.Data.Combat)
local Companion = require(Shared.Logic.Companion)
local Config = require(Shared.Config)
local Items = require(Shared.Data.Items)
local Log = require(Shared.Util.Log)
local Maps = require(Shared.Data.Maps)
local Net = require(Shared.Net)
local NavPath = require(Shared.Logic.NavPath)
local Npcs = require(Shared.Data.Npcs)
local QuestEvents = require(script.Parent.Parent.QuestEvents)
local QuestWagon = require(script.Parent.Parent.World.QuestWagon)
local Quests = require(Shared.Data.Quests)
local SideQuests = require(Shared.Logic.SideQuests)
local Steer = require(Shared.Logic.Steer)
local Types = require(Shared.Types)
local WeaponBuild = require(Shared.Util.WeaponBuild)

local log = Log.new("CompanionService")

local CompanionService = {
	Name = "CompanionService",
	Deps = {
		"PlayerStateService",
		"CharacterService",
		"NpcService",
		"ResourceService",
		"ZoneService",
		"WorldService",
		"BodyGroupService",
		"AmbushService",
	},
}

local PlayerStateService: any
local CharacterService: any
local NpcService: any
local ResourceService: any
local ZoneService: any
local WorldService: any
local AmbushService: any

local C = Config.Companion
local GROUP = BodyGroups.COMPANIONS -- never touches a player or a monster (Services/BodyGroupService)
local RECONCILE = 1 -- seconds between the loop's checks of Companion.want
local WAYPOINT_REACH = 3.5
local FALL_DEPTH = 60 -- studs under the player at which a fallen figure is put back
local UPRIGHT = 0.6 -- the root's up vector under this (Y) counts as lying
local LYING_SECONDS = 1 -- a figure lying this long is stood up again
-- owner 2026-12-08: a quest companion never trips or ragdolls (it lay in pieces on the ground)
local OFF_STATES = {
	Enum.HumanoidStateType.Dead,
	Enum.HumanoidStateType.FallingDown,
	Enum.HumanoidStateType.Ragdoll,
	Enum.HumanoidStateType.Physics,
}

type Entry = {
	quest: string,
	kind: Companion.Kind,
	def: Quests.CompanionDef,
	map: string, -- the map it walks on: def.map, with `meet` also the NPC's own one (moveMap)
	state: Companion.State,
	model: Model?,
	humanoid: Humanoid?,
	root: BasePart?,
	lastPos: Vector3?,
	published: string?,
	-- follow: the pathfound way towards the walk target
	path: { Vector3 }?,
	pathIndex: number,
	pathAt: number,
	pathTarget: Vector3?,
	computing: boolean,
	detourSide: number?,
	detourUntil: number,
	lyingSince: number?,
	token: number,
	-- Q-zasadzki: the escort objective (lead), the wagon rolling behind the figure and the trail it rolls along, the
	-- ambushes won on this walk, the running fight (AmbushService key) with the body's health and bar, the covers shown
	objective: any?,
	wagon: QuestWagon.Wagon?,
	trail: { Vector3 },
	won: number,
	fightKey: string?,
	guard: Ambush.Guard?,
	bar: QuestWagon.Bar?,
	left: number, -- 2026-12-31: foes of the running wave still up (the tracker)
	aim: Vector3?, -- where the figure shot last (it turns there)
	bow: Instance?,
	covers: { string },
	signature: string?,
	lastTick: number?,
}

local entries: { [Player]: Entry } = {}
local started = false
local folder: Folder? = nil
local wagonFolder: Folder? = nil -- Q-zasadzki: the escorts' wagons (World.QuestWagons)
local tokens = 0
-- owner 2026-12-08: one built figure per NPC, cloned for every later spawn (the avatar build yields for seconds and
-- held up every player's companion); kept only once the Roblox hairstyles are in (NpcService dresses again after)
local templates: { [string]: Model } = {}

local function character(player: Player): Types.CharacterData?
	return PlayerStateService.GetCharacter(player)
end

local function questOf(id: string): any
	return Quests.Main.get(id) or Quests.npcQuest(id)
end

-- Whether the quest is still active for the character (handed in or abandoned = gone).
local function questActive(char: Types.CharacterData, id: string): boolean
	local main = char.quests.main
	if main and main.id == id then
		return true
	end
	return SideQuests.isActive(char.quests, id)
end

local function progressOf(char: Types.CharacterData, id: string): { number }?
	local main = char.quests.main
	if main and main.id == id then
		return main.progress
	end
	local entry = SideQuests.activeOf(char.quests)[id]
	return if type(entry) == "table" then entry.progress else nil
end

local function mapOf(player: Player, char: Types.CharacterData): string
	local zone = ZoneService.GetZone(player)
	return if zone then zone.map else char.location.map
end

local function playerRoot(player: Player): BasePart?
	local model = player.Character
	return model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function offsetOf(mapId: string): Vector3
	local map = Maps.get(mapId)
	return if map then Vector3.new(map.offset.x, 0, map.offset.z) else Vector3.zero
end

local function toFlat(position: Vector3, mapId: string): Companion.Flat
	local offset = offsetOf(mapId)
	return { x = position.X - offset.X, z = position.Z - offset.Z }
end

-- World position of a map-relative point on the floor.
local function toWorld(point: { x: number, z: number }, mapId: string): Vector3
	return WorldService.FloorAt(mapId, point.x, point.z)
end

-- Q-zasadzki: the fight shown in the tracker ({ wave, waves, hp, wagon, left }), nil without one.
local function ambushView(entry: Entry): { wave: number, waves: number, hp: number, wagon: boolean, left: number }?
	local guard = entry.guard
	local key = entry.fightKey
	if not key or not guard then
		return nil
	end
	local fight = AmbushService.State(key)
	return {
		wave = if fight then Ambush.waveShown(fight) else 1,
		waves = if fight then fight.waves else 1,
		hp = Ambush.percent(guard),
		wagon = entry.wagon ~= nil,
		left = entry.left,
	}
end

-- What the published state shows (republished when it changes).
local function signatureOf(entry: Entry, phase: string, ambush: any): string
	local a = if ambush then `{ambush.wave}/{ambush.waves}/{ambush.hp}/{ambush.left}` else "-"
	return `{phase}|{a}|{math.floor(entry.state.from.x)},{math.floor(entry.state.from.z)}`
end

local function publish(player: Player, entry: Entry?)
	if not PlayerStateService.HasState(player) then
		return
	end
	if not entry then
		PlayerStateService.Set(player, { "companion" }, nil)
		return
	end
	-- Q-zasadzki: "ambush" while a fight runs (BarkController: the companion's ambush / cleared lines)
	local phase = if entry.fightKey then "ambush" else entry.state.phase
	entry.published = entry.state.phase
	if entry.model then
		-- the owner's client turns it into a gesture (CompanionController: a wave when it starts waiting)
		entry.model:SetAttribute("CompanionPhase", phase)
	end
	local ambush = ambushView(entry)
	-- Q-zasadzki: the checkpoint it went back to (not its start): the tracker's arrow points there
	local from: { x: number, z: number }? = nil
	local start = Companion.fromOf(entry.def)
	local here = entry.state.from
	if start and (math.abs(start.x - here.x) > 1 or math.abs(start.z - here.z) > 1) then
		from = { x = here.x, z = here.z }
	end
	entry.signature = signatureOf(entry, phase, ambush)
	PlayerStateService.Set(player, { "companion" }, {
		npc = entry.def.npc,
		quest = entry.quest,
		mode = entry.state.mode, -- a leader whose escort is done stays on as a follower
		phase = phase,
		ambush = ambush,
		from = from,
	})
end

-- Figure ----------------------------------------------------------------------------------------------------------------

local function removeFigure(entry: Entry)
	entry.token += 1
	if entry.model then
		entry.model:Destroy()
	end
	entry.model, entry.humanoid, entry.root = nil, nil, nil
	entry.path, entry.pathTarget, entry.lastPos = nil, nil, nil
	entry.computing = false
	entry.lyingSince = nil
	-- Q-zasadzki: the wagon and the bar go with the figure (a running fight is left in tick / remove)
	if entry.wagon then
		QuestWagon.destroy(entry.wagon)
		entry.wagon = nil
	end
	if entry.bar then
		entry.bar.gui:Destroy()
		entry.bar = nil
	end
	table.clear(entry.trail)
end

-- Pathfinding from `from` to `to` (world); the waypoints or nil.
local function findPath(from: Vector3, to: Vector3): { Vector3 }?
	local path = PathfindingService:CreatePath({
		AgentRadius = 2,
		AgentHeight = 5,
		AgentCanJump = true,
		Costs = { Water = 20 },
	})
	local ok = pcall(function()
		path:ComputeAsync(from, to)
	end)
	if not ok or path.Status ~= Enum.PathStatus.Success then
		return nil
	end
	local out: { Vector3 } = {}
	for _, waypoint in path:GetWaypoints() do
		table.insert(out, waypoint.Position)
	end
	return out
end

-- A leading companion's route over the ground: every leg pathfound (straight when that fails), simplified.
local function buildRoute(player: Player, entry: Entry)
	local route = entry.state.route
	if #route < 2 then
		return
	end
	local token = entry.token
	local mapId = entry.map
	task.spawn(function()
		local points: { NavPath.Point } = {}
		local offset = offsetOf(mapId)
		for i = 1, #route - 1 do
			local a, b = toWorld(route[i], mapId), toWorld(route[i + 1], mapId)
			local found = findPath(a + Vector3.new(0, 3, 0), b + Vector3.new(0, 3, 0))
			local waypoints: { Vector3 } = if found then found else { a, b }
			for j, position in waypoints do
				if not (i > 1 and j == 1) then
					table.insert(points, { x = position.X - offset.X, y = position.Y, z = position.Z - offset.Z })
				end
			end
		end
		local current = entries[player]
		if current == entry and entry.token == token and #points >= 2 then
			local state = table.clone(entry.state)
			state.route = NavPath.simplify(points)
			state.segment = 1
			state.bestAlong, state.sinceBest = nil, 0 -- distances along the new route
			entry.state = state
		end
	end)
end

local probeParams = RaycastParams.new()
probeParams.FilterType = Enum.RaycastFilterType.Exclude
probeParams.RespectCanCollide = true
probeParams.IgnoreWater = true
local probeRefresh = 0

local function refreshProbe()
	local now = os.clock()
	if now - probeRefresh < 2 then
		return
	end
	probeRefresh = now
	local ignore: { Instance } = {}
	if folder then
		table.insert(ignore, folder)
	end
	local monsters = Workspace:FindFirstChild("Monsters")
	if monsters then
		table.insert(ignore, monsters)
	end
	for _, player in Players:GetPlayers() do
		if player.Character then
			table.insert(ignore, player.Character)
		end
	end
	probeParams.FilterDescendantsInstances = ignore
end

-- The ground under a map-relative point. With `refY` (world height of a body standing near the point) the first floor
-- under that height: owner 2026-12-08, a figure brought next to a player in a cave passage (the rock of the cliff
-- over it), under a bridge or in a building stands where the player stands, not on the roof over them.
local function groundAt(mapId: string, point: { x: number, z: number }, refY: number?): Vector3
	if refY then
		refreshProbe()
		local offset = offsetOf(mapId)
		local hit = Workspace:Raycast(
			Vector3.new(point.x + offset.X, refY + 4, point.z + offset.Z),
			Vector3.new(0, -16, 0),
			probeParams
		)
		if hit then
			return hit.Position
		end
	end
	return toWorld(point, mapId)
end

-- The height to look for the ground under `point` from: the player's or the figure's, whichever stands nearer it
-- (within NEAR_REF studs), else nil (the map's own floor).
local NEAR_REF = 24
local function refOf(mapId: string, point: { x: number, z: number }, bodies: { BasePart? }): number?
	local offset = offsetOf(mapId)
	local best, bestDist = nil :: number?, NEAR_REF
	for _, body in bodies do
		if body and body.Parent then
			local d =
				Vector3.new(body.Position.X - offset.X - point.x, 0, body.Position.Z - offset.Z - point.z).Magnitude
			if d <= bestDist then
				best, bestDist = body.Position.Y, d
			end
		end
	end
	return best
end

-- The NPC's figure: a clone of the kept one, else built (yields) and kept.
local function figureOf(npcId: string): Model?
	local template = templates[npcId]
	if template then
		return template:Clone()
	end
	local def = Npcs.get(npcId)
	local hairReady = ReplicatedStorage:FindFirstChild(BodyLooks.PARTS_FOLDER) ~= nil
	local model = def and NpcService.Figure(def) -- yields (avatar build)
	if model and hairReady and not templates[npcId] then
		templates[npcId] = model:Clone()
	end
	return model
end

local function spawnFigure(player: Player, entry: Entry, point: { x: number, z: number })
	removeFigure(entry)
	local token = entry.token
	local model = figureOf(entry.def.npc)
	if not model then
		-- the quest goes on without a figure (Logic/Companion: the escort counts at the goal)
		return
	end
	if entries[player] ~= entry or entry.token ~= token then
		-- dropped or rebuilt while the figure was being built
		model:Destroy()
		return
	end
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not humanoid or not root or not folder then
		model:Destroy()
		return
	end
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			part.Anchored = false
			part.CanCollide = part == root -- the root stands on the ground; group: never on players or monsters
			part.CanTouch = false
			part.CanQuery = false
			part.Massless = part ~= root
			part.CollisionGroup = GROUP
		end
	end
	humanoid.WalkSpeed = if entry.state.mode == "lead" then C.speedLead else C.speedFollow
	for _, state in OFF_STATES do
		humanoid:SetStateEnabled(state, false)
	end
	humanoid.BreakJointsOnDeath = false
	humanoid.RequiresNeck = false
	model.Name = `Companion_{player.UserId}`
	model:SetAttribute("CompanionOf", player.UserId)
	model:SetAttribute("CompanionNpc", entry.def.npc)
	model:SetAttribute("CompanionQuest", entry.quest)
	model:SetAttribute("CompanionPhase", entry.state.phase)
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	local ground = groundAt(entry.map, point, refOf(entry.map, point, { playerRoot(player) }))
	local stand = CFrame.new(ground + Vector3.new(0, humanoid.HipHeight + root.Size.Y / 2 + 0.2, 0))
	if entry.state.mode == "lead" and #entry.state.route >= 2 then
		-- Q-zasadzki: a leader appears turned the way its route goes (its wagon behind it)
		local along = NavPath.progress(entry.state.route, { x = point.x, y = 0, z = point.z }, 1).along
		local _, dx, dz = NavPath.at(entry.state.route, along)
		if math.abs(dx) + math.abs(dz) > 0.1 then
			stand = CFrame.lookAt(stand.Position, stand.Position + Vector3.new(dx, 0, dz))
		end
	end
	model:PivotTo(stand)
	model.Parent = folder
	-- a part no rigid joint holds to the root would fall off the walking figure: it is welded where it stands
	-- (owner 2026-12-08: the outfit's pieces lay on the ground under Dobiesław)
	local held: { [BasePart]: boolean } = { [root] = true }
	for _, part in root:GetConnectedParts(true) do
		held[part] = true
	end
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") and not held[part] then
			local weld = Instance.new("WeldConstraint")
			weld.Name = "CompanionHold"
			weld.Part0 = root
			weld.Part1 = part
			weld.Parent = part
		end
	end
	pcall(function()
		root:SetNetworkOwner(nil)
	end)
	entry.model, entry.humanoid, entry.root = model, humanoid, root
	entry.lastPos = root.Position
	if entry.state.mode == "lead" then
		buildRoute(player, entry)
		-- Q-zasadzki: the escort's wagon, straight behind the figure
		local objective = entry.objective
		if objective and objective.wagon and wagonFolder then
			local look = Vector3.new(stand.LookVector.X, 0, stand.LookVector.Z)
			look = if look.Magnitude > 0.1 then look.Unit else Vector3.new(0, 0, -1)
			local behind = toFlat(stand.Position - look * C.wagonBack, entry.map)
			local floor = groundAt(entry.map, behind, stand.Position.Y)
			entry.wagon = QuestWagon.new(wagonFolder, CFrame.lookAt(floor, floor + look), `QuestWagon_{player.UserId}`)
		end
	end
end

local function teleport(player: Player, entry: Entry, point: { x: number, z: number })
	local root, humanoid, model = entry.root, entry.humanoid, entry.model
	if not root or not humanoid or not model then
		return
	end
	local ground = groundAt(entry.map, point, refOf(entry.map, point, { playerRoot(player), root }))
	model:PivotTo(CFrame.new(ground + Vector3.new(0, humanoid.HipHeight + root.Size.Y / 2 + 0.2, 0)))
	root.AssemblyLinearVelocity = Vector3.zero
	root.AssemblyAngularVelocity = Vector3.zero
	entry.path, entry.pathTarget = nil, nil
	entry.lastPos = root.Position
	entry.lyingSince = nil
end

-- Stands a figure that lies (tipped over against something) back up on the spot after LYING_SECONDS.
local function keepUpright(player: Player, entry: Entry, now: number)
	local root, humanoid = entry.root, entry.humanoid
	if not root or not humanoid then
		entry.lyingSince = nil
		return
	end
	if root.CFrame.UpVector.Y >= UPRIGHT then
		entry.lyingSince = nil
		return
	end
	local since = entry.lyingSince
	if not since then
		entry.lyingSince = now
		return
	end
	if now - since >= LYING_SECONDS then
		teleport(player, entry, toFlat(root.Position, entry.map))
		humanoid:ChangeState(Enum.HumanoidStateType.GettingUp)
	end
end

-- Movement ------------------------------------------------------------------------------------------------------------

-- Studio Play 2026-12-08: the risers of a staircase are walls to a level ray, and the leader steered off the Great
-- Stairs and stood under the terrace. A hit is a step when a ray STEP_RISE higher, from the same point, passes it by
-- more than STEP_DEPTH (a wall stops both at the same distance).
local STEP_RISE = 1.6
local STEP_DEPTH = 1
local function isStep(origin: Vector3, direction: Vector3, hit: RaycastResult): boolean
	local over = Workspace:Raycast(origin + Vector3.new(0, STEP_RISE, 0), direction, probeParams)
	return over == nil or over.Distance > hit.Distance + STEP_DEPTH
end

local function blocked(root: BasePart, humanoid: Humanoid, dx: number, dz: number, reach: number): boolean
	local direction = Vector3.new(dx, 0, dz) * reach
	local feet = root.Position.Y - root.Size.Y / 2 - humanoid.HipHeight
	for _, y in { feet + 1.5, root.Position.Y } do
		local origin = Vector3.new(root.Position.X, y, root.Position.Z)
		local hit = Workspace:Raycast(origin, direction, probeParams)
		if hit and hit.Normal.Y < 0.6 and not isStep(origin, direction, hit) then
			return true
		end
	end
	return false
end

-- Walks towards `goal` around obstacles (Logic/Steer, like Entities/Monster.steerTo).
local function steerTo(entry: Entry, goal: Vector3)
	local root, humanoid = entry.root, entry.humanoid
	if not root or not humanoid then
		return
	end
	local from = root.Position
	local offset = Vector3.new(goal.X - from.X, 0, goal.Z - from.Z)
	local dist = offset.Magnitude
	local reach = math.min(dist, Combat.steerLookAhead + root.Size.Z / 2)
	if dist < 2 or reach < 1 then
		humanoid:MoveTo(goal)
		return
	end
	refreshProbe()
	local now = os.clock()
	local prefer = if now < entry.detourUntil then entry.detourSide else nil
	local dx, dz, side = Steer.choose(offset.X, offset.Z, function(x, z)
		return blocked(root, humanoid, x, z, reach)
	end, prefer)
	if side == 0 then
		humanoid:MoveTo(goal)
		return
	end
	entry.detourSide = side
	entry.detourUntil = now + Combat.steerHold
	humanoid:MoveTo(from + Vector3.new(dx, 0, dz) * (reach + 2))
end

-- Follow: a path towards the target point (recomputed at most every pathEvery seconds), then the waypoints.
local function followTo(entry: Entry, target: Vector3)
	local root = entry.root
	if not root then
		return
	end
	local now = os.clock()
	local moved = entry.pathTarget == nil or (entry.pathTarget :: Vector3 - target).Magnitude > 4
	if moved and not entry.computing and now - entry.pathAt >= C.pathEvery then
		entry.computing = true
		entry.pathAt = now
		local token = entry.token
		local from = root.Position
		task.spawn(function()
			local waypoints = findPath(from, target)
			if entry.token ~= token then
				return
			end
			entry.computing = false
			entry.path = waypoints
			entry.pathIndex = 2
			entry.pathTarget = target
		end)
	end
	local path = entry.path
	if path then
		while entry.pathIndex <= #path do
			local waypoint = path[entry.pathIndex]
			local flatGap = Vector3.new(waypoint.X - root.Position.X, 0, waypoint.Z - root.Position.Z).Magnitude
			if flatGap > WAYPOINT_REACH then
				break
			end
			entry.pathIndex += 1
		end
		local waypoint = path[entry.pathIndex]
		if waypoint then
			if entry.humanoid and waypoint.Y > root.Position.Y + 1.5 then
				entry.humanoid.Jump = true
			end
			steerTo(entry, waypoint)
			return
		end
	end
	steerTo(entry, target)
end

-- Stops; with `face` (map-relative) it turns towards that point (a leader waiting for the player).
local function stand(entry: Entry, face: { x: number, z: number }?)
	local root, humanoid = entry.root, entry.humanoid
	if not root or not humanoid then
		return
	end
	humanoid:MoveTo(root.Position)
	if face then
		local offset = offsetOf(entry.map)
		local look = Vector3.new(face.x + offset.X - root.Position.X, 0, face.z + offset.Z - root.Position.Z)
		if look.Magnitude > 0.5 then
			local wanted = CFrame.lookAt(root.Position, root.Position + look)
			if root.CFrame.LookVector:Dot(wanted.LookVector) < 0.98 then
				root.CFrame = wanted
			end
		end
	end
end

-- Ambush (Q-zasadzki) ---------------------------------------------------------------------------------------------------

local AR = Ambush.Rules
local WAGON_LOOK = 4 -- studs between the wagon's centre and the trail point it turns towards
local TRAIL_JUMP = 15 -- the figure moved farther than this in one tick: the trail starts again
local TRAIL_MAX = 80

local function flatDistance(a: Vector3, b: Vector3): number
	return Vector3.new(a.X - b.X, 0, a.Z - b.Z).Magnitude
end

local function ambushKey(entry: Entry, node: number): string
	return `{entry.quest}#{node}`
end

-- The world ground points of an ambush's cover, its centre and the road's direction there.
local function coverPoints(entry: Entry, def: Ambush.Def): ({ Vector3 }, Vector3, Vector3)
	local nodes: { NavPath.Point } = entry.state.nodes or {}
	local index = def.at + 1
	local node: NavPath.Point = nodes[index] or { x = 0, y = 0, z = 0 }
	local dir = Ambush.direction(nodes, index)
	local list = {}
	for _, c in Ambush.covers(node, dir) do
		table.insert(list, toWorld(c, entry.map))
	end
	return list, toWorld(node, entry.map), Vector3.new(dir.x, 0, dir.z)
end

-- The cover of every ambush of the escort stands while the player has it (the same bushes for everyone).
local function showCovers(player: Player, entry: Entry)
	local objective = entry.objective
	if entry.state.mode ~= "lead" or not objective or not objective.ambush then
		return
	end
	for _, def in Ambush.list(objective) do
		local key = ambushKey(entry, def.at + 1)
		if not table.find(entry.covers, key) then
			local points = coverPoints(entry, def)
			AmbushService.ShowCovers(key, player, points, def.cover or "bush")
			table.insert(entry.covers, key)
		end
	end
end

local function hideCovers(player: Player, entry: Entry)
	for _, key in entry.covers do
		AmbushService.HideCovers(key, player)
	end
	table.clear(entry.covers)
end

-- Where the escorted body stands: the wagon, else the figure.
local function bodyPosition(entry: Entry): Vector3?
	local wagon = entry.wagon
	if wagon then
		return wagon.at.Position
	end
	local root = entry.root
	return if root then root.Position else nil
end

-- Ends the player's fight (won: one more ambush behind it); the wagon back on its wheels, the bar gone.
local function endFight(player: Player, entry: Entry, won: boolean)
	local key = entry.fightKey
	if not key then
		return
	end
	AmbushService.Leave(key, player)
	entry.fightKey = nil
	entry.guard = nil
	if entry.bar then
		entry.bar.gui:Destroy()
		entry.bar = nil
	end
	if entry.bow then
		entry.bow:Destroy()
		entry.bow = nil
	end
	entry.left, entry.aim = 0, nil
	if won then
		entry.won += 1
	end
	if entry.wagon then
		QuestWagon.tip(entry.wagon, false)
	end
end

-- 2026-12-31: the companion beside its wagon takes a bow for the fight (AmbushService.stepAllies shoots it).
local BOW = "bow_1"
local function takeBow(entry: Entry)
	local model = entry.model
	local def = Items.get(BOW)
	if not model or not def or entry.bow then
		return
	end
	local ok, held = pcall(WeaponBuild.attach, model, def.type, Color3.fromHex("#C9A45C"), "CompanionBow", def)
	if not ok or typeof(held) ~= "Instance" then
		return -- it shoots without one: never a stuck fight
	end
	local parts = held:GetDescendants()
	table.insert(parts, held)
	for _, part in parts do
		if part:IsA("BasePart") then
			part.Anchored = false
			part.CanCollide = false
			part.CanTouch = false
			part.CanQuery = false
			part.Massless = true
		end
	end
	entry.bow = held
end

-- The body reached its next ambush point: the wagon overturns and the player joins the fight there.
local function startFight(player: Player, entry: Entry)
	local objective = entry.objective
	local def = objective and Ambush.nextDef(objective, entry.won)
	local quest = questOf(entry.quest)
	if not def or not quest or entry.fightKey then
		return
	end
	local covers, centre, dir = coverPoints(entry, def)
	local key = ambushKey(entry, def.at + 1)
	local joined = AmbushService.Join(key, player, {
		quest = entry.quest,
		level = quest.level,
		map = entry.map,
		def = def,
		centre = centre,
		dir = dir,
		covers = covers,
	}, {
		position = function(): Vector3?
			return bodyPosition(entry)
		end,
		radius = if entry.wagon then 4.5 else 2,
		-- (an escorted companion is the body itself: it does not fight)
		ally = if entry.wagon
			then function(): Model?
				return entry.model
			end
			else nil,
	})
	if not joined then
		entry.won += 1 -- it cannot run here: never a stuck escort
		return
	end
	entry.fightKey = key
	entry.guard = Ambush.newGuard()
	local adornee: BasePart? = if entry.wagon
		then entry.wagon.root
		else (entry.model and entry.model:FindFirstChild("Head") :: BasePart?) or entry.root
	if adornee then
		entry.bar = QuestWagon.newBar(adornee, if entry.wagon then 7.5 else 3)
	end
	if entry.wagon then
		QuestWagon.tip(entry.wagon, true)
		takeBow(entry)
	end
	Net.Fire(player, "Toast", if entry.wagon then "quest.ambush.startWagon" else "quest.ambush.start", {
		npc = `@npc.{entry.def.npc}.name`,
	}, "warning")
end

-- One tick of the player's fight: the raider blows on the body, its player away, won or lost. True = lost.
local function stepFight(player: Player, entry: Entry, playerAt: Vector3?, dt: number): boolean
	local key = entry.fightKey
	local guard = entry.guard
	if not key or not guard then
		return false
	end
	local status = AmbushService.Poll(key, player)
	if not status or status.fight.phase == "won" then
		-- won (a fight gone without a win counts as won too: never a stuck escort)
		endFight(player, entry, true)
		Net.Fire(player, "Toast", "quest.ambush.won", nil, "success")
		return false
	end
	entry.left, entry.aim = status.left, status.aim
	local body = bodyPosition(entry)
	local far = playerAt == nil or body == nil or flatDistance(playerAt, body) > AR.fail.far
	local nextGuard, failed = Ambush.stepGuard(guard, { dt = dt, blows = status.blows, far = far })
	entry.guard = nextGuard
	if entry.bar then
		QuestWagon.setBar(entry.bar, Ambush.percent(nextGuard))
	end
	if failed then
		endFight(player, entry, false)
		Net.Fire(player, "Toast", "quest.ambush.lost", nil, "error")
		return true
	end
	return false
end

-- The point `back` studs behind the head of the trail (nil when the trail is shorter).
local function trailPoint(trail: { Vector3 }, back: number): Vector3?
	local walked = 0
	for i = #trail, 2, -1 do
		local a, b = trail[i], trail[i - 1]
		local segment = flatDistance(a, b)
		if segment > 0 and walked + segment >= back then
			return a:Lerp(b, (back - walked) / segment)
		end
		walked += segment
	end
	return nil
end

-- The wagon rolls wagonBack studs behind the figure along the trail it walked, turned the way it goes and tilted with
-- the ground; a short linear tween per tick, never a jump unless the figure jumped.
local function rollWagon(entry: Entry, moved: number)
	local wagon, root = entry.wagon, entry.root
	if not wagon or not root or entry.fightKey then
		return
	end
	local here = root.Position
	local trail = entry.trail
	local last: Vector3? = trail[#trail]
	if last and flatDistance(last, here) > TRAIL_JUMP then
		table.clear(trail)
		last = nil
	end
	if not last or flatDistance(last, here) >= 0.5 then
		table.insert(trail, here)
	end
	while #trail > TRAIL_MAX do
		table.remove(trail, 1)
	end
	local back = C.wagonBack
	local target = trailPoint(trail, back)
	local ahead = trailPoint(trail, back - WAGON_LOOK)
	if not target or not ahead then
		-- the trail is too short yet: straight behind the figure
		local look = root.CFrame.LookVector
		local forward = Vector3.new(look.X, 0, look.Z)
		forward = if forward.Magnitude > 0.1 then forward.Unit else Vector3.new(0, 0, -1)
		target = here - forward * back
		ahead = here - forward * (back - WAGON_LOOK)
	end
	local mapId = entry.map
	local ground = groundAt(mapId, toFlat(target :: Vector3, mapId), here.Y)
	local front = groundAt(mapId, toFlat(ahead :: Vector3, mapId), here.Y)
	local face = front - ground
	-- 2026-12-31: the horse goes on the trail itself, on its own ground, between the figure and the wagon
	local horse: CFrame? = nil
	local hoof = trailPoint(trail, back - QuestWagon.HORSE_AHEAD)
	local nose = trailPoint(trail, back - QuestWagon.HORSE_AHEAD - WAGON_LOOK)
	if hoof and nose then
		local under = groundAt(mapId, toFlat(hoof, mapId), here.Y)
		local look = groundAt(mapId, toFlat(nose, mapId), here.Y) - under
		if Vector3.new(look.X, 0, look.Z).Magnitude > 0.2 then
			horse = CFrame.lookAt(under, under + look)
		end
	end
	local at = if Vector3.new(face.X, 0, face.Z).Magnitude > 0.2
		then CFrame.lookAt(ground, ground + face)
		else CFrame.new(ground) * wagon.at.Rotation
	if flatDistance(wagon.at.Position, ground) > 25 then
		QuestWagon.snap(wagon, at)
	else
		QuestWagon.moveTo(wagon, at, C.tick, moved > 0.2, horse)
	end
end

-- Lifecycle -----------------------------------------------------------------------------------------------------------

local function remove(player: Player)
	local entry = entries[player]
	if not entry then
		return
	end
	endFight(player, entry, false)
	hideCovers(player, entry)
	removeFigure(entry)
	entries[player] = nil
	publish(player, nil)
end

local function create(player: Player, char: Types.CharacterData, want: Companion.Want)
	local def = want.def
	local from = Companion.fromOf(def)
	if not from then
		return
	end
	local quest = questOf(want.quest)
	local objective = if def.mode == "lead" and quest then Companion.escortOf(quest) else nil
	-- back for the objectives after a done escort (relog, another map): it joins as a follower, never leads again
	local escortDone = objective ~= nil and Companion.escortDone(quest, progressOf(char, want.quest))
	tokens += 1
	local entry: Entry = {
		quest = want.quest,
		kind = want.kind,
		def = def,
		map = def.map,
		state = Companion.newState(def, from, objective, escortDone),
		pathIndex = 1,
		pathAt = 0,
		computing = false,
		detourUntil = 0,
		token = tokens * 1000,
		objective = objective,
		trail = {},
		won = 0,
		left = 0,
		covers = {},
	}
	entries[player] = entry
	showCovers(player, entry)
	local root = playerRoot(player)
	if mapOf(player, char) == def.map and root and Companion.spawnNow(entry.state, toFlat(root.Position, def.map)) then
		-- the build yields: Refresh runs in the loop of every player's companion
		task.spawn(spawnFigure, player, entry, Companion.spawnPoint(entry.state, toFlat(root.Position, def.map)))
	else
		local state = table.clone(entry.state)
		state.phase = "back"
		entry.state = state
	end
	publish(player, entry)
	log:debug("%s: %s with %s (%s)", player.Name, def.npc, want.quest, def.mode)
end

-- Makes the companion match the character's active quests (Logic/Companion.want): creates, swaps or removes it.
-- When the companion's objectives are done while its quest still runs, it stays a moment (phase "arrived").
function CompanionService.Refresh(player: Player)
	if not started then
		return
	end
	local char = PlayerStateService.HasState(player) and character(player)
	if not char then
		remove(player)
		return
	end
	local entry = entries[player]
	if entry and entry.def.meet and entry.model and questActive(char, entry.quest) then
		return -- it stays until it reaches the NPC's own place (Companion.step "meet"), the objectives done or not
	end
	-- where the player stands: a companion that can walk with them there goes first (Logic/Companion.want)
	local root = playerRoot(player)
	if not root and entry then
		-- no body for a moment (respawn, loading): the companion stays while its objectives are open
		local quest = questOf(entry.quest)
		if quest and Companion.openIn(entry.def, quest.objectives, progressOf(char, entry.quest)) then
			return
		end
	end
	local mapId = mapOf(player, char)
	local where: Companion.Where? = if root
		then {
			map = mapId,
			x = toFlat(root.Position, mapId).x,
			z = toFlat(root.Position, mapId).z,
			current = if entry then entry.quest else nil,
		}
		else nil
	local want = Companion.want(char.quests, char.level, nil, where)
	if entry and want and entry.quest == want.quest and entry.def == want.def then
		return
	end
	if entry then
		if not want and questActive(char, entry.quest) and entry.model then
			if entry.state.phase ~= "arrived" then
				local state = table.clone(entry.state)
				state.phase = "arrived"
				state.arrivedAt = os.clock()
				entry.state = state
				publish(player, entry)
			end
			return
		end
		remove(player)
	end
	if want then
		create(player, char, want)
	end
end

local function apply(player: Player, entry: Entry, action: Companion.Action)
	local kind = action.kind
	local point = action.to
	if kind == "walk" and point then
		if entry.humanoid then
			-- a leader keeps leadGap in front of the player (Logic/Companion.leadSpeed, owner 2026-12-11)
			-- Q-zasadzki: a wagon never runs (it rolls at the player's walking speed at most)
			entry.humanoid.WalkSpeed = if action.speed and entry.wagon
				then math.min(action.speed, C.speedMatch)
				elseif action.speed then action.speed
				elseif entry.state.mode == "lead" and not action.hurry then C.speedLead
				else C.speedFollow
		end
		local target = toWorld(point, entry.map)
		if entry.state.mode == "follow" or entry.state.phase == "arrived" or action.repath then
			followTo(entry, target)
		else
			steerTo(entry, target)
		end
	elseif kind == "teleport" and point then
		teleport(player, entry, point)
	elseif kind == "spawn" and point then
		-- the build yields: never in the loop that moves every player's companion
		task.spawn(spawnFigure, player, entry, point)
	elseif kind == "ambush" then
		stand(entry)
		startFight(player, entry)
	elseif kind == "arrived" then
		stand(entry)
		QuestEvents.fire(player, "escort", { npc = entry.def.npc, quest = entry.quest })
	elseif kind == "reset" then
		removeFigure(entry)
	elseif kind == "despawn" then
		removeFigure(entry)
		if entry.state.phase == "arrived" then
			entries[player] = nil
			publish(player, nil)
		end
	else
		stand(entry, action.face)
	end
end

-- Owner 2026-12-27: a companion with `meet` walks on over the border of its NPC's own map. Its flat points are then
-- relative to that map (the start is moved over; a follower has no others).
local function moveMap(entry: Entry, mapId: string)
	if entry.map == mapId or not Companion.walksOn(entry.def, mapId) then
		return
	end
	local old, new = offsetOf(entry.map), offsetOf(mapId)
	local state = table.clone(entry.state)
	state.from = { x = state.from.x + old.X - new.X, z = state.from.z + old.Z - new.Z }
	entry.state = state
	entry.map = mapId
	entry.path, entry.pathTarget = nil, nil
end

local function tick(player: Player, entry: Entry, now: number)
	local char = PlayerStateService.HasState(player) and character(player)
	if not char or not questActive(char, entry.quest) then
		remove(player)
		return
	end
	local mapId = mapOf(player, char)
	moveMap(entry, mapId)
	local root = playerRoot(player)
	-- a figure removed from the world or fallen through it: put it back next to the player
	if entry.model and (not entry.model.Parent or not entry.root or not entry.root.Parent) then
		removeFigure(entry)
		if entry.state.phase ~= "arrived" then
			-- gone: a following one comes back next to the player, a leading one waits at its start
			local lost = table.clone(entry.state)
			lost.phase = "back"
			lost.segment = 1
			lost.walking = false
			entry.state = lost
		end
	end
	if entry.root and root and entry.root.Position.Y < root.Position.Y - FALL_DEPTH then
		teleport(player, entry, Companion.toward(toFlat(root.Position, entry.map), entry.state.from, C.followDist))
	end
	keepUpright(player, entry, now)
	-- Q-zasadzki: the fight of the player's escort (the body gone = lost)
	local dt = now - (entry.lastTick or now)
	entry.lastTick = now
	if entry.fightKey then
		if not entry.model then
			endFight(player, entry, false)
		elseif stepFight(player, entry, if root then root.Position else nil, dt) then
			local failed, failAction = Companion.fail(entry.state)
			entry.state = failed
			apply(player, entry, failAction)
			publish(player, entry)
			return
		end
	end
	local figureRoot = entry.root
	local moved = 1
	if figureRoot and entry.lastPos then
		local delta = figureRoot.Position - (entry.lastPos :: Vector3)
		moved = Vector3.new(delta.X, 0, delta.Z).Magnitude
	end
	if figureRoot then
		entry.lastPos = figureRoot.Position
	end
	local quest = questOf(entry.quest)
	local progress = progressOf(char, entry.quest)
	local finished = quest ~= nil
		and entry.state.mode == "follow"
		and not entry.def.meet
		and Companion.duringDone(entry.def, quest.objectives, progress)
	local more = quest ~= nil and entry.state.mode == "lead" and Companion.moreAfterEscort(quest, progress)
	local mode = entry.state.mode
	local state, action = Companion.step(entry.state, {
		figure = if figureRoot then toFlat(figureRoot.Position, entry.map) else nil,
		player = if root then toFlat(root.Position, entry.map) else { x = 0, z = 0 },
		alive = root ~= nil and not ResourceService.IsDead(player),
		sameMap = mapId == entry.map,
		moved = moved,
		inCombat = ResourceService.InCombat(player),
		now = now,
		finished = finished,
		meet = Companion.meetOf(entry.def, entry.map),
		more = more,
		hold = entry.fightKey ~= nil,
		ambushNode = if entry.objective then Ambush.nextNode(entry.objective, entry.won) else nil,
		smooth = entry.objective ~= nil and entry.objective.wagon == true,
	})
	entry.state = state
	if state.mode ~= mode and entry.humanoid then
		entry.humanoid.WalkSpeed = if state.mode == "lead" then C.speedLead else C.speedFollow
	end
	-- without a figure (none could be built) movement does nothing; the quest goes on
	if entry.fightKey and entry.aim and action.kind ~= "ambush" then
		-- it turns to the foe it shoots at, not to the player
		action = table.clone(action)
		action.face = toFlat(entry.aim, entry.map) :: any
	end
	apply(player, entry, action)
	if entry.state.mode == "lead" then
		rollWagon(entry, moved)
	elseif entry.wagon then
		QuestWagon.halt(entry.wagon)
	end
	if entries[player] == entry then
		local phase = if entry.fightKey then "ambush" else entry.state.phase
		if entry.signature ~= signatureOf(entry, phase, ambushView(entry)) then
			publish(player, entry)
		end
	end
end

-- Admin -----------------------------------------------------------------------------------------------------------------

-- /companion info: the companion of a player ({ npc, quest, phase, mode }) or nil.
function CompanionService.Info(player: Player): { npc: string, quest: string, phase: string, mode: string }?
	local entry = entries[player]
	if not entry then
		return nil
	end
	return {
		npc = entry.def.npc,
		quest = entry.quest,
		phase = entry.state.phase :: string,
		mode = entry.def.mode :: string,
	}
end

-- /companion reset: sends the companion back (a leading one waits at its start, a following one rejoins next to the
-- player). False without a companion.
function CompanionService.Reset(player: Player): boolean
	local entry = entries[player]
	if not entry then
		return false
	end
	endFight(player, entry, false)
	removeFigure(entry)
	local state = table.clone(entry.state)
	state.phase = "back"
	state.segment = 1
	state.walking = false
	state.stillFor = 0
	state.farFor = 0
	state.waitingDead = false
	state.arrivedAt = nil
	entry.state = state
	publish(player, entry)
	return true
end

function CompanionService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	AmbushService = registry.Get("AmbushService")
	CharacterService = registry.Get("CharacterService")
	NpcService = registry.Get("NpcService")
	ResourceService = registry.Get("ResourceService")
	ZoneService = registry.Get("ZoneService")
	WorldService = registry.Get("WorldService")
end

function CompanionService.Start()
	local world = Workspace:WaitForChild("World")
	local created = Instance.new("Folder")
	created.Name = "Companions"
	created.Parent = world
	folder = created
	local wagons = Instance.new("Folder")
	wagons.Name = "QuestWagons"
	wagons.Parent = world
	wagonFolder = wagons
	started = true

	CharacterService.CharacterEntered:Connect(function(player: Player)
		CompanionService.Refresh(player)
	end)
	CharacterService.CharacterLeaving:Connect(function(player: Player)
		remove(player)
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		local entry = entries[player]
		if entry then
			endFight(player, entry, false)
			hideCovers(player, entry)
			removeFigure(entry)
			entries[player] = nil
		end
	end)
	ZoneService.ZoneChanged:Connect(function(player: Player)
		CompanionService.Refresh(player)
	end)

	task.spawn(function()
		local lastReconcile = 0
		while true do
			task.wait(C.tick)
			local now = os.clock()
			if now - lastReconcile >= RECONCILE then
				lastReconcile = now
				for _, player in Players:GetPlayers() do
					if PlayerStateService.HasState(player) then
						local okRefresh, refreshErr = pcall(CompanionService.Refresh :: any, player)
						if not okRefresh then
							log:warn("refresh %s: %s", player.Name, tostring(refreshErr))
						end
					end
				end
			end
			-- a snapshot: building a figure yields, and other threads may add or drop entries meanwhile
			for player, entry in table.clone(entries) do
				if entries[player] == entry then
					local okTick, tickErr = pcall(tick :: any, player, entry, now)
					if not okTick then
						log:warn("tick %s: %s", player.Name, tostring(tickErr))
					end
				end
			end
		end
	end)
end

return CompanionService

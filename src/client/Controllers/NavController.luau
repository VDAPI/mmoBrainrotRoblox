--!strict
-- The guide (S25, DESIGN §23): one navigation target at a time (UI/NavTarget). "Guide" draws a path on the
-- ground to it and keeps the HUD bar up to date; "Walk" makes the character follow that path by itself, like a click
-- on the map in Margonem. A target on another map leads to the next portal on the route (Logic/MapRoute) and
-- recomputes itself after the teleport.
--   * Path: PathfindingService on the client (agent from the character), simplified by Logic/NavPath. The
--     client only knows the streamed world, so a far goal gets a partial path of at most Config.Nav.pathRange
--     studs towards it. Recomputed at the start, when the goal moves, when the player leaves the path (more than
--     Config.Nav.deviate studs) or reaches the end of a partial path, never more than once every
--     Config.Nav.recompute seconds and never every frame. Without a path: a straight line to the goal.
--   * Markers: a pool of Config.Nav.pool anchored, non-colliding, non-queryable parts every Config.Nav.spacing
--     studs on the first Config.Nav.ahead studs of the path, moved only when the player advances, plus a beacon
--     over the goal when it is close.
--   * Walk: Humanoid:MoveTo from waypoint to waypoint (jumps where the path jumps). Stopped by WASD / the
--     joystick, a jump, picking an attack target, opening a service window, a hit, death and teleports (a portal
--     on its own route excepted). Walking does
--     not leave combat: nothing changes on the server, it is ordinary movement.
--   * Arriving (Config.Nav.arrive, NPCs Config.Nav.arriveNpc) clears the target; a walk to an NPC ends facing
--     them with the "Talk [E]" hint.
--   * The hints name the interact key on PC only (owner S25: "Rozmawiaj [E]", "Podróżuj [E] dalej"). A phone or a
--     tablet has no E: it reads the `.touch` text without the key, and the prompt over the NPC, the portal or the
--     gate is the button to tap (UI-ZASADY §3, seams 2026-11-11).
-- /nav and /navdebug (admin) arrive through AdminClient.
-- Owner 2026-12-07 ("let me switch off Go from the game view; un-clicking the run does not work; it blocks on trees"):
--   * The walk shows a pill over the cast line (Hud/NavBar, "Stop"): a click stops it. So do Esc (before
--     the target and the menu, WindowManager.AddEscapeHandler), a click or a tap on the ground (TargetController
--     .OnGroundClick) and every movement key; a stop also cancels the last MoveTo (TargetController.Halt), so the
--     character never walks on to the old waypoint.
--   * The path comes from Util/PathAgent (agent radius 2, height 5, jumps). The walk skips waypoints it already passed
--     and watches for stalls (Logic/WalkStall): jump once, a new path, a step aside and a new path, then a new path
--     again; one more stall stops the walk with a short note.
-- 2026-12-15 (audit R01 nawigacja, owner accepted P1 + P2): one trail ("Szlak") and one target at a time, one button
-- "Idź do" everywhere (the tracker, the journal, the map's cards and ground menu, the boss and event panels).
--   * The story and tutorial guide (GuidePointerController) no longer draws its own straight chevrons: it only
--     suggests its target here (NavController.Suggest) while the player has not picked one of their own; a suggestion
--     the player closed (× or arrived) stays away until the story moves on.
--   * "Idź do" walks the whole route, also to another map: to the way out (Logic/MapRoute), through it (by itself when
--     the portal asks nothing: no area to pick, no warning; else it stops there with the "Travel [E]" hint) and on to
--     the target after the map change. The bar says the distance to the target itself, not to the portal.
--   * A monster's hit (the character's HP drops) stops the walk too, with a short note.
--   * The trail is warm lamp dust (#FFB35C, the cold-dusk look) on the next Config.Nav.ahead studs, gone behind the
--     player, and a column of light over the final target.
-- Open world S3 (audit R01 nawigacja P3-P6, 2026-12-17; the one world is the only layout since 2026-12-17): a target on another map follows MapRoute.route from the character itself
-- (since 2026-12-25 every target does, see below): the leg's goal is the route's next point, a road
-- bend or the way out, so the pathfinding and the walk go bend by bend along the road over the passes; the dust goes
-- on past the path's end along the road's next bends (`roadTail`). The map change on a walked way neither stops nor
-- delays the walk. UI/NavRoute gets the walk's time at the character's speed, the soft gate (a land behind a pass
-- above the character's level: the route still leads, the bar warns, one toast per target) and a faster wagon:
-- the bar's "Wagon" button walks to the wagoner of an unlocked outpost on this map (his own window does the rest;
-- no new remote, the server's checks stay as they are), shown when the target's land has an unlocked outpost too and
-- walk + ride + walk beats walking by Config.Nav.wagonGain seconds.
-- 2026-12-25 (owner: "Go to should walk along the paths, not take shortcuts and block on everything; the path is left
-- only when it has to be; a path some 2.5 times longer: take the shortcut"): every walk follows a plan, also inside one
-- map: Logic/MapRoute.route over the world's streets, roads, bridges and passes (Logic/RoadNet, from the same data the
-- ground is painted from). The plan is made once (in slices, no long frame) and walked bend by bend; a new one only for
-- a new target, one that moved, or a character pushed far off it. The pathfinding only leads from bend to bend, so a
-- cart or a fence on the road is walked round; a bend it cannot reach, or one the walk gets stuck before, is skipped
-- for the next, and only then the walk asks for a new plan and at last gives up.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Areas = require(ReplicatedStorage.Shared.Data.Areas)
local Config = require(ReplicatedStorage.Shared.Config)
local Device = require(script.Parent.Parent.UI.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudCover = require(script.Parent.Parent.UI.HudCover)
local Keybinds = require(script.Parent.Parent.UI.Keybinds)
local MapRoute = require(ReplicatedStorage.Shared.Logic.MapRoute)
local MapSketch = require(script.Parent.Parent.UI.MapSketch)
local MapTerrain = require(ReplicatedStorage.Shared.Logic.MapTerrain)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local NavPath = require(ReplicatedStorage.Shared.Logic.NavPath)
local NavRoute = require(script.Parent.Parent.UI.NavRoute)
local Outposts = require(ReplicatedStorage.Shared.Data.Outposts)
local NavTarget = require(script.Parent.Parent.UI.NavTarget)
local PathAgent = require(script.Parent.Parent.Util.PathAgent)
local Net = require(ReplicatedStorage.Shared.Net)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)
local Portals = require(ReplicatedStorage.Shared.Data.Portals)
local RoadNet = require(ReplicatedStorage.Shared.Logic.RoadNet)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)
local Toast = require(script.Parent.Parent.UI.Components.Toast)
local Wagon = require(ReplicatedStorage.Shared.Logic.Wagon)
local WalkStall = require(ReplicatedStorage.Shared.Logic.WalkStall)
local WorldLayout = require(ReplicatedStorage.Shared.Data.WorldLayout)
local WorldPos = require(script.Parent.Parent.UI.WorldPos)

local NavController = {
	Name = "NavController",
	Deps = { "TargetController", "WindowManager" },
}

local NAV = Config.Nav
local TICK = 0.1
local NPC_STAND = 5 -- studs in front of an NPC where the guide ends
local PORTAL_NEAR = 12 -- studs from a portal on the way that show the "Travel [E]" hint
local MOVE_TO_REFRESH = 1 -- seconds between MoveTo calls to the same waypoint (MoveTo gives up after 8 s)
local DEBUG_POOL = 80
local PORTAL_PAUSE = 0.6 -- seconds a walk stands at a portal before it goes through by itself
local PORTAL_REACH = 8 -- studs from a way out where a walk stops and goes through (inside Portals.PROMPT_RANGE)
local DUST = Color3.fromHex("#FFB35C") -- the trail's warm lamp light (audit R01 P5, the cold-dusk look)
local BEACON_HEIGHT = 60 -- studs of the column of light over the final target
local BEACON_ALPHA = 0.55
local BEACON_RANGE = 600 -- studs within which the column shows (about what the client streams)
local SLICE = 0.003 -- seconds of a frame the plan's making takes at most
local SLICE_FIRST = 0.006 -- ... while there is no plan to walk yet
local PLAN_OFF = 60 -- studs off the plan that ask for a new one
local PLAN_MOVED = 12 -- studs a target moves before a new plan
local PLAN_AGAIN = 3 -- seconds between two plans at least
local VIA_REACH = 120 -- studs from a target's own way (`via`) within which the plan goes along it
local LEG_MAX = 160 -- studs: straight stretches of road are walked in legs up to this long
local TAIL_STEP = 20 -- studs between the ground heights of the dust past the leg
local SKIPS = 3 -- bends in a row the walk may skip when stuck before it plans anew
local RESUME_DELAY = 1 -- seconds after a map change before a walk through a portal goes on

local scope = Fusion.scoped(Fusion)
local TargetController: any
local WindowManager: any
local player = Players.LocalPlayer

type Point = NavPath.Point

-- Guide state of the current target.
local points: { Point } = {}
local partial = false -- the path ends short of the goal (pathRange or no path found)
local straight = false -- no path: a straight line
local spot: Vector3? = nil -- where the path ends when the goal itself has no room for the body (PathAgent)
local segment = 1
local goalKey = ""
local goalWorld: Vector3? = nil
local finalGoal = false
local lastCompute = -math.huge
local computing = false
local token = 0
local lastAlong = -math.huge
local markersDirty = true
local hinted = ""
local recomputes: { number } = {}
local debugOn = false
local rawPoints: { Vector3 } = {}

-- Walking state.
local walkIndex = 2
local walkIssuedAt = -math.huge
local walkIssuedIndex = 0
local pathVersion = 0 -- a new path is progress for the stall watch
local stall = WalkStall.new()
local sidestepUntil = -math.huge -- stepping aside (stuck), no waypoint MoveTo until then
local sidestepFlip = false
local STALL: WalkStall.Params = { window = NAV.stallTime, gain = NAV.stallGain, recover = NAV.stallRecover }
-- A walk across maps: the map it goes on after the portal (nil = none) and from when; the way out being used now.
local resumeOn: string? = nil
local resumeAt = -math.huge
local travelling: string? = nil -- the portal id asked to travel by itself (one request per portal)
-- Open world S1 (Logic/MapRoute kind "way"): the map a walk is crossing into on a walked way. No portal there: the
-- walk goes on past the switch point and the map change (RegionWatcherService) neither stops nor delays it.
local wayTo: string? = nil
-- The plan (MapRoute.route, straight stretches joined): its first point is behind the character, the second the leg
-- walked now. For what it was made (`routeKey`, `routeGoal`), when, and whether one is being made (`planToken` drops it).
local route: { MapRoute.Waypoint }? = nil
local routeKey = ""
local routeGoal = Vector3.zero
local routeAt = -math.huge
local planning = false
local planToken = 0
local barAt = -math.huge -- when the bar's extras were last counted
local skipped = 0 -- bends skipped in a row, and whether a new plan was tried after them
local replanned = false
local targetWorld: Vector3? = nil -- the target itself when it stands in this world (the column of light)
local roadTail: { Point } = {}
local legPoint: MapRoute.Waypoint? = nil -- the plan's point the path was computed to
local warnedKey = ""
-- The story's suggestion (Suggest): whether the target now is one, its key, and the one the player closed.
local suggestKey = ""
local mutedKey: string? = nil

local folder: Folder? = nil
local pool: { BasePart } = {}
local beacon: BasePart? = nil
local debugPool: { BasePart } = {}

local function root(): BasePart?
	local character = player.Character
	return character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function humanoid(): Humanoid?
	local character = player.Character
	return character and character:FindFirstChildOfClass("Humanoid")
end

local function currentMap(): string?
	return State.Get({ "character", "location", "map" })
end

local function offsetOf(mapId: string): Vector3
	local map = Maps.get(mapId)
	return if map then Vector3.new(map.offset.x, map.offset.y, map.offset.z) else Vector3.zero
end

local function isOpen(mapId: string): boolean
	return MapSketch.isBuilt(mapId)
end

local function toPoint(v: Vector3, jump: boolean?): Point
	return { x = v.X, y = v.Y, z = v.Z, jump = jump }
end

local function toVector(p: Point): Vector3
	return Vector3.new(p.x, p.y, p.z)
end

local function flat(a: Vector3, b: Vector3): number
	return Vector3.new(a.X - b.X, 0, a.Z - b.Z).Magnitude
end

local function worldFolder(): Folder
	if folder and folder.Parent then
		return folder
	end
	local created = Instance.new("Folder")
	created.Name = "VaelthornNav"
	created.Parent = Workspace
	folder = created
	return created
end

local function newMarker(name: string, size: Vector3, color: Color3, shape: Enum.PartType?): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Size = size
	part.Shape = shape or Enum.PartType.Block
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Material = Enum.Material.Neon
	part.Color = color
	part.Transparency = 1
	part.Parent = worldFolder()
	return part
end

local function ensurePool()
	if #pool > 0 and pool[1].Parent then
		return
	end
	table.clear(pool)
	-- 2026-12-15 (audit P5, minimum): warm lamp dust instead of gold diamonds, a column of light over the target
	for i = 1, NAV.pool do
		table.insert(pool, newMarker(`Step{i}`, Vector3.new(0.7, 0.7, 0.7), DUST, Enum.PartType.Ball))
	end
	local column = newMarker("Beacon", Vector3.new(BEACON_HEIGHT, 1.4, 1.4), DUST, Enum.PartType.Cylinder)
	local light = Instance.new("PointLight")
	light.Color = DUST
	light.Range = 14
	light.Brightness = 1.5
	light.Enabled = false
	light.Parent = column
	beacon = column
end

local function showBeacon(on: boolean)
	local column = beacon
	if not column then
		return
	end
	column.Transparency = if on then BEACON_ALPHA else 1
	local light = column:FindFirstChildOfClass("PointLight")
	if light then
		light.Enabled = on
	end
end

local function hideMarkers()
	for _, part in pool do
		part.Transparency = 1
	end
	showBeacon(false)
end

-- Ground height at a world XZ, or nil without ground. The terrain first (portal arches, roofs and NPCs would
-- lift the point), the rest of the world when no terrain is there. Indoors (caves, dungeons) the ray starts just
-- above `refY` so it does not hit the ceiling. Water is reported as such (Resolve skips it).
local terrainParams = RaycastParams.new()
terrainParams.FilterType = Enum.RaycastFilterType.Include
terrainParams.IgnoreWater = false
local worldParams = RaycastParams.new()
worldParams.FilterType = Enum.RaycastFilterType.Exclude
worldParams.IgnoreWater = false
local function indoors(): boolean
	local map = Maps.get(currentMap() or "")
	return map ~= nil and (map.biome == "cave" or map.biome == "crypt" or map.biome == "dungeon")
end
local function ground(x: number, z: number, refY: number): (number?, Enum.Material?)
	local inside = indoors()
	local from = if inside then refY + 5 else refY + 200
	-- S48: caves on the engine know their floor (a ramp higher than 5 studs would start the ray in rock)
	local mapId = currentMap()
	local map = Maps.get(mapId or "")
	if inside and map and mapId then
		local floor = MapTerrain.height(mapId, x - map.offset.x, z - map.offset.z)
		if floor then
			from = map.offset.y + floor + 5
		end
	end
	-- 2026-12-08: a walk-in cave's passage or hall (the cliff over it would catch the ray), unless one stands over it
	local below = false
	if not inside and map and mapId then
		local floor, roof = MapTerrain.tunnelFloor(mapId, x - map.offset.x, z - map.offset.z)
		if floor and roof and refY < map.offset.y + floor + roof then
			from = map.offset.y + floor + 5
			below = true
		end
	end
	local length = if inside or below then 40 else 420
	terrainParams.FilterDescendantsInstances = { Workspace.Terrain }
	local hit = Workspace:Raycast(Vector3.new(x, from, z), Vector3.new(0, -length, 0), terrainParams)
	if not hit then
		local ignore: { Instance } = { worldFolder() }
		if player.Character then
			table.insert(ignore, player.Character)
		end
		local monsters = Workspace:FindFirstChild("Monsters")
		if monsters then
			table.insert(ignore, monsters)
		end
		worldParams.FilterDescendantsInstances = ignore
		hit = Workspace:Raycast(Vector3.new(x, from, z), Vector3.new(0, -length, 0), worldParams)
	end
	if not hit then
		return nil, nil
	end
	return hit.Position.Y, hit.Material
end

local function placeMarkers(rootPosition: Vector3)
	ensurePool()
	if Fusion.peek(HudCover.Scene) then
		hideMarkers() -- 2026-12-29: no trail in a story scene's picture
		return
	end
	local progress = NavPath.progress(points, toPoint(rootPosition), segment)
	local shown = points
	if #roadTail > 0 and not partial then
		-- S3: the dust goes on along the road past the leg's goal (the path is a prefix: `along` stays valid)
		shown = table.clone(points)
		table.move(roadTail, 1, #roadTail, #shown + 1, shown)
	end
	local markers = NavPath.markers(shown, progress.along, NAV.spacing, NAV.ahead, #pool)
	for i, part in pool do
		local marker = markers[i]
		if marker then
			local y = marker.y
			if straight then
				y = ground(marker.x, marker.z, rootPosition.Y) or (rootPosition.Y - 2.5)
			end
			part.CFrame = CFrame.new(marker.x, y + 0.45, marker.z)
			-- the dust fades out towards the trail's far end (nearest the player brightest)
			part.Transparency = 0.1 + 0.6 * (i - 1) / math.max(#markers, 1)
		else
			part.Transparency = 1
		end
	end
	local goal = targetWorld
	local column = beacon
	if column then
		if goal and flat(goal, rootPosition) <= BEACON_RANGE then
			local y = ground(goal.X, goal.Z, goal.Y) or goal.Y
			column.CFrame = CFrame.new(goal.X, y + BEACON_HEIGHT / 2, goal.Z) * CFrame.Angles(0, 0, math.rad(90))
			showBeacon(true)
		else
			showBeacon(false)
		end
	end
	lastAlong = progress.along
	markersDirty = false
end

local function showDebug()
	for i, part in debugPool do
		local at = rawPoints[i]
		if debugOn and at then
			part.CFrame = CFrame.new(at + Vector3.new(0, 0.6, 0))
			part.Transparency = 0.2
		else
			part.Transparency = 1
		end
	end
end

-- Forgets the path and drops a pathfinding call still running (its result belongs to an old goal).
local function resetPath()
	token += 1
	computing = false
	table.clear(points)
	table.clear(rawPoints)
	table.clear(roadTail)
	spot = nil
	segment = 1
	partial = false
	straight = false
	lastAlong = -math.huge
	markersDirty = true
	walkIndex = 2
	walkIssuedIndex = 0
	showDebug()
end

-- Forgets the plan (and one being made).
local function dropPlan()
	planToken += 1
	planning = false
	route = nil
	routeKey = ""
	routeAt = -math.huge
	skipped = 0
	replanned = false
end

-- Stops walking (keeps the target). `quiet` = no movement reset (the player is moving themselves). Also forgets a
-- walk waiting at a portal to go on on the next map (the player took over).
function NavController.StopWalk(quiet: boolean?)
	resumeOn = nil
	travelling = nil
	if not Fusion.peek(NavTarget.Walking) then
		return
	end
	NavTarget.Walking:set(false)
	WalkStall.reset(stall)
	sidestepUntil = -math.huge
	if not quiet then
		TargetController.Halt()
	end
end

function NavController.Clear()
	NavController.StopWalk()
	-- a story suggestion the player closed (or reached) stays away until the story moves on
	if Fusion.peek(NavTarget.Suggested) then
		mutedKey = suggestKey
	end
	NavTarget.Suggested:set(false)
	NavTarget.Target:set(nil)
	NavTarget.Distance:set(nil)
	NavTarget.Via:set(nil)
	NavRoute.clear()
	dropPlan()
	goalKey = ""
	goalWorld = nil
	hinted = ""
	targetWorld = nil
	resetPath()
	hideMarkers()
end

-- Shows the path to `target` (map-relative, any map).
function NavController.Guide(target: NavTarget.Target)
	NavController.StopWalk()
	NavTarget.Suggested:set(false)
	NavTarget.Target:set(target)
	NavRoute.clear()
	dropPlan()
	goalKey = ""
	hinted = ""
	lastCompute = -math.huge
	resetPath()
end

-- S95: shows the path to an NPC (the dealer's "Where can I buy gear?", the shop's "Guide me", /nav npc); false when
-- the NPC does not exist.
function NavController.GuideToNpc(npcId: string): boolean
	local def = Npcs.get(npcId)
	if not def then
		return false
	end
	NavController.Guide({
		map = def.map,
		x = def.position.x,
		z = def.position.z,
		npc = def.id,
		kind = "npc",
		id = def.id,
		labelKey = def.nameKey,
	})
	return true
end

-- Owner 2026-12-09: a left click on an NPC walks to them (ClickMoveController); false when the NPC does not exist.
function NavController.WalkToNpc(npcId: string): boolean
	local def = Npcs.get(npcId)
	if not def then
		return false
	end
	return NavController.Walk({
		map = def.map,
		x = def.position.x,
		z = def.position.z,
		npc = def.id,
		kind = "npc",
		id = def.id,
		labelKey = def.nameKey,
	})
end

local WALK_OFF = 4 -- seconds after "Go" in which hits do not stop the walk (walking away from a fight)
local walkOffUntil = -math.huge

local function targetKey(target: NavTarget.Target): string
	return `{target.map}:{math.floor(target.x)}:{math.floor(target.z)}:{target.npc or ""}{if target.via
		then ":via"
		else ""}`
end

-- "Idź do" (audit R01 P2): walks to `target` along the whole route, also on another map (through the ways out);
-- false when there is no way there.
function NavController.Walk(target: NavTarget.Target): boolean
	local here = currentMap()
	if
		here
		and target.map ~= here
		and not target.follow
		and not RoadNet.busy()
		and not MapRoute.path(here, target.map, isOpen)
	then
		Toast.push(Text.now("nav.noRoute"), "warning", 4)
		return false
	end
	NavController.Guide(target)
	-- Leave a fight's approach and auto-attack (like WASD would); the target stays selected.
	-- 2026-12-29: also under attack: the fight back took the walk over at once, so "Go" did nothing beside a monster.
	TargetController.Stop()
	TargetController.HoldFire(WALK_OFF)
	walkOffUntil = os.clock() + WALK_OFF
	WalkStall.reset(stall)
	sidestepUntil = -math.huge
	NavTarget.Walking:set(true)
	return true
end

-- The guide bar's button (Hud/NavBar): stops the walk and keeps the target, or walks there again.
function NavController.ToggleWalk()
	local target = Fusion.peek(NavTarget.Target)
	if Fusion.peek(NavTarget.Walking) or resumeOn ~= nil then
		NavController.StopWalk()
	elseif target then
		NavController.Walk(target)
	end
end

-- Audit R01 P1 (one trail): the story and tutorial guide (GuidePointerController) suggests its target; it becomes the
-- trail only while the player has no target of their own, and nil takes back the suggestion it made. Silent (no
-- toast); never walks. Safe to call every tick.
function NavController.Suggest(target: NavTarget.Target?)
	if not target then
		mutedKey = nil
		if Fusion.peek(NavTarget.Suggested) then
			NavTarget.Suggested:set(false)
			NavController.Clear()
			mutedKey = nil
		end
		return
	end
	local key = targetKey(target)
	if mutedKey ~= nil and mutedKey ~= key then
		mutedKey = nil
	end
	if key == mutedKey then
		return
	end
	local current = Fusion.peek(NavTarget.Target)
	local suggested = Fusion.peek(NavTarget.Suggested)
	if current and not suggested then
		return -- the player's own target leads
	end
	if suggested and key == suggestKey and current then
		return
	end
	NavController.Guide(target)
	NavTarget.Suggested:set(true)
	suggestKey = key
end

-- The world point the trail leads to now (the target, or the way out on the route), nil without a target; for the
-- screen-edge arrow (GuidePointerController).
function NavController.Goal(): Vector3?
	return if Fusion.peek(NavTarget.Target) then goalWorld else nil
end

-- Nearest reachable point around a map-relative position on the current map (not water, not a wall), or nil.
function NavController.Resolve(mapId: string, x: number, z: number): (number?, number?)
	if mapId ~= currentMap() then
		return x, z
	end
	local offset = offsetOf(mapId)
	local r = root()
	local refY = if r then r.Position.Y else offset.Y
	local function ok(px: number, pz: number): boolean
		local y, material = ground(offset.X + px, offset.Z + pz, refY)
		return y ~= nil and material ~= Enum.Material.Water
	end
	if ok(x, z) then
		return x, z
	end
	for _, radius in { 6, 12, 20, 30, 45 } do
		for i = 0, 7 do
			local angle = i * math.pi / 4
			local px, pz = x + math.cos(angle) * radius, z + math.sin(angle) * radius
			if ok(px, pz) then
				return px, pz
			end
		end
	end
	return nil, nil
end

-- Where the guide ends for an NPC: a few studs in front of them (their model when streamed, else the data).
local function npcStand(npcId: string): (Vector3?, Vector3?)
	local def = Npcs.get(npcId)
	if not def then
		return nil, nil
	end
	local world = Workspace:FindFirstChild("World")
	local folderNpcs = world and world:FindFirstChild("Npcs")
	local model = folderNpcs and folderNpcs:FindFirstChild(npcId)
	local offset = offsetOf(def.map)
	local position = if model and model:IsA("Model")
		then model:GetPivot().Position
		else offset + Vector3.new(def.position.x, 0, def.position.z)
	local front = CFrame.Angles(0, math.rad(def.facing), 0).LookVector
	return position + Vector3.new(front.X, 0, front.Z) * NPC_STAND, position
end

local function recordRecompute()
	local now = os.clock()
	table.insert(recomputes, now)
	while recomputes[1] and now - recomputes[1] > 10 do
		table.remove(recomputes, 1)
	end
end

-- The world place of a route's point (flat).
local function worldOf(point: MapRoute.Waypoint): Vector3
	return offsetOf(point.map) + Vector3.new(point.x, 0, point.z)
end

-- Computes the path from the character to `goal` (yields inside a task, guarded by `token`).
local function compute(from: Vector3, goal: Vector3)
	if computing then
		return
	end
	computing = true
	lastCompute = os.clock()
	recordRecompute()
	token += 1
	local myToken = token
	task.spawn(function()
		local target = goal
		local isPartial = false
		local distance = flat(from, goal)
		if distance > NAV.pathRange then
			local direction = Vector3.new(goal.X - from.X, 0, goal.Z - from.Z).Unit
			target = from + direction * NAV.pathRange
			isPartial = true
		end
		local raw: { Point } = {}
		local goalSpot: Vector3? = nil
		local function attempt(to: Vector3): boolean
			local found, moved = PathAgent.compute(from, to)
			if found then
				raw = found
				goalSpot = if to == goal then moved else nil
				-- 2026-12-29: a path "found" to a goal inside a rock ends beside it, too far to count as reached: that
				-- end is the spot (the walk hopped there until it gave up)
				local last = found[#found]
				if to == goal and not moved and last and flat(toVector(last), goal) > NAV.arrive then
					goalSpot = toVector(last)
				end
			end
			return found ~= nil
		end
		-- A partial goal may land in a hill or a lake: try a closer one before the straight line.
		if not attempt(target) and isPartial and myToken == token then
			attempt(from + (target - from) * 0.45)
		end
		-- A bend nothing leads to (a cart, a stall on it): straight on to the next one.
		local list = route
		if #raw < 2 and not finalGoal and myToken == token and list and list[3] and not list[2].exit then
			local after = worldOf(list[3])
			local bend = list[2]
			if flat(from, after) <= NAV.pathRange and attempt(Vector3.new(after.X, goal.Y, after.Z)) then
				if myToken == token and route == list and list[2] == bend then
					table.remove(list, 2)
				end
			end
		end
		if myToken ~= token then
			return
		end
		computing = false
		table.clear(rawPoints)
		if #raw >= 2 then
			for i = 1, math.min(#raw, DEBUG_POOL) do
				table.insert(rawPoints, toVector(raw[i]))
			end
			points = NavPath.simplify(raw)
			straight = false
			partial = isPartial
		else
			points = { toPoint(from), toPoint(Vector3.new(goal.X, from.Y, goal.Z)) }
			straight = true
			partial = false
		end
		spot = goalSpot
		segment = 1
		walkIndex = 2
		walkIssuedIndex = 0
		pathVersion += 1
		markersDirty = true
		showDebug()
	end)
end

local function arrived(target: NavTarget.Target, npcPosition: Vector3?)
	local wasWalking = Fusion.peek(NavTarget.Walking)
	local label = if target.label then target.label elseif target.labelKey then Text.now(target.labelKey) else ""
	NavController.Clear()
	if wasWalking and target.npc and npcPosition then
		local r = root()
		if r then
			local look = Vector3.new(npcPosition.X, r.Position.Y, npcPosition.Z)
			if (look - r.Position).Magnitude > 0.5 then
				r.CFrame = CFrame.lookAt(r.Position, look)
			end
		end
		if Fusion.peek(Device.Touch) then
			Toast.push(Text.now("nav.talkHint.touch"), "info", 4)
		else
			Toast.push(Text.now("nav.talkHint", { key = Keybinds.label("interact") }), "info", 4)
		end
	else
		Toast.push(Text.now("nav.arrived", { name = label }), "success", 3)
	end
end

-- Party member targets follow the member (state branch `party`).
local function follow(target: NavTarget.Target): NavTarget.Target?
	if not target.follow then
		return target
	end
	-- S133: any player whose character is streamed in on this map ("Follow player" from the player menu)
	local other = Players:GetPlayerByUserId(target.follow)
	local model = other and other.Character
	local otherRoot = model and model:FindFirstChild("HumanoidRootPart")
	local here = Maps.get(currentMap() or "")
	if otherRoot and otherRoot:IsA("BasePart") and here then
		local x, z = otherRoot.Position.X - here.offset.x, otherRoot.Position.Z - here.offset.z
		if math.abs(x) <= here.size.x / 2 + 50 and math.abs(z) <= here.size.z / 2 + 50 then
			local moved = table.clone(target)
			moved.map = here.id
			moved.x = x
			moved.z = z
			return moved
		end
	end
	local party = State.Get({ "party" })
	if type(party) ~= "table" then
		return if target.seek then target else nil -- 2026-12-15 ("Go to" a friend): the last known place
	end
	for _, member in party.members do
		if member.id == target.follow then
			local map = Maps.get(member.map or "")
			if not map then
				return nil
			end
			local moved = table.clone(target)
			moved.map = map.id
			moved.x = member.x - map.offset.x
			moved.z = member.z - map.offset.z
			return moved
		end
	end
	return if target.seek then target else nil
end

-- The plan's bends (a path's waypoints: NavPath.reached): whether the character already passed `waypoint`
-- on the way to `nextPoint` (it stands beyond it, nearer the next one).
local function passed(position: Vector3, waypoint: Point, nextPoint: Point?): boolean
	if not nextPoint then
		return false
	end
	local w, n = toVector(waypoint), toVector(nextPoint)
	local along = Vector3.new(n.X - w.X, 0, n.Z - w.Z)
	local from = Vector3.new(position.X - w.X, 0, position.Z - w.Z)
	return along.Magnitude > 0.1 and from:Dot(along) > 0 and flat(position, n) < along.Magnitude
end

-- Whether going through `exit` asks the player nothing (as WorldController's portal: no area to pick, no red zone or
-- level warning, no boss gate, not a walk-in cave whose arch stands deeper in its hall): then a walk goes through it.
local function asksNothing(exit: MapRoute.Exit): boolean
	if exit.kind == "dungeon" or not isOpen(exit.target) then
		return false
	end
	local map = Maps.get(exit.target)
	local portal = Portals.get(exit.id)
	if not map or not portal or portal.hall then
		return false
	end
	if Areas.byMap[exit.target] ~= nil and string.sub(exit.id, -5) ~= "_exit" then
		return false -- the area picker
	end
	local level = tonumber(State.Get({ "character", "level" })) or 1
	return map.zone ~= "red" and level >= map.minLevel
end

-- A walk reached the way out on its route: it stops there and goes on on the next map; through the portal by itself
-- when it asks nothing, else the "Travel [E]" hint (step) asks the player. Owner 2026-12-29 ("when I start to walk
-- myself it should stop and not teleport me"): it stands there for PORTAL_PAUSE first, and the movement keys (or Stop)
-- within it call the trip off; they were too late, the portal was asked for on the very step it came into reach.
local function atPortal(exit: MapRoute.Exit)
	if not Fusion.peek(NavTarget.Walking) then
		return
	end
	NavTarget.Walking:set(false)
	WalkStall.reset(stall)
	sidestepUntil = -math.huge
	TargetController.Halt()
	resumeOn = exit.target
	if asksNothing(exit) and travelling ~= exit.id then
		travelling = exit.id
		hinted = exit.id
		task.delay(PORTAL_PAUSE, function()
			if travelling ~= exit.id then
				return -- the player took over
			end
			local ok = Net.Invoke("UsePortal", exit.id)
			if not ok and travelling == exit.id then
				travelling = nil
				hinted = "" -- the hint shows on the next tick: the player goes through
			end
		end)
	end
end

local function stuck(text: string)
	NavController.StopWalk()
	Toast.push(Text.now(text), "warning", 4)
end

local function walkStep(r: BasePart, h: Humanoid, goal: Vector3)
	if #points < 2 then
		return
	end
	local now = os.clock()
	if now < sidestepUntil then
		return -- stepping aside; a new path follows
	end
	walkIndex = math.max(walkIndex, segment + 1)
	local waypoint = points[walkIndex]
	local feet = { x = r.Position.X, y = r.Position.Y - r.Size.Y / 2 - h.HipHeight, z = r.Position.Z }
	while waypoint and walkIndex < #points and NavPath.reached(points, walkIndex, feet, NAV.waypointReach) do
		walkIndex += 1
		waypoint = points[walkIndex]
	end
	if not waypoint then
		return
	end
	local target = toVector(waypoint)
	if walkIndex ~= walkIssuedIndex or now - walkIssuedAt > MOVE_TO_REFRESH then
		walkIssuedIndex = walkIndex
		walkIssuedAt = now
		h:MoveTo(target)
	end
	if waypoint.jump and flat(r.Position, target) < 6 then
		PathAgent.jump(h)
	end
	-- Owner 2026-12-07: a walk pushing into a tree or a fence gets out of it (Logic/WalkStall)
	local action = WalkStall.step(
		stall,
		now,
		pathVersion * 10000 + walkIndex,
		flat(r.Position, target),
		flat(r.Position, goal),
		STALL
	)
	if action == "jump" then
		PathAgent.jump(h)
	elseif action == "repath" then
		computing = false
		compute(r.Position, goal)
	elseif action == "sidestep" then
		sidestepFlip = not sidestepFlip
		local aside = PathAgent.sidestep(r.Position, target, sidestepFlip)
		if aside then
			sidestepUntil = now + NAV.sidestepTime
			h:MoveTo(aside)
			walkIssuedIndex = 0
			task.delay(NAV.sidestepTime, function()
				local rr = root()
				if Fusion.peek(NavTarget.Walking) and rr then
					computing = false
					compute(rr.Position, goal)
				end
			end)
		else
			PathAgent.jump(h)
			computing = false
			compute(r.Position, goal)
		end
	elseif action == "giveup" then
		local list = route
		WalkStall.reset(stall)
		if list and #list > 2 and not list[2].exit and skipped < SKIPS then
			skipped += 1
			table.remove(list, 2)
		elseif not replanned then
			dropPlan()
			replanned = true
		else
			stuck("nav.stuck")
		end
	end
end

-- Open world S3: the walk's speed (the humanoid's, a mount's included), at least 1 stud/s.
local function speed(h: Humanoid): number
	return math.max(h.WalkSpeed, 1)
end

-- Open world S3: a faster way by wagon for the route from `here` (map-relative on `mapId`) to `target`, or nil.
local function wagonOffer(
	mapId: string,
	here: Vector3,
	target: NavTarget.Target,
	walk: number,
	h: Humanoid
): NavRoute.Wagon?
	local list = route
	if not list then
		return nil
	end
	local quests = State.Get({ "character", "quests" })
	local start = Wagon.nearestOn(mapId, quests, here.X, here.Z)
	if not start then
		return nil
	end
	-- the last land on the route with an unlocked outpost (a cave's target: its region's), the one nearest the route's
	-- last point there
	local finish: Outposts.Outpost? = nil
	for i = #list, 1, -1 do
		finish = Wagon.nearestOn(list[i].map, quests, list[i].x, list[i].z)
		if finish then
			break
		end
	end
	if not finish or finish.id == start.id then
		return nil
	end
	local on = MapRoute.route(
		{ map = finish.map, x = finish.land.x, z = finish.land.z },
		{ map = target.map, x = target.x, z = target.z },
		isOpen
	)
	if not on then
		return nil
	end
	local toWagoner = Vector3.new(start.spot.x - here.X, 0, start.spot.z - here.Z).Magnitude
	local seconds = (toWagoner + MapRoute.length(on)) / speed(h) + Outposts.FADE_SECONDS + NAV.wagonLoad
	if seconds + NAV.wagonGain >= walk then
		return nil
	end
	return { npc = start.npc, seconds = seconds, walk = walk }
end

-- Points in a straight line are one leg (up to LEG_MAX studs); ways out and their landings stay.
local function legs(list: { MapRoute.Waypoint }): { MapRoute.Waypoint }
	local out = { list[1] }
	for i = 2, #list - 1 do
		local before, point, after = out[#out], list[i], list[i + 1]
		local keep = point.exit ~= nil or before.exit ~= nil or before.map ~= point.map or after.map ~= point.map
		if not keep then
			local a, p, b = worldOf(before), worldOf(point), worldOf(after)
			local along = b - a
			keep = along.Magnitude > LEG_MAX or along.Magnitude < 1 or (p - a):Cross(along.Unit).Magnitude > 2
		end
		if keep then
			table.insert(out, point)
		end
	end
	table.insert(out, list[#list])
	return out
end

-- Lets a frame go by once SLICE seconds of it are used.
local function slicer(slice: number?): () -> ()
	local since = os.clock()
	return function()
		if os.clock() - since > (slice or SLICE) then
			task.wait()
			since = os.clock()
		end
	end
end

-- Makes the plan from the character to the target (the old one is walked until it is there).
local function makePlan(key: string, from: MapRoute.Place, target: NavTarget.Target, goal: Vector3)
	planning = true
	planToken += 1
	local mine = planToken
	routeAt = os.clock()
	-- 2026-12-31: a leading companion's way, not another one by the road
	local along = if target.via then MapRoute.along(from, target.map, target.via, VIA_REACH) else nil
	if along then
		planning = false
		route = legs(along)
		routeKey = key
		routeGoal = goal
		barAt = -math.huge
		markersDirty = true
		return
	end
	local slice = if route then SLICE else SLICE_FIRST
	task.spawn(function()
		while RoadNet.busy() do
			task.wait(0.1)
		end
		local level = tonumber(State.Get({ "character", "level" })) or 1
		local ok, list =
			pcall(MapRoute.route, from, { map = target.map, x = target.x, z = target.z }, isOpen, level, slicer(slice))
		if mine ~= planToken then
			return
		end
		planning = false
		if not ok then
			warn("[Nav] " .. tostring(list))
		end
		if not ok or not list then
			Toast.push(Text.now("nav.noRoute"), "warning", 4)
			NavController.Clear()
			return
		end
		route = legs(list)
		routeKey = key
		routeGoal = goal
		barAt = -math.huge
		markersDirty = true
	end)
end

-- The dust past the leg's goal: the plan's next bends, on the ground, as far as the dust reaches.
local function drawTail(list: { MapRoute.Waypoint }, y: number)
	table.clear(roadTail)
	local left = NAV.ahead
	for i = 3, #list do
		if list[i - 1].exit and (list[i - 1].exit :: MapRoute.Exit).kind ~= "way" then
			break
		end
		local a, b = worldOf(list[i - 1]), worldOf(list[i])
		local length = flat(a, b)
		local count = math.max(1, math.ceil(length / TAIL_STEP))
		for k = 1, count do
			local p = a:Lerp(b, k / count)
			y = ground(p.X, p.Z, y) or y
			table.insert(roadTail, { x = p.X, y = y, z = p.Z })
			left -= length / count
			if left <= 0 then
				return
			end
		end
	end
end

-- Keeps the plan up to date: makes one when it has to, and leaves the bends behind the character. Returns it when
-- there is one to walk.
local function followPlan(mapId: string, r: BasePart, h: Humanoid, target: NavTarget.Target): { MapRoute.Waypoint }?
	local position = r.Position
	local open = WorldLayout.isOpen(mapId)
	-- (over the passes the plan stays the same: the one world is one place)
	local key = `{if open then "world" else mapId}>{target.map}:{target.npc or target.follow or ""}{if target.via
		then ":via"
		else ""}`
	local goal = offsetOf(target.map) + Vector3.new(target.x, 0, target.z)
	local now = os.clock()
	local list = route
	if list and routeKey ~= key then
		dropPlan()
		list = nil
	end
	local stale = list == nil or (flat(goal, routeGoal) > PLAN_MOVED and now - routeAt >= PLAN_AGAIN)
	if list and #list >= 2 and not stale and now - routeAt >= PLAN_AGAIN then
		-- far off the leg walked now (pushed away, or the player walks on their own)
		local ends = { toPoint(worldOf(list[1])), toPoint(worldOf(list[2])) }
		local off = NavPath.progress(ends, toPoint(position)).distance
		-- 2026-12-29: not while on the path itself (a way round a terrace leaves the leg and led back and forth)
		local onPath = #points >= 2
			and not straight
			and NavPath.progress(points, toPoint(position), segment).distance <= NAV.deviate
		stale = off > PLAN_OFF and not onPath
	end
	if stale and not planning then
		makePlan(
			key,
			{ map = mapId, x = position.X - offsetOf(mapId).X, z = position.Z - offsetOf(mapId).Z },
			target,
			goal
		)
	end
	if not list then
		return nil
	end
	-- a faster walk (a mount) turns to the next bend sooner: the path to it is there in time
	local reach = math.max(MapRoute.JOIN_REACH, speed(h) * 0.5)
	local moved = false
	while #list > 2 do
		local bend, after = list[2], list[3]
		if bend.exit and bend.exit.kind ~= "way" then
			break
		end
		local at, next = worldOf(bend), worldOf(after)
		local near = flat(position, at) <= reach
		if not near and passed(position, toPoint(at), toPoint(next)) then
			-- (beside the next leg, not on the other arm of a hairpin)
			near = NavPath.progress({ toPoint(at), toPoint(next) }, toPoint(position)).distance <= MapRoute.JOIN_REACH
		end
		if not near then
			break
		end
		table.remove(list, 1)
		moved = true
		skipped = 0
		if now - routeAt > 20 then
			replanned = false -- well on the way again
		end
	end
	if moved or markersDirty then
		drawTail(list, position.Y)
		markersDirty = true
	end
	return list
end

-- Studs left of the plan from the character.
local function left(list: { MapRoute.Waypoint }, position: Vector3): number
	return flat(position, worldOf(list[2])) + MapRoute.length(list, 2)
end

-- The bar's extras, twice a second: the time left, the warning of a pass above the level, a faster wagon.
local function updateBar(mapId: string, r: BasePart, h: Humanoid, target: NavTarget.Target, list: { MapRoute.Waypoint })
	local now = os.clock()
	if now - barAt < NAV.routeEvery then
		return
	end
	barAt = now
	local walk = left(list, r.Position) / speed(h)
	NavRoute.Eta:set(walk)
	local level = tonumber(State.Get({ "character", "level" })) or 1
	local gate, gateMap = MapRoute.wayLevel(list)
	local warn = gate > level and gateMap ~= mapId
	NavRoute.WarnLevel:set(if warn then gate else nil)
	NavRoute.WarnMap:set(if warn then gateMap else nil)
	if warn and warnedKey ~= targetKey(target) then
		warnedKey = targetKey(target)
		Toast.push(Text.now("nav.passWarn", { level = gate }), "warning", 4)
	end
	local here = r.Position - offsetOf(mapId)
	local place = { map = mapId, x = here.X, z = here.Z }
	local same = MapRoute.sameGround(place, { map = target.map, x = target.x, z = target.z })
	NavRoute.Wagon:set(if same then nil else wagonOffer(mapId, here, target, walk, h))
end

local function step()
	local wanted = Fusion.peek(NavTarget.Target)
	if not wanted then
		return
	end
	local target = follow(wanted)
	if not target then
		Toast.push(Text.now("nav.lost"), "info", 3)
		NavController.Clear()
		return
	end
	local r, h = root(), humanoid()
	local mapId = currentMap()
	if not r or not h or not mapId or State.Get({ "session", "phase" }) ~= "playing" then
		return
	end
	if State.Get({ "death" }) ~= nil or h.Health <= 0 then
		NavController.StopWalk(true)
		return
	end
	local list = followPlan(mapId, r, h, target)
	if not list or #list < 2 then
		return -- the plan is being made
	end
	local goal: Vector3
	local npcPosition: Vector3? = nil
	local nextPoint = list[2]
	local exit: MapRoute.Exit? = nextPoint.exit
	local roadExit: MapRoute.Exit? = nil -- the plan's next change of the map (the leg may end at a bend before it)
	for i = 2, #list do
		local out = list[i].exit
		if out and out.target ~= mapId then
			roadExit = out
			break
		end
	end
	local together = target.map == mapId or (WorldLayout.isOpen(target.map) and WorldLayout.isOpen(mapId))
	local targetAt = offsetOf(target.map) + Vector3.new(target.x, 0, target.z)
	targetWorld = if together then targetAt else nil
	-- (beside the target the plan's last bends do not matter any more)
	finalGoal = (#list == 2 and exit == nil) or (together and flat(r.Position, targetAt) <= NAV.arriveNpc)
	if finalGoal then
		if target.npc then
			local stand, position = npcStand(target.npc)
			npcPosition = position
			goal = stand or targetAt
		else
			goal = targetAt
		end
	else
		goal = worldOf(nextPoint)
	end
	NavTarget.Via:set(if roadExit then roadExit.target else nil)
	-- a walk through a portal goes on on the next map (after the loading)
	if resumeOn == mapId and os.clock() >= resumeAt and not Fusion.peek(NavTarget.Walking) then
		resumeOn = nil
		travelling = nil
		TargetController.Stop()
		WalkStall.reset(stall)
		sidestepUntil = -math.huge
		NavTarget.Walking:set(true)
	end
	-- Goal height: the ground there when it is known, else the character's.
	local y = ground(goal.X, goal.Z, r.Position.Y)
	goal = Vector3.new(goal.X, y or r.Position.Y, goal.Z)
	goalWorld = goal

	local distance = flat(r.Position, goal)
	-- the bar says the whole way to the target, along the plan
	NavTarget.Distance:set(if finalGoal then distance else left(list, r.Position))
	updateBar(mapId, r, h, target, list)

	if finalGoal then
		-- NPCs: close to the NPC itself or at the spot in front of them (both inside the "Talk" prompt range).
		local near = distance <= NAV.arrive
			or (target.npc ~= nil and npcPosition ~= nil and flat(r.Position, npcPosition) <= NAV.arriveNpc)
			-- 2026-12-28: a goal inside a rock ends at the free spot beside it
			or (target.npc == nil and spot ~= nil and flat(r.Position, spot) <= NAV.waypointReach)
		if near then
			-- S133: "Follow player" keeps going after the player; standing next to them is not the end
			if target.keep then
				return
			end
			arrived(target, npcPosition)
			return
		end
	elseif exit and exit.kind ~= "way" and distance <= PORTAL_NEAR then
		if distance <= PORTAL_REACH then
			atPortal(exit)
		end
	end
	local wayExit = roadExit
	wayTo = if wayExit and wayExit.kind == "way" and Fusion.peek(NavTarget.Walking) then wayExit.target else nil
	if
		exit
		and exit.kind ~= "way"
		and distance <= PORTAL_NEAR
		and hinted ~= exit.id
		and not (Fusion.peek(NavTarget.Walking) and asksNothing(exit))
	then
		hinted = exit.id
		local touch = Fusion.peek(Device.Touch) == true
		local key = if exit.kind == "dungeon"
			then (if touch then "nav.atDungeon.touch" else "nav.atDungeon")
			else (if touch then "nav.atPortal.touch" else "nav.atPortal")
		local next = Maps.get(exit.target)
		Toast.push(
			Text.now(key, { key = Keybinds.label("interact"), map = if next then Text.now(next.nameKey) else "" }),
			"info",
			5
		)
	end

	local key = `{mapId}:{math.floor(goal.X / 4)}:{math.floor(goal.Z / 4)}`
	local now = os.clock()
	local rootPoint = toPoint(r.Position)
	local bend = nextPoint ~= legPoint
	if key ~= goalKey and (bend or #points < 2 or now - lastCompute >= NAV.recompute) then
		-- The plan's next leg, a new goal, or a moving one, like a party member: at most once every Config.Nav.recompute
		-- s. The old path is walked on until the new one is there.
		legPoint = nextPoint
		goalKey = key
		computing = false
		compute(r.Position, goal)
	elseif key == goalKey and #points >= 2 and now - lastCompute >= NAV.recompute then
		local progress = NavPath.progress(points, rootPoint, segment)
		local offPath = progress.distance > NAV.deviate
		local endOfPartial = partial and progress.remaining < 40
		local endOfStraight = straight and now - lastCompute >= NAV.recompute * 3
		if offPath or endOfPartial or endOfStraight then
			compute(r.Position, goal)
		end
	end
	if #points >= 2 then
		local progress = NavPath.progress(points, rootPoint, segment)
		segment = progress.segment
		if markersDirty or math.abs(progress.along - lastAlong) >= NAV.spacing / 2 then
			placeMarkers(r.Position)
		end
		if Fusion.peek(NavTarget.Walking) then
			walkStep(r, h, goal)
		end
	end
	if debugOn then
		local perSecond = #recomputes / 10
		NavTarget.Debug:set(Text.now("nav.debug", {
			points = #points,
			raw = #rawPoints,
			rate = string.format("%.1f", perSecond),
			mode = if straight then "line" elseif partial then "partial" else "path",
		}))
	end
end

function NavController.ToggleDebug()
	debugOn = not debugOn
	if debugOn and #debugPool == 0 then
		for i = 1, DEBUG_POOL do
			table.insert(
				debugPool,
				newMarker(`Raw{i}`, Vector3.new(0.6, 0.6, 0.6), Color3.fromHex("#E0564A"), Enum.PartType.Ball)
			)
		end
	end
	NavTarget.Debug:set(if debugOn then "" else nil)
	showDebug()
end

-- /nav from the dev panel or the chat: { kind = "npc" | "map" | "point" | "clear", id?, x?, z? }.
local function fromAdmin(spec: any)
	if type(spec) ~= "table" then
		return
	end
	if spec.kind == "clear" then
		NavController.Clear()
	elseif spec.kind == "npc" then
		NavController.GuideToNpc(spec.id)
	elseif spec.kind == "map" then
		local map = Maps.get(spec.id)
		if map then
			NavController.Guide({ map = map.id, x = map.spawn.x, z = map.spawn.z, labelKey = map.nameKey })
		end
	elseif spec.kind == "point" and type(spec.x) == "number" and type(spec.z) == "number" then
		local mapId = currentMap()
		if mapId then
			NavController.Guide({ map = mapId, x = spec.x, z = spec.z, label = `{spec.x}, {spec.z}` })
		end
	end
end

function NavController.Init(registry)
	TargetController = registry.Get("TargetController")
	-- S3: the bar's "Wagon" button walks to the wagoner of the offer (his window opens there)
	NavRoute.TakeWagon = function()
		local offer = Fusion.peek(NavRoute.Wagon)
		if offer then
			NavController.WalkToNpc(offer.npc)
		end
	end
	WindowManager = registry.Get("WindowManager")
	-- Owner 2026-12-07: Esc stops the walk first (the next Esc clears the target, then opens the menu)
	WindowManager.AddEscapeHandler(function(): boolean
		if Fusion.peek(NavTarget.Walking) or resumeOn ~= nil then
			NavController.StopWalk()
			return true
		end
		return false
	end, true)
end

-- Owner 2026-12-29 ("teleports me" when they take over a walk): nothing on the client moves the character then, so
-- where it still happens the console says from where to where, and how long after the keys (the server's own moves log
-- there: Placement, CharacterService's fall rescue).
local tookOverAt = -math.huge
local lastSpot: Vector3? = nil
local JUMP_STUDS = 12 -- in one frame; the fastest mount makes about 1

local function watchJump()
	local r = root()
	local spot = if r then r.Position else nil
	if spot and lastSpot and (spot - lastSpot).Magnitude > JUMP_STUDS and os.clock() - tookOverAt < 5 then
		warn(`[Nav] moved from {lastSpot} to {spot} {string.format("%.1f", os.clock() - tookOverAt)} s after the keys`)
	end
	lastSpot = spot
end

function NavController.Start()
	-- the roads' net, before the first walk or arrow asks for it
	task.spawn(function()
		RoadNet.prepare(slicer())
	end)
	local elapsed = 0
	RunService.Heartbeat:Connect(function(dt)
		-- Manual movement takes over at once (every frame, cheap).
		-- (also a walk that waits behind a portal to go on: it went on by itself after the keys, 2026-12-29)
		if (Fusion.peek(NavTarget.Walking) or resumeOn ~= nil) and TargetController.MoveInput().Magnitude > 0.1 then
			NavController.StopWalk()
			tookOverAt = os.clock()
		end
		watchJump()
		elapsed += dt
		if elapsed < TICK then
			return
		end
		elapsed = 0
		local ok, err = pcall(step :: any)
		if not ok then
			warn("[Nav] " .. tostring(err))
		end
	end)
	UserInputService.JumpRequest:Connect(function()
		if not PathAgent.jumpedItself() then
			NavController.StopWalk()
		end
	end)
	-- Owner 2026-12-07: a click or a tap on the ground (no enemy there) stops the walk
	TargetController.OnGroundClick(function()
		NavController.StopWalk()
	end)
	scope:Observer(HudCover.Scene):onChange(function()
		if Fusion.peek(HudCover.Scene) then
			hideMarkers()
			NavController.StopWalk() -- the character walked on out of the scene's picture
		else
			markersDirty = true
		end
	end)
	-- Picking an attack target ends the walk.
	scope:Observer(TargetController.Target):onChange(function()
		if Fusion.peek(TargetController.Target) ~= nil then
			NavController.StopWalk(true)
		end
	end)
	-- Teleports (map change) and death stop the walk; the guide recomputes on the new map. A walk through a portal on
	-- its route goes on there (step, after RESUME_DELAY).
	scope:Observer(State.Value({ "character", "location", "map" })):onChange(function()
		local crossed = (wayTo ~= nil and wayTo == currentMap()) or WorldPos.onFoot()
		if crossed and Fusion.peek(NavTarget.Walking) then
			-- walked across on a way (open world S1): the walk goes straight on, the guide recomputes for this map
			wayTo = nil
			hinted = ""
			return
		end
		wayTo = nil
		local carry = if resumeOn ~= nil and resumeOn == currentMap() then resumeOn else nil
		NavController.StopWalk(true)
		resumeOn = carry
		resumeAt = os.clock() + RESUME_DELAY
		goalKey = ""
		hinted = ""
		dropPlan()
		resetPath()
	end)
	-- Audit R01 P2 (owner: "Idź do" stops when a monster attacks): the character's HP drops while it walks.
	local hp = State.Value({ "character", "hp" })
	local lastHp: number? = nil
	scope:Observer(hp):onChange(function()
		local value = Fusion.peek(hp)
		local hit = type(value) == "number" and lastHp ~= nil and value < lastHp
		lastHp = if type(value) == "number" then value else nil
		if
			hit
			and os.clock() >= walkOffUntil
			and (Fusion.peek(NavTarget.Walking) or resumeOn ~= nil)
			and State.Get({ "death" }) == nil
		then
			NavController.StopWalk()
			Toast.push(Text.now("nav.attacked"), "warning", 3)
		end
	end)
	State.Changed:Connect(function()
		if State.Get({ "death" }) ~= nil then
			NavController.StopWalk(true)
		end
		if State.Get({ "session", "phase" }) ~= "playing" and Fusion.peek(NavTarget.Target) then
			NavController.Clear()
		end
	end)
	player.CharacterAdded:Connect(function()
		local carry = resumeOn
		NavController.StopWalk(true)
		resumeOn = carry -- a new character on the map change of a walk through a portal
		goalKey = ""
		hideMarkers()
	end)
	Net.On("AdminClient", function(action: any, arg: any)
		if action == "nav" then
			fromAdmin(arg)
		elseif action == "navdebug" then
			NavController.ToggleDebug()
			Toast.push(Text.now(if debugOn then "nav.debugOn" else "nav.debugOff"), "info", 3)
		end
	end)
end

return NavController

--!strict
-- Gathering (DESIGN §12): ore veins and herb bushes built from Data/GatherNodes as models tagged
-- "GatherNode" (attributes Kind, Uid, Available, Spot). StartGather checks distance, tool and that this player has
-- not gathered the node yet, then holds for the node's time on the server (state branch `gather` = { endsAt,
-- duration, kind } drives the client bar). Moving > 3 studs or taking damage interrupts. Loot goes to the backpack.
-- Fishing spots are nodes too (FishingService runs their minigame).
-- Owner 2026-12-15 (audit R01 zbieranie P1): nodes are personal. A gathered node stays for everyone else; for this
-- player it is spent until its respawn (`spent`, by user id and Logic/GatherSpot spot, kept while the server runs),
-- mirrored to the state branch `gatherSpent` = { [spot] = server time } (the client dims the node, shows its timer,
-- greys it on the minimap). Any number of players may gather one node at the same time.
-- P3: while gathering the weapon (or the fishing rod) goes away; an ore gather puts the pickaxe in the hand
-- (Util/PickBuild). The character's attributes GatherAct (category), GatherTime (seconds), GatherAt (the node's
-- point) let every client play the motion and the effects (Controllers/GatherLookController).

local CollectionService = game:GetService("CollectionService")
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local ClassKits = require(Shared.Data.ClassKits)
local Clock = require(Shared.Util.Clock)
local Config = require(Shared.Config)
local Experiment = require(Shared.Logic.Experiment)
local FishingSpots = require(Shared.Logic.FishingSpots)
local GatherLayout = require(Shared.Logic.GatherLayout)
local GatherLooks = require(Shared.Data.GatherLooks)
local GatherMesh = require(Shared.Logic.GatherMesh)
local GatherSpot = require(Shared.Logic.GatherSpot)
local LookBuild = require(Shared.Util.LookBuild)
local MarkerFrame = require(Shared.Util.MarkerFrame)
local GatherNodes = require(Shared.Data.GatherNodes)
local MapTerrain = require(Shared.Logic.MapTerrain)
local ItemRoll = require(Shared.Logic.ItemRoll)
local Maps = require(Shared.Data.Maps)
local Net = require(Shared.Net)
local PickBuild = require(Shared.Util.PickBuild)
local QuestEvents = require(script.Parent.Parent.QuestEvents)
local Rng = require(Shared.Logic.Rng)
local WorldModels = require(Shared.Logic.WorldModels)

local GatherService = {
	Name = "GatherService",
	Deps = {
		"PlayerStateService",
		"InventoryService",
		"ResourceService",
		"CharacterService",
		"WorldService",
		"MountService", -- S96: gathering dismounts
		"EquipmentService", -- 2026-12-15: the weapon goes away while gathering
		-- FishingService (puts the rod away) is taken in Init without a dependency: it depends on this service
	},
}

local TAG = "GatherNode"
local FLOOR_TOP = 1

export type Node = {
	uid: string,
	kind: GatherNodes.NodeKind,
	position: Vector3,
	model: Model,
	spot: string,
	map: string?, -- owner 2026-12-15: the map it stands on (ShoalService)
	x: number?, -- map-relative spot
	z: number?,
}

local PlayerStateService: any
local InventoryService: any
local ResourceService: any
local CharacterService: any
local WorldService: any
local MountService: any
local EquipmentService: any
local FishingService: any

local rng = Rng.new()
local nodes: { [string]: Node } = {}
-- Active gathering per player: node uid + token for interrupting.
local active: { [Player]: { uid: string, token: number } } = {}
local tokenCounter = 0
-- 2026-12-15 (P1): spots each player gathered, until when (server time); by user id, so a rejoin keeps them.
local spent: { [number]: { [string]: number } } = {}

local function rootOf(player: Player): BasePart?
	local model = player.Character
	return model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function part(model: Model, props: { [string]: any }): Part
	local p = Instance.new("Part")
	p.Anchored = true
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	for key, value in props do
		(p :: any)[key] = value
	end
	p:SetAttribute("BaseTransparency", p.Transparency)
	p:SetAttribute("Solid", p.CanCollide)
	p.Parent = model
	return p
end

local SHAPES: { [string]: Enum.PartType } = {
	Block = Enum.PartType.Block,
	Ball = Enum.PartType.Ball,
	Cylinder = Enum.PartType.Cylinder,
	Wedge = Enum.PartType.Wedge,
}

-- How far a grounded piece (a rock beside an ore's main rock) may move up or down to sit on the terrain under it.
local GROUND_REACH = 1.5

local function terrainDrop(at: Vector3, offset: Vector3): number
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { Workspace.Terrain }
	params.IgnoreWater = true
	local from = at + Vector3.new(offset.X, GROUND_REACH + 2, offset.Z)
	local hit = Workspace:Raycast(from, Vector3.new(0, -(2 * GROUND_REACH + 4), 0), params)
	return if hit then math.clamp(hit.Position.Y - at.Y, -GROUND_REACH, GROUND_REACH) else 0
end

local function addLight(p: BasePart, light: GatherLooks.Light)
	local l = Instance.new("PointLight")
	l.Color = Color3.fromHex(light.color)
	l.Brightness = light.brightness
	l.Range = light.range
	l.Shadows = false
	l.Parent = p
end

-- Blender meshes of ores and herbs (owner 2026-12-07): ReplicatedStorage.Assets.Gather.<kindId>, a Model of pieces
-- named `<role>_<n>` with the __ref / __up / __fwd markers of the class kits (Util/MarkerFrame). The frame and scale
-- of a template are read once per kind; a kind without a usable model keeps the procedural parts.
type MeshTemplate = { model: Instance, frame: CFrame, scale: number }
local meshTemplates: { [string]: MeshTemplate } = {}
local noMesh: { [string]: boolean } = {}

local function meshTemplate(kindId: string): MeshTemplate?
	if meshTemplates[kindId] or noMesh[kindId] then
		return meshTemplates[kindId]
	end
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local folder = assets and assets:FindFirstChild("Gather")
	local model = folder and folder:FindFirstChild(kindId)
	if model then
		local frame, scale = MarkerFrame.read(model, ClassKits.MARKERS)
		if frame then
			meshTemplates[kindId] = { model = model, frame = frame, scale = scale }
			return meshTemplates[kindId]
		end
		warn(`[GatherService] Assets.Gather.{kindId} has no __ref / __up / __fwd markers: procedural look instead`)
	end
	noMesh[kindId] = true
	return nil
end

type MeshPiece = { part: BasePart, role: string, n: number }

-- Fills `model` with the Blender pieces of the kind, placed at `at` with a seeded yaw and scale; false (and nothing
-- added) when the kind has no model or none of its pieces has a known role.
local function buildMesh(model: Model, kind: GatherNodes.NodeKind, at: Vector3, seed: number): boolean
	local category = GatherMesh.category(kind.id)
	local template = category and meshTemplate(kind.id)
	if not category or not template then
		return false
	end
	local rng = Rng.new(seed)
	local mesh = GatherLooks.mesh
	local yaw = rng:float(0, 2 * math.pi)
	local s = template.scale * rng:float(mesh.scale[1], mesh.scale[2])
	local base = CFrame.new(at + Vector3.new(0, terrainDrop(at, Vector3.zero), 0)) * CFrame.Angles(0, yaw, 0)
	local clone = template.model:Clone()
	LookBuild.stripScripts(clone)
	local pieces: { MeshPiece } = {}
	for _, item in clone:GetDescendants() do
		if not item:IsA("BasePart") or MarkerFrame.isMarker(item.Name, ClassKits.MARKERS) then
			continue
		end
		local role, n = GatherMesh.parse(item.Name)
		local style = GatherMesh.style(kind.id, role)
		if not style then
			continue -- an unknown role: the piece is dropped with the clone
		end
		local local0 = template.frame:ToObjectSpace(item.CFrame)
		local size = item.Size * s
		item.Anchored = true
		item.CFrame = base * CFrame.new(local0.Position * s) * local0.Rotation
		item.Size = size
		item.Color = Color3.fromHex(GatherLayout.shade(style.color, rng:float(mesh.pieceShade[1], mesh.pieceShade[2])))
		local ok, material = pcall(function()
			return (Enum.Material :: any)[style.material]
		end)
		item.Material = if ok and material then material else Enum.Material.SmoothPlastic
		item.Transparency = style.transparency
		item.CanCollide = style.solid
		item.CastShadow = style.solid or size.X * size.Y * size.Z > 0.5
		if item:IsA("MeshPart") then
			item.TextureID = ""
		end
		for _, child in item:GetChildren() do
			if child:IsA("SurfaceAppearance") or child:IsA("Decal") or child:IsA("Texture") or child:IsA("Light") then
				child:Destroy()
			end
		end
		item.Name = MarkerFrame.baseName(item.Name)
		item:SetAttribute("BaseTransparency", item.Transparency)
		item:SetAttribute("Solid", item.CanCollide)
		table.insert(pieces, { part = item, role = role, n = n })
	end
	if #pieces == 0 then
		clone:Destroy()
		return false
	end
	-- grouped by role, then by number: rock_1 before rock_2 (the primary piece, the light)
	table.sort(pieces, function(a, b)
		if a.role ~= b.role then
			return a.role < b.role
		end
		return a.n < b.n
	end)
	local function first(role: string): BasePart?
		for _, piece in pieces do
			if piece.role == role then
				return piece.part
			end
		end
		return nil
	end
	for _, piece in pieces do
		piece.part.Parent = model
	end
	clone:Destroy()
	model.PrimaryPart = first(GatherMesh.PRIMARY[category]) or pieces[1].part
	local light = GatherMesh.light(kind.id)
	if light then
		for _, role in GatherMesh.LIGHT[category] do
			local p = first(role)
			if p then
				addLight(p, light)
				break
			end
		end
	end
	return true
end

-- Owner 2026-12-07: ores and herbs are procedural rock clusters and plants (Logic/GatherLayout, Data/GatherLooks),
-- seeded by the node's kind and place so a node always looks the same; fishing spots keep their sign post and buoys.
local function buildModel(kind: GatherNodes.NodeKind, at: Vector3, seed: number, buoys: { Vector3 }?): Model
	local model = Instance.new("Model")
	model.Name = kind.id
	local color = Color3.fromHex(kind.look.color)
	local accent = Color3.fromHex(kind.look.accent)
	-- owner 2026-12-07: the Blender model of the kind when it is imported, the procedural parts otherwise
	local layout = if kind.category ~= "fishing" then GatherLayout.build(kind.id, seed) else nil
	if layout and buildMesh(model, kind, at, seed) then
		return model
	end
	if layout then
		for _, s in layout do
			local offset = Vector3.new(s.pos[1], s.pos[2], s.pos[3])
			if s.grounded then
				offset += Vector3.new(0, terrainDrop(at, offset), 0)
			end
			local p = part(model, {
				Name = s.name,
				Shape = SHAPES[s.shape] or Enum.PartType.Block,
				Size = Vector3.new(s.size[1], s.size[2], s.size[3]),
				CFrame = CFrame.new(at + offset) * CFrame.fromEulerAnglesYXZ(s.rot[1], s.rot[2], s.rot[3]),
				Color = Color3.fromHex(s.color),
				Material = (Enum.Material :: any)[s.material] or Enum.Material.Rock,
				Transparency = s.transparency,
				CanCollide = s.solid,
				CastShadow = s.solid or s.size[1] * s.size[2] * s.size[3] > 0.5,
			})
			if s.primary then
				model.PrimaryPart = p
			end
			if s.light then
				addLight(p, s.light)
			end
		end
	else
		-- Fishing spot marker at the water's edge (the layout provides the lake): sign post and buoys.
		local post = part(model, {
			Name = "Post",
			Size = Vector3.new(0.6, 6, 0.6),
			CFrame = CFrame.new(at + Vector3.new(0, 3, 0)),
			Color = Color3.fromHex("#5A4632"),
			Material = Enum.Material.Wood,
			CanCollide = false,
		})
		model.PrimaryPart = post
		part(model, {
			Name = "Sign",
			Size = Vector3.new(3, 1.6, 0.3),
			CFrame = CFrame.new(at + Vector3.new(0, 5.4, 0)),
			Color = color,
			Material = Enum.Material.WoodPlanks,
			CanCollide = false,
		})
		local centre = Vector3.zero
		local list: { Vector3 } = buoys or {}
		for _, p in list do
			part(model, {
				Name = "Buoy",
				Shape = Enum.PartType.Ball,
				Size = Vector3.new(1, 1, 1),
				CFrame = CFrame.new(p),
				Color = accent,
				Material = Enum.Material.Neon,
				CanCollide = false,
			})
			centre += p / #list
		end
		-- the client lands the bobber here (Controllers/GatherController)
		model:SetAttribute("Pond", centre)
	end
	return model
end

-- Ground below a map point (terrain and map geometry; starts low so cave roofs are not hit). S26: on maps with a
-- height function the ray starts over the planned ground (the Meadows' plateau is 25 studs high).
local function groundAt(position: Vector3, planned: number?): Vector3
	if planned then
		position = Vector3.new(position.X, position.Y + planned, position.Z)
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { Workspace.Terrain }
	params.IgnoreWater = true
	local hit = Workspace:Raycast(position + Vector3.new(0, 14, 0), Vector3.new(0, -60, 0), params)
	return if hit then hit.Position else position + Vector3.new(0, FLOOR_TOP, 0)
end

-- Studio review 2026-10-21: a fishing spot's buoys face the water (Logic/FishingSpots: +Z, or the nearest turn by 45
-- degrees that puts all three on water the voxels show, the rule the generators placed the spot by) and float on its
-- surface. Maps without a height function keep +Z at the spot's ground.
local function fishingBuoys(map: Maps.MapDef, x: number, z: number, at: Vector3, fixed: number?): { Vector3 }
	local face = fixed or 0
	if not fixed and MapTerrain.has(map.id) then
		face = FishingSpots.face(function(px: number, pz: number): number
			return MapTerrain.height(map.id, px, pz) or 0
		end, function(px: number, pz: number): number?
			return MapTerrain.water(map.id, px, pz)
		end, x, z) or 0
	end
	local out = {}
	for _, b in FishingSpots.buoys(x, z, face) do
		local level = MapTerrain.water(map.id, b[1], b[2])
		local y = if level then map.offset.y + level - 0.2 else at.Y - 0.2
		table.insert(out, Vector3.new(map.offset.x + b[1], y, map.offset.z + b[2]))
	end
	return out
end

-- 2026-12-28: every kind's places as an attribute of the nodes' folder, so the quest guide knows them past the
-- streaming range (UI/QuestAim); written once per batch.
local places: { [string]: { GatherSpot.Place } } = {}
local unsaid: { [string]: boolean } = {}
local function tellPlace(folder: Instance, kindId: string, mapId: string, x: number, z: number)
	local list = places[kindId] or {}
	places[kindId] = list
	table.insert(list, { map = mapId, x = x, z = z })
	if next(unsaid) == nil then
		task.delay(1, function()
			for kind in unsaid do
				folder:SetAttribute(`Places_{kind}`, GatherSpot.encode(places[kind]))
			end
			table.clear(unsaid)
		end)
	end
	unsaid[kindId] = true
end

function GatherService.Spawn(kindId: string, mapId: string, x: number, z: number): Node?
	local kind = GatherNodes.get(kindId)
	local map = Maps.get(mapId)
	if not kind or not map then
		return nil
	end
	local folder = Workspace:FindFirstChild("World") and Workspace.World:FindFirstChild("GatherNodes")
	if not folder then
		return nil
	end
	local at = groundAt(Vector3.new(map.offset.x + x, map.offset.y, map.offset.z + z), MapTerrain.height(mapId, x, z))
	-- R09: a spot on a model's deck over the water (the Fisher's Haven's jetty): the deck's height, its own turn
	local deck = if kind.category == "fishing" then WorldModels.deckSpotAt(mapId, x, z) else nil
	if deck then
		at = Vector3.new(map.offset.x + x, map.offset.y + deck.y, map.offset.z + z)
	end
	local uid = HttpService:GenerateGUID(false)
	local seed = Rng.seedOf(`{kind.id}:{mapId}:{math.floor(x)}:{math.floor(z)}`)
	local buoys = if kind.category == "fishing" then fishingBuoys(map, x, z, at, deck and deck.face) else nil
	-- R10: a spot fishing through an ice hole (the trappers' camp): the three buoys bob in the hole, just under the ice
	local hole = deck and deck.hole
	if buoys and hole then
		buoys = {}
		for i = 1, 3 do
			local a = i * 2.1
			local r = hole.r * 0.35
			table.insert(
				buoys,
				Vector3.new(
					map.offset.x + hole.x + math.cos(a) * r,
					at.Y - 0.2,
					map.offset.z + hole.z + math.sin(a) * r
				)
			)
		end
	end
	local model = buildModel(kind, at, seed, buoys)
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	model:SetAttribute("Kind", kind.id)
	model:SetAttribute("Uid", uid)
	local spot = GatherSpot.key(mapId, kind.id, x, z)
	model:SetAttribute("Available", true)
	model:SetAttribute("Spot", spot)
	CollectionService:AddTag(model, TAG)
	model.Parent = folder
	tellPlace(folder, kind.id, mapId, x, z)
	local node: Node = { uid = uid, kind = kind, position = at, model = model, spot = spot, map = mapId, x = x, z = z }
	nodes[uid] = node
	return node
end

-- Owner 2026-12-15: the fishing spots standing on this server (ShoalService picks among them).
function GatherService.FishingNodes(): { Node }
	local out = {}
	for _, node in nodes do
		if node.kind.category == "fishing" and node.kind.spot then
			table.insert(out, node)
		end
	end
	return out
end

function GatherService.Get(uid: string): Node?
	return nodes[uid]
end

-- Distance from the player to the node, in studs (math.huge without a character).
function GatherService.Distance(player: Player, node: Node): number
	local root = rootOf(player)
	if not root then
		return math.huge
	end
	local offset = root.Position - node.position
	return Vector3.new(offset.X, 0, offset.Z).Magnitude
end

-- Range check that accounts for the pond size of fishing spots.
function GatherService.InRange(player: Player, node: Node): boolean
	local range = GatherNodes.RANGE + (if node.kind.category == "fishing" then 14 else 2)
	return GatherService.Distance(player, node) <= range
end

-- The look of gathering on the character (P3): attributes for every client, the pickaxe for ore, the weapon away.
local function showGather(player: Player, node: Node, duration: number)
	local model = player.Character
	if not model then
		return
	end
	if model:GetAttribute("RodOut") == true then
		FishingService.Stow(player)
	end
	EquipmentService.SetStowed(player, true)
	if node.kind.category == "ore" then
		PickBuild.attach(model)
	end
	local anchor = node.model.PrimaryPart
	model:SetAttribute("GatherAt", if anchor then anchor.Position else node.position)
	model:SetAttribute("GatherKind", node.kind.id)
	model:SetAttribute("GatherTime", duration)
	model:SetAttribute("GatherAct", node.kind.category)
end

local function hideGather(player: Player, model: Model?)
	if model then
		PickBuild.remove(model)
		model:SetAttribute("GatherAct", nil)
		model:SetAttribute("GatherTime", nil)
		model:SetAttribute("GatherKind", nil)
		model:SetAttribute("GatherAt", nil)
	end
	if model and model:GetAttribute("RodOut") == true then
		return -- the rod came out meanwhile: the weapon stays away
	end
	EquipmentService.SetStowed(player, false)
end

local function stop(player: Player, notify: boolean)
	local current = active[player]
	if not current then
		return
	end
	active[player] = nil
	hideGather(player, player.Character)
	if PlayerStateService.HasState(player) then
		PlayerStateService.Set(player, { "gather" }, nil)
	end
	if notify then
		Net.Fire(player, "Toast", "gather.interrupted", nil, "warning")
	end
end

function GatherService.Busy(player: Player): boolean
	return active[player] ~= nil
end

-- Server time until which `player` cannot gather `spot` again (nil: free).
local function spentUntil(player: Player, spot: string): number?
	local list = spent[player.UserId]
	local untilTime = list and list[spot]
	if untilTime and untilTime > Workspace:GetServerTimeNow() then
		return untilTime
	end
	return nil
end

-- The player's spent spots into the state branch `gatherSpent` (after a fresh state tree).
local function mirrorSpent(player: Player)
	if not PlayerStateService.HasState(player) then
		return
	end
	local list = spent[player.UserId]
	if list then
		GatherSpot.prune(list, Workspace:GetServerTimeNow())
	end
	PlayerStateService.Set(player, { "gatherSpent" }, if list then table.clone(list) else {})
end

-- `player` gathered `node`: spent for them until its respawn; the state entry goes when the time is over.
local function markSpent(player: Player, node: Node)
	local userId = player.UserId
	local list = spent[userId]
	if not list then
		list = {}
		spent[userId] = list
	end
	local untilTime = Workspace:GetServerTimeNow() + node.kind.respawn
	list[node.spot] = untilTime
	PlayerStateService.Set(player, { "gatherSpent", node.spot }, untilTime)
	task.delay(node.kind.respawn, function()
		local now = spent[userId]
		if now and now[node.spot] == untilTime then
			now[node.spot] = nil
			if player.Parent and PlayerStateService.HasState(player) then
				PlayerStateService.Set(player, { "gatherSpent", node.spot }, nil)
			end
		end
	end)
end

local function rollLoot(node: Node): { { id: string, n: number } }
	local result = {}
	for _, entry in node.kind.loot do
		if rng:chance(entry.chance) then
			table.insert(result, { id = entry.id, n = rng:int(entry.min, entry.max) })
		end
	end
	return result
end

-- alchemia: kociol (2026-12-15): gatherings while the Gatherer's Draught works (every Experiments.GATHER_EVERY-th gives
-- one more of its first drop); the count starts anew when the potion ends.
local gathered: { [Player]: number } = {}

local function gathererBonus(player: Player, loot: { { id: string, n: number } })
	local char: any = PlayerStateService.GetCharacter(player)
	local state = if char then Experiment.sanitize(char.cauldron) else nil
	if not Experiment.isActive(state, "gatherer", Clock.now()) then
		gathered[player] = nil
		return
	end
	local n = (gathered[player] or 0) + 1
	gathered[player] = n
	local bonus = Experiment.gatherBonus(n)
	if bonus > 0 and loot[1] then
		loot[1].n += bonus
	end
end

local function finish(player: Player, node: Node)
	local loot = rollLoot(node)
	gathererBonus(player, loot)
	local stacks = {}
	for _, drop in loot do
		table.insert(stacks, ItemRoll.makeStack(drop.id, drop.n, "check"))
	end
	if not InventoryService.CanFit(player, stacks) then
		Net.Fire(player, "Toast", "inventory.full", nil, "error")
		return
	end
	for _, drop in loot do
		InventoryService.GiveNew(player, drop.id, drop.n)
		Net.Fire(player, "Toast", "gather.got", { name = `#item:{drop.id}:0`, n = drop.n }, "success")
		QuestEvents.fire(
			player,
			"gather",
			{ kind = node.kind.id, category = node.kind.category, itemId = drop.id, n = drop.n }
		)
	end
	markSpent(player, node)
end

local function startGather(player: Player, uid: string): (boolean, string?, number?)
	local node = nodes[uid]
	if not node or node.kind.category == "fishing" then
		return false, "error.badRequest"
	end
	if not PlayerStateService.GetCharacter(player) or ResourceService.IsDead(player) then
		return false, "error.wrongPhase"
	end
	if spentUntil(player, node.spot) then
		return false, "gather.depleted" -- the client hides the prompt of a spent node; this is a late press
	end
	if active[player] then
		return false, "gather.already"
	end
	if not GatherService.InRange(player, node) then
		return false, "npc.error.tooFar"
	end
	local tool = node.kind.tool
	if tool and InventoryService.Count(player, tool) < 1 then
		return false, `gather.needTool.{tool}`
	end
	local root = rootOf(player)
	if not root then
		return false, "error.wrongPhase"
	end
	MountService.Dismount(player, "action") -- S96: gathering needs standing next to the node
	tokenCounter += 1
	local token = tokenCounter
	active[player] = { uid = uid, token = token }
	local duration = node.kind.time
	showGather(player, node, duration)
	PlayerStateService.Set(player, { "gather" }, {
		endsAt = Workspace:GetServerTimeNow() + duration,
		duration = duration,
		kind = node.kind.id,
		category = node.kind.category,
	})
	local start = root.Position
	task.spawn(function()
		local finishAt = os.clock() + duration
		while os.clock() < finishAt do
			task.wait(0.1)
			local current = active[player]
			if not current or current.token ~= token then
				return
			end
			local now = rootOf(player)
			local model = player.Character
			if
				not now
				or ((now.Position - start) * Vector3.new(1, 0, 1)).Magnitude > GatherNodes.MOVE_LIMIT
				or ResourceService.IsDead(player)
				or (model ~= nil and model:GetAttribute("RodOut") == true) -- the rod came out
			then
				stop(player, true)
				return
			end
		end
		local current = active[player]
		if not current or current.token ~= token then
			return
		end
		stop(player, false)
		if not spentUntil(player, node.spot) then
			finish(player, node)
		end
	end)
	return true, nil, duration
end

-- Admin /nodes respawn: every player's gathered nodes are free again; returns how many were spent.
function GatherService.RespawnAll(): number
	local count = 0
	for _, list in spent do
		for _ in list do
			count += 1
		end
	end
	table.clear(spent)
	for _, player in Players:GetPlayers() do
		mirrorSpent(player)
	end
	return count
end

function GatherService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	InventoryService = registry.Get("InventoryService")
	ResourceService = registry.Get("ResourceService")
	CharacterService = registry.Get("CharacterService")
	WorldService = registry.Get("WorldService")
	MountService = registry.Get("MountService")
	EquipmentService = registry.Get("EquipmentService")
	FishingService = registry.Get("FishingService")
end

function GatherService.Start()
	local world = Workspace:WaitForChild("World")
	local folder = Instance.new("Folder")
	folder.Name = "GatherNodes"
	folder.Parent = world
	-- Nodes of every map built so far; S45: maps built later in the background get theirs when they are done.
	local spawnedMaps: { [string]: boolean } = {}
	for _, placement in WorldService.GetNodePlacements() do
		GatherService.Spawn(placement.kind, placement.map, placement.x, placement.z)
		spawnedMaps[placement.map] = true
	end
	-- 2026-12-24: a map built in the background gets its nodes a few per frame (all at once held the server for half a
	-- second on a slow machine)
	local function spawnMap(mapId: string)
		local placed = 0
		for _, placement in table.clone(WorldService.GetNodePlacements()) :: { any } do
			if placement.map == mapId then
				GatherService.Spawn(placement.kind, placement.map, placement.x, placement.z)
				placed += 1
				if placed % Config.WorldBuild.nodesPerStep == 0 then
					task.wait()
				end
			end
		end
	end
	WorldService.MapBuilt:Connect(function(mapId: string)
		if not spawnedMaps[mapId] then
			spawnedMaps[mapId] = true
			task.spawn(spawnMap, mapId)
		end
	end)

	PlayerStateService.Ready:Connect(mirrorSpent)
	for _, player in Players:GetPlayers() do
		mirrorSpent(player)
	end
	-- spent spots of players who left are dropped once their time is over
	task.spawn(function()
		while true do
			task.wait(60)
			local now = Workspace:GetServerTimeNow()
			for userId, list in spent do
				GatherSpot.prune(list, now)
				if next(list) == nil then
					spent[userId] = nil
				end
			end
		end
	end)

	Net.Handle("StartGather", startGather)
	Net.On("CancelGather", function(player: Player)
		stop(player, false)
	end)
	ResourceService.Damaged:Connect(function(player: Player, amount: number)
		if amount > 0 and active[player] then
			stop(player, true)
		end
	end)
	CharacterService.CharacterLeaving:Connect(function(player: Player)
		stop(player, false)
	end)
	Players.PlayerRemoving:Connect(function(player)
		stop(player, false)
		gathered[player] = nil
	end)
end

return GatherService

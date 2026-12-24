--!strict
-- Stands the caves' Blender rooms (Data/CaveModels, Logic/CaveModels): every mesh is a copy of its MeshPart from the
-- theme's pack (ReplicatedStorage.Assets.Kit.cave.cave_pack_<theme>_01, tools/kit/cave_models.py), sized and placed from
-- the data, so neither the import's scale nor its pivot matters. The server (World/CaveLayout) stands them all but the
-- `fine` ones, which each client stands for itself (Controllers/CaveDetailController), and adds the lights, flames and
-- the invisible collision. Without the packs (or with the kit off) `on` is false on both sides: the dressing's own
-- pieces, light and colours stay.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local BlueprintBuild = require(script.Parent.BlueprintBuild)
local Config = require(ReplicatedStorage.Shared.Config)
local KitAssets = require(script.Parent.KitAssets)
local Logic = require(ReplicatedStorage.Shared.Logic.CaveModels)
local TownModels = require(script.Parent.TownModels)

local CaveModels = {}

-- Placements with a `sign` (attribute Sign): the server's Entities/HallSign finds them near a point of the fight.
CaveModels.SIGN_TAG = "HallSign"

-- Do the map's models stand here (all of its packs imported, the kit on)?
function CaveModels.on(mapId: string): boolean
	local map = Logic.get(mapId)
	if not map or Config.Kit.skipMaps[mapId] then
		return false
	end
	for _, pack in map.packs do
		if not TownModels.present(pack) then
			return false
		end
	end
	return true
end

-- The dressing's Builds without those the models stand for (server shell and client detail alike).
function CaveModels.skip(mapId: string, builds: { any }): { any }
	return if CaveModels.on(mapId) then Logic.skip(mapId, builds) else builds
end

-- The dressing's life points (particles) beside the models.
function CaveModels.life<T>(mapId: string, points: { T }): { T }
	return if CaveModels.on(mapId) then Logic.life(mapId, points) else points
end

-- Studio's 3D import cuts a mesh's name at 50 characters ("..._01_zelazo2__CorrodedMet"), so both sides compare that much.
local NAME_MAX = 50
local function cut(name: string): string
	return string.sub(name, 1, NAME_MAX)
end

-- A pack's meshes by their names in the data (`cut`), ready to copy.
local indexed: { [Model]: { [string]: MeshPart } } = setmetatable({}, { __mode = "k" }) :: any
local function meshes(pack: string): { [string]: MeshPart }
	local template = KitAssets.model(pack)
	if not template then
		return {}
	end
	local found = indexed[template]
	if found then
		return found
	end
	local list: { [string]: MeshPart } = {}
	for _, d in template:GetDescendants() do
		if d:IsA("MeshPart") and not KitAssets.isMarker(d) then
			for _, child in d:GetChildren() do
				child:Destroy()
			end
			d.TextureID = ""
			d.CastShadow = false -- no sun below ground, and the lamps cast none
			list[cut(TownModels.meshName(d))] = d
		end
	end
	indexed[template] = list
	return list
end

-- The size along the part's own axes that fills `size` along the frame's (the import may turn a mesh by quarters).
local function turned(rotation: CFrame, size: Vector3): Vector3
	local function along(axis: Vector3): number
		local x, y, z = math.abs(axis.X), math.abs(axis.Y), math.abs(axis.Z)
		return if x >= y and x >= z then size.X elseif y >= z then size.Y else size.Z
	end
	return Vector3.new(along(rotation.XVector), along(rotation.YVector), along(rotation.ZVector))
end

local function tag(part: BasePart, fx: string, build: string)
	part:SetAttribute("Fx", fx)
	part:SetAttribute("Build", build)
	CollectionService:AddTag(part, BlueprintBuild.FX_TAG)
end

local function hidden(name: string, size: Vector3, cf: CFrame, solid: boolean): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Size = size
	part.CFrame = cf
	part.Anchored = true
	part.CanCollide = solid
	part.CanQuery = solid
	part.CanTouch = false
	part.CastShadow = false
	part.Transparency = 1
	part.Locked = true
	return part
end

-- 2026-12-24 (the game's screenshots): amber neon (lanterns, candles) burns out to lemon yellow; a third of white keeps
-- it the warm light of the drawn cards.
local function glow(color: Color3, material: string): Color3
	local amber = material == "Neon" and color.R > 0.9 and color.G > 0.55 and color.G < 0.85 and color.B < 0.5
	return if amber then color:Lerp(Color3.new(1, 1, 1), 0.33) else color
end

-- Stands the map's placements (`fine`: only the decoration of the clients, else everything but it) under `parent`.
-- Returns the number of parts made.
function CaveModels.place(mapId: string, origin: Vector3, parent: Instance, fine: boolean, pace: (() -> ())?): number
	local map = Logic.get(mapId)
	if not map then
		return 0
	end
	local source: { [string]: MeshPart } = {}
	for _, pack in map.packs do
		for name, part in meshes(pack) do
			source[name] = part
		end
	end
	local made, missing = 0, 0
	local names: { string } = {}
	for i, place in map.place do
		if (place.fine == true) ~= fine then
			continue
		end
		local id = `CaveModel_{i}`
		local model = Instance.new("Model")
		model.Name = place.model
		if place.sign then
			model:SetAttribute("Sign", place.sign)
			model:SetAttribute("At", origin + Vector3.new(place.p[1], place.p[2], place.p[3]))
			CollectionService:AddTag(model, CaveModels.SIGN_TAG)
		end
		local data = Logic.model(place.model)
		local turn = CFrame.Angles(0, math.rad(Logic.yaw(place)), 0)
		local function at(p: { number }): CFrame
			local x, y, z = Logic.point(place, p)
			return CFrame.new(origin + Vector3.new(x, y, z)) * turn
		end
		for _, mesh in data.meshes do
			local template = source[cut(mesh.n)]
			if not template then
				missing += 1
				if missing <= 5 then
					table.insert(names, mesh.n)
				end
				continue
			end
			local part = template:Clone()
			local rotation = template.CFrame.Rotation
			local look = Logic.look(map, place, mesh)
			part.Name = mesh.n
			part.Size = turned(rotation, Vector3.new(Logic.size(place, mesh)))
			part.CFrame = at(mesh.c) * rotation
			local material = Logic.material(mesh.part, look.m)
			local color = Color3.fromHex(look.color)
			part.Color = glow(Color3.new(Logic.tone(color.R, color.G, color.B, material)), material)
			part.Material = (Enum.Material :: any)[material]
			part.Transparency = mesh.t or 0
			if mesh.fx then
				tag(part, mesh.fx, id)
				if mesh.fx == "fire" then
					part:SetAttribute("FxColor", part.Color) -- R02: a modelled flame burns in its own colour
				end
			end
			part.Parent = model
			made += 1
		end
		for _, p in data.fires or {} :: { { number } } do
			local flame = hidden("Flame", Vector3.new(1.4, 0.4, 1.4), at(p), false)
			tag(flame, "fire", id)
			flame.Parent = model
			made += 1
		end
		local lights = {}
		for _, l in (place.lights or {}) :: { any } do
			-- TownModels.lights scales nothing: the point goes in scaled
			local light = table.clone(l)
			for _, key in { "p", "to" } do
				local p = l[key]
				if p then
					light[key] = { p[1] * place.s[1], p[2] * place.s[2], p[3] * place.s[3] }
				end
			end
			table.insert(lights, light)
		end
		if #lights > 0 then
			TownModels.lights({ lights = lights } :: any, at({ 0, 0, 0 }), model, id)
			made += #lights
		end
		model.Parent = parent
		if pace then
			pace()
		end
	end
	if missing > 0 then
		warn(
			`[CaveModels] {mapId}: {missing} meshes missing in the packs of Assets.Kit.cave, e.g. {table.concat(
				names,
				", "
			)} (import them again)`
		)
	end
	if not fine then
		local fills = {}
		for _, l in Logic.fills(mapId) do
			-- (the point in the lights' own frame: -x, z, y)
			table.insert(fills, {
				p = { -l.p[1], l.p[3], l.p[2] },
				color = l.color,
				range = l.range,
				brightness = l.brightness,
				tag = "light",
			})
		end
		if #fills > 0 then
			local model = Instance.new("Model")
			model.Name = "RoomLights"
			TownModels.lights({ lights = fills } :: any, CFrame.new(origin), model, "RoomLights")
			model.Parent = parent
			made += #fills
		end
		local walls = Instance.new("Folder")
		walls.Name = "CaveModelCollision"
		walls.Parent = parent
		for _, box in Logic.solids(mapId) do
			hidden(
				"Collide",
				Vector3.new(box.sx, box.sy, box.sz),
				CFrame.new(origin + Vector3.new(box.x, box.y, box.z)) * CFrame.Angles(0, math.rad(box.rot), 0),
				true
			).Parent =
				walls
			made += 1
		end
		for _, post in map.posts do
			local pillar = hidden(
				"Collide",
				Vector3.new(24, post[3] * 2, post[3] * 2),
				CFrame.new(origin + Vector3.new(post[1], 10, post[2])) * CFrame.Angles(0, 0, math.pi / 2),
				true
			)
			pillar.Shape = Enum.PartType.Cylinder
			pillar.Parent = walls
			made += 1
		end
	end
	return made
end

return CaveModels

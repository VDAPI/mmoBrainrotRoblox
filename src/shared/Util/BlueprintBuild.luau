--!strict
-- Turns TownGen Blueprints into Parts (S21). Shared by both sides: the server builds the "shell" level of every
-- city Build when the map is built; the client builds "detail" and "fine" near the camera. The pieces and their
-- order are deterministic, so both sides agree without sending anything over the network.
--
-- Piece format: src/shared/Logic/TownGen/Blueprint.luau. World frame of a piece:
--   CFrame.new(origin + at) * CFrame.Angles(0, rad(at.rot), 0) * CFrame.new(p, r[1..9])
-- Uneven balls (ellipsoids: tree crowns, bushes, haystacks) are Blocks with a Sphere SpecialMesh, because a Part
-- with Shape = Ball is always a sphere.

local CollectionService = game:GetService("CollectionService")

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Kit = require(ReplicatedStorage.Shared.Data.Kit)
local KitAssets = require(script.Parent.KitAssets)
local KitCollision = require(ReplicatedStorage.Shared.Logic.KitCollision)
local KitPaint = require(ReplicatedStorage.Shared.Logic.KitPaint)
local Steps = require(ReplicatedStorage.Shared.Logic.Steps)

local BlueprintBuild = {}

-- CollectionService tag on every piece with a client behaviour; the behaviour name is in the "Fx" attribute
-- ("window", "lamp", "fire", "smoke", "flag", "wheel", "wheelAxle", "sail", "sailAxle", "water", "portal") and the
-- Build name in the "Build" attribute (rotating parts find their axle by it: the windmill's sails are split
-- between the server shell and the client detail models).
BlueprintBuild.FX_TAG = KitAssets.FX_TAG

-- "near" (2026-12-23, miasto-plynnosc): the city's small kit slots (Data/Kit.NEAR), no pieces of its own.
-- "far" (miasto R24): the farmland's plain look alone (built without `kit`); its pieces also come with "detail" in the
-- slots that have no model.
export type Lods = { shell: boolean?, detail: boolean?, near: boolean?, fine: boolean?, far: boolean? }

export type Build = {
	name: string,
	bp: any, -- TownGen Blueprint: { pieces, lights, shell, detail, fine }
	at: { x: number, y: number, z: number, rot: number },
	tag: string?,
	gate: any?,
}

export type Result = {
	model: Model?,
	parts: number,
	tagged: { [string]: { BasePart } },
}

-- Yields with task.wait() after every `every` parts (shared across calls); nil never yields.
export type Pacer = { every: number, left: number }

local colors: { [string]: Color3 } = {}
local materials: { [string]: Enum.Material } = {}

local function colorOf(hex: string): Color3
	local c = colors[hex]
	if not c then
		c = Color3.fromHex(hex)
		colors[hex] = c
	end
	return c
end

-- The colour of a kit lantern's glowing glass (Logic/KitPaint: Neon shows a warm light too yellow).
local function lit(hex: string): Color3
	local c = colorOf(hex)
	return Color3.new(KitPaint.tone(c.R, c.G, c.B, "Neon"))
end

local function materialOf(name: string): Enum.Material
	local m = materials[name]
	if not m then
		local ok, value = pcall(function()
			return (Enum.Material :: any)[name]
		end)
		m = if ok and typeof(value) == "EnumItem" then value :: Enum.Material else Enum.Material.SmoothPlastic
		materials[name] = m
	end
	return m :: Enum.Material
end

-- Building frame (map offset + at) for a Build.
function BlueprintBuild.frame(build: Build, origin: Vector3): CFrame
	local at = build.at
	return CFrame.new(origin.X + at.x, origin.Y + at.y, origin.Z + at.z) * CFrame.Angles(0, math.rad(at.rot), 0)
end

local function makePart(piece: any): BasePart
	local s = piece.s
	local size = piece.size
	local part: BasePart
	if s == "wedge" then
		part = Instance.new("WedgePart")
	elseif s == "corner" then
		part = Instance.new("CornerWedgePart")
	else
		local p = Instance.new("Part")
		if s == "cyl" then
			p.Shape = Enum.PartType.Cylinder
		elseif s == "ball" then
			if math.abs(size[1] - size[2]) < 0.01 and math.abs(size[1] - size[3]) < 0.01 then
				p.Shape = Enum.PartType.Ball
			else
				local mesh = Instance.new("SpecialMesh")
				mesh.MeshType = Enum.MeshType.Sphere
				mesh.Parent = p
			end
		end
		p.TopSurface = Enum.SurfaceType.Smooth
		p.BottomSurface = Enum.SurfaceType.Smooth
		part = p
	end
	part.Size = Vector3.new(size[1], size[2], size[3])
	return part
end

local function worldBox(cf: CFrame, size: Vector3): KitCollision.Box
	local _, _, _, r00, r01, r02, r10, r11, r12, r20, r21, r22 = cf:GetComponents()
	local p = cf.Position
	return KitCollision.aabb(
		{ p.X, p.Y, p.Z },
		{ r00, r01, r02, r10, r11, r12, r20, r21, r22 },
		{ size.X / 2, size.Y / 2, size.Z / 2 }
	)
end

-- 2026-12-09 (owner: floating on invisible things; Logic/KitCollision): a placed kit model either collides by itself
-- (`solid`: every part but its stone skirt, the slot's hidden pieces were never built) or leaves collision to the
-- slot's hidden shell pieces `hidden`, of which only those inside the model's box keep it.
function BlueprintBuild.fitCollision(model: Model, solid: boolean, hidden: { BasePart }?)
	if solid then
		for _, d in model:GetDescendants() do
			if
				d:IsA("BasePart")
				and d.Name ~= "Skirt"
				and not KitAssets.isMarker(d)
				and KitCollision.meshCollides(KitAssets.meshName(d))
			then
				d.CanCollide = true
			end
		end
		return
	end
	if not hidden then
		return
	end
	local cf, size = model:GetBoundingBox()
	local box = worldBox(cf, size)
	for _, part in hidden do
		if not KitCollision.keepPiece(worldBox(part.CFrame, part.Size), box) then
			part.CanCollide = false
		end
	end
end

-- Builds the pieces of `build` whose LOD is enabled in `lods` into a new Model named after the Build, parented to
-- `parent`. Lights come with the "detail" level, except portal lights, which come with "shell". Returns the model
-- (nil when nothing matched), the number of parts and the parts with a behaviour tag, grouped by tag.
-- W02: with a `kit` resolver (Util/KitAssets.resolver), every kit slot of the Blueprint that has a model gets that
-- model on the slot's level instead of its pieces; the slot's colliding shell pieces stay as invisible collision
-- inside the model's box (2026-12-09), or the model collides by itself (Logic/KitCollision, whole houses).
-- W29: `drop(slot, foot)` (foot = the slot's world position) true leaves a kit slot out entirely (its model and its
-- pieces): the client thins its filler trees and undergrowth at a low graphics level (Logic/GraphicsLevel.keepSlot).
function BlueprintBuild.build(
	build: Build,
	origin: Vector3,
	lods: Lods,
	parent: Instance,
	pacer: Pacer?,
	kit: KitAssets.Resolver?,
	drop: ((slot: any, foot: Vector3) -> boolean)?
): Result
	local result: Result = { model = nil, parts = 0, tagged = {} }
	local bp = build.bp
	local model: Model? = nil
	local base = BlueprintBuild.frame(build, origin)
	-- W02: the slots that get a kit model (index -> placement)
	local placed: { [number]: KitAssets.Placement } = {}
	local slots = bp.kits
	-- W29: the slots left out at this graphics level
	local dropped: { [number]: boolean } = {}
	if drop and slots then
		for i, slot in slots do
			if slot.lod ~= "shell" and drop(slot, base * Vector3.new(slot.p[1], slot.p[2], slot.p[3])) then
				dropped[i] = true
			end
		end
	end
	-- 2026-12-09 (Logic/KitCollision): the placed slots whose model collides by itself (no hidden pieces) and the
	-- hidden colliding pieces of the others, checked against their model's box once it stands
	local solidModel: { [number]: boolean } = {}
	local hiddenSolid: { [number]: { BasePart } } = {}
	if kit and slots then
		for i, slot in slots do
			if dropped[i] then
				continue
			end
			local placement = kit(slot, base)
			if placement then
				placed[i] = placement
				-- only on the server's level (a client-placed model's collision would be the local player's alone)
				solidModel[i] = slot.lod == "shell"
					and KitCollision.modelCollides(slot.key)
					and KitAssets.solidOk(placement.template)
			end
		end
	end
	local function ensureModel(): Model
		if not model then
			local m = Instance.new("Model")
			m.Name = build.name
			model = m
		end
		return model :: Model
	end
	for _, piece in bp.pieces do
		Steps.pause() -- (a paced build of the server, World/WorldBuilder; the model joins the world whole)
		local pieceLod: string = piece.lod
		if not (lods :: any)[pieceLod] and not (pieceLod == "far" and lods.detail) then
			continue
		end
		if piece.k ~= nil and dropped[piece.k] then
			continue
		end
		local hidden = piece.k ~= nil and placed[piece.k] ~= nil
		if piece.only ~= nil and (piece.only == "model") ~= hidden then
			continue -- miasto R23: the collision of the model or of the generator's own look, never both
		end
		-- 2026-12-08: a prop's fire or lamp piece stays as the invisible anchor of its effect (Blueprint.beginProp)
		local anchor = hidden
			and piece.tag ~= nil
			and piece.tag ~= "barrier"
			and slots ~= nil
			and (slots :: any)[piece.k].fx == true
		if hidden and not (piece.col and piece.lod == "shell") and not anchor then
			continue -- W02: drawn by the kit model
		end
		if hidden and not anchor and solidModel[piece.k] then
			continue -- 2026-12-09: the model collides by itself
		end
		local part = makePart(piece)
		local p, r = piece.p, piece.r
		part.CFrame = base * CFrame.new(p[1], p[2], p[3], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9])
		part.Color = colorOf(piece.c)
		part.Material = materialOf(piece.m)
		part.Anchored = true
		part.CanCollide = piece.col
		-- CanQuery only matters for non-colliding parts; keep clicks and camera rays off decorations
		part.CanQuery = piece.col or piece.q
		part.CanTouch = false
		part.Locked = true
		local t = if hidden then 1 else piece.t or 0
		part.Transparency = t
		local size = piece.size
		part.CastShadow = t < 0.5 and piece.shadow ~= false and math.max(size[1], size[2], size[3]) >= 2
		if hidden then
			part.CanQuery = false -- W02: the kit model's collision, never clicked
			if solidModel[piece.k] then
				part.CanCollide = false -- an effect anchor only
			elseif part.CanCollide and piece.only == "model" then
				part:SetAttribute("KitHidden", true) -- made for this model: nothing to check against its box
			elseif part.CanCollide then
				part:SetAttribute("KitHidden", true)
				local list = hiddenSolid[piece.k]
				if not list then
					list = {}
					hiddenSolid[piece.k] = list
				end
				table.insert(list, part)
			end
		end
		if piece.tag == "barrier" then
			part.Name = "Barrier" -- the gates' invisible walls (WorldBuilder.auditInvisible: intended)
		end
		if piece.tag and piece.tag ~= "barrier" then
			part:SetAttribute("Fx", piece.tag)
			part:SetAttribute("Build", build.name)
			if piece.fxColor then
				-- S45: violet ritual fire, cold blue flames and lamps (TownFxController reads it)
				part:SetAttribute("FxColor", colorOf(piece.fxColor))
			end
			CollectionService:AddTag(part, BlueprintBuild.FX_TAG)
			local list = result.tagged[piece.tag]
			if not list then
				list = {}
				result.tagged[piece.tag] = list
			end
			table.insert(list, part)
		end
		part.Parent = ensureModel()
		result.parts += 1
		if pacer then
			pacer.left -= 1
			if pacer.left <= 0 then
				pacer.left = pacer.every
				task.wait()
			end
		end
	end
	-- W02: the kit models of the slots built on this level
	for i, placement in placed do
		Steps.pause()
		if (lods :: any)[(slots :: any)[i].lod] then
			local placedModel = KitAssets.place(placement, ensureModel())
			result.parts += #placedModel:GetChildren()
			BlueprintBuild.fitCollision(placedModel, solidModel[i] == true, hiddenSolid[i])
			-- miasto R22: the turning meshes of a wheel's model (Data/Kit.SPIN), like the generator's "wheel" pieces
			local spin = Kit.SPIN[(slots :: any)[i].key]
			if spin then
				local list: { BasePart } = result.tagged.wheel or {}
				result.tagged.wheel = list
				for _, d in placedModel:GetDescendants() do
					if d:IsA("BasePart") and string.sub(KitAssets.meshName(d), 1, #spin) == spin then
						d:SetAttribute("Fx", "wheel")
						d:SetAttribute("Build", build.name)
						CollectionService:AddTag(d, BlueprintBuild.FX_TAG)
						table.insert(list, d)
					end
				end
			end
			-- 2026-12-08: a prop around a lamp (Blueprint.beginProp over a piece tagged "lamp", the generators'
			-- lanterns): the model's glowing (Neon) parts take the lamp's colour and its tag, so they glow at night and
			-- dim by day like the generator's lamp did (TownFxController); the lamp piece stays the invisible anchor.
			-- Before, the Blender lantern's glass glowed a flat grey day and night, whatever the lamp's colour.
			local lamp: any = nil
			if (slots :: any)[i].fx then
				for _, piece in bp.pieces do
					if piece.k == i and piece.tag == "lamp" then
						lamp = piece
						break
					end
				end
			end
			if lamp then
				for _, d in placedModel:GetDescendants() do
					if d:IsA("BasePart") and d.Material == Enum.Material.Neon then
						d.Color = lit(lamp.c)
						d:SetAttribute("Fx", "lamp")
						d:SetAttribute("Build", build.name)
						if lamp.fxColor then
							d:SetAttribute("FxColor", lit(lamp.fxColor))
						end
						CollectionService:AddTag(d, BlueprintBuild.FX_TAG)
						local list: { BasePart } = result.tagged.lamp or {}
						result.tagged.lamp = list
						table.insert(list, d)
					end
				end
			end
		end
	end
	for _, light in bp.lights do
		local wanted = if light.tag == "portal" then lods.shell else lods.detail
		if not wanted then
			continue
		end
		local holder = Instance.new("Part")
		holder.Name = "Light"
		holder.Size = Vector3.new(0.2, 0.2, 0.2)
		holder.Transparency = 1
		holder.Anchored = true
		holder.CanCollide = false
		holder.CanQuery = false
		holder.CanTouch = false
		holder.CastShadow = false
		holder.Locked = true
		holder.CFrame = base * CFrame.new(light.p[1], light.p[2], light.p[3])
		local point = Instance.new("PointLight")
		point.Color = colorOf(light.color)
		local lamp = light.tag == "lamp"
		point.Range = if lamp then math.max(light.range, Config.LampLight.range) else light.range
		point.Brightness = if lamp then math.max(light.brightness, Config.LampLight.brightness) else light.brightness
		point.Shadows = false
		point.Parent = holder
		-- W29: every light holder is tagged (an untagged light is "light"), so the light budgets
		-- (RegionLightController) see all of them
		-- (2026-12-29: "lampSoft" = a lamp without the least light above: the small lights at the Hall of Fame's statues)
		holder:SetAttribute("Fx", if light.tag == "lampSoft" then "lamp" else light.tag or "light")
		holder:SetAttribute("Build", build.name)
		CollectionService:AddTag(holder, BlueprintBuild.FX_TAG)
		holder.Parent = ensureModel()
	end
	if model then
		(model :: Model).Parent = parent
	end
	result.model = model
	return result
end

return BlueprintBuild

--!strict
-- 3D preview of the world map card (S25): one ViewportFrame shared by every card. NPCs are clones of their
-- model in Workspace.World.Npcs (Persistent since S25, scripts, prompts and plates stripped); monsters, elites
-- and bosses come from MonsterViewController.BuildPreview (S24). A model is built when a card opens and kept
-- in a small cache (the last few, detached) so going back and forth is instant; the cache dies with the
-- window. The build time goes to the Output ("[WorldMap] preview ...", first build and from the cache).
-- powroty/bestiariusz 2026-12-15 (owner 2026-12-09: 3D previews in windows never turn by themselves): the model stands
-- still facing the camera; a drag (mouse or finger) turns it. `silhouette` draws the model dark (the bestiary's creature
-- not slain yet).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Bosses = require(ReplicatedStorage.Shared.Data.Bosses)
local Combat = require(ReplicatedStorage.Shared.Data.Combat)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local MonsterLooks = require(ReplicatedStorage.Shared.Data.MonsterLooks)
local Monsters = require(ReplicatedStorage.Shared.Data.Monsters)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)

type Scope = Fusion.Scope<typeof(Fusion)>

export type Spec = {
	kind: "npc" | "monster" | "boss" | "glyph",
	id: string,
	variant: string?,
	glyph: string?,
	art: string?, -- the picture drawn instead of the glyph (Logic/UiArt key)
	color: Color3?,
	silhouette: boolean?, -- powroty/bestiariusz: the model drawn dark
}

-- MonsterViewController.BuildPreview
export type BuildLook = (lookId: string, look: any, variant: string, scale: number, cframe: CFrame) -> (Model, any)

type Entry = {
	key: string,
	model: Model,
	height: number,
	width: number,
	front: number,
	middle: Vector3?, -- what the camera aims at, off the origin (a portrait's head)
}

local CACHE_SIZE = 5
local FOV = 34
local DRAG_TURN = 0.012 -- radians per pixel of a drag

local Preview = {}

export type Api = {
	frame: ViewportFrame,
	show: (spec: Spec?) -> (),
	destroy: () -> (),
}

local STRIP = { "Script", "LocalScript", "ModuleScript", "ProximityPrompt", "BillboardGui", "Sound", "ClickDetector" }

local function npcModel(id: string): Model?
	local world = Workspace:FindFirstChild("World")
	local folder = world and world:FindFirstChild("Npcs")
	local source = folder and folder:FindFirstChild(id)
	if not source or not source:IsA("Model") then
		return nil
	end
	local wasArchivable = source.Archivable
	source.Archivable = true
	local clone = source:Clone()
	source.Archivable = wasArchivable
	if not clone then
		return nil
	end
	for _, item in clone:GetDescendants() do
		for _, class in STRIP do
			if item:IsA(class) then
				item:Destroy()
				break
			end
		end
	end
	local humanoid = clone:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	end
	for _, part in clone:GetDescendants() do
		if part:IsA("BasePart") then
			part.Anchored = true
			part.LocalTransparencyModifier = 0 -- the figure in the world may be too far to be drawn (NpcController)
		elseif part:IsA("Decal") then
			part.LocalTransparencyModifier = 0
		end
	end
	return clone
end

-- Which way the figure looks, and the part that says it. The clone is frozen in the pose of the moment, and a figure
-- turns by its joints while its pivot stays (NpcAnimController: to its work, to the player): a portrait follows the
-- head, a whole figure the chest. An owner's model ("Asset") turns by its bones, its R15 parts stand hidden: its pivot says it.
local function facing(model: Model, portrait: boolean): (number, BasePart?)
	local part = if model:GetAttribute("NpcAsset")
		then nil
		else model:FindFirstChild(if portrait then "Head" else "UpperTorso")
	local body = if part and part:IsA("BasePart") then part else nil
	local look = (if body then body.CFrame else model:GetPivot()).LookVector
	return math.atan2(look.X, look.Z), body
end

-- Moves the model so its bounding box stands on y = 0 around the origin; returns height and width.
local function standOnOrigin(model: Model): (number, number)
	local box, size = model:GetBoundingBox()
	local shift = Vector3.new(-box.Position.X, size.Y / 2 - box.Position.Y, -box.Position.Z)
	model:PivotTo(model:GetPivot() + shift)
	return size.Y, math.max(size.X, size.Z)
end

-- `portrait` (S27, NPC dialogs): head and shoulders from the front, no turning.
function Preview.new(scope: Scope, buildLook: BuildLook?, options: { portrait: boolean? }?): Api
	local portrait = options ~= nil and options.portrait == true
	local viewport = scope:New("ViewportFrame")({
		Name = "Preview",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = Theme.Paper.Sunken,
		BackgroundTransparency = 0,
		Ambient = Color3.fromRGB(150, 145, 140),
		LightColor = Color3.fromRGB(255, 240, 220),
		LightDirection = Vector3.new(-1, -1.2, -0.8),
	}) :: ViewportFrame
	local camera = Instance.new("Camera")
	camera.FieldOfView = FOV
	camera.Parent = viewport
	viewport.CurrentCamera = camera
	local glyph = Instance.new("TextLabel")
	glyph.Name = "Glyph"
	glyph.Size = UDim2.fromScale(1, 1)
	glyph.BackgroundTransparency = 1
	glyph.FontFace = Theme.Fonts.BodyBold
	glyph.TextScaled = true
	glyph.TextStrokeTransparency = 0.3
	glyph.Visible = false
	glyph.ZIndex = viewport.ZIndex + 1
	local glyphSize = Instance.new("UITextSizeConstraint")
	glyphSize.MaxTextSize = Theme.TextSize.Hero
	glyphSize.Parent = glyph
	glyph.Parent = viewport
	local art = UiArtState.decorate(glyph, nil)
	art.Size = UDim2.fromScale(0.6, 0.6)

	local entries: { Entry } = {}
	local current: Entry? = nil
	local angle = 0

	local function place()
		local entry = current
		if not entry then
			return
		end
		local focus = Vector3.new(0, entry.height * (if portrait then 0.8 else 0.5), 0) + (entry.middle or Vector3.zero)
		local extent = if portrait then entry.height * 0.42 else math.max(entry.height, entry.width * 0.85)
		local distance = (extent * 0.5) / math.tan(math.rad(FOV / 2)) * 1.3 + entry.width * 0.25
		local a = entry.front + angle
		local rise = entry.height * (if portrait then 0.04 else 0.18)
		local eye = focus + Vector3.new(math.sin(a) * distance, rise, math.cos(a) * distance)
		camera.CFrame = CFrame.lookAt(eye, focus)
	end

	local function build(spec: Spec): Entry?
		if spec.kind == "npc" then
			local model = npcModel(spec.id)
			if not model then
				return nil
			end
			local height, width = standOnOrigin(model)
			local front, part = facing(model, portrait)
			-- a portrait stands on the head: a leaning or turned figure has it off the middle
			local middle = if portrait and part then Vector3.new(part.Position.X, 0, part.Position.Z) else nil
			return { key = "", model = model, height = height, width = width, front = front, middle = middle }
		end
		if not buildLook then
			return nil
		end
		local look, scale, variant = nil, 1, spec.variant or "normal"
		if spec.kind == "boss" then
			local boss = Bosses.get(spec.id)
			look = boss and MonsterLooks.get(boss.id)
			scale = if boss then boss.look.size else 1
			variant = "boss"
		else
			local def = Monsters.get(spec.id)
			look = def and MonsterLooks.get(def.id, def.region)
			local mods = (Combat.variants :: any)[variant] or Combat.variants.normal
			scale = (if def then Monsters.sizeOf(def, variant) else 1) * mods.scale
		end
		if not look then
			return nil
		end
		local ok, model, info = pcall(buildLook, spec.id, look, variant, scale, CFrame.new())
		if not ok or not model then
			warn(`[WorldMap] preview {spec.id} failed: {model}`)
			return nil
		end
		model:PivotTo(model:GetPivot() + Vector3.new(0, info.rootHalf + info.hipHeight, 0))
		-- Looks face -Z: the camera starts in front of them.
		return { key = "", model = model, height = info.height, width = info.width, front = math.pi }
	end

	local function show(spec: Spec?)
		local wanted = if spec and spec.kind ~= "glyph" then `{spec.kind}:{spec.id}:{spec.variant or ""}` else nil
		viewport.ImageColor3 = if spec and spec.silhouette then Theme.Shade else Theme.Plain
		if wanted and current and current.key == wanted then
			return -- the same model is already shown (a card refresh)
		end
		if current then
			current.model.Parent = nil
			current = nil
		end
		glyph.Visible = false
		if not spec then
			return
		end
		if spec.kind == "glyph" then
			glyph.Text = spec.glyph or "?"
			glyph.TextColor3 = spec.color or Theme.Paper.Text
			UiArtState.retarget(glyph, spec.art, glyph.TextColor3)
			glyph.Visible = true
			return
		end
		local key = `{spec.kind}:{spec.id}:{spec.variant or ""}`
		local started = os.clock()
		local found: Entry? = nil
		for i, entry in entries do
			if entry.key == key then
				found = entry
				table.remove(entries, i)
				break
			end
		end
		local source = "cache"
		if not found then
			found = build(spec)
			source = "first"
			if found then
				found.key = key
			end
		end
		if not found then
			glyph.Text = spec.glyph or "?"
			glyph.TextColor3 = spec.color or Theme.Paper.Text
			UiArtState.retarget(glyph, spec.art, glyph.TextColor3)
			glyph.Visible = true
			return
		end
		table.insert(entries, 1, found)
		while #entries > CACHE_SIZE do
			local old = table.remove(entries) :: Entry
			old.model:Destroy()
		end
		found.model.Parent = viewport
		current = found
		angle = 0
		place()
		print(`[WorldMap] preview {key}: {string.format("%.1f", (os.clock() - started) * 1000)} ms ({source})`)
	end

	-- a drag turns the model (never a turn by itself)
	if not portrait then
		local dragging: InputObject? = nil
		local lastX = 0
		table.insert(
			scope,
			viewport.InputBegan:Connect(function(input: InputObject)
				local kind = input.UserInputType
				if kind == Enum.UserInputType.MouseButton1 or kind == Enum.UserInputType.Touch then
					dragging = input
					lastX = input.Position.X
				end
			end)
		)
		table.insert(
			scope,
			UserInputService.InputChanged:Connect(function(input: InputObject)
				local drag = dragging
				if not drag or not current then
					return
				end
				local mouse = drag.UserInputType == Enum.UserInputType.MouseButton1
					and input.UserInputType == Enum.UserInputType.MouseMovement
				if mouse or input == drag then
					local x = input.Position.X
					angle -= (x - lastX) * DRAG_TURN
					lastX = x
					place()
				end
			end)
		)
		table.insert(
			scope,
			UserInputService.InputEnded:Connect(function(input: InputObject)
				local drag = dragging
				if drag and (input == drag or input.UserInputType == drag.UserInputType) then
					dragging = nil
				end
			end)
		)
	end

	local function destroy()
		for _, entry in entries do
			entry.model:Destroy()
		end
		table.clear(entries)
		current = nil
	end
	table.insert(scope, destroy)

	return { frame = viewport, show = show, destroy = destroy }
end

return Preview

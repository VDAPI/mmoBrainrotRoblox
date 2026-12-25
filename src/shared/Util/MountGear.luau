--!strict
-- Owner 2026-12-13 ("mount skins only change the colour, only the horse has any"): the gear of a mount look (Data/Cosmetics
-- kind "mountskin" with `mount`). Each look is one skinned model made in Blender (tools/mountgear, art/mounts/gear) and
-- imported into ReplicatedStorage.Assets.MountGear under Cosmetics.gearOf(def): caparisons, armour, banners and
-- ornaments skinned to their own copy of the mount's skeleton (same bone names and rest frames as Assets.Mounts.<mount>).
-- A skinned MeshPart only follows bones of its own model part, so the gear keeps its bones and client/Anim/QuadRig copies
-- every body bone's Transform onto the gear bone of the same name each frame (gear bones sit under a model with the
-- attribute VaelthornGear and are never driven on their own).
-- attach() clones the gear into a built mount model: scaled to the mount by the distance of two shared bones, moved so
-- its top bone lies on the body's, welded to the mount's primary part, quiet like the mount (no mass, collision, touch,
-- rays), helper boxes of the importer hidden, and the look's `fx` (particles / lights) put on its bones.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Cosmetics = require("../Data/Cosmetics")
local LookBuild = require("./LookBuild")
local WornLight = require("./WornLight")

local MountGear = {}

MountGear.NAME = "VaelthornGear"
MountGear.ATTR = "VaelthornGear"

local warned: { [string]: boolean } = {}

-- Whether `item` lies inside a gear model (under `top`, the mount model).
function MountGear.isGear(item: Instance, top: Instance?): boolean
	local node = item.Parent
	while node and node ~= top do
		if node:GetAttribute(MountGear.ATTR) == true then
			return true
		end
		node = node.Parent
	end
	return false
end

-- Bones of `model` by name (first found), the gear's own when `gear`, otherwise the body's (gear skipped).
local function bones(model: Instance, gear: boolean): { [string]: Bone }
	local out: { [string]: Bone } = {}
	for _, item in model:GetDescendants() do
		if item:IsA("Bone") and not out[item.Name] and MountGear.isGear(item, model) == gear then
			out[item.Name] = item
		end
	end
	return out
end

-- The top bone of a skeleton (no Bone parent); the lowest name wins so the pick never depends on child order.
local function topBone(list: { [string]: Bone }): Bone?
	local best: Bone? = nil
	for name, bone in list do
		local parent = bone.Parent
		if not (parent and parent:IsA("Bone")) and (best == nil or name < (best :: Bone).Name) then
			best = bone
		end
	end
	return best
end

local function template(name: string): Model?
	local folder = ReplicatedStorage:FindFirstChild("Assets")
	local gear = folder and folder:FindFirstChild("MountGear")
	local found = gear and gear:FindFirstChild(name)
	return if found and found:IsA("Model") then found else nil
end

-- Whether the gear of `def` is in the place (Assets.MountGear).
function MountGear.has(def: Cosmetics.Def): boolean
	return template(Cosmetics.gearOf(def)) ~= nil
end

local FX_SETTINGS: { [string]: { rate: number, life: number, size: number, speed: number, light: number } } = {
	embers = { rate = 14, life = 1.4, size = 0.18, speed = 2.2, light = 0.6 },
	sparkle = { rate = 10, life = 0.9, size = 0.16, speed = 1.2, light = 0.4 },
	frost = { rate = 10, life = 1.6, size = 0.22, speed = 0.8, light = 0.2 },
	wisp = { rate = 6, life = 2.2, size = 0.5, speed = 0.6, light = 0.5 },
	petals = { rate = 5, life = 2.5, size = 0.2, speed = 0.7, light = 0 },
}

local function addFx(bone: Bone, fx: Cosmetics.MountFx)
	local color = Color3.fromHex(fx.color)
	if fx.kind == "light" then
		local light = Instance.new("PointLight")
		light.Color = color
		light.Brightness = 1.6
		light.Range = 9
		light.Shadows = false
		WornLight.mark(light, "mount")
		light.Parent = bone
		return
	end
	local s = FX_SETTINGS[fx.kind]
	if not s then
		return
	end
	local emitter = Instance.new("ParticleEmitter")
	emitter.Name = `GearFx_{fx.kind}`
	emitter.Color = ColorSequence.new(color, color:Lerp(Color3.new(1, 1, 1), 0.5))
	emitter.LightEmission = s.light
	emitter.Rate = s.rate
	emitter.Lifetime = NumberRange.new(s.life * 0.7, s.life)
	emitter.Speed = NumberRange.new(s.speed * 0.5, s.speed)
	emitter.SpreadAngle = Vector2.new(180, 180)
	emitter.Acceleration = if fx.kind == "embers" or fx.kind == "wisp"
		then Vector3.new(0, 1.2, 0)
		elseif fx.kind == "petals" or fx.kind == "frost" then Vector3.new(0, -0.8, 0)
		else Vector3.zero
	emitter.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, s.size),
		NumberSequenceKeypoint.new(1, if fx.kind == "wisp" then s.size * 1.6 else 0),
	})
	emitter.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.2),
		NumberSequenceKeypoint.new(1, 1),
	})
	emitter.Rotation = NumberRange.new(0, 360)
	emitter.RotSpeed = NumberRange.new(-60, 60)
	emitter.LockedToPart = false
	emitter.Parent = bone
end

-- Puts the gear of look `def` on the built mount `mount` (a real model). Returns the gear model, nil when the look has
-- no gear in the place (warned once per model) or the skeletons share no top bone.
function MountGear.attach(mount: Model, def: Cosmetics.Def): Model?
	local name = Cosmetics.gearOf(def)
	local source = template(name)
	if not source then
		if not warned[name] then
			warned[name] = true
			warn(`[MountGear] Assets.MountGear.{name} not found; {def.id} shows the bare mount`)
		end
		return nil
	end
	local primary = mount.PrimaryPart
	if not primary then
		return nil
	end
	local gear = source:Clone()
	LookBuild.stripScripts(gear)
	gear.Name = MountGear.NAME
	gear:SetAttribute(MountGear.ATTR, true)
	local own = bones(gear, false) -- not parented yet: every bone of the clone is its own
	local body = bones(mount, false)
	local top = topBone(own)
	local bodyTop = top and body[top.Name]
	if not top or not bodyTop then
		gear:Destroy()
		return nil
	end
	-- scale: the farthest shared bone from the top measures both skeletons
	local far, farDist = nil :: string?, 0
	for boneName, bone in own do
		local other = body[boneName]
		if other and bone ~= top then
			local d = (bodyTop.WorldPosition - other.WorldPosition).Magnitude
			if d > farDist then
				far, farDist = boneName, d
			end
		end
	end
	if far and farDist > 0.1 then
		local mine = (top.WorldPosition - own[far].WorldPosition).Magnitude
		local ratio = if mine > 1e-3 then farDist / mine else 1
		if math.abs(ratio - 1) > 0.02 and ratio > 0.05 and ratio < 20 then
			gear:ScaleTo(gear:GetScale() * ratio)
		end
	end
	gear:PivotTo(bodyTop.WorldCFrame * top.WorldCFrame:Inverse() * gear:GetPivot())
	for _, item in gear:GetDescendants() do
		if item:IsA("BasePart") then
			item.Anchored = false
			item.CanCollide = false
			item.CanTouch = false
			item.CanQuery = false
			item.Massless = true
			item.CastShadow = false
			local helper = item.ClassName ~= "MeshPart" or item.Name == "HumanoidRootPart" or item.Name == "RootPart"
			if helper then
				item.Transparency = 1
			end
			local hold = Instance.new("WeldConstraint")
			hold.Part0 = primary
			hold.Part1 = item
			hold.Parent = item
		end
	end
	local skin = def.skin
	for _, fx in (skin and skin.fx or {}) :: { Cosmetics.MountFx } do
		local bone = own[fx.bone]
		if bone then
			addFx(bone, fx)
		end
	end
	gear.Parent = mount
	return gear
end

return MountGear

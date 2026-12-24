--!strict
-- postac.pet_smok v2 (2026-12-24): a pet's puff of breath (Data/PetRigs `breath`: the dragon's nostrils smoke every six
-- seconds). In the world its one emitter (Util/CosmeticLook, "PetBreath" on the pet's root) is put at the posed bone at
-- the moment of the puff and bursts; nothing runs between puffs. A viewport draws no particles, so a preview (`stage`)
-- draws the puff as a few small squares turned to its camera, as Vfx/PreviewFx does. A phone and low quality get the
-- smaller puff, a pet farther from the camera than `far` none.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local CosmeticStyles = require(ReplicatedStorage.Shared.Data.CosmeticStyles)
local PetRig = require(script.Parent.Parent.Anim.PetRig)
local PetRigs = require(ReplicatedStorage.Shared.Data.PetRigs)
local Pool = require(script.Parent.Pool)
local State = require(script.Parent.Parent.UI.State)
local TextureLoad = require(script.Parent.TextureLoad)
local VfxTextures = require(ReplicatedStorage.Shared.Data.VfxTextures)

local PetBreath = {}

type Mote = { part: Part, decal: Decal, at: Vector3, vel: Vector3, born: number, life: number, roll: number }

export type Breath = {
	look: PetRigs.Breath,
	bone: Bone,
	nozzle: CFrame, -- in the bone's own space, front the way it blows
	attachment: Attachment,
	emitter: ParticleEmitter,
	next: number?, -- the clock of the next puff
	stage: Instance?, -- a preview's: squares instead of the emitter
	motes: { Mote },
}

local FIRST = 1.5 -- seconds a preview waits for its first puff
local THIN = 0.05

local rng = Random.new()

-- The breath of a pet whose bones are `rig`, nil when it has none.
function PetBreath.new(pet: Model, rig: PetRig.Rig, stage: Instance?): Breath?
	local name = pet:GetAttribute("PetModel")
	local def = if type(name) == "string" then PetRigs.get(name) else nil
	local look = def and def.breath
	local root = pet.PrimaryPart
	local attachment = root and root:FindFirstChild("PetBreath")
	local emitter = attachment and attachment:FindFirstChildOfClass("ParticleEmitter")
	if not look or not attachment or not attachment:IsA("Attachment") or not emitter then
		return nil
	end
	local bone, rest = rig.bones[look.bone], rig.rest[look.bone]
	if not bone or not rest then
		return nil
	end
	local scale = pet:GetAttribute("PetScale")
	local at = rest.Position
		+ Vector3.new(look.at[1], look.at[2], look.at[3]) * (if type(scale) == "number" then scale else 1)
	local toward = Vector3.new(look.toward[1], look.toward[2], look.toward[3])
	return {
		look = look,
		bone = bone,
		nozzle = rest:ToObjectSpace(CFrame.lookAt(at, at + toward)),
		attachment = attachment,
		emitter = emitter,
		next = nil,
		stage = stage,
		motes = {},
	}
end

local function isLow(): boolean
	return Pool.isTouch() or State.Get({ "account", "settings", "quality" }) == "low"
end

-- A preview's puff: its squares are made once and used again.
local function drawPuff(b: Breath, stage: Instance, from: CFrame, clock: number)
	local look = b.look
	local image = VfxTextures.idOf(CosmeticStyles.STILL[look.texture] or look.texture)
	if not image then
		return
	end
	for i = 1, look.low do
		local m = b.motes[i]
		if not m then
			local part = Instance.new("Part")
			part.Anchored = true
			part.CanCollide = false
			part.CanQuery = false
			part.CanTouch = false
			part.CastShadow = false
			part.Transparency = 1
			local decal = Instance.new("Decal")
			decal.Face = Enum.NormalId.Front
			decal.Texture = image
			TextureLoad.hold(decal, image)
			decal.Color3 = Color3.fromHex(look.color)
			decal.Transparency = 1
			decal.Parent = part
			part.Parent = stage
			m = { part = part, decal = decal, at = Vector3.zero, vel = Vector3.zero, born = 0, life = 1, roll = 0 }
			b.motes[i] = m
		end
		local aside = CFrame.Angles(rng:NextNumber(-0.25, 0.25), rng:NextNumber(-0.25, 0.25), 0)
		m.at = from.Position
		m.vel = (from * aside).LookVector * rng:NextNumber(look.speed[1], look.speed[2])
		m.born = clock + (i - 1) * 0.12
		m.life = rng:NextNumber(look.life[1], look.life[2])
		m.roll = rng:NextNumber(0, math.pi * 2)
	end
end

local function moveMotes(b: Breath, clock: number, eye: Vector3)
	local look = b.look
	for _, m in b.motes do
		local age = clock - m.born
		local t = age / m.life
		if t <= 0 or t >= 1 then
			m.decal.Transparency = 1
			continue
		end
		local at = m.at + m.vel * age * (1 - 0.35 * t) + Vector3.new(0, look.rise * age * age / 2, 0)
		local size = look.size[1] + (look.size[2] - look.size[1]) * t
		m.part.Size = Vector3.new(size, size, THIN)
		m.part.CFrame = CFrame.lookAt(at, eye) * CFrame.Angles(0, 0, m.roll)
		local shown = math.min(1, t / 0.12) * math.min(1, (1 - t) / 0.88)
		m.decal.Transparency = 1 - (1 - look.alpha) * shown
	end
end

-- Every frame after the bones moved, `clock` in seconds.
function PetBreath.step(b: Breath, clock: number, camera: Camera?)
	local look = b.look
	local stage = b.stage
	local eye = if camera then camera.CFrame.Position else nil
	if stage and eye then
		moveMotes(b, clock, eye)
	end
	local due = b.next
	if not due then
		-- pets that came together do not puff together
		b.next = clock + (if stage then FIRST else rng:NextNumber(0, look.every))
		return
	end
	if clock < due then
		return
	end
	b.next = clock + look.every
	if not eye or not b.bone.Parent then
		return
	end
	local from = b.bone.TransformedWorldCFrame * b.nozzle
	if stage then
		drawPuff(b, stage, from, clock)
	elseif (eye - from.Position).Magnitude <= look.far then
		b.attachment.WorldCFrame = from
		b.emitter:Emit(if isLow() then look.low else look.count)
	end
end

return PetBreath

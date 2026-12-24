--!strict
-- Owner 2026-12-11 (pets remade in Blender, tools/pets): the bones of a skinned pet (Util/CosmeticLook, attribute
-- PetModel) driven by Logic/PetMotion. The rest frames are read once, every Transform at identity, in the space of the
-- pet's PetRoot part (its PrimaryPart: front -Z, the feet at its origin), as client/Anim/QuadRig reads a monster's.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local PetMotion = require(ReplicatedStorage.Shared.Logic.PetMotion)
local QuadPose = require(ReplicatedStorage.Shared.Logic.QuadPose)

local PetRig = {}

export type Rig = {
	motion: PetMotion.Instance,
	bones: { [string]: Bone },
	posed: QuadPose.Posed, -- the last frame (PetRig.jointAt)
	rest: { [string]: CFrame }, -- every bone at rest in the pet root's space
	flies: boolean, -- the motion leans and bobs a flyer itself
}

local function toMat(cf: CFrame): { number }
	local _, _, _, r00, r01, r02, r10, r11, r12, r20, r21, r22 = cf:GetComponents()
	return { r00, r01, r02, r10, r11, r12, r20, r21, r22 }
end

-- The rig of a pet model, nil for a pet without bones or without a rig in Data/PetRigs (a rigid look).
function PetRig.new(pet: Model, seed: number): Rig?
	local model = pet:GetAttribute("PetModel")
	local root = pet.PrimaryPart
	if type(model) ~= "string" or not root then
		return nil
	end
	local byName: { [string]: Bone } = {}
	for _, item in pet:GetDescendants() do
		if item:IsA("Bone") and not byName[item.Name] then
			byName[item.Name] = item
		end
	end
	for _, bone in byName do
		bone.Transform = CFrame.identity
	end
	local space = root.CFrame
	local data: { [string]: QuadPose.Bone } = {}
	local rest: { [string]: CFrame } = {}
	for name, bone in byName do
		local rel = space:ToObjectSpace(bone.WorldCFrame)
		local parent = bone.Parent
		rest[name] = rel
		data[name] = {
			rest = toMat(rel),
			pos = { rel.X, rel.Y, rel.Z },
			parent = if parent and parent:IsA("Bone") then parent.Name else nil,
		}
	end
	local motion = PetMotion.new(data, model, seed, pet:GetAttribute("PetScale") :: number?)
	if not motion then
		return nil
	end
	return { motion = motion, bones = byName, posed = {}, rest = rest, flies = PetMotion.flies(motion) }
end

-- One frame: the motion's Transforms written to the bones.
function PetRig.step(rig: Rig, input: PetMotion.Input)
	local posed = PetMotion.step(rig.motion, input)
	rig.posed = posed
	for name, entry in posed do
		local bone = rig.bones[name]
		if bone and bone.Parent then
			local r = entry.rot
			local cf = CFrame.new(0, 0, 0, r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9])
			local o = entry.offset
			if o then
				cf = CFrame.new(o[1], o[2], o[3]) * cf
			end
			bone.Transform = cf
		end
	end
end

-- Where a bone's joint is in the last frame, in the pet root's space (nil: no such bone).
function PetRig.jointAt(rig: Rig, name: string): Vector3?
	local at = PetMotion.jointAt(rig.motion, rig.posed, name)
	return if at then Vector3.new(at[1], at[2], at[3]) else nil
end

return PetRig

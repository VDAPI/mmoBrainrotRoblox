--!strict
-- The ribbons of an aura (Data/CosmeticStyles `ribbons`) in the wardrobe: a viewport draws no beams, so every ribbon is
-- painted with soft strokes (Logic/RibbonMotion.strokes): the round glow as a decal on a thin clear part, drawn out along
-- the curve the beams of the world take (Util/RibbonLook). No hard edge, the same colours and beat; the smoke is a little
-- more violet than in the world, a window is as dark as the smoke itself.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local CosmeticStyles = require(ReplicatedStorage.Shared.Data.CosmeticStyles)
local RibbonLook = require(ReplicatedStorage.Shared.Util.RibbonLook)
local RibbonMotion = require(ReplicatedStorage.Shared.Logic.RibbonMotion)
local TextureLoad = require(script.Parent.TextureLoad)
local VfxTextures = require(ReplicatedStorage.Shared.Data.VfxTextures)

local PreviewRibbons = {}

local GLOW = "glow" -- round, so it has no wrong way up
local THIN = 0.05
local OVER = 0.06 -- studs the violet strokes are nearer to the camera than the smoke

-- Strokes under `folder` for the ribbons of `style`; returns the function that places them for a frame.
function PreviewRibbons.make(
	folder: Instance,
	style: CosmeticStyles.Style,
	c1: Color3,
	c2: Color3
): ((root: BasePart, humanoid: Humanoid?, clock: number, eye: Vector3) -> ())?
	local spec = style.ribbons
	local image = VfxTextures.idOf(GLOW)
	if not spec or not image then
		return nil
	end
	local dark, violet = if spec.core == 1 then c1 else c2, if spec.edge == 1 then c1 else c2
	local parts: { { part: Part, decal: Decal } } = {}
	local function piece(k: number, tone: number): { part: Part, decal: Decal }
		local old = parts[k]
		if old then
			return old
		end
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
		decal.Color3 = dark:Lerp(violet, tone)
		decal.Parent = part
		part.Parent = folder
		local new = { part = part, decal = decal }
		parts[k] = new
		return new
	end
	return function(root: BasePart, humanoid: Humanoid?, clock: number, eye: Vector3)
		local at = root.CFrame * CFrame.new(0, RibbonLook.ground(root, humanoid), 0)
		local used = 0
		for i in spec.list do
			for _, s in RibbonMotion.strokes(spec, i, clock) do
				used += 1
				local p = piece(used, s.tone)
				local along = at:VectorToWorldSpace(Vector3.new(s.dx, s.dy, s.dz))
				local face = at:VectorToWorldSpace(Vector3.new(s.nx, s.ny, s.nz))
				local pos = at * Vector3.new(s.x, s.y, s.z)
				local toEye = eye - pos
				-- a decal shows on one face: the one towards the camera (the front is -Z)
				local back = if face:Dot(toEye) >= 0 then -face else face
				p.part.Size = Vector3.new(s.long, s.wide, THIN)
				p.part.CFrame = CFrame.fromMatrix(pos + toEye.Unit * OVER * s.tone, along, back:Cross(along), back)
				p.decal.Transparency = 1 - s.seen
			end
		end
	end
end

return PreviewRibbons

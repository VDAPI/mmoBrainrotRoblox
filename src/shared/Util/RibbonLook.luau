--!strict
-- The ribbons of an aura (Data/CosmeticStyles `ribbons`) on a character in the world: flat Beams on an invisible part
-- welded to its root. A ribbon is two halves laid out from its middle, each two beams: the dark smoke (texture
-- shadowBody) and over it the broken violet rim with the paler wisps (shadowRim): 12 beams for three ribbons. While the
-- textures wait for their upload their stand-in, the soft band, draws both: wider, the violet one under the dark. The
-- server builds them lying at rest; Controllers/RibbonController moves their attachments on every client by
-- Logic/RibbonMotion. A viewport draws no beams: Vfx/PreviewRibbons paints strokes along the same curves.

local CollectionService = game:GetService("CollectionService")

local CosmeticStyles = require("../Data/CosmeticStyles")
local RibbonMotion = require("../Logic/RibbonMotion")
local VfxTextures = require("../Data/VfxTextures")

local RibbonLook = {}

RibbonLook.TAG = "VaelthornRibbons" -- the host part, with the attribute OWNER = the cosmetic's id
RibbonLook.OWNER = "RibbonsOf"
local REST = 3 -- a moment of the beat when they are let go
local BODY, RIM = "shadowBody", "shadowRim"
local SEGMENTS, SEGMENTS_LOW = 20, 14
-- A beam's ZOffset brings it nearer to the camera (above 0): the layer that lies over the other.
local OVER, UNDER = 0.04, 0
-- Which edge of a flat beam gets the bottom of its picture (the rim's side): 1 or -1, turn it over if the violet rim
-- ever shows on the side at the legs.
local SIDE = 1
-- The stand-in is a narrow soft band: how much wider the smoke and the violet under it are drawn with it, and how much
-- of that violet is seen.
local STAND_BODY, STAND_RIM, STAND_SEEN = 2, 2, 0.6
local FADE_STEP = 0.02 -- the rim's transparency changes by no less

local function drawn(key: string): boolean
	local entry = VfxTextures.get(key)
	return entry ~= nil and entry.id ~= ""
end

-- How far under the root the ground is (the soles): the root's half and HipHeight, a rider's legs no lower than that.
local HIP = { 1.6, 2.6 }

function RibbonLook.ground(root: BasePart, humanoid: Humanoid?): number
	local hip = if humanoid then math.clamp(humanoid.HipHeight, HIP[1], HIP[2]) else 2
	return -(root.Size.Y / 2 + hip)
end

-- The frame of a node, `ground` = the height of the ground: X along the band, Y out of one of its faces, so that the
-- picture's bottom comes to the outer edge (`side` of RibbonMotion.halves).
function RibbonLook.frame(node: RibbonMotion.Node, ground: number, side: number): CFrame
	local x = Vector3.new(node.dx, node.dy, node.dz).Unit
	local y = Vector3.new(node.nx, node.ny, node.nz) * side * SIDE
	return CFrame.fromMatrix(Vector3.new(node.x, node.y + ground, node.z), x, y, x:Cross(y))
end

local function arm(node: RibbonMotion.Node): number
	return Vector3.new(node.dx, node.dy, node.dz).Magnitude
end

-- The beams of a style with `ribbons` on `root`, every instance named `name`.
function RibbonLook.build(root: BasePart, humanoid: Humanoid?, id: string, c1: Color3, c2: Color3, name: string)
	local style = CosmeticStyles.list[id]
	local spec = style and style.ribbons
	if not spec then
		return
	end
	local host = Instance.new("Part")
	host.Name = name
	host.Size = Vector3.new(0.2, 0.2, 0.2)
	host.Transparency = 1
	host.CanCollide = false
	host.CanQuery = false
	host.CanTouch = false
	host.Massless = true
	host.CastShadow = false
	host.CFrame = root.CFrame
	host:SetAttribute(RibbonLook.OWNER, id)

	local function point(label: string): Attachment
		local a = Instance.new("Attachment")
		a.Name = label
		a.Parent = host
		return a
	end
	local own = drawn(BODY) and drawn(RIM)
	for i in spec.list do
		for h = 1, 2 do
			local from, to = point(`{i}a{h}`), point(`{i}b{h}`)
			for _, key in { BODY, RIM } do
				local rim = key == RIM
				local beam = Instance.new("Beam")
				beam.Name = `{i}{key}{h}`
				beam.Attachment0, beam.Attachment1 = from, to
				beam.FaceCamera = false
				beam.Segments = SEGMENTS
				beam.Texture = VfxTextures.idOf(key) or ""
				CollectionService:AddTag(beam, VfxTextures.TAG)
				beam.TextureMode = Enum.TextureMode.Stretch
				beam.TextureLength = 1
				beam.TextureSpeed = 0
				beam.LightEmission = 0
				beam.LightInfluence = 0 -- its own colours at noon and at night
				beam.Color = ColorSequence.new(if (if rim then spec.edge else spec.core) == 1 then c1 else c2)
				beam.Transparency = NumberSequence.new(0)
				beam.ZOffset = if rim == own then OVER else UNDER
				beam.Parent = host
			end
		end
	end
	local pose = RibbonLook.bind(host)
	if pose then
		pose(REST, 0, 0, RibbonLook.ground(root, humanoid))
	end
	local weld = Instance.new("WeldConstraint")
	weld.Part0 = root
	weld.Part1 = host
	weld.Parent = host
	CollectionService:AddTag(host, RibbonLook.TAG)
	host.Parent = root.Parent
end

export type Pose = (t: number, vx: number, vz: number, ground: number) -> ()

-- A function that puts the ribbons of `host` where they are at `t` on a character running with `vx`, `vz` in its own
-- frame; nil while a piece of them is not here yet.
function RibbonLook.bind(host: BasePart): Pose?
	local id = host:GetAttribute(RibbonLook.OWNER)
	local style = if type(id) == "string" then CosmeticStyles.list[id] else nil
	local spec = style and style.ribbons
	if not spec then
		return nil
	end
	type Half = { from: Attachment, to: Attachment, body: Beam, rim: Beam }
	local halves: { { Half } } = {}
	for i in spec.list do
		halves[i] = {}
		for h = 1, 2 do
			local from, to = host:FindFirstChild(`{i}a{h}`), host:FindFirstChild(`{i}b{h}`)
			local body, rim = host:FindFirstChild(`{i}{BODY}{h}`), host:FindFirstChild(`{i}{RIM}{h}`)
			if not from or not to or not body or not rim then
				return nil
			end
			halves[i][h] = { from = from :: Attachment, to = to :: Attachment, body = body :: Beam, rim = rim :: Beam }
		end
	end
	local own = drawn(BODY) and drawn(RIM)
	local seen = -1
	return function(t: number, vx: number, vz: number, ground: number)
		local rim = RibbonMotion.rim(spec, RibbonMotion.clench(spec, t))
		local fade = if math.abs(rim - seen) >= FADE_STEP
			then NumberSequence.new(1 - (if own then rim else rim * STAND_SEEN))
			else nil
		if fade then
			seen = rim
		end
		for i in spec.list do
			for h, half in RibbonMotion.halves(RibbonMotion.nodes(spec, i, t, vx, vz)) do
				local on = halves[i][h]
				on.from.CFrame = RibbonLook.frame(half.a, ground, half.side)
				on.to.CFrame = RibbonLook.frame(half.b, ground, half.side)
				for _, beam in { on.body, on.rim } do
					local wider = if own then 1 elseif beam == on.rim then STAND_RIM else STAND_BODY
					beam.CurveSize0, beam.CurveSize1 = arm(half.a), arm(half.b)
					beam.Width0, beam.Width1 = half.a.width * wider, half.b.width * wider
				end
				if fade then
					on.rim.Transparency = fade
				end
			end
		end
	end
end

-- Coarser curves at low quality.
function RibbonLook.detail(host: BasePart, low: boolean)
	for _, child in host:GetChildren() do
		if child:IsA("Beam") then
			child.Segments = if low then SEGMENTS_LOW else SEGMENTS
		end
	end
end

return RibbonLook

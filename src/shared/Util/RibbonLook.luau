--!strict
-- The ribbons of an aura (Data/CosmeticStyles `ribbons`) on a character in the world: flat Beams on an invisible part
-- welded to its root, every curve twice (the wider violet one is the rim, the dark one over it the band). The server
-- builds them lying at rest; Controllers/RibbonController moves their attachments on every client by Logic/RibbonMotion.
-- A viewport draws no beams: Vfx/PreviewRibbons lays small parts along the same curves.

local CollectionService = game:GetService("CollectionService")

local CosmeticStyles = require("../Data/CosmeticStyles")
local RibbonMotion = require("../Logic/RibbonMotion")

local RibbonLook = {}

RibbonLook.TAG = "VaelthornRibbons" -- the host part, with the attribute OWNER = the cosmetic's id
RibbonLook.OWNER = "RibbonsOf"
local REST = 3 -- a moment of the beat when they are let go
local SEGMENTS = 12
-- A beam's ZOffset brings it nearer to the camera (above 0), so the band always lies over its own rim. Turn the signs
-- over if the ribbons ever show violet whole.
local OVER, UNDER = 0.06, -0.02
-- How far under the root the ground is (the soles): the root's half and HipHeight, a rider's legs no lower than that.
local HIP = { 1.6, 2.6 }

function RibbonLook.ground(root: BasePart, humanoid: Humanoid?): number
	local hip = if humanoid then math.clamp(humanoid.HipHeight, HIP[1], HIP[2]) else 2
	return -(root.Size.Y / 2 + hip)
end

-- The frame of a node, `ground` = the height of the ground: X along the band, Y out of its face.
function RibbonLook.frame(node: RibbonMotion.Node, ground: number): CFrame
	local x = Vector3.new(node.dx, node.dy, node.dz).Unit
	local y = Vector3.new(node.nx, node.ny, node.nz)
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
	local function band(label: string, from: Attachment, to: Attachment)
		for _, rim in { true, false } do
			local beam = Instance.new("Beam")
			beam.Name = label .. (if rim then "e" else "c")
			beam.Attachment0, beam.Attachment1 = from, to
			beam.FaceCamera = false
			beam.Segments = SEGMENTS
			beam.LightEmission = 0
			beam.LightInfluence = 0 -- its own colours at noon and at night
			beam.Color = ColorSequence.new(if (if rim then spec.edge else spec.core) == 1 then c1 else c2)
			beam.Transparency = NumberSequence.new(0)
			beam.ZOffset = if rim then UNDER else OVER
			beam.Parent = host
		end
	end
	for i in spec.list do
		local points = {}
		for k = 1, RibbonMotion.SPANS + 1 do
			points[k] = point(`{i}n{k}`)
		end
		for k = 1, RibbonMotion.SPANS do
			band(`{i}s{k}`, points[k], points[k + 1])
		end
		-- the torn strands leave the ribbon at its second node and at its last but one
		band(`{i}f1`, point(`{i}t1`), points[2])
		band(`{i}f2`, points[RibbonMotion.SPANS], point(`{i}t2`))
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
	-- every curve of a ribbon: its two beams (rim, band)
	local curves: { { { Beam } } } = {}
	local points: { { Attachment } } = {}
	for i in spec.list do
		curves[i], points[i] = {}, {}
		for _, label in { "s1", "s2", "s3", "f1", "f2" } do
			local rim, core = host:FindFirstChild(`{i}{label}e`), host:FindFirstChild(`{i}{label}c`)
			if not rim or not core then
				return nil
			end
			table.insert(curves[i], { rim :: Beam, core :: Beam })
		end
		for _, label in { "n1", "n2", "n3", "n4", "t1", "t2" } do
			local at = host:FindFirstChild(`{i}{label}`)
			if not at then
				return nil
			end
			table.insert(points[i], at :: Attachment)
		end
	end
	local function lay(pair: { Beam }, a: RibbonMotion.Node, b: RibbonMotion.Node, rim: number)
		for k, beam in pair do
			local more = if k == 1 then rim * 2 else 0
			beam.CurveSize0, beam.CurveSize1 = arm(a), arm(b)
			beam.Width0 = if a.width > 0 then a.width + more else 0
			beam.Width1 = if b.width > 0 then b.width + more else 0
		end
	end
	return function(t: number, vx: number, vz: number, ground: number)
		local rim = RibbonMotion.rim(spec, RibbonMotion.clench(spec, t))
		for i in spec.list do
			local nodes = RibbonMotion.nodes(spec, i, t, vx, vz)
			local forks = RibbonMotion.forks(spec, i, t, vx, vz)
			for k, node in nodes do
				points[i][k].CFrame = RibbonLook.frame(node, ground)
			end
			points[i][5].CFrame = RibbonLook.frame(forks[1][1], ground)
			points[i][6].CFrame = RibbonLook.frame(forks[2][2], ground)
			for k = 1, RibbonMotion.SPANS do
				lay(curves[i][k], nodes[k], nodes[k + 1], rim)
			end
			lay(curves[i][4], forks[1][1], forks[1][2], rim)
			lay(curves[i][5], forks[2][1], forks[2][2], rim)
		end
	end
end

return RibbonLook

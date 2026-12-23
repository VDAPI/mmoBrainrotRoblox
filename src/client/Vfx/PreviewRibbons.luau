--!strict
-- The ribbons of an aura (Data/CosmeticStyles `ribbons`) in the wardrobe: a viewport draws no beams, so each curve of
-- Logic/RibbonMotion is laid with small thin parts, the rim wider under the dark band, turned as the beams of the world
-- (Util/RibbonLook) and moved by the same function: the same shape, colours and beat.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local CosmeticStyles = require(ReplicatedStorage.Shared.Data.CosmeticStyles)
local RibbonLook = require(ReplicatedStorage.Shared.Util.RibbonLook)
local RibbonMotion = require(ReplicatedStorage.Shared.Logic.RibbonMotion)

local PreviewRibbons = {}

-- Parts along a curve of the ribbon and of a torn strand: more where it narrows, or its edge goes in steps.
local PIECES, FORK_PIECES = { 18, 10, 18 }, 9
local LAP = 0.1 -- they overlap by this share of their width, so a bend shows no gaps
local THIN = 0.015
local OVER = 0.05 -- studs the band is nearer to the camera than its rim

-- Parts under `folder` for the ribbons of `style`; returns the function that places them for a frame.
function PreviewRibbons.make(
	folder: Instance,
	style: CosmeticStyles.Style,
	c1: Color3,
	c2: Color3
): ((root: BasePart, humanoid: Humanoid?, clock: number, eye: Vector3) -> ())?
	local spec = style.ribbons
	if not spec then
		return nil
	end
	local parts: { Part } = {}
	local used = 0
	local function piece(rim: boolean): Part
		used += 1
		local old = parts[used]
		if old then
			return old
		end
		local part = Instance.new("Part")
		part.Anchored = true
		part.CanCollide = false
		part.CanQuery = false
		part.CanTouch = false
		part.CastShadow = false
		part.Material = Enum.Material.Neon -- its own colour in any light, as the beams
		part.Color = if (if rim then spec.edge else spec.core) == 1 then c1 else c2
		part.Parent = folder
		parts[used] = part
		return part
	end
	local function curve(
		a: RibbonMotion.Node,
		b: RibbonMotion.Node,
		rim: number,
		at: CFrame,
		eye: Vector3,
		pieces: number
	)
		local x, y, z, w = RibbonMotion.between(a, b, 0)
		for k = 1, pieces do
			local s = k / pieces
			local x2, y2, z2, w2 = RibbonMotion.between(a, b, s)
			local from, to = Vector3.new(x, y, z), Vector3.new(x2, y2, z2)
			local u = s - 0.5 / pieces
			local face = Vector3.new(a.nx, a.ny, a.nz):Lerp(Vector3.new(b.nx, b.ny, b.nz), u)
			local along = to - from
			local cf = at * CFrame.fromMatrix((from + to) / 2, along.Unit, face.Unit, along.Unit:Cross(face.Unit))
			local width = (w + w2) / 2
			local near = (eye - cf.Position).Unit * OVER
			-- the rim, no wider at a pointed end than the band can carry
			local under = piece(true)
			under.Size =
				Vector3.new(along.Magnitude + width * LAP, THIN, width + 2 * rim * math.min(1, width / (4 * rim)))
			under.CFrame = cf
			local over = piece(false)
			over.Size = Vector3.new(along.Magnitude + width * LAP, THIN, width)
			over.CFrame = cf + near
			x, y, z, w = x2, y2, z2, w2
		end
	end
	return function(root: BasePart, humanoid: Humanoid?, clock: number, eye: Vector3)
		used = 0
		local at = root.CFrame * CFrame.new(0, RibbonLook.ground(root, humanoid), 0)
		local rim = RibbonMotion.rim(spec, RibbonMotion.clench(spec, clock))
		for i in spec.list do
			local nodes = RibbonMotion.nodes(spec, i, clock)
			for k = 1, RibbonMotion.SPANS do
				curve(nodes[k], nodes[k + 1], rim, at, eye, PIECES[k])
			end
			for _, strand in RibbonMotion.forks(spec, i, clock) do
				curve(strand[1], strand[2], rim, at, eye, FORK_PIECES)
			end
		end
	end
end

return PreviewRibbons

--!strict
-- A trail with a shape of its own (Data/CosmeticStyles `walk`) in the wardrobe: the figure stands still, so it is drawn as
-- if it ran on in a wide bend and the ground went by under it. The steps and all they leave are Logic/TrailWalk's, the
-- same as in the world (Vfx/TrailFx); a viewport draws no beams, trails or particles, so every piece of Logic/TrailPieces
-- is a thin clear part with its picture: lying on the ground, standing upright (a curtain is a row of them, each with its
-- own stretch of the picture) or turned to the camera.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local RibbonLook = require(ReplicatedStorage.Shared.Util.RibbonLook)
local TrailPieces = require(ReplicatedStorage.Shared.Logic.TrailPieces)
local TrailWalk = require(ReplicatedStorage.Shared.Logic.TrailWalk)
local VfxTextures = require(ReplicatedStorage.Shared.Data.VfxTextures)

local PreviewTrail = {}

export type Move = (root: BasePart, humanoid: Humanoid?, dt: number, eye: Vector3) -> ()

local SPEED = 7 -- studs per second: slower than in the world, so that the trail stays in the window
local BEND = -1.1 -- radians per second, to the figure's right: the trail comes out beside it, not hidden behind
local THIN = 0.05
local MOST = 160 -- pieces at once
local CUT = 8 -- parts of a strip that is not evenly seen along its length
PreviewTrail.LENGTH = 5 -- studs behind the figure along which its plain particles are born

type Shown = { part: Part, face: Decal? }

-- The place `s` studs behind the figure on that bend, in its root's frame (x right, z back).
function PreviewTrail.behind(s: number): (number, number)
	local round = SPEED / BEND
	return -round * (1 - math.cos(s / round)), round * math.sin(s / round)
end

-- Pieces under `folder` for `walk`; returns the function that places them for a frame.
function PreviewTrail.make(folder: Instance, walk: TrailWalk.Walk): Move
	local state = TrailWalk.new(walk, 5)
	local paths: { TrailPieces.Path } = {}
	local spare: { [string]: { Shown } } = {}
	local shown: { { key: string, piece: Shown } } = {}
	local x, z, yaw = 0, 0, 0

	local function take(key: string, texture: string?, tiled: boolean): Shown
		local list = spare[key]
		local old = list and table.remove(list)
		if old then
			return old
		end
		local part = Instance.new("Part")
		part.Anchored = true
		part.CanCollide = false
		part.CanQuery = false
		part.CanTouch = false
		part.CastShadow = false
		part.Material = Enum.Material.Neon
		local face: Decal? = nil
		if texture then
			part.Transparency = 1
			local made: Decal = if tiled then Instance.new("Texture") else Instance.new("Decal")
			made.Face = Enum.NormalId.Front
			made.Texture = VfxTextures.idOf(texture) or ""
			made.Parent = part
			face = made
		else
			local round = Instance.new("SpecialMesh") -- a splinter (Vfx/TrailFx); a thread between two stars looks the same
			round.MeshType = Enum.MeshType.Sphere
			round.Parent = part
		end
		part.Parent = folder
		return { part = part, face = face }
	end

	-- A part whose front shows its picture to `eye`: the picture's right along `right`, its bottom along `down`.
	local function lay(part: Part, at: Vector3, right: Vector3, down: Vector3, eye: Vector3)
		local wide, high = right.Magnitude, down.Magnitude
		if wide < 0.01 or high < 0.01 then
			part.Size = Vector3.new(0.05, 0.05, THIN)
			return
		end
		-- seen from its front (-Z) a part's own right is on the left; the side away from the camera shows nothing, so a
		-- picture seen from behind is turned over
		local x_, y_ = -right / wide, -down / high
		local back = x_:Cross(y_)
		if back:Dot(eye - at) > 0 then
			x_, back = -x_, -back
		end
		part.Size = Vector3.new(wide, high, THIN)
		part.CFrame = CFrame.fromMatrix(at, x_, y_, back)
	end

	return function(root: BasePart, humanoid: Humanoid?, dt: number, eye: Vector3)
		local step = math.min(dt, 0.1)
		yaw += BEND * step
		local dx, dz = -math.sin(yaw), -math.cos(yaw)
		x += dx * SPEED * step
		z += dz * SPEED * step
		TrailWalk.advance(state, step, x, z, dx * SPEED, dz * SPEED, function()
			return 0, 0, 1, 0
		end)
		TrailPieces.track(state, paths, x, 0, z, dx, dz)

		-- the run's own ground -> the ground under the figure
		local base = root.CFrame
			* CFrame.new(0, RibbonLook.ground(root, humanoid), 0)
			* CFrame.lookAlong(Vector3.new(x, 0, z), Vector3.new(dx, 0, dz)):Inverse()
		local function at(p: { x: number, y: number, z: number }): Vector3
			return base * Vector3.new(p.x, p.y, p.z)
		end
		local function way(p: { x: number, y: number, z: number }): Vector3
			return base:VectorToWorldSpace(Vector3.new(p.x, p.y, p.z))
		end

		for _, item in shown do
			item.piece.part.Transparency = 1
			if item.piece.face then
				item.piece.face.Transparency = 1
			end
			local list = spare[item.key] or {}
			spare[item.key] = list
			table.insert(list, item.piece)
		end
		table.clear(shown)
		local pieces: { TrailPieces.Piece } = {}
		for _, piece in TrailPieces.list(state, paths) do
			for _, part in TrailPieces.cut(piece, CUT) do
				table.insert(pieces, part)
			end
		end
		for _, piece in pieces do
			if #shown >= MOST then
				break
			elseif piece.seen <= 0.02 then
				continue
			end
			local texture = piece.texture or (if piece.soft then "glow" else nil)
			local tiled = piece.u ~= nil
			local key = if texture then `{texture}{tiled}` else "plain"
			local s = take(key, texture, tiled)
			table.insert(shown, { key = key, piece = s })
			local color = Color3.new(piece.color[1], piece.color[2], piece.color[3])
			local a, b = piece.a, piece.b
			local here = at(piece)
			if piece.kind == "star" then
				local to = CFrame.lookAt(here, eye)
				lay(s.part, here, -to.RightVector * piece.width, -to.UpVector * piece.width, eye)
			elseif piece.swept and a and b then
				local along, down = way(a), way(b) -- it lies its own way and only leans up to the camera
				local foot = here + down / 2
				local up = along:Cross(eye - foot)
				if up.Magnitude > 1e-3 then
					up = up.Unit * down.Magnitude * (if up:Dot(down) > 0 then -1 else 1)
					lay(s.part, foot + up / 2, along, -up, eye)
				end
			elseif piece.kind == "stand" and a and b then
				local right, side = way(a), CFrame.lookAt(here, eye).RightVector
				right = -side.Unit * piece.width * (if side:Dot(right) > 0 then -1 else 1)
				local down, tilt = way(b), piece.tilt or 0
				if tilt ~= 0 and right.Magnitude > 0.01 and down.Magnitude > 0.01 then -- it leans round its foot
					local foot = here + down / 2
					local along, up = right.Unit, -down.Unit
					down = -(up * math.cos(tilt) + along * math.sin(tilt)) * down.Magnitude
					right = (along * math.cos(tilt) - up * math.sin(tilt)) * right.Magnitude
					here = foot - down / 2
				end
				lay(s.part, here, right, down, eye)
			elseif piece.kind == "line" and a and b then
				local from, to = at(a), at(b)
				local along = to - from
				local across = along:Cross(eye - here)
				if across.Magnitude > 1e-4 then
					if piece.shard or piece.drawn then
						along = to - from
					elseif texture then
						-- the round glow drawn out: a little longer, so the pieces run into each other
						along *= 1.8
					end
					lay(s.part, here, along, across.Unit * piece.width, eye)
				end
			elseif a and b then
				lay(s.part, here, way(a), way(b), eye)
			end
			local face = s.face
			if face then
				face.Color3 = color
				local torn = piece.torn -- a picture here is seen evenly: the share of it that is left
				face.Transparency = 1 - piece.seen * (if torn then math.clamp((torn[1] + torn[2]) / 2, 0, 1) else 1)
				local span = piece.u
				if span and a and b and face:IsA("Texture") then
					local tile = way(a).Magnitude / math.max(1e-3, span[2] - span[1])
					face.StudsPerTileU = tile
					face.StudsPerTileV = way(b).Magnitude
					face.OffsetStudsU = -(span[1] % 1) * tile
				end
			else
				s.part.Color = color
				s.part.Transparency = 1 - piece.seen
			end
		end
	end
end

return PreviewTrail

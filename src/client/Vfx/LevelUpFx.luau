--!strict
-- Draws the level-up scenes (Logic/LevelUpScene: actors as functions of the time) with instances, in the world and in
-- the wardrobe's viewport, so both show the same scene (postac.awans_uklady 2026-12-23):
--   solid   parts from Vfx/Pool, or the imported mesh (Data/VfxMeshes); the same in a viewport
--   image   an unlit BillboardGui; in a viewport a square turned to the camera with the picture as a decal
--   flat    a glowing ground image (Pool "surface"); in a viewport a decal on its top
--   band    a chain of beams (Pool "beam"); in a viewport thin plates with the texture, more of them, a pointed end
--           and the pieces of a sharp one as two wedges in two tones
--   burst   one Emit of a pooled emitter; in a viewport the caller's own motes (`particles`)
-- A band past the device's beam limit, or whose texture did not load, is left out: every scene keeps its solids or
-- images (LevelUpScene `extra` never marks what makes it recognisable).
--   play    a level-up in the world: the player's own always; another's reduced, at most SHOWN at once and
--           only within FAR studs; past that a single ring on the ground
--   build   one scene's instances and the function that moves them (Vfx/PreviewFx runs its own clock)

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Clock = require(script.Parent.Clock)
local Config = require(ReplicatedStorage.Shared.Config)
local CosmeticRules = require(ReplicatedStorage.Shared.Logic.CosmeticRules)
local LevelUpScene = require(ReplicatedStorage.Shared.Logic.LevelUpScene)
local Library = require(script.Parent.Library)
local MeshFx = require(script.Parent.MeshFx)
local Pool = require(script.Parent.Pool)
local RibbonLook = require(ReplicatedStorage.Shared.Util.RibbonLook)
local TextureLoad = require(script.Parent.TextureLoad)
local Textures = require(script.Parent.Textures)
local VfxTextures = require(ReplicatedStorage.Shared.Data.VfxTextures)
local WornLight = require(ReplicatedStorage.Shared.Util.WornLight)

local kit = Library.kit

local LevelUpFx = {}

type Actor = LevelUpScene.Actor
export type Show = {
	-- at `t` seconds of the scene: `now` the character's ground frame, `start` where it began, `eye` the camera
	step: (t: number, now: CFrame, start: CFrame, eye: Vector3) -> (),
	destroy: () -> (),
}
export type Options = {
	view: boolean?, -- in a viewport
	reduced: boolean?,
	dark: boolean?, -- no PointLight of its own
	particles: ((burst: LevelUpScene.Burst, count: number, frame: CFrame) -> ())?, -- lets a burst go in a viewport
}

local THIN = 0.05
local SEE = 170 -- studs: pictures past this are not drawn
local GLOW = 1.2 -- Brightness of the pictures and beams: more washes the colours out to white
local SAME = 0.005
-- a `turning` band in a viewport: soft patches turned to the eye, each this much longer than its step, so no joint or cut
-- end shows: a wide blue haze of few patches, the thread of snow over it. Where the loop runs along the view the patches
-- lie one over another, so they are thinner and fainter there by `thin` and `faint`
local PATCHES = table.freeze({
	{ cut = 4, long = 2.8, wide = 1.25, seen = 0.45, thin = 0.45, faint = 0.75, color = "#6F9CC8" },
	{ cut = 7, long = 3.4, wide = 0.3, seen = 0.6, thin = 0.6, faint = 0.5 },
} :: {
	{
		cut: number,
		long: number,
		wide: number,
		seen: number,
		thin: number,
		faint: number,
		color: string?,
	}
})
local HALF_PI = math.pi / 2
-- a part's own axes in the actor's frame: a cylinder lies along X; a wedge's thin edge (-Z) goes to the actor's +Y and
-- its height (+Y) to one side or the other
local ROD = CFrame.Angles(0, 0, HALF_PI)
local WEDGES = {
	CFrame.fromMatrix(Vector3.zero, -Vector3.zAxis, Vector3.xAxis, -Vector3.yAxis),
	CFrame.fromMatrix(Vector3.zero, Vector3.zAxis, -Vector3.xAxis, -Vector3.yAxis),
}

local function bare(shape: string): BasePart
	local part: BasePart = if shape == "Wedge" then Instance.new("WedgePart") else Instance.new("Part")
	if part:IsA("Part") and shape ~= "Block" then
		part.Shape = (Enum.PartType :: any)[shape]
	end
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part.Transparency = 1
	return part
end

local function materialOf(name: string?): Enum.Material
	return (Enum.Material :: any)[name or "Neon"]
end

local function resize(part: BasePart, size: Vector3)
	if (part.Size - size).Magnitude > SAME then
		part.Size = size
	end
end

-- Asks for the images of `scene`, all at once: its bursts come later.
local function fetch(scene: LevelUpScene.Scene)
	for _, a in scene.actors do
		if a.texture then
			TextureLoad.ensure(VfxTextures.idOf(a.texture))
		end
	end
	for _, b in scene.bursts do
		TextureLoad.ensure(VfxTextures.idOf(b.texture))
	end
end

-- The images of the scene `look`, before it is played for the first time.
function LevelUpFx.prepare(look: CosmeticRules.LevelUpLook)
	fetch(LevelUpScene.build(look))
end

type Mover = (t: number, base: CFrame, eye: Vector3) -> ()

-- The instances of `scene` under `parent` (the world's pooled ones stay in the pool's own folder).
function LevelUpFx.build(parent: Instance, scene: LevelUpScene.Scene, options: Options?): Show
	local o: Options = options or {}
	local view, reduced = o.view == true, o.reduced == true
	fetch(scene)
	local movers: { { stay: boolean, move: Mover } } = {}
	local undo: { () -> () } = {}
	local host = bare("Block") -- carries the light and the anchors of the pictures
	host.Name = "LevelUp"
	host.Size = Vector3.one * 0.2
	host.Parent = parent

	local function part(shape: string, a: Actor): BasePart
		local color = Color3.fromHex(a.color)
		if view then
			local p = bare(shape)
			p.Color, p.Material = color, materialOf(a.material)
			p.Parent = host
			return p
		end
		local p = Pool.part(shape, color, Vector3.one * 0.1, materialOf(a.material), 1)
		table.insert(undo, function()
			Pool.release(p)
		end)
		return p
	end

	local function solid(a: Actor): Mover?
		local pose = a.pose
		if not pose then
			return nil
		end
		local shape = a.shape
		if shape == "spike" then
			local mesh = if a.mesh then MeshFx.take(a.mesh, CFrame.identity, 1, Color3.fromHex(a.color)) else nil
			if mesh then
				mesh.Material = materialOf(a.material)
				mesh.Transparency = 1
				if view then
					mesh.Parent = host
				end
				table.insert(undo, function()
					Pool.release(mesh)
				end)
				return function(t, base)
					local x, y, z, pitch, yaw, roll, sx, sy, sz, seen = pose(t)
					mesh.Transparency = 1 - seen
					if seen > 0 then
						resize(mesh, Vector3.new(math.max(sx, THIN), math.max(sy, THIN), math.max(sz, THIN)))
						mesh.CFrame = base * CFrame.new(x, y, z) * CFrame.fromEulerAnglesYXZ(pitch, yaw, roll)
					end
				end
			end
			local halves: { [number]: BasePart } = {}
			for i = 1, 2 do
				if not a.half or a.half == i then
					halves[i] = part("Wedge", a)
				end
			end
			return function(t, base)
				local x, y, z, pitch, yaw, roll, sx, sy, sz, seen = pose(t)
				local cf = base * CFrame.new(x, y, z) * CFrame.fromEulerAnglesYXZ(pitch, yaw, roll)
				for i, half in halves do
					half.Transparency = 1 - seen
					if seen > 0 then
						resize(half, Vector3.new(math.max(sz, THIN), math.max(sx / 2, THIN), math.max(sy, THIN)))
						half.CFrame = cf * CFrame.new((if i == 1 then 1 else -1) * sx / 4, 0, 0) * WEDGES[i]
					end
				end
			end
		end
		local p = part(if shape == "ball" then "Ball" elseif shape == "rod" then "Cylinder" else "Block", a)
		return function(t, base)
			local x, y, z, pitch, yaw, roll, sx, sy, sz, seen = pose(t)
			p.Transparency = 1 - seen
			if seen > 0 then
				local cf = base * CFrame.new(x, y, z) * CFrame.fromEulerAnglesYXZ(pitch, yaw, roll)
				if shape == "rod" then
					resize(p, Vector3.new(math.max(sy, THIN), math.max(sx, THIN), math.max(sx, THIN)))
					cf *= ROD
				else
					resize(p, Vector3.new(math.max(sx, THIN), math.max(sy, THIN), math.max(sz, THIN)))
				end
				p.CFrame = cf
			end
		end
	end

	-- a clear part with the picture as a decal on `faces` (a viewport)
	local function sheet(texture: string, color: Color3, faces: { Enum.NormalId }): (BasePart, { Decal })
		local p = bare("Block")
		p.Parent = host
		local decals: { Decal } = {}
		for _, face in faces do
			local d = Instance.new("Decal")
			d.Face = face
			local id = VfxTextures.idOf(texture)
			d.Texture = id or ""
			TextureLoad.hold(d, id)
			d.Color3 = color
			d.Transparency = 1
			d.Parent = p
			table.insert(decals, d)
		end
		return p, decals
	end

	local function image(a: Actor): Mover?
		local pose, texture = a.pose, a.texture or "glow"
		if not pose then
			return nil
		end
		local color = Color3.fromHex(a.color)
		local top = if a.color2 then Color3.fromHex(a.color2) else nil
		if view then
			local p, decals = sheet(texture, if top then color:Lerp(top, 0.35) else color, { Enum.NormalId.Front })
			return function(t, base, eye)
				local x, y, z, _, _, roll, sx, sy, _, seen = pose(t)
				decals[1].Transparency = 1 - seen
				if seen > 0 then
					p.Size = Vector3.new(math.max(sx, THIN), math.max(sy, THIN), THIN)
					-- seen from its front a part turns the other way round
					p.CFrame = CFrame.lookAt(base * Vector3.new(x, y, z), eye) * CFrame.Angles(0, 0, -roll)
				end
			end
		end
		local id = Textures.id(texture)
		if not id then
			return nil
		end
		local anchor = Instance.new("Attachment")
		anchor.Parent = host
		local gui = Instance.new("BillboardGui")
		gui.Name = texture
		gui.Active = false
		gui.LightInfluence = 0
		gui.Brightness = GLOW
		gui.MaxDistance = SEE
		gui.Enabled = false
		local label = Instance.new("ImageLabel")
		label.AnchorPoint = Vector2.new(0.5, 0.5)
		label.Position = UDim2.fromScale(0.5, 0.5)
		label.BackgroundTransparency = 1
		label.Image = id
		if top then
			-- light at its foot, dark at its top; it turns with the picture
			local gradient = Instance.new("UIGradient")
			gradient.Color = ColorSequence.new(top, color)
			gradient.Rotation = 90
			gradient.Parent = label
		else
			label.ImageColor3 = color
		end
		label.Parent = gui
		gui.Adornee = anchor
		gui.Parent = host
		return function(t, base)
			local x, y, z, _, _, roll, sx, sy, _, seen = pose(t)
			local on = seen > 0.004 and sx > 0.02 and sy > 0.02
			gui.Enabled = on
			if on then
				-- a square with room for the picture in every turn
				local side = math.sqrt(sx * sx + sy * sy)
				anchor.WorldPosition = base * Vector3.new(x, y, z)
				gui.Size = UDim2.fromScale(side, side)
				label.Size = UDim2.fromScale(sx / side, sy / side)
				label.Rotation = -math.deg(roll)
				label.ImageTransparency = 1 - seen
			end
		end
	end

	local function flat(a: Actor): Mover?
		local pose, texture = a.pose, a.texture or "ring"
		if not pose then
			return nil
		end
		local color = Color3.fromHex(a.color)
		local holder: BasePart?, fade: (seen: number) -> ()
		if view then
			local p, decals = sheet(texture, color, { Enum.NormalId.Top })
			holder = p
			fade = function(seen)
				decals[1].Transparency = 1 - seen
			end
		else
			local p, picture = kit.surfaceAt(texture, CFrame.identity, 1, color)
			if not p or not picture then
				return nil
			end
			holder = p
			fade = function(seen)
				picture.ImageTransparency = 1 - seen
			end
			table.insert(undo, function()
				Pool.releaseHolder(p)
			end)
		end
		local p = holder :: BasePart
		return function(t, base)
			local x, y, z, _, yaw, _, sx, _, _, seen = pose(t)
			fade(seen)
			if seen > 0 then
				resize(p, Vector3.new(sx, THIN, sx))
				p.CFrame = base * CFrame.new(x, y, z) * CFrame.Angles(0, yaw, 0)
			end
		end
	end

	-- the width's direction at a place of a band: its own, or across the camera's view
	local function across(base: CFrame, w: Vector3, along: Vector3, at: Vector3, eye: Vector3): Vector3
		local side = if w.Magnitude > 0.01 then base:VectorToWorldSpace(w) else along:Cross(eye - at)
		side -= along * (side:Dot(along) / math.max(1e-6, along:Dot(along)))
		return if side.Magnitude > 1e-4 then side.Unit else Vector3.yAxis
	end

	-- a `turning` band in a viewport (PATCHES)
	local function loop(node: LevelUpScene.Node, count: number, c1: Color3, c2: Color3): Mover
		local layers: { { { part: BasePart, decal: Decal } } } = {}
		for k, look in PATCHES do
			layers[k] = {}
			local n = count * look.cut
			for i = 1, n do
				local color = if look.color then Color3.fromHex(look.color) else c1:Lerp(c2, (i - 0.5) / n)
				local p, decals = sheet("glow", color, { Enum.NormalId.Front })
				layers[k][i] = { part = p, decal = decals[1] }
			end
		end
		return function(t, base, eye)
			for k, look in PATCHES do
				local patches = layers[k]
				local x0, y0, z0, w0, s0 = node(t, 0)
				local p0 = base * Vector3.new(x0, y0, z0)
				for i, patch in patches do
					local x1, y1, z1, w1, s1 = node(t, i / #patches)
					local p1 = base * Vector3.new(x1, y1, z1)
					local along, mid, seen = p1 - p0, (p0 + p1) / 2, (s0 + s1) / 2
					if seen > 0.004 and along.Magnitude > 0.01 then
						local up, x = across(base, Vector3.zero, along, mid, eye), along.Unit
						local edge = math.clamp((math.abs(x:Dot((eye - mid).Unit)) - 0.5) / 0.4, 0, 1)
						local wide = look.wide * (1 - look.thin * edge) * (w0 + w1) / 2
						patch.part.Size = Vector3.new(along.Magnitude * look.long, math.max(THIN, wide), THIN)
						patch.part.CFrame = CFrame.fromMatrix(mid, x, up, x:Cross(up))
						patch.decal.Transparency = 1 - seen * look.seen * (1 - look.faint * edge)
					else
						patch.decal.Transparency = 1
					end
					p0, w0, s0 = p1, w1, s1
				end
			end
		end
	end

	local function band(a: Actor): Mover?
		local node = a.node
		if not node then
			return nil
		end
		local texture = a.texture
		local c1, c2 = Color3.fromHex(a.color), Color3.fromHex(a.color2 or a.color)
		local count = LevelUpScene.segments(a, reduced)
		if view and a.turning then
			return loop(node, count, c1, c2)
		elseif view then
			-- an even ribbon may be cut finer than in the world; a patterned one keeps a tile to a beam
			local n = if texture == "aurora"
					or count == 1
					or a.sharp
				then count
				elseif texture then count * 2
				else count * 3
			local tip = a.tip or 0
			local plates: { { part: BasePart, other: BasePart?, decals: { Decal } } } = {}
			for i = 1, n do
				local color = c1:Lerp(c2, (i - 0.5) / n)
				if texture then
					local p, decals = sheet(texture, color, { Enum.NormalId.Front, Enum.NormalId.Back })
					plates[i] = { part = p, decals = decals }
				elseif (a.point and i == n) or a.sharp then
					local p, other = bare("Wedge"), bare("Wedge")
					p.Color, p.Material = c1:Lerp(c2, 0.2), Enum.Material.Neon
					other.Color, other.Material = c1:Lerp(c2, 0.75), Enum.Material.Neon
					p.Parent, other.Parent = host, host
					plates[i] = { part = p, other = other, decals = {} }
				else
					local p = bare("Block")
					p.Color, p.Material = color, Enum.Material.Neon
					p.Parent = host
					plates[i] = { part = p, decals = {} }
				end
			end
			return function(t, base, eye)
				local x0, y0, z0, w0, s0 = node(t, 0)
				local p0 = base * Vector3.new(x0, y0, z0)
				for i, plate in plates do
					local x1, y1, z1, w1, s1, wx, wy, wz = node(t, i / n)
					local p1 = base * Vector3.new(x1, y1, z1)
					local along, seen = p1 - p0, (s0 + s1) / 2
					if tip > 0 and i == n and n > 1 then
						seen *= 0.45 -- plates fade only as a whole
					end
					local mid = (p0 + p1) / 2
					local on = seen > 0.004 and along.Magnitude > 0.01
					if on then
						local up = across(base, Vector3.new(wx, wy, wz), along, mid, eye)
						local x = along.Unit
						local other = plate.other
						if other then
							-- a splinter from its broad end to its thin one
							local broad = math.max(w0, w1)
							if w1 > w0 then
								x = -x
							end
							local size = Vector3.new(THIN, math.max(THIN, broad / 2), along.Magnitude)
							local cf = CFrame.fromMatrix(mid, -up, x, x:Cross(up)) -- +Y along the splinter
							for k, half in { plate.part, other } do
								resize(half, size)
								half.CFrame = cf * CFrame.new((if k == 1 then 1 else -1) * broad / 4, 0, 0) * WEDGES[k]
							end
						else
							plate.part.Size = Vector3.new(along.Magnitude * 1.03, math.max(THIN, (w0 + w1) / 2), THIN)
							plate.part.CFrame = CFrame.fromMatrix(mid, x, up, x:Cross(up))
						end
					end
					local clear = if on then 1 - seen else 1
					if plate.other then
						plate.other.Transparency = clear
					end
					if #plate.decals == 0 then
						plate.part.Transparency = clear
					end
					for _, d in plate.decals do
						d.Transparency = clear
					end
					p0, w0, s0 = p1, w1, s1
				end
			end
		end
		if texture and not Textures.id(texture) then
			return nil -- a wide ribbon without its picture is a flat strip of colour
		end
		type Link = { beam: Beam, from: Attachment, to: Attachment }
		local links: { Link } = {}
		for i = 1, count do
			local holder = Pool.holder("beam", texture or "levelUpPlain")
			local beam = if holder then kit.setupBeam(holder, c1, 1, false) else nil
			if not holder or not beam then
				break
			end
			table.insert(undo, function()
				Pool.releaseHolder(holder)
			end)
			if texture then
				-- a tile to a beam, so the joints of a chain do not show
				beam.TextureMode = Enum.TextureMode.Stretch
				beam.TextureLength = 1
			end
			beam.Color = ColorSequence.new(c1:Lerp(c2, (i - 1) / count), c1:Lerp(c2, i / count))
			beam.LightEmission = a.emission or 0.4
			beam.LightInfluence = 0
			beam.Brightness = GLOW
			beam.Segments = if reduced then 6 else 10
			local from, to = kit.attachments(holder)
			table.insert(links, { beam = beam, from = from, to = to })
		end
		if #links < count then
			-- half a ribbon would look broken; its beams go back with the scene
			for _, link in links do
				link.beam.Transparency = NumberSequence.new(1)
			end
			return nil
		end
		local points: { Vector3 } = table.create(count + 1, Vector3.zero)
		local widths, sights = table.create(count + 1, 0), table.create(count + 1, 0)
		local sides = table.create(count + 1, Vector3.zero)
		local whole = 1 - (a.tip or 0) -- where it starts to die away
		-- how far a beam's handles reach, in its own length: more on a loop, whose beams are wide arcs of a circle
		local hold = if a.turning then (if reduced then 0.4 else 0.37) else 1 / 3
		return function(t, base)
			for i = 0, count do
				local x, y, z, w, seen, wx, wy, wz = node(t, i / count)
				points[i + 1], widths[i + 1], sights[i + 1] = base * Vector3.new(x, y, z), w, math.clamp(seen, 0, 1)
				sides[i + 1] = Vector3.new(wx, wy, wz)
			end
			for i, link in links do
				local p, q = points[i], points[i + 1]
				local before, after = points[math.max(1, i - 1)], points[math.min(count + 1, i + 2)]
				local function frame(at: Vector3, tangent: Vector3, side: Vector3): CFrame
					local x = if tangent.Magnitude > 1e-3 then tangent.Unit else Vector3.xAxis
					local down = base:VectorToWorldSpace(-side)
					down -= x * down:Dot(x)
					if down.Magnitude < 0.01 then
						local z = x:Cross(if math.abs(x.Y) < 0.95 then Vector3.yAxis else Vector3.zAxis).Unit
						return CFrame.fromMatrix(at, x, z:Cross(x), z)
					end
					-- a beam's width lies along its attachments' Z, its picture's bottom on their +Z side (Util/RibbonLook)
					local z = down.Unit
					return CFrame.fromMatrix(at, x, z:Cross(x), z)
				end
				local t0, t1 = q - before, after - p
				link.from.WorldCFrame = frame(p, t0, sides[i])
				link.to.WorldCFrame = frame(q, t1, sides[i + 1])
				-- the corners of a sharp band stay corners: straight beams cut along one line
				local reach = if a.sharp then 0 else (q - p).Magnitude * hold
				link.beam.FaceCamera = sides[i].Magnitude < 0.01
				link.beam.CurveSize0, link.beam.CurveSize1 = reach, reach
				link.beam.Width0, link.beam.Width1 = widths[i], widths[i + 1]
				-- `tip`: the last share of the band dies to nothing, inside a beam too
				local a0, a1 = (i - 1) / count, i / count
				if a1 <= whole then
					link.beam.Transparency = NumberSequence.new(1 - sights[i], 1 - sights[i + 1])
				else
					local s0, s1 = sights[i], sights[i + 1]
					local function left(u: number): number
						return math.clamp((1 - u) / (1 - whole), 0, 1)
					end
					local k = (whole - a0) / (a1 - a0)
					link.beam.Transparency = if k > 0.01
						then NumberSequence.new({
							NumberSequenceKeypoint.new(0, 1 - s0),
							NumberSequenceKeypoint.new(k, 1 - (s0 + (s1 - s0) * k)),
							NumberSequenceKeypoint.new(1, 1 - s1 * left(a1)),
						})
						else NumberSequence.new(1 - s0 * left(a0), 1 - s1 * left(a1))
				end
			end
		end
	end

	for _, a in scene.actors do
		if reduced and a.extra then
			continue
		end
		local move = if a.kind == "solid"
			then solid(a)
			elseif a.kind == "band" then band(a)
			elseif a.kind == "flat" then flat(a)
			else image(a)
		if move then
			table.insert(movers, { stay = a.stay == true, move = move })
		end
	end

	local light: PointLight? = nil
	if not view and not o.dark and Pool.takeLight() then
		local l = Instance.new("PointLight")
		l.Color = Color3.fromHex(scene.light.color)
		l.Range = scene.light.range
		l.Brightness = 0
		l.Shadows = false
		l.Parent = host
		light = l
		table.insert(undo, Pool.dropLight)
	end

	local waiting = table.clone(scene.bursts)
	local function loose(b: LevelUpScene.Burst, base: CFrame)
		local count = LevelUpScene.particles(b, reduced)
		local frame = base * CFrame.new(b.x, b.y, b.z)
		local particles = o.particles
		if view then
			if particles then
				particles(b, count, frame)
			end
			return
		end
		local holder = kit.textured(b.texture, frame)
		if not holder then
			return
		end
		local box = b.box or { 0.2, 0.2, 0.2 }
		kit.burstFrom(holder, b.texture, Color3.fromHex(b.color), count, {
			exact = true,
			area = Vector3.new(box[1], box[2], box[3]),
			to = if b.color2 then Color3.fromHex(b.color2) else nil,
			direction = if b.dir == -1 then Enum.NormalId.Bottom else Enum.NormalId.Top,
			spread = b.spread,
			speedMin = b.speed[1],
			speedMax = b.speed[2],
			lifeMin = b.life[1],
			lifeMax = b.life[2],
			accel = Vector3.new(0, b.rise, 0),
			drag = b.drag or 0,
			size = b.size[1],
			sizeEnd = b.size[2],
			transparency = NumberSequence.new(1 - b.seen[1], 1 - b.seen[2]),
			rotation = NumberRange.new(0, 360),
			rotSpeed = NumberRange.new(-(b.spin or 0), b.spin or 0),
		})
	end

	local gone = false
	return {
		step = function(t, now, start, eye)
			if gone then
				return
			end
			host.CFrame = now * CFrame.new(scene.light.x, scene.light.y, scene.light.z)
			for _, m in movers do
				m.move(t, if m.stay then start else now, eye)
			end
			for i = #waiting, 1, -1 do
				local b = waiting[i]
				if t >= b.at then
					table.remove(waiting, i)
					if not (reduced and b.extra) then
						loose(b, if b.stay then start else now)
					end
				end
			end
			if light then
				local u = if t < scene.peak then t / scene.peak else (scene.seconds - t) / (scene.seconds - scene.peak)
				light.Brightness = scene.light.brightness * math.clamp(u, 0, 1) ^ 1.5
			end
		end,
		destroy = function()
			if gone then
				return
			end
			gone = true
			for _, fn in undo do
				fn()
			end
			host:Destroy()
		end,
	}
end

-- In the world ------------------------------------------------------------------------------------------------------

local SHOWN = { desktop = 5, touch = 3 } -- scenes at once, the player's own on top
local BEAMS = 0.8 -- of the device's beams (Config.Vfx) for all the level-ups together; the rest is the fight's
local FAR = 150 -- studs from the camera

type Running = {
	model: Model,
	scene: LevelUpScene.Scene,
	show: Show,
	began: number,
	start: CFrame,
	now: CFrame,
	turn: CFrame,
	own: boolean,
	beams: number,
}
local running: { Running } = {}
local connection: RBXScriptConnection? = nil

local function rootOf(model: Model): BasePart?
	local root = model:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

-- The ground under a character, turned by `turn`.
local function footing(model: Model, root: BasePart, turn: CFrame): CFrame
	local drop = RibbonLook.ground(root, model:FindFirstChildOfClass("Humanoid"))
	return CFrame.new(root.Position + Vector3.new(0, drop, 0)) * turn
end

local function finish(index: number)
	local run = table.remove(running, index)
	if run then
		run.show.destroy()
	end
	if #running == 0 and connection then
		connection:Disconnect()
		connection = nil
	end
end

local function tick()
	local camera = Workspace.CurrentCamera
	local eye = if camera then camera.CFrame.Position else Vector3.zero
	for i = #running, 1, -1 do
		local run = running[i]
		local t = Clock.now() - run.began
		if t >= run.scene.seconds then
			finish(i)
			continue
		end
		local root = if run.model.Parent then rootOf(run.model) else nil
		if root then
			run.now = footing(run.model, root, run.turn)
		end
		local ok, problem = (pcall :: any)(run.show.step, t, run.now, run.start, eye)
		if not ok then
			warn(`[Vfx.LevelUpFx] {run.scene.style}: {tostring(problem)}`)
			finish(i)
		end
	end
end

-- The level-up of `model` in `look` (Logic/CosmeticRules.levelUpStyle).
function LevelUpFx.play(model: Model, look: CosmeticRules.LevelUpLook)
	local root = rootOf(model)
	local camera = Workspace.CurrentCamera
	if not root or not camera then
		return
	end
	local own: boolean = model == Players.LocalPlayer.Character
	local to = camera.CFrame.Position - root.Position
	if not own and to.Magnitude > FAR then
		return
	end
	local touch = Pool.isTouch()
	local reduced = not own or touch or kit.lowQuality()
	local scene = LevelUpScene.build(look)
	local beams = LevelUpScene.cost(scene, reduced).beams
	local others = 0
	for i = #running, 1, -1 do
		if running[i].model == model then
			finish(i) -- a second level at once: the new one takes over
		else
			beams += running[i].beams
			others += if running[i].own then 0 else 1
		end
	end
	-- a scene that lost its ribbons would not be recognised: the player's own takes the room of the others, another's
	-- waits for no one and is a ring
	local room = BEAMS * (if touch then Config.Vfx.maxBeams.touch else Config.Vfx.maxBeams.desktop)
	if own then
		for i = #running, 1, -1 do
			if beams > room then
				beams -= running[i].beams
				finish(i)
			end
		end
	elseif beams > room or others >= (if touch then SHOWN.touch else SHOWN.desktop) then
		Library.ringWave(kit.ground(root.Position), 5, Color3.fromHex(look.color), { seconds = 0.7 })
		return
	end
	-- the scene faces the camera as it stands now and keeps that turn
	local level = Vector3.new(to.X, 0, to.Z)
	local turn = if level.Magnitude > 0.1 then CFrame.lookAlong(Vector3.zero, -level) else root.CFrame.Rotation
	local now = footing(model, root, turn)
	-- the lights a player carries have one limit (Logic/WornLights); one who is at it levels up without another
	local lights = if touch or kit.lowQuality() then Config.WornLights.maxLow else Config.WornLights.max
	local dark = WornLight.shining(model) >= lights
	table.insert(
		running,
		{
			model = model,
			scene = scene,
			show = LevelUpFx.build(Pool.folder(), scene, { reduced = reduced, dark = dark }),
			began = Clock.now(),
			start = CFrame.new(kit.ground(root.Position)) * turn,
			now = now,
			turn = turn,
			own = own,
			beams = LevelUpScene.cost(scene, reduced).beams,
		} :: Running
	)
	if not connection then
		connection = RunService.RenderStepped:Connect(tick)
	end
	tick()
end

return LevelUpFx

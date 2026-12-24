--!strict
-- The skill window's preview (owner 2026-12-08, "kwadraty"; 2026-12-09): a ViewportFrame draws no particles, beams or
-- trails, so there Vfx/SgKit's particles, beams and ribbons become 2D sprites over the viewport (ImageLabels with the
-- same textures and flipbooks), simulated in the preview's world and projected through its camera every frame, and its
-- ground images become decals on a flat invisible part (a viewport draws decals). Only pieces going into a preview
-- (Pool.viewport) come here; every function answers false without a viewport or the texture, and the caller keeps its
-- plain-part fallback.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Clock = require(script.Parent.Clock)
local Pool = require(script.Parent.Pool)
local Textures = require(script.Parent.Textures)
local VfxTextures = require(ReplicatedStorage.Shared.Data.VfxTextures)

local ViewportFx = {}

-- SgKit.EmitOpts (no require: SgKit requires this module)
type Opts = { [string]: any }
type Follow = () -> CFrame?

local LAYER = "VaelthornFx"
local MAX_SPRITES = 320 -- sprites alive at once in every preview together
local SHARE = 0.7 -- of a layer's particles a preview draws (a small window)
local LOOP_FPS = 20 -- a looping flipbook (fire), as Vfx/Textures plays it
local STREAK = 2.2 -- a streak's (parallel particle's) length over its width
local MIN_PIXELS = 1.5

local rng = Random.new()

type View = { frame: ViewportFrame, camera: Camera, layer: Frame }

type Sprite = {
	view: View,
	label: ImageLabel,
	pos: Vector3, -- world, or the offset from `follow` (locked)
	vel: Vector3,
	accel: Vector3,
	drag: number,
	born: number,
	life: number,
	size: (t: number) -> number,
	alpha: (t: number) -> number,
	color: (t: number) -> Color3,
	rot: number,
	rotSpeed: number,
	parallel: boolean,
	follow: Follow?,
	anchor: Vector3, -- the follow point last seen
	cols: number,
	cell: Vector2,
	frames: number,
	frame: number?, -- a fixed frame (random flipbook)
	loop: boolean,
}

type Line = {
	view: View,
	label: ImageLabel,
	a: Vector3,
	b: Vector3,
	follow: (() -> (Vector3?, Vector3?))?,
	born: number,
	life: number,
	hold: number,
	alpha: number,
	width: number,
	color: Color3,
	head: Vector2?, -- the part of the image a long wrap shows (a SgKit core beam's sprite), else the whole image
}

-- (2026-12-24) A bent, tapering or growing band as short straight sprites along `at`: the beams of a path (SgKit
-- BeamOpts.path) were one straight strip between its two ends, so petals, jaws and claws showed as bars across the window.
export type StripOpts = {
	width: number,
	width1: number,
	seconds: number,
	hold: number,
	alpha: number,
	grow: number?, -- seconds the far end takes to get there
	age: number?, -- seconds it has already run
	ends: number?, -- share of the length at each end fading out
	alphaSeq: NumberSequence?,
	trail: number?, -- every point fades this long after the head passed it, toward `to`, narrowing to `taper`
	to: Color3?,
	taper: number?,
	tip: number?, -- share at the leading end fading out
}

type Strip = {
	view: View,
	labels: { ImageLabel },
	at: (u: number) -> Vector3?,
	born: number,
	color: Color3,
	to: Color3,
	cell: Vector2, -- the part of the image one piece shows
	slide: boolean, -- each piece the next part of it (a texture stretched along the band)
	o: StripOpts,
}

-- Where an image is and how big at `t` seconds of its life (its face up along the frame's Y), instead of a flat disc at a
-- point (SgKit.standDisc, plate); nil keeps the last.
export type Pose = (t: number) -> (CFrame?, number, number)

type Disc = {
	part: BasePart,
	decal: Decal,
	base: Vector3,
	born: number,
	life: number,
	grow: number,
	from: number,
	to: number,
	alpha: number,
	spin: number,
	yaw: number,
	follow: (() -> Vector3?)?,
	fadeIn: number,
	pose: Pose?,
}

type Stream = {
	view: View,
	follow: Follow,
	key: string,
	color: Color3,
	rate: number,
	opts: Opts,
	started: number,
	seconds: number,
	carry: number,
	stopped: boolean,
}

local sprites: { Sprite } = {}
local lines: { Line } = {}
local strips: { Strip } = {}
local discs: { Disc } = {}
local streams: { Stream } = {}
local spare: { [Frame]: { ImageLabel } } = setmetatable({} :: any, { __mode = "k" })
local connection: RBXScriptConnection? = nil
local lastTick = 0

-- Sequences -----------------------------------------------------------------------------------------------------------

local function evalNumber(seq: NumberSequence, t: number): number
	local points = seq.Keypoints
	local first = points[1]
	if t <= first.Time then
		return first.Value
	end
	for i = 2, #points do
		local b = points[i]
		if t <= b.Time then
			local a = points[i - 1]
			local span = b.Time - a.Time
			local u = if span > 0 then (t - a.Time) / span else 1
			return a.Value + (b.Value - a.Value) * u
		end
	end
	return points[#points].Value
end

local function evalColor(seq: ColorSequence, t: number): Color3
	local points = seq.Keypoints
	local first = points[1]
	if t <= first.Time then
		return first.Value
	end
	for i = 2, #points do
		local b = points[i]
		if t <= b.Time then
			local a = points[i - 1]
			local span = b.Time - a.Time
			local u = if span > 0 then (t - a.Time) / span else 1
			return a.Value:Lerp(b.Value, u)
		end
	end
	return points[#points].Value
end

local function pair(v: any, a: number, b: number): (number, number)
	if type(v) == "table" then
		local x = tonumber(v[1]) or a
		return x, tonumber(v[2]) or x
	end
	return a, b
end

local function sizeOf(o: Opts): (t: number) -> number
	local seq = o.sizeSeq
	if typeof(seq) == "NumberSequence" then
		return function(t: number): number
			return evalNumber(seq, t)
		end
	end
	local s0, s1 = pair(o.size, 0.6, 0)
	return function(t: number): number
		return s0 + (s1 - s0) * t
	end
end

local function alphaOf(o: Opts): (t: number) -> number
	local seq = o.alphaSeq
	if typeof(seq) == "NumberSequence" then
		return function(t: number): number
			return evalNumber(seq, t)
		end
	end
	local a0, a1 = pair(o.alpha, 0.05, 1)
	return function(t: number): number
		return a0 + (a1 - a0) * t
	end
end

-- (Studio review 2026-12-09, round 4: the window's sprites looked dull next to the same effect in the world) A glowing
-- particle, beam or trail adds its light to what is behind it; a sprite here only covers it, so a glowing texture's
-- colour goes up to GLOW_LIFT of the way to white (smoke, dust and other unlit textures keep their colour).
local GLOW_LIFT = 0.25
local WHITE = Color3.new(1, 1, 1)

local function liftOf(key: string, emission: number?): number
	local def = VfxTextures.get(key)
	local glow = emission or (if def then def.emission else nil) or 1
	return if glow > 0.3 then GLOW_LIFT * math.min(1, glow) else 0
end

local function colorOf(o: Opts, color: Color3, lift: number): (t: number) -> Color3
	local seq = o.colorSeq
	if typeof(seq) == "ColorSequence" then
		return function(t: number): Color3
			return evalColor(seq, t):Lerp(WHITE, lift)
		end
	end
	local from = color:Lerp(WHITE, lift)
	local to = (if typeof(o.to) == "Color3" then o.to :: Color3 else color):Lerp(WHITE, lift)
	return function(t: number): Color3
		return from:Lerp(to, t)
	end
end

-- The view ------------------------------------------------------------------------------------------------------------

local function layerOf(frame: ViewportFrame): Frame
	local existing = frame:FindFirstChild(LAYER)
	if existing and existing:IsA("Frame") then
		return existing
	end
	local layer = Instance.new("Frame")
	layer.Name = LAYER
	layer.BackgroundTransparency = 1
	layer.BorderSizePixel = 0
	layer.Size = UDim2.fromScale(1, 1)
	layer.ClipsDescendants = true
	layer.ZIndex = frame.ZIndex
	layer.Active = false
	layer.Parent = frame
	return layer
end

local function viewNow(): View?
	local frame = Pool.viewport()
	local camera = if frame then frame.CurrentCamera else nil
	if not frame or not camera then
		return nil
	end
	return { frame = frame, camera = camera, layer = layerOf(frame) }
end

-- True while pieces go into a preview this module can draw over.
function ViewportFx.ready(): boolean
	return Pool.viewport() ~= nil
end

-- Screen position (pixels in the viewport), depth and pixels per stud at that depth; nil behind the camera.
local function project(view: View, p: Vector3): (Vector2?, number, number)
	local size = view.frame.AbsoluteSize
	local w, h = size.X, size.Y
	if w < 2 or h < 2 then
		return nil, 0, 0
	end
	local rel = view.camera.CFrame:PointToObjectSpace(p)
	local depth = -rel.Z
	if depth < 0.2 then
		return nil, 0, 0
	end
	local tanHalf = math.tan(math.rad(view.camera.FieldOfView) / 2)
	local x = (rel.X / depth) / (tanHalf * (w / h))
	local y = (rel.Y / depth) / tanHalf
	return Vector2.new((x + 1) * 0.5 * w, (1 - y) * 0.5 * h), depth, h / (2 * depth * tanHalf)
end

local function label(view: View, image: string): ImageLabel
	local pool = spare[view.layer]
	local item: ImageLabel? = nil
	while pool and #pool > 0 do
		local candidate = table.remove(pool) :: ImageLabel
		if candidate.Parent == view.layer then
			item = candidate
			break
		end
	end
	local l = item or Instance.new("ImageLabel")
	l.Name = "Sprite"
	l.BackgroundTransparency = 1
	l.BorderSizePixel = 0
	l.AnchorPoint = Vector2.new(0.5, 0.5)
	l.Image = image
	l.ImageRectOffset = Vector2.zero
	l.ImageRectSize = Vector2.zero
	l.ImageTransparency = 1
	l.Rotation = 0
	l.ScaleType = Enum.ScaleType.Stretch
	l.ZIndex = view.layer.ZIndex
	l.Visible = true
	l.Parent = view.layer
	return l
end

local function recycle(view: View, l: ImageLabel)
	l.Visible = false
	if l.Parent ~= view.layer then
		return
	end
	local pool = spare[view.layer]
	if not pool then
		pool = {}
		spare[view.layer] = pool
	end
	table.insert(pool, l)
end

-- Drawing -------------------------------------------------------------------------------------------------------------

local function drawSprite(s: Sprite, t: number, now: number)
	local at = if s.follow then s.anchor + s.pos else s.pos
	local screen, _, perStud = project(s.view, at)
	local l = s.label
	if not screen then
		l.Visible = false
		return
	end
	local pixels = math.max(MIN_PIXELS, s.size(t) * perStud)
	l.Visible = true
	l.Position = UDim2.fromOffset(screen.X, screen.Y)
	l.ImageTransparency = math.clamp(s.alpha(t), 0, 1)
	l.ImageColor3 = s.color(t)
	local age = now - s.born
	if s.parallel and s.vel.Magnitude > 0.05 then
		local ahead = project(s.view, at + s.vel.Unit * 0.5)
		if ahead then
			local d = ahead - screen
			l.Rotation = math.deg(math.atan2(d.Y, d.X)) + 90
		end
		l.Size = UDim2.fromOffset(pixels, pixels * STREAK)
	else
		l.Rotation = s.rot + s.rotSpeed * age
		l.Size = UDim2.fromOffset(pixels, pixels)
	end
	if s.frames > 1 then
		local frame = s.frame
			or (
				if s.loop
					then math.floor(age * LOOP_FPS) % s.frames
					else math.min(s.frames - 1, math.floor(t * s.frames))
			)
		l.ImageRectSize = s.cell
		l.ImageRectOffset = Vector2.new((frame % s.cols) * s.cell.X, (frame // s.cols) * s.cell.Y)
	end
end

local function drawLine(item: Line, t: number)
	local l = item.label
	local a, b = item.a, item.b
	if item.follow then
		local p, q = item.follow()
		if p and q then
			item.a, item.b = p, q
			a, b = p, q
		end
	end
	local pa, _, ka = project(item.view, a)
	local pb, _, kb = project(item.view, b)
	if not pa or not pb then
		l.Visible = false
		return
	end
	local d = pb - pa
	local mid = (pa + pb) / 2
	l.Visible = true
	l.Position = UDim2.fromOffset(mid.X, mid.Y)
	l.Size = UDim2.fromOffset(d.Magnitude, math.max(MIN_PIXELS, item.width * (ka + kb) / 2))
	l.Rotation = math.deg(math.atan2(d.Y, d.X))
	local fade = if t <= item.hold then 0 else (t - item.hold) / math.max(0.01, 1 - item.hold)
	l.ImageTransparency = math.clamp(item.alpha + (1 - item.alpha) * fade, 0, 1)
	l.ImageColor3 = item.color
	if item.head then
		l.ImageRectSize = item.head
	end
end

-- False once the path is gone.
local function drawStrip(item: Strip, t: number): boolean
	local o = item.o
	local n = #item.labels
	local grow = o.grow or 0
	local reach = if grow > 0 then math.clamp(t / grow, 0.02, 1) else 1
	local drawn = math.min(t, grow)
	local u = t / o.seconds
	local fade = if u <= o.hold then 0 else (u - o.hold) / math.max(0.01, 1 - o.hold)
	local base = o.alpha + (1 - o.alpha) * fade * fade
	local first = item.at(0)
	if not first then
		return false
	end
	local a, _, ka = project(item.view, first)
	local before: number? = nil -- the last piece's direction on the screen
	for i, l in item.labels do
		local world = item.at(reach * i / n)
		if not world then
			return false
		end
		local b, _, kb = project(item.view, world)
		local x = (i - 0.5) / n
		local alpha = base
		local width = o.width + (o.width1 - o.width) * x
		local color = item.color
		if o.trail then
			local f = math.clamp((t - x * drawn) / o.trail, 0, 1)
			alpha = o.alpha + (1 - o.alpha) * f ^ 1.4
			color = color:Lerp(item.to, f)
			width *= 1 - (1 - (o.taper or 1)) * f
		elseif o.alphaSeq then
			alpha = evalNumber(o.alphaSeq, x)
		end
		local soft = 1
		if o.ends and o.ends > 0 then
			soft = math.min(1, x / o.ends, (1 - x) / o.ends)
		end
		if o.tip and o.tip > 0 then
			soft = math.min(soft, (1 - x) / o.tip)
		end
		alpha = 1 - (1 - math.clamp(alpha, 0, 1)) * soft
		if a and b then
			local d = b - a
			local mid = (a + b) / 2
			local wide = math.max(MIN_PIXELS, width * (ka + kb) / 2)
			l.Visible = true
			l.Position = UDim2.fromOffset(mid.X, mid.Y)
			-- (longer by half the wedge a bend leaves open on the outer side of the joint: more shows as ribs)
			local angle = math.atan2(d.Y, d.X)
			local turn = if before then math.abs((angle - before + math.pi) % (2 * math.pi) - math.pi) else 0
			before = angle
			l.Size = UDim2.fromOffset(d.Magnitude + 0.4 + wide * math.tan(math.min(turn, 1.2) / 4), wide)
			l.Rotation = math.deg(angle)
			l.ImageTransparency = alpha
			l.ImageColor3 = color
			l.ImageRectSize = item.cell
			l.ImageRectOffset = if item.slide then Vector2.new(item.cell.X * (i - 1), 0) else Vector2.zero
		else
			l.Visible = false
		end
		a, ka = b, kb
	end
	return true
end

local function drawDisc(item: Disc, t: number, now: number)
	local g = math.clamp(t / math.max(0.01, item.grow), 0, 1)
	local eased = 1 - (1 - g) * (1 - g)
	local diameter = math.max(0.2, 2 * (item.from + (item.to - item.from) * eased))
	local base = if item.follow then item.follow() or item.base else item.base
	item.base = base
	local pose = item.pose
	if pose then
		local frame, w, h = pose(now - item.born)
		if frame then
			item.part.Size = Vector3.new(math.max(0.05, w), 0.05, math.max(0.05, h))
			item.part.CFrame = frame
		end
	else
		item.part.Size = Vector3.new(diameter, 0.05, diameter)
		item.part.CFrame = CFrame.new(base) * CFrame.Angles(0, item.yaw + item.spin * (now - item.born), 0)
	end
	local fadeIn = math.clamp((now - item.born) / item.fadeIn, 0, 1)
	local fadeOut = if t > 0.7 then (t - 0.7) / 0.3 else 0
	local alpha = 1 - (1 - item.alpha) * fadeIn
	item.decal.Transparency = math.clamp(alpha + (1 - alpha) * fadeOut, 0, 1)
end

-- The emitter of a stream ---------------------------------------------------------------------------------------------

local spawnBurst: (view: View, at: CFrame, key: string, color: Color3, n: number, o: Opts, follow: Follow?) -> boolean

local function tick()
	local now = Clock.now()
	local dt = math.clamp(now - lastTick, 0, 0.1)
	lastTick = now
	for i = #streams, 1, -1 do
		local st = streams[i]
		local frame = if st.stopped or not st.view.frame.Parent then nil else st.follow()
		if not frame or now - st.started >= st.seconds then
			st.stopped = true
			table.remove(streams, i)
		elseif dt > 0 then
			st.carry += st.rate * dt
			local n = math.floor(st.carry)
			if n > 0 then
				st.carry -= n
				spawnBurst(st.view, frame, st.key, st.color, n, st.opts, if st.opts.locked then st.follow else nil)
			end
		end
	end
	for i = #sprites, 1, -1 do
		local s = sprites[i]
		local t = (now - s.born) / s.life
		if t >= 1 or not s.label.Parent then
			recycle(s.view, s.label)
			sprites[i] = sprites[#sprites]
			sprites[#sprites] = nil
		else
			if dt > 0 then
				if s.drag > 0 then
					s.vel *= 0.5 ^ (s.drag * dt)
				end
				s.vel += s.accel * dt
				s.pos += s.vel * dt
			end
			if s.follow then
				local f = s.follow()
				if f then
					s.anchor = f.Position
				end
			end
			drawSprite(s, t, now)
		end
	end
	for i = #lines, 1, -1 do
		local item = lines[i]
		local t = (now - item.born) / item.life
		if t >= 1 or not item.label.Parent then
			recycle(item.view, item.label)
			table.remove(lines, i)
		else
			drawLine(item, t)
		end
	end
	for i = #strips, 1, -1 do
		local item = strips[i]
		local t = now - item.born
		if t >= item.o.seconds or not item.labels[1].Parent or not drawStrip(item, t) then
			for _, l in item.labels do
				recycle(item.view, l)
			end
			table.remove(strips, i)
		end
	end
	for i = #discs, 1, -1 do
		local item = discs[i]
		local t = (now - item.born) / item.life
		if t >= 1 or not item.part.Parent then
			table.remove(discs, i)
		else
			drawDisc(item, t, now)
		end
	end
	if #sprites == 0 and #lines == 0 and #strips == 0 and #discs == 0 and #streams == 0 and connection then
		connection:Disconnect()
		connection = nil
	end
end

local function run()
	if not connection then
		lastTick = Clock.now()
		connection = RunService.RenderStepped:Connect(tick)
	end
end

-- Emission ------------------------------------------------------------------------------------------------------------

local function randomUnit(): Vector3
	local z = rng:NextNumber(-1, 1)
	local a = rng:NextNumber(0, math.pi * 2)
	local r = math.sqrt(1 - z * z)
	return Vector3.new(r * math.cos(a), r * math.sin(a), z)
end

-- A direction within `spread` radians of `axis` (uniform over the cap).
local function within(axis: Vector3, spread: number): Vector3
	if spread <= 1e-3 then
		return axis
	end
	local cosMin = math.cos(math.min(spread, math.pi))
	local c = rng:NextNumber(cosMin, 1)
	local s = math.sqrt(math.max(0, 1 - c * c))
	local helper = if math.abs(axis.Y) < 0.9 then Vector3.yAxis else Vector3.xAxis
	local u = axis:Cross(helper).Unit
	local v = axis:Cross(u)
	local a = rng:NextNumber(0, math.pi * 2)
	return axis * c + (u * math.cos(a) + v * math.sin(a)) * s
end

local NORMALS: { [string]: Vector3 } = {
	Top = Vector3.new(0, 1, 0),
	Bottom = Vector3.new(0, -1, 0),
	Front = Vector3.new(0, 0, -1),
	Back = Vector3.new(0, 0, 1),
	Right = Vector3.new(1, 0, 0),
	Left = Vector3.new(-1, 0, 0),
}

spawnBurst = function(view: View, at: CFrame, key: string, color: Color3, n: number, o: Opts, follow: Follow?): boolean
	local image = Textures.imageId(key)
	if not image then
		return false
	end
	local def = VfxTextures.get(key)
	local cols = 1
	local frames = 1
	local cell = Vector2.zero
	local random = false
	local loop = false
	if def and def.grid then
		cols = tonumber(string.match(def.grid, "^(%d+)x")) or 1
		local rows = tonumber(string.match(def.grid, "x(%d+)$")) or cols
		frames = def.frames or cols * rows
		cell = Vector2.new(def.w / cols, def.h / rows)
		random = def.mode == "random"
		loop = def.mode == "loop"
	end
	local lifeMin, lifeMax = pair(o.life, 0.4, 0.8)
	local speedMin, speedMax = pair(o.speed, 2, 6)
	local r0, r1 = pair(o.rot, 0, 0)
	local w0, w1 = pair(o.rotSpeed, 0, 0)
	local area: Vector3 = if typeof(o.area) == "Vector3" then o.area else Vector3.new(0.2, 0.2, 0.2)
	local shape = if type(o.shape) == "string" then o.shape else "box"
	local normal = if typeof(o.normal) == "EnumItem" then NORMALS[(o.normal :: EnumItem).Name] else nil
	local axis = normal or (if typeof(o.dir) == "Vector3" then NORMALS.Front else NORMALS.Top)
	local spreadXY = o.spreadXY
	local spread =
		math.rad(if typeof(spreadXY) == "Vector2" then math.max(spreadXY.X, spreadXY.Y) else tonumber(o.spread) or 180)
	local yaw = tonumber(o.yawSpread) or 0
	local accel: Vector3 = if typeof(o.accel) == "Vector3" then o.accel else Vector3.zero
	local drag = tonumber(o.drag) or 0
	local size, alpha, tint =
		sizeOf(o), alphaOf(o), colorOf(o, color, liftOf(key, if type(o.emission) == "number" then o.emission else nil))
	local now = Clock.now()
	local anchor = at.Position
	for _ = 1, n do
		if #sprites >= MAX_SPRITES then
			break
		end
		local offset: Vector3
		local radial: Vector3? = nil
		if shape == "sphere" then
			local d = randomUnit()
			offset = d * area.X / 2 * (if o.surface then 1 else rng:NextNumber() ^ (1 / 3))
			radial = d
		elseif shape == "cylinder" or shape == "disc" then
			local a = rng:NextNumber(0, math.pi * 2)
			local d = Vector3.new(math.cos(a), 0, math.sin(a))
			local y = if shape == "cylinder" then rng:NextNumber(-0.5, 0.5) * area.Y else 0
			offset = d * area.X / 2 * (if o.surface then 1 else math.sqrt(rng:NextNumber())) + Vector3.new(0, y, 0)
			radial = d
		else
			offset = Vector3.new(
				rng:NextNumber(-0.5, 0.5) * area.X,
				rng:NextNumber(-0.5, 0.5) * area.Y,
				rng:NextNumber(-0.5, 0.5) * area.Z
			)
		end
		local base = axis
		local r = radial
		if r then
			base = if o.inward or (o.both and rng:NextNumber() < 0.5) then -r else r
		end
		if yaw > 0 then
			base = CFrame.Angles(0, math.rad(rng:NextNumber(-yaw, yaw)), 0):VectorToWorldSpace(base)
		end
		local dir = at:VectorToWorldSpace(within(base, spread))
		local worldOffset = at:VectorToWorldSpace(offset)
		local s: Sprite = {
			view = view,
			label = label(view, image),
			pos = if follow then worldOffset else anchor + worldOffset,
			vel = dir * rng:NextNumber(speedMin, speedMax),
			accel = accel,
			drag = drag,
			born = now,
			life = math.max(0.05, rng:NextNumber(lifeMin, lifeMax)),
			size = size,
			alpha = alpha,
			color = tint,
			rot = rng:NextNumber(r0, r1),
			rotSpeed = rng:NextNumber(w0, w1),
			parallel = o.parallel == true,
			follow = follow,
			anchor = anchor,
			cols = cols,
			cell = cell,
			frames = frames,
			frame = if random then rng:NextInteger(0, math.max(0, frames - 1)) else nil,
			loop = loop,
		}
		table.insert(sprites, s)
		drawSprite(s, 0, now)
	end
	run()
	return true
end

-- One burst of `n` particles of `key` at `at` (SgKit.spray in a preview); false without a preview or the texture.
function ViewportFx.burst(at: CFrame, key: string, color: Color3, n: number, o: Opts): boolean
	local view = viewNow()
	if not view then
		return false
	end
	return spawnBurst(view, at, key, color, math.max(1, math.floor(n * SHARE + 0.5)), o, nil)
end

-- Particles at `rate` per second for `seconds` at the point `follow` returns (SgKit.stream in a preview); its stop,
-- nil without a preview or the texture.
function ViewportFx.stream(
	follow: Follow,
	key: string,
	color: Color3,
	rate: number,
	seconds: number,
	o: Opts
): (() -> ())?
	local view = viewNow()
	if not view or not Textures.imageId(key) or not follow() then
		return nil
	end
	local st: Stream = {
		view = view,
		follow = follow,
		key = key,
		color = color,
		rate = math.max(1, rate * SHARE),
		opts = o,
		started = Clock.now(),
		seconds = seconds,
		carry = 1, -- the first particle at once
		stopped = false,
	}
	table.insert(streams, st)
	run()
	return function()
		st.stopped = true
	end
end

-- A textured strip a -> b `width` studs wide for `seconds` (SgKit.beam in a preview: `hold` share at `alpha`, then
-- fading; `follow` moves its ends); false without a preview or the texture.
function ViewportFx.line(
	a: Vector3,
	b: Vector3,
	key: string,
	color: Color3,
	width: number,
	seconds: number,
	hold: number,
	alpha: number,
	follow: (() -> (Vector3?, Vector3?))?,
	wrap: number?
): boolean
	local view = viewNow()
	local image = Textures.imageId(key)
	if not view or not image then
		return false
	end
	-- a wrap far longer than the line shows only the image's start (a SgKit core beam: trailSoft's bright head)
	local def = VfxTextures.get(key)
	local head: Vector2? = nil
	if wrap and def and wrap > 0 then
		local share = math.clamp((b - a).Magnitude / wrap, 0.02, 1)
		head = Vector2.new(math.max(1, def.w * share), def.h)
	end
	local item: Line = {
		view = view,
		label = label(view, image),
		a = a,
		b = b,
		follow = follow,
		born = Clock.now(),
		life = math.max(0.05, seconds),
		hold = math.clamp(hold, 0, 0.95),
		alpha = math.clamp(alpha, 0, 1),
		width = width,
		color = color:Lerp(WHITE, liftOf(key, nil)),
		head = head,
	}
	table.insert(lines, item)
	drawLine(item, 0)
	run()
	return true
end

-- A band along `at` (u 0..1) in `pieces` straight sprites. `show`: "start" = every piece the image's bright start (a core
-- beam), "each" = every piece the whole image (a chain of leaves), "part" = each its own part of it. False without a preview or the texture.
function ViewportFx.strip(
	at: (u: number) -> Vector3?,
	key: string,
	color: Color3,
	pieces: number,
	show: "start" | "each" | "part",
	o: StripOpts
): boolean
	local view = viewNow()
	local image = Textures.imageId(key)
	local def = VfxTextures.get(key)
	if not view or not image or not def or not at(0) then
		return false
	end
	local labels = {}
	for i = 1, pieces do
		labels[i] = label(view, image)
	end
	local lift = liftOf(key, nil)
	local item: Strip = {
		view = view,
		labels = labels,
		at = at,
		born = Clock.now() - (o.age or 0),
		color = color:Lerp(WHITE, lift),
		to = (o.to or color):Lerp(WHITE, lift),
		cell = Vector2.new(
			math.max(1, def.w * (if show == "start" then 0.02 elseif show == "each" then 1 else 1 / pieces)),
			def.h
		),
		slide = show == "part",
		o = o,
	}
	table.insert(strips, item)
	drawStrip(item, o.age or 0)
	run()
	return true
end

-- A ground image of `key` on a flat invisible part in the preview's world (SgKit.disc in a preview: radius `from` ->
-- `to` over `grow` of its life, `alpha` at full show after `fadeIn` seconds, `spin` rad/s; `pose` places a standing image
-- instead); false without a preview or the texture.
function ViewportFx.disc(
	at: Vector3,
	key: string,
	color: Color3,
	from: number,
	to: number,
	seconds: number,
	grow: number,
	alpha: number,
	spin: number,
	follow: (() -> Vector3?)?,
	fadeIn: number?,
	pose: Pose?
): boolean
	local image = Textures.imageId(key)
	if not ViewportFx.ready() or not image then
		return false
	end
	local part = Pool.part("Block", color, Vector3.new(0.2, 0.05, 0.2), Enum.Material.SmoothPlastic, 1)
	local decal = Instance.new("Decal")
	decal.Face = Enum.NormalId.Top
	decal.Texture = image
	decal.Color3 = color:Lerp(WHITE, liftOf(key, nil) * 0.6)
	decal.Transparency = 1
	decal.Parent = part
	local item: Disc = {
		part = part,
		decal = decal,
		base = at,
		born = Clock.now(),
		life = math.max(0.1, seconds),
		grow = math.clamp(grow, 0.01, 1),
		from = from,
		to = to,
		alpha = math.clamp(alpha, 0, 1),
		spin = spin,
		yaw = rng:NextNumber(0, math.pi * 2),
		follow = follow,
		fadeIn = math.max(0.01, fadeIn or 0.1),
		pose = pose,
	}
	table.insert(discs, item)
	drawDisc(item, 0, item.born)
	Pool.later(part, seconds + 0.05)
	run()
	return true
end

return ViewportFx

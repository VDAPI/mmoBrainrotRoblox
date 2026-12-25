--!strict
-- Blueprint: primitive pieces in building-local space, produced by TownGen and turned into Parts by
-- Util/BlueprintBuild (S21). Pure: plain numbers only, no CFrame, so it runs in Lune.
--
-- Local space: origin at the footprint centre on the floor level, x along the frontage, y up, the front of the
-- building faces -Z. Each piece stores its centre `p` and a 3x3 rotation `r` (row-major, the same order as the
-- CFrame.new(x, y, z, r00, r01, r02, r10, r11, r12, r20, r21, r22) constructor).
--
-- Shapes follow Roblox parts: "box" = Part Block, "wedge" = WedgePart (slope falls from the top of the +Z face to
-- the bottom of the -Z face), "cyl" = Part Cylinder (axis along local X), "ball" = Part Ball, "corner" =
-- CornerWedgePart.

local Rng = require("../Rng")
local Steps = require("../Steps")

export type Shape = "box" | "wedge" | "cyl" | "ball" | "corner"
-- shell: always built (server, collision, far silhouette); detail: built by the client near the camera;
-- fine: small ornaments built only very close (flowers, iron studs, moss, window bars).
-- near (2026-12-23, miasto-plynnosc): only kit slots of the city (TownGen.all, Data/Kit.NEAR), built between the two.
-- far (miasto R24): only the farmland round the city (Logic/FarmBuild): what a furlong looks like from beyond the detail
-- radius, drawn by the client until its detail stands (Controllers/TownDetailController); it belongs to the detail
-- where a kit slot has no model.
export type Lod = "shell" | "detail" | "near" | "fine" | "far"

export type Piece = {
	s: Shape,
	size: { number },
	p: { number },
	r: { number },
	c: string,
	m: string,
	lod: Lod,
	col: boolean, -- CanCollide
	q: boolean, -- CanQuery (camera and clicks; only meaningful with col = true)
	t: number?, -- Transparency
	tag: string?, -- client behaviour: "window", "smoke", "lamp", "flag", "wheel", "sail", "fire", "water"
	fxColor: string?, -- S45: colour of the flame / glow of a "fire", "candle" or "lamp" piece (part attribute FxColor)
	shadow: boolean?, -- false = casts no shadow (a low ridge lying on another piece)
	k: number?, -- W02: index of the kit slot (Blueprint.kits) this piece belongs to
	-- miasto R23: a colliding piece of a slot that exists only while its model stands ("model": the collision made for the
	-- model, never drawn, always kept) or only while it does not ("plain": the generator's look with its own collision)
	only: ("model" | "plain")?,
}

-- W02: one prop of the asset kit (a tree, a rock, a bush...) the pieces between beginKit and endKit draw. When the
-- kit has a model for it (Data/Kit, Util/KitAssets), Util/BlueprintBuild places the model instead of those pieces and
-- keeps only their collision. `p` is the foot of the prop in building-local space, `s` the generator's scale, `lod`
-- the level that builds it (shell: server, detail: client near the camera). 2026-10-20: `x` (optional) the length in
-- studs the model is stretched to along the slot's local X (a wall piece's length, a house's front), Util/KitAssets.
-- 2026-10-31: `skirt` (optional) the depth in studs of a stone skirt under the model's foot, down to the lowest
-- ground round it (a house on a slope, Logic/TownGen/Houses).
-- 2026-12-08: a prop slot (beginProp) also keeps `ry`, the turn in degrees of the frame it was drawn in, so a model
-- with a fixed turn (a tent, a wagon, a lantern on its arm) faces the way the generator's pieces faced, and `fx`:
-- its tagged pieces (a fire, a lamp) stay as invisible anchors of their effects (Util/BlueprintBuild).
export type KitSlot = {
	key: string,
	p: { number },
	s: number,
	lod: Lod,
	x: number?,
	skirt: number?,
	ry: number?,
	fx: boolean?,
	tilt: number?, -- miasto R19: degrees about the slot's local Z (its +X end up): a ramp's paving lies on its slope
	-- miasto R21: a tree or a bush inside the city's walls: studs from its foot to the nearest building (Data/Kit `town`)
	room: number?,
	-- miasto R24: a piece of a field, laid on the ground: degrees about the slot's local X (its +Z side down) after `tilt`, the
	-- model's height and its width across the slot against the fit's scale
	roll: number?,
	high: number?,
	wide: number?,
}

export type Light = { p: { number }, color: string, range: number, brightness: number, tag: string? }

-- 2026-11-01: a point the client brings to life (a bird on a branch) in building-local space like the pieces, so it
-- follows the frame it is drawn in (a species draws in a forest tile's or a Build's frame and does not know where
-- that frame stands); the generator turns the marks of its Builds into life points in the world. `k` its kit slot
-- (dropKit leaves the mark out with the slot).
export type Mark = { kind: string, p: { number }, r: number?, k: number? }

export type Options = {
	c: string,
	m: string,
	lod: Lod?,
	col: boolean?,
	q: boolean?,
	t: number?,
	tag: string?,
	jitter: number?, -- colour jitter override (0..1), default 0.05
	fxColor: string?, -- S45: flame / glow colour of a "fire", "candle" or "lamp" piece
	shadow: boolean?, -- false = casts no shadow
	only: ("model" | "plain")?, -- miasto R23: see Piece
}

type Mat3 = { number }
type Frame = { o: { number }, r: Mat3 }

local Blueprint = {}
Blueprint.__index = Blueprint

export type Blueprint = typeof(setmetatable(
	{} :: {
		pieces: { Piece },
		lights: { Light },
		marks: { Mark },
		rng: Rng.Rng,
		frames: { Frame },
		kits: { KitSlot },
		slot: number?,
		kitDepth: number,
		shell: number,
		detail: number,
		fine: number,
		far: number,
	},
	Blueprint
))

local IDENTITY: Mat3 = { 1, 0, 0, 0, 1, 0, 0, 0, 1 }

local function mul(a: Mat3, b: Mat3): Mat3
	local out = table.create(9, 0)
	for i = 0, 2 do
		for j = 0, 2 do
			out[i * 3 + j + 1] = a[i * 3 + 1] * b[j + 1] + a[i * 3 + 2] * b[j + 4] + a[i * 3 + 3] * b[j + 7]
		end
	end
	return out
end

local function apply(r: Mat3, x: number, y: number, z: number): (number, number, number)
	return r[1] * x + r[2] * y + r[3] * z, r[4] * x + r[5] * y + r[6] * z, r[7] * x + r[8] * y + r[9] * z
end

-- Rotation matrix of CFrame.Angles(rx, ry, rz) (= Rx * Ry * Rz), angles in degrees.
function Blueprint.angles(rx: number, ry: number, rz: number): Mat3
	local a, b, c = math.rad(rx), math.rad(ry), math.rad(rz)
	local cx, sx, cy, sy, cz, sz = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
	local X = { 1, 0, 0, 0, cx, -sx, 0, sx, cx }
	local Y = { cy, 0, sy, 0, 1, 0, -sy, 0, cy }
	local Z = { cz, -sz, 0, sz, cz, 0, 0, 0, 1 }
	return mul(mul(X, Y), Z)
end

function Blueprint.new(seed: number): Blueprint
	Steps.pause() -- (every generator of Builds stops here when a paced build runs it)
	return setmetatable({
		pieces = {},
		lights = {},
		marks = {},
		rng = Rng.new(seed),
		frames = { { o = { 0, 0, 0 }, r = IDENTITY } },
		kits = {},
		slot = nil,
		kitDepth = 0,
		shell = 0,
		detail = 0,
		fine = 0,
		far = 0,
	}, Blueprint)
end

-- Enters a sub-frame: translate by (x, y, z) in the current frame, then rotate (degrees, Angles order).
function Blueprint.push(self: Blueprint, x: number, y: number, z: number, rx: number?, ry: number?, rz: number?)
	local top = self.frames[#self.frames]
	local dx, dy, dz = apply(top.r, x, y, z)
	local r = top.r
	if rx or ry or rz then
		r = mul(top.r, Blueprint.angles(rx or 0, ry or 0, rz or 0))
	end
	table.insert(self.frames, { o = { top.o[1] + dx, top.o[2] + dy, top.o[3] + dz }, r = r })
end

function Blueprint.pop(self: Blueprint)
	assert(#self.frames > 1, "Blueprint.pop: no frame to pop")
	table.remove(self.frames)
end

-- Weathered colour: random brightness/saturation drift so no two beams match exactly.
function Blueprint.jitter(self: Blueprint, hex: string, amount: number?): string
	local a = amount or 0.05
	if a <= 0 then
		return hex
	end
	local r = tonumber(string.sub(hex, 2, 3), 16) :: number
	local g = tonumber(string.sub(hex, 4, 5), 16) :: number
	local b = tonumber(string.sub(hex, 6, 7), 16) :: number
	local k = 1 + self.rng:float(-a, a)
	local warm = self.rng:float(-a, a) * 40
	local function clamp(v: number): number
		return math.clamp(math.floor(v + 0.5), 0, 255)
	end
	return string.format("#%02X%02X%02X", clamp(r * k + warm), clamp(g * k), clamp(b * k - warm * 0.5))
end

-- Adds a piece at local position (x, y, z) of the current frame with rotation (rx, ry, rz) degrees.
function Blueprint.add(
	self: Blueprint,
	shape: Shape,
	sx: number,
	sy: number,
	sz: number,
	x: number,
	y: number,
	z: number,
	rx: number,
	ry: number,
	rz: number,
	o: Options
): Piece
	Steps.pause()
	local top = self.frames[#self.frames]
	local dx, dy, dz = apply(top.r, x, y, z)
	local r = if rx == 0 and ry == 0 and rz == 0 then top.r else mul(top.r, Blueprint.angles(rx, ry, rz))
	local lod: Lod = o.lod or "detail"
	local col = if o.col ~= nil then o.col else lod == "shell"
	local piece: Piece = {
		s = shape,
		size = { math.max(sx, 0.05), math.max(sy, 0.05), math.max(sz, 0.05) },
		p = { top.o[1] + dx, top.o[2] + dy, top.o[3] + dz },
		r = r,
		c = self:jitter(o.c, o.jitter),
		m = o.m,
		lod = lod,
		col = col,
		q = if o.q ~= nil then o.q else col,
		t = o.t,
		tag = o.tag,
		fxColor = o.fxColor,
		shadow = o.shadow,
		k = self.slot,
		only = o.only,
	}
	table.insert(self.pieces, piece)
	if lod == "shell" then
		self.shell += 1
	elseif lod == "fine" then
		self.fine += 1
	elseif lod == "far" then
		self.far += 1
	else
		self.detail += 1
	end
	return piece
end

function Blueprint.box(self: Blueprint, sx: number, sy: number, sz: number, x: number, y: number, z: number, o: Options)
	return self:add("box", sx, sy, sz, x, y, z, 0, 0, 0, o)
end

-- Box rotated by (rx, ry, rz) degrees around its own centre.
function Blueprint.rbox(
	self: Blueprint,
	sx: number,
	sy: number,
	sz: number,
	x: number,
	y: number,
	z: number,
	rx: number,
	ry: number,
	rz: number,
	o: Options
)
	return self:add("box", sx, sy, sz, x, y, z, rx, ry, rz, o)
end

-- Beam between two local points: `t` studs thick, `h` (default t) tall.
function Blueprint.beam(
	self: Blueprint,
	ax: number,
	ay: number,
	az: number,
	bx: number,
	by: number,
	bz: number,
	t: number,
	o: Options,
	h: number?
): Piece?
	local dx, dy, dz = bx - ax, by - ay, bz - az
	local len = math.sqrt(dx * dx + dy * dy + dz * dz)
	if len < 0.05 then
		return nil
	end
	-- Local X of the beam runs from a to b: yaw around Y, then pitch around Z.
	local yaw = math.deg(math.atan2(-dz, dx))
	local pitch = math.deg(math.asin(math.clamp(dy / len, -1, 1)))
	return self:add("box", len, h or t, t, (ax + bx) / 2, (ay + by) / 2, (az + bz) / 2, 0, yaw, pitch, o)
end

-- W02: starts a kit slot `key` with its foot at (x, y, z) of the current frame; every piece added until endKit
-- belongs to it. Slots do not nest (a nested begin is ignored, its pieces stay in the outer slot). Uses no random
-- numbers, so a generator draws exactly the same pieces with or without slots.
function Blueprint.beginKit(
	self: Blueprint,
	key: string,
	x: number,
	y: number,
	z: number,
	s: number,
	lod: Lod,
	stretch: number?,
	skirt: number?,
	tilt: number?
)
	self.kitDepth += 1
	if self.kitDepth > 1 then
		return
	end
	local top = self.frames[#self.frames]
	local dx, dy, dz = apply(top.r, x, y, z)
	table.insert(self.kits, {
		key = key,
		p = { top.o[1] + dx, top.o[2] + dy, top.o[3] + dz },
		s = s,
		lod = lod,
		x = stretch,
		skirt = skirt,
		tilt = tilt,
	})
	self.slot = #self.kits
end

-- 2026-12-08: a kit slot for a small prop (a campfire, a barrel, a tent...): like beginKit, and it keeps the turn of
-- the current frame (`ry`) and the prop's effect pieces (`fx`). A nested begin is ignored like beginKit's.
-- `stretch`: the prop's length along the current frame's X (a bridge), as beginKit's.
function Blueprint.beginProp(
	self: Blueprint,
	key: string,
	x: number,
	y: number,
	z: number,
	s: number,
	lod: Lod,
	stretch: number?
)
	local nested = self.kitDepth > 0
	self:beginKit(key, x, y, z, s, lod, stretch)
	if nested then
		return
	end
	local r = self.frames[#self.frames].r
	local slot = self.kits[#self.kits]
	slot.ry = math.deg(math.atan2(r[3], r[1]))
	slot.fx = true
end

function Blueprint.endKit(self: Blueprint)
	self.kitDepth = math.max(0, self.kitDepth - 1)
	if self.kitDepth == 0 then
		self.slot = nil
	end
end

-- 2026-11-01: leaves out kit slot `index` and its pieces (Logic/KitSeat.prune: a rock or a tree that cannot stand on
-- its spot); the later slots move down by one.
function Blueprint.dropKit(self: Blueprint, index: number)
	local kept: { Piece } = {}
	for _, piece in self.pieces do
		local k = piece.k
		if k == index then
			if piece.lod == "shell" then
				self.shell -= 1
			elseif piece.lod == "fine" then
				self.fine -= 1
			elseif piece.lod == "far" then
				self.far -= 1
			else
				self.detail -= 1
			end
		else
			if k and k > index then
				piece.k = k - 1
			end
			table.insert(kept, piece)
		end
	end
	self.pieces = kept
	local marks: { Mark } = {}
	for _, mark in self.marks do
		local k = mark.k
		if k ~= index then
			if k and k > index then
				mark.k = k - 1
			end
			table.insert(marks, mark)
		end
	end
	self.marks = marks
	table.remove(self.kits, index)
end

-- 2026-11-01: marks a point of the current frame for the client to bring to life (`kind`: "perch" and the like,
-- `r` a radius), in the current kit slot when one is open.
function Blueprint.mark(self: Blueprint, kind: string, x: number, y: number, z: number, r: number?)
	local top = self.frames[#self.frames]
	local dx, dy, dz = apply(top.r, x, y, z)
	table.insert(self.marks, { kind = kind, p = { top.o[1] + dx, top.o[2] + dy, top.o[3] + dz }, r = r, k = self.slot })
end

-- 2026-11-01: the point on the top face of a beam (Blueprint.beam from a to b, `h` tall) `f` of the way from a to b:
-- where something sits on it (a bird on a branch). A steep beam's top is capped at 4 x h / 2 over its axis.
function Blueprint.beamTop(
	ax: number,
	ay: number,
	az: number,
	bx: number,
	by: number,
	bz: number,
	h: number,
	f: number
): (number, number, number)
	local dx, dy, dz = bx - ax, by - ay, bz - az
	local len = math.sqrt(dx * dx + dy * dy + dz * dz)
	local flat = math.sqrt(dx * dx + dz * dz)
	-- the top face is h / 2 off the axis across it: straight up that is h / 2 over the cosine of the pitch
	local up = h / 2 / math.max(if len > 0 then flat / len else 1, 0.25)
	return ax + dx * f, ay + dy * f + up, az + dz * f
end

function Blueprint.light(
	self: Blueprint,
	x: number,
	y: number,
	z: number,
	color: string,
	range: number,
	brightness: number,
	tag: string?
)
	local top = self.frames[#self.frames]
	local dx, dy, dz = apply(top.r, x, y, z)
	table.insert(self.lights, {
		p = { top.o[1] + dx, top.o[2] + dy, top.o[3] + dz },
		color = color,
		range = range,
		brightness = brightness,
		tag = tag,
	})
end

return Blueprint

--!strict
-- The frames of a trail for its review sheets: a character runs over flat ground and everything the game's client draws
-- behind it is written out as flat pieces, from the game's own data (Data/CosmeticStyles, Data/Cosmetics) and motion
-- (Logic/TrailWalk, Logic/TrailPieces); slad.py paints them. The particles obey Util/CosmeticLook.layerEmitter, a Trail keeps the points of
-- its frames as the engine does.
--   lune run tools/postac/slady/klatki.luau OUT.json TRAIL_ID MODE T0 DT COUNT [FPS] [VARIANT of warianty.luau]
-- MODE: nowy | garderoba (the bend of Vfx/PreviewTrail) | stary (the `layers` drawn until the textures are uploaded) | niska (nowy at low quality).
-- Frames at T0, T0 + DT, ... seconds of the run. Coordinates: the root's frame of the moment (x right, y up, z back).

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local CosmeticStyles = require("../../../src/shared/Data/CosmeticStyles")
local Cosmetics = require("../../../src/shared/Data/Cosmetics")
local Rng = require("../../../src/shared/Logic/Rng")
local TrailPieces = require("../../../src/shared/Logic/TrailPieces")
local TrailWalk = require("../../../src/shared/Logic/TrailWalk")

local out, id, mode = process.args[1], process.args[2], process.args[3]
local t0, step, count = tonumber(process.args[4]) or 2, tonumber(process.args[5]) or 0.1, tonumber(process.args[6]) or 1
local fps = tonumber(process.args[7]) or 60
local SPEED = if mode == "garderoba" then 7 else 16 -- studs per second (Vfx/PreviewTrail SPEED)
local SOLE = -3.223 -- the ground in the root's frame (body B)

local def = Cosmetics.get(id) :: any
local style = CosmeticStyles.list[id] :: any
local low = mode == "niska"
local walk: TrailWalk.Walk? = if mode == "stary" then nil else style.walk
if process.args[8] then
	walk = (require("./warianty") :: any)[process.args[8]](walk)
end
local layers: { any } = if walk then walk.layers else style.layers
local c1, c2 = def.color, def.color2 or def.color

type V = { number }
local pieces: { any } = {}

local function rgb(hex: string): V
	return {
		(tonumber(string.sub(hex, 2, 3), 16) :: number) / 255,
		(tonumber(string.sub(hex, 4, 5), 16) :: number) / 255,
		(tonumber(string.sub(hex, 6, 7), 16) :: number) / 255,
	}
end
local function mix(a: V, b: V, f: number): V
	return { a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f, a[3] + (b[3] - a[3]) * f }
end
-- Particles ----------------------------------------------------------------------------------------------------------
type Mote = { tint: string?, l: any, born: number, life: number, p: V, v: V, size: number, roll: number, turn: number }
local motes: { Mote } = {}
local rng = Rng.new(11)
local carry: { number } = {}

local function emit(l: any, at: V, box: V, now: number, back: V, tint: string?)
	local axis = if l.dir == "back" then back elseif l.dir == "down" then { 0, -1, 0 } else { 0, 1, 0 }
	local dir: V
	if l.dir == "any" or l.spread >= 180 then
		local c, a = rng:float(-1, 1), rng:float(0, math.pi * 2)
		local s = math.sqrt(1 - c * c)
		dir = { s * math.cos(a), c, s * math.sin(a) }
	else
		-- SpreadAngle: either way in two planes round the axis
		local a, b = math.rad(rng:float(-l.spread, l.spread)), math.rad(rng:float(-l.spread, l.spread))
		local ux, uy = math.tan(math.clamp(a, -1.4, 1.4)), math.tan(math.clamp(b, -1.4, 1.4))
		dir = if axis[2] ~= 0 then { ux, axis[2], uy } else { ux, uy, axis[3] }
		local n = math.sqrt(dir[1] ^ 2 + dir[2] ^ 2 + dir[3] ^ 2)
		dir = { dir[1] / n, dir[2] / n, dir[3] / n }
	end
	local speed = if l.even then l.speed else rng:float(l.speed * 0.5, l.speed)
	table.insert(motes, {
		tint = tint,
		l = l,
		born = now,
		life = rng:float(l.life[1], l.life[2]),
		p = {
			at[1] + rng:float(-0.5, 0.5) * box[1],
			at[2] + rng:float(-0.5, 0.5) * box[2],
			at[3] + rng:float(-0.5, 0.5) * box[3],
		},
		v = { dir[1] * speed, dir[2] * speed, dir[3] * speed },
		size = rng:float(-1, 1) * (l.vary or 0),
		roll = rng:float(0, math.pi * 2),
		turn = math.rad(l.spin or 0) * rng:float(-1, 1),
	})
end

local function fade(l: any, u: number): number
	local a, b = l.alpha[1], l.alpha[2]
	if l.flat then
		return if u < 0.15 then 1 + (a - 1) * u / 0.15 else a + (b - a) * (u - 0.15) / 0.85
	elseif u < 0.12 then
		return math.min(1, a + 0.4) + (a - math.min(1, a + 0.4)) * u / 0.12
	end
	local from = l.hold or 0.12
	return if u < from then a else a + (b - a) * (u - from) / (1 - from)
end

-- The run ------------------------------------------------------------------------------------------------------------
-- radians a second
local TURN = if mode == "garderoba" then -1.1 else 0 -- Vfx/PreviewTrail BEND
local state = if walk then TrailWalk.new(walk, 5, low) else nil
local x, z, yaw, now = 0, 0, 0, 0
local paths: { TrailPieces.Path } = {}
local ribbon = process.args[8] == "wstegi" or process.args[8] == "nisko" -- variants of bands turned to the camera
local frames = {}
local most = { particles = 0, marks = 0, sparks = 0, ties = 0, stands = 0 }
local FEET = CosmeticStyles.FEET

local function add(piece: any)
	table.insert(pieces, piece)
end

local function draw()
	pieces = {}
	-- into the root's frame of the moment (the root looks along dx, dz)
	local dx, dz = -math.sin(yaw), -math.cos(yaw)
	local rx, rz = -dz, dx
	local function rel(px: number, py: number, pz: number): V
		local ax, az = px - x, pz - z
		return { ax * rx + az * rz, py, -(ax * dx + az * dz) }
	end
	local function way(vx: number, vy: number, vz: number): V
		return { vx * rx + vz * rz, vy, -(vx * dx + vz * dz) }
	end
	local alive = 0
	for _, m in motes do
		local age = now - m.born
		if age >= m.life then
			continue
		end
		alive += 1
		local l, u = m.l, age / m.life
		local k = (l.drag or 0) * math.log(2)
		local g = if k > 0 then (1 - math.exp(-k * age)) / k else age
		local px, py, pz = m.p[1] + m.v[1] * g, m.p[2] + m.v[2] * g + l.rise * age * age / 2, m.p[3] + m.v[3] * g
		local a, b = rgb(m.tint or c1), rgb(m.tint or c2)
		add({
			k = if l.flat then "ground" else "bill",
			tex = l.texture,
			p = rel(px, py, pz),
			size = math.max(0, l.size[1] + (l.size[2] - l.size[1]) * u + m.size),
			roll = m.roll + m.turn * age,
			squash = l.squash,
			color = if l.color == 1 then a elseif l.color == 2 then b else mix(a, b, u),
			seen = 1 - fade(l, u),
			light = l.light,
			infl = l.influence or 1 - l.light,
			bright = 1,
		})
	end
	if state then
		local lying, splinters, ties, standing = 0, 0, 0, 0
		for _, piece in TrailPieces.list(state, paths, 16) do
			local a, b = piece.a, piece.b
			lying += if piece.kind == "ground" then 1 else 0
			splinters += if piece.shard then 1 else 0
			ties += if piece.kind == "line" and not piece.shard and not piece.soft then 1 else 0
			if piece.kind == "line" and a and b then
				add({
					k = "line",
					from = rel(a.x, a.y, a.z),
					to = rel(b.x, b.y, b.z),
					width = piece.width,
					soft = piece.soft,
					shard = piece.shard or piece.drawn,
					tex = piece.texture,
					tip = piece.tip,
					color = piece.color,
					seen = piece.seen,
					light = piece.light,
					infl = piece.influence or 0,
					bright = piece.bright,
				})
			else
				standing += if piece.kind == "stand" then 1 else 0
				add({
					face = piece.kind == "stand",
					rims = piece.rims,
					taper = piece.taper,
					tilt = piece.tilt,
					front = piece.front,
					over = piece.over,
					k = if piece.kind == "star" then "bill" elseif ribbon then "line" else "quad",
					tex = piece.texture,
					p = rel(piece.x, piece.y, piece.z),
					a = if a then way(a.x, a.y, a.z) else nil,
					b = if b then way(b.x, b.y, b.z) else nil,
					from = if ribbon and a then rel(piece.x - a.x / 2, piece.y - a.y / 2, piece.z - a.z / 2) else nil,
					to = if ribbon and a then rel(piece.x + a.x / 2, piece.y + a.y / 2, piece.z + a.z / 2) else nil,
					width = piece.width,
					size = piece.width,
					near = if piece.kind == "star" then TrailPieces.STAR_NEAR else 0,
					u = piece.u,
					sail = if piece.sail
						then {
							foot = rel(piece.sail.foot.x, piece.sail.foot.y, piece.sail.foot.z),
							right = way(piece.sail.right.x, piece.sail.right.y, piece.sail.right.z),
							lean = piece.sail.band.lean,
							width = piece.sail.band.width,
							high = piece.sail.band.high,
							share = piece.sail.share,
						}
						else nil,
					color = piece.color,
					seen = piece.seen,
					light = piece.light,
					infl = piece.influence or 0,
					bright = piece.bright,
				})
			end
		end
		most.marks = math.max(most.marks, lying)
		most.sparks = math.max(most.sparks, splinters)
		most.stands = math.max(most.stands, standing)
		most.ties = math.max(most.ties, ties)
	end
	most.particles = math.max(most.particles, alive)
	local foot = if state and #state.steps > 0
		then state.steps[#state.steps]
		else { side = if math.floor(now * 3.6) % 2 == 0 then 1 else -1 }
	table.insert(frames, { t = now, pieces = pieces, foot = if foot.side > 0 then "R" else "L" })
end

local wanted = 0
local dt = 1 / fps
while wanted < count do
	now += dt
	yaw += TURN * dt
	local dx, dz = -math.sin(yaw), -math.cos(yaw)
	x += dx * SPEED * dt
	z += dz * SPEED * dt
	local rx, rz = -dz, dx
	-- the hosts of the particles (Util/CosmeticLook.placeLayer: "heels")
	for i, l in layers do
		local total = (carry[i] or 0) + l.rate * (if low then 1 / 3 else 1) * dt
		local n = math.floor(total)
		carry[i] = total - n
		for _ = 1, n do
			emit(l, { x - dx * 0.3, FEET + 0.2, z - dz * 0.3 }, { 1.2, 0.2, 0.8 }, now, { -dx, 0, -dz })
		end
	end
	if state and walk then
		local came = TrailWalk.advance(state, dt, x, z, dx * SPEED, dz * SPEED, function()
			return SOLE, 0, 1, 0
		end)
		for _, burst in walk.bursts do
			for _, s in state.steps do
				local at = if burst.at == "step"
					then table.find(came, s) ~= nil
					else not s.faded and state.clock - s.born >= walk.life * TrailWalk.LAST
				if at and TrailWalk.throws(burst, s) then
					for _ = 1, if low or s.runner > 0 then math.floor(burst.count / 2) else burst.count do
						emit(
							burst.layer,
							{ s.x - s.dx * burst.back, s.y + 0.15, s.z - s.dz * burst.back },
							{ 0.9, 0.1, 0.9 },
							now,
							{ -s.dx, 0, -s.dz },
							burst.color
						)
					end
				end
			end
		end
		local hit = walk.sparks and walk.sparks.hit
		for _, s in state.sparks do
			if hit and not s.hit and state.clock - s.born >= s.first then
				s.hit = true
				local px, py, pz = TrailWalk.fly(walk.sparks :: any, s, s.first)
				emit(hit, { px, py + 0.1, pz }, { 0, 0, 0 }, now, { -dx, 0, -dz })
			end
		end
		for _, s in state.steps do
			s.faded = s.faded or state.clock - s.born >= walk.life * TrailWalk.LAST
		end
		TrailPieces.track(state, paths, x, SOLE, z, dx, dz)
	end
	if now >= t0 + wanted * step then
		wanted += 1
		draw()
	end
end

fs.writeFile(out, serde.encode("json", { id = id, mode = mode, frames = frames }))
print(
	id,
	mode,
	`most alive: {most.particles} particles, {most.marks} marks, {most.sparks} sparks, {most.ties} ties, {most.stands} stands`
)

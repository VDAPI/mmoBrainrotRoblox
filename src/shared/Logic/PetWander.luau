--!strict
-- Owner 2026-12-08 (POPRAWKI1 #13: "towarzysze sztywne"): where a pet wants to be. A pet follows its owner's side while
-- the owner moves; once the owner stands still it settles, then ambles to points of a ring around them, stops, looks
-- around and walks on (Controllers/PetController moves it and keeps it on the ground). Pure XZ maths with Logic/Rng, so
-- every rule runs in Lune; the controller passes a `valid` check (line of sight, ground, no water) for picked points.

local Rng = require("./Rng")

local PetWander = {}

export type Mode = "follow" | "walk" | "idle"

export type Tuning = {
	ringMin: number, -- studs from the owner: nearest point a stroll may end at
	ringMax: number, -- farthest one
	leash: number, -- further than this from a still owner: walk back into the ring
	settle: number, -- seconds the owner must stand still before the pet starts wandering
	idleMin: number, -- seconds a pet stands at a point
	idleMax: number,
	arrive: number, -- studs: close enough to a target
	turnMax: number, -- radians: a new point lies at most this far round the owner from the pet's own bearing
	tries: number, -- points tried before the pet just stays put a little longer
}

PetWander.TUNING = table.freeze({
	ringMin = 2.8,
	ringMax = 7,
	leash = 9,
	settle = 0.7,
	idleMin = 1.4,
	idleMax = 4.2,
	arrive = 0.35,
	turnMax = math.rad(110),
	tries = 6,
} :: Tuning)

-- D1 (2026-12-22): the room a pet `scale` times its model's size needs more than the model did, so it keeps the same gap
-- to its owner and its target as before: half of what its box (studs, at its size now) grew by.
export type Room = {
	side: number, -- across
	along: number, -- nose to tail
	up: number, -- of its height
}

function PetWander.room(width: number, height: number, length: number, scale: number): Room
	local grown = (1 - 1 / math.max(scale, 1e-3)) / 2
	return { side = width * grown, along = length * grown, up = height * grown }
end

-- The strolls' tuning of a pet with that room: the ring starts farther out by the most it reaches any way.
function PetWander.tuned(room: Room): Tuning
	local t = table.clone(PetWander.TUNING) :: Tuning
	t.ringMin = math.clamp(t.ringMin + math.max(room.side, room.along, 0), 0, t.ringMax - 1)
	return t
end

export type Brain = {
	mode: Mode,
	tx: number, -- target X (world)
	tz: number, -- target Z (world)
	wait: number, -- seconds of idling left
	still: number, -- seconds the owner has stood still
	glance: number, -- idle look offset (radians) the controller adds to the facing; 0 = towards the owner
	rng: Rng.Rng,
}

function PetWander.new(seed: number?): Brain
	return {
		mode = "follow",
		tx = 0,
		tz = 0,
		wait = 0,
		still = 0,
		glance = 0,
		rng = Rng.new(seed),
	}
end

local function dist(ax: number, az: number, bx: number, bz: number): number
	local dx, dz = ax - bx, az - bz
	return math.sqrt(dx * dx + dz * dz)
end

-- A point of the ring around the owner, near the pet's own bearing (strolls go round the owner, never through them).
-- Area-uniform radius. Nil when `valid` refused every try.
function PetWander.pick(
	brain: Brain,
	petX: number,
	petZ: number,
	ownerX: number,
	ownerZ: number,
	valid: ((x: number, z: number) -> boolean)?,
	tuning: Tuning?
): (number?, number?)
	local t = tuning or PetWander.TUNING
	local rng = brain.rng
	local bearing = math.atan2(petZ - ownerZ, petX - ownerX)
	if dist(petX, petZ, ownerX, ownerZ) < 0.05 then
		bearing = rng:float(-math.pi, math.pi)
	end
	local min2, max2 = t.ringMin * t.ringMin, t.ringMax * t.ringMax
	for _ = 1, t.tries do
		local angle = bearing + rng:float(-t.turnMax, t.turnMax)
		local radius = math.sqrt(rng:float(min2, max2))
		local x, z = ownerX + math.cos(angle) * radius, ownerZ + math.sin(angle) * radius
		-- a stroll of at least a body length, so the pet visibly goes somewhere
		if dist(x, z, petX, petZ) >= 1.5 and (valid == nil or valid(x, z)) then
			return x, z
		end
	end
	return nil, nil
end

-- One step of the pet's mind. `moving`: the owner walks (or rides); followX/Z: the spot at the owner's side the pet
-- trots to then. Returns the mode, which tells the controller how fast to go; brain.tx/tz hold the target.
function PetWander.think(
	brain: Brain,
	dt: number,
	petX: number,
	petZ: number,
	ownerX: number,
	ownerZ: number,
	moving: boolean,
	followX: number,
	followZ: number,
	valid: ((x: number, z: number) -> boolean)?,
	tuning: Tuning?
): Mode
	local t = tuning or PetWander.TUNING
	local rng = brain.rng
	if moving then
		brain.still = 0
		brain.mode = "follow"
		brain.tx, brain.tz = followX, followZ
		brain.glance = 0
		return "follow"
	end
	brain.still += dt
	local fromOwner = dist(petX, petZ, ownerX, ownerZ)
	if brain.mode == "follow" then
		-- the owner has just stopped: finish the trot to their side, then stand a moment
		brain.tx, brain.tz = followX, followZ
		if brain.still >= t.settle and dist(petX, petZ, followX, followZ) <= t.arrive * 2 then
			brain.mode = "idle"
			brain.wait = rng:float(t.idleMin * 0.5, t.idleMax * 0.6)
			brain.glance = 0
		end
		return brain.mode
	end
	if brain.mode == "walk" then
		if dist(brain.tx, brain.tz, ownerX, ownerZ) > t.leash then
			-- the owner shuffled away from the point: pick again (or come back to their side)
			local x, z = PetWander.pick(brain, petX, petZ, ownerX, ownerZ, valid, t)
			brain.tx, brain.tz = x or followX, z or followZ
		end
		if dist(petX, petZ, brain.tx, brain.tz) <= t.arrive then
			brain.mode = "idle"
			brain.wait = rng:float(t.idleMin, t.idleMax)
			-- look at the owner half of the time, else glance somewhere aside
			brain.glance = if rng:next() < 0.5 then 0 else rng:float(-1.1, 1.1)
		end
		return brain.mode
	end
	-- idle
	brain.wait -= dt
	if fromOwner > t.leash or brain.wait <= 0 then
		local x, z = PetWander.pick(brain, petX, petZ, ownerX, ownerZ, valid, t)
		if x and z then
			brain.mode = "walk"
			brain.tx, brain.tz = x, z
		elseif fromOwner > t.leash then
			brain.mode = "walk"
			brain.tx, brain.tz = followX, followZ
		else
			brain.wait = rng:float(0.6, 1.4) -- nowhere to go just now: stay and try again soon
		end
	end
	return brain.mode
end

return PetWander

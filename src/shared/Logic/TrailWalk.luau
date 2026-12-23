--!strict
-- The trails with a shape of their own (Data/CosmeticStyles `walk`, 2026-12-23): what a running character leaves behind.
-- Pure: the one source behind the world (Vfx/TrailFx), the wardrobe's preview (Vfx/PreviewTrail) and the review renders
-- (tools/postac/slady), so the three never drift apart. World coordinates in studs, `clock` in seconds.
--
-- What a trail is made of:
--   marks     a picture laid on the ground at every step, left foot and right foot in turn (a paw, a struck spark)
--   sparks    bright splinters thrown out by a step; they fall, bounce once off the ground and go out as they land again
--   links     a line from one step's star to the next, with a low veil of light standing on it (a constellation)
--   curtains  bands of light standing behind the calves, waving from side to side; the wave stays where it was drawn, for
--             it goes by the way run, not by the time
-- Everything of it is a list of flat pieces (Logic/TrailPieces) for the preview and the renders; the world draws the same
-- numbers with Beams, Trails and small parts.
-- Particles (dust, motes, stars, flakes) are ordinary layers of Data/CosmeticStyles: `layers` all the time, `bursts` at a
-- step or as its mark goes out.

local Rng = require("./Rng")

local TrailWalk = {}

-- A picture on the ground. Its life is the step's (Walk.life); `fade` = the share of it at which it starts to go out.
export type Mark = {
	texture: string,
	size: number, -- studs across the run
	long: number?, -- how much longer it is along the run (from the player's camera the ground is seen aslant)
	pop: number, -- how many times bigger it lands (it settles within SETTLE seconds)
	colors: { string }, -- over its life
	alpha: number, -- transparency while it is whole
	light: number, -- LightEmission
	fade: number,
	lift: number, -- studs over the ground
	flash: number?, -- how much brighter it lands (Beam.Brightness)
	soft: boolean?, -- left out at low quality
	every: number?, -- only every so many steps
}

export type Sparks = {
	count: number,
	low: number, -- at low quality
	up: { number }, -- studs per second, the least and the most
	side: number, -- to either side at most
	back: { number }, -- against the run
	gravity: number,
	bounce: number, -- share of the speed upwards kept by the bounce
	keep: number, -- share of the speed along the ground kept by it
	size: { number }, -- thickness, length (studs)
	colors: { string }, -- over its life: the splinter
	tail: { life: number, width: number, color: string, alpha: number },
	hit: any?, -- the layer of the flash where one bounces
}

export type Links = {
	out: number, -- studs from the foot outwards where its star hangs
	wander: number, -- how far it strays from there
	high: number, -- studs over the ground
	line: { width: number, color: string, alpha: number },
	veil: { texture: string, height: number, tile: number, color: string, alpha: number, light: number, bright: number }?,
	draw: number, -- seconds the line takes to reach the new star
	branch: number, -- every so many steps one more star hangs aside, tied to that one (0 = never)
	star: { size: number, glow: number, color: string, glowColor: string }, -- studs
	reach: number, -- studs between two stars at most: further apart they are not tied
}

export type Curtain = {
	side: number, -- studs to the right of the character's middle
	low: number, -- its hem over the ground
	height: number,
	behind: number, -- studs behind the character's middle where it begins
	sway: number, -- studs either way
	wave: number, -- studs of a whole wave along the run
	phase: number, -- of the wave (0..1)
	texture: string,
	tile: number, -- studs of its picture along the run
	colors: { string }, -- over its length
	alpha: number,
	light: number,
	life: number, -- seconds
	soft: boolean?,
}

-- Unseen runners beside the character: only their prints show. Each joins after so many steps of an unbroken run.
export type Runner = {
	side: number, -- studs to the right
	back: number, -- studs behind the character's own step
	after: number, -- steps
	size: number, -- share of the marks' size
	seen: number, -- share of how much of them is seen
}

export type Walk = {
	needs: { string }, -- textures (Data/VfxTextures): until all are uploaded the style's old `layers` are drawn
	life: number, -- seconds a step lasts
	side: number, -- studs of a foot from the middle
	layers: { any }, -- CosmeticStyles.Layer
	bursts: { { layer: any, count: number, at: string } }, -- at: "step" | "fade"
	marks: { Mark },
	sparks: Sparks?,
	links: Links?,
	curtains: { Curtain },
	pack: { Runner },
}

export type Step = {
	n: number, -- counted from the start of the run
	side: number, -- -1 left, 1 right
	born: number,
	x: number, -- on the ground
	y: number,
	z: number,
	nx: number, -- the ground's normal
	ny: number,
	nz: number,
	dx: number, -- the way of the run, flat
	dz: number,
	star: { x: number, y: number, z: number }?,
	branch: { x: number, y: number, z: number }?,
	tied: Step?, -- the step before it, when near enough
	faded: boolean, -- its "fade" bursts are out
	runner: number, -- 0 the character, else the place in `pack` of the one beside that left it
	size: number, -- its marks' share of their size
	seen: number,
}

export type Spark = {
	born: number,
	x: number,
	y: number,
	z: number,
	vx: number,
	vy: number,
	vz: number,
	first: number, -- seconds of the first hop and of both
	life: number,
	hit: boolean, -- it has bounced
	slopeX: number, -- the ground's rise per stud
	slopeZ: number,
}

export type State = {
	spec: Walk,
	rng: Rng.Rng,
	clock: number,
	run: number, -- studs run since the start (the curtains' wave)
	due: number, -- studs since the last step
	n: number, -- steps of this run
	idle: number, -- seconds it has stood
	low: boolean,
	steps: { Step },
	last: Step?, -- the character's own last one
	sparks: { Spark },
}

-- The ground under x, z: its height and normal; nil where there is none in reach (a jump, water).
export type Ground = (x: number, z: number) -> (number?, number?, number?, number?)

TrailWalk.RUN_SPEED = 3 -- studs per second (Data/CosmeticStyles.RUN_SPEED)
TrailWalk.SETTLE = 0.14 -- seconds a mark takes to come down to its size
TrailWalk.LAST = 0.6 -- share of a step's life at which its "fade" bursts go up
TrailWalk.REST = 0.6 -- seconds of standing after which a run is a new one
TrailWalk.STEEP = 0.5 -- the ground's normal under this: a wall, no marks
local STRIDE = { 0.6, 0.235, 2.4, 9 } -- a step's length: at no speed, more per stud a second, the shortest, the longest
local FLARE = 0.07 -- seconds a splinter flares round its bounce
local TAU = math.pi * 2

local function clamp01(v: number): number
	return math.clamp(v, 0, 1)
end

local function smooth(v: number): number
	local u = clamp01(v)
	return u * u * (3 - 2 * u)
end

-- Studs from one step to the next at `speed`.
function TrailWalk.stride(speed: number): number
	return math.clamp(STRIDE[1] + STRIDE[2] * speed, STRIDE[3], STRIDE[4])
end

function TrailWalk.new(spec: Walk, seed: number, low: boolean?): State
	return {
		spec = spec,
		rng = Rng.new(seed),
		clock = 0,
		run = 0,
		due = math.huge, -- the first step comes at once
		n = 0,
		idle = 0,
		low = low == true,
		steps = {},
		last = nil,
		sparks = {},
	}
end

-- Forgets the last star, so that nothing is drawn across a teleport.
function TrailWalk.cut(state: State)
	state.due = math.huge
	state.steps = {}
	state.last = nil
	state.sparks = {}
end

local function throw(state: State, spec: Sparks, at: Step)
	local rng = state.rng
	local slopeX, slopeZ = -at.nx / at.ny, -at.nz / at.ny
	for i = 1, if state.low then spec.low else spec.count do
		local up = rng:float(spec.up[1], spec.up[2])
		-- evenly over the fan, so no two fly together; the outer foot's side gets more of them
		local count = if state.low then spec.low else spec.count
		local across = spec.side * ((i - 0.5 + rng:float(-0.35, 0.35)) / count * 2 - 1 + 0.25 * at.side)
		local back = rng:float(spec.back[1], spec.back[2])
		local vx, vz = -at.dz * across - at.dx * back, at.dx * across - at.dz * back
		local first = 2 * up / spec.gravity
		table.insert(state.sparks, {
			born = at.born,
			x = at.x,
			y = at.y,
			z = at.z,
			vx = vx,
			vy = up,
			vz = vz,
			first = first,
			life = first * (1 + spec.bounce),
			hit = false,
			slopeX = slopeX,
			slopeZ = slopeZ,
		})
	end
end

local function hang(state: State, spec: Links, at: Step, before: Step?)
	local rng = state.rng
	local out = at.side * spec.out + rng:float(-spec.wander, spec.wander)
	local along = rng:float(-spec.wander, spec.wander)
	local high = spec.high * rng:float(0.8, 1.2)
	-- the right of the run is (-dz, dx)
	at.star = {
		x = at.x - at.dz * out + at.dx * along,
		y = at.y + high,
		z = at.z + at.dx * out + at.dz * along,
	}
	if before and before.star then
		local a, b = before.star :: any, at.star :: any
		local far = math.sqrt((a.x - b.x) ^ 2 + (a.y - b.y) ^ 2 + (a.z - b.z) ^ 2)
		at.tied = if far <= spec.reach then before else nil
	end
	if spec.branch > 0 and at.n % spec.branch == 0 then
		local aside = out + at.side * rng:float(0.8, 1.2)
		local on = along + rng:float(0.5, 1.1)
		at.branch = {
			x = at.x - at.dz * aside + at.dx * on,
			y = at.y + high * 0.7,
			z = at.z + at.dx * aside + at.dz * on,
		}
	end
end

-- A foot coming down at x, z; nil where there is no ground for it.
local function plant(state: State, x: number, z: number, side: number, dx: number, dz: number, ground: Ground): Step?
	local y, nx, ny, nz = ground(x, z)
	if not y or not ny or ny < TrailWalk.STEEP then
		return nil
	end
	local step: Step = {
		n = state.n,
		side = side,
		born = state.clock,
		x = x,
		y = y,
		z = z,
		nx = nx or 0,
		ny = ny,
		nz = nz or 0,
		dx = dx,
		dz = dz,
		star = nil,
		branch = nil,
		tied = nil,
		faded = false,
		runner = 0,
		size = 1,
		seen = 1,
	}
	table.insert(state.steps, step)
	return step
end

-- One frame of a character at x, z moving with vx, vz (studs per second, the world's axes). Returns the steps that came
-- down in it: the character's own first.
function TrailWalk.advance(
	state: State,
	dt: number,
	x: number,
	z: number,
	vx: number,
	vz: number,
	ground: Ground
): { Step }
	local spec = state.spec
	state.clock += dt
	local now = state.clock
	for i = #state.steps, 1, -1 do
		if now - state.steps[i].born >= spec.life then
			table.remove(state.steps, i)
		end
	end
	for i = #state.sparks, 1, -1 do
		local tail = if spec.sparks then spec.sparks.tail.life else 0 -- its tail runs out after it
		if now - state.sparks[i].born >= state.sparks[i].life + tail then
			table.remove(state.sparks, i)
		end
	end
	local speed = math.sqrt(vx * vx + vz * vz)
	if speed <= TrailWalk.RUN_SPEED then
		state.idle += dt
		if state.idle > TrailWalk.REST then
			state.n = 0
			state.due = math.huge
			state.last = nil
		end
		return {}
	end
	state.idle = 0
	state.run += speed * dt
	state.due += speed * dt
	if state.due < TrailWalk.stride(speed) then
		return {}
	end
	state.due = 0
	state.n += 1
	local dx, dz = vx / speed, vz / speed
	local side = if state.n % 2 == 0 then 1 else -1
	local came: { Step } = {}
	local own = plant(state, x - dz * side * spec.side, z + dx * side * spec.side, side, dx, dz, ground)
	if own then
		table.insert(came, own)
		if spec.links then
			hang(state, spec.links, own, state.last)
		end
		if spec.sparks then
			throw(state, spec.sparks, own)
		end
	end
	state.last = own
	for i, runner in (if state.low then {} else spec.pack) :: { Runner } do
		if state.n > runner.after then
			-- out of step with the character and with each other
			local foot = if i % 2 == 0 then side else -side
			local across = runner.side + foot * spec.side * runner.size + state.rng:float(-0.15, 0.15)
			local back = runner.back + state.rng:float(-0.3, 0.3)
			local step = plant(state, x - dz * across - dx * back, z + dx * across - dz * back, foot, dx, dz, ground)
			if step then
				step.runner, step.size, step.seen = i, runner.size, runner.seen
				table.insert(came, step)
			end
		end
	end
	return came
end

-- A mark of a step `age` seconds old: its size in studs, how much of it is seen (0..1) and how bright it is.
function TrailWalk.mark(mark: Mark, life: number, age: number): (number, number, number)
	local u = age / life
	local down = 1 - smooth(age / TrailWalk.SETTLE)
	local seen = (1 - mark.alpha) * (1 - smooth((u - mark.fade) / (1 - mark.fade))) * smooth(age / 0.04)
	return mark.size * (1 + (mark.pop - 1) * down), seen, 1 + ((mark.flash or 1) - 1) * (1 - smooth(age / 0.35))
end

-- The place in a list of colours spread evenly over a life, at `u` (0..1): the two round it and the share of the second.
function TrailWalk.tint(count: number, u: number): (number, number, number)
	local at = clamp01(u) * (count - 1)
	local i = math.min(math.floor(at), math.max(0, count - 2))
	return i + 1, math.min(count, i + 2), at - i
end

-- A splinter `age` seconds old: where it is, its speed, how much of it is seen and its flare (1 = none).
function TrailWalk.fly(
	spec: Sparks,
	spark: Spark,
	age: number
): (number, number, number, number, number, number, number, number)
	local live = math.min(age, spark.life)
	local t, vy, keep = live, spark.vy, 1
	local flat = live
	if live > spark.first then
		t, vy, keep = live - spark.first, spark.vy * spec.bounce, spec.keep
		flat = spark.first + t * keep
	end
	local x, z = spark.vx * flat, spark.vz * flat
	local high = math.max(0, vy * t - spec.gravity * t * t / 2)
	local near = 1 - math.min(1, math.abs(age - spark.first) / FLARE)
	local left = 1 - smooth((age / spark.life - 0.72) / 0.28)
	return spark.x + x,
		spark.y + 0.08 + high + x * spark.slopeX + z * spark.slopeZ,
		spark.z + z,
		spark.vx * keep,
		vy - spec.gravity * t,
		spark.vz * keep,
		left,
		1 + 0.7 * near
end

-- A tie `age` seconds after its newer star came, the older one `old` seconds: how far it is drawn (0..1) and how much of
-- it is seen (it goes out with the older star).
function TrailWalk.tie(spec: Links, life: number, age: number, old: number): (number, number)
	return smooth(age / spec.draw), (1 - smooth((old / life - 0.5) / 0.5))
end

-- A star `age` seconds old: its size share and how much of it is seen: it flares as it comes and twinkles.
function TrailWalk.star(life: number, age: number): (number, number)
	local come = 1 + 0.7 * (1 - smooth(age / 0.3))
	local twinkle = 1 + 0.12 * math.sin(TAU * age * 2)
	return come * twinkle, smooth(age / 0.05) * (1 - smooth((age / life - 0.6) / 0.4))
end

-- How far to the right a curtain stands where the character had run `run` studs.
function TrailWalk.sway(curtain: Curtain, run: number): number
	local a = TAU * (run / curtain.wave + curtain.phase)
	return curtain.side + curtain.sway * (0.8 * math.sin(a) + 0.2 * math.sin(2.7 * a + 1.3))
end

-- A curtain `u` of its life old (0 = at the character): the share of its height and how much of it is seen. It opens
-- from nothing behind the calves and sinks as it goes out.
function TrailWalk.fold(curtain: Curtain, u: number): (number, number)
	local open = smooth(u / 0.16)
	return (0.35 + 0.65 * open) * (1 - 0.45 * smooth((u - 0.5) / 0.5)),
		(1 - curtain.alpha) * smooth(u / 0.1) * (1 - smooth((u - 0.35) / 0.65))
end

return TrailWalk

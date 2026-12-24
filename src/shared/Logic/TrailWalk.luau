--!strict
-- The trails with a shape of their own (Data/CosmeticStyles `walk`, 2026-12-23): what a running character leaves behind.
-- Pure: the one source behind the world (Vfx/TrailFx), the wardrobe's preview (Vfx/PreviewTrail) and the review renders
-- (tools/postac/slady), so the three never drift apart. World coordinates in studs, `clock` in seconds.
--
-- What a trail is made of:
--   marks     a picture laid on the ground at every step, left foot and right foot in turn (a paw, a struck spark)
--   sparks    bright splinters thrown out by a step; they fall, bounce once off the ground and go out as they land again
--   links     a line from one step's star to the next, with a low veil of light standing on it (a constellation)
--   stands    a picture that grows out of the ground at a step (a wave of snow, flowers, a shade) and sinks or drifts away
--   bands     a strip of ground from one step to the next (blown snow, melt water, mist): it joins the steps into one trail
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
	gone: number?, -- the share of its life at which it is out (1): what lies under it shows after that
	lift: number, -- studs over the ground
	flash: number?, -- how much brighter it lands (Beam.Brightness)
	soft: boolean?, -- left out at low quality
	settle: number?, -- seconds it takes to its size (SETTLE); with a `pop` under 1 it spreads
	spin: number?, -- degrees it turns over its life, outwards
	wake: number?, -- the share of its life at which it starts to show (0)
	influence: number?, -- LightInfluence: how much darker it is by night
}

-- A strip of ground from the middle of one step to the next, its picture once along it; each end goes out with its own
-- step. It thins out by the steps (`ends`), where a mark lies: the two may be drawn in either order.
export type Band = {
	texture: string,
	width: number,
	colors: { string }, -- over a step's life
	alpha: number,
	light: number,
	fade: number,
	lift: number,
	draw: number, -- seconds it takes to reach the new step
	-- it goes on past the new step for this share of the way and goes out over it, while the next one comes up there: the two
	-- show the same place of the picture, so no gap and no seam lies between them
	ends: number,
	edge: number, -- studs over which its end goes out to nothing while it is on its way
	tip: number, -- share of its width it has at that end until it has come
	influence: number?, -- LightInfluence
	tile: number?, -- steps one picture spans (1): it runs on from strip to strip
	soft: boolean?, -- left out at low quality
	flow: number?, -- pictures a second that run backwards along it: every strip shows the same wind (0)
}

-- A picture that grows out of the ground and turns about its own height to the camera.
export type Stand = {
	texture: string,
	width: number,
	height: number,
	out: number, -- studs from the foot outwards where its middle stands
	back: number, -- studs behind the foot
	across: boolean?, -- it stands on the other side of the run than the foot
	inwards: boolean?, -- its picture looks towards the run, not away from it
	every: number, -- only every so many steps ...
	first: number, -- ... of which this one (0 .. every - 1)
	at: { number }?, -- ... or of which these, instead of `first`
	delay: number, -- seconds after the step
	grow: number, -- seconds it takes to come up
	over: number, -- how far it comes up over its height first (share)
	sink: number, -- share of its height it loses as it goes out
	rise: number, -- studs it drifts upwards over its life
	follow: number, -- studs it glides after the runner over its life
	sway: number, -- studs from side to side
	colors: { string }, -- over its life
	alpha: number,
	light: number,
	fade: number, -- share of its life at which it starts to go out
	gone: number?, -- the share at which it is out (1)
	-- it is a gust that lies in the wind: its foot goes outwards and so many degrees backwards over the ground, its picture
	-- from its root to its tip, and it only leans up to the camera; without one it turns to it about its own height
	sweep: number?,
	stray: number?, -- degrees one gust may lie from that way, either way
	stretch: number?, -- how much longer the wind draws it over its life (share)
	slump: number?, -- share of its height it loses from its highest moment to its end
	-- shares of its life between which it goes to pieces from its tip to its root (TrailWalk.torn)
	tear: { number }?,
	vary: number?, -- how much two of them differ in height (share, either way)
	uneven: number?, -- ... and in length, on its own; without it a higher one is as much longer
	tilt: number?, -- degrees one may lean to either side
	influence: number?, -- LightInfluence
	soft: boolean?, -- left out at low quality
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
	texture: string, -- the splinter, +U = the way it flies
	size: { number }, -- thickness of its picture, length (studs)
	colors: { string }, -- over its life
	tail: { life: number, width: number, color: string, alpha: number }, -- it narrows to nothing and goes out with it
	hit: any?, -- the layer of the flash where one bounces
}

export type Links = {
	out: number, -- studs from the foot outwards where its star hangs
	wander: number, -- how far it strays from there
	high: number, -- studs over the ground
	line: { texture: string, width: number, color: string, alpha: number, light: number },
	veil: { texture: string, height: number, tile: number, color: string, alpha: number, light: number, bright: number }?,
	draw: number, -- seconds the line takes to reach the new star
	branch: number, -- every so many steps one more star hangs aside, tied to that one (0 = never)
	star: { size: number, glow: number, color: string, glowColor: string }, -- studs
	sizes: { number }, -- shares of that size, in turn: no two stars side by side are alike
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
	clear: number, -- share of its length by the calves that is not seen
	soft: boolean?,
}

-- Unseen runners beside the character: only their prints show. Each joins after so many steps of an unbroken run.
export type Runner = {
	side: number, -- studs to the right
	back: number, -- studs behind the character's own step
	after: number, -- steps
	size: number, -- share of the marks' size
	seen: number, -- share of how much of them is seen
	dull: number, -- share of their brightness: their bright rims do not outshine the character's own
}

-- Particles thrown up at once by a step.
export type Burst = {
	layer: any, -- CosmeticStyles.Layer
	count: number,
	at: string, -- "step" | "fade" (as its marks start to go out)
	back: number, -- studs behind the foot
	every: number?, -- only every so many steps (1) ...
	first: number?, -- ... of which this one (0)
	color: string?, -- instead of the trail's own colours
	after: number?, -- a "step" one: seconds after the step
	-- to the side of the foot: it starts so many studs outwards and so many over the ground, and a layer with `dir` "back"
	-- flies outwards
	out: number?,
	high: number?,
	sweep: number?, -- one to the side: so many degrees backwards, as a stand's
}

export type Walk = {
	needs: { string }, -- textures (Data/VfxTextures): until all are uploaded the style's old `layers` are drawn
	life: number, -- seconds a step lasts
	side: number, -- studs of a foot from the middle
	layers: { any }, -- CosmeticStyles.Layer
	bursts: { Burst },
	-- how much a step may turn (degrees) and differ in size (share), either way; with a `least` it is turned so much from the
	-- step before it, one way or the other
	loose: { turn: number, size: number, least: number? }?,
	marks: { Mark },
	bands: { Band },
	stands: { Stand },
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
	before: Step?, -- the same for a band
	faded: boolean, -- its "fade" bursts are out
	runner: number, -- 0 the character, else the place in `pack` of the one beside that left it
	size: number, -- its marks' share of their size
	seen: number,
	dull: number,
	turn: number, -- radians its marks are turned from the run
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
	turned: number, -- radians, of the last step (`loose.least`)
	sparks: { Spark },
}

-- The ground under x, z: its height and normal; nil where there is none in reach (a jump, water).
export type Ground = (x: number, z: number) -> (number?, number?, number?, number?)

TrailWalk.RUN_SPEED = 3 -- studs per second (Data/CosmeticStyles.RUN_SPEED)
TrailWalk.SETTLE = 0.14 -- seconds a mark takes to come down to its size
TrailWalk.LAST = 0.6 -- share of a step's life at which its "fade" bursts go up
TrailWalk.REST = 0.6 -- seconds of standing after which a run is a new one
TrailWalk.BAND = 12 -- studs between two steps at most for a band
TrailWalk.TORN = 0.45 -- share of a stand's length that is going to pieces at once (`tear`)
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
		turned = 0,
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
	local count = if state.low then spec.low else spec.count
	-- out over the whole ring, each its own way, so far from the others that no two ever fly side by side
	local from = rng:float(0, 1)
	for i = 1, count do
		local up = rng:float(spec.up[1], spec.up[2])
		local way = TAU * (from + (i + rng:float(-0.22, 0.22)) / count)
		local hard = rng:float(0.7, 1)
		local across = spec.side * hard * (math.cos(way) + 0.15 * at.side)
		local back = (spec.back[1] + spec.back[2]) / 2 + (spec.back[2] - spec.back[1]) / 2 * hard * math.sin(way)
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
		before = nil,
		faded = false,
		runner = 0,
		size = 1,
		seen = 1,
		dull = 1,
		turn = 0,
	}
	local loose = state.spec.loose
	if loose then
		if loose.least then
			local by = state.rng:float(loose.least, loose.turn)
			state.turned = (state.turned + math.rad(if state.rng:float(0, 1) < 0.5 then -by else by)) % TAU
			step.turn = state.turned
		else
			step.turn = math.rad(state.rng:float(-loose.turn, loose.turn))
		end
		step.size = 1 + state.rng:float(-loose.size, loose.size)
	end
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
		local old = state.steps[i]
		if now - old.born >= spec.life then
			old.tied, old.before = nil, nil -- else every step of a long run hangs on to the one before it
			table.remove(state.steps, i)
		end
	end
	for i = #state.sparks, 1, -1 do
		if now - state.sparks[i].born >= state.sparks[i].life then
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
		local before = state.last
		if #spec.bands > 0 and before and now - before.born < spec.life then
			local far = math.sqrt((own.x - before.x) ^ 2 + (own.y - before.y) ^ 2 + (own.z - before.z) ^ 2)
			own.before = if far <= TrailWalk.BAND then before else nil
		end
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
				step.runner, step.seen, step.dull = i, runner.seen, runner.dull
				step.size *= runner.size
				table.insert(came, step)
			end
		end
	end
	return came
end

-- A mark of a step `age` seconds old: its size in studs, how much of it is seen (0..1) and how bright it is.
function TrailWalk.mark(mark: Mark, life: number, age: number): (number, number, number)
	local u = age / life
	local down = 1 - smooth(age / (mark.settle or TrailWalk.SETTLE))
	local seen = (1 - mark.alpha) * (1 - smooth((u - mark.fade) / ((mark.gone or 1) - mark.fade)))
	seen *= if mark.wake then smooth((u - mark.wake) / 0.12) else smooth(age / 0.04)
	return mark.size * (1 + (mark.pop - 1) * down), seen, 1 + ((mark.flash or 1) - 1) * (1 - smooth(age / 0.35))
end

-- How much of a band is seen at the end of a step `age` seconds old.
function TrailWalk.lies(band: Band, life: number, age: number): number
	return (1 - band.alpha) * smooth(age / 0.1) * (1 - smooth((age / life - band.fade) / (1 - band.fade)))
end

-- The middle of the run at a step, on the ground of its foot.
function TrailWalk.middle(spec: Walk, step: Step): (number, number, number)
	local off = -step.side * spec.side
	local ox, oz = -step.dz * off, step.dx * off
	return step.x + ox, step.y - (step.nx * ox + step.nz * oz) / step.ny, step.z + oz
end

-- A band on its way to a step `age` seconds old: how far it has come (0..1), how much of all of it is seen and the share of
-- its width at its new end. A band is wider than it is long at first: seen whole it would be a bar across the run, so it
-- comes up only as it gets its length and opens to its width after that.
function TrailWalk.reach(band: Band, age: number): (number, number, number)
	local reach = smooth(age / band.draw)
	return reach,
		smooth((reach - 0.12) / 0.5),
		band.tip + (1 - band.tip) * smooth((age - 0.6 * band.draw) / (0.9 * band.draw))
end

-- Where in its picture (pictures along U) a strip to `step` begins at `clock`.
function TrailWalk.start(band: Band, step: Step, clock: number): number
	return clock * (band.flow or 0) + (step.n - 1) / (band.tile or 1)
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
	local left = 1 - smooth((age / spark.life - 0.62) / 0.38)
	return spark.x + x,
		spark.y + 0.08 + high + x * spark.slopeX + z * spark.slopeZ,
		spark.z + z,
		spark.vx * keep,
		vy - spec.gravity * t,
		spark.vz * keep,
		left,
		1 + 0.3 * near
end

-- A number of a step's own (-1..1), another for every `k`; neighbours are far apart.
function TrailWalk.whim(step: Step, k: number): number
	return (step.n * 0.61803399 + k * 0.37) % 1 * 2 - 1
end

-- The share of a star's size, of the step's own or of the one aside.
function TrailWalk.sized(links: Links, step: Step, aside: boolean): number
	return links.sizes[(step.n + if aside then 1 else 0) % #links.sizes + 1]
end

-- What is a stand's own at a step: the share of its height, the radians it leans and the share of its length.
function TrailWalk.built(stand: Stand, step: Step): (number, number, number)
	local size = step.size * (1 + (stand.vary or 0) * TrailWalk.whim(step, 1))
	return size,
		math.rad((stand.tilt or 0) * TrailWalk.whim(step, 2)),
		if stand.uneven then step.size * (1 + stand.uneven * TrailWalk.whim(step, 5)) else size
end

-- Whether `step` throws up `burst`.
function TrailWalk.throws(burst: Burst, step: Step): boolean
	return step.n % (burst.every or 1) == (burst.first or 0)
end

-- Whether a "step" burst goes up in the frame that made its step `age` seconds old, `dt` seconds long.
function TrailWalk.due(burst: Burst, age: number, dt: number): boolean
	local after = (burst.after or 0) - 1e-6 -- between two frames: never twice
	return burst.at == "step" and age >= after and age - dt < after
end

-- Where a burst starts, and the flat way its host looks: along the run, or for one to the side against the way it flies.
function TrailWalk.throwAt(burst: Burst, step: Step): (number, number, number, number, number)
	local out = burst.out
	local x, y, z = step.x - step.dx * burst.back, step.y + (burst.high or 0.15), step.z - step.dz * burst.back
	if not out then
		return x, y, z, step.dx, step.dz
	end
	local rx, rz = TrailWalk.swept(step, step.side, burst.sweep)
	return x + rx * out, y, z + rz * out, -rx, -rz
end

-- The flat way outwards at a step, to the right (1) or the left (-1) of the run, `sweep` degrees backwards.
function TrailWalk.swept(step: Step, side: number, sweep: number?): (number, number)
	local rx, rz = -step.dz * side, step.dx * side
	if not sweep then
		return rx, rz
	end
	local c, s = math.cos(math.rad(sweep)), math.sin(math.rad(sweep))
	return rx * c - step.dx * s, rz * c - step.dz * s
end

-- Whether `step` leaves `stand`.
function TrailWalk.stands(stand: Stand, step: Step, low: boolean): boolean
	local at, on = stand.at, step.n % stand.every
	return step.runner == 0
		and (if at then table.find(at, on) ~= nil else on == stand.first)
		and not (stand.soft and low)
end

-- A stand `age` seconds after its step: its height and width as shares of the full ones, how much of it is seen and how
-- high it floats.
function TrailWalk.stand(stand: Stand, life: number, age: number): (number, number, number, number)
	local t = age - stand.delay
	if t <= 0 then
		return 0, 0, 0, 0
	end
	local u = t / (life - stand.delay)
	local up = clamp01(t / stand.grow)
	-- up past its height, then back to it
	local tall = smooth(up) * (1 + stand.over * math.sin(math.pi * clamp01(t / stand.grow - 0.45)))
	local gone = smooth((u - stand.fade) / ((stand.gone or 1) - stand.fade))
	local since = clamp01((t - stand.grow) / (life - stand.delay - stand.grow)) -- since it was up
	return tall * (1 - stand.sink * gone) * (1 - (stand.slump or 0) * smooth(since)),
		(0.35 + 0.65 * smooth(up)) -- it grows whole, not out of a flat streak
			* (1 + (stand.stretch or 0) * since * (2 - since)),
		(1 - stand.alpha) * smooth((up - 0.3) * 2) * (1 - gone),
		stand.rise * u * u
end

-- How far from its root (share of its length) a stand is still whole, and how far there is anything of it; nil while the
-- wind has not got at it.
function TrailWalk.torn(stand: Stand, life: number, age: number): (number?, number?)
	local tear = stand.tear
	if not tear then
		return nil, nil
	end
	local u = ((age - stand.delay) / (life - stand.delay) - tear[1]) / (tear[2] - tear[1])
	if u <= 0 then
		return nil, nil
	end
	local far = (1 + TrailWalk.TORN) * (1 - math.min(1, u))
	return far - TrailWalk.TORN, far
end

-- Where a stand is `age` seconds after its step: the middle of its foot on the ground, and the flat way its picture's +U
-- goes: away from the run. (It faces the camera and only keeps to that side.)
function TrailWalk.place(stand: Stand, life: number, step: Step, age: number): (number, number, number, number, number)
	local side = if stand.across then -step.side else step.side
	local rx, rz = TrailWalk.swept( -- outwards
		step,
		side,
		if stand.sweep
			then stand.sweep + (stand.stray or 0) * TrailWalk.whim(step, if stand.across then 4 else 3)
			else nil
	)
	local u = clamp01(age / life)
	local out = stand.out + stand.sway * math.sin(TAU * (age * 0.55 + step.n * 0.37))
	local on = stand.follow * (1 - (1 - u) * (1 - u)) - stand.back
	local ox, oz = rx * out + step.dx * on, rz * out + step.dz * on
	local ux, uz = rx, rz
	if stand.inwards then
		ux, uz = -rx, -rz
	end
	return step.x + ox, step.y - (step.nx * ox + step.nz * oz) / step.ny, step.z + oz, ux, uz
end

-- A tie `age` seconds after its newer star came, the older one `old` seconds: how far it is drawn (0..1), how much of it
-- is seen (it goes out with the older star), and the share of its width and light at its drawn end: a thin tip while it
-- grows, full soon after it has reached the star.
function TrailWalk.tie(spec: Links, life: number, age: number, old: number): (number, number, number)
	return smooth(age / spec.draw),
		(1 - smooth((old / life - 0.5) / 0.5)),
		0.12 + 0.88 * smooth((age - spec.draw) / 0.12)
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
	return curtain.side + curtain.sway * (0.92 * math.sin(a) + 0.08 * math.sin(2.7 * a + 1.3))
end

-- A curtain `u` of its life old (0 = at the character): the share of its height and how much of it is seen. It opens
-- from nothing behind the calves and sinks as it goes out.
function TrailWalk.fold(curtain: Curtain, u: number): (number, number)
	local open = smooth(u / 0.16)
	return (0.35 + 0.65 * open) * (1 - 0.45 * smooth((u - 0.5) / 0.5)),
		(1 - curtain.alpha) * smooth((u - curtain.clear) / 0.1) * (1 - smooth((u - 0.35) / 0.65))
end

-- The most particles alive at once behind a character running at `speed` (its splinters too): every layer, burst and
-- star at its longest life and the last one of each just born.
function TrailWalk.particles(spec: Walk, speed: number, low: boolean): number
	local pace = speed / TrailWalk.stride(speed) -- steps a second
	local function steps(life: number): number
		return math.floor(pace * life) + 1
	end
	local most = 0
	for _, l in spec.layers do
		most += math.ceil(l.rate * (if low then 1 / 3 else 1) * l.life[2])
	end
	for _, burst in spec.bursts do
		local pack = if low then 0 else #spec.pack
		local own = if low then math.floor(burst.count / 2) else burst.count
		most += math.ceil(steps(burst.layer.life[2]) / (burst.every or 1)) * (own + pack * math.floor(burst.count / 2))
	end
	local links = spec.links
	if links then
		most += 2 * steps(spec.life)
		if links.branch > 0 and not low then
			most += 2 * math.ceil(steps(spec.life) / links.branch)
		end
	end
	local sparks = spec.sparks
	if sparks then
		local count = if low then sparks.low else sparks.count
		local flight = 2 * sparks.up[2] / sparks.gravity * (1 + sparks.bounce)
		most += count * steps(flight)
		if sparks.hit then
			most += count * steps(sparks.hit.life[2])
		end
	end
	return most
end

return TrailWalk

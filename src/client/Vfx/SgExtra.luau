--!strict
-- Owner 2026-12-08 ("na jedno kopyto"), 2026-12-09: the extra blows of breakpoints and path options (a splash round
-- the struck, a blow's echo, a blast split into small ones, a stun round an ally, a pull) drawn in the school of the
-- skill that makes them: fire, frost, lightning, arcane, holy light, healing, wind, venom, steel or rage. Before, every
-- skill drew the same shared shock ring (Library.shockwave) for them. VfxController picks the school (SgExtra.school)
-- for the skills with a signature (`sg`); the rest keep the shared look.

local SgKit = require(script.Parent.SgKit)

local SgExtra = {}

local UP = Vector3.yAxis
local WHITE = SgKit.WHITE
local kp = NumberSequenceKeypoint.new

-- The look of a school: its own particle (key, colour, size, how it drifts), its bright sparks and a soft cloud.
type Look = {
	key: string,
	tint: Color3?, -- the particle's colour (nil = the skill's own)
	size: { number }, -- {start, end}
	drift: number, -- vertical acceleration of the particle (flames rise, shards and sparks fall)
	streak: boolean?, -- the particle flies as a streak (sparks)
	spin: boolean?, -- the particle tumbles (leaves, shards, stars)
	spark: Color3, -- the bright sparks and the core
	puff: string, -- the soft cloud: "smoke" (lit like the scene) or "glow"
	puffTint: Color3,
	bolts: boolean?, -- short lightning arcs run out over the ground
	cracks: boolean?, -- glowing cracks are left on the ground (heavy blows)
}

local LOOKS: { [string]: Look } = {
	fire = {
		key = "fire",
		size = { 1.1, 0.3 },
		drift = 8,
		spark = Color3.fromHex("#FFF1C8"),
		puff = "smoke",
		puffTint = Color3.fromHex("#2A201A"),
		cracks = true,
	},
	ice = {
		key = "iceShard",
		tint = Color3.fromHex("#D8F1FF"),
		size = { 0.65, 0.3 },
		drift = -22,
		spin = true,
		spark = Color3.fromHex("#F2FCFF"),
		puff = "smoke",
		puffTint = Color3.fromHex("#D8F1FF"),
	},
	lightning = {
		key = "spark",
		size = { 0.35, 0 },
		drift = -10,
		streak = true,
		spark = Color3.fromHex("#F4F0FF"),
		puff = "glow",
		puffTint = Color3.fromHex("#B49BFF"),
		bolts = true,
	},
	arcane = {
		key = "star",
		size = { 0.6, 0 },
		drift = 2,
		spin = true,
		spark = Color3.fromHex("#F0E2FF"),
		puff = "glow",
		puffTint = Color3.fromHex("#B07CFF"),
	},
	holy = {
		key = "star",
		tint = Color3.fromHex("#FFD36B"),
		size = { 0.6, 0 },
		drift = 3,
		spin = true,
		spark = Color3.fromHex("#FFF4D6"),
		puff = "glow",
		puffTint = Color3.fromHex("#FFD36B"),
	},
	heal = {
		key = "glow",
		tint = Color3.fromHex("#7CF29A"),
		size = { 0.7, 0 },
		drift = 6,
		spark = Color3.fromHex("#E8FFE0"),
		puff = "glow",
		puffTint = Color3.fromHex("#4FD16B"),
	},
	wind = {
		key = "leaf",
		tint = Color3.fromHex("#6FA83A"),
		size = { 0.5, 0.4 },
		drift = -4,
		spin = true,
		spark = Color3.fromHex("#E4F3E8"),
		puff = "smoke",
		puffTint = Color3.fromHex("#E4F3E8"),
	},
	venom = {
		key = "poisonBubble",
		tint = Color3.fromHex("#9BFF4A"),
		size = { 0.4, 0.6 },
		drift = 3,
		spark = Color3.fromHex("#9BFF4A"),
		puff = "smoke",
		puffTint = Color3.fromHex("#2F5A12"),
	},
	steel = {
		key = "spark",
		tint = Color3.fromHex("#FFC35C"),
		size = { 0.35, 0 },
		drift = -40,
		streak = true,
		spark = Color3.fromHex("#FFE6A8"),
		puff = "smoke",
		puffTint = Color3.fromHex("#9C8A72"),
		cracks = true,
	},
	-- (Studio round 12, the blood rule: the darkSpark texture is a droplet, and dark red droplets and a dark red cloud
	-- read as blood) glowing crimson sparks rising like heat, ember-orange bright sparks, charcoal smoke
	rage = {
		key = "spark",
		tint = Color3.fromHex("#D8352A"),
		size = { 0.4, 0 },
		drift = 4,
		streak = true,
		spark = Color3.fromHex("#FF8A3C"),
		puff = "smoke",
		puffTint = Color3.fromHex("#2E2828"),
	},
}

local STUN = Color3.fromHex("#F2E85A")

local function lookOf(school: string): Look
	return LOOKS[school] or LOOKS.steel
end

-- The school of a skill's extra blow: the element first (fire, ice, lightning; poison is venom), then the skill's own
-- light (holy, heal), then the class (Mage arcane, Cleric holy, Hunter wind, Warrior steel, or rage for its dark
-- crimson skills).
function SgExtra.school(class: string, element: string?, kind: string?, color: Color3): string
	if element == "fire" or element == "ice" or element == "lightning" then
		return element
	end
	if element == "poison" then
		return "venom"
	end
	if kind == "holy" or kind == "heal" then
		return kind
	end
	if class == "Mage" then
		return "arcane"
	elseif class == "Cleric" then
		return "holy"
	elseif class == "Hunter" then
		return "wind"
	end
	if color.R > 0.45 and color.G < 0.2 and color.B < 0.25 then
		return "rage"
	end
	return "steel"
end

-- The school's particles flung out from `at`: `n` of them at up to `speed`, all round or along `dir`.
local function fling(at: Vector3, l: Look, color: Color3, n: number, speed: number, simple: boolean, dir: Vector3?)
	SgKit.spray(at, l.key, l.tint or color, n, {
		dir = dir,
		spread = if dir then 55 else 180,
		speed = { speed * 0.45, speed },
		life = { 0.35, 0.7 },
		size = l.size,
		accel = Vector3.new(0, l.drift, 0),
		drag = 2.5,
		parallel = l.streak,
		squash = if l.streak then -0.6 else nil,
		rot = if l.spin then { 0, 360 } else nil,
		rotSpeed = if l.spin then { -240, 240 } else nil,
		emission = if l.key == "leaf" or l.key == "iceShard" then 0.2 else nil,
		simple = simple,
	})
end

-- A soft cloud of the school (smoke lit like the scene, or a glow) over `radius`.
local function cloud(at: Vector3, l: Look, radius: number, n: number, simple: boolean)
	local smoke = l.puff == "smoke"
	SgKit.spray(at, l.puff, l.puffTint, n, {
		area = Vector3.new(radius, 0.6, radius),
		speed = { 0.3, 1.2 },
		life = if smoke then { 0.7, 1.1 } else { 0.25, 0.4 },
		sizeSeq = NumberSequence.new({ kp(0, radius * 0.35), kp(1, radius * 0.7) }),
		alphaSeq = if smoke
			then NumberSequence.new({ kp(0, 0.5), kp(0.5, 0.65), kp(1, 1) })
			else NumberSequence.new({ kp(0, 0.45), kp(1, 1) }),
		accel = Vector3.new(0, if smoke then 1.5 else 0, 0),
		emission = if smoke then 0 else nil,
		rot = { 0, 360 },
		rotSpeed = { -30, 30 },
		simple = simple,
	})
end

-- Short lightning arcs running out over the ground from `g`.
local function arcs(g: Vector3, radius: number, n: number, simple: boolean)
	for _ = 1, if simple then 1 else n do
		local a = SgKit.rng:NextNumber(0, math.pi * 2)
		local reach = radius * SgKit.rng:NextNumber(0.6, 1)
		SgKit.bolt(
			g + UP * 0.4,
			g + Vector3.new(math.cos(a) * reach, 0.3, math.sin(a) * reach),
			LOOKS.lightning.spark,
			{
				width = 0.55,
				pieces = 2,
				flickers = 1,
				forks = 0,
				seconds = 0.14,
				glow = false,
				simple = simple,
			}
		)
	end
end

-- Splash: the blow spills over the ones round the struck. The school's particles run out over the ground to the
-- radius, a ring opens on the ground, a cloud of the school stays a moment.
function SgExtra.splash(at: Vector3, radius: number, school: string, color: Color3, simple: boolean)
	local l = lookOf(school)
	local g = SgKit.ground(at)
	local r = math.clamp(radius, 2, 12)
	SgKit.core(at, l.spark:Lerp(color, 0.3), math.clamp(r * 0.45, 1.4, 3.5), 0.16, simple)
	SgKit.ring(g + UP * 0.5, l.key, l.tint or color, 24, r * 2.6, {
		life = { 0.3, 0.45 },
		size = l.size,
		parallel = l.streak,
		rot = if l.spin then { 0, 360 } else nil,
		rotSpeed = if l.spin then { -200, 200 } else nil,
		drag = 2,
		spread = 8,
		simple = simple,
	})
	fling(at, l, color, 10, r * 2, simple)
	SgKit.disc(
		g,
		"ring",
		r,
		(l.tint or color):Lerp(WHITE, 0.2),
		{ seconds = 0.45, from = 0.2, grow = 0.6, alpha = 0.15 }
	)
	cloud(g + UP * 0.6, l, r * 0.8, 5, simple)
	if l.bolts then
		arcs(g, r, 3, simple)
	end
end

-- Echo: the blow sounds again where it fell. A pulse of the school's core, two rings rolling out one after the other,
-- the school's particles thrown up, cracks on the ground for heavy schools.
function SgExtra.echo(at: Vector3, radius: number, school: string, color: Color3, simple: boolean)
	local l = lookOf(school)
	local g = SgKit.ground(at)
	local r = math.clamp(radius, 2, 14)
	local tint = (l.tint or color):Lerp(WHITE, 0.15)
	SgKit.core(g + UP * 1.2, l.spark:Lerp(color, 0.35), math.clamp(r * 0.5, 2, 4.5), 0.2, simple)
	SgKit.disc(g, "ring", r, tint, { seconds = 0.5, from = 0.15, grow = 0.6, alpha = 0.1 })
	if not simple then
		SgKit.after(0.12, function()
			SgKit.disc(g, "ring", r * 0.75, tint, { seconds = 0.45, from = 0.1, grow = 0.6, alpha = 0.2 })
		end)
	end
	fling(g + UP * 0.5, l, color, 16, r * 1.8, simple, UP)
	SgKit.ring(g + UP * 0.4, l.key, l.tint or color, 18, r * 2.2, {
		life = { 0.3, 0.45 },
		size = l.size,
		parallel = l.streak,
		drag = 2,
		spread = 6,
		simple = simple,
	})
	if l.cracks and not simple then
		SgKit.disc(g, "cracks", math.max(2.5, r * 0.6), (l.tint or color):Lerp(Color3.new(), 0.3), {
			seconds = 1.2,
			from = 0.6,
			grow = 0.12,
			alpha = 0.3,
		})
	end
	if l.bolts then
		arcs(g, r, 3, simple)
	end
end

-- Split blast: one of the small blasts a big one breaks into. A hot core, the school's particles in a small burst, a
-- tight ring, a puff.
function SgExtra.split(at: Vector3, radius: number, school: string, color: Color3, simple: boolean)
	local l = lookOf(school)
	local g = SgKit.ground(at)
	local r = math.clamp(radius, 1.5, 6)
	SgKit.core(g + UP * 0.8, l.spark:Lerp(color, 0.3), r * 0.7, 0.16, simple)
	fling(g + UP * 0.6, l, color, 12, r * 3, simple, UP)
	SgKit.disc(
		g,
		"ring",
		r,
		(l.tint or color):Lerp(WHITE, 0.2),
		{ seconds = 0.35, from = 0.2, grow = 0.6, alpha = 0.15 }
	)
	cloud(g + UP * 0.5, l, r, 3, simple)
	if l.bolts then
		arcs(g, r, 2, simple)
	end
end

-- Stun round: everyone near is stunned. Yellow stars run out over the ground in the skill's tint, a ring opens and
-- stars spin up round the spot.
function SgExtra.stun(at: Vector3, radius: number, school: string, color: Color3, simple: boolean)
	local l = lookOf(school)
	local g = SgKit.ground(at)
	local r = math.clamp(radius, 2, 12)
	local star = STUN:Lerp(l.spark, 0.25)
	SgKit.ring(g + UP * 0.6, "star", star, 22, r * 2.4, {
		life = { 0.3, 0.45 },
		size = { 0.55, 0 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		drag = 2,
		spread = 8,
		simple = simple,
	})
	SgKit.disc(g, "ring", r, STUN:Lerp(color, 0.25), { seconds = 0.45, from = 0.2, grow = 0.6, alpha = 0.12 })
	SgKit.spray(g + UP * 1.5, "star", star, 10, {
		area = Vector3.new(r * 0.8, 1, r * 0.8),
		speed = { 0.5, 2 },
		life = { 0.5, 0.8 },
		size = { 0.45, 0 },
		accel = Vector3.new(0, 4, 0),
		rot = { 0, 360 },
		rotSpeed = { -360, 360 },
		simple = simple,
	})
	SgKit.core(g + UP * 1, star, math.clamp(r * 0.4, 1.4, 3), 0.15, simple)
end

-- Pull: the enemies round are dragged to the spot. The school's particles stream in from the edge, a swirl shrinks
-- to the middle, and dust and a flash of the school where they all meet.
function SgExtra.pull(at: Vector3, radius: number, school: string, color: Color3, simple: boolean)
	local l = lookOf(school)
	local g = SgKit.ground(at)
	local r = math.clamp(radius, 2, 12)
	local centre = CFrame.new(g + UP * 0.8)
	SgKit.gather(
		function(): CFrame?
			return centre
		end,
		l.key,
		l.tint or color,
		r,
		60,
		0.35,
		{
			life = { 0.3, 0.42 },
			size = l.size,
			parallel = l.streak,
			simple = simple,
		}
	)
	SgKit.disc(g, "swirl", r * 0.3, (l.tint or color):Lerp(WHITE, 0.1), {
		seconds = 0.6,
		from = 3.3,
		grow = 0.8,
		alpha = 0.2,
		spin = -10,
	})
	SgKit.after(0.3, function()
		SgKit.dustRing(g, math.max(1.5, r * 0.3), l.puffTint:Lerp(Color3.fromHex("#9C8A72"), 0.5), 10, simple)
		SgKit.core(g + UP * 0.8, l.spark:Lerp(color, 0.3), math.clamp(r * 0.35, 1.2, 2.6), 0.14, simple)
	end)
end

return SgExtra

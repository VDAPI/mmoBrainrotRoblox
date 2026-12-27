--!strict
-- Owner 2026-12-12 ("some are the same, every one must be distinctive and different"; trails "look like some bar
-- behind us, only while running and something prettier"; weapon effects "not like an aura on the weapon, the weapon
-- itself must glow a lot, variety!"): every aura, trail and weapon effect has its own look here, built from layers of
-- particles. The same numbers drive the effect on a character in the world (Util/CosmeticLook: ParticleEmitters on
-- invisible host parts welded to the root, or on the held weapon) and its stand-in in the wardrobe's preview
-- (Vfx/PreviewFx: a ViewportFrame draws no particles), so the two never drift apart. Pure data, no Roblox API.
--
-- A layer is born `at`:
--   shell  on a cylinder `ring` studs round the root's axis, between span[1] and span[2] studs above the root's centre
--   core   in the root's volume
--   back   a point behind the back (a sunburst seen behind the figure)
--   head   on a circle of `ring` studs over the head (a halo, a crown)
--   feet   on the ground: on a circle of `ring` studs (`edge`) or inside it, or at the soles' middle without a ring
--   above  in a flat box `ring` studs wide over the head (snow and petals falling)
--   heels  at the soles, left behind (trails: only while running)
--   blade  in the held weapon's volume
-- `flat` lays it on the ground (a ring, a glow spreading over it); `locked` makes it move with the character; `spin`
-- turns it (degrees per second, either way); `squash` stretches it along its motion (negative: longer).
-- 2026-12-23 (the Golden Aura): `shift` moves the place in the root's frame (x right, y up, z behind); `hold` keeps the
-- first transparency until that share of the life (it does not wash out on the way); `vary` studs of size either way;
-- `turns` half-turns of a flat scrap over its life, flashing to the second colour as it catches the light
-- (CosmeticStyles.glint); `influence` how much the scene lights it (else 1 - light); `keep` = low graphics leave its rate;
-- `even` = every particle at the full `speed`; `deep` = the shell's radius front to back (else `ring`): scraps at both sides,
-- none before the chest.
-- `sign` (blade) = born at the heart of the weapon's signature (Data/WeaponFx) instead of all over the weapon.
-- `tilt` = it is born upright, at most that many degrees off (else turned any way): a picture with its own up and down.
-- `tone` = a colour of its own instead of the cosmetic's.
-- Weapon layers (Logic/WeaponWork.layer): `flare` = fire: that many times bigger, and higher over the tip, round a head at
-- the end of a haft; `lean` = its `tilt` on a blade, where it stands up in tongues; `bow` = its share of the size on a bow;
-- `hidden` = that many times bigger still on a weapon the wearer's shoulder hides, 0 = it stays on the metal there;
-- `behind` = that many times bigger on the weapons that stand behind the wearer's helmet; `lead` = it carries the effect:
-- nearer to the tip and bigger again where only that shows from behind (Data/WeaponWork.LEAD); `calm` = smaller and lower on a halberd
-- (WeaponWork.CALM); `prod` = its share of the
-- size on a crossbow, where it is born on separate spots of the prod; `few` = its rate on a hidden weapon, one after another on separate spots, so the blade shows.
-- Colour: 1 = the cosmetic's colour, 2 = its second one, 3 = from the first to the second over its life.

local RibbonMotion = require("../Logic/RibbonMotion")
local TrailWalk = require("../Logic/TrailWalk")
local Pace = require("../Util/Pace")

local CosmeticStyles = {}

export type Layer = {
	at: string,
	texture: string, -- Data/VfxTextures key
	rate: number, -- per second
	life: { number }, -- seconds, the shortest and the longest
	speed: number, -- studs per second at most (at least half of it)
	dir: string, -- "up" | "down" | "back" | "right" | "out" | "any"
	spread: number, -- degrees round `dir`
	size: { number }, -- studs at birth and at the end
	alpha: { number }, -- transparency at birth and at the end
	light: number, -- LightEmission (0 = lit by the scene: smoke, dust, leaves)
	rise: number, -- studs per second squared upwards (negative: falls)
	color: number, -- 1, 2 or 3 (see above)
	ring: number?,
	span: { number }?,
	edge: boolean?,
	flat: boolean?,
	locked: boolean?,
	spin: number?,
	squash: number?,
	drag: number?,
	shift: { number }?,
	deep: number?,
	hold: number?,
	vary: number?,
	turns: number?,
	influence: number?,
	keep: boolean?,
	even: boolean?,
	sign: boolean?,
	tilt: number?,
	tone: string?,
	flare: number?,
	lean: number?,
	bow: number?,
	hidden: number?,
	behind: number?,
	lead: boolean?,
	calm: boolean?,
	prod: number?,
	few: number?,
}

-- The held weapon's own glow (weapon effects): a copy of every part of the weapon, `grow` times bigger, of `material`
-- in the effect's colour, `alpha` transparent at its brightest; `pulse` how it lives (CosmeticStyles.pulse).
export type Glow = {
	material: string, -- Enum.Material name: Neon (glowing), ForceField (a moving shimmer), Glass, Ice
	alpha: number,
	dim: number, -- transparency at its dimmest
	grow: number,
	pulse: string, -- "steady" | "breathe" | "flicker" | "beat" | "shift"
	color: number, -- 1 or 2
	tone: string?, -- its own colour instead (Data/WeaponFx signatures)
	blade: string?, -- `tone` on swords and sabres (Data/WeaponFx seat "blade")
	edge: string?, -- the colour of its burning edge (Data/WeaponFx.EDGE), weapons only
	haft: number?, -- how much of it stays on a weapon with a haft, whose head has the particles
	bare: number?, -- how much of it stays on a blade
}

export type Style = {
	layers: { Layer },
	light: { brightness: number, range: number, color: number, feet: boolean? }?, -- `feet`: on the ground, not in the body
	glow: Glow?,
	run: boolean?, -- only while the character runs (trails)
	-- bands that crawl round the feet (auras; Logic/RibbonMotion, drawn by Util/RibbonLook and Vfx/PreviewRibbons)
	ribbons: RibbonMotion.Ribbons?,
	-- 2026-12-23: a trail with a shape of its own: marks, sparks, a constellation or curtains of light left by the steps
	-- (Logic/TrailWalk, drawn by Vfx/TrailFx and Vfx/PreviewTrail). `layers` over it = the look until its textures
	-- (`needs`) are uploaded.
	walk: TrailWalk.Walk?,
	-- a weapon effect on an off-hand: these stand on its edge (Logic/WeaponWork.spots, `rate` = of one place) instead of its
	-- share of `layers`, which a shield, an orb or a book would show as a tint only
	marks: { Layer }?,
	spots: number?, -- how many of those places they take (all without it)
	swing: string?, -- the colour of the ribbon a weapon effect without a signature leaves in a swing, else the cosmetic's
}

-- Heights over the root's centre (an R15 figure: the soles 3 studs under it, the head's top about 2.4 over it).
CosmeticStyles.FEET = -2.85
CosmeticStyles.OVER_GROUND = 0.15 -- the same place from the ground a body really stands on (Util/RibbonLook.ground)
-- The least share of an aura's particles that low graphics leave (2026-12-27, owner: "auras seem to change nothing": a third
-- of ten particles a second is next to nothing).
CosmeticStyles.LEAST = 0.7
CosmeticStyles.HEAD = 2.9
CosmeticStyles.ABOVE = 4.6
CosmeticStyles.BACK = table.freeze({ 0, 1.3, 0.9 }) -- x, y, z in the root's frame (z: behind)
-- A trail shows while the root moves faster than this (studs per second, flat): walking and running, not idling.
CosmeticStyles.RUN_SPEED = 3

local function layer(t: { [string]: any }): Layer
	local out = {
		at = t.at or "core",
		texture = t.texture or "glow",
		rate = t.rate or 10,
		life = table.freeze(t.life or { 1, 1.5 }),
		speed = t.speed or 0.4,
		dir = t.dir or "any",
		spread = t.spread or 180,
		size = table.freeze(t.size or { 0.5, 0 }),
		alpha = table.freeze(t.alpha or { 0, 1 }),
		light = t.light or 1,
		rise = t.rise or 0,
		color = t.color or 3,
		ring = t.ring,
		span = if t.span then table.freeze(t.span) else nil,
		edge = t.edge,
		flat = t.flat,
		locked = t.locked,
		spin = t.spin,
		squash = t.squash,
		drag = t.drag,
		shift = if t.shift then table.freeze(t.shift) else nil,
		deep = t.deep,
		hold = t.hold,
		vary = t.vary,
		turns = t.turns,
		influence = t.influence,
		keep = t.keep,
		even = t.even,
		sign = t.sign,
		tilt = t.tilt,
		tone = t.tone,
		flare = t.flare,
		lean = t.lean,
		hidden = t.hidden,
		behind = t.behind,
		lead = t.lead,
		calm = t.calm,
		prod = t.prod,
		few = t.few,
		bow = t.bow,
	}
	return table.freeze(out) :: Layer
end

local function walkOf(t: { [string]: any }): TrailWalk.Walk
	local out = table.clone(t)
	local layers, bursts = {} :: { any }, {} :: { any }
	for _, l in t.layers do
		table.insert(layers, layer(l))
	end
	for _, burst in t.bursts or {} do
		table.insert(
			bursts,
			table.freeze({
				layer = layer(burst.layer),
				count = burst.count,
				at = burst.at,
				back = burst.back or 0,
				after = burst.after,
				out = burst.out,
				high = burst.high,
				every = burst.every,
				first = burst.first,
				color = burst.color,
			})
		)
	end
	if t.sparks and t.sparks.hit then
		out.sparks = table.clone(t.sparks)
		out.sparks.hit = layer(t.sparks.hit)
	end
	out.layers, out.bursts = table.freeze(layers), table.freeze(bursts)
	for _, list in { "marks", "bands", "stands", "curtains", "pack" } do
		out[list] = table.freeze(out[list] or {})
	end
	return table.freeze(out) :: any
end

local function style(t: { [string]: any }): Style
	local layers, marks = {} :: { any }, {} :: { any }
	for _, l in t.layers do
		table.insert(layers, layer(l))
	end
	for _, l in t.marks or {} do
		table.insert(marks, layer(l))
	end
	return table.freeze({
		layers = table.freeze(layers),
		light = if t.light then table.freeze(t.light) else nil,
		glow = if t.glow then table.freeze(t.glow) else nil,
		run = t.run,
		ribbons = if t.ribbons then table.freeze(t.ribbons) else nil,
		walk = if t.walk then walkOf(t.walk) else nil,
		marks = if t.marks then table.freeze(marks) else nil,
		spots = t.spots,
		swing = t.swing,
	}) :: Style
end

local STYLES: { [string]: Style } = {
	-- Auras -----------------------------------------------------------------------------------------------------
	-- torn scraps of gold foil falling round the figure and flashing as they turn over, every 3 s a big one across the
	-- back, a soft gold light on the ground
	aura_gold = style({
		layers = {
			{
				at = "shell",
				ring = 2.5, -- wide and shallow: at least five on view from the wardrobe's start, both sides of the figure
				deep = 0.7,
				shift = { 0, 0, 0.8 },
				span = { -0.5, 2.7 },
				texture = "foil",
				rate = 9,
				life = { 1.6, 2.1 },
				speed = 0.25,
				size = { 0.66, 0.66 },
				vary = 0.15,
				alpha = { 0, 1 },
				hold = 0.85,
				light = 0,
				influence = 0.25,
				rise = -2,
				drag = 1,
				turns = 4,
				spin = 50,
				locked = true,
				color = 1,
			},
			{
				at = "back",
				shift = { -2.8, -0.1, 0.9 },
				texture = "foil",
				rate = 1 / 3,
				life = { 1.75, 1.75 },
				speed = 2.7,
				even = true,
				dir = "right",
				spread = 0,
				size = { 1.25, 1.25 },
				alpha = { 0, 1 },
				hold = 0.85,
				light = 0,
				influence = 0.25,
				rise = -1.3,
				turns = 4,
				spin = 60,
				locked = true,
				keep = true,
				color = 1,
			},
			{
				at = "feet",
				flat = true,
				shift = { 0, -0.12, 0 },
				texture = "glow",
				rate = 0.5,
				life = { 2.5, 2.5 },
				speed = 0.01,
				dir = "up",
				spread = 0,
				size = { 3.1, 3.4 },
				alpha = { 0.4, 1 },
				light = 0.5,
				influence = 0,
				locked = true,
				color = 1,
			},
		} :: { any },
		light = { brightness = 0.9, range = 7, color = 1, feet = true },
	}),
	-- ice shards hovering round the body, a frosty ring on the ground and a cold mist at the ankles
	aura_frost = style({
		layers = {
			{
				at = "shell",
				ring = 1.9,
				span = { -1.6, 1.4 },
				texture = "iceShard",
				rate = 12,
				life = { 1.6, 2.2 },
				speed = 0.08,
				size = { 0.6, 0.25 },
				rise = -0.25,
				spin = 50,
				locked = true,
				color = 1,
			},
			{
				at = "feet",
				flat = true,
				texture = "dustRing",
				rate = 0.8,
				life = { 2.2, 2.2 },
				speed = 0.01,
				dir = "up",
				spread = 0,
				size = { 2, 6.5 },
				alpha = { 0.3, 1 },
				color = 2,
			},
			{
				at = "feet",
				ring = 1.2,
				texture = "dust",
				rate = 6,
				life = { 1.6, 2.2 },
				speed = 0.2,
				size = { 1.2, 2.4 },
				alpha = { 0.6, 1 },
				light = 0.4,
				rise = 0.2,
				color = 3,
			},
		} :: { any },
		light = { brightness = 1.2, range = 9, color = 1 },
	}),
	-- three ribbons of dark smoke, torn at their ends, crawling over the ground and winding up to the knees, violet only
	-- in their broken outer rims; every four seconds they snap shut and slowly let go. A dark pool under the feet, few
	-- wisps off the ribbons, nothing over the knees
	aura_shadow = style({
		ribbons = {
			list = {
				{ from = 90, turn = 285, outer = 3.1, knee = 1.55 },
				{ from = 210, turn = 285, outer = 3.25, knee = 1.4 },
				{ from = 330, turn = 285, outer = 3, knee = 1.25 },
			},
			inner = 2.15,
			shut = 0.7,
			low = 0.6,
			flat = 0.92,
			width = 0.62,
			rim = { 0.6, 1 },
			wave = 0.3,
			creep = 90,
			every = 4,
			close = 0.4,
			hold = 0.4,
			open = 2,
			drag = 1.4,
			core = 2,
			edge = 1,
		},
		layers = {
			{
				at = "feet",
				flat = true,
				texture = "glow",
				rate = 0.6, -- long lives, four at a time: the pool never blinks, not even with fewer particles
				life = { 7, 7 },
				speed = 0.01,
				dir = "up",
				spread = 0,
				size = { 3.8, 4.2 },
				alpha = { 0.55, 1 },
				light = 0,
				locked = true,
				keep = true,
				color = 2,
			},
			{
				at = "shell",
				ring = 1.3,
				span = { -2.9, -2 },
				texture = "dust",
				rate = 9,
				life = { 0.8, 1.3 },
				speed = 0.15,
				size = { 0.7, 0.25 },
				alpha = { 0, 0.9 },
				light = 0,
				rise = 0.7,
				color = 2,
			},
		} :: { any },
	}),
	-- flames licking up from the ground and embers flying high
	aura_ember = style({
		layers = {
			{
				at = "feet",
				ring = 1,
				texture = "fire",
				rate = 14,
				life = { 0.6, 0.9 },
				speed = 0.6,
				dir = "up",
				spread = 15,
				size = { 1.6, 0.6 },
				alpha = { 0.1, 1 },
				rise = 2,
				color = 3,
			},
			{
				at = "feet",
				ring = 1.3,
				texture = "spark",
				rate = 18,
				life = { 1.2, 2 },
				speed = 2.5,
				dir = "up",
				spread = 25,
				size = { 0.25, 0 },
				rise = 1.5,
				color = 2,
			},
			{
				at = "feet",
				flat = true,
				texture = "glow",
				rate = 1.5,
				life = { 1.2, 1.6 },
				speed = 0.01,
				dir = "up",
				spread = 0,
				size = { 4, 5 },
				alpha = { 0.6, 1 },
				color = 1,
			},
		} :: { any },
		light = { brightness = 2, range = 10, color = 1 },
	}),
	-- warm fireflies wandering round the character, a soft glow of a hearth on the ground
	aura_vip_hearth = style({
		layers = {
			{
				at = "shell",
				ring = 2.2,
				span = { -2.6, 2.6 },
				texture = "glow",
				rate = 9,
				life = { 2.2, 3.2 },
				speed = 0.7,
				size = { 0.5, 0.35 },
				drag = 1,
				rise = 0.05,
				color = 3,
			},
			{
				at = "core",
				texture = "glow",
				rate = 4,
				life = { 1.2, 1.6 },
				speed = 0.1,
				size = { 4, 4.5 },
				alpha = { 0.8, 1 },
				color = 1,
			},
			{
				at = "feet",
				flat = true,
				texture = "glow",
				rate = 1,
				life = { 2.5, 2.5 },
				speed = 0.01,
				dir = "up",
				spread = 0,
				size = { 5, 6 },
				alpha = { 0.7, 1 },
				color = 2,
			},
		} :: { any },
		light = { brightness = 1.6, range = 12, color = 1 },
	}),
	-- rose petals drifting down round the character with a few green leaves, a rose ring on the ground
	aura_vip_bloodrose = style({
		layers = {
			{
				at = "above",
				ring = 1.8,
				texture = "petal",
				rate = 10,
				life = { 2.4, 3.2 },
				speed = 0.4,
				dir = "down",
				spread = 30,
				size = { 0.45, 0.45 },
				rise = -0.6,
				spin = 120,
				light = 0.2,
				color = 1,
			},
			{
				at = "shell",
				ring = 1.6,
				span = { -1, 2 },
				texture = "leafOne",
				rate = 3,
				life = { 2, 2.6 },
				speed = 0.2,
				size = { 0.4, 0.4 },
				rise = -0.4,
				spin = 90,
				light = 0.1,
				color = 2,
			},
			{
				at = "feet",
				flat = true,
				texture = "ring",
				rate = 0.7,
				life = { 2, 2 },
				speed = 0.01,
				dir = "up",
				spread = 0,
				size = { 1.5, 4.5 },
				alpha = { 0.4, 1 },
				color = 1,
			},
		} :: { any },
		light = { brightness = 1, range = 9, color = 1 },
	}),
	-- a turning sunburst behind the back, stars rising, a ring of light on the ground
	aura_valor = style({
		layers = {
			{
				at = "back",
				texture = "rays",
				rate = 1.2,
				life = { 2.2, 2.6 },
				speed = 0.01,
				size = { 5, 6.5 },
				alpha = { 0.55, 1 },
				spin = 25,
				locked = true,
				color = 1,
			},
			{
				at = "shell",
				ring = 1.5,
				span = { -2.6, 2 },
				texture = "star",
				rate = 10,
				life = { 1, 1.4 },
				speed = 0.2,
				size = { 0.5, 0 },
				rise = 1.2,
				color = 2,
			},
			{
				at = "feet",
				flat = true,
				texture = "ring",
				rate = 1,
				life = { 1.6, 1.6 },
				speed = 0.01,
				dir = "up",
				spread = 0,
				size = { 2, 6 },
				alpha = { 0.2, 1 },
				color = 1,
			},
		} :: { any },
		light = { brightness = 1.6, range = 10, color = 1 },
	}),
	-- a sand storm: a dusty whirl on the ground, sand blowing round the legs, glints of gold
	aura_gladiator = style({
		layers = {
			{
				at = "feet",
				flat = true,
				texture = "dustRing",
				rate = 1.6,
				life = { 1.6, 2 },
				speed = 0.01,
				dir = "up",
				spread = 0,
				size = { 2.5, 7 },
				alpha = { 0.35, 1 },
				light = 0,
				spin = 40,
				color = 2,
			},
			{
				at = "shell",
				ring = 1.7,
				span = { -2.8, -0.5 },
				texture = "dust",
				rate = 14,
				life = { 1, 1.6 },
				speed = 0.5,
				size = { 0.8, 1.6 },
				alpha = { 0.4, 1 },
				light = 0,
				rise = 0.6,
				color = 1,
			},
			{
				at = "shell",
				ring = 1.6,
				span = { -2.6, 1.5 },
				texture = "spark",
				rate = 8,
				life = { 0.6, 1 },
				speed = 0.3,
				size = { 0.25, 0 },
				rise = 2,
				color = 1,
			},
		} :: { any },
		light = { brightness = 0.9, range = 8, color = 1 },
	}),
	-- a crown of laurel leaves over the head with golden sparks, leaves falling
	aura_arena_season = style({
		layers = {
			{
				at = "head",
				ring = 0.95,
				edge = true,
				texture = "laurel",
				rate = 8,
				life = { 1.4, 1.8 },
				speed = 0.05,
				size = { 0.55, 0.45 },
				light = 0.4,
				locked = true,
				color = 1,
			},
			{
				at = "head",
				ring = 0.95,
				edge = true,
				texture = "star",
				rate = 5,
				life = { 0.6, 0.9 },
				speed = 0.1,
				size = { 0.3, 0 },
				locked = true,
				color = 2,
			},
			{
				at = "above",
				ring = 1.5,
				texture = "leafOne",
				rate = 3,
				life = { 2.4, 3 },
				speed = 0.3,
				dir = "down",
				spread = 30,
				size = { 0.4, 0.4 },
				rise = -0.5,
				spin = 100,
				light = 0.1,
				color = 1,
			},
		} :: { any },
		light = { brightness = 1, range = 9, color = 2 },
	}),
	-- 2026-12-15 arena_ranking_wdr (audit P5): the season sets of the arena (Data/Arena.SEASON_LOOKS), one a month
	-- frost: a halo of snowflakes, ice shards circling the body, a cold glow inside
	aura_arena_frost = style({
		layers = {
			{
				at = "head",
				ring = 0.9,
				edge = true,
				texture = "snowflake",
				rate = 7,
				life = { 1.2, 1.6 },
				speed = 0.05,
				size = { 0.45, 0.35 },
				light = 0.6,
				locked = true,
				spin = 40,
				color = 1,
			},
			{
				at = "shell",
				ring = 1.6,
				span = { -2.2, 1.6 },
				texture = "iceShard",
				rate = 6,
				life = { 1, 1.4 },
				speed = 0.6,
				dir = "up",
				spread = 20,
				size = { 0.35, 0.1 },
				color = 3,
			},
			{
				at = "core",
				texture = "glow",
				rate = 3,
				life = { 1, 1.4 },
				speed = 0.1,
				size = { 2.4, 3 },
				alpha = { 0.75, 1 },
				color = 2,
			},
		} :: { any },
		light = { brightness = 0.8, range = 8, color = 1 },
	}),
	-- ember: small flames dancing on a ring at the feet, warm rays behind the back, sparks inside
	aura_arena_ember = style({
		layers = {
			{
				at = "feet",
				ring = 1.4,
				edge = true,
				texture = "flame",
				rate = 10,
				life = { 0.5, 0.8 },
				speed = 0.8,
				dir = "up",
				spread = 10,
				size = { 0.6, 0.2 },
				color = 3,
			},
			{
				at = "back",
				texture = "rays",
				rate = 1,
				life = { 2, 2.4 },
				speed = 0,
				size = { 3, 3.4 },
				alpha = { 0.7, 1 },
				locked = true,
				spin = 15,
				color = 2,
			},
			{
				at = "core",
				texture = "spark",
				rate = 8,
				life = { 0.6, 1 },
				speed = 1.2,
				dir = "up",
				spread = 50,
				size = { 0.2, 0 },
				rise = 1,
				color = 1,
			},
		} :: { any },
		light = { brightness = 1.2, range = 9, color = 1 },
	}),
	-- storm: violet sparks crackling round the body, a whirl on the ground, sparks jumping over the head
	aura_arena_storm = style({
		layers = {
			{
				at = "shell",
				ring = 1.5,
				span = { -2.4, 2 },
				texture = "darkSpark",
				rate = 9,
				life = { 0.2, 0.35 },
				speed = 0.2,
				size = { 0.6, 0.2 },
				color = 1,
			},
			{
				at = "feet",
				ring = 1.8,
				flat = true,
				texture = "swirl",
				rate = 1,
				life = { 1.6, 2 },
				speed = 0,
				size = { 3.4, 3.8 },
				alpha = { 0.55, 1 },
				locked = true,
				spin = 90,
				color = 3,
			},
			{
				at = "head",
				ring = 0.7,
				texture = "spark",
				rate = 6,
				life = { 0.2, 0.4 },
				speed = 1.4,
				size = { 0.25, 0 },
				color = 2,
			},
		} :: { any },
		light = { brightness = 1, range = 8, color = 1 },
	}),
	-- moon: pale stars falling from above, a moonlit disc behind the back, a thin ring over the head
	aura_arena_moon = style({
		layers = {
			{
				at = "above",
				ring = 1.6,
				texture = "star",
				rate = 4,
				life = { 2, 2.6 },
				speed = 0.3,
				dir = "down",
				spread = 20,
				size = { 0.3, 0.1 },
				rise = -0.4,
				color = 1,
			},
			{
				at = "back",
				texture = "glow",
				rate = 1,
				life = { 2, 2.4 },
				speed = 0,
				size = { 3.2, 3.2 },
				alpha = { 0.6, 1 },
				locked = true,
				color = 1,
			},
			{
				at = "head",
				ring = 0.8,
				flat = true,
				texture = "ring",
				rate = 1,
				life = { 1.6, 1.8 },
				speed = 0,
				size = { 1.8, 1.8 },
				alpha = { 0.4, 1 },
				locked = true,
				color = 2,
			},
		} :: { any },
		light = { brightness = 0.7, range = 8, color = 2 },
	}),
	-- crown: a circlet of bright stars over the head, feathers drifting down, a glittering dust at the feet
	aura_arena_crown = style({
		layers = {
			{
				at = "head",
				ring = 0.85,
				edge = true,
				texture = "hitStar",
				rate = 6,
				life = { 0.8, 1.1 },
				speed = 0.05,
				size = { 0.4, 0.2 },
				locked = true,
				color = 2,
			},
			{
				at = "above",
				ring = 1.6,
				texture = "feather",
				rate = 2,
				life = { 2.4, 3 },
				speed = 0.3,
				dir = "down",
				spread = 30,
				size = { 0.4, 0.4 },
				rise = -0.4,
				spin = 60,
				light = 0.3,
				color = 1,
			},
			{
				at = "feet",
				ring = 1.2,
				texture = "dust",
				rate = 6,
				life = { 0.8, 1.2 },
				speed = 0.4,
				dir = "up",
				spread = 30,
				size = { 0.3, 0 },
				color = 3,
			},
		} :: { any },
		light = { brightness = 1, range = 9, color = 1 },
	}),
	-- Diamond's own aura: ice crystals in a ring over the head, a rune circle on the ground, a bright shell of light
	aura_arena_diamond = style({
		layers = {
			{
				at = "head",
				ring = 0.9,
				edge = true,
				texture = "iceShard",
				rate = 6,
				life = { 1, 1.3 },
				speed = 0.05,
				size = { 0.4, 0.3 },
				locked = true,
				spin = 30,
				color = 2,
			},
			{
				at = "feet",
				ring = 1.8,
				flat = true,
				texture = "magicCircle",
				rate = 1,
				life = { 2, 2.4 },
				speed = 0,
				size = { 3.6, 3.6 },
				alpha = { 0.5, 1 },
				locked = true,
				spin = 20,
				color = 1,
			},
			{
				at = "shell",
				ring = 1.4,
				span = { -2, 1.8 },
				texture = "glow",
				rate = 5,
				life = { 0.8, 1.2 },
				speed = 0.4,
				dir = "up",
				spread = 20,
				size = { 0.5, 0 },
				color = 3,
			},
		} :: { any },
		light = { brightness = 1.2, range = 9, color = 1 },
	}),
	-- a pillar of light: white streaks shooting up from the ground, a crown of stars, a glow round the body
	aura_champion = style({
		layers = {
			{
				at = "feet",
				ring = 1.3,
				texture = "spark",
				rate = 22,
				life = { 0.8, 1.2 },
				speed = 5,
				dir = "up",
				spread = 3,
				size = { 1.2, 0.4 },
				rise = 2,
				color = 2,
			},
			{
				at = "head",
				ring = 0.8,
				edge = true,
				texture = "star",
				rate = 14,
				life = { 0.6, 1 },
				speed = 0.1,
				size = { 0.5, 0 },
				locked = true,
				color = 1,
			},
			{
				at = "feet",
				flat = true,
				texture = "glow",
				rate = 1,
				life = { 1.6, 1.6 },
				speed = 0.01,
				dir = "up",
				spread = 0,
				size = { 4, 5 },
				alpha = { 0.4, 1 },
				color = 1,
			},
			{
				at = "core",
				texture = "glow",
				rate = 3,
				life = { 1.2, 1.6 },
				speed = 0.1,
				size = { 4, 5 },
				alpha = { 0.7, 1 },
				color = 2,
			},
		} :: { any },
		light = { brightness = 2.2, range = 12, color = 2 },
	}),
	-- alchemia: kociol (2026-12-15) "Cauldron Vapours": coloured fumes curling up from the feet, bubbles and a few
	-- sparks of a finished brew, the colour shifting from green to violet
	aura_cauldron = style({
		layers = {
			{
				at = "feet",
				ring = 1.3,
				texture = "smoke",
				rate = 7,
				life = { 2.2, 3 },
				speed = 0.5,
				dir = "up",
				spread = 20,
				size = { 1.2, 3 },
				alpha = { 0.45, 1 },
				light = 0.4,
				rise = 0.7,
				color = 3,
			},
			{
				at = "shell",
				ring = 1.1,
				span = { -2.6, 1 },
				texture = "glow",
				rate = 5,
				life = { 1.2, 1.8 },
				speed = 0.3,
				dir = "up",
				spread = 20,
				size = { 0.3, 0.1 },
				alpha = { 0.1, 1 },
				light = 0.6,
				rise = 1.2,
				color = 1,
			},
			{
				at = "shell",
				ring = 1.4,
				span = { -1, 2 },
				texture = "spark",
				rate = 4,
				life = { 0.8, 1.2 },
				speed = 0.4,
				size = { 0.2, 0 },
				light = 1,
				rise = 0.8,
				color = 2,
			},
		} :: { any },
		light = { brightness = 0.9, range = 10, color = 1 },
	}),
	-- spirits of the ancestors: pale teal wisps and feathers drifting round the body
	aura_ancestorfrost = style({
		layers = {
			{
				at = "shell",
				ring = 1.3,
				span = { -2.8, 1.6 },
				texture = "dust",
				rate = 10,
				life = { 2, 3 },
				speed = 0.2,
				size = { 1, 2.2 },
				alpha = { 0.5, 1 },
				light = 0.7,
				rise = 0.7,
				color = 3,
			},
			{
				at = "shell",
				ring = 1.8,
				span = { -1.5, 2.2 },
				texture = "feather",
				rate = 4,
				life = { 2.4, 3 },
				speed = 0.2,
				size = { 0.6, 0.5 },
				rise = -0.2,
				spin = 40,
				color = 1,
			},
			{
				at = "feet",
				flat = true,
				texture = "ring",
				rate = 0.6,
				life = { 2.6, 2.6 },
				speed = 0.01,
				dir = "up",
				spread = 0,
				size = { 3, 5 },
				alpha = { 0.4, 1 },
				color = 1,
			},
		} :: { any },
		light = { brightness = 1.1, range = 9, color = 1 },
	}),
	-- snow falling round the character from over the head, a ring of ice standing round the feet
	aura_s1_winterheart = style({
		layers = {
			{
				at = "above",
				ring = 2,
				texture = "snowflake",
				rate = 18,
				life = { 2, 2.6 },
				speed = 0.4,
				dir = "down",
				spread = 20,
				size = { 0.38, 0.3 },
				rise = -0.8,
				spin = 60,
				color = 1,
			},
			{
				at = "feet",
				ring = 1.6,
				edge = true,
				texture = "iceShard",
				rate = 10,
				life = { 1.2, 1.6 },
				speed = 0.3,
				dir = "up",
				spread = 5,
				size = { 0.5, 0.3 },
				locked = true,
				color = 2,
			},
			{
				at = "feet",
				flat = true,
				texture = "glow",
				rate = 0.8,
				life = { 2, 2 },
				speed = 0.01,
				dir = "up",
				spread = 0,
				size = { 3.5, 4.5 },
				alpha = { 0.5, 1 },
				color = 2,
			},
		} :: { any },
		light = { brightness = 1.2, range = 9, color = 2 },
	}),

	-- Trails (only while running) ---------------------------------------------------------------------------------
	-- sparks spraying from the steps and falling back, a few twinkles
	trail_spark = style({
		run = true,
		walk = {
			needs = { "hotStep", "sparkShard" },
			life = 1.2,
			side = 0.5,
			loose = { least = 40, turn = 140, size = 0.15 }, -- no two breaks in a row lie the same way
			-- the ground cracks white-hot, stays amber for most of its life and leaves a burn
			marks = {
				{
					texture = "glow",
					size = 2.7,
					long = 1.3,
					pop = 1,
					colors = { "#14110D" },
					alpha = 0.25,
					light = 0,
					fade = 0.72,
					lift = 0.03,
					soft = true,
				},
				{ -- the edges of the burn still glow as the amber goes out
					texture = "hotStep",
					size = 3.45,
					long = 1.2,
					pop = 1,
					colors = { "#8A5720" },
					alpha = 0.7,
					light = 0.6,
					fade = 0.9,
					wake = 0.68,
					lift = 0.045,
				},
				{
					texture = "hotStep",
					size = 3.15,
					long = 1.2,
					pop = 1.2,
					colors = { "#120F0B" }, -- burnt earth: dark on grass and on stone
					alpha = 0.05,
					light = 0,
					fade = 0.78,
					lift = 0.05,
				},
				{
					texture = "glow",
					size = 2.8,
					pop = 1.3,
					colors = { "#FFB23A", "#F08A24" },
					alpha = 0.5,
					light = 0.9,
					fade = 0.05,
					gone = 0.7,
					lift = 0.06,
					soft = true,
				},
				{
					texture = "hotStep",
					size = 3,
					long = 1.2,
					pop = 1.2,
					colors = { "#FFF6D8", "#FFC24E", "#FFA631", "#F58A1E", "#E8741A" }, -- white-hot, then amber
					alpha = 0,
					light = 0.55,
					fade = 0.55,
					gone = 0.86,
					lift = 0.07,
					flash = 1.8,
				},
			} :: { any },
			sparks = {
				count = 4,
				low = 2,
				up = { 5, 8.4 },
				side = 5.4,
				back = { -3.2, 4.8 },
				gravity = 31,
				bounce = 0.58,
				keep = 0.7,
				texture = "sparkShard",
				size = { 0.31, 1.1 }, -- the splinter itself is under a half of the picture's height
				colors = { "#FFFFFF", "#FFFFFF", "#FFD9A0", "#FFA23C" },
				tail = { life = 0.24, width = 0.19, color = "#FF9A2A", alpha = 0.15 },
				hit = {
					at = "heels",
					texture = "star",
					life = { 0.16, 0.24 },
					speed = 0.01,
					size = { 0.7, 0.1 },
					color = 1,
				},
			},
			layers = {
				{
					at = "heels",
					texture = "glow",
					rate = 6,
					life = { 0.5, 0.8 },
					speed = 1,
					dir = "up",
					spread = 40,
					size = { 0.16, 0 },
					rise = 1,
					color = 2,
				},
			} :: { any },
		},
		layers = {
			{
				at = "heels",
				texture = "spark",
				rate = 40,
				life = { 0.5, 0.9 },
				speed = 5,
				dir = "up",
				spread = 50,
				size = { 0.35, 0 },
				rise = -14,
				color = 3,
			},
			{
				at = "heels",
				texture = "star",
				rate = 8,
				life = { 0.4, 0.7 },
				speed = 1,
				size = { 0.5, 0 },
				color = 1,
			},
		} :: { any },
	}),
	-- a violet mist left in the steps, spreading and fading, a soft glow on the ground
	trail_mist = style({
		run = true,
		walk = {
			needs = { "mistPool", "mistRiver", "mistShade" },
			life = 1.7,
			side = 0.5,
			loose = { turn = 7, size = 0.05 },
			-- one river of mist along the ground, a bank that winds into itself at every step
			bands = {
				{
					texture = "mistRiver",
					width = 2.7,
					colors = { "#E4DEFF", "#B8B0FF", "#6F63DC" },
					alpha = 0.14,
					light = 0.12, -- it covers: seen on grass by day
					fade = 0.35,
					lift = 0.05,
					draw = 0.25,
					ends = 0.22,
					edge = 1.3,
					tip = 0.4,
				},
			} :: { any },
			marks = {
				{
					texture = "glow",
					size = 3,
					long = 2,
					pop = 0.6,
					settle = 0.35,
					colors = { "#4A3FA8", "#2C2570" },
					alpha = 0.45,
					light = 0.35,
					fade = 0.35,
					lift = 0.03,
					soft = true,
				},
				{
					texture = "mistPool",
					size = 2.25,
					long = 1.5, -- 3.4 studs along the run
					pop = 0.65,
					settle = 0.45,
					spin = 14, -- more would turn it across the river
					colors = { "#E4DEFF", "#B8B0FF", "#6F63DC" },
					alpha = 0.06,
					light = 0.12,
					fade = 0.35,
					lift = 0.07,
				},
			} :: { any },
			-- and out of it, on either side, a shade that glides after the runner with its hand held out
			stands = {
				{
					texture = "mistShade",
					width = 1.95,
					height = 2.04,
					vary = 0.25,
					tilt = 14,
					out = 0.95,
					back = 1.6,
					inwards = true,
					every = 2,
					first = 0,
					delay = 0.16,
					grow = 0.4,
					over = 0.1,
					sink = -0.15, -- drawn out as it goes
					rise = 0.4,
					follow = 2.4,
					sway = 0.18,
					colors = { "#FFFFFF", "#CFC8FF" },
					alpha = 0,
					light = 0.08,
					fade = 0.45,
				},
				{
					texture = "mistShade",
					width = 1.75,
					height = 1.95,
					vary = 0.25,
					tilt = 14,
					out = 1.2,
					back = 1.8,
					inwards = true,
					every = 2,
					first = 1,
					delay = 0.26,
					grow = 0.4,
					over = 0.1,
					sink = -0.15,
					rise = 0.5,
					follow = 2,
					sway = 0.18,
					colors = { "#EDE8FF", "#B8B0FF" },
					alpha = 0,
					light = 0.08,
					fade = 0.4,
					soft = true,
				},
			} :: { any },
			layers = {
				{
					at = "heels",
					texture = "dust",
					rate = 5,
					life = { 1, 1.5 },
					speed = 0.6,
					dir = "up",
					spread = 60,
					size = { 0.8, 2 },
					alpha = { 0.6, 1 },
					light = 0.4,
					rise = 0.3,
					color = 1,
				},
				{
					at = "heels",
					texture = "spark",
					rate = 5,
					life = { 0.8, 1.3 },
					speed = 0.9,
					dir = "up",
					spread = 40,
					size = { 0.28, 0 },
					rise = 0.8,
					color = 1,
				},
			} :: { any },
		},
		layers = {
			{
				at = "heels",
				texture = "dust",
				rate = 16,
				life = { 1.6, 2.4 },
				speed = 0.3,
				size = { 1, 2.8 },
				alpha = { 0.45, 1 },
				light = 0.5,
				rise = 0.2,
				color = 3,
			},
			{
				at = "heels",
				flat = true,
				texture = "glow",
				rate = 4,
				life = { 1.6, 1.6 },
				speed = 0.01,
				dir = "up",
				spread = 0,
				size = { 1.4, 1.1 },
				alpha = { 0.3, 1 },
				color = 2,
			},
		} :: { any },
	}),
	-- snowflakes thrown up by the steps, twirling down
	trail_vip_snowfall = style({
		run = true,
		layers = {
			{
				at = "heels",
				texture = "snowflake",
				rate = 22,
				life = { 1.6, 2.4 },
				speed = 1.6,
				dir = "up",
				spread = 60,
				size = { 0.4, 0.25 },
				rise = -0.9,
				spin = 90,
				color = 3,
			},
			{
				at = "heels",
				texture = "star",
				rate = 6,
				life = { 0.5, 0.8 },
				speed = 0.6,
				size = { 0.35, 0 },
				color = 1,
			},
		} :: { any },
	}),
	-- start-R02 (the level 7 gift, Data/Tutorial.GIFTS): Mira's scouts, a few dry leaves kicked up and a low road dust,
	-- quiet next to the bought trails
	trail_scout = style({
		run = true,
		layers = {
			{
				at = "heels",
				texture = "leafOne",
				rate = 5,
				life = { 1.2, 1.8 },
				speed = 1,
				dir = "back",
				spread = 40,
				size = { 0.35, 0.25 },
				rise = -1.8,
				spin = 160,
				light = 0.05,
				color = 1,
			},
			{
				at = "heels",
				texture = "dust",
				rate = 10,
				life = { 0.8, 1.3 },
				speed = 0.4,
				size = { 0.6, 1.6 },
				alpha = { 0.6, 1 },
				rise = 0.1,
				color = 2,
			},
		} :: { any },
	}),
	-- green leaves and little white flowers springing from the steps
	trail_vip_thaw = style({
		run = true,
		walk = {
			needs = { "meltPatch", "meltStream", "springDrops", "springCrocus" },
			life = 1.6,
			side = 0.55,
			loose = { turn = 25, size = 0.08 },
			-- the snow opens under the step: wet earth, melt water, grass
			bands = { -- a trickle of melt water from step to step
				{
					texture = "meltStream",
					width = 1.8,
					colors = { "#FFFFFF" },
					alpha = 0,
					light = 0,
					fade = 0.55,
					lift = 0.065, -- the water cuts through the snow round a step
					draw = 0.3,
					ends = 0.2,
					edge = 1.2,
					tip = 0.3,
					influence = 0.26,
				},
			} :: { any },
			marks = {
				{
					texture = "glow",
					size = 3.9,
					pop = 0.5,
					settle = 0.4,
					colors = { "#12170F" }, -- wet ground round it, not a halo
					alpha = 0.5,
					light = 0,
					fade = 0.3,
					lift = 0.03,
					soft = true,
				},
				{
					texture = "meltPatch",
					size = 3,
					long = 1.2,
					pop = 0.35,
					settle = 0.32,
					colors = { "#FFFFFF" },
					alpha = 0,
					light = 0,
					fade = 0.62,
					lift = 0.06,
					influence = 0.26, -- a fifth darker by night
				},
			} :: { any },
			stands = {
				{
					texture = "springCrocus",
					width = 1.8,
					height = 1.8,
					vary = 0.08,
					influence = 0.3,
					out = 0.45,
					back = 0.05,
					every = 2,
					first = 0,
					delay = 0.1,
					grow = 0.34,
					over = 0.06,
					sink = 0.5,
					rise = 0,
					follow = 0,
					sway = 0.05,
					colors = { "#FFFFFF" },
					alpha = 0,
					light = 0,
					fade = 0.68,
				},
				{
					texture = "springDrops",
					width = 1.94,
					height = 1.94,
					vary = 0.08,
					influence = 0.3,
					out = 0.45,
					back = 0.05,
					every = 2,
					first = 1,
					delay = 0.1,
					grow = 0.34,
					over = 0.06,
					sink = 0.5,
					rise = 0,
					follow = 0,
					sway = 0.05,
					colors = { "#FFFFFF" },
					alpha = 0,
					light = 0,
					fade = 0.68,
				},
			} :: { any },
			bursts = {
				{
					at = "step",
					count = 1,
					layer = { -- the ring that runs over the melt water
						at = "heels",
						flat = true,
						texture = "ring",
						life = { 0.6, 0.6 },
						speed = 0.01,
						dir = "up",
						spread = 0,
						size = { 0.4, 1.9 },
						alpha = { 0.55, 1 },
						color = 2,
					},
				},
				{
					at = "step",
					count = 3,
					layer = { -- drops
						at = "heels",
						texture = "glow",
						life = { 0.4, 0.55 },
						speed = 6,
						dir = "up",
						spread = 32,
						size = { 0.24, 0.12 },
						rise = -20,
						color = 2,
					},
				},
				{
					at = "fade",
					every = 2,
					first = 0,
					color = "#B79AE2", -- crocus
					count = 3,
					layer = {
						at = "heels",
						texture = "petal",
						life = { 0.9, 1.3 },
						speed = 2.2,
						dir = "up",
						spread = 45,
						size = { 0.35, 0.28 },
						rise = -1,
						spin = 140,
						light = 0.7,
						color = 2,
					},
				},
				{
					at = "fade",
					every = 2,
					first = 1,
					color = "#EEF4F2", -- snowdrop
					count = 3,
					layer = {
						at = "heels",
						texture = "petal",
						life = { 0.9, 1.3 },
						speed = 2.2,
						dir = "up",
						spread = 45,
						size = { 0.35, 0.28 },
						rise = -1,
						spin = 140,
						light = 0.7,
						color = 2,
					},
				},
			} :: { any },
			layers = {},
		},
		layers = {
			{
				at = "heels",
				texture = "leafOne",
				rate = 10,
				life = { 1.6, 2.2 },
				speed = 1.2,
				dir = "up",
				spread = 50,
				size = { 0.45, 0.35 },
				rise = -1.5,
				spin = 140,
				light = 0.1,
				color = 1,
			},
			{
				at = "heels",
				texture = "petal",
				rate = 6,
				life = { 1.4, 2 },
				speed = 1,
				dir = "up",
				spread = 50,
				size = { 0.3, 0.25 },
				rise = -1.2,
				spin = 120,
				light = 0.3,
				color = 2,
			},
			{
				at = "heels",
				flat = true,
				texture = "glow",
				rate = 3,
				life = { 1.2, 1.2 },
				speed = 0.01,
				dir = "up",
				spread = 0,
				size = { 1.2, 1 },
				alpha = { 0.5, 1 },
				color = 1,
			},
		} :: { any },
	}),
	-- ice crystals sprayed from the steps, snow powder and frosty rings on the ground
	trail_s1_snowdrift = style({
		run = true,
		walk = {
			needs = { "snowTrack", "snowBand", "snowHook", "snowGust" },
			life = 1.35,
			side = 0.45,
			loose = { turn = 7, size = 0.05 },
			bands = {
				{ -- low heaps, right and left in turn, a torn scatter between them: the ground shows through
					texture = "snowBand",
					width = 2.9,
					tile = 2,
					colors = { "#FFFFFF", "#E4EEFA" },
					alpha = 0,
					light = 0,
					influence = 0.2,
					fade = 0.45,
					lift = 0.05,
					draw = 0.1, -- there almost with the foot: no gap under the last print
					ends = 0.16,
					edge = 0.8,
					tip = 0.5,
				},
			} :: { any },
			marks = {
				{ -- the print is the background, the crests are what is seen
					texture = "snowTrack",
					size = 2.2,
					long = 1.5,
					pop = 0.75,
					settle = 0.16,
					colors = { "#FFFFFF", "#E4EEFA" },
					alpha = 0.2,
					light = 0,
					influence = 0.2,
					fade = 0.5,
					lift = 0.06,
					front = 2.6,
					soft = true,
				},
			} :: { any },
			stands = {
				{ -- a crest a step, to the side of its foot: from behind single hooks of snow, left and right in turn
					texture = "snowHook",
					width = 2.05,
					height = 1.12,
					out = 0.72,
					back = 0.2,
					lean = 0.6,
					every = 1,
					first = 0,
					spare = { 9, 4 },
					delay = 0.02,
					grow = 0.2,
					over = 0.05,
					sink = 0.35,
					rise = 0,
					follow = 0,
					sway = 0,
					vary = 0.07,
					tilt = 5,
					colors = { "#FFFFFF", "#EEF4FC" },
					alpha = 0,
					light = 0,
					influence = 0.15,
					fade = 0.66,
				},
				{ -- every nine steps (2.5 s of a run) a crest half as long again: the wind tears it off
					texture = "snowGust",
					width = 3.4,
					height = 1.2,
					out = 1.3,
					back = 0.2,
					lean = 0.6,
					every = 9,
					first = 4,
					delay = 0.02,
					grow = 0.24,
					over = 0.05,
					sink = 0,
					rise = 0,
					follow = 0,
					sway = 0,
					colors = { "#FFFFFF" },
					alpha = 0,
					light = 0,
					influence = 0.15,
					fade = 0.42,
					gone = 0.54,
					fling = 1.1,
				},
			} :: { any },
			bursts = {
				{ -- the heel kicks up a little snow
					at = "step",
					back = 0.3,
					count = 2,
					color = "#DDE9F6",
					layer = {
						at = "heels",
						texture = "dust",
						life = { 0.35, 0.5 },
						speed = 2,
						dir = "up",
						spread = 45,
						size = { 0.6, 1.5 },
						alpha = { 0.35, 1 },
						light = 0.1,
						color = 1,
					},
				},
				{
					at = "step",
					back = 0.3,
					count = 4,
					color = "#F4F9FF",
					layer = {
						at = "heels",
						texture = "glow",
						life = { 0.35, 0.5 },
						speed = 5,
						dir = "back",
						spread = 40,
						size = { 0.28, 0.14 },
						rise = -4,
						light = 0.3,
						color = 1,
					},
				},
				{ -- the torn crest: big flakes ...
					at = "step",
					after = 0.6,
					every = 9,
					first = 4,
					back = 0.35,
					out = 1.9,
					high = 1.15,
					count = 5,
					color = "#8CA8CE",
					layer = {
						at = "heels",
						texture = "snowflake",
						life = { 0.7, 0.95 },
						speed = 14,
						dir = "back",
						spread = 38,
						size = { 0.8, 0.6 },
						vary = 0.12,
						alpha = { 0, 1 },
						hold = 0.6,
						rise = -1.5,
						drag = 4,
						spin = 160,
						light = 0,
						influence = 0.15,
						color = 1,
					},
				},
				{ -- ... and clots of snow
					at = "step",
					after = 0.6,
					every = 9,
					first = 4,
					back = 0.35,
					out = 1.9,
					high = 1.05,
					count = 3,
					color = "#BCD0EA",
					layer = {
						at = "heels",
						texture = "glow",
						life = { 0.55, 0.8 },
						speed = 15,
						dir = "back",
						spread = 32,
						size = { 0.65, 0.4 },
						alpha = { 0, 1 },
						hold = 0.6,
						rise = -3,
						drag = 3.5,
						light = 0,
						influence = 0.15,
						color = 1,
					},
				},
			} :: { any },
			layers = {},
		},
		layers = {
			{
				at = "heels",
				texture = "iceShard",
				rate = 14,
				life = { 0.6, 1 },
				speed = 3,
				dir = "up",
				spread = 40,
				size = { 0.4, 0.2 },
				rise = -10,
				spin = 200,
				color = 1,
			},
			{
				at = "heels",
				texture = "dust",
				rate = 10,
				life = { 0.8, 1.2 },
				speed = 0.6,
				size = { 0.6, 1.6 },
				alpha = { 0.4, 1 },
				light = 0.3,
				color = 1,
			},
			{
				at = "heels",
				flat = true,
				texture = "dustRing",
				rate = 2,
				life = { 0.9, 0.9 },
				speed = 0.01,
				dir = "up",
				spread = 0,
				size = { 0.8, 2.4 },
				alpha = { 0.3, 1 },
				color = 2,
			},
		} :: { any },
	}),

	-- Weapon effects (the weapon itself glows) ----------------------------------------------------------------
	-- a blade on fire: flickering orange glow, flames licking up, embers
	weapon_flame = style({
		glow = {
			material = "Neon",
			alpha = 0.25,
			dim = 0.55,
			grow = 1.06,
			pulse = "flicker",
			color = 1,
			haft = 0.6,
			bare = 0.7,
		},
		layers = {
			{
				at = "blade",
				texture = "fire",
				rate = 22,
				life = { 0.35, 0.6 },
				speed = 1,
				dir = "up",
				spread = 20,
				size = { 0.7, 0.2 },
				alpha = { 0.1, 1 },
				rise = 3,
				color = 3,
				flare = 1.4,
				lean = 26,
			},
			{
				at = "blade",
				texture = "spark",
				rate = 7,
				life = { 0.6, 1 },
				speed = 1.5,
				dir = "up",
				spread = 40,
				size = { 0.2, 0 },
				rise = 3,
				color = 2,
				flare = 1.6,
			},
			-- the heat round it, seen past the wearer's shoulder when a short blade is not
			{
				at = "blade",
				texture = "glow",
				rate = 2,
				life = { 1, 1.2 },
				speed = 0.01,
				size = { 1.4, 1.9 },
				alpha = { 0.45, 1 },
				locked = true,
				color = 1,
				flare = 1.4,
			},
		} :: { any },
		light = { brightness = 2, range = 9, color = 1 },
	}),
	-- the frozen weapon: a great snowflake in two layers turns round it and locks (Data/WeaponFx); white glints jump from its
	-- heart, frost dust drifts over the pale glowing blade
	weapon_frost = style({
		glow = {
			material = "Neon",
			alpha = 0.5,
			dim = 0.68,
			grow = 1.05,
			pulse = "breathe",
			color = 1,
			edge = "#E4FCFF",
		},
		layers = {
			{
				at = "blade",
				texture = "star",
				rate = 7,
				life = { 0.4, 0.7 },
				speed = 0.3,
				size = { 0.55, 0 },
				spin = 60,
				color = 2,
			},
			{
				at = "blade",
				sign = true,
				texture = "star",
				rate = 5,
				life = { 0.6, 0.9 },
				speed = 2.4,
				size = { 0.32, 0 },
				drag = 2,
				color = 1,
			},
			{
				at = "blade",
				sign = true,
				texture = "glow",
				rate = 2,
				life = { 1, 1.2 },
				speed = 0.01,
				size = { 1.3, 1.9 },
				alpha = { 0.62, 1 },
				locked = true,
				color = 1,
			},
		} :: { any },
		light = { brightness = 2, range = 9, color = 1 },
	}),

	-- a holy blade: two wings of light at the guard (Data/WeaponFx) that fold, and beat wide open every four seconds; a golden
	-- sun behind them; warm white light over the blade, thin enough to leave its carving to see, and a rim of gold
	weapon_holy = style({
		glow = {
			material = "Neon",
			alpha = 0.35,
			dim = 0.45,
			grow = 1.05,
			pulse = "breathe",
			color = 1,
			tone = "#FFF0CC",
			edge = "#FFB938",
		},
		layers = {
			{
				at = "blade",
				sign = true,
				texture = "rays",
				rate = 1,
				life = { 2, 2 },
				speed = 0.01,
				size = { 2.6, 3.2 },
				alpha = { 0.25, 1 },
				hold = 0.5,
				light = 0.55,
				spin = 24,
				locked = true,
				keep = true,
				color = 1,
				tone = "#FFC45A",
			},
			{
				at = "blade",
				texture = "feather",
				rate = 2,
				life = { 1.2, 1.7 },
				speed = 0.5,
				size = { 0.42, 0.3 },
				light = 1,
				rise = -0.9,
				spin = 80,
				color = 1,
				tone = "#FFF3D2",
			},
			-- a warm haze along the whole weapon
			{
				at = "blade",
				texture = "glow",
				rate = 6,
				life = { 0.8, 1 },
				speed = 0.01,
				size = { 0.48, 0.66 },
				alpha = { 0.6, 1 },
				locked = true,
				color = 1,
				tone = "#FFD27A",
			},
			{
				at = "blade",
				texture = "glow",
				rate = 6,
				life = { 1, 1.4 },
				speed = 0.2,
				size = { 0.45, 0 },
				rise = 0.8,
				color = 1,
			},
		} :: { any },
		marks = {
			{
				texture = "rays",
				rate = 0.6,
				life = { 2.1, 2.5 },
				speed = 0.01,
				size = { 0.75, 0.9 },
				alpha = { 0.05, 1 },
				hold = 0.55,
				spin = 24,
				locked = true,
				color = 1,
				tone = "#FFC45A",
			},
		} :: { any },
		light = { brightness = 2, range = 10, color = 1 },
	}),

	-- starlight: a moving night-sky shimmer over the blade and twinkling stars
	weapon_vip_starlight = style({
		glow = { material = "ForceField", alpha = 0, dim = 0, grow = 1.07, pulse = "steady", color = 1 },
		layers = {
			{
				at = "blade",
				texture = "star",
				lead = true,
				behind = 1.6,
				rate = 12,
				life = { 0.5, 0.9 },
				speed = 0.2,
				size = { 0.4, 0 },
				color = 2,
			},
			{
				at = "blade",
				texture = "glow",
				lead = true,
				behind = 1.6,
				rate = 4,
				life = { 0.8, 1.2 },
				speed = 0.1,
				size = { 0.9, 0.4 },
				alpha = { 0.5, 1 },
				color = 1,
			},
		} :: { any },
		light = { brightness = 1.4, range = 8, color = 1 },
	}),
	-- the gladiator's edge: a duel of bronze blades at white heat beside the weapon (Data/WeaponFx): they circle and strike;
	-- sparks from the blow, embers off the hot metal
	weapon_gladiator = style({
		glow = {
			material = "Neon",
			alpha = 0.15,
			dim = 0.35,
			grow = 1.05,
			pulse = "beat",
			color = 1,
			tone = "#FFC45A",
			edge = "#FFF4DA",
		},
		layers = {
			{
				at = "blade",
				sign = true,
				texture = "spark",
				rate = 16,
				life = { 0.35, 0.65 },
				speed = 5,
				size = { 0.42, 0 },
				rise = -14,
				color = 2,
			},
			{
				at = "blade",
				texture = "glow",
				rate = 8,
				life = { 0.7, 1.2 },
				speed = 0.5,
				size = { 0.26, 0 },
				rise = 1.6,
				color = 1,
				tone = "#FF7A24",
			},
		} :: { any },
		marks = {
			{
				texture = "hitStar",
				rate = 0.7,
				life = { 1.6, 2 },
				speed = 0.01,
				size = { 0.62, 0.3 },
				alpha = { 0, 1 },
				hold = 0.5,
				spin = 60,
				locked = true,
				color = 1,
				tone = "#FFC45A",
			},
		} :: { any },
		light = { brightness = 2, range = 9, color = 1 },
	}),

	-- a star blade: its glow shifting between gold and sky blue, stars popping round it
	weapon_arenastar = style({
		swing = "#55E6EE",
		glow = { material = "Neon", alpha = 0.3, dim = 0.45, grow = 1.06, pulse = "shift", color = 1 },
		layers = {
			{
				at = "blade",
				texture = "hitStar",
				lead = true,
				behind = 1.4,
				rate = 4,
				life = { 0.35, 0.5 },
				speed = 0.05,
				size = { 0.2, 1.4 },
				color = 2,
			},
			{
				at = "blade",
				texture = "star",
				lead = true,
				behind = 1.4,
				rate = 8,
				life = { 0.5, 0.8 },
				speed = 0.4,
				size = { 0.35, 0 },
				color = 1,
			},
		} :: { any },
		light = { brightness = 1.8, range = 9, color = 1 },
	}),
	-- 2026-12-15 arena_ranking_wdr: the Grandmaster's weapon (a season reward only): a violet shimmer beating on the
	-- weapon, a whirl of light round the blade and dark sparks
	weapon_arena_grandmaster = style({
		spots = 2,
		glow = { material = "ForceField", alpha = 0.15, dim = 0.4, grow = 1.08, pulse = "beat", color = 1 },
		layers = {
			{
				at = "blade",
				texture = "swirl",
				lead = true,
				calm = true,
				behind = 1.3,
				rate = 3,
				life = { 0.6, 0.9 },
				speed = 0.1,
				size = { 0.8, 1.2 },
				alpha = { 0.55, 1 },
				spin = 120,
				color = 2,
				tone = "#C58CFF",
			},
			{
				at = "blade",
				texture = "darkSpark",
				lead = true,
				rate = 8,
				life = { 0.3, 0.5 },
				speed = 0.6,
				size = { 0.35, 0 },
				color = 1,
			},
		} :: { any },
		marks = {
			{
				texture = "swirl",
				rate = 0.6,
				life = { 2, 2.4 },
				speed = 0.01,
				size = { 0.55, 0.8 },
				alpha = { 0.5, 1 },
				hold = 0.5,
				spin = 120,
				locked = true,
				color = 2,
				tone = "#C58CFF",
			},
		} :: { any },
		light = { brightness = 1.6, range = 9, color = 1 },
	}),
	-- rime: a frosted white blade, snow falling from it, cold smoke
	weapon_s1_rime = style({
		glow = { material = "Ice", alpha = 0.2, dim = 0.2, grow = 1.1, pulse = "steady", color = 1 },
		layers = {
			{
				at = "blade",
				texture = "snowflake",
				lead = true,
				behind = 1.6,
				rate = 10,
				life = { 1, 1.4 },
				speed = 0.3,
				dir = "down",
				spread = 40,
				size = { 0.3, 0.25 },
				rise = -1,
				hidden = 0.95,
				few = 4,
				spin = 60,
				color = 2,
			},
			{
				at = "blade",
				texture = "dust",
				rate = 6,
				life = { 1, 1.4 },
				speed = 0.2,
				size = { 0.4, 1.2 },
				alpha = { 0.6, 1 },
				light = 0.3,
				rise = -0.6,
				color = 1,
			},
		} :: { any },
		light = { brightness = 1, range = 7, color = 2 },
	}),
	-- Q-fabula (2026-12-15): the Thorn of Vael in three stages. The shaft: a green-gold breath, single thorn leaves
	-- drifting off the haft
	weapon_thorn_shaft = style({
		swing = "#B4EE8E",
		glow = {
			material = "Neon",
			alpha = 0.5,
			dim = 0.6,
			grow = 1.05,
			pulse = "breathe",
			color = 1,
			tone = "#80BF66",
			haft = 0.75,
			bare = 0.75,
		},
		layers = {
			{
				at = "blade",
				texture = "leafOne",
				lead = true,
				behind = 1.6,
				rate = 5,
				life = { 1, 1.6 },
				speed = 0.4,
				dir = "down",
				spread = 30,
				size = { 0.35, 0.2 },
				prod = 1.6,
				tone = "#D8FFA4",
				hidden = 1.45,
				color = 1,
			},
			{
				at = "blade",
				texture = "glow",
				lead = true,
				behind = 1.6,
				rate = 3,
				life = { 0.8, 1.2 },
				speed = 0.1,
				size = { 0.8, 0.3 },
				hidden = 1.15,
				alpha = { 0.6, 1 },
				color = 2,
			},
		} :: { any },
		light = { brightness = 1.4, range = 7, color = 1 },
	}),
	-- the spearhead: three great shards of blue ice make a head of their own over the tip (Data/WeaponFx), burst apart round
	-- a gold vein and slam shut every 2.6 s; gold sparks from the crack, cold breath off the ice
	weapon_thorn_head = style({
		glow = { material = "Ice", alpha = 0.2, dim = 0.35, grow = 1.07, pulse = "flicker", color = 1 },
		layers = {
			{
				at = "blade",
				sign = true,
				texture = "spark",
				rate = 9,
				life = { 0.45, 0.8 },
				speed = 2.6,
				size = { 0.34, 0 },
				rise = -3,
				color = 2,
			},
			{
				at = "blade",
				texture = "dust",
				rate = 5,
				life = { 0.9, 1.3 },
				speed = 0.3,
				size = { 0.4, 1 },
				alpha = { 0.6, 1 },
				light = 0.3,
				rise = -0.8,
				color = 1,
			},
		} :: { any },
		marks = {
			{
				texture = "star",
				rate = 0.42,
				life = { 2.4, 3 },
				speed = 0.01,
				size = { 0.55, 0.3 },
				alpha = { 0, 1 },
				hold = 0.5,
				spin = 40,
				locked = true,
				color = 2,
			},
		} :: { any },
		light = { brightness = 1.6, range = 8, color = 1 },
	}),
	-- the Thorn whole and sworn: gold shifting to ice light, petals of the queen's rose and rays
	weapon_thorn_whole = style({
		swing = "#F2CE68",
		glow = { material = "Neon", alpha = 0.2, dim = 0.5, grow = 1.07, pulse = "shift", color = 1 },
		layers = {
			{
				at = "blade",
				texture = "petal",
				lead = true,
				behind = 1.6,
				rate = 7,
				life = { 0.9, 1.4 },
				speed = 0.5,
				dir = "up",
				spread = 35,
				size = { 0.4, 0.2 },
				color = 1,
			},
			{
				at = "blade",
				texture = "rays",
				behind = 1.6,
				rate = 2,
				life = { 1, 1.4 },
				speed = 0,
				size = { 1, 0.6 },
				alpha = { 0.6, 1 },
				color = 2,
			},
		} :: { any },
		light = { brightness = 2, range = 10, color = 1 },
	}),

	-- powroty/przepustka 2026-12-15: the season pass 2.0 looks (Data/Seasons) -------------------------------------------
	-- frost mist: cold smoke wrapping the body, snowflakes rising from the feet, a pale glow in the chest
	aura_s1_frostmist = style({
		layers = {
			{
				at = "shell",
				ring = 1.3,
				span = { -2.6, 1.2 },
				texture = "smoke",
				rate = 8,
				life = { 2, 2.8 },
				speed = 0.2,
				size = { 1.6, 2.6 },
				alpha = { 0.6, 1 },
				light = 0.2,
				rise = 0.15,
				color = 1,
			},
			{
				at = "feet",
				ring = 1.2,
				texture = "snowflake",
				rate = 10,
				life = { 1.4, 2 },
				speed = 0.5,
				dir = "up",
				spread = 25,
				size = { 0.3, 0.15 },
				rise = 0.6,
				spin = 80,
				color = 2,
			},
			{
				at = "core",
				texture = "glow",
				rate = 2,
				life = { 1.6, 2 },
				speed = 0.05,
				size = { 2.2, 3 },
				alpha = { 0.7, 1 },
				color = 2,
			},
		} :: { any },
	}),
	-- season stars of Frost: stars falling from over the head, snowflakes circling, a ring on the ground
	aura_s1_starfrost = style({
		layers = {
			{
				at = "above",
				ring = 1.8,
				texture = "star",
				rate = 12,
				life = { 1.6, 2.2 },
				speed = 0.4,
				dir = "down",
				spread = 15,
				size = { 0.34, 0.1 },
				rise = -0.6,
				spin = 90,
				color = 1,
			},
			{
				at = "shell",
				ring = 1.5,
				span = { -2.4, 1.8 },
				texture = "snowflake",
				rate = 12,
				life = { 1.2, 1.8 },
				speed = 0.2,
				size = { 0.28, 0 },
				spin = 60,
				color = 2,
			},
			{
				at = "feet",
				flat = true,
				texture = "ring",
				rate = 0.7,
				life = { 1.8, 1.8 },
				speed = 0.01,
				dir = "up",
				spread = 0,
				size = { 1.5, 4.5 },
				alpha = { 0.3, 1 },
				color = 1,
			},
		} :: { any },
		light = { brightness = 0.8, range = 8, color = 1 },
	}),
	-- dusk mist: violet smoke at the feet, a slow swirl round the body, a dim glow spreading over the ground
	aura_s2_duskmist = style({
		layers = {
			{
				at = "feet",
				ring = 1.4,
				texture = "smoke",
				rate = 10,
				life = { 1.8, 2.6 },
				speed = 0.3,
				dir = "up",
				spread = 40,
				size = { 1.2, 2.4 },
				alpha = { 0.5, 1 },
				light = 0.2,
				rise = 0.3,
				color = 1,
			},
			{
				at = "shell",
				ring = 1.4,
				span = { -2, 1.5 },
				texture = "swirl",
				rate = 3,
				life = { 1.6, 2 },
				speed = 0.1,
				size = { 1.4, 2 },
				alpha = { 0.5, 1 },
				spin = 45,
				color = 3,
			},
			{
				at = "feet",
				flat = true,
				texture = "glow",
				rate = 0.8,
				life = { 2.2, 2.2 },
				speed = 0.01,
				dir = "up",
				spread = 0,
				size = { 3, 4.5 },
				alpha = { 0.5, 1 },
				color = 2,
			},
		} :: { any },
	}),
	-- heart of the night: moon rays behind the back, dark sparks round the body, a circle of runes under the feet
	aura_s2_nightheart = style({
		layers = {
			{
				at = "back",
				texture = "rays",
				rate = 1.5,
				life = { 2, 2.4 },
				speed = 0.01,
				size = { 3.2, 3.8 },
				alpha = { 0.5, 1 },
				spin = 12,
				locked = true,
				color = 2,
			},
			{
				at = "shell",
				ring = 1.4,
				span = { -2.6, 2 },
				texture = "darkSpark",
				rate = 16,
				life = { 1, 1.6 },
				speed = 0.3,
				size = { 0.34, 0 },
				rise = 0.4,
				color = 1,
			},
			{
				at = "feet",
				flat = true,
				texture = "magicCircle",
				rate = 0.5,
				life = { 2.6, 2.6 },
				speed = 0.01,
				dir = "up",
				spread = 0,
				size = { 4, 4.4 },
				alpha = { 0.4, 1 },
				locked = true,
				spin = 20,
				color = 1,
			},
		} :: { any },
		light = { brightness = 1, range = 9, color = 2 },
	}),
	-- a starry night: a halo of stars, sparks drifting down from over the head, a soft glow round the body
	aura_s2_starnight = style({
		layers = {
			{
				at = "head",
				ring = 1,
				edge = true,
				texture = "star",
				rate = 12,
				life = { 0.8, 1.2 },
				speed = 0.1,
				size = { 0.32, 0 },
				locked = true,
				color = 1,
			},
			{
				at = "above",
				ring = 2,
				texture = "spark",
				rate = 14,
				life = { 1.4, 2 },
				speed = 0.3,
				dir = "down",
				spread = 20,
				size = { 0.26, 0 },
				rise = -0.5,
				color = 2,
			},
			{
				at = "shell",
				ring = 1.2,
				span = { -2, 1.6 },
				texture = "glow",
				rate = 4,
				life = { 1.4, 2 },
				speed = 0.1,
				size = { 1, 1.6 },
				alpha = { 0.6, 1 },
				color = 3,
			},
		} :: { any },
	}),
	-- aurora: a streak of green and violet light from the steps with sparks in it
	trail_s1_aurora = style({
		run = true,
		walk = {
			needs = { "aurora" },
			life = 1,
			side = 0.5,
			-- 2026-12-24 (Play review: weak, too high, a green haze over everything): the level-up's fuller curtain at the
			-- calves, in deep colours that cover (`light` near 0: nothing is added to the ground or feeds the bloom)
			curtains = {
				{
					side = -0.75,
					low = 0,
					height = 1.4,
					behind = 0.7,
					sway = 0.6,
					wave = 9,
					phase = 0,
					texture = "aurora",
					tile = 5,
					colors = { "#4CE6B0", "#0FAE84", "#0A8288" },
					alpha = 0,
					light = 0.12,
					life = 1.15,
					clear = 0.02,
				},
				{
					side = 0.75,
					low = 0,
					height = 1.3,
					behind = 0.7,
					sway = 0.6,
					wave = 7.6,
					phase = 0.45,
					texture = "aurora",
					tile = 4,
					colors = { "#86D4FF", "#3390F0", "#3A55D8" },
					alpha = 0,
					light = 0.12,
					life = 1.15,
					clear = 0.02,
				},
			} :: { any },
			layers = {
				{
					at = "heels",
					texture = "star",
					rate = 12,
					life = { 0.6, 1 },
					speed = 0.7,
					dir = "up",
					spread = 60,
					size = { 0.34, 0 },
					rise = 0.4,
					spin = 60,
					light = 0.4,
					color = 1,
				},
				{
					at = "heels",
					texture = "snowflake",
					rate = 5,
					life = { 0.8, 1.2 },
					speed = 0.8,
					dir = "up",
					spread = 60,
					size = { 0.4, 0.2 },
					rise = -0.4,
					spin = 90,
					light = 0.4,
					color = 2,
				},
			} :: { any },
		},
		layers = {
			{
				at = "heels",
				texture = "trailStreak",
				rate = 16,
				life = { 0.6, 0.9 },
				speed = 0.3,
				dir = "back",
				spread = 10,
				size = { 0.7, 0.2 },
				alpha = { 0.2, 1 },
				squash = -1,
				color = 3,
			},
			{
				at = "heels",
				texture = "spark",
				rate = 10,
				life = { 0.5, 0.8 },
				speed = 1.5,
				dir = "up",
				spread = 40,
				size = { 0.25, 0 },
				rise = 1,
				color = 2,
			},
		} :: { any },
	}),
	-- wolf tracks: dust kicked from the paws and a print of dust left on the ground
	trail_s2_pawprints = style({
		run = true,
		walk = {
			needs = { "paw", "pawShade" },
			life = 1.5,
			side = 0.6,
			loose = { turn = 8, size = 0.1 },
			pack = {
				{ side = -2.6, back = 1.2, after = 4, size = 0.8, seen = 0.62, dull = 0.72 },
				{ side = 2.7, back = 2.4, after = 9, size = 0.8, seen = 0.62, dull = 0.72 },
			},
			marks = {
				{
					texture = "glow",
					size = 3,
					long = 1.2,
					pop = 1.2,
					colors = { "#8C74F0", "#5A48C0" },
					alpha = 0.55,
					light = 0.9,
					fade = 0.2,
					lift = 0.03,
					soft = true,
				},
				{
					texture = "pawShade",
					size = 2.06,
					long = 1.35,
					pop = 1,
					colors = { "#1A1430" },
					alpha = 0.1,
					light = 0,
					fade = 0.55,
					lift = 0.04,
					soft = true,
				},
				{
					texture = "paw",
					size = 1.95,
					long = 1.35,
					pop = 1.35,
					colors = { "#F2EEFF", "#BFB2FF", "#7A62E0" },
					alpha = 0,
					light = 0.5,
					fade = 0.5,
					lift = 0.07,
					flash = 1.7,
				},
			} :: { any },
			bursts = {
				{
					at = "step",
					back = 0.9, -- behind the heel, never over the print
					count = 2,
					layer = {
						at = "heels",
						texture = "dust",
						life = { 0.45, 0.7 },
						speed = 2.6,
						dir = "back",
						spread = 28,
						size = { 0.4, 1 },
						alpha = { 0.45, 1 },
						light = 0.1,
						rise = 0.6,
						color = 1,
					},
				},
				{
					at = "fade",
					count = 2,
					layer = {
						at = "heels",
						texture = "spark",
						life = { 0.5, 0.8 },
						speed = 0.5,
						dir = "up",
						spread = 30,
						size = { 0.3, 0 },
						rise = 1.2,
						color = 1,
					},
				},
			} :: { any },
			layers = {},
		},
		layers = {
			{
				at = "heels",
				texture = "dust",
				rate = 12,
				life = { 0.7, 1 },
				speed = 1,
				dir = "back",
				spread = 50,
				size = { 0.5, 1.2 },
				alpha = { 0.4, 1 },
				light = 0.2,
				color = 1,
			},
			{
				at = "heels",
				flat = true,
				texture = "dustRing",
				rate = 3,
				life = { 1.4, 1.4 },
				speed = 0.01,
				dir = "up",
				spread = 0,
				size = { 0.6, 1 },
				alpha = { 0.3, 1 },
				color = 2,
			},
		} :: { any },
	}),
	-- a night aurora: a soft ribbon behind the steps, stars falling out of it, a violet glow on the ground
	trail_s2_aurora = style({
		run = true,
		walk = {
			needs = { "nightVeil", "starThread" },
			life = 1.5,
			side = 0.5,
			links = {
				out = 0.45,
				wander = 0.35,
				high = 0.65,
				line = { texture = "starThread", width = 0.2, color = "#FFFFFF", alpha = 0, light = 0.5 },
				veil = {
					texture = "nightVeil",
					height = 1.5,
					tile = 5.4,
					color = "#E07CD8",
					alpha = 0,
					light = 0.22, -- it covers: seen on grass by day
					bright = 1.15,
				},
				draw = 0.1,
				branch = 3,
				star = { size = 0.95, glow = 1.35, color = "#FFFFFF", glowColor = "#D08FE0" },
				sizes = { 0.75, 1.3, 0.95, 1.15, 0.7 },
				reach = 8,
			},
			layers = {
				{
					at = "heels",
					texture = "star",
					rate = 6,
					life = { 0.7, 1.1 },
					speed = 0.8,
					dir = "up",
					spread = 70,
					size = { 0.45, 0 },
					rise = -0.8,
					spin = 120,
					color = 1,
				},
			} :: { any },
		},
		layers = {
			{
				at = "heels",
				texture = "trailSoft",
				rate = 14,
				life = { 0.8, 1.1 },
				speed = 0.2,
				dir = "back",
				spread = 10,
				size = { 0.9, 0.3 },
				alpha = { 0.3, 1 },
				squash = -0.8,
				color = 3,
			},
			{
				at = "heels",
				texture = "star",
				rate = 8,
				life = { 0.6, 1 },
				speed = 1.2,
				dir = "up",
				spread = 50,
				size = { 0.3, 0 },
				rise = -2,
				spin = 120,
				color = 1,
			},
			{
				at = "heels",
				flat = true,
				texture = "glow",
				rate = 3,
				life = { 0.9, 0.9 },
				speed = 0.01,
				dir = "up",
				spread = 0,
				size = { 1.4, 2.2 },
				alpha = { 0.5, 1 },
				color = 2,
			},
		} :: { any },
	}),
	-- glacier: the weapon stands in blocks of old ice (Data/WeaponFx) that grind apart over a blue light, slam shut and shed
	-- lumps; powder snow falls from them
	weapon_s1_glacier = style({
		glow = {
			material = "Neon",
			alpha = 0.3,
			dim = 0.42,
			grow = 1.05,
			pulse = "breathe",
			color = 1,
			tone = "#3DB2F2",
			blade = "#D6F2FF", -- the core's white between the open blocks; a white shaft would be a lamp
			edge = "#BFF0FF",
		},
		layers = {
			{
				at = "blade",
				texture = "debris",
				hidden = 0,
				rate = 5,
				life = { 0.6, 0.9 },
				speed = 0.8,
				size = { 0.24, 0.12 },
				light = 0.3,
				rise = -7,
				spin = 160,
				color = 1,
			},
			{
				at = "blade",
				texture = "dust",
				hidden = 0,
				rate = 7,
				life = { 0.9, 1.3 },
				speed = 0.35,
				size = { 0.35, 0.9 },
				alpha = { 0.6, 1 },
				light = 0.4,
				rise = -1.6,
				color = 1,
			},
			{
				at = "blade",
				texture = "glow",
				hidden = 0,
				rate = 4,
				life = { 0.8, 1.2 },
				speed = 0.05,
				size = { 0.8, 1.3 },
				alpha = { 0.6, 1 },
				color = 1,
				tone = "#2FA8FF",
			},
		} :: { any },
		light = { brightness = 1.8, range = 9, color = 1 },
	}),

	-- ice edge: a row of crystals grows along the edge from the grip to the tip and snaps, big pieces fly (Data/WeaponFx),
	-- flakes drift down and a thin torn mist pours off the weapon
	weapon_s2_iceedge = style({
		glow = { material = "ForceField", alpha = 0.1, dim = 0.4, grow = 1.08, pulse = "shift", color = 1 },
		layers = {
			{
				at = "blade",
				texture = "snowflake",
				rate = 7,
				life = { 1, 1.5 },
				speed = 0.6,
				size = { 0.45, 0.2 },
				rise = -1.3,
				spin = 90,
				color = 2,
			},
			{
				at = "blade",
				texture = "mist",
				rate = 8,
				life = { 1.1, 1.5 },
				speed = 0.12,
				size = { 0.9, 2 },
				alpha = { 0.72, 1 },
				light = 0.35,
				rise = -1.1,
				tilt = 14,
				spin = 5,
				color = 2,
			},
		} :: { any },
		light = { brightness = 1.4, range = 8, color = 1 },
	}),
}

-- The weapon effects as they looked before their signatures (Data/WeaponFx): drawn while the signature's models are not in
-- the place (Util/WeaponFxLook.ready), so the game never shows half of an effect.
local BEFORE: { [string]: Style } = {
	-- a holy blade: white-gold light breathing slowly, a turning sunburst, motes of light
	weapon_holy = style({
		glow = { material = "Neon", alpha = 0.12, dim = 0.45, grow = 1.05, pulse = "breathe", color = 1 },
		layers = {
			{
				at = "blade",
				texture = "rays",
				rate = 1.5,
				life = { 1.4, 1.4 },
				speed = 0.01,
				size = { 2.4, 3 },
				alpha = { 0.6, 1 },
				spin = 30,
				locked = true,
				color = 2,
			},
			{
				at = "blade",
				texture = "glow",
				rate = 6,
				life = { 1, 1.4 },
				speed = 0.2,
				size = { 0.5, 0 },
				rise = 0.8,
				color = 1,
			},
		} :: { any },
		light = { brightness = 2.4, range = 10, color = 1 },
	}),
	-- the spearhead: cold blue shards flickering off the point, gold sparks
	weapon_thorn_head = style({
		glow = { material = "Ice", alpha = 0.2, dim = 0.35, grow = 1.07, pulse = "flicker", color = 1 },
		layers = {
			{
				at = "blade",
				texture = "iceShard",
				rate = 8,
				life = { 0.5, 0.9 },
				speed = 0.6,
				dir = "up",
				spread = 25,
				size = { 0.3, 0.1 },
				color = 1,
			},
			{
				at = "blade",
				texture = "spark",
				rate = 6,
				life = { 0.5, 0.8 },
				speed = 1,
				dir = "up",
				spread = 40,
				size = { 0.15, 0 },
				color = 2,
			},
		} :: { any },
		light = { brightness = 1.6, range = 8, color = 1 },
	}),
	-- ice edge: a shimmering blue edge, snowflakes and sparks whirling off it
	weapon_s2_iceedge = style({
		glow = { material = "ForceField", alpha = 0.1, dim = 0.4, grow = 1.08, pulse = "shift", color = 1 },
		layers = {
			{
				at = "blade",
				texture = "snowflake",
				rate = 10,
				life = { 0.8, 1.2 },
				speed = 0.6,
				dir = "any",
				spread = 180,
				size = { 0.28, 0.1 },
				spin = 140,
				color = 2,
			},
			{
				at = "blade",
				texture = "spark",
				rate = 12,
				life = { 0.4, 0.7 },
				speed = 1,
				dir = "out",
				spread = 80,
				size = { 0.22, 0 },
				color = 1,
			},
		} :: { any },
		light = { brightness = 1.4, range = 8, color = 1 },
	}),
	-- a blade of clear ice: glassy blue, cold mist sinking from it, glints
	weapon_frost = style({
		glow = { material = "Glass", alpha = 0.3, dim = 0.3, grow = 1.08, pulse = "steady", color = 1 },
		layers = {
			{
				at = "blade",
				texture = "dust",
				rate = 8,
				life = { 1, 1.4 },
				speed = 0.2,
				size = { 0.4, 1 },
				alpha = { 0.5, 1 },
				light = 0.4,
				rise = -1,
				color = 1,
			},
			{
				at = "blade",
				texture = "star",
				rate = 6,
				life = { 0.4, 0.6 },
				speed = 0.05,
				size = { 0.4, 0 },
				color = 2,
			},
		} :: { any },
		light = { brightness = 1.2, range = 7, color = 1 },
	}), -- red-hot bronze beating like a heart, sparks grinding off and falling
	weapon_gladiator = style({
		glow = { material = "Neon", alpha = 0.3, dim = 0.65, grow = 1.05, pulse = "beat", color = 1 },
		layers = {
			{
				at = "blade",
				texture = "spark",
				rate = 14,
				life = { 0.4, 0.7 },
				speed = 2.5,
				dir = "down",
				spread = 60,
				size = { 0.3, 0 },
				rise = -12,
				color = 2,
			},
			{
				at = "blade",
				texture = "dust",
				rate = 3,
				life = { 0.8, 1 },
				speed = 0.3,
				size = { 0.5, 1.2 },
				alpha = { 0.6, 1 },
				light = 0,
				color = 1,
			},
		} :: { any },
		light = { brightness = 1.6, range = 8, color = 1 },
	}), -- glacier: a blade of clear ice breathing cold light, shards chipping off it
	weapon_s1_glacier = style({
		glow = { material = "Ice", alpha = 0.15, dim = 0.45, grow = 1.12, pulse = "breathe", color = 1 },
		layers = {
			{
				at = "blade",
				texture = "iceShard",
				rate = 8,
				life = { 0.6, 1 },
				speed = 1.2,
				dir = "out",
				spread = 60,
				size = { 0.3, 0.1 },
				rise = -4,
				spin = 160,
				color = 1,
			},
			{
				at = "blade",
				texture = "glow",
				rate = 4,
				life = { 0.8, 1.2 },
				speed = 0.05,
				size = { 0.8, 1.2 },
				alpha = { 0.6, 1 },
				color = 2,
			},
		} :: { any },
		light = { brightness = 1.2, range = 7, color = 1 },
	}),
}

-- The fallback of a kind (a cosmetic added later without its own style): the first of that kind's list.
local FALLBACK = { aura = "aura_gold", trail = "trail_spark", weapon = "weapon_flame" }

-- The style of a cosmetic `id` of `kind` ("aura" | "trail" | "weapon").
function CosmeticStyles.get(id: string, kind: string): Style?
	local own = STYLES[id]
	if own then
		return own
	end
	local fallback = FALLBACK[kind]
	return if fallback then STYLES[fallback] else nil
end

-- The shape of a trail (`walk`) once every texture it needs is `uploaded`; nil until then: its `layers` are drawn.
function CosmeticStyles.walkOf(style: Style, uploaded: (key: string) -> boolean): TrailWalk.Walk?
	local walk = style.walk
	if walk then
		for _, key in walk.needs do
			if not uploaded(key) then
				return nil
			end
		end
	end
	return walk
end

function CosmeticStyles.has(id: string): boolean
	return STYLES[id] ~= nil
end

CosmeticStyles.list = table.freeze(STYLES)
CosmeticStyles.before = table.freeze(BEFORE)
-- alchemia: kociol (2026-12-15): the same layer format for the Strange Potions' looks (Data/Experiments)
CosmeticStyles.style = style

-- A flipbook texture shows its whole sheet on a still image (the wardrobe's decals): this single image stands in.
CosmeticStyles.STILL = table.freeze({
	fire = "flame",
	smoke = "dust",
	leaf = "leafOne",
	debris = "dust",
	foil = "foilOne",
} :: { [string]: string })

-- How far a turning scrap (`turns` half-turns over its life) flashes from its first colour to its second at `t` (0..1 of
-- its life): once a half-turn, just past face-on, every other one weaker. The foil's own picture flashes on its folds at
-- the same moments (tools/vfx/make_textures.py foil_flash).
local FLASH = table.freeze({ from = 0.36, peak = 0.56, to = 0.76, weak = 0.35 })
function CosmeticStyles.glint(turns: number, t: number): number
	local n = math.floor(t * turns)
	local u = t * turns - n
	local up = (u - FLASH.from) / (FLASH.peak - FLASH.from)
	local down = (FLASH.to - u) / (FLASH.to - FLASH.peak)
	return math.max(0, math.min(up, down)) * (if n % 2 == 0 then 1 else FLASH.weak)
end

-- What a turning scrap keeps of the flash: a picture painted in its own colours only dims between the flashes (from
-- `rest`), a plain stand-in goes half way, or the whole scrap would turn to paper.
CosmeticStyles.PAINTED_REST = 0.7
CosmeticStyles.PLAIN_FLASH = 0.5

-- The same as the moments of a ColorSequence: { t, share of the second colour }, from 0 to 1.
function CosmeticStyles.glints(turns: number): { { number } }
	local out = { { 0, 0 } }
	for n = 0, turns - 1 do
		for _, u in { FLASH.from, FLASH.peak, FLASH.to } do
			local t = (n + u) / turns
			table.insert(out, { t, CosmeticStyles.glint(turns, t) })
		end
	end
	table.insert(out, { 1, 0 })
	return out
end

-- How a weapon's glow lives at `t` seconds: its brightness share (0 = dimmest, 1 = brightest) and, for "shift", how far
-- its colour has gone from the first colour towards the second (0..1; 0 for the others).
function CosmeticStyles.pulse(kind: string, t: number): (number, number)
	if kind == "breathe" then
		return 0.5 + 0.5 * math.sin(t * 1.8), 0
	elseif kind == "flicker" then
		local n = (math.sin(t * 13.1) + math.sin(t * 7.3 + 1.1) + math.sin(t * 23.7 + 2.3)) / 3
		return math.clamp(0.65 + 0.35 * n, 0, 1), 0
	elseif kind == "beat" then
		-- two quick pumps a second, like a heart
		local p = (t % 1.1) / 1.1
		local first = math.max(0, 1 - math.abs(p - 0.08) / 0.08)
		local second = math.max(0, 1 - math.abs(p - 0.3) / 0.1) * 0.7
		return math.max(first, second), 0
	elseif kind == "shift" then
		return 1, 0.5 + 0.5 * math.sin(t * 2.2)
	end
	return 1, 0
end

Pace.tick()

return CosmeticStyles

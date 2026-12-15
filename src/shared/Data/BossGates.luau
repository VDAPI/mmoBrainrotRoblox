--!strict
-- The doors of the boss chambers as an event (owner 2026-12-13: "poprawiłbym wejścia do bossa, by były bardziej wow,
-- dopierdol i się postaraj"): every dungeon gate dressed in its boss's theme. One entry per dungeon region (Data/Bosses
-- `region`): the gate's stone, trim and metal (World/Prefabs.dungeonGate and its crest), the colours of the portal in
-- the door (Data/Portals.Palette), the runes, the lights and fires (Controllers/BossGateController), the particles
-- round the gate, the sounds (Data/Ambience ids, all checked in Studio before), the dread that grows as a player comes
-- closer, the reveal card shown the first time a player walks up to it and the arrival scene in the chamber
-- (Controllers/BossIntroController). Data only; the curves are in Logic/GateDread.
--
-- No dark red glows or droplets anywhere (docs: blood rule, memory vaelthorn-vfx-fakty): the goblins burn orange with
-- green war paint, the crypt is violet and spectral teal, the inferno orange and gold, the dragon ice blue.
-- Lochy R01 (audit "bramy" P8, style "cool dusk"): one strong colour per gate, the second one muted. The goblins' runes
-- and motes are fire and bone (the green stays on the war shield only); the crypt's spirit teal leads, its violet dark.

local BossGates = {}

export type Theme = "warcamp" | "crypt" | "inferno" | "frost"

-- A ParticleEmitter round the gate (client). `key` = Data/VfxTextures, `area` = box in the gate's frame (x across, y up
-- from the floor, z towards the player is negative), `dir` = which way they move ("up", "down", "in" = into the door,
-- "drift" = every way, slowly), `dread` = the rate grows with the dread from `rate[1]` to `rate[2]`.
export type Emitter = {
	key: string,
	color: string,
	color2: string?,
	rate: { number }, -- far, near (per second, before the graphics level)
	life: { number },
	size: { number }, -- start, end
	speed: { number },
	alpha: { number }, -- transparency at the peak, at the end
	area: { number }, -- box size x, y, z
	at: { number }, -- box centre x, y, z
	dir: "up" | "down" | "in" | "drift",
	accel: number?, -- studs/s² along y (embers rise, snow falls)
	spin: number?, -- deg/s
	emission: number?, -- LightEmission (glowing 1, smoke 0)
}

export type Sound = { id: string, volume: number, pitch: number? }

export type Gate = {
	region: string,
	boss: string,
	theme: Theme,
	-- stone of the horns, lintel and sill (colour, Enum.Material name), the trim (wood, marble, obsidian, ice) and metal
	stone: { color: string, material: string },
	trim: { color: string, material: string },
	metal: { color: string, material: string },
	-- the portal in the door (Data/Portals.Palette) and its sparkles
	veil: { t: number, color: string },
	core: { t: number, color: string },
	swirl: string,
	sparkle: string,
	rune: string, -- horn runes, rims, the ground circle, the crest's glyph
	light: string, -- the door's light and the light poured on the floor
	fire: string, -- the fire in the braziers
	tagKey: string, -- the line under the boss's name on the cards
	emitters: { Emitter },
	loops: { Sound }, -- heard round the gate (3D, rolls off by `GATE.sound`)
	roarPitch: number, -- the roar heard through the door
}

-- Numbers shared by every gate.
BossGates.GATE = table.freeze({
	-- the braziers on obelisks beside the gate: x off the centre, z (negative = towards the player), shaft size, bowl
	obelisk = table.freeze({ x = 10.4, z = -1.6, w = 1.7, h = 9.5, base = 2.8, bowl = 2.8 }),
	-- the rune circle on the floor in front of the door: radius, z of its centre, turns (deg/s, outer and inner)
	circle = table.freeze({ radius = 8, z = -10.5, spin = 6, inner = -14, far = 0.88, near = 0.12 }),
	-- the dread: none past `far` studs from the door, all of it at `near` (Logic/GateDread)
	dread = table.freeze({ far = 70, near = 9 }),
	-- the door's light: brightness far / near and range; the floor light from over the lintel
	light = table.freeze({ far = 1.4, near = 3.8, range = 28, spot = 34, spotFar = 0.6, spotNear = 3.2, angle = 75 }),
	-- the rims and runes on the horns: transparency far / near
	runes = table.freeze({ far = 0.45, near = 0 }),
	-- the portal's core in the door: transparency far / near
	core = table.freeze({ far = 0.55, near = 0.2 }),
	-- loops: RollOff (studs) and the dread drone; lochy R01 (audit "bramy" P4): the heartbeat only within `heartbeat`
	-- studs of the door on the floor (it was the last 18 % of the dread, about 20 studs)
	sound = table.freeze({ near = 12, far = 80, drone = 0.55, heartbeatWithin = 5, heartbeat = 0.45 }),
	-- the boss roars through the door every `every` seconds while a player is within `within` studs; lochy R01 (P4):
	-- rarer (it was 16-32 s), no camera shake (only the reveal shakes, once) and none while the dungeon window is open
	roar = table.freeze({ every = { 30, 50 }, within = 55, volume = 0.55 }),
	-- the reveal card: lochy R01 (P3) only while the character never fought this boss (character.bossSeen) and once
	-- per session, when it comes within `within` studs of the door
	reveal = table.freeze({ within = 28, seconds = 3.6, shake = 0.35 }),
	-- lochy R01 (P1): the gate beaten today keeps at most `beatenDread` of the dread (the door still glows, no roar or
	-- heartbeat); the gate with no attempts left sleeps: no dread, the runes and lights at `light` of their far values
	sleep = table.freeze({ beatenDread = 0.45, light = 0.4, runes = 0.75 }),
	-- lochy R01 (P1): the iron plate over the door (one line, studs: width, height, height of its centre over the
	-- floor, distance in front of the door) and the farthest it is drawn
	plate = table.freeze({ w = 12, h = 1.5, y = 13.6, z = -2.2, far = 70 }),
})

-- The arrival in the chamber (BossIntroController): the camera flies over the arena to the place the boss rises, the
-- summoning grows there through the countdown, the boss bursts out, the camera holds on it and goes back.
BossGates.INTRO = table.freeze({
	-- lochy R01 (audit "bramy" P2/P3, owner 2026-12-15): the camera's flight, the letterbox bars (only while it flies)
	-- and the big title card only at the character's first fight with the boss (character.bossSeen, sent by the
	-- server); every later fight the summoning, the burst and the small card at the top under the boss's bar
	-- the camera: height over the floor and distance from the centre at the start and at the end of the flight, the
	-- turn (deg) round the centre while it flies, the hold on the boss after it rises and the way back (seconds)
	camera = table.freeze({ from = { 26, 62 }, to = { 9, 30 }, turn = 38, hold = 1.6, back = 0.9, lookUp = 7 }),
	-- the shortest flight worth taking the camera for (seconds left before the boss)
	minFlight = 1.6,
	-- the summoning circle: radius at the start and at the boss's rise, the pillar's height
	summon = table.freeze({ from = 5, to = 17, pillar = 60, gather = 22 }),
	-- shakes: the rumble that grows through the summoning (max), the burst when the boss rises
	shake = table.freeze({ rumble = 0.22, burst = 0.9 }),
	-- the letterbox bars (share of the screen's height) and the big title's time on screen (with the flight; was 4.2,
	-- now gone a second before the boss's first attack)
	bars = 0.11,
	title = 3,
	-- the small card at the top (no flight): seconds on screen and its centre (share of the screen's height, under the
	-- boss's bar); it is gone well before the boss's first attack (4 s after it rises)
	small = table.freeze({ seconds = 2.5, y = 0.2 }),
	-- the longest the camera may stay taken (watchdog)
	ttl = 14,
})

local function e(spec: Emitter): Emitter
	return table.freeze(spec)
end

local gates: { [string]: Gate } = {
	-- Grimrok (20), the Moss Cave: a goblin war camp's gate. Rough timber and bone, tusks over the lintel, a palisade
	-- of stakes, a war shield with a green claw mark, tattered banners, iron spikes, orange torch fire.
	meadows = {
		region = "meadows",
		boss = "grimrok",
		theme = "warcamp",
		stone = { color = "#3B3128", material = "Slate" },
		trim = { color = "#5A3B22", material = "Wood" },
		metal = { color = "#4A4541", material = "CorrodedMetal" },
		veil = { t = 0.35, color = "#D8701E" },
		core = { t = 0.55, color = "#FF8A2A" },
		swirl = "#FFD08A",
		sparkle = "#FFC070",
		rune = "#F2D7A0", -- bone (was lime #9BE04A)
		light = "#FF8A3A",
		fire = "#FF8A2A",
		tagKey = "bossGate.grimrok.tag",
		emitters = {
			e({ -- embers from the camp's fires
				key = "spark",
				color = "#FFB050",
				color2 = "#FF6A1A",
				rate = { 6, 22 },
				life = { 2.5, 4.5 },
				size = { 0.22, 0 },
				speed = { 1.5, 3.5 },
				alpha = { 0, 1 },
				area = { 26, 2, 12 },
				at = { 0, 1.5, -6 },
				dir = "up",
				accel = 1.2,
				spin = 90,
				emission = 1,
			}),
			e({ -- dark smoke drifting low
				key = "smoke",
				color = "#3A3430",
				rate = { 1.5, 4 },
				life = { 5, 8 },
				size = { 4, 9 },
				speed = { 0.3, 0.8 },
				alpha = { 0.7, 1 },
				area = { 24, 1, 10 },
				at = { 0, 1, -5 },
				dir = "drift",
				accel = 0.25,
				spin = 10,
				emission = 0,
			}),
			e({ -- sparks of the camp's fires pulled into the door (were green war paint)
				key = "glow",
				color = "#FFC27A",
				rate = { 0, 26 },
				life = { 1.2, 1.8 },
				size = { 0.45, 0.1 },
				speed = { 5, 8 },
				alpha = { 0.15, 1 },
				area = { 14, 12, 1 },
				at = { 0, 8, -9 },
				dir = "in",
				emission = 1,
			}),
		},
		loops = {
			{ id = "rbxassetid://9112906854", volume = 0.55 }, -- big fire
			{ id = "rbxassetid://9112863325", volume = 0.35, pitch = 0.8 }, -- breath and growl behind the door
		},
		roarPitch = 1.05,
	},
	-- Morvane (45), Duskwood: a crypt's sealed door. Gothic pointed arch, a rose window of violet light with five
	-- petals, pinnacles on the horns, chains with ghost lanterns, candles on the sill, teal spirit fire, wisps and mist.
	duskwood = {
		region = "duskwood",
		boss = "morvane",
		theme = "crypt",
		stone = { color = "#2F2B38", material = "Slate" },
		trim = { color = "#4C4660", material = "Marble" },
		metal = { color = "#3A3A46", material = "DiamondPlate" },
		veil = { t = 0.3, color = "#2E1450" },
		core = { t = 0.5, color = "#6E52A8" }, -- dark violet (was #B07CFF)
		swirl = "#CFF4EC",
		sparkle = "#9CFFE4",
		rune = "#7DFFD8",
		light = "#7AD8C8", -- spirit teal leads (was violet #9A6BFF)
		fire = "#7DFFD8",
		tagKey = "bossGate.morvane.tag",
		emitters = {
			e({ -- wisps of the dead, slow and drifting
				key = "glow",
				color = "#9CFFE4",
				color2 = "#B48CFF",
				rate = { 2, 9 },
				life = { 4, 7 },
				size = { 0.7, 0.2 },
				speed = { 0.4, 1.2 },
				alpha = { 0.2, 1 },
				area = { 24, 10, 12 },
				at = { 0, 5, -6 },
				dir = "drift",
				accel = 0.15,
				emission = 1,
			}),
			e({ -- violet crypt mist on the floor
				key = "smoke",
				color = "#5A3C80",
				rate = { 2.5, 6 },
				life = { 5, 8 },
				size = { 5, 10 },
				speed = { 0.2, 0.6 },
				alpha = { 0.62, 1 },
				area = { 26, 0.6, 12 },
				at = { 0, 0.6, -6 },
				dir = "drift",
				accel = 0.02,
				spin = 8,
				emission = 0.3,
			}),
			e({ -- souls pulled into the door
				key = "glow",
				color = "#A8F0E0",
				rate = { 0, 24 },
				life = { 1.4, 2 },
				size = { 0.5, 0.1 },
				speed = { 4.5, 7 },
				alpha = { 0.2, 1 },
				area = { 14, 12, 1 },
				at = { 0, 8, -9 },
				dir = "in",
				emission = 1,
			}),
		},
		loops = {
			{ id = "rbxassetid://9114244841", volume = 0.5 }, -- ghost forest
			{ id = "rbxassetid://9112795463", volume = 0.4, pitch = 0.85 }, -- hollow wind through the crypt
		},
		roarPitch = 1.0,
	},
	-- Azgor (70), the Ashen Forge: an obsidian gate of the Lord of Flames. A crown of obsidian spikes, molten seams
	-- and drips under the lintel, a lava trough before the sill, rising embers, ash falling, heat flames.
	ashen = {
		region = "ashen",
		boss = "azgor",
		theme = "inferno",
		stone = { color = "#1E1A1A", material = "Basalt" },
		trim = { color = "#141012", material = "Basalt" },
		metal = { color = "#2C2624", material = "CorrodedMetal" },
		veil = { t = 0.35, color = "#E0601A" },
		core = { t = 0.5, color = "#FF7A1A" },
		swirl = "#FFE08A",
		sparkle = "#FFD27A",
		rune = "#FFC35C",
		light = "#FF6A1A",
		fire = "#FF8A1A",
		tagKey = "bossGate.azgor.tag",
		emitters = {
			e({ -- a storm of embers
				key = "spark",
				color = "#FFD27A",
				color2 = "#FF6A10",
				rate = { 14, 40 },
				life = { 2, 3.5 },
				size = { 0.25, 0 },
				speed = { 3, 6 },
				alpha = { 0, 1 },
				area = { 26, 1, 12 },
				at = { 0, 1, -5 },
				dir = "up",
				accel = 2.5,
				spin = 120,
				emission = 1,
			}),
			e({ -- grey ash falling
				key = "dust",
				color = "#6A6260",
				rate = { 4, 9 },
				life = { 5, 7 },
				size = { 0.35, 0.25 },
				speed = { 0.5, 1.2 },
				alpha = { 0.2, 1 },
				area = { 28, 1, 14 },
				at = { 0, 22, -6 },
				dir = "down",
				accel = -0.4,
				spin = 60,
				emission = 0,
			}),
			e({ -- heat flames licking out of the lava trough
				key = "fire",
				color = "#FFB040",
				color2 = "#FF5A10",
				rate = { 6, 18 },
				life = { 0.7, 1.1 },
				size = { 1.4, 0.4 },
				speed = { 2, 4 },
				alpha = { 0.15, 1 },
				area = { 9, 0.2, 1 },
				at = { 0, 1.2, -2.9 },
				dir = "up",
				accel = 1,
				emission = 1,
			}),
			e({ -- sparks sucked into the door
				key = "spark",
				color = "#FFE08A",
				rate = { 0, 30 },
				life = { 1, 1.6 },
				size = { 0.3, 0.05 },
				speed = { 6, 10 },
				alpha = { 0, 1 },
				area = { 14, 12, 1 },
				at = { 0, 8, -9 },
				dir = "in",
				emission = 1,
			}),
		},
		loops = {
			{ id = "rbxassetid://9112823552", volume = 0.6 }, -- lava rumble
			{ id = "rbxassetid://9112822943", volume = 0.45 }, -- lava fire
		},
		roarPitch = 0.92,
	},
	-- Vaelgrath (100), the Frost Peaks: the maw of the frost dragon. A dragon's brow over the lintel with glowing eyes,
	-- great horns sweeping back, a row of ice fangs over the door, ice crystals at the horns' feet, snow and frost mist.
	frostpeak = {
		region = "frostpeak",
		boss = "vaelgrath",
		theme = "frost",
		stone = { color = "#56626E", material = "Slate" },
		trim = { color = "#BFE6FF", material = "Ice" },
		metal = { color = "#8FA4B6", material = "Metal" },
		veil = { t = 0.25, color = "#1446B0" },
		core = { t = 0.4, color = "#7CCBFF" },
		swirl = "#E4F7FF",
		sparkle = "#E4F7FF",
		rune = "#CFF4FF",
		light = "#7CCBFF",
		fire = "#9FE0FF",
		tagKey = "bossGate.vaelgrath.tag",
		emitters = {
			e({ -- snow whirling down
				key = "snowflake",
				color = "#F2FAFF",
				rate = { 8, 22 },
				life = { 5, 8 },
				size = { 0.4, 0.3 },
				speed = { 0.6, 1.6 },
				alpha = { 0.1, 1 },
				area = { 30, 1, 16 },
				at = { 0, 24, -6 },
				dir = "down",
				accel = -0.6,
				spin = 50,
				emission = 0.6,
			}),
			e({ -- frost glitter in the air
				key = "star",
				color = "#CFF4FF",
				rate = { 3, 12 },
				life = { 1.5, 2.5 },
				size = { 0.35, 0 },
				speed = { 0.2, 0.6 },
				alpha = { 0.1, 1 },
				area = { 22, 12, 10 },
				at = { 0, 7, -5 },
				dir = "drift",
				emission = 1,
			}),
			e({ -- frost mist rolling out of the door
				key = "smoke",
				color = "#BFE0F4",
				rate = { 2.5, 7 },
				life = { 5, 8 },
				size = { 5, 11 },
				speed = { 0.4, 1 },
				alpha = { 0.6, 1 },
				area = { 24, 0.6, 12 },
				at = { 0, 0.6, -6 },
				dir = "drift",
				accel = 0.02,
				spin = 8,
				emission = 0.2,
			}),
			e({ -- breath of frost pulled into the maw
				key = "glow",
				color = "#BFEAFF",
				rate = { 0, 26 },
				life = { 1.2, 1.8 },
				size = { 0.45, 0.1 },
				speed = { 5, 8 },
				alpha = { 0.15, 1 },
				area = { 14, 12, 1 },
				at = { 0, 8, -9 },
				dir = "in",
				emission = 1,
			}),
		},
		loops = {
			{ id = "rbxassetid://9114625552", volume = 0.5 }, -- howling wind
			{ id = "rbxassetid://9120494643", volume = 0.45, pitch = 0.7 }, -- the dragon's slow breath
		},
		roarPitch = 0.86,
	},
}

-- The low drone of dread and the heartbeat (shared by every gate).
BossGates.DRONE = table.freeze({ id = "rbxassetid://9114353261", volume = 0.55 })
BossGates.HEARTBEAT = table.freeze({ id = "rbxassetid://9043365842", volume = 0.45 })

for region, gate in gates do
	table.freeze(gate.emitters)
	table.freeze(gate.loops)
	gates[region] = table.freeze(gate) :: Gate
end
table.freeze(gates)

BossGates.byRegion = gates

-- The gate of a dungeon region (nil: none).
function BossGates.get(region: string): Gate?
	return gates[region]
end

-- The gate of a boss id (nil: none).
function BossGates.ofBoss(bossId: string): Gate?
	for _, gate in gates do
		if gate.boss == bossId then
			return gate
		end
	end
	return nil
end

-- The colours of the portal in the gate's door (Data/Portals.Palette).
function BossGates.palette(
	region: string
): { veil: { t: number, color: string }, core: { t: number, color: string }, swirl: string }?
	local gate = gates[region]
	if not gate then
		return nil
	end
	return { veil = gate.veil, core = gate.core, swirl = gate.swirl }
end

return table.freeze(BossGates)

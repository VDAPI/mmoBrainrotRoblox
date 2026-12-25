--!strict
-- Template animation (owner 2026-10-26: "wyvern ... bierze wdech nie wypuszcza ognia", "iceElemental burst ... na
-- koniec lodowe kolce"): the effects a keyed action of a template style releases, so every motion that lets something
-- go shows it, from the right bone at the right frame, in the game and in /animlab alike (client/Vfx/MotionFx draws
-- them, Logic/ActionFx times them). Per motion style (Data/MonsterAssets `motion`) and action name, a list of effects:
-- * `kind`: the piece (KINDS: a stream runs from `from` to `to` and follows its anchor every frame, the rest fire once
--   at `from`);
-- * `at`: the anchor on the rig (ANCHORS), resolved by client/Vfx/MotionFx per family;
-- * `from` / `to`: places on the action's timeline (Logic/MotionTimeline): "W" is the server's hit (the strike's end),
--   "A0.35" 35 % into the anticipation, "F0.85" 85 % into the follow-through, "R1" the end of the recovery;
-- * `size`: x the monster's size (its drawn height over a man's); `element`: a fixed element (else the action's
--   ability's, else the kind's own, else its school: Logic/ActionFx.bound).
-- HIT: the puff a hit knocks off a kind (feathers, splinters, ice chips; never blood).
-- SCHOOLS: the look of a kind or an ability with no element of its own (a caster's violet shadow, a shaman's green).
-- The server's telegraph and its blow ring stay (Controllers/CombatFxController); a release piece of an action replaces
-- only the generic burst at the caster (KINDS `release`) and a gather piece the generic glow on its body (`gather`).
-- Data only (Lune: tests/actionfx.spec.luau checks every style, action and anchor exists and the timing rules).

export type Mark = { seg: string, u: number }
export type Fx = {
	kind: string,
	at: string,
	from: Mark,
	to: Mark?,
	size: number?,
	element: string?,
}
export type Kind = {
	stream: boolean?, -- runs from `from` to `to`, following its anchor
	gather: boolean?, -- a build-up before the release (the generic charge glow on the caster is left out)
	release: boolean?, -- the release itself (the generic burst at the caster's feet is left out)
}

local MotionFx = {}

-- The pieces (client/Vfx/MotionFx draws each).
MotionFx.KINDS = table.freeze({
	breath = { stream = true, release = true }, -- a stream of flame / frost / venom from the mouth along the head
	charge = { stream = true, gather = true }, -- the element gathering in the throat or the hand, a light growing
	arc = { stream = true, gather = true }, -- crackling arcs between the wing tips
	smolder = { stream = true }, -- smoke trickling from the mouth after a fire breath
	spit = { release = true }, -- a puff of the element from the mouth (a spit, a squirt of venom)
	bolt = { release = true }, -- a flash in the casting hand
	flare = { release = true }, -- a flash of lightning between the wing tips
	nova = { release = true }, -- ice shards flung out of the body and ice spikes erupting from the ground in a ring
	shatter = {}, -- the body bursting into ice shards (a death)
	slam = { release = true }, -- a blow into the ground: rock chips, a dust ring, cracks
	dust = {}, -- a dust puff on the ground (a landing, a fall, a wing beat)
	screech = { release = true }, -- rings of force running out of the mouth (a wail, a roar)
	wisps = {}, -- pale spirit wisps
	feathers = {}, -- loose feathers drifting down
	splinters = {}, -- wood chips and bark
	leaves = {}, -- leaves shaken off and fluttering down
	snow = {}, -- a puff of snow and ice chips
	trail = { stream = true }, -- the weapon's streak through a heavy swing (hilt to tip, the element's tint)
	held = { stream = true }, -- a rock (an orb for a magic kind) in the hand until the throw lets it go
} :: { [string]: Kind })

-- The elements an effect can take: the game's four and the two looks of SCHOOLS.
MotionFx.ELEMENTS = table.freeze({
	fire = true,
	ice = true,
	poison = true,
	lightning = true,
	shadow = true, -- violet, the dark casters' bolt (Data/HazardPatterns mobBolt's colour)
	nature = true, -- green and leaves
} :: { [string]: boolean })

-- The anchors (client/Vfx/MotionFx resolves each per family; a missing bone falls back to the body).
MotionFx.ANCHORS = table.freeze({
	mouth = true, -- the jaw / beak / the front of the mesh at the release height (Data/MonsterRelease)
	head = true,
	chest = true,
	handR = true,
	handL = true,
	wingL = true, -- a flyer's wing tip (the wyvern's long finger)
	wingR = true,
	wings = true, -- between the wing tips
	feet = true, -- the ground under the body
	front = true, -- the ground under the front feet
	body = true, -- the middle of the body
	top = true, -- the top of the body (a tree's crown)
	tail = true, -- a scorpion's sting over its back
	trunk = true, -- the tip of a mammoth's trunk
	weapon = true, -- the tip of the weapon in the right hand (a staff's head, a blade's point, a brute's knuckles); a
	-- trail runs from the hilt to it
} :: { [string]: boolean })

local SEGMENTS: { [string]: boolean } = { A = true, S = true, F = true, R = true }

local function mark(text: string): Mark
	if text == "W" then
		return table.freeze({ seg = "S", u = 1 })
	end
	local seg, u = string.match(text, "^(%u)([%d%.]+)$")
	local share = tonumber(u)
	assert(seg and SEGMENTS[seg] and share and share >= 0 and share <= 1, `MotionFx: bad mark {text}`)
	return table.freeze({ seg = seg, u = share })
end

local function fx(kind: string, at: string, from: string, to: string?, opts: { size: number?, element: string? }?): Fx
	local o: { size: number?, element: string? } = opts or {}
	return table.freeze({
		kind = kind,
		at = at,
		from = mark(from),
		to = if to then mark(to) else nil,
		size = o.size,
		element = o.element,
	})
end

---------------------------------------------------------------- dragons (Data/BipedStyles)

-- The dragons on two legs (the regular wyvern, Vaelgrath): the breath (a stream along the head's sweep, its ability's element), the stomp,
-- the wing beat's dust, the roar, the crash of the death.
local WYVERN: { [string]: { Fx } } = {
	breath = {
		fx("charge", "mouth", "A0.35", "W"),
		fx("breath", "mouth", "W", "F0.85"),
		fx("smolder", "mouth", "F0.85", "R0.8"),
	},
	stomp = { fx("slam", "feet", "W", nil, { size = 1.2 }) },
	buffet = { fx("dust", "feet", "W", nil, { size = 1.6 }) },
	tail = { fx("dust", "feet", "F0.3", nil, { size = 0.8 }) },
	roar = { fx("screech", "mouth", "W", nil, { size = 1.2 }) },
	spawnDragon = { fx("dust", "feet", "W", nil, { size = 1.2 }) },
	deathDragon = { fx("dust", "body", "F1", nil, { size = 1.8 }) },
}

-- Vaelgrath himself (the style `wyvern`, Data/VaelgrathStyle): the same plus his own attacks.
local VAELGRATH: { [string]: { Fx } } = table.clone(WYVERN)
VAELGRATH.iceComet = { fx("charge", "mouth", "A0.4", "S0.8"), fx("dust", "feet", "W", nil, { size = 1.2 }) }
VAELGRATH.landing = WYVERN.stomp
VAELGRATH.comets = { fx("screech", "mouth", "W", nil, { size = 0.8 }) }
VAELGRATH.frostTomb =
	{ fx("charge", "mouth", "A0.3", "W", { size = 0.6 }), fx("screech", "mouth", "W", nil, { size = 0.6 }) }
VAELGRATH.absoluteZero =
	{ fx("charge", "chest", "A0.1", "W", { size = 1.4 }), fx("screech", "mouth", "W", nil, { size = 1.6 }) }
VAELGRATH.avalanche = { fx("slam", "wings", "W", nil, { size = 1.4 }) } -- (between the wrists on the ice)
VAELGRATH.frostOrbs = { fx("charge", "mouth", "A0.2", "W", { size = 0.7 }), fx("spit", "mouth", "W") }
VAELGRATH.skyShards = { fx("dust", "feet", "W", nil, { size = 1.4 }) }
VAELGRATH.rage = { fx("screech", "mouth", "W", nil, { size = 1.5 }) }

-- The regular wyvern: the same plus its fire spit (the basic shot) and the pounce's landing.
local WYVERN_REGULAR: { [string]: { Fx } } = table.clone(WYVERN)
WYVERN_REGULAR.spit = {
	fx("charge", "mouth", "A0.5", "W", { size = 0.6 }),
	fx("spit", "mouth", "W"),
}
WYVERN_REGULAR.pounce = { fx("dust", "feet", "W") }

-- The young frost dragon on its new model (Data/QuadStyles `dragon`, 2026-10-31): the frost breath on the action names
-- of the wyvern's (the charge in the throat, the stream from the snout along the head's sweep, the cold breath after
-- it), its spit, the roar and the alert's short one, the crash of the stomp and the claw rake, the wing buffet's and the landing's dust.
local DRAGON: { [string]: { Fx } } = {
	breath = {
		fx("charge", "mouth", "A0.35", "W"),
		fx("breath", "mouth", "W", "F0.85"),
		fx("smolder", "mouth", "F0.85", "R0.8"),
	},
	spit = {
		fx("charge", "mouth", "A0.5", "W", { size = 0.6 }),
		fx("spit", "mouth", "W"),
	},
	roar = { fx("screech", "mouth", "W", nil, { size = 1.1 }) },
	alert = { fx("screech", "mouth", "W", nil, { size = 0.7 }) },
	stomp = { fx("slam", "front", "W", nil, { size = 1.1 }) },
	rake = { fx("slam", "front", "W", nil, { size = 0.9 }) },
	buffet = { fx("dust", "feet", "W", nil, { size = 1.4 }) },
	pounce = { fx("dust", "feet", "W") },
	tail = { fx("dust", "feet", "F0.4", nil, { size = 0.8 }) },
	spawn = { fx("dust", "feet", "W", nil, { size = 1 }) },
	deathL = { fx("dust", "body", "F1", nil, { size = 1.5 }) },
	deathR = { fx("dust", "body", "F1", nil, { size = 1.5 }) },
	death = { fx("dust", "body", "F0.9", nil, { size = 1.5 }) },
}

---------------------------------------------------------------- Azgor (Data/AzgorStyle)

-- The streak of his blade through the blows, the crack where it bites the floor, the fire gathered in the left claw or
-- the core, the crash of his fall. The rings, pillars and rocks of the big casts stay Data/BossMotions'.
local AZGOR: { [string]: { Fx } } = {
	hew = { fx("trail", "weapon", "S0", "F0.2"), fx("slam", "weapon", "W", nil, { size = 0.8 }) },
	rend = { fx("trail", "weapon", "S0", "F0.4") },
	smash = { fx("trail", "weapon", "S0", "W"), fx("slam", "weapon", "W") },
	cleave = { fx("trail", "weapon", "S0", "F0.35", { element = "fire" }) },
	flameWall = { fx("trail", "weapon", "S0", "F0.35", { element = "fire" }) },
	eruption = { fx("slam", "weapon", "W", nil, { size = 0.8 }) },
	volcano = { fx("trail", "weapon", "S0", "W", { element = "fire" }), fx("slam", "weapon", "W", nil, { size = 1.4 }) },
	magma = {
		fx("trail", "weapon", "S0", "F0.3", { element = "fire" }),
		fx("slam", "weapon", "W", nil, { size = 1.2 }),
		fx("dust", "feet", "W", nil, { size = 1.6 }),
	},
	fireballs = {
		fx("charge", "handL", "A0.32", "S0.5", { element = "fire" }),
		fx("bolt", "handL", "W", nil, { element = "fire" }),
	},
	meteor = { fx("charge", "handL", "A0.55", "S0.5", { element = "fire" }) },
	inferno = { fx("charge", "chest", "A0.1", "S0.5", { size = 1.4, element = "fire" }) },
	rage = { fx("charge", "chest", "A0.2", "S0.5", { size = 1.2, element = "fire" }), fx("dust", "feet", "F0.62") },
	roar = { fx("screech", "mouth", "W", nil, { size = 1.3 }) },
	death = { fx("dust", "body", "R0.7", nil, { size = 1.8 }) },
}

---------------------------------------------------------------- spirits (Data/BipedStyles SPIRIT_ACTIONS)

-- The specter: a cold bolt from the hand, the wail's rings, wisps bursting and rising.
local SPECTER: { [string]: { Fx } } = {
	bolt = {
		fx("charge", "handR", "A0.3", "W", { size = 0.5 }),
		fx("bolt", "handR", "W"),
	},
	wail = { fx("screech", "mouth", "W"), fx("wisps", "chest", "W", nil, { size = 0.8 }) },
	aggro = { fx("wisps", "chest", "W", nil, { size = 0.6 }) },
	burst = { fx("wisps", "chest", "W", nil, { size = 1.4 }), fx("screech", "chest", "W", nil, { size = 0.8 }) },
	pool = { fx("wisps", "handR", "W") },
	spawnSpirit = { fx("wisps", "chest", "W", nil, { size = 1.2 }) },
	deathRise = { fx("wisps", "chest", "F0.3", nil, { size = 1.5 }) },
}

-- The ice elemental: the frost nova (owner: ice spikes at the end of the burst), the shatter of its death, a frost bolt.
local ICE_ELEMENTAL: { [string]: { Fx } } = {
	bolt = {
		fx("charge", "handR", "A0.3", "W", { size = 0.5, element = "ice" }),
		fx("bolt", "handR", "W", nil, { element = "ice" }),
	},
	wail = { fx("screech", "mouth", "W", nil, { element = "ice" }) },
	burst = {
		fx("charge", "chest", "A0.4", "W", { element = "ice" }),
		fx("nova", "chest", "W", nil, { element = "ice" }),
	},
	pool = { fx("snow", "handR", "W") },
	spawnSpirit = { fx("snow", "feet", "W") },
	deathShatter = { fx("shatter", "chest", "W", nil, { element = "ice" }) },
}

---------------------------------------------------------------- heavy quadrupeds (Data/QuadStyles)

local CANINE: { [string]: { Fx } } = {
	leap = { fx("dust", "feet", "W", nil, { size = 0.7 }) },
	pounce = { fx("dust", "feet", "W", nil, { size = 0.7 }) },
	rear = { fx("slam", "front", "W", nil, { size = 0.6 }) },
	deathL = { fx("dust", "body", "F1", nil, { size = 0.7 }) },
	deathR = { fx("dust", "body", "F1", nil, { size = 0.7 }) },
}

local BEAR: { [string]: { Fx } } = {
	slam = { fx("slam", "front", "W") },
	crush = { fx("slam", "front", "W", nil, { size = 1.3 }) },
	bodyslam = { fx("dust", "feet", "W", nil, { size = 1.2 }) },
	hurl = { fx("dust", "front", "W", nil, { size = 0.7 }) },
	deathL = { fx("dust", "body", "F1", nil, { size = 1.2 }) },
	deathR = { fx("dust", "body", "F1", nil, { size = 1.2 }) },
}

local BOAR: { [string]: { Fx } } = {
	stomp = { fx("slam", "front", "W", nil, { size = 0.9 }) },
	charge = { fx("dust", "feet", "S0.5", nil, { size = 0.8 }), fx("dust", "front", "W") },
	leap = { fx("dust", "feet", "W", nil, { size = 0.8 }) },
	rake = { fx("dust", "front", "W", nil, { size = 0.6 }) },
	root = { fx("dust", "mouth", "W", nil, { size = 0.5 }) },
	snort = { fx("dust", "mouth", "W", nil, { size = 0.4 }) },
	deathL = { fx("dust", "body", "F1") },
	deathR = { fx("dust", "body", "F1") },
}

local STAG: { [string]: { Fx } } = {
	charge = { fx("dust", "feet", "S0.5", nil, { size = 0.8 }), fx("wisps", "front", "W") },
	stomp = { fx("slam", "front", "W", nil, { size = 0.9 }) },
	leap = { fx("dust", "feet", "W", nil, { size = 0.8 }) },
	bell = { fx("wisps", "mouth", "W") },
	deathL = { fx("dust", "body", "F1"), fx("wisps", "body", "R0.3") },
	deathR = { fx("dust", "body", "F1"), fx("wisps", "body", "R0.3") },
}

local MAMMOTH: { [string]: { Fx } } = {
	stomp = { fx("slam", "front", "W", nil, { size = 1.2 }), fx("snow", "front", "W") },
	crush = { fx("slam", "front", "W", nil, { size = 1.5 }), fx("snow", "front", "W", nil, { size = 1.3 }) },
	lunge = { fx("dust", "feet", "W", nil, { size = 1.3 }) },
	fling = { fx("snow", "trunk", "W", nil, { size = 0.8 }) },
	trumpet = { fx("screech", "trunk", "W") },
	dust = { fx("dust", "trunk", "F0.4", nil, { size = 0.6 }) },
	deathL = { fx("dust", "body", "F1", nil, { size = 1.6 }), fx("snow", "body", "F1", nil, { size = 1.2 }) },
	deathR = { fx("dust", "body", "F1", nil, { size = 1.6 }), fx("snow", "body", "F1", nil, { size = 1.2 }) },
}

---------------------------------------------------------------- rigid kinds (Data/RigidStyles)

-- Venom: a spit of the kind's poison from the mouth (the regular shot's puff, the pool's bigger squirt).
local SPIDER: { [string]: { Fx } } = {
	spit = { fx("spit", "mouth", "W", nil, { size = 0.7, element = "poison" }) },
	pool = { fx("spit", "mouth", "W", nil, { element = "poison" }) },
	crush = { fx("dust", "front", "W", nil, { size = 0.6 }) },
	pounce = { fx("dust", "feet", "W", nil, { size = 0.6 }) },
	deathFlip = { fx("dust", "body", "F1", nil, { size = 0.6 }) },
	deathCurl = { fx("dust", "body", "F0.8", nil, { size = 0.6 }) },
}

local SCORPION: { [string]: { Fx } } = {
	spit = { fx("spit", "mouth", "W", nil, { size = 0.7, element = "poison" }) },
	pool = { fx("spit", "tail", "W", nil, { element = "poison" }) },
	crush = { fx("dust", "front", "W", nil, { size = 0.6 }) },
	pounce = { fx("dust", "feet", "W", nil, { size = 0.6 }) },
	deathFlip = { fx("dust", "body", "F1", nil, { size = 0.6 }) },
	deathCurl = { fx("dust", "body", "F0.8", nil, { size = 0.6 }) },
}

-- The shore crab (2026-12-25): sand under every blow, no venom.
local CRAB: { [string]: { Fx } } = {
	sweep = { fx("dust", "front", "W", nil, { size = 0.6 }) },
	heavy = { fx("dust", "front", "W", nil, { size = 0.6 }) },
	crush = { fx("dust", "front", "W", nil, { size = 0.6 }) },
	pounce = { fx("dust", "feet", "W", nil, { size = 0.6 }) },
	deathFlip = { fx("dust", "body", "F1", nil, { size = 0.6 }) },
	deathCurl = { fx("dust", "body", "F0.8", nil, { size = 0.6 }) },
}

-- The tomb scarab (2026-12-25, Data/MonsterStyles/Scarab): sand wherever its weight lands.
local SCARAB: { [string]: { Fx } } = {
	horn = { fx("dust", "front", "W", nil, { size = 0.5 }) },
	heavy = { fx("dust", "front", "W", nil, { size = 0.8 }) },
	slam = { fx("slam", "front", "W", nil, { size = 0.9 }), fx("dust", "body", "W", nil, { size = 1 }) },
	crush = { fx("slam", "front", "W", nil, { size = 1.1 }), fx("dust", "body", "W", nil, { size = 1.2 }) },
	pounce = { fx("dust", "feet", "W") },
	fling = { fx("dust", "front", "W", nil, { size = 0.6 }) },
	alert = { fx("dust", "feet", "W", nil, { size = 0.5 }) },
	spawn = { fx("dust", "feet", "S0", nil, { size = 0.8 }) },
	summon = { fx("dust", "feet", "S0", nil, { size = 0.8 }) },
	deathFlip = { fx("dust", "body", "F1") },
	deathDrop = { fx("dust", "body", "F0.7") },
}

-- The salamander's fire breath, the basilisk's venom.
local LIZARD: { [string]: { Fx } } = {
	breath = {
		fx("charge", "mouth", "A0.4", "W", { size = 0.7 }),
		fx("breath", "mouth", "W", "F0.8", { size = 0.8 }),
		fx("smolder", "mouth", "F0.8", "R1", { size = 0.7 }),
	},
	spit = { fx("spit", "mouth", "W") },
	spitShot = { fx("spit", "mouth", "W", nil, { size = 0.7 }) },
	crush = { fx("dust", "front", "W", nil, { size = 0.6 }) },
	pounce = { fx("dust", "feet", "W", nil, { size = 0.6 }) },
	deathFlip = { fx("dust", "body", "F1", nil, { size = 0.6 }) },
	deathSide = { fx("dust", "body", "F1", nil, { size = 0.6 }) },
}

-- The frost wyrm's frost breath, the bog serpent's venom.
local SERPENT: { [string]: { Fx } } = {
	breath = {
		fx("charge", "mouth", "A0.4", "W", { size = 0.8 }),
		fx("breath", "mouth", "W", "F0.8"),
	},
	spit = { fx("spit", "mouth", "W") },
	spitShot = { fx("spit", "mouth", "W", nil, { size = 0.7 }) },
	crush = { fx("dust", "front", "W", nil, { size = 0.7 }) },
	pounce = { fx("dust", "feet", "W", nil, { size = 0.7 }) },
	deathSink = { fx("dust", "body", "F0.5", nil, { size = 0.8 }) },
	deathWrithe = { fx("dust", "body", "F0.6", nil, { size = 0.8 }) },
}

local TOAD: { [string]: { Fx } } = {
	spit = { fx("spit", "mouth", "W", nil, { element = "poison" }) },
	spitShot = { fx("spit", "mouth", "W", nil, { size = 0.7, element = "poison" }) },
	squash = { fx("dust", "feet", "F0.5", nil, { size = 0.5 }) },
	crush = { fx("dust", "front", "W", nil, { size = 0.6 }) },
	pounce = { fx("dust", "feet", "W", nil, { size = 0.6 }) },
	deathFlip = { fx("dust", "body", "F1", nil, { size = 0.6 }) },
	deathCurl = { fx("dust", "body", "F0.8", nil, { size = 0.6 }) },
}

-- The crow: feathers on every blow and fall, the wail's rings.
local CROW: { [string]: { Fx } } = {
	wail = { fx("screech", "mouth", "W", nil, { size = 0.7 }) },
	shot = { fx("feathers", "body", "W", nil, { size = 0.4 }) },
	rake = { fx("feathers", "body", "W", nil, { size = 0.6 }) },
	stoop = { fx("feathers", "body", "W", nil, { size = 0.7 }) },
	deathFall = { fx("feathers", "body", "A1", nil, { size = 0.7 }), fx("dust", "body", "F1", nil, { size = 0.5 }) },
	deathFallBack = { fx("feathers", "body", "A1", nil, { size = 0.7 }), fx("dust", "body", "F1", nil, { size = 0.5 }) },
}

-- The bat: leather wings (no feathers), the wail's rings, the fall's dust.
local BAT: { [string]: { Fx } } = {
	wail = { fx("screech", "mouth", "W", nil, { size = 0.6 }) },
	deathFall = { fx("dust", "body", "F1", nil, { size = 0.5 }) },
	deathFallBack = { fx("dust", "body", "F1", nil, { size = 0.5 }) },
}

local HARE: { [string]: { Fx } } = {
	deathHop = { fx("dust", "feet", "F0.6", nil, { size = 0.4 }) },
	deathSide = { fx("dust", "body", "F1", nil, { size = 0.4 }) },
}

-- The rot ent: splinters off the branch blows, leaves shaken out of the crown, the slam into the ground, the fall.
local ENT: { [string]: { Fx } } = {
	branch = { fx("splinters", "mouth", "W", nil, { size = 0.7 }), fx("leaves", "top", "W", nil, { size = 0.5 }) },
	sweep = { fx("splinters", "mouth", "W"), fx("leaves", "top", "W", nil, { size = 0.7 }) },
	slam = { fx("slam", "front", "W", nil, { size = 1.1 }), fx("leaves", "top", "W") },
	crush = { fx("slam", "front", "W", nil, { size = 1.3 }), fx("leaves", "top", "W", nil, { size = 1.2 }) },
	fling = { fx("leaves", "top", "W", nil, { size = 0.6 }), fx("splinters", "mouth", "W", nil, { size = 0.5 }) },
	rustle = { fx("leaves", "top", "F0.3", nil, { size = 0.5 }) },
	creak = { fx("leaves", "top", "F0.5", nil, { size = 0.3 }) },
	deathTopple = {
		fx("leaves", "top", "A1", nil, { size = 0.8 }),
		fx("splinters", "body", "F0.75"),
		fx("dust", "body", "F0.75", nil, { size = 1.5 }),
	},
	deathFallForward = {
		fx("leaves", "top", "A1", nil, { size = 0.8 }),
		fx("splinters", "front", "F0.75"),
		fx("dust", "front", "F0.75", nil, { size = 1.5 }),
	},
}

local CAT: { [string]: { Fx } } = {
	leap = { fx("dust", "feet", "W", nil, { size = 0.6 }) },
	pounce = { fx("dust", "feet", "W", nil, { size = 0.6 }) },
	deathSide = { fx("dust", "body", "F1", nil, { size = 0.5 }) },
	deathSlump = { fx("dust", "body", "F1", nil, { size = 0.5 }) },
}

---------------------------------------------------------------- the kinds given a skeleton on 2026-12-23 (Data/MonsterStyles)

local function dust(on: "body" | "feet" | "front", from: string, size: number): { Fx }
	return { fx("dust", on, from, nil, { size = size }) }
end

-- The actions `kept` of `base` (those the new style has too) beside its `own`.
local function grown(base: { [string]: { Fx } }, kept: { string }, own: { [string]: { Fx } }): { [string]: { Fx } }
	local out = table.clone(own)
	for _, action in kept do
		out[action] = base[action]
	end
	return out
end

local FELID = grown(CAT, { "leap", "pounce" }, {
	hammer = dust("front", "W", 0.6),
	heavy = dust("front", "W", 0.6),
	crush = dust("front", "W", 0.7),
	deathL = dust("body", "F1", 0.5),
	deathR = dust("body", "F1", 0.5),
})
local HOPPER = grown(HARE, {}, {
	deathL = dust("body", "F1", 0.4),
	deathR = dust("body", "F1", 0.4),
})
local TOADLING = grown(TOAD, { "spit", "spitShot", "squash", "crush", "pounce", "deathFlip" }, {
	heavy = dust("front", "W", 0.6),
})
local BASILISK = grown(LIZARD, { "breath", "spit", "spitShot", "crush", "pounce" }, {
	heavy = dust("front", "W", 0.6),
	deathFall = dust("body", "F0.52", 0.6),
})
local SALAMANDER = grown(LIZARD, { "breath", "spit", "spitShot", "crush", "pounce" }, {
	heavy = dust("front", "W", 0.6),
	whirl = dust("feet", "W", 0.5),
	deathProne = dust("body", "F1", 0.6),
})
local BOG_SERPENT = grown(SERPENT, { "breath", "spit", "spitShot", "crush", "pounce", "deathWrithe" }, {
	heavy = dust("front", "W", 0.7),
	deathFall = dust("body", "F0.6", 0.8),
})
local ROT_ENT = grown(ENT, { "sweep", "slam", "crush", "fling", "rustle", "creak" }, {
	axe = ENT.sweep,
	heavy = ENT.slam,
	deathRotten = ENT.deathFallForward,
})

---------------------------------------------------------------- flyers (Data/FlyerStyles)

-- The vulture: feathers on its blows and its fall, the wail's rings from the beak.
local VULTURE: { [string]: { Fx } } = {
	volley = { fx("feathers", "body", "W", nil, { size = 0.4 }) },
	wail = { fx("screech", "mouth", "W") },
	screech = { fx("screech", "mouth", "W", nil, { size = 0.6 }) },
	rake = { fx("feathers", "body", "W", nil, { size = 0.7 }) },
	stoop = { fx("feathers", "body", "W", nil, { size = 0.8 }) },
	ruffle = { fx("feathers", "body", "F0.3", nil, { size = 0.5 }) },
	deathL = { fx("feathers", "body", "A1"), fx("dust", "body", "W", nil, { size = 0.8 }) },
	deathR = { fx("feathers", "body", "A1"), fx("dust", "body", "W", nil, { size = 0.8 }) },
}

-- The harpy: lightning crackling between its wing tips as it gathers and flaring on the release (the bolt itself flies
-- from the server's shot), a storm-tinted wail, feathers.
local HARPY: { [string]: { Fx } } = {
	fling = {
		fx("arc", "wings", "A0.35", "W", { element = "lightning" }),
		fx("flare", "wings", "W", nil, { element = "lightning" }),
	},
	wail = { fx("screech", "head", "W", nil, { element = "lightning" }) },
	screech = { fx("screech", "head", "W", nil, { size = 0.6, element = "lightning" }) },
	rake = { fx("feathers", "body", "W", nil, { size = 0.7 }) },
	stoop = { fx("feathers", "body", "W", nil, { size = 0.8 }) },
	ruffle = { fx("feathers", "body", "F0.3", nil, { size = 0.5 }) },
	deathL = { fx("feathers", "body", "A1"), fx("dust", "body", "W", nil, { size = 0.8 }) },
	deathR = { fx("feathers", "body", "A1"), fx("dust", "body", "W", nil, { size = 0.8 }) },
	deathBackL = { fx("feathers", "body", "A1"), fx("dust", "body", "W", nil, { size = 0.8 }) },
	deathBackR = { fx("feathers", "body", "A1"), fx("dust", "body", "W", nil, { size = 0.8 }) },
}

---------------------------------------------------------------- humanoids (Data/BipedStyles humanoid1h, caster, brute, ghost)

-- The one-handed fighters (bandit, orcs, knights, golems, the dragonspawn): a streak behind the blade on the heavy
-- swings, the blade slammed into the ground (chips, cracks, dust and, for an elemental kind or ability, its nova round
-- the feet: the golems' ember nova), the dragonspawn's breath from the mouth along the head's sweep, the Elite II's rock
-- in the free hand until the throw, the dust of a landing and a fall.
local HUMANOID: { [string]: { Fx } } = {
	cleave = { fx("trail", "weapon", "S0", "F0.5") },
	heavy = { fx("trail", "weapon", "S0", "F0.45", { size = 1.2 }) },
	crush = {
		fx("trail", "weapon", "S0.45", "F0.2", { size = 1.2 }),
		fx("slam", "weapon", "W", nil, { size = 0.9 }),
		fx("nova", "feet", "W"),
	},
	pounce = { fx("trail", "weapon", "S0.55", "F0.3"), fx("dust", "feet", "W", nil, { size = 0.8 }) },
	charge = { fx("dust", "feet", "S0.3", nil, { size = 0.6 }), fx("dust", "front", "W", nil, { size = 0.7 }) },
	breath = {
		fx("charge", "mouth", "A0.4", "W", { size = 0.6 }),
		fx("breath", "mouth", "W", "F0.85", { size = 0.9 }),
		fx("smolder", "mouth", "F0.85", "R0.8", { size = 0.6 }),
	},
	throw = { fx("held", "handL", "A0.15", "W") },
	deathBack = { fx("dust", "body", "F1", nil, { size = 0.8 }) },
	deathFwd = { fx("dust", "body", "F1", nil, { size = 0.8 }) },
	deathBack2 = { fx("dust", "body", "F1", nil, { size = 0.8 }) },
}
-- The two-handed fighters (humanoid2h, 2026-10-31): the same, and a streak behind the hauled hew.
local HUMANOID_2H: { [string]: { Fx } } = table.clone(HUMANOID)
HUMANOID_2H.hew = { fx("trail", "weapon", "S0", "F0.4") }

-- The casters (shaman, cultist, necromancer, witch, imp): the spell gathers in the staff's head (the free hand's for
-- spellLeft and the pool) and flashes there as the bolt leaves; the nova gathers in the raised staff, the butt hits the
-- ground and the element bursts round the feet (embers, ice spikes, a violet ring with bone shards, a green ring
-- with leaves); an orb in the free hand until the throw. Fire, frost, poison by the kind, else its school.
local CASTER: { [string]: { Fx } } = {
	spell = { fx("charge", "weapon", "A0.3", "W", { size = 0.5 }), fx("bolt", "weapon", "W") },
	spellLeft = { fx("charge", "handL", "A0.3", "W", { size = 0.5 }), fx("bolt", "handL", "W") },
	nova = {
		fx("charge", "weapon", "A0.5", "W", { size = 0.7 }),
		fx("slam", "front", "W", nil, { size = 0.5 }),
		fx("nova", "feet", "W"),
	},
	pool = { fx("charge", "handL", "A0.3", "W", { size = 0.6 }), fx("bolt", "weapon", "W") },
	pounce = { fx("dust", "feet", "W", nil, { size = 0.7 }) },
	charge = { fx("dust", "feet", "S0.3", nil, { size = 0.5 }), fx("dust", "front", "W", nil, { size = 0.6 }) },
	throw = { fx("held", "handL", "A0.15", "W") },
	deathBack = { fx("dust", "body", "F1", nil, { size = 0.7 }) },
	deathFwd = { fx("dust", "body", "F1", nil, { size = 0.7 }) },
	deathBack2 = { fx("dust", "body", "F1", nil, { size = 0.7 }) },
}

-- The ghosts (the forest wraith): the caster's spells without a staff or a floor to hit (the frost nova's spikes
-- still rise round it), wisps as it fades.
local GHOST: { [string]: { Fx } } = {
	spell = CASTER.spell,
	spellLeft = CASTER.spellLeft,
	nova = { fx("charge", "weapon", "A0.5", "W", { size = 0.7 }), fx("nova", "feet", "W") },
	pool = CASTER.pool,
	throw = CASTER.throw,
	deathBack = { fx("wisps", "chest", "F0.5", nil, { size = 1.2 }) },
	deathFwd = { fx("wisps", "chest", "F0.5", nil, { size = 1.2 }) },
}

-- The brutes (troll-like, golems, mummy, yeti, werewolf): streaks behind the fists' heavy swings, the slam into the
-- ground with its nova (the magma golem's fire, the mummy's bones), dust.
local BRUTE: { [string]: { Fx } } = {
	cleave = { fx("trail", "weapon", "S0", "F0.5", { size = 0.8 }) },
	heavy = { fx("trail", "weapon", "S0", "F0.45") },
	crush = { fx("slam", "weapon", "W", nil, { size = 1.1 }), fx("nova", "feet", "W") },
	pounce = { fx("dust", "feet", "W") },
	charge = { fx("dust", "feet", "S0.3", nil, { size = 0.8 }), fx("dust", "front", "W") },
	throw = { fx("held", "handL", "A0.15", "W", { size = 1.2 }) },
	deathBack = { fx("dust", "body", "F1", nil, { size = 1.1 }) },
	deathFwd = { fx("dust", "body", "F1", nil, { size = 1.1 }) },
	deathBack2 = { fx("dust", "body", "F1", nil, { size = 1.1 }) },
	deathMutant = { fx("dust", "body", "F1", nil, { size = 1.1 }) },
}

-- The gargoyle (2026-12-25, Data/MonsterStyles/Gargoyle): a block of stone, so dust wherever its weight lands.
local GARGOYLE: { [string]: { Fx } } = {
	clawR = { fx("trail", "handR", "S0", "F0.4", { size = 0.7 }) },
	clawL = { fx("trail", "handL", "S0", "F0.4", { size = 0.7 }) },
	buffet = { fx("dust", "front", "W", nil, { size = 0.9 }) },
	heavy = { fx("dust", "front", "W") },
	crush = { fx("slam", "front", "W", nil, { size = 1.1 }), fx("nova", "feet", "W") },
	pounce = { fx("dust", "feet", "W") },
	throw = { fx("held", "handL", "A0.15", "W", { size = 1.2 }) },
	aggro = { fx("dust", "feet", "S0", nil, { size = 0.6 }) },
	spawn = { fx("dust", "feet", "S0", nil, { size = 0.9 }) },
	deathFwd = { fx("dust", "feet", "F0.55", nil, { size = 0.8 }), fx("dust", "body", "F1", nil, { size = 1.2 }) },
}

-- The ice wraith (2026-12-25, Data/MonsterStyles/IceWraith): cold streaks behind the claws, ice called out of the
-- ground, snow where it comes down; dead it breaks, but lies.
local ICE_WRAITH: { [string]: { Fx } } = {
	clawR = { fx("trail", "handR", "S0", "F0.45", { size = 0.7, element = "ice" }) },
	clawL = { fx("trail", "handL", "S0", "F0.45", { size = 0.7, element = "ice" }) },
	sweep = {
		fx("trail", "handR", "S0", "F0.4", { size = 0.7, element = "ice" }),
		fx("trail", "handL", "S0", "F0.4", { size = 0.7, element = "ice" }),
	},
	heavy = { fx("slam", "front", "W", nil, { size = 0.9 }), fx("snow", "front", "W") },
	call = {
		fx("charge", "top", "A0.35", "W", { size = 0.8, element = "ice" }),
		fx("nova", "feet", "W", nil, { element = "ice" }),
	},
	hurl = {
		fx("charge", "handR", "A0.2", "W", { size = 0.6, element = "ice" }),
		fx("bolt", "handR", "W", nil, { element = "ice" }),
	},
	swoop = { fx("snow", "feet", "W", nil, { size = 0.8 }) },
	aggro = { fx("screech", "mouth", "W", nil, { size = 0.8, element = "ice" }) },
	spawn = { fx("snow", "feet", "S0", nil, { size = 1.1 }) },
	deathFall = {
		fx("snow", "chest", "W", nil, { size = 0.7 }),
		fx("snow", "feet", "F0.55", nil, { size = 1.2 }),
		fx("shatter", "chest", "F1", nil, { size = 0.6, element = "ice" }),
	},
}

local function freezeAll(list: { [string]: { Fx } }): { [string]: { Fx } }
	for _, items in list do
		if not table.isfrozen(items) then
			table.freeze(items)
		end
	end
	return table.freeze(list)
end

-- Style id -> action name -> its effects.
MotionFx.STYLES = table.freeze({
	azgor = freezeAll(AZGOR),
	wyvern = freezeAll(VAELGRATH),
	wyvernRegular = freezeAll(WYVERN_REGULAR),
	dragon = freezeAll(DRAGON),
	specter = freezeAll(SPECTER),
	iceElemental = freezeAll(ICE_ELEMENTAL),
	canine = freezeAll(CANINE),
	bear = freezeAll(BEAR),
	boar = freezeAll(BOAR),
	stag = freezeAll(STAG),
	mammoth = freezeAll(MAMMOTH),
	spider = freezeAll(SPIDER),
	scorpion = freezeAll(SCORPION),
	crab = freezeAll(CRAB),
	scarab = freezeAll(SCARAB),
	lizard = freezeAll(LIZARD),
	serpent = freezeAll(SERPENT),
	crow = freezeAll(CROW),
	bat = freezeAll(BAT),
	toad = freezeAll(TOAD),
	hare = freezeAll(HARE),
	ent = freezeAll(ENT),
	cat = freezeAll(CAT),
	felid = freezeAll(FELID),
	hopper = freezeAll(HOPPER),
	toadling = freezeAll(TOADLING),
	basilisk = freezeAll(BASILISK),
	salamander = freezeAll(SALAMANDER),
	bogSerpent = freezeAll(BOG_SERPENT),
	rotEnt = freezeAll(ROT_ENT),
	vulture = freezeAll(VULTURE),
	harpy = freezeAll(HARPY),
	humanoid1h = freezeAll(HUMANOID),
	humanoid2h = freezeAll(HUMANOID_2H),
	caster = freezeAll(CASTER),
	ghost = freezeAll(GHOST),
	brute = freezeAll(BRUTE),
	gargoyle = freezeAll(GARGOYLE),
	iceWraith = freezeAll(ICE_WRAITH),
} :: { [string]: { [string]: { Fx } } })

-- The look of a kind (or, after it, of an ability) with no element of its own: the dark casters' violet (matching the
-- regular magic bolt), the shaman's green. Kind ids and ability ids.
MotionFx.SCHOOLS = table.freeze({
	kinds = table.freeze({ darkCultist = "shadow", necromancer = "shadow", goblinShaman = "nature" }),
	abilities = table.freeze({ boneNova = "shadow", voidPool = "shadow" }),
})

-- Style id -> the puff a hit knocks off (at the hit's flinch; Fx `from` / `to` unused).
MotionFx.HIT = table.freeze({
	crow = fx("feathers", "body", "W", nil, { size = 0.4 }),
	vulture = fx("feathers", "body", "W", nil, { size = 0.5 }),
	harpy = fx("feathers", "body", "W", nil, { size = 0.5 }),
	ent = fx("splinters", "body", "W", nil, { size = 0.5 }),
	rotEnt = fx("splinters", "body", "W", nil, { size = 0.5 }),
	iceElemental = fx("snow", "chest", "W", nil, { size = 0.5 }),
	specter = fx("wisps", "chest", "W", nil, { size = 0.5 }),
	iceWraith = fx("snow", "chest", "W", nil, { size = 0.5 }),
} :: { [string]: Fx })

-- The effects of an action of a style (nil: none).
function MotionFx.get(styleId: string, actionName: string): { Fx }?
	local style = MotionFx.STYLES[styleId]
	return if style then style[actionName] else nil
end

MotionFx.mark = mark

return MotionFx

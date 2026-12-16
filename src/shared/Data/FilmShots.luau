--!strict
-- Film shots for the admin /film command (promo recordings, 2026-12-10): FilmController moves the camera by itself
-- through these shots while the owner records the screen in Roblox Player (60 fps). Every shot: the character is
-- teleported to `stand` on `map` (facing `face`), the hour is held, monsters are spawned, the screen stays black
-- until the place has streamed in, then the camera waits PREROLL seconds on its first frame (a clean cut point for
-- the edit), moves for `seconds`, holds HOLD seconds and goes black again.
-- Coordinates are map-local (Maps offset added at run time); y of camera keys is absolute (the maps sit at y 0).
-- Camera kinds: `pos` + `look` keys (a spline, Logic/FilmPath.sample), `follow` (beside the riding / walking
-- character) or `orbit` (around the stand, angle 0 = behind the character).
-- The paths come from the Studio takes of film 1 (2026-12-10 morning), measured on the built maps.
-- Gameplay shots (owner 2026-12-10: "pokaż gameplay, walkę z bossem wspólną, umiejętności"): `here` shots play where
-- the character stands (no teleport; spawns around it); `focus = "boss"` orbits the nearest boss instead of the
-- character (its size scales the orbit), the other players fight; `skills_<class>` shots cast the class's showiest
-- skills at spawned monsters (/film skills picks the shot of the character's class).

local FilmPath = require("../Logic/FilmPath")

export type Point = { x: number, z: number }
export type Cast = { at: number, skill: string }
export type Spawn = { monster: string, level: number, dx: number, dz: number }

export type Focus = "character" | "boss"

export type Shot = {
	id: string,
	map: string?, -- nil only with `here`
	stand: Point?, -- map-local; nil only with `here`
	here: boolean?, -- plays where the character stands (spawn offsets from it)
	focus: Focus?, -- what an orbit circles (default the character)
	face: Point?,
	hour: number?, -- held time of day (DayHold); nil keeps the clock
	seconds: number,
	ease: FilmPath.Ease?,
	fov: FilmPath.Pair?, -- field of view blended over the move (default DEFAULT_FOV)
	pos: { FilmPath.Vec }?,
	look: { FilmPath.Vec }?,
	follow: FilmPath.Follow?,
	orbit: FilmPath.Orbit?,
	ride: string?, -- mount id the character rides in this shot (otherwise on foot)
	to: Point?, -- where the character walks / rides
	moveAt: number?, -- seconds into the move when the character starts going to `to` (default 0)
	walkSpeed: number?, -- the character's speed while going to `to` (on foot only; default its own)
	attack: boolean?, -- the character attacks the nearest monster when the move starts
	casts: { Cast }?,
	spawns: { Spawn }?, -- dx / dz from the stand (or from the character with `here`)
}

local FilmShots = {}

FilmShots.PREROLL = 1 -- seconds on the first frame before the move
FilmShots.HOLD = 0.5 -- seconds on the last frame after the move
FilmShots.SETTLE = 1.5 -- seconds after the teleport for the place to stream and settle (screen black)
FilmShots.DEFAULT_FOV = 60
FilmShots.MAX_DELAY = 30 -- seconds before the first shot (/film <id> [delay])
FilmShots.DEFAULT_DELAY = 3

local function v(x: number, y: number, z: number): FilmPath.Vec
	return { x = x, y = y, z = z }
end

local list: { Shot } = {
	-- Capital square at golden hour, lamps lit: a high push-in over the roofs to the square (R06: the market square on
	-- the east bank, the old shot moved by +214, +94 and its aim 6 studs lower).
	{
		id = "city_push",
		map = "city",
		stand = { x = 184, z = 90 },
		face = { x = 184, z = 14 },
		hour = 17.6,
		seconds = 7.5,
		fov = { 60 },
		pos = { v(204, 53, 200), v(192, 37, 150), v(184, 27, 118) },
		look = { v(184, 9, 20), v(184, 11, 30), v(179, 15, 40) },
	},
	-- Meadows: the camera rises out of the grass over the fields.
	{
		id = "meadows_grass",
		map = "meadows",
		stand = { x = -60, z = -250 },
		face = { x = -60, z = -400 },
		hour = 15.5,
		seconds = 7.5,
		pos = { v(-90, 7.25, -240), v(-82, 14.05, -275), v(-72, 35.05, -310) },
		look = { v(-90, 8.05, -370), v(-80, 9.05, -410), v(-70, 5.05, -470) },
	},
	-- Meadows: a horse ride, the camera beside the rider closing in and dropping lower.
	{
		id = "meadows_horse",
		map = "meadows",
		stand = { x = -60, z = -250 },
		face = { x = -120, z = -390 },
		hour = 15.5,
		seconds = 6,
		ride = "mount_horse",
		to = { x = -120, z = -390 },
		follow = { side = { 14, 11 }, up = { 4.7, 3.2 }, ahead = { 6, -4 }, lookUp = 2.5, lookAhead = 2 },
	},
	-- Meadows: the fire lion, the camera on the left getting ahead of it.
	{
		id = "meadows_lion",
		map = "meadows",
		stand = { x = -100, z = -220 },
		face = { x = -125, z = -370 },
		hour = 15.5,
		seconds = 8,
		fov = { 56 },
		ride = "mount_azgor",
		to = { x = -125, z = -370 },
		follow = { side = { -10, -8 }, up = { 4, 5.5 }, ahead = { 8, -6 }, lookUp = 2.5, lookAhead = 3 },
	},
	-- Ashen Wastes: a low glide over the cracked lava toward the character.
	{
		id = "ashen_lava",
		map = "ashen",
		stand = { x = 88, z = 3 },
		face = { x = 80, z = -100 },
		hour = 14,
		seconds = 8,
		pos = { v(168, 31, 153), v(138, 26, 108), v(113, 23, 63) },
		look = { v(98, 15, -37), v(88, 15, -77), v(78, 17, -117) },
	},
	-- Ashen Wastes: a fight with fire imps and golems, the camera circling the character.
	{
		id = "ashen_fight",
		map = "ashen",
		stand = { x = 30, z = 60 },
		face = { x = 30, z = 40 },
		hour = 14,
		seconds = 8,
		orbit = { angle = { 65, 115 }, radius = { 13, 11.5 }, height = { 6.5, 5.5 }, lookUp = 2, lookAhead = 3 },
		attack = true,
		casts = { { at = 1.2, skill = "titansWrath" } },
		spawns = {
			{ monster = "fireImp", level = 100, dx = -4, dz = -9 },
			{ monster = "fireImp", level = 100, dx = 3, dz = -10 },
			{ monster = "fireImp", level = 100, dx = 8, dz = -7 },
			{ monster = "fireImp", level = 100, dx = -8, dz = -6 },
			{ monster = "fireImp", level = 100, dx = 0, dz = -13 },
			{ monster = "fireGolem", level = 100, dx = -6, dz = -16 },
			{ monster = "fireGolem", level = 100, dx = 6, dz = -16 },
		},
	},
	-- Frostpeak: a wide move over the snow toward the peaks.
	{
		id = "frost_wide",
		map = "frostpeak",
		stand = { x = 330, z = -430 },
		face = { x = 330, z = -600 },
		hour = 13,
		seconds = 9,
		pos = { v(285, 72.9, -380), v(310, 67.9, -440), v(324, 64.9, -505) },
		look = { v(322, 74.9, -600), v(324, 70.9, -600), v(325, 65.9, -595) },
	},
	-- Frostpeak: the character turns and walks into the ice cave, the camera following in.
	{
		id = "frost_cave",
		map = "frostpeak",
		stand = { x = 719, z = 0 },
		face = { x = 700, z = 0 },
		hour = 13,
		seconds = 8.5,
		pos = { v(681, 61.6, -4), v(705, 58.6, -2), v(725, 57.1, 0) },
		look = { v(744, 58.6, 0), v(749, 57.6, 0), v(754, 56.6, 0) },
		to = { x = 749, z = 0 },
		moveAt = 1.2,
		walkSpeed = 12,
	},
	-- Capital again: pulling back and up from the character over the square (the end card goes over it).
	{
		id = "city_pull",
		map = "city",
		stand = { x = 184, z = 90 },
		face = { x = 184, z = 14 },
		hour = 17.6,
		seconds = 8,
		fov = { 58, 66 },
		pos = { v(184, 16, 106), v(196, 33, 150), v(212, 65, 230) },
		look = { v(184, 5, 60), v(182, 9, 40), v(179, 11, 20) },
	},
	-- Co-op boss (the hook): the camera circles the nearest boss while the others fight; the filming character can stand
	-- anywhere near (no teleport). Orbit numbers are for a 10-stud boss and grow with its height.
	{
		id = "boss_wide",
		here = true,
		focus = "boss",
		seconds = 12,
		ease = "linear",
		orbit = { angle = { 150, 250 }, radius = { 34, 28 }, height = { 12, 8 }, lookUp = 5 },
	},
	{
		id = "boss_low",
		here = true,
		focus = "boss",
		seconds = 10,
		ease = "linear",
		fov = { 72, 64 },
		orbit = { angle = { 215, 165 }, radius = { 16, 13 }, height = { 1.5, 2.5 }, lookUp = 8 },
	},
	{
		id = "boss_top",
		here = true,
		focus = "boss",
		seconds = 10,
		ease = "linear",
		orbit = { angle = { 110, 40 }, radius = { 22, 18 }, height = { 26, 20 }, lookUp = 2 },
	},
	-- One class's showiest skills at a group of monsters, the camera close and circling (needs the class's pool ranked:
	-- /skillmax <pool>, and its weapon). Casts come every ~1.7 s (the global cooldown and the cast animations fit).
	{
		id = "skills_warrior",
		map = "ashen",
		stand = { x = 30, z = 60 },
		face = { x = 30, z = 40 },
		hour = 14,
		seconds = 6.5,
		ease = "linear",
		orbit = { angle = { 55, 125 }, radius = { 13, 10.5 }, height = { 5.5, 4 }, lookUp = 2, lookAhead = 3 },
		casts = {
			{ at = 0.3, skill = "cleave" },
			{ at = 2.0, skill = "bladeWhirl" },
			{ at = 3.8, skill = "titansWrath" },
		},
		spawns = {
			{ monster = "fireImp", level = 100, dx = -4, dz = -7 },
			{ monster = "fireImp", level = 100, dx = 3, dz = -8 },
			{ monster = "fireImp", level = 100, dx = 7, dz = -5 },
			{ monster = "fireImp", level = 100, dx = -7, dz = -4 },
			{ monster = "fireGolem", level = 100, dx = 0, dz = -12 },
		},
	},
	{
		id = "skills_mage",
		map = "frostpeak",
		stand = { x = 330, z = -430 },
		face = { x = 330, z = -470 },
		hour = 13,
		seconds = 6.5,
		ease = "linear",
		orbit = { angle = { 35, 75 }, radius = { 15, 12 }, height = { 6, 4.5 }, lookUp = 2, lookAhead = 7 },
		casts = {
			{ at = 0.3, skill = "fireball" },
			{ at = 2.0, skill = "meteor" },
			{ at = 3.8, skill = "meteorStorm" },
		},
		spawns = {
			{ monster = "iceWolf", level = 100, dx = -4, dz = -12 },
			{ monster = "iceWolf", level = 100, dx = 4, dz = -13 },
			{ monster = "iceWolf", level = 100, dx = 0, dz = -16 },
			{ monster = "frozenKnight", level = 100, dx = -6, dz = -17 },
			{ monster = "frozenKnight", level = 100, dx = 6, dz = -17 },
		},
	},
	{
		id = "skills_hunter",
		map = "meadows",
		stand = { x = -100, z = -220 },
		face = { x = -100, z = -260 },
		hour = 15.5,
		seconds = 6.5,
		ease = "linear",
		orbit = { angle = { -40, -80 }, radius = { 14, 11 }, height = { 5, 3.5 }, lookUp = 2, lookAhead = 7 },
		casts = {
			{ at = 0.3, skill = "volley" },
			{ at = 2.0, skill = "arrowRain" },
			{ at = 3.8, skill = "stormArrow" },
		},
		spawns = {
			{ monster = "goblinScout", level = 100, dx = -4, dz = -12 },
			{ monster = "goblinScout", level = 100, dx = 3, dz = -13 },
			{ monster = "goblinScout", level = 100, dx = 7, dz = -15 },
			{ monster = "goblinScout", level = 100, dx = -7, dz = -16 },
			{ monster = "goblinScout", level = 100, dx = 0, dz = -18 },
		},
	},
	{
		id = "skills_cleric",
		map = "ashen",
		stand = { x = 88, z = 3 },
		face = { x = 88, z = -20 },
		hour = 14,
		seconds = 6.5,
		ease = "linear",
		orbit = { angle = { 125, 60 }, radius = { 13, 10.5 }, height = { 5.5, 4 }, lookUp = 2, lookAhead = 3 },
		casts = {
			{ at = 0.3, skill = "holyStrike" },
			{ at = 2.0, skill = "judgement" },
			{ at = 3.8, skill = "hammerOfHeaven" },
		},
		spawns = {
			{ monster = "fireImp", level = 100, dx = -3, dz = -6 },
			{ monster = "fireImp", level = 100, dx = 3, dz = -7 },
			{ monster = "fireImp", level = 100, dx = 6, dz = -10 },
			{ monster = "fireImp", level = 100, dx = -6, dz = -10 },
			{ monster = "fireGolem", level = 100, dx = 0, dz = -12 },
		},
	},
}

-- Sets: shots played one after another (/film <set>).
FilmShots.sets = {
	world = {
		"city_push",
		"meadows_grass",
		"meadows_horse",
		"meadows_lion",
		"ashen_lava",
		"ashen_fight",
		"frost_wide",
		"frost_cave",
		"city_pull",
	},
	rides = { "meadows_horse", "meadows_lion" },
	boss = { "boss_wide", "boss_low", "boss_top" },
} :: { [string]: { string } }

-- Words that pick the shot of the character's class: /film skills -> skills_<class in lower case>.
FilmShots.perClass = { skills = true } :: { [string]: boolean }

-- /film crew (owner 2026-12-10: the party boss fight with 4 Studio test characters): every player of the server
-- joins the leader's party, lands round the nearest boss and fights it by itself: it stands `radius` studs off the
-- boss's body (its root footprint, EntityService.Body), steps to another spot round the boss every few seconds and
-- casts its class's `skills` in turn (only the ones it has learned). 2026-12-11 (owner: "why do the mage and the
-- hunter fight at close range", "the cleric does not heal"): a `ranged` role only selects the boss (no auto-attack
-- that would walk it in) and a role with `heals` casts one on a crew member every CREW_HEAL_GAP seconds.
-- God mode and no cooldowns while it lasts (the server sets them).
export type CrewRole = { skills: { string }, radius: number, ranged: boolean?, heals: { string }? }

FilmShots.crew = {
	Warrior = { skills = { "cleave", "bladeWhirl", "titansWrath", "brutalStrike", "warStomp" }, radius = 3 },
	Mage = { skills = { "fireball", "meteor", "meteorStorm" }, radius = 22, ranged = true }, -- Fireball's range 38
	Hunter = { skills = { "volley", "arrowRain", "stormArrow" }, radius = 18, ranged = true }, -- Volley's cone 25
	Cleric = {
		skills = { "holyStrike", "judgement", "hammerOfHeaven" },
		radius = 6, -- Holy Strike's range 12
		heals = { "heal", "renew", "miracle" },
	},
} :: { [string]: CrewRole }

FilmShots.CREW_SECONDS = 900 -- a crew fights this long unless /film crew stop
FilmShots.CREW_STEP = { 4, 7 } :: FilmPath.Pair -- seconds between steps to a new spot
FilmShots.CREW_DRIFT = 35 -- degrees round the boss one step may go
FilmShots.CREW_CAST_GAP = { 1.4, 2.4 } :: FilmPath.Pair -- seconds between casts
FilmShots.CREW_TELEPORT = 8 -- studs from the leader where the crew lands when no boss is near
FilmShots.CREW_BOSS_NEAR = 120 -- studs: a boss this near the leader gets the crew landed round it at the role's radius
FilmShots.CREW_HEAL_GAP = { 3, 5 } :: FilmPath.Pair -- seconds between a healer's heals

-- /film actors (PROMO-AKTORZY 2026-12-15, owner: "the party scenes without other players"): up to ACTOR_MAX figures
-- built like player characters (class body and outfit, the class weapon in mythic colour with a weapon effect, the
-- name plate with "Lv ACTOR_LEVEL") fight the nearest boss beside the leader (Admin/FilmActors, Logic/FilmActors).
-- Each stands `distance` studs off the boss's body, `angle` degrees off the boss-to-leader line (melee in front,
-- ranged 25-35 studs to the side / back, the healer behind the party), faces the boss and casts the skills of its
-- class's crew role in turn (the healer heals every ACTOR_HEAL_GAP seconds); the clients play the real skill motion
-- and pieces (VfxController.Preview) and the server deals the leader's damage x ACTOR_DAMAGE to the boss (loot goes
-- to the leader). `/film actors line`: a row beside the leader, everyone in its class's `emote`.
export type ActorKit = {
	name: string,
	weapon: string, -- Data/WeaponLooks type in hand
	offhand: string?,
	fx: string?, -- weapon cosmetic (Data/Cosmetics kind "weapon") for the glow
	angle: number,
	distance: number,
	emote: string, -- Data/Emotes id of the line shot
}

FilmShots.actors = {
	Warrior = {
		name = "Kael",
		weapon = "sword1h",
		offhand = "shield",
		fx = "weapon_flame",
		angle = 25,
		distance = 4,
		emote = "flex",
	},
	Mage = {
		name = "Lyra",
		weapon = "staff",
		offhand = "orb",
		fx = "weapon_flame",
		angle = 70,
		distance = 30,
		emote = "ponder",
	},
	Hunter = {
		name = "Ryn",
		weapon = "longbow",
		offhand = "quiver",
		fx = "weapon_frost",
		angle = -110,
		distance = 28,
		emote = "salute",
	},
	Cleric = {
		name = "Elden",
		weapon = "scepter",
		offhand = "tome",
		fx = "weapon_holy",
		angle = -12,
		distance = 40,
		emote = "bow",
	},
} :: { [string]: ActorKit }

FilmShots.ACTOR_TAG = "VaelthornFilmActor" -- CollectionService tag of an actor's model (name plate, living layer)
FilmShots.ACTOR_ORDER = { "Warrior", "Mage", "Hunter", "Cleric" } -- who plays first (the leader's class skipped)
FilmShots.ACTOR_DEFAULT = 3 -- /film actors without a number
FilmShots.ACTOR_LEVEL = 100 -- "Lv" on the plates
FilmShots.ACTOR_DAMAGE = 2 -- multiplier of the leader's attack for one actor cast (Damage.Params.multiplier)
FilmShots.ACTOR_CAST_GAP = { 1.6, 2.6 } :: FilmPath.Pair -- seconds between an actor's casts
FilmShots.ACTOR_HEAL_GAP = { 3, 5 } :: FilmPath.Pair -- seconds between the healer's heals
FilmShots.ACTOR_HIT_LAG = 0.15 -- seconds after the motion's hit time the damage lands (the pieces fly first)
FilmShots.ACTOR_SLACK = 4 -- studs off its spot before an actor walks back to it
FilmShots.ACTOR_WALK = 18 -- actor walk speed (studs/s)
FilmShots.ACTOR_BESIDE = 6 -- studs between the leader and an actor with no boss near (and on spawning)
FilmShots.ACTOR_LINE_GAP = 5 -- studs between two figures of the line
FilmShots.ACTOR_SECONDS = 3600 -- the actors go by themselves after this long
FilmShots.ACTOR_TICK = 0.25 -- seconds between two steps of the actors' loop
FilmShots.ACTOR_LEASH = 120 -- studs off its spot at which an actor is put there instead of walking (the leader teleported)
FilmShots.ACTOR_FX_RADIUS = 150 -- studs: players this near an actor see its casts and emotes
FilmShots.ACTOR_LINE_SETTLE = 0.3 -- seconds after the line is set up before the emotes start

FilmShots.list = list
FilmShots.byId = {} :: { [string]: Shot }
for _, shot in list do
	FilmShots.byId[shot.id] = shot
end

function FilmShots.get(id: string): Shot?
	return FilmShots.byId[id]
end

-- The shot ids of a set or of one shot (nil: unknown). `classId` picks a per-class shot ("skills").
function FilmShots.resolve(id: string, classId: string?): { string }?
	if FilmShots.perClass[id] then
		local shotId = if classId then `{id}_{string.lower(classId)}` else nil
		return if shotId and FilmShots.byId[shotId] then { shotId } else nil
	end
	local set = FilmShots.sets[id]
	if set then
		return table.clone(set)
	end
	if FilmShots.byId[id] then
		return { id }
	end
	return nil
end

-- Seconds a run of these shots takes on screen (black setup not counted).
function FilmShots.length(ids: { string }): number
	local total = 0
	for _, id in ids do
		local shot = FilmShots.byId[id]
		if shot then
			total += FilmShots.PREROLL + shot.seconds + FilmShots.HOLD
		end
	end
	return total
end

-- Sorted names of the sets and of the shots (for /film list).
function FilmShots.names(): ({ string }, { string })
	local sets, shots = {}, {}
	for id in FilmShots.sets do
		table.insert(sets, id)
	end
	for id in FilmShots.perClass do
		table.insert(sets, id)
	end
	for _, shot in list do
		table.insert(shots, shot.id)
	end
	table.sort(sets)
	return sets, shots
end

return FilmShots

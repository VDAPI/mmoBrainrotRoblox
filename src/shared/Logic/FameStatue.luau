--!strict
-- The marble statues on the Hall of Fame plinths (owner 2026-12-12: "the 4 statues need fixing", the procedural block
-- heroes read as grey blocks with a coloured stripe). Each plinth gets a figure of the game's own characters: the class
-- body and outfit (Util/AvatarBuild), the class weapon (Util/WeaponBuild) and an off-hand, posed and turned to marble
-- with gilt metal by World/FameStatues. This module says which statue stands on plinth `i` of a hall and its pose.
-- Pure (no Roblox API).
--
-- Poses: degrees per joint in the convention of client Anim/JointPose (x raises an arm forward / bends an elbow, z
-- swings a right arm out, a left arm out with -z). The right-hand grips are Data/WeaponLooks.REST_POSES (the rest grips
-- every character shows in the game); the left arm mirrors them for the off-hand (y and z negated).

local Leaderboards = require("../Data/Leaderboards")
local StatueLook = require("./StatueLook")
local WeaponLooks = require("../Data/WeaponLooks")

local FameStatue = {}

export type Pose = { [string]: { number } }
export type Statue = {
	class: string,
	weapon: string, -- a Data/WeaponLooks type in the right hand (a bow goes to the left hand by its look)
	offhand: string?, -- a second WeaponLooks type (shield, tome, orb, quiver on the back)
	pose: Pose,
	-- 2026-12-15 plac_czempionow (audit arena_wyglad P7): a real champion's look (Logic/StatueLook): the creator look,
	-- the outfit and the dye, and the item ids of the weapon and the off-hand they showed; nil = the class figure
	look: StatueLook.Look?,
	weaponId: string?,
	offhandId: string?,
}
-- The figure's scale and the plinth's top above the plaque's base (World/FameStatues).
export type Size = { scale: number, top: number, face: number }

FameStatue.SCALE = 1.35 -- half a head taller than a player, like the old marble heroes
FameStatue.TOP = 3.7 -- the plinth's cornice top above its base (Logic/TownGen/Props fameHall)
-- 2026-12-15 plac_czempionow (audit P7, owner: "scale x2"): the champions on the Champions' Square stand twice a
-- player's height on a 5-stud plinth (Logic/TownGen/Props championHall: CHAMPION_TOP), about 15 studs together
FameStatue.CHAMPION_SCALE = 2
FameStatue.CHAMPION_TOP = 5
FameStatue.FACE = 1.46 -- the plaque's face before the plinth's centre (the die 2.8 deep)
FameStatue.CHAMPION_FACE = 1.96 -- the champions' die 3.8 deep

local function mirror(a: { number }): { number }
	return { a[1], -a[2], -a[3] }
end

local REST = WeaponLooks.REST_POSES
local READY, HEAVY, UPRIGHT = REST.ready, REST.heavy, REST.upright

local function merge(...: Pose): Pose
	local out: Pose = {}
	for _, pose in { ... } :: { Pose } do
		for joint, a in pose do
			out[joint] = a
		end
	end
	return out
end

local function leftOf(pose: Pose): Pose
	return {
		lShoulder = mirror(pose.rShoulder),
		lElbow = mirror(pose.rElbow),
		lWrist = mirror(pose.rWrist),
	}
end

-- the free arm hangs a little away from the body
local RIGHT_EASY: Pose = { rShoulder = { 4, 0, 8 }, rElbow = { 12, 0, 0 } }
local LEFT_EASY: Pose = { lShoulder = { 4, 0, -8 }, lElbow = { 12, 0, 0 } }
-- the off-hand held before the body (a shield along the forearm, a book at the chest, an orb on the palm)
local LEFT_GUARD: Pose = { lShoulder = { 14, 0, -8 }, lElbow = { 58, 0, 0 } }
local LEFT_BOOK: Pose = { lShoulder = { 10, 0, -6 }, lElbow = { 84, 0, 0 } }
local LEFT_ORB: Pose = { lShoulder = { 26, 0, -14 }, lElbow = { 46, 0, 0 } }
-- the chest a little forward and the head up: a figure on a pedestal
local PROUD: Pose = { waist = { -3, 0, 0 } }

local BY_CLASS: { [string]: Statue } = {
	Warrior = { class = "Warrior", weapon = "sword1h", offhand = "shield", pose = merge(PROUD, READY, LEFT_GUARD) },
	Hunter = {
		class = "Hunter",
		weapon = "longbow",
		offhand = "quiver",
		pose = merge(PROUD, RIGHT_EASY, leftOf(UPRIGHT)),
	},
	Mage = { class = "Mage", weapon = "staff", offhand = "orb", pose = merge(PROUD, UPRIGHT, LEFT_ORB) },
	Cleric = { class = "Cleric", weapon = "scepter", offhand = "tome", pose = merge(PROUD, READY, LEFT_BOOK) },
}
-- the tournament champion: a two-handed sword, the free hand easy
local CHAMPION: Statue = { class = "Warrior", weapon = "sword2h", pose = merge(PROUD, HEAVY, LEFT_EASY) }
local ARENA_ORDER = { "Warrior", "Hunter", "Mage", "Cleric" }

-- The scale and the plinth top of a hall's statues: the Champions' Square ("ArenaFame", "TourneyFame") twice a
-- player, the Hall of Fame by the town hall as before.
function FameStatue.size(hall: string): Size
	if hall == "ArenaFame" or hall == "TourneyFame" then
		return { scale = FameStatue.CHAMPION_SCALE, top = FameStatue.CHAMPION_TOP, face = FameStatue.CHAMPION_FACE }
	end
	return { scale = FameStatue.SCALE, top = FameStatue.TOP, face = FameStatue.FACE }
end

local LEFT_BY_OFFHAND: { [string]: Pose } = {
	shield = LEFT_GUARD,
	tome = LEFT_BOOK,
	orb = LEFT_ORB,
	relic = LEFT_ORB,
}

-- The statue of a real champion (Logic/StatueLook): the class figure in the champion's look, holding what the champion
-- held, posed by it (a right-hand weapon in its rest grip, a bow upright in the left hand, a shield before the body, a
-- book at the chest, an orb on the palm; a free hand easy). A champion without a weapon look holds the class weapon.
function FameStatue.ofLook(look: StatueLook.Look): Statue
	local base = BY_CLASS[look.c] or BY_CLASS.Warrior
	local wt, ht = look.wt, look.ht
	local weaponLook = if wt then WeaponLooks.get(wt) else nil
	if not weaponLook or weaponLook.hand == "back" then
		local copy = table.clone(base)
		copy.look = look
		return copy
	end
	local pose: Pose
	local offhand: string? = nil
	if weaponLook.hand == "left" then
		-- a bow or a crossbow: held upright in the left hand, the right hand easy (a quiver on the back stays)
		pose = merge(PROUD, RIGHT_EASY, leftOf(UPRIGHT))
		offhand = if ht == "quiver" then ht else nil
	else
		local rest = WeaponLooks.restOf(wt :: string)
		local grip = if rest then REST[rest] else READY
		local left = if ht then LEFT_BY_OFFHAND[ht] else nil
		offhand = if ht and (left or ht == "quiver") and rest ~= "heavy" then ht else nil
		pose = merge(PROUD, grip, if offhand and left then left else LEFT_EASY)
	end
	return {
		class = look.c,
		weapon = wt :: string,
		offhand = offhand,
		pose = pose,
		look = look,
		weaponId = look.w,
		offhandId = if offhand then look.h else nil,
	}
end

-- The statue of plinth `i` of the hall `hall` with its champion, when the server named one: `look` (the plinth's
-- `Statue` attribute, Logic/StatueLook) or else `classKey` (the champion's class without a stored look: the class
-- figure); with neither the hall's own figure (FameStatue.of).
function FameStatue.forPlinth(hall: string, i: number, look: any, classKey: any): Statue
	local clean = StatueLook.clean(look)
	if clean then
		return FameStatue.ofLook(clean)
	end
	local class = StatueLook.classOf(classKey)
	if class and BY_CLASS[class] then
		return BY_CLASS[class]
	end
	return FameStatue.of(hall, i)
end

-- The statue of plinth `i` of the hall `hall` ("Fame" by the town hall, "ArenaFame", "TourneyFame"; the names
-- World/Layouts/city gives them). Never nil: an unknown hall or plinth gets the warrior.
function FameStatue.of(hall: string, i: number): Statue
	if hall == "TourneyFame" then
		return CHAMPION
	elseif hall == "ArenaFame" then
		return BY_CLASS[ARENA_ORDER[(i - 1) % #ARENA_ORDER + 1]]
	end
	local plinth = Leaderboards.TOWN.plinths[i]
	local board = plinth and Leaderboards.get(plinth.board)
	local class = board and board.class
	return class and BY_CLASS[class] or BY_CLASS.Warrior
end

return FameStatue

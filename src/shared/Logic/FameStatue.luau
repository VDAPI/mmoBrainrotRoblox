--!strict
-- The marble statues on the Hall of Fame plinths (owner 2026-12-12: "the 4 statues need fixing", the procedural block
-- heroes read as grey blocks with a coloured stripe). Each plinth gets a figure of the game's own characters: the class
-- body and outfit (Util/AvatarBuild), the class weapon (Util/WeaponBuild) and an off-hand, posed and turned to marble
-- with gilt metal by World/FameStatues. This module says which statue stands on plinth `i` of a hall and its pose.
-- Pure (no Roblox API).
--
-- Poses: degrees per joint in the convention of client Anim/JointPose (x raises an arm forward / bends an elbow, z
-- swings a right arm out, a left arm out with -z). The arms are Data/WeaponLooks.REST_POSES (the rest grips every
-- character shows in the game); World/FameStatues seats the hands on the weapon (Logic/TwoHands.fit).

local Leaderboards = require("../Data/Leaderboards")
local WeaponLooks = require("../Data/WeaponLooks")

local FameStatue = {}

export type Pose = { [string]: { number } }
export type Statue = {
	class: string,
	weapon: string, -- a Data/WeaponLooks type in the right hand (a bow goes to the left hand by its look)
	offhand: string?, -- a second WeaponLooks type (shield, tome, orb, quiver on the back)
	pose: Pose,
}

FameStatue.SCALE = 1.35 -- half a head taller than a player, like the old marble heroes
FameStatue.TOP = 3.7 -- the plinth's cornice top above its base (Logic/TownGen/Props fameHall)

local function merge(...: Pose): Pose
	local out: Pose = {}
	for _, pose in { ... } :: { Pose } do
		for joint, a in pose do
			out[joint] = a
		end
	end
	return out
end

-- the free arm hangs a little away from the body
local RIGHT_EASY: Pose = { rShoulder = { 4, 0, 8 }, rElbow = { 12, 0, 0 } }
-- the chest a little forward and the head up: a figure on a pedestal
local PROUD: Pose = { waist = { -3, 0, 0 } }

local function held(weapon: string, offhand: string?): Pose
	return WeaponLooks.hold(weapon, offhand) or {}
end

local BY_CLASS: { [string]: Statue } = {
	Warrior = {
		class = "Warrior",
		weapon = "sword1h",
		offhand = "shield",
		pose = merge(PROUD, held("sword1h", "shield")),
	},
	Hunter = {
		class = "Hunter",
		weapon = "longbow",
		offhand = "quiver",
		pose = merge(PROUD, RIGHT_EASY, held("longbow")),
	},
	Mage = { class = "Mage", weapon = "staff", offhand = "orb", pose = merge(PROUD, held("staff", "orb")) },
	Cleric = { class = "Cleric", weapon = "scepter", offhand = "tome", pose = merge(PROUD, held("scepter", "tome")) },
}
-- the tournament champion: a two-handed sword in both hands
local CHAMPION: Statue = { class = "Warrior", weapon = "sword2h", pose = merge(PROUD, held("sword2h")) }
local ARENA_ORDER = { "Warrior", "Hunter", "Mage", "Cleric" }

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
